"""What a station holds: goods trains brought, waiting to be handed out, its stockpile of spare
goods from around it and passengers and mail waiting for trains, and goods reserved for the player's
trains, which it never hands out: the player's part of what their buildings with reserved goods
make, and of what any of their buildings make while a train waits here to load it
(railroads.sim.economy). The station holds each good, gathered and brought together, up to its cars'
worth: LEVEL_CARS cars for each of its levels and what its storage upgrades add (storage_cars), each
car one of the era's cars for that good (railroads.sim.trains.car_size), so one good piling up
leaves the others their room and stations hold more as bigger cars come in. Passengers and mail
count the same way in coaches and mail vans, and wait only a month before the next month's come in
their place.

It also counts, month by month, what came to it from the buildings around, what trains unloaded and
took on there and what the buildings around took (Moved), for the player to see where goods come
from and go."""

from collections.abc import Mapping
from dataclasses import dataclass, field, fields

from railroads.sim.clock import QUARTER
from railroads.sim.goods import TRAVELLERS, Good, Need
from railroads.sim.trains import BASE_GENERATION, Parcels, car_size, take_parcels

# How many cars of each good a station holds for each of its levels, and each of its first
# STORAGE_STEP storage upgrades adds; every STORAGE_STEP upgrades after add a car more each.
LEVEL_CARS = 5
STORAGE_CARS = 2
STORAGE_STEP = 3


def storage_cars(upgrade: int) -> int:
    """How many cars of each good a station's storage upgrade adds, the first counted as 0:
    STORAGE_CARS for the first STORAGE_STEP, then a car more for every STORAGE_STEP after."""
    return STORAGE_CARS + upgrade // STORAGE_STEP


def add[K](counts: dict[K, float], key: K, amount: float) -> None:
    """Counts this much more of something."""
    counts[key] = counts.get(key, 0.0) + amount


@dataclass
class Moved:
    """What went through a station in a month, good by good: what trains unloaded there and what
    they took on, and what the buildings it hands out to took for each need, at once as a train
    unloaded it and later of what the station held."""

    unloaded: dict[Good, float] = field(default_factory=dict)
    loaded: dict[Good, float] = field(default_factory=dict)
    at_once: dict[tuple[Need, Good], float] = field(default_factory=dict)
    handed: dict[tuple[Need, Good], float] = field(default_factory=dict)


