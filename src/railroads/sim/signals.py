"""Block signalling: how running trains keep out of each other's way (railroads.sim.railway runs
them through it).

The track outside stations is cut into blocks: each crossing or junction, with the junctions
beside it and any short single line between them, is one; plain line between them is another, cut where
single line meets double. A signal stands wherever track runs into a block from another, or out of
a station. A train runs only on track set for it: before it runs on past a signal it asks for the
way from there on, block by block, up to the first signal it could stand at without being in
anyone's way but trains following it, with room there for all of it that no other train has been
promised: in a station, which holds any number of trains, as a train standing in one holds no
track outside it; with all of it on double track (none of it beside track through a corner),
behind every train set the way there ahead of it (`_clear_behind`); or on the
single line it came along, holding no more than that line, when no other train holds any of the
way on from there to a station or double track (`_line_end`), which no train may stand on
meanwhile. The way is
set for it only once no other train holds any of it, and then all at once; until then it stands
SIGNAL_GAP short of the signal, red for it. Trains are let on in the order they asked, so as one
train frees track the train that has waited longest for it gets it first; but as a dispatcher
would, track is not kept for a train that could not go anyway, as a third train holds some of its
way, while another that would not follow that third train onto its track can use it now. A train gives up track cell by cell as its tail leaves it.
A train put first goes before every train in the queue and takes the way from those that have
not come to it, but stands clear as any train does.
Should trains still come to wait on each other in a ring, each for the next and the last for the
first, all of them standing still for RING_WAIT, one of them gives way: of those holding a way
set ahead of them that they have not come to, the one that has waited least at signals gives it
back and asks again behind the others (`untie`).

On double track trains going opposite ways keep to their own tracks and never hold each other up;
on quadruple track trains going the same way keep to its two tracks that way, taking one no train
ahead runs on, leaving one they followed onto it to run beside it, and through its junctions too,
where two trains coming together or parting run side by side, the one on the side those tracks lie
on taking the outer track (Blocks.apart). Its two-track stretches are blocks of their own, apart
from its ends where the tracks come together, so a train stands on its track short of an end until
the way through it is set, and one beside it can pass; into a station they run on up to it, so
two trains each way come in or leave at once.
A train may follow another going its way onto track that one holds, FOLLOW_GAP behind it, as long
as wherever all the trains ahead stopped it would stand clear too, and never past where theirs is
set unless it runs beside it on quadruple track; it may follow one turning off its way at a junction, or one
that came onto it there, FOLLOW_GAP behind it on the track they share, as long as the way set for
that one lets its tail clear that track (`_behind_on`); one that turned off before is no longer ahead of it. Anywhere else two trains never hold track in the same cell at once. Stations are no blocks:
any number of trains may be in one, passing each other, but never a train they follow while it
runs. Of two
trains level on one way, the one whose way is set further, else the one bought first, is ahead.
A train standing where it could not have been
let on, as when track is laid under it, takes the track under it without holding up the trains
already on it, so nothing is left stuck.
"""

import itertools
import math
import weakref
from bisect import bisect_left, bisect_right
from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import cached_property

from railroads.sim.constructions import Constructions, Track, TrackWidth, guideway_of
from railroads.sim.grids import Cell, Grid
from railroads.sim.track_network import TrackNetwork
from railroads.sim.trains import ENGINES, Claim, Point, Train

# The tracks of quadruple track each way: the inner, fast track, which express engines and
# regional units take first, and the outer, slow one, which all others take first.
FAST_LANE = 0
SLOW_LANE = 1
# How far short of a red signal a train stands, and of a train it follows, in cells.
SIGNAL_GAP = 0.15
FOLLOW_GAP = 0.5
# How far ahead of the end of the way set for it a train asks for more, in cells, so it finds
# the next signal clear without slowing for it.
SIGHT = 2.0
# Plain single line shorter than this, in cells, between junctions on both ends belongs with them,
# as no train stands in so little: one block, with signals only on the ways into it. Double track
# keeps its signals however short, as a train stands on it only where all of it fits.
SHORT_LINE = 3
# Distances along a path closer than this, in cells, are one place.
SAME = 1e-6
# How long trains waiting on each other in a ring all stand still before one gives way, in
# months: about a day.
RING_WAIT = 0.03


@dataclass(frozen=True, slots=True)
class Pass:
    """A train's way across one cell outside stations: how far along its path it enters and
    leaves the cell, and the points on the cell's edge it enters and leaves by. Track through a
    corner runs along the edge between the two cells beside it, crossing the way of any train
    crossing that edge: a train going through a corner touches both those cells (`touch`), there
    and then, coming from the middle of one cell and going on to the middle of the other."""

    cell: Cell
    start: float
    end: float
    entry: Point
    exit: Point
    touch: bool = False
    # Which track of quadruple track it takes (railroads.sim.signals.FAST_LANE): the same on
    # all other track.
    lane: int = 0


@dataclass(frozen=True, slots=True)
class SignalSpot:
    """A signal: the point on a cell's edge where track runs into a block, and which way a train
    passing it runs."""

    at: Point
    heading: Point
    cell: Cell


def rounded(point: Point) -> Point:
    """A point on the map as signalling compares them."""
    return (round(point[0], 4), round(point[1], 4))


# Each track point of each cell as signalling compares them, by grid (Blocks), kept as the
# blocks are cut again whenever track or stations change.
_ENDS: dict[Grid, dict[tuple[Cell, int], Point]] = {}


def track_point(grid: Grid, cell: Cell, end: int) -> Point:
    """A track point of a cell as signalling compares them."""
    known = _ENDS.setdefault(grid, {})
    found = known.get((cell, end))
    if found is None:
        steps = grid.track_steps()
        x, y = grid.center(*cell)
        found = rounded((float(x) + steps[end][0] / 2, float(y) + steps[end][1] / 2))
        known[cell, end] = found
    return found


