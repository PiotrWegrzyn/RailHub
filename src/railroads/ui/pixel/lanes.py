"""Where on the map trains ride: the line each train runs along on the track the track art draws
(Lanes.line), round every curve as it is drawn, on double track the one on its right and on
quadruple track the one it holds; and where on its line each part of a train stands (stand): held to
the rails at two points, as a car is by its bogies, and as far behind the train's front along the
line as it is along the train. So a car turns with the track under it, its wheels stay on the
rails, and the cars of a train keep as far apart round a bend as on the straight."""

import bisect
import itertools
import math
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from railroads.sim.constructions import Track, TrackWidth
from railroads.sim.grids import Cell, FloatArray
from railroads.sim.signals import leaving
from railroads.sim.trains import Point, Train
from railroads.ui.pixel.track_art import TrackArt

# How far ahead of its middle and behind it a part of a train stands on the rails, as a share of
# half its length: as far in from its ends as a coach's bogies are, so that round a curve its
# middle hangs over the inside of the track about as far as its ends swing out of it.
BOGIES = 0.7
# How many stretches ahead of the one a train's front is on its line is laid out, so it is laid
# out again only every few cells; and how much further back than the train is long, in cells.
STRETCHES_AHEAD = 4
SPARE = 0.1
# How far past the middle of a stop a train comes out of its line runs on straight, in cells, for
# what of a part is still inside the stop.
INTO_STOP = 1.0
# How far back past the middle of its stop a part coming out of it reaches at most, in cells: short
# of any buffer stop where the track ends on the far side (TrackArt). A longer part, such as the Big
# Boy, shows only once its back is that near.
BACK_IN_STOP = 0.235
# How many trains' lines, pieces' ridden halves and paths' stretches are kept at once.
LINES_KEPT = 1024
HALVES_KEPT = 8192
PATHS_KEPT = 256
# How far apart the lines of trains placed at once are put end to end (stand), in cells: further
# than any path or line is long.
APART = 1e5


@dataclass(frozen=True)
class _Stretch:
    """One stretch of a train's path, from the middle of a cell to an edge or back: how far into
    the path it starts and how long it is, the piece of track it runs along, whether it runs in
    to the middle, whether its edge is the piece's first end, and its two ends on the map."""

    start: float
    length: float
    piece: Track | None
    inward: bool
    at_first: bool
    ends: tuple[Point, Point]

    @property
    def forward(self) -> bool:
        """Whether the train runs from its piece's first end to its second."""
        return self.inward if self.at_first else not self.inward


@dataclass(frozen=True, eq=False)
class Line:
    """The line a train rides round where it is, from behind its tail to ahead of its front: for
    each of its points how far into the train's path and how far along the line it lies, its x and
    y on the map, and how many art pixels over the ground the track runs there, a row each; and
    how far along it the middle of the stop the train comes out of lies, which the parts behind
    it are still inside, or minus infinity."""

    points: FloatArray
    out_of: float


@dataclass(frozen=True, eq=False)
class _Kept:
    """A train's line with what it was laid out for: the path, where on it the front may be, the
    lanes, the version of the railway, how long the train is, and, for a line reaching back to the
    start of the path, the way the train came by that it runs on along (_came_by)."""

    line: Line
    path: list[Point]
    reach: tuple[float, float]
    lanes: dict[Cell | None, int]
    version: int
    length: float
    to_start: bool
    came: list[Point] | None


@dataclass(frozen=True, eq=False)
class Stand:
    """Where parts of trains stand, an entry for each: the points ahead of its middle and behind it
    it stands on the rails at, each a row of x, one of y and one of how many art pixels over the
    ground the track runs there; and whether it is out of the stop its train comes out of: its
    middle past the stop's and its back no further than BACK_IN_STOP behind it."""

    ahead: FloatArray
    behind: FloatArray
    out: npt.NDArray[np.bool_]


