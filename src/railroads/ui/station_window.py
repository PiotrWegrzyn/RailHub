"""The station window, opened by clicking a station: a full-screen kit window (railroads.ui.kit)
titled with the station's name and level. On its left the goods table, a row for each good the
station holds, the buildings it gathers from make or the buildings it hands out to want: how much it
holds of the most it can, what is made around and what is wanted, each sortable. On its right its
town, its reach and how many of the era's cars of each good it holds, the trains calling there, the
kinds of buildings it hands goods out to and its facilities, with the buttons raising its level,
adding storage and moving it always in view at their foot."""

from collections.abc import Callable
from dataclasses import dataclass, field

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
    Facility,
    shed_stalls,
)
from railroads.sim.facilities import LEVEL as FACILITY_LEVEL
from railroads.sim.facilities import REACH as FACILITY_REACH
from railroads.sim.facilities import USES as FACILITY_USES
from railroads.sim.finance import STATION_PRICE
from railroads.sim.goods import Good, Need
from railroads.sim.grids import Cell
from railroads.sim.railway import MAX_LEVEL, PLATFORM_REACH, REACH_LEVEL, Railway
from railroads.sim.station_goods import LEVEL_CARS, STORAGE_CARS, STORAGE_STEP, StationGoods
from railroads.sim.station_trade import StationPreview
from railroads.sim.trains import amount_of
from railroads.ui import kit
from railroads.ui.demand_view import demand_tooltip, draw_demand_line
from railroads.ui.glyphs import Glyph
from railroads.ui.ornate import hover_card, keep_in_front
from railroads.ui.palette import CHERRY, HAIRLINE, HELD_FILL, MADE_FILL, MET_FILL, MUTED
from railroads.ui.station_preview import preview_lines
from railroads.ui.station_stock import SHOWN_AMOUNT, GoodsRow, goods_rows
from railroads.ui.theme import (
    BRASS,
    LIST_TABLE_FLAGS,
    colored,
    good_icon,
    goods_inline,
    rgba_u32,
    tip,
    town_tint,
    window_top,
)
from railroads.words import dollars, plural

# The hover card's width, and the room the right side of the window takes: a share of the window,
# but no narrower or wider than these.
CARD_WIDTH = 560.0
SIDE_SHARE = 0.34
SIDE_LEAST = 300.0
SIDE_MOST = 460.0
# The room between the window's two sides.
SIDE_GAP = 18.0
# How wide the button at a facility's right is.
BUTTON_WIDTH = 112.0
# Where a line of the station's summary goes on after the icon heading it.
LABEL_WIDTH = 30.0
# How many trains calling there the window names before counting the rest.
TRAINS_NAMED = 8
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


# The goods table's columns: their heads and their widths as shares of the table, the goods'
# stretching over what is left.
GOODS_COLUMNS = (
    ("Good", 0.0),
    ("Stockpile", 0.2),
    ("Supply", 0.2),
    ("Demand", 0.2),
)
NAME, STOCKPILE, SUPPLY, DEMAND = range(len(GOODS_COLUMNS))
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
# Each facility's icon, from the icon font or drawn where it has none.
FACILITY_ICONS: dict[Facility, str | Glyph] = {
    Facility.ENGINE_SHED: chr(0xF015),
    Facility.SAND_TOWER: chr(0xF0E4),
    Facility.POST_OFFICE: chr(0xF0E0),
    Facility.REFRESHMENT_ROOM: chr(0xF0F4),
    Facility.CATTLE_PENS: Glyph.COW,
}


