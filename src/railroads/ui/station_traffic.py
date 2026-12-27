"""The station window's Advanced tab: every good that came to a station or left it over the last
quarter, each as tiles in three columns, what the buildings around make of it, what the station
holds and the needs it met of the buildings it hands out to, joined by arrows saying how much went
each way: over an arrow last month, under it a month on average. A train under what the station
holds stands for the trains: what they unloaded goes up into it or straight on to the buildings,
and what they took on comes down to it."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.clock import QUARTER
from railroads.sim.demand import StationDemand
from railroads.sim.goods import TRAVELLERS, Good, Need
from railroads.sim.station_goods import StationGoods
from railroads.ui import kit
from railroads.ui.demand_view import Pay
from railroads.ui.glyphs import Glyph, draw_glyph
from railroads.ui.ornate import spaced, spaced_text
from railroads.ui.palette import (
    BONE,
    BRONZE_DARK,
    FACE,
    GUNMETAL,
    GUNMETAL_LIGHT,
    HAIRLINE,
    INK,
    MADE_FILL,
    MET_FILL,
    MUTED,
    Rgba,
)
from railroads.ui.station_stock import (
    CARD_HEIGHT,
    SHOWN_AMOUNT,
    Flow,
    demand_flows,
    demand_tip,
    draw_stock,
    draw_tile,
    made_tip,
    short_amount,
    stock_tip,
    supply_flows,
    text_width,
)
from railroads.ui.theme import bold, bold_font, color_u32

# A good's panel: the room round what is in it, between two of them and between two columns of
# them, and the least and most one is wide.
PAD = 12.0
PANEL_GAP = 10.0
COLUMN_GAP = 16.0
PANEL_LEAST = 420.0
PANEL_MOST = 640.0
# How wide the tiles of what is made around and of a need are, and what the station holds, and how
# far apart two needs' tiles stand.
TILE_WIDTH = 46.0
STOCK_WIDTH = 78.0
NEEDS_GAP = 3.0
# How far under what the station holds the train's round pad stands, and how big that is.
TRAIN_DROP = 38.0
TRAIN_PAD = 26.0
TRAIN_ICON = 14.0
# How far an arrow stays from what it joins, how thick the one the most full cars went along last
# month and the thinnest are, how far apart the two between the train and the station run and how
# wide a bend is.
ARROW_GAP = 5.0
THICKEST = 8.0
THINNEST = 1.5
APART = 26.0
BEND = 12.0
# The arrows to and from trains, and the filling of a tile of what is made around, pale enough for
# the bronze number on it.
BY_TRAIN = GUNMETAL_LIGHT
PALE_MADE = (*MADE_FILL[:3], 0.75)
LAST_FONT = 15.0
USUAL_FONT = 13.0
# The sign before an average, and how far before it.
AVERAGE = "\u00d8"
AVERAGE_GAP = 3.0
HEAD_SCALE = 0.85
HELP = (
    f"Over an arrow: last month. Under it, {AVERAGE}: the average over the last {QUARTER} months\n"
    "The thicker it is, the more full cars\n"
    "Train: up, unloaded here; down, taken away; right, straight to the buildings\n"
    "Tiles: the most they could make, held now, still wanted"
)


@dataclass(frozen=True)
class Went:
    """How much of a good went one way last month, and a month on average over the last QUARTER
    months."""

    last: float = 0.0
    usual: float = 0.0

    @property
    def shown(self) -> bool:
        return max(self.last, self.usual) >= SHOWN_AMOUNT


@dataclass(frozen=True)
class Traffic:
    """How a good went through a station: what came to it from the buildings around, what trains
    unloaded and how much of that the station kept (`stored`) and the buildings around took at once,
    what they took later of what it held (`handed`), and what trains took on."""

    good: Good
    # The good's supply card, and those of the needs it met, the one it met most first, with how
    # much of it went to each.
    supply: Flow
    needs: tuple[tuple[Flow, Went], ...] = ()
    came: Went = Went()
    unloaded: Went = Went()
    stored: Went = Went()
    at_once: Went = Went()
    handed: Went = Went()
    loaded: Went = Went()

    @property
    def ways(self) -> tuple[Went, ...]:
        return self.came, self.stored, self.at_once, self.handed, self.loaded

    @property
    def by_train(self) -> bool:
        """Whether trains brought any of it or took any."""
        return self.unloaded.shown or self.loaded.shown

    @property
    def busy(self) -> float:
        """How many full cars of it came and left a month."""
        return self.cars(sum(way.usual for way in self.ways))

    @property
    def most(self) -> float:
        """How many full cars of it went last month the way the most did."""
        return self.cars(max(way.last for way in self.ways))

    def cars(self, amount: float) -> float:
        return amount / self.supply.car if self.supply.car else 0.0


def traffic_of(
    goods: StationGoods, demand: StationDemand, made: Mapping[Good, tuple[float, float]]
) -> list[Traffic]:
    """How each good that came to a station or left it over the last QUARTER months went through
    it, the busiest first."""
    came = goods.came(1), goods.came(QUARTER)
    moved = goods.went(1), goods.went(QUARTER)
    supply = {Good(flow.key.value): flow for flow in supply_flows(goods, made)}
    wanted = {Need(flow.key.value): flow for flow in demand_flows(goods, demand)}
    last, usual = moved
    met: dict[Good, dict[Need, Went]] = {}
    for need, good in {**usual.handed, **usual.at_once}:
        met.setdefault(good, {})[need] = Went(
            *(m.handed.get((need, good), 0.0) + m.at_once.get((need, good), 0.0) for m in moved)
        )
    found = []
    for good in {*came[1], *usual.unloaded, *usual.loaded, *met}:
        unloaded = Went(*(month.unloaded.get(good, 0.0) for month in moved))
        at_once = Went(_of(last.at_once, good), _of(usual.at_once, good))
        kept = Went(
            max(0.0, unloaded.last - at_once.last), max(0.0, unloaded.usual - at_once.usual)
        )
        needs = sorted(met.get(good, {}).items(), key=lambda each: (-each[1].usual, each[0].value))
        found.append(
            Traffic(
                good,
                supply.get(good)
                or Flow(good, goods.held(good), 0.0, goods.car(good), room=goods.limit(good)),
                tuple(
                    (wanted.get(need) or Flow(need, 0.0, 0.0, met=True), went)
                    for need, went in needs
                ),
                came=Went(came[0].get(good, 0.0), came[1].get(good, 0.0)),
                unloaded=unloaded,
                stored=Went() if good in TRAVELLERS else kept,
                at_once=at_once,
                handed=Went(_of(last.handed, good), _of(usual.handed, good)),
                loaded=Went(*(max(0.0, month.loaded.get(good, 0.0)) for month in moved)),
            )
        )
    shown = [traffic for traffic in found if any(way.shown for way in traffic.ways)]
    return sorted(shown, key=lambda traffic: (-traffic.busy, traffic.good.value))


def _of(taken: Mapping[tuple[Need, Good], float], good: Good) -> float:
    """How much of a good was taken for all the needs it meets."""
    return sum(amount for (_, one), amount in taken.items() if one == good)


def panel_height(traffic: Traffic) -> float:
    """How tall a good's panel is: with room for the train under its tiles if any called for it."""
    return 2 * PAD + CARD_HEIGHT + (TRAIN_DROP + TRAIN_PAD if traffic.by_train else 0.0)


