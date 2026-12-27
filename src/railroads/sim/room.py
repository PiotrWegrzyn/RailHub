"""Making room on the map (railroads.sim.growth keeps one Room): moving buildings aside for the
player's track, stations and facilities and for a port, clearing a cell for a merged works, putting up a building
that found no room in its own cell nearby, such as the flats a skyscraper puts up again. A building moved aside spills: it goes up again in the nearest cell that will take it, as a
building that found no room does, the player's shares in it with it, and comes down only where no
cell within SPILL_STEPS will. A building cleared for a merged works comes down.

A building that comes up in a cell goes up in it or a cell next to it, picked at random by how
well their land suits it (scatter). One that finds no room there goes up in the nearest cell
within SPILL_STEPS that has the room and land for it and that its ladder's caps allow, chosen
among cells equally near at random by how well their land suits it.
"""

from collections.abc import Collection, Mapping
from typing import TYPE_CHECKING

import numpy as np

from railroads.sim.constructions import (
    HALF_SPACE,
    PORT_KINDS,
    Building,
    BuildingKind,
    Constructions,
)
from railroads.sim.grids import Cell
from railroads.sim.ladder_types import Ladder
from railroads.sim.ladders import LADDERS, POINTS, ladder_of
from railroads.sim.points import Points

if TYPE_CHECKING:
    from railroads.sim.growth import Growth

SPILL_STEPS = 3


def leaving_order(
    buildings: list[Building], points: Mapping[BuildingKind, tuple[Points, int]] = POINTS
) -> list[Building]:
    """The order buildings leave a cell to make room: the smallest first."""
    return sorted(
        buildings, key=lambda b: (points.get(b.kind, (Points.POPULATION, 0))[1], b.kind.value)
    )


def blocked_by_track(
    constructions: Constructions,
    cell: Cell,
    points: Collection[int] | None,
    order: Mapping[BuildingKind, tuple[Points, int]] = POINTS,
) -> list[Building]:
    """The buildings taking half the cell (HALF_SPACE) that track leaving it by `points` would
    leave no half to stand on (Constructions.clear_halves), in the order they leave: track keeps
    its way, and they move aside for it."""
    if points is None or constructions.clear_halves(cell, points):
        return []
    here = constructions.buildings_at(cell)
    return [b for b in leaving_order(here, order) if b.space == HALF_SPACE]


class Room:
    def __init__(self, growth: Growth) -> None:
        self._growth = growth

    def clear(self, cell: Cell, units: int) -> set[Cell]:
        """Makes `units` of room in the cell for a merged works, the smallest buildings first:
        each comes down, the player's shares in it with it. Returns the cells whose buildings
        changed."""
        growth = self._growth
        constructions = growth.constructions
        changed: set[Cell] = set()
        while constructions.space_left(cell) < units:
            here = constructions.buildings_at(cell)
            if not here:
                break
            growth.take_down(leaving_order(here, growth.rule.points)[0])
            changed.add(cell)
        return changed

    def move_aside(
        self,
        cell: Cell,
        units: int,
        keep_clear: Collection[Cell] = frozenset(),
        points: Collection[int] | None = None,
    ) -> set[Cell]:
        """Makes `units` of room in the cell for the player's track, station or facility, or a
        port, the smallest buildings first (railroads.sim.demolition prices them in the same order),
        after any taking half the cell that track leaving it by `points` would leave no half to
        stand on (blocked_by_track): each spills to the nearest cell outside `keep_clear` (the
        rest of the track being laid) that will take it, the player's shares in it with it, and
        comes down where none will. Returns the cells whose buildings changed."""
        growth = self._growth
        constructions = growth.constructions
        rng = np.random.default_rng(list(cell))
        changed: set[Cell] = set()
        for building in blocked_by_track(constructions, cell, points, growth.rule.points):
            changed |= self._moved(building, rng, keep_clear)
        while constructions.space_left(cell) < units:
            here = constructions.buildings_at(cell)
            if not here:
                break
            changed |= self._moved(leaving_order(here, growth.rule.points)[0], rng, keep_clear)
        return changed

    def _moved(
        self, building: Building, rng: np.random.Generator, keep_clear: Collection[Cell]
    ) -> set[Cell]:
        """Takes the building down and puts it up again in the nearest cell outside `keep_clear`
        that will take it, the player's shares in it with it (spill); returns the cells whose
        buildings changed."""
        growth = self._growth
        cell = building.cell
        port = growth.ports.port(cell) if building.kind in PORT_KINDS else None
        owned = growth.take_down(building)
        changed = {cell}
        ladder = ladder_of(building.kind, (*growth.rule.ladders, *LADDERS))
        if ladder is None:
            return changed
        spilled = self.spill(cell, ladder, rng, building.kind, keep_clear)
        changed |= spilled
        if port is not None:
            growth.ports.take(cell)
            for near in spilled:
                growth.ports.put(cell, near, port)
        if owned:
            for near in spilled:
                growth.owners.own(near, building.kind, owned)
        return changed

    def scatter(self, cell: Cell, ladder: Ladder, rng: np.random.Generator) -> set[Cell]:
        """Puts up the ladder's first kind that came up in this cell in it or a cell next to
        it, picked at random by how well their land suits it, or, where none of them will take
        it, in the nearest cell further off that will (spill); returns the cell it went up in, if
        it found one."""
        return self._put_near(cell, ladder, rng, 1, nearest_first=False) or self.spill(
            cell, ladder, rng
        )

    def spill(
        self,
        cell: Cell,
        ladder: Ladder,
        rng: np.random.Generator,
        kind: BuildingKind | None = None,
        keep_clear: Collection[Cell] = frozenset(),
    ) -> set[Cell]:
        """Puts up a kind on the ladder, by default its first, in the nearest cell but this one
        and those in `keep_clear` that will take it, picked among cells equally near at random by
        how well their land suits it; returns the cell it went up in, if it found one."""
        return self._put_near(
            cell, ladder, rng, SPILL_STEPS, nearest_first=True, kind=kind, keep_clear=keep_clear
        )

    def _put_near(
        self,
        cell: Cell,
        ladder: Ladder,
        rng: np.random.Generator,
        most: int,
        nearest_first: bool,
        kind: BuildingKind | None = None,
        keep_clear: Collection[Cell] = frozenset(),
    ) -> set[Cell]:
        growth = self._growth
        constructions, grid = growth.constructions, growth.grid
        reached = [(near, steps) for near, steps in grid.within(cell, most).items()]
        steps = np.array([step for _, step in reached])
        rows, cols = zip(*(near for near, _ in reached), strict=True)
        flat = np.ravel_multi_index((rows, cols), grid.shape)
        land = growth.land(ladder.land, flat)
        first = ladder.kinds[0] if kind is None else kind
        suits = rng.random(steps.size) ** (1.0 / np.maximum(land, 1e-12))
        order = np.lexsort((-suits, steps)) if nearest_first else np.argsort(-suits)
        for index in order.tolist():
            near = reached[index][0]
            new = Building(near, first)
            if (
                (near != cell or not nearest_first)
                and near not in keep_clear
                and land[index] > 0
                and constructions.why_not(new) is None
                and (first != ladder.kinds[0] or growth.ladder_allows(ladder, near))
            ):
                constructions.build(new)
                growth.add(near, first, 1)
                return {near}
        return set()
