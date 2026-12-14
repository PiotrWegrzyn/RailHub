"""Monthly summaries: what was built and pulled down within reach of each station (the cells it
gathers goods from) when a month turned over, worked out from the changes growth logged while the
month ran (railroads.sim.growth), so a month costs what changed rather than the stations' reach."""

from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from railroads.sim.constructions import BuildingKind
from railroads.sim.grids import Cell, Grid, flat_within_any


@dataclass(frozen=True, slots=True)
class StationSummary:
    station: Cell
    # How many more (or, below 0, fewer) of each kind stand within the station's reach.
    changes: Mapping[BuildingKind, int]
    # The cells within reach whose buildings changed.
    cells: tuple[Cell, ...]


@dataclass(frozen=True, slots=True)
class MonthSummary:
    date: str
    stations: tuple[StationSummary, ...]

    @property
    def built(self) -> int:
        return sum(n for s in self.stations for n in s.changes.values() if n > 0)

    @property
    def pulled_down(self) -> int:
        return -sum(n for s in self.stations for n in s.changes.values() if n < 0)


@dataclass(frozen=True, slots=True)
class NewBuildings:
    """How many buildings of a kind a month put up in a cell, and how many `stood` there before
    them."""

    cell: Cell
    kind: BuildingKind
    count: int
    stood: int = 0


def new_buildings(
    summary: MonthSummary,
    logged: Mapping[tuple[Cell, BuildingKind], int],
    standing: Callable[[Cell, BuildingKind], int],
) -> tuple[NewBuildings, ...]:
    """The buildings the month's summary counts as built, cell by cell, from the changes it was
    worked out from and how many of a kind are `standing` in a cell now."""
    built = {
        (cell, kind)
        for station in summary.stations
        for kind, count in station.changes.items()
        if count > 0
        for cell in station.cells
    }
    return tuple(
        NewBuildings(cell, kind, count, standing(cell, kind) - count)
        for (cell, kind), count in logged.items()
        if count > 0 and (cell, kind) in built
    )


class Reach:
    """The cells within reach of each station, worked out once per set of stations and reaches."""

    def __init__(self, grid: Grid) -> None:
        self.grid = grid
        self._stations: tuple[tuple[Cell, int, tuple[Cell, ...]], ...] = ()
        self._cells: dict[Cell, tuple[npt.NDArray[np.intp], npt.NDArray[np.intp]]] = {}

    def of(
        self,
        stations: list[Cell],
        radius: Callable[[Cell], int],
        platforms: Callable[[Cell], list[Cell]] = lambda _: [],
    ) -> dict[Cell, tuple[npt.NDArray[np.intp], ...]]:
        """Each station's cells within `radius` of it or any of its `platforms`."""
        key = tuple((station, radius(station), tuple(platforms(station))) for station in stations)
        if key != self._stations:
            self._stations = key
            self._cells = {}
            for station, steps, added in key:
                flat = flat_within_any(self.grid, (station, *added), steps).cells
                self._cells[station] = np.divmod(flat, self.grid.cols)
        return self._cells  # type: ignore[return-value]


def summarize(
    date: str,
    kinds: Collection[BuildingKind],
    reach: Mapping[Cell, tuple[npt.NDArray[np.intp], ...]],
    logged: Mapping[tuple[Cell, BuildingKind], int],
) -> MonthSummary | None:
    """What changed within each station's reach, from the net change in each cell's count of
    each kind logged over the month (Growth.log_changes), the kinds in the order of `kinds`; None
    when nothing did."""
    moved: dict[Cell, dict[BuildingKind, int]] = {}
    for (cell, kind), change in logged.items():
        if change:
            moved.setdefault(cell, {})[kind] = change
    if not moved:
        return None
    stations = []
    order = {kind: index for index, kind in enumerate(kinds)}
    for station, (rows, cols) in reach.items():
        reached = zip(rows.tolist(), cols.tolist(), strict=True)
        cells = tuple(cell for cell in reached if cell in moved)
        totals: dict[BuildingKind, int] = {}
        for cell in cells:
            for kind, change in moved[cell].items():
                totals[kind] = totals.get(kind, 0) + change
        changes = {
            kind: totals[kind]
            for kind in sorted((k for k in totals if totals[k] and k in order), key=order.get)
        }
        if changes:
            stations.append(StationSummary(station, changes, cells))
    if not stations:
        return None
    return MonthSummary(date, tuple(stations))
