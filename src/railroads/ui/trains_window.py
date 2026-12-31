"""The trains window, in two tabs. Trains: every train in a list on the left; the chosen one's
cars and its schedule's stops on the right, a card for each stop with the cars it pulls on to the
next, the goods made or waiting there to click into cars, those the next stop wants outlined, and
what the next stop wants; and beside the cards a map to add stops on, which marks where a hovered
good is wanted (railroads.ui.route_map). The chosen train's engine can be upgraded to a newer one
of its line, alone or with every train of that line with an older engine. Schedules: every
schedule in a list (railroads.sim.schedules); the chosen one's trains in a table, how its
refuelling stops are set, and its stops as cards and on the map, as for a train."""

import math
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from functools import partial

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.kept import Fresh
from railroads.sim.amounts import EPSILON
from railroads.sim.calls import NEARLY_FULL
from railroads.sim.demand import StationDemand
from railroads.sim.finance import TRAIN_RESALE
from railroads.sim.goods import TRAVELLERS, Good, Mix, without_good
from railroads.sim.grids import Cell
from railroads.sim.railway import Railway, Ride
from railroads.sim.schedules import MOST_CARS, Schedule, loading_of, shape_of
from railroads.sim.trains import (
    ENGINES,
    Car,
    Cargo,
    Kind,
    Stop,
    Train,
    amount_of,
    unit_name,
)
from railroads.ui import kit
from railroads.ui.buy_train import BuyScreen, EnginePicture
from railroads.ui.demand_view import needs_of, pay_at, pay_text
from railroads.ui.loading_guide import LOADING_GUIDE
from railroads.ui.ornate import card, ornate_window, section, tile
from railroads.ui.palette import (
    BRONZE,
    BRONZE_DARK,
    BRONZE_LIGHT,
    GUNMETAL,
    MADE_FILL,
    MET_FILL,
    MUTED,
    Rgba,
)
from railroads.ui.route_map import Land, RouteMap, add_stop, can_stop_at
from railroads.ui.spotlight import spot, unlocked, wants_any
from railroads.ui.station_offers import Offer, Supplies, goods_to_load, only_goes_back
from railroads.ui.station_stock import (
    CARD_WIDTH,
    TAG_ROOM,
    Flow,
    category_tip,
    demand_flows,
    demand_tip,
    draw_flow,
    draw_flows,
    flow_size,
    place_tip,
    supply_flows,
    supply_tip,
    unfold_room,
    with_travellers,
)
from railroads.ui.theme import (
    BORDER,
    BRASS,
    CHIP_SIZE,
    DOT,
    GONE,
    GROWN,
    caption_room,
    caption_under,
    car_chip,
    color_u32,
    colored,
    danger_button,
    dining_chip,
    draw_badged_icon,
    draw_good_icon,
    empty_car_slot,
    icon_width,
    mixed_chip,
    next_good_slot,
    tip,
    toggle_button,
    window_top,
)
from railroads.ui.train_table import (
    CAR_ICON,
    ICON_BOX,
    ROW_HEIGHT,
    TrainTable,
    counts_width,
    draw_cargo_counts,
    engine_icon,
    gathering_tip,
    standing_text,
    train_rows,
)
from railroads.ui.train_texts import (
    CARGO_WORTH,
    FIRST_TIP,
    brought_in,
    car_weight,
    carried_in,
    engine_summary,
    engines_by_kind,
    leg_warning,
    picker_good,
    ride_rows,
    ride_tiles,
    signed,
    train_warning,
    wagons_note,
)
from railroads.words import dollars, plural, share_of, tonnes_text

# The share of the window the table of trains takes at first, the least it can be dragged to and
# the least it leaves the chosen train beside it.
LIST_SHARE = 0.55
# The share of the window the list of schedules takes, leaving the stop cards more room.
SCHEDULES_SHARE = 0.39
LEAST_LIST = 420.0
LEAST_TRAIN = 700.0
# How wide the bar between the table and the chosen train is, which drags the split.
SPLIT_WIDTH = 8.0
# The room between two goods to load at a stop.
OFFER_GAP = 8.0
# The room a train's name takes on its top line besides its text, for its gaps and the rename
# button.
NAME_ROOM = 60.0
# The share of the space beside the chosen train's stop cards the map takes.
MAP_SHARE = 0.45
# The map fills its part of the window, and the wheel over it zooms it.
MAP_FLAGS = imgui.WindowFlags_.no_scrollbar.value | imgui.WindowFlags_.no_scroll_with_mouse.value
# How far from a stop card's right edge its top line's buttons start: the ones making it a stop
# only for fuel and waiting for a full load, the arrows moving the stop and the one removing it,
# each this far from the next.
HEAD_STEP = 28.0
# How big the small round buttons are: a stop's and a name's.
SMALL = 22.0
HEAD_BUTTONS = 3 * HEAD_STEP + 30.0
# What a dragged good or car is called while held, and how big its icon is beside the mouse.
DROPPED_GOOD, DROPPED_CAR, DROPPED_STOP = "good", "car", "stop"
DRAG_ICON = 20.0
# How big the lock at the head of a stop's cars is, and the room over a row of cars for the small
# lock over each of them.
BIG_LOCK = 26.0
LOCK_ROW = 14.0
# The room over the locks for the plus over each car that adds another like it, and how big it is.
COPY_ROW = 15.0
COPY_ICON = 11.0
# Where a stop card's rows start, after their labels.
CARD_LABEL = 130.0
# How wide the list of generations of cars under the label of the goods to load is.
PICKER_WIDTH = 56.0
# How often, in seconds, what a train's cargo is worth is worked out again.
WORTH_EVERY = 0.5
# What is chosen in a list once the train or schedule shown is gone: nothing, so the button that
# took it away doesn't lie under the pointer again for the next one.
NOTHING = ""
TRAINS, SCHEDULES = "Trains", "Schedules"
# How many rows of trains a schedule's table shows before it scrolls.
SCHEDULE_ROWS = 6
# How much of a need the next stop must still be short of this month for a good meeting it to be
# outlined as wanted there.
WANTED_LEFT = 0.5


