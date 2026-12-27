"""The windows' style kit: the palette of docs/principles.md and the ready pieces every window is
built from, so windows look alike and a change to a piece changes them all.

A kit window is a fluted walnut frame with a bronze rim: a gunmetal tile holding its icon, its
title in spaced bone capitals on the wood with a line under it, small round gunmetal buttons at
its right with the close cross last, and what it holds on a cream page with a bronze edge,
scrolling under the title (begin_window, end_window). On the page, ink on cream: section heads,
bars with their amounts on them, bronze-rimmed cream buttons, help marks and rows opening more
with an arrow. Beside a window a drawer slides out level with its top, like the next page of a
book (begin_drawer, end_drawer), a question the game waits on, such as buying land, stands in the
middle of the screen over the dimmed map (begin_dialog, end_dialog), and what a button opens under
itself hangs there until a click anywhere else (begin_menu, end_menu)."""

import math
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.ui.glyphs import Glyph, draw_glyph
from railroads.ui.ornate import SCROLL_FLAGS, body_room, spaced, spaced_text
from railroads.ui.palette import (
    BEIGE,
    BONE,
    BONE_DIM,
    BRONZE,
    BRONZE_DARK,
    BRONZE_LIGHT,
    CHERRY,
    CHERRY_DARK,
    CHERRY_HOVER,
    CREAM,
    FACE,
    FACE_HOVER,
    FLUTE_DARK,
    FLUTE_LIGHT,
    GUNMETAL,
    GUNMETAL_LIGHT,
    HAIRLINE,
    INK,
    MUTED,
    TRACK,
    WALNUT,
)
from railroads.ui.sound import play
from railroads.ui.spotlight import spot
from railroads.ui.theme import (
    Rgba,
    bold_font,
    colored,
    draw_wagon,
    enter_page,
    leave_page,
    rgba_u32,
    tip,
    wagon_height,
)

# Sizes: the round buttons, the tile with the window's icon, how far apart the flutes are, the
# rounding of the window, its page and buttons, how far a drawer stands from its window, and how
# far inside its row a bar is drawn and from its ends its amounts stand.
ROUND = 28.0
TILE = 40.0
FLUTE = 6.0
WINDOW_ROUNDING = 14.0
PAGE_ROUNDING = 12.0
BUTTON_ROUNDING = 9.0
# The rounding of a page's fields, boxes and lists, less than a button's so a tick box stays square.
FRAME_ROUNDING = 5.0
BUTTON_PADDING = (12.0, 7.0)
DRAWER_GAP = 6.0
# The narrowest a drawer gets where the screen leaves little room beside its window.
DRAWER_LEAST = 240.0
BAR_INSET = 3.0
BAR_PAD = 8.0
# How wide the text beside the names of a guide is (guide_mark).
GUIDE_WIDTH = 400.0
# How wide each of the keys joined on one plate is and how tall (joined_keys), how tall a menu's
# entry is, and where its name starts, past its icon (menu_entry).
KEY = (35.0, 30.0)
KEY_ROUNDING = 8.0
ENTRY_HEIGHT = 38.0
ENTRY_NAME = 44.0
TITLE_SCALE = 1.25


@dataclass
class _Shown:
    """A kit window or drawer begun and not yet ended: whether its page opened, and how many
    style colours and variables the page pushed."""

    page: bool
    colours: int = 0
    variables: int = 0


_shown: list[_Shown] = []
# How dark the map goes under a dialog.
DIM = (0.08, 0.05, 0.03, 0.45)
# Where the kit window begun last stands on the screen and how big it is.
_rect: list[tuple[imgui.ImVec2, imgui.ImVec2]] = []
# The kit windows, drawers and dialogs begun on this frame and on the one before, by title, so a
# window heard opening or closing is heard however it was (hear_windows).
_begun: set[str] = set()
_begun_before: set[str] = set()


def hear_windows() -> None:
    """A wooden click for a kit window that opened since the frame before, a quieter one for one
    that closed; called once a frame, before any window is begun."""
    global _begun, _begun_before
    if _begun - _begun_before:
        play("open")
    elif _begun_before - _begun:
        play("close")
    _begun_before, _begun = _begun, set()


def begin_window(
    title: str,
    icon: str,
    flags: int = 0,
    *,
    lamps: tuple[int, int] | None = None,
    subtitle: str = "",
    buttons: Sequence[tuple[str, str, Callable[[], None]]] = (),
    closes: bool = True,
    foot: float = math.inf,
) -> tuple[bool, bool]:
    """Begins a kit window titled with the part of `title` before any "###", which keys it,
    `icon` in its tile, under the title `lamps` (how many of how many are lit) and `subtitle`,
    and `buttons` (an icon, what it does and the action) before its close cross, if it `closes`. What it holds
    goes on its page, scrolling on its own under the title, a self-sizing window's no further down
    the screen than `foot`. Returns whether it is expanded and
    whether it stays open; end_window ends it."""
    label, _, key = title.partition("###")
    key = key or label
    expanded = _begin_wood(f"{label}###{key}", flags)
    _rect[:] = [(imgui.get_window_pos(), imgui.get_window_size())]
    still_open = True
    page = False
    if expanded:
        still_open = _head(label, icon, lamps, subtitle, buttons, key, closes)
        page = True
    _shown.append(_begin_page(key, flags, foot=foot) if page else _Shown(False))
    return expanded, still_open


def end_window() -> None:
    """Ends the kit window or drawer begin_window or begin_drawer began, and its page."""
    _end_page()
    imgui.end()


def _end_page() -> None:
    shown = _shown.pop()
    if shown.page:
        imgui.end_child()
        imgui.pop_style_color(shown.colours)
        imgui.pop_style_var(shown.variables)
        leave_page()


def begin_dialog(title: str, icon: str, width: float) -> tuple[bool, bool]:
    """Begins a kit window in the middle of the screen over the dimmed map, which waits for it:
    imgui's modal popup named `title`, opened with imgui.open_popup(title) and showing the part
    of it before any "###", `width` wide and as tall as what it holds. Returns whether it is shown
    and whether it stays open, False once its cross is pressed; end_dialog ends it if shown."""
    imgui.set_next_window_size((width, 0.0))
    return _begin_popup(title, icon, "", waits=True)


