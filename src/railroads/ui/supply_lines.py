"""The lines between the building the player looks at and the places it traded with last month
(railroads.sim.trade.HandOuts): red from every place that brought its buildings anything they need
or take as a bonus, other buildings and the player's stations alike, and green to every place that
took what they made, one line to a place and way, with what went along it lying on it. What a works
had in stock as the month began counts as brought too, from wherever it had come, so a works living
off what a train brought the month before still shows its station.

A line runs from a building that made what went to one that takes it, arching low over the ground
between them (SupplyLine.at). railroads.ui.pixel.supply_line_shader draws it."""

import math
from collections.abc import Callable
from dataclasses import dataclass
from functools import cached_property

import numpy as np

from railroads.sim.constructions import PORT_KINDS, BuildingKind
from railroads.sim.goods import WORK_MADE, Good, Need
from railroads.sim.grids import Cell, FloatArray
from railroads.sim.growth import Growth
from railroads.sim.trade import STOCKED
from railroads.sim.yearly import makes_of
from railroads.ui.hex_rows import needs_met_by, needs_taken

# Where a line ends: a place on the map and how high over it, in cells.
type End = tuple[float, float, float]
# Where a line may end in a cell: on the roof of each building standing there, with its kind, or where
# none does, as at a station, in its middle.
type Ends = Callable[[Cell], list[tuple[BuildingKind | None, End]]]

# How high over its ends the middle of a line rises, in cells: so much, and so much more for every
# cell it goes.
RISE_FROM = 0.05
RISE_PER_CELL = 0.03
# In how many straight pieces a line is drawn; and how wide it is at the most, in points, and from
# afar: so much, and so much more for every point a cell is across (line_width).
PIECES = 24
WIDEST = 3.0
THINNEST = 1.0
WIDER = 0.045
# The colours of the lines bringing goods to a building and taking them from it.
BRINGS = (232, 74, 58)
TAKES = (16, 186, 116)
# How far along a line its goods lie: in its middle, but nearer where they come from on each of two
# lines between the same places, so that neither's lie under the other's.
MIDDLE = 1 / 2
NEARER = 1 / 3


@dataclass(frozen=True)
class SupplyLine:
    """A line from a building or station to another, the way the goods went, the most of them
    first: `brings` where they went to the building looked at, or else from it."""

    start: End
    end: End
    goods: tuple[Good | Need, ...]
    brings: bool
    goods_at: float = MIDDLE

    def at(self, along: FloatArray) -> tuple[FloatArray, FloatArray]:
        """The points so far `along` the line, from 0 at its start to 1 at its end, and which way it
        runs there, each an (n, 3) array of x and y on the map and height."""
        way = np.subtract(self.end, self.start)
        rise = RISE_FROM + RISE_PER_CELL * math.hypot(way[0], way[1])
        places = np.array(self.start) + along[:, None] * way
        ways = np.tile(way, (along.size, 1))
        places[:, 2] += rise * 4 * along * (1 - along)
        ways[:, 2] += rise * 4 * (1 - 2 * along)
        return places, ways

    @cached_property
    def goods_spot(self) -> End:
        [(x, y, height)] = self.at(np.array([self.goods_at]))[0].tolist()
        return x, y, height


def line_width(cell_width: float) -> float:
    """How wide lines are, in points, where a cell is so many across."""
    return min(WIDEST, THINNEST + WIDER * cell_width)


def supply_lines(growth: Growth, cell: Cell, ends: Ends) -> list[SupplyLine]:
    """The lines of the buildings in a cell, which may end where `ends` says; none where no building
    stands or it isn't known what went last month."""
    trade = growth.last_trade
    kinds = {building.kind for building in growth.constructions.buildings_at(cell)}
    if trade is None or trade.hand_outs is None or not kinds:
        return []
    cols = growth.grid.cols
    flat = cell[0] * cols + cell[1]
    came: dict[Cell, list[Good | Need]] = {}
    went: dict[Cell, list[Good | Need]] = {}
    for by_place, rows in (
        (came, trade.hand_outs.into_cell(flat)),
        (went, trade.hand_outs.from_cell(flat)),
    ):
        for good, other, _, _ in rows:
            by_place.setdefault(divmod(other, cols), []).append(good)
    for need, good, other in trade.hand_outs.in_stock.into_cell(flat):
        if any((kind, need) in STOCKED for kind in kinds):
            goods = came.setdefault(divmod(other, cols), [])
            if good not in goods:
                goods.append(good)
    # What went from one building of the cell to another has its line among what came.
    went.pop(cell, None)
    lines = []
    for brings, by_place in ((True, came), (False, went)):
        for place, goods in by_place.items():
            here = _trading(growth, cell, goods, brings, ends)
            there = _trading(growth, place, goods, not brings, ends)
            pairs = [(a, b) for a in here for b in there if a != b]
            if not pairs:
                continue
            near, far = min(pairs, key=lambda pair: math.dist(pair[0][:2], pair[1][:2]))
            start, end = (far, near) if brings else (near, far)
            goods_at = NEARER if place in came and place in went else MIDDLE
            lines.append(SupplyLine(start, end, tuple(goods), brings, goods_at))
    return lines


def _trading(
    growth: Growth, cell: Cell, goods: list[Good | Need], taking: bool, ends: Ends
) -> list[End]:
    """Where a line may end in a cell: on any building there that takes, or else makes, some of the
    goods, or wherever one may where none does, as at a station."""
    found = ends(cell)
    return [end for kind, end in found if _trades(growth, cell, kind, goods, taking)] or [
        end for _, end in found
    ]


def _trades(
    growth: Growth, cell: Cell, kind: BuildingKind | None, goods: list[Good | Need], taking: bool
) -> bool:
    """Whether the buildings of a kind in a cell take, or else make, any of these goods."""
    if kind is None:
        return False
    if taking:
        needs = tuple({need for good in goods for need in needs_met_by(good)})
        return needs_taken(growth, cell, kind, needs, growth.year)
    if Need.WORK in goods and kind in WORK_MADE:
        return True
    made = growth.ports.gives_at(cell) if kind in PORT_KINDS else makes_of(kind, growth.year)
    return not made.keys().isdisjoint(goods)
