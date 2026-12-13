"""The map in the trains window, like a railway map printed on paper: the land and the track on it
(railroads.ui.paper_land), where the schedule runs as a broad line with its stops numbered in the
order the trains call at them, the other stations as small rings, each with its name where there is
room for it, and a small disc where each of its trains is. The wheel zooms it around the mouse,
dragging moves it, clicking a station adds it to the schedule's stops, and resting on one shows its
supply and demand. While the player hovers a good, each station it comes to or is wanted at has how
much a month under its name, and a tag at each side of the map sums up the stations off it that
way."""

import math
import time
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

import numpy as np
import numpy.typing as npt
from imgui_bundle import hello_imgui, imgui
from imgui_bundle import icons_fontawesome_4 as fa

from railroads.kept import Kept
from railroads.sim.clock import QUARTER
from railroads.sim.constructions import TrackWidth
from railroads.sim.goods import Good
from railroads.sim.grids import Cell
from railroads.sim.railway import Railway
from railroads.sim.trains import ENGINES, Stop, Train
from railroads.ui import kit, palette
from railroads.ui.iso_camera import Vec2
from railroads.ui.minimap import Panel
from railroads.ui.name_spots import Box, Name, Spot, name_spots, note_spot
from railroads.ui.pixel.paper_shader import DOUBLE, RUN, SINGLE, Way
from railroads.ui.station_offers import Offer, Supplies, goods_to_load
from railroads.ui.station_stock import (
    demand_flows,
    demand_tip,
    draw_flows,
    short_amount,
    supply_flows,
    supply_tip,
    text_width,
    with_travellers,
)
from railroads.ui.theme import Rgba, bold, bold_font, color_u32, colored, draw_good_icon, tip

# How many times as close as the whole map the map can show.
MOST_ZOOM = 24.0
ZOOM_STEP = 1.25
# How big the zoom buttons are, and how far they stand from the map's edge and from each other.
ZOOM, ZOOM_INSET, ZOOM_GAP = 26.0, 12.0, 5.0
# How long the map takes to glide to where a button or a stop off it sends it, and how long after
# the wheel last turned the names find their places again, in seconds.
GLIDE_SECONDS = 0.25
REST_SECONDS = 0.15
# How far, in pixels, from a station's spot a click still picks it.
PICK_REACH = 12.0
# How long, in seconds, the mouse rests on a station before its supply and demand show, and how
# wide they show.
TOOLTIP_DELAY = 0.3
TOOLTIP_WIDTH = 640.0
# How far, in pixels, the mouse moves before a press is a drag rather than a click.
DRAG_START = 3.0
# How much room the map leaves to each side of a train's stops, and over and under them, when it
# frames them, for their names, but no more than this share of its own size, and how many cells it
# shows across at least.
FRAME_ROOM = (78.0, 46.0)
FRAME_SHARE = 0.17
LEAST_SHOWN = 26.0
# How far inside the map's edge the tag summing up the stations off it that way stands.
EDGE_INSET = 8.0
# How often, in seconds, where the hovered good is made is worked out again.
MADE_EVERY = 0.5
# How much of a good coming to a station over the last quarter marks it as coming there, and how
# much a month is shown at all: a unit, rounded.
LEAST_MADE = 30.0
LEAST_WANTED = 0.5

# How far, in cells, a bend of a line is cut on each side of its corner, at most, and as a share of
# the way to the next one, and how many times over.
BEND, BEND_SHARE, BENDS = 0.45, 0.25, 2
# How far apart, in pixels, the points are at which names keep off the lines.
LINE_STEP = 6.0
# How far the disc of a stop and the ring of another station reach, how big the letters of their
# names are, and those of the stop's number.
STOP_REACH, RING_REACH = 11.0, 5.5
STOP_LETTERS, RING_LETTERS, NUMBER_LETTERS = 14.5, 12.5, 14.0
# How far the disc of a running train reaches, and the one by a stop where trains stand.
TRAIN_REACH, STANDING_REACH = 9.0, 7.0
# What a station has of the hovered good, by its name: how tall it is, how big its letters and the
# good's icon are, and how wide a room for it every name keeps by it if it can, so that the names
# stay where they are whichever good is hovered.
PILL_TALL, PILL_LETTERS, PILL_ICON, PILL_ROOM = 19.0, 13.5, 17.0, 64.0
# The light edge round the letters on the map, the inks of the names of stations the schedule does
# not stop at and of those the hovered good has nothing to do with, and the shadow of a stop.
HALO = (0.975, 0.95, 0.905, 0.92)
NAME_INK = (0.44, 0.37, 0.3, 1.0)
PALE = 0.5
SHADOW = (0.2, 0.13, 0.08, 0.28)
HELP = (
    "The stops are numbered in the order the trains call at them. Point at a good beside the map "
    "to see how much of it comes to each station a month, in blue, and how much is wanted there, "
    "in brown."
)
# How far, in pixels, a tag summing up the stations off the map slides at a time to get clear of
# the others, and how far from them it keeps.
TAG_STEP = 4.0
TAG_APART = 10.0


@dataclass(frozen=True, slots=True)
class MapFrame:
    """Where the map shows in its panel: the map point at the panel's top-left corner and how
    many pixels a map unit takes."""

    panel: Panel
    origin: Vec2
    scale: float

    @classmethod
    def of(cls, panel: Panel, map_size: Vec2, zoom: float, focus: Vec2 | None = None) -> MapFrame:
        """`zoom` times as close as the whole map fitting the panel, centred on `focus` but kept
        on the map, and centred on the map along a side it doesn't fill."""
        width, height = map_size
        scale = min(panel.width / width, panel.height / height) * zoom
        cx, cy = (width / 2, height / 2) if focus is None else focus
        return cls(
            panel,
            (_start(cx, panel.width / scale, width), _start(cy, panel.height / scale, height)),
            scale,
        )

    @property
    def center(self) -> Vec2:
        return (
            self.origin[0] + self.panel.width / self.scale / 2,
            self.origin[1] + self.panel.height / self.scale / 2,
        )

    def to_screen(self, x: float, y: float) -> Vec2:
        return (
            self.panel.left + (x - self.origin[0]) * self.scale,
            self.panel.top + (y - self.origin[1]) * self.scale,
        )

    def to_map(self, screen_x: float, screen_y: float) -> Vec2:
        return (
            self.origin[0] + (screen_x - self.panel.left) / self.scale,
            self.origin[1] + (screen_y - self.panel.top) / self.scale,
        )


