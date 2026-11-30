"""The menu the game opens on: start a new game with its settings chosen first, play the
tutorial, load a saved one, or quit."""

import secrets
from dataclasses import dataclass, field, replace
from typing import Literal

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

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
from railroads.sim.lots import START_LOTS
from railroads.sim.tilemap import START_SHARE
from railroads.ui.menu_scene import MenuScene
from railroads.ui.ornate import DEEP, EDGE, GLOW, bar_buttons, frame_rect, rule, spaced, spaced_text
from railroads.ui.save_files import (
    IN_BROWSER,
    BrowserFiles,
    DesktopFiles,
    draw_file_buttons,
    save_files,
)
from railroads.ui.saves_window import draw_save_list
from railroads.ui.theme import BRASS, GONE, TEXT, TEXT_DIM, color_u32, colored, tip
from railroads.version import VERSION
from railroads.words import counted, dollars

MENU_WIDTH = 460.0
BUTTON_HEIGHT = 40.0
CASH_STEP = 10_000
MOST_CASH = 10_000_000
SEEDS = 1_000_000
GAME_TITLE_SCALE = 2.0
# The room on the title's brass plate round the name: at its ends and above and below it.
PLATE_SIDE = 40.0
PLATE_EDGE = 12.0
PLATE_RIM = (0.3, 0.19, 0.07, 1.0)
PLATE_FACE = (0.74, 0.54, 0.25, 1.0)
PLATE_SHEEN = (0.95, 0.78, 0.46, 0.45)
PLATE_SHADE = (0.35, 0.22, 0.08, 0.35)
PLATE_BEAD = (0.4, 0.26, 0.09, 0.9)
PLATE_LIT = (1.0, 0.9, 0.66, 0.55)
PLATE_SUNK = (0.2, 0.12, 0.05, 1.0)
ENAMEL = (0.1, 0.075, 0.06, 0.96)
ENAMEL_SHEEN = (1.0, 0.92, 0.8, 0.035)
ENAMEL_LIT = (1.0, 0.85, 0.6, 0.12)
TEXT_SOFT = (0.86, 0.8, 0.71, 1.0)
# The room round the menu inside its frame, and the panel behind it.
PANEL_PAD = 20.0
# The share of the screen from its top in the middle of which the panel stands, as far as it
# fits, over the back of the layout behind it.
PANEL_SPACE = 0.4
# How fast the menu grows or shrinks to what it holds: the share of the way a second.
MENU_EASING = 14.0
PANEL_BG = (DEEP[0], DEEP[1], DEEP[2], 0.94)

Page = Literal["main", "new", "load"]


@dataclass(frozen=True)
class NewGameChoice:
    settings: Settings


@dataclass(frozen=True)
class LoadChoice:
    name: str


@dataclass(frozen=True)
class TutorialChoice:
    pass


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


def map_note(choice: MapChoice) -> str:
    """What the menu says under the chosen map: how much of it a game starts on, the seven lots
    in its middle (railroads.sim.lots), and what is on it."""
    baked = choice.start_map
    if baked is None:
        return "A mostly-land spot anywhere in the world, picked by the seed."
    bounds = baked.bounds
    area = round(bounds.width_km * bounds.height_km * START_SHARE, -3)
    return f"About {area:,.0f} km² to start, in {counted(len(START_LOTS))} hexagonal lots. {baked.about}"


