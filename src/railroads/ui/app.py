import gc
import sys
import time
from collections.abc import Callable
from concurrent.futures import Future

import numpy as np
from imgui_bundle import hello_imgui, imgui

from railroads import channel
from railroads.land import buy_lot_steps, lot_middle
from railroads.newgame import make_game_steps, place_map
from railroads.saves import (
    ReusedMemory,
    SavedGame,
    SaveError,
    Saves,
    Snapshot,
    is_milestone_year,
    milestone_name,
    snapshot,
    snapshot_steps,
)
from railroads.settings import MapChoice, Settings
from railroads.sim.clock import (
    MONTHS_PER_YEAR,
    GameClock,
)
from railroads.sim.constructions import BuildingKind
from railroads.sim.game import Game
from railroads.sim.grids import Cell
from railroads.sim.lots import Lot
from railroads.sim.steps import Steps, budgeted
from railroads.tutorial.game import make_tutorial
from railroads.tutorial.steps import Seen, Tutorial
from railroads.ui import kit, spotlight
from railroads.ui.build_menu import Tool
from railroads.ui.game_menu import open_menu
from railroads.ui.goal_view import WORTH, draw_goal_news
from railroads.ui.help_window import HelpWindow
from railroads.ui.history_pictures import HistoryPictures, opening_center
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, ZOOM_CELL_WIDTHS
from railroads.ui.lively import Lively
from railroads.ui.main_menu import (
    LoadChoice,
    MainMenu,
    NewGameChoice,
    QuitChoice,
    TutorialChoice,
    draw_version,
)
from railroads.ui.map_view import MapView
from railroads.ui.palette import BRONZE, CREAM, INK, MUTED, TRACK, WALNUT
from railroads.ui.picture_show import PictureShow
from railroads.ui.pixel import ground_shader
from railroads.ui.pixel.gl_util import free_textures
from railroads.ui.reports_window import ReportsWindow
from railroads.ui.save_files import IN_BROWSER
from railroads.ui.saves_window import SavesWindow
from railroads.ui.sound import SOUND
from railroads.ui.theme import SIDE_WINDOW_TOP, apply_theme, color_u32
from railroads.ui.tiles_window import TilesWindow
from railroads.ui.top_bar import draw_notice, draw_pause_banner, draw_top_bar
from railroads.ui.tutorial_panel import COLUMN, STATION_HEIGHT, Place, draw_tutorial
from railroads.ui.waiting_screen import (
    TIPS,
    WORK,
    Label,
    Shatter,
    shuffled,
    tip_shown,
    waiting_line,
)
from railroads.ui.web_setup import go_back_to_landing, page_setup
from railroads.ui.workers import FRAME_SECONDS, FrameWorker, submit_steps, worker

# How long a notice such as "Autosaved" hangs under the top bar's board.
NOTICE_SECONDS = 4.0
WAITING_WIDTH = 360.0
# The waiting screen, in the kit of the game's windows (railroads.ui.kit): walnut behind a cream
# card with a bronze rim, PANEL_MARGIN round its lines, and a bar of BAR_HEIGHT, bronze filling a
# beige track.
PANEL_MARGIN = 18.0
PANEL_ROUNDING = 12.0
PANEL_RIM = 2.0
BAR_HEIGHT = 10.0
# A new game opens on the middle of the map at this zoom, as the pictures of its history show it.
OPENING_ZOOM = ZOOM_CELL_WIDTHS.index(PIXEL_CELL_WIDTH)
# The window's size when the game opens.
WINDOW_SIZE = (1280.0, 800.0)
# Saves are written one at a time, away from the frames, so play doesn't stutter. Where threads
# cannot start, an autosave is written a step at a time from the frame after it was asked for,
# each frame spending about WRITING_SECONDS on it: steps until that much has passed, one at least.
WRITER = worker("saves")
WRITING_SECONDS = 0.004
# About how long each frame spends on a month, while the trains under way go on but none calls at
# its stop: its steps are run several to a frame, so a month that costs little takes few frames.
MONTH_FRAME_SECONDS = 0.007
# About how long each frame spends on taking a year's autosave, while every train waits.
TAKING_SECONDS = 0.016
# About how long each frame spends on showing what a month changed, while the trains run again: as
# much as leaves a frame time to be drawn at full speed.
SHOWING_SECONDS = 0.004
# The keys that only move the map or change what it shows.
LOOKING_KEYS = frozenset(
    {
        imgui.Key.left_arrow,
        imgui.Key.right_arrow,
        imgui.Key.up_arrow,
        imgui.Key.down_arrow,
        imgui.Key.left_shift,
        imgui.Key.right_shift,
        imgui.Key.left_ctrl,
        imgui.Key.right_ctrl,
        imgui.Key.left_alt,
        imgui.Key.right_alt,
        imgui.Key.left_super,
        imgui.Key.right_super,
    }
)
# Every other key of the keyboard.
ACTING_KEYS = tuple(
    key
    for key in map(imgui.Key, range(imgui.Key.named_key_begin, imgui.Key.gamepad_start))
    if key not in LOOKING_KEYS
)
# The most play one frame lets pass, in seconds: a frame that comes late, after the browser tab
# was hidden or the computer slept, carries on from where the game stood instead of running
# through all the months missed.
MOST_SECONDS_A_FRAME = 0.25
# In the browser, how long the main menu's settings stay as they are before the page's setup
# worker starts growing the game they would start, so typing a seed doesn't start one a digit.
AHEAD_AFTER_S = 1.0
# How much of the waiting bar each part of setting up a game fills, by about how long each takes
# in the browser: growing the towns' history up to GROWN, taking up the game grown up to TAKEN_UP
# and preparing its map to be drawn the rest, each step of that a PREPARE_STEP of what is left,
# as how many steps there are isn't known beforehand.
GROWN = 0.85
TAKEN_UP = 0.9
PREPARE_STEP = 0.1
# How far right of the middle the tutorial shows a building whose card opens on the left, and how
# far left of it a cell to build a station in while it stands beside the buttons over the minimap.
BESIDE_CARD = 200.0
BESIDE_TUTORIAL = 120.0
LIVELY = Lively()


