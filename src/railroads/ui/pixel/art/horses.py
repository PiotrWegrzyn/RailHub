"""Horses as lit models in metres (railroads.ui.pixel.art.street_parts): light ones for cabs and
carriages and heavy ones for drays and wagons, standing or walking in harness, in the coats horses
come in.

A horse stands on its own middle facing along u, v running to its right, at its true size."""

import itertools
from dataclasses import dataclass

from railroads.ui.pixel.art.lit_scene import Paint, Scene, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import barrel, egg, limb, loft, panel


@dataclass(frozen=True)
class Horse:
    """A horse's coat, its mane and tail, its legs below the knee and what is white on it."""

    coat: RGB
    mane: RGB
    points: RGB
    hoof: RGB = (58, 50, 44)
    blaze: bool = False
    feathers: RGB | None = None
    patches: RGB | None = None


HORSES: dict[str, Horse] = {
    "bay": Horse((172, 102, 58), (52, 42, 38), (66, 50, 42), blaze=True),
    "chestnut": Horse((204, 122, 66), (222, 166, 108), (192, 116, 64), blaze=True),
    "grey": Horse((224, 222, 216), (240, 238, 232), (172, 170, 168)),
    "black": Horse((84, 76, 74), (48, 44, 44), (66, 58, 56)),
    "dun": Horse((220, 184, 128), (92, 70, 52), (112, 88, 64)),
    "piebald": Horse((232, 226, 214), (78, 62, 56), (232, 226, 214), patches=(116, 76, 52)),
    "shire": Horse((146, 88, 54), (48, 40, 36), (78, 56, 44), blaze=True, feathers=(242, 236, 224)),
    "roan": Horse(
        (176, 148, 136), (104, 84, 76), (112, 90, 80), blaze=True, feathers=(236, 228, 216)
    ),
}

# The body from the rump to the breast, level by level: how far along, how high its middle lies,
# how far out it reaches and how high, for a light horse.
BODY = (
    (-0.86, 1.20, 0.05, 0.10),
    (-0.82, 1.19, 0.17, 0.22),
    (-0.66, 1.19, 0.265, 0.315),
    (-0.42, 1.17, 0.285, 0.325),
    (-0.10, 1.12, 0.285, 0.315),
    (0.20, 1.13, 0.275, 0.330),
    (0.44, 1.18, 0.245, 0.335),
    (0.62, 1.21, 0.185, 0.270),
    (0.72, 1.22, 0.09, 0.15),
)
# The neck from the breast to the poll: its middle, how far out and how deep along it.
NECK = (
    (0.42, 1.36, 0.165, 0.27),
    (0.62, 1.55, 0.125, 0.215),
    (0.80, 1.76, 0.098, 0.165),
    (0.93, 1.93, 0.085, 0.130),
)
# The head from the poll to the lips: its middle, how far out and how deep.
HEAD = (
    (0.93, 2.02, 0.07, 0.085),
    (1.02, 1.95, 0.092, 0.145),
    (1.14, 1.82, 0.080, 0.125),
    (1.27, 1.66, 0.060, 0.088),
    (1.36, 1.55, 0.062, 0.078),
    (1.40, 1.50, 0.045, 0.05),
)
# Which facets of the body of a piebald horse are dark, by the section they start from and their
# place round it: a big patch over its loins and one on each shoulder.
PATCHES = frozenset(
    (i, j)
    for rows, around in (
        ((1, 2), (1, 2, 3, 4, 5)),
        ((3,), (0, 1, 2, 3)),
        ((3, 4), (7, 8, 9)),
        ((5, 6), (4, 5, 6, 7)),
        ((6, 7), (10, 11, 0)),
    )
    for i in rows
    for j in around
)
# How the legs stand at a walk: how far each foot is moved along and lifted, the near fore, the
# off fore, the near hind and the off hind.
WALK = ((0.20, 0.0), (-0.17, 0.07), (-0.20, 0.06), (0.17, 0.0))
STAND = ((0.02, 0.0), (-0.02, 0.0), (-0.03, 0.0), (0.05, 0.0))


