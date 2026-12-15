"""What a month of trade takes in and gives out: the satisfaction of buildings, what stations bring
to it (StationOrder), the shares the player owns (OwnedShare), what came of it (Trade) and the
stockpiles stations keep (Stockpiles)."""

import weakref
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from enum import IntEnum
from typing import Any

import numpy as np
import numpy.typing as npt

from railroads.sim.amounts import EPSILON, divided, ratio
from railroads.sim.constructions import BuildingKind
from railroads.sim.events import rise_of
from railroads.sim.goods import (
    RECIPES,
    Good,
    Need,
)
from railroads.sim.grids import Cell, FloatArray
from railroads.sim.move import Move
from railroads.sim.stock_sources import NO_SOURCES, StockSources
from railroads.sim.year_caches import year_cached


class Satisfaction(IntEnum):
    """How much of what they want buildings get, in words that only describe them: nothing,
    short of half, at least half and all of it."""

    UNSATISFIED = 0
    SHORT = 1
    CONTENT = 2
    THRIVING = 3


# The share of what they want from which buildings are content rather than short.
HALF_SATISFIED = 0.5


# How many cells out a station hands goods out to, and gathers spare goods from, before it is
# raised (railroads.sim.railway.Railway.reach).
DELIVERY_RADIUS = 1


COLLECTION_RADIUS = 3


# How many months of the most it uses of each input a processor keeps in stock, for every
# building.
STOCK_MONTHS = 3.0


@year_cached
def input_stock(kind: BuildingKind, need: Need, year: int) -> float:
    """The most of an input one processor of a kind keeps in stock in a given year: STOCK_MONTHS
    of what it uses of it making the most it can, with every boost that lets it take in more and
    as much more as the input's demand tiles make it take (rise_of); an input standing in for
    another as much as that one."""
    recipe = RECIPES[kind]
    rise = rise_of(kind, need, year)
    if recipe.other is not None and need in recipe.other.per_unit:
        return STOCK_MONTHS * recipe.other.most * recipe.other.per_unit[need] * rise
    if need in recipe.boosts:
        return STOCK_MONTHS * recipe.most * recipe.boosts[need] * rise
    stands_for = {swap: replaced for swap, (replaced, _) in recipe.swaps.items()}
    used = recipe.per_unit[stands_for.get(need, need)]
    return STOCK_MONTHS * recipe.most * (1.0 + sum(recipe.takes_more.values())) * used * rise


# How much each bonus good a building gets all of adds to its satisfaction.
BONUS_PER_GOOD = 0.24


# What a unit handed out on its own is worth, times its price, when its buyers got nothing over
# the last quarter; it falls evenly to the price itself as they get all they want.
SCARCE_WORTH = 3.0


def worth_to(satisfaction: FloatArray) -> FloatArray:
    """What a unit handed out on its own is worth, times its price, to buyers this satisfied."""
    return 1.0 + (SCARCE_WORTH - 1.0) * (1.0 - np.clip(satisfaction, 0.0, 1.0))


def levels_of(share: FloatArray) -> npt.NDArray[np.int8]:
    """Satisfaction for a share of needs met or goods given away, as the satisfaction lens
    colours it: nothing, short of HALF_SATISFIED, at least that, and all of it."""
    levels = np.full(share.shape, Satisfaction.CONTENT, dtype=np.int8)
    levels[share < HALF_SATISFIED] = Satisfaction.SHORT
    levels[share <= 0.0] = Satisfaction.UNSATISFIED
    levels[share >= 1.0 - EPSILON] = Satisfaction.THRIVING
    return levels


@dataclass(frozen=True)
class StationOrder:
    """What one station brings to a month's trade: goods trains left there to hand out, and the
    most of each good it holds, gathered and brought together."""

    brought: Mapping[Good, float]
    limit: Mapping[Good, float]
    # How many cells out it hands goods out to, and gathers them from.
    delivery: int = DELIVERY_RADIUS
    collection: int = COLLECTION_RADIUS
    # Freight it gathered before, which takes up its room.
    stockpile: Mapping[Good, float] = field(default_factory=dict)
    # The platforms added to it, whose cells it reaches out from as well as its own.
    platforms: tuple[Cell, ...] = ()
    # The player's goods it keeps for their trains, which take up its room but are never handed
    # out; and how much more of each good the trains waiting to load there can take on.
    reserved: Mapping[Good, float] = field(default_factory=dict)
    trains_room: Mapping[Good, float] = field(default_factory=dict)


def stores_together(first: Mapping[Good, float], second: Mapping[Good, float]) -> dict[Good, float]:
    """Two stores of goods taken together."""
    total = dict(first)
    for good, amount in second.items():
        total[good] = total.get(good, 0.0) + amount
    return total


