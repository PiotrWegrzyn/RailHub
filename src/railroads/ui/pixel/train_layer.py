"""Shows trains as pixel art over the pixel map: each engine, tender and car drawn from the train
sprite sheet (railroads.ui.pixel.trains), turned to the track, lined up on the map's own art
pixels and lifted with the ground where hills and mountains rise, with puffs of smoke from the
chimney, and out of sight in tunnels. On double track each train rides the track on its right, as the track art draws it, so
trains going opposite ways pass on different tracks."""

import bisect
import itertools
import math
import pickle
import time
import zlib
from collections import OrderedDict
from collections.abc import Container, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

import numpy as np
import numpy.typing as npt
from imgui_bundle import hello_imgui, imgui
from PIL import Image

from railroads.sim import trains as sim_trains
from railroads.sim.constructions import Track, TrackWidth
from railroads.sim.goods import Good
from railroads.sim.grids import Cell
from railroads.sim.railway import Railway
from railroads.sim.signals import blocks_of, leaving
from railroads.sim.track_rules import TrackBed
from railroads.sim.trains import IN_SHED, Car, Engine, Point, Train
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT, IsoCamera, Vec2
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.models import HEIGHT_PER_WIDTH
from railroads.ui.pixel.projection import RGB, Path
from railroads.ui.pixel.relief import MOST_LIFT
from railroads.ui.pixel.track_art import (
    BRIDGE_RISE,
    GUIDEWAY_GROOVE,
    GUIDEWAY_LIFT,
    BridgeCover,
    GuidewayCover,
    TrackArt,
)
from railroads.ui.pixel.train_scale import COUPLING, SCALE
from railroads.ui.pixel.trains import (
    DETAIL,
    ENGINES,
    HEADINGS,
    FinePainter,
    GrownTrainSprites,
    Look,
    TrainSprites,
    coach_look,
    engine_look,
    fine_pictures,
    page_of,
    turned,
)
from railroads.ui.pixel.wagons import PLANE_PARTS, SECTION_GOODS, SECTION_HALF, car_half

type Pixels = npt.NDArray[np.uint8]
from railroads.ui.pixel.web_painter import page_workers
from railroads.ui.pixel.world import PixelWorld

# Coal smoke leaves the chimney dark and thins out paler as it drifts back.
SMOKE = (0.22, 0.21, 0.21)
THIN_SMOKE = (0.6, 0.6, 0.62)
# The biggest texture made for trains on each side: many graphics cards and browsers take no
# bigger, and draw a bigger one black.
MAX_TEXTURE = 4096
# How wide a page of one look's pictures is at the least, in sheet pixels, how many bytes the
# pages, of every zoom shown, may take before those not drawn lately are let go, and how long a
# frame may spend drawing pages: a look whose page is not drawn yet shows from the sheet meanwhile.
PAGE_WIDTH = 256
PAGES_BUDGET = 128 * 1024 * 1024
PAGES_TIME = 0.006
# How long a train takes to come into sight once the pictures of all its parts are ready.
TRAIN_FADE = 0.5
# How wide the strips are that each part's picture is cut into down the screen, so a train on
# the nearer of two tracks side by side is drawn over the other all along (_strips): in cells
# across the screen, and the narrowest in pixels; and how many times as steeply up or down the
# screen as across it a part may run and still be cut.
STRIP = 0.1
STRIP_PIXELS = 16.0
STEEPEST_CUT = 2.0
# How far either side of a part's middle, in cells, the ground's height is looked at to tilt the
# part's picture to the slope it stands on, and how far either side of a point on a piece of
# track, as a share of the piece, the track's height over the ground is to find how it climbs.
TILT_REACH = 0.05
CLIMB_STEP = 0.01
# How big the engine of a train standing in an engine shed's stall is drawn, as a share of its size
# on the line: drawn at the houses' scale it fits its stall (railroads.sim.sheds) as it is.
MINI = 1.0
# How far round the way out of a stall's door the front of an engine standing in it shows, in
# cells: the rest is inside, cut away.
NOSE_ROUND = 0.025
PUFFS = 5
# The radius in points of the biggest puff below which smoke is left out: zoomed far out, where
# it would be a faint smudge under a pixel across.
SMALLEST_SMOKE = 0.5
# How many pieces' centre lines trains are placed on are kept at once (Lanes._curve_at).
CURVES_KEPT = 4096
# The most trains whose parts' places on their track are kept while they stand.
SHIFTS_KEPT = 4096
# How far up the screen, in art pixels, the ground under a guideway may lie above the ground
# under a part of a train for the guideway to stand in front of it: as far as the tracks of
# double track lie apart. And how many guideway pieces' beams are kept drawn at once.
COVER_SLACK = 2.0
COVERS_KEPT = 512


# A look drawn one way round: its RGBA pixels and its anchor on them.
type DrawnLook = tuple[Pixels, tuple[int, int]]


class Texture(Protocol):
    def texture_id(self) -> int: ...


