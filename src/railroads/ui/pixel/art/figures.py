"""How people are built as lit models in metres (railroads.ui.pixel.art.street_parts): bodies of
rounded skins with jointed arms and legs, so each can walk, carry, push or hold someone's arm,
dressed by the cut of their coats and skirts, under the hats and the hair of their years, and
what they carry.

Each stands on its own middle facing along u, v running to its right, at its true size: whoever
sets it down draws it FOLK times that. Nobody has a dark line round them, as someone so small
would drown in it."""

import itertools
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import egg, lettered, limb, loft, oval, panel, sheet

# Skin from the palest to the darkest, and hair.
SKINS: tuple[RGB, ...] = ((234, 190, 160), (220, 170, 136), (182, 128, 92), (124, 82, 58))
HAIRS: dict[str, RGB] = {
    "black": (36, 30, 30),
    "brown": (88, 58, 40),
    "fair": (204, 164, 96),
    "red": (164, 84, 44),
    "grey": (176, 172, 166),
}
BLACK: RGB = (46, 44, 52)
LINEN: RGB = (238, 232, 218)
STRAW: RGB = (222, 196, 132)
DENIM: RGB = (84, 112, 152)

# Where a hand is, from its shoulder: ahead, out to the side and up. The elbow bends behind and
# below the line between them.
HANGING: Vec = (0.05, 0.05, -0.54)
FORTH: Vec = (0.17, 0.04, -0.50)
BACK: Vec = (-0.17, 0.04, -0.49)
BENT: Vec = (0.30, -0.02, -0.28)
RAISED: Vec = (0.26, 0.06, 0.22)
HIP: Vec = (0.02, 0.07, -0.40)
CLASPED: Vec = (0.24, -0.15, -0.30)
PUSHING: Vec = (0.42, -0.02, -0.34)
LINKED: Vec = (0.14, 0.16, -0.26)
CHIN: Vec = (0.27, -0.07, 0.02)
SHOULDER = 1.42
# How far under someone sitting down their seat lies below where their hips would be.
SEAT_LOW = 0.86


@dataclass(frozen=True)
class Man:
    """How a man is dressed and stands."""

    coat: RGB
    trousers: RGB
    hat: str = ""
    hat_colour: RGB = BLACK
    skin: int = 0
    hair: str = "brown"
    locks: str = "short"
    beard: bool = False
    # How far below the waist his coat reaches and how far its skirts stand out.
    skirts: float = 0.0
    flare: float = 0.03
    waistcoat: RGB | None = None
    apron: RGB | None = None
    sleeves: RGB | None = None
    # Sleeves and trousers that end at the elbow and at the knee, with stockings or bare skin
    # below.
    short_sleeves: bool = False
    shorts: bool = False
    socks: RGB | None = None
    shoes: RGB = (40, 34, 32)
    right: Vec = BACK
    left: Vec = FORTH
    stride: float = 0.20
    stout: float = 1.12
    wide_legs: float = 0.0
    scarf: RGB | None = None
    # A collar of fur or cloth round his neck, a belt, a hood hanging behind and a rucksack.
    collar: RGB | None = None
    belt: RGB | None = None
    hood: RGB | None = None
    pack: RGB | None = None
    seated: bool = False
    cape: RGB | None = None


@dataclass(frozen=True)
class Woman:
    """How a woman is dressed and stands: her skirt by its cut (SKIRTS) or "slacks", its tiers of
    `trim`, and what she wears over it."""

    dress: RGB
    cut: str
    trim: RGB | None = None
    hat: str = ""
    hat_colour: RGB = STRAW
    ribbon: RGB = (120, 40, 60)
    skin: int = 0
    hair: str = "brown"
    locks: str = "bun"
    bodice: RGB | None = None
    shawl: RGB | None = None
    apron: RGB | None = None
    right: Vec = HANGING
    left: Vec = BENT
    stride: float = 0.12
    stockings: RGB | None = None
    shoes: RGB = (46, 38, 36)
    # How full her sleeves are, and how far they puff out at the shoulder.
    sleeves: float = 1.0
    puffed: float = 0.0
    short_sleeves: bool = False
    # How far below her waist her jacket reaches over her skirt.
    jacket: float = 0.0
    collar: RGB | None = None
    belt: RGB | None = None
    hood: RGB | None = None
    pack: RGB | None = None
    seated: bool = False


def dressed[Look: (Man, Woman)](
    look: int, looks: Sequence[Look], again: Sequence[tuple[int, dict[str, object]]]
) -> tuple[int, Look]:
    """The look asked for: one of `looks`, or past them one of them `again` in other colours; and
    which of `looks` it is or was made from."""
    look %= len(looks) + len(again)
    if look < len(looks):
        return look, looks[look]
    first, changed = again[look - len(looks)]
    return first, replace(looks[first], **changed)


# How each cut of skirt runs, level by level from the waist down: how high, how far back its middle
# lies, and how far out it stands along u and along v.
SKIRTS: dict[str, tuple[tuple[float, float, float, float], ...]] = {
    "crinoline": (
        (1.08, 0.0, 0.10, 0.125),
        (1.00, -0.02, 0.25, 0.26),
        (0.84, -0.04, 0.37, 0.38),
        (0.60, -0.05, 0.48, 0.48),
        (0.32, -0.06, 0.55, 0.54),
        (0.03, -0.06, 0.60, 0.58),
    ),
    "bustle": (
        (1.08, 0.0, 0.095, 0.12),
        (1.00, -0.09, 0.21, 0.17),
        (0.88, -0.17, 0.29, 0.21),
        (0.66, -0.15, 0.29, 0.24),
        (0.34, -0.14, 0.32, 0.27),
        (0.03, -0.17, 0.40, 0.31),
    ),
    "bell": (
        (1.06, 0.0, 0.09, 0.115),
        (0.94, -0.02, 0.15, 0.17),
        (0.66, -0.03, 0.18, 0.195),
        (0.34, -0.04, 0.24, 0.245),
        (0.03, -0.06, 0.35, 0.34),
    ),
    "plain": (
        (1.06, 0.0, 0.11, 0.14),
        (0.92, -0.01, 0.18, 0.20),
        (0.60, -0.02, 0.22, 0.24),
        (0.08, -0.02, 0.28, 0.30),
    ),
    "straight": (
        (1.02, 0.0, 0.125, 0.155),
        (0.86, -0.01, 0.145, 0.17),
        (0.46, 0.0, 0.185, 0.175),
    ),
    "flared": (
        (1.07, 0.0, 0.095, 0.12),
        (0.92, -0.01, 0.16, 0.18),
        (0.66, -0.01, 0.22, 0.235),
        (0.40, -0.01, 0.275, 0.285),
    ),
    "full": (
        (1.08, 0.0, 0.085, 0.11),
        (0.98, 0.0, 0.21, 0.22),
        (0.76, 0.0, 0.33, 0.34),
        (0.44, 0.0, 0.42, 0.42),
    ),
    "long": (
        (1.07, 0.0, 0.095, 0.12),
        (0.90, -0.01, 0.16, 0.18),
        (0.60, -0.01, 0.21, 0.225),
        (0.24, -0.01, 0.29, 0.30),
    ),
    "mini": (
        (1.04, 0.0, 0.11, 0.14),
        (0.88, 0.0, 0.145, 0.17),
        (0.64, 0.0, 0.17, 0.195),
    ),
    # Trousers, and none at all for someone whose lap is drawn apart.
    "slacks": ((1.07, 0.0, 0.10, 0.125),),
    "waist": ((1.07, 0.0, 0.095, 0.12),),
}


