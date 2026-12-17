"""Maps that ship with the game, baked by the scripts in tools/."""

from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from pathlib import Path

from railroads.mapgen import lands
from railroads.mapgen.world import WorldLand
from railroads.sim.geo import Bounds
from railroads.sim.grids import GridKind
from railroads.sim.tilemap import TileMap

MAPS_DIR = Path(__file__).parent
WORLD_LAND_FILE = MAPS_DIR / "world-land.npz"


class Level(StrEnum):
    """How hard a start map is to build on, set by hand by what its start holds: mountains no
    track crosses, water to bridge, hills that make track dear."""

    EASY = "Easy"
    NORMAL = "Normal"
    HARD = "Hard"
    EXTREME = "Extreme"


@dataclass(frozen=True)
class StartMap:
    """A real place a new game can start on, baked once into MAPS_DIR. Its lon/lat box can be
    any shape, so a long country gets a long map."""

    key: str
    title: str
    bounds: Bounds
    about: str
    # The longitude and latitude the middle lot of the START_CELLS a game starts on is centred
    # on, or None for the middle of the map (railroads.sim.lots.Lots.around).
    start: tuple[float, float] | None = None
    # How hard it is, as the new game page shows it; None for a test map.
    level: Level | None = None


# The seed the start maps' forests are baked with (tools/build_start_maps.py), so the land made
# round them (railroads.mapgen.place_map) grows its forests on the same noise.
BAKE_SEED = 7
# The made-up map of every land (railroads.mapgen.lands), baked by tools/build_lands_map.py.
LANDS_TITLE = "Every land (test map)"
START_MAPS = (
    StartMap(
        "poland",
        "Poland",
        Bounds(west=14.19, east=24.08, south=47.97, north=53.87),
        "Lesser Poland: Kraków, Katowice and Tarnów, from the uplands to the Beskids and the "
        "Tatras.",
        start=(19.83, 50.045),
        level=Level.NORMAL,
    ),
    StartMap(
        "germany",
        "Germany",
        Bounds(west=5.8, east=15.1, south=47.3, north=55.1),
        "Central Germany: Frankfurt, Hanover, Leipzig and Magdeburg, with the Harz between them.",
        start=(11.25, 51.8),
        level=Level.EASY,
    ),
    StartMap(
        "france",
        "France: Paris and the Loire",
        Bounds(west=-1.8, east=7.6, south=44.6, north=50.9),
        "Paris and its basin, east to Reims and south to the Loire at Orléans and Tours.",
        start=(2.35, 48.8),
        level=Level.EASY,
    ),
    StartMap(
        "britain",
        "Great Britain",
        Bounds(west=-6.4, east=2.0, south=49.9, north=58.7),
        "Northern England and southern Scotland: Manchester, Leeds, Glasgow and Edinburgh.",
        start=(-1.9, 53.65),
        level=Level.NORMAL,
    ),
    StartMap(
        "italy",
        "Italy: Bologna and Florence",
        Bounds(west=8.6, east=15.6, south=40.9, north=46.6),
        "Bologna on the Po plain, across the Apennines to Florence and the Adriatic at Rimini.",
        start=(11.675, 44.42),
        level=Level.HARD,
    ),
    StartMap(
        "moscow",
        "Moscow",
        Bounds(west=33.4, east=41.8, south=53.5, north=58.0),
        "Moscow and the flat, forested land around it, with the upper Volga at Tver.",
        start=(37.62, 55.75),
        level=Level.EASY,
    ),
    StartMap(
        "constantinople",
        "Constantinople",
        Bounds(west=25.8, east=32.2, south=38.8, north=42.6),
        "The Bosporus and the Sea of Marmara, between Europe and Asia, with Bursa to the south.",
        start=(29.0, 40.62),
        level=Level.HARD,
    ),
    StartMap(
        "alps",
        "The Alps",
        Bounds(west=5.6, east=14.0, south=45.0, north=48.2),
        "From Zürich over the high Alps to Lake Como, Bergamo and Trento: a few passes through.",
        start=(8.7, 47.35),
        level=Level.EXTREME,
    ),
    StartMap(
        "norway",
        "Norwegian fjords",
        Bounds(west=4.6, east=11.4, south=59.0, north=63.4),
        "The Sognefjord cutting deep into the mountains, with small villages along the water.",
        start=(6.8, 61.15),
        level=Level.EXTREME,
    ),
    StartMap(
        "us_northeast",
        "US Northeast",
        Bounds(west=-78.6, east=-69.8, south=38.6, north=43.2),
        "New York and Philadelphia, with New Jersey between them and the Hudson valley to the north.",
        start=(-74.6, 40.35),
        level=Level.NORMAL,
    ),
    StartMap(
        "california",
        "California",
        Bounds(west=-123.6, east=-117.0, south=33.6, north=40.4),
        "San Jose at the foot of the Bay, across the Central Valley to the Sierra Nevada.",
        start=(-121.8, 37.6),
        level=Level.HARD,
    ),
    StartMap(
        "colorado",
        "Colorado Rockies",
        Bounds(west=-108.6, east=-102.4, south=37.0, north=41.0),
        "Denver and Colorado Springs, where the Great Plains run up against the Front Range.",
        start=(-104.95, 39.3),
        level=Level.HARD,
    ),
    StartMap(
        "chile",
        "Central Chile",
        Bounds(west=-73.8, east=-69.6, south=-38.2, north=-30.0),
        "Santiago and Valparaíso, between the Pacific and the Andes.",
        start=(-71.1, -33.3),
        level=Level.EXTREME,
    ),
    StartMap(
        "japan",
        "Japan: Osaka to Nagoya",
        Bounds(west=131.8, east=141.2, south=33.2, north=37.2),
        "Osaka, Kobe and Kyoto by Lake Biwa, east to Nagoya, with the Kii mountains to the south.",
        start=(136.2, 34.95),
        level=Level.HARD,
    ),
    StartMap(
        "east_china",
        "China: the Yangtze delta",
        Bounds(west=116.0, east=122.4, south=28.6, north=33.4),
        "Nanjing, Suzhou and Hangzhou around Lake Tai on the delta, with hills to the south.",
        start=(120.5, 31.1),
        level=Level.HARD,
    ),
    StartMap(
        "lands",
        LANDS_TITLE,
        lands.BOUNDS,
        "A made-up map for testing: ice, tundra, taiga, steppe, farmland, woods, desert, savanna "
        "and jungle side by side, each with plains, hills, mountains, a lake, a bay and rivers.",
    ),
    StartMap(
        "southeast_australia",
        "Southeast Australia",
        Bounds(west=144.0, east=153.4, south=-38.6, north=-32.6),
        "Canberra and the Snowy Mountains on the Great Dividing Range, down to the coast.",
        start=(149.0, -35.6),
        level=Level.HARD,
    ),
)


def map_file(name: str, grid: GridKind) -> Path:
    return MAPS_DIR / f"{name}-{grid}.npz"


def load(name: str, grid: GridKind) -> TileMap:
    return TileMap.load(map_file(name, grid))


def start_map(key_or_title: str) -> StartMap | None:
    """The start map with this key or menu title, if there is one."""
    return next((m for m in START_MAPS if key_or_title in (m.key, m.title)), None)


@cache
def world_land() -> WorldLand:
    return WorldLand.load(WORLD_LAND_FILE)
