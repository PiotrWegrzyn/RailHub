import numpy as np

from builders import joined_stations
from railroads.sim.constructions import Building, BuildingKind
from railroads.sim.goods import Good, Need

STATION, HOUSE, TAVERN = (6, 20), (6, 21), (5, 20)


def entertained(tavern: bool, drink: float) -> float:
    growth, railway = joined_stations()
    growth.build(Building(HOUSE, BuildingKind.HOUSE))
    if tavern:
        growth.build(Building(TAVERN, BuildingKind.TAVERN))
    railway.station_goods(STATION).brought.update(
        {Good.BREAD: 100.0, Good.COAL: 100.0, Good.POTS: 100.0, Good.BEER: drink}
    )
    growth.trade_goods()
    trade = growth.last_trade
    got, _ = trade.goods_got[(BuildingKind.HOUSE, Need.ENTERTAINMENT)]
    return float(got[np.searchsorted(trade.cells, HOUSE[0] * growth.grid.cols + HOUSE[1])])


def test_a_tavern_with_drink_entertains_the_homes_around_it() -> None:
    alone = entertained(tavern=False, drink=500.0)

    beside_a_tavern = entertained(tavern=True, drink=500.0)

    assert alone == 0
    assert beside_a_tavern > 0


def test_a_tavern_with_no_drink_entertains_nobody() -> None:
    dry = entertained(tavern=True, drink=0.0)

    assert dry == 0
