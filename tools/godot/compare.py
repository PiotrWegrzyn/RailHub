"""Plays the same months from the same save in the Python game and in the core and says where they part.

    uv run python tools/godot/compare.py SAVE.save MONTHS [--only tiles money] [--no-trains] [--no-trade]

Every file in tools/godot/notes/ notes what the Python game has after each month, and the core
answers the question `note_` and its name with the same. Numbers are the same when they are to one
part in a thousand million: sums made in another order part in their last digits."""

import argparse
import json
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
RAILCORE = ROOT / "godot" / "bin" / "railcore"
CLOSE = 1e-9
SHOWN = 12


def parted(ours: Any, theirs: Any, at: str = "") -> Iterator[tuple[str, Any, Any]]:
    """Every place where what the Python game has, `ours`, is not what the core has."""
    if isinstance(ours, dict) and isinstance(theirs, dict):
        for name in ours | theirs:
            if name not in ours or name not in theirs:
                yield f"{at}/{name}", ours.get(name, "nothing"), theirs.get(name, "nothing")
            else:
                yield from parted(ours[name], theirs[name], f"{at}/{name}")
    elif isinstance(ours, list) and isinstance(theirs, list) and len(ours) == len(theirs):
        for number, (one, other) in enumerate(zip(ours, theirs, strict=True)):
            yield from parted(one, other, f"{at}/{number}")
    elif isinstance(ours, int | float) and isinstance(theirs, int | float):
        if abs(ours - theirs) > CLOSE * max(1.0, abs(ours), abs(theirs)):
            yield at, ours, theirs
    elif ours != theirs:
        yield at, ours, theirs


def run(*command: str | Path) -> str:
    return subprocess.run(
        [str(one) for one in command], check=True, stdout=subprocess.PIPE, text=True
    ).stdout


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("save", type=Path)
    args.add_argument("months", type=int)
    args.add_argument("--only", nargs="*", default=[])
    args.add_argument("--no-trains", action="store_true")
    args.add_argument("--no-trade", action="store_true")
    asked = args.parse_args()
    names = asked.only or sorted(path.stem for path in (HERE / "notes").glob("*.py"))
    with tempfile.TemporaryDirectory() as folder:
        start, played = Path(folder) / "start.json", Path(folder) / "played.jsonl"
        run(sys.executable, HERE / "start.py", asked.save, start)
        if asked.no_trains:
            begun = json.loads(start.read_text())
            begun["trains"]["trains"] = []
            start.write_text(json.dumps(begun))
        run(
            *(sys.executable, HERE / "play.py", asked.save, str(asked.months), played),
            *(["--no-trains"] if asked.no_trains else []),
            *(["--no-trade"] if asked.no_trade else []),
        )
        ours = [json.loads(line) for line in played.read_text().splitlines()]
        month = ["--months", "1", *(part for name in names for part in ("--ask", f"note_{name}"))]
        told = [
            json.loads(line) for line in run(RAILCORE, start, *month * asked.months).splitlines()
        ]
    wrong = 0
    for number, line in enumerate(ours):
        for place, name in enumerate(names):
            found = list(parted(line[name], told[number * len(names) + place], name))
            wrong += len(found)
            if found:
                print(f"{line['date']}: {name} parts in {len(found)} places")
                for at, one, other in found[:SHOWN]:
                    print(f"    {at}: {one} in Python, {other} in the core")
        if wrong:
            sys.exit(1)
    print(f"{asked.months} months the same: {', '.join(names)}")


if __name__ == "__main__":
    main()
