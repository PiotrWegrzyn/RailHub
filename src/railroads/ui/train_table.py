"""The table of trains in the trains window, like a mail program's list of mail: a row a train
with a box picking it for upgrading or selling with others, its engine's picture framed by its
category, its name over where it is heading or why it stands, its schedule and the cars it pulls
now with how full each is; filters over it by schedule and by a station called at, and a click on
a column's head sorts by it."""

import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.goods import Good, Mix
from railroads.sim.grids import Cell
from railroads.sim.railway import NO_WAY_ON, Railway
from railroads.sim.train_names import Category, category
from railroads.sim.trains import Car, Cargo, Train, unit_name
from railroads.ui.buy_train import PICTURE_BACK, EnginePicture
from railroads.ui.kit import shortened
from railroads.ui.theme import (
    BRASS,
    GONE,
    LIST_TABLE_FLAGS,
    TEXT,
    TEXT_DIM,
    color_u32,
    colored,
    draw_badged_icon,
    draw_good_icon,
    draw_small_car,
    gathered,
    icon_width,
    tip,
)
from railroads.words import dollars, plural, tonnes_text

# The frame round an engine's picture, by its train's category; normal trains have none.
CATEGORY_COLOURS = {
    Category.EXPRESS: (0.9, 0.32, 0.26, 1.0),
    Category.LOCAL: (0.38, 0.62, 0.9, 1.0),
    Category.CARGO: (0.78, 0.55, 0.25, 1.0),
}
# The box an engine's picture is fitted in, and how thick its category's frame is.
ICON_BOX = (40.0, 20.0)
FRAME_WIDTH = 2.0
# A row of the schedules' list and of a schedule's cargo; a train's row is taller, its name over
# what it does now.
ROW_HEIGHT = 26.0
TRAIN_ROW_HEIGHT = 40.0
# The size of a good's icon among the cars a schedule takes on.
CAR_ICON = 18.0
# A car among those a train pulls now, filled by its load, and the gap between two.
WAGON = (11.0, 16.0)
WAGON_GAP = 1.0
# How a status naming the trains it waits for begins, and what parts their names: the simulation
# names them as bought.
NAMING_STATUSES = (
    "Following ",
    "Waiting at a signal for room behind ",
    "Waiting at a signal for ",
    "Gave way to break a deadlock with ",
)
NAME_PARTING = re.compile("(, | and )")
ANY = "Any schedule"


@dataclass(frozen=True)
class Column:
    title: str
    # Its width, or for a column that stretches, its share of the room the others leave.
    width: float
    stretch: bool = False


COLUMNS = (
    Column("", 22.0),
    Column("Train", 3.0, stretch=True),
    Column("Schedule", 1.2, stretch=True),
    Column("Load", 96.0),
    Column("Last round", 78.0),
    Column("Cars", 0.0),
)
PICK, TRAIN, SCHEDULE, LOAD, LAST_ROUND, CARRYING = range(len(COLUMNS))
LOAD_TIP = "What its cars and their load weigh now, against the most its engine pulls"
LAST_ROUND_TIP = (
    "What its last whole round earned: its cargo's worth where it was unloaded,\n"
    "less its fuel and car trips"
)
# The room a column's head leaves after its title for the arrow showing the table is sorted by
# it.
SORT_ARROW = 20.0
# The least of a good a train carries for it to count among what it carries.
SHOWN_LOAD = 0.5
# The most goods gathering for a car its tooltip lists.
MOST_GATHERING = 5


@dataclass(frozen=True)
class Row:
    train: Train
    title: str
    schedule: str = ""
    # The stop it runs to now, or what it is doing while it stands.
    heading: str = ""
    stuck: bool = False
    carrying: tuple[tuple[Good, float], ...] = ()
    wagons: tuple[Car, ...] = ()
    # For its empty cars waiting for enough of one of their goods, by their place among the
    # wagons, how much of each there is and how much fills one (StationCalls.gathering).
    gathering: dict[int, list[tuple[Good, float, float]]] = field(default_factory=dict)
    last_round: float | None = None
    # What its cars weigh now and the most its engine pulls, in tonnes.
    tonnes: float = 0.0
    most: float = 0.0


