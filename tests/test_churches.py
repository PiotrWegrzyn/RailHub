from itertools import pairwise

import numpy as np
import pytest

from builders import square_map
from railroads.mapgen.deposits import place_deposits
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.economy import Economy
from railroads.sim.goods import NEEDS, ST_PETERS_FAITH, Good, Need
from railroads.sim.growth import Growth
from railroads.sim.ladder_types import TownLevel
from railroads.sim.ladders import CHURCHES, FARMS, ORCHARDS, POINTS
from railroads.sim.tilemap import Deposit, Relief
from railroads.sim.trade import StationOrder

RANKS = (
    BuildingKind.CHURCH,
    BuildingKind.BASILICA,
    BuildingKind.CATHEDRAL,
    BuildingKind.ST_PETERS,
)


def settle(constructions: Constructions, cell: tuple[int, int], points: int) -> None:
    """Puts blocks of flats, and tenements and houses for the rest, round a cell."""
    flats, rest = divmod(points, POINTS[BuildingKind.FLATS][1])
    around = constructions.tile_map.grid.neighbours(*cell)
    for index in range(flats):
        constructions.build(Building(around[index // 6], BuildingKind.FLATS))
    others = [BuildingKind.TENEMENT] * (rest // 6) + [BuildingKind.HOUSE] * (rest % 6)
    for index, kind in enumerate(others):
        constructions.build(Building(around[4 + index // 6], kind))


def count(constructions: Constructions, kind: BuildingKind) -> int:
    return sum(1 for b in constructions if isinstance(b, Building) and b.kind == kind)


@pytest.mark.parametrize(("people", "opens"), [(TownLevel.TOWN - 1, False), (TownLevel.TOWN, True)])
def test_a_church_needs_a_town_of_church_town_people_nearby(people: int, opens: bool) -> None:
    constructions = Constructions(square_map())
    settle(constructions, (10, 10), people)
    growth = Growth(constructions)

    chance = growth.chances(CHURCHES)[10, 10]

    assert bool(chance > 0) is opens


@pytest.mark.parametrize("rank", RANKS)
@pytest.mark.parametrize(("steps", "opens"), [(4, False), (5, True)])
def test_no_church_opens_within_four_hexes_of_another(
    rank: BuildingKind, steps: int, opens: bool
) -> None:
    constructions = Constructions(square_map())
    grid = constructions.tile_map.grid
    cell = next(c for c, away in grid.within((20, 20), steps).items() if away == steps)
    constructions.build(Building((2, 2), BuildingKind.BEEKEEPER))
    constructions.build(Building((20, 20), rank))
    growth = Growth(constructions)

    growth._turn(cell, CHURCHES, np.random.default_rng(0))

    nearby = [cell, *grid.neighbours(*cell)]
    assert (
        any(Building(near, BuildingKind.CHURCH) in constructions.at(near) for near in nearby)
        is opens
    )


@pytest.mark.parametrize(("small", "big"), list(pairwise(RANKS)))
@pytest.mark.parametrize(("short", "rises"), [(1, False), (0, True)])
def test_churches_rise_with_the_people_around_them(
    small: BuildingKind, big: BuildingKind, short: int, rises: bool
) -> None:
    constructions = Constructions(square_map())
    constructions.build(Building((20, 20), small))
    settle(constructions, (20, 20), CHURCHES.rises[small].people - short)

    Growth(constructions)

    assert count(constructions, big) == int(rises)
    assert count(constructions, small) == int(not rises)


def test_only_the_most_crowded_cathedral_becomes_st_peters() -> None:
    constructions = Constructions(square_map())
    for cell, people in (((10, 10), 400), ((30, 30), 420)):
        constructions.build(Building(cell, BuildingKind.CATHEDRAL))
        settle(constructions, cell, people)
    growth = Growth(constructions)

    growth.trade_goods()

    assert [b.cell for b in constructions if isinstance(b, Building) and b.kind == RANKS[3]] == [
        (30, 30)
    ]
    assert count(constructions, BuildingKind.CATHEDRAL) == 1


@pytest.mark.parametrize(
    ("kind", "people"),
    [
        (BuildingKind.BASILICA, 12),
        (BuildingKind.CATHEDRAL, 30),
        (BuildingKind.ST_PETERS, 1282.2),
    ],
)
def test_churches_send_their_congregation_as_passengers(kind: BuildingKind, people: float) -> None:
    constructions = Constructions(square_map())
    constructions.build(Building((5, 5), kind))
    growth = Growth(constructions)
    flat = np.array([np.ravel_multi_index((5, 5), constructions.tile_map.grid.shape)])

    travellers = growth.station_trade.travellers_in(flat)

    assert travellers[Good.PASSENGERS] == pytest.approx(people)


@pytest.mark.parametrize("brought", [0.0, 0.5, 1.0])
def test_st_peters_is_always_satisfied_and_makes_all_its_faith_whatever_it_gets(
    brought: float,
) -> None:
    tile_map = square_map(12)
    economy = Economy(tile_map)
    wanted = NEEDS[BuildingKind.ST_PETERS]
    goods = {Good.WAX: brought * wanted[Need.WAX], Good.INCENSE: brought * wanted[Need.INCENSE]}
    basilica = np.zeros(tile_map.grid.shape, dtype=np.int64)
    basilica[5, 5] = 1

    trade = economy.trade(
        {BuildingKind.ST_PETERS: basilica}, {(5, 6): StationOrder(goods, dict.fromkeys(Good, 0.0))}
    )

    given, _ = trade.goods_gave[(BuildingKind.ST_PETERS, Good.FAITH)]
    left = trade.goods_left[(BuildingKind.ST_PETERS, Good.FAITH)]
    assert trade.share((BuildingKind.ST_PETERS,)).tolist() == [1.0]
    assert (given + left).sum() == pytest.approx(ST_PETERS_FAITH)


@pytest.mark.parametrize("need", [Need.WAX, Need.INCENSE])
def test_each_rank_of_church_wants_more_wax_and_incense(need: Need) -> None:
    wanted = [NEEDS[rank][need] for rank in RANKS]

    assert wanted == sorted(set(wanted))


@pytest.mark.parametrize(
    ("grapes", "barrels", "wine"), [(8.0, 0.0, 1.0), (0.0, 40.0, 0.0), (8.0, 40.0, 2.0)]
)
def test_wine_is_made_of_grapes_and_barrels_make_up_to_twice_as_much(
    grapes: float, barrels: float, wine: float
) -> None:
    tile_map = square_map(12)
    economy = Economy(tile_map)
    flat = int(np.ravel_multi_index((5, 5), tile_map.grid.shape))
    economy.stock[(BuildingKind.WINERY, Need.GRAPES)][flat] = grapes
    economy.stock[(BuildingKind.WINERY, Need.BARRELS)][flat] = barrels
    wineries = np.zeros(tile_map.grid.shape, dtype=np.int64)
    wineries[5, 5] = 1

    trade = economy.trade(
        {BuildingKind.WINERY: wineries}, {(5, 6): StationOrder({}, dict.fromkeys(Good, 100.0))}
    )

    made, _ = trade.goods_gave[(BuildingKind.WINERY, Good.WINE)]
    assert made.sum() == wine


def test_honey_feeds_houses_and_wax_lights_churches_once_homes_have_electric_light() -> None:
    tile_map = square_map(12)
    economy = Economy(tile_map)
    economy.year = 1882
    neighbours = tile_map.grid.neighbours(5, 5)
    houses = np.zeros(tile_map.grid.shape, dtype=np.int64)
    houses[neighbours[0]] = 4
    churches = np.zeros(tile_map.grid.shape, dtype=np.int64)
    churches[neighbours[1]] = 1
    honey_and_wax = {Good.HONEY: 2.0, Good.WAX: 1.0}

    trade = economy.trade(
        {BuildingKind.HOUSE: houses, BuildingKind.CHURCH: churches},
        {(5, 5): StationOrder(honey_and_wax, dict.fromkeys(Good, 0.0))},
    )

    assert trade.goods_got[(BuildingKind.HOUSE, Need.FOOD)][0].sum() == 2.0
    assert trade.goods_got[(BuildingKind.CHURCH, Need.WAX)][0].sum() == 1.0


@pytest.mark.parametrize("seed", range(6))
def test_incense_lies_in_only_a_handful_of_cells(seed: int) -> None:
    layer = place_deposits(square_map(400), np.random.default_rng(seed))

    assert int((layer == Deposit.INCENSE).sum()) <= 12


def test_hills_favour_orchards_over_farms() -> None:
    orchards, farms = ORCHARDS.land.relief, FARMS.land.relief

    assert orchards[Relief.HILLS] > farms[Relief.HILLS]
    assert orchards[Relief.HILLS] / orchards.get(Relief.FLAT, 1.0) > farms[
        Relief.HILLS
    ] / farms.get(Relief.FLAT, 1.0)
