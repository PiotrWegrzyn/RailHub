"""Hills and mountains as raised, lit ground in the pixel map.

Every point of the map has a height: the map's own heights, smoothed into broad valleys, with
ridges and valleys carved in where the land is mountainous (ridged noise, twisted by more noise so
the ridges wind) and gentle rolling ground on hills. Only hills and mountains rise. The picture
lifts every point by its height, EXAGGERATION times as tall as true, so peaks stand up and hide
what lies behind them: each pixel shows the nearest point raised up to it (raycast).

Raised ground is lit by its slopes from LIGHT, low in the top left, and coloured by its height
above the valley and its steepness: green foothills, bare rock above the treeline, and snow above a
wavy snowline, broken by ribs of rock on steep slopes. All of it is worked out at one pixel per art
pixel and blown up with the rest of the ground.

Under track the ground is graded into a bed level with the ground round it smoothed out, so track
climbs evenly instead of over every crag, cutting into ridges and banked over hollows. Towards the
foot of a slope the bed comes down to the ground itself, so track runs out onto the plain with no
step.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from typing import NamedTuple

import numpy as np
import numpy.typing as npt

from railroads.sim.grids import FloatArray
from railroads.sim.tilemap import Relief, Terrain, TileMap
from railroads.ui.iso_camera import TILT
from railroads.ui.pixel.lattice import Lattice
from railroads.ui.pixel.noise import Floats, noise, ridged, table_hash
from railroads.ui.pixel.projection import PixelProjection

# Heights are kept on a raster this many steps per cell, smoothed over SMOOTHING steps, and the
# valley floor under them over VALLEY_SMOOTHING steps.
STEPS = 4
SMOOTHING = 6
# How far, in STEPS, every mountain cell's own peak is spread, so that a lone mountain cell still
# rises to a peak in its cell rather than spreading thin over its neighbours.
PEAK_SMOOTHING = 1
VALLEY_SMOOTHING = 24
EXAGGERATION = 3.2
# The most anything is lifted, in art pixels.
MOST_LIFT = 64
# How many points' lift Elevation.lift_at keeps before it forgets them all.
LIFTS_KEPT = 1 << 17
# How mountains rise above the valley, in metres: at least MOUNTAIN_FLOOR, up to MOUNTAIN_RIDGES
# more along the ridges; hills roll up to HILL_ROLL.
MOUNTAIN_FLOOR = 200.0
MOUNTAIN_RIDGES = 1700.0
HILL_ROLL = 300.0
# Hills stand one by one over level valleys (_downs): one to a square so many cells a side, how far
# off its middle its top may lie, as a share of the square; how high, how broad, in cells, and how
# many times longer than wide the least and the most of them are; by how many cells their outline
# wanders over each size in cells, with a seed; how broad the spurs down their sides are, with how
# much those add to them; and over how many cells a run of high hills turns to low ones, which are
# how high. A hill narrower than DOWN_FULL cells from its ridge to its foot is as much lower.
DOWN_GAP = 0.95
DOWN_STRAY = 0.9
DOWN_HIGH = (0.5, 1.0)
DOWN_BROAD = (0.58, 1.0)
DOWN_LONG = (1.0, 1.8)
DOWN_FULL = 0.55
DOWN_WANDERS = ((1.1, 0.55, 21), (0.38, 0.2, 31))
DOWN_SPURS = (0.36, 0.75)
DOWN_RUNS = (2.6, 0.72)
# In how many steps the top of a hill is found where its outline wanders to (hill_tops).
TOP_STEPS = 4
# Where the ground lies level among the hills: under towns, farms, track, rivers and water, out to
# the edge of their cells and sloping up into the hills from there, by LEVEL_GAIN of how much of the
# ground LEVEL_SMOOTHING steps round is such cells.
LEVEL_SMOOTHING = 2
LEVEL_GAIN = 4.0
# How many steps from the middle of a cell its level ground reaches, and up to how many cells that
# changed have the ground round them levelled one by one rather than the whole map's.
LEVEL_REACH = math.ceil(STEPS / math.sqrt(3)) + 2 * LEVEL_SMOOTHING + 1
LEVELLED_ALONE = 64
# How much the slope of mountains and of hills, which are far lower, counts in their light.
SLOPE_GAIN, HILL_GAIN = 1.3, 3.6
# Trees and bushes read how the land lies round them from a coarse picture of it (Elevation.lie), at
# points LIE_APART art pixels apart across and down the picture, which is as far on the ground both
# ways; a slope before one of them hides its foot where it rises over it within HIDDEN_WITHIN art
# pixels down the picture.
LIE_APART = (4, 2)
HIDDEN_WITHIN = 16
# How mountainous ground is from its share of mountain cells round it: that share times the gain
# less where it starts, or more where the peak of a single mountain cell stands.
MOUNTAIN_GAIN = 2.4
MOUNTAIN_FROM = 0.15
PEAK_GAIN = 2.2
PEAK_FROM = 0.25
# How far over the most a bound on how mountainous ground is reaches, far more than rounding in
# blending four steps of a raster can add.
BOUND_MARGIN = 1e-6
LIGHT = np.array([-0.68, -0.38, 0.5]) / math.sqrt(0.68**2 + 0.38**2 + 0.5**2)
ROCK_LIT = np.array((150, 132, 112), dtype=np.float32)
ROCK_DARK = np.array((92, 84, 80), dtype=np.float32)
SNOW_LIT = np.array((246, 248, 252), dtype=np.float32)
SNOW_DARK = np.array((150, 168, 198), dtype=np.float32)
FOOTHILL = np.array((74, 98, 54), dtype=np.float32)
SHADOW_TINT = np.array((0.78, 0.84, 1.0), dtype=np.float32)
# Metres above the valley where bare rock starts and snow lies, each varying by its spread.
TREELINE = 300.0
TREELINE_SPREAD = 160.0
SNOWLINE = 950.0
SNOWLINE_SPREAD = 260.0
# The bed graded under track through hills and mountains: level with the ground round it smoothed
# over BED_SMOOTHING steps, all the way out to BED_FLAT cells either side of the track's middle and
# blending back into the ground by BED_EDGE. Flat ground is not graded, and within MEETING steps of
# it less and less is.
BED_FLAT = 0.3
BED_EDGE = 0.65
BED_SMOOTHING = 4
MEETING = 3
# Under a station the bed lies level, as far out as its platform and its house stand: all the way
# out to STATION_FLAT cells from the middle of its track, running on into the bed round it by
# STATION_EDGE, as high as the track runs out of it.
STATION_FLAT = 0.8
STATION_EDGE = 1.4
# Where track runs into a tunnel its bed ends at the mouth, and the rock over the tunnel rises
# from there, CLIFF metres for each cell into it, to its own height or to CRAG metres over the track
# if that is higher. Its foot runs straight across MOUTH_WIDE cells either side of the tunnel and
# then MOUTH_SIDES cells back for each further out.
CLIFF = 1900.0
CRAG = 330.0
MOUTH_WIDE = 0.25
MOUTH_SIDES = 0.8
# Over a tunnel running in towards the viewer the rock rises only as high as the top of its portal at
# once, which would be hidden behind it otherwise, PARAPET metres, and SHOULDER for each cell on.
PARAPET = 150.0
SHOULDER = 260.0
# How many cells from a mouth the rock over its tunnel is worked out, and how far before it; how far
# before it the ground is graded fully for the track, so that rock nearby does not bend it; and how
# fully the ground beside the track is graded where it lies level with it before the walls of the
# portal, not at all and all.
MOUTH_REACH = 1.5
MOUTH_BEFORE = 0.8
MOUTH_NEAR = 0.4
MOUTH_LEVEL = (0.3, 0.8)
# Track runs into a tunnel level and so straight: from LEVEL_FROM cells before its mouth on the bed
# lies as high as it does LEVEL_AT cells before it, and the rock over the tunnel rises from as high
# LEVEL_IN cells in, or half as far where the tunnel comes out again in the next cell, and out to
# LEVEL_ASIDE beside the track: each from where it begins to where it is all so.
LEVEL_FROM = (0.85, 0.5)
LEVEL_AT = 0.75
LEVEL_IN = (1.2, 0.8)
LEVEL_ASIDE = (0.95, 0.6)
# Buildings in the mountains stand on terraces levelled into the slope, each as high as its cell's
# ground is on the whole (cut as much as filled), level out to TERRACE_FLAT of the way from the
# cell's middle to its edges and meeting the slope again by TERRACE_EDGE, beyond its edges;
# NO_TERRACE marks the cells without one. A terrace's floor is gravel, and where its sides are
# steep they are dry-stone walls.
TERRACE_FLAT = 1.15
TERRACE_EDGE = 1.5
NO_TERRACE = -1.0
# The steps from a hex cell to its neighbours, as (column, row), from an even row and an odd one.
HEX_STEPS = (
    ((1, 0), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1)),
    ((1, 0), (1, -1), (0, -1), (-1, 0), (0, 1), (1, 1)),
)
GRAVEL_LIT = np.array((176, 162, 134), dtype=np.float32)
GRAVEL_DARK = np.array((130, 118, 98), dtype=np.float32)
WALL_LIT = np.array((176, 168, 152), dtype=np.float32)
WALL_DARK = np.array((112, 106, 98), dtype=np.float32)
MORTAR = np.array((80, 74, 68), dtype=np.float32)
# How many art pixels of lift each course of a terrace's wall stands, and how long its stones are.
COURSE = 1.6
STONE = 5.0


def smooth(values: FloatArray, radius: int) -> FloatArray:
    """Two passes of a box blur `radius` steps either side, along both axes."""
    if radius < 1:
        return values
    for axis in (0, 1, 0, 1):
        padded = np.pad(
            values, [(radius + 1, radius) if a == axis else (0, 0) for a in (0, 1)], mode="edge"
        )
        sums = np.cumsum(padded, axis=axis)
        width = 2 * radius + 1
        upper = sums[width:] if axis == 0 else sums[:, width:]
        lower = sums[:-width] if axis == 0 else sums[:, :-width]
        values = (upper - lower) / (2 * radius + 1)
    return values


def sample(raster: FloatArray, x: FloatArray, y: FloatArray) -> FloatArray:
    """The raster at fractional raster positions, blended from its four nearest steps."""
    return Blend.at(raster.shape, x, y).read(raster)


class Blend:
    """Where fractional positions fall on rasters of one shape and how much each of the four
    steps round them counts, worked out once to read several rasters at the same positions:
    the flat index of the step before and above each, and how far past it each lies."""

    def __init__(
        self, shape: tuple[int, int], corner: npt.NDArray[np.int64], tx: FloatArray, ty: FloatArray
    ) -> None:
        self.shape = shape
        self._corner, self._tx, self._ty = corner, tx, ty
        self._sx, self._sy = 1 - tx, 1 - ty

    @classmethod
    def at(cls, shape: tuple[int, ...], x: npt.ArrayLike, y: npt.ArrayLike) -> Blend:
        """The blend at raster positions `x`, `y` on rasters of this shape."""
        height, width = shape
        fx = np.asarray(np.clip(np.subtract(x, 0.5), 0, width - 1))
        fy = np.asarray(np.clip(np.subtract(y, 0.5), 0, height - 1))
        x0 = np.minimum(fx.astype(np.int64), width - 2)
        y0 = np.minimum(fy.astype(np.int64), height - 2)
        corner = np.asarray(y0 * width + x0)
        return cls((height, width), corner, np.asarray(fx - x0), np.asarray(fy - y0))

    def where(self, chosen: npt.NDArray[np.bool_]) -> Blend:
        """The same positions, only those chosen."""
        return Blend(self.shape, self._corner[chosen], self._tx[chosen], self._ty[chosen])

    def read(self, raster: FloatArray) -> FloatArray:
        """The raster at these positions."""
        if raster.shape != self.shape:
            raise ValueError("A blend reads only rasters of the shape it was worked out for")
        flat = raster.ravel()
        corner = self._corner
        top = flat[corner] * self._sx
        top += flat[corner + 1] * self._tx
        below = corner + self.shape[1]
        bottom = flat[below] * self._sx
        bottom += flat[below + 1] * self._tx
        top *= self._sy
        bottom *= self._ty
        top += bottom
        return top


@dataclass(frozen=True)
class Heights:
    """What the graphics card needs to raise hills and mountains as Elevation does
    (railroads.ui.pixel.ground_shader): its rasters, STEPS to a cell, of the ground's height, its
    valley floor, how mountainous it is and how its lone peaks stand, four to a step, and how hilly
    it is; and how many metres an art pixel and a plane unit span."""

    rasters: Floats
    hills: Floats
    metres_per_pixel: float
    metres_per_unit: float


# A part of the rasters: its rows and columns of steps.
type Box = tuple[slice, slice]
# The mouth of a tunnel: the plane point in the middle of it, and the way into the rock its portal
# stands facing and the way its track runs in, a unit long each.
type Mouth = tuple[float, float, float, float, float, float]


class Bed(NamedTuple):
    """The bed graded for track, a raster each: how fully each step of the ground is graded, the
    bed's rise there times that share and how many cells into the rock over a tunnel it lies, less
    than 0 before its mouth, down to -MOUTH_BEFORE there and anywhere else; and whether there is any
    tunnel."""

    share: Floats
    rise: Floats
    inside: Floats
    bored: bool


@dataclass(frozen=True)
class Raised:
    """The raised ground over a block of art pixels: how far each is lifted, how high it rises
    above the valley, how mountainous and how hilly it is, how much light its slope catches, how
    steep it is and how fully it is levelled into a building's terrace."""

    lift: Floats
    rise: Floats
    mountains: Floats
    hills: Floats
    shade: Floats
    steep: Floats
    terraced: Floats

    def top(self, rows: int) -> Raised:
        """The same over only the first `rows` rows."""
        return Raised(*(getattr(self, name)[:rows] for name in self.__dataclass_fields__))


