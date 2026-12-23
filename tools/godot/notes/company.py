"""What the company is worth and of what, its target, what happened each year and history's news."""

from parts.company import part

from railroads.saves import SavedGame
from railroads.sim.company import company_value


def note(saved: SavedGame) -> object:
    value = company_value(saved.game.railway)
    return {
        **part(saved),
        "worth": [value.cash, value.shares, value.stations, value.track, value.trains],
        "headlines": [
            {
                "date": one.date,
                "title": one.title,
                "story": one.story,
                "changes": [] if one.title == "Peace" else one.changes,
                "big": one.big,
            }
            for one in getattr(saved.game, "headlines", [])
        ],
    }