def _legs(
    s: Scene,
    stride: float,
    cloth: RGB,
    shoes: RGB,
    wide: float = 0.0,
    below: RGB | None = None,
    slim: float = 1.0,
) -> None:
    """Two legs in step, `stride` metres either way: in `cloth` down to the ankle or, with
    something else `below` the knee, stockings or bare skin, down to the knee."""
    for side, step in ((0.092, stride), (-0.092, -stride)):
        lift = 0.06 if step < 0 else 0.0
        hip: Vec = (0.0, side, 0.94)
        knee: Vec = (step * 0.55 + 0.03, side, 0.50 + lift * 0.4)
        ankle: Vec = (step, side * 1.06, 0.09 + lift)
        paint = Paint(cloth)
        if below is None:
            thick = (0.098 * slim, (0.076 + wide * 0.4) * slim, (0.062 + wide) * slim)
            limb(s, (hip, knee, ankle), thick, paint, 8, ends=True)
        else:
            limb(s, (hip, knee), (0.098 * slim, (0.078 + wide) * slim), paint, 8, ends=True)
            limb(s, (knee, ankle), (0.055, 0.040), Paint(below), 7, ends=True)
        shoe = Paint(shoes)
        u, v, z = ankle
        oval(
            s,
            [
                (z - 0.09, u + 0.05, 0.135, 0.048),
                (z - 0.04, u + 0.05, 0.13, 0.05),
                (z + 0.01, u + 0.01, 0.07, 0.045),
            ],
            shoe,
            8,
            (None, shoe),
            aside=v,
        )


def _sitting_legs(s: Scene, trousers: RGB, shoes: RGB, apart: float = 0.10) -> None:
    """The legs of someone sitting, their knees ahead and their feet on the floor under them."""
    cloth, shoe = Paint(trousers), Paint(shoes)
    for side in (apart, -apart):
        limb(
            s,
            (
                (0.0, side, 0.95),
                (0.42, side * 1.15, 0.97),
                (0.46, side * 1.15, 0.54),
            ),
            (0.10, 0.078, 0.066),
            cloth,
            8,
            ends=True,
        )
        egg(s, (0.53, side * 1.15, 0.50), (0.12, 0.048, 0.05), shoe, 8, 4)


def _arm(
    s: Scene,
    side: float,
    hand: Vec,
    sleeve: Paint,
    skin: Paint,
    thick: float = 0.058,
    puffed: float = 0.0,
    bare: bool = False,
) -> Vec:
    """An arm on the `side` given, 1 for the right, its hand where `hand` says from the shoulder,
    its sleeve `puffed` out above the elbow or ending there, the rest of it `bare`; returns where
    the hand is."""
    shoulder: Vec = (0.0, side * 0.195, SHOULDER - 0.03)
    u, v, z = hand
    at: Vec = (shoulder[0] + u, shoulder[1] + side * v, shoulder[2] + z)
    span = math.dist(shoulder, at)
    bend = math.sqrt(max(0.0, 0.29**2 - (span / 2) ** 2))
    elbow: Vec = (
        (shoulder[0] + at[0]) / 2 - bend * 0.75,
        (shoulder[1] + at[1]) / 2 + side * bend * 0.5,
        (shoulder[2] + at[2]) / 2 - bend * 0.45,
    )
    if puffed:
        half: Vec = (
            (shoulder[0] + elbow[0]) / 2,
            (shoulder[1] + elbow[1]) / 2 + side * 0.02,
            (shoulder[2] + elbow[2]) / 2 + 0.02,
        )
        full = (thick, thick + puffed, thick * 0.95, thick * 0.72)
        limb(s, (shoulder, half, elbow, at), full, sleeve, 8, ends=True)
    elif bare:
        limb(s, (shoulder, elbow), (thick, thick * 0.95), sleeve, 7, ends=True)
        limb(s, (elbow, at), (thick * 0.72, thick * 0.60), skin, 7, ends=True)
    else:
        limb(s, (shoulder, elbow, at), (thick, thick * 0.88, thick * 0.72), sleeve, 7, ends=True)
    egg(s, (at[0] + u * 0.06, at[1], at[2] + z * 0.05), (0.048, 0.04, 0.052), skin, 7, 4)
    return at