@dataclass(frozen=True)
class Lie:
    """How the land lies over a part of the picture, at points LIE_APART art pixels apart from
    (`left`, `top`), `across` of them in a row, row by row: how many art pixels it is lifted, how
    hilly it is, how high up the highest hill each lies (0 in the valleys, 1 on its top), how much
    light its slope catches (LIGHT[2] on flat ground) and whether it shows or a slope before it
    hides it."""

    left: int
    top: int
    across: int
    lift: Floats
    hills: Floats
    high: Floats
    shade: Floats
    shown: npt.NDArray[np.bool_]

    def nearest(self, px: FloatArray, py: FloatArray) -> npt.NDArray[np.int64]:
        """Which of the points lies nearest each of these spots in the picture."""
        cols = np.rint((px - self.left) / LIE_APART[0]).astype(np.int64)
        return np.rint((py - self.top) / LIE_APART[1]).astype(np.int64) * self.across + cols

    def lifted(self, px: FloatArray, py: FloatArray) -> FloatArray:
        """How many art pixels the ground is lifted at each of these spots in the picture, blended
        from the points round it."""
        u, v = (px - self.left) / LIE_APART[0], (py - self.top) / LIE_APART[1]
        col, row = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
        u, v = u - col, v - row
        at = row * self.across + col
        above = self.lift[at] * (1 - u) + self.lift[at + 1] * u
        at += self.across
        return above * (1 - v) + (self.lift[at] * (1 - u) + self.lift[at + 1] * u) * v


def _beside(cells: npt.NDArray[np.bool_]) -> npt.NDArray[np.bool_]:
    """The marked cells and all beside them, in a frame of one cell off the map."""
    rows, cols = cells.shape
    found = np.zeros((rows + 2, cols + 2), dtype=np.bool_)
    for row in range(3):
        for col in range(3):
            found[row : row + rows, col : col + cols] |= cells
    return found


def lighting(raised: Raised) -> Floats:
    """How much brighter or darker each pixel of raised ground is for the way its slope faces
    the light, as a factor: 1 on flat ground. Hills are low, so their slopes count HILL_GAIN as
    much, against SLOPE_GAIN for mountains."""
    m, h, s = raised.mountains, raised.hills, raised.shade
    hilly = np.clip(h * 2, 0, 1) * np.clip(1 - m * 4, 0, 1)
    gain = np.float32(SLOPE_GAIN) + np.float32(HILL_GAIN - SLOPE_GAIN) * hilly
    lit = np.clip(1 + gain * (s - np.float32(LIGHT[2])), 0.55, 1.3)
    return 1 + (lit - 1) * np.clip((m + h) * 4, 0, 1)


