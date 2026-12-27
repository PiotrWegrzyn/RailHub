"""What a station holds, gathers and hands out as rows of goods, the filters cutting them down by
stock, supply, demand, category and a search, and goods and needs drawn at a glance as cards: what
the station holds and what comes to it, and what the buildings around still want of it."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from functools import lru_cache

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.clock import QUARTER
from railroads.sim.demand import StationDemand
from railroads.sim.goods import COMMON_GOODS, FITS, FOODS, TRAVELLERS, Good, Need
from railroads.sim.station_goods import StationGoods
from railroads.sim.trains import amount_of
from railroads.ui import kit
from railroads.ui.demand_view import TRAVELLER_NEEDS, Pay, demand_lines
from railroads.ui.glyphs import Glyph, draw_glyph
from railroads.ui.palette import (
    BEIGE,
    BONE,
    BRONZE_DARK,
    CHERRY,
    GUNMETAL,
    GUNMETAL_LIGHT,
    INK,
    MUTED,
    Rgba,
)
from railroads.ui.theme import (
    bold,
    bold_font,
    color_u32,
    draw_badged_icon,
    draw_wagon,
    tip,
)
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


def goods_rows(
    goods: StationGoods, demand: StationDemand, made: Mapping[Good, tuple[float, float]]
) -> list[GoodsRow]:
    """A row for each good held, made around or wanted, also what was only left here, a good
    and the need of its own name sharing one."""
    found: dict[Good | Need, dict[str, float]] = {}

    def key_of(good: Good) -> Good | Need:
        try:
            return Need(good.value)
        except ValueError:
            return good

    for good, amount in {**goods.freight(), **goods.waiting()}.items():
        if amount >= SHOWN_AMOUNT:
            key = key_of(good)
            found[key] = {"held": amount, "limit": goods.limit(good), "car": goods.car(good)}
    for good, (amount, most) in made.items():
        if most >= SHOWN_AMOUNT:
            key = key_of(good)
            found.setdefault(key, {}).update(made=amount, could_make=most)
    for need, capacity in demand.capacity.items():
        if capacity >= SHOWN_AMOUNT:
            found.setdefault(need, {}).update(met=demand.record(need).met, wanted=capacity)
    return [GoodsRow(key, **amounts) for key, amounts in found.items()]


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


# A good or need at a glance, as a card of two halves: its height, the least widths of its halves,
# its icon at the top of the left one, how much bigger than the window's letters its amount is and
# the size of the letters of the numbers on the right one, and how far the card's contents stay
# from its edges.
CARD_HEIGHT = 54.0
LEAST_HALVES = (42.0, 30.0)
CARD_ICON = 22.0
CARD_ICON_TOP = 6.0
MONTH_SCALE = 1.3
SIDE_FONT = 13.0
CARD_INSET = 5.0
# How wide the wagon by a good's full cars is.
CARD_WAGON = 14.0
# How see-through a card's filling is, and the light grey filling the half of a good held.
FILL_ALPHA = 0.55
# The least a half with anything in it fills, so that it shows over the card's outline.
LEAST_FILL = 5.0
STOCK_FILL = (*GUNMETAL_LIGHT[:3], 0.45)
# The little triangles at a card's sides pointing at the height of the average, with a thin line
# between them, and how big they are.
AVERAGE_MARK = BRONZE_DARK
MARK_SIZE = 3.5
# The strip over the halves of a good's card, heading what the station holds with a warehouse and
# what comes to it with works: its height, how big those icons are and how far under its top.
HEAD_HEIGHT = 12.0
HEAD_ICON = 10.0
HEAD_INSET = 3.0
HEAD_TINT = (*INK[:3], 0.55)


@dataclass(frozen=True)
class Flow:
    """A good or a need at a glance: how much of it there is now, the most there could be a month,
    one car of the era holding `car` of it, and how much of it there was last month (`last`) and a
    month on average over the last QUARTER months."""

    key: Good | Need
    amount: float
    most: float
    car: float = 0.0
    average: float = 0.0
    last: float = 0.0
    # For a need, of which what is still wanted counts, so that its card fills by what was met.
    met: bool = False
    # For a good's supply, the most of it the station can hold.
    room: float = 0.0
    # For a good to load, up to how much of it the train itself brings from the stop before.
    by_train: float = 0.0

    @property
    def head(self) -> float:
        """How tall the strip heading the halves of its card is, which a need's has none of."""
        return 0.0 if self.met else HEAD_HEIGHT

    @property
    def only_by_train(self) -> bool:
        """Whether the train alone brings it: the station neither holds it nor gathers any."""
        here = max(self.amount, self.most, self.average, self.last)
        return self.by_train > 0 and here < SHOWN_AMOUNT

    @property
    def tagged(self) -> bool:
        """Whether its card has a tag saying how much of it the train brings on top."""
        return self.by_train > 0 and not self.only_by_train

    @property
    def full(self) -> bool:
        """Whether the station holds all it can of it."""
        return 0 < self.room <= self.amount + SHOWN_AMOUNT

    @property
    def share(self) -> float:
        """How high the bar of what there is now fills: by how much the station holds of the most
        it can, or for a need by how much of the most wanted was met."""
        return self._height(self.amount, self.room or self.most)

    @property
    def lately(self) -> float:
        """How high the bar of last month fills."""
        return self._height(self.last, self.most)

    @property
    def usual(self) -> float:
        """At what height of that bar the average stands."""
        return self._height(self.average, self.most)

    def _height(self, amount: float, most: float) -> float:
        if most <= 0:
            return 1.0 if amount > 0 else 0.0
        share = min(max(amount / most, 0.0), 1.0)
        return 1.0 - share if self.met else share


