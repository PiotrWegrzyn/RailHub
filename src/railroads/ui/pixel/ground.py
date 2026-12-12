"""The ground of the pixel map, worked out at one pixel per art pixel: broad soft patches of a few
shades per biome, meadow, savanna, tundra and desert blended from their own kinds of ground,
water shallow by the shore and deep away from it with lit waves, soft sandy shores, slopes lit from
the top left by the land's real heights, small signs of deposits (sheep grazing wool land, rocks showing their ore elsewhere), fields of crops ploughed
into the ground under farms and rows of trees under orchards. Hills and mountains are raised, lit
and coloured by railroads.ui.pixel.relief. Textures come from noise over the map's plane and from
each pixel's place, so chunks meet without seams and look the same each time they are drawn."""

import math
from dataclasses import replace

import numpy as np
import numpy.typing as npt

from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import Cell, FloatArray, Grid, HexGrid, IntArray
from railroads.sim.steps import Steps, finish
from railroads.sim.tilemap import Deposit, Relief, Terrain, TileMap
from railroads.ui.biomes import Biome, biome_grid
from railroads.ui.building_spots import (
    FARMSTEAD_HEADLAND,
    FARMSTEAD_OUT,
    Plot,
    farmstead_turn,
    first_edge,
    plots_of,
)
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.ground_palette import (
    APRON,
    AROUND,
    BADLANDS_CLAY,
    BADLANDS_EARTH,
    BADLANDS_GRASS,
    BADLANDS_SAGE,
    BANK_SHADE,
    BAYER,
    BEACH,
    BESIDE,
    CLEARING,
    CLEARING_BAYS,
    CLEARING_DEPTH,
    CLEARING_DROP,
    CLEARING_FRAY,
    CLEARING_WOBBLE,
    DEEP_WATER,
    DEPOSIT_SIGNS,
    DEPOSIT_SPECKS,
    DEPTH_FROM,
    DEPTH_SPAN,
    DESERT_GRAVEL,
    DESERT_SAND,
    DRIER_PLAINS,
    EDGE_WANDERS,
    FELLED_BRACKEN,
    FELLED_EARTH,
    FELLED_EDGE,
    FELLED_FLOCK,
    FELLED_LITTER,
    FELLED_MOSS,
    FELLED_PATCH,
    FIELD_KINDS,
    FLOOR_CLIMBS,
    FLOOR_COVER,
    FLOOR_FRAY,
    FLOOR_FRAY_SIZE,
    FLOOR_FROM,
    FLOOR_GAIN,
    FOOT_GAIN,
    FOOT_REACH,
    FOOT_SHADE,
    FOOT_TINT,
    FURTHER,
    GREENER_PLAINS,
    GROVE_FLOOR,
    GROVE_FRAY,
    GROVE_MARGIN,
    GROVE_SOFT,
    GROVE_SOIL,
    GROVES,
    HERD_KINDS,
    HILL_LIFT,
    IN_THE_WOODS,
    JUNGLE_EARTH,
    JUNGLE_FLOOR,
    JUNGLE_GRASS,
    LITTER,
    LITTER_SIZE,
    LUSH,
    LUSH_TINT,
    MAX_SLOPE_SHADES,
    MEADOW_DRY,
    MEADOW_GRASS,
    MEADOW_LIGHT,
    MEADOW_LUSH,
    MEADOW_SHADE,
    MEADOWS,
    OPEN_WATER,
    ORE_ROCK,
    PLAINS_SPAN,
    PLAINS_TINT,
    PLOT_FEATHER,
    PLOT_FRAY,
    PLOT_FRAY_SIZE,
    RAMPS,
    RELIEF_SMOOTHING_CELLS,
    RELIEF_STEPS_PER_CELL,
    ROAD_REACH,
    ROLL_LEAST,
    ROLL_LIGHT,
    ROLL_MOST,
    ROLL_RANGE,
    ROLL_SPAN,
    ROLL_STEP,
    SAND,
    SAVANNA_DAMP,
    SAVANNA_DRY,
    SAVANNA_EARTH,
    SAVANNA_GRASS,
    SHALLOW,
    SHEEP,
    SHEEP_DARK,
    SHORE_MIX,
    SHORE_WATER,
    SLOPE_LIGHT,
    SLOPES,
    SPARKLE,
    SPARKLE_FACING,
    SPARKLE_MIX,
    SPARKLE_SHARE,
    STRIP,
    TAIGA_BERRY,
    TAIGA_FLOOR,
    TAIGA_LICHEN,
    TAIGA_MOSS,
    TAIGA_NEEDLES,
    TREELINE_AT,
    TREELINE_WANDERS,
    TUNDRA_HEATH,
    TUNDRA_LICHEN,
    TUNDRA_MOSS,
    TUNDRAS,
    UP_LEFT,
    WARP,
    WARP_BROAD,
    WARP_FINE,
    WATER,
    WATER_FURTHER,
    WAVE_LIGHT,
    WAVE_RANGE,
    WAVE_STEP,
    WET_GAIN,
    WET_REACH,
    WOODS,
    WOODS_FLOOR,
    YARD_COLOURS,
    Grove,
)
from railroads.ui.pixel.lattice import BoolArray, Lattice
from railroads.ui.pixel.noise import Floats, noise, table_hash
from railroads.ui.pixel.projection import CHUNK, RGB, PixelProjection
from railroads.ui.pixel.relief import (
    LIGHT,
    Blend,
    Elevation,
    Raised,
    lighting,
    mountain_cover,
    sample,
    smooth,
)
from railroads.ui.pixel.road_paint import (
    FINE_MARGIN,
    JOIN_END,
    JOIN_START,
    KIND,
    OUTER,
    WIDEST,
    asphalt,
    bridged,
    dashes,
    feet_of,
    nearest_roads,
    setts,
    street,
    track,
    way_of,
)
from railroads.ui.pixel.road_surfaces import (
    ASPHALT,
    DIRT,
    NO_STREETS,
    SETTS,
    STREET,
    RoadSurfaces,
    Streets,
    road_surfaces,
)
from railroads.ui.pixel.streams import (
    BANK_WIDTH,
    HALF_WIDTH,
    STREAM_BANK,
    STREAM_WATER,
    stream_distance,
    stream_links,
)
from railroads.ui.pixel.town_roads import KeptRoads, Roads, town_roads


