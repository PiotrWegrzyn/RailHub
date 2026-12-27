import pytest
from imgui_bundle import imgui  # noqa: TID251
from screens import FakeTexture, gui_context

from railroads.sim.demand import StationDemand
from railroads.sim.goods import Good, Need, freight_of
from railroads.sim.station_goods import Moved, StationGoods
from railroads.ui import glyphs, station_stock
from railroads.ui.station_traffic import Went, draw_traffic, stacked, traffic_of


def station(month: Moved, **came: float) -> StationGoods:
    goods = StationGoods(moving=month)
    goods.count_month({Good(name): amount for name, amount in came.items()})
    return goods


def test_of_what_trains_unload_the_station_keeps_what_the_buildings_dont_take_at_once() -> None:
    month = Moved(
        unloaded={Good.WHEAT: 100.0},
        at_once={(Need.FOOD, Good.WHEAT): 50.0, (Need.WHEAT, Good.WHEAT): 10.0},
        handed={(Need.FOOD, Good.WHEAT): 5.0},
    )

    (wheat,) = traffic_of(station(month), StationDemand(), {})

    assert wheat.at_once == Went(60.0, 60.0)
    assert wheat.stored == Went(40.0, 40.0)
    assert wheat.handed == Went(5.0, 5.0)


def test_a_good_names_the_needs_it_met_with_how_much_went_to_each_the_most_first() -> None:
    month = Moved(
        unloaded={Good.WHEAT: 30.0},
        at_once={(Need.FOOD, Good.WHEAT): 8.0, (Need.WHEAT, Good.WHEAT): 20.0},
        handed={(Need.FOOD, Good.WHEAT): 2.0},
    )

    (wheat,) = traffic_of(station(month), StationDemand(), {})

    assert [(need.key, took.last) for need, took in wheat.needs] == [
        (Need.WHEAT, 20.0),
        (Need.FOOD, 10.0),
    ]


def test_passengers_nobody_wants_never_join_those_waiting_for_a_train() -> None:
    month = Moved(
        unloaded={Good.PASSENGERS: 30.0},
        loaded={Good.PASSENGERS: 12.0},
        at_once={(Need.PASSENGERS, Good.PASSENGERS): 20.0},
    )

    (passengers,) = traffic_of(station(month, passengers=15.0), StationDemand(), {})

    assert not passengers.stored.shown
    assert (passengers.unloaded.last, passengers.at_once.last) == (30.0, 20.0)
    assert (passengers.came.last, passengers.loaded.last) == (15.0, 12.0)


def test_goods_that_neither_came_nor_left_are_not_shown() -> None:
    goods = station(Moved(loaded={Good.COAL: 10.0}), wheat=0.1)
    goods.stockpile[Good.SAND] = 50.0

    shown = [traffic.good for traffic in traffic_of(goods, StationDemand(), {})]

    assert shown == [Good.COAL]


def test_goods_come_by_how_many_full_cars_of_them_went() -> None:
    goods = StationGoods()
    cars = {Good.GOLD: 3.0, Good.COAL: 1.0, Good.WHEAT: 2.0}
    goods.moving = Moved(loaded={good: n * goods.car(good) for good, n in cars.items()})
    goods.count_month({})

    shown = [traffic.good for traffic in traffic_of(goods, StationDemand(), {})]

    assert shown == [Good.GOLD, Good.WHEAT, Good.COAL]


def test_each_panel_goes_under_the_shortest_column_so_far() -> None:
    heights = [100.0, 50.0, 50.0, 50.0]

    columns = [column for column, _ in stacked(heights, 2)]

    assert columns == [0, 1, 1, 0]


@pytest.mark.parametrize("width", [480.0, 1200.0])
def test_every_way_a_good_can_go_is_drawn(monkeypatch: pytest.MonkeyPatch, width: float) -> None:
    drawn: list[str] = []
    monkeypatch.setattr(
        station_stock, "draw_badged_icon", lambda _list, good, *_: drawn.append(good.value)
    )
    monkeypatch.setattr(glyphs, "_texture", lambda *_: FakeTexture())
    month = Moved(
        unloaded={Good.WHEAT: 160.0, Good.PASSENGERS: 30.0},
        loaded={Good.WHEAT: 20.0, Good.PASSENGERS: 12.0},
        at_once={(Need.FOOD, Good.WHEAT): 70.0, (Need.PASSENGERS, Good.PASSENGERS): 20.0},
        handed={(Need.WHEAT, Good.WHEAT): 20.0},
    )
    goods = station(month, wheat=40.0, passengers=15.0)
    goods.stockpile[Good.WHEAT] = 90.0

    with gui_context((width, 800.0)):
        for _ in range(2):
            drawn.clear()
            imgui.get_io().delta_time = 1 / 60
            imgui.new_frame()
            imgui.set_next_window_pos((0.0, 0.0))
            imgui.set_next_window_size((width, 800.0))
            imgui.begin("station")
            draw_traffic(goods, StationDemand(), {Good.WHEAT: (40.0, 80.0)}, freight_of)
            imgui.end()
            imgui.render()

    assert sorted(drawn) == ["food", *["passengers"] * 3, *["wheat"] * 3]