def begin_menu(
    title: str, icon: str, width: float, corner: tuple[float, float], subtitle: str = ""
) -> tuple[bool, bool]:
    """Begins a kit window hanging under the button that opens it, its top right corner at
    `corner`, which a click anywhere else closes: imgui's popup named `title`, opened with
    imgui.open_popup(title) and showing the part of it before any "###", `subtitle` under it,
    `width` wide and as tall as what it holds. Returns whether it is shown and whether it stays
    open, False once its cross is pressed; end_menu ends it if shown."""
    imgui.set_next_window_pos(corner, imgui.Cond_.always.value, (1.0, 0.0))
    imgui.set_next_window_size_constraints((width, 0.0), (width, 1e6))
    return _begin_popup(title, icon, subtitle, waits=False)


def _begin_popup(title: str, icon: str, subtitle: str, waits: bool) -> tuple[bool, bool]:
    """The wood, head and page of a dialog, which the game `waits` for, or of a menu."""
    label, _, key = title.partition("###")
    imgui.push_style_color(imgui.Col_.popup_bg, imgui.ImVec4(*WALNUT))
    imgui.push_style_color(imgui.Col_.border, imgui.ImVec4(0, 0, 0, 0))
    imgui.push_style_color(imgui.Col_.modal_window_dim_bg, imgui.ImVec4(*DIM))
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(10, 10))
    imgui.push_style_var(imgui.StyleVar_.window_rounding, WINDOW_ROUNDING)
    imgui.push_style_var(imgui.StyleVar_.popup_rounding, WINDOW_ROUNDING)
    flags = (
        imgui.WindowFlags_.no_title_bar.value
        | imgui.WindowFlags_.no_move.value
        | imgui.WindowFlags_.no_resize.value
        | imgui.WindowFlags_.no_scrollbar.value
        | imgui.WindowFlags_.no_saved_settings.value
    )
    shown = (
        imgui.begin_popup_modal(title, None, flags)[0] if waits else imgui.begin_popup(title, flags)
    )
    imgui.pop_style_var(3)
    imgui.pop_style_color(3)
    if not shown:
        return False, True
    _begun.add(title)
    _draw_wood()
    still_open = _head(label, icon, None, subtitle, (), key or label)
    _shown.append(_begin_page(key or label, imgui.WindowFlags_.always_auto_resize.value))
    return True, still_open


def end_dialog() -> None:
    """Ends the dialog or menu begin_dialog or begin_menu began and showed, and its page."""
    _end_page()
    imgui.end_popup()


end_menu = end_dialog


def dialog_buttons(main: str, other: str, can: bool = True) -> tuple[bool, bool]:
    """A dialog's two buttons on a line at the bottom of its page, the main one first, which
    Enter presses too, and the other, which Escape presses; the main one greyed out unless `can`.
    Returns whether each was pressed."""
    imgui.spacing()
    imgui.begin_disabled(not can)
    first = button(main, main=True) or (can and imgui.is_key_pressed(imgui.Key.enter))
    imgui.end_disabled()
    imgui.same_line()
    second = button(other) or imgui.is_key_pressed(imgui.Key.escape)
    return first, second


end_drawer = end_window


def windows_right(*keys: str) -> float:
    """How far right on the screen those of the kit windows and drawers keyed so that are open
    reach, 0.0 with none of them open."""
    found = (imgui.internal.find_window_by_name(f"###{key}") for key in keys)
    return max((w.pos.x + w.size.x for w in found if w is not None and w.was_active), default=0.0)


def window_rect() -> tuple[imgui.ImVec2, imgui.ImVec2]:
    """Where the kit window begun last stands on the screen and how big it is, for a drawer
    beside it."""
    return _rect[0]


def begin_drawer(
    title: str, key: str, count: str, beside: tuple[imgui.ImVec2, imgui.ImVec2], width: float
) -> tuple[bool, bool]:
    """Begins a drawer sliding out of the right of a window standing `beside` (window_rect), level
    with its top and as tall, `width` wide or as wide as the screen leaves room for: `title` in spaced bone capitals with `count` after it and a round
    button closing it. Returns whether it is shown and whether it stays open; end_drawer ends
    it."""
    pos, size = beside
    left = pos.x + size.x + DRAWER_GAP
    width = max(DRAWER_LEAST, min(width, imgui.get_io().display_size.x - left - DRAWER_GAP))
    imgui.set_next_window_pos((left, pos.y), imgui.Cond_.always.value)
    imgui.set_next_window_size((width, size.y), imgui.Cond_.always.value)
    flags = (
        imgui.WindowFlags_.no_resize.value
        | imgui.WindowFlags_.no_move.value
        | imgui.WindowFlags_.no_collapse.value
        | imgui.WindowFlags_.no_saved_settings.value
    )
    shown = _begin_wood(f"{title}###{key}", flags)
    still_open = True
    if shown:
        draw = imgui.get_window_draw_list()
        low = imgui.get_cursor_screen_pos()
        text = title.upper()
        spaced_text(draw, (low.x + 4, low.y + 8), text, BONE, TITLE_SCALE)
        after = low.x + 4 + spaced(text, TITLE_SCALE) + 12
        draw.add_text((after, low.y + 9), rgba_u32(BONE_DIM), count)
        right = low.x + imgui.get_content_region_avail().x - ROUND
        imgui.set_cursor_screen_pos((right, low.y + 2))
        still_open = not round_button(chr(0xF0D9), f"##close {key}", "Close")
        imgui.set_cursor_screen_pos((low.x, low.y + ROUND + 10))
    _shown.append(_begin_page(key, 0, fill=True) if shown else _Shown(False))
    return shown, still_open


def _begin_wood(title: str, flags: int) -> bool:
    """Begins a window of fluted walnut with a bronze rim and no title bar of imgui's own."""
    imgui.push_style_color(imgui.Col_.window_bg, imgui.ImVec4(*WALNUT))
    imgui.push_style_color(imgui.Col_.border, imgui.ImVec4(0, 0, 0, 0))
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(10, 10))
    imgui.push_style_var(imgui.StyleVar_.window_rounding, WINDOW_ROUNDING)
    own = (flags & ~SCROLL_FLAGS) | imgui.WindowFlags_.no_title_bar.value
    own |= imgui.WindowFlags_.no_scrollbar.value | imgui.WindowFlags_.no_scroll_with_mouse.value
    expanded, _ = imgui.begin(title, None, own)
    _begun.add(title)
    imgui.pop_style_var(2)
    imgui.pop_style_color(2)
    if expanded:
        _draw_wood()
    return bool(expanded)


