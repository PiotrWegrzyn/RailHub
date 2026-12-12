"""The small animals on the roads of villages and towns as lit models in metres
(railroads.ui.pixel.art.street_parts): dogs out with their people, geese, sheep and cows on their
way to the meadow.

Each stands on its own middle facing along u, v running to its right, at its true size."""

from dataclasses import dataclass

from railroads.ui.pixel.art.lit_scene import Paint, Scene, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import barrel, egg, limb, loft


@dataclass(frozen=True)
class Dog:
    """A dog's coat, with a second colour on its back and ears if it has one, how high it stands
    at the shoulder, how long its body is and how deep."""

    coat: RGB
    high: float
    long: float
    deep: float
    back: RGB | None = None
    pricked: bool = False


DOGS: dict[str, Dog] = {
    "terrier": Dog((240, 234, 220), 0.40, 0.44, 0.105, (156, 96, 56), True),
    "hound": Dog((202, 146, 88), 0.62, 0.66, 0.135),
    "dachshund": Dog((122, 72, 46), 0.30, 0.60, 0.095, (70, 46, 36)),
    "collie": Dog((240, 236, 226), 0.56, 0.62, 0.135, (64, 54, 50), True),
    "retriever": Dog((226, 190, 126), 0.60, 0.66, 0.145),
    "poodle": Dog((236, 232, 226), 0.46, 0.46, 0.115),
}


def dog(s: Scene, name: str, trotting: bool = True) -> None:
    """One of DOGS out for a walk."""
    kind = DOGS[name]
    coat, back = Paint(kind.coat), Paint(kind.back or kind.coat)
    half, deep, high = kind.long / 2, kind.deep, kind.high
    middle = high - deep
    with s.thin():
        body = barrel(
            (
                (-half, middle + 0.01, deep * 0.45, deep * 0.55),
                (-half * 0.8, middle, deep * 0.85, deep * 0.95),
                (0.0, middle + 0.01, deep * 0.84, deep * 0.88),
                (half * 0.62, middle, deep * 0.98, deep * 1.15),
                (half, middle + deep * 0.3, deep * 0.6, deep * 0.75),
            ),
            sides=10,
        )
        loft(s, body, lambda _i, _j, way: back if way[2] > 0.35 else coat, (coat, coat))
        step = high * (0.26 if trotting else 0.0)
        for u, v, way in (
            (half * 0.68, -0.6, 1.0),
            (half * 0.68, 0.6, -1.0),
            (-half * 0.72, -0.6, -1.0),
            (-half * 0.72, 0.6, 1.0),
        ):
            hip: Vec = (u, v * deep, middle)
            foot: Vec = (u + step * way, v * deep, 0.02)
            knee: Vec = (u + step * way * 0.3 - 0.02, v * deep, middle * 0.5)
            limb(s, (hip, knee, foot), (deep * 0.42, deep * 0.26, deep * 0.22), coat, 6, ends=True)
        crest: Vec = (half + deep * 0.75, 0.0, high + deep * 0.95)
        neck = ((half * 0.72, 0.0, middle + deep * 0.5), crest)
        limb(s, neck, (deep * 0.72, deep * 0.52), back if kind.pricked else coat, 8)
        egg(s, crest, (deep * 0.82, deep * 0.62, deep * 0.62), back, 8, 5)
        nose: Vec = (crest[0] + deep * 1.5, 0.0, crest[2] - deep * 0.28)
        limb(s, (crest, nose), (deep * 0.46, deep * 0.26), coat, 7, ends=True)
        egg(s, nose, (deep * 0.14, deep * 0.14, deep * 0.14), Paint((36, 32, 32)), 6, 4)
        for side in (-1.0, 1.0):
            ear: Vec = (crest[0] - deep * 0.2, side * deep * 0.5, crest[2] + deep * 0.3)
            rise = deep * (0.75 if kind.pricked else -0.85)
            tip: Vec = (ear[0], side * deep * 0.72, ear[2] + rise)
            limb(s, (ear, tip), (deep * 0.28, deep * 0.12), back.toned(0.82), 6, ends=True)
        tail = ((-half, 0.0, middle + deep * 0.6), (-half - deep * 1.6, 0.0, high + deep * 0.7))
        limb(s, tail, (deep * 0.24, deep * 0.12), back, 6, ends=True)


def leash(s: Scene, hand: Vec, collar: Vec, colour: RGB = (124, 44, 40)) -> None:
    """The lead from someone's hand to a dog's collar."""
    with s.thin():
        limb(s, (hand, collar), (0.012, 0.012), Paint(colour), 4)


