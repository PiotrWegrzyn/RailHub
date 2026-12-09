from railroads.sim.goods import Good, Need
from railroads.ui.station_stock import (
    OTHERS,
    GoodsFilter,
    GoodsRow,
    car_text,
    category_of,
    full_cars,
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


def test_what_a_car_carries_is_written_short_enough_for_a_small_wagon() -> None:
    written = [car_text(car) for car in (1234.4, 12.4, 2.0, 0.5)]

    assert written == ["1,234", "12", "2", "0.5"]
