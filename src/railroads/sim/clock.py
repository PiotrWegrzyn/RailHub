"""Game time: the calendar runs a month every SECONDS_PER_MONTH of play, from January of the year
the map's history left off, and on for ever. A map's history begins in HISTORY_START, so the
usual thousand years of it leave off in START_YEAR; play can begin as late as the year before
END_YEAR, and from START_YEAR to END_YEAR is a hundred hours at normal speed. Play can run faster,
at any of SPEEDS, or stand still.
"""

from calendar import monthrange
from dataclasses import dataclass

SECONDS_PER_MONTH = 150.0
# Months in a quarter: how long stations remember what came to them and buyers how satisfied
# they were.
QUARTER = 3
MONTHS_PER_YEAR = 12
# The year of the first steam engine on rails (railroads.sim.trains): the supply and demand boards
# turn from it, coal and wood are sold for engines from it, and play can't begin before it.
FIRST_RAILWAY_YEAR = 1804
START_YEAR = 1850
# The year every map's history begins: by default a thousand years before play.
HISTORY_START = 850
END_YEAR = 2050
SPEEDS = (1, 2, 3, 6, 10)
MONTH_NAMES = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


@dataclass
class GameClock:
    months: int = 0
    seconds: float = 0.0
    seconds_per_month: float = SECONDS_PER_MONTH
    # How many times faster than normal the game runs.
    speed: int = 1
    # The year play began, which is where the map's history left off.
    first_year: int = START_YEAR
    # Whether time stands still, whatever the speed.
    paused: bool = False

    def faster(self, steps: int) -> None:
        """Moves the speed this many steps up SPEEDS, or down for steps below 0, staying within
        them."""
        at = SPEEDS.index(self.speed) if self.speed in SPEEDS else 0
        self.speed = SPEEDS[max(0, min(len(SPEEDS) - 1, at + steps))]

    def months_in(self, seconds: float) -> float:
        """How much of a month `seconds` of play make at the current speed."""
        return 0.0 if self.paused else seconds * self.speed / self.seconds_per_month

    def advance(self, seconds: float) -> int:
        """Lets `seconds` of play pass at the current speed; returns how many months turned
        over."""
        if self.paused:
            return 0
        self.seconds += seconds * self.speed
        turned = int(self.seconds // self.seconds_per_month)
        self.seconds -= turned * self.seconds_per_month
        self.months += turned
        return turned

    @property
    def date(self) -> str:
        return self.date_of(self.months)

    @property
    def day(self) -> int:
        """Which day of the month it is."""
        days = self._days
        return min(days, 1 + int(days * self.seconds / self.seconds_per_month))

    def turn_to_day(self, day: int) -> None:
        """Sets the clock to the middle of a day of the month it is in."""
        self.seconds = self.seconds_per_month * (day - 0.5) / self._days

    @property
    def _days(self) -> int:
        """How many days the month has."""
        year, month = divmod(self.months, MONTHS_PER_YEAR)
        return monthrange(self.first_year + year, month + 1)[1]

    def date_of(self, months: int) -> str:
        """The date this many months after play began."""
        year, month = divmod(months, MONTHS_PER_YEAR)
        return f"{MONTH_NAMES[month]} {self.first_year + year}"
