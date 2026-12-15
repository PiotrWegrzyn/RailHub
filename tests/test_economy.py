import numpy as np
import pytest
from trading import STATION, counts, flat, holding, make_map, position

from railroads.sim import economy as economy_module
from railroads.sim.clock import QUARTER, START_YEAR
from railroads.sim.constructions import BuildingKind
from railroads.sim.economy import Economy
from railroads.sim.events import make_factor
from railroads.sim.goods import (
    BONUS_PART,
    BUTCHER_MOST,
    HOME_MUSTS,
    MAKES,
    PIPELINE,
    PLANT_BURNS,
    RECIPES,
    Good,
    Need,
    meat_from,
    price_of,
)
from railroads.sim.ladders import LOGGING_CAMPS, MINES
from railroads.sim.steps import finish
from railroads.sim.tilemap import TileMap
from railroads.sim.tiles import DROPS, Tiles, activate, of_year
from railroads.sim.trade import (
    BONUS_PER_GOOD,
    COLLECTION_RADIUS,
    SCARCE_WORTH,
    OwnedShare,
    Satisfaction,
    StationOrder,
    levels_of,
)
from railroads.sim.yearly import makes_of, needs_of, weights_of

FARM_MONTH = makes_of(BuildingKind.FARM, START_YEAR)[Good.WHEAT]
HOUSE_NEEDS = needs_of(BuildingKind.HOUSE, START_YEAR)
HOUSE_FOOD = HOUSE_NEEDS[Need.FOOD]
HOUSE_MUST = HOUSE_FOOD - BONUS_PART[(BuildingKind.HOUSE, Need.FOOD)]
HOUSE_GOODS = {
    Need.FOOD: "FISH",
    Need.HEATING: "COAL",
    Need.MATERIALS: "BRICKS",
    Need.COMMON: "POTS",
    Need.FUEL: "FUEL",
}


def level_at(economy: Economy, trade: object, cell: tuple[int, int], kind: BuildingKind) -> int:
    return int(trade.levels((kind,))[position(trade, economy, cell)])  # type: ignore[attr-defined]


def eaten_at(economy: Economy, trade: object, cell: tuple[int, int]) -> float:
    eaten, _ = trade.goods_got[(BuildingKind.HOUSE, Need.FOOD)]  # type: ignore[attr-defined]
    return float(eaten[position(trade, economy, cell)])


def made_at(
    economy: Economy, trade: object, cell: tuple[int, int], kind: BuildingKind, good: Good
) -> float:
    made, _ = trade.goods_gave[(kind, good)]  # type: ignore[attr-defined]
    return float(made[position(trade, economy, cell)])


def house_musts(times: dict[Need, float] | None = None) -> dict[str, float]:
    """Goods meeting all a house must have but work, which no station brings, or so many times
    that of some needs."""
    times = times or {}
    return {
        HOUSE_GOODS[need]: amount * times.get(need, 1.0)
        for need, amount in HOME_MUSTS[BuildingKind.HOUSE].items()
        if need != Need.WORK
    }


def employed_house(monkeypatch: pytest.MonkeyPatch, tile_map: TileMap, times: float = 1.0) -> dict:
    """A house at (8, 9) beside a works there making so many times the work it must have."""
    work = HOME_MUSTS[BuildingKind.HOUSE][Need.WORK] * times
    monkeypatch.setattr(economy_module, "WORK_MADE", {BuildingKind.RAILWAY_WORKS: work})
    return counts(
        tile_map, ((8, 9), BuildingKind.HOUSE, 1), ((8, 9), BuildingKind.RAILWAY_WORKS, 1)
    )


@pytest.mark.parametrize(
    ("house", "share"), [((8, 4), 1.0), ((8, 5), 13 / 21), ((8, 6), 8 / 21), ((8, 8), 3 / 21)]
)
def test_a_house_takes_less_of_a_farms_month_the_further_off_it_is_by_fibonacci_shares(
    house: tuple[int, int], share: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, (house, BuildingKind.HOUSE, 3), ((8, 4), BuildingKind.FARM, 1))

    trade = economy.trade(placed)

    assert eaten_at(economy, trade, house) == pytest.approx(share * FARM_MONTH)


@pytest.mark.parametrize(("house", "share"), [((8, 10), 1 / 21), ((8, 11), 0.0)])
def test_a_house_six_cells_from_a_farm_takes_a_21st_of_its_month_and_one_further_none(
    house: tuple[int, int], share: float
) -> None:
    tile_map = make_map(size=24)
    economy = Economy(tile_map)
    placed = counts(tile_map, (house, BuildingKind.HOUSE, 3), ((8, 4), BuildingKind.FARM, 1))

    trade = economy.trade(placed)

    assert eaten_at(economy, trade, house) == pytest.approx(share * FARM_MONTH)


@pytest.mark.parametrize(("house", "warmed"), [((8, 12), True), ((8, 13), False)])
def test_a_power_plant_warms_houses_by_wire_up_to_eight_cells_away_and_no_further(
    house: tuple[int, int], warmed: bool
) -> None:
    tile_map = make_map(size=24)
    economy = Economy(tile_map)
    economy.year = 1950
    economy.stock[(BuildingKind.POWER_PLANT, Need.COAL)][flat(economy, (8, 4))] = 100.0
    placed = counts(tile_map, (house, BuildingKind.HOUSE, 1), ((8, 4), BuildingKind.POWER_PLANT, 1))

    trade = economy.trade(placed)

    burned, _ = trade.goods_got[(BuildingKind.HOUSE, Need.HEATING)]
    assert (burned[position(trade, economy, house)] > 0) == warmed


def test_houses_two_cells_from_a_power_plant_take_all_of_its_month_they_want() -> None:
    tile_map = make_map(size=24)
    economy = Economy(tile_map)
    economy.year = 1950
    economy.stock[(BuildingKind.POWER_PLANT, Need.COAL)][flat(economy, (8, 4))] = PLANT_BURNS[
        BuildingKind.POWER_PLANT
    ][1]
    placed = counts(
        tile_map, ((8, 6), BuildingKind.HOUSE, 1000), ((8, 4), BuildingKind.POWER_PLANT, 1)
    )

    trade = economy.trade(placed)

    made = made_at(economy, trade, (8, 4), BuildingKind.POWER_PLANT, Good.ELECTRICITY)
    assert made == pytest.approx(makes_of(BuildingKind.POWER_PLANT, 1950)[Good.ELECTRICITY])


def test_farms_feed_the_nearer_house_first_and_the_farther_one_only_its_share() -> None:
    tile_map = make_map(size=24)
    economy = Economy(tile_map)
    placed = counts(
        tile_map,
        ((8, 4), BuildingKind.FARM, 4),
        ((8, 5), BuildingKind.HOUSE, 1),
        ((8, 9), BuildingKind.HOUSE, 1),
    )

    trade = economy.trade(placed)

    assert eaten_at(economy, trade, (8, 5)) == pytest.approx(HOUSE_FOOD)
    assert eaten_at(economy, trade, (8, 9)) == pytest.approx(2 / 21 * 4 * FARM_MONTH)


