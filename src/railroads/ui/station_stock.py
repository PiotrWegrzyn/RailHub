"""What a station holds, gathers and hands out as rows of goods, the filters cutting them down by
stock, supply, demand, category and a search, and goods and needs drawn at a glance as cards: what
the station holds, what comes to it and what the buildings around still want of it."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.clock import QUARTER
from railroads.sim.demand import StationDemand
from railroads.sim.goods import COMMON_GOODS, FITS, FOODS, TRAVELLERS, Good, Need
from railroads.sim.station_goods import StationGoods
from railroads.sim.trains import amount_of
from railroads.ui import kit
from railroads.ui.demand_view import demand_lines
from railroads.ui.palette import BEIGE, BRONZE_DARK, CHERRY, GUNMETAL_LIGHT, INK, MUTED, Rgba
from railroads.ui.theme import bold, bold_font, color_u32, draw_good_icon, draw_wagon, tip
from railroads.words import plural

# The least of a good the station holds for it to show.
SHOWN_AMOUNT = 0.5
SEARCH_WIDTH = 210.0
CATEGORY_WIDTH = 190.0
# The categories goods can be cut down to, each with its goods; a need falls in the first holding
# any good that meets it, and every good in none of them in the last.
OTHERS = "Raw goods and industry"
CATEGORY_GOODS: dict[str, frozenset[Good]] = {
    "Passengers and mail": frozenset(TRAVELLERS),
    "Food and drink": frozenset(
        {
            *FOODS,
            *FITS[Need.ALCOHOL],
            *FITS[Need.HOT_DRINKS],
            Good.COLA,
            Good.REFINED_SUGAR,
        }
    ),
    "Building materials": frozenset({*FITS[Need.MATERIALS], Good.CLAY, Good.SAND}),
    "Fuel and power": frozenset({Good.COAL, Good.OIL, Good.GAS, Good.FUEL, Good.ELECTRICITY}),
    "Home goods": frozenset(
        {
            *COMMON_GOODS,
            *FITS[Need.LUXURIES],
            Good.ELECTRONICS,
            Good.APPLIANCES,
            Good.NEWSPAPERS,
            Good.FAITH,
            Good.ENTERTAINMENT,
        }
    ),
}
CATEGORIES = (*CATEGORY_GOODS, OTHERS)


def category_of(key: Good | Need) -> str:
    """The category a good or a need falls in."""
    goods = FITS.get(key, ()) if isinstance(key, Need) else (key,)
    for category, members in CATEGORY_GOODS.items():
        if any(good in members for good in goods):
            return category
    return OTHERS


@dataclass(frozen=True)
class GoodsRow:
    """A good a station holds, or a need the buildings around have, such as food, which any
    good of its kind meets: how much the station holds of it and the most it can, how much one
    car of the era holds of it, how much the buildings it gathers from made of it last month and
    could make, and how much the buildings it hands out to took of it this month and want a
    month."""

    key: Good | Need
    held: float = 0.0
    limit: float = 0.0
    car: float = 0.0
    made: float = 0.0
    could_make: float = 0.0
    met: float = 0.0
    wanted: float = 0.0

    @property
    def left(self) -> float:
        """How much more of it the buildings around take this month."""
        return max(0.0, self.wanted - self.met)

    @property
    def key_good(self) -> Good:
        """The good of the row, for a need of a good's own name that good."""
        return self.key if isinstance(self.key, Good) else Good(self.key.value)

    @property
    def cars(self) -> float:
        """How many cars' worth of it the station holds."""
        return self.held / self.car if self.car else 0.0

    @property
    def fullness(self) -> float:
        """How much of what it can hold of it the station holds."""
        return self.held / self.limit if self.limit else 0.0


