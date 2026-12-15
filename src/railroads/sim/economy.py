"""Trade: how the goods of railroads.sim.goods reach the buildings that need them each month, and
how satisfied that leaves each kind of building in each cell.

Each processor keeps a stockpile of STOCK_MONTHS of every input it uses at most for every
building, taking in what reaches it even while it waits for another input, and works from it.

Buildings hand out what they make on their own first, everywhere on the map (LOCAL_REACH): every
cell's spare goods go first to the buildings in the same cell, then to those one cell away, and so
on outwards up to LOCAL_REACH cells. Nothing is lost on the way, but a cell further away can take
less of a seller's month (shares_of): all of it from the same cell, then 13, 8, 5, 3, 2 and 1
twenty-firsts of it from one to six cells away (REACH_SHARES). Goods that go only by wire (WIRED)
reach further, each ring's share two Fibonacci numbers higher (WIRED_SHIFT): all of it up to two
cells away, then 13 down to 1 twenty-firsts out to eight (WIRED_SHARES). Buildings the same
distance from a seller share what it has by how much they still want.

Stations come after (railroads.sim.railway), those joined by track to another station: each hands
what it holds, what trains brought and its stockpile, to buildings within its delivery radius
still short of a need, the same way,
nearest first and shared by how much they still want, but taking all they want from any distance.
Both go through one distribute. Once every need has been met, the stations take the spare goods no
building took that buildings made within their collection radius into their stockpiles, while they
have room, for trains to carry away or to hand out the next month: through the same distribute,
each cell's to the nearest station first, stations as near sharing them by the room they have left;
electricity goes only by wire (WIRED), so they never take it. The player's share of what the buildings they
own make goes to the stations in reach before anything else: before it is handed out around them.

Last, the work buildings make (WORK_MADE), as much as the share of their month they worked, goes
by wire to the homes around, as faith does: no good carries it, so no station gathers it and it
earns nothing.

Nothing is made that has nowhere to go: a processor uses up only the inputs for what left it; the
rest waits in its stockpile. Needs are handed out in the order of PIPELINE, so the inputs of a
processor come before what it makes: canneries take their fruit before houses eat what is left.

A building's satisfaction is the share of what it demands that it got and of what it makes that
reached a buyer; a processor's is only the share of all it could make that reached a buyer, so one
whose stockpile holds one input but not the other is unsatisfied however full it is; that is
raised by BONUS_PER_GOOD of itself for each of its bonus goods (railroads.sim.goods) it got all
of, and that share of it for part: a house fed and warmed that also got all its beer and half its
newspapers is at 145%, one only half fed with all its beer at 65%.
Food is a must for homes: one that got none is unsatisfied whatever else it got, so homes can't
live on firewood or beer alone. A building is unsatisfied at nothing, thriving from 100% and
content between. Its satisfaction adds to the
chances of more growing in its cell, its points times its satisfaction, with no ceiling above
100%. The economy remembers each cell's satisfaction over the last QUARTER months: what is handed
out on its own to buyers who were short is worth more (worth_to), which is what the player's own
buildings are paid by (railroads.sim.ownership).
"""

import time
from collections.abc import Mapping
from itertools import pairwise

import numpy as np
import numpy.typing as npt

from railroads.sim import tiles
from railroads.sim.amounts import EPSILON, divided, ratio
from railroads.sim.clock import QUARTER, START_YEAR
from railroads.sim.constructions import PORT_KINDS, BuildingKind
from railroads.sim.events import in_eastern_bloc, rise_of
from railroads.sim.goods import (
    BONUS_PART,
    BOOST_MOST,
    GOOD_AT,
    GOODS,
    HOME_MUSTS,
    KIND_BOOST_MOST,
    LAND_BOOST_MOST,
    MAKES,
    MIRACLES,
    NEEDS,
    OWNED_BOOSTS,
    PIPELINE,
    RANK_WEIGHT_REST,
    RECIPES,
    WIRED,
    WORK_MADE,
    Good,
    Need,
)
from railroads.sim.grids import Cell, FloatArray, flat_within_any
from railroads.sim.move import Move
from railroads.sim.reach import (
    RING_PAD,
    WIRED_REACH,
    WIRED_SHARES,
    Neighbourhoods,
    reach_of,
    ring_starts,
    rings_of,
    shares_of,
)
from railroads.sim.steps import Steps, finish
from railroads.sim.stock_sources import (
    NO_SOURCES,
    STOCKED_AT,
    STOCKED_NEEDS,
    Rows,
    StockSources,
    rows_of,
)
from railroads.sim.tilemap import TileMap
from railroads.sim.tiles import handed_out
from railroads.sim.trade import (
    BONUS_PER_GOOD,
    STOCKED,
    STOCKPILES,
    CellGoods,
    HandOuts,
    OwnedShare,
    Satisfaction,
    Sent,
    StationOrder,
    Stockpiles,
    Trade,
    input_stock,
    sent_between,
    worth_to,
)
from railroads.sim.year_caches import year_cached
from railroads.sim.yearly import (
    bonus_of,
    bonus_part,
    boosts_of,
    makes_of,
    needs_of,
    swaps_of,
    takes_of,
    weights_of,
)

# About how long a month's trade works before it pauses for the next frame.
STEP_SECONDS = 0.004


# Sellers and buyers in pairs, in order of how far apart they are, and where each distance starts.
type _Pairs = tuple[npt.NDArray[np.intp], npt.NDArray[np.intp], tuple[int, ...]]
# The traded cells near enough to a station to be gathered from, as positions among the traded
# cells, and every one with every station gathering from it, by their places among those cells
# and the stations, the nearest pairs first, with how many steps apart each pair is.
type _Gathering = tuple[
    npt.NDArray[np.intp], npt.NDArray[np.intp], npt.NDArray[np.intp], FloatArray
]