def _start(center: float, span: float, length: float) -> float:
    if span >= length:
        return (length - span) / 2
    return min(max(center - span / 2, 0.0), length - span)


class Land(Protocol):
    """What lies under the stations: the land, `size` cells big, with the lines of the railway on
    it (railroads.ui.paper_land)."""

    @property
    def size(self) -> Vec2: ...

    def draw(
        self, draw_list: imgui.ImDrawList, frame: MapFrame, ways: Sequence[Way], rounding: float
    ) -> None: ...


def station_at(spots: Mapping[Cell, Vec2], x: float, y: float, reach: float) -> Cell | None:
    """The station whose spot is nearest a point on screen, if one is within `reach` of it."""
    near = [
        (math.hypot(sx - x, sy - y), station)
        for station, (sx, sy) in spots.items()
        if math.hypot(sx - x, sy - y) <= reach
    ]
    return min(near)[1] if near else None


def edge_spot(panel: Panel, x: float, y: float, inset: float) -> Vec2:
    """Where a point outside the panel shows at its edge: the spot `inset` inside the edge on
    the way from the panel's middle to the point."""
    cx, cy = panel.left + panel.width / 2, panel.top + panel.height / 2
    dx, dy = x - cx, y - cy
    reach_x = panel.width / 2 - inset
    reach_y = panel.height / 2 - inset
    share = min(
        reach_x / abs(dx) if dx else math.inf,
        reach_y / abs(dy) if dy else math.inf,
        1.0,
    )
    return cx + dx * share, cy + dy * share


@dataclass(frozen=True)
class Marks:
    """How much of a good the buildings around a station want a month, and how much of it comes to
    the station a month, if more than LEAST_MADE did over the last quarter."""

    wanted: float = 0.0
    comes: float = 0.0

    def parts(self) -> list[tuple[str, Rgba]]:
        """What the map writes of it, and on what: in blue what comes, as on a supply card, and in
        brown what is wanted."""
        parts = []
        if self.comes >= LEAST_WANTED:
            parts.append((f"+{short_amount(self.comes)}", palette.MADE_FILL))
        if self.wanted >= LEAST_WANTED:
            parts.append((short_amount(self.wanted), palette.BRONZE_DARK))
        return parts


def marks_at(railway: Railway, good: Good, made: Mapping[Cell, Offer]) -> dict[Cell, Marks]:
    """The stations a good is wanted at or comes to, given where a train can load it."""
    found = {}
    for station in railway.stations():
        wanted = sum(railway.station_demand(station).wanted_by(good))
        offer = made.get(station)
        comes = offer.gathered if offer is not None and offer.gathered > LEAST_MADE else 0.0
        marks = Marks(wanted, comes / QUARTER)
        if marks.parts():
            found[station] = marks
    return found


def side_of(panel: Panel, x: float, y: float) -> str:
    """The side of the map a station off it lies beyond: the one its edge spot is nearest."""
    ex, ey = edge_spot(panel, x, y, 0.0)
    gaps = {
        "left": ex - panel.left,
        "right": panel.right - ex,
        "top": ey - panel.top,
        "bottom": panel.bottom - ey,
    }
    return min(gaps, key=gaps.__getitem__)


SIDE_ARROWS = {
    "left": fa.ICON_FA_ARROW_LEFT,
    "right": fa.ICON_FA_ARROW_RIGHT,
    "top": fa.ICON_FA_ARROW_UP,
    "bottom": fa.ICON_FA_ARROW_DOWN,
}


def made_at(railway: Railway, good: Good, supplies: Supplies) -> dict[Cell, Offer]:
    """The stations a train can load a good at, made around them or waiting there."""
    found = {}
    for station in railway.stations():
        for offer in goods_to_load(railway, station, supplies(station)):
            if offer.good == good:
                found[station] = offer
    return found


def rest_on(
    hover: tuple[Cell, float] | None, hovered: Cell | None, now: float
) -> tuple[tuple[Cell, float] | None, bool]:
    """The station the mouse is over and since when, given what it was over before, and whether
    it has rested there TOOLTIP_DELAY yet."""
    if hovered is None:
        return None, False
    if hover is None or hover[0] != hovered:
        hover = (hovered, now)
    return hover, now - hover[1] >= TOOLTIP_DELAY


def can_stop_at(train: Train, station: Cell) -> bool:
    """Whether a station can be added as the train's next stop: any but the one it ends with."""
    return not train.stops or train.stops[-1].cell != station


def rounded(points: npt.ArrayLike) -> npt.NDArray[np.float64]:
    """A line without the points along its straight stretches, its bends cut round."""
    line = np.asarray(points, dtype=np.float64)
    steps = np.diff(line, axis=0)
    turns = np.abs(steps[:-1, 0] * steps[1:, 1] - steps[:-1, 1] * steps[1:, 0]) > 1e-6
    line = line[np.concatenate([[True], turns, [True]])]
    for _ in range(BENDS if len(line) > 2 else 0):
        steps = np.diff(line, axis=0)
        long = np.hypot(steps[:, 0], steps[:, 1])
        cut = steps * np.minimum(BEND_SHARE, BEND / np.maximum(long, 1e-9))[:, None]
        between = np.stack([line[:-1] + cut, line[1:] - cut], axis=1).reshape(-1, 2)
        line = np.concatenate([line[:1], between, line[-1:]])
    return line


def schedule_runs(railway: Railway, train: Train) -> list[list[Vec2]]:
    """The ways along the track from each stop of a train to the next, the last to the first, each
    stretch between two stations once; none where no track its engine runs on joins them."""
    stops = [stop.cell for stop in train.stops]
    engine = ENGINES[train.engine]
    found: dict[frozenset[Cell], list[Vec2]] = {}
    for here, there in zip(stops, stops[1:] + stops[:1], strict=True):
        stretch = frozenset((here, there))
        if here == there or stretch in found:
            continue
        way = railway.route(here, there, engine.electric, engine.maglev)
        if way is not None:
            found[stretch] = [(float(x), float(y)) for x, y in way[0]]
    return list(found.values())


