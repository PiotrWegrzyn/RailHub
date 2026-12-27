import pytest

from builders import boards_with, joined_stations
from railroads.sim.demand import StationDemand
from railroads.sim.goods import HANDED_OUT, Good, Need, freight_of
from railroads.sim.railway import TRANSIT_PAY
from railroads.sim.tiles import Tile
from railroads.ui.demand_view import demand_lines, needs_of, pay_at, wants_in_order


def test_the_food_tooltip_prices_every_food_by_its_freight_the_dearest_first() -> None:
    lines = demand_lines(Need.FOOD, freight_of)

    named = [line.split()[0] for line in lines[1:]]
    assert named[0] == HANDED_OUT[Need.FOOD][0].value.split()[0]
    assert len(lines) == 1 + len(HANDED_OUT[Need.FOOD])
    assert next(line for line in lines if "wheat" in line).endswith("wheat $7.00")


def test_the_wants_come_the_one_taken_most_of_first_leaving_out_those_not_wanted() -> None:
    demand = StationDemand(capacity={Need.FOOD: 40.0, Need(Good.PASSENGERS.value): 300.0})

    wanted = [need for need, _ in wants_in_order(demand)]

    assert wanted == [Need(Good.PASSENGERS.value), Need.FOOD]


def test_the_passenger_tooltip_prices_one_at_what_it_pays_now() -> None:
    lines = demand_lines(Need(Good.PASSENGERS.value), lambda _: 4.25)

    assert lines == ["Each one getting off earns $4.25 while more are wanted"]


def test_a_unit_earns_at_a_station_what_the_boards_make_of_its_freight_today() -> None:
    _, railway = joined_stations()
    railway.tiles = boards_with(made={Tile.FARMING: 4.0})

    paid = pay_at(railway, (6, 3))

    assert paid(Good.WHEAT) < freight_of(Good.WHEAT) / 2
    assert paid(Good.CATTLE) == pytest.approx(TRANSIT_PAY[Good.CATTLE] * freight_of(Good.CATTLE))


def test_the_needs_of_goods_are_their_categories_once_each_in_the_order_of_the_goods() -> None:
    demand = StationDemand(capacity={Need.FOOD: 40.0, Need(Good.PASSENGERS.value): 300.0})

    needs = needs_of(demand, [Good.COAL, Good.WHEAT, Good.APPLES, Good.PASSENGERS])

    assert needs == [Need.FOOD, Need(Good.PASSENGERS.value)]
