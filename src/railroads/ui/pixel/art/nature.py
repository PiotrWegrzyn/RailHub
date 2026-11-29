"""Trees and rocks. A tree standing alone is one of the woods' trees (railroads.ui.pixel.ground)
taken out of them: a leafy tree, a spruce or a savanna acacia with a flatter crown on a longer
trunk."""

import math

import numpy as np
from PIL import Image

from railroads.ui.pixel.art.painter import (
    ROCK,
    Painter,
    Sprite,
    fineness,
    shade,
)
from railroads.ui.pixel.noise import noise
from railroads.ui.pixel.relief import SHADOW_TINT
from railroads.ui.pixel.sheet import FINEST

F32 = np.float32
# Trees are drawn this many pixels to an art pixel and shrunk to the fineness asked for, so they
# keep the same shape at every zoom.
DRAWN_AT = 2


def _standing(
    crown: np.ndarray,
    solid: np.ndarray,
    stem: np.ndarray,
    bark: np.ndarray,
    foot: tuple[float, float],
    k: int,
    shadow: bool = True,
) -> Sprite:
    """The tree's picture, its stem under its crown, standing on a soft shadow at its foot if
    `shadow`."""
    rows, cols = stem.shape
    picture = np.zeros((rows, cols, 4), np.uint8)
    picture[stem, :3] = np.clip(bark[stem], 0, 255)
    picture[stem, 3] = 255
    crown_rows = crown.shape[0]
    picture[:crown_rows][solid, :3] = np.clip(crown[solid], 0, 255)
    picture[:crown_rows][solid, 3] = 255
    image = Image.fromarray(picture, "RGBA")
    unit = fineness()
    shrink = unit / k
    fx, fy = foot[0] * shrink, foot[1] * shrink
    if shrink != 1:
        size = (max(1, round(cols * shrink)), max(1, round(rows * shrink)))
        blow_up = Image.Resampling.BILINEAR if shrink > 1 else Image.Resampling.BOX
        image = image.resize(size, blow_up)
    p = Painter(image.width / unit + 4, image.height / unit + 2, (fx / unit + 2, fy / unit))
    if shadow:
        p.shadow(image.width / unit / 4, 1.2)
    p.image.alpha_composite(image, (p.anchor[0] - round(fx), p.anchor[1] - round(fy)))
    return p.sprite()


def _drawn_at() -> int:
    """How many pixels a tree is drawn at for every art pixel before it is shrunk to the
    fineness asked: DRAWN_AT, or as many as that fineness for trees drawn bigger up close."""
    return max(DRAWN_AT, math.ceil(fineness()))


def rocks() -> Sprite:
    p = Painter(14, 10, (7, 7))
    p.shadow(5, 1.5)
    p.polygon([(-6, 1), (-4, -4), (0, -6), (3, -2), (2, 1)], ROCK, shade(ROCK, 0.55))
    p.polygon([(-4, -4), (0, -6), (-1, -2)], shade(ROCK, 1.25))
    p.polygon([(1, 1), (3, -3), (6, -1), (5, 2)], shade(ROCK, 0.9), shade(ROCK, 0.5))
    return p.sprite()


# A tree standing alone is one of the woods' trees taken out of them, worked out no finer than they
# are (FINEST pixels to an art pixel) and blown up as smoothly (railroads.ui.pixel.ground),
# drawn by their own rules: its crown one of theirs, as big and lit and coloured the same, seen
# whole with its trunk below as the front row of the woods shows it. Each look is a crown of
# CROWN_SIZE[0] + CROWN_SIZE[1] times its SIZES share, its TONES share of the way between its
# kind's two greens; an acacia's crown is ACACIA_SPREAD wider than high and its trunk
# ACACIA_TRUNK times as long.
LONE_SIZES = (0.0, 0.2, 0.4)
LONE_TONES = (0.2, 0.6, 1.0)
ACACIA_SPREAD = (1.25, 0.75)
ACACIA_TRUNK = 2.0


def woods_tree(kind: str, look: int) -> Sprite:
    """A tree of the woods standing alone: 'leafy', 'pine' or 'acacia', in one of three looks."""
    from railroads.ui.pixel.ground_palette import CROWN_SIZE

    radius = CROWN_SIZE[0] + CROWN_SIZE[1] * LONE_SIZES[look]
    return grown_tree(kind, radius, LONE_TONES[look], 11 + look)