class TrainLayer:
    def __init__(self, world: PixelWorld, trains: Iterable[Train] = ()) -> None:
        """A layer drawing trains on `world`, with the looks of `trains` drawn up front and the
        others drawn as they are wanted or as frames have time to spare."""
        self.world = world
        matrix = world.projection.matrix.ravel()
        self._matrix = tuple(float(v) for v in matrix)
        looks = (look for train in trains for look, _ in self._parts(train))
        self.sprites = GrownTrainSprites(self._matrix, looks)
        # The sheet's texture, its size and the looks on it.
        self._sheet: Texture | None = None
        self._sheet_shape = (0, 0)
        self._sheet_looks: set[object] = set()
        self._paging_until = 0.0
        # Each look's pages by how many times as fine as the sheet they are drawn, kept for every
        # zoom shown, so coming back to a zoom shows them at once.
        self._pages: OrderedDict[tuple[object, int], _Page] = OrderedDict()
        # Pages asked of the page's workers and not yet taken, and pages drawn here instead as
        # a worker could not draw them.
        self._asked: set[tuple[object, int]] = set()
        self._local: set[tuple[object, int]] = set()
        # The look a worker is drawing for the sheet before it is wanted.
        self._ahead: object | None = None
        # Pages being drawn a few pictures a frame: each look's painter and pictures so far.
        self._painting: dict[tuple[object, int], tuple[FinePainter, list[Sprite]]] = {}
        self.lanes = Lanes(world.track)
        # Where maglevs ride: on the guideways' own tracks, not the rails under them.
        self.guided_lanes = Lanes(world.track.guideways())
        # Where each train's parts were last moved to ride their track, while it stands.
        self._shifts: dict[
            int, tuple[list[Point], float, int, dict[Cell | None, int], dict[float, Point]]
        ] = {}
        # When each train, by name, first had the pictures of all its parts, to come into sight.
        self._appeared: dict[str, float] = {}
        # The pieces of maglev guideway by cell, for the railway version they were found for,
        # and their beams as drawn at each zoom.
        self._guideways_kept: tuple[int, dict[Cell, list[Track]]] = (-1, {})
        self._covers: dict[tuple[Track, float, int], GuidewayCover] = {}
        # The flyovers by cell, for the railway version they were found for, and what of each
        # stands over the ground as drawn at each zoom.
        self._flyovers_kept: tuple[int, dict[Cell, list[Track]]] = (-1, {})
        self._decks: dict[tuple[Track, float, int], BridgeCover] = {}
        # Where each train's parts were last placed on the map, while it stands.
        self._places: dict[
            int, tuple[list[Point], float, int, dict[float, tuple[Point, Point] | None]]
        ] = {}

    def draw(
        self, draw_list: imgui.ImDrawList, railway: Railway, camera: IsoCamera, center: Vec2
    ) -> None:
        projection = self.world.projection
        scale = camera.pixel_scale or camera.cell_width / PIXEL_CELL_WIDTH
        density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
        camera_pixel = projection.to_pixels(camera.center_x, camera.center_y)
        origin = (
            round(center[0] - float(camera_pixel[0]) * scale),
            round(center[1] - float(camera_pixel[1]) * scale),
        )
        factor = self._blown_up_by(int(scale * density))
        per_pixel = scale / DETAIL
        snap = DETAIL * factor
        now = time.perf_counter()
        self._paging_until = now + PAGES_TIME
        in_sight = [
            train
            for train in self._in_sight(railway, origin, scale)
            if self._pictured(train, factor, now)
        ]
        seen = []
        for train in in_sight:
            if train.shed == IN_SHED:
                stalled = _in_stall(train)
                if stalled is not None:
                    nose = self._nose(train.path[-2:], origin, scale)
                    look = engine_look(train.engine, train.name)
                    seen.append((train, 0.0, look, stalled, MINI, nose))
                continue
            for look, back in self._parts(train):
                placed = self._placed(railway, train, back)
                if placed is not None and not _in_shed(railway, train, placed[0]):
                    seen.append((train, back, look, placed, 1.0, None))
        hidden = self.world.underground_all(
            [part[3][0][0] for part in seen], [part[3][0][1] for part in seen]
        )
        four_lanes = {
            guided: blocks_of(railway.constructions, guided).lane_cells for guided in (False, True)
        }
        found = []
        # Each train's lanes, found once for all its parts.
        lanes_of: dict[int, dict[Cell | None, int]] = {}
        version = railway.constructions.railway_version
        for (train, back, look, placed, size, nose), under in zip(seen, hidden, strict=True):
            if not under:
                guided = sim_trains.ENGINES[train.engine].maglev
                lanes = lanes_of.get(id(train))
                if lanes is None:
                    lanes = lanes_of[id(train)] = self._lanes(train).of(train, four_lanes[guided])
                shift = self._shift(train, back, lanes, version)
                alpha = min(1.0, (now - self._appeared[train.name]) / TRAIN_FADE)
                # How far up the picture the part rides over the ground: on a bridge or the
                # track climbing to one, and a maglev on its guideway.
                on = None if nose is not None else _on_track(train, back)
                rise, slope = (0.0, 0.0) if on is None else self._lanes(train).climb(*on)
                rise += GUIDEWAY_LIFT if guided else 0.0
                ends = None if nose is not None else _ends(placed, slope)
                found.append(
                    (placed, shift, look, size, nose, rise, alpha, guided, id(train), ends)
                )
        parts = []
        if found:
            ends = [part[-1] for part in found]
            points = [placed[0] for placed, *_ in found] + [
                point for end in ends if end is not None for point in end[:2]
            ]
            xs = np.array([point[0] for point in points])
            ys = np.array([point[1] for point in points])
            ax, ay = projection.to_pixels(xs, ys)
            lifts = self.world.elevation.lift(xs, ys)
            count = len(found)
            tilts = _tilts(ends, ax[count:], ay[count:], lifts[count:])
            fronts = _fronts(self.world, ax[:count], ay[:count])
            ay = ay[:count] - lifts[:count]
            for k, part in enumerate(found):
                placed, shift, look, size, nose, rise, alpha, guided, owner, _ = part
                (dx, dy) = placed[1]
                sx = origin[0] + round((float(ax[k]) + shift[0]) * snap) * scale / snap
                sy = origin[1] + round((float(ay[k]) + shift[1] - rise) * snap) * scale / snap
                order = (guided, rise >= BRIDGE_RISE / 2, sy + rise * scale, rise)
                heading = math.atan2(dy, dx)
                front = None
                if fronts[k] is not None:
                    # Screen rows the ground in front of the part reaches up to, from its own.
                    ground = origin[1] + (float(ay[k] + lifts[k]) + shift[1]) * scale
                    front = (ground, fronts[k] * scale)
                way = projection.matrix @ (dx, dy)
                slant = None if nose is not None else _slant(way, tilts[k])
                head = (order, sy, sx, look, heading, size, nose, alpha, tilts[k], placed[0])
                parts.append((*head, front, slant, owner))
        # Back to front by where each part stands over the ground, trains on the ground first,
        # then the flyovers drawn again over those passing under them, then trains on bridges;
        # maglevs last, over the guideways drawn again over the trains passing under them; each
        # picture cut into strips down the screen, drawn in turn as _strips orders them.
        parts.sort(key=lambda part: part[0])
        wanted = {part[3] for part in parts}
        for look in wanted:
            self.sprites.draw(look)
        drawn: set[tuple[object, int]] = set()
        sheet: Texture | None = None
        refs: dict[int, imgui.ImTextureRef] = {}
        opaque = imgui.color_convert_float4_to_u32(imgui.ImVec4(1.0, 1.0, 1.0, 1.0))
        pictures: list[_Picture] = []
        for part in parts:
            order, sy, sx, look, heading, size, nose, alpha, tilt, point, front, slant, owner = part
            page, fine = (None, factor) if factor == 1 else self._page_or_nearest(look, factor)
            if page is None:
                px, py, w, h, anchor_x, anchor_y = self.sprites.place(look, heading)
                if sheet is None:
                    sheet = self._whole_sheet(wanted)
                texture, (width, height), per = sheet, self._sheet_shape, per_pixel
            else:
                px, py, w, h, anchor_x, anchor_y = page.spots[turned(heading)]
                texture, (width, height), per = page.texture, page.size, per_pixel / fine
                drawn.add((look, fine))
            texture_id = texture.texture_id()
            ref = refs.get(texture_id)
            if ref is None:
                ref = refs[texture_id] = imgui.ImTextureRef(texture_id)
            per *= size
            left = sx - anchor_x * per
            top = sy - anchor_y * per
            right, bottom = left + w * per, top + h * per
            hidden_below = _hidden_below(front, sy, bottom, scale)
            if hidden_below is not None and hidden_below <= top:
                continue
            clips = () if nose is None else (nose,)
            if hidden_below is not None:
                clips += (((-1e9, -1e9), (1e9, hidden_below)),)
            color = (
                opaque
                if alpha >= 1.0
                else imgui.color_convert_float4_to_u32(imgui.ImVec4(1.0, 1.0, 1.0, alpha))
            )
            uv = (px / width, py / height, (px + w) / width, (py + h) / height)
            box = (left, top, right, bottom)
            pictures.append(
                _Picture(order, ref, box, uv, color, (sx, sy), tilt, clips, slant, owner, point)
            )
        # The ground and trains on the ground drawn so far, for the guideways over them.
        under: list[tuple[tuple[float, float, float, float], float, Point]] = []
        boxed: set[int] = set()
        covered = bridged = False
        per_cell = float(np.abs(projection.matrix).sum(axis=0).max()) * scale
        for picture, across in _strips(pictures, max(STRIP_PIXELS, STRIP * per_cell)):
            order = picture.order
            if (order[0] or order[1]) and not bridged:
                bridged = True
                self._bridge(draw_list, railway, under, origin, scale, density)
            if order[0] and not covered:
                covered = True
                self._cover(draw_list, railway, under, origin, scale, density)
            picture.draw(draw_list, across)
            if not order[0] and order[3] < GUIDEWAY_LIFT and id(picture) not in boxed:
                boxed.add(id(picture))
                under.append((picture.on_screen(), order[2], picture.point))
        if not bridged:
            self._bridge(draw_list, railway, under, origin, scale, density)
        if not covered:
            self._cover(draw_list, railway, under, origin, scale, density)
        self._let_go(drawn)
        self._smoke(draw_list, railway, in_sight, origin, scale, lanes_of)
        self._draw_ahead()

    def _draw_ahead(self) -> None:
        """Draws the next look of the sheet before it is wanted, or where the page has workers has
        one draw it, as an engine's model takes several frames' time to build."""
        workers = page_workers()
        if workers is None or len(workers.dead) == workers.page.count:
            self.sprites.draw_ahead(self._paging_until)
            return
        if self._ahead is not None:
            if ("sheet", self._ahead) not in workers.pages:
                return
            look, self._ahead = self._ahead, None
            page = workers.pages.pop(("sheet", look))
            if page is not None and not self.sprites.has(look):
                pixels, spots = page
                places = [spots[index] for index in range(HEADINGS)]
                self.sprites.put(
                    look,
                    ((pixels[y : y + h, x : x + w], (ax, ay)) for x, y, w, h, ax, ay in places),
                )
            return
        if workers.ready and (look := self.sprites.next_ahead()) is not None:
            asked = pickle.dumps((self._matrix, look, 0, 0), protocol=pickle.HIGHEST_PROTOCOL)
            if workers.ask_page(("sheet", look), asked):
                self._ahead = look

    def _cover(
        self,
        draw_list: imgui.ImDrawList,
        railway: Railway,
        under: list[tuple[tuple[float, float, float, float], float, Point]],
        origin: tuple[int, int],
        scale: float,
        density: int,
    ) -> None:
        """Draws again the maglev guideways standing in front of the parts of trains drawn so
        far, each part's `box` on the screen, how far down the screen the ground under it lies
        and where on the map it is: over the rails under a guideway, or crossing under it, the
        beams hide a train as they hide the rails, and only maglevs ride over them. A guideway
        further up the map than the part stands behind it; of its piers, the legs standing
        further down the map than the part stand in front of it, the others behind."""
        guideways = self._guideways(railway)
        if not under or not guideways:
            return
        grid = self.lanes.track.tile_map.grid
        behind = COVER_SLACK * scale
        ox, oy = origin
        for (left, top, right, bottom), ground, (x, y) in under:
            row, col = grid.cell_at(x, y)
            cell = (int(row), int(col))
            for near in (cell, *grid.neighbours(*cell)):
                for piece in guideways.get(near, ()):
                    cover = self._covering(piece, scale, density)
                    across = (left - ox, right - ox)
                    beams = in_front(cover.ground, across, ground - oy, behind)
                    legs = legs_in_front(cover.legs, across, ground - oy)
                    if not beams and not legs:
                        continue
                    draw_list.push_clip_rect((left, top), (right, bottom), True)
                    _draw_strips(draw_list, legs, origin)
                    if beams:
                        _draw_cover(draw_list, cover, origin)
                    draw_list.pop_clip_rect()

    def _bridge(
        self,
        draw_list: imgui.ImDrawList,
        railway: Railway,
        under: list[tuple[tuple[float, float, float, float], float, Point]],
        origin: tuple[int, int],
        scale: float,
        density: int,
    ) -> None:
        """Draws again what of each flyover stands over the parts of trains drawn so far, each
        part's `box` on the screen, how far down the screen the ground under it lies and where on
        the map it is: a train passing under a flyover runs under its deck, as the track under it
        does. A flyover further up the map than the part stands behind it."""
        flyovers = self._flyovers(railway)
        if not under or not flyovers:
            return
        grid = self.lanes.track.tile_map.grid
        behind = COVER_SLACK * scale
        ox, oy = origin
        for (left, top, right, bottom), ground, (x, y) in under:
            row, col = grid.cell_at(x, y)
            cell = (int(row), int(col))
            for near in (cell, *grid.neighbours(*cell)):
                for piece in flyovers.get(near, ()):
                    cover = self._decked(piece, scale, density)
                    if not in_front(cover.ground, (left - ox, right - ox), ground - oy, behind):
                        continue
                    draw_list.push_clip_rect((left, top), (right, bottom), True)
                    _draw_deck(draw_list, cover, origin)
                    draw_list.pop_clip_rect()

    def _flyovers(self, railway: Railway) -> dict[Cell, list[Track]]:
        """The flyovers in each cell, worked out again only when the track changes."""
        constructions = railway.constructions
        version = constructions.railway_version
        if self._flyovers_kept[0] != version:
            found: dict[Cell, list[Track]] = {}
            for piece in constructions.track():
                if piece.bed == TrackBed.BRIDGE and constructions.is_flyover(piece):
                    found.setdefault(piece.cell, []).append(piece)
            self._flyovers_kept = (version, found)
            self._decks.clear()
        return self._flyovers_kept[1]

    def _decked(self, piece: Track, scale: float, density: int) -> BridgeCover:
        """What of a flyover stands over the ground at this zoom (TrackArt.bridge_cover), kept
        while the track is as it was."""
        key = (piece, scale, density)
        cover = self._decks.get(key)
        if cover is None:
            if len(self._decks) > COVERS_KEPT:
                self._decks.clear()
            cover = self._decks[key] = self.lanes.track.bridge_cover(piece, scale, density)
        return cover

    def _guideways(self, railway: Railway) -> dict[Cell, list[Track]]:
        """The pieces of maglev guideway in each cell, outside tunnels and stations, worked out
        again only when the track changes."""
        constructions = railway.constructions
        version = constructions.railway_version
        if self._guideways_kept[0] != version:
            found: dict[Cell, list[Track]] = {}
            for piece in constructions.track():
                if piece.maglev and piece.bed != TrackBed.TUNNEL:
                    found.setdefault(piece.cell, []).append(piece)
            self._guideways_kept = (version, found)
            self._covers.clear()
        return self._guideways_kept[1]

    def _covering(self, piece: Track, scale: float, density: int) -> GuidewayCover:
        """The piece's guideway as the map draws it at this zoom (TrackArt.guideway_cover), kept
        while the track is as it was."""
        key = (piece, scale, density)
        cover = self._covers.get(key)
        if cover is None:
            if len(self._covers) > COVERS_KEPT:
                self._covers.clear()
            cover = self._covers[key] = self.lanes.track.guideway_cover(piece, scale, density)
        return cover

    def _pictured(self, train: Train, factor: int, now: float) -> bool:
        """Whether every part of the train has its picture at this zoom, or at the nearest zoom
        drawn, never the coarse sheet blown up: a train first shows once they all do, coming
        into sight over TRAIN_FADE, so it is never seen changing its look. Asks for the
        pictures it lacks."""
        if train.name not in self._appeared:
            if factor > 1:
                pages = [self._page_or_nearest(look, factor)[0] for look, _ in self._parts(train)]
                if None in pages:
                    return False
            self._appeared[train.name] = now
        return True

    def pages_ready(self, trains: Iterable[Train], camera: IsoCamera) -> bool:
        """Whether every look of these trains has its page as fine as this zoom wants, asking
        for those it lacks (as many as the frame's PAGES_TIME allows on this thread), so trains
        can first show with the pictures they keep."""
        scale = camera.pixel_scale or camera.cell_width / PIXEL_CELL_WIDTH
        density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
        factor = self._blown_up_by(int(scale * density))
        if factor == 1:
            return True
        self._paging_until = time.perf_counter() + PAGES_TIME
        looks = {look for train in trains for look, _ in self._parts(train)}
        pages = [self._page(look, factor) for look in looks]
        return None not in pages

    def _nose(self, way: list[Point], origin: tuple[int, int], scale: float) -> tuple[Vec2, Vec2]:
        """The part of the screen the front of a train standing in an engine shed's stall shows
        in: round the way from the stall's door to its front, NOSE_ROUND cells either side, so
        the rest of its engine, inside the stall, is cut away."""
        projection = self.world.projection
        xs = np.array([point[0] for point in way])
        ys = np.array([point[1] for point in way])
        ax, ay = projection.to_pixels(xs, ys)
        ay = ay - self.world.elevation.lift(xs, ys)
        sx = origin[0] + ax * scale
        sy = origin[1] + ay * scale
        pad = NOSE_ROUND * PIXEL_CELL_WIDTH * scale
        return (
            (float(sx.min()) - pad, float(sy.min()) - pad - 2 * pad),
            (float(sx.max()) + pad, float(sy.max()) + pad),
        )

    def _placed(self, railway: Railway, train: Train, back: float) -> tuple[Point, Point] | None:
        """Where on the map a point of the train `back` cells behind its front is, and which way
        it faces there, on the track drawn there (Lanes.placed), behind its engine on the way it
        came by while it comes out of a stop (_on_track); None for a point still inside a stop.
        Kept while the train stands where it stood on the same path and the track is as it was,
        as _shift is."""
        if len(self._places) > SHIFTS_KEPT:
            self._places.clear()
        version = railway.constructions.railway_version
        kept = self._places.get(id(train))
        if (
            kept is None
            or kept[0] is not train.path
            or kept[1] != train.along
            or kept[2] != version
        ):
            kept = self._places[id(train)] = (train.path, train.along, version, {})
        places = kept[3]
        if back not in places:
            places[back] = self._place(railway, train, back)
        return places[back]

    def _lanes(self, train: Train) -> Lanes:
        """Where the train rides: a maglev on the guideways' own tracks, anything else on the
        rails."""
        return self.guided_lanes if sim_trains.ENGINES[train.engine].maglev else self.lanes

    def _place(self, railway: Railway, train: Train, back: float) -> tuple[Point, Point] | None:
        on = _on_track(train, back)
        if on is None:
            return None
        path, along = on
        if path is not train.path:
            return self._lanes(train).placed(path, along) or _point_on(path, along)
        placed = railway.position(train, back)
        if placed is None:
            return None
        return self._lanes(train).placed(train.path, along) or placed

    def _shift(
        self, train: Train, back: float, lanes: dict[Cell | None, int], version: int
    ) -> Point:
        """How far a part of the train `back` cells behind its front is moved to ride its track
        (Lanes.sideways), kept while the train stands where it stood on the same path and lanes
        and the track is as it was: many trains wait at stations and signals."""
        if len(self._shifts) > SHIFTS_KEPT:
            self._shifts.clear()
        kept = self._shifts.get(id(train))
        if (
            kept is None
            or kept[0] is not train.path
            or kept[1] != train.along
            or kept[2] != version
            or kept[3] != lanes
        ):
            kept = self._shifts[id(train)] = (train.path, train.along, version, dict(lanes), {})
        shifts = kept[4]
        shift = shifts.get(back)
        if shift is None:
            on = _on_track(train, back)
            shift = shifts[back] = (
                (0.0, 0.0) if on is None else self._lanes(train).sideways(*on, lanes)
            )
        return shift

    @staticmethod
    def _parts(
        train: Train, pulled: tuple[object, ...] | None = None
    ) -> list[tuple[object, float]]:
        """Each part of the train and how far its middle is behind the train's front, in cells:
        its engine in the look `pulled`, or else in its train's own (engine_look), its tender, the
        further sections of an engine of several in its engine's look, each car of the generation
        it is built as, behind a maglev in the maglev's look, and last the second engine at its
        back if it has one, in its engine's look too. They reach back as far as the train is long
        (Train.length)."""
        model = ENGINES[train.engine]
        pulled = pulled or engine_look(train.engine, train.name)
        parts: list[tuple[object, float]] = [(pulled, model.half)]
        back = 2 * model.half
        if model.tender is not None:
            back += COUPLING + model.tender_half
            parts.append(((Look.TENDER, train.engine), back))
            back += model.tender_half
        for index, (_, half) in enumerate(model.sections):
            back += COUPLING + half
            parts.append(((Look.UNIT, *pulled[1:], index), back))
            back += half
        engine = sim_trains.ENGINES[train.engine]
        for index, car in enumerate(train.cars):
            turn = zlib.crc32(f"{train.name}/{index}".encode())
            look, half = _car_look(car, engine, pulled, turn)
            back += COUPLING + half
            parts.append((look, back))
            back += half
        if model.tail is not None:
            parts.append(((Look.TAIL, *pulled[1:]), back + COUPLING + model.tail_half))
        return [(look, middle * SCALE) for look, middle in parts]

    def _in_sight(self, railway: Railway, origin: tuple[int, int], scale: float) -> list[Train]:
        """The running trains whose front is close enough to the screen for some of the train
        to show: a train reaches at most its length, and the ground's lift, from its front."""
        fronts = []
        for train in railway.trains:
            placed = railway.position(train)
            if placed is not None:
                fronts.append((train, placed[0]))
        if not fronts:
            return []
        projection = self.world.projection
        ax, ay = projection.to_pixels(
            np.array([at[0] for _, at in fronts]), np.array([at[1] for _, at in fronts])
        )
        per_cell = float(np.abs(projection.matrix).sum(axis=0).max()) * scale
        size = imgui.get_io().display_size
        found = []
        for (train, _), x, y in zip(fronts, ax.tolist(), ay.tolist(), strict=True):
            reach = (train.length + 2) * per_cell + MOST_LIFT * scale
            sx, sy = origin[0] + x * scale, origin[1] + y * scale
            if -reach <= sx <= size.x + reach and -reach <= sy <= size.y + reach:
                found.append(train)
        return found

    def _smoke(
        self,
        draw_list: imgui.ImDrawList,
        railway: Railway,
        trains: list[Train],
        origin: tuple[int, int],
        scale: float,
        lanes_of: dict[int, dict[Cell | None, int]],
    ) -> None:
        """Puffs of smoke rising from each chimney and drifting back over its train. The ground
        under every chimney and where every puff lies in the picture are worked out for all the
        trains at once: on hills a lift takes nearly as long for one point as for many. None
        zoomed so far out that even the biggest puff has a radius under SMALLEST_SMOKE."""
        if (1.5 + 4.0) * SCALE * scale < SMALLEST_SMOKE:
            return
        chimneys = self._chimneys(railway, trains, lanes_of)
        if not chimneys:
            return
        projection = self.world.projection
        lifts = self.world.elevation.lift(
            np.array([chimney.x for chimney in chimneys]),
            np.array([chimney.y for chimney in chimneys]),
        )
        up = float(np.hypot(*projection.matrix[:, 0])) * HEIGHT_PER_WIDTH
        puffs = []
        for index, chimney in enumerate(chimneys):
            length = math.hypot(chimney.dx, chimney.dy) or 1.0
            ux, uy = chimney.dx / length, chimney.dy / length
            for k in range(PUFFS):
                age = (k + chimney.phase) / PUFFS
                px, py = chimney.x - ux * age * 0.5 * SCALE, chimney.y - uy * age * 0.5 * SCALE
                puffs.append((index, age, px, py))
        ax, ay = projection.to_pixels(
            np.array([puff[2] for puff in puffs]), np.array([puff[3] for puff in puffs])
        )
        index = np.array([puff[0] for puff in puffs])
        age = np.array([puff[1] for puff in puffs])
        shift_x = np.array([chimney.shift[0] for chimney in chimneys])[index]
        shift_y = np.array([chimney.shift[1] for chimney in chimneys])[index]
        height = np.array([chimney.height for chimney in chimneys])[index]
        bridged = np.array([chimney.rise for chimney in chimneys])[index]
        sx = origin[0] + (ax + shift_x) * scale
        rise = (height + age * 0.35 * SCALE) * up
        sy = origin[1] + (ay + shift_y - np.asarray(lifts)[index] - bridged - rise) * scale
        radius = (1.5 + age * 4.0) * SCALE * scale
        colours = _packed(
            [dark + (thin - dark) * age for dark, thin in zip(SMOKE, THIN_SMOKE, strict=True)]
            + [0.75 * (1 - age)]
        )
        for x, y, r, colour in zip(
            sx.tolist(), sy.tolist(), radius.tolist(), colours.tolist(), strict=True
        ):
            draw_list.add_circle_filled((x, y), r, colour)

    def _chimneys(
        self, railway: Railway, trains: list[Train], lanes_of: dict[int, dict[Cell | None, int]]
    ) -> list[_Chimney]:
        """Where each of these trains' chimney is on the map, for those that have one in the
        open, on the lanes found for each train this frame where they were (`lanes_of`)."""
        seen = []
        for train in trains:
            model = ENGINES[train.engine]
            if model.chimney is None:
                continue
            back = (model.half - model.chimney[0]) * SCALE
            placed = self._placed(railway, train, back)
            if placed is not None:
                seen.append((train, back, placed))
        hidden = self.world.underground_all(
            [placed[0][0] for *_, placed in seen], [placed[0][1] for *_, placed in seen]
        )
        four_lanes = blocks_of(railway.constructions).lane_cells
        chimneys = []
        for (train, back, ((x, y), (dx, dy))), under in zip(seen, hidden, strict=True):
            if under:
                continue
            model = ENGINES[train.engine]
            assert model.chimney is not None
            lanes = lanes_of.get(id(train))
            if lanes is None:
                lanes = lanes_of[id(train)] = self.lanes.of(train, four_lanes)
            shift = self._shift(train, back, lanes, railway.constructions.railway_version)
            phase = (train.along * 6.0) % 1.0
            rise = self.lanes.rise(train.path, train.along - back)
            chimneys.append(_Chimney(x, y, dx, dy, shift, model.chimney[1] * SCALE, phase, rise))
        return chimneys

    def _blown_up_by(self, device_scale: int) -> int:
        """How many times as fine as the sheet each way the pictures are drawn to show crisp at
        this many device pixels per art pixel: imgui samples every texture smoothly, so a
        texture must hold a texel for every device pixel. Pages for other zooms are kept."""
        return max(1, min(device_scale // DETAIL, MAX_TEXTURE // PAGE_WIDTH))

    def _page_or_nearest(self, look: object, factor: int) -> tuple[_Page | None, int]:
        """A look's page as fine as this zoom wants, or while it is drawn the page of the
        nearest zoom that has one, and how fine it is; None, with nothing drawn yet."""
        page = self._page(look, factor)
        if page is not None:
            return page, factor
        kept = [fine for kept_look, fine in self._pages if kept_look == look]
        if not kept:
            return None, factor
        fine = min(kept, key=lambda each: (abs(each - factor), -each))
        self._pages.move_to_end((look, fine))
        return self._pages[(look, fine)], fine

    def _whole_sheet(self, wanted: set[object]) -> Texture:
        """The sprite sheet at its own size, for zooms that need it no bigger, made again with
        every look drawn so far once it lacks one of those `wanted`."""
        if self._sheet is None or not wanted <= self._sheet_looks:
            image = np.ascontiguousarray(self.sprites.image[: self.sprites.height])
            self._sheet = hello_imgui.create_texture_gpu_from_rgba_data(image)
            self._sheet_shape = (image.shape[1], image.shape[0])
            self._sheet_looks = {look for look, _ in self.sprites.places}
        return self._sheet

    def _page(self, look: object, factor: int) -> _Page | None:
        """A texture of one look's pictures every way round, drawn `factor` times as fine as the
        sheet with their fine details, or None until it is drawn: a few pictures each frame,
        while the frame has not spent its PAGES_TIME. Only the looks on screen get one: the
        whole sheet that fine on a sharp screen is too big a texture for many graphics cards,
        which draw it black."""
        key = (look, factor)
        page = self._pages.get(key)
        if page is not None:
            self._pages.move_to_end(key)
            return page
        workers = page_workers()
        if key not in self._local and workers is not None and workers.ready:
            if key not in self._asked:
                asked = pickle.dumps(
                    (self._matrix, look, factor, PAGE_WIDTH * factor),
                    protocol=pickle.HIGHEST_PROTOCOL,
                )
                if workers.ask_page(key, asked):
                    self._asked.add(key)
                    return None
            elif key not in workers.pages:
                return None
            else:
                self._asked.discard(key)
                drawn = workers.pages.pop(key)
                if drawn is not None:
                    return self._made_page(key, *drawn)
                self._local.add(key)
        if time.perf_counter() > self._paging_until:
            return None
        if key not in self._painting:
            self._painting[key] = (FinePainter(self._matrix, look, factor), [])
        painter, pictures = self._painting[key]
        while len(pictures) < HEADINGS and time.perf_counter() <= self._paging_until:
            pictures.append(painter.picture(len(pictures)))
        if len(pictures) < HEADINGS:
            return None
        del self._painting[key]
        return self._made_page(key, *page_of(pictures, PAGE_WIDTH * factor))

    def _made_page(
        self,
        key: tuple[object, int],
        pixels: npt.NDArray[np.uint8],
        spots: dict[int, tuple[int, int, int, int, int, int]],
    ) -> _Page:
        """Keeps a page drawn here or in a worker, as a texture."""
        texture = hello_imgui.create_texture_gpu_from_rgba_data(np.ascontiguousarray(pixels))
        page = self._pages[key] = _Page(
            texture, (pixels.shape[1], pixels.shape[0]), spots, pixels.nbytes
        )
        return page

    def _let_go(self, drawn: set[tuple[object, int]]) -> None:
        """Lets go of the pages not drawn lately, of any zoom, while they take more than
        PAGES_BUDGET."""
        held = sum(page.bytes for page in self._pages.values())
        for key in list(self._pages):
            if held <= PAGES_BUDGET:
                break
            if key not in drawn:
                held -= self._pages.pop(key).bytes


def in_front(line: Path, across: tuple[float, float], ground: float, behind: float) -> bool:
    """Whether a guideway whose beams stand over `line` on the ground, as drawn on the screen,
    stands in front of a part of a train drawn `across` the screen between two points over
    ground `ground` down it: somewhere across the part, the ground under the guideway lies no
    more than `behind` further up the screen than the ground under the part. A guideway the
    part crosses under, or runs under, stands in front of it; one beside it further up the map
    stands behind it."""
    left, right = across
    return any(left <= x <= right and y >= ground - behind for x, y in line)


def legs_in_front(
    legs: Sequence[tuple[Path, RGB, float]], across: tuple[float, float], ground: float
) -> list[tuple[Path, RGB]]:
    """The legs of a guideway's piers (TrackArt.guideway_cover) standing in front of a part of a
    train drawn `across` the screen between two points over ground `ground` down it: those
    reaching across the part whose feet stand further down the screen than the ground under
    it, on the near side of the track it runs on."""
    left, right = across
    return [
        (shape, colour)
        for shape, colour, foot in legs
        if foot > ground and min(x for x, _ in shape) <= right and max(x for x, _ in shape) >= left
    ]


def _draw_cover(draw_list: imgui.ImDrawList, cover: GuidewayCover, origin: tuple[int, int]) -> None:
    """Draws a guideway's beams and crossheads (TrackArt.guideway_cover) from the screen's art
    origin `origin`, then the grooves along the beams."""
    ox, oy = origin
    _draw_strips(draw_list, cover.strips, origin)
    groove = _u32(GUIDEWAY_GROOVE)
    for line in cover.grooves:
        points = [imgui.ImVec2(x + ox, y + oy) for x, y in line]
        draw_list.add_polyline(points, groove, cover.groove_width, 0)


def _draw_strips(
    draw_list: imgui.ImDrawList, strips: Sequence[tuple[Path, RGB]], origin: tuple[int, int]
) -> None:
    """Draws strips, each its points down one side and back up the other, from the screen's art
    origin `origin`: each as the quads between its two sides, in its colour."""
    ox, oy = origin
    for strip, colour in strips:
        fill = _u32(colour)
        half = len(strip) // 2
        one, other = strip[:half], strip[half:][::-1]
        for k in range(half - 1):
            (ax, ay), (bx, by) = one[k], one[k + 1]
            (cx, cy), (dx, dy) = other[k + 1], other[k]
            draw_list.add_quad_filled(
                (ax + ox, ay + oy), (bx + ox, by + oy), (cx + ox, cy + oy), (dx + ox, dy + oy), fill
            )


def _draw_deck(draw_list: imgui.ImDrawList, cover: BridgeCover, origin: tuple[int, int]) -> None:
    """Draws what of a flyover stands over the ground (TrackArt.bridge_cover) from the screen's
    art origin `origin`: its shapes, then its lines."""
    ox, oy = origin
    for triangles, colour in cover.triangles:
        fill = _u32(colour)
        for k in range(0, len(triangles) - 2, 3):
            (ax, ay), (bx, by), (cx, cy) = triangles[k : k + 3]
            draw_list.add_triangle_filled(
                (ax + ox, ay + oy), (bx + ox, by + oy), (cx + ox, cy + oy), fill
            )
    for line, colour, width in cover.lines:
        points = [imgui.ImVec2(x + ox, y + oy) for x, y in line]
        draw_list.add_polyline(points, _u32(colour), width, 0)


def _u32(colour: tuple[int, int, int]) -> int:
    red, green, blue = colour
    return imgui.color_convert_float4_to_u32(imgui.ImVec4(red / 255, green / 255, blue / 255, 1.0))


def _packed(channels: list[npt.NDArray[np.float64]]) -> npt.NDArray[np.uint32]:
    """Red, green, blue and alpha from 0 to 1 packed as imgui packs a colour
    (ImGui::ColorConvertFloat4ToU32), for many colours at once: each channel as a float, clamped
    to 0 to 1, times 255 and rounded half up."""
    packed = np.zeros(channels[0].shape, dtype=np.uint32)
    for shift, channel in zip((0, 8, 16, 24), channels, strict=True):
        value = np.clip(channel.astype(np.float32), np.float32(0), np.float32(1))
        byte = (value * np.float32(255) + np.float32(0.5)).astype(np.uint32)
        packed |= byte << np.uint32(shift)
    return packed


@dataclass(frozen=True)
class _Page:
    """One look's pictures every way round on a texture of their own: the texture, its size,
    each picture's x, y, width, height and anchor on it, and its bytes."""

    texture: Texture
    size: tuple[int, int]
    spots: dict[int, tuple[int, int, int, int, int, int]]
    bytes: int


@dataclass(frozen=True, slots=True)
class _Chimney:
    """A train's chimney: where it is on the map, which way the train runs, how far across the
    picture the train is moved onto its track, how high the chimney stands in model cells, how
    far along its cycle the smoke is, and how many art pixels over the ground its track runs
    there, on a bridge."""

    x: float
    y: float
    dx: float
    dy: float
    shift: Point
    height: float
    phase: float
    rise: float = 0.0


@dataclass(frozen=True)
class _Stretch:
    """One stretch of a train's path, from the middle of a cell to an edge or back: how far into
    the path it starts and how long it is, the piece of track it runs along, whether it runs in
    to the middle, whether its edge is the piece's first end, how long each half of the piece is,
    """

    start: float
    length: float
    piece: Track | None
    inward: bool
    at_first: bool
    halves: tuple[float, float]


class Lanes:
    """Where on double track trains ride: each a little to the side of its path's centre line,
    on the track the track art draws there (TrackArt.riding_side)."""

    def __init__(self, track: TrackArt) -> None:
        self.track = track
        self._matrix: list[list[float]] = track.projection.matrix.tolist()
        self._paths: dict[int, tuple[list[Point], int, list[_Stretch], list[float]]] = {}
        # Each piece's centre line in the plane and how far along it each point lies, for the
        # railway version they were laid out for.
        self._curves: dict[Track, tuple[list[list[float]], list[float]]] = {}
        self._curves_version = -1
        self._held: dict[str, tuple[list[Point] | None, dict[Cell, int]]] = {}
        self._starts: dict[int, tuple[list[Point], Cell]] = {}

    def of(self, train: Train, four_lanes: Container[Cell]) -> dict[Cell | None, int]:
        """The track of quadruple track the train takes in each cell it holds (lanes_of), a
        cell keeping the one it was drawn on after quadruple track while the train holds it and
        after it lets go of it, along the same path, and the station it sets off from the one it
        stood on."""
        if len(self._held) > 1024:
            self._held.clear()
        path, kept = self._held.get(train.name, (None, {}))
        if path is not train.path:
            kept = {}
        lanes, sure = _held_lanes(train, four_lanes, kept)
        behind = {cell: lane for cell, lane in kept.items() if cell not in lanes}
        lanes |= behind
        sure |= behind
        if train.path:
            start = self._start_of(train.path)
            if start not in lanes:
                lanes[start] = sure[start] = kept.get(start, lanes[None])
        self._held[train.name] = (train.path, sure)
        return lanes

    def _start_of(self, path: list[Point]) -> Cell:
        """The cell a path starts in, kept for the path last asked about by each first point."""
        kept = self._starts.get(id(path))
        if kept is None or kept[0] is not path:
            if len(self._starts) > 1024:
                self._starts.clear()
            row, col = self.track.tile_map.grid.cell_at(*path[0])
            kept = self._starts[id(path)] = (path, (int(row), int(col)))
        return kept[1]

    def rise(self, path: list[Point], along: float) -> float:
        """How many art pixels over the ground the track a point `along` cells into the path
        lies on runs there (TrackArt.rise_at): on a bridge, or climbing to one, and on its bed
        (TrackArt.bed_at)."""
        found = self._on_piece(path, along)
        if found is None:
            return 0.0
        stretch, share, _, _ = found
        assert stretch.piece is not None
        return self.track.rise_at(stretch.piece, share) + self.track.bed_at(stretch.piece, share)

    def climb(self, path: list[Point], along: float) -> tuple[float, float]:
        """How many art pixels over the ground the track a point `along` cells into the path
        lies on runs there (rise), and how many more it runs for each cell further along the
        path: climbing to a bridge, or down from one; the bed under it lifts it evenly."""
        found = self._on_piece(path, along)
        if found is None:
            return 0.0, 0.0
        stretch, share, forward, _ = found
        assert stretch.piece is not None
        bed = self.track.bed_at(stretch.piece, share)
        rises = self.track.rise_ends(stretch.piece)
        if not rises.first and not rises.second:
            return bed, 0.0
        rise = rises.at(share) + bed
        low, high = max(0.0, share - CLIMB_STEP), min(1.0, share + CLIMB_STEP)
        per_share = (rises.at(high) - rises.at(low)) / (high - low)
        first, second = stretch.halves
        return rise, per_share / (first + second) * (1.0 if forward else -1.0)

    def placed(self, path: list[Point], along: float) -> tuple[Point, Point] | None:
        """Where on the map a point `along` cells into the path lies on the track drawn there,
        and which way it goes: on its piece's centre line, which turns round the middle of its
        cell in one curve from edge to edge, rather than on the path's straight stretches into
        the middle and out, so trains follow the curve the track is drawn in. None off any
        piece of track."""
        found = self._on_piece(path, along)
        if found is None:
            return None
        stretch, share, forward, _ = found
        assert stretch.piece is not None
        point, (dx, dy) = self._curve_at(stretch.piece, share)
        return point, (dx, dy) if forward else (-dx, -dy)

    def _on_piece(
        self, path: list[Point], along: float
    ) -> tuple[_Stretch, float, bool, int] | None:
        """The stretch of the path a point `along` cells into it lies on, how far along its
        piece of track it lies, as a share from the piece's first end to its second, whether
        the train goes from the first end to the second there, and which of the path's
        stretches it is; None off any piece."""
        stretches, starts = self._stretches(path)
        if not stretches:
            return None
        index = max(0, bisect.bisect_right(starts, along) - 1)
        stretch = stretches[index]
        if stretch.piece is None:
            return None
        t = min(1.0, max(0.0, (along - stretch.start) / (stretch.length or 1.0)))
        from_middle = (1 - t if stretch.inward else t) * stretch.length
        first, second = stretch.halves
        if stretch.at_first:
            return stretch, (first - from_middle) / (first + second), stretch.inward, index
        return stretch, (first + from_middle) / (first + second), not stretch.inward, index

    def _curve_at(self, piece: Track, share: float) -> tuple[Point, Point]:
        """The point `share` of the way along a piece's centre line (TrackArt.centre_of) from
        its first end, and the way the line runs there in the plane, in plain floats: many
        parts are placed each frame, each on one point."""
        version = self.track.constructions.railway_version
        if version != self._curves_version or len(self._curves) > CURVES_KEPT:
            self._curves.clear()
            self._curves_version = version
        kept = self._curves.get(piece)
        if kept is None:
            line = np.array(self.track.centre_of(piece), dtype=np.float64)
            steps = np.hypot(*np.diff(line, axis=0).T)
            lengths = np.concatenate([[0.0], np.cumsum(steps)])
            kept = self._curves[piece] = (line.tolist(), lengths.tolist())
        points, lengths = kept
        at = min(1.0, max(0.0, share)) * lengths[-1]
        index = min(bisect.bisect_right(lengths, at) - 1, len(points) - 2)
        index = max(index, 0)
        (ax, ay), (bx, by) = points[index], points[index + 1]
        span = lengths[index + 1] - lengths[index]
        t = (at - lengths[index]) / span if span else 0.0
        return (ax + (bx - ax) * t, ay + (by - ay) * t), (bx - ax, by - ay)

    def sideways(
        self, path: list[Point], along: float, lanes: Mapping[Cell | None, int] | None = None
    ) -> Point:
        """How far across the picture, in art pixels, a train `along` cells into its path is
        moved off the path's centre line to ride the track drawn there: square to the way the
        track runs across the ground, which the picture squashes by TILT, turning with it round
        its curve."""
        found = self._on_piece(path, along)
        if found is None:
            return 0.0, 0.0
        stretch, share, forward, index = found
        stretches, _ = self._stretches(path)
        lanes = lanes or {}
        piece = stretch.piece
        assert piece is not None
        lane = _lane_at(stretches, index, lanes)
        side = self.track.riding_side(piece, share, forward, lane)
        choices = self.track.riding_choices(piece, share, forward, lane)
        if choices is not None and len(choices[1]) > 1:
            met = self._met_side(stretches, index, choices[0], lanes)
            if met is not None:
                side = min(choices[1], key=lambda choice: abs(choice[1] - met))[0]
        elif piece.width == TrackWidth.QUADRUPLE:
            first, second = (
                self._end_lane(stretches, index, end, forward, lane, lanes) for end in piece.ends
            )
            if first != lane or second != lane:
                side = (1 - share) * self.track.riding_side(
                    piece, share, forward, first
                ) + share * self.track.riding_side(piece, share, forward, second)
        if side == 0.0:
            return 0.0, 0.0
        _, (tx, ty) = self._curve_at(piece, share)
        if not forward:
            tx, ty = -tx, -ty
        (a, b), (c, d) = self._matrix
        dx, dy = a * tx + b * ty, c * tx + d * ty
        across = math.hypot(dx, dy / TILT) or 1.0
        return (
            -dy / TILT / across * side * PIXEL_CELL_WIDTH,
            dx * TILT / across * side * PIXEL_CELL_WIDTH,
        )

    def _end_lane(
        self,
        stretches: list[_Stretch],
        index: int,
        point: int,
        forward: bool,
        lane: int,
        lanes: Mapping[Cell | None, int],
    ) -> int:
        """Which track of quadruple track a train rides at the piece's end `point`: where it
        meets track there that does not branch off other, the one that track runs on from, so
        it crosses over to the one it takes on the piece rather than jumping at the edge, and
        from other quadruple track only where it comes from it; elsewhere the one it takes."""
        piece = stretches[index].piece
        assert piece is not None
        entering = point == (piece.ends[0] if forward else piece.ends[1])
        met = self._met_side(stretches, index, point, lanes, plain=True, wide=entering)
        if met is None:
            return lane
        share = 0.0 if point == piece.ends[0] else 1.0
        return min(
            (lane, 1 - lane),
            key=lambda each: abs(self.track.riding_side(piece, share, forward, each) - met),
        )

    def _met_side(
        self,
        stretches: list[_Stretch],
        index: int,
        point: int,
        lanes: Mapping[Cell | None, int],
        plain: bool = False,
        wide: bool = False,
    ) -> float | None:
        """How far to the left of its way a train rides on the track it meets the stretch's piece
        from, or goes on to, across that piece's end `point`; None where its path does not cross
        that end, or with `plain` where the track there branches off other, or is quadruple
        unless `wide`."""
        stretch = stretches[index]
        piece = stretch.piece
        assert piece is not None
        edge = piece.ends[0] if stretch.at_first else piece.ends[1]
        if edge != point:
            index = index + 1 if stretch.inward else index - 1
            if not 0 <= index < len(stretches) or stretches[index].piece != piece:
                return None
        beyond = index - 1 if stretches[index].inward else index + 1
        if not 0 <= beyond < len(stretches):
            return None
        other = stretches[beyond]
        if other.piece is None:
            return None
        share = 0.0 if other.at_first else 1.0
        forward = other.inward if other.at_first else not other.inward
        lane = _lane_at(stretches, beyond, lanes)
        if plain and (
            (other.piece.width == TrackWidth.QUADRUPLE and not wide)
            or self.track.riding_choices(other.piece, share, forward, lane) is not None
        ):
            return None
        return self.track.riding_side(other.piece, share, forward, lane)

    def _stretches(self, path: list[Point]) -> tuple[list[_Stretch], list[float]]:
        """The path's stretches and how far into it each starts, worked out again only when
        track or stations have changed."""
        version = self.track.constructions.railway_version
        kept = self._paths.get(id(path))
        if kept is not None and kept[0] is path and kept[1] == version:
            return kept[2], kept[3]
        if len(self._paths) > 256:
            self._paths.clear()
        stretches = self._lay_out(path)
        starts = [stretch.start for stretch in stretches]
        self._paths[id(path)] = (path, version, stretches, starts)
        return stretches, starts

    def _lay_out(self, path: list[Point]) -> list[_Stretch]:
        """The stretches of a path that runs from cell middle to cell edge and on
        (TrackNetwork.route), the cells and track points of all of them found at once."""
        grid = self.track.tile_map.grid
        constructions = self.track.constructions
        steps = grid.track_steps()
        points = np.array(path, dtype=np.float64)
        middles = (points[1:] + points[:-1]) / 2
        rows, cols = grid.cell_at(middles[:, 0], middles[:, 1])
        cells = list(zip(np.asarray(rows).tolist(), np.asarray(cols).tolist(), strict=True))
        cx, cy = (
            np.asarray(v, dtype=np.float64) for v in grid.center(np.asarray(rows), np.asarray(cols))
        )
        count = len(cells)
        # From each stretch's cell middle to the edge it crosses and to the point after it.
        to_a = np.hypot(points[:-1, 0] - cx, points[:-1, 1] - cy)
        to_b = np.hypot(points[1:, 0] - cx, points[1:, 1] - cy)
        inward = to_b < to_a
        edges = np.where(inward[:, None], points[:-1], points[1:])
        beyond = np.where(inward, np.arange(count) + 2, np.arange(count) - 1)
        reach = np.clip(beyond, 0, len(path) - 1)
        edge_points = _points(steps, edges[:, 0] - cx, edges[:, 1] - cy)
        beyond_points = _points(steps, points[reach, 0] - cx, points[reach, 1] - cy)
        stretches = []
        start = 0.0
        for index, (a, b) in enumerate(itertools.pairwise(path)):
            length = math.dist(a, b)
            cell = cells[index]
            into = bool(inward[index])
            point = edge_points[index]
            piece: Track | None = None
            if constructions.station_at(cell) is not None:
                piece = self.track.station_piece(cell)
            elif 0 <= beyond[index] < len(path):
                other = beyond_points[index]
                piece = next(
                    (p for p in self.track.track_at(cell) if set(p.ends) == {point, other}),
                    None,
                )
            if piece is not None and point not in piece.ends:
                piece = None
            halves = (0.5, 0.5)
            if piece is not None:
                first, second = (float(np.hypot(*steps[end])) / 2 for end in piece.ends)
                halves = (first, second)
            stretches.append(
                _Stretch(
                    start=start,
                    length=length,
                    piece=piece,
                    inward=into,
                    at_first=piece is not None and point == piece.ends[0],
                    halves=halves,
                )
            )
            start += length
        return stretches


def _lane_at(stretches: list[_Stretch], index: int, lanes: Mapping[Cell | None, int]) -> int:
    """The track of quadruple track a train rides on the stretch's piece: the one it holds there,
    or else the one it holds on the nearest cell behind it on its path, or ahead, so a car on a
    cell the train has let go of keeps to the track it rode there."""
    for near in itertools.chain(range(index, -1, -1), range(index + 1, len(stretches))):
        piece = stretches[near].piece
        if piece is not None and piece.cell in lanes:
            return lanes[piece.cell]
    return lanes.get(None, 0)


def lanes_of(
    train: Train, four_lanes: Container[Cell], kept: Mapping[Cell, int] | None = None
) -> dict[Cell | None, int]:
    """The track of quadruple track the train takes in each cell it holds (railroads.sim.signals):
    where trains going one way keep to two tracks the one it holds, and through junctions and
    where quadruple track ends the one it held last before, or else the one `kept` there, or
    else the one it holds next; and under None the one it keeps to through stations, which no
    train holds: the one it last took."""
    return _held_lanes(train, four_lanes, kept or {})[0]


def _held_lanes(
    train: Train, four_lanes: Container[Cell], kept: Mapping[Cell, int]
) -> tuple[dict[Cell | None, int], dict[Cell, int]]:
    """lanes_of, and those of its cells that come from a track of quadruple track the train
    holds there or before them, or that it has come onto, which keep theirs."""
    lanes: dict[Cell | None, int] = {}
    sure: dict[Cell, int] = {}
    carried = None
    before: list[Cell] = []
    for claim in sorted(train.claims, key=lambda claim: claim[3]):
        cell, lane = claim[0], claim[6]
        if cell in four_lanes:
            carried = lane
            lanes |= {each: kept.get(each, lane) for each in before}
            before = []
            lanes[cell] = sure[cell] = lane
        elif carried is None:
            before.append(cell)
        else:
            lanes[cell] = sure[cell] = carried
    lanes |= {each: kept.get(each, train.lane) for each in before}
    entered = {claim[0] for claim in train.claims if claim[3] <= train.along}
    sure |= {cell: lanes[cell] for cell in entered if cell in lanes and cell not in sure}
    lanes[None] = train.lane if carried is None else carried
    return lanes, sure


def _points(steps: np.ndarray, dx: np.ndarray, dy: np.ndarray) -> list[int]:
    """The track point each of these offsets from a cell's middle lies at."""
    gaps = np.hypot(steps[None, :, 0] / 2 - dx[:, None], steps[None, :, 1] / 2 - dy[:, None])
    return np.argmin(gaps, axis=1).tolist()


# Which way on the screen an engine shown on its own faces: to the right and a little down, so
# its side and a bit of its front show.
SHOWN_FACING = (0.95, 0.3)


def engine_picture(
    sprites: TrainSprites | GrownTrainSprites,
    matrix: npt.NDArray[np.float64],
    engine: str,
    times: int = 1,
    livery: str | None = None,
    drawn: Mapping[object, DrawnLook] | None = None,
) -> Pixels:
    """An engine with its tender, as the map draws it, facing SHOWN_FACING, in its own look or
    in one of its other `livery`s: RGBA at the size of the sprite sheet, or `times` as many
    pixels each way with its fine details, the looks in `drawn` drawn so already."""
    shown = _engine_shown(engine, livery)
    train = Train("", engine=engine)
    return train_picture(sprites, matrix, train, times, shown=shown, drawn=drawn)


def _engine_shown(engine: str, livery: str | None) -> tuple[object, ...]:
    return (Look.ENGINE, engine) if livery is None else (Look.ENGINE, engine, livery)


def engine_looks(engine: str, livery: str | None = None) -> list[object]:
    """The looks an engine_picture is put together from: the engine's, its tender's and those of
    its further sections."""
    parts = TrainLayer._parts(Train("", engine=engine), _engine_shown(engine, livery))
    return [look for look, _ in parts]


def shown_heading(
    matrix: npt.NDArray[np.float64], facing: tuple[float, float] = SHOWN_FACING
) -> float:
    """The heading, of those looks are drawn at, that runs closest to `facing` on the screen."""
    way_shown = np.array(facing) / math.hypot(*facing)

    def on_screen(heading: float) -> float:
        way = matrix @ (math.cos(heading), math.sin(heading))
        return float(way @ way_shown / (np.hypot(*way) or 1.0))

    return max((2 * math.pi * k / HEADINGS for k in range(HEADINGS)), key=on_screen)


def train_picture(
    sprites: TrainSprites | GrownTrainSprites,
    matrix: npt.NDArray[np.float64],
    train: Train,
    times: int = 1,
    shown_facing: tuple[float, float] = SHOWN_FACING,
    shown: tuple[object, ...] | None = None,
    drawn: Mapping[object, DrawnLook] | None = None,
) -> Pixels:
    """A whole train, its engine, tender and cars, as the map draws it, facing `shown_facing` on
    the screen, its engine in the look `shown` if given: RGBA at the size of the sprite sheet,
    or `times` as many pixels each way with its fine details, the looks in `drawn` drawn so
    already."""
    heading = shown_heading(matrix, shown_facing)
    ahead = matrix @ (math.cos(heading), math.sin(heading)) * DETAIL * times
    key = tuple(float(v) for v in matrix.ravel())
    placed = []
    parts = TrainLayer._parts(train, shown)
    for look, back in parts:
        if times == 1:
            x, y, w, h, anchor_x, anchor_y = sprites.place(look, heading)
            pixels = sprites.image[y : y + h, x : x + w]
        elif drawn is not None and look in drawn:
            pixels, (anchor_x, anchor_y) = drawn[look]
        else:
            (picture,) = fine_pictures(key, look, times, [turned(heading)])
            pixels = np.asarray(picture.image)
            anchor_x, anchor_y = picture.anchor
        left = -ahead[0] * back - anchor_x
        top = -ahead[1] * back - anchor_y
        placed.append((-ahead[1] * back, top, left, pixels))
    low_x = math.floor(min(left for _, _, left, _ in placed))
    low_y = math.floor(min(top for _, top, _, _ in placed))
    high_x = math.ceil(max(left + p.shape[1] for _, _, left, p in placed))
    high_y = math.ceil(max(top + p.shape[0] for _, top, _, p in placed))
    canvas = Image.new("RGBA", (high_x - low_x, high_y - low_y), (0, 0, 0, 0))
    for _, top, left, pixels in sorted(placed, key=lambda part: part[0]):
        part = Image.fromarray(np.ascontiguousarray(pixels), "RGBA")
        spot = (round(left) - low_x, round(top) - low_y)
        canvas.alpha_composite(part, spot)
    return np.asarray(canvas).copy()


def _on_track(train: Train, back: float) -> tuple[list[Point], float] | None:
    """The way a point `back` cells behind a train's front lies on and how far along it: the
    train's own path, or while the train comes out of the stop it set off from the way it came
    in, the way it came by (Train.came_by), where its cars stand behind its engine; None for a
    point still inside a stop it turns back in, sets off from first or waits in for its way."""
    along = train.along - back
    if along >= 0:
        return train.path, along
    came, length = train.came_by
    path = train.path
    if length + along < 0 or len(came) < 2 or len(path) < 2 or not leaving(train):
        return None
    if math.dist(came[-1], path[0]) > 1e-6:
        return None
    (ax, ay), (bx, by), (cx, cy) = came[-2], came[-1], path[1]
    if (bx - ax) * (cx - bx) + (by - ay) * (cy - by) <= 0:
        return None
    return came, length + along


def _point_on(path: list[Point], along: float) -> tuple[Point, Point]:
    """The point `along` cells into a path and the way the path runs there, straight between
    its points."""
    for k in range(len(path) - 1):
        (ax, ay), (bx, by) = path[k], path[k + 1]
        step = math.hypot(bx - ax, by - ay)
        if along <= step or k == len(path) - 2:
            share = min(1.0, along / step) if step else 0.0
            return (ax + (bx - ax) * share, ay + (by - ay) * share), (bx - ax, by - ay)
        along -= step
    return path[-1], (1.0, 0.0)


def _ends(placed: tuple[Point, Point], slope: float) -> tuple[Point, Point, float]:
    """Where on the map the points TILT_REACH cells ahead of and behind a part's middle lie, along
    the way it faces there, and how much higher in art pixels its track runs over the ground
    ahead than behind, `slope` art pixels for each cell."""
    (x, y), (dx, dy) = placed
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length * TILT_REACH, dy / length * TILT_REACH
    return (x + ux, y + uy), (x - ux, y - uy), slope * 2 * TILT_REACH


def _tilts(
    ends: list[tuple[Point, Point, float] | None],
    px: npt.NDArray[np.float64],
    py: npt.NDArray[np.float64],
    lifts: npt.NDArray[np.float64],
) -> list[tuple[float, float, float, float] | None]:
    """How each part's picture is sheared to the slope its track climbs (_tilted), from how much
    higher the track lies ahead of it than behind (_ends), on a bridge's ramp and over hills
    alike, given where in the picture the known ends lie, `px` and `py`, two to a part, and how
    far the ground lifts them: each point moved up the screen as far as the track under it
    climbs, never across it, so a car stays as wide as it is; which lengthens or shortens it
    where the track runs up or down the screen. None where it lies level."""
    tilts: list[tuple[float, float, float, float] | None] = []
    n = 0
    for end in ends:
        if end is None:
            tilts.append(None)
            continue
        climb = end[2] + float(lifts[n] - lifts[n + 1])
        across, down = float(px[n] - px[n + 1]), float(py[n] - py[n + 1])
        n += 2
        level = math.hypot(across, down)
        if abs(climb) < 1e-6 or level < 1e-9:
            tilts.append(None)
            continue
        # Each point of the picture is moved up as far as the track under it climbs: by how far
        # it lies along the line between the ends, which only ever moves it up or down.
        per = climb / level / level
        c, d = -per * across, 1.0 - per * down
        tilts.append((1.0, 0.0, c, min(1.6, max(0.6, d))))
    return tilts


def _fronts(
    world: PixelWorld, ax: npt.NDArray[np.float64], ay: npt.NDArray[np.float64]
) -> list[npt.NDArray[np.float64] | None]:
    """How high the ground in front of each part, at art pixel `ax`, `ay` of its middle on the
    unlifted picture, stands in the picture: for every row 1 to MOST_LIFT nearer the viewer, how
    many art pixels above the part's own ground row that row's ground is lifted to. A mountain in
    front of track hides it as the map draws it (relief.raycast), and so the trains on it. None
    where no ground in front of a part can rise."""
    elevation = world.elevation
    rows = np.arange(1, MOST_LIFT + 1, dtype=np.float64)
    chosen = np.flatnonzero(elevation.may_rise_each(ax - 1, ay, 2, MOST_LIFT)).tolist()
    fronts: list[npt.NDArray[np.float64] | None] = [None] * len(ax)
    if chosen:
        px = np.repeat(ax[chosen], MOST_LIFT)
        py = (ay[chosen][:, None] + rows[None, :]).ravel()
        x, y = world.projection.to_plane(px, py)
        lifts = elevation.lift(x, y).reshape(len(chosen), MOST_LIFT)
        for n, k in enumerate(chosen):
            fronts[k] = lifts[n] - rows
    return fronts


def _hidden_below(
    front: tuple[float, npt.NDArray[np.float64]] | None, sy: float, bottom: float, scale: float
) -> float | None:
    """The screen row below which ground in front hides a part drawn down to `bottom` with its
    middle at `sy`, from `front` (the screen row of its own ground and how far above it each row
    in front reaches, _fronts): only ground in front of what the part covers counts. None where
    nothing hides it."""
    if front is None:
        return None
    ground, reach = front
    below = max(1, math.ceil((bottom - sy) / scale) + 1)
    if below >= len(reach):
        return None
    top = ground - float(reach[below - 1 :].max())
    return top if top < bottom else None


def _slant(
    way: npt.NDArray[np.float64], tilt: tuple[float, float, float, float] | None
) -> float | None:
    """How many pixels down the screen a part's track runs for each pixel across it, the way
    `way` it faces on the screen sheared by `tilt` (_tilted) up a slope; None where it runs more
    than STEEPEST_CUT times as steeply up or down the screen as across it, too steeply to cut its
    picture into strips."""
    across, down = float(way[0]), float(way[1])
    if abs(down) > STEEPEST_CUT * abs(across):
        return None
    slant = down / across
    return slant if tilt is None else tilt[2] + tilt[3] * slant


@dataclass(frozen=True, slots=True)
class _Picture:
    """A part's picture as the train layer draws it: its place in the order (TrainLayer.draw),
    the texture it is in, its box on the screen before it is sheared up a slope and where in the
    texture that lies, the colour it is drawn in, where its middle is and how it is sheared there,
    the rectangles it is clipped to, how steeply its track runs on the screen (_slant), which
    train it is of and where on the map it is."""

    order: tuple[bool, bool, float, float]
    ref: imgui.ImTextureRef
    box: tuple[float, float, float, float]
    uv: tuple[float, float, float, float]
    color: int
    middle: Vec2
    tilt: tuple[float, float, float, float] | None
    clips: tuple[tuple[Vec2, Vec2], ...]
    slant: float | None
    owner: int
    point: Point

    def corners(self, across: tuple[float, float]) -> list[Vec2]:
        """The corners on the screen of the strip of the picture from and to `across`."""
        _, top, _, bottom = self.box
        (x0, x1), (sx, sy) = across, self.middle
        corners = [(x0, top), (x1, top), (x1, bottom), (x0, bottom)]
        if self.tilt is None:
            return corners
        return [_tilted(self.tilt, sx, sy, x, y) for x, y in corners]

    def draw(self, draw_list: imgui.ImDrawList, across: tuple[float, float]) -> None:
        """Draws the strip of the picture from and to `across` on the screen."""
        left, _, right, _ = self.box
        u0, v0, u1, v1 = self.uv
        a = u0 + (u1 - u0) * (across[0] - left) / (right - left)
        b = u0 + (u1 - u0) * (across[1] - left) / (right - left)
        for clip in self.clips:
            draw_list.push_clip_rect(*clip, True)
        if self.tilt is None:
            top, bottom = self.box[1], self.box[3]
            draw_list.add_image(
                self.ref, (across[0], top), (across[1], bottom), (a, v0), (b, v1), self.color
            )
        else:
            draw_list.add_image_quad(
                self.ref, *self.corners(across), (a, v0), (b, v0), (b, v1), (a, v1), self.color
            )
        for _ in self.clips:
            draw_list.pop_clip_rect()

    def on_screen(self) -> tuple[float, float, float, float]:
        """The box the whole picture covers on the screen, sheared up a slope and all."""
        corners = self.corners((self.box[0], self.box[2]))
        across, down = [x for x, _ in corners], [y for _, y in corners]
        return (min(across), min(down), max(across), max(down))


def _strips(pictures: list[_Picture], width: float) -> list[tuple[_Picture, tuple[float, float]]]:
    """The pictures, those overlapping a picture of another train (_crowded) cut into strips down
    the screen on columns `width` pixels wide, in the order they are drawn: by the parts' place in
    the order but, instead of how far down the screen the middle of each part's ground lies, how
    far down the middle of its track lies in the middle of the strip's column, as far as the part
    of its train nearest that column puts it, so of two trains side by side the one on the nearer
    track is drawn over the other all along and the parts of a train overlap as their middles
    say."""
    crowded = _crowded(pictures, width)
    cut = []
    nearest: dict[tuple[int, bool, bool, int], tuple[float, float]] = {}
    for index, picture in enumerate(pictures):
        left, _, right, _ = picture.box
        edges = [left, right]
        if index in crowded:
            lines = range(math.floor(left / width) + 1, math.ceil(right / width))
            edges = [left, *(line * width for line in lines), right]
        sx, slant = picture.middle[0], picture.slant or 0.0
        for across in itertools.pairwise(edges):
            middle = (across[0] + across[1]) / 2
            column = (picture.owner, *picture.order[:2], math.floor(middle / width))
            off = abs(middle - sx)
            known = nearest.get(column)
            if known is None or off < known[0]:
                nearest[column] = (off, picture.order[2] + (middle - sx) * slant)
            cut.append((column, picture, across))
    keyed = [
        ((column[1], column[2], nearest[column][1], picture.order[2], picture.order[3]), index)
        for index, (column, picture, _) in enumerate(cut)
    ]
    keyed.sort()
    return [(cut[index][1], cut[index][2]) for _, index in keyed]


def _crowded(pictures: list[_Picture], width: float) -> set[int]:
    """Which of the pictures to cut into strips `width` pixels wide (_strips): those at least a
    strip wide whose track runs no more steeply up or down the screen than STEEPEST_CUT, where
    they overlap a picture of another train on the screen."""
    wide = [
        index
        for index, picture in enumerate(pictures)
        if picture.slant is not None and picture.box[2] - picture.box[0] >= width
    ]
    if not wide:
        return set()
    boxes = np.array([picture.on_screen() for picture in pictures])
    owners = np.array([picture.owner for picture in pictures])
    near = boxes[wide]
    overlap = (
        (near[:, None, 0] < boxes[None, :, 2])
        & (boxes[None, :, 0] < near[:, None, 2])
        & (near[:, None, 1] < boxes[None, :, 3])
        & (boxes[None, :, 1] < near[:, None, 3])
        & (owners[wide][:, None] != owners[None, :])
    )
    return {wide[k] for k in np.flatnonzero(overlap.any(axis=1)).tolist()}


def _tilted(
    tilt: tuple[float, float, float, float], sx: float, sy: float, x: float, y: float
) -> Vec2:
    """A corner of a part's picture at `x`, `y` on the screen, turned to the slope it climbs
    about the part's middle at `sx`, `sy`, by `tilt` as _tilts works it out."""
    a, b, c, d = tilt
    dx, dy = x - sx, y - sy
    return (sx + a * dx + b * dy, sy + c * dx + d * dy)


def _car_look(
    car: Car, engine: Engine, pulled: tuple[object, ...], turn: int
) -> tuple[object, float]:
    """A car's look and half its length behind `engine` wearing the look `pulled`: behind a
    maglev a section in the maglev's own look, for passengers, mail and dining; else the car of
    the generation it is built as, a coach in the engine's own look where it has one
    (coach_look), or the car for its good, a full plane wagon carrying the part of PLANE_PARTS
    `turn` picks."""
    if engine.maglev and (car.dining or car.good in SECTION_GOODS):
        if car.dining:
            return (Look.SECTION, Look.DINING), SECTION_HALF
        return (Look.SECTION, car.good, car.load > 0), SECTION_HALF
    generation = car.built_as(engine)
    half = car_half(Good.PASSENGERS if car.dining else car.good, generation)
    own = coach_look(pulled, car.good, car.load > 0, car.dining, generation)
    if own is not None:
        return own, half
    if car.dining:
        return (Look.DINING, generation), half
    if car.good == Good.PLANES and car.load > 0:
        return (car.good, True, PLANE_PARTS[turn % len(PLANE_PARTS)], generation), half
    return (car.good, car.load > 0, generation), half


def _in_stall(train: Train) -> tuple[Point, Point] | None:
    """Where the engine of a train standing in an engine shed's stall, drawn MINI times its
    size, stands, and which way it faces: out of the stall's door, its front where the train's
    is (railroads.sim.sheds)."""
    if len(train.path) < 2:
        return None
    (ax, ay), (bx, by) = train.path[0], train.path[-1]
    length = math.hypot(bx - ax, by - ay) or 1.0
    share = (train.along - ENGINES[train.engine].half * SCALE * MINI) / length
    return (ax + (bx - ax) * share, ay + (by - ay) * share), (bx - ax, by - ay)


def _in_shed(railway: Railway, train: Train, point: Point) -> bool:
    """Whether a point of a train going into an engine shed, standing in it or coming out of it
    lies in the shed's cell, where it is inside and not drawn, as a train in a tunnel isn't."""
    if not train.shed:
        return False
    row, col = railway.constructions.tile_map.grid.cell_at(*point)
    return railway.constructions.shed_at((int(row), int(col))) is not None