def test_nothing_a_farm_hands_out_is_lost_on_the_way() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 4), BuildingKind.FARM, 1), ((8, 8), BuildingKind.HOUSE, 3))

    trade = economy.trade(placed)

    gave, _ = trade.goods_gave[(BuildingKind.FARM, Good.WHEAT)]
    assert gave[position(trade, economy, (8, 4))] == pytest.approx(eaten_at(economy, trade, (8, 8)))
    assert 0 < eaten_at(economy, trade, (8, 8)) < FARM_MONTH


def test_buildings_hand_out_their_own_goods_before_a_station_hands_out_what_trains_brought() -> (
    None
):
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1), ((8, 9), BuildingKind.FARM, 2))

    trade = economy.trade(placed, holding(BREAD=20.0))

    assert eaten_at(economy, trade, (8, 9)) == pytest.approx(HOUSE_FOOD)
    assert trade.handed_for[STATION] == {}
    assert trade.local[Need.FOOD][position(trade, economy, (8, 9))] == pytest.approx(HOUSE_FOOD)


def test_a_station_hands_out_only_what_the_buildings_around_left_short() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 2), ((8, 9), BuildingKind.FARM, 1))

    trade = economy.trade(placed, holding(BREAD=50.0))

    assert trade.handed_for[STATION] == {
        (Need.FOOD, Good.BREAD): pytest.approx(2 * HOUSE_FOOD - FARM_MONTH)
    }


def test_a_station_feeds_the_nearest_house_first_however_satisfied_it_was() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    near, far = (8, 11), (8, 7)
    placed = counts(tile_map, (near, BuildingKind.HOUSE, 1), (far, BuildingKind.HOUSE, 1))
    economy.levels[flat(economy, near)] = Satisfaction.THRIVING
    economy.levels[flat(economy, far)] = Satisfaction.UNSATISFIED

    trade = economy.trade(placed, holding(BREAD=HOUSE_MUST))

    assert eaten_at(economy, trade, near) == pytest.approx(HOUSE_MUST)
    assert eaten_at(economy, trade, far) == 0.0


def test_a_station_shares_out_among_houses_as_near_by_how_short_they_are() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 11), BuildingKind.HOUSE, 1), ((8, 9), BuildingKind.HOUSE, 3))

    trade = economy.trade(placed, holding(BREAD=2 * HOUSE_FOOD))

    assert eaten_at(economy, trade, (8, 11)) == pytest.approx(HOUSE_FOOD / 2)
    assert eaten_at(economy, trade, (8, 9)) == pytest.approx(3 * HOUSE_FOOD / 2)


def test_a_station_hands_out_the_freight_it_gathered_to_the_buildings_around_it() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))
    order = StationOrder(
        {}, dict.fromkeys(Good, 100.0), delivery=COLLECTION_RADIUS, stockpile={Good.WHEAT: 50.0}
    )

    trade = economy.trade(placed, {STATION: order})

    assert eaten_at(economy, trade, (8, 9)) == pytest.approx(HOUSE_FOOD)
    assert trade.handed[STATION] == {Good.WHEAT: pytest.approx(HOUSE_FOOD)}


def test_a_farm_is_as_satisfied_as_the_share_of_its_wheat_that_was_taken() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 4), BuildingKind.FARM, 1), ((8, 6), BuildingKind.HOUSE, 5))

    trade = economy.trade(placed)

    share = trade.share((BuildingKind.FARM,))[position(trade, economy, (8, 4))]
    assert share == pytest.approx(8 / 21)


def test_a_station_gathers_only_what_the_buildings_around_left() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.FARM, 4), ((8, 8), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, {STATION: StationOrder({}, dict.fromkeys(Good, 100.0))})

    assert eaten_at(economy, trade, (8, 8)) == pytest.approx(HOUSE_FOOD)
    assert trade.gathered[STATION] == {Good.WHEAT: pytest.approx(4 * FARM_MONTH - HOUSE_FOOD)}
    assert trade.handed_for[STATION] == {}


@pytest.mark.parametrize(
    ("share", "gathered"), [(0.0, 0.0), (0.5, 0.5 * FARM_MONTH), (1.0, FARM_MONTH)]
)
def test_a_station_hands_out_the_players_share_of_a_farm_they_own_as_if_a_train_brought_it(
    share: float, gathered: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.FARM, 1), ((8, 9), BuildingKind.HOUSE, 5))
    owned = counts(tile_map, ((8, 9), BuildingKind.FARM, 1))[BuildingKind.FARM].ravel()
    owners = {BuildingKind.FARM: OwnedShare(owned.astype(np.float64), share)}

    trade = economy.trade(
        placed, {STATION: StationOrder({}, dict.fromkeys(Good, 100.0))}, owned=owners
    )

    assert trade.owned_brought[STATION].get(Good.WHEAT, 0.0) == pytest.approx(gathered)
    assert trade.handed[STATION].get(Good.WHEAT, 0.0) == pytest.approx(gathered)
    assert eaten_at(economy, trade, (8, 9)) == pytest.approx(FARM_MONTH)


@pytest.mark.parametrize(
    ("room", "level"), [(2.0, Satisfaction.SHORT), (100.0, Satisfaction.THRIVING)]
)
def test_a_farm_is_as_satisfied_as_the_share_of_its_wheat_a_station_takes(
    room: float, level: Satisfaction
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.FARM, 1))

    trade = economy.trade(placed, {STATION: StationOrder({}, dict.fromkeys(Good, room))})

    assert level_at(economy, trade, (8, 9), BuildingKind.FARM) == level


@pytest.mark.parametrize(
    ("planks", "steel", "goods"), [(0.0, 9.0, 0.0), (2.0, 9.0, 2.0), (9.0, 2.0, 4.0)]
)
def test_a_factory_makes_only_as_much_as_its_planks_and_steel_allow(
    planks: float, steel: float, goods: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1855
    placed = counts(tile_map, ((8, 8), BuildingKind.FACTORY, 1))

    trade = economy.trade(placed, holding(100.0, PLANKS=planks, STEEL=steel))

    assert trade.gave[BuildingKind.FACTORY][position(trade, economy, (8, 8))] == pytest.approx(
        goods
    )


@pytest.mark.parametrize(
    ("share", "level"),
    [
        (0.0, Satisfaction.UNSATISFIED),
        (0.2, Satisfaction.SHORT),
        (0.49, Satisfaction.SHORT),
        (0.5, Satisfaction.CONTENT),
        (0.99, Satisfaction.CONTENT),
        (1.0, Satisfaction.THRIVING),
    ],
)
def test_satisfaction_goes_by_the_share_met(share: float, level: Satisfaction) -> None:
    levels = levels_of(np.array([share]))

    assert levels[0] == level


def test_logging_camps_only_grow_at_the_edge_of_a_forest() -> None:
    weights = LOGGING_CAMPS.land.weights(make_map())

    assert weights[2, 4] > 0
    assert weights[2, 5] == 0


def test_mines_like_hills_beside_mountains_best() -> None:
    weights = MINES.land.weights(make_map())

    assert weights[8, 10] > 2 * weights[8, 9]


def test_a_steel_mill_makes_nothing_with_nowhere_for_its_steel_and_keeps_its_inputs() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.STEEL_MILL, 1))

    trade = economy.trade(placed, holding(COAL=10.0, IRON=12.0))

    made, _ = trade.goods_gave[(BuildingKind.STEEL_MILL, Good.STEEL)]
    assert made[position(trade, economy, (8, 8))] == 0.0
    assert economy.stock[(BuildingKind.STEEL_MILL, Need.COAL)][flat(economy, (8, 8))] == 10.0
    assert economy.stock[(BuildingKind.STEEL_MILL, Need.IRON)][flat(economy, (8, 8))] == 12.0