class Blocks:
    """The blocks the track outside stations is cut into, and its signals, worked out once for
    each state of the track: of its rails, or with `guided` of its maglev guideways, which stand
    above the rails and are signalled apart from them."""

    def __init__(self, constructions: Constructions, guided: bool = False) -> None:
        self.version = constructions.railway_version
        # What is worked out of each train's way once for these blocks (courses), by train.
        self._courses: dict[int, Course] = {}
        grid = constructions.tile_map.grid
        stations = set(constructions.every_station_cell())
        on_level: dict[Cell, tuple[Track, ...]] = {}
        for piece in constructions.track():
            if piece.maglev if guided else piece.rails:
                on_level.setdefault(piece.cell, ())
                on_level[piece.cell] += (guideway_of(piece) if guided else piece,)

        def track_at(cell: Cell) -> tuple[Track, ...]:
            return on_level.get(cell, ())

        cells = sorted(set(on_level) - stations)
        # A flyover belongs to the line it carries, not to the track under it: the cells are cut
        # into blocks by the track on the ground, and each flyover then joins the block of its
        # line on both sides (`over`), so no signal stands at it.
        flyovers = {
            cell: piece
            for cell in cells
            for piece in track_at(cell)
            if constructions.is_flyover(piece) and len(track_at(cell)) > 1
        }
        pieces = {
            cell: tuple(p for p in track_at(cell) if p is not flyovers.get(cell)) for cell in cells
        }

        def point(cell: Cell, end: int) -> Point:
            return track_point(grid, cell, end)

        kinds = {
            cell: "junction" if len(here) > 1 else here[0].width.name.lower()
            for cell, here in pieces.items()
        }
        # The ways across each cell with a flyover, by whether they run over it or under it:
        # trains on one never hold up trains on the other.
        self.levels: dict[Cell, dict[frozenset[Point], bool]] = {
            cell: {
                frozenset(point(cell, end) for end in piece.ends): piece is flyover
                for piece in track_at(cell)
            }
            for cell, flyover in flyovers.items()
        }
        kind = kinds.__getitem__

        # Whether each cell is plain double track, and the pairs of points its double track
        # joins, where trains going opposite ways keep to their own tracks.
        # Track through a corner runs between the two cells beside it, so a train standing in
        # either would be in the way of trains on that track: no train stands there.
        flanking = {
            flank
            for cell in cells
            for piece in pieces[cell]
            for end in piece.ends
            for flank in grid.track_flanks(cell, end)
        }
        self.double = {
            cell: kind(cell) in ("double", "quadruple") and cell not in flanking for cell in cells
        }
        self.lanes: dict[Cell, set[frozenset[Point]]] = {
            cell: {
                frozenset(point(cell, end) for end in piece.ends)
                for piece in pieces[cell]
                if piece.width >= TrackWidth.DOUBLE
            }
            for cell in cells
        }
        exits = {
            (cell, end): grid.track_exit(cell, end)
            for cell in cells
            for piece in pieces[cell]
            for end in piece.ends
        }
        for cell in cells:
            for piece in pieces[cell]:
                if piece.width < TrackWidth.DOUBLE:
                    continue
                for end in piece.ends:
                    beyond, _ = exits[(cell, end)]
                    ends = frozenset(rounded(grid.center(*c)) for c in (cell, beyond))
                    for flank in grid.track_flanks(cell, end):
                        self.lanes.setdefault(flank, set()).add(ends)

        def runs_on_four(cell: Cell, end: int) -> bool:
            beyond, entry = exits[(cell, end)]
            return beyond in stations or (
                beyond in pieces
                and any(
                    piece.width == TrackWidth.QUADRUPLE and entry in piece.ends
                    for piece in pieces[beyond]
                )
            )

        # The cells of quadruple track that runs on as quadruple track at both ends, straight on
        # or through a junction, or into a station, where trains going the same way keep to two
        # tracks: two trains a way can come into a station or leave it at once.
        self.four_lanes = {
            cell
            for cell in cells
            if kind(cell) == "quadruple"
            and all(runs_on_four(cell, end) for end in pieces[cell][0].ends)
        }

        def block_kind(cell: Cell) -> str:
            """What a cell is for cutting blocks: the two-track stretches of quadruple track are
            blocks of their own, apart from its ends where its tracks come together, so a train
            stands on its own track short of them and a train beside it can pass."""
            return "lanes" if cell in self.four_lanes else kind(cell)

        links: dict[Cell, list[Cell]] = {cell: [] for cell in cells}
        for (cell, _), (beside, entry) in exits.items():
            if beside not in pieces or block_kind(beside) != block_kind(cell):
                continue
            if any(entry in other.ends for other in pieces[beside]):
                links[cell].append(beside)
        # The ways across junction cells along quadruple track, where trains going the same way
        # keep to its two tracks too, and the middle of each of those cells.
        self.laned_ways: dict[Cell, set[frozenset[Point]]] = {}
        for cell in cells:
            ways = {
                frozenset(point(cell, end) for end in piece.ends)
                for piece in pieces[cell]
                if piece.width == TrackWidth.QUADRUPLE
            }
            if kind(cell) == "junction" and ways:
                self.laned_ways[cell] = ways
        self._grid = grid
        self.middles = {cell: rounded(grid.center(*cell)) for cell in cells}
        # The cells where trains going the same way keep to the two tracks of quadruple track.
        self.lane_cells = self.four_lanes | set(self.laned_ways)
        # The ways through corners along quadruple track, where trains going the same way keep to
        # its two tracks too, by each cell beside the corner.
        self.laned_corners: dict[Cell, set[frozenset[Point]]] = {}
        for cell in self.lane_cells:
            for piece in pieces[cell]:
                if piece.width != TrackWidth.QUADRUPLE:
                    continue
                for end in piece.ends:
                    if not runs_on_four(cell, end):
                        continue
                    beyond, _ = exits[(cell, end)]
                    ends = frozenset(rounded(grid.center(*c)) for c in (cell, beyond))
                    for flank in grid.track_flanks(cell, end):
                        self.laned_corners.setdefault(flank, set()).add(ends)
        # The block of each cell outside stations.
        self.block: dict[Cell, tuple[str, int]] = {}
        groups: dict[tuple[str, int], set[Cell]] = {}
        for number, cell in enumerate(cells):
            if cell in self.block:
                continue
            group = groups[(block_kind(cell), number)] = _joined(cell, links)
            for member in group:
                self.block[member] = (block_kind(cell), number)
        parent = {block: block for block in groups}

        def root(block: tuple[str, int]) -> tuple[str, int]:
            while parent[block] != block:
                block = parent[block]
            return block

        for block, group in groups.items():
            if block[0] != "single" or len(group) >= SHORT_LINE:
                continue
            beside = {
                self.block.get(exits[(cell, end)][0])
                for cell in group
                for piece in pieces[cell]
                for end in piece.ends
            } - {block}
            if beside and all(other is not None and other[0] == "junction" for other in beside):
                for other in beside:
                    parent[root(other)] = root(block)
        merged = {root(block) for block in parent if root(block) != block}
        for cell, block in self.block.items():
            found = root(block)
            self.block[cell] = ("junction", found[1]) if found in merged else block
        # Track of a junction through a corner runs between the two cells beside it, so a train
        # standing on plain line in either would be in the way of trains through the junction:
        # those cells belong with it, and a train stands short of them.
        for cell in cells:
            if self.block[cell][0] != "junction":
                continue
            for piece in pieces[cell]:
                for end in piece.ends:
                    for flank in grid.track_flanks(cell, end):
                        if flank in self.block and self.block[flank][0] != "junction":
                            self.block[flank] = self.block[cell]
        # Each flyover's way across its cell, its block and whether a train may stand on it: in
        # the block of its line where the line runs on as the same plain track on both sides.
        self.over: dict[Cell, tuple[frozenset[Point], tuple[str, int], bool]] = {}
        for number, (cell, flyover) in enumerate(flyovers.items(), start=len(cells)):
            sides = []
            for end in flyover.ends:
                beside, entry = grid.track_exit(cell, end)
                joined = any(entry in other.ends for other in pieces.get(beside, ()))
                sides.append(self.block.get(beside) if joined else None)
            first, second = sides
            own = (flyover.width.name.lower(), number)
            if first is not None and first[0] != "junction" and second in (first, None):
                block = first
            elif second is not None and second[0] != "junction" and first is None:
                block = second
            elif first is not None and second is not None and first[0] == second[0] != "junction":
                block = first
                for other, found in self.block.items():
                    if found == second:
                        self.block[other] = first
                for other, (way, found, stands) in self.over.items():
                    if found == second:
                        self.over[other] = (way, first, stands)
            else:
                block = own
            way = frozenset(point(cell, end) for end in flyover.ends)
            stands = block[0] in ("double", "quadruple", "lanes")
            self.over[cell] = (way, block, stands)
            if flyover.width >= TrackWidth.DOUBLE:
                self.lanes.setdefault(cell, set()).add(way)
        self.spots: list[SignalSpot] = []

        def spot(cell: Cell, end: int) -> None:
            at = point(cell, end)
            x, y = grid.center(*cell)
            self.spots.append(SignalSpot(at, (float(x) - at[0], float(y) - at[1]), cell))

        for (cell, end), (beside, entry) in exits.items():
            over = self.over.get(beside)
            if over is not None and track_point(grid, beside, entry) in over[0]:
                if over[1] != self.block[cell]:
                    spot(cell, end)
                continue
            if beside in stations or self.block.get(beside, self.block[cell]) != self.block[cell]:
                spot(cell, end)
        for cell, flyover in flyovers.items():
            for end in flyover.ends:
                beside, _ = grid.track_exit(cell, end)
                if beside in stations or self.block.get(beside) != self.over[cell][1]:
                    spot(cell, end)

    @cached_property
    def spots_into(self) -> dict[tuple[str, int], list[SignalSpot]]:
        """The signals into each block."""
        into: dict[tuple[str, int], list[SignalSpot]] = {}
        for spot in self.spots:
            block = self.block.get(spot.cell)
            if block is not None:
                into.setdefault(block, []).append(spot)
        return into

    def course(self, network: TrackNetwork, train: Train) -> Course:
        """What is worked out of the train's way once for these blocks, as long as it keeps to
        the same path and is as long."""
        kept = self._courses.get(id(train))
        crossings = passes(network, train)
        length = train.length
        if kept is None or kept.crossings is not crossings or kept.length != length:
            kept = self._courses[id(train)] = Course(self, train.path, crossings, length)
        return kept

    def block_at(self, cell: Cell, entry: Point, exit_: Point) -> tuple[str, int] | None:
        """The block of a way across a cell: a flyover's own, else the cell's."""
        over = self.over.get(cell)
        if over is not None and frozenset((entry, exit_)) == over[0]:
            return over[1]
        return self.block.get(cell)

    def stands_on(self, cell: Cell, entry: Point, exit_: Point) -> bool:
        """Whether a train may stand on this way across a cell: plain double track, a flyover
        carrying it too."""
        over = self.over.get(cell)
        if over is not None and frozenset((entry, exit_)) == over[0]:
            return over[2]
        return self.double.get(cell, False)

    def middle(self, cell: Cell) -> Point:
        """The middle of a cell, whether track still runs through it or not."""
        return self.middles.get(cell) or rounded(self._grid.center(*cell))

    def apart(
        self,
        cell: Cell,
        one: tuple[Point, Point],
        other: tuple[Point, Point],
        lanes: tuple[int, int] = (0, 0),
    ) -> bool:
        """Whether two trains crossing a cell, entering and leaving by these points, on these
        tracks of quadruple track, keep apart: on double or quadruple track going opposite ways,
        or on quadruple track going the same way on different tracks; through a junction of
        quadruple track also where they come together or part, the one on the side its tracks
        that way lie on taking the outer one (_branches_apart); and wherever one runs over a
        flyover and the other under it."""
        levels = self.levels.get(cell)
        if levels is not None:
            over = levels.get(frozenset(one)), levels.get(frozenset(other))
            if None not in over and over[0] != over[1]:
                return True
            if over == (True, True):
                reverse = one[0] == other[1] and one[1] == other[0]
                return reverse and frozenset(one) in self.lanes.get(cell, set())
        if one == other:
            return lanes[0] != lanes[1] and (
                cell in self.four_lanes or self._laned(cell, one) or self._laned_corner(cell, one)
            )
        if one[0] == other[1] and one[1] == other[0]:
            return frozenset(one) in self.lanes.get(cell, set())
        if self._turns_apart(cell, one, other):
            return True
        if lanes[0] == lanes[1] or not (self._laned(cell, one) and self._laned(cell, other)):
            return False
        return self._branches_apart(cell, one, other, lanes)

    def takes_lane(self, cell: Cell, entry: Point, exit_: Point) -> bool:
        """Whether a way across a cell runs on one of the two tracks of quadruple track going
        its way, through a corner too: never one over a flyover, which carries its own line."""
        if self._laned_corner(cell, (entry, exit_)):
            return True
        if cell not in self.lane_cells:
            return False
        over = self.over.get(cell)
        if over is not None and frozenset((entry, exit_)) == over[0]:
            return False
        return cell in self.four_lanes or self._laned(cell, (entry, exit_))

    def natural_lane(self, cell: Cell, way: tuple[Point, Point]) -> int | None:
        """The track of quadruple track a way across a junction keeps apart on from every other
        way there going the same way that it comes together with or parts from
        (_branches_apart), so a train coming the other way in can run alongside; None where
        there is no such way, or no one track does."""
        entry, exit_ = way
        others = []
        for other in self.laned_ways.get(cell, ()):
            if other == frozenset(way):
                continue
            if exit_ in other and entry not in other:
                (start,) = other - {exit_}
                others.append((start, exit_))
            elif entry in other and exit_ not in other:
                (end,) = other - {entry}
                others.append((entry, end))
        if not others:
            return None
        for lane in (SLOW_LANE, FAST_LANE):
            if all(self._branches_apart(cell, way, other, (lane, 1 - lane)) for other in others):
                return lane
        return None

    def _laned(self, cell: Cell, way: tuple[Point, Point]) -> bool:
        return frozenset(way) in self.laned_ways.get(cell, ())

    def _laned_corner(self, cell: Cell, way: tuple[Point, Point]) -> bool:
        return frozenset(way) in self.laned_corners.get(cell, ())

    def _turns_apart(
        self, cell: Cell, one: tuple[Point, Point], other: tuple[Point, Point]
    ) -> bool:
        """Whether two ways across a junction going opposite ways on the double track they share
        beyond one end, one coming in by it and the other going out by it from or to another
        branch, keep apart: trains keep to the track to the left of the way they go, so the one
        going out crosses the track of the one coming in only where the branch it takes lies
        further to the left than the one the other comes from."""
        if one[1] == other[0] and one[0] != other[1]:
            shared, coming, going = one[1], one[0], other[1]
        elif one[0] == other[1] and one[1] != other[0]:
            shared, coming, going = one[0], other[0], one[1]
        else:
            return False
        doubled = self.lanes.get(cell, set())
        if frozenset(one) not in doubled or frozenset(other) not in doubled:
            return False
        middle = self.middles[cell]
        way = (shared[0] - middle[0], shared[1] - middle[1])
        left = [
            way[0] * (end[1] - middle[1]) - way[1] * (end[0] - middle[0]) for end in (coming, going)
        ]
        return left[1] < left[0] - SAME

    def _branches_apart(
        self,
        cell: Cell,
        one: tuple[Point, Point],
        other: tuple[Point, Point],
        lanes: tuple[int, int],
    ) -> bool:
        """Whether two ways going the same way across a junction of quadruple track, coming
        together at one end or parting at the other, keep apart on these tracks: trains keep to
        the tracks to the left of the way they go, the slow one outermost, so the one whose
        other end lies further to the left must take the slow track and the other the fast."""
        middle = self.middles[cell]
        if one[1] == other[1] and one[0] != other[0]:
            shared, ends, inward = one[1], (one[0], other[0]), False
        elif one[0] == other[0] and one[1] != other[1]:
            shared, ends, inward = one[0], (one[1], other[1]), True
        else:
            return False
        way = (
            (middle[0] - shared[0], middle[1] - shared[1])
            if inward
            else (shared[0] - middle[0], shared[1] - middle[1])
        )
        left = [way[0] * (end[1] - middle[1]) - way[1] * (end[0] - middle[0]) for end in ends]
        if abs(left[0] - left[1]) < SAME:
            return False
        outer = 0 if left[0] > left[1] else 1
        return lanes[outer] == SLOW_LANE and lanes[1 - outer] == FAST_LANE


