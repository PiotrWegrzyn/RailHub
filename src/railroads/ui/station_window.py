"""The station window, opened by right clicking a station, built from the style kit
(railroads.ui.kit): under its name its level, its town and a button showing the trains calling
there; a table of what it holds, what the buildings it gathers from make and what the buildings
it hands out to want, each as a bar; the kinds of buildings it hands goods out to, as placing it
shows (railroads.ui.station_preview); and buttons raising its level, adding storage and moving it.
Its facilities slide out of its side in a drawer, with what each costs a month and buttons putting
up the others."""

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
    PRICE_MONTHS,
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
from railroads.ui import kit
from railroads.ui.demand_view import demand_tooltip, draw_demand_line
from railroads.ui.glyphs import Glyph
from railroads.ui.ornate import above_footer, hover_card, keep_in_front
from railroads.ui.palette import CHERRY, HELD_FILL, MADE_FILL, MET_FILL, MUTED
from railroads.ui.station_preview import preview_lines
from railroads.ui.stations_window import SHOWN_AMOUNT
from railroads.ui.theme import (
    BRASS,
    LIST_TABLE_FLAGS,
    SIDE_WINDOW_POS,
    colored,
    good_icon,
    goods_inline,
    tip,
    town_tint,
)
from railroads.words import dollars

WINDOW_WIDTH = 560.0
DRAWER_WIDTH = 400.0
# How wide the button at a facility's right in the drawer is.
BUTTON_WIDTH = 112.0
# Where a line of the station's summary goes on after the icon heading it.
LABEL_WIDTH = 30.0
UNJOINED = "Not joined by track to another station: it gathers and hands out nothing"
TOWN_HELP = (
    "Passengers and mail only board for a stop in another town, so two stations in one town "
    "can't carry them to each other"
)
FACILITIES_HELP = (
    f"Putting one up costs {PRICE_MONTHS} months of the good it uses at the market price, and "
    "every month it uses that good and pays the market price for it: "
    f"{DELIVERED_SHARE:.0%} of that for what the station holds, gathered or brought. An engine "
    f"shed fills a cell up to {FACILITY_REACH} cells from the station with track of its own; "
    "the others go in the station itself"
)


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
# Each facility's icon in the drawer, from the icon font or drawn where it has none.
FACILITY_ICONS: dict[Facility, str | Glyph] = {
    Facility.ENGINE_SHED: chr(0xF015),
    Facility.SAND_TOWER: chr(0xF0E4),
    Facility.POST_OFFICE: chr(0xF0E0),
    Facility.REFRESHMENT_ROOM: chr(0xF0F4),
    Facility.CATTLE_PENS: Glyph.COW,
    Facility.WAREHOUSE: chr(0xF187),
}


