"""Begins the same new game in the Python game and in the core, plays it on and says where they part.

    uv run python tools/godot/new_apart.py MAP [--year 1850] [--seed 7] [--difficulty Normal] [--months 12]

MAP is the key of a start map, or "world" for the random place of the seed. The start of either is compared too:
its land, its lots, the names of places and the people there were every year."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent)]

from compare import RAILCORE, parted, run, tell_apart
from mended import mend
from plain import plain
from play import month, notes
from start import start_of

from railroads.newgame import make_game
from railroads.settings import MapChoice, Settings
from railroads.sim.company import Difficulty

# What only the core says in another way: the core keeps every place near, the start of a Python game those used.
NOT_COMPARED = {"building", "trade", "trains", "growth"}
NOTES = ["standing", "growth", "works", "towns", "ports", "money", "company", "tiles"]


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("map")
    args.add_argument("--year", type=int, default=1850)
    args.add_argument("--seed", type=int, default=7)
    args.add_argument("--difficulty", default="Normal")
    args.add_argument("--months", type=int, default=12)
    asked = args.parse_args()
    choices = {choice.start_map.key: choice for choice in MapChoice if choice.start_map}
    mend()
    settings = Settings(
        map=choices.get(asked.map, MapChoice.WORLD),
        seed=asked.seed,
        start_year=asked.year,
        difficulty=Difficulty(asked.difficulty),
        cash=None,
    )
    saved = make_game(settings, report=lambda text: None)
    ours = json.loads(json.dumps(plain(start_of(saved))))
    writers = {name: note for name, note in notes().items() if name in NOTES}

    def noted() -> dict[str, object]:
        return json.loads(json.dumps(plain({name: writers[name](saved) for name in NOTES})))

    lines = [("As play begins", noted())]
    saved.clock.seconds = 0.0
    for _ in range(asked.months):
        saved.clock.months += 1
        month(saved, saved.clock.months)
        lines.append((saved.clock.date, noted()))

    begun = {
        "map": asked.map,
        "seed": asked.seed,
        "start_year": asked.year,
        "difficulty": asked.difficulty,
    }
    questions = [part for name in NOTES for part in ("--ask", f"note_{name}")]
    each = ["--frames", "1", "--months", "1", *questions]
    with tempfile.TemporaryDirectory() as folder:
        start = Path(folder) / "start.json"
        played = run(
            RAILCORE, "--new", json.dumps(begun), "--save", start, *questions, *each * asked.months
        )
        theirs = json.loads(start.read_text())
    told = [json.loads(line) for line in played.splitlines()]
    who = f"{asked.map}, seed {asked.seed}, {asked.year}"
    found = [
        one
        for key in ours
        if key not in NOT_COMPARED
        for one in parted(ours[key], theirs.get(key), key)
    ]
    for at, one, other in found[:12]:
        print(f"{who}: {at}: {str(one)[:100]} in Python, {str(other)[:100]} in the core")
    wrong = len(found)
    for number, (when, line) in enumerate(lines):
        if wrong := wrong + tell_apart(
            f"{who}, {when}", line, told[number * len(NOTES) :][: len(NOTES)], NOTES
        ):
            sys.exit(1)
    print(f"{who}: the same as it begins and for {asked.months} months")


if __name__ == "__main__":
    main()
