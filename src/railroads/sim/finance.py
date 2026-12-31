"""The player's money: the cash a game starts with, what building costs, the upkeep charged
every month, and a ledger of the month so far and the month before.

Building needs the cash for it; upkeep is charged whatever the cash, so it can run into debt.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from functools import cache
from types import MappingProxyType

from railroads.sim.amounts import EPSILON
from railroads.sim.constructions import Track, TrackWidth
from railroads.sim.goods import TRAVELLERS, Good
from railroads.sim.tilemap import Tile
from railroads.sim.track_rules import track_rules_for
from railroads.words import dollars

START_CASH = 100_000.0
# Track costs TRACK_PRICE per cell times its bed's cost factor (railroads.sim.track_rules), times
# TRACK_WIDTH_FACTORS for as many tracks side by side as it has, and a maglev guideway
# MAGLEV_TRACK_PRICE more for each of its beams, one or two (guideway_beams). Wires cost WIRES_PRICE
# more per cell, times the same factors as the track they hang over.
TRACK_PRICE = 1_000.0
WIRES_PRICE = 500.0
MAGLEV_TRACK_PRICE = 100_000.0
TRACK_WIDTH_FACTORS: Mapping[TrackWidth, float] = MappingProxyType(
    {TrackWidth.SINGLE: 1.0, TrackWidth.DOUBLE: 3.0, TrackWidth.QUADRUPLE: 5.0}
)
# What a station costs to build in the second era, when play begins; it, raising it a level and
# its storage upgrades cost ERA_PRICE_RISE more with every era after (era_price).
STATION_PRICE = 15_000.0
TRAIN_PRICE = 11_000.0
# What selling a train gives back, as a share of its price.
TRAIN_RESALE = 0.5
# What each car costs every time a train leaves a stop with it, loaded or not: CAR_TRIP_PRICE
# times the Fibonacci number of its generation (CAR_GENERATION_STEPS: 1, 2, 3, 5, 8, 13 and 21 for
# generations 1 to 7), and CAR_PLACE_PRICE more for every CAR_PLACES it holds.
CAR_TRIP_PRICE = 8.0
CAR_GENERATION_STEPS = (1, 2, 3, 5, 8, 13, 21)
CAR_PLACE_PRICE = 1.0
CAR_PLACES = 10
# What raising a station to each level above the first costs; and the first storage upgrade,
# each one after costing STORAGE_GROWTH times the one before (storage_price).
LEVEL_PRICES = (50_000.0, 250_000.0, 1_500_000.0, 10_000_000.0)
STORAGE_PRICE = 10_000.0
STORAGE_GROWTH = 2.0
# Station prices are set for PRICES_ERA and rise ERA_PRICE_RISE with every era after it.
PRICES_ERA = 2
ERA_PRICE_RISE = 0.2
# What a station costs to keep a year: STATION_UPKEEP_SHARE of what its level costs today, building
# it at the first level and raising it to its level above that.
STATION_UPKEEP_SHARE = 0.02
# What each of a train's crew is paid a month in eras 1 to 7, whether the train runs or stands,
# the second shift included (railroads.sim.trains.CREW).
CREW_WAGES = (40.0, 50.0, 75.0, 100.0, 150.0, 200.0, 300.0)
# Every cell of track costs TRACK_UPKEEP a month times TRACK_WIDTH_UPKEEP_FACTORS for as many
# tracks as it has, ELECTRIC_TRACK_UPKEEP more for each of its tracks where it is electric, and
# MAGLEV_TRACK_UPKEEP more for each beam of its guideway.
TRACK_UPKEEP = 2.0
TRACK_WIDTH_UPKEEP_FACTORS: Mapping[TrackWidth, float] = MappingProxyType(
    {TrackWidth.SINGLE: 1.0, TrackWidth.DOUBLE: 2.0, TrackWidth.QUADRUPLE: 4.0}
)
ELECTRIC_TRACK_UPKEEP = 50.0
MAGLEV_TRACK_UPKEEP = 600.0


def car_trip_price(places: float, generation: int) -> float:
    """What a car of a generation holding this much costs each time a train leaves a stop
    with it."""
    step = CAR_GENERATION_STEPS[min(max(generation, 1), len(CAR_GENERATION_STEPS)) - 1]
    return CAR_TRIP_PRICE * step + CAR_PLACE_PRICE * (int(places) // CAR_PLACES)


def era_price(price: float, era: int) -> float:
    """What something priced for PRICES_ERA costs in an era: ERA_PRICE_RISE more for every era
    after it, as much less for every era before."""
    return price * (1.0 + ERA_PRICE_RISE) ** (era - PRICES_ERA)


def station_price(era: int) -> float:
    """What building a station costs in an era."""
    return era_price(STATION_PRICE, era)


def level_price(level: int, era: int) -> float:
    """What a station's level costs in an era: building it for the first, raising it to the
    level from the one below for the others."""
    return era_price(STATION_PRICE if level <= 1 else LEVEL_PRICES[level - 2], era)


def station_upkeep(level: int, era: int) -> float:
    """What a station of a level costs to keep a month in an era."""
    return STATION_UPKEEP_SHARE * level_price(level, era) / 12


def crew_wage(era: int) -> float:
    """What each of a train's crew is paid a month in an era (CREW_WAGES)."""
    return CREW_WAGES[min(max(era, 1), len(CREW_WAGES)) - 1]


