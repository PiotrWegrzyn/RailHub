from railroads.sim.demand import StationDemand
from railroads.sim.goods import Good, Need
from railroads.sim.station_goods import StationGoods
from railroads.ui.station_stock import goods_rows
from railroads.ui.station_window import DEMAND, STOCKPILE, SUPPLY, sort_goods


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


def test_goods_sort_by_what_is_still_wanted_the_most_first_then_by_a_columns_head() -> None:
    goods = StationGoods(stockpile={Good.CLAY: 30.0})
    demand = StationDemand(
        capacity={Need.FOOD: 50.0, Need.HEATING: 10.0, Need.GOODS: 60.0},
        used={Need.GOODS: 55.0},
    )
    rows = goods_rows(goods, demand, {Good.WHEAT: (8.0, 20.0)})

    wanted = [row.key for row in sort_goods(rows, DEMAND, descending=True)]
    held = next(row.key for row in sort_goods(rows, STOCKPILE, descending=True))
    made = next(row.key for row in sort_goods(rows, SUPPLY, descending=True))

    assert wanted[:3] == [Need.FOOD, Need.HEATING, Need.GOODS]
    assert (held, made) == (Need.CLAY, Need.WHEAT)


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


def test_the_stockpile_sorts_by_how_much_of_its_room_each_good_fills() -> None:
    goods = StationGoods(stockpile={Good.COAL: 30.0, Good.WOOL: 20.0})
    rows = goods_rows(goods, StationDemand(), {})

    fullest = [row.key for row in sort_goods(rows, STOCKPILE, descending=True)]

    assert fullest[0] == max(rows, key=lambda row: row.held / row.limit).key
