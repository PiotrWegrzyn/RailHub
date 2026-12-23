"""The bar along the top with the board and the menu, and what works the map in its corner."""

import pytest
from imgui_bundle import imgui
from test_app_frame import context, frame, made_app, press_escape, windows_open
from test_tutorial import at_step, unlocked_after

from railroads.sim.clock import END_YEAR
from railroads.sim.game import Game
from railroads.tutorial.game import make_tutorial
from railroads.ui import kit, spotlight
from railroads.ui.app import App
from railroads.ui.build_menu import Tool
from railroads.ui.map_view import Lens
from railroads.ui.money_board import Board
from railroads.ui.top_bar import (
    BOARD_GAP,
    HEIGHT,
    ICON_WIDTH,
    KEYS_RIGHT,
    RIGHT,
    Hung,
    _fitted,
    pause_plate,
)

__all__ = ["context", "unlocked_after"]

type Box = tuple[float, float, float, float]

ANY_POPUP = imgui.PopupFlags_.any_popup_id.value | imgui.PopupFlags_.any_popup_level.value


def frame_of(app: App, width: float, height: float) -> None:
    """A frame of the game in a window of this size."""
    imgui.get_io().display_size = imgui.ImVec2(width, height)
    imgui.get_io().delta_time = 1 / 60
    imgui.new_frame()
    imgui.set_next_window_pos((0, 0))
    imgui.set_next_window_size((width, height))
    imgui.begin("Railroads")
    app.gui()
    imgui.end()
    imgui.render()


def box(name: str) -> Box:
    """The left, top, right and bottom of a window on the screen."""
    window = imgui.internal.find_window_by_name(name)
    assert window is not None
    (left, top), (wide, high) = window.pos, window.size
    return left, top, left + wide, top + high


def apart(one: Box, other: Box) -> bool:
    beside = one[2] <= other[0] or other[2] <= one[0]
    return beside or one[3] <= other[1] or other[3] <= one[1]


def click(app: App, x: float, y: float) -> None:
    io = imgui.get_io()
    for down in (False, False, True, True, False, False):
        io.add_mouse_pos_event(x, y)
        io.add_mouse_button_event(0, down)
        frame(app)


def middle_of(spot: str) -> tuple[float, float]:
    low, high = spotlight._places[spot]
    return (low.x + high.x) / 2, (low.y + high.y) / 2


@pytest.mark.parametrize("cash", [48_250.0, -12_400.0, 123_456_789.0])
@pytest.mark.parametrize("width", [500, 600, 800, 1000, 1280, 1440, 1920])
def test_nothing_in_the_bar_runs_into_anything_else(
    context: None, width: float, cash: float
) -> None:
    game = made_app().game
    game.finances.cash = cash
    imgui.new_frame()

    fit, board, buttons = _fitted(game, width)

    imgui.end_frame()
    left_for_the_board = width - KEYS_RIGHT - RIGHT - buttons - 2 * BOARD_GAP
    assert left_for_the_board >= (board.width if fit.through else -2 * BOARD_GAP)


def board_of(game: Game) -> Board:
    imgui.new_frame()
    board = Board.of(game)
    imgui.end_frame()
    return board


def test_the_board_counts_down_to_bankruptcy_while_the_cash_is_below_nothing(
    context: None,
) -> None:
    game = made_app().game
    game.finances.last_month = {"Cargo": 500.0}
    game.finances.cash = -1.0
    game.goal.months_in_red = 1

    board = board_of(game)

    assert board.debt
    assert board.under == f"Bankrupt in {game.goal.months_left} months"


@pytest.mark.parametrize(
    ("books", "under"),
    [
        ({}, None),
        ({"Cargo": 500.0, "Station upkeep": -200.0}, "+$300 last month"),
        ({"Cargo": 500.0, "Station upkeep": -1_500.0}, "-$1,000 last month"),
    ],
)
def test_the_board_tells_what_last_month_left_once_one_has_closed(
    context: None, books: dict[str, float], under: str | None
) -> None:
    game = made_app().game
    game.finances.last_month = books

    board = board_of(game)

    assert board.under == under


