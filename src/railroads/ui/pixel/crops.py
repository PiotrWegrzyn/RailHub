"""The crops of farms (railroads.ui.pixel.art.crops): each field is a model standing in the middle of its
cell like everything else on the map (railroads.ui.pixel.scenery), inside the fence round it and in
front of its farmstead, so it is as sharp as they are at every zoom. A field shows one of the looks its
crop has, picked by its cell's random number, and one in EASTER_EGG_ODDS its crop's surprise, such as
crop circles pressed into the wheat overnight. One a minor river runs through has its crop in tufts
along its rows, up to the river's banks. Like the plants of orchards (railroads.ui.pixel.groves) the
fields are worked out a chunk at a time as it is drawn, always the same ones."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

import numpy as np

from railroads.sim.grids import Cell, FloatArray, IntArray
from railroads.ui.building_spots import easter_egg
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.crops import CROPS, crop_of
from railroads.ui.pixel.art.stands import TUFT_FRAY, TUFT_LONG, Crop, field_room, on_rows
from railroads.ui.pixel.farmsteads import Foot, Grown, clear_of, is_mild, moved
from railroads.ui.pixel.ground import Ground
from railroads.ui.pixel.noise import table_hash
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.woods import Trees

# How far a field and its shadow reach from the middle of its cell, in art pixels.
FIELD_REACH = 17
# How far apart the tufts along a row stand at the most, in art pixels, so each grows into the next,
# and how finely a row is looked along for where the river's banks cut it.
TUFT_GAP = TUFT_LONG - TUFT_FRAY
ROW_STEP = 0.2
# How far from the banks of a minor river a crop ends, in cells.
BANK_ROOM = 0.01


@dataclass(frozen=True)
class CropSprites:
    """The sprites of a crop: the looks of its fields, with how likely a field is to show one up to
    each, the one holding its surprise, if it has any, and its tufts; and the ground its farmstead
    stands on."""

    crop: Crop
    foot: Foot
    looks: IntArray
    shares: FloatArray
    surprise: int | None
    tufts: IntArray

    @classmethod
    def of(cls, sheet: SpriteSheet, crop: Crop, foot: Foot) -> Self:
        shares = np.array([look.share for look in crop.looks], dtype=np.float64)
        return cls(
            crop,
            foot,
            np.array(sheet.variants(crop.fields), dtype=np.int64),
            np.cumsum(shares / shares.sum()),
            None if crop.surprise is None else sheet.index(crop.surprise),
            np.array(sheet.variants(crop.tufts), dtype=np.int64),
        )

    def whole(self, cell: Cell) -> int:
        """The sprite of the whole field of the farm in `cell`."""
        if self.surprise is not None and easter_egg(*cell):
            return self.surprise
        pick = float(table_hash(*cell, 122))
        return int(self.looks[min(np.searchsorted(self.shares, pick), len(self.looks) - 1)])


def crop_sprites(sheet: SpriteSheet, feet: Mapping[Grown, Foot]) -> dict[Grown, CropSprites]:
    """The sprites of every crop, by the kind of farm that grows it and whether it does on mild land,
    with the ground the farmstead of each stands on (`feet`)."""
    return {
        (kind, mild): CropSprites.of(sheet, crop_of(kind, mild), feet[kind, mild])
        for kind in CROPS
        for mild in (False, True)
    }


def crops_in(
    ground: Ground,
    sprites: Mapping[Grown, CropSprites],
    left: int,
    top: int,
    width: int,
    rows: int,
) -> Trees:
    """The crops of the farms whose cells' middles lie on the art pixels `width` across and `rows`
    down from (`left`, `top`). The crop of a cell lies level, raised with the ground in its middle as
    its fence is, and stands among what else does in it by how far down the picture it is."""
    found: list[tuple[FloatArray, ...]] = []
    for kind in CROPS:
        cells, middle_x, middle_y = ground.plots_in(kind, left, top, width, rows)
        streams = ground.streams[cells[:, 0], cells[:, 1]] > 0
        for (row, col), at_x, at_y, stream in zip(
            cells.tolist(), middle_x.tolist(), middle_y.tolist(), streams.tolist(), strict=True
        ):
            crop = sprites[kind, is_mild(ground.tile_map, (row, col))]
            middle = round(at_x), round(at_y)
            x, y, shown = np.zeros(1), np.zeros(1), np.array([crop.whole((row, col))])
            if stream:
                x, y = _along_stream(ground, crop, (row, col), middle)
                many = np.arange(len(x))
                pick = table_hash(row * 61 + many, col * 89 + many, 123) * len(crop.tufts)
                shown = crop.tufts[pick.astype(np.int64)]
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
    ground: Ground, sprites: CropSprites, cell: Cell, middle: tuple[int, int]
) -> tuple[FloatArray, FloatArray]:
    """Where the tufts of a crop stand in `cell`, which a minor river runs through, in art pixels on
    the ground from the art pixel `middle` its field stands round: along each row of the field as
    far as it lies clear of the river and of the farmstead moved off it, one more in every other row,
    so that they do not meet side by side."""
    crop, foot = sprites.crop, sprites.foot
    most, way = math.ceil(FIELD_REACH / crop.pitch), crop.looks[0].way
    along = np.arange(-FIELD_REACH, FIELD_REACH, ROW_STEP)
    across = (np.arange(-most, most) + 0.5) * crop.pitch
    x, y = on_rows(*np.meshgrid(along, across), way)
    own = np.full(x.shape, cell[0], dtype=np.int64), np.full(x.shape, cell[1], dtype=np.int64)
    at = ground.projection.to_plane(middle[0] + x, middle[1] + y * TILT)
    sown = (field_room(x, y, crop.back) > 0) & ground.off_streams(*at, *own, BANK_ROOM)
    move = moved(ground.tile_map, cell, foot)
    wide = PIXEL_CELL_WIDTH
    sown &= clear_of(foot, move, x / wide, y / wide, crop.tall / wide)
    turns = np.diff(np.pad(sown, ((0, 0), (1, 1))).astype(np.int8), axis=1)
    (in_rows, firsts), (_, lasts) = np.nonzero(turns > 0), np.nonzero(turns < 0)
    found = []
    for row, first, last in zip(in_rows.tolist(), firsts.tolist(), lasts.tolist(), strict=True):
        long = (last - first) * ROW_STEP - TUFT_LONG + TUFT_FRAY / 2
        if long > -TUFT_LONG / 2:
            halfway = along[first] + (last - first) * ROW_STEP / 2
            spread = max(long, 0.0) / 2
            many = math.ceil(2 * spread / TUFT_GAP) + 1 + row % 2
            stands = np.linspace(-spread, spread, many)
            found.append(on_rows(halfway + stands, across[row], way))
    if not found:
        return np.zeros(0), np.zeros(0)
    xs, ys = zip(*found, strict=True)
    return np.concatenate(xs), np.concatenate(ys)
