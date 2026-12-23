"""The months that turned and wait to begin until the player picks the cards of a new year."""

from railroads.saves import SavedGame


def part(saved: SavedGame) -> object:
    return saved.waiting
