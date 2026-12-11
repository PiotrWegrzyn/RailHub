"""What stands about the meadows: bushes of hawthorn, hazel and blackthorn, each a model
(railroads.ui.pixel.art.meadows) on its own spot like everything else on the map
(railroads.ui.pixel.scenery), most of them gathered in thickets and a few alone between them, on
open grassland where nothing is built. Like the trees of the woods (railroads.ui.pixel.woods) they
are worked out a chunk at a time as it is drawn, always the same ones: one to a square SQUARE art
pixels across and down at the most."""

import math

import numpy as np

from railroads.sim.grids import IntArray
from railroads.ui.biomes import Biome
from railroads.ui.pixel.ground import Ground
from railroads.ui.pixel.noise import noise, table_hash
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.woods import Trees

# How far apart the squares a bush may stand in are, in art pixels across and down the picture.
SQUARE = (3.2, 1.9)
# How likely a square is to hold a bush alone in the open and deep in a thicket.
ALONE, THICKET = 0.02, 0.42
# Thickets gather where noise over about THICKETS cells rises past THICKET_FROM, fully
# THICKET_SPREAD past it.
THICKETS = 0.45
THICKET_FROM = 0.55
THICKET_SPREAD = 0.2
# How far from the middle of its cell a bush stands at most, in cells, clear of the roads that may
# run along its edges, and how far from the banks of a minor river.
ROOM = 0.4
BANK_ROOM = 0.03
# How far, in art pixels, a bush reaches from its foot: up the picture, and to either side or down
# it.
MEADOW_TALL = 6
MEADOW_WIDE = 5
# The bushes by the names their sprites start with, and how often each is picked.
BUSHES = ("hawthorn", "hazel", "blackthorn")
SHARES = (0.45, 0.35, 0.2)


def meadow_looks(sheet: SpriteSheet) -> list[IntArray]:
    """The sprites of each of BUSHES."""
    return [np.array(sheet.variants(name), dtype=np.int64) for name in BUSHES]


def meadow_in(
    ground: Ground, looks: list[IntArray], left: int, top: int, width: int, rows: int
) -> Trees:
    """The bushes of the meadows on the art pixels `width` across and `rows` down from (`left`,
    `top`), with the sprites `looks` (meadow_looks) has for them."""
    across, down = SQUARE
    gx, gy = (
        axis.ravel()
        for axis in np.meshgrid(
            np.arange(math.floor(left / across), math.floor((left + width - 1) / across) + 1),
            np.arange(math.floor(top / down), math.floor((top + rows - 1) / down) + 1),
        )
    )
    x = np.floor((gx + 0.1 + 0.8 * table_hash(gx, gy, 141)) * across)
    y = np.floor((gy + 0.1 + 0.8 * table_hash(gx, gy, 142)) * down)
    here = (x >= left) & (x < left + width) & (y >= top) & (y < top + rows)
    here[here] = ground.open_at(x[here], y[here], ROOM, BANK_ROOM)
    gx, gy, x, y = (values[here] for values in (gx, gy, x, y))
    plane_x, plane_y, biomes = ground.plane_at(x, y)
    grass = biomes == Biome.GRASSLAND
    gx, gy, x, y, plane_x, plane_y = (values[grass] for values in (gx, gy, x, y, plane_x, plane_y))
    thicket = np.clip(
        (noise(plane_x, plane_y, THICKETS, 143) - THICKET_FROM) / THICKET_SPREAD, 0, 1
    )
    stands = table_hash(gx, gy, 144) < ALONE + (THICKET - ALONE) * thicket
    gx, gy, x, y = (values[stands] for values in (gx, gy, x, y))
    kind = np.minimum(
        np.searchsorted(np.cumsum(SHARES), table_hash(gx, gy, 145), side="right"), len(BUSHES) - 1
    )
    sprite = np.zeros(len(x), dtype=np.int64)
    look = table_hash(gx, gy, 146)
    for k, sprites in enumerate(looks):
        mine = kind == k
        sprite[mine] = sprites[(look[mine] * len(sprites)).astype(np.int64)]
    wild = np.ones(len(x), dtype=bool)
    return Trees(x, y, sprite, x, y, y, wild)