def railway_lines(railway: Railway, train: Train) -> list[Way]:
    """The railway as the map draws it: all its track but where the train's schedule runs, joined
    into as few lines as it makes and running on through the stations, then where it runs."""
    runs = schedule_runs(railway, train)
    # A way comes to the middle of a cell from one of its sides and leaves it through another.
    run_over = {
        (frozenset((_place(run[at - 1]), _place(run[at + 1]))), _place(run[at]))
        for run in runs
        for at in range(1, len(run) - 1)
    }
    constructions = railway.constructions
    grid = constructions.tile_map.grid
    sides = grid.track_steps() / 2
    pieces: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
    double: list[bool] = []
    joined = set()
    for piece in constructions.track():
        middle = np.asarray(grid.center(*piece.cell), dtype=np.float64)
        start, end = (middle + sides[point] for point in piece.ends)
        joined |= {_place(start), _place(end)}
        if (frozenset((_place(start), _place(end))), _place(middle)) not in run_over:
            pieces.append((start, middle, end))
            double.append(piece.width >= TrackWidth.DOUBLE)
    for station in constructions.stations():
        for cell in constructions.station_cells(station):
            middle = np.asarray(grid.center(*cell), dtype=np.float64)
            for side in (middle + sides[point] for point in constructions.station_ends(cell)):
                if _place(side) in joined:
                    pieces.append((middle, (middle + side) / 2, side))
                    double.append(False)
    lines = track_lines(np.array(pieces).reshape(-1, 3, 2), double)
    track = [Way(rounded(points), DOUBLE if wide else SINGLE) for points, wide in lines]
    return track + [Way(rounded(run), RUN) for run in runs]


def _place(point: Iterable[float]) -> tuple[float, ...]:
    """A point of the map to tell from others by."""
    return tuple(round(float(at), 3) for at in point)


def trains_shown(
    railway: Railway, riders: Iterable[Train]
) -> tuple[list[tuple[Vec2, Vec2]], Counter[Cell]]:
    """Where on the map the trains on their way are and which way each faces, and how many of the
    others stand at each station; those off the map for now are neither."""
    running: list[tuple[Vec2, Vec2]] = []
    standing: Counter[Cell] = Counter()
    for rider in riders:
        placed = None if rider.away > 0 else railway.position(rider)
        if placed is not None:
            running.append(placed)
        elif rider.stops and rider.away <= 0:
            standing[rider.stops[(rider.heading - 1) % len(rider.stops)].cell] += 1
    return running, standing


def view_of(points: Sequence[Vec2], panel: Panel, map_size: Vec2) -> tuple[float, Vec2 | None]:
    """How close the map comes and the point it centres on (RouteMap.zoom and focus) to show all of
    these points with FRAME_ROOM round them, and LEAST_SHOWN cells at least; the whole map for
    none."""
    if not points:
        return 1.0, None
    xs, ys = [x for x, _ in points], [y for _, y in points]
    (left, right), (top, bottom) = (min(xs), max(xs)), (min(ys), max(ys))
    sides = min(FRAME_ROOM[0], FRAME_SHARE * panel.width)
    ends = min(FRAME_ROOM[1], FRAME_SHARE * panel.height)
    across = (panel.width - 2 * sides) / max(right - left, 1e-9)
    up = (panel.height - 2 * ends) / max(bottom - top, 1e-9)
    scale = min(across, up, panel.width / LEAST_SHOWN)
    zoom = min(max(scale / _fit(panel, map_size), 1.0), MOST_ZOOM)
    return zoom, ((left + right) / 2, (top + bottom) / 2)


@dataclass(frozen=True)
class _Glide:
    """The map on its way from one view to another since a moment, each a zoom and a focus."""

    since: float
    start: tuple[float, Vec2]
    end: tuple[float, Vec2]

    def at(self, now: float) -> tuple[float, Vec2, bool]:
        """The zoom and the focus now, and whether the map is there."""
        gone = min(max((now - self.since) / GLIDE_SECONDS, 0.0), 1.0)
        share = 1 - (1 - gone) ** 3
        (zoom, (x, y)), (to_zoom, (to_x, to_y)) = self.start, self.end
        focus = x + (to_x - x) * share, y + (to_y - y) * share
        return zoom * (to_zoom / zoom) ** share, focus, gone >= 1


@dataclass(frozen=True)
class _Label:
    """A station's name on the map: how big it is, where it stands from the station, and where from
    it what the station has of the hovered good does."""

    name: str
    size: Vec2
    spot: Spot
    pill: Vec2 | None = None