class Lanes:
    """Where trains ride on the track the track art draws (TrackArt.ridden)."""

    def __init__(self, track: TrackArt) -> None:
        self.track = track
        self._paths: dict[int, tuple[list[Point], int, list[_Stretch], list[float]]] = {}
        # Half of a piece's line as ridden by the piece, its tracks at either end, which end the
        # half reaches to and whether it runs in from there (_half), for the railway version
        # they were laid out for.
        self._halves: dict[tuple[Track, tuple[int, int], bool, bool], FloatArray] = {}
        self._halves_version = -1
        self._lines: dict[int, _Kept] = {}
        self._held: dict[str, tuple[list[Point] | None, dict[Cell, int]]] = {}
        self._starts: dict[int, tuple[list[Point], Cell]] = {}

    def of(self, train: Train, four_lanes: Collection[Cell]) -> dict[Cell | None, int]:
        """The track of quadruple track the train takes in each cell it holds (lanes_of), a
        cell keeping the one it was drawn on after quadruple track while the train holds it and
        after it lets go of it, along the same path, and the station it sets off from the one it
        stood on."""
        if not four_lanes:
            return {None: train.lane}
        if len(self._held) > 1024:
            self._held.clear()
        path, kept = self._held.get(train.name, (None, {}))
        if path is not train.path:
            kept = {}
        lanes, sure = _held_lanes(train, four_lanes, kept)
        behind = {cell: lane for cell, lane in kept.items() if cell not in lanes}
        lanes |= behind
        sure |= behind
        if train.path:
            start = self._start_of(train.path)
            if start not in lanes:
                lanes[start] = sure[start] = kept.get(start, lanes[None])
        self._held[train.name] = (train.path, sure)
        return lanes

    def _start_of(self, path: list[Point]) -> Cell:
        """The cell a path starts in, kept for the path last asked about by each first point."""
        kept = self._starts.get(id(path))
        if kept is None or kept[0] is not path:
            if len(self._starts) > 1024:
                self._starts.clear()
            row, col = self.track.tile_map.grid.cell_at(*path[0])
            kept = self._starts[id(path)] = (path, (int(row), int(col)))
        return kept[1]

    def line(self, train: Train, lanes: dict[Cell | None, int]) -> Line:
        """The line the train rides round where it is on its path, on the tracks of quadruple
        track `lanes` gives: along its path, and while it comes out of the stop it set off from
        back along the way it came by, where its cars stand behind its engine. Laid out again
        only once the front runs past what it was laid out for, or the path, the lanes or the
        track change."""
        version = self.track.constructions.railway_version
        kept = self._lines.get(id(train))
        if (
            kept is not None
            and kept.path is train.path
            and kept.reach[0] <= train.along <= kept.reach[1]
            and kept.version == version
            and kept.length >= train.length
            and kept.lanes == lanes
            and (not kept.to_start or kept.came is _came_by(train))
        ):
            return kept.line
        if len(self._lines) > LINES_KEPT:
            self._lines.clear()
        kept = self._lines[id(train)] = self._lay_line(train, lanes, version)
        return kept.line

    def _lay_line(self, train: Train, lanes: dict[Cell | None, int], version: int) -> _Kept:
        stretches, starts = self._stretches(train.path)
        front = min(max(bisect.bisect_right(starts, train.along) - 1, 0), len(stretches) - 1)
        last = min(front + STRETCHES_AHEAD, len(stretches) - 1)
        rows = [self._ridden(stretches, k, lanes) for k in range(front, last + 1)]
        # How much of the train is still to find room for behind the front's stretch.
        short = train.length + SPARE
        for k in range(front - 1, -1, -1):
            if short <= 0:
                break
            rows.insert(0, self._ridden(stretches, k, lanes))
            short -= _run(rows[0])
        to_start = short > 0
        came = _came_by(train) if to_start else None
        if came is not None:
            before, _ = self._stretches(came)
            end = before[-1].start + before[-1].length
            for k in range(len(before) - 1, -1, -1):
                if short <= 0:
                    break
                row = self._ridden(before, k, lanes)
                rows.insert(0, np.stack([row[0] - end, *row[1:]]))
                short -= _run(row)
        points = np.concatenate(rows, axis=1)
        if short > 0:
            points = np.concatenate((_into_stop(points), points), axis=1)
        steps = np.hypot(np.diff(points[1]), np.diff(points[2]))
        lengths = np.concatenate(([0.0], np.cumsum(steps)))
        line = Line(
            np.stack([points[0], lengths, *points[1:]]),
            float(lengths[1]) if short > 0 else -math.inf,
        )
        ahead = stretches[last]
        reach = (starts[front] if front else -math.inf, ahead.start + ahead.length)
        if last == len(stretches) - 1:
            reach = (reach[0], math.inf)
        return _Kept(line, train.path, reach, dict(lanes), version, train.length, to_start, came)

    def _ridden(
        self, stretches: list[_Stretch], index: int, lanes: Mapping[Cell | None, int]
    ) -> FloatArray:
        """The line a train rides along one of the stretches of its path: for each of its points
        how far into the path it lies, its x and y on the map and how many art pixels over the
        ground the track runs there. Off any piece of track, straight between its ends."""
        stretch = stretches[index]
        if stretch.piece is None:
            (ax, ay), (bx, by) = stretch.ends
            stop = stretch.start + stretch.length
            return np.array([[stretch.start, stop], [ax, bx], [ay, by], [0.0, 0.0]])
        tracks = self._tracks(stretches, index, lanes)
        half = self._half(stretch.piece, tracks, stretch.at_first, stretch.inward)
        return np.stack([stretch.start + half[0] * stretch.length, *half[1:]])

    def _half(
        self, piece: Track, tracks: tuple[int, int], at_first: bool, inward: bool
    ) -> FloatArray:
        """The half of a piece's line as ridden (TrackArt.ridden) between its first end, or else
        its second, and the middle of its cell, running inward or out: the share of the way along
        the half, x, y and how high over the ground the track runs."""
        version = self.track.constructions.railway_version
        if version != self._halves_version or len(self._halves) > HALVES_KEPT:
            self._halves.clear()
            self._halves_version = version
        key = (piece, tracks, at_first, inward)
        kept = self._halves.get(key)
        if kept is None:
            kept = self._halves[key] = self._lay_half(*key)
        return kept

    def _lay_half(
        self, piece: Track, tracks: tuple[int, int], at_first: bool, inward: bool
    ) -> FloatArray:
        rows = self.track.ridden(piece, tracks)
        steps = self.track.tile_map.grid.track_steps()
        first, second = (float(np.hypot(*steps[end])) for end in piece.ends)
        middle = first / (first + second)
        shares = rows[0]
        at_middle = np.array([[np.interp(middle, shares, row)] for row in rows])
        if at_first:
            half = np.concatenate((rows[:, shares < middle - 1e-9], at_middle), axis=1)
            along = half[0] / middle
        else:
            half = np.concatenate((at_middle, rows[:, shares > middle + 1e-9]), axis=1)[:, ::-1]
            along = (1.0 - half[0]) / (1.0 - middle)
        half = _straightened(np.stack([along, *half[1:]]))
        if not inward:
            half = np.stack([1.0 - half[0], *half[1:]])[:, ::-1]
        return half

    def _tracks(
        self, stretches: list[_Stretch], index: int, lanes: Mapping[Cell | None, int]
    ) -> tuple[int, int]:
        """Which of the tracks of the stretch's piece (TrackArt.ridden) the train rides at the
        piece's first end and at its second: the same all along but where it crosses over from
        one track of quadruple track to the other, and where the piece branches off other track
        the one that runs on from the track the train comes from or goes on to."""
        stretch = stretches[index]
        piece = stretch.piece
        assert piece is not None
        forward = stretch.forward
        lane = _lane_at(stretches, index, lanes)
        choices = self.track.riding_choices(piece, forward, lane)
        if choices is not None and len(choices[1]) > 1:
            point, forks = choices
            met = self._met_side(stretches, index, point, lanes)
            if met is not None:
                track = min(forks, key=lambda fork: abs(fork[1] - met))[0]
                return track, track
        elif piece.width == TrackWidth.QUADRUPLE:
            first, second = (
                self._end_lane(stretches, index, end, forward, lane, lanes) for end in piece.ends
            )
            return (
                self.track.riding_track(piece, forward, first),
                self.track.riding_track(piece, forward, second),
            )
        track = self.track.riding_track(piece, forward, lane)
        return track, track

    def _end_lane(
        self,
        stretches: list[_Stretch],
        index: int,
        point: int,
        forward: bool,
        lane: int,
        lanes: Mapping[Cell | None, int],
    ) -> int:
        """Which track of quadruple track a train rides at the piece's end `point`: where it
        meets track there that does not branch off other, the one that track runs on from, so
        it crosses over to the one it takes on the piece rather than jumping at the edge, and
        from other quadruple track only where it comes from it; elsewhere the one it takes."""
        piece = stretches[index].piece
        assert piece is not None
        entering = point == (piece.ends[0] if forward else piece.ends[1])
        met = self._met_side(stretches, index, point, lanes, plain=True, wide=entering)
        if met is None:
            return lane
        share = 0.0 if point == piece.ends[0] else 1.0
        return min(
            (lane, 1 - lane),
            key=lambda each: abs(self.track.riding_side(piece, share, forward, each) - met),
        )

    def _met_side(
        self,
        stretches: list[_Stretch],
        index: int,
        point: int,
        lanes: Mapping[Cell | None, int],
        plain: bool = False,
        wide: bool = False,
    ) -> float | None:
        """How far to the left of its way a train rides on the track it meets the stretch's piece
        from, or goes on to, across that piece's end `point`; None where its path does not cross
        that end, or with `plain` where the track there branches off other, or is quadruple
        unless `wide`."""
        stretch = stretches[index]
        piece = stretch.piece
        assert piece is not None
        edge = piece.ends[0] if stretch.at_first else piece.ends[1]
        if edge != point:
            index = index + 1 if stretch.inward else index - 1
            if not 0 <= index < len(stretches) or stretches[index].piece != piece:
                return None
        beyond = index - 1 if stretches[index].inward else index + 1
        if not 0 <= beyond < len(stretches):
            return None
        other = stretches[beyond]
        if other.piece is None:
            return None
        share = 0.0 if other.at_first else 1.0
        lane = _lane_at(stretches, beyond, lanes)
        if plain and (
            (other.piece.width == TrackWidth.QUADRUPLE and not wide)
            or self.track.riding_choices(other.piece, other.forward, lane) is not None
        ):
            return None
        return self.track.riding_side(other.piece, share, other.forward, lane)

    def _stretches(self, path: list[Point]) -> tuple[list[_Stretch], list[float]]:
        """The path's stretches and how far into it each starts, worked out again only when
        track or stations have changed."""
        version = self.track.constructions.railway_version
        kept = self._paths.get(id(path))
        if kept is not None and kept[0] is path and kept[1] == version:
            return kept[2], kept[3]
        if len(self._paths) > PATHS_KEPT:
            self._paths.clear()
        stretches = self._lay_out(path)
        starts = [stretch.start for stretch in stretches]
        self._paths[id(path)] = (path, version, stretches, starts)
        return stretches, starts

    def _lay_out(self, path: list[Point]) -> list[_Stretch]:
        """The stretches of a path that runs from cell middle to cell edge and on
        (TrackNetwork.route), the cells and track points of all of them found at once."""
        grid = self.track.tile_map.grid
        constructions = self.track.constructions
        steps = grid.track_steps()
        points = np.array(path, dtype=np.float64)
        middles = (points[1:] + points[:-1]) / 2
        rows, cols = grid.cell_at(middles[:, 0], middles[:, 1])
        cells = list(zip(np.asarray(rows).tolist(), np.asarray(cols).tolist(), strict=True))
        cx, cy = (
            np.asarray(v, dtype=np.float64) for v in grid.center(np.asarray(rows), np.asarray(cols))
        )
        count = len(cells)
        # From each stretch's cell middle to the edge it crosses and to the point after it.
        to_a = np.hypot(points[:-1, 0] - cx, points[:-1, 1] - cy)
        to_b = np.hypot(points[1:, 0] - cx, points[1:, 1] - cy)
        inward = to_b < to_a
        edges = np.where(inward[:, None], points[:-1], points[1:])
        beyond = np.where(inward, np.arange(count) + 2, np.arange(count) - 1)
        reach = np.clip(beyond, 0, len(path) - 1)
        edge_points = _points(steps, edges[:, 0] - cx, edges[:, 1] - cy)
        beyond_points = _points(steps, points[reach, 0] - cx, points[reach, 1] - cy)
        stretches = []
        start = 0.0
        for index, (a, b) in enumerate(itertools.pairwise(path)):
            length = math.dist(a, b)
            cell = cells[index]
            into = bool(inward[index])
            point = edge_points[index]
            piece: Track | None = None
            if constructions.station_at(cell) is not None:
                piece = self.track.station_piece(cell)
            elif 0 <= beyond[index] < len(path):
                other = beyond_points[index]
                piece = next(
                    (p for p in self.track.track_at(cell) if set(p.ends) == {point, other}),
                    None,
                )
            if piece is not None and point not in piece.ends:
                piece = None
            at_first = piece is not None and point == piece.ends[0]
            stretches.append(_Stretch(start, length, piece, into, at_first, (a, b)))
            start += length
        return stretches


