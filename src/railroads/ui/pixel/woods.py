"""The trees of the woods: a forest is made of model trees (railroads.ui.pixel.art.nature), each
standing on its own spot like everything else on the map (railroads.ui.pixel.scenery), so it is as
sharp as the buildings at every zoom. A map has far too many to keep, so they are worked out a
chunk at a time as it is drawn (trees_in), always the same ones: one to a square of TREE_GAP art
pixels a side, at a spot of its own in it, wherever woods cover that spot
(railroads.ui.pixel.ground.Ground.woods_at).

The trees stand close, crown to crown, and woods differ from stand to stand, so no two look alike:
old stands of big trees and young ones of smaller, a glade here and there where some are missing,
stands of spruces among broadleaved trees and palms in the jungle, and their greens turning darker
in some regions and more golden in others."""

import math
from dataclasses import dataclass, fields

import numpy as np
import numpy.typing as npt

from railroads.sim.grids import FloatArray, IntArray
from railroads.ui.biomes import Biome
from railroads.ui.pixel.art.nature import GROWN, OLD, TREES, YOUNG
from railroads.ui.pixel.ground import Ground
from railroads.ui.pixel.lattice import BoolArray
from railroads.ui.pixel.noise import Floats, noise, table_hash
from railroads.ui.pixel.relief import LIGHT
from railroads.ui.pixel.sheet import SpriteSheet

TREE_GAP = 1.9
# How much of its square a tree's spot may lie in, every other row of squares lying half a square
# aside, and how many spots there are to an art pixel: as many as keep the trees out of rows.
SPREAD = 0.86
SPOTS = 4
# A tree's crown is TREE_SIZE art pixels round, the second number by chance, times AGES[0] in the
# youngest stands to AGES[1] in the oldest, the stands changing over STAND_SPAN art pixels; it
# shows as the tree of the size nearest it (railroads.ui.pixel.art.nature.TREES). Thin patches,
# over THIN_SPAN art pixels where noise rises past THIN_FROM, miss up to THINNED of their trees.
TREE_SIZE = (1.26, 0.96)
AGES = (0.85, 1.25)
STAND_SPAN = 110.0
THIN_SPAN = 70.0
THIN_FROM = 0.7
THINNED = 0.45
# The share of spruces in the taiga, and elsewhere from where few of them stand to the middle of
# their stands, which change over SPRUCE_STANDS cells; palms keep to the same stands in the jungle.
TAIGA_SPRUCES = 0.9
SPRUCES = (0.05, 0.9)
PALMS = (0.05, 0.5)
SPRUCE_STANDS = 1.3
# Up the slopes of mountains spruces take over, all of the trees from SPRUCES_UP of the way to the
# treeline (Ground.trees_at), and from THINS_UP of the way the trees stand thinner, up to THINNED_UP
# of them missing at the line, and smaller.
SPRUCES_UP = 0.5
THINS_UP = 0.45
THINNED_UP = 0.65
# The woods show the hills under them: trees turned to the light are oftener the golden ones and
# those turned away the dark, by HILL_MOODS of how steep the side is, and from TOPS_FROM of the
# height of the highest hill up they stand thinner, up to TOPS_BARE of them missing on the top.
HILL_MOODS = 4.4
TOPS_FROM = 0.5
TOPS_BARE = 0.3
# How far the foot of a tree stands from the edge of a town road at least, in cells.
ROAD_ROOM = 0.03
# Over how many cells the woods' greens turn darker or more golden, and by how much that makes
# their dark or golden trees likelier.
REGION_SPAN = 2.2
REGIONS = 0.7
DARK_BELOW = 0.2
GOLDEN_ABOVE = 0.84

# How far, in art pixels, a tree and its shadow reach from its foot: up the picture, and to either
# side or down it.
TREE_TALL = 8
TREE_WIDE = 5

KINDS = ("leafy", "pine", "jungle", "palm")
LEAFY, SPRUCE, JUNGLE, PALM = range(len(KINDS))
# Which of the looks a kind has in each size (nature.TREES) shows as each of a tree's moods: its
# plain looks, two taking turns, its dark one and its golden one.
MOODS = {"leafy": (0, 1, 2, 3), "pine": (0, 1, 2, 1), "jungle": (0, 1, 0, 2), "palm": (0, 0, 0, 0)}
PLAIN, DARK, GOLDEN = 0, 2, 3
SIZES = (YOUNG, GROWN, OLD)