class Elevation:
    """The height of every point of one map, and how its hills and mountains are drawn."""

    def __init__(self, tile_map: TileMap, projection: PixelProjection) -> None:
        self.projection = projection
        grid = tile_map.grid
        self._grid = grid
        rows, cols = grid.raster_cells(STEPS)
        land = tile_map.terrain[rows, cols] == Terrain.LAND
        relief = tile_map.relief[rows, cols]
        heights = np.where(land, tile_map.height_m[rows, cols], 0).astype(np.float32)
        self._base = smooth(heights, SMOOTHING).astype(np.float32)
        self._valley = smooth(self._base, VALLEY_SMOOTHING).astype(np.float32)
        mountains = (land & (relief == Relief.MOUNTAINS)).astype(np.float32)
        self._mountains = smooth(mountains, SMOOTHING).astype(np.float32)
        self._peaks = smooth(mountains, PEAK_SMOOTHING).astype(np.float32)
        # How hilly each step is before anything levels it, and the cells always level: water and
        # those a minor river runs through.
        hills = smooth((land & (relief == Relief.HILLS)).astype(np.float32), 3)
        self._hills_bare = hills.astype(np.float32)
        self._step_cells = rows, cols
        # The cells by the hills, the only ones whose level ground changes any.
        hilly = np.zeros(grid.shape, dtype=np.bool_)
        hilly[rows[hills > 0], cols[hills > 0]] = True
        self._by_hills = _beside(hilly)[1:-1, 1:-1]
        self._always_level = self._by_hills & (
            (tile_map.terrain != Terrain.LAND) | (tile_map.stream != 0)
        )
        self._levelled = self._always_level
        self._hills = self._levelled_hills(slice(0, rows.shape[0]), slice(0, rows.shape[1]))
        # The parts of the rasters levelled since `grades` last counted anything else, each with
        # how many it counted then.
        self._settled: list[tuple[int, Box]] = []
        self._relaid = 0
        self._metres_per_pixel = grid.km_per_cell * 1000 / float(np.hypot(*projection.matrix[:, 0]))
        self._metres_per_unit = grid.km_per_cell * 1000
        # How far hills are lifted at the most, where three of the highest run into one.
        above = np.maximum(self._base - self._valley, 0)[self._hills_bare > 0].max(initial=0)
        highest = np.float32(above / 2 + HILL_ROLL * math.cbrt(3) * DOWN_HIGH[1])
        self._hills_lift = min(math.ceil(float(self.to_lift(highest))) + 1, MOST_LIFT)
        self._lifts: dict[tuple[float, float], float] = {}
        # The last lie of the land worked out, with the part of the picture it is of and `grades`
        # then: trees and bushes ask for it, and for parts of it, one after the other.
        self._lay: tuple[tuple[int, int, int, int, int], Lie | None] | None = None
        # How fully the ground at each step is graded into a bed for track, the bed's rise there
        # times that share and how far into the rock over a tunnel it lies (`grade`), or None where
        # no track is.
        self._bed: Bed | None = None
        self.grades = 0
        # How high each cell's terrace rises above its valley, NO_TERRACE where none is; and the
        # height each cell's terrace would have, worked out as first asked for.
        self._terraces = np.full(grid.shape, NO_TERRACE, dtype=np.float32)
        self._levels = np.full(grid.shape, np.nan, dtype=np.float32)
        self._any_terrace = False
        # The cells with a terrace in them or beside them, in a frame of one cell off the map.
        self._near_terrace = np.zeros((grid.rows + 2, grid.cols + 2), dtype=np.bool_)
        middle_x, middle_y = grid.centers()
        self._steep_cells = self.mountainous(middle_x, middle_y) > 0

    @property
    def heights(self) -> Heights:
        """The rasters the graphics card raises the ground from, which never change."""
        rasters = np.stack([self._base, self._valley, self._mountains, self._peaks], axis=-1)
        return Heights(
            rasters.astype(np.float32),
            self._hills,
            self._metres_per_pixel,
            self._metres_per_unit,
        )

    def _levelled_hills(self, rows: slice, cols: slice) -> Floats:
        """How hilly the steps of a part of the rasters are once the ground of the levelled cells
        lies level among the hills round them."""
        reach = 2 * LEVEL_SMOOTHING
        top, left = max(rows.start - reach, 0), max(cols.start - reach, 0)
        round_it = slice(top, rows.stop + reach), slice(left, cols.stop + reach)
        step_rows, step_cols = self._step_cells
        levelled = self._levelled[step_rows[round_it], step_cols[round_it]]
        share = smooth(levelled.astype(np.float32), LEVEL_SMOOTHING)
        share = share[rows.start - top : rows.stop - top, cols.start - left : cols.stop - left]
        level = np.clip(share * LEVEL_GAIN, 0, 1)
        return (self._hills_bare[rows, cols] * (1 - level)).astype(np.float32)

    def settle(self, cells: npt.NDArray[np.bool_]) -> bool:
        """Lays the ground level under every marked cell, one with a building, track or a station
        in it, as rivers and water always lie; returns whether that changed any hill."""
        cells = (cells & self._by_hills) | self._always_level
        changed = np.argwhere(cells != self._levelled)
        if not len(changed):
            return False
        self._levelled = cells
        height, width = self._hills.shape
        self._lifts.clear()
        if len(changed) > LEVELLED_ALONE:
            self._hills = self._levelled_hills(slice(0, height), slice(0, width))
            self._relay()
            return True
        hills = self._hills.copy()
        boxes = []
        for row, col in changed.tolist():
            x, y = (int(float(v) * STEPS) for v in self._grid.center(row, col))
            box = (
                slice(max(y - LEVEL_REACH, 0), min(y + LEVEL_REACH + 1, height)),
                slice(max(x - LEVEL_REACH, 0), min(x + LEVEL_REACH + 1, width)),
            )
            hills[box] = self._levelled_hills(*box)
            boxes.append(box)
        self._hills = hills
        self.grades += 1
        self._settled += [(self.grades, box) for box in boxes]
        return True

    def _relay(self) -> None:
        """Counts a change of the ground that may reach anywhere on the map."""
        self.grades += 1
        self._relaid = self.grades
        self._settled.clear()

    def settled_since(self, grades: int) -> list[Box] | None:
        """The parts of the rasters where the ground was levelled, all that changed in it since
        `grades` counted this many, or None where more than that did."""
        if grades < self._relaid:
            return None
        return [box for at, box in self._settled if at > grades]

    @property
    def hills(self) -> Floats:
        """How hilly the ground is at each step, level where something stands on it (settle)."""
        return self._hills

    @property
    def terraces(self) -> Floats:
        """How high each cell's terrace rises above its valley, NO_TERRACE where none is."""
        return self._terraces

    def terrace(self, cells: npt.NDArray[np.bool_]) -> bool:
        """Levels a terrace into the slope of every marked cell whose middle is mountainous, as
        high as the cell's ground is on the whole; returns whether any terrace changed."""
        wanted = cells & self._steep_cells
        missing = wanted & np.isnan(self._levels)
        if missing.any():
            rows, cols = np.nonzero(missing)
            x, y = self._grid.center(rows, cols)
            ring = np.linspace(0, 2 * math.pi, 7)[:-1]
            dx = np.concatenate([[0.0], 0.38 * np.cos(ring)])
            dy = np.concatenate([[0.0], 0.38 * np.sin(ring)])
            px = (np.asarray(x, dtype=np.float64)[:, None] + dx).ravel()
            py = (np.asarray(y, dtype=np.float64)[:, None] + dy).ravel()
            rise, _, _ = self._rise(
                px, py, Blend.at(self._base.shape, px * STEPS, py * STEPS), terraced=False
            )
            self._levels[rows, cols] = rise.reshape(len(rows), 7).mean(axis=1)
        terraces = np.where(wanted, self._levels, NO_TERRACE).astype(np.float32)
        if np.array_equal(terraces, self._terraces):
            return False
        self._terraces = terraces
        self._any_terrace = bool((terraces >= 0).any())
        self._near_terrace = _beside(terraces >= 0)
        self._lifts.clear()
        self._relay()
        return True

    def terraced(self, x: FloatArray, y: FloatArray) -> tuple[Floats, Floats]:
        """How fully plane points are levelled into the terraces round them, from 0 to 1, and
        how high those rise above their valley, where two meet blended by how fully each
        reaches there."""
        x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
        most = np.zeros(x.shape, dtype=np.float32)
        weight = np.zeros(x.shape, dtype=np.float32)
        total = np.zeros(x.shape, dtype=np.float32)
        if not self._any_terrace:
            return most, total
        here_rows, here_cols = (np.asarray(v) for v in self._grid.cell_at(x, y))
        # Far from every terrace nothing is levelled, so those points are left out.
        near = self._near_terrace[
            np.clip(here_rows + 1, 0, self._grid.rows + 1),
            np.clip(here_cols + 1, 0, self._grid.cols + 1),
        ]
        if not near.all():
            if near.any():
                most[near], total[near] = self.terraced(x[near], y[near])
            return most, total
        odd = (here_rows & 1).astype(bool)
        for step in range(7):
            if step == 0:
                rows, cols = here_rows, here_cols
            else:
                even_col, even_row = HEX_STEPS[0][step - 1]
                odd_col, odd_row = HEX_STEPS[1][step - 1]
                rows = here_rows + np.where(odd, odd_row, even_row)
                cols = here_cols + np.where(odd, odd_col, even_col)
            inside = (rows >= 0) & (cols >= 0) & (rows < self._grid.rows)
            inside &= cols < self._grid.cols
            level = np.full(x.shape, NO_TERRACE, dtype=np.float32)
            level[inside] = self._terraces[rows[inside], cols[inside]]
            on = level >= 0
            if not on.any():
                continue
            mx, my = self._grid.center(rows[on], cols[on])
            reach = hex_reach(x[on] - mx, y[on] - my)
            t = np.clip((TERRACE_EDGE - reach) / (TERRACE_EDGE - TERRACE_FLAT), 0, 1)
            w = (t * t * (3 - 2 * t)).astype(np.float32)
            most[on] = np.maximum(most[on], w)
            weight[on] += w
            total[on] += w * level[on]
        reached = weight > 0
        total[reached] /= weight[reached]
        return most, total

    @property
    def bed(self) -> Bed | None:
        """The bed for track (`grade`), or None where no track is."""
        return self._bed

    def shares(self, x: FloatArray, y: FloatArray) -> tuple[Floats, Floats]:
        """How mountainous and how hilly the ground is at plane points, from 0 to 1."""
        return self._shares(Blend.at(self._mountains.shape, x * STEPS, y * STEPS))

    def mountainous(self, x: FloatArray, y: FloatArray) -> Floats:
        """How mountainous the ground is at plane points, from 0 to 1, as `shares` says."""
        return self._mountainous(Blend.at(self._mountains.shape, x * STEPS, y * STEPS))

    def lie(self, left: int, top: int, width: int, rows: int) -> Lie | None:
        """How the land lies over `width` by `rows` art pixels from (`left`, `top`), for what stands
        on it to read; None where nothing there rises. Its points are the same ones whichever part
        of the picture is asked for, so what stands by the edge of a chunk stands alike in the next."""
        if self._lay is not None:
            (x0, y0, x1, y1, grades), lie = self._lay
            inside = x0 <= left and y0 <= top and left + width <= x1 and top + rows <= y1
            if inside and grades == self.grades:
                return lie
        lie = self._lie(left, top, width, rows)
        self._lay = (left, top, left + width, top + rows, self.grades), lie
        return lie

    def _lie(self, left: int, top: int, width: int, rows: int) -> Lie | None:
        if not self.may_rise(left, top, width, rows + HIDDEN_WITHIN):
            return None
        aside, down = LIE_APART
        first_col, first_row = left // aside, top // down
        cols = (left + width) // aside + 2 - first_col
        wanted = (top + rows) // down + 2 - first_row
        below = HIDDEN_WITHIN // down
        py, px = np.mgrid[0 : wanted + below, 0:cols]
        x, y = self.projection.to_plane((first_col + px) * aside, (first_row + py) * down)
        at = Blend.at(self._base.shape, x * STEPS, y * STEPS)
        base, valley = at.read(self._base), at.read(self._valley)
        rise, _, hills = self._rise(x, y, at, valley)
        shade, _ = self._light(valley.astype(np.float32) + rise, (1 / down, 1 / aside))
        lift = self.to_lift(rise)
        shown = np.ones((wanted, cols), dtype=np.bool_)
        for row in range(1, below + 1):
            shown &= lift[row : row + wanted] - row * down <= lift[:wanted] + 0.5
        high = rise - hills * np.maximum(base - valley, 0) / 2
        high = np.clip(high / HILL_ROLL, 0, 1).astype(np.float32)
        return Lie(
            first_col * aside,
            first_row * down,
            cols,
            *(part[:wanted].ravel() for part in (lift, hills, high, shade, shown)),
        )

    def _mountainous(self, at: Blend) -> Floats:
        m = np.clip(at.read(self._mountains) * MOUNTAIN_GAIN - MOUNTAIN_FROM, 0, 1)
        peak = np.clip(at.read(self._peaks) * PEAK_GAIN - PEAK_FROM, 0, 1)
        return np.maximum(m, peak).astype(np.float32)

    def _shares(self, at: Blend) -> tuple[Floats, Floats]:
        return self._mountainous(at), at.read(self._hills).astype(np.float32)

    def most(self, left: float, top: float, width: float, rows: float) -> tuple[float, float]:
        """At least as mountainous and as hilly as any ground over these art pixels is, from
        the most of each that the steps of the rasters read there hold: a cheap bound, a hair
        over, that lets a block where nothing can rise skip working out its points. Where the
        bound is 0 or less, no ground there is mountainous or hilly at all."""
        px = np.array([left, left + width, left, left + width], dtype=np.float64)
        py = np.array([top, top, top + rows, top + rows], dtype=np.float64)
        x, y = self.projection.to_plane(px, py)
        height, width_steps = self._mountains.shape
        steps = (
            _steps_read(float(y.min()) * STEPS, float(y.max()) * STEPS, height),
            _steps_read(float(x.min()) * STEPS, float(x.max()) * STEPS, width_steps),
        )
        mountains = float(self._mountains[steps].max()) * MOUNTAIN_GAIN - MOUNTAIN_FROM
        peaks = float(self._peaks[steps].max()) * PEAK_GAIN - PEAK_FROM
        return max(mountains, peaks) + BOUND_MARGIN, float(self._hills[steps].max())

    def most_lift(self, left: float, top: float, width: float, rows: float) -> int:
        """How many art pixels the ground over these art pixels may be lifted at the most."""
        mountains, hills = self.most(left, top, width, rows)
        if mountains > 0:
            return MOST_LIFT
        return self._hills_lift if hills > 0 else 0

    def may_rise(self, left: float, top: float, width: float, rows: float) -> bool:
        """Whether any ground over these art pixels may rise, by `most`: False only where none
        can."""
        mountains, hills = self.most(left, top, width, rows)
        return mountains > 0 or hills > 0

    def may_rise_each(
        self, left: FloatArray, top: FloatArray, width: float, rows: float
    ) -> npt.NDArray[np.bool_]:
        """`may_rise` for many blocks of art pixels as big as each other, by where the corner of
        each is."""
        corners = [
            self.projection.to_plane(left + across, top + down)
            for across, down in ((0, 0), (width, 0), (0, rows), (width, rows))
        ]
        xs, ys = np.array([x for x, _ in corners]), np.array([y for _, y in corners])
        sums = self._rising_steps
        height, width_steps = self._mountains.shape
        first_row, last_row = _steps_read_each(ys.min(axis=0), ys.max(axis=0), height)
        first_col, last_col = _steps_read_each(xs.min(axis=0), xs.max(axis=0), width_steps)
        found = sums[last_row, last_col] - sums[first_row, last_col]
        found += sums[first_row, first_col] - sums[last_row, first_col]
        return found > 0

    @cached_property
    def _rising_steps(self) -> npt.NDArray[np.int32]:
        """How many steps of the rasters before each row and column hold ground that `may_rise`
        counts as rising, level ones among hills too."""
        mountains = self._mountains.astype(np.float64) * MOUNTAIN_GAIN - MOUNTAIN_FROM
        peaks = self._peaks.astype(np.float64) * PEAK_GAIN - PEAK_FROM
        rising = (np.maximum(mountains, peaks) + BOUND_MARGIN > 0) | (self._hills_bare > 0)
        height, width = rising.shape
        sums = np.zeros((height + 1, width + 1), dtype=np.int32)
        sums[1:, 1:] = rising.cumsum(axis=0, dtype=np.int32).cumsum(axis=1, dtype=np.int32)
        return sums

    def rise(self, x: npt.ArrayLike, y: npt.ArrayLike) -> tuple[Floats, Floats, Floats]:
        """How many metres plane points rise above their valley, and how mountainous and hilly
        they are; only hills and mountains rise."""
        x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
        return self._rise(x, y, Blend.at(self._base.shape, x * STEPS, y * STEPS))

    def _rise(
        self,
        x: FloatArray,
        y: FloatArray,
        at: Blend,
        valley: FloatArray | None = None,
        graded: bool = True,
        terraced: bool | tuple[Floats, Floats] = True,
    ) -> tuple[Floats, Floats, Floats]:
        """`rise` at points `at` blends, with the valley floor there if it is read already, with
        the beds graded for track unless not `graded` and the terraces of buildings unless not
        `terraced`, which may hold them (`terraced`) already."""
        m, h = self._shares(at)
        rise = np.zeros(m.shape, dtype=np.float32)
        raised = (m > 0) | (h > 0)
        share = level = None
        if terraced is True:
            share, level = self.terraced(x, y)
        elif terraced is not False:
            share, level = terraced
        if share is not None:
            raised |= share > 0
        inside = None
        if graded and self._bed is not None and self._bed.bored:
            inside = at.read(self._bed.inside)
            raised |= inside > 0
        if raised.any():
            rx, ry, rm, rh = x[raised], y[raised], m[raised], h[raised]
            there = at.where(raised)
            base = there.read(self._base)
            valley = there.read(self._valley) if valley is None else valley[raised]
            lifted = np.clip(rm + rh, 0, 1) * np.maximum(base - valley, 0) * 0.5
            # Ridges lift only mountains and rolling ground only hills; elsewhere each adds
            # nothing, so neither is worked out there.
            mountains = rm > 0
            if mountains.any():
                ridges = _ridges(rx[mountains], ry[mountains])
                lifted[mountains] += rm[mountains] ** 1.6 * (
                    MOUNTAIN_FLOOR + MOUNTAIN_RIDGES * ridges
                )
            rolls = rh * (1 - rm) * HILL_ROLL
            rolling = rolls != 0
            if rolling.any():
                lifted[rolling] += rolls[rolling] * _downs(rx[rolling], ry[rolling])
            if share is not None:
                levelled = share[raised]
                lifted = lifted * (1 - levelled) + level[raised] * levelled
            if graded and self._bed is not None:
                bedded, laid = there.read(self._bed.share), there.read(self._bed.rise)
                level = lifted * (1 - bedded) + laid
                if inside is not None:
                    within = inside[raised]
                    even = _smoothstep(-MOUTH_NEAR, 0, within) * _smoothstep(*MOUTH_LEVEL, bedded)
                    level += (laid / np.maximum(bedded, 1e-6) - level) * even
                    crag = np.maximum(lifted, level + CRAG * bedded)
                    level = np.minimum(crag, level + CLIFF * np.maximum(within, 0))
                lifted = level
            rise[raised] = lifted
        return rise, m, h

    def grade(
        self,
        lines: Sequence[FloatArray],
        stations: Sequence[tuple[float, float]] = (),
        tunnels: Sequence[Sequence[Mouth]] = (),
    ) -> None:
        """Grades a bed for track along these lines through the plane, each a row of x and a
        row of y with points no more than a raster step apart: level with the ground round it
        smoothed out, so track climbs hills and mountains evenly instead of over every crag,
        and fully so out to BED_FLAT cells from the line, blending back into the ground by
        BED_EDGE, where it leaves cuttings and banks, and towards the foot of the slope, where it
        comes down to the plain; and dead level round the plane points `stations` stand on,
        STATION_FLAT cells out, as high as the lines run out of them. Only ground that rises is
        graded; the bed takes the place of any graded before."""
        shape = self._base.shape
        share = np.zeros(shape, dtype=np.float32)
        points = [line for line in lines if line.shape[1]]
        if points:
            x, y = np.concatenate(points, axis=1)
            _mark_bed(share, x * STEPS - 0.5, y * STEPS - 0.5)
        floors = [_floor(shape, at) for at in stations]
        laid = share > 0
        for part, flat in floors:
            laid[part] |= flat > 0
        if not laid.any():
            self._graded(None)
            return
        inside = np.full(shape, -MOUTH_BEFORE, dtype=np.float32)
        for mouths in tunnels:
            _mark_mouths(inside, mouths)
        graded, raised = (np.zeros(shape, dtype=np.float32) for _ in range(2))
        # Most of the map lies far from any track on raised ground: each part with some is graded
        # on its own, with the steps round it that smoothing reads.
        reach = 2 * BED_SMOOTHING + 2
        for rows, cols in _parts(laid, 2 * reach):
            top, left = max(rows.start - reach, 0), max(cols.start - reach, 0)
            box = slice(top, rows.stop + reach), slice(left, cols.stop + reach)
            within = [
                ((_shifted(down, top), _shifted(across, left)), flat)
                for (down, across), flat in floors
                if rows.start < down.stop <= rows.stop + reach
                and cols.start < across.stop <= cols.stop + reach
            ]
            mouths = [
                (mouth, 1 / len(tunnel))
                for tunnel in tunnels
                for mouth in tunnel
                if rows.start <= mouth[1] * STEPS <= rows.stop
                and cols.start <= mouth[0] * STEPS <= cols.stop
            ]
            graded[box], raised[box] = self._bed_over(box, share[box], within, inside[box], mouths)
        self._graded(Bed(graded, raised, inside, bool(len(tunnels))))

    def _bed_over(
        self,
        box: Box,
        marks: Floats,
        floors: Sequence[tuple[Box, Floats]],
        inside: Floats,
        mouths: Sequence[tuple[Mouth, float]],
    ) -> tuple[Floats, Floats]:
        """The bed over a part of the rasters (`grade`): how fully each step of it is graded and
        the bed's rise there times that, from how fully the track through it is to be graded, the
        floors of its stations (_floor), in its own steps, and the mouths of its tunnels
        (_level_before)."""
        bored = inside > 0
        track = np.where(bored, 0, marks).astype(np.float32)
        rows, cols = np.nonzero(track > 0)
        x, y = (cols + box[1].start + 0.5) / STEPS, (rows + box[0].start + 0.5) / STEPS
        rise = np.zeros(track.shape, dtype=np.float32)
        rise[rows, cols], _, _ = self._rise(
            x, y, Blend.at(self._base.shape, x * STEPS, y * STEPS), None, False
        )
        along = smooth(track, BED_SMOOTHING)

        def averaged(values: Floats) -> Floats:
            """Each step's average of the track round it."""
            total = smooth(values * track, BED_SMOOTHING)
            return np.divide(total, along, out=np.zeros_like(track), where=along > 1e-6)

        # The bed is the rise of the ground along the track averaged, coming down towards where
        # the track runs out onto flat ground; and what is graded meets flat ground at its own
        # height, as only ground that rises is lifted.
        rising = self._rising(box)
        leaving = _smoothstep(0.5, 1, averaged(rising.astype(np.float32)))
        near = _smoothstep(0, MEETING, _depth(rising | bored, MEETING))
        # Before the mouth of a tunnel it is graded fully, however fast the rock beside it rises.
        near = np.maximum(near, _smoothstep(-MOUTH_BEFORE, -MOUTH_NEAR, inside))
        bed, graded = averaged(rise) * leaving, marks * near
        corner = box[1].start, box[0].start
        if not floors:
            _level_before(bed, track, corner, mouths)
            return graded, bed * graded
        weight, total, most = (np.zeros(track.shape, dtype=np.float32) for _ in range(3))
        for part, flat in floors:
            # As high as the track runs out of the station.
            rim = track[part] * flat * (1 - flat)
            weight[part] += flat
            total[part] += flat * (bed[part] * rim).sum() / max(rim.sum(), 1e-6)
            np.maximum(most[part], flat, out=most[part])
        # Where two floors meet they blend, and the bed round them comes to their height.
        level = np.divide(total, weight, out=np.zeros_like(total), where=weight > 0)
        bed = averaged(rise * (1 - most) + level * most) * leaving
        most *= near
        graded *= 1 - most
        both = graded + most
        bed = np.divide(bed * graded + level * most, both, out=bed, where=both > 0)
        _level_before(bed, track, corner, mouths)
        return both, bed * both

    def _rising(self, box: Box) -> npt.NDArray[np.bool_]:
        """Which steps of a part of the rasters lie on hills or mountains."""
        mountains = self._mountains[box] * MOUNTAIN_GAIN - MOUNTAIN_FROM
        peaks = self._peaks[box] * PEAK_GAIN - PEAK_FROM
        return (np.maximum(mountains, peaks) > 0) | (self._hills[box] > 0)

    def _graded(self, bed: Bed | None) -> None:
        """Takes up a new bed for track, counting it in `grades` only once it is in place, so
        whatever keeps lifts worked out under the old one knows to forget them."""
        self._bed = bed
        self._lifts.clear()
        self._relay()

    def to_lift(self, rise: Floats) -> Floats:
        """How many art pixels ground that rises so many metres is lifted in the picture."""
        lift = rise / self._metres_per_pixel * EXAGGERATION * TILT
        return np.clip(lift, 0, MOST_LIFT).astype(np.float32)

    def lift(self, x: npt.ArrayLike, y: npt.ArrayLike) -> npt.NDArray[np.float64]:
        """How many art pixels plane points are lifted in the picture."""
        rise, _, _ = self.rise(x, y)
        return self.to_lift(rise).astype(np.float64)

    def lift_at(self, x: float, y: float) -> float:
        """How many art pixels one plane point is lifted, remembered for the points marks on the
        map ask about frame after frame, up to LIFTS_KEPT of them."""
        lift = self._lifts.get((x, y))
        if lift is None:
            if len(self._lifts) >= LIFTS_KEPT:
                self._lifts.clear()
            lift = self._lifts[(x, y)] = float(self.lift(x, y))
        return lift

    def lifts_at(self, x: FloatArray, y: FloatArray) -> FloatArray:
        """lift_at of several points, those not remembered yet worked out together."""
        points = list(zip(x.ravel().tolist(), y.ravel().tolist(), strict=True))
        missing = [point for point in dict.fromkeys(points) if point not in self._lifts]
        if missing:
            if len(self._lifts) + len(missing) > LIFTS_KEPT:
                self._lifts.clear()
                missing = list(dict.fromkeys(points))
            lifts = self.lift(*np.array(missing).T)
            self._lifts.update(zip(missing, lifts.tolist(), strict=True))
        return np.array([self._lifts[point] for point in points]).reshape(x.shape)

    def area(
        self,
        left: int,
        top: int,
        width: int,
        rows: int,
        resolution: int = 1,
        points: Lattice | None = None,
    ) -> Raised | None:
        """The raised ground over `width` by `rows` art pixels from (`left`, `top`), at the
        middle of each of `resolution` pixels a side in every art pixel, with its lift in those
        pixels; None where nothing there rises. `points` may hold their plane points already."""
        if not self.may_rise(left, top, width, rows):
            return None
        k = resolution
        if points is None or points.k != k or not points.holds(left, top, width, rows):
            points = Lattice(self.projection, left, top, width, rows, k)
        x, y = points.plane(left, top, width, rows)
        at = Blend.at(self._base.shape, x * STEPS, y * STEPS)
        valley = at.read(self._valley)
        terrace = self.terraced(x, y)
        rise, m, h = self._rise(x, y, at, valley, terraced=terrace)
        if not (m > 0).any() and not (h > 0).any():
            return None
        height = valley.astype(np.float32) + rise
        shade, steep = self._light(height, (k, k))
        return Raised(self.to_lift(rise) * k, rise, m, h, shade, steep, terrace[0])

    def rises_in(self, left: int, top: int, width: int, rows: int) -> bool:
        """Whether any ground over these art pixels rises, or would if nothing stood on it, from a
        sample every few pixels."""
        if not self.may_rise_each(np.array([left]), np.array([top]), width, rows)[0]:
            return False
        py, px = np.mgrid[0:rows:4, 0:width:4]
        x, y = self.projection.to_plane(left + px + 0.5, top + py + 0.5)
        at = Blend.at(self._mountains.shape, x * STEPS, y * STEPS)
        return bool((self._mountainous(at) > 0).any() or (at.read(self._hills_bare) > 0).any())

    def _light(
        self, height: Floats, resolution: tuple[float, float] = (1, 1)
    ) -> tuple[Floats, Floats]:
        """How much light ground of these heights, `resolution` of them to an art pixel down and
        across, catches, and how steep it is (0 flat, nearing 1 sheer)."""
        per_row, per_col = np.gradient(height)
        per_row, per_col = per_row * resolution[0], per_col * resolution[1]
        # A plane step moves the pixel by the projection's columns, so height per plane unit is
        # height per pixel along them.
        m = self.projection.matrix
        gx = (per_col * m[0, 0] + per_row * m[1, 0]) / self._metres_per_unit
        gy = (per_col * m[0, 1] + per_row * m[1, 1]) / self._metres_per_unit
        nz = 1.0 / np.sqrt(1 + gx**2 + gy**2)
        shade = np.clip((-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) * nz, 0, 1)
        return shade.astype(np.float32), (1 - nz).astype(np.float32)

    def colour(
        self,
        rgb: Floats,
        raised: Raised,
        x: FloatArray,
        y: FloatArray,
        rocky: npt.NDArray[np.bool_],
    ) -> None:
        """Lights and colours raised ground in place: `rgb` is the flat ground's colour over the
        same art pixels, at plane points `x`, `y`; `rocky` marks mountain cells, which take the
        mountains' colours fully once their mountains start to rise, so a lone low mountain cell
        does not show its edges."""
        m, h, s, steep = raised.mountains, raised.hills, raised.shade, raised.steep
        lit = lighting(raised)
        rgb *= lit[..., None]
        under = mountain_cover(m, rocky)
        chosen = under > 0
        if not chosen.any():
            return
        s, st, above, mm, hh = s[chosen], steep[chosen], raised.rise[chosen], m[chosen], h[chosen]
        xs, ys = x[chosen], y[chosen]
        fx, fy = xs.astype(np.float32), ys.astype(np.float32)
        u = under[chosen][:, None]
        foothill = FOOTHILL * (0.9 + 0.2 * noise(fx, fy, 0.3, 13))[:, None]
        col = rgb[chosen] * (1 - u) + foothill * u * lit[chosen][:, None]
        # Bare rock and snow cover ground only above the treeline and the snowline, which never
        # lie below TREELINE and SNOWLINE less 140 metres, and ground they don't cover keeps its
        # colour exactly; so their noise is worked out only where they may show.
        bare = (above - np.float64(TREELINE)) / 200 + st * 1.4 - 0.3 > 0
        if bare.any():
            at = np.flatnonzero(bare)
            treeline = TREELINE + TREELINE_SPREAD * noise(fx[at], fy[at], 0.7, 8)
            cover = np.clip((above[at] - treeline) / 200 + st[at] * 1.4 - 0.3, 0, 1) * mm[at]
            grain = noise(fx[at], fy[at], 0.05, 7)[:, None]
            rock = ROCK_DARK + (ROCK_LIT - ROCK_DARK) * np.clip(s[at] * 1.3 - 0.2, 0, 1)[:, None]
            rock = rock * (0.9 + 0.2 * grain)
            rock = np.where((st[at] > 0.55)[:, None], rock * 0.85, rock)
            col[at] = col[at] * (1 - cover[:, None]) + rock * cover[:, None]
        lying = np.clip(1.8 - st * 2.0, 0, 1)
        snowy = ((above - (np.float64(SNOWLINE) - 140 * (1 - s))) / 140 > 0) & (lying > 0)
        if snowy.any():
            at = np.flatnonzero(snowy)
            snowline = (
                SNOWLINE + SNOWLINE_SPREAD * noise(fx[at], fy[at], 0.6, 9) - 140 * (1 - s[at])
            )
            snow = np.clip((above[at] - snowline) / 140, 0, 1) * lying[at] * mm[at]
            ribs = st[at] > 0.3
            ribs[ribs] = ridged(xs[at][ribs] * 3.0, ys[at][ribs] * 0.8, 0.12, 14) > 0.55
            snow = np.where(ribs, snow * 0.25, snow)[:, None]
            white = SNOW_DARK + (SNOW_LIT - SNOW_DARK) * np.clip(s[at] * 1.5 - 0.35, 0, 1)[:, None]
            col[at] = col[at] * (1 - snow) + white * snow
        terraced = raised.terraced[chosen]
        if (terraced > 0).any():
            at = np.flatnonzero(terraced > 0)
            t = terraced[at]
            wall = np.minimum(t * 4, 1) * _smoothstep(0.04, 0.2, st[at])
            floor = (np.clip((t - 0.6) / 0.4, 0, 1) * (1 - wall))[:, None]
            gravel = (
                GRAVEL_DARK + (GRAVEL_LIT - GRAVEL_DARK) * np.clip(s[at] * 1.3 - 0.2, 0, 1)[:, None]
            )
            gravel = gravel * (0.9 + 0.2 * noise(fx[at], fy[at], 0.05, 7))[:, None]
            col[at] = col[at] * (1 - floor) + gravel * floor
            lift = self.to_lift(above[at]) / COURSE
            course = np.floor(lift).astype(np.int64)
            px, _ = self.projection.to_pixels(xs[at], ys[at])
            shifted = np.floor(px).astype(np.int64) + (course & 1) * 2
            joint = (lift - course < 0.22) | (np.mod(shifted, int(STONE)) == 0)
            stone = WALL_DARK + (WALL_LIT - WALL_DARK) * np.clip(s[at] * 1.4 - 0.2, 0, 1)[:, None]
            grain = _stone_grain(course, np.floor_divide(shifted, int(STONE)))
            stone = stone * (0.88 + 0.24 * grain)[:, None]
            face = np.where(joint[:, None], MORTAR, stone)
            col[at] = col[at] * (1 - wall[:, None]) + face * wall[:, None]
        dark = (np.clip((0.45 - s) * 2, 0, 1) * (mm + 0.3 * hh))[:, None]
        rgb[chosen] = col * (1 - dark * (1 - SHADOW_TINT) * 0.6)

    def ground_at(self, px: float, py: float) -> tuple[float, float]:
        """The plane point that shows at an art pixel: the nearest one raised up to it."""
        rows = py + np.arange(MOST_LIFT + 1)
        x, y = self.projection.to_plane(np.full(rows.shape, px), rows)
        reach = self.lift(x, y) >= np.arange(MOST_LIFT + 1)
        d = int(np.flatnonzero(reach)[-1]) if reach.any() else 0
        return float(x[d]), float(y[d])