def _draw_wood() -> None:
    """The window's flutes, upright stripes of light and shade, and its bronze rim."""
    low, size = imgui.get_window_pos(), imgui.get_window_size()
    wood_rect(imgui.get_window_draw_list(), low, (low.x + size.x, low.y + size.y), WINDOW_ROUNDING)


def draw_wood() -> None:
    """Fluted walnut with a bronze rim over the whole of the window being drawn, for a bar or a
    panel of the map's own drawn as imgui windows."""
    _draw_wood()


@lru_cache(maxsize=128)
def _flutes(left: float, right: float, top: float, foot: float) -> list[imgui.ImVec2]:
    """A line down every FLUTE pixels between two edges, all of them as one winding line that turns
    out of sight past the top and the foot: drawn one by one they cost the most of a whole bar."""
    ends = (top - FLUTE, foot + FLUTE)
    downs = range(int((right - left) / FLUTE) + 2)
    return [
        imgui.ImVec2(left + number * FLUTE, end)
        for number in downs
        for end in (ends if number % 2 == 0 else ends[::-1])
    ]


def wood_rect(
    draw: imgui.ImDrawList,
    low: tuple[float, float] | imgui.ImVec2,
    high: tuple[float, float] | imgui.ImVec2,
    rounding: float,
    corners: int = 0,
    fill: bool = False,
) -> None:
    """Fluted walnut with a bronze rim over a rectangle on the screen, filled with walnut first
    if `fill`, rounded at the `corners` given (all by default)."""
    low = (low[0], low[1])
    high = (high[0], high[1])
    if fill:
        draw.add_rect_filled(low, high, rgba_u32(WALNUT), rounding, corners)
    draw.push_clip_rect(low, high, True)
    for start, colour, thickness in ((2.0, FLUTE_LIGHT, 1.5), (5.5, FLUTE_DARK, 2.0)):
        flutes = _flutes(low[0] + start, high[0], low[1], high[1])
        draw.add_polyline(flutes, rgba_u32(colour), thickness, 0)
    draw.pop_clip_rect()
    draw.add_rect(low, high, rgba_u32((0.1, 0.07, 0.05, 1.0)), rounding, 3.0, corners)
    inner_low, inner_high = (low[0] + 1.5, low[1] + 1.5), (high[0] - 1.5, high[1] - 1.5)
    draw.add_rect(inner_low, inner_high, rgba_u32(BRONZE), rounding, 1.5, corners)


@contextmanager
def wood_buttons() -> Iterator[None]:
    """Buttons on the wood of a bar: gunmetal plates with a thin bronze rim and bone letters."""
    colours = {
        imgui.Col_.button: GUNMETAL,
        imgui.Col_.button_hovered: GUNMETAL_LIGHT,
        imgui.Col_.button_active: BRONZE_DARK,
        imgui.Col_.border: BRONZE_DARK,
        imgui.Col_.text: BONE,
        imgui.Col_.text_disabled: BONE_DIM,
    }
    for index, colour in colours.items():
        imgui.push_style_color(index, imgui.ImVec4(*colour))
    imgui.push_style_var(imgui.StyleVar_.frame_border_size, 1.0)
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 6.0)
    try:
        yield
    finally:
        imgui.pop_style_var(2)
        imgui.pop_style_color(len(colours))


def joined_keys(
    keys: Sequence[tuple[str, str, str]], lit: int | None, waiting: int | None = None
) -> int | None:
    """Keys joined on one gunmetal plate, of which one at most is on, each its letters, what it
    does and the tutorial's name for it (railroads.ui.spotlight): the `lit` one light bronze with
    gunmetal letters, and one `waiting` to be lit again ringed in bronze. Returns the one pressed."""
    width, height = KEY
    low = imgui.get_cursor_screen_pos()
    high = (low.x + len(keys) * width, low.y + height)
    draw = imgui.get_window_draw_list()
    fade = imgui.get_style().alpha
    draw.add_rect_filled(low, high, _faded(GUNMETAL, fade), KEY_ROUNDING)
    draw.add_rect(low, high, _faded(BRONZE_DARK, fade), KEY_ROUNDING, 1.2)
    chosen = None
    for number, (letters, what, name) in enumerate(keys):
        left = low.x + number * width
        imgui.set_cursor_screen_pos((left, low.y))
        if pressed(imgui.invisible_button(f"##key {letters}", KEY)):
            chosen = number
        on = number == lit
        inset = 3.0 if number == waiting else 2.0
        corners = (left + inset, low.y + inset), (left + width - inset, high[1] - inset)
        if on:
            draw.add_rect_filled(*corners, _faded(BRONZE_LIGHT, fade), KEY_ROUNDING - 1.5)
        elif imgui.is_item_hovered():
            draw.add_rect_filled(*corners, _faded(GUNMETAL_LIGHT, fade), KEY_ROUNDING - 1.5)
        if number == waiting and not on:
            draw.add_rect(*corners, _faded(BRONZE, fade), KEY_ROUNDING - 2, 1.3)
        beside = {number - 1, number}
        if number and lit not in beside and waiting not in beside:
            top, bottom = (left, low.y + 7), (left, high[1] - 7)
            draw.add_line(top, bottom, _faded(GUNMETAL_LIGHT, fade), 1.0)
        middle = left + (width - sized(letters, heavy=on)) / 2, low.y + height / 2
        sized_text(draw, middle, letters, GUNMETAL if on else BONE, heavy=on)
        tip(what)
        if name:
            spot(name)
    return chosen


def sized(text: str, size: float = 0.0, heavy: bool = False) -> float:
    """How wide text drawn by sized_text is."""
    imgui.push_font(bold_font() if heavy else None, size)
    width = imgui.calc_text_size(text).x
    imgui.pop_font()
    return width


def sized_text(
    draw: imgui.ImDrawList,
    at: tuple[float, float],
    text: str,
    colour: Rgba,
    size: float = 0.0,
    heavy: bool = False,
) -> None:
    """A line of text `size` tall, as tall as the text around it if 0, in the bold cut if `heavy`,
    starting `at` a place on the screen that is the middle of its height."""
    size = size or imgui.get_font_size()
    font = bold_font() if heavy else imgui.get_font()
    corner = round(at[0]), round(at[1] - size / 2)
    draw.add_text(font, size, corner, _faded(colour, imgui.get_style().alpha), text)


