"""The soybean fields of soy farms (railroads.ui.pixel.art.stands): low bushes shoulder to shoulder in
rows, their leaves turning from green to gold as they ripen, with pods hanging under them. Where the
harvest has begun the plants are pulled and stacked round poles to dry, with sacks of beans by them."""

import math
import random
from functools import cache

import numpy as np

from railroads.ui.pixel.art.fillers import _fill_foliage
from railroads.ui.pixel.art.groves import M, _laid_over, _metres
from railroads.ui.pixel.art.nature import Greens
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.art.stands import Crop, Look, Stand, Thing, basket, person, scythe

# How much bigger than life the bushes stand, how far apart they are along a row, in art pixels, and
# how many of them differ.
BIG = 1.25
GAP = 0.42
BUSHES = 20
EARTH: RGB = (136, 108, 74)
# Its leaves from green to ripe, its pods, and the plants pulled and dried.
LEAVES: tuple[Greens, ...] = (
    ((44, 78, 30), (88, 132, 46), (150, 184, 78)),
    ((52, 84, 30), (106, 142, 48), (170, 194, 84)),
    ((82, 92, 30), (146, 152, 52), (206, 204, 92)),
    ((104, 92, 34), (178, 156, 58), (228, 206, 104)),
)
POD: RGB = (214, 196, 112)
DRIED: RGB = (190, 160, 94)
BEANS: RGB = (236, 216, 150)


@cache
def _bushes(fine: float) -> tuple[Sprite, ...]:
    """The bushes of a field, drawn `fine` pixels to an art pixel."""
    assert fine == fineness()
    return tuple(_metres(lambda n=n: _bush(n)) for n in range(BUSHES))


def _bush(seed: int) -> Sprite:
    """A soybean plant: a rounded bush of leaves with a few pods showing under them."""
    rng = random.Random(seed)
    lumps = []
    for n in range(10):
        a, r = math.tau * n / 10 + rng.uniform(-0.3, 0.3), rng.uniform(0.25, 0.55)
        up, size = rng.uniform(0.38, 0.78), rng.uniform(0.26, 0.38)
        lumps.append((r * math.cos(a), r * math.sin(a), up, size))
    grown = [tuple(v * BIG for v in lump) for lump in [*lumps, (0.0, 0.0, 0.9, 0.36)]]
    bush = _fill_foliage(grown, LEAVES[seed % len(LEAVES)], 790 + seed, grain=0.3, ragged=0.6)
    p = Painter(6, 6, (3, 4.5))
    for _ in range(4):
        x, y = rng.uniform(-0.5, 0.5) * M, -rng.uniform(0.3, 0.7) * M
        _bar(p, (x, y), (x + 0.04 * M, y + 0.2 * M), 0.1 * M, POD)
    return _laid_over(bush, p.sprite())


def _lay(field: Stand) -> None:
    """The earth under the soybeans, and their short stubble in rows where they are cut."""
    under = field.ridges(shade(EARTH, 0.84), 0.18, 0.68)
    bare = field.ridges(shade(EARTH, 1.1), 0.18, 0.84)
    litter = np.clip((field.noise(0.16, 19) - 0.56) * 5, 0, 1)[..., None]
    field.lay(under, bare + (np.asarray(DRIED, np.float32) - bare) * litter * 0.7)


def soy_stand(look: Look, seed: int) -> Sprite:
    """A field of soybeans, standing round the middle of its cell."""
    field = Stand(look, seed, SOYBEANS)
    _lay(field)
    things: list[Thing] = field.planted(_bushes(field.k), GAP, 0.5)
    things += field.in_lands(field.cut_lands, 2.6, 0.1, _rick, 1.4)
    hands = (person(1001, "man", scythe), person(1002, "woman", _full), person(1003, "man", scythe))
    return field.picture([*things, *field.at_work(hands)])


def soy_tuft(index: int) -> Sprite:
    """A tuft of soybeans, standing round the middle of its stretch of a row."""
    field = Stand(SOYBEANS.looks[0], 900, SOYBEANS, index)
    _lay(field)
    return field.tuft_picture(field.planted(_bushes(field.k), GAP, 0.5))


def _rick(seed: int):
    """Soybean plants stacked round a pole to dry, their tips inwards, the pole standing out at the
    top."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(8, 9, (4, 7))
        p.blob(-0.8 * M, -0.35 * M, 2.0 * M, 0.5 * M, (26, 22, 14), 84)
        tall = rng.uniform(1.9, 2.3)
        for n in range(130):
            up = (n / 129) ** 0.9
            wide = 0.82 * (1 - up) ** 0.6 + 0.12
            x = rng.uniform(-1, 1)
            cx, cy = x * wide * M, (-up * tall + 0.3 * (1 - x * x) * (1 - up)) * M
            tone = 1.12 - 0.3 * x + rng.uniform(-0.2, 0.2)
            drop = rng.uniform(0.18, 0.34)
            _bar(p, (cx, cy), (cx + 0.16 * x * M, cy + drop * M), 0.1 * M, shade(DRIED, tone))
        _bar(p, (0, -tall * M), (0.02 * M, -(tall + 0.5) * M), 0.09 * M, (130, 100, 68))
        return p.sprite()

    return drawn


def _full(p: Painter) -> None:
    """A basket of beans standing before somebody."""
    basket(p, -0.8, 0.1, BEANS, random.Random(8))


SOYBEANS = Crop("soy", 3, soy_stand, soy_tuft)
