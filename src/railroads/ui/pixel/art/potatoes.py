"""The potato fields of potato farms (railroads.ui.pixel.art.stands): bushes of dark leaves in white
and lilac flower along ridges of earth. Where the harvest has begun the ridges are dug open and the
potatoes lie along them to dry, baskets and sacks of them standing by, and people dig the rest with
hoes."""

import math
import random
from functools import cache

import numpy as np

from railroads.ui.pixel.art.fillers import _fill_foliage
from railroads.ui.pixel.art.groves import M, _laid_over, _metres
from railroads.ui.pixel.art.nature import Greens
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.art.stands import Crop, Look, Stand, Thing, basket, hoe, person

# How much bigger than life the bushes stand, how far apart they are along a ridge, in art pixels,
# and how many of them differ.
BIG = 1.3
GAP = 0.46
BUSHES = 18
EARTH: RGB = (146, 108, 72)
LEAVES: Greens = ((34, 64, 30), (70, 116, 46), (132, 170, 74))
PETALS: tuple[tuple[RGB, RGB], ...] = (
    ((252, 250, 246), (234, 230, 240)),
    ((252, 250, 246), (234, 230, 240)),
    ((216, 188, 236), (192, 158, 222)),
)
POTATO: RGB = (222, 180, 112)
SACKCLOTH: RGB = (196, 170, 124)


@cache
def _bushes(fine: float) -> tuple[Sprite, ...]:
    """The bushes of a field, drawn `fine` pixels to an art pixel."""
    assert fine == fineness()
    return tuple(_metres(lambda n=n: _bush(n)) for n in range(BUSHES))


def _bush(seed: int) -> Sprite:
    """A potato plant: a low heap of leaves with a few clusters of flowers held over it."""
    rng = random.Random(seed)
    m = M * BIG
    lumps = []
    for n in range(9):
        a, r = math.tau * n / 9 + rng.uniform(-0.3, 0.3), rng.uniform(0.3, 0.62)
        up, size = 0.34 + rng.uniform(0, 0.22), rng.uniform(0.28, 0.42)
        lumps.append((r * math.cos(a), r * math.sin(a), up, size))
    lumps += [(rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0.62, 0.4)]
    lumps += [(rng.uniform(-0.25, 0.25), 0.1, 0.82, 0.28)]
    grown = [tuple(v * BIG for v in lump) for lump in lumps]
    bush = _fill_foliage(grown, LEAVES, 700 + seed, grain=0.36, ragged=0.6)
    p = Painter(6, 6, (3, 4.5))
    petals = rng.choice(PETALS)
    for _ in range(rng.choice((0, 2, 3, 4, 5))):
        x, y, r = rng.uniform(-0.55, 0.55) * m, -rng.uniform(0.5, 1.12) * m, 0.12 * m
        p.blob(x - r, y - r * 0.8, x + r, y + r * 0.8, rng.choice(petals))
        if rng.random() < 0.4:
            _bar(p, (x - 0.03 * m, y), (x + 0.04 * m, y), 0.06 * m, (244, 206, 92))
    return _laid_over(bush, p.sprite())


def _lay(field: Stand) -> None:
    """The ridges the potatoes grow on, and where they are dug the earth turned over, darker and in
    clods, with the withered haulms raked off it."""
    under = field.ridges(EARTH, 0.22, 0.66)
    clods = field.earth(shade(EARTH, 0.9), 0.22) * (0.8 + 0.4 * field.noise(0.12, 15))[..., None]
    turned = np.abs((field.across / field.pitch) % 1 - 0.5) * 2
    field.lay(under, clods * (1.06 - 0.24 * turned)[..., None])


def potato_field(look: Look, seed: int) -> Sprite:
    """A field of potatoes, standing round the middle of its cell."""
    field = Stand(look, seed, POTATOES)
    _lay(field)
    things: list[Thing] = field.planted(_bushes(field.k), GAP, 0.5)
    for n in range(POTATOES.rows):
        off = (n + 0.5) / POTATOES.rows - 0.5
        things += field.in_lands(field.cut_lands, 0.62, off, _dug, 0.4)
    things += field.in_lands(field.cut_lands, 3.4, 0.1, _gathered, 1.2)
    hands = (person(971, "man", hoe), person(972, "woman", _full), person(973, "man", hoe))
    return field.picture([*things, *field.at_work(hands)])


