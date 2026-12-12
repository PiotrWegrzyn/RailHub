"""The ground of the parks, squares and markets of towns: mown lawn and paving, laid a sixth of a
cell at a time (GROUND_ANCHORS), between the cell's middle and the road along one of its edges, so
the buildings of a cell and what is laid out round them (railroads.ui.pixel.plots) stand on one
ground.

Both are worked out from points on the plane, in metres from the cell's middle, on one grid of
pixels for the whole cell, so the sixths of a cell join with no seam: the lawn in soft mown stripes
a little finer and greener than the meadow round the town, the paving of small pale setts laid in
fans, as squares are, with a ring of slabs round the middle and a border of them along the road."""

import math
from collections.abc import Callable, Sequence
from functools import partial

import numpy as np
from PIL import Image

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.art.painter import Sprite, fineness
from railroads.ui.pixel.noise import Floats, noise, table_hash

SIXTHS = 6
# Where each sixth's ground is anchored, by its side: the middle of it, rounded to whole art pixels
# across and down from its cell's, so the sixths share one grid of pixels at every zoom.
GROUND_ANCHORS: dict[int, tuple[int, int]] = {
    side: (
        round(PIXEL_CELL_WIDTH / 3 * math.cos(math.radians(60 * side))),
        round(PIXEL_CELL_WIDTH * TILT / 3 * math.sin(math.radians(60 * side))),
    )
    for side in range(SIXTHS)
}
# How far out from the middle of its cell the ground runs, to the road's own edge, half the road and
# its kerb in from the cell's, and how far past its sides under the next sixths', in metres.
REACH = (0.5 - 0.072) * CELL_METRES
OVERLAP = 0.3
# How many times finer than its pixels the ground is worked out, across and down.
FINER = (2, 3)

type Ground = Callable[[Floats, Floats], Floats]


def _hash(a: Floats, b: Floats, seed: int) -> Floats:
    return table_hash(np.floor(a).astype(np.int64), np.floor(b).astype(np.int64), seed)


def _edge_distance(x: Floats, y: Floats) -> tuple[Floats, Floats]:
    """How far in from the nearest edge of the ground of its cell each point lies, and how far
    along that edge."""
    best = np.full(x.shape, np.inf, dtype=np.float32)
    along = np.zeros(x.shape, dtype=np.float32)
    for side in range(SIXTHS):
        a = math.radians(60 * side)
        inward = REACH - (x * math.cos(a) + y * math.sin(a))
        nearer = inward < best
        best = np.where(nearer, inward, best)
        along = np.where(nearer, y * math.cos(a) - x * math.sin(a), along)
    return best.astype(np.float32), along.astype(np.float32)


LAWN = (104, 138, 64)
MOWN = (2.6, 0.032)
DAISIES = 0.012


def lawn(x: Floats, y: Floats) -> Floats:
    """A mown lawn."""
    broad, patch = noise(x, y, 9.0, 611) - 0.5, noise(x, y, 1.7, 612) - 0.5
    wide, deep = MOWN
    # The stripes run off at a slant, soft where one meets the next.
    stripe = np.sin(math.pi * (0.5 * x + 0.866 * y) / wide)
    tone = 1 + 0.12 * broad + 0.07 * patch + deep * np.clip(stripe * 2.5, -1, 1)
    blade = _hash(x / 0.11, y / 0.34 + _hash(x / 0.11, x * 0, 613) * 3, 614) - 0.5
    tone = tone + 0.15 * blade + 0.05 * (_hash(x / 0.3, y / 0.6, 615) - 0.5)
    colour = np.asarray(LAWN, np.float32) * tone[..., None].astype(np.float32)
    colour[..., 0] *= 1 + 0.10 * broad
    for share, petal, seed in ((DAISIES, (244, 242, 232), 616), (DAISIES / 2, (238, 206, 72), 619)):
        i, j = np.floor(x / 0.6), np.floor(y / 1.1)
        there = _hash(i, j, seed) < share * (1 + 2.5 * (noise(x, y, 6.0, seed) > 0.6))
        at_x = (i + 0.3 + 0.4 * _hash(i, j, seed + 1)) * 0.6
        at_y = (j + 0.3 + 0.4 * _hash(i, j, seed + 2)) * 1.1
        flower = there & (np.hypot((x - at_x) / 0.1, (y - at_y) / 0.2) < 1)
        colour[flower] = np.asarray(petal, np.float32)
    return colour


