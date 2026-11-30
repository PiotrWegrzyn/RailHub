"""The windows' style kit: the palette of docs/principles.md and the ready pieces every window is
built from, so windows look alike and a change to a piece changes them all.

A kit window is a fluted walnut frame with a bronze rim: a gunmetal tile holding its icon, its
title in spaced bone capitals on the wood with a line under it, small round gunmetal buttons at
its right with the close cross last, and what it holds on a cream page with a bronze edge,
scrolling under the title (begin_window, end_window). On the page, ink on cream: section heads,
bars with their amounts on them, bronze-rimmed cream buttons, help marks and rows opening more
with an arrow. Beside a window a drawer slides out level with its top, like the next page of a
book (begin_drawer, end_drawer)."""

from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.ui.glyphs import Glyph, draw_glyph
from railroads.ui.ornate import SCROLL_FLAGS, body_room, spaced, spaced_text
from railroads.ui.theme import Rgba, rgba_u32, tip


def from_hex(code: str, alpha: float = 1.0) -> Rgba:
    """A colour written as #RRGGBB, as the principles name it."""
    value = int(code.lstrip("#"), 16)
    return ((value >> 16) / 255, (value >> 8 & 0xFF) / 255, (value & 0xFF) / 255, alpha)


# The palette (docs/principles.md, Windows).
WALNUT = from_hex("#4E3324")
BRONZE = from_hex("#A98057")
BRONZE_LIGHT = from_hex("#D6B083")
BRONZE_DARK = from_hex("#765639")
GUNMETAL = from_hex("#2D2F32")
GUNMETAL_LIGHT = from_hex("#45484D")
CREAM = from_hex("#EFE6DA")
MARBLE = from_hex("#ECE7E0")
BEIGE = from_hex("#E2D4C1")
INK = from_hex("#26231F")
MUTED = from_hex("#8A7562")
BONE = from_hex("#F4EADC")
CHERRY = from_hex("#A63D2C")
OLIVE = from_hex("#5F7F45")
# Shades of the palette the pieces draw with: a button's face and its face under the mouse, a
# bar's track, a hairline between rows, the wood's flutes and the bone of a window's second line.
FACE = from_hex("#F8F3EC")
FACE_HOVER = from_hex("#FDFAF5")
TRACK = from_hex("#E4D8C7")
HAIRLINE = from_hex("#E0D3C0")
FLUTE_LIGHT = (1.0, 0.886, 0.745, 0.07)
FLUTE_DARK = (0.0, 0.0, 0.0, 0.2)
BONE_DIM = from_hex("#DCCAB2")
# What the bars of a station's stockpile, supply and demand are filled with: gunmetal for what
# it holds, blue as the ring it gathers from for what is made, bronze for what was taken.
HELD_FILL = GUNMETAL_LIGHT
MADE_FILL = from_hex("#4A6FA5")
MET_FILL = BRONZE

# Sizes: the round buttons, the tile with the window's icon, how far apart the flutes are, the
# rounding of the window, its page and buttons, how far a drawer stands from its window, and how
# far inside its row a bar is drawn and from its ends its amounts stand.
ROUND = 28.0
TILE = 40.0
FLUTE = 6.0
WINDOW_ROUNDING = 14.0
PAGE_ROUNDING = 12.0
BUTTON_ROUNDING = 9.0
BUTTON_PADDING = (12.0, 7.0)
DRAWER_GAP = 6.0
BAR_INSET = 3.0
BAR_PAD = 8.0
TITLE_SCALE = 1.25


@dataclass
class _Shown:
    """A kit window or drawer begun and not yet ended: whether its page opened, and how many
    style colours and variables the page pushed."""

    page: bool
    colours: int = 0
    variables: int = 0


_shown: list[_Shown] = []
# Where the kit window begun last stands on the screen and how big it is.
_rect: list[tuple[imgui.ImVec2, imgui.ImVec2]] = []


def begin_window(
    title: str,
    icon: str,
    flags: int = 0,
    *,
    lamps: tuple[int, int] | None = None,
    subtitle: str = "",
    buttons: Sequence[tuple[str, str, Callable[[], None]]] = (),
) -> tuple[bool, bool]:
    """Begins a kit window titled with the part of `title` before any "###", which keys it,
    `icon` in its tile, under the title `lamps` (how many of how many are lit) and `subtitle`,
    and `buttons` (an icon, what it does and the action) before its close cross. What it holds
    goes on its page, scrolling on its own under the title. Returns whether it is expanded and
    whether it stays open; end_window ends it."""
    label, _, key = title.partition("###")
    key = key or label
    expanded = _begin_wood(f"{label}###{key}", flags)
    _rect[:] = [(imgui.get_window_pos(), imgui.get_window_size())]
    still_open = True
    page = False
    if expanded:
        still_open = _head(label, icon, lamps, subtitle, buttons, key)
        page = True
    _shown.append(_begin_page(key, flags) if page else _Shown(False))
    return expanded, still_open


