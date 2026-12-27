"""Monthly summaries along the right edge of the map: a card for each month that changed
something within reach of a station, with the station's name and a picture of the building, and one
for each piece of news history brings (railroads.sim.happenings). Clicking a month opens what was built and pulled down there, station
by station, and outlines those cells on the map; clicking news opens its story and what it
changes. The cross on a card takes it away, and the button over them takes away all of them, the
older ones it only counts too."""

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.constructions import BuildingKind
from railroads.sim.grids import Cell
from railroads.sim.happenings import Headline
from railroads.sim.rarity import RARITY
from railroads.sim.summaries import MonthSummary, NewBuildings
from railroads.ui import kit
from railroads.ui.building_pictures import BuildingPictures
from railroads.ui.iso_camera import Vec2
from railroads.ui.palette import BEIGE, BONE, BONE_DIM, BRONZE_LIGHT
from railroads.ui.stations_window import look_at_button
from railroads.ui.theme import (
    CARDS_WIDTH,
    GONE,
    GROWN,
    OVERLAY_FLAGS,
    SIDE_WINDOW_TOP,
    Rgba,
    bold,
    colored,
    page_colour,
    rarity_rgba,
    rgba_u32,
)
from railroads.words import times_over

CARD_SIZE = (262.0, 50.0)
CARD_GAP = 6.0
CARD_ROUNDING = 8.0
# How far down the map the button over the cards stands, clear of the compass, how tall it is and
# where the cards begin under it.
CLEAR_TOP = 56.0
CLEAR_HEIGHT = 28.0
CARDS_TOP = CLEAR_TOP + CLEAR_HEIGHT + CARD_GAP
# The cross in a card's top right corner: how big it is, how wide a square of the corner takes its
# clicks, and how close to it the words beside it run.
CROSS = kit.ROUND * 2 / 3
CROSS_ROOM = 26.0
CROSS_GAP = 1.0
MOST_CARDS = 5
# How tall the plate counting the older cards is and how far in its words start, and how far over
# the buttons in the corner of the map it ends.
OLDER_HEIGHT = 24.0
OLDER_PADDING = 10.0
FOOT_GAP = 6.0
# A month's card: how many of its stations it shows, each in a row of its own, how high a row and
# the line counting the rest are, and the tile a building's picture stands on.
MOST_ROWS = 2
ROW_HEIGHT = 58.0
REST_HEIGHT = 18.0
TILE = (66.0, 52.0)
TILE_ROUNDING = 5.0
# The frame round a tile in the colour of its building's rarity, glowing a little outwards: how far
# outside the tile each of its lines runs, how strong it is and how wide.
FRAME = ((2.2, 0.16, 2.0), (1.0, 0.3, 2.0), (0.0, 1.0, 2.2))
# The tile in the window a month opens, and how far its count and name stand from it and each other.
WINDOW_TILE = (46.0, 36.0)
WINDOW_GAP = 10.0
# How solid the picture of a building pulled down is.
GONE_SOLID = 0.45
KEPT = 24
# How many months new buildings glow on the map, and over how many of the last their glow fades.
GLOWS_FOR = 12.0
FADES_OVER = 3.0
CARDS_FLAGS = (
    OVERLAY_FLAGS | imgui.WindowFlags_.no_move.value | imgui.WindowFlags_.no_background.value
)
WINDOW_WIDTH = 360.0


@dataclass(frozen=True)
class Row:
    """What changed near one station, as a month's card shows it."""

    station: str
    # The building pictured, whether it was pulled down rather than built, and what it is called.
    kind: BuildingKind
    gone: bool
    words: str


def card_rows(summary: MonthSummary, name_of: Callable[[Cell], str]) -> list[Row]:
    """A month's rows, a station each; stations that saw the same buildings change share one. Each
    pictures one kind, one built before one pulled down, and counts the others."""
    names: dict[tuple[tuple[tuple[BuildingKind, int], ...], tuple[Cell, ...]], list[str]] = {}
    for station in summary.stations:
        kinds = tuple(sorted(station.changes.items(), key=lambda changed: changed[1] < 0))
        names.setdefault((kinds, station.cells), []).append(name_of(station.station))
    rows = []
    for (kinds, _), near in names.items():
        kind, count = kinds[0]
        words = times_over(kind.value, abs(count))
        words = words[0].upper() + words[1:]
        if count < 0:
            words += " gone"
        if len(kinds) > 1:
            words += f" +{len(kinds) - 1}"
        rows.append(Row(", ".join(near), kind, count < 0, words))
    return rows


