import math
from collections.abc import Iterator

import pytest
from imgui_bundle import imgui
from screens import FakeTexture, gui_context

from railroads.sim.constructions import BuildingKind
from railroads.sim.grids import Cell
from railroads.sim.happenings import Headline
from railroads.sim.ports import Tier
from railroads.sim.summaries import MonthSummary, NewBuildings, StationSummary
from railroads.ui import building_pictures
from railroads.ui.building_pictures import building_thumb
from railroads.ui.summaries_panel import (
    CARD_GAP,
    CARD_SIZE,
    CARDS_TOP,
    CLEAR_HEIGHT,
    CLEAR_TOP,
    FADES_OVER,
    GLOWS_FOR,
    MOST_CARDS,
    TILE,
    Row,
    SummariesPanel,
    card_rows,
)
from railroads.ui.theme import rarity_rgba

NAMES = {(10, 10): "Kutno", (10, 14): "Konin", (3, 3): "Turek"}


def near(station: Cell, changes: dict[BuildingKind, int], cell: Cell = (10, 12)) -> StationSummary:
    return StationSummary(station, changes, (cell,))


def test_a_month_has_a_row_for_each_station_with_what_was_built_there() -> None:
    summary = MonthSummary(
        "March 1850",
        (near((10, 10), {BuildingKind.HOUSE: 2}), near((3, 3), {BuildingKind.BAKERY: 1}, (3, 4))),
    )

    rows = card_rows(summary, NAMES.__getitem__)

    assert rows == [
        Row("Kutno", BuildingKind.HOUSE, False, "House x2"),
        Row("Turek", BuildingKind.BAKERY, False, "Bakery"),
    ]


def test_stations_that_saw_the_same_building_go_up_share_a_row() -> None:
    changes = {BuildingKind.HOUSE: 1}
    summary = MonthSummary("March 1850", (near((10, 10), changes), near((10, 14), changes)))

    rows = card_rows(summary, NAMES.__getitem__)

    assert [row.station for row in rows] == ["Kutno, Konin"]


def test_a_row_pictures_what_was_built_before_what_was_pulled_down() -> None:
    changes = {BuildingKind.HOUSE: -5, BuildingKind.TENEMENT: 1}
    summary = MonthSummary("March 1850", (near((10, 10), changes),))

    (row,) = card_rows(summary, NAMES.__getitem__)

    assert row == Row("Kutno", BuildingKind.TENEMENT, False, "Tenement +1")


def test_a_row_says_so_when_buildings_were_only_pulled_down() -> None:
    summary = MonthSummary("March 1850", (near((10, 10), {BuildingKind.HOUSE: -2}),))

    (row,) = card_rows(summary, NAMES.__getitem__)

    assert row == Row("Kutno", BuildingKind.HOUSE, True, "House x2 gone")


def test_months_follow_a_station_that_moves() -> None:
    panel = SummariesPanel()
    changes = {BuildingKind.HOUSE: 1}
    panel.add(MonthSummary("March 1850", (near((10, 10), changes), near((3, 3), changes))))
    panel.open = panel.notes[0].summary

    panel.station_moved((10, 10), (11, 10))

    summary = panel.notes[0].summary
    assert isinstance(summary, MonthSummary)
    assert [station.station for station in summary.stations] == [(11, 10), (3, 3)]
    assert panel.open is summary


def test_a_buildings_picture_fills_its_box_one_way_and_fits_it_the_other() -> None:
    pixels, _ = building_thumb(BuildingKind.HOUSE, (60.0, 40.0), 2)

    tall, wide, _ = pixels.shape
    assert tall <= 80
    assert wide <= 120
    assert tall == 80 or wide == 120
    assert (pixels[..., 3] > 200).any()


SCREEN = (1280.0, 800.0)
RIGHT = SCREEN[0] - 12


@pytest.fixture
def context() -> Iterator[None]:
    with gui_context(SCREEN):
        yield


def panel_of_news(count: int) -> SummariesPanel:
    panel = SummariesPanel()
    for number in range(count):
        panel.add(Headline(f"May {1850 + number}", f"News {number}", "It happened."))
    return panel


def draw(panel: SummariesPanel, foot: float = math.inf) -> None:
    imgui.new_frame()
    panel.draw((0.0, 0.0), SCREEN, lambda _: None, NAMES.__getitem__, foot)
    imgui.render()


def click(panel: SummariesPanel, x: float, y: float, foot: float = math.inf) -> None:
    io = imgui.get_io()
    for down in (False, False, True, True, False, False):
        io.add_mouse_pos_event(x, y)
        io.add_mouse_button_event(0, down)
        draw(panel, foot)


