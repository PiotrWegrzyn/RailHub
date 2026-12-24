"""Plays a start frame by frame in the core, once straight on and once paused in between again and again, and says what came
out differently: nothing should, as a pause stops everything where it is.

    uv run python tools/godot/pauses_apart.py START.json [--seconds 40] [--pauses 60] [--seed 1]
"""

import argparse
import json
import random
import subprocess
import tempfile
from pathlib import Path
from typing import Any

CORE = Path(__file__).resolve().parents[2] / "godot" / "bin" / "railcore"
FRAME = "0.05"
ASKED = ("note_trains", "note_money", "note_stations", "note_works", "note_schedules")
NEWS_EVERY = 10
SPRING = 2


def railcore(start: Path, steps: list[str]) -> list[Any]:
    done = subprocess.run([CORE, start, *steps], capture_output=True, text=True, check=True)
    return [json.loads(line) for line in done.stdout.splitlines()]


def in_spring(start: Path, folder: Path) -> Path:
    """The start played on to a month when no cards wait to be picked, or time would stand still."""
    months = json.loads(start.read_text())["clock"]["months"]
    made = folder / "spring.json"
    railcore(start, ["--months", str((SPRING - months) % 12 or 12), "--save", str(made)])
    return made


def played(start: Path, frames: int, pauses: set[int]) -> list[Any]:
    steps: list[str] = []
    for frame in range(frames):
        if frame in pauses:
            steps += ["--paused", FRAME, "--paused", FRAME]
        if frame % NEWS_EVERY == 0:
            steps += ["--act", "read_news"]
        steps += ["--seconds", FRAME]
    for name in ASKED:
        steps += ["--ask", name]
    return railcore(start, steps)[-len(ASKED) :]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("start", type=Path)
    parser.add_argument("--seconds", type=float, default=40.0)
    parser.add_argument("--pauses", type=int, default=60)
    parser.add_argument("--seed", type=int, default=1)
    given = parser.parse_args()
    frames = round(given.seconds / float(FRAME))
    pauses = set(random.Random(given.seed).sample(range(frames), min(given.pauses, frames)))
    with tempfile.TemporaryDirectory() as folder:
        start = in_spring(given.start, Path(folder))
        begun = railcore(start, ["--ask", "note_trains"])[0]
        straight, broken = played(start, frames, set()), played(start, frames, pauses)
    apart = [name for name, a, b in zip(ASKED, straight, broken, strict=True) if a != b]
    trains, others = straight[0], broken[0]
    for name in [name for name in trains if trains[name] != others.get(name)][:5]:
        for key in [key for key in trains[name] if trains[name][key] != others[name][key]]:
            print(f"  {name}: {key} {trains[name][key]!r} {others[name][key]!r}"[:160])
    moved = sum(begun[name]["along"] != trains[name]["along"] for name in begun)
    print(
        f"{len(trains)} trains, {moved} on their way, {len(pauses)} pauses in {given.seconds:g} s:",
        ", ".join(apart) or "the same",
    )


if __name__ == "__main__":
    main()
