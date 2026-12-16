"""The bar along the top of the window: the date and the game speeds beside it, the era, the money,
the company's worth against its target and any countdown to bankruptcy, the view's buttons (zoom,
the two minimaps and the search), the map's title and any notice such as an autosave, and the
buttons opening the reports, the supply and demand boards, the help, the saves and the main menu."""

from typing import TYPE_CHECKING

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.clock import MONTH_NAMES, SPEEDS
from railroads.sim.finance import Finances
from railroads.sim.level_perks import era_brings
from railroads.sim.tiles import ERAS, Tiles
from railroads.ui import kit
from railroads.ui.goal_view import draw_worth
from railroads.ui.map_input import key_pressed
from railroads.ui.ornate import diamond, spaced, spaced_text
from railroads.ui.palette import BRONZE_LIGHT
from railroads.ui.sound_controls import draw_speaker_button
from railroads.ui.spotlight import locked, spot, unlocked
from railroads.ui.theme import (
    BRASS,
    GONE,
    GROWN,
    color_u32,
    colored,
    plate_reaches,
    tip,
    toggle_button,
)
from railroads.words import dollars

if TYPE_CHECKING:
    from railroads.ui.app import App
    from railroads.ui.map_view import MapView

WINDOW_BUTTON_WIDTH = 30.0
# Below this window width the bar leaves out the target and the view's buttons (the wheel, M, W
# and F still do their work), so the speeds and the window buttons fit.
COMPACT_WIDTH = 1100.0
LEAVE_POPUP = "Leave this game?###leave"
LEAVE_WIDTH = 400.0
# How much larger than the text around it the plate over a paused game is written, and the room
# beside and above and below its text.
PAUSE_SCALE = 1.1
PAUSE_PADDING = 14.0
PAUSE_RISE = 4.0


def draw_top_bar(app: App) -> None:
    """The bar on a band of fluted walnut edged in bronze, its groups set apart by diamonds."""
    draw_list = imgui.get_window_draw_list()
    top = imgui.get_cursor_screen_pos().y
    draw_list.channels_split(2)
    draw_list.channels_set_current(1)
    with kit.wood_buttons():
        _draw_top_bar(app)
    draw_list.channels_set_current(0)
    pad = imgui.get_style().window_padding.y
    low = imgui.get_window_pos()
    bottom = top + imgui.get_frame_height() + pad - 2
    kit.wood_rect(draw_list, low, (low.x + imgui.get_window_width(), bottom), 0.0, fill=True)
    draw_list.channels_merge()
    plate_reaches(pause_plate((low.x, bottom), (low.x, bottom))[1][1])


