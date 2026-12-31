"""The look of the map's bars and cards, warm dark panels with brass highlights, and the small
widgets the windows share (toggle buttons, car chips, good swatches). On a window's cream page
(railroads.ui.kit) the dark style's colours turn to the palette's (page_colour), so a widget drawn
in brass or light text there shows in bronze or ink."""

import colorsys
import json
import math
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
from imgui_bundle import hello_imgui, imgui
from imgui_bundle import icons_fontawesome_4 as fa
from PIL import Image

from railroads.sim.constructions import BuildingKind
from railroads.sim.goods import FITS, Good, Mix, Need
from railroads.sim.ports import TIER_COLOURS, Tier
from railroads.sim.rarity import RARITY
from railroads.sim.trains import car_size, unit_label
from railroads.ui import palette
from railroads.ui.pixel.good_icons import ICON_PIXELS, ICONS_INDEX, ICONS_PNG
from railroads.ui.pixel.layer import blown_up_texture
from railroads.ui.sound import play

type Rgba = tuple[float, float, float, float]

TEXT = (0.93, 0.89, 0.82, 1.0)
TEXT_DIM = (0.62, 0.57, 0.5, 1.0)
BRASS = (0.86, 0.66, 0.32, 1.0)
BRASS_DARK = (0.62, 0.45, 0.2, 1.0)
PANEL = (0.11, 0.1, 0.09, 0.95)
PANEL_LIGHT = (0.16, 0.14, 0.12, 1.0)
FRAME = (0.21, 0.18, 0.15, 1.0)
FRAME_HOVER = (0.29, 0.24, 0.18, 1.0)
FRAME_ACTIVE = (0.36, 0.28, 0.19, 1.0)
BORDER = (0.38, 0.3, 0.2, 0.7)
DANGER = (0.62, 0.2, 0.16, 1.0)
DANGER_HOVER = (0.78, 0.27, 0.2, 1.0)
OVERLAY = (0.08, 0.07, 0.06, 0.72)
# How each satisfaction reads in lists of buildings.
MOODS: dict[str, Rgba] = {
    "thriving": (0.5, 0.84, 0.42, 1.0),
    "content": (0.95, 0.8, 0.38, 1.0),
    "short": (1.0, 0.6, 0.3, 1.0),
    "unsatisfied": (0.9, 0.45, 0.38, 1.0),
}
GROWN = (0.56, 0.8, 0.4, 1.0)
GONE = (0.92, 0.46, 0.36, 1.0)

# The dark style's colours as they read on a window's cream page.
PAGE_COLOURS: dict[Rgba, Rgba] = {
    TEXT: palette.INK,
    TEXT_DIM: palette.MUTED,
    BRASS: palette.BRONZE_DARK,
    BRASS_DARK: palette.BRONZE,
    PANEL: palette.CREAM,
    PANEL_LIGHT: palette.FACE,
    FRAME: palette.TRACK,
    FRAME_HOVER: palette.BEIGE,
    FRAME_ACTIVE: palette.BEIGE,
    BORDER: palette.HAIRLINE,
    DANGER: palette.CHERRY,
    DANGER_HOVER: palette.from_hex("#BF5242"),
    OVERLAY: palette.CREAM,
    GROWN: palette.OLIVE,
    GONE: palette.CHERRY,
    MOODS["thriving"]: palette.OLIVE,
    MOODS["content"]: palette.from_hex("#9C7A22"),
    MOODS["short"]: palette.from_hex("#B8642A"),
    MOODS["unsatisfied"]: palette.CHERRY,
    **{
        (*(channel / 255 for channel in TIER_COLOURS[tier]), 1.0): palette.from_hex(dark)
        for tier, dark in (
            (Tier.COMMON, "#3B8A40"),
            (Tier.RARE, "#2F67BF"),
            (Tier.EPIC, "#8442B8"),
            (Tier.LEGENDARY, "#A8780F"),
        )
    },
}
# Whether what is drawn now goes on a window's cream page, innermost last.
_pages: list[bool] = []


def enter_page(on: bool = True) -> None:
    """Starts drawing on a window's cream page, or `on` False, off it again inside one."""
    _pages.append(on)


def leave_page() -> None:
    _pages.pop()


def on_page() -> bool:
    """Whether what is drawn now goes on a window's cream page."""
    return bool(_pages) and _pages[-1]


def page_colour(rgba: Rgba) -> Rgba:
    """A colour as it reads where it is drawn: the dark style's turned to the palette's on a
    window's cream page, any other as it is."""
    if not on_page():
        return rgba
    return PAGE_COLOURS.get(tuple(rgba), rgba)