def _parts(marks: npt.NDArray[np.bool_], apart: int) -> list[Box]:
    """Boxes of a raster that hold all its marked steps, cut apart wherever more than `apart` rows
    or columns in a row hold none."""
    found = []
    left: list[Box] = [(slice(0, marks.shape[0]), slice(0, marks.shape[1]))]
    while left:
        rows, cols = left.pop()
        downs = [_shifted(run, -rows.start) for run in _runs(marks[rows, cols].any(axis=1), apart)]
        for down in downs:
            runs = _runs(marks[down, cols].any(axis=0), apart)
            boxes = [(down, _shifted(run, -cols.start)) for run in runs]
            whole = len(downs) == 1 and len(boxes) == 1
            (found if whole else left).extend(boxes)
    return found


def _runs(marks: npt.NDArray[np.bool_], apart: int) -> list[slice]:
    """The runs of marked steps along a row, more than `apart` steps from each other."""
    at = np.flatnonzero(marks)
    gaps = np.flatnonzero(np.diff(at) > apart)
    firsts, lasts = [at[0], *at[gaps + 1]], [*at[gaps], at[-1]]
    return [slice(int(a), int(b) + 1) for a, b in zip(firsts, lasts, strict=True)]


def _shifted(steps: slice, by: int) -> slice:
    """A run of steps as counted from the step `by`."""
    return slice(steps.start - by, steps.stop - by)


