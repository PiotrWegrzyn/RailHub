"""The stations window: a full-screen kit window (railroads.ui.kit) listing every station, with
its level, how many cars of each good it has room for, the goods it holds at a glance as the full
cars of them, the fullest first, the passengers and mail waiting there, what the buildings it
gathers from make and what the buildings it hands out to still want. Filters above the list (a
search of stations and goods, goods in stock, made around or wanted, a category) keep the stations
with such goods and show only those goods; the window keeps them while the game runs, and a click
on a column's head sorts by it."""

from collections.abc import Callable, Mapping
from dataclasses import astuple, dataclass, field

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.demand import StationDemand
from railroads.sim.goods import TRAVELLERS, Good, Need
from railroads.sim.grids import Cell
from railroads.sim.railway import MAX_LEVEL, Railway
from railroads.sim.station_goods import LEVEL_CARS, STORAGE_CARS, StationGoods
from railroads.ui import kit
from railroads.ui.ornate import keep_in_front
from railroads.ui.palette import MADE_FILL, MET_FILL, MUTED, Rgba
from railroads.ui.station_stock import (
    SHOWN_AMOUNT,
    STOCK_FILL,
    Flow,
    GoodsFilter,
    GoodsRow,
    demand_flows,
    demand_tip,
    draw_filters,
    draw_flow,
    flow_size,
    goods_rows,
    stock_flows,
    stock_full,
    stock_tip,
    supply_flows,
    supply_tip,
    unfold_room,
    with_travellers,
)
from railroads.ui.theme import LIST_TABLE_FLAGS, draw_good_icon, tip, window_top
from railroads.words import plural

ROW_HEIGHT = 60.0
# A good's icon in the goods columns, as small as those of a schedule's cargo, the room between
# its icon and its amount, between two goods, and between two lines of them.
GOOD_ICON = 18.0
AMOUNT_GAP = 1.0
GOOD_GAP = 6.0
LINE_GAP = 2.0
# Room kept at a line's end for how many more goods there are than fit on it.
MORE_ROOM = 28.0
# How far apart two cards stand, and that count from the last of them.
CARD_GAP = 10.0
MORE_GAP = 8.0
LOOK_WIDTH = 30.0

# The list's columns: their heads, their widths as shares of the list (none for a fixed one) and
# what they count on hover.
COLUMNS = (
    ("Station", 0.13, ""),
    ("Level", 0.0, f"Its level, of {MAX_LEVEL}: each gives it room for {LEVEL_CARS} cars more"),
    (
        "Room",
        0.0,
        (
            f"How many of the era's cars of each good it has room for: {LEVEL_CARS} for each level "
            f"and {STORAGE_CARS} or more for each storage upgrade"
        ),
    ),
    (
        "Stockpile",
        0.24,
        (
            "The freight it holds, trains brought it or it gathered it, the most first: how much, "
            "big, the most it can hold in bronze and how many full cars of it by the wagon; each "
            "fills as it nears its room. Sorts by how full the fullest is"
        ),
    ),
    ("Waiting", 0.1, "The passengers and mail waiting for a train"),
    (
        "Supply",
        0.21,
        (
            "On the left what it holds now, filling up to all it can hold; on the right, from the "
            "top, the most the buildings around could make a month, what came a month on average "
            "over the last three and what came last month. Sorts by what came last month"
        ),
    ),
    (
        "Demand",
        0.21,
        (
            "What the buildings it hands out to still want, each card filling as it is met: on the "
            "left this month; on the right, from the top, the most they want a month, what they "
            "lacked on average as the last three ended and what they lacked as last month ended"
        ),
    ),
    ("", 0.0, ""),
)
STATION, LEVEL, ROOM, STOCKPILE, WAITING, SUPPLY, DEMAND, LOOK = range(len(COLUMNS))


