"""Rules of the Python game the core has as they were meant, where the Python code slips (BUGS.md): put
right here, so that both games can be compared to the last unit."""

import inspect
import textwrap

import numpy as np
import numpy.typing as npt

from railroads.sim import economy, railway, signals
from railroads.sim.constructions import BuildingKind
from railroads.sim.economy import MonthOfTrade
from railroads.sim.goods import Good, Need
from railroads.sim.grids import FloatArray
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


def spare(
    self: StationTrade, kind: BuildingKind, need: Need, cells: npt.NDArray[np.intp]
) -> FloatArray:
    """The part of a need taken only as a bonus grows with the demand for it, as in the month's trade."""
    growth = self._growth
    extra = bonus_part(kind, need, growth.year, growth.economy.east)
    count = growth.counts[kind].ravel()[cells].astype(np.float64)
    return count * (0.0 if extra is None else extra)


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
