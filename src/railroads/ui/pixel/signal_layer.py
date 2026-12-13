"""Shows the block signals (railroads.sim.signals) over the pixel map as old semaphores, models lit
like the trains and buildings (railroads.ui.pixel.art.signals): each stands on the right of the way
trains pass it, a little before the block it guards and clear of the track's bank and of any street
along the cell's edge, its arm reaching over towards the track. At danger the arm lies level and
its lantern shines red; once the way past the signal is set for a train coming to it, the arm rises
and the lantern shines green through its other glass. On a maglev guideway a signal is a post off
the side of the beam with a board of two lamps instead. A signal is as big beside what it stands by
at every zoom; from far off only its lamps show, as points of light that tell at a glance where
trains wait."""

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
import numpy.typing as npt
from imgui_bundle import imgui

from railroads.sim.constructions import Constructions, guideway_of
from railroads.sim.grids import Cell
from railroads.sim.railway import Railway
from railroads.sim.signals import (
    Blocks,
    SignalSpot,
    blocks_of,
    cleared_signals,
    occupied_signals,
)
from railroads.sim.trains import ENGINES, Point
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT, IsoCamera, Vec2
from railroads.ui.pixel.art import signals as art
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.before_trains import BeforeTrains, Box, Place
from railroads.ui.pixel.relief import Elevation
from railroads.ui.pixel.signal_pictures import SignalSheet, fine_for
from railroads.ui.pixel.track_art import (
    BRIDGE_WIDTH,
    GUIDEWAY_LIFT,
    GUIDEWAY_WIDTH,
    TRACK_SIZE,
    track_spread,
)
from railroads.ui.pixel.world import PixelWorld

type Floats = npt.NDArray[np.float64]
type Bools = npt.NDArray[np.bool_]

# How far to the side of the middle of the outer track a signal stands, in cells, clear of its
# bank; and how far before the edge of the cell its block begins in, short of a street along it
# and just past the front of a train waiting at it (railroads.sim.signals.SIGNAL_GAP).
SIDE = 0.0495
BEFORE = 0.13
# How far before that edge one on a bracket stands, with no street to keep clear of, and how far
# past it one stands where the cell before it is a tunnel: beside the portal.
BEFORE_ON_BRACKET = 0.0364
PAST_PORTAL = 0.0291
# How far from the middle of the outer track one on the side of a bridge and of a guideway stands,
# on its bracket, in cells.
OFF_BRIDGE = BRIDGE_WIDTH / 2 * TRACK_SIZE + art.BRACKET / CELL_METRES
OFF_GUIDEWAY = GUIDEWAY_WIDTH / 2 + art.BRACKET / CELL_METRES
# Signals standing closer than this, in cells, share a mast, with an arm for each, at most
# railroads.ui.pixel.art.signals.MOST_ARMS of them.
SHARED = 0.1
# How long a signal takes to change from danger to clear or back, in seconds.
SWING = 0.5
# How many pixels of the screen an art pixel must cover before masts show; below it only the lamps
# do.
MASTS_FROM = 4
# How fine the signals must be shown for the shadows of their arms to show.
ARMS_CAST_FROM = 8
WHITE = 0xFFFFFFFF


class _Arm(NamedTuple):
    """A signal hung on a mast: which it is, by whether it stands on a guideway, the cell its
    block begins in and the point trains enter that by, and the way its arm reaches."""

    key: tuple[bool, Cell, Point]
    way: int


class _Mast(NamedTuple):
    """The arms of a mast, the highest first, whether it stands on a guideway, whether trains pass
    behind it or under its arms, the way the bracket it stands on reaches, if it does, and where
    they pass it."""

    arms: list[_Arm]
    guided: bool
    near: bool
    bracket: int | None
    place: Place


@dataclass(frozen=True, eq=False)
class _Masts:
    """Every mast, back to front: where each stands on the map and on the picture were the ground
    level, and how many art pixels over the ground."""

    masts: list[_Mast]
    points: Floats
    x: Floats
    y: Floats
    rises: Floats