class RouteMap:
    def __init__(self) -> None:
        self.zoom = 1.0
        # The map point the map is centred on, or None for the middle of the map.
        self.focus: Vec2 | None = None
        # The good hovered among those to load this frame, whose demand and makers the map shows.
        self.good: Good | None = None
        # Where the hovered good was last found to be made: when, which good, and the stations.
        self._made: tuple[float, Good, dict[Cell, Offer]] | None = None
        # The train the map was last framed on and its stops then (framing): another train is framed
        # anew, and the same one once it got a stop that lies off the map.
        self._framed: tuple[str, tuple[Cell, ...]] | None = None
        self._glide: _Glide | None = None
        self._dragged = False
        # When the wheel last zoomed the map.
        self._wheeled = -math.inf
        # The station the mouse is over and since when, its supply and demand showing after
        # TOOLTIP_DELAY, and what the buildings around it make.
        self._hover: tuple[Cell, float] | None = None
        self._around: Kept[dict[Good, tuple[float, float]]] = Kept()
        # The railway's lines, kept until the track or the stops change (railway_lines).
        self._ways: Kept[list[Way]] = Kept()
        # The stations' names, with what they were laid out for and in which view: they keep their
        # places by the stations while the map moves.
        self._labels: dict[Cell, _Label] = {}
        self._laid_for: tuple[object, MapFrame] | None = None

    def ways(self, railway: Railway, train: Train) -> list[Way]:
        """The railway's lines, worked out again only when track or the train's stops change."""
        constructions = railway.constructions
        stops = tuple(stop.cell for stop in train.stops)
        key = (constructions, constructions.railway_version, train.engine, stops)
        return self._ways.get(key, lambda: railway_lines(railway, train))

    def frame(self, railway: Railway, train: Train, map_size: Vec2, panel: Panel) -> None:
        """Shows all of where the train's schedule runs, or every station while it has no stops."""
        self._framed, self._glide = framing(train), None
        self.zoom, self.focus = self._view(railway, train, map_size, panel)

    def _view(
        self, railway: Railway, train: Train, map_size: Vec2, panel: Panel
    ) -> tuple[float, Vec2 | None]:
        grid = railway.constructions.tile_map.grid
        cells = [stop.cell for stop in train.stops] or railway.stations()
        points = [(float(x), float(y)) for x, y in (grid.center(*cell) for cell in cells)]
        for way in self.ways(railway, train):
            if way.kind == RUN:
                points += [(x, y) for x, y in way.points.tolist()]
        return view_of(points, panel, map_size)

    def _keep_framed(
        self, railway: Railway, train: Train, map_size: Vec2, panel: Panel, now: float
    ) -> None:
        """Frames another train than last time at once, and glides to show all the stops of the
        same one once it got one off the map."""
        framed, stops = self._framed, framing(train)
        if framed is None or framed[0] != stops[0]:
            self.frame(railway, train, map_size, panel)
            return
        if framed == stops:
            return
        self._framed = stops
        frame = MapFrame.of(panel, map_size, self.zoom, self.focus)
        centres = (railway.constructions.tile_map.grid.center(*stop.cell) for stop in train.stops)
        if not all(panel.contains(*frame.to_screen(float(x), float(y))) for x, y in centres):
            self._glide_to(self._view(railway, train, map_size, panel), frame, map_size, now)

    def _glide_to(
        self, view: tuple[float, Vec2 | None], start: MapFrame, map_size: Vec2, now: float
    ) -> None:
        """Sends the map from where it stands to another zoom and focus."""
        end = MapFrame.of(start.panel, map_size, *view)
        zoom = start.scale / _fit(start.panel, map_size)
        self._glide = _Glide(now, (zoom, start.center), (view[0], end.center))

    def zoom_at(self, frame: MapFrame, map_size: Vec2, x: float, y: float, steps: float) -> None:
        """Zooms in (steps above 0) or out, keeping the map point under (x, y) where it is."""
        self._glide = None
        under = frame.to_map(x, y)
        self.zoom = min(max(self.zoom * ZOOM_STEP**steps, 1.0), MOST_ZOOM)
        panel = frame.panel
        scale = _fit(panel, map_size) * self.zoom
        origin = (under[0] - (x - panel.left) / scale, under[1] - (y - panel.top) / scale)
        focus = (origin[0] + panel.width / scale / 2, origin[1] + panel.height / scale / 2)
        self.focus = MapFrame.of(panel, map_size, self.zoom, focus).center

    def zoom_on_stops(
        self, railway: Railway, train: Train, frame: MapFrame, map_size: Vec2, steps: float
    ) -> None:
        """Zooms in (steps above 0) or out on the middle of the train's stops, or of the panel
        while it has none, and centres the map on it as far as the map's edges let it."""
        panel = frame.panel
        grid = railway.constructions.tile_map.grid
        points = [grid.center(*stop.cell) for stop in train.stops]
        if not points:
            self.zoom_at(frame, map_size, *panel_middle(panel), steps)
            return
        xs, ys = [float(x) for x, _ in points], [float(y) for _, y in points]
        middle = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        self.zoom_at(frame, map_size, *frame.to_screen(*middle), steps)
        self.focus = MapFrame.of(panel, map_size, self.zoom, middle).center

    def made(self, railway: Railway, good: Good, supplies: Supplies) -> dict[Cell, Offer]:
        """Where a good can be loaded, kept for a moment so hovering it stays cheap."""
        now = time.monotonic()
        kept = self._made
        if kept is None or kept[1] != good or now - kept[0] > MADE_EVERY:
            kept = (now, good, made_at(railway, good, supplies))
            self._made = kept
        return kept[2]

    def draw(
        self,
        railway: Railway,
        train: Train,
        land: Land,
        supplies: Supplies,
        riders: Sequence[Train] | None = None,
        adding: bool = True,
    ) -> None:
        """Draws the map in the room left, with a disc where each of `riders` is, the train itself
        if none are given; a station clicked is added as a stop if `adding`."""
        good, map_size, now = self.good, land.size, time.monotonic()
        marks = {} if good is None else marks_at(railway, good, self.made(railway, good, supplies))
        low = imgui.get_cursor_screen_pos()
        width, height = imgui.get_content_region_avail()
        panel = Panel(low.x, low.y, max(width, 40.0), max(height, 40.0))
        self._keep_framed(railway, train, map_size, panel, now)
        if self._glide is not None:
            self.zoom, self.focus, there = self._glide.at(now)
            self._glide = None if there else self._glide
            hello_imgui.request_refresh()
        frame = MapFrame.of(panel, map_size, self.zoom, self.focus)
        imgui.set_next_item_allow_overlap()
        imgui.invisible_button("route map", (panel.width, panel.height))
        hovering, clicked = self._handle_mouse(frame, map_size)
        frame = MapFrame.of(panel, map_size, self.zoom, self.focus)
        spots = self._station_spots(railway, frame)
        mouse = imgui.get_io().mouse_pos
        hovered = station_at(spots, mouse.x, mouse.y, PICK_REACH) if hovering else None
        ways = self.ways(railway, train)
        stops: dict[Cell, list[int]] = {}
        for number, stop in enumerate(train.stops, 1):
            stops.setdefault(stop.cell, []).append(number)
        self._lay_names(railway, frame, spots, stops, marks, ways)

        draw_list = imgui.get_window_draw_list()
        corners = (panel.left, panel.top), (panel.right, panel.bottom)
        land.draw(draw_list, frame, ways, kit.PAGE_ROUNDING)
        draw_list.push_clip_rect(*corners, True)
        for station, spot in spots.items():
            if station not in stops and panel.contains(*spot):
                pale = good is not None and station not in marks
                _draw_ring(draw_list, spot, pale, station == hovered)
        # A train runs over the stations it only passes and in under those it stops at.
        running, standing = trains_shown(railway, [train] if riders is None else riders)
        for at, facing in running:
            _draw_train(draw_list, frame.to_screen(*at), TRAIN_REACH, facing)
        for station, numbers in stops.items():
            if station in spots and panel.contains(*spots[station]):
                trains = standing[station]
                _draw_stop(draw_list, spots[station], numbers, trains, station == hovered)
        for station, label in self._labels.items():
            pale = good is not None and station not in marks
            _draw_label(draw_list, spots[station], label, station in stops, pale)
            if good is not None and station in marks and label.pill is not None:
                (x, y), (dx, dy) = spots[station], label.pill
                _draw_pill(draw_list, (x + dx, y + dy), good, marks[station].parts())
        if good is not None:
            self._draw_beyond(draw_list, good, marks, spots, stops, panel)
        if adding and len(train.stops) < 2:
            _draw_hint(draw_list, panel, "Click a station to add it")
        draw_list.pop_clip_rect()
        draw_list.add_rect(*corners, color_u32(palette.BRONZE), kit.PAGE_ROUNDING, 2.0)

        steps = _draw_buttons(panel)
        if steps:
            self.zoom_on_stops(railway, train, frame, map_size, steps)
            self._glide_to((self.zoom, self.focus), frame, map_size, now)
        imgui.set_cursor_screen_pos((panel.left, panel.bottom))
        imgui.dummy((0.0, 0.0))
        self._hover, rested = rest_on(self._hover, hovered, now)
        if hovered is not None:
            addable = adding and can_stop_at(train, hovered)
            if addable:
                imgui.set_mouse_cursor(imgui.MouseCursor_.hand)
            if rested:
                self._station_tooltip(railway, train, hovered, adding)
            if addable and clicked:
                add_stop(train, hovered)

    def _handle_mouse(self, frame: MapFrame, map_size: Vec2) -> tuple[bool, bool]:
        """Zooms and moves the map by the mouse over it; returns whether the mouse is over the
        map, and whether it was clicked without being dragged."""
        io = imgui.get_io()
        hovering = imgui.is_item_hovered()
        if imgui.is_item_activated():
            self._dragged = False
        clicked = imgui.is_item_deactivated() and hovering and not self._dragged
        if hovering and io.mouse_wheel:
            self.zoom_at(frame, map_size, io.mouse_pos.x, io.mouse_pos.y, io.mouse_wheel)
            self._wheeled = time.monotonic()
        if imgui.is_item_active() and imgui.is_mouse_dragging(0, DRAG_START):
            self._dragged, self._glide = True, None
            x, y = frame.center
            focus = (x - io.mouse_delta.x / frame.scale, y - io.mouse_delta.y / frame.scale)
            self.focus = MapFrame.of(frame.panel, map_size, self.zoom, focus).center
        return hovering, clicked

    @staticmethod
    def _station_spots(railway: Railway, frame: MapFrame) -> dict[Cell, Vec2]:
        grid = railway.constructions.tile_map.grid
        spots = {}
        for station in railway.stations():
            x, y = grid.center(*station)
            spots[station] = frame.to_screen(float(x), float(y))
        return spots

    def _lay_names(
        self,
        railway: Railway,
        frame: MapFrame,
        spots: Mapping[Cell, Vec2],
        stops: Mapping[Cell, list[int]],
        marks: Mapping[Cell, Marks],
        ways: Sequence[Way],
    ) -> None:
        """Finds the place of every station's name, and by it of what the station has of the hovered
        good: anew once any of these change, or the map has come to rest in another view."""
        names = {station: railway.name_of(station) for station in spots}
        shown_for = names, {cell: tuple(numbers) for cell, numbers in stops.items()}, dict(marks)
        if self._laid_for is not None and self._laid_for[0] == shown_for:
            dragging = self._dragged and imgui.is_mouse_down(0)
            turning = time.monotonic() - self._wheeled < REST_SECONDS
            if turning:
                hello_imgui.request_refresh()
            if self._glide is not None or dragging or turning or self._laid_for[1] == frame:
                return
        self._laid_for = shown_for, frame
        panel = frame.panel
        shown = [station for station, spot in spots.items() if panel.contains(*spot)]
        shown.sort(key=lambda cell: (cell not in stops, cell not in marks, -railway.level(cell)))
        taken: list[Box] = [(*_buttons_corner(panel), panel.right, _buttons_foot(panel))]
        places = []
        for station in shown:
            stop = station in stops
            reach = _reach_of(stops.get(station))
            taken += _mark_boxes(spots[station], reach, stop)
            size, must = _name_size(names[station], stop), stop or station in marks
            places.append(Name(spots[station], reach, size, must, (PILL_ROOM, PILL_TALL)))
        edges = panel.left + 5, panel.top + 5, panel.right - 5, panel.bottom - 5
        lines = _strewn(ways, frame)
        found = name_spots(places, taken, lines, edges)
        taken += [
            (*spot.corner, spot.corner[0] + name.size[0], spot.corner[1] + name.size[1])
            for name, spot in zip(places, found, strict=True)
            if spot is not None
        ]
        self._labels = {}
        for station, name, spot in zip(shown, places, found, strict=True):
            if spot is None:
                continue
            (x, y), pill = name.at, None
            if station in marks:
                size = _pill_wide(marks[station].parts()), PILL_TALL
                left, top = note_spot(spot, name.size, size, taken, lines, edges)
                taken.append((left, top, left + size[0], top + size[1]))
                pill = left - x, top - y
            self._labels[station] = _Label(names[station], name.size, spot.moved(-x, -y), pill)

    def _draw_beyond(
        self,
        draw_list: imgui.ImDrawList,
        good: Good,
        marks: Mapping[Cell, Marks],
        spots: Mapping[Cell, Vec2],
        stops: Mapping[Cell, list[int]],
        panel: Panel,
    ) -> None:
        """Sums up the stations off the map that have the hovered good or want it in a tag at each
        side, clear of the stations and their names."""
        beyond: dict[str, list[tuple[Marks, Vec2]]] = {}
        for station, mark in marks.items():
            x, y = spots[station]
            if not panel.contains(x, y):
                beyond.setdefault(side_of(panel, x, y), []).append((mark, (x, y)))
        taken: list[Box] = [(*_buttons_corner(panel), panel.right, _buttons_foot(panel))]
        for station, spot in spots.items():
            if panel.contains(*spot):
                taken += _mark_boxes(spot, _reach_of(stops.get(station)), station in stops)
        for station, label in self._labels.items():
            (x, y), (dx, dy) = spots[station], label.spot.corner
            taken.append((x + dx, y + dy, x + dx + label.size[0], y + dy + label.size[1]))
            if label.pill is not None and station in marks:
                left, top = x + label.pill[0], y + label.pill[1]
                wide = _pill_wide(marks[station].parts())
                taken.append((left, top, left + wide, top + PILL_TALL))
        for side, found in beyond.items():
            total = Marks(sum(mark.wanted for mark, _ in found), sum(m.comes for m, _ in found))
            parts, lead = total.parts(), f"{SIDE_ARROWS[side]} {len(found)}"
            wide = _pill_wide(parts, lead)
            start = side_spot(panel, side, wide, [spot for _, spot in found])
            x, y = free_spot(start, (wide, PILL_TALL), side in ("left", "right"), panel, taken)
            taken.append(tag_box((x, y), wide, PILL_TALL))
            _draw_pill(draw_list, (x, y - PILL_TALL / 2), good, parts, lead)

    def _station_tooltip(self, railway: Railway, train: Train, station: Cell, adding: bool) -> None:
        """A station's name, supply and demand, on the cards its own window shows them on."""
        goods, demand = railway.station_goods(station), railway.station_demand(station)
        trade = railway.station_trade
        made: dict[Good, tuple[float, float]] = {}
        if trade is not None:
            key = (station, trade.last_trade)
            made = self._around.get(key, lambda: trade.made_around(station))
        imgui.set_next_window_size((TOOLTIP_WIDTH, 0.0))
        imgui.begin_tooltip()
        with bold():
            imgui.text(railway.name_of(station))
        kit.section("Supply")
        flows = supply_flows(goods, with_travellers(made, demand))
        draw_flows(flows, palette.MADE_FILL, supply_tip, "nothing held or made around", gap=6.0)
        kit.section("Demand")
        flows = demand_flows(goods, demand)
        draw_flows(flows, palette.MET_FILL, demand_tip, "nothing wanted", gap=6.0)
        if adding:
            number = len(train.stops) + 1
            can_add = can_stop_at(train, station)
            says = f"Click to add it as stop {number}" if can_add else "It is already the last stop"
            imgui.text_disabled(says)
        imgui.end_tooltip()


