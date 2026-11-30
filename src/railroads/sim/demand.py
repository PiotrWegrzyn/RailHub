"""What the buildings around a station want of it this month, and what passengers and mail earn
there.

Demand is kept by need (railroads.sim.goods.Need): food, fruit, coal and so on. Every month a
station's demand for each need is what the buildings in its inner ring were left short of after
the goods buildings hand out on their own (railroads.sim.economy), and for passengers and mail as
many as the buildings around send. What the buildings take out of the station, and the passengers
and mail getting off there, use it up until the month turns.

Every unit of freight the buildings take earns its freight (railroads.sim.railway.Railway.pay_for).
Passengers and mail earn theirs (railroads.sim.goods.freight_of) for each one getting off while the
month's demand for them lasts, and nothing past it.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

from railroads.sim.amounts import EPSILON
from railroads.sim.goods import FITS, Good, Need, freight_of

# The needs each good meets, the other way round from FITS.
NEEDS_MET: dict[Good, tuple[Need, ...]] = {
    good: tuple(need for need, goods in FITS.items() if good in goods) for good in Good
}


@dataclass(frozen=True, slots=True)
class DemandRecord:
    """One need's demand at a station this month: how much the buildings around want and how
    much of that is left."""

    capacity: float
    left: float

    @property
    def met(self) -> float:
        """How much of it was met this month."""
        return self.capacity - self.left

    @property
    def share(self) -> float:
        """The share of it left."""
        return self.left / self.capacity if self.capacity > 0 else 0.0


@dataclass
class StationDemand:
    capacity: dict[Need, float] = field(default_factory=dict)
    # What was used up of each need this month.
    used: dict[Need, float] = field(default_factory=dict)
    # Each need's demand as last month ended.
    last_month: dict[Need, DemandRecord] = field(default_factory=dict)

    def record(self, need: Need) -> DemandRecord:
        capacity = self.capacity.get(need, 0.0)
        return DemandRecord(capacity, max(0.0, capacity - self.used.get(need, 0.0)))

    def monthly_want(self, good: Good) -> float:
        """How much of a good the buildings around could use in a month."""
        return sum(self.capacity.get(need, 0.0) for need in NEEDS_MET[good])

    def deliver(self, good: Good, amount: float) -> float:
        """Takes in passengers or mail getting off; returns what they earned: their freight for
        each one a need they meet still has demand for, the need with the most left first, and
        nothing for the rest."""
        fits = [need for need in self.capacity if good in FITS[need] and self.capacity[need] > 0]
        fits.sort(key=lambda need: -self.record(need).left)
        paid = 0.0
        for need in fits:
            took = min(amount - paid, self.record(need).left)
            if took > 0:
                self.use(need, took)
                paid += took
            if amount - paid <= EPSILON:
                break
        return freight_of(good) * paid

    def worth(self, cargo: list[tuple[Good, float]]) -> list[float]:
        """What each load of passengers or mail would earn if it got off here now, one after
        another, leaving this demand as it is."""
        trial = StationDemand(dict(self.capacity), dict(self.used))
        return [trial.deliver(good, amount) for good, amount in cargo]

    def use(self, need: Need, amount: float) -> None:
        """Uses up this much of the demand for a need this month."""
        self.used[need] = self.used.get(need, 0.0) + amount

    def turn_month(self, capacity: Mapping[Need, float]) -> None:
        """Ends the month and starts the next, with the new demand."""
        self.last_month = {need: self.record(need) for need, most in self.capacity.items() if most}
        self.capacity = dict(capacity)
        self.used = {}


def capacity_of(needs: Mapping[Need, float]) -> dict[Need, float]:
    """The demand for what the buildings in a ring need each month."""
    return {need: amount for need, amount in needs.items() if amount > 0}
