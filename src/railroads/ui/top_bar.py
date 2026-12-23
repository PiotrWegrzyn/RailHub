"""The bar along the top of the window: at its left the date over the era and the keys running the
game, in its middle the board with the company's money (railroads.ui.money_board), and at its right
the buttons opening the supply and demand boards, the reports, the help and the menu
(railroads.ui.game_menu). Under the board hang the plates saying that time stands still and what
just happened, such as an autosave. What works the map is over the map's corner instead
(railroads.ui.map_view)."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.clock import SPEEDS, GameClock
from railroads.sim.level_perks import era_brings
from railroads.sim.tiles import ERAS, Tiles
from railroads.ui import kit, money_board
from railroads.ui.game_menu import draw_menu, menu_open, open_menu
from railroads.ui.map_input import key_pressed
from railroads.ui.money_board import Board, draw_money_board
from railroads.ui.palette import BONE, BONE_DIM, BRONZE, CHERRY
from railroads.ui.spotlight import spot, unlocked
from railroads.ui.theme import plate_reaches, rgba_u32, toggle_button

if TYPE_CHECKING:
    from railroads.sim.game import Game
    from railroads.ui.app import App

type Vec2 = tuple[float, float]

# How tall the bar is, how far in from its ends its two groups stand, and the room between the date
# and the keys, between the buttons, and between either group and the board.
HEIGHT = 44.0
LEFT = 14.0
RIGHT = 12.0
DATE_GAP = 14.0
BUTTON_GAP = 6.0
BOARD_GAP = 8.0
# How big the date and the era under it are written, how far down the bar the middle of each lies,
# and the room the widest date takes.
DATE_SIZE = 16.0
ERA_SIZE = 13.0
DATE_AT = 13.5
ERA_AT = 31.0
DATE_WIDTH = 96.0
# How tall the buttons are, how wide one showing its icon alone is, and the room beside the words of
# the others.
BUTTON_HEIGHT = 30.0
ICON_WIDTH = 34.0
BUTTON_ROOM = 12.0
BOARDS = f"{fa.ICON_FA_BALANCE_SCALE}  Supply & demand"
REPORTS = f"{fa.ICON_FA_CHART_BAR}  Reports"
HELP = f"{fa.ICON_FA_QUESTION_CIRCLE}  Help"
MENU = f"{fa.ICON_FA_BARS}  Menu"
# The keys running the game (kit.joined_keys), and where they start and end.
TIME_KEYS = (
    (fa.ICON_FA_PAUSE, "Stop time while you build (Space)", ""),
    *((f"x{n}", f"Run {n} times as fast (- and = change speed)", f"speed:{n}") for n in SPEEDS),
)
KEYS_LEFT = LEFT + DATE_WIDTH + DATE_GAP
KEYS_RIGHT = KEYS_LEFT + len(TIME_KEYS) * kit.KEY[0]
# How much larger than the text around it the plate over a paused game is written, the room beside
# and above and below the text of a plate, the room between two of them, and how wide a notice may
# be before it runs on to another line.
PAUSE_TEXT = f"{fa.ICON_FA_PAUSE}  PAUSED  -  Space to go on"
PAUSE_SCALE = 1.1
PLATE_PADDING = 14.0
PLATE_RISE = 5.0
PLATE_GAP = 6.0
PLATE_ROUNDING = 6.0
NOTICE_WIDTH = 420.0
# A plate's window: no frame or background of its own, and the mouse passes through it.
PLATE_FLAGS = (
    imgui.WindowFlags_.no_decoration.value
    | imgui.WindowFlags_.no_background.value
    | imgui.WindowFlags_.no_inputs.value
    | imgui.WindowFlags_.no_saved_settings.value
    | imgui.WindowFlags_.no_focus_on_appearing.value
    | imgui.WindowFlags_.no_nav.value
)


@dataclass(frozen=True)
class Fit:
    """How much of its words the bar has room for: the names of the buttons, the menu's too, and
    the year the goal is set for; and whether the board hangs through the bar or under it."""

    named: bool
    menu_named: bool
    year: bool
    through: bool = True


# From the widest window to the narrowest.
FITS = (
    Fit(named=True, menu_named=True, year=True),
    Fit(named=False, menu_named=True, year=True),
    Fit(named=False, menu_named=False, year=True),
    Fit(named=False, menu_named=False, year=False),
    Fit(named=False, menu_named=True, year=True, through=False),
    Fit(named=False, menu_named=False, year=True, through=False),
)


@dataclass(frozen=True)
class Hung:
    """Where the board hangs on the screen: its left and right edges and its foot."""

    left: float
    right: float
    foot: float

    @property
    def middle(self) -> float:
        return (self.left + self.right) / 2


def draw_top_bar(app: App) -> Hung:
    """Draws the bar, a band of fluted walnut edged in bronze, with the board and the menu, and
    leaves the cursor where the map starts; returns where the board hangs."""
    _hear_keys(app.clock)
    corner, width = imgui.get_window_pos(), imgui.get_window_width()
    foot = corner.y + HEIGHT
    draw = imgui.get_window_draw_list()
    kit.wood_rect(draw, corner, (corner.x + width, foot), 0.0, fill=True)
    fit, board, buttons = _fitted(app.game, width)
    right = corner.x + width - RIGHT
    _draw_date(app.clock, app.view.railway.tiles, corner)
    _draw_keys(app.clock, corner)
    _draw_buttons(app, fit, (right - buttons, corner.y))
    left = corner.x + (width - board.width) / 2
    if fit.through:
        left = min(left, right - buttons - BOARD_GAP - board.width)
        left = max(left, corner.x + KEYS_RIGHT + BOARD_GAP)
    top = corner.y if fit.through else foot - 2
    draw_money_board(app.game, board, left, top)
    draw_menu(app, (right, foot + 4))
    hung = Hung(left, left + board.width, top + money_board.HEIGHT)
    plate_reaches(pause_plate(hung)[1][1])
    imgui.set_cursor_pos((imgui.get_style().window_padding.x, HEIGHT))
    return hung


def _hear_keys(clock: GameClock) -> None:
    if imgui.get_io().want_text_input:
        return
    if key_pressed(imgui.Key.minus, imgui.Key.keypad_subtract):
        clock.faster(-1)
    if key_pressed(imgui.Key.equal, imgui.Key.keypad_add):
        clock.faster(1)
    if key_pressed(imgui.Key.space):
        clock.paused = not clock.paused


def _fitted(game: Game, width: float) -> tuple[Fit, Board, float]:
    """How much a bar this wide has room for, the board as it then is, and how much room its
    buttons take."""
    whole = Board.of(game)
    for fit in FITS:
        board = whole if fit.year else Board.of(game, year=False)
        buttons = sum(_button_width(label, fit.named) for label in (BOARDS, REPORTS, HELP))
        buttons += _button_width(MENU, fit.menu_named) + 3 * BUTTON_GAP
        room = width - KEYS_RIGHT - buttons - RIGHT - 2 * BOARD_GAP
        if room >= (board.width if fit.through else 0.0):
            break
    return fit, board, buttons


def _button_width(label: str, named: bool) -> float:
    return imgui.calc_text_size(label).x + 2 * BUTTON_ROOM if named else ICON_WIDTH


def _draw_date(clock: GameClock, tiles: Tiles, corner: imgui.ImVec2) -> None:
    """The date over the era, which tells on hover what it brought and what the next one waits
    for."""
    month, year = clock.date.split()
    left = corner.x + LEFT
    draw = imgui.get_window_draw_list()
    date = f"{clock.day} {month[:3]} {year}"
    kit.sized_text(draw, (left, corner.y + DATE_AT), date, BONE, DATE_SIZE, True)
    era = f"Era {tiles.era}"
    kit.sized_text(draw, (left, corner.y + ERA_AT), era, BONE_DIM, ERA_SIZE)
    imgui.set_cursor_screen_pos((left, corner.y))
    imgui.dummy((DATE_WIDTH, HEIGHT))
    if imgui.is_item_hovered():
        imgui.set_next_window_pos((left, corner.y + HEIGHT + money_board.TIP_GAP))
        _era_tip(tiles)


def _era_tip(tiles: Tiles) -> None:
    imgui.begin_tooltip()
    imgui.push_text_wrap_pos(imgui.get_font_size() * 28)
    since = tiles.era_years.get(tiles.era)
    imgui.text(f"Era {tiles.era} of {len(ERAS)}" + (f", since {since}" if since else ""))
    imgui.text_disabled(era_brings(tiles.era))
    imgui.text_disabled(
        "Stations count their room in the era's cars, so each new era's bigger cars give "
        "every station more room."
    )
    if tiles.era < len(ERAS):
        coming = ERAS[tiles.era]
        low = min(tiles.supply.values())
        imgui.text_disabled(
            f"Era {tiles.era + 1} comes once every supply tile is at level {coming.level}; "
            f"the lowest is at {low}."
        )
    imgui.pop_text_wrap_pos()
    imgui.end_tooltip()


def _draw_keys(clock: GameClock, corner: imgui.ImVec2) -> None:
    """The pause and the speeds, the one the game runs at lit, or ringed while it is paused."""
    imgui.set_cursor_screen_pos((corner.x + KEYS_LEFT, corner.y + (HEIGHT - kit.KEY[1]) / 2))
    speed = SPEEDS.index(clock.speed) + 1 if clock.speed in SPEEDS else None
    lit, waiting = (0, speed) if clock.paused else (speed, None)
    pressed = kit.joined_keys(TIME_KEYS, lit, waiting)
    if pressed == 0:
        clock.paused = not clock.paused
    elif pressed is not None:
        clock.speed, clock.paused = SPEEDS[pressed - 1], False


def _draw_buttons(app: App, fit: Fit, corner: Vec2) -> None:
    imgui.set_cursor_screen_pos((corner[0], corner[1] + (HEIGHT - BUTTON_HEIGHT) / 2))
    with kit.wood_buttons():
        with unlocked("boards", app.tiles.open):
            if _button(BOARDS, fit.named, app.tiles.open, "Supply and demand (Y)"):
                app.tiles.open = not app.tiles.open
        spot("boards")
        imgui.same_line(0, BUTTON_GAP)
        with unlocked("reports", app.reports.open):
            if _button(REPORTS, fit.named, app.reports.open, "Reports (G)"):
                app.reports.open = not app.reports.open
        spot("reports")
        imgui.same_line(0, BUTTON_GAP)
        if _button(HELP, fit.named, app.help.open, "Buildings, goods and engines (H)"):
            app.help.open = not app.help.open
        imgui.same_line(0, BUTTON_GAP)
        if _button(MENU, fit.menu_named, menu_open(), "Save and load, sound, main menu (Esc)"):
            open_menu()
        spot("menu")


def _button(label: str, named: bool, on: bool, what: str) -> bool:
    """A button of the bar, its icon alone unless it is `named`."""
    size = (_button_width(label, named), BUTTON_HEIGHT)
    return toggle_button(label if named else label[0], on, what, size)


def pause_plate(hung: Hung) -> tuple[Vec2, Vec2]:
    """The corners of the plate saying time stands still: under the middle of the board."""
    size = imgui.get_font_size() * PAUSE_SCALE
    half = kit.sized(PAUSE_TEXT, size) / 2 + PLATE_PADDING
    top = hung.foot + 1
    return (hung.middle - half, top), (hung.middle + half, top + size + 2 * PLATE_RISE)


def draw_pause_banner(hung: Hung) -> None:
    """The plate saying time stands still (pause_plate), above where big windows open
    (theme.window_top), so it covers none of their titles."""
    low, high = pause_plate(hung)
    _hang("pause", low, high, PAUSE_TEXT, imgui.get_font_size() * PAUSE_SCALE)


def draw_notice(hung: Hung, notice: str, failed: bool, paused: bool) -> None:
    """What just happened, on a plate of its own under the board for as long as it is news, a
    cherry one for what `failed`: beside the plate of a `paused` game, or under it where there
    is no room for all of it there."""
    text = f"{fa.ICON_FA_EXCLAMATION_TRIANGLE if failed else fa.ICON_FA_CHECK}  {notice}"
    screen = imgui.get_io().display_size.x
    (_, top), (beside, under) = pause_plate(hung)
    line = imgui.get_font_size()
    room = min(NOTICE_WIDTH, screen - 2 * PLATE_GAP) - 2 * PLATE_PADDING
    size = imgui.calc_text_size(text, wrap_width=room)
    width, height = size.x + 2 * PLATE_PADDING, under - top + size.y - line
    left = min(max(hung.middle - width / 2, PLATE_GAP), screen - PLATE_GAP - width)
    if paused:
        beside += PLATE_GAP
        if size.y < 2 * line and beside + width <= screen - PLATE_GAP:
            left = beside
        else:
            top = under + PLATE_GAP
    _hang("notice", (left, top), (left + width, top + height), text, line, room, failed)


def _hang(
    name: str,
    low: Vec2,
    high: Vec2,
    text: str,
    size: float,
    wrap: float = 0.0,
    alarm: bool = False,
) -> None:
    """A plate of walnut, or of cherry for an `alarm`, hanging over the map in front of every
    window but under the tooltips and taking no clicks, its text `size` tall."""
    imgui.set_next_window_pos(low)
    imgui.set_next_window_size((high[0] - low[0], high[1] - low[1]))
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(0, 0))
    imgui.push_style_var(imgui.StyleVar_.window_border_size, 0.0)
    imgui.begin(f"##{name} plate", None, PLATE_FLAGS)
    imgui.pop_style_var(2)
    imgui.internal.bring_window_to_display_front(imgui.internal.get_current_window())
    draw = imgui.get_window_draw_list()
    corners = imgui.ImDrawFlags_.round_bottom.value
    if alarm:
        draw.add_rect_filled(low, high, rgba_u32(CHERRY), PLATE_ROUNDING, corners)
        draw.add_rect(low, high, rgba_u32(BRONZE), PLATE_ROUNDING, 2.0, corners)
    else:
        kit.wood_rect(draw, low, high, PLATE_ROUNDING, corners, fill=True)
    imgui.push_font(None, size)
    tall = imgui.calc_text_size(text, wrap_width=wrap or -1.0).y
    imgui.pop_font()
    at = (low[0] + PLATE_PADDING, (low[1] + high[1] - tall) / 2)
    draw.add_text(imgui.get_font(), size, at, rgba_u32(BONE), text, wrap)
    imgui.end()
