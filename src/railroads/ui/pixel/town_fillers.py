"""What fills the empty sixths of town cells, so every cell with a building of a town reads as a
whole hexagon of a model town rather than houses dotted over a meadow: gardens, parks, squares
with a fountain and a market (railroads.ui.pixel.art.fillers), one module to a sixth; and the
ground under the sixths buildings stand on, the same as the fillers round them: a mown lawn
among parks (MOWN), setts among squares and the market, and the land's own grass among gardens.

Every cell holding a building that does not grow from the land gets fillers in its empty sixths,
but a cell with track through it gets only the ground of its fillers there, setts or a lawn, and
no market, so the track lies over the town's ground. Where fewer than DENSE_NEIGHBOURHOOD of the seven cells
round it, itself among them, hold such a building, it gets gardens, so fields and farms round a
lone house make no town of it. Otherwise what it gets follows the people round it, in itself and
its six neighbours, by the population the game counts for each home and WORK_PEOPLE for every
point of industry or business a building gives
(railroads.sim.ladders.POINTS): gardens or vegetable plots (VEGETABLE_SHARE) below PARK_FROM,
parks from it, squares from SQUARE_FROM, and a market from MARKET_FROM in a cell with room for
it where no neighbour with room for one is busier, ties going to the cell that comes first. So
what a cell gets depends only on the cells round it, works in a town stand on setts, and a works
out among the fields on a lawn. An engine shed fills its cell as a building does and stands on
the same ground, by the people round it if the town is dense round it, though it is no part of
the town itself. Ports keep their own ground, and so does what grows from the land, such as a clay
pit or a mine, out on its own; standing in a town cell, it lies on the town's ground like the
rest."""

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
# What keeps its own ground and stands on no lawn or setts.
OWN_GROUND = frozenset(PORT_KINDS)


def cell_sixths(constructions: Constructions) -> dict[Cell, list[str | None]]:
    """What each sixth of every cell with fillers or ground under its buildings holds, by the
    edge of the cell it faces: a kind of filler, "lawn" or "setts" under a building, or None
    where the map's own ground shows."""
    sixths: dict[Cell, list[str | None]] = {}
    levels = town_levels(constructions)
    for cell, side, kind in (
        *town_fillers(constructions, levels),
        *building_grounds(constructions, levels),
    ):
        sixths.setdefault(cell, [None] * CELL_SPACE)[side] = kind
    return sixths


def town_fillers(
    constructions: Constructions, levels: dict[Cell, str]
) -> list[tuple[Cell, int, str]]:
    """Every filler on the map, from the town cells' `levels` (town_levels): its cell, the edge
    of the cell its sixth faces, and its kind."""
    railway = town_grids(constructions).railway
    sheds = {annex.cell for annex in constructions.every_annex()}
    fillers = []
    for cell, kind in levels.items():
        taken = {side for sides, _ in laid_out(constructions, cell) for side in sides}
        free = [side for side in range(CELL_SPACE) if side not in taken]
        if railway[cell] and cell not in sheds:
            ground = ground_of(kind)
            fillers += [(cell, side, ground) for side in free if ground is not None]
            continue
        if kind == "garden" and table_hash(*cell, VEGETABLE_SEED) < VEGETABLE_SHARE:
            kind = "vegetables"
        fillers += [(cell, side, kind) for side in free]
    return fillers


def ground_of(level: str) -> str | None:
    """The ground a town cell's `level` lays under its buildings and its track: setts among
    paved fillers, a lawn among mown ones, and none, the land's own grass, among gardens."""
    if level in PAVED:
        return "setts"
    if level in MOWN:
        return "lawn"
    return None


def building_grounds(
    constructions: Constructions, levels: dict[Cell, str]
) -> list[tuple[Cell, int, str]]:
    """The ground under every sixth a building or an engine shed stands on, but for what keeps
    its own ground (OWN_GROUND): its cell, the edge its sixth faces, and its ground (ground_of,
    by the town cells' `levels`); none among gardens, where the land's own grass shows."""
    grounds = []
    for cell, standing in constructions.cells():
        level = levels.get(cell)
        ground = None if level is None else ground_of(level)
        if ground is None:
            continue
        for one, (sides, _) in zip(standing, laid_out(constructions, cell, standing), strict=True):
            if isinstance(one, Annex) or isinstance(one, Building) and one.kind not in OWN_GROUND:
                grounds += [(cell, side, ground) for side in sides]
    return grounds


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
        kept = _TOWN_GRIDS[constructions] = (key, _town_grids(constructions))
    return kept[1]


def _town_grids(constructions: Constructions) -> TownGrids:
    shape = constructions.tile_map.grid.shape
    people = np.zeros(shape, dtype=np.int64)
    townish = np.zeros(shape, dtype=bool)
    used = np.zeros(shape, dtype=np.int64)
    railway = np.zeros(shape, dtype=bool)
    for cell, standing in constructions.cells():
        used[cell] = sum(one.space for one in standing)
        for one in standing:
            if isinstance(one, Building):
                people[cell] += people_of(one.kind)
                townish[cell] |= one.kind not in GROWN_FROM_LAND
            elif isinstance(one, Track):
                railway[cell] = True
    for cell in constructions.every_station_cell():
        railway[cell] = True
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
