"""Monthly summaries along the right edge of the map: a card for each month that changed
something within reach of a station, and one for each piece of news history brings
(railroads.sim.happenings). Clicking a month opens what was built and pulled down there, station
by station, and outlines those cells on the map; clicking news opens its story and what it
changes."""

from collections.abc import Callable
from dataclasses import dataclass, field

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.grids import Cell
from railroads.sim.happenings import Headline
from railroads.sim.summaries import MonthSummary
from railroads.ui import kit
from railroads.ui.iso_camera import Vec2
from railroads.ui.palette import BONE, BONE_DIM, BRONZE_LIGHT
from railroads.ui.stations_window import look_at_button
from railroads.ui.theme import (
    CARDS_WIDTH,
    GONE,
    GROWN,
    OVERLAY_FLAGS,
    SIDE_WINDOW_TOP,
    colored,
    rgba_u32,
)

CARD_SIZE = (250.0, 50.0)
CARD_GAP = 6.0
CARD_ROUNDING = 8.0
CARDS_TOP = 70.0
MOST_CARDS = 5
KEPT = 24
WINDOW_WIDTH = 360.0
WINDOW_MAX_HEIGHT = 520.0


@dataclass
class Note:
    summary: MonthSummary | Headline
    seen: bool = False


@dataclass
class SummariesPanel:
    notes: list[Note] = field(default_factory=list)
    # The summary whose window is open.
    open: MonthSummary | Headline | None = None

    def add(self, summary: MonthSummary | Headline) -> None:
        self.notes.insert(0, Note(summary))
        del self.notes[KEPT:]

    def outlined(self) -> tuple[Cell, ...]:
        """The cells to outline on the map: those that changed in the open summary."""
        if not isinstance(self.open, MonthSummary):
            return ()
        return tuple(cell for station in self.open.stations for cell in station.cells)

    def draw(
        self,
        top_left: Vec2,
        bottom_right: Vec2,
        look_at: Callable[[Cell], None],
        name_of: Callable[[Cell], str],
    ) -> None:
        if self.notes:
            self._draw_cards(top_left, bottom_right)
        if self.open is not None:
            self._draw_window(look_at, name_of)

    def _draw_cards(self, top_left: Vec2, bottom_right: Vec2) -> None:
        imgui.set_next_window_pos(
            (bottom_right[0] - 12, top_left[1] + CARDS_TOP), imgui.Cond_.always.value, (1.0, 0.0)
        )
        flags = (
            OVERLAY_FLAGS
            | imgui.WindowFlags_.no_move.value
            | imgui.WindowFlags_.no_background.value
        )
        imgui.push_style_var(imgui.StyleVar_.window_padding.value, imgui.ImVec2(0, 0))
        imgui.push_style_var(imgui.StyleVar_.item_spacing.value, imgui.ImVec2(0, CARD_GAP))
        imgui.begin("##summaries", flags=flags)
        for index, note in enumerate(list(self.notes[:MOST_CARDS])):
            self._draw_card(index, note)
        if len(self.notes) > MOST_CARDS:
            imgui.text_disabled(f"  {len(self.notes) - MOST_CARDS} older")
        imgui.end()
        imgui.pop_style_var(2)

    def _draw_card(self, index: int, note: Note) -> None:
        summary = note.summary
        clicked = imgui.invisible_button(f"card{index}", CARD_SIZE)
        dismissed = imgui.is_item_clicked(imgui.MouseButton_.right.value)
        hovered = imgui.is_item_hovered()
        low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        draw_list = imgui.get_window_draw_list()
        picked = summary is self.open
        kit.wood_rect(draw_list, low, high, CARD_ROUNDING, fill=True)
        if hovered or picked:
            draw_list.add_rect(low, high, rgba_u32(BRONZE_LIGHT), CARD_ROUNDING, thickness=2.0)
        if not note.seen:
            draw_list.add_rect_filled(
                (low.x + 5, low.y + 9), (low.x + 8, high.y - 9), rgba_u32(BRONZE_LIGHT), 2.0
            )
        icon, line = _card_lines(summary)
        draw_list.add_text(
            (low.x + 16, low.y + 7),
            rgba_u32(BRONZE_LIGHT if not note.seen else BONE),
            f"{icon}  {summary.date}",
        )
        draw_list.add_text((low.x + 16, low.y + 27), rgba_u32(BONE_DIM), line)
        if hovered:
            imgui.set_tooltip("Click to see what changed; right click to dismiss")
        if clicked:
            note.seen = True
            self.open = None if picked else summary
        if dismissed:
            self.notes.remove(note)
            if picked:
                self.open = None

    def _draw_window(self, look_at: Callable[[Cell], None], name_of: Callable[[Cell], str]) -> None:
        summary = self.open
        assert summary is not None
        display = imgui.get_io().display_size
        imgui.set_next_window_pos(
            (display.x - CARDS_WIDTH - 12, SIDE_WINDOW_TOP), imgui.Cond_.appearing.value, (1.0, 0.0)
        )
        imgui.set_next_window_size_constraints((WINDOW_WIDTH, 0), (WINDOW_WIDTH, WINDOW_MAX_HEIGHT))
        flags = imgui.WindowFlags_.always_auto_resize.value
        if isinstance(summary, Headline):
            expanded, still_open = kit.begin_window(
                f"{summary.title}###summary", fa.ICON_FA_NEWSPAPER, flags, subtitle=summary.date
            )
            if expanded:
                _draw_headline(summary)
            kit.end_window()
            if not still_open:
                self.open = None
            return
        expanded, still_open = kit.begin_window(
            "Near your stations###summary", fa.ICON_FA_HOME, flags, subtitle=summary.date
        )
        if expanded:
            imgui.text_disabled("Outlined on the map. What changed within reach of:")
            for station in summary.stations:
                imgui.push_id(str(station.station))
                imgui.separator()
                imgui.align_text_to_frame_padding()
                imgui.text(name_of(station.station))
                imgui.same_line()
                look_at_button(station.station, look_at)
                for kind, count in sorted(station.changes.items(), key=lambda kc: -kc[1]):
                    color = GROWN if count > 0 else GONE
                    colored(color, f"   {count:+d}")
                    imgui.same_line()
                    imgui.text(kind.value)
                imgui.pop_id()
        kit.end_window()
        if not still_open:
            self.open = None


def _card_lines(summary: MonthSummary | Headline) -> tuple[str, str]:
    """The icon by a card's date, and the line under it."""
    if isinstance(summary, Headline):
        return fa.ICON_FA_NEWSPAPER, summary.title
    stations = len(summary.stations)
    where = "1 station" if stations == 1 else f"{stations} stations"
    parts = []
    if summary.built:
        parts.append(f"{summary.built} built")
    if summary.pulled_down:
        parts.append(f"{summary.pulled_down} pulled down")
    return fa.ICON_FA_HOME, f"{', '.join(parts)} near {where}"


def _draw_headline(headline: Headline) -> None:
    imgui.push_text_wrap_pos(0.0)
    imgui.text(headline.story)
    imgui.pop_text_wrap_pos()
    if headline.changes:
        imgui.separator()
    for line in headline.changes:
        imgui.bullet_text(line)
