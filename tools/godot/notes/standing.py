"""Every building standing, in each cell in the order they were built, how many of each kind growth counts, and the
cells of forest by their number."""

import numpy as np

from railroads.saves import SavedGame
from railroads.sim.constructions import Building
from railroads.sim.tilemap import Vegetation


def note(saved: SavedGame) -> object:
    cells = {}
    for cell, here in saved.game.constructions.cells():
        kinds = [one.kind for one in here if isinstance(one, Building)]
        if kinds:
            cells[cell] = kinds
    return {
        "cells": cells,
        "kinds": {kind: many for kind, many in saved.game.growth._built.items() if many},
        "forests": np.flatnonzero(saved.game.tile_map.vegetation == Vegetation.FOREST),
    }