def _head(
    label: str,
    icon: str,
    lamps: tuple[int, int] | None,
    subtitle: str,
    buttons: Sequence[tuple[str, str, Callable[[], None]]],
    key: str,
    closes: bool = True,
) -> bool:
    """The window's head on the wood: its tile, title and second line, its round buttons and
    the close cross, if it `closes`; returns False once the cross is pressed."""
    draw = imgui.get_window_draw_list()
    low = imgui.get_cursor_screen_pos()
    width = imgui.get_content_region_avail().x
    left = low.x + 4
    if icon:
        tile_high = (low.x + TILE, low.y + TILE)
        draw.add_rect_filled(low, tile_high, rgba_u32(GUNMETAL), 10.0)
        draw.add_rect(low, tile_high, rgba_u32(BRONZE_DARK), 10.0, thickness=1.0)
        glyph = imgui.calc_text_size(icon)
        middle = (low.x + TILE / 2, low.y + TILE / 2)
        draw.add_text((middle[0] - glyph.x / 2, middle[1] - glyph.y / 2), rgba_u32(BONE), icon)
        left = low.x + TILE + 12
    second = lamps is not None or bool(subtitle)
    title_top = low.y + 1 if second else low.y + (TILE - imgui.get_font_size() * TITLE_SCALE) / 2
    right = low.x + width - ROUND if closes else low.x + width + 8
    room = right - len(buttons) * (ROUND + 8) - 10 - left
    text, scale = fitted_title(label.upper(), room)
    spaced_text(draw, (left, title_top), text, BONE, scale)
    line = low.y + imgui.get_font_size() * TITLE_SCALE + 6
    if lamps is not None:
        lit, total = lamps
        radius = 5.0
        for lamp in range(total):
            centre = (left + radius + lamp * (2 * radius + 3), line + imgui.get_font_size() / 2)
            colour = BRONZE_LIGHT if lamp < lit else GUNMETAL
            draw.add_circle_filled(centre, radius, rgba_u32(colour), 16)
            draw.add_circle(centre, radius, rgba_u32((0.0, 0.0, 0.0, 0.45)), 16, 1.0)
        left += total * (2 * radius + 3) + 6
    if subtitle:
        draw.add_text((left, line), rgba_u32(BONE_DIM), subtitle)
    closed = False
    if closes:
        imgui.set_cursor_screen_pos((right, low.y + (TILE - ROUND) / 2))
        closed = round_button(fa.ICON_FA_TIMES, f"##close {key}", "Close")
    for number, (glyph_text, what, action) in enumerate(reversed(buttons)):
        imgui.set_cursor_screen_pos(
            (right - (number + 1) * (ROUND + 8), low.y + (TILE - ROUND) / 2)
        )
        if round_button(glyph_text, f"##{what} {key}", what):
            play("press")
            action()
    imgui.set_cursor_screen_pos((low.x, low.y + TILE + 10))
    return not closed


def shortened(text: str, room: float) -> str:
    """The text as it fits in `room`: whole, cut short with dots, or nothing where not even the
    dots fit."""
    if imgui.calc_text_size(text).x <= room:
        return text
    if imgui.calc_text_size("...").x > room:
        return ""
    while len(text) > 1 and imgui.calc_text_size(f"{text}...").x > room:
        text = text[:-1]
    return f"{text.rstrip()}..."


# The smallest a title shrinks to before it is cut short.
TITLE_SCALES = (TITLE_SCALE, 1.1, 1.0)


def fitted_title(text: str, room: float) -> tuple[str, float]:
    """A title in spaced capitals and the scale to draw it at so it fits in `room` before the
    round buttons: as large as fits, and cut short with dots if it doesn't fit at the
    smallest."""
    for scale in TITLE_SCALES:
        if spaced(text, scale) <= room:
            return text, scale
    smallest = TITLE_SCALES[-1]
    while text and spaced(f"{text}...", smallest) > room:
        text = text[:-1]
    return f"{text.rstrip()}...", smallest


def _page_style() -> tuple[int, int]:
    """Pushes the colours and sizes of a cream page, ink on cream, and starts drawing on a page
    (railroads.ui.theme.enter_page); returns how many colours and sizes it pushed."""
    colours: dict[int, Rgba] = {
        imgui.Col_.child_bg: CREAM,
        imgui.Col_.window_bg: FACE,
        imgui.Col_.border: BRONZE,
        imgui.Col_.text: INK,
        imgui.Col_.text_disabled: MUTED,
        imgui.Col_.separator: HAIRLINE,
        imgui.Col_.button: FACE,
        imgui.Col_.button_hovered: FACE_HOVER,
        imgui.Col_.button_active: BEIGE,
        imgui.Col_.header: BEIGE,
        imgui.Col_.header_hovered: TRACK,
        imgui.Col_.header_active: TRACK,
        imgui.Col_.frame_bg: BEIGE,
        imgui.Col_.table_header_bg: (0.0, 0.0, 0.0, 0.0),
        imgui.Col_.table_border_light: HAIRLINE,
        imgui.Col_.table_border_strong: HAIRLINE,
        imgui.Col_.table_row_bg: (0.0, 0.0, 0.0, 0.0),
        imgui.Col_.table_row_bg_alt: (0.0, 0.0, 0.0, 0.0),
        imgui.Col_.scrollbar_bg: (0.0, 0.0, 0.0, 0.0),
        imgui.Col_.scrollbar_grab: BRONZE_LIGHT,
        imgui.Col_.scrollbar_grab_hovered: BRONZE,
        imgui.Col_.scrollbar_grab_active: BRONZE_DARK,
        imgui.Col_.check_mark: INK,
        imgui.Col_.popup_bg: FACE,
        imgui.Col_.frame_bg_hovered: TRACK,
        imgui.Col_.frame_bg_active: TRACK,
        imgui.Col_.slider_grab: BRONZE,
        imgui.Col_.slider_grab_active: BRONZE_DARK,
        imgui.Col_.tab: BEIGE,
        imgui.Col_.tab_hovered: FACE_HOVER,
        imgui.Col_.tab_selected: FACE,
        imgui.Col_.tab_selected_overline: BRONZE,
        imgui.Col_.tab_dimmed: BEIGE,
        imgui.Col_.tab_dimmed_selected: FACE,
        imgui.Col_.tab_dimmed_selected_overline: BRONZE,
        imgui.Col_.text_selected_bg: (*BRONZE[:3], 0.35),
        imgui.Col_.plot_histogram: BRONZE,
        imgui.Col_.plot_lines: BRONZE_DARK,
        imgui.Col_.resize_grip_hovered: BRONZE,
        imgui.Col_.resize_grip_active: BRONZE_DARK,
        imgui.Col_.nav_cursor: BRONZE,
    }
    for index, colour in colours.items():
        imgui.push_style_color(index, imgui.ImVec4(*colour))
    variables = (
        (imgui.StyleVar_.child_rounding, PAGE_ROUNDING),
        (imgui.StyleVar_.child_border_size, 2.0),
        (imgui.StyleVar_.window_padding, imgui.ImVec2(14, 12)),
        (imgui.StyleVar_.frame_rounding, FRAME_ROUNDING),
        (imgui.StyleVar_.frame_border_size, 1.5),
    )
    for variable, value in variables:
        imgui.push_style_var(variable, value)
    enter_page()
    return len(colours), len(variables)