def end_window() -> None:
    """Ends the kit window or drawer begin_window or begin_drawer began, and its page."""
    shown = _shown.pop()
    if shown.page:
        imgui.end_child()
        imgui.pop_style_color(shown.colours)
        imgui.pop_style_var(shown.variables)
    imgui.end()


end_drawer = end_window


def window_rect() -> tuple[imgui.ImVec2, imgui.ImVec2]:
    """Where the kit window begun last stands on the screen and how big it is, for a drawer
    beside it."""
    return _rect[0]


def begin_drawer(
    title: str, key: str, count: str, beside: tuple[imgui.ImVec2, imgui.ImVec2], width: float
) -> tuple[bool, bool]:
    """Begins a drawer sliding out of the right of a window standing `beside` (window_rect), level
    with its top and as tall: `title` in spaced bone capitals with `count` after it and a round
    button closing it. Returns whether it is shown and whether it stays open; end_drawer ends
    it."""
    pos, size = beside
    imgui.set_next_window_pos((pos.x + size.x + DRAWER_GAP, pos.y), imgui.Cond_.always.value)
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
    imgui.pop_style_var(2)
    imgui.pop_style_color(2)
    if expanded:
        _draw_wood()
    return bool(expanded)


def _draw_wood() -> None:
    """The window's flutes, upright stripes of light and shade, and its bronze rim."""
    draw = imgui.get_window_draw_list()
    low, size = imgui.get_window_pos(), imgui.get_window_size()
    high = (low.x + size.x, low.y + size.y)
    draw.push_clip_rect(low, high, True)
    x = low.x + 2
    light, dark = rgba_u32(FLUTE_LIGHT), rgba_u32(FLUTE_DARK)
    while x < high[0]:
        draw.add_line((x, low.y), (x, high[1]), light, 1.5)
        draw.add_line((x + 3.5, low.y), (x + 3.5, high[1]), dark, 2.0)
        x += FLUTE
    draw.pop_clip_rect()
    draw.add_rect(low, high, rgba_u32((0.1, 0.07, 0.05, 1.0)), WINDOW_ROUNDING, thickness=3.0)
    inner = (low.x + 1.5, low.y + 1.5)
    draw.add_rect(
        inner, (high[0] - 1.5, high[1] - 1.5), rgba_u32(BRONZE), WINDOW_ROUNDING, thickness=1.5
    )


def _head(
    label: str,
    icon: str,
    lamps: tuple[int, int] | None,
    subtitle: str,
    buttons: Sequence[tuple[str, str, Callable[[], None]]],
    key: str,
) -> bool:
    """The window's head on the wood: its tile, title and second line, its round buttons and
    the close cross; returns False once the cross is pressed."""
    draw = imgui.get_window_draw_list()
    low = imgui.get_cursor_screen_pos()
    width = imgui.get_content_region_avail().x
    tile_high = (low.x + TILE, low.y + TILE)
    draw.add_rect_filled(low, tile_high, rgba_u32(GUNMETAL), 10.0)
    draw.add_rect(low, tile_high, rgba_u32(BRONZE_DARK), 10.0, thickness=1.0)
    glyph = imgui.calc_text_size(icon)
    middle = (low.x + TILE / 2, low.y + TILE / 2)
    draw.add_text((middle[0] - glyph.x / 2, middle[1] - glyph.y / 2), rgba_u32(BONE), icon)
    left = low.x + TILE + 12
    spaced_text(draw, (left, low.y + 1), label.upper(), BONE, TITLE_SCALE)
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
    right = low.x + width - ROUND
    imgui.set_cursor_screen_pos((right, low.y + (TILE - ROUND) / 2))
    closed = round_button(fa.ICON_FA_TIMES, f"##close {key}", "Close")
    for number, (glyph_text, what, action) in enumerate(reversed(buttons)):
        imgui.set_cursor_screen_pos(
            (right - (number + 1) * (ROUND + 8), low.y + (TILE - ROUND) / 2)
        )
        if round_button(glyph_text, f"##{what} {key}", what):
            action()
    imgui.set_cursor_screen_pos((low.x, low.y + TILE + 10))
    return not closed