def supply_flows(goods: StationGoods, made: Mapping[Good, tuple[float, float]]) -> list[Flow]:
    """Each good a station holds, trains brought it or it gathered it, or the buildings around give
    it: how much of it the station holds now, how much they gave it as last month ended and a month
    on average over the last QUARTER months, and the most they could make of it a month; the most
    held first."""
    month, average = goods.came(1), goods.came(QUARTER)
    held = {**goods.freight(), **goods.waiting()}
    flows = []
    for good in held.keys() | month.keys() | average.keys() | made.keys():
        came, usual = month.get(good, 0.0), average.get(good, 0.0)
        most = max(made.get(good, (0.0, 0.0))[1], came, usual)
        if max(held.get(good, 0.0), most) >= SHOWN_AMOUNT:
            flows.append(
                Flow(
                    good,
                    goods.held(good),
                    most,
                    goods.car(good),
                    usual,
                    last=came,
                    room=goods.limit(good),
                )
            )
    return sorted(flows, key=lambda flow: (-flow.amount, -flow.average, -flow.most, flow.key.value))


def demand_flows(goods: StationGoods, demand: StationDemand) -> list[Flow]:
    """Each need the buildings around still take this month, and were still short of as last month
    ended and on average over the last QUARTER months, of what they want of the station a month; the
    most this month first. One not counted yet was short of all of it."""
    flows = []
    for need, most in demand.capacity.items():
        if most >= SHOWN_AMOUNT:
            car = goods.car(Good(need.value)) if need.value in GOOD_NAMES else 0.0
            usual = demand.usually_short(need)
            last = demand.short(need, 1) if need in demand.last_month else most
            top = max(most, usual, last)
            left = demand.record(need).left
            flows.append(Flow(need, left, top, car, usual, last=last, met=True))
    return sorted(flows, key=lambda flow: (-flow.amount, -flow.average, -flow.most, flow.key.value))


GOOD_NAMES = frozenset(good.value for good in Good)


def with_travellers(
    made: Mapping[Good, tuple[float, float]], demand: StationDemand
) -> dict[Good, tuple[float, float]]:
    """What the buildings a station gathers from made of each good and could make, with the
    passengers and mail the buildings around it send a month: at a station whose first month
    hasn't ended, as many as it was found to want of them when it was built."""
    sending = demand.fresh or {
        need: sent for need, sent in demand.capacity.items() if need in TRAVELLER_NEEDS
    }
    return {**made, **{Good(need.value): (sent, sent) for need, sent in sending.items()}}


# The category whose small icon the mouse is on, of the card drawn last.
_pointed: list[Need | None] = [None]
CATEGORY_TIP_WIDTH = 300.0


