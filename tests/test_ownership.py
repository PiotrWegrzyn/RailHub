from dataclasses import replace

import numpy as np
import pytest

from builders import QUIET, flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.goods import MAKES, Good, Need
from railroads.sim.growth import Growth
from railroads.sim.ladders import FACTORIES, FARMS_CROWDED_OUT, GrowthRule
from railroads.sim.ledger import _Books
from railroads.sim.move import Move
from railroads.sim.ownership import (
    HOLD_MONTHS,
    LOT,
    PAYBACK_YEARS,
    SHARES,
    satisfaction_price,
)
from railroads.sim.railway import Railway
from railroads.sim.routes import build_station, lay_route, plan_route
from railroads.sim.tiles import Tiles, activate
from railroads.sim.trains import Stop
from railroads.sim.yearly import needs_of

WHEAT_A_MONTH = MAKES[BuildingKind.FARM][Good.WHEAT]


def grown(*placed: tuple[tuple[int, int], BuildingKind]) -> Growth:
    constructions = Constructions(flat_map())
    for cell, kind in placed:
        constructions.build(Building(cell, kind))
    growth = Growth(constructions, QUIET)
    growth.railway = Railway(constructions)
    return growth


def satisfied(
    growth: Growth,
    satisfaction: float = 1.0,
    kind: BuildingKind = BuildingKind.FARM,
    cell: tuple[int, int] = (5, 5),
) -> Growth:
    books = growth.ledger._books.setdefault(kind, _Books())
    at = books.place(np.array([np.ravel_multi_index(cell, growth.grid.shape)]))
    books.moods[:, at] = satisfaction
    books.seen[:, at] = 1.0
    return growth


def test_a_lot_of_shares_costs_its_part_of_payback_years_of_all_a_building_makes() -> None:
    growth = satisfied(grown(((5, 5), BuildingKind.FARM)))
    cash = growth.railway.finances.cash

    problem = growth.owners.buy((5, 5), BuildingKind.FARM)

    price = (
        12 * PAYBACK_YEARS * WHEAT_A_MONTH * growth.railway.market_price(Good.WHEAT) * LOT / SHARES
    )
    assert problem is None
    assert growth.owners.shares(BuildingKind.FARM)[5, 5] == LOT
    assert growth.railway.finances.cash == pytest.approx(cash - price)


@pytest.mark.parametrize(
    ("satisfaction", "factor"),
    [(0.0, 2 / 3), (0.5, 5 / 6), (1.0, 1.0), (1.5, 1.5), (2.0, 2.0), (3.0, 2.0)],
)
def test_shares_cost_more_the_more_satisfied_the_building_was_over_the_quarter(
    satisfaction: float, factor: float
) -> None:
    price = satisfaction_price(satisfaction)

    assert price == pytest.approx(factor)


def test_shares_sell_at_their_price_now_so_a_building_satisfied_since_earns_more() -> None:
    growth = satisfied(grown(((5, 5), BuildingKind.FARM)), 0.0)
    growth.owners.buy((5, 5), BuildingKind.FARM)
    paid = -growth.railway.finances.month["shares bought"]
    satisfied(growth, 1.0)
    growth._months += HOLD_MONTHS

    growth.owners.sell((5, 5), BuildingKind.FARM)

    assert growth.railway.finances.month["shares sold"] == pytest.approx(1.5 * paid)
    assert growth.owners.shares(BuildingKind.FARM)[5, 5] == 0


@pytest.mark.parametrize(
    ("placed", "kind", "problem"),
    [
        ([((5, 5), BuildingKind.HOUSE)], BuildingKind.HOUSE, "A house cannot be bought"),
        (
            [((5, 5), BuildingKind.MINE)],
            BuildingKind.MINE,
            "There are not 100 shares of the mines here left to buy",
        ),
    ],
)
def test_homes_cannot_be_bought_nor_more_than_stand_there(
    placed: list, kind: BuildingKind, problem: str
) -> None:
    growth = grown(*placed)
    growth.railway.finances.earn(1_000_000.0, "test")
    if kind == BuildingKind.MINE:
        growth.owners.own((5, 5), kind)

    said = growth.owners.buy((5, 5), kind)

    assert said == problem


