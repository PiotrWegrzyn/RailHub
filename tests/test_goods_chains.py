import pytest
from trading import STATION, counts, holding, make_map, position

from railroads.sim.constructions import BuildingKind
from railroads.sim.economy import Economy
from railroads.sim.goods import FITS, HOMES, NEEDS, Good, Need
from railroads.sim.ladders import POINTS
from railroads.sim.points import Points
from railroads.sim.trains import CAR_CAPACITY, SMALL_CAR, car_size

POWERED_YEAR = 1950


def test_a_power_plant_given_coal_heats_the_house_beside_it_with_electricity() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = POWERED_YEAR
    placed = counts(
        tile_map, ((8, 8), BuildingKind.POWER_PLANT, 1), ((8, 7), BuildingKind.HOUSE, 1)
    )

    trade = economy.trade(placed, holding(0.0, COAL=100.0))

    heated, needed = trade.goods_got[(BuildingKind.HOUSE, Need.HEATING)]
    gave, _ = trade.goods_gave[(BuildingKind.POWER_PLANT, Good.ELECTRICITY)]
    house = position(trade, economy, (8, 7))
    assert heated[house] == pytest.approx(needed[house])
    assert gave[position(trade, economy, (8, 8))] == pytest.approx(needed[house])
    assert trade.handed_for[STATION].get((Need.HEATING, Good.COAL), 0.0) == 0.0


def test_a_station_never_gathers_the_electricity_no_building_took() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    economy.year = POWERED_YEAR
    placed = counts(tile_map, ((8, 8), BuildingKind.POWER_PLANT, 1))

    trade = economy.trade(placed, holding(10_000.0, COAL=100.0))

    _, most = trade.goods_gave[(BuildingKind.POWER_PLANT, Good.ELECTRICITY)]
    assert most.sum() > 0
    assert trade.gathered[STATION].get(Good.ELECTRICITY, 0.0) == 0.0


def test_a_house_eats_the_chickens_a_station_brings() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 8), BuildingKind.HOUSE, 1))

    trade = economy.trade(placed, holding(0.0, CHICKENS=20.0))

    assert trade.handed_for[STATION].get((Need.FOOD, Good.CHICKENS), 0.0) > 0


def test_no_home_needs_furs() -> None:
    fur_needs = {need for need, goods in FITS.items() if Good.FURS in goods}

    wanted = {need for kind in HOMES for need in NEEDS[kind]}

    assert not fur_needs & wanted


def test_furs_make_a_fashion_house_make_more() -> None:
    tile_map = make_map()
    economy = Economy(tile_map)
    without = Economy(tile_map)
    economy.year = without.year = POWERED_YEAR
    placed = counts(tile_map, ((8, 8), BuildingKind.FASHION_HOUSE, 1))

    for _ in range(2):
        trimmed = economy.trade(placed, holding(1000.0, CLOTHES=10.0, SHOES=10.0, FURS=10.0))
        plain = without.trade(placed, holding(1000.0, CLOTHES=10.0, SHOES=10.0))

    made = trimmed.gathered[STATION][Good.LUXURIES]
    assert made > plain.gathered[STATION][Good.LUXURIES]


def test_an_oil_well_counts_as_oil_not_ore() -> None:
    points, _ = POINTS[BuildingKind.OIL_WELL]

    assert points == Points.OIL


def test_luxury_goods_ride_in_small_cars() -> None:
    size = car_size(Good.LUXURIES)

    assert size == SMALL_CAR
    assert size < CAR_CAPACITY