@dataclass(frozen=True)
class StationRow:
    """A station in the list with the rows of its goods the filters keep."""

    station: Cell
    name: str
    level: int
    goods: tuple[GoodsRow, ...]
    # How many cars of each good it has room for.
    cars: int = 0
    # What came to it and what the buildings around still want of it, at a glance.
    supply: tuple[Flow, ...] = ()
    # The freight it holds, at a glance.
    stock: tuple[Flow, ...] = ()
    demand: tuple[Flow, ...] = ()

    @property
    def stocked(self) -> list[GoodsRow]:
        """The freight it holds, the fullest of its room first."""
        held = [
            row
            for row in self.goods
            if row.held >= SHOWN_AMOUNT and row.car and row.key_good not in TRAVELLERS
        ]
        return sorted(held, key=lambda row: (-row.fullness, row.key.value))

    @property
    def fullest(self) -> GoodsRow | None:
        """Its freight's row holding the most of what it can hold of it."""
        stocked = self.stocked
        return stocked[0] if stocked else None

    def held(self, travellers: bool) -> dict[Good | Need, float]:
        """What it holds of its freight, or of the passengers and mail waiting there."""
        return {
            row.key: row.held
            for row in self.goods
            if row.held >= SHOWN_AMOUNT and (row.key_good in TRAVELLERS) == travellers
        }

    def made(self) -> dict[Good | Need, float]:
        return {row.key: row.made for row in self.goods if row.could_make >= SHOWN_AMOUNT}

    def left(self) -> dict[Good | Need, float]:
        return {row.key: row.left for row in self.goods if row.wanted >= SHOWN_AMOUNT}


def sort_stations(rows: list[StationRow], column: int, descending: bool) -> list[StationRow]:
    """Stations sorted by a column: by name, level, room, how full their fullest stockpile is, how
    many wait there, how much is made around and how much is still wanted; ties by name."""
    by_name = sorted(rows, key=lambda row: row.name)

    def fullness(row: StationRow) -> float:
        fullest = row.fullest
        return fullest.fullness if fullest is not None else 0.0

    keys: dict[int, Callable[[StationRow], object]] = {
        STATION: lambda row: row.name,
        LEVEL: lambda row: row.level,
        ROOM: lambda row: row.cars,
        STOCKPILE: fullness,
        WAITING: lambda row: sum(row.held(travellers=True).values()),
        SUPPLY: lambda row: sum(flow.last or 0.0 for flow in row.supply),
        DEMAND: lambda row: sum(flow.amount for flow in row.demand),
    }
    return sorted(by_name, key=keys.get(column, keys[STATION]), reverse=descending)


def counted(goods: Mapping[Good | Need, float]) -> list[tuple[Good | Need, int]]:
    """Each good there is enough of to show, in whole units, the most first."""
    shown = [(good, round(amount)) for good, amount in goods.items() if amount >= SHOWN_AMOUNT]
    return sorted(shown, key=lambda pair: (-pair[1], pair[0].value))


def places(widths: list[float], room: float) -> list[tuple[float, int]]:
    """Where each of a run of goods this wide goes in a column this wide: how far from its left
    edge and on which line, a new line begun when the next would run past the edge."""
    placed: list[tuple[float, int]] = []
    x, line = 0.0, 0
    for width in widths:
        if x > 0 and x + width > room:
            x, line = 0.0, line + 1
        placed.append((x, line))
        x += width + GOOD_GAP
    return placed