@dataclass
class StationWindow:
    # The station shown, if the window is open.
    station: Cell | None = None
    # The column the goods table is sorted by and whether from the top down.
    sorted_by: int = DEMAND
    descending: bool = True
    # Whether the kinds of buildings it hands out to are listed, and its facilities' drawer out.
    reached_open: bool = False
    facilities_open: bool = False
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
        show_trains: Callable[[Cell], None] = lambda _: None,
    ) -> None:
        """`preview` says what a station reaches (StationTrade.preview);
        `add_platform` lets the player choose where a platform goes, which raising a station to
        a level that allows one does at once, `add_facility` where a facility goes, `rebuilt`
        redraws the cells where what is built changed, as raising an engine shed does, and
        `show_trains` opens the list of the trains calling there. Its buttons raising, enlarging
        and moving the station stay in view at its foot."""
        station = self.station
        if station is None:
            return
        if station not in railway.stations():
            self.station = None
            return
        imgui.set_next_window_pos(SIDE_WINDOW_POS, imgui.Cond_.first_use_ever.value)
        imgui.set_next_window_size_constraints((WINDOW_WIDTH, 0), (WINDOW_WIDTH, 2000))
        level = railway.level(station)
        expanded, still_open = kit.begin_window(
            f"{railway.name_of(station)}###station",
            fa.ICON_FA_BUILDING,
            imgui.WindowFlags_.always_auto_resize.value,
            lamps=(level, MAX_LEVEL),
            subtitle=f"Station  \u00b7  level {level} of {MAX_LEVEL}",
            buttons=[(fa.ICON_FA_CROSSHAIRS, "Look at it on the map", lambda: look_at(station))],
        )
        keep_in_front()
        if expanded:

            def raised(cell: Cell) -> None:
                upgraded(cell)
                if railway.platforms_left(cell):
                    add_platform(cell)

            with above_footer("##station body", _footer_height(railway, station)):
                _draw_lines(railway, station, show_trains)
                self._draw_goods(railway, station)
                if preview is not None:
                    self._draw_reached(preview(station))
                self._draw_facilities_row(railway, station)
            _draw_footer(railway, station, raised, move, add_platform)
        beside = kit.window_rect()
        kit.end_window()
        if not still_open:
            self.station = None
            self.facilities_open = False
        elif expanded and self.facilities_open:
            self._draw_drawer(railway, station, beside, add_facility, rebuilt)

    def _draw_reached(self, preview: StationPreview) -> None:
        """A row opening the list of the kinds of buildings the station hands goods out to."""
        lines = preview_lines(preview)
        label = f"Gives to {len(lines)} kinds of buildings"
        if kit.arrow_row(label, "##reached", opened=self.reached_open):
            self.reached_open = not self.reached_open
        if self.reached_open:
            for line in lines:
                imgui.bullet_text(line)
            if not lines:
                imgui.text_disabled("no buildings")

    def _draw_facilities_row(self, railway: Railway, station: Cell) -> None:
        """A row sliding the drawer of the station's facilities out, and in again."""
        built = railway.facilities_at(station)
        count = f"{len(built)} of {len(FACILITY_USES)}"
        if kit.arrow_row("Facilities", "##facilities", count, opened=self.facilities_open):
            self.facilities_open = not self.facilities_open
        tip(FACILITIES_HELP)

    def _draw_drawer(
        self,
        railway: Railway,
        station: Cell,
        beside: tuple[imgui.ImVec2, imgui.ImVec2],
        add: Callable[[Cell, Facility], None],
        rebuilt: Callable[[set[Cell]], None],
    ) -> None:
        """The drawer of the station's facilities, beside the window, level with its top."""
        built = railway.facilities_at(station)
        count = f"{len(built)} of {len(FACILITY_USES)}"
        shown, still_open = kit.begin_drawer(
            "Facilities", "station facilities", count, beside, DRAWER_WIDTH
        )
        keep_in_front()
        if shown:
            _draw_facilities(railway, station, add, rebuilt)
        kit.end_drawer()
        if not still_open:
            self.facilities_open = False

    def _draw_goods(self, railway: Railway, station: Cell) -> None:
        """The goods table: a row for each good the station holds and each need the buildings
        around have, with a bar for how much it holds of the most it can and one for how much they
        took this month of what they want a month; a click on a column's head sorts by it, by
        what they still want at first."""
        kit.section("Goods")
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


def _draw_lines(railway: Railway, station: Cell, show_trains: Callable[[Cell], None]) -> None:
    """Any warning, then the station's town, in its colour on the Towns lens, with the stations
    of the player's sharing it, and a button showing the trains calling there."""
    if warning := station_warning(railway, station):
        imgui.push_text_wrap_pos(0.0)
        imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(*CHERRY))
        imgui.text(f"{fa.ICON_FA_EXCLAMATION_TRIANGLE}  {warning}")
        imgui.pop_style_color()
        imgui.pop_text_wrap_pos()
    imgui.align_text_to_frame_padding()
    imgui.text_disabled(fa.ICON_FA_USERS)
    tip("Its town")
    imgui.same_line(0, 8)
    town = railway.town_of(station)
    if town:
        kit.dot(town_tint(town, 1.0))
        imgui.same_line(0, 6)
        others = [
            railway.name_of(other)
            for other in railway.stations()
            if other != station and railway.town_of(other) == town
        ]
        imgui.text(f"Town shared with {', '.join(others)}" if others else "Its own town")
        kit.help_mark(TOWN_HELP)
    else:
        imgui.text("No town: nobody here sends passengers")
    calling = sum(1 for train in railway.trains if any(s.cell == station for s in train.stops))
    label = f"{fa.ICON_FA_TRAIN}  Show"
    width = imgui.calc_text_size(label).x + 2 * kit.BUTTON_PADDING[0]
    imgui.same_line()
    imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x - width)
    imgui.begin_disabled(not calling)
    if kit.button(label, (width, 0)):
        show_trains(station)
    imgui.end_disabled()
    what = (
        f"The {calling} {'train' if calling == 1 else 'trains'} calling here, in the trains window"
    )
    tip(what if calling else "No train calls here yet", disabled=True)
    imgui.spacing()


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
    """The goods table's heads in greyish capitals, each saying what its column counts on
    hover."""
    imgui.table_next_row(imgui.TableRowFlags_.headers.value)
    imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(*MUTED))
    for number, (title, _) in enumerate(GOODS_COLUMNS):
        imgui.table_set_column_index(number)
        imgui.table_header(title.upper() if number else title)
        if GOODS_TIPS[number]:
            extra = ""
            if number == STOCKPILE:
                extra = (
                    f". It holds up to {goods.limit:,.0f} of each good and "
                    f"{goods.waiting_limit:,.0f} passengers and as much mail"
                )
            tip(GOODS_TIPS[number] + extra)
    imgui.pop_style_color()


