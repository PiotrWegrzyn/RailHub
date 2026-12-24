"""Draws the same lots with numpy and with the core's Luck, one after another from one state, and says where they
first part. Every kind of draw growth makes is in it, in mixed order, so that one draw too many shows at the next.

    uv run python tools/godot/luck_apart.py [--calls 200000] [--seed 1]

numpy's own build for Apple's chips is the pattern: another one may round a step otherwise."""

import argparse
import json
import subprocess
import tempfile
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

CORE = Path(__file__).parents[2] / "godot" / "core"
BUILD = ["clang++", "-std=c++20", "-O2", "-ffp-contract=off", "-I", CORE / "src"]
RULES = [CORE / "src" / "growth" / "luck.cpp", CORE / "src" / "value.cpp"]
MAIN = r"""
#include <cstdio>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>

#include "growth/luck.hpp"

using namespace rail;

int main(int, char** files) {
    std::ifstream calls(files[1]);
    Luck luck(0u);
    for (std::string line; std::getline(calls, line);) {
        std::istringstream words(line);
        std::string name, word;
        words >> name;
        std::vector<double> given;
        while (words >> word) given.push_back(std::stod(word));
        const auto whole = [&](std::size_t at) { return static_cast<int>(given.at(at)); };
        const std::vector<double> chances(given.begin() + (given.empty() ? 0 : 1), given.end());
        const auto tell = [](double one) { std::printf("%.17g ", one); };
        const auto tell_all = [&](const std::vector<int>& all) { for (const int one : all) tell(one); };
        if (name == "seed") luck = Luck(static_cast<std::uint32_t>(given.at(0)));
        if (name == "random") for (int i = 0; i < whole(0); ++i) tell(luck.next());
        if (name == "random_32") for (int i = 0; i < whole(0); ++i) tell(luck.next_float());
        if (name == "integers") for (int i = 0; i < whole(1); ++i) tell(luck.below(static_cast<std::uint32_t>(given[0])));
        if (name == "binomial") for (std::size_t i = 0; i < given.size(); i += 2) tell(luck.binomial(whole(i), given[i + 1]));
        if (name == "poisson") tell(static_cast<double>(luck.poisson(given.at(0))));
        if (name == "permutation") tell_all(luck.permutation(whole(0)));
        if (name == "some_of") tell_all(luck.some_of(whole(0), whole(1)));
        if (name == "some_of_chances") tell_all(luck.some_of(chances, whole(0)));
        if (name == "one_of") tell(luck.one_of(given));
        if (name == "state") {
            const std::string kept = luck.value().json();
            std::cout << std::flush;
            std::printf("%s", kept.c_str());
            luck = Luck(read_json(kept));
        }
        std::printf("\n");
    }
}
"""

Given = list[Any]


def spread(pick: np.random.Generator, low: float, high: float) -> float:
    """A number from low to high, as often small as big."""
    return float(np.exp(pick.uniform(np.log(low), np.log(high))))


def size(pick: np.random.Generator, most: int) -> int:
    return int(pick.integers(0, 4)) if pick.random() < 0.2 else int(spread(pick, 1, most))


def tries_and_chance(pick: np.random.Generator) -> Given:
    tries = size(pick, 100_000)
    way = pick.integers(0, 6)
    if way == 0:
        return [tries, float(pick.choice([0.0, 0.5, 1.0]))]
    if way == 1:
        return [tries, round(float(pick.random()), 2)]
    if way == 2 and tries > 40:  # numpy goes another way past 30 expected
        near = 30 / tries * float(pick.uniform(0.98, 1.02))
        return [tries, near if pick.random() < 0.5 else 1 - near]
    return [tries, float(pick.random()) if way == 3 else spread(pick, 1e-7, 1)]


def mean(pick: np.random.Generator) -> float:
    way = pick.integers(0, 4)
    if way == 0:
        return float(pick.integers(0, 20))
    return float(pick.uniform(9.5, 10.5)) if way == 1 else spread(pick, 1e-4, 1e6)


def chances(pick: np.random.Generator, most: int) -> list[float]:
    drawn = pick.random(1 + size(pick, most)) ** float(pick.uniform(0.2, 8))
    drawn[pick.random(drawn.size) < pick.choice([0.0, 0.3])] = 0.0
    return (drawn / drawn.sum()).tolist() if drawn.sum() else [1.0]


def many_of(pick: np.random.Generator, count: int) -> Given:
    return [count, int(pick.integers(0, count + 1)) if pick.random() < 0.3 else min(count, 12)]


def with_chances(pick: np.random.Generator, most: int) -> Given:
    found = chances(pick, most)
    return [int(pick.integers(0, np.count_nonzero(found) + 1)), *found]


