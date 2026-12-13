"""Where track crosses a town's road (railroads.ui.pixel.town_roads) on the level, and what each
crossing looks like, by the age of the streets and what the road is surfaced with
(railroads.ui.pixel.road_surfaces): from about 1901 planks between the rails and, across a paved
road, white gates; booms from the 1930s and half barriers from the 1970s
(railroads.ui.pixel.art.level_crossings). A dirt track gets only a St Andrew's cross, once those
come.

Track leaves a cell by the middle of an edge, square across the road along that edge, or by its top
or bottom corner, from where it runs along the middle of the road between the two cells beside it:
there it lies in the road as a tramway does and nothing closes it. No road is crossed on the level
by track on a bridge or climbing to one, in a tunnel, under a guideway alone, ending short of it at
a buffer stop, or running into an engine shed."""

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import NamedTuple, Self

import numpy as np

from railroads.sim.grids import HEX_RADIUS, Cell, FloatArray, HexGrid, IntArray
from railroads.sim.track_rules import TrackBed
from railroads.ui.pixel.art.crossing_names import hut_name, side_name
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.ground_palette import ASPHALT_HALF, PAVEMENT, ROAD_HALF, TRACK_HALF
from railroads.ui.pixel.noise import table_hash
from railroads.ui.pixel.road_paint import KIND
from railroads.ui.pixel.road_surfaces import ASPHALT, DIRT, SETTS, STREET, Streets
from railroads.ui.pixel.track_art import TrackArt, track_spread
from railroads.ui.pixel.track_ribbons import PLANKS, RUBBER, SLABS

# What closes a paved road in each age of the streets, and from which of them a dirt track has a
# St Andrew's cross.
LOOKS = {2: "gates", 3: "booms", 4: "booms", 5: "halves", 6: "halves"}
CROSSED_FROM = 3
# What lies between the rails in each age: planks, slabs of concrete and then rubber, and on a dirt
# track planks always.
PAVINGS = {2: PLANKS, 3: PLANKS, 4: PLANKS, 5: SLABS, 6: RUBBER}
# How far either side of the middle of each road what lies between the rails reaches, in metres: to
# the outer edges of its pavements.
HALVES = {
    DIRT: TRACK_HALF * CELL_METRES - 0.35,
    SETTS: ROAD_HALF * CELL_METRES,
    STREET: (ASPHALT_HALF + PAVEMENT) * CELL_METRES,
    ASPHALT: (ASPHALT_HALF + PAVEMENT) * CELL_METRES,
}
# How far from the middle of the outermost track a road is closed, in metres, and how far from there
# along the road and along the track a keeper's hut stands.
CLOSED_AT = 4.15
HUT_ALONG, HUT_ASIDE = 1.9, 10.6
# Track wider than this, in metres out from its middle, takes up the whole of a road it runs along.
ROOM_IN_ROAD = 3.0


class Paving(NamedTuple):
    """What lies between the rails of a piece of track where a road crosses it: of what it is made
    (track_ribbons.PLANKS, SLABS or RUBBER), and from how far back from where the track leaves its
    cell to how far, in metres."""

    made: int
    back: tuple[float, float]