def _joined(start: Cell, links: dict[Cell, list[Cell]]) -> set[Cell]:
    """The cells joined to `start`, one link after another."""
    group = {start}
    stack = [start]
    while stack:
        for beside in links[stack.pop()]:
            if beside not in group:
                group.add(beside)
                stack.append(beside)
    return group


_BLOCKS: weakref.WeakKeyDictionary[Constructions, dict[bool, Blocks]] = weakref.WeakKeyDictionary()


def blocks_of(constructions: Constructions, guided: bool = False) -> Blocks:
    """The Blocks of the track's rails, or with `guided` of its maglev guideways, worked out
    again once it changes."""
    levels = _BLOCKS.setdefault(constructions, {})
    kept = levels.get(guided)
    if kept is None or kept.version != constructions.railway_version:
        kept = levels[guided] = Blocks(constructions, guided)
    return kept


def passes(network: TrackNetwork, train: Train) -> list[Pass]:
    """The cells outside stations the train's path crosses, in order, worked out once for each
    path and again once track changes, as a station may have been built on it."""
    kept = train.path_passes
    version = network.constructions.railway_version
    if kept is not None and kept[0] is train.path and kept[1] == version:
        return kept[2]
    path = train.path
    places = network.ends(train)
    grid = network.constructions.tile_map.grid
    found: list[Pass] = []
    runs = itertools.groupby(
        range(len(path) - 1),
        key=lambda k: network.cell_at(
            ((path[k][0] + path[k + 1][0]) / 2, (path[k][1] + path[k + 1][1]) / 2)
        ),
    )
    before: Cell | None = None
    for cell, steps in runs:
        indices = list(steps)
        first, last = indices[0], indices[-1] + 1
        if before is not None and cell not in grid.neighbours(*before):
            beside = set(grid.neighbours(*before)) & set(grid.neighbours(*cell))
            way = (rounded(path[first - 1]), rounded(path[first + 1]))
            found += [Pass(flank, places[first], places[first], *way, True) for flank in beside]
        before = cell
        middle = (
            (path[first][0] + path[first + 1][0]) / 2,
            (path[first][1] + path[first + 1][1]) / 2,
        )
        if network.passing(middle)[0]:
            continue
        found.append(
            Pass(cell, places[first], places[last], rounded(path[first]), rounded(path[last]))
        )
    train.path_passes = (path, version, found)
    return found


