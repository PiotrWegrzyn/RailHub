"""Where the farmsteads of fields stand that a minor river runs through: not in the corner at the
back of their cell (railroads.ui.building_spots.FARMSTEAD_OUT) where the water would run through the
house, but moved along the dry one of the two edges meeting there, or, where that is not enough, to
the nearest dry ground inside the fence. What grows in the field keeps clear of them where they
stand.

Where it is not hot some farms grow something else, such as sugar beet rather than cane, and are
built another way (is_mild)."""

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Self

import numpy as np

from railroads.sim.constructions import BuildingKind
from railroads.sim.grids import Cell, FloatArray, HexGrid
from railroads.sim.tilemap import Temperature, TileMap
from railroads.ui.building_spots import FARMSTEAD_OUT
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.fences import FENCE_INSET
from railroads.ui.pixel.lattice import BoolArray
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.streams import HALF_WIDTH, stream_distance

# How far from the water of a minor river every part of a farmstead stands at least, in cells.
DRY_ROOM = 0.02
# How far along an edge a farmstead may move, and how finely the places for it are looked through,
# in cells: along the edges, and over the rest of the cell.
ALONG_EDGE = np.arange(0.0, 0.37, 0.015)
STEP = 0.04
# How opaque a pixel of its picture must be to stand for something on the ground: no more than the
# thin legs of a windmill make one.
SOLID = 0.2
# How far inside the fence it keeps, and how far what grows keeps from it, in cells.
FENCED = 0.5 - FENCE_INSET + 1e-6
ROOM = 0.03

type Move = tuple[float, float]
STAYS: Move = (0.0, 0.0)
# A kind of farm, and whether it stands where it is not hot (is_mild).
type Grown = tuple[BuildingKind, bool]


def is_mild(tile_map: TileMap, cell: Cell) -> bool:
    """Whether a cell lies where it is not hot."""
    return int(tile_map.temperature[cell]) != Temperature.HOT


@dataclass(frozen=True)
class Foot:
    """The ground a farmstead stands on, as its picture shows it, in strips an art pixel wide: how
    far to the side of its spot each lies and from where to where down the ground it reaches, in
    cells."""

    across: tuple[float, ...]
    back: tuple[float, ...]
    front: tuple[float, ...]

    @classmethod
    def of(cls, sheet: SpriteSheet, sprite: int) -> Self:
        """The ground of a farmstead drawn as `sprite`: from the fence behind it, in the corner it
        was drawn to stand in, down to the lowest of each column of its picture."""
        solid = sheet.pixels[sprite][..., 3] > SOLID
        at_x, at_y = (int(v) for v in sheet.anchors[sprite])
        cols = np.flatnonzero(solid.any(axis=0))
        across = (cols + 0.5 - at_x) / PIXEL_CELL_WIDTH
        low = solid.shape[0] - np.argmax(solid[::-1], axis=0)[cols]
        front = (low - at_y) / (PIXEL_CELL_WIDTH * TILT)
        corner = FARMSTEAD_OUT - FENCED / math.cos(math.pi / 6)
        back = corner + np.abs(across) * math.tan(math.pi / 6)
        return cls(
            tuple(across.tolist()), tuple(back.tolist()), tuple(np.maximum(back, front).tolist())
        )

    def spots(self) -> tuple[FloatArray, FloatArray]:
        """Spots all over this ground, from a farmstead's own."""
        across, back, front = (np.array(side) for side in (self.across, self.back, self.front))
        downs = [back + (front - back) * share for share in (0.0, 0.5, 1.0)]
        return np.tile(across, len(downs)), np.concatenate(downs)


def moved(tile_map: TileMap, cell: Cell, foot: Foot) -> Move:
    """How far from the corner at the back of `cell` the farmstead standing on `foot` of a field
    there is moved off the minor river through it, across and down the ground in cells."""
    links = int(tile_map.stream[cell])
    if not links or not isinstance(tile_map.grid, HexGrid):
        return STAYS
    key = (tile_map.grid, cell, links, foot)
    found = _MOVED.get(key)
    if found is None:
        if len(_MOVED) > MOVED_KEPT:
            _MOVED.clear()
        found = _MOVED[key] = _first_dry(tile_map, tile_map.grid, cell, foot)
    return found


# Where the farmsteads asked about were moved to, by the grid, the cell, the ways the river runs
# through it and the ground they stand on, which is all it depends on; at most MOVED_KEPT of them.
MOVED_KEPT = 20_000
_MOVED: dict[tuple[HexGrid, Cell, int, Foot], Move] = {}


def _first_dry(tile_map: TileMap, grid: HexGrid, cell: Cell, foot: Foot) -> Move:
    """The first of _places a farmstead standing on `foot` fits inside the fence of `cell` and keeps
    dry in, or where the fewest of it would stand in the water if it keeps dry nowhere."""
    places = _places()
    x, y = foot.spots()
    xs = x[None, :] + places[:, :1]
    ys = y[None, :] - FARMSTEAD_OUT + places[:, 1:]
    half, high = xs / 2, ys * math.sqrt(3) / 2
    out = np.maximum(np.abs(xs), np.maximum(np.abs(half + high), np.abs(half - high)))
    inside = out.max(axis=1) <= FENCED + 1e-3
    inside[0] = True
    places, xs, ys = places[inside], xs[inside], ys[inside]
    cx, cy = grid.center(*cell)
    rows, cols = np.full(xs.shape, cell[0]), np.full(xs.shape, cell[1])
    gap = stream_distance(tile_map.stream, grid, xs + cx, ys + cy, rows, cols)
    wet = (gap < HALF_WIDTH + DRY_ROOM).sum(axis=1)
    best = int(np.argmin(wet))
    return float(places[best, 0]), float(places[best, 1])


@lru_cache(maxsize=1)
def _places() -> FloatArray:
    """Every place a farmstead may move to, from the first choice to the last: the corner itself,
    along the two edges meeting there, the nearest first, and the rest of the cell, the nearest
    first."""
    down, right = math.sin(math.pi / 6), math.cos(math.pi / 6)
    along = [(way * far * right, far * down) for far in ALONG_EDGE.tolist() for way in (-1, 1)]
    rest = [
        (across * STEP, deep * STEP)
        for across in range(-10, 11)
        for deep in range(18)
        if across or deep
    ]
    rest.sort(key=lambda place: (math.hypot(*place), place))
    return np.array([*along, *rest], dtype=np.float64)


def clear_of(foot: Foot, move: Move, x: FloatArray, y: FloatArray, tall: float = 0.0) -> BoolArray:
    """Which spots (`x`, `y`) cells from the middle of a field's cell something `tall` cells high
    may grow on without standing on the ground its farmstead was moved to or hiding it."""
    if move == STAYS:
        return np.ones(x.shape, dtype=bool)
    across, down = x - move[0], y - move[1] + FARMSTEAD_OUT
    strip = np.rint((across - foot.across[0]) * PIXEL_CELL_WIDTH).astype(np.int64)
    many, aside = len(foot.across), round(ROOM * PIXEL_CELL_WIDTH)
    beside = (strip < -aside) | (strip >= many + aside)
    strip = np.clip(strip, 0, many - 1)
    back, front = np.array(foot.back)[strip], np.array(foot.front)[strip]
    return beside | (down < back - ROOM) | (down > front + ROOM + tall / TILT)