def _head(s: Scene, skin: RGB, hair: RGB, style: str = "short", beard: bool = False) -> None:
    """A head with its hair, over a neck."""
    face = Paint(skin)
    oval(s, [(1.42, 0.0, 0.055, 0.055), (1.56, 0.01, 0.052, 0.05)], face.toned(0.92), 8)
    egg(s, (0.02, 0.0, 1.63), (0.094, 0.076, 0.118), face, 10, 7)
    locks = Paint(hair)
    if style != "bald":
        egg(s, (-0.018, 0.0, 1.655), (0.098, 0.086, 0.108), locks, 10, 7)
    if style == "bun":
        egg(s, (-0.11, 0.0, 1.66), (0.055, 0.06, 0.055), locks, 8, 5)
    elif style == "long":
        oval(
            s,
            [(1.40, -0.06, 0.05, 0.10), (1.52, -0.055, 0.07, 0.10), (1.64, -0.04, 0.085, 0.09)],
            locks,
            8,
            (locks, None),
        )
    elif style == "bob":
        oval(
            s,
            [(1.53, -0.03, 0.085, 0.10), (1.64, -0.02, 0.10, 0.10), (1.74, -0.01, 0.08, 0.08)],
            locks,
            9,
            (locks, locks),
        )
    elif style == "big":
        egg(s, (-0.035, 0.0, 1.655), (0.128, 0.125, 0.145), locks, 10, 7)
    elif style == "tail":
        limb(
            s,
            ((-0.10, 0.0, 1.72), (-0.18, 0.0, 1.66), (-0.19, 0.0, 1.46)),
            (0.035, 0.045, 0.018),
            locks,
            7,
            ends=True,
        )
    elif style == "plaits":
        for side in (-1.0, 1.0):
            limb(
                s,
                ((-0.03, side * 0.08, 1.60), (-0.02, side * 0.125, 1.42)),
                (0.032, 0.02),
                locks,
                6,
                ends=True,
            )
    if beard:
        egg(s, (0.075, 0.0, 1.555), (0.05, 0.062, 0.07), locks, 8, 5)


type Profile = Sequence[tuple[float, float]]


def _crowned(
    s: Scene, brim: Profile, band: Profile, crown: Profile, felt: Paint, ribbon: Paint
) -> None:
    """A hat of a brim, the ribbon round it and a crown, each as how far out it stands at each
    height."""
    s.lathe(brim, felt, felt, sides=12)
    s.lathe(band, ribbon, None, sides=12)
    s.lathe(crown, felt, felt, sides=12)


def _peak(s: Scene, paint: Paint, long: float = 0.17) -> None:
    """The peak of a cap over someone's eyes."""
    s.face(
        [(0.07, -0.08, 1.70), (long, -0.05, 1.68), (long, 0.05, 1.68), (0.07, 0.08, 1.70)], paint
    )


def _hat(s: Scene, kind: str, colour: RGB, ribbon: RGB) -> None:
    """A hat by its kind, on a head at its true height."""
    felt, band = Paint(colour), Paint(ribbon)
    if kind == "top":
        s.lathe([(1.70, 0.160), (1.712, 0.160)], felt, felt, sides=12)
        s.lathe([(1.712, 0.094), (1.745, 0.094)], band, None, sides=12)
        s.lathe([(1.745, 0.094), (1.86, 0.092), (1.92, 0.101)], felt, felt.toned(1.3), sides=12)
    elif kind == "bowler":
        s.lathe([(1.69, 0.138), (1.702, 0.138)], felt, felt, sides=12)
        dome = [(1.702, 0.104), (1.75, 0.102), (1.79, 0.08), (1.812, 0.04)]
        s.lathe(dome, felt, felt, sides=12)
    elif kind == "cap":
        oval(
            s,
            [(1.69, -0.005, 0.108, 0.096), (1.715, 0.0, 0.135, 0.115), (1.75, -0.01, 0.07, 0.07)],
            felt,
            10,
            (None, felt),
        )
        _peak(s, felt.toned(0.8))
    elif kind == "ball":
        oval(
            s,
            [(1.685, -0.01, 0.106, 0.094), (1.73, -0.01, 0.104, 0.092), (1.78, -0.015, 0.06, 0.06)],
            felt,
            10,
            (None, felt),
        )
        _peak(s, band, 0.21)
    elif kind == "peaked":
        s.lathe([(1.69, 0.10), (1.73, 0.10)], band, None, sides=10)
        s.lathe([(1.73, 0.10), (1.765, 0.135), (1.78, 0.125)], felt, felt, sides=10)
        _peak(s, Paint(BLACK))
    elif kind == "fedora":
        _crowned(
            s,
            [(1.685, 0.155), (1.70, 0.15)],
            [(1.70, 0.10), (1.73, 0.10)],
            [(1.73, 0.10), (1.80, 0.088), (1.815, 0.06)],
            felt,
            band,
        )
    elif kind == "straw":
        _crowned(
            s,
            [(1.68, 0.21), (1.69, 0.21)],
            [(1.69, 0.10), (1.72, 0.10)],
            [(1.72, 0.10), (1.79, 0.075)],
            felt,
            band,
        )
    elif kind == "boater":
        _crowned(
            s,
            [(1.69, 0.155), (1.702, 0.155)],
            [(1.702, 0.10), (1.745, 0.10)],
            [(1.745, 0.10), (1.775, 0.10)],
            felt,
            band,
        )
    elif kind == "bonnet":
        rings = []
        for u, r, z in ((-0.11, 0.07, 1.655), (-0.05, 0.112, 1.655), (0.06, 0.128, 1.65)):
            rings.append(
                [
                    (u, r * math.cos(a), z + r * math.sin(a))
                    for a in (math.pi * (k / 9 * 1.36 - 0.18) for k in range(10))
                ]
            )
        loft(s, rings, felt, (felt.toned(0.85), None), closed=False)
        for side in (-1.0, 1.0):
            s.bar((0.04, side * 0.10, 1.60), (0.05, side * 0.05, 1.49), 0.03, band)
    elif kind == "wide":
        oval(
            s,
            [(1.70, 0.0, 0.235, 0.225), (1.715, 0.0, 0.235, 0.225)],
            felt,
            14,
            (felt.toned(0.7), felt),
        )
        s.lathe([(1.715, 0.115), (1.79, 0.105)], band, felt, sides=12)
        blossoms = ((0.06, 0.10, 1.2), (-0.05, 0.12, 0.95), (0.10, 0.0, 1.1), (-0.10, -0.06, 1.0))
        for u, v, tone in blossoms:
            ball(s, u, v, 1.755, 0.05, band.toned(tone), 7)
    elif kind == "cloche":
        oval(
            s,
            [
                (1.60, 0.0, 0.125, 0.11),
                (1.66, -0.005, 0.112, 0.102),
                (1.74, -0.015, 0.10, 0.095),
                (1.78, -0.02, 0.05, 0.05),
            ],
            felt,
            12,
            (None, felt),
        )
        oval(s, [(1.655, -0.002, 0.116, 0.106), (1.685, -0.006, 0.110, 0.102)], band, 12)
    elif kind == "pillbox":
        s.lathe([(1.725, 0.085), (1.79, 0.08)], felt, felt.toned(1.1), sides=12)
    elif kind == "beret":
        oval(
            s,
            [(1.705, -0.02, 0.095, 0.09), (1.735, -0.03, 0.135, 0.13), (1.775, -0.04, 0.06, 0.06)],
            felt,
            10,
            (None, felt),
        )
    elif kind == "scarf":
        oval(
            s,
            [
                (1.50, -0.02, 0.075, 0.08),
                (1.58, -0.02, 0.10, 0.092),
                (1.68, -0.02, 0.105, 0.092),
                (1.76, -0.025, 0.06, 0.06),
            ],
            felt,
            10,
            (None, felt),
        )
    elif kind == "veil":
        oval(
            s,
            [
                (1.16, -0.12, 0.08, 0.20),
                (1.40, -0.09, 0.10, 0.19),
                (1.62, -0.035, 0.105, 0.105),
                (1.76, -0.02, 0.07, 0.07),
            ],
            felt,
            10,
            (felt.toned(0.6), felt),
        )
        oval(s, [(1.47, 0.0, 0.10, 0.10), (1.54, 0.01, 0.075, 0.08)], Paint(LINEN), 10)
    elif kind == "helmet":
        s.lathe([(1.675, 0.125), (1.69, 0.125)], felt, None, sides=12)
        dome = [(1.69, 0.11), (1.78, 0.098), (1.86, 0.06), (1.885, 0.02)]
        s.lathe(dome, felt, felt, sides=12)
        s.lathe([(1.885, 0.018), (1.91, 0.018)], band, band, sides=6)
        ball(s, 0.105, 0.0, 1.745, 0.026, band, 6)
    elif kind == "fireman":
        s.lathe([(1.675, 0.14), (1.69, 0.145)], felt, None, sides=12)
        dome = [(1.69, 0.112), (1.77, 0.104), (1.83, 0.07), (1.85, 0.02)]
        s.lathe(dome, felt, felt, sides=12)
        s.bar((-0.10, 0.0, 1.76), (0.10, 0.0, 1.80), 0.02, band, 0.09)
    elif kind == "cycle":
        egg(s, (-0.005, 0.0, 1.72), (0.135, 0.098, 0.075), felt, 10, 6)
        for v in (-0.045, 0.0, 0.045):
            s.bar((-0.10, v, 1.775), (0.10, v, 1.775), 0.016, band)
    elif kind == "dome":
        oval(
            s,
            [(1.60, -0.01, 0.12, 0.11), (1.72, -0.01, 0.125, 0.112), (1.80, -0.015, 0.07, 0.07)],
            felt,
            10,
            (None, felt),
        )
    elif kind == "knit":
        oval(
            s,
            [(1.665, -0.01, 0.106, 0.094), (1.71, -0.01, 0.107, 0.095), (1.765, -0.02, 0.07, 0.07)],
            felt,
            10,
            (None, felt),
        )
    elif kind == "kepi":
        s.lathe([(1.69, 0.10), (1.785, 0.088)], felt, band, sides=12)
        _peak(s, Paint(BLACK))
    elif kind == "hood":
        oval(
            s,
            [
                (1.46, -0.04, 0.09, 0.11),
                (1.60, -0.03, 0.115, 0.105),
                (1.72, -0.03, 0.105, 0.095),
                (1.79, -0.04, 0.04, 0.04),
            ],
            felt,
            10,
            (None, felt),
        )
    elif kind == "cup":
        s.lathe([(1.70, 0.085), (1.77, 0.05)], felt, felt, sides=10)


