"""What the company has at the end of the month."""

from railroads.saves import SavedGame


def note(saved: SavedGame) -> object:
    return saved.game.railway.finances.cash