def _goods_row(row: GoodsRow, demand: StationDemand) -> None:
    imgui.table_next_row()
    imgui.table_set_column_index(NAME)
    imgui.align_text_to_frame_padding()
    good_icon(row.key)
    imgui.same_line(0, 6)
    imgui.text(row.key.value)
    imgui.table_set_column_index(STOCKPILE)
    if row.limit:
        kit.bar(row.held, row.limit, HELD_FILL)
        if row.held >= row.limit - SHOWN_AMOUNT:
            tip("All it can hold: more storage lets it gather more")
    else:
        kit.none_mark()
    imgui.table_set_column_index(SUPPLY)
    if row.could_make:
        kit.bar(row.made, row.could_make, MADE_FILL)
    else:
        kit.none_mark()
    imgui.table_set_column_index(DEMAND)
    if isinstance(row.key, Need) and row.wanted:
        kit.bar(row.met, row.wanted, MET_FILL)
        if imgui.is_item_hovered():
            demand_tooltip(demand, row.key, demand.record(row.key))
    else:
        kit.none_mark()


def _footer_height(railway: Railway, station: Cell) -> float:
    """How tall the buttons at the window's foot are, a row more while a platform can be added."""
    rows = 3 if railway.platforms_left(station) else 2
    spacing = imgui.get_style().item_spacing.y
    return rows * (kit.button_height() + spacing) + spacing + 1


def _draw_footer(
    railway: Railway,
    station: Cell,
    upgraded: Callable[[Cell], None],
    move: Callable[[Cell], None],
    add_platform: Callable[[Cell], None],
) -> None:
    """The station's main buttons, always in view: raising its level across the page, then adding
    storage and moving it, and while it can have one more, adding a platform."""
    imgui.separator()
    level = railway.level(station)
    delivery, collection = railway.reach(station)
    price = railway.upgrade_price(station)
    if price is None:
        imgui.begin_disabled()
        kit.button("At the top level", (-1, 0), main=True)
        imgui.end_disabled()
    else:
        label = f"{fa.ICON_FA_ARROW_UP}  Upgrade to level {level + 1}  \u00b7  {dollars(price)}"
        detail = (
            f"Hands out within {delivery + 1} cells, gathers within {collection + 1}"
            if level < REACH_LEVEL
            else f"A platform more, up to {PLATFORM_REACH} cells away, handing out and "
            f"gathering as far round it as the station does"
        )
        affordable = railway.finances.can_afford(price)
        if _priced_button(label, affordable, detail, -1, main=True) and railway.upgrade(station):
            upgraded(station)
    half = (imgui.get_content_region_avail().x - imgui.get_style().item_spacing.x) / 2
    goods = railway.station_goods(station)
    storage_price = railway.storage_price(station)
    storage = f"{fa.ICON_FA_PLUS}  Storage  {dollars(storage_price)}"
    detail = (
        f"+{STORAGE_STEP} of each good, +{WAITING_STEP} passengers and mail; it holds "
        f"{goods.limit:,.0f} of each good and {goods.waiting_limit:,.0f} passengers now"
    )
    if _priced_button(storage, railway.finances.can_afford(storage_price), detail, half):
        railway.add_storage(station)
    imgui.same_line()
    label = f"{fa.ICON_FA_ARROWS_ALT}  Move  {dollars(STATION_PRICE)}+"
    if _priced_button(
        label, railway.finances.can_afford(STATION_PRICE), "Move it, keeping its trains", half
    ):
        move(station)
    left = railway.platforms_left(station)
    if left:
        label = f"{fa.ICON_FA_PLUS}  Add a platform beside it ({left} to add)"
        if kit.button(label, (-1, 0)):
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
    Facility.CATTLE_PENS: f"livestock delivered here pays {PAYS_MORE[Facility.CATTLE_PENS][1] - 1:.0%} more",
    Facility.WAREHOUSE: f"+{WAREHOUSE_ROOM:.0f} room for each good",
}