def _worn(s: Scene, look: Man | Woman) -> None:
    """What lies over someone's shoulders and back: a collar, a hood and a rucksack."""
    if look.collar is not None:
        fur = Paint(look.collar)
        oval(
            s,
            [(1.36, 0.01, 0.135, 0.185), (1.43, 0.005, 0.125, 0.16), (1.50, 0.0, 0.085, 0.095)],
            fur,
            11,
            (None, fur),
        )
    if look.hood is not None:
        egg(s, (-0.10, 0.0, 1.46), (0.075, 0.12, 0.075), Paint(look.hood), 8, 5)
    if look.pack is not None:
        bag = Paint(look.pack)
        oval(
            s,
            [
                (1.00, -0.21, 0.085, 0.145),
                (1.06, -0.22, 0.105, 0.155),
                (1.34, -0.21, 0.095, 0.15),
                (1.44, -0.18, 0.05, 0.10),
            ],
            bag,
            10,
            (bag, bag),
            squared=0.6,
        )
        oval(
            s,
            [(1.04, -0.32, 0.035, 0.10), (1.20, -0.315, 0.035, 0.10)],
            bag.toned(0.82),
            8,
            (None, bag),
            squared=0.6,
        )
        for side in (-1.0, 1.0):
            s.bar((-0.10, side * 0.12, 1.47), (0.13, side * 0.11, 1.34), 0.045, bag.toned(0.8))
            s.bar((0.13, side * 0.11, 1.34), (0.02, side * 0.17, 1.10), 0.04, bag.toned(0.8))


def man(s: Scene, look: Man) -> dict[str, Vec]:
    """A man as he is dressed; returns where his hands are."""
    with s.thin():
        if look.seated:
            with s.placed(0.0, 0.0, -SEAT_LOW):
                _sitting_legs(s, look.trousers, look.shoes)
                return _man(s, look)
        below = (look.socks or SKINS[look.skin]) if look.shorts else None
        _legs(s, look.stride, look.trousers, look.shoes, look.wide_legs, below)
        return _man(s, look)