def _reach_of(numbers: Sequence[int] | None) -> Vec2:
    """How far to a side and up the mark of a station reaches, with its numbers if it is a stop."""
    if numbers is None:
        return RING_REACH, RING_REACH
    return _disc_reach(numbers), STOP_REACH


def _mark_boxes(at: Vec2, reach: Vec2, stop: bool) -> list[Box]:
    """The boxes a station's mark takes, and the trains standing at a stop."""
    (x, y), (across, up) = at, reach
    boxes = [(x - across, y - up, x + across, y + up)]
    if stop:
        (left, top), out = _standing_spot(at, across), STANDING_REACH + 1.0
        boxes.append((left - out, top - out, left + out, top + out))
    return boxes


def _disc_reach(numbers: Sequence[int]) -> float:
    """How far to a side the disc of a stop with these numbers reaches."""
    return max(STOP_REACH, _wide(_numbered(numbers), NUMBER_LETTERS, True) / 2 + 6.0)


def _numbered(numbers: Sequence[int]) -> str:
    return "·".join(map(str, numbers))


def _wide(text: str, letters: float, strong: bool) -> float:
    if not strong:
        return text_width(text, letters)
    with bold():
        return text_width(text, letters)


def _name_size(name: str, stop: bool) -> Vec2:
    letters = STOP_LETTERS if stop else RING_LETTERS
    return _wide(name, letters, stop), letters + 1.0


