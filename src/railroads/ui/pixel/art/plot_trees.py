"""The trees of gardens, parks and squares (railroads.ui.pixel.plot_layouts) besides those of the woods
and the orchards: pears, plums and cherries, weeping willows, birches, poplars, copper beeches,
chestnuts in flower, limes clipped round, and lilacs. Made as those of the woods are
(railroads.ui.pixel.art.nature), each on its own soft shadow and measured in metres at the scale of
the buildings (railroads.ui.pixel.art.parts.METRE)."""

import math
import random
from collections.abc import Callable

from railroads.ui.pixel.art.foliage import _fill_dome, _fill_foliage, _fill_willow
from railroads.ui.pixel.art.groves import _crowned, _fruit, _metres
from railroads.ui.pixel.art.nature import GREY_BARK, METRES, Greens, _on_shadow
from railroads.ui.pixel.art.painter import RGB, Sprite

PEAR: Greens = ((42, 70, 34), (84, 118, 54), (146, 172, 86))
PLUM: Greens = ((38, 60, 44), (74, 104, 66), (126, 152, 96))
CHERRY: Greens = ((40, 66, 30), (82, 116, 48), (148, 172, 80))
BIRCH: Greens = ((56, 80, 36), (108, 136, 60), (176, 194, 100))
POPLAR: Greens = ((38, 62, 32), (78, 110, 52), (136, 164, 82))
COPPER: Greens = ((54, 28, 30), (102, 52, 48), (156, 94, 78))
CHESTNUT: Greens = ((34, 60, 28), (68, 104, 44), (122, 154, 70))
LIME: Greens = ((46, 72, 32), (90, 124, 54), (152, 180, 86))
LILAC: Greens = ((46, 72, 38), (86, 118, 60), (140, 164, 88))
CANDLES: RGB = (246, 236, 222)


def _standing(draw: Callable[[], Sprite], radius: float) -> Sprite:
    """What `draw` draws in metres, its crown `radius` of them round, on its shadow."""
    return _on_shadow(_metres(draw), radius / METRES)


def pear_tree(look: int) -> Sprite:
    """A pear tree, taller than it is wide, its fruit yellow among the leaves."""
    fruit = (((206, 186, 84), (186, 178, 74)), 26, 0.26)
    return _standing(lambda: _crowned(901 + look, PEAR, 3.1, 1.9, fruit, squash=1.2, lime=1.0), 3.1)


def plum_tree(look: int) -> Sprite:
    """A plum tree, its leaves greyish and its fruit dark blue."""
    fruit = (((92, 58, 112), (112, 62, 104)), 34, 0.22)
    return _standing(lambda: _crowned(921 + look, PLUM, 3.3, 1.5, fruit, lime=1.0), 3.3)


def cherry_tree(look: int) -> Sprite:
    """A cherry tree, wide and light, thick with small red cherries."""
    fruit = (((186, 26, 44), (206, 44, 48)), 64, 0.17)
    return _standing(lambda: _crowned(941 + look, CHERRY, 3.8, 1.7, fruit, squash=0.78), 3.8)


def willow(look: int) -> Sprite:
    """A weeping willow, its branches hanging nearly to the ground."""
    size = (0.86, 0.76)[look % 2]
    return _standing(lambda: _fill_willow(random.Random(961 + look), size), 4.6 * size)


def birch(look: int) -> Sprite:
    """A birch: an airy drooping crown on a white trunk."""

    def grown() -> Sprite:
        rng = random.Random(981 + look)
        tall = (9.4, 8.2)[look % 2]
        crown = []
        for k in range(15):
            up = k / 14
            wide = 2.3 * math.sin(math.pi * (0.16 + 0.78 * up)) * rng.uniform(0.8, 1.1)
            a = 2.4 * k
            z = tall * (0.36 + 0.6 * up)
            crown.append(
                (wide * 0.55 * math.cos(a), wide * 0.55 * math.sin(a), z, wide * 0.62 + 0.35)
            )
        trunk = (0.15, tall * 0.8, (226, 222, 210), 0.0)
        return _fill_foliage(crown, BIRCH, 5 + look, grain=0.24, ragged=0.4, trunk=trunk)

    return _standing(grown, 2.5)


def poplar(look: int) -> Sprite:
    """A Lombardy poplar, a slender column of leaves."""

    def grown() -> Sprite:
        rng = random.Random(1001 + look)
        tall = (14.5, 12.5)[look % 2]
        lumps = []
        for k in range(30):
            up = k / 29
            wide = 1.25 * math.sin(math.pi * (0.12 + 0.8 * up**1.15)) ** 0.8
            a = 2.4 * k
            at = (wide * 0.5 * math.cos(a), wide * 0.5 * math.sin(a), 2.0 + (tall - 2.4) * up)
            lumps.append((*at, wide * rng.uniform(0.62, 0.8) + 0.12))
        trunk = (0.2, 3.0, GREY_BARK, 0.0)
        return _fill_foliage(lumps, POPLAR, 9 + look, grain=0.2, ragged=0.3, trunk=trunk)

    return _standing(grown, 1.7)


def copper_beech(look: int) -> Sprite:
    """A copper beech, broad and dark red."""
    return _standing(
        lambda: _crowned(1021 + look, COPPER, 4.8, 1.9, None, lumps=15, half=0.28), 4.8
    )


def chestnut(look: int) -> Sprite:
    """A horse chestnut in flower, white candles all over its crown."""
    radius = (4.9, 4.4)[look % 2]
    candles = ((CANDLES,), 60, 0.19)
    return _standing(
        lambda: _crowned(1041 + look, CHESTNUT, radius, 1.9, candles, lumps=15, half=0.3), radius
    )


def lime(look: int) -> Sprite:
    """A lime clipped round on a straight stem, as they stand along a square."""

    def grown() -> Sprite:
        rng = random.Random(1061 + look)
        crown = _fill_dome(rng, 2.7, 5.0, lumps=13, squash=0.95)
        return _fill_foliage(
            crown, LIME, 21 + look, grain=0.26, ragged=0.16, trunk=(0.16, 5.0, GREY_BARK, 0.0)
        )

    return _standing(grown, 2.7)


def lilac(look: int) -> Sprite:
    """A lilac bush in flower, purple or white."""

    def grown() -> Sprite:
        rng = random.Random(1081 + look)
        bloom: RGB = ((172, 132, 196), (238, 232, 236), (196, 150, 206))[look % 3]
        crown = _fill_dome(rng, 2.0, 1.5, lumps=9, squash=0.8)
        plumes = _fruit(rng, 1.7, (1.9, 1.35), 30, 0.24, (bloom,))
        return _fill_foliage(crown, LILAC, 31 + look, grain=0.26, ragged=0.3, extra=plumes)

    return _standing(grown, 2.0)


# Every tree of the plots by the name its sprites start with, with how many looks it has.
PLOT_TREES: dict[str, tuple[Callable[[int], Sprite], int]] = {
    "pear_tree": (pear_tree, 2),
    "plum_tree": (plum_tree, 2),
    "cherry_tree": (cherry_tree, 2),
    "willow": (willow, 2),
    "birch": (birch, 2),
    "poplar": (poplar, 2),
    "copper_beech": (copper_beech, 1),
    "chestnut": (chestnut, 2),
    "lime": (lime, 3),
    "lilac": (lilac, 3),
}
