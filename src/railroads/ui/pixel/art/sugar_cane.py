"""The cane fields of sugar estates (railroads.ui.pixel.art.stands): sugar cane twice as tall as a man,
its jointed canes showing under a surf of long leaves, here and there a silver plume. Where the harvest
has begun the ground is strewn with the dry leaves stripped off, the canes lie cut in heaps, and men
with knives cut the rest."""

import math
import random
from functools import cache

import numpy as np

from railroads.ui.pixel.art.groves import M, _metres
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.art.stands import Crop, Look, Stand, Thing, person
from railroads.ui.pixel.noise import noise

# How far apart the stools of cane are along a row, in art pixels, and how many of them differ.
GAP = 0.6
STOOLS = 16
EARTH: RGB = (138, 96, 62)
# Its canes, its leaves in the shade and in the light, its plumes, and its leaves once dry.
CANE: tuple[RGB, RGB] = ((176, 150, 96), (142, 112, 104))
LOW_LEAF: RGB = (74, 124, 52)
TOP_LEAF: RGB = (186, 218, 116)
PLUME: RGB = (232, 226, 214)
TRASH: RGB = (216, 190, 128)


@cache
def _stools(fine: float) -> tuple[Sprite, ...]:
    """The stools of a field, drawn `fine` pixels to an art pixel."""
    assert fine == fineness()
    return tuple(_metres(lambda n=n: _stool(n)) for n in range(STOOLS))


def _stool(seed: int) -> Sprite:
    """A stool of sugar cane: half a dozen canes from one root, jointed and bare below, and long
    narrow leaves springing from their tops and arching over."""
    rng = random.Random(seed)
    p = Painter(14, 16, (7, 14))
    p.blob(-0.5 * M, -2.3 * M, 0.5 * M, -0.7 * M, (46, 78, 36))
    tops: list[tuple[Point, float]] = []
    for n in range(6):
        x = (n / 5 - 0.5) * 0.95 + rng.uniform(-0.06, 0.06)
        tall, lean = rng.uniform(2.2, 2.8), x * 0.35
        colour = rng.choice(CANE)
        foot, top = (x * M, 0.08 * M * (n % 2)), ((x + lean) * M, -tall * M)
        _bar(p, foot, top, 0.13 * M, shade(colour, 1.08 - 0.3 * x))
        for k in range(1, 7):
            t = k / 7
            jx, jy = foot[0] + (top[0] - foot[0]) * t, foot[1] + (top[1] - foot[1]) * t
            _bar(p, (jx - 0.07 * M, jy), (jx + 0.07 * M, jy), 0.06 * M, shade(colour, 0.6))
        tops.append((top, x))
    leaves = []
    for (x0, y0), x in tops:
        for _ in range(5):
            leaves.append((x0, y0 + rng.uniform(-0.1, 0.9) * M, rng.uniform(-1, 1) + x * 0.6))
    rng.shuffle(leaves)
    for x0, y0, way in leaves:
        long = rng.uniform(1.1, 1.7)
        rise, drop = rng.uniform(0.6, 1.1), rng.uniform(0.5, 1.3)
        points = []
        for k in range(7):
            a = k / 6
            up = rise * math.sin(math.pi * min(a * 0.85, 1)) - drop * a**2.4
            points.append((x0 + way * long * a**0.8 * M, y0 - up * M))
        light = min(1, max(0, 0.55 - 0.35 * way + rng.uniform(-0.25, 0.25)))
        r, g, b = (round(u + (v - u) * light) for u, v in zip(LOW_LEAF, TOP_LEAF, strict=True))
        for k, wide in enumerate((0.1, 0.13, 0.12, 0.1, 0.07, 0.05)):
            tone = 1.06 if k in (1, 2, 3) else 0.9
            _bar(p, points[k], points[k + 1], wide * M, shade((r, g, b), tone))
    if rng.random() < 0.3:
        (x0, y0), x = rng.choice(tops)
        for n in range(7):
            side = (n / 6 - 0.5) * 0.5
            tip = (x0 + (side + 0.1) * M, y0 - (1.25 - abs(side)) * M)
            _bar(p, (x0, y0 - 0.45 * M), tip, 0.06 * M, shade(PLUME, 1.0 - 0.2 * side))
    return p.sprite()


