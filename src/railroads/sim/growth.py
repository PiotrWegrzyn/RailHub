"""The map grows by itself, a month at a time, like a cellular automaton, by the ladders of
railroads.sim.ladders: towns, farms, orchards, mines, logging camps, ports and every kind of works.

Buildings breed (breeding_of): a cell's chance of another of a ladder's kinds is

    base + base x log2(1 + drawing) + pull x served

and for homes, so that they gather into towns,

    base + (base + pull x served) x log2(1 + drawing)

where base is the ladder's base chance (in railroads.sim.ladders.CHANCE_UNIT), pull its own
(Ladder.own_pull), what each of its satisfied buildings adds; served its buildings in the cell,
for homes the points of population there, times the square of their satisfaction (railroads.sim.economy), so that half satisfied they
breed a quarter as fast and at 150% more than twice as fast, and drawing the points around the cell
that draw it, each times its weight in railroads.sim.breeding.DRAWN_BY: what draws and keeps
away each kind of points by the kinds of points around, in the cell and the cells next to it,
and FAR_SHARE as much in the ring of cells past them (NEIGHBOURHOOD_STEPS), unless FAR gives that
ring a weight of its own. Points that keep a ladder away divide its chance of coming up by one
plus them, each times its weight, and for homes their breeding too. Only kinds of points draw, never single kinds of building, and
only a building's own kind breeds it: a served sawmill breeds sawmills. So the base chance holds anywhere the land allows, good surroundings raise it
even where none of the kind stands yet, and what is satisfied breeds far faster wherever it
stands. The player's buildings raise their ladder's
chance in their cell, of more coming up and of merging, by their part of its buildings there
(railroads.sim.ownership.OWNED_CHANCE). A building that comes up in a cell
goes up in it or a random cell next to it, and one that finds no room there spills over further
(railroads.sim.room).

Once a building comes up, however it came up, it and as many of its kind as a merge needs around
it make the next size up, and so on up the chain (_merged_after): SKYSCRAPER_FLATS blocks of
flats make a skyscraper, as houses merge into tenements: a business centre that houses people
too (railroads.sim.ladders.ALSO_GIVES). A home that merges, a skyscraper with it, gathers as many people as it houses from
the homes within GATHER_STEPS, the smallest first and the nearest first, so the homes of the
kind it grew from go only if smaller ones run short; skyscrapers are never pulled down for it.
Works merge with their kind within MERGE_STEPS, so works spread over a town still find each other.

Every TRADE_EVERY_MONTHS the stations hand out their goods and buildings sell to each other
(railroads.sim.economy, settled with the railway by railroads.sim.station_trade), which leaves each
kind of building in each cell unsatisfied, content or thriving, and pays the player for the
buildings they own (railroads.sim.ownership). What a cell's buildings of a kind get is shared
equally among them: of ten houses with food for two, each gets a fifth of what it wants, and they
starve only when nothing arrives and, for processors, nothing is left in their stockpile, or, for
homes, no food (railroads.sim.economy). Buildings that starve on end are pulled down, the player's too: homes after HOMES_DIE_AFTER_MONTHS,
processors and the rest after DIE_AFTER_MONTHS, or the years their ladder gives (starving_years). Producers of what the land gives and soldiers
never starve to death (UNDYING); fields go only when a town grows over them (crowded_at).

Growth keeps the tally the other parts share: how many of each kind stand in each cell (counts),
the points around each cell (nearby) and every ladder's chances, all kept up to date by add. Every
change to the counts goes through add, so it can also log them (log_changes): a month's summary
(railroads.sim.summaries) is worked out from the log instead of comparing the counts before and
after.

Once a year every ladder that has opened and stands below its least on the map (least_of) gets
one more of its first kind, in a cell drawn at random weighted by the ladder's chances to grow
there, so a likelier cell is drawn more often but never always: at least one of everything that opens in some
year, and of the key buildings (KEY_BUILDINGS) at least KEY_LEAST on a map of REFERENCE_LAND land
cells, more or fewer by the land, put on any land they could stand on where none is likely.

History happens too (railroads.sim.happenings): wars, crises and new things, a month at a time; in a war the
military grows military_growth times as fast (railroads.sim.events).

Forests come and go as well (railroads.sim.forests): people, industry and above all logging camps
clear them, they spread onto open grassland beside them, and the land weighs again wherever they
changed.

A new map runs this for MONTHS_BEFORE_PLAY before play starts; in play it carries on, one month
every few minutes.
"""

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from itertools import pairwise
from typing import TYPE_CHECKING, Self

import numpy as np
import numpy.ma  # np.unique loads it on first use, which would stall the first month.
import numpy.typing as npt

from railroads.sim.amounts import EPSILON
from railroads.sim.breeding import (
    FAR_SHARE,
    PITS,
    Breeding,
    Channel,
    breeding_of,
    kind_channels,
)
from railroads.sim.clock import HISTORY_START, MONTHS_PER_YEAR, START_YEAR
from railroads.sim.constructions import (
    GREW_FROM,
    MERGED,
    ONE_OFFS,
    PORT_KINDS,
    Building,
    BuildingKind,
    Constructions,
)
from railroads.sim.dying import UNDYING, dies_after
from railroads.sim.economy import Economy
from railroads.sim.events import military_growth, orders_ended
from railroads.sim.forests import change_forests
from railroads.sim.goods import FITS, MAKES, RECIPES, Good
from railroads.sim.grids import Cell, FlatIndices, FloatArray, Grid, IntArray
from railroads.sim.ladder_types import Ladder
from railroads.sim.ladders import (
    GROWTH,
    LADDERS,
    MILITARY,
    OF_THE_LAND,
    PASSENGERS_PER_POINT,
    TOWNS,
    GrowthRule,
    gives,
    ladder_of,
)
from railroads.sim.ledger import Ledger
from railroads.sim.move import Move
from railroads.sim.ownership import Owners
from railroads.sim.points import Points
from railroads.sim.ports import Ports
from railroads.sim.power_plants import (
    PLANT_FUEL,
    build_power_plants,
    order_plant,
    plant_orderable,
)
from railroads.sim.railway import Railway
from railroads.sim.reach import around
from railroads.sim.room import Room
from railroads.sim.station_trade import StationTrade
from railroads.sim.stats import History
from railroads.sim.steps import Steps, finish
from railroads.sim.surroundings import Land, Surroundings
from railroads.sim.tilemap import REFERENCE_LAND, Terrain, TileMap
from railroads.sim.tiles import (
    KIND_OPENED_BY,
    SUPPLY_ORDERS,
    Tile,
    era_come,
    kind_era,
    kind_opened,
    of_year,
)
from railroads.sim.towns import Towns
from railroads.sim.trade import BONUS_PER_GOOD, Trade, levels_of
from railroads.sim.year_caches import year_cached
from railroads.sim.yearly import makes_of, swaps_of, takes_of

if TYPE_CHECKING:
    from railroads.sim.happenings import Happenings
    from railroads.sim.novelties import Novelties

MONTHS_BEFORE_PLAY = (START_YEAR - HISTORY_START) * MONTHS_PER_YEAR
SKYSCRAPER_FLATS = 6
# How far a cell's neighbourhood reaches: what draws and keeps away buildings, the people they
# need around them and the homes that merge are all counted this many cells out.
NEIGHBOURHOOD_STEPS = 2
# How far a merging home gathers its people from, and how far works that merge are counted and
# pulled down from.
GATHER_STEPS = 2
MERGE_STEPS = 2
# Above this chance, a ladder draws for every cell instead of thinning.
THINNING_UP_TO = 0.05
SKYSCRAPER_STARS = 4


# A processor, a church or a venue comes up only once something on the map makes each of its main
# inputs (inputs_of): a winery needs a vineyard, a sushi hut a fishery and a rice paddy. Only where
# the land lets their makers grow, then, do they ever open.


def ladder_open(ladder: Ladder, year: int) -> bool:
    """Whether a ladder has opened by a year: its year and the era of its first kind have come
    (railroads.sim.tiles.kind_era), and the demand tile that opens it is at its level
    (railroads.sim.tiles.kind_opened)."""
    kind = ladder.kinds[0]
    return ladder.from_year <= year and era_come(kind_era(kind), year) and kind_opened(kind, year)


_PEOPLE_GIVEN: dict[
    int, tuple[Mapping[BuildingKind, tuple[Points, int]], tuple[tuple[BuildingKind, int], ...]]
] = {}


def _people_given(
    points: Mapping[BuildingKind, tuple[Points, int]],
) -> tuple[tuple[BuildingKind, int], ...]:
    """Every kind giving population points with these points, and how many, worked out once."""
    kept = _PEOPLE_GIVEN.get(id(points))
    if kept is not None and kept[0] is points:
        return kept[1]
    given = tuple(
        (kind, value)
        for kind in points
        for gives_what, value in gives(kind, points)
        if gives_what == Points.POPULATION
    )
    _PEOPLE_GIVEN[id(points)] = (points, given)
    return given


@year_cached
def makers_of(good: Good, year: int) -> frozenset[BuildingKind]:
    """Every kind of building that makes a good in a given year."""
    return frozenset(kind for kind in MAKES if good in makes_of(kind, year))


@year_cached
def inputs_of(kind: BuildingKind, year: int) -> tuple[tuple[BuildingKind, ...], ...]:
    """For each main input a processor, church or venue must have in a given year, the kinds of
    building that make it, always in the same order, any one of which will do; nothing for other kinds. Its boosts are no
    main input, and an input another can stand in for is met by either."""
    recipe = RECIPES.get(kind)
    if recipe is not None:
        swaps = swaps_of(kind, recipe, year)
        needs = [
            (need, *(swap for swap, (replaced, _) in swaps.items() if replaced == need))
            for need in recipe.inputs(year)
        ]
    else:
        return ()
    makers = [
        {maker for need in fits for good in FITS[need] for maker in makers_of(good, year)}
        for fits in needs
    ]
    return tuple(tuple(one for one in BuildingKind if one in making) for making in makers)