class Exits(NamedTuple):
    """Where track with rails leaves cells on the level ground to run on, which a road there has to
    cross: each cell with the point it is left by, where on the map that is, the way the track runs
    there, as a unit vector, and how far from its middle the outermost track lies, in cells."""

    by: list[tuple[Cell, int]]
    x: FloatArray
    y: FloatArray
    ux: FloatArray
    uy: FloatArray
    spread: FloatArray

    @classmethod
    def of(cls, track: TrackArt, cells: Iterable[Cell]) -> Self:
        """The exits of the track in these cells as `track` lays it out, through stations too, but
        for those into an engine shed, whose own drawing brings its lead out to them over the
        road."""
        grid, by, spreads = track.tile_map.grid, [], []
        sheds = set(track.constructions.every_shed_cell())
        for cell in cells if isinstance(grid, HexGrid) else ():
            pieces = track.track_at(cell)
            if track.constructions.station_at(cell) is not None:
                pieces.append(track.station_piece(cell))
            for piece in pieces:
                if piece.bed != TrackBed.GROUND or not piece.rails:
                    continue
                rise, spread = track.rise_ends(piece), track_spread(piece)
                for point, up in zip(piece.ends, (rise.first, rise.second), strict=True):
                    if up or track.ends_at(piece, point):
                        continue
                    if grid.track_exit(cell, point)[0] not in sheds:
                        by.append((cell, point))
                        spreads.append(spread)
        at = np.array([cell for cell, _ in by], dtype=np.int64).reshape(-1, 2)
        x, y = grid.center(at[:, 0], at[:, 1])
        step = grid.track_steps()[[point for _, point in by]].reshape(-1, 2) / 2
        long = np.hypot(step[:, 0], step[:, 1])
        ux, uy = step[:, 0] / long, step[:, 1] / long
        return cls(by, x + step[:, 0], y + step[:, 1], ux, uy, np.array(spreads))


class Crossing(NamedTuple):
    """One crossing: where on the map, the way the track runs there, as a unit vector, how far from
    its middle the outermost track lies, in cells, the road's place in the road table and its
    surface, and whether the track runs along the road."""

    x: float
    y: float
    ux: float
    uy: float
    spread: float
    road: int
    surface: int
    along: bool


class Closure(NamedTuple):
    """Something standing at a crossing: where on the map, its sprite, and whether it is a hut."""

    x: float
    y: float
    sprite: str
    hut: bool


@dataclass(frozen=True)
class Crossings:
    """Every crossing on a map, what they look like in this age of the streets, and what lies
    between the rails at each end of each cell's track that a road crosses."""

    all: tuple[Crossing, ...] = ()
    age: int = 0
    paved: Mapping[tuple[Cell, int], Paving] = field(default_factory=dict)

    @classmethod
    def of(cls, exits: Exits, roads: FloatArray, streets: Streets) -> Self:
        """The crossings of the roads in the road table `roads`
        (railroads.ui.pixel.ground.Ground.road_table) with track leaving cells by `exits`."""
        age = streets.age
        if age not in PAVINGS or not len(roads) or not len(exits.by):
            return cls(age=age)
        crossed, passed = _roads_crossed(exits, roads), _corners_passed(exits, roads)
        found: dict[int, Crossing] = {}
        paved: dict[tuple[Cell, int], Paving] = {}
        for k in np.flatnonzero((crossed >= 0) | (passed >= 0)).tolist():
            road, widest = int(crossed[k]), int(passed[k])
            along, spread = exits.by[k][1] % 2 == 1, float(exits.spread[k])
            surface = int(roads[road, KIND]) if road >= 0 else widest
            if along:
                if widest < 0 or spread * CELL_METRES > ROOM_IN_ROAD:
                    continue
                half = HALVES[widest] * 2 / math.sqrt(3)
                short = HEX_RADIUS / 2 * CELL_METRES
                back = (0.0 if road >= 0 else short - half, short + half)
            else:
                back = (0.0, HALVES[surface])
            made = PLANKS if surface == DIRT else PAVINGS[age]
            paved[exits.by[k]] = Paving(made, back)
            if road >= 0 and (road not in found or found[road].spread < spread):
                x, y, ux, uy = (float(part[k]) for part in (exits.x, exits.y, exits.ux, exits.uy))
                found[road] = Crossing(x, y, ux, uy, spread, road, surface, along)
        return cls(tuple(found[road] for road in sorted(found)), age, paved)

    def look(self, surface: int) -> str | None:
        """What closes a road of a surface (railroads.ui.pixel.art.level_crossings.SIDES), if
        anything does."""
        if surface == DIRT:
            return "cross" if self.age >= CROSSED_FROM else None
        return LOOKS.get(self.age)

    def closures(self) -> list[Closure]:
        """What stands on both sides of every crossing to close its road, and the hut of who minds
        it: on the side towards the viewer, so no train hides it, and beside the road away from
        where signals stand (railroads.ui.pixel.signal_layer)."""
        found = []
        for each, minded in zip(self.all, _minded(self.all), strict=True):
            look = self.look(each.surface)
            if look is None or each.along:
                continue
            for side in (1.0, -1.0):
                # Away from the track along the road, and to the right of that.
                ax, ay = -each.uy * side, each.ux * side
                rx, ry = -ay, ax
                out = each.spread + CLOSED_AT / CELL_METRES
                way = round((math.degrees(math.atan2(ay, ax)) - 30) / 60) % 6
                name = side_name(look, way)
                found.append(Closure(each.x + ax * out, each.y + ay * out, name, False))
                if look != "cross" and ay > 0 and minded:
                    out += HUT_ALONG / CELL_METRES
                    aside = -HUT_ASIDE / CELL_METRES
                    x = each.x + ax * out + rx * aside
                    y = each.y + ay * out + ry * aside
                    found.append(Closure(x, y, hut_name(look), True))
        return found

    def closed(self, roads: int) -> FloatArray | None:
        """How far either side of its middle each of so many roads is closed for a train, in metres,
        and nought for those that are not; None if no road is."""
        closed = np.zeros(roads)
        for each in self.all:
            if not each.along and self.look(each.surface) not in (None, "cross"):
                closed[each.road] = each.spread * CELL_METRES + CLOSED_AT
        return closed if closed.any() else None


