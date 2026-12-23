"""A saved game the questions are asked of, and how cells are written."""

from typing import Any

from railroads.sim import tiles, year_caches
from railroads.sim.grids import Cell


class Asked:
    def __init__(self, saved: Any, every_cell: bool = False) -> None:
        self.saved = saved
        # Whether to tell of every cell with buildings, or of a few with something of everything.
        self.every_cell = every_cell
        self.game = saved.game
        self.clock = saved.clock
        self.railway = saved.game.railway
        tiles.activate(self.railway.tiles)
        year_caches.forget()


def cell(at: Cell) -> list[int]:
    """A cell as the windows write it: its column, then its row."""
    return [int(at[1]), int(at[0])]


def key(at: Cell) -> str:
    return f"{at[1]},{at[0]}"
