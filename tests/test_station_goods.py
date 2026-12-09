from railroads.sim.goods import Good
from railroads.sim.station_goods import LEVEL_CARS, StationGoods


def test_a_station_shows_one_stockpile_of_what_it_gathered_and_what_trains_brought() -> None:
    goods = StationGoods()
    goods.stockpile.update({Good.WHEAT: 30.0, Good.PASSENGERS: 12.0})
    goods.bring(Good.WHEAT, {(1, 1): 20.0})
    goods.bring(Good.COAL, {(1, 1): 5.0})

    shown = goods.freight(), goods.waiting()

    assert shown == ({Good.WHEAT: 50.0, Good.COAL: 5.0}, {Good.PASSENGERS: 12.0})


def test_storage_upgrades_add_two_cars_then_a_car_more_every_three() -> None:
    goods = StationGoods(storage=7)

    added = goods.cars - LEVEL_CARS

    assert added == 2 + 2 + 2 + 3 + 3 + 3 + 4
    assert goods.next_storage == 4


def test_what_came_is_averaged_over_the_months_asked_for_back_from_any_month() -> None:
    goods = StationGoods()
    for came in (30.0, 60.0, 90.0):
        goods.count_month({Good.COAL: came})

    came = goods.came(3), goods.came(1), goods.came(1, ago=1)

    assert came == ({Good.COAL: 60.0}, {Good.COAL: 90.0}, {Good.COAL: 60.0})