def _begin_page(key: str, flags: int, fill: bool = False) -> _Shown:
    """Begins the cream page with a bronze edge holding what a window shows, its colours set for
    ink on cream; a self-sizing window's page grows with what it holds down to the screen's
    bottom edge and scrolls past that, a drawer's fills the drawer."""
    colours = {
        imgui.Col_.child_bg: CREAM,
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
    }
    for index, colour in colours.items():
        imgui.push_style_color(index, imgui.ImVec4(*colour))
    variables = (
        (imgui.StyleVar_.child_rounding, PAGE_ROUNDING),
        (imgui.StyleVar_.child_border_size, 2.0),
        (imgui.StyleVar_.window_padding, imgui.ImVec2(14, 12)),
        (imgui.StyleVar_.frame_rounding, BUTTON_ROUNDING),
        (imgui.StyleVar_.frame_border_size, 1.5),
    )
    for variable, value in variables:
        imgui.push_style_var(variable, value)
    child = imgui.ChildFlags_.borders.value | imgui.ChildFlags_.always_use_window_padding.value
    if not fill and flags & imgui.WindowFlags_.always_auto_resize.value:
        room = body_room(imgui.get_cursor_screen_pos().y, imgui.get_io().display_size.y)
        imgui.set_next_window_size_constraints((0.0, 0.0), (1e6, room))
        child |= imgui.ChildFlags_.auto_resize_y.value
    imgui.begin_child(f"##page{key}", (0, 0), child, flags & SCROLL_FLAGS)
    return _Shown(True, len(colours), len(variables))


def section(text: str) -> None:
    """A section head: small spaced greyish capitals and a hairline after them."""
    draw = imgui.get_window_draw_list()
    low = imgui.get_cursor_screen_pos()
    width = imgui.get_content_region_avail().x
    label = text.upper()
    wide = spaced(label, 0.85)
    spaced_text(draw, (low.x, low.y), label, MUTED, 0.85)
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
        return imgui.button(label, size)


def button_height() -> float:
    """How tall a kit button is."""
    return imgui.get_font_size() + 2 * BUTTON_PADDING[1]


def round_button(icon: str, key: str, what: str = "", size: float = ROUND) -> bool:
    """A small round gunmetal button with a bronze ring and a bone icon, saying `what` it does on
    hover."""
    low = imgui.get_cursor_screen_pos()
    clicked = imgui.invisible_button(key, (size, size))
    hovered = imgui.is_item_hovered()
    draw = imgui.get_window_draw_list()
    centre = (low.x + size / 2, low.y + size / 2)
    draw.add_circle_filled(centre, size / 2, rgba_u32(BRONZE), 28)
    face = GUNMETAL_LIGHT if hovered else GUNMETAL
    draw.add_circle_filled(centre, size / 2 - 1.5, rgba_u32(face), 28)
    glyph = imgui.calc_text_size(icon)
    draw.add_text((centre[0] - glyph.x / 2, centre[1] - glyph.y / 2), rgba_u32(BONE), icon)
    if what:
        tip(what)
    return clicked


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


def help_mark(text: str) -> None:
    """A bronze (?) on the line, explaining `text` on hover."""
    imgui.same_line(0, 6)
    imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(*BRONZE))
    imgui.text(fa.ICON_FA_QUESTION_CIRCLE)
    imgui.pop_style_color()
    tip(text)


def dot(colour: Rgba, size: float | None = None) -> None:
    """A small round mark in a colour that means something, such as a town's, in the line."""
    side = imgui.get_text_line_height() if size is None else size
    low = imgui.get_cursor_screen_pos()
    imgui.dummy((side, side))
    radius = side * 0.32
    centre = (low.x + side / 2, low.y + side / 2 + 1)
    imgui.get_window_draw_list().add_circle_filled(centre, radius, rgba_u32(colour), 16)


def bar(now: float, most: float, fill: Rgba) -> None:
    """A bar as wide as the room left on the line, filled for `now` of `most` from the left, with
    both amounts on it: `now` at its start, or just past a fill too short to hold it, and `most`
    at its end, in bone where the fill is under them and in ink and greyish brown where it is
    not."""
    width = imgui.get_content_region_avail().x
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
    shown, whole = f"{now:,.0f}", f"{most:,.0f}"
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