def category_tip() -> bool:
    """What the category is whose small icon the mouse is on, on the card just drawn, and what is in
    it, for its tooltip to say instead of the good; returns whether it is on one."""
    need = _pointed[0]
    if need is None:
        return False
    imgui.text(need.value.capitalize())
    imgui.push_text_wrap_pos(CATEGORY_TIP_WIDTH)
    imgui.text_disabled(", ".join(sorted(good.value for good in FITS[need])))
    imgui.pop_text_wrap_pos()
    return True


def supply_tip(flow: Flow) -> None:
    """How much of a good the station holds now, and how much of it comes and could come."""
    imgui.text(flow.key.value.capitalize())
    _held_lines(flow)
    _made_lines(flow)
    _car_line(flow)


def stock_tip(flow: Flow) -> None:
    """How much of a good the station holds now."""
    imgui.text(flow.key.value.capitalize())
    _held_lines(flow)
    _car_line(flow)


def made_tip(flow: Flow) -> None:
    """How much of a good the buildings around give the station and could."""
    imgui.text(flow.key.value.capitalize())
    _made_lines(flow)


def _held_lines(flow: Flow) -> None:
    cars = full_cars(flow.amount, flow.car)
    imgui.text_disabled(
        f"{flow.amount:,.0f} of {flow.room:,.0f} at the station now"
        f"  \u00b7  {cars} full {plural('car', cars)}"
    )
    if flow.full:
        imgui.text_disabled("All it can hold: more storage lets it gather more")


def _made_lines(flow: Flow) -> None:
    if flow.most < SHOWN_AMOUNT:
        imgui.text_disabled("No building around makes it")
        return
    imgui.text_disabled(f"{flow.last:,.0f} came last month")
    imgui.text_disabled(f"{flow.average:,.0f} a month on average over the last {QUARTER} months")
    imgui.text_disabled(f"The buildings around could make {flow.most:,.0f} a month")


def _car_line(flow: Flow) -> None:
    if flow.car:
        imgui.text_disabled(f"A car carries {amount_of(Good(flow.key.value), flow.car)}")


def demand_tip(pay: Pay) -> Callable[[Flow], None]:
    """What a need's card says on hover, where a unit of each good earns this much."""
    return lambda flow: _demand_lines(flow, pay)


def _demand_lines(flow: Flow, pay: Pay) -> None:
    """What a need is, how much of it is still wanted and what a unit for it earns."""
    need = Need(flow.key.value)
    imgui.text(flow.key.value.capitalize())
    imgui.text_disabled(f"{flow.amount:,.0f} is still wanted this month")
    imgui.text_disabled(f"{flow.last:,.0f} was still wanted as last month ended")
    imgui.text_disabled(
        f"{flow.average:,.0f} as a month ended, on average over the last {QUARTER} months"
    )
    imgui.text_disabled(f"They want up to {flow.most:,.0f} a month of the station")
    for line in demand_lines(need, pay):
        imgui.text_disabled(line)


@lru_cache(4096)
def short_amount(amount: float) -> str:
    """An amount short enough for a small chip: whole, to a tenth below one, and in thousands
    from a thousand."""
    if amount >= 9_999.5:
        return f"{amount / 1000:,.0f}k"
    if amount >= 999.5:
        return f"{amount / 1000:.1f}".removesuffix(".0") + "k"
    return kit.bar_amount(amount)


def text_width(text: str, size: float) -> float:
    """How wide a text is in letters this big."""
    return imgui.calc_text_size(text).x * size / imgui.get_font_size()


# The gap between the two bars of a card of supply or demand, the words its numbers get while it
# stands unfolded, from the bottom up, the size of their letters and the room round them.
BARS_GAP = 2.0
CARD_WIDTH = sum(LEAST_HALVES) + BARS_GAP
LABELS = ("last", "avg", "max")
LABEL_FONT = 11.5
LABEL_GAP = 6.0
# The gap between how many full cars its amount makes and the wagon after it, shown there too, and
# the widest such number there is room for on a line of cards.
WAGON_GAP = 3.0
MOST_CARS = "00"
# How many seconds the cursor rests on such a card before it unfolds, how long it takes to, and how
# long a break makes it start over.
REST_SECONDS = 2.0
UNFOLD_SECONDS = 0.2
REST_BREAK = 0.5
# The size of the train on the card of a good only the train brings, and of the letters on the tag
# saying how much it brings of one the station has too.
TRAIN_ICON = 19.0
TAG_FONT = 10.0
TAG_HEIGHT = TAG_FONT + 3.0
# How much further than usual from what stands over it a row of cards with such a tag begins.
TAG_ROOM = 6.0


