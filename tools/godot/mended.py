"""Rules of the Python game the core has as they were meant, where the Python code slips (BUGS.md): put
right here, so that both games can be compared to the last unit."""

import inspect
import textwrap
from dataclasses import replace

import numpy as np
import numpy.typing as npt
import true_lengths

from railroads.sim import economy, growth, power_plants, railway, routes, signals
from railroads.sim.amounts import EPSILON
from railroads.sim.constructions import BuildingKind, Track
from railroads.sim.economy import MonthOfTrade
from railroads.sim.facilities import Facility
from railroads.sim.goods import Good, Need
from railroads.sim.grids import Cell, FloatArray
from railroads.sim.growth import Growth
from railroads.sim.happenings import st_peters_town
from railroads.sim.ladders import GROWTH
from railroads.sim.move import Move
from railroads.sim.ownership import Owners
from railroads.sim.ports import _MONTHS, Ports
from railroads.sim.railway import Railway
from railroads.sim.station_goods import StationGoods
from railroads.sim.station_trade import StationTrade
from railroads.sim.tilemap import TileMap
from railroads.sim.towns import Towns
from railroads.sim.trains import Train
from railroads.sim.year_caches import year_cached
from railroads.sim.yearly import bonus_part


def mend() -> None:
    StationTrade._spare = spare
    MonthOfTrade._gather_owned = gather_again(MonthOfTrade._gather_owned)
    slip = "self._hand_out(need, good, received + mine_target - mine, received)"
    meant = "self._hand_out(need, good, before + mine_target - mine, received)"
    MonthOfTrade._serve = rewritten(MonthOfTrade._serve, economy, {slip: meant})
    mend_planner()
    signals.passes = railway.passes = passes_again(signals.passes)
    StationTrade.measure_demand = measure_all(StationTrade.measure_demand)
    railway.supply = unreserved(railway.supply)
    Railway.facility_cost = cost_unreserved(Railway.facility_cost)
    # Towns with as many people around them: the last on the map first, whatever numpy sorts them by.
    stable = {"np.argsort(near, axis=None)": 'np.argsort(near, axis=None, kind="stable")'}
    power_plants._towns_without_plant = rewritten(
        power_plants._towns_without_plant, power_plants, stable
    )
    growth.inputs_of = makers_in_order(growth.inputs_of)
    # What rounding leaves of a stock used up feeds nobody, nor does a crumb of food.
    MonthOfTrade._settle = rewritten(
        MonthOfTrade._settle, economy, {"(food <= 0)": "(food <= 1e-9)"}
    )
    Growth._stocked = rewritten(
        Growth._stocked, growth, {"stock[cells] > 0": "stock[cells] > 1e-9"}
    )
    true_lengths.mend()
    Towns.add, Towns._paint_around = add_passengers, paint_around
    Railway.new_year = begun_at_once(Railway.new_year)


def mend_buying() -> None:
    """What the Python game loses as land is bought, though it goes on: history and pilgrims, the books of buildings,
    what supply levels ordered, how long shares are held, what the ports trade this month, the way the last stop was
    reached by, and that schedules are as they were."""
    moved, take_moved, move_ports = Growth.moved, Owners.take_moved, Ports.moved
    move_onto, move_train = Railway.move_onto, Train.move
    kept = ("happenings", "ledger", "died_out", "_ordered_year", "_known", "_ordering_tiles")

    def growth_moved(self: Growth, move: Move) -> Growth:
        found = moved(self, move)
        for name in kept:
            setattr(found, name, getattr(self, name))
        for books in found.ledger._books.values():
            books.cells = move.flats(books.cells)
        if found.happenings is not None:
            found.happenings.gun_factories = [
                move.cell(cell) for cell in found.happenings.gun_factories
            ]
        return found

    def owners_moved(self: Owners, old: Owners, move: Move) -> None:
        take_moved(self, old, move)
        self._held = {(kind, move.cell(cell)): lots for (kind, cell), lots in old._held.items()}

    def ports_moved(self: Ports, growth: Growth, move: Move) -> Ports:
        found = move_ports(self, growth, move)
        if (month := _MONTHS.get(self)) is not None:
            _MONTHS[found] = replace(month, cells=move.flats(month.cells))
        return found

    def railway_moved(self: Railway, tile_map: TileMap, growth: Growth, move: Move) -> None:
        for schedule in self.schedules.all:
            schedule.shape = tuple((move.cell(cell), only) for cell, only in schedule.shape)
        move_onto(self, tile_map, growth, move)
        if self.happenings is not None and self.happenings.pilgrim_months:
            self.happenings.pilgrim_town = st_peters_town(growth)

    def train_moved(self: Train, move: Move) -> None:
        move_train(self, move)
        points, length = self.came_by
        self.came_by = [move.point(point) for point in points], length

    Growth.moved, Owners.take_moved, Ports.moved = growth_moved, owners_moved, ports_moved
    Railway.move_onto, Train.move = railway_moved, train_moved


