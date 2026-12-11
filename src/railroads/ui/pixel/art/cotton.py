"""The cotton fields of cotton farms (railroads.ui.pixel.art.stands): bushes of brown twigs and dark
leaves in rows, every one of them hung with white bolls burst open. Where the picking has begun the
bushes are bare and great sacks and baskets of cotton stand between them."""

import math
import random
from functools import cache

from railroads.ui.pixel.art.fillers import _fill_foliage
from railroads.ui.pixel.art.groves import M, _laid_over, _metres
from railroads.ui.pixel.art.nature import Greens
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.art.stands import Crop, Look, Stand, Thing, basket, on_rows, person

# How much bigger than life the bushes stand, how far apart they are along a row, in art pixels, and
# how many of them differ and how many bolls each bears.
BIG = 1.25
GAP = 0.48
BUSHES = 18
BOLLS = 11
EARTH: RGB = (154, 112, 76)
LEAVES: Greens = ((44, 62, 32), (84, 106, 50), (138, 152, 78))
TWIG: RGB = (116, 84, 58)
BOLL: RGB = (250, 248, 242)
SACKING: RGB = (214, 200, 168)


@cache
def _bushes(fine: float, bolls: int) -> tuple[Sprite, ...]:
    """The bushes of a field with about `bolls` bolls each, drawn `fine` pixels to an art pixel."""
    assert fine == fineness()
    return tuple(_metres(lambda n=n: _bush(n, bolls)) for n in range(BUSHES))


def _bush(seed: int, bolls: int) -> Sprite:
    """A cotton plant: an open bush of twigs and leaves with bolls of cotton burst open all over
    it."""
    rng = random.Random(seed)
    m = M * BIG
    p = Painter(8, 8, (4, 6.5))
    for _ in range(9):
        x, up = rng.uniform(-0.62, 0.62), rng.uniform(0.7, 1.3)
        _bar(p, (0, 0), (x * 0.5 * m, -up * 0.55 * m), 0.08 * m, TWIG)
        _bar(p, (x * 0.5 * m, -up * 0.55 * m), (x * m, -up * m), 0.06 * m, shade(TWIG, 1.15))
    lumps = []
    for n in range(8):
        a, r = math.tau * n / 8 + rng.uniform(-0.3, 0.3), rng.uniform(0.2, 0.55)
        up, size = rng.uniform(0.4, 0.95), rng.uniform(0.2, 0.32)
        lumps.append((r * math.cos(a), r * math.sin(a), up, size))
    grown = [tuple(v * BIG for v in lump) for lump in lumps]
    leaves = _fill_foliage(grown, LEAVES, 760 + seed, grain=0.3, ragged=0.8)
    q = Painter(8, 8, (4, 6.5))
    for _ in range(round(bolls * rng.uniform(0.75, 1.25))):
        a, r = rng.uniform(0, math.tau), math.sqrt(rng.random())
        x, y = r * 0.62 * math.cos(a) * m, (-0.72 - 0.52 * r * math.sin(a)) * m
        size = rng.uniform(0.1, 0.15) * m
        p_shade = shade(BOLL, 0.8)
        q.blob(x - size, y - size * 0.8, x + size * 1.15, y + size, p_shade)
        q.blob(x - size, y - size * 0.9, x + size * 0.8, y + size * 0.6, BOLL)
    return _laid_over(_laid_over(p.sprite(), leaves), q.sprite())


def _lay(field: Stand) -> None:
    """The low ridges the cotton grows on."""
    under = field.ridges(EARTH, 0.2, 0.72)
    field.lay(under, under)


def cotton_stand(look: Look, seed: int) -> Sprite:
    """A field of cotton, standing round the middle of its cell."""
    field = Stand(look, seed, COTTON)
    _lay(field)
    things: list[Thing] = field.planted(_bushes(field.k, BOLLS), GAP, 0.5)
    things += _picked(field)
    things += field.in_lands(field.cut_lands, 3.3, 0.17, _gathered, 1.4)
    hands = (
        person(991, "woman", _full),
        person(992, "man", _trailing),
        person(993, "woman", _full),
    )
    return field.picture([*things, *field.at_work(hands)])


def _picked(field: Stand) -> list[Thing]:
    """The bushes already picked, bare but for a boll or two."""
    rng = random.Random(field.seed + 50)
    bare = _bushes(field.k, 1)
    found = []
    for land in field.cut_lands:
        for row in range(COTTON.rows):
            across = (land - 0.5) * 3.6 + (row + 0.5) * field.pitch
            for n in range(-40, 41):
                along = (n + 0.5 * (row % 2) + rng.uniform(-0.14, 0.14)) * GAP * 1.25
                if field.room(along, across) > 0.5:
                    found.append((*on_rows(along, across, field.look.way), rng.choice(bare)))
    return found


def cotton_tuft(index: int) -> Sprite:
    """A tuft of cotton, standing round the middle of its stretch of a row."""
    field = Stand(COTTON.looks[0], 900, COTTON, index)
    _lay(field)
    return field.tuft_picture(field.planted(_bushes(field.k, BOLLS), GAP, 0.5))


def _gathered(seed: int):
    """Cotton picked: a great sack stuffed full, or a basket heaped over its rim."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(9, 8, (4.5, 6))
        p.blob(-0.9 * M, -0.2 * M, 1.8 * M, 0.42 * M, (26, 20, 14), 84)
        if rng.random() < 0.5:
            for x, y in ((-0.55, -0.06), (0.6, 0.1)):
                basket(p, x, y, BOLL, rng)
                _fluff(p, x, y - 0.5, 0.42, rng)
            return p.sprite()
        for x, y in ((-0.5, -0.1), (0.42, 0.08)):
            wide, high = 0.46 * M, rng.uniform(1.3, 1.55) * M
            left, foot = x * M, y * M
            p.blob(
                left - wide, foot - high * 0.6, left + wide, foot + 0.12 * M, shade(SACKING, 0.8)
            )
            p.blob(left - wide, foot - high, left + wide, foot - high * 0.2, SACKING)
            p.blob(
                left - wide * 0.8, foot - high * 0.94, left, foot - high * 0.4, shade(SACKING, 1.1)
            )
            _fluff(p, x, y - high / M * 0.94, 0.34, rng)
        return p.sprite()

    return drawn


def _fluff(p: Painter, x: float, y: float, size: float, rng: random.Random) -> None:
    """Loose cotton heaped `size` metres either side of (`x`, `y`)."""
    for _ in range(12):
        cx, cy = (x + rng.uniform(-1, 1) * size) * M, (y - rng.uniform(0, 0.3)) * M
        r = rng.uniform(0.11, 0.17) * M
        p.blob(cx - r, cy - r, cx + r, cy + r, shade(BOLL, rng.uniform(0.88, 1.0)))


def _full(p: Painter) -> None:
    """A basket of cotton standing before somebody."""
    rng = random.Random(7)
    basket(p, -0.8, 0.1, BOLL, rng)
    _fluff(p, -0.8, -0.38, 0.36, rng)


def _trailing(p: Painter) -> None:
    """A long sack of cotton trailed over the ground from a shoulder."""
    for n in range(7):
        t = n / 6
        x, y, r = (0.2 + 1.25 * t) * M, (-0.75 + 0.75 * t) * M, (0.14 + 0.14 * t) * M
        p.blob(x - r, y - r, x + r, y + r * 0.9, shade(SACKING, 1.04 - 0.12 * t))


COTTON = Crop("cotton", 3, cotton_stand, cotton_tuft)