class Course:
    """What signalling asks every frame of a train's way that stays the same as long as the train
    keeps to one path, is as long and the track is cut into the same blocks, each thing worked out
    the first time it is asked."""

    def __init__(
        self, blocks: Blocks, path: list[Point], crossings: list[Pass], length: float
    ) -> None:
        self.blocks = blocks
        self.crossings = crossings
        self.length = length
        # Where each crossing starts, and where those outside the corners start and end: both in
        # order, as the crossings follow each other along the path.
        self.starts = [crossing.start for crossing in crossings]
        self.entered = [crossing.start for crossing in crossings if not crossing.touch]
        self.left = [crossing.end for crossing in crossings if not crossing.touch]
        self.points = [_rounded(point) for point in path]
        self._ways_on: dict[float, WayOn | None] = {}

    @cached_property
    def signals(self) -> list[tuple[float, bool]]:
        """How far along the path each signal on it stands, and whether the train could stand
        there clear of all but trains following it: before a signal out of a station, or with all
        of it on plain double track."""
        found: list[tuple[float, bool]] = []
        before = None
        for crossing in self.crossings:
            if crossing.touch:
                continue
            block = self.blocks.block_at(crossing.cell, crossing.entry, crossing.exit)
            out = before is None or before[0] < crossing.start - SAME
            signal = out or block != before[1]
            before = (crossing.end, block)
            if signal:
                clear = out or self.on_double(crossing.start - self.length, crossing.start)
                found.append((crossing.start, clear))
        return found

    @cached_property
    def last_into(self) -> dict[tuple[Cell, Point], float]:
        """How far along the path the last crossing into each cell by each point ends."""
        last: dict[tuple[Cell, Point], float] = {}
        for crossing in self.crossings:
            key = (crossing.cell, crossing.entry)
            last[key] = max(crossing.end, last.get(key, crossing.end))
        return last

    def between(self, start: float, stop: float) -> list[Pass]:
        """The crossings starting from one place along the path up to another."""
        return self.crossings[
            bisect_left(self.starts, start - SAME) : bisect_left(self.starts, stop - SAME)
        ]

    def on_double(self, start: float, stop: float) -> bool:
        """Whether the train's way between these places along its path runs only in stations and
        on plain double track, where a train standing blocks none but trains following it."""
        stands_on = self.blocks.stands_on
        return all(
            stands_on(other.cell, other.entry, other.exit)
            for other in self.crossings
            if not other.touch and other.end > start + SAME and other.start < stop - SAME
        )

    def way_on(self, signal: float) -> WayOn | None:
        """The way on from a signal at the end of a single line, with all of the train on that
        line, where as only trains wanting that line could want the track it holds, it is in no
        one's way while that way is free: up to where the train could stand on double track or
        in a station, across any junctions and single line between, as long as it never comes
        back onto that line."""
        if signal not in self._ways_on:
            way = self._find_way_on(signal)
            self._ways_on[signal] = None if way is None else WayOn(way)
        return self._ways_on[signal]

    def _find_way_on(self, signal: float) -> list[Pass] | None:
        crossings = self.crossings
        blocks = self.blocks
        tail, ahead = signal - self.length + SAME, signal - SAME
        behind = {
            blocks.block_at(crossing.cell, crossing.entry, crossing.exit)
            for crossing in crossings
            if not crossing.touch and crossing.end > tail and crossing.start < ahead
        }
        if len(behind) != 1 or not any(
            abs(crossing.end - signal) < SAME for crossing in crossings if not crossing.touch
        ):
            return None
        (line,) = behind
        if line is None or line[0] != "single":
            return None
        way: list[Pass] = []
        before = None
        for crossing in crossings:
            if crossing.start < signal - SAME:
                continue
            if crossing.touch:
                way.append(crossing)
                continue
            block = blocks.block_at(crossing.cell, crossing.entry, crossing.exit)
            if block == line:
                return None
            changes = before is None or block != before[1] or before[0] < crossing.start - SAME
            before = (crossing.end, block)
            if (
                changes
                and crossing.start > signal + SAME
                and self.on_double(crossing.start - self.length, crossing.start)
            ):
                return way
            way.append(crossing)
        return way


class WayOn:
    """The way on from the end of a single line a train keeps for itself (Course.way_on): its
    crossings, and the points each cell of it is entered and left by."""

    def __init__(self, way: list[Pass]) -> None:
        self.way = way
        self.across: dict[Cell, list[tuple[Point, Point]]] = {}
        for crossing in way:
            self.across.setdefault(crossing.cell, []).append((crossing.entry, crossing.exit))