def test_the_cross_takes_only_its_card_away_and_opens_nothing(context: None) -> None:
    panel = panel_of_news(3)

    click(panel, RIGHT - 14, CARDS_TOP + 14)

    assert [note.summary.date for note in panel.notes] == ["May 1851", "May 1850"]
    assert panel.open is None


def test_a_card_clicked_beside_its_cross_still_opens(context: None) -> None:
    panel = panel_of_news(2)

    click(panel, RIGHT - 150, CARDS_TOP + CARD_SIZE[1] / 2)

    assert len(panel.notes) == 2
    assert panel.open is panel.notes[0].summary


@pytest.mark.parametrize(("room", "opens"), [(4, True), (3, False)])
def test_the_cards_end_above_the_buttons_in_the_corner(
    context: None, room: int, opens: bool
) -> None:
    panel = panel_of_news(4)
    step = CARD_SIZE[1] + CARD_GAP
    middle_of_the_third = CARDS_TOP + 2 * step + CARD_SIZE[1] / 2

    click(panel, RIGHT - 150, middle_of_the_third, CARDS_TOP + room * step)

    assert (panel.open is panel.notes[2].summary) == opens


def test_the_newest_card_shows_even_where_the_corner_leaves_no_room(context: None) -> None:
    panel = panel_of_news(2)

    click(panel, RIGHT - 150, CARDS_TOP + CARD_SIZE[1] / 2, foot=CARDS_TOP)

    assert panel.open is panel.notes[0].summary


def test_the_button_over_the_cards_takes_the_older_ones_away_too(context: None) -> None:
    panel = panel_of_news(MOST_CARDS + 4)
    panel.open = panel.notes[1].summary

    click(panel, RIGHT - 30, CLEAR_TOP + CLEAR_HEIGHT / 2)

    assert panel.notes == []
    assert panel.open is None


def test_a_months_window_pictures_every_kind_that_changed(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    made: list[object] = []
    monkeypatch.setattr(
        building_pictures, "blown_up_texture", lambda *_: made.append(1) or FakeTexture()
    )
    panel = SummariesPanel()
    changes = {BuildingKind.HOUSE: -15, BuildingKind.TENEMENT: 3, BuildingKind.BAKERY: 1}
    panel.add(MonthSummary("March 1850", (near((10, 10), changes),)))
    draw(panel)
    on_the_card = len(made)

    panel.open = panel.notes[0].summary
    for _ in range(3):
        draw(panel)

    assert len(made) - on_the_card == len(changes)


def month_with_a_house() -> tuple[MonthSummary, tuple[NewBuildings, ...]]:
    summary = MonthSummary("March 1850", (near((10, 10), {BuildingKind.HOUSE: 1}),))
    return summary, (NewBuildings((10, 12), BuildingKind.HOUSE, 1),)


def test_new_buildings_glow_until_their_time_is_over_fading_at_the_end() -> None:
    panel = SummariesPanel()
    summary, built = month_with_a_house()
    panel.add(summary, built)

    at_first = panel.glowing()
    panel.time_passed(GLOWS_FOR - FADES_OVER / 2)
    near_the_end = panel.glowing()
    panel.time_passed(FADES_OVER)

    assert at_first == [(built, 1.0)]
    assert near_the_end == [(built, 0.5)]
    assert panel.glowing() == []


def test_taking_a_card_away_puts_its_buildings_out() -> None:
    panel = SummariesPanel()
    panel.add(*month_with_a_house())

    panel.dismiss(panel.notes[0])

    assert panel.glowing() == []


class Frames:
    """A draw list keeping only the colours of the rectangles drawn, as RGBA from 0 to 1."""

    def __init__(self) -> None:
        self.colours: list[imgui.ImVec4] = []

    def add_rect(self, low: object, high: object, colour: int, *_: object, **__: object) -> None:
        self.colours.append(imgui.color_convert_u32_to_float4(colour))

    def add_rect_filled(self, *_: object) -> None: ...

    def add_image(self, *_: object) -> None: ...


@pytest.mark.parametrize("gone", [False, True])
def test_a_picture_is_framed_in_the_colour_of_its_buildings_rarity_fainter_when_gone(
    context: None, monkeypatch: pytest.MonkeyPatch, gone: bool
) -> None:
    monkeypatch.setattr(building_pictures, "blown_up_texture", lambda *_: FakeTexture())
    frames = Frames()

    SummariesPanel()._draw_picture(frames, (0.0, 0.0), TILE, BuildingKind.RAILWAY_WORKS, gone)

    strongest = max(frames.colours, key=lambda colour: colour.w)
    drawn = (strongest.x, strongest.y, strongest.z)
    assert drawn == pytest.approx(rarity_rgba(Tier.EPIC)[:3], abs=0.01)
    assert (strongest.w < 1.0) == gone
