"""How far goods go on their own: LOCAL_REACH cells, losing a share of the amount with each one
(REACH_SHARES), further for goods that go by wire (WIRED_REACH, WIRED_SHARES), and the rings of
cells around every cell they go out in."""

from dataclasses import dataclass
from functools import cache

import numpy as np
import numpy.typing as npt

from railroads.sim.goods import WIRED, Good
from railroads.sim.grids import Grid, parity_steps

# A whole seller's month in twenty-firsts: the Fibonacci number the falloff starts from.
WHOLE = 21

# How many Fibonacci numbers higher every ring's share of goods that go only by wire is.
WIRED_SHIFT = 2


def fibonacci_falloff(shift: int) -> tuple[float, ...]:
    """The most of a seller's month a cell can take, by how many cells away from it it is: the
    Fibonacci numbers from `shift` above WHOLE down to 1, in twenty-firsts, at most all of it."""
    numbers = [1, 2]
    while numbers[-1] < WHOLE:
        numbers.append(numbers[-1] + numbers[-2])
    for _ in range(shift):
        numbers.append(numbers[-1] + numbers[-2])
    return tuple(min(number, WHOLE) / WHOLE for number in reversed(numbers))


# All of it in the seller's own cell, then 13, 8, 5, 3, 2 and 1 twenty-firsts, and nothing from
# LOCAL_REACH + 1 cells away.
REACH_SHARES = fibonacci_falloff(0)

LOCAL_REACH = len(REACH_SHARES) - 1

# Goods that go only by wire: all of it up to two cells away, then 13 twenty-firsts and on down to
# 1 at WIRED_REACH cells.
WIRED_SHARES = fibonacci_falloff(WIRED_SHIFT)

WIRED_REACH = len(WIRED_SHARES) - 1


# The cells of -1 around the map that let MonthOfTrade._pairs look WIRED_REACH cells out from any
# cell without checking for the edge.
RING_PAD = WIRED_REACH


def shares_of(good: Good) -> tuple[float, ...]:
    """The most of a seller's month of `good` a cell can take, by how many cells away it is."""
    return WIRED_SHARES if good in WIRED else REACH_SHARES


def reach_of(good: Good) -> int:
    """How many cells out `good` goes on its own."""
    return len(shares_of(good)) - 1


def ring_starts(away: npt.NDArray[np.intp | np.float64]) -> tuple[int, ...]:
    """Where the pairs of each distance start among pairs in order of how far apart they are, and
    where the last ends."""
    return (0, *(np.flatnonzero(np.diff(away)) + 1).tolist(), away.size)


class Neighbourhoods:
    """Every cell's neighbours, as flat indices."""

    def __init__(self, grid: Grid) -> None:
        rows, cols = grid.neighbour_index_grids()
        own = np.indices(grid.shape)
        real = ((rows != own[0]) | (cols != own[1])).reshape(len(rows), -1)
        index = np.ravel_multi_index((rows, cols), grid.shape).reshape(len(rows), -1)
        # Off the map, a neighbour points at one extra cell past the last.
        self.index = np.where(real, index, grid.rows * grid.cols)


@dataclass(frozen=True, slots=True, eq=False)
class Rings:
    """The steps to every cell up to RING_PAD cells away, nearest first, as row and column
    steps for even rows and for odd rows, and how far each step goes."""

    rows: tuple[npt.NDArray[np.intp], npt.NDArray[np.intp]]
    cols: tuple[npt.NDArray[np.intp], npt.NDArray[np.intp]]
    away: npt.NDArray[np.intp]


@cache
def rings_of(grid: Grid) -> Rings:
    even, odd = parity_steps(grid, RING_PAD)
    rows, cols = (
        tuple(np.array([offset[part] for offset in steps], dtype=np.intp) for steps in (even, odd))
        for part in (0, 1)
    )
    away = np.array([offset[2] for offset in odd], dtype=np.intp)
    return Rings((rows[0], rows[1]), (cols[0], cols[1]), away)


@dataclass(frozen=True, slots=True, eq=False)
class Around:
    """Every cell's cells up to `steps` away but itself, as flat indices, a row for each step
    offset, the nearest first, with how far each row is (`away`); off the map, one cell past the
    last."""

    index: npt.NDArray[np.intp]
    away: npt.NDArray[np.intp]

    def within(self, steps: int) -> npt.NDArray[np.intp]:
        """The rows of cells at most `steps` away."""
        return self.index[self.away <= steps]


def around(grid: Grid, steps: int) -> Around:
    even, odd = (
        [(row, col, away) for row, col, away in side if away > 0]
        for side in parity_steps(grid, steps)
    )
    rows, cols = np.indices(grid.shape)
    on_even = rows % 2 == 0
    index = []
    for (even_row, even_col, _), (odd_row, odd_col, _) in zip(even, odd, strict=True):
        row = rows + np.where(on_even, even_row, odd_row)
        col = cols + np.where(on_even, even_col, odd_col)
        inside = (row >= 0) & (row < grid.rows) & (col >= 0) & (col < grid.cols)
        index.append(np.where(inside, row * grid.cols + col, grid.rows * grid.cols).ravel())
    away = np.array([away for _, _, away in even], dtype=np.intp)
    return Around(np.stack(index), away)
