"""Where the tunnels of a map run and where they open: which plane points of track lie in one, where
trains go out of sight, and the mouths they go in and come out by (railroads.ui.pixel.world)."""

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from typing import NamedTuple

from railroads.sim.constructions import Track
from railroads.sim.grids import Cell
from railroads.sim.tilemap import Relief, TileMap
from railroads.sim.track_rules import TrackBed
from railroads.ui.pixel.track_ribbons import METRE
from railroads.ui.pixel.tunnel_portals import FRONT, facing, room

type Point = tuple[float, float]

# How far from the middle of a mouth, in cells, a point of track still counts as by it: past that it
# lies in its tunnel or not by its cell alone.
BY_MOUTH = 0.45
# How far before the mouth of a tunnel running in towards the viewer, in cells, its portal, which is
# seen from behind, may still hide a train.
BEHIND_PORTAL = 0.5


class Mouth(NamedTuple):
    """The mouth of a tunnel: the cell of the tunnel, the plane point in the middle of the mouth, the
    way into the rock its portal stands facing and the way its track runs in, a unit long each, and
    how many metres of its arch there are beside the outermost track."""

    cell: Cell
    x: float
    y: float
    facing: tuple[float, float]
    way: tuple[float, float]
    room: float

    def depth(self, x: float, y: float) -> float:
        """How many cells behind the front of the portal a plane point lies, less than 0 before it."""
        dx, dy = self.facing
        return (x - self.x) * dx + (y - self.y) * dy + FRONT * METRE

    def by(self, x: float, y: float) -> bool:
        return (x - self.x) ** 2 + (y - self.y) ** 2 < BY_MOUTH**2

    @property
    def from_behind(self) -> bool:
        """Whether its portal is seen from behind, its track running in towards the viewer."""
        return self.facing[1] > 0

    def meeting(self, nose: Point, tail: Point) -> Meeting | None:
        """Where a part of a train from `tail` to `nose` runs through this mouth, or on track running
        in towards the viewer stands behind its portal; None where neither."""
        ahead, back = self.depth(*nose), self.depth(*tail)
        (inner, deep), (outer, shallow) = (nose, ahead), (tail, back)
        if back > ahead:
            (inner, deep), (outer, shallow) = (outer, shallow), (inner, deep)
        if shallow > 0 or deep <= (-BEHIND_PORTAL if self.from_behind else 0):
            return None
        share = shallow / (shallow - deep) if deep > shallow else 1.0
        at = outer[0] + (inner[0] - outer[0]) * share, outer[1] + (inner[1] - outer[1]) * share
        end = at if deep > 0 else inner
        outside = (outer[0] + end[0]) / 2, (outer[1] + end[1]) / 2
        return Meeting(self, at, outside, ahead > 0)


class Meeting(NamedTuple):
    """A part of a train at the mouth of a tunnel: the mouth, the plane point where the line it lies
    on crosses the front of the portal, the middle of what of it is outside and whether its front is
    inside."""

    mouth: Mouth
    at: Point
    outside: Point
    nose_in: bool


@dataclass(frozen=True)
class Tunnels:
    """The mountain cells tunnels run through, those only passed along an edge between two of them
    too; the mouths of each cell with any; and those by each cell that track near them may lie in."""

    cells: frozenset[Cell]
    mouths: dict[Cell, tuple[Mouth, ...]]
    near: dict[Cell, tuple[Mouth, ...]]

    @classmethod
    def of(cls, tile_map: TileMap, pieces: Iterable[Track]) -> Tunnels:
        grid, relief = tile_map.grid, tile_map.relief
        steps = grid.track_steps()
        cells: set[Cell] = set()
        mouths: dict[Cell, dict[int, Mouth]] = {}
        near: dict[Cell, dict[tuple[Cell, int], Mouth]] = {}
        for piece in pieces:
            if piece.bed != TrackBed.TUNNEL:
                continue
            cell = piece.cell
            cells.add(cell)
            x, y = (float(v) for v in grid.center(*cell))
            for end in piece.ends:
                cells.update(grid.track_flanks(cell, end))
                beyond, _ = grid.track_exit(cell, end)
                if not grid.contains(*beyond) or relief[beyond] == Relief.MOUNTAINS:
                    continue
                dx, dy = (float(v) for v in steps[end])
                far = (dx**2 + dy**2) ** 0.5
                way = -dx / far, -dy / far
                middle = x + dx / 2, y + dy / 2
                mouth = Mouth(cell, *middle, facing(*way), way, room(int(piece.width)))
                mouths.setdefault(cell, {})[end] = mouth
                for by in (cell, beyond):
                    near.setdefault(by, {})[cell, end] = mouth
        return cls(
            frozenset(cells),
            {cell: tuple(found.values()) for cell, found in mouths.items()},
            {cell: tuple(found.values()) for cell, found in near.items()},
        )

    def under(self, cell: Cell, x: float, y: float) -> bool:
        """Whether a point of track in this cell lies in a tunnel: behind the portal it is by, if
        it is by one, else in a cell a tunnel runs through."""
        for mouth in self.near.get(cell, ()):
            if mouth.by(x, y):
                return mouth.depth(x, y) > 0
        return cell in self.cells

    def meeting(self, cell: Cell, nose: Point, tail: Point) -> Meeting | None:
        """Where a part of a train with its middle in this cell runs through the mouth of a tunnel
        or is hidden behind its portal (Mouth.meeting)."""
        found = (mouth.meeting(nose, tail) for mouth in self.near.get(cell, ()))
        return next((meeting for meeting in found if meeting is not None), None)

    def behind(
        self, cells: Iterable[Cell], xs: Sequence[float], ys: Sequence[float]
    ) -> Iterator[tuple[int, Mouth]]:
        """The mouths that points of track lie just behind, with the place of each such point."""
        for k, cell in enumerate(cells):
            for mouth in self.near.get(cell, ()):
                if mouth.by(xs[k], ys[k]) and mouth.depth(xs[k], ys[k]) > 0:
                    yield k, mouth
                    break
