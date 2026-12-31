import numpy as np
import pytest

from builders import boards_with, flat_map, joined_stations, open_boards
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.goods import MAKES, Good, Need
from railroads.sim.growth import Growth
from railroads.sim.ladders import PASSENGERS_PER_POINT, GrowthRule
from railroads.sim.points import Points
from railroads.sim.railway import Railway
from railroads.sim.routes import build_station, lay_route, plan_route
from railroads.sim.tiles import Tile, activate
from railroads.sim.trade import input_stock

A_HOUSE = PASSENGERS_PER_POINT[Points.POPULATION]


def close_stations() -> tuple[Growth, Railway]:
    constructions = Constructions(flat_map())
    growth = Growth(constructions, GrowthRule(trades=False))
    build_station(growth, (6, 10))
    build_station(growth, (6, 13))
    railway = Railway(constructions)
    railway.levels = {(6, 10): 2, (6, 13): 2}
    growth.railway = railway
    return growth, railway


def put_up(growth: Growth, cell: tuple[int, int], houses: int) -> None:
    for _ in range(houses):
        growth.build(Building(cell, BuildingKind.HOUSE))


def test_stations_whose_rings_overlap_each_count_every_building_in_their_own_ring() -> None:
    growth, railway = close_stations()
    put_up(growth, (6, 11), 2)
    put_up(growth, (6, 8), 1)
    put_up(growth, (6, 15), 3)

    growth.trade_goods()

    passengers = {
        station: railway.station_demand(station).capacity[Need.PASSENGERS]
        for station in railway.stations()
    }
    assert passengers == {
        (6, 10): pytest.approx(A_HOUSE * 3),
        (6, 13): pytest.approx(A_HOUSE * 5),
    }


def test_a_raised_station_counts_the_buildings_in_its_wider_ring() -> None:
    growth, railway = close_stations()
    put_up(growth, (6, 7), 4)
    growth.trade_goods()
    before = railway.station_demand((6, 10)).capacity.get(Need.PASSENGERS)
    railway.levels[(6, 10)] = 3

    growth.trade_goods()

    assert before is None
    assert railway.station_demand((6, 10)).capacity[Need.PASSENGERS] == pytest.approx(A_HOUSE * 4)


def test_the_cells_in_reach_are_every_cell_any_station_hands_goods_out_to() -> None:
    growth, _ = close_stations()
    grid = growth.grid

    growth.trade_goods()

    reached = set(grid.within((6, 10), 2)) | set(grid.within((6, 13), 2))
    assert growth.station_trade.in_reach == reached


def test_goods_buildings_hand_out_on_their_own_by_a_station_earn_the_player_nothing() -> None:
    growth, railway = joined_stations()
    growth.build(Building((6, 21), BuildingKind.HOUSE))
    growth.build(Building((6, 22), BuildingKind.FARM))

    growth.trade_goods()

    assert railway.finances.so_far()["cargo"] == 0.0
    assert railway.station_goods((6, 20)).stockpile.get(Good.WHEAT, 0.0) == pytest.approx(
        MAKES[BuildingKind.FARM][Good.WHEAT] * 8 / 21
    )


def food_wanted_with_a_farm_at(farm: tuple[int, int] | None) -> float:
    growth, railway = joined_stations()
    growth.build(Building((6, 21), BuildingKind.HOUSE))
    if farm is not None:
        growth.build(Building(farm, BuildingKind.FARM))
    growth.trade_goods()
    return railway.station_demand((6, 20)).capacity.get(Need.FOOD, 0.0)


def test_a_station_wants_more_food_the_less_the_farms_around_could_hand_its_houses() -> None:
    farms = [(6, 22), (6, 25), None]

    wanted = [food_wanted_with_a_farm_at(farm) for farm in farms]

    assert wanted[0] < wanted[1] < wanted[2]


@pytest.mark.parametrize(("stocked", "wanted"), [(0.0, True), (None, False)])
def test_a_processor_stocked_up_on_an_input_adds_no_demand_for_it_at_the_station(
    stocked: float | None, wanted: bool
) -> None:
    growth, railway = joined_stations()
    growth.build(Building((6, 21), BuildingKind.STEEL_MILL))
    cell = growth.constructions.tile_map.grid.shape[1] * 6 + 21
    full = input_stock(BuildingKind.STEEL_MILL, Need.COAL, growth.year)
    growth.economy.stock[(BuildingKind.STEEL_MILL, Need.COAL)][cell] = (
        full if stocked is None else stocked
    )

    growth.station_trade.measure_demand((6, 20))

    capacity = railway.station_demand((6, 20)).capacity
    assert (capacity.get(Need.COAL, 0.0) > 0) == wanted


def test_a_station_about_to_be_built_counts_the_points_of_the_buildings_it_would_hand_out_to() -> (
    None
):
    growth = Growth(Constructions(flat_map()), GrowthRule(trades=False))
    put_up(growth, (6, 11), 2)
    put_up(growth, (6, 14), 4)

    preview = growth.station_trade.preview((6, 10))

    kind, many, points, value = preview.reached[0]
    assert (kind, many) == (BuildingKind.HOUSE, 2)
    assert (points, value) == growth.rule.points[BuildingKind.HOUSE]
    assert len(preview.reached) == 1


def wheat_gathered_beside_a_farm(houses: int) -> float:
    growth = Growth(Constructions(flat_map()), GrowthRule(trades=False))
    growth.build(Building((6, 12), BuildingKind.FARM))
    put_up(growth, (6, 11), houses)
    growth.trade_goods()
    return growth.station_trade.preview((6, 10)).gathers.get(Good.WHEAT, 0.0)


