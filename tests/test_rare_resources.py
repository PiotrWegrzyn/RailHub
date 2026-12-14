import numpy as np
import pytest

from builders import flat_map
from railroads.mapgen.garrisons import place_garrisons
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.dying import dies_after
from railroads.sim.events import want_factor
from railroads.sim.goods import NEEDS, Need
from railroads.sim.grids import HexGrid
from railroads.sim.growth import Growth
from railroads.sim.ladders import JEWELLERS, RESOURCES, WORKS, GrowthRule
from railroads.sim.tilemap import Relief, Temperature, Terrain, TileMap, Vegetation
from railroads.sim.yearly import needs_of

TOOL_WORKS = next(ladder for ladder in WORKS if ladder.kinds[0] == BuildingKind.TOOL_WORKS)
PRINTING_WORKS = next(ladder for ladder in WORKS if ladder.kinds[0] == BuildingKind.PRINTING_WORKS)


def make_map(size: int = 400) -> TileMap:
    return flat_map(grid=HexGrid(rows=size, cols=size, km_per_cell=2.0))


def suits(
    kind: BuildingKind, relief: Relief, vegetation: Vegetation, temperature: Temperature
) -> bool:
    """Whether the land suits a rare resource in the middle of a map all of one kind of land."""
    tile_map = flat_map(
        9,
        9,
        relief=np.full((9, 9), relief, dtype=np.uint8),
        vegetation=np.full((9, 9), vegetation, dtype=np.uint8),
        temperature=np.full((9, 9), temperature, dtype=np.uint8),
    )
    (ladder,) = [ladder for ladder in RESOURCES if ladder.kinds[0] == kind]
    return bool(ladder.land.weights(tile_map)[4, 4] > 0)


FLAT, HILLS, MOUNTAINS = Relief.FLAT, Relief.HILLS, Relief.MOUNTAINS
GRASS, FOREST, BARREN = Vegetation.GRASS, Vegetation.FOREST, Vegetation.BARREN
MILD, HOT = Temperature.NORMAL, Temperature.HOT


@pytest.mark.parametrize(
    ("kind", "where", "never"),
    [
        (BuildingKind.GOLD_MINE, (MOUNTAINS, GRASS, MILD), None),
        (BuildingKind.DIAMOND_MINE, (MOUNTAINS, GRASS, HOT), None),
        (BuildingKind.OIL_WELL, (FLAT, BARREN, HOT), (MOUNTAINS, BARREN, HOT)),
        (BuildingKind.SALT_WORKS, (HILLS, GRASS, MILD), (FLAT, GRASS, MILD)),
        (BuildingKind.COTTON_FIELD, (FLAT, GRASS, HOT), (FLAT, GRASS, MILD)),
        (BuildingKind.COFFEE_PLANTATION, (HILLS, FOREST, HOT), (FLAT, FOREST, HOT)),
        (BuildingKind.RUBBER_PLANTATION, (FLAT, FOREST, HOT), (FLAT, GRASS, HOT)),
        (BuildingKind.INCENSE_GROVE, (HILLS, BARREN, HOT), (HILLS, GRASS, HOT)),
    ],
)
def test_the_land_decides_where_each_rare_resource_comes_up(
    kind: BuildingKind,
    where: tuple[Relief, Vegetation, Temperature],
    never: tuple[Relief, Vegetation, Temperature] | None,
) -> None:
    there = suits(kind, *where)
    elsewhere = never is not None and suits(kind, *never)

    assert there
    assert not elsewhere


def test_salt_is_panned_on_flat_land_by_the_sea_but_not_inland() -> None:
    terrain = np.full((9, 9), Terrain.LAND, dtype=np.uint8)
    terrain[:, 0] = Terrain.SEA
    (salt,) = [ladder for ladder in RESOURCES if ladder.kinds[0] == BuildingKind.SALT_WORKS]

    weights = salt.land.weights(flat_map(9, 9, terrain=terrain))

    assert weights[4, 1] > 0
    assert weights[4, 6] == 0


def test_the_same_seed_gives_the_same_military_ground() -> None:
    tile_map = make_map(60)

    first = place_garrisons(tile_map, np.random.default_rng(5))
    second = place_garrisons(tile_map, np.random.default_rng(5))

    assert np.array_equal(first, second)


def test_a_map_only_holds_its_few_jewellers() -> None:
    constructions = Constructions(make_map(200))
    rule = GrowthRule(trades=False, ladders=(JEWELLERS,), forests=None)
    growth = Growth(constructions, rule)
    growth.build(Building((150, 150), BuildingKind.GOLD_MINE))
    cap = 40_000 // JEWELLERS.land_cells_each

    built = [
        growth._turn((100, 20 + 2 * i), JEWELLERS, np.random.default_rng(0)) for i in range(cap + 3)
    ]

    assert sum(1 for cells in built if cells) == cap
    assert growth.count(BuildingKind.JEWELLER).sum() == cap


def test_buildings_of_a_later_era_do_not_open_before_their_year() -> None:
    tile_map = make_map(40)
    constructions = Constructions(tile_map)
    busy = GrowthRule(trades=False, forests=None, ladders=(TOOL_WORKS,))
    growth = Growth(constructions, busy, start_year=1860)
    growth._places[0].chances[:] = 1.0

    growth.month(np.random.default_rng(0))

    assert growth.count(BuildingKind.TOOL_WORKS).sum() == 0
    assert growth.year == 1860


def test_needs_start_in_the_era_of_their_goods() -> None:
    before = needs_of(BuildingKind.FLATS, 1842)
    after = needs_of(BuildingKind.FLATS, 1843)

    assert Need.FUEL not in before
    assert after[Need.FUEL] == pytest.approx(
        NEEDS[BuildingKind.FLATS][Need.FUEL] * want_factor(BuildingKind.FLATS, Need.FUEL, 1843)
    )


def test_works_with_nothing_to_work_from_close_after_exactly_thirty_years_starving() -> None:
    constructions = Constructions(make_map(40))
    constructions.build(Building((20, 20), BuildingKind.SAWMILL))
    growth = Growth(constructions, GrowthRule(ladders=(), forests=None))
    standing = []

    for months in (dies_after(BuildingKind.SAWMILL) - 2, 1):
        for _ in range(months):
            growth.trade_goods()
        standing.append(int(growth.count(BuildingKind.SAWMILL).sum()))

    assert growth.died_out == 1
    assert standing == [1, 0]


@pytest.mark.parametrize(("gap", "opens"), [(6, False), (12, True)])
def test_jewellers_keep_far_apart(gap: int, opens: bool) -> None:
    constructions = Constructions(make_map())
    rule = GrowthRule(trades=False, ladders=(JEWELLERS,), forests=None)
    growth = Growth(constructions, rule)
    growth.build(Building((100, 100), BuildingKind.GOLD_MINE))
    growth._turn((200, 200), JEWELLERS, np.random.default_rng(0))

    built = growth._turn((200, 200 + gap), JEWELLERS, np.random.default_rng(0))

    assert bool(built) == opens
