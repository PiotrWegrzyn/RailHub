"""What stands about the deserts and dry steppes: bushes, tufts of dry grass and boulders, each a model
(railroads.ui.pixel.art.drylands) on its own spot like everything else on the map
(railroads.ui.pixel.scenery), far apart on open sand and closer together round the gravel where
water once ran, and by the water palms and tamarisks. Like the trees of the woods
(railroads.ui.pixel.woods) they are worked out a chunk at a time as it is drawn, always the same
ones: one to a square SQUARE art pixels across and down at the most."""

import math
from dataclasses import dataclass

import numpy as np

from railroads.sim.grids import IntArray
from railroads.ui.biomes import Biome
from railroads.ui.pixel.ground import Ground
from railroads.ui.pixel.noise import noise, table_hash
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.woods import Trees

# How far apart the squares something may stand in are, in art pixels across and down the picture.
SQUARE = (7.0, 3.6)
# How likely one is to hold something, on open sand and where the gravel lies thickest, and how
# much likelier in wet ground right by the water.
SPARSE, THICK = 0.035, 0.42
# The gravel lies where noise over BARE_PATCHES[0] cells, seeded by the other, is high.
BARE_PATCHES = (0.45, 82)
BY_WATER = 0.3
# How wet the ground must be (Ground.wet_at) for what grows by the water to grow.
WET_FROM = 0.12
# How far from the middle of its cell anything stands at most, in cells, clear of the roads that
# may run along its edges, and how far from the banks of a minor river.
ROOM = 0.4
BANK_ROOM = 0.03
# How far, in art pixels, what stands here reaches from its foot: up the picture, and to either side
# or down it.
DRY_TALL = 13
DRY_WIDE = 7


@dataclass(frozen=True)
class Stand:
    """What stands somewhere: the names its sprites start with and how often each is picked."""

    names: tuple[str, ...]
    shares: tuple[float, ...]


DESERT = Stand(
    ("saltbush", "thorn_bush", "tussocks", "boulders", "acacia"), (0.36, 0.24, 0.24, 0.12, 0.04)
)
STEPPE = Stand(("saltbush", "thorn_bush", "tussocks", "boulders"), (0.4, 0.08, 0.4, 0.12))
WATERSIDE = Stand(("date_palm", "tamarisk", "tussocks"), (0.42, 0.38, 0.2))
STANDS = (DESERT, STEPPE, WATERSIDE)


def dry_looks(sheet: SpriteSheet) -> list[list[IntArray]]:
    """The sprites of each thing in each of STANDS."""
    return [
        [np.array(sheet.variants(name), dtype=np.int64) for name in stand.names] for stand in STANDS
    ]


def dry_land_in(
    ground: Ground, looks: list[list[IntArray]], left: int, top: int, width: int, rows: int
) -> Trees:
    """What stands about the dry lands on the art pixels `width` across and `rows` down from
    (`left`, `top`), with the sprites `looks` (dry_looks) has for it."""
    across, down = SQUARE
    gx, gy = (
        axis.ravel()
        for axis in np.meshgrid(
            np.arange(math.floor(left / across), math.floor((left + width - 1) / across) + 1),
            np.arange(math.floor(top / down), math.floor((top + rows - 1) / down) + 1),
        )
    )
    x = np.floor((gx + 0.1 + 0.8 * table_hash(gx, gy, 131)) * across)
    y = np.floor((gy + 0.1 + 0.8 * table_hash(gx, gy, 132)) * down)
    here = (x >= left) & (x < left + width) & (y >= top) & (y < top + rows)
    here[here] = ground.open_at(x[here], y[here], ROOM, BANK_ROOM)
    gx, gy, x, y = (values[here] for values in (gx, gy, x, y))
    plane_x, plane_y, biomes = ground.plane_at(x, y)
    dry = (biomes == Biome.DESERT) | (biomes == Biome.BADLANDS)
    gx, gy, x, y, plane_x, plane_y, biomes = (
        values[dry] for values in (gx, gy, x, y, plane_x, plane_y, biomes)
    )
    wet = ground.wet_at(plane_x, plane_y)
    gravel = np.clip((noise(plane_x, plane_y, *BARE_PATCHES) - 0.5) * 2.4, 0, 1)
    by_water = wet > WET_FROM
    chance = SPARSE + (THICK - SPARSE) * gravel + BY_WATER * by_water
    stands = table_hash(gx, gy, 133) < chance
    gx, gy, x, y, biomes, by_water = (values[stands] for values in (gx, gy, x, y, biomes, by_water))
    kind = np.where(biomes == Biome.DESERT, STANDS.index(DESERT), STANDS.index(STEPPE))
    kind = np.where(by_water & (biomes == Biome.DESERT), STANDS.index(WATERSIDE), kind)
    sprite = np.zeros(len(x), dtype=np.int64)
    which, look = table_hash(gx, gy, 134), table_hash(gx, gy, 135)
    for n, stand in enumerate(STANDS):
        of = np.searchsorted(np.cumsum(stand.shares), which, side="right")
        of = np.minimum(of, len(stand.names) - 1)
        for k, sprites in enumerate(looks[n]):
            mine = (kind == n) & (of == k)
            sprite[mine] = sprites[(look[mine] * len(sprites)).astype(np.int64)]
    wild = np.ones(len(x), dtype=bool)
    return Trees(x, y, sprite, x, y, y, wild)
