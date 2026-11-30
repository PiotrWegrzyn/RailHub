"""What fills the empty sixths of town cells, so every cell with a building of a town reads as a
whole hexagon of a model town rather than houses dotted over a meadow: gardens, parks, squares
with a fountain and a market (railroads.ui.pixel.art.fillers), one module to a sixth; and the
ground under the sixths buildings stand on, the same as the fillers round them: a mown lawn
among parks (MOWN), setts among squares and the market, and the land's own grass among gardens.

Every cell holding a building that does not grow from the land, with no track or station through
it and not up in the mountains, where its buildings stand on the bare rock, gets fillers in its
empty sixths. Where fewer than DENSE_NEIGHBOURHOOD of the seven cells
round it, itself among them, hold such a building, it gets gardens, so fields and farms round a
lone house make no town of it. Otherwise what it gets follows the people round it, in itself and its six neighbours, by the population the game counts
for each home and INDUSTRY_PEOPLE for every point of industry a works gives
(railroads.sim.ladders.POINTS): gardens or vegetable plots (VEGETABLE_SHARE) below PARK_FROM,
parks from it, squares from SQUARE_FROM, and a market from MARKET_FROM in a cell with room for
it where no neighbour with room for one is busier, ties going to the cell that comes first. So
what a cell gets depends only on the cells round it, works in a town stand on setts, and a works
out among the fields on a lawn. An engine shed fills its cell as a building does and stands on
the same ground, by the people round it if the town is dense round it, though it is no part of
the town itself. What grows from the land and ports keep their own ground."""

from railroads.sim.constructions import (
    CELL_SPACE,
    PORT_KINDS,
    Annex,
    Building,
    BuildingKind,
    Constructions,
)
from railroads.sim.grids import Cell, HexGrid
from railroads.sim.ladders import Points, gives
from railroads.sim.tilemap import Relief
from railroads.ui.building_spots import first_edge
from railroads.ui.pixel.ground_palette import GROWN_FROM_LAND
from railroads.ui.pixel.noise import table_hash

HOMES = frozenset(
    (BuildingKind.HOUSE, BuildingKind.TENEMENT, BuildingKind.FLATS, BuildingKind.SKYSCRAPER)
)
DENSE_NEIGHBOURHOOD = 3
PARK_FROM = 10
SQUARE_FROM = 14
MARKET_FROM = 14
# How many people each point of industry a works gives counts as.
INDUSTRY_PEOPLE = 3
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
OWN_GROUND = frozenset(PORT_KINDS) | GROWN_FROM_LAND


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
    fillers = []
    for cell, kind in levels.items():
        if kind == "garden" and table_hash(*cell, VEGETABLE_SEED) < VEGETABLE_SHARE:
            kind = "vegetables"
        used = sum(one.space for one in constructions.at(cell))
        edge = first_edge(*cell)
        fillers += [(cell, (slot + edge) % CELL_SPACE, kind) for slot in range(used, CELL_SPACE)]
    return fillers


def building_grounds(
    constructions: Constructions, levels: dict[Cell, str]
) -> list[tuple[Cell, int, str]]:
    """The ground under every sixth a building or an engine shed stands on, but for what keeps
    its own ground (OWN_GROUND) and cells with track or a station: its cell, the edge its sixth
    faces, and "setts" among paved fillers (PAVED, by the town cells' `levels`) or "lawn" among
    mown ones (MOWN); none among gardens, where the land's own grass shows."""
    stations = set(constructions.every_station_cell())
    grounds = []
    for cell, standing in constructions.cells():
        if cell in stations or constructions.track_at(cell):
            continue
        level = levels.get(cell)
        if level not in PAVED and level not in MOWN:
            continue
        ground = "setts" if level in PAVED else "lawn"
        edge = first_edge(*cell)
        first = 0
        for one in standing:
            start, first = first, first + one.space
            if isinstance(one, Annex) or isinstance(one, Building) and one.kind not in OWN_GROUND:
                grounds += [
                    (cell, (slot + edge) % CELL_SPACE, ground)
                    for slot in range(start, start + one.space)
                ]
    return grounds


def town_levels(constructions: Constructions) -> dict[Cell, str]:
    """The kind of filler each town cell takes, full cells too, whose buildings stand on the
    ground of their kind: gardens where too few cells round it are the town's, else by the
    people round it, a market going to a cell with room for it busier than every neighbour with
    room for one; and every engine shed's cell the town is dense round."""
    grid = constructions.tile_map.grid
    if not isinstance(grid, HexGrid):
        return {}
    built: dict[Cell, list[Building]] = {}
    used: dict[Cell, int] = {}
    for cell, standing in constructions.cells():
        used[cell] = sum(one.space for one in standing)
        built[cell] = [one for one in standing if isinstance(one, Building)]
    townish = {
        cell
        for cell, buildings in built.items()
        if any(one.kind not in GROWN_FROM_LAND for one in buildings)
    }
    people = {
        cell: sum(people_of(one.kind) for one in buildings) for cell, buildings in built.items()
    }
    stations = set(constructions.every_station_cell())
    crowds: dict[Cell, int] = {}
    levels: dict[Cell, str] = {}
    relief = constructions.tile_map.relief
    for cell in townish:
        if cell in stations or constructions.track_at(cell) or relief[cell] == Relief.MOUNTAINS:
            continue
        near = [cell, *grid.neighbours(*cell)]
        if sum(other in townish for other in near) >= DENSE_NEIGHBOURHOOD:
            crowds[cell] = sum(people.get(other, 0) for other in near)
        else:
            levels[cell] = "garden"
    markets = {
        cell: (crowd, _first(cell))
        for cell, crowd in crowds.items()
        if crowd >= MARKET_FROM and used[cell] < CELL_SPACE
    }
    for cell, crowd in crowds.items():
        if cell in markets and all(
            markets[cell] > markets[other] for other in grid.neighbours(*cell) if other in markets
        ):
            levels[cell] = "market"
        else:
            levels[cell] = _filler(crowd)
    for annex in constructions.every_annex():
        near = [annex.cell, *grid.neighbours(*annex.cell)]
        high = relief[annex.cell] == Relief.MOUNTAINS
        if not high and sum(other in townish for other in near) >= DENSE_NEIGHBOURHOOD:
            levels[annex.cell] = _filler(sum(people.get(other, 0) for other in near))
    return levels


def _filler(crowd: int) -> str:
    """The kind of filler a town cell with `crowd` people round it takes, short of a market."""
    if crowd >= SQUARE_FROM:
        return "square"
    if crowd >= PARK_FROM:
        return "park"
    return "garden"


def people_of(kind: BuildingKind) -> int:
    """How many people a building counts as in its town: its population if it is a home, and
    INDUSTRY_PEOPLE for every point of industry it gives."""
    return sum(
        count
        if points == Points.POPULATION and kind in HOMES
        else INDUSTRY_PEOPLE * count
        if points == Points.INDUSTRY
        else 0
        for points, count in gives(kind)
    )


def _first(cell: Cell) -> tuple[int, int]:
    """How a cell ranks among cells as busy: the one nearer the map's top left first."""
    return -cell[0], -cell[1]
