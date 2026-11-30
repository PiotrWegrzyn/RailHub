from railroads.sim.demand import StationDemand
from railroads.sim.goods import Good, Need
from railroads.sim.station_goods import StationGoods
from railroads.ui.station_window import GATHERS, HERE, SHORT, goods_rows, sort_goods


def test_a_good_the_station_holds_and_the_need_of_its_name_share_one_row() -> None:
    goods = StationGoods(stockpile={Good.LIMESTONE: 12.0})
    demand = StationDemand(capacity={Need.LIMESTONE: 40.0})

    rows = goods_rows(goods, demand, {Good.LIMESTONE: 5.0})

    assert len(rows) == 1
    assert (rows[0].key, rows[0].here, rows[0].gathered, rows[0].wanted) == (
        Need.LIMESTONE,
        12.0,
        5.0,
        40.0,
    )


def test_goods_sort_by_what_is_still_short_the_most_first_then_by_a_columns_head() -> None:
    goods = StationGoods(stockpile={Good.CLAY: 30.0})
    demand = StationDemand(capacity={Need.FOOD: 50.0, Need.HEATING: 10.0})
    rows = goods_rows(goods, demand, {Good.WHEAT: 8.0})

    short = [row.key for row in sort_goods(rows, SHORT, descending=True)]
    held = next(row.key for row in sort_goods(rows, HERE, descending=True))
    gathered = next(row.key for row in sort_goods(rows, GATHERS, descending=True))

    assert short[:2] == [Need.FOOD, Need.HEATING]
    assert (held, gathered) == (Need.CLAY, Need.WHEAT)
