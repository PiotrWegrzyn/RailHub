"""What a click on the map does with the build tool chosen (railroads.ui.build_menu): building,
laying track, bulldozing and moving stations through the game (railroads.sim.game), the price
note for the cell under the pointer, and the planned track shown once the pointer rests."""

import time
from typing import TYPE_CHECKING

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.constructions import Facility, Track
from railroads.sim.demolition import BulldozeFilter
from railroads.sim.grids import Cell
from railroads.sim.routes import Route, cuts_track, plan_route_steps, station_way
from railroads.sim.steps import Steps, finish
from railroads.ui import kit
from railroads.ui.build_menu import PRICED_TOOLS, Tool, moving_note, taking_down_note
from railroads.ui.sound import play
from railroads.ui.theme import DOT
from railroads.words import counted, dollars, plural

if TYPE_CHECKING:
    from railroads.sim.game import Outcome
    from railroads.ui.map_view import MapView

# How long the pointer must rest on a cell, in seconds, before the track planned to it is shown.
PREVIEW_REST_S = 0.12
# How long planning the previewed track may take of each frame, in seconds; a long route is
# planned over several frames rather than stalling one.
PREVIEW_STEP_S = 0.006
_UNFINISHED = object()
# What the station tool says anywhere but in the cell the tutorial wants the station in.
LOCKED_CELL = "Locked: this step of the tutorial opens only what it marks."
MARKED_ONLY = "Not here: this step wants the track between the marked cells."
ONLY_THERE = "Not here: this step wants the station in the marked cell."
CUTS_TRACK = (
    "It cuts the track here: a station's track runs straight, so only its ends stay joined."
)
# The window asking before a station trains call at is taken down.
TAKE_DOWN_POPUP = "Take the station down?###take down"
TAKE_DOWN_WIDTH = 380.0


def _work_on[T](steps: Steps[T], seconds: float) -> T | object:
    """Takes steps for about `seconds`, at least one; returns what they came to, or
    _UNFINISHED."""
    until = time.perf_counter() + seconds
    while True:
        try:
            next(steps)
        except StopIteration as done:
            return done.value
        if time.perf_counter() >= until:
            return _UNFINISHED