@dataclass
class Rest:
    """How long the cursor has rested on one card."""

    on: int | None = None
    since: float = 0.0
    seen: float = 0.0

    def see(self, card: int, hovered: bool, now: float) -> None:
        """Counts whether the cursor is on a card now."""
        if hovered:
            if card != self.on or now - self.seen > REST_BREAK:
                self.on, self.since = card, now
            self.seen = now
        elif card == self.on:
            self.on = None

    def unfolded(self, card: int, now: float) -> float:
        """How far a card has unfolded, from 0 to 1: none until the cursor rested on it long
        enough."""
        if card != self.on:
            return 0.0
        return min(max((now - self.since - REST_SECONDS) / UNFOLD_SECONDS, 0.0), 1.0)


_rest = Rest()


def labels_room() -> float:
    """How much wider the right half of a card is unfolded, for the words by its numbers."""
    return max(text_width(text, LABEL_FONT) for text in LABELS) + LABEL_GAP


def cars_room(cars: str) -> float:
    """How much wider the left half of a card is unfolded, for how many full cars it makes."""
    return text_width(cars, SIDE_FONT) + WAGON_GAP + CARD_WAGON + CARD_INSET


def unfold_room(flow: Flow | None = None) -> float:
    """How much wider a card of supply or demand is unfolded: that of `flow`, or the most of any,
    which those drawing a line of them keep free at its end."""
    if flow is None:
        return labels_room() + cars_room(MOST_CARS)
    return labels_room() + (cars_room(_cars(flow)) if flow.car else 0.0)


def _cars(flow: Flow) -> str:
    return str(full_cars(flow.amount, flow.car))


def fill_height(share: float, tall: float = CARD_HEIGHT) -> float:
    """How high a half `tall` is filled to a `share` of it: none at nothing, and at least
    LEAST_FILL."""
    return max(LEAST_FILL, tall * share) if share > 0 else 0.0


def _bar_widths(flow: Flow) -> tuple[float, float]:
    """How wide the two bars of a card are while folded: what there is now, and last month."""
    shown = flow.by_train if flow.only_by_train else flow.amount
    return _widths(shown, flow.most, flow.average, flow.last, imgui.get_font_size())


@lru_cache(4096)
def _widths(
    shown: float, most: float, average: float, last: float, letters: float
) -> tuple[float, float]:
    """_bar_widths for these numbers in `letters` this big, kept as the cards of a list, over a
    hundred of them, ask for it several times each on every frame."""
    with bold():
        amount = text_width(short_amount(shown), letters * MONTH_SCALE)
    beside = max(text_width(short_amount(number), SIDE_FONT) for number in (most, average, last))
    now, month = LEAST_HALVES
    return max(now, amount + 2 * CARD_INSET), max(month, beside + 2 * CARD_INSET + 4)


def _draw_halves(
    low: tuple[float, float], high: tuple[float, float], now: float, shade: Rgba, top: float
) -> None:
    """The two halves of a card from `top` down in one shade, the left one `now` wide, parted by a
    gap and rounded off at the card's corners only."""
    draw = imgui.get_window_draw_list()
    for left, right in ((low[0], low[0] + now), (low[0] + now + BARS_GAP, high[0])):
        draw.push_clip_rect((left, top), (right, high[1]), True)
        draw.add_rect_filled(low, high, color_u32(shade), 7.0)
        draw.pop_clip_rect()


def _draw_head(
    corner: imgui.ImVec2, now: float, start: float, month: float, filled: tuple[float, float]
) -> None:
    """A good's card's head: a warehouse at the top of the half `now` wide saying what the station
    holds, and works at that of the one `month` wide from `start` on the screen saying what comes
    to it, each white as far as its half is `filled` from that height on the screen down."""
    draw, font = imgui.get_window_draw_list(), imgui.get_font()
    top, foot = corner.y + HEAD_INSET, corner.y + HEAD_HEIGHT + HEAD_INSET
    works = fa.ICON_FA_INDUSTRY
    house = (corner.x + (now - HEAD_ICON) / 2, top)
    chimney = (start + (month - text_width(works, HEAD_ICON)) / 2, top)
    for shade, warehouse, work in (
        (HEAD_TINT, (corner.y, filled[0]), (corner.y, filled[1])),
        (BONE, (filled[0], foot), (filled[1], foot)),
    ):
        tint = color_u32(shade)
        draw.push_clip_rect((corner.x, warehouse[0]), (start, warehouse[1]), True)
        draw_glyph(draw, Glyph.WAREHOUSE, house, HEAD_ICON, tint)
        draw.pop_clip_rect()
        draw.push_clip_rect((start, work[0]), (start + month, work[1]), True)
        draw.add_text(font, HEAD_ICON, chimney, tint, works)
        draw.pop_clip_rect()