class Signals:
    """The track each running train holds this moment, kept as trains are let on and move: on
    the rails, or with `guided` on the maglev guideways above them, where only maglevs run."""

    def __init__(
        self, network: TrackNetwork, trains: Iterable[Train], guided: bool = False
    ) -> None:
        self.network = network
        self.blocks = blocks_of(network.constructions, guided)
        # Who holds track in each cell: the train, the points its way enters and leaves the cell
        # by, how far along its path it enters it, and the track of quadruple track it takes.
        self._held: dict[Cell, list[tuple[Train, Point, Point, float, int]]] = {}
        # The trains that were not let on this moment, in the order they asked, with the way
        # each waits for, which trains that asked later must not take from them.
        self._waiting: list[tuple[Train, list[Pass]]] = []
        # The trains kept waiting this moment only as there is no room for them to stand behind
        # the trains ahead of them (_clear_behind), and whether the last one asked about was.
        self._short: set[int] = set()
        self._no_room = False
        trains = list(trains)
        self._named = {train.name: train for train in trains}
        # Of two trains level on one way with their ways set as far, the one earlier here counts
        # as ahead of the other.
        self._order = {id(train): index for index, train in enumerate(trains)}
        # The trains that set off from a stop and have not yet come out of it whole, FOLLOW_GAP
        # behind, by the point they set off from (_behind_leaving).
        self._leaving: dict[Point, list[Train]] = {}
        for train in trains:
            if len(train.path) > 1 and train.along < train.length + FOLLOW_GAP:
                self._leaving.setdefault(self._course(train).points[0], []).append(train)
        loose = []
        for train in trains:
            if train.claims_for is not train.path:
                train.claims, train.cleared, train.asked = [], 0.0, 0
                train.claims_for = train.path
                if train.path and train.along > 0:
                    loose.append(train)
                    continue
            for claim in train.claims:
                self._hold(train, claim)
        for train in loose:
            self._take_ground(train)
        # The trains set a way to the end of a single line, with the way on from there each
        # keeps for itself (_way_on).
        self._kept: list[tuple[Train, WayOn]] = []
        for train in trains:
            if train.path and train.claims and train.cleared < network.length(train) - SAME:
                self._keep_way_on(train, train.cleared)

    def _keep_way_on(self, train: Train, signal: float) -> None:
        """Has a train set a way to the end of a single line keep the way on from there."""
        way = self._course(train).way_on(signal)
        if way is not None and way.way:
            self._kept.append((train, way))

    def _course(self, train: Train) -> Course:
        return self.blocks.course(self.network, train)

    def blocked(self, train: Train, cell: Cell, way: tuple[Point, Point]) -> bool:
        """Whether other trains hold track in the cell this way across it can't share on any
        track it could take there: on double track trains going the other way keep to their own
        track, and on quadruple track a train can pass another going its way on the other
        track (Blocks.apart)."""
        holds = self._held.get(cell)
        if not holds:
            return False
        lanes = (FAST_LANE, SLOW_LANE) if self.blocks.takes_lane(cell, *way) else (FAST_LANE,)
        return all(
            any(
                other is not train
                and not self.blocks.apart(cell, way, (entry, exit_), (lane, held))
                for other, entry, exit_, _, held in holds
            )
            for lane in lanes
        )

    def short_of_room(self, train: Train) -> bool:
        """Whether the train waits at its signal only as there is no room for all of it to stand
        clear behind the trains set the way ahead of it."""
        return id(train) in self._short

    def held_by_others(self, train: Train, cells: Iterable[Cell]) -> int:
        """How many of these cells another train holds track in."""
        return sum(
            any(other is not train for other, *_ in self._held.get(cell, ())) for cell in cells
        )

    def _hold(self, train: Train, claim: Claim) -> None:
        cell, entry, exit_, start, _, soft, lane = claim
        if not soft:
            self._held.setdefault(cell, []).append((train, entry, exit_, start, lane))

    def _holder(
        self, train: Train, crossing: Pass, follow: bool = False, taken: bool = False
    ) -> Train | None:
        """A train other than this one holding track in the cell that this way across it can't
        share; with `follow`, a train ahead of it going the same way across it can share it;
        with `taken`, a train that has not come to the cell gives it up (_give_way)."""
        way = (crossing.entry, crossing.exit)
        for other, entry, exit_, start, lane in self._held.get(crossing.cell, ()):
            lanes = (crossing.lane, lane)
            if other is train or self.blocks.apart(crossing.cell, way, (entry, exit_), lanes):
                continue
            if taken and other.along < start - SAME:
                continue
            same = way == (entry, exit_) and crossing.lane == lane
            if follow and same and self._ahead(train, crossing, other, start):
                continue
            if follow and self._behind_on(train, crossing, other, entry, exit_, start) is not None:
                continue
            return other
        return None

    def _behind_on(
        self, train: Train, crossing: Pass, other: Train, entry: Point, exit_: Point, start: float
    ) -> float | None:
        """How far along its path a train may run behind another ahead of it that shares only
        one end of its way across this cell going the same way: one parting from its way there,
        on the track from the cell's edge to its middle, or one joining it, on the track from the
        middle on. It stays FOLLOW_GAP short of the other's tail on that track until the tail
        has left it. None for any other train, and for one whose way is not set far enough for
        its tail to leave that track, as it might stand there in the way."""
        parting = entry == crossing.entry and exit_ != crossing.exit
        joining = exit_ == crossing.exit and entry != crossing.entry
        if not (parting or joining) or crossing.touch:
            return None
        end = next(
            (
                claim[4]
                for claim in other.claims
                if claim[0] == crossing.cell and (claim[1], claim[2]) == (entry, exit_)
            ),
            None,
        )
        if end is None:
            return None
        middle = self.blocks.middle(crossing.cell)
        theirs = start + self._to_middle(entry, exit_, middle) * (end - start)
        # Measured at the cell's edge the two ways share, as on the cells they share beyond it,
        # so that of two trains level there each judges the same one ahead.
        offset = crossing.start - start if parting else crossing.end - end
        shared = (start, crossing.start) if parting else (theirs, theirs + offset)
        if not self._leads(other, train, offset + other.along - train.along, offset):
            return None
        if other.cleared - SIGNAL_GAP - other.length < theirs - SAME:
            return None
        tail = other.along - other.length
        if tail >= theirs - SAME if parting else tail >= end - SAME:
            return float("inf")
        return shared[1] + max(0.0, tail - shared[0]) - FOLLOW_GAP

    @staticmethod
    def _to_middle(entry: Point, exit_: Point, middle: Point) -> float:
        """The share of a way across a cell that lies before its middle."""
        into = math.dist(entry, middle)
        out = math.dist(middle, exit_)
        return into / (into + out) if into + out > SAME else 0.5

    def _going_my_way(self, train: Train, crossing: Pass) -> dict[int, tuple[Train, float]]:
        """The other trains ahead of this one holding the cell on the same way and track across
        it, with how much further along this train's path than along theirs the cell lies."""
        way = (crossing.entry, crossing.exit)
        return {
            id(other): (other, crossing.start - start)
            for other, entry, exit_, start, lane in self._held.get(crossing.cell, ())
            if other is not train
            and (entry, exit_) == way
            and lane == crossing.lane
            and self._ahead(train, crossing, other, start)
        }

    def _ahead(self, train: Train, crossing: Pass, other: Train, start: float) -> bool:
        """Whether another train crossing a cell the same way as this train's `crossing`, which it
        comes into `start` along its path, is ahead of this one (_leads)."""
        offset = crossing.start - start
        return self._leads(other, train, offset + other.along - train.along, offset)

    def _leads(self, other: Train, train: Train, lead: float, offset: float) -> bool:
        """Whether a train `lead` further along than another, the place it is at lying `offset`
        further along the other's path than along its own, is ahead of it: where they are level,
        the one whose way is set further, or if neither's is, the one earlier among the
        trains."""
        if abs(lead) > SAME:
            return lead > 0
        further = offset + other.cleared - train.cleared
        if abs(further) > SAME:
            return further > 0
        return self._order.get(id(other), 0) < self._order.get(id(train), 0)

    def _clear_behind(
        self,
        train: Train,
        stop: float,
        leaders: dict[int, tuple[Train, float]],
    ) -> bool:
        """Whether a train following these trains would stand clear of all but trains following
        it wherever they all stopped: each as far as the way set for it lets it, or close
        behind the one before; none behind a train that reaches its last stop, which leaves the
        track there."""
        stand = self._stood_behind(stop, leaders)
        if stand >= stop - SAME:
            return True
        return stand > train.along and self._clear_at(self._course(train), stand)

    def _stood_behind(self, stop: float, leaders: dict[int, tuple[Train, float]]) -> float:
        """How far along its path a train whose way is set up to `stop` would stand behind
        these trains wherever they all stopped (_clear_behind)."""
        stand = stop
        before: Train | None = None
        for other, offset in sorted(leaders.values(), key=lambda pair: -(pair[0].along + pair[1])):
            if other.cleared >= self.network.length(other) - SAME:
                continue
            if before is not None:
                stand -= before.length + FOLLOW_GAP
            stand = min(stand, other.cleared + offset - SIGNAL_GAP)
            before = other
        if before is not None:
            stand -= before.length + FOLLOW_GAP
        return stand

    def _comes_out(self, train: Train) -> bool:
        """Whether a train setting off from a stop would come out of it whole wherever the
        trains going its way ahead of it on the way set for it stopped: one held in it by a
        train waiting at a signal is still waiting for its way out."""
        length = self.network.length(train)
        stop = length if train.cleared >= length - SAME else train.cleared - SIGNAL_GAP
        leaders: dict[int, tuple[Train, float]] = {}
        for claim in train.claims:
            leaders |= self._going_my_way(train, _crossing(claim))
        return self._stood_behind(stop, leaders) >= train.length - SAME

    def _take_ground(self, train: Train) -> None:
        """Has a train standing where it was not let on hold the track under it and the rest of
        the cell its front is in, without holding up the trains already holding any of it."""
        tail = train.along - train.length
        under = [p for p in passes(self.network, train) if p.end > tail and p.start < train.along]
        for crossing in under:
            claim = _claim(crossing, soft=self._holder(train, crossing) is not None)
            train.claims.append(claim)
            self._hold(train, claim)
        train.cleared = max([train.along, *(p.end for p in under)])

    def let_on(self, train: Train, ask: int, reach: float) -> Train | None:
        """Sets the way on for a train, a stretch at a time, while the end of the way set for it
        lies less than SIGHT past `reach`, how far along its path it would run this moment: each
        stretch up to where it could stand clear of all but trains following it (see the
        module). Returns the train holding track it needs, if one keeps a stretch from being
        set; `ask` is the place in the queue the train takes if it has to wait."""
        length = self.network.length(train)
        while train.cleared < length - SAME and train.cleared - max(train.along, reach) <= SIGHT:
            holder = self._let_on_stretch(train, ask, length)
            if holder is not None:
                return holder
        return None

    def _let_on_stretch(self, train: Train, ask: int, length: float) -> Train | None:
        course = self._course(train)
        stop = self._stand(train, course, length)
        wanted = course.between(train.cleared, stop)
        holder = None
        short = False
        for lane in self._lanes_for(train, wanted):
            on_lane = [
                replace(p, lane=lane) if self.blocks.takes_lane(p.cell, p.entry, p.exit) else p
                for p in wanted
            ]
            found = self._kept_off(train, course, stop, on_lane)
            if found is None:
                self._short.discard(id(train))
                for crossing in on_lane:
                    claim = _claim(crossing)
                    train.claims.append(claim)
                    self._hold(train, claim)
                train.cleared = stop
                train.asked = 0
                if any(self.blocks.takes_lane(p.cell, p.entry, p.exit) for p in wanted):
                    train.lane = lane
                if stop < length - SAME:
                    self._keep_way_on(train, stop)
                return None
            if holder is None:
                holder, short = found, self._no_room
        if short:
            self._short.add(id(train))
        else:
            self._short.discard(id(train))
        if not train.asked:
            train.asked = ask
        self._waiting.append((train, wanted))
        return holder

    def _lanes_for(self, train: Train, wanted: list[Pass]) -> tuple[int, ...]:
        """The tracks of quadruple track a train tries in turn for the way it wants: one no train
        going its way runs on before one it would follow, so a train held up by one ahead passes
        it on the other track; of two alike the one a junction on the way leaves room beside
        (Blocks.natural_lane), then the fast track first for an express or a regional unit,
        and the slow track first for any other; only one where the way crosses no quadruple
        track."""
        if not any(self.blocks.takes_lane(p.cell, p.entry, p.exit) for p in wanted):
            return (FAST_LANE,)
        engine = ENGINES[train.engine]
        fast = engine.travellers_only
        lanes = (FAST_LANE, SLOW_LANE) if fast else (SLOW_LANE, FAST_LANE)
        natural = next(
            (
                lane
                for p in wanted
                if (lane := self.blocks.natural_lane(p.cell, (p.entry, p.exit))) is not None
            ),
            None,
        )
        return tuple(
            sorted(
                lanes,
                key=lambda lane: (self._taken(train, wanted, lane), natural not in (None, lane)),
            )
        )

    def _taken(self, train: Train, wanted: list[Pass], lane: int) -> bool:
        """Whether another train holds quadruple track on the way the train wants, going its way
        on this track of it."""
        return any(
            other is not train and (entry, exit_, held) == (crossing.entry, crossing.exit, lane)
            for crossing in wanted
            if self.blocks.takes_lane(crossing.cell, crossing.entry, crossing.exit)
            for other, entry, exit_, _, held in self._held.get(crossing.cell, ())
        )

    def _kept_off(
        self, train: Train, course: Course, stop: float, wanted: list[Pass]
    ) -> Train | None:
        """The train that keeps this one from being set the way it wants, if one does."""
        # The trains going its way that it would follow onto track they hold, by how much further
        # along this train's path than along theirs each place lies: it may not be set a way past
        # where theirs is set.
        # A train it ran on beside on the other track of quadruple track it no longer follows.
        # A train put first goes before every train in the queue and takes the way from those
        # that have not come to it, but stands clear as any train does.
        leaders: dict[int, tuple[Train, float]] = {}
        for held in train.claims:
            # Where no other train holds the cell there is none to follow or to run beside.
            if not self._shared(train, held[0]):
                continue
            crossing = _crossing(held)
            leaders = self._still_ahead(leaders, crossing)
            leaders |= self._going_my_way(train, crossing)
        for crossing in wanted:
            if not leaders and not self._shared(train, crossing.cell):
                continue
            leaders = self._still_coming(self._still_ahead(leaders, crossing), crossing)
            holder = self._holder(train, crossing, follow=True, taken=train.first)
            alongside = self._going_my_way(train, crossing)
            if holder is None:
                holder = self._not_set_on(train, crossing, leaders, alongside)
            if holder is not None:
                return holder
            leaders |= alongside
        self._no_room = False
        if leaders and not self._clear_behind(train, stop, leaders):
            self._no_room = True
            return max(leaders.values(), key=lambda pair: pair[0].along + pair[1])[0]
        if self._kept:
            standing = wanted
            if not leaders:
                standing = [
                    crossing
                    for crossing in course.crossings
                    if crossing.end > stop - train.length + SAME and crossing.start < stop - SAME
                ]
            arriving = stop >= self.network.length(train) - SAME
            for other, way in self._kept:
                if other is train or not self._crosses(standing, way):
                    continue
                if not (arriving and not leaders and self._ends_with(other, way)):
                    return other
        if train.first:
            for crossing in wanted:
                holder = self._holder(train, crossing, follow=True)
                while holder is not None and self._give_way(holder, crossing):
                    holder = self._holder(train, crossing, follow=True)
            return None
        return self._queued_before(train, wanted)

    def _not_set_on(
        self,
        train: Train,
        crossing: Pass,
        leaders: dict[int, tuple[Train, float]],
        alongside: dict[int, tuple[Train, float]],
    ) -> Train | None:
        """One of the trains a train follows up to a cell whose way is not set on across it, if
        there is one: neither the train's own way, as that of the trains `alongside` is, nor one
        parting from it there far enough for its tail to leave the track they share
        (_behind_on)."""
        for key, (other, _) in leaders.items():
            if key not in alongside and not any(
                held is other
                and self._behind_on(train, crossing, other, entry, exit_, start) is not None
                for held, entry, exit_, start, _ in self._held.get(crossing.cell, ())
            ):
                return other
        return None

    def _still_ahead(
        self, leaders: dict[int, tuple[Train, float]], crossing: Pass
    ) -> dict[int, tuple[Train, float]]:
        """The trains a train follows but those that are set the way across this cell of
        quadruple track on its other track going the same way with all of them on it: from there
        they run side by side, so it may pass them. One whose tail still stands on the track
        before, which the two share, is still in its way."""
        if not leaders or not self.blocks.takes_lane(crossing.cell, crossing.entry, crossing.exit):
            return leaders
        way = (crossing.entry, crossing.exit)
        beside = {
            id(other)
            for other, entry, exit_, start, lane in self._held.get(crossing.cell, ())
            if (entry, exit_) == way
            and lane != crossing.lane
            and other.along - other.length >= start - SAME
        }
        return {key: pair for key, pair in leaders.items() if key not in beside}

    def _still_coming(
        self, leaders: dict[int, tuple[Train, float]], crossing: Pass
    ) -> dict[int, tuple[Train, float]]:
        """The trains a train follows but those whose way left its own before this crossing, as
        where they turned off at a junction before it: those are no longer ahead of it there."""
        if not leaders:
            return leaders
        way = (crossing.cell, crossing.entry)
        return {
            key: (other, offset)
            for key, (other, offset) in leaders.items()
            if self._course(other).last_into.get(way, -math.inf) > other.along - other.length + SAME
        }

    def _ends_with(self, train: Train, way: WayOn) -> bool:
        """Whether a train's path ends where this way on of it does: a train coming to the end
        of its path there gives up all its track as it gets in, so it may stand on that way
        as it does, but not where the train keeping it turns back to come out again."""
        starts = self._course(train).starts
        return not starts or starts[-1] <= way.way[-1].start + SAME

    def _crosses(self, wanted: list[Pass], way: WayOn) -> bool:
        """Whether a way a train wants crosses another way, on track that can't be shared."""
        across = way.across
        for crossing in wanted:
            theirs = across.get(crossing.cell)
            if theirs is None:
                continue
            mine = (crossing.entry, crossing.exit)
            if any(not self.blocks.apart(crossing.cell, mine, other) for other in theirs):
                return True
        return False

    def _shared(self, train: Train, cell: Cell) -> bool:
        """Whether a train other than this one, or this one more than once, holds track in the
        cell."""
        held = self._held.get(cell)
        return bool(held) and (len(held) > 1 or held[0][0] is not train)

    def _give_way(self, other: Train, crossing: Pass) -> bool:
        """Takes from another train the way set for it from the cell a train put first wants on,
        whatever that leaves it, unless it has already come to it. Whether it did."""
        cell = crossing.cell
        taken = [claim for claim in other.claims if claim[0] == cell and not claim[5]]
        if not taken:
            return False
        back = min(claim[3] for claim in taken)
        if other.along > back - SAME:
            return False
        given = [claim for claim in other.claims if claim[3] >= back - SAME]
        other.claims = [claim for claim in other.claims if claim[3] < back - SAME]
        for claim in given:
            self._let_go(other, claim)
        other.cleared = max(other.along, back - SIGNAL_GAP)
        return True

    def _queued_before(self, train: Train, wanted: list[Pass]) -> Train | None:
        """A train that asked before this one and still waits for track this one wants, which it
        must leave to it: unless this one holds track that train waits for, or that train
        waits, through the trains each waits for in turn, on this one, or a third train this one
        would not follow holds some of its way, so it could not go now anyway (_held_up)."""
        mine = {crossing.cell: (crossing.entry, crossing.exit) for crossing in wanted}
        holding = {claim[0] for claim in train.claims}
        for other, theirs in self._waiting:
            if any(crossing.cell in holding for crossing in theirs) or self._waits_on(other, train):
                continue
            if self._held_up(other, theirs, train, mine.keys()):
                continue
            for crossing in theirs:
                way = mine.get(crossing.cell)
                if way is not None and not self.blocks.apart(
                    crossing.cell, way, (crossing.entry, crossing.exit)
                ):
                    return other
        return None

    def _held_up(
        self, other: Train, theirs: list[Pass], train: Train, wanted: Iterable[Cell]
    ) -> bool:
        """Whether a train waiting for this way could not be let on now anyway, as a train other
        than `train` holds track of it, on none of the cells `train` wants: as a dispatcher
        would, the track goes to a train that can go instead of being kept for one that can't,
        but not to one that would follow the train in the way onto its track, keeping the
        waiting one out longer, as a line of trains one way would on a single line."""
        cells = set(wanted)
        for crossing in theirs:
            holder = self._holder(other, crossing)
            if holder is None or holder is train:
                continue
            if not any(held is holder for cell in cells for held, *_ in self._held.get(cell, ())):
                return True
        return False

    def _waits_on(self, other: Train, train: Train) -> bool:
        """Whether a train waits on another, through the trains each waits for in turn."""
        seen = {other.name}
        name = other.giving_way
        while name and name not in seen:
            if name == train.name:
                return True
            seen.add(name)
            found = self._named.get(name)
            name = found.giving_way if found is not None else ""
        return False

    @staticmethod
    def _clear_at(course: Course, stop: float) -> bool:
        """Whether a train standing with its front this far along its way stands clear of all but
        trains following it: in a station, which holds any number of trains, or with all of it
        on plain double track."""
        in_station = not any(
            crossing.start + SAME < stop < crossing.end + SAME
            for crossing in course.crossings
            if not crossing.touch
        )
        return in_station or course.on_double(stop - course.length, stop)

    def _stand(self, train: Train, course: Course, length: float) -> float:
        """How far along its path the first place past the way set for the train lies where it
        could stand clear of all but trains following it: before a signal out of a station,
        which holds any number of trains, or with all of it on plain double track; the end of its
        path if there is none."""
        past = train.cleared + SAME
        for signal, clear in course.signals:
            if signal > past and (clear or self._line_end(train, course, signal)):
                return signal
        return length

    def _line_end(self, train: Train, course: Course, signal: float) -> bool:
        """Whether the train could stand at this signal at the end of a single line
        (Course.way_on): only while no other train holds any of the way on from there, nor keeps
        it for itself so, so that none of the trains it waits for could wait for it; none stands
        on it later (`_kept_off`)."""
        on = course.way_on(signal)
        if on is None or any(self._holder(train, crossing) is not None for crossing in on.way):
            return False
        return not any(
            other is not train and self._crosses(on.way, kept) for other, kept in self._kept
        )

    def leave(self, train: Train) -> None:
        """Gives up the track the train's tail has left, and while it stands in a station all
        the track behind the station: a station holds any number of trains, so a train standing
        in one is wholly in it, in no one's way, as one that stops there is."""
        tail = train.along - train.length
        if not train.path:
            gone, train.claims = train.claims, []
            train.cleared, train.asked = 0.0, 0
        else:
            if train.pace <= 0:
                tail = max(tail, self._station_entry(train))
            gone = [claim for claim in train.claims if claim[4] <= tail + SAME]
            if not gone:
                return
            train.claims = [claim for claim in train.claims if claim[4] > tail + SAME]
        for claim in gone:
            self._let_go(train, claim)

    def untie(self) -> list[Train]:
        """Breaks every ring of trains waiting on each other, each for the next and the last for
        the first, all of them standing still for RING_WAIT: of those holding a way set ahead
        of them that they have not come to, the one that has waited least at signals gives it
        back and asks again behind the others, so the train waiting for it can go. Returns the
        trains that gave way."""
        gave: list[Train] = []
        done: set[str] = set()
        for start in self._named.values():
            seen: dict[str, int] = {}
            chain: list[Train] = []
            train: Train | None = start
            while train is not None and train.name not in done and train.name not in seen:
                seen[train.name] = len(chain)
                chain.append(train)
                train = self._named.get(train.giving_way) if _standing(train) else None
            done.update(seen)
            if train is None or train.name not in seen:
                continue
            ring = chain[seen[train.name] :]
            holding = [
                other
                for other in ring
                if any(claim[3] > other.along + SAME and not claim[5] for claim in other.claims)
            ]
            if not holding:
                continue
            giver = min(holding, key=lambda other: (other.waited, -self._order[id(other)]))
            self._give_back(giver)
            giver.gave_way_to = tuple(other.name for other in ring if other is not giver)
            gave.append(giver)
        return gave

    def _give_back(self, train: Train) -> None:
        """Gives up the way set for a train ahead of it that it has not come to, which it asks
        for again behind every train already waiting, first in no queue any more."""
        ahead = [claim for claim in train.claims if claim[3] > train.along + SAME]
        train.claims = [claim for claim in train.claims if claim[3] <= train.along + SAME]
        for claim in ahead:
            self._let_go(train, claim)
        train.cleared = max(train.along, min(claim[3] for claim in ahead) - SIGNAL_GAP)
        train.asked = 0
        train.first = False

    def _station_entry(self, train: Train) -> float:
        """How far along its path the train came into the station its front stands in, where
        it leaves the track outside stations; minus infinity while its front is on that track."""
        course = self._course(train)
        entered = bisect_right(course.entered, train.along - SAME)
        if not entered:
            return 0.0
        left = course.left[entered - 1]
        return -math.inf if left > train.along - SAME else left

    def _let_go(self, train: Train, claim: Claim) -> None:
        """Stops the train holding the track of one of its claims."""
        cell, entry, exit_, _, _, soft, lane = claim
        if soft:
            return
        held = self._held.get(cell, [])
        for index, (other, other_entry, other_exit, _, other_lane) in enumerate(held):
            if other is train and (other_entry, other_exit, other_lane) == (entry, exit_, lane):
                del held[index]
                return

    def limit(self, train: Train) -> tuple[float, Train | None]:
        """How far along its path the train may run on the way set for it, FOLLOW_GAP short of
        the tail of any train going its way ahead of it on track they share, but for one beside
        it on the other track of quadruple track (Blocks.apart), and never past its front, as in
        a station where it could otherwise pass the train it was let on behind; with that
        train."""
        length = self.network.length(train)
        limit = length if train.cleared >= length - SAME else train.cleared - SIGNAL_GAP
        ahead = None
        for claim in train.claims:
            cell, entry, exit_, start, _, _, lane = claim
            if not self._shared(train, cell):
                continue
            for other, other_entry, other_exit, other_start, other_lane in self._held.get(cell, ()):
                ways = (entry, exit_), (other_entry, other_exit)
                if other is train or self.blocks.apart(cell, *ways, (lane, other_lane)):
                    continue
                if (other_entry, other_exit) != (entry, exit_):
                    stand = self._behind_on(
                        train, _crossing(claim), other, other_entry, other_exit, other_start
                    )
                    if stand is not None and stand < limit:
                        limit, ahead = stand, other
                    continue
                if other_lane != lane:
                    continue
                offset = start - other_start
                front = offset + other.along
                if not self._leads(other, train, front - train.along, offset):
                    continue
                tail = start + max(0.0, other.along - other.length - other_start) - FOLLOW_GAP
                stand = min(tail, front)
                if stand < limit:
                    limit, ahead = stand, other
        stand, leaving = self._behind_leaving(train, limit)
        if leaving is not None:
            limit, ahead = stand, leaving
        return max(train.along, limit), ahead

    def _behind_leaving(self, train: Train, limit: float) -> tuple[float, Train | None]:
        """How far along its path a train may run behind a train going its way that sets off
        from a stop ahead of it (_leads, so of two level there the same one as on the track out),
        its way on set, and has not yet come out of it whole: FOLLOW_GAP short of that train's
        tail, the part of it still in the stop counted as standing back from where it set off,
        the way the train comes in, so its cars never come out where the train stands. A train
        still waiting for its way out holds no one back, nor does one that wherever the trains
        ahead of it stopped would not come out whole (_comes_out), nor one on the
        other track of quadruple track than it comes in or goes out by (_beside), so stops still hold any number of
        trains and none waits on another for ever."""
        if not self._leaving or len(train.path) < 2:
            return limit, None
        path, ends = train.path, self.network.ends(train)
        points = self._course(train).points
        stand, found = limit, None
        for k in range(bisect_left(ends, train.along - SAME), len(path)):
            if ends[k] > stand + SAME:
                break
            point = path[k]
            for other in self._leaving.get(points[k], ()):
                if other is train or not leaving(other):
                    continue
                if not self._leads(other, train, ends[k] + other.along - train.along, ends[k]):
                    continue
                way_in = _way(path[k - 1], point) if k else _way(point, path[1])
                way_out = _way(other.path[0], other.path[1])
                if way_in[0] * way_out[0] + way_in[1] * way_out[1] <= 0:
                    continue
                if self._beside(train, other, ends[k]) or not self._comes_out(other):
                    continue
                behind = ends[k] + other.along - other.length - FOLLOW_GAP
                if behind < stand:
                    stand, found = behind, other
        return stand, found

    def _beside(self, train: Train, other: Train, at: float) -> bool:
        """Whether a train runs beside another that sets off from a stop at this place along its
        path, on the other track of quadruple track (Blocks.apart): its way set out of the stop
        beside the way set for that one, so two trains each way come out at once, or coming in to
        stay there by the track that one does not take, so one comes in while the other leaves."""
        mine = next((c for c in train.claims if c[3] >= at - SAME and not c[5]), None)
        theirs = min((c for c in other.claims if not c[5]), key=lambda c: c[3], default=None)
        if theirs is None:
            return False
        if mine is None:
            lane = self._lane_into(train, at)
            return lane is not None and lane != self._lane_out(other, theirs)
        if mine[0] != theirs[0]:
            return False
        ways = (mine[1], mine[2]), (theirs[1], theirs[2])
        return self.blocks.apart(mine[0], *ways, (mine[6], theirs[6]))

    def _lane_into(self, train: Train, at: float) -> int | None:
        """The track of quadruple track a train comes by into the stop at the end of its path,
        this far along it; None where it goes on from there or comes in by other track."""
        if at < self.network.length(train) - SAME:
            return None
        ways = [p for p in self._course(train).crossings if not p.touch]
        if not ways or not self.blocks.takes_lane(ways[-1].cell, ways[-1].entry, ways[-1].exit):
            return None
        held = next((c for c in train.claims if c[3] >= ways[-1].start - SAME and not c[5]), None)
        return train.lane if held is None else held[6]

    def _lane_out(self, train: Train, first: Claim) -> int:
        """The track a train setting off from a stop stands on there, its cars behind it: the one
        it goes out by, or out onto other track the one it came in by."""
        cell, entry, exit_, *_, lane = first
        return lane if self.blocks.takes_lane(cell, entry, exit_) else train.lane


