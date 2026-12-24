"""What growth keeps from month to month, as a start has it: where its luck stands, the served points and the highest
chance of each line of buildings, who starves and for how long, and what orders, one-off buildings and wars put up."""

from parts.growth import part

from railroads.saves import SavedGame


def note(saved: SavedGame) -> object:
    return part(saved)