NO_CROSSINGS = Crossings()


def _minded(crossings: Sequence[Crossing]) -> list[bool]:
    """Whether a keeper's hut stands at each crossing: at every other one or so, as one keeper minds
    the next by a wire."""
    x, y = (np.array([each[k] for each in crossings], dtype=np.float64) for k in (0, 1))
    return (table_hash(*_placed(x, y), 671) < 0.5).tolist()


def _roads_crossed(exits: Exits, roads: FloatArray) -> IntArray:
    """The place in the road table of the road in the middle of which track leaves a cell by each
    exit, across it or along it, and -1 where there is none."""
    middles = _coded((roads[:, 0] + roads[:, 2]) / 2, (roads[:, 1] + roads[:, 3]) / 2)
    order = np.argsort(middles)
    wanted = _coded(exits.x, exits.y)
    at = order[np.minimum(np.searchsorted(middles, wanted, sorter=order), len(order) - 1)]
    return np.where(middles[at] == wanted, at, -1)


def _corners_passed(exits: Exits, roads: FloatArray) -> IntArray:
    """The surface of the widest road meeting at the corner of the cell that track leaving it along
    the middle of a road passes on its way there, by each exit: -1 where none does, and for track
    that crosses the edge of its cell. It lies HEX_RADIUS / 2 short of the exit."""
    passed = np.full(len(exits.by), -1, dtype=np.int64)
    along = np.flatnonzero(np.array([point for _, point in exits.by]) % 2 == 1)
    short = HEX_RADIUS / 2
    wanted = _coded(
        exits.x[along] - exits.ux[along] * short, exits.y[along] - exits.uy[along] * short
    )
    ends = np.concatenate([_coded(roads[:, 0], roads[:, 1]), _coded(roads[:, 2], roads[:, 3])])
    widest: dict[int, int] = {}
    for at in np.flatnonzero(np.isin(ends, wanted)).tolist():
        corner, kind = int(ends[at]), int(roads[at % len(roads), KIND])
        if corner not in widest or HALVES[kind] > HALVES[widest[corner]]:
            widest[corner] = kind
    passed[along] = [widest.get(corner, -1) for corner in wanted.tolist()]
    return passed


def _placed(x: FloatArray, y: FloatArray) -> tuple[IntArray, IntArray]:
    """The middles of edges of cells, or corners, as two whole numbers each, the same whichever cell
    they are worked out from."""
    down = np.rint(y / (HEX_RADIUS / 4)).astype(np.int64)
    return np.rint(x * 4).astype(np.int64), down


def _coded(x: FloatArray, y: FloatArray) -> IntArray:
    """The same as one whole number each."""
    across, down = _placed(x, y)
    return (across << 24) + down