def draw_good_counts(goods: Mapping[Good | Need, float], empty: str, hint: str) -> None:
    """Goods each as a small icon and how much of it, as a schedule's cargo shows, the most
    first on one line, those that don't fit counted after them and listed on hover; `hint` says
    where the amounts are counted."""
    shown = counted(goods)
    if not shown:
        imgui.align_text_to_frame_padding()
        imgui.text_disabled(empty)
        return
    left, top = imgui.get_cursor_pos()
    frame = imgui.get_frame_height()
    text = imgui.get_text_line_height()
    widths = [GOOD_ICON + AMOUNT_GAP + imgui.calc_text_size(f"{n}").x for _, n in shown]
    room = imgui.get_content_region_avail().x
    fitting = fitting_on_a_line(widths, room)
    draw_list = imgui.get_window_draw_list()
    for (good, count), (x, line) in zip(
        shown[:fitting], places(widths[:fitting], room), strict=True
    ):
        y = top + line * (max(frame, GOOD_ICON) + LINE_GAP)
        imgui.set_cursor_pos((left + x + GOOD_ICON + AMOUNT_GAP, y + (frame - text) / 2))
        imgui.text_disabled(f"{count}")
        imgui.set_cursor_pos((left + x, y + (frame - GOOD_ICON) / 2))
        imgui.dummy((GOOD_ICON, GOOD_ICON))
        draw_good_icon(draw_list, good, imgui.get_item_rect_min(), GOOD_ICON)
        tip(f"{good.value}: {count} {hint}")
    if fitting < len(shown):
        x = sum(widths[:fitting]) + GOOD_GAP * fitting
        imgui.set_cursor_pos((left + x, top + (frame - text) / 2))
        imgui.text_disabled(f"+{len(shown) - fitting}")
        tip("\n".join(f"{good.value}: {count} {hint}" for good, count in shown[fitting:]))


def fitting_on_a_line(widths: list[float], room: float) -> int:
    """How many of a run of goods this wide fit on one line this wide, with room for a count of
    the rest after them if not all do."""
    if sum(widths) + GOOD_GAP * (len(widths) - 1) <= room:
        return len(widths)
    used, fitting = 0.0, 0
    for width in widths:
        if used + width > room - MORE_ROOM:
            break
        used += width + GOOD_GAP
        fitting += 1
    return max(1, fitting)


def look_at_button(station: Cell, look_at: Callable[[Cell], None]) -> None:
    """A small round crosshair button that turns the map to the station."""
    if kit.round_button(fa.ICON_FA_CROSSHAIRS, f"##look{station}", "Look at this station", 24.0):
        look_at(station)


def _draw_flow_line(
    flows: tuple[Flow, ...],
    fill: Rgba,
    hover: Callable[[Flow], None],
    full: Callable[[Flow], bool] = lambda _: False,
) -> None:
    """Goods or needs at a glance on one line, the most first, as many as fit, the rest counted
    after them and listed on hover."""
    if not flows:
        _centred_line()
        kit.none_mark()
        return
    room = imgui.get_content_region_avail().x
    if flows[0].last is not None:
        room -= unfold_room()
    fitting, used = 0, 0.0
    for number, flow in enumerate(flows):
        width = flow_size(flow)[0] + (CARD_GAP if number else 0.0)
        rest = MORE_GAP + MORE_ROOM if number < len(flows) - 1 else 0.0
        if fitting and used + width + rest > room:
            break
        used += width
        fitting += 1
    top = imgui.get_cursor_pos_y()
    imgui.set_cursor_pos_y(top + max(0.0, (ROW_HEIGHT - flow_size(flows[0])[1]) / 2))
    for number, flow in enumerate(flows[:fitting]):
        if number:
            imgui.same_line(0, CARD_GAP)
        draw_flow(flow, fill, full(flow), lambda flow=flow: hover(flow))
    if fitting < len(flows):
        imgui.same_line(0, MORE_GAP)
        imgui.set_cursor_pos_y(top + (ROW_HEIGHT - imgui.get_text_line_height()) / 2)
        imgui.text_disabled(f"+{len(flows) - fitting}")
        tip("\n".join(f"{flow.key.value}: {flow.amount:,.0f}" for flow in flows[fitting:]))


def _centred_line() -> None:
    """Moves the cursor down so a line of text or buttons stands in the middle of a row."""
    imgui.set_cursor_pos_y(
        imgui.get_cursor_pos_y() + (ROW_HEIGHT - imgui.get_frame_height()) / 2 - 2
    )