@dataclass(frozen=True)
class Trees:
    """Trees worked out a chunk at a time: where each stands in art pixels, a whole one or between
    them, and its sprite; the point of the picture whose ground it is raised with, how far down the
    picture it stands among what else does, and whether it is wild (Scenery.wild); and how many art
    pixels that ground is lifted, where that is worked out already."""

    x: FloatArray
    y: FloatArray
    sprite: IntArray
    level_x: FloatArray
    level_y: FloatArray
    depth: FloatArray
    wild: BoolArray
    lift: FloatArray | None = None

    def clear_of(self, boxes: FloatArray, sizes: IntArray, anchors: IntArray) -> Trees:
        """Those of them standing clear of these boxes of the picture (TrackArt.raised_boxes): a
        tree whose foot lies in one, or beside it with its crown, as its sprite of these `sizes`
        and `anchors` is wide, reaching in, would show over the bridge it stands behind."""
        if not len(boxes) or not len(self.x):
            return self
        (left, top), (right, bottom) = boxes[:, :2].min(axis=0), boxes[:, 2:].max(axis=0)
        from_left = self.x - anchors[self.sprite, 0]
        to_right = from_left + sizes[self.sprite, 0]
        near = np.flatnonzero(
            (to_right > left) & (from_left < right) & (self.y > top) & (self.y < bottom)
        )
        hidden = (to_right[near, None] > boxes[:, 0]) & (from_left[near, None] < boxes[:, 2])
        hidden &= (self.y[near, None] > boxes[:, 1]) & (self.y[near, None] < boxes[:, 3])
        clear = np.ones(len(self.x), dtype=bool)
        clear[near[hidden.any(axis=1)]] = False
        kept = {field.name: getattr(self, field.name) for field in fields(self)}
        return Trees(**{name: of if of is None else of[clear] for name, of in kept.items()})


def tree_looks(sheet: SpriteSheet) -> npt.NDArray[np.int64]:
    """The sprite of each kind of tree (KINDS) in each size (SIZES) and mood (MOODS)."""
    found = np.zeros((len(KINDS), len(SIZES), 4), dtype=np.int64)
    for k, kind in enumerate(KINDS):
        looks = len(TREES[kind]) // len(SIZES)
        for size in range(len(SIZES)):
            for mood, look in enumerate(MOODS[kind]):
                found[k, size, mood] = sheet.index(f"{kind}_{size * looks + look}")
    return found