@dataclass
class StationWindow:
    # The station shown, if the window is open.
    station: Cell | None = None
    # The column the goods table is sorted by and whether from the top down.
    sorted_by: int = DEMAND
    descending: bool = True
    # Whether the kinds of buildings it hands out to are listed.
    reached_open: bool = False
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
        `show_trains` opens the list of the trains calling there. Looking at the station on the
        map closes the window, which would cover it."""
        station = self.station
        if station is None:
            return
        if station not in railway.stations():
            self.station = None
            return
        display = imgui.get_io().display_size
        top = window_top()
        imgui.set_next_window_pos((0.0, top))
        imgui.set_next_window_size((display.x, display.y - top))
        flags = (
            imgui.WindowFlags_.no_move.value
            | imgui.WindowFlags_.no_resize.value
            | imgui.WindowFlags_.no_collapse.value
            | imgui.WindowFlags_.no_saved_settings.value
            | imgui.WindowFlags_.no_scrollbar.value
            | imgui.WindowFlags_.no_scroll_with_mouse.value
        )
        level = railway.level(station)
        looked = []
        expanded, still_open = kit.begin_window(
            f"{railway.name_of(station)}###station",
            fa.ICON_FA_BUILDING,
            flags,
            lamps=(level, MAX_LEVEL),
            subtitle=f"Station  \u00b7  level {level} of {MAX_LEVEL}",
            buttons=[(fa.ICON_FA_CROSSHAIRS, "Look at it on the map", lambda: looked.append(1))],
        )
        keep_in_front()
        if expanded:

            def raised(cell: Cell) -> None:
                upgraded(cell)
                if railway.platforms_left(cell):
                    add_platform(cell)

            room = imgui.get_content_region_avail()
            side = min(max(room.x * SIDE_SHARE, SIDE_LEAST), SIDE_MOST)
            imgui.begin_child("##goods side", (room.x - side - SIDE_GAP, room.y))
            self._draw_goods(railway, station)
            imgui.end_child()
            low = imgui.get_item_rect_max()
            line_x = low.x + SIDE_GAP / 2
            imgui.get_window_draw_list().add_line(
                (line_x, low.y - room.y + 4), (line_x, low.y - 4), rgba_u32(HAIRLINE), 1.0
            )
            imgui.same_line(0, SIDE_GAP)
            imgui.begin_child("##station side", (side, room.y))
            footer = _footer_height(railway, station)
            imgui.begin_child("##station info", (0, imgui.get_content_region_avail().y - footer))
            _draw_lines(railway, station)
            _draw_holds(railway, station)
            _draw_trains(railway, station, show_trains)
            if preview is not None:
                self._draw_reached(preview(station))
            _draw_facilities(railway, station, add_facility, rebuilt)
            imgui.end_child()
            _draw_footer(railway, station, raised, move, add_platform)
            imgui.end_child()
        kit.end_window()
        if looked:
            look_at(station)
            self.station = None
        elif not still_open:
            self.station = None

    def _draw_reached(self, preview: StationPreview) -> None:
        """A row opening the list of the kinds of buildings the station hands goods out to."""
        lines = preview_lines(preview)
        kit.section("Hands goods out to")
        label = f"{len(lines)} {plural('kind', len(lines))} of buildings"
        if kit.arrow_row(label, "##reached", opened=self.reached_open):
            self.reached_open = not self.reached_open
        if self.reached_open:
            for line in lines:
                imgui.bullet_text(line)
            if not lines:
                imgui.text_disabled("no buildings")
        imgui.spacing()

    def _draw_goods(self, railway: Railway, station: Cell) -> None:
        """The goods table: a row for each good the station holds and each need
        the buildings around have, with its stockpile in cars, what is made around of what could
        be and what was taken of what is wanted; a click on a column's head sorts by it, by what
        they still want at first."""
        goods = railway.station_goods(station)
        rows = goods_rows(
            goods, railway.station_demand(station), self._made_around(railway, station)
        )
        if not rows:
            imgui.text_disabled("Nothing is held, made or wanted around it.")
            return
        flags = (
            LIST_TABLE_FLAGS
            | imgui.TableFlags_.sortable.value
            | imgui.TableFlags_.borders_outer_h.value
        )
        width = imgui.get_content_region_avail().x
        if not imgui.begin_table("goods", len(GOODS_COLUMNS), flags, (0.0, 0.0)):
            return
        imgui.table_setup_scroll_freeze(0, 1)
        widths = _column_widths(width)
        for number, (title, _) in enumerate(GOODS_COLUMNS):
            own = imgui.TableColumnFlags_.prefer_sort_descending.value | (
                imgui.TableColumnFlags_.width_stretch.value
                if number == NAME
                else imgui.TableColumnFlags_.width_fixed.value
            )
            if number == DEMAND:
                own |= imgui.TableColumnFlags_.default_sort.value
            imgui.table_setup_column(title, own, widths[number])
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


def _column_widths(width: float) -> list[float]:
    """How wide the goods table's columns are in a table `width` wide: each its share, but at least
    as wide as its head, the goods' stretching over the rest."""
    return [
        max(width * share, imgui.calc_text_size(title.upper()).x + 28) if number else 1.0
        for number, (title, share) in enumerate(GOODS_COLUMNS)
    ]


