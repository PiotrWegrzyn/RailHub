"""Start a new game: on one of the baked maps of real places (railroads.maps.START_MAPS) or on a
map of a random, mostly-land spot in the world, with the towns grown from HISTORY_START to the
year play begins."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from railroads import maps
from railroads.mapgen import world_files
from railroads.mapgen.generate import generate_map
from railroads.mapgen.place_map import PlaceMap
from railroads.mapgen.presets import NATURAL_EARTH_SOURCE, real_world_strategies
from railroads.mapgen.seeding import play_begins, seed_steps
from railroads.mapgen.start import StartRegion, pick_start_bounds
from railroads.mapgen.streams import HYDRORIVERS_SOURCE
from railroads.mapgen.terrain_tiles import SOURCE as TERRAIN_TILES_SOURCE
from railroads.saves import SavedGame
from railroads.settings import MapChoice, Settings
from railroads.sim.clock import (
    END_YEAR,
    FIRST_RAILWAY_YEAR,
    HISTORY_START,
    MONTHS_PER_YEAR,
    GameClock,
)
from railroads.sim.company import PRICE_FACTORS, START_CASHES, Goal
from railroads.sim.constructions import Constructions
from railroads.sim.game import Game, place_names
from railroads.sim.geo import Bounds, describe_lonlat
from railroads.sim.grids import KM_PER_CELL, HexGrid
from railroads.sim.lots import Lots
from railroads.sim.novelties import Novelties
from railroads.sim.stats import History
from railroads.sim.steps import Steps, finish
from railroads.sim.tilemap import TileMap
from railroads.sim.tiles import activate, active
from railroads.tutorial import place as tutorial_place

# The source data the tools build the world's files from (railroads.mapgen.world_files); the game
# itself reads only those.
DATA_DIR = Path(__file__).resolve().parents[2] / "data"
ELEVATION_DB = DATA_DIR / "elevation.sqlite"
# Play can't begin before this year; START_YEAR is the start suggested.
EARLIEST_START_YEAR = FIRST_RAILWAY_YEAR
START_REGION = StartRegion()
MAP_WIDTH_KM = 537.0
MAP_HEIGHT_KM = 537.0


def allowed_start_year(year: int) -> int:
    """The nearest year play can begin in: from EARLIEST_START_YEAR to the year before
    END_YEAR."""
    return min(max(year, EARLIEST_START_YEAR), END_YEAR - 1)


def world_maps_available() -> bool:
    """Whether the data for maps of random places in the world is here, or can be downloaded."""
    return world_files.world() is not None


# The day of January a new game begins on: late, so that its first month turns soon after the player
# sets time going.
START_DAY = 30


@dataclass(frozen=True)
class NewGame:
    seed: int
    bounds: Bounds
    tile_map: TileMap

    @property
    def place(self) -> str:
        return describe_lonlat(*self.bounds.center)


def start_new_game(
    seed: int, region: StartRegion = START_REGION, report: Callable[[str], None] = print
) -> NewGame:
    world = world_files.world()
    if world is None:
        raise FileNotFoundError(
            f"No world data at {world_files.WORLD_DIR}. "
            "Build it with: uv run python tools/build_world_files.py"
        )
    rng = np.random.default_rng(seed)
    bounds = pick_start_bounds(
        rng, region, MAP_WIDTH_KM, MAP_HEIGHT_KM, maps.world_land().land_share
    )
    report(f"Starting at {describe_lonlat(*bounds.center)}")
    report("Loading the land there")
    shapes = world.natural_earth(bounds)
    elevation = world.elevation_for(bounds)
    strategies = real_world_strategies(shapes, elevation, seed, world.streams(bounds))
    report("Building the map")
    tile_map = generate_map(
        f"Seed {seed}",
        bounds,
        HexGrid.covering(bounds.width_km, bounds.height_km, KM_PER_CELL),
        strategies,
        (TERRAIN_TILES_SOURCE, NATURAL_EARTH_SOURCE, HYDRORIVERS_SOURCE),
    )
    return NewGame(seed, bounds, tile_map)


# The maps of the places games were started on, by map and seed (place_map).
_PLACES: dict[tuple[MapChoice, int], PlaceMap] = {}


def place_map(settings: Settings) -> PlaceMap:
    """The map of the place a game with these settings plays on, whose middle the game starts
    on and whose lots around it the player can buy (railroads.sim.lots): the baked map, or the
    map of the random place the seed picks, made again when first asked for, with the real world
    around it as far as it is asked for (railroads.mapgen.place_map). The tutorial's made-up
    place has only sea around it."""
    key = (settings.map, settings.seed)
    if key not in _PLACES:
        baked = settings.map.start_map
        if settings.map == MapChoice.TUTORIAL:
            _PLACES[key] = PlaceMap(tutorial_place.place_map())
        elif baked is not None:
            _PLACES[key] = _around(maps.load(baked.key, "hex"), maps.BAKE_SEED)
        else:
            middle = start_new_game(settings.seed, report=lambda text: None).tile_map
            _PLACES[key] = _around(middle, settings.seed)
    return _PLACES[key]


def _around(middle: TileMap, seed: int) -> PlaceMap:
    return PlaceMap(middle, world_files.world(), seed)


def make_game(
    settings: Settings,
    report: Callable[[str], None] = print,
    progress: Callable[[float], None] = lambda done: None,
    look: Callable[[Constructions, int], None] = lambda constructions, year: None,
) -> SavedGame:
    """A new game with these settings, its towns grown and ready to play, beginning in the
    nearest year play can begin in; `progress` hears the share of the towns' history grown and
    `look` sees the buildings as they grow (railroads.mapgen.seeding.seed_steps)."""
    return finish(make_game_steps(settings, report, progress, look))


def make_game_steps(
    settings: Settings,
    report: Callable[[str], None] = print,
    progress: Callable[[float], None] = lambda done: None,
    look: Callable[[Constructions, int], None] = lambda constructions, year: None,
) -> Steps[SavedGame]:
    """make_game in steps, telling `progress` the share of the towns' history grown so far. The
    world grows on boards of its own, not on those of a game played before."""
    before = active()
    activate(None)
    try:
        return (yield from _make_game_steps(settings, report, progress, look))
    except BaseException:
        activate(before)
        raise


def _make_game_steps(
    settings: Settings,
    report: Callable[[str], None],
    progress: Callable[[float], None],
    look: Callable[[Constructions, int], None],
) -> Steps[SavedGame]:
    settings = replace(settings, start_year=allowed_start_year(settings.start_year))
    seed = settings.seed
    baked = settings.map.start_map
    if baked is not None:
        place = place_map(settings)
        title = f"{baked.title}, seed {seed}"
    else:
        new = start_new_game(seed, report=report)
        place = _PLACES[(settings.map, seed)] = _around(new.tile_map, seed)
        title = f"Seed {seed}, {new.place}"
    lots = (
        Lots.around_middle(place.middle)
        if baked is None
        else Lots.around(place.middle, baked.start)
    )
    tile_map = replace(place.window(*lots.window()), locked=lots.locked())
    years = settings.start_year - HISTORY_START
    months = years * MONTHS_PER_YEAR
    begins = play_begins(months)
    report(f"Generating map from year {HISTORY_START} to {begins}")
    history = History()
    seeded = yield from seed_steps(
        tile_map,
        np.random.default_rng(seed),
        months=months,
        history=history,
        progress=progress,
        look=look,
    )
    game = Game(seeded, start_year=begins, history=history, names=place_names(seeded.tile_map))
    game.finances.cash = (
        START_CASHES[settings.difficulty] if settings.cash is None else settings.cash
    )
    game.railway.tiles.mark_up(PRICE_FACTORS[settings.difficulty])
    game.goal = Goal(settings.difficulty)
    game.lots = lots
    lots.offer(place)
    game.growth.novelties = Novelties.pick(place.middle, np.random.default_rng(seed + 3))
    game.begin_history()
    if settings.stand_in_years > 0:
        played = min(settings.stand_in_years, END_YEAR - begins)
        report(f"Playing {played} years with a stand-in player")
        game.simulate(played, np.random.default_rng(seed + 2))
        title += ", simulated"
    clock = GameClock(first_year=game.growth.year, paused=True)
    clock.turn_to_day(START_DAY)
    return SavedGame(game, clock, np.random.default_rng(seed + 1), title, settings)
