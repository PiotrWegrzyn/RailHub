"""Asks the core what the windows ask of the trains and says where it answers otherwise than the
Python game does for the same save.

    uv run python tools/godot/asks_apart.py SAVE.save [--only trains schedule] [--but most worth]"""

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parents[1] / "src"), str(HERE)]

from asked import QUESTIONS, Asked  # noqa: E402
from compare import RAILCORE, parted, run  # noqa: E402
from plain import plain  # noqa: E402
from start import opened  # noqa: E402

CELLS = ("cell", "calls_cells")
SHOWN = 6


def args_of(question: str, key: str) -> dict[str, str]:
    if question in ("train", "schedule"):
        return {question: key}
    if question == "would_stand":
        schedule, _, engine = key.rpartition(" ")
        return {"schedule": schedule, "engine": engine}
    if question == "route":
        what, _, name = key.partition(" ")
        return {what: name}
    return {}


def turned(answer: Any, name: str = "") -> Any:
    """An answer with its cells row first, as the core writes them."""
    if isinstance(answer, dict):
        return {k: turned(v, k) for k, v in answer.items()}
    if name in CELLS and answer and isinstance(answer[0], int):
        return answer[::-1]
    if isinstance(answer, list):
        return [turned(one, name) for one in answer]
    return answer


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("save", type=Path)
    names = ["trains", "train", "schedules", "schedule", "engines", "would_stand", "route"]
    args.add_argument("--only", nargs="*", default=names)
    args.add_argument("--but", nargs="*", default=[])
    asked = args.parse_args()
    game = Asked(opened(asked.save))
    calls, ours = [], []
    for question in asked.only:
        found = QUESTIONS[question](game)
        for key, answer in found.items():
            if key or len(found) == 1:
                calls.append((question, args_of(question, key)))
                ours.append(turned(json.loads(json.dumps(plain(answer)))))
    with tempfile.TemporaryDirectory() as folder:
        start, each = Path(folder) / "start.json", Path(folder) / "each.jsonl"
        run(sys.executable, HERE / "start.py", asked.save, start)
        each.write_text("".join(json.dumps(["ask", *call]) + "\n" for call in calls))
        told = subprocess.run([RAILCORE, start, "--each", each], stdout=subprocess.PIPE, text=True).stdout
    kinds: Counter[str] = Counter()
    for (question, given), one, line in zip(calls, ours, told.splitlines(), strict=True):
        for at, mine, other in parted(one, json.loads(line)):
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