def stand(
    lines: Sequence[Line],
    fronts: Sequence[float],
    middles: Sequence[FloatArray],
    halves: Sequence[FloatArray],
) -> Stand:
    """Where the parts of trains stand, one train's after another's: each train's `lines` and
    how far into its path its front is, and how far behind its front the middle of each of its
    parts lies and half its length. Worked out for all of them at once, their lines put end to
    end APART, as hundreds of cars are placed every frame."""
    apart = APART * np.arange(len(lines))
    by = np.repeat(apart, [line.points.shape[1] for line in lines])
    into, along, xs, ys, rises = np.concatenate([line.points for line in lines], axis=1)
    into, along = into + by, along + by
    front = np.interp(np.asarray(fronts, dtype=np.float64) + apart, into, along)
    counts = [len(each) for each in middles]
    at = np.repeat(front, counts) - np.concatenate(middles)
    half = np.concatenate(halves)
    reach = BOGIES * half
    out_of = np.array([line.out_of for line in lines]) + apart
    out = at >= np.repeat(out_of, counts) + np.maximum(half - BACK_IN_STOP, 0.0) - 1e-9
    spots = np.concatenate((at + reach, at - reach))
    found = np.stack([np.interp(spots, along, each) for each in (xs, ys, rises)])
    return Stand(found[:, : len(at)], found[:, len(at) :], out)


