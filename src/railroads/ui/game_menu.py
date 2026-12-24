"""The menu the last button of the top bar opens, and Escape once it has nothing left to close,
holding what is wanted only now and then: the saves, the sound and the way back to the main menu,
with the game's name under its title and how many frames are drawn a second in small print at its
foot."""

from typing import TYPE_CHECKING

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.ui import kit
from railroads.ui.sound_controls import draw_sound_controls
from railroads.ui.spotlight import spot
from railroads.ui.theme import tip

if TYPE_CHECKING:
    from railroads.ui.app import App

MENU_POPUP = "Menu###game menu"
MENU_WIDTH = 290.0
SMALL_PRINT = 12.5
LEAVE_POPUP = "Leave this game?###leave"
LEAVE_WIDTH = 400.0


def menu_open() -> bool:
    return bool(imgui.is_popup_open(MENU_POPUP))


def open_menu() -> None:
    imgui.open_popup(MENU_POPUP)


def draw_menu(app: App, corner: tuple[float, float]) -> None:
    """The menu, if open, with its top right corner here, and the question it asks before leaving
    the game. Drawn in the window its button is in."""
    if _draw_entries(app, corner):
        imgui.open_popup(LEAVE_POPUP)
    draw_leave_popup(app)


def _draw_entries(app: App, corner: tuple[float, float]) -> bool:
    """The menu itself; returns whether its entry for the main menu was pressed."""
    name = kit.shortened(
        f"{app.title}, {app.game.goal.difficulty.value}", MENU_WIDTH - kit.TILE - kit.ROUND - 50
    )
    shown, still_open = kit.begin_menu(MENU_POPUP, fa.ICON_FA_BARS, MENU_WIDTH, corner, name)
    if not shown:
        return False
    leaves = False
    # The Escape that opened the menu is still down on its first frame, and may be held after it.
    escaped = imgui.is_key_pressed(imgui.Key.escape, repeat=False)
    closes = not still_open or (escaped and not imgui.is_window_appearing())
    if app.saves is not None and kit.menu_entry(fa.ICON_FA_SAVE, "Save and load", "F5"):
        app.toggle_saves()
        closes = True
    draw_sound_controls(imgui.get_content_region_avail().x)
    if app.saves is not None:
        leaves = kit.menu_entry(fa.ICON_FA_HOME, "Main menu")
        spot("leave")
    imgui.push_font(None, SMALL_PRINT)
    imgui.text_disabled(f"{imgui.get_io().framerate:.0f} FPS")
    imgui.pop_font()
    tip("Frames drawn a second; with nothing moving the game draws only about 10 to save power")
    if closes or leaves:
        imgui.close_current_popup()
    kit.end_menu()
    return leaves


def draw_leave_popup(app: App) -> None:
    """Asks before leaving the game for the main menu."""
    shown, still_open = kit.begin_dialog(LEAVE_POPUP, fa.ICON_FA_HOME, LEAVE_WIDTH)
    if not shown:
        return
    imgui.text_wrapped("Anything since your last save or autosave will be lost.")
    imgui.spacing()
    if kit.danger_button("Leave for the main menu"):
        app.menu_wanted = True
        imgui.close_current_popup()
    imgui.same_line()
    if kit.button("Stay") or imgui.is_key_pressed(imgui.Key.escape) or not still_open:
        imgui.close_current_popup()
    kit.end_dialog()