def goose(s: Scene, turn: float, pecking: bool = False) -> None:
    """A white goose, its neck up or down at the grass."""
    white, bill = Paint((244, 242, 234)), Paint((232, 140, 48))
    with s.placed(turn=turn), s.thin():
        egg(s, (0.0, 0.0, 0.30), (0.25, 0.135, 0.135), white, 9, 6)
        egg(s, (-0.25, 0.0, 0.34), (0.09, 0.06, 0.04), white.toned(0.95), 7, 4)
        for side in (-0.06, 0.06):
            s.bar((0.0, side, 0.20), (0.02, side, 0.0), 0.028, bill)
            s.box((-0.02, 0.10), (side - 0.035, side + 0.035), (0.0, 0.02), bill)
        neck = ((0.20, 0.0, 0.36), (0.30, 0.0, 0.46), (0.29, 0.0, 0.62), (0.33, 0.0, 0.70))
        head: Vec = (0.36, 0.0, 0.71)
        tip: Vec = (0.48, 0.0, 0.69)
        if pecking:
            neck = ((0.20, 0.0, 0.34), (0.34, 0.0, 0.36), (0.44, 0.0, 0.24), (0.47, 0.0, 0.14))
            head, tip = (0.48, 0.0, 0.12), (0.53, 0.0, 0.02)
        limb(s, neck, (0.07, 0.05, 0.04, 0.04), white, 7)
        egg(s, head, (0.06, 0.042, 0.042), white, 7, 5)
        s.bar(head, tip, 0.032, bill)


def sheep(s: Scene, turn: float, dark: bool = False, grazing: bool = False) -> None:
    """A sheep in its fleece, white or black."""
    wool = Paint((86, 76, 70) if dark else (236, 230, 212))
    face = Paint((58, 50, 48) if dark else (74, 64, 60))
    with s.placed(turn=turn), s.thin():
        body = barrel(
            (
                (-0.48, 0.66, 0.10, 0.12),
                (-0.42, 0.64, 0.24, 0.25),
                (-0.10, 0.62, 0.285, 0.285),
                (0.24, 0.64, 0.265, 0.275),
                (0.42, 0.70, 0.17, 0.19),
            ),
            sides=9,
        )
        loft(s, body, lambda i, j, _n: wool.toned(0.93 + 0.05 * ((i * 5 + j * 3) % 4)), (wool,) * 2)
        for u in (-0.30, 0.28):
            for side in (-0.15, 0.15):
                limb(s, ((u, side, 0.46), (u + 0.02, side, 0.0)), (0.045, 0.034), face, 6)
        poll: Vec = (0.56, 0.0, 0.46) if grazing else (0.56, 0.0, 0.88)
        muzzle: Vec = (0.72, 0.0, 0.22) if grazing else (0.74, 0.0, 0.76)
        limb(s, ((0.34, 0.0, 0.72), poll), (0.16, 0.11), wool, 8)
        limb(s, (poll, muzzle), (0.095, 0.055), face, 8, ends=True)
        egg(s, (poll[0] - 0.02, 0.0, poll[2] + 0.07), (0.09, 0.09, 0.06), wool, 8, 4)
        for side in (-1.0, 1.0):
            ear: Vec = (poll[0], side * 0.20, poll[2] + 0.0)
            limb(s, ((poll[0], side * 0.07, poll[2] + 0.03), ear), (0.035, 0.015), face, 5)


@dataclass(frozen=True)
class Cow:
    coat: RGB
    patches: RGB | None
    horns: bool = True


COWS: tuple[Cow, ...] = (
    Cow((176, 92, 56), (240, 232, 216)),
    Cow((62, 56, 56), (240, 236, 226)),
    Cow((206, 160, 106), None),
)
# Which facets of a cow's body show its second colour, by the section they start from and their
# place round it.
PATCHED = frozenset(
    {(1, 0), (1, 1), (2, 1), (2, 2), (4, 4), (4, 5), (5, 4), (3, 8), (4, 9), (2, 6)}
)