def stacked(heights: list[float], columns: int) -> list[tuple[int, float]]:
    """Which column each of a run of panels this tall goes in and how far down it, each in the
    column that is the shortest so far."""
    ends = [0.0] * columns
    places = []
    for height in heights:
        column = ends.index(min(ends))
        places.append((column, ends[column]))
        ends[column] += height + PANEL_GAP
    return places


def draw_traffic(
    goods: StationGoods,
    demand: StationDemand,
    made: Mapping[Good, tuple[float, float]],
    pay: Pay,
) -> None:
    """Every good's way through a station as a panel of tiles joined by arrows, in as many columns
    as fit, under heads naming the tiles that stay put as the panels scroll. A unit of each good
    earns `pay` there."""
    traffic = traffic_of(goods, demand, made)
    if not traffic:
        imgui.text_disabled(f"Nothing came here or left over the last {QUARTER} months")
        return
    room = imgui.get_content_region_avail().x - imgui.get_style().scrollbar_size
    columns = max(1, int((room + COLUMN_GAP) // (PANEL_LEAST + COLUMN_GAP)))
    columns = min(columns, len(traffic))
    width = min(PANEL_MOST, (room - COLUMN_GAP * (columns - 1)) / columns)
    for column in range(columns):
        _draw_heads(imgui.get_cursor_screen_pos(), column * (width + COLUMN_GAP), width, column)
    imgui.dummy((room, imgui.get_font_size() + 4))
    most = max(each.most for each in traffic)
    imgui.begin_child("##traffic")
    corner = imgui.get_cursor_screen_pos()
    heights = [panel_height(each) for each in traffic]
    places = stacked(heights, columns)
    for each, height, (column, down) in zip(traffic, heights, places, strict=True):
        left = corner.x + column * (width + COLUMN_GAP)
        _draw_panel(each, (left, corner.y + down), width, height, most, pay)
    imgui.dummy((room, max(down + tall for (_, down), tall in zip(places, heights, strict=True))))
    imgui.end_child()


def _draw_heads(at: imgui.ImVec2, shift: float, width: float, column: int) -> None:
    """What the three tiles of the panels under it are, over each of them, with the marks their
    halves have on a card at a glance, and the tab's help at the first."""
    draw, tint = imgui.get_window_draw_list(), color_u32(MUTED)
    left, mark = at.x + shift, 12.0
    supply, stock, demand = (spaced(text, HEAD_SCALE) for text in ("SUPPLY", "STOCKPILE", "DEMAND"))
    x = left + PAD
    draw.add_text(imgui.get_font(), mark, (x, at.y), tint, fa.ICON_FA_INDUSTRY)
    spaced_text(draw, (x + mark + 6, at.y), "SUPPLY", MUTED, HEAD_SCALE)
    if not column:
        imgui.set_cursor_screen_pos((x + mark + 6 + supply, at.y - 3))
        imgui.dummy((0, 0))
        kit.help_mark(HELP)
        imgui.set_cursor_screen_pos(at)
    x = left + (width - stock - mark - 6) / 2
    draw_glyph(draw, Glyph.WAREHOUSE, (x, at.y + 1), mark, tint)
    spaced_text(draw, (x + mark + 6, at.y), "STOCKPILE", MUTED, HEAD_SCALE)
    spaced_text(draw, (left + width - PAD - demand, at.y), "DEMAND", MUTED, HEAD_SCALE)


def _draw_panel(
    traffic: Traffic,
    corner: tuple[float, float],
    width: float,
    height: float,
    most: float,
    pay: Pay,
) -> None:
    """A good's panel: what is made of it around, what the station holds and the needs it met on
    a line, the train under the middle one, and the arrows joining them, as thick as many full cars
    went along them, of the `most` that went any way."""
    draw = imgui.get_window_draw_list()
    x, y = corner
    far = (x + width, y + height)
    draw.add_rect_filled(corner, far, color_u32(FACE), 8.0)
    draw.add_rect(corner, far, color_u32(HAIRLINE), 8.0, thickness=1.0)
    top, bottom = y + PAD, y + PAD + CARD_HEIGHT
    lane, middle = (top + bottom) / 2, x + width / 2
    supply = traffic.supply
    scale = most * supply.car

    stock_left, stock_right = middle - STOCK_WIDTH / 2, middle + STOCK_WIDTH / 2
    draw_stock(supply, (stock_left, top), STOCK_WIDTH)
    _tip_over((stock_left, top), (stock_right, bottom), lambda: stock_tip(supply))

    if supply.most >= SHOWN_AMOUNT:
        made_right = x + PAD + TILE_WIDTH
        draw_tile(
            supply, supply.most, supply.lately, PALE_MADE, (x + PAD, top), TILE_WIDTH, BRONZE_DARK
        )
        _tip_over((x + PAD, top), (made_right, bottom), lambda: made_tip(supply))
        _draw_along(
            traffic.came,
            scale,
            [(made_right + ARROW_GAP, lane), (stock_left - ARROW_GAP, lane)],
            MADE_FILL,
            "came from the buildings around",
        )

    needs = traffic.needs
    needs_width = len(needs) * (TILE_WIDTH + NEEDS_GAP) - NEEDS_GAP
    needs_left = x + width - PAD - needs_width
    for number, (need, took) in enumerate(needs):
        left = needs_left + number * (TILE_WIDTH + NEEDS_GAP)
        draw_tile(need, need.amount, need.share, MET_FILL, (left, top), TILE_WIDTH)
        _tip_over(
            (left, top),
            (left + TILE_WIDTH, bottom),
            lambda need=need, took=took: _need_tip(need, took, traffic.good, pay),
        )
    _draw_along(
        traffic.handed,
        scale,
        [(stock_right + ARROW_GAP, lane), (needs_left - ARROW_GAP, lane)],
        MET_FILL,
        "taken by the buildings around of what the station held",
    )
    if traffic.by_train:
        _draw_trains(traffic, scale, (middle, bottom), needs_left + needs_width / 2)


def _draw_trains(
    traffic: Traffic, scale: float, under: tuple[float, float], needs_middle: float
) -> None:
    """The train under what the station holds (`under` its middle), with the arrows between them
    and the one on to the needs the good met."""
    draw = imgui.get_window_draw_list()
    middle, bottom = under
    centre = bottom + TRAIN_DROP + TRAIN_PAD / 2
    draw.add_circle_filled((middle, centre), TRAIN_PAD / 2, color_u32(GUNMETAL), 28)
    icon = fa.ICON_FA_TRAIN
    at = (middle - text_width(icon, TRAIN_ICON) / 2, centre - TRAIN_ICON / 2)
    draw.add_text(imgui.get_font(), TRAIN_ICON, at, color_u32(BONE), icon)
    over, pad_top = bottom + ARROW_GAP, centre - TRAIN_PAD / 2 - ARROW_GAP / 2
    both = traffic.stored.shown and traffic.loaded.shown
    aside = APART / 2 if both else 0.0
    _draw_upright(
        traffic.stored, scale, (middle - aside, pad_top), over, -1, "unloaded into the station"
    )
    _draw_upright(traffic.loaded, scale, (middle + aside, over), pad_top, 1, "taken away by trains")
    words = "taken by the buildings around straight from trains"
    if traffic.good in TRAVELLERS:
        words = "brought by trains and wanted here"
    _draw_along(
        traffic.at_once,
        scale,
        [
            (middle + TRAIN_PAD / 2 + ARROW_GAP, centre),
            (needs_middle, centre),
            (needs_middle, bottom + ARROW_GAP),
        ],
        BY_TRAIN,
        words,
        _unwanted(traffic),
    )


def _unwanted(traffic: Traffic) -> str:
    """How many passengers or letters trains brought last month that nobody here wanted."""
    if traffic.good not in TRAVELLERS:
        return ""
    more = traffic.unloaded.last - traffic.at_once.last
    return f"{more:,.0f} more came last month than were wanted" if more >= SHOWN_AMOUNT else ""


def _thickness(way: Went, scale: float) -> float:
    """How thick an arrow is: `scale` of the good went along one drawn the thickest."""
    return max(THINNEST, THICKEST * min(1.0, way.last / scale)) if scale > 0 else THINNEST


def _draw_along(
    way: Went,
    scale: float,
    points: list[tuple[float, float]],
    colour: Rgba,
    words: str,
    more: str = "",
) -> None:
    """An arrow for what went one way, along a level line and maybe up from its end: last month's
    amount over the middle of the level part and the average under it."""
    if not way.shown:
        return
    thick = _thickness(way, scale)
    _draw_arrow(points, thick, colour, way.last >= SHOWN_AMOUNT)
    (start, level), (end, _) = points[:2]
    middle = (start + end) / 2
    _draw_last(way, (middle, level - thick / 2 - LAST_FONT - 2), 0.5)
    _draw_usual(way, (middle, level + thick / 2 + 2), 0.5)
    _tip_over((start, level - 20), (end, level + 20), lambda: _way_tip(way, words, more))


def _draw_upright(
    way: Went, scale: float, start: tuple[float, float], end: float, side: int, words: str
) -> None:
    """An arrow up or down between the train and the station, last month's amount over the average
    on its `side`, -1 for the left."""
    if not way.shown:
        return
    thick = _thickness(way, scale)
    x, y = start
    _draw_arrow([start, (x, end)], thick, BY_TRAIN, way.last >= SHOWN_AMOUNT)
    middle = (y + end) / 2
    beside = x + side * (thick / 2 + 8) + (_sign_width() if side > 0 else 0.0)
    align = 0.0 if side > 0 else 1.0
    _draw_last(way, (beside, middle - LAST_FONT), align)
    _draw_usual(way, (beside, middle), align)
    low, high = sorted((x - side * 6, x + side * 56))
    _tip_over((low, min(y, end)), (high, max(y, end)), lambda: _way_tip(way, words))


def _draw_last(way: Went, at: tuple[float, float], align: float) -> None:
    """Last month's amount beside an arrow, bold; `align` is the share of its width left of `at`."""
    text = short_amount(way.last)
    with bold():
        wide = text_width(text, LAST_FONT)
    corner = (at[0] - wide * align, at[1])
    imgui.get_window_draw_list().add_text(bold_font(), LAST_FONT, corner, color_u32(INK), text)


def _draw_usual(way: Went, at: tuple[float, float], align: float) -> None:
    """The average beside an arrow, greyish, its sign before it so that it stands under last month's
    amount; `align` is the share of its width, without the sign, left of `at`."""
    text = short_amount(way.usual)
    left = at[0] - text_width(text, USUAL_FONT) * align
    for part, x in ((text, left), (AVERAGE, left - _sign_width())):
        imgui.get_window_draw_list().add_text(
            imgui.get_font(), USUAL_FONT, (x, at[1]), color_u32(MUTED), part
        )


def _sign_width() -> float:
    """How far before an average its sign begins."""
    return text_width(AVERAGE, USUAL_FONT) + AVERAGE_GAP


def _draw_arrow(
    points: list[tuple[float, float]], thick: float, colour: Rgba, strong: bool
) -> None:
    """An arrow along points joined at right angles, its corners rounded, pale where nothing went
    that way last month."""
    draw = imgui.get_window_draw_list()
    tint = color_u32((*colour[:3], 1.0 if strong else 0.4))
    (x0, y0), (x1, y1) = points[-2:]
    length = max(abs(x1 - x0), abs(y1 - y0)) or 1.0
    along = ((x1 - x0) / length, (y1 - y0) / length)
    head, half = 7.0 + thick * 0.6, 4.0 + thick * 0.7
    neck = (x1 - along[0] * head, y1 - along[1] * head)
    draw.path_clear()
    draw.path_line_to(points[0])
    for before, corner, after in zip(points, points[1:], points[2:], strict=False):
        near, far = _towards(corner, before), _towards(corner, after)
        draw.path_line_to(near)
        draw.path_bezier_quadratic_curve_to(corner, far)
    draw.path_line_to((neck[0] + along[0], neck[1] + along[1]))
    draw.path_stroke(tint, thickness=thick)
    across = (-along[1] * half, along[0] * half)
    draw.add_triangle_filled(
        (x1, y1),
        (neck[0] + across[0], neck[1] + across[1]),
        (neck[0] - across[0], neck[1] - across[1]),
        tint,
    )


def _towards(corner: tuple[float, float], other: tuple[float, float]) -> tuple[float, float]:
    """The point BEND from a corner on the way to another point."""
    gone = (other[0] - corner[0], other[1] - corner[1])
    length = max(abs(gone[0]), abs(gone[1])) or 1.0
    share = min(1.0, BEND / length)
    return corner[0] + gone[0] * share, corner[1] + gone[1] * share


def _need_tip(need: Flow, took: Went, good: Good, pay: Pay) -> None:
    """How much of a good went to a need it met, then what is still wanted of that need."""
    imgui.text(f"Took {took.last:,.0f} {good.value} last month")
    imgui.text_disabled(f"{took.usual:,.0f} a month on average over the last {QUARTER} months")
    imgui.separator()
    demand_tip(pay)(need)


def _way_tip(way: Went, words: str, more: str = "") -> None:
    imgui.text(f"{way.last:,.0f} {words} last month")
    imgui.text_disabled(f"{way.usual:,.0f} a month on average over the last {QUARTER} months")
    if more:
        imgui.text_disabled(more)


def _tip_over(
    low: tuple[float, float], high: tuple[float, float], fill: Callable[[], None]
) -> None:
    """A tooltip over a part of the page, filled by `fill`."""
    if imgui.is_window_hovered() and imgui.is_mouse_hovering_rect(low, high):
        imgui.begin_tooltip()
        fill()
        imgui.end_tooltip()