def _leg(
    s: Scene, top: Vec, foot: float, lift: float, kind: Horse, hind: bool, heavy: float
) -> None:
    """A leg from `top` down, its foot moved `foot` metres along and `lift` up."""
    u, v, z = top
    coat, low = Paint(kind.coat), Paint(kind.points)
    if hind:
        knee: Vec = (u - 0.10 + foot * 0.45, v, 0.58 + lift * 0.5)
        stifle: Vec = (u + 0.06 + foot * 0.15, v, 0.92)
        points = ((u, v * 0.92, z), stifle, knee)
        thick = (0.165 * heavy, 0.115 * heavy, 0.058 * heavy)
    else:
        knee = (u + 0.03 + foot * 0.55, v, 0.52 + lift * 0.9)
        points = ((u, v * 0.96, z), (u + 0.01 + foot * 0.2, v, 0.82), knee)
        thick = (0.125 * heavy, 0.085 * heavy, 0.055 * heavy)
    limb(s, points, thick, coat, 8)
    joint = 0.064 * heavy
    egg(s, knee, (joint, joint * 0.9, joint * 1.1), coat if hind else low, 8, 5)
    fetlock: Vec = (u + foot + (0.02 if not hind else -0.04), v, 0.15 + lift)
    limb(s, (knee, fetlock), (0.052 * heavy, 0.040 * heavy), low, 7)
    end: Vec = (fetlock[0] + 0.05, v, 0.055 + lift)
    if kind.feathers is not None:
        limb(
            s,
            ((fetlock[0], v, 0.30 + lift), (end[0] - 0.01, v, 0.06 + lift)),
            (0.055, 0.115),
            Paint(kind.feathers),
            8,
        )
    else:
        limb(s, (fetlock, end), (0.042 * heavy, 0.046 * heavy), low, 7)
    hoof = Paint(kind.hoof)
    s.lathe(
        [(lift, 0.075 * heavy), (lift + 0.085, 0.055 * heavy)], hoof, hoof, (end[0] + 0.01, v), 8
    )


def horse(
    s: Scene,
    name: str = "bay",
    walking: bool = False,
    heavy: bool = False,
    nod: float = 0.0,
) -> None:
    """A horse of one of HORSES, a `heavy` one broader and deeper, at a walk or standing, its head
    `nod` metres lower."""
    kind = HORSES[name]
    coat = Paint(kind.coat)
    broad = 1.16 if heavy else 1.0
    size = 1.06 if heavy else 1.0
    with s.placed(scale=size):
        body = [(u, z, wide * broad, high * (1.06 if heavy else 1.0)) for u, z, wide, high in BODY]

        def hide(i: int, j: int, normal: Vec) -> Paint:
            if kind.patches is not None and (i, j) in PATCHES:
                return Paint(kind.patches)
            return coat if normal[2] > -0.5 else coat.toned(0.9)

        loft(s, barrel(body), hide, (coat, coat))
        neck = [
            (u, z - nod * k / 3, wide * (1.12 if heavy else 1.0), high)
            for k, (u, z, wide, high) in enumerate(NECK)
        ]
        loft(s, barrel(neck, 42), hide if kind.patches is None else coat, (coat, coat))
        head = [(u, z - nod, wide, high) for u, z, wide, high in HEAD]
        muzzle = Paint(kind.points).toned(1.1)
        loft(s, barrel(head, -46), lambda i, _j, _n: muzzle if i >= 3 else coat, (coat, muzzle))
        if kind.blaze:
            with s.thin():
                panel(
                    s,
                    [(1.135, -0.03, 2.06 - nod), (1.135, 0.03, 2.06 - nod)]
                    + [(1.345, 0.022, 1.735 - nod), (1.345, -0.022, 1.735 - nod)],
                    Paint((240, 234, 224)),
                    (1, 0, 1),
                )
        for side in (-1.0, 1.0):
            s.face(
                [(0.90, side * 0.035, 2.08 - nod), (0.95, side * 0.085, 2.08 - nod)]
                + [(0.94, side * 0.065, 2.23 - nod)],
                coat.toned(0.9),
            )
        mane = Paint(kind.mane)
        crest = [(0.20, 1.50), (0.40, 1.68), (0.60, 1.86), (0.76, 2.02), (0.92, 2.12)]
        with s.thin():
            for k, ((a, b), (c, d)) in enumerate(itertools.pairwise(crest)):
                low0, low1 = nod * k / 4, nod * (k + 1) / 4
                for side in (-1.0, 1.0):
                    crown = [(a, side * 0.015, b - low0 + 0.02), (c, side * 0.015, d - low1 + 0.02)]
                    ends = [
                        (c + 0.07, side * 0.12, d - low1 - 0.20),
                        (a + 0.09, side * 0.15, b - low0 - 0.19),
                    ]
                    panel(s, [crown[0], crown[1], ends[0]], mane, (-0.3, side, 0.5))
                    panel(s, [crown[0], ends[0], ends[1]], mane, (-0.3, side, 0.5))
            s.bar((0.92, 0.0, 2.12 - nod), (1.06, 0.0, 2.02 - nod), 0.06, mane, 0.05)
        limb(
            s,
            ((-0.83, 0.0, 1.40), (-0.95, 0.0, 1.30), (-0.99, 0.0, 1.02), (-0.95, 0.0, 0.62)),
            (0.045, 0.075, 0.085, 0.03),
            mane,
            7,
        )
        step = WALK if walking else STAND
        wide = 0.155 * broad
        for (foot, lift), top, hind in zip(
            step,
            ((0.48, -wide, 1.10), (0.48, wide, 1.10), (-0.60, -wide, 1.14), (-0.60, wide, 1.14)),
            (False, False, True, True),
            strict=True,
        ):
            _leg(s, top, foot, lift, kind, hind, 1.14 if heavy else 1.0)


