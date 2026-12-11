"""What stands about the meadows (railroads.ui.pixel.meadows), as on a layout's grass: round
bushes of dark hawthorn and fresh green hazel and low spreading blackthorn, each a model on its own
soft shadow, measured in metres at the scale of the buildings (railroads.ui.pixel.art.parts.METRE)."""

import random
from collections.abc import Callable

from railroads.ui.pixel.art.fillers import _fill_dome, _fill_foliage
from railroads.ui.pixel.art.groves import METRES, _metres
from railroads.ui.pixel.art.nature import Greens, _on_shadow
from railroads.ui.pixel.art.painter import Sprite

HAWTHORN: Greens = ((54, 78, 38), (98, 128, 60), (152, 172, 96))
HAZEL: Greens = ((62, 88, 40), (114, 144, 66), (170, 190, 106))
BLACKTHORN: Greens = ((46, 64, 38), (84, 106, 60), (136, 154, 96))


def _bush(
    seed: int, radius: float, height: float, lumps: int, greens: Greens, ragged: float
) -> Sprite:
    """A bush of `lumps` clumps of leaves heaped `radius` metres round and `height` high."""
    rng = random.Random(seed)

    def grown() -> Sprite:
        clumps = _fill_dome(rng, radius, height, lumps=lumps, squash=0.7)
        return _fill_foliage(clumps, greens, seed, grain=0.26, ragged=ragged)

    return _on_shadow(_metres(grown), radius / METRES)


def hawthorn(look: int) -> Sprite:
    """A round hawthorn bush, dark and dense."""
    radius = (2.2, 2.8, 1.8)[look % 3]
    return _bush(761 + look, radius, radius * 0.62, 11, HAWTHORN, 0.3)


def hazel(look: int) -> Sprite:
    """A hazel, wider and lighter, its leaves a fresh green."""
    radius = (3.0, 2.5, 3.4)[look % 3]
    return _bush(781 + look, radius, radius * 0.7, 13, HAZEL, 0.36)


def blackthorn(look: int) -> Sprite:
    """A low thicket of blackthorn, dark and spreading."""
    radius = (2.4, 3.0)[look % 2]
    return _bush(801 + look, radius, radius * 0.42, 12, BLACKTHORN, 0.28)


# Every bush of the meadows by the name its sprites start with, with how many looks it has.
MEADOW: dict[str, tuple[Callable[[int], Sprite], int]] = {
    "hawthorn": (hawthorn, 3),
    "hazel": (hazel, 3),
    "blackthorn": (blackthorn, 2),
}
