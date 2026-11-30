import pytest

from railroads.sim.constructions import BuildingKind
from railroads.sim.goods import FITS, Good, Need
from railroads.sim.growth import ladder_open
from railroads.sim.ladders import LADDERS
from railroads.sim.tiles import Tiles, activate
from railroads.sim.yearly import bonus_of, demands_of, makes_of, needs_of


def test_a_processor_takes_no_bonus_goods_and_demands_its_special_resource() -> None:
    bonus = bonus_of(BuildingKind.STEEL_MILL, 1900)

    assert bonus == {}
    assert Need.IRON in demands_of(BuildingKind.STEEL_MILL, 1900)


def test_a_jeweller_works_gold_silver_or_diamonds_into_luxury_goods() -> None:
    demands = demands_of(BuildingKind.JEWELLER, 1900)

    assert set(demands) == {Need.PRECIOUS}
    assert FITS[Need.PRECIOUS] == (Good.GOLD, Good.SILVER, Good.DIAMONDS)


def test_nothing_that_can_open_needs_what_nothing_open_makes_yet() -> None:
    unmet = []
    for year in range(850, 2051, 5):
        opened = {kind for ladder in LADDERS if ladder_open(ladder, year) for kind in ladder.kinds}
        made = {good for kind in opened for good in makes_of(kind, year)}
        unmet += [
            (kind, need, year)
            for kind in opened
            for need in needs_of(kind, year)
            if not any(good in made for good in FITS[need])
        ]

    assert unmet == []


@pytest.mark.parametrize("kind", [BuildingKind.TENEMENT, BuildingKind.FLATS])
def test_tenements_and_flats_must_have_food_common_goods_and_heating_and_take_the_rest_as_bonus(
    kind: BuildingKind,
) -> None:
    demands = demands_of(kind, 2000)

    assert set(demands) == {Need.FOOD, Need.COMMON, Need.HEATING}
    assert set(bonus_of(kind, 2000)) == set(needs_of(kind, 2000)) - set(demands)


def test_a_house_must_have_only_food_and_heating_and_takes_common_goods_as_a_bonus() -> None:
    demands = demands_of(BuildingKind.HOUSE, 2000)

    assert set(demands) == {Need.FOOD, Need.HEATING}
    assert Need.COMMON in bonus_of(BuildingKind.HOUSE, 2000)
    assert set(bonus_of(BuildingKind.HOUSE, 2000)) == set(needs_of(BuildingKind.HOUSE, 2000)) - set(
        demands
    )


@pytest.mark.parametrize(("year", "takes_gas"), [(1950, False), (1960, True)])
def test_steel_mills_take_gas_in_place_of_coal_once_the_demand_for_oil_opens_it(
    year: int, takes_gas: bool
) -> None:
    activate(Tiles.until(1960))

    needs = needs_of(BuildingKind.STEEL_MILL, year)

    assert (Need.GAS in needs) == takes_gas and Need.COAL in needs
