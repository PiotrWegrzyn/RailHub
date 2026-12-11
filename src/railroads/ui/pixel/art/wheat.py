"""The wheat fields of farms (railroads.ui.pixel.art.stands): ripe wheat as tall as the people
reaping it, every stalk of it drawn from its foot to its ear, with poppies and cornflowers at its
edges. Where the harvest has begun the ground is stubble with the sheaves stood in stooks along it,
and reapers work at the edge of the wheat still standing. One field in a great many has crop circles
pressed into it overnight (railroads.ui.building_spots.EASTER_EGG_ODDS)."""

import random

import numpy as np

from railroads.ui.pixel.art.groves import M
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.art.stands import (
    Crop,
    Floats,
    Look,
    Mask,
    Stand,
    person,
    scythe,
)
from railroads.ui.pixel.noise import noise

# How tall wheat stands and how far its ears nod in the wind, in art pixels, and how tall stubble.
TALL = 0.56
NOD = 0.14
STUBBLE = 0.07
# How far apart the rows of the stubble are, in art pixels, and how many stalks stand on a hundred
# spots of the ground.
DRILL = 0.42
THICK = 0.34
# Wheat from the foot of its stalks to its ears, stubble and the soil between it.
STALKS: tuple[RGB, ...] = (
    (104, 76, 36),
    (151, 109, 48),
    (196, 149, 65),
    (226, 179, 80),
    (247, 212, 117),
)
# Straw shaded from the light turns warmer, not greyer: how much each of its colours dims with it.
WARMTH = np.array((0.8, 1.0, 1.35), dtype=np.float32)
STRAW: RGB = (232, 206, 142)
SOIL: RGB = (172, 138, 90)
SHEAF: RGB = (232, 198, 112)
POPPY: RGB = (206, 50, 38)
CORNFLOWER: RGB = (86, 108, 196)

# Crop circles: circles and rings, each (how far along a line across the field its middle lies, its
# inside radius, its outside radius), joined by paths (from, to, half width) along that line, in art
# pixels on the ground round a point CIRCLES_DOWN down from the middle of the cell. The wheat of
# their field stands CIRCLED_TALL as tall as other wheat, so they show over it, and lies pressed
# flat in them, pale and combed round each middle in SPOKES streaks.
CIRCLES = (
    (0.0, 0.0, 2.3),
    (0.0, 3.6, 4.9),
    (8.4, 0.0, 1.5),
    (-7.7, 0.0, 0.7),
    (-7.7, 1.5, 2.5),
    (11.0, 0.0, 0.7),
)
PATHS = ((2.3, 11.0, 0.45), (-7.7, -2.3, 0.45))
CIRCLES_DOWN = 2.2
CIRCLED_TALL = 0.6
PRESSED: RGB = (250, 234, 176)
SPOKES = 14


def _lay(field: Stand) -> None:
    """The dark earth under the wheat, and stubble in rows on the lands that are cut."""
    rows = np.abs((field.across / DRILL) % 1 - 0.5) * 2
    straw = np.clip(1.5 * rows - 0.35 + (field.random() - 0.5) * 0.7, 0, 1)[..., None]
    bare = field.earth(SOIL)
    stubble = bare + (np.asarray(STRAW, np.float32) * 0.94 - bare) * straw
    dark = np.asarray(STALKS[0], np.float32) * (0.8 + 0.3 * field.random())[..., None]
    field.lay(dark, stubble)


def _grow(field: Stand, tall: float = TALL) -> None:
    """Stands the stubble and the wheat on the ground."""
    wave = field.wind() - 0.5
    ripple = noise(field.along / 1.9, field.across / 0.6, 1.0, field.seed + 5) - 0.5
    uneven = 0.86 + 0.22 * field.noise(0.45, 6) + 0.12 * field.random()
    edge = np.clip((field.from_furrow - 0.12) / 0.3, 0, 1)
    crest = np.sin(np.pi * field.in_row)
    high = tall * field.k * uneven * (0.84 + 0.16 * edge) * (0.82 + 0.18 * crest)
    high *= 1 + 0.2 * wave
    light = 1.05 + 0.3 * wave + 0.16 * ripple + 0.2 * (0.45 - field.in_row)
    light += 0.26 * (field.random() - 0.5)
    thick = THICK * (0.45 + 0.55 * np.sqrt(crest)) * field.thick
    wheat = field.standing & (field.random() < thick)
    field.stalks(wheat, np.where(wheat, high, 0), light, STALKS, NOD * field.k, warmth=WARMTH)
    rows = np.abs((field.across / DRILL) % 1 - 0.5) < 0.2
    short = field.cut & rows & (field.random() < 0.3)
    low = STUBBLE * field.k * (0.6 + 0.7 * field.random())
    straw = (shade(STRAW, 0.72), STRAW, shade(STRAW, 1.08))
    field.stalks(short, np.where(short, low, 0), 0.9 + 0.2 * field.random(), straw, 0)


