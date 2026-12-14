"""Shows trains over the pixel map: each engine, tender and car standing on the rails
(railroads.ui.pixel.lanes), its picture from the train sprite sheet or drawn finer up close
(railroads.ui.pixel.trains) turned smoothly with the track, sheared up its slopes and lifted with
the ground where hills and mountains rise, with puffs of smoke from the chimney, and out of sight
in tunnels. They are drawn back to front by the ground they stand on, so a train is drawn over
whatever stands behind it round every bend."""

import itertools
import math
import pickle
import time
import zlib
from collections import OrderedDict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from functools import cache
from typing import NamedTuple, Protocol

import numpy as np
import numpy.typing as npt
from imgui_bundle import hello_imgui, imgui
from PIL import Image

from railroads.sim import trains as sim_trains
from railroads.sim.constructions import Track
from railroads.sim.goods import Good
from railroads.sim.grids import Cell
from railroads.sim.railway import Railway
from railroads.sim.signals import blocks_of
from railroads.sim.track_rules import TrackBed
from railroads.sim.trains import IN_SHED, Car, Engine, Point, Train
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT, IsoCamera, Vec2
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.before_trains import HIGH, BeforeTrains, Place
from railroads.ui.pixel.lanes import BOGIES, Lanes, Line, stand
from railroads.ui.pixel.layer import overlapping
from railroads.ui.pixel.models import HEIGHT_PER_WIDTH
from railroads.ui.pixel.projection import RGB, FloatArray, Path
from railroads.ui.pixel.relief import MOST_LIFT
from railroads.ui.pixel.track_art import (
    BED_HEIGHT,
    FLYOVER_RISE,
    GUIDEWAY_GROOVE,
    GUIDEWAY_LIFT,
    RAIL_TOP,
    RAMP_FROM,
    BridgeCover,
    GuidewayCover,
)
from railroads.ui.pixel.track_ribbons import METRE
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
from railroads.ui.pixel.tunnels import Meeting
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
# How many looks' painters are kept to go on drawing their pages with.
PAINTERS_KEPT = 24
# How long a train takes to come into sight once the pictures of all its parts are ready.
TRAIN_FADE = 0.5
# How many ways, evenly apart, each step from one of HEADINGS to the next is drawn at close
# zooms, the heading itself the first: a car turning through a bend changes its picture three
# times as often, by a third as much.
BETWEEN = 3
# How far in radians a part may run off the way its picture does for the picture to be drawn as it
# is, pixel for pixel.
TURNED_ENOUGH = 1e-4
# How wide either side of the track and how tall a part of a train is, about, in cells, for its
# picture to be turned the rest of the way to its heading (_turns); and how much room a part's
# picture may take round its middle beyond half its length, in art pixels.
PART_WIDE = 0.085 * SCALE
PART_TALL = 0.3 * SCALE
PART_ROOM = 8.0
# How far round the way out of a stall's door the front of an engine standing in it shows, in
# cells: the rest is inside, cut away.
NOSE_ROUND = 0.025
# How far either side of the rails, where its arch is wide enough, and how high over them a part of a
# train running into a tunnel still shows at the front of its portal, in art pixels, and how far down
# the picture from the middle of one seen from behind; how many times as far as it shows aside the
# dark inside takes to swallow it, in as many steps as this or fewer, each some points wide; how much
# of a way must run across the picture, or up or down it, for the portal to cut a train off there;
# and a place on the screen past all it shows.
MOUTH_ASIDE = 0.65
MOUTH_TALL = 1.9
BEFORE_PORTAL = 0.4
DUSK = 1.7
DUSK_STEPS, DUSK_STEP = 6, 2.0
ACROSS = 0.1
OFF_SCREEN = 1e9
PUFFS = 5
# The radius in points of the biggest puff below which smoke is left out: zoomed far out, where
# it would be a faint smudge under a pixel across.
SMALLEST_SMOKE = 0.5
# The most trains whose parts are kept (TrainLayer._body).
BODIES_KEPT = 4096
# How far up the screen, in art pixels, the ground under a guideway may lie above the ground
# under a part of a train for the guideway to stand in front of it: as far as the tracks of
# double track lie apart. And how many guideway pieces' beams are kept drawn at once.
COVER_SLACK = 2.0
COVERS_KEPT = 512
# How high over the ground a part of a train runs at the most, in art pixels, before it is on the
# ramp up to a bridge rather than on the ground.
ON_THE_GROUND = RAIL_TOP + BED_HEIGHT + RAMP_FROM