def difficulty_text(difficulty: Difficulty) -> str:
    """What a difficulty sets, for the new game page."""
    factor = PRICE_FACTORS[difficulty]
    prices = "their usual prices" if factor == 1 else f"{factor:g} times their usual prices"
    return (
        f"You start with {dollars(START_CASHES[difficulty])} and goods pay {prices} all game. "
        f"Your company must be worth {dollars(TARGETS[difficulty])} on 1 January {END_YEAR}. Cash below "
        f"nothing for {BANKRUPT_MONTHS} months in a row ends the game."
    )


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
        top = max(16.0, (height * PANEL_SPACE - self._height) / 2)
        imgui.set_cursor_pos(((width - MENU_WIDTH) / 2 - PANEL_PAD, top))
        # A child window of the menu's width, so headers and lines end where the buttons do.
        imgui.push_style_color(imgui.Col_.child_bg, imgui.ImVec4(*PANEL_BG))
        imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(PANEL_PAD, PANEL_PAD))
        flags = imgui.ChildFlags_.always_use_window_padding.value
        if not self._shown:
            flags |= imgui.ChildFlags_.auto_resize_y.value
        no_scroll = (
            imgui.WindowFlags_.no_scrollbar.value | imgui.WindowFlags_.no_scroll_with_mouse.value
        )
        imgui.begin_child("##menu", (MENU_WIDTH + 2 * PANEL_PAD, self._shown), flags, no_scroll)
        imgui.pop_style_var()
        imgui.push_item_width(MENU_WIDTH)
        _draw_title()
        imgui.spacing()
        if self.error:
            imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + MENU_WIDTH)
            colored(GONE, self.error)
            imgui.pop_text_wrap_pos()
        imgui.spacing()
        with bar_buttons():
            choice = {"main": self._draw_main, "new": self._draw_new, "load": self._draw_load}[
                self.page
            ]()
        imgui.pop_item_width()
        content = imgui.get_cursor_pos_y() - imgui.get_style().item_spacing.y + PANEL_PAD
        imgui.end_child()
        imgui.pop_style_color()
        self._shown = grown_towards(self._shown, content, imgui.get_io().delta_time)
        if self.page == "main" or not self._height:
            self._height = content
        frame_rect(
            imgui.get_window_draw_list(),
            imgui.get_item_rect_min(),
            imgui.get_item_rect_max(),
            imgui.get_style().child_rounding,
        )
        draw_version()
        return choice

    def _button(self, label: str, icon: str = "") -> bool:
        return plaque(label, icon, MENU_WIDTH)

    def _fold(self, label: str) -> bool:
        """A heading the width of the menu, in spaced capitals with a caret and a fading rule,
        that opens or folds away what follows it; returns whether it is open."""
        opened = label in self._unfolded
        height = imgui.get_frame_height()
        if imgui.invisible_button(f"##fold{label}", (MENU_WIDTH, height)):
            self._unfolded ^= {label}
            opened = not opened
        low = imgui.get_item_rect_min()
        draw_list = imgui.get_window_draw_list()
        caret = fa.ICON_FA_CARET_DOWN if opened else fa.ICON_FA_CARET_RIGHT
        top = low.y + (height - imgui.get_font_size()) / 2
        colour = BRASS if opened or imgui.is_item_hovered() else TEXT_DIM
        draw_list.add_text((low.x, top), color_u32(colour), caret)
        name = label.upper()
        spaced_text(draw_list, (low.x + 16, top), name, colour, 0.9)
        end = low.x + 16 + spaced(name, 0.9) + 10
        rule(draw_list, end, low.x + MENU_WIDTH, low.y + height / 2, fade_left=False)
        return opened

    def _draw_main(self) -> MenuChoice | None:
        if self._button("New game", fa.ICON_FA_PLAY):
            self.go_to("new")
        if self._button("Tutorial", fa.ICON_FA_GRADUATION_CAP):
            self.error = ""
            return TutorialChoice()
        if self._button("Load game", fa.ICON_FA_FOLDER_OPEN):
            self.go_to("load")
        if IN_BROWSER:
            leave = self._button("Go back", fa.ICON_FA_ARROW_LEFT)
        else:
            leave = self._button("Quit", fa.ICON_FA_POWER_OFF)
        if leave:
            return QuitChoice()
        return None

    def _draw_new(self) -> MenuChoice | None:
        imgui.text("Map")
        if imgui.begin_combo("##map", self.map.value, imgui.ComboFlags_.height_large.value):
            for choice in MapChoice:
                if choice.offered and imgui.selectable(choice.value, self.map == choice)[0]:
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
        imgui.spacing()
        at = imgui.get_cursor_screen_pos()
        middle = at.y + 2
        draw_list = imgui.get_window_draw_list()
        rule(draw_list, at.x, at.x + MENU_WIDTH / 2, middle, fade_left=True)
        rule(draw_list, at.x + MENU_WIDTH / 2, at.x + MENU_WIDTH, middle, fade_left=False)
        imgui.dummy((MENU_WIDTH, 6))
        if self._button("Start", fa.ICON_FA_PLAY):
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
                imgui.same_line()
            if imgui.radio_button(difficulty.value, self.difficulty == difficulty):
                self.choose_difficulty(difficulty)
        imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + MENU_WIDTH)
        imgui.text_disabled(difficulty_text(self.difficulty))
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
        clicked = self._button("Load", fa.ICON_FA_FOLDER_OPEN)
        imgui.end_disabled()
        if self._button("Back", fa.ICON_FA_ARROW_LEFT):
            self.go_to("main")
        if loadable and self.selected and (clicked or chosen):
            self.error = ""
            return LoadChoice(self.selected)
        return None


