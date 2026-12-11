"""Where buildings stand on a map.

A cell's room is split into CELL_SPACE slots in a ring round its centre, each facing one edge of
the hex, and each building stands in the middle of the slots it takes (laid_out): six houses make
a ring of roofs, a works taking half the cell lies on its upper or lower half, or stands on its
right or left one where track leaves it no half to lie on, the rest round it, and track keeps its
way through. Zoomed out, buildings show as coloured dots there
(railroads.ui.buildings); close up they are sprites in the pixel art (see railroads.ui.pixel), which
is also painted where imgui is not loaded, as in web workers, so nothing here needs it.
"""

import math
import weakref
from dataclasses import dataclass
from typing import Self

import numpy as np
import numpy.typing as npt

from railroads.sim.constructions import (
    CELL_SPACE,
    HALF_SPACE,
    HALVES,
    MAX_TURN_DEG,
    TURN_SLACK_DEG,
    Building,
    BuildingKind,
    Construction,
    Constructions,
    Track,
    clear_halves,
)
from railroads.sim.grids import Cell, FloatArray, Grid
from railroads.ui.pixel.noise import table_hash
from railroads.ui.pixel.track_art import DOUBLE_SPACING

# How far from its cell's middle a building taking one sixth stands, in cells: a quarter of the
# way out, as clear of the fence round the cell as of the sixths beside it.
SIXTH_RADIUS = 0.25
# How far from its cell's middle the sixths of a building taking more than one lie, in cells: it
# stands in the middle of theirs.
SLOT_RADIUS = 0.3
# How far from its cell's middle a farmstead stands at the back of the field filling its cell,
# in cells, and how far either side of straight back it may stand, in radians: straight back, in
# the top corner of the hex, its buildings along the two edges meeting there.
FARMSTEAD_OUT = 0.42
FARMSTEAD_SWING = 0.0
# How far in front of its farmstead a field or grove begins, in cells: at a straight headland
# square to the way the farmstead stands from the cell's middle, all behind it left to the
# farmyard.
FARMSTEAD_HEADLAND = 0.14
# How far from its cell's middle the open middle of a field filling its cell lies, in cells,
# straight across the cell from its farmstead.
FIELD_MIDDLE_OUT = 0.14
# One field of wheat or maize in about EASTER_EGG_ODDS, picked by its cell's random number
# (EASTER_EGG_SEED), holds a surprise in its open middle: crop circles flattened into the wheat, or
# a flying saucer hovering over the maize it pressed flat (railroads.ui.pixel.crops).
EASTER_EGG_ODDS = 2000
EASTER_EGG_SEED = 87
# How far from the middle of a track through its cell a building stands at least, in cells, and
# how much further for double track.
TRACK_CLEARANCE = 0.25
DOUBLE_CLEARANCE = DOUBLE_SPACING / 2


@dataclass(frozen=True)
class BuildingSpots:
    """Where each building stands, in cell units, with a number that picks its look and, for a
    building taking half its cell, how it lies on its half (railroads.sim.constructions.HALVES)."""

    x: FloatArray
    y: FloatArray
    kinds: list[BuildingKind]
    variants: list[int]
    layouts: list[str | None]

    @classmethod
    def of(
        cls, constructions: Constructions, at_back: frozenset[BuildingKind] = frozenset()
    ) -> Self:
        """Where each building stands: buildings of the kinds `at_back`, the farmsteads of
        fields filling their cell, stand at the back edge of their field, so it lies in front
        of them. A cell whose constructions are the same as last time keeps its spots."""
        known = _known(constructions, ("spots", at_back))
        x: list[float] = []
        y: list[float] = []
        kinds: list[BuildingKind] = []
        variants: list[int] = []
        layouts: list[str | None] = []
        for cell, built in constructions.cells():
            entry = known.get(cell)
            if entry is None or entry[0] != built:
                entry = (list(built), _cell_spots(constructions, cell, built, at_back))
                known[cell] = entry
            cell_x, cell_y, cell_kinds, cell_variants, cell_layouts = entry[1]
            x += cell_x
            y += cell_y
            kinds += cell_kinds
            variants += cell_variants
            layouts += cell_layouts
        return cls(np.array(x), np.array(y), kinds, variants, layouts)