def test_two_and_a_half_coal_and_a_quarter_more_than_one_iron_ore_make_one_steel() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.STEEL_MILL, 1))

    trade = economy.trade(placed, holding(100.0, COAL=2.5, IRON=1.25))

    assert trade.gathered[STATION][Good.STEEL] == pytest.approx(1.0)
    assert economy.stock[(BuildingKind.STEEL_MILL, Need.COAL)][flat(economy, (8, 8))] == 0.0


def test_inputs_wait_in_a_stockpile_of_three_months_until_the_other_input_comes() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.STEEL_MILL, 1))

    for _ in range(3):
        economy.trade(placed, holding(COAL=100.0))

    assert economy.stock[(BuildingKind.STEEL_MILL, Need.COAL)][flat(economy, (8, 8))] == 225.0


def test_nine_fruit_and_three_steel_make_thirty_cans() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.stock[(BuildingKind.FOOD_PLANT, Need.FRUIT)][flat(economy, (8, 8))] = 9.0
    economy.stock[(BuildingKind.FOOD_PLANT, Need.STEEL)][flat(economy, (8, 8))] = 3.0
    placed = counts(tile_map, ((8, 8), BuildingKind.FOOD_PLANT, 1))

    trade = economy.trade(placed, {STATION: StationOrder({}, dict.fromkeys(Good, 100.0))})

    assert trade.gathered[STATION][Good.CANS] == pytest.approx(30.0)
    assert economy.stock[(BuildingKind.FOOD_PLANT, Need.FRUIT)][flat(economy, (8, 8))] == 0.0


def test_houses_eat_raw_fruit_as_food() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, holding(APPLES=20.0))

    eaten, needed = trade.goods_got[(BuildingKind.HOUSE, Need.FOOD)]
    at = position(trade, economy, (8, 9))
    assert eaten[at] == needed[at] == HOUSE_FOOD


def test_canneries_take_their_fruit_before_houses_eat_it() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1855
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1), ((8, 8), BuildingKind.FOOD_PLANT, 1))

    trade = economy.trade(placed, holding(APPLES=3.0))

    eaten, _ = trade.goods_got[(BuildingKind.HOUSE, Need.FOOD)]
    assert eaten[position(trade, economy, (8, 9))] == 0.0
    assert economy.stock[(BuildingKind.FOOD_PLANT, Need.FRUIT)][flat(economy, (8, 8))] == 3.0


@pytest.mark.parametrize(("year", "goods"), [(1842, 10.0), (1843, 0.0)])
def test_a_factory_works_on_planks_alone_until_steel_comes_with_its_era(
    year: int, goods: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = year
    placed = counts(tile_map, ((8, 8), BuildingKind.FACTORY, 1))

    trade = economy.trade(placed, holding(100.0, PLANKS=10.0))

    made = trade.gave[BuildingKind.FACTORY][position(trade, economy, (8, 8))]
    assert made == pytest.approx(goods)


def test_a_station_counts_what_it_hands_out_of_what_trains_brought_by_need() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 4))

    trade = economy.trade(placed, holding(WHEAT=5.0))

    assert trade.handed_for[STATION] == {(Need.FOOD, Good.WHEAT): 5.0}
    assert trade.handed[STATION] == {Good.WHEAT: 5.0}


def test_a_bakery_bakes_each_unit_of_wheat_into_three_of_bread() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.BAKERY, 1))

    trade = economy.trade(placed, holding(100.0, WHEAT=5.0))

    assert trade.gathered[STATION][Good.BREAD] == pytest.approx(15.0)
    assert economy.stock[(BuildingKind.BAKERY, Need.WHEAT)][flat(economy, (8, 9))] == 0.0


def test_bakeries_take_their_wheat_before_houses_eat_it_and_bread_feeds_houses() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1), ((8, 9), BuildingKind.BAKERY, 1))

    trade = economy.trade(placed, holding(WHEAT=2.0, BREAD=20.0))

    baked = 2.0 * 3
    assert economy.stock[(BuildingKind.BAKERY, Need.WHEAT)][flat(economy, (8, 8))] == pytest.approx(
        0.0
    )
    assert eaten_at(economy, trade, (8, 9)) == pytest.approx(HOUSE_FOOD)
    assert trade.handed_for[STATION][(Need.FOOD, Good.BREAD)] == pytest.approx(HOUSE_FOOD - baked)


@pytest.mark.parametrize(
    ("planks", "steel", "limit", "held"),
    [(2.0, 10.0, Need.PLANKS, 2.0), (40.0, 5.0, Need.STEEL, 5.0)],
)
def test_a_big_factory_makes_only_as_much_as_its_scarcer_of_planks_and_steel_allows(
    planks: float, steel: float, limit: Need, held: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1900
    placed = counts(tile_map, ((8, 8), BuildingKind.BIG_FACTORY, 1))

    trade = economy.trade(placed, holding(100.0, PLANKS=planks, STEEL=steel))

    made = trade.gave[BuildingKind.BIG_FACTORY][position(trade, economy, (8, 8))]
    assert made == pytest.approx(held / RECIPES[BuildingKind.BIG_FACTORY].per_unit[limit])


def test_farms_take_limestone_machinery_fertiliser_and_diesel_as_their_demand_tiles_open_them() -> (
    None
):
    activate(Tiles.until(1925))

    taken = [set(needs_of(BuildingKind.FARM, year)) for year in (1805, 1820, 1910, 1925)]

    assert taken == [
        set(),
        {Need.LIMESTONE},
        {Need.LIMESTONE, Need.MACHINERY, Need.FERTILISER},
        {Need.LIMESTONE, Need.MACHINERY, Need.FERTILISER, Need.FUEL},
    ]


@pytest.mark.parametrize(
    ("kind", "inputs", "made", "amount"),
    [
        (BuildingKind.BRICKWORKS, {"CLAY": 30.0}, Good.BRICKS, 10.0),
        (BuildingKind.BRICKWORKS, {"CLAY": 30.0, "COAL": 5.0}, Good.BRICKS, 20.0),
        (BuildingKind.BRICKWORKS, {"CLAY": 30.0, "LOGS": 5.0}, Good.BRICKS, 20.0),
        (BuildingKind.NITROGEN_WORKS, {"GAS": 30.0}, Good.FERTILISER, 30.0),
        (BuildingKind.TANNERY, {"CATTLE": 10.0}, Good.LEATHER, 20.0),
        (BuildingKind.SHOE_FACTORY, {"LEATHER": 6.0}, Good.SHOES, 5.0),
        (BuildingKind.GLASSWORKS, {"SAND": 15.0}, Good.GLASS, 0.0),
        (BuildingKind.GLASSWORKS, {"SAND": 15.0, "COAL": 10.0}, Good.GLASS, 10.0),
        (BuildingKind.GLASSWORKS, {"SAND": 15.0, "COAL": 10.0, "LIMESTONE": 5.0}, Good.GLASS, 20.0),
        (BuildingKind.TANNERY, {"CATTLE": 10.0, "LIMESTONE": 5.0}, Good.LEATHER, 40.0),
        (BuildingKind.PRINTING_WORKS, {"PAPER": 16.0}, Good.NEWSPAPERS, 80.0),
    ],
)
def test_new_works_turn_their_inputs_into_their_goods(
    kind: BuildingKind, inputs: dict[str, float], made: Good, amount: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), kind, 1))

    trade = economy.trade(placed, holding(100.0, **inputs))

    assert made_at(economy, trade, (8, 8), kind, made) == pytest.approx(amount)


