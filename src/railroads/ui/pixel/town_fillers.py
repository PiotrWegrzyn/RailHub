"""What fills the empty sixths of town cells, so a town reads as a model town rather than houses
dotted over a meadow: gardens, parks, squares with a fountain and a market
(railroads.ui.pixel.art.fillers), one module to a sixth; and the ground under the sixths
buildings stand on, the same as the fillers round them: a mown lawn, or setts where the fillers
are squares or the market.

A town is a group of neighbouring cells with homes or works. A cell of it gets fillers in its
empty sixths when at least DENSE_NEIGHBOURHOOD of the seven cells round it, itself among them,
hold a building of the town, anything but what grows from the land, so fields and farms round a
lone house make no town of it; and when no track or station runs through it. What it gets
follows the people round it, in itself and its six neighbours, by the population the game counts
for each home and INDUSTRY_PEOPLE for every point of industry a works gives
(railroads.sim.ladders.POINTS): gardens or vegetable plots (VEGETABLE_SHARE) below PARK_FROM,
parks from it, squares from SQUARE_FROM, and each town's market in its busiest cell with room
for it, if that reaches MARKET_FROM. So works in a town stand on setts, and a works out among the
fields on a lawn. An engine shed fills its cell as a building does and stands on the same ground,
by the people round it if the town is dense round it, though it is no part of the town itself.
Buildings outside such cells stand on a lawn too, unless they grow from the land or are ports,
which keep their own ground."""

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
# The fillers whose cells are paved, so the buildings among them stand on setts.
PAVED = ("square", "market")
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
    faces, and "setts" among paved fillers (PAVED, by the town cells' `levels`) or "lawn"."""
    stations = set(constructions.every_station_cell())
    grounds = []
    for cell, standing in constructions.cells():
        if cell in stations or constructions.track_at(cell):
            continue
        ground = "setts" if levels.get(cell) in PAVED else "lawn"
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
    """The kind of filler each town cell dense enough for them takes, by the people round it,
    full cells too, whose buildings stand on the ground of their kind, and every engine shed's
    cell the town is as dense round; each town's market goes to its busiest cell with room for
    it."""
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
        cell: sum(_people(one.kind) for one in buildings) for cell, buildings in built.items()
    }
    stations = set(constructions.every_station_cell())
    levels: dict[Cell, str] = {}
    for town in _towns(grid, {cell for cell, many in people.items() if many}):
        ranked = []
        for cell in town:
            near = [cell, *grid.neighbours(*cell)]
            if sum(other in townish for other in near) < DENSE_NEIGHBOURHOOD:
                continue
            if cell in stations or constructions.track_at(cell):
                continue
            ranked.append((sum(people.get(other, 0) for other in near), cell))
        ranked.sort(reverse=True)
        roomy = [cell for crowd, cell in ranked if used[cell] < CELL_SPACE and crowd >= MARKET_FROM]
        for crowd, cell in ranked:
            levels[cell] = "market" if roomy and cell == roomy[0] else _filler(crowd)
    for annex in constructions.every_annex():
        near = [annex.cell, *grid.neighbours(*annex.cell)]
        if sum(other in townish for other in near) >= DENSE_NEIGHBOURHOOD:
            levels[annex.cell] = _filler(sum(people.get(other, 0) for other in near))
    return levels


def _filler(crowd: int) -> str:
    """The kind of filler a town cell with `crowd` people round it takes, short of a market."""
    if crowd >= SQUARE_FROM:
        return "square"
    if crowd >= PARK_FROM:
        return "park"
    return "garden"


def _people(kind: BuildingKind) -> int:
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


def _towns(grid: HexGrid, homes: set[Cell]) -> list[list[Cell]]:
    """The groups of neighbouring cells among `homes`, each in a steady order."""
    towns, seen = [], set()
    for start in sorted(homes):
        if start in seen:
            continue
        town, todo = [], [start]
        seen.add(start)
        while todo:
            cell = todo.pop()
            town.append(cell)
            for other in grid.neighbours(*cell):
                if other in homes and other not in seen:
                    seen.add(other)
                    todo.append(other)
        towns.append(sorted(town))
    return towns