# Kinds every map keeps at least KEY_LEAST of on REFERENCE_LAND land cells, in proportion to its
# land, once open: the only makers of what whole chains run on.
KEY_BUILDINGS = frozenset({BuildingKind.OIL_WELL, BuildingKind.REFINERY})
KEY_LEAST = 3
# How many cells, drawn by a ladder's chances, a top-up tries, and how many cells anywhere when
# none is likely at all.
DRAWN_TRIED = 20
ANYWHERE_TRIED = 200


def _unlocked(tile_map: TileMap, cells: FlatIndices, weights: FloatArray) -> FloatArray:
    """A land's weights of these flat cells, none on land the player has not bought
    (railroads.sim.lots), where nothing grows."""
    if tile_map.locked is None:
        return weights
    return np.where(tile_map.locked.ravel()[cells], 0.0, weights)


def _allowed(cells: FlatIndices, opened: FlatIndices, land: FloatArray) -> FlatIndices:
    """The cells a ladder may grow in once these have opened to it, in order. Cells that closed
    stay in until they are a tenth of the rest, harmless with no chance to grow there."""
    if opened.size and not cells.size:
        cells = opened
    elif opened.size:
        at = np.searchsorted(cells, opened)
        listed = (at < cells.size) & (cells[np.minimum(at, cells.size - 1)] == opened)
        cells = np.insert(cells, at[~listed], opened[~listed])
    if cells.size and np.count_nonzero(land[cells] <= 0) > cells.size // 10:
        cells = np.flatnonzero(land > 0)
    return cells


@dataclass(slots=True)
class _Place:
    """Where a ladder can grow: its cells as flat indices, every cell's weight for its land,
    and every cell's chance before the ladder's needs, kept up to date as buildings and forests
    come and go."""

    ladder: Ladder
    cells: FlatIndices
    land: FloatArray
    chances: FloatArray
    # No cell's chance is above this; a month draws its cells against it.
    highest: float = 0.0


@dataclass(frozen=True, slots=True, eq=False)
class _Weighing:
    """How several places each weigh rows of stacked points, the places weighing them alike once:
    the rows each way of weighing takes, its weights (0 for a slot it doesn't use), and which
    of these ways each place weighs them."""

    rows: npt.NDArray[np.intp]
    weights: FloatArray
    way: npt.NDArray[np.intp]

    @classmethod
    def of(cls, places: Sequence[tuple[tuple[int, float], ...]]) -> Self:
        """The weighing of places each by its rows and their weights, in order."""
        ways = {terms: at for at, terms in enumerate(dict.fromkeys(places))}
        slots = max((len(terms) for terms in ways), default=0) or 1
        rows = np.zeros((len(ways), slots), dtype=np.intp)
        weights = np.zeros((len(ways), slots))
        for terms, at in ways.items():
            for slot, (row, weight) in enumerate(terms):
                rows[at, slot], weights[at, slot] = row, weight
        return cls(rows, weights, np.array([ways[terms] for terms in places], dtype=np.intp))

    def weigh(self, points: FloatArray) -> FloatArray:
        """The points weighed each way, a row for each, given the stacked points in some cells;
        added up slot by slot, as Growth._weighed adds them."""
        weighed = self.weights[:, :1] * points[self.rows[:, 0]]
        for slot in range(1, self.weights.shape[1]):
            weighed = weighed + self.weights[:, slot : slot + 1] * points[self.rows[:, slot]]
        return weighed


@dataclass(frozen=True, slots=True, eq=False)
class _Touched:
    """The places whose chances one kind of points changes, laid out to work out all their
    chances in a few cells at once (Growth._reckon_touched), the same sums in the same order as
    Growth._reckon: their rows in the stacked chances and lands, how they weigh the points they
    draw and shun and the served points they breed by (_Weighing), base chance and what each
    served point adds."""

    places: tuple[_Place, ...]
    rows: npt.NDArray[np.intp]
    lands: npt.NDArray[np.intp]
    served: _Weighing
    spawn: FloatArray
    pull: FloatArray
    # 1 for the places whose breeding what draws and keeps them away scale (homes), else 0.
    pull_drawn: FloatArray
    drawn: _Weighing
    # The places with points that keep them away, and how those weigh them.
    shunning: npt.NDArray[np.intp]
    shunned: _Weighing


# The arrays Growth._stack lays out, left out of saves and laid out again as a game loads.
_STACKED = (
    "_rings",
    "_chances",
    "_lands",
    "_nearby_all",
    "_served_all",
    "_points_row",
    "_touched",
    "_land_of",
)