def test_a_brewery_takes_its_hops_and_its_beer_quenches_houses() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1), ((8, 8), BuildingKind.BREWERY, 1))

    trade = economy.trade(placed, holding(HOPS=3.0, BEER=1.0))

    drunk, _ = trade.goods_got[(BuildingKind.HOUSE, Need.ALCOHOL)]
    assert drunk[position(trade, economy, (8, 9))] == HOUSE_NEEDS[Need.ALCOHOL]


@pytest.mark.parametrize(
    ("barrels", "coal", "beer"),
    [(0.0, 0.0, 4.0), (1.0, 0.0, 5.0), (0.0, 2.0, 6.0), (1.0, 2.0, 7.0), (9.0, 9.0, 8.0)],
)
def test_barrels_and_fuel_let_a_brewery_make_up_to_twice_the_beer_from_its_hops(
    barrels: float, coal: float, beer: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.BREWERY, 1))

    trade = economy.trade(placed, holding(100.0, HOPS=2.0, BARRELS=barrels, COAL=coal))

    made = trade.gathered[STATION].get(Good.BEER, 0.0)
    assert made == pytest.approx(beer)


def test_a_brewery_makes_no_beer_from_barrels_without_hops() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.BREWERY, 1))

    trade = economy.trade(placed, holding(100.0, BARRELS=10.0))

    assert trade.gathered[STATION].get(Good.BEER, 0.0) == 0.0


@pytest.mark.parametrize("feed", ["WHEAT", "MAIZE"])
@pytest.mark.parametrize(("amount", "times"), [(0.0, 1.0), (10.0, 1.5), (20.0, 2.0)])
def test_wheat_or_maize_lets_a_cattle_ranch_raise_up_to_twice_the_cattle(
    feed: str, amount: float, times: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.CATTLE_RANCH, 1))

    trade = economy.trade(placed, holding(100.0, **{feed: amount}))

    cattle = times * MAKES[BuildingKind.CATTLE_RANCH][Good.CATTLE]
    assert trade.gathered[STATION].get(Good.CATTLE, 0.0) == pytest.approx(cattle)


def test_flax_spins_into_clothes_like_wool_and_cotton() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.TEXTILE_MILL, 1))

    trade = economy.trade(placed, holding(100.0, FLAX=10.0))

    assert trade.gathered[STATION][Good.CLOTHES] == pytest.approx(4.0)


@pytest.mark.parametrize("animal", ["CATTLE", "PIGS", "CHICKENS", "SHEEP"])
def test_a_butcher_turns_any_animal_into_meat(animal: str) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.MEAT_FACTORY, 1))

    trade = economy.trade(placed, holding(100.0, **{animal: 4.0}))

    assert trade.gathered[STATION][Good.MEAT] == pytest.approx(4.0 * meat_from(Good[animal]))


def test_a_butcher_cuts_more_meat_from_an_animal_worth_more() -> None:
    animals = sorted((Good.CATTLE, Good.PIGS, Good.SHEEP, Good.CHICKENS), key=price_of)

    cuts = [meat_from(animal) for animal in animals]

    assert cuts == sorted(cuts)
    assert cuts[0] < cuts[-1]


@pytest.mark.parametrize(
    ("kind", "held", "made", "most", "need", "left"),
    [
        (BuildingKind.BAKERY, {"WHEAT": 48.0}, Good.BREAD, 70.0, Need.WHEAT, 48.0 - 70 / 3),
        (
            BuildingKind.MEAT_FACTORY,
            {"CATTLE": 60.0},
            Good.MEAT,
            BUTCHER_MOST,
            Need.CATTLE,
            60.0 - BUTCHER_MOST / meat_from(Good.CATTLE),
        ),
        (BuildingKind.DAIRY, {"MILK": 60.0}, Good.DAIRY, 70.0, Need.MILK, 13.8),
        (
            BuildingKind.FOOD_PLANT,
            {"APPLES": 80.0, "STEEL": 50.0},
            Good.CANS,
            200.0,
            Need.FRUIT,
            20.0,
        ),
        (
            BuildingKind.SAUSAGE_MAKER,
            {"MEAT": 80.0, "SALT": 50.0},
            Good.SAUSAGES,
            150.0,
            Need.MEAT,
            20.0,
        ),
    ],
)
def test_a_food_processor_makes_at_most_its_month_of_food_from_its_main_input(
    kind: BuildingKind, held: dict[str, float], made: Good, most: float, need: Need, left: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), kind, 1))

    trade = economy.trade(placed, holding(1000.0, **held))

    assert trade.gathered[STATION][made] == pytest.approx(most)
    assert economy.stock[(kind, need)][flat(economy, (8, 8))] == pytest.approx(left)


@pytest.mark.parametrize(
    ("kind", "need", "wheat"),
    [(BuildingKind.CATTLE_RANCH, Need.FEED, 20), (BuildingKind.SHEEP_FARM, Need.FEED, 11)],
)
def test_herds_eat_a_lot_of_wheat(kind: BuildingKind, need: Need, wheat: int) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), kind, 1))

    trade = economy.trade(placed, holding(WHEAT=200.0))

    eaten, needed = trade.goods_got[(kind, need)]
    at = position(trade, economy, (8, 9))
    assert eaten[at] == needed[at] == wheat


def test_pig_farms_eat_maize_as_feed() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.PIG_FARM, 1))

    trade = economy.trade(placed, holding(MAIZE=200.0))

    eaten, needed = trade.goods_got[(BuildingKind.PIG_FARM, Need.FEED)]
    at = position(trade, economy, (8, 9))
    assert eaten[at] == needed[at] == 20


