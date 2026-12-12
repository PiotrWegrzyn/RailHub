"""What people ride on two wheels along the streets, as lit models in metres
(railroads.ui.pixel.art.street_parts) after real ones: the high wheeler of the 1870s, the bicycles
that came after it, motorcycles with a sidecar, scooters and the electric ones of today.

Each stands on its own middle facing along u, v running to its right, at its true size."""

import itertools
import math
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace

from railroads.ui.pixel.art.figures import (
    DENIM,
    SKINS,
    STRAW,
    WICKER,
    Man,
    Woman,
    child,
    from_the_hips,
    from_the_waist,
    man,
    woman,
)
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import egg, limb, loft, oval, panel, sheen, tyred

RUBBER = Paint((48, 46, 48))
STEEL = Paint((190, 192, 194))
DARK = Paint((44, 44, 48))
# How someone on a bicycle holds its bars.
AT_THE_BARS: Vec = (0.46, 0.0, -0.30)


def _wheel(
    s: Scene, u: float, radius: float, v: float = 0.0, tyre: float = 0.026, spokes: int = 9
) -> None:
    """A wire wheel along u standing on the ground at (u, v)."""
    turns = [2 * math.pi * n / 18 for n in range(19)]
    for far, paint, thick in ((radius, RUBBER, tyre), (radius - 0.03, STEEL, 0.012)):
        points = [(u + far * math.cos(a), v, radius + far * math.sin(a)) for a in turns]
        limb(s, points, [thick] * 19, paint, 5)
    for n in range(spokes):
        a = 2 * math.pi * n / spokes
        rim = (u + radius * 0.92 * math.cos(a), v, radius + radius * 0.92 * math.sin(a))
        s.bar((u, v, radius), rim, 0.009, STEEL)


def _guard(s: Scene, u: float, radius: float, span: Flat, paint: Paint) -> None:
    """A mudguard over a wheel, from one angle round it to another."""
    turns = [math.radians(span[0] + (span[1] - span[0]) * k / 7) for k in range(8)]
    far = radius + 0.045
    points = [(u + far * math.cos(a), 0.0, radius + far * math.sin(a)) for a in turns]
    limb(s, points, [0.028] * 8, paint, 5)


SEAT, CRANK, HEAD = (-0.24, 0.0, 0.86), (-0.06, 0.0, 0.30), (0.36, 0.0, 0.84)


def _bicycle(
    s: Scene,
    frame: Paint,
    open_frame: bool = False,
    guards: bool = True,
    dropped: bool = False,
) -> None:
    """A bicycle: its frame a diamond or, for skirts, `open_frame`, with mudguards or without and
    bars flat or `dropped`."""
    hub, fork = (-0.53, 0.0, 0.34), (0.53, 0.0, 0.34)
    for u in (-0.53, 0.53):
        _wheel(s, u, 0.34)
    tubes = [(CRANK, SEAT), (CRANK, hub), (SEAT, hub), (HEAD, fork), (CRANK, HEAD)]
    if open_frame:
        tubes.append(((-0.15, 0.0, 0.56), (0.39, 0.0, 0.74)))
    else:
        tubes.append((SEAT, HEAD))
    for a, b in tubes:
        s.bar(a, b, 0.036, frame)
    grip = 1.02 if dropped else 1.06
    s.bar(HEAD, (0.32, 0.0, grip), 0.03, STEEL)
    s.bar((0.28, -0.27, grip), (0.28, 0.27, grip), 0.03, STEEL)
    if dropped:
        for side in (-0.24, 0.24):
            limb(
                s,
                ((0.28, side, grip), (0.44, side, grip - 0.04), (0.38, side, grip - 0.14)),
                (0.018,) * 3,
                DARK,
                5,
            )
    s.box((-0.36, -0.14), (-0.07, 0.07), (0.92, 0.98), Paint((70, 46, 36)))
    if guards:
        _guard(s, -0.53, 0.34, (10, 178), frame)
        _guard(s, 0.53, 0.34, (10, 150), frame)
    s.lathe([(0.27, 0.10), (0.30, 0.10)], STEEL, STEEL, (-0.06, 0.0), 8)


