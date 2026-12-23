"""The saves window in play: a tab to save the game under a name, over an older save or as a new
one, and a tab to load any save, autosaves and milestones included, and to export the game's
milestones all at once. The list of saves fills the window and its buttons stand at its foot,
always in view."""

from dataclasses import dataclass, field
from typing import Literal

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.saves import SaveInfo, Saves, milestones_of, name_problem
from railroads.ui import kit
from railroads.ui.ornate import begin_ornate, end_ornate
from railroads.ui.palette import BRONZE, FACE, HAIRLINE, INK, MUTED
from railroads.ui.save_files import BrowserFiles, DesktopFiles, draw_file_buttons, save_files
from railroads.ui.theme import DOT, GONE, GROWN, colored, rgba_u32, tip, window_size, window_top

WINDOW_SIZE = (560.0, 460.0)
LIST_HEIGHT = 240.0
# How far a save's lines stand in from the edges of its row.
ROW_PAD = (8.0, 5.0)
CANT_LOAD = "Can't be loaded"


@dataclass(frozen=True)
class SaveRequest:
    kind: Literal["save", "load"]
    name: str


def describe(info: SaveInfo) -> str:
    """A save's second line: the day in the game and the map, or why it can't be loaded."""
    if info.problem is not None:
        return CANT_LOAD
    return DOT.join(part for part in (info.date, info.title) if part)


def saved_when(info: SaveInfo) -> str:
    return info.saved_at.strftime("%Y-%m-%d %H:%M") if info.saved_at else ""


def _draw_row(info: SaveInfo, selected: bool, last: bool) -> bool:
    """A save as a row to pick, two lines tall: its name and when it was saved, then the day in
    the game and the map, or, greyed out, that it can't be loaded and why on hover. Returns
    whether it was clicked."""
    line = imgui.get_text_line_height()
    gap = imgui.get_style().item_spacing.y
    height = 2 * line + gap + 2 * ROW_PAD[1]
    low = imgui.get_cursor_screen_pos()
    width = imgui.get_content_region_avail().x
    imgui.push_style_var(imgui.StyleVar_.item_spacing, imgui.ImVec2(0, 0))
    clicked = imgui.selectable(f"##{info.path}", selected, size=(0, height))[0]
    imgui.pop_style_var()
    if info.problem is not None:
        tip(info.problem)
    draw = imgui.get_window_draw_list()
    left, top = low.x + ROW_PAD[0], low.y + ROW_PAD[1]
    broken = info.problem is not None
    draw.add_text((left, top), rgba_u32(MUTED if broken else INK), info.name)
    when = saved_when(info)
    if when:
        right = low.x + width - ROW_PAD[0] - imgui.calc_text_size(when).x
        draw.add_text((right, top), rgba_u32(MUTED), when)
    second = top + line + gap
    room = width - 2 * ROW_PAD[0]
    if broken:
        draw.add_text((left, second), rgba_u32(MUTED), CANT_LOAD)
        mark = left + imgui.calc_text_size(CANT_LOAD).x + 6
        draw.add_text((mark, second), rgba_u32(BRONZE), fa.ICON_FA_QUESTION_CIRCLE)
    else:
        draw.add_text((left, second), rgba_u32(MUTED), kit.shortened(describe(info), room))
    if not last:
        bottom = low.y + height
        draw.add_line((low.x, bottom), (low.x + width, bottom), rgba_u32(HAIRLINE), 1.0)
    return clicked


def draw_save_list(
    listing: list[SaveInfo], selected: str | None, height: float = LIST_HEIGHT
) -> tuple[str | None, bool]:
    """The saves as a list to pick from, `height` tall or, below nothing, filling the page down to
    that far above its foot; returns the one picked and whether it was double-clicked."""
    chosen = False
    imgui.push_style_color(imgui.Col_.child_bg, imgui.ImVec4(*FACE))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, kit.FRAME_ROUNDING)
    imgui.push_style_var(imgui.StyleVar_.child_border_size, 1.5)
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(4, 4))
    imgui.begin_child("saves", (0, height), imgui.ChildFlags_.borders.value)
    imgui.pop_style_var(3)
    imgui.pop_style_color()
    if not listing:
        imgui.text_disabled("No saves yet.")
    for index, info in enumerate(listing):
        if _draw_row(info, info.name == selected, index == len(listing) - 1):
            selected = info.name
            chosen = imgui.is_mouse_double_clicked(imgui.MouseButton_.left)
    imgui.end_child()
    return selected, chosen


def _foot(buttons: int, lines: int = 1) -> float:
    """How much room a window's foot under its list takes: rows of kit buttons and lines of
    text, with the gaps between them."""
    gap = imgui.get_style().item_spacing.y
    return (
        buttons * kit.button_height()
        + lines * imgui.get_text_line_height()
        + (buttons + lines) * gap
    )


