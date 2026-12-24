"""What every port gives, takes, ships and holds."""

from parts.trade import ports

from railroads.saves import SavedGame


def note(saved: SavedGame) -> object:
    return ports(saved.game.growth)