def grown_tree(
    kind: str,
    radius: float,
    tone: float,
    seed: int,
    trunk: float | None = None,
    shadow: bool = True,
    grain: float = 40.0,
) -> Sprite:
    """A tree of the woods, 'leafy', 'pine' or 'acacia', its crown `radius` art pixels round and
    `tone` of the way between its kind's two greens, its clumps of leaves picked by `seed` and
    the grain of its leaves by `grain`; its trunk `trunk` art pixels long below its crown, a tree
    of the woods' if not given and none for a bush, as thick as theirs but thinner under a crown
    smaller than theirs; standing on a soft shadow if `shadow`."""
    from railroads.ui.pixel import ground as woods
    from railroads.ui.pixel.ground_palette import (
        BRANCH,
        CONIFER_CROWNS,
        CROWN_DARKEST,
        CROWN_DEPTH,
        CROWN_LIGHT,
        CROWN_RIM,
        CROWN_SHINE,
        CROWN_SIZE,
        CROWN_TONES,
        HOLLOW_DARK,
        LEAF_GRAIN,
        LEAFY_CROWNS,
        LUMPS,
        TRUNK_BARK,
        TRUNK_HALF,
        TRUNK_LENGTH,
        WOODS_SIDE,
    )

    k = min(_drawn_at(), FINEST)
    acacia = kind == "acacia"
    wide, high = ACACIA_SPREAD if acacia else (1.0, 1.0)
    if trunk is None:
        trunk = (TRUNK_LENGTH[0] + TRUNK_LENGTH[1] * 0.5) * (ACACIA_TRUNK if acacia else 1.0)
    half_w, top = radius * wide + 1, radius * high + 1
    cols = math.ceil(2 * half_w * k)
    rows = math.ceil((top + radius * high + trunk + 1) * k)
    yy, xx = np.mgrid[0:rows, 0:cols].astype(F32)
    qx, qy = (xx + 0.5) / k - half_w, (yy + 0.5) / k - top
    dx, dy = (qx / wide).ravel(), (qy / high).ravel()
    r = np.full(dx.shape, radius, F32)
    px, py = (qx.ravel() + grain).astype(F32), (qy.ravel() + grain).astype(F32)
    grain = noise(px, py, LEAF_GRAIN, 68) - 0.5
    height = (1 - (dx * dx + dy * dy) / (radius * radius) + LUMPS * grain).astype(F32)
    conifer = np.full(dx.shape, kind == "pine")
    palm = np.zeros(dx.shape, dtype=bool)
    g = np.full(dx.shape, seed, np.int64)
    solid, facing, hollow, branch, depth, height = woods._crown_detail(
        px,
        py,
        dx,
        dy,
        r,
        height,
        conifer,
        palm,
        g,
        g + 3,
    )
    solid &= height > 0
    s = np.clip(facing, 0, 1)
    lit = np.clip(1 + 1.3 * (s - CROWN_LIGHT[2]), 0.5, 1.35)
    dark = np.clip((0.45 - s) * 2, 0, 1)
    deep = CROWN_DEPTH + (1 - CROWN_DEPTH) * np.sqrt(np.clip(height * 2, 0, 1))
    rim = np.where(height < CROWN_RIM[0], (1 + CROWN_RIM[1]) / 2, 1.0) * depth
    shine = 1 + np.clip(s - CROWN_SHINE[0], 0, 1) * CROWN_SHINE[1] * 5
    edge = np.clip(dy / radius * 1.5 + 0.3, 0, 1)
    light = lit * (1 - dark * 0.35) * deep * rim * shine * (1 - (1 - WOODS_SIDE) * edge)
    greens = CONIFER_CROWNS if kind == "pine" else LEAFY_CROWNS
    green = greens[0] + (greens[1] - greens[0]) * (tone * CROWN_TONES)
    if acacia:
        green = green * np.array((1.12, 1.02, 0.86), F32)
    leaves = green * np.maximum(light, CROWN_DARKEST)[:, None]
    leaves *= 1 - (np.maximum(dark, edge) * 0.6)[:, None] * (1 - SHADOW_TINT)
    leaves[hollow] *= HOLLOW_DARK
    leaves[branch] = BRANCH * (0.8 + 0.3 * s[branch])[:, None] * (1 - 0.5 * (1 - SHADOW_TINT))
    crown = leaves.reshape(rows, cols, 3)
    solid = solid.reshape(rows, cols)
    reach = qy - radius * high * 0.55
    stem = (np.abs(qx) < TRUNK_HALF * min(1.0, radius / CROWN_SIZE[0])) & (reach > 0)
    stem &= qy < radius * high + trunk
    out = np.clip((qy - radius * high) / max(trunk, 1e-3), 0, 1)
    bark = TRUNK_BARK * (np.where(qx < 0, 1.15, 0.8) * (0.55 + 0.45 * out))[..., None]
    stem &= ~solid
    foot = (half_w * k, (radius * high + top + trunk) * k)
    return _standing(crown, solid, stem, bark.astype(F32), foot, k, shadow)