def cell_spots(
    constructions: Constructions, cell: Cell, at_back: frozenset[BuildingKind] = frozenset()
) -> tuple[list[float], list[float], list[BuildingKind], list[int], list[str | None]]:
    """Where each building of one cell stands, as BuildingSpots.of finds it: x, y, kind, the
    number that picks its look and how it lies on its half, if it takes one."""
    return _cell_spots(constructions, cell, list(constructions.at(cell)), at_back)


def _cell_spots(
    constructions: Constructions,
    cell: Cell,
    built: list[Construction],
    at_back: frozenset[BuildingKind],
) -> tuple[list[float], list[float], list[BuildingKind], list[int], list[str | None]]:
    grid = constructions.tile_map.grid
    row, col = cell
    center_x, center_y = grid.center(row, col)
    x, y, kinds, variants, layouts = [], [], [], [], []
    first = 0
    for one, (sides, layout) in zip(built, laid_out(constructions, cell, built), strict=True):
        start, first = first, first + one.space
        if not isinstance(one, Building):
            continue
        if one.kind in at_back:
            dx, dy = farmstead_offset(first_edge(row, col))
            x.append(center_x + dx)
            y.append(center_y + dy)
        else:
            angles = 2 * math.pi * np.array(sides) / CELL_SPACE
            radius = SIXTH_RADIUS if len(sides) == 1 else SLOT_RADIUS
            spot = (
                center_x + radius * float(np.cos(angles).mean()),
                center_y + radius * float(np.sin(angles).mean()),
            )
            spot = _clear_of_track(constructions, cell, spot)
            x.append(spot[0])
            y.append(spot[1])
        kinds.append(one.kind)
        variants.append(row * 7 + col * 13 + start)
        layouts.append(layout)
    return x, y, kinds, variants, layouts


def laid_out(
    constructions: Constructions, cell: Cell, built: list[Construction] | None = None
) -> list[tuple[tuple[int, ...], str | None]]:
    """Which sixths of the cell each of its constructions takes, by the edges they face, and how
    each building taking half the cell lies on its half (HALVES): track keeps its way and takes
    none; every building taking half the cell takes the first of its halves no track runs into
    and nothing took before it (clear_halves), lying on the upper or lower half, the one tried
    first differing from cell to cell, and standing on the right or left one only where track
    leaves it neither or a minor river runs through fewer of its sixths there; and the rest take as
    many sixths side by side as they need, the first free ones round the cell from its first edge
    (first_edge), those track runs past or a minor river runs through last. On a grid of squares,
    which has no sixths, each takes its slots round the cell in turn."""
    built = list(constructions.at(cell)) if built is None else built
    grid = constructions.tile_map.grid
    links = int(constructions.tile_map.stream[cell])
    key = (grid, cell, tuple(built), links)
    found = _LAID_OUT.get(key)
    if found is None:
        if len(_LAID_OUT) > LAID_OUT_KEPT:
            _LAID_OUT.clear()
        found = _LAID_OUT[key] = _laid_out(grid, cell, built, links)
    return found


# laid_out of every cell asked about, by the grid, the cell, what stands in it and the ways a minor
# river runs through it, which is all it depends on: the scenery asks for every cell of the map each
# month, and few change; at most LAID_OUT_KEPT of them.
LAID_OUT_KEPT = 200_000
_LAID_OUT: dict[
    tuple[Grid, Cell, tuple[Construction, ...], int], list[tuple[tuple[int, ...], str | None]]
] = {}


def _laid_out(
    grid: Grid, cell: Cell, built: list[Construction], links: int
) -> list[tuple[tuple[int, ...], str | None]]:
    row, col = cell
    edge = first_edge(row, col)
    ring = [(edge + slot) % CELL_SPACE for slot in range(CELL_SPACE)]
    if grid.kind != "hex":
        laid: list[tuple[tuple[int, ...], str | None]] = []
        first = 0
        for one in built:
            start, first = first, first + one.space
            laid.append((tuple(ring[slot % CELL_SPACE] for slot in range(start, first)), None))
        return laid
    pieces = [one.ends for one in built if isinstance(one, Track)]
    points = {point for ends in pieces for point in ends}
    past = _track_past(grid, pieces)
    wet = {side for side in range(CELL_SPACE) if links >> side & 1}
    for side in wet:
        past[side] += RIVER_PAST
    tried = []
    for layout, halves in HALVES.items():
        turn = (row * 7 + col * 13) % len(halves)
        tried += [(layout, half) for half in halves[turn:] + halves[:turn]]
    tried.sort(key=lambda way: len(wet.intersection(way[1])))
    clear = clear_halves(grid, points)
    taken: set[int] = set()
    found: list[tuple[tuple[int, ...], str | None] | None] = [None] * len(built)
    for at, one in enumerate(built):
        if isinstance(one, Building) and one.space == HALF_SPACE:
            free = [(layout, half) for layout, half in tried if taken.isdisjoint(half)]
            layout, half = next(
                ((layout, half) for layout, half in free if (layout, half) in clear),
                free[0] if free else (None, ()),
            )
            if layout is not None:
                found[at] = (half, layout)
                taken.update(half)
    for at, one in enumerate(built):
        if found[at] is not None:
            continue
        if isinstance(one, Track):
            found[at] = ((), None)
            continue
        sides = _side_by_side(ring, taken, past, one.space)
        found[at] = (sides, None)
        taken.update(sides)
    return [entry for entry in found if entry is not None]