def goods_rows(
    goods: StationGoods, demand: StationDemand, made: Mapping[Good, tuple[float, float]]
) -> list[GoodsRow]:
    """A row for each good held, made around or wanted, also what was only left here, a good
    and the need of its own name sharing one."""
    rows: dict[Good | Need, GoodsRow] = {}

    def key_of(good: Good) -> Good | Need:
        try:
            return Need(good.value)
        except ValueError:
            return good

    for good, amount in {**goods.freight(), **goods.waiting()}.items():
        if amount >= SHOWN_AMOUNT:
            key = key_of(good)
            rows[key] = GoodsRow(key, held=amount, limit=goods.limit(good), car=goods.car(good))
    for good, (amount, most) in made.items():
        if most >= SHOWN_AMOUNT:
            key = key_of(good)
            rows[key] = replace(rows.get(key, GoodsRow(key)), made=amount, could_make=most)
    for need, capacity in demand.capacity.items():
        if capacity >= SHOWN_AMOUNT:
            record = demand.record(need)
            rows[need] = replace(rows.get(need, GoodsRow(need)), met=record.met, wanted=capacity)
    return list(rows.values())


@dataclass
class GoodsFilter:
    """Which goods show: only those in stock, made around or wanted, of a category, or matching
    a search; nothing set shows them all."""

    in_stock: bool = False
    supply: bool = False
    demand: bool = False
    category: str | None = None
    search: str = ""

    @property
    def words(self) -> str:
        return self.search.strip().lower()

    @property
    def active(self) -> bool:
        return any((self.in_stock, self.supply, self.demand, self.category, self.words))

    def keeps(self, row: GoodsRow) -> bool:
        if self.in_stock and row.held < SHOWN_AMOUNT:
            return False
        if self.supply and row.could_make < SHOWN_AMOUNT:
            return False
        if self.demand and row.wanted < SHOWN_AMOUNT:
            return False
        if self.category is not None and category_of(row.key) != self.category:
            return False
        if not self.words:
            return True
        names = [row.key.value]
        if isinstance(row.key, Need):
            names += [good.value for good in FITS.get(row.key, ())]
        return any(self.words in name.lower() for name in names)

    def station_rows(self, name: str, rows: list[GoodsRow]) -> list[GoodsRow] | None:
        """The rows of a station named `name` the filter keeps, or None where it keeps the
        station out: a search matching its name keeps all its goods the other filters do."""
        if not self.active:
            return rows
        by_goods = replace(self, search="") if self.words in name.lower() else self
        if not by_goods.active:
            return rows
        kept = [row for row in rows if by_goods.keeps(row)]
        return kept or None


def draw_filters(kept: GoodsFilter, shown: str, what: str, hint: str) -> GoodsFilter:
    """The filters on a line, or two where the room is narrow: a search with `hint` in it, pills
    for goods in stock, made around and wanted, the category, then `shown`, saying `what` it
    counts on hover, and a button clearing them while any is set. Returns the filter, a new one
    once cleared."""
    imgui.set_next_item_width(SEARCH_WIDTH)
    _, kept.search = imgui.input_text_with_hint(
        "##search goods", f"{fa.ICON_FA_SEARCH}  {hint}", kept.search
    )
    for label, name, tells in (
        ("In stock", "in_stock", "Only the goods held at the station"),
        ("Supply", "supply", "Only the goods the buildings it gathers from make"),
        ("Demand", "demand", "Only the goods the buildings it hands out to want"),
    ):
        _flow(imgui.calc_text_size(f"{fa.ICON_FA_CHECK}  {label}").x + 20)
        if kit.toggle(label, getattr(kept, name), tells):
            setattr(kept, name, not getattr(kept, name))
    _flow(CATEGORY_WIDTH)
    imgui.set_next_item_width(CATEGORY_WIDTH)
    if imgui.begin_combo("##category", kept.category or "All categories"):
        for choice in (None, *CATEGORIES):
            if imgui.selectable(choice or "All categories", kept.category == choice)[0]:
                kept.category = choice
        imgui.end_combo()
    clear = f"{fa.ICON_FA_TIMES}  Clear"
    wide = imgui.calc_text_size(shown).x + (
        imgui.calc_text_size(clear).x + 2 * kit.BUTTON_PADDING[0] + 10 if kept.active else 0
    )
    _flow(wide)
    imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x - wide)
    imgui.align_text_to_frame_padding()
    imgui.text_disabled(shown)
    tip(what)
    if kept.active:
        imgui.same_line(0, 10)
        if kit.button(clear):
            return GoodsFilter()
    return kept