@dataclass
class StationGoods:
    """What a station holds: goods trains brought, waiting to be handed out, and its stockpile of
    spare goods from around it, waiting for trains."""

    brought: dict[Good, float] = field(default_factory=dict)
    stockpile: dict[Good, float] = field(default_factory=dict)
    # How many storage upgrades the station has had.
    storage: int = 0
    # Where each good trains brought came from.
    origins: dict[Good, Parcels] = field(default_factory=dict)
    # The station's level and the generation of the era's cars, which its room is counted in.
    level: int = 1
    generation: int = BASE_GENERATION
    # What came to the station from the buildings around in each of the last QUARTER months, the
    # latest last: the freight it gathered and the passengers and mail who came to wait.
    months_got: list[dict[Good, float]] = field(default_factory=list)
    # What else went through it so far this month, if anything, and in each of those months.
    moving: Moved | None = None
    months_moved: tuple[Moved, ...] = ()
    # The player's own goods kept for their trains, which the station never hands out.
    reserved: dict[Good, float] = field(default_factory=dict)

    def count_month(self, got: Mapping[Good, float]) -> None:
        """Ends a month in which this much came to the station from around, forgetting months over
        a quarter ago."""
        self.months_got = [*self.months_got[1 - QUARTER :], dict(got)]
        self.months_moved = (*self.months_moved[1 - QUARTER :], self.moved)
        self.moving = None

    @property
    def moved(self) -> Moved:
        """What trains brought and took and the buildings around took so far this month."""
        if self.moving is None:
            self.moving = Moved()
        return self.moving

    def went(self, months: int) -> Moved:
        """What trains brought and took and the buildings around took a month, on average over the
        last `months` of the months it counted."""
        counted = self.months_moved[-months:]
        usual = Moved()
        for part in fields(Moved):
            total = getattr(usual, part.name)
            for month in counted:
                for key, amount in getattr(month, part.name).items():
                    add(total, key, amount / len(counted))
        return usual

    def last_quarter(self) -> dict[Good, float]:
        """What came to the station over the last QUARTER months, good by good."""
        total: dict[Good, float] = {}
        for month in self.months_got:
            for good, amount in month.items():
                total[good] = total.get(good, 0.0) + amount
        return total

    def came(self, months: int, ago: int = 0) -> dict[Good, float]:
        """What came to the station a month, on average over `months` of the months it counted,
        the last of them `ago` months before this one, good by good."""
        end = max(0, len(self.months_got) - ago)
        counted = self.months_got[max(0, end - months) : end]
        total: dict[Good, float] = {}
        for month in counted:
            for good, amount in month.items():
                total[good] = total.get(good, 0.0) + amount
        return {good: amount / len(counted) for good, amount in total.items()}

    @property
    def cars(self) -> int:
        """How many cars of each good the station holds."""
        return LEVEL_CARS * self.level + sum(storage_cars(n) for n in range(self.storage))

    @property
    def next_storage(self) -> int:
        """How many cars of each good the station's next storage upgrade adds."""
        return storage_cars(self.storage)

    def car(self, good: Good) -> float:
        """How much of a good one car of the era carries."""
        return car_size(good, self.generation)

    def limit(self, good: Good) -> float:
        """The most of a good the station holds: its cars' worth."""
        return self.cars * self.car(good)

    def held(self, good: Good) -> float:
        """How much of a good the station holds, gathered and brought together."""
        return self.free(good) + self.reserved.get(good, 0.0)

    def free(self, good: Good) -> float:
        """How much of a good the station holds besides what is kept for the player's trains."""
        return self.stockpile.get(good, 0.0) + self.brought.get(good, 0.0)

    def room(self, good: Good) -> float:
        """How much more of a kind of freight the station can take."""
        return max(0.0, self.limit(good) - self.held(good))

    def freight(self) -> dict[Good, float]:
        """Every kind of freight the station holds and how much, gathered and brought together:
        one stockpile, which it hands out and loads onto trains alike."""
        goods = {*self.stockpile, *self.brought, *self.reserved} - set(TRAVELLERS)
        return {good: self.held(good) for good in goods if self.held(good) > 0}

    def waiting(self) -> dict[Good, float]:
        """The passengers and mail waiting at the station."""
        return {good: self.stockpile[good] for good in TRAVELLERS if self.stockpile.get(good)}

    @property
    def fullest(self) -> tuple[Good | None, float]:
        """The kind of freight that fills the most of its room at the station, and how much of
        it the station holds; passengers and mail wait apart."""
        freight = {*self.stockpile, *self.brought, *self.reserved} - set(TRAVELLERS)
        if not freight:
            return None, 0.0
        good = max(freight, key=lambda g: (self.held(g) / (self.limit(g) or 1.0), g.value))
        return good, self.held(good)

    def bring(self, good: Good, parcels: Parcels) -> None:
        """Takes in cargo a train unloaded."""
        known = self.origins.setdefault(good, {})
        for origin, amount in parcels.items():
            known[origin] = known.get(origin, 0.0) + amount
            self.brought[good] = self.brought.get(good, 0.0) + amount

    def reserve(self, good: Good, amount: float) -> None:
        """Keeps the player's own goods for their trains."""
        self.reserved[good] = self.reserved.get(good, 0.0) + amount

    def release(self, good: Good, amount: float) -> Parcels:
        """Lets go of cargo trains brought, handed out or loaded onto another train."""
        held = self.brought.get(good, 0.0)
        amount = min(amount, held)
        self.brought[good] = held - amount
        return take_parcels(self.origins.setdefault(good, {}), amount, held)

    def board(self, good: Good, amount: float) -> None:
        """Lets the month's passengers or mail come to the station to wait, up to its cars'
        worth, in place of last month's: those no train took have gone their own way."""
        self.stockpile[good] = min(self.limit(good), amount)