# How hard a minor river runs through the sixth of a cell facing the edge it leaves by, as
# _track_past counts track running through one.
RIVER_PAST = 2


def _track_past(grid: Grid, pieces: list[tuple[int, int]]) -> dict[int, int]:
    """How hard track runs past each sixth of a cell, by the track points its pieces leave by:
    through the sixth, out by the middle of its edge, 2; along its side, out by a corner of it,
    1; and round it, in the sixth between the ends of a bend as sharp as track turns, which
    the bend cuts into, 1."""
    past = dict.fromkeys(range(CELL_SPACE), 0)
    count = len(grid.track_points())
    for point in {point for ends in pieces for point in ends}:
        side, corner = divmod(point * CELL_SPACE * 2 // count, 2)
        if corner:
            past[side] += 1
            past[(side + 1) % CELL_SPACE] += 1
        else:
            past[side] += 2
    for start, end in pieces:
        if grid.track_turn(start, end) < MAX_TURN_DEG - TURN_SLACK_DEG:
            continue
        inside = (start + end) // 2 + (count // 2 if abs(end - start) > count // 2 else 0)
        side, corner = divmod(inside % count * CELL_SPACE * 2 // count, 2)
        if not corner:
            past[side] += 1
    return past


def _side_by_side(
    ring: list[int], taken: set[int], past: dict[int, int], space: int
) -> tuple[int, ...]:
    """`space` free sixths side by side round the ring, those track runs past least, the first
    round the ring of those; any free ones where no such run is left."""
    runs = [
        tuple(ring[(start + step) % CELL_SPACE] for step in range(space))
        for start in range(CELL_SPACE)
    ]
    free = [run for run in runs if taken.isdisjoint(run)]
    if free:
        return min(free, key=lambda run: sum(past[side] for side in run))
    left = [side for side in ring if side not in taken]
    return tuple((left + ring)[:space])


# What was worked out per cell, for each Constructions and question, with a copy of the cell's
# constructions it was worked out from. The copy must stay a list: compared with the cell's own
# list, a tuple would never be equal and nothing would be kept.
_KNOWN: weakref.WeakKeyDictionary[Constructions, dict[object, dict[Cell, tuple]]] = (
    weakref.WeakKeyDictionary()
)


def _known(constructions: Constructions, question: object) -> dict[Cell, tuple]:
    return _KNOWN.setdefault(constructions, {}).setdefault(question, {})


@dataclass(frozen=True)
class Plot:
    """The wedge of a cell a field covers, as wide as its share of the cell's space: `facing`
    points from the cell's centre into the middle of it, and `spread` is the cosine of the angle
    from there to either edge, so a field of half the space covers half the cell."""

    cell: Cell
    facing: tuple[float, float]
    spread: float = 0.0

    def covers(self, across: FloatArray, along: FloatArray) -> npt.NDArray[np.bool_]:
        """Which points, given by their offsets from the cell's centre, lie in the plot."""
        toward = self.facing[0] * across + self.facing[1] * along
        return toward >= self.spread * np.hypot(across, along)


def plots_of(
    constructions: Constructions, kinds: tuple[BuildingKind, ...]
) -> dict[BuildingKind, list[Plot]]:
    """Each field of these kinds, on the side of its cell that its slots take up. A cell whose
    constructions are the same as last time keeps its plots."""
    known = _known(constructions, ("plots", kinds))
    plots: dict[BuildingKind, list[Plot]] = {kind: [] for kind in kinds}
    for cell, built in constructions.cells():
        entry = known.get(cell)
        if entry is None or entry[0] != built:
            entry = (list(built), _cell_plots(constructions, cell, built, plots))
            known[cell] = entry
        for kind, plot in entry[1]:
            plots[kind].append(plot)
    return plots


def _cell_plots(
    constructions: Constructions,
    cell: Cell,
    built: list[Construction],
    kinds: dict[BuildingKind, list[Plot]],
) -> list[tuple[BuildingKind, Plot]]:
    found = []
    for one, (sides, _) in zip(built, laid_out(constructions, cell, built), strict=True):
        if isinstance(one, Building) and one.kind in kinds:
            middle = (sides[0] - 0.5 + one.space / 2) / CELL_SPACE
            angle = 2 * math.pi * middle
            spread = math.cos(math.pi * one.space / CELL_SPACE)
            facing = (math.cos(angle), math.sin(angle))
            found.append((one.kind, Plot(cell, facing, spread)))
    return found


def _clear_of_track(
    constructions: Constructions, cell: Cell, spot: tuple[float, float]
) -> tuple[float, float]:
    """The spot moved, if it must be, straight away from any track through the cell until it
    stands TRACK_CLEARANCE from the track's middle, so the building stands beside the line
    rather than on it."""
    pieces = constructions.track_at(cell)
    if not pieces:
        return spot
    grid = constructions.tile_map.grid
    steps = grid.track_steps() / 2
    cx, cy = (float(v) for v in grid.center(*cell))
    x, y = spot
    for _ in range(3):
        nearest, away = math.inf, (0.0, 0.0)
        for piece in pieces:
            clearance = TRACK_CLEARANCE + DOUBLE_CLEARANCE * (int(piece.width) - 1)
            for point in piece.ends:
                ex, ey = cx + float(steps[point][0]), cy + float(steps[point][1])
                dx, dy = ex - cx, ey - cy
                length = math.hypot(dx, dy) or 1.0
                t = max(0.0, min(1.0, ((x - cx) * dx + (y - cy) * dy) / length**2))
                px, py = cx + dx * t, cy + dy * t
                gap = math.hypot(x - px, y - py)
                if gap - clearance < nearest:
                    nearest = gap - clearance
                    if gap > 1e-6:
                        away = ((x - px) / gap, (y - py) / gap)
                    else:
                        away = (-dy / length, dx / length)
        if nearest >= 0:
            break
        x, y = x - away[0] * nearest, y - away[1] * nearest
    return x, y


def farmstead_turn(edge: int) -> float:
    """Which way from its cell's middle the farmstead of a field filling its cell stands, in
    radians, in a cell whose first slot faces `edge` (first_edge): about straight back, swung up
    to FARMSTEAD_SWING either way from cell to cell."""
    return -math.pi / 2 + FARMSTEAD_SWING * math.sin(_edge_turn(edge) * 37)


def farmstead_offset(edge: int) -> tuple[float, float]:
    """Where the farmstead of a field filling its cell stands from the cell's middle, in cells,
    in a cell whose first slot faces `edge` (first_edge)."""
    turn = farmstead_turn(edge)
    return FARMSTEAD_OUT * math.cos(turn), FARMSTEAD_OUT * math.sin(turn)


def field_middle(edge: int) -> tuple[float, float]:
    """Where the open middle of a field filling its cell lies from the cell's middle, in cells,
    in a cell whose first slot faces `edge` (first_edge): FIELD_MIDDLE_OUT straight across the cell
    from its farmstead."""
    turn = farmstead_turn(edge)
    return -FIELD_MIDDLE_OUT * math.cos(turn), -FIELD_MIDDLE_OUT * math.sin(turn)


def easter_egg(row: int, col: int) -> bool:
    """Whether a field of wheat or maize in this cell holds its surprise (EASTER_EGG_ODDS)."""
    return bool(table_hash(row, col, EASTER_EGG_SEED) > np.float32(1 - 1 / EASTER_EGG_ODDS))


def first_edge(row: int, col: int) -> int:
    """The edge of a cell its first slot faces, which differs from cell to cell so towns do not
    look ruled; slot i faces the edge after it (railroads.ui.pixel.town_roads)."""
    return (row * 7 + col * 13) % CELL_SPACE


def _edge_turn(edge: int) -> float:
    """How far the slots of a cell whose first slot faces `edge` are turned, in whole slots, so
    each slot faces the middle of one edge of its hex: the hex's corners lie half a slot either
    side of an edge's middle."""
    return 2 * math.pi * (edge - 0.5) / CELL_SPACE