SETT = (0.62, 0.58)
FAN = (3.1, 0.62)
PAVING = (164, 157, 144)
SLABS = (184, 177, 162)
# Where the ring of slabs runs round the middle of the cell, how wide it is, and how wide the border
# along the road and its kerb are, in metres.
RING = (13.4, 0.9)
BORDER, KERB = 1.5, 0.4


def paving(x: Floats, y: Floats) -> Floats:
    """The paving of a square."""
    long, deep = SETT
    width, rise = FAN
    column = np.floor(x / width)
    across = x / width - column
    # Each column of setts is laid in arcs, which show from afar as rows of fans.
    bowed = y + rise * 4 * across * (1 - across) + 0.5 * width * (column % 2)
    row = np.floor(bowed / deep)
    down = bowed / deep - row
    step = x / long + 0.5 * (row % 2)
    stone = np.floor(step)
    beside = step - stone
    tone = 0.90 + 0.17 * _hash(stone, row + column * 37, 631)
    warm = _hash(stone, row + column * 37, 632) - 0.5
    joint = np.maximum(_joint(beside, 0.09), _joint(down, 0.13))
    worn = noise(x, y, 7.0, 633) - 0.5
    colour = np.asarray(PAVING, np.float32) * (tone * (1 + 0.10 * worn) - 0.24 * joint)[..., None]
    colour[..., 0] *= 1 + 0.05 * warm
    colour[..., 2] *= 1 - 0.05 * warm
    inward, along = _edge_distance(x, y)
    middle = np.hypot(x, y)
    far, broad = RING
    around = np.arctan2(y, x) * far
    ring = np.abs(middle - far) < broad / 2
    border = (inward < KERB + BORDER) & (inward >= KERB)
    colour = np.where(ring[..., None], _slabs(around / 1.06, (middle - far) / broad + 0.5), colour)
    colour = np.where(border[..., None], _slabs(along / 1.5, (inward - KERB) / BORDER), colour)
    kerb = inward < KERB
    colour = np.where(kerb[..., None], _slabs(along / 1.25, inward / KERB) * 1.04, colour)
    for line in (KERB, KERB + BORDER):
        colour *= np.where(np.abs(inward - line) < 0.05, 0.78, 1.0)[..., None]
    for line in (far - broad / 2, far + broad / 2):
        colour *= np.where(np.abs(middle - line) < 0.05, 0.82, 1.0)[..., None]
    return colour.astype(np.float32)


def _joint(share: Floats, half: float) -> Floats:
    """How deep in the joint round a stone each point lies, by how far along the stone it is."""
    return np.clip(1 - np.minimum(share, 1 - share) / half, 0, 1)


def _slabs(along: Floats, across: Floats) -> Floats:
    """Slabs laid end to end."""
    slab = np.floor(along)
    tone = 0.94 + 0.10 * _hash(slab, slab * 3, 641) - 0.22 * _joint(along - slab, 0.04)
    tone = tone - 0.05 * np.clip(np.abs(across - 0.5) * 2 - 0.8, 0, 1)
    return np.asarray(SLABS, np.float32) * tone[..., None].astype(np.float32)


def ground(lay: Ground, side: int) -> Sprite:
    """The sixth between a cell's middle and its edge `side` laid with `lay`."""
    a = math.radians(60 * side)
    c, n = math.cos(a), math.sin(a)
    out = REACH / math.cos(math.pi / 6)
    corners = [(0.0, 0.0)]
    corners += [(out * math.cos(a + t), out * math.sin(a + t)) for t in (-math.pi / 6, math.pi / 6)]

    def inside(x: Floats, y: Floats) -> Floats:
        rho, lam = x * c + y * n, y * c - x * n
        sides = np.minimum(0.5 * rho + 0.866 * lam, 0.5 * rho - 0.866 * lam) + OVERLAP
        return np.minimum(REACH - rho, sides)

    return _laid(lay, inside, corners, GROUND_ANCHORS[side])