@dataclass
class StationsWindow:
    open: bool = False
    # The column the list is sorted by and whether from the top down.
    sorted_by: int = STATION
    descending: bool = False
    # Which stations and goods the list shows, kept while the game runs.
    filter: GoodsFilter = field(default_factory=GoodsFilter)
    # What the buildings around each station made last month and could make, kept with the
    # month's trade it was worked out for.
    _made: dict[Cell, dict[Good, tuple[float, float]]] = field(default_factory=dict)
    _made_for: object = None
    # Each station's row, None where the filters leave it out, with all it was worked out from.
    _kept: dict[Cell, tuple[object, StationRow | None]] = field(default_factory=dict)

    def draw(
        self,
        railway: Railway,
        look_at: Callable[[Cell], None],
        open_station: Callable[[Cell], None],
    ) -> None:
        """Looking at a station on the map closes the window, which would cover it."""
        if not self.open:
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
        stations = railway.stations()
        expanded, self.open = kit.begin_window(
            "Stations###stations",
            fa.ICON_FA_BUILDING,
            flags,
            subtitle=f"{len(stations)} {plural('station', len(stations))}",
        )
        keep_in_front()
        looked: list[Cell] = []
        if expanded:
            if not stations:
                imgui.text_disabled(
                    "No stations yet. Pick Station in the build bar and click the map."
                )
            else:
                rows = self._rows(railway, stations)
                self.filter = draw_filters(
                    self.filter,
                    f"{len(rows)} of {len(stations)}",
                    "Stations shown, of all of yours",
                    "Search stations or goods",
                )
                imgui.spacing()
                if rows:
                    self._draw_table(rows, looked.append, open_station)
                else:
                    imgui.text_disabled("No station matches the filters.")
        kit.end_window()
        if looked:
            look_at(looked[0])
            self.open = False

    def _rows(self, railway: Railway, stations: list[Cell]) -> list[StationRow]:
        """A row for each station the filters keep, with the goods they keep."""
        trade = railway.station_trade
        if trade is None:
            self._made = {}
        elif self._made_for is not trade.last_trade:
            self._made = {}
            self._made_for = trade.last_trade
        rows = []
        for station in stations:
            if trade is not None and station not in self._made:
                self._made[station] = trade.made_around(station)
            held, demand = railway.station_goods(station), railway.station_demand(station)
            made = self._made.get(station, {})
            name, level = railway.name_of(station), railway.level(station)
            key = (
                name,
                level,
                (held.storage, held.level, held.generation, demand.year),
                [
                    tuple(amounts.items())
                    for amounts in (
                        held.stockpile,
                        held.brought,
                        held.reserved,
                        demand.capacity,
                        demand.used,
                        demand.fresh,
                        made,
                    )
                ],
                held.months_got,
                demand.months,
                astuple(self.filter),
            )
            kept = self._kept.get(station)
            if kept is None or kept[0] != key:
                row = self._row(station, name, level, held, demand, made)
                kept = self._kept[station] = (key, row)
            if kept[1] is not None:
                rows.append(kept[1])
        return rows

    def _row(
        self,
        station: Cell,
        name: str,
        level: int,
        held: StationGoods,
        demand: StationDemand,
        made: dict[Good, tuple[float, float]],
    ) -> StationRow | None:
        """A station's row with the goods the filters keep, None where they leave it out."""
        kept = self.filter.station_rows(name, goods_rows(held, demand, made))
        if kept is None:
            return None
        names = {row.key.value for row in kept}
        supply = supply_flows(held, with_travellers(made, demand))
        wants = demand_flows(held, demand)
        stock = [flow for flow in stock_flows(held) if flow.key not in TRAVELLERS]
        if self.filter.active:
            supply = [flow for flow in supply if flow.key.value in names]
            wants = [flow for flow in wants if flow.key.value in names]
            stock = [flow for flow in stock if flow.key.value in names]
        return StationRow(
            station,
            name,
            level,
            tuple(kept),
            held.cars,
            supply=tuple(supply),
            demand=tuple(wants),
            stock=tuple(stock),
        )

    def _draw_table(
        self,
        rows: list[StationRow],
        look_at: Callable[[Cell], None],
        open_station: Callable[[Cell], None],
    ) -> None:
        flags = (
            LIST_TABLE_FLAGS
            | imgui.TableFlags_.sortable.value
            | imgui.TableFlags_.borders_outer_h.value
        )
        if not imgui.begin_table("stations", len(COLUMNS), flags):
            return
        imgui.table_setup_scroll_freeze(0, 1)
        width = imgui.get_content_region_avail().x
        for number, (title, share, _) in enumerate(COLUMNS):
            if share:
                own = imgui.TableColumnFlags_.width_stretch.value
                size = width * share
            else:
                own = imgui.TableColumnFlags_.width_fixed.value
                size = LOOK_WIDTH if number == LOOK else imgui.calc_text_size(title.upper()).x + 30
            if number == LOOK:
                own |= imgui.TableColumnFlags_.no_sort.value
            elif number != STATION:
                own |= imgui.TableColumnFlags_.prefer_sort_descending.value
            imgui.table_setup_column(title, own, size)
        _draw_headers()
        specs = imgui.table_get_sort_specs()
        if specs is not None and specs.specs_count:
            spec = specs.get_specs(0)
            self.sorted_by = spec.column_index
            self.descending = spec.get_sort_direction() == imgui.SortDirection.descending
        shown = sort_stations(rows, self.sorted_by, self.descending)
        pitch = ROW_HEIGHT + 2 * imgui.get_style().cell_padding.y
        clipper = imgui.ListClipper()
        clipper.begin(len(shown), pitch)
        while clipper.step():
            for row in shown[clipper.display_start : clipper.display_end]:
                imgui.table_next_row(0, ROW_HEIGHT)
                StationsWindow._draw_row(row, look_at, open_station)
        clipper.end()
        imgui.end_table()

    @staticmethod
    def _draw_row(
        row: StationRow, look_at: Callable[[Cell], None], open_station: Callable[[Cell], None]
    ) -> None:
        imgui.push_id(str(row.station))
        imgui.table_set_column_index(STATION)
        _centred_line()
        imgui.align_text_to_frame_padding()
        if imgui.selectable(row.name, False)[0]:
            open_station(row.station)
        tip("Open this station's details")
        imgui.table_set_column_index(LEVEL)
        _centred_line()
        imgui.align_text_to_frame_padding()
        imgui.text(f"{row.level}")
        imgui.table_set_column_index(ROOM)
        _centred_line()
        imgui.align_text_to_frame_padding()
        imgui.text(f"{row.cars}")
        imgui.same_line(0, 5)
        kit.wagon_mark()
        tip(f"Room for {row.cars} of the era's cars of each good")
        imgui.table_set_column_index(STOCKPILE)
        _draw_flow_line(row.stock, STOCK_FILL, stock_tip, stock_full)
        imgui.table_set_column_index(WAITING)
        _centred_line()
        draw_good_counts(row.held(travellers=True), "nobody", "waiting for a train")
        imgui.table_set_column_index(SUPPLY)
        _draw_flow_line(row.supply, MADE_FILL, supply_tip)
        imgui.table_set_column_index(DEMAND)
        _draw_flow_line(row.demand, MET_FILL, demand_tip)
        imgui.table_set_column_index(LOOK)
        _centred_line()
        look_at_button(row.station, look_at)
        imgui.pop_id()


def _draw_headers() -> None:
    """The list's heads in greyish capitals, each saying what its column counts on hover."""
    imgui.table_next_row(imgui.TableRowFlags_.headers.value)
    imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(*MUTED))
    for number, (title, _, what) in enumerate(COLUMNS):
        imgui.table_set_column_index(number)
        imgui.table_header(title.upper())
        if what:
            tip(what)
    imgui.pop_style_color()