def cow(s: Scene, look: int = 0, walking: bool = True) -> None:
    """A cow on her way to the meadow or back."""
    kind = COWS[look % len(COWS)]
    coat, second = Paint(kind.coat), Paint(kind.patches or kind.coat)
    body = barrel(
        (
            (-0.92, 1.10, 0.06, 0.12),
            (-0.86, 1.06, 0.22, 0.27),
            (-0.60, 1.02, 0.31, 0.35),
            (-0.10, 0.98, 0.35, 0.385),
            (0.36, 0.99, 0.31, 0.365),
            (0.66, 1.04, 0.23, 0.30),
            (0.80, 1.10, 0.13, 0.18),
        )
    )

    def hide(i: int, j: int, _normal: Vec) -> Paint:
        return second if (i, j) in PATCHED else coat

    loft(s, body, hide, (coat, coat))
    stride = 0.15 if walking else 0.0
    pale = second if kind.patches else coat.toned(1.12)
    for u, side, step in ((0.50, -1, 1.0), (0.50, 1, -1.0), (-0.66, -1, -1.0), (-0.66, 1, 1.0)):
        hip: Vec = (u, side * 0.17, 0.86)
        knee: Vec = (u + step * stride * 0.5 + (0.03 if u > 0 else -0.06), side * 0.17, 0.44)
        foot: Vec = (u + step * stride, side * 0.17, 0.05)
        limb(s, (hip, knee, foot), (0.135, 0.07, 0.055), coat, 8, ends=True)
        s.lathe([(0.0, 0.075), (0.09, 0.06)], Paint((66, 56, 50)), None, (foot[0], foot[1]), 7)
    egg(s, (-0.46, 0.0, 0.66), (0.20, 0.15, 0.12), Paint((232, 178, 160)), 8, 5)
    neck = barrel(((0.62, 1.16, 0.15, 0.25), (0.92, 1.30, 0.115, 0.185)), 30)
    loft(s, neck, coat, (coat, coat))
    head = barrel(
        (
            (0.92, 1.44, 0.10, 0.11),
            (1.02, 1.38, 0.115, 0.135),
            (1.20, 1.22, 0.085, 0.10),
            (1.32, 1.11, 0.082, 0.085),
            (1.36, 1.07, 0.06, 0.06),
        ),
        -46,
    )
    nose = Paint((222, 172, 156))
    loft(s, head, lambda i, _j, _n: nose if i >= 3 else pale if i == 1 else coat, (coat, nose))
    with s.thin():
        for side in (-1.0, 1.0):
            ear = ((0.93, side * 0.09, 1.44), (0.90, side * 0.27, 1.42))
            limb(s, ear, (0.05, 0.025), coat, 6, ends=True)
            if kind.horns:
                horn = (
                    (0.95, side * 0.07, 1.52),
                    (0.99, side * 0.19, 1.60),
                    (1.06, side * 0.21, 1.71),
                )
                limb(s, horn, (0.034, 0.026, 0.01), Paint((232, 222, 198)), 6, ends=True)
        tail = ((-0.92, 0.0, 1.22), (-1.00, 0.0, 1.10), (-1.00, 0.0, 0.52))
        limb(s, tail, (0.035, 0.028, 0.045), coat, 6, ends=True)


def hen(s: Scene, colour: RGB, pecking: bool, cock: bool = False) -> None:
    """A hen scratching about, or the cock, with his tail."""
    feathers, comb = Paint(colour), Paint((206, 46, 40))
    with s.thin():
        egg(s, (0.0, 0.0, 0.22), (0.17, 0.11, 0.12), feathers, 8, 5)
        limb(s, ((-0.10, 0.0, 0.26), (-0.22, 0.0, 0.36)), (0.07, 0.03), feathers.toned(0.9), 6)
        if cock:
            dark = Paint((52, 78, 70))
            for side in (-0.03, 0.0, 0.03):
                plume = ((-0.14, side, 0.28), (-0.28, side * 2, 0.46), (-0.38, side * 3, 0.34))
                limb(s, plume, (0.04, 0.035, 0.015), dark, 5)
        head: Vec = (0.24, 0.0, 0.07) if pecking else (0.19, 0.0, 0.42)
        limb(s, ((0.09, 0.0, 0.26), head), (0.07, 0.045), feathers, 6)
        egg(s, head, (0.055, 0.045, 0.05), feathers, 6, 4)
        egg(s, (head[0] + 0.01, 0.0, head[2] + 0.06), (0.045, 0.015, 0.03), comb, 6, 4)
        beak = (0.0, -0.06) if pecking else (0.08, -0.01)
        s.bar(head, (head[0] + beak[0], 0.0, head[2] + beak[1]), 0.022, Paint((232, 172, 62)))
        for side in (-0.045, 0.045):
            s.bar((0.0, side, 0.13), (0.02, side, 0.0), 0.02, Paint((226, 166, 66)))
