"""Towns as colours on the map: cells whose buildings send passengers (railroads.sim.ladders
PASSENGERS_PER_POINT) belong to a town, numbered from 1, 0 for none.

What grows on the land or is dug from it (railroads.sim.ladders OF_THE_LAND: fields, groves, herds,
woods, mines, wells) makes no town and joins none together; every other building sending passengers
does. Whenever one goes up, every cell of such buildings next to it (TOWN_REACH), its own included,
and every one on the far bank of a river at most RIVER_SPAN cells wide beside it, takes the town
that sends the most passengers there, or a new town if none does, and every other town with a cell
there joins it whole. So towns that grow into each other merge, and a house on its own starts one.
A cell with nothing but the land's own buildings belongs to a town right beside it, and further off
to none. A cell that empties leaves its town. A station belongs to the town that sends the most
passengers from the cells it hands out to, worked out when it is built and every year
(railroads.sim.railway). Passengers and mail never board for a stop of their own station's town, so
two stations in one town can't carry them to each other for pay.
"""

import numpy as np
import numpy.typing as npt

from railroads.sim.amounts import EPSILON
from railroads.sim.grids import Cell, Grid

TOWN_REACH = 1
# The widest river, in cells, that a town spans as though its banks touched.
RIVER_SPAN = 2


def _more(sent: float, change: float) -> float:
    """What is sent after a change, nothing where only rounding is left of it."""
    left = sent + change
    return left if left > EPSILON else 0.0


class Towns:
    def __init__(self, grid: Grid, rivers: npt.NDArray[np.bool_] | None = None) -> None:
        self._grid = grid
        self._rivers = np.zeros(grid.shape, dtype=bool) if rivers is None else rivers
        # Each cell's town, 0 for none, the passengers its buildings send a month, and those sent by
        # the buildings that make a town alone.
        self.town = np.zeros(grid.shape, dtype=np.int32)
        self.sending = np.zeros(grid.shape, dtype=np.float64)
        self.founding = np.zeros(grid.shape, dtype=np.float64)
        self._next = 1

    def add(self, cell: Cell, passengers: float, of_the_land: bool = False) -> None:
        """Counts buildings put up (or pulled down, below 0) in a cell that send this many
        passengers a month more; one put up paints the cells around it one town, unless it is of
        the land, which only follows the town beside it."""
        self.sending[cell] = _more(self.sending[cell], passengers)
        founded = self.founding[cell] > 0
        if of_the_land:
            if not founded:
                self._follow(cell)
            return
        self.founding[cell] = _more(self.founding[cell], passengers)
        if self.founding[cell] > 0:
            if passengers > 0:
                if not founded:
                    self.town[cell] = 0
                self._paint_around(cell)
        elif founded:
            left = self.town[cell]
            for near in self._reach(cell):
                if self.town[near] == left and not self.founding[near]:
                    self._follow(near)

    def _paint_around(self, cell: Cell) -> None:
        reach = sorted(self._reach(cell))
        around = [near for near in reach if self.founding[near] > 0]
        town = self._busiest(around)
        merged = {int(self.town[near]) for near in around} - {0, town}
        if not town:
            town = self._next
            self._next += 1
        for near in reach:
            if self.founding[near] > 0 or (self.sending[near] > 0 and not self.town[near]):
                self.town[near] = town
        if merged:
            self.town[np.isin(self.town, list(merged))] = town

    def _follow(self, cell: Cell) -> None:
        """Gives a cell with no building that makes a town the town beside it, if any."""
        self.town[cell] = 0
        if self.sending[cell] > 0:
            beside = [near for near in sorted(self._reach(cell)) if self.founding[near] > 0]
            self.town[cell] = self._busiest(beside)

    def _busiest(self, cells: list[Cell]) -> int:
        """The town whose buildings send the most passengers from these cells; 0 for none."""
        votes: dict[int, float] = {}
        for cell in cells:
            town = int(self.town[cell])
            if town:
                votes[town] = votes.get(town, 0.0) + float(self.founding[cell])
        return max(votes, key=lambda town: (round(votes[town], 6), -town), default=0)

    def _reach(self, cell: Cell) -> set[Cell]:
        """The cells next to this one, and those across a narrow river beside it."""
        reach = set(self._grid.within(cell, TOWN_REACH))
        crossed = {near for near in reach if self._rivers[near]}
        edge = crossed
        for _ in range(RIVER_SPAN - 1):
            edge = {
                far for near in edge for far in self._grid.neighbours(*near) if self._rivers[far]
            } - crossed
            crossed |= edge
        for near in crossed:
            reach.update(self._grid.neighbours(*near))
        return reach

    def settle(self, sending: npt.NDArray[np.float64], founding: npt.NDArray[np.float64]) -> None:
        """Gives the cells sending passengers their towns, the busiest first, as if each went up
        in that order and what is of the land after them: for the buildings standing when play or
        a map begins."""
        self.town[:] = 0
        self.sending[:] = 0.0
        self.founding[:] = 0.0
        self._next = 1
        for sent, of_the_land in ((founding, False), (sending - founding, True)):
            flat = np.flatnonzero(sent.ravel() > EPSILON)
            order = flat[np.argsort(-sent.ravel()[flat], kind="stable")]
            for index in order.tolist():
                cell = divmod(index, self._grid.cols)
                self.add(cell, float(sent[cell]), of_the_land)

    def most_in(self, cells: npt.NDArray[np.intp]) -> int:
        """The town sending the most passengers from these cells, as flat indices; 0 for none."""
        towns = self.town.ravel()[cells]
        sending = self.sending.ravel()[cells]
        held = (towns > 0) & (sending > 0)
        if not held.any():
            return 0
        totals = np.bincount(towns[held], weights=sending[held])
        return int(np.argmax(totals))