def _draw_title() -> None:
    """The game's name cast on a brass plate, as a builder's plate on an engine: a rounded plate
    with a raised rim and a rivet at each end, the name sunk into it in spaced capitals, between
    fading rules."""
    draw_list = imgui.get_window_draw_list()
    at = imgui.get_cursor_screen_pos()
    name = "RAILHUB"
    wide = spaced(name, GAME_TITLE_SCALE)
    text_height = imgui.get_font_size() * GAME_TITLE_SCALE
    plate_width = wide + 2 * PLATE_SIDE
    plate_height = text_height + 2 * PLATE_EDGE
    left = at.x + (MENU_WIDTH - plate_width) / 2
    low = imgui.ImVec2(left, at.y)
    high = imgui.ImVec2(left + plate_width, at.y + plate_height)
    _draw_plate(draw_list, low, high)
    text_left = left + PLATE_SIDE
    text_top = at.y + PLATE_EDGE + 1
    spaced_text(draw_list, (text_left, text_top + 1), name, PLATE_LIT, GAME_TITLE_SCALE)
    spaced_text(draw_list, (text_left, text_top), name, PLATE_SUNK, GAME_TITLE_SCALE)
    middle = at.y + plate_height / 2
    rule(draw_list, at.x, left - 12, middle, fade_left=True)
    rule(draw_list, left + plate_width + 12, at.x + MENU_WIDTH, middle, fade_left=False)
    imgui.dummy((MENU_WIDTH, plate_height + 6))


def _draw_plate(draw_list: imgui.ImDrawList, low: imgui.ImVec2, high: imgui.ImVec2) -> None:
    """A cast brass plate: its shadow, a dark rim, a face lit from above, a raised bead round it
    and a rivet at each end."""
    rounding = (high.y - low.y) / 2
    draw_list.add_rect_filled(low + (0, 3), high + (0, 3), color_u32((0, 0, 0, 0.55)), rounding)
    draw_list.add_rect_filled(low, high, color_u32(PLATE_RIM), rounding)
    inner_low, inner_high = low + (2, 2), high - (2, 2)
    draw_list.add_rect_filled(inner_low, inner_high, color_u32(PLATE_FACE), rounding - 2)
    middle = (inner_low.y + inner_high.y) / 2
    top_flags = imgui.ImDrawFlags_.round_top.value
    draw_list.add_rect_filled(
        inner_low, (inner_high.x, middle), color_u32(PLATE_SHEEN), rounding - 2, top_flags
    )
    bottom_flags = imgui.ImDrawFlags_.round_bottom.value
    draw_list.add_rect_filled(
        (inner_low.x, middle + (inner_high.y - middle) * 0.35),
        inner_high,
        color_u32(PLATE_SHADE),
        rounding - 2,
        bottom_flags,
    )
    draw_list.add_rect(
        low + (5, 5), high - (5, 5), color_u32(PLATE_BEAD), rounding - 5, thickness=1.5
    )
    draw_list.add_rect(low + (6, 6), high - (4, 4), color_u32(PLATE_LIT), rounding - 5)
    for x in (low.x + rounding, high.x - rounding):
        centre = (x, (low.y + high.y) / 2)
        draw_list.add_circle_filled(centre, 4.0, color_u32(PLATE_RIM))
        draw_list.add_circle_filled((centre[0] - 0.8, centre[1] - 0.8), 2.6, color_u32(PLATE_FACE))
        draw_list.add_circle_filled((centre[0] - 1.2, centre[1] - 1.4), 1.0, color_u32(PLATE_LIT))