# Draws again over a train what the map shows within shapes on the screen.
type Again = Callable[[imgui.ImDrawList, FloatArray], None]
# A page of one look's pictures: the look, how many times as fine as the sheet it is drawn, and how
# many of BETWEEN steps on from HEADINGS its pictures run.
type PageKey = tuple[object, int, int]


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
        self._pages: OrderedDict[PageKey, _Page] = OrderedDict()
        # Pages asked of the page's workers and not yet taken, and pages drawn here instead as
        # a worker could not draw them.
        self._asked: set[PageKey] = set()
        self._local: set[PageKey] = set()
        # The look a worker is drawing for the sheet before it is wanted.
        self._ahead: object | None = None
        # Pages being drawn a few pictures a frame: the pictures of each so far, and what paints
        # each look as finely, kept for its next pages, as making its model holds up a frame.
        self._painting: dict[PageKey, list[Sprite]] = {}
        self._painters: OrderedDict[tuple[object, int], FinePainter] = OrderedDict()
        self.lanes = Lanes(world.track)
        # Where maglevs ride: on the guideways' own tracks, not the rails under them.
        self.guided_lanes = Lanes(world.track.guideways())
        # Each train's parts, by its name.
        self._bodies: dict[str, _Body] = {}
        # When each train, by name, first had the pictures of all its parts, to come into sight.
        self._appeared: dict[str, float] = {}
        # When each look last had no picture to show from up close (_ready), to come into sight.
        self._unready: dict[object, float] = {}
        # The pieces of maglev guideway by cell, for the railway version they were found for,
        # and their beams as drawn at each zoom.
        self._guideways_kept: tuple[int, dict[Cell, list[Track]]] = (-1, {})
        self._covers: dict[tuple[Track, float, int], GuidewayCover] = {}
        # The flyovers by cell, for the railway version they were found for, and what of each
        # stands over the ground as drawn at each zoom.
        self._flyovers_kept: tuple[int, dict[Cell, list[Track]]] = (-1, {})
        self._decks: dict[tuple[Track, float, int], BridgeCover] = {}
        # What stands before trains and hides them.
        self._before = BeforeTrains(world)
        # How high the ground before each part last drawn stands (_fronts), by where the part is,
        # for as many times as the ground had been graded.
        self._fronts_kept: tuple[int, dict[Vec2, npt.NDArray[np.float64] | None]] = (-1, {})

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        railway: Railway,
        camera: IsoCamera,
        center: Vec2,
        near_sides: Callable[[imgui.ImDrawList], None] = lambda draw_list: None,
        again: Again = lambda draw_list, shapes: None,
        ground_again: Again = lambda draw_list, shapes: None,
    ) -> None:
        """Draws the trains, those on the rails before the `near_sides` of bridges
        (PixelLayer.draw_near_sides) and the maglevs, which run high over them, after; over those
        passing under a flyover what the map shows of it, drawn `again` (PixelLayer.draw_again);
        and over those running into a tunnel behind its portal that and the rock it stands in, the
        ground under both drawn `ground_again` first (ShadedGround.draw_again)."""
        projection = self.world.projection
        scale = camera.pixel_scale or camera.cell_width / PIXEL_CELL_WIDTH
        density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
        camera_pixel = projection.to_pixels(camera.center_x, camera.center_y)
        origin = (
            round(center[0] - float(camera_pixel[0]) * scale),
            round(center[1] - float(camera_pixel[1]) * scale),
        )
        factor = self._blown_up_by(int(scale * density))
        now = time.perf_counter()
        self._paging_until = now + PAGES_TIME
        in_sight = [
            train
            for train in self._in_sight(railway, origin, scale)
            if self._pictured(train, factor, now)
        ]
        shown = self._shown(railway, in_sight, origin, scale)
        # Back to front, maglevs last (_in_order): over a train passing under a flyover that is
        # drawn again, over one passing behind a tower or under a station's footbridge those are,
        # and over all the trains on the rails the guideways they pass under.
        under: list[_Picture] = []
        high: list[_Picture] = []
        covered = False
        for picture in self._pictures(shown, factor, origin, scale, now):
            if picture.guided and not covered:
                covered = True
                near_sides(draw_list)
                self._cover(draw_list, railway, under, origin, scale, density)
            picture.draw(draw_list)
            box, place = picture.box, picture.place
            if place.rise < ON_THE_GROUND:
                self._bridge(draw_list, railway, picture, again, high, origin, scale, density)
            elif place.rise >= HIGH and not picture.guided:
                high.append(picture)
            if picture.portal is not None:
                for drawn in (ground_again, again):
                    self._portal(draw_list, picture, picture.portal, drawn, origin, scale, density)
            self._before.draw_over(draw_list, box, place, origin, scale, density)
            if place.rise < GUIDEWAY_LIFT:
                under.append(picture)
        if not covered:
            near_sides(draw_list)
            self._cover(draw_list, railway, under, origin, scale, density)
        self._smoke(draw_list, shown, origin, scale)
        self._draw_between(shown, factor)
        self._draw_ahead()

    def _draw_ahead(self) -> None:
        """Draws the next look of the sheet before it is wanted, or where the page has workers has
        one draw it, as building an engine's model takes several frames' time."""
        workers = page_workers()
        if workers is None or len(workers.dead) == workers.page.count:
            self.sprites.draw_ahead(self._paging_until)
            return
        if self._ahead is not None:
            key = ("sheet", self._ahead)
            if key not in workers.pages:
                return
            look, self._ahead = self._ahead, None
            page = workers.pages.pop(key)
            if page is not None and not self.sprites.has(look):
                pixels, spots = page
                places = [spots[index] for index in range(HEADINGS)]
                self.sprites.put(
                    look,
                    ((pixels[y : y + h, x : x + w], (ax, ay)) for x, y, w, h, ax, ay in places),
                )
            return
        if workers.ready and (look := self.sprites.next_ahead()) is not None:
            asked = pickle.dumps((self._matrix, look), protocol=pickle.HIGHEST_PROTOCOL)
            if workers.ask_page(("sheet", look), look, asked):
                self._ahead = look

    def _shown(
        self, railway: Railway, trains: list[Train], origin: tuple[int, int], scale: float
    ) -> _Shown:
        """The parts of these trains that show: where each stands on the rails (lanes.stand), of
        those out of the stop their train comes out of, not in a tunnel or an engine shed and on
        the screen; of a train standing in a stall of an engine shed only the engine, of which
        the front shows (_nose)."""
        four_lanes = {
            guided: blocks_of(railway.constructions, guided).lane_cells for guided in (False, True)
        }
        lines: list[Line] = []
        bodies: list[_Body] = []
        owners: list[Train] = []
        noses: dict[int, tuple[Vec2, Vec2]] = {}
        for train in trains:
            lanes = self._lanes(train)
            held = lanes.of(train, four_lanes[sim_trains.ENGINES[train.engine].maglev])
            lines.append(lanes.line(train, held))
            body = self._body(train)
            if train.shed == IN_SHED:
                body = body.engine
                noses[len(owners)] = self._nose(train.path[-2:], origin, scale)
            bodies.append(body)
            owners += [train] * len(body.looks)
        looks = [look for body in bodies for look in body.looks]
        leads = [k == 0 for body in bodies for k in range(len(body.looks))]
        if not looks:
            return _Shown.of(self.world, [], [], [], np.zeros(0), NO_POINTS, NO_POINTS, {}, {})
        fronts = [train.along for train in trains]
        halves = [body.halves for body in bodies]
        stood = stand(lines, fronts, [body.middles for body in bodies], halves)
        half = np.concatenate(halves)
        x, y, _ = (stood.ahead + stood.behind) / 2
        px, py = self.world.projection.to_pixels(x, y)
        sx, sy = origin[0] + px * scale, origin[1] + py * scale
        room = (half * PIXEL_CELL_WIDTH + PART_ROOM) * scale
        size = imgui.get_io().display_size
        lowest = size.y + (MOST_LIFT + FLYOVER_RISE) * scale
        on_screen = (sx > -room) & (sx < size.x + room) & (sy > -room) & (sy < lowest + room)
        seen = np.flatnonzero(stood.out & on_screen).tolist()
        places = stood.ahead[:2, seen], stood.behind[:2, seen], half[seen]
        meetings = {}
        for k, hidden, meeting in zip(seen, *self._at_mouths(*places), strict=True):
            if not hidden:
                meetings[k] = meeting
        seen = [
            k
            for k in meetings
            if k in noses or not _in_shed(railway, owners[k], (float(x[k]), float(y[k])))
        ]
        return _Shown.of(
            self.world,
            [owners[k] for k in seen],
            [looks[k] for k in seen],
            [leads[k] for k in seen],
            half[seen],
            stood.ahead[:, seen],
            stood.behind[:, seen],
            {n: noses[k] for n, k in enumerate(seen) if k in noses},
            {n: meeting for n, k in enumerate(seen) if (meeting := meetings[k]) is not None},
        )

    def _at_mouths(
        self,
        ahead: npt.NDArray[np.float64],
        behind: npt.NDArray[np.float64],
        halves: npt.NDArray[np.float64],
    ) -> tuple[list[bool], list[Meeting | None]]:
        """Of parts on the rails at the points `ahead` of their middles and `behind` them whether
        each lies in a tunnel from end to end, and where else it meets the mouth of one."""
        tunnels = self.world.tunnels
        if not tunnels.cells or not len(halves):
            return [False] * len(halves), [None] * len(halves)
        middle, way = (ahead + behind) / 2, ahead - behind
        way = way / np.maximum(np.hypot(*way), 1e-9) * halves
        ends = [end.tolist() for end in (middle + way, middle - way)]
        hidden = [
            front and back
            for front, back in zip(*(self.world.underground_all(*end) for end in ends), strict=True)
        ]
        cells = zip(*(v.tolist() for v in self.world.tile_map.grid.cell_at(*middle)), strict=True)
        noses, tails = (list(zip(*end, strict=True)) for end in ends)
        meetings = [tunnels.meeting(*part) for part in zip(cells, noses, tails, strict=True)]
        return hidden, meetings

    def _fronts(
        self, x: npt.NDArray[np.float64], y: npt.NDArray[np.float64]
    ) -> list[npt.NDArray[np.float64] | None]:
        """_fronts of these parts, those that have not moved since the last frame as they were."""
        grades = self.world.elevation.grades
        kept = self._fronts_kept[1] if self._fronts_kept[0] == grades else {}
        places = list(zip(x.tolist(), y.tolist(), strict=True))
        moved = [n for n, place in enumerate(places) if place not in kept]
        new = _fronts(self.world, x[moved], y[moved])
        found = {places[n]: front for n, front in zip(moved, new, strict=True)}
        fronts = [found[place] if place in found else kept[place] for place in places]
        self._fronts_kept = grades, dict(zip(places, fronts, strict=True))
        return fronts

    def _pictures(
        self, shown: _Shown, factor: int, origin: tuple[int, int], scale: float, now: float
    ) -> list[_Picture]:
        """The picture of each part shown, back to front (_in_order): the one its look is drawn
        at running closest to its way, turned the rest of the way to it (_turns) and up the
        slope its track climbs (_tilts), its middle where the part's is. A part running the very
        way its picture does on level ground is drawn as it is, pixel for pixel."""
        if not shown.looks:
            self._let_go(set())
            return []
        cuts = self._cuts(shown, factor)
        x, y = shown.middles
        lean, stretch = _tilts(shown.runs, shown.climbs)
        as_drawn = (np.abs(cuts.turned_by) < TURNED_ENOUGH) & (lean == 0.0) & (stretch == 1.0)
        # Where its middle is on the screen, and its picture's corners from there.
        snap = DETAIL * factor
        at_x, at_y = (
            start + np.where(as_drawn, np.round(at * snap) / snap, at) * scale
            for start, at in zip(origin, (x, y - shown.lifts - shown.rises), strict=True)
        )
        across, down = cuts.corners * scale
        turns = _turns(self.world.projection.matrix, shown.headings, cuts.turned_by, shown.halves)
        (a, b), (c, d), (over_x, over_y) = turns
        turned_x = over_x * scale + a * across + b * down
        turned_y = over_y * scale + c * across + d * down
        to_x = at_x + np.where(as_drawn, across, turned_x)
        to_y = at_y + np.where(as_drawn, down, lean * turned_x + stretch * turned_y)
        boxes = np.stack([to_x.min(axis=0), to_y.min(axis=0), to_x.max(axis=0), to_y.max(axis=0)])
        slope, reach = shown.stood_on
        grounds = np.stack(
            [origin[1] + (y - shown.lifts) * scale, origin[0] + x * scale, slope, reach * scale]
        ).T.tolist()
        corners = np.stack([to_x, to_y]).transpose(2, 1, 0).tolist()
        uvs, plain, boxed = cuts.uvs.T.tolist(), as_drawn.tolist(), boxes.T.tolist()
        guided, rises = shown.guided.tolist(), shown.rises.tolist()
        cells = np.stack(self.world.tile_map.grid.cell_at(*shown.points)).T.tolist()
        middles = shown.middles.T.tolist()
        # Of a part running into a tunnel only what is still outside may be hidden by the ground in
        # front of it, which over the rest is the rock the tunnel runs through.
        seen_x, seen_y, seen_at = x.copy(), y.copy(), at_y.copy()
        for k, meeting in shown.meetings.items():
            seen_x[k], seen_y[k] = self._picture_of(meeting.outside)
            seen_at[k] += (seen_y[k] - y[k]) * scale
        fronts = self._fronts(seen_x, seen_y)
        pictures = []
        for k in _in_order(shown, boxes, self.world.projection.matrix):
            if factor > 1 and not self._ready(shown.looks[k], factor, now):
                continue
            _, top, _, bottom = boxed[k]
            clips = (shown.noses[k],) if k in shown.noses else ()
            portal, dusk = None, ()
            if k in shown.meetings:
                mouth = shown.meetings[k].mouth
                portal = mouth.cell if mouth.from_behind else None
                lift, rise = float(shown.lifts[k]), float(shown.rises[k])
                clip, dark = self._before_portal(shown.meetings[k], lift, rise, origin, scale)
                clips, dusk = (*clips, clip), _dusk(clip, dark)
            front = fronts[k]
            if front is not None:
                ground = (origin[1] + float(seen_y[k]) * scale, front * scale)
                hidden_below = _hidden_below(ground, float(seen_at[k]), bottom, scale)
                if hidden_below is not None and hidden_below <= top:
                    continue
                if hidden_below is not None:
                    clips += (((-1e9, -1e9), (1e9, hidden_below)),)
            since = max(
                self._appeared[shown.trains[k].name], self._unready.get(shown.looks[k], -math.inf)
            )
            alpha = min(1.0, (now - since) / TRAIN_FADE)
            pictures.append(
                _Picture(
                    ref=cuts.refs[k],
                    corners=corners[k],
                    uv=uvs[k],
                    as_drawn=plain[k],
                    color=_see_through(alpha),
                    box=boxed[k],
                    clips=clips,
                    guided=guided[k],
                    stood_on=StoodOn(*grounds[k]),
                    place=Place((cells[k][0], cells[k][1]), *middles[k], rises[k]),
                    portal=portal,
                    dusk=dusk,
                )
            )
        return pictures

    def _picture_of(self, point: Vec2) -> Vec2:
        x, y = self.world.projection.to_pixels(*point)
        return float(x), float(y)

    def _before_portal(
        self,
        meeting: Meeting,
        lift: float,
        rise: float,
        origin: tuple[int, int],
        scale: float,
    ) -> tuple[tuple[Vec2, Vec2], float]:
        """The part of the screen in which a part of a train at the mouth of a tunnel shows, its
        ground lifted `lift` art pixels and its rails `rise` over that: before the front of the
        portal, no higher there than a train stands, or before a portal seen from behind; and over
        how many points the dark swallows it there."""
        x, y = self._picture_of(meeting.at)
        mouth = meeting.mouth
        if mouth.from_behind:
            bottom = origin[1] + (y - lift - rise + BEFORE_PORTAL) * scale
            return ((-OFF_SCREEN, -OFF_SCREEN), (OFF_SCREEN, bottom)), 0.0
        out_x, out_y = (-v for v in mouth.way)
        # The side of the arch lies as much nearer across the picture as the portal turns from it.
        room = mouth.room * METRE * PIXEL_CELL_WIDTH * abs(mouth.facing[1])
        aside = min(MOUTH_ASIDE, room) * scale
        left = origin[0] + x * scale - aside if out_x > ACROSS else -OFF_SCREEN
        right = origin[0] + x * scale + aside if out_x < -ACROSS else OFF_SCREEN
        top = origin[1] + (y - lift - rise - MOUTH_TALL) * scale
        shows = (left, top if out_y > ACROSS else -OFF_SCREEN), (right, OFF_SCREEN)
        return shows, DUSK * aside

    def _cuts(self, shown: _Shown, factor: int) -> _Cuts:
        """Which picture of its look each part shows at this zoom, from the pages its look has
        (_pages_of) or the sheet, and how far its own way is from the picture's."""
        looks = dict.fromkeys(shown.looks)
        for look in looks:
            self.sprites.draw(look)
        pages = {look: self._pages_of(look, factor) for look in looks}
        self._let_go(
            {(look, found.fine, k) for look, found in pages.items() for k in range(BETWEEN)}
        )
        if any(found is SHEET for found in pages.values()):
            self._whole_sheet(set(looks))
        found = [pages[look] for look in shown.looks]
        index, between, turned_by = _nearest(
            shown.headings, np.array([each.drawn for each in found])
        )
        refs, spots = [], []
        ids: dict[int, imgui.ImTextureRef] = {}
        for look, each, k, b in zip(
            shown.looks, found, index.tolist(), between.tolist(), strict=True
        ):
            page = each.pages[b] if each.pages else None
            if page is None:
                assert self._sheet is not None
                texture, size, spot = self._sheet, self._sheet_shape, self.sprites.places[look, k]
            else:
                texture, size, spot = page.texture, page.size, page.spots[k]
            texture_id = texture.texture_id()
            ref = ids.get(texture_id)
            if ref is None:
                ref = ids[texture_id] = imgui.ImTextureRef(texture_id)
            refs.append(ref)
            spots.append((*spot, *size, DETAIL * each.fine))
        x, y, w, h, anchor_x, anchor_y, width, height, per = np.array(spots, dtype=np.float64).T
        left, top = -anchor_x / per, -anchor_y / per
        right, bottom = left + w / per, top + h / per
        return _Cuts(
            refs,
            np.stack([x / width, y / height, (x + w) / width, (y + h) / height]),
            np.array([[left, right, right, left], [top, top, bottom, bottom]]),
            turned_by,
        )

    def _cover(
        self,
        draw_list: imgui.ImDrawList,
        railway: Railway,
        under: list[_Picture],
        origin: tuple[int, int],
        scale: float,
        density: int,
    ) -> None:
        """Draws again the maglev guideways standing in front of the parts of trains drawn so
        far: over the rails under a guideway, or crossing under it, the beams hide a train as
        they hide the rails, and only maglevs ride over them. A guideway further up the map than
        the part stands behind it; of its piers, the legs standing further down the map than the
        part stand in front of it, the others behind."""
        guideways = self._guideways(railway)
        if not under or not guideways:
            return
        grid = self.lanes.track.tile_map.grid
        behind = COVER_SLACK * scale
        ox, oy = origin
        for picture in under:
            left, top, right, bottom = picture.box
            cell = picture.place.cell
            for near in (cell, *grid.neighbours(*cell)):
                for piece in guideways.get(near, ()):
                    cover = self._covering(piece, scale, density)
                    across = (left - ox, right - ox)
                    stood_on = picture.stood_on.seen_from(ox, oy)
                    beams = in_front(cover.ground, across, stood_on, behind)
                    legs = legs_in_front(cover.legs, across, stood_on)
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
        picture: _Picture,
        again: Again,
        high: list[_Picture],
        origin: tuple[int, int],
        scale: float,
        density: int,
    ) -> None:
        """Draws `again` what of each flyover stands over a part of a train just drawn: a train
        passing under a flyover runs under its deck, as the track under it does, and so under
        the parts of trains on it drawn before (`high`), drawn again too. A flyover further up
        the map than the part stands behind it."""
        flyovers = self._flyovers(railway)
        if not flyovers:
            return
        grid = self.lanes.track.tile_map.grid
        ox, oy = origin
        left, top, right, bottom = picture.box
        stood_on = picture.stood_on.seen_from(ox, oy)
        cell = picture.place.cell
        for near in (cell, *grid.neighbours(*cell)):
            for piece in flyovers.get(near, ()):
                cover = self._decked(piece, scale, density)
                across = (left - ox - cover.half, right - ox + cover.half)
                behind = COVER_SLACK * scale + cover.half * TILT
                if not in_front(cover.ground, across, stood_on, behind):
                    continue
                shapes = overlapping(cover.shapes + origin, (left, top, right, bottom))
                if not len(shapes):
                    continue
                draw_list.push_clip_rect((left, top), (right, bottom), True)
                again(draw_list, shapes)
                for part in high:
                    if _meet(part.box, picture.box):
                        part.draw(draw_list)
                draw_list.pop_clip_rect()

    def _portal(
        self,
        draw_list: imgui.ImDrawList,
        picture: _Picture,
        cell: Cell,
        again: Again,
        origin: tuple[int, int],
        scale: float,
        density: int,
    ) -> None:
        """Draws `again` the portals of the tunnel in a cell that are seen from behind over a part of
        a train running into them, just drawn."""
        left, top, right, bottom = picture.box
        for piece in self.lanes.track.constructions.track_at(cell):
            if piece.bed != TrackBed.TUNNEL:
                continue
            shapes = overlapping(self._decked(piece, scale, density).shapes + origin, picture.box)
            if len(shapes):
                draw_list.push_clip_rect((left, top), (right, bottom), True)
                again(draw_list, shapes)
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
                looks = self._body(train).looks
                pages = [self._page_or_nearest(look, factor)[0] for look in looks]
                if None in pages:
                    return False
            self._appeared[train.name] = now
        return True

    def _ready(self, look: object, factor: int, now: float) -> bool:
        """Whether a part in this look has a picture at this zoom or at another zoom drawn, as a
        car does not at first when its load or its kind changes: it stays out of sight until then
        and comes into it over TRAIN_FADE, never shown from the coarse sheet blown up."""
        if self._page_or_nearest(look, factor)[0] is not None:
            return True
        self._unready[look] = now
        return False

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
        looks = {look for train in trains for look in self._body(train).looks}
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

    def _lanes(self, train: Train) -> Lanes:
        """Where the train rides: a maglev on the guideways' own tracks, anything else on the
        rails."""
        return self.guided_lanes if sim_trains.ENGINES[train.engine].maglev else self.lanes

    def _body(self, train: Train) -> _Body:
        """The train's parts (_parts), worked out again only once it has another engine or its
        cars change, load or empty: a running train is asked for them every frame."""
        made_of = (
            train.engine,
            *(
                (car.good, car.load > 0, car.dining, car.built, car.generation)
                for car in train.cars
            ),
        )
        kept = self._bodies.get(train.name)
        if kept is None or kept.made_of != made_of:
            if len(self._bodies) > BODIES_KEPT:
                self._bodies.clear()
            parts = self._parts(train)
            middles = [middle for _, middle in parts]
            kept = self._bodies[train.name] = _Body(
                made_of, [look for look, _ in parts], np.array(middles), np.array(_halves(middles))
            )
        return kept

    @staticmethod
    def _parts(
        train: Train, pulled: tuple[object, ...] | None = None
    ) -> list[tuple[object, float]]:
        """Each part of the train and how far its middle is behind the train's front, in cells:
        its engine in the look `pulled`, or else in its train's own (engine_look), its tender and
        the further sections of an engine of several in its engine's look, each car behind it
        (Train.behind) of the generation it is built as, behind a maglev in the maglev's look, and last the second engine at its
        back if it has one, in its engine's look too. They reach back as far as the train is long
        (Train.length)."""
        model = ENGINES[train.engine]
        pulled = pulled or engine_look(train.engine, train.name)
        parts: list[tuple[object, float]] = [(pulled, model.half)]
        back = 2 * model.half
        if model.tender is not None:
            back += COUPLING + model.tender_half
            parts.append(((Look.TENDER, *pulled[1:]), back))
            back += model.tender_half
        for index, (_, half) in enumerate(model.sections):
            back += COUPLING + half
            parts.append(((Look.UNIT, *pulled[1:], index), back))
            back += half
        engine = sim_trains.ENGINES[train.engine]
        for index, car in enumerate(train.behind):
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
        shown: _Shown,
        origin: tuple[int, int],
        scale: float,
    ) -> None:
        """Puffs of smoke rising from the chimney of each engine shown that has one and drifting
        back over its train, all worked out at once. None zoomed so far out that even the biggest
        puff has a radius under SMALLEST_SMOKE."""
        if (1.5 + 4.0) * SCALE * scale < SMALLEST_SMOKE:
            return
        smoking = [
            k
            for k, (train, lead) in enumerate(zip(shown.trains, shown.leads, strict=True))
            if lead
            and ENGINES[train.engine].chimney is not None
            and not (k in shown.meetings and shown.meetings[k].nose_in)
        ]
        if not smoking:
            return
        chimneys = [ENGINES[shown.trains[k].engine].chimney for k in smoking]
        along, tall = np.array(chimneys, dtype=np.float64).T * SCALE
        # How far the engine runs over the picture, and climbs, for each cell ahead.
        ahead = shown.runs[:, smoking] / (2 * BOGIES * shown.halves[smoking])
        climbing = shown.climbs[smoking] / (2 * BOGIES * shown.halves[smoking])
        x, y = shown.middles[:, smoking] + ahead * along
        y = y - shown.lifts[smoking] - shown.rises[smoking] - climbing * along
        up = float(np.hypot(*self.world.projection.matrix[:, 0])) * HEIGHT_PER_WIDTH
        phases = np.array([(shown.trains[k].along * 6.0) % 1.0 for k in smoking])
        age = (np.arange(PUFFS)[None, :] + phases[:, None]) / PUFFS
        drift = age * 0.5 * SCALE
        sx = origin[0] + (x[:, None] - ahead[0][:, None] * drift) * scale
        rise = (tall[:, None] + age * 0.35 * SCALE) * up
        sy = origin[1] + (y[:, None] - ahead[1][:, None] * drift - rise) * scale
        radius = (1.5 + age * 4.0) * SCALE * scale
        colours = _packed(
            [dark + (thin - dark) * age for dark, thin in zip(SMOKE, THIN_SMOKE, strict=True)]
            + [0.75 * (1 - age)]
        )
        puffs = (each.ravel().tolist() for each in (sx, sy, radius, colours))
        for px, py, r, colour in zip(*puffs, strict=True):
            draw_list.add_circle_filled((px, py), r, colour)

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
        kept = [
            fine for kept_look, fine, between in self._pages if (kept_look, between) == (look, 0)
        ]
        if not kept:
            return None, factor
        fine = min(kept, key=lambda each: (abs(each - factor), -each))
        self._pages.move_to_end((look, fine, 0))
        return self._pages[(look, fine, 0)], fine

    def _pages_of(self, look: object, factor: int) -> _Pages:
        """The pages a look shows from at this zoom: the one running its HEADINGS
        (_page_or_nearest) and those running the headings between them drawn so far as finely;
        the sheet's at zooms that need no finer, or with nothing drawn yet."""
        page, fine = (None, 1) if factor == 1 else self._page_or_nearest(look, factor)
        if page is None:
            return SHEET
        keys = [(look, fine, between) for between in range(1, BETWEEN)]
        pages = (page, *(self._pages.get(key) for key in keys))
        for key in keys:
            if key in self._pages:
                self._pages.move_to_end(key)
        return _Pages(pages, fine, tuple(each is not None for each in pages))

    def _draw_between(self, shown: _Shown, factor: int) -> None:
        """Has the looks on the screen drawn running the headings between HEADINGS too, so they
        turn smoothly round bends: once every one of them has its first page as fine as this
        zoom wants and no chunk of the map waits to be painted, a page for each of the page's
        workers at a time, while PAGES_BUDGET has room for them."""
        if factor == 1 or not shown.looks:
            return
        looks = list(dict.fromkeys(shown.looks))
        if any((look, factor, 0) not in self._pages for look in looks):
            return
        workers = page_workers()
        painter = None if workers is None else workers.painter
        if painter is not None and painter.waiting():
            return
        keys = [(look, factor, between) for between in range(BETWEEN) for look in looks]
        wanted = [key for key in keys if key not in self._pages]
        for key in wanted[: len(workers.ready) or 1 if workers is not None else 1]:
            room = self._pages[key[0], factor, 0].bytes
            # One page a frame, as each goes to the graphics card whole.
            if not self._let_go(set(keys), room) or self._page(*key) is not None:
                return

    def _whole_sheet(self, wanted: set[object]) -> Texture:
        """The sprite sheet at its own size, for zooms that need it no bigger, made again with
        every look drawn so far once it lacks one of those `wanted`."""
        if self._sheet is None or not wanted <= self._sheet_looks:
            image = np.ascontiguousarray(self.sprites.image[: self.sprites.height])
            self._sheet = hello_imgui.create_texture_gpu_from_rgba_data(image)
            self._sheet_shape = (image.shape[1], image.shape[0])
            self._sheet_looks = {look for look, _ in self.sprites.places}
        return self._sheet

    def _page(self, look: object, factor: int, between: int = 0) -> _Page | None:
        """A texture of one look's pictures every way round, drawn `factor` times as fine as the
        sheet with their fine details, or None until it is drawn: a few pictures each frame,
        while the frame has not spent its PAGES_TIME. They run the HEADINGS, or those `between`
        of BETWEEN steps on from each towards the next. Only the looks on screen get one: the
        whole sheet that fine on a sharp screen is too big a texture for many graphics cards,
        which draw it black."""
        key = (look, factor, between)
        page = self._pages.get(key)
        if page is not None:
            self._pages.move_to_end(key)
            return page
        workers = page_workers()
        if key not in self._local and workers is not None and workers.ready:
            if key not in self._asked:
                asked = pickle.dumps(
                    (self._matrix, look, factor, PAGE_WIDTH * factor, between / BETWEEN),
                    protocol=pickle.HIGHEST_PROTOCOL,
                )
                if workers.ask_page(key, look, asked):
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
        painter = self._painters.get((look, factor))
        if painter is None:
            painter = self._painters[look, factor] = FinePainter(self._matrix, look, factor)
            if len(self._painters) > PAINTERS_KEPT:
                self._painters.popitem(last=False)
        pictures = self._painting.setdefault(key, [])
        while len(pictures) < HEADINGS and time.perf_counter() <= self._paging_until:
            pictures.append(painter.picture(len(pictures) + between / BETWEEN))
        if len(pictures) < HEADINGS:
            return None
        del self._painting[key]
        return self._made_page(key, *page_of(pictures, PAGE_WIDTH * factor))

    def _made_page(
        self,
        key: PageKey,
        pixels: npt.NDArray[np.uint8],
        spots: dict[int, tuple[int, int, int, int, int, int]],
    ) -> _Page:
        """Keeps a page drawn here or in a worker, as a texture."""
        texture = hello_imgui.create_texture_gpu_from_rgba_data(np.ascontiguousarray(pixels))
        page = self._pages[key] = _Page(
            texture, (pixels.shape[1], pixels.shape[0]), spots, pixels.nbytes
        )
        return page

    def _let_go(self, drawn: set[PageKey], room: int = 0) -> bool:
        """Lets go of the pages not drawn lately, of any zoom, while they leave less than `room`
        bytes of PAGES_BUDGET; returns whether they leave it now."""
        held = sum(page.bytes for page in self._pages.values()) + room
        for key in list(self._pages):
            if held <= PAGES_BUDGET:
                break
            if key not in drawn:
                held -= self._pages.pop(key).bytes
        return held <= PAGES_BUDGET