def _flow(width: float) -> None:
    """Goes on along the line for an item `width` wide where it fits, or onto the next."""
    imgui.same_line(0, 8)
    if imgui.get_content_region_avail().x < width:
        imgui.new_line()


def full_cars(held: float, car: float) -> int:
    """How many full cars' worth of a good there is in `held`."""
    return int(held / car + 1e-9) if car else 0


# A good or need at a glance, as a card: its least width and its height, its icon at the top left,
# how much bigger than the window's letters its amount is and the size of the letters of the most
# and what stands beside the amount, how far the card's contents stay from its edges and how wide
# the wagon by a good's full cars is.
CARD_WIDTH = 70.0
CARD_HEIGHT = 54.0
CARD_ICON = 26.0
MONTH_SCALE = 1.3
SIDE_FONT = 13.0
CARD_INSET = 5.0
CARD_WAGON = 14.0
# How see-through a card's filling is, and the light grey filling a card of a good held.
FILL_ALPHA = 0.55
STOCK_FILL = (*GUNMETAL_LIGHT[:3], 0.45)
# The little triangles at a card's sides pointing at the height of the average, with a thin line
# between them, and how big they are.
AVERAGE_MARK = BRONZE_DARK
MARK_SIZE = 3.5


@dataclass(frozen=True)
class Flow:
    """A good or a need at a glance: how much of it there is and the most there could be, one car
    of the era holding `car` of it; for supply and demand also how much of it there was a month on
    average over the last QUARTER months."""

    key: Good | Need
    amount: float
    most: float
    car: float = 0.0
    average: float | None = None
    # For a need, its card fills by what was met of the most wanted, not by what is still wanted.
    met: bool = False
    # For a good's supply, how much of it came this month, of which `amount` still waits.
    came: float = 0.0

    @property
    def share(self) -> float:
        """How high its card fills: by how much there is of the most there could be, or for a need
        by how much of the most wanted was met."""
        return self._height(self.amount)

    @property
    def usual(self) -> float:
        """At what height of its card the average stands."""
        return self._height(self.average or 0.0)

    def _height(self, amount: float) -> float:
        if self.most <= 0:
            return 0.0
        share = min(max(amount / self.most, 0.0), 1.0)
        return 1.0 - share if self.met else share


def stock_flows(goods: StationGoods) -> list[Flow]:
    """What the station holds of each good, of the most it can, the most first."""
    held = {**goods.freight(), **goods.waiting()}
    flows = [
        Flow(good, amount, goods.limit(good), goods.car(good))
        for good, amount in held.items()
        if amount >= SHOWN_AMOUNT
    ]
    return sorted(flows, key=lambda flow: (-flow.amount, flow.key.value))


def supply_flows(goods: StationGoods, made: Mapping[Good, tuple[float, float]]) -> list[Flow]:
    """Each good that came to the station this month, as much of it as still waits there, and a
    month on average over the last QUARTER months, of the most the buildings it gathers from could
    make of it a month; the most waiting first."""
    month, average = goods.came(1), goods.came(QUARTER)
    flows = []
    for good in month.keys() | average.keys() | made.keys():
        came, most = month.get(good, 0.0), made.get(good, (0.0, 0.0))[1]
        waits = min(came, goods.stockpile.get(good, 0.0))
        usual = average.get(good, 0.0)
        if max(came, usual, most) >= SHOWN_AMOUNT:
            top = max(most, came, usual)
            flows.append(Flow(good, waits, top, goods.car(good), usual, came=came))
    return sorted(
        flows, key=lambda flow: (-flow.amount, -(flow.average or 0.0), -flow.most, flow.key.value)
    )


def demand_flows(goods: StationGoods, demand: StationDemand) -> list[Flow]:
    """Each need the buildings around still take this month, and were still short of as a month
    ended on average over the last QUARTER months, of what they want of the station a month; the
    most this month first."""
    flows = []
    for need, most in demand.capacity.items():
        if most >= SHOWN_AMOUNT:
            car = goods.car(Good(need.value)) if need.value in GOOD_NAMES else 0.0
            usual = demand.short(need, QUARTER)
            flows.append(Flow(need, demand.record(need).left, max(most, usual), car, usual, True))
    return sorted(
        flows, key=lambda flow: (-flow.amount, -(flow.average or 0.0), -flow.most, flow.key.value)
    )