def row_pitch() -> float:
    """How far apart a row of the table and the next are: TRAIN_ROW_HEIGHT and the cell padding
    above and below it. The clipper skips rows out of sight by it, so the table scrolls to its
    last."""
    return TRAIN_ROW_HEIGHT + 2 * imgui.get_style().cell_padding.y


def carried(train: Train) -> tuple[tuple[Good, float], ...]:
    """What the train carries now, each good once with its load over all its cars, the most
    first."""
    loads: dict[Good, float] = {}
    for car in train.cars:
        if not car.dining:
            loads[car.good] = loads.get(car.good, 0.0) + car.load
    shown = [(good, load) for good, load in loads.items() if load >= SHOWN_LOAD]
    return tuple(sorted(shown, key=lambda pair: -pair[1]))


def shown_status(status: str, titles: dict[str, str]) -> str:
    """A train's status with the trains it follows, waits for or gave way to called by their
    titles."""
    for lead in NAMING_STATUSES:
        if status.startswith(lead):
            parts = NAME_PARTING.split(status[len(lead) :])
            return lead + "".join(titles.get(part, part) for part in parts)
    return status


def gathered_text(good: Good, held: float, size: float) -> str:
    """How much of a good there is of what fills a car (gathered)."""
    return f"{good.value} {gathered(held, size):,} of {size:,.0f}"


def gathering_tip(goods: list[tuple[Good, float, float]]) -> str:
    """What a car waiting for enough of one of its goods waits for."""
    shown = [each for each in goods if each[1] >= SHOWN_LOAD][:MOST_GATHERING] or goods[:1]
    lines = "\n".join(gathered_text(*each) for each in shown)
    return f"Waits until the station holds enough of one good to fill it:\n{lines}"


def standing_text(railway: Railway, train: Train, titles: dict[str, str]) -> str:
    """A train's status (shown_status) and, while a car of it waits for enough of one of its
    goods, how near the nearest is to filling it."""
    status = shown_status(train.status, titles)
    gathering = railway.calls.gathering(train)
    if gathering:
        status += f": {gathered_text(*next(iter(gathering.values()))[0])}"
    return status


def heading_of(railway: Railway, train: Train, titles: dict[str, str]) -> str:
    """What a train is doing: where it runs to while it runs, or why it stands, or that it is
    off the map."""
    if train.path and train.stops and train.away <= 0:
        stop = train.stops[train.heading % len(train.stops)]
        name = railway.name_of(stop.cell)
        return f"to {name} to refuel" if stop.refuel_only else f"to {name}"
    return standing_text(railway, train, titles)


def train_rows(railway: Railway, titles: dict[str, str]) -> list[Row]:
    rows = []
    schedules = railway.schedules
    for train in railway.trains:
        schedule = schedules.of(train)
        rows.append(
            Row(
                train,
                titles.get(train.name, train.name),
                "" if schedule is None else schedules.title(schedule),
                heading_of(railway, train, titles),
                train.status in NO_WAY_ON or bool(railway.long_legs(train)),
                carried(train),
                tuple(train.cars),
                last_round=train.last_round,
                tonnes=train.tonnes,
                most=railway.max_pull(train.engine),
                gathering=railway.calls.gathering(train),
            )
        )
    return rows


def _by_numbers(name: str) -> list[tuple[bool, int, str]]:
    """What a name sorts by: its numbers as numbers, before its words, in small letters."""
    return [
        (False, int(part), "") if part.isdecimal() else (True, 0, part)
        for part in re.split(r"(\d+)", name.casefold())
        if part
    ]


