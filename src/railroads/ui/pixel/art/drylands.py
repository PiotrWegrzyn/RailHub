"""What stands about deserts and dry steppes (railroads.ui.pixel.drylands), as on a layout's sand:
low grey-green saltbushes, bare thorn bushes, tufts of straw-coloured grass, weathered boulders,
and by the water feathery tamarisks, each a model on its own soft shadow, measured in metres at the
scale of the buildings (railroads.ui.pixel.art.parts.METRE)."""

import math
import random
from collections.abc import Callable

import numpy as np
from PIL import Image

from railroads.ui.pixel.art.fillers import (
    LIGHT,
    _fill_dome,
    _fill_foliage,
    _fill_paste,
    _fill_ppm,
)
from railroads.ui.pixel.art.groves import METRES, M, _laid_over, _metres
from railroads.ui.pixel.art.nature import Greens, _on_shadow
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.noise import noise

SALTBUSH: tuple[Greens, ...] = (
    ((70, 74, 50), (122, 124, 86), (174, 170, 124)),
    ((80, 72, 46), (138, 124, 80), (188, 172, 118)),
)
TAMARISK: Greens = ((52, 72, 50), (96, 118, 80), (148, 162, 116))
THORN: Greens = ((74, 78, 42), (118, 122, 66), (160, 160, 96))
SANDSTONE: Greens = ((104, 76, 54), (164, 128, 92), (212, 184, 142))
TWIG: RGB = (112, 92, 70)
STRAW: tuple[RGB, ...] = ((196, 172, 108), (172, 146, 88), (214, 194, 134), (150, 126, 76))


def saltbush(look: int) -> Sprite:
    """A low rounded bush of small grey-green leaves, some gone straw-coloured with the drought."""
    rng = random.Random(701 + look)
    radius = (2.4, 3.2, 4.0, 2.8)[look % 4]

    def grown() -> Sprite:
        lumps = _fill_dome(rng, radius, radius * 0.5, lumps=10, squash=0.6)
        greens = SALTBUSH[look % len(SALTBUSH)]
        return _fill_foliage(lumps, greens, 710 + look, grain=0.2, ragged=0.42)

    return _on_shadow(_metres(grown), radius / METRES)


def thorn_bush(look: int) -> Sprite:
    """A thorn bush, a fan of bare grey stems forking up from one foot with few small leaves."""
    rng = random.Random(731 + look)
    tall = (4.4, 5.4, 3.7)[look % 3]

    def grown() -> Sprite:
        p = Painter(18, 12, (9, 10))
        leaves = []
        for n in range(8):
            lean = (n / 7 * 2 - 1) * rng.uniform(0.9, 1.1)
            foot = 0.28 * lean
            knee = (
                foot + lean * tall * 0.34,
                tall * rng.uniform(0.36, 0.5) * (1 - 0.3 * abs(lean)),
            )
            tone = shade(TWIG, 1.12 - 0.2 * (lean + 1) + rng.uniform(-0.08, 0.08))
            _bar(p, (foot * M, 0), (knee[0] * M, -knee[1] * M), 0.13 * M, tone)
            for fork in (-0.5, 0.05, 0.6):
                x = knee[0] + (0.45 * lean + fork * 0.55) * tall * 0.42 * rng.uniform(0.8, 1.2)
                up = min(knee[1] + tall * rng.uniform(0.3, 0.5), tall)
                _bar(p, (knee[0] * M, -knee[1] * M), (x * M, -up * M), 0.09 * M, tone)
                if rng.random() < 0.7:
                    leaves.append((x, 0.0, up, rng.uniform(0.24, 0.42)))
        crown = _fill_foliage(leaves, THORN, 740 + look, grain=0.16, ragged=0.6)
        return _laid_over(p.sprite(), crown)

    return _on_shadow(_metres(grown), 0.42 * tall / METRES)


def tussocks(look: int) -> Sprite:
    """Two or three tufts of dry grass, their blades arching out of one root."""
    rng = random.Random(761 + look)

    def grown() -> Sprite:
        p = Painter(16, 11, (8, 7))
        spots = [
            (-1.1 + 2.2 * n + rng.uniform(-0.5, 0.5), rng.uniform(-1.2, 1.2)) for n in range(2)
        ]
        if look % 2:
            spots.append((rng.uniform(-0.8, 0.8), rng.uniform(2.0, 3.0)))
        for x, y in sorted(spots, key=lambda spot: spot[1]):
            tall = rng.uniform(2.0, 2.7)
            for n in range(17):
                lean = (n / 8 - 1) * rng.uniform(0.85, 1.15)
                high = tall * (1 - 0.5 * lean * lean) * rng.uniform(0.75, 1.0)
                root = ((x + 0.1 * lean) * M, y / 2 * M)
                bend = ((x + 0.45 * lean) * M, (y / 2 - 0.7 * high) * M)
                tip = ((x + 1.05 * lean) * M, (y / 2 - high) * M)
                blade = shade(STRAW[n % len(STRAW)], 1.04 - 0.18 * lean)
                _bar(p, root, bend, 0.12 * M, blade)
                _bar(p, bend, tip, 0.08 * M, blade)
        return p.sprite()

    return _on_shadow(_metres(grown), 0.75)


