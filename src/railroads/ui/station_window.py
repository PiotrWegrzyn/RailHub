"""The station window, opened by right clicking a station: its level and reach, what it holds
and wants, what it reaches, as placing it shows (railroads.ui.station_preview), the trains that
call there, buttons to raise its level or add storage, and the facilities beside it with what
each costs a month and buttons to put up the others."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.demand import StationDemand
from railroads.sim.facilities import (
    BY_SHED,
    DELIVERED_SHARE,
    PAYS_MORE,
    PLACED,
    SAND_TOWER_PICKUP,
    SHED_LEVELS,
    SHED_STALLS,
    WAREHOUSE_ROOM,
    Facility,
    shed_stalls,
)
from railroads.sim.facilities import LEVEL as FACILITY_LEVEL
from railroads.sim.facilities import REACH as FACILITY_REACH
from railroads.sim.facilities import USES as FACILITY_USES
from railroads.sim.finance import STATION_PRICE
from railroads.sim.goods import TRAVELLERS, Good, Need
from railroads.sim.grids import Cell
from railroads.sim.railway import MAX_LEVEL, PLATFORM_REACH, REACH_LEVEL, Railway
from railroads.sim.station_goods import STORAGE_STEP, WAITING_STEP, StationGoods
from railroads.sim.station_trade import StationPreview
from railroads.sim.trains import amount_of
from railroads.ui.build_menu import COLLECTION_RING, FOCUS_FILL
from railroads.ui.demand_view import demand_tooltip, draw_demand_line
from railroads.ui.ornate import (
    above_footer,
    begin_ornate,
    end_ornate,
    hover_card,
    keep_in_front,
    section,
)
from railroads.ui.station_preview import preview_lines
from railroads.ui.stations_window import SHOWN_AMOUNT, look_at_button
from railroads.ui.theme import (
    BRASS,
    BRASS_DARK,
    FRAME,
    GONE,
    LIST_TABLE_FLAGS,
    SIDE_WINDOW_POS,
    TEXT,
    TEXT_DIM,
    Rgba,
    colored,
    good_icon,
    goods_inline,
    legend,
    main_button,
    more_tip,
    rgba_u32,
    tip,
    town_tint,
)
from railroads.words import dollars, plural

WINDOW_WIDTH = 560.0
UNJOINED = "Not joined by track to another station: it gathers and hands out nothing"
# Where a line goes on after the icon heading it.
LABEL_WIDTH = 30.0


# The goods table's columns: their heads and widths, the name's stretching over what is left.
GOODS_COLUMNS = (
    ("Good", 1.0),
    ("Stockpile", 104.0),
    ("Supply", 104.0),
    ("Demand", 104.0),
)
NAME, STOCKPILE, SUPPLY, DEMAND = range(len(GOODS_COLUMNS))
# How many rows of goods the table shows before it scrolls.
GOODS_ROWS = 10
GOODS_TIPS = (
    "",
    (
        "What it holds now, of the most it can: freight trains brought or it gathered, "
        "passengers and mail waiting for a train"
    ),
    (
        "What the buildings it gathers from made of it last month, of the most they could make: "
        "what the buildings around them don't take it gathers to send on"
    ),
    (
        "What the buildings it hands out to took of it this month, of what they want a month: "
        "what they were left short of after what is made around them, and the passengers and "
        "mail they send. Each unit they take earns its freight"
    ),
)
# The fill of the stockpile's bars, the supply's, blue as the ring it gathers from, and the
# demand's, how far inside its row a bar is drawn and how far in from a bar's ends its amounts stand.
HELD_FILL = (0.42, 0.44, 0.47, 1.0)
MADE_FILL = (0.3, 0.42, 0.62, 1.0)
MET_FILL = BRASS_DARK
BAR_INSET = 3.0
BAR_PAD = 7.0


@dataclass
class StationWindow:
    # The station shown, if the window is open.
    station: Cell | None = None
    # The column the goods table is sorted by and whether from the top down.
    sorted_by: int = DEMAND
    descending: bool = True
    # What the buildings around the station shown made last month and could make, kept with the
    # station and the month's trade it was worked out for.
    _made: dict[Good, tuple[float, float]] = field(default_factory=dict)
    _made_for: tuple[Cell, object] | None = None

    def draw(
        self,
        railway: Railway,
        look_at: Callable[[Cell], None],
        upgraded: Callable[[Cell], None],
        move: Callable[[Cell], None] = lambda _: None,
        preview: Callable[[Cell], StationPreview] | None = None,
        add_platform: Callable[[Cell], None] = lambda _: None,
        add_facility: Callable[[Cell, Facility], None] = lambda _, __: None,
        rebuilt: Callable[[set[Cell]], None] = lambda _: None,
    ) -> None:
        """`preview` says what a station reaches (StationTrade.preview);
        `add_platform` lets the player choose where a platform goes, which raising a station to
        a level that allows one does at once, `add_facility` where a facility goes, and `rebuilt`
        redraws the cells where what is built changed, as raising an engine shed does. Its
        buttons raising, enlarging and moving the station stay in view at its foot."""
        station = self.station
        if station is None:
            return
        if station not in railway.stations():
            self.station = None
            return
        imgui.set_next_window_pos(SIDE_WINDOW_POS, imgui.Cond_.first_use_ever.value)
        imgui.set_next_window_size_constraints((WINDOW_WIDTH, 0), (WINDOW_WIDTH, 2000))
        name = railway.name_of(station)
        flags = imgui.WindowFlags_.always_auto_resize.value
        expanded, still_open = begin_ornate(f"{fa.ICON_FA_BUILDING}  {name}###station", flags)
        keep_in_front()
        if expanded:

            def raised(cell: Cell) -> None:
                upgraded(cell)
                if railway.platforms_left(cell):
                    add_platform(cell)

            with above_footer("##station body", _footer_height(railway, station)):
                self._draw_body(railway, station, look_at)
                self._draw_goods(railway, station)
                if preview is not None:
                    _draw_reached(preview(station))
                _draw_facilities(railway, station, add_facility, rebuilt)
            _draw_footer(railway, station, raised, move, add_platform)
        end_ornate()
        if not still_open:
            self.station = None

    @staticmethod
    def _draw_body(railway: Railway, station: Cell, look_at: Callable[[Cell], None]) -> None:
        """The station's level and reach, any warning, its town and the trains calling."""
        level = railway.level(station)
        delivery, collection = railway.reach(station)
        imgui.align_text_to_frame_padding()
        colored(BRASS, f"Level {level}/{MAX_LEVEL}")
        for rgba, cells, line, does in (
            (COLLECTION_RING, collection, True, "Takes goods from buildings"),
            (FOCUS_FILL, delivery, False, "Gives goods to buildings"),
        ):
            imgui.same_line(0, 16)
            imgui.begin_group()
            legend([(rgba, f"{cells} {plural('cell', cells)}", line)])
            imgui.end_group()
            tip(f"{does} within {cells} {plural('cell', cells)}")
        imgui.same_line(0, 16)
        look_at_button(station, look_at)
        if warning := station_warning(railway, station):
            imgui.push_text_wrap_pos(0.0)
            colored(GONE, f"{fa.ICON_FA_EXCLAMATION_TRIANGLE}  {warning}")
            imgui.pop_text_wrap_pos()
        _draw_town(railway, station)
        titles = railway.titles()
        calling = [
            titles[train.name]
            for train in railway.trains
            if any(s.cell == station for s in train.stops)
        ]
        _label(fa.ICON_FA_TRAIN, "Trains calling here")
        imgui.push_text_wrap_pos(0.0)
        imgui.text(", ".join(calling) if calling else "none yet")
        imgui.pop_text_wrap_pos()

    def _draw_goods(self, railway: Railway, station: Cell) -> None:
        """The goods table: a row for each good the station holds and each need the buildings
        around have, with a bar for how much it holds of the most it can and one for how much they
        took this month of what they want a month; a click on a column's head sorts by it, by
        what they still want at first."""
        section("Goods")
        goods = railway.station_goods(station)
        rows = goods_rows(
            goods, railway.station_demand(station), self._made_around(railway, station)
        )
        if not rows:
            imgui.text_disabled("Nothing is held or wanted around it.")
            return
        flags = (
            LIST_TABLE_FLAGS
            | imgui.TableFlags_.sortable.value
            | imgui.TableFlags_.borders_outer_h.value
        )
        pitch = imgui.get_frame_height() + 2 * imgui.get_style().cell_padding.y
        header = imgui.get_text_line_height() + 2 * imgui.get_style().cell_padding.y
        height = header + min(len(rows), GOODS_ROWS) * pitch + 2
        if not imgui.begin_table("goods", len(GOODS_COLUMNS), flags, (0.0, height)):
            return
        imgui.table_setup_scroll_freeze(0, 1)
        for number, (title, width) in enumerate(GOODS_COLUMNS):
            own = (
                imgui.TableColumnFlags_.width_stretch.value
                if number == NAME
                else imgui.TableColumnFlags_.width_fixed.value
                | imgui.TableColumnFlags_.prefer_sort_descending.value
            )
            if number == DEMAND:
                own |= imgui.TableColumnFlags_.default_sort.value
            imgui.table_setup_column(title, own, width)
        _goods_headers(goods)
        specs = imgui.table_get_sort_specs()
        if specs is not None and specs.specs_count:
            spec = specs.get_specs(0)
            self.sorted_by = spec.column_index
            self.descending = spec.get_sort_direction() == imgui.SortDirection.descending
        demand = railway.station_demand(station)
        for row in sort_goods(rows, self.sorted_by, self.descending):
            _goods_row(row, demand)
        imgui.end_table()

    def _made_around(self, railway: Railway, station: Cell) -> dict[Good, tuple[float, float]]:
        """What the buildings a station gathers from made last month and could make, worked out
        once a month (StationTrade.made_around)."""
        trade = railway.station_trade
        if trade is None:
            return {}
        if (
            self._made_for is None
            or self._made_for[0] != station
            or self._made_for[1] is not trade.last_trade
        ):
            self._made = trade.made_around(station)
            self._made_for = (station, trade.last_trade)
        return self._made