def sort_rows(rows: list[Row], column: int, descending: bool) -> list[Row]:
    """Rows sorted by a column, names without regard to case and by the numbers in them, so 2 comes
    before 10, cars by the whole load; ties keep the order trains were bought in."""
    keys: dict[int, Callable[[Row], object]] = {
        TRAIN: lambda r: _by_numbers(r.title),
        SCHEDULE: lambda r: _by_numbers(r.schedule),
        LOAD: lambda r: r.tonnes,
        LAST_ROUND: lambda r: -math.inf if r.last_round is None else r.last_round,
        CARRYING: lambda r: sum(load for _, load in r.carrying),
    }
    return sorted(rows, key=keys.get(column, keys[TRAIN]), reverse=descending)


def draw_engine_icon(
    draw_list: imgui.ImDrawList, picture: EnginePicture, train: Train, low: imgui.ImVec2
) -> None:
    """A train's engine as the map draws it, fitted in ICON_BOX on a dark ground, framed in its
    category's colour."""
    high = (low.x + ICON_BOX[0], low.y + ICON_BOX[1])
    draw_list.add_rect_filled(low, high, color_u32(PICTURE_BACK), 3.0)
    density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
    texture, (width, height) = picture(train.engine, 2 * density)
    room = (ICON_BOX[0] - 2 * FRAME_WIDTH - 2, ICON_BOX[1] - 2 * FRAME_WIDTH - 2)
    scale = min(room[0] / width, room[1] / height)
    left = low.x + (ICON_BOX[0] - width * scale) / 2
    top = low.y + (ICON_BOX[1] - height * scale) / 2
    draw_list.add_image(texture, (left, top), (left + width * scale, top + height * scale))
    kind = category(train)
    if kind is not None:
        draw_list.add_rect(low, high, color_u32(CATEGORY_COLOURS[kind]), 3.0, FRAME_WIDTH)


def engine_icon(picture: EnginePicture, train: Train) -> None:
    """draw_engine_icon in the line, named by its category on hover."""
    imgui.dummy(ICON_BOX)
    draw_engine_icon(imgui.get_window_draw_list(), picture, train, imgui.get_item_rect_min())
    kind = category(train)
    tip("A normal train" if kind is None else f"{kind.value} train")


