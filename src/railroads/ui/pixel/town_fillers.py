"""What fills the empty sixths of town cells, so every cell with a building of a town reads as a
whole hexagon of a model town rather than houses dotted over a meadow: gardens, parks, squares
with a fountain and a market (railroads.ui.pixel.art.foliage), one module to a sixth; and the
ground under the sixths buildings stand on, the same as the fillers round them: a mown lawn
among parks (MOWN), setts among squares and the market, and the land's own grass among gardens.

Every cell holding a building that does not grow from the land gets fillers in its empty sixths, but
a cell with track through it gets only the ground of its fillers there, setts or a lawn, and no
market, so the track lies over the town's ground, and a sixth of gardens a minor river runs through
is left to the river and its banks (RIVERSIDE). Where fewer than DENSE_NEIGHBOURHOOD of the seven
cells round it, itself among them, hold such a building, it gets gardens, so fields and farms round
a lone house make no town of it. Otherwise what it gets follows the people round it, in itself and
its six neighbours, by the population the game counts for each home and WORK_PEOPLE for every point
of industry or business a building gives (railroads.sim.ladders.POINTS): gardens or vegetable plots
(VEGETABLE_SHARE) below PARK_FROM, parks from it, squares from SQUARE_FROM, and a market from
MARKET_FROM in a cell with room for it where no neighbour with room for one is busier, ties going to
the cell that comes first. So what a cell gets depends only on the cells round it, works in a town
stand on setts, and a works out among the fields on a lawn. An engine shed fills its cell as a
building does and stands on the same ground, by the people round it if the town is dense round it,
though it is no part of the town itself. Ports keep their own ground, and so does what grows from
the land, such as a clay pit or a mine, out on its own; standing in a town cell, it lies on the
town's ground like the rest."""

import weakref
from dataclasses import dataclass
from functools import cache, lru_cache

import numpy as np
import numpy.typing as npt

from railroads.sim.constructions import (
    CELL_SPACE,
    PORT_KINDS,
    Annex,
    Building,
    BuildingKind,
    Constructions,
    Station,
    Track,
)
from railroads.sim.grids import Cell, Grid, HexGrid
from railroads.sim.ladders import Points, gives
from railroads.ui.building_spots import laid_out
from railroads.ui.pixel.ground_palette import GROWN_FROM_LAND
from railroads.ui.pixel.noise import table_hash

HOMES = frozenset(
    (BuildingKind.HOUSE, BuildingKind.TENEMENT, BuildingKind.FLATS, BuildingKind.SKYSCRAPER)
)
DENSE_NEIGHBOURHOOD = 3
PARK_FROM = 10
SQUARE_FROM = 14
MARKET_FROM = 14
# How many people each point of industry, business or entertainment (WORK_POINTS) a building
# gives counts as.
WORK_POINTS = frozenset((Points.INDUSTRY, Points.CORPORATE, Points.ENTERTAINMENT))
WORK_PEOPLE = 3
# The share of garden cells grown as vegetable plots instead, picked by each cell's random number
# (VEGETABLE_SEED).
VEGETABLE_SHARE = 0.5
VEGETABLE_SEED = 91
# The fillers whose cells are paved, so the buildings among them stand on setts, and those whose
# cells are mown, so the buildings among them stand on a lawn: elsewhere, among gardens, they
# stand on the land's own grass.
PAVED = ("square", "market")
MOWN = ("park",)
# The fillers on the land's own grass, where a minor river shows, and what fills a sixth of theirs
# it runs through.
GARDENS = ("garden", "vegetables")
RIVERSIDE = "riverside"
# What keeps its own ground and stands on no lawn or setts.
OWN_GROUND = frozenset(PORT_KINDS)