def test_houses_eat_meat_as_food() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, holding(MEAT=20.0))

    eaten, _ = trade.goods_got[(BuildingKind.HOUSE, Need.FOOD)]
    assert eaten[position(trade, economy, (8, 9))] == HOUSE_FOOD


def test_houses_eat_maize_as_food() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, holding(MAIZE=20.0))

    eaten, _ = trade.goods_got[(BuildingKind.HOUSE, Need.FOOD)]
    assert eaten[position(trade, economy, (8, 9))] == HOUSE_FOOD


def test_stations_hand_out_the_most_valuable_food_first() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))
    order = StationOrder({Good.WHEAT: 20.0, Good.MEAT: 20.0}, dict.fromkeys(Good, 0.0))

    trade = economy.trade(placed, {STATION: order})

    assert trade.handed_for[STATION] == {(Need.FOOD, Good.MEAT): HOUSE_FOOD}


@pytest.mark.parametrize(("year", "planes"), [(1956, 1.0), (1957, 0.5)])
def test_aircraft_factories_want_electronics_once_their_era_comes(year: int, planes: float) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = year
    placed = counts(tile_map, ((8, 8), BuildingKind.PLANE_FACTORY, 1))

    held = holding(
        100.0,
        STEEL=3000.0,
        COPPER=300.0,
        FUEL=200.0,
        CHEMICALS=300.0,
        PLASTICS=300.0,
        CASTINGS=2000.0,
        MACHINERY=500.0,
        APPLIANCES=100.0,
        ELECTRONICS=100.0,
    )

    trade = economy.trade(placed, held)

    assert trade.gathered[STATION][Good.PLANES] == pytest.approx(planes)


@pytest.mark.parametrize("fuel", ["LOGS", "COAL"])
def test_houses_heat_with_logs_or_coal(fuel: str) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, holding(**{fuel: 2 * HOUSE_NEEDS[Need.HEATING]}))

    burned, _ = trade.goods_got[(BuildingKind.HOUSE, Need.HEATING)]
    assert burned[position(trade, economy, (8, 9))] == HOUSE_NEEDS[Need.HEATING]


@pytest.mark.parametrize(("years_before", "burns"), [(1, True), (0, False)])
def test_houses_stop_burning_logs_once_coal_demand_reaches_the_level_that_drops_them(
    years_before: int, burns: bool
) -> None:
    tile, level = DROPS[(Need.HEATING, Good.LOGS)]
    reached = next(year for year in range(START_YEAR, 2100) if of_year(year).demand[tile] >= level)
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = reached - years_before
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, holding(LOGS=100.0))

    burned, wanted = trade.goods_got[(BuildingKind.HOUSE, Need.HEATING)]
    at = position(trade, economy, (8, 9))
    assert burned[at] == (wanted[at] if burns else 0.0)


@pytest.mark.parametrize(
    ("kind", "need", "wanted"),
    [
        (BuildingKind.POWER_PLANT, Need.COAL, 150.0),
        (BuildingKind.DIESEL_POWER_PLANT, Need.FUEL, 600.0),
        (BuildingKind.GAS_POWER_PLANT, Need.GAS, 400.0),
    ],
)
def test_each_kind_of_power_plant_burns_only_its_own_fuel(
    kind: BuildingKind, need: Need, wanted: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1950
    placed = counts(tile_map, ((8, 9), kind, 1))

    trade = economy.trade(placed, holding(COAL=50.0, FUEL=50.0, GAS=50.0, OIL=50.0))

    burned, needed = trade.goods_got[(kind, need)]
    at = position(trade, economy, (8, 9))
    assert burned[at] == 50.0
    assert needed[at] == wanted


def test_bonus_goods_raise_a_fed_warm_and_furnished_house_past_full_satisfaction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = employed_house(monkeypatch, tile_map)

    trade = economy.trade(
        placed,
        holding(
            **house_musts(),
            BEER=HOUSE_NEEDS[Need.ALCOHOL],
            NEWSPAPERS=HOUSE_NEEDS[Need.NEWSPAPERS] / 2,
        ),
    )

    share = trade.share((BuildingKind.HOUSE,))[position(trade, economy, (8, 9))]
    assert share == pytest.approx(1 + BONUS_PER_GOOD * (1 + 0.5))
    assert level_at(economy, trade, (8, 9), BuildingKind.HOUSE) == Satisfaction.THRIVING


@pytest.mark.parametrize("need", list(HOME_MUSTS[BuildingKind.HOUSE]))
def test_a_house_takes_as_much_again_of_each_need_it_must_have_as_a_bonus(
    need: Need, monkeypatch: pytest.MonkeyPatch
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = employed_house(monkeypatch, tile_map, 2.0 if need == Need.WORK else 1.0)

    trade = economy.trade(placed, holding(**house_musts({need: 2.0})))

    share = trade.share((BuildingKind.HOUSE,))[position(trade, economy, (8, 9))]
    assert share == pytest.approx(1 + BONUS_PER_GOOD)


@pytest.mark.parametrize(
    "missing", [Need.WORK, Need.HEATING, Need.MATERIALS, Need.COMMON, Need.FUEL]
)
def test_a_fed_house_short_of_one_need_loses_that_needs_weight_of_its_satisfaction(
    missing: Need, monkeypatch: pytest.MonkeyPatch
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = employed_house(monkeypatch, tile_map, 0.0 if missing == Need.WORK else 1.0)
    weights = weights_of(BuildingKind.HOUSE, START_YEAR)

    trade = economy.trade(placed, holding(**house_musts({missing: 0.0})))

    share = trade.share((BuildingKind.HOUSE,))[position(trade, economy, (8, 9))]
    assert share == pytest.approx(1 - weights[missing] / sum(weights.values()))


@pytest.mark.parametrize("given", [{"BEER": 1.0}, {"LOGS": 3.0}, {"COAL": 3.0, "BEER": 1.0}])
def test_a_house_that_gets_no_food_is_unsatisfied_whatever_else_it_gets(given: dict) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, holding(**given))

    share = trade.share((BuildingKind.HOUSE,))[position(trade, economy, (8, 9))]
    assert share == 0.0
    assert level_at(economy, trade, (8, 9), BuildingKind.HOUSE) == Satisfaction.UNSATISFIED


def test_a_house_with_a_little_food_gets_its_beer_bonus_only_on_that_little() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))
    weights = weights_of(BuildingKind.HOUSE, START_YEAR)
    musts = HOME_MUSTS[BuildingKind.HOUSE]

    trade = economy.trade(
        placed,
        holding(
            FISH=musts[Need.FOOD] / 2, COAL=musts[Need.HEATING], BEER=HOUSE_NEEDS[Need.ALCOHOL]
        ),
    )

    share = trade.share((BuildingKind.HOUSE,))[position(trade, economy, (8, 9))]
    met = (weights[Need.FOOD] / 2 + weights[Need.HEATING]) / sum(weights.values())
    assert share == pytest.approx(met * (1 + BONUS_PER_GOOD))


