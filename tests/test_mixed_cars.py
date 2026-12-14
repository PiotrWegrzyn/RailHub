import pytest

from builders import joined_stations
from railroads.sim.goods import Good, Mix
from railroads.sim.trains import MEDIUM_CAR, Stop

HERE, THERE = (6, 3), (6, 20)
FIRST_ERA, SECOND_ERA = 1830, 1850


def test_a_car_of_several_goods_comes_with_the_second_era() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    railway.year = FIRST_ERA
    before = railway.can_carry(train, Mix((Good.WHEAT, Good.APPLES)))
    railway.year = SECOND_ERA

    after = railway.can_carry(train, Mix((Good.WHEAT, Good.APPLES)))

    assert (before, after) == (False, True)


@pytest.mark.parametrize(
    ("first", "second"),
    [(Good.WHEAT, Good.APPLES), (Good.COAL, Good.WHEAT)],
    ids=["one tile", "two tiles"],
)
def test_a_good_dropped_on_a_car_lets_it_take_either(first: Good, second: Good) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    stop = Stop(HERE, [first])

    taken = railway.take_too(train, stop, 0, second)

    assert taken
    assert stop.cars == [Mix((first, second))]


@pytest.mark.parametrize(
    ("cargo", "good"),
    [
        (Mix((Good.WHEAT, Good.APPLES, Good.POTATOES)), Good.SUGAR),
        (Good.FISH, Good.PASSENGERS),
        (Good.APPLES, Good.APPLES),
        (Mix((Good.WHEAT, Good.APPLES)), Good.APPLES),
    ],
    ids=[
        "fourth good",
        "passengers",
        "its own good",
        "a good it takes",
    ],
)
def test_a_car_takes_no_more_goods_than_a_car_of_several_may(cargo: Mix | Good, good: Good) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    railway.year = 1880
    stop = Stop(HERE, [cargo])

    taken = railway.take_too(train, stop, 0, good)

    assert not taken
    assert stop.cars == [cargo]


def test_a_car_of_several_goods_takes_the_one_the_station_holds() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    train.stops = [Stop(HERE, [Mix((Good.WHEAT, Good.APPLES))]), Stop(THERE)]
    railway.station_goods(HERE).stockpile[Good.APPLES] = 100.0

    railway.calls.arrive(train, train.stops[0])

    (car,) = train.cars
    assert (car.mix, car.good) == (Mix((Good.WHEAT, Good.APPLES)), Good.APPLES)
    assert car.load == pytest.approx(car.capacity)


def test_a_car_of_several_goods_takes_what_pays_best_at_the_next_stop_as_its_train_comes_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    train.stops = [Stop(HERE, [Mix((Good.WHEAT, Good.APPLES))]), Stop(THERE)]
    train.heading = 0
    railway.station_goods(HERE).stockpile.update({Good.WHEAT: 80.0, Good.APPLES: 30.0})
    monkeypatch.setattr(
        railway,
        "worth_at",
        lambda cell, cargo: [float(cell == THERE and good is Good.APPLES) for good, _ in cargo],
    )

    railway.calls.arrive(train, train.stops[0])

    (car,) = train.cars
    assert car.good == Good.APPLES


def test_a_locked_car_of_several_goods_takes_only_one_the_station_can_fill_it_with() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    mix = Mix((Good.WHEAT, Good.APPLES))
    train.stops = [Stop(HERE, [mix], waits=[True]), Stop(THERE)]
    full = railway.car_capacity(Good.APPLES, train.engine, mix)
    railway.station_goods(HERE).stockpile.update({Good.WHEAT: full + 20.0, Good.APPLES: full})

    railway.run(0.1)

    (car,) = train.cars
    assert (car.good, car.load) == (Good.APPLES, pytest.approx(full))
    assert train.status == "Running"


