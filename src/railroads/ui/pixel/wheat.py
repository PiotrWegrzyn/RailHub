"""The wheat of farms: each field is a model (railroads.ui.pixel.art.wheat) standing in the middle of
its cell like everything else on the map (railroads.ui.pixel.scenery), inside the fence round it and
in front of its farmstead, so it is as sharp as they are at every zoom. A farm shows one of the looks
a field has, picked by its cell's random number, one in EASTER_EGG_ODDS the crop circles pressed into
its wheat overnight, and one a minor river runs through has its wheat in tufts along the rows of the
field, up to the river's banks. Like the plants of orchards (railroads.ui.pixel.groves) the fields are worked out a chunk
at a time as it is drawn, always the same ones."""

import math
from dataclasses import dataclass
from typing import Self

import numpy as np

from railroads.sim.constructions import BuildingKind
from railroads.sim.grids import Cell, FloatArray, IntArray
from railroads.ui.building_spots import easter_egg
from railroads.ui.iso_camera import TILT
from railroads.ui.pixel.art.wheat import (
    CIRCLED,
    ROW,
    TUFT_FRAY,
    TUFT_LONG,
    WHEAT_LOOKS,
    field_room,
    on_rows,
)
from railroads.ui.pixel.ground import Ground
from railroads.ui.pixel.noise import table_hash
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.woods import Trees

# How far a field and its shadow reach from the middle of its cell, in art pixels.
FIELD_REACH = 16
# How far apart the tufts along a row stand at the most, in art pixels, so each grows into the next,
# and how finely a row is looked along for where the river's banks cut it.
TUFT_GAP = TUFT_LONG - TUFT_FRAY
ROW_STEP = 0.2
# How far from the banks of a minor river the wheat ends, in cells.
BANK_ROOM = 0.01


@dataclass(frozen=True)
class WheatSprites:
    """The sprites of wheat fields: their looks, with how likely a field is to show one up to each,
    the one with crop circles and tufts of wheat."""

    looks: IntArray
    shares: FloatArray
    circled: int
    tufts: IntArray

    @classmethod
    def of(cls, sheet: SpriteSheet) -> Self:
        shares = np.array([look.share for look in WHEAT_LOOKS], dtype=np.float64)
        return cls(
            np.array(sheet.variants("wheat_field"), dtype=np.int64),
            np.cumsum(shares / shares.sum()),
            sheet.index(CIRCLED),
            np.array(sheet.variants("wheat_tuft"), dtype=np.int64),
        )

    def whole(self, cell: Cell) -> int:
        """The sprite of the whole field of the farm in `cell`."""
        if easter_egg(*cell):
            return self.circled
        pick = float(table_hash(*cell, 122))
        return int(self.looks[min(np.searchsorted(self.shares, pick), len(self.looks) - 1)])


def wheat_in(
    ground: Ground, sprites: WheatSprites, left: int, top: int, width: int, rows: int
) -> Trees:
    """The wheat of the farms whose cells' middles lie on the art pixels `width` across and `rows`
    down from (`left`, `top`). The wheat of a cell lies level, raised with the ground in its middle
    as its fence is, and stands among what else does in it by how far down the picture it is."""
    cells, middle_x, middle_y = ground.plots_in(BuildingKind.FARM, left, top, width, rows)
    streams = ground.streams[cells[:, 0], cells[:, 1]] > 0
    found: list[tuple[FloatArray, ...]] = []
    for (row, col), at_x, at_y, stream in zip(
        cells.tolist(), middle_x.tolist(), middle_y.tolist(), streams.tolist(), strict=True
    ):
        middle = round(at_x), round(at_y)
        x, y, shown = np.zeros(1), np.zeros(1), np.array([sprites.whole((row, col))])
        if stream:
            x, y = _along_stream(ground, (row, col), middle)
            many = np.arange(len(x))
            pick = table_hash(row * 61 + many, col * 89 + many, 123) * len(sprites.tufts)
            shown = sprites.tufts[pick.astype(np.int64)]
        found.append(
            (
                middle[0] + x,
                middle[1] + y * TILT,
                shown,
                np.full(len(shown), at_x),
                np.full(len(shown), at_y),
            )
        )
    x, y, sprite, level_x, level_y = (
        (np.concatenate(values) for values in zip(*found, strict=True))
        if found
        else (np.zeros(0) for _ in range(5))
    )
    wild = np.zeros(len(x), dtype=bool)
    return Trees(x, y, sprite.astype(np.int64), level_x, level_y, level_y, wild)


def _along_stream(
    ground: Ground, cell: Cell, middle: tuple[int, int]
) -> tuple[FloatArray, FloatArray]:
    """Where the tufts of wheat stand in `cell`, which a minor river runs through, in art pixels on
    the ground from the art pixel `middle` its field stands round: along each row of the field as
    far as it lies clear of the river, one more in every other row, so that they do not meet side
    by side."""
    most = math.ceil(FIELD_REACH / ROW)
    along = np.arange(-FIELD_REACH, FIELD_REACH, ROW_STEP)
    across = (np.arange(-most, most) + 0.5) * ROW
    x, y = on_rows(*np.meshgrid(along, across), WHEAT_LOOKS[0].way)
    own = np.full(x.shape, cell[0], dtype=np.int64), np.full(x.shape, cell[1], dtype=np.int64)
    at = ground.projection.to_plane(middle[0] + x, middle[1] + y * TILT)
    sown = (field_room(x, y) > 0) & ground.off_streams(*at, *own, BANK_ROOM)
    turns = np.diff(np.pad(sown, ((0, 0), (1, 1))).astype(np.int8), axis=1)
    (rows, firsts), (_, lasts) = np.nonzero(turns > 0), np.nonzero(turns < 0)
    found = []
    for row, first, last in zip(rows.tolist(), firsts.tolist(), lasts.tolist(), strict=True):
        long = (last - first) * ROW_STEP - TUFT_LONG + TUFT_FRAY / 2
        if long > -TUFT_LONG / 2:
            halfway = along[first] + (last - first) * ROW_STEP / 2
            spread = max(long, 0.0) / 2
            many = math.ceil(2 * spread / TUFT_GAP) + 1 + row % 2
            stands = np.linspace(-spread, spread, many)
            found.append(on_rows(halfway + stands, across[row], WHEAT_LOOKS[0].way))
    if not found:
        return np.zeros(0), np.zeros(0)
    xs, ys = zip(*found, strict=True)
    return np.concatenate(xs), np.concatenate(ys)