def storage_price(upgrades: int, era: int = PRICES_ERA) -> float:
    """What the next storage upgrade costs a station that has had this many, in an era."""
    return era_price(STORAGE_PRICE * STORAGE_GROWTH**upgrades, era)


def guideway_beams(piece: Track) -> int:
    """How many beams a piece's maglev guideway has: one on a single guideway, two on a double
    one, however many tracks the rails under it have; none where it has no guideway."""
    return int(piece.guideway) if piece.guideway is not None else 0


def track_price(piece: Track, tile: Tile) -> float:
    """What laying this piece of track in this cell costs."""
    laid = TRACK_PRICE + (WIRES_PRICE if piece.electric else 0.0)
    factor = track_rules_for(tile, piece.bed, piece.bridge).price_factor
    guideway = MAGLEV_TRACK_PRICE * guideway_beams(piece)
    return laid * factor * TRACK_WIDTH_FACTORS[piece.width] + guideway


def track_upkeep(pieces: Iterable[Track]) -> float:
    """What this track costs every month: each cell it runs through is charged once, for the
    dearest piece in it."""
    dearest: dict[tuple[int, int], float] = {}
    for piece in pieces:
        wires = ELECTRIC_TRACK_UPKEEP * int(piece.width) if piece.electric else 0.0
        guideway = MAGLEV_TRACK_UPKEEP * guideway_beams(piece)
        upkeep = TRACK_UPKEEP * TRACK_WIDTH_UPKEEP_FACTORS[piece.width] + wires + guideway
        dearest[piece.cell] = max(upkeep, dearest.get(piece.cell, 0.0))
    return sum(dearest.values())


# What parts a line of the books from the good it was earned on: "cargo: coal".
OF_GOOD = ": "


@cache
def line_of(what: str, good: Good) -> str:
    """The line of the books for what one good earned under a heading, such as cargo."""
    return f"{what}{OF_GOOD}{good.value}"


def in_all(books: Mapping[str, float]) -> dict[str, float]:
    """Books with the lines of every good under one heading added up."""
    added: dict[str, float] = defaultdict(float)
    for line, amount in books.items():
        added[line.partition(OF_GOOD)[0]] += amount
    return added


# The goods by the names the books have them under, and those whose fares have a heading of
# their own.
_GOODS = {good.value: good for good in Good}
_FARES = {good.value: good for good in TRAVELLERS}