@dataclass(frozen=True)
class OwnedShare:
    """The buildings of a kind the player owns in each cell and the player's share of what they
    make: that part goes to the stations in reach before anything is handed out around them."""

    owned: npt.NDArray[np.float64]
    share: float
    # The boosts only the player's own take (OWNED_BOOSTS) that their tiles opened.
    takes: frozenset[Need] = frozenset()
    # How many buildings in each cell take those boosts, counted as `owned` is: all of them where
    # the player controls them (railroads.sim.ownership.CONTROL); None for just the player's own.
    taking: npt.NDArray[np.float64] | None = None
    # Where the player reserves the buildings' goods for their trains; None for nowhere.
    reserved: npt.NDArray[np.bool_] | None = None


@dataclass(frozen=True)
class CellGoods:
    """What the buildings of some kinds make and need cell by cell rather than by kind, as ports
    do (railroads.sim.ports): per building in each of `cells` (flat, in order), what they make
    of each good, take of each need, and have room to store of each need beyond that, which
    their satisfaction leaves out."""

    kinds: frozenset[BuildingKind]
    cells: npt.NDArray[np.intp]
    makes: Mapping[Good, FloatArray]
    takes: Mapping[Need, FloatArray]
    stores: Mapping[Need, FloatArray]

    def over[K](
        self, by_key: Mapping[K, FloatArray], cells: npt.NDArray[np.intp]
    ) -> dict[K, FloatArray]:
        """Each key's values at these flat cells, none where no building of the kinds is."""
        found = np.searchsorted(self.cells, cells)
        clipped = np.minimum(found, max(self.cells.size - 1, 0))
        inside = (
            (found < self.cells.size) & (self.cells[clipped] == cells)
            if self.cells.size
            else np.zeros(cells.size, dtype=bool)
        )
        result: dict[K, FloatArray] = {}
        for key, values in by_key.items():
            at = np.zeros(cells.size)
            at[inside] = values[clipped[inside]]
            result[key] = at
        return result


# What of a good went from place to place: the flat cells it left, those it went to and how much,
# in numbers half as long as the trade's own, as they are saved with the game every month.
type Sent = tuple[npt.NDArray[np.int32], npt.NDArray[np.int32], npt.NDArray[np.float32]]


def sent_between(
    left: npt.NDArray[np.integer], reached: npt.NDArray[np.integer], amounts: FloatArray
) -> Sent:
    """What went from the flat cells it `left` to those it `reached`."""
    return left.astype(np.int32), reached.astype(np.int32), amounts.astype(np.float32)


@dataclass(frozen=True)
class HandOuts:
    """Where goods went in a month, per good: from the buildings in each cell to those in other
    cells and into stations, and from stations to the buildings around them, what they handed out
    in the month's trade and, before it, as trains brought it. Work (Need.WORK), which is no good,
    goes from cell to cell among them."""

    to_cells: Mapping[Good | Need, Sent]
    to_stations: Mapping[Good | Need, Sent]
    from_stations: Mapping[Good | Need, Sent]
    # What processors had in stock as the month began, and where it had come from.
    in_stock: StockSources = NO_SOURCES

    @classmethod
    def joined(
        cls,
        to_cells: Mapping[Good | Need, list[Sent]],
        to_stations: Mapping[Good | Need, list[Sent]],
        from_stations: Mapping[Good | Need, list[Sent]],
        in_stock: StockSources,
    ) -> HandOuts:
        """The month's, from what went at every step of it."""
        went = (
            {
                good: tuple(np.concatenate(each) for each in zip(*parts, strict=True))
                for good, parts in sent.items()
            }
            for sent in (to_cells, to_stations, from_stations)
        )
        return cls(*went, in_stock)

    def from_cell(self, flat: int) -> list[tuple[Good | Need, int, bool, float]]:
        """What went from the buildings in a flat cell: each good, the flat cell it went to,
        whether to a station there, and how much, the most first."""
        return _most_first((self.to_cells, False), (self.to_stations, True), at=0, flat=flat)

    def into_cell(self, flat: int) -> list[tuple[Good | Need, int, bool, float]]:
        """What came to the buildings in a flat cell, as from_cell: each good, the flat cell it
        came from, whether from a station there, and how much."""
        return _most_first((self.to_cells, False), (self.from_stations, True), at=1, flat=flat)

    def moved(self, move: Move) -> HandOuts:
        """These on the moved cells."""

        def moved(sent: Mapping[Good | Need, Sent]) -> dict[Good | Need, Sent]:
            return {
                good: sent_between(move.flats(left), move.flats(reached), amounts)
                for good, (left, reached, amounts) in sent.items()
            }

        went = (moved(sent) for sent in (self.to_cells, self.to_stations, self.from_stations))
        return HandOuts(*went, self.in_stock.moved(move))