def _run(points: FloatArray) -> float:
    """How long a line through points is, their x and y in its second and third rows."""
    return float(np.hypot(np.diff(points[1]), np.diff(points[2])).sum())


def _straightened(half: FloatArray) -> FloatArray:
    """A line with only its ends left where every point between them lies on the straight line
    from one to the other: most track runs straight, and a line is as quick to follow as it has
    few points."""
    along = half[0]
    ends = half[:, [0]] + (half[:, [-1]] - half[:, [0]]) * along
    return half[:, [0, -1]] if np.abs(half - ends).max() < 1e-9 else half


def _into_stop(points: FloatArray) -> FloatArray:
    """The point INTO_STOP back from the start of a line, straight on back from it."""
    into, x, y, rise = points[:, 0]
    ways = points[1:3] - points[1:3, [0]]
    far = np.hypot(*ways)
    ahead = int(np.argmax(far > 1e-6))
    ux, uy = ways[:, ahead] / (far[ahead] or 1.0)
    return np.array([[into - INTO_STOP], [x - ux * INTO_STOP], [y - uy * INTO_STOP], [rise]])


def _came_by(train: Train) -> list[Point] | None:
    """The way a train comes out of a stop with its cars behind it on: the way it came in by
    (Train.came_by), if it sets off on the way it came; None where it turns back in the stop, sets
    off from first or waits for its way, its cars still inside the stop."""
    came, _ = train.came_by
    path = train.path
    if len(came) < 2 or len(path) < 2 or not leaving(train):
        return None
    if math.dist(came[-1], path[0]) > 1e-6:
        return None
    (ax, ay), (bx, by), (cx, cy) = came[-2], came[-1], path[1]
    if (bx - ax) * (cx - bx) + (by - ay) * (cy - by) <= 0:
        return None
    return came