# The colour of each good, as cars, swatches and loads show it.
GOOD_COLORS: Mapping[Good, Rgba] = {
    Good.WHEAT: (0.86, 0.7, 0.36, 1.0),
    Good.APPLES: (0.84, 0.2, 0.22, 1.0),
    Good.BANANAS: (0.98, 0.9, 0.3, 1.0),
    Good.DATES: (0.48, 0.28, 0.16, 1.0),
    Good.ORANGES: (0.96, 0.56, 0.14, 1.0),
    Good.SUGAR: (0.96, 0.95, 0.92, 1.0),
    Good.HONEY: (0.92, 0.66, 0.16, 1.0),
    Good.FISH: (0.46, 0.68, 0.8, 1.0),
    Good.CANS: (0.96, 0.56, 0.2, 1.0),
    Good.BREAD: (0.8, 0.56, 0.3, 1.0),
    Good.IRON: (0.6, 0.36, 0.28, 1.0),
    Good.COPPER: (0.8, 0.5, 0.3, 1.0),
    Good.GOLD: (1.0, 0.82, 0.2, 1.0),
    Good.SILVER: (0.81, 0.83, 0.88, 1.0),
    Good.FURS: (0.55, 0.42, 0.32, 1.0),
    Good.SILK: (0.93, 0.89, 0.80, 1.0),
    Good.COCOA: (0.45, 0.28, 0.18, 1.0),
    Good.DIAMONDS: (0.72, 0.92, 1.0, 1.0),
    Good.OIL: (0.2, 0.18, 0.24, 1.0),
    Good.ELECTRICITY: (0.98, 0.82, 0.24, 1.0),
    Good.FAITH: (0.96, 0.93, 0.78, 1.0),
    Good.ENTERTAINMENT: (0.82, 0.24, 0.52, 1.0),
    Good.SALT: (0.88, 0.9, 0.94, 1.0),
    Good.WOOL: (0.92, 0.88, 0.78, 1.0),
    Good.COTTON: (0.98, 0.98, 1.0, 1.0),
    Good.GRAPES: (0.46, 0.24, 0.56, 1.0),
    Good.COFFEE: (0.36, 0.22, 0.14, 1.0),
    Good.RUBBER: (0.28, 0.3, 0.26, 1.0),
    Good.TOOLS: (0.5, 0.56, 0.66, 1.0),
    Good.FUEL: (0.82, 0.74, 0.26, 1.0),
    Good.GAS: (0.5, 0.72, 0.92, 1.0),
    Good.CHEMICALS: (0.56, 0.84, 0.4, 1.0),
    Good.FURNITURE: (0.56, 0.3, 0.1, 1.0),
    Good.CLOTHES: (0.86, 0.48, 0.7, 1.0),
    Good.BARRELS: (0.58, 0.38, 0.2, 1.0),
    Good.WINE: (0.56, 0.1, 0.26, 1.0),
    Good.WAX: (0.96, 0.9, 0.62, 1.0),
    Good.FERTILISER: (0.8, 0.72, 0.55, 1.0),
    Good.INCENSE: (0.76, 0.58, 0.82, 1.0),
    Good.ELECTRONICS: (0.3, 0.84, 0.86, 1.0),
    Good.CARS: (0.9, 0.3, 0.5, 1.0),
    Good.GUNS: (0.44, 0.48, 0.3, 1.0),
    Good.TANKS: (0.32, 0.4, 0.22, 1.0),
    Good.PLANES: (0.7, 0.78, 0.88, 1.0),
    Good.LOGS: (0.6, 0.42, 0.24, 1.0),
    Good.PLANKS: (0.84, 0.66, 0.42, 1.0),
    Good.WOOD_CHIPS: (0.9, 0.78, 0.54, 1.0),
    Good.COAL: (0.36, 0.36, 0.4, 1.0),
    Good.STEEL: (0.62, 0.68, 0.76, 1.0),
    Good.GOODS: (0.34, 0.5, 0.88, 1.0),
    Good.CLAY: (0.78, 0.46, 0.3, 1.0),
    Good.LIMESTONE: (0.86, 0.84, 0.76, 1.0),
    Good.SAND: (0.94, 0.86, 0.58, 1.0),
    Good.POTATOES: (0.74, 0.6, 0.38, 1.0),
    Good.RICE: (0.94, 0.92, 0.82, 1.0),
    Good.SOYBEANS: (0.84, 0.8, 0.5, 1.0),
    Good.MAIZE: (0.95, 0.78, 0.22, 1.0),
    Good.SOY_SAUCE: (0.36, 0.2, 0.14, 1.0),
    Good.TOFU: (0.96, 0.95, 0.9, 1.0),
    Good.MISO: (0.72, 0.5, 0.26, 1.0),
    Good.TEA: (0.46, 0.68, 0.34, 1.0),
    Good.DRIED_FISH: (0.78, 0.7, 0.52, 1.0),
    Good.CATTLE: (0.5, 0.32, 0.2, 1.0),
    Good.PIGS: (0.9, 0.64, 0.62, 1.0),
    Good.CHICKENS: (0.94, 0.92, 0.86, 1.0),
    Good.EGGS: (0.96, 0.9, 0.78, 1.0),
    Good.SHEEP: (0.9, 0.9, 0.86, 1.0),
    Good.MEAT: (0.8, 0.26, 0.26, 1.0),
    Good.FLAX: (0.56, 0.66, 0.9, 1.0),
    Good.HOPS: (0.56, 0.78, 0.36, 1.0),
    Good.MACHINERY: (0.44, 0.46, 0.52, 1.0),
    Good.BRICKS: (0.74, 0.32, 0.24, 1.0),
    Good.CEMENT: (0.66, 0.66, 0.64, 1.0),
    Good.GLASS: (0.6, 0.86, 0.92, 1.0),
    Good.BEER: (0.94, 0.7, 0.2, 1.0),
    Good.VODKA: (0.88, 0.92, 0.96, 1.0),
    Good.SAKE: (0.92, 0.9, 0.8, 1.0),
    Good.LEATHER: (0.58, 0.36, 0.2, 1.0),
    Good.SHOES: (0.36, 0.22, 0.16, 1.0),
    Good.PLASTICS: (0.92, 0.36, 0.42, 1.0),
    Good.APPLIANCES: (0.86, 0.88, 0.9, 1.0),
    Good.PAPER: (0.96, 0.94, 0.86, 1.0),
    Good.NEWSPAPERS: (0.7, 0.7, 0.66, 1.0),
    Good.REFINED_SUGAR: (1.0, 0.92, 0.94, 1.0),
    Good.PORCELAIN: (0.4, 0.56, 0.86, 1.0),
    Good.PASSENGERS: (0.36, 0.76, 0.6, 1.0),
    Good.MAIL: (0.68, 0.44, 0.86, 1.0),
    Good.MILK: (0.95, 0.95, 0.93, 1.0),
    Good.DAIRY: (0.95, 0.85, 0.5, 1.0),
    Good.POTS: (0.7, 0.45, 0.3, 1.0),
    Good.STOVE_TILES: (0.35, 0.55, 0.75, 1.0),
    Good.CASTINGS: (0.4, 0.4, 0.44, 1.0),
    Good.SAUSAGES: (0.7, 0.3, 0.24, 1.0),
    Good.JUICE: (0.96, 0.6, 0.16, 1.0),
    Good.COLA: (0.69, 0.11, 0.13, 1.0),
    Good.LUXURIES: (0.6, 0.3, 0.65, 1.0),
}
CAR_EMPTY = (0.17, 0.15, 0.13, 1.0)
CAR_LOADED = (0.62, 0.45, 0.2, 0.75)
# How opaque a load still gathering at the station for a car is, as a share of one in it.
GATHERING_SHARE = 0.45
PAGE_COLOURS.update(
    {CAR_EMPTY: palette.from_hex("#D9CAB4"), CAR_LOADED: (*palette.BRONZE[:3], 0.75)}
)
CHIP_SIZE = (24.0, 28.0)
CHIP_ICON = 18.5
CHIP_BADGE = 7.0
# The icon of a good still gathering for a car, and the letters of how much of it there is.
GATHERING_ICON = 15.0
GATHERING_FONT = 11.5
# On-screen size of a good's icon, drawn smaller than it lies on its sheet (ICON_PIXELS).
ICON_SIZE = 20.0
# Room one good and its figure take in a row of them.
GOOD_ITEM_WIDTH = 78.0
# Room the monthly summary cards take along the right edge of the map; windows open beside it.
CARDS_WIDTH = 278.0
# Where windows open: big ones just under the board with the company's money and the plate hanging
# from it while the game is paused (top_bar.draw_pause_banner), and a cell's or station's details
# down the left side of the map.
WINDOW_TOP = 66.0
SIDE_WINDOW_TOP = 100.0
SIDE_WINDOW_POS = (16.0, SIDE_WINDOW_TOP)
# How far down the screen the plate a paused game hangs under the board reaches, as the bar last
# measured it (top_bar.draw_top_bar), and the room between it and big windows.
_PLATE = {"bottom": 0.0}
PLATE_GAP = 8.0