GOOD_NAMES = frozenset(good.value for good in Good)


def with_travellers(
    made: Mapping[Good, tuple[float, float]], demand: StationDemand
) -> dict[Good, tuple[float, float]]:
    """What the buildings a station gathers from made of each good and could make, with the
    passengers and mail the buildings around it send a month."""
    return {**made, **{Good(need.value): (sent, sent) for need, sent in demand.fresh.items()}}


def stock_full(flow: Flow) -> bool:
    """Whether the station holds all it can of a good."""
    return flow.amount >= flow.most - SHOWN_AMOUNT


def stock_tip(flow: Flow) -> None:
    """What a good held is, how much of it and how many full cars of it there are."""
    good = Good(flow.key.value)
    cars = full_cars(flow.amount, flow.car)
    imgui.text(flow.key.value.capitalize())
    imgui.text_disabled(
        f"{flow.amount:,.0f} of {flow.most:,.0f}  \u00b7  {cars} full {plural('car', cars)}"
    )
    imgui.text_disabled(f"A car carries {amount_of(good, flow.car)}")
    if stock_full(flow):
        imgui.text_disabled("All it can hold: more storage lets it gather more")


def supply_tip(flow: Flow) -> None:
    """What a good that came to a station is, how much came and how much could."""
    good = Good(flow.key.value)
    imgui.text(flow.key.value.capitalize())
    imgui.text_disabled(
        f"{flow.amount:,.0f} still waits of the {flow.came:,.0f} that came this month"
    )
    imgui.text_disabled(
        f"{flow.average or 0.0:,.0f} a month on average over the last {QUARTER} months"
    )
    imgui.text_disabled(f"The buildings around could make {flow.most:,.0f} a month")
    if flow.car:
        imgui.text_disabled(
            f"{flow.amount / flow.car:,.1f} cars this month, "
            f"each carrying {amount_of(good, flow.car)}"
        )


def demand_tip(flow: Flow) -> None:
    """What a need is, how much of it is still wanted and what a unit for it earns."""
    need = Need(flow.key.value)
    imgui.text(flow.key.value.capitalize())
    imgui.text_disabled(f"{flow.amount:,.0f} is still wanted this month")
    imgui.text_disabled(
        f"{flow.average or 0.0:,.0f} was still wanted as a month ended, on average over the "
        f"last {QUARTER} months"
    )
    imgui.text_disabled(f"They want up to {flow.most:,.0f} a month of the station")
    for line in demand_lines(need):
        imgui.text_disabled(line)


def short_amount(amount: float) -> str:
    """An amount short enough for a small chip: whole, to a tenth below one, and in thousands
    from a thousand."""
    if amount >= 9_999.5:
        return f"{amount / 1000:,.0f}k"
    if amount >= 999.5:
        return f"{amount / 1000:.1f}".removesuffix(".0") + "k"
    return kit.bar_amount(amount)


def _text_width(text: str, size: float) -> float:
    return imgui.calc_text_size(text).x * size / imgui.get_font_size()


def _aside(flow: Flow) -> str:
    """What a card shows small at its bottom right: the average, or for a good held how many full
    cars of it there are."""
    if flow.average is None:
        return f"{full_cars(flow.amount, flow.car)}"
    return short_amount(flow.average)


def flow_size(flow: Flow) -> tuple[float, float]:
    """How wide and tall a good or need is at a glance."""
    big = imgui.get_font_size() * MONTH_SCALE
    aside = _text_width(_aside(flow), SIDE_FONT) + (CARD_WAGON + 3 if flow.average is None else 0.0)
    with bold():
        amount = _text_width(short_amount(flow.amount), big)
    numbers = amount + aside + 4 * CARD_INSET
    return max(CARD_WIDTH, numbers), CARD_HEIGHT