def renew(growth: Growth) -> None:
    """Has a saved game grow by today's lines of buildings: a save brings back copies of those it was made with,
    older ones if the game is, and a war, which looks for today's own, no longer raises its military."""
    if growth.rule.ladders is GROWTH.ladders:
        return
    older = growth.rule != GROWTH
    growth.rule = GROWTH
    if older:
        growth._places = Growth(growth.constructions, replace(GROWTH, trades=False))._places
        growth._follow_channels()
    else:
        for place, ladder in zip(growth._places, GROWTH.ladders, strict=True):
            place.ladder = ladder
    growth._stack()
    growth._reckon_everywhere()
    if older:
        for place in growth._places:
            place.highest = float(place.chances.max())


def makers_in_order(inputs_of):
    """Growth remembers all month whether a kind stood as it was first asked, and asks for the makers of a good
    until it finds one: as sets, in an order that differs from one run to the next, and so does what comes up."""

    @year_cached
    def ordered(kind: BuildingKind, year: int) -> tuple[tuple[BuildingKind, ...], ...]:
        return tuple(
            tuple(one for one in BuildingKind if one in makers) for makers in inputs_of(kind, year)
        )

    return ordered


def rewritten(function, module, changes: dict[str, str]):
    """The function as its module would have it with some of its text changed."""
    source = textwrap.dedent(inspect.getsource(function))
    for slip, meant in changes.items():
        if source.count(slip) != 1:
            raise SystemExit(f"{function.__qualname__} no longer says {slip!r}")
        source = source.replace(slip, meant)
    found: dict[str, object] = {}
    exec(source, vars(module), found)  # noqa: S102
    return found[function.__name__]


class Forgetful(dict):
    """The planner keeps what a cell costs by its land alone, whichever cell it asked about first, and forgets its
    streams: with this it asks about each."""

    def __setitem__(self, key: object, value: object) -> None:
        pass


def mend_planner() -> None:
    planner = routes._Planner
    routes._GROUNDS = Forgetful()
    routes.shared_stations, routes.tips = shared_stations, tips
    if "shared_stations" in planner.plan.__code__.co_names:
        return
    planner.plan = rewritten(
        planner.plan,
        routes,
        {
            "seeds: list[int | None] = [*self._ways_out] if start_station else [*self._joins(self.start)]": (
                "seeds, joins = shared_stations(self)"
            ),
            "joins = [] if _is_station(constructions, self.end) else self._joins(self.end)": "pass",
        },
    )
    planner._route = rewritten(
        planner._route,
        routes,
        {
            "for piece in {pieces[0], pieces[-1]} if pieces else ():": "for piece in tips(self, pieces):",
            "turns[grid.track_exit(piece.cell, point)[0]] = way": (
                "turns.setdefault(grid.track_exit(piece.cell, point)[0], way)"
            ),
        },
    )


def shared_stations(planner: routes._Planner) -> tuple[list[int], list[int]]:
    """The points a route may start from and lead out by. A station both its ends could join is left to one of
    them, unless they come to it from opposite sides: one it starts or ends at to that end, and one beside both to
    its end where its start joins something else too, or else to its start."""
    grid, start, end = planner.constructions.tile_map.grid, planner.start, planner.end
    from_station, to_station = (
        routes._is_station(planner.constructions, cell) for cell in (start, end)
    )
    seeds = [*planner._ways_out] if from_station else planner._joins(start)
    joins = [] if to_station else planner._joins(end)
    if from_station:
        return seeds, [point for point in joins if grid.track_exit(end, point)[0] != start]
    if to_station:
        return [point for point in seeds if grid.track_exit(start, point)[0] != end], joins
    half = len(grid.track_points()) // 2
    for out in [*joins]:
        beyond, side = grid.track_exit(end, out)
        beside = next(
            (point for point in seeds if grid.track_exit(start, point)[0] == beyond), None
        )
        if beside is None or not routes._is_station(planner.constructions, beyond):
            continue
        if grid.track_exit(start, beside)[1] == (side + half) % (2 * half):
            continue
        if len(seeds) > 1:
            seeds.remove(beside)
        else:
            joins.remove(out)
    return seeds, joins