def _eroded(marks: npt.NDArray[np.bool_], corners: bool) -> npt.NDArray[np.bool_]:
    """The marked steps with all those beside them marked too, with `corners` those at their
    corners as well."""
    padded = np.pad(marks, 1, mode="edge")
    if corners:
        down = padded[:-2] & padded[1:-1] & padded[2:]
        return down[:, :-2] & down[:, 1:-1] & down[:, 2:]
    down = padded[:-2, 1:-1] & marks & padded[2:, 1:-1]
    return down & padded[1:-1, :-2] & padded[1:-1, 2:]


def _depth(marks: npt.NDArray[np.bool_], most: int) -> Floats:
    """How many steps into the marked ground each step lies, up to `most`: 0 where it or any step
    beside it is not marked."""
    deep = np.zeros(marks.shape, dtype=np.float32)
    for step in range(most):
        marks = _eroded(marks, corners=step % 2 == 0)
        deep += marks
    return deep


def _smoothstep(low: float, high: float, value: Floats) -> Floats:
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def _stone_grain(course: npt.NDArray[np.int64], stone: npt.NDArray[np.int64]) -> Floats:
    """A steady random number from 0 to 1 for each stone of a wall, by its course and place."""
    h = (course * 73856093) ^ (stone * 19349663)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h >> 8) & 0xFFFF).astype(np.float32) / 65535