def _strewn(ways: Sequence[Way], frame: MapFrame) -> npt.NDArray[np.float64]:
    """Points along the railway's lines on the screen, LINE_STEP apart or closer."""
    found = [np.zeros((0, 2))]
    for way in ways:
        line = (way.points - frame.origin) * frame.scale + (frame.panel.left, frame.panel.top)
        steps = np.diff(line, axis=0)
        counts = np.ceil(np.hypot(steps[:, 0], steps[:, 1]) / LINE_STEP).astype(int).clip(1)
        starts = np.repeat(np.arange(len(steps)), counts)
        along = np.arange(len(starts)) - np.repeat(np.cumsum(counts) - counts, counts)
        found.append(line[starts] + steps[starts] * (along / counts[starts])[:, None])
    return np.concatenate(found)


def _draw_train(
    draw_list: imgui.ImDrawList, at: Vec2, reach: float, facing: Vec2 | None = None
) -> None:
    x, y = at
    rim, glyph = color_u32(palette.BONE), fa.ICON_FA_TRAIN
    if facing is not None and any(facing):
        long = math.hypot(*facing)
        dx, dy = facing[0] / long, facing[1] / long
        out, wide = reach * 0.55, reach * 0.82
        draw_list.add_triangle_filled(
            (x + dx * (reach + 6.5), y + dy * (reach + 6.5)),
            (x + dx * out - dy * wide, y + dy * out + dx * wide),
            (x + dx * out + dy * wide, y + dy * out - dx * wide),
            rim,
        )
    draw_list.add_circle_filled((x, y), reach + 1.5, rim)
    draw_list.add_circle_filled((x, y), reach, color_u32(palette.OLIVE))
    letters = reach * 1.25
    corner = x - _wide(glyph, letters, False) / 2, y - letters / 2
    draw_list.add_text(imgui.get_font(), letters, corner, rim, glyph)


