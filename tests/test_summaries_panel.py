from railroads.sim.constructions import BuildingKind
from railroads.sim.grids import Cell
from railroads.sim.summaries import MonthSummary, StationSummary
from railroads.ui.building_pictures import building_thumb
from railroads.ui.summaries_panel import Row, SummariesPanel, card_rows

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