class StoodOn(NamedTuple):
    """The ground a part of a train stands on, as it lies across the screen: how far down it lies
    under the part's middle, where across that is, and how many pixels further down for each
    pixel across it lies, as far as it reaches either side."""

    ground: float
    middle: float = 0.0
    slope: float = 0.0
    reach: float = 0.0

    def at(self, x: float) -> float:
        """How far down the screen it lies `x` across it."""
        return self.ground + self.slope * min(max(x - self.middle, -self.reach), self.reach)

    def seen_from(self, x: float, y: float) -> StoodOn:
        """The same counted from another point of the screen."""
        return StoodOn(self.ground - y, self.middle - x, self.slope, self.reach)


def in_front(line: Path, across: tuple[float, float], stood_on: StoodOn, behind: float) -> bool:
    """Whether a guideway whose beams stand over `line` on the ground, as drawn on the screen,
    stands in front of a part of a train drawn `across` the screen between two points: somewhere
    across the part, the ground under the guideway lies no more than `behind` further up the
    screen than the ground the part is `stood_on` there. A guideway the part crosses under, or
    runs under, stands in front of it; one beside it further up the map stands behind it."""
    left, right = across
    return any(left <= x <= right and y >= stood_on.at(x) - behind for x, y in line)


def _meet(one: tuple[float, ...], other: tuple[float, ...]) -> bool:
    """Whether two boxes on the screen, left, top, right and bottom, overlap."""
    return one[0] < other[2] and other[0] < one[2] and one[1] < other[3] and other[1] < one[3]