def window_top() -> float:
    """How far down the screen big windows open: under the plate a paused game hangs under the
    board, so it covers none of their titles, and at least WINDOW_TOP."""
    return max(WINDOW_TOP, _PLATE["bottom"] + PLATE_GAP)


def window_size(size: tuple[float, float]) -> tuple[float, float]:
    """A big window's size, lower where the screen has too little room for it under window_top."""
    room = imgui.get_io().display_size.y - window_top() - PLATE_GAP
    return size[0], min(size[1], room)


def plate_reaches(bottom: float) -> None:
    """Notes how far down the screen the plate of a paused game reaches (window_top)."""
    _PLATE["bottom"] = bottom


# Panels laid over the map: no title or border, sized to what they hold, and never taking the
# keyboard or a saved place.
OVERLAY_FLAGS = (
    imgui.WindowFlags_.no_decoration.value
    | imgui.WindowFlags_.always_auto_resize.value
    | imgui.WindowFlags_.no_saved_settings.value
    | imgui.WindowFlags_.no_focus_on_appearing.value
    | imgui.WindowFlags_.no_nav.value
)
# Long lists in tables: striped rows under headers that stay put while the rows scroll.
LIST_TABLE_FLAGS = (
    imgui.TableFlags_.row_bg.value
    | imgui.TableFlags_.borders_inner_h.value
    | imgui.TableFlags_.scroll_y.value
    | imgui.TableFlags_.sizing_fixed_fit.value
)


FONTS_DIR = Path(__file__).parent / "fonts"
# The game's letters: Bitter, a slab serif, in a regular cut and a bold one (src/railroads/ui/
# fonts/, made by tools/build_fonts.py), at the size that keeps lines as long as hello_imgui's
# DroidSans at 15 did.
FONT_REGULAR = "Bitter-Regular.ttf"
FONT_BOLD = "Bitter-Bold.ttf"
FONT_SIZE = 14.5
# hello_imgui's own fonts merged behind each cut: DroidSans for the few Greek and Cyrillic place
# names Bitter lacks, and the Font Awesome 4 icons the windows use.
FALLBACK_FONTS = ("fonts/DroidSans.ttf", "fonts/fontawesome-webfont.ttf")

_bold: imgui.ImFont | None = None


def _load_cut(name: str) -> imgui.ImFont:
    """One cut of the game's letters, with the fallback fonts merged behind it."""
    own = hello_imgui.FontLoadingParams(inside_assets=False)
    font = hello_imgui.load_font(str(FONTS_DIR / name), FONT_SIZE, own)
    for fallback in FALLBACK_FONTS:
        merged = hello_imgui.FontLoadingParams(merge_to_last_font=True)
        hello_imgui.load_font(fallback, FONT_SIZE, merged)
    return font


def load_fonts() -> None:
    """The runner's callback for its fonts: the regular cut first, which makes it the default,
    then the bold one."""
    global _bold
    _load_cut(FONT_REGULAR)
    _bold = _load_cut(FONT_BOLD)


def bold_font() -> imgui.ImFont:
    """The bold cut, or the font in use where none was loaded (tests)."""
    return _bold if _bold is not None else imgui.get_font()


@contextmanager
def bold() -> Iterator[None]:
    """Text drawn inside it in the bold cut, at the size in use."""
    imgui.push_font(bold_font(), 0.0)
    try:
        yield
    finally:
        imgui.pop_font()