def _standing(train: Train) -> bool:
    """Whether a train on its way has stood still for RING_WAIT waiting for another."""
    return bool(train.path and train.giving_way) and train.stood >= RING_WAIT - SAME


def leaving(train: Train) -> bool:
    """Whether a train has its way set on past where it stands, free to run on: one that has
    set off from a stop comes out of it."""
    return train.cleared - SIGNAL_GAP > train.along + SAME


def _rounded(point: Point) -> Point:
    """A point on a path, rounded so the same point on two paths is found as one."""
    return (round(point[0], 6), round(point[1], 6))


def _way(a: Point, b: Point) -> Point:
    """The way from one point to another."""
    return (b[0] - a[0], b[1] - a[1])


def _claim(crossing: Pass, soft: bool = False) -> Claim:
    """A train's claim on the track of one crossing of its path."""
    return (
        crossing.cell,
        crossing.entry,
        crossing.exit,
        crossing.start,
        crossing.end,
        soft,
        crossing.lane,
    )


def _crossing(claim: Claim) -> Pass:
    """The crossing of a train's path a claim is on: one through a corner touches the cell
    beside it at a single place along the path (Pass.touch)."""
    cell, entry, exit_, start, end, _, lane = claim
    return Pass(cell, start, end, entry, exit_, end - start < SAME, lane)


