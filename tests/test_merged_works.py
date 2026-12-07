import numpy as np
import pytest
from growing import build, make_map

from railroads.sim.constructions import MERGED, BuildingKind, Constructions
from railroads.sim.goods import MERGE_BONUS, NEEDS, RECIPES, merged_works, merging
from railroads.sim.growth import Growth
from railroads.sim.ladders import BAKERIES, LADDERS, POINTS, WORKS
from railroads.sim.points import Points

TEXTILE_MILLS = next(ladder for ladder in WORKS if ladder.kinds[0] == BuildingKind.TEXTILE_MILL)
GLASSWORKS = next(ladder for ladder in WORKS if ladder.kinds[0] == BuildingKind.GLASSWORKS)


def test_three_textile_mills_in_a_neighbourhood_merge_into_a_big_one() -> None:
    tile_map = make_map()
    constructions = Constructions(tile_map)
    neighbours = tile_map.grid.neighbours(5, 5)[:2]
    build(constructions, (5, 5), BuildingKind.TEXTILE_MILL, 1)
    for neighbour in neighbours:
        build(constructions, neighbour, BuildingKind.TEXTILE_MILL, 1)
    growth = Growth(constructions)

    changed = growth._merged_after((5, 5), TEXTILE_MILLS, BuildingKind.TEXTILE_MILL)

    assert changed == {(5, 5), *neighbours}
    assert growth.count(BuildingKind.BIG_TEXTILE_MILL)[5, 5] == 1
    assert growth.count(BuildingKind.TEXTILE_MILL).sum() == 0


def test_two_big_textile_mills_merge_into_a_mega_one() -> None:
    tile_map = make_map()
    constructions = Constructions(tile_map)
    neighbour = tile_map.grid.neighbours(5, 5)[0]
    build(constructions, (5, 5), BuildingKind.BIG_TEXTILE_MILL, 1)
    build(constructions, neighbour, BuildingKind.BIG_TEXTILE_MILL, 1)
    growth = Growth(constructions)

    growth._merged_after((5, 5), TEXTILE_MILLS, BuildingKind.BIG_TEXTILE_MILL)

    assert growth.count(BuildingKind.MEGA_TEXTILE_MILL)[5, 5] == 1
    assert growth.count(BuildingKind.BIG_TEXTILE_MILL).sum() == 0


def test_works_merging_into_a_big_one_pull_down_the_houses_it_needs_room_from() -> None:
    tile_map = make_map()
    constructions = Constructions(tile_map)
    build(constructions, (5, 5), BuildingKind.GLASSWORKS, 1)
    build(constructions, (5, 5), BuildingKind.HOUSE, 4)
    for neighbour in tile_map.grid.neighbours(5, 5)[:2]:
        build(constructions, neighbour, BuildingKind.GLASSWORKS, 1)
    growth = Growth(constructions)

    growth._merged_after((5, 5), GLASSWORKS, BuildingKind.GLASSWORKS)

    assert growth.count(BuildingKind.BIG_GLASSWORKS)[5, 5] == 1
    assert growth.count(BuildingKind.HOUSE)[5, 5] == 3
    assert growth.count(BuildingKind.HOUSE).sum() == 3


@pytest.mark.parametrize(("bakeries", "merged"), [(2, 0), (3, 1)])
def test_it_takes_three_bakeries_to_make_a_big_bakery(bakeries: int, merged: int) -> None:
    tile_map = make_map()
    constructions = Constructions(tile_map)
    for cell in tile_map.grid.neighbours(5, 5)[:bakeries]:
        build(constructions, cell, BuildingKind.BAKERY, 1)
    growth = Growth(constructions)

    growth._merged_after((5, 5), BAKERIES, BuildingKind.BAKERY)

    assert growth.count(BuildingKind.BIG_BAKERY).sum() == merged


def test_a_big_works_makes_more_than_the_works_merged_into_it_and_needs_inputs_to_match() -> None:
    mill, bakery = RECIPES[BuildingKind.TEXTILE_MILL], RECIPES[BuildingKind.BAKERY]

    big_mill, mega_bakery = (
        RECIPES[BuildingKind.BIG_TEXTILE_MILL],
        RECIPES[BuildingKind.MEGA_BAKERY],
    )

    assert big_mill.most == pytest.approx(mill.most * merging(1) * MERGE_BONUS)
    assert mega_bakery.most == pytest.approx(bakery.most * merged_works(2) * MERGE_BONUS**2)
    assert big_mill.per_unit == mill.per_unit
    assert {need: NEEDS[BuildingKind.BIG_TEXTILE_MILL][need] for need in mill.per_unit} == {
        need: pytest.approx(big_mill.most * amount) for need, amount in mill.per_unit.items()
    }


def test_a_mega_works_gives_the_points_of_all_the_works_merged_into_it() -> None:
    _, small = POINTS[BuildingKind.BAKERY]

    points, mega = POINTS[BuildingKind.MEGA_BAKERY]

    assert points == Points.FOOD
    assert mega == small * merged_works(2)


def test_every_merging_works_grows_on_one_ladder_with_both_its_sizes() -> None:
    kinds = {ladder.kinds[0]: ladder.kinds for ladder in LADDERS}

    assert all(kinds[kind] == (kind, *sizes) for kind, sizes in MERGED.items())


def test_a_works_a_supply_level_puts_up_beside_two_of_its_kind_merges_with_them_into_a_big_one() -> (
    None
):
    tile_map = make_map()
    constructions = Constructions(tile_map)
    for neighbour in tile_map.grid.neighbours(5, 5)[:2]:
        build(constructions, neighbour, BuildingKind.TEXTILE_MILL, 1)
    growth = Growth(constructions)
    ordered = [((5, 5), BuildingKind.TEXTILE_MILL)]

    growth._put(BuildingKind.TEXTILE_MILL, ordered, np.random.default_rng(0))

    assert growth.count(BuildingKind.BIG_TEXTILE_MILL)[5, 5] == 1
    assert growth.count(BuildingKind.TEXTILE_MILL).sum() == 0