def _pedalling(s: Scene, cloth: RGB, shoes: RGB, below: RGB | None = None) -> None:
    """The legs of someone on a bicycle, one down and one up."""
    for side, (u, z) in ((0.10, (0.06, 0.15)), (-0.10, (-0.16, 0.46))):
        knee: Vec = ((u + 0.24) / 2 + 0.08, side, (z + 0.96) / 2 + 0.16)
        hip, ankle = (-0.22, side, 0.98), (u - 0.02, side * 1.1, z + 0.06)
        if below is None:
            limb(s, (hip, knee, ankle), (0.10, 0.075, 0.055), Paint(cloth), 7, ends=True)
        else:
            limb(s, (hip, knee), (0.10, 0.078), Paint(cloth), 7, ends=True)
            limb(s, (knee, ankle), (0.056, 0.042), Paint(below), 7, ends=True)
        egg(s, (u + 0.04, side * 1.1, z + 0.02), (0.12, 0.045, 0.045), Paint(shoes), 7, 4)


@contextmanager
def _in_the_saddle(s: Scene, lean: float) -> Iterator[None]:
    """Whoever is built within from the hips up sits in the saddle of a bicycle, bent forward
    `lean` degrees at the hips."""
    with s.placed(-0.24, 0.0, 0.98, lean=-lean), s.placed(z=-0.92):
        yield


def _rider(s: Scene, look: Man, lean: float = 12.0, hold: Vec = AT_THE_BARS) -> None:
    """A man on a bicycle, his hands at its bars."""
    _pedalling(
        s, look.trousers, look.shoes, (look.socks or SKINS[look.skin]) if look.shorts else None
    )
    with _in_the_saddle(s, lean):
        from_the_hips(s, replace(look, right=hold, left=hold, skirts=0.0))


def _lady_rider(s: Scene, look: Woman, long: bool) -> None:
    """A woman on a bicycle in a skirt, down to her ankles if it is `long`."""
    cloth = Paint(look.dress)
    if look.cut == "slacks":
        _pedalling(s, look.dress, look.shoes)
    else:
        bare = look.stockings or ((62, 58, 64) if long else SKINS[look.skin])
        _pedalling(s, bare, look.shoes, bare)
        folds = [(0.74, 0.22, 0.22, 0.235), (0.94, 0.14, 0.31, 0.245)]
        if long:
            folds = [(0.30, 0.02, 0.23, 0.20), (0.68, 0.08, 0.31, 0.23), (0.94, 0.04, 0.30, 0.22)]
        back = -0.20 if long else 0.0
        waist = [(1.05, back + 0.02, 0.19, 0.21), (1.12, back, 0.11, 0.135)]
        with s.placed(-0.04 if long else -0.24):
            oval(s, [*folds, *waist], cloth, 12, (cloth.toned(0.6), None))
    with _in_the_saddle(s, 8.0 if long else 12.0):
        from_the_waist(s, replace(look, right=AT_THE_BARS, left=AT_THE_BARS))


def _basket_on(s: Scene, u: float = 0.50) -> None:
    oval(s, [(0.92, u, 0.10, 0.14), (1.12, u, 0.14, 0.18)], WICKER, 8, (None, WICKER))