def test_the_goal_reads_reached_only_while_the_company_is_worth_it(context: None) -> None:
    game = made_app().game
    game.goal.reached = "March 1990"
    game.finances.cash = game.goal.target
    worth_it = board_of(game)
    game.finances.cash = 0.0

    no_longer = board_of(game)

    assert worth_it.goal.endswith("reached")
    assert no_longer.goal.endswith(f"by {END_YEAR}")


@pytest.mark.parametrize(("met", "word"), [(True, "met"), (False, "missed")])
def test_the_goal_reads_met_or_missed_once_its_day_has_passed(
    context: None, met: bool, word: str
) -> None:
    game = made_app().game
    game.goal.met = met

    board = board_of(game)

    assert board.goal.endswith(word)


def test_escape_closes_the_menu_and_leaves_the_windows_open(context: None) -> None:
    app = made_app()
    app.view.build.choose(Tool.NONE)
    frame(app)
    click(app, 1280 - RIGHT - ICON_WIDTH / 2, HEIGHT / 2)
    opened = imgui.is_popup_open("", ANY_POPUP)

    press_escape(app)

    assert opened and not imgui.is_popup_open("", ANY_POPUP)
    assert all(windows_open(app))


def test_the_menu_asks_before_it_leaves_for_the_main_menu(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []
    app = at_step(make_tutorial(), "Your own game")
    app.saves = object()  # type: ignore[assignment]
    monkeypatch.setattr(kit, "danger_button", lambda label: asked.append(label) or len(asked) > 1)
    click(app, *middle_of("menu"))
    frame(app)
    before = app.menu_wanted

    click(app, *middle_of("leave"))

    assert asked and not before
    assert app.menu_wanted


@pytest.mark.parametrize("minimap", [True, False])
@pytest.mark.parametrize("width", [600, 800, 1000, 1280, 1920])
def test_the_buttons_of_the_map_keep_clear_of_the_build_bar(
    context: None, width: float, minimap: bool
) -> None:
    app = App(made_app().view)
    app.view.minimap.shown = minimap

    for _ in range(3):
        frame_of(app, width, 800)

    assert apart(box("##map corner"), box("##build bar"))


@pytest.mark.parametrize("height", [657, 720, 800, 1080])
def test_the_tutorial_keeps_clear_of_the_buttons_zooming_the_map_with_a_station_in_hand(
    context: None, height: float
) -> None:
    app = at_step(make_tutorial(), "A station")
    app.view.build.choose(Tool.STATION)

    for _ in range(3):
        frame_of(app, 1280, height)

    place = app._tutorial_place()
    assert apart(box(f"###tutorial {place.value}"), box("##map corner"))


def test_the_growth_lens_opens_and_closes_with_its_window(context: None) -> None:
    view = made_app().view

    view._pick_lens(Lens.GROWTH)
    with_the_lens = view.growth_window.open
    view._pick_lens(Lens.GROWTH)

    assert with_the_lens and not view.growth_window.open
    assert view.lens is None


def test_big_windows_end_above_the_foot_of_a_low_screen(context: None) -> None:
    # Sizes kept from other tests would come before those the windows open at.
    imgui.get_io().set_ini_filename("")
    app = made_app()

    for _ in range(3):
        frame_of(app, 1280, 640)

    feet = [box(name)[3] for name in ("###Reports", "###help")]
    assert max(feet) <= 640


def test_the_plate_of_a_paused_game_hangs_under_the_middle_of_the_board(context: None) -> None:
    hung = Hung(left=400.0, right=700.0, foot=68.0)
    imgui.new_frame()

    (left, top), (right, _) = pause_plate(hung)

    imgui.end_frame()
    assert (left + right) / 2 == pytest.approx(hung.middle)
    assert top >= hung.foot
