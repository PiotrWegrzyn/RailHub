"""The maize fields of maize farms (railroads.ui.pixel.art.stands): maize far taller than a man,
every plant with its arching leaves, a golden tassel at its top and a cob in its husk. Where the
harvest has begun the stalks stand in shocks on the stubble, with pumpkins grown between them, and
men cut the rest and fill their baskets with cobs."""

import math
import random
from functools import cache

import numpy as np

from railroads.ui.building_spots import field_middle
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.art.groves import M, _metres
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.art.stands import Crop, Look, Stand, Thing, basket, person, scythe

# How much bigger than life maize stands, so its leaves and cobs can be made out, how far apart its
# plants are along a row, in art pixels, and how many of them differ.
BIG = 1.35
GAP = 0.45
PLANTS = 18
EARTH: RGB = (122, 94, 60)
# Its leaves at its foot and at its top, its tassels, its cobs and the husks round them.
LOW_LEAF: RGB = (64, 106, 36)
TOP_LEAF: RGB = (164, 200, 80)
TASSEL: tuple[RGB, RGB] = ((216, 178, 84), (250, 220, 122))
COB: RGB = (246, 200, 62)
HUSK: RGB = (196, 206, 126)
# The disc a flying saucer presses flat, how far it reaches from its middle in art pixels, and the
# streaks its stalks are swirled in.
SAUCER_CIRCLE = 5.8
SPOKES = 14
FLATTENED: RGB = (206, 204, 116)
# Its stalks cut and dried, and pumpkins.
DRY: RGB = (204, 176, 112)
PUMPKIN: RGB = (232, 128, 36)


def _mixed(low: RGB, high: RGB, share: float) -> RGB:
    r, g, b = (round(a + (c - a) * share) for a, c in zip(low, high, strict=True))
    return r, g, b


@cache
def _plants(fine: float) -> tuple[Sprite, ...]:
    """The plants of a field, drawn `fine` pixels to an art pixel."""
    assert fine == fineness()
    return tuple(_metres(lambda n=n: _plant(n)) for n in range(PLANTS))


def _plant(seed: int) -> Sprite:
    """A plant of maize: leaves arching over to either side of its stalk in turn, dark inside, a cob
    half out of its husk against it, and the tassel over them."""
    rng = random.Random(seed)
    m = M * BIG
    p = Painter(12, 16, (6, 14))
    tall, lean = rng.uniform(2.35, 2.75), rng.uniform(-0.12, 0.12)

    def stem(t: float) -> Point:
        return lean * t * m, -tall * t * m

    p.blob(-0.34 * m, -1.75 * m, 0.34 * m, -0.2 * m, (40, 62, 26))
    _bar(p, stem(0), stem(1), 0.13 * m, (92, 118, 50))
    side = rng.choice((-1, 1))
    for n in range(8):
        t = 0.14 + 0.1 * n + rng.uniform(-0.02, 0.02)
        way = side if n % 2 else -side
        long = rng.uniform(0.75, 1.05) * (1.0 if n < 6 else 0.75)
        rise, drop = rng.uniform(0.28, 0.56), rng.uniform(0.15, 0.6)
        x0, y0 = stem(t)
        points = []
        for k in range(6):
            a = k / 5
            up = rise * math.sin(math.pi * min(a * 0.9, 1)) - drop * a * a
            points.append((x0 + way * long * 0.8 * a**0.85 * m, y0 - up * m))
        leaf = _mixed(LOW_LEAF, TOP_LEAF, min(1, 0.2 + 0.95 * t))
        tone = (0.5 + 0.5 * t) * (1.12 if way < 0 else 0.9) * rng.uniform(0.9, 1.1)
        for k, wide in enumerate((0.16, 0.19, 0.17, 0.12, 0.07)):
            lit = tone * (1.08 if k < 2 else 0.95)
            _bar(p, points[k], points[k + 1], wide * m, shade(leaf, lit))
    if rng.random() < 0.75:
        x, y = stem(rng.uniform(0.42, 0.52))
        x += rng.choice((-0.12, 0.12)) * m
        p.blob(x - 0.1 * m, y - 0.3 * m, x + 0.11 * m, y + 0.14 * m, HUSK)
        p.blob(x - 0.08 * m, y - 0.34 * m, x + 0.09 * m, y + 0.04 * m, COB)
        p.blob(x - 0.06 * m, y - 0.3 * m, x + 0.01 * m, y - 0.04 * m, shade(COB, 1.14))
    x, y = stem(1)
    for a in (-0.75, -0.28, 0.2, 0.7):
        tip = (x + math.sin(a) * 0.5 * m, y - math.cos(a) * 0.52 * m)
        _bar(p, (x, y + 0.1 * m), tip, 0.065 * m, _mixed(*TASSEL, rng.random()))
    return p.sprite()


def _lay(field: Stand) -> None:
    """The earth under the maize, and the short stumps of the stalks in rows where it is cut."""
    under = field.ridges(shade(EARTH, 0.8), 0.2, 0.55)
    bare = field.ridges(shade(EARTH, 1.16), 0.24, 0.8)
    field.lay(under, bare)
    row = np.abs(field.in_row - 0.5) < 0.1
    along = np.abs((field.along / GAP) % 1 - 0.5) < 0.16
    stumps = field.cut & row & along
    tall = np.where(stumps, 0.16 * field.k, 0)
    ramp = (shade(DRY, 0.6), DRY, shade(DRY, 1.2))
    field.stalks(stumps, tall, 0.9 + 0.2 * field.random(), ramp, 0)