def apply_theme() -> None:
    style = imgui.get_style()
    style.window_rounding = 8.0
    style.child_rounding = 6.0
    style.frame_rounding = 5.0
    style.popup_rounding = 6.0
    style.grab_rounding = 4.0
    style.scrollbar_rounding = 6.0
    style.tab_rounding = 5.0
    style.window_border_size = 1.0
    style.frame_border_size = 0.0
    style.window_padding = imgui.ImVec2(12, 10)
    style.frame_padding = imgui.ImVec2(8, 4)
    style.item_spacing = imgui.ImVec2(8, 6)
    style.item_inner_spacing = imgui.ImVec2(6, 4)
    style.cell_padding = imgui.ImVec2(6, 4)
    style.scrollbar_size = 12.0
    style.window_title_align = imgui.ImVec2(0.0, 0.5)
    colors = {
        imgui.Col_.text: TEXT,
        imgui.Col_.text_disabled: TEXT_DIM,
        imgui.Col_.window_bg: PANEL,
        imgui.Col_.child_bg: (0.0, 0.0, 0.0, 0.0),
        imgui.Col_.popup_bg: (*palette.WALNUT[:3], 0.98),
        imgui.Col_.border: BORDER,
        imgui.Col_.frame_bg: FRAME,
        imgui.Col_.frame_bg_hovered: FRAME_HOVER,
        imgui.Col_.frame_bg_active: FRAME_ACTIVE,
        imgui.Col_.title_bg: (0.15, 0.12, 0.1, 1.0),
        imgui.Col_.title_bg_active: (0.24, 0.17, 0.1, 1.0),
        imgui.Col_.title_bg_collapsed: (0.15, 0.12, 0.1, 0.8),
        imgui.Col_.scrollbar_bg: (0.0, 0.0, 0.0, 0.0),
        imgui.Col_.scrollbar_grab: FRAME_HOVER,
        imgui.Col_.scrollbar_grab_hovered: FRAME_ACTIVE,
        imgui.Col_.scrollbar_grab_active: BRASS_DARK,
        imgui.Col_.check_mark: BRASS,
        imgui.Col_.slider_grab: BRASS_DARK,
        imgui.Col_.slider_grab_active: BRASS,
        imgui.Col_.button: FRAME,
        imgui.Col_.button_hovered: FRAME_HOVER,
        imgui.Col_.button_active: BRASS_DARK,
        imgui.Col_.header: (0.3, 0.23, 0.15, 1.0),
        imgui.Col_.header_hovered: (0.38, 0.29, 0.18, 1.0),
        imgui.Col_.header_active: BRASS_DARK,
        imgui.Col_.separator: BORDER,
        imgui.Col_.tab: FRAME,
        imgui.Col_.tab_hovered: FRAME_ACTIVE,
        imgui.Col_.tab_selected: BRASS_DARK,
        imgui.Col_.tab_selected_overline: BRASS,
        imgui.Col_.tab_dimmed: FRAME,
        imgui.Col_.tab_dimmed_selected: BRASS_DARK,
        imgui.Col_.tab_dimmed_selected_overline: BRASS,
        imgui.Col_.resize_grip: (0.0, 0.0, 0.0, 0.0),
        imgui.Col_.resize_grip_hovered: BRASS_DARK,
        imgui.Col_.resize_grip_active: BRASS,
        imgui.Col_.plot_histogram: BRASS,
        imgui.Col_.table_header_bg: PANEL_LIGHT,
        imgui.Col_.table_border_strong: BORDER,
        imgui.Col_.table_border_light: (0.3, 0.24, 0.17, 0.4),
        imgui.Col_.table_row_bg_alt: (1.0, 0.95, 0.85, 0.03),
        imgui.Col_.text_selected_bg: (0.86, 0.66, 0.32, 0.35),
        imgui.Col_.nav_cursor: BRASS,
    }
    for index, color in colors.items():
        style.set_color_(index, imgui.ImVec4(*color))


def color_u32(rgba: Rgba) -> int:
    return imgui.get_color_u32(imgui.ImVec4(*page_colour(rgba)))


# How strongly the town lens tints each town's land, and the step between towns' hues.
TOWN_TINT_ALPHA = 0.5
GOLDEN_ANGLE = 0.381966


def town_tint(town: int, alpha: float = TOWN_TINT_ALPHA) -> Rgba:
    """A town's own colour: hues a golden angle apart, so neighbouring towns, numbered one after
    another as they come up, look unlike."""
    hue = (town * GOLDEN_ANGLE) % 1.0
    red, green, blue = colorsys.hsv_to_rgb(hue, 0.75, 0.95)
    return (red, green, blue, alpha)


def rgba_u32(rgba: Rgba) -> int:
    """A colour packed for a draw list as it is, leaving out the style's alpha."""
    return imgui.color_convert_float4_to_u32(imgui.ImVec4(*page_colour(rgba)))


def left_of_cards(screen_width: float, window_width: float) -> float:
    """Where a window this wide first opens so that it stands just left of the news cards, but
    never past the screen's left edge."""
    return max(8.0, screen_width - window_width - CARDS_WIDTH - 16)


# How many characters wide a tooltip runs before its lines wrap.
TIP_WIDTH = 36


def tip(text: str, *, disabled: bool = False) -> None:
    """Shows `text` while the last item is hovered, even while it is disabled if `disabled`,
    its lines wrapped at TIP_WIDTH characters so a long one stays on the screen."""
    flags = imgui.HoveredFlags_.allow_when_disabled.value if disabled else 0
    if imgui.is_item_hovered(flags):
        imgui.begin_tooltip()
        imgui.push_text_wrap_pos(imgui.get_font_size() * TIP_WIDTH)
        imgui.text_unformatted(text)
        imgui.pop_text_wrap_pos()
        imgui.end_tooltip()


def colored(rgba: Rgba, text: str) -> None:
    """A line of text in a colour of its own (page_colour)."""
    imgui.text_colored(imgui.ImVec4(*page_colour(rgba)), text)


# What the short parts of a line stand between, where a sentence would be too long.
DOT = "  ·  "


def more_tip(text: str) -> None:
    """A faint (?) on the current line, saying `text` on hover: where a window keeps what it
    explains in full, so its own lines stay short."""
    imgui.same_line(0, 6)
    imgui.text_disabled(fa.ICON_FA_QUESTION_CIRCLE)
    tip(text)


# How opaque a map colour is in a legend's swatch, whatever it is laid over the map with, and
# the land a border's swatch is edged round, so a dark border shows on a dark window.
SWATCH_ALPHA = 0.9
SWATCH_GROUND = (0.45, 0.55, 0.32, 0.9)


def draw_swatch(
    draw_list: imgui.ImDrawList, centre: tuple[float, float], radius: float, rgba: Rgba, line: bool
) -> None:
    """A small hexagon, pointy end up as the map's cells stand, filled with a colour the map is
    tinted with or, if `line`, only edged in it, as a border drawn on the map is."""
    x, y = centre
    corners = [
        imgui.ImVec2(x + radius * math.cos(angle), y + radius * math.sin(angle))
        for angle in (math.radians(60 * side - 90) for side in range(6))
    ]
    closed = imgui.ImDrawFlags_.closed.value
    colour = rgba_u32((*rgba[:3], SWATCH_ALPHA))
    if line:
        draw_list.add_convex_poly_filled(corners, rgba_u32(SWATCH_GROUND))
        draw_list.add_polyline(corners, colour, 2.5, closed)
        return
    draw_list.add_convex_poly_filled(corners, colour)
    draw_list.add_polyline(corners, color_u32(BORDER), 1.0, closed)


def legend(items: Sequence[tuple[Rgba, str, bool]], room: float = 0.0) -> None:
    """What the map's colours mean, each a hexagon (draw_swatch) and a word, side by side on
    the current line, running on to the next where wider than `room` (if given)."""
    size = imgui.get_text_line_height()
    left = imgui.get_cursor_pos_x()
    for index, (rgba, label, line) in enumerate(items):
        if index:
            width = size + 4 + imgui.calc_text_size(label).x
            imgui.same_line(0, 14)
            if room and imgui.get_cursor_pos_x() + width > left + room:
                imgui.new_line()
        imgui.dummy((size, size))
        low = imgui.get_item_rect_min()
        centre = (low.x + size / 2, low.y + size / 2)
        draw_swatch(imgui.get_window_draw_list(), centre, size * 0.45, rgba, line)
        imgui.same_line(0, 4)
        imgui.text_disabled(label)


