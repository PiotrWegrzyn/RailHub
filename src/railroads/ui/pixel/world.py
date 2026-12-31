"""The map as pixel art, drawn a square chunk at a time.

The view never turns, so every point of the map has a fixed place in one big picture, at one art
pixel per screen pixel when PIXEL_CELL_WIDTH pixels make a cell. That picture is far too big to
hold at once, so it is drawn in CHUNK x CHUNK pieces as the view reaches them: first the ground,
every pixel coloured from its cell with a little texture, then everything standing on it (trees,
rocks, buildings) from back to front. Textures come from a hash of the pixel's place, so chunks
meet without seams and look the same each time they are drawn.

The ground, the track, what stands where and where it all lands in the picture each have their
own module (railroads.ui.pixel.ground, track_art, scenery and projection); this one puts a chunk
together from them.
"""

import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Self, overload

import numpy as np
import numpy.typing as npt

from railroads.sim.constructions import Building, Constructions, Track
from railroads.sim.grids import Cell, FloatArray, IntArray
from railroads.sim.steps import Steps, finish
from railroads.sim.tilemap import Relief, TileMap
from railroads.sim.track_rules import TrackBed
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.crops import FIELD_REACH, crop_sprites, crops_in
from railroads.ui.pixel.crossings import Crossings, Exits
from railroads.ui.pixel.drylands import DRY_TALL, DRY_WIDE, dry_land_in, dry_looks
from railroads.ui.pixel.farm_lands import LAND_REACH, land_sprites, lands_in
from railroads.ui.pixel.ground import Ground, floor_on
from railroads.ui.pixel.ground_palette import (
    APRON,
    CLEARING_DROP,
    FELLED_REACH,
    IN_THE_WOODS,
    MILL_CLEARING,
    ROAD_REACH,
    YARD_LEAST,
    YARD_SHARE,
)
from railroads.ui.pixel.ground_texture import textured
from railroads.ui.pixel.groves import GROVE_REACH, grove_looks, groves_in
from railroads.ui.pixel.lattice import Lattice
from railroads.ui.pixel.meadows import MEADOW_TALL, MEADOW_WIDE, meadow_in, meadow_looks
from railroads.ui.pixel.plots import PlotLooks, things_in
from railroads.ui.pixel.projection import CHUNK, PixelProjection, Rgba
from railroads.ui.pixel.relief import (
    MOST_LIFT,
    Elevation,
    Raised,
    crossings,
    raise_picture,
    raycast,
)
from railroads.ui.pixel.road_surfaces import NO_STREETS, Streets
from railroads.ui.pixel.scenery import (
    Scenery,
    farmstead_feet,
    laid_plots,
    pictures_of,
    station_pieces,
)
from railroads.ui.pixel.sheet import FINE, FINEST, ByteSheet, SpriteSheet
from railroads.ui.pixel.track_art import Layer, TrackArt, no_track
from railroads.ui.pixel.tunnels import Tunnels
from railroads.ui.pixel.woods import TREE_TALL, TREE_WIDE, tree_looks, trees_in

# How far in art pixels a sprite can reach from where it stands.
SPRITE_REACH = 48
# Of how many chunks what stands in them is kept (PixelWorld.scenery_in), more than show at once.
STOOD_KEPT = 64
# How many rows of art pixels the trees and bushes of are worked out in one step of it.
STOOD_ROWS = 96
# The resolution chunks are drawn at in close views: the ground, fields and woods that fine, and
# what stands on the ground as its pixel art from the finest sheet, each pixel blown up to a square.
CLOSE = FINEST
# How many art pixels further down the map than track the ground showing where it is drawn may
# lie before the track counts as hidden behind it: the track's own width over gentle slopes.
HIDDEN_BEYOND = 2.0
# What stands behind peaks shows through the raised ground in front of it as through mist, so it
# is never lost behind a mountain: its colour MIST_SHARE of the way to MIST, and only MIST_SHOWS
# of it laid over that ground.
MIST = (206, 212, 220)
MIST_SHARE = 0.25
MIST_SHOWS = 0.85
# How many times finer than shown, each way, the graphics card draws track before averaging it
# down (TrackArt.shapes), by how many pixels an art pixel is shown at: as the CPU does at one, and
# twice finer at any other, which up close is smooth enough without a huge picture.
TRACK_QUALITY = {1: 4}
FINER_TRACK = 2
# The most pixels to an art pixel the track is averaged down to on the graphics card, as fine as
# the finest sprites (railroads.ui.pixel.sheet.DENSITIES): closer up it is blown up smoothly from
# that, as the sprites would be, but drawn before as finely as for the zoom it is shown at.
TRACK_FINEST = 24


