"""Plays the Python game from a save with its growth switched off, as the core plays the same start,
and writes down what happened month by month: a line of JSON for each month, for the core's own months
to be compared with.

    uv run python tools/godot/play.py SAVE.save MONTHS OUT.jsonl [--frames 300] [--no-trains]

No building comes up, merges, starves or gives way, no news happens and no forest changes. Trains run
in `--frames` equal steps a month: the core compared with it has to be given the same ones
(railcore --frames). Every file in tools/godot/notes/ writes one key of each line, named after it,
from its `note(saved)`: a session adds what it compares as a file of its own there. With
`--no-trains` every train is gone from the start; tools/godot/compare.py plays both and compares."""

import argparse
import importlib
import json
import sys
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent)]

from plain import plain  # noqa: E402
from start import opened  # noqa: E402

from railroads.saves import SavedGame  # noqa: E402
from railroads.sim.clock import MONTHS_PER_YEAR  # noqa: E402
from railroads.sim.company import company_value  # noqa: E402
from railroads.sim.steps import finish  # noqa: E402

NOTES = Path(__file__).parent / "notes"


def month(saved: SavedGame) -> None:
    """A month of Game.month_steps and Growth.month_steps without what makes the world grow."""
    game, growth, railway = saved.game, saved.game.growth, saved.game.railway
    growth._crowd_out = lambda: set()
    growth._die_out = lambda trade: set()
    growth._raise_buildings = lambda: set()
    growth._months += 1
    begun = growth.months % MONTHS_PER_YEAR
    if begun == 0:
        growth.history.close_year(growth.year - 1, len(railway.stations()), growth.population())
        railway.new_year(growth.year)
    finish(growth._trade_steps())
    game.goal.begin_month(growth.year, begun, company_value(railway))
    if begun == 0:
        game._cool(growth.year)
    railway.tile_news.clear()


def notes() -> dict[str, Callable[[SavedGame], object]]:
    names = sorted(path.stem for path in NOTES.glob("*.py"))
    return {name: importlib.import_module(f"notes.{name}").note for name in names}


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("save", type=Path)
    args.add_argument("months", type=int)
    args.add_argument("out", type=Path)
    args.add_argument("--frames", type=int, default=300)
    args.add_argument("--no-trains", action="store_true")
    asked = args.parse_args()
    saved = opened(asked.save)
    if asked.no_trains:
        saved.game.railway.trains.clear()
    saved.clock.seconds = 0.0
    writers = notes()
    began = time.time()
    # A save made while the player picked the cards of a new year: its month has turned already.
    for _ in saved.waiting:
        month(saved)
    saved.waiting = ()
    with asked.out.open("w") as out:
        for _ in range(asked.months):
            for _ in range(asked.frames):
                saved.game.time_passed(1 / asked.frames)
            saved.clock.months += 1
            month(saved)
            line = {"date": saved.clock.date} | {k: note(saved) for k, note in writers.items()}
            out.write(json.dumps(plain(line), ensure_ascii=False) + "\n")
    print(f"{asked.months} months to {saved.clock.date} in {time.time() - began:.1f} s")


if __name__ == "__main__":
    main()