@dataclass
class Note:
    summary: MonthSummary | Headline
    seen: bool = False
    # What a month's card shows, worked out when it is first drawn and kept: no name on it changes.
    rows: list[Row] | None = None
    # The buildings the month put up, which glow on the map for the months `left`.
    built: tuple[NewBuildings, ...] = ()
    left: float = GLOWS_FOR


@dataclass
class SummariesPanel:
    notes: list[Note] = field(default_factory=list)
    # The summary whose window is open.
    open: MonthSummary | Headline | None = None
    pictures: BuildingPictures = field(default_factory=BuildingPictures)

    def add(self, summary: MonthSummary | Headline, built: tuple[NewBuildings, ...] = ()) -> None:
        self.notes.insert(0, Note(summary, built=built))
        del self.notes[KEPT:]

    def time_passed(self, months: float) -> None:
        """Lets the glow of new buildings go on for this many months."""
        for note in self.notes:
            if note.built:
                note.left -= months
                if note.left <= 0:
                    note.built = ()

    def glowing(self) -> list[tuple[tuple[NewBuildings, ...], float]]:
        """The buildings that glow on the map, month by month, the newest first, and how
        strongly, from 0 to 1."""
        return [(note.built, min(1.0, note.left / FADES_OVER)) for note in self.notes if note.built]

    def dismiss(self, note: Note) -> None:
        """Takes one card away, and closes its window."""
        self.notes.remove(note)
        if note.summary is self.open:
            self.open = None

    def clear(self) -> None:
        """Takes every card away, those only counted as older too, and closes the open window."""
        self.notes.clear()
        self.open = None

    def station_moved(self, old: Cell, new: Cell) -> None:
        """Keeps the months of a station that moved its own, by its name."""
        for note in self.notes:
            if not isinstance(note.summary, MonthSummary):
                continue
            moved = replace(
                note.summary,
                stations=tuple(
                    replace(station, station=new) if station.station == old else station
                    for station in note.summary.stations
                ),
            )
            if note.summary is self.open:
                self.open = moved
            note.summary = moved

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
        foot: float = math.inf,
    ) -> None:
        """The cards over the map between these corners, in a column ending above `foot`."""
        if self.notes:
            self._draw_clear(top_left, bottom_right)
            self._draw_cards(top_left, bottom_right, name_of, foot)
        if self.open is not None:
            self._draw_window(look_at, name_of)

    def _draw_clear(self, top_left: Vec2, bottom_right: Vec2) -> None:
        """The button over the cards, in a window just as big, so the map beside it stays open to
        clicks."""
        imgui.set_next_window_pos(
            (bottom_right[0] - 12, top_left[1] + CLEAR_TOP), imgui.Cond_.always.value, (1.0, 0.0)
        )
        imgui.push_style_var(imgui.StyleVar_.window_padding.value, imgui.ImVec2(0, 0))
        imgui.begin("##clear summaries", flags=CARDS_FLAGS)
        with kit.wood_buttons():
            if kit.pressed(imgui.button(f"{fa.ICON_FA_TIMES}  Clear all", (0.0, CLEAR_HEIGHT))):
                self.clear()
        imgui.end()
        imgui.pop_style_var()

    def _shown(self, room: float, name_of: Callable[[Cell], str]) -> list[Note]:
        """The newest cards, as many as there is room for and one at least."""
        shown: list[Note] = []
        room -= OLDER_HEIGHT + FOOT_GAP
        for note in self.notes[:MOST_CARDS]:
            if isinstance(note.summary, MonthSummary) and note.rows is None:
                note.rows = card_rows(note.summary, name_of)
            room -= _card_height(note.rows)
            if shown and room < 0:
                break
            shown.append(note)
            room -= CARD_GAP
        return shown

    def _draw_cards(
        self, top_left: Vec2, bottom_right: Vec2, name_of: Callable[[Cell], str], foot: float
    ) -> None:
        top = top_left[1] + CARDS_TOP
        shown = self._shown(foot - top, name_of)
        imgui.set_next_window_pos((bottom_right[0] - 12, top), imgui.Cond_.always.value, (1.0, 0.0))
        imgui.push_style_var(imgui.StyleVar_.item_spacing.value, imgui.ImVec2(0, CARD_GAP))
        imgui.push_style_var(imgui.StyleVar_.window_padding.value, imgui.ImVec2(0, 0))
        imgui.begin("##summaries", flags=CARDS_FLAGS)
        # The cards' tooltips keep a margin of their own.
        imgui.pop_style_var()
        older = len(self.notes) - len(shown)
        for index, note in enumerate(shown):
            self._draw_card(index, note)
        if older:
            _draw_older(older)
        imgui.end()
        imgui.pop_style_var()

    def _draw_card(self, index: int, note: Note) -> None:
        summary = note.summary
        low = imgui.get_cursor_screen_pos()
        size = (CARD_SIZE[0], _card_height(note.rows))
        high = imgui.ImVec2(low.x + size[0], low.y + size[1])
        draw_list = imgui.get_window_draw_list()
        kit.wood_rect(draw_list, low, high, CARD_ROUNDING, fill=True)
        # The cross comes before the card, so a click on it never reaches the card under it.
        imgui.set_cursor_screen_pos((high.x - CROSS_ROOM, low.y))
        dismissed = kit.pressed(
            kit.round_button(
                fa.ICON_FA_TIMES,
                f"##dismiss{index}",
                "Take this card away",
                CROSS,
                room=CROSS_ROOM,
                letter=2 / 3,
            )
        )
        crossing = imgui.is_item_hovered()
        imgui.set_cursor_screen_pos(low)
        clicked = imgui.invisible_button(f"card{index}", size)
        dismissed |= imgui.is_item_clicked(imgui.MouseButton_.right.value)
        hovered = imgui.is_item_hovered() and not crossing
        picked = summary is self.open
        beside = high.x - (CROSS_ROOM + CROSS) / 2 - CROSS_GAP
        if hovered or picked:
            draw_list.add_rect(low, high, rgba_u32(BRONZE_LIGHT), CARD_ROUNDING, thickness=2.0)
        if not note.seen:
            draw_list.add_rect_filled(
                (low.x + 5, low.y + 9), (low.x + 8, high.y - 9), rgba_u32(BONE), 2.0
            )
        fresh = BRONZE_LIGHT if not note.seen else BONE
        if note.rows:
            self._draw_rows(draw_list, low, high, summary.date, note.rows, fresh, beside)
        elif isinstance(summary, Headline):
            draw_list.add_text(
                (low.x + 16, low.y + 7),
                rgba_u32(fresh),
                f"{fa.ICON_FA_NEWSPAPER}  {summary.date}",
            )
            draw_list.add_text(
                (low.x + 16, low.y + 27),
                rgba_u32(BONE_DIM),
                kit.shortened(summary.title, CARD_SIZE[0] - 25),
            )
        if hovered:
            imgui.set_tooltip("Click to see what changed; right click to dismiss")
        if clicked:
            note.seen = True
            self.open = None if picked else summary
        if dismissed:
            self.dismiss(note)

    def _draw_rows(
        self,
        draw_list: imgui.ImDrawList,
        low: imgui.ImVec2,
        high: imgui.ImVec2,
        date: str,
        rows: list[Row],
        fresh: Rgba,
        beside: float,
    ) -> None:
        """A month's stations, each with the building that changed there, and its date under the
        first, the line beside the cross ending by `beside`."""
        x, y = low.x + 12, low.y + 7
        text_x = x + TILE[0] + 7
        room = high.x - 9 - text_x
        for row in rows[:MOST_ROWS]:
            self._draw_picture(draw_list, (x, y), TILE, row.kind, row.gone)
            name_room = beside - text_x if row is rows[0] else room
            with bold():
                draw_list.add_text(
                    (text_x, y), rgba_u32(fresh), kit.shortened(row.station, name_room)
                )
            draw_list.add_text((text_x, y + 17), rgba_u32(BONE), kit.shortened(row.words, room))
            if row is rows[0]:
                draw_list.add_text((text_x, y + 34), rgba_u32(BONE_DIM), date)
            y += ROW_HEIGHT
        if len(rows) > MOST_ROWS:
            rest = f"and near {len(rows) - MOST_ROWS} more"
            draw_list.add_text((x + 2, high.y - 22), rgba_u32(BONE_DIM), rest)

    def _draw_picture(
        self, draw_list: imgui.ImDrawList, low: Vec2, size: Vec2, kind: BuildingKind, gone: bool
    ) -> None:
        """A building on a tile framed in the colour of its rarity, faint if it was pulled
        down."""
        high = (low[0] + size[0], low[1] + size[1])
        draw_list.add_rect_filled(low, high, rgba_u32(BEIGE), TILE_ROUNDING)
        texture, (wide, tall) = self.pictures.get(kind, (size[0] - 6, size[1] - 5))
        left, foot = low[0] + (size[0] - wide) / 2, high[1] - 3
        tint = rgba_u32((1.0, 1.0, 1.0, GONE_SOLID if gone else 1.0))
        draw_list.add_image(
            texture, (left, foot - tall), (left + wide, foot), (0.0, 0.0), (1.0, 1.0), tint
        )
        red, green, blue, _ = page_colour(rarity_rgba(RARITY[kind]))
        for out, share, thick in FRAME:
            draw_list.add_rect(
                (low[0] - out, low[1] - out),
                (high[0] + out, high[1] + out),
                rgba_u32((red, green, blue, share * (GONE_SOLID if gone else 1.0))),
                TILE_ROUNDING + out,
                thickness=thick,
            )

    def _draw_change(self, kind: BuildingKind, count: int, count_width: float) -> None:
        """A line of the window: the building, how many more or fewer of it stand, ending where
        every other line's count does, and its name."""
        low = imgui.get_cursor_screen_pos()
        self._draw_picture(
            imgui.get_window_draw_list(), (low.x, low.y), WINDOW_TILE, kind, count < 0
        )
        line = low.y + (WINDOW_TILE[1] - imgui.get_text_line_height()) / 2
        text = f"{count:+d}"
        ends = low.x + WINDOW_TILE[0] + WINDOW_GAP + count_width
        imgui.set_cursor_screen_pos((ends - imgui.calc_text_size(text).x, line))
        colored(GROWN if count > 0 else GONE, text)
        imgui.set_cursor_screen_pos((ends + WINDOW_GAP, line))
        imgui.text(kind.value)
        imgui.set_cursor_screen_pos(low)
        imgui.dummy(WINDOW_TILE)

    def _draw_window(self, look_at: Callable[[Cell], None], name_of: Callable[[Cell], str]) -> None:
        summary = self.open
        assert summary is not None
        display = imgui.get_io().display_size
        imgui.set_next_window_pos(
            (display.x - CARDS_WIDTH - 12, SIDE_WINDOW_TOP), imgui.Cond_.appearing.value, (1.0, 0.0)
        )
        imgui.set_next_window_size_constraints((WINDOW_WIDTH, 0), (WINDOW_WIDTH, 1e6))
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
            count_width = max(
                imgui.calc_text_size(f"{count:+d}").x
                for station in summary.stations
                for count in station.changes.values()
            )
            for station in summary.stations:
                imgui.push_id(str(station.station))
                imgui.separator()
                imgui.align_text_to_frame_padding()
                imgui.text(name_of(station.station))
                imgui.same_line()
                look_at_button(station.station, look_at)
                for kind, count in sorted(station.changes.items(), key=lambda kc: -kc[1]):
                    self._draw_change(kind, count, count_width)
                imgui.pop_id()
        kit.end_window()
        if not still_open:
            self.open = None


