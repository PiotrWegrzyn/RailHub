"""The beet fields sugar comes from in mild lands (railroads.ui.pixel.art.stands): sugar beet in rows,
each a rosette of big glossy leaves over the white shoulder of its root. Where the harvest has begun the
roots lie lifted in white rows on the bare earth, heaps of them wait for the cart, and people fork up the
rest."""

import math
import random
from functools import cache

from railroads.ui.pixel.art.groves import M, _metres
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.art.stands import Crop, Look, Stand, Thing, basket, hoe, person

# How much bigger than life the beets stand, how far apart they are along a row, in art pixels, and
# how many of them differ.
BIG = 1.6
GAP = 0.58
PLANTS = 18
EARTH: RGB = (128, 92, 62)
# Its leaves in the shade and in the light, their ribs, and its roots.
LOW_LEAF: RGB = (36, 84, 34)
TOP_LEAF: RGB = (118, 172, 62)
RIB: RGB = (176, 206, 124)
ROOT: RGB = (244, 236, 218)


@cache
def _plants(fine: float) -> tuple[Sprite, ...]:
    """The beets of a field, drawn `fine` pixels to an art pixel."""
    assert fine == fineness()
    return tuple(_metres(lambda n=n: _plant(n)) for n in range(PLANTS))


def _plant(seed: int) -> Sprite:
    """A sugar beet: leaves as long as a forearm springing up and out all round from the shoulder of
    the root, each broad and crinkled about its pale rib."""
    rng = random.Random(seed)
    p = Painter(8, 8, (4, 5.5))
    m = M * BIG
    p.blob(-0.42 * m, -0.16 * m, 0.5 * m, 0.16 * m, (34, 26, 18), 120)
    p.blob(-0.15 * m, -0.2 * m, 0.15 * m, 0.07 * m, shade(ROOT, 0.82))
    p.blob(-0.15 * m, -0.2 * m, 0.08 * m, 0.0, ROOT)
    many = 11
    ways = [math.tau * (n + rng.uniform(-0.3, 0.3)) / many for n in range(many)]
    for way in sorted(ways, key=math.sin):
        _leaf(p, way, rng.uniform(0.6, 0.78), rng.uniform(0.3, 0.52), rng, m)
    for _ in range(3):
        way = rng.uniform(0, math.tau)
        _leaf(p, way, rng.uniform(0.2, 0.34), rng.uniform(0.56, 0.7), rng, m)
    return p.sprite()


def _leaf(p: Painter, way: float, out: float, up: float, rng: random.Random, m: float) -> None:
    """A leaf growing `way` round from across the picture, `out` metres out and `up` high."""
    c, s = math.cos(way), math.sin(way)

    def at(t: float, aside: float = 0.0) -> Point:
        reach, rise = out * t**0.9, up * math.sin(math.pi * 0.7 * t) / math.sin(math.pi * 0.7)
        x, y = c * reach - s * aside, s * reach + c * aside
        return x * m, (y / 2 - rise - 0.08) * m

    wide = rng.uniform(0.17, 0.22)
    steps = (0.22, 0.42, 0.64, 0.86)
    swell = (0.45, 1.0, 1.0, 0.6)
    left = [at(t, wide * w) for t, w in zip(steps, swell, strict=True)]
    right = [at(t, -wide * w) for t, w in zip(steps, swell, strict=True)]
    light = min(
        1.0, max(0.0, 0.5 - 0.28 * c + 0.2 * s + 0.3 * (up - 0.55) + rng.uniform(-0.16, 0.16))
    )
    r, g, b = (round(a + (z - a) * light) for a, z in zip(LOW_LEAF, TOP_LEAF, strict=True))
    _bar(p, at(0.0), at(0.3), 0.06 * m, shade(RIB, 0.8))
    p.polygon([*left, at(1.0), *right[::-1]], (r, g, b))
    p.polygon([*right, at(1.0), at(0.22)], shade((r, g, b), 0.82))
    _bar(p, at(0.25), at(0.8), 0.035 * m, shade(RIB, 0.74 + 0.2 * light))


def _lay(field: Stand) -> None:
    """The low ridges the beets grow on, and the earth they were lifted from, loose and trodden."""
    under = field.ridges(shade(EARTH, 0.92), 0.2, 0.7)
    loose = field.earth(shade(EARTH, 1.08), 0.24) * (0.84 + 0.3 * field.noise(0.14, 15))[..., None]
    field.lay(under, loose)


