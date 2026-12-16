"""What the buildings around a station want of it this month, and what passengers and mail earn
there.

Demand is kept by need (railroads.sim.goods.Need): food, fruit, coal and so on. Every month a
station's demand for each need is what the buildings in its inner ring were left short of after
the goods buildings hand out on their own (railroads.sim.economy), and for passengers and mail as
many as the buildings around send, with what was left of that over the TRAVELLER_MONTHS - 1
months before. What the buildings take out of the station, and the passengers and mail getting
off there, use it up until the month turns, the oldest demand first. Each need's demand keeps the
share of it the homes around want, so the player can tell what homes want from what the other
buildings do.

Every unit of freight the buildings take earns its freight (railroads.sim.railway.Railway.pay_for).
Passengers and mail earn theirs (railroads.sim.goods.freight_of) for each one getting off while the
demand for them lasts, and nothing past it.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

from railroads.sim.amounts import EPSILON
from railroads.sim.clock import QUARTER
from railroads.sim.goods import FITS, TRAVELLERS, Good, Need, freight_of
from railroads.sim.tiles import dropped

# The needs each good meets, the other way round from FITS.
NEEDS_MET: dict[Good, tuple[Need, ...]] = {
    good: tuple(need for need, goods in FITS.items() if good in goods) for good in Good
}
# The needs passengers and mail meet, and over how many months their demand lasts: what is left of
# a month's is added to the next ones' until it is this many months old.
TRAVELLER_NEEDS = frozenset(need for good in TRAVELLERS for need in NEEDS_MET[good])
TRAVELLER_MONTHS = 3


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
    # Each need's demand as each of the last QUARTER months ended, the latest last.
    months: list[dict[Need, DemandRecord]] = field(default_factory=list)
    # What was left of the demand for passengers and mail of each of the months before this one
    # that it still lasts, the oldest first; and the part of this month's that is new.
    backlog: list[dict[Need, float]] = field(default_factory=list)
    fresh: dict[Need, float] = field(default_factory=dict)
    # The year it is for, which decides the needs a good no longer meets (railroads.sim.tiles.DROPS).
    year: int = 0
    # The share of each need's demand the homes around want (railroads.sim.goods.HOMES), as the
    # month turned; the other buildings want the rest.
    homes: dict[Need, float] = field(default_factory=dict)

    @property
    def last_month(self) -> dict[Need, DemandRecord]:
        """Each need's demand as last month ended."""
        return self.months[-1] if self.months else {}

    def short(self, need: Need, months: int) -> float:
        """How much of a need was left wanted as each of the last `months` months ended, on
        average over those of them the station counted."""
        counted = self.months[-months:]
        if not counted:
            return 0.0
        return sum(month[need].left for month in counted if need in month) / len(counted)

    def usually_short(self, need: Need) -> float:
        """How much of a need is left wanted a month (short) on average over the last QUARTER
        months, or all of it while no month has counted it yet."""
        if any(need in month for month in self.months):
            return self.short(need, QUARTER)
        return self.capacity.get(need, 0.0)

    def meets(self, good: Good) -> tuple[Need, ...]:
        """The needs a good meets at the station this year: not those it no longer meets, as
        logs no longer heat homes once coal takes over."""
        if not self.year:
            return NEEDS_MET[good]
        return tuple(need for need in NEEDS_MET[good] if not dropped(need, good, self.year))

    def record(self, need: Need) -> DemandRecord:
        capacity = self.capacity.get(need, 0.0)
        return DemandRecord(capacity, max(0.0, capacity - self.used.get(need, 0.0)))

    def monthly_want(self, good: Good) -> float:
        """How much of a good the buildings around could use in a month."""
        return sum(self.capacity.get(need, 0.0) for need in self.meets(good))

    def usual_want(self, good: Good) -> float:
        """How much of a good the buildings around are left wanting a month, on average
        (usually_short)."""
        return sum(self.usually_short(need) for need in self.meets(good) if need in self.capacity)

    def wanted_by(self, good: Good) -> tuple[float, float]:
        """How much of a good the homes around could use in a month, and the other buildings."""
        homes = others = 0.0
        for need in self.meets(good):
            capacity = self.capacity.get(need, 0.0)
            share = self.homes.get(need, 0.0)
            homes += capacity * share
            others += capacity * (1.0 - share)
        return homes, others

    def take_in(self, good: Good, amount: float) -> dict[Need, float]:
        """Takes in passengers or mail getting off; returns how many of them each need they meet
        still had demand for, the need with the most left first. Nobody wanted the rest."""
        fits = [need for need in self.capacity if good in FITS[need] and self.capacity[need] > 0]
        fits.sort(key=lambda need: -self.record(need).left)
        wanted: dict[Need, float] = {}
        for need in fits:
            took = min(amount, self.record(need).left)
            if took > 0:
                self.use(need, took)
                wanted[need] = took
                amount -= took
            if amount <= EPSILON:
                break
        return wanted

    def deliver(self, good: Good, amount: float) -> float:
        """Takes in passengers or mail getting off; returns what they earned: their freight for
        each one wanted there (take_in), and nothing for the rest."""
        return freight_of(good) * sum(self.take_in(good, amount).values())

    def worth(self, cargo: list[tuple[Good, float]]) -> list[float]:
        """What each load of passengers or mail would earn if it got off here now, one after
        another, leaving this demand as it is."""
        trial = StationDemand(dict(self.capacity), dict(self.used), year=self.year)
        return [trial.deliver(good, amount) for good, amount in cargo]

    def use(self, need: Need, amount: float) -> None:
        """Uses up this much of the demand for a need this month."""
        self.used[need] = self.used.get(need, 0.0) + amount

    def turn_month(
        self, capacity: Mapping[Need, float], homes: Mapping[Need, float] | None = None
    ) -> None:
        """Ends the month and starts the next, with the new demand: for passengers and mail what
        was left of the last TRAVELLER_MONTHS - 1 months' on top of the new; `homes` is the share
        of each need's the homes want."""
        ended = {need: self.record(need) for need, most in self.capacity.items() if most}
        self.months = [*self.months[1 - QUARTER :], ended]
        months = [*self.backlog, self.fresh]
        left: list[dict[Need, float]] = [{} for _ in months]
        for need in {need for month in months for need in month}:
            used = self.used.get(need, 0.0)
            for month, kept in zip(months, left, strict=True):
                took = min(used, month.get(need, 0.0))
                used -= took
                if month.get(need, 0.0) - took > EPSILON:
                    kept[need] = month[need] - took
        self.backlog = left[len(left) - (TRAVELLER_MONTHS - 1) :]
        self.fresh = {need: amount for need, amount in capacity.items() if need in TRAVELLER_NEEDS}
        self.capacity = dict(capacity)
        self.homes = dict(homes or {})
        for month in self.backlog:
            for need, amount in month.items():
                self.capacity[need] = self.capacity.get(need, 0.0) + amount
        self.used = {}


def capacity_of(needs: Mapping[Need, float]) -> dict[Need, float]:
    """The demand for what the buildings in a ring need each month."""
    return {need: amount for need, amount in needs.items() if amount > 0}