def joined_with_owned_farm(shares: int, *houses: tuple[int, int]) -> Growth:
    constructions = Constructions(flat_map())
    growth = Growth(constructions, GrowthRule(trades=False))
    build_station(growth, (6, 3))
    build_station(growth, (6, 20))
    route = plan_route(constructions, (6, 3), (6, 20))
    assert route is not None
    lay_route(growth, route)
    growth.railway = Railway(constructions)
    growth.build(Building((6, 22), BuildingKind.FARM))
    for cell in houses:
        growth.build(Building(cell, BuildingKind.HOUSE))
    growth.owners.own((6, 22), BuildingKind.FARM, shares)
    return growth


@pytest.mark.parametrize("shares", [LOT, 3 * LOT, SHARES])
def test_a_station_hands_out_the_players_part_of_their_farm_and_earns_its_freight_too(
    shares: int,
) -> None:
    growth = joined_with_owned_farm(shares, (6, 21), (6, 21), (6, 21))

    growth.trade_goods()

    assert growth.last_trade.handed[(6, 20)][Good.WHEAT] == pytest.approx(
        WHEAT_A_MONTH * shares / SHARES
    )
    assert growth.railway.finances.so_far()["owned buildings"] > 0
    assert growth.railway.finances.so_far()["cargo"] > 0


def test_a_controlled_farm_reserving_its_goods_keeps_the_players_part_at_the_station() -> None:
    growth = joined_with_owned_farm(SHARES, (6, 21), (6, 21), (6, 21))
    problem = growth.owners.reserve((6, 22), BuildingKind.FARM, True)

    growth.trade_goods()

    goods = growth.railway.station_goods((6, 20))
    assert problem is None
    assert growth.last_trade.handed[(6, 20)].get(Good.WHEAT, 0.0) == 0.0
    assert goods.reserved[Good.WHEAT] == pytest.approx(WHEAT_A_MONTH)
    assert growth.railway.finances.so_far()["owned buildings"] > 0


def test_only_a_controlled_building_can_reserve_its_goods() -> None:
    growth = joined_with_owned_farm(5 * LOT)

    problem = growth.owners.reserve((6, 22), BuildingKind.FARM, True)

    assert problem == "Control 60% of a farm to reserve its goods"
    assert not growth.owners.reserves((6, 22), BuildingKind.FARM)


def test_reserved_goods_are_handed_out_again_once_control_is_lost() -> None:
    growth = joined_with_owned_farm(SHARES, (6, 21), (6, 21), (6, 21))
    growth.owners.reserve((6, 22), BuildingKind.FARM, True)
    growth.owners._shares[BuildingKind.FARM][6, 22] = 5 * LOT

    growth.trade_goods()

    assert growth.last_trade.handed[(6, 20)][Good.WHEAT] > 0


def test_the_players_own_goods_go_to_their_train_waiting_to_load_before_the_buildings() -> None:
    growth = joined_with_owned_farm(SHARES, (6, 21), (6, 21), (6, 21))
    railway = growth.railway
    railway.finances.earn(1_000_000.0, "test")
    train = railway.buy()
    assert train is not None
    train.stops = [Stop((6, 20), [Good.WHEAT], waits=[True]), Stop((6, 3))]
    railway.run(0.001)
    assert train.waiting > 0 and not train.path

    growth.trade_goods()
    railway.run(0.001)

    assert growth.last_trade.handed[(6, 20)].get(Good.WHEAT, 0.0) == 0.0
    assert train.cars[0].load == pytest.approx(WHEAT_A_MONTH)


def test_an_owned_farm_far_from_any_station_pays_the_player_nothing() -> None:
    constructions = Constructions(flat_map())
    growth = Growth(constructions, GrowthRule(trades=False))
    growth.railway = Railway(constructions)
    growth.build(Building((6, 10), BuildingKind.FARM))
    growth.build(Building((6, 11), BuildingKind.HOUSE))
    growth.owners.own((6, 10), BuildingKind.FARM)

    growth.trade_goods()

    assert not any(growth.railway.finances.month.values())