class App:
    def __init__(
        self,
        view: MapView,
        title: str = "",
        rng: np.random.Generator | None = None,
        clock: GameClock | None = None,
        saves: Saves | None = None,
        settings: Settings | None = None,
        tutorial: Tutorial | None = None,
        game_id: str = "",
    ) -> None:
        self.view = view
        self.title = title
        self.game_id = game_id
        self.clock = GameClock() if clock is None else clock
        self.rng = np.random.default_rng() if rng is None else rng
        self.saves = saves
        self.settings = settings
        # How far the player has got through the tutorial, in a tutorial game.
        self.tutorial = tutorial
        # The tutorial step whose cells the view was last taken to.
        self._shown_step = -1
        # Whether a station's window was open when the tutorial last looked, and whether one over
        # the whole map was on the last frame, with the building's card and its shares put away
        # meanwhile.
        self._map_hidden = False
        self._map_covered = False
        self._card_aside: tuple[Cell | None, tuple[Cell, BuildingKind] | None] = (None, None)
        self._styled = False
        self.help = HelpWindow()
        self.tiles = TilesWindow()
        self.reports = ReportsWindow()
        self.saves_window = SavesWindow()
        self.notice = ""
        # Whether the notice tells of something that failed.
        self.notice_failed = False
        self._notice_until = 0.0
        self._autosaving: Future[object] | None = None
        self._autosave_due = False
        # Kept between autosaves, which are written one at a time.
        self._autosave_memory = ReusedMemory()
        # The month being done or the autosave being taken a step a frame, if one is, ending with
        # whether an autosave is still due.
        self._turning: Steps[bool] | None = None
        # The months turned that wait on the tiles picked for the year they begin.
        self._waiting: list[int] = []
        # The milestone the next autosave is also kept as, once a month that begins one is done,
        # and the one being written with the autosave now.
        self._milestone: str | None = None
        self._writing_milestone: str | None = None
        # Whether the year's autosave is being taken, which every train waits for.
        self._taking = False
        # What the player asked to leave this game for: a save to load, or the main menu.
        self.load_wanted: str | None = None
        self.menu_wanted = False

    @classmethod
    def from_saved(cls, saved: SavedGame, saves: Saves | None = None) -> App:
        view = MapView(saved.game)
        for summary, seen in reversed(saved.summaries):
            view.summaries.add(summary)
            view.summaries.notes[0].seen = seen
        for card, built, left in saved.glowing:
            note = view.summaries.notes[card]
            note.built, note.left = built, left
        if saved.camera is not None:
            x, y, zoom = saved.camera
            view.camera.center_x, view.camera.center_y, view.camera.zoom_level = x, y, zoom
        lots = saved.game.lots
        if lots is not None and saved.settings is not None:
            view.land.show_place(place_map(saved.settings), lots)
        app = cls(
            view,
            saved.title,
            saved.rng,
            saved.clock,
            saves,
            saved.settings,
            saved.tutorial,
            saved.game_id,
        )
        app._wait_on_tiles(list(saved.waiting))
        return app

    def _wait_on_tiles(self, months: list[int]) -> bool:
        """Has these months wait on the tiles picked for the year that begins in them, if one
        does that asks for picks; returns whether they wait."""
        january = next((month for month in months if month % MONTHS_PER_YEAR == 0), None)
        if january is None or not self.tiles.must_choose(
            self.clock.first_year + january // MONTHS_PER_YEAR
        ):
            return False
        self._waiting = months
        return True

    @property
    def game(self) -> Game:
        return self.view.game

    def saved(self) -> SavedGame:
        camera = self.view.camera
        return SavedGame(
            self.game,
            self.clock,
            self.rng,
            self.title,
            self.settings,
            [(note.summary, note.seen) for note in self.view.summaries.notes],
            (camera.center_x, camera.center_y, camera.zoom_level),
            self.tutorial,
            self.game_id,
            tuple(
                (card, note.built, note.left)
                for card, note in enumerate(self.view.summaries.notes)
                if note.built
            ),
            tuple(self._waiting),
        )

    def tell(self, notice: str, failed: bool = False) -> None:
        self.notice, self.notice_failed = notice, failed
        self._notice_until = time.monotonic() + NOTICE_SECONDS

    def gui(self) -> None:
        LIVELY.keep()
        if not self._styled:
            apply_theme()
            self._styled = True
        if self.notice and time.monotonic() > self._notice_until:
            self.notice = ""
        self._start_due_autosave()
        if isinstance(WRITER, FrameWorker) and not self.view.showing_month:
            WRITER.work_once(WRITING_SECONDS)
        self._check_autosave()
        goal = self.game.goal
        seconds = min(imgui.get_io().delta_time, MOST_SECONDS_A_FRAME)
        if self._turning is not None:
            waiting = self._taking
            self._turn_once()
            if not (waiting or self._taking):
                self._roll_on(seconds)
        elif self._waiting and not self.tiles.choosing:
            months, self._waiting = self._waiting, []
            self._turning = self._months(months, saved=True)
            self._turn_once()
        elif goal.bankrupt is None and not goal.news and not self.tiles.choosing:
            # Time waits while the player reads news of the target or bankruptcy, and picks
            # the tiles for a new year.
            goal.watch(self.game.finances.cash)
            self._let_time_pass(seconds)
        if self._turning is None:
            self.view.show_month(SHOWING_SECONDS)
        # Nothing the player does may change the game while a month is half done, so a click or a
        # key finishes the month at once and is then taken as on any other frame.
        while self._turning is not None and _player_acts():
            self._turn_once()
        busy = self._turning is not None or self.view.showing_month
        self._draw()
        # Frames come slowly while the player only watches; an autosave written a little each
        # frame is finished at full speed instead.
        writing = self._autosaving is not None and isinstance(WRITER, FrameWorker)
        if busy or writing:
            hello_imgui.request_refresh()

    def _let_time_pass(self, seconds: float) -> None:
        """Moves the trains and the clock on; a month that begins is done a step a frame from
        here, the trains under way and the clock going on meanwhile. The game is autosaved as a
        year begins: behind the screen the player picks its tiles on or, in a year that asks for
        none, after its first month."""
        self.view.time_passed(self.clock.months_in(seconds))
        self._keep_trains_smooth()
        first = self.clock.months
        turned = self.clock.advance(seconds)
        if turned:
            months = list(range(first + 1, first + 1 + turned))
            if self._asks_for_cards() and self._wait_on_tiles(months):
                if self.tutorial is not None and self.tutorial.current is not None:
                    self.tiles.open = False
                    self.tutorial.cards_come()
                for month in months:
                    self._note_milestone(month)
                self._turning = self._take_autosave()
                return
            self._turning = self._months(months)
            self._turn_once()

    def _asks_for_cards(self) -> bool:
        """Whether the game waits for the new year's cards: always but in the tutorial, which
        asks for them only in its lesson on them and once it is over."""
        step = None if self.tutorial is None else self.tutorial.current
        return step is None or step.cards

    def _roll_on(self, seconds: float) -> None:
        """Moves the clock and the trains under way on while a month goes on, up to the next
        month at most."""
        clock = self.clock
        if clock.seconds + seconds * clock.speed < clock.seconds_per_month:
            self.view.trains_roll(clock.months_in(seconds))
            clock.advance(seconds)

    def _months(self, months: list[int], saved: bool = False) -> Steps[bool]:
        """The months' steps and, if a year begins in them and the game wasn't `saved` while the
        player picked its tiles, the autosave's (_take_autosave); returns whether one is still
        due."""
        new_year = False
        for month in months:
            steps = self.view.month_steps(self.rng, self.clock.date_of(month))
            yield from budgeted(steps, MONTH_FRAME_SECONDS)
            if month % MONTHS_PER_YEAR == 0 and not saved:
                new_year = True
                self._note_milestone(month)
        if not new_year:
            return False
        return (yield from self._take_autosave())

    def _take_autosave(self) -> Steps[bool]:
        """The steps of the autosave's snapshot, all of the game waiting meanwhile, and the start
        of writing it; returns whether it is still due, the last one being written yet."""
        if self.saves is None:
            return False
        if self._autosaving is not None:
            return True
        self._taking = True
        yield
        try:
            steps = snapshot_steps(self.saved(), self._autosave_memory)
            taken = yield from budgeted(steps, TAKING_SECONDS)
        except SaveError as error:
            self._autosave_failed(error)
            return False
        finally:
            self._taking = False
        self._write_autosave(taken)
        return False

    def _note_milestone(self, month: int) -> None:
        """Has the next autosave kept as the year's milestone too if a month begins a milestone
        year, only on the staging build (railroads.channel)."""
        years, month_of_year = divmod(month, MONTHS_PER_YEAR)
        year = self.clock.first_year + years
        milestone = month_of_year == 0 and is_milestone_year(year) and channel.STAGING
        if milestone and self.saves is not None:
            self._milestone = milestone_name(self.title, year)

    def _turn_once(self) -> None:
        assert self._turning is not None
        try:
            next(self._turning)
        except StopIteration as done:
            self._turning = None
            self._autosave_due = self._autosave_due or done.value

    def _draw(self) -> None:
        if self._escape_pressed():
            self.escape()
        self._keep_card_aside()
        self._point_the_way()
        hung = draw_top_bar(self)
        self.view.board_left = hung.left
        self.view.covered = bool(self.tiles.open or self.tiles.choosing)
        self.view.gui()
        self.help.draw(self.view.railway)
        step = None if self.tutorial is None else self.tutorial.current
        self.tiles.draw(
            self.view.railway.tiles,
            0.0 if step is None else COLUMN,
            self.view.growth.order_shares,
        )
        if self.reports.open:
            growth = self.view.growth
            railway = self.view.railway
            self.reports.draw(
                growth.history,
                growth.year,
                len(railway.stations()),
                growth.population(),
                railway.first_year,
                railway.finances,
                self.game.goal,
                railway.tiles,
                self.game.anger,
            )
        self._draw_saves()
        draw_goal_news(self)
        paused = self.clock.paused and not self.tiles.choosing
        if paused:
            draw_pause_banner(hung)
        if self.notice:
            draw_notice(hung, self.notice, self.notice_failed, paused)
        if self.tutorial is not None:
            goal = self.game.goal
            choosing = self.tiles.choosing and (step is None or not step.cards)
            held_up = bool(choosing or goal.news or goal.bankrupt)
            draw_tutorial(
                self.tutorial,
                self._tutorial_place(),
                in_front=not held_up,
                beside=self.view.corner[0],
            )
            if self._turning is None:
                passed = 0.0 if held_up else imgui.get_io().delta_time
                self.tutorial.update(self.game, self.seen(), passed)
        typing = imgui.get_io().want_text_input
        if not typing and imgui.is_key_pressed(imgui.Key.h, repeat=False):
            self.help.open = not self.help.open
        if not typing and imgui.is_key_pressed(imgui.Key.y, repeat=False):
            self.tiles.open = not self.tiles.open and not spotlight.locked("boards")
        if not typing and imgui.is_key_pressed(imgui.Key.g, repeat=False):
            self.reports.open = not self.reports.open and not spotlight.locked("reports")
        if not typing and imgui.is_key_pressed(imgui.Key.f5, repeat=False):
            self.toggle_saves()

    def _window_over_map(self) -> bool:
        """Whether the trains window or a station's covers the map."""
        return self.view.build.trains.open or self.view.station_window_shown

    def _tutorial_place(self) -> Place:
        """Where the tutorial stands: clear of the windows open and what the step is about."""
        if self.tiles.open or self.tiles.choosing:
            return Place.RIGHT
        if self._window_over_map():
            return Place.BOTTOM_LEFT
        step = None if self.tutorial is None else self.tutorial.current
        if step is not None and step.on_left:
            return Place.LEFT
        low = self.view.corner[1] < SIDE_WINDOW_TOP + STATION_HEIGHT
        return Place.BESIDE if step is not None and step.station and low else Place.RIGHT

    @staticmethod
    def _escape_pressed() -> bool:
        """Whether Esc was pressed for the game, not for a text field or a popup, which close on
        it themselves."""
        any_popup = imgui.PopupFlags_.any_popup_id.value | imgui.PopupFlags_.any_popup_level.value
        return (
            imgui.is_key_pressed(imgui.Key.escape, repeat=False)
            and not imgui.get_io().want_text_input
            and not imgui.is_popup_open("", any_popup)
        )

    def escape(self) -> None:
        """Cancels what is half built, else puts away the tool in hand or, with none in hand,
        closes every open window at once, and opens the menu once there is nothing to close; the
        tutorial stays."""
        build = self.view.build
        if build.busy:
            build.stop()
        elif build.tool != Tool.NONE:
            build.choose(Tool.NONE)
        elif self._window_open():
            self.close_windows()
        else:
            open_menu()

    def _window_open(self) -> bool:
        """Whether any of the windows close_windows closes is open."""
        windows = self.help, self.tiles, self.reports, self.saves_window
        return any(window.open for window in windows) or self.view.window_open

    def close_windows(self) -> None:
        self.help.open = self.tiles.open = self.reports.open = self.saves_window.open = False
        self._card_aside = None, None
        self.view.close_windows()

    def _keep_card_aside(self) -> None:
        """Puts away a building's card left open, which stays in front of every window, as Trains
        or the boards open over the whole map, and brings it back once they are closed, unless
        something else was opened there meanwhile or the tutorial goes on elsewhere."""
        view = self.view
        covered = bool(self.tiles.open or self.tiles.choosing or view.build.trains.open)
        if covered and not self._map_covered:
            self._card_aside = view.selected, view.shares_of
            view.selected = view.shares_of = None
        elif self._map_covered and not covered:
            step = None if self.tutorial is None else self.tutorial.current
            if step is None and not view.side_window_open():
                view.selected, view.shares_of = self._card_aside
            self._card_aside = None, None
        self._map_covered = covered

    def _point_the_way(self) -> None:
        """Frames what the tutorial's step wants clicked and marks its cells on the map, until
        its task is done. As a step begins, the tool in hand is put away,
        so a click too many on Next builds nothing, unless the step came by itself and wants that
        very tool, time slows to its usual speed, so months don't
        pass while the player reads, the view goes to the step's cells, and unless it goes on in
        the trains window the windows over the map close and the lens goes off."""
        tutorial = self.tutorial
        if tutorial is None:
            spotlight.want(())
            spotlight.lock_but(None)
            return
        step = tutorial.current
        (left, _), (right, _) = self.view.map_rect
        if step is not None and tutorial.step != self._shown_step and right > left:
            begun = self._shown_step >= 0
            self._shown_step = tutorial.step
            if begun:
                tool = f"tool:{self.view.build.tool.value}"
                wanted = step.spots(self.game, self.seen())
                if not tutorial.by_itself or tool not in wanted:
                    self.view.build.choose(Tool.NONE)
                self.clock.speed = 1
                if step.in_windows:
                    self.view.station_window.station = self.view.glanced = None
                else:
                    self.close_windows()
                    self.view.lens = None
            if cells := step.sights(self.game) or step.cells(self.game):
                aside = BESIDE_CARD if step.opens_card else 0.0
                if self._tutorial_place() == Place.BESIDE:
                    aside = -BESIDE_TUTORIAL
                self.view.show(cells, aside, fly=begun)
        if self.view.station_window_shown and not self._map_hidden:
            # A building's card left open would hide the step.
            self.view.selected = self.view.shares_of = None
        self._map_hidden = self.view.station_window_shown
        self._lock_the_rest(tutorial)
        self.view.covered_right = 0.0
        if step is not None and self._tutorial_place() == Place.RIGHT:
            self.view.covered_right = COLUMN
        elif step is not None and self._tutorial_place() == Place.BESIDE:
            self.view.covered_right = right - self.view.corner[0] + COLUMN
        asked = tutorial.asked
        if asked is None or (asked.task and tutorial.done):
            spotlight.want(())
            self.view.spotlit = {}
            return
        # The tool in hand isn't framed: a click on its button would put it away.
        in_hand = f"tool:{self.view.build.tool.value}"
        framed = [name for name in tutorial.spots(self.game, self.seen()) if name != in_hand]
        spotlight.want(framed, asked.drags)
        stations = self.view.constructions
        self.view.spotlit = {
            cell: asked.place
            if stations.main_station(cell) is None
            else self.view.railway.name_of(cell)
            for cell in asked.cells(self.game)
        }

    def _lock_the_rest(self, tutorial: Tutorial) -> None:
        """Lets only what the tutorial's step wants clicked open anything or be built; moving and
        zooming the map, the speed, the menu and closing what is open always work."""
        view, asked = self.view, tutorial.asked
        works = tutorial.works(self.game, self.seen())
        spotlight.lock_but(works)
        view.build.station_only = tutorial.station(self.game)
        cells = None if works is None or asked is None else frozenset(asked.cells(self.game))
        building = works is not None and any(name.startswith("tool:") for name in works)
        building = building or view.build.tool != Tool.NONE
        view.build.track_only = cells
        view.opens_only = frozenset() if cells is not None and building else cells

    def seen(self) -> Seen:
        """What the player has open and turned on, for the tutorial."""
        view = self.view
        trains = view.build.trains
        io = imgui.get_io()
        moods = io.key_shift and not io.want_text_input
        return Seen(
            lens="satisfaction" if moods else None if view.lens is None else view.lens.value,
            selected=view.selected,
            boards_open=self.tiles.open,
            reports_open=self.reports.open,
            worth_shown=WORTH.hovered,
            trains_tab=trains.tab if trains.open else None,
            schedule=trains.chosen_schedule,
            buying_train=trains.buy.open,
            engine=trains.buy.engine,
            speed=0 if self.clock.paused else self.clock.speed,
            laying=view.build.track_width if view.build.tool == Tool.TRACK else None,
            cards=self._cards_at(),
        )

    def _cards_at(self) -> str | None:
        """Where the player is with the new year's cards (Seen.cards); chosen once the year they
        were for has begun."""
        if self.tiles.choosing:
            return self.tiles.board.value
        return "chosen" if self.tiles.confirmed and not self._waiting else None

    def _keep_trains_smooth(self) -> None:
        """Has the next frame drawn at full speed while a train runs. A few seconds after the
        last input hello_imgui slows to 10 frames a second to save power, and running trains
        would move in jumps while the player only watches."""
        if any(train.path and not train.giving_way for train in self.view.railway.trains):
            hello_imgui.request_refresh()

    def toggle_saves(self) -> None:
        if self.saves is None:
            return
        if self.saves_window.open:
            self.saves_window.open = False
        else:
            self.saves_window.show(self.saves)

    def autosave(self) -> None:
        """Starts writing the game as the newest autosave, unless the last one is still being
        written."""
        if not self._can_autosave():
            return
        try:
            taken = snapshot(self.saved(), self._autosave_memory)
        except SaveError as error:
            self._autosave_failed(error)
            return
        self._write_autosave(taken)

    def _autosave_failed(self, error: Exception) -> None:
        """Says an autosave couldn't be taken, and plays on."""
        print(f"Autosave failed: {error}", file=sys.stderr)
        self.tell(f"Autosave failed: {error}", failed=True)

    def _can_autosave(self) -> bool:
        return self.saves is not None and self._autosaving is None

    def _write_autosave(self, taken: Snapshot) -> None:
        assert self.saves is not None
        milestone, self._milestone = self._milestone, None
        self._writing_milestone = milestone
        if isinstance(WRITER, FrameWorker):
            steps = self.saves.autosave_steps(taken, milestone=milestone)
            self._autosaving = WRITER.submit_steps(steps)
        else:
            self._autosaving = WRITER.submit(self.saves.autosave, taken, milestone)

    def _start_due_autosave(self) -> None:
        """Starts the autosave the new year asked for while the last was still being written, once
        that one is written and no month is half done."""
        if self._autosave_due and self._autosaving is None and self._turning is None:
            self._autosave_due = False
            self.autosave()

    def finish_autosave(self) -> None:
        """Finishes a month being done, then waits for the autosave being written and for one
        that is due."""
        while self._turning is not None:
            self._turn_once()
        self._finish_writing()
        self._start_due_autosave()
        self._finish_writing()

    def _finish_writing(self) -> None:
        """Waits for the autosave being written, if one is."""
        if self._autosaving is None:
            return
        if isinstance(WRITER, FrameWorker):
            WRITER.work_once()
        self._autosaving.exception()
        self._check_autosave()

    def _check_autosave(self) -> None:
        if self._autosaving is None or not self._autosaving.done():
            return
        error = self._autosaving.exception()
        self._autosaving = None
        milestone, self._writing_milestone = self._writing_milestone, None
        # The autosaves have moved down a place, so an open saves window lists them anew: what
        # it lists is what loads, the newest autosave showing as soon as it is written.
        if self.saves is not None and self.saves_window.open:
            self.saves_window.refresh(self.saves)
        if error is None:
            self.tell("Autosaved" if milestone is None else f"Saved '{milestone}'")
        else:
            self._autosave_failed(error)

    def _draw_saves(self) -> None:
        if self.saves is None:
            return
        request = self.saves_window.draw(self.saves, self.game_id if channel.STAGING else None)
        if request is None:
            return
        if request.kind == "load":
            self.load_wanted = request.name
            return
        try:
            self.saves.save(request.name, self.saved())
        except SaveError as error:
            self.saves_window.message = str(error)
            return
        self.saves_window.message = f"Saved as '{request.name}'."
        self.saves_window.refresh(self.saves)
        self.tell(f"Saved as '{request.name}'")