def _most_first(
    *went: tuple[Mapping[Good | Need, Sent], bool], at: int, flat: int
) -> list[tuple[Good | Need, int, bool, float]]:
    """What left a flat cell (`at` 0) or reached it (`at` 1): each good, the flat cell at the
    other end, whether it is a station's, as each of `went` says, and how much, the most first."""
    amounts: dict[tuple[Good | Need, int, bool], float] = {}
    for sent_by_good, station in went:
        for good, sent in sent_by_good.items():
            here = sent[at] == flat
            for other, amount in zip(
                sent[1 - at][here].tolist(), sent[2][here].tolist(), strict=True
            ):
                key = (good, other, station)
                amounts[key] = amounts.get(key, 0.0) + amount
    rows = [(*key, amount) for key, amount in amounts.items() if amount > EPSILON]
    return sorted(rows, key=lambda row: -row[3])


# What Trade.share works out, by the trade's id and kinds, while the trade lasts: a trade is
# saved with the game, so it keeps none of it itself.
_SHARES: dict[int, dict[tuple[BuildingKind, ...], tuple[FloatArray, npt.NDArray[np.bool_]]]] = {}
# Per kind, how much its buildings in each cell want and the share of it they got, by the trade's
# id while the trade lasts, for every share of kinds it is among.
_OWN: dict[int, dict[BuildingKind, tuple[FloatArray, FloatArray]]] = {}