def _begin_page(key: str, flags: int, fill: bool = False, foot: float = math.inf) -> _Shown:
    """Begins the cream page with a bronze edge holding what a window shows, its colours set for
    ink on cream; a self-sizing window's page grows with what it holds down to `foot` or the
    screen's bottom edge and scrolls past that, a drawer's fills the drawer."""
    child = imgui.ChildFlags_.borders.value | imgui.ChildFlags_.always_use_window_padding.value
    if not fill and flags & imgui.WindowFlags_.always_auto_resize.value:
        lowest = min(foot, imgui.get_io().display_size.y)
        room = body_room(imgui.get_cursor_screen_pos().y, lowest)
        imgui.set_next_window_size_constraints((0.0, 0.0), (1e6, room))
        child |= imgui.ChildFlags_.auto_resize_y.value
    colours, variables = _page_style()
    imgui.begin_child(f"##page{key}", (0, 0), child, flags & SCROLL_FLAGS)
    return _Shown(True, colours, variables)


@contextmanager
def on_cream() -> Iterator[None]:
    """Ink-on-cream colours, as a window's page has them, for a card begun while they hold: a
    hover card on the map, say."""
    colours, variables = _page_style()
    try:
        yield
    finally:
        leave_page()
        imgui.pop_style_var(variables)
        imgui.pop_style_color(colours)


@contextmanager
def page_on_wood(margin: float = 10.0) -> Iterator[None]:
    """For a window laying itself out rather than begun with begin_window, such as a screen
    filling the display: its fluted wood and bronze rim, and a cream page with a bronze edge
    filling it `margin` inside, drawn on in ink while what it holds is drawn."""
    _draw_wood()
    draw = imgui.get_window_draw_list()
    low, size = imgui.get_window_pos(), imgui.get_window_size()
    page_low = (low.x + margin, low.y + margin)
    page_high = (low.x + size.x - margin, low.y + size.y - margin)
    draw.add_rect_filled(page_low, page_high, rgba_u32(CREAM), PAGE_ROUNDING)
    draw.add_rect(page_low, page_high, rgba_u32(BRONZE), PAGE_ROUNDING, thickness=2.0)
    colours, variables = _page_style()
    try:
        yield
    finally:
        leave_page()
        imgui.pop_style_var(variables)
        imgui.pop_style_color(colours)


def section(text: str, help: str = "") -> None:
    """A section head: small spaced greyish capitals, a bronze (?) after them explaining `help` on
    hover if given, and a hairline after them."""
    draw = imgui.get_window_draw_list()
    low = imgui.get_cursor_screen_pos()
    width = imgui.get_content_region_avail().x
    label = text.upper()
    wide = spaced(label, 0.85)
    spaced_text(draw, (low.x, low.y), label, MUTED, 0.85)
    if help:
        mark = fa.ICON_FA_QUESTION_CIRCLE
        size = imgui.get_font_size() * 0.85
        corner = (low.x + wide + 6, low.y - 1)
        draw.add_text(imgui.get_font(), size, corner, rgba_u32(BRONZE), mark)
        far = (corner[0] + imgui.calc_text_size(mark).x * 0.85, corner[1] + size)
        if imgui.is_mouse_hovering_rect(corner, far):
            imgui.set_tooltip(help)
        wide += far[0] - corner[0] + 6
    middle = low.y + imgui.get_font_size() * 0.45 + 1
    draw.add_line((low.x + wide + 8, middle), (low.x + width, middle), rgba_u32(HAIRLINE), 1.0)
    imgui.dummy((width, imgui.get_font_size() + 2))


@contextmanager
def _button_style(main: bool) -> Iterator[None]:
    """A cream button's colours with a bronze rim, thicker on a window's main one."""
    imgui.push_style_color(imgui.Col_.border, imgui.ImVec4(*BRONZE))
    imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(*INK))
    imgui.push_style_var(imgui.StyleVar_.frame_border_size, 2.5 if main else 1.5)
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, BUTTON_ROUNDING)
    imgui.push_style_var(imgui.StyleVar_.frame_padding, imgui.ImVec2(*BUTTON_PADDING))
    try:
        yield
    finally:
        imgui.pop_style_var(3)
        imgui.pop_style_color(2)


def button(label: str, size: tuple[float, float] = (0.0, 0.0), main: bool = False) -> bool:
    """A cream button with a bronze rim, a thicker one if it is the window's `main` button."""
    with _button_style(main):
        return pressed(imgui.button(label, size))


def pressed(clicked: bool) -> bool:
    """A button's click, heard as a soft press."""
    if clicked:
        play("press")
    return clicked


# How long, in seconds, a window's buttons that buy and sell stay dead after one of them put
# something else under the pointer, so a double click does only what its first click did, and
# where the window keeps until when.
REST_SECONDS = 0.5
_REST_KEY = 0x5E57


def rest() -> None:
    """Has the window's buttons that ask `resting` stay dead for a moment."""
    imgui.get_state_storage().set_float(_REST_KEY, imgui.get_time() + REST_SECONDS)


def resting() -> bool:
    """Whether the window's buttons that buy and sell are dead for a moment (rest)."""
    return imgui.get_time() < imgui.get_state_storage().get_float(_REST_KEY)