class _Shown(NamedTuple):
    """A mast on the screen: where its foot stands there and how clear each of its arms shows."""

    mast: _Mast
    foot: Vec2
    clear: list[float]


class SignalLayer:
    def __init__(self, world: PixelWorld) -> None:
        self.world = world
        # How clear each signal shows, from 0 at danger to 1 clear.
        self._clear: dict[tuple[bool, Cell, Point], float] = {}
        self._masts_for: tuple[Blocks, Blocks, _Masts] | None = None
        # How far the ground under each mast is lifted, for the ground it was worked out on.
        self._lifts_for: tuple[_Masts, Elevation, int, Floats] | None = None
        self._sheets: dict[tuple[int, bool], SignalSheet] = {}
        self._before = BeforeTrains(world)
        # The masts that show, for the frame they were found on: the far and the near signals are
        # drawn on the same frame.
        self._shown_for: tuple[int, list[_Shown]] | None = None

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        railway: Railway,
        camera: IsoCamera,
        center: Vec2,
        near: bool,
    ) -> None:
        """Draws the signals on the far side of their track from the viewer, to show behind the
        trains drawn next, with the shadows of all of them, or with `near` those on the near side,
        drawn after the trains so they show in front of them."""
        scale = camera.pixel_scale or camera.cell_width / PIXEL_CELL_WIDTH
        density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
        device = max(1, int(scale * density))
        middle = self.world.projection.to_pixels(camera.center_x, camera.center_y)
        origin = (
            round(center[0] - float(middle[0]) * scale),
            round(center[1] - float(middle[1]) * scale),
        )
        shown = self._shown(railway, origin, scale, density, again=near)
        if not shown:
            return
        fine, lamps = fine_for(device), device < MASTS_FROM
        pen = _Pen(draw_list, self._sheet(fine, lamps), device // fine / density)
        if lamps:
            for each in shown:
                if each.mast.near == near:
                    pen.lamps(*each)
            return
        if not near:
            for each in shown:
                if each.mast.bracket is None:
                    pen.shadow(*each)
        for each in shown:
            if each.mast.near == near:
                pen.mast(*each)
                pen.lamps(*each)
                box, place = pen.box(each.mast, each.foot), each.mast.place
                self._before.draw_over(draw_list, box, place, origin, scale, density)

    def _sheet(self, fine: int, lamps: bool) -> SignalSheet:
        sheet = self._sheets.get((fine, lamps))
        if sheet is None:
            glass = art.GLASS * art.ACROSS
            sheet = self._sheets[fine, lamps] = SignalSheet(fine, glass, lamps)
        return sheet

    def _shown(
        self, railway: Railway, origin: tuple[int, int], scale: float, density: int, again: bool
    ) -> list[_Shown]:
        """The masts on the screen, each with its foot on a whole pixel: found once a frame, and
        their arms moved on as they are."""
        frame = imgui.get_frame_count()
        if again and self._shown_for is not None and self._shown_for[0] == frame:
            return self._shown_for[1]
        masts = self._masts(railway.constructions)
        shown: list[_Shown] = []
        if masts.masts:
            up = masts.y - self._lifts(masts) - masts.rises
            x = np.round((origin[0] + masts.x * scale) * density) / density
            y = np.round((origin[1] + up * scale) * density) / density
            size, room = imgui.get_io().display_size, ROOM * scale
            on_screen = (x > -room) & (x < size.x + room) & (y > -room) & (y < size.y + room)
            index = np.flatnonzero(on_screen)
            if index.size:
                wanted = self._wanted(railway)
                step = min(1.0, imgui.get_io().delta_time / SWING)
                for k in index.tolist():
                    mast = masts.masts[k]
                    clear = [self._moved(arm, wanted(arm.key), step) for arm in mast.arms]
                    shown.append(_Shown(mast, (float(x[k]), float(y[k])), clear))
        self._shown_for = (frame, shown)
        return shown

    def _moved(self, arm: _Arm, wanted: float, step: float) -> float:
        """How clear an arm shows once moved on towards how it should."""
        clear = self._clear.get(arm.key, wanted)
        clear += max(-step, min(step, wanted - clear))
        self._clear[arm.key] = clear
        return clear

    def _wanted(self, railway: Railway) -> Callable[[tuple[bool, Cell, Point]], float]:
        """What tells how clear a signal should show: 1 where the way past it is set for a train
        or no train is in its block, 0 otherwise."""
        cleared: dict[bool, set[tuple[Cell, Point]]] = {}
        occupied: dict[bool, set[tuple[Cell, Point]]] = {}
        for level in (False, True):
            trains = [t for t in railway.trains if ENGINES[t.engine].maglev == level]
            cleared[level] = cleared_signals(trains)
            occupied[level] = occupied_signals(blocks_of(railway.constructions, level), trains)

        def wanted(key: tuple[bool, Cell, Point]) -> float:
            level, cell, at = key
            spot = (cell, at)
            return 1.0 if spot in cleared[level] or spot not in occupied[level] else 0.0

        return wanted

    def _lifts(self, masts: _Masts) -> Floats:
        """How many art pixels the ground under each mast is lifted: worked out again only when
        the masts or the ground change."""
        elevation = self.world.elevation
        kept = self._lifts_for
        if (
            kept is None
            or kept[0] is not masts
            or kept[1] is not elevation
            or kept[2] != elevation.grades
        ):
            kept = (masts, elevation, elevation.grades, elevation.lift(*masts.points))
            self._lifts_for = kept
        return kept[3]

    def _masts(self, constructions: Constructions) -> _Masts:
        """The masts of the signals of the rails and of the maglev guideways: put up again only
        when the signals change."""
        blocks = blocks_of(constructions), blocks_of(constructions, guided=True)
        kept = self._masts_for
        if kept is None or kept[0] is not blocks[0] or kept[1] is not blocks[1]:
            kept = (*blocks, self._put_up(constructions, *(each.spots for each in blocks)))
            self._masts_for = kept
        return kept[2]

    def _put_up(
        self, constructions: Constructions, rails: list[SignalSpot], guideways: list[SignalSpot]
    ) -> _Masts:
        spots = rails + guideways
        guided = [False] * len(rails) + [True] * len(guideways)
        if not spots:
            nothing = np.zeros(0)
            return _Masts([], np.zeros((2, 0)), nothing, nothing, nothing)
        at = np.array([spot.at for spot in spots]).T
        ahead = np.array([spot.heading for spot in spots]).T
        ahead = ahead / np.maximum(np.hypot(*ahead), 1e-9)
        right = np.stack([-ahead[1], ahead[0]])
        rises = np.array([self.world.track.rise_at_edge(spot.cell, spot.at) for spot in spots])
        rises += np.where(guided, GUIDEWAY_LIFT, 0.0)
        out = np.array(
            [
                _spread(constructions, spot, level)
                + (OFF_GUIDEWAY if level else OFF_BRIDGE if rise else SIDE)
                for spot, level, rise in zip(spots, guided, rises.tolist(), strict=True)
            ]
        )
        on_track = at - ahead * np.where(rises > 0, BEFORE_ON_BRACKET, BEFORE)
        inside = self._underground(on_track + right * out)
        on_track = np.where(inside, at + ahead * PAST_PORTAL, on_track)
        points = on_track + right * out
        hidden = inside & self._underground(points)
        x, y = self.world.projection.to_pixels(*points)
        # What stands before the trains passing a signal stands before it too.
        passed = np.stack(self.world.projection.to_pixels(*on_track)).T.tolist()
        cells = np.stack(constructions.tile_map.grid.cell_at(*points)).T.tolist()
        ways = self._ways(at, ahead)
        order = [k for k in np.lexsort((x, y)).tolist() if not hidden[k]]
        masts: list[_Mast] = []
        stand: list[int] = []
        for k in order:
            level, way = guided[k], ways[k]
            arm = _Arm((level, spots[k].cell, spots[k].at), _seen_way(way))
            bracket = _nearest(way, art.BRACKETS) if rises[k] else None
            near = _passed_behind(way)
            for mast, first in zip(masts, stand, strict=True):
                if (
                    (mast.guided, mast.near, mast.bracket) == (level, near, bracket)
                    and len(mast.arms) < art.MOST_ARMS
                    and math.hypot(x[first] - x[k], (y[first] - y[k]) / TILT)
                    < SHARED * PIXEL_CELL_WIDTH
                ):
                    mast.arms.append(arm)
                    break
            else:
                (row, col), (px, py) = cells[k], passed[k]
                place = Place((row, col), px, py, float(rises[k]))
                masts.append(_Mast([arm], level, near, bracket, place))
                stand.append(k)
        return _Masts(masts, points[:, stand], x[stand], y[stand], rises[stand])

    def _underground(self, points: Floats) -> Bools:
        return np.array(self.world.underground_all(*points.tolist()), dtype=bool)

    def _ways(self, at: Floats, ahead: Floats) -> list[float]:
        """The way from each signal square to its track, in degrees the way the hands of a clock
        go from the right of the picture."""
        to_pixels = self.world.projection.to_pixels
        (ax, ay), (bx, by) = to_pixels(*at), to_pixels(*(at + ahead))
        headings = np.degrees(np.arctan2((by - ay) / TILT, bx - ax))
        return ((headings - 90) % 360).tolist()


# How far off the screen a mast's foot may stand and the mast or its shadow still show on it, in art
# pixels.
ROOM = 12.0


def _spread(constructions: Constructions, spot: SignalSpot, guided: bool) -> float:
    """How far the outer track lies from the middle of the track a signal stands beside, in cells:
    of the track running over the edge its block begins at, in the cell before it, or past it
    where that is a station, whose platforms hold its tracks further apart."""
    grid = constructions.tile_map.grid
    steps = grid.track_steps()
    x, y = spot.at
    row, col = grid.cell_at(x - 0.02 * spot.heading[0], y - 0.02 * spot.heading[1])
    before = int(row), int(col)
    station = constructions.station_at(before) is not None
    for cell in (before, spot.cell):
        middle = grid.center(*cell)
        pieces = [
            guideway_of(piece) if guided else piece
            for piece in constructions.track_at(cell)
            if (piece.maglev if guided else piece.rails)
            and any(math.dist(middle + steps[end] / 2, spot.at) < 1e-3 for end in piece.ends)
        ]
        if pieces:
            return max(track_spread(piece, station) for piece in pieces)
    return 0.0


def _apart(one: float, other: float) -> float:
    """How far apart two ways are, in degrees."""
    return abs((one - other + 180) % 360 - 180)


def _nearest(way: float, ways: tuple[int, ...]) -> int:
    return min(ways, key=lambda each: _apart(way, each))


def _passed_behind(way: float) -> bool:
    """Whether trains pass behind a signal whose track lies this way from it, or under its arms
    where the track runs straight up the picture beside it."""
    return _apart(way, 270) < 91


def _seen_way(way: float) -> int:
    """The way the arm of a signal reaches whose track lies this way from it: straight over to the
    track, or where that is straight up or down the picture and the arm would not show, turned to
    the trains' side and the viewer's."""
    if _apart(way, 270) < 15:
        return 210
    if _apart(way, 90) < 15:
        return 150
    return _nearest(way, art.WAYS)


class _Pen:
    """Draws masts and what hangs on them from one sheet of pictures, `pixel` points to each of its
    pixels."""

    def __init__(self, draw_list: imgui.ImDrawList, sheet: SignalSheet, pixel: float) -> None:
        self._draw_list = draw_list
        self._sheet = sheet
        self._pixel = pixel

    def _put(self, name: str, at: Vec2, colour: int = WHITE) -> None:
        self._sheet.draw(self._draw_list, name, at, self._pixel, colour)

    def _from(self, at: Vec2, off: Vec2) -> Vec2:
        """The point `off` from another in art pixels, on a whole pixel of the sheet's."""
        fine, pixel = self._sheet.fine, self._pixel
        return at[0] + round(off[0] * fine) * pixel, at[1] + round(off[1] * fine) * pixel

    def box(self, mast: _Mast, foot: Vec2) -> Box:
        """The box of the screen a mast, its arms, their light and its shadow lie in."""
        count = len(mast.arms)
        top = art.board_height(count, 0) if mast.guided else art.arm_height(count, 0)
        art_pixel = self._sheet.fine * self._pixel
        metre = art.ACROSS * art_pixel
        light = art.GLASSES * metre + self._sheet.pictures["red"].right * self._pixel
        out = max((art.END + art.END_ROUND) * metre, light)
        x, y = foot
        shadow = art.shadow_of(top)[0] * art_pixel
        return x - out, y - top * art.UPWARDS * art_pixel - out, x + shadow + out, y + 2 * metre

    def shadow(self, mast: _Mast, foot: Vec2, clear: list[float]) -> None:
        """The shadow of a semaphore on the ground, its arms' only where they are big enough to
        see."""
        count = len(mast.arms)
        left = art.faces_left(mast.arms[0].way)
        self._put(art.shadow_name(art.mast_name(count, left)), foot)
        if self._sheet.fine < ARMS_CAST_FROM:
            return
        lone = art.shadow_of(art.TOP_ARM)
        for index, (arm, risen) in enumerate(zip(mast.arms, clear, strict=True)):
            falls = art.shadow_of(art.arm_height(count, index))
            at = self._from(foot, (falls[0] - lone[0], falls[1] - lone[1]))
            self._put(art.shadow_name(art.arm_name(arm.way, _step(risen))), at)

    def mast(self, mast: _Mast, foot: Vec2, clear: list[float]) -> None:
        """A mast with its arms or boards, their lamps dark."""
        count = len(mast.arms)
        if mast.bracket is not None:
            self._put(f"bracket-{mast.bracket}", foot)
        if mast.guided:
            self._put(f"post-{count}", foot)
        else:
            self._put(art.mast_name(count, art.faces_left(mast.arms[0].way)), foot)
        for index, (arm, risen) in enumerate(zip(mast.arms, clear, strict=True)):
            if mast.guided:
                self._put(f"board-{arm.way}", self._hung(foot, art.board_height(count, index)))
            else:
                at = self._hung(foot, art.arm_height(count, index))
                self._put(art.arm_name(arm.way, _step(risen)), at)

    def lamps(self, mast: _Mast, foot: Vec2, clear: list[float]) -> None:
        """The light of a mast's lamps, red fading out before green comes in."""
        count = len(mast.arms)
        for index, (arm, risen) in enumerate(zip(mast.arms, clear, strict=True)):
            if mast.guided:
                at = self._hung(foot, art.board_height(count, index))
                red, green = art.lamps_at(arm.way)
            else:
                at = self._hung(foot, art.arm_height(count, index))
                red = green = art.lantern_at(arm.way)
            for name, off, light in (
                ("red", red, 1 - 2.5 * risen),
                ("green", green, 2.5 * risen - 1.5),
            ):
                if light > 0:
                    shine = round(255 * min(1.0, light)) << 24 | 0xFFFFFF
                    self._put(name, self._from(at, off), shine)

    def _hung(self, foot: Vec2, height: float) -> Vec2:
        return self._from(foot, (0.0, -height * art.UPWARDS))


def _step(clear: float) -> int:
    """Which of the pictures of an arm rising shows how clear it stands."""
    return round(clear * (art.STEPS - 1))