# The room between a chart key's columns.
KEY_GAP = 16.0


def colour_key(items: Sequence[tuple[Rgba, str, str]], room: float) -> None:
    """What a chart's colours mean: each a square of its colour, its name and, dimmed at its
    column's right, how much of it there is, in equal columns across `room`, row by row."""
    if not items:
        return
    size = imgui.get_text_line_height()
    widest = max(
        size + 4 + imgui.calc_text_size(label).x + KEY_GAP + imgui.calc_text_size(amount).x
        for _, label, amount in items
    )
    columns = max(1, int((room + KEY_GAP) // (widest + KEY_GAP)))
    cell = room / columns
    left = imgui.get_cursor_pos_x()
    draw = imgui.get_window_draw_list()
    for index, (rgba, label, amount) in enumerate(items):
        start = left + index % columns * cell
        if index % columns:
            imgui.same_line(start)
        imgui.dummy((size, size))
        low = imgui.get_item_rect_min()
        corner, far = (low.x + 2, low.y + 2), (low.x + size - 2, low.y + size - 2)
        draw.add_rect_filled(corner, far, rgba_u32(rgba), 2.0)
        draw.add_rect(corner, far, color_u32(BORDER), 2.0)
        imgui.same_line(0, 4)
        imgui.text(label)
        imgui.same_line(start + cell - KEY_GAP - imgui.calc_text_size(amount).x)
        imgui.text_disabled(amount)


def rarity_rgba(tier: Tier) -> Rgba:
    """The colour of a rarity, the same everywhere in the game."""
    return (*(channel / 255 for channel in TIER_COLOURS[tier]), 1.0)


def rarity_name_u32(kind: BuildingKind, bright: bool = True) -> int:
    """The colour of a building's name drawn straight on a draw list: its rarity's, faded where
    it stands for something that is not there."""
    red, green, blue, _ = page_colour(rarity_rgba(RARITY[kind]))
    faded = 0.6 if on_page() else 0.45
    return imgui.get_color_u32(imgui.ImVec4(red, green, blue, 1.0 if bright else faded))


def building_name(kind: BuildingKind, text: str | None = None) -> None:
    """A building's name, or `text` for it, in the colour of its rarity, named on hover."""
    colored(rarity_rgba(RARITY[kind]), kind.value if text is None else text)
    tip(f"{RARITY[kind].value.capitalize()} building")


def toggle_button(
    label: str, on: bool, tooltip: str = "", size: tuple[float, float] = (0, 0)
) -> bool:
    """A button lit while `on`: on the wood of a bar in light bronze with gunmetal letters, on a
    page in bronze with bone ones; returns whether it was clicked."""
    if on:
        page = on_page()
        lit = palette.BRONZE if page else palette.BRONZE_LIGHT
        hovered = palette.BRONZE_LIGHT if page else palette.BEIGE
        letters = palette.BONE if page else palette.GUNMETAL
        imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(*lit))
        imgui.push_style_color(imgui.Col_.button_hovered, imgui.ImVec4(*hovered))
        imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(*letters))
    clicked = imgui.button(label, size)
    if on:
        imgui.pop_style_color(3)
    if tooltip:
        tip(tooltip)
    return clicked


def main_button(label: str, size: tuple[float, float] = (0, 0)) -> bool:
    """A window's main button, such as Buy or Load, in brass, on a page cream with a thick bronze
    rim; returns whether it was clicked."""
    if on_page():
        imgui.push_style_color(imgui.Col_.border, imgui.ImVec4(*palette.BRONZE))
        imgui.push_style_var(imgui.StyleVar_.frame_border_size, 2.5)
        clicked = imgui.button(label, size)
        imgui.pop_style_var()
        imgui.pop_style_color()
    else:
        imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(*BRASS_DARK))
        imgui.push_style_color(imgui.Col_.button_hovered, imgui.ImVec4(*BRASS))
        imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(0.12, 0.09, 0.05, 1.0))
        clicked = imgui.button(label, size)
        imgui.pop_style_color(3)
    if clicked:
        play("press")
    return clicked


def danger_button(label: str, size: tuple[float, float] = (0, 0)) -> bool:
    """A button doing something that can't be undone, such as selling, in red, cherry on a page
    with bone letters."""
    imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(*page_colour(DANGER)))
    imgui.push_style_color(imgui.Col_.button_hovered, imgui.ImVec4(*page_colour(DANGER_HOVER)))
    imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(*(palette.BONE if on_page() else TEXT)))
    clicked = imgui.button(label, size)
    imgui.pop_style_color(3)
    return clicked


@dataclass(frozen=True)
class IconAtlas:
    texture: hello_imgui.TextureGpu
    # Where each good's icon lies on the texture, as two opposite corners from 0 to 1.
    places: Mapping[str, tuple[tuple[float, float], tuple[float, float]]]


# The categories whose little icons stand beside their goods' icons, at most two to a good and the
# first a good belongs to on top, so that what homes live on comes before what works make things of.
# Bullion is left out, being precious metals over again.
BADGES = (
    Need.FOOD,
    Need.LUXURIES,
    Need.COMMON,
    Need.ALCOHOL,
    Need.HEATING,
    Need.MATERIALS,
    Need.FRUIT,
    Need.FIBRE,
    Need.PRECIOUS,
    Need.BOILER_FUEL,
    Need.FEED,
)
# How big that icon is, as a share of the good's, how far it keeps from it and from the next, and how
# many pixels big it is drawn on the sheet for every size it shows at.
BADGE_SHARE = 0.375
BADGE_GAP = 1.0
BADGE_PIXELS = (12, 16, 20, 24, 32)


@cache
def badges_of(good: Good | Need) -> tuple[Need, ...]:
    """The categories shown beside the icon of a good, or of a need only that good meets, at most
    two; none for a category itself or the one of the good's own name, whose icon is the good's."""
    if isinstance(good, Need):
        goods = FITS.get(good, ())
        if len(goods) != 1:
            return ()
        good = goods[0]
    found = [need for need in BADGES if good in FITS[need] and need.value != good.value]
    return tuple(found[:2])