def test_a_crowded_out_farm_of_the_players_comes_down_with_their_shares() -> None:
    growth = grown(((5, 5), BuildingKind.FARM))
    growth.owners.own((5, 5), BuildingKind.FARM)
    neighbours = growth.constructions.tile_map.grid.neighbours(5, 5)
    for i in range(FARMS_CROWDED_OUT):
        growth.build(Building(neighbours[i % len(neighbours)], BuildingKind.HOUSE))

    growth._crowd_out()

    assert growth.count(BuildingKind.FARM).sum() == 0
    assert growth.owners.shares(BuildingKind.FARM).sum() == 0


def test_factories_merging_into_a_big_one_hand_their_owner_their_part_of_it() -> None:
    growth = grown(
        ((5, 5), BuildingKind.FACTORY),
        ((5, 6), BuildingKind.FACTORY),
        ((5, 6), BuildingKind.FACTORY),
    )
    growth.owners.own((5, 6), BuildingKind.FACTORY)

    growth._merged_after((5, 5), FACTORIES, BuildingKind.FACTORY)

    assert growth.count(BuildingKind.BIG_FACTORY)[5, 5] == 1
    assert growth.owners.shares(BuildingKind.BIG_FACTORY)[5, 5] == round(SHARES / 3)
    assert growth.owners.owned(BuildingKind.FACTORY).sum() == 0


def test_the_company_flies_its_flag_only_over_the_cells_where_it_owns_a_building() -> None:
    growth = grown(((5, 5), BuildingKind.FARM), ((5, 7), BuildingKind.FARM))

    growth.owners.buy((5, 7), BuildingKind.FARM)

    assert growth.owners.company == "The Trains Corp"
    assert growth.owners.cells() == [(5, 7)]


def test_the_players_farm_sells_its_goods_at_the_market_price_as_they_enter_the_station() -> None:
    growth = joined_with_owned_farm(SHARES)

    growth.trade_goods()

    sold = growth.railway.finances.so_far()["owned buildings"]
    assert sold == pytest.approx(WHEAT_A_MONTH * growth.railway.market_price(Good.WHEAT))
    assert growth.railway.finances.so_far().get("cargo", 0.0) == 0.0


@pytest.mark.parametrize("reserved", [False, True])
def test_what_the_players_farm_brings_into_a_station_counts_as_come_from_around(
    reserved: bool,
) -> None:
    growth = joined_with_owned_farm(SHARES)
    growth.owners.reserve((6, 22), BuildingKind.FARM, reserved)

    growth.trade_goods()

    came = growth.railway.station_goods((6, 20)).came(1)
    assert came[Good.WHEAT] == pytest.approx(WHEAT_A_MONTH)


@pytest.mark.parametrize(("months", "said"), [(HOLD_MONTHS - 1, "from 1855"), (HOLD_MONTHS, None)])
def test_shares_can_be_sold_only_five_years_after_they_were_bought(
    months: int, said: str | None
) -> None:
    growth = satisfied(grown(((5, 5), BuildingKind.FARM)))
    growth.owners.buy((5, 5), BuildingKind.FARM)
    growth._months += months

    problem = growth.owners.sell((5, 5), BuildingKind.FARM)

    assert problem is None if said is None else said in str(problem)


def test_shares_are_priced_by_the_buildings_own_satisfaction_not_the_rest_of_the_cell() -> None:
    growth = satisfied(grown(((5, 5), BuildingKind.FARM)), 1.0)
    growth.economy.months = [np.zeros(growth.economy.cells) for _ in range(3)]

    price = growth.owners.lot_price((5, 5), BuildingKind.FARM)

    assert price == pytest.approx(
        12 * PAYBACK_YEARS * WHEAT_A_MONTH * growth.railway.market_price(Good.WHEAT) * LOT / SHARES
    )


def test_a_building_that_never_traded_is_priced_as_fully_satisfied() -> None:
    growth = grown(((5, 5), BuildingKind.FARM))

    satisfaction = growth.ledger.satisfaction(
        BuildingKind.FARM, int(np.ravel_multi_index((5, 5), growth.grid.shape))
    )

    assert satisfaction == 1.0