def _man(s: Scene, look: Man) -> dict[str, Vec]:
    skin = Paint(SKINS[look.skin])
    coat = Paint(look.coat)
    w = look.stout
    body = [
        (0.88, 0.0, 0.112 * w, 0.162),
        (1.02, 0.005 * w, 0.108 * w, 0.150),
        (1.20, 0.010, 0.120 * w, 0.172),
        (1.36, 0.004, 0.118, 0.196),
        (1.44, -0.004, 0.092, 0.178),
        (1.49, -0.004, 0.055, 0.075),
    ]
    oval(s, body, coat, 12, (Paint(look.trousers), coat))
    if look.skirts and look.seated:
        for side in (-1.0, 1.0):
            s.box((-0.14, 0.40), (side * 0.11 - 0.10, side * 0.11 + 0.10), (0.86, 1.06), coat)
    elif look.skirts:
        low = 1.04 - look.skirts
        flare = look.flare
        oval(
            s,
            [
                (low, -0.02, 0.125 * w + flare * 1.6, 0.172 + flare * 1.4),
                (
                    1.04 - look.skirts / 2,
                    -0.012,
                    0.122 * w + flare * 0.8,
                    0.168 + flare * 0.7,
                ),
                (1.06, 0.004, 0.112 * w, 0.156),
            ],
            coat,
            12,
            (coat.toned(0.6), None),
        )
    if look.belt is not None:
        strap = Paint(look.belt)
        oval(s, [(1.03, 0.005, 0.120 * w, 0.164), (1.085, 0.006, 0.120 * w, 0.166)], strap, 12)
    front = look.apron or look.waistcoat
    if front is not None:
        low = 0.56 if look.apron else 0.98
        cloth = Paint(front)
        depth = 0.135 * w + (look.flare if look.skirts else 0.0)
        wide = (0.15, 0.12) if look.apron else (0.06, 0.05)
        for (z0, v0), (z1, v1) in (
            ((low, wide[0]), (1.02, wide[1])),
            ((1.02, wide[1]), (1.38, 0.08)),
        ):
            panel(
                s,
                [
                    (depth, -v0, z0),
                    (depth, v0, z0),
                    (depth - 0.01, v1, z1),
                    (depth - 0.01, -v1, z1),
                ],
                cloth,
                (1, 0, 0),
            )
    if look.waistcoat is not None and not look.apron:
        panel(
            s,
            [
                (0.140 * w, -0.035, 1.30),
                (0.140 * w, 0.035, 1.30),
                (0.10, 0.03, 1.47),
                (0.10, -0.03, 1.47),
            ],
            Paint(LINEN),
            (1, 0, 0),
        )
    if look.cape is not None:
        wool = Paint(look.cape)
        for low, high, wide_out in ((1.14, 1.40, 0.275), (1.26, 1.47, 0.235)):
            oval(
                s,
                [(low, -0.005, wide_out * 0.74, wide_out), (high, -0.004, 0.10, wide_out * 0.55)],
                wool.toned(1.0 if wide_out > 0.25 else 1.12),
                12,
                (wool.toned(0.6), None),
            )
    sleeve = Paint(look.sleeves) if look.sleeves else coat.toned(0.94)
    hands = {
        "right": _arm(s, 1.0, look.right, sleeve, skin, bare=look.short_sleeves),
        "left": _arm(s, -1.0, look.left, sleeve, skin, bare=look.short_sleeves),
    }
    _head(s, SKINS[look.skin], HAIRS[look.hair], look.locks, look.beard)
    _worn(s, look)
    if look.scarf is not None:
        wool = Paint(look.scarf)
        oval(s, [(1.46, 0.0, 0.085, 0.09), (1.53, 0.005, 0.08, 0.08)], wool, 9, (wool, wool))
        s.bar((0.10, 0.03, 1.48), (0.135, 0.05, 1.18), 0.05, wool)
    if look.hat:
        band = look.scarf or (look.hat_colour if look.hat != "top" else (58, 54, 58))
        brass = look.hat in ("helmet", "fireman")
        _hat(s, look.hat, look.hat_colour, (206, 206, 200) if brass else darker(band))
    return hands


def darker(colour: RGB, share: float = 0.55) -> RGB:
    r, g, b = colour
    return round(r * share), round(g * share), round(b * share)


def woman(s: Scene, look: Woman) -> dict[str, Vec]:
    """A woman as she is dressed; returns where her hands are."""
    with s.thin():
        if look.seated:
            with s.placed(0.0, 0.0, -SEAT_LOW):
                return _woman(s, look)
        return _woman(s, look)


# How a long skirt lies over someone's lap and down to the floor before her.
LAP = (
    (0.50, 0.36, 0.20, 0.30),
    (0.74, 0.31, 0.24, 0.31),
    (0.94, 0.19, 0.30, 0.30),
    (1.03, 0.04, 0.16, 0.20),
    (1.09, 0.0, 0.095, 0.12),
)


def _woman(s: Scene, look: Woman) -> dict[str, Vec]:
    _below_her_waist(s, look)
    return _above_her_waist(s, look)


def _below_her_waist(s: Scene, look: Woman) -> None:
    cloth = Paint(look.dress)
    skirt = SKIRTS[look.cut]
    levels = list(reversed(skirt))
    if look.seated:
        _her_lap(s, look, skirt[-1][0] > 0.2)
    elif look.cut == "slacks":
        _legs(s, look.stride, look.dress, look.shoes, slim=0.92)
        hips = [(0.84, -0.01, 0.125, 0.165), (0.96, -0.01, 0.125, 0.168), (1.08, 0.0, 0.10, 0.125)]
        oval(s, hips, cloth, 12, (cloth, None))
    elif look.cut != "waist":
        if skirt[-1][0] > 0.2:
            stocking = look.stockings or SKINS[look.skin]
            _legs(s, look.stride, stocking, look.shoes, below=stocking, slim=0.82)
        else:
            for side, step in ((0.07, look.stride), (-0.07, -look.stride)):
                toe: Vec = (skirt[-1][2] * 0.62 + step * 0.4, side, 0.04)
                egg(s, toe, (0.10, 0.045, 0.045), Paint(look.shoes), 8, 4)
        oval(s, levels, cloth, 16, (cloth.toned(0.5), None))
        if look.trim is not None:
            _tiers(s, levels, Paint(look.trim), look.cut == "bustle")
        if look.apron is not None:
            _apron(s, levels, Paint(look.apron))