@cache
def _icon_atlas() -> IconAtlas:
    """The goods' icons, and under them the BADGES shrunk to BADGE_PIXELS, as the graphics card would
    shrink them that far with a shimmer."""
    with Image.open(ICONS_PNG) as opened:
        icons = opened.convert("RGBA")
    spots = {
        name: (x, y, ICON_PIXELS) for name, (x, y) in json.loads(ICONS_INDEX.read_text()).items()
    }
    sheet = Image.new("RGBA", (icons.width, icons.height + sum(BADGE_PIXELS)))
    sheet.paste(icons, (0, 0))
    top = icons.height
    for pixels in BADGE_PIXELS:
        for index, need in enumerate(BADGES):
            x, y, side = spots[need.value]
            small = icons.crop((x, y, x + side, y + side)).resize(
                (pixels, pixels), Image.Resampling.LANCZOS
            )
            sheet.paste(small, (index * pixels, top))
            spots[f"{need.value} {pixels}"] = (index * pixels, top, pixels)
        top += pixels
    places = {
        name: (
            (x / sheet.width, y / sheet.height),
            ((x + side) / sheet.width, (y + side) / sheet.height),
        )
        for name, (x, y, side) in spots.items()
    }
    return IconAtlas(blown_up_texture(np.asarray(sheet, dtype=np.uint8), 1), places)


def _draw_badges_over(
    draw_list: imgui.ImDrawList, good: Good, low: imgui.ImVec2, high: imgui.ImVec2
) -> None:
    """The small icons of a good's categories side by side along the top of its car's chip, from the
    right, over the good."""
    atlas = _icon_atlas()
    white = imgui.get_color_u32(imgui.ImVec4(1.0, 1.0, 1.0, 1.0))
    pixels = badge_pixels(CHIP_BADGE)
    right = high.x - 2.0
    for need in badges_of(good):
        corner = (right - CHIP_BADGE, low.y + 1.5)
        place = atlas.places[f"{need.value} {pixels}"]
        far = (right, corner[1] + CHIP_BADGE)
        texture = imgui.ImTextureRef(atlas.texture.texture_id())
        draw_list.add_image(texture, corner, far, *place, white)
        right -= CHIP_BADGE + BADGE_GAP


def badge_pixels(side: float) -> int:
    """The size on the sheet to draw a category's small icon `side` points big from."""
    device = side * imgui.get_io().display_framebuffer_scale.x
    return next((each for each in BADGE_PIXELS if each >= device - 0.5), BADGE_PIXELS[-1])


def with_badges(size: float) -> float:
    """How wide an icon `size` big is with the room for categories beside it."""
    return size + BADGE_GAP + size * BADGE_SHARE


def icon_width(cargo: Good | Need | Mix, size: float) -> float:
    """How wide the icon of a good, a need or a car of several `size` big is with its categories."""
    return with_badges(size) if not isinstance(cargo, Mix) and badges_of(cargo) else size


def draw_badged_icon(
    draw_list: imgui.ImDrawList, good: Good | Need, top_left: tuple[float, float], size: float
) -> Need | None:
    """A good's icon `size` big with the small icons of the categories it belongs to one under the
    other on its right, clear of it; returns the category the mouse is on, if any."""
    pointed = None
    draw_good_icon(draw_list, good, top_left, size)
    atlas = _icon_atlas()
    side = size * BADGE_SHARE
    pixels = badge_pixels(side)
    faded = imgui.get_color_u32(imgui.ImVec4(1.0, 1.0, 1.0, 1.0))
    left, top = top_left[0] + size + BADGE_GAP, top_left[1]
    for need in badges_of(good):
        low, high = atlas.places[f"{need.value} {pixels}"]
        draw_list.add_image(
            imgui.ImTextureRef(atlas.texture.texture_id()),
            (left, top),
            (left + side, top + side),
            low,
            high,
            faded,
        )
        if imgui.is_mouse_hovering_rect((left, top), (left + side, top + side + BADGE_GAP)):
            pointed = need
        top += side + BADGE_GAP
    return pointed


def draw_good_icon(
    draw_list: imgui.ImDrawList,
    good: Good | Need | Mix,
    top_left: tuple[float, float],
    size: float = ICON_SIZE,
    tall: float | None = None,
) -> None:
    """A good's icon, drawn at a place on the screen; a car of several goods as theirs, each in
    its part of a box `size` wide and `tall` high (mix_parts), square unless given."""
    if isinstance(good, Mix):
        low = imgui.ImVec2(*top_left)
        high = imgui.ImVec2(top_left[0] + size, top_left[1] + (tall or size))
        for each, (part_low, part_high) in zip(
            good.goods, mix_parts(len(good.goods), low, high), strict=False
        ):
            side = min(part_high[0] - part_low[0], part_high[1] - part_low[1]) - 1
            corner = (
                (part_low[0] + part_high[0] - side) / 2,
                (part_low[1] + part_high[1] - side) / 2,
            )
            draw_good_icon(draw_list, each, corner, side)
        return
    atlas = _icon_atlas()
    low, high = atlas.places[good.value]
    bottom_right = (top_left[0] + size, top_left[1] + size)
    faded = imgui.get_color_u32(imgui.ImVec4(1.0, 1.0, 1.0, 1.0))
    draw_list.add_image(
        imgui.ImTextureRef(atlas.texture.texture_id()), top_left, bottom_right, low, high, faded
    )


def good_icon(
    good: Good | Need,
    *,
    framed: bool = False,
    size: float = ICON_SIZE,
    column: bool = False,
) -> None:
    """A good's icon with its categories beside it, inline and named on hover with what a category
    holds, centred on the line's text; `framed` is for lines lined up with buttons by
    align_text_to_frame_padding, and `column` for names under one another, some after icons with
    categories, which then all leave room for them."""
    height = imgui.get_frame_height() if framed else imgui.get_text_line_height()
    imgui.dummy((with_badges(size) if column else icon_width(good, size), height))
    low = imgui.get_item_rect_min()
    corner = (low.x, low.y + (height - size) / 2)
    pointed = draw_badged_icon(imgui.get_window_draw_list(), good, corner, size)
    tip(icon_name(good if pointed is None else pointed))


