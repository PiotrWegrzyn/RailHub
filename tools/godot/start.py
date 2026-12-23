"""Writes a game of the Python version as a start the Godot version opens: the land, what is built
on it, the date, and what each part of the rules needs to go on from there.

    uv run python tools/godot/start.py SAVE.save godot/data/starts/poland-1868.json
    uv run python tools/godot/start.py --new poland --year 1850 --seed 7 godot/data/starts/poland-1850.json

Every file in tools/godot/parts/ writes one key of the start, named after it, from its
`part(saved)`: a session adds what its rules need as a file of its own there."""

import argparse
import importlib
import json
import sys
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent)]

from plain import plain  # noqa: E402

from railroads import saves  # noqa: E402
from railroads.newgame import make_game  # noqa: E402
from railroads.settings import MapChoice, Settings  # noqa: E402


def opened(path: Path) -> saves.SavedGame:
    header, packed = path.read_bytes()[len(saves.MAGIC) :].split(b"\n", 1)
    found = json.loads(header)
    if found["format"] != saves.SAVE_FORMAT:
        raise SystemExit(f"{path} is in format {found['format']}, not {saves.SAVE_FORMAT}")
    saved = saves.unpickled(zlib.decompress(packed))
    assert isinstance(saved, saves.SavedGame)
    return saved


def start_of(saved: saves.SavedGame) -> dict[str, object]:
    found: dict[str, object] = {"title": saved.title}
    for path in sorted((Path(__file__).parent / "parts").glob("*.py")):
        module = importlib.import_module(f"parts.{path.stem}")
        found[path.stem] = plain(module.part(saved))
    return found


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("save", nargs="?", type=Path)
    args.add_argument("out", type=Path)
    args.add_argument("--new", choices=[m.name.lower() for m in MapChoice])
    args.add_argument("--year", type=int, default=1850)
    args.add_argument("--seed", type=int, default=7)
    asked = args.parse_args()
    began = time.time()
    if asked.new:
        choice = MapChoice[asked.new.upper()]
        saved = make_game(Settings(map=choice, seed=asked.seed, start_year=asked.year))
    else:
        saved = opened(asked.save)
    start = start_of(saved)
    asked.out.parent.mkdir(parents=True, exist_ok=True)
    text = ",\n".join(
        f"{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, separators=(',', ':'))}"
        for k, v in start.items()
    )
    asked.out.write_text("{\n" + text + "\n}\n")
    size = asked.out.stat().st_size / 1e6
    print(f"{saved.title}, {saved.clock.date}: {size:.1f} MB in {time.time() - began:.0f} s")


if __name__ == "__main__":
    main()