def plaque(label: str, icon: str, width: float) -> bool:
    """A button drawn as a dark enamel plaque edged in brass, its label in cream after its icon
    in brass; under the mouse it lights up warm and a small brass hexagon marks it, and pressed
    it sinks. Returns whether it was clicked."""
    clicked = imgui.invisible_button(f"##{label}", (width, BUTTON_HEIGHT))
    hovered, held = imgui.is_item_hovered(), imgui.is_item_active()
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    draw_list = imgui.get_window_draw_list()
    rounding = 5.0
    draw_list.add_rect_filled(low + (0, 2), high + (0, 2), color_u32((0, 0, 0, 0.4)), rounding)
    draw_list.add_rect_filled(low, high, color_u32(ENAMEL), rounding)
    top_flags = imgui.ImDrawFlags_.round_top.value
    middle = (low.y + high.y) / 2
    draw_list.add_rect_filled(low, (high.x, middle), color_u32(ENAMEL_SHEEN), rounding, top_flags)
    if hovered:
        glow = (color_u32((*GLOW, a)) for a in (0.05, 0.05, 0.2, 0.2))
        draw_list.add_rect_filled_multi_color(low + (1, 1), high - (1, 1), *glow)
    edge = (*GLOW, 0.95) if hovered else EDGE
    draw_list.add_rect(low, high, color_u32(edge), rounding)
    draw_list.add_line(
        (low.x + rounding, low.y + 1.5), (high.x - rounding, low.y + 1.5), color_u32(ENAMEL_LIT)
    )
    sunk = 1.0 if held else 0.0
    gap = 9.0
    icon_width = imgui.calc_text_size(icon).x if icon else 0.0
    text_width = imgui.calc_text_size(label).x
    wide = icon_width + (gap if icon else 0.0) + text_width
    x = low.x + (width - wide) / 2
    y = low.y + (BUTTON_HEIGHT - imgui.get_font_size()) / 2 + sunk
    if icon:
        draw_list.add_text((x, y), color_u32(BRASS), icon)
        x += icon_width + gap
    draw_list.add_text((x, y), color_u32(TEXT if hovered else TEXT_SOFT), label)
    if hovered:
        _hexagon(draw_list, (low.x + 18, middle + sunk), 5.0)
        _hexagon(draw_list, (high.x - 18, middle + sunk), 5.0)
    return clicked


def _hexagon(draw_list: imgui.ImDrawList, centre: tuple[float, float], radius: float) -> None:
    """A small brass hexagon, pointed at the top like the map's cells."""
    draw_list.add_ngon_filled(centre, radius, color_u32(BRASS), 6)


def grown_towards(shown: float, wanted: float, seconds: float) -> float:
    """How tall the menu is drawn after `seconds` more of growing or shrinking from `shown`
    towards `wanted`, a share of the way each moment so it eases in, at `wanted` once within
    half a pixel; at once when nothing was shown yet."""
    if not shown:
        return wanted
    shown += (wanted - shown) * min(1.0, seconds * MENU_EASING)
    return wanted if abs(wanted - shown) < 0.5 else shown
