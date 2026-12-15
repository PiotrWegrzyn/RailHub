import pytest

from railroads.sim.demand import StationDemand, capacity_of
from railroads.sim.goods import FITS, Good, Need, freight_of
from railroads.sim.tiles import FIRST_YEAR, dropped


def test_demand_is_what_the_buildings_need_a_month() -> None:
    capacity = capacity_of({Need.FOOD: 10.0, Need.GOODS: 0.0})

    assert capacity == {Need.FOOD: 10.0}


def test_each_one_getting_off_earns_the_full_freight_while_demand_lasts() -> None:
    demand = StationDemand(capacity={Need.PASSENGERS: 20.0})

    earned = demand.deliver(Good.PASSENGERS, 5.0)

    assert earned == pytest.approx(5.0 * freight_of(Good.PASSENGERS))


def test_those_past_the_months_demand_earn_nothing() -> None:
    demand = StationDemand(capacity={Need.PASSENGERS: 20.0})

    earned = demand.deliver(Good.PASSENGERS, 30.0)

    assert earned == pytest.approx(20.0 * freight_of(Good.PASSENGERS))
    assert demand.record(Need.PASSENGERS).left == 0.0


def test_a_new_month_brings_the_demand_back() -> None:
    demand = StationDemand()
    demand.turn_month({Need.PASSENGERS: 20.0})
    demand.deliver(Good.PASSENGERS, 30.0)

    demand.turn_month({Need.PASSENGERS: 20.0})

    assert demand.record(Need.PASSENGERS).left == 20.0
    assert demand.last_month[Need.PASSENGERS].left == 0.0


def test_passengers_left_over_from_the_two_months_before_add_to_this_months_demand() -> None:
    demand = StationDemand()
    demand.turn_month({Need.PASSENGERS: 20.0})
    demand.deliver(Good.PASSENGERS, 5.0)
    demand.turn_month({Need.PASSENGERS: 20.0})

    demand.turn_month({Need.PASSENGERS: 20.0})

    assert demand.record(Need.PASSENGERS).left == pytest.approx(15.0 + 20.0 + 20.0)


def test_passenger_demand_three_months_old_is_gone() -> None:
    demand = StationDemand()
    for _ in range(4):
        demand.turn_month({Need.PASSENGERS: 20.0})

    assert demand.record(Need.PASSENGERS).left == pytest.approx(60.0)


def test_passengers_getting_off_use_up_the_oldest_demand_first() -> None:
    demand = StationDemand()
    demand.turn_month({Need.PASSENGERS: 20.0})
    demand.turn_month({Need.PASSENGERS: 20.0})
    demand.deliver(Good.PASSENGERS, 30.0)

    demand.turn_month({Need.PASSENGERS: 20.0})

    assert demand.record(Need.PASSENGERS).left == pytest.approx(10.0 + 20.0)


def test_freight_demand_lasts_only_its_month() -> None:
    demand = StationDemand()
    demand.turn_month({Need.FOOD: 20.0})

    demand.turn_month({Need.FOOD: 20.0})

    assert demand.record(Need.FOOD).left == pytest.approx(20.0)


def test_what_was_used_up_this_month_counts_as_met() -> None:
    demand = StationDemand(capacity={Need.FOOD: 10.0})

    demand.use(Need.FOOD, 4.0)

    assert demand.record(Need.FOOD).met == 4.0
    assert demand.record(Need.FOOD).left == 6.0


def test_goods_nobody_around_wants_earn_nothing() -> None:
    demand = StationDemand(capacity={Need.FOOD: 20.0})

    earned = demand.deliver(Good.COAL, 10.0)

    assert earned == 0.0


def test_a_load_meeting_two_needs_fills_the_one_with_more_left_first() -> None:
    demand = StationDemand(capacity={Need.FOOD: 20.0, Need.FRUIT: 4.0})

    demand.deliver(Good.APPLES, 22.0)

    assert demand.used == {Need.FOOD: 20.0, Need.FRUIT: 2.0}


def test_wheat_never_counts_as_fruit() -> None:
    demand = StationDemand(capacity={Need.FRUIT: 20.0})

    earned = demand.deliver(Good.WHEAT, 5.0)

    assert earned == 0.0


def test_cargo_is_worth_what_delivering_it_would_earn_without_using_the_demand_up() -> None:
    demand = StationDemand(capacity_of({Need.PASSENGERS: 30.0}))
    used = dict(demand.used)

    worth = demand.worth([(Good.PASSENGERS, 20.0)])

    assert demand.used == used
    assert worth == [pytest.approx(demand.deliver(Good.PASSENGERS, 20.0))]


def test_a_second_load_earns_only_what_the_first_left_of_the_demand() -> None:
    demand = StationDemand(capacity_of({Need.MAIL: 30.0}))

    first, second = demand.worth([(Good.MAIL, 20.0), (Good.MAIL, 20.0)])

    assert first == pytest.approx(20.0 * freight_of(Good.MAIL))
    assert second == pytest.approx(10.0 * freight_of(Good.MAIL))


def test_a_good_is_wanted_as_much_as_all_the_needs_it_meets_together() -> None:
    demand = StationDemand()
    demand.capacity = {need: 10.0 * (index + 1) for index, need in enumerate(Need)}

    wanted = {good: demand.monthly_want(good) for good in Good}

    assert wanted == {
        good: sum(c for need, c in demand.capacity.items() if good in FITS[need]) for good in Good
    }


def test_a_station_stops_wanting_logs_for_heating_once_they_no_longer_heat_homes() -> None:
    year = next(y for y in range(FIRST_YEAR, 2051) if dropped(Need.HEATING, Good.LOGS, y))

    before = StationDemand(capacity={Need.HEATING: 10.0}, year=year - 1)
    after = StationDemand(capacity={Need.HEATING: 10.0}, year=year)

    assert before.monthly_want(Good.LOGS) == pytest.approx(10.0)
    assert after.monthly_want(Good.LOGS) == 0.0
    assert after.monthly_want(Good.COAL) == pytest.approx(10.0)


def test_a_good_wanted_by_homes_and_other_buildings_is_split_by_the_homes_share() -> None:
    demand = StationDemand(
        capacity={Need.NEWSPAPERS: 40.0, Need.FOOD: 10.0}, homes={Need.NEWSPAPERS: 0.25}
    )

    homes, others = demand.wanted_by(Good.NEWSPAPERS)

    assert (homes, others) == (pytest.approx(10.0), pytest.approx(30.0))


def test_the_homes_share_comes_with_the_new_month() -> None:
    demand = StationDemand(capacity={Need.FOOD: 10.0}, homes={Need.FOOD: 1.0})

    demand.turn_month({Need.FOOD: 20.0, Need.WHEAT: 5.0}, {Need.FOOD: 0.5})

    assert demand.wanted_by(Good.WHEAT) == (pytest.approx(10.0), pytest.approx(15.0))


def test_what_was_still_wanted_as_each_month_ended_is_kept_a_quarter() -> None:
    demand = StationDemand()
    for used in (0.0, 10.0, 20.0, 30.0):
        demand.turn_month({Need.FOOD: 40.0})
        demand.use(Need.FOOD, used)
    demand.turn_month({Need.FOOD: 40.0})

    short = demand.short(Need.FOOD, 3), demand.short(Need.FOOD, 1)

    assert short == (pytest.approx(20.0), 10.0)
