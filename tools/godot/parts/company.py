"""The company's target and worth month by month, and what happened each year."""

from railroads.saves import SavedGame


def part(saved: SavedGame) -> object:
    goal, history = saved.game.goal, saved.game.growth.history
    first = saved.clock.first_year
    return {
        "goal": {
            "difficulty": goal.difficulty,
            "values": goal.values,
            "months_in_red": goal.months_in_red,
            "reached": goal.reached,
            "met": goal.met,
            "bankrupt": goal.bankrupt,
            "warned": goal.warned,
            "news": goal.news,
        },
        "years": [
            [year, history.stations[year], history.population[year]]
            for year in sorted(history.stations)
            if year >= first
        ],
        "delivered": [[year, dict(cars)] for year, cars in sorted(history.delivered.items())],
    }
