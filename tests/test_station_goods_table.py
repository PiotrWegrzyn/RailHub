from railroads.sim.demand import StationDemand
from railroads.sim.goods import Good, Need
from railroads.sim.station_goods import StationGoods
from railroads.ui.station_stock import goods_rows


def test_a_good_the_station_holds_and_the_need_of_its_name_share_one_row() -> None:
    goods = StationGoods(stockpile={Good.LIMESTONE: 12.0})
    demand = StationDemand(capacity={Need.LIMESTONE: 40.0}, used={Need.LIMESTONE: 15.0})

    rows = goods_rows(goods, demand, {})

    assert len(rows) == 1
    assert (rows[0].key, rows[0].held, rows[0].limit, rows[0].met, rows[0].wanted) == (
        Need.LIMESTONE,
        12.0,
        goods.limit(Good.LIMESTONE),
        15.0,
        40.0,
    )


def test_passengers_waiting_fill_their_bar_up_to_their_coaches_worth() -> None:
    goods = StationGoods(stockpile={Good.PASSENGERS: 30.0})

    rows = goods_rows(goods, StationDemand(), {})

    assert (rows[0].held, rows[0].limit) == (30.0, goods.limit(Good.PASSENGERS))


def test_what_the_buildings_around_made_gets_a_row_with_the_most_they_could_make() -> None:
    goods = StationGoods()

    rows = goods_rows(goods, StationDemand(), {Good.PLANKS: (12.0, 30.0)})

    assert [(row.key, row.made, row.could_make) for row in rows] == [(Need.PLANKS, 12.0, 30.0)]


def test_something_only_left_at_the_station_still_gets_a_row() -> None:
    goods = StationGoods(stockpile={Good.GOLD: 3.0})

    rows = goods_rows(goods, StationDemand(), {})

    assert [(row.key, row.held, row.made, row.wanted) for row in rows] == [
        (Need.GOLD, 3.0, 0.0, 0.0)
    ]