@dataclass
class TrainsWindow:
    open: bool = False
    # The name of the train shown on the right, NOTHING once the one shown was sold, and whether
    # it fills the window.
    chosen: str | None = None
    maximized: bool = False
    table: TrainTable = field(default_factory=TrainTable)
    # How wide the player dragged the table, if they did.
    list_width: float | None = None
    _drawn: bool = False
    # The name being typed for the chosen train.
    _naming: str = ""
    # Whether the goods on the stop cards come in the order the next stop wants them most, or
    # in the order the most of them waits at the stop.
    by_wanted: bool = True
    # What each train's cars would earn at its destination, and its ride to its next stop,
    # worked out at most every WORTH_EVERY seconds, by train name.
    _worth: Fresh[str, list[float]] = field(default_factory=lambda: Fresh(WORTH_EVERY))
    _rides: Fresh[str, Ride | None] = field(default_factory=lambda: Fresh(WORTH_EVERY))
    map: RouteMap = field(default_factory=RouteMap)
    # The screen trains are bought on.
    buy: BuyScreen = field(default_factory=BuyScreen)
    # How tall each stop card was last drawn, by train, stop and width: a card out of sight
    # only takes up its room.
    _card_heights: dict[tuple[str, int, int], float] = field(default_factory=dict)
    # The map of the train drawn now, which shows where a good hovered on its stop cards is wanted.
    _shown_map: RouteMap = field(default_factory=RouteMap)
    # What each stop's station has to send on each month, worked out at most every WORTH_EVERY
    # seconds, by station.
    _supplied: Fresh[Cell, Mapping[Good, float]] = field(default_factory=lambda: Fresh(WORTH_EVERY))
    # What the buildings around each stop's station made last month and could make, as often.
    _made: Fresh[Cell, dict[Good, tuple[float, float]]] = field(
        default_factory=lambda: Fresh(WORTH_EVERY)
    )
    # The generation of cars added to each train's stops, by train name: 0 for the newest.
    _asked: dict[str, int] = field(default_factory=dict)
    # Stop cards the player folded away or opened, by schedule and stop; the rest are open but
    # for those only for refuelling.
    _folded: dict[tuple[str, int], bool] = field(default_factory=dict)
    # The tab shown, and the one to show next, picked by a button rather than its tab.
    tab: str = TRAINS
    _pick_tab: str | None = None
    # The schedule shown on the Schedules tab, NOTHING once the one shown was deleted, how wide
    # the player dragged its list, the table of its trains and the map of its stops.
    chosen_schedule: str | None = None
    schedules_width: float | None = None
    schedule_table: TrainTable = field(default_factory=TrainTable)
    schedule_map: RouteMap = field(default_factory=RouteMap)
    # The schedule whose stops are drawn now, and the train they are drawn for, if any.
    _editing: Schedule | None = None
    _riders: list[Train] = field(default_factory=list)
    # The schedule open and its stops and cars as last seen, whether the player has changed them
    # and not said they are done, so its trains wait, and whether one was drawn this frame.
    _seen: tuple[object, ...] = ()
    _setting_up: bool = False
    _schedule_drawn: bool = False
    # The stop a car is being dragged along, to another place among its cars.
    _dragged: Stop | None = None

    def worth(self, railway: Railway, train: Train) -> list[float]:
        """What each of the train's cars would earn at its destination now, kept for a moment
        so the list of trains stays cheap to draw."""
        return self._worth.get(train.name, lambda: railway.cargo_worth(train), key=len(train.cars))

    def ride(self, railway: Railway, train: Train) -> Ride | None:
        """What the train's ride to its next stop earns and costs, kept like its cars' worth."""
        return self._rides.get(train.name, lambda: railway.ride(train, self.worth(railway, train)))

    def _supply_cards(self, railway: Railway, station: Cell) -> dict[Good, Flow]:
        """A stop's goods as the station window's supply cards, what the buildings around make
        kept for a moment as it changes only monthly."""
        trade = railway.station_trade
        made = self._made.get(station, lambda: {} if trade is None else trade.made_around(station))
        around = with_travellers(made, railway.station_demand(station))
        cards = supply_flows(railway.station_goods(station), around)
        return {Good(card.key.value): card for card in cards}

    def supplied(self, supplies: Supplies, station: Cell) -> Mapping[Good, float]:
        """What a station has to send on each month, kept for a moment as it changes only
        monthly and the stop cards ask every frame."""
        return self._supplied.get(station, lambda: supplies(station))

    def open_schedule(self, name: str) -> None:
        """Shows a schedule on the Schedules tab with the cards of its stops open but for those
        only for refuelling."""
        self.chosen_schedule = name
        self._folded = {key: value for key, value in self._folded.items() if key[0] != name}

    def show_calling_at(self, station: Cell) -> None:
        """Opens on the list of trains, showing only those calling at a station."""
        self.open = True
        self.table.station = station
        self.table.schedule = None
        self._pick_tab = TRAINS

    def draw(
        self,
        railway: Railway,
        supplies: Supplies,
        land: Land,
        picture: EnginePicture,
    ) -> None:
        railway.schedules.held = ""
        if not self.open:
            self._seen, self._setting_up = (), False
            self.buy.open = False
            self._drawn = False
            return
        for kept in (self._worth, self._rides, self._supplied):
            kept.forget_old()
        if not self._drawn:
            imgui.set_next_window_focus()
            self._drawn = True
        display = imgui.get_io().display_size
        top = window_top()
        imgui.set_next_window_pos((0.0, top))
        imgui.set_next_window_size((display.x, display.y - top))
        flags = (
            imgui.WindowFlags_.no_move.value
            | imgui.WindowFlags_.no_resize.value
            | imgui.WindowFlags_.no_collapse.value
            | imgui.WindowFlags_.no_saved_settings.value
        )
        with ornate_window(f"{fa.ICON_FA_TRAIN}  Trains", "trains", flags) as (
            expanded,
            still_open,
        ):
            self._schedule_drawn = False
            if expanded:
                self._draw_tabs(railway, supplies, land, picture)
            if not self._schedule_drawn:
                self._seen, self._setting_up = (), False
        self.open = still_open
        bought = self.buy.draw(
            railway,
            engines_by_kind(railway.newest_engines()),
            all_engines(),
            engine_summary,
            picture,
        )
        if bought is not None:
            self._bought(railway, bought)

    def _bought(self, railway: Railway, name: str) -> None:
        """Picks a train just bought, and shows its schedule when that has no stops yet."""
        self.chosen = name
        train = next(t for t in railway.trains if t.name == name)
        schedule = railway.schedules.of(train)
        if schedule is not None and len(schedule.stops) < 2:
            self.chosen_schedule = schedule.name
            self._pick_tab = SCHEDULES

    def _draw_tabs(
        self,
        railway: Railway,
        supplies: Supplies,
        land: Land,
        picture: EnginePicture,
    ) -> None:
        if not imgui.begin_tab_bar("trains tabs"):
            return
        picked = self._pick_tab
        for tab in (TRAINS, SCHEDULES):
            flags = imgui.TabItemFlags_.set_selected.value if picked == tab else 0
            shown = imgui.begin_tab_item(tab, None, flags)[0]
            spot(f"tab:{tab}")
            if shown:
                self.tab = tab
                if tab == TRAINS:
                    self._draw_panes(railway, supplies, land, picture)
                else:
                    self._draw_schedule_panes(railway, supplies, land, picture)
                imgui.end_tab_item()
        if self._pick_tab == picked:
            self._pick_tab = None
        imgui.end_tab_bar()

    def _draw_panes(
        self,
        railway: Railway,
        supplies: Supplies,
        land: Land,
        picture: EnginePicture,
    ) -> None:
        """The table of trains on the left and the chosen train on the right, with a bar
        between them to drag; or the chosen train alone, filling the window; or with no trains
        yet, how to get the first."""
        trains = railway.trains
        if not trains:
            self._draw_no_trains(railway)
            return
        if self.chosen is None:
            self.chosen = trains[0].name
        train = next((t for t in trains if t.name == self.chosen), None)
        if train is None:
            self.maximized = False
        if not self.maximized:
            room = imgui.get_content_region_avail().x
            width = list_width(room, self.list_width)
            imgui.begin_child("list", (width, 0))
            self._draw_list(railway, picture)
            imgui.end_child()
            dragged = _draw_split(width)
            if dragged is not None:
                self.list_width = dragged
        imgui.begin_child("train", (0, 0))
        if train is None:
            _centered_hint("Pick a train on the left to see it here.")
        else:
            self._draw_maximize()
            imgui.same_line(0, 10)
            self._draw_train(railway, train, supplies, land, self.map, picture)
        imgui.end_child()

    def _draw_no_trains(self, railway: Railway) -> None:
        """What to do for the first train, with a button taking the player there."""
        _centered_hint(
            "You have no trains yet. A train runs a schedule: make one, give it two stations\n"
            "joined by track and cars to carry, then buy a train for it there."
        )
        schedules = railway.schedules
        label = "Open the schedules" if schedules.all else "Make a schedule"
        width = imgui.calc_text_size(label).x + 60.0
        imgui.spacing()
        imgui.set_cursor_pos_x(
            imgui.get_cursor_pos_x() + max(0.0, (imgui.get_content_region_avail().x - width) / 2)
        )
        if kit.button(label, (width, 0.0), main=True):
            if not schedules.all:
                self.open_schedule(schedules.new().name)
            self._pick_tab = SCHEDULES

    def _draw_schedule_panes(
        self,
        railway: Railway,
        supplies: Supplies,
        land: Land,
        picture: EnginePicture,
    ) -> None:
        """The list of schedules on the left and the chosen one on the right."""
        schedules = railway.schedules
        schedule = None if self.chosen_schedule is None else schedules.named(self.chosen_schedule)
        if schedule is None and schedules.all and self.chosen_schedule != NOTHING:
            schedule = schedules.all[0]
            self.chosen_schedule = schedule.name
        width = list_width(
            imgui.get_content_region_avail().x, self.schedules_width, SCHEDULES_SHARE
        )
        imgui.begin_child("schedules", (width, 0))
        self._draw_schedule_list(railway, schedule)
        imgui.end_child()
        dragged = _draw_split(width)
        if dragged is not None:
            self.schedules_width = dragged
        imgui.begin_child("schedule", (0, 0))
        if schedule is None:
            _centered_hint(
                "Pick a schedule on the left to see it here."
                if schedules.all
                else "Press New schedule, give it two stations joined by track and cars to carry,\n"
                "then buy a train for it. More trains can run the same schedule."
            )
        else:
            self._draw_schedule(railway, schedule, supplies, land, picture)
        imgui.end_child()

    def _draw_schedule_list(self, railway: Railway, chosen: Schedule | None) -> None:
        """The buttons making a schedule and buying a train for the one chosen, over a table of
        every schedule: its trains, its stops and what its trains' rides earn."""
        schedules = railway.schedules
        with unlocked("new_schedule"):
            if imgui.button(f"{fa.ICON_FA_PLUS}  New schedule"):
                self.chosen_schedule = schedules.new().name
        spot("new_schedule")
        imgui.same_line()
        self._buy_button(railway, chosen)
        imgui.spacing()
        members: dict[str, list[Train]] = {}
        for train in railway.trains:
            members.setdefault(train.schedule, []).append(train)
        flags = (
            imgui.TableFlags_.row_bg.value
            | imgui.TableFlags_.scroll_y.value
            | imgui.TableFlags_.borders_outer_h.value
        )
        if not imgui.begin_table("schedules", 5, flags):
            return
        imgui.table_setup_scroll_freeze(0, 1)
        stretch, fixed = (
            imgui.TableColumnFlags_.width_stretch.value,
            imgui.TableColumnFlags_.width_fixed.value,
        )
        carried = [carries(schedule, most=3) for schedule in schedules.all]
        imgui.table_setup_column("Schedule", stretch)
        imgui.table_setup_column("Carries", fixed, counts_width(carried))
        imgui.table_setup_column("Trains", fixed, 40.0)
        imgui.table_setup_column("Stops", fixed, 36.0)
        imgui.table_setup_column("Last rounds", fixed, 78.0)
        imgui.table_headers_row()
        for schedule, cars in zip(schedules.all, carried, strict=True):
            trains = members.get(schedule.name, [])
            if not trains:
                schedules.settle(schedule)
            imgui.table_next_row(0, ROW_HEIGHT)
            imgui.table_next_column()
            top = imgui.get_cursor_pos_y()
            title = schedules.title(schedule)
            flags = imgui.SelectableFlags_.span_all_columns.value
            if imgui.selectable(f"##{schedule.name}", schedule is chosen, flags, (0, ROW_HEIGHT))[
                0
            ]:
                self.open_schedule(schedule.name)
            spot(f"schedule:{schedule.name}")
            imgui.same_line(0, 0)
            imgui.set_cursor_pos_y(top + (ROW_HEIGHT - imgui.get_text_line_height()) / 2)
            warning = f"{fa.ICON_FA_EXCLAMATION_TRIANGLE}  " if schedule.problem else ""
            shown = kit.shortened(f"{warning}{title}", imgui.get_content_region_avail().x)
            if schedule.problem:
                colored(GONE, shown)
            elif schedule is chosen:
                colored(BRASS, shown)
            else:
                imgui.text(shown)
            whole = shown == f"{warning}{title}"
            told = [*([] if whole else [title]), *([schedule.problem] if schedule.problem else [])]
            if told:
                tip("\n".join(told))
            imgui.table_next_column()
            draw_cargo_counts(cars, "taken on over its round")
            for number, text in ((2, f"{len(trains)}"), (3, f"{len(schedule.own_stops())}")):
                imgui.table_set_column_index(number)
                imgui.set_cursor_pos_y(top + (ROW_HEIGHT - imgui.get_text_line_height()) / 2)
                imgui.text(text)
            imgui.table_next_column()
            imgui.set_cursor_pos_y(top + (ROW_HEIGHT - imgui.get_text_line_height()) / 2)
            rounds = [t.last_round for t in trains if t.last_round is not None]
            if rounds:
                total = sum(rounds)
                colored(BRASS if total >= 0 else GONE, dollars(total))
                tip(
                    "What its trains' last whole rounds earned together: their cargo's worth\n"
                    "where it was unloaded, less their fuel and car trips"
                )
            else:
                imgui.text_disabled("-")
        imgui.end_table()

    def _draw_schedule(
        self,
        railway: Railway,
        schedule: Schedule,
        supplies: Supplies,
        land: Land,
        picture: EnginePicture,
    ) -> None:
        """A schedule: its name and buttons, how its refuelling stops are set, the table of its
        trains, and its stops as cards beside the map."""
        schedules = railway.schedules
        trains = schedules.trains(schedule)
        title = schedules.title(schedule)
        imgui.align_text_to_frame_padding()
        colored(BRASS, title)
        imgui.same_line(0, 4)
        self._rename_schedule(schedule, title)
        imgui.same_line(0, 16)
        self._buy_button(railway, schedule, "##schedule")
        imgui.same_line()
        self._draw_add_train(railway, schedule)
        imgui.same_line()
        imgui.begin_disabled(bool(trains))
        if danger_button(f"{fa.ICON_FA_TRASH}  Delete"):
            schedules.remove(schedule)
            self.chosen_schedule = NOTHING
            imgui.end_disabled()
            return
        imgui.end_disabled()
        tip("Move or sell its trains first" if trains else "Delete this schedule", disabled=True)
        if self._setting_up and trains:
            imgui.same_line(0, 16)
            if toggle_button(
                f"{fa.ICON_FA_CHECK}  Done",
                True,
                "Its trains wait at their stops while you change it. Done lets them go, as does\n"
                "leaving this schedule or closing the window",
            ):
                self._setting_up = False
            spot("schedule_done")
        self._draw_refuel_mode(railway, schedule)
        problem = schedule.problem if trains else self._none_on_sale(railway, schedule)
        if problem:
            imgui.push_text_wrap_pos(0.0)
            colored(GONE, f"{fa.ICON_FA_EXCLAMATION_TRIANGLE}  {problem}")
            imgui.pop_text_wrap_pos()
        section(f"{len(trains)} {plural('train', len(trains))}")
        rows = [
            row
            for row in train_rows(railway, railway.titles())
            if row.train.schedule == schedule.name
        ]
        clicked, _ = self.schedule_table.draw(
            rows,
            None,
            picture,
            picking=False,
            schedules=False,
            rows_shown=SCHEDULE_ROWS,
            loads=True,
        )
        if clicked is not None:
            self.chosen = clicked
            self.maximized = False
            self._pick_tab = TRAINS
        view = _view(schedule, schedules.biggest_engine(schedule))
        self.schedule_map.good = None
        self._shown_map = self.schedule_map
        map_width = imgui.get_content_region_avail().x * MAP_SHARE
        imgui.begin_child("route", (-map_width, 0))
        section("Stops")
        self._draw_sort_choice()
        self._draw_stops(railway, view, supplies, schedule, riders=trains)
        imgui.end_child()
        imgui.same_line()
        imgui.begin_child("map", (0, 0), 0, MAP_FLAGS)
        self.schedule_map.draw(railway, view, land, supplies, trains)
        imgui.end_child()
        schedules.settle(schedule)
        self._hold(railway, schedule)

    def _hold(self, railway: Railway, schedule: Schedule) -> None:
        """Has the trains of the schedule open wait at their stops from when the player changes its
        stops or cars, or at once while it has no cars yet, until they are done."""
        self._schedule_drawn = True
        own = schedule.own_stops()
        seen = schedule.name, shape_of(own), loading_of(own)
        if self._seen[:1] != seen[:1]:
            self._setting_up = not any(stop.cars for stop in own)
        elif self._seen != seen:
            self._setting_up = True
        self._seen = seen
        if self._setting_up:
            railway.schedules.held = schedule.name

    def _buy_button(self, railway: Railway, schedule: Schedule | None, key: str = "") -> None:
        """The button opening the screen to buy a train for the schedule open, greyed out while
        none is."""
        with unlocked("buy_train"):
            imgui.begin_disabled(schedule is None)
            label = f"{fa.ICON_FA_SHOPPING_CART}  Buy a train{key}"
            if imgui.button(label) and schedule is not None:
                self.buy.open_for(schedule)
            imgui.end_disabled()
        if not key:
            spot("buy_train")
        tip(
            "Open a schedule first: a train is bought for the schedule open"
            if schedule is None
            else f"Buy a train that runs {railway.schedules.title(schedule)}",
            disabled=True,
        )

    def _none_on_sale(self, railway: Railway, schedule: Schedule) -> str:
        """That no engine on sale could run the schedule, and why the one carrying fuel the
        furthest couldn't; "" if one could."""
        engines = sorted(railway.engines(), key=lambda name: -ENGINES[name].tank)
        reasons = [self.buy.cannot_run(railway, schedule, name) for name in engines]
        if not reasons or not all(reasons):
            return ""
        return f"No engine on sale could run it: {reasons[0]}"

    @staticmethod
    def _draw_add_train(railway: Railway, schedule: Schedule) -> None:
        """A list of the trains running other schedules, one picked moving to this one."""
        schedules = railway.schedules
        others = [train for train in railway.trains if train.schedule != schedule.name]
        imgui.set_next_item_width(170)
        imgui.begin_disabled(not others)
        if imgui.begin_combo("##add train", f"{fa.ICON_FA_PLUS}  Add a train"):
            titles = railway.titles()
            for train in others:
                own = schedules.of(train)
                came = "" if own is None else f"  (from {schedules.title(own)})"
                label = f"{titles.get(train.name, train.name)}{came}##{train.name}"
                if imgui.selectable(label, False)[0]:
                    schedules.join(train, schedule)
            imgui.end_combo()
        imgui.end_disabled()
        tip(
            "Move a train here from its schedule: it finishes its round first, then runs to\n"
            "this one's first stop, off the map for as long as the way there takes",
            disabled=True,
        )

    @staticmethod
    def _draw_refuel_mode(railway: Railway, schedule: Schedule) -> None:
        """Who sets the refuelling stops, the game or the player, and a button giving them back
        to the game."""
        if schedule.manual:
            imgui.align_text_to_frame_padding()
            imgui.text_disabled(f"{fa.ICON_FA_FIRE}  Refuelling stops by hand")
            imgui.same_line()
            if imgui.button("Let the game set them"):
                railway.schedules.set_manual(schedule, False)
            tip(
                "Takes out every refuelling stop and puts in those its weakest train needs,\n"
                "planned again whenever its stops, its trains or the track change"
            )
            return
        if schedule.tank:
            imgui.text_disabled(
                f"{fa.ICON_FA_FIRE}  Refuelling stops by the game{DOT}fuel for "
                f"{schedule.tank:.0f} cells"
            )
        else:
            imgui.text_disabled(f"{fa.ICON_FA_FIRE}  Refuelling stops by the game{DOT}none needed")
        tip(
            "The fewest stations on the way for its weakest train that can make the round,\n"
            "planned again whenever its stops, its trains or the track change.\n"
            "Changing one of them sets them all by hand from then on."
        )

    def _rename_schedule(self, schedule: Schedule, title: str) -> None:
        """A small pencil opening a box to name the schedule, or to give it back its stations'
        name."""
        if kit.round_button(fa.ICON_FA_EDIT, "##rename schedule", "Name this schedule", SMALL):
            self._naming = schedule.label or title
            imgui.open_popup("rename schedule")
        if not imgui.begin_popup("rename schedule"):
            return
        if imgui.is_window_appearing():
            imgui.set_keyboard_focus_here()
        imgui.set_next_item_width(260)
        entered, self._naming = imgui.input_text(
            "##name", self._naming, imgui.InputTextFlags_.enter_returns_true.value
        )
        imgui.same_line()
        if imgui.button("Name it") or entered:
            schedule.label = self._naming.strip()
            imgui.close_current_popup()
        imgui.begin_disabled(not schedule.label)
        if imgui.button("Use its stations' name"):
            schedule.label = ""
            imgui.close_current_popup()
        imgui.end_disabled()
        imgui.end_popup()

    def _draw_maximize(self) -> None:
        """The button letting the chosen train fill the window, or taking it back beside the
        table."""
        if self.maximized:
            if imgui.button(f"{fa.ICON_FA_ARROW_LEFT}  All trains"):
                self.maximized = False
            tip("Back to the table of trains")
            return
        if imgui.button(fa.ICON_FA_EXPAND):
            self.maximized = True
        tip("Fill the window with this train; a double click on its row does too")

    def _draw_list(self, railway: Railway, picture: EnginePicture) -> None:
        """The Buy a train button, the schedule filter and what to do with the trains picked,
        always at the top, over the table of trains, which scrolls on its own."""
        schedules = railway.schedules
        chosen = next((t for t in railway.trains if t.name == self.chosen), None)
        schedule = None if chosen is None else schedules.of(chosen)
        if self.table.schedule is not None:
            schedule = schedules.named(self.table.schedule)
        self._buy_button(railway, schedule)
        imgui.same_line(0, 12)
        self.table.draw_filter(railway)
        self._draw_picked(railway)
        imgui.spacing()
        rows = train_rows(railway, railway.titles())
        clicked, twice = self.table.draw(rows, self.chosen, picture)
        if clicked is not None:
            self.chosen = clicked
            self.maximized = twice

    def _draw_picked(self, railway: Railway) -> None:
        """At the end of the top line: how many trains are ticked, and buttons upgrading or
        selling them all at once, dimmed until one is (the box in the table's head ticks
        them all)."""
        names = {train.name for train in railway.trains}
        self.table.picked &= names
        picked = [train for train in railway.trains if train.name in self.table.picked]
        upgrades = sorted(
            {name for train in picked for name in railway.engine_upgrades(train)},
            key=lambda name: (ENGINES[name].opens[1], name),
        )
        resale = sum(ENGINES[train.engine].price * TRAIN_RESALE for train in picked)
        count = f"{len(picked)} picked" if picked else ""
        square = imgui.get_frame_height()
        gap = imgui.get_style().item_spacing.x
        width = 2 * square + gap + (imgui.calc_text_size(count).x + gap if count else 0)
        imgui.same_line()
        imgui.set_cursor_pos_x(
            imgui.get_cursor_pos_x() + max(0.0, imgui.get_content_region_avail().x - width)
        )
        if count:
            imgui.align_text_to_frame_padding()
            colored(BRASS, count)
            imgui.same_line()
        none = "Tick trains to upgrade or sell several at once"
        imgui.begin_disabled(not upgrades)
        if imgui.button(f"{fa.ICON_FA_ARROW_UP}##upgrade picked", (square, 0)):
            imgui.open_popup("upgrade picked")
        imgui.end_disabled()
        tip(
            none
            if not picked
            else "Swap the engines of the trains picked for a newer one of their line"
            if upgrades
            else "No newer engine is on sale for the trains picked",
            disabled=True,
        )
        imgui.same_line()
        imgui.begin_disabled(not picked)
        if danger_button(f"{fa.ICON_FA_TRASH}##sell picked", (square, 0)):
            imgui.open_popup("sell picked")
        imgui.end_disabled()
        tip(f"Sell the trains picked for {dollars(resale)}" if picked else none, disabled=True)
        if imgui.begin_popup("upgrade picked"):
            for name in upgrades:
                trains = [train for train in picked if name in railway.engine_upgrades(train)]
                total = sum(railway.swap_price(train, name) for train in trains)
                label = (
                    f"{ENGINES[name].title}: {len(trains)} {plural('train', len(trains))}"
                    f"  {dollars(total)}##{name}"
                )
                if imgui.selectable(label, False)[0]:
                    for train in trains:
                        railway.swap_engine(train, name)
                tip(
                    "\n".join(
                        [
                            engine_summary(ENGINES[name]),
                            *wagons_note(railway, name),
                            "As many as the cash allows, in the order bought",
                        ]
                    )
                )
            imgui.end_popup()
        if imgui.begin_popup("sell picked"):
            imgui.text(f"Sell {len(picked)} {plural('train', len(picked))} for {dollars(resale)}?")
            if danger_button("Sell them"):
                for train in picked:
                    railway.sell(train)
                self.table.picked.clear()
                if self.chosen not in {train.name for train in railway.trains}:
                    self.chosen = NOTHING
                imgui.close_current_popup()
            imgui.same_line()
            if imgui.button("Keep them"):
                imgui.close_current_popup()
            imgui.end_popup()

    def _rename_button(self, train: Train, title: str) -> None:
        """A small pencil opening a box to name the train, or to give it back its route's
        name."""
        if kit.round_button(fa.ICON_FA_EDIT, "##rename", "Name this train", SMALL):
            self._naming = train.label or title
            imgui.open_popup("rename train")
        if not imgui.begin_popup("rename train"):
            return
        if imgui.is_window_appearing():
            imgui.set_keyboard_focus_here()
        imgui.set_next_item_width(260)
        entered, self._naming = imgui.input_text(
            "##name", self._naming, imgui.InputTextFlags_.enter_returns_true.value
        )
        if entered:
            train.label = self._naming.strip()
            imgui.close_current_popup()
        imgui.same_line()
        if imgui.button("Name it"):
            train.label = self._naming.strip()
            imgui.close_current_popup()
        imgui.begin_disabled(not train.label)
        if imgui.button("Use its route's name"):
            train.label = ""
            imgui.close_current_popup()
        imgui.end_disabled()
        tip("Called after its first and last stations and its category, as it was", disabled=True)
        imgui.end_popup()

    def _draw_train(
        self,
        railway: Railway,
        train: Train,
        supplies: Supplies,
        land: Land,
        route_map: RouteMap,
        picture: EnginePicture,
    ) -> None:
        titles = railway.titles()
        title = titles.get(train.name, train.name)
        left = imgui.get_cursor_pos_x()
        right = left + imgui.get_content_region_avail().x
        engine_icon(picture, train)
        imgui.same_line(0, 8)
        imgui.align_text_to_frame_padding()
        colored(BRASS, title)
        imgui.same_line(0, 4)
        self._rename_button(train, title)
        named = left + ICON_BOX[0] + imgui.calc_text_size(title).x + NAME_ROOM
        buttons = head_buttons_width(train)
        if named + buttons <= right:
            imgui.same_line(right - buttons)
        else:
            imgui.set_cursor_pos_x(max(imgui.get_cursor_pos_x(), right - buttons))
        first_button(train)
        imgui.same_line()
        upgrade_button(railway, train)
        imgui.same_line()
        sold = danger_button(SELL_LABEL)
        tip(f"Sell it for {dollars(ENGINES[train.engine].price * TRAIN_RESALE)}")
        if sold:
            railway.sell(train)
            self.chosen = NOTHING
            return
        upgrade_menu(railway, train)
        imgui.text_disabled(
            f"{ENGINES[train.engine].title}{DOT}{standing_text(railway, train, titles)}"
        )
        schedule = railway.schedules.of(train)
        if schedule is not None:
            self._draw_schedule_line(railway, train, schedule)
        imgui.separator()
        destination = railway.destination(train)
        onward = "" if destination is None else railway.name_of(destination)
        if warning := train_warning(railway, train):
            imgui.push_text_wrap_pos(0.0)
            colored(GONE, f"{fa.ICON_FA_EXCLAMATION_TRIANGLE}  {warning}")
            imgui.pop_text_wrap_pos()
        worths = self.worth(railway, train)
        ride = railway.ride(train, worths)
        self._draw_pulling(railway, train, worths, destination, onward)
        if ride is not None:
            _draw_tiles(railway, ride, onward)
            if imgui.tree_node_ex(f"The ride's bill###bill{train.name}"):
                self._draw_ride(ride, onward)
                imgui.tree_pop()
        imgui.spacing()
        map_width = imgui.get_content_region_avail().x * MAP_SHARE
        imgui.begin_child("route", (-map_width, 0))
        section("Its stops")
        route_map.good = _draw_calls(railway, train)
        imgui.end_child()
        imgui.same_line()
        imgui.begin_child("map", (0, 0), 0, MAP_FLAGS)
        route_map.draw(railway, train, land, supplies, [train], adding=False)
        imgui.end_child()
        if schedule is not None:
            railway.schedules.settle(schedule)

    def _draw_schedule_line(self, railway: Railway, train: Train, schedule: Schedule) -> None:
        """The schedule the train runs, in a list moving it to another, and a button showing it."""
        schedules = railway.schedules
        imgui.align_text_to_frame_padding()
        imgui.text_disabled("Schedule")
        imgui.same_line(0, 8)
        imgui.set_next_item_width(280)
        if imgui.begin_combo("##schedule", schedules.title(schedule)):
            for other in schedules.all:
                picked = imgui.selectable(
                    f"{schedules.title(other)}##{other.name}", other is schedule
                )
                inline_cars(carries(other, most=6))
                if picked[0] and other is not schedule:
                    schedules.join(train, other)
            imgui.end_combo()
        tip(
            "Move it to another schedule: it finishes its round first, then runs to that one's\n"
            "first stop, off the map for as long as the way there takes"
        )
        imgui.same_line()
        if imgui.button(f"{fa.ICON_FA_LIST}  Open schedule"):
            self.open_schedule(schedule.name)
            self._pick_tab = SCHEDULES
        if train.taken != (schedule.name, schedule.version) and train.away <= 0:
            imgui.same_line(0, 10)
            imgui.text_disabled("takes up the schedule's new stops after this round")

    @staticmethod
    def _draw_pulling(
        railway: Railway, train: Train, worths: list[float], destination: Cell | None, onward: str
    ) -> None:
        """The cars the train pulls now, each with its load, and what its cargo is worth."""
        waited: list[Car] = []
        if train.stops and not train.path:
            leaving = train.stops[(train.heading - 1) % len(train.stops)]
            waited = railway.calls.waited_for(train, leaving)
        if waited:
            imgui.dummy((1, LOCK_ROW))
        imgui.align_text_to_frame_padding()
        imgui.text_disabled("Pulling")
        if not train.cars:
            imgui.same_line()
            imgui.text_disabled("no cars")
        gathering = railway.calls.gathering(train)
        left = railway.calls.left_behind(train, leaving) if waited else []
        for index, (car, worth) in enumerate(zip(train.cars, worths, strict=True)):
            imgui.same_line(0, 4 if index else 12)
            if index in gathering:
                good, held, size = gathering[index][0]
                tooltip = gathering_tip(gathering[index])
                car_chip(f"pulled{index}", good, held, tooltip, size, gathering=True)
                caption_under(f"of {size:,.0f}")
                _lock_over(True)
                continue
            if any(car is each for each in left):
                tooltip = (
                    "Stays at the station unless the cars in front load something lighter: its "
                    "engine can't pull it full on top of them"
                )
                car_chip(f"pulled{index}", car.cargo, tooltip=tooltip)
                caption_under("stays")
                continue
            if car.dining:
                dining_chip(f"pulled{index}", "Dining car: carries nothing, costs its trips")
                caption_under(f"{tonnes_text(car.tonnes)} t")
                continue
            tooltip = (
                f"{car.good.value}: {car.load:.0f}/{car.capacity:.0f} "
                f"{unit_name(car.good, car.capacity)}, {tonnes_text(car.tonnes)} t"
            )
            if car.mix is not None:
                tooltip = f"{car.mix.value} car, now {tooltip}"
            if destination is not None and car.load >= 0.5:
                tooltip += f"\nWorth about {dollars(worth)} at {onward}"
            car_chip(f"pulled{index}", car.good, car.load, tooltip, car.capacity)
            caption_under(f"{tonnes_text(car.tonnes)} t")
            if any(car is other for other in waited):
                _lock_over(True)
        if destination is not None and any(car.load >= 0.5 for car in train.cars):
            imgui.same_line(0, 14)
            colored(BRASS, f"worth about {dollars(sum(worths))}")
            tip(
                f"What its cargo would earn if it were unloaded at {onward} now.\n{CARGO_WORTH}"
                f"\nCargo that came from {onward} only goes back into its stockpile."
            )
            imgui.same_line()
            imgui.text_disabled(f"at {onward}")
        if train.cars:
            imgui.same_line(0, 14)
            draw_tonnage(railway, train)
            caption_room()

    @staticmethod
    def _draw_ride(ride: Ride, onward: str) -> None:
        """The ride to the next stop as a bill: what the cargo earns there, less the fuel for
        the way and the trips of its loaded and empty cars."""
        imgui.text_disabled(f"Ride to {onward}, {ride.cells:.0f} cells")
        if imgui.begin_table("ride", 2, imgui.TableFlags_.sizing_fixed_fit.value):
            for label, amount, hint in ride_rows(ride):
                imgui.table_next_row()
                imgui.table_next_column()
                imgui.text_disabled(label)
                if hint:
                    tip(hint)
                imgui.table_next_column()
                colour = BRASS if amount >= 0 else GONE
                colored(colour, signed(amount))
            imgui.end_table()

    def _draw_sort_choice(self) -> None:
        """Which order the goods to load at each stop and those the next stop wants come in,
        the same in both."""
        imgui.align_text_to_frame_padding()
        imgui.text_disabled("Goods by")
        imgui.same_line()
        if toggle_button("wanted next", self.by_wanted, "The goods the next stop wants most first"):
            self.by_wanted = True
        imgui.same_line(0, 4)
        if toggle_button(
            "waiting here", not self.by_wanted, "The goods the most of waits here first"
        ):
            self.by_wanted = False
        imgui.same_line(0, 16)
        imgui.align_text_to_frame_padding()
        imgui.text_disabled("How cars load")
        imgui.same_line(0, 6)
        kit.guide_mark(LOADING_GUIDE, imgui.get_cursor_pos())

    def _draw_stops(
        self,
        railway: Railway,
        train: Train,
        supplies: Supplies,
        schedule: Schedule,
        riders: list[Train],
    ) -> None:
        """The stop cards of a schedule's stops through `train` standing in for it (_view), and
        a list adding one; under each stop's cars, how many of them `riders` take on."""
        self._editing, self._riders = schedule, riders
        width = imgui.get_content_region_avail().x
        for index, stop in enumerate(list(train.stops)):
            key = (train.name, index, round(width))
            low = imgui.get_cursor_screen_pos()
            height = self._card_heights.get(key)
            pointed_at = wants_any(f"cargo:{index}:", f"car:{index}:", f"locks:{index}")
            if (
                height is not None
                and not pointed_at
                and not imgui.is_rect_visible(low, (low.x + width, low.y + height))
            ):
                imgui.dummy((width, height))
                continue
            imgui.push_id(index)
            removed = self._draw_stop(railway, train, index, stop, supplies)
            imgui.pop_id()
            if removed:
                self._card_heights.clear()
                break
            self._card_heights[key] = imgui.get_item_rect_size().y
            carried = self._stop_dropped(index)
            if carried is not None:
                self._carry_stop(railway, train, carried, index)
                self._card_heights.clear()
                break
        choices = [s for s in railway.stations() if can_stop_at(train, s)]
        if not choices:
            imgui.text_disabled("Build stations to give it stops.")
            return
        imgui.set_next_item_width(220)
        if imgui.begin_combo("##add stop", f"{fa.ICON_FA_PLUS}  Add a stop"):
            for station in choices:
                if imgui.selectable(railway.name_of(station), False)[0]:
                    add_stop(train, station)
                spot(f"stop:{railway.name_of(station)}")
            imgui.end_combo()
        else:
            spot("add_stop")
        imgui.same_line()
        if len(train.stops) == 1:
            imgui.text_disabled("A schedule needs a second stop to run.")
        else:
            imgui.text_disabled("or click one on the map")

    def _draw_stop(
        self,
        railway: Railway,
        train: Train,
        index: int,
        stop: Stop,
        supplies: Supplies,
    ) -> bool:
        """One stop as a card: where it is, the cars the train takes on from it, the goods it
        has to load, and what the next stop wants; returns whether it was removed or moved."""
        with card("stop"):
            key = (train.name, index)
            opened = self._folded.setdefault(key, not stop.refuel_only)
            removed, toggled, moved = self._draw_stop_head(railway, train, index, stop, opened)
            if removed:
                self._folded = {k: v for k, v in self._folded.items() if k[0] != train.name}
            if removed or moved:
                return True
            engine = self._fuel_engine(train)
            leg = dict(railway.long_legs(train, engine)).get(index)
            if leg is not None:
                _warn(leg_warning(railway, train, index, leg, engine))
            onward = train.stops[train.onward(index)].cell
            if (
                not stop.refuel_only
                and any(cargo in TRAVELLERS for cargo in stop.cars)
                and railway.same_town(stop.cell, onward)
            ):
                _warn(no_one_boards(railway, railway.name_of(stop.cell), onward))
            if toggled:
                opened = not opened
                self._folded[key] = opened
            if opened and len(train.stops) == 1:
                self._draw_first_supply(railway, train, stop)
            elif opened:
                following = train.stops[train.onward(index)]
                if self._draw_refuel(railway, stop, following):
                    return False
                demand = railway.station_demand(following.cell)
                self._draw_cars(railway, train, index, stop, railway.name_of(following.cell))
                self._draw_last_ride(index, railway.name_of(following.cell))
                self._draw_offers(railway, train, index, stop, demand, supplies)
                imgui.align_text_to_frame_padding()
                _town_label(railway.name_of(following.cell), "demands", CARD_LABEL)
                imgui.same_line(CARD_LABEL)
                offers = self._offers(railway, train, index, stop, supplies)
                one_town = railway.same_town(stop.cell, following.cell)
                goods = [
                    offer.good
                    for offer in sort_offers(offers, demand, self.by_wanted)
                    if not (one_town and offer.good in TRAVELLERS)
                ]
                needs = needs_of(demand, goods)
                if self.by_wanted:
                    needs.sort(key=lambda need: -demand.record(need).left)
                wants = demand_flows(railway.station_goods(following.cell), demand)
                flows = [flow for need in needs for flow in wants if flow.key == need]
                pay = partial(unit_pay, railway, train, following.cell)
                draw_flows(flows, MET_FILL, demand_tip(pay), "none", gap=OFFER_GAP)
        return False

    def _draw_first_supply(self, railway: Railway, train: Train, stop: Stop) -> None:
        """What the only stop so far has to send on, on the cards its station's window shows it on:
        one pointed at shows on the map where it is wanted, for the player to choose the next stop
        by."""
        imgui.align_text_to_frame_padding()
        _town_label(railway.name_of(stop.cell), "supplies", CARD_LABEL)
        imgui.same_line(CARD_LABEL)

        def point_at(card: Flow) -> None:
            self._shown_map.good = Good(card.key.value)
            supply_tip(card)

        cards = self._supply_cards(railway, stop.cell)
        loads = [card for good, card in cards.items() if railway.can_carry(train, good)]
        imgui.begin_group()
        if loads:
            imgui.text_disabled("Point at a good to see on the map where it is wanted")
        draw_flows(loads, MADE_FILL, point_at, "nothing made or waiting here yet", gap=OFFER_GAP)
        imgui.end_group()

    def _fuel_engine(self, train: Train) -> str:
        """The engine whose fuel the stop cards warn of: of the schedule's trains the one with
        the smallest tank, as it is the first to stand, or one burning none; with no trains the
        engine standing in for the schedule (_view)."""
        if not self._riders:
            return train.engine
        tanked = [rider.engine for rider in self._riders if ENGINES[rider.engine].tank]
        return min(tanked, key=lambda name: ENGINES[name].tank, default=self._riders[0].engine)

    def _draw_stop_head(
        self, railway: Railway, train: Train, index: int, stop: Stop, opened: bool
    ) -> tuple[bool, bool, bool]:
        """A stop card's top line: a button folding the card away or opening it, the stop's
        number and name, when folded the cars it sends on, and buttons moving it up or down the
        route and removing it; returns whether the stop was removed, whether the card was folded
        or opened and whether the stop was moved."""
        right = imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x
        arrow = fa.ICON_FA_CARET_DOWN if opened else fa.ICON_FA_CARET_RIGHT
        what = "Fold this stop away" if opened else "Show this stop's cars and goods"
        toggled = kit.round_button(arrow, "##fold", what, SMALL)
        imgui.same_line(0, 6)
        imgui.align_text_to_frame_padding()
        grip = imgui.get_cursor_pos()
        imgui.text_disabled(f"{fa.ICON_FA_BARS}  {index + 1}")
        imgui.same_line(0, 10)
        _text_before(railway.name_of(stop.cell), right - HEAD_BUTTONS)
        self._stop_grip(railway, index, stop, grip)
        if stop.auto:
            tip("The game put this refuelling stop in; changing it sets them all by hand")
        if not opened and len(train.stops) > 1:
            following = railway.name_of(train.stops[train.onward(index)].cell)
            note = (
                ("refuels, set by the game" if stop.auto else "only refuels")
                if stop.refuel_only
                else f"{len(stop.cars)} {plural('car', len(stop.cars))} to {following}"
                + _locks_note(stop)
            )
            _note_before(note, right - HEAD_BUTTONS)
        imgui.same_line(right - HEAD_STEP * 3 - 22)
        if _small_toggle(f"{fa.ICON_FA_FIRE}##refuel", stop.refuel_only):
            self._set_by_hand(railway, stop)
            stop.refuel_only = not stop.refuel_only
        tip(
            "Only refuels here: on. Its cars ride on with their goods, passengers and mail"
            if stop.refuel_only
            else "Only refuel here: off. Click for a way longer than the engine carries fuel "
            "for: the train only takes on fuel here and goes on with its cars"
        )
        moved = False
        for step, icon, left, tip_text in (
            (-1, fa.ICON_FA_ARROW_UP, HEAD_STEP * 2 + 22, "Call here one stop earlier"),
            (1, fa.ICON_FA_ARROW_DOWN, HEAD_STEP + 22, "Call here one stop later"),
        ):
            imgui.same_line(right - left)
            other = index + step
            imgui.begin_disabled(not 0 <= other < len(train.stops))
            if kit.round_button(icon, f"##move{step}", f"{tip_text}, with its cars", SMALL):
                self._set_by_hand(railway, stop, train.stops[other])
                self._move_stop(train, index, other)
                moved = True
            imgui.end_disabled()
        imgui.same_line(right - 22)
        if kit.round_button(fa.ICON_FA_TIMES, "##remove stop", "Remove this stop", SMALL):
            self._set_by_hand(railway, stop)
            train.stops.pop(index)
            train.restart()
            return True, toggled, False
        return False, toggled, moved

    def _stop_grip(self, railway: Railway, index: int, stop: Stop, at: imgui.ImVec2Like) -> None:
        """Lets a stop card be picked up by its number and name, from `at` to the end of the
        item just drawn, and dropped on another to call there in its place (_stop_dropped)."""
        ends = imgui.get_item_rect_max().x - imgui.get_window_pos().x + imgui.get_scroll_x()
        imgui.set_cursor_pos(at)
        imgui.set_next_item_allow_overlap()
        imgui.invisible_button("##grip", (max(1.0, ends - at[0]), imgui.get_frame_height()))
        if imgui.is_item_hovered():
            imgui.set_mouse_cursor(imgui.MouseCursor_.hand.value)
        tip("Drag it onto another stop to change the order")
        if imgui.begin_drag_drop_source():
            imgui.set_drag_drop_payload_py_id(DROPPED_STOP, index)
            imgui.text(f"{index + 1}  {railway.name_of(stop.cell)}")
            imgui.end_drag_drop_source()

    @staticmethod
    def _stop_dropped(index: int) -> int | None:
        """Which stop was dropped on the card just drawn, the one at `index`, if one was: a
        bronze line shows above or below it where the stop held over it would go."""
        low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        if not imgui.begin_drag_drop_target():
            return None
        dropped = None
        held = imgui.get_drag_drop_payload_py_id()
        if held is not None and held.type == DROPPED_STOP and held.data_id != index:
            y = high.y + 2 if held.data_id < index else low.y - 2
            imgui.get_foreground_draw_list().add_rect_filled(
                (low.x, y - 1.5), (high.x, y + 1.5), color_u32(BRONZE)
            )
            flags = imgui.DragDropFlags_.accept_no_draw_default_rect.value
            found = imgui.accept_drag_drop_payload_py_id(DROPPED_STOP, flags)
            dropped = None if found is None else found.data_id
        imgui.end_drag_drop_target()
        return dropped

    def _carry_stop(self, railway: Railway, train: Train, index: int, to: int) -> None:
        """Puts the stop at `index` in the place of the one at `to`, those between moving up one,
        a swap with its neighbour at a time (_move_stop)."""
        self._set_by_hand(railway, *train.stops)
        step = 1 if to > index else -1
        for at in range(index, to, step):
            self._move_stop(train, at, at + step)

    def _move_stop(self, train: Train, index: int, other: int) -> None:
        """Swaps a stop with the one before or after it, cars, flags and folding and all, and
        sends the train back to its first stop."""
        stops = train.stops
        stops[index], stops[other] = stops[other], stops[index]
        here, there = (train.name, index), (train.name, other)
        folded_here, folded_there = self._folded.get(here), self._folded.get(there)
        for key, value in ((here, folded_there), (there, folded_here)):
            if value is None:
                self._folded.pop(key, None)
            else:
                self._folded[key] = value
        train.restart()

    def _set_by_hand(self, railway: Railway, *stops: Stop) -> None:
        """Sets the refuelling stops of the schedule drawn now by hand, once the player changes
        one the game put in."""
        if self._editing is not None and any(stop.auto for stop in stops):
            railway.schedules.set_manual(self._editing, True)

    @staticmethod
    def _draw_refuel(railway: Railway, stop: Stop, following: Stop) -> bool:
        """For a stop the train only refuels at (the flame on its top line), that its cars
        ride on; returns whether the stop is one."""
        if stop.refuel_only:
            imgui.text_disabled(
                f"{fa.ICON_FA_FIRE}  Only refuels: its cars ride on to "
                f"{railway.name_of(following.cell)}"
            )
        return stop.refuel_only

    def _draw_cars(
        self, railway: Railway, train: Train, index: int, stop: Stop, onward: str
    ) -> None:
        imgui.dummy((1, COPY_ROW + LOCK_ROW))
        imgui.align_text_to_frame_padding()
        _text_before(f"Cars to {onward}", CARD_LABEL, dim=True)
        imgui.same_line(CARD_LABEL)
        if stop.cars:
            _big_lock(stop)
            spot(f"locks:{index}")
        else:
            imgui.dummy((BIG_LOCK, 1))
        imgui.same_line(0, 10)
        left = imgui.get_cursor_pos_x()
        per_row = max(1, int((imgui.get_content_region_avail().x + 4) // (CHIP_SIZE[0] + 4)))

        def place(slot: int) -> None:
            if slot % per_row:
                imgui.same_line(0, 4)
            elif slot:
                caption_room()
                imgui.dummy((1, COPY_ROW + LOCK_ROW))
                imgui.set_cursor_pos_x(left)

        for car_index, (cargo, asked) in enumerate(stop.asked()):
            place(car_index)
            good = cargo.goods[0] if isinstance(cargo, Mix) else cargo
            generation = railway.car_generation(good, train.engine, asked)
            tonnes = railway.car_tonnes(cargo, train.engine, asked)
            if isinstance(cargo, Mix):
                tooltip = (
                    f"G{generation} car of {cargo.value}: takes whichever pays best at the next"
                    " stop. With its lock shut it waits for enough of one to fill it, and of several"
                    " takes first one the station is full of, then one it is"
                    f" {NEARLY_FULL:.0%} full of, then the best paid - click a good to take it off"
                    f"\nWeighs up to {tonnes_text(tonnes)} t full"
                )
            else:
                size = railway.car_capacity(cargo, train.engine, asked=asked)
                tooltip = (
                    f"G{generation} {cargo.value} car of {amount_of(cargo, size)} - click to remove"
                    f"\nWeighs {tonnes_text(tonnes)} t full"
                )
            tooltip += "\nDrag it to move it; drop a good on it to take either"
            dragged = _was_dragged()
            removed = False
            if isinstance(cargo, Mix):
                taken_off = mixed_chip(f"car{car_index}", cargo, tooltip=tooltip)
                if taken_off is not None and not dragged:
                    stop.cars[car_index] = without_good(cargo, taken_off)
                    train.cars_changed(index)
            else:
                removed = car_chip(f"car{car_index}", cargo, tooltip=tooltip) and not dragged
            moved = self._car_drag(railway, train, index, stop, car_index)
            spot(f"car:{index}:{car_index}")
            caption_under(f"{tonnes_text(tonnes)} t")
            _car_lock(stop, car_index)
            copied = len(stop.cars) < self._most_cars(railway, train) and _copy_over()
            if imgui.is_item_hovered() and isinstance(cargo, Good):
                self._shown_map.good = cargo
            if moved is not None:
                stop.move_car(*moved)
                train.cars_changed(index)
                break
            if copied:
                stop.copy_car(car_index, self._most_cars(railway, train))
                train.cars_changed(index)
                break
            if removed:
                stop.remove_car(car_index)
                train.cars_changed(index)
        for slot in range(len(stop.cars), self._slots(railway, train, stop)):
            place(slot)
            empty_car_slot()
            dropped = _good_dropped()
            if dropped is not None:
                asked = self._asked.get(train.name, 0)
                newest = railway.newest_generation(picker_good(train), train.engine)
                self._add_car(railway, train, stop, dropped, min(asked, newest))
                train.cars_changed(index)
                break
        if stop.cars:
            planned = railway.stop_tonnes(train, stop)
            if self._editing is not None:
                mixed = any(isinstance(cargo, Mix) for cargo in stop.cars)
                weight = f"{'up to ' if mixed else ''}{tonnes_text(planned)} t full"
                weight_tip = (
                    "What these cars weigh full. Each train takes them from the left while its\n"
                    "engine has room for them and can pull them, by what each really loads"
                )
            else:
                most_pull = tonnes_text(railway.max_pull(train.engine))
                weight = f"{tonnes_text(planned)} / {most_pull} t full"
                weight_tip = (
                    "What these cars weigh full, against the most its engine pulls;\n"
                    f"full, it runs at {speed_share(railway, train, planned):.0%} of its top speed"
                )
            style = imgui.get_style()
            tail = (
                imgui.calc_text_size("Clear").x
                + 2 * style.frame_padding.x
                + 10
                + imgui.calc_text_size(weight).x
            )
            right = imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x
            imgui.same_line(0, 10)
            if imgui.get_cursor_pos_x() + tail > right:
                imgui.new_line()
                caption_room()
                imgui.set_cursor_pos_x(left)
            imgui.align_text_to_frame_padding()
            if imgui.button("Clear"):
                stop.clear_cars()
                train.cars_changed(index)
            tip("Take every car off this stop")
            imgui.same_line(0, 10)
            imgui.text_disabled(weight)
            tip(weight_tip)
        caption_room()
        self._draw_taken(railway, stop)

    def _draw_last_ride(self, index: int, following: str) -> None:
        """What the last ride from a schedule's stop to the next earned, once one was made on its
        stops as they are."""
        schedule = self._editing
        if schedule is None or schedule.rides_version != schedule.version:
            return
        earned = schedule.rides.get(index)
        if earned is None:
            return
        imgui.align_text_to_frame_padding()
        imgui.text_disabled("Last ride")
        imgui.same_line(CARD_LABEL)
        colored(BRASS if earned >= 0 else GONE, dollars(earned))
        tip(
            f"What the last train's ride from here to {following} earned: its cargo's worth\n"
            "where it was unloaded, less its fuel and car trips"
        )

    def _slots(self, railway: Railway, train: Train, stop: Stop) -> int:
        """How many places for cars a stop card shows: its cars, and empty ones up to what the
        biggest engine of the schedule's trains pulls, or with none yet the engine standing in
        for it; a second row comes once trains pull more than fit in one."""
        engines = {rider.engine for rider in self._riders} or {train.engine}
        most = max(ENGINES[engine].cars for engine in engines)
        return min(self._most_cars(railway, train), max(len(stop.cars), most))

    def _most_cars(self, railway: Railway, train: Train) -> int:
        """How many cars a stop card takes: a schedule's as many as any engine pulls
        (MOST_CARS), a lone train's as many as its engine pulls."""
        return MOST_CARS if self._editing is not None else railway.most_cars(train)

    def _add_car(
        self, railway: Railway, train: Train, stop: Stop, cargo: Cargo, asked: int
    ) -> None:
        if self._editing is not None:
            railway.schedules.add_car(train, stop, cargo, asked)
        else:
            railway.add_car(train, stop, cargo, asked)

    def _car_drag(
        self, railway: Railway, train: Train, index: int, stop: Stop, car: int
    ) -> tuple[int, int] | None:
        """Lets the car chip just drawn be dragged to another place among its stop's cars, a
        bronze bar showing where it would go, and take a good dropped on it too
        (Railway.take_too); returns which car was dropped on it and where that one goes, if one
        was."""
        if imgui.begin_drag_drop_source():
            self._dragged = stop
            imgui.set_drag_drop_payload_py_id(DROPPED_CAR, car)
            draw_good_icon(
                imgui.get_window_draw_list(),
                stop.cars[car],
                imgui.get_cursor_screen_pos(),
                DRAG_ICON,
            )
            imgui.dummy((DRAG_ICON, DRAG_ICON))
            imgui.same_line(0, 6)
            imgui.text("Drop it where it should go")
            imgui.end_drag_drop_source()
        if not imgui.begin_drag_drop_target():
            return None
        moved = None
        low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        draw = imgui.get_foreground_draw_list()
        flags = imgui.DragDropFlags_.accept_no_draw_default_rect.value
        held = imgui.get_drag_drop_payload_py_id()
        if held is not None and held.type == DROPPED_CAR and self._dragged is stop:
            after = imgui.get_mouse_pos().x > (low.x + high.x) / 2
            x = high.x + 2 if after else low.x - 2
            draw.add_rect_filled((x - 1.5, low.y - 2), (x + 1.5, high.y + 2), color_u32(BRONZE))
            dropped = imgui.accept_drag_drop_payload_py_id(DROPPED_CAR, flags)
            if dropped is not None and dropped.data_id != car:
                to = car + after
                moved = (dropped.data_id, to - 1 if dropped.data_id < to else to)
        elif (
            held is not None
            and held.type == DROPPED_GOOD
            and railway.takes_too(train, stop, car, list(Good)[held.data_id])
        ):
            draw.add_rect(low, high, color_u32(BRONZE), 3.0, 2.5)
            dropped = imgui.accept_drag_drop_payload_py_id(DROPPED_GOOD, flags)
            good = None if dropped is None else list(Good)[dropped.data_id]
            weighed = self._editing is None
            if good is not None and railway.take_too(train, stop, car, good, weighed):
                train.cars_changed(index)
        imgui.end_drag_drop_target()
        return moved

    def _draw_taken(self, railway: Railway, stop: Stop) -> None:
        """Under a schedule's stop's cars, how many of them its trains take on, by engine, when
        some take fewer than all."""
        if self._editing is None or not stop.cars or not self._riders:
            return
        taken: dict[str, int] = {}
        for rider in self._riders:
            if rider.engine not in taken:
                taken[rider.engine] = railway.schedules.taken(rider, stop)
        if all(count == len(stop.cars) for count in taken.values()):
            return
        most = "at most " if any(isinstance(cargo, Mix) for cargo in stop.cars) else ""
        note = "; ".join(
            f"trains behind {ENGINES[engine].called} take {most}the first {count}"
            for engine, count in sorted(taken.items(), key=lambda pair: pair[1])
        )
        note = note[0].upper() + note[1:]
        imgui.set_cursor_pos_x(CARD_LABEL)
        imgui.push_text_wrap_pos(0.0)
        colored(GONE, note)
        imgui.pop_text_wrap_pos()
        tip(
            "A train takes a stop's cars from the left while its engine has room for them and\n"
            "can pull them full; the rest are for bigger engines. A car of several goods takes\n"
            "only one light enough for what the cars in front leave, or stays at the station"
        )

    def _draw_offers(
        self,
        railway: Railway,
        train: Train,
        index: int,
        stop: Stop,
        demand: StationDemand,
        supplies: Supplies,
    ) -> None:
        imgui.align_text_to_frame_padding()
        top = imgui.get_cursor_pos()
        _town_label(railway.name_of(stop.cell), "supplies", CARD_LABEL)
        imgui.set_cursor_pos((top.x, top.y + imgui.get_frame_height_with_spacing()))
        asked = self._draw_generation_picker(railway, train, index)
        under = imgui.get_cursor_pos_y()
        imgui.set_cursor_pos((CARD_LABEL, top.y))
        offers = self._offers(railway, train, index, stop, supplies)
        waiting_here = railway.station_goods(stop.cell)
        here, onward = railway.name_of(stop.cell), train.stops[train.onward(index)].cell
        one_town = railway.same_town(stop.cell, onward)
        if not offers:
            imgui.text_disabled("nothing made or waiting here yet")
            imgui.set_cursor_pos_y(under)
            return
        most = self._most_cars(railway, train)
        full = len(stop.cars) >= most
        spare = (
            math.inf
            if self._editing is not None
            else railway.max_pull(train.engine) - railway.stop_tonnes(train, stop)
        )

        def heavy(tonnes: float) -> bool:
            return tonnes > spare + EPSILON

        following = train.stops[train.onward(index)].cell
        brought = brought_in(railway, train, index)
        # What the station has only from the next stop, which pays nothing to have it back.
        back = {
            offer.good
            for offer in offers
            if offer.good not in brought and only_goes_back(waiting_here, offer, following)
        }
        offers = sort_offers(offers, demand, self.by_wanted)
        if self.by_wanted:
            offers.sort(key=lambda offer: offer.good in back)
        supply = self._supply_cards(railway, stop.cell)
        tiles = [
            replace(
                supply.get(offer.good)
                or Flow(offer.good, offer.waiting, 0.0, room=waiting_here.limit(offer.good)),
                car=railway.car_capacity(offer.good, train.engine, None, asked),
                by_train=brought.get(offer.good, 0.0),
            )
            for offer in offers
        ]
        left = imgui.get_cursor_pos_x()
        pitch = max((flow_size(goods)[0] for goods in tiles), default=CARD_WIDTH) + OFFER_GAP
        room = imgui.get_content_region_avail().x - unfold_room()
        per_row = max(1, int((room + OFFER_GAP) // pitch))
        # How far the tiles of a row stand aside for the one before them that is unfolded, and
        # where the row begins: lower where a tag stands out over one of them.
        aside = row_top = 0.0

        def place(slot: int) -> None:
            nonlocal row_top
            if slot and not slot % per_row:
                caption_room()
            next_good_slot(slot, left, per_row, gap=OFFER_GAP)
            if not slot % per_row:
                tagged = any(goods.tagged for goods in tiles[slot : slot + per_row])
                row_top = imgui.get_cursor_pos_y() + (TAG_ROOM if tagged else 0.0)
            imgui.set_cursor_pos((left + slot % per_row * pitch + aside, row_top))

        for number, (offer, goods) in enumerate(zip(offers, tiles, strict=True)):
            if not number % per_row:
                aside = 0.0
            place(number)
            returned = offer.good in back
            stays = one_town and offer.good in TRAVELLERS
            wanted = not (returned or stays) and wanted_next(demand, offer.good)
            tonnes = railway.car_tonnes(offer.good, train.engine, asked)
            blocked = full or heavy(tonnes)
            unpaid = returned or stays
            pay = 0.0 if unpaid else unit_pay(railway, train, following, offer.good)
            mixing = railway.can_carry(train, Mix((offer.good,)))
            if blocked:
                style = imgui.get_style()
                imgui.push_style_var(
                    imgui.StyleVar_.alpha.value, style.alpha * style.disabled_alpha
                )
            clicked = _offer_card(goods, wanted)
            aside += imgui.get_item_rect_size().x - flow_size(goods)[0]
            if blocked:
                imgui.pop_style_var()
            elif clicked and not _was_dragged():
                self._add_car(railway, train, stop, offer.good, asked)
                train.cars_changed(index)
            if mixing or not blocked:
                _good_drag(offer.good, mixing)
            spot(f"cargo:{index}:{offer.good.value}")
            if imgui.is_item_hovered():
                self._shown_map.good = offer.good
                before = railway.name_of(train.stops[train.before(index)].cell)
                nothing = (
                    no_one_boards(railway, here, following)
                    if stays
                    else f"All of it came from {railway.name_of(following)}, which pays nothing to "
                    "have it back"
                    if returned
                    else ""
                )
                _offer_tip(goods, pay, tonnes, before, nothing)
            caption_under(f"{pay_text(pay)} · {car_weight(tonnes)}")
        caption_room()

    def _offers(
        self, railway: Railway, train: Train, index: int, stop: Stop, supplies: Supplies
    ) -> list[Offer]:
        """The goods the train can take on at a stop: those made or waiting there, then those
        its cars bring in from the stop before that are not."""
        offers = [
            offer
            for offer in goods_to_load(railway, stop.cell, self.supplied(supplies, stop.cell))
            if railway.can_carry(train, offer.good)
        ]
        here = {offer.good for offer in offers}
        waiting_here = railway.station_goods(stop.cell)
        carried = [
            g for g in carried_in(train, index) if g not in here and railway.can_carry(train, g)
        ]
        return offers + [Offer(good, waiting_here.held(good), 0.0) for good in carried]

    def _draw_generation_picker(self, railway: Railway, train: Train, index: int) -> int:
        """A small list under the label of the goods to load, of the generations of cars that can be added: the
        newest its engine pulls, the default, or an older, smaller and lighter one; returns the
        one picked, 0 for the newest."""
        newest = railway.newest_generation(picker_good(train), train.engine)
        asked = min(self._asked.get(train.name, 0), newest)
        imgui.set_next_item_width(PICKER_WIDTH)
        shown = f"G{asked or newest}"
        if imgui.begin_combo(f"##cars{index}", shown):
            for generation in range(newest, 0, -1):
                label = f"G{generation} (newest)" if generation == newest else f"G{generation}"
                picked = (asked or newest) == generation
                if imgui.selectable(label, picked)[0]:
                    asked = 0 if generation == newest else generation
                    self._asked[train.name] = asked
            imgui.end_combo()
        tip(
            "The generation of the cars a click below adds: the newest by default, or an\n"
            "older one that holds less and weighs less, for light engines and hills"
        )
        return asked


def all_engines() -> list[tuple[Kind, list[str]]]:
    """Every engine in the game, grouped by what they are for, each group in the order they come
    on sale."""
    return [
        (kind, sorted(group, key=lambda name: (ENGINES[name].opens[1], name)))
        for kind, group in engines_by_kind(list(ENGINES))
    ]


def _offer_card(card: Flow, wanted: bool) -> bool:
    """A good to load as the station window's supply card, outlined in green when the next stop
    wants it; returns whether it was clicked."""
    return draw_flow(
        card, MADE_FILL, button=f"offer {card.key.value}", outline=GROWN if wanted else None
    )


def _warn(text: str) -> None:
    """A warning on a stop's card, wrapped at its edge."""
    imgui.push_text_wrap_pos(0.0)
    colored(GONE, f"{fa.ICON_FA_EXCLAMATION_TRIANGLE}  {text}")
    imgui.pop_text_wrap_pos()


def no_one_boards(railway: Railway, here: str, onward: Cell) -> str:
    """Why passengers and mail don't travel from a stop, called `here`, on to one of the same
    town."""
    return f"{here} and {railway.name_of(onward)} are one town: no passengers or mail travel between them"


def _offer_tip(card: Flow, pay: float, tonnes: float, before: str, nothing: str) -> None:
    """The good's supply card's tooltip, how much of it the train itself brings from the stop
    `before`, if any, and what a unit pays at the next stop, or why `nothing`, and what a full car
    weighs."""
    place_tip(gap=24.0)
    imgui.begin_tooltip()
    if category_tip():
        imgui.end_tooltip()
        return
    if card.only_by_train:
        imgui.text(card.key.value.capitalize())
        imgui.text_disabled("None at this station")
    else:
        supply_tip(card)
    if card.by_train > 0:
        imgui.text(f"This train brings up to {card.by_train:,.0f} from {before}")
        imgui.text_disabled("Add a car for it to carry on what this station has no use for")
    imgui.text_disabled(f"A full car weighs {car_weight(tonnes)}")
    if nothing:
        imgui.text_disabled(nothing)
    else:
        imgui.text_disabled(f"A unit pays {pay_text(pay)} at the next stop")
    imgui.end_tooltip()


def wanted_next(demand: StationDemand, good: Good) -> bool:
    """Whether the buildings round the next stop are still short this month of a need the good
    meets, as its want row shows."""
    return any(demand.record(need).left >= WANTED_LEFT for need in demand.meets(good))


def unit_pay(railway: Railway, train: Train, station: Cell, good: Good) -> float:
    """What a unit of a good pays unloaded at a station while its buildings want it: its
    freight, on its price list and with the station's facilities, an express's fare for
    passengers."""
    return pay_at(railway, station)(good) * railway.fare_factor(train, good)


def sort_offers(offers: list[Offer], demand: StationDemand, by_wanted: bool) -> list[Offer]:
    """The goods to load at a stop in the order the next stop uses most of them a month, or in
    the order the most of them waits at the stop, each order breaking its ties by the other."""
    if by_wanted:
        return sorted(offers, key=lambda o: (-demand.monthly_want(o.good), -o.waiting, -o.gathered))
    return sorted(offers, key=lambda o: (-o.waiting, -o.gathered, -demand.monthly_want(o.good)))


def speed_share(railway: Railway, train: Train, tonnes: float) -> float:
    """How much of its engine's top speed a train makes pulling `tonnes`."""
    most = railway.max_pull(train.engine)
    return 1.0 - ENGINES[train.engine].slowdown * min(1.0, tonnes / most)


def draw_tonnage(railway: Railway, train: Train) -> None:
    """What a train's cars weigh now against the most its engine pulls, how fast that lets it
    run."""
    most = railway.max_pull(train.engine)
    imgui.text_disabled(f"{tonnes_text(train.tonnes)} / {tonnes_text(most)} t")
    tip(
        f"What its cars weigh now, against the most its engine pulls;\nit runs at "
        f"{railway.pull(train):.0%} of its top speed, "
        f"{speed_share(railway, train, most):.0%} pulling the most"
    )


def head_buttons_width(train: Train) -> float:
    """How wide the Go first, Upgrade and Sell buttons are together at the right of a train's
    top line, so they end at its right edge."""
    style = imgui.get_style()
    labels = (first_label(train), UPGRADE_LABEL, SELL_LABEL)
    texts = sum(imgui.calc_text_size(label).x + 2 * style.frame_padding.x for label in labels)
    return texts + (len(labels) - 1) * style.item_spacing.x


UPGRADE_LABEL = f"{fa.ICON_FA_ARROW_UP}  Upgrade"
SELL_LABEL = f"{fa.ICON_FA_TRASH}  Sell"


def first_label(train: Train) -> str:
    return f"{fa.ICON_FA_FAST_FORWARD}  {'First in line' if train.first else 'Go first'}"


def first_button(train: Train) -> None:
    """The button that puts a running train first in every queue for the way on, or, once it
    is, says so."""
    imgui.begin_disabled(not train.path or train.first)
    if imgui.button(first_label(train)):
        train.first = True
    imgui.end_disabled()
    tip(FIRST_TIP, disabled=True)


def upgrade_button(railway: Railway, train: Train) -> None:
    """A button opening the menu of engines the train's engine can be swapped for, greyed out
    when there are none."""
    options = railway.engine_upgrades(train)
    imgui.begin_disabled(not options)
    if imgui.button(UPGRADE_LABEL):
        imgui.open_popup("upgrade engine")
    imgui.end_disabled()
    tip(
        "Swap its engine for a newer one, keeping its stops and cars;\n"
        f"the old engine goes towards the price at {share_of(TRAIN_RESALE)} what it cost"
        if options
        else "No newer engine of its line is on sale",
        disabled=True,
    )


def upgrade_menu(railway: Railway, train: Train) -> None:
    """The menu the upgrade button opens: each newer engine for this train, and for every train
    of its line with an older engine at once."""
    if not imgui.begin_popup("upgrade engine"):
        return
    for name in railway.engine_upgrades(train):
        engine = ENGINES[name]
        alike = railway.trains_to_upgrade(name)
        imgui.separator_text(engine.title)
        price = railway.swap_price(train, name)
        imgui.begin_disabled(not railway.finances.can_afford(price))
        if imgui.selectable(f"This train  {dollars(price)}##one{name}", False)[0]:
            railway.swap_engine(train, name)
        imgui.end_disabled()
        summary = "\n".join([engine_summary(engine), *wagons_note(railway, name)])
        tip(summary, disabled=True)
        if len(alike) > 1:
            prices = [railway.swap_price(t, name) for t in alike]
            total = sum(prices)
            imgui.begin_disabled(not railway.finances.can_afford(min(prices)))
            line = engine.line.value
            label = (
                f"All {len(alike)} {line} trains with older engines  {dollars(total)}##all{name}"
            )
            if imgui.selectable(label, False)[0]:
                railway.swap_all_engines(name)
            imgui.end_disabled()
            tip(f"{summary}\nAs many as the cash allows, in the order bought", disabled=True)
    imgui.end_popup()


def carries(schedule: Schedule, most: int = 4) -> list[tuple[Cargo, int]]:
    """The cargos a schedule takes on the most cars of over its round, most first, and how many
    cars of each."""
    counts = Counter(cargo for stop in schedule.own_stops() for cargo in stop.cars)
    return counts.most_common(most)


def _view(schedule: Schedule, engine: str) -> Train:
    """A train standing in for a schedule on the stop cards and the map: its stops are the
    schedule's, so what they change changes the schedule, and its engine sets how many cars
    and how much weight a stop can take."""
    return Train(schedule.name, stops=schedule.stops, engine=engine)


def _draw_calls(railway: Railway, train: Train) -> Good | None:
    """The stops the train calls at as it took them up from its schedule, to look at only: the
    one it heads for or stands at picked out, and the cars it takes on at each. Returns the good
    of a car hovered, to show on the map where it is wanted."""
    stops = train.stops
    if len(stops) < 2:
        imgui.text_disabled("Its schedule has no stops yet: open it to give it some.")
        return None
    hovered = None
    current = -1
    if train.away <= 0:
        current = (train.heading if train.path else train.heading - 1) % len(stops)
    flags = imgui.TableFlags_.row_bg.value | imgui.TableFlags_.borders_inner_h.value
    if not imgui.begin_table("calls", 3, flags):
        return None
    imgui.table_setup_column("#", imgui.TableColumnFlags_.width_fixed.value, 22)
    imgui.table_setup_column("Stop", imgui.TableColumnFlags_.width_stretch.value, 1.0)
    imgui.table_setup_column("Cars", imgui.TableColumnFlags_.width_stretch.value, 1.2)
    for index, stop in enumerate(stops):
        imgui.table_next_row(0, ROW_HEIGHT)
        middle = (ROW_HEIGHT - imgui.get_text_line_height()) / 2
        imgui.table_set_column_index(0)
        imgui.set_cursor_pos_y(imgui.get_cursor_pos_y() + middle)
        imgui.text_disabled(f"{index + 1}")
        imgui.table_set_column_index(1)
        imgui.set_cursor_pos_y(imgui.get_cursor_pos_y() + middle)
        name = railway.name_of(stop.cell)
        locked, cars = sum(stop.car_waits()), len(stop.cars)
        locks = f"{fa.ICON_FA_LOCK} " + (
            "all cars" if locked == cars else f"{locked} of {cars} cars"
        )
        # The words after the name are left out where the column is too narrow for them.
        gap, edge = 8.0, imgui.get_cursor_screen_pos().x + imgui.get_content_region_avail().x
        locking = gap + imgui.calc_text_size(locks).x if stop.wait_for_load else 0.0
        if index == current:
            here = "heading here" if train.path else "standing here"
            colored(BRASS, f"{fa.ICON_FA_TRAIN}  {name}")
            tip(f"The train is {here}")
            room = edge - imgui.get_item_rect_max().x - locking
            if gap + imgui.calc_text_size(here).x <= room:
                imgui.same_line(0, gap)
                imgui.text_disabled(here)
        else:
            imgui.text(name)
        if stop.wait_for_load:
            fits = locking <= edge - imgui.get_item_rect_max().x
            imgui.same_line(0, gap)
            imgui.text_disabled(locks if fits else fa.ICON_FA_LOCK)
            tip(
                "Waits here until every car is full"
                if locked == cars
                else f"Waits here until {locked} of its {cars} cars are full"
            )
        imgui.table_set_column_index(2)
        following = railway.name_of(stops[train.onward(index)].cell)
        if stop.refuel_only or not stop.cars:
            imgui.set_cursor_pos_y(imgui.get_cursor_pos_y() + middle)
            imgui.text_disabled("only refuels" if stop.refuel_only else "no cars")
        else:
            cargo = draw_cargo_counts(list(Counter(stop.cars).items()), f"to {following}")
            if isinstance(cargo, Good):
                hovered = cargo
    imgui.end_table()
    return hovered


def inline_cars(cars: list[tuple[Cargo, int]]) -> None:
    """Cargos on the line after the item just drawn, each as its icon and how many cars of it."""
    for cargo, count in cars:
        imgui.same_line(0, 8)
        imgui.dummy((icon_width(cargo, CAR_ICON), imgui.get_text_line_height()))
        low = imgui.get_item_rect_min()
        corner = (low.x, low.y + (imgui.get_text_line_height() - CAR_ICON) / 2)
        if isinstance(cargo, Mix):
            draw_good_icon(imgui.get_window_draw_list(), cargo, corner, CAR_ICON)
        else:
            draw_badged_icon(imgui.get_window_draw_list(), cargo, corner, CAR_ICON)
        imgui.same_line(0, 2)
        imgui.text_disabled(f"{count}")


def _draw_split(width: float) -> float | None:
    """The bar between a list and what is chosen in it, on the line after the list; returns the
    list's width dragged to, if it is being dragged."""
    imgui.same_line(0, 0)
    imgui.invisible_button("split", (SPLIT_WIDTH, imgui.get_content_region_avail().y))
    if imgui.is_item_hovered() or imgui.is_item_active():
        imgui.set_mouse_cursor(imgui.MouseCursor_.resize_ew)
    dragged = width + imgui.get_io().mouse_delta.x if imgui.is_item_active() else None
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    middle = (low.x + high.x) / 2
    imgui.get_window_draw_list().add_line((middle, low.y), (middle, high.y), color_u32(BORDER), 1.0)
    imgui.same_line(0, 0)
    return dragged


def list_width(room: float, dragged: float | None, share: float = LIST_SHARE) -> float:
    """How wide the table of trains is in a window this wide: as the player dragged it, or
    `share` of it, but never under LEAST_LIST nor leaving the chosen train under
    LEAST_TRAIN, unless the window is too narrow for both."""
    wanted = room * share if dragged is None else dragged
    return max(min(wanted, room - LEAST_TRAIN - SPLIT_WIDTH), min(LEAST_LIST, room / 2))


def _centered_hint(text: str) -> None:
    width, height = imgui.get_content_region_avail()
    size = imgui.calc_text_size(text)
    imgui.set_cursor_pos(
        (
            imgui.get_cursor_pos_x() + max(0.0, (width - size.x) / 2),
            imgui.get_cursor_pos_y() + height / 2 - size.y,
        )
    )
    imgui.text_disabled(text)


def _draw_tiles(railway: Railway, ride: Ride, onward: str) -> None:
    """The ride to the next stop in three tiles side by side, the network's upkeep on hover."""
    stations, track = railway.network_upkeep()
    upkeep = (
        f"\n\nNot counted in any one ride: the whole network's upkeep, stations "
        f"{dollars(stations)}, track {dollars(track)} and crews {dollars(railway.crew_wages())} a month"
    )
    gap = 8.0
    width = (imgui.get_content_region_avail().x - 2 * gap) / 3
    for number, (label, amount, hint) in enumerate(ride_tiles(ride, onward)):
        if number:
            imgui.same_line(0, gap)
        tile(label, signed(amount), BRASS if amount >= 0 else GONE, width)
        tip(hint + upkeep)


def _locks_note(stop: Stop) -> str:
    locked = sum(stop.car_waits())
    if not locked:
        return ""
    return ", all wait to fill" if locked == len(stop.cars) else f", {locked} wait to fill"


def _big_lock(stop: Stop) -> None:
    """The lock at the head of a stop's cars, having the train wait there for them all to fill
    or for none; a bronze ring round it shows how many of them it waits for."""
    cars = len(stop.cars)
    locked = sum(stop.car_waits())
    icon = fa.ICON_FA_UNLOCK if not locked else fa.ICON_FA_LOCK
    imgui.set_cursor_pos_y(imgui.get_cursor_pos_y() + (CHIP_SIZE[1] - BIG_LOCK) / 2)
    if locked == cars:
        what = (
            "Waits here until every car is full, however long that takes. Click to let them "
            "all leave with what is ready"
        )
    elif locked:
        what = (
            f"Waits here until {locked} of its {cars} cars are full, the ones with a shut "
            "lock over them; the others load what comes meanwhile. Click to wait for every car"
        )
    else:
        what = (
            "Leaves with what is ready: no car waits to fill. Click to wait here until every "
            "car is full, or lock single cars over them"
        )
    if kit.round_button(icon, "##all locks", what, BIG_LOCK, on=locked == cars):
        stop.wait_for_load = locked != cars
    if 0 < locked < cars:
        low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        draw = imgui.get_window_draw_list()
        centre = imgui.ImVec2((low.x + high.x) / 2, (low.y + high.y) / 2)
        start = -math.pi / 2
        draw.path_arc_to(centre, BIG_LOCK / 2 + 2.5, start, start + math.tau * locked / cars, 32)
        draw.path_stroke(color_u32(BRONZE_LIGHT), thickness=3.0)
    caption_under("all" if locked == cars else f"{locked} of {cars}" if locked else "none")


def _car_lock(stop: Stop, car: int) -> None:
    """The lock over the car chip just drawn, having the train wait at the stop for that car to
    fill or not when clicked."""
    locked = stop.waits_for(car)
    clicked = _lock_over(
        locked,
        "Waits here for this car to fill. Click to let it leave with what is ready"
        if locked
        else "Leaves with what is ready in this car. Click to wait here for it to fill",
    )
    if clicked:
        stop.set_wait(car, not locked)


def _copy_over() -> bool:
    """A small plus over the lock of the car chip just drawn; returns whether it was clicked, to add
    another car like it."""
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    foot = low.y - LOCK_ROW - 3
    top, bottom = (low.x, foot - COPY_ROW), (high.x, foot - 1)
    hovered = imgui.is_window_hovered() and imgui.is_mouse_hovering_rect(top, bottom)
    draw = imgui.get_window_draw_list()
    middle = ((low.x + high.x) / 2, foot - COPY_ROW / 2)
    if hovered:
        draw.add_circle_filled(middle, COPY_ROW / 2, color_u32(BRONZE), 20)
        imgui.set_tooltip("Add another car like this one")
    colour = GUNMETAL if hovered else (*MUTED[:3], 0.8)
    _centred_glyph(draw, fa.ICON_FA_PLUS, middle, COPY_ICON, colour)
    return hovered and imgui.is_mouse_clicked(0)


def _lock_over(locked: bool, what: str = "") -> bool:
    """A small lock over the car chip just drawn, shut on a bronze pad for a car the train waits
    to fill, open and faint for one it leaves with as it is; with `what` to say on hover, it can
    be clicked, and returns whether it was."""
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    top = (low.x, low.y - LOCK_ROW - 3)
    bottom = (high.x, low.y - 1)
    hovered = imgui.is_window_hovered() and imgui.is_mouse_hovering_rect(top, bottom)
    lit = hovered and bool(what)
    draw = imgui.get_window_draw_list()
    middle = ((low.x + high.x) / 2, top[1] + LOCK_ROW / 2 + 1)
    if locked:
        draw.add_circle_filled(middle, LOCK_ROW / 2 + 1, color_u32(BRONZE_DARK), 20)
        draw.add_circle_filled(
            middle, LOCK_ROW / 2 - 0.5, color_u32(BRONZE_LIGHT if lit else BRONZE), 20
        )
    icon = fa.ICON_FA_LOCK if locked else fa.ICON_FA_UNLOCK
    size = imgui.get_font_size() * (0.66 if locked else 0.78)
    colour = GUNMETAL if locked else (BRONZE_DARK if lit else (*MUTED[:3], 0.7))
    _centred_glyph(draw, icon, middle, size, colour)
    if not hovered:
        return False
    imgui.set_tooltip(what or "The train waits here for this car to fill")
    return bool(what) and imgui.is_mouse_clicked(0)


def _centred_glyph(
    draw: imgui.ImDrawList, icon: str, centre: tuple[float, float], size: float, colour: Rgba
) -> None:
    """Draws an icon's glyph `size` big with the middle of what it shows at `centre`, rather
    than the middle of the line of text it would stand on."""
    baked = imgui.get_font_baked()
    glyph = baked.find_glyph(ord(icon))
    scale = size / baked.size
    corner = (
        centre[0] - (glyph.x0 + glyph.x1) / 2 * scale,
        centre[1] - (glyph.y0 + glyph.y1) / 2 * scale,
    )
    draw.add_text(imgui.get_font(), size, corner, color_u32(colour), icon)


def _was_dragged() -> bool:
    """Whether the mouse moved far enough while pressed for its click to be a drag."""
    io = imgui.get_io()
    return io.mouse_drag_max_distance_sqr[0] > io.mouse_drag_threshold**2


def _good_dropped() -> Good | None:
    """The good dropped on the empty place for a car just drawn, if one was: a bronze frame shows
    round the place while a good is held over it."""
    if not imgui.begin_drag_drop_target():
        return None
    good = None
    held = imgui.get_drag_drop_payload_py_id()
    if held is not None and held.type == DROPPED_GOOD:
        low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        imgui.get_foreground_draw_list().add_rect(low, high, color_u32(BRONZE), 3.0, 2.5)
        flags = imgui.DragDropFlags_.accept_no_draw_default_rect.value
        dropped = imgui.accept_drag_drop_payload_py_id(DROPPED_GOOD, flags)
        good = None if dropped is None else list(Good)[dropped.data_id]
    imgui.end_drag_drop_target()
    return good


def _good_drag(good: Good, mixing: bool) -> None:
    """Lets the offer chip just drawn be dragged onto an empty place for a new car of its good or,
    with cars of several goods (`mixing`), onto a car for that one to take it too."""
    if not imgui.begin_drag_drop_source():
        return
    imgui.set_drag_drop_payload_py_id(DROPPED_GOOD, list(Good).index(good))
    draw_good_icon(imgui.get_window_draw_list(), good, imgui.get_cursor_screen_pos(), DRAG_ICON)
    imgui.dummy((DRAG_ICON, DRAG_ICON))
    imgui.same_line(0, 6)
    imgui.text(
        f"Drop it on an empty place for a car of {good.value}"
        + (", or on a car to let it take that too" if mixing else "")
    )
    imgui.end_drag_drop_source()


def _small_toggle(label: str, on: bool) -> bool:
    """A small round button lit bronze while `on`; returns whether it was clicked."""
    icon, _, key = label.partition("##")
    return kit.round_button(icon, f"##{key}", size=SMALL, on=on)


def _text_before(text: str, limit: float, dim: bool = False) -> None:
    """Text on the current line, `dim` if asked, cut short with an ellipsis where it would run
    past `limit`, named in full on hover once cut."""
    write = imgui.text_disabled if dim else imgui.text
    room = limit - 8 - imgui.get_cursor_pos_x()
    if imgui.calc_text_size(text).x <= room:
        write(text)
        return
    shown = text
    while len(shown) > 1 and imgui.calc_text_size(shown + "...").x > room:
        shown = shown[:-1]
    write(shown.rstrip() + "...")
    tip(text)


def _town_label(town: str, does: str, limit: float) -> None:
    """What a row of a stop card shows, as "Ashford supplies", dim on the current line: a long
    name is cut short where the label would run past `limit` and named in full on hover."""
    room = limit - 8 - imgui.get_cursor_pos_x()
    shown = town
    while len(shown) > 1 and imgui.calc_text_size(f"{shown}... {does}").x > room:
        if shown == town and imgui.calc_text_size(f"{town} {does}").x <= room:
            break
        shown = shown[:-1]
    imgui.text_disabled(f"{town if shown == town else shown.rstrip() + '...'} {does}")
    if shown != town:
        tip(town)


def _note_before(note: str, limit: float) -> None:
    """A dim note on the current line, left out if it would run past `limit`."""
    imgui.same_line()
    imgui.align_text_to_frame_padding()
    if imgui.get_cursor_pos_x() + imgui.calc_text_size(note).x < limit - 8:
        imgui.text_disabled(note)