class Ground:
    """The ground of one map, drawn a block of art pixels at a time, and what it is drawn from:
    each cell's biome, the slopes' light, and the fields and groves."""

    def __init__(
        self,
        tile_map: TileMap,
        constructions: Constructions,
        projection: PixelProjection,
        angle_deg: float,
        elevation: Elevation,
        streets: Streets = NO_STREETS,
    ) -> None:
        self.tile_map = tile_map
        self.constructions = constructions
        self.projection = projection
        self.elevation = elevation
        # What the streets of towns are like (railroads.ui.pixel.road_surfaces.Streets), set by the
        # world as the years go by, and what they were like when last worked out.
        self.streets = streets
        self._streets_shown = streets
        self._biomes = biome_grid(tile_map)
        land = tile_map.terrain == Terrain.LAND
        self._land = land
        # The cells round each cell that points AROUND a point in it can lie in, and where cells
        # round a cell lie off the map, which never change.
        self._round, self._off_round = _cells_round(tile_map.grid)
        self._hills = land & (tile_map.relief == Relief.HILLS)
        self._relief_light = self._light_slopes(angle_deg)
        self._wet, self._foot = self._surroundings()
        # Each cell's links along the minor rivers through it (railroads.ui.pixel.streams).
        self._streams = stream_links(tile_map)
        # Where buildings stand in the picture, what ground lies round each and how far it
        # reaches, set by the world.
        self.buildings: tuple[FloatArray, FloatArray, npt.NDArray[np.str_], FloatArray] = (
            np.zeros(0),
            np.zeros(0),
            np.zeros(0, dtype=str),
            np.zeros(0),
        )
        # Where logging camps stand in the picture and how far the clearing round each reaches.
        self.clearings: tuple[FloatArray, FloatArray, FloatArray] = (
            np.zeros(0),
            np.zeros(0),
            np.zeros(0),
        )
        self.ramps = np.zeros((len(Biome), 4, 3), dtype=np.float32)
        for biome, ramp in RAMPS.items():
            self.ramps[biome] = ramp
        self._kept_roads = KeptRoads()
        self.refresh()

    def refresh(self) -> None:
        """Works out the biomes and fields again after buildings or forests changed."""
        finish(self.refresh_steps())

    def refresh_steps(self) -> Steps[None]:
        """refresh in steps, the biomes, the woods and the town roads each in one of their own."""
        self._biomes = biome_grid(self.tile_map)
        # Cells with another biome or mountains within two rings of cells round them, whose
        # pixels may take them: those unlike a cell round them, and those beside such a cell.
        kind = self._biomes * 2 + (self.tile_map.relief == Relief.MOUNTAINS)
        unlike = self._off_round | (kind.ravel()[self._round] != kind).any(axis=0)
        self._mixed = unlike | unlike.ravel()[self._round].any(axis=0)
        yield
        built = np.zeros(self.tile_map.grid.shape, dtype=bool)
        woodland = np.zeros(self.tile_map.grid.shape, dtype=bool)
        in_woods: list[Cell] = []
        elsewhere: list[Cell] = []
        for construction in self.constructions:
            if isinstance(construction, Building) and construction.kind in IN_THE_WOODS:
                in_woods.append(construction.cell)
            else:
                elsewhere.append(construction.cell)
        for mask, cells in ((woodland, in_woods), (built, elsewhere)):
            if cells:
                rows, cols = np.array(cells, dtype=np.int64).T
                mask[rows, cols] = True
        # Each cell's say in whether woods cover a point near it: 1 for woods and logging camps, the
        # share of woods round it for mountains, 0 for open land, and CLEARING where anything else
        # is built, so the woods give it room; and the biome whose woods they are.
        woods = np.isin(self._biomes, WOODS) | woodland
        slopes = self._land & np.isin(self._biomes, SLOPES) & ~woods
        around = woods.ravel()[self._round]
        say = np.where(slopes, around.mean(axis=0), woods)
        self._woods = np.where(built, CLEARING, say).astype(np.float32)
        self._woods_of = self._biomes.copy()
        for biome in WOODS:
            of = (self._biomes == biome).ravel()[self._round].sum(axis=0)
            self._woods_of[slopes & (2 * of >= around.sum(axis=0)) & (of > 0)] = biome
        yield
        roads = town_roads(self.constructions, self._kept_roads)
        yield
        surfaces = road_surfaces(self.constructions, roads, self.streets.motoring)
        yield
        self.roads, self.surfaces = roads, surfaces
        self.road_table = _road_table(self.roads, self.surfaces)
        self._road_boxes = _road_boxes(self.roads, self.projection)
        before = getattr(self, "_surfaced", {})
        self._surfaced = dict(
            zip(map(tuple, self.roads.segments.tolist()), self.surfaces.kinds.tolist(), strict=True)
        )
        aged = self.streets.age != self._streets_shown.age
        self._streets_shown = self.streets
        resurfaced = [
            edge for edge, kind in self._surfaced.items() if aged or before.get(edge, kind) != kind
        ]
        self.resurfaced = np.array(resurfaced, dtype=np.float64).reshape(-1, 4)
        yield
        grid = self.tile_map.grid
        self._plots = plots_of(self.constructions, (*FIELD_KINDS, *HERD_KINDS))
        # Where each kind's fields sit in the picture, to find those near a block quickly.
        self._plot_pixels: dict[BuildingKind, tuple[FloatArray, FloatArray]] = {}
        for kind, plots in self._plots.items():
            cells = np.array([plot.cell for plot in plots], dtype=np.int64).reshape(-1, 2)
            px, py = self.projection.to_pixels(*grid.center(cells[:, 0], cells[:, 1]))
            self._plot_pixels[kind] = (np.atleast_1d(px), np.atleast_1d(py))

    def render(
        self,
        left: int,
        top: int,
        rows: int,
        raised: Raised | None = None,
        points: Lattice | None = None,
    ) -> tuple[FloatArray, FloatArray]:
        """The ground over CHUNK art pixels across and `rows` down from (`left`, `top`), as RGB
        from 0 to 255 already multiplied by its alpha, and its alpha: 1 on the map, 0 off it.
        `raised` is the raised ground over at least these pixels, if any rises there; `points`
        may hold their plane points and cells already, and those of the APRON round them.

        Each pixel is coloured by the one kind of ground it shows: water, the meadows'
        grass (_meadow_colour), the desert's sand (_sand_colour), the jungle's floor
        (_jungle_colour), the savanna's grass (_savanna_colour), the tundra (_tundra_colour),
        the taiga's floor (_taiga_colour), the badlands (_badlands_colour) or the plain ramp of
        its biome, each worked out only at its own pixels. Where raised ground
        takes the mountains' colours fully (relief.mountain_cover), its own colour is not
        worked out at all."""
        a = APRON
        around = (left - a, top - a, CHUNK + 2 * a, rows + 2 * a)
        points = _lattice(points, self.projection, self.tile_map.grid, around)
        r, c, inside = points.cells(*around)
        water = _WATER[self._biomes[r, c]]
        # Only shores look at the apron: the colours are worked out inside it.
        inner = (slice(a, a + rows), slice(a, a + CHUNK))
        r, c, inside, wet = r[inner], c[inner], inside[inner], water[inner]
        x, y = points.plane(left, top, CHUNK, rows)
        wr, wc = self.winding(x, y, r, c)
        biomes = self._biomes[wr, wc]
        rocky = self.tile_map.relief[wr, wc] == Relief.MOUNTAINS
        seen = np.ones(x.shape, dtype=bool)
        if raised is not None:
            seen = mountain_cover(raised.mountains[:rows], rocky) < 1
        dry = ~wet
        grasses = {kind: _GRASSES[kind][biomes] & dry & seen for kind in _GRASSES}
        grassy = np.logical_or.reduce(list(grasses.values()))
        plain = dry & seen & ~grassy
        lit = grassy | plain
        light = np.zeros(x.shape, dtype=np.float64)
        light[plain] = sample(
            self._relief_light, x[plain] * RELIEF_STEPS_PER_CELL, y[plain] * RELIEF_STEPS_PER_CELL
        )
        rgb = np.zeros((*x.shape, 3), dtype=np.float32)
        shade = np.zeros(x.shape, dtype=np.int64)
        down, across = np.nonzero(wet & seen)
        if len(down):
            open_water = (down, across)
            rgb[open_water] = self._water(x[open_water], y[open_water], left + across, top + down)
        down, across = np.nonzero(plain)
        if len(down):
            ix, iy = left + across, top + down
            fx, fy = x[plain].astype(np.float32), y[plain].astype(np.float32)
            value = 1.45 + 1.6 * (noise(fx, fy, 2.4, 41) - 0.5)
            value += 0.8 * (noise(fx, fy, 0.75, 42) - 0.5)
            value += 0.45 * (noise(fx, fy, 0.22, 43) - 0.5) + 0.45 * BAYER[iy % 4, ix % 4]
            value += light[plain] + HILL_LIFT * self._hills[r[plain], c[plain]]
            shade[plain] = np.clip(np.rint(value), 0, 3).astype(np.int64)
        rgb[plain] = self.ramps[biomes[plain], shade[plain]]
        for kind, grass in grasses.items():
            if not grass.any():
                continue
            if kind == "meadow":
                lush = self._lush(x[grass], y[grass])[:, None]
                rgb[grass] = _meadow_colour(x[grass], y[grass]) * (1 + (LUSH_TINT - 1) * lush) * 255
            else:
                rgb[grass] = _LAID[kind](x[grass], y[grass]) * 255
        land = lit & dry
        natural = land & ~grassy
        if natural.any():
            rgb[natural] *= self._natural(x[natural], y[natural])
        self._draw_streams(rgb, x, y, r, c, land, left, top)
        self._shores(rgb, water, rows, inside)
        if self.tile_map.deposits is not None:
            _sign_deposits(rgb, self.tile_map.deposits[r, c], left, top, wet)
        alpha = inside.astype(np.float32)
        if raised is not None:
            over = raised.top(rows)
            # Water lies level whatever hills stand round it.
            over = replace(over, hills=np.where(wet, np.float32(0), over.hills))
            self.elevation.colour(rgb, over, x, y, rocky)
        return np.clip(rgb, 0, 255) * alpha[..., None], alpha

    def _draw_streams(
        self, rgb: FloatArray, x: FloatArray, y: FloatArray, r: IntArray, c: IntArray,
        land: BoolArray, left: int, top: int,
    ) -> None:  # fmt: skip
        """Draws the minor rivers over the land of a block: water along their lines and darker
        banks beside it."""
        grid = self.tile_map.grid
        if not isinstance(grid, HexGrid) or not (land & (self._streams[r, c] > 0)).any():
            return
        gap = stream_distance(self._streams, grid, x, y, r, c)
        rgb[land & (gap < BANK_WIDTH)] *= STREAM_BANK
        down, across = np.nonzero(land & (gap < HALF_WIDTH))
        if len(down):
            at = (down, across)
            water = self._water(x[at], y[at], left + across, top + down)
            rgb[at] = (water + np.array(STREAM_WATER, dtype=np.float32)) / 2

    def _water(self, x: FloatArray, y: FloatArray, ix: IntArray, iy: IntArray) -> FloatArray:
        """The colour of water at plane points `x`, `y`, art pixels `ix`, `iy`: shallow or deep
        by how much water lies round it, lit on its waves, with a few glints."""
        at = Blend.at(self._wet.shape, x * RELIEF_STEPS_PER_CELL, y * RELIEF_STEPS_PER_CELL)
        depth = np.clip((at.read(self._wet) - DEPTH_FROM) / DEPTH_SPAN, 0, 1)[:, None]
        colour = np.where(
            depth < 0.5,
            SHALLOW + (OPEN_WATER - SHALLOW) * (depth * 2),
            OPEN_WATER + (DEEP_WATER - OPEN_WATER) * (depth * 2 - 1),
        )
        fx, fy = x.astype(np.float32), y.astype(np.float32)
        e = np.float32(WAVE_STEP)
        here = _waves(fx, fy)
        gx = (_waves(fx + e, fy) - here) / e
        gy = (_waves(fx, fy + e) - here) / e
        facing = -(gx * np.float32(LIGHT[0]) + gy * np.float32(LIGHT[1])) * np.float32(WAVE_LIGHT)
        colour = colour * np.clip(1 + facing, *WAVE_RANGE)[:, None]
        glint = (facing > SPARKLE_FACING) & (table_hash(ix, iy, 403) > 1 - SPARKLE_SHARE)
        colour[glint] = colour[glint] * (1 - SPARKLE_MIX) + SPARKLE * SPARKLE_MIX
        return colour.astype(np.float32)

    def _shores(self, rgb: FloatArray, water: BoolArray, rows: int, inside: BoolArray) -> None:
        """Softens the shores of a block of `rows` by CHUNK pixels: sand fading into the land
        beside water, light shallows fading into the water beside land and the bank's shade on
        the water below it; `water` holds where water is over the APRON round the block."""
        a = APRON
        wet = water[a : a + rows, a : a + CHUNK]
        land = ~water
        sand = np.array(SAND, dtype=np.float32)
        beside = _near(water, a, rows, BESIDE)
        beach = ~wet & ~beside & _near(water, a, rows, FURTHER) & inside
        rgb[beach] = rgb[beach] * (1 - BEACH[1]) + sand * BEACH[1]
        beach = ~wet & beside & inside
        rgb[beach] = rgb[beach] * (1 - BEACH[0]) + sand * BEACH[0]
        beside = _near(land, a, rows, BESIDE) & wet & inside
        rgb[beside] = rgb[beside] * (1 - SHORE_MIX[0]) + SHORE_WATER * SHORE_MIX[0]
        further = _near(land, a, rows, WATER_FURTHER) & wet & inside & ~beside
        rgb[further] = rgb[further] * (1 - SHORE_MIX[1]) + SHORE_WATER * SHORE_MIX[1]
        shaded = _near(land, a, rows, UP_LEFT) & wet & inside & ~beside
        rgb[shaded] *= BANK_SHADE

    def winding(
        self, x: FloatArray, y: FloatArray, r: IntArray, c: IntArray
    ) -> tuple[IntArray, IntArray]:
        """The cells pixels at plane points `x`, `y` in cells `r`, `c` take their biome and
        mountains from, so biomes and mountains meet along a winding line: their own cells, but
        for land near another biome or mountains, the cell under a point pushed by noise (WARP),
        where that cell is not water."""
        near = self._mixed[r, c] & ~_WATER[self._biomes[r, c]]
        if not near.any():
            return r, c
        fx, fy = x[near].astype(np.float32), y[near].astype(np.float32)
        pr, pc = self.tile_map.grid.cell_on_map(*_wound(fx, fy))
        keep = _WATER[self._biomes[pr, pc]]
        wr, wc = r.copy(), c.copy()
        wr[near] = np.where(keep, r[near], pr)
        wc[near] = np.where(keep, c[near], pc)
        return wr, wc

    def _lush(self, x: FloatArray, y: FloatArray) -> FloatArray:
        """How lush the grass at these points is for the water round it, from 0 to LUSH."""
        at = Blend.at(self._wet.shape, x * RELIEF_STEPS_PER_CELL, y * RELIEF_STEPS_PER_CELL)
        return np.clip(at.read(self._wet) * WET_GAIN, 0, 1) * LUSH

    def _natural(self, x: FloatArray, y: FloatArray) -> FloatArray:
        """How much each colour of plain land at these points is multiplied by for the light on
        its swells, the water and the mountains near it."""
        fx, fy = x.astype(np.float32), y.astype(np.float32)
        here = _rolling(fx, fy)
        e = np.float32(ROLL_STEP)
        gx = (_rolling(fx + e, fy) - here) / e
        gy = (_rolling(fx, fy + e) - here) / e
        facing = -(gx * np.float32(LIGHT[0]) + gy * np.float32(LIGHT[1]))
        deep = ROLL_LEAST + (ROLL_MOST - ROLL_LEAST) * noise(fx, fy, ROLL_SPAN, 306)
        roll = np.clip(1 + ROLL_LIGHT * deep * facing, *ROLL_RANGE)
        region = noise(fx, fy, PLAINS_SPAN, 305) * 2 - 1
        plains = np.where((region < 0)[:, None], GREENER_PLAINS, DRIER_PLAINS)
        at = Blend.at(self._wet.shape, x * RELIEF_STEPS_PER_CELL, y * RELIEF_STEPS_PER_CELL)
        lush = np.clip(at.read(self._wet) * WET_GAIN, 0, 1) * LUSH
        foot = np.clip(at.read(self._foot) * FOOT_GAIN, 0, 1) * FOOT_SHADE
        tint = 1 + (plains - 1) * (np.abs(region) * PLAINS_TINT)[:, None]
        tint *= 1 + (LUSH_TINT - 1) * lush[:, None]
        tint *= 1 + (FOOT_TINT - 1) * foot[:, None]
        return (tint * roll[:, None]).astype(np.float32)

    def _surroundings(self) -> tuple[FloatArray, FloatArray]:
        """How much water and how many mountains lie round the ground, from 0 to 1, over
        WET_REACH and FOOT_REACH, on the raster of the slopes' light."""
        grid = self.tile_map.grid
        steps = RELIEF_STEPS_PER_CELL
        rows, cols = grid.raster_cells(steps)
        water = (self.tile_map.terrain[rows, cols] != Terrain.LAND).astype(np.float64)
        mountains = (self.tile_map.relief[rows, cols] == Relief.MOUNTAINS).astype(np.float64)
        wet = smooth(water, round(WET_REACH * steps)).astype(np.float32)
        foot = smooth(mountains, round(FOOT_REACH * steps)).astype(np.float32)
        return wet, foot

    @property
    def shading(self) -> FloatArray:
        """The slopes' light, how much water and how many mountains lie round the ground
        (`_surroundings`) and nothing, four to each step of their raster, for the graphics card."""
        light = self._relief_light.astype(np.float32)
        return np.stack([light, self._wet, self._foot, np.zeros_like(light)], axis=-1)

    @property
    def biomes(self) -> npt.NDArray[np.integer]:
        """Each cell's biome."""
        return self._biomes

    @property
    def hills(self) -> BoolArray:
        """Where land is hilly."""
        return self._hills

    @property
    def woodland(self) -> FloatArray:
        """Each cell's say in whether woods cover a point near it and 1 where it is land, as
        (rows, cols, 2) floats, for the graphics card."""
        return np.stack([self._woods, self._land.astype(np.float32)], axis=-1)

    @property
    def road_boxes(self) -> FloatArray:
        """The box each of the town roads covers in the picture, as rows of left, top, right
        and bottom in art pixels."""
        return self._road_boxes

    @property
    def plot_table(self) -> FloatArray:
        """Every grove, a row each, for the graphics card: where the middle of its cell lies in the
        picture, its cell's row and column, that middle on the plane, which way the plot faces, how
        wide it spreads, and its kind as its place in GROVES."""
        grid = self.tile_map.grid
        parts = []
        for code, kind in enumerate(GROVES):
            plots = self._plots[kind]
            if not plots:
                continue
            px, py = self._plot_pixels[kind]
            cells = np.array([plot.cell for plot in plots], dtype=np.int64).reshape(-1, 2)
            cx, cy = grid.center(cells[:, 0], cells[:, 1])
            facing = np.array([plot.facing for plot in plots], dtype=np.float64).reshape(-1, 2)
            spread = np.array([plot.spread for plot in plots], dtype=np.float64)
            parts.append(
                np.column_stack(
                    [px, py, cells, cx, cy, facing, spread, np.full(len(plots), float(code))]
                ).astype(np.float32)
            )
        if not parts:
            return np.zeros((0, 10), dtype=np.float32)
        return np.concatenate(parts)

    def plots_in(
        self, kind: BuildingKind, left: int, top: int, width: int, rows: int
    ) -> tuple[IntArray, FloatArray, FloatArray]:
        """The fields, groves or pastures of a kind whose cells' middles lie on the art pixels
        `width` across and `rows` down from (`left`, `top`): their cells, as rows of (row, column),
        and where those middles lie."""
        px, py = self._plot_pixels[kind]
        near = np.flatnonzero((px >= left) & (px < left + width) & (py >= top) & (py < top + rows))
        plots = self._plots[kind]
        cells = np.array([plots[i].cell for i in near.tolist()], dtype=np.int64).reshape(-1, 2)
        return cells, px[near], py[near]

    def off_streams(
        self, x: FloatArray, y: FloatArray, rows: IntArray, cols: IntArray, room: float
    ) -> BoolArray:
        """Which plane points (`x`, `y`), in cells (`rows`, `cols`), lie `room` cells or more clear
        of the minor rivers and their banks."""
        gap = self._stream_gap(x, y, rows * self.tile_map.grid.cols + cols)
        return np.ones(x.shape, dtype=bool) if gap is None else gap >= BANK_WIDTH + room

    @property
    def yard_table(self) -> FloatArray:
        """Every building's yard, a row each, for the graphics card: where the building stands
        in the picture, how far its yard reaches, and its kind as its place in YARD_COLOURS."""
        xs, ys, kinds, reaches = self.buildings
        codes = [list(YARD_COLOURS).index(kind) for kind in kinds.tolist()]
        return np.stack([xs, ys, reaches, np.array(codes, dtype=np.float32)], axis=-1).astype(
            np.float32
        )

    @property
    def streams(self) -> npt.NDArray[np.uint8]:
        """Each cell's links along the minor rivers through it (streams.stream_links)."""
        return self._streams

    @property
    def mountains(self) -> BoolArray:
        """Where cells are mountains, which take the mountains' colours as they rise."""
        return self.tile_map.relief == Relief.MOUNTAINS

    def grove_floors(
        self,
        canvas: FloatArray,
        left: int,
        top: int,
        k: int,
        lit: FloatArray | None = None,
        shown: BoolArray | None = None,
        points: Lattice | None = None,
    ) -> None:
        """Paints the floors of groves over a picture of the ground from (`left`, `top`), `k` pixels
        to an art pixel, RGB from 0 to 1 multiplied by its alpha, worked out at that resolution so
        they keep up with the buildings drawn as finely; `lit` brightens or darkens each art pixel
        with the slope it lies on. They go only where the picture shows the map: where `shown`, or
        else where it isn't clear. Only the patches round groves are worked out, from `points` where
        they hold them at this resolution."""
        rows, a = canvas.shape[0] // k, APRON
        shape = (rows + 2 * a, CHUNK + 2 * a)
        origin = (left - a, top - a)
        jobs = [
            (plot, patch, grove)
            for kind, grove in GROVES.items()
            for plot, patch in self._patches(kind, origin, shape, k)
        ]
        if not jobs:
            return
        # Patches are slices of a picture of the ground with the apron round it; paint covers
        # just the box round all of them.
        down = min(patch[0].start for _, patch, _ in jobs)
        across = min(patch[1].start for _, patch, _ in jobs)
        bottom = max(patch[0].stop for _, patch, _ in jobs)
        right = max(patch[1].stop for _, patch, _ in jobs)
        paint = np.empty((bottom - down, right - across, 3), dtype=np.float32)
        painted = np.zeros(paint.shape[:2], dtype=np.float32)
        # Each patch works out the plane points and cells of its own pixels, unless patches
        # overlap so much that working them out once over the box round all of them is less.
        boxes = {(p[0].start, p[0].stop, p[1].start, p[1].stop) for _, p, _ in jobs}
        shared = None
        if sum((b[1] - b[0]) * (b[3] - b[2]) for b in boxes) > paint.shape[0] * paint.shape[1]:
            shared = self._patch_points((down, bottom, across, right), left - a, top - a, k, points)
        worked: dict[tuple[int, int, int, int], tuple] = {}
        # Where each patch's pixels lie off the minor rivers and their banks, which groves leave
        # showing.
        dry: dict[tuple[int, int, int, int], FloatArray | float] = {}
        for plot, patch, grove in jobs:
            box = (patch[0].start, patch[0].stop, patch[1].start, patch[1].stop)
            place = (slice(box[0] - down, box[1] - down), slice(box[2] - across, box[3] - across))
            if box not in worked:
                worked[box] = (
                    self._patch_points(box, left - a, top - a, k, points)
                    if shared is None
                    else tuple(values[place] for values in shared)
                )
            cover = self._plant(paint[place], *worked[box], plot, grove, k)
            if box not in dry:
                dry[box] = self._off_streams(*worked[box][:3])
            np.maximum(painted[place], cover * dry[box], out=painted[place])
        top_row, left_col = max(down, a * k), max(across, a * k)
        bottom_row, right_col = min(bottom, (a + rows) * k), min(right, (a + CHUNK) * k)
        if top_row >= bottom_row or left_col >= right_col:
            return
        inside = (
            slice(top_row - down, bottom_row - down),
            slice(left_col - across, right_col - across),
        )
        inner = paint[inside]
        region = (
            slice(top_row - a * k, bottom_row - a * k),
            slice(left_col - a * k, right_col - a * k),
        )
        under = canvas[region]
        cover = painted[inside]
        laid = (cover > 0) & (under[..., 3] > 0 if shown is None else shown[region])
        if not laid.any():
            return
        colour = inner[laid]
        cover = cover[laid][:, None]
        if lit is not None:
            art_rows, art_cols = np.nonzero(laid)
            art_rows, art_cols = (
                (art_rows + region[0].start) // k,
                (art_cols + region[1].start) // k,
            )
            colour = colour * lit[art_rows, art_cols][:, None]
        under[laid, :3] = under[laid, :3] * (1 - cover) + np.clip(colour, 0, 255) / 255 * cover
        under[laid, 3:] = under[laid, 3:] * (1 - cover) + cover

    def _off_streams(self, x: FloatArray, y: FloatArray, flat: IntArray) -> FloatArray | float:
        """1 where pixels at plane points `x`, `y` in flat cells `flat` lie off the minor rivers
        and their banks, 0 on them."""
        gap = self._stream_gap(x, y, flat)
        return 1.0 if gap is None else (gap >= BANK_WIDTH).astype(np.float32)

    def _stream_gap(self, x: FloatArray, y: FloatArray, flat: IntArray) -> FloatArray | None:
        """How far plane points `x`, `y` in flat cells `flat` lie from the minor river through
        their cell, in cells, or None where none runs through any."""
        grid = self.tile_map.grid
        if not isinstance(grid, HexGrid) or not (self._streams.ravel()[flat] > 0).any():
            return None
        r, c = np.divmod(flat, grid.cols)
        return stream_distance(self._streams, grid, x, y, r, c)

    def _patch_points(
        self,
        box: tuple[int, int, int, int],
        left: int,
        top: int,
        k: int,
        points: Lattice | None,
    ) -> tuple[FloatArray, FloatArray, IntArray, IntArray, IntArray]:
        """The plane points, cells (as flat indices), and pixel places of the pixels in rows and
        columns `box` of a picture from art pixel (`left`, `top`), `k` pixels to an art pixel."""
        grid = self.tile_map.grid
        first_row, last_row, first_col, last_col = box
        fy = np.arange(first_row, last_row)[:, None]
        fx = np.arange(first_col, last_col)[None, :]
        shape = (last_row - first_row, last_col - first_col)
        block = (left + first_col, top + first_row, shape[1], shape[0])
        if k == 1 and points is not None and points.k == 1 and points.holds(*block):
            x, y = points.plane(*block)
            r, c, _ = points.cells(*block)
        else:
            x, y = self.projection.to_plane(left + (fx + 0.5) / k, top + (fy + 0.5) / k)
            r, c = grid.cell_on_map(x, y)
        ix = np.broadcast_to(left * k + fx, shape)
        iy = np.broadcast_to(top * k + fy, shape)
        return x, y, r * grid.cols + c, ix, iy

    def yards(
        self, canvas: FloatArray, left: int, top: int, k: int, shown: BoolArray | None = None
    ) -> None:
        """Paints the ground round buildings over a picture of the ground from (`left`, `top`),
        `k` pixels to an art pixel, RGB from 0 to 1 multiplied by its alpha (YARD_REACH), where
        the picture shows the map, as `fields` says."""
        xs, ys, kinds, reaches = self.buildings
        rows, cols = canvas.shape[0] // k, canvas.shape[1] // k
        reach = float(reaches.max()) if reaches.size else 0.0
        near = (xs > left - reach) & (xs < left + cols + reach)
        near &= (ys > top - reach) & (ys < top + rows + reach)
        if not near.any():
            return
        shown = _on_map(canvas, shown)
        for x0, y0, kind, out in zip(
            xs[near].tolist(),
            ys[near].tolist(),
            kinds[near].tolist(),
            reaches[near].tolist(),
            strict=True,
        ):
            self._yard(canvas, shown, (x0 - left) * k, (y0 - top) * k, kind, out, k, (left, top))

    def fine_roads(
        self,
        canvas: FloatArray,
        left: int,
        top: int,
        k: int,
        shown: BoolArray | None = None,
        paved: bool = True,
    ) -> None:
        """Lays the `paved` roads of towns, of setts and asphalt, or the dirt tracks
        (railroads.ui.pixel.road_paint) over a picture from (`left`, `top`), `k` pixels to an art
        pixel, worked out at each of its pixels near them, on land, where the picture shows the
        map. Tracks ford the minor rivers and paved roads cross them on bridges."""
        rows, cols = canvas.shape[0] // k, canvas.shape[1] // k
        table = near_roads(self.road_table, self._road_boxes, (left, top), (cols, rows))
        if not ((table[:, KIND] != DIRT) == paved).any():
            return
        reach = WIDEST + FINE_MARGIN
        x, y, _, _, _ = self._patch_points((0, rows, 0, cols), left, top, 1, None)
        distance, _, _, which = nearest_roads(x, y, table, reach)
        kinds = table[which, KIND].astype(np.int64)
        outer = np.array([OUTER[kind] for kind in sorted(OUTER)])[kinds] + FINE_MARGIN
        art_rows, art_cols = np.nonzero(((kinds != DIRT) == paved) & (distance < outer))
        if not art_rows.size:
            return
        sub_rows, sub_cols = np.divmod(np.arange(k * k), k)
        fy = (art_rows[:, None] * k + sub_rows).ravel()
        fx = (art_cols[:, None] * k + sub_cols).ravel()
        x, y = self.projection.to_plane(left + (fx + 0.5) / k, top + (fy + 0.5) / k)
        distance, across, along, which = nearest_roads(x, y, table, reach)
        kinds = table[which, KIND]
        colour = np.zeros((len(fx), 3), dtype=np.float32)
        cover = np.zeros(len(fx), dtype=np.float32)
        to_plane = np.linalg.inv(self.projection.matrix)
        grid = self.tile_map.grid
        cell_rows, cell_cols = grid.cell_on_map(x, y)
        flat = cell_rows * grid.cols + cell_cols
        gap = self._stream_gap(x, y, flat)
        for kind in (SETTS, STREET, ASPHALT) if paved else (DIRT,):
            on = kinds == kind
            if not on.any():
                continue
            at = (x[on], y[on], distance[on], across[on])
            if kind == DIRT:
                colour[on], cover[on] = track(*at)
                if gap is not None:
                    cover[on] *= gap[on] >= BANK_WIDTH
                continue
            row = which[on]
            feet, way = feet_of(table, row, to_plane, k), way_of(table, row)
            if kind == ASPHALT:
                length = np.hypot(*(table[row, 2:4] - table[row, :2]).T)
                joins = table[row, JOIN_START] > 0, table[row, JOIN_END] > 0
                painted = dashes(along[on], length, *joins)
                colour[on], cover[on] = asphalt(*at, along[on], feet, painted)
            else:
                lay = setts if kind == SETTS else street
                colour[on], cover[on] = lay(*at, along[on], way, feet, k)
            if gap is not None:
                by = OUTER[kind], distance[on], across[on], along[on], gap[on], way, feet
                colour[on], cover[on] = bridged(colour[on], cover[on], *by)
        cover *= self._land.ravel()[flat]
        cover *= _on_map(canvas, shown)[fy, fx]
        laid = cover[:, None]
        canvas[fy, fx, :3] = canvas[fy, fx, :3] * (1 - laid) + colour / 255 * laid
        canvas[fy, fx, 3] = canvas[fy, fx, 3] * (1 - cover) + cover

    def _yard(
        self,
        canvas: FloatArray,
        shown: npt.NDArray[np.bool_],
        cx: float,
        cy: float,
        kind: str,
        reach: float,
        k: int,
        origin: tuple[int, int] = (0, 0),
    ) -> None:
        rx = reach * k
        ry = rx * CLEARING_DEPTH
        x0, x1 = max(int(cx - rx) - 1, 0), min(int(cx + rx) + 2, canvas.shape[1])
        y0, y1 = max(int(cy - ry) - 1, 0), min(int(cy + ry) + 2, canvas.shape[0])
        if x0 >= x1 or y0 >= y1:
            return
        fy, fx = np.mgrid[y0:y1, x0:x1]
        seed = int(cx * 7 + cy * 13) & 1023
        d = np.hypot((fx + 0.5 - cx) / rx, (fy + 0.5 - cy) / ry)
        fray = table_hash(fx // max(k, 1), fy // max(k, 1), seed) * 0.35
        cover = np.clip((1.0 - d - fray * 0.6) * 4, 0, 1)
        base = np.array(YARD_COLOURS[kind], dtype=np.float32)
        colour = base * (0.9 + 0.2 * table_hash(fx, fy, 36))[..., None]
        tuft = table_hash(fx, fy, 44)
        colour[tuft > 0.8] = FELLED_FLOCK[0]
        colour[tuft < 0.15] = FELLED_FLOCK[1]
        qx = (origin[0] + (fx + 0.5) / k).astype(np.float32)
        qy = (origin[1] + (fy + 0.5) / k).astype(np.float32)
        moss = np.clip((noise(qx, qy, FELLED_PATCH * 1.7, 42) - 0.5) * 3, 0, 0.8)
        litter = np.clip((noise(qx, qy, FELLED_PATCH, 41) - 0.6) * 3, 0, 0.75)
        earth = np.clip((noise(qx, qy, FELLED_PATCH * 1.3, 45) - 0.68) * 3, 0, 0.7)
        fronds = np.clip(noise(qx, qy, FELLED_PATCH * 0.8, 46) * 2.5 - 0.6, 0, 1)
        bracken = np.clip((d - FELLED_EDGE) * 4, 0, 1) * fronds
        colour += (FELLED_MOSS - colour) * moss[..., None]
        colour += (FELLED_LITTER - colour) * litter[..., None]
        colour += (FELLED_EARTH - colour) * earth[..., None]
        tufts = FELLED_BRACKEN * (0.75 + 0.5 * table_hash(fx, fy, 47))[..., None]
        colour += (tufts - colour) * bracken[..., None]
        cover *= shown[y0:y1, x0:x1]
        _over(canvas[y0:y1, x0:x1], colour / 255, cover)

    def woods_floor(
        self,
        canvas: FloatArray,
        left: int,
        top: int,
        k: int,
        shown: BoolArray | None = None,
        points: Lattice | None = None,
        slope: tuple[Floats, Floats] | None = None,
    ) -> None:
        """Paints the floor of the woods, which shows between the trees standing on it
        (railroads.ui.pixel.woods), over a picture of the ground from (`left`, `top`), `k` pixels
        to an art pixel, RGB from 0 to 1 multiplied by its alpha, where the picture shows the
        map, as `fields` says: dark under the trees, littered with leaves, needles in the taiga
        and wet in the jungle, and frayed into the ground at the woods' edge. On raised ground
        `slope` (floor_on) lights it and bares the slopes. `points` may hold the plane points and
        cells of the art pixels already."""
        rows, cols = canvas.shape[0] // k, canvas.shape[1] // k
        block = (left - 2, top - 2, cols + 4, rows + 4)
        points = _lattice(points, self.projection, self.tile_map.grid, block)
        r, c, _ = points.cells(*block)
        if not (self._woods[r.min() : r.max() + 2, c.min() : c.max() + 2] > 0).any():
            return
        py, px = np.mgrid[block[1] : block[1] + block[3], block[0] : block[0] + block[2]]
        woods = self._wooded(px, py, *points.plane(*block), r, c)
        if not woods.any():
            return
        down, across = np.nonzero((_round_share(woods, k) > 0) & _on_map(canvas, shown))
        if not len(down):
            return
        share = _round_share(woods, k)[down, across]
        x, y = self.projection.to_plane(left + (across + 0.5) / k, top + (down + 0.5) / k)
        fx, fy = x.astype(np.float32), y.astype(np.float32)
        fray = (noise(fx, fy, FLOOR_FRAY_SIZE, 74) - 0.5) * FLOOR_FRAY
        cover = np.clip((share - FLOOR_FROM + fray) * FLOOR_GAIN, 0, 1) * FLOOR_COVER
        biomes = self._biomes[r[2 + down // k, 2 + across // k], c[2 + down // k, 2 + across // k]]
        floor = np.where(
            (biomes == Biome.TAIGA)[:, None],
            TAIGA_FLOOR,
            np.where((biomes == Biome.JUNGLE)[:, None], JUNGLE_FLOOR, WOODS_FLOOR),
        )
        litter = noise(fx, fy, LITTER_SIZE, 73) * 0.6 + noise(fx, fy, LITTER_SIZE / 3, 75) * 0.4
        floor = floor * (1 + LITTER * (litter - 0.5))[:, None]
        if slope is not None:
            lit, lies = (values[down // k, across // k] for values in slope)
            floor, cover = floor * lit[:, None], cover * lies
        under = canvas[down, across]
        under[:, :3] = under[:, :3] * (1 - cover)[:, None] + floor / 255 * cover[:, None]
        under[:, 3] = under[:, 3] * (1 - cover) + cover
        canvas[down, across] = under

    def woods_at(self, px: IntArray, py: IntArray) -> BoolArray:
        """Whether woods cover each of these art pixels, on the map."""
        x, y = self.projection.to_plane(px + 0.5, py + 0.5)
        grid = self.tile_map.grid
        r, c = grid.cell_at(x, y)
        inside = grid.contains(r, c)
        r, c = np.clip(r, 0, grid.rows - 1), np.clip(c, 0, grid.cols - 1)
        if not inside.any():
            return inside
        return inside & self._wooded(px, py, x, y, r, c)

    def trees_at(self, px: IntArray, py: IntArray) -> tuple[Floats, Floats, IntArray, Floats]:
        """For trees of the woods on these art pixels: their plane points, the biome whose woods
        they are of and how far up the mountains they stand (_up_slope)."""
        x, y = self.projection.to_plane(px + 0.5, py + 0.5)
        r, c = self.tile_map.grid.cell_on_map(x, y)
        if len(px) and self.elevation.most(*_box_of(px, py))[0] > 0:
            up = self._up_slope(x, y)
        else:
            up = np.zeros(len(px), dtype=np.float32)
        return x.astype(np.float32), y.astype(np.float32), self._woods_of[r, c], up

    def off_roads(self, px: IntArray, py: IntArray, room: float) -> BoolArray:
        """Which of these art pixels lie `room` cells clear of every town road."""
        clear = np.ones(len(px), dtype=bool)
        if not len(px):
            return clear
        left, top, width, rows = _box_of(px, py)
        roads = near_roads(self.road_table, self._road_boxes, (left, top), (width, rows))
        if not len(roads):
            return clear
        x, y = self.projection.to_plane(px + 0.5, py + 0.5)
        return nearest_roads(x, y, roads, WIDEST + room)[0] > WIDEST + room

    def open_at(self, px: FloatArray, py: FloatArray, room: float, banks: float) -> BoolArray:
        """Which of these art pixels lie on open land of the map, where nothing is built, no
        further than `room` cells from the middle of their cell and `banks` cells clear of minor
        rivers."""
        x, y = self.projection.to_plane(px + 0.5, py + 0.5)
        grid = self.tile_map.grid
        r, c = grid.cell_at(x, y)
        inside = grid.contains(r, c)
        r, c = np.clip(r, 0, grid.rows - 1), np.clip(c, 0, grid.cols - 1)
        cx, cy = grid.center(r, c)
        clear = inside & self._land[r, c] & (self._woods[r, c] > CLEARING)
        clear &= np.hypot(x - cx, y - cy) <= room
        return clear & self.off_streams(x, y, r, c, banks)

    def wet_at(self, x: FloatArray, y: FloatArray) -> FloatArray:
        """How much water lies round these plane points, from 0 to 1 (WET_REACH)."""
        steps = RELIEF_STEPS_PER_CELL
        return sample(self._wet, x * steps, y * steps)

    def plane_at(
        self, px: IntArray, py: IntArray
    ) -> tuple[Floats, Floats, npt.NDArray[np.integer]]:
        """The plane point of each of these art pixels on the map, and the biome of its cell."""
        x, y = self.projection.to_plane(px + 0.5, py + 0.5)
        r, c = self.tile_map.grid.cell_on_map(x, y)
        return x.astype(np.float32), y.astype(np.float32), self._biomes[r, c]

    def _wooded(
        self,
        px: IntArray,
        py: IntArray,
        x: FloatArray,
        y: FloatArray,
        r: IntArray,
        c: IntArray,
    ) -> BoolArray:
        """Which of the art pixels (`px`, `py`) woods cover, their plane points being (`x`, `y`)
        in cells (`r`, `c`): where the forest covers them, but for the clearings round logging
        camps and bare mountainsides."""
        woods = self._forested(x, y, r, c)
        if woods.any():
            woods &= ~self._felled(px, py)
        if woods.any() and self.elevation.most(*_box_of(px, py))[0] > 0:
            woods[woods] = self._up_slope(x[woods], y[woods]) < 1
        return woods

    def _up_slope(self, x: FloatArray, y: FloatArray) -> Floats:
        """How far up the mountains plane points lie: 0 off them, rising to 1 at the treeline."""
        m, _ = self.elevation.shares(x, y)
        up = np.zeros(np.shape(x), dtype=np.float32)
        on = m > 0
        if on.any():
            x, y = np.asarray(x)[on], np.asarray(y)[on]
            fx, fy = x.astype(np.float32), y.astype(np.float32)
            line = TREELINE_AT + sum(
                far * (noise(fx, fy, size, seed) - 0.5) for size, far, seed in TREELINE_WANDERS
            )
            # Hills at a mountain's foot rise too, but keep their trees.
            rise = self.elevation.rise(x, y)[0]
            up[on] = rise * np.clip(m[on] * 3, 0, 1) / np.maximum(line, 1)
        return up

    def _felled(self, px: IntArray, py: IntArray) -> BoolArray:
        """Which of these art pixels lie in the clearing round a logging camp, an oval winding in
        and out and frayed at its edge."""
        felled = np.zeros(px.shape, dtype=bool)
        xs, ys, reaches = self.clearings
        if not reaches.size or not px.size:
            return felled
        grow = 1 + CLEARING_WOBBLE / 2
        reach = float(reaches.max()) * grow + abs(CLEARING_DROP)
        near = (xs > px.min() - reach) & (xs < px.max() + reach)
        near &= (ys > py.min() - reach) & (ys < py.max() + reach)
        for cx, foot, rx in zip(
            xs[near].tolist(), ys[near].tolist(), reaches[near].tolist(), strict=True
        ):
            cy, ry = foot + CLEARING_DROP, rx * CLEARING_DEPTH
            by_it = (np.abs(px - cx) <= rx * grow + 1) & (np.abs(py - cy) <= ry * grow + 1)
            fx, fy = px[by_it], py[by_it]
            if not fx.size:
                continue
            seed = int(cx * 7 + cy * 13) & 1023
            d = np.hypot((fx + 0.5 - cx) / rx, (fy + 0.5 - cy) / ry)
            d += (noise(fx + 0.5, fy + 0.5, CLEARING_BAYS, 44) - 0.5) * CLEARING_WOBBLE
            felled[by_it] |= d + table_hash(fx, fy, seed) * CLEARING_FRAY < 1.0
        return felled

    def _forested(self, x: FloatArray, y: FloatArray, r: IntArray, c: IntArray) -> BoolArray:
        """Which of the plane points (`x`, `y`) in cells (`r`, `c`) forest covers: land where the
        woods' share of the ground round it, frayed by noise, is over half.

        A point takes the share of the cells AROUND it, which all lie in its own cell or the
        cells round it, so where those cells all have the same say as its own, the share is its
        own cell's say, and where none has woods there are no woods, without looking. Woods
        cover all of a share of 1 whatever the noise, and none of a share of 0 or less, so only
        shares between need the noise."""
        grid = self.tile_map.grid
        share = self._woods[r, c]
        unsure = self._unsure_woods(r, c)
        if unsure.any():
            at_x, at_y = x[unsure], y[unsure]
            around = np.zeros(at_x.shape, dtype=np.float32)
            for dx, dy in AROUND:
                sr, sc = grid.cell_on_map(at_x + dx, at_y + dy)
                around += self._woods[sr, sc]
            around /= len(AROUND)
            share[unsure] = around
        land = self._land[r, c]
        woods = land & (share >= 1)
        frayed = land & (share > 0) & (share < 1)
        if frayed.any():
            fx, fy = x[frayed].astype(np.float32), y[frayed].astype(np.float32)
            edge = sum(
                deep * (noise(fx, fy, size, seed) - 0.5) for size, deep, seed in EDGE_WANDERS
            )
            woods[frayed] = share[frayed] + edge > 0.5
        return woods

    def _unsure_woods(self, r: IntArray, c: IntArray) -> BoolArray:
        """Which of these cells have woods among the cells round them and another say than
        their own, or lie where cells round them are off the map: where the woods' share of the
        ground at a point can't be told from its own cell alone. Worked out for just the cells
        between the first and last row and column asked about."""
        top, left = int(r.min()), int(c.min())
        block = (slice(top, int(r.max()) + 1), slice(left, int(c.max()) + 1))
        here = self._woods[block]
        there = self._woods.ravel()[self._round[(slice(None), *block)]]
        unlike = self._off_round[block] | (there != here).any(axis=0)
        wooded = (here > 0) | (there > 0).any(axis=0)
        return (unlike & wooded)[r - top, c - left]

    def _patches(
        self, kind: BuildingKind, origin: tuple[int, int], shape: tuple[int, ...], k: int = 1
    ) -> list[tuple[Plot, tuple[slice, slice]]]:
        """The fields of a kind near a block of art pixels starting at `origin`, each with the
        slice of the block, drawn `k` pixels to an art pixel, its cell can cover."""
        px, py = self._plot_pixels[kind]
        left, top = origin
        rows, cols = shape[0] * k, shape[1] * k
        near = np.flatnonzero((px > left - 24) & (px < left + shape[1] + 24))
        near = near[(py[near] > top - 16) & (py[near] < top + shape[0] + 16)]
        patches = []
        for i in near.tolist():
            x0, y0 = int(px[i] - left - 20) * k, int(py[i] - top - 12) * k
            box = (
                slice(max(y0, 0), min(y0 + 24 * k, rows)),
                slice(max(x0, 0), min(x0 + 40 * k, cols)),
            )
            if box[0].start < box[0].stop and box[1].start < box[1].stop:
                patches.append((self._plots[kind][i], box))
        return patches

    def _light_slopes(self, angle_deg: float) -> FloatArray:
        """How many shades lighter (or darker, below 0) the ground is where it faces towards (or
        away from) the light, on a raster RELIEF_STEPS_PER_CELL steps per cell. Water is level."""
        grid = self.tile_map.grid
        steps = RELIEF_STEPS_PER_CELL
        rows, cols = grid.raster_cells(steps)
        heights = self.tile_map.height_m[rows, cols].astype(np.float64)
        water = self.tile_map.terrain[rows, cols] != Terrain.LAND
        heights = smooth(heights, round(RELIEF_SMOOTHING_CELLS * steps))
        km_per_step = grid.km_per_cell / steps
        rise_y, rise_x = np.gradient(heights, km_per_step * 1000)
        light_x, light_y = self._towards_light(angle_deg)
        facing = -(rise_x * light_x + rise_y * light_y)
        light = np.clip(SLOPE_LIGHT * facing, -MAX_SLOPE_SHADES, MAX_SLOPE_SHADES)
        return np.where(water, 0.0, light)

    def _towards_light(self, angle_deg: float) -> tuple[float, float]:
        """The direction on the map, as a unit vector, towards the top left of the screen."""
        x, y = np.linalg.inv(self.projection.matrix) @ np.array([-1.0, -1.0])
        length = math.hypot(x, y)
        return x / length, y / length

    def _feathered(self, field: BoolArray, x: Floats, y: Floats, k: int) -> FloatArray:
        """How fully each pixel of a field covers the ground, from 0 at its frayed edge up to
        1 PLOT_FEATHER art pixels in, in the order of the field's pixels."""
        depth = _depths(field, PLOT_FEATHER * k).astype(np.float32)
        fray = (noise(x, y, PLOT_FRAY_SIZE, 74) - 0.5) * PLOT_FRAY * k
        return np.clip((depth + 0.5 + fray) / (PLOT_FEATHER * k), 0, 1)

    def _plant(
        self,
        rgb: FloatArray,
        x: FloatArray,
        y: FloatArray,
        cells: IntArray,
        ix: IntArray,
        iy: IntArray,
        plot: Plot,
        grove: Grove,
        k: int = 1,
    ) -> FloatArray:
        """Lays the ground of an orchard or plantation, whose plants stand on it in rows
        (railroads.ui.pixel.groves): its own colour laid thinly over the grass inside its rows,
        up to the headland in front of its farmstead (FARMSTEAD_HEADLAND), and the strips of soil
        its rows stand on where they are joined into one, the whole lit and tinted like the plains
        round it. Returns how fully each pixel of the block it covers."""
        grid = self.tile_map.grid
        row, col = plot.cell
        fx, fy = grid.center(row, col)
        ground = (cells == row * grid.cols + col) & plot.covers(x - fx, y - fy)
        cover = np.zeros(ground.shape, dtype=np.float32)
        if not ground.any():
            return cover
        grain = 1 + 0.12 * (table_hash(ix[ground], iy[ground], 23) - 0.5)
        gx, gy = x[ground].astype(np.float32), y[ground].astype(np.float32)
        ox, oy = gx - np.float32(fx), gy - np.float32(fy)
        fray = (noise(gx, gy, PLOT_FRAY_SIZE, 74) - 0.5) * np.float32(GROVE_FRAY)
        inside = grove_ground(grove, ox, oy, first_edge(row, col), fray)
        colours = np.broadcast_to(np.float32(grove.ground), (*gx.shape, 3)).copy()
        laid = inside * np.float32(GROVE_FLOOR)
        if grove.soil is not None:
            strip = grove_strips(grove, ox, oy, fray)
            colours += (np.float32(grove.soil) - colours) * strip[:, None]
            laid += (inside * np.float32(GROVE_SOIL) - laid) * strip
        rgb[ground] = colours * grain[:, None] * self._natural(x[ground], y[ground])
        cover[ground] = laid * self._feathered(ground, gx, gy, k)
        return cover


def _out_of_middle(ox: Floats, oy: Floats) -> Floats:
    """How far out of the middle of their cell points (`ox`, `oy`) cells from it lie, towards the
    edge of the hexagon nearest them."""
    half, high = np.float32(0.5), np.float32(math.sqrt(3) / 2)
    out = np.maximum(np.abs(ox), np.abs(ox * half + oy * high))
    return np.maximum(out, np.abs(oy * high - ox * half))


def grove_ground(grove: Grove, ox: Floats, oy: Floats, edge: int, fray: Floats) -> Floats:
    """How fully points (`ox`, `oy`) cells from the middle of a grove's cell, whose first slot
    faces `edge` (first_edge), lie on its ground, inside the hexagon its rows fill and before its
    headland, `fray` cells further in or out."""
    out = _out_of_middle(ox, oy)
    turn = farmstead_turn(edge)
    toward = ox * np.float32(math.cos(turn)) + oy * np.float32(math.sin(turn))
    short = np.minimum(
        np.float32(grove.reach / PIXEL_CELL_WIDTH + GROVE_MARGIN) - out,
        np.float32(FARMSTEAD_OUT - FARMSTEAD_HEADLAND) - toward,
    )
    return np.clip((short + fray) / np.float32(GROVE_SOFT), 0, 1)


def grove_strips(grove: Grove, ox: Floats, oy: Floats, fray: Floats) -> Floats:
    """How fully points (`ox`, `oy`) cells from the middle of a grove's cell lie on the strip of
    soil one of its rows stands on, `fray` cells further in or out."""
    across = oy * np.float32(math.cos(grove.turn)) - ox * np.float32(math.sin(grove.turn))
    at = across / np.float32(grove.pitch)
    off = np.abs(at - np.round(at)) + fray / np.float32(GROVE_FRAY) * np.float32(0.3)
    return 1 - _smooth(STRIP / 2 - 0.12, STRIP / 2 + 0.12, off)


def _smooth(edge0: float, edge1: float, x: Floats) -> Floats:
    """GLSL's smoothstep: 0 up to `edge0`, 1 from `edge1`, eased between."""
    s = np.clip((x - np.float32(edge0)) / np.float32(edge1 - edge0), 0, 1)
    return s * s * (3 - 2 * s)


def _depths(field: BoolArray, most: int) -> npt.NDArray[np.int16]:
    """How many steps in from its edge each pixel of a field lies, up to `most`, in the order
    of the field's pixels; the edges of the block wrap round to its other side, as np.roll's do.
    The field shrinks with every step, so a pixel's depth is how many steps it stays in. A field
    clear of the block's edges is shrunk in just the box round it and a pixel more, where the
    wrapping brings in nothing but clear pixels."""
    rows, cols = np.flatnonzero(field.any(axis=1)), np.flatnonzero(field.any(axis=0))
    top, bottom, left, right = rows[0], rows[-1], cols[0], cols[-1]
    if top > 0 and left > 0 and bottom < field.shape[0] - 1 and right < field.shape[1] - 1:
        field = field[top - 1 : bottom + 2, left - 1 : right + 2]
    depth = np.zeros(field.shape, dtype=np.int16)
    inside = field
    for _ in range(most):
        inside = _shrunk(inside)
        depth += inside
    return depth[field]


def _shrunk(inside: BoolArray) -> BoolArray:
    """`inside` less every pixel with one beside it, above, below, left or right, that is not:
    first up and down, then across, the block's edges wrapping round as np.roll's do."""
    rows = inside.copy()
    rows[1:] &= inside[:-1]
    rows[:1] &= inside[-1:]
    rows[:-1] &= inside[1:]
    rows[-1:] &= inside[:1]
    both = rows.copy()
    both[:, 1:] &= rows[:, :-1]
    both[:, :1] &= rows[:, -1:]
    both[:, :-1] &= rows[:, 1:]
    both[:, -1:] &= rows[:, :1]
    return both


def _road_table(roads: Roads, surfaces: RoadSurfaces) -> FloatArray:
    """Each town road as a row of where it starts and ends on the plane, what it is surfaced
    with and whether other roads meet it at its start and at its end
    (railroads.ui.pixel.road_paint.KIND, JOIN_START, JOIN_END), and a spare place."""
    table = np.zeros((len(roads.segments), 8))
    table[:, :4] = roads.segments
    table[:, KIND] = surfaces.kinds
    table[:, JOIN_START : JOIN_END + 1] = surfaces.joins
    return table


def _road_boxes(roads: Roads, projection: PixelProjection) -> FloatArray:
    """The box each road covers in the picture (Ground.road_boxes)."""
    ax, ay = projection.to_pixels(roads.segments[:, 0], roads.segments[:, 1])
    bx, by = projection.to_pixels(roads.segments[:, 2], roads.segments[:, 3])
    reach = ROAD_REACH
    return np.stack(
        [
            np.minimum(ax, bx) - reach,
            np.minimum(ay, by) - reach,
            np.maximum(ax, bx) + reach,
            np.maximum(ay, by) + reach,
        ],
        axis=-1,
    ).reshape(-1, 4)


def near_roads(
    table: FloatArray,
    boxes: FloatArray,
    origin: tuple[int, int],
    size: tuple[int, int],
) -> FloatArray:
    """The rows of the road table (Ground.road_table) whose boxes (Ground.road_boxes) reach the
    art pixels `size` across and down from `origin`."""
    left, top = origin
    right, bottom = left + size[0], top + size[1]

    near = (boxes[:, 0] < right) & (boxes[:, 2] > left)
    near &= (boxes[:, 1] < bottom) & (boxes[:, 3] > top)
    return table[near]


def _on_map(canvas: FloatArray, shown: BoolArray | None) -> BoolArray:
    """Where a picture shows the map: `shown` if given, else wherever it isn't clear."""
    return canvas[..., 3] > 0 if shown is None else shown


def _over(under: FloatArray, colour: FloatArray, cover: FloatArray) -> None:
    """Lays `colour` (RGB from 0 to 1) over a block of a premultiplied RGBA picture, covering
    each pixel by `cover`: on opaque ground it blends the colours, on a clear picture it leaves
    what to lay over the ground later."""
    cover = cover[..., None]
    under[..., :3] = under[..., :3] * (1 - cover) + colour * cover
    under[..., 3:] = under[..., 3:] * (1 - cover) + cover


def _sign_deposits(
    rgb: FloatArray,
    deposit: npt.NDArray[np.uint8],
    left: int,
    top: int,
    water: npt.NDArray[np.bool_],
) -> None:
    """Marks deposits with a few small signs: sheep grazing wool land, rocks with a vein of their
    ore elsewhere; `rgb` is the ground from art pixel (`left`, `top`)."""
    down, across = np.nonzero((deposit > 0) & (deposit != Deposit.GARRISON) & ~water)
    if not len(down):
        return
    ix, iy = left + across, top + down
    deposit = deposit[down, across]
    colour = rgb[down, across]
    lx, ly = ix % 12, iy % 12
    here = table_hash(ix // 12, iy // 12, 71) > 1 - DEPOSIT_SIGNS
    sheep = here & (deposit == Deposit.WOOL)
    colour[sheep & (lx >= 4) & (lx <= 7) & (ly >= 5) & (ly <= 7)] = SHEEP
    colour[sheep & (lx == 3) & (ly == 5)] = SHEEP_DARK
    colour[sheep & ((lx == 4) | (lx == 7)) & (ly == 8)] = SHEEP_DARK
    colour[sheep & (lx >= 4) & (lx <= 7) & (ly == 9)] *= 0.7
    rock = here & (deposit != Deposit.WOOL)
    stone = rock & (lx >= 4) & (lx <= 7) & (ly >= 6) & (ly <= 8) & ~((lx == 7) & (ly == 6))
    colour[stone] = ORE_ROCK
    vein = rock & (lx == 5) & (ly == 7)
    colour[vein] = DEPOSIT_SPECKS[deposit[vein]]
    colour[rock & (lx >= 4) & (lx <= 8) & (ly == 9)] *= 0.72
    rgb[down, across] = colour


def _round_share(woods: BoolArray, k: int) -> FloatArray:
    """How much of the three by three art pixels round each pixel, `k` to an art pixel, the woods
    of these art pixels cover, blended between them so the woods' edge is rounded instead of the
    art pixels' steps; the art pixels hold two more each way."""
    rows, cols = woods.shape
    filled = np.pad(woods.astype(np.float32), 1, mode="edge")
    blurred = sum(
        filled[1 + dy : 1 + dy + rows, 1 + dx : 1 + dx + cols]
        for dy in (-1, 0, 1)
        for dx in (-1, 0, 1)
    ) / np.float32(9)

    def between(count: int) -> tuple[IntArray, IntArray, FloatArray]:
        at = (np.arange(2 * k, (count - 2) * k) + 0.5) / k - 0.5
        first = np.clip(np.floor(at).astype(np.int64), 0, count - 2)
        return first, first + 1, (at - first).astype(np.float32)

    r0, r1, tr = between(rows)
    c0, c1, tc = between(cols)
    upper = blurred[r0][:, c0] * (1 - tc) + blurred[r0][:, c1] * tc
    lower = blurred[r1][:, c0] * (1 - tc) + blurred[r1][:, c1] * tc
    return upper * (1 - tr[:, None]) + lower * tr[:, None]


def _box_of(px: IntArray, py: IntArray) -> tuple[int, int, int, int]:
    """The smallest block of art pixels holding all of these: left, top, width and rows."""
    left, top = int(px.min()), int(py.min())
    return left, top, int(px.max()) - left + 1, int(py.max()) - top + 1


def _waves(x: Floats, y: Floats) -> Floats:
    """How high the low waves on water rise at these points."""
    return noise(x, y, 0.1, 401) + np.float32(0.5) * noise(x, y, 0.045, 402)


def _rolling(x: Floats, y: Floats) -> Floats:
    """How high the low swells of the plains rise at these points."""
    return noise(x, y, 1.6, 301) + 0.45 * noise(x, y, 0.55, 302) + 0.12 * noise(x, y, 0.18, 303)


def _wound(x: Floats, y: Floats) -> tuple[Floats, Floats]:
    """Points pushed by noise up to WARP, WARP_FINE and WARP_BROAD cells, for biomes' winding
    borders."""
    wx = x + WARP * 2 * (noise(x, y, 0.7, 211) - 0.5)
    wx += WARP_FINE * 2 * (noise(x, y, 0.2, 213) - 0.5)
    wx += WARP_BROAD * 2 * (noise(x, y, 1.8, 215) - 0.5)
    wy = y + WARP * 2 * (noise(x, y, 0.7, 212) - 0.5)
    wy += WARP_FINE * 2 * (noise(x, y, 0.2, 214) - 0.5)
    wy += WARP_BROAD * 2 * (noise(x, y, 1.8, 216) - 0.5)
    return wx, wy


def _smoothstep(edge0: float, edge1: float, x: FloatArray) -> FloatArray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0, 1)
    return t * t * (3 - 2 * t)


def _fbm(x: FloatArray, y: FloatArray, size: float, seed: int) -> FloatArray:
    """Noise of three octaves over about `size` cells (MEADOW's fbm)."""
    return (
        0.55 * noise(x, y, size, seed)
        + 0.28 * noise(x, y, size * 0.47, seed + 1)
        + 0.17 * noise(x, y, size * 0.21, seed + 2)
    )


def _tone(rgb: FloatArray, k: FloatArray) -> FloatArray:
    """Colours from 0 to 1 warmer where lit and cooler in the shade (MEADOW's tone): `k` from -1
    in deep shade over 0 as they are to 1 in full light."""
    k = np.asarray(k, dtype=np.float32)[:, None]
    shaded = rgb + (rgb * MEADOW_SHADE - rgb) * np.minimum(-k, 1)
    lit = rgb + (np.minimum(rgb * MEADOW_LIGHT + 0.015, 1) - rgb) * np.minimum(k, 1)
    return np.where(k < 0, shaded, lit)


def _rolls(x: FloatArray, y: FloatArray) -> FloatArray:
    """The height of the low rolling ground of the meadows, in no unit (MEADOW's rolls)."""
    wx = x + 0.35 * (noise(x, y, 1.3, 701) - 0.5)
    wy = y + 0.35 * (noise(x, y, 1.3, 702) - 0.5)
    fold = 1 - np.abs(2 * noise(wx, wy, 0.95, 704) - 1)
    folded = _smoothstep(0.34, 0.66, noise(wx, wy, 1.7, 707))
    return (
        0.9 * noise(wx, wy, 2.1, 703)
        + 0.34 * folded * fold * fold
        + 0.17 * noise(wx, wy, 0.42, 705)
        + 0.06 * noise(wx, wy, 0.17, 706)
    )


def _meadow_colour(x: FloatArray, y: FloatArray) -> FloatArray:
    """The grass of the meadows at these plane points, from 0 to 1, as MEADOW colours an art
    pixel: lusher and drier in soft patches and lit by the low rolling ground."""
    fx, fy = np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.float32)
    lush = _smoothstep(0.42, 0.62, _fbm(fx, fy, 0.55, 611))[:, None]
    dry = _smoothstep(0.52, 0.72, _fbm(fx, fy, 0.45, 621))[:, None]
    grass, lusher, drier = (
        np.asarray(rgb, np.float32) / 255 for rgb in (MEADOW_GRASS, MEADOW_LUSH, MEADOW_DRY)
    )
    rgb = grass + (lusher - grass) * lush
    rgb += (drier - rgb) * (0.8 * dry)
    return _tone(rgb, np.clip(0.28 * _rolls_light(fx, fy), -0.4, 0.4)).astype(np.float32)


def _rolls_light(fx: FloatArray, fy: FloatArray) -> FloatArray:
    """How much the low rolling ground at these plane points faces the light (MEADOW's
    rolls_light)."""
    e = np.float32(0.02)
    here = _rolls(fx, fy)
    gx, gy = (_rolls(fx + e, fy) - here) / e, (_rolls(fx, fy + e) - here) / e
    return -(gx * np.float32(LIGHT[0]) + gy * np.float32(LIGHT[1]))


def _mixed(rgb: FloatArray, colour: RGB, share: FloatArray) -> FloatArray:
    """`rgb` mixed this share of the way to `colour`, from 0 to 255, as GLSL's mix."""
    return rgb + (np.asarray(colour, np.float32) / 255 - rgb) * share[:, None]


def _savanna_colour(x: FloatArray, y: FloatArray) -> FloatArray:
    """The savanna's grass at these plane points, from 0 to 1, as MEADOW's savanna_colour: golden,
    greener where it is damper, paler where it is driest, with patches of red earth, lit by the
    low rolling ground."""
    fx, fy = np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.float32)
    rgb = np.broadcast_to(np.asarray(SAVANNA_GRASS, np.float32) / 255, (len(fx), 3))
    rgb = _mixed(rgb, SAVANNA_DAMP, _smoothstep(0.45, 0.65, _fbm(fx, fy, 0.6, 1001)))
    rgb = _mixed(rgb, SAVANNA_DRY, 0.8 * _smoothstep(0.55, 0.72, _fbm(fx, fy, 0.45, 1005)))
    rgb = _mixed(rgb, SAVANNA_EARTH, 0.85 * _smoothstep(0.68, 0.76, _fbm(fx, fy, 0.4, 1011)))
    return _tone(rgb, np.clip(0.24 * _rolls_light(fx, fy), -0.35, 0.35)).astype(np.float32)


def _tundra_colour(x: FloatArray, y: FloatArray) -> FloatArray:
    """The tundra at these plane points, from 0 to 1, as MEADOW's tundra_colour: moss, reddish
    heath and pale lichen in patches over hummocky ground."""
    fx, fy = np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.float32)
    rgb = np.broadcast_to(np.asarray(TUNDRA_MOSS, np.float32) / 255, (len(fx), 3))
    rgb = _mixed(rgb, TUNDRA_HEATH, 0.45 * _smoothstep(0.4, 0.7, _fbm(fx, fy, 0.3, 1031)))
    rgb = _mixed(rgb, TUNDRA_LICHEN, 0.5 * _smoothstep(0.58, 0.75, _fbm(fx, fy, 0.25, 1037)))
    return _tone(rgb, np.clip(0.24 * _rolls_light(fx, fy), -0.35, 0.35)).astype(np.float32)


def _taiga_colour(x: FloatArray, y: FloatArray) -> FloatArray:
    """The taiga's floor at these plane points, from 0 to 1, as MEADOW's taiga_colour: moss, brown
    needles where the litter lies thick, dark bilberry and pale reindeer lichen."""
    fx, fy = np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.float32)
    rgb = np.broadcast_to(np.asarray(TAIGA_MOSS, np.float32) / 255, (len(fx), 3))
    rgb = _mixed(rgb, TAIGA_NEEDLES, 0.8 * _smoothstep(0.5, 0.66, _fbm(fx, fy, 0.45, 1061)))
    rgb = _mixed(rgb, TAIGA_BERRY, 0.7 * _smoothstep(0.5, 0.64, _fbm(fx, fy, 0.35, 1067)))
    rgb = _mixed(rgb, TAIGA_LICHEN, 0.6 * _smoothstep(0.6, 0.72, _fbm(fx, fy, 0.35, 1071)))
    return _tone(rgb, np.clip(0.2 * _rolls_light(fx, fy), -0.3, 0.3)).astype(np.float32)


def _sand_colour(x: FloatArray, y: FloatArray) -> FloatArray:
    """The sand of the desert at these plane points, from 0 to 1, as MEADOW's sand_colour: paler in
    broad patches, with gravel where the dunes lie low."""
    fx, fy = np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.float32)
    sand, paler = (np.asarray(rgb, np.float32) / 255 for rgb in DESERT_SAND)
    rgb = sand + (paler - sand) * _smoothstep(0.35, 0.65, _fbm(fx, fy, 1.1, 911))[:, None]
    open_ = _smoothstep(0.42, 0.6, noise(fx, fy, 2.6, 912) + 0.25 * (noise(fx, fy, 0.9, 913) - 0.5))
    gravel = _smoothstep(0.56, 0.64, _fbm(fx, fy, 0.7, 941)) * (1 - _smoothstep(0.05, 0.3, open_))
    stones = np.asarray(DESERT_GRAVEL, np.float32) / 255
    return (rgb + (stones - rgb) * (0.75 * gravel)[:, None]).astype(np.float32)