def _above_her_waist(s: Scene, look: Woman) -> dict[str, Vec]:
    skin = Paint(SKINS[look.skin])
    bodice = Paint(look.bodice or look.dress)
    waist, _, deep, broad = (1.09, 0.0, 0.095, 0.12) if look.seated else SKIRTS[look.cut][0]
    oval(
        s,
        [
            (waist - 0.03, 0.0, deep * 1.05, broad * 1.05),
            (1.20, 0.012, 0.108, 0.145),
            (1.32, 0.018, 0.118, 0.160),
            (1.40, 0.004, 0.090, 0.160),
            (1.46, 0.0, 0.052, 0.07),
        ],
        bodice,
        12,
        (None, skin),
    )
    if look.jacket and not look.seated:
        oval(
            s,
            [
                (1.04 - look.jacket, -0.01, 0.165, 0.195),
                (1.04 - look.jacket * 0.4, -0.005, 0.145, 0.175),
                (1.14, 0.006, 0.112, 0.142),
            ],
            bodice,
            12,
            (bodice.toned(0.6), None),
        )
    if look.belt is not None:
        oval(s, [(1.045, 0.0, 0.117, 0.145), (1.10, 0.0, 0.117, 0.145)], Paint(look.belt), 12)
    sleeve, thick = bodice.toned(0.95), 0.05 * look.sleeves
    hands = {
        name: _arm(s, side, hand, sleeve, skin, thick, look.puffed, look.short_sleeves)
        for name, side, hand in (("right", 1.0, look.right), ("left", -1.0, look.left))
    }
    if look.shawl is not None:
        oval(
            s,
            [
                (0.96, -0.09, 0.20, 0.24),
                (1.16, -0.045, 0.175, 0.245),
                (1.34, -0.02, 0.14, 0.215),
                (1.45, -0.01, 0.075, 0.10),
            ],
            Paint(look.shawl),
            12,
        )
    _head(s, SKINS[look.skin], HAIRS[look.hair], look.locks)
    _worn(s, look)
    if look.hat:
        _hat(s, look.hat, look.hat_colour, look.ribbon)
    return hands


def _her_lap(s: Scene, look: Woman, short: bool) -> None:
    """The skirt and the knees of a woman sitting."""
    cloth = Paint(look.dress)
    if look.cut == "slacks":
        _sitting_legs(s, look.dress, look.shoes, 0.08)
    elif short:
        _sitting_legs(s, look.stockings or SKINS[look.skin], look.shoes, 0.07)
        oval(s, LAP[2:], cloth, 14, (cloth.toned(0.6), None))
    else:
        oval(s, LAP, cloth, 14, (cloth.toned(0.5), None))


def _tiers(
    s: Scene, levels: Sequence[tuple[float, float, float, float]], band: Paint, high_up: bool
) -> None:
    """Bands of trimming round a skirt, at the foot of each of its levels."""
    for low, high in itertools.pairwise(levels):
        if high[0] > 0.8 and not high_up:
            break
        tall = min(0.07, (high[0] - low[0]) * 0.4)
        share, out = tall / (high[0] - low[0]), 0.014
        oval(
            s,
            [
                (low[0] + 0.005, low[1], low[2] + out, low[3] + out),
                (
                    low[0] + tall,
                    low[1] + (high[1] - low[1]) * share,
                    low[2] + (high[2] - low[2]) * share + out,
                    low[3] + (high[3] - low[3]) * share + out,
                ),
            ],
            band,
            16,
        )


def _apron(s: Scene, levels: Sequence[tuple[float, float, float, float]], cloth: Paint) -> None:
    spread = [math.radians(a) for a in (-48, -24, 0, 24, 48)]
    out = 0.018
    sheets = []
    for z, u, du, dv in levels:
        rise = 0.10 if z == levels[0][0] else 0.0
        sheets.append(
            [(u + (du + out) * math.cos(a), (dv + out) * math.sin(a), z + rise) for a in spread]
        )
    loft(s, sheets, cloth, closed=False)


def from_the_waist(s: Scene, look: Woman) -> None:
    """A woman from the waist up, for one whose lap is drawn apart."""
    with s.thin():
        _woman(s, replace(look, cut="waist", trim=None, apron=None, seated=False))


def from_the_hips(s: Scene, look: Man) -> None:
    """A man from the hips up, for one whose legs are drawn apart."""
    with s.thin():
        _man(s, look)


# How high someone bends, and how high the hips of someone kneeling are lower than standing.
HIPS = 0.96
KNEELING = 0.50


def bent(s: Scene, look: Man | Woman, lean: float) -> dict[str, Vec]:
    """Someone standing bent `lean` degrees forward over what they are doing; returns where their
    hands are."""
    with s.thin():
        if isinstance(look, Man):
            below = (look.socks or SKINS[look.skin]) if look.shorts else None
            _legs(s, look.stride, look.trousers, look.shoes, look.wide_legs, below)
        else:
            _below_her_waist(s, look)
        return _leaning(s, look, lean, 0.0)


def kneeling(s: Scene, look: Man | Woman, lean: float) -> dict[str, Vec]:
    """Someone on their knees, bent `lean` degrees forward; returns where their hands are."""
    with s.thin():
        if isinstance(look, Man):
            cloth, shoe = Paint(look.trousers), Paint(look.shoes)
            for side in (-0.11, 0.11):
                hip, knee = (0.0, side, HIPS - KNEELING + 0.02), (0.16, side * 1.1, 0.10)
                limb(s, (hip, knee), (0.10, 0.085), cloth, 8, ends=True)
                limb(s, (knee, (-0.30, side * 1.1, 0.08)), (0.08, 0.055), cloth, 8, ends=True)
                egg(s, (-0.36, side * 1.1, 0.07), (0.10, 0.05, 0.06), shoe, 8, 4)
        else:
            lap = (
                (0.02, -0.12, 0.42, 0.31),
                (0.22, -0.10, 0.38, 0.29),
                (0.42, -0.03, 0.22, 0.22),
                (HIPS - KNEELING + 0.12, 0.0, 0.10, 0.125),
            )
            oval(s, lap, Paint(look.dress), 14, (Paint(look.dress).toned(0.5), None))
        return _leaning(s, look, lean, KNEELING)


def _leaning(s: Scene, look: Man | Woman, lean: float, lower: float) -> dict[str, Vec]:
    with s.placed(0.0, 0.0, HIPS - lower, lean=-lean), s.placed(0.0, 0.0, -HIPS):
        hands = _man(s, look) if isinstance(look, Man) else _above_her_waist(s, look)
    c, n = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    return {
        name: (u * c + (z - HIPS) * n, v, (z - HIPS) * c - u * n + HIPS - lower)
        for name, (u, v, z) in hands.items()
    }


