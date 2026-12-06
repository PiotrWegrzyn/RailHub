"""The map in the trains window: the ground seen from above, softened, with the track and stations
on it, the chosen train's stops numbered and a dot where it is now. The wheel zooms it around the
mouse, dragging moves it, clicking a station adds it to the train's stops, and hovering one sums
up what it wants and what came to it. While the player hovers a good, each station around which it
is wanted or which it came to gets a tag with how much a month: what the homes want, what the
other buildings want, and what came to the station to load, if more than LEAST_MADE over the last
quarter. A circle round the station grows with what is wanted there and a blue ring with what
came, and a tag at each side of the map sums up the stations off it that way."""

import math
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np
from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui
from PIL import Image, ImageFilter

from railroads.kept import Kept
from railroads.sim.clock import QUARTER
from railroads.sim.constructions import TrackWidth
from railroads.sim.goods import Good, Need
from railroads.sim.grids import Cell
from railroads.sim.railway import Railway
from railroads.sim.steps import Steps
from railroads.sim.trains import Stop, Train
from railroads.ui import kit, palette
from railroads.ui.demand_view import draw_wants
from railroads.ui.iso_camera import Vec2
from railroads.ui.minimap import Panel
from railroads.ui.station_offers import Offer, Supplies, goods_to_load
from railroads.ui.theme import (
    BRASS,
    Rgba,
    color_u32,
    colored,
    good_amount,
    good_icon,
)

# How many times as close as the whole map the map can show.
MOST_ZOOM = 24.0
ZOOM_STEP = 1.25
# How big the zoom buttons are.
ZOOM = 24.0
# How far, in pixels, from a station's spot a click still picks it.
PICK_REACH = 9.0
# How long, in seconds, the mouse rests on a station before its summary shows, and how many of
# its wants go on a row of it.
TOOLTIP_DELAY = 0.3
TOOLTIP_WANTS_PER_ROW = 6
# How far, in pixels, the mouse moves before a press is a drag rather than a click.
DRAG_START = 3.0
# How much room round a train's stops is shown when the map frames them, as a share of the
# distance they spread over.
FRAME_MARGIN = 0.6
# How many times as close as the whole map the map comes at most when it frames a train's stops,
# so a first stop or two near each other still show a large part of the map round them.
MOST_FRAMING_ZOOM = 3.0
# How far inside the map's edge the tag summing up the stations off it that way stands.
EDGE_INSET = 6.0
# How many of what a station wants and makes its summary shows, the most first.
SUMMARY_MOST = 5
# How often, in seconds, where the hovered good is made is worked out again.
MADE_EVERY = 0.5
# How far, in pixels of the halved ground picture, it is blurred so the cells' edges soften.
SOFTEN_RADIUS = 1.2
# How many rows of the halved picture a step of softening halves or blurs (soften_steps).
SOFTEN_ROWS = 160

SEA = (0.12, 0.17, 0.24, 1.0)
TRACK = (0.2, 0.15, 0.11, 0.95)
STATION = (0.27, 0.35, 0.8, 1.0)
STATION_EDGE = (0.08, 0.08, 0.12, 0.9)
HOVER_EDGE = (1.0, 1.0, 1.0, 1.0)
LABEL_SHADOW = (0.0, 0.0, 0.0, 0.75)
DIMMED = (0.0, 0.0, 0.0, 0.35)
NEEDED = (0.95, 0.27, 0.22, 1.0)
MADE = (0.35, 0.65, 1.0, 1.0)
# Where the train is now: a dot this colour, ringed.
TRAIN_DOT = (0.35, 0.95, 0.45, 1.0)