@pytest.mark.parametrize(
    ("wheat", "coal", "taken"),
    [
        (1.0, 0.9, Good.WHEAT),
        (1.0, 1.0, Good.COAL),
        (0.7, 0.6, Good.WHEAT),
        (0.9, 0.7, Good.COAL),
        (0.6, 0.4, Good.COAL),
    ],
)
def test_a_locked_car_of_several_goods_takes_a_full_store_then_one_nearly_full_then_the_best_paid(
    wheat: float, coal: float, taken: Good, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    train.stops = [Stop(HERE, [Mix((Good.WHEAT, Good.COAL))], waits=[True]), Stop(THERE)]
    goods = railway.station_goods(HERE)
    goods.stockpile[Good.WHEAT] = wheat * goods.limit(Good.WHEAT)
    goods.stockpile[Good.COAL] = coal * goods.limit(Good.COAL)
    monkeypatch.setattr(
        railway, "worth_at", lambda _, cargo: [float(good is Good.COAL) for good, _ in cargo]
    )

    railway.calls.arrive(train, train.stops[0])

    (car,) = train.cars
    assert car.good == taken
    assert car.load == pytest.approx(car.capacity)


def test_a_locked_car_of_several_goods_waits_empty_while_none_can_fill_it() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    train.stops = [Stop(HERE, [Mix((Good.WHEAT, Good.APPLES))], waits=[True]), Stop(THERE)]
    railway.station_goods(HERE).stockpile.update({Good.WHEAT: 5.0, Good.APPLES: 5.0})

    railway.run(0.1)

    (car,) = train.cars
    assert car.load == 0.0
    assert train.status == f"Loading at {railway.name_of(HERE)}"


def test_a_locked_car_waiting_empty_tells_how_near_each_of_its_goods_is_to_filling_it() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    mix = Mix((Good.WHEAT, Good.APPLES))
    train.stops = [Stop(HERE, [mix], waits=[True]), Stop(THERE)]
    wheat, apples = (railway.car_capacity(good, train.engine, mix) for good in mix.goods)
    railway.station_goods(HERE).stockpile.update({Good.WHEAT: wheat / 4, Good.APPLES: apples / 2})
    railway.run(0.1)

    gathering = railway.calls.gathering(train)

    assert gathering == {
        0: [(Good.APPLES, apples / 2, apples), (Good.WHEAT, wheat / 4, wheat)],
    }


def test_a_train_with_a_car_filled_or_not_waited_for_gathers_nothing() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    train.stops = [Stop(HERE, [Mix((Good.WHEAT, Good.APPLES))]), Stop(THERE)]
    railway.run(0.1)

    gathering = railway.calls.gathering(train)

    assert gathering == {}


def test_a_car_of_several_goods_takes_goods_of_any_supply_tiles() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    railway.year = SECOND_ERA

    same = railway.can_carry(train, Mix((Good.WHEAT, Good.APPLES)))
    other = railway.can_carry(train, Mix((Good.COAL, Good.WHEAT)))

    assert (same, other) == (True, True)


def test_a_car_moved_along_its_stop_keeps_its_lock_and_generation() -> None:
    stop = Stop(HERE, [Good.WHEAT, Good.COAL, Good.FISH], waits=[True, False, False])
    stop.generations = [2, 0, 0]

    stop.move_car(0, 2)

    assert stop.cars == [Good.COAL, Good.FISH, Good.WHEAT]
    assert (stop.car_waits(), stop.generations) == ([False, False, True], [0, 0, 2])


def test_goods_in_a_car_kept_at_a_stop_with_no_use_for_them_ride_on() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    mix = Mix((Good.WHEAT, Good.APPLES))
    train.stops = [Stop(HERE, [mix]), Stop(THERE), Stop(HERE)]
    railway.add_car(train, train.stops[1], mix, 0)
    railway.station_goods(HERE).stockpile[Good.APPLES] = 20.0
    railway.calls.arrive(train, train.stops[0])

    railway.calls.arrive(train, train.stops[1])

    (car,) = train.cars
    assert (car.good, car.load) == (Good.APPLES, pytest.approx(20.0))


def test_with_nothing_wanted_ahead_a_car_of_several_goods_takes_what_there_is_most_of() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    train.stops = [Stop(HERE, [Mix((Good.SHOES, Good.POTS))]), Stop(THERE)]
    railway.station_goods(HERE).stockpile.update({Good.SHOES: 5.0, Good.POTS: 40.0})

    railway.calls.arrive(train, train.stops[0])

    (car,) = train.cars
    assert (car.good, car.load) == (Good.POTS, pytest.approx(min(40.0, car.capacity)))


def test_a_car_of_several_goods_carries_processed_food_in_a_medium_car() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    railway.year = 1880
    train.stops = [Stop(HERE, [Mix((Good.BREAD, Good.FISH))]), Stop(THERE)]
    railway.station_goods(HERE).stockpile[Good.BREAD] = 100.0

    railway.calls.arrive(train, train.stops[0])

    (car,) = train.cars
    assert car.good == Good.BREAD
    assert car.capacity == pytest.approx(MEDIUM_CAR)
    assert car.capacity < railway.car_capacity(Good.BREAD, train.engine)


WHEAT_OR_APPLES = Mix((Good.WHEAT, Good.APPLES))


@pytest.mark.parametrize(
    ("waiting", "taken"),
    [
        (Good.WHEAT, [Good.WHEAT, Good.WHEAT]),
        (Good.APPLES, [Good.APPLES, Good.APPLES, Good.APPLES]),
    ],
    ids=["heavy loads in front", "light loads in front"],
)
@pytest.mark.parametrize("locked", [True, False])
def test_a_car_goes_along_only_if_the_engine_pulls_it_full_on_top_of_those_in_front(
    waiting: Good, taken: list[Good], locked: bool
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    cars = [WHEAT_OR_APPLES] * 3
    train.stops = [Stop(HERE, cars, waits=[locked] * 3), Stop(THERE)]
    railway.station_goods(HERE).stockpile[waiting] = 1_000.0

    railway.run(0.1)

    assert train.status == "Running"
    assert [car.good for car in train.cars] == taken
    assert all(car.load == pytest.approx(car.capacity) for car in train.cars)
    assert train.tonnes <= railway.max_pull(train.engine)


def test_a_car_of_several_goods_takes_only_one_light_enough_for_what_the_engine_has_left() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    last = Mix((Good.COAL, Good.APPLES))
    train.stops = [Stop(HERE, [Good.WHEAT, Good.APPLES, last], waits=[True] * 3), Stop(THERE)]
    railway.station_goods(HERE).stockpile.update(
        {Good.WHEAT: 1_000.0, Good.APPLES: 1_000.0, Good.COAL: 1_000.0}
    )

    railway.run(0.1)

    assert [car.good for car in train.cars] == [Good.WHEAT, Good.APPLES, Good.APPLES]


def test_a_car_waits_to_choose_until_those_in_front_have_chosen() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    train.stops = [Stop(HERE, [WHEAT_OR_APPLES] * 3, waits=[True] * 3), Stop(THERE)]
    stock = railway.station_goods(HERE).stockpile
    size = railway.car_capacity(Good.APPLES, train.engine, WHEAT_OR_APPLES)
    stock[Good.APPLES] = size
    railway.run(0.05)
    one_filled = [car.load > 0 for car in train.cars]
    stock[Good.APPLES] = 2 * size

    railway.run(0.05)

    assert one_filled == [True, False, False]
    assert train.status == "Running"
    assert [car.good for car in train.cars] == [Good.APPLES] * 3


def test_a_schedules_train_takes_along_cars_that_may_turn_out_light_enough() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    schedule = railway.schedules.of(train)
    assert schedule is not None
    schedule.stops = [Stop(HERE, [WHEAT_OR_APPLES] * 3), Stop(THERE, [Good.WHEAT] * 3)]
    railway.schedules.settle(schedule)

    taken = [len(stop.cars) for stop in train.stops]

    assert taken == [3, 2]


def test_a_copied_car_stands_behind_its_own_with_its_generation_and_lock() -> None:
    stop = Stop((1, 1), [Good.COAL, Good.MAIL], [True, False], generations=[2, 0])

    copied = stop.copy_car(0, most=3)

    assert copied
    assert stop.asked() == [(Good.COAL, 2), (Good.COAL, 2), (Good.MAIL, 0)]
    assert stop.car_waits() == [True, True, False]


def test_no_car_is_copied_once_the_stop_has_the_most_it_takes() -> None:
    stop = Stop((1, 1), [Good.COAL, Good.MAIL])

    copied = stop.copy_car(0, most=2)

    assert not copied
    assert stop.cars == [Good.COAL, Good.MAIL]
