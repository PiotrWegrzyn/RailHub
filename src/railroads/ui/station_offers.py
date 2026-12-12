"""What a train can take on at a station: the goods made around it and those waiting there."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from railroads.sim.goods import Good, good_exists
from railroads.sim.grids import Cell
from railroads.sim.railway import Railway
from railroads.sim.station_goods import StationGoods
from railroads.ui.station_stock import SHOWN_AMOUNT

# The goods a station has to send on, each with how much came to it over the last quarter
# (railroads.sim.station_trade).
type Supplies = Callable[[Cell], Mapping[Good, float]]


@dataclass(frozen=True)
class Offer:
    good: Good
    waiting: float
    # How much of it came to the station over the last quarter.
    gathered: float


def only_goes_back(goods: StationGoods, offer: Offer, onward: Cell) -> bool:
    """Whether all a station has of a good came from the station the train goes on to, which pays
    nothing to have its own goods back."""
    if offer.gathered > 0 or offer.waiting < SHOWN_AMOUNT:
        return False
    return offer.waiting - goods.origins.get(offer.good, {}).get(onward, 0.0) < SHOWN_AMOUNT


def goods_to_load(railway: Railway, station: Cell, supplied: Mapping[Good, float]) -> list[Offer]:
    """The goods a train can take on at a station: what is made around it and what waits
    there, gathered or brought by other trains, leaving out goods not yet invented."""
    goods = railway.station_goods(station)
    waiting = {g: goods.held(g) for g in Good}
    known = set(supplied) | {g for g, a in waiting.items() if a >= SHOWN_AMOUNT}
    return [
        Offer(good, waiting[good], supplied.get(good, 0.0))
        for good in Good
        if good in known and good_exists(good, railway.year)
    ]