def high_wheeler(s: Scene, look: int = 0) -> None:
    """A gentleman of the 1870s and 80s up on his high wheeler, a small wheel trailing behind the
    tall one he drives."""
    k = look % 2
    paint = Paint(((50, 58, 92), (128, 44, 42))[k])
    front, rear = 0.66, 0.22
    with s.thin(), s.placed(-0.05):
        _wheel(s, 0.22, front, tyre=0.024, spokes=18)
        _wheel(s, -0.70, rear, tyre=0.022, spokes=8)
        turns = [math.radians(d) for d in (82, 105, 128, 151, 172, 192)]
        back = [(0.22 + 0.74 * math.cos(a), 0.0, front + 0.74 * math.sin(a)) for a in turns]
        limb(s, [*back, (-0.70, 0.0, rear)], [0.034, 0.033, 0.03, 0.028, 0.025, 0.022, 0.02], paint)
        s.bar((0.25, 0.0, front), (0.30, 0.0, 1.46), 0.036, paint)
        s.bar((0.26, -0.30, 1.48), (0.26, 0.30, 1.48), 0.028, STEEL)
        s.box((-0.12, 0.10), (-0.07, 0.07), (1.47, 1.53), Paint((90, 58, 42)))
        cloth = Paint(((150, 138, 116), (98, 92, 88))[k])
        for side, rise in ((0.10, 0.15), (-0.10, -0.15)):
            pedal: Vec = (0.22 + (0.02 if rise < 0 else 0.06), side * 1.2, front + rise)
            knee: Vec = (0.34, side, (pedal[2] + 1.56) / 2 + 0.06)
            limb(s, ((0.0, side, 1.55), knee), (0.10, 0.075), cloth, 7, ends=True)
            stocking = Paint(((232, 226, 210), (70, 72, 84))[k])
            limb(s, (knee, (pedal[0], pedal[1], pedal[2] + 0.07)), (0.055, 0.042), stocking, 7)
            shoe: Vec = (pedal[0] + 0.05, pedal[1], pedal[2] + 0.03)
            egg(s, shoe, (0.11, 0.045, 0.045), Paint((52, 40, 36)), 7, 4)
        with s.placed(0.0, 0.0, 0.63, lean=-6):
            from_the_hips(
                s,
                Man(
                    ((146, 96, 62), (74, 96, 84))[k],
                    cloth.colour,
                    ("cap", "bowler")[k],
                    ((150, 112, 78), (62, 60, 64))[k],
                    waistcoat=((226, 214, 186), (190, 172, 120))[k],
                    hair=("brown", "black")[k],
                    beard=k == 1,
                    right=(0.34, 0.05, -0.36),
                    left=(0.34, 0.05, -0.36),
                ),
            )


BICYCLES: tuple[tuple[RGB, Man | Woman], ...] = (
    (
        (44, 62, 52),
        Man((88, 116, 160), (92, 88, 84), "cap", (84, 80, 78)),
    ),
    (
        (150, 46, 42),
        Woman(
            (86, 140, 156), "flared", hat="scarf", hat_colour=(232, 196, 92), bodice=(236, 230, 216)
        ),
    ),
    (
        (54, 72, 112),
        Man((164, 120, 78), (126, 110, 86), "cap", (112, 96, 66)),
    ),
)


def cyclist(s: Scene, look: int = 0) -> None:
    """Someone on a roadster bicycle, a basket before the handlebars."""
    frame, who = BICYCLES[look % len(BICYCLES)]
    with s.thin():
        _bicycle(s, Paint(frame), isinstance(who, Woman))
        _basket_on(s)
        if isinstance(who, Man):
            _rider(s, who)
        else:
            _lady_rider(s, who, False)


SAFETIES: tuple[tuple[RGB, Man | Woman], ...] = (
    (
        (46, 44, 48),
        Woman(
            (60, 76, 112),
            "bell",
            hat="boater",
            ribbon=(172, 44, 46),
            bodice=(240, 236, 226),
            puffed=0.055,
            hair="fair",
        ),
    ),
    (
        (46, 44, 48),
        Man(
            (170, 130, 86),
            (150, 118, 82),
            "cap",
            (170, 134, 92),
            shorts=True,
            socks=(96, 104, 92),
            beard=True,
            hair="red",
        ),
    ),
    (
        (122, 40, 42),
        Man(
            (226, 220, 204),
            (216, 208, 188),
            "boater",
            STRAW,
            scarf=(52, 70, 118),
            hair="black",
        ),
    ),
)


def safety(s: Scene, look: int = 0) -> None:
    """Someone out on one of the first bicycles with two wheels alike, a lady in a boater or a
    sportsman in knickerbockers."""
    frame, who = SAFETIES[look % len(SAFETIES)]
    with s.thin():
        _bicycle(s, Paint(frame), isinstance(who, Woman))
        if isinstance(who, Man):
            _rider(s, who, 8.0)
        else:
            _lady_rider(s, who, True)