def _draw_lines(railway: Railway, station: Cell) -> None:
    """Any warning, then the station's town, in its colour on the Towns lens, with the stations
    of the player's sharing it."""
    if warning := station_warning(railway, station):
        imgui.push_text_wrap_pos(0.0)
        imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(*CHERRY))
        imgui.text(f"{fa.ICON_FA_EXCLAMATION_TRIANGLE}  {warning}")
        imgui.pop_style_color()
        imgui.pop_text_wrap_pos()
        imgui.spacing()
    kit.section("Town")
    town = railway.town_of(station)
    imgui.align_text_to_frame_padding()
    if town:
        kit.dot(town_tint(town, 1.0))
        imgui.same_line(0, 6)
        others = [
            railway.name_of(other)
            for other in railway.stations()
            if other != station and railway.town_of(other) == town
        ]
        imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x - 24)
        imgui.text(f"Shared with {', '.join(others)}" if others else "Its own town")
        imgui.pop_text_wrap_pos()
        kit.help_mark(TOWN_HELP)
    else:
        imgui.text("No town: nobody here sends passengers")
    imgui.spacing()


def _draw_holds(railway: Railway, station: Cell) -> None:
    """How far round it the station hands goods out and gathers them, and how many cars of each
    good it holds, as three small cards."""
    kit.section("Reach and room")
    delivery, collection = railway.reach(station)
    goods = railway.station_goods(station)
    gap = imgui.get_style().item_spacing.x
    width = (imgui.get_content_region_avail().x - 2 * gap) / 3
    kit.stat_tile(
        chr(0xF08B),
        "Gives",
        f"{delivery} {plural('cell', delivery)}",
        width,
        "How many cells round it, and round each of its platforms, it hands goods out to",
    )
    imgui.same_line()
    kit.stat_tile(
        chr(0xF090),
        "Gathers",
        f"{collection} {plural('cell', collection)}",
        width,
        "How many cells round it, and round each of its platforms, it gathers spare goods from",
    )
    imgui.same_line()
    kit.stat_tile(
        fa.ICON_FA_CUBES,
        "Holds",
        f"{goods.cars}",
        width,
        f"Cars of each good, counted in the era's car for it: {LEVEL_CARS} for each level, and "
        f"{STORAGE_CARS} for each of the first {STORAGE_STEP} storage upgrades, a car more for "
        f"every {STORAGE_STEP} after. A new era's bigger cars hold more",
        wagons=True,
    )
    imgui.spacing()