def trees_in(
    ground: Ground,
    looks: npt.NDArray[np.int64],
    left: int,
    top: int,
    width: int,
    rows: int,
) -> Trees:
    """The trees of the woods standing on the art pixels `width` across and `rows` down from
    (`left`, `top`), with the sprites `looks` (tree_looks) has for them."""
    gx, gy = (
        axis.ravel()
        for axis in np.meshgrid(
            np.arange(math.floor(left / TREE_GAP) - 1, math.floor((left + width) / TREE_GAP) + 1),
            np.arange(math.floor(top / TREE_GAP), math.floor((top + rows) / TREE_GAP) + 1),
        )
    )
    at_x, at_y = tree_spots(gx, gy)
    x, y = np.floor(at_x).astype(np.int64), np.floor(at_y).astype(np.int64)
    size = tree_sizes(gx, gy, at_x, at_y)
    here = (size >= 0) & (x >= left) & (x < left + width) & (y >= top) & (y < top + rows)
    here[here] = ground.woods_at(x[here], y[here])
    here[here] = ground.off_roads(x[here], y[here], ROAD_ROOM)
    gx, gy, x, y, size, at_x, at_y = (values[here] for values in (gx, gy, x, y, size, at_x, at_y))
    plane_x, plane_y, biomes, up = ground.trees_at(x, y)
    sunny = np.zeros(len(x), dtype=np.float32)
    lie = ground.elevation.lie(left, top, width, rows) if len(x) else None
    if lie is not None:
        at = lie.nearest(at_x, at_y)
        hilly = lie.hills[at]
        sunny = np.clip((lie.shade[at] - np.float32(LIGHT[2])) * HILL_MOODS, -0.8, 0.8) * hilly
        thin = np.clip((up - THINS_UP) / (1 - THINS_UP), 0, 1)
        bare = np.clip((lie.high[at] - TOPS_FROM) / (1 - TOPS_FROM), 0, 1) * TOPS_BARE * hilly
        stands = lie.shown[at] & (table_hash(gx, gy, 55) >= np.maximum(thin * THINNED_UP, bare))
        size = np.maximum(size - (table_hash(gx, gy, 56) < thin) - (thin > 0.7), 0)
        gx, gy, at_x, at_y, size, plane_x, plane_y, biomes, up, sunny = (
            values[stands]
            for values in (gx, gy, at_x, at_y, size, plane_x, plane_y, biomes, up, sunny)
        )
    kind = _kinds(gx, gy, plane_x, plane_y, biomes, up)
    region = noise(plane_x, plane_y, REGION_SPAN, 72) - 0.5
    mood = table_hash(gx, gy, 66) + region * REGIONS + sunny
    slot = PLAIN + (table_hash(gx, gy, 58) > 0.5)
    slot = np.where(mood < DARK_BELOW, DARK, np.where(mood > GOLDEN_ABOVE, GOLDEN, slot))
    at_x, at_y = at_x.astype(np.float64), at_y.astype(np.float64)
    wild = np.ones(len(at_x), dtype=bool)
    lift = np.zeros(len(at_x)) if lie is None else lie.lifted(at_x, at_y)
    return Trees(at_x, at_y, looks[kind, size, slot], at_x, at_y, at_y, wild, lift)


def tree_spots(gx: IntArray, gy: IntArray) -> tuple[Floats, Floats]:
    """Where in the picture the tree of each of these squares stands."""
    across = gx + 0.5 * (gy & 1) + 0.5 + SPREAD * (table_hash(gx, gy, 51) - 0.5)
    down = gy + 0.5 + SPREAD * (table_hash(gx, gy, 52) - 0.5)
    return (
        np.floor(across * TREE_GAP * SPOTS) / SPOTS,
        np.floor(down * TREE_GAP * SPOTS) / SPOTS,
    )


def tree_sizes(gx: IntArray, gy: IntArray, x: Floats, y: Floats) -> IntArray:
    """How big the tree of each square standing at (x, y) is, as its place in SIZES, or -1 where
    a thin patch leaves it out."""
    size = TREE_SIZE[0] + TREE_SIZE[1] * table_hash(gx, gy, 53)
    age = AGES[0] + (AGES[1] - AGES[0]) * noise(x, y, STAND_SPAN, 70)
    missing = np.clip((noise(x, y, THIN_SPAN, 71) - THIN_FROM) * 3, 0, THINNED)
    between = [(a + b) / 2 for a, b in ((YOUNG, GROWN), (GROWN, OLD))]
    return np.where(table_hash(gx, gy, 54) < missing, -1, np.digitize(size * age, between))


def _kinds(
    gx: IntArray,
    gy: IntArray,
    x: Floats,
    y: Floats,
    biomes: npt.NDArray[np.integer],
    up: Floats,
) -> IntArray:
    """What kind each tree standing at plane point (x, y), `up` of the way to the treeline, is, as
    its place in KINDS."""
    stands = np.clip((noise(x, y, SPRUCE_STANDS, 64) - 0.5) * 4 + 0.5, 0, 1)
    jungle: BoolArray = biomes == Biome.JUNGLE
    spruces = SPRUCES[0] + (SPRUCES[1] - SPRUCES[0]) * stands
    spruces = np.where(biomes == Biome.TAIGA, TAIGA_SPRUCES, spruces)
    spruces = spruces + (1 - spruces) * np.clip(up / SPRUCES_UP, 0, 1)
    spruce = ~jungle & (table_hash(gx, gy, 63) < spruces)
    palm = jungle & (table_hash(gx, gy, 69) < PALMS[0] + (PALMS[1] - PALMS[0]) * stands)
    broadleaved = np.where(jungle, JUNGLE, LEAFY)
    return np.where(spruce, SPRUCE, np.where(palm, PALM, broadleaved)).astype(np.int64)