def _jungle_colour(x: FloatArray, y: FloatArray) -> FloatArray:
    """The floor of the jungle at these plane points, from 0 to 1, as MEADOW's jungle_colour: grass,
    darker where it is lusher, and red earth."""
    fx, fy = np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.float32)
    grass, deep = (np.asarray(rgb, np.float32) / 255 for rgb in JUNGLE_GRASS)
    rgb = grass + (deep - grass) * _smoothstep(0.4, 0.6, _fbm(fx, fy, 0.55, 971))[:, None]
    earth = np.asarray(JUNGLE_EARTH, np.float32) / 255
    bare = 0.85 * _smoothstep(0.66, 0.74, _fbm(fx, fy, 0.42, 981))
    return (rgb + (earth - rgb) * bare[:, None]).astype(np.float32)


def _badlands_colour(x: FloatArray, y: FloatArray) -> FloatArray:
    """The badlands at these plane points, from 0 to 1, as MEADOW's badlands_colour: gravelly earth,
    paler in patches, under dry grass, with grey sage and small pans of clay, lit by the low
    rolling ground."""
    fx, fy = np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.float32)
    earth, paler = BADLANDS_EARTH
    rgb = np.broadcast_to(np.asarray(earth, np.float32) / 255, (len(fx), 3))
    rgb = _mixed(rgb, paler, _smoothstep(0.4, 0.65, _fbm(fx, fy, 0.9, 1101)))
    rgb = _mixed(rgb, BADLANDS_GRASS, 0.8 * _smoothstep(0.36, 0.6, _fbm(fx, fy, 0.5, 1105)))
    rgb = _mixed(rgb, BADLANDS_SAGE, 0.45 * _smoothstep(0.54, 0.72, _fbm(fx, fy, 0.32, 1107)))
    rgb = _mixed(rgb, BADLANDS_CLAY, 0.8 * _smoothstep(0.73, 0.8, _fbm(fx, fy, 0.42, 1109)))
    return _tone(rgb, np.clip(0.11 * _rolls_light(fx, fy), -0.2, 0.2)).astype(np.float32)