def tips(planner: routes._Planner, pieces: list[Track]) -> list[Track]:
    """The first and the last piece, the one that has its say first where both could turn one station."""
    ends_there = routes._is_station(planner.constructions, planner.end)
    return [*(pieces[-1:] + pieces[:1] if ends_there else pieces[:1] + pieces[-1:])]


def spare(
    self: StationTrade, kind: BuildingKind, need: Need, cells: npt.NDArray[np.intp]
) -> FloatArray:
    """The part of a need taken only as a bonus grows with the demand for it, as in the month's trade."""
    growth = self._growth
    extra = bonus_part(kind, need, growth.year, growth.economy.east)
    count = growth.counts[kind].ravel()[cells].astype(np.float64)
    return count * (0.0 if extra is None else extra)


def measure_all(measure):
    """What is wanted of a station raised or moved counts the passengers and mail left over from the months before."""

    def measured(self: StationTrade, station: Cell) -> None:
        measure(self, station)
        demand = self._growth.railway.station_demand(station)
        for month in demand.backlog:
            for need, amount in month.items():
                demand.capacity[need] = demand.capacity.get(need, 0.0) + amount

    return measured


def unreserved(supply):
    """A facility pays in full for what it can't take, as what is kept for the player's trains."""

    def supplied(goods: StationGoods, *how: object) -> float:
        kept, goods.reserved = goods.reserved, {}
        cost = supply(goods, *how)
        goods.reserved = kept
        return cost

    return supplied


def cost_unreserved(cost):
    def costs(self: Railway, station: Cell, facility: Facility) -> float:
        goods = self.station_goods(station)
        kept, goods.reserved = goods.reserved, {}
        found = cost(self, station, facility)
        goods.reserved = kept
        return found

    return costs


def passes_again(passes):
    """The cells a train's way crosses are looked at again once track changes, as a station may
    have been built on it."""
    seen_on: dict[str, int] = {}

    def looked_at(network, train):
        version = network.constructions.railway_version
        if seen_on.get(train.name) != version:
            seen_on[train.name] = version
            train.path_passes = None
        return passes(network, train)

    return looked_at


def gather_again(gather):
    """The player's part of what is made after a good was first handed out goes to their stations too."""

    def gathered(self: MonthOfTrade, good: Good) -> None:
        self.first_gathered.discard(good)
        gather(self, good)
        for key in [key for key in self.owned_made if key[1] == good]:
            del self.owned_made[key]

    return gathered


def begun_at_once(new_year):
    """A new era's cars make room in the stations as it begins, not only after its first month's trade."""

    def begun(self: Railway, year: int) -> None:
        new_year(self, year)
        self.year = year

    return begun


def add_passengers(self: Towns, cell: Cell, passengers: float) -> None:
    """A cell whose last building goes sends nothing: what rounding leaves of the sum keeps no town there."""
    self.sending[cell] = max(0.0, self.sending[cell] + passengers)
    if self.sending[cell] <= EPSILON:
        self.sending[cell] = 0.0
        self.town[cell] = 0
    elif passengers > 0:
        self._paint_around(cell)


def paint_around(self: Towns, cell: Cell) -> None:
    """Of towns sending as many the first one wins, whichever order their passengers were added up in."""
    around = [near for near in sorted(self._reach(cell)) if self.sending[near] > 0]
    votes: dict[int, float] = {}
    for near in around:
        if town := int(self.town[near]):
            votes[town] = votes.get(town, 0.0) + float(self.sending[near])
    town = min(votes, key=lambda each: (-round(votes[each], 6), each), default=self._next)
    self._next += not votes
    for near in around:
        self.town[near] = town
    if len(votes) > 1:
        self.town[np.isin(self.town, list(votes))] = town
