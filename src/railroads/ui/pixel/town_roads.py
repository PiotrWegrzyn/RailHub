"""The cobbled roads of towns: where they run over the map's plane.

A cell holding anything that does not grow from the land (GROWN_FROM_LAND: homes, works, shops,
churches, ports) or an engine shed, which fills its cell as a building does, gets a road along
every edge it shares with a cell of land, all round it, so it reads as a whole hexagon; two such
cells side by side share the road along their common edge. A loose piece of road joins the nearest other piece by the shortest way round the cells, at
most JOIN_STEPS edges, along edges with land on both sides. Corners of hexes are kept as whole numbers (corner_key), so the corner two cells share is the
same corner whichever cell it is worked out from. KeptRoads keeps the roads from one laying to the
next and works out again only the clusters of pieces round the cells that changed."""

import math
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from railroads.sim.constructions import Annex, Building, Construction, Constructions
from railroads.sim.grids import HEX_RADIUS, Cell, HexGrid
from railroads.sim.tilemap import Terrain
from railroads.ui.pixel.ground_palette import GROWN_FROM_LAND

JOIN_STEPS = 4

Corner = tuple[int, int]
Edge = tuple[Corner, Corner]
# The steps from a corner to the three corners next to it, in corner_key units: from the top
# corner of a hex up and to the two below either side, from the bottom corner down and to the
# two above.
_STEPS = (((0, -2), (1, 1), (-1, 1)), ((0, 2), (1, -1), (-1, -1)))


def corner_key(x: float, y: float) -> Corner:
    """A hex corner on the plane as whole numbers: half cells across, half radii down."""
    return round(x * 2), round(y / (HEX_RADIUS / 2))


def corner_point(corner: Corner) -> tuple[float, float]:
    return corner[0] / 2, corner[1] * HEX_RADIUS / 2


@dataclass(frozen=True)
class Roads:
    """Each road as a row of where it starts and ends on the plane (x0, y0, x1, y1)."""

    segments: npt.NDArray[np.float64]

    @classmethod
    def none(cls) -> Roads:
        return cls(np.zeros((0, 4)))


class Passable:
    """Whether a road may run along each edge of a hex, worked out as roads are first laid there
    and kept from one laying of the roads to the next while the land stays the same, since it
    depends on nothing else. Copies of the world painting elsewhere start without it."""

    def __init__(self) -> None:
        self._grid: HexGrid | None = None
        self._land: npt.NDArray[np.bool_] | None = None
        self._known: dict[Edge, bool] = {}

    def of(self, grid: HexGrid, land: npt.NDArray[np.bool_]) -> dict[Edge, bool]:
        """The edges known so far on this grid and land, forgotten if either changed."""
        if self._grid != grid or self._land is None or not np.array_equal(self._land, land):
            self._grid, self._land, self._known = grid, land.copy(), {}
        return self._known

    def __getstate__(self) -> dict[str, object]:
        return {}

    def __setstate__(self, state: dict[str, object]) -> None:
        self._grid, self._land, self._known = None, None, {}


def town_roads(constructions: Constructions, kept: KeptRoads | None = None) -> Roads:
    """The roads of every town on the map, with `kept` holding what the last laying of them
    worked out, so only what changed since is worked out again."""
    return (KeptRoads() if kept is None else kept).laid(constructions)