@dataclass(frozen=True)
class GoodsRow:
    """A good in the goods table, or a need the buildings around have, such as food, which any
    good of its kind meets: how much the station holds of it and the most it can, how much the
    buildings it gathers from made of it last month and could make, and how much the buildings
    it hands out to took of it this month and want a month."""

    key: Good | Need
    held: float = 0.0
    limit: float = 0.0
    made: float = 0.0
    could_make: float = 0.0
    met: float = 0.0
    wanted: float = 0.0

    @property
    def left(self) -> float:
        """How much more of it the buildings around take this month."""
        return max(0.0, self.wanted - self.met)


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
            limit = goods.waiting_limit if good in TRAVELLERS else goods.limit
            key = key_of(good)
            rows[key] = GoodsRow(key, held=amount, limit=limit)
    for good, (amount, most) in made.items():
        if most >= SHOWN_AMOUNT:
            key = key_of(good)
            rows[key] = replace(rows.get(key, GoodsRow(key)), made=amount, could_make=most)
    for need, capacity in demand.capacity.items():
        if capacity >= SHOWN_AMOUNT:
            record = demand.record(need)
            rows[need] = replace(rows.get(need, GoodsRow(need)), met=record.met, wanted=capacity)
    return list(rows.values())


def sort_goods(rows: list[GoodsRow], column: int, descending: bool) -> list[GoodsRow]:
    """Rows sorted by a column, names alphabetically, the stockpile by what it holds, the supply
    by what was made and the demand by what is still wanted this month; ties by name."""
    by_name = sorted(rows, key=lambda row: row.key.value)
    keys: dict[int, Callable[[GoodsRow], object]] = {
        NAME: lambda row: row.key.value,
        STOCKPILE: lambda row: row.held,
        SUPPLY: lambda row: row.made,
        DEMAND: lambda row: row.left,
    }
    return sorted(by_name, key=keys.get(column, keys[DEMAND]), reverse=descending)


