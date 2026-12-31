"""Planning track between two cells, the way a player lays it: the cheapest route that turns no
more than MAX_TURN_DEG in any cell, bridging rivers and lakes and tunnelling through mountains,
and keeping to empty land where it can: each building that would have to move out of its way
costs as many cells of track as its price would lay, and at least BUILDING_COST and more for the
room it takes (SPACE_COST), so track goes round farms and
works rather than through them.

Track leaves a cell through the middle of an edge, into the cell next to it, or through a corner,
along the edge between two cells into the cell beyond; corners let track run straight where edges
would zigzag. Stations at either end are joined without track in their own cell; a station in
between is never crossed. A station that no track joins yet turns to the way track comes into it,
from its side too; one that track joins already is joined only at its ends, and a route that would
end against its side runs on into it instead.

A route that starts or ends where track is already laid joins it: its first or last piece runs
from a point where that track carries on, turning no more than MAX_TURN_DEG, so trains can run
from one onto the other, and a dead end there is turned to where the route goes instead of being
left as a stub. Following laid track is cheap (REUSE_COST), and the track a route runs along is
widened or electrified to match it. Elsewhere an open end runs straight on across its cell.
"""

import heapq
import itertools
import math
from dataclasses import dataclass, field, replace
from functools import cache

from railroads.sim.constructions import (
    ANNEX_SPACE,
    MAX_TURN_DEG,
    STATION_RELIEF,
    TURN_SLACK_DEG,
    Annex,
    Building,
    Constructions,
    Facility,
    Station,
    Track,
    TrackWidth,
)
from railroads.sim.demolition import (
    clearing,
    clearing_price,
    leaving_price,
    moving_price,
    remove_added,
    station_site,
    station_site_price,
)
from railroads.sim.facilities import LEVEL as FACILITY_LEVEL
from railroads.sim.facilities import PLACED
from railroads.sim.facilities import REACH as FACILITY_REACH
from railroads.sim.finance import TRACK_PRICE, track_price
from railroads.sim.grids import Cell, Grid
from railroads.sim.growth import Growth
from railroads.sim.ownership import Owners
from railroads.sim.railway import PLATFORM_REACH, Railway
from railroads.sim.steps import Steps, finish
from railroads.sim.tilemap import Relief, Terrain, Tile
from railroads.sim.track_rules import BRIDGES, Bridge, TrackBed, carries, track_rules_for

# The least each building that must move aside adds to a cell's cost, against a cell of new
# track on open flat land, and how much more for each unit of room it takes; one dearer to move
# adds as many cells of track as its price would lay.
BUILDING_COST = 2.5
SPACE_COST = 0.5
# How far beyond the straight line between the ends a route may wander, in cells.
DETOUR_CELLS = 12
# What running along track already laid costs, against new track on open flat land.
REUSE_COST = 0.5
# What each bend costs the planner, against a cell of new track on open flat land, so that
# routes run straight and turn seldom instead of zigzagging.
BEND_COST = 0.6
# How many states the search takes off its frontier between the steps of plan_route_steps: about
# a millisecond's work on a desktop.
PLAN_STEP = 256

# The planner numbers cells row by row with this many cells of border round the map, so that a
# step from any cell on it, through a corner too, lands on a numbered cell.
_BORDER = 2
# The search keeps a state as a cell's number times 16 plus the point track came in by, or plus
# this where track may leave by any point: at the start of a route from open land or a station.
_ANYWHERE = 15

type State = tuple[Cell, int | None]
# What a cell offers track: the bed it would be laid on, the beds it could take (a bit for each,
# 1 << bed), and what new track on its bed costs the planner before any buildings, None where
# none can go.
type _Ground = tuple[TrackBed | None, int, float | None]
# What leaving a cell takes, as `_Planner._leave` works it out.
type _Leaving = tuple[float, float, tuple[int, ...], tuple[tuple[int, ...], ...], tuple[int, ...]]


@dataclass(frozen=True, slots=True)
class Route:
    """Planned track: the pieces it runs along, in order, as they will be once it is laid, and
    what it costs to plan. `replaces` maps a piece to the track it takes the place of: a dead end
    turned towards where the route goes, or track widened or electrified. `turns` maps a station
    that no track joins yet to the ends it turns to, so the route comes into it by one."""

    cells: list[Cell]
    pieces: list[Track]
    cost: float
    replaces: dict[Track, Track] = field(default_factory=dict)
    turns: dict[Cell, tuple[int, int]] = field(default_factory=dict)

    def changes(self, constructions: Constructions) -> list[tuple[Track, Track | None]]:
        """The pieces that laying the route builds, each with the track it takes the place of."""
        return [
            (piece, self.replaces.get(piece))
            for piece in self.pieces
            if piece not in constructions.at(piece.cell)
        ]


def bed_for(constructions: Constructions, cell: Cell) -> TrackBed | None:
    """What track in this cell would be laid on, or None where none can go."""
    return _bed_on(constructions.tile_map.tile(cell))


def _bed_on(tile: Tile) -> TrackBed | None:
    if tile.terrain in (Terrain.RIVER, Terrain.LAKE):
        return TrackBed.BRIDGE
    if tile.terrain == Terrain.SEA:
        return None
    return TrackBed.TUNNEL if tile.relief == Relief.MOUNTAINS else TrackBed.GROUND


def _ground_of(tile: Tile) -> _Ground:
    """The bed track takes in a cell of this tile, the beds it could take as bits, and what new
    track costs a unit of length there, None where none can go. It hangs on the tile's terrain,
    relief and minor river alone."""
    bed = _bed_on(tile)
    takes = sum(1 << other for other in TrackBed if track_rules_for(tile, other).can_build)
    buildable = bed is not None and takes >> bed & 1
    factor = track_rules_for(tile, bed).cost_factor if buildable else None
    return bed, takes, factor


