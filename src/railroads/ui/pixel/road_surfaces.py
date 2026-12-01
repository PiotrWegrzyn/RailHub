"""What each town road (railroads.ui.pixel.town_roads) is surfaced with, by how many people live
round it: a dirt track where few do, setts once a village stands together (SETTS_FROM), and in
the busy middles of towns (STREETS_FROM) a street with kerbs and pavements: setts with gas lamps
and cabs at the kerb until homes want cars (motoring), asphalt with parked cars from then on.

The people round a road are counted as the fillers of towns count them
(railroads.ui.pixel.town_fillers.people_of): those of the homes, works and businesses in a cell
and in the six cells round it. A road takes the busier of the two cells it runs between."""

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.goods import Need
from railroads.sim.grids import HexGrid
from railroads.sim.yearly import need_open
from railroads.ui.pixel.town_fillers import people_of
from railroads.ui.pixel.town_roads import Roads, corner_key

DIRT, SETTS, STREET, ASPHALT = 0, 1, 2, 3
SETTS_FROM = 10
STREETS_FROM = 20
# How far either side of the middle of a road its two cells are looked for, in cells.
BESIDE = 0.1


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


def people_round(constructions: Constructions) -> npt.NDArray[np.int64]:
    """The people of the homes and works in each cell and the six cells round it."""
    grid = constructions.tile_map.grid
    people = np.zeros(grid.shape, dtype=np.int64)
    for built in constructions:
        if isinstance(built, Building):
            people[built.cell] += people_of(built.kind)
    crowd = people.copy()
    for row, col in np.argwhere(people).tolist():
        for other in grid.neighbours(row, col):
            crowd[other] += people[row, col]
    return crowd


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
    ends = [corner_key(x, y) for x, y in segments[:, :2].tolist()]
    ends += [corner_key(x, y) for x, y in segments[:, 2:].tolist()]
    keys, index = np.unique(np.array(ends), axis=0, return_inverse=True)
    degree = np.bincount(index.ravel(), minlength=len(keys))
    joins = (degree[index.ravel()] >= 3).reshape(2, -1).T
    return RoadSurfaces(kinds.astype(np.int64), joins)