def kerb(line: int) -> Sprite:
    """The kerb along the side between the sixths `line` and the next of a cell, from its middle
    out to the road, where the paving of one ends against other ground."""
    a = math.radians(60 * line + 30)
    c, n = math.cos(a), math.sin(a)
    out = REACH / math.cos(math.pi / 6)

    def inside(x: Floats, y: Floats) -> Floats:
        along, aside = x * c + y * n, y * c - x * n
        return np.minimum(np.minimum(along + KERB, out - along), OVERLAP + 0.1 - np.abs(aside))

    def stones(x: Floats, y: Floats) -> Floats:
        along, aside = x * c + y * n, y * c - x * n
        return _slabs(along / 1.25, aside + 0.5) * np.float32(1.04)

    return _laid(stones, inside, [(0.0, 0.0), (out * c, out * n)], (0, 0))


def _laid(
    lay: Ground, inside: Ground, corners: list[tuple[float, float]], anchor: tuple[int, int]
) -> Sprite:
    """The ground `lay` lays wherever a point lies `inside`, as far in as that says in metres,
    within its `corners`, anchored so many art pixels from the middle of its cell."""
    k = fineness()
    ppm = k * PIXEL_CELL_WIDTH / CELL_METRES
    left = math.floor(min(x for x, _ in corners) * ppm) - 5
    right = math.ceil(max(x for x, _ in corners) * ppm) + 5
    top = math.floor(min(y for _, y in corners) * ppm * TILT) - 5
    bottom = math.ceil(max(y for _, y in corners) * ppm * TILT) + 5
    fine_x, fine_y = FINER
    xs = (np.arange((right - left) * fine_x, dtype=np.float32) + 0.5) / fine_x + left
    ys = (np.arange((bottom - top) * fine_y, dtype=np.float32) + 0.5) / fine_y + top
    x, y = np.meshgrid(xs / np.float32(ppm), ys / np.float32(ppm * TILT))
    cover = np.clip(inside(x, y) / 0.08 + 0.5, 0, 1).astype(np.float32)
    rgba = np.dstack([lay(x, y) * cover[..., None], cover * 255])
    shape = (bottom - top, fine_y, right - left, fine_x, 4)
    rgba = rgba.reshape(shape).mean(axis=(1, 3))
    solid = np.maximum(rgba[..., 3:] / 255, 1e-6)
    rgba[..., :3] = np.where(rgba[..., 3:] > 0, rgba[..., :3] / solid, 0)
    picture = Image.fromarray(np.clip(rgba.round(), 0, 255).astype(np.uint8), "RGBA")
    box = picture.getbbox() or (0, 0, 1, 1)
    ax, ay = (at * k for at in anchor)
    return Sprite(picture.crop(box), (round(ax) - left - box[0], round(ay) - top - box[1]))


GROUNDS: dict[str, Ground] = {"lawn": lawn, "paving": paving}


def ground_name(name: str, side: int) -> str:
    """The sprite of one of GROUNDS over the sixth of a cell along its edge `side`."""
    return f"plot_{name}_{side}"


def kerbs(grounds: Sequence[str | None]) -> list[str]:
    """The kerbs a cell needs, given which of GROUNDS lies on each of its sixths, if any: along each
    side between paving and anything else."""
    return [
        f"plot_kerb_{line}"
        for line in range(SIXTHS)
        if (grounds[line] == "paving") != (grounds[(line + 1) % SIXTHS] == "paving")
    ]


PLOT_GROUNDS: dict[str, Callable[[], Sprite]] = {
    **{
        ground_name(name, side): partial(ground, lay, side)
        for name, lay in GROUNDS.items()
        for side in range(SIXTHS)
    },
    **{f"plot_kerb_{line}": partial(kerb, line) for line in range(SIXTHS)},
}