def _draw_facilities(
    railway: Railway,
    station: Cell,
    add: Callable[[Cell, Facility], None],
    rebuilt: Callable[[set[Cell]], None] = lambda _: None,
) -> None:
    """A row for each facility in the drawer: its icon, name and what it does, the good it uses
    with what that costs a month, and at its right a button putting it up, or what it waits
    for; one standing has a button closing it, and the engine shed one raising its level."""
    built = railway.facilities_at(station)
    level = railway.level(station)
    for number, (facility, (good, amount)) in enumerate(FACILITY_USES.items()):
        imgui.push_id(facility.name)
        if number:
            imgui.separator()
        top = imgui.get_cursor_pos()
        kit.round_icon(FACILITY_ICONS[facility], 30)
        imgui.same_line(0, 10)
        right = imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x
        imgui.begin_group()
        imgui.text(facility.value.capitalize())
        effect = FACILITY_EFFECTS[facility]
        imgui.push_text_wrap_pos(right - BUTTON_WIDTH - 6)
        imgui.text_disabled(effect[0].upper() + effect[1:])
        imgui.pop_text_wrap_pos()
        cost = railway.facility_cost(station, facility)
        good_icon(good)
        imgui.same_line(0, 4)
        imgui.text_disabled(f"{amount_of(good, amount)}  \u00b7  {dollars(cost)} a month")
        if facility in built and facility == Facility.ENGINE_SHED:
            _draw_shed_level(railway, station, rebuilt)
        imgui.end_group()
        bottom = imgui.get_cursor_pos_y()
        imgui.set_cursor_pos((right - BUTTON_WIDTH, top.y + 2))
        _facility_button(railway, station, facility, built, level, add, rebuilt)
        imgui.set_cursor_pos_y(max(bottom, imgui.get_cursor_pos_y()))
        imgui.dummy((0.0, 0.0))
        imgui.pop_id()


def _facility_button(
    railway: Railway,
    station: Cell,
    facility: Facility,
    built: set[Facility] | frozenset[Facility],
    level: int,
    add: Callable[[Cell, Facility], None],
    rebuilt: Callable[[set[Cell]], None],
) -> None:
    """The button at a facility's right: closing it if it stands in the station, putting it up if
    it can go up, or what it waits for, dimmed."""
    good, amount = FACILITY_USES[facility]
    uses = f"Uses {amount_of(good, amount)} a month; {FACILITY_EFFECTS[facility]}"
    if facility in built:
        if facility not in PLACED:
            if kit.button("Close", (BUTTON_WIDTH, 0)):
                railway.close_facility(station, facility)
                if facility in BY_SHED:
                    rebuilt({railway.constructions.shed_of(station) or station})
            tip("Closes it, so it costs nothing more")
        else:
            imgui.align_text_to_frame_padding()
            imgui.text_disabled(f"{fa.ICON_FA_CHECK}  Built")
            tip(uses)
        return
    needed = FACILITY_LEVEL[facility]
    no_shed = facility in BY_SHED and Facility.ENGINE_SHED not in built
    price = railway.facility_price(facility)
    affordable = railway.finances.can_afford(price)
    label = f"{fa.ICON_FA_PLUS}  {dollars(price)}"
    if level < needed:
        label = f"{fa.ICON_FA_LOCK}  Level {needed}"
    elif no_shed:
        label = f"{fa.ICON_FA_LOCK}  Shed"
    imgui.begin_disabled(level < needed or no_shed or not affordable)
    clicked = kit.button(label, (BUTTON_WIDTH, 0))
    imgui.end_disabled()
    if imgui.is_item_hovered(imgui.HoveredFlags_.allow_when_disabled.value):
        lines = [f"Puts it up for {dollars(price)}", uses]
        if not affordable:
            lines.append("Not enough money")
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
    imgui.text_disabled(f"Level {level} of {SHED_LEVELS}, {shed_stalls(level)} trains")
    price = railway.shed_upgrade_price(shed)
    if price is None:
        return
    label = f"{fa.ICON_FA_ARROW_UP}  Level {level + 1}  {dollars(price)}"
    detail = f"Adds {SHED_STALLS} stalls to its roundhouse, for {shed_stalls(level + 1)} trains"
    if _priced_button(label, railway.finances.can_afford(price), detail) and railway.upgrade_shed(
        shed
    ):
        rebuilt({shed})


def _priced_button(
    label: str, affordable: bool, detail: str = "", width: float = 0, main: bool = False
) -> bool:
    """A kit button `width` wide, or as wide as its label, naming what it buys and its price, with
    what it does in its tooltip; with a thicker rim if it is the window's `main` one."""
    imgui.begin_disabled(not affordable)
    clicked = kit.button(label, (width, 0), main=main)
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