class MapTools:
    def __init__(self, view: MapView) -> None:
        self._view = view
        # The cell the pointer rests on while laying track, and since when, so the planned route
        # is worked out only once it stops there.
        self._resting_on: Cell | None = None
        self._resting_since = 0.0
        # The track being planned to the cell the pointer rests on, a few steps a frame, and
        # what it is planned for (_track_wanted).
        self._planning: tuple[tuple[object, ...], Steps[Route | None]] | None = None
        # The station trains call at that the player clicked with the bulldozer, until they say
        # whether it goes.
        self.asked: Cell | None = None

    def click(self, cell: Cell) -> None:
        view = self._view
        build, game = view.build, view.game
        match build.tool:
            case Tool.NONE if not view.opens(cell):
                build.say(LOCKED_CELL)
            case Tool.NONE:
                station = view.station_of(cell)
                if station is not None:
                    view.glance_at(station)
                else:
                    view.open_cell(cell)
            case Tool.TRACK if build.track_only is not None and cell not in build.track_only:
                build.say(MARKED_ONLY)
            case Tool.STATION if (only := self._elsewhere(cell)) is not None:
                build.say(ONLY_THERE)
                if not view.in_sight(only):
                    view.look_at(only)
            case Tool.STATION:
                done = game.build_station(cell, self.station_ends(cell))
                if self._said(done, "station"):
                    view.buildings_changed(done.changed)
            case Tool.BULLDOZE:
                if self._calling(cell) and game.clearing_quote(cell).price is not None:
                    self.asked = cell
                else:
                    self._bulldoze(cell)
            case Tool.MOVE_STATION:
                self._move_station(cell)
            case Tool.ADD_PLATFORM:
                self._add_platform(cell)
            case Tool.ADD_FACILITY:
                self._add_facility(cell)
            case Tool.TRACK:
                if build.track_from is None:
                    build.track_from = cell
                    build.say("Now click where the track goes.")
                    return
                planned = self._planned(cell)
                done = game.lay_track(
                    build.track_from,
                    cell,
                    build.track_width,
                    build.electric,
                    build.maglev,
                    planned,
                    build.bridge,
                )
                if not self._said(done, "track"):
                    return
                view.buildings_changed(done.changed)
                build.track_from = cell
                build.preview, build.preview_to = None, None

    def _elsewhere(self, cell: Cell) -> Cell | None:
        """The cell the tutorial wants the station in, if it wants it in another than this one."""
        only = self._view.build.station_only
        return None if only == cell else only

    def _said(self, done: Outcome, sound: str = "track") -> bool:
        """Tells the player how a build went, with its sound if it was done; whether it was."""
        self._view.build.say(done.message)
        if done.ok:
            play(sound)
        return done.ok

    def _calling(self, cell: Cell) -> int:
        """How many trains call at the station the bulldozer would take down in the cell."""
        view = self._view
        station = view.constructions.station_at(cell)
        if view.build.bulldoze_only == BulldozeFilter.TRACKS or station is None or station.main:
            return 0
        railway = view.railway
        schedules = {
            schedule.name
            for schedule in railway.schedules.all
            if any(stop.cell == cell for stop in schedule.stops)
        }
        return sum(
            train.schedule in schedules or any(stop.cell == cell for stop in train.stops)
            for train in railway.trains
        )

    def _spent_on(self, station: Cell, one: str, many: str) -> str:
        """What was spent on a station and is gone with it, in words, and what becomes of it by
        how many things it is: "level 3, two storage upgrades and one platform go"; "" for a
        station as it was built."""
        view = self._view
        level = view.railway.level(station)
        counts = {
            "storage upgrade": view.railway.station_goods(station).storage,
            "platform": len(view.constructions.platforms(station)),
            "facility": len(view.railway.facilities_at(station)),
        }
        parts = [f"level {level}"] if level > 1 else []
        parts += [f"{counted(n)} {plural(what, n)}" for what, n in counts.items() if n]
        if not parts:
            return ""
        single = len(parts) == 1 and (level > 1 or 1 in counts.values())
        listed = parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} and {parts[-1]}"
        return f"{listed} {one if single else many}"

    def _lost(self, cell: Cell) -> str:
        """What taking down the station in the cell loses: its trains' stop there and all that was
        spent on raising it; "" where the bulldozer takes no station."""
        view = self._view
        station = view.constructions.station_at(cell)
        if view.build.bulldoze_only == BulldozeFilter.TRACKS or station is None:
            return ""
        if station.main:
            return f"Takes down a platform of {view.railway.name_of(station.main)}."
        calling, spent = self._calling(cell), self._spent_on(cell, "goes", "go")
        stop = (
            f": {counted(calling)} {plural('train', calling)} "
            f"{'calls' if calling == 1 else 'call'} there"
            if calling
            else ""
        )
        gone = f" Its {spent} too." if spent else ""
        return f"Takes down {view.railway.name_of(cell)}{stop}.{gone}"

    def draw_asking(self) -> None:
        """The window asking before a station trains call at is taken down."""
        if self.asked is None:
            return
        if not imgui.is_popup_open(TAKE_DOWN_POPUP):
            imgui.open_popup(TAKE_DOWN_POPUP)
        shown, still_open = kit.begin_dialog(TAKE_DOWN_POPUP, fa.ICON_FA_TRASH, TAKE_DOWN_WIDTH)
        if not shown:
            return
        price = self._view.game.clearing_quote(self.asked).price or 0.0
        imgui.text_wrapped(
            f"{self._lost(self.asked)} The stop there and the cars set at it go from every schedule."
        )
        imgui.spacing()
        if kit.danger_button(f"Take it down for {dollars(price)}"):
            self._bulldoze(self.asked)
            self.asked = None
            imgui.close_current_popup()
        imgui.same_line()
        if kit.button("Keep it") or imgui.is_key_pressed(imgui.Key.escape) or not still_open:
            self.asked = None
            imgui.close_current_popup()
        kit.end_dialog()

    def _bulldoze(self, cell: Cell) -> None:
        view = self._view
        done = view.game.bulldoze(cell, view.build.bulldoze_only)
        if not self._said(done, "bulldoze"):
            return
        if view.station_window.station == cell:
            view.station_window.station = None
        view.buildings_changed(done.changed)

    def _move_station(self, cell: Cell) -> None:
        view = self._view
        build = view.build
        if build.moving is None:
            build.say("The station can't go there.")
            return
        moving = build.moving
        done = view.game.move_station(moving, cell, self.station_ends(cell))
        if not self._said(done, "station"):
            return
        view.summaries.station_moved(moving, cell)
        build.choose(Tool.NONE)
        view.station_window.station = cell
        view.buildings_changed(done.changed)

    def _add_platform(self, cell: Cell) -> None:
        view = self._view
        build = view.build
        if build.moving is None:
            return
        station = build.moving
        done = view.game.add_platform(station, cell, self.station_ends(cell))
        if not self._said(done):
            return
        view.buildings_changed(done.changed)
        if view.railway.platforms_left(station):
            build.say(f"{done.message} Click where the next one goes.")
            return
        build.choose(Tool.NONE)

    def _add_facility(self, cell: Cell) -> None:
        view = self._view
        build = view.build
        if build.moving is None or build.facility is None:
            return
        ends = self.station_ends(cell) if build.placing_track else None
        done = view.game.add_facility(build.moving, build.facility, cell, ends)
        if not self._said(done):
            return
        view.buildings_changed(done.changed)
        build.choose(Tool.NONE)

    def start_adding_facility(self, station: Cell, facility: Facility) -> None:
        """Lets the next click choose where a facility beside a station goes."""
        build = self._view.build
        build.choose(Tool.ADD_FACILITY)
        build.moving, build.facility = station, facility
        build.say(f"Where does the {facility.value} go?")

    def start_adding_platform(self, station: Cell) -> None:
        """Lets the next click choose where a station's new platform goes."""
        build = self._view.build
        build.choose(Tool.ADD_PLATFORM)
        build.moving = station
        build.say("Where does the new platform go?")

    def start_moving(self, station: Cell) -> None:
        """Lets the next click choose where a station goes."""
        build = self._view.build
        build.choose(Tool.MOVE_STATION)
        build.moving = station
        build.say("Where does the station go?")

    def station_ways(self) -> list[tuple[int, int]]:
        """Every way a station's track can run through its cell, turning round in order."""
        grid = self._view.constructions.tile_map.grid
        count = len(grid.track_points())
        ends = grid.track_ends()
        return [(a, (a + count // 2) % count) for a in ends if a < (a + count // 2) % count]

    def station_ends(self, cell: Cell) -> tuple[int, int]:
        """The way a station placed in the cell would run: as the player turned it, or else the
        way it takes there by itself (railroads.sim.routes.station_way)."""
        build = self._view.build
        if build.station_turn is None:
            return station_way(self._view.constructions, cell)
        ways = self.station_ways()
        return ways[build.station_turn % len(ways)]

    def turn_station(self, cell: Cell | None, by: int = 1) -> None:
        """Turns the station being placed `by` ways on, back for a negative number."""
        ways = self.station_ways()
        current = self.station_ends(cell) if cell is not None else ways[-1]
        self._view.build.station_turn = (ways.index(current) + by) % len(ways)

    def _hover_warning(self, cell: Cell) -> str:
        """What a click with the chosen tool there would lose the player: a station and what was
        spent on it, or track cut in two."""
        build = self._view.build
        if build.tool == Tool.BULLDOZE:
            return self._lost(cell)
        lines = []
        if build.tool == Tool.MOVE_STATION and build.moving is not None:
            spent = self._spent_on(build.moving, "doesn't", "don't")
            if spent:
                name = self._view.railway.name_of(build.moving)
                lines.append(f"{name}'s trains and goods go with it; its {spent}.")
        if build.placing_track and cuts_track(
            self._view.constructions, cell, self.station_ends(cell)
        ):
            lines.append(CUTS_TRACK)
        return "\n".join(lines)

    def update_hover_note(self, cell: Cell | None) -> None:
        """What the chosen tool would cost in the cell under the mouse, and lose the player."""
        self._note_price(cell)
        build = self._view.build
        priced = cell is not None and build.tool in PRICED_TOOLS and build.hover_note
        refused = build.hover_note.startswith("Not here")
        build.hover_warning = self._hover_warning(cell) if priced and not refused else ""

    def _note_price(self, cell: Cell | None) -> None:
        build, game = self._view.build, self._view.game
        if cell is None or build.tool not in PRICED_TOOLS:
            build.hover_note = ""
            return
        if build.tool == Tool.BULLDOZE:
            tracks = build.bulldoze_only == BulldozeFilter.TRACKS
            clearing = game.clearing_quote(cell, build.bulldoze_only)
            if clearing.price is None:
                build.hover_note = clearing.problem if tracks else ""
                return
            build.hover_note = (
                f"{'Taking up the track' if tracks else 'Clearing'} {dollars(clearing.price)}"
                f"{taking_down_note(clearing.moved, clearing.angering)}"
            )
            return
        if build.tool == Tool.ADD_FACILITY:
            if build.moving is None or build.facility is None:
                build.hover_note = ""
                return
            quote = game.facility_quote(build.moving, build.facility, cell)
            name = build.facility.value.capitalize()
            price = dollars(game.railway.facility_price(build.facility))
            build.hover_note = (
                f"Not here: {quote.problem}"
                if quote.price is None
                else f"{name} here for {price}"
                + (
                    f"{DOT}clearing {dollars(quote.price)}{moving_note(quote.moved, quote.angering)}"
                    if quote.price
                    else ""
                )
            )
            return
        if build.tool == Tool.ADD_PLATFORM:
            platform = game.platform_quote(cell)
            build.hover_note = (
                f"Not here: {platform.problem}"
                if platform.price is None and platform.problem
                else "Not here"
                if platform.price is None
                else f"Platform {dollars(platform.price)}"
                f"{moving_note(platform.moved, platform.angering)}"
            )
            return
        if build.tool == Tool.STATION and self._elsewhere(cell) is not None:
            build.hover_note = ONLY_THERE
            return
        quote = game.station_quote(cell)
        build.hover_note = (
            f"Not here: {quote.problem}"
            if quote.price is None
            else f"Station {dollars(quote.price)}"
            + (
                f"{DOT}{dollars(quote.site)} of it clearing"
                f"{moving_note(quote.moved, quote.angering)}"
                if quote.site
                else ""
            )
        )

    def _planned(self, cell: Cell) -> Route | None:
        """The route already planned, or being planned, for track to `cell` as the tool lays it
        now, if there is one."""
        build, wanted = self._view.build, self._track_wanted(cell)
        if build.preview_for == wanted:
            return build.preview
        if self._planning is not None and self._planning[0] == wanted:
            steps, self._planning = self._planning[1], None
            return finish(steps)
        return None

    def _track_wanted(self, cell: Cell) -> tuple[object, ...]:
        """What track from where it starts to `cell` would be planned for, so a route planned
        for the same is laid as it is."""
        build = self._view.build
        return (
            build.track_from,
            cell,
            build.track_width,
            build.electric,
            build.maglev,
            build.bridge,
            build.bridges_open,
            self._view.constructions.version,
        )

    def update_preview(self, cell: Cell | None) -> None:
        build, constructions = self._view.build, self._view.constructions
        if build.placing_track and cell is not None:
            build.preview = Route([cell], [Track(cell, self.station_ends(cell))], 0.0)
            build.preview_to, build.preview_price = cell, None
            return
        if build.tool != Tool.TRACK or build.track_from is None or cell is None:
            build.preview, build.preview_to = None, None
            return
        if cell != build.preview_to:
            now = imgui.get_time()
            if self._resting_on != cell:
                self._resting_on, self._resting_since = cell, now
            if now - self._resting_since < PREVIEW_REST_S:
                return
            wanted = self._track_wanted(cell)
            if self._planning is None or self._planning[0] != wanted:
                steps = plan_route_steps(
                    constructions,
                    build.track_from,
                    cell,
                    build.track_width,
                    build.electric,
                    build.maglev,
                    self._view.game.bridging(build.bridge),
                    self._view.game.anger.value,
                )
                self._planning = wanted, steps
            route = _work_on(self._planning[1], PREVIEW_STEP_S)
            if route is _UNFINISHED:
                return
            self._planning = None
            build.preview_to, build.preview_for, build.preview = cell, wanted, route
            quote = None if route is None else self._view.game.track_quote(route)
            build.preview_price = None if quote is None else quote.price
            build.preview_cells = 0 if quote is None else quote.cells
            build.preview_moved = 0 if quote is None else quote.moved
            build.preview_angering = 0 if quote is None else quote.angering
