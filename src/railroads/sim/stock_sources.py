"""Where what processors hold in stock came from (StockSources). A processor may work for months on
what one train brought, and all that while it is known where it came from, so the place shows on
the map even in a month when nothing new came (railroads.ui.supply_lines).

Processors use up what came first first, so what is left in stock is always what came last."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
import numpy.typing as npt

from railroads.sim.amounts import EPSILON
from railroads.sim.goods import GOOD_AT, GOODS, RECIPES, Good, Need
from railroads.sim.grids import FloatArray
from railroads.sim.move import Move

if TYPE_CHECKING:
    from railroads.sim.trade import Sent

# The needs some processor keeps in stock, and where each stands among them.
STOCKED_NEEDS = tuple(
    need for need in Need if any(need in recipe.every_need for recipe in RECIPES.values())
)
STOCKED_AT = {need: at for at, need in enumerate(STOCKED_NEEDS)}
# A row of StockSources: the need a good came for and the good, by their places in STOCKED_NEEDS
# and GOODS, the flat cells it left and reached, and how much of it.
ROW = np.dtype(
    [
        ("need", np.int16),
        ("good", np.int16),
        ("left", np.int32),
        ("reached", np.int32),
        ("amount", np.float32),
    ]
)
# The least part of a stock that counts as left of what came from one place, so that rounding
# leaves no crumbs of it behind.
CRUMB = 1e-3

type Rows = npt.NDArray[np.void]


def rows_of(need: Need, good: Good, sent: Sent) -> Rows:
    """What was sent of a good to meet a need, as rows of StockSources."""
    rows = np.empty(sent[0].size, ROW)
    rows["need"], rows["good"] = STOCKED_AT[need], GOOD_AT[good]
    rows["left"], rows["reached"], rows["amount"] = sent
    return rows


@dataclass(frozen=True)
class StockSources:
    """What the processors in each cell hold of each need by where it came from, a row for each
    good and place, those it came from last first."""

    rows: Rows

    def after_month(
        self, came: Sequence[Rows], held: FloatArray, position: npt.NDArray[np.intp]
    ) -> StockSources:
        """These after a month in which these rows `came`, to processors and others alike:
        `held` is what is left in stock, a row for each of STOCKED_NEEDS and a column for each
        traded cell, whose `position` among those each flat cell has, or -1."""
        rows = np.concatenate([*came, self.rows])
        at = position[rows["reached"]]
        stocked = (at >= 0) & (held[rows["need"], at] > EPSILON)
        rows = rows[stocked]
        stock = rows["need"].astype(np.intp) * held.shape[1] + at[stocked]
        # What came from one place more than once is one row, as if all of it came when it last did.
        place = (stock.astype(np.int64) * len(GOODS) + rows["good"]) * position.size + rows["left"]
        _, last, same = np.unique(place, return_index=True, return_inverse=True)
        amounts = np.bincount(same, rows["amount"], minlength=last.size)
        order = np.lexsort((last, stock[last]))
        rows, stock, amounts = rows[last[order]], stock[last[order]], amounts[order]
        since = np.cumsum(amounts) - amounts
        starts = np.flatnonzero(np.diff(stock, prepend=-1))
        since -= np.repeat(since[starts], np.diff(starts, append=stock.size))
        whole = held.ravel()[stock]
        rows["amount"] = np.minimum(amounts, whole - since)
        return StockSources(rows[rows["amount"] > CRUMB * whole])

    def into_cell(self, flat: int) -> list[tuple[Need, Good, int]]:
        """What the processors in a flat cell hold: the need each good came for, the good and the
        flat cell it came from, those it came from last first."""
        here = self.rows[self.rows["reached"] == flat]
        return [
            (STOCKED_NEEDS[need], GOODS[good], left)
            for need, good, left in zip(
                here["need"].tolist(), here["good"].tolist(), here["left"].tolist(), strict=True
            )
        ]

    def moved(self, move: Move) -> StockSources:
        """These on the moved cells."""
        rows = self.rows.copy()
        for end in ("left", "reached"):
            rows[end] = move.flats(rows[end])
        return StockSources(rows)


NO_SOURCES = StockSources(np.empty(0, ROW))
