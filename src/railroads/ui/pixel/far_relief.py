"""What rises on the board of the zoomed-out map (railroads.ui.pixel.far_shader): hills and mountains,
standing where they stand on the closer map.

From so far away all of them would melt into a pattern, so only the highest in each square of the
map stands there, for all the rest in it. The two furthest zooms are there to find buildings on, so
what rises is small and faint on them, behind the buildings' badges."""

import math
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from railroads.sim.grids import HEX_ROW_STEP, FloatArray, IntArray
from railroads.sim.tilemap import Relief, Terrain, TileMap
from railroads.ui.pixel.noise import Floats, table_hash
from railroads.ui.pixel.relief import hill_tops


@dataclass(frozen=True)
class Sizes:
    """How the board shows what rises at one zoom: how many cells a side the squares are, how big
    what stands in them is drawn and how strong its light and shade are, up to 1."""

    apart: float
    big: float
    strong: float


# By how many points across a cell is on screen.
SIZES = {4: Sizes(2.6, 1.5, 0.85), 8: Sizes(1.5, 0.95, 0.9), 16: Sizes(1.4, 1.4, 1.0)}
# How many cells a hill reaches to either side of its middle and how high it stands, drawn 1 big: at
# least the first, and as much more as the second for each cell it is wide and for all of its
# height on the closer map.
HILL_WIDE = (0.21, 0.36)
HILL_HIGH = (0.13, 0.15)
# The same for a mountain, for the lowest among those in the squares round it and for the highest. One
# with few cells of its square to stand on is as much smaller, down to PEAK_LEAST.
PEAK_WIDE = (0.5, 0.95)
PEAK_HIGH = (0.28, 0.88)
PEAK_LEAST = 0.45
# How many metres chance adds to a cell's height at the most as its square's highest is picked, so
# that the peaks of mountains all as high don't stand in rows.
PICK_STRAY = 300.0


@dataclass(frozen=True)
class FarRelief:
    """What rises on the board with cells `cell_width` points across, its light and shade `strong`:
    for every square `apart` cells a side, in rows and columns, where the middle of its foot lies on
    the map (x, y), how far it reaches to either side of that and how high it stands, in cells, less
    than nothing for a mountain. All are 0 where nothing rises."""

    cell_width: int
    apart: float
    strong: float
    standing: Floats


def far_relief(tile_map: TileMap) -> list[FarRelief]:
    """What rises on the board at each zoom it is drawn at."""
    hills = _hills(tile_map)
    return [
        FarRelief(cell_width, sizes.apart, sizes.strong, _highest(tile_map, sizes, hills))
        for cell_width, sizes in SIZES.items()
    ]


def _highest(tile_map: TileMap, sizes: Sizes, hills: Floats) -> Floats:
    """The highest mountain of each square, or hill where it has none, as FarRelief keeps them."""
    apart = sizes.apart
    width, height = tile_map.grid.size()
    shape = math.ceil(height / apart) + 1, math.ceil(width / apart) + 1
    standing = np.zeros((*shape, 4), np.float32)
    x, y, wide, high = hills.T
    wide = sizes.big * (HILL_WIDE[0] + HILL_WIDE[1] * wide)
    high = sizes.big * (HILL_HIGH[0] + HILL_HIGH[1] * high)
    # Of those in one square the last laid stays, and they come from the lowest to the highest.
    standing[_squares(x, y, apart)] = np.column_stack([x, y, wide, high])
    peaks, mountainous = _peaks(tile_map, sizes, shape)
    standing[mountainous] = peaks[mountainous]
    return standing


def _squares(x: FloatArray, y: FloatArray, apart: float) -> tuple[IntArray, IntArray]:
    """The row and the column of the square each point lies in."""
    return np.asarray(y / apart).astype(np.int64), np.asarray(x / apart).astype(np.int64)


def _hills(tile_map: TileMap) -> Floats:
    """The hills of the closer map on hilly cells no minor river runs through, from the lowest to
    the highest: x, y, how far each reaches to either side and how high it is (hill_tops)."""
    grid = tile_map.grid
    hilly = _land(tile_map, Relief.HILLS) & (tile_map.stream == 0)
    found = np.column_stack(hill_tops(*grid.center(*np.nonzero(hilly))))
    rows, cols = grid.cell_at(found[:, 0], found[:, 1])
    inside = np.asarray(grid.contains(rows, cols))
    found, rows, cols = found[inside], rows[inside], cols[inside]
    found = found[hilly[rows, cols]]
    return found[np.argsort(found[:, 3], kind="stable")]


def _peaks(
    tile_map: TileMap, sizes: Sizes, shape: tuple[int, int]
) -> tuple[Floats, npt.NDArray[np.bool_]]:
    """The mountain of each square, as FarRelief keeps it, on its highest cell, and which squares
    have one."""
    grid = tile_map.grid
    rows, cols = np.nonzero(_land(tile_map, Relief.MOUNTAINS))
    metres = tile_map.height_m[rows, cols] + PICK_STRAY * table_hash(cols, rows, 91)
    order = np.argsort(metres, kind="stable")
    x, y = grid.center(rows[order], cols[order])
    squares = _squares(x, y, sizes.apart)
    middle = np.zeros((*shape, 2), np.float32)
    middle[squares] = np.column_stack([x, y])
    highest = np.full(shape, -np.inf, np.float32)
    highest[squares] = metres[order]
    cells = np.zeros(shape, np.float32)
    np.add.at(cells, squares, 1)
    stands = cells > 0
    # How it stands among the mountains round it: 0 for the lowest of them, 1 for the highest.
    most = _windows(highest, -np.inf).max(axis=(2, 3))
    least = _windows(np.where(stands, highest, np.inf), np.inf).min(axis=(2, 3))
    tall = np.ones(shape, np.float32)
    uneven = stands & (most > least)
    tall[uneven] = ((highest - least)[uneven] / (most - least)[uneven]) ** 1.5
    size = np.clip(np.sqrt(cells * HEX_ROW_STEP) / sizes.apart, PEAK_LEAST, 1)
    wide = sizes.big * np.sqrt(size) * (PEAK_WIDE[0] + (PEAK_WIDE[1] - PEAK_WIDE[0]) * tall)
    high = sizes.big * size * (PEAK_HIGH[0] + (PEAK_HIGH[1] - PEAK_HIGH[0]) * tall)
    return np.dstack([middle, wide, -high]), stands


def _windows(values: Floats, outside: float) -> Floats:
    """Each square's value with those of the eight round it, `outside` past the edges."""
    return np.lib.stride_tricks.sliding_window_view(
        np.pad(values, 1, constant_values=outside), (3, 3)
    )


def _land(tile_map: TileMap, relief: Relief) -> npt.NDArray[np.bool_]:
    return (tile_map.terrain == Terrain.LAND) & (tile_map.relief == relief)