def hex_reach(dx: FloatArray, dy: FloatArray) -> FloatArray:
    """How far plane offsets from a hex cell's middle reach towards its edges: 1 on an edge,
    whichever way it faces."""
    across = 0.5 * np.asarray(dx)
    up = np.asarray(dy) * (math.sqrt(3) / 2)
    return 2 * np.maximum(np.abs(dx), np.maximum(np.abs(across + up), np.abs(up - across)))


def mountain_cover(mountains: Floats, rocky: npt.NDArray[np.bool_]) -> Floats:
    """How fully raised ground takes the mountains' own colours over its ground's, from 0 to 1:
    as far as it is mountainous, and fully on mountain cells (`rocky`) once their mountains start
    to rise. Where it is 1 the ground's own colour does not show at all."""
    return np.maximum(mountains, rocky * np.clip(mountains * 3, 0, 1))


def _mark_bed(share: Floats, x: FloatArray, y: FloatArray) -> None:
    """Marks in `share` how fully each step is graded for track through these raster positions:
    fully out to BED_FLAT cells from the nearest, then less and less out to BED_EDGE."""
    height, width = share.shape
    reach = math.ceil(BED_EDGE * STEPS)
    cx, cy = np.rint(x).astype(np.int64), np.rint(y).astype(np.int64)
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            sx, sy = cx + dx, cy + dy
            away = np.hypot(sx - x, sy - y) / STEPS
            graded = np.clip((BED_EDGE - away) / (BED_EDGE - BED_FLAT), 0, 1).astype(np.float32)
            on = (graded > 0) & (sx >= 0) & (sx < width) & (sy >= 0) & (sy < height)
            np.maximum.at(share, (sy[on], sx[on]), graded[on])


