"""Rules of the Python game the core has as they were meant, where the Python code slips (BUGS.md): put
right here, so that both games can be compared to the last unit."""

import inspect
import textwrap

import numpy as np
import numpy.typing as npt
import true_lengths

from railroads.sim import economy, railway, signals
from railroads.sim.constructions import BuildingKind
from railroads.sim.economy import MonthOfTrade
from railroads.sim.facilities import Facility
from railroads.sim.goods import Good, Need
from railroads.sim.grids import Cell, FloatArray
from railroads.sim.railway import Railway
from railroads.sim.station_goods import StationGoods
from railroads.sim.station_trade import StationTrade
from railroads.sim.yearly import bonus_part


def mend() -> None:
    StationTrade._spare = spare
    MonthOfTrade._gather_owned = gather_again(MonthOfTrade._gather_owned)
    slip = "self._hand_out(need, good, received + mine_target - mine, received)"
    meant = "self._hand_out(need, good, before + mine_target - mine, received)"
    source = textwrap.dedent(inspect.getsource(MonthOfTrade._serve)).replace(slip, meant)
    found: dict[str, object] = {}
    exec(source, vars(economy), found)  # noqa: S102
    MonthOfTrade._serve = found["_serve"]
    signals.passes = railway.passes = passes_again(signals.passes)
    StationTrade.measure_demand = measure_all(StationTrade.measure_demand)
    railway.supply = unreserved(railway.supply)
    Railway.facility_cost = cost_unreserved(Railway.facility_cost)
    true_lengths.mend()


def spare(
    self: StationTrade, kind: BuildingKind, need: Need, cells: npt.NDArray[np.intp]
) -> FloatArray:
    """The part of a need taken only as a bonus grows with the demand for it, as in the month's trade."""
    growth = self._growth
    extra = bonus_part(kind, need, growth.year, growth.economy.east)
    count = growth.counts[kind].ravel()[cells].astype(np.float64)
    return count * (0.0 if extra is None else extra)


def measure_all(measure):
    """What is wanted of a station raised or moved counts the passengers and mail left over from the months before."""

    def measured(self: StationTrade, station: Cell) -> None:
        measure(self, station)
        demand = self._growth.railway.station_demand(station)
        for month in demand.backlog:
            for need, amount in month.items():
                demand.capacity[need] = demand.capacity.get(need, 0.0) + amount

    return measured


def unreserved(supply):
    """A facility pays in full for what it can't take, as what is kept for the player's trains."""

    def supplied(goods: StationGoods, *how: object) -> float:
        kept, goods.reserved = goods.reserved, {}
        cost = supply(goods, *how)
        goods.reserved = kept
        return cost

    return supplied


def cost_unreserved(cost):
    def costs(self: Railway, station: Cell, facility: Facility) -> float:
        goods = self.station_goods(station)
        kept, goods.reserved = goods.reserved, {}
        found = cost(self, station, facility)
        goods.reserved = kept
        return found

    return costs


def passes_again(passes):
    """The cells a train's way crosses are looked at again once track changes, as a station may
    have been built on it."""
    seen_on: dict[str, int] = {}

    def looked_at(network, train):
        version = network.constructions.railway_version
        if seen_on.get(train.name) != version:
            seen_on[train.name] = version
            train.path_passes = None
        return passes(network, train)

    return looked_at


def gather_again(gather):
    """The player's part of what is made after a good was first handed out goes to their stations too."""

    def gathered(self: MonthOfTrade, good: Good) -> None:
        self.first_gathered.discard(good)
        gather(self, good)
        for key in [key for key in self.owned_made if key[1] == good]:
            del self.owned_made[key]

    return gathered