def _flower(field: Stand) -> None:
    """Poppies and cornflowers along the edges of the field, where no seed was sown."""
    edge = field.standing & (field.inside < 0.55) & (field.inside > 0.1)
    field.fleck((CORNFLOWER, POPPY, POPPY), 90, edge, TALL)


def wheat_field(look: Look, seed: int) -> Sprite:
    """A field of wheat, standing round the middle of its cell."""
    field = Stand(look, seed, WHEAT)
    _lay(field)
    _grow(field)
    _flower(field)
    stooks = field.in_lands(field.cut_lands, 2.6, 0.14, _stook)
    reapers = (person(940, "man", scythe), person(941, "man", scythe), person(942, "woman"))
    return field.picture([*stooks, *field.at_work(reapers)])


def wheat_tuft(index: int) -> Sprite:
    """A tuft of wheat, standing round the middle of its stretch of a row."""
    field = Stand(WHEAT.looks[0], 900, WHEAT, index)
    _lay(field)
    _grow(field)
    return field.tuft_picture()


def circled_field() -> Sprite:
    """A field of wheat with crop circles pressed into it."""
    field = Stand(Look(0, 0), 915, WHEAT)
    pressed, combed = _circles(field)
    field.standing &= ~pressed
    _lay(field)
    lying = np.asarray(PRESSED, np.float32) * (0.82 + 0.2 * combed)[..., None]
    field.rgb[pressed] = lying[pressed]
    _grow(field, TALL * CIRCLED_TALL)
    _flower(field)
    return field.picture()


def _circles(field: Stand) -> tuple[Mask, Floats]:
    """Where crop circles press the wheat flat, and how the stalks pressed there lie, from 0 to 1:
    combed round each circle's middle and along each path."""
    x, y = field.x, field.y - CIRCLES_DOWN
    flat = np.zeros(x.shape, dtype=bool)
    lie = np.zeros(x.shape, dtype=np.float32)
    for middle, inner, outer in CIRCLES:
        out = np.hypot(x - middle, y)
        inside = (out >= inner) & (out < outer) & ~flat
        lie[inside] = np.sin(np.arctan2(y, x - middle) * SPOKES + out * 4)[inside]
        flat |= inside
    for start, end, half in PATHS:
        inside = (np.abs(y) < half) & (x >= start) & (x <= end) & ~flat
        lie[inside] = np.sin(y * 9)[inside]
        flat |= inside
    return flat & field.ground, 0.5 + 0.5 * lie


def _stook(seed: int):
    """A stook: sheaves of wheat stood up in two rows leaning on each other, ears together at the
    top, each tied round its middle."""

    def drawn() -> Sprite:
        rng = random.Random(seed)
        p = Painter(8, 8, (4, 6))
        p.blob(-0.9 * M, -0.35 * M, 2.0 * M, 0.5 * M, (24, 22, 14), 84)
        sheaves = [(-0.75, -0.3), (0.0, -0.36), (0.75, -0.3), (-0.5, 0.25), (0.3, 0.3), (0.95, 0.2)]
        for x, y in sheaves:
            lean = -x * 0.42
            for n in range(15):
                spread = (n / 7 - 1) * rng.uniform(0.8, 1.1)
                tone = shade(SHEAF, 1.05 - 0.2 * spread - 0.1 * x + rng.uniform(-0.12, 0.12))
                low = (round(tone[0] * 0.84), round(tone[1] * 0.74), round(tone[2] * 0.66))
                foot = ((x + 0.36 * spread) * M, (y / 2 + 0.08 * rng.random()) * M)
                tied = ((x + lean * 0.6 + 0.16 * spread) * M, (y / 2 - 1.15) * M)
                ear = ((x + lean + 0.42 * spread) * M, (y / 2 - rng.uniform(1.75, 2.1)) * M)
                _bar(p, foot, tied, 0.13 * M, low)
                _bar(p, tied, ear, 0.14 * M, tone)
                across, down = 0.09 * M, 0.12 * M
                box = (ear[0] - across, ear[1] - down, ear[0] + across, ear[1] + down)
                p.blob(*box, shade(tone, 1.1))
            band = (y / 2 - 1.15) * M
            left, right = (x + lean * 0.6 - 0.18) * M, (x + lean * 0.6 + 0.18) * M
            _bar(p, (left, band), (right, band), 0.1 * M, (150, 112, 56))
        return p.sprite()

    return drawn


# The sprite of the field with crop circles.
CIRCLED = "wheat_circles"
WHEAT = Crop(
    "wheat", 4, wheat_field, wheat_tuft, tall=TALL, surprise=CIRCLED, surprised=circled_field
)