def danger_button(label: str, size: tuple[float, float] = (0.0, 0.0)) -> bool:
    """A button doing what can't be undone, such as leaving a game: cherry with bone letters, as
    big as a cream one."""
    with _button_style(main=False):
        imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(*CHERRY))
        imgui.push_style_color(imgui.Col_.button_hovered, imgui.ImVec4(*CHERRY_HOVER))
        imgui.push_style_color(imgui.Col_.button_active, imgui.ImVec4(*CHERRY_HOVER))
        imgui.push_style_color(imgui.Col_.border, imgui.ImVec4(*CHERRY_DARK))
        imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(*BONE))
        clicked = pressed(imgui.button(label, size))
        imgui.pop_style_color(5)
    return clicked


def menu_entry(icon: str, name: str, key: str = "") -> bool:
    """A cream button across a menu's page: its icon, what it opens and, greyish at its right, the
    `key` opening it too."""
    clicked = button(f"##{name}", (imgui.get_content_region_avail().x, ENTRY_HEIGHT))
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    middle = (low.y + high.y) / 2
    draw = imgui.get_window_draw_list()
    sized_text(draw, (low.x + 14, middle), icon, GUNMETAL, 16.0)
    sized_text(draw, (low.x + ENTRY_NAME, middle), name, INK)
    if key:
        sized_text(draw, (high.x - 14 - sized(key), middle), key, MUTED)
    return clicked


def button_height() -> float:
    """How tall a kit button is."""
    return imgui.get_font_size() + 2 * BUTTON_PADDING[1]


def round_button(
    icon: str,
    key: str,
    what: str = "",
    size: float = ROUND,
    on: bool = False,
    room: float = 0.0,
    letter: float = 1.0,
) -> bool:
    """A small round gunmetal button with a bronze ring and a bone icon, lit bronze with a
    gunmetal icon while `on`, faded while disabled, saying `what` it does on hover. One too small
    to hit easily takes clicks over a square `room` wide, standing in its middle, and its icon is
    `letter` times as big as the text."""
    low = imgui.get_cursor_screen_pos()
    room = max(room, size)
    clicked = imgui.invisible_button(key, (room, room))
    hovered = imgui.is_item_hovered()
    fade = imgui.get_style().alpha
    draw = imgui.get_window_draw_list()
    centre = (low.x + room / 2, low.y + room / 2)
    draw.add_circle_filled(centre, size / 2, _faded(BRONZE_DARK if on else BRONZE, fade), 28)
    face = (BRONZE_LIGHT if hovered else BRONZE) if on else GUNMETAL_LIGHT if hovered else GUNMETAL
    draw.add_circle_filled(centre, size / 2 - 1.5, _faded(face, fade), 28)
    glyph = imgui.calc_text_size(icon)
    letters = _faded(GUNMETAL if on else BONE, fade)
    draw.add_text(
        imgui.get_font(),
        imgui.get_font_size() * letter,
        (centre[0] - glyph.x * letter / 2, centre[1] - glyph.y * letter / 2),
        letters,
        icon,
    )
    if what:
        tip(what, disabled=True)
    return clicked


def _faded(colour: Rgba, fade: float) -> int:
    """A colour packed for a draw list, its alpha times `fade`, the style's while disabled."""
    return rgba_u32((*colour[:3], colour[3] * fade))


def round_icon(icon: str | Glyph, size: float = ROUND) -> None:
    """A small round gunmetal pad holding a bone icon, from the icon font or drawn where the font
    has none (railroads.ui.glyphs), as a round button looks, in the line."""
    low = imgui.get_cursor_screen_pos()
    imgui.dummy((size, size))
    draw = imgui.get_window_draw_list()
    centre = (low.x + size / 2, low.y + size / 2)
    draw.add_circle_filled(centre, size / 2, rgba_u32(GUNMETAL), 28)
    if isinstance(icon, Glyph):
        side = imgui.get_font_size() * 1.15
        top_left = (centre[0] - side / 2, centre[1] - side / 2)
        draw_glyph(draw, icon, top_left, side, rgba_u32(BONE))
        return
    glyph = imgui.calc_text_size(icon)
    draw.add_text((centre[0] - glyph.x / 2, centre[1] - glyph.y / 2), rgba_u32(BONE), icon)


def _question_mark() -> None:
    imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(*BRONZE))
    imgui.text(fa.ICON_FA_QUESTION_CIRCLE)
    imgui.pop_style_color()


def help_mark(text: str) -> None:
    """A bronze (?) on the line, explaining `text` on hover."""
    imgui.same_line(0, 6)
    _question_mark()
    tip(text)


def guide_mark(
    guide: tuple[tuple[str, tuple[tuple[str, str], ...]], ...], at: tuple[float, float]
) -> None:
    """A bronze (?) at a place in the window, showing a small guide on hover: under each head, the
    names on the left and what to know of each on the right."""
    imgui.set_cursor_pos(at)
    _question_mark()
    if not imgui.is_item_hovered():
        return
    imgui.begin_tooltip()
    names = max(imgui.calc_text_size(name).x for _, rows in guide for name, _ in rows)
    for number, (head, rows) in enumerate(guide):
        if number:
            imgui.spacing()
        imgui.push_font(None, imgui.get_font_size() * 0.85)
        imgui.text_disabled(head.upper())
        imgui.pop_font()
        if not imgui.begin_table(head, 2, imgui.TableFlags_.sizing_fixed_fit.value):
            continue
        imgui.table_setup_column("name", imgui.TableColumnFlags_.width_fixed.value, names + 12)
        imgui.table_setup_column("text", imgui.TableColumnFlags_.width_fixed.value, GUIDE_WIDTH)
        for name, text in rows:
            imgui.table_next_row()
            imgui.table_next_column()
            colored(BRONZE_DARK, name)
            imgui.table_next_column()
            imgui.text_wrapped(text)
        imgui.end_table()
    imgui.end_tooltip()


def dot(colour: Rgba, size: float | None = None) -> None:
    """A small round mark in a colour that means something, such as a town's, in the line."""
    side = imgui.get_text_line_height() if size is None else size
    low = imgui.get_cursor_screen_pos()
    imgui.dummy((side, side))
    radius = side * 0.32
    centre = (low.x + side / 2, low.y + side / 2 + 1)
    imgui.get_window_draw_list().add_circle_filled(centre, radius, rgba_u32(colour), 16)