def draw_flow(
    flow: Flow,
    fill: Rgba,
    full: bool = False,
    hover: Callable[[], None] | None = None,
    button: str | None = None,
) -> bool:
    """A good or need at a glance as a card filling from the bottom by how much there is of the
    most there could be, or for a need by how much of the most wanted was met, in `fill`, or cherry
    while `full`, with little triangles at its sides and a thin line between them at the height of the average: its icon at the top left and
    the most in bronze at the top right; at the bottom how much there is big and bold, under the icon's
    middle while it is as narrow, and at the right, greyish, the average, or for a good held how
    many full cars of it there are by a small wagon. `hover` fills its tooltip. With `button`, its
    ID, it can be clicked and dragged; returns whether it was clicked."""
    width, height = flow_size(flow)
    low = imgui.get_cursor_screen_pos()
    clicked = False
    if button is None:
        imgui.dummy((width, height))
    else:
        clicked = imgui.invisible_button(button, (width, height))
    draw = imgui.get_window_draw_list()
    high = (low.x + width, low.y + height)
    draw.add_rect_filled(low, high, color_u32(BEIGE), 7.0)
    if flow.share > 0:
        top = low.y + height * (1 - flow.share)
        colour = CHERRY if full else fill
        colour = (*colour[:3], colour[3] * FILL_ALPHA)
        draw.push_clip_rect((low.x, top), high, True)
        draw.add_rect_filled(low, high, color_u32(colour), 7.0)
        draw.pop_clip_rect()
    if flow.average is not None and flow.most > 0:
        level = high[1] - height * flow.usual
        mark = color_u32(AVERAGE_MARK)
        line = color_u32((*AVERAGE_MARK[:3], 0.6))
        draw.add_line((low.x, level), (high[0], level), line, 1.0)
        for edge, inward in ((low.x, 1), (high[0], -1)):
            tip_x = edge + inward * MARK_SIZE * 1.3
            draw.add_triangle_filled(
                (edge, level - MARK_SIZE), (edge, level + MARK_SIZE), (tip_x, level), mark
            )
    draw_good_icon(draw, flow.key, (low.x + CARD_INSET - 1, low.y + 3), CARD_ICON)
    font = imgui.get_font()
    right = high[0] - CARD_INSET
    most = short_amount(flow.most)
    corner = (right - _text_width(most, SIDE_FONT), low.y + CARD_INSET - 1)
    draw.add_text(font, SIDE_FONT, corner, color_u32(BRONZE_DARK), most)
    big = imgui.get_font_size() * MONTH_SCALE
    amount = short_amount(flow.amount)
    middle = low.x + CARD_INSET - 1 + CARD_ICON / 2
    with bold():
        wide = _text_width(amount, big)
    left = max(low.x + CARD_INSET + 1, middle - wide / 2)
    top = high[1] - big - 3
    draw.add_text(bold_font(), big, (left, top), color_u32(INK), amount)
    line = top + (big - SIDE_FONT) * 0.8
    if flow.average is None:
        right -= CARD_WAGON
        draw_wagon(draw, (right, line + 2), CARD_WAGON)
        right -= 3
    aside = _aside(flow)
    corner = (right - _text_width(aside, SIDE_FONT), line)
    draw.add_text(font, SIDE_FONT, corner, color_u32(MUTED), aside)
    if hover is not None and imgui.is_item_hovered():
        imgui.begin_tooltip()
        hover()
        imgui.end_tooltip()
    return clicked


def draw_flows(
    flows: list[Flow],
    fill: Rgba,
    hover: Callable[[Flow], None],
    empty: str,
    full: Callable[[Flow], bool] = lambda _: False,
) -> None:
    """Goods or needs at a glance, as many to a line as fit, the next ones on the lines after."""
    if not flows:
        imgui.text_disabled(empty)
        return
    room = imgui.get_content_region_avail().x
    used = 0.0
    for number, flow in enumerate(flows):
        width = flow_size(flow)[0]
        if number and used + FLOW_GAP + width <= room:
            imgui.same_line(0, FLOW_GAP)
            used += FLOW_GAP + width
        else:
            if number:
                imgui.set_cursor_pos_y(imgui.get_cursor_pos_y() + LINE_GAP)
            used = width
        draw_flow(flow, fill, full(flow), lambda flow=flow: hover(flow))


# The room between two goods or needs on a line, and between two lines of them.
FLOW_GAP = 18.0
LINE_GAP = 6.0