def _lane_at(stretches: list[_Stretch], index: int, lanes: Mapping[Cell | None, int]) -> int:
    """The track of quadruple track a train rides on the stretch's piece: the one it holds there,
    or else the one it holds on the nearest cell behind it on its path, or ahead, so a car on a
    cell the train has let go of keeps to the track it rode there."""
    for near in itertools.chain(range(index, -1, -1), range(index + 1, len(stretches))):
        piece = stretches[near].piece
        if piece is not None and piece.cell in lanes:
            return lanes[piece.cell]
    return lanes.get(None, 0)


def lanes_of(
    train: Train, four_lanes: Collection[Cell], kept: Mapping[Cell, int] | None = None
) -> dict[Cell | None, int]:
    """The track of quadruple track the train takes in each cell it holds (railroads.sim.signals):
    where trains going one way keep to two tracks the one it holds, and through junctions and
    where quadruple track ends the one it held last before, or else the one `kept` there, or
    else the one it holds next; and under None the one it keeps to through stations, which no
    train holds: the one it last took."""
    return _held_lanes(train, four_lanes, kept or {})[0]


def _held_lanes(
    train: Train, four_lanes: Collection[Cell], kept: Mapping[Cell, int]
) -> tuple[dict[Cell | None, int], dict[Cell, int]]:
    """lanes_of, and those of its cells that come from a track of quadruple track the train
    holds there or before them, or that it has come onto, which keep theirs."""
    lanes: dict[Cell | None, int] = {}
    sure: dict[Cell, int] = {}
    carried = None
    before: list[Cell] = []
    for claim in sorted(train.claims, key=lambda claim: claim[3]):
        cell, lane = claim[0], claim[6]
        if cell in four_lanes:
            carried = lane
            lanes |= {each: kept.get(each, lane) for each in before}
            before = []
            lanes[cell] = sure[cell] = lane
        elif carried is None:
            before.append(cell)
        else:
            lanes[cell] = sure[cell] = carried
    lanes |= {each: kept.get(each, train.lane) for each in before}
    entered = {claim[0] for claim in train.claims if claim[3] <= train.along}
    sure |= {cell: lanes[cell] for cell in entered if cell in lanes and cell not in sure}
    lanes[None] = train.lane if carried is None else carried
    return lanes, sure


def _points(steps: np.ndarray, dx: np.ndarray, dy: np.ndarray) -> list[int]:
    """The track point each of these offsets from a cell's middle lies at."""
    gaps = np.hypot(steps[None, :, 0] / 2 - dx[:, None], steps[None, :, 1] / 2 - dy[:, None])
    return np.argmin(gaps, axis=1).tolist()