def _draw_older(count: int) -> None:
    """How many older cards there was no room for, on a small plate under the others."""
    text = f"{count} older"
    wide, tall = imgui.calc_text_size(text)
    low = imgui.get_cursor_screen_pos()
    high = (low.x + wide + 2 * OLDER_PADDING, low.y + OLDER_HEIGHT)
    draw_list = imgui.get_window_draw_list()
    kit.wood_rect(draw_list, low, high, CARD_ROUNDING, fill=True)
    at = (low.x + OLDER_PADDING, low.y + (OLDER_HEIGHT - tall) / 2)
    draw_list.add_text(at, rgba_u32(BONE_DIM), text)
    imgui.dummy((high[0] - low.x, OLDER_HEIGHT))


def _card_height(rows: list[Row] | None) -> float:
    if not rows:
        return CARD_SIZE[1]
    rest = REST_HEIGHT if len(rows) > MOST_ROWS else 0.0
    return 8 + ROW_HEIGHT * min(len(rows), MOST_ROWS) + rest


def _draw_headline(headline: Headline) -> None:
    imgui.push_text_wrap_pos(0.0)
    imgui.text(headline.story)
    imgui.pop_text_wrap_pos()
    if headline.changes:
        imgui.separator()
    for line in headline.changes:
        kit.bullet(line)
