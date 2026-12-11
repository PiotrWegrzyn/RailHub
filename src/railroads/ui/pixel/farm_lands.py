"""The ground under the farms animals are kept on (railroads.ui.pixel.art.farm_lands): a model
filling the fence round its cell, laid under its farm like the crops of fields
(railroads.ui.pixel.crops). Where a minor river runs through the cell it lies in clumps, up to the
river's banks on either side and over it where the farm's buildings stand, under which the river
runs in a culvert, so none stands in the water. Like the crops it is worked out a chunk at a time as
it is drawn, always the same."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from typing import Self

import numpy as np

from railroads.sim.constructions import BuildingKind
from railroads.sim.grids import Cell, FloatArray, IntArray
from railroads.ui.iso_camera import TILT
from railroads.ui.pixel.art.farm_lands import LANDS, Land
from railroads.ui.pixel.art.pastures import CLUMP, REACH
from railroads.ui.pixel.ground import Ground
from railroads.ui.pixel.noise import table_hash
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.woods import Trees

# How far the ground of a farm reaches from the middle of its cell, in art pixels.
LAND_REACH = 17
# How far apart its clumps lie, how far out of line each may lie and how far inside the fence, in
# art pixels, and how far from the banks of a minor river, in cells.
CLUMP_GAP = 2.0
CLUMP_LOOSE = 0.25
CLUMP_IN = 0.8 * CLUMP
CLUMP_ROOM = 0.035
# How much further up the picture than the rest of its cell it lies, in art pixels, so that
# everything standing in its row of cells is drawn over it.
LAID_FIRST = 0.5


@dataclass(frozen=True)
class LandSprites:
    """The sprites of the ground of one kind of farm: all of it, and its clumps."""

    land: Land
    whole: int
    clumps: IntArray

    @classmethod
    def of(cls, sheet: SpriteSheet, land: Land) -> Self:
        clumps = np.array(sheet.variants(land.clumps), dtype=np.int64)
        return cls(land, sheet.index(land.name), clumps)


def land_sprites(sheet: SpriteSheet) -> dict[BuildingKind, LandSprites]:
    """The sprites of the ground of every kind of farm animals are kept on."""
    return {kind: LandSprites.of(sheet, land) for kind, land in LANDS.items()}


def lands_in(
    ground: Ground,
    sprites: Mapping[BuildingKind, LandSprites],
    left: int,
    top: int,
    width: int,
    rows: int,
) -> Trees:
    """The ground of the farms whose cells' middles lie on the art pixels `width` across and `rows`
    down from (`left`, `top`), level and raised with the ground in the middle of each cell."""
    found: list[tuple[FloatArray, ...]] = []
    for kind, land in sprites.items():
        cells, middle_x, middle_y = ground.plots_in(kind, left, top, width, rows)
        for (row, col), at_x, at_y in zip(
            cells.tolist(), middle_x.tolist(), middle_y.tolist(), strict=True
        ):
            x, y, shown = np.zeros(1), np.zeros(1), np.array([land.whole])
            if ground.streams[row, col]:
                x, y = _by_stream(ground, land.land, (row, col), (round(at_x), round(at_y)))
                many = np.arange(len(x))
                pick = table_hash(row * 61 + many, col * 89 + many, 124) * len(land.clumps)
                shown = land.clumps[pick.astype(np.int64)]
            found.append(
                (
                    round(at_x) + x,
                    round(at_y) + y * TILT,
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
    depth = level_y - LAID_FIRST
    return Trees(x, y, sprite.astype(np.int64), level_x, level_y, depth, wild)


def _by_stream(
    ground: Ground, land: Land, cell: Cell, middle: tuple[int, int]
) -> tuple[FloatArray, FloatArray]:
    """Where the clumps of a farm's ground lie in `cell`, which a minor river runs through, in art
    pixels on the ground from the art pixel `middle`: clear of the river but where buildings
    stand."""
    x, y = _clump_spots()
    loose = np.arange(len(x))
    x = x + (table_hash(cell[0] * 31 + loose, cell[1], 125) - 0.5) * 2 * CLUMP_LOOSE
    y = y + (table_hash(cell[0], cell[1] * 31 + loose, 126) - 0.5) * 2 * CLUMP_LOOSE
    at = ground.projection.to_plane(middle[0] + x, middle[1] + y * TILT)
    own = np.full(x.shape, cell[0], dtype=np.int64), np.full(x.shape, cell[1], dtype=np.int64)
    kept = ground.off_streams(*at, *own, CLUMP_ROOM)
    for built_x, built_y, reach in land.built:
        kept |= np.hypot(x - built_x, y - built_y) < reach
    return x[kept], y[kept]


@cache
def _clump_spots() -> tuple[FloatArray, FloatArray]:
    """Where clumps lie all over a cell, before each is laid a little out of line."""
    most = math.ceil(2 * REACH / CLUMP_GAP)
    across, down = np.meshgrid(np.arange(-most, most + 1.0), np.arange(-most, most + 1.0))
    x = (across + 0.5 * (down % 2)).ravel() * CLUMP_GAP
    y = down.ravel() * CLUMP_GAP * math.sqrt(3) / 2
    half, high = x / 2, y * math.sqrt(3) / 2
    out = np.maximum(np.abs(x), np.maximum(np.abs(half + high), np.abs(half - high)))
    inside = out < REACH - CLUMP_IN
    return x[inside], y[inside]