def _draw_trains(railway: Railway, station: Cell, show_trains: Callable[[Cell], None]) -> None:
    """The trains calling at the station by name, and a button showing them in the trains
    window."""
    calling = [train for train in railway.trains if any(s.cell == station for s in train.stops)]
    kit.section("Trains calling")
    if not calling:
        imgui.text_disabled("No train calls here yet")
        imgui.spacing()
        return
    label = f"{fa.ICON_FA_TRAIN}  Show"
    width = imgui.calc_text_size(label).x + 2 * kit.BUTTON_PADDING[0]
    top = imgui.get_cursor_pos()
    imgui.set_cursor_pos_x(top.x + imgui.get_content_region_avail().x - width)
    if kit.button(label, (width, 0)):
        show_trains(station)
    tip(f"The {len(calling)} {plural('train', len(calling))} calling here, in the trains window")
    imgui.set_cursor_pos(top)
    imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x - width)
    imgui.align_text_to_frame_padding()
    for train in calling[:TRAINS_NAMED]:
        imgui.text(f"{fa.ICON_FA_TRAIN}  {train.name}")
    if len(calling) > TRAINS_NAMED:
        imgui.text_disabled(f"and {len(calling) - TRAINS_NAMED} more")
    imgui.pop_text_wrap_pos()
    imgui.spacing()


def sort_goods(rows: list[GoodsRow], column: int, descending: bool) -> list[GoodsRow]:
    """Rows sorted by a column, the goods by name, the stockpile by how much of its room it holds,
    the supply by what was made and the demand by what is still wanted this month; ties by
    name."""
    by_name = sorted(rows, key=lambda row: row.key.value)
    keys: dict[int, Callable[[GoodsRow], object]] = {
        NAME: lambda row: row.key.value,
        STOCKPILE: lambda row: row.fullness,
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
        imgui.table_header(title.upper())
        if GOODS_TIPS[number]:
            extra = ""
            if number == STOCKPILE:
                extra = f". It has room for {goods.cars} of the era's cars of each good"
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
        if imgui.is_item_hovered():
            imgui.begin_tooltip()
            imgui.text(f"{row.held:,.0f} of {row.limit:,.0f}")
            cars = round(row.limit / row.car)
            imgui.text_disabled(
                f"Room for {cars} {plural('car', cars)} of the era's, "
                f"each carrying {amount_of(row.key_good, row.car)}"
            )
            if row.held >= row.limit - SHOWN_AMOUNT:
                imgui.text_disabled("All it can hold: more storage lets it gather more")
            imgui.end_tooltip()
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
    adds = goods.next_storage
    before = f"Storage  +{adds}"
    storage = f"{before}{kit.wagon_room()}{dollars(storage_price)}"
    detail = f"+{adds} cars of each good, {goods.cars + adds} in all"
    if _priced_button(storage, railway.finances.can_afford(storage_price), detail, half):
        railway.add_storage(station)
    kit.wagon_after(before, storage)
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
    _label(fa.ICON_FA_CUBES, f"Its stockpile: up to {goods.cars} cars of each good")
    goods_inline(goods.freight(), "empty")
    _label(
        fa.ICON_FA_HOURGLASS_HALF,
        f"Waiting: up to {goods.cars} coaches of passengers and as many vans of mail",
    )
    goods_inline(goods.waiting(), "nobody")
    _label(fa.ICON_FA_SHOPPING_BASKET, "What the buildings around are still short of")
    draw_demand_line(railway.station_demand(station))


def draw_station_card(railway: Railway, station: Cell, top_left: tuple[float, float]) -> None:
    """The station's name and summary in a card below the map's status strip."""
    with hover_card("##station card", top_left, CARD_WIDTH) as shown:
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
}


def _draw_facilities(
    railway: Railway,
    station: Cell,
    add: Callable[[Cell, Facility], None],
    rebuilt: Callable[[set[Cell]], None] = lambda _: None,
) -> None:
    """The facilities' head with how many stand, then a row for each: its icon, name and what it
    does, the good it uses with what that costs a month, and at its right a button putting it up,
    or what it waits for; one standing has a button closing it, and the engine shed one raising
    its level."""
    built = railway.facilities_at(station)
    level = railway.level(station)
    kit.section(f"Facilities  {len(built)} of {len(FACILITY_USES)}")
    tip(FACILITIES_HELP)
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
