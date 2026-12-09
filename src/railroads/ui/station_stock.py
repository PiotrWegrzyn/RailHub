"""What a station holds, gathers and hands out as rows of goods, the filters cutting them down by
stock, supply, demand, category and a search, and a good held drawn at a glance as the full cars
of it the station holds."""

from collections.abc import Mapping
from dataclasses import dataclass, replace

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.demand import StationDemand
from railroads.sim.goods import COMMON_GOODS, FITS, FOODS, TRAVELLERS, Good, Need
from railroads.sim.station_goods import StationGoods
from railroads.sim.trains import amount_of
from railroads.ui import kit
from railroads.ui.palette import BEIGE, BRONZE, CHERRY, INK
from railroads.ui.theme import color_u32, draw_good_icon, draw_wagon, tip, wagon_width
from railroads.words import plural

# The least of a good the station holds for it to show.
SHOWN_AMOUNT = 0.5
# A good held at a glance: the pad under its icon, the icon, the size of the letters on the wagon
# at the pad's corner, how far the wagon reaches past the pad, how see-through the pad's filling is
# and how far apart two stand.
TOKEN_PAD = 30.0
TOKEN_ICON = 22.0
BADGE_FONT = 11.0
BADGE_OUT = 8.0
FILL_ALPHA = 0.55
TOKEN_GAP = 8.0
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


def car_text(car: float) -> str:
    """What a car carries, short enough for the side of a small wagon."""
    return f"{car:,.0f}" if car >= 9.5 else f"{car:.2g}"


def token_size(row: GoodsRow) -> tuple[float, float]:
    """How wide and tall a good held is at a glance."""
    width = max(TOKEN_PAD + BADGE_OUT, TOKEN_PAD - 2 + wagon_width(car_text(row.car), BADGE_FONT))
    return width, TOKEN_PAD + imgui.get_text_line_height() + 1


def draw_stock_token(row: GoodsRow) -> None:
    """A good the station holds at a glance: its icon on a pad filling from the bottom by how much
    of its room it holds, cherry once it holds all it can, a wagon at the pad's corner with what a
    car of it carries, and under them how many full cars of it there are; its name and amounts on
    hover."""
    width, height = token_size(row)
    low = imgui.get_cursor_screen_pos()
    imgui.dummy((width, height))
    draw = imgui.get_window_draw_list()
    pad = TOKEN_PAD
    full = row.held >= row.limit - SHOWN_AMOUNT
    draw.add_rect_filled(low, (low.x + pad, low.y + pad), color_u32(BEIGE), 5.0)
    top = low.y + pad * (1 - min(row.fullness, 1.0))
    fill = (*(CHERRY if full else BRONZE)[:3], FILL_ALPHA)
    draw.add_rect_filled((low.x, top), (low.x + pad, low.y + pad), color_u32(fill), 5.0)
    corner = (low.x + (pad - TOKEN_ICON) / 2, low.y + 2)
    draw_good_icon(draw, row.key, corner, TOKEN_ICON)
    label = car_text(row.car)
    badge = wagon_width(label, BADGE_FONT)
    draw_wagon(draw, (low.x + pad + BADGE_OUT - badge, low.y + pad - 13), badge, label, BADGE_FONT)
    cars = full_cars(row.held, row.car)
    text = imgui.calc_text_size(f"{cars}")
    draw.add_text((low.x + (pad - text.x) / 2, low.y + pad + 1), color_u32(INK), f"{cars}")
    if imgui.is_item_hovered():
        imgui.begin_tooltip()
        imgui.text(row.key.value.capitalize())
        imgui.text_disabled(
            f"{row.held:,.0f} of {row.limit:,.0f}  \u00b7  {cars} full {plural('car', cars)}"
        )
        imgui.text_disabled(f"A car carries {amount_of(row.key_good, row.car)}")
        if full:
            imgui.text_disabled("All it can hold: more storage lets it gather more")
        imgui.end_tooltip()
