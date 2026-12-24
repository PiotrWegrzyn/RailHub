"""The company's cash and its books."""

from railroads.saves import SavedGame


def part(saved: SavedGame) -> object:
    return saved.game.railway.finances