def legs_in_front(
    legs: Sequence[tuple[Path, RGB, float]], across: tuple[float, float], stood_on: StoodOn
) -> list[tuple[Path, RGB]]:
    """The legs of a guideway's piers (TrackArt.guideway_cover) standing in front of a part of a
    train drawn `across` the screen between two points: those reaching across the part whose feet
    stand further down the screen than the ground the part is `stood_on` where they stand, on
    the near side of the track it runs on."""
    left, right = across
    found = []
    for shape, colour, foot in legs:
        low, high = min(x for x, _ in shape), max(x for x, _ in shape)
        if low <= right and high >= left and foot > stood_on.at((low + high) / 2):
            found.append((shape, colour))
    return found


def _draw_cover(draw_list: imgui.ImDrawList, cover: GuidewayCover, origin: tuple[int, int]) -> None:
    """Draws a guideway's beams and crossheads (TrackArt.guideway_cover) from the screen's art
    origin `origin`, then the grooves along the beams and what stands on them where they end."""
    ox, oy = origin
    _draw_strips(draw_list, cover.strips, origin)
    groove = _u32(GUIDEWAY_GROOVE)
    for line in cover.grooves:
        points = [imgui.ImVec2(x + ox, y + oy) for x, y in line]
        draw_list.add_polyline(points, groove, cover.groove_width, 0)
    _draw_strips(draw_list, cover.ends, origin)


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