def cleared_signals(trains: Iterable[Train]) -> set[tuple[Cell, Point]]:
    """The signals showing clear: those into a cell, by the point it is entered by, on the way
    set for a train that has yet to pass them."""
    return {
        (cell, entry)
        for train in trains
        for cell, entry, _, start, _, soft, _ in train.claims
        if not soft and start > train.along
    }


def occupied_signals(blocks: Blocks, trains: Iterable[Train]) -> set[tuple[Cell, Point]]:
    """The signals showing danger: those into a block a train holds track in, on double track
    only one holding it going their way. Every other signal shows clear."""
    held: dict[tuple[str, int], set[tuple[Point, Point]]] = {}
    for train in trains:
        for cell, entry, exit_, _, _, soft, _ in train.claims:
            block = blocks.block_at(cell, entry, exit_)
            if not soft and block is not None:
                held.setdefault(block, set()).add((entry, exit_))
    into = blocks.spots_into
    occupied: set[tuple[Cell, Point]] = set()
    for block, ways in held.items():
        spots = into.get(block, ())
        if block[0] in ("double", "quadruple", "lanes"):
            spots = [
                spot
                for spot in spots
                if any(
                    (there[0] - here[0]) * spot.heading[0] + (there[1] - here[1]) * spot.heading[1]
                    > 0
                    for here, there in ways
                )
            ]
        occupied.update((spot.cell, spot.at) for spot in spots)
    return occupied