def distribute(
    sellers: npt.NDArray[np.intp],
    buyers: npt.NDArray[np.intp],
    bounds: tuple[int, ...],
    supply: FloatArray,
    short: FloatArray,
    falloff: tuple[FloatArray, tuple[float, ...]] | None = None,
    used: FloatArray | None = None,
) -> tuple[npt.NDArray[np.intp], FloatArray]:
    """Hands goods from sellers to buyers, the nearest first: pairs of a seller and a buyer in
    order of how far apart they are, the pairs of each distance starting at its `bounds`
    (ring_starts). A seller shares what it has among the buyers at the same distance by how short
    they are. With a `falloff` of a month per seller and a share per distance, a buyer takes at most
    that share of the seller's month, less what `used` says already went between the pair this
    month. Takes what went out of `supply`, per seller, and out of `short`, per buyer; returns the
    pairs anything went between and how much."""
    went: list[npt.NDArray[np.intp]] = []
    amounts: list[FloatArray] = []
    # Supply and shortfalls only shrink, so a pair with nothing to give or want at the start
    # never trades: leave those out once, and every distance left with none of the rest.
    alive = np.flatnonzero((short[buyers] > EPSILON) & (supply[sellers] > EPSILON))
    if not alive.size:
        return np.zeros(0, dtype=np.intp), np.zeros(0)
    # The sellers and buyers left, numbered among themselves, so every sum runs over them alone.
    selling, seller_at = _numbered(sellers[alive], supply.size)
    buying, buyer_at = _numbered(buyers[alive], short.size)
    left, wants = supply[selling], short[buying]
    month = None if falloff is None else falloff[0][selling]
    for ring, (start, end) in enumerate(pairwise(np.searchsorted(alive, bounds).tolist())):
        if start == end:
            continue
        seller, buyer = seller_at[start:end], buyer_at[start:end]
        wanting = wants[buyer]
        live = (wanting > EPSILON) & (left[seller] > EPSILON)
        if not live.any():
            continue
        pairs, seller, buyer, wanting = (
            alive[start:end][live],
            seller[live],
            buyer[live],
            wanting[live],
        )
        share = wanting / np.bincount(seller, wanting, minlength=left.size)[seller]
        sent = left[seller] * share
        if month is not None:
            cap = month[seller] * falloff[1][ring]
            if used is not None:
                cap = np.maximum(cap - used[pairs], 0.0)
            sent = np.minimum(sent, cap)
        arriving = np.bincount(buyer, sent, minlength=wants.size)[buyer]
        sent *= np.minimum(1.0, wants[buyer] / np.maximum(arriving, 1e-12))
        left -= np.bincount(seller, sent, minlength=left.size)
        wants -= np.bincount(buyer, sent, minlength=wants.size)
        went.append(pairs)
        amounts.append(sent)
        if left.max() <= EPSILON or wants.max() <= EPSILON:
            break
    supply[selling] = left
    short[buying] = wants
    if not went:
        return np.zeros(0, dtype=np.intp), np.zeros(0)
    return np.concatenate(went), np.concatenate(amounts)


def _numbered(
    values: npt.NDArray[np.intp], size: int
) -> tuple[npt.NDArray[np.intp], npt.NDArray[np.intp]]:
    """The values, below `size`, each once in order, and where each value stands among them."""
    seen = np.zeros(size, dtype=bool)
    seen[values] = True
    found = np.flatnonzero(seen)
    number = np.empty(size, dtype=np.intp)
    number[found] = np.arange(found.size)
    return found, number[values]


class Economy:
    """Lets stations hand goods out on one map each month, on the cells with buildings that
    trade, and keeps every processor's stockpile of inputs from month to month."""

    # What buildings took this month as goods reached a station by them, by kind and need, then
    # cell: the month's trade counts it as got and hands out only the rest. None in saves from
    # before stations handed goods out at once.
    taken: dict[tuple[BuildingKind, Need], dict[int, float]] | None = None
    # Where that came from: for each need and good, how much went from each station to each cell,
    # as flat cells. None in saves from before it was kept.
    taken_from: dict[tuple[Need, Good], dict[tuple[int, int], float]] | None = None
    # Where what processors hold in stock came from.
    stock_sources: StockSources = NO_SOURCES

    def __init__(self, tile_map: TileMap) -> None:
        self.tile_map = tile_map
        self.cells = tile_map.grid.rows * tile_map.grid.cols
        self.neighbourhoods = Neighbourhoods(tile_map.grid)
        self.kinds = tuple(dict.fromkeys([*MAKES, *NEEDS, *PORT_KINDS]))
        # Each cell's satisfaction last month, which decides who is served first.
        self.levels = np.full(self.cells, Satisfaction.UNSATISFIED, dtype=np.int8)
        # The year, which decides what buildings need, and what each bonus good a building gets
        # adds to its satisfaction (railroads.sim.growth sets it).
        self.year = START_YEAR
        self.bonus_per_good = BONUS_PER_GOOD
        # Whether the map lies in the old Eastern Bloc, where some of history happens only
        # (railroads.sim.events).
        self.east = in_eastern_bloc(tile_map.bounds)
        # What the processors of each kind in each cell hold of each input.
        self.stock = Stockpiles(self.cells)
        # Each cell's satisfaction in each of the last QUARTER months, the latest last.
        self.months: list[FloatArray] = []

    def last_quarter(self) -> FloatArray:
        """Each cell's satisfaction over the last quarter, on average; full before any trade."""
        if not self.months:
            return np.ones(self.cells)
        return np.mean(self.months, axis=0)

    def trade(
        self,
        counts: Mapping[BuildingKind, npt.NDArray[np.int64]],
        stations: Mapping[Cell, StationOrder] | None = None,
        cells: npt.NDArray[np.intp] | None = None,
        owned: Mapping[BuildingKind, OwnedShare] | None = None,
        cell_goods: CellGoods | None = None,
    ) -> Trade:
        """Lets the stations hand out and gather one month of goods among the buildings counted
        in each cell, and the buildings sell what is left to each other. `cells`, the flat cells
        with any buildings, saves finding them again. `owned`, the player's part of the buildings they own, goes to
        stations first. `cell_goods` is what the kinds that trade cell by cell make and need."""
        return finish(self.trade_steps(counts, stations, cells, owned, cell_goods))

    def trade_steps(
        self,
        counts: Mapping[BuildingKind, npt.NDArray[np.int64]],
        stations: Mapping[Cell, StationOrder] | None = None,
        cells: npt.NDArray[np.intp] | None = None,
        owned: Mapping[BuildingKind, OwnedShare] | None = None,
        cell_goods: CellGoods | None = None,
    ) -> Steps[Trade]:
        """trade, pausing about every STEP_SECONDS; nothing else may change the game between."""
        return MonthOfTrade(self, counts, stations or {}, cells, owned, cell_goods).run_steps()

    def _around(
        self,
        station: Cell,
        cells: npt.NDArray[np.intp],
        radius: float,
        platforms: tuple[Cell, ...] = (),
    ) -> tuple[npt.NDArray[np.intp], FloatArray]:
        """The traded cells within `radius` steps of a station or any of its platforms, as
        positions among `cells`, nearest first, and how many steps away each is."""
        within = flat_within_any(self.tile_map.grid, (station, *platforms), int(radius))
        if not cells.size:
            return cells, np.zeros(0)
        flat = within.cells
        positions = np.searchsorted(cells, flat)
        found = (positions < cells.size) & (cells[np.minimum(positions, cells.size - 1)] == flat)
        positions, steps = positions[found], within.steps[found]
        order = np.argsort(steps, kind="stable")
        return positions[order], steps[order]

    def moved_into(self, new: Economy, move: Move) -> Economy:
        """`new`, an economy of the moved map, given what this one remembers, moved."""
        new.levels = move.flat_cells(self.levels, self.levels.dtype.type(new.levels[0]))
        new.year = self.year
        new.bonus_per_good = self.bonus_per_good
        stock = Stockpiles(new.cells)
        for key, held in self.stock.items():
            stock[key] = move.flat_cells(held)
        new.stock = stock
        new.months = [move.flat_cells(month, 1.0) for month in self.months]
        if self.taken is not None:
            new.taken = {
                key: {move.flat(cell): amount for cell, amount in taken.items()}
                for key, taken in self.taken.items()
            }
        if self.taken_from is not None:
            new.taken_from = {
                key: {(move.flat(a), move.flat(b)): amount for (a, b), amount in came.items()}
                for key, came in self.taken_from.items()
            }
        new.stock_sources = self.stock_sources.moved(move)
        return new