def bar_amount(amount: float) -> str:
    """An amount on a bar: whole, but to a tenth below one, so half a unit shows as such."""
    return f"{amount:,.1f}".removesuffix(".0") if 0 < amount < 1 else f"{amount:,.0f}"


def bar(now: float, most: float, fill: Rgba, width: float | None = None) -> None:
    """A bar `width` wide, or as wide as the room left on the line, filled for `now` of `most` from
    the left, with
    both amounts on it: `now` at its start, or just past a fill too short to hold it, and `most`
    at its end, in bone where the fill is under them and in ink and greyish brown where it is
    not."""
    width = imgui.get_content_region_avail().x if width is None else width
    height = imgui.get_frame_height()
    imgui.dummy((width, height))
    low = imgui.get_item_rect_min()
    top, bottom = low.y + BAR_INSET, low.y + height - BAR_INSET
    right = low.x + width
    rounding = (bottom - top) / 2
    draw = imgui.get_window_draw_list()
    draw.add_rect_filled((low.x, top), (right, bottom), rgba_u32(TRACK), rounding)
    share = min(max(now / most, 0.0), 1.0) if most > 0 else 0.0
    reach = low.x + width * share
    if reach > low.x:
        draw.push_clip_rect((low.x, top), (reach, bottom), True)
        draw.add_rect_filled((low.x, top), (right, bottom), rgba_u32(fill), rounding)
        draw.add_line((low.x, top + 1), (right, top + 1), rgba_u32((1.0, 1.0, 1.0, 0.25)), 1.0)
        draw.pop_clip_rect()
    shown, whole = bar_amount(now), bar_amount(most)
    line = low.y + (height - imgui.get_text_line_height()) / 2
    end = right - BAR_PAD - imgui.calc_text_size(whole).x
    start = low.x + BAR_PAD
    if low.x < reach < start + imgui.calc_text_size(shown).x + 4:
        start = reach + 6
    for left, right_edge, ink, dim in (
        (reach, right, INK, MUTED),
        (low.x, reach, BONE, BONE_DIM),
    ):
        if right_edge <= left:
            continue
        draw.push_clip_rect((left, top), (right_edge, bottom), True)
        draw.add_text((start, line), rgba_u32(ink), shown)
        draw.add_text((end, line), rgba_u32(dim), whole)
        draw.pop_clip_rect()


def meter(
    share: float, fill: Rgba, text: str, width: float | None = None, past: Rgba | None = None
) -> None:
    """A bar `width` wide, or as wide as the room left on the line, filled for `share` from the
    left, with `text` on it at its start, in bone over the fill and ink past it. Past a full
    share it stays full, or with `past` given its scale stretches to the share, filled with
    `fill` up to a whole and with `past` beyond it."""
    room = imgui.get_content_region_avail().x if width is None else width
    height = imgui.get_frame_height()
    imgui.dummy((room, height))
    low = imgui.get_item_rect_min()
    top, bottom = low.y + BAR_INSET, low.y + height - BAR_INSET
    right = low.x + room
    rounding = (bottom - top) / 2
    draw = imgui.get_window_draw_list()
    draw.add_rect_filled((low.x, top), (right, bottom), rgba_u32(TRACK), rounding)
    scale = max(share, 1.0) if past is not None else 1.0
    whole = low.x + room * min(max(share, 0.0), 1.0) / scale
    reach = low.x + room * min(max(share, 0.0), scale) / scale
    for start, end, colour in ((low.x, whole, fill), (whole, reach, past or fill)):
        if end > start:
            draw.push_clip_rect((start, top), (end, bottom), True)
            draw.add_rect_filled((low.x, top), (right, bottom), rgba_u32(colour), rounding)
            draw.pop_clip_rect()
    line = low.y + (height - imgui.get_text_line_height()) / 2
    for left, right_edge, colour in ((reach, right, INK), (low.x, reach, BONE)):
        if right_edge <= left:
            continue
        draw.push_clip_rect((left, top), (right_edge, bottom), True)
        draw.add_text((low.x + BAR_PAD, line), rgba_u32(colour), text)
        draw.pop_clip_rect()


def bullet(text: str) -> None:
    """A bullet whose text wraps at the window's edge."""
    imgui.bullet()
    imgui.text_wrapped(text)


def chip(text: str, what: str = "") -> None:
    """A small beige chip on the line holding a short `text`, saying `what` it is on hover."""
    size = imgui.calc_text_size(text)
    pad = 8.0
    height = imgui.get_frame_height() - 4
    low = imgui.get_cursor_screen_pos()
    imgui.dummy((size.x + 2 * pad, height))
    draw = imgui.get_window_draw_list()
    high = (low.x + size.x + 2 * pad, low.y + height)
    draw.add_rect_filled(low, high, rgba_u32(BEIGE), height / 2)
    draw.add_text((low.x + pad, low.y + (height - size.y) / 2), rgba_u32(INK), text)
    if what:
        tip(what)


# How much smaller than the text around it a figure's value on a card may be drawn to fit.
SMALLEST_VALUE = 0.72