def child(s: Scene, build: Callable[[Scene], object], tall: float = 0.68) -> None:
    """Someone half grown: smaller."""
    with s.placed(scale=tall):
        build(s)


# What people carry.


def cane(s: Scene, hand: Vec, colour: RGB = (70, 46, 34)) -> None:
    u, v, z = hand
    limb(s, ((u - 0.01, v, z + 0.04), (u + 0.10, v + 0.02, 0.0)), (0.016, 0.012), Paint(colour), 5)


def rolled_umbrella(s: Scene, hand: Vec, colour: RGB = (40, 40, 46)) -> None:
    u, v, z = hand
    cloth = Paint(colour)
    limb(s, ((u - 0.01, v, z + 0.05), (u + 0.02, v, z - 0.08)), (0.016, 0.014), cloth, 5)
    limb(s, ((u + 0.02, v, z - 0.08), (u + 0.12, v + 0.02, 0.02)), (0.032, 0.012), cloth, 6)


def parasol(s: Scene, hand: Vec, one: RGB, two: RGB, wide: float = 0.50) -> None:
    """An open parasol held over the shoulder, its gores in two colours with a frill."""
    u, v, z = hand
    top: Vec = (u - 0.14, v + 0.02, 2.02)
    stick = Paint((196, 168, 120))
    s.bar((u, v, z - 0.06), top, 0.022, stick)
    with s.placed(top[0], top[1], top[2] - 0.16, 0, lean=8):
        ribs = 12
        turns = [2 * math.pi * k / ribs for k in range(ribs)]
        for k in range(ribs):
            a, b = turns[k], turns[(k + 1) % ribs]
            paint = Paint(one if k % 2 else two)

            def spot(far: float, turn: float, high: float) -> Vec:
                return far * math.cos(turn), far * math.sin(turn), high

            half, shoulder = wide * 0.62, 0.13
            lower = [spot(wide, a, 0.0), spot(wide, b, 0.0)]
            sheet(s, [*lower, spot(half, b, shoulder), spot(half, a, shoulder)], paint)
            sheet(s, [spot(half, a, shoulder), spot(half, b, shoulder), (0.0, 0.0, 0.2)], paint)
            s.face(
                [spot(wide, a, -0.045), spot(wide, b, -0.045), *reversed(lower)],
                Paint(two if k % 2 else one).toned(0.95),
            )
        s.post(0.0, 0.0, (0.2, 0.28), 0.014, stick, sides=5)


WICKER = Paint((186, 144, 88), Stuff.PLANKS, 0.07)


def basket(s: Scene, hand: Vec, load: Sequence[RGB] = (), size: float = 1.0) -> None:
    """A wicker basket hanging from a hand, heaped with what it carries."""
    u, v, z = hand
    with s.placed(u, v, z - 0.30 * size, scale=size):
        oval(s, [(0.0, 0.0, 0.14, 0.11), (0.16, 0.0, 0.20, 0.16)], WICKER, 10, (None, WICKER))
        bow = [math.pi * k / 6 for k in range(7)]
        handle = [(0.16 * math.cos(a), 0.0, 0.14 + 0.17 * math.sin(a)) for a in bow]
        limb(s, handle, [0.013] * 7, WICKER.toned(0.8), 5)
        for k, colour in enumerate(load):
            a, far = 2.4 * k, 0.095 if k else 0.0
            high = 0.18 if k else 0.23
            ball(s, far * math.cos(a), far * 0.8 * math.sin(a), high, 0.055, Paint(colour), 7)


def bag(
    s: Scene, hand: Vec, colour: RGB, size: tuple[float, float, float] = (0.30, 0.09, 0.22)
) -> None:
    """A bag or a case hanging from a hand by its handle."""
    u, v, z = hand
    long, wide, high = size
    leather = Paint(colour)
    s.box(
        (u - long / 2, u + long / 2),
        (v - wide / 2, v + wide / 2),
        (z - 0.10 - high, z - 0.10),
        leather,
    )
    for side in (-0.3, 0.3):
        foot, grip = (u + long * side, v, z - 0.10), (u + long * side * 0.5, v, z - 0.01)
        s.bar(foot, grip, 0.018, leather)


def sack_on(s: Scene, colour: RGB = (200, 178, 134)) -> None:
    """A sack over the right shoulder."""
    cloth = Paint(colour)
    lengths = ((-0.36, 0.05), (-0.28, 0.14), (0.0, 0.17), (0.26, 0.14), (0.34, 0.05), (0.42, 0.06))
    turns = [2 * math.pi * k / 9 for k in range(9)]
    with s.placed(-0.08, 0.16, 1.58, 90, lean=-14):
        rings = [[(u, r * math.cos(a), r * 0.8 * math.sin(a)) for a in turns] for u, r in lengths]
        loft(s, rings, cloth, (cloth, cloth))


def sheaf_on(s: Scene) -> None:
    """A sheaf of wheat over the right shoulder, its ears hanging behind."""
    straw = Paint((222, 190, 108), Stuff.HAY)
    lengths = ((-0.62, 0.20), (-0.40, 0.17), (-0.05, 0.085), (0.22, 0.13), (0.40, 0.15))
    turns = [2 * math.pi * k / 10 for k in range(10)]
    with s.placed(-0.10, 0.18, 1.58, lean=-12):
        rings = [[(u, r * math.cos(a), r * math.sin(a)) for a in turns] for u, r in lengths]
        loft(s, rings, straw, (straw.toned(0.9), straw.toned(1.08)))
        band = [[(u, r * 1.1 * v, r * 1.1 * z) for v, z in _ROUND] for u, r in ((-0.09, 0.09),) * 2]
        loft(s, [[(u + 0.06 * n, v, z) for u, v, z in rim] for n, rim in enumerate(band)], WICKER)


_ROUND = [(math.cos(math.pi * k / 5), math.sin(math.pi * k / 5)) for k in range(10)]