@dataclass
class TrainTable:
    # The schedule whose trains it shows, by name; None for every train.
    schedule: str | None = None
    # The station whose trains it shows, those calling there; None for every train.
    station: Cell | None = None
    # The column sorted by and whether from the top down.
    sorted_by: int = TRAIN
    descending: bool = False
    # The trains picked with their boxes, by name, and those the table showed last.
    picked: set[str] = field(default_factory=set)
    shown: list[str] = field(default_factory=list)

    def keeps(self, row: Row) -> bool:
        if self.station is not None and all(stop.cell != self.station for stop in row.train.stops):
            return False
        return self.schedule is None or row.train.schedule == self.schedule

    def draw_filter(self, railway: Railway) -> None:
        """A list showing only the trains of one schedule, and while only those calling at a
        station show, its name with a cross showing them all again."""
        schedules = railway.schedules
        chosen = None if self.schedule is None else schedules.named(self.schedule)
        if chosen is None:
            self.schedule = None
        station = ""
        width = 220.0
        if self.station is not None:
            station = f"{fa.ICON_FA_BUILDING}  {railway.name_of(self.station)}  {fa.ICON_FA_TIMES}"
            room = imgui.get_content_region_avail().x - imgui.get_style().item_spacing.x
            chip = imgui.calc_text_size(station).x + 2 * imgui.get_style().frame_padding.x
            width = min(width, max(120.0, room - chip))
        imgui.set_next_item_width(width)
        if imgui.begin_combo(
            "##schedule filter", ANY if chosen is None else schedules.title(chosen)
        ):
            if imgui.selectable(ANY, chosen is None)[0]:
                self.schedule = None
            for schedule in schedules.all:
                label = f"{schedules.title(schedule)}##{schedule.name}"
                if imgui.selectable(label, schedule is chosen)[0]:
                    self.schedule = schedule.name
            imgui.end_combo()
        tip("Show only the trains of one schedule")
        if station:
            imgui.same_line()
            if imgui.button(station):
                self.station = None
            tip("Showing only the trains calling at this station: click to show them all")

    def draw(
        self,
        rows: list[Row],
        chosen: str | None,
        picture: EnginePicture,
        picking: bool = True,
        schedules: bool = True,
        rows_shown: int = 0,
        loads: bool = False,
    ) -> tuple[str | None, bool]:
        """The table of the rows of the schedule shown, sorted, with boxes picking trains if
        `picking`, the schedule each runs if `schedules` and what each weighs against the most
        its engine pulls if `loads`; with `rows_shown` only so many rows
        high, scrolling the rest under its frozen headers. Returns the train clicked, if any, and
        whether it was clicked twice."""
        clicked, twice = None, False
        flags = (
            LIST_TABLE_FLAGS
            | imgui.TableFlags_.sortable.value
            | imgui.TableFlags_.resizable.value
            | imgui.TableFlags_.borders_outer_h.value
            | imgui.TableFlags_.hideable.value
        )
        outer = (0.0, 0.0)
        kept = [row for row in rows if self.keeps(row)]
        header = imgui.get_text_line_height() + 2 * imgui.get_style().cell_padding.y
        if not kept and not rows_shown:
            # Only the heads, so the words saying there are none stand right under them.
            outer = (0.0, header + row_pitch())
        if rows_shown:
            outer = (0.0, header + min(max(len(rows), 1), rows_shown) * row_pitch())
        if not imgui.begin_table("trains", len(COLUMNS), flags, outer):
            return None, False
        imgui.table_setup_scroll_freeze(0, 1)
        for number, column in enumerate(COLUMNS):
            own = (
                imgui.TableColumnFlags_.width_stretch.value
                if column.stretch
                else imgui.TableColumnFlags_.width_fixed.value
            )
            if number == TRAIN:
                own |= imgui.TableColumnFlags_.default_sort.value
            if number == PICK:
                own |= imgui.TableColumnFlags_.no_sort.value
            width = column.width
            if number == CARRYING:
                own |= imgui.TableColumnFlags_.no_resize.value
                width = cars_width(rows)
            imgui.table_setup_column(column.title, own, width)
        imgui.table_set_column_enabled(PICK, picking)
        imgui.table_set_column_enabled(SCHEDULE, schedules)
        imgui.table_set_column_enabled(LOAD, loads)
        self._draw_headers(picking)
        specs = imgui.table_get_sort_specs()
        if specs is not None and specs.specs_count:
            spec = specs.get_specs(0)
            self.sorted_by = spec.column_index
            self.descending = spec.get_sort_direction() == imgui.SortDirection.descending
        shown = sort_rows(kept, self.sorted_by, self.descending)
        self.shown = [row.train.name for row in shown]
        clipper = imgui.ListClipper()
        clipper.begin(len(shown), row_pitch())
        while clipper.step():
            for row in shown[clipper.display_start : clipper.display_end]:
                if self._draw_row(row, row.train.name == chosen, picture, picking):
                    clicked = row.train.name
                    twice = imgui.is_mouse_double_clicked(imgui.MouseButton_.left)
        clipper.end()
        imgui.end_table()
        if not shown:
            imgui.text_disabled(
                "You have no trains yet."
                if schedules and not rows
                else "This schedule has no trains."
            )
        return clicked, twice

    def _draw_headers(self, picking: bool) -> None:
        """The columns' heads, a click sorting by one; over the boxes a box picking every train
        shown, or none once they all are."""
        imgui.table_next_row(imgui.TableRowFlags_.headers.value)
        for number, column in enumerate(COLUMNS):
            if not imgui.table_set_column_index(number):
                continue
            if number == PICK and picking:
                shown = set(self.shown)
                every = bool(shown) and shown <= self.picked
                changed, _ = imgui.checkbox("##pick shown", every)
                if changed:
                    if every:
                        self.picked -= shown
                    else:
                        self.picked |= shown
                tip("Pick every train shown, to upgrade or sell them together")
                continue
            imgui.table_header(column.title)

    def _draw_row(self, row: Row, chosen: bool, picture: EnginePicture, picking: bool) -> bool:
        """One train's row, a click anywhere on it but its box choosing the train; returns
        whether it was clicked."""
        imgui.table_next_row(0, TRAIN_ROW_HEIGHT)
        imgui.table_set_column_index(TRAIN)
        flags = (
            imgui.SelectableFlags_.span_all_columns.value
            | imgui.SelectableFlags_.allow_double_click.value
            | imgui.SelectableFlags_.allow_overlap.value
        )
        left = imgui.get_cursor_screen_pos().x
        room = imgui.get_content_region_avail().x
        clicked = imgui.selectable(f"##{row.train.name}", chosen, flags, (0, TRAIN_ROW_HEIGHT))[0]
        low = imgui.ImVec2(left, imgui.get_item_rect_min().y)
        draw_list = imgui.get_window_draw_list()
        icon_top = low.y + (TRAIN_ROW_HEIGHT - ICON_BOX[1]) / 2
        draw_engine_icon(draw_list, picture, row.train, imgui.ImVec2(low.x + 2, icon_top))
        line = imgui.get_text_line_height()
        text_left = low.x + ICON_BOX[0] + 10
        top = low.y + (TRAIN_ROW_HEIGHT - 2 * line) / 2
        width = left + room - text_left - 4
        title, heading = shortened(row.title, width), shortened(row.heading, width)
        draw_list.add_text((text_left, top), color_u32(BRASS if chosen else TEXT), title)
        status = GONE if row.stuck else TEXT_DIM
        draw_list.add_text((text_left, top + line), color_u32(status), heading)
        if imgui.is_item_hovered() and (title, heading) != (row.title, row.heading):
            imgui.set_tooltip(f"{row.title}\n{row.heading}")
        if picking:
            imgui.table_set_column_index(PICK)
            imgui.set_cursor_pos_y(
                imgui.get_cursor_pos_y() + (TRAIN_ROW_HEIGHT - imgui.get_frame_height()) / 2
            )
            name = row.train.name
            ticked, on = imgui.checkbox(f"##pick{name}", name in self.picked)
            if ticked:
                if on:
                    self.picked.add(name)
                else:
                    self.picked.discard(name)
            tip("Pick it to upgrade or sell with the other trains picked")
        if imgui.table_set_column_index(SCHEDULE):
            schedule = row.schedule or "-"
            shown = shortened(schedule, imgui.get_content_region_avail().x)
            _cell(SCHEDULE, shown, TEXT_DIM)
            if shown != schedule:
                tip(schedule)
        if imgui.table_set_column_index(LOAD):
            _cell(LOAD, f"{tonnes_text(row.tonnes)} / {tonnes_text(row.most)} t", TEXT_DIM)
            tip(LOAD_TIP)
        if row.last_round is None:
            _cell(LAST_ROUND, "-", TEXT_DIM)
        else:
            _cell(LAST_ROUND, dollars(row.last_round), BRASS if row.last_round >= 0 else GONE)
        tip(LAST_ROUND_TIP)
        imgui.table_set_column_index(CARRYING)
        _draw_wagons(row.wagons, row.gathering)
        return clicked