def harness(
    s: Scene,
    leather: RGB = (40, 32, 30),
    collar: RGB = (70, 44, 34),
    heavy: bool = False,
    nod: float = 0.0,
    brass: bool = True,
) -> None:
    """The harness of a horse drawing something: collar, pad and girth, breeching and bridle."""
    strap = Paint(leather)
    size = 1.06 if heavy else 1.0
    broad = 1.16 if heavy else 1.0
    metal = Paint((214, 178, 96))
    with s.placed(scale=size), s.thin():
        rings = []
        for u, z, wide, high in (
            (0.46, 1.36, 0.215 * broad, 0.335),
            (0.57, 1.38, 0.205 * broad, 0.325),
        ):
            rings.append(barrel([(u, z, wide, high)], 24)[0])
        loft(s, rings, Paint(collar), (Paint(collar), Paint(collar)))
        for side in (-1.0, 1.0):
            s.bar(
                (0.53, side * 0.17 * broad, 1.12),
                (0.40, side * 0.11, 1.70),
                0.035,
                metal if brass else strap,
            )
        pad = barrel([(0.10, 1.13, 0.30 * broad, 0.345), (0.20, 1.13, 0.295 * broad, 0.35)])
        loft(s, pad, strap)
        breech = barrel([(-0.72, 1.18, 0.255 * broad, 0.30), (-0.66, 1.18, 0.285 * broad, 0.335)])
        loft(s, breech, strap)
        s.bar((-0.80, 0.0, 1.47), (0.15, 0.0, 1.49), 0.035, strap)
        for side in (-1.0, 1.0):
            s.bar(
                (-0.70, side * 0.29 * broad, 1.06), (0.50, side * 0.235 * broad, 1.16), 0.045, strap
            )
            s.bar((0.98, side * 0.09, 2.06 - nod), (1.30, side * 0.066, 1.60 - nod), 0.022, strap)
            s.bar(
                (1.04, side * 0.095, 1.84 - nod),
                (1.14, side * 0.085, 1.94 - nod),
                0.075,
                strap,
                0.05,
            )
        band = barrel([(1.215, 1.735 - nod, 0.078, 0.112), (1.245, 1.70 - nod, 0.074, 0.106)], -46)
        loft(s, band, strap)
        if brass:
            egg(s, (0.15, 0.0, 1.52), (0.03, 0.03, 0.05), metal, 6, 4)
