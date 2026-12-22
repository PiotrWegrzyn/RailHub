"""The menu the game opens on: start a new game with its settings chosen first, play a chapter of
the tutorial, load a saved one, or quit."""

import math
import secrets
from dataclasses import dataclass, field, replace
from typing import Literal

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.maps import Level
from railroads.newgame import EARLIEST_START_YEAR, allowed_start_year, world_maps_available
from railroads.saves import SaveInfo, Saves
from railroads.settings import MapChoice, Settings
from railroads.sim.clock import END_YEAR, HISTORY_START, START_YEAR
from railroads.sim.company import (
    BANKRUPT_MONTHS,
    PRICE_FACTORS,
    START_CASHES,
    TARGETS,
    Difficulty,
)
from railroads.sim.lots import START_CELLS, START_LOTS
from railroads.tutorial.steps import CHAPTERS
from railroads.ui import kit
from railroads.ui.menu_scene import MenuScene
from railroads.ui.ornate import spaced, spaced_text
from railroads.ui.palette import BONE, BRONZE, WALNUT
from railroads.ui.save_files import (
    IN_BROWSER,
    BrowserFiles,
    DesktopFiles,
    draw_file_buttons,
    save_files,
)
from railroads.ui.saves_window import draw_save_list
from railroads.ui.sound_controls import draw_sound_controls
from railroads.ui.theme import BRASS, GONE, colored, rgba_u32, tip
from railroads.version import VERSION
from railroads.words import counted, dollars

MENU_WIDTH = 460.0
BUTTON_HEIGHT = 40.0
CASH_STEP = 10_000
MOST_CASH = 10_000_000
SEEDS = 1_000_000
GAME_TITLE_SCALE = 2.0
# The room round the game's name on the wood, above and below it, and how far its bronze lines
# stand from it.
TITLE_EDGE = 10.0
TITLE_GAP = 14.0
# The menu's frame, as the windows' (railroads.ui.kit): fluted walnut WOOD_PAD round a cream page
# with PAGE_PAD inside it round the menu.
WOOD_PAD = 12.0
PAGE_PAD = 16.0
PANEL_PAD = WOOD_PAD + PAGE_PAD
# The share of the screen from its top in the middle of which the panel stands, as far as it
# fits, over the back of the layout behind it.
PANEL_SPACE = 0.4
# How fast the menu grows or shrinks to what it holds: the share of the way a second.
MENU_EASING = 14.0

Page = Literal["main", "new", "tutorial", "load"]


@dataclass(frozen=True)
class NewGameChoice:
    settings: Settings


@dataclass(frozen=True)
class LoadChoice:
    name: str


@dataclass(frozen=True)
class TutorialChoice:
    # The place of the chapter to start from in CHAPTERS.
    chapter: int = 0


@dataclass(frozen=True)
class QuitChoice:
    pass


MenuChoice = NewGameChoice | TutorialChoice | LoadChoice | QuitChoice


def draw_version() -> None:
    """The game's version, small in the bottom right corner of the current window."""
    label = f"v{VERSION}"
    corner = imgui.get_window_pos() + imgui.get_window_size()
    size = imgui.calc_text_size(label)
    padding = imgui.get_style().window_padding
    colour = imgui.get_color_u32(imgui.Col_.text_disabled.value)
    imgui.get_window_draw_list().add_text(corner - size - padding, colour, label)


def random_seed() -> int:
    """A seed from the system's randomness, so each start of the game offers a different one."""
    return secrets.randbelow(SEEDS)


# The area of a hex of a start map, 2 km across, in square kilometres.
CELL_KM2 = 2.0**2 * math.sqrt(3) / 2


def maps_by_level() -> list[tuple[str, list[MapChoice]]]:
    """The maps the new game page offers, under how hard they are, the easiest first, and the
    test maps last."""
    groups: list[tuple[str, list[MapChoice]]] = []
    for level in (*Level, None):
        choices = [
            choice
            for choice in MapChoice
            if choice.offered and choice.start_map and choice.start_map.level == level
        ]
        if choices:
            groups.append((level or "Test", choices))
    return groups


