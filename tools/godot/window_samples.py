"""Writes answers to the windows' questions (godot/core/API.md) out of real games of the Python
version into godot/game/windows/samples/<early|late>/<question>.json, for the windows to show where
the core has no answer yet and for the core to be checked against. An answer is kept under what was
asked: the arguments one after another, a cell as "column,row", nothing for a question without any.

    uv run python tools/godot/window_samples.py FOLDER [QUESTION ...]

FOLDER holds early.save and late.save."""

import json
import sys
import zlib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent)]

from asked import QUESTIONS, Asked  # noqa: E402

from railroads.saves import MAGIC, unpickled  # noqa: E402

OUT = ROOT / "godot" / "game" / "windows" / "samples"
GAMES = ("early", "late")


def saved(path: Path) -> Any:
    raw = path.read_bytes()[len(MAGIC) :]
    return unpickled(zlib.decompress(raw[raw.index(b"\n") + 1 :]))


def rounded(told: Any) -> Any:
    if isinstance(told, float):
        whole = round(told, 4)
        return int(whole) if whole == int(whole) else whole
    if isinstance(told, dict):
        return {str(key): rounded(value) for key, value in told.items()}
    if isinstance(told, list | tuple):
        return [rounded(value) for value in told]
    return told


def main() -> None:
    folder, wanted = Path(sys.argv[1]), sys.argv[2:]
    for name in GAMES:
        asked = Asked(saved(folder / f"{name}.save"))
        out = OUT / name
        out.mkdir(parents=True, exist_ok=True)
        for question, answers in QUESTIONS.items():
            if wanted and question not in wanted:
                continue
            told = json.dumps(rounded(answers(asked)), separators=(",", ":"), ensure_ascii=False)
            (out / f"{question}.json").write_text(told + "\n")
            print(f"{name} {question}: {len(told):,} letters")


if __name__ == "__main__":
    main()
