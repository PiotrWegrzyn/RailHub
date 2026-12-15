import pytest

from railroads.sim.constructions import BuildingKind
from railroads.sim.goods import FITS, RANK_WEIGHT_REST, RANK_WEIGHTS, WORK_MADE, Good, Need
from railroads.sim.growth import ladder_open
from railroads.sim.ladders import LADDERS
from railroads.sim.tiles import Tiles, activate
from railroads.sim.yearly import (
    bonus_of,
    bonus_part,
    demands_of,
    makes_of,
    needs_of,
    weights_of,
)

FLATS_MUST_HAVE = (
    Need.FOOD,
    Need.WORK,
    Need.HEATING,
    Need.MATERIALS,
    Need.COMMON,
    Need.LUXURIES,
    Need.FUEL,
)
MUST_HAVE = {
    BuildingKind.HOUSE: (
        Need.FOOD,
        Need.WORK,
        Need.HEATING,
        Need.MATERIALS,
        Need.COMMON,
        Need.FUEL,
    ),
    BuildingKind.TENEMENT: FLATS_MUST_HAVE,
    BuildingKind.FLATS: FLATS_MUST_HAVE,
    BuildingKind.SKYSCRAPER: (*FLATS_MUST_HAVE, Need.APPLIANCES),
}


def test_a_processor_takes_only_materials_as_a_bonus_and_demands_its_special_resource() -> None:
    bonus = bonus_of(BuildingKind.STEEL_MILL, 1900)

    assert set(bonus) == {Need.MATERIALS}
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
        employs = not opened.isdisjoint(WORK_MADE)
        unmet += [
            (kind, need, year)
            for kind in opened
            for need in needs_of(kind, year)
            if not any(good in made for good in FITS[need]) and not (need == Need.WORK and employs)
        ]

    assert unmet == []


@pytest.mark.parametrize("kind", list(MUST_HAVE))
def test_homes_must_have_food_work_heating_materials_and_common_goods_and_the_rest_as_bonus(
    kind: BuildingKind,
) -> None:
    demands = demands_of(kind, 2000)

    assert set(demands) == set(MUST_HAVE[kind])
    assert set(bonus_of(kind, 2000)) == set(needs_of(kind, 2000)) - set(demands)


@pytest.mark.parametrize("kind", list(MUST_HAVE))
def test_homes_want_as_much_again_of_each_need_they_must_have_as_a_bonus(
    kind: BuildingKind,
) -> None:
    needs = needs_of(kind, 2000)

    assert {need: bonus_part(kind, need, 2000) for need in MUST_HAVE[kind]} == {
        need: pytest.approx(needs[need] / 2) for need in MUST_HAVE[kind]
    }


@pytest.mark.parametrize("kind", list(MUST_HAVE))
def test_homes_weigh_what_they_must_have_by_the_fibonacci_numbers_the_most_important_first(
    kind: BuildingKind,
) -> None:
    weights = weights_of(kind, 2000)

    ranked = (*RANK_WEIGHTS, *[RANK_WEIGHT_REST] * len(MUST_HAVE[kind]))
    assert weights == dict(zip(MUST_HAVE[kind], ranked, strict=False))


@pytest.mark.parametrize(("year", "takes_gas"), [(1950, False), (1960, True)])
def test_steel_mills_take_gas_in_place_of_coal_once_the_demand_for_oil_opens_it(
    year: int, takes_gas: bool
) -> None:
    activate(Tiles.until(1960))

    needs = needs_of(BuildingKind.STEEL_MILL, year)

    assert (Need.GAS in needs) == takes_gas and Need.COAL in needs
