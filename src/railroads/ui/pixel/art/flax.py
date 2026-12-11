"""The flax fields of flax farms (railroads.ui.pixel.art.stands): flax in flower, a haze of pale blue
over fine green stems. Where the harvest has begun the flax is pulled up, roots and all, and lies in
swathes on the grass for the dew to ret it, silver and gold, or stands drying in little tents, and
women gather it."""

import random

import numpy as np

from railroads.ui.pixel.art.groves import M
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.art.stands import Crop, Look, Stand, person

# How tall flax stands and how far its flowers nod, in art pixels, and how many stems stand on a
# hundred spots of the ground.
TALL = 0.46
NOD = 0.15
THICK = 0.36
# Its stems from foot to tip, its flowers, and how warm each of its colours stays in the shade.
STEMS: tuple[RGB, ...] = ((46, 68, 40), (88, 124, 60), (128, 162, 80), (160, 188, 104))
FLOWERS = np.array(
    (
        (104, 126, 216),
        (118, 142, 228),
        (118, 142, 228),
        (140, 162, 238),
        (166, 184, 244),
        (90, 106, 198),
        (90, 106, 198),
        (228, 232, 250),
    ),
    dtype=np.float32,
)
COOLNESS = np.array((1.15, 1.0, 0.8), dtype=np.float32)
# The grass pulled flax lies on, the flax lying there, and the flax stood up to dry.
MOWN: RGB = (122, 132, 74)
RETTED: RGB = (222, 208, 152)
DRIED: RGB = (206, 184, 112)
SEEDS: RGB = (156, 118, 62)


def _lay(field: Stand) -> None:
    """The earth under the flax, and on the lands it is pulled from grass with a swathe of it lying
    across every row, its stems side by side."""
    under = np.asarray((50, 58, 34), np.float32) * (0.8 + 0.3 * field.random())[..., None]
    grass = field.earth(MOWN, 0.4)
    across = (field.across / field.pitch) % 1
    frayed = np.abs(across - 0.5) + 0.34 * (field.noise(0.16, 13) - 0.5)
    lying = np.clip((0.3 - frayed) * 9, 0, 1)
    stems = 0.82 + 0.34 * field.noise(0.09, 14) + 0.22 * (0.5 - across)
    flax = np.asarray(RETTED, np.float32) * stems[..., None]
    field.lay(under, grass + (flax - grass) * lying[..., None])


def _grow(field: Stand) -> None:
    """Stands the flax on the ground, more of it in flower in some places than in others."""
    wave = field.wind() - 0.5
    uneven = 0.82 + 0.26 * field.noise(0.4, 6) + 0.16 * field.random()
    edge = np.clip((field.from_furrow - 0.12) / 0.3, 0, 1)
    crest = np.sin(np.pi * field.in_row)
    high = TALL * field.k * uneven * (0.84 + 0.16 * edge) * (0.84 + 0.16 * crest)
    high *= 1 + 0.2 * wave
    light = 1.02 + 0.34 * wave + 0.14 * (0.45 - field.in_row) + 0.2 * (field.random() - 0.5)
    thick = THICK * (0.5 + 0.5 * np.sqrt(crest)) * field.thick
    flax = field.standing & (field.random() < thick)
    bloom = 0.5 + 0.62 * (0.55 * field.noise(2.6, 11) + 0.45 * field.noise(0.7, 12))
    bloom *= 0.6 + 0.4 * crest
    field.stalks(
        flax,
        np.where(flax, high, 0),
        light,
        STEMS,
        NOD * field.k,
        heads=(bloom, FLOWERS),
        warmth=COOLNESS,
        head_from=0.7,
    )


def flax_field(look: Look, seed: int) -> Sprite:
    """A field of flax in flower, standing round the middle of its cell."""
    field = Stand(look, seed, FLAX)
    _lay(field)
    _grow(field)
    tents = field.in_lands(list(field.cut_lands)[1:] or field.cut_lands, 2.2, 0.05, _tent)
    women = (person(951, "woman", _armful), person(952, "woman"), person(953, "woman", _armful))
    return field.picture([*tents, *field.at_work(women)])


def flax_tuft(index: int) -> Sprite:
    """A tuft of flax, standing round the middle of its stretch of a row."""
    field = Stand(FLAX.looks[0], 900, FLAX, index)
    _lay(field)
    _grow(field)
    return field.tuft_picture()


def _tent(seed: int):
    """Flax stood up to dry: bundles leaning together in a little tent, roots down and the brown
    seed heads up."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(8, 8, (4, 6))
        p.blob(-0.7 * M, -0.3 * M, 1.7 * M, 0.42 * M, (24, 26, 14), 80)
        for n in range(34):
            side = rng.uniform(-1, 1)
            near = n / 33
            foot = (0.78 * side * M, (-0.28 + 0.56 * near * (1 - 0.6 * abs(side))) * M)
            top = (0.1 * side * M + rng.uniform(-0.05, 0.05) * M, -rng.uniform(1.4, 1.62) * M)
            tone = shade(DRIED, 1.06 - 0.24 * side + rng.uniform(-0.12, 0.12))
            _bar(p, foot, top, 0.12 * M, tone)
            head = (top[0] + 0.06 * side * M, top[1])
            r = 0.1 * M
            p.blob(
                head[0] - r, head[1] - r, head[0] + r, head[1] + r, shade(SEEDS, 1.1 - 0.2 * side)
            )
        _bar(p, (-0.3 * M, -0.95 * M), (0.3 * M, -0.95 * M), 0.09 * M, (128, 96, 52))
        return p.sprite()

    return drawn


def _armful(p: Painter) -> None:
    """An armful of flax held before a woman."""
    for n in range(8):
        x = (-0.5 + 0.06 * n) * M
        _bar(p, (x, -0.5 * M), (x - 0.16 * M, -1.25 * M), 0.08 * M, shade(DRIED, 0.9 + 0.04 * n))


FLAX = Crop("flax", 4, flax_field, flax_tuft, tall=TALL)