@year_cached
def wants_of(kind: BuildingKind, year: int) -> frozenset[Need]:
    """The needs a kind wants in a given year: what a processor takes in, is boosted by or builds
    with, and what the rest need."""
    recipe = RECIPES.get(kind)
    if recipe is None:
        return frozenset(needs_of(kind, year))
    return (
        frozenset(takes_of(kind, recipe, year))
        | frozenset(boosts_of(kind, year))
        | frozenset(bonus_of(kind, year))
    )


class MonthOfTrade:
    """One month of trade on the cells with buildings, worked out need by need in the order of
    the chain: what each building is offered, takes in, makes and gives away."""

    def __init__(
        self,
        economy: Economy,
        counts: Mapping[BuildingKind, npt.NDArray[np.int64]],
        stations: Mapping[Cell, StationOrder],
        cells: npt.NDArray[np.intp] | None = None,
        owned: Mapping[BuildingKind, OwnedShare] | None = None,
        cell_goods: CellGoods | None = None,
    ) -> None:
        self.economy = economy
        self.stations = stations
        self.owned = owned or {}
        self.first_gathered: set[Good] = set()
        flat = {k: counts[k].ravel() for k in economy.kinds if k in counts}
        if cells is None:
            built = np.zeros(economy.cells, dtype=bool)
            for n in flat.values():
                built |= n > 0
            cells = np.flatnonzero(built)
        self.cells = cells
        in_cells = ((k, n[cells]) for k, n in flat.items())
        self.count = {k: n.astype(np.float64) for k, n in in_cells if n.any()}
        # What the kinds trading cell by cell make, take and store in each traded cell.
        self.by_cell = frozenset() if cell_goods is None else cell_goods.kinds
        self.cell_makes: dict[Good, FloatArray] = {}
        self.cell_takes: dict[Need, FloatArray] = {}
        self.cell_stores: dict[Need, FloatArray] = {}
        if cell_goods is not None:
            self.cell_makes = cell_goods.over(cell_goods.makes, cells)
            self.cell_takes = cell_goods.over(cell_goods.takes, cells)
            self.cell_stores = cell_goods.over(cell_goods.stores, cells)
        self.wanted = {kind: wants_of(kind, economy.year) for kind in self.count}
        for kind in self.by_cell & set(self.count):
            self.wanted[kind] = self.wanted[kind] | set(self.cell_takes) | set(self.cell_stores)
        # The kinds wanting each need, in the order of count.
        self.wanting: dict[Need, list[BuildingKind]] = {}
        for kind in self.count:
            for need in self.wanted[kind]:
                self.wanting.setdefault(need, []).append(kind)
        self.zero = np.zeros(cells.size)
        # What each kind wants of each need it is not stocking in a month, worked out as served.
        self.monthly: dict[tuple[BuildingKind, Need], FloatArray] = {}
        self.station_pairs: _Pairs | None = None
        # What a unit handed out on its own is worth to each cell, times its price, and per good
        # how much more than its price what each cell handed out was worth in all.
        self.worth_to = worth_to(economy.last_quarter()[cells])
        self.worth_above: dict[Good, FloatArray] = {}
        # What each kind of processor holds of each input, worked out as the trade begins.
        self.stock: dict[tuple[BuildingKind, Need], FloatArray] = {}
        # What buildings offer of each good, by kind and in all, and how much of it went; and how
        # much of each kind's offer the player's own buildings made.
        self.offers: dict[tuple[BuildingKind, Good], FloatArray] = {}
        self.owned_made: dict[tuple[BuildingKind, Good], FloatArray] = {}
        self.offered = {good: self.zero.copy() for good in Good}
        self.sold = {good: self.zero.copy() for good in Good}
        # Per need, what buildings got of it from sellers nearby rather than stations.
        self.local: dict[Need, FloatArray] = {}
        # Where each traded cell stands among them, -1 for the rest, and per good the pairs of
        # sellers and buyers near enough to trade.
        self.position = np.full(economy.cells, -1, dtype=np.intp)
        self.position[cells] = np.arange(cells.size)
        self.pairs: dict[Good, tuple[*_Pairs, tuple[float, ...]]] = {}
        # Per good, what went from cell to cell, from cells into stations and from stations to
        # cells, first what their buildings took as trains brought it (HandOuts).
        self.to_cells: dict[Good, list[Sent]] = {}
        self.to_stations: dict[Good, list[Sent]] = {}
        self.from_stations: dict[Good, list[Sent]] = {}
        # What of it met needs some processors keep in stock (StockSources).
        self.into_stock: list[Rows] = []
        for (need, good), came in (economy.taken_from or {}).items():
            left, reached = np.array(list(came)).reshape(-1, 2).T
            amounts = np.array(list(came.values()))
            self._note_sent(self.from_stations, need, good, left, reached, amounts)
        self.padded: tuple[npt.NDArray[np.intp], tuple[npt.NDArray[np.intp], ...]] | None = None
        # What buildings had taken as goods reached their station when their need was served:
        # what they take after that, while the month's trade is still going, counts for the next.
        self.counted: dict[tuple[BuildingKind, Need], dict[int, float]] = {}
        for kind in dict.fromkeys([*MAKES, *self.by_cell]):
            if kind in RECIPES or kind not in self.count:
                continue
            for good, amount in self._makes(kind).items():
                self.offers[(kind, good)] = self.count[kind] * amount
                self.offered[good] += self.count[kind] * amount
                if kind in self.owned:
                    self.owned_made[(kind, good)] = (
                        self._owned_part(kind) * self.count[kind] * amount
                    )
        # Per kind of processor, what it makes from its inputs alone, and the share it has of each
        # of its boosts.
        self.uses: dict[tuple[BuildingKind, Good], dict[Need, FloatArray]] = {}
        self.received: dict[tuple[BuildingKind, Need], FloatArray] = {}
        # What each station holds of each good, brought and gathered before, and the room it has
        # left for it: a row per good (GOOD_AT) and a column per station, in order.
        self.station_cells = list(stations)
        cols = economy.tile_map.grid.cols
        self.flat_stations = np.array(
            [row * cols + col for row, col in self.station_cells], dtype=np.intp
        )
        self.brought = np.zeros((len(GOODS), len(stations)))
        self.room = np.zeros((len(GOODS), len(stations)))
        for at, order in enumerate(stations.values()):
            for good, limit in order.limit.items():
                self.room[GOOD_AT[good], at] = limit
            for good, amount in order.reserved.items():
                self.room[GOOD_AT[good], at] -= amount
            for store in (order.brought, order.stockpile):
                for good, amount in store.items():
                    self.brought[GOOD_AT[good], at] += amount
                    self.room[GOOD_AT[good], at] -= amount
        np.maximum(self.room, 0.0, out=self.room)
        self.handed: dict[Cell, dict[Good, float]] = {station: {} for station in stations}
        self.handed_for: dict[Cell, dict[tuple[Need, Good], float]] = {
            station: {} for station in stations
        }
        self.gathered: dict[Cell, dict[Good, float]] = {station: {} for station in stations}
        self.owned_brought: dict[Cell, dict[Good, float]] = {station: {} for station in stations}
        self.owned_reserved: dict[Cell, dict[Good, float]] = {station: {} for station in stations}
        # How much more of each good the trains waiting to load at each station can take on.
        self.trains_room = [dict(order.trains_room) for order in stations.values()]
        self.owned_sent: dict[tuple[BuildingKind, Good], FloatArray] = {}
        self.reach = {
            station: (
                economy._around(station, cells, order.delivery, order.platforms),
                economy._around(station, cells, order.collection, order.platforms),
            )
            for station, order in stations.items()
        }
        self.gather_pairs: _Gathering | None = None

    def run_steps(self) -> Steps[Trade]:
        yield from self.exchange_steps()
        return (yield from self._settle())

    def exchange_steps(self) -> Steps[None]:
        """The month up to what the stations gathered, changing nothing in the economy, so it can
        be run on trial."""
        yield
        economy, cells = self.economy, self.cells
        self.stock = {
            (kind, need): np.minimum(
                economy.stock[(kind, need)][cells],
                input_stock(kind, need, economy.year) * self.count[kind],
            )
            if (kind, need) in economy.stock
            else np.zeros(cells.size)
            for kind, need in STOCKPILES
            if kind in self.count
        }
        yield
        paused = time.perf_counter()
        for step in PIPELINE:
            if isinstance(step, BuildingKind):
                self._produce(step)
                continue
            self._serve(step)
            if time.perf_counter() - paused > STEP_SECONDS:
                yield
                paused = time.perf_counter()
        for good in Good:
            self._gather_owned(good)
        self._gather()
        self._serve_work()
        yield

    def _wants(self, need: Need) -> dict[BuildingKind, FloatArray]:
        """What each kind wants of a need: consumers what they use in a month, processors the
        room left in their stockpile."""
        wants = {}
        for kind in self.wanting.get(need, ()):
            n = self.count[kind]
            if (kind, need) in STOCKED:
                wants[kind] = np.maximum(
                    input_stock(kind, need, self.economy.year) * n - self.stock[(kind, need)], 0.0
                )
            else:
                wants[kind] = self.monthly[(kind, need)] = self._count_for(
                    kind, need
                ) * self._amount(kind, need)
                if kind in self.by_cell and need in self.cell_stores:
                    wants[kind] = wants[kind] + n * self.cell_stores[need]
        return wants

    def _amount(self, kind: BuildingKind, need: Need) -> float | FloatArray:
        """What one building of a kind wants of a need in a month this year, in each traded cell
        for the kinds trading cell by cell."""
        amount = needs_of(kind, self.economy.year, self.economy.east).get(need, 0.0)
        if kind in self.by_cell and need in self.cell_takes:
            return amount + self.cell_takes[need]
        return amount

    def _makes(self, kind: BuildingKind) -> Mapping[Good, float | FloatArray]:
        """What one building of a kind makes of each good in a month this year, in each traded
        cell for the kinds trading cell by cell."""
        made = makes_of(kind, self.economy.year)
        if kind not in self.by_cell:
            return made
        return {**made, **self.cell_makes}

    def _owned_of_taking(self, kind: BuildingKind) -> FloatArray:
        """The player's part of the buildings of a kind in each cell taking the boosts only their
        own take: all of them, unless the player controls more than they own."""
        share = self.owned[kind]
        if share.taking is None:
            return np.ones(self.cells.size)
        taking = share.taking[self.cells]
        return np.minimum(divided(share.owned[self.cells], taking), 1.0)

    def _owned_part(self, kind: BuildingKind) -> FloatArray:
        """The share of the buildings of a kind in each cell that are the player's, as they
        trade."""
        share = self.owned.get(kind)
        if share is None:
            return self.zero
        owned = share.owned[self.cells]
        count = self.count[kind]
        return np.minimum(divided(owned, count), 1.0)

    def _first_part(self, kind: BuildingKind) -> FloatArray:
        """The share of the buildings of a kind in each cell that stations serve before anyone
        else's: the player's part of them (_owned_part), or all of them where the player
        controls them (OwnedShare.taking)."""
        share = self.owned.get(kind)
        if share is None or share.taking is None:
            return self._owned_part(kind)
        controlled = np.minimum(divided(share.taking[self.cells], self.count[kind]), 1.0)
        return np.maximum(self._owned_part(kind), controlled)

    def _count_for(self, kind: BuildingKind, need: Need) -> FloatArray:
        """How many buildings of a kind in each cell want a need: all of them, but for a boost
        only the player's own take (OWNED_BOOSTS), only theirs or those they control, once their
        tile opens it."""
        if (kind, need) not in OWNED_BOOSTS:
            return self.count[kind]
        share = self.owned.get(kind)
        if share is None or need not in share.takes:
            return self.zero
        return (share.owned if share.taking is None else share.taking)[self.cells]

    def _taken(self, kind: BuildingKind, need: Need) -> FloatArray:
        """What buildings of a kind took of a need this month as goods reached their station."""
        taken = self.zero.copy()
        for cell, amount in ((self.economy.taken or {}).get((kind, need)) or {}).items():
            position = self.position[cell]
            if position >= 0:
                taken[position] += amount
        return taken

    def _serve(self, need: Need) -> None:
        """Lets the goods meeting a need reach the buildings wanting it, the most valuable first:
        first what buildings hand out on their own, then what trains brought to stations, within
        their delivery radius. Buildings want only what they did not take already this month;
        what processors took is in their stock already."""
        wants = self._wants(need)
        if not wants:
            return
        early = {kind: self._taken(kind, need) for kind in wants}
        for kind, taken in early.items():
            self.counted[(kind, need)] = dict((self.economy.taken or {}).get((kind, need)) or {})
            if (kind, need) not in STOCKED:
                wants[kind] = np.maximum(wants[kind] - taken, 0.0)
        demand = sum(wants.values(), start=self.zero.copy())
        musts = self._musts(need, wants)
        first = self._first_wants(wants)
        goods = handed_out(need, self.economy.year)
        received = self.zero.copy()
        local = self.zero.copy()
        mine = self.zero.copy()
        used: dict[Good, FloatArray] = {}
        targets = (
            [(demand, wants)] if musts is None else [(self._sum(musts), musts), (demand, wants)]
        )
        for target, part in targets:
            mine_target = self._sum({kind: part[kind] * share for kind, share in first.items()})
            before = received.copy()
            for good in goods:
                used[good] = self._sell_nearby(need, good, target, received, used.get(good))
            local += received - before
            mine += self._shared(received - before, mine_target - mine, target - before)
            if first:
                before = received.copy()
                for good in goods:
                    self._hand_out(need, good, received + mine_target - mine, received)
                mine += received - before
            before = received.copy()
            for good in goods:
                self._hand_out(need, good, target, received)
            mine += self._shared(received - before, mine_target - mine, target - before)
        self.local[need] = local
        mine_want = self._sum({kind: wants[kind] * share for kind, share in first.items()})
        mine_met = ratio(mine, mine_want)
        rest_met = ratio(received - mine, demand - mine_want)
        for kind, want in wants.items():
            share = first.get(kind)
            got = (
                rest_met * want
                if share is None
                else (mine_met * want * share + rest_met * want * (1.0 - share))
            )
            key = (kind, need)
            in_all = got + early[kind]
            self.received[key] = self.received.get(key, self.zero) + in_all
            if key in STOCKED:
                self.stock[key] = self.stock[key] + got
            else:
                self._boost_from_land(kind, need, in_all)

    def _serve_work(self) -> None:
        """Lets the work the buildings make (WORK_MADE), by how much each worked this month
        (_worked), reach the homes wanting it by wire, as faith does: the nearest first, up to
        WIRED_REACH cells away, each taking at most its WIRED_SHARES of a maker's month, and what
        they must have before the part they take only as a bonus. No station gathers it."""
        wants = self._wants(Need.WORK)
        if not wants:
            return
        made = self.zero.copy()
        for kind, worked in self._worked().items():
            made += self.count[kind] * WORK_MADE[kind] * worked
        demand = self._sum(wants)
        musts = self._musts(Need.WORK, wants)
        received = self.zero.copy()
        if (made > EPSILON).any():
            sellers, buyers, bounds, shares = self._ring_pairs(made > 0, WIRED_REACH, WIRED_SHARES)
            spare = made.copy()
            used = np.zeros(sellers.size)
            for target in [demand] if musts is None else [self._sum(musts), demand]:
                left = target - received
                went, sent = distribute(sellers, buyers, bounds, spare, left, (made, shares), used)
                used[went] += sent
                received[:] = target - left
        met = ratio(received, demand)
        for kind, want in wants.items():
            self.received[(kind, Need.WORK)] = met * want
        self.local[Need.WORK] = received

    def _worked(self) -> dict[BuildingKind, FloatArray]:
        """How much of its month each kind of building making work worked in each cell: the share
        of all it could make that went, to buildings or stations, as its satisfaction counts it;
        all of it for one that makes no goods."""
        gave: dict[BuildingKind, FloatArray] = {}
        could: dict[BuildingKind, FloatArray] = {}
        for (kind, good), offer in self.offers.items():
            if kind not in WORK_MADE:
                continue
            given = offer * self._went(good)
            recipe = RECIPES.get(kind)
            if recipe is not None and recipe.other is not None and good == recipe.other.makes:
                gave[kind] = gave.get(kind, self.zero) + given * recipe.most / recipe.other.most
                continue
            gave[kind] = gave.get(kind, self.zero) + given
            most = self.count[kind] * self._makes(kind).get(good, 0.0)
            could[kind] = could.get(kind, self.zero) + most
        return {
            kind: np.where(
                could.get(kind, self.zero) > 0,
                np.minimum(ratio(gave.get(kind, self.zero), could.get(kind, self.zero)), 1.0),
                1.0,
            )
            for kind in WORK_MADE
            if kind in self.count
        }

    def _sum(self, amounts: Mapping[BuildingKind, FloatArray]) -> FloatArray:
        return sum(amounts.values(), start=self.zero.copy())

    @staticmethod
    def _shared(given: FloatArray, mine: FloatArray, short: FloatArray) -> FloatArray:
        """The part of what reached each cell that went to the player's own buildings there,
        shared by how short everyone still was."""
        return given * ratio(np.maximum(mine, 0.0), short)

    def _musts(
        self, need: Need, wants: dict[BuildingKind, FloatArray]
    ) -> dict[BuildingKind, FloatArray] | None:
        """What the buildings of each kind wanting a need must get of it in each cell, without
        the part some take only as a bonus (BONUS_PART), which is handed out after everyone has
        had the rest; None where no one wants any of it as a bonus."""
        if not any((kind, need) in BONUS_PART for kind in wants):
            return None
        musts: dict[BuildingKind, FloatArray] = {}
        for kind, want in wants.items():
            extra = bonus_part(kind, need, self.economy.year, self.economy.east)
            spare = 0.0 if extra is None else self._count_for(kind, need) * extra
            musts[kind] = np.maximum(want - spare, 0.0)
        return musts

    def _first_wants(self, wants: dict[BuildingKind, FloatArray]) -> dict[BuildingKind, FloatArray]:
        """The share of each kind's buildings wanting a need in each cell that stations hand
        their goods to before anyone else's: the player's own (_first_part)."""
        return {kind: self._first_part(kind) for kind in wants if kind in self.owned}

    def _hand_out(self, need: Need, good: Good, demand: FloatArray, received: FloatArray) -> None:
        """Lets every station hand out what trains brought of a good to the buildings within its
        delivery radius still short of it, the nearest first."""
        if not self.stations:
            return
        row = GOOD_AT[good]
        brought = self.brought[row]
        if not (brought > EPSILON).any():
            return
        sellers, buyers, bounds = self._station_pairs()
        left = brought.copy()
        short = demand - received
        went, sent = distribute(sellers, buyers, bounds, left, short)
        left_from, reached = self.flat_stations[sellers[went]], self.cells[buyers[went]]
        self._note_sent(self.from_stations, need, good, left_from, reached, sent)
        received[:] = demand - short
        gave = brought - left
        self.brought[row] = left
        for at in np.flatnonzero(gave > 0).tolist():
            station, given = self.station_cells[at], float(gave[at])
            self.handed[station][good] = self.handed[station].get(good, 0.0) + given
            handed_for = self.handed_for[station]
            handed_for[(need, good)] = handed_for.get((need, good), 0.0) + given

    def _note_sent(
        self,
        by_good: dict[Good, list[Sent]],
        need: Need,
        good: Good,
        left: npt.NDArray[np.integer],
        reached: npt.NDArray[np.integer],
        amounts: FloatArray,
    ) -> None:
        """Keeps where a good went to meet a need, and where what of it goes into stock came
        from."""
        sent = sent_between(left, reached, amounts)
        by_good.setdefault(good, []).append(sent)
        if need in STOCKED_AT:
            self.into_stock.append(rows_of(need, good, sent))

    def _station_pairs(self) -> _Pairs:
        """Every station, by its place among the stations, with every traded cell within its
        delivery radius, as positions among the traded cells, the nearest pairs first, and where
        the pairs of each distance start (ring_starts)."""
        if self.station_pairs is None:
            near = [self.reach[station][0] for station in self.stations]
            sellers = np.repeat(np.arange(len(near)), [cells.size for cells, _ in near])
            buyers = np.concatenate([cells for cells, _ in near] or [np.zeros(0, np.intp)])
            away = np.concatenate([steps for _, steps in near] or [np.zeros(0)])
            order = np.argsort(away, kind="stable")
            self.station_pairs = (sellers[order], buyers[order], ring_starts(away[order]))
        return self.station_pairs

    def _taken_since_served(self) -> dict[tuple[BuildingKind, Need], dict[int, float]]:
        """What buildings took as goods reached their station after their need was served this
        month, which the next month counts as taken."""
        later: dict[tuple[BuildingKind, Need], dict[int, float]] = {}
        for key, taken in (self.economy.taken or {}).items():
            counted = self.counted.get(key, {})
            left = {
                cell: amount - counted.get(cell, 0.0)
                for cell, amount in taken.items()
                if amount - counted.get(cell, 0.0) > EPSILON
            }
            if left:
                later[key] = left
        return later

    def _boost_from_land(self, kind: BuildingKind, need: Need, got: FloatArray) -> None:
        """Lets what a kind making goods from the land got of one of its boosts make it make more
        of each of its goods, before any of them is sold: up to its own KIND_BOOST_MOST or
        LAND_BOOST_MOST more, or its part of BOOST_MOST shared with the other boosts; a boost only
        the player's own take makes only those make up to its OWNED_BOOSTS more, for the
        player."""
        boosts = boosts_of(kind, self.economy.year)
        if need not in boosts:
            return
        taking = self._count_for(kind, need)
        wanted = taking * boosts[need]
        share = np.minimum(ratio(got, wanted), 1.0)
        shared = [
            boost
            for boost in boosts
            if boost not in LAND_BOOST_MOST
            and (kind, boost) not in KIND_BOOST_MOST
            and (kind, boost) not in OWNED_BOOSTS
        ]
        most = OWNED_BOOSTS.get(
            (kind, need),
            KIND_BOOST_MOST.get(
                (kind, need), LAND_BOOST_MOST.get(need, BOOST_MOST / max(len(shared), 1))
            ),
        )
        owned_only = (kind, need) in OWNED_BOOSTS
        for good, amount in self._makes(kind).items():
            more = taking * amount * most * share
            self.offers[(kind, good)] = self.offers[(kind, good)] + more
            self.offered[good] = self.offered[good] + more
            if kind in self.owned:
                mine = more * (
                    self._owned_of_taking(kind) if owned_only else self._owned_part(kind)
                )
                self.owned_made[(kind, good)] = self.owned_made.get((kind, good), self.zero) + mine

    def _sell_nearby(
        self,
        need: Need,
        good: Good,
        demand: FloatArray,
        received: FloatArray,
        used: FloatArray | None = None,
    ) -> FloatArray | None:
        """Lets the cells with spare goods hand them out to the buildings still short of them, the
        nearest first, each cell taking from a seller at most its shares_of of the seller's
        month, less what `used` says it took already this month; returns that, per pair, with
        what went now."""
        self._gather_owned(good)
        spare = np.maximum(self.offered[good] - self.sold[good], 0.0)
        left = demand - received
        if not (spare > EPSILON).any() or not (left > EPSILON).any():
            return used
        sellers, buyers, bounds, falloff = self._pairs(good)
        remaining = spare.copy()
        went, sent = distribute(
            sellers, buyers, bounds, remaining, left, (self.offered[good], falloff), used
        )
        used = np.zeros(sellers.size) if used is None else used
        used[went] += sent
        left_from, reached = self.cells[sellers[went]], self.cells[buyers[went]]
        self._note_sent(self.to_cells, need, good, left_from, reached, sent)
        above = np.bincount(
            sellers[went], sent * (self.worth_to[buyers[went]] - 1.0), minlength=self.cells.size
        )
        self.worth_above[good] = self.worth_above.get(good, self.zero) + above
        self.sold[good] += spare - remaining
        received[:] = demand - left
        return used

    def _gather_owned(self, good: Good) -> None:
        """Brings the player's share of what the buildings they own made of a good into the
        stations around, while they have room, before any of it is handed out around them: as
        if a train had brought it, so the stations hand it out and it pays like a delivery."""
        if good in self.first_gathered or good in WIRED:
            return
        self.first_gathered.add(good)
        if not self.owned_made:
            return
        for reserved in (True, False):
            left = self.zero.copy()
            parts: dict[BuildingKind, FloatArray] = {}
            for (kind, made), mine in self.owned_made.items():
                if made != good:
                    continue
                share = self.owned[kind]
                where = share.reserved[self.cells] if share.reserved is not None else False
                part = mine * share.share * (where if reserved else ~np.asarray(where))
                parts[kind] = parts.get(kind, self.zero) + part
                left += part
            if not left.any():
                continue
            offered = left.copy()
            near = self._gather_pairs()[0]
            spare = left[near][None]
            taken = self._take_in([good], spare)
            left[near] = spare[0]
            self.sold[good] += offered - left
            for at in np.flatnonzero(taken[0] > 0).tolist():
                self._keep_owned(at, good, float(taken[0, at]), reserved)
            sent = divided(offered - left, offered)
            for kind, part in parts.items():
                key = (kind, good)
                self.owned_sent[key] = self.owned_sent.get(key, self.zero) + part * sent

    def _keep_owned(self, at: int, good: Good, amount: float, reserved: bool) -> None:
        """Puts what a station took of the player's goods into it: all of it kept for their
        trains where their buildings reserve it, and as much as the trains waiting there to load
        can take on otherwise; the rest to hand out as if a train had brought it."""
        station = self.station_cells[at]
        room = self.trains_room[at]
        kept = amount if reserved else min(amount, room.get(good, 0.0))
        if kept > 0:
            room[good] = max(0.0, room.get(good, 0.0) - kept)
            owned = self.owned_reserved[station]
            owned[good] = owned.get(good, 0.0) + kept
        if amount > kept:
            self.brought[GOOD_AT[good], at] += amount - kept
            owned = self.owned_brought[station]
            owned[good] = owned.get(good, 0.0) + amount - kept

    def _pairs(self, good: Good) -> tuple[*_Pairs, tuple[float, ...]]:
        """Every cell making a good with every traded cell up to its reach_of cells from it
        (_ring_pairs), worked out once a month."""
        known = self.pairs.get(good)
        if known is None:
            known = self._ring_pairs(self.offered[good] > 0, reach_of(good), shares_of(good))
            self.pairs[good] = known
        return known

    def _ring_pairs(
        self, selling: npt.NDArray[np.bool_], reach: int, falloff: tuple[float, ...]
    ) -> tuple[*_Pairs, tuple[float, ...]]:
        """Every traded cell `selling` with every traded cell up to `reach` cells from it, as
        positions among the traded cells, the nearest pairs first, where the pairs of each
        distance start (ring_starts) and the share of the seller's month each buyer can take,
        by the `falloff`."""
        grid = self.economy.tile_map.grid
        rings = rings_of(grid)
        sellers = np.flatnonzero(selling)
        padded, offsets = self._padded()
        rows, cols = np.divmod(self.cells[sellers], grid.cols)
        at = (rows + RING_PAD) * (grid.cols + 2 * RING_PAD) + cols + RING_PAD
        steps = int(np.searchsorted(rings.away, reach, side="right"))
        reached = at + np.where(rows % 2 == 1, offsets[1][:steps, None], offsets[0][:steps, None])
        buyers = padded[reached]
        step, seller = np.nonzero(buyers >= 0)
        away = rings.away[step]
        bounds = ring_starts(away)
        shares = tuple(falloff[int(away[start])] for start in bounds[:-1])
        return sellers[seller], buyers[step, seller], bounds, shares

    def _padded(self) -> tuple[npt.NDArray[np.intp], tuple[npt.NDArray[np.intp], ...]]:
        """Where each traded cell stands among them on the map with RING_PAD cells of -1 around it,
        as flat indices, and the flat steps on it to every cell up to RING_PAD cells away from
        a cell on an even and an odd row, nearest first."""
        if self.padded is None:
            grid = self.economy.tile_map.grid
            rings = rings_of(grid)
            width = grid.cols + 2 * RING_PAD
            padded = np.full((grid.rows + 2 * RING_PAD, width), -1, dtype=np.intp)
            padded[RING_PAD:-RING_PAD, RING_PAD:-RING_PAD] = self.position.reshape(grid.shape)
            offsets = tuple(rings.rows[odd] * width + rings.cols[odd] for odd in (0, 1))
            self.padded = (padded.ravel(), offsets)
        return self.padded

    def _gather_pairs(self) -> _Gathering:
        """The cells the stations gather from and the pairs of them and the stations (_Gathering),
        worked out once a month."""
        if self.gather_pairs is None:
            far = [self.reach[station][1] for station in self.stations]
            cells = np.concatenate([cells for cells, _ in far] or [np.zeros(0, np.intp)])
            near, sellers = np.unique(cells, return_inverse=True)
            buyers = np.repeat(np.arange(len(far)), [cells.size for cells, _ in far])
            away = np.concatenate([steps for _, steps in far] or [np.zeros(0)])
            order = np.argsort(away, kind="stable")
            self.gather_pairs = (near, sellers[order], buyers[order], away[order])
        return self.gather_pairs

    def _take_in(self, goods: list[Good], spare: FloatArray) -> FloatArray:
        """Lets the stations take the spare units of goods, a row of `spare` per good over the
        cells they gather from (_Gathering), into their stockpiles while they have room: each
        cell's to the nearest station first, stations as near sharing them by the room they have
        left. Takes what went out of `spare`; returns how much each station took of each good, a
        row per good. The goods never meet, so one distribute serves them all."""
        rows = [GOOD_AT[good] for good in goods]
        room = self.room[rows]
        _, sellers, buyers, away = self._gather_pairs()
        pair, row = np.nonzero(spare[:, sellers].T > EPSILON)
        if not row.size:
            return np.zeros_like(room)
        flat = spare.reshape(-1)
        cells, seller = np.unique(row * spare.shape[1] + sellers[pair], return_inverse=True)
        left = flat[cells]
        short = room.reshape(-1).copy()
        buyer = row * room.shape[1] + buyers[pair]
        went, sent = distribute(seller, buyer, ring_starts(away[pair]), left, short)
        good_rows, near_at = np.divmod(cells[seller[went]], spare.shape[1])
        station_at = buyer[went] % room.shape[1]
        near = self._gather_pairs()[0]
        for good_row in np.unique(good_rows).tolist():
            here = good_rows == good_row
            self.to_stations.setdefault(goods[good_row], []).append(
                sent_between(
                    self.cells[near[near_at[here]]],
                    self.flat_stations[station_at[here]],
                    sent[here],
                )
            )
        flat[cells] = left
        self.room[rows] = short.reshape(room.shape)
        return room - self.room[rows]

    def _gather(self) -> None:
        """Lets the stations take the spare units of every good no building took into their
        stockpiles, for trains."""
        near = self._gather_pairs()[0]
        if not near.size:
            return
        goods = [good for good in Good if good not in WIRED and self.offered[good].any()]
        if not goods:
            return
        offered = np.stack([self.offered[good][near] for good in goods])
        spare = np.maximum(offered - np.stack([self.sold[good][near] for good in goods]), 0.0)
        left = spare.copy()
        taken = self._take_in(goods, left)
        for row in np.flatnonzero((left != spare).any(axis=1)).tolist():
            self.sold[goods[row]][near] += spare[row] - left[row]
        for good_at, station_at in zip(*np.nonzero(taken > 0), strict=True):
            gathered = self.gathered[self.station_cells[station_at]]
            good = goods[good_at]
            gathered[good] = gathered.get(good, 0.0) + float(taken[good_at, station_at])

    def _produce(self, kind: BuildingKind) -> None:
        """Offers what a kind of processor could make from its stockpile: what its inputs allow,
        the inputs standing in for others first as they make the most, within the room its
        boosts that let it take in more give it (takes_more), and up to the recipe's boost_most
        more by the share it has of its other boosts; and what that leaves over (also). Its other
        recipe, if it has one, goes first and takes its share of the month. Keeps how much of each
        input each thing it makes takes. Its supply tile lets it make more from the same
        inputs, and the demand tiles of its inputs make it take more of them for as much
        (railroads.sim.tiles)."""
        if kind not in self.count:
            return
        recipe = RECIPES[kind]
        year = self.economy.year
        made = tiles.of_year(year).make_factor(recipe.makes)
        inputs = {
            need: per_unit * rise_of(kind, need, year) / made
            for need, per_unit in recipe.inputs(year).items()
        }
        per_boost = {
            need: amount * rise_of(kind, need, year) / made
            for need, amount in recipe.boosts.items()
        }
        boosts = boosts_of(kind, year)
        base = self.count[kind] * recipe.most * made
        roomy = {
            need: np.minimum(
                self.stock[(kind, need)] / np.where(base > 0, base * per_boost[need], 1.0),
                1.0,
            )
            * (base > 0)
            for need in boosts
            if need in recipe.takes_more
        }
        room = base * (
            1.0 + sum((recipe.takes_more[need] * share for need, share in roomy.items()), 0.0)
        )
        other = recipe.other
        if other is not None:
            other_made = tiles.of_year(year).make_factor(other.makes)
            other_inputs = {
                need: per_unit * rise_of(kind, need, year) / other_made
                for need, per_unit in other.inputs(year).items()
            }
            other_most = self.count[kind] * other.most * other_made
            other_can = other_most.copy()
            for need, per_unit in other_inputs.items():
                other_can = np.minimum(other_can, self.stock[(kind, need)] / per_unit)
            self.uses[(kind, other.makes)] = {
                need: other_can * per_unit for need, per_unit in other_inputs.items()
            }
            self._offer(kind, other.makes, other_can)
            left_of_month = 1.0 - divided(other_can, other_most)
            base = base * left_of_month
            room = room * left_of_month
        extra = room - base
        left = {need: self.stock[(kind, need)].copy() for need in inputs}
        uses = {need: self.zero.copy() for need in takes_of(kind, recipe, year)}
        can = self.zero.copy()
        for swap, (swapped, times) in swaps_of(kind, recipe, year).items():
            made = room.copy()
            for need, per_unit in inputs.items():
                held = self.stock[(kind, swap)] if need == swapped else left[need]
                made = np.minimum(made, held / (per_unit / times))
            for need, per_unit in inputs.items():
                taken = made * per_unit / times
                uses[swap if need == swapped else need] += taken
                if need != swapped:
                    left[need] -= taken
            can += made
            room = room - made
        plain = room
        for need, per_unit in inputs.items():
            plain = np.minimum(plain, left[need] / per_unit)
        for need, per_unit in inputs.items():
            uses[need] += plain * per_unit
        can += plain
        if roomy:
            used = np.clip(divided(can - base, extra), 0.0, 1.0)
            for need, share in roomy.items():
                uses[need] = base * share * per_boost[need] * used
        boosts = {need: amount for need, amount in boosts.items() if need not in roomy}
        if boosts:
            shares = {
                need: np.minimum(
                    self.stock[(kind, need)] / np.where(can > 0, can * per_boost[need], 1.0),
                    1.0,
                )
                * (can > 0)
                for need in boosts
            }
            for need, share in shares.items():
                uses[need] = can * share * per_boost[need]
            can = can * (1.0 + recipe.boost_most * sum(shares.values()) / len(shares))
        self.uses[(kind, recipe.makes)] = uses
        for good, made in ((recipe.makes, can), *((g, can * a) for g, a in recipe.also.items())):
            self._offer(kind, good, made)

    def _offer(self, kind: BuildingKind, good: Good, made: FloatArray) -> None:
        """Puts what a kind of processor made of a good on offer."""
        self.offers[(kind, good)] = made
        self.offered[good] += made
        if kind in self.owned:
            self.owned_made[(kind, good)] = made * self._owned_part(kind)

    def _went(self, good: Good) -> FloatArray:
        """The share of all of a good on offer that went, to buildings or stations, in each
        cell."""
        offered = self.offered[good]
        went = np.divide(self.sold[good], offered, out=np.zeros(offered.size), where=offered > 0)
        return np.minimum(went, 1.0, out=went)

    def _settle(self) -> Steps[Trade]:
        """Counts what every building got and gave, uses up the inputs of what the processors
        made, and keeps their stockpiles for next month, pausing between."""
        got = {k: self.zero.copy() for k in self.count}
        needed = {k: self.zero.copy() for k in self.count}
        gave = {k: self.zero.copy() for k in self.count}
        could_make = {k: self.zero.copy() for k in self.count}
        bonus: dict[BuildingKind, FloatArray] = {}
        weighed: dict[BuildingKind, tuple[FloatArray, FloatArray]] = {}
        goods_got = {}
        for (kind, need), received in self.received.items():
            wanted = self.monthly.get((kind, need))
            if wanted is None:
                wanted = self._count_for(kind, need) * self._amount(kind, need)
            stored = self.zero
            if kind in self.by_cell and need in self.cell_stores:
                stored = self.count[kind] * self.cell_stores[need]
            goods_got[(kind, need)] = (received, wanted + stored)
            if need in bonus_of(kind, self.economy.year):
                part = divided(np.minimum(received, wanted), wanted)
                bonus[kind] = bonus.get(kind, self.zero) + part
                continue
            if kind in RECIPES or need in boosts_of(kind, self.economy.year):
                continue
            extra = bonus_part(kind, need, self.economy.year, self.economy.east)
            if extra is not None:
                spare = self._count_for(kind, need) * extra
                wanted = wanted - spare
                over = np.clip(received - wanted, 0.0, spare)
                part = divided(over, spare)
                bonus[kind] = bonus.get(kind, self.zero) + part
            needed[kind] += wanted
            weight = weights_of(kind, self.economy.year, self.economy.east).get(
                need, RANK_WEIGHT_REST
            )
            score, weights = weighed.get(kind, (self.zero, self.zero))
            weighed[kind] = (
                score + weight * divided(np.minimum(received, wanted), wanted),
                weights + weight * (wanted > 0),
            )
        yield
        for kind, (score, weights) in weighed.items():
            got[kind] = needed[kind] * divided(score, weights)
        for kind in HOME_MUSTS:
            if kind not in self.count or Need.FOOD not in NEEDS.get(kind, {}):
                continue
            food = self.received.get((kind, Need.FOOD), self.zero)
            hungry = (self.count[kind] > 0) & (food <= 0)
            got[kind] = np.where(hungry, 0.0, got[kind])
            if kind in bonus:
                bonus[kind] = np.where(hungry, 0.0, bonus[kind])
        goods_gave = {}
        goods_left = {}
        shares: dict[Good, FloatArray] = {}
        for (kind, good), offer in self.offers.items():
            if good not in shares:
                shares[good] = self._went(good)
            sent = given = offer * shares[good]
            most = self.count[kind] * self._makes(kind).get(good, 0.0)
            goods_gave[(kind, good)] = (given, most)
            goods_left[(kind, good)] = np.maximum(offer - given, 0.0)
            recipe = RECIPES.get(kind)
            if recipe is not None and recipe.other is not None and good == recipe.other.makes:
                gave[kind] += given * recipe.most / recipe.other.most
            else:
                gave[kind] += given
                could_make[kind] += most
            if (kind, good) in self.uses:
                went = ratio(sent, offer)
                for need, amount in self.uses[(kind, good)].items():
                    key = (kind, need)
                    self.stock[key] = np.maximum(self.stock[key] - went * amount, 0.0)
        for kind in MIRACLES & self.count.keys():
            got[kind] = needed[kind].copy()
            gave[kind] = could_make[kind].copy()
            bonus.pop(kind, None)
        yield
        stockpiles = self.economy.stock
        left_over = np.zeros((len(STOCKED_NEEDS), self.cells.size))
        for key in STOCKPILES:
            held = self.stock.get(key)
            if held is None or not held.any():
                stockpiles.pop(key, None)
                continue
            stock = stockpiles[key]
            stock[:] = 0.0
            stock[self.cells] = held
            left_over[STOCKED_AT[key[1]]] += held
        in_stock = self.economy.stock_sources
        self.economy.stock_sources = in_stock.after_month(self.into_stock, left_over, self.position)
        self.economy.taken = self._taken_since_served()
        self.economy.taken_from = {}
        trade = Trade(
            self.cells,
            got,
            needed,
            gave,
            could_make,
            self.handed,
            self.gathered,
            goods_got,
            goods_gave,
            self.handed_for,
            bonus,
            self.economy.bonus_per_good,
            self.local,
            {
                good: 1.0 + divided(above, self.sold[good])
                for good, above in self.worth_above.items()
            },
            self.owned_brought,
            self.owned_sent,
            goods_left,
            self.owned_reserved,
            HandOuts.joined(self.to_cells, self.to_stations, self.from_stations, in_stock),
        )
        self.economy.levels[:] = Satisfaction.UNSATISFIED
        self.economy.levels[self.cells] = trade.levels()
        month = np.ones(self.economy.cells)
        month[self.cells] = trade.share(tuple(needed))
        self.economy.months = [*self.economy.months[1 - QUARTER :], month]
        return trade