def _lay(field: Stand) -> None:
    """The earth under the cane, and the dry leaves strewn over it where it is cut."""
    under = field.ridges(shade(EARTH, 0.72), 0.2, 0.6)
    bare = field.ridges(shade(EARTH, 1.1), 0.2, 0.84)
    combed = noise(field.along / 0.42, field.across / 0.07, 1.0, 16).astype(np.float32)
    loose = noise(field.along / 0.1, field.across / 0.3, 1.0, 18).astype(np.float32)
    trash = np.asarray(TRASH, np.float32) * (0.74 + 0.3 * combed + 0.16 * loose)[..., None]
    share = np.clip(0.45 + 0.5 * field.noise(0.8, 17) + 0.3 * (combed - 0.5), 0, 0.92)[..., None]
    field.lay(under, bare + (trash - bare) * share)


def cane_field(look: Look, seed: int) -> Sprite:
    """A field of sugar cane, standing round the middle of its cell."""
    field = Stand(look, seed, SUGAR_CANE)
    _lay(field)
    things: list[Thing] = field.planted(_stools(field.k), GAP)
    things += field.in_lands(field.cut_lands, 3.4, 0.1, _cut_canes, 1.5)
    hands = (person(981, "man", _knife), person(982, "man", _knife), person(983, "man", _bundle))
    return field.picture([*things, *field.at_work(hands)])


def cane_tuft(index: int) -> Sprite:
    """A tuft of sugar cane, standing round the middle of its stretch of a row."""
    field = Stand(SUGAR_CANE.looks[0], 900, SUGAR_CANE, index)
    _lay(field)
    return field.tuft_picture(field.planted(_stools(field.k), GAP))


def _cut_canes(seed: int):
    """Canes cut and stripped, laid together in a heap ready for the cart."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(10, 7, (5, 5))
        p.blob(-1.5 * M, -0.3 * M, 2.1 * M, 0.5 * M, (28, 20, 14), 84)
        for n in range(26):
            near = n / 25
            high = 0.7 * (1 - abs(near * 2 - 1)) * rng.uniform(0.7, 1.1)
            y = -0.35 + 0.65 * near - high
            x = rng.uniform(-0.2, 0.2)
            colour = shade(rng.choice(CANE), rng.uniform(0.9, 1.25))
            _bar(
                p,
                ((x - 1.35) * M, (y - 0.36) * M),
                ((x + 1.25) * M, (y + 0.36) * M),
                0.12 * M,
                colour,
            )
            r = 0.07 * M
            cx, cy = (x + 1.25) * M, (y + 0.36) * M
            p.blob(cx - r, cy - r, cx + r, cy + r, (240, 226, 176))
        return p.sprite()

    return drawn


def _knife(p: Painter) -> None:
    """A cane knife raised to cut."""
    _bar(p, (-0.2 * M, -1.25 * M), (-0.55 * M, -1.7 * M), 0.08 * M, (110, 82, 56))
    _bar(p, (-0.5 * M, -1.65 * M), (-0.85 * M, -2.1 * M), 0.13 * M, (200, 204, 208))


def _bundle(p: Painter) -> None:
    """A bundle of canes carried on a shoulder."""
    for n in range(5):
        y = -1.45 + 0.07 * n
        colour = shade(CANE[n % 2], 1.1)
        _bar(p, (-1.1 * M, (y - 0.12) * M), (0.9 * M, (y + 0.12) * M), 0.1 * M, colour)


SUGAR_CANE = Crop("cane", 2, cane_field, cane_tuft, tall=1.3)