# _ground_of by the terrain and relief of the tile, as numbered in a TileMap, and whether a minor
# river runs through it.
_GROUNDS: dict[tuple[int, int, bool], _Ground] = {}


@dataclass(frozen=True, slots=True)
class Bridging:
    """How new track bridges: the kind of bridge the player picked, None to leave it to the
    planner, and the kinds the player can build. Over rivers and lakes the picked kind, or the
    cheapest that carries the track; over track a flyover only of a kind picked that goes over
    track, else a level crossing."""

    picked: Bridge | None = None
    open: tuple[Bridge, ...] = tuple(Bridge)

    def over_water(self, width: TrackWidth, electric: bool, maglev: bool) -> Bridge | None:
        """The kind of bridge track of this width, electric or maglev takes over water, None if
        none can carry it."""
        kinds = (self.picked,) if self.picked is not None else self.open
        return next((kind for kind in kinds if carries(kind, int(width), electric, maglev)), None)

    @property
    def flyover(self) -> Bridge | None:
        """The kind of bridge new track crossing laid track goes over it on, if any."""
        picked = self.picked
        return picked if picked is not None and BRIDGES[picked].over_track else None


# Bridging left to the planner with every kind of bridge open.
ANY_BRIDGE = Bridging()


def plan_route(
    constructions: Constructions,
    start: Cell,
    end: Cell,
    width: TrackWidth = TrackWidth.SINGLE,
    electric: bool = False,
    maglev: bool = False,
    bridging: Bridging = ANY_BRIDGE,
    anger: int = 0,
) -> Route | None:
    """The cheapest track of this width, electric, maglev or neither, from `start` to `end`,
    bridging as asked while the company's anger is `anger`, or None if there is no way."""
    return finish(
        plan_route_steps(constructions, start, end, width, electric, maglev, bridging, anger)
    )


def plan_route_steps(
    constructions: Constructions,
    start: Cell,
    end: Cell,
    width: TrackWidth = TrackWidth.SINGLE,
    electric: bool = False,
    maglev: bool = False,
    bridging: Bridging = ANY_BRIDGE,
    anger: int = 0,
) -> Steps[Route | None]:
    """plan_route in steps of about PLAN_STEP cells searched, which a caller can spread over
    frames; the constructions mustn't change between them."""
    if start == end:
        return None
    electric = electric and not maglev
    planner = _Planner(constructions, start, end, width, electric, maglev, bridging, anger)
    route = yield from planner.plan()
    if route is None or not route.pieces:
        return route
    start_side = _side_station(constructions, route, route.pieces[0], start)
    end_side = _side_station(constructions, route, route.pieces[-1], end)
    if start_side is None and end_side is None:
        return route
    start, end = start_side or start, end_side or end
    if start == end:
        return route
    into = yield from _Planner(
        constructions, start, end, width, electric, maglev, bridging, anger
    ).plan()
    return route if into is None else into


def route_price(
    constructions: Constructions, route: Route, anger: int = 0, owners: Owners | None = None
) -> float:
    """What laying the route costs while the company's anger is `anger`: the price of each new
    piece, less the price of the track it takes the place of unless that is a bridge built again
    of another kind, which costs all its price anew, and the price of moving aside the buildings
    in its way."""
    tile_map = constructions.tile_map
    total = 0.0
    for piece, old in route.changes(constructions):
        tile = tile_map.tile(piece.cell)
        refund = 0.0 if old is None or _rebuilt(piece, old) else track_price(old, tile)
        total += track_price(piece, tile) - refund
    return total + leaving_price(in_the_way(constructions, route), anger, owners)


def in_the_way(constructions: Constructions, route: Route) -> list[Building]:
    """The buildings laying the route moves aside, in the order it moves them: for room, and
    those taking half a cell the track would leave no half to stand on."""
    changes = route.changes(constructions)
    replaced = {old for _, old in changes if old is not None}
    room: dict[Cell, int] = {}
    points: dict[Cell, set[int]] = {}
    for piece, old in changes:
        others = [t for t in constructions.track_at(piece.cell) if t != old]
        widest = max((int(t.width) for t in others), default=0)
        needed = max(0, int(piece.width) - widest)
        room[piece.cell] = max(room.get(piece.cell, 0), needed)
        kept = [t for t in constructions.track_at(piece.cell) if t not in replaced]
        points.setdefault(piece.cell, {p for t in kept for p in t.ends}).update(piece.ends)
    return [
        building
        for cell, units in room.items()
        for building in clearing(constructions, cell, units, points[cell]) or []
    ]


def lay_route(growth: Growth, route: Route) -> set[Cell]:
    """Lays the planned track, making room for it as it goes; returns the cells that changed."""
    constructions = growth.constructions
    changed: set[Cell] = set()
    for cell, ends in route.turns.items():
        if constructions.station_ends(cell) == ends:
            continue
        station = constructions.station_at(cell)
        shed = constructions.shed_at(cell)
        if station is not None:
            constructions.remove(station)
            constructions.build(Station(cell, ends, station.main))
            changed.add(cell)
        elif shed is not None:
            constructions.remove(shed)
            constructions.build(replace(shed, ends=ends))
            changed.add(cell)
    changes = route.changes(constructions)
    laid_on = {piece.cell for piece, _ in changes}
    for piece, old in changes:
        replacing = old is not None and old in constructions.at(piece.cell)
        if replacing:
            constructions.remove(old)
        points = constructions.track_points_at(piece.cell) | set(piece.ends)
        changed |= growth.room.move_aside(
            piece.cell, constructions.room_needed(piece), laid_on, points
        )
        if constructions.why_not(piece) is None:
            constructions.build(piece)
            changed.add(piece.cell)
        elif replacing:
            constructions.build(old)
    return changed