def test_a_station_about_to_be_built_would_gather_only_what_the_buildings_around_left_over() -> (
    None
):
    alone = wheat_gathered_beside_a_farm(houses=0)

    eaten = wheat_gathered_beside_a_farm(houses=3)

    assert alone == pytest.approx(MAKES[BuildingKind.FARM][Good.WHEAT])
    assert 0 < eaten < alone


def food_short_beside_houses(farm: bool) -> float:
    growth = Growth(Constructions(flat_map()), GrowthRule(trades=False))
    put_up(growth, (6, 11), 3)
    if farm:
        growth.build(Building((6, 12), BuildingKind.FARM))
    growth.trade_goods()
    return growth.station_trade.preview((6, 10)).short[Need.FOOD]


def test_a_station_about_to_be_built_shows_what_the_buildings_around_are_still_short_of() -> None:
    hungry = food_short_beside_houses(farm=False)

    fed = food_short_beside_houses(farm=True)

    assert 0 < fed < hungry


def test_a_station_about_to_be_built_shows_the_first_month_it_then_has() -> None:
    growth, railway = joined_stations()
    for cell in ((8, 10), (9, 11), (10, 12)):
        growth.build(Building(cell, BuildingKind.FARM))
    put_up(growth, (8, 12), 4)
    growth.trade_goods()
    site = (9, 12)
    preview = growth.station_trade.preview(site)

    build_station(growth, site)
    route = plan_route(growth.constructions, site, (6, 20))
    assert route is not None
    lay_route(growth, route)
    growth.trade_goods()

    trade = growth.last_trade
    assert trade is not None
    travellers = growth.station_trade.travellers_in(growth.station_trade.inner_ring(site))
    had = {**trade.gathered[site], **{good: n for good, n in travellers.items() if n}}
    capacity = {need: n for need, n in railway.station_demand(site).capacity.items() if n}
    assert preview.gathers == pytest.approx(had)
    assert {need: n for need, n in preview.short.items() if n} == pytest.approx(capacity)


def test_a_station_about_to_be_built_tells_what_is_left_once_the_works_used_up_their_stock() -> (
    None
):
    growth = Growth(Constructions(flat_map()), GrowthRule(trades=False))
    growth.build(Building((6, 12), BuildingKind.SAWMILL))
    growth.build(Building((6, 13), BuildingKind.FARM))
    held = input_stock(BuildingKind.SAWMILL, Need.LOGS, growth.year)
    growth.economy.stock[(BuildingKind.SAWMILL, Need.LOGS)][6 * growth.grid.cols + 12] = held
    growth.trade_goods()

    preview = growth.station_trade.preview((6, 10))

    assert preview.gathers[Good.PLANKS] > 0
    assert preview.later[Good.PLANKS] == 0.0
    assert Good.WHEAT not in preview.later


def test_a_station_about_to_be_built_changes_nothing_by_being_looked_at() -> None:
    looked, left = joined_stations()[0], joined_stations()[0]
    for growth in (looked, left):
        growth.build(Building((8, 10), BuildingKind.FARM))
        growth.build(Building((8, 11), BuildingKind.BAKERY))
        growth.trade_goods()

    looked.station_trade.preview((9, 11))
    for growth in (looked, left):
        growth.trade_goods()

    assert looked.last_trade is not None and left.last_trade is not None
    assert looked.last_trade.gathered == left.last_trade.gathered
    stock = [growth.economy.stock[(BuildingKind.BAKERY, Need.WHEAT)] for growth in (looked, left)]
    assert np.array_equal(*stock)


def test_a_station_standing_shows_what_it_gathered_last_month() -> None:
    growth, _ = joined_stations()
    growth.build(Building((4, 3), BuildingKind.FARM))
    growth.trade_goods()
    trade = growth.last_trade
    assert trade is not None

    preview = growth.station_trade.preview((6, 3))

    assert preview.gathers[Good.WHEAT] == pytest.approx(trade.gathered[(6, 3)][Good.WHEAT])


def test_a_station_standing_reaches_as_far_as_its_own_reach_goes() -> None:
    growth = Growth(Constructions(flat_map()), GrowthRule(trades=False))
    put_up(growth, (6, 11), 2)
    put_up(growth, (6, 14), 4)

    preview = growth.station_trade.preview((6, 10), hand_out=4)

    assert {kind: many for kind, many, _, _ in preview.reached} == {BuildingKind.HOUSE: 6}


def test_a_station_reaches_out_from_its_platforms_as_well() -> None:
    growth = Growth(Constructions(flat_map()), GrowthRule(trades=False))
    put_up(growth, (6, 11), 2)
    put_up(growth, (6, 14), 4)

    preview = growth.station_trade.preview((6, 10), platforms=((6, 13),))

    assert {kind: many for kind, many, _, _ in preview.reached} == {BuildingKind.HOUSE: 6}


def test_a_processor_keeps_as_much_more_input_in_stock_once_its_demand_tile_goes_up() -> None:
    activate(open_boards())
    before = input_stock(BuildingKind.STEEL_MILL, Need.COAL, 1900)

    activate(boards_with(wanted={Tile.COAL: 2.0}))
    after = input_stock(BuildingKind.STEEL_MILL, Need.COAL, 1900)

    assert after > before


def test_a_station_knows_how_much_of_what_it_wants_the_homes_around_want() -> None:
    growth, railway = joined_stations()
    put_up(growth, (6, 21), 2)
    growth.build(Building((6, 19), BuildingKind.BAKERY))

    growth.trade_goods()

    demand = railway.station_demand((6, 20))
    homes, others = demand.wanted_by(Good.WHEAT)
    assert homes == pytest.approx(demand.capacity[Need.FOOD])
    assert others == pytest.approx(demand.capacity[Need.WHEAT])
    assert 0.0 < demand.homes[Need.PASSENGERS] < 1.0