def test_each_bonus_good_counts_what_the_economy_is_told_it_is_worth(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.bonus_per_good = 0.4
    placed = employed_house(monkeypatch, tile_map)

    trade = economy.trade(
        placed,
        holding(
            **house_musts(),
            BEER=HOUSE_NEEDS[Need.ALCOHOL],
            NEWSPAPERS=HOUSE_NEEDS[Need.NEWSPAPERS],
        ),
    )

    assert trade.share((BuildingKind.HOUSE,))[position(trade, economy, (8, 9))] == pytest.approx(
        1 + 0.4 * 2
    )


def test_a_station_full_of_one_good_still_gathers_another() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.FARM, 1))

    trade = economy.trade(placed, holding(100.0, COAL=100.0))

    assert trade.gathered[STATION][Good.WHEAT] > 0
    assert level_at(economy, trade, (8, 9), BuildingKind.FARM) == Satisfaction.THRIVING


def test_the_nearer_station_gathers_what_a_farm_made() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.FARM, 1))
    far = (8, 6)

    trade = economy.trade(
        placed,
        {
            STATION: StationOrder({}, dict.fromkeys(Good, 100.0)),
            far: StationOrder({}, dict.fromkeys(Good, 100.0)),
        },
    )

    assert trade.gathered[STATION] == {Good.WHEAT: pytest.approx(FARM_MONTH)}
    assert trade.gathered[far] == {}


def test_stations_as_near_to_a_farm_share_what_it_made_by_their_room() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.FARM, 1))
    other = (8, 8)

    trade = economy.trade(
        placed,
        {
            STATION: StationOrder({}, dict.fromkeys(Good, 100.0)),
            other: StationOrder({}, dict.fromkeys(Good, 100.0)),
        },
    )

    assert trade.gathered[STATION] == {Good.WHEAT: pytest.approx(FARM_MONTH / 2)}
    assert trade.gathered[other] == {Good.WHEAT: pytest.approx(FARM_MONTH / 2)}


def test_a_farther_station_gathers_what_a_full_nearer_one_has_no_room_for() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.FARM, 1))
    far = (8, 6)

    trade = economy.trade(
        placed,
        {
            STATION: StationOrder({}, dict.fromkeys(Good, 0.0)),
            far: StationOrder({}, dict.fromkeys(Good, 100.0)),
        },
    )

    assert trade.gathered[STATION] == {}
    assert trade.gathered[far] == {Good.WHEAT: pytest.approx(FARM_MONTH)}


def test_a_station_full_of_a_good_gathers_no_more_of_it() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.FARM, 1))

    trade = economy.trade(placed, holding(100.0, WHEAT=100.0))

    assert trade.gathered[STATION].get(Good.WHEAT, 0.0) == 0.0


@pytest.mark.parametrize(("planks", "times"), [(0.0, 1.0), (3.0, 1.5), (6.0, 2.0)])
def test_planks_for_pit_props_lets_a_mine_dig_up_to_twice_the_coal(
    planks: float, times: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.MINE, 1))

    trade = economy.trade(placed, holding(1000.0, PLANKS=planks))

    coal = MAKES[BuildingKind.MINE][Good.COAL]
    assert trade.gathered[STATION].get(Good.COAL, 0.0) == pytest.approx(times * coal)


def test_gasworks_make_town_gas_out_of_coal() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.GASWORKS, 1))

    trade = economy.trade(placed, holding(1000.0, COAL=15.0))

    assert trade.gathered[STATION][Good.GAS] == pytest.approx(30.0)


def test_food_taken_at_a_station_after_its_need_was_served_counts_for_the_next_month(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(economy_module, "STEP_SECONDS", -1.0)
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))
    steps = economy.trade_steps(placed)
    needs = [step for step in PIPELINE if isinstance(step, Need)]
    for _ in range(2 + needs.index(Need.FOOD) + 1):
        next(steps)
    late = {(BuildingKind.HOUSE, Need.FOOD): {flat(economy, (8, 9)): 4.0}}
    economy.taken = late

    finish(steps)

    assert economy.taken == late


@pytest.mark.parametrize("good", ["SHOES", "CLOTHES", "FURNITURE", "POTS"])
def test_any_common_good_meets_a_homes_need_for_common_goods(good: str) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, holding(**{good: 10.0}))

    got, wanted = trade.goods_got[(BuildingKind.HOUSE, Need.COMMON)]
    at = position(trade, economy, (8, 9))
    assert got[at] == wanted[at] == HOUSE_NEEDS[Need.COMMON]


@pytest.mark.parametrize(
    ("held", "juice"),
    [
        ({"APPLES": 2.0, "GLASS": 1.0}, 3.0),
        ({"APPLES": 2.0, "PLASTICS": 1.0}, 3.0),
        ({"APPLES": 2.0, "GLASS": 1.0, "REFINED_SUGAR": 5.0}, 4.5),
        ({"APPLES": 2.0, "PLASTICS": 1.0, "REFINED_SUGAR": 5.0}, 4.5),
    ],
)
def test_a_juice_works_bottles_fruit_in_glass_or_plastic_and_more_with_sugar(
    held: dict[str, float], juice: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1960
    placed = counts(tile_map, ((8, 8), BuildingKind.JUICE_WORKS, 1))

    trade = economy.trade(placed, holding(100.0, **held))

    assert trade.gathered[STATION][Good.JUICE] == pytest.approx(juice)


def test_plastic_bottles_only_once_there_is_plastic_in_its_era() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1956
    placed = counts(tile_map, ((8, 8), BuildingKind.JUICE_WORKS, 1))

    trade = economy.trade(placed, holding(100.0, APPLES=1.0, PLASTICS=1.0))

    assert trade.gathered[STATION].get(Good.JUICE, 0.0) == 0.0


@pytest.mark.parametrize(("sweets", "bread"), [(0.0, 15.0), (1.0, 22.5)])
def test_refined_sugar_and_cocoa_let_a_bakery_bake_half_as_much_bread_again(
    sweets: float, bread: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.BAKERY, 1))

    trade = economy.trade(placed, holding(100.0, WHEAT=5.0, REFINED_SUGAR=sweets, COCOA=sweets))

    assert trade.gathered[STATION][Good.BREAD] == pytest.approx(bread)


@pytest.mark.parametrize("on_silk", [0.0, 0.5])
def test_a_textile_mill_weaves_silk_first_and_clothes_in_the_rest_of_its_month(
    on_silk: float,
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.TEXTILE_MILL, 1))
    mill = RECIPES[BuildingKind.TEXTILE_MILL]
    silk = on_silk * mill.other.most * mill.other.per_unit[Need.SILK]

    trade = economy.trade(placed, holding(1000.0, COTTON=1000.0, SILK=silk))

    made = trade.gathered[STATION]
    expected = (on_silk * mill.other.most, (1 - on_silk) * mill.most)
    assert (made.get(Good.LUXURIES, 0.0), made[Good.CLOTHES]) == pytest.approx(expected)


def test_a_textile_mill_using_all_its_month_on_both_recipes_makes_all_it_could() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.TEXTILE_MILL, 1))

    trade = economy.trade(placed, holding(100.0, COTTON=100.0, SILK=4.5))

    mill = position(trade, economy, (8, 8))
    gave = trade.gave[BuildingKind.TEXTILE_MILL][mill]
    assert gave == pytest.approx(trade.could_make[BuildingKind.TEXTILE_MILL][mill])