def maize_stand(look: Look, seed: int) -> Sprite:
    """A field of maize, standing round the middle of its cell."""
    field = Stand(look, seed, MAIZE)
    _lay(field)
    things: list[Thing] = field.planted(_plants(field.k), GAP)
    things += field.in_lands(field.cut_lands, 3.2, 0.08, _shock, 1.5)
    things += field.in_lands(field.cut_lands, 1.25, -0.24, _pumpkin, 0.8)
    things += field.in_lands(field.cut_lands, 1.7, 0.36, _pumpkin, 0.8)
    hands = (person(961, "man", scythe), person(962, "man", _cobs), person(963, "woman", _cobs))
    return field.picture([*things, *field.at_work(hands)])


def maize_tuft(index: int) -> Sprite:
    """A tuft of maize, standing round the middle of its stretch of a row."""
    field = Stand(MAIZE.looks[0], 900, MAIZE, index)
    _lay(field)
    return field.tuft_picture(field.planted(_plants(field.k), GAP))


def _shock(seed: int):
    """A shock: stalks of maize stood up together in a tall tent and tied near the top, their dry
    leaves hanging and a few cobs showing."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(12, 14, (6, 11))
        p.blob(-1.1 * M, -0.5 * M, 2.8 * M, 0.7 * M, (26, 22, 14), 84)
        tall = rng.uniform(3.0, 3.4)
        for n in range(70):
            side = rng.uniform(-1, 1)
            near = n / 69
            foot = (1.25 * side * M, (-0.4 + 0.85 * near * (1 - 0.5 * side * side)) * M)
            flare = rng.uniform(0.1, 0.34)
            top = (flare * side * M, -(tall - 0.3 * abs(side) + rng.uniform(-0.2, 0.2)) * M)
            tone = 1.06 - 0.3 * side + rng.uniform(-0.14, 0.14) - 0.12 * (1 - near)
            _bar(p, foot, top, 0.13 * M, shade(DRY, tone))
            if n % 5 == 0:
                x, y = foot[0] * 0.5 + top[0] * 0.5, foot[1] * 0.5 + top[1] * 0.5
                droop = (x + rng.choice((-0.5, 0.5)) * M, y + 0.45 * M)
                _bar(p, (x, y), droop, 0.12 * M, shade(DRY, tone * 0.85))
        for _ in range(4):
            x, y = rng.uniform(-0.6, 0.5) * M, -rng.uniform(0.7, 1.7) * M
            p.blob(x - 0.1 * M, y - 0.22 * M, x + 0.11 * M, y + 0.2 * M, COB)
        band = -(tall * 0.72) * M
        _bar(p, (-0.46 * M, band), (0.46 * M, band), 0.12 * M, (140, 108, 60))
        return p.sprite()

    return drawn


def _pumpkin(seed: int):
    """A pumpkin lying among its leaves, or only the leaves."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(6, 5, (3, 3.5))
        size = rng.uniform(0.34, 0.5)
        for _ in range(5):
            x, y = rng.uniform(-0.8, 0.8) * M, rng.uniform(-0.22, 0.22) * M
            r = rng.uniform(0.18, 0.3) * M
            p.blob(
                x - r, y - r * 0.6, x + r, y + r * 0.6, shade((84, 122, 46), rng.uniform(0.8, 1.2))
            )
        if rng.random() < 0.7:
            r = size * M
            p.blob(-r * 0.8, -r * 0.1, r * 1.7, r * 0.6, (24, 20, 12), 90)
            p.blob(-r, -r * 1.35, r, r * 0.3, shade(PUMPKIN, 0.74))
            p.blob(-r, -r * 1.35, r * 0.62, r * 0.2, PUMPKIN)
            p.blob(-r * 0.66, -r * 1.2, -r * 0.1, -r * 0.1, shade(PUMPKIN, 1.18))
            _bar(p, (0, -r * 1.25), (0.1 * r, -r * 1.75), 0.1 * M, (106, 112, 52))
        return p.sprite()

    return drawn


def _cobs(p: Painter) -> None:
    """A basket of cobs standing before somebody."""
    basket(p, -0.8, 0.1, COB, random.Random(5))


def pressed_maize() -> Sprite:
    """A field of maize with a disc in its open middle pressed flat by what hovers over it, the
    stalks swirled round and round (railroads.ui.pixel.art.maize_farm.flying_saucer)."""
    field = Stand(Look(0, 0), 915, MAIZE)
    across, down = (v * PIXEL_CELL_WIDTH for v in field_middle(0))
    field.pressed = (across, down, SAUCER_CIRCLE)
    x, y = field.x - across, field.y - down
    out = np.hypot(x, y)
    flat = field.ground & (out < SAUCER_CIRCLE)
    field.standing &= ~flat
    _lay(field)
    combed = 0.5 + 0.5 * np.sin(np.arctan2(y, x) * SPOKES + out * 3.4)
    grain = 0.2 * (field.random() - 0.5)
    swirled = np.asarray(FLATTENED, np.float32) * (0.72 + 0.36 * combed + grain)[..., None]
    field.rgb[flat] = swirled[flat]
    return field.picture(field.planted(_plants(field.k), GAP))


# The sprite of the field a flying saucer hovers over.
PRESSED = "maize_pressed"
MAIZE = Crop(
    "maize", 2, maize_stand, maize_tuft, tall=1.2, surprise=PRESSED, surprised=pressed_maize
)
