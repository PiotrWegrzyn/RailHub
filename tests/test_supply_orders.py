from dataclasses import replace

import numpy as np
import pytest
from growing import build, only

from builders import flat_map
from railroads.sim.constructions import BuildingKind, Constructions
from railroads.sim.events import orders_ended
from railroads.sim.growth import Growth
from railroads.sim.ladders import LADDERS
from railroads.sim.tilemap import Relief
from railroads.sim.tiles import COAL_WINDS_DOWN, SUPPLY_ORDERS, Orders, Tile, of_year

(MINES,) = [ladder for ladder in LADDERS if ladder.kinds[0] == BuildingKind.MINE]
UNLIKELY_MINES = replace(MINES, base=1e-9, from_year=0)


def mines_after_a_year(start_year: int, orders_share: float = 1.0) -> int:
    growth = Growth(
        Constructions(flat_map()),
        replace(only(UNLIKELY_MINES), orders_share=orders_share),
        start_year=start_year,
    )

    for _ in range(12):
        growth.month(np.random.default_rng(0))

    return int(growth.count(BuildingKind.MINE).sum())


def test_coal_goes_up_a_level_in_1850_as_the_world_grows_by_itself() -> None:
    before, after = of_year(1849).supply[Tile.COAL], of_year(1850).supply[Tile.COAL]

    assert after == before + 1


@pytest.mark.parametrize(("start_year", "mines"), [(1849, 1), (1850, 0)])
def test_a_coal_supply_level_puts_up_a_mine_where_none_would_come_up_on_its_own(
    start_year: int, mines: int
) -> None:
    grown = mines_after_a_year(start_year)

    assert grown == mines


def test_land_bought_puts_up_only_its_share_of_what_supply_levels_order() -> None:
    grown = mines_after_a_year(1849, orders_share=0.0)

    assert grown == 0


@pytest.mark.parametrize("tile", [tile for tile, orders in SUPPLY_ORDERS.items() if orders.each])
def test_the_odds_of_a_tiles_buildings_make_up_the_whole(tile: Tile) -> None:
    orders = SUPPLY_ORDERS[tile]

    total = sum(orders.odds.values())

    assert total == pytest.approx(100)


def test_what_cannot_come_up_leaves_its_odds_to_the_rest() -> None:
    orders = Orders(
        1, {BuildingKind.OIL_WELL: 50, BuildingKind.REFINERY: 30, BuildingKind.MINE: 20}
    )

    shares = orders.shares([BuildingKind.REFINERY, BuildingKind.MINE])

    assert shares == pytest.approx({BuildingKind.REFINERY: 0.6, BuildingKind.MINE: 0.4})


def test_a_map_all_of_mountains_has_no_odds_of_an_oil_well() -> None:
    mountains = np.full((12, 30), Relief.MOUNTAINS, dtype=np.uint8)
    growth = Growth(Constructions(flat_map(relief=mountains)), start_year=1900)

    shares = growth.order_shares(Tile.OIL)

    assert shares[BuildingKind.OIL_WELL] == 0
    assert list(shares.values()) == sorted(shares.values(), reverse=True)


def test_the_oil_tile_draws_power_plants_once_they_open_where_their_fuel_is_made() -> None:
    constructions = Constructions(flat_map())
    build(constructions, (5, 5), BuildingKind.HOUSE, 4)
    build(constructions, (5, 8), BuildingKind.MINE, 1)

    early = Growth(constructions, start_year=1850).order_shares(Tile.OIL)
    late = Growth(constructions, start_year=1900).order_shares(Tile.OIL)

    assert early[BuildingKind.POWER_PLANT] == 0
    assert late[BuildingKind.POWER_PLANT] > 0
    assert late[BuildingKind.DIESEL_POWER_PLANT] == 0


def test_a_power_plant_an_oil_level_puts_up_stands_by_a_town() -> None:
    constructions = Constructions(flat_map())
    build(constructions, (5, 5), BuildingKind.HOUSE, 4)
    build(constructions, (5, 8), BuildingKind.MINE, 1)
    growth = Growth(constructions, start_year=1900)

    changed = growth._ordered(BuildingKind.POWER_PLANT, None, False, np.random.default_rng(0))

    assert changed is not None
    (cell,) = changed
    assert growth.count(BuildingKind.POWER_PLANT)[cell] == 1
    assert cell in growth.grid.within((5, 5), 2)


def test_coal_levels_close_two_mines_instead_of_putting_one_up_once_coal_winds_down() -> None:
    orders = SUPPLY_ORDERS[Tile.COAL]

    before, after = COAL_WINDS_DOWN - 1, COAL_WINDS_DOWN

    assert (orders.draws(before), orders.closing(before)) == (1, 0)
    assert (orders.draws(after), orders.closing(after)) == (0, 2)


def test_the_coal_level_coal_winds_down_at_pulls_down_two_mines() -> None:
    year = next(
        year for year in range(1850, 2051) if of_year(year).supply[Tile.COAL] >= COAL_WINDS_DOWN
    )
    constructions = Constructions(flat_map())
    build(constructions, (5, 5), BuildingKind.MINE, 2)
    build(constructions, (6, 9), BuildingKind.MINE, 2)
    build(constructions, (6, 12), BuildingKind.MINE, 1)
    growth = Growth(constructions, only(UNLIKELY_MINES), start_year=year - 1)

    for _ in range(12):
        growth.month(np.random.default_rng(0))

    assert int(growth.count(BuildingKind.MINE).sum()) == 3


def test_the_internet_ends_the_printing_works_mail_levels_put_up() -> None:
    before = orders_ended(BuildingKind.PRINTING_WORKS, 1994)

    after = orders_ended(BuildingKind.PRINTING_WORKS, 1995)

    assert (before, after) == (False, True)


def test_a_farming_level_puts_up_three_farms() -> None:
    orders = SUPPLY_ORDERS[Tile.FARMING]

    many = orders.draws(11)

    assert many == 3


def test_food_and_household_levels_put_up_one_small_works() -> None:
    food, household = SUPPLY_ORDERS[Tile.FOOD], SUPPLY_ORDERS[Tile.HOUSEHOLD]

    assert (food.draws(12), food.big) == (1, False)
    assert (household.draws(12), household.big) == (1, False)