def _draw_top_bar(app: App) -> None:
    clock = app.clock
    if not imgui.get_io().want_text_input:
        if key_pressed(imgui.Key.minus, imgui.Key.keypad_subtract):
            clock.faster(-1)
        if key_pressed(imgui.Key.equal, imgui.Key.keypad_add):
            clock.faster(1)
        if key_pressed(imgui.Key.space):
            clock.paused = not clock.paused
    imgui.align_text_to_frame_padding()
    start = imgui.get_cursor_pos_x()
    colored(BRASS, f"{fa.ICON_FA_CLOCK}  {clock.day} {clock.date}")
    imgui.same_line(start + date_width() + 8)
    if toggle_button(fa.ICON_FA_PAUSE, clock.paused, "Stop time while you build (Space)"):
        clock.paused = not clock.paused
    imgui.same_line(0, 2)
    for speed in SPEEDS:
        if toggle_button(
            f"x{speed}",
            clock.speed == speed and not clock.paused,
            f"Run {speed} times as fast (- and = change speed)",
        ):
            clock.speed, clock.paused = speed, False
        spot(f"speed:{speed}")
        imgui.same_line(0, 2)
    imgui.same_line(0, 6)
    diamond()
    imgui.same_line(0, 8)
    if draw_era(app.view.railway.tiles) and (app.tiles.open or not locked("boards")):
        app.tiles.open = not app.tiles.open
    imgui.same_line(0, 8)
    diamond()
    imgui.same_line(0, 8)
    draw_money(app.view.railway.finances)
    imgui.same_line(0, 8)
    diamond()
    imgui.same_line(0, 8)
    compact = imgui.get_window_width() < COMPACT_WIDTH
    draw_worth(app.game, target=not compact)
    if not compact:
        imgui.same_line(0, 8)
        diamond()
        imgui.same_line(0, 8)
        draw_view_controls(app.view)
    padding = imgui.get_style().window_padding.x
    buttons = 6 if app.saves is not None else 4
    edge = imgui.get_window_width() - padding - imgui.calc_text_size(frame_rate(100.0)).x
    right = edge - 8 - buttons * WINDOW_BUTTON_WIDTH - (buttons - 1) * 4
    title = app.title.upper()
    imgui.same_line(0, 8)
    room = right - imgui.get_cursor_pos_x() - 24
    if app.title and spaced(title) <= room:
        diamond()
        imgui.same_line(0, 8)
        imgui.dummy((spaced(title), imgui.get_frame_height()))
        at = imgui.get_item_rect_min()
        text_top = at.y + (imgui.get_frame_height() - imgui.get_font_size()) / 2
        spaced_text(imgui.get_window_draw_list(), (at.x, text_top), title, BRASS)
    if app.notice:
        imgui.same_line(0, 16)
        notice = kit.shortened(app.notice, right - imgui.get_cursor_pos_x() - 12)
        if notice:
            imgui.align_text_to_frame_padding()
            colored(GROWN, notice)
            if notice != app.notice:
                tip(app.notice)
    imgui.same_line(0, 8)
    imgui.same_line(max(right, imgui.get_cursor_pos_x()))
    size = (WINDOW_BUTTON_WIDTH, 0)
    draw_speaker_button(size)
    imgui.same_line(0, 4)
    with unlocked("reports", app.reports.open):
        if toggle_button(fa.ICON_FA_CHART_BAR, app.reports.open, "Reports (G)", size):
            app.reports.open = not app.reports.open
    spot("reports")
    imgui.same_line(0, 4)
    with unlocked("boards", app.tiles.open):
        if toggle_button(fa.ICON_FA_BALANCE_SCALE, app.tiles.open, "Supply and demand (Y)", size):
            app.tiles.open = not app.tiles.open
    spot("boards")
    imgui.same_line(0, 4)
    if toggle_button(
        fa.ICON_FA_QUESTION_CIRCLE, app.help.open, "Buildings, goods and engines (H)", size
    ):
        app.help.open = not app.help.open
    if app.saves is not None:
        imgui.same_line(0, 4)
        if toggle_button(fa.ICON_FA_SAVE, app.saves_window.open, "Save and load (F5)", size):
            app.toggle_saves()
        imgui.same_line(0, 4)
        if toggle_button(fa.ICON_FA_HOME, False, "Main menu", size):
            imgui.open_popup(LEAVE_POPUP)
        spot("menu")
        draw_leave_popup(app)
    rate = frame_rate(imgui.get_io().framerate)
    imgui.same_line(imgui.get_window_width() - padding - imgui.calc_text_size(rate).x)
    colored(BRASS, rate)
    tip("Frames drawn a second; with nothing moving the game draws only about 10 to save power")


def frame_rate(rate: float) -> str:
    """How many frames are drawn a second, in words."""
    return f"{rate:.0f} FPS"


PAUSE_TEXT = f"{fa.ICON_FA_PAUSE}  PAUSED  -  Space to go on"


def pause_plate(
    top_left: tuple[float, float], bottom_right: tuple[float, float]
) -> tuple[tuple[float, float], tuple[float, float]]:
    """The corners of the plate saying time stands still over a map with these corners: hanging
    from the middle of the top bar, just under it."""
    size = imgui.get_font_size() * PAUSE_SCALE
    width = imgui.calc_text_size(PAUSE_TEXT).x * PAUSE_SCALE
    middle = (top_left[0] + bottom_right[0]) / 2
    top = top_left[1] + 1
    return (
        (middle - width / 2 - PAUSE_PADDING, top),
        (middle + width / 2 + PAUSE_PADDING, top + size + 2 * PAUSE_RISE),
    )