def _goods_headers(goods: StationGoods) -> None:
    """The goods table's heads, each saying what its column counts on hover."""
    imgui.table_next_row(imgui.TableRowFlags_.headers.value)
    for number, (title, _) in enumerate(GOODS_COLUMNS):
        imgui.table_set_column_index(number)
        imgui.table_header(title)
        if GOODS_TIPS[number]:
            extra = ""
            if number == STOCKPILE:
                extra = (
                    f". It holds up to {goods.limit:,.0f} of each good and "
                    f"{goods.waiting_limit:,.0f} passengers and as much mail"
                )
            tip(GOODS_TIPS[number] + extra)


def _goods_row(row: GoodsRow, demand: StationDemand) -> None:
    imgui.table_next_row()
    imgui.table_set_column_index(NAME)
    imgui.align_text_to_frame_padding()
    good_icon(row.key)
    imgui.same_line(0, 6)
    imgui.text(row.key.value)
    imgui.table_set_column_index(STOCKPILE)
    if row.limit:
        _bar(row.held, row.limit, HELD_FILL)
        if row.held >= row.limit - SHOWN_AMOUNT:
            tip("All it can hold: more storage lets it gather more")
    else:
        _none()
    imgui.table_set_column_index(SUPPLY)
    if row.could_make:
        _bar(row.made, row.could_make, MADE_FILL)
    else:
        _none()
    imgui.table_set_column_index(DEMAND)
    if isinstance(row.key, Need) and row.wanted:
        _bar(row.met, row.wanted, MET_FILL)
        if imgui.is_item_hovered():
            demand_tooltip(demand, row.key, demand.record(row.key))
    else:
        _none()