def stat_tile(
    icon: str, label: str, value: str, width: float, what: str = "", wagons: bool = False
) -> None:
    """A figure on a small card `width` wide: a round gunmetal pad with its icon, its label small
    and greyish over its value in ink, the value drawn smaller where the card is too narrow for
    it, down to SMALLEST_VALUE, and followed by the wagon if it counts `wagons`, all of it and
    `what` it means on hover."""
    line = imgui.get_text_line_height()
    height = 2 * line + 16
    low = imgui.get_cursor_screen_pos()
    imgui.dummy((width, height))
    draw = imgui.get_window_draw_list()
    high = (low.x + width, low.y + height)
    draw.add_rect_filled(low, high, rgba_u32(FACE), 8.0)
    draw.add_rect(low, high, rgba_u32(HAIRLINE), 8.0, thickness=1.0)
    pad = 26.0
    centre = (low.x + 8 + pad / 2, low.y + height / 2)
    draw.add_circle_filled(centre, pad / 2, rgba_u32(GUNMETAL), 24)
    glyph = imgui.calc_text_size(icon)
    draw.add_text((centre[0] - glyph.x / 2, centre[1] - glyph.y / 2), rgba_u32(BONE), icon)
    left = low.x + 16 + pad
    draw.push_clip_rect((left, low.y), (high[0] - 6, high[1]), True)
    draw.add_text((left, low.y + 7), rgba_u32(MUTED), label)
    wide = imgui.calc_text_size(value).x
    room = high[0] - 6 - left - (WAGON_WIDTH + 5 if wagons else 0.0)
    size = imgui.get_font_size() * min(1.0, max(SMALLEST_VALUE, room / max(1.0, wide)))
    sized_text(draw, (left, low.y + 9 + 1.5 * line), value, INK, size)
    if wagons:
        x = left + sized(value, size) + 5
        top = low.y + 9 + line + (line - wagon_height(WAGON_WIDTH)) / 2 + 1
        draw_wagon(draw, (x, top), WAGON_WIDTH)
    draw.pop_clip_rect()
    if imgui.is_item_hovered():
        imgui.begin_tooltip()
        imgui.text(f"{label}: {value}{' cars' if wagons else ''}")
        if what:
            imgui.push_text_wrap_pos(imgui.get_font_size() * 30)
            imgui.text_disabled(what)
            imgui.pop_text_wrap_pos()
        imgui.end_tooltip()


def showcase(low: tuple[float, float], high: tuple[float, float]) -> None:
    """A display case for a model: a beige ground with a bronze rim and a lighter floor along its
    foot, the model drawn on it after."""
    draw = imgui.get_window_draw_list()
    draw.add_rect_filled(low, high, rgba_u32(BEIGE), 10.0)
    floor = high[1] - (high[1] - low[1]) * 0.28
    draw.add_rect_filled_multi_color(
        (low[0] + 2, floor),
        (high[0] - 2, high[1] - 2),
        rgba_u32((*TRACK[:3], 0.0)),
        rgba_u32((*TRACK[:3], 0.0)),
        rgba_u32(TRACK),
        rgba_u32(TRACK),
    )
    draw.add_rect(low, high, rgba_u32(BRONZE), 10.0, thickness=2.0)


def none_mark() -> None:
    """A greyish dash in the middle of the room left on the line, for nothing to show."""
    room = imgui.get_content_region_avail().x
    imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + (room - imgui.calc_text_size("-").x) / 2)
    imgui.align_text_to_frame_padding()
    imgui.text_disabled("-")


def arrow_row(label: str, key: str, trailing: str = "", opened: bool = False) -> bool:
    """A row across the page naming what it opens, with `trailing` greyish at its right before
    an arrow, beige while what it opens is open; returns whether it was clicked."""
    width = imgui.get_content_region_avail().x
    height = imgui.get_frame_height() + 8
    low = imgui.get_cursor_screen_pos()
    clicked = imgui.invisible_button(key, (width, height))
    hovered = imgui.is_item_hovered()
    draw = imgui.get_window_draw_list()
    high = (low.x + width, low.y + height)
    if opened or hovered:
        draw.add_rect_filled(low, high, rgba_u32(BEIGE if opened else TRACK), BUTTON_ROUNDING)
    line = low.y + (height - imgui.get_text_line_height()) / 2
    draw.add_text((low.x + 10, line), rgba_u32(INK), label)
    arrow = fa.ICON_FA_CHEVRON_RIGHT
    arrow_x = high[0] - 10 - imgui.calc_text_size(arrow).x
    draw.add_text((arrow_x, line), rgba_u32(BRONZE_DARK), arrow)
    if trailing:
        size = imgui.calc_text_size(trailing).x
        draw.add_text((arrow_x - 10 - size, line), rgba_u32(MUTED), trailing)
    if not opened:
        draw.add_line((low.x, high[1]), high, rgba_u32(HAIRLINE), 1.0)
    return clicked


def toggle(label: str, on: bool, what: str = "") -> bool:
    """A pill on the line turning something on and off: beige with a bronze rim and a tick while
    on, plain with a hairline rim while off, saying `what` it does on hover; returns whether it
    was clicked."""
    text = f"{fa.ICON_FA_CHECK}  {label}" if on else label
    size = imgui.calc_text_size(text)
    pad = 10.0
    height = imgui.get_frame_height()
    low = imgui.get_cursor_screen_pos()
    clicked = imgui.invisible_button(f"##toggle {label}", (size.x + 2 * pad, height))
    hovered = imgui.is_item_hovered()
    high = (low.x + size.x + 2 * pad, low.y + height)
    draw = imgui.get_window_draw_list()
    face = BEIGE if on else TRACK if hovered else FACE
    draw.add_rect_filled(low, high, rgba_u32(face), height / 2)
    rim = BRONZE if on else HAIRLINE
    draw.add_rect(low, high, rgba_u32(rim), height / 2, thickness=1.5)
    ink = INK if on or hovered else MUTED
    draw.add_text((low.x + pad, low.y + (height - size.y) / 2), rgba_u32(ink), text)
    if what:
        tip(what)
    if clicked:
        play("press")
    return clicked


# How wide the wagon standing for a car's worth of room is beside text.
WAGON_WIDTH = 18.0


def wagon_mark(width: float = WAGON_WIDTH) -> None:
    """The wagon standing for a car's worth of room, as an item on the line, level with the text
    beside it."""
    line = imgui.get_text_line_height()
    low = imgui.get_cursor_screen_pos()
    imgui.dummy((width, line))
    height = wagon_height(width)
    draw_wagon(imgui.get_window_draw_list(), (low.x, low.y + (line - height) / 2 + 1), width)


def wagon_room() -> str:
    """The spaces a button's label leaves for wagon_after to draw the wagon in."""
    space = imgui.calc_text_size(" ").x or 1.0
    return " " * int((WAGON_WIDTH + 16) // space + 1)


def wagon_after(before: str, label: str) -> None:
    """The wagon drawn into the room wagon_room left for it in the last button's `label`, right
    after the part `before` it."""
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    text = imgui.calc_text_size(label).x
    start = max(low.x + (high.x - low.x - text) / 2, low.x + BUTTON_PADDING[0])
    x = start + imgui.calc_text_size(before).x + 4
    height = wagon_height(WAGON_WIDTH)
    draw = imgui.get_window_draw_list()
    draw_wagon(draw, (x, low.y + (high.y - low.y - height) / 2 + 1), WAGON_WIDTH)