def station_way(constructions: Constructions, cell: Cell) -> tuple[int, int]:
    """The way a station built in the cell would take its track through it: along straight
    track through the cell, else towards track that ends pointing into it, else across."""
    grid = constructions.tile_map.grid
    count = len(grid.track_points())
    for piece in constructions.track_at(cell):
        start, end = piece.ends
        if (start + count // 2) % count == end and start in grid.track_ends():
            return start, end
    for point in grid.track_ends():
        beyond, entry = grid.track_exit(cell, point)
        if grid.contains(*beyond) and any(
            entry in piece.ends for piece in constructions.track_at(beyond)
        ):
            return tuple(sorted((point, (point + count // 2) % count)))  # type: ignore[return-value]
    return 0, count // 2


def station_problem(constructions: Constructions, cell: Cell) -> str | None:
    """Why a station cannot go in the cell, or None if it can."""
    tile = constructions.tile_map.tile(cell)
    if any(isinstance(b, Station) for b in constructions.at(cell)):
        return "there is a station here already"
    if any(isinstance(b, Annex) for b in constructions.at(cell)):
        return "a station facility stands here"
    if tile.terrain == Terrain.RIVER:
        return "stations can't stand in a river"
    if tile.terrain != Terrain.LAND:
        return "stations can't stand on water"
    if constructions.tile_map.is_locked(cell):
        return "this land is not yours yet"
    if tile.relief == Relief.MOUNTAINS:
        return "stations can't stand on mountains"
    if station_site_price(constructions, cell) is None:
        return "a building here can't be moved"
    return None


def build_station(
    growth: Growth, cell: Cell, ends: tuple[int, int] | None = None
) -> set[Cell] | None:
    """Builds a station in the cell, its track running between `ends` (by default the way of
    station_way), moving aside the buildings there and taking the place of any track
    through it; None if a station cannot go there (water, mountains, a station already, a way
    that is not straight, or a building that cannot be moved). Clearing the cell costs
    station_site_price."""
    constructions = growth.constructions
    station = Station(cell, station_way(constructions, cell) if ends is None else ends)
    if station_problem(constructions, cell) is not None:
        return None
    if ends is not None and constructions.way_problem(ends) is not None:
        return None
    for piece in constructions.track_at(cell):
        constructions.remove(piece)
    changed = growth.room.move_aside(cell, station.space)
    constructions.build(station)
    return changed | {cell}


def add_platform(
    growth: Growth, station: Cell, cell: Cell, ends: tuple[int, int] | None = None
) -> set[Cell] | None:
    """Adds a platform to a station in a free cell up to PLATFORM_REACH cells from it, its track
    running between `ends`, clearing the cell as a new station would; None if it cannot go
    there."""
    constructions = growth.constructions
    if constructions.station_at(station) is None or constructions.main_station(station) != station:
        return None
    if cell not in growth.grid.within(station, PLATFORM_REACH):
        return None
    changed = build_station(growth, cell, ends)
    if changed is None:
        return None
    built = constructions.station_at(cell)
    assert built is not None
    constructions.remove(built)
    constructions.build(Station(cell, built.ends, station))
    return changed


def facility_problem(
    constructions: Constructions, level: int, station: Cell, facility: Facility, cell: Cell
) -> str | None:
    """Why a facility that stands on the map (PLACED) cannot go up in the cell beside a station
    raised to `level`, or None if it can: it needs its level, one of a kind, a cell of land next
    to the station or one of its platforms with no station or other facility in it, and room
    enough for it there once the buildings that can be are moved aside; an engine shed, which
    fills its cell, takes the place of any track there with its own, as a station does."""
    if facility not in PLACED:
        return "it goes in the station itself"
    if constructions.station_at(station) is None or constructions.main_station(station) != station:
        return "there is no station here"
    if level < FACILITY_LEVEL[facility]:
        return f"the station must be raised to level {FACILITY_LEVEL[facility]} first"
    if facility in constructions.annexes(station):
        return f"the station has {facility.value} already"
    grid = constructions.tile_map.grid
    if not any(
        cell in grid.within(own, FACILITY_REACH) for own in constructions.station_cells(station)
    ):
        return f"it must stand within {FACILITY_REACH} cells of the station or a platform"
    if any(isinstance(built, Station | Annex) for built in constructions.at(cell)):
        return "the cell has a station or a facility in it"
    tile = constructions.tile_map.tile(cell)
    if constructions.tile_map.is_locked(cell):
        return "this land is not yours yet"
    if tile.terrain != Terrain.LAND:
        return "facilities can't stand on water"
    if tile.relief not in STATION_RELIEF:
        return f"facilities can't stand on {tile.relief.name.lower()}"
    if facility == Facility.ENGINE_SHED:
        return (
            "a building here can't be moved" if station_site(constructions, cell) is None else None
        )
    units = ANNEX_SPACE[facility]
    room = constructions.space_left(cell) + sum(b.space for b in constructions.buildings_at(cell))
    if room < units:
        return "the track leaves no room for it"
    if clearing_price(constructions, cell, units) is None:
        return "a building here can't be moved"
    return None


def facility_site(constructions: Constructions, cell: Cell, facility: Facility) -> list[Building]:
    """The buildings that must move aside for a facility in the cell: for an engine shed every
    one there, as for a station."""
    if facility == Facility.ENGINE_SHED:
        return station_site(constructions, cell) or []
    return clearing(constructions, cell, ANNEX_SPACE[facility]) or []


def facility_site_price(
    constructions: Constructions,
    cell: Cell,
    facility: Facility,
    anger: int = 0,
    owners: Owners | None = None,
) -> float:
    """What clearing room in a cell for a facility costs while the company's anger is `anger`:
    moving aside the buildings that must go."""
    if facility == Facility.ENGINE_SHED:
        return station_site_price(constructions, cell, anger, owners) or 0.0
    return clearing_price(constructions, cell, ANNEX_SPACE[facility], anger, owners) or 0.0


def add_facility(
    growth: Growth,
    station: Cell,
    facility: Facility,
    cell: Cell,
    ends: tuple[int, int] | None = None,
) -> set[Cell]:
    """Puts up a facility beside a station in the cell, moving aside the buildings in its way,
    which facility_problem must have allowed; returns the cells that changed. An engine shed
    takes the place of the track there with its own, running between `ends` (by default the way
    of station_way)."""
    constructions = growth.constructions
    shed_ends = None
    if facility == Facility.ENGINE_SHED:
        shed_ends = station_way(constructions, cell) if ends is None else ends
        for piece in constructions.track_at(cell):
            constructions.remove(piece)
    changed = growth.room.move_aside(cell, ANNEX_SPACE[facility])
    constructions.build(Annex(cell, facility, station, shed_ends))
    return changed | {cell}


def move_station(
    growth: Growth, railway: Railway, old: Cell, new: Cell, ends: tuple[int, int] | None = None
) -> set[Cell] | None:
    """Moves a station to another cell, clearing it as a new station would, its track running
    between `ends` there (by default the way of station_way); its trains, name and goods go with
    it, its level and storage start again. Returns the cells that changed, or None if it cannot
    go there."""
    constructions = growth.constructions
    station = constructions.station_at(old)
    if new == old or station is None or station.main is not None:
        return None
    if station_site_price(constructions, new) is None:
        return None
    constructions.remove(station)
    changed = build_station(growth, new, ends)
    if changed is None:
        constructions.build(station)
        return None
    platforms = remove_added(constructions, old)
    railway.moved(old, new)
    return changed | {old} | platforms


@dataclass(frozen=True, slots=True)
class _Geometry:
    """How track runs from cell to cell on one grid, worked out once for every search on it.
    The planner numbers cells row by row, `columns` to a row: the map's and a border on either
    side. `turns` holds how far track bends between two points, as Grid.track_turn, and
    `exits`, for each point track comes in by (and _ANYWHERE), the points it may leave by,
    turning no more than MAX_TURN_DEG, and `bends` what leaving by each costs the planner
    for turning. By the point it leaves by, `lengths` is how far it runs
    to the centre of the next cell and `entries` the point it comes in there by; for even and
    odd rows, `steps` is what to add to a cell's number for that next cell and `flanks` for the
    two cells a corner runs between. `ends` lists the points track may use at all
    (Grid.track_ends), `edges` has a bit for each of them in the middle of an edge, 1 << point,
    and `corners` lists the others."""

    points: int
    columns: int
    ends: tuple[int, ...]
    edges: int
    corners: tuple[int, ...]
    turns: tuple[tuple[float, ...], ...]
    exits: tuple[tuple[int, ...], ...]
    bends: tuple[tuple[float, ...], ...]
    lengths: tuple[float, ...]
    entries: tuple[int, ...]
    steps: tuple[tuple[int, ...], ...]
    flanks: tuple[tuple[tuple[int, ...], ...], ...]


@cache
def _geometry(grid: Grid) -> _Geometry:
    points = len(grid.track_points())
    ends = grid.track_ends()
    columns = grid.cols + 2 * _BORDER
    turns = tuple(
        tuple(grid.track_turn(start, end) for end in range(points)) for start in range(points)
    )
    exits: list[tuple[int, ...]] = [()] * (_ANYWHERE + 1)
    for entry in ends:
        exits[entry] = tuple(
            point
            for point in ends
            if point != entry and turns[entry][point] <= MAX_TURN_DEG + TURN_SLACK_DEG
        )
    exits[_ANYWHERE] = ends
    bends = [tuple(0.0 if turn < TURN_SLACK_DEG else BEND_COST for turn in row) for row in turns]
    bends += [(0.0,) * points] * (_ANYWHERE + 1 - points)
    origins = [(0, 0), (1, 0)]

    def offset(origin: Cell, cell: Cell) -> int:
        return (cell[0] - origin[0]) * columns + cell[1] - origin[1]

    return _Geometry(
        points=points,
        columns=columns,
        ends=ends,
        edges=sum(1 << point for point in ends if point % 2 == 0),
        corners=tuple(point for point in ends if point % 2 == 1),
        turns=turns,
        exits=tuple(exits),
        bends=tuple(bends),
        lengths=tuple(float(math.hypot(*step)) for step in grid.track_steps()),
        entries=tuple(grid.track_exit(origins[0], point)[1] for point in range(points)),
        steps=tuple(
            tuple(offset(origin, grid.track_exit(origin, point)[0]) for point in range(points))
            for origin in origins
        ),
        flanks=tuple(
            tuple(
                tuple(offset(origin, side) for side in grid.track_flanks(origin, point))
                for point in range(points)
            )
            for origin in origins
        ),
    )


@dataclass
class _Planner:
    """Plans one route. What the search needs to know of a cell is worked out the first time it
    asks and kept by the cell's number (see _Geometry), since it asks again for every point
    track can come into the cell by."""

    constructions: Constructions
    start: Cell
    end: Cell
    width: TrackWidth
    electric: bool
    maglev: bool
    bridging: Bridging = field(default_factory=Bridging)
    anger: int = 0
    _costs: dict[Cell, float | None] = field(default_factory=dict, init=False)
    _reach: float = field(default=0.0, init=False)
    _centers: tuple[tuple[float, float], tuple[float, float]] = field(init=False)
    _geometry: _Geometry = field(init=False)
    _to_end: list[float | None] = field(init=False)
    _leaving: list[_Leaving | None] = field(init=False)
    _grounds: list[_Ground | None] = field(init=False)
    _exits: dict[int, tuple[tuple[int, ...], ...]] = field(default_factory=dict, init=False)
    # The ends of the stations the route starts and ends at, if it does: it leaves the first by
    # running straight through it and out of one end, and comes into the last by one end.
    _ways_out: tuple[int, ...] = field(default=(), init=False)
    _ways_in: tuple[int, ...] = field(default=(), init=False)
    # The kind of bridge the route crosses rivers and lakes on, None if none can carry it.
    _water_bridge: Bridge | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        self._water_bridge = self.bridging.over_water(self.width, self.electric, self.maglev)
        grid = self.constructions.tile_map.grid
        start, end = grid.center(*self.start), grid.center(*self.end)
        self._reach = math.dist(start, end) + DETOUR_CELLS  # type: ignore[arg-type]
        self._centers = (start, end)  # type: ignore[assignment]
        self._geometry = _geometry(grid)
        numbered = (grid.rows + 2 * _BORDER) * self._geometry.columns
        self._to_end = [None] * numbered
        self._leaving = [None] * numbered
        self._grounds = [None] * numbered

    def plan(self) -> Steps[Route | None]:
        constructions = self.constructions
        grid = constructions.tile_map.grid
        if not (grid.contains(*self.start) and grid.contains(*self.end)):
            return None
        if not self._enterable(self.end):
            return None
        start_station = _is_station(constructions, self.start)
        if not start_station and self._cell_cost(self.start) is None:
            return None
        if start_station:
            self._ways_out = _station_ways(constructions, self.start)
        if _is_station(constructions, self.end):
            self._ways_in = _station_ways(constructions, self.end)
        seeds, joins = self._ends_joined()
        along = {
            point
            for piece in constructions.track_at(self.start)
            for point in piece.ends
            if point not in seeds
        }
        route = yield from self._search([*(seeds or [None]), *sorted(along)], joins, along)
        if route is None and (joins or (seeds and not start_station)):
            route = yield from self._search([*self._ways_out] or [None], [], set())
        return route

    def _ends_joined(self) -> tuple[list[int], list[int]]:
        """The points the route may start from and those it may lead out by. A station both its ends
        could join is left to one of them, unless they come to it from opposite sides: one it
        starts or ends at to that end, and one beside both to its end where its start joins
        something else too, or else to its start."""
        constructions, start, end = self.constructions, self.start, self.end
        grid = constructions.tile_map.grid
        from_station, to_station = (
            _is_station(constructions, start),
            _is_station(constructions, end),
        )
        seeds = [*self._ways_out] if from_station else self._joins(start)
        joins = [] if to_station else self._joins(end)
        if from_station:
            return seeds, [point for point in joins if grid.track_exit(end, point)[0] != start]
        if to_station:
            return [point for point in seeds if grid.track_exit(start, point)[0] != end], joins
        half = self._geometry.points // 2
        for out in [*joins]:
            beyond, side = grid.track_exit(end, out)
            beside = next(
                (point for point in seeds if grid.track_exit(start, point)[0] == beyond), None
            )
            if beside is None or not _is_station(constructions, beyond):
                continue
            if grid.track_exit(start, beside)[1] == (side + half) % (2 * half):
                continue
            if len(seeds) > 1:
                seeds.remove(beside)
            else:
                joins.remove(out)
        return seeds, joins

    def _search(
        self, seeds: list[int | None], joins: list[int], along: set[int]
    ) -> Steps[Route | None]:
        """A* over cells and the point track came into them by. `seeds` are the points the
        first piece may start from (None for anywhere); from those in `along` it can only run
        along track already laid. The last piece must lead out by one of `joins` (with none,
        anywhere), unless the route comes in along laid track and runs on along it."""
        lengths, entries = self._geometry.lengths, self._geometry.entries
        bends = self._geometry.bends
        to_end, leaving = self._to_end, self._leaving
        start, end = self._number(self.start), self._number(self.end)
        push, pop, count, inf = heapq.heappush, heapq.heappop, itertools.count().__next__, math.inf
        frontier: list[tuple[float, int, int]] = []
        best: dict[int, float] = {}
        for seed in seeds:
            key = start << 4 | (_ANYWHERE if seed is None else seed)
            push(frontier, (0.0, count(), key))
            best[key] = 0.0
        known = best.get
        came: dict[int, int] = {}
        done = bytearray(len(to_end) << 4)
        searched = 0
        while frontier:
            key = pop(frontier)[2]
            if done[key]:
                continue
            done[key] = 1
            searched += 1
            if searched % PLAN_STEP == 0:
                yield
            index, entry = key >> 4, key & 15
            if index == end:
                assert entry != _ANYWHERE
                if self._ways_in and entry not in self._ways_in:
                    continue
                join = self._join(entry, joins)
                if join is None and self._came_along(came, key):
                    join = self._run_on(entry)
                if not joins or join is not None:
                    return self._route(came, key, best[key], join)
                continue
            cost, along_cost, laid, exits, steps = leaving[index] or self._leave(index)
            runs_on = laid[entry]
            leads = exits[entry]
            if index == start and key not in came and entry in along:
                leads = tuple(point for point in leads if runs_on >> point & 1)
            if index == start and key not in came and self._ways_out:
                leads = tuple(
                    point
                    for point in exits[_ANYWHERE]
                    if point in self._ways_out and point != entry
                )
            so_far = best[key]
            turning = bends[entry]
            for exit_point in leads:
                nxt = index + steps[exit_point]
                left = to_end[nxt]
                if left is None:
                    left = self._open(nxt)
                if left < 0.0:
                    continue
                piece = along_cost if runs_on >> exit_point & 1 else cost
                total = so_far + piece * lengths[exit_point] + turning[exit_point]
                nxt_key = nxt << 4 | entries[exit_point]
                if total < known(nxt_key, inf):
                    best[nxt_key] = total
                    came[nxt_key] = key
                    push(frontier, (total + left, count(), nxt_key))
        return None

    def _number(self, cell: Cell) -> int:
        return (cell[0] + _BORDER) * self._geometry.columns + cell[1] + _BORDER

    def _cell(self, index: int) -> Cell:
        row, col = divmod(index, self._geometry.columns)
        return row - _BORDER, col - _BORDER

    def _state(self, key: int) -> State:
        entry = key & 15
        return self._cell(key >> 4), None if entry == _ANYWHERE else entry

    def _open(self, index: int) -> float:
        """How far the numbered cell is from the end as the crow flies, which the search takes
        as its guess of what is left to pay from there; -1 where the route may not go into it:
        off the map, too far out of its way, a station other than the end, or where no track
        can go."""
        cell = self._cell(index)
        grid = self.constructions.tile_map.grid
        left = -1.0
        if grid.contains(*cell):
            here = grid.center(*cell)
            start, end = self._centers
            to_end = math.dist(here, end)  # type: ignore[arg-type]
            near = math.dist(here, start) + to_end <= 2 * self._reach  # type: ignore[arg-type]
            if near and self._enterable(cell):
                left = to_end
        self._to_end[index] = left
        return left

    def _leave(self, index: int) -> _Leaving:
        """What track leaving the numbered cell costs a unit of length, new and along track
        laid there; by the point it comes in by, the points laid track runs on to (a bit for
        each, 1 << point) and the points it may leave by, turning no more than MAX_TURN_DEG and
        as far as corners go; and the steps to the cells beyond each point."""
        constructions = self.constructions
        cell = self._cell(index)
        laid = [0] * (_ANYWHERE + 1)
        for piece in constructions.track_at(cell):
            first, second = piece.ends
            laid[first] |= 1 << second
            laid[second] |= 1 << first
        if _is_station(constructions, cell):
            cost, along_cost = 0.0, 0.0
        else:
            new_cost = self._cell_cost(cell)
            assert new_cost is not None
            cost, along_cost = new_cost, REUSE_COST
        fits = self._fits(index)
        if fits not in self._exits:
            self._exits[fits] = tuple(
                tuple(point for point in exits if fits >> point & 1)
                for exits in self._geometry.exits
            )
        steps = self._geometry.steps[cell[0] % 2]
        leaving = (cost, along_cost, tuple(laid), self._exits[fits], steps)
        self._leaving[index] = leaving
        return leaving

    def _fits(self, index: int) -> int:
        """The points track may leave the numbered cell by, as bits, as far as corners go:
        through a corner, the cells on both sides must take track on the beds of the cells it
        runs between."""
        geometry = self._geometry
        parity = self._cell(index)[0] % 2
        steps, flanks = geometry.steps[parity], geometry.flanks[parity]
        ground = self._ground
        bed = ground(index)[0]
        fits = geometry.edges
        if bed is None:
            return fits
        for point in geometry.corners:
            beyond = ground(index + steps[point])[0]
            if beyond is None:
                continue
            beds = 1 << bed | 1 << beyond
            left, right = flanks[point]
            both_take = ground(index + left)[1] & ground(index + right)[1]
            if (both_take & beds) == beds:
                fits |= 1 << point
        return fits

    def _ground(self, index: int) -> _Ground:
        ground = self._grounds[index]
        if ground is None:
            cell = self._cell(index)
            tile_map = self.constructions.tile_map
            if tile_map.grid.contains(*cell) and not tile_map.is_locked(cell):
                land = (
                    int(tile_map.terrain[cell]),
                    int(tile_map.relief[cell]),
                    bool(tile_map.stream[cell]),
                )
                ground = _GROUNDS.get(land)
                if ground is None:
                    ground = _GROUNDS[land] = _ground_of(tile_map.tile(cell))
            else:
                ground = (None, 0, None)
            self._grounds[index] = ground
        return ground

    def _cell_cost(self, cell: Cell) -> float | None:
        """What new track in the cell costs the planner, or None where none can go."""
        if cell not in self._costs:
            bed, _, factor = self._ground(self._number(cell))
            if bed == TrackBed.BRIDGE and self._water_bridge is None:
                factor = None
            if factor is None:
                self._costs[cell] = None
            else:
                needed = max(0, int(self.width) - self.constructions.track_room(cell))
                crowd = max(0, needed - self.constructions.space_left(cell))
                leaving = clearing(self.constructions, cell, needed) if crowd else []
                if leaving is None:
                    self._costs[cell] = None
                else:
                    moves = sum(self._moving_cost(building) for building in leaving)
                    self._costs[cell] = factor + moves
        return self._costs[cell]

    def _moving_cost(self, building: Building) -> float:
        """What moving a building aside costs the planner: its price in cells of new track, and at
        least BUILDING_COST and more for the room it takes."""
        price = moving_price(building.kind, self.anger) or 0.0
        return max(price / TRACK_PRICE, BUILDING_COST + SPACE_COST * building.space)

    def _enterable(self, cell: Cell) -> bool:
        if _is_station(self.constructions, cell):
            return cell == self.end
        return self._cell_cost(cell) is not None

    def _joins(self, cell: Cell) -> list[int]:
        """The points of the cell where laid track or a station carries on beyond it, which new
        track there can join, a station no track joins yet from its side too."""
        constructions = self.constructions
        fits = self._fits(self._number(cell))
        return [
            point
            for point in range(self._geometry.points)
            if fits >> point & 1
            and (
                _leads_on(constructions, cell, point)
                or _turned_way(constructions, cell, point) is not None
            )
        ]

    def _join(self, entry: int, joins: list[int]) -> int | None:
        """The point the last piece leads out by to join laid track, coming in by `entry`:
        along track already there if it can, else turning as little as it can."""
        turns = self._geometry.turns[entry]
        fits = [
            point
            for point in joins
            if point != entry and turns[point] <= MAX_TURN_DEG + TURN_SLACK_DEG
        ]
        return min(
            fits,
            key=lambda point: (
                self.constructions.track_between(self.end, (entry, point)) is None,
                turns[point],
            ),
            default=None,
        )

    def _came_along(self, came: dict[int, int], key: int) -> bool:
        """Whether the route came into this state along laid track, or out of a station."""
        if key not in came:
            return False
        cell, entry = self._state(came[key])
        if _is_station(self.constructions, cell):
            return True
        exit_point = self._geometry.entries[key & 15]
        return (
            entry is not None
            and self.constructions.track_between(cell, (entry, exit_point)) is not None
        )

    def _run_on(self, entry: int) -> int | None:
        """The far end of a piece of laid track in the last cell that starts where the route
        comes in, if there is one."""
        for piece in self.constructions.track_at(self.end):
            if entry in piece.ends:
                return piece.other_end(entry)
        return None

    def _route(self, came: dict[int, int], key: int, cost: float, join: int | None) -> Route:
        constructions = self.constructions
        entries = self._geometry.entries
        steps: list[tuple[Cell, int | None, int | None]] = [(*self._state(key), None)]
        while key in came:
            previous = came[key]
            steps.append((*self._state(previous), entries[key & 15]))
            key = previous
        steps.reverse()
        pieces: list[Track] = []
        replaces: dict[Track, Track] = {}
        for index, (cell, entry, exit_point) in enumerate(steps):
            if _is_station(constructions, cell):
                continue
            bed = bed_for(constructions, cell)
            assert bed is not None
            joined = entry if index == 0 else join if exit_point is None else None
            if entry is None:
                assert exit_point is not None
                ends = self._loose_end(cell, exit_point, bed)
            elif exit_point is None:
                ends = (entry, join) if join is not None else self._loose_end(cell, entry, bed)
            else:
                ends = (entry, exit_point)
            piece = self._piece(cell, ends, bed)
            old = constructions.track_between(cell, ends)
            if old is None and joined is not None:
                old = _dead_end(constructions, cell, joined, piece.ends)
            if old is None:
                piece = self._over_track(piece)
            if old is not None:
                piece = _merged(piece, old, self.bridging.picked)
                if piece != old:
                    replaces[piece] = old
            pieces.append(piece)
        turns: dict[Cell, tuple[int, int]] = {}
        grid = constructions.tile_map.grid
        for piece in self._tips(pieces):
            for point in piece.ends:
                way = _turned_way(constructions, piece.cell, point)
                if way is not None:
                    turns.setdefault(grid.track_exit(piece.cell, point)[0], way)
        return Route([cell for cell, _, _ in steps], pieces, cost, replaces, turns)

    def _tips(self, pieces: list[Track]) -> list[Track]:
        """The first and the last piece, the one that has its say first where both could turn one
        station."""
        first, last = pieces[:1], pieces[-1:]
        return last + first if _is_station(self.constructions, self.end) else first + last

    def _piece(self, cell: Cell, ends: tuple[int, int], bed: TrackBed) -> Track:
        """New track of the route's kind in a cell, on its bridge over water."""
        bridge = self._water_bridge if bed == TrackBed.BRIDGE else None
        return Track(
            cell,
            ends,
            self.width,
            bed,
            self.electric,
            self.maglev,
            bridge or Bridge.WOOD,
            rails=not self.maglev,
        )

    def _over_track(self, piece: Track) -> Track:
        """The piece on a flyover over the track in its cell, if the player picked a bridge that
        goes over track and it would cross that track without joining it."""
        bridge = self.bridging.flyover
        if bridge is None or piece.bed != TrackBed.GROUND:
            return piece
        flyover = replace(piece, bed=TrackBed.BRIDGE, bridge=bridge)
        under = self.constructions.track_at(piece.cell)
        if under and self.constructions.why_not(flyover) is None:
            return flyover
        return piece

    def _loose_end(self, cell: Cell, joined: int, bed: TrackBed) -> tuple[int, int]:
        """The ends of the piece at an open end of a route: from the point it joins by, out the
        other side as straight as the map allows, along track already there if there is some."""
        constructions = self.constructions
        points = self._geometry.points
        turns = self._geometry.turns[joined]
        straight = (joined + points // 2) % points
        others = sorted(
            (point for point in self._geometry.ends if point != joined), key=turns.__getitem__
        )
        needed = max(0, int(self.width) - constructions.track_room(cell))
        crowded = f"Not enough room: needs {needed}, {constructions.space_left(cell)} left"
        for point in [straight, *others]:
            if turns[point] > MAX_TURN_DEG + TURN_SLACK_DEG:
                continue
            piece = self._piece(cell, (joined, point), bed)
            laid = constructions.track_between(cell, piece.ends) is not None
            if laid or constructions.why_not(piece) in (None, crowded):
                return piece.ends
        return joined, straight


def _leads_on(constructions: Constructions, cell: Cell, point: int) -> bool:
    """Whether a train leaving the cell by this point would run on: into a station by one of
    its ends, or onto track that comes into the cell beyond by that point."""
    grid = constructions.tile_map.grid
    beyond, entry = grid.track_exit(cell, point)
    if not grid.contains(*beyond):
        return False
    if _is_station(constructions, beyond):
        return entry in constructions.station_ends(beyond)
    return any(entry in piece.ends for piece in constructions.track_at(beyond))


def cuts_track(constructions: Constructions, cell: Cell, ends: tuple[int, int]) -> bool:
    """Whether a station or an engine shed put up in the cell, its track running straight
    between `ends`, would cut the track there: some of it runs on by another point."""
    return any(
        _leads_on(constructions, cell, point)
        for point in constructions.track_points_at(cell) - set(ends)
    )


def _can_turn(constructions: Constructions, cell: Cell) -> bool:
    """Whether the station, platform or engine shed in the cell may still turn: one without
    platforms of its own that no track or station joins at either end."""
    if not constructions.is_stop(cell) or constructions.platforms(cell):
        return False
    return not any(
        _leads_on(constructions, cell, point) for point in constructions.station_ends(cell)
    )


def _station_ways(constructions: Constructions, cell: Cell) -> tuple[int, ...]:
    """The points track may come into or leave the station in the cell by: its ends, or any
    way a station can run while it may still turn."""
    if not _can_turn(constructions, cell):
        return constructions.station_ends(cell)
    grid = constructions.tile_map.grid
    count = len(grid.track_points())
    return tuple(
        point
        for point in grid.track_ends()
        if constructions.way_problem((point, (point + count // 2) % count)) is None
    )


def _turned_way(constructions: Constructions, cell: Cell, point: int) -> tuple[int, int] | None:
    """The ends a station beyond the cell turns to for track leaving the cell by this point into
    its side, if it may still turn; None where track there needs no turn or cannot have one."""
    grid = constructions.tile_map.grid
    beyond, entry = grid.track_exit(cell, point)
    if not grid.contains(*beyond) or not _is_station(constructions, beyond):
        return None
    if entry in constructions.station_ends(beyond) or not _can_turn(constructions, beyond):
        return None
    count = len(grid.track_points())
    way: tuple[int, int] = tuple(sorted((entry, (entry + count // 2) % count)))  # type: ignore[assignment]
    return None if constructions.way_problem(way) is not None else way


def _side_station(
    constructions: Constructions, route: Route, piece: Track, end: Cell
) -> Cell | None:
    """The station whose side the piece at this end of the route runs into, where the end is
    not a station itself and the route does not turn that station."""
    if _is_station(constructions, end):
        return None
    grid = constructions.tile_map.grid
    for point in piece.ends:
        beyond, entry = grid.track_exit(piece.cell, point)
        if not grid.contains(*beyond) or beyond in route.turns:
            continue
        if _is_station(constructions, beyond) and entry not in constructions.station_ends(beyond):
            return beyond
    return None


def _dead_end(
    constructions: Constructions, cell: Cell, joined: int, ends: tuple[int, int]
) -> Track | None:
    """A piece in the cell from `joined` to a point that leads nowhere and no other piece uses:
    the dead end that new track joining at `joined`, between `ends`, turns into."""
    pieces = constructions.track_at(cell)
    for piece in pieces:
        if joined not in piece.ends or piece.ends == ends:
            continue
        loose = piece.other_end(joined)
        shared = any(loose in other.ends for other in pieces if other is not piece)
        if not shared and not _leads_on(constructions, cell, loose):
            return piece
    return None


def _rebuilt(piece: Track, old: Track) -> bool:
    """Whether a piece takes the place of a bridge of another kind, built again from nothing."""
    return old.bed == TrackBed.BRIDGE and piece.bridge != old.bridge


def _merged(piece: Track, old: Track, picked: Bridge | None = None) -> Track:
    """The piece, with rails if either has them, as many tracks as the wider rails, and wires
    over its rails if either has them; with a guideway if either has one, the wider of the two:
    a guideway laid over rails stands above them, and rails laid along a guideway run under it,
    each keeping its own width. A bridge is built again of the kind picked, if that carries the
    track and goes where it stands, else of the kind the piece would take where the old one
    can't carry it."""
    maglev = piece.maglev or old.maglev
    rails = piece.rails or old.rails
    width = max(each.width for each in (piece, old) if each.rails or not rails)
    guideways = [each.guideway for each in (piece, old) if each.guideway is not None]
    guideway = max(guideways) if guideways else None
    electric = (piece.electric or old.electric) and rails
    bridge = old.bridge
    if old.bed == TrackBed.BRIDGE:
        flyover = piece.bed == TrackBed.GROUND
        fits = picked is not None and carries(picked, int(width), electric, maglev)
        if fits and (not flyover or BRIDGES[picked].over_track):
            bridge = picked
        elif not carries(old.bridge, int(width), electric, maglev):
            bridge = max(piece.bridge, old.bridge)
    return Track(piece.cell, piece.ends, width, old.bed, electric, maglev, bridge, rails, guideway)


def _is_station(constructions: Constructions, cell: Cell) -> bool:
    """Whether track joins the cell only by the ends of a station, platform or engine shed."""
    return constructions.is_stop(cell)