class Growth:
    """The grown buildings on one map, counted per cell, and the rule that grows them."""

    # The net change in each cell's count of each kind while changes are logged (log_changes),
    # set only for that while, so it is never saved with the game.
    _log: dict[tuple[Cell, BuildingKind], int] | None = None
    # Per kind and cell, how many months some of its buildings have starved on end, and the fewest
    # that starved in any of those months. None in saves from before buildings died out, which
    # start counting afresh.
    _starving: dict[BuildingKind, npt.NDArray[np.int32]] | None = None
    # How many buildings have died out since the game began.
    died_out = 0
    # The last year whose supply levels have put up what they order (_order); None before the
    # first.
    _ordered_year: int | None = None
    # The kinds supply levels have put up or found open, and the tiles that have ordered: a kind
    # of a tile's pool that opens later is put up for sure by the tile's next level (_order).
    _known: frozenset[BuildingKind] = frozenset()
    _ordering_tiles: frozenset[Tile] = frozenset()

    def __init__(
        self,
        constructions: Constructions,
        rule: GrowthRule = GROWTH,
        start_year: int = START_YEAR,
        history: History | None = None,
    ) -> None:
        self.constructions = constructions
        self.rule = rule
        self.start_year = start_year
        # What each year ended with (railroads.sim.stats).
        self.history = History() if history is None else history
        tile_map = constructions.tile_map
        grid = tile_map.grid
        self._grid = grid
        self._counts = {kind: np.zeros(grid.shape, dtype=np.int64) for kind in rule.points}
        for built in constructions:
            if isinstance(built, Building) and built.kind in self._counts:
                self._counts[built.kind][built.cell] += 1
        # How many buildings of each kind stand on the map.
        self._built = {kind: int(count.sum()) for kind, count in self._counts.items()}
        # How many buildings of any kind stand in each cell.
        self._occupied = sum(self._counts.values(), start=np.zeros(grid.shape, dtype=np.int64))
        self.towns = Towns(grid, tile_map.terrain == Terrain.RIVER)
        self.towns.settle(self.sending(), self.sending(of_the_land=False))
        # The cells last month's trade was worked out on.
        self._traded = np.zeros(0, dtype=np.intp)
        # Every cell's neighbourhood: the cells up to NEIGHBOURHOOD_STEPS away.
        self._rings = around(grid, NEIGHBOURHOOD_STEPS)
        # Each kind of points in every cell's whole neighbourhood, and in the cell and the cells
        # next to it only; the same, the cells past those next to it counted FAR_SHARE as much,
        # which is what draws and keeps away buildings weighs; and each cell's points of every
        # kind counted as served, times the square of how satisfied.
        self._nearby: dict[Channel, FloatArray] = {}
        self._nearer: dict[Channel, FloatArray] = {}
        self._weighed_sums: dict[Channel, FloatArray] = {}
        self._served: dict[Channel, FloatArray] = {}
        self._follow_channels()
        self.economy = Economy(tile_map)
        self._near = self.economy.neighbourhoods.index
        self._places = []
        everywhere = np.arange(grid.rows * grid.cols)
        # Ladders growing on the same land share its weights, and the cells it allows.
        lands: dict[int, tuple[Land, FloatArray, FlatIndices]] = {}
        surroundings = Surroundings(tile_map, everywhere, self._near)
        for ladder in rule.ladders:
            shared = lands.get(id(ladder.land))
            if shared is None or shared[0] is not ladder.land:
                weights = _unlocked(tile_map, everywhere, ladder.land.weights_in(surroundings))
                shared = lands[id(ladder.land)] = (
                    ladder.land,
                    weights,
                    np.flatnonzero(weights > 0),
                )
            _, land, cells = shared
            self._places.append(_Place(ladder, cells, land, np.empty(0)))
        self._stack()
        self._reckon_everywhere()
        for place in self._places:
            place.highest = float(place.chances.max())
        # The cells whose forest came or went in the last month.
        self.forests_changed: set[Cell] = set()
        self.last_trade: Trade | None = None
        # The share of its needs each cell's buildings get in a simulated game, standing in for
        # trains (railroads.sim.autoplay); NaN where trains decide.
        self.assumed_shares: FloatArray | None = None
        # Trains and their stations, once the player has any (railroads.sim.railway).
        self.railway: Railway | None = None
        # The one-off buildings this game may get (railroads.sim.novelties), rolled once a year.
        self.novelties: Novelties | None = None
        # What history does to this game (railroads.sim.happenings); None while the map grows its
        # history before play.
        self.happenings: Happenings | None = None
        # The buildings the player owns, the stations growth trades with, and the room it makes
        # (railroads.sim.ownership, railroads.sim.station_trade, railroads.sim.room).
        self.owners = Owners(self)
        # What every port gives, takes and ships (railroads.sim.ports).
        self.ports = Ports(self)
        self.ledger = Ledger()
        self.station_trade = StationTrade(self)
        self.room = Room(self)
        self._months = 0
        # The kinds standing on the map this month, worked out as asked for (_standing).
        self._stood: dict[BuildingKind, bool] = {}
        self._stood_month = -1
        self._land_cells = int((tile_map.terrain == Terrain.LAND).sum())
        if rule.trades:
            self.trade_goods()

    def _follow_channels(self) -> None:
        """Sums up around every cell each kind of points, and those of the kinds whose points some
        ladder's chances follow on their own (kind_channels), that it doesn't yet."""
        # The kinds on ladders that follow their own ladder's points, each to its ladder's first.
        self._kind_channel = kind_channels(self.rule)
        for channel in [*Points, *dict.fromkeys(self._kind_channel.values())]:
            if channel in self._nearby:
                continue
            points = self.points(channel)
            near = self._nearby[channel] = self._sum_around(points, self._rings.index)
            close = self._nearer[channel] = self._sum_around(points, self._rings.within(1))
            self._weighed_sums[channel] = (1 - FAR_SHARE) * close + FAR_SHARE * near
            self._served[channel] = np.zeros(self._grid.rows * self._grid.cols)

    def __getstate__(self) -> dict[str, object]:
        """What a saved game keeps of the growth: everything but each ladder's chances, which
        are worked out afresh from the rest as it loads (__setstate__) and would make over a
        quarter of a save."""
        state = dict(self.__dict__)
        for stacked in _STACKED:
            del state[stacked]
        state["_places"] = [replace(place, chances=np.empty(0)) for place in self._places]
        return state

    def __setstate__(self, state: dict[str, object]) -> None:
        self.__dict__.update(state)
        self._rings = around(self._grid, NEIGHBOURHOOD_STEPS)
        self._built = {kind: int(count.sum()) for kind, count in self._counts.items()}
        self.towns.founding = self.sending(of_the_land=False)
        self._follow_channels()
        self._stack()
        self._reckon_everywhere()

    def _stack(self) -> None:
        """Lays every ladder's chances, every land's weights and every kind of points nearby and
        served out as rows of one array each, the places and the dicts keeping views of their
        rows, so a building's points can change the chances of every ladder they touch at once
        (_reckon_touched)."""
        size = self._grid.rows * self._grid.cols
        self._chances = np.zeros((len(self._places), size))
        land_rows: dict[int, int] = {}
        lands: list[FloatArray] = []
        for place in self._places:
            if id(place.land) not in land_rows:
                land_rows[id(place.land)] = len(lands)
                lands.append(place.land)
        place_lands = [land_rows[id(place.land)] for place in self._places]
        self._lands = np.stack(lands) if lands else np.zeros((0, size))
        views = list(self._lands)
        for row, place in enumerate(self._places):
            place.land = views[place_lands[row]]
            place.chances = self._chances[row]
        kept: dict[int, tuple[Land, FloatArray]] = {}
        for place in self._places:
            kept.setdefault(id(place.ladder.land), (place.ladder.land, place.land))
        self._land_of = tuple(kept.values())
        kinds = list(self._nearby)
        self._nearby_all = np.stack(
            [
                *(self._nearby[points] for points in kinds),
                *(self._nearer[points] for points in kinds),
                *(self._weighed_sums[points] for points in kinds),
            ]
        ).reshape(3 * len(kinds), size)
        self._served_all = np.stack([self._served[points] for points in kinds])
        self._points_row = {points: at for at, points in enumerate(kinds)}
        self._close_row = len(kinds)
        for at, points in enumerate(kinds):
            self._nearby[points] = self._nearby_all[at].reshape(self._grid.shape)
            self._nearer[points] = self._nearby_all[len(kinds) + at].reshape(self._grid.shape)
            self._weighed_sums[points] = self._nearby_all[2 * len(kinds) + at].reshape(
                self._grid.shape
            )
            self._served[points] = self._served_all[at]
        breedings = [self._breeding(place) for place in self._places]
        draws = [self._terms(b.drawn_by, b.drawn_far) for b in breedings]
        shuns = [self._terms(b.shunned_by, b.shunned_far) for b in breedings]
        serves = [
            tuple((kinds.index(points), weight) for points, weight in self._served_by(b).items())
            for b in breedings
        ]
        self._touched = {}
        for points in kinds:
            picked = [
                row
                for row, b in enumerate(breedings)
                if any(
                    points in each
                    for each in (b.drawn_by, b.drawn_far, b.shunned_by, b.shunned_far)
                )
            ]
            shunning = [at for at, row in enumerate(picked) if shuns[row]]
            self._touched[points] = _Touched(
                places=tuple(self._places[row] for row in picked),
                rows=np.array(picked, dtype=np.intp),
                lands=np.array([place_lands[row] for row in picked], dtype=np.intp),
                served=_Weighing.of([serves[row] for row in picked]),
                spawn=np.array([[breedings[row].spawn] for row in picked]).reshape(-1, 1),
                pull=np.array([[breedings[row].pull] for row in picked]).reshape(-1, 1),
                pull_drawn=np.array([[float(breedings[row].pull_drawn)] for row in picked]).reshape(
                    -1, 1
                ),
                drawn=_Weighing.of([draws[row] for row in picked]),
                shunning=np.array(shunning, dtype=np.intp),
                shunned=_Weighing.of([shuns[picked[at]] for at in shunning]),
            )

    def _terms(
        self, near: Mapping[Channel, float], far: Mapping[Channel, float]
    ) -> tuple[tuple[int, float], ...]:
        """Points around weighed near (the cell and those next to it) and far (the ring past
        them) as rows of the stacked sums and their weights: the far weight on the whole
        neighbourhood, and what the near one is more on the cells close by."""
        terms: list[tuple[int, float]] = []
        for channel in dict.fromkeys([*near, *far]):
            row = self._points_row[channel]
            whole = far.get(channel, 0.0)
            close = near.get(channel, 0.0) - whole
            if whole == FAR_SHARE * near.get(channel, 0.0):
                terms.append((2 * self._close_row + row, near[channel]))
                continue
            if whole:
                terms.append((row, whole))
            if close:
                terms.append((self._close_row + row, close))
        return tuple(terms)

    def _weighed(self, terms: tuple[tuple[int, float], ...], cells: object) -> FloatArray:
        """The points around these cells weighed by `terms` (_terms)."""
        weights = np.array([weight for _, weight in terms])
        rows = np.array([row for row, _ in terms], dtype=np.intp)
        if isinstance(cells, slice):
            return weights @ self._nearby_all[rows]
        return weights @ self._nearby_all[rows[:, None], cells]

    def big_parts(self) -> list[object]:
        """What of the growth takes longest to pickle (railroads.sim.game.Game.big_parts)."""
        return [
            self._counts,
            self.economy,
            *([] if self.last_trade is None else self.last_trade.big_parts()),
            self.last_trade,
            self.ledger,
            self._starving,
            [place.land for place in self._places],
            [place.cells for place in self._places],
        ]

    def trade_goods(self) -> set[Cell]:
        """Pulls down farms that towns have crowded out, lets stations hand out a month of goods,
        raises buildings with enough people around them and counts what the served buildings add
        to every ladder's chances; returns the cells whose buildings changed."""
        return finish(self._trade_steps())

    def constructions_in(self, cells: npt.NDArray[np.intp]) -> npt.NDArray[np.intp]:
        """Those of these flat cells that anything is built in, in order."""
        return np.sort(cells[self._occupied.ravel()[cells] > 0])

    def _trade_steps(self) -> Steps[set[Cell]]:
        """trade_goods in steps: before and as the economy trades, and between the parts of
        settling what it traded."""
        changed = self._crowd_out()
        self.economy.year = self.year
        self.economy.bonus_per_good = BONUS_PER_GOOD
        if self.railway is not None:
            self.railway.station_trade = self.station_trade
        self.ports.sync()
        yield
        self.last_trade = yield from self.economy.trade_steps(
            {kind: count for kind, count in self._counts.items() if self._built[kind]},
            self.station_trade.orders(),
            np.flatnonzero(self._occupied),
            self.owners.first_for_stations(),
            self.ports.begin_month(),
        )
        yield
        self.ports.settle(self.last_trade)
        yield
        self.ledger.record(self.last_trade, max(0, self._months - 1), self.year)
        yield
        yield from self.station_trade.settle_steps(self.last_trade)
        self.station_trade.update_reach()
        yield
        changed |= self._die_out(self.last_trade)
        yield
        changed |= self._raise_buildings()
        yield
        yield from self._count_served(self.last_trade)
        for place, highest in zip(self._places, self._chances.max(axis=1).tolist(), strict=True):
            place.highest = highest
        return changed

    def starving(self, trade: Trade, kind: BuildingKind) -> npt.NDArray[np.int64]:
        """How many buildings of a kind starve in each cell traded on: what arrives is shared
        equally among them, so they starve all together, and only when none of it arrives and,
        for processors, their stockpile is empty too, so one that lacks one of its inputs lives
        on what it holds of the others. In a simulated game, cells the stand-in serves have the
        share it assumes."""
        count = self._counts[kind].ravel()[trade.cells]
        wanted = trade.needed[kind] + trade.could_make[kind]
        share = trade.share((kind,))
        if self.assumed_shares is not None:
            assumed = self.assumed_shares[trade.cells]
            share = np.where(np.isnan(assumed), share, assumed)
        starving = (wanted > 0) & (share <= 0.0) & ~self._stocked(kind, trade.cells)
        return np.where(starving, count, 0)

    def _stocked(self, kind: BuildingKind, cells: npt.NDArray[np.intp]) -> npt.NDArray[np.bool_]:
        """Whether the processors of a kind in each of these cells hold any of their main inputs,
        waiting for the rest; what only boosts them keeps none of them alive."""
        held = np.zeros(cells.size, dtype=np.bool_)
        recipe = RECIPES.get(kind)
        if recipe is None:
            return held
        mains = takes_of(kind, recipe, self.year)
        for (stocked, need), stock in self.economy.stock.items():
            if stocked == kind and need in mains:
                held |= stock[cells] > EPSILON
        return held

    def _die_out(self, trade: Trade) -> set[Cell]:
        """Counts the months buildings of each kind have starved in each cell, and pulls down as
        many as starved all through the months they last (dies_after); returns the cells they
        stood in."""
        if self._starving is None:
            self._starving = {}
        months = self.rule.trade_every_months
        dead: list[tuple[int, BuildingKind, int]] = []
        for kind in trade.got:
            if kind in UNDYING:
                continue
            starving = self.starving(trade, kind)
            counted = self._starving.get(kind)
            if not starving.any():
                if counted is not None:
                    counted[:, trade.cells] = 0
                continue
            if counted is None:
                counted = self._starving[kind] = np.zeros((2, self._occupied.size), dtype=np.int32)
            streak, fewest = counted[:, trade.cells]
            fewest = np.where(streak > 0, np.minimum(fewest, starving), starving)
            streak = np.where(starving > 0, streak + months, 0)
            dying = streak >= dies_after(kind)
            dead += [
                (int(index), kind, int(gone))
                for index, gone in zip(trade.cells[dying], fewest[dying], strict=True)
            ]
            streak[dying] = 0
            counted[0, trade.cells] = streak
            counted[1, trade.cells] = np.where(streak > 0, fewest, 0)
        changed: set[Cell] = set()
        for index, kind, gone in dead:
            cell = divmod(index, self._grid.cols)
            self._pull_down(cell, kind, gone)
            self.died_out += gone
            changed.add(cell)
        return changed

    def _count_served(self, trade: Trade) -> Steps[None]:
        """Works out, in two steps, each cell's served points of every kind, and what they add to the chances:
        in the cells traded on, and the cells traded on last month that have no buildings now."""
        served = {channel: np.zeros(trade.cells.size) for channel in self._served}
        assumed = None if self.assumed_shares is None else self.assumed_shares[trade.cells]
        for kind in trade.got:
            bonus = trade.bonus.get(kind)
            got_any = trade.done((kind,)).any() or (bonus is not None and bonus.any())
            if not got_any and assumed is None:
                continue
            share = trade.share((kind,), empty=0.0)
            if assumed is not None:
                share = np.where(np.isnan(assumed), share, assumed)
            count = self._counts[kind].ravel()[trade.cells].astype(np.float64)
            channel = self._kind_channel.get(kind)
            for at, (points, value) in enumerate(gives(kind, self.rule.points)):
                given = np.maximum(share, 0.0) ** 2 * value * count
                served[points] += given
                if channel is not None and at == 0:
                    served[channel] += given
        yield
        emptied = np.setdiff1d(self._traded, trade.cells, assume_unique=True)
        self._traded = trade.cells
        moved_cells: dict[Channel, npt.NDArray[np.intp]] = {}
        every = np.concatenate([trade.cells, emptied])
        none_left = np.zeros(emptied.size)
        for points, here in served.items():
            old = self._served[points]
            now = np.concatenate([here, none_left])
            moved = now != old[every]
            if not moved.any():
                continue
            cells = every[moved]
            old[cells] = now[moved]
            moved_cells[points] = cells
        if not moved_cells:
            return
        for place in self._places:
            by = self._served_by(self._breeding(place))
            parts = [cells for points, cells in moved_cells.items() if points in by]
            if parts:
                self._reckon(
                    place, parts[0] if len(parts) == 1 else np.unique(np.concatenate(parts))
                )

    @property
    def year(self) -> int:
        return self.start_year + self._months // MONTHS_PER_YEAR

    @property
    def months(self) -> int:
        """How many months have passed since start_year began."""
        return self._months

    @property
    def grid(self) -> Grid:
        return self._grid

    @property
    def counts(self) -> Mapping[BuildingKind, IntArray]:
        """How many grown buildings of each kind stand in each cell."""
        return self._counts

    @property
    def near(self) -> FlatIndices:
        """Every cell's neighbours as flat indices (railroads.sim.reach.Neighbourhoods)."""
        return self._near

    def _raise_buildings(self) -> set[Cell]:
        """Turns buildings into the next kind on their ladder wherever enough people have come
        to live around them, the most crowded first and at most one step at a time."""
        changed: set[Cell] = set()
        for ladder in self.rule.ladders:
            for small, big in reversed(list(pairwise(ladder.kinds))):
                rise = ladder.rises.get(small)
                if rise is None or not self._built[small] or (rise.only_one and self._built[big]):
                    continue
                people = self._nearby[Points.POPULATION]
                ready = np.argwhere((self._counts[small] > 0) & (people >= rise.people)).tolist()
                ready.sort(key=lambda at: -int(people[*at]))
                for row, col in ready[:1] if rise.only_one else ready:
                    cell = (row, col)
                    around = [cell, *self._grid.neighbours(*cell)]
                    changed |= self._replace(cell, around, [(small, 1)], big) or set()
        return changed

    def take_down(self, building: Building) -> int:
        """Pulls a building down, the player's too; returns how many shares of it they owned."""
        owned = self.owners.lose(building.cell, building.kind, 1)
        self.constructions.remove(building)
        if building.kind in self._counts:
            self.add(building.cell, building.kind, -1)
        return owned

    def _pull_down(self, cell: Cell, kind: BuildingKind, many: int) -> int:
        """Pulls down this many buildings of a kind in a cell, the player's last; returns how
        many shares of them the player owned."""
        owned = self.owners.lose(cell, kind, many)
        for _ in range(many):
            self.constructions.remove(Building(cell, kind))
        self.add(cell, kind, -many)
        return owned

    def _crowd_out(self) -> set[Cell]:
        """Pulls down the fields towns have grown over: the first kind of every ladder, of the
        game's or this growth's own, that grows only where fewer people live around than its
        crowded_at."""
        changed: set[Cell] = set()
        people = self._nearby[Points.POPULATION]
        crowded_at = {
            ladder.kinds[0]: ladder.crowded_at
            for ladder in (*LADDERS, *self.rule.ladders)
            if ladder.crowded_at is not None
        }
        rows, cols = np.divmod(np.flatnonzero(self._occupied), self._grid.cols)
        for kind, most in crowded_at.items():
            fields = self._counts.get(kind)
            if fields is None or not self._built[kind]:
                continue
            crowded = (fields[rows, cols] > 0) & (people[rows, cols] >= most)
            for row, col in zip(rows[crowded].tolist(), cols[crowded].tolist(), strict=True):
                self._pull_down((row, col), kind, int(fields[row, col]))
                changed.add((row, col))
        return changed

    def _breeding(self, place: _Place) -> Breeding:
        return breeding_of(place.ladder, self.rule.points)

    @staticmethod
    def _served_by(breeding: Breeding) -> Mapping[Channel, float]:
        return breeding.served_by or {breeding.own: 1.0}

    def _served_in(self, breeding: Breeding, cells: npt.NDArray[np.intp] | slice) -> FloatArray:
        """The served points a ladder breeds by in these cells, each times its weight."""
        return sum(
            weight * self._served[channel][cells]
            for channel, weight in self._served_by(breeding).items()
        )

    def _reckon(
        self,
        place: _Place,
        cells: npt.NDArray[np.intp],
        kept: dict[tuple[tuple[int, float], ...], FloatArray] | None = None,
    ) -> None:
        """Works out the ladder's chances in these cells afresh; `kept` holds the doublings of
        what draws ladders there worked out already, for ladders drawn alike in the same cells."""
        breeding = self._breeding(place)
        drawn = self._terms(breeding.drawn_by, breeding.drawn_far)
        doublings = None if kept is None else kept.get(drawn)
        if doublings is None:
            doublings = np.log2(1 + self._weighed(drawn, cells))
            if kept is not None:
                kept[drawn] = doublings
        served = self._served_in(breeding, cells)
        shunned = self._terms(breeding.shunned_by, breeding.shunned_far)
        place.chances[cells] = _on_land(
            breeding.spawn * (1 + doublings),
            breeding.pull * served * (doublings if breeding.pull_drawn else 1.0),
            place.land[cells],
            _kept_away(self._weighed(shunned, cells)) if shunned else 1.0,
        )

    def _reckon_everywhere(self) -> None:
        """Works out every ladder's chances in every cell afresh, as _reckon does, the doublings
        of what draws them once for all the ladders drawn alike."""
        doublings: dict[tuple[tuple[int, float], ...], FloatArray] = {}
        everywhere = slice(None)
        for place in self._places:
            breeding = self._breeding(place)
            drawn = self._terms(breeding.drawn_by, breeding.drawn_far)
            if drawn not in doublings:
                doublings[drawn] = np.log2(1 + self._weighed(drawn, everywhere))
            served = self._served_in(breeding, everywhere)
            shunned = self._terms(breeding.shunned_by, breeding.shunned_far)
            place.chances[:] = _on_land(
                breeding.spawn * (1 + doublings[drawn]),
                breeding.pull * served * (doublings[drawn] if breeding.pull_drawn else 1.0),
                place.land,
                _kept_away(self._weighed(shunned, everywhere)) if shunned else 1.0,
            )

    def land(self, land: Land, cells: npt.NDArray[np.intp]) -> FloatArray:
        """The weights of these flat cells for a land (railroads.sim.surroundings.Land.weights), as
        kept up to date for the ladders growing on it."""
        for kept, weights in self._land_of:
            if kept is land:
                return weights[cells]
        return land.weights(self.constructions.tile_map, cells, self._near)

    def satisfaction(self) -> npt.NDArray[np.int8]:
        """How satisfied each cell's buildings are on the whole, or -1 where none trade."""
        if self.last_trade is None:
            return np.full(self._grid.shape, -1, dtype=np.int8)
        levels = np.full(self._grid.rows * self._grid.cols, -1, dtype=np.int8)
        everything = tuple(self.last_trade.got)
        trading = self.last_trade.wanted(everything) > 0
        levels[self.last_trade.cells[trading]] = self.last_trade.levels()[trading]
        if self.assumed_shares is not None:
            cells = self.last_trade.cells[trading]
            assumed = self.assumed_shares[cells]
            given = ~np.isnan(assumed)
            levels[cells[given]] = levels_of(assumed[given])
        return levels.reshape(self._grid.shape)

    def stars(self, kind: BuildingKind) -> int:
        """How high a kind stands on its ladder: 1 for the first kind, 2 for the next..."""
        if kind == BuildingKind.SKYSCRAPER:
            return SKYSCRAPER_STARS
        ladder = ladder_of(kind, self.rule.ladders)
        return 1 if ladder is None else ladder.kinds.index(kind) + 1

    def build(self, building: Building) -> None:
        """Puts up a building no ladder grew, counted like any other."""
        self.constructions.build(building)
        self.add(building.cell, building.kind, 1)

    def count(self, kind: BuildingKind) -> IntArray:
        """How many grown buildings of a kind stand in each cell."""
        return self._counts[kind]

    def points(self, points: Channel = Points.POPULATION) -> IntArray:
        """Each cell's points of one kind, or the points the buildings of one ladder give."""
        total = np.zeros(self._grid.shape, dtype=np.int64)
        for kind, count in self._counts.items():
            for at, (given, value) in enumerate(gives(kind, self.rule.points)):
                if given == points or (at == 0 and self._kind_channel.get(kind) == points):
                    total += value * count
        return total

    def sending(self, of_the_land: bool = True) -> FloatArray:
        """The passengers each cell's buildings send a month, with or without those of the land's
        own (railroads.sim.ladders OF_THE_LAND)."""
        total = np.zeros(self._grid.shape, dtype=np.float64)
        for kind, count in self._counts.items():
            if kind in OF_THE_LAND and not of_the_land:
                continue
            per = sum(
                PASSENGERS_PER_POINT.get(given, 0) * value
                for given, value in gives(kind, self.rule.points)
            )
            if per:
                total += per * count
        return total

    def population(self) -> int:
        """The population points of the whole map."""
        return sum(value * self._built[kind] for kind, value in _people_given(self.rule.points))

    def nearby(self, points: Channel = Points.POPULATION) -> IntArray:
        """The points of one kind, or of one ladder, in each cell's neighbourhood."""
        return self._nearby[points]

    def served(self, points: Channel) -> FloatArray:
        """Each flat cell's served points of one kind, or of one ladder: its buildings' points
        times how satisfied they were in the last month of trade, up to twice them."""
        return self._served[points]

    def chances(self, ladder: Ladder = TOWNS) -> FloatArray:
        """Each cell's chance of a turn on the ladder this month, the player's buildings of its
        kinds raising it (Owners.chance_factor)."""
        place = self._place_of(ladder)
        cells = np.arange(place.chances.size)
        factor = self.owners.chance_factor(ladder.kinds)
        chances = place.chances if factor is None else place.chances * factor
        return np.where(self._meets_needs(place, cells), chances, 0.0).reshape(self._grid.shape)

    def land_weights(self, ladder: Ladder) -> FloatArray:
        """Each flat cell's weight for the ladder's land, none on land the player has not bought."""
        return self._place_of(ladder).land

    @property
    def land_cells(self) -> int:
        """How many cells of the map are land."""
        return self._land_cells

    def _place_of(self, ladder: Ladder) -> _Place:
        for place in self._places:
            if place.ladder is ladder:
                return place
        return next(place for place in self._places if place.ladder.kinds == ladder.kinds)

    def month(self, rng: np.random.Generator) -> set[Cell]:
        """Grows one month; returns the cells whose buildings changed."""
        return finish(self.month_steps(rng))

    def month_steps(self, rng: np.random.Generator, months: int = 1) -> Steps[set[Cell]]:
        """Grows one month, or this many months at once, in a few steps, which a caller can
        spread over frames; nothing else may change the game between them. Over many months each
        ladder's chances count that many times over, and a cell may take several turns. Returns
        the cells whose buildings changed."""
        before = self._months
        self._months += months

        def reached(every: int) -> bool:
            return self._months // every > before // every

        stations = 0 if self.railway is None else len(self.railway.stations())
        year = MONTHS_PER_YEAR
        for month in range((before // year + 1) * year, self._months + 1, year):
            self.history.close_year(
                self.start_year + month // year - 1, stations, self.population()
            )
            if self.railway is not None:
                self.railway.new_year(self.start_year + month // year)
        changed: set[Cell] = set()
        self.forests_changed = set()
        if self.rule.trades and reached(self.rule.trade_every_months):
            changed = yield from self._trade_steps()
            yield
        if self.novelties is not None and reached(MONTHS_PER_YEAR):
            changed |= self.novelties.year(self, rng)
        if reached(MONTHS_PER_YEAR):
            changed |= build_power_plants(self)
            yield
            changed |= self._order(rng)
            yield
            changed |= self._top_up(rng)
            yield
        if self.happenings is not None:
            changed |= self.happenings.months(self, before + 1, self._months, rng)
        every = self.rule.forests_every_months
        if self.rule.forests is not None and reached(every):
            changed |= change_forests(self, self.rule.forests, every, rng)
            yield
        turns: list[tuple[int, Ladder]] = []
        growing = [
            place
            for place in self._places
            if ladder_open(place.ladder, self.year) and place.cells.size and place.highest > 0
        ]
        thin = [place for place in growing if place.highest <= THINNING_UP_TO and months == 1]
        tries = dict(
            zip(
                map(id, thin),
                rng.binomial([p.cells.size for p in thin], [p.highest for p in thin]).tolist(),
                strict=True,
            )
        )
        war = military_growth(self.year)
        for place in growing:
            if war > 1 and place.ladder.kinds == MILITARY.kinds:
                hits = self._hits(place, rng, None, months * war)
                turns += [(index, place.ladder) for index in hits.tolist()]
                continue
            factor = self.owners.chance_factor(place.ladder.kinds)
            if factor is not None:
                hits = self._hits(place, rng, None, months, factor)
                turns += [(index, place.ladder) for index in hits.tolist()]
                continue
            drawn = tries.get(id(place))
            if drawn == 0:
                continue
            hits = self._hits(place, rng, drawn, months)
            turns += [(index, place.ladder) for index in hits.tolist()]
        for turn in rng.permutation(len(turns)).tolist():
            index, ladder = turns[turn]
            changed |= self._turn(divmod(index, self._grid.cols), ladder, rng)
        return changed

    def reweigh_land(self, changed_cells: FlatIndices) -> None:
        """Weighs the land again wherever forests came or went, and the cells beside them for
        ladders that care about forest nearby."""
        tile_map = self.constructions.tile_map
        around = self._near[:, changed_cells].ravel()
        beside = np.unique(np.concatenate([changed_cells, around[around < self._near.shape[1]]]))
        own = np.unique(changed_cells)
        sharing: dict[int, list[_Place]] = {}
        for place in self._places:
            if place.ladder.land.on_vegetation:
                sharing.setdefault(id(place.land), []).append(place)
        surroundings: dict[bool, Surroundings] = {}
        for places in sharing.values():
            first = places[0]
            nearby = first.ladder.land.on_forest_nearby
            touched = beside if nearby else own
            if nearby not in surroundings:
                surroundings[nearby] = Surroundings(tile_map, touched, self._near)
            land = _unlocked(tile_map, touched, first.ladder.land.weights_in(surroundings[nearby]))
            differs = land != first.land[touched]
            if not differs.any():
                continue
            cells, land = touched[differs], land[differs]
            was = first.land[cells] > 0
            first.land[cells] = land
            allowed = _allowed(first.cells, cells[(land > 0) & ~was], first.land)
            doublings: dict[tuple[tuple[int, float], ...], FloatArray] = {}
            for place in places:
                place.cells = allowed
                self._reckon(place, cells, doublings)
                place.highest = max(place.highest, float(place.chances[cells].max()))

    def run(self, months: int, rng: np.random.Generator, step: int = 1) -> None:
        """Grows these many months, `step` months at a time and what is left at the end."""
        for _ in range(months // step):
            finish(self.month_steps(rng, step))
        if months % step:
            finish(self.month_steps(rng, months % step))

    def _hits(
        self,
        place: _Place,
        rng: np.random.Generator,
        tries: int | None = None,
        months: int = 1,
        factor: FloatArray | None = None,
    ) -> npt.NDArray[np.intp]:
        """The cells that take a turn on the ladder this month. With small chances, cells are
        drawn as if all had the highest chance and each kept by how its own compares, so a month
        costs what grows rather than the size of the map: `tries` of them, if already drawn
        for every ladder at once. Over many months, a cell is drawn as many times as it takes
        turns, on average its chance times the months. `factor` multiplies each flat cell's
        chance, as the player's buildings do (Owners.chance_factor)."""
        cells = place.cells
        if not cells.size:
            return cells
        chances = place.chances if factor is None else place.chances * factor
        highest = place.highest * (1.0 if factor is None else float(factor[cells].max()))
        if highest <= 0:
            return cells[:0]
        if months > 1:
            tried = cells[rng.integers(0, cells.size, rng.poisson(cells.size * highest * months))]
            drawn = tried[rng.random(tried.size) * highest < chances[tried]]
        elif highest > THINNING_UP_TO:
            drawn = cells[rng.random(cells.size, dtype=np.float32) < chances[cells]]
        else:
            if tries is None:
                tries = int(rng.binomial(cells.size, highest))
            if not tries:
                return cells[:0]
            tried = np.unique(cells[rng.integers(0, cells.size, tries)])
            drawn = tried[rng.random(tried.size) * highest < chances[tried]]
        if not drawn.size or not (place.ladder.needs or place.ladder.crowded_at is not None):
            return drawn
        return drawn[self._meets_needs(place, drawn)]

    def _meets_needs(self, place: _Place, cells: npt.NDArray[np.intp]) -> npt.NDArray[np.bool_]:
        meets = np.ones(cells.size, dtype=bool)
        for points, needed in place.ladder.needs.items():
            meets &= self._nearby[points].ravel()[cells] >= needed
        if place.ladder.crowded_at is not None:
            meets &= self._nearby[Points.POPULATION].ravel()[cells] < place.ladder.crowded_at
        return meets

    def _turn(self, cell: Cell, ladder: Ladder, rng: np.random.Generator) -> set[Cell]:
        """Puts up the ladder's first kind on a turn in this cell, in it or close by
        (Room.scatter). A cell holding as many as it may takes no turn, but a clay or sand pit
        (railroads.sim.breeding.PITS) breeds into the cells beside its own. Returns the cells
        that changed."""
        allows = self._open_around if ladder.kinds[0] in PITS else self.ladder_allows
        if (
            ladder.land_cells_each is not None
            and self.as_many_as_first(ladder) >= self._land_cells // ladder.land_cells_each
        ):
            return set()
        if not allows(ladder, cell):
            return set()
        if not self.inputs_on_map(ladder):
            return set()
        placed = self.room.scatter(cell, ladder, rng)
        for near in list(placed):
            placed |= self._merged_after(near, ladder, ladder.kinds[0])
        return placed

    def _merged_after(self, cell: Cell, ladder: Ladder, kind: BuildingKind) -> set[Cell]:
        """Once a building of a kind on a ladder has come up in a cell, however it came up: if
        enough of that kind now stand around it, it and they make the next size up, as many
        pulled down as the merge says, and so on up from where it went up while each next size
        has enough; returns the cells that changed."""
        changed: set[Cell] = set()
        step = self._merge_step(cell, ladder, kind)
        while step is not None:
            merged, ladder, kind, cell = step
            changed |= merged
            step = self._merge_step(cell, ladder, kind)
        return changed

    def _merge_step(
        self, cell: Cell, ladder: Ladder, kind: BuildingKind
    ) -> tuple[set[Cell], Ladder, BuildingKind, Cell] | None:
        """One step of _merged_after: a skyscraper among SKYSCRAPER_FLATS blocks of flats, or
        what a kind merges into, the next kind on its ladder or the one its merge names, where
        as many as the merge needs stand around; a works goes up in the cell best suited to it
        of those holding the works it merges from (_best_suited). The cells that changed, the
        ladder and kind put up and its cell, or None."""
        neighbourhood = self.neighbourhood(cell)
        if kind == BuildingKind.FLATS and ladder.skyscrapers:
            built = self._skyscraper(cell, neighbourhood, ladder)
            return None if built is None else (built, ladder, BuildingKind.SKYSCRAPER, cell)
        merge = ladder.merges.get(kind)
        if merge is None:
            return None
        big = merge.into or ladder.kinds[ladder.kinds.index(kind) + 1]
        into = ladder if big in ladder.kinds else ladder_of(big, self.rule.ladders)
        if into is None:
            return None
        area = neighbourhood if self._houses_people(big) else self._merge_area(cell)
        if self._around(kind, area) < merge.needed:
            return None
        if into.one_per_cell and self._held_after(into, cell, kind, merge.pulled_down):
            return None
        if self._houses_people(big):
            merged = self._gather_into(cell, ladder.kinds[: ladder.kinds.index(big)], big)
            return None if merged is None else (merged, into, big, cell)
        for site in self._best_suited(into, [near for near in area if self._counts[kind][near]]):
            others = [near for near in area if near != site]
            merged = self._replace(site, [site, *others], [(kind, merge.pulled_down)], big)
            if merged is not None:
                return merged, into, big, site
        return None

    def _best_suited(self, ladder: Ladder, cells: list[Cell]) -> list[Cell]:
        """These cells, the one where a ladder's buildings are likeliest to come up first: by the
        land, what draws them and what keeps them away, never by how its own breed; as they are
        where the ladder does not grow here."""
        place = next((place for place in self._places if place.ladder == ladder), None)
        if place is None:
            return cells
        flat = np.array([row * self._grid.cols + col for row, col in cells], dtype=np.intp)
        coming = self._coming_up(place, flat)
        return [cells[at] for at in np.argsort(-coming, kind="stable").tolist()]

    def _coming_up(self, place: _Place, cells: npt.NDArray[np.intp]) -> FloatArray:
        """A ladder's chance of a building first coming up in these cells, without breeding: its
        base by the land, raised by what draws it and cut by what keeps it away."""
        breeding = self._breeding(place)
        drawing = self._weighed(self._terms(breeding.drawn_by, breeding.drawn_far), cells)
        shunned = self._terms(breeding.shunned_by, breeding.shunned_far)
        return _on_land(
            breeding.spawn * (1 + np.log2(1 + drawing)),
            np.zeros(cells.size),
            place.land[cells],
            _kept_away(self._weighed(shunned, cells)) if shunned else 1.0,
        )

    def least_of(self, ladder: Ladder) -> int:
        """The fewest of a ladder's first kind the map keeps once it has opened: KEY_LEAST for
        the land of a key building, one of anything that opens in some year, else none."""
        kind = ladder.kinds[0]
        if kind in KEY_BUILDINGS:
            return max(1, round(KEY_LEAST * self._land_cells / REFERENCE_LAND))
        opens_later = ladder.from_year > 0 or kind_era(kind) > 1 or kind in KIND_OPENED_BY
        return 1 if opens_later and kind not in ONE_OFFS else 0

    def _top_up(self, rng: np.random.Generator) -> set[Cell]:
        """Puts up one more of the first kind of every opened ladder below its least, in its
        likeliest cell, merging up with its kind around it (_merged_after); returns the cells
        that changed."""
        changed: set[Cell] = set()
        for place in self._places:
            ladder = place.ladder
            if not ladder_open(ladder, self.year):
                continue
            if self.rule.top_ups is not None and ladder.kinds[0] not in self.rule.top_ups:
                continue
            if self.as_many_as_first(ladder) >= self.least_of(ladder):
                continue
            if not self.inputs_on_map(ladder):
                continue
            cell = self._drawn(place, rng)
            if cell is None:
                continue
            kind = ladder.kinds[0]
            self.constructions.build(Building(cell, kind))
            self.add(cell, kind, 1)
            changed.add(cell)
            changed |= self._merged_after(cell, ladder, kind)
        return changed

    def _order(self, rng: np.random.Generator) -> set[Cell]:
        """Puts up what every supply level a tile went up since the last time asked orders
        (railroads.sim.tiles.SUPPLY_ORDERS), level by level, or closes what it closes; returns
        the cells that changed."""
        last = self.year - 1 if self._ordered_year is None else self._ordered_year
        self._ordered_year = self.year
        changed: set[Cell] = set()
        for year in range(last + 1, self.year + 1):
            before, after = of_year(year - 1).supply, of_year(year).supply
            for tile, level in after.items():
                for reached in range(before.get(tile, level) + 1, level + 1):
                    orders = SUPPLY_ORDERS[tile]
                    changed |= self._put_up(tile, orders.draws(reached), orders.big, rng)
                    changed |= self._close(orders.pool, orders.closing(reached), rng)
        return changed

    def _put_up(self, tile: Tile, many: int, big: bool, rng: np.random.Generator) -> set[Cell]:
        """Puts up `many` buildings of a supply tile's pool: first a kind of it that has opened
        since its last level, for sure, then the rest drawn by their odds
        (railroads.sim.tiles.Orders), in a cell drawn by its chances there. The kinds that can't
        come up leave their odds to the others. With `big`, a kind that has a big works comes up
        as one big works, or two small ones where none fits. On land bought, each comes up only
        at the rule's share (GrowthRule.orders_share). Returns the cells that changed."""
        orders = SUPPLY_ORDERS[tile]
        places = self._orderable_of(tile)
        changed: set[Cell] = set()
        if tile not in self._ordering_tiles:
            self._ordering_tiles |= {tile}
            self._known |= set(places)
        for kind in [kind for kind in places if kind not in self._known]:
            if many == 0:
                break
            put = self._ordered(kind, places[kind], big, rng)
            if put is not None:
                many -= 1
                changed |= put
        while many > 0 and places:
            shares = orders.shares(places)
            kind = list(shares)[int(rng.choice(len(shares), p=list(shares.values())))]
            put = self._ordered(kind, places[kind], big, rng)
            if put is None:
                del places[kind]
                continue
            many -= 1
            changed |= put
        return changed

    def _orderable_of(self, tile: Tile) -> dict[BuildingKind, _Place | None]:
        """The kinds of a supply tile's pool that can come up now, each with its ladder's place;
        power plants, which stand on none, with None."""
        places: dict[BuildingKind, _Place | None] = {}
        for kind in SUPPLY_ORDERS[tile].pool:
            if kind in PLANT_FUEL:
                if plant_orderable(self, kind):
                    places[kind] = None
            elif (place := self._orderable(kind)) is not None:
                places[kind] = place
        return places

    def order_shares(self, tile: Tile) -> dict[BuildingKind, float]:
        """The share of a supply tile's draws each kind of its pool has on this map now, the
        likeliest first and those that can't come up last, at nothing."""
        orders = SUPPLY_ORDERS[tile]
        shares = orders.shares(self._orderable_of(tile))
        return {
            kind: shares.get(kind, 0.0)
            for kind in sorted(orders.pool, key=lambda kind: -shares.get(kind, 0.0))
        }

    def _ordered(
        self, kind: BuildingKind, place: _Place | None, big: bool, rng: np.random.Generator
    ) -> set[Cell] | None:
        """Puts up a building a supply level ordered where it is likeliest, or with `big` its big
        works where one fits and else two of it; a power plant, with no `place`, where
        railroads.sim.power_plants puts it; on land bought each only at the rule's share.
        Returns the cells that changed, or None if there was no room for it."""
        if place is None:
            site = order_plant(self, kind)
            if site is None:
                return None
            self._known |= {kind}
            if rng.random() >= self.rule.orders_share:
                return set()
            self.build(Building(site, kind))
            return {site}
        grown = MERGED[kind][0] if big and kind in MERGED else None
        cell = None if grown is None else self._drawn(place, rng, grown)
        if cell is not None:
            return self._put(kind, [(cell, grown)], rng)
        put: list[tuple[Cell, BuildingKind]] = []
        changed: set[Cell] = set()
        for _ in range(1 if grown is None else 2):
            drawn = self._drawn(place, rng)
            if drawn is not None:
                put.append((drawn, kind))
                changed |= self._put(kind, put[-1:], rng)
        return changed if put else None

    def _put(
        self, kind: BuildingKind, put: list[tuple[Cell, BuildingKind]], rng: np.random.Generator
    ) -> set[Cell]:
        """Puts up what a supply level ordered of a kind in the cells drawn for it, each only at
        the rule's share, merging up with its kind around it (_merged_after); returns the cells
        that changed."""
        self._known |= {kind}
        ladder = next(place.ladder for place in self._places if place.ladder.kinds[0] == kind)
        changed: set[Cell] = set()
        for cell, built in put:
            if rng.random() >= self.rule.orders_share:
                continue
            self.constructions.build(Building(cell, built))
            self.add(cell, built, 1)
            changed.add(cell)
            changed |= self._merged_after(cell, ladder, built)
        return changed

    def _close(
        self, pool: tuple[BuildingKind, ...], many: int, rng: np.random.Generator
    ) -> set[Cell]:
        """Closes `many` buildings of a supply tile's pool, picked at random, the player's last
        in their cells; returns the cells that changed."""
        changed: set[Cell] = set()
        for _ in range(many):
            standing = [
                (kind, index)
                for kind in dict.fromkeys(pool)
                if kind in self._counts
                for index in np.flatnonzero(self._counts[kind]).tolist()
            ]
            if not standing:
                break
            kind, index = standing[int(rng.integers(len(standing)))]
            cell = divmod(index, self._grid.cols)
            self._pull_down(cell, kind, 1)
            changed.add(cell)
        return changed

    def _orderable(self, kind: BuildingKind) -> _Place | None:
        """Where a kind a supply level orders can come up now: its ladder's place, if the ladder
        has opened, the map makes its main inputs and no event has ended its orders."""
        place = next((p for p in self._places if p.ladder.kinds[0] == kind), None)
        if place is None or not place.cells.size or orders_ended(kind, self.year):
            return None
        if not ladder_open(place.ladder, self.year) or not self.inputs_on_map(place.ladder):
            return None
        return place

    def _drawn(
        self, place: _Place, rng: np.random.Generator, kind: BuildingKind | None = None
    ) -> Cell | None:
        """A cell a ladder's next building, or a building of another of its kinds, can go up in,
        drawn at random weighted by its chance of first coming up there (_coming_up), so that
        what is put up does not follow the buildings that breed; for a key building where none
        is likely, any cell it could stand on, picked at random."""
        ladder = place.ladder
        cells = place.cells[place.chances[place.cells] > 0]
        if cells.size and (ladder.needs or ladder.crowded_at is not None):
            cells = cells[self._meets_needs(place, cells)]
        weights = self._coming_up(place, cells)
        if not weights.sum():
            weights = place.chances[cells].astype(np.float64)
        cells, weights = cells[weights > 0], weights[weights > 0]
        drawn = cells[:0]
        if cells.size:
            drawn = rng.choice(
                cells, min(DRAWN_TRIED, cells.size), replace=False, p=weights / weights.sum()
            )
        for index in drawn.tolist():
            cell = divmod(index, self._grid.cols)
            if self.fits(ladder, cell, kind):
                return cell
        if ladder.kinds[0] not in KEY_BUILDINGS:
            return None
        anywhere = place.cells if place.cells.size else self._open_cells()
        for index in rng.choice(anywhere, min(ANYWHERE_TRIED, anywhere.size), replace=False):
            cell = divmod(int(index), self._grid.cols)
            if self.constructions.tile_map.terrain[cell] == Terrain.LAND and self.fits(
                ladder, cell, kind
            ):
                return cell
        return None

    def _open_cells(self) -> FlatIndices:
        """Every cell not locked (railroads.sim.lots)."""
        locked = self.constructions.tile_map.locked
        if locked is None:
            return np.arange(self._grid.rows * self._grid.cols)
        return np.flatnonzero(~locked)

    def fits(self, ladder: Ladder, cell: Cell, kind: BuildingKind | None = None) -> bool:
        """Whether one more of a ladder's first kind, or of another of its kinds, can go up in a
        cell as it stands."""
        new = Building(cell, ladder.kinds[0] if kind is None else kind)
        return (
            self.ladder_allows(ladder, cell)
            and self.constructions.site_problem(new) is None
            and new.space <= self.constructions.space_left(cell)
        )

    def as_many_as_first(self, ladder: Ladder) -> int:
        """How many of a ladder's first kind its buildings on the map stand for, counting each
        merged one as all those merged into it."""
        stands_for = 1
        total = 0
        for kind in ladder.kinds:
            total += stands_for * self._built[kind]
            merge = ladder.merges.get(kind)
            stands_for *= merge.pulled_down if merge is not None else 1
        return total

    def inputs_on_map(self, ladder: Ladder) -> bool:
        """Whether something on the map makes each main input of the ladder's first kind
        (inputs_of)."""
        inputs = inputs_of(ladder.kinds[0], self.year)
        return all(any(self._standing(maker) for maker in makers) for makers in inputs)

    def _standing(self, kind: BuildingKind) -> bool:
        """Whether any building of a kind stands on the map, as it was when first asked this
        month."""
        if self._stood_month != self._months:
            self._stood, self._stood_month = {}, self._months
        stood = self._stood.get(kind)
        if stood is None:
            stood = self._stood[kind] = self._built.get(kind, 0) > 0
        return stood

    def ladder_allows(self, ladder: Ladder, cell: Cell) -> bool:
        """Whether the ladder's own caps let one more of its first kind go up in the cell."""
        first = ladder.kinds[0]
        held = (
            sum(int(self._counts[kind][cell]) for kind in ladder.kinds)
            if ladder.one_per_cell
            else int(self._counts[first][cell])
        )
        if ladder.most_per_cell is not None and held >= ladder.most_per_cell:
            return False
        return self._open_around(ladder, cell)

    def _open_around(self, ladder: Ladder, cell: Cell) -> bool:
        """Whether what stands around the cell lets one more of the ladder's first kind come up,
        whatever the cell itself holds."""
        if (
            ladder.crowded_at is not None
            and self._nearby[Points.POPULATION][cell] >= ladder.crowded_at
        ):
            return False
        if ladder.most_nearby is not None:
            neighbourhood = self.neighbourhood(cell)
            if self._around(ladder.kinds[0], neighbourhood) >= ladder.most_nearby:
                return False
        return ladder.apart is None or not self._any_within(ladder, cell)

    def _held_after(self, ladder: Ladder, cell: Cell, pulled: BuildingKind, many: int) -> bool:
        """Whether the cell still holds any building of the ladder once so many of a kind are
        pulled down in the neighbourhood, the cell's own first."""
        held = sum(int(self._counts[kind][cell]) for kind in ladder.kinds)
        if pulled in ladder.kinds:
            held -= min(int(self._counts[pulled][cell]), many)
        return held > 0

    def _any_within(self, ladder: Ladder, cell: Cell) -> bool:
        """Whether any building on the ladder stands within its `apart` steps of the cell."""
        reached = self._grid.within(cell, ladder.apart or 0)
        return any(int(self._counts[kind][near]) for kind in ladder.kinds for near in reached)

    def _around(self, kind: BuildingKind, neighbourhood: list[Cell]) -> int:
        count = self._counts[kind]
        return sum(int(count[near]) for near in neighbourhood)

    def _skyscraper(
        self, cell: Cell, neighbourhood: list[Cell], ladder: Ladder
    ) -> set[Cell] | None:
        if self._around(BuildingKind.FLATS, neighbourhood) < SKYSCRAPER_FLATS:
            return None
        return self._gather_into(cell, ladder.kinds, BuildingKind.SKYSCRAPER)

    def _merge_area(self, cell: Cell) -> list[Cell]:
        """The cells works that merge in the cell are counted and pulled down from: the cell first,
        then the rest within MERGE_STEPS, the nearest first."""
        reached = sorted(self._grid.within(cell, MERGE_STEPS).items(), key=lambda item: item[1])
        return [cell, *(near for near, _ in reached if near != cell)]

    def _houses_people(self, kind: BuildingKind) -> bool:
        return any(points == Points.POPULATION for points, _ in gives(kind, self.rule.points))

    def _people_in(self, kind: BuildingKind) -> int:
        return sum(
            value for points, value in gives(kind, self.rule.points) if points == Points.POPULATION
        )

    def _gather_into(
        self, cell: Cell, homes: tuple[BuildingKind, ...], new_kind: BuildingKind
    ) -> set[Cell] | None:
        """Puts up a home of the new kind in the cell, pulling down as many people as it houses
        from these homes within GATHER_STEPS: the first of them first, each from the nearest cells
        first; None, and nothing pulled down, if too few live there or it would not fit."""
        wanted = self._people_in(new_kind)
        reached = sorted(self._grid.within(cell, GATHER_STEPS).items(), key=lambda item: item[1])
        plan: list[tuple[Cell, BuildingKind, int]] = []
        for kind in homes:
            each = self._people_in(kind)
            count = self._counts[kind]
            for near, _ in reached:
                if wanted <= 0:
                    break
                take = min(int(count[near]), -(-wanted // each))
                if take:
                    plan.append((near, kind, take))
                    wanted -= take * each
        if wanted > 0:
            return None
        return self._put_in(cell, plan, new_kind)

    def _replace(
        self,
        cell: Cell,
        neighbourhood: list[Cell],
        takes: list[tuple[BuildingKind, int]],
        new_kind: BuildingKind,
    ) -> set[Cell] | None:
        """Pulls down so many of each kind in the neighbourhood, the cell's own first and then
        from the fullest cells, and puts up a building of the new kind in the cell; None, and
        nothing pulled down, if there are too few or it would not fit. A big or mega works pulls
        the cell's other buildings down if it must (railroads.sim.room.clear), and a port, which
        fills its cell, moves them aside (move_aside)."""
        new = Building(cell, new_kind)
        if self.constructions.site_problem(new) is not None:
            return None
        plan: list[tuple[Cell, BuildingKind, int]] = []
        for kind, wanted in takes:
            count = self._counts[kind]
            if self._around(kind, neighbourhood) < wanted:
                return None
            others = sorted(neighbourhood[1:], key=lambda near, count=count: -int(count[near]))
            for near in [cell, *others]:
                take = min(wanted, int(count[near]))
                if take:
                    plan.append((near, kind, take))
                wanted -= take
                if not wanted:
                    break
        return self._put_in(cell, plan, new_kind)

    def _put_in(
        self, cell: Cell, plan: list[tuple[Cell, BuildingKind, int]], new_kind: BuildingKind
    ) -> set[Cell] | None:
        """Pulls down what the plan says, so many of a kind in a cell, and puts up a building of
        the new kind in the cell; None, and nothing pulled down, if it would not fit."""
        new = Building(cell, new_kind)
        if self.constructions.site_problem(new) is not None:
            return None
        if new_kind in GREW_FROM or new_kind in PORT_KINDS:
            freed = sum(building.space for building in self.constructions.buildings_at(cell))
        else:
            freed = sum(
                take * Building(cell, kind).space for near, kind, take in plan if near == cell
            )
        if new.space > self.constructions.space_left(cell) + freed:
            return None
        ports = {
            near: port
            for near, kind, _ in plan
            if kind in PORT_KINDS and (port := self.ports.take(near)) is not None
        }
        owned = [self._pull_down(near, kind, take) for near, kind, take in plan]
        moved = (
            self.room.move_aside(cell, new.space)
            if new_kind in PORT_KINDS
            else self.room.clear(cell, new.space)
        )
        self.constructions.build(new)
        if new_kind in PORT_KINDS[1:] and ports:
            self.ports.merged(cell, new_kind, ports)
        self.add(cell, new_kind, 1)
        # A merged port keeps the player's biggest stake in any of the ports it merged; other
        # buildings share out what the player held of all they pulled down.
        takes = [take for _, _, take in plan]
        if new_kind in PORT_KINDS:
            stake = max(
                (shares / take for shares, take in zip(owned, takes, strict=True)), default=0
            )
        else:
            stake = sum(owned) / max(sum(takes), 1)
        if stake:
            self.owners.own(cell, new_kind, round(stake))
        return {cell} | {near for near, _, _ in plan} | moved

    @contextmanager
    def log_changes(self) -> Iterator[Mapping[tuple[Cell, BuildingKind], int]]:
        """Logs the net change in each cell's count of each kind while the block runs."""
        log: dict[tuple[Cell, BuildingKind], int] = {}
        self._log = log
        try:
            yield log
        finally:
            del self._log

    def add(self, cell: Cell, kind: BuildingKind, how_many: int) -> None:
        """Counts `how_many` buildings of a kind more (or fewer) in the cell, with the points
        they give its neighbourhood and every ladder's chances there."""
        if self._log is not None:
            self._log[(cell, kind)] = self._log.get((cell, kind), 0) + how_many
        self._counts[kind][cell] += how_many
        self._built[kind] += how_many
        self._occupied[cell] += how_many
        starving = self._starving
        if starving is not None and kind in starving and not self._counts[kind][cell]:
            starving[kind][:, cell[0] * self._grid.cols + cell[1]] = 0
        given = gives(kind, self.rule.points)
        _, value = given[0]
        sends = sum(PASSENGERS_PER_POINT.get(kind_of, 0) * each for kind_of, each in given)
        sends *= how_many
        if sends:
            self.towns.add(cell, float(sends), kind in OF_THE_LAND)
        here = cell[0] * self._grid.cols + cell[1]
        size = self._grid.rows * self._grid.cols
        reached = self._rings.index[:, here]
        inside = reached < size
        flat = np.concatenate(([here], reached[inside]))
        close = np.concatenate(([here], reached[inside & (self._rings.away == 1)]))
        channel = self._kind_channel.get(kind)
        changes = [*given, *([(channel, value)] if channel is not None else [])]
        for kind_of, each in changes:
            row = self._points_row[kind_of]
            change = how_many * each
            self._nearby_all[row, flat] += change
            self._nearby_all[self._close_row + row, close] += change
            self._nearby_all[2 * self._close_row + row, flat] += FAR_SHARE * change
            self._nearby_all[2 * self._close_row + row, close] += (1 - FAR_SHARE) * change
        touched_by = [kind_of for kind_of, _ in given]
        if channel is not None:
            touched_by.append(channel)
        for changed in touched_by:
            touched = self._touched[changed]
            if not touched.places:
                continue
            chances = self._reckon_touched(touched, flat)
            if how_many > 0:
                for place, most in zip(touched.places, chances.max(axis=1).tolist(), strict=True):
                    place.highest = max(place.highest, most)

    def _reckon_touched(self, touched: _Touched, cells: npt.NDArray[np.intp]) -> FloatArray:
        """Works out the chances of all the touched places in these cells afresh, as _reckon
        does each, and returns them, a row for each place."""
        nearby = self._nearby_all[:, cells]
        served = touched.served.weigh(self._served_all[:, cells])[touched.served.way]
        doublings = np.log2(1 + touched.drawn.weigh(nearby))[touched.drawn.way]
        drawn = touched.pull_drawn
        kept_away = np.ones_like(doublings)
        if touched.shunning.size:
            away = _kept_away(touched.shunned.weigh(nearby))
            kept_away[touched.shunning] = away[touched.shunned.way]
        chances = _on_land(
            touched.spawn * (1 + doublings),
            touched.pull * served * (drawn * doublings + (1 - drawn)),
            self._lands[touched.lands[:, None], cells],
            kept_away,
        )
        self._chances[touched.rows[:, None], cells] = chances
        return chances

    @staticmethod
    def _sum_around(values: IntArray, index: npt.NDArray[np.intp]) -> IntArray:
        """Each cell's value and those of the cells `index` lists around it, off the map none."""
        padded = np.append(values.ravel(), 0)
        return values + padded[index].sum(axis=0).reshape(values.shape)

    @property
    def around(self) -> npt.NDArray[np.intp]:
        """Every cell's neighbourhood but itself, as flat indices (NEIGHBOURHOOD_STEPS)."""
        return self._rings.index

    def neighbourhood(self, cell: Cell) -> list[Cell]:
        """A cell and every cell up to NEIGHBOURHOOD_STEPS away, the nearest first."""
        reached = self._grid.within(cell, NEIGHBOURHOOD_STEPS)
        return sorted(reached, key=reached.__getitem__)

    def moved(self, move: Move) -> Growth:
        """A growth for the moved constructions, worked out afresh and given what this one
        remembered, without the month of trade a new one starts with."""
        growth = Growth(
            self.constructions, replace(self.rule, trades=False), self.start_year, self.history
        )
        growth.rule = self.rule
        growth._months = self._months
        growth._served = {
            points: move.flat_cells(served) for points, served in self._served.items()
        }
        if self._starving is not None:
            growth._starving = {
                kind: move.flat_cells(starving) for kind, starving in self._starving.items()
            }
        growth._traded = move.flats(self._traded)
        growth.ledger = self.ledger.moved(move)
        growth.died_out = self.died_out
        growth._ordered_year = self._ordered_year
        growth._known = self._known
        growth._ordering_tiles = self._ordering_tiles
        growth.happenings = self.happenings
        if growth.happenings is not None:
            growth.happenings.move(growth, move)
        if self.assumed_shares is not None:
            growth.assumed_shares = move.flat_cells(self.assumed_shares, np.nan)
        growth.forests_changed = move.cells(self.forests_changed)
        growth.economy = self.economy.moved_into(growth.economy, move)
        growth.last_trade = None if self.last_trade is None else self.last_trade.moved(move)
        growth.owners.take_moved(self.owners, move)
        growth.ports = self.ports.moved(growth, move)
        if self.novelties is not None:
            self.novelties.move(move)
        growth.novelties = self.novelties
        growth.railway = self.railway
        growth._stack()
        growth._reckon_everywhere()
        for place in growth._places:
            place.highest = float(place.chances.max()) if place.chances.size else 0.0
        return growth


def _on_land(
    coming: FloatArray,
    breeding: FloatArray,
    land: FloatArray,
    kept_away: FloatArray | float,
) -> FloatArray:
    """A ladder's chance in cells: of coming up there, at its base and drawn by what is around,
    weighed by how well the land suits it, and of breeding from its own served buildings, which
    the land only allows or not: the land's bonus counts for a kind's first coming up alone. Both
    are cut by what keeps it away (_kept_away)."""
    return (coming * land + breeding * (land > 0)) / kept_away


def _kept_away(points: FloatArray) -> FloatArray:
    """What a ladder's chance is divided by for the points around that keep it away, each times
    its weight: one plus their doublings, as what draws it counts its doublings."""
    return 1.0 + np.log2(1.0 + points)
