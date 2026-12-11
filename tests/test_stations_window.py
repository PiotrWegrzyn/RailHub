from collections.abc import Iterator

import pytest
from imgui_bundle import imgui  # noqa: TID251
from screens import gui_context

from builders import flat_map
from railroads.sim.constructions import Constructions
from railroads.sim.game import Game
from railroads.sim.goods import Good
from railroads.sim.railway import Railway
from railroads.sim.station_goods import StationGoods
from railroads.ui import station_stock, stations_window
from railroads.ui.station_stock import GoodsRow
from railroads.ui.stations_window import (
    GOOD_GAP,
    ROOM,
    StationRow,
    StationsWindow,
    counted,
    fitting_on_a_line,
    places,
    sort_stations,
)


@pytest.fixture
def gui() -> Iterator[None]:
    with gui_context():
        yield


def many_stations() -> Railway:
    game = Game(Constructions(flat_map(rows=30, cols=30)))
    game.finances.cash = 1e9
    for row in range(2, 28, 3):
        for col in range(2, 28, 4):
            game.build_station((row, col))
    return game.railway


def draw_frames(window: StationsWindow, railway: Railway, frames: int) -> None:
    for _ in range(frames):
        imgui.get_io().delta_time = 1 / 60
        imgui.new_frame()
        window.draw(railway, lambda _: None, lambda _: None)
        imgui.render()


def test_rows_of_stations_out_of_sight_are_not_drawn(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    railway = many_stations()
    window = StationsWindow(open=True)
    draw_frames(window, railway, 3)
    drawn: list[object] = []
    row = StationsWindow._draw_row
    monkeypatch.setattr(
        StationsWindow, "_draw_row", staticmethod(lambda *args: drawn.append(1) or row(*args))
    )

    draw_frames(window, railway, 1)

    assert 0 < len(drawn) < len(railway.stations())


def test_goods_are_counted_in_whole_units_the_most_first_leaving_out_crumbs() -> None:
    goods = {Good.COAL: 12.4, Good.POTATOES: 107.6, Good.LOGS: 0.3}

    shown = counted(goods)

    assert shown == [(Good.POTATOES, 108), (Good.COAL, 12)]


def test_goods_that_fit_stay_on_one_line() -> None:
    widths = [30.0, 30.0]

    placed = places(widths, 100.0)

    assert placed == [(0.0, 0), (30.0 + GOOD_GAP, 0)]


def test_a_good_that_would_run_past_the_edge_begins_a_new_line() -> None:
    widths = [40.0, 40.0, 40.0]

    placed = places(widths, 100.0)

    assert placed == [(0.0, 0), (40.0 + GOOD_GAP, 0), (0.0, 1)]


def test_a_good_wider_than_the_column_still_shows_on_its_own_line() -> None:
    widths = [150.0, 150.0]

    placed = places(widths, 100.0)

    assert placed == [(0.0, 0), (0.0, 1)]


def test_a_station_shows_its_freight_the_fullest_first_and_then_who_waits_there(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    railway = many_stations()
    station = railway.stations()[0]
    goods = railway.station_goods(station)
    goods.stockpile.update(
        {Good.COAL: goods.limit(Good.COAL), Good.POTATOES: 1.0, Good.PASSENGERS: 12.0}
    )
    drawn: list[str] = []
    for module in (station_stock, stations_window):
        monkeypatch.setattr(
            module, "draw_good_icon", lambda _list, good, *_: drawn.append(good.value)
        )
    window = StationsWindow(open=True)

    draw_frames(window, railway, 1)

    assert drawn == [Good.COAL.value, Good.POTATOES.value, Good.PASSENGERS.value]


def test_goods_that_dont_fit_on_a_line_leave_room_for_how_many_more_there_are() -> None:
    widths = [30.0] * 5

    every, some = fitting_on_a_line(widths, 200.0), fitting_on_a_line(widths, 120.0)

    assert (every, some) == (5, 2)


def test_a_stations_freight_leaves_out_travellers_and_comes_the_fullest_first() -> None:
    row = StationRow(
        (0, 0),
        "Ashby",
        1,
        (
            GoodsRow(Good.COAL, held=10.0, limit=100.0, car=5.0),
            GoodsRow(Good.WHEAT, held=90.0, limit=100.0, car=5.0),
            GoodsRow(Good.PASSENGERS, held=99.0, limit=100.0, car=5.0),
        ),
    )

    stocked = [good.key for good in row.stocked]

    assert stocked == [Good.WHEAT, Good.COAL]


def test_stations_sort_by_how_many_cars_of_each_good_they_have_room_for() -> None:
    small = StationRow((0, 0), "Ashby", 1, (), cars=StationGoods(level=1).cars)
    big = StationRow((0, 1), "Barton", 3, (), cars=StationGoods(level=3, storage=2).cars)

    shown = sort_stations([small, big], ROOM, descending=True)

    assert [row.name for row in shown] == ["Barton", "Ashby"]


def test_a_stations_row_is_worked_out_again_once_its_goods_or_the_filters_change() -> None:
    railway = many_stations()
    window = StationsWindow()
    stations = railway.stations()
    before = window._rows(railway, stations)

    kept = window._rows(railway, stations)
    railway.station_goods(stations[0]).stockpile[Good.COAL] = 30.0
    stocked = window._rows(railway, stations)
    window.filter.in_stock = True
    filtered = window._rows(railway, stations)

    assert all(old is new for old, new in zip(before, kept, strict=True))
    assert [flow.key for flow in stocked[0].stock] == [Good.COAL]
    assert all(old is new for old, new in zip(before[1:], stocked[1:], strict=True))
    assert [row.station for row in filtered] == [stations[0]]