def boulders(look: int) -> Sprite:
    """A few boulders of weathered sandstone, flaked into flat faces, half sunk in the sand."""
    rng = random.Random(791 + look)
    big = (2.0, 2.7, 2.3)[look % 3]

    def lying() -> Sprite:
        lying_at = [(0.0, 0.0, big)]
        for n in range(look % 3):
            side = -1 if n else 1
            lying_at.append((side * big * 1.3, rng.uniform(0.2, 1.4), big * rng.uniform(0.4, 0.6)))
        stones = [(x, y, _boulder(rng, r)) for x, y, r in lying_at]
        ppm = _fill_ppm()
        half = math.ceil(3.2 * big * ppm)
        picture = Image.new("RGBA", (2 * half, 2 * half), (0, 0, 0, 0))
        for x, y, stone in sorted(stones, key=lambda one: one[1]):
            _fill_paste(picture, stone, half + x * ppm, half + y * ppm / 2)
        return Sprite(picture, (half, half))

    return _on_shadow(_metres(lying), 0.42 * big)


# How many flat faces a boulder shows, and how flat they are against the round of it.
FACES = 9
FLAKED = 0.75


def _boulder(rng: random.Random, radius: float) -> Sprite:
    """One boulder about `radius` metres round: a lump cut into flat faces, each lit by the way it
    faces, banded with the layers of its stone, its foot lost in the sand."""
    ppm = _fill_ppm()
    half = math.ceil(1.35 * radius * ppm)
    yy, xx = np.mgrid[-half:half, -half:half].astype(np.float32) + 0.5
    x, y = xx / (radius * ppm), yy / (0.74 * radius * ppm) + 0.42
    seed = rng.randrange(1000)
    turn = np.arctan2(y, x)
    uneven = 1 + 0.16 * (noise(np.cos(turn) + 3, np.sin(turn) + 3, 0.6, seed) * 2 - 1)
    out = np.hypot(x, y) / uneven
    solid = (out < 1) & (y < 0.5 + 0.06 * np.sin(6 * x + seed))
    up = np.sqrt(np.clip(1 - out**2, 0, 1))
    faces = []
    for n in range(FACES):
        a = math.tau * (n + rng.uniform(-0.35, 0.35)) / FACES
        tilt = rng.uniform(0.35, 0.95)
        faces.append((math.cos(a) * tilt, math.sin(a) * tilt, math.sqrt(1 - tilt * tilt)))
    facing = np.stack([x * fx + y * fy + up * fz for fx, fy, fz in faces])
    best = facing.argmax(axis=0)
    flat = np.array(faces, dtype=np.float32)[best]
    normal = flat * FLAKED + np.stack([x, y, up], axis=-1) * (1 - FLAKED)
    lit = normal @ LIGHT.astype(np.float32)
    near = np.sort(facing, axis=0)
    crack = np.clip(1 - (near[-1] - near[-2]) * 26, 0, 1)
    layers = noise(x * 0.4, y - 0.15 * x, 0.16, seed + 1) - 0.5
    grain = noise(xx, yy, 1.6, seed + 2) - 0.5
    tone = np.clip(0.34 + 0.62 * lit + 0.16 * layers + 0.14 * grain - 0.12 * crack, 0, 1)
    dark, middle, light = (np.asarray(c, np.float32) for c in SANDSTONE)
    low = dark + (middle - dark) * np.clip(tone * 2, 0, 1)[..., None]
    high = middle + (light - middle) * np.clip(tone * 2 - 1, 0, 1)[..., None]
    pixels = np.zeros((*x.shape, 4), dtype=np.float32)
    pixels[..., :3] = np.where((tone > 0.5)[..., None], high, low)
    pixels[..., 3] = 255 * solid
    return Sprite(Image.fromarray(pixels.round().astype(np.uint8), "RGBA"), (half, half))


def tamarisk(look: int) -> Sprite:
    """A tamarisk, a big feathery bush of dusty green on several thin stems, by the water."""
    rng = random.Random(821 + look)
    radius = (2.9, 3.6, 3.2)[look % 3]

    def grown() -> Sprite:
        lumps = _fill_dome(rng, radius, radius * 0.85, lumps=14, squash=0.85)
        p = Painter(8, 6, (4, 5))
        for lean in (-0.5, 0.1, 0.55):
            top = (lean * radius * 0.6 * M, -radius * 0.6 * M)
            _bar(p, (0.12 * lean * M, 0), top, 0.14 * M, TWIG)
        leaves = _fill_foliage(lumps, TAMARISK, 830 + look, grain=0.2, ragged=0.5)
        return _laid_over(p.sprite(), leaves)

    return _on_shadow(_metres(grown), radius / METRES)


# Every thing of the dry lands by the name its sprites start with, with how many looks it has.
DRY_LAND: dict[str, tuple[Callable[[int], Sprite], int]] = {
    "saltbush": (saltbush, 4),
    "thorn_bush": (thorn_bush, 3),
    "tussocks": (tussocks, 4),
    "boulders": (boulders, 3),
    "tamarisk": (tamarisk, 3),
}