def cell_sixths(constructions: Constructions) -> dict[Cell, list[str | None]]:
    """What each sixth of every cell with fillers or ground under its buildings holds, by the
    edge of the cell it faces: a kind of filler, "lawn" or "setts" under a building, or None
    where the map's own ground shows. A cell built in no more since the last asking, on the same
    level of town (town_levels), is as it was then."""
    kept = _SIXTHS.get(constructions)
    if kept is not None and kept[0] == constructions.version:
        return kept[2]
    levels = town_levels(constructions)
    changed = None if kept is None else constructions.changed_since(kept[0])
    known = {} if kept is None or changed is None else kept[1]
    for cell in changed or ():
        known.pop(cell, None)
    railway = town_grids(constructions).railway
    sheds = {annex.cell for annex in constructions.every_annex()}
    sixths: dict[Cell, list[str | None]] = {}
    # The cells no filler stands in, whose buildings may still stand on ground of the town's:
    # they come after the rest, in the order they were built in.
    full: dict[Cell, list[str | None]] = {}
    for cell, level in levels.items():
        found = known.get(cell)
        if found is None or found[0] != level:
            across = bool(railway[cell]) and cell not in sheds
            found = known[cell] = (level, *_cell_sixths(constructions, cell, level, across))
        _, filled, held = found
        if filled:
            sixths[cell] = held
        elif any(held):
            full[cell] = held
    if full:
        sixths |= {cell: full[cell] for cell, _ in constructions.cells() if cell in full}
    _SIXTHS[constructions] = (constructions.version, known, sixths)
    return sixths


# The version of each Constructions cell_sixths was last asked about; by cell the level of town it
# was on then, whether fillers stand in it and what its sixths held; and what it answered.
_SIXTHS: weakref.WeakKeyDictionary[
    Constructions,
    tuple[int, dict[Cell, tuple[str, bool, list[str | None]]], dict[Cell, list[str | None]]],
] = weakref.WeakKeyDictionary()


def _cell_sixths(
    constructions: Constructions, cell: Cell, level: str, across: bool
) -> tuple[bool, list[str | None]]:
    """Whether fillers stand in a cell on a `level` of town, and what each of its sixths holds:
    a filler in every sixth nothing takes, or with track running `across` it only their ground,
    and the ground of the level under every building and engine shed but what keeps its own
    (OWN_GROUND), none among gardens, where the land's own grass shows, a minor river with it."""
    sixths: list[str | None] = [None] * CELL_SPACE
    standing = list(constructions.at(cell))
    laid = laid_out(constructions, cell, standing)
    taken = {side for sides, _ in laid for side in sides}
    free = [side for side in range(CELL_SPACE) if side not in taken]
    ground = ground_of(level)
    filler: str | None = level
    if across:
        filler = ground
    elif level == "garden" and table_hash(*cell, VEGETABLE_SEED) < VEGETABLE_SHARE:
        filler = "vegetables"
    links = int(constructions.tile_map.stream[cell])
    for side in free:
        banks = filler in GARDENS and links >> side & 1
        sixths[side] = RIVERSIDE if banks else filler
    if ground is not None:
        for one, (sides, _) in zip(standing, laid, strict=True):
            if isinstance(one, Annex) or isinstance(one, Building) and one.kind not in OWN_GROUND:
                for side in sides:
                    sixths[side] = ground
    return bool(free) and filler is not None, sixths


def ground_of(level: str) -> str | None:
    """The ground a town cell's `level` lays under its buildings and its track: setts among
    paved fillers, a lawn among mown ones, and none, the land's own grass, among gardens."""
    if level in PAVED:
        return "setts"
    if level in MOWN:
        return "lawn"
    return None


def town_levels(constructions: Constructions) -> dict[Cell, str]:
    """The kind of filler each town cell takes, full cells too, whose buildings stand on the
    ground of their kind: gardens where too few cells round it are the town's, else by the
    people round it, a market going to a cell with room for it busier than every neighbour with
    room for one; and every engine shed's cell the town is dense round."""
    grid = constructions.tile_map.grid
    if not isinstance(grid, HexGrid):
        return {}
    town = town_grids(constructions)
    dense = round_sum(grid, town.townish.astype(np.int64)) >= DENSE_NEIGHBOURHOOD
    crowd = round_sum(grid, town.people)
    crowded = town.townish & dense
    market_ok = crowded & ~town.railway & (crowd >= MARKET_FROM) & (town.used < CELL_SPACE)
    # A cell's rank among cells as busy, ties going to the one nearer the map's top left.
    rank = crowd * crowd.size - np.arange(crowd.size).reshape(crowd.shape)
    market = market_ok.copy()
    for other in _round_of(grid):
        off_map = other == _own(grid)
        market &= off_map | ~market_ok.ravel()[other] | (rank > rank.ravel()[other])
    kinds = np.where(
        market,
        "market",
        np.where(
            crowded & (crowd >= SQUARE_FROM),
            "square",
            np.where(crowded & (crowd >= PARK_FROM), "park", "garden"),
        ),
    )
    rows, cols = np.nonzero(town.townish)
    levels = dict(
        zip(
            zip(rows.tolist(), cols.tolist(), strict=True),
            kinds[rows, cols].tolist(),
            strict=True,
        )
    )
    for annex in constructions.every_annex():
        if dense[annex.cell]:
            levels[annex.cell] = _filler(int(crowd[annex.cell]))
    return levels