class Shell:
    """The whole program: the main menu, a game being set up or loaded, or a game in play. All
    of them draw into the window it is called in, hello_imgui's full-screen one."""

    def __init__(self, saves: Saves, start: Settings | None = None) -> None:
        self.saves = saves
        self.menu = MainMenu(saves)
        self.app: App | None = None
        self._styled = False
        self._task: Future[App] | None = None
        self._doing = ""
        self._progress = ""
        # How much of the work is done, where it can tell.
        self._done: float | None = None
        self._executor = worker("setup")
        # Whether the work is a new game, and on a random place; when it began; what the waiting
        # screen last showed; and the screen breaking up over a new game just begun.
        self._new_game_on: MapChoice | None = None
        self._pictured = False
        self._began = 0.0
        self._labels: list[Label] = []
        self._tips: list[str] = []
        self._work: list[str] = []
        self._shatter: Shatter | None = None
        # The pictures of a new map's history, kept until the screen has broken up, and the size
        # in points of the window they are drawn for.
        self._show = PictureShow()
        self._window = (int(WINDOW_SIZE[0]), int(WINDOW_SIZE[1]))
        # Where the setup runs on the frames, it starts once the waiting screen has shown, and
        # each frame spends about this long on it.
        self._waiting_shown = False
        self._frame_seconds = FRAME_SECONDS
        # The game the command line asks for, started on the first frame, once the window's size
        # is known.
        self._wanted = start
        # The menu's settings as last seen and since when they have stayed so.
        self._menu_settings: Settings | None = None
        self._menu_since = 0.0

    def report(self, progress: str) -> None:
        print(progress)
        self._progress = progress

    def advance(self, done: float) -> None:
        """Hears the share of the towns' history grown."""
        self._fill(GROWN * done)

    def _take_up(self, done: float) -> None:
        """Hears the share taken up of a game the page's setup worker grew, a frame's share of
        time at a time now that it has come."""
        self._frame_seconds = FRAME_SECONDS
        self._fill(GROWN + (TAKEN_UP - GROWN) * done)

    def _fill(self, done: float) -> None:
        """Fills the waiting bar this far, never back."""
        self._done = max(done, self._done or 0.0)

    def _preparing(self, steps: Steps[None]) -> Steps[None]:
        """Steps preparing a game's map, the waiting bar filled a PREPARE_STEP of what is left of
        it after each, where it shows."""
        for _ in steps:
            if self._done is not None:
                self._fill(self._done + (1.0 - self._done) * PREPARE_STEP)
            yield

    def start(self, settings: Settings) -> None:
        self._begin(
            "Setting up a new game",
            lambda: self._new_game(settings),
            settings.map,
            settings.show_map_growing,
        )

    def _new_game(self, settings: Settings) -> Steps[SavedGame]:
        """A new game, grown in the page's setup worker where there is one, so a browser doesn't
        freeze while its towns grow; grown here where there isn't, or if the worker fails, a few
        steps a frame where the frames grow it."""
        pictured = settings.show_map_growing
        size = self._window if pictured else None
        see = self._show.see
        over_ground = _over_ground()
        setup = page_setup()
        if setup is not None:
            # The frames only look for word from the worker and take up what it grew, a step each.
            self._frame_seconds = 0.0
            saved = yield from setup.grow(
                settings, self.report, self.advance, see, size, over_ground, self._take_up
            )
            self._frame_seconds = FRAME_SECONDS
            if saved is not None:
                return saved
        if not pictured:
            return (yield from make_game_steps(settings, self.report, self.advance))
        pictures = HistoryPictures(self._window, see, over_ground)
        return (yield from make_game_steps(settings, self.report, self.advance, pictures))

    def start_tutorial(self, chapter: int = 0) -> None:
        """Starts the tutorial's premade game (railroads.tutorial) from a chapter, the same every
        time."""
        self._begin("Setting up the tutorial", lambda: _at_once(lambda: make_tutorial(chapter)))

    def load(self, name: str) -> None:
        self._begin(f"Loading '{name}'", lambda: _at_once(lambda: self.saves.load(name)))

    def buy_land(self, app: App, lot: Lot) -> None:
        """Buys a lot next to the map (railroads.land), growing it while the waiting screen
        shows, as a new game's towns grow, then opens the game on the middle of it."""
        app.finish_autosave()
        app.view.show_month()
        saved = app.saved()
        zoom = app.view.camera.zoom_level
        self._begin(
            "Buying land",
            lambda: buy_lot_steps(saved, lot, self.report, self.advance),
            visit=(lot, zoom),
        )

    def _begin(
        self,
        doing: str,
        work: Callable[[], Steps[SavedGame]],
        new_game_on: MapChoice | None = None,
        pictured: bool = False,
        visit: tuple[Lot, int] | None = None,
    ) -> None:
        """Starts the work of setting up or loading a game; `new_game_on` is the map of a new
        game, None for a game loaded, and `pictured` whether its map shows as its towns grow."""
        self._doing = doing
        self._new_game_on = new_game_on
        self._pictured = pictured
        self._began = time.monotonic()
        self._shatter = None
        rng = np.random.default_rng()
        self._tips, self._work = shuffled(TIPS, rng), shuffled(WORK, rng)
        self._progress = ""
        self._done = None
        self._frame_seconds = FRAME_SECONDS
        size, density = WINDOW_SIZE, 1
        if imgui.get_current_context() is not None:
            io = imgui.get_io()
            size = (io.display_size.x, io.display_size.y)
            density = max(1, round(io.display_framebuffer_scale.x))
        self._window = (int(size[0]), int(size[1]))
        self._show = PictureShow(density)
        # Where frames do the work, the chunks are left to be drawn a frame at a time instead.
        chunks = not isinstance(self._executor, FrameWorker)

        def prepared() -> Steps[App]:
            saved = yield from work()
            if self._done is not None:
                self._fill(TAKEN_UP)
            yield
            app = App.from_saved(saved, self.saves)
            if new_game_on is not None and pictured:
                camera = app.view.camera
                center = opening_center(app.view.tile_map.grid, size)
                camera.center_x, camera.center_y = center
                camera.zoom_level = OPENING_ZOOM
            elif new_game_on is not None:
                app.view.visit_biggest_town()
            lots = app.game.lots
            if visit is not None and lots is not None:
                lot, zoom = visit
                app.view.camera.zoom_level = zoom
                app.view.look_at(lot_middle(lots, lot))
            yield
            yield from self._preparing(app.view.prepare_steps(size, density, chunks))
            if not chunks:
                yield
                app.view.ready_shaders()
            if self._done is not None:
                self._fill(1.0)
            return app

        setup = page_setup()
        if new_game_on is None and setup is not None:
            setup.stop_ahead()
        self._task = submit_steps(self._executor, prepared)
        self._waiting_shown = False

    def gui(self) -> None:
        LIVELY.keep()
        SOUND.next_frame(imgui.get_frame_count())
        kit.hear_windows()
        if not self._styled:
            apply_theme()
            self._styled = True
        if self._wanted is not None:
            self.start(self._wanted)
            self._wanted = None
        # Chunk textures of a game left behind are deleted here, as the menu or a game shown
        # zoomed out draws none that would delete them.
        free_textures()
        if self._task is not None:
            if self._waiting_shown and isinstance(self._executor, FrameWorker):
                # Steps for the frame's share of time, one at least, so the waiting screen shows
                # between them.
                self._executor.work_once(self._frame_seconds)
            self._draw_waiting()
            self._waiting_shown = True
            if self._task.done():
                self._finish(self._task)
        elif self.app is not None:
            self.app.gui()
            if self._shatter is not None and not self._shatter.draw(imgui.get_io().delta_time):
                self._shatter = None
                self._show = PictureShow()
            self._follow(self.app)
        else:
            self._choose(self.menu.draw())
            if self._task is None:
                self._grow_ahead()

    def _grow_ahead(self) -> None:
        """Where the page has a setup worker, has it grow the game the menu would start once
        the menu's settings have stayed the same for AHEAD_AFTER_S, so Start finds it grown or
        on the way; not a game whose map is pictured as it grows, which needs the waiting
        screen."""
        setup = page_setup()
        if setup is None:
            return
        settings = self.menu.settings()
        now = time.monotonic()
        if settings != self._menu_settings:
            self._menu_settings, self._menu_since = settings, now
        if settings.show_map_growing:
            setup.stop_ahead()
        elif now - self._menu_since >= AHEAD_AFTER_S:
            setup.grow_ahead(settings, _over_ground())

    def _finish(self, task: Future[App]) -> None:
        self._task = None
        try:
            app = task.result()
        except (SaveError, OSError) as error:
            self._failed(str(error))
            return
        if self.app is not None:
            self.app.finish_autosave()
        self.app = app
        freeze_garbage()
        # The waiting screen breaks up over the game, whether it was set up or loaded.
        size = imgui.get_io().display_size
        self._shatter = Shatter(
            size.x, size.y, color_u32(WALNUT), self._labels, pictures=self._show.textures
        )

    def _failed(self, message: str) -> None:
        if self.app is not None:
            self.app.saves_window.message = message
        else:
            self.menu.error = message

    def _follow(self, app: App) -> None:
        if app.load_wanted is not None:
            name, app.load_wanted = app.load_wanted, None
            self.load(name)
        elif app.menu_wanted:
            app.finish_autosave()
            self.app = None
            self.menu.go_to("main")
        elif app.view.land.wanted is not None:
            lot, app.view.land.wanted = app.view.land.wanted, None
            self.buy_land(app, lot)

    def _choose(self, choice: object) -> None:
        match choice:
            case NewGameChoice(settings):
                self.start(settings)
            case TutorialChoice(chapter):
                self.start_tutorial(chapter)
            case LoadChoice(name):
                self.load(name)
            case QuitChoice() if IN_BROWSER:
                go_back_to_landing()
            case QuitChoice():
                hello_imgui.get_runner_params().app_shall_exit = True

    def _draw_waiting(self) -> None:
        """The waiting screen: walnut, or the pictures of the map growing, behind a cream card
        holding what is being done, the bar of how far it has got and a tip; each of them a
        Label the screen breaks up into once the game shows (Shatter)."""
        width, height = imgui.get_window_size()
        origin = imgui.get_window_pos()
        draw_list = imgui.get_window_draw_list()
        draw_list.add_rect_filled(origin, (origin.x + width, origin.y + height), color_u32(WALNUT))
        self._show.draw(draw_list, origin, (width, height))
        year = self._show.year
        draw_list.channels_split(2)
        draw_list.channels_set_current(1)
        dots = "." * (1 + int(time.monotonic() * 2) % 3)
        work = f"{self._waiting_line()}{dots:<3}"
        progress = self._progress or " "
        shown_year = None if year is None else f"The map in {year}"
        tip = None
        if self._tips:
            tip = f"Tip: {tip_shown(self._tips, time.monotonic() - self._began)}"
        lines = [line for line in (work, progress, shown_year, tip) if line is not None]
        inner = max(WAITING_WIDTH, *(imgui.calc_text_size(line).x for line in lines))
        imgui.set_cursor_pos((width / 2 - inner / 2, height / 2 - 40))
        imgui.begin_group()
        self._labels = [
            self._text(work, imgui.ImVec4(*INK)),
            self._text(progress, imgui.ImVec4(*MUTED)),
        ]
        if shown_year is not None:
            self._labels.append(self._text(shown_year, imgui.ImVec4(*INK)))
        if self._done is not None:
            imgui.dummy((0, 4))
            corner = imgui.get_cursor_screen_pos()
            imgui.dummy((inner, BAR_HEIGHT))
            track, fill = color_u32(TRACK), color_u32(BRONZE)
            rounding = BAR_HEIGHT / 2
            end = (corner.x + inner, corner.y + BAR_HEIGHT)
            draw_list.add_rect_filled(corner, end, track, rounding)
            filled = (corner.x + inner * self._done, corner.y + BAR_HEIGHT)
            if self._done > 0:
                draw_list.add_rect_filled(corner, filled, fill, rounding)
            self._labels += [
                Label(corner.x, corner.y, inner, BAR_HEIGHT, track),
                Label(corner.x, corner.y, inner * self._done, BAR_HEIGHT, fill),
            ]
            imgui.dummy((0, 4))
        if tip is not None:
            self._labels.append(self._text(tip, imgui.ImVec4(*MUTED)))
        imgui.end_group()
        draw_list.channels_set_current(0)
        top_left, bottom_right = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        left, top = top_left.x - PANEL_MARGIN, top_left.y - PANEL_MARGIN
        right = top_left.x + inner + PANEL_MARGIN
        bottom = bottom_right.y + PANEL_MARGIN
        panel = Label(left, top, right - left, bottom - top, color_u32(CREAM))
        draw_list.add_rect_filled((left, top), (right, bottom), panel.colour, PANEL_ROUNDING)
        draw_list.add_rect(
            (left, top),
            (right, bottom),
            color_u32(BRONZE),
            rounding=PANEL_ROUNDING,
            thickness=PANEL_RIM,
        )
        self._labels.insert(0, panel)
        draw_list.channels_merge()
        draw_version()

    def _waiting_line(self) -> str:
        """What the waiting screen is doing: make-believe work for a new game set up without
        pictures of its map growing."""
        if self._new_game_on is None or self._pictured:
            return self._doing
        random_place = self._new_game_on == MapChoice.WORLD
        return waiting_line(time.monotonic() - self._began, random_place, self._work)

    @staticmethod
    def _text(text: str, colour: imgui.ImVec4) -> Label:
        """Shows a line of the waiting screen, and where it is for the screen's breaking up."""
        corner = imgui.get_cursor_screen_pos()
        size = imgui.calc_text_size(text)
        imgui.text_colored(colour, text)
        return Label(corner.x, corner.y, size.x, size.y, imgui.get_color_u32(colour), text)


def _player_acts() -> bool:
    """Whether a mouse button is pressed or let go or a key pressed on this frame. A button held
    down, the wheel and the keys in LOOKING_KEYS change nothing in the game: they move the map,
    a slider or what is being dragged."""
    buttons = range(imgui.MouseButton_.count)
    if any(imgui.is_mouse_clicked(button) or imgui.is_mouse_released(button) for button in buttons):
        return True
    return any(imgui.is_key_pressed(key) for key in ACTING_KEYS)


def _over_ground() -> bool:
    """Whether pictures of a new map growing leave the ground to the graphics card."""
    return ground_shader.GL is not None and hello_imgui.is_using_hello_imgui()


def _at_once[T](work: Callable[[], T]) -> Steps[T]:
    """Work done in one go, as steps: it starts after the first pause."""
    yield
    return work()


def freeze_garbage() -> None:
    """Sets the objects of a game just begun or loaded, and those of the menu and the program,
    aside from Python's garbage collector: they last as long as the game, and a full collection
    walking them all stalls a frame for tens of milliseconds. What was set aside for a game left
    is let back in first, so it can go."""
    gc.unfreeze()
    gc.collect()
    gc.freeze()