def test_a_house_fed_only_this_month_counts_as_a_third_satisfied_over_the_last_quarter() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    alone = counts(tile_map, ((5, 5), BuildingKind.HOUSE, 1))
    fed = counts(tile_map, ((5, 5), BuildingKind.HOUSE, 1), ((5, 6), BuildingKind.FARM, 1))
    for _ in range(QUARTER):
        economy.trade(alone)

    trade = economy.trade(fed)

    house = trade.share((BuildingKind.HOUSE,))[position(trade, economy, (5, 5))]
    assert house > 0
    assert economy.last_quarter()[flat(economy, (5, 5))] == pytest.approx(house / QUARTER)


def test_a_buyer_starving_over_the_last_quarter_makes_what_it_is_handed_worth_the_most() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    house = counts(tile_map, ((5, 5), BuildingKind.HOUSE, 1))
    fed = counts(tile_map, ((5, 5), BuildingKind.HOUSE, 1), ((5, 6), BuildingKind.FARM, 1))
    for _ in range(QUARTER):
        economy.trade(house)

    trade = economy.trade(fed)

    assert trade.worth[Good.WHEAT][position(trade, economy, (5, 6))] == pytest.approx(SCARCE_WORTH)


@pytest.mark.parametrize(
    ("takes", "owned", "wheat"),
    [
        (frozenset(), 1, FARM_MONTH),
        (frozenset({Need.LIMESTONE}), 0, FARM_MONTH),
        (frozenset({Need.LIMESTONE}), 1, 1.5 * FARM_MONTH),
        (frozenset({Need.MACHINERY}), 1, 3.0 * FARM_MONTH),
        (frozenset({Need.LIMESTONE, Need.MACHINERY}), 1, 3.5 * FARM_MONTH),
    ],
)
def test_only_a_farm_the_player_owns_takes_limestone_and_machinery_once_their_tech_opens_them(
    takes: frozenset[Need], owned: int, wheat: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1900
    placed = counts(tile_map, (STATION, BuildingKind.FARM, 1))
    mine = counts(tile_map, (STATION, BuildingKind.FARM, owned))[BuildingKind.FARM].ravel()
    owners = {BuildingKind.FARM: OwnedShare(mine.astype(np.float64), 0.3, takes)}

    trade = economy.trade(placed, holding(1000.0, LIMESTONE=50.0, MACHINERY=50.0), owned=owners)

    gathered = trade.gathered[STATION].get(Good.WHEAT, 0.0)
    brought = trade.owned_brought[STATION].get(Good.WHEAT, 0.0)
    assert gathered + brought == pytest.approx(wheat * make_factor(Good.WHEAT, 1900))


@pytest.mark.parametrize(
    ("given", "entertained"), [("BEER", True), ("WINE", True), ("VODKA", True), ("BREAD", False)]
)
def test_a_tavern_entertains_the_houses_around_with_any_alcohol_but_never_with_food_alone(
    given: str, entertained: bool
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.TAVERN, 1), ((8, 8), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, holding(**{given: 90.0}))

    got, _ = trade.goods_got[(BuildingKind.HOUSE, Need.ENTERTAINMENT)]
    wanted = HOUSE_NEEDS[Need.ENTERTAINMENT] if entertained else 0.0
    assert got[position(trade, economy, (8, 8))] == pytest.approx(wanted)


@pytest.mark.parametrize(("owned_at", "fed_at"), [(None, (8, 9)), ((8, 7), (8, 7))])
def test_a_station_hands_out_to_the_players_own_buildings_before_nearer_ones(
    owned_at: tuple[int, int] | None, fed_at: tuple[int, int]
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.BAKERY, 1), ((8, 7), BuildingKind.BAKERY, 1))
    mine = np.zeros(tile_map.grid.shape)
    if owned_at is not None:
        mine[owned_at] = 1.0
    owners = {BuildingKind.BAKERY: OwnedShare(mine.ravel(), 1.0)}

    trade = economy.trade(placed, holding(WHEAT=35.0), owned=owners)

    got, _ = trade.goods_got[(BuildingKind.BAKERY, Need.WHEAT)]
    assert got[position(trade, economy, fed_at)] == pytest.approx(35.0)


WOOL_MONTH = makes_of(BuildingKind.SHEEP_FARM, 1900)[Good.WOOL]


@pytest.mark.parametrize(
    ("wheat", "takes", "wool"),
    [
        (0.0, frozenset(), WOOL_MONTH),
        (90.0, frozenset(), 2.0 * WOOL_MONTH),
        (0.0, frozenset({Need.MACHINERY}), 2.0 * WOOL_MONTH),
        (90.0, frozenset({Need.MACHINERY}), 3.0 * WOOL_MONTH),
    ],
)
def test_wheat_doubles_a_sheep_farms_wool_and_machinery_adds_as_much_again_to_one_the_player_owns(
    wheat: float, takes: frozenset[Need], wool: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1900
    placed = counts(tile_map, (STATION, BuildingKind.SHEEP_FARM, 1))
    mine = placed[BuildingKind.SHEEP_FARM].ravel().astype(np.float64)
    owners = {BuildingKind.SHEEP_FARM: OwnedShare(mine, 0.3, takes)}

    trade = economy.trade(placed, holding(1000.0, WHEAT=wheat, MACHINERY=50.0), owned=owners)

    gathered = trade.gathered[STATION].get(Good.WOOL, 0.0)
    brought = trade.owned_brought[STATION].get(Good.WOOL, 0.0)
    assert gathered + brought == pytest.approx(wool)


def test_a_farm_the_player_controls_takes_machinery_whole_and_they_get_their_part_of_it() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1900
    placed = counts(tile_map, (STATION, BuildingKind.FARM, 1))
    one = placed[BuildingKind.FARM].ravel().astype(np.float64)
    owners = {BuildingKind.FARM: OwnedShare(0.6 * one, 1.0, frozenset({Need.MACHINERY}), one)}

    trade = economy.trade(placed, holding(1000.0, MACHINERY=50.0), owned=owners)

    gathered = trade.gathered[STATION].get(Good.WHEAT, 0.0)
    brought = trade.owned_brought[STATION].get(Good.WHEAT, 0.0)
    rise = make_factor(Good.WHEAT, 1900)
    assert gathered + brought == pytest.approx(3.0 * FARM_MONTH * rise)
    assert brought == pytest.approx(0.6 * 3.0 * FARM_MONTH * rise)


@pytest.mark.parametrize(
    ("logs", "planks", "chips"), [(0.0, 0.0, 0.0), (20.0, 20.0, 4.0), (100.0, 25.0, 5.0)]
)
def test_a_sawmill_saws_a_plank_from_every_log_and_a_load_of_chips_from_every_five(
    logs: float, planks: float, chips: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.SAWMILL, 1))

    trade = economy.trade(placed, holding(1000.0, LOGS=logs))

    assert made_at(economy, trade, (8, 8), BuildingKind.SAWMILL, Good.PLANKS) == pytest.approx(
        planks
    )
    assert made_at(economy, trade, (8, 8), BuildingKind.SAWMILL, Good.WOOD_CHIPS) == pytest.approx(
        chips
    )