@dataclass(frozen=True)
class TownGrids:
    """For every cell of a map: the people of its buildings (people_of), whether a building of a
    town stands in it, one that does not grow from the land, how much of its room is taken, and
    whether track or a station runs through it."""

    people: npt.NDArray[np.int64]
    townish: npt.NDArray[np.bool_]
    used: npt.NDArray[np.int64]
    railway: npt.NDArray[np.bool_]


def town_grids(constructions: Constructions) -> TownGrids:
    """TownGrids of what is built, worked out again only once something is built or removed."""
    key = (constructions.version, constructions.tile_map.grid)
    kept = _TOWN_GRIDS.get(constructions)
    if kept is None or kept[0] != key:
        before, changed = None, None
        if kept is not None and kept[0][1] == key[1]:
            before, changed = kept[1], constructions.changed_since(kept[0][0])
        kept = _TOWN_GRIDS[constructions] = (key, _town_grids(constructions, before, changed))
    return kept[1]


def _town_grids(
    constructions: Constructions, before: TownGrids | None = None, changed: set[Cell] | None = None
) -> TownGrids:
    """TownGrids of what is built, or as they were `before` but for the cells `changed` since."""
    shape = constructions.tile_map.grid.shape
    if before is None or changed is None:
        people = np.zeros(shape, dtype=np.int64)
        townish = np.zeros(shape, dtype=bool)
        used = np.zeros(shape, dtype=np.int64)
        railway = np.zeros(shape, dtype=bool)
        built = constructions.cells()
    else:
        people, townish = before.people.copy(), before.townish.copy()
        used, railway = before.used.copy(), before.railway.copy()
        built = ((cell, constructions.at(cell)) for cell in changed)
    for cell, standing in built:
        homes = [one.kind for one in standing if isinstance(one, Building)]
        used[cell] = sum(one.space for one in standing)
        people[cell] = sum(map(people_of, homes))
        townish[cell] = any(kind not in GROWN_FROM_LAND for kind in homes)
        railway[cell] = any(isinstance(one, (Track, Station)) for one in standing)
    return TownGrids(people, townish, used, railway)


# The TownGrids worked out last for each Constructions, with the version and grid they are of.
_TOWN_GRIDS: weakref.WeakKeyDictionary[Constructions, tuple[tuple[int, Grid], TownGrids]] = (
    weakref.WeakKeyDictionary()
)


def round_sum(grid: Grid, values: npt.NDArray[np.int64]) -> npt.NDArray[np.int64]:
    """Each cell's value and those of the cells round it on the map, added up."""
    flat = values.ravel()
    total = values.copy()
    for other in _round_of(grid):
        total += np.where(other == _own(grid), 0, flat[other])
    return total


@lru_cache(maxsize=4)
def _round_of(grid: Grid) -> tuple[npt.NDArray[np.intp], ...]:
    """For each direction, the flat index of every cell's neighbour that way, its own off the
    map."""
    rows, cols = grid.neighbour_index_grids()
    return tuple(np.ravel_multi_index((rows, cols), grid.shape))


@lru_cache(maxsize=4)
def _own(grid: Grid) -> npt.NDArray[np.intp]:
    return np.arange(grid.rows * grid.cols).reshape(grid.shape)


def _filler(crowd: int) -> str:
    """The kind of filler a town cell with `crowd` people round it takes, short of a market."""
    if crowd >= SQUARE_FROM:
        return "square"
    if crowd >= PARK_FROM:
        return "park"
    return "garden"


@cache
def people_of(kind: BuildingKind) -> int:
    """How many people a building counts as in its town: its population if it is a home, and
    WORK_PEOPLE for every point of industry, business or entertainment it gives."""
    return sum(
        count
        if points == Points.POPULATION and kind in HOMES
        else WORK_PEOPLE * count
        if points in WORK_POINTS
        else 0
        for points, count in gives(kind)
    )