class KeptRoads:
    """The roads as last laid, kept so the next laying works out again only the clusters of
    pieces round the cells built in or cleared since.

    A loose piece joins another by at most JOIN_STEPS passable edges, so all a piece's search
    sees lies within JOIN_STEPS of it: the corners of other pieces, and those of joins other
    pieces made, each within JOIN_STEPS of the piece that made it. Pieces more than
    2 * JOIN_STEPS edges apart never touch each other's joins, so the pieces fall into clusters
    joined the same way alone as among all the others. Copies of the world painting elsewhere
    start without anything kept."""

    def __init__(self) -> None:
        self._reset()

    def _reset(self) -> None:
        self.passable = Passable()
        self._constructions: Constructions | None = None
        self._known: dict[Edge, bool] | None = None
        self._version = -1
        # The edges each cell with a road brings: those its buildings' slots face and those it
        # shares with a cell beside it that has a road too, with how many cells bring each.
        self._cell_edges: dict[Cell, frozenset[Edge]] = {}
        self._base: dict[Edge, int] = {}
        # Each cluster's own edges and its roads once joined, and the cluster of every corner of
        # its own edges.
        self._clusters: dict[int, tuple[set[Edge], set[Edge]]] = {}
        self._cluster_of: dict[Corner, int] = {}
        self._next = 0
        self._rows: dict[Edge, tuple[float, float, float, float]] = {}
        # The edges of the roads in order.
        self._order: list[Edge] = []
        self._roads = Roads.none()

    def __getstate__(self) -> dict[str, object]:
        return {}

    def __setstate__(self, state: dict[str, object]) -> None:
        self._reset()

    def laid(self, constructions: Constructions) -> Roads:
        tile_map = constructions.tile_map
        grid = tile_map.grid
        if not isinstance(grid, HexGrid):
            return Roads.none()
        land = tile_map.terrain == Terrain.LAND
        known = self.passable.of(grid, land)
        changed = None
        if self._constructions is constructions and self._known is known:
            changed = constructions.changed_since(self._version)
        if changed is None:
            passable = self.passable
            self._reset()
            self.passable = passable
            changed = {cell for cell, _ in constructions.cells()}
        self._constructions, self._known = constructions, known
        self._version = constructions.version
        if changed:
            self._update(constructions, grid, land, known, changed)
        return self._roads

    def _update(
        self,
        constructions: Constructions,
        grid: HexGrid,
        land: npt.NDArray[np.bool_],
        known: dict[Edge, bool],
        changed: set[Cell],
    ) -> None:
        cells = set(changed)
        for cell in changed:
            cells.update(grid.neighbours(*cell))
        roaded = {cell for cell in cells if _has_road(constructions, cell)}
        added: set[Edge] = set()
        removed: set[Edge] = set()
        for cell in cells:
            before = self._cell_edges.pop(cell, frozenset())
            after = (
                _cell_edges(constructions, grid, cell, roaded) if cell in roaded else frozenset()
            )
            if after:
                self._cell_edges[cell] = after
            for edge in before - after:
                left = self._base[edge] - 1
                if left:
                    self._base[edge] = left
                else:
                    del self._base[edge]
                    removed.add(edge)
            for edge in after - before:
                if edge in self._base:
                    self._base[edge] += 1
                else:
                    self._base[edge] = 1
                    added.add(edge)
        new = added - removed
        gone = removed - added
        if not new and not gone:
            return
        redone: set[int] = set()
        for a, b in new | gone:
            for corner in (a, b):
                if corner in self._cluster_of:
                    redone.add(self._cluster_of[corner])
        if self._clusters:
            for corner in _near({c for edge in new for c in edge}, 2 * JOIN_STEPS):
                if corner in self._cluster_of:
                    redone.add(self._cluster_of[corner])
        edges = set(new)
        lifted: set[Edge] = set()
        laid: set[Edge] = set()
        for number in redone:
            own, joined = self._clusters.pop(number)
            edges |= own
            for corner in {c for edge in own for c in edge}:
                if self._cluster_of.get(corner) == number:
                    del self._cluster_of[corner]
            for edge in joined:
                del self._rows[edge]
            lifted |= joined
        edges -= gone
        for own in _clusters(edges):
            number = self._next
            self._next += 1
            joined = _joined(own, grid, land, known)
            self._clusters[number] = (own, joined)
            for a, b in own:
                self._cluster_of[a] = self._cluster_of[b] = number
            for edge in joined:
                self._rows[edge] = (*corner_point(edge[0]), *corner_point(edge[1]))
            laid |= joined
        rows = self._rows
        # Nearly in order already, which sorts many times faster than from nothing.
        self._order = [edge for edge in self._order if edge in rows]
        self._order += sorted(laid - lifted)
        self._order.sort()
        segments = np.array([rows[edge] for edge in self._order], dtype=np.float64)
        self._roads = Roads(segments.reshape(-1, 4))


def _roaded(built: Construction) -> bool:
    """Whether what is built brings a road along the edges its slots face: a building but what
    grows from the land, or an engine shed."""
    if isinstance(built, Annex):
        return True
    return isinstance(built, Building) and built.kind not in GROWN_FROM_LAND


def _has_road(constructions: Constructions, cell: Cell) -> bool:
    return any(_roaded(built) for built in constructions.at(cell))


def _cell_edges(
    constructions: Constructions, grid: HexGrid, cell: Cell, roaded: set[Cell]
) -> frozenset[Edge]:
    """The edges `cell` brings: if it has a road, every edge it shares with a cell of land, and
    else those it shares with each cell beside it in `roaded`."""
    row, col = cell
    corners = [corner_key(x, y) for x, y in grid.corners(row, col)]
    edges: set[Edge] = set()
    own = _has_road(constructions, cell)
    terrain = constructions.tile_map.terrain
    for other in grid.neighbours(row, col):
        land = terrain[other] == Terrain.LAND
        if own and land or other in roaded or _has_road(constructions, other):
            shared = set(corners) & {corner_key(x, y) for x, y in grid.corners(*other)}
            if len(shared) == 2:
                edges.add(_edge(*shared))
    return frozenset(edges)


def _next_to(corner: Corner) -> Iterator[Corner]:
    for dx, dy in _STEPS[corner[1] % 3]:
        yield corner[0] + dx, corner[1] + dy


def _near(corners: set[Corner], steps: int) -> set[Corner]:
    """The corners at most `steps` edges from any of `corners`, over land or water alike."""
    seen = set(corners)
    edge = list(corners)
    for _ in range(steps):
        edge = [
            there
            for corner in edge
            for there in _next_to(corner)
            if there not in seen and not seen.add(there)
        ]
    return seen