def draw_cargo_counts(cars: list[tuple[Cargo, int]], hint: str) -> Cargo | None:
    """Cargos each as an icon and how many cars of it, in a table cell; `hint` says where the
    cars are counted. Returns the cargo whose icon is hovered, if any."""
    if not cars:
        imgui.set_cursor_pos_y(
            imgui.get_cursor_pos_y() + (ROW_HEIGHT - imgui.get_text_line_height()) / 2
        )
        imgui.text_disabled("no cars")
        return None
    hovered = None
    top = imgui.get_cursor_pos_y() + (ROW_HEIGHT - CAR_ICON) / 2
    for number, (cargo, count) in enumerate(cars):
        if number:
            imgui.same_line(0, 6)
        imgui.set_cursor_pos_y(top)
        low = imgui.get_cursor_screen_pos()
        imgui.dummy((icon_width(cargo, CAR_ICON), CAR_ICON))
        if isinstance(cargo, Mix):
            draw_good_icon(imgui.get_window_draw_list(), cargo, low, CAR_ICON)
        else:
            draw_badged_icon(imgui.get_window_draw_list(), cargo, low, CAR_ICON)
        if imgui.is_item_hovered():
            hovered = cargo
        tip(f"{cargo.value}: {count} {plural('car', count)} {hint}")
        imgui.same_line(0, 1)
        imgui.set_cursor_pos_y(top + (CAR_ICON - imgui.get_text_line_height()) / 2)
        imgui.text_disabled(f"{count}")
    return hovered


