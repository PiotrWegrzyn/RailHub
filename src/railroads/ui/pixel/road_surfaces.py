"""What each town road (railroads.ui.pixel.town_roads) is surfaced with, by how many people live
round it: a dirt track where few do, setts once a village stands together (SETTS_FROM), and in
the busy middles of towns (STREETS_FROM) a street with kerbs and pavements: setts with gas lamps
and cabs at the kerb until homes want cars (motoring), asphalt with parked cars from then on.
What goes along them (railroads.ui.pixel.kerbside) changes with the age of the streets
(Streets.age), as the world comes to its eras.

The people round a road are counted as the fillers of towns count them
(railroads.ui.pixel.town_fillers.people_of): those of the homes, works and businesses in a cell
and in the six cells round it. A road takes the busier of the two cells it runs between."""

from dataclasses import dataclass
from typing import Self

import numpy as np
import numpy.typing as npt

from railroads.sim.constructions import BuildingKind, Constructions
from railroads.sim.goods import Need
from railroads.sim.grids import HEX_RADIUS, FloatArray, HexGrid, IntArray
from railroads.sim.tiles import of_year
from railroads.sim.yearly import need_open
from railroads.ui.pixel.town_fillers import round_sum, town_grids
from railroads.ui.pixel.town_roads import Roads

DIRT, SETTS, STREET, ASPHALT = 0, 1, 2, 3
SETTS_FROM = 10
STREETS_FROM = 20
# How far either side of the middle of a road its two cells are looked for, in cells.
BESIDE = 0.1
# More than the corners down any map (railroads.ui.pixel.town_roads.corner_key), so a corner's
# two numbers make one.
CORNER_ROWS = 1 << 32


@dataclass(frozen=True)
class RoadSurfaces:
    """For each of the town roads, in their order: what it is surfaced with (DIRT, SETTS, STREET
    or ASPHALT), and whether two or more other roads meet it at its start and at its end."""

    kinds: npt.NDArray[np.int64]
    joins: npt.NDArray[np.bool_]

    @classmethod
    def none(cls) -> RoadSurfaces:
        return cls(np.zeros(0, dtype=np.int64), np.zeros((0, 2), dtype=bool))


def motoring(year: int) -> bool:
    """Whether the streets of a year are asphalt: once the first homes, tenements, want cars."""
    return need_open(BuildingKind.TENEMENT, Need.CARS, year)


# The level every supply tile reaches as each age of the streets begins: those that bring the
# world its eras (railroads.sim.tiles.ERAS), about 1873, 1901, 1933, 1957 and 1974 in a world
# growing by itself, and one more about 2000.
AGES_FROM = (1, 14, 18, 22, 25, 27, 30)


@dataclass(frozen=True)
class Streets:
    """What the streets of a year are like: whether those of towns are asphalt (motoring), and
    which of AGES_FROM they are in, which picks who and what goes along them."""

    motoring: bool = False
    age: int = 0

    @classmethod
    def of(cls, year: int) -> Self:
        lowest = min(of_year(year).supply.values(), default=1)
        age = sum(lowest >= level for level in AGES_FROM[1:])
        return cls(motoring(year), age)


# The streets of a map that says nothing of them.
NO_STREETS = Streets()


def corner_keys(x: FloatArray, y: FloatArray) -> tuple[IntArray, IntArray]:
    """The two whole numbers of each corner of cells, as railroads.ui.pixel.town_roads.corner_key
    has them."""
    return (
        np.rint(x * 2).astype(np.int64),
        np.rint(y / (HEX_RADIUS / 2)).astype(np.int64),
    )


def people_round(constructions: Constructions) -> npt.NDArray[np.int64]:
    """The people of the homes and works in each cell and the six cells round it."""
    grid = constructions.tile_map.grid
    return round_sum(grid, town_grids(constructions).people)


def road_surfaces(
    constructions: Constructions, roads: Roads, motoring: bool = False
) -> RoadSurfaces:
    """What each of `roads` is surfaced with, by the people round it, its streets asphalt if
    `motoring`."""
    grid = constructions.tile_map.grid
    segments = roads.segments
    if not isinstance(grid, HexGrid) or not len(segments):
        return RoadSurfaces(
            np.zeros(len(segments), dtype=np.int64), np.zeros((len(segments), 2), dtype=bool)
        )
    crowd = people_round(constructions)
    x0, y0, x1, y1 = segments.T
    length = np.hypot(x1 - x0, y1 - y0)
    nx, ny = (y0 - y1) / length * BESIDE, (x1 - x0) / length * BESIDE
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    busiest = np.zeros(len(segments), dtype=np.int64)
    for side in (1, -1):
        rows, cols = grid.cell_at(mx + side * nx, my + side * ny)
        rows, cols = np.asarray(rows, dtype=np.int64), np.asarray(cols, dtype=np.int64)
        inside = (rows >= 0) & (rows < grid.rows) & (cols >= 0) & (cols < grid.cols)
        here = np.zeros(len(segments), dtype=np.int64)
        here[inside] = crowd[rows[inside], cols[inside]]
        np.maximum(busiest, here, out=busiest)
    street = ASPHALT if motoring else STREET
    kinds = np.where(busiest >= STREETS_FROM, street, np.where(busiest >= SETTS_FROM, SETTS, DIRT))
    across, down = corner_keys(np.concatenate([x0, x1]), np.concatenate([y0, y1]))
    keys, index = np.unique(across * CORNER_ROWS + down, return_inverse=True)
    degree = np.bincount(index, minlength=len(keys))
    joins = (degree[index] >= 3).reshape(2, -1).T
    return RoadSurfaces(kinds.astype(np.int64), joins)
