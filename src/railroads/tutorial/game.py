"""The tutorial's game: the place's buildings put up as they are drawn (railroads.tutorial.place),
with nothing grown from a seed, so it starts the same every time. A chapter after the first starts
with the railway the first one builds already running."""

import numpy as np

from railroads.saves import SavedGame
from railroads.settings import MapChoice, Settings
from railroads.sim.clock import GameClock
from railroads.sim.constructions import Constructions
from railroads.sim.finance import START_CASH
from railroads.sim.game import Game
from railroads.sim.goods import Good, Mix
from railroads.sim.stats import History
from railroads.sim.trains import Stop
from railroads.tutorial.place import (
    ASHFORD,
    ASHFORD_STATION,
    BROOKBY_STATION,
    START_YEAR,
    buildings,
    place_map,
    start_lots,
    start_map,
    station_names,
)
from railroads.tutorial.steps import BOARDS, CHAPTERS, SHARING, Tutorial

SETTINGS = Settings(seed=0, map=MapChoice.TUTORIAL, start_year=START_YEAR)
# The random numbers the tutorial's months grow by, the same every time.
SEED = 1850
# The view opens on Ashford, close enough to see its houses.
OPENING_ZOOM = 4


# How many months the railway has run when a later chapter starts, so that Ashford's station holds
# goods and the first trains have paid, and in how many moves its trains run a month.
MONTHS_RUN = 3
TRAIN_STEPS = 100
# How many it has run when the chapter on supply and demand starts: the new year and its cards are
# two months off.
MONTHS_TO_CARDS = 10


def make_tutorial(chapter: int = 0) -> SavedGame:
    """A new tutorial game, ready to play from the start of a chapter of CHAPTERS."""
    place = place_map()
    tile_map = start_map(place)
    constructions = Constructions(tile_map)
    for building in buildings():
        constructions.build(building)
    game = Game(
        constructions, start_year=START_YEAR, history=History(), names=station_names(tile_map)
    )
    game.finances.cash = START_CASH
    game.lots = start_lots()
    game.lots.offer(place)
    game.begin_history()
    clock = GameClock(first_year=START_YEAR)
    rng = np.random.default_rng(SEED)
    if chapter:
        build_railway(game)
        for _ in range(MONTHS_TO_CARDS if CHAPTERS[chapter].steps is BOARDS else MONTHS_RUN):
            for _ in range(TRAIN_STEPS):
                game.time_passed(1 / TRAIN_STEPS)
            clock.months += 1
            game.month(rng, clock.date)
    x, y = tile_map.grid.center(*ASHFORD)
    return SavedGame(
        game,
        clock,
        rng,
        "Tutorial",
        SETTINGS,
        camera=(float(x), float(y), OPENING_ZOOM),
        tutorial=Tutorial(step=CHAPTERS[chapter].first, start=CHAPTERS[chapter].first),
    )


def build_railway(game: Game) -> None:
    """Builds what the player builds in the first chapter: a station in each town, track between
    them and a train with a car of three goods out and passengers both ways."""
    game.build_station(ASHFORD_STATION)
    game.build_station(BROOKBY_STATION)
    game.lay_track(ASHFORD_STATION, BROOKBY_STATION)
    schedules = game.railway.schedules
    schedule = schedules.new()
    schedule.stops[:] = [
        Stop(ASHFORD_STATION, [Mix((Good.WHEAT, *SHARING)), Good.PASSENGERS]),
        Stop(BROOKBY_STATION, [Good.PASSENGERS, Good.MAIL]),
    ]
    schedules.settle(schedule, replan=True)
    game.railway.buy(schedule=schedule)