@pytest.mark.parametrize(
    ("machinery", "fuel", "planks"),
    [(0.0, 0.0, 25.0), (50.0, 0.0, 50.0), (0.0, 50.0, 37.5), (50.0, 50.0, 62.5)],
)
def test_machinery_and_diesel_let_a_sawmill_saw_more_logs(
    machinery: float, fuel: float, planks: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1925
    placed = counts(tile_map, ((8, 8), BuildingKind.SAWMILL, 1))
    economy.trade(placed, holding(1000.0, LOGS=200.0, MACHINERY=machinery, FUEL=fuel))

    trade = economy.trade(placed, holding(1000.0, LOGS=200.0))

    assert made_at(economy, trade, (8, 8), BuildingKind.SAWMILL, Good.PLANKS) == pytest.approx(
        planks
    )
    assert made_at(economy, trade, (8, 8), BuildingKind.SAWMILL, Good.WOOD_CHIPS) == pytest.approx(
        planks / 5
    )


def test_a_sawmill_keeps_only_three_months_of_machinery() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1925
    placed = counts(tile_map, ((8, 8), BuildingKind.SAWMILL, 1))

    trade = economy.trade(placed, holding(1000.0, LOGS=40.0, MACHINERY=50.0))

    took, _ = trade.goods_got[(BuildingKind.SAWMILL, Need.MACHINERY)]
    assert took[position(trade, economy, (8, 8))] == pytest.approx(9.0)


@pytest.mark.parametrize(
    ("year", "machinery", "times"), [(1872, 5.0, 1.0), (1873, 0.0, 1.0), (1873, 5.0, 2.0)]
)
def test_machinery_lets_any_logging_camp_fell_twice_the_logs_once_its_era_comes(
    year: int, machinery: float, times: float
) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = year
    placed = counts(tile_map, ((8, 9), BuildingKind.LOGGING_CAMP, 1))

    trade = economy.trade(placed, holding(1000.0, MACHINERY=machinery))

    logs = MAKES[BuildingKind.LOGGING_CAMP][Good.LOGS]
    assert trade.gathered[STATION].get(Good.LOGS, 0.0) == pytest.approx(
        times * logs * make_factor(Good.LOGS, year)
    )


@pytest.mark.parametrize(("chips", "paper"), [(0.0, 0.0), (9.5, 50.0), (20.0, 60.0)])
def test_a_paper_mill_makes_paper_out_of_wood_chips(chips: float, paper: float) -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.PAPER_MILL, 1))

    trade = economy.trade(placed, holding(1000.0, WOOD_CHIPS=chips, PLANKS=50.0, LOGS=50.0))

    assert trade.gathered[STATION].get(Good.PAPER, 0.0) == pytest.approx(paper)


def test_a_paper_mill_makes_paper_without_chemicals_and_twice_as_much_with_them() -> None:
    tile_map = make_map()
    plain, boosted = Economy(tile_map), Economy(tile_map)
    plain.year = boosted.year = 1925
    placed = counts(tile_map, ((8, 8), BuildingKind.PAPER_MILL, 1))
    chips = holding(1000.0, WOOD_CHIPS=400.0)
    chips_and_chemicals = holding(1000.0, WOOD_CHIPS=400.0, CHEMICALS=500.0)
    plain.trade(placed, chips)
    boosted.trade(placed, chips_and_chemicals)

    without = plain.trade(placed, chips).gathered[STATION].get(Good.PAPER, 0.0)
    with_them = boosted.trade(placed, chips_and_chemicals).gathered[STATION].get(Good.PAPER, 0.0)

    assert without == pytest.approx(60.0 * make_factor(Good.PAPER, 1925))
    assert with_them == pytest.approx(2 * without)


def test_a_farm_counts_its_satisfaction_from_what_its_supply_tile_lets_it_make() -> None:
    activate(Tiles.until(1925))
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = 1925
    placed = counts(tile_map, ((8, 8), BuildingKind.FARM, 1))
    most = makes_of(BuildingKind.FARM, 1925)[Good.WHEAT]

    trade = economy.trade(placed, holding(1000.0))

    given, could = trade.goods_gave[(BuildingKind.FARM, Good.WHEAT)]
    at = position(trade, economy, (8, 8))
    assert most > MAKES[BuildingKind.FARM][Good.WHEAT]
    assert could[at] == pytest.approx(most)
    assert given[at] == pytest.approx(most)


def test_houses_burn_logs_but_not_planks() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, holding(PLANKS=5.0))

    burned, _ = trade.goods_got[(BuildingKind.HOUSE, Need.HEATING)]
    assert burned[position(trade, economy, (8, 9))] == 0.0


def bakery_wheat(controlled: bool) -> float:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.BAKERY, 1), ((8, 7), BuildingKind.BAKERY, 1))
    mine, control = np.zeros(tile_map.grid.shape), np.zeros(tile_map.grid.shape)
    mine[(8, 7)] = 0.6
    if controlled:
        control[(8, 7)] = 1.0
    owners = {BuildingKind.BAKERY: OwnedShare(mine.ravel(), 1.0, frozenset(), control.ravel())}
    trade = economy.trade(placed, holding(WHEAT=100.0), owned=owners)
    got, _ = trade.goods_got[(BuildingKind.BAKERY, Need.WHEAT)]
    return float(got[position(trade, economy, (8, 7))])


def test_a_station_hands_all_a_building_the_player_controls_needs_out_to_it_first() -> None:
    shares = bakery_wheat(controlled=False), bakery_wheat(controlled=True)

    assert shares[0] == pytest.approx(0.6 * shares[1])
    assert shares[1] == pytest.approx(70.0)


def test_a_station_feeds_the_players_own_tenement_before_the_houses_in_its_cell() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 9), BuildingKind.TENEMENT, 1), ((8, 9), BuildingKind.HOUSE, 5))
    mine = counts(tile_map, ((8, 9), BuildingKind.TENEMENT, 1))[BuildingKind.TENEMENT].ravel()
    owners = {BuildingKind.TENEMENT: OwnedShare(mine.astype(np.float64), 0.0)}
    food = needs_of(BuildingKind.TENEMENT, START_YEAR)[Need.FOOD]
    wanted = food - BONUS_PART[(BuildingKind.TENEMENT, Need.FOOD)]

    trade = economy.trade(placed, holding(FISH=wanted), owned=owners)

    fed, _ = trade.goods_got[(BuildingKind.TENEMENT, Need.FOOD)]
    houses, _ = trade.goods_got[(BuildingKind.HOUSE, Need.FOOD)]
    at = position(trade, economy, (8, 9))
    assert fed[at] == pytest.approx(wanted)
    assert houses[at] == pytest.approx(0.0)