@pytest.mark.parametrize("lot", [100, 200, 600])
def test_shares_are_bought_100_200_or_600_at_a_time_at_the_price_of_each_100(lot: int) -> None:
    growth = satisfied(grown(((5, 5), BuildingKind.FARM)))
    cash = growth.railway.finances.cash
    each = growth.owners.lot_price((5, 5), BuildingKind.FARM)

    growth.owners.buy((5, 5), BuildingKind.FARM, lot)

    assert growth.owners.shares(BuildingKind.FARM)[5, 5] == lot
    assert each is not None
    assert growth.railway.finances.cash == pytest.approx(cash - each * lot / LOT)


def test_no_more_shares_are_bought_than_are_left() -> None:
    growth = satisfied(grown(((5, 5), BuildingKind.FARM)))
    growth.railway.finances.earn(1_000_000.0, "test")
    growth.owners.own((5, 5), BuildingKind.FARM, 500)

    said = growth.owners.buy((5, 5), BuildingKind.FARM, 600)

    assert said == "There are not 600 shares of the farms here left to buy"
    assert growth.owners.shares(BuildingKind.FARM)[5, 5] == 500


@pytest.mark.parametrize(("shares", "controls"), [(599, False), (600, True)])
def test_the_player_controls_a_building_from_sixty_percent_of_its_shares(
    shares: int, controls: bool
) -> None:
    growth = grown(((5, 5), BuildingKind.FARM))
    growth.owners.own((5, 5), BuildingKind.FARM, shares)

    held = growth.owners.controls((5, 5), BuildingKind.FARM), growth.owners.controls_any((5, 5))

    assert held == (controls, controls)


def test_the_flags_mark_every_cell_owned_and_whether_the_player_controls_it() -> None:
    growth = grown(((5, 5), BuildingKind.FARM), ((7, 7), BuildingKind.FARM))
    growth.owners.own((5, 5), BuildingKind.FARM, 600)
    growth.owners.own((7, 7), BuildingKind.FARM, 100)

    flags = growth.owners.flags()

    assert flags == [((5, 5), True), ((7, 7), False)]


def test_the_flags_follow_shares_bought_after_they_were_last_asked_for() -> None:
    growth = grown(((5, 5), BuildingKind.FARM), ((7, 7), BuildingKind.FARM))
    growth.owners.own((5, 5), BuildingKind.FARM, 100)
    growth.owners.flags()

    growth.owners.own((5, 5), BuildingKind.FARM, 500)
    growth.owners.own((7, 7), BuildingKind.FARM, 100)

    assert growth.owners.flags() == [((5, 5), True), ((7, 7), False)]


def test_no_farm_takes_limestone_before_the_ore_and_stone_demand_tile_opens_it() -> None:
    activate(Tiles.until(1812))

    needs = needs_of(BuildingKind.FARM, 1812)

    assert Need.LIMESTONE not in needs


def test_selling_old_shares_keeps_those_bought_lately_held_back_when_a_building_goes() -> None:
    growth = grown(((5, 5), BuildingKind.BAKERY), ((5, 5), BuildingKind.BAKERY))
    growth.railway.finances.cash = 1e9
    owners = growth.owners
    owners.buy((5, 5), BuildingKind.BAKERY, 600)
    growth._months += HOLD_MONTHS
    owners.sell((5, 5), BuildingKind.BAKERY, 600)
    owners.buy((5, 5), BuildingKind.BAKERY, 600)

    owners.lose((5, 5), BuildingKind.BAKERY, 1)

    assert int(owners.shares(BuildingKind.BAKERY)[5, 5]) == 600
    assert owners.sellable((5, 5), BuildingKind.BAKERY) == 0


def test_shares_bought_lately_stay_held_back_once_land_is_bought() -> None:
    growth = satisfied(grown(((5, 5), BuildingKind.FARM)))
    growth.owners.buy((5, 5), BuildingKind.FARM)
    grid = growth.grid
    move = Move(grid, replace(grid, rows=grid.rows + 2, cols=grid.cols + 3), 2, 3)
    wider = Growth(Constructions(flat_map(grid=move.new)), QUIET)
    wider.build(Building((7, 8), BuildingKind.FARM))

    wider.owners.take_moved(growth.owners, move)

    assert int(wider.owners.shares(BuildingKind.FARM)[7, 8]) == LOT
    assert wider.owners.sellable((7, 8), BuildingKind.FARM) == 0
