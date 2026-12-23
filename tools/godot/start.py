"""Writes a game of the Python version as a start the Godot version opens: the land, what is built
on it, the date, and what each part of the rules needs to go on from there.

    uv run python tools/godot/start.py SAVE.save godot/data/starts/poland-1868.json
    uv run python tools/godot/start.py --new poland --year 1850 --seed 7 godot/data/starts/new-poland-1850.json

Every file in tools/godot/parts/ writes one key of the start, named after it, from its
`part(saved)`: a session adds what its rules need as a file of its own there. Land is for sale round a
start where places.py wrote a file of the start's name into godot/data/places before."""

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

PLACES = ROOT / "godot" / "data" / "places"


def opened(path: Path) -> saves.SavedGame:
    header, packed = path.read_bytes()[len(saves.MAGIC) :].split(b"\n", 1)
    found = json.loads(header)
    if found["format"] != saves.SAVE_FORMAT:
        raise SystemExit(f"{path} is in format {found['format']}, not {saves.SAVE_FORMAT}")
    saved = saves.unpickled(zlib.decompress(packed))
    assert isinstance(saved, saves.SavedGame)
    return saved


def start_of(saved: saves.SavedGame, place: str = "") -> dict[str, object]:
    """The start, with land for sale round it if there is a `place` of that name."""
    found: dict[str, object] = {"title": saved.title}
    for path in sorted((Path(__file__).parent / "parts").glob("*.py")):
        module = importlib.import_module(f"parts.{path.stem}")
        found[path.stem] = plain(module.part(saved))
    lots = found["lots"]
    if isinstance(lots, dict) and (PLACES / f"{place}.json").exists():
        lots["place"] = place
    return found


def game_asked_for(args: argparse.ArgumentParser) -> tuple[saves.SavedGame, argparse.Namespace]:
    """The game a command line names, a save or a new one, with the rest of what it says."""
    args.add_argument("save", nargs="?", type=Path)
    args.add_argument("out", type=Path)
    args.add_argument("--new", choices=[m.name.lower() for m in MapChoice])
    args.add_argument("--year", type=int, default=1850)
    args.add_argument("--seed", type=int, default=7)
    asked = args.parse_args()
    if not asked.new:
        return opened(asked.save), asked
    choice = MapChoice[asked.new.upper()]
    return make_game(Settings(map=choice, seed=asked.seed, start_year=asked.year)), asked


def written(path: Path, value: dict[str, object]) -> float:
    """Writes it as JSON, a key a line; returns how many megabytes it takes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = ",\n".join(
        f"{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, separators=(',', ':'))}"
        for k, v in value.items()
    )
    path.write_text("{\n" + text + "\n}\n")
    return path.stat().st_size / 1e6


def main() -> None:
    began = time.time()
    saved, asked = game_asked_for(argparse.ArgumentParser())
    size = written(asked.out, start_of(saved, asked.out.stem))
    print(f"{saved.title}, {saved.clock.date}: {size:.1f} MB in {time.time() - began:.0f} s")


if __name__ == "__main__":
    main()
