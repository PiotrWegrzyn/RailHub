"""Plays the same months from the same save in the Python game and in the core and says where they part.

    uv run python tools/godot/compare.py SAVE.save MONTHS [--only tiles money] [--frames 300]
    [--no-trains] [--no-growth]

Every file in tools/godot/notes/ notes what the Python game has after each month, and the core
answers the question `note_` and its name with the same. Numbers are the same when they are to one
part in a thousand million: sums made in another order part in their last digits. With `--no-growth`
play.py keeps the world as it is, and the core gets a start without the part its growth goes by."""

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
RAILCORE = ROOT / "godot" / "bin" / "railcore"
CLOSE = 1e-9
# Smaller numbers than this may part by as much as it may; growth's chances are too small for that.
SMALL = 1.0
SMALLER = {"growth": 0.0}
SHOWN = 12
LONG = 20


def nothing_like(there: Any) -> Any:
    """What stands for something one of them leaves out, as it comes to nothing."""
    if isinstance(there, dict):
        return {}
    if isinstance(there, list):
        return [nothing_like(one) for one in there]
    return 0.0 if isinstance(there, float) else "nothing"


def parted(
    ours: Any, theirs: Any, at: str = "", close: float = CLOSE, small: float = SMALL
) -> Iterator[tuple[str, Any, Any]]:
    """Every place where what the Python game has, `ours`, is not what the core has, to `close`."""
    if isinstance(ours, dict) and isinstance(theirs, dict):
        for name in ours | theirs:
            nothing = nothing_like(ours[name] if name in ours else theirs[name])
            here = (ours.get(name, nothing), theirs.get(name, nothing))
            yield from parted(*here, f"{at}/{name}", close, small)
    elif isinstance(ours, list) and isinstance(theirs, list) and len(ours) == len(theirs):
        for number, (one, other) in enumerate(zip(ours, theirs, strict=True)):
            yield from parted(one, other, f"{at}/{number}", close, small)
    elif isinstance(ours, int | float) and isinstance(theirs, int | float):
        if abs(ours - theirs) > close * max(small, abs(ours), abs(theirs)):
            yield at, ours, theirs
    elif ours != theirs:
        yield at, ours, theirs


def by_cell(growth: dict[str, Any]) -> dict[str, Any]:
    """The note of growth with what it lists of cells under each of them, whatever their order."""
    served = {
        name: {str(cell): points for cell, points in cells}
        for name, cells in growth["odds"]["served"].items()
    }
    starving = {f"{kind} {cell}": counted for kind, cell, *counted in growth["starving"]}
    return growth | {"odds": growth["odds"] | {"served": served}, "starving": starving}


def shown(ours: Any, theirs: Any) -> tuple[str, str]:
    """Both in words, of long lists only what the other hasn't."""
    if isinstance(ours, list) and isinstance(theirs, list) and max(len(ours), len(theirs)) > LONG:
        here, there = Counter(map(json.dumps, ours)), Counter(map(json.dumps, theirs))
        return ", ".join(here - there) or "no more", ", ".join(there - here) or "no more"
    return str(ours), str(theirs)


def tell_apart(
    when: str, ours: dict[str, Any], told: list[Any], names: list[str], close: float = CLOSE
) -> int:
    """Prints where the notes of one moment part, what the core `told` in the order of the names; how many
    places."""
    wrong = 0
    for name, theirs in zip(names, told, strict=True):
        both = [ours[name], theirs]
        if name == "growth":
            both = [by_cell(one) for one in both]
        found = list(parted(*both, name, close, SMALLER.get(name, SMALL)))
        wrong += len(found)
        if found:
            print(f"{when}: {name} parts in {len(found)} places")
            for at, *apart in found[:SHOWN]:
                one, other = shown(*apart)
                print(f"    {at}: {one} in Python, {other} in the core")
    return wrong


def run(*command: str | Path) -> str:
    return subprocess.run(
        [str(one) for one in command], check=True, stdout=subprocess.PIPE, text=True
    ).stdout


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("save", type=Path)
    args.add_argument("months", type=int)
    args.add_argument("--only", nargs="*", default=[])
    args.add_argument("--frames", type=int, default=300)
    args.add_argument("--no-trains", action="store_true")
    args.add_argument("--no-growth", action="store_true")
    asked = args.parse_args()
    names = asked.only or sorted(path.stem for path in (HERE / "notes").glob("*.py"))
    if asked.no_growth:
        names = [name for name in names if name != "growth"]
    with tempfile.TemporaryDirectory() as folder:
        start, played = Path(folder) / "start.json", Path(folder) / "played.jsonl"
        run(sys.executable, HERE / "start.py", asked.save, start)
        begun = json.loads(start.read_text())
        if asked.no_trains:
            begun["trains"]["trains"] = []
        if asked.no_growth:
            del begun["growth"]
        start.write_text(json.dumps(begun))
        run(
            *(sys.executable, HERE / "play.py", asked.save, str(asked.months), played),
            *("--frames", str(asked.frames)),
            *(["--no-trains"] if asked.no_trains else []),
            *(["--no-growth"] if asked.no_growth else []),
        )
        ours = [json.loads(line) for line in played.read_text().splitlines()]
        month = ["--months", "1", *(part for name in names for part in ("--ask", f"note_{name}"))]
        told = [
            json.loads(line)
            for line in run(
                RAILCORE, start, "--frames", str(asked.frames), *month * asked.months
            ).splitlines()
        ]
    for number, line in enumerate(ours):
        if tell_apart(line["date"], line, told[number * len(names) :][: len(names)], names):
            sys.exit(1)
    print(f"{asked.months} months the same: {', '.join(names)}")


if __name__ == "__main__":
    main()