@cache
def icon_name(good: Good | Need) -> str:
    """What hovering a good's icon says: its name and what one unit of it is, and for a category
    of goods what is in it, by the alphabet."""
    if isinstance(good, Good):
        return unit_label(good)
    goods = FITS.get(good, ())
    if len(goods) > 1:
        return f"{good.value}: {', '.join(sorted(each.value for each in goods))}"
    return good.value


def good_amount(good: Good | Need, amount: str, *, framed: bool = False) -> None:
    """A good's icon followed by how much of it, on the current line."""
    good_icon(good, framed=framed)
    imgui.same_line(0, 3)
    imgui.text(amount)


def gathered(held: float, size: float) -> int:
    """How much of a good there is of what fills a car, in whole units; never as much while it is
    still short."""
    return min(round(held), math.ceil(size) - 1)


def car_chip(
    key: str,
    good: Good | Mix,
    load: float | None = None,
    tooltip: str = "",
    capacity: float | None = None,
    gathering: bool = False,
) -> bool:
    """A car drawn as a small upright chip with its good's icon, filled from the bottom by its
    load out of its capacity when one is given (_draw_load), and while `gathering` with how much
    of it there is under the icon; returns whether it was clicked."""
    clicked, draw_list, low, high = _chip(key)
    _draw_load(draw_list, good, load, capacity, low, high, 3.0, gathering)
    if gathering and load is not None and capacity:
        icon = GATHERING_ICON
        top = low.y + 1
        text = f"{gathered(load, capacity):,}"
        with bold():
            wide = imgui.calc_text_size(text).x / imgui.get_font_size()
        size = min(GATHERING_FONT, (CHIP_SIZE[0] - 2) / wide)
        corner = (low.x + (CHIP_SIZE[0] - wide * size) / 2, high.y - size - 0.5)
        draw_list.add_text(bold_font(), size, corner, color_u32(palette.INK), text)
    else:
        icon = CHIP_ICON
        top = high.y - CHIP_ICON - 1
        if isinstance(good, Good):
            _draw_badges_over(draw_list, good, low, high)
    draw_good_icon(draw_list, good, (low.x + (CHIP_SIZE[0] - icon) / 2, top), icon)
    _chip_edge(draw_list, low, high, tooltip)
    return clicked


def mixed_chip(key: str, mix: Mix, tooltip: str = "") -> Good | None:
    """A car of several goods as a chip like car_chip's, its first good in its upper half and
    the others side by side in its lower (mix_parts); returns the good clicked, if one was."""
    clicked, draw_list, low, high = _chip(key)
    mouse = imgui.get_mouse_pos()
    hit = None
    for good, (part_low, part_high) in zip(
        mix.goods, mix_parts(len(mix.goods), low, high), strict=False
    ):
        inside = part_low[0] <= mouse.x < part_high[0] and part_low[1] <= mouse.y < part_high[1]
        if imgui.is_item_hovered() and inside:
            hit = good
            draw_list.add_rect_filled(part_low, part_high, color_u32((*BRASS[:3], 0.25)), 2.0)
    draw_good_icon(draw_list, mix, (low.x, low.y), CHIP_SIZE[0], CHIP_SIZE[1])
    _chip_edge(draw_list, low, high, tooltip)
    return hit if clicked else None


