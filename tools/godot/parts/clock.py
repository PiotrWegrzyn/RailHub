"""The date: months played since January of the first year, and how far into the month it is. A start
stands still until the player lets it go on, as a new game does."""

from railroads.saves import SavedGame


def part(saved: SavedGame) -> dict[str, object]:
    clock = saved.clock
    return {
        "first_year": clock.first_year,
        "months": clock.months,
        "seconds": clock.seconds,
        "seconds_per_month": clock.seconds_per_month,
        "speed": clock.speed,
        "paused": True,
    }