def map_note(choice: MapChoice) -> str:
    """What the menu says under the chosen map: how much of it a game starts on, the seven lots
    in its middle (railroads.sim.lots), and what is on it."""
    baked = choice.start_map
    if baked is None:
        return "A mostly-land spot anywhere in the world, picked by the seed."
    area = round(START_CELLS * CELL_KM2, -3)
    level = "A test map" if baked.level is None else f"{baked.level}"
    return f"{level}. About {area:,.0f} km² to start, in {counted(len(START_LOTS))} hexagonal lots. {baked.about}"


def pay_label(difficulty: Difficulty) -> str:
    """What goods pay at a difficulty against a normal game: 25% more, normal prices or 25% less."""
    change = PRICE_FACTORS[difficulty] / PRICE_FACTORS[Difficulty.NORMAL] - 1
    if not change:
        return "normal prices"
    return f"{abs(change):.0%} {'more' if change > 0 else 'less'}"


def difficulty_figures(difficulty: Difficulty) -> list[tuple[str, str, str, str]]:
    """What a difficulty sets, as the new game page shows it: the icon, label, value and meaning
    of each figure."""
    return [
        (
            fa.ICON_FA_TAG,
            "Goods pay",
            pay_label(difficulty),
            "What every good pays at a station against a normal game, for the whole game.",
        ),
        (
            fa.ICON_FA_MONEY_BILL,
            "Start cash",
            dollars(START_CASHES[difficulty]),
            "The cash your company starts with.",
        ),
        (
            fa.ICON_FA_UNIVERSITY,
            f"Goal for {END_YEAR}",
            dollars(TARGETS[difficulty]),
            (
                f"What your company must be worth on 1 January {END_YEAR}: its cash less debt,"
                " its shares and half of what its stations, track and trains would cost today."
            ),
        ),
    ]


BANKRUPTCY_NOTE = f"Cash below nothing for {BANKRUPT_MONTHS} months in a row ends the game."