def _near(
    mask: npt.NDArray[np.bool_], apron: int, rows: int, shifts: list[tuple[int, int]]
) -> npt.NDArray[np.bool_]:
    """Where `mask` holds at any of these shifts of each pixel inside the apron round a block
    of `rows` by CHUNK pixels."""
    near = np.zeros((rows, CHUNK), dtype=bool)
    for down, across in shifts:
        near |= mask[apron - down : apron - down + rows, apron - across : apron - across + CHUNK]
    return near


def floor_on(raised: Raised) -> tuple[Floats, Floats]:
    """How the slope of each pixel of raised ground lights the woods' floor lying on it, and how
    much of the floor lies there: none up where the mountains are bare (FLOOR_CLIMBS)."""
    low, high = FLOOR_CLIMBS
    climbed = raised.rise * np.clip(raised.mountains * 3, 0, 1)
    up = np.clip((climbed - low) / (high - low), 0, 1)
    return lighting(raised), (1 - up * up * (3 - 2 * up)).astype(np.float32)


def _lattice(
    points: Lattice | None,
    projection: PixelProjection,
    grid: Grid,
    block: tuple[int, int, int, int],
) -> Lattice:
    """`points` if they hold the plane points and cells of a block of art pixels, or else a
    lattice of just the block."""
    if points is not None and points.k == 1 and points.grid is grid and points.holds(*block):
        return points
    return Lattice(projection, *block, grid=grid)


