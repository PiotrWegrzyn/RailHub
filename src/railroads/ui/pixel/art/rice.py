"""The paddies of rice farms (railroads.ui.pixel.art.stands): rice standing in tufts in the flooded
field, the sky shining in the water between them, each land parted from the next by a low bund.
Where the year has only begun the seedlings have just been set in the open water, and women in broad
straw hats plant out the rest."""

import random

import numpy as np

from railroads.ui.pixel.art.groves import M
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.art.stands import TUFT_FRAY, Crop, Floats, Look, Mask, Stand, person

# How tall rice and its seedlings stand and how far their tips arch over, in art pixels, how far
# apart the tufts are along a row, and how wide the bunds are.
TALL = 0.42
SEEDLING = 0.24
NOD = 0.2
GAP = 0.44
BUND = 0.26
# The water where it is deep and where the sky shines in it, the bunds, and the rice from its foot
# to its ripening tips.
WATER: RGB = (74, 112, 122)
SKY: RGB = (188, 216, 226)
BANK: RGB = (128, 126, 72)
BLADES: tuple[RGB, ...] = ((52, 92, 40), (96, 150, 54), (146, 194, 78), (202, 214, 112))
YOUNG: tuple[RGB, ...] = ((78, 124, 52), (136, 190, 80), (178, 220, 108))
HAT: RGB = (226, 198, 130)


def _tufts(field: Stand, gap: float) -> Floats:
    """How thickly rice stands, 1 in the middle of a tuft and 0 between them."""
    row = np.floor(field.across / field.pitch)
    along = (field.along / gap + 0.5 * (row % 2)) % 1 - 0.5
    out = np.hypot(along * gap, (field.in_row - 0.5) * field.pitch)
    return np.clip(1 - out / (0.5 * gap), 0, 1).astype(np.float32)


def _lay(field: Stand) -> None:
    """The water of the paddy, the sky shining in broad patches of it, and the bunds between
    lands."""
    shine = np.clip(1.7 * field.noise(3.4, 20) - 0.45 + 0.3 * field.noise(0.5, 21), 0, 1)
    ripple = 0.94 + 0.12 * field.noise(0.12, 22)
    water = (
        np.asarray(WATER, np.float32)
        + (np.asarray(SKY, np.float32) - np.asarray(WATER, np.float32)) * shine[..., None]
    )
    water = water * ripple[..., None]
    bank = field.earth(BANK, 0.2) * (1 + 0.5 * (0.5 - field.from_furrow / BUND))[..., None]
    bund = (field.from_furrow < BUND)[..., None] & (field.tuft is None)
    under = np.where(bund, bank, water * (0.72 if field.tuft is None else 0.8))
    field.lay(under, np.where(bund, bank, water))


def _grow(field: Stand) -> None:
    """Stands the rice in the water, full grown or just planted out."""
    dry = field.from_furrow > BUND if field.tuft is None else np.ones(field.x.shape, dtype=bool)
    wave = field.wind() - 0.5
    light = 1.02 + 0.3 * wave + 0.2 * (field.random() - 0.5)
    thick = _tufts(field, GAP)
    _set_out(
        field, field.standing & dry, thick * field.thick, light, TALL * (1 + 0.2 * wave), BLADES
    )
    _set_out(field, field.cut & dry, _tufts(field, GAP * 1.35) * 0.5, light, SEEDLING, YOUNG)


def _set_out(
    field: Stand,
    where: Mask,
    thick: Floats,
    light: Floats,
    tall: Floats | float,
    ramp: tuple[RGB, ...],
) -> None:
    """Stands blades `tall` art pixels high as `thick` as given over the ground `where`."""
    rooted = where & (field.random() < 0.5 * thick)
    high = tall * field.k * (0.7 + 0.45 * field.random())
    field.stalks(rooted, np.where(rooted, high, 0), light, ramp, NOD * field.k)


def rice_paddy(look: Look, seed: int) -> Sprite:
    """A paddy of rice, standing round the middle of its cell."""
    field = Stand(look, seed, RICE)
    _lay(field)
    _grow(field)
    women = (_planter(1011), _planter(1012), _planter(1013))
    return field.picture(field.at_work(women))


def rice_tuft(index: int) -> Sprite:
    """A tuft of rice, standing round the middle of its stretch of a row."""
    field = Stand(RICE.looks[0], 900, RICE, index)
    _lay(field)
    _grow(field)
    return field.tuft_picture()


def _planter(seed: int):
    """Somebody planting rice out, in a broad straw hat with a bunch of seedlings in hand."""

    def hat(p: Painter) -> None:
        rng = random.Random(seed)
        top = -1.62 * M
        p.polygon([(-0.42 * M, top + 0.2 * M), (0.44 * M, top + 0.2 * M), (0, top - 0.2 * M)], HAT)
        p.polygon(
            [(0.05 * M, top + 0.2 * M), (0.44 * M, top + 0.2 * M), (0, top - 0.2 * M)],
            shade(HAT, 0.8),
        )
        for _ in range(7):
            x = (-0.5 + rng.uniform(-0.1, 0.1)) * M
            _bar(p, (-0.5 * M, -0.5 * M), (x, -0.95 * M), 0.07 * M, YOUNG[1])

    return person(seed, "woman", hat)


RICE = Crop("rice", 6, rice_paddy, rice_tuft, tall=TALL)
assert TUFT_FRAY > GAP