class PixelWorld:
    """Draws chunks of one map as pixel art."""

    # Where tunnels run, with the railway version they were found for.
    _tunnels: tuple[int, Tunnels] = (-1, Tunnels(frozenset(), {}, {}))

    def __init__(
        self,
        tile_map: TileMap,
        constructions: Constructions,
        sheet: SpriteSheet,
        angle_deg: float,
        cell_units: float,
        fine: SpriteSheet | None = None,
        station_levels: Mapping[Cell, int] | None = None,
        finest: ByteSheet | None = None,
        streets: Streets = NO_STREETS,
    ) -> None:
        finish(
            self._build(
                tile_map,
                constructions,
                sheet,
                angle_deg,
                cell_units,
                fine,
                station_levels,
                finest,
                streets,
            )
        )

    @classmethod
    def built(
        cls,
        tile_map: TileMap,
        constructions: Constructions,
        sheet: SpriteSheet,
        angle_deg: float,
        cell_units: float,
        fine: SpriteSheet | None = None,
        station_levels: Mapping[Cell, int] | None = None,
        finest: ByteSheet | None = None,
        streets: Streets = NO_STREETS,
    ) -> Steps[Self]:
        """The world made a part at a time, for a page to go on drawing frames between them."""
        world = cls.__new__(cls)
        yield from world._build(
            tile_map,
            constructions,
            sheet,
            angle_deg,
            cell_units,
            fine,
            station_levels,
            finest,
            streets,
        )
        return world

    def _build(
        self,
        tile_map: TileMap,
        constructions: Constructions,
        sheet: SpriteSheet,
        angle_deg: float,
        cell_units: float,
        fine: SpriteSheet | None,
        station_levels: Mapping[Cell, int] | None,
        finest: ByteSheet | None = None,
        streets: Streets = NO_STREETS,
    ) -> Steps[None]:
        self.tile_map = tile_map
        self.constructions = constructions
        self.sheet = sheet
        self.projection = PixelProjection.of(tile_map.grid, angle_deg, cell_units)
        # Each station's level (railroads.sim.railway), which picks how grand it looks.
        self.station_levels: Mapping[Cell, int] = {} if station_levels is None else station_levels
        # The height of every point, which raises hills and mountains (railroads.ui.pixel.relief).
        self.elevation = Elevation(tile_map, self.projection)
        yield
        # The track (railroads.ui.pixel.track_art), with the ground graded under it.
        self.track = TrackArt(
            tile_map,
            constructions,
            self.projection,
            self.elevation,
            station_levels=self.station_levels,
        )
        self._graded_version = -1
        yield from self._grade_steps()
        yield
        # The ground under the track (railroads.ui.pixel.ground).
        self.ground = Ground(
            tile_map, constructions, self.projection, angle_deg, self.elevation, streets
        )
        yield
        # Where track leaves its cells, for roads to cross it there
        # (railroads.ui.pixel.crossings), kept until track or stations change.
        self._exits: Exits | None = None
        self._exits_version = -1
        self._cross()
        yield
        self.scenery = yield from Scenery.of_steps(
            tile_map,
            constructions,
            self.projection,
            sheet,
            self.station_levels,
            elevation=self.elevation,
            roads=self.ground.road_table,
            streets=self.ground.streets,
            crossings=self.crossings,
        )
        yield
        self.plots = laid_plots(constructions, self.projection, self.ground.streets.age)
        yield
        self._mark_yards()
        # The sprites of the trees of the woods (railroads.ui.pixel.woods), the plants of groves
        # (railroads.ui.pixel.groves), the crops of farms (railroads.ui.pixel.crops) with the ground
        # their farmsteads stand on, the ground of animal farms (railroads.ui.pixel.farm_lands) and
        # what stands about dry lands (railroads.ui.pixel.drylands), and what stands in the chunks
        # drawn lately, they among it (scenery_in), with the scenery it is of.
        self._tree_looks = tree_looks(sheet)
        self._grove_looks = grove_looks(sheet)
        self._feet = farmstead_feet(sheet)
        self._crops = crop_sprites(sheet, self._feet)
        self._lands = land_sprites(sheet)
        self._dry_looks = dry_looks(sheet)
        self._meadow_looks = meadow_looks(sheet)
        self._plot_looks = PlotLooks(sheet)
        self._stood: dict[tuple[int, int], tuple[Scenery, Scenery]] = {}
        # The chunks whose trees and the like are being worked out a step at a time
        # (scenery_ready), with the scenery they stand among.
        self._standing: dict[tuple[int, int], tuple[Scenery, Steps[Scenery]]] = {}
        # Which of the scenery is a station's picture, kept with that scenery (station_at).
        self._station_items: tuple[Scenery, dict[int, Cell]] | None = None
        # Every piece of track, kept until track or stations change.
        self._pieces: list[Track] = []
        self._pieces_version = -1
        # The pieces among them with a maglev guideway, and those they were found among.
        self._guided: tuple[list[Track], list[Track]] = (self._pieces, [])
        # And those on bridges.
        self._bridged: tuple[list[Track], list[Track]] = (self._pieces, [])
        # Where track lies in the picture, kept until track or stations change.
        self._track_centres = np.zeros((0, 2))
        self._centres_version = -1
        # The sprites at each resolution chunks can be drawn at: the sheet, and the same sprites
        # drawn finer if there are any, and finest still for the closest views.
        self._sprites = {1: _Sprites.of(sheet)}
        if fine is not None:
            if fine.names != sheet.names:
                raise ValueError("The fine sprite sheet must hold the same sprites in order")
            self._sprites[FINE] = _Sprites.of(fine)
        if finest is not None:
            if finest.names != sheet.names:
                raise ValueError("The finest sprite sheet must hold the same sprites in order")
            self._sprites[FINEST] = _Sprites.of_bytes(finest)
        # How many times buildings have changed, so copies of the world painting elsewhere
        # (railroads.ui.pixel.copies) know when to catch up.
        self.buildings_version = 0

    def __getstate__(self) -> dict[str, object]:
        """A copy of the world (railroads.ui.pixel.copies) works out what stands in its chunks
        itself."""
        return self.__dict__ | {"_stood": {}, "_standing": {}}

    def sprite(self, index: int) -> tuple[int, npt.NDArray[np.float32], tuple[int, int]]:
        """A sprite as the finest sheet held as pixels from 0 to 1 holds it: that sheet's
        resolution, the sprite's RGBA pixels and its anchor."""
        resolution = max(self.resolutions)
        sprites = self._sprites[resolution]
        anchor = sprites.anchors[index]
        return resolution, sprites.pixels[index], (int(anchor[0]), int(anchor[1]))

    @property
    def resolutions(self) -> tuple[int, ...]:
        """The resolutions chunks can be drawn at, in pixels per art pixel, besides CLOSE, which
        the closest views draw at and the finest sheet serves."""
        return tuple(k for k in self._sprites if k <= FINE)

    def buildings_changed(self, cells: Iterable[Cell]) -> set[tuple[int, int]]:
        """Puts the ground and scenery up again after buildings or forests changed in `cells`;
        returns the chunks that look different now."""
        return finish(self.buildings_changed_steps(cells))

    def buildings_changed_steps(self, cells: Iterable[Cell]) -> Steps[set[tuple[int, int]]]:
        """buildings_changed in steps, nothing changing the world between them."""
        self._grade()
        yield from self.ground.refresh_steps()
        yield
        self._cross()
        yield
        self.scenery = yield from Scenery.of_steps(
            self.tile_map,
            self.constructions,
            self.projection,
            self.sheet,
            self.station_levels,
            self.elevation,
            self.ground.road_table,
            self.ground.streets,
            self.crossings,
        )
        yield
        self.plots = laid_plots(self.constructions, self.projection, self.ground.streets.age)
        yield
        self._mark_yards()
        self.buildings_version += 1
        return self._chunks_around(cells) | self._chunks_resurfaced()

    def _cross(self) -> None:
        """Finds where town roads cross the track now (railroads.ui.pixel.crossings)."""
        version = self.constructions.railway_version
        if self._exits is None or version != self._exits_version:
            cells = {piece.cell for piece in self.constructions.track()}
            cells.update(self.constructions.every_station_cell())
            self._exits, self._exits_version = Exits.of(self.track, cells), version
        self.crossings = Crossings.of(self._exits, self.ground.road_table, self.ground.streets)
        self.track.paved = self.crossings.paved

    def _grade(self) -> None:
        """Levels terraces for the buildings in the mountains if buildings changed, and grades
        the ground under the track through hills and mountains (Elevation.grade) if track or
        stations changed since it last was."""
        finish(self._grade_steps())

    def _grade_steps(self) -> Steps[None]:
        """_grade a part at a time, for a game loading, after levelling terraces for the
        buildings in the mountains (Elevation.terrace)."""
        built = self.constructions.version
        if built != self.__dict__.get("_terraced_version"):
            cells = np.zeros(self.tile_map.grid.shape, dtype=bool)
            taken = cells.copy()
            for construction in self.constructions:
                taken[construction.cell] = True
                if isinstance(construction, Building):
                    cells[construction.cell] = True
            self.elevation.settle(taken)
            self.elevation.terrace(cells)
            self._terraced_version = built
            yield
        version = self.constructions.railway_version
        if version == self._graded_version:
            return
        lines = yield from self.track.beds_steps()
        beds = []
        # Whether each line runs over hills or mountains, kept by the line, which track art
        # keeps for every piece that did not change.
        raised: dict[int, tuple[FloatArray, bool]] = {}
        kept = self.__dict__.get("_raised_lines", {})
        for line in lines:
            found = kept.get(id(line))
            if found is None or found[0] is not line:
                mountains, hills = self.elevation.shares(*line)
                found = (line, bool((mountains > 0).any() or (hills > 0).any()))
            raised[id(line)] = found
            if found[1]:
                beds.append(line)
        self._raised_lines = raised
        tunnels = [
            [(mouth.x, mouth.y, *mouth.facing, *mouth.way) for mouth in mouths]
            for mouths in self.tunnels.mouths.values()
        ]
        self.elevation.grade(beds, self._stations_raised(), tunnels)
        self._graded_version = version

    def _stations_raised(self) -> list[tuple[float, float]]:
        """The middles of the cells of stations standing on hills, where their ground is levelled
        (Elevation.grade)."""
        cells = self.constructions.every_station_cell()
        if not cells:
            return []
        rows, cols = np.array(cells, dtype=np.int64).T
        x, y = (np.asarray(v, dtype=np.float64) for v in self.tile_map.grid.center(rows, cols))
        mountains, hills = self.elevation.shares(x, y)
        on = (mountains > 0) | (hills > 0)
        return list(zip(x[on].tolist(), y[on].tolist(), strict=True))

    def scenery_in(self, chunk_x: int, chunk_y: int) -> Scenery:
        """Everything standing in a chunk or reaching into it, back to front, the trees of its
        woods, orchards and plantations, the crops of its farms and the bushes of its deserts among
        it: worked out the first time the chunk is drawn and kept until what stands on the map
        changes."""
        chunk = chunk_x, chunk_y
        kept = self._stood.get(chunk)
        if kept is not None and kept[0] is self.scenery:
            return kept[1]
        begun = self._standing.pop(chunk, None)
        if begun is None or begun[0] is not self.scenery:
            return finish(self._scenery_steps(*chunk))
        return finish(begun[1])

    def scenery_ready(self, chunk: tuple[int, int], until: float) -> bool:
        """Works out what stands in a chunk (scenery_in) a step at a time until
        time.perf_counter() is at `until`, one step at least, so no frame stops for all of it;
        returns whether it is all worked out."""
        kept = self._stood.get(chunk)
        if kept is not None and kept[0] is self.scenery:
            return True
        begun = self._standing.get(chunk)
        if begun is None or begun[0] is not self.scenery:
            self._standing = {
                at: each for at, each in self._standing.items() if each[0] is self.scenery
            }
            begun = self._standing[chunk] = self.scenery, self._scenery_steps(*chunk)
        while next(begun[1], self) is not self:
            if time.perf_counter() >= until:
                return False
        self._standing.pop(chunk, None)
        return True

    def _scenery_steps(self, chunk_x: int, chunk_y: int) -> Steps[Scenery]:
        """scenery_in in steps, none of them long: the trees and bushes of STOOD_ROWS rows of art
        pixels after another, then what is planted and sown, then all of it put in order."""
        left, top = chunk_x * CHUNK, chunk_y * CHUNK
        below = self.elevation.most_lift(left, top, CHUNK, CHUNK + MOST_LIFT)
        aside, tall = max(TREE_WIDE, MEADOW_WIDE), max(TREE_TALL, MEADOW_TALL)
        bottom = top + CHUNK + below + tall
        self.elevation.lie(left - aside, top - aside, CHUNK + 2 * aside, bottom - top + aside)
        yield
        wild = []
        for row in range(top - aside, bottom, STOOD_ROWS):
            band = left - aside, row, CHUNK + 2 * aside, min(STOOD_ROWS, bottom - row)
            wild.append(trees_in(self.ground, self._tree_looks, *band))
            wild.append(meadow_in(self.ground, self._meadow_looks, *band))
            yield
        planted = groves_in(
            self.ground,
            self._grove_looks,
            self._feet,
            left - GROVE_REACH,
            top - GROVE_REACH,
            CHUNK + 2 * GROVE_REACH,
            CHUNK + below + 2 * GROVE_REACH,
        )
        crops = crops_in(
            self.ground,
            self._crops,
            left - FIELD_REACH,
            top - FIELD_REACH,
            CHUNK + 2 * FIELD_REACH,
            CHUNK + below + 2 * FIELD_REACH,
        )
        lands = lands_in(
            self.ground,
            self._lands,
            left - LAND_REACH,
            top - LAND_REACH,
            CHUNK + 2 * LAND_REACH,
            CHUNK + below + 2 * LAND_REACH,
        )
        dry = dry_land_in(
            self.ground,
            self._dry_looks,
            left - DRY_WIDE,
            top - DRY_WIDE,
            CHUNK + 2 * DRY_WIDE,
            CHUNK + below + DRY_WIDE + DRY_TALL,
        )
        yield
        stood = self.scenery.near(left, top, CHUNK, CHUNK, SPRITE_REACH)
        raised = self.track.raised_boxes(self._bridges(), left, top, CHUNK, CHUNK)
        planted, dry, *wild = (
            trees.clear_of(raised, self.sheet_sizes, self.sheet.anchors)
            for trees in (planted, dry, *wild)
        )
        stands = [(planted, False), (crops, True), (lands, True), (dry, False)]
        stands += [(stand, False) for stand in wild]
        stands += things_in(self.plots, self._plot_looks, left, top, CHUNK, CHUNK + below)
        stood = stood.among(stands, self.tile_map, self.projection, self.elevation)
        if guideways := self._guideways():
            lines = self.track.guideway_lines(guideways, left, top, CHUNK, CHUNK)
            stood = stood.before(lines, self.sheet_sizes, self.sheet.anchors)
        self._stood.pop((chunk_x, chunk_y), None)
        while len(self._stood) >= STOOD_KEPT:
            del self._stood[next(iter(self._stood))]
        self._stood[(chunk_x, chunk_y)] = (self.scenery, stood)
        return stood

    def _mark_yards(self) -> None:
        """Tells the ground where buildings stand, with the yards trodden round them, and the
        clearings felled round camps in the woods."""
        kinds = np.array([_yard_of(name) for name in self.sheet.names])
        reaches = np.array(
            [max(YARD_LEAST, float(width) * YARD_SHARE) for width in self.sheet.sizes[:, 0]],
            dtype=np.float32,
        )
        yards = kinds[self.scenery.sprite]
        built = yards != ""
        # A felled yard is the floor of the clearing its camp stands in, as far back and reaching
        # on under the crowns round it.
        felled = yards == "felled"
        out = reaches[self.scenery.sprite] * np.where(felled, MILL_CLEARING * FELLED_REACH, 1.0)
        self.ground.buildings = (
            self.scenery.x[built].astype(np.float32),
            (self.scenery.y + np.where(felled, CLEARING_DROP, 0.0))[built].astype(np.float32),
            yards[built],
            out[built].astype(np.float32),
        )
        woodland = [i for kind in IN_THE_WOODS for i in pictures_of(self.sheet, kind)]
        mills = np.isin(self.scenery.sprite, woodland)
        self.ground.clearings = (
            self.scenery.x[mills].astype(np.float32),
            self.scenery.y[mills].astype(np.float32),
            reaches[self.scenery.sprite][mills] * MILL_CLEARING,
        )

    def _chunks_around(self, cells: Iterable[Cell]) -> set[tuple[int, int]]:
        cells = list(cells)
        if not cells:
            return set()
        rows, cols = np.array(cells).T
        px, py = self.projection.to_pixels(*self.tile_map.grid.center(rows, cols))
        reach = PIXEL_CELL_WIDTH + SPRITE_REACH + MOST_LIFT
        chunks: set[tuple[int, int]] = set()
        for x, y in zip(px.tolist(), py.tolist(), strict=True):
            for cx in range(int((x - reach) // CHUNK), int((x + reach) // CHUNK) + 1):
                for cy in range(int((y - reach) // CHUNK), int((y + reach) // CHUNK) + 1):
                    chunks.add((cx, cy))
        return chunks

    def _chunks_resurfaced(self) -> set[tuple[int, int]]:
        """The chunks of the roads that changed when the ground was last worked out
        (Ground.resurfaced): their surface with the people round them, or who goes along them with
        the age of the streets."""
        changed = self.ground.resurfaced
        if not len(changed):
            return set()
        ax, ay = self.projection.to_pixels(changed[:, 0], changed[:, 1])
        bx, by = self.projection.to_pixels(changed[:, 2], changed[:, 3])
        reach = ROAD_REACH + MOST_LIFT
        chunks: set[tuple[int, int]] = set()
        for x0, y0, x1, y1 in zip(
            np.minimum(ax, bx).tolist(),
            np.minimum(ay, by).tolist(),
            np.maximum(ax, bx).tolist(),
            np.maximum(ay, by).tolist(),
            strict=True,
        ):
            for cx in range(int((x0 - reach) // CHUNK), int((x1 + reach) // CHUNK) + 1):
                for cy in range(int((y0 - reach) // CHUNK), int((y1 + reach) // CHUNK) + 1):
                    chunks.add((cx, cy))
        return chunks

    @property
    def tunnels(self) -> Tunnels:
        """Where tunnels run and open, found again only when the track changes."""
        version = self.constructions.railway_version
        if self._tunnels[0] != version:
            self._tunnels = version, Tunnels.of(self.tile_map, self.constructions.track())
        return self._tunnels[1]

    def underground(self, x: float, y: float) -> bool:
        """Whether a plane point of track lies in a tunnel, where trains go out of sight until they
        come out of a portal."""
        row, col = (int(v) for v in self.tile_map.grid.cell_at(x, y))
        return self.tunnels.under((row, col), x, y)

    def underground_all(self, xs: list[float], ys: list[float]) -> list[bool]:
        """Whether each of many plane points lies in a tunnel (underground), all found at once,
        as trains ask for every engine and car each frame."""
        tunnels = self.tunnels
        if not tunnels.cells or not xs:
            return [False] * len(xs)
        return [tunnels.under(*point) for point in zip(self._cells_of(xs, ys), xs, ys, strict=True)]

    def rail_lifts(self, xs: list[float], ys: list[float]) -> FloatArray:
        """How many art pixels the ground under the rails is lifted at plane points of track: where
        they run into a tunnel as high as at its mouth, not as the rock over it."""
        if not xs:
            return np.zeros(0)
        lifts = self.elevation.lift(np.array(xs), np.array(ys))
        tunnels = self.tunnels
        if tunnels.near:
            for k, mouth in tunnels.behind(self._cells_of(xs, ys), xs, ys):
                lifts[k] = self.elevation.lift_at(mouth.x, mouth.y)
        return lifts

    def _cells_of(self, xs: list[float], ys: list[float]) -> list[Cell]:
        rows, cols = self.tile_map.grid.cell_at(np.array(xs), np.array(ys))
        return list(zip(rows.tolist(), cols.tolist(), strict=True))

    def rises(self, chunk_x: int, chunk_y: int) -> bool:
        """Whether any hills or mountains rise in a chunk, or in the ground below it that it
        shows lifted."""
        return self.elevation.rises_in(chunk_x * CHUNK, chunk_y * CHUNK, CHUNK, CHUNK + MOST_LIFT)

    def render(
        self,
        chunk_x: int,
        chunk_y: int,
        resolution: int = 1,
        fine_relief: bool = False,
        over_ground: bool = False,
        surfaces: bool = True,
        standing: bool = True,
    ) -> Rgba:
        """One chunk as RGBA pixels, `resolution` of them for every art pixel each way; off the
        map it is clear. Above 1 the ground is blown up and the track and everything standing
        on it are drawn that much finer. Where hills and mountains rise, the ground with its
        track is lifted, so the chunk shows ground from below it too; with `fine_relief` their
        heights, lift and colours are worked out at the full resolution too, which is smoother
        and slower. With `over_ground` the chunk leaves its ground out, clear but for the shade
        of trees, to be laid over ground the graphics card draws and raises
        (railroads.ui.pixel.ground_shader); what lies on raised ground is raised with it. Over
        ground, without `surfaces` the chunk leaves out what lies on the ground too, the shade of
        trees, fields, yards and woods, which the graphics card lays under it
        (GroundShader.dress). With finely worked out raised ground, without `standing` the chunk
        leaves out the paved roads, the track and everything standing on the ground, which the
        graphics card lays and stands on it then (StandShader.stand)."""
        self._grade()
        if fine_relief and resolution > 1:
            return self._render_fine(chunk_x, chunk_y, resolution, standing)
        if over_ground:
            if self.rises(chunk_x, chunk_y):
                return self._render_over_raised(chunk_x, chunk_y, resolution, surfaces)
            return self._render_over_ground(chunk_x, chunk_y, resolution, surfaces)
        left, top = chunk_x * CHUNK, chunk_y * CHUNK
        may_rise = self.elevation.may_rise(left, top, CHUNK, CHUNK + MOST_LIFT)
        points = self._points(left, top, CHUNK + MOST_LIFT + 1 if may_rise else CHUNK)
        raised = None
        if may_rise:
            raised = self.elevation.area(left, top, CHUNK, CHUNK + MOST_LIFT, points=points)
        offset = None if raised is None else raycast(raised.lift, CHUNK, CHUNK)
        # The ground goes a row past the furthest any pixel shows, but stops with the raised
        # ground, MOST_LIFT rows past the chunk, which is as far as any pixel shows.
        rows = CHUNK if offset is None else CHUNK + min(int(offset.max()) + 1, MOST_LIFT)
        rgb, alpha = self.ground.render(left, top, rows, raised, points)
        flat = offset is None
        canvas = _ground_blown_up(rgb / 255, alpha, resolution, left, top, flat)
        lit = slope = None
        if raised is not None:
            lit, _ = slope = floor_on(raised.top(rows))
        self._surfaces(
            canvas,
            left,
            top,
            resolution,
            None,
            lambda layer, k, shown: (
                self.ground.grove_floors(layer, left, top, k, lit, shown=shown, points=points),
                self.ground.yards(layer, left, top, k, shown=shown),
            ),
            flat,
            crops=True,
            roads=True,
        )
        self._surfaces(
            canvas,
            left,
            top,
            resolution,
            None,
            lambda layer, k, shown: self.ground.woods_floor(
                layer, left, top, k, shown=shown, points=points, slope=slope
            ),
            flat,
        )
        if offset is not None:
            canvas = raise_picture(canvas, offset, resolution, crossings(raised.lift, offset))
            if resolution > 1:
                textured(canvas, left, top, resolution, bare=True)
        self._stand(canvas, left, top, resolution, offset, resolution)
        return _finished(canvas)

    def _surfaces(
        self,
        canvas: FloatArray,
        left: int,
        top: int,
        k: int,
        shown: npt.NDArray[np.bool_] | None,
        paint: Callable[[FloatArray, int, npt.NDArray[np.bool_]], object],
        texture: bool = True,
        crops: bool = False,
        roads: bool = False,
        paved: bool = True,
    ) -> None:
        """Lays what `paint` draws over the ground, fields, yards and woods, onto `canvas`, `k`
        pixels to an art pixel, where it shows the map (`shown`, or wherever it isn't clear).
        Above 1 they are drawn at no more than FINE, blended between their pixels up to `k` and
        laid with the ground's texture (railroads.ui.pixel.ground_texture), so they read as the
        same lit surface as the ground under them; `crops` with blades on what grows. With
        `roads` the roads of towns go on at every pixel (Ground.fine_roads), so their ruts, setts
        and lines stay sharp: dirt tracks before the texture, and unless not `paved`, paved ones
        after it, which have one of their own."""
        on = canvas[..., 3] > 0 if shown is None else shown
        if k == 1:
            paint(canvas, 1, on)
            if roads:
                self.ground.fine_roads(canvas, left, top, 1, on, paved=False)
            if roads and paved:
                self.ground.fine_roads(canvas, left, top, 1, on)
            return
        drawn = min(k, FINE)
        step = k // drawn
        layer = np.zeros((canvas.shape[0] // step, canvas.shape[1] // step, 4))
        paint(layer, drawn, on[::step, ::step])
        if step > 1:
            layer = _smoothly_blown_up(layer[..., :3], layer[..., 3], step)
        if roads:
            self.ground.fine_roads(layer, left, top, k, on, paved=False)
        if texture:
            textured(layer, left, top, k, crops=crops)
        if roads and paved:
            self.ground.fine_roads(layer, left, top, k, on)
        canvas[...] = layer + canvas * (1 - layer[..., 3:])

    def _points(self, left: int, top: int, rows: int) -> Lattice:
        """The plane points and cells of the art pixels a chunk's layers work out from: CHUNK
        across and `rows` down from (`left`, `top`), with the ground's apron round them."""
        before = APRON
        return Lattice(
            self.projection,
            left - before,
            top - before,
            CHUNK + before * 2,
            rows + before * 2,
            grid=self.tile_map.grid,
        )

    def _render_over_ground(
        self, chunk_x: int, chunk_y: int, k: int, surfaces: bool = True
    ) -> Rgba:
        left, top = chunk_x * CHUNK, chunk_y * CHUNK
        points = self._points(left, top, CHUNK)
        shown, canvas = self._over(left, top, CHUNK, k, points)
        if surfaces:
            self._surfaces_over(canvas, left, top, k, shown, points)
        self._stand(canvas, left, top, k, on_map=shown)
        return _finished(canvas)

    def _render_over_raised(
        self, chunk_x: int, chunk_y: int, k: int, surfaces: bool = True
    ) -> Rgba:
        left, top = chunk_x * CHUNK, chunk_y * CHUNK
        points = self._points(left, top, CHUNK + MOST_LIFT + 1)
        raised = self.elevation.area(left, top, CHUNK, CHUNK + MOST_LIFT, points=points)
        if raised is None:
            return self._render_over_ground(chunk_x, chunk_y, k, surfaces)
        offset = raycast(raised.lift, CHUNK, CHUNK)
        rows = CHUNK + min(int(offset.max()) + 1, MOST_LIFT)
        shown, canvas = self._over(left, top, rows, k, points)
        if surfaces:
            self._surfaces_over(canvas, left, top, k, shown, points, raised.top(rows))
        between = crossings(raised.lift, offset)
        canvas = raise_picture(canvas, offset, k, between)
        on_map = raise_picture(shown[::k, ::k].astype(np.float32), offset, 1, between) > 0
        if k > 1:
            if surfaces:
                textured(canvas, left, top, k)
            on_map = on_map.repeat(k, axis=0).repeat(k, axis=1)
        self._stand(canvas, left, top, k, offset, k, on_map)
        return _finished(canvas)

    def _over(
        self, left: int, top: int, rows: int, k: int, points: Lattice
    ) -> tuple[npt.NDArray[np.bool_], FloatArray]:
        """Which pixels of a chunk drawn over ground, CHUNK art pixels across and `rows` down
        from (`left`, `top`), `k` pixels to each, lie on the map, and a clear canvas for it."""
        canvas = np.zeros((rows * k, CHUNK * k, 4), dtype=np.float64)
        inside = points.cells(left, top, CHUNK, rows)[2]
        return inside.repeat(k, axis=0).repeat(k, axis=1), canvas

    def _surfaces_over(
        self,
        canvas: FloatArray,
        left: int,
        top: int,
        k: int,
        shown: npt.NDArray[np.bool_],
        points: Lattice,
        raised: Raised | None = None,
    ) -> None:
        """Lays fields, yards and woods over a chunk drawn over ground; over `raised` ground they
        take its texture once raised with it."""
        ground = self.ground
        lit = slope = None
        if raised is not None:
            lit, _ = slope = floor_on(raised)

        def sow(layer: FloatArray, kk: int, on: npt.NDArray[np.bool_]) -> None:
            ground.grove_floors(layer, left, top, kk, lit, shown=on, points=points)
            ground.yards(layer, left, top, kk, shown=on)

        def plant(layer: FloatArray, kk: int, on: npt.NDArray[np.bool_]) -> None:
            ground.woods_floor(layer, left, top, kk, shown=on, points=points, slope=slope)

        self._surfaces(canvas, left, top, k, shown, sow, lit is None, crops=True, roads=True)
        self._surfaces(canvas, left, top, k, shown, plant, lit is None)

    def _render_fine(self, chunk_x: int, chunk_y: int, k: int, standing: bool = True) -> Rgba:
        left, top = chunk_x * CHUNK, chunk_y * CHUNK
        fine = Lattice(
            self.projection, left, top, CHUNK, CHUNK + MOST_LIFT + 1, k, self.tile_map.grid
        )
        raised = self.elevation.area(left, top, CHUNK, CHUNK + MOST_LIFT + 1, k, fine)
        if raised is None:
            return self.render(chunk_x, chunk_y, k)
        offset = raycast(raised.lift, CHUNK * k, CHUNK * k)
        rows = -(-(CHUNK * k + int(offset.max()) + 1) // k)
        points = self._points(left, top, rows)
        rgb, alpha = self.ground.render(left, top, rows, points=points)
        sown = _ground_blown_up(rgb / 255, alpha, k, left, top, False)
        alpha = sown[..., 3].copy()
        self._surfaces(
            sown,
            left,
            top,
            k,
            None,
            lambda layer, kk, on: (
                self.ground.grove_floors(layer, left, top, kk, shown=on),
                self.ground.yards(layer, left, top, kk, shown=on),
            ),
            False,
            roads=True,
            paved=standing,
        )
        rgb = sown[..., :3] * 255
        x, y = fine.plane(left, top, CHUNK, rows)
        r, c, _ = fine.cells(left, top, CHUNK, rows)
        wr, wc = self.ground.winding(x, y, r, c)
        rocky = self.tile_map.relief[wr, wc] == Relief.MOUNTAINS
        self.elevation.colour(rgb, raised.top(rows * k), x, y, rocky)
        lit, lies = floor_on(raised.top(rows * k))
        slope = lit[::k, ::k], lies[::k, ::k]
        rgb = np.clip(rgb, 0, 255) * alpha[..., None]
        canvas = np.concatenate([rgb / 255, alpha[..., None]], axis=-1)
        self._surfaces(
            canvas,
            left,
            top,
            k,
            None,
            lambda layer, kk, on: self.ground.woods_floor(
                layer, left, top, kk, shown=on, points=points, slope=slope
            ),
            False,
        )
        canvas = raise_picture(canvas, offset, 1, crossings(raised.lift, offset))
        textured(canvas, left, top, k, bare=True)
        if standing:
            self._stand(canvas, left, top, k, offset / k)
        return _finished(canvas)

    def track_shapes(self, chunk_x: int, chunk_y: int, scale: int) -> Rgba:
        """The track over a chunk shown `scale` pixels to an art pixel as triangles for the
        graphics card (TrackArt.shapes), laid out that many pixels to an art pixel up to
        TRACK_FINEST, lifted with the ground where hills or mountains rise in it, packed as a
        chunk's pixels are (TrackShapes.packed)."""
        self._grade()
        if not self._any_track():
            return no_track()
        pieces = self._track_pieces()
        left, top = chunk_x * CHUNK, chunk_y * CHUNK
        drawn = min(scale, TRACK_FINEST)
        quality = TRACK_QUALITY.get(scale, FINER_TRACK) * scale // drawn
        lifted = self.rises(chunk_x, chunk_y)
        shapes = self.track.shapes(
            pieces, left, top, CHUNK, CHUNK, drawn, quality, lifted, blown=drawn < scale
        )
        return no_track() if shapes is None else shapes.packed()

    def track_near(self, chunk_x: int, chunk_y: int) -> bool:
        """Whether any track can show in a chunk, quickly, so a chunk with none needn't wait
        for its track to be laid out (track_shapes)."""
        version = self.constructions.railway_version
        if version != self._centres_version:
            cells = [piece.cell for piece in self._track_pieces()]
            cells += self.constructions.every_station_cell()
            if cells:
                rows, cols = np.array(cells).T
                centres = self.projection.to_pixels(*self.tile_map.grid.center(rows, cols))
                self._track_centres = np.stack(centres, axis=-1)
            else:
                self._track_centres = np.zeros((0, 2))
            self._centres_version = version
        if not len(self._track_centres):
            return False
        left, top = chunk_x * CHUNK, chunk_y * CHUNK
        reach = PIXEL_CELL_WIDTH * 2
        x, y = self._track_centres.T
        across = (x > left - reach) & (x < left + CHUNK + reach)
        return bool((across & (y > top - reach) & (y < top + CHUNK + reach + MOST_LIFT)).any())

    def _track_pieces(self) -> list[Track]:
        version = self.constructions.railway_version
        if version != self._pieces_version:
            self._pieces = self.constructions.track()
            self._pieces_version = version
        return self._pieces

    def _any_track(self) -> bool:
        """Whether any track is laid, or runs through a station with none joining it."""
        return bool(self._track_pieces() or self.constructions.every_station_cell())

    def _guideways(self) -> list[Track]:
        """Every piece of track with a maglev guideway over it, found again when track
        changes."""
        pieces = self._track_pieces()
        if self._guided[0] is not pieces:
            self._guided = (pieces, [piece for piece in pieces if piece.maglev])
        return self._guided[1]

    def _bridges(self) -> list[Track]:
        """Every piece of track on a bridge, found again when track changes."""
        pieces = self._track_pieces()
        if self._bridged[0] is not pieces:
            bridges = [piece for piece in pieces if piece.bed == TrackBed.BRIDGE]
            self._bridged = (pieces, bridges)
        return self._bridged[1]

    def _stand(
        self,
        canvas: FloatArray,
        left: int,
        top: int,
        k: int,
        seen: FloatArray | None = None,
        blow: int = 1,
        on_map: npt.NDArray[np.bool_] | None = None,
    ) -> None:
        """Stands everything in a chunk on its ground: what is drawn under the track, the track,
        the rest of what stands there, and over all of it the maglev guideways, which run high
        over the ground, but for what stands before them (Scenery.before_guideways). `seen`,
        `blow` and `on_map` are as _stand_scenery and _lay_lifted_track take them, over raised
        ground, and over flat ground `on_map` as _lay_track takes it."""
        for layer, under in ((Layer.GROUND, True), (Layer.GUIDEWAYS, False)):
            self._stand_scenery(canvas, left, top, k, under, seen, blow)
            if layer is Layer.GUIDEWAYS and not self._guideways():
                continue
            if seen is None:
                self._lay_track(canvas, left, top, k, on_map, layer)
            else:
                self._lay_lifted_track(canvas, left, top, k, seen, blow, on_map, layer)

    def _lay_track(
        self,
        canvas: FloatArray,
        left: int,
        top: int,
        resolution: int,
        shown: npt.NDArray[np.bool_] | None = None,
        layer: Layer = Layer.GROUND,
    ) -> None:
        """Draws a layer of the track crossing the chunk over its ground (TrackArt.layer), where
        the picture shows the map: where `shown`, or else where it isn't clear."""
        if not self._any_track():
            return
        pieces = self._track_pieces()
        rows = canvas.shape[0] // resolution
        track = self.track.layer(pieces, left, top, CHUNK, rows, resolution, layer=layer)
        box = _drawn_box(track)
        if box is None:
            return
        part, under = track[box], canvas[box]
        on_map = under[..., 3:] > 0 if shown is None else shown[box][..., None]
        alpha = part[..., 3:] * on_map
        if layer is Layer.GUIDEWAYS:
            alpha = alpha * self._before_guideways(left, top, resolution)[box]
        under[..., :3] = under[..., :3] * (1 - alpha) + part[..., :3] * alpha
        under[..., 3:] = under[..., 3:] * (1 - alpha) + alpha

    def _lay_lifted_track(
        self,
        canvas: FloatArray,
        left: int,
        top: int,
        resolution: int,
        seen: FloatArray,
        blow: int = 1,
        on_map: npt.NDArray[np.bool_] | None = None,
        layer: Layer = Layer.GROUND,
    ) -> None:
        """Draws a layer of the track crossing the chunk over its raised ground, lifted with it,
        where the ground shown, `seen` art pixels further down the map in each pixel (of a
        picture `blow` times coarser than the chunk's), is not in front of it, and the picture
        shows the map: where `on_map`, for a picture of what lies over the ground, or else where
        it isn't clear."""
        if not self._any_track():
            return
        pieces = self._track_pieces()
        track, lift = self.track.lifted(pieces, left, top, CHUNK, CHUNK, resolution, layer=layer)
        box = _drawn_box(track)
        if box is None:
            return
        part, under = track[box], canvas[box]
        down, across = (np.arange(span.start, span.stop) // blow for span in box)
        seen = seen[down[:, None], across[None, :]]
        mapped = under[..., 3] > 0 if on_map is None else on_map[box]
        shown = (seen <= lift[box] + HIDDEN_BEYOND) & mapped
        alpha = part[..., 3:] * shown[..., None]
        if layer is Layer.GUIDEWAYS:
            alpha = alpha * self._before_guideways(left, top, resolution, seen, blow)[box]
        under[..., :3] = under[..., :3] * (1 - alpha) + part[..., :3] * alpha
        if on_map is not None:
            under[..., 3:] = under[..., 3:] * (1 - alpha) + alpha

    def _stand_scenery(
        self,
        canvas: FloatArray,
        left: int,
        top: int,
        resolution: int,
        under_track: bool = False,
        seen: FloatArray | None = None,
        blow: int = 1,
    ) -> None:
        """Stands what stands on the ground in the chunk on it, back to front: with
        `under_track` only what is drawn under the track (Scenery.under_track), and otherwise the
        rest. Over raised ground, what stands behind peaks (Scenery.behind_peaks) shows through
        the ground shown in front of it as through mist, that ground lying `seen` art pixels
        further down the map in each pixel (of a picture `blow` times coarser than the chunk's)
        (_through_mist), found in front as track finds it (_lay_lifted_track)."""
        wanted = self.scenery_in(left // CHUNK, top // CHUNK).under_track == under_track
        self._stand_these(wanted, canvas, left, top, resolution, seen, blow)

    def _before_guideways(
        self,
        left: int,
        top: int,
        resolution: int,
        seen: FloatArray | None = None,
        blow: int = 1,
    ) -> FloatArray:
        """How much of each pixel of a chunk what stands before the maglev guideways there
        leaves clear (Scenery.before_guideways), standing as _stand_scenery stands it."""
        before = np.zeros((CHUNK * resolution, CHUNK * resolution, 4))
        wanted = self.scenery_in(left // CHUNK, top // CHUNK).before_guideways
        self._stand_these(wanted, before, left, top, resolution, seen, blow)
        return 1 - before[..., 3:]

    def _stand_these(
        self,
        wanted: npt.NDArray[np.bool_],
        canvas: FloatArray,
        left: int,
        top: int,
        resolution: int,
        seen: FloatArray | None,
        blow: int,
    ) -> None:
        """Stands the `wanted` among what stands in the chunk (_stand_scenery)."""
        sheet = max(k for k in self._sprites if resolution % k == 0)
        times = resolution // sheet
        scenery = self.scenery_in(left // CHUNK, top // CHUNK)
        drawn, k = self._sprites[sheet], resolution
        x0 = np.rint((scenery.x - left) * k) - drawn.anchors[scenery.sprite, 0] * times
        y0 = np.rint((scenery.y - scenery.lift - top) * k)
        y0 -= drawn.anchors[scenery.sprite, 1] * times
        w, h = drawn.sizes[scenery.sprite, 0] * times, drawn.sizes[scenery.sprite, 1] * times
        span = CHUNK * k
        overlapping = (x0 < span) & (x0 + w > 0) & (y0 < span) & (y0 + h > 0)
        for i in np.flatnonzero(overlapping & wanted).tolist():
            pixels = drawn.premultiplied[int(scenery.sprite[i])]
            if times > 1:
                pixels = pixels.repeat(times, axis=0).repeat(times, axis=1)
            x, y = int(x0[i]), int(y0[i])
            if seen is not None and scenery.behind_peaks[i]:
                lift = float(scenery.lift[i])
                foot = None if scenery.flat[i] else float(scenery.y[i] - top) - lift
                hidden = bool(scenery.wild[i])
                pixels = _through_mist(pixels, (x, y), (seen, blow, k), lift, foot, hidden)
            _blend(canvas, pixels, x, y)

    def through_mist(self, px: float, py: float) -> tuple[float, float] | None:
        """The plane point under the foot of what stands behind peaks and shows through the
        raised ground in front of it as through mist (_through_mist) at an art pixel, the
        nearest such one; None where nothing does, so a click there reaches what the mist
        shows."""
        scenery, sheet = self.scenery, self.sheet
        if not scenery.behind_peaks.any():
            return None
        x, y = int(np.floor(px)), int(np.floor(py))
        sprite = scenery.sprite
        sizes = self.sheet_sizes
        # Whole pixels, as the pictures are drawn on, so a point taken for one over a picture is.
        left = np.rint(scenery.x - sheet.anchors[sprite, 0]).astype(np.int64)
        top = np.rint(scenery.y - scenery.lift - sheet.anchors[sprite, 1]).astype(np.int64)
        over = scenery.behind_peaks & ~scenery.wild
        over &= (left <= x) & (x < left + sizes[sprite, 0])
        over &= (top <= y) & (y < top + sizes[sprite, 1])
        if not over.any():
            return None
        ground_x, ground_y = self.elevation.ground_at(px, py)
        seen = float(self.projection.to_pixels(ground_x, ground_y)[1])
        for i in np.flatnonzero(over)[::-1].tolist():
            pixels = sheet.pixels[int(sprite[i])]
            if pixels[y - int(top[i]), x - int(left[i]), 3] < 0.5:
                continue
            if seen - float(scenery.y[i]) <= HIDDEN_BEYOND:
                return None
            foot_x, foot_y = self.projection.to_plane(float(scenery.x[i]), float(scenery.y[i]))
            return float(foot_x), float(foot_y)
        return None

    def station_at(self, px: float, py: float) -> Cell | None:
        """The station or added platform whose picture shows at an art pixel, however far past its
        cell it reaches; None where none does or another thing stands before it there."""
        scenery, sheet = self.scenery, self.sheet
        if self._station_items is None or self._station_items[0] is not scenery:
            self._station_items = (scenery, self._find_station_items())
        x, y = int(np.floor(px)), int(np.floor(py))
        left = np.rint(scenery.x - sheet.anchors[scenery.sprite, 0]).astype(np.int64)
        top = np.rint(scenery.y - scenery.lift - sheet.anchors[scenery.sprite, 1]).astype(np.int64)
        sizes = self.sheet_sizes[scenery.sprite]
        over = (left <= x) & (x < left + sizes[:, 0]) & (top <= y) & (y < top + sizes[:, 1])
        stations = self._station_items[1]
        for i in np.flatnonzero(over)[::-1].tolist():
            pixels = sheet.pixels[int(scenery.sprite[i])]
            if pixels[y - int(top[i]), x - int(left[i]), 3] >= 0.5:
                return stations.get(i)
        return None

    def _find_station_items(self) -> dict[int, Cell]:
        """Which of the scenery is a picture of a station or added platform, and which one's."""
        scenery = self.scenery
        found = {}
        for cell, (x, y), sprites in station_pieces(
            self.constructions, self.projection, self.sheet, self.station_levels
        ):
            here = (abs(scenery.x - x) < 1) & (abs(scenery.y - y) < 1)
            here &= np.isin(scenery.sprite, sprites)
            found.update(dict.fromkeys(np.flatnonzero(here).tolist(), cell))
        return found

    @property
    def sheet_sizes(self) -> npt.NDArray[np.int64]:
        """Width and height of each sprite of its sheet."""
        sizes = self.__dict__.get("_sizes")
        if sizes is None:
            sizes = self.__dict__["_sizes"] = self.sheet.sizes
        return sizes

    def planned_track(
        self,
        pieces: list[Track],
        left: int,
        top: int,
        width: int,
        height: int,
        resolution: int,
        turns: Mapping[Cell, tuple[int, int]] | None = None,
    ) -> FloatArray:
        """Track not laid yet, over `width` by `height` art pixels from (`left`, `top`), drawn
        as laid track would be, with the stations it turns (TrackArt.planning): paved where town
        roads will cross it, lifted with the ground and hidden behind raised ground in front of
        it."""
        art = self.track.planning(pieces, turns)
        cells = {piece.cell for piece in pieces}
        cells |= {
            self.tile_map.grid.track_exit(piece.cell, point)[0]
            for piece in pieces
            for point in piece.ends
        }
        exits = Exits.of(art, cells)
        art.paved = Crossings.of(exits, self.ground.road_table, self.ground.streets).paved
        raised = self.elevation.area(left, top, width, height + MOST_LIFT)
        if raised is None:
            return art.layer(pieces, left, top, width, height, resolution, stations=False)
        k = resolution
        seen = raycast(raised.lift, height, width).repeat(k, axis=0).repeat(k, axis=1)
        track, lift = art.lifted(pieces, left, top, width, height, k, stations=False)
        track[..., 3] *= seen <= lift + HIDDEN_BEYOND
        return track


@dataclass(frozen=True)
class _Sprites:
    """A sheet's sprites as the renderer uses them: each one's pixels, premultiplied too, its
    width and height, and its anchor."""

    pixels: Sequence[npt.NDArray[np.float32]]
    premultiplied: Sequence[npt.NDArray[np.float32]]
    sizes: IntArray
    anchors: IntArray

    @classmethod
    def of(cls, sheet: SpriteSheet) -> Self:
        premultiplied = [_premultiplied(p) for p in sheet.pixels]
        return cls(sheet.pixels, premultiplied, sheet.sizes, sheet.anchors)

    @classmethod
    def of_bytes(cls, sheet: ByteSheet) -> Self:
        return cls(
            _Unpacked(sheet.pixels, False),
            _Unpacked(sheet.pixels, True),
            sheet.sizes,
            sheet.anchors,
        )


def _premultiplied(pixels: npt.NDArray[np.float32]) -> npt.NDArray[np.float32]:
    return np.concatenate([pixels[..., :3] * pixels[..., 3:], pixels[..., 3:]], axis=-1)


class _Unpacked(Sequence[npt.NDArray[np.float32]]):
    """Sprites kept as RGBA bytes, each made RGBA from 0 to 1, premultiplied or not, the first
    time it is asked for and kept from then on. A copy of the world sent elsewhere carries only
    the bytes."""

    def __init__(self, pixels: list[npt.NDArray[np.uint8]], premultiply: bool) -> None:
        self._bytes = pixels
        self._premultiply = premultiply
        self._made: dict[int, npt.NDArray[np.float32]] = {}

    def __len__(self) -> int:
        return len(self._bytes)

    @overload
    def __getitem__(self, index: int) -> npt.NDArray[np.float32]: ...

    @overload
    def __getitem__(self, index: slice) -> Sequence[npt.NDArray[np.float32]]: ...

    def __getitem__(
        self, index: int | slice
    ) -> npt.NDArray[np.float32] | Sequence[npt.NDArray[np.float32]]:
        if isinstance(index, slice):
            return [self[i] for i in range(len(self))[index]]
        made = self._made.get(index)
        if made is None:
            made = self._bytes[index].astype(np.float32) / 255
            if self._premultiply:
                made = _premultiplied(made)
            self._made[index] = made
        return made

    def __getstate__(self) -> dict[str, object]:
        return {"_bytes": self._bytes, "_premultiply": self._premultiply, "_made": {}}


# Sprites of what fells the woods round it and stands on their trodden floor.
FELLED = ("logging_camp",)


def _yard_of(name: str) -> str:
    """What ground the ground shader lays round the building a sprite shows
    (railroads.ui.pixel.ground.YARD_COLOURS): only the trodden floor of the woods a logging camp
    fells. Every other building lays its own ground in its sprite, on the map's own grass."""
    return "felled" if name in FELLED else ""


def _through_mist(
    sprite: npt.NDArray[np.float32],
    corner: tuple[int, int],
    ground: tuple[FloatArray, int, int],
    lift: float,
    foot: float | None,
    hidden: bool = False,
) -> npt.NDArray[np.float32]:
    """A premultiplied RGBA sprite on ground lifted `lift` art pixels, with its top-left corner
    at `corner` in a chunk's picture `k` pixels to an art pixel, misted (MIST), or clear if it is
    `hidden` there as trees and rocks are, where raised ground stands in front of it, the ground
    shown lying `seen` art pixels further down the map in each pixel of a picture `blow` times
    coarser (`ground`: seen, blow and k). A sprite lying flat is behind that ground where it lies
    more than HIDDEN_BEYOND further down than the sprite is lifted; one standing on its `foot`,
    the row of the chunk its anchor shows at, in art pixels, is behind it above its foot where it
    lies more than HIDDEN_BEYOND further down the map than its foot, and below it lies flat, as
    what reaches in front of its foot lies on the ground there."""
    seen, blow, k = ground
    x, y = corner
    h, w = sprite.shape[:2]
    rows = np.arange(y, y + h) // blow
    down = np.clip(rows, 0, seen.shape[0] - 1)
    across = np.clip(np.arange(x, x + w) // blow, 0, seen.shape[1] - 1)
    reach = np.full(h, lift + HIDDEN_BEYOND)
    if foot is not None:
        reach += np.maximum(foot - rows * blow / k, 0.0)
    behind = seen[down[:, None], across[None, :]] > reach[:, None]
    if not behind.any():
        return sprite
    if hidden:
        return np.where(behind[..., None], np.float32(0), sprite)
    mist = np.array([*(np.array(MIST) / 255 * MIST_SHARE), 0.0], dtype=np.float32)
    keep = np.array([1 - MIST_SHARE] * 3 + [1.0], dtype=np.float32)
    misted = (sprite * keep + mist * sprite[..., 3:]) * MIST_SHOWS
    return np.where(behind[..., None], misted, sprite).astype(np.float32)


def _blend(canvas: FloatArray, sprite: npt.NDArray[np.float32], x: int, y: int) -> None:
    """Lays a premultiplied RGBA sprite over the canvas with its top-left corner at (x, y)."""
    h, w = sprite.shape[:2]
    cx0, cy0 = max(x, 0), max(y, 0)
    cx1, cy1 = min(x + w, canvas.shape[1]), min(y + h, canvas.shape[0])
    if cx0 >= cx1 or cy0 >= cy1:
        return
    part = sprite[cy0 - y : cy1 - y, cx0 - x : cx1 - x]
    under = canvas[cy0:cy1, cx0:cx1]
    under *= 1 - part[..., 3:]
    under += part


def _blown_up(rgb: FloatArray, alpha: FloatArray, k: int) -> FloatArray:
    """RGB and its alpha as one RGBA picture, each pixel blown up to `k` by `k`."""
    picture = np.concatenate([rgb, alpha[..., None]], axis=-1)
    return picture if k == 1 else picture.repeat(k, axis=0).repeat(k, axis=1)


def _ground_blown_up(
    rgb: FloatArray, alpha: FloatArray, k: int, left: int, top: int, texture: bool = True
) -> FloatArray:
    """The ground's RGB and alpha as one RGBA picture `k` pixels for every art pixel from
    (`left`, `top`): blown up to squares at 1, otherwise blended between its pixels and, with
    `texture`, laid with the ground's texture (railroads.ui.pixel.ground_texture), as the ground
    shader draws. Raised ground is laid with it only once it is raised, so climbing slopes don't
    stretch it into streaks."""
    if k == 1:
        return _blown_up(rgb, alpha, k)
    picture = _smoothly_blown_up(rgb, alpha, k)
    if texture:
        textured(picture, left, top, k, bare=True)
    return picture


def _smoothly_blown_up(rgb: FloatArray, alpha: FloatArray, k: int) -> FloatArray:
    """RGB and its alpha as one RGBA picture `k` times as big each way, blended between the
    middles of its pixels instead of each blown up to a square: the ground up close."""
    picture = np.concatenate([rgb, alpha[..., None]], axis=-1)
    for axis in (0, 1):
        n = picture.shape[axis]
        at = np.clip((np.arange(n * k) + 0.5) / k - 0.5, 0, n - 1)
        low = np.floor(at).astype(np.intp)
        high = np.minimum(low + 1, n - 1)
        share = (at - low).reshape([-1 if a == axis else 1 for a in range(3)])
        picture = (
            np.take(picture, low, axis=axis) * (1 - share)
            + np.take(picture, high, axis=axis) * share
        )
    return picture


def _finished(canvas: FloatArray) -> Rgba:
    """A premultiplied RGBA picture from 0 to 1 as RGBA bytes, its colours no longer multiplied
    by its alpha; the picture itself is used up working them out."""
    canvas[..., :3] /= np.maximum(canvas[..., 3:], 1e-6)
    np.clip(canvas, 0, 1, out=canvas)
    canvas *= 255
    np.rint(canvas, out=canvas)
    return np.ascontiguousarray(canvas.astype(np.uint8))


def _drawn_box(layer: FloatArray) -> tuple[slice, slice] | None:
    """The smallest box holding every pixel of an RGBA layer that isn't clear; None if all are,
    so blending the layer can skip the rest, which it would leave as it is."""
    drawn = layer[..., 3] != 0
    rows = np.flatnonzero(drawn.any(axis=1))
    if not len(rows):
        return None
    cols = np.flatnonzero(drawn.any(axis=0))
    return slice(rows[0], rows[-1] + 1), slice(cols[0], cols[-1] + 1)
