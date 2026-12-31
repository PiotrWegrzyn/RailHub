"""Where growth meets the player's stations (railroads.sim.growth keeps one StationTrade): what
each station offers the month's trade, settling what it handed out, gathered and was paid for,
the passengers and mail the buildings around it send.

A station sends a piece of mail for every MAIL_PER_PASSENGERS passengers.
"""

from collections.abc import Callable, Mapping
from copy import copy
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import numpy as np
import numpy.typing as npt

from railroads.sim.amounts import EPSILON, divided, ratio
from railroads.sim.constructions import PORT_KINDS, BuildingKind
from railroads.sim.demand import capacity_of
from railroads.sim.economy import MonthOfTrade, distribute, wants_of
from railroads.sim.events import travel_factor
from railroads.sim.facilities import USES as FACILITY_USES
from railroads.sim.goods import (
    FITS,
    HOMES,
    NEEDS,
    PIPELINE,
    RECIPES,
    TRAVELLERS,
    WIRED,
    Good,
    Need,
)
from railroads.sim.grids import Cell, FloatArray, Within, flat_within_any
from railroads.sim.ladders import PASSENGERS_PER_POINT
from railroads.sim.points import Points
from railroads.sim.reach import ring_starts
from railroads.sim.station_goods import StationGoods, add
from railroads.sim.steps import Steps, finish
from railroads.sim.tiles import dropped
from railroads.sim.trade import (
    COLLECTION_RADIUS,
    DELIVERY_RADIUS,
    STOCKED,
    StationOrder,
    Stockpiles,
    Trade,
    input_stock,
    stores_together,
)
from railroads.sim.yearly import bonus_part, makes_of, needs_of

if TYPE_CHECKING:
    from railroads.sim.growth import Growth
    from railroads.sim.railway import Railway

MAIL_PER_PASSENGERS = 2
# How far round the place of a station not built yet a month of trade is run on trial, in cells
# (StationTrade.first_month_steps): further off, hardly anything reaches what the station gathers, even
# through works that pass it on.
TRIAL_RADIUS = 14
# How much less than in its first month a station may go on gathering of a good without its preview
# telling of it.
LASTING = 0.25
# How far from a building the town it stands in is looked for.
TOWN_NEAR = 2
# How many stations settling a month's trade counts in a step.
STATIONS_STEP = 12
# The needs each good meets, in the order a month's trade hands them out.
# Needs met only by goods that go by wire (WIRED), which no train brings to a station, and work,
# which goes only by wire too.
BY_WIRE = frozenset(
    {Need.WORK, *(need for need, goods in FITS.items() if goods and set(goods) <= WIRED)}
)
MEETS: dict[Good, tuple[Need, ...]] = {
    good: tuple(step for step in PIPELINE if isinstance(step, Need) and good in FITS[step])
    for good in Good
}


# Where each kind stands in NEEDS, the order their needs are added up in (StationTrade._needs_in).
_NEEDS_ORDER = {kind: index for index, kind in enumerate(NEEDS)}

# The last trade asked about, where each need stands among its rows, and what buildings got of each
# need from the goods handed out on their own, a row per need: kept off StationTrade, which is saved.
_LOCAL: list[tuple[Trade, dict[Need, int], FloatArray]] = []


def _local_of(trade: Trade) -> tuple[dict[Need, int], FloatArray]:
    """What buildings got of each need from the goods handed out on their own in a trade, a row
    per need, and where each need's row is."""
    if not _LOCAL or _LOCAL[0][0] is not trade:
        rows = {need: row for row, need in enumerate(trade.local)}
        _LOCAL[:] = [(trade, rows, np.stack(list(trade.local.values())))]
    _, rows, local = _LOCAL[0]
    return rows, local