def _mark_mouths(inside: Floats, mouths: Sequence[Mouth]) -> None:
    """Marks in `inside` how many cells into the rock over a tunnel with these mouths each step
    round them lies, the least of how far behind each mouth and of how far in from the sides."""
    height, width = inside.shape
    x, y = (np.array([mouth[k] for mouth in mouths]) * STEPS - 0.5 for k in range(2))
    reach = math.ceil(MOUTH_REACH * STEPS)
    top, left = max(0, math.floor(y.min()) - reach), max(0, math.floor(x.min()) - reach)
    bottom, right = min(height, math.ceil(y.max()) + reach), min(width, math.ceil(x.max()) + reach)
    rows, cols = np.arange(top, bottom)[:, None], np.arange(left, right)
    found = np.full((bottom - top, right - left), MOUTH_REACH, dtype=np.float32)
    for mx, my, dx, dy, _, _ in mouths:
        ax, ay = (cols + 0.5) / STEPS - mx, (rows + 0.5) / STEPS - my
        behind, aside = ax * dx + ay * dy, np.abs(ay * dx - ax * dy)
        if dy > 0:
            low = np.minimum(behind, PARAPET / CLIFF) + behind * (SHOULDER / CLIFF)
            behind = np.where(behind > 0, low, behind)
        face = behind - np.maximum(aside - MOUTH_WIDE, 0) * MOUTH_SIDES
        found = np.minimum(found, np.minimum(face, MOUTH_REACH - behind))
    part = inside[top:bottom, left:right]
    np.maximum(part, found, out=part)


def _level_before(
    bed: Floats, track: Floats, corner: tuple[int, int], mouths: Sequence[tuple[Mouth, float]]
) -> None:
    """Levels a part of the bed, whose first step is at this column and row, before the mouths of
    tunnels, each with the share of its tunnel's cell that is its own: as high as it lies LEVEL_AT
    cells before each, where `track` comes out that far."""
    left, top = corner
    rows, cols = np.arange(bed.shape[0])[:, None] + top + 0.5, np.arange(bed.shape[1]) + left + 0.5
    for (mx, my, _, _, wx, wy), share in mouths:
        there = Blend.at(
            bed.shape,
            np.array([(mx - wx * LEVEL_AT) * STEPS - left]),
            np.array([(my - wy * LEVEL_AT) * STEPS - top]),
        )
        level, tracked = float(there.read(bed)[0]), float(there.read(track)[0])
        ax, ay = cols / STEPS - mx, rows / STEPS - my
        before, aside = -(ax * wx + ay * wy), np.abs(ay * wx - ax * wy)
        even = _smoothstep(*LEVEL_FROM, before) * _smoothstep(*LEVEL_IN, -before / share)
        even = even * _smoothstep(*LEVEL_ASIDE, aside) * min(1.0, tracked)
        bed += ((level - bed) * even).astype(np.float32)


def _floor(shape: tuple[int, ...], at: tuple[float, float]) -> tuple[tuple[slice, slice], Floats]:
    """The part of the raster round a station standing at a plane point, and how fully each step
    of it is levelled into its floor: fully out to STATION_FLAT cells, then less and less out to
    STATION_EDGE."""
    x, y = at[0] * STEPS - 0.5, at[1] * STEPS - 0.5
    reach = math.ceil(STATION_EDGE * STEPS) + 1
    top, left = max(0, round(y) - reach), max(0, round(x) - reach)
    bottom, right = min(shape[0], round(y) + reach + 1), min(shape[1], round(x) + reach + 1)
    rows, cols = np.arange(top, bottom)[:, None], np.arange(left, right)
    away = np.hypot(cols - x, rows - y) / STEPS
    flat = _smoothstep(0, STATION_EDGE - STATION_FLAT, STATION_EDGE - away)
    return (slice(top, bottom), slice(left, right)), flat.astype(np.float32)


def _ridges(x: FloatArray, y: FloatArray) -> FloatArray:
    """How high mountain ridges, winding by noise, stand at plane points, from 0 to 1."""
    # Noise turns its points to float32; turned once, they serve every scale.
    fx, fy = x.astype(np.float32), y.astype(np.float32)
    wx = x + 0.9 * (noise(fx, fy, 2.5, 11) - 0.5)
    wy = y + 0.9 * (noise(fx, fy, 2.5, 12) - 0.5)
    fx, fy = wx.astype(np.float32), wy.astype(np.float32)
    big = ridged(fx, fy, 2.6, 1)
    ridges = 0.55 * big + 0.28 * big * ridged(fx, fy, 1.0, 2)
    return ridges + 0.12 * ridged(fx, fy, 0.42, 3) + 0.05 * ridged(fx, fy, 0.16, 6)