@dataclass
class MainMenu:
    saves: Saves
    page: Page = "main"
    # One of the ready-made maps; a random place is started with its own button.
    map: MapChoice = MapChoice.POLAND
    seed: int = field(default_factory=random_seed)
    start_year: int = START_YEAR
    cash: int = int(START_CASHES[Difficulty.NORMAL])
    stand_in_years: int = 0
    difficulty: Difficulty = Difficulty.NORMAL
    show_map_growing: bool = False
    selected: str | None = None
    listing: list[SaveInfo] = field(default_factory=list)
    # What went wrong with the last game started or loaded, if anything.
    error: str = ""
    files: BrowserFiles | DesktopFiles = field(default_factory=save_files)
    # What came of the last save file exported or imported.
    note: str = ""
    # The trains running behind the menu.
    scene: MenuScene = field(default_factory=MenuScene)
    # How tall the menu's first page was last drawn: every page hangs from where that one is
    # centred, so opening a page or a fold only lengthens the menu downwards.
    _height: float = 0.0
    # How tall the menu is drawn now, growing or shrinking smoothly to what it holds.
    _shown: float = 0.0
    # The folding headings on the new game page that are open.
    _unfolded: set[str] = field(default_factory=set)

    def settings(self) -> Settings:
        return Settings(
            seed=self.seed,
            map=self.map,
            start_year=allowed_start_year(self.start_year),
            cash=float(self.cash),
            stand_in_years=self.stand_in_years,
            difficulty=self.difficulty,
            show_map_growing=self.show_map_growing,
        )

    def random_settings(self) -> Settings:
        """The settings with a random place in the world for the map."""
        return replace(self.settings(), map=MapChoice.WORLD)

    def go_to(self, page: Page) -> None:
        """Opens a page of the menu, leaving behind any error the last one showed."""
        self.page = page
        self.error = ""
        if page == "load":
            self.listing = self.saves.listing()
            if self.selected is None and self.listing:
                self.selected = self.listing[0].name

    def draw(self) -> MenuChoice | None:
        """Draws the menu centred in the current window, which in the game is the full-screen
        one, so nothing left over from play can stand in front of it."""
        width, height = imgui.get_window_size()
        low = imgui.get_window_pos()
        self.scene.draw(low, imgui.ImVec2(low.x + width, low.y + height))
        if _layout_only():
            return None
        top = max(16.0, (height * PANEL_SPACE - self._height) / 2)
        imgui.set_cursor_pos(((width - MENU_WIDTH) / 2 - PANEL_PAD, top))
        no_scroll = (
            imgui.WindowFlags_.no_scrollbar.value | imgui.WindowFlags_.no_scroll_with_mouse.value
        )
        imgui.push_style_color(imgui.Col_.child_bg, imgui.ImVec4(*WALNUT))
        imgui.push_style_var(imgui.StyleVar_.child_rounding, kit.WINDOW_ROUNDING)
        imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(WOOD_PAD, WOOD_PAD))
        flags = imgui.ChildFlags_.always_use_window_padding.value
        if not self._shown:
            flags |= imgui.ChildFlags_.auto_resize_y.value
        imgui.begin_child("##menu", (MENU_WIDTH + 2 * PANEL_PAD, self._shown), flags, no_scroll)
        kit.draw_wood()
        _draw_title()
        # The page as wide as the menu and its margins, as tall as what it holds.
        imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(PAGE_PAD, PAGE_PAD))
        page = (
            imgui.ChildFlags_.always_use_window_padding.value
            | imgui.ChildFlags_.auto_resize_y.value
        )
        imgui.begin_child("##menu page", (MENU_WIDTH + 2 * PAGE_PAD, 0), page, no_scroll)
        imgui.pop_style_var()
        with kit.page_on_wood(0.0):
            imgui.push_item_width(MENU_WIDTH)
            if self.error:
                imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + MENU_WIDTH)
                colored(GONE, self.error)
                imgui.pop_text_wrap_pos()
                imgui.spacing()
            choice = {
                "main": self._draw_main,
                "new": self._draw_new,
                "tutorial": self._draw_tutorial,
                "load": self._draw_load,
            }[self.page]()
            imgui.pop_item_width()
        imgui.end_child()
        content = imgui.get_cursor_pos_y() - imgui.get_style().item_spacing.y + WOOD_PAD
        imgui.end_child()
        imgui.pop_style_var(2)
        imgui.pop_style_color()
        self._shown = grown_towards(self._shown, content, imgui.get_io().delta_time)
        if self.page == "main" or not self._height:
            self._height = content
        draw_version()
        return choice

    def _button(self, label: str, icon: str = "", main: bool = False) -> bool:
        """A kit button the width of the menu, its icon before its label, with the thicker rim
        of a page's main button if `main`."""
        return kit.button(f"{icon}  {label}", (MENU_WIDTH, BUTTON_HEIGHT), main=main)

    def _fold(self, label: str) -> bool:
        """A row the width of the menu that opens or folds away what follows it; returns
        whether it is open."""
        opened = label in self._unfolded
        if kit.arrow_row(label, f"##fold{label}", opened=opened):
            self._unfolded ^= {label}
            opened = not opened
        return opened

    def _draw_main(self) -> MenuChoice | None:
        if self._button("New game", fa.ICON_FA_PLAY, main=True):
            self.go_to("new")
        if self._button("Tutorial", fa.ICON_FA_GRADUATION_CAP):
            self.go_to("tutorial")
        if self._button("Load game", fa.ICON_FA_FOLDER_OPEN):
            self.go_to("load")
        if IN_BROWSER:
            leave = self._button("Go back", fa.ICON_FA_ARROW_LEFT)
        else:
            leave = self._button("Quit", fa.ICON_FA_POWER_OFF)
        if leave:
            return QuitChoice()
        imgui.spacing()
        draw_sound_controls(MENU_WIDTH)
        return None

    def _draw_tutorial(self) -> MenuChoice | None:
        """The tutorial's chapters, each to start from, the first with the railway still to
        build."""
        picked = None
        for index, chapter in enumerate(CHAPTERS):
            if self._button(f"{index + 1}. {chapter.title}", main=not index):
                picked = index
            about = f"{chapter.about}, about {chapter.minutes} minutes"
            room = MENU_WIDTH - imgui.calc_text_size(about).x
            imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + max(room, 0.0) / 2)
            imgui.text_disabled(about)
            imgui.spacing()
        if self._button("Back", fa.ICON_FA_ARROW_LEFT):
            self.go_to("main")
        if picked is None:
            return None
        self.error = ""
        return TutorialChoice(picked)

    def _draw_new(self) -> MenuChoice | None:
        imgui.text("Map")
        if imgui.begin_combo("##map", self.map.value, imgui.ComboFlags_.height_large.value):
            for level, choices in maps_by_level():
                imgui.separator_text(level)
                for choice in choices:
                    if imgui.selectable(choice.value, self.map == choice)[0]:
                        self.map = choice
            imgui.end_combo()
        imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + MENU_WIDTH)
        imgui.text_disabled(map_note(self.map))
        imgui.pop_text_wrap_pos()
        imgui.spacing()
        imgui.text("If you don't like any of these:")
        world = world_maps_available()
        imgui.begin_disabled(not world)
        yolo = imgui.button(f"{fa.ICON_FA_RANDOM}  Yolo! random map", (MENU_WIDTH, 0))
        imgui.end_disabled()
        if not world:
            tip(
                "Needs the world's map data: uv run python tools/build_world_files.py",
                disabled=True,
            )
        if yolo:
            self.error = ""
            return NewGameChoice(self.random_settings())
        imgui.spacing()
        _, self.show_map_growing = imgui.checkbox("Show map generation", self.show_map_growing)
        imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + MENU_WIDTH)
        colored(BRASS, "Shows the map as its towns grow; loading takes about a minute longer.")
        imgui.pop_text_wrap_pos()
        imgui.spacing()
        self._draw_difficulty()
        imgui.spacing()
        self.start_year = allowed_start_year(self.start_year)
        if self._fold("Advanced options"):
            self._draw_advanced()
        if self._fold("Cheats"):
            self._draw_cheats()
        imgui.separator()
        imgui.spacing()
        if self._button("Start", fa.ICON_FA_PLAY, main=True):
            self.error = ""
            return NewGameChoice(self.settings())
        if self._button("Back", fa.ICON_FA_ARROW_LEFT):
            self.go_to("main")
        return None

    def choose_difficulty(self, difficulty: Difficulty) -> None:
        """Picks a difficulty, with the cash it starts the company with."""
        self.difficulty = difficulty
        self.cash = int(START_CASHES[difficulty])

    def _draw_difficulty(self) -> None:
        imgui.text("Difficulty")
        for index, difficulty in enumerate(Difficulty):
            if index:
                imgui.same_line(0, 18)
            if imgui.radio_button(difficulty.value, self.difficulty == difficulty):
                self.choose_difficulty(difficulty)
        gap = imgui.get_style().item_spacing.x
        figures = difficulty_figures(self.difficulty)
        width = (MENU_WIDTH - gap * (len(figures) - 1)) / len(figures)
        for index, (icon, label, value, what) in enumerate(figures):
            if index:
                imgui.same_line()
            kit.stat_tile(icon, label, value, width, what)
        imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + MENU_WIDTH)
        imgui.text_disabled(BANKRUPTCY_NOTE)
        imgui.pop_text_wrap_pos()
        imgui.spacing()

    def _draw_advanced(self) -> None:
        imgui.text("Seed")
        imgui.set_next_item_width(MENU_WIDTH - 40)
        _, self.seed = imgui.input_int("##seed", self.seed, 0)
        self.seed = min(max(self.seed, 0), SEEDS - 1)
        imgui.same_line(0, 4)
        if imgui.button(fa.ICON_FA_RANDOM, (36, 0)):
            self.seed = random_seed()
        tip("A new random seed")
        imgui.text_disabled("The same seed and map grow the same towns.")
        imgui.spacing()
        imgui.text("Play begins in")
        _, year = imgui.slider_int(
            "##start year",
            self.start_year,
            EARLIEST_START_YEAR,
            END_YEAR - 1,
            flags=imgui.SliderFlags_.always_clamp.value,
        )
        self.start_year = allowed_start_year(year)
        colored(BRASS, f"{START_YEAR} is suggested.")
        imgui.text_disabled(
            f"Towns grow for {self.start_year - HISTORY_START} years from {HISTORY_START} first; "
            "more years take longer to set up."
        )
        imgui.spacing()

    def _draw_cheats(self) -> None:
        imgui.text_disabled("For trying the game out while it is made.")
        imgui.text("Starting money")
        _, self.cash = imgui.input_int("##cash", self.cash, CASH_STEP, CASH_STEP * 10)
        self.cash = min(max(self.cash, 0), MOST_CASH)
        usual = START_CASHES[self.difficulty]
        imgui.text_disabled(
            f"{dollars(self.cash)}; the usual {self.difficulty.value} start is {dollars(usual)}."
        )
        imgui.text("A stand-in player runs the railway first for (years)")
        _, self.stand_in_years = imgui.slider_int(
            "##stand-in", self.stand_in_years, 0, END_YEAR - self.start_year
        )
        imgui.spacing()

    def _brought_in(self, name: str) -> None:
        self.listing = self.saves.listing()
        self.selected = name

    def _draw_load(self) -> MenuChoice | None:
        self.selected, chosen = draw_save_list(self.listing, self.selected, 320.0)
        loadable = any(info.name == self.selected and info.problem is None for info in self.listing)
        message = draw_file_buttons(
            self.files, self.saves, self.selected, MENU_WIDTH, self._brought_in
        )
        if message:
            self.note = message
        if self.note:
            imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + MENU_WIDTH)
            imgui.text_disabled(self.note)
            imgui.pop_text_wrap_pos()
        imgui.text_disabled(f"Saves are kept in {self.saves.folder}")
        imgui.begin_disabled(not loadable)
        clicked = self._button("Load", fa.ICON_FA_FOLDER_OPEN, main=True)
        imgui.end_disabled()
        if self._button("Back", fa.ICON_FA_ARROW_LEFT):
            self.go_to("main")
        if loadable and self.selected and (clicked or chosen):
            self.error = ""
            return LoadChoice(self.selected)
        return None