@cache
def _opaque() -> int:
    return imgui.color_convert_float4_to_u32(imgui.ImVec4(1.0, 1.0, 1.0, 1.0))


def _see_through(alpha: float) -> int:
    """White for a picture to be drawn in its own colours, `alpha` of the way out of sight to
    solid."""
    if alpha >= 1.0:
        return _opaque()
    return imgui.color_convert_float4_to_u32(imgui.ImVec4(1.0, 1.0, 1.0, alpha))


def _dimmed(white: int, light: float) -> int:
    """The white a picture is drawn in (_see_through) with only so much light on it."""
    grey = round(255 * light)
    return (white & 0xFF000000) | grey << 16 | grey << 8 | grey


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


@dataclass(frozen=True)
class _Pages:
    """The pages a look shows from, all `fine` times as fine as the sheet: for each of BETWEEN
    steps on from HEADINGS the page whose pictures run so, and which steps it has pictures for;
    without any page it shows from the sheet, which has the first."""

    pages: tuple[_Page | None, ...]
    fine: int
    drawn: tuple[bool, ...]


# What a look shows from where its pages are not drawn yet, or the sheet is as fine as they need be.
SHEET = _Pages((), 1, tuple(between == 0 for between in range(BETWEEN)))


@dataclass(frozen=True, eq=False)
class _Body:
    """The parts of a train, front to back, each its look, how far its middle lies behind the
    train's front and half its length, in cells; and the engine and cars they were worked out
    from."""

    made_of: tuple[object, ...]
    looks: list[object]
    middles: npt.NDArray[np.float64]
    halves: npt.NDArray[np.float64]

    @property
    def engine(self) -> _Body:
        """The engine alone, without its tender and what it pulls."""
        return _Body(self.made_of, self.looks[:1], self.middles[:1], self.halves[:1])