def potato_tuft(index: int) -> Sprite:
    """A tuft of potatoes, standing round the middle of its stretch of a ridge."""
    field = Stand(POTATOES.looks[0], 900, POTATOES, index)
    _lay(field)
    return field.tuft_picture(field.planted(_bushes(field.k), GAP, 0.5))


def _dug(seed: int):
    """Potatoes lying on the earth they were dug from."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(6, 4, (3, 2.5))
        for _ in range(rng.choice((3, 4, 5, 6))):
            x, y = rng.uniform(-0.95, 0.95) * M, rng.uniform(-0.3, 0.3) * M
            across, down = rng.uniform(0.11, 0.17) * M, rng.uniform(0.09, 0.12) * M
            p.blob(x - across, y - down * 0.4, x + across * 1.5, y + down * 1.3, (58, 40, 26))
            p.blob(
                x - across, y - down, x + across, y + down, shade(POTATO, rng.uniform(0.82, 1.1))
            )
            p.blob(x - across * 0.6, y - down * 0.8, x, y, shade(POTATO, 1.18))
        return p.sprite()

    return drawn


def _gathered(seed: int):
    """Baskets of potatoes, or sacks of them stood together, some still open at the neck."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(8, 7, (4, 5))
        if rng.random() < 0.5:
            for x, y in ((-0.5, -0.1), (0.55, 0.12)):
                p.blob(
                    (x - 0.4) * M, (y - 0.12) * M, (x + 0.9) * M, (y + 0.18) * M, (24, 18, 12), 90
                )
                basket(p, x, y, POTATO, rng)
            return p.sprite()
        for x, y in ((-0.75, -0.14), (0.1, -0.2), (-0.3, 0.16), (0.62, 0.1)):
            _sack(p, x, y, rng)
        return p.sprite()

    return drawn


def _sack(p: Painter, x: float, y: float, rng: random.Random) -> None:
    """A sack of potatoes standing at (`x`, `y`) metres, its neck open or tied."""
    left, foot = x * M, y * M
    wide, high = 0.3 * M, rng.uniform(0.85, 1.0) * M
    p.blob(left - wide, foot - 0.1 * M, left + wide * 2.2, foot + 0.16 * M, (24, 18, 12), 90)
    body = [
        (left - wide, foot),
        (left - wide * 1.1, foot - high * 0.5),
        (left - wide * 0.8, foot - high),
        (left + wide * 0.8, foot - high),
        (left + wide * 1.1, foot - high * 0.5),
        (left + wide, foot),
    ]
    tone = rng.uniform(0.92, 1.08)
    p.polygon(body, shade(SACKCLOTH, tone))
    p.polygon([*body[3:], (left + wide * 0.2, foot)], shade(SACKCLOTH, 0.76 * tone))
    if rng.random() < 0.6:
        for _ in range(5):
            cx, cy = left + rng.uniform(-0.7, 0.7) * wide, foot - high - rng.uniform(-0.04, 0.1) * M
            r = 0.1 * M
            p.blob(cx - r, cy - r, cx + r, cy + r, shade(POTATO, rng.uniform(0.85, 1.12)))
    else:
        _bar(
            p,
            (left - wide * 0.5, foot - high),
            (left + wide * 0.5, foot - high),
            0.09 * M,
            (140, 110, 70),
        )
        p.polygon(
            [
                (left - wide * 0.5, foot - high - 0.18 * M),
                (left + wide * 0.5, foot - high - 0.18 * M),
                (left + wide * 0.2, foot - high),
                (left - wide * 0.2, foot - high),
            ],
            shade(SACKCLOTH, 1.08),
        )


def _full(p: Painter) -> None:
    """A basket of potatoes standing before somebody."""
    basket(p, -0.8, 0.1, POTATO, random.Random(6))


POTATOES = Crop("potato", 3, potato_field, potato_tuft)