def _bar(now: float, most: float, fill: Rgba) -> None:
    """A bar as wide as its cell, filled for `now` of `most`, with both amounts on it: `now` at
    its start and `most` at its end, dim while the fill doesn't reach it."""
    width = imgui.get_content_region_avail().x
    height = imgui.get_frame_height()
    imgui.dummy((width, height))
    low = imgui.get_item_rect_min()
    top, bottom = low.y + BAR_INSET, low.y + height - BAR_INSET
    right = low.x + width
    rounding = (bottom - top) / 2
    draw = imgui.get_window_draw_list()
    draw.add_rect_filled((low.x, top), (right, bottom), rgba_u32(FRAME), rounding)
    reach = low.x + width * min(max(now / most, 0.0), 1.0) if most > 0 else low.x
    if reach > low.x:
        draw.push_clip_rect((low.x, top), (reach, bottom), True)
        draw.add_rect_filled((low.x, top), (right, bottom), rgba_u32(fill), rounding)
        draw.pop_clip_rect()
    line = low.y + (height - imgui.get_text_line_height()) / 2
    whole = f"{most:,.0f}"
    end = right - BAR_PAD - imgui.calc_text_size(whole).x
    draw.add_text((low.x + BAR_PAD, line), rgba_u32(TEXT), f"{now:,.0f}")
    draw.add_text((end, line), rgba_u32(TEXT if reach > end else TEXT_DIM), whole)


def _none() -> None:
    """A dim dash in the middle of its cell, for nothing held or wanted."""
    room = imgui.get_content_region_avail().x
    imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + (room - imgui.calc_text_size("-").x) / 2)
    imgui.align_text_to_frame_padding()
    imgui.text_disabled("-")


def _draw_reached(preview: StationPreview) -> None:
    """The kinds of buildings the station hands goods out to, folded away at first."""
    lines = preview_lines(preview)
    label = f"Gives to {len(lines)} kinds of buildings###reached"
    if imgui.collapsing_header(label):
        for line in lines:
            imgui.bullet_text(line)
        if not lines:
            imgui.text_disabled("no buildings")


def _footer_height(railway: Railway, station: Cell) -> float:
    """How tall the buttons at the window's foot are, a row more while a platform can be added."""
    rows = 2 if railway.platforms_left(station) else 1
    style = imgui.get_style()
    return rows * imgui.get_frame_height_with_spacing() + style.item_spacing.y + 1


def _draw_footer(
    railway: Railway,
    station: Cell,
    upgraded: Callable[[Cell], None],
    move: Callable[[Cell], None],
    add_platform: Callable[[Cell], None],
) -> None:
    """The station's main buttons, always in view: raising its level, adding storage, moving it
    and, while it can have one more, adding a platform."""
    imgui.separator()
    level = railway.level(station)
    delivery, collection = railway.reach(station)
    width = (imgui.get_content_region_avail().x - 2 * imgui.get_style().item_spacing.x) / 3
    price = railway.upgrade_price(station)
    if price is None:
        imgui.begin_disabled()
        imgui.button("At the top level", (width, 0))
        imgui.end_disabled()
    else:
        label = f"{fa.ICON_FA_ARROW_UP}  Level {level + 1}  {dollars(price)}"
        detail = (
            f"Hands out within {delivery + 1} cells, gathers within {collection + 1}"
            if level < REACH_LEVEL
            else f"A platform more, up to {PLATFORM_REACH} cells away, handing out and "
            f"gathering as far round it as the station does"
        )
        affordable = railway.finances.can_afford(price)
        if _priced_button(label, affordable, detail, width, main=True) and railway.upgrade(station):
            upgraded(station)
    imgui.same_line()
    goods = railway.station_goods(station)
    storage_price = railway.storage_price(station)
    storage = f"{fa.ICON_FA_PLUS}  Storage  {dollars(storage_price)}"
    detail = (
        f"+{STORAGE_STEP} of each good, +{WAITING_STEP} passengers and mail; it holds "
        f"{goods.limit:,.0f} of each good and {goods.waiting_limit:,.0f} passengers now"
    )
    if _priced_button(storage, railway.finances.can_afford(storage_price), detail, width):
        railway.add_storage(station)
    imgui.same_line()
    label = f"{fa.ICON_FA_ARROWS_ALT}  Move  {dollars(STATION_PRICE)}+"
    if _priced_button(
        label, railway.finances.can_afford(STATION_PRICE), "Move it, keeping its trains", width
    ):
        move(station)
    left = railway.platforms_left(station)
    if left:
        label = f"{fa.ICON_FA_PLUS}  Add a platform beside it ({left} to add)"
        if imgui.button(label, (-1, 0)):
            add_platform(station)
        tip(
            "Its own way through lets lines come in from another side;\n"
            "trains cross to it inside the station"
        )