def _draw_stop(
    draw_list: imgui.ImDrawList, at: Vec2, numbers: Sequence[int], trains: int, pointed: bool
) -> None:
    """A stop's numbers on a dark disc, with a train by it while any stand there."""
    (x, y), text = at, _numbered(numbers)
    reach = _disc_reach(numbers)
    low, high = (x - reach, y - STOP_REACH), (x + reach, y + STOP_REACH)
    shade = (low[0] - 1, low[1] + 1), (high[0] + 1, high[1] + 3)
    draw_list.add_rect_filled(*shade, color_u32(SHADOW), STOP_REACH + 1)
    face = palette.GUNMETAL_LIGHT if pointed else palette.GUNMETAL
    draw_list.add_rect_filled(low, high, color_u32(face), STOP_REACH)
    rim = palette.BRONZE_LIGHT if pointed else palette.BRONZE
    draw_list.add_rect(low, high, color_u32(rim), STOP_REACH, 2.0)
    corner = x - _wide(text, NUMBER_LETTERS, True) / 2, y - NUMBER_LETTERS / 2 - 0.5
    draw_list.add_text(bold_font(), NUMBER_LETTERS, corner, color_u32(palette.BONE), text)
    if trains:
        _draw_train(draw_list, _standing_spot(at, reach), STANDING_REACH)


def _standing_spot(at: Vec2, reach: float) -> Vec2:
    """Where the trains standing at a stop show, whose disc reaches this far to a side."""
    return at[0] + reach - 4.0, at[1] - STOP_REACH - 3.0


def _draw_ring(draw_list: imgui.ImDrawList, at: Vec2, pale: bool, pointed: bool) -> None:
    alpha = PALE if pale else 1.0
    reach = RING_REACH + 2 if pointed else RING_REACH
    draw_list.add_circle_filled(at, reach, color_u32((*palette.FACE[:3], alpha)))
    rim = palette.BRONZE if pointed else palette.WALNUT
    draw_list.add_circle(at, reach, color_u32((*rim[:3], alpha)), 0, 2.5 if pointed else 2.0)


def _draw_label(
    draw_list: imgui.ImDrawList, at: Vec2, label: _Label, stop: bool, pale: bool
) -> None:
    """A station's name by it, tied to it by a thin line where it had to stand further off."""
    ink = palette.INK if stop else NAME_INK
    colour, halo = color_u32((*ink[:3], PALE if pale else 1.0)), color_u32(HALO)
    spot = label.spot.moved(*at)
    if spot.tie is not None:
        draw_list.add_line(*spot.tie, halo, 3.6)
        draw_list.add_line(*spot.tie, colour, 1.4)
    font = bold_font() if stop else imgui.get_font()
    letters = STOP_LETTERS if stop else RING_LETTERS
    _draw_text(draw_list, font, letters, spot.corner, colour, label.name)


def _draw_text(
    draw_list: imgui.ImDrawList, font: imgui.ImFont, letters: float, at: Vec2, ink: int, text: str
) -> None:
    """Text on the map with a light edge round its letters."""
    (x, y), halo = at, color_u32(HALO)
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        draw_list.add_text(font, letters, (x + dx, y + dy), halo, text)
    draw_list.add_text(font, letters, at, ink, text)


def _pill_wide(parts: Sequence[tuple[str, Rgba]], lead: str = "") -> float:
    """How wide what a station has of the hovered good is (_draw_pill)."""
    wide = sum(_wide(text, PILL_LETTERS, True) + 13.0 for text, _ in parts)
    return PILL_ICON + 1.0 + wide + (_wide(lead, PILL_LETTERS, False) + 6.0 if lead else 0.0)


def _draw_pill(
    draw_list: imgui.ImDrawList,
    at: Vec2,
    good: Good,
    parts: Sequence[tuple[str, Rgba]],
    lead: str = "",
) -> None:
    """How much of a good comes to a station a month and is wanted there (Marks.parts), by the
    good's icon, on a light tag with its top left corner at `at`, after a `lead` if given."""
    x, y = at
    low, high = (x, y), (x + _pill_wide(parts, lead), y + PILL_TALL)
    draw_list.add_rect_filled(low, high, color_u32(palette.FACE), 5.0)
    draw_list.add_rect(low, high, color_u32(palette.BRONZE), 5.0, 1.0)
    letters_top = y + (PILL_TALL - PILL_LETTERS) / 2 - 0.5
    if lead:
        ink = color_u32(palette.INK)
        corner = x + 5.0, letters_top
        draw_list.add_text(imgui.get_font(), PILL_LETTERS, corner, ink, lead)
        x += _wide(lead, PILL_LETTERS, False) + 6.0
    draw_good_icon(draw_list, good, (x + 2.0, y + 1.0), PILL_ICON)
    x += PILL_ICON + 2.0
    for text, fill in parts:
        wide = _wide(text, PILL_LETTERS, True) + 10.0
        draw_list.add_rect_filled((x, y + 2), (x + wide, y + PILL_TALL - 2), color_u32(fill), 4.0)
        corner, bone = (x + 5.0, letters_top), color_u32(palette.BONE)
        draw_list.add_text(bold_font(), PILL_LETTERS, corner, bone, text)
        x += wide + 3.0


def _draw_hint(draw_list: imgui.ImDrawList, panel: Panel, text: str) -> None:
    """What to do with the map, on a light tag at its foot."""
    wide, tall = _wide(text, STOP_LETTERS, False) + 20.0, STOP_LETTERS + 11.0
    x, y = panel.left + (panel.width - wide) / 2, panel.bottom - tall - 12.0
    draw_list.add_rect_filled((x, y), (x + wide, y + tall), color_u32(palette.FACE), tall / 2)
    rim = color_u32(palette.BRONZE)
    draw_list.add_rect((x, y), (x + wide, y + tall), rim, tall / 2, 1.5)
    at, ink = (x + 10.0, y + 5.0), color_u32(palette.INK)
    draw_list.add_text(imgui.get_font(), STOP_LETTERS, at, ink, text)