def _draw_bars(
    flow: Flow, fill: Rgba, corner: imgui.ImVec2, unfolded: float, outline: Rgba | None
) -> None:
    """Supply or demand as two bars side by side, in an `outline` if given, as tall as the card with
    a good's head (_draw_head) over them. The left one, under the icon, is now: of a good what the station holds of the
    most it can, grey, cherry once that is all, and of a need what was met this month. The right
    one is last month, in `fill`: what came of the most that could, or what was met, with little
    triangles at the height of the average. Beside it from the top stand the most, the average and
    last month's number, each with its word as far as the card has `unfolded`, and by now how many
    full cars it makes."""
    draw = imgui.get_window_draw_list()
    now, month = _bar_widths(flow)
    month += unfolded * labels_room()
    wide = now + (unfolded * cars_room(_cars(flow)) if flow.car else 0.0)
    start = corner.x + wide + BARS_GAP
    low, top = (corner.x, corner.y), corner.y + flow.head
    bottom, tall = top + CARD_HEIGHT, flow.head + CARD_HEIGHT
    high = (start + month, bottom)
    _draw_halves(low, high, wide, BEIGE, corner.y)
    present = fill if flow.met else CHERRY if flow.full else STOCK_FILL
    held, came = (bottom - fill_height(share, tall) for share in (flow.share, flow.lately))
    for left, right, level, colour in (
        (corner.x, corner.x + wide, held, present),
        (start, high[0], came, fill),
    ):
        tint = color_u32((*colour[:3], colour[3] * FILL_ALPHA))
        draw.push_clip_rect((left, level), (right, bottom), True)
        draw.add_rect_filled(low, high, tint, 7.0)
        draw.pop_clip_rect()
    if flow.head:
        _draw_head(corner, now, start, month, (held, came))
    level = bottom - tall * flow.usual
    for edge, inward in ((start, 1), (high[0], -1)):
        draw.add_triangle_filled(
            (edge, level - MARK_SIZE),
            (edge, level + MARK_SIZE),
            (edge + inward * MARK_SIZE * 1.3, level),
            color_u32(AVERAGE_MARK),
        )
    _draw_amount(flow, flow.amount, (corner.x, top), now, INK)
    font, big = imgui.get_font(), imgui.get_font_size() * MONTH_SCALE
    last, first = bottom - big - 3 + (big - SIDE_FONT) * 0.8, top + CARD_INSET - 1
    for label, number, colour, line in (
        (LABELS[0], flow.last, INK, last),
        (LABELS[1], flow.average, (*INK[:3], 0.6), (last + first) / 2),
        (LABELS[2], flow.most, BRONZE_DARK, first),
    ):
        text = short_amount(number)
        at = (high[0] - CARD_INSET - text_width(text, SIDE_FONT), line)
        draw.add_text(font, SIDE_FONT, at, color_u32(colour), text)
        if unfolded > 0:
            at = (start + CARD_INSET + 4, line + SIDE_FONT - LABEL_FONT)
            shade = color_u32((*INK[:3], 0.7 * unfolded))
            draw.add_text(font, LABEL_FONT, at, shade, label)
    if unfolded > 0 and flow.car:
        shade = (*INK[:3], 0.7 * unfolded)
        right = start - BARS_GAP - CARD_INSET
        draw.push_clip_rect((corner.x + now - CARD_INSET, corner.y), (start, bottom), True)
        draw_wagon(draw, (right - CARD_WAGON, last + 2), CARD_WAGON)
        at = (right - CARD_WAGON - WAGON_GAP - text_width(_cars(flow), SIDE_FONT), last)
        draw.add_text(font, SIDE_FONT, at, color_u32(shade), _cars(flow))
        draw.pop_clip_rect()
    if outline is not None:
        draw.add_rect(low, high, color_u32(outline), 7.0, 2.5)