# How much of a good coming to a station over the last quarter marks it as made there, and how much
# wanted a month marks it as wanted: a unit, rounded.
LEAST_MADE = 30.0
LEAST_WANTED = 0.5
# The circle round a station the hovered good is wanted at: its radius in pixels, from the least,
# grows with the square root of the amount a month, so its area grows with the amount.
CIRCLE_LEAST = 4.0
CIRCLE_STEP = 1.5
CIRCLE_MOST = 24.0
WANTED_FILL = (*palette.CHERRY[:3], 0.3)
# A tag on the map: how far its text stands inside its edge, and the gap round the line between
# its parts.
TAG_PAD = 4.0
TAG_GAP = 3.0
TAG_ROUNDING = 4.0
# How far, in pixels, a tag summing up the stations off the map slides at a time to get clear of
# the others, and how far from them it keeps.
TAG_STEP = 4.0
TAG_APART = 10.0
TAG_SHADOW = (0.0, 0.0, 0.0, 0.35)

# The picture of the ground (railroads.ui.ground_picture) and its size in map units.
type GroundPicture = Callable[[], tuple[imgui.ImTextureRef, Vec2]]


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
    """How much of a good the homes around a station want a month and how much the other
    buildings, and how much of it came to the station over the last quarter, if more than
    LEAST_MADE."""

    homes: float = 0.0
    others: float = 0.0
    made: float = 0.0

    @property
    def wanted(self) -> float:
        return self.homes + self.others

    def parts(self) -> list[tuple[str, Rgba, float]]:
        """What a tag shows of it: an icon, its colour and an amount a month, for each part
        there is."""
        parts = [
            (HOMES_ICON, palette.CHERRY, self.homes),
            (OTHERS_ICON, palette.CHERRY, self.others),
            (MADE_ICON, palette.MADE_FILL, self.made / QUARTER),
        ]
        return [part for part in parts if part[2] >= LEAST_WANTED]


HOMES_ICON, OTHERS_ICON, MADE_ICON = fa.ICON_FA_HOME, fa.ICON_FA_INDUSTRY, fa.ICON_FA_ARROW_UP


def circle_radius(amount: float) -> float:
    """The radius of the circle round a station where this much is wanted a month."""
    return min(CIRCLE_LEAST + CIRCLE_STEP * math.sqrt(max(amount, 0.0)), CIRCLE_MOST)


def marks_at(railway: Railway, good: Good, made: Mapping[Cell, Offer]) -> dict[Cell, Marks]:
    """The stations a good is wanted or made at, given where a train can load it."""
    found = {}
    for station in railway.stations():
        homes, others = railway.station_demand(station).wanted_by(good)
        offer = made.get(station)
        making = offer.gathered if offer is not None and offer.gathered > LEAST_MADE else 0.0
        if homes >= LEAST_WANTED or others >= LEAST_WANTED or making > 0:
            found[station] = Marks(homes, others, making)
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


@dataclass(frozen=True)
class Summary:
    """What a station wants, need by need with what its buildings are still short of this month
    (or, before they have traded, the demand left), and what a train can load
    there, good by good with how much came to it over the last quarter, or waits if none
    came; the most
    first, at most SUMMARY_MOST of each, and how many more there are."""

    wants: list[tuple[Need, float]] = field(default_factory=list)
    makes: list[tuple[Good, float]] = field(default_factory=list)
    more_wants: int = 0
    more_makes: int = 0


def summary_of(railway: Railway, station: Cell, made: Mapping[Good, float]) -> Summary:
    trade = railway.station_trade
    if trade is not None and trade.has_traded:
        left = list(trade.short_of(station).items())
    else:
        demand = railway.station_demand(station)
        left = [(need, demand.record(need).left) for need in Need]
    wants = sorted(((n, a) for n, a in left if a >= 0.5), key=lambda w: -w[1])
    offers = goods_to_load(railway, station, made)
    amounts = [(o.good, o.gathered if o.gathered > 0 else o.waiting) for o in offers]
    makes = sorted(((g, a) for g, a in amounts if a >= 0.5), key=lambda m: -m[1])
    return Summary(
        wants[:SUMMARY_MOST],
        makes[:SUMMARY_MOST],
        max(0, len(wants) - SUMMARY_MOST),
        max(0, len(makes) - SUMMARY_MOST),
    )


def soften(rgba: np.ndarray, radius: float = SOFTEN_RADIUS) -> np.ndarray:
    """The ground picture at half its size and blurred a little, so the map's cells don't show
    as hard blocks; the renderer stretches it smoothly back over the map."""
    picture = Image.fromarray(np.ascontiguousarray(rgba), "RGBA").reduce(2)
    blurred = picture.filter(ImageFilter.GaussianBlur(radius))
    return np.ascontiguousarray(np.asarray(blurred, dtype=np.uint8))


