"""Plays the Python game from a save with its growth switched off, as the core plays the same start,
and writes down what happened month by month: a line of JSON for each month, for the core's own months
to be compared with.

    uv run python tools/godot/play.py SAVE.save MONTHS OUT.jsonl [--frames 300] [--no-trains]
    [--no-trade]

No building comes up, merges, starves or gives way, history brings only its news and no forest changes. Trains run
in `--frames` equal steps a month: the core compared with it has to be given the same ones
(railcore --frames). Every file in tools/godot/notes/ writes one key of each line, named after it,
from its `note(saved)`: a session adds what it compares as a file of its own there. With
`--no-trains` every train is gone from the start, and with `--no-trade` buildings make and take
nothing; tools/godot/compare.py plays both and compares."""

import argparse
import importlib
import json
import sys
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent)]

import numpy as np
from plain import plain
from start import opened

from railroads.saves import SavedGame
from railroads.sim import happenings
from railroads.sim.clock import MONTHS_PER_YEAR
from railroads.sim.company import News, company_value
from railroads.sim.finance import track_upkeep
from railroads.sim.railway import Railway
from railroads.sim.steps import finish

NOTES = Path(__file__).parent / "notes"


def still_history(saved: SavedGame) -> None:
    """Lets history bring its news and prices but put up and pull down nothing."""
    happenings.new_garrisons = lambda growth, rng: set()
    happenings.disband = lambda growth, rng: set()
    happenings.fell_towers = lambda growth, count: set()
    happenings.Happenings._open_gun_factories = lambda self, growth: set()
    growth = saved.game.growth
    if growth.happenings is None:
        saved.game.begin_history()


def month(saved: SavedGame, trade: bool = True) -> None:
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
    if trade:
        finish(growth._trade_steps())
    else:
        railway.year = growth.year
        railway.finances.close_month(railway.year)
        railway._supply_facilities()
        upkeep = sum(railway.station_upkeep(station) for station in railway.stations())
        railway.finances.spend(upkeep, "station upkeep")
        railway.finances.spend(track_upkeep(railway.constructions.track()), "track upkeep")
        railway.finances.spend(railway.crew_wages(), "crew wages")
    growth.happenings.months(growth, growth.months, growth.months, np.random.default_rng(0))
    game.goal.begin_month(growth.year, begun, company_value(railway))
    if begun == 0:
        game._cool(growth.year)
    game.headlines = growth.happenings.take()
    game.goal.news += [
        News(one.title, "\n".join((one.story, "", *one.changes)), bad=True)
        for one in game.headlines
        if one.big
    ]
    game.goal.news += [News("A new era", news) for news in railway.tile_news]
    railway.tile_news.clear()


def hold_trade(railway: Railway) -> None:
    """Lets trains unload at a station without the buildings around it taking anything at once."""
    towns = {station: railway.town_of(station) for station in railway.stations()}
    railway.town_of = towns.__getitem__
    railway.station_trade = None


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
    args.add_argument("--no-trade", action="store_true")
    asked = args.parse_args()
    saved = opened(asked.save)
    if asked.no_trains:
        saved.game.railway.trains.clear()
    still_history(saved)
    if asked.no_trade:
        hold_trade(saved.game.railway)
    # A save from before a building's passengers changed still counts the old ones.
    saved.game.growth.towns.sending[:] = saved.game.growth.sending()
    saved.clock.seconds = 0.0
    writers = notes()
    began = time.time()
    # A save made while the player picked the cards of a new year: its month has turned already.
    for _ in saved.waiting:
        month(saved, not asked.no_trade)
    saved.waiting = ()
    with asked.out.open("w") as out:
        for _ in range(asked.months):
            for _ in range(asked.frames):
                saved.game.time_passed(1 / asked.frames)
            saved.clock.months += 1
            month(saved, not asked.no_trade)
            line = {"date": saved.clock.date} | {k: note(saved) for k, note in writers.items()}
            out.write(json.dumps(plain(line), ensure_ascii=False) + "\n")
    print(f"{asked.months} months to {saved.clock.date} in {time.time() - began:.1f} s")


if __name__ == "__main__":
    main()