def tool(s: Scene, hand: Vec, kind: str) -> None:
    """A long tool over the shoulder: a rake, a fork, a scythe, a broom or a shovel."""
    u, v, z = hand
    foot: Vec = (u + 0.24, v, z - 0.12)
    tip: Vec = (u - 1.16, v + 0.03, z + 0.78)
    s.bar(foot, tip, 0.032, Paint((190, 152, 102)))
    steel, wood = Paint((146, 150, 156)), Paint((168, 128, 82))
    x, y, w = tip
    if kind == "rake":
        s.bar((x, y - 0.3, w), (x, y + 0.3, w), 0.045, wood)
        for k in range(7):
            at = y - 0.27 + 0.09 * k
            s.bar((x, at, w), (x - 0.04, at, w - 0.11), 0.018, wood)
    elif kind == "fork":
        for k in (-1, 0, 1):
            s.bar((x, y + 0.07 * k, w), (x - 0.22, y + 0.08 * k, w + 0.16), 0.018, steel)
        s.bar((x, y - 0.08, w), (x, y + 0.08, w), 0.025, steel)
    elif kind == "scythe":
        points = [(x + 0.018 * k * k, y + 0.15 * k, w - 0.03 * k * k) for k in range(6)]
        for a, b in itertools.pairwise(points):
            s.face(
                [a, b, (b[0] - 0.05, b[1], b[2] + 0.01), (a[0] - 0.07, a[1], a[2] + 0.01)], steel
            )
    elif kind == "brush":
        soot = Paint((58, 54, 54))
        for k in range(12):
            a = 2 * math.pi * k / 12
            s.bar(tip, (x - 0.06, y + 0.27 * math.cos(a), w + 0.27 * math.sin(a)), 0.03, soot)
    elif kind == "crook":
        bow = [math.radians(d) for d in range(-20, 221, 40)]
        hook = [(x - 0.10 + 0.11 * math.cos(a), y, w + 0.11 * math.sin(a)) for a in bow]
        limb(s, [(x, y, w), *hook], [0.018] * (len(hook) + 1), wood, 5)
    else:
        blade = [(x, y - 0.1, w), (x, y + 0.1, w)]
        s.face([*blade, (x - 0.24, y + 0.09, w + 0.15), (x - 0.24, y - 0.09, w + 0.15)], steel)


def ladder_on(s: Scene, long: float = 2.5) -> None:
    """A ladder carried along over the right shoulder."""
    wood = Paint((196, 156, 104))
    with s.placed(0.0, 0.30, 1.50, lean=-5):
        for z in (-0.16, 0.16):
            s.bar((-long / 2, 0.0, z), (long / 2, 0.0, z), 0.045, wood)
        for k in range(8):
            u = -long / 2 + 0.15 + k * (long - 0.3) / 7
            s.bar((u, 0.0, -0.16), (u, 0.0, 0.16), 0.03, wood)


def hoop(s: Scene) -> None:
    """A child's hoop rolling ahead with its stick."""
    wood, r = Paint((206, 170, 112)), 0.36
    turns = [2 * math.pi * k / 14 for k in range(15)]
    points = [(0.62 + r * math.cos(a), 0.10, r + r * math.sin(a)) for a in turns]
    with s.thin():
        limb(s, points, [0.017] * 15, wood, 5)


def papers(s: Scene, hand: Vec, size: float = 0.30) -> None:
    """A sheaf of newspapers under an arm."""
    u, v, z = hand
    sheaf = Paint((236, 232, 220))
    s.box((u - size * 0.7, u + size * 0.5), (v - 0.07, v + 0.07), (z - 0.04, z + 0.22), sheaf)


def phone(s: Scene, hand: Vec) -> None:
    """A telephone held up to look at."""
    u, v, z = hand
    s.box((u + 0.02, u + 0.05), (v - 0.04, v + 0.04), (z + 0.02, z + 0.17), Paint((34, 36, 42)))
    glow = [(u + 0.018, v - 0.035, z + 0.03), (u + 0.018, v + 0.035, z + 0.03)]
    s.face(
        [*glow, (u + 0.018, v + 0.035, z + 0.16), (u + 0.018, v - 0.035, z + 0.16)],
        Paint((196, 222, 246)),
        (-1, 0, 0),
    )


def cup(s: Scene, hand: Vec) -> None:
    """Coffee in a paper cup."""
    u, v, z = hand
    s.lathe([(z + 0.01, 0.036), (z + 0.15, 0.046)], Paint((240, 236, 226)), None, (u + 0.05, v), 8)
    lid = Paint((86, 62, 50))
    s.lathe([(z + 0.15, 0.052), (z + 0.175, 0.048)], lid, lid, (u + 0.05, v), 8)


def headphones(s: Scene, colour: RGB = (48, 48, 54)) -> None:
    shell = Paint(colour)
    bow = [math.pi * k / 8 for k in range(9)]
    with s.thin():
        limb(
            s,
            [(-0.005, 0.098 * math.cos(a), 1.655 + 0.125 * math.sin(a)) for a in bow],
            [0.018] * 9,
            shell,
            6,
        )
        for side in (-1.0, 1.0):
            egg(s, (0.0, side * 0.10, 1.645), (0.048, 0.028, 0.055), shell, 8, 5)


def boards(s: Scene, word: str, paint: RGB, ink: RGB) -> None:
    """The two boards a sandwich man carries, before him and behind, with a word on each."""
    white = Paint(paint)
    edge = Paint(ink)
    for way in (-1.0, 1.0):
        foot, head = way * 0.36, way * 0.20
        corners = [(foot, -0.31, 0.42), (foot, 0.31, 0.42), (head, 0.31, 1.42), (head, -0.31, 1.42)]
        sheet(s, corners, white)
        up = (-way * 0.16 / 1.013, 0.0, 1.0 / 1.013)
        middle = (way * 0.275 + way * 0.01, 0.0, 0.97)
        wide = 0.52 / (len(word) * 1.28)
        lettered(s, word, middle, (0, -way, 0), up, (wide, 0.30), edge, 0.015)
        with s.thin():
            for a, b in itertools.pairwise([*corners, corners[0]]):
                s.bar(a, b, 0.035, edge)
    with s.thin():
        for side in (-1.0, 1.0):
            s.bar((-0.20, side * 0.13, 1.44), (0.20, side * 0.13, 1.44), 0.05, Paint((96, 66, 46)))