def mix_parts(
    goods: int, low: imgui.ImVec2, high: imgui.ImVec2
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Where each good of a car of several lies in its picture: the first in the upper half,
    the others side by side in the lower."""
    middle = (low.y + high.y) / 2
    top = ((low.x, low.y), (high.x, middle))
    if goods < 3:
        return [top, ((low.x, middle), (high.x, high.y))]
    centre = (low.x + high.x) / 2
    return [top, ((low.x, middle), (centre, high.y)), ((centre, middle), (high.x, high.y))]


# How big a caption under a chip is, against the font.
CAPTION_SCALE = 0.72


def caption_under(text: str) -> None:
    """Writes `text` small and dim, centred under the item just drawn; the line under it needs
    caption_room() of room for it."""
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    size = imgui.get_font_size() * CAPTION_SCALE
    width = imgui.calc_text_size(text).x * CAPTION_SCALE
    corner = (low.x + (high.x - low.x - width) / 2, high.y + 1)
    imgui.get_window_draw_list().add_text(imgui.get_font(), size, corner, color_u32(TEXT_DIM), text)


def caption_room() -> None:
    """Leaves room under a line of chips for their captions."""
    imgui.dummy((0, imgui.get_font_size() * CAPTION_SCALE - imgui.get_style().item_spacing.y + 2))


def dining_chip(key: str, tooltip: str = "") -> None:
    """An express's dining car as a chip like car_chip's, with a cup on it."""
    _, draw_list, low, high = _chip(key)
    _draw_cup(draw_list, low, high, imgui.get_font_size())
    _chip_edge(draw_list, low, high, tooltip)


def draw_small_car(
    draw_list: imgui.ImDrawList,
    good: Good | Mix | None,
    load: float,
    capacity: float,
    top_left: tuple[float, float],
    size: tuple[float, float],
    gathering: bool = False,
) -> None:
    """A car as a small chip drawn at a place on the screen, like car_chip's but not clickable;
    no good is a dining car. `gathering` as _draw_load has it."""
    low = imgui.ImVec2(*top_left)
    high = imgui.ImVec2(top_left[0] + size[0], top_left[1] + size[1])
    rounding = min(3.0, size[0] / 5)
    draw_list.add_rect_filled(low, high, color_u32(CAR_EMPTY), rounding)
    icon = min(size[0], size[1]) * 0.85
    if good is None:
        _draw_cup(draw_list, low, high, icon)
    else:
        _draw_load(draw_list, good, load, capacity, low, high, rounding, gathering)
        corner = (low.x + (size[0] - icon) / 2, low.y + (size[1] - icon) / 2)
        draw_good_icon(draw_list, good, corner, icon)
    draw_list.add_rect(low, high, color_u32((0.0, 0.0, 0.0, 0.6)), rounding)


# The one wagon standing for a car's worth of room wherever the game counts in cars: how tall
# its body is for its width, and how big its wheels are for its body.
WAGON_BODY = 0.5
WAGON_WHEEL = 0.2


def wagon_width(label: str, font_size: float) -> float:
    """How wide a wagon with `label` on its side in `font_size` letters is."""
    text = imgui.calc_text_size(label).x * font_size / imgui.get_font_size()
    return max(text + 8.0, 18.0)


def wagon_height(width: float, label: str = "", font_size: float = 11.0) -> float:
    """How tall a wagon `width` wide is from its roof to its rails."""
    body = font_size + 1.0 if label else width * WAGON_BODY
    return body + body * WAGON_WHEEL * 1.9


def draw_wagon(
    draw_list: imgui.ImDrawList,
    top_left: tuple[float, float],
    width: float,
    label: str = "",
    font_size: float = 11.0,
) -> None:
    """A small dark open wagon seen from the side, on two wheels with bronze hubs, and `label` in
    bone letters on its side if one is given."""
    x, y = top_left
    body = font_size + 1.0 if label else width * WAGON_BODY
    wheel = body * WAGON_WHEEL
    dark = color_u32(palette.GUNMETAL)
    draw_list.add_rect_filled((x, y), (x + width, y + body), dark, 2.0)
    draw_list.add_line(
        (x + 0.5, y + 0.5), (x + width - 0.5, y + 0.5), color_u32(palette.GUNMETAL_LIGHT), 1.2
    )
    draw_list.add_rect_filled((x - 1.5, y + body - 1.5), (x + width + 1.5, y + body + 0.5), dark)
    for share in (0.27, 0.73):
        hub = (x + width * share, y + body + wheel * 0.9)
        draw_list.add_circle_filled(hub, wheel, dark)
        draw_list.add_circle_filled(hub, wheel * 0.4, color_u32(palette.BRONZE))
    if label:
        size = imgui.calc_text_size(label) * (font_size / imgui.get_font_size())
        corner = (x + (width - size.x) / 2, y + (body - size.y) / 2)
        draw_list.add_text(imgui.get_font(), font_size, corner, color_u32(palette.BONE), label)


def _draw_load(
    draw_list: imgui.ImDrawList,
    good: Good,
    load: float | None,
    capacity: float | None,
    low: imgui.ImVec2,
    high: imgui.ImVec2,
    rounding: float,
    gathering: bool = False,
) -> None:
    """A car's load, filling it from the bottom by its share of the car's capacity; paler, under
    a line, while `gathering`: the load still lies at the station."""
    if load is None:
        return
    size = capacity or (car_size(good) if isinstance(good, Good) else 0.0)
    share = max(0.0, min(1.0, load / size)) if size else 0.0
    if share > 0:
        top = high.y - (high.y - low.y) * share
        paint = (*CAR_LOADED[:3], CAR_LOADED[3] * GATHERING_SHARE) if gathering else CAR_LOADED
        draw_list.add_rect_filled((low.x, top), high, color_u32(paint), rounding)
        if gathering:
            draw_list.add_line((low.x, top), (high.x, top), color_u32(CAR_LOADED), 1.5)


def _draw_cup(
    draw_list: imgui.ImDrawList, low: imgui.ImVec2, high: imgui.ImVec2, font_size: float
) -> None:
    """A dining car's cup, centred on its chip."""
    font = imgui.get_font()
    scale = font_size / imgui.get_font_size()
    size = imgui.calc_text_size(fa.ICON_FA_COFFEE)
    width, height = size.x * scale, size.y * scale
    corner = (low.x + (high.x - low.x - width) / 2, low.y + (high.y - low.y - height) / 2)
    draw_list.add_text(font, font_size, corner, color_u32(BRASS), fa.ICON_FA_COFFEE)


def _chip(key: str) -> tuple[bool, imgui.ImDrawList, imgui.ImVec2, imgui.ImVec2]:
    """An empty car chip's button and back; whether it was clicked, and where it was drawn."""
    clicked = imgui.invisible_button(key, CHIP_SIZE)
    low = imgui.get_item_rect_min()
    high = imgui.get_item_rect_max()
    draw_list = imgui.get_window_draw_list()
    draw_list.add_rect_filled(low, high, color_u32(CAR_EMPTY), 3.0)
    return clicked, draw_list, low, high


def _chip_edge(
    draw_list: imgui.ImDrawList, low: imgui.ImVec2, high: imgui.ImVec2, tooltip: str
) -> None:
    """A car chip's edge, lit in brass and showing the tooltip while hovered."""
    hovered = imgui.is_item_hovered()
    edge = BRASS if hovered else (0.0, 0.0, 0.0, 0.6)
    draw_list.add_rect(low, high, color_u32(edge), 3.0, 1.5 if hovered else 1.0)
    if tooltip and hovered:
        imgui.set_tooltip(tooltip)


EMPTY_SLOT = (0.13, 0.12, 0.1, 1.0)


def empty_car_slot() -> None:
    """Room for one more car, drawn as a faint outline the size of a car chip."""
    imgui.dummy(CHIP_SIZE)
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    draw_list = imgui.get_window_draw_list()
    draw_list.add_rect_filled(low, high, color_u32(palette.TRACK if on_page() else EMPTY_SLOT), 3.0)
    draw_list.add_rect(low, high, color_u32(BORDER), 3.0, 1.0)


def rows_that_fit() -> tuple[float, int]:
    """Where a run of goods starts on the current line, and how many fit in a row from there."""
    return imgui.get_cursor_pos_x(), max(
        1, int(imgui.get_content_region_avail().x // GOOD_ITEM_WIDTH)
    )


def next_good_slot(index: int, left: float, per_row: int, gap: float = 10.0) -> None:
    """Places the next good of a run: `gap` beside the last, or at the start of a new row."""
    if index % per_row:
        imgui.same_line(0, gap)
    elif index:
        imgui.set_cursor_pos_x(left)


def goods_inline(
    goods: Mapping[Good, float] | Mapping[Need, float], empty: str = "-", least: float = 0.5
) -> None:
    """Each good held, as an icon and an amount, in as many rows as it takes; those there is less
    than `least` of are left out."""
    shown = [(good, amount) for good, amount in goods.items() if amount >= least]
    if not shown:
        imgui.text_disabled(empty)
        return
    left, per_row = rows_that_fit()
    for index, (good, amount) in enumerate(shown):
        next_good_slot(index, left, per_row)
        imgui.align_text_to_frame_padding()
        good_amount(good, f"{amount:.0f}", framed=True)