def _downs(x: FloatArray, y: FloatArray) -> Floats:
    """How high hills stand at plane points, from 0 on the floor of the valleys between them to about
    1 on the highest. Each is a hill of its own: one to a square DOWN_GAP cells a side, its top
    somewhere in it, as high as DOWN_HIGH and as broad as DOWN_BROAD tell by chance, longer one way
    than the other and lying any way round, its outline wandering and spurs running down its sides;
    hills that meet run into each other over a saddle."""
    fx, fy = x.astype(np.float32), y.astype(np.float32)
    total = np.zeros(fx.shape, dtype=np.float32)
    if not total.size:
        return total
    wx, wy = _wandered(fx, fy)
    gx, gy = np.floor(wx / DOWN_GAP).astype(np.int64), np.floor(wy / DOWN_GAP).astype(np.int64)
    # The hills of all squares in the box round the points and beside it are worked out once, unless
    # the points lie so far apart that working them out for each point is less.
    west, north = int(gx.min()) - 1, int(gy.min()) - 1
    cols, rows = int(gx.max()) + 2 - west, int(gy.max()) + 2 - north
    boxed = None
    if cols * rows <= 9 * total.size:
        boxed = _hills(
            *(part.ravel() for part in np.mgrid[west : west + cols, north : north + rows])
        )
    middle = (gx - west) * rows + gy - north
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if boxed is None:
                hill = _hills(gx + dx, gy + dy)
            else:
                square = middle + dx * rows + dy
                hill = tuple(part[square] for part in boxed)
            top_x, top_y, across, both, up, high = hill
            off_x, off_y = wx - top_x, wy - top_y
            near = 1 - (across * off_x + both * off_y) * off_x - up * off_y * off_y
            np.maximum(near, 0, out=near)
            near *= near
            total += high * near * near * near
    high = np.cbrt(total) * _run(fx, fy)
    spurs = (noise(wx, wy, DOWN_SPURS[0], 28) * 2 - 1).astype(np.float32)
    flank = np.clip(high * 3, 0, 1) * np.clip((1 - high) * 2, 0, 1)
    return (high * (1 + np.float32(DOWN_SPURS[1]) * flank * (np.float32(0.25) - spurs**2))).astype(
        np.float32
    )


def hill_tops(x: FloatArray, y: FloatArray) -> tuple[Floats, Floats, Floats, Floats]:
    """The hills of _downs whose tops may lie within a cell of these plane points, one to a square:
    the x and y of each one's top, how far its foot reaches to either side of that, and how high it
    is."""
    # An outline wanders less than a square, so each stands in a square round one of the points.
    ix, iy = (np.floor(part / DOWN_GAP).astype(np.int64) + 1 for part in (x, y))
    near = np.zeros((iy.max(initial=0) + 2, ix.max(initial=0) + 2), dtype=np.bool_)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near[iy + dy, ix + dx] = True
    iy, ix = np.nonzero(near)
    top_x, top_y, across, both, up, high = _hills(ix - 1, iy - 1)
    # Its top lies where its outline wanders to from the top found, so each step takes off what
    # the last one still wandered past it.
    x, y = top_x, top_y
    for _ in range(TOP_STEPS):
        wx, wy = _wandered(x, y)
        x, y = x + top_x - wx, y + top_y - wy
    return x, y, np.sqrt(up / (across * up - both * both / 4)), np.cbrt(high) * _run(x, y)


def _wandered(x: Floats, y: Floats) -> tuple[Floats, Floats]:
    """Where plane points lie to the hills of _downs, whose outlines wander."""
    wx, wy = x, y
    for size, far, seed in DOWN_WANDERS:
        wx = wx + np.float32(far) * (noise(x, y, size, seed) - np.float32(0.5))
        wy = wy + np.float32(far) * (noise(x, y, size, seed + 1) - np.float32(0.5))
    return wx.astype(np.float32), wy.astype(np.float32)


def _run(x: Floats, y: Floats) -> Floats:
    """How much of their height hills have at plane points, in a run of high ones or of low ones."""
    run = np.clip((noise(x, y, DOWN_RUNS[0], 33) - np.float32(0.3)) * np.float32(2.5), 0, 1)
    return np.float32(DOWN_RUNS[1]) + np.float32(1 - DOWN_RUNS[1]) * run


def _hills(ix: npt.NDArray[np.int64], iy: npt.NDArray[np.int64]) -> tuple[Floats, ...]:
    """The hill of each of these squares of _downs: where its top lies in the plane; how far down its
    side a point is, 0 on the top and 1 at its foot, as the parts of how far off the top it lies
    squared across the plane, across times up it and squared up it; and how high it is, cubed."""

    def one(low: float, most: float, seed: int) -> Floats:
        return np.float32(low) + np.float32(most - low) * table_hash(ix, iy, seed)

    stray = DOWN_STRAY / 2
    top_x = (ix + one(0.5 - stray, 0.5 + stray, 25)) * DOWN_GAP
    top_y = (iy + one(0.5 - stray, 0.5 + stray, 26)) * DOWN_GAP
    broad, long, turn = one(*DOWN_BROAD, 23), one(*DOWN_LONG, 29), one(0.0, math.pi, 24)
    c, s = np.cos(turn), np.sin(turn)
    thin = long * long
    parts = (c * c + thin * s * s, 2 * c * s * (1 - thin), s * s + thin * c * c)
    high = one(*DOWN_HIGH, 27) * np.minimum(broad / long / np.float32(DOWN_FULL), 1)
    return tuple(
        part.astype(np.float32)
        for part in (top_x, top_y, *(part / (broad * broad) for part in parts), high**3)
    )


def _steps_read(low: float, high: float, size: int) -> slice:
    """The steps of a raster `size` steps long that blending reads at any position from `low`
    to `high`, and one more each way for positions rounded a hair outside them."""
    first = min(int(np.clip(low - 0.5, 0, size - 1)), size - 2)
    last = min(int(np.clip(high - 0.5, 0, size - 1)), size - 2) + 1
    return slice(max(first - 1, 0), min(last + 1, size - 1) + 1)


def _steps_read_each(
    low: FloatArray, high: FloatArray, size: int
) -> tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]]:
    """Where the steps `_steps_read` finds begin and end for many places at once, given in cells."""
    first = np.minimum(np.clip(low * STEPS - 0.5, 0, size - 1).astype(np.int64), size - 2)
    last = np.minimum(np.clip(high * STEPS - 0.5, 0, size - 1).astype(np.int64), size - 2) + 1
    return np.maximum(first - 1, 0), np.minimum(last + 1, size - 1) + 1


def raycast(lift: Floats, rows: int, cols: int) -> npt.NDArray[np.int64]:
    """How many rows below each of `rows` by `cols` pixels lies the point that shows there: the
    nearest one whose lift reaches up to it. `lift` covers at least the highest lift's rows more."""
    highest = int(lift.max())
    # Rows further down that reach a pixel overwrite those nearer, leaving the furthest; a lift
    # reaches a whole number of rows exactly when its whole part does.
    whole = np.floor(lift).astype(np.int16 if highest < 1 << 15 else np.int64)
    offset = np.zeros((rows, cols), dtype=whole.dtype)
    for d in range(1, highest + 1):
        np.copyto(offset, d, where=whole[d : d + rows, :cols] >= d)
    return offset.astype(np.int64)


def crossings(lift: Floats, offset: npt.NDArray[np.int64]) -> FloatArray:
    """Where between the row `offset` below each pixel and the row after it the raised ground
    passes exactly through the pixel, from 0 at the first to 1 at the next. A slope facing the
    viewer steeply spreads each row over several pixels, which blend from one row to the next
    by this rather than standing in bands."""
    rows, cols = offset.shape
    at = np.arange(rows)[:, None] + offset
    across = np.arange(cols)[None, :]
    last = lift.shape[0] - 1
    here = lift[np.minimum(at, last), across] - offset
    drop = here - (lift[np.minimum(at + 1, last), across] - offset - 1)
    share = np.divide(here, drop, out=np.zeros(offset.shape), where=drop > 0)
    return np.clip(share, 0.0, 1.0)


def raise_picture(
    picture: FloatArray,
    offset: npt.NDArray[np.int64],
    resolution: int,
    between: FloatArray | None = None,
) -> FloatArray:
    """The picture as seen with its ground lifted: each pixel taken from the rows `offset` art
    pixels below it, `picture` holding `resolution` pixels for every art pixel and enough rows;
    with `between` (crossings), blended that far towards the art pixel after."""
    if between is not None:
        near = raise_picture(picture, offset, resolution)
        far = raise_picture(picture, offset + 1, resolution)
        share = np.repeat(np.repeat(between, resolution, axis=0), resolution, axis=1)
        share = share.reshape(share.shape + (1,) * (picture.ndim - 2)).astype(picture.dtype)
        return near + (far - near) * share
    k = resolution
    rows, cols = offset.shape[0] * k, offset.shape[1] * k
    art_rows, art_cols = offset.shape
    whole = picture.shape[0] % k == 0 and picture.shape[1] == cols
    if whole and (art_rows + int(offset.max())) * k <= picture.shape[0]:
        # No pixel is taken from below the picture, so each art pixel's rows of pixels come
        # whole from the art pixel its offset below.
        run = k * math.prod(picture.shape[2:])
        runs = picture.reshape(picture.shape[0], art_cols, run)
        below = (np.arange(art_rows)[:, None] + offset) * k
        raised = np.empty((art_rows, k, art_cols, run), dtype=picture.dtype)
        for row in range(k):
            raised[:, row] = runs[below + row, np.arange(art_cols)[None, :]]
        return raised.reshape(rows, cols, *picture.shape[2:])
    fine = np.repeat(np.repeat(offset, k, axis=0), k, axis=1) * k
    shown = np.minimum(np.arange(rows)[:, None] + fine, picture.shape[0] - 1)
    shown *= picture.shape[1]
    shown += np.arange(cols)[None, :]
    return picture.reshape(-1, *picture.shape[2:])[shown]
