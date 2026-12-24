"""Asks the core what the windows ask of the trains, or of the places on the map, and says where it
answers otherwise than the Python game does for the same save.

    uv run python tools/godot/asks_apart.py SAVE.save [--only trains schedule] [--but most worth]
    uv run python tools/godot/asks_apart.py SAVE.save --every-cell --only cell goods_map good_map
        good_in_cell port satisfaction towns supply_lines"""

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parents[1] / "src"), str(HERE)]

from asked import QUESTIONS, Asked
from compare import RAILCORE, parted, run
from plain import plain
from start import opened

CELLS = ("cell", "cells", "calls_cells", "to_cell", "target_cells")
# What the Python game tells in the order it happens to know it: compared by what it is.
UNORDERED: dict[str, Callable[[Any], Any]] = {
    "makers": lambda one: one["kind"],
    "buyers": lambda one: (one["kind"], one["need"]),
    "nearby": lambda one: one["need"],
    "gathers": lambda one: (-round(one["amount"], 6), one["good"]),
    "short": lambda one: (-round(one["amount"], 6), one["good"]),
    "handed": lambda one: (one["good"], one["to"]),
    "supply_lines": lambda one: (one["brings"], one["from"]["cell"], one["to"]["cell"]),
}
SHOWN = 6
# How near what a start keeps only as rounded numbers comes to what the Python game knows.
ROUNDED = 1e-5


def args_of(question: str, key: str) -> dict[str, Any]:
    if question in ("train", "schedule"):
        return {question: key}
    if question == "would_stand":
        schedule, _, engine = key.rpartition(" ")
        return {"schedule": schedule, "engine": engine}
    if question == "route":
        what, _, name = key.partition(" ")
        return {what: name}
    if question in ("cell", "port", "supply_lines", "station_preview"):
        return {"cell": row_first(key)}
    if question == "good_in_cell":
        at, _, good = key.partition(" ")
        return {"cell": row_first(at), "good": good}
    if question == "good_map":
        return {"good": key}
    return {}


def row_first(key: str) -> list[int]:
    return [int(part) for part in key.split(",")][::-1]


def turned(answer: Any, name: str = "") -> Any:
    """An answer with its cells row first, as the core writes them."""
    if isinstance(answer, dict):
        return {k: turned(v, k) for k, v in answer.items()}
    if not isinstance(answer, list):
        return answer
    if name in CELLS and answer and isinstance(answer[0], int):
        return answer[::-1]
    return ordered([turned(one, name) for one in answer], name)


def ordered(answer: list[Any], name: str) -> list[Any]:
    of_dicts = bool(answer) and isinstance(answer[0], dict)
    return sorted(answer, key=UNORDERED[name]) if of_dicts and name in UNORDERED else answer


def in_order(answer: Any, name: str = "") -> Any:
    if isinstance(answer, dict):
        return {k: in_order(v, k) for k, v in answer.items()}
    return ordered(answer, name) if isinstance(answer, list) else answer


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("save", type=Path)
    names = ["trains", "train", "schedules", "schedule", "engines", "would_stand", "route"]
    args.add_argument("--only", nargs="*", default=names)
    args.add_argument("--but", nargs="*", default=[])
    args.add_argument("--every-cell", action="store_true", help="not only a few of the map's")
    asked = args.parse_args()
    game = Asked(opened(asked.save), asked.every_cell)
    calls, ours = [], []
    for question in asked.only:
        found = QUESTIONS[question](game)
        for key, answer in found.items():
            if key or len(found) == 1:
                calls.append((question, args_of(question, key)))
                ours.append(turned(json.loads(json.dumps(plain(answer))), question))
    with tempfile.TemporaryDirectory() as folder:
        start, each = Path(folder) / "start.json", Path(folder) / "each.jsonl"
        run(sys.executable, HERE / "start.py", asked.save, start)
        each.write_text("".join(json.dumps(["ask", *call]) + "\n" for call in calls))
        told = subprocess.run(
            [RAILCORE, start, "--each", each], check=True, stdout=subprocess.PIPE, text=True
        ).stdout
    kinds: Counter[str] = Counter()
    for (question, given), one, line in zip(calls, ours, told.splitlines(), strict=True):
        for at, mine, other in parted(one, in_order(json.loads(line), question), close=ROUNDED):
            parts = [part for part in at.split("/") if part and not part.isdigit()]
            if any(part in asked.but for part in parts):
                continue
            kind = "/".join([question, *parts])
            kinds[kind] += 1
            if kinds[kind] <= SHOWN:
                print(f"{question} {given} {at}: {mine} in Python, {other} in the core")
    print(f"{len(calls)} answers", dict(kinds) or "all the same")


if __name__ == "__main__":
    main()