def _draw_amount(
    flow: Flow, amount: float, low: tuple[float, float], width: float, colour: Rgba
) -> None:
    """A good's or need's icon with an amount of it, big and bold, under its middle, in a card's
    half `width` wide."""
    draw = imgui.get_window_draw_list()
    corner = (low[0] + (width - CARD_ICON) / 2, low[1] + CARD_ICON_TOP)
    _pointed[0] = draw_badged_icon(draw, flow.key, corner, CARD_ICON)
    big, text = imgui.get_font_size() * MONTH_SCALE, short_amount(amount)
    with bold():
        wide = text_width(text, big)
    corner = (low[0] + (width - wide) / 2, low[1] + CARD_HEIGHT - big - 3)
    draw.add_text(bold_font(), big, corner, color_u32(colour), text)


def _draw_filled(low: tuple[float, float], width: float, share: float, fill: Rgba) -> None:
    """A tile `width` wide, filled in a colour to a `share` of its height."""
    draw = imgui.get_window_draw_list()
    high = (low[0] + width, low[1] + CARD_HEIGHT)
    draw.add_rect_filled(low, high, color_u32(BEIGE), 7.0)
    draw.push_clip_rect((low[0], high[1] - fill_height(share)), high, True)
    draw.add_rect_filled(low, high, color_u32((*fill[:3], fill[3] * FILL_ALPHA)), 7.0)
    draw.pop_clip_rect()


def draw_tile(
    flow: Flow,
    amount: float,
    share: float,
    fill: Rgba,
    low: tuple[float, float],
    width: float,
    colour: Rgba = INK,
) -> None:
    """A good or need as one half of its card on its own, `width` wide: an amount of it in a
    `colour` under its icon, filled to a `share` of its height."""
    _draw_filled(low, width, share, fill)
    _draw_amount(flow, amount, low, width, colour)


def draw_stock(flow: Flow, low: tuple[float, float], width: float) -> None:
    """What the station holds of a good as a tile on its own, filling as it nears the most it can
    hold, cherry once it does: how much under the good's icon, and beside them that most in bronze
    over how many full cars there are, by a wagon."""
    _draw_filled(low, width, flow.share, CHERRY if flow.full else STOCK_FILL)
    with bold():
        big = text_width(short_amount(flow.amount), imgui.get_font_size() * MONTH_SCALE)
    _draw_amount(flow, flow.amount, low, max(LEAST_HALVES[0], big + 2 * CARD_INSET), INK)
    draw, font, right = imgui.get_window_draw_list(), imgui.get_font(), low[0] + width - CARD_INSET
    most = short_amount(flow.room)
    at = (right - text_width(most, SIDE_FONT), low[1] + CARD_INSET - 1)
    draw.add_text(font, SIDE_FONT, at, color_u32(BRONZE_DARK), most)
    line = low[1] + CARD_HEIGHT - CARD_INSET - SIDE_FONT
    draw_wagon(draw, (right - CARD_WAGON, line + 2), CARD_WAGON)
    cars = f"{full_cars(flow.amount, flow.car)}"
    at = (right - CARD_WAGON - 3 - text_width(cars, SIDE_FONT), line)
    draw.add_text(font, SIDE_FONT, at, color_u32(MUTED), cars)


def place_tip(gap: float = 8.0) -> None:
    """Puts the next tooltip under the card just drawn, or over it in the lower half of the screen,
    so that the card and those beside it show whole."""
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    under = low.y < imgui.get_io().display_size.y / 2
    y = high.y + gap if under else low.y - 8.0
    imgui.set_next_window_pos((low.x, y), imgui.Cond_.always.value, (0.0, 0.0 if under else 1.0))


def flow_size(flow: Flow) -> tuple[float, float]:
    """How wide, while folded, and tall a good or need is at a glance."""
    return sum(_bar_widths(flow)) + BARS_GAP, flow.head + CARD_HEIGHT