def counts_width(rows: list[list[tuple[Cargo, int]]]) -> float:
    """How wide the column draw_cargo_counts draws in is: as wide as the widest row, or its head
    or the words for none if wider, leaving the rest of the table to the names."""
    widths = [imgui.calc_text_size(words).x for words in ("Carries", "no cars")]
    for cars in rows:
        each = [
            icon_width(cargo, CAR_ICON) + 1 + imgui.calc_text_size(f"{count}").x
            for cargo, count in cars
        ]
        widths.append(sum(each) + 6 * (len(each) - 1))
    return max(widths)


def _cell(column: int, text: str, colour: tuple[float, float, float, float] | None = None) -> None:
    imgui.table_set_column_index(column)
    imgui.set_cursor_pos_y(
        imgui.get_cursor_pos_y() + (TRAIN_ROW_HEIGHT - imgui.get_text_line_height()) / 2
    )
    if colour is None:
        imgui.text(text)
    else:
        colored(colour, text)


def cars_width(rows: list[Row]) -> float:
    """How wide the column of the cars trains pull is: as wide as the longest train's cars, or
    its head and the words for none if wider, leaving the rest of the table to the names."""
    most = max((len(row.wagons) for row in rows), default=0)
    wagons = most * WAGON[0] + max(most - 1, 0) * WAGON_GAP
    head = imgui.calc_text_size(COLUMNS[CARRYING].title).x + SORT_ARROW
    return max(wagons, head, imgui.calc_text_size("no cars").x)


def _draw_wagons(
    wagons: tuple[Car, ...], gathering: dict[int, list[tuple[Good, float, float]]]
) -> None:
    """The cars a train pulls now, each filled from the bottom by its share of what it holds, or
    paler by how much of the good nearest to filling it has gathered at the station."""
    if not wagons:
        _cell(CARRYING, "no cars", TEXT_DIM)
        return
    imgui.set_cursor_pos_y(imgui.get_cursor_pos_y() + (TRAIN_ROW_HEIGHT - WAGON[1]) / 2)
    draw_list = imgui.get_window_draw_list()
    for number, car in enumerate(wagons):
        if number:
            imgui.same_line(0, WAGON_GAP)
        imgui.dummy(WAGON)
        low = imgui.get_item_rect_min()
        if number in gathering:
            nearest, held, size = gathering[number][0]
            draw_small_car(draw_list, nearest, held, size, (low.x, low.y), WAGON, gathering=True)
            tip(gathering_tip(gathering[number]))
            continue
        good = None if car.dining else car.good
        draw_small_car(draw_list, good, car.load, car.capacity, (low.x, low.y), WAGON)
        if car.dining:
            tip("Dining car")
        else:
            held = f"{car.load:.0f} of {car.capacity:.0f} {unit_name(car.good, car.capacity)}"
            tip(f"{car.good.value}: {held}")