@dataclass(frozen=True, eq=False)
class _Cuts:
    """The picture each part shows, cut from the page of its look or the sheet: the texture it is
    in, where in that it lies (its left, top, right and bottom, a row each), where its corners
    lie from the part's middle as it is drawn, clockwise from its top left, across and down in
    art pixels, and how far past the way it runs the part does, in radians."""

    refs: list[imgui.ImTextureRef]
    uvs: npt.NDArray[np.float64]
    corners: npt.NDArray[np.float64]
    turned_by: npt.NDArray[np.float64]


# No points on the rails, of no parts.
NO_POINTS = np.zeros((3, 0))


@dataclass(frozen=True, eq=False)
class _Shown:
    """The parts of trains that show, an entry for each: its train, its look, whether it is the
    engine at the front, half its length in cells, its middle on the map and which way it runs
    there, in radians; its middle in the picture as it would lie on level ground, how far over
    the picture the point it stands on the rails at ahead lies from the one behind, and how many
    art pixels higher, how far the ground lifts it and how high over the ground its track runs;
    how the ground it stands on lies across the picture (StoodOn: its slope and its reach); and
    whether it is a maglev's, on a guideway. And of those that are engines in the stalls of
    engine sheds the part of the screen their fronts show in (TrainLayer._nose), by their place
    among the rest, and where those at the mouth of a tunnel meet it."""

    trains: list[Train]
    looks: list[object]
    leads: list[bool]
    halves: npt.NDArray[np.float64]
    points: npt.NDArray[np.float64]
    headings: npt.NDArray[np.float64]
    middles: npt.NDArray[np.float64]
    runs: npt.NDArray[np.float64]
    climbs: npt.NDArray[np.float64]
    lifts: npt.NDArray[np.float64]
    rises: npt.NDArray[np.float64]
    stood_on: npt.NDArray[np.float64]
    guided: npt.NDArray[np.bool_]
    noses: dict[int, tuple[Vec2, Vec2]]
    meetings: dict[int, Meeting]

    @classmethod
    def of(
        cls,
        world: PixelWorld,
        trains: list[Train],
        looks: list[object],
        leads: list[bool],
        halves: npt.NDArray[np.float64],
        ahead: npt.NDArray[np.float64],
        behind: npt.NDArray[np.float64],
        noses: dict[int, tuple[Vec2, Vec2]],
        meetings: dict[int, Meeting],
    ) -> _Shown:
        """Parts standing on the rails at the points `ahead` of their middles and `behind` them
        (lanes.Stand): a stiff body between the two, each lifted with the rails under it."""
        count = len(looks)
        xs, ys = (np.concatenate((ahead[k], behind[k])) for k in (0, 1))
        px, py = world.projection.to_pixels(xs, ys)
        lifts = world.rail_lifts(xs.tolist(), ys.tolist())
        guided = np.array([sim_trains.ENGINES[train.engine].maglev for train in trains], bool)
        rises = (ahead[2] + behind[2]) / 2 + GUIDEWAY_LIFT * guided
        picture = np.stack([px, py])
        runs = picture[:, :count] - picture[:, count:]
        headings = np.arctan2(ahead[1] - behind[1], ahead[0] - behind[0])
        climbs = lifts[:count] - lifts[count:]
        # Along the part, or straight across it where it runs steeply up or down the picture.
        ends = np.stack([runs[0], runs[1] - climbs]) / (2 * BOGIES)
        sides = _sides(world.projection.matrix, headings)
        way = np.where(np.abs(ends[0]) >= np.abs(sides[0]), ends, sides)
        return cls(
            trains,
            looks,
            leads,
            halves,
            (ahead[:2] + behind[:2]) / 2,
            headings,
            (picture[:, :count] + picture[:, count:]) / 2,
            runs,
            ahead[2] - behind[2] + climbs,
            (lifts[:count] + lifts[count:]) / 2,
            rises,
            np.stack([way[1] / way[0], np.abs(way[0])]),
            guided,
            noses,
            meetings,
        )