@dataclass
class SavesWindow:
    open: bool = False
    name: str = ""
    selected: str | None = None
    message: str = ""
    listing: list[SaveInfo] = field(default_factory=list)
    files: BrowserFiles | DesktopFiles = field(default_factory=save_files)

    def show(self, saves: Saves) -> None:
        self.open = True
        self.message = ""
        self.refresh(saves)

    def refresh(self, saves: Saves) -> None:
        self.listing = saves.listing()

    def _brought_in(self, saves: Saves, name: str) -> None:
        self.refresh(saves)
        self.selected = name

    def draw(self, saves: Saves, game_id: str | None = None) -> SaveRequest | None:
        """The window; Export all shows only for a game's `game_id`."""
        if not self.open:
            return None
        width = imgui.get_io().display_size.x
        imgui.set_next_window_pos(
            ((width - WINDOW_SIZE[0]) / 2, window_top()), imgui.Cond_.appearing.value
        )
        imgui.set_next_window_size(window_size(WINDOW_SIZE), imgui.Cond_.appearing.value)
        expanded, self.open = begin_ornate(
            f"{fa.ICON_FA_SAVE}  Save and load###Save and load",
            imgui.WindowFlags_.no_scrollbar.value,
        )
        request = None
        if expanded and imgui.begin_tab_bar("saves tabs"):
            if imgui.begin_tab_item("Save")[0]:
                request = self._draw_save(saves)
                imgui.end_tab_item()
            if imgui.begin_tab_item("Load")[0]:
                request = self._draw_load(saves, game_id) or request
                imgui.end_tab_item()
            imgui.end_tab_bar()
        end_ornate()
        return request

    def _draw_save(self, saves: Saves) -> SaveRequest | None:
        mine = [info for info in self.listing if not info.autosave and not info.milestone]
        picked, _ = draw_save_list(mine, self.selected, -_foot(1))
        if picked != self.selected:
            self.selected = self.name = picked or ""
        problem = name_problem(self.name)
        label = "Overwrite" if not problem and saves.exists(self.name) else "Save"
        button = f"{fa.ICON_FA_SAVE}  {label}"
        widest = imgui.calc_text_size(f"{fa.ICON_FA_SAVE}  Overwrite").x
        button_width = widest + 2 * kit.BUTTON_PADDING[0] + 16
        spacing = imgui.get_style().item_spacing.x
        imgui.set_next_item_width(imgui.get_content_region_avail().x - button_width - spacing)
        imgui.push_style_var(
            imgui.StyleVar_.frame_padding,
            imgui.ImVec2(kit.BUTTON_PADDING[0], kit.BUTTON_PADDING[1]),
        )
        entered, self.name = imgui.input_text_with_hint(
            "##save name",
            "Name of the save",
            self.name,
            imgui.InputTextFlags_.enter_returns_true.value,
        )
        imgui.pop_style_var()
        imgui.same_line()
        imgui.begin_disabled(problem is not None)
        clicked = kit.button(button, (-1, 0), main=True)
        imgui.end_disabled()
        if problem and self.name:
            colored(GONE, problem)
        elif self.message:
            self._draw_message()
        else:
            imgui.text_disabled("Pick a save to write over it, or type a new name.")
        if (clicked or entered) and problem is None:
            return SaveRequest("save", self.name.strip())
        return None

    def _draw_message(self) -> None:
        """What the last save, export or import did, cut to the page's width, whole on hover."""
        shown = kit.shortened(self.message, imgui.get_content_region_avail().x)
        colored(GROWN, shown)
        if shown != self.message:
            tip(self.message)

    def _draw_load(self, saves: Saves, game_id: str | None) -> SaveRequest | None:
        self.selected, chosen = draw_save_list(self.listing, self.selected, -_foot(2))
        loadable = any(info.name == self.selected and info.problem is None for info in self.listing)
        imgui.begin_disabled(not loadable)
        clicked = kit.button(f"{fa.ICON_FA_FOLDER_OPEN}  Load", (-1, 0), main=True)
        imgui.end_disabled()
        message = draw_file_buttons(
            self.files,
            saves,
            self.selected,
            imgui.get_content_region_avail().x,
            lambda name: self._brought_in(saves, name),
            None if game_id is None else milestones_of(self.listing, game_id),
        )
        if message:
            self.message = message
        if self.message:
            self._draw_message()
        else:
            imgui.text_disabled("Loading leaves this game; save it first to keep it.")
        if loadable and self.selected and (clicked or chosen):
            return SaveRequest("load", self.selected)
        return None
