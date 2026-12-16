import pytest
from trading import counts, holding, make_map, position

from builders import joined_stations
from railroads.sim.constructions import Building, BuildingKind
from railroads.sim.economy import Economy
from railroads.sim.goods import WORK_MADE, Need

WORKS = BuildingKind.RAILWAY_WORKS


def work_got(economy: Economy, trade: object, cell: tuple[int, int]) -> float:
    got, _ = trade.goods_got[(BuildingKind.HOUSE, Need.WORK)]  # type: ignore[attr-defined]
    return float(got[position(trade, economy, cell)])


def test_houses_beside_a_works_get_work_and_are_more_satisfied_than_houses_with_none() -> None:
    house = (8, 9)
    tile_map = make_map()
    fed = holding(FISH=1000, COAL=1000, BRICKS=1000, POTS=1000, STEEL=1000, CASTINGS=1000)
    with_works = Economy(tile_map)
    without_works = Economy(tile_map)
    near = counts(tile_map, (house, BuildingKind.HOUSE, 3), ((8, 7), WORKS, 1))
    alone = counts(tile_map, (house, BuildingKind.HOUSE, 3))

    worked = with_works.trade(near, fed)
    idle = without_works.trade(alone, fed)

    at = position(worked, with_works, house)
    assert work_got(with_works, worked, house) > 0
    assert work_got(without_works, idle, house) == 0
    kinds = (BuildingKind.HOUSE,)
    assert worked.share(kinds)[at] > idle.share(kinds)[position(idle, without_works, house)]


@pytest.mark.parametrize(("house", "employed"), [((8, 12), True), ((8, 13), False)])
def test_work_reaches_houses_up_to_eight_cells_away_and_no_further(
    house: tuple[int, int], employed: bool
) -> None:
    tile_map = make_map(size=24)
    economy = Economy(tile_map)
    farm = (8, 4)
    placed = counts(
        tile_map,
        (house, BuildingKind.HOUSE, 1),
        (farm, BuildingKind.FARM, 1),
        (farm, BuildingKind.CATTLE_RANCH, 1),
    )

    trade = economy.trade(placed)

    assert (work_got(economy, trade, house) > 0) == employed


def test_a_farm_whose_wheat_nobody_takes_makes_no_work() -> None:
    tile_map = make_map(size=24)
    economy = Economy(tile_map)
    placed = counts(tile_map, ((8, 12), BuildingKind.HOUSE, 1), ((8, 4), BuildingKind.FARM, 1))

    trade = economy.trade(placed)

    assert work_got(economy, trade, (8, 12)) == 0


def test_no_station_asks_for_work() -> None:
    growth, railway = joined_stations()
    for cell in [(6, 21)] * 6:
        growth.build(Building(cell, BuildingKind.HOUSE))

    growth.trade_goods()

    assert Need.WORK not in railway.station_demand((6, 20)).capacity


def test_a_works_makes_work_by_how_satisfied_it_is() -> None:
    house, works = (8, 9), (8, 7)
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, (house, BuildingKind.FLATS, 1), (works, WORKS, 1))

    trade = economy.trade(placed, holding(STEEL=60))

    [satisfied] = trade.share((WORKS,))[[position(trade, economy, works)]]
    got, _ = trade.goods_got[(BuildingKind.FLATS, Need.WORK)]
    assert 0 < satisfied < 1
    assert got[position(trade, economy, house)] == pytest.approx(satisfied * WORK_MADE[WORKS])


def test_the_work_a_home_got_is_known_by_the_works_it_came_from() -> None:
    house, works = (8, 9), (8, 7)
    tile_map = make_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, (house, BuildingKind.HOUSE, 1), (works, WORKS, 1))

    trade = economy.trade(placed, holding(STEEL=1000, CASTINGS=1000))

    cols = tile_map.grid.cols
    assert trade.hand_outs is not None
    came = trade.hand_outs.into_cell(house[0] * cols + house[1])
    assert (Need.WORK, works[0] * cols + works[1], False) in [row[:3] for row in came]