def beet_field(look: Look, seed: int) -> Sprite:
    """A field of sugar beet, standing round the middle of its cell."""
    field = Stand(look, seed, SUGAR_BEET)
    _lay(field)
    things: list[Thing] = field.planted(_plants(field.k), GAP, 0.5)
    for n in range(SUGAR_BEET.rows):
        off = (n + 0.5) / SUGAR_BEET.rows - 0.5
        things += field.in_lands(field.cut_lands, 0.72, off, _lifted, 0.5)
    things += field.in_lands(field.cut_lands, 3.2, 0.04, _heap, 1.4)
    hands = (person(961, "man", hoe), person(962, "woman", _full), person(963, "man", hoe))
    return field.picture([*things, *field.at_work(hands)])


def beet_tuft(index: int) -> Sprite:
    """A tuft of sugar beet, standing round the middle of its stretch of a row."""
    field = Stand(SUGAR_BEET.looks[0], 900, SUGAR_BEET, index)
    _lay(field)
    return field.tuft_picture(field.planted(_plants(field.k), GAP, 0.5))


def _root(p: Painter, x: float, y: float, size: float, way: float, tone: float) -> None:
    """A beet's root lying at (`x`, `y`) metres, tapering to its tail `way` round."""
    c, s = math.cos(way), math.sin(way) * 0.5
    r = 0.15 * size * M
    x, y = x * M, y * M
    tail = (x + c * 0.5 * size * M, y + s * 0.5 * size * M)
    p.polygon(
        [(x - s * r * 1.6, y - r * 0.8), (x + s * r * 1.6, y + r * 0.8), tail],
        shade(ROOT, 0.84 * tone),
    )
    p.blob(x - r, y - r * 0.85, x + r, y + r * 0.85, shade(ROOT, 0.88 * tone))
    p.blob(x - r, y - r * 0.85, x + r * 0.6, y + r * 0.4, shade(ROOT, tone))
    p.blob(
        x - r * 0.4 - c * r * 0.7,
        y - r * 0.4,
        x + r * 0.2 - c * r * 0.7,
        y + r * 0.2,
        (150, 168, 96),
    )


def _lifted(seed: int):
    """Beets lifted and topped, lying on the earth, a few of their leaves beside them."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(6, 4, (3, 2.5))
        for _ in range(rng.choice((2, 3, 3))):
            x, y = rng.uniform(-0.9, 0.9), rng.uniform(-0.3, 0.3)
            p.blob((x - 0.2) * M, (y - 0.05) * M, (x + 0.42) * M, (y + 0.2) * M, (48, 34, 22), 110)
            _root(p, x, y, 1.3, rng.uniform(0, math.tau), rng.uniform(0.9, 1.0))
        if rng.random() < 0.5:
            x, y = rng.uniform(-0.8, 0.8) * M, rng.uniform(-0.2, 0.3) * M
            for _ in range(4):
                way = rng.uniform(0, math.tau)
                tip = (x + math.cos(way) * 0.34 * M, y + math.sin(way) * 0.17 * M)
                _bar(p, (x, y), tip, 0.12 * M, shade((122, 152, 66), rng.uniform(0.8, 1.15)))
        return p.sprite()

    return drawn


def _heap(seed: int):
    """Beets thrown together in a heap waiting for the cart."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(10, 8, (5, 6))
        p.blob(-1.5 * M, -0.35 * M, 2.3 * M, 0.6 * M, (30, 22, 14), 100)
        p.blob(-1.35 * M, -0.85 * M, 1.35 * M, 0.45 * M, shade(ROOT, 0.5))
        spots = []
        for _ in range(64):
            x, y = rng.uniform(-1.35, 1.35), rng.uniform(-0.8, 0.8)
            far = math.hypot(x / 1.35, y / 0.8)
            if far < 1:
                spots.append((y / 2 - 0.95 * (1 - far**1.4) * rng.uniform(0.85, 1.05), x, y))
        for high, x, _ in sorted(spots, key=lambda spot: spot[2]):
            _root(p, x, high, 1.35, rng.uniform(0, math.tau), rng.uniform(0.86, 1.02))
        return p.sprite()

    return drawn


def _full(p: Painter) -> None:
    """A basket of beets standing before somebody."""
    basket(p, -0.8, 0.1, ROOT, random.Random(6))


SUGAR_BEET = Crop("beet", 3, beet_field, beet_tuft)