def _clusters(edges: set[Edge]) -> list[set[Edge]]:
    """The edges split into clusters of pieces, no piece within 2 * JOIN_STEPS edges of a piece
    in another cluster, counting edges over water too, so pieces that joins along passable
    edges could bring together are surely in one cluster.

    Every corner within JOIN_STEPS of a piece is marked with a piece nearest it, and two pieces
    whose marks meet across an edge fall in one cluster: on a way of at most 2 * JOIN_STEPS
    edges between two pieces every corner lies within JOIN_STEPS of one, and of each two corners
    side by side on it one lies within JOIN_STEPS - 1, so its marks spread to the other."""
    parent: dict[Corner, Corner] = {}

    def find(corner: Corner) -> Corner:
        while parent.setdefault(corner, corner) != corner:
            parent[corner] = parent[parent[corner]]
            corner = parent[corner]
        return corner

    for a, b in edges:
        parent[find(a)] = find(b)
    mark = {corner: find(corner) for corner in parent}
    edge = list(mark)
    for _ in range(JOIN_STEPS):
        reached = []
        for corner in edge:
            x, y = corner
            own = mark[corner]
            for dx, dy in _STEPS[y % 3]:
                there = (x + dx, y + dy)
                other = mark.get(there)
                if other is None:
                    mark[there] = own
                    reached.append(there)
                elif other != own:
                    one, two = find(other), find(own)
                    if one != two:
                        parent[one] = two
        edge = reached
    found: dict[Corner, set[Edge]] = {}
    for a, b in edges:
        found.setdefault(find(a), set()).add((a, b))
    return list(found.values())


def _edge(a: Corner, b: Corner) -> Edge:
    return (a, b) if a < b else (b, a)


def _cells_beside(a: Corner, b: Corner, grid: HexGrid) -> tuple[Cell, Cell] | None:
    """The two cells an edge between corners `a` and `b` lies between, or None if it is no
    edge of a hex."""
    (ax, ay), (bx, by) = corner_point(a), corner_point(b)
    mx, my = (ax + bx) / 2, (ay + by) / 2
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    nx, ny = -dy / length * 0.1, dx / length * 0.1
    one, two = cell_at_point(mx + nx, my + ny), cell_at_point(mx - nx, my - ny)
    if one == two:
        return None
    for cell in (one, two):
        if not grid.contains(*cell):
            return None
        if {a, b} - {corner_key(x, y) for x, y in grid.corners(*cell)}:
            return None
    return one, two


def cell_at_point(x: float, y: float) -> Cell:
    """HexGrid.cell_at for one point, without numpy, which is many times slower for one."""
    px, py = x - 0.5, y - HEX_RADIUS
    q, r = px - py / math.sqrt(3), py * 2 / math.sqrt(3)
    s = -q - r
    round_q, round_r, round_s = round(q), round(r), round(s)
    error_q, error_r, error_s = abs(round_q - q), abs(round_r - r), abs(round_s - s)
    if error_q > error_r and error_q > error_s:
        round_q = -round_r - round_s
    elif error_r > error_s:
        round_r = -round_q - round_s
    return round_r, round_q + (round_r - (round_r & 1)) // 2


def _passable(a: Corner, b: Corner, grid: HexGrid, land: npt.NDArray[np.bool_]) -> bool:
    cells = _cells_beside(a, b, grid)
    return cells is not None and all(land[cell] for cell in cells)


def _joined(
    edges: set[Edge], grid: HexGrid, land: npt.NDArray[np.bool_], known: dict[Edge, bool]
) -> set[Edge]:
    """The roads with every loose piece joined to the nearest other piece, smallest first, by
    the shortest way along the edges of hexes with land on both sides, at most JOIN_STEPS
    edges; `known` holds the edges already found passable or not."""
    edges = set(edges)
    parent: dict[Corner, Corner] = {}

    def passable(a: Corner, b: Corner) -> bool:
        edge = _edge(a, b)
        if edge not in known:
            known[edge] = _passable(a, b, grid, land)
        return known[edge]

    def find(corner: Corner) -> Corner:
        while parent.setdefault(corner, corner) != corner:
            parent[corner] = parent[parent[corner]]
            corner = parent[corner]
        return corner

    for a, b in edges:
        parent[find(a)] = find(b)
    pieces: dict[Corner, list[Corner]] = {}
    for corner in list(parent):
        pieces.setdefault(find(corner), []).append(corner)
    for piece in sorted(pieces.values(), key=lambda corners: (len(corners), min(corners))):
        owner = find(piece[0])
        came: dict[Corner, Corner | None] = dict.fromkeys(piece)
        queue = deque((corner, 0) for corner in sorted(piece))
        reached = None
        while queue and reached is None:
            corner, steps = queue.popleft()
            if steps >= JOIN_STEPS:
                continue
            for dx, dy in _STEPS[corner[1] % 3]:
                there = (corner[0] + dx, corner[1] + dy)
                if there in came or not passable(corner, there):
                    continue
                came[there] = corner
                if there in parent and find(there) != find(owner):
                    reached = there
                    break
                queue.append((there, steps + 1))
        if reached is None:
            continue
        corner = reached
        while (before := came[corner]) is not None:
            edges.add(_edge(corner, before))
            parent[find(corner)] = find(before)
            corner = before
    return edges