def errand_boy(s: Scene, look: int = 0) -> None:
    """A shop's boy on the carrier bicycle, its crate before him full of the orders."""
    k = look % 2
    with s.thin():
        _bicycle(s, Paint(((58, 92, 70), (148, 50, 42))[k]))
        crate = Paint(((188, 148, 94), (206, 168, 112))[k])
        s.box((0.36, 0.86), (-0.24, 0.24), (0.86, 1.12), crate)
        s.bar((0.53, 0.0, 0.34), (0.60, 0.0, 0.86), 0.03, STEEL)
        goods: tuple[tuple[RGB, ...], ...] = (
            ((214, 160, 92), (226, 176, 104), (208, 150, 84), (222, 172, 100)),
            ((188, 46, 38), (112, 150, 66), (226, 196, 70), (222, 134, 44)),
        )
        for n, colour in enumerate(goods[k]):
            egg(
                s,
                (0.50 + 0.22 * (n % 2), -0.11 + 0.22 * (n // 2), 1.14),
                (0.14, 0.09, 0.08),
                Paint(colour),
                8,
                4,
            )
        _rider(
            s,
            Man(
                ((116, 84, 62), (86, 100, 128))[k],
                ((92, 84, 78), (76, 74, 78))[k],
                "cap",
                ((90, 84, 78), (120, 98, 70))[k],
                apron=(232, 226, 210),
                sleeves=(226, 218, 202),
                hair=("fair", "brown")[k],
            ),
        )


def bmx(s: Scene, look: int = 0) -> None:
    """A boy of the 1980s on his small cross bicycle."""
    k = look % 2

    def build(inner: Scene) -> None:
        with inner.thin():
            _bicycle(inner, Paint(((226, 186, 50), (212, 54, 48))[k]), guards=False)
            for u in (-0.53, 0.53):
                _guard(inner, u, 0.30, (0, 350), RUBBER)
            _rider(
                inner,
                Man(
                    ((206, 58, 52), (72, 126, 190))[k],
                    DENIM if k else (96, 100, 112),
                    "ball" if k else "",
                    (236, 232, 222),
                    sleeves=(240, 236, 226),
                    hair=("fair", "brown")[k],
                    shoes=(236, 234, 228),
                    skin=(0, 1)[k],
                ),
            )

    child(s, build, 0.82)


def racer(s: Scene, look: int = 0) -> None:
    """Someone in a helmet bent low over a racing bicycle."""
    k = look % 2
    with s.thin():
        _bicycle(s, Paint(((40, 42, 48), (222, 224, 226))[k]), guards=False, dropped=True)
        if k == 0:
            _rider(
                s,
                Man(
                    (232, 108, 46),
                    (44, 44, 52),
                    "cycle",
                    (240, 238, 232),
                    shorts=True,
                    short_sleeves=True,
                    shoes=(236, 234, 230),
                ),
                36.0,
                (0.53, 0.0, -0.10),
            )
        else:
            _lady_rider(
                s,
                Woman(
                    (58, 62, 76),
                    "slacks",
                    hat="cycle",
                    hat_colour=(86, 190, 196),
                    bodice=(86, 190, 196),
                    locks="tail",
                    hair="fair",
                    shoes=(236, 234, 230),
                ),
                False,
            )


def courier(s: Scene, look: int = 0) -> None:
    """Someone bringing a hot dinner on a bicycle, the box as big as their back."""
    k = look % 2
    box = Paint(((62, 190, 178), (240, 150, 46))[k])
    with s.thin():
        _bicycle(s, Paint((56, 58, 64)), guards=False)
        _rider(
            s,
            Man(
                ((54, 60, 70), (70, 74, 84))[k],
                (58, 60, 70),
                "cycle",
                ((240, 240, 236), (52, 54, 60))[k],
                skin=(2, 1)[k],
                hair="black",
                shoes=(230, 230, 226),
            ),
            14.0,
        )
        with _in_the_saddle(s, 14.0):
            s.box((-0.62, -0.15), (-0.23, 0.23), (1.02, 1.52), box, box.toned(1.1))
            s.box((-0.625, -0.145), (-0.235, 0.235), (1.40, 1.43), box.toned(0.7))


def cargo_bike(s: Scene, look: int = 0) -> None:
    """A parent off to school on a cargo bicycle, two children in the box before them."""
    k = look % 2
    frame = Paint(((60, 106, 112), (212, 92, 60))[k])
    with s.thin(), s.placed(-0.42):
        _wheel(s, -0.53, 0.32)
        _wheel(s, 1.34, 0.25)
        for a, b in (
            (CRANK, SEAT),
            (CRANK, (-0.53, 0.0, 0.32)),
            (SEAT, (-0.53, 0.0, 0.32)),
            (CRANK, HEAD),
            ((-0.06, 0.0, 0.28), (1.02, 0.0, 0.30)),
            (HEAD, (0.42, 0.0, 0.30)),
            ((1.16, 0.0, 0.62), (1.34, 0.0, 0.25)),
        ):
            s.bar(a, b, 0.045, frame)
        s.bar((0.28, -0.29, 1.06), (0.28, 0.29, 1.06), 0.03, DARK)
        s.bar(HEAD, (0.30, 0.0, 1.06), 0.03, DARK)
        s.box((-0.36, -0.14), (-0.07, 0.07), (0.92, 0.98), DARK)
        wood = Paint(((206, 170, 116), (70, 76, 84))[k])
        tub = []
        for u, low, high, half in ((0.44, 0.34, 0.84, 0.27), (1.08, 0.34, 0.74, 0.24)):
            tub.append(
                [(u, half, high), (u, half * 0.9, low), (u, -half * 0.9, low), (u, -half, high)]
            )
        loft(s, tub, wood, closed=False)
        panel(s, tub[0], wood, (-1, 0, 0))
        panel(s, tub[1], wood, (1, 0, 0))
        kids: tuple[tuple[RGB, RGB], ...] = (
            ((236, 190, 70), (218, 74, 66)),
            ((104, 168, 206), (246, 214, 90)),
        )
        for n, (u, (top, helmet)) in enumerate(zip((0.62, 0.90), kids, strict=True)):
            with s.placed(u, 0.0, 0.36 - 0.86 * 0.60 - 0.1 * n, scale=0.62):
                from_the_hips(
                    s,
                    Man(
                        top,
                        DENIM,
                        "cycle",
                        helmet,
                        hair="fair",
                        right=(0.2, 0.0, -0.4),
                        left=(0.2, 0.0, -0.4),
                    ),
                )
        _lady_rider(
            s,
            Woman(
                (70, 84, 116),
                "slacks",
                hat="cycle",
                hat_colour=(238, 236, 230),
                bodice=((196, 92, 84), (110, 150, 120))[k],
                locks="tail",
                hair=("brown", "red")[k],
                shoes=(236, 234, 228),
            ),
            False,
        )


def sidecar(s: Scene, look: int = 0) -> None:
    """A motorcycle of the 1920s to 50s with someone in the sidecar, goggles and all."""
    k = look % 2
    paint: RGB = ((64, 96, 72), (136, 44, 44))[k]
    coat = sheen(s, paint, 0.6)
    with s.placed(0.0, -0.36):
        with s.thin():
            for u in (-0.68, 0.70):
                _wheel(s, u, 0.33, tyre=0.05, spokes=12)
                _guard(s, u, 0.35, (12, 172), Paint(paint))
            for a, b in (
                ((-0.68, 0.0, 0.33), (-0.28, 0.0, 0.66)),
                ((-0.28, 0.0, 0.66), (0.40, 0.0, 0.86)),
                ((0.36, 0.0, 0.40), (0.42, 0.0, 0.88)),
                ((-0.30, 0.0, 0.36), (0.36, 0.0, 0.36)),
            ):
                s.bar(a, b, 0.05, DARK)
            for side in (-0.07, 0.07):
                s.bar((0.70, side, 0.33), (0.44, side, 0.96), 0.035, STEEL)
            s.bar((0.36, -0.32, 1.00), (0.36, 0.32, 1.00), 0.035, STEEL)
            limb(
                s,
                ((0.10, -0.10, 0.40), (-0.30, -0.13, 0.30), (-0.95, -0.13, 0.30)),
                (0.03, 0.035, 0.045),
                STEEL,
                6,
                ends=True,
            )
        s.box((-0.16, 0.22), (-0.11, 0.11), (0.26, 0.48), Paint((150, 152, 156)))
        s.lathe([(0.46, 0.10), (0.68, 0.085)], Paint((120, 122, 126)), None, (0.10, 0.0), 8)
        egg(s, (0.14, 0.0, 0.84), (0.31, 0.12, 0.11), coat, 10, 6)
        egg(s, (0.56, 0.0, 0.92), (0.10, 0.09, 0.09), STEEL, 9, 5)
        egg(s, (0.61, 0.0, 0.92), (0.06, 0.07, 0.07), Paint((248, 240, 208)), 9, 5)
        s.box((-0.46, -0.16), (-0.12, 0.12), (0.78, 0.86), Paint((74, 48, 38)))
        with s.placed(-0.30, 0.0, 0.86):
            man(
                s,
                Man(
                    ((110, 84, 62), (84, 88, 96))[k],
                    (96, 88, 76),
                    "dome",
                    ((92, 60, 42), (60, 58, 60))[k],
                    skirts=0.3,
                    scarf=((226, 216, 190), (196, 62, 50))[k],
                    right=(0.50, 0.02, -0.28),
                    left=(0.50, 0.02, -0.28),
                    seated=True,
                ),
            )
        with s.placed(0.02, 0.78):
            with s.thin():
                _wheel(s, -0.10, 0.31, 0.42, 0.05, 12)
                s.bar((-0.10, 0.42, 0.31), (-0.10, -0.70, 0.36), 0.05, DARK)
                s.bar((0.42, 0.0, 0.34), (0.42, -0.70, 0.40), 0.05, DARK)
            hull = []
            for u, low, high, half in (
                (-0.84, 0.50, 0.74, 0.16),
                (-0.60, 0.32, 0.84, 0.27),
                (-0.16, 0.27, 0.84, 0.31),
                (0.30, 0.29, 0.80, 0.28),
                (0.72, 0.36, 0.70, 0.18),
                (0.98, 0.46, 0.56, 0.05),
            ):
                right = [
                    (u, half * 0.5, low),
                    (u, half * 0.92, low + (high - low) * 0.3),
                    (u, half, low + (high - low) * 0.75),
                    (u, half * 0.8, high),
                    (u, 0.0, high + 0.05),
                ]
                hull.append([*right, *((u, -v, z) for _, v, z in reversed(right[:-1]))])
            loft(s, hull, coat, (Paint(paint), Paint(paint)))
            oval(s, [(0.82, -0.28, 0.27, 0.22), (0.92, -0.28, 0.25, 0.20)], DARK, 12, (None, DARK))
            screen = [
                (0.02, -0.22, 0.88),
                (0.02, 0.22, 0.88),
                (-0.06, 0.20, 1.14),
                (-0.06, -0.20, 1.14),
            ]
            panel(s, screen, Paint((176, 196, 206)), (1, 0, 0.3))
            panel(s, screen, Paint((160, 180, 192)), (-1, 0, -0.3))
            with s.placed(-0.30, 0.0, 0.56):
                woman(
                    s,
                    Woman(
                        ((206, 176, 116), (112, 134, 160))[k],
                        "straight",
                        hat="cloche",
                        hat_colour=((190, 74, 60), (226, 206, 160))[k],
                        ribbon=((96, 40, 40), (70, 88, 120))[k],
                        locks="bob",
                        hair=("brown", "fair")[k],
                        left=(0.26, -0.08, -0.36),
                        right=(0.26, -0.08, -0.36),
                        seated=True,
                    ),
                )


SCOOTERS: tuple[tuple[RGB, RGB], ...] = (
    ((158, 204, 186), (238, 234, 222)),
    ((204, 62, 54), (238, 234, 222)),
    ((232, 222, 192), (96, 60, 46)),
)


def scooter(s: Scene, look: int = 0) -> None:
    """A motor scooter, after the Italian ones of the 1950s on: a shield before the rider's knees,
    a flat floor and a round tail over the engine."""
    k = look % len(SCOOTERS)
    paint, seat = SCOOTERS[k]
    coat = sheen(s, paint, 0.7)
    for u in (-0.62, 0.62):
        for side in (-0.004, 0.004):
            tyred(s, (u, side, 0.22), 0.22, 0.10, Paint(seat), STEEL, 0.6)
    shield = [
        [(u, -half, z), (u + 0.05, 0.0, z), (u, half, z)]
        for u, half, z in (
            (0.34, 0.16, 0.26),
            (0.42, 0.25, 0.42),
            (0.46, 0.25, 0.74),
            (0.40, 0.15, 0.96),
        )
    ]
    with s.thin():
        for one, two in itertools.pairwise(shield):
            for j in range(2):
                corners = [one[j], one[j + 1], two[j + 1], two[j]]
                panel(s, corners[:3], coat(0, 0, (1.0, 0.0, 0.1)), (1, 0, 0))
                panel(s, [corners[0], *corners[2:]], coat(0, 0, (1.0, 0.0, 0.1)), (1, 0, 0))
                panel(s, corners[:3], Paint(paint).toned(0.82), (-1, 0, 0))
                panel(s, [corners[0], *corners[2:]], Paint(paint).toned(0.82), (-1, 0, 0))
        s.bar((0.40, -0.30, 1.02), (0.40, 0.30, 1.02), 0.04, STEEL)
        s.bar((0.62, 0.0, 0.24), (0.42, 0.0, 1.02), 0.06, Paint(paint))
        _guard(s, 0.62, 0.22, (10, 150), Paint(paint))
    s.box((-0.24, 0.38), (-0.17, 0.17), (0.24, 0.29), Paint(paint))
    egg(s, (-0.50, 0.0, 0.44), (0.40, 0.235, 0.25), coat, 10, 6)
    s.box((-0.66, -0.12), (-0.13, 0.13), (0.70, 0.79), Paint(seat).toned(0.9))
    egg(s, (0.46, 0.0, 1.00), (0.10, 0.09, 0.08), coat, 8, 5)
    egg(s, (0.53, 0.0, 1.00), (0.04, 0.06, 0.06), Paint((250, 244, 216)), 8, 4)
    egg(s, (-0.90, 0.0, 0.50), (0.03, 0.05, 0.04), Paint((206, 40, 36)), 7, 4)
    with s.placed(-0.24, 0.0, 0.80):
        if k == 1:
            woman(
                s,
                Woman(
                    (236, 226, 196),
                    "flared",
                    hat="scarf",
                    hat_colour=(82, 130, 170),
                    bodice=(82, 130, 170),
                    right=(0.48, 0.02, -0.28),
                    left=(0.48, 0.02, -0.28),
                    seated=True,
                ),
            )
        else:
            man(
                s,
                Man(
                    ((84, 98, 128), (0, 0, 0), (156, 88, 62))[k],
                    ((150, 140, 120), (0, 0, 0), (84, 92, 110))[k],
                    ("", "", "dome")[k],
                    (236, 232, 222),
                    hair=("black", "brown", "brown")[k],
                    right=(0.48, 0.02, -0.28),
                    left=(0.48, 0.02, -0.28),
                    seated=True,
                ),
            )


def electric_scooter(s: Scene, look: int = 0) -> None:
    """Someone standing on an electric scooter."""
    k = look % 2
    metal = Paint(((58, 60, 66), (226, 228, 230))[k])
    with s.thin():
        for u in (-0.46, 0.52):
            limb(s, ((u, -0.03, 0.10), (u, 0.03, 0.10)), (0.10, 0.10), RUBBER, 12, ends=True)
        s.box((-0.50, 0.36), (-0.08, 0.08), (0.12, 0.17), metal)
        s.bar((0.34, 0.0, 0.15), (0.52, 0.0, 0.14), 0.06, metal)
        s.bar((0.50, 0.0, 0.14), (0.40, 0.0, 1.12), 0.045, metal)
        s.bar((0.40, -0.24, 1.12), (0.40, 0.24, 1.12), 0.032, DARK)
        s.box((0.42, 0.45), (-0.03, 0.03), (0.98, 1.04), Paint((240, 246, 250)))
    hold: Vec = (0.46, 0.02, -0.42)
    with s.placed(-0.08, 0.0, 0.16):
        if k == 0:
            man(
                s,
                Man(
                    (126, 138, 112),
                    (60, 64, 78),
                    "cycle",
                    (50, 52, 58),
                    hood=(112, 122, 98),
                    pack=(48, 50, 58),
                    shoes=(238, 236, 230),
                    right=hold,
                    left=hold,
                    stride=0.12,
                    stout=1.02,
                ),
            )
        else:
            woman(
                s,
                Woman(
                    (54, 58, 70),
                    "slacks",
                    bodice=(230, 172, 62),
                    locks="long",
                    hair="black",
                    skin=2,
                    jacket=0.12,
                    shoes=(240, 238, 232),
                    right=hold,
                    left=hold,
                    stride=0.12,
                ),
            )