def draw_pause_banner(top_left: tuple[float, float], bottom_right: tuple[float, float]) -> None:
    """The plate saying time stands still (pause_plate), in front of every window but under the
    tooltips, taking no clicks, and above where big windows open (theme.window_top), so it covers
    none of their titles."""
    low, high = pause_plate(top_left, bottom_right)
    imgui.set_next_window_pos(low)
    imgui.set_next_window_size((high[0] - low[0], high[1] - low[1]))
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(0, 0))
    imgui.push_style_var(imgui.StyleVar_.window_border_size, 0.0)
    imgui.begin("##pause plate", None, PLATE_FLAGS)
    imgui.pop_style_var(2)
    imgui.internal.bring_window_to_display_front(imgui.internal.get_current_window())
    draw_list = imgui.get_window_draw_list()
    kit.wood_rect(draw_list, low, high, 6.0, imgui.ImDrawFlags_.round_bottom.value, True)
    draw_list.add_text(
        imgui.get_font(),
        imgui.get_font_size() * PAUSE_SCALE,
        (low[0] + PAUSE_PADDING, low[1] + PAUSE_RISE),
        color_u32(BRASS),
        PAUSE_TEXT,
    )
    imgui.end()


# The pause plate's window: no frame or background of its own, and the mouse passes through it.
PLATE_FLAGS = (
    imgui.WindowFlags_.no_decoration.value
    | imgui.WindowFlags_.no_background.value
    | imgui.WindowFlags_.no_inputs.value
    | imgui.WindowFlags_.no_saved_settings.value
    | imgui.WindowFlags_.no_focus_on_appearing.value
    | imgui.WindowFlags_.no_nav.value
)


def draw_era(tiles: Tiles) -> bool:
    """The era in brass capitals, telling on hover what it brought and what the next one waits
    for; returns whether it was clicked, which opens the supply and demand boards."""
    label = f"ERA {tiles.era}"
    height = imgui.get_frame_height()
    clicked = imgui.invisible_button("##era", (spaced(label), height))
    at = imgui.get_item_rect_min()
    lit = BRONZE_LIGHT if imgui.is_item_hovered() else BRASS
    top = at.y + (height - imgui.get_font_size()) / 2
    spaced_text(imgui.get_window_draw_list(), (at.x, top), label, lit)
    if imgui.is_item_hovered():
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
        imgui.text_disabled("Click for the supply and demand boards.")
        imgui.pop_text_wrap_pos()
        imgui.end_tooltip()
    return clicked


def date_width() -> float:
    """How wide the date is in its longest month, so what follows it stays put."""
    return max(
        imgui.calc_text_size(f"{fa.ICON_FA_CLOCK}  88 {month} 8888").x for month in MONTH_NAMES
    )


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


def draw_money(finances: Finances) -> None:
    """The cash, on the current line, with this month's and last month's books on hover."""
    imgui.align_text_to_frame_padding()
    color = BRASS if finances.cash >= 0 else GONE
    colored(color, f"{fa.ICON_FA_MONEY_BILL}  {dollars(finances.cash)}")
    if imgui.is_item_hovered():
        imgui.begin_tooltip()
        for title, books in (
            ("This month", finances.month),
            ("Last month", finances.last_month),
        ):
            imgui.text(f"{title}: {dollars(sum(books.values()))}")
            for what, amount in sorted(books.items(), key=lambda item: -item[1]):
                colored(GROWN if amount >= 0 else GONE, f"   {dollars(amount)}")
                imgui.same_line()
                imgui.text_disabled(what)
        imgui.end_tooltip()


def draw_view_controls(view: MapView) -> None:
    """The view's buttons, on the current line: zoom, the two minimaps, the search and the growth
    window."""
    camera, minimap = view.camera, view.minimap
    if imgui.button(f"{fa.ICON_FA_SEARCH_MINUS}"):
        camera.zoom(-1, (0, 0), (0, 0))
    tip("Zoom out, or turn the wheel over the map")
    imgui.same_line(0, 4)
    if imgui.button(f"{fa.ICON_FA_SEARCH_PLUS}"):
        camera.zoom(1, (0, 0), (0, 0))
    tip("Zoom in, or turn the wheel over the map")
    imgui.same_line()
    if toggle_button(f"{fa.ICON_FA_MAP}", minimap.shown, "Map overview (M)"):
        minimap.shown = not minimap.shown
    imgui.same_line(0, 4)
    if toggle_button(f"{fa.ICON_FA_GLOBE}", minimap.world_shown, "World map (W)"):
        minimap.world_shown = not minimap.world_shown
    imgui.same_line()
    with unlocked("search", view.search.open):
        if toggle_button(f"{fa.ICON_FA_SEARCH}", view.search.open, "Find buildings (F)"):
            view.toggle_search()
    imgui.same_line(0, 4)
    growth = view.growth_window.open
    with unlocked("growth", growth):
        if toggle_button(f"{fa.ICON_FA_LEAF}", growth, "Growth: what may come up"):
            view.toggle_growth()