def draw_station_summary(railway: Railway, station: Cell) -> None:
    """What the station holds and how much of it it can, who waits there and what its town
    still wants: in the station window, and on the map once the mouse rests on the station."""
    goods = railway.station_goods(station)
    _label(fa.ICON_FA_CUBES, f"Its stockpile: up to {goods.limit:,.0f} of each good")
    goods_inline(goods.freight(), "empty")
    _label(
        fa.ICON_FA_HOURGLASS_HALF,
        f"Waiting: up to {goods.waiting_limit:,.0f} passengers and as much mail",
    )
    goods_inline(goods.waiting(), "nobody")
    _label(fa.ICON_FA_SHOPPING_BASKET, "What the buildings around are still short of")
    draw_demand_line(railway.station_demand(station))


def draw_station_card(railway: Railway, station: Cell, top_left: tuple[float, float]) -> None:
    """The station's name and summary in a card below the map's status strip."""
    with hover_card("##station card", top_left, WINDOW_WIDTH) as shown:
        if shown:
            colored(BRASS, railway.name_of(station))
            imgui.separator()
            draw_station_summary(railway, station)


def station_warning(railway: Railway, station: Cell) -> str:
    """What the station window warns of first: that no track joins the station to another, so
    it does nothing; empty when it is joined."""
    return "" if railway.joined(station) else UNJOINED


FACILITY_EFFECTS = {
    Facility.ENGINE_SHED: (
        f"trains short of a full load wait in it, {SHED_STALLS} for each of its levels"
    ),
    Facility.SAND_TOWER: f"trains leaving here pick up speed {1 / SAND_TOWER_PICKUP:.0f} times as fast",
    Facility.POST_OFFICE: f"mail delivered here pays {PAYS_MORE[Facility.POST_OFFICE][1] - 1:.0%} more",
    Facility.REFRESHMENT_ROOM: f"passengers arriving here pay {PAYS_MORE[Facility.REFRESHMENT_ROOM][1] - 1:.0%} more",
    Facility.MARKET_HALL: f"food delivered here pays {PAYS_MORE[Facility.MARKET_HALL][1] - 1:.0%} more",
    Facility.CATTLE_PENS: f"livestock delivered here pays {PAYS_MORE[Facility.CATTLE_PENS][1] - 1:.0%} more",
    Facility.WAREHOUSE: f"+{WAREHOUSE_ROOM:.0f} room for each good",
}


