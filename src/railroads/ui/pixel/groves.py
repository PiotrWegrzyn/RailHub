"""The plants of orchards and plantations (railroads.ui.pixel.ground_palette.GROVES): each is a
model (railroads.ui.pixel.art.groves) standing on its own spot like everything else on the map
(railroads.ui.pixel.scenery), so a grove is as sharp as its farmstead at every zoom. They stand in
even rows inside the fence round their hex, clear of the yard of the farmstead behind them and of
any minor river through it, on ground of their own (railroads.ui.pixel.ground.grove_ground). Like
the trees of the woods (railroads.ui.pixel.woods) they are worked out a chunk at a time as it is
drawn, always the same ones."""

import math
from collections.abc import Mapping
from functools import cache

import numpy as np

from railroads.sim.constructions import BuildingKind
from railroads.sim.grids import FloatArray, IntArray
from railroads.ui.building_spots import (
    FARMSTEAD_HEADLAND,
    FARMSTEAD_OUT,
    farmstead_turn,
    first_edge,
)
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.farmsteads import Foot, Grown, clear_of, is_mild, moved
from railroads.ui.pixel.ground import Ground
from railroads.ui.pixel.ground_palette import FARMSTEAD_WIDE, GROVES
from railroads.ui.pixel.noise import table_hash
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.woods import Trees

# How far the plants of a grove and their shadows reach from the middle of its cell, in art
# pixels.
GROVE_REACH = 20
# How far from the banks of a minor river the middle of a plant stands at least, in cells.
BANK_ROOM = 0.04


def grove_looks(sheet: SpriteSheet) -> dict[BuildingKind, IntArray]:
    """The sprites of the plants of each kind of grove."""
    return {
        kind: np.array(sheet.variants(grove.plant), dtype=np.int64)
        for kind, grove in GROVES.items()
    }


def groves_in(
    ground: Ground,
    looks: Mapping[BuildingKind, IntArray],
    feet: Mapping[Grown, Foot],
    left: int,
    top: int,
    width: int,
    rows: int,
) -> Trees:
    """The plants of the groves whose cells' middles lie on the art pixels `width` across and
    `rows` down from (`left`, `top`), with the sprites `looks` (grove_looks) has for them, clear of
    their farmsteads, each kind of which stands on one of `feet`, where one is moved off a river. The
    plants of a cell lie level, raised with the ground in its middle as its fence is, and stand
    among what else does in it by how far down the picture they are."""
    found: list[tuple[FloatArray, ...]] = []
    grid = ground.tile_map.grid
    for kind, sprites in looks.items():
        cells, middle_x, middle_y = ground.plots_in(kind, left, top, width, rows)
        for (row, col), at_x, at_y in zip(
            cells.tolist(), middle_x.tolist(), middle_y.tolist(), strict=True
        ):
            x, y = plant_spots(kind, first_edge(row, col))
            many = np.arange(len(x))
            cx, cy = grid.center(row, col)
            own = np.full(len(x), row, dtype=np.int64), np.full(len(x), col, dtype=np.int64)
            dry = ground.off_streams(cx + x, cy + y, *own, BANK_ROOM)
            foot = feet[kind, is_mild(ground.tile_map, (row, col))]
            move = moved(ground.tile_map, (row, col), foot)
            dry &= clear_of(foot, move, x, y, GROVES[kind].tall / PIXEL_CELL_WIDTH)
            pick = table_hash(row * 61 + many, col * 89 + many, 121) * len(sprites)
            found.append(
                tuple(
                    values[dry]
                    for values in (
                        round(at_x) + x * PIXEL_CELL_WIDTH,
                        round(at_y) + y * PIXEL_CELL_WIDTH * TILT,
                        sprites[pick.astype(np.int64)],
                        np.full(len(x), at_x),
                        np.full(len(x), at_y),
                    )
                )
            )
    x, y, sprite, level_x, level_y = (
        (np.concatenate(values) for values in zip(*found, strict=True))
        if found
        else (np.zeros(0) for _ in range(5))
    )
    wild = np.zeros(len(x), dtype=bool)
    return Trees(x, y, sprite.astype(np.int64), level_x, level_y, level_y, wild)


@cache
def plant_spots(kind: BuildingKind, edge: int) -> tuple[FloatArray, FloatArray]:
    """Where the plants of a grove stand from the middle of its cell, whose first slot faces
    `edge` (first_edge), on the plane in cells: one in the middle and the others round it, every
    one as far from the six nearest it, but where they would stand in the farmyard or hide it."""
    grove = GROVES[kind]
    gap, reach = grove.gap / PIXEL_CELL_WIDTH, grove.reach / PIXEL_CELL_WIDTH
    most = math.ceil(2 * reach / gap)
    steps = np.arange(-most, most + 1) * gap
    along, on = (axis.ravel() for axis in np.meshgrid(steps, steps))
    x = along * math.cos(grove.turn) + on * math.cos(grove.turn + math.pi / 3)
    y = along * math.sin(grove.turn) + on * math.sin(grove.turn + math.pi / 3)
    half, high = x / 2, y * math.sqrt(3) / 2
    kept = np.max(np.abs([x, half + high, half - high]), axis=0) <= reach
    x, y = x[kept], y[kept]
    away = farmstead_turn(edge)
    toward = x * math.cos(away) + y * math.sin(away)
    aside = np.abs(y * math.cos(away) - x * math.sin(away))
    hidden = np.where(aside < FARMSTEAD_WIDE, grove.tall / TILT / PIXEL_CELL_WIDTH, 0.0)
    kept = toward <= FARMSTEAD_OUT - FARMSTEAD_HEADLAND - hidden
    order = np.lexsort((x[kept], y[kept]))
    return x[kept][order], y[kept][order]
