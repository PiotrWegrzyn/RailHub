from railroads.sim.demand import StationDemand
from railroads.sim.goods import Good, Need
from railroads.sim.station_goods import StationGoods
from railroads.ui.station_stock import (
    OTHERS,
    GoodsFilter,
    GoodsRow,
    category_of,
    demand_flows,
    full_cars,
    short_amount,
    stock_flows,
    supply_flows,
)


def test_a_need_falls_in_the_category_of_the_goods_that_meet_it() -> None:
    categories = category_of(Need.FOOD), category_of(Good.IRON)

    assert categories == ("Food and drink", OTHERS)


def test_a_filter_for_goods_in_stock_leaves_out_what_the_station_does_not_hold() -> None:
    kept = GoodsFilter(in_stock=True)
    rows = [GoodsRow(Good.COAL, held=12.0), GoodsRow(Good.WHEAT, wanted=40.0)]

    shown = [row.key for row in rows if kept.keeps(row)]

    assert shown == [Good.COAL]


def test_a_search_finds_a_need_by_the_goods_that_meet_it() -> None:
    kept = GoodsFilter(search="  Bread ")

    found = kept.keeps(GoodsRow(Need.FOOD, wanted=40.0))

    assert found


def test_a_search_matching_a_stations_name_keeps_all_its_goods() -> None:
    kept = GoodsFilter(search="ash")
    rows = [GoodsRow(Good.COAL, held=12.0), GoodsRow(Good.WHEAT, wanted=40.0)]

    by_name, by_goods = kept.station_rows("Ashby", rows), kept.station_rows("Barton", rows)

    assert (by_name, by_goods) == (rows, None)


def test_a_stations_goods_are_counted_in_full_cars_rounded_down() -> None:
    counts = full_cars(23.0, 8.0), full_cars(0.3 * 3, 0.3), full_cars(5.0, 0.0)

    assert counts == (2, 3, 0)


def test_amounts_are_written_short_enough_for_a_card() -> None:
    written = [short_amount(amount) for amount in (12_400.0, 1_234.0, 1_000.0, 12.4, 0.5)]

    assert written == ["12k", "1.2k", "1k", "12", "0.5"]


def test_what_a_station_holds_comes_the_most_first() -> None:
    goods = StationGoods(stockpile={Good.COAL: 10.0, Good.WHEAT: 40.0})

    held = [flow.key for flow in stock_flows(goods)]

    assert held == [Good.WHEAT, Good.COAL]


def test_supply_counts_what_still_waits_of_this_months_and_the_quarters_average() -> None:
    goods = StationGoods(stockpile={Good.COAL: 25.0})
    for came in (10.0, 20.0, 60.0):
        goods.count_month({Good.COAL: came})

    coal = supply_flows(goods, {Good.COAL: (60.0, 100.0)})[0]

    assert (coal.amount, coal.came, coal.average, coal.most) == (25.0, 60.0, 30.0, 100.0)


def test_demand_fills_by_what_was_met_of_the_most_wanted() -> None:
    demand = StationDemand()
    demand.turn_month({Need.FOOD: 80.0})
    demand.use(Need.FOOD, 60.0)

    food = demand_flows(StationGoods(), demand)[0]

    assert (food.amount, food.share, food.usual) == (20.0, 0.75, 1.0)