def draw_flow(
    flow: Flow,
    fill: Rgba,
    hover: Callable[[], None] | None = None,
    button: str | None = None,
    outline: Rgba | None = None,
) -> bool:
    """A good or need at a glance as a card of two bars (_draw_bars), in an `outline` if given,
    which widen to show a word beside each number once the cursor has rested on them, with a tag
    for what the train itself brings (_draw_train_tag), or with a train in their place for what
    only the train brings (_draw_by_train). `hover` fills its tooltip. With `button`, its ID, it
    can be clicked and dragged; returns whether it was clicked."""
    width, height = flow_size(flow)
    low = imgui.get_cursor_screen_pos()
    bars = not flow.only_by_train
    now = imgui.get_time()
    card = imgui.get_id(f"{'demand' if flow.met else 'supply'} {flow.key.value}")
    unfolded = _rest.unfolded(card, now) if bars else 0.0
    size = (width + unfolded * unfold_room(flow) if unfolded else width, height)
    clicked = False
    if button is None:
        imgui.dummy(size)
    else:
        clicked = imgui.invisible_button(button, size)
    hovered = imgui.is_item_hovered()
    if bars:
        _rest.see(card, hovered, now)
        _draw_bars(flow, fill, low, unfolded, outline)
        if flow.tagged:
            _draw_train_tag(flow, low)
    else:
        _draw_by_train(flow, low, outline)
    if hover is not None and hovered:
        if bars:
            place_tip()
        imgui.begin_tooltip()
        if not category_tip():
            hover()
        imgui.end_tooltip()
    return clicked


def _draw_by_train(flow: Flow, corner: imgui.ImVec2, outline: Rgba | None) -> None:
    """A good to load that only the train brings, as a card of two halves: up to how much of it
    under its icon, and a train."""
    draw = imgui.get_window_draw_list()
    now, month = _bar_widths(flow)
    tall = flow.head + CARD_HEIGHT
    low, high = (corner.x, corner.y), (corner.x + now + BARS_GAP + month, corner.y + tall)
    _draw_halves(low, high, now, BEIGE, corner.y)
    _draw_amount(flow, flow.by_train, (corner.x, corner.y + flow.head), now, INK)
    train = fa.ICON_FA_TRAIN
    middle = corner.x + now + BARS_GAP + (month - text_width(train, TRAIN_ICON)) / 2
    at = (middle, corner.y + (tall - TRAIN_ICON) / 2)
    draw.add_text(imgui.get_font(), TRAIN_ICON, at, color_u32(GUNMETAL), train)
    if outline is not None:
        draw.add_rect(low, high, color_u32(outline), 7.0, 2.5)


def _draw_train_tag(flow: Flow, low: imgui.ImVec2) -> None:
    """A dark tag on a card's top edge, clear of its head, saying how much of the good the train
    brings on top."""
    draw = imgui.get_window_draw_list()
    text = f"{fa.ICON_FA_TRAIN} +{short_amount(flow.by_train)}"
    wide = text_width(text, TAG_FONT) + 8.0
    corner = (low.x - 3.0, low.y + HEAD_INSET - TAG_HEIGHT)
    far = (corner[0] + wide, corner[1] + TAG_HEIGHT)
    draw.add_rect_filled(corner, far, color_u32(GUNMETAL), 4.0)
    inside = (corner[0] + 4.0, corner[1] + 1.5)
    draw.add_text(imgui.get_font(), TAG_FONT, inside, color_u32(BONE), text)


# The room between two goods or needs on a line, and between two lines of them.
FLOW_GAP = 18.0
LINE_GAP = 6.0


def draw_flows(
    flows: list[Flow],
    fill: Rgba,
    hover: Callable[[Flow], None],
    empty: str,
    gap: float = FLOW_GAP,
) -> None:
    """Goods or needs at a glance, as many to a line as fit with one of them unfolded, the next ones
    on the lines after."""
    if not flows:
        imgui.text_disabled(empty)
        return
    left = imgui.get_cursor_pos_x()
    room = imgui.get_content_region_avail().x - unfold_room()
    used = 0.0
    for number, flow in enumerate(flows):
        width = flow_size(flow)[0]
        if number and used + gap + width <= room:
            imgui.same_line(0, gap)
            used += gap + width
        else:
            if number:
                imgui.set_cursor_pos((left, imgui.get_cursor_pos_y() + LINE_GAP))
            used = width
        draw_flow(flow, fill, lambda flow=flow: hover(flow))