# Which way on the screen an engine shown on its own faces: to the right and a little down, so
# its side and a bit of its front show.
SHOWN_FACING = (0.95, 0.3)


def engine_picture(
    sprites: TrainSprites | GrownTrainSprites,
    matrix: npt.NDArray[np.float64],
    engine: str,
    times: int = 1,
    livery: str | None = None,
) -> Pixels:
    """An engine with its tender, as the map draws it, facing SHOWN_FACING, in its own look or
    in one of its other `livery`s: RGBA at the size of the sprite sheet, or `times` as many
    pixels each way with its fine details."""
    shown = _engine_shown(engine, livery)
    return train_picture(sprites, matrix, Train("", engine=engine), times, shown=shown)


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
) -> Pixels:
    """A whole train, its engine, tender and cars, as the map draws it, facing `shown_facing` on
    the screen, its engine in the look `shown` if given: RGBA at the size of the sprite sheet,
    or `times` as many pixels each way with its fine details."""
    heading = shown_heading(matrix, shown_facing)
    ahead = matrix @ (math.cos(heading), math.sin(heading)) * DETAIL * times
    key = tuple(float(v) for v in matrix.ravel())
    placed = []
    parts = TrainLayer._parts(train, shown)
    for look, back in parts:
        if times == 1:
            x, y, w, h, anchor_x, anchor_y = sprites.place(look, heading)
            pixels = sprites.image[y : y + h, x : x + w]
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


def _halves(middles: Sequence[float]) -> list[float]:
    """Half the length of each part of a train whose middles lie so far behind its front, each
    COUPLING from the next."""
    halves: list[float] = []
    end = 0.0
    for middle in middles:
        halves.append(middle - end)
        end = middle + halves[-1] + COUPLING * SCALE
    return halves


def _sides(
    matrix: npt.NDArray[np.float64], headings: npt.NDArray[np.float64]
) -> npt.NDArray[np.float64]:
    """How far across and down the picture the side of each part running these headings lies from
    its middle."""
    return matrix @ np.stack([-np.sin(headings), np.cos(headings)]) * PART_WIDE


def _nearest(
    headings: npt.NDArray[np.float64], drawn: npt.NDArray[np.bool_]
) -> tuple[npt.NDArray[np.int64], npt.NDArray[np.int64], npt.NDArray[np.float64]]:
    """Which picture of its look's runs closest to each part's heading, in radians: by which of
    HEADINGS it runs from and how many of BETWEEN steps on from it, of the steps its look is
    `drawn` at, and how far past the picture's way the part runs."""
    steps = headings / (2 * math.pi) * HEADINGS
    past = np.arange(BETWEEN)[:, None] / BETWEEN
    nearest = np.rint(steps - past)
    off = steps - past - nearest
    between = np.where(drawn.T, np.abs(off), np.inf).argmin(axis=0)
    parts = np.arange(len(headings))
    index = nearest[between, parts].astype(np.int64) % HEADINGS
    return index, between, off[between, parts] * (2 * math.pi / HEADINGS)


def _turns(
    matrix: npt.NDArray[np.float64],
    headings: npt.NDArray[np.float64],
    turned_by: npt.NDArray[np.float64],
    halves: npt.NDArray[np.float64],
) -> npt.NDArray[np.float64]:
    """How each part's picture, drawn running `turned_by` radians short of its heading, is moved
    on the screen to show it running its heading: two rows of a matrix and a row of how far it
    then shifts across and down, in art pixels, an entry for each part. A flat picture can't turn
    as the part standing in it does, so it is moved as comes closest for a box as long as the
    part, PART_WIDE either side and PART_TALL high: for the few degrees between one picture and
    the next that keeps the ends of a car on the rails and its walls upright."""
    up = float(np.hypot(*matrix[:, 0])) * HEIGHT_PER_WIDTH * PART_TALL / 2
    drawn = headings - turned_by
    ends, was_ends = (matrix @ np.stack([np.cos(a), np.sin(a)]) * halves for a in (headings, drawn))
    sides, was_sides = (_sides(matrix, a) for a in (headings, drawn))
    # The least squares over the box's corners, about its middle: what its ends, its sides and
    # its height add to how its points as drawn lie with each other, and with where they go.
    was = np.einsum("in,jn->ijn", was_ends, was_ends) + np.einsum(
        "in,jn->ijn", was_sides, was_sides
    )
    now = np.einsum("in,jn->ijn", ends, was_ends) + np.einsum("in,jn->ijn", sides, was_sides)
    was[1, 1] += up * up
    now[1, 1] += up * up
    size = was[0, 0] * was[1, 1] - was[0, 1] * was[1, 0]
    back = np.array([[was[1, 1], -was[0, 1]], [-was[1, 0], was[0, 0]]]) / size
    turn = np.einsum("ikn,kjn->ijn", now, back)
    return np.stack([*turn, np.stack([turn[0, 1] * up, (turn[1, 1] - 1.0) * up])])