# How many draws in a thousand are of each kind, and what it is asked for.
CALLS: dict[str, tuple[int, Callable[[np.random.Generator], Given]]] = {
    "seed": (2, lambda pick: [int(pick.integers(0, 2**32))]),
    "random": (150, lambda pick: [size(pick, 50)]),
    "random_32": (150, lambda pick: [size(pick, 50)]),
    "integers": (150, lambda pick: [1 + size(pick, 2**31), size(pick, 20)]),
    "binomial": (
        200,
        lambda pick: [n for _ in range(pick.integers(1, 5)) for n in tries_and_chance(pick)],
    ),
    "poisson": (150, lambda pick: [mean(pick)]),
    "permutation": (60, lambda pick: [size(pick, 1000)]),
    "some_of": (80, lambda pick: many_of(pick, size(pick, 3000))),
    "some_of_chances": (20, lambda pick: with_chances(pick, 300)),
    "one_of": (30, lambda pick: chances(pick, 30)),
    "state": (8, lambda pick: []),
}
# Always there: the smallest and the biggest there are, and both sides of where numpy changes its way.
SURE: list[tuple[str, Given]] = [
    *(("permutation", [count]) for count in (0, 1, 2, 1000, 70_000)),
    *(("some_of", [count, 200]) for count in (200, 9_999, 10_000, 10_001, 10_049, 10_050, 50_000)),
    *(("some_of", [count, many]) for count in (12_000, 40_000) for many in (0, 1, 5_000, count)),
    *(("integers", [count, 50]) for count in (1, 2, 3, 2**31 + 1, 2**32 - 1)),
    *(("binomial", [tries, chance]) for tries in (0, 1, 60, 61) for chance in (0.0, 0.5, 1.0)),
    *(("poisson", [mean]) for mean in (0.0, 1e-300, 9.999999999999998, 10.0, 1e9)),
]


def drawn(rng: np.random.Generator, name: str, given: Given) -> Any:
    match name:
        case "random":
            return rng.random(given[0])
        case "random_32":
            return rng.random(given[0], dtype=np.float32)
        case "integers":
            return rng.integers(0, given[0], given[1])
        case "binomial" if len(given) == 2:
            return [rng.binomial(*given)]
        case "binomial":
            return rng.binomial(given[::2], given[1::2])
        case "poisson":
            return [rng.poisson(*given)]
        case "permutation":
            return rng.permutation(given[0])
        case "some_of":
            return rng.choice(given[0], given[1], replace=False)
        case "some_of_chances":
            return rng.choice(len(given) - 1, given[0], replace=False, p=given[1:])
        case "one_of":
            return [rng.choice(len(given), p=given)]
    raise ValueError(name)


def state_of(rng: np.random.Generator) -> dict[str, Any]:
    kept = rng.bit_generator.state
    return {
        "state": parts(kept["state"]["state"]),
        "step": parts(kept["state"]["inc"]),
        "left": kept["uinteger"] if kept["has_uint32"] else None,
    }


def parts(whole: int) -> list[int]:
    return [whole >> by & 0xFFFFFFFF for by in (96, 64, 32, 0)]


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--calls", type=int, default=200_000)
    args.add_argument("--seed", type=int, default=1)
    asked = args.parse_args()
    pick = np.random.default_rng(asked.seed)
    often = np.array([often for often, _ in CALLS.values()])
    names = pick.choice(list(CALLS), asked.calls, p=often / often.sum()).tolist()
    calls = [(name, CALLS[name][1](pick)) for name in names]
    for call in SURE:
        calls.insert(int(pick.integers(len(calls) + 1)), call)
    calls = [("seed", [asked.seed]), *calls, ("state", [])]
    with tempfile.TemporaryDirectory() as folder:
        main_file, program, listed = (Path(folder) / name for name in ("main.cpp", "luck", "calls"))
        main_file.write_text(MAIN)
        subprocess.run([*BUILD, main_file, *RULES, "-o", program], check=True)
        listed.write_text(
            "".join(" ".join(map(str, [name, *given])) + "\n" for name, given in calls)
        )
        told = subprocess.run(
            [program, listed], check=True, stdout=subprocess.PIPE, text=True
        ).stdout
    rng = np.random.default_rng(asked.seed)
    for number, ((name, given), line) in enumerate(zip(calls, told.splitlines(), strict=True)):
        if name == "seed":
            rng = np.random.default_rng(given[0])
            continue
        ours, theirs = (
            (state_of(rng), json.loads(line))
            if name == "state"
            else (np.asarray(drawn(rng, name, given), float).tolist(), [*map(float, line.split())])
        )
        if ours != theirs:
            print(f"draw {number}, {name} of {given}:\n{ours} in numpy,\n{theirs} in the core")
            raise SystemExit(1)
    print(f"{len(calls)} draws", dict(Counter(name for name, _ in calls)), "all the same")


if __name__ == "__main__":
    main()