@dataclass(frozen=True)
class Trade:
    """One month of trade on the cells with buildings (`cells`, flat indices): per kind of
    building and cell, how much of its demands it got and how much of what it can make it gave
    away, both summed over goods, and how many of its bonus goods it got, each counted by the
    share of it that came."""

    cells: npt.NDArray[np.intp]
    got: Mapping[BuildingKind, FloatArray]
    needed: Mapping[BuildingKind, FloatArray]
    gave: Mapping[BuildingKind, FloatArray]
    could_make: Mapping[BuildingKind, FloatArray]
    # Per station, the goods it handed out and the goods it gathered.
    handed: Mapping[Cell, Mapping[Good, float]] = field(default_factory=dict)
    gathered: Mapping[Cell, Mapping[Good, float]] = field(default_factory=dict)
    # Per kind of building and need: what it took in this month, from anywhere, and what it
    # needs; per kind and good: what it gave away and the most it could make.
    goods_got: Mapping[tuple[BuildingKind, Need], tuple[FloatArray, FloatArray]] = field(
        default_factory=dict
    )
    goods_gave: Mapping[tuple[BuildingKind, Good], tuple[FloatArray, FloatArray]] = field(
        default_factory=dict
    )
    # Per station, how much of what trains brought it handed out, by need and good.
    handed_for: Mapping[Cell, Mapping[tuple[Need, Good], float]] = field(default_factory=dict)
    bonus: Mapping[BuildingKind, FloatArray] = field(default_factory=dict)
    # What each bonus good a building gets all of adds to its satisfaction.
    bonus_per_good: float = BONUS_PER_GOOD
    # Per need, what each cell's buildings got of it from sellers nearby rather than stations.
    local: Mapping[Need, FloatArray] = field(default_factory=dict)
    # Per good, what a unit that left each cell was worth on average, times its price: more the
    # less satisfied the buildings it was handed out to were over the last quarter, and the
    # price itself for what went to stations. Goods missing here were worth their price.
    worth: Mapping[Good, FloatArray] = field(default_factory=dict)
    # Per station, what it took of the player's share of their own buildings' goods, to hand
    # out as if a train had brought it.
    owned_brought: Mapping[Cell, Mapping[Good, float]] = field(default_factory=dict)
    # Per kind of building and good, what of the player's share of it each cell sent into the
    # stations around.
    owned_sent: Mapping[tuple[BuildingKind, Good], FloatArray] = field(default_factory=dict)
    # Per kind of building and good, what it made that nothing took: no building around and no
    # station.
    goods_left: Mapping[tuple[BuildingKind, Good], FloatArray] = field(default_factory=dict)
    # Per station, what it took of the player's share of their own buildings' goods to keep for
    # their trains, never to hand out.
    owned_reserved: Mapping[Cell, Mapping[Good, float]] = field(default_factory=dict)
    # Where the goods went; None where it is not known.
    hand_outs: HandOuts | None = None

    def big_parts(self) -> list[object]:
        """What of the trade takes longest to pickle (railroads.sim.game.Game.big_parts)."""
        return [
            self.needed,
            self.could_make,
            self.goods_got,
            self.goods_gave,
            self.goods_left,
            self.hand_outs,
        ]

    def done(self, kinds: tuple[BuildingKind, ...]) -> FloatArray:
        return sum(
            (self.got[k] + self.gave[k] for k in kinds if k in self.got),
            start=np.zeros(self.cells.size),
        )

    def wanted(self, kinds: tuple[BuildingKind, ...]) -> FloatArray:
        return sum(
            (self.needed[k] + self.could_make[k] for k in kinds if k in self.got),
            start=np.zeros(self.cells.size),
        )

    def share(self, kinds: tuple[BuildingKind, ...], empty: float = 1.0) -> FloatArray:
        """The satisfaction of each cell's buildings of these kinds, from 0 up and past 1 with
        bonus goods. Where kinds share a cell, each counts by how much it wants; cells where they
        want nothing get `empty`."""
        share, wanting = self._shares(kinds)
        return np.where(wanting, share, empty)

    def _shares(self, kinds: tuple[BuildingKind, ...]) -> tuple[FloatArray, npt.NDArray[np.bool_]]:
        """share before cells that want nothing get theirs, and those that want anything,
        worked out once for each trade and kinds and kept in _SHARES while the trade lasts."""
        kept = _SHARES.get(id(self))
        if kept is None:
            kept = _SHARES[id(self)] = {}
            weakref.finalize(self, _SHARES.pop, id(self), None)
        found = kept.get(kinds)
        if found is not None:
            return found
        total, weight = np.zeros(self.cells.size), np.zeros(self.cells.size)
        for kind in kinds:
            if kind not in self.got:
                continue
            wanted, own = self._own(kind)
            total += wanted * own
            weight += wanted
        wanting = weight > 0
        found = kept[kinds] = (divided(total, weight), wanting)
        return found

    def _own(self, kind: BuildingKind) -> tuple[FloatArray, FloatArray]:
        """How much the buildings of a kind in each cell want, and the share of it they got with
        their bonus goods, worked out once for each trade and kind and kept in _OWN."""
        kept = _OWN.get(id(self))
        if kept is None:
            kept = _OWN[id(self)] = {}
            weakref.finalize(self, _OWN.pop, id(self), None)
        found = kept.get(kind)
        if found is None:
            wanted = self.needed[kind] + self.could_make[kind]
            own = ratio(self.got[kind] + self.gave[kind], wanted)
            if kind in self.bonus:
                own = own * (1.0 + self.bonus_per_good * self.bonus[kind])
            found = kept[kind] = (wanted, own)
        return found

    def levels(self, kinds: tuple[BuildingKind, ...] | None = None) -> npt.NDArray[np.int8]:
        """Satisfaction of each cell's buildings of these kinds, or of all of them; cells with
        none count as thriving."""
        return levels_of(self.share(kinds if kinds is not None else tuple(self.needed)))

    def moved(self, move: Move) -> Trade:
        """This trade on the moved cells: its arrays follow its cells, or the map."""
        size = move.old.rows * move.old.cols

        def values(value: Any) -> Any:
            if isinstance(value, tuple):
                return tuple(values(part) for part in value)
            if isinstance(value, np.ndarray) and value.shape[-1:] == (size,):
                return move.flat_cells(value)
            return value

        def arrays[K](by_key: Mapping[K, Any]) -> dict[K, Any]:
            return {key: values(value) for key, value in by_key.items()}

        return replace(
            self,
            cells=move.flats(self.cells),
            got=arrays(self.got),
            needed=arrays(self.needed),
            gave=arrays(self.gave),
            could_make=arrays(self.could_make),
            handed=move.keys(self.handed),
            gathered=move.keys(self.gathered),
            goods_got=arrays(self.goods_got),
            goods_gave=arrays(self.goods_gave),
            goods_left=arrays(self.goods_left),
            handed_for=move.keys(self.handed_for),
            bonus=arrays(self.bonus),
            local=arrays(self.local),
            worth=arrays(self.worth),
            owned_brought=move.keys(self.owned_brought),
            owned_reserved=move.keys(self.owned_reserved),
            hand_outs=None if self.hand_outs is None else self.hand_outs.moved(move),
        )


# Every processor's kind and each input it ever takes in.
STOCKPILES = tuple(
    (kind, need) for kind, recipe in RECIPES.items() for need in Need if need in recipe.every_need
)
# The inputs processors keep in stock: what their recipes take, not the bonus goods they build
# with.
STOCKED = frozenset(STOCKPILES)


class Stockpiles(dict[tuple[BuildingKind, Need], FloatArray]):
    """What the processors of each kind in each cell hold of each input: a map-sized array for
    each kind and input some of them hold, and none for the rest, which holds nothing anywhere:
    asked for, it gets an empty one."""

    def __init__(self, cells: int) -> None:
        super().__init__()
        self.cells = cells

    def __missing__(self, key: tuple[BuildingKind, Need]) -> FloatArray:
        stock = self[key] = np.zeros(self.cells)
        return stock