def _biome_table(biomes: tuple[Biome, ...]) -> BoolArray:
    """Which biomes are among these, by biome."""
    table = np.zeros(len(Biome), dtype=bool)
    table[list(biomes)] = True
    return table


def _cells_round(grid: Grid) -> tuple[npt.NDArray[np.int32], BoolArray]:
    """The flat index of each cell round every cell in each direction of `_round`, held to the
    map, and the cells on the map's edge or with a cell round them off it."""
    rows, cols = np.indices(grid.shape)
    x, y = grid.center(rows, cols)
    off = np.zeros(grid.shape, dtype=bool)
    off[[0, -1], :] = True
    off[:, [0, -1]] = True
    round_ = []
    for dx, dy in _round(grid):
        r, c = grid.cell_at(x + dx, y + dy)
        off |= ~grid.contains(r, c)
        r, c = np.clip(r, 0, grid.rows - 1), np.clip(c, 0, grid.cols - 1)
        round_.append((r * grid.cols + c).astype(np.int32))
    return np.stack(round_), off


def _round(grid: Grid) -> FloatArray:
    """The steps from a cell's centre to the cells round it that points AROUND a point in it can
    lie in: all those no further than the farthest of AROUND and two of the cell's corners."""
    centre = np.array(grid.center(0, 0), dtype=np.float64)
    corner = max(float(np.hypot(*(np.array(at) - centre))) for at in grid.corners(0, 0))
    reach = max(math.hypot(dx, dy) for dx, dy in AROUND) + 2 * corner
    steps = grid.track_steps()
    return steps[np.hypot(steps[:, 0], steps[:, 1]) <= reach]


_WATER = _biome_table(WATER)
_MEADOW = _biome_table(MEADOWS)
_LAID = {
    "desert": _sand_colour,
    "jungle": _jungle_colour,
    "savanna": _savanna_colour,
    "tundra": _tundra_colour,
    "taiga": _taiga_colour,
    "badlands": _badlands_colour,
}
_GRASSES = {
    "meadow": _MEADOW,
    "savanna": _biome_table((Biome.SAVANNA,)),
    "tundra": _biome_table(TUNDRAS),
    "badlands": _biome_table((Biome.BADLANDS,)),
    "desert": _biome_table((Biome.DESERT,)),
    "taiga": _biome_table((Biome.TAIGA,)),
    "jungle": _biome_table((Biome.JUNGLE,)),
}