def _layout_only() -> bool:
    """Whether the web page wants the layout behind the menu alone (web/index.html): while its
    first screen stands over the menu, or asked for with &backdrop, to take the picture of it the
    page shows while the game loads."""
    if not IN_BROWSER:
        return False
    import js

    hidden = bool(getattr(js, "railroadsMenuHidden", False))
    return hidden or "backdrop" in str(js.location.search)


def _draw_title() -> None:
    """The game's name on the wood above the menu's page, in spaced bone capitals as the windows'
    titles (railroads.ui.kit), between bronze lines."""
    draw_list = imgui.get_window_draw_list()
    at = imgui.get_cursor_screen_pos()
    width = imgui.get_content_region_avail().x
    name = "RAILHUB"
    wide = spaced(name, GAME_TITLE_SCALE)
    tall = imgui.get_font_size() * GAME_TITLE_SCALE
    left = at.x + (width - wide) / 2
    spaced_text(draw_list, (left, at.y + TITLE_EDGE), name, BONE, GAME_TITLE_SCALE)
    middle = at.y + TITLE_EDGE + tall / 2
    line = rgba_u32(BRONZE)
    draw_list.add_line((at.x + TITLE_GAP, middle), (left - TITLE_GAP, middle), line, 1.5)
    draw_list.add_line(
        (left + wide + TITLE_GAP, middle), (at.x + width - TITLE_GAP, middle), line, 1.5
    )
    imgui.dummy((width, tall + 2 * TITLE_EDGE))


def grown_towards(shown: float, wanted: float, seconds: float) -> float:
    """How tall the menu is drawn after `seconds` more of growing or shrinking from `shown`
    towards `wanted`, a share of the way each moment so it eases in, at `wanted` once within
    half a pixel; at once when nothing was shown yet."""
    if not shown:
        return wanted
    shown += (wanted - shown) * min(1.0, seconds * MENU_EASING)
    return wanted if abs(wanted - shown) < 0.5 else shown