@dataclass
class Finances:
    cash: float = START_CASH
    # Money in (above 0) and out (below 0) this month, a line for each good it was earned on
    # (line_of), and last month, by what it was for.
    month: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    last_month: dict[str, float] = field(default_factory=dict)
    # Each year's money in and out, in the same lines as the month, as months close; and the year of the
    # month on the books now, None until the first month closes.
    years: dict[int, dict[str, float]] = field(default_factory=dict)
    books_year: int | None = None
    # Each month's money in and out as months close: its year, its month in that year from 0,
    # and what it went on.
    months: list[tuple[int, int, dict[str, float]]] = field(default_factory=list)

    def can_afford(self, price: float) -> bool:
        return price <= self.cash + EPSILON

    def short_of(self, price: float, what: str) -> str | None:
        """Why the player can't pay for something: "{what} costs $X; you have $Y."; None if
        they can."""
        if self.can_afford(price):
            return None
        return f"{what} costs {dollars(price)}; you have {dollars(self.cash)}."

    def pay(self, price: float, what: str) -> bool:
        """Spends the price if there is cash enough; whether it was paid."""
        if not self.can_afford(price):
            return False
        self.spend(price, what)
        return True

    def spend(self, amount: float, what: str) -> None:
        self.cash -= amount
        self.month[what] -= amount

    def earn(self, amount: float, what: str, good: Good | None = None) -> None:
        self.cash += amount
        self.month[what if good is None else line_of(what, good)] += amount

    def so_far(self) -> dict[str, float]:
        """This month's money in and out by what it was for."""
        return in_all(self.month)

    def close_month(self, year: int | None = None) -> None:
        """Starts a new month in the ledger, in `year` if given, adding the month just ended to
        its year's books."""
        filed = self.books_year if self.books_year is not None else year
        if filed is not None:
            books = self.years.setdefault(filed, {})
            for what, amount in self.month.items():
                books[what] = books.get(what, 0.0) + amount
            self.months.append((filed, self._month_number(filed), dict(self.so_far())))
        if year is not None:
            self.books_year = year
        self.last_month = dict(self.so_far())
        self.month = defaultdict(float)

    def _month_number(self, year: int) -> int:
        """Which month of `year` the month on the books now is, from 0."""
        if self.months and self.months[-1][0] == year:
            return self.months[-1][1] + 1
        return 0

    def periods(self, length: int, year: int) -> list[tuple[int, int, dict[str, float]]]:
        """Money in and out over every period of `length` months (1, 3 or 12) so far, oldest
        first: its year, which of that year's periods it is from 0, and what it went on. The last
        holds the month on the books now, in `year` until a month has closed."""
        found: dict[tuple[int, int], dict[str, float]] = {}
        filed = [*self.months]
        now = self.books_year if self.books_year is not None else year
        filed.append((now, self._month_number(now), self.so_far()))
        for at, month, books in filed:
            period = found.setdefault((at, month // length), {})
            for what, amount in books.items():
                period[what] = period.get(what, 0.0) + amount
        return [(at, index, books) for (at, index), books in sorted(found.items())]

    def year_books(self, year: int) -> dict[str, float]:
        """A year's money in and out in the lines of the books, with this month's if it is on
        the books now."""
        books = dict(self.years.get(year, {}))
        if year == self.books_year or (self.books_year is None and year not in self.years):
            for what, amount in self.month.items():
                books[what] = books.get(what, 0.0) + amount
        return books

    def by_good(self, year: int) -> dict[Good, float]:
        """What each good earned in a year: its freight or fares, and what the player's own
        buildings sold of it."""
        earned: dict[Good, float] = {}
        for line, amount in self.year_books(year).items():
            heading, _, name = line.partition(OF_GOOD)
            good = _GOODS.get(name) or _FARES.get(heading)
            if good is not None:
                earned[good] = earned.get(good, 0.0) + amount
        return earned