def _tilts(
    runs: npt.NDArray[np.float64], climbs: npt.NDArray[np.float64]
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
    """How each part's picture is sheared to the slope its track climbs, on a bridge's ramp and
    over hills alike, from how far across and down the picture and how much higher the point it
    stands on the rails at ahead lies than the one behind: each point moved up the screen as far
    as the track under it climbs, by so much for each pixel across and stretched so many times
    down, never across it, so a car stays as wide as it is; which lengthens or shortens it where
    the track runs up or down the screen."""
    per = climbs / np.maximum((runs * runs).sum(axis=0), 1e-12)
    level = np.abs(climbs) < 1e-6
    lean = np.where(level, 0.0, -per * runs[0])
    return lean, np.where(level, 1.0, np.clip(1.0 - per * runs[1], 0.6, 1.6))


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


@dataclass(frozen=True, slots=True)
class _Picture:
    """A part's picture as the train layer draws it: the texture it is in, its corners on the
    screen clockwise from its top left and where in the texture they lie, whether it is drawn
    just as it lies there, the colour it is drawn in, the box it covers on the screen, the
    rectangles it is clipped to, whether the part is a maglev's, the ground it stands on on the
    screen, where on the map it is, the cell of a tunnel whose portal may stand before it and the
    strips of the screen it grows dark in as it runs into one (_dusk)."""

    ref: imgui.ImTextureRef
    corners: list[Vec2]
    uv: tuple[float, float, float, float]
    as_drawn: bool
    color: int
    box: tuple[float, float, float, float]
    clips: tuple[tuple[Vec2, Vec2], ...]
    guided: bool
    stood_on: StoodOn
    place: Place
    portal: Cell | None
    dusk: tuple[tuple[float, float, float], ...]

    def draw(self, draw_list: imgui.ImDrawList) -> None:
        for clip in self.clips:
            draw_list.push_clip_rect(*clip, True)
        if self.dusk:
            for left, right, light in self.dusk:
                draw_list.push_clip_rect((left, -OFF_SCREEN), (right, OFF_SCREEN), True)
                self._draw(draw_list, _dimmed(self.color, light))
                draw_list.pop_clip_rect()
        else:
            self._draw(draw_list, self.color)
        for _ in self.clips:
            draw_list.pop_clip_rect()

    def _draw(self, draw_list: imgui.ImDrawList, color: int) -> None:
        left, top, right, bottom = self.uv
        one, two, three, four = self.corners
        if self.as_drawn:
            draw_list.add_image(self.ref, one, three, (left, top), (right, bottom), color)
        else:
            uvs = (left, top), (right, top), (right, bottom), (left, bottom)
            draw_list.add_image_quad(self.ref, one, two, three, four, *uvs, color)


def _dusk(clip: tuple[Vec2, Vec2], dark: float) -> tuple[tuple[float, float, float], ...]:
    """The strips of the screen a part of a train running into a tunnel is drawn in, from the light
    over `dark` points into the dark behind the side of `clip` it is cut off at: where each starts
    and ends and how much light falls there; none where it is not cut off at a side or too small for
    it to show."""
    (left, _), (right, _) = clip
    steps = min(DUSK_STEPS, int(dark / DUSK_STEP))
    if steps < 2 or (left == -OFF_SCREEN) == (right == OFF_SCREEN):
        return ()
    end, into = (left, -1.0) if right == OFF_SCREEN else (right, 1.0)
    edges = [round(end - into * dark * (1 - k / steps)) for k in range(steps)]
    edges = [-into * OFF_SCREEN, *edges, into * OFF_SCREEN]
    return tuple(
        (min(a, b), max(a, b), 1 - k / (steps + 1))
        for k, (a, b) in enumerate(itertools.pairwise(edges))
    )


def _in_order(
    shown: _Shown, boxes: npt.NDArray[np.float64], matrix: npt.NDArray[np.float64]
) -> list[int]:
    """The parts in the order they are drawn, back to front, maglevs after all the others: by how
    far down the picture the ground under their middles lies. Where the pictures of two trains
    overlap, `boxes` on the screen, the part standing further down the map in the columns they
    share is drawn over the other, though its middle lies further up, as a long car's on the
    nearer of two tracks side by side may; and one on a bridge over one right under it."""
    x, y = shown.middles
    order = np.lexsort((y, shown.guided))
    trains = {id(train): k for k, train in enumerate(shown.trains)}
    owner = np.array([trains[id(train)] for train in shown.trains])[order]
    first, then = _overlapping(boxes[:, order], shown.guided[order])
    if not (owner[first] != owner[then]).any():
        return order.tolist()
    ends = shown.runs[:, order] / (2 * BOGIES)
    sides = _sides(matrix, shown.headings[order])
    x, y, high = x[order], y[order], shown.rises[order] >= HIGH
    wide = np.abs(ends[0]) + np.abs(sides[0])
    from_left = np.maximum((x - wide)[first], (x - wide)[then])
    to_right = np.minimum((x + wide)[first], (x + wide)[then])
    column = (from_left + to_right) / 2
    (down, thick), (other, others) = (
        _down_at(column - x[each], ends[:, each], sides[:, each]) for each in (first, then)
    )
    down, other = y[first] + down, y[then] + other
    crossing = (high[first] != high[then]) & (np.abs(down - other) < thick + others)
    after = np.where(crossing, high[first], down > other + 1e-6)
    same = owner[first] == owner[then]
    meets = same | (from_left < to_right)
    wrong = ~same & meets & after
    if not wrong.any():
        return order.tolist()
    first, then = np.where(wrong, then, first), np.where(wrong, first, then)
    return order[_put_behind(len(order), first[meets].tolist(), then[meets].tolist())].tolist()


def _overlapping(
    boxes: npt.NDArray[np.float64], guided: npt.NDArray[np.bool_]
) -> tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]]:
    """Every two of the boxes that overlap, both of them `guided` or neither, by their places:
    the earlier of each two, and the later."""
    left, top, right, bottom = boxes
    count = len(left)
    from_left = np.argsort(left, kind="stable")
    reach = np.searchsorted(left[from_left], right[from_left]) - np.arange(count) - 1
    reach = np.maximum(reach, 0)
    one = np.repeat(np.arange(count), reach)
    other = one + 1 + np.arange(len(one)) - np.repeat(np.cumsum(reach) - reach, reach)
    one, other = from_left[one], from_left[other]
    both = (top[one] < bottom[other]) & (top[other] < bottom[one]) & (guided[one] == guided[other])
    one, other = one[both], other[both]
    return np.minimum(one, other), np.maximum(one, other)


def _down_at(
    across: npt.NDArray[np.float64],
    ends: npt.NDArray[np.float64],
    sides: npt.NDArray[np.float64],
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
    """Where the ground each part stands on lies in a column of the picture `across` from its
    middle, the part's ground reaching from there `ends` and `sides` either way: how far down
    from its middle the middle of it lies, and how far it reaches up and down from there. It runs
    along the part, or straight across one running steeply, then over into its corner."""
    inner = np.abs(np.abs(ends[0]) - np.abs(sides[0]))
    wide = np.abs(ends[0]) + np.abs(sides[0])
    along = np.abs(ends[0]) >= np.abs(sides[0])
    (way_x, way_y), (over_x, over_y) = np.where(along, (ends, sides), (sides, ends))
    slope = way_y / way_x
    corner = np.sign(ends[0]) * ends[1] + np.sign(sides[0]) * sides[1]
    off = np.minimum(np.abs(across), wide)
    past = np.maximum(off - inner, 0.0) / np.maximum(wide - inner, 1e-9)
    down = np.minimum(off, inner) * slope + (corner - inner * slope) * past
    return np.sign(across) * down, np.abs(over_y - over_x * slope) * (1.0 - past)


def _put_behind(count: int, behind: list[int], before: list[int]) -> list[int]:
    """`count` things in order, but each of those `behind` put before the one of `before` in the
    same place in the lists: as few moved as that takes, and in a ring of them one left."""
    waits: dict[int, list[int]] = {}
    for far, near in zip(behind, before, strict=True):
        waits.setdefault(near, []).append(far)
    placed: list[int] = []
    # What is not placed yet, waiting for others to be placed, or placed.
    state = [0] * count
    for start in range(count):
        waiting = [start]
        while waiting:
            k = waiting[-1]
            first = [each for each in waits.get(k, ()) if not state[each]] if not state[k] else []
            if state[k] == 2 or not first:
                waiting.pop()
                if state[k] != 2:
                    placed.append(k)
                state[k] = 2
                continue
            state[k] = 1
            waiting += sorted(first, reverse=True)
    return placed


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


def _in_shed(railway: Railway, train: Train, point: Point) -> bool:
    """Whether a point of a train going into an engine shed, standing in it or coming out of it
    lies in the shed's cell, where it is inside and not drawn, as a train in a tunnel isn't."""
    if not train.shed:
        return False
    row, col = railway.constructions.tile_map.grid.cell_at(*point)
    return railway.constructions.shed_at((int(row), int(col))) is not None
