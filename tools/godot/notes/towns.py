"""The town of every cell whose buildings send passengers, and the number the next town gets."""

import numpy as np

from railroads.saves import SavedGame


def note(saved: SavedGame) -> object:
    towns = saved.game.growth.towns
    held = np.argwhere((towns.town > 0) & (towns.sending > 1e-9)).tolist()
    return {"next": towns._next, "cells": [[cell, int(towns.town[tuple(cell)])] for cell in held]}