def _draw_facilities(
    railway: Railway,
    station: Cell,
    add: Callable[[Cell, Facility], None],
    rebuilt: Callable[[set[Cell]], None] = lambda _: None,
) -> None:
    """A line for each facility at the station with what its next month costs, those in the
    station itself with a button to close them, and a button for each of the others: those
    standing beside the station let the player choose their cell on the map, the rest go up
    in the station at once."""
    built = railway.facilities_at(station)
    opened = imgui.collapsing_header(
        f"Facilities  {len(built)} of {len(FACILITY_USES)}###facilities"
    )
    tip(
        "None costs anything to put up, but every month each uses a good and pays the market "
        f"price for it: {DELIVERED_SHARE:.0%} of that for what the station holds, gathered or "
        f"brought. An engine shed fills a cell up to {FACILITY_REACH} cells from the station with "
        "track of its own; the "
        "others go in the station itself"
    )
    if not opened:
        return
    level = railway.level(station)
    for facility, (good, amount) in FACILITY_USES.items():
        name = facility.value.capitalize()
        cost = railway.facility_cost(station, facility)
        uses = f"Uses {amount_of(good, amount)} a month; {FACILITY_EFFECTS[facility]}"
        if facility in built:
            imgui.align_text_to_frame_padding()
            imgui.text(f"{name}: {dollars(cost)} a month")
            tip(uses)
            if facility == Facility.ENGINE_SHED:
                _draw_shed_level(railway, station, rebuilt)
            if facility not in PLACED:
                imgui.same_line()
                if imgui.small_button(f"Close##{facility.name}"):
                    railway.close_facility(station, facility)
                    if facility in BY_SHED:
                        rebuilt({railway.constructions.shed_of(station) or station})
                tip("Closes it, so it costs nothing more")
            continue
        needed = FACILITY_LEVEL[facility]
        no_shed = facility in BY_SHED and Facility.ENGINE_SHED not in built
        label = f"{fa.ICON_FA_PLUS}  {name}  {dollars(cost)} a month"
        if level < needed:
            label = f"{name}  from level {needed}"
        elif no_shed:
            label = f"{name}  after an engine shed"
        imgui.begin_disabled(level < needed or no_shed)
        clicked = imgui.button(label, (-1, 0))
        imgui.end_disabled()
        if imgui.is_item_hovered(imgui.HoveredFlags_.allow_when_disabled.value):
            lines = [uses]
            if facility in PLACED:
                lines.append(
                    f"Click, then the cell up to {FACILITY_REACH} cells from the station it goes in"
                )
            if level < needed:
                lines.append(f"Raise the station to level {needed} first")
            if no_shed:
                lines.append("Put up an engine shed first: it stands by its lead track")
            imgui.set_tooltip("\n".join(lines))
        if clicked:
            if facility in PLACED:
                add(station, facility)
            elif railway.put_up(station, facility) and facility in BY_SHED:
                rebuilt({railway.constructions.shed_of(station) or station})


def _draw_shed_level(railway: Railway, station: Cell, rebuilt: Callable[[set[Cell]], None]) -> None:
    """The station's engine shed's level and how many trains it holds, and a button raising it a
    level, adding stalls to its roundhouse, while it can go higher."""
    shed = railway.constructions.shed_of(station)
    if shed is None:
        return
    level = railway.shed_level(shed)
    imgui.same_line()
    imgui.text_disabled(f"level {level} of {SHED_LEVELS}, {shed_stalls(level)} trains")
    price = railway.shed_upgrade_price(shed)
    if price is None:
        return
    label = f"{fa.ICON_FA_ARROW_UP}  Engine shed level {level + 1}  {dollars(price)}"
    detail = f"Adds {SHED_STALLS} stalls to its roundhouse, for {shed_stalls(level + 1)} trains"
    if _priced_button(label, railway.finances.can_afford(price), detail) and railway.upgrade_shed(
        shed
    ):
        rebuilt({shed})


def _priced_button(
    label: str, affordable: bool, detail: str = "", width: float = -1, main: bool = False
) -> bool:
    """A button `width` wide, or as wide as the window, naming what it buys and its price, with
    what it does in its tooltip; in brass if it is the window's `main` one."""
    imgui.begin_disabled(not affordable)
    clicked = main_button(label, (width, 0)) if main else imgui.button(label, (width, 0))
    imgui.end_disabled()
    if imgui.is_item_hovered(imgui.HoveredFlags_.allow_when_disabled.value):
        lines = [detail] if detail else []
        if not affordable:
            lines.append("Not enough money")
        if lines:
            imgui.set_tooltip("\n".join(lines))
    return clicked


def _label(icon: str, what: str) -> None:
    """A dim icon heading a line, saying on hover what the line holds."""
    imgui.text_disabled(icon)
    tip(what)
    imgui.same_line(LABEL_WIDTH)


def _draw_town(railway: Railway, station: Cell) -> None:
    """The town the station belongs to, in its colour on the Towns lens, and the stations of the
    player's in the same town, which passengers and mail don't travel between."""
    _label(fa.ICON_FA_USERS, "Its town")
    town = railway.town_of(station)
    if not town:
        imgui.text("no town: nobody here sends passengers")
        return
    low = imgui.get_cursor_screen_pos()
    side = imgui.get_text_line_height()
    imgui.get_window_draw_list().add_rect_filled(
        low, (low.x + side, low.y + side), rgba_u32(town_tint(town, 1.0)), 3.0
    )
    imgui.dummy((side, side))
    imgui.same_line()
    others = [
        railway.name_of(other)
        for other in railway.stations()
        if other != station and railway.town_of(other) == town
    ]
    imgui.text(f"shared with {', '.join(others)}" if others else "its own")
    more_tip(
        "Passengers and mail only board for a stop in another town, so two stations in one "
        "town can't carry them to each other"
    )