class StationTrade:
    def __init__(self, growth: Growth) -> None:
        self._growth = growth
        # The cells the player's stations hand goods out to.
        self.in_reach: set[Cell] = set()

    def orders(self) -> dict[Cell, StationOrder]:
        railway = self._growth.railway
        if railway is None:
            return {}
        return {station: self._order(railway, station) for station in sorted(railway.connected())}

    def _order(self, railway: Railway, station: Cell) -> StationOrder:
        """What a station brings to a month's trade."""
        goods = railway.station_goods(station)
        delivery, collection = railway.reach(station)
        return StationOrder(
            dict(goods.brought),
            {good: goods.limit(good) for good in Good},
            delivery,
            collection,
            {g: a for g, a in goods.stockpile.items() if g not in TRAVELLERS},
            tuple(self._growth.constructions.platforms(station)),
            dict(goods.reserved),
            railway.trains_room(station),
        )

    def first_month_steps(
        self, cell: Cell, stocked: bool = True
    ) -> Steps[tuple[dict[Good, float], dict[Need, float]]]:
        """What a first-level station built in a cell now and joined to another would gather as
        its first month ends, and what the buildings around would then want of it: the month's
        trade run on trial over the cells TRIAL_RADIUS round it, the stations standing there
        taking their part, with nothing it does kept. Unless `stocked`, the works hold nothing in
        stock and make only what comes to them that month allows, as once they used up what they
        had gathered. In steps, as it takes longer than a frame in the browser."""
        growth, railway = self._growth, self._growth.railway
        economy = growth.economy
        if not stocked:
            economy = copy(economy)
            economy.stock = Stockpiles(economy.cells)
        around = flat_within_any(growth.grid, (cell,), TRIAL_RADIUS).cells
        built = growth.constructions_in(around)
        goods = StationGoods()
        goods.generation = 1 if railway is None else railway.wagon_era()
        orders = {}
        if railway is not None:
            near = {divmod(int(at), growth.grid.cols) for at in around}
            orders = {
                station: self._order(railway, station)
                for station in sorted(railway.connected())
                if station in near
            }
        orders[cell] = StationOrder({}, {good: goods.limit(good) for good in Good})
        month = MonthOfTrade(
            economy,
            growth.counts,
            orders,
            built,
            growth.owners.first_for_stations(),
            growth.ports.cell_goods(),
        )
        yield from month.exchange_steps()
        gathered = stores_together(
            month.gathered[cell],
            stores_together(month.owned_brought[cell], month.owned_reserved[cell]),
        )
        ring = flat_within_any(growth.grid, (cell,), DELIVERY_RADIUS).cells
        counts = {kind: int(count.ravel()[ring].sum()) for kind, count in growth.counts.items()}
        at = np.flatnonzero(np.isin(built, ring))
        wanted = {
            need: max(0.0, amount - float(month.local[need][at].sum()))
            if need in month.local
            else amount
            for need, amount in self._needs_in(counts, lambda: ring).items()
        }
        return gathered, wanted

    def settle(self, trade: Trade) -> None:
        finish(self.settle_steps(trade))

    def settle_steps(self, trade: Trade) -> Steps[None]:
        """settle in a few steps, which a caller can spread over frames; nothing else may change
        the game between them."""
        railway = self._growth.railway
        if railway is None:
            return
        for station, owned in trade.owned_brought.items():
            goods = railway.station_goods(station)
            for good, amount in owned.items():
                goods.bring(good, {station: amount})
        for station, owned in trade.owned_reserved.items():
            goods = railway.station_goods(station)
            for good, amount in owned.items():
                goods.reserve(good, amount)
        for station, handed in trade.handed.items():
            goods = railway.station_goods(station)
            for good, amount in handed.items():
                from_trains = min(amount, goods.brought.get(good, 0.0))
                goods.release(good, from_trains)
                if amount > from_trains:
                    goods.stockpile[good] = max(
                        0.0, goods.stockpile.get(good, 0.0) - (amount - from_trains)
                    )
        for station, gathered in trade.gathered.items():
            goods = railway.station_goods(station)
            for good, amount in gathered.items():
                goods.stockpile[good] = goods.stockpile.get(good, 0.0) + amount
        for station, handed_for in trade.handed_for.items():
            demand, moved = railway.station_demand(station), railway.station_goods(station).moved
            for (need, good), amount in handed_for.items():
                demand.use(need, amount)
                add(moved.handed, (need, good), amount)
        yield
        capacity, homes = {}, {}
        stations = railway.stations()
        for station, counts in zip(stations, self._ring_counts(stations), strict=True):
            travellers = self._travellers(counts)
            goods = railway.station_goods(station)
            for good, amount in travellers.items():
                goods.board(good, amount)
            got = stores_together(
                trade.gathered.get(station, {}),
                stores_together(
                    trade.owned_brought.get(station, {}), trade.owned_reserved.get(station, {})
                ),
            )
            goods.count_month(got | {good: goods.stockpile[good] for good in travellers})
            wanted = self._needs(counts, station)
            needs = self._short_after_local(station, wanted, trade)
            capacity[station] = capacity_of(needs | as_needs(travellers))
            homes[station] = self._homes_share(station, counts, wanted | as_needs(travellers))
            if len(homes) % STATIONS_STEP == 0:
                yield
        railway.year = self._growth.year
        railway.turn_month(capacity, homes)
        yield
        for owned in (*trade.owned_brought.values(), *trade.owned_reserved.values()):
            for good, amount in owned.items():
                railway.sell_own(good, amount)
        for station, handed_for in trade.handed_for.items():
            for (_, good), amount in handed_for.items():
                railway.earn_freight(station, good, amount)

    def _short_after_local(
        self, station: Cell, needs: dict[Need, float], trade: Trade | None
    ) -> dict[Need, float]:
        """What the buildings a station hands goods out to need, less what they got this month
        from the goods buildings around handed out on their own."""
        if trade is None or not trade.cells.size or not trade.local:
            return needs
        ring = self.inner_ring(station)
        positions = np.searchsorted(trade.cells, ring)
        inside = (positions < trade.cells.size) & (
            trade.cells[np.minimum(positions, trade.cells.size - 1)] == ring
        )
        positions = positions[inside]
        rows, local = _local_of(trade)
        got = local[:, positions].sum(axis=1).tolist()
        return {
            need: max(0.0, amount - (got[rows[need]] if need in rows else 0.0))
            for need, amount in needs.items()
        }

    def hand_out_now(self, station: Cell, good: Good, unloaded: float = 0.0) -> None:
        """Hands a good trains have just brought to a station, `unloaded` of it this moment, to the
        buildings around it that still want it this month, at once: the nearest first, as in a
        month's trade (railroads.sim.economy.distribute). Each takes up to what it needs in a
        month, less what it took already; a processor up to the room in its stockpile. They pay as
        they take."""
        growth, railway = self._growth, self._growth.railway
        if railway is None or good in TRAVELLERS:
            return
        goods = railway.station_goods(station)
        cells, bounds = self._in_reach(station)
        economy = growth.economy
        if economy.taken is None:
            economy.taken = {}
        if economy.taken_from is None:
            economy.taken_from = {}
        flat_station = int(np.ravel_multi_index(station, growth.grid.shape))
        for need in MEETS[good]:
            if dropped(need, good, growth.year):
                continue
            have = goods.brought.get(good, 0.0)
            if have <= 0:
                return
            wants = self._wants_at(cells, need)
            if not wants:
                continue
            got, demand = self._share_out(cells, bounds, need, have, wants)
            given = self._give(station, goods, need, good, float(got.sum()))
            if given <= 0:
                continue
            came = economy.taken_from.setdefault((need, good), {})
            for at in np.flatnonzero(got > 0).tolist():
                add(came, (flat_station, int(cells[at])), float(got[at]))
            at_once = min(given, unloaded)
            unloaded -= at_once
            if at_once > 0:
                add(goods.moved.at_once, (need, good), at_once)
            if given > at_once:
                add(goods.moved.handed, (need, good), given - at_once)
            met = ratio(got, demand)
            for kind, want in wants.items():
                took = want * met
                for at in np.flatnonzero(took > 0).tolist():
                    cell = int(cells[at])
                    taken = economy.taken.setdefault((kind, need), {})
                    taken[cell] = taken.get(cell, 0.0) + float(took[at])
                    if (kind, need) in STOCKED:
                        economy.stock[(kind, need)][cell] += took[at]

    def would_take(self, station: Cell, cargo: list[tuple[Good, float]]) -> list[float]:
        """How much of each load of cargo the buildings around a station would take at once if a
        train unloaded it there now, one load after another, changing nothing, as hand_out_now
        hands it out: what pay_for pays freight on. Passengers and mail and what doesn't fit in
        the station are taken by none here."""
        railway = self._growth.railway
        if railway is None:
            return [0.0 for _ in cargo]
        goods = railway.station_goods(station)
        cells, bounds = self._in_reach(station)
        assigned: dict[Need, FloatArray] = {}
        room: dict[Good, float] = {}
        taken = []
        for good, amount in cargo:
            if good in TRAVELLERS:
                taken.append(0.0)
                continue
            have = min(amount, room.setdefault(good, goods.room(good)))
            room[good] -= have
            units = 0.0
            for need in MEETS[good]:
                if have <= EPSILON:
                    break
                if dropped(need, good, self._growth.year):
                    continue
                wants = self._wants_at(cells, need)
                if not wants:
                    continue
                demand = sum(wants.values(), start=np.zeros(cells.size))
                before = assigned.get(need, np.zeros(cells.size))
                left = np.maximum(1.0 - divided(before, demand), 0.0)
                got, _ = self._share_out(
                    cells, bounds, need, have, {kind: want * left for kind, want in wants.items()}
                )
                assigned[need] = before + got
                have -= float(got.sum())
                units += float(got.sum())
            taken.append(units)
        return taken

    def _in_reach(self, station: Cell) -> tuple[npt.NDArray[np.intp], tuple[int, ...]]:
        """The cells a station hands goods out to, nearest first, and where each distance
        starts among them."""
        railway = self._growth.railway
        assert railway is not None
        within = self._within(station, railway.reach(station)[0])
        order = np.argsort(within.steps, kind="stable")
        return within.cells[order], ring_starts(within.steps[order])

    def _share_out(
        self,
        cells: npt.NDArray[np.intp],
        bounds: tuple[int, ...],
        need: Need,
        have: float,
        wants: dict[BuildingKind, FloatArray],
    ) -> tuple[FloatArray, FloatArray]:
        """How much of `have` each of these cells takes for a need, by what its buildings still
        want: the player's own buildings' musts first, then every must, then any bonus, the
        nearest first; and what they wanted in all."""
        demand = sum(wants.values(), start=np.zeros(cells.size))
        left = np.array([have], dtype=np.float64)
        sellers, buyers = np.zeros(cells.size, dtype=np.intp), np.arange(cells.size)
        mine = self._owned_wants(cells, wants)
        must = sum(
            (
                np.maximum(want - self._spare(kind, need, cells), 0.0)
                for kind, want in wants.items()
            ),
            start=np.zeros(cells.size),
        )
        got = np.zeros(cells.size)
        for target in (np.minimum(mine, must), must, demand):
            short = np.maximum(target - got, 0.0)
            wanted = short.copy()
            distribute(sellers, buyers, bounds, left, short)
            got += wanted - short
        return got, demand

    def _spare(self, kind: BuildingKind, need: Need, cells: npt.NDArray[np.intp]) -> FloatArray:
        """The part of a need the buildings of a kind in these cells take only as a bonus
        (bonus_part), handed out after everyone has had what they must."""
        growth = self._growth
        extra = bonus_part(kind, need, growth.year, growth.economy.east)
        if extra is None:
            return np.zeros(cells.size)
        return growth.counts[kind].ravel()[cells].astype(np.float64) * extra

    def _owned_wants(
        self, cells: npt.NDArray[np.intp], wants: dict[BuildingKind, FloatArray]
    ) -> FloatArray:
        """The part of these wants that is the player's own buildings', which a station hands
        out before anyone else's: all of the buildings they control (Owners.served_first)."""
        growth = self._growth
        mine = np.zeros(cells.size)
        for kind, want in wants.items():
            owned = growth.owners.served_first(kind).ravel()[cells]
            if owned.any():
                count = growth.counts[kind].ravel()[cells]
                mine += want * np.minimum(owned / np.maximum(count, 1), 1.0)
        return mine

    def _wants_at(self, cells: npt.NDArray[np.intp], need: Need) -> dict[BuildingKind, FloatArray]:
        """What each kind of building in these cells still wants of a need this month: up to
        what it needs in a month, less what it took already; a processor up to the room in its
        stockpile."""
        growth, economy = self._growth, self._growth.economy
        taken_by = economy.taken or {}
        wants: dict[BuildingKind, FloatArray] = {}
        by_port = growth.ports.wants(need, cells)
        for kind, count in growth.counts.items():
            at_port = by_port is not None and kind in PORT_KINDS
            if need not in wants_of(kind, growth.year) and not at_port:
                continue
            n = count.ravel()[cells].astype(np.float64)
            if not n.any():
                continue
            taken = taken_by.get((kind, need), {})
            had = np.array([taken.get(int(cell), 0.0) for cell in cells.tolist()])
            if (kind, need) in STOCKED:
                want = input_stock(kind, need, growth.year) * n - economy.stock[(kind, need)][cells]
            else:
                each = needs_of(kind, growth.year, economy.east).get(need, 0.0)
                if at_port:
                    assert by_port is not None
                    each = each + by_port
                want = n * each - had
            short = self._short_last_month(cells, kind, need)
            if short is not None:
                want = np.minimum(want, short - had)
            wants[kind] = np.where(n > 0, np.maximum(want, 0.0), 0.0)
        return wants

    def _short_last_month(
        self, cells: npt.NDArray[np.intp], kind: BuildingKind, need: Need
    ) -> FloatArray | None:
        """What the buildings of a kind in these cells were left short of a need last month after
        the goods handed out around them on their own: all a station may hand them as trains
        arrive, so a train never takes the place of the buildings nearby. Cells that did not
        trade last month are not held back; None before any trade."""
        trade = self._growth.last_trade
        if trade is None or (kind, need) not in trade.goods_got or not trade.cells.size:
            return None
        _, wanted = trade.goods_got[(kind, need)]
        total = sum(
            (w for (_, n), (_, w) in trade.goods_got.items() if n == need),
            start=np.zeros(trade.cells.size),
        )
        local = trade.local.get(need, np.zeros(trade.cells.size))
        fed = np.minimum(divided(local, total), 1.0)
        short = wanted * (1.0 - fed)
        positions = np.searchsorted(trade.cells, cells)
        found = (positions < trade.cells.size) & (
            trade.cells[np.minimum(positions, trade.cells.size - 1)] == cells
        )
        return np.where(found, short[np.minimum(positions, trade.cells.size - 1)], np.inf)

    def _give(
        self, station: Cell, goods: StationGoods, need: Need, good: Good, want: float
    ) -> float:
        """Gives up to `want` of a good trains brought to a station, and pays its freight;
        returns how much went."""
        railway = self._growth.railway
        assert railway is not None
        given = min(want, goods.brought.get(good, 0.0))
        if given > 0:
            goods.release(good, given)
            railway.pay_for(station, need, good, given)
        return max(given, 0.0)

    @property
    def last_trade(self) -> Trade | None:
        """The last month's trade, None before the first."""
        return self._growth.last_trade

    @property
    def has_traded(self) -> bool:
        """Whether the buildings have had a month's trade yet, so what they are short of is known."""
        return self._growth.last_trade is not None

    def short_of(self, station: Cell) -> dict[Need, float]:
        """What the buildings a station hands goods out to are still short of this month, need by
        need: what last month's trade left them wanting, less what they took since; and what its
        facilities will use next month beyond what it holds, which they would otherwise buy."""
        short: dict[Need, float] = {}
        railway = self._growth.railway
        if railway is not None:
            goods = railway.station_goods(station)
            for facility in railway.facilities_at(station):
                good, amount = FACILITY_USES[facility]
                lacking = amount - goods.held(good)
                if lacking > 0:
                    short[Need(good.value)] = short.get(Need(good.value), 0.0) + lacking
        for need, amount in self._short_in(self.inner_ring(station)).items():
            short[need] = short.get(need, 0.0) + amount
        return short

    def _short_in(self, ring: npt.NDArray[np.intp]) -> dict[Need, float]:
        """What the buildings in these cells are still short of this month, need by need: what
        last month's trade left them wanting, less what they took since."""
        short: dict[Need, float] = {}
        trade = self._growth.last_trade
        if trade is None or not trade.cells.size:
            return short
        positions = np.searchsorted(trade.cells, ring)
        inside = (positions < trade.cells.size) & (
            trade.cells[np.minimum(positions, trade.cells.size - 1)] == ring
        )
        positions, ring = positions[inside], ring[inside]
        taken = self._growth.economy.taken or {}
        for (kind, need), (received, wanted) in trade.goods_got.items():
            lacking = np.maximum(wanted[positions] - received[positions], 0.0)
            since = taken.get((kind, need), {})
            if since:
                lacking = np.maximum(lacking - [since.get(int(c), 0.0) for c in ring], 0.0)
            if lacking.sum() > 0:
                short[need] = short.get(need, 0.0) + float(lacking.sum())
        return short

    def _left_in(self, cells: npt.NDArray[np.intp]) -> dict[Good, float]:
        """What the buildings in these cells made last month that nothing took, good by good:
        what a station standing among them would gather."""
        trade = self._growth.last_trade
        left: dict[Good, float] = {}
        if trade is None or not trade.cells.size:
            return left
        positions = np.searchsorted(trade.cells, cells)
        inside = (positions < trade.cells.size) & (
            trade.cells[np.minimum(positions, trade.cells.size - 1)] == cells
        )
        positions = positions[inside]
        for (_, good), unsold in trade.goods_left.items():
            amount = float(unsold[positions].sum())
            if amount > 0:
                left[good] = left.get(good, 0.0) + amount
        return left

    def measure_demand(self, station: Cell) -> None:
        """Sets a new station's demand capacity from the buildings around it now, so cargo pays
        before its first month turns over, with what a station raised or moved had left of the
        passengers and mail of the months before."""
        railway = self._growth.railway
        if railway is not None:
            (counts,) = self._ring_counts([station])
            needs = self._short_after_local(
                station, self._needs(counts, station), self._growth.last_trade
            )
            needs |= as_needs(self._travellers(counts))
            demand = railway.station_demand(station)
            demand.capacity = capacity_of(needs)
            for month in demand.backlog:
                for need, amount in month.items():
                    add(demand.capacity, need, amount)

    def town_of(self, station: Cell) -> int:
        """The town sending the most passengers from the cells a station hands goods out to."""
        return self._growth.towns.most_in(self.inner_ring(station))

    def town_near(self, cell: Cell) -> int:
        """The town sending the most passengers from the cells within TOWN_NEAR of a cell."""
        return self._growth.towns.most_in(
            flat_within_any(self._growth.grid, (cell,), TOWN_NEAR).cells
        )

    def inner_ring(self, station: Cell) -> npt.NDArray[np.intp]:
        """The cells a station hands goods out to, as flat indices that are kept and so can't be
        written to."""
        railway = self._growth.railway
        radius = DELIVERY_RADIUS if railway is None else railway.reach(station)[0]
        return self._within(station, radius).cells

    def _within(self, station: Cell, radius: int) -> Within:
        """The cells within `radius` of a station or any of its platforms."""
        cells = tuple(self._growth.constructions.station_cells(station))
        return flat_within_any(self._growth.grid, cells, radius)

    def supplies(self, station: Cell) -> dict[Good, float]:
        """What the station has to send on: each good made within the cells it gathers from, and
        the passengers and mail the buildings it hands out to send, with how much of each came
        to it over the last quarter, which is only what the buildings around left over."""
        railway = self._growth.railway
        radius = COLLECTION_RADIUS if railway is None else railway.reach(station)[1]
        cells = self._within(station, radius).cells
        made: set[Good] = set()
        for kind, count in self._growth.counts.items():
            if count.ravel()[cells].sum() <= 0:
                continue
            made |= set(makes_of(kind, self._growth.year))
            if kind in PORT_KINDS:
                made |= set(self._growth.ports.gives_in(cells))
            if kind in RECIPES:
                made.add(RECIPES[kind].makes)
                made |= set(RECIPES[kind].also)
                if RECIPES[kind].other is not None:
                    made.add(RECIPES[kind].other.makes)
        for good, amount in self.travellers_in(self.inner_ring(station)).items():
            if amount > 0:
                made.add(good)
        got = {} if railway is None else railway.station_goods(station).last_quarter()
        made |= {good for good, amount in got.items() if amount > 0}
        return {good: got.get(good, 0.0) for good in made - WIRED}

    def preview(
        self,
        cell: Cell,
        hand_out: int = DELIVERY_RADIUS,
        gather: int = COLLECTION_RADIUS,
        platforms: tuple[Cell, ...] = (),
        rough: bool = False,
    ) -> StationPreview:
        """What a station in a cell reaches, by default a first-level one built there: the
        points of each kind of building it hands goods out to; what it gathers each month and what
        the buildings it hands goods out to are short of, with the passengers and mail they send
        and want. For a station standing, what it gathered last month and what last month's trade
        left them short of; for one about to be built, its first month there, or if `rough`
        what last month left over round it, which is quicker to tell. A station reaches out from
        its platforms as well as its own cell."""
        return finish(self.preview_steps(cell, hand_out, gather, platforms, rough))

    def preview_steps(
        self,
        cell: Cell,
        hand_out: int = DELIVERY_RADIUS,
        gather: int = COLLECTION_RADIUS,
        platforms: tuple[Cell, ...] = (),
        rough: bool = False,
    ) -> Steps[StationPreview]:
        """preview in steps, for a game drawing frames between them."""
        grid, counts = self._growth.grid, self._growth.counts
        ring = flat_within_any(grid, (cell, *platforms), hand_out).cells
        around = {kind: int(count.ravel()[ring].sum()) for kind, count in counts.items()}
        around = {kind: many for kind, many in around.items() if many}
        points = self._growth.rule.points
        reached = [(kind, many, *points[kind]) for kind, many in around.items() if kind in points]
        reached.sort(key=lambda row: -row[1] * row[3])
        travellers = self._travellers(around)
        trade = self._growth.last_trade
        later: dict[Good, float] = {}
        if trade is None:
            gathers, short = {}, {}
        elif cell in trade.gathered:
            gathers = {good: amount for good, amount in trade.gathered[cell].items() if amount}
            short = self._short_in(ring)
        elif not rough and self._growth.constructions.station_at(cell) is None:
            gathers, short = yield from self.first_month_steps(cell)
            after, _ = yield from self.first_month_steps(cell, stocked=False)
            later = {
                good: after.get(good, 0.0)
                for good, amount in gathers.items()
                if after.get(good, 0.0) < amount * (1.0 - LASTING) and amount >= 1.0
            }
        else:
            gathers = self._left_in(flat_within_any(grid, (cell, *platforms), gather).cells)
            short = self._short_in(ring)
        for good, amount in travellers.items():
            if amount > 0:
                gathers[good] = gathers.get(good, 0.0) + amount
                short[Need(good.value)] = short.get(Need(good.value), 0.0) + amount
        return StationPreview(reached, _most_first(gathers), _most_first(short), later)

    def made_around(self, station: Cell) -> dict[Good, tuple[float, float]]:
        """What the buildings a station gathers from made of each good last month, and the most
        they could make of it in a month; nothing before the first month's trade."""
        railway, trade = self._growth.railway, self._growth.last_trade
        if railway is None or trade is None or not trade.cells.size:
            return {}
        cells = self._within(station, railway.reach(station)[1]).cells
        positions = np.searchsorted(trade.cells, cells)
        last = trade.cells.size - 1
        at = positions[(positions <= last) & (trade.cells[np.minimum(positions, last)] == cells)]
        made: dict[Good, tuple[float, float]] = {}
        for (kind, good), (given, most) in trade.goods_gave.items():
            if good in WIRED:
                continue
            left = trade.goods_left.get((kind, good))
            offered = float(given[at].sum()) + (0.0 if left is None else float(left[at].sum()))
            top = float(most[at].sum())
            if offered > 0 or top > 0:
                before, before_top = made.get(good, (0.0, 0.0))
                made[good] = (before + offered, before_top + top)
        return made

    def travellers_in(self, cells: npt.NDArray[np.intp]) -> dict[Good, float]:
        """The passengers and mail the buildings in these cells send, and want, in a month."""
        counts = self._growth.counts
        return self._travellers(
            {kind: int(count.ravel()[cells].sum()) for kind, count in counts.items()}
        )

    def _ring_counts(self, stations: list[Cell]) -> list[dict[BuildingKind, int]]:
        """How many buildings of each kind stand in each station's inner ring, the kinds none
        stand of left out. The rings are laid end to end and summed a kind at a time for all the
        stations at once; none is empty, as each holds its station's own cell."""
        if not stations:
            return []
        rings = [self.inner_ring(station) for station in stations]
        starts = np.cumsum([0, *(ring.size for ring in rings[:-1])])
        cells = np.concatenate(rings)
        counts = self._growth.counts
        sums = [np.add.reduceat(count.ravel()[cells], starts).tolist() for count in counts.values()]
        return [
            {kind: count for kind, count in zip(counts, summed, strict=True) if count}
            for summed in zip(*sums, strict=True)
        ]

    def _travellers(self, counts: Mapping[BuildingKind, int]) -> dict[Good, float]:
        """The passengers and mail these many buildings of each kind send, and want, in a month,
        more or fewer while history makes them travel more or less (railroads.sim.events)."""
        passengers = 0
        for kind, count in counts.items():
            if not count:
                continue
            points, value = self._growth.rule.points[kind]
            passengers += PASSENGERS_PER_POINT.get(points, 0) * value * count
        year = self._growth.year
        return {
            Good.PASSENGERS: float(passengers) * travel_factor(Good.PASSENGERS, year),
            Good.MAIL: float(passengers // MAIL_PER_PASSENGERS) * travel_factor(Good.MAIL, year),
        }

    def _homes_share(
        self, station: Cell, counts: Mapping[BuildingKind, int], wanted: Mapping[Need, float]
    ) -> dict[Need, float]:
        """The share of what the buildings around a station want in a month, `wanted`, that the
        homes among them want, passengers and mail too."""
        homes = {kind: count for kind, count in counts.items() if count and kind in HOMES}
        if not homes:
            return {}
        theirs = self._needs(homes, station) | as_needs(self._travellers(homes))
        return {
            need: min(theirs[need] / amount, 1.0)
            for need, amount in wanted.items()
            if amount > 0 and theirs.get(need, 0.0) > 0
        }

    def _needs(self, counts: Mapping[BuildingKind, int], station: Cell) -> dict[Need, float]:
        """What these many buildings of each kind around a station need in a month
        (_needs_in)."""
        return self._needs_in(counts, lambda: self.inner_ring(station))

    def _needs_in(
        self, counts: Mapping[BuildingKind, int], cells: Callable[[], npt.NDArray[np.intp]]
    ) -> dict[Need, float]:
        """What these many buildings of each kind in the `cells` they stand in need in a month;
        of a processor's input, no more than the room left in its stockpile, so one stocked up on
        coal while it waits for iron ore wants none. `cells` is asked for only when needed."""
        year = self._growth.year
        needs: dict[Need, float] = {}
        ring: npt.NDArray[np.intp] | None = None
        # The kinds standing there that need anything, in the order of NEEDS, so the needs add
        # up in the same order whichever kinds stand there.
        standing = sorted(
            (kind for kind, count in counts.items() if count and kind in _NEEDS_ORDER),
            key=_NEEDS_ORDER.__getitem__,
        )
        for kind in standing:
            count = counts[kind]
            for need, amount in needs_of(kind, year, self._growth.economy.east).items():
                if need in BY_WIRE:
                    continue
                wanted = count * amount
                if (kind, need) in STOCKED:
                    ring = cells() if ring is None else ring
                    wanted = min(wanted, self._stock_room(kind, need, ring))
                if wanted > 0:
                    needs[need] = needs.get(need, 0.0) + wanted
        if any(counts.get(kind) for kind in PORT_KINDS):
            ring = cells() if ring is None else ring
            for need, wanted in self._growth.ports.wants_in(ring).items():
                needs[need] = needs.get(need, 0.0) + wanted
        return needs

    def _stock_room(self, kind: BuildingKind, need: Need, cells: npt.NDArray[np.intp]) -> float:
        """How much more of an input the processors of a kind in these cells have room for."""
        many = self._growth.counts[kind].ravel()[cells].astype(np.float64)
        held = self._growth.economy.stock.get((kind, need))
        stocked = held[cells] if held is not None else 0.0
        return float(
            np.maximum(input_stock(kind, need, self._growth.year) * many - stocked, 0.0).sum()
        )

    def update_reach(self) -> None:
        """Works out again which cells the player's stations hand goods out to."""
        railway, cols = self._growth.railway, self._growth.grid.cols
        stations = [] if railway is None else railway.stations()
        self.in_reach = {
            divmod(index, cols)
            for station in stations
            for index in self.inner_ring(station).tolist()
        }


@dataclass(frozen=True)
class StationPreview:
    """What a station would reach where it is about to be built (StationTrade.preview)."""

    # Each kind of building it would hand goods out to: how many, the kind of points they give
    # and how many each, the most points first.
    reached: list[tuple[BuildingKind, int, Points, int]]
    # What it gathers each month to send on, with the passengers and mail: its supply.
    gathers: dict[Good, float]
    # What the buildings it hands out to are still short of each month, with the passengers and
    # mail they send: the demand there.
    short: dict[Need, float]
    # What it gathers a month of the goods whose works make them in the first out of what they
    # had in stock, once that is used up.
    later: dict[Good, float] = field(default_factory=dict)


def _most_first[K](amounts: dict[K, float]) -> dict[K, float]:
    return dict(sorted(amounts.items(), key=lambda item: -item[1]))


def as_needs(travellers: dict[Good, float]) -> dict[Need, float]:
    return {Need(good.value): amount for good, amount in travellers.items()}