def soften_steps(rgba: np.ndarray, radius: float = SOFTEN_RADIUS) -> Steps[np.ndarray]:
    """soften a step at a time, with the same picture at the end: SOFTEN_ROWS rows of the half
    made a step, then as many blurred. The picture must stay as it is until the last step."""
    whole = Image.fromarray(np.ascontiguousarray(rgba), "RGBA")
    # Halving takes the pixels two by two, so bands of an even number of rows halve apart.
    half = Image.new("RGBA", ((whole.width + 1) // 2, (whole.height + 1) // 2))
    for top in range(0, whole.height, 2 * SOFTEN_ROWS):
        bottom = min(top + 2 * SOFTEN_ROWS, whole.height)
        half.paste(whole.crop((0, top, whole.width, bottom)).reduce(2), (0, top // 2))
        yield
    width, height = half.size
    soft = np.empty((height, width, 4), dtype=np.uint8)
    blur = ImageFilter.GaussianBlur(radius)
    # A band is blurred with as many rows more on either side as the blur reaches, so it comes
    # out as it does within the whole picture.
    reach = blur_reach(radius)
    for top in range(0, height, SOFTEN_ROWS):
        bottom = min(top + SOFTEN_ROWS, height)
        start, end = max(0, top - reach), min(height, bottom + reach)
        band = half.crop((0, start, width, end)).filter(blur)
        soft[top:bottom] = np.asarray(band, dtype=np.uint8)[top - start : bottom - start]
        yield
    return soft


def blur_reach(radius: float) -> int:
    """How many rows away a Gaussian blur of `radius` takes colour from: Pillow blurs in three box
    blurs, each with a radius no larger than the Gaussian one and reaching a row past it."""
    return 3 * (math.floor(radius) + 1)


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


class RouteMap:
    def __init__(self) -> None:
        self.zoom = 1.0
        # The map point the map is centred on, or None for the middle of the map.
        self.focus: Vec2 | None = None
        # The good hovered among those to load this frame, whose demand and makers the map shows.
        self.good: Good | None = None
        # Where the hovered good was last found to be made: when, which good, and the stations.
        self._made: tuple[float, Good, dict[Cell, Offer]] | None = None
        # The train the map was last framed on, and whether it had stops then, to frame the next
        # one chosen and a train again once it gets its first stops.
        self._framed: tuple[str, bool] | None = None
        self._dragged = False
        # The station the mouse is over and since when, its summary showing after TOOLTIP_DELAY.
        self._hover: tuple[Cell, float] | None = None
        # The track as lines on the map and their boxes, kept until track changes (_track_lines).
        self._track: Kept[tuple[list[tuple[np.ndarray, bool]], np.ndarray]] = Kept()

    def frame(self, railway: Railway, train: Train, map_size: Vec2, panel: Panel) -> None:
        """Centres the map on the train's stops, close enough to show them all."""
        self._framed = framing(train)
        grid = railway.constructions.tile_map.grid
        points = [grid.center(*stop.cell) for stop in train.stops]
        if not points:
            self.zoom, self.focus = 1.0, None
            return
        xs, ys = [float(x) for x, _ in points], [float(y) for _, y in points]
        self.focus = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        spread_x = (max(xs) - min(xs)) * (1 + FRAME_MARGIN) + 8
        spread_y = (max(ys) - min(ys)) * (1 + FRAME_MARGIN) + 8
        wanted = min(panel.width / spread_x, panel.height / spread_y)
        self.zoom = min(max(wanted / _fit(panel, map_size), 1.0), MOST_FRAMING_ZOOM)

    def zoom_at(self, frame: MapFrame, map_size: Vec2, x: float, y: float, steps: float) -> None:
        """Zooms in (steps above 0) or out, keeping the map point under (x, y) where it is."""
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
        ground: GroundPicture,
        supplies: Supplies,
        riders: Sequence[Train] | None = None,
        adding: bool = True,
    ) -> None:
        """Draws a row of zoom buttons and a hint, and the map below them in the space left,
        with a dot where each of `riders` is, the train itself if none are given; a station
        clicked is added as a stop if `adding`."""
        texture, map_size = ground()
        good = self.good
        marks = {} if good is None else marks_at(railway, good, self.made(railway, good, supplies))
        steps = self._draw_buttons(marks, adding)
        low = imgui.get_cursor_screen_pos()
        width, height = imgui.get_content_region_avail()
        panel = Panel(low.x, low.y, max(width, 40.0), max(height, 40.0))
        if self._framed != framing(train):
            self.frame(railway, train, map_size, panel)
        frame = MapFrame.of(panel, map_size, self.zoom, self.focus)
        if steps:
            self.zoom_on_stops(railway, train, frame, map_size, steps)
        imgui.invisible_button("route map", (panel.width, panel.height))
        hovering, clicked = self._handle_mouse(frame, map_size)
        frame = MapFrame.of(panel, map_size, self.zoom, self.focus)
        spots = self._station_spots(railway, frame)
        mouse = imgui.get_io().mouse_pos
        hovered = station_at(spots, mouse.x, mouse.y, PICK_REACH) if hovering else None
        draw_list = imgui.get_window_draw_list()
        draw_list.push_clip_rect((panel.left, panel.top), (panel.right, panel.bottom), True)
        draw_list.add_rect_filled(
            (panel.left, panel.top), (panel.right, panel.bottom), color_u32(SEA)
        )
        draw_list.add_image(texture, frame.to_screen(0, 0), frame.to_screen(*map_size))
        self._draw_track(draw_list, railway, frame)
        if self.good is not None:
            draw_list.add_rect_filled(
                (panel.left, panel.top), (panel.right, panel.bottom), color_u32(DIMMED)
            )
        self._draw_stations(draw_list, railway, train, spots, marks, hovered, frame)
        for rider in [train] if riders is None else riders:
            _draw_train(draw_list, railway, rider, frame)
        draw_list.pop_clip_rect()
        self._hover, rested = rest_on(self._hover, hovered, time.monotonic())
        if hovered is not None:
            if rested:
                self._station_tooltip(railway, train, hovered, supplies)
            if adding and clicked and can_stop_at(train, hovered):
                add_stop(train, hovered)

    def _draw_buttons(self, marks: Mapping[Cell, Marks], adding: bool) -> int:
        """The zoom buttons and a line on what the map shows; returns the zoom steps pressed."""
        steps = 0
        if kit.round_button(
            fa.ICON_FA_SEARCH_PLUS, "##zoom in", "Zoom in, or turn the wheel over the map", ZOOM
        ):
            steps = 2
        imgui.same_line(0, 4)
        if kit.round_button(
            fa.ICON_FA_SEARCH_MINUS, "##zoom out", "Zoom out; drag the map to move it", ZOOM
        ):
            steps = -2
        if self.good is None:
            if adding:
                imgui.same_line(0, 10)
                imgui.text_disabled("Click a station to add it")
            return steps
        good_icon(self.good)
        imgui.same_line(0, 6)
        imgui.text(self.good.value)
        keys = (
            (HOMES_ICON, palette.CHERRY, "homes want"),
            (OTHERS_ICON, palette.CHERRY, "other buildings want"),
            (MADE_ICON, palette.MADE_FILL, "to load"),
        )
        for index, (icon, rgba, label) in enumerate(keys):
            if index:
                imgui.same_line(0, 12)
                width = imgui.calc_text_size(icon).x + imgui.calc_text_size(label).x + 4
                if imgui.get_content_region_avail().x < width:
                    imgui.new_line()
            colored(rgba, icon)
            imgui.same_line(0, 4)
            imgui.text(label)
        imgui.same_line(0, 6)
        kit.help_mark(
            "A month at each station: what the homes and the other buildings it hands goods out "
            "to are still short of, and what came to it to load over the last quarter. The "
            "bigger the circle, the more is wanted there."
        )
        return steps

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
        if imgui.is_item_active() and imgui.is_mouse_dragging(0, DRAG_START):
            self._dragged = True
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

    def _draw_track(self, draw_list: imgui.ImDrawList, railway: Railway, frame: MapFrame) -> None:
        lines, boxes = self._track_lines(railway)
        if not lines:
            return
        panel = frame.panel
        scale, (left, top) = frame.scale, frame.origin
        low = (boxes[:, :2] - frame.origin) * scale + (panel.left, panel.top)
        high = (boxes[:, 2:] - frame.origin) * scale + (panel.left, panel.top)
        seen = (
            (high[:, 0] >= panel.left)
            & (low[:, 0] <= panel.right)
            & (high[:, 1] >= panel.top)
            & (low[:, 1] <= panel.bottom)
        )
        width = min(max(scale * 0.18, 1.0), 4.0)
        color = color_u32(TRACK)
        for index in np.flatnonzero(seen).tolist():
            points, wide = lines[index]
            screen = ((points - (left, top)) * scale + (panel.left, panel.top)).tolist()
            draw_list.add_polyline(
                [imgui.ImVec2(x, y) for x, y in screen], color, width * (1.8 if wide else 1.0), 0
            )

    def _track_lines(self, railway: Railway) -> tuple[list[tuple[np.ndarray, bool]], np.ndarray]:
        """The track as lines on the map (track_lines), with the box round each, worked out
        again only when track has changed."""
        constructions = railway.constructions

        def track() -> tuple[list[tuple[np.ndarray, bool]], np.ndarray]:
            grid = railway.constructions.tile_map.grid
            offsets = grid.track_steps() / 2
            pieces = railway.constructions.track()
            points = np.zeros((len(pieces), 3, 2))
            for index, piece in enumerate(pieces):
                center = np.asarray(grid.center(*piece.cell), dtype=float)
                start, end = (offsets[point] for point in piece.ends)
                points[index] = (center + start, center, center + end)
            double = [piece.width >= TrackWidth.DOUBLE for piece in pieces]
            lines = track_lines(points, double)
            boxes = np.array([(*line.min(axis=0), *line.max(axis=0)) for line, _ in lines]).reshape(
                -1, 4
            )
            return lines, boxes

        return self._track.get((constructions, constructions.railway_version), track)

    def _draw_stations(
        self,
        draw_list: imgui.ImDrawList,
        railway: Railway,
        train: Train,
        spots: Mapping[Cell, Vec2],
        marks: Mapping[Cell, Marks],
        hovered: Cell | None,
        frame: MapFrame,
    ) -> None:
        half = min(max(frame.scale * 0.35, 3.5), 8.0)
        stops: dict[Cell, list[int]] = {}
        for number, stop in enumerate(train.stops, 1):
            stops.setdefault(stop.cell, []).append(number)
        for station, (x, y) in spots.items():
            fill = BRASS if station in stops else STATION
            draw_list.add_rect_filled((x - half, y - half), (x + half, y + half), color_u32(fill))
            edge = HOVER_EDGE if station == hovered else STATION_EDGE
            thick = 2.0 if station == hovered else 1.0
            draw_list.add_rect(
                (x - half, y - half), (x + half, y + half), color_u32(edge), 0.0, thick
            )
        if self.good is not None:
            self._draw_marks(draw_list, railway, spots, marks, half, frame.panel)
        for station, numbers in stops.items():
            if station not in spots:
                continue
            x, y = spots[station]
            text = ",".join(map(str, numbers))
            left = x - half - 3 - imgui.calc_text_size(text).x
            _label(draw_list, (left, y - half - 4), text, BRASS)

    def _draw_marks(
        self,
        draw_list: imgui.ImDrawList,
        railway: Railway,
        spots: Mapping[Cell, Vec2],
        marks: Mapping[Cell, Marks],
        half: float,
        panel: Panel,
    ) -> None:
        """Circles each station the hovered good is wanted or made at by how much and tags it
        with the amounts, and sums up the stations off the map in a tag at each side."""
        shown: list[tuple[Cell, Marks, Vec2]] = []
        beyond: dict[str, list[tuple[Marks, Vec2]]] = {}
        for station, mark in marks.items():
            x, y = spots[station]
            if panel.contains(x, y):
                shown.append((station, mark, (x, y)))
            else:
                beyond.setdefault(side_of(panel, x, y), []).append((mark, (x, y)))
        for _, mark, spot in sorted(shown, key=lambda found: -found[1].wanted):
            if mark.wanted >= LEAST_WANTED:
                radius = circle_radius(mark.wanted)
                draw_list.add_circle_filled(spot, radius, color_u32(WANTED_FILL))
                draw_list.add_circle(spot, radius, color_u32(palette.CHERRY), 0, 2.0)
            if mark.made > 0:
                radius = circle_radius(mark.made / QUARTER)
                draw_list.add_circle(spot, radius, color_u32(LABEL_SHADOW), 0, 5.0)
                draw_list.add_circle(spot, radius, color_u32(palette.MADE_FILL), 0, 3.0)
        height = imgui.get_text_line_height() + 4
        taken: list[Box] = []
        for station, mark, (x, y) in sorted(shown, key=lambda found: found[1].wanted):
            name, parts = railway.name_of(station), mark.parts()
            width = tag_width(name, parts)
            left = x + half + 6
            if left + width > panel.right - 2:
                left = x - half - 6 - width
            taken.append(tag_box((left, y), width, height))
            draw_tag(draw_list, (left, y), name, parts)
        for side, found in beyond.items():
            total = Marks(
                sum(mark.homes for mark, _ in found),
                sum(mark.others for mark, _ in found),
                sum(mark.made for mark, _ in found),
            )
            name, parts = f"{SIDE_ARROWS[side]} {len(found)} more", total.parts()
            width = tag_width(name, parts)
            start = side_spot(panel, side, width, [spot for _, spot in found])
            at = free_spot(start, (width, height), side in ("left", "right"), panel, taken)
            taken.append(tag_box(at, width, height))
            draw_tag(draw_list, at, name, parts)

    @staticmethod
    def _station_tooltip(railway: Railway, train: Train, station: Cell, supplies: Supplies) -> None:
        """A summary of a station: everything its buildings want, and what a train can load
        there."""
        summary = summary_of(railway, station, supplies(station))
        imgui.begin_tooltip()
        imgui.text(railway.name_of(station))
        colored(NEEDED, "Wants")
        draw_wants(railway.station_demand(station), TOOLTIP_WANTS_PER_ROW)
        _summary_row("To load", MADE, summary.makes, summary.more_makes)
        if can_stop_at(train, station):
            imgui.text_disabled("Click to add it as a stop")
        else:
            imgui.text_disabled("It is already the last stop")
        imgui.end_tooltip()


def _summary_row(
    title: str,
    rgba: Rgba,
    items: list[tuple[Need, float]] | list[tuple[Good, float]],
    more: int,
) -> None:
    colored(rgba, title)
    imgui.same_line(64)
    if not items:
        imgui.text_disabled("nothing")
        return
    for index, (good, amount) in enumerate(items):
        if index:
            imgui.same_line(0, 8)
        good_amount(good, f"{amount:.0f}")
    if more:
        imgui.same_line(0, 8)
        imgui.text_disabled(f"+{more}")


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


def train_spot(railway: Railway, train: Train) -> Vec2 | None:
    """Where on the map the train is now: on its way, or at the station it stands at."""
    placed = railway.position(train)
    if placed is not None:
        return placed[0]
    if not train.stops:
        return None
    standing = train.stops[(train.heading - 1) % len(train.stops)].cell
    x, y = railway.constructions.tile_map.grid.center(*standing)
    return float(x), float(y)


def _draw_train(
    draw_list: imgui.ImDrawList, railway: Railway, train: Train, frame: MapFrame
) -> None:
    spot = None if train.away > 0 else train_spot(railway, train)
    if spot is None:
        return
    x, y = frame.to_screen(*spot)
    radius = min(max(frame.scale * 0.4, 4.0), 9.0)
    draw_list.add_circle_filled((x, y), radius + 2.0, color_u32(STATION_EDGE))
    draw_list.add_circle_filled((x, y), radius, color_u32(TRAIN_DOT))


def add_stop(train: Train, station: Cell) -> None:
    train.stops.append(Stop(station))
    train.restart()


def framing(train: Train) -> tuple[str, bool]:
    """What the route map is framed for: the train, and whether it has any stops."""
    return train.name, bool(train.stops)


def panel_middle(panel: Panel) -> Vec2:
    return panel.left + panel.width / 2, panel.top + panel.height / 2


def _fit(panel: Panel, map_size: Vec2) -> float:
    return min(panel.width / map_size[0], panel.height / map_size[1])


def tag_width(name: str, parts: Sequence[tuple[str, Rgba, float]]) -> float:
    """How wide a tag is with this name and these parts."""
    width = imgui.calc_text_size(name).x + TAG_PAD * 2
    for icon, _, amount in parts:
        width += TAG_GAP * 2 + imgui.calc_text_size(icon).x + 2
        width += imgui.calc_text_size(f"{amount:.0f}").x
    return width


def side_spot(panel: Panel, side: str, width: float, beyond: Sequence[Vec2]) -> Vec2:
    """Where the tag summing up the stations off one side of the map starts: EDGE_INSET inside
    that side, across from where those stations lie on average, kept inside the map and, on the
    left and right, off the rows the tags at the top and bottom take."""
    along_x = sum(x for x, _ in beyond) / len(beyond)
    along_y = sum(y for _, y in beyond) / len(beyond)
    reach = EDGE_INSET + imgui.get_text_line_height() / 2 + 2
    row = imgui.get_text_line_height() + 4 + TAG_APART
    x = min(max(along_x - width / 2, panel.left + EDGE_INSET), panel.right - EDGE_INSET - width)
    y = min(max(along_y, panel.top + reach + row), panel.bottom - reach - row)
    return {
        "left": (panel.left + EDGE_INSET, y),
        "right": (panel.right - EDGE_INSET - width, y),
        "top": (x, panel.top + reach),
        "bottom": (x, panel.bottom - reach),
    }[side]


# A box on screen: its left, top, right and bottom.
type Box = tuple[float, float, float, float]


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


def draw_tag(
    draw_list: imgui.ImDrawList,
    at: Vec2,
    name: str,
    parts: Sequence[tuple[str, Rgba, float]],
) -> None:
    """A cream tag on the map with its left edge's middle at `at`: a name in ink, then each
    part's icon in its colour and its amount, parted by thin lines."""
    x, y = at
    height = imgui.get_text_line_height()
    low = (x, y - height / 2 - 2)
    high = (x + tag_width(name, parts), y + height / 2 + 2)
    draw_list.add_rect_filled(
        (low[0] + 1, low[1] + 2), (high[0] + 1, high[1] + 2), color_u32(TAG_SHADOW), TAG_ROUNDING
    )
    draw_list.add_rect_filled(low, high, color_u32(palette.CREAM), TAG_ROUNDING)
    draw_list.add_rect(low, high, color_u32(palette.BRONZE), TAG_ROUNDING, 1.0)
    left, top = low[0] + TAG_PAD, low[1] + 2
    draw_list.add_text((left, top), color_u32(palette.INK), name)
    left += imgui.calc_text_size(name).x
    for icon, rgba, amount in parts:
        left += TAG_GAP
        draw_list.add_line(
            (left, low[1] + 3), (left, high[1] - 3), color_u32(palette.HAIRLINE), 1.0
        )
        left += TAG_GAP
        draw_list.add_text((left, top), color_u32(rgba), icon)
        left += imgui.calc_text_size(icon).x + 2
        number = f"{amount:.0f}"
        draw_list.add_text((left, top), color_u32(palette.INK), number)
        left += imgui.calc_text_size(number).x


def _label(draw_list: imgui.ImDrawList, at: Vec2, text: str, rgba: Rgba) -> None:
    x, y = at
    draw_list.add_text((x + 1, y + 1), color_u32(LABEL_SHADOW), text)
    draw_list.add_text((x, y), color_u32(rgba), text)