def _buttons_corner(panel: Panel) -> Vec2:
    """The top left corner of the zoom buttons, which stand one over the other."""
    return panel.right - ZOOM_INSET - ZOOM, panel.top + ZOOM_INSET


def _buttons_foot(panel: Panel) -> float:
    return panel.top + ZOOM_INSET + 2 * ZOOM + ZOOM_GAP


def _draw_buttons(panel: Panel) -> int:
    """The zoom buttons and a help mark in the map's upper corners; returns the zoom steps
    pressed."""
    x, y = _buttons_corner(panel)
    steps = 0
    imgui.set_cursor_screen_pos((x, y))
    zoom_in = "Zoom in, or turn the wheel over the map"
    if kit.round_button(fa.ICON_FA_PLUS, "##zoom in", zoom_in, ZOOM):
        steps = 2
    imgui.set_cursor_screen_pos((x, y + ZOOM + ZOOM_GAP))
    zoom_out = "Zoom out; drag the map to move it"
    if kit.round_button(fa.ICON_FA_MINUS, "##zoom out", zoom_out, ZOOM):
        steps = -2
    imgui.set_cursor_screen_pos((panel.left + ZOOM_INSET, panel.top + ZOOM_INSET - 2.0))
    colored(palette.BRONZE_DARK, fa.ICON_FA_QUESTION_CIRCLE)
    tip(HELP)
    return steps


def track_lines(pieces: np.ndarray, double: list[bool]) -> list[tuple[np.ndarray, bool]]:
    """Pieces of track, each as its three points from end to middle to end, joined into as few
    lines as they make, so the map draws a line where it drew many pieces: a line runs on
    through a point where it meets just one other piece of the same width. Each line comes as
    its points and whether it is double."""
    ends: dict[tuple[float, float, bool], list[int]] = {}

    def key(index: int, side: int) -> tuple[float, float, bool]:
        x, y = pieces[index, 0 if side == 0 else 2]
        return round(float(x), 4), round(float(y), 4), double[index]

    for index in range(len(pieces)):
        for side in (0, 1):
            ends.setdefault(key(index, side), []).append(index)
    used = [False] * len(pieces)

    def onward(index: int, side: int) -> tuple[int, int] | None:
        meeting = ends[key(index, side)]
        if len(meeting) != 2:
            return None
        other = meeting[0] if meeting[1] == index else meeting[1]
        if other == index or used[other]:
            return None
        return other, 0 if key(other, 0) == key(index, side) else 1

    def walk(index: int, side: int) -> list[list[float]]:
        """The points of the pieces a line runs on through, out of a piece's end at `side`."""
        found = []
        while (step := onward(index, side)) is not None:
            index, entry = step
            used[index] = True
            run = pieces[index].tolist()
            found.extend(run[1:] if entry == 0 else run[::-1][1:])
            side = 1 - entry
        return found

    lines = []
    for first in range(len(pieces)):
        if used[first]:
            continue
        used[first] = True
        ahead = walk(first, 1)
        behind = walk(first, 0)
        points = behind[::-1] + pieces[first].tolist() + ahead
        lines.append((np.array(points), double[first]))
    return lines


def add_stop(train: Train, station: Cell) -> None:
    train.stops.append(Stop(station))
    train.restart()


def framing(train: Train) -> tuple[str, tuple[Cell, ...]]:
    """What the route map is framed for: the train, and its stops."""
    return train.name, tuple(stop.cell for stop in train.stops)


def panel_middle(panel: Panel) -> Vec2:
    return panel.left + panel.width / 2, panel.top + panel.height / 2


def _fit(panel: Panel, map_size: Vec2) -> float:
    return min(panel.width / map_size[0], panel.height / map_size[1])


def side_spot(panel: Panel, side: str, width: float, beyond: Sequence[Vec2]) -> Vec2:
    """Where the tag summing up the stations off one side of the map starts: EDGE_INSET inside
    that side, across from where those stations lie on average, kept inside the map and, on the
    left and right, off the rows the tags at the top and bottom take."""
    along_x = sum(x for x, _ in beyond) / len(beyond)
    along_y = sum(y for _, y in beyond) / len(beyond)
    reach = EDGE_INSET + PILL_TALL / 2
    row = PILL_TALL + TAG_APART
    x = min(max(along_x - width / 2, panel.left + EDGE_INSET), panel.right - EDGE_INSET - width)
    y = min(max(along_y, panel.top + reach + row), panel.bottom - reach - row)
    return {
        "left": (panel.left + EDGE_INSET, y),
        "right": (panel.right - EDGE_INSET - width, y),
        "top": (x, panel.top + reach),
        "bottom": (x, panel.bottom - reach),
    }[side]


def tag_box(at: Vec2, width: float, height: float) -> Box:
    """The box a tag `width` by `height` takes with its left edge's middle at `at`."""
    x, y = at
    return x, y - height / 2, x + width, y + height / 2


def free_spot(
    start: Vec2, size: tuple[float, float], upright: bool, panel: Panel, taken: Sequence[Box]
) -> Vec2:
    """Where a tag of `size` meant to stand with its left edge's middle at `start` goes instead,
    slid along the side of the map it stands at, up and down if `upright`, else across, to the
    nearest place inside the map clear of the `taken` boxes; where it was if there is none."""
    width, height = size
    low, high = (panel.top, panel.bottom - height) if upright else (panel.left, panel.right - width)
    first = start[1] - height / 2 if upright else start[0]
    for step in range(int((high - low) / TAG_STEP) * 2 + 1):
        shift = TAG_STEP * ((step + 1) // 2) * (1 if step % 2 else -1)
        place = first + shift
        if not low <= place <= high:
            continue
        at = (start[0], place + height / 2) if upright else (place, start[1])
        box = tag_box(at, width, height)
        if not any(_overlap(box, other) for other in taken):
            return at
    return start


def _overlap(one: Box, other: Box) -> bool:
    """Whether two boxes come closer than TAG_APART to each other."""
    return (
        one[0] < other[2] + TAG_APART
        and other[0] < one[2] + TAG_APART
        and one[1] < other[3] + TAG_APART
        and other[1] < one[3] + TAG_APART
    )
