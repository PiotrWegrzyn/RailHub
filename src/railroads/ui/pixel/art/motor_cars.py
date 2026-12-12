"""Motor cars, vans and buses along the streets as lit models in metres
(railroads.ui.pixel.art.street_parts), each after a real one of its years: bodies of smooth
pressed steel through cross sections, glass set in their pillars, wheels in their arches, chrome,
lamps, seams and number plates.

Each stands on its own middle facing along u, v running to its right, at its true size: whoever
sets it down draws it MOTOR times that."""

import itertools
import math
from collections.abc import Sequence
from dataclasses import replace

from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Vec
from railroads.ui.pixel.art.motor_parts import (
    AMBER,
    BROW,
    CHROME,
    CROWN,
    DARK,
    FLANK,
    GLASS,
    LAMP,
    TAIL,
    WHITE,
    Body,
    Finish,
    Shape,
    Side,
    Skin,
    bumper,
    disc,
    drum_lamp,
    girdle,
    glasshouse,
    glazed,
    grille,
    mudguard,
    on_wheels,
    plate,
    pressed,
    shell,
    square_lamp,
    wheels_at,
)
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import (
    egg,
    lettered,
    limb,
    loft,
    panel,
    sheen,
)

# The cars of the 1930s to 50s.

STREAMED = Shape(
    top=(
        (-2.06, 0.58),
        (-1.98, 0.90),
        (-1.72, 1.16),
        (-1.34, 1.38),
        (-0.80, 1.50),
        (-0.10, 1.53),
        (0.40, 1.47),
        (0.62, 1.12),
        (1.20, 1.08),
        (1.74, 1.02),
        (1.84, 0.94),
    ),
    waist=((-2.06, 0.52), (-1.90, 0.80), (-1.30, 0.98), (0.60, 1.02), (1.20, 0.92), (1.84, 0.84)),
    sill=((-2.06, 0.40), (-1.80, 0.34), (1.84, 0.40)),
    side=((-2.06, 0.46), (-1.70, 0.62), (-1.20, 0.70), (0.50, 0.70), (0.80, 0.56), (1.84, 0.28)),
    roof=((-2.06, 0.34), (-1.34, 0.52), (-0.80, 0.57), (0.40, 0.56), (0.62, 0.53), (1.84, 0.18)),
    edge=0.10,
)
STREAMLINERS: tuple[tuple[RGB, RGB, RGB], ...] = (
    ((56, 56, 62), (56, 56, 62), (238, 212, 128)),
    ((134, 48, 50), (134, 48, 50), (232, 222, 196)),
    ((176, 184, 176), (92, 106, 108), (232, 222, 196)),
    ((74, 104, 92), (74, 104, 92), (226, 206, 150)),
    ((214, 194, 146), (122, 76, 58), (232, 222, 196)),
)


def streamliner(s: Scene, look: int = 0) -> None:
    """A saloon of the 1930s and 40s, after the Citroen of 1934: long and low, its wings sweeping
    back into the running boards, its lamps standing between them and a chrome shield before it
    all."""
    colour, wing, wheel = STREAMLINERS[look % len(STREAMLINERS)]
    coat, gloss = sheen(s, colour, 0.75), sheen(s, wing, 0.75)
    wheels_at(s, (-1.40, 1.50), 0.84, 0.345, Paint(wheel), 0.14, 0.66, CHROME)
    skin = pressed(s, STREAMED, coat)
    glazed(
        s, skin, ((-1.22, -0.90), (-0.82, -0.20), (-0.12, 0.46)), (0.44, 0.60), share=(0.14, 0.82)
    )
    skin.patch(s, (-1.50, -1.30), (CROWN + 0.30, CROWN + 1.0), Paint(GLASS))
    front = [(2.16, 0.44), (2.12, 0.64), (1.94, 0.80), (1.66, 0.88), (1.38, 0.86), (1.10, 0.74)]
    mudguard(s, [*front, (0.84, 0.56), (0.60, 0.38)], (0.34, 0.85), gloss, 0.09, 0.05)
    rear = [(-0.66, 0.38), (-0.80, 0.62), (-1.04, 0.80), (-1.36, 0.87), (-1.68, 0.80)]
    mudguard(s, [*rear, (-1.92, 0.62), (-2.04, 0.40)], (0.52, 0.85), gloss, 0.08, 0.08)
    seam = Paint(colour).toned(0.5)
    for u in (-0.86, -0.16, 0.50):
        skin.line(s, ((u, 0.4), (u, 3.02)), 0.014, seam)
    for side in (-1.0, 1.0):
        s.box(
            (-0.68, 0.64),
            (side * 0.74 - 0.10, side * 0.74 + 0.10),
            (0.33, 0.38),
            Paint(wing).toned(0.8),
        )
        drum_lamp(s, (1.90, side * 0.46, 0.88), 0.125, CHROME)
        disc(s, (-2.02, side * 0.70, 0.62), 0.05, -1.0, TAIL)
        with s.thin():
            s.bar((-0.26, side * 0.715, 0.90), (-0.36, side * 0.715, 0.90), 0.03, CHROME)
            for u in (0.84, 0.98, 1.12):
                half = skin.at(u, FLANK + 0.5)[1]
                s.bar(
                    (u, side * (half + 0.01), 0.74),
                    (u + 0.03, side * (half + 0.01), 0.92),
                    0.03,
                    CHROME,
                )
    shield = [
        (1.86, v, z)
        for v, z in (
            (-0.14, 0.40),
            (0.14, 0.40),
            (0.28, 0.60),
            (0.26, 0.92),
            (0.0, 1.02),
            (-0.26, 0.92),
            (-0.28, 0.60),
        )
    ]
    panel(s, shield, CHROME, (1, 0, 0))
    panel(s, [(1.868, v * 0.84, 0.71 + (z - 0.71) * 0.88) for _, v, z in shield], DARK, (1, 0, 0))
    with s.thin():
        for k in range(7):
            v = -0.18 + 0.06 * k
            s.bar((1.874, v, 0.46), (1.874, v, 0.92), 0.014, CHROME)
    egg(s, (-1.94, 0.0, 0.86), (0.13, 0.31, 0.29), coat, 12, 6)
    bumper(s, 2.26, 0.84, 0.42, 1.0, thick=0.045, wrap=0.2)
    bumper(s, -2.16, 0.80, 0.44, -1.0, thick=0.045, wrap=0.2)
    plate(s, 2.31, 0.42, 1.0, (52, 52, 54))
    plate(s, -2.08, 0.50, -1.0)


ROUND = Shape(
    top=(
        (-1.98, 0.50),
        (-1.90, 0.74),
        (-1.70, 0.95),
        (-1.35, 1.18),
        (-0.95, 1.37),
        (-0.50, 1.475),
        (-0.05, 1.50),
        (0.34, 1.44),
        (0.60, 1.08),
        (0.95, 1.03),
        (1.35, 0.92),
        (1.65, 0.76),
        (1.82, 0.56),
        (1.87, 0.44),
    ),
    waist=(
        (-1.98, 0.46),
        (-1.70, 0.72),
        (-1.20, 0.90),
        (-0.50, 0.97),
        (0.58, 0.98),
        (1.1, 0.86),
        (1.6, 0.66),
        (1.87, 0.42),
    ),
    sill=((-1.98, 0.34), (1.87, 0.34)),
    side=(
        (-1.98, 0.30),
        (-1.60, 0.50),
        (-1.10, 0.62),
        (-0.50, 0.67),
        (0.50, 0.67),
        (1.0, 0.58),
        (1.5, 0.42),
        (1.87, 0.18),
    ),
    roof=(
        (-1.98, 0.18),
        (-1.50, 0.36),
        (-0.95, 0.48),
        (-0.30, 0.52),
        (0.34, 0.50),
        (0.60, 0.55),
        (1.20, 0.40),
        (1.87, 0.10),
    ),
    edge=0.12,
)
ROUNDS: tuple[RGB, ...] = (
    (142, 184, 168),
    (108, 128, 150),
    (58, 56, 60),
    (226, 210, 168),
    (158, 70, 60),
    (130, 152, 116),
)


def roundback(s: Scene, look: int = 0) -> None:
    """The people's car that came out of Wolfsburg from 1945 on, its back as round as a beetle's
    and its window there an oval."""
    colour = ROUNDS[look % len(ROUNDS)]
    coat = sheen(s, colour, 0.7)
    wheels_at(s, (-1.20, 1.20), 0.76, 0.33, Paint((226, 220, 200)), 0.14, 0.66, CHROME)
    skin = pressed(s, ROUND, coat)
    glazed(s, skin, ((-0.96, -0.46), (-0.36, 0.44)), (0.37, 0.57), share=(0.16, 0.80))
    skin.patch(s, (-1.28, -1.02), (CROWN + 0.36, CROWN + 1.0), Paint(GLASS))
    front = [(1.90, 0.36), (1.88, 0.58), (1.72, 0.76), (1.44, 0.86), (1.16, 0.86), (0.88, 0.76)]
    mudguard(s, [*front, (0.66, 0.54), (0.54, 0.36)], (0.34, 0.77), coat, 0.10, 0.10)
    rear = [(-0.54, 0.36), (-0.66, 0.56), (-0.90, 0.77), (-1.20, 0.87), (-1.50, 0.84)]
    mudguard(
        s, [*rear, (-1.78, 0.70), (-1.94, 0.50), (-1.96, 0.36)], (0.40, 0.77), coat, 0.10, 0.12
    )
    seam = Paint(colour).toned(0.5)
    for u in (-0.42, 0.48):
        skin.line(s, ((u, 0.4), (u, 3.02)), 0.014, seam)
    skin.line(s, ((-1.30, 2.96), (1.40, 2.96)), 0.022, CHROME)
    for side in (-1.0, 1.0):
        s.box((-0.58, 0.58), (side * 0.70 - 0.07, side * 0.70 + 0.07), (0.31, 0.36), DARK)
        egg(s, (1.74, side * 0.565, 0.70), (0.12, 0.13, 0.13), coat, 10, 6)
        disc(s, (1.865, side * 0.565, 0.71), 0.105, 1.0, LAMP)
        egg(s, (-1.86, side * 0.585, 0.70), (0.05, 0.05, 0.07), TAIL, 8, 5)
        with s.thin():
            s.bar((-0.28, side * 0.69, 0.90), (-0.16, side * 0.69, 0.90), 0.03, CHROME)
    with s.thin():
        s.bar((0.66, 0.0, 1.075), (1.60, 0.0, 0.81), 0.026, CHROME)
        for n in range(5):
            v = -0.20 + 0.10 * n
            s.bar((-1.44, v, 1.135), (-1.56, v, 1.055), 0.026, DARK)
    bumper(s, 2.02, 0.72, 0.40, 1.0, thick=0.045, wrap=0.24)
    bumper(s, -2.06, 0.72, 0.42, -1.0, thick=0.045, wrap=0.24)
    plate(s, -2.0, 0.62, -1.0)


CAB = Shape(
    top=(
        (-1.86, 0.62),
        (-1.82, 1.10),
        (-1.70, 1.52),
        (-1.46, 1.74),
        (-0.90, 1.80),
        (0.24, 1.80),
        (0.38, 1.73),
        (0.54, 1.18),
        (1.00, 1.14),
        (1.62, 1.08),
        (1.70, 1.00),
    ),
    waist=((-1.86, 0.56), (-1.74, 1.02), (-1.40, 1.10), (0.52, 1.10), (1.00, 1.00), (1.70, 0.92)),
    sill=((-1.86, 0.42), (1.70, 0.42)),
    side=((-1.86, 0.58), (-1.56, 0.70), (0.46, 0.70), (0.62, 0.56), (1.20, 0.42), (1.70, 0.30)),
    roof=((-1.86, 0.48), (-1.46, 0.58), (0.30, 0.60), (0.54, 0.54), (1.20, 0.34), (1.70, 0.22)),
    edge=0.10,
)


def high_cab(s: Scene, look: int = 0) -> None:
    """A cab of the late 1940s and 50s, after the ones from Coventry: upright enough to sit in with
    a hat on."""
    k = look % 2
    colour: RGB = ((58, 57, 62), (126, 48, 50))[k]
    coat = sheen(s, colour, 0.75)
    wheels_at(
        s, (-1.26, 1.38), 0.83, 0.35, Paint(((226, 218, 196), (58, 57, 62))[k]), 0.14, 0.62, CHROME
    )
    skin = pressed(s, CAB, coat)
    glazed(
        s, skin, ((-1.38, -1.00), (-0.90, -0.26), (-0.16, 0.36)), (0.40, 0.52), share=(0.10, 0.84)
    )
    skin.patch(s, (-1.76, -1.68), (CROWN + 0.30, CROWN + 1.0), Paint(GLASS))
    front = [(1.94, 0.44), (1.90, 0.66), (1.72, 0.84), (1.46, 0.92), (1.20, 0.88), (0.94, 0.72)]
    mudguard(s, [*front, (0.74, 0.54), (0.56, 0.40)], (0.32, 0.86), coat, 0.07, 0.05)
    rear = [(-0.60, 0.40), (-0.72, 0.64), (-0.94, 0.82), (-1.24, 0.90), (-1.54, 0.82)]
    mudguard(s, [*rear, (-1.76, 0.62), (-1.84, 0.42)], (0.56, 0.86), coat, 0.07, 0.06)
    seam = Paint(colour).toned(0.45)
    for u in (-0.94, -0.22, 0.44):
        skin.line(s, ((u, 0.3), (u, 3.02)), 0.014, seam)
    skin.line(s, ((-1.40, 2.98), (1.50, 2.98)), 0.020, CHROME if k else Paint((206, 60, 52)))
    for side in (-1.0, 1.0):
        s.box((-0.62, 0.60), (side * 0.76 - 0.10, side * 0.76 + 0.10), (0.35, 0.40), DARK)
        drum_lamp(s, (1.78, side * 0.47, 0.92), 0.12, CHROME)
        disc(s, (-1.88, side * 0.60, 0.74), 0.05, -1.0, TAIL)
    grille(s, 1.706, 0.25, (0.48, 0.98), 0, CHROME)
    with s.thin():
        for n in range(6):
            s.bar((1.712, -0.20 + 0.08 * n, 0.50), (1.712, -0.20 + 0.08 * n, 0.96), 0.018, CHROME)
    s.box((1.60, 1.72), (-0.28, 0.28), (0.98, 1.04), CHROME)
    _taxi_sign(s, 0.30, 1.79)
    bumper(s, 2.06, 0.82, 0.44, 1.0, thick=0.045, wrap=0.2)
    bumper(s, -2.0, 0.80, 0.46, -1.0, thick=0.045, wrap=0.2)
    plate(s, -1.90, 0.54, -1.0)


# The cars of the 1960s.

SALOON = Body(
    stations=(
        (-2.13, 0.40, 0.80, 0.84, 0.66),
        (-2.06, 0.30, 0.84, 0.90, 0.74),
        (-1.85, 0.27, 0.87, 0.93, 0.79),
        (-1.30, 0.25, 0.89, 0.95, 0.81),
        (-0.60, 0.24, 0.89, 0.95, 0.815),
        (0.30, 0.24, 0.88, 0.95, 0.815),
        (0.90, 0.24, 0.87, 0.96, 0.81),
        (1.55, 0.27, 0.84, 0.92, 0.79),
        (1.95, 0.30, 0.80, 0.87, 0.76),
        (2.08, 0.38, 0.75, 0.80, 0.70),
    ),
    glass=(-1.32, -0.92, 0.42, 0.90),
    roof=1.44,
    waist=0.92,
    out=(0.74, 0.58),
    pillars=(0.30, 0.66),
    wheels=(-1.28, 1.26, 0.31),
    doors=(-0.95, -0.22, 0.72),
)
SALOONS: tuple[Finish, ...] = (
    Finish((104, 148, 160), WHITE, strip=0.66),
    Finish((214, 202, 170), strip=0.66),
    Finish((158, 46, 42), strip=0.66),
    Finish((62, 74, 98), (206, 204, 196), strip=0.66),
    Finish((118, 144, 106), (228, 224, 208), strip=0.66),
    Finish((200, 134, 66), strip=0.66),
)


def _face_of_saloon(s: Scene, finish: Finish) -> None:
    for k in range(5):
        z = 0.50 + 0.052 * k
        s.bar((2.085, -0.46, z), (2.085, 0.46, z), 0.022, CHROME)
    s.box((2.07, 2.083), (-0.47, 0.47), (0.47, 0.74), DARK)
    for side in (-1.0, 1.0):
        disc(s, (2.088, side * 0.56, 0.64), 0.105, 1.0, LAMP)
        s.box((2.05, 2.086), (side * 0.56 - 0.05, side * 0.56 + 0.05), (0.43, 0.48), AMBER)
        s.box((-2.14, -2.10), (side * 0.56 - 0.07, side * 0.56 + 0.07), (0.56, 0.76), TAIL)
    bumper(s, 2.16, 0.76, 0.40, 1.0)
    bumper(s, -2.20, 0.74, 0.42, -1.0)
    plate(s, -2.145, 0.64, -1.0)
    plate(s, 2.20, 0.30, 1.0)


def saloon(s: Scene, look: int = 0, finish: Finish | None = None) -> None:
    """A three-box family saloon of the 1960s."""
    finish = finish or SALOONS[look % len(SALOONS)]
    shell(s, SALOON, finish)
    glasshouse(s, SALOON, finish)
    _face_of_saloon(s, finish)
    if "rack" in finish.extras:
        for side in (-0.42, 0.42):
            s.bar((-0.80, side, 1.50), (0.30, side, 1.50), 0.025, CHROME)
        for k in range(4):
            s.bar((-0.75 + 0.33 * k, -0.45, 1.50), (-0.75 + 0.33 * k, 0.45, 1.50), 0.02, CHROME)
        s.box((-0.70, 0.02), (-0.34, 0.28), (1.52, 1.70), Paint((146, 92, 54)))
        s.box((-0.55, 0.10), (-0.30, 0.22), (1.70, 1.84), Paint((98, 62, 52)))
        for at in (-0.5, -0.2):
            s.box((at - 0.02, at + 0.02), (-0.35, 0.29), (1.52, 1.71), Paint((70, 50, 40)))
    if "taxi" in finish.extras:
        s.box((-0.30, -0.12), (-0.24, 0.24), (1.45, 1.58), Paint((250, 246, 226)))
        for side in (-1.0, 1.0):
            lettered(
                s,
                "TAXI",
                (-0.21 + side * 0.092, 0.0, 1.515),
                (0, -side, 0),
                (0, 0, 1),
                (0.075, 0.085),
                DARK,
                0.004,
            )
        flank = Side(SALOON)
        for side in (-1.0, 1.0):
            for k in range(26):
                u = -1.0 + 0.07 * k
                for row in range(2):
                    if (k + row) % 2:
                        z = 0.68 + 0.07 * row
                        v = flank.at(u, z) + 0.006
                        panel(
                            s,
                            [
                                (u, side * v, z),
                                (u + 0.07, side * v, z),
                                (u + 0.07, side * v, z + 0.07),
                                (u, side * v, z + 0.07),
                            ],
                            DARK,
                            (0, side, 0),
                        )


def taxi(s: Scene, look: int = 0) -> None:
    """The same saloon as a taxi, with its sign and its chequered band."""
    saloon(
        s,
        finish=(
            Finish((232, 178, 44), chrome=True, extras=("taxi",)),
            Finish((40, 42, 48), (226, 180, 52), extras=("taxi",)),
        )[look % 2],
    )


def packed_saloon(s: Scene, look: int = 0) -> None:
    """The saloon off on holiday, cases on its roof."""
    saloon(s, finish=replace(SALOONS[(look + 1) % len(SALOONS)], extras=("rack",)))


FINNED = Body(
    stations=(
        (-2.72, 0.46, 0.80, 0.80, 0.82),
        (-2.66, 0.34, 0.86, 0.86, 0.90),
        (-2.35, 0.30, 0.90, 0.90, 0.95),
        (-1.60, 0.28, 0.88, 0.94, 0.97),
        (-0.70, 0.27, 0.86, 0.93, 0.975),
        (0.40, 0.27, 0.86, 0.93, 0.975),
        (1.10, 0.27, 0.86, 0.95, 0.97),
        (1.90, 0.29, 0.85, 0.93, 0.96),
        (2.42, 0.33, 0.82, 0.88, 0.93),
        (2.56, 0.44, 0.76, 0.80, 0.87),
    ),
    glass=(-1.62, -1.02, 0.34, 0.98),
    roof=1.40,
    waist=0.90,
    out=(0.84, 0.64),
    pillars=(0.36, 0.64),
    wheels=(-1.58, 1.62, 0.355),
    tyre=0.20,
    covered=(0.34, 0.10),
    doors=(-1.02, -0.10, 0.86),
)
FINS: tuple[Finish, ...] = (
    Finish((104, 186, 184), WHITE, lower=WHITE, whitewalls=True, strip=0.62),
    Finish((214, 128, 132), WHITE, whitewalls=True, strip=0.62),
    Finish((44, 46, 54), whitewalls=True, strip=0.62),
    Finish((226, 208, 160), (140, 52, 44), whitewalls=True, strip=0.62),
)


def finned(s: Scene, look: int = 0) -> None:
    """A long American car of the late 1950s: fins along its tail, a grille from side to side,
    whitewall tyres and more chrome than anything else on the street."""
    finish = FINS[look % len(FINS)]
    shell(s, FINNED, finish)
    glasshouse(s, FINNED, finish)
    paint = sheen(s, finish.paint, finish.shine)
    for side in (-1.0, 1.0):
        top = [
            (-2.80, side * 0.86, 1.14),
            (-2.30, side * 0.885, 1.08),
            (-1.60, side * 0.90, 0.97),
            (-1.0, side * 0.905, 0.885),
        ]
        foot_out = [
            (-2.70, side * 0.89, 0.84),
            (-2.30, side * 0.945, 0.86),
            (-1.60, side * 0.955, 0.85),
            (-1.0, side * 0.955, 0.845),
        ]
        foot_in = [
            (-2.70, side * 0.70, 0.86),
            (-2.30, side * 0.72, 0.88),
            (-1.60, side * 0.74, 0.90),
            (-1.0, side * 0.78, 0.89),
        ]
        for k in range(3):
            panel(
                s,
                [foot_out[k], foot_out[k + 1], top[k + 1]],
                paint(0, 0, (0.0, side, 0.1)),
                (0, side, 0.2),
            )
            panel(
                s, [foot_out[k], top[k + 1], top[k]], paint(0, 0, (0.0, side, 0.1)), (0, side, 0.2)
            )
            panel(
                s,
                [foot_in[k], foot_in[k + 1], top[k + 1]],
                paint(0, 0, (0.0, -side * 0.6, 0.8)),
                (0, -side, 0.6),
            )
            panel(
                s,
                [foot_in[k], top[k + 1], top[k]],
                paint(0, 0, (0.0, -side * 0.6, 0.8)),
                (0, -side, 0.6),
            )
        panel(s, [foot_out[0], top[0], foot_in[0]], paint(0, 0, (-1.0, 0.0, 0.0)), (-1, 0, 0))
        with s.thin():
            for a, b in itertools.pairwise(top):
                s.bar(a, b, 0.022, CHROME)
        for z in (0.90, 1.00):
            limb(
                s,
                ((-2.70, side * 0.835, z), (-2.82, side * 0.835, z)),
                (0.05, 0.022),
                TAIL,
                7,
                ends=True,
            )
        disc(s, (-2.735, side * 0.60, 0.66), 0.07, -1.0, TAIL)
        for v in (0.58, 0.79):
            disc(s, (2.575, side * v, 0.70), 0.095, 1.0, LAMP)
    s.box((2.55, 2.57), (-0.84, 0.84), (0.42, 0.60), DARK)
    for k in range(4):
        z = 0.44 + 0.046 * k
        s.bar((2.578, -0.84, z), (2.578, 0.84, z), 0.018, CHROME)
    for k in range(9):
        v = -0.76 + 0.19 * k
        s.bar((2.58, v, 0.42), (2.58, v, 0.60), 0.016, CHROME)
    bumper(s, 2.66, 0.94, 0.36, 1.0, thick=0.075, wrap=0.42)
    bumper(s, -2.82, 0.90, 0.40, -1.0, thick=0.075, wrap=0.42)
    plate(s, -2.74, 0.60, -1.0)


SMALL = Body(
    stations=(
        (-1.47, 0.42, 0.70, 0.74, 0.50),
        (-1.40, 0.30, 0.78, 0.84, 0.58),
        (-1.15, 0.26, 0.82, 0.92, 0.63),
        (-0.60, 0.24, 0.83, 0.94, 0.655),
        (0.10, 0.24, 0.83, 0.92, 0.655),
        (0.62, 0.24, 0.80, 0.90, 0.64),
        (1.10, 0.27, 0.76, 0.84, 0.61),
        (1.38, 0.32, 0.70, 0.76, 0.55),
        (1.46, 0.42, 0.62, 0.66, 0.46),
    ),
    glass=(-1.20, -0.76, 0.28, 0.74),
    roof=1.32,
    waist=0.86,
    out=(0.60, 0.47),
    pillars=(0.42,),
    wheels=(-0.92, 0.93, 0.255),
    tyre=0.13,
    covered=(0.22, 0.12),
    crown=0.10,
    doors=(-0.28, 0.62),
)
SMALLS: tuple[Finish, ...] = (
    Finish((190, 52, 44), rims=(226, 224, 216)),
    Finish((232, 224, 196), rims=(226, 224, 216)),
    Finish((136, 178, 190), rims=(226, 224, 216)),
    Finish((222, 180, 76), rims=(226, 224, 216)),
    Finish((112, 148, 108), rims=(226, 224, 216)),
    Finish((94, 114, 156), rims=(226, 224, 216)),
)


def small(s: Scene, look: int = 0) -> None:
    """The smallest car that carries a family, as on every Italian street and, a little later, every
    Polish one: round, rear-engined, its roof rolled back in summer."""
    finish = SMALLS[look % len(SMALLS)]
    shell(s, SMALL, finish)
    glasshouse(s, SMALL, finish)
    s.box((-0.62, 0.16), (-0.36, 0.36), (1.315, 1.345), Paint((62, 58, 58)))
    for side in (-1.0, 1.0):
        disc(s, (1.435, side * 0.42, 0.60), 0.085, 1.0, LAMP)
        s.box((1.40, 1.45), (side * 0.43 - 0.035, side * 0.43 + 0.035), (0.44, 0.48), AMBER)
        s.box((-1.48, -1.43), (side * 0.43 - 0.04, side * 0.43 + 0.04), (0.50, 0.66), TAIL)
    with s.thin():
        s.bar((1.475, -0.18, 0.58), (1.475, 0.18, 0.58), 0.022, CHROME)
        s.bar((1.478, 0.0, 0.50), (1.478, 0.0, 0.66), 0.03, CHROME)
        for k in range(5):
            s.bar((-1.475, -0.22, 0.56 + 0.04 * k), (-1.475, 0.22, 0.56 + 0.04 * k), 0.014, DARK)
    bumper(s, 1.53, 0.54, 0.36, 1.0, thick=0.035, wrap=0.2)
    bumper(s, -1.54, 0.54, 0.38, -1.0, thick=0.035, wrap=0.2)
    plate(s, -1.50, 0.46, -1.0)


# The cars of the 1970s to 90s.

PLASTIC = Paint((58, 58, 62))
SMOKED: RGB = (58, 70, 82)

TINY = Shape(
    top=(
        (-1.53, 0.60),
        (-1.49, 0.72),
        (-1.24, 0.87),
        (-0.84, 1.28),
        (-0.50, 1.335),
        (-0.05, 1.34),
        (0.24, 1.295),
        (0.64, 0.86),
        (1.10, 0.80),
        (1.46, 0.71),
        (1.52, 0.60),
    ),
    waist=((-1.53, 0.58), (-1.30, 0.76), (-1.0, 0.82), (0.60, 0.81), (1.20, 0.75), (1.52, 0.58)),
    sill=((-1.53, 0.32), (-1.30, 0.22), (1.30, 0.22), (1.52, 0.32)),
    side=((-1.53, 0.60), (-1.40, 0.665), (-1.0, 0.69), (1.05, 0.69), (1.40, 0.66), (1.52, 0.60)),
    roof=((-1.53, 0.52), (-1.24, 0.56), (-0.84, 0.52), (0.24, 0.51), (0.64, 0.57), (1.52, 0.54)),
)
TINIES: tuple[RGB, ...] = (
    (222, 104, 46),
    (238, 234, 222),
    (92, 148, 186),
    (196, 48, 42),
    (100, 134, 88),
    (222, 182, 70),
)


def tiny(s: Scene, look: int = 0) -> None:
    """The little square car that put Poland on wheels in the 1970s and 80s, its engine behind,
    a bag of something on the rack over its roof."""
    k = look % len(TINIES)
    colour = TINIES[k]
    coat = sheen(s, colour, 0.5)
    skin = pressed(s, TINY, coat)
    glazed(s, skin, ((-0.74, -0.34), (-0.28, 0.42)), (0.30, 0.60), (-1.18, -0.90))
    on_wheels(s, TINY, (-0.92, 0.90), 0.26, Paint((196, 198, 200)), 0.135, share=0.60)
    seam = Paint(colour).toned(0.55)
    skin.line(s, ((-0.30, 0.4), (-0.30, 2.95)), 0.014, seam)
    skin.line(s, ((0.50, 0.4), (0.50, 2.9)), 0.014, seam)
    skin.line(s, ((-1.30, 1.95), (1.30, 1.95)), 0.030, PLASTIC)
    for way, end in ((1.0, 1.52), (-1.0, -1.53)):
        girdle(s, TINY, way, (0.32, 0.44), PLASTIC if k != 1 else CHROME, 0.06, 0.28)
        plate(s, end + way * 0.062, 0.385, way) if way > 0 else plate(s, end - 0.006, 0.56, way)
    square_lamp(s, 1.526, (0.34, 0.56), (0.50, 0.66), 1.0, LAMP)
    square_lamp(s, 1.526, (0.42, 0.56), (0.455, 0.49), 1.0, AMBER)
    square_lamp(s, -1.536, (0.40, 0.57), (0.48, 0.66), -1.0, TAIL)
    with s.thin():
        for n in range(6):
            s.bar(
                (-1.35 - 0.02 * n, -0.30 + 0.12 * n, 0.82),
                (-1.45, -0.30 + 0.12 * n, 0.76),
                0.02,
                DARK,
            )
    if k in (1, 3):
        _roof_rack(s, (-0.62, 0.16), 0.46, 1.36)
        if k == 1:
            s.box((-0.56, 0.06), (-0.34, 0.30), (1.43, 1.60), Paint((126, 78, 52)))
            s.box((-0.44, 0.02), (-0.22, 0.24), (1.60, 1.72), Paint((78, 106, 92)))
        else:
            for n, v in enumerate((-0.30, -0.10, 0.10, 0.30)):
                plank = Paint((206, 168, 112)).toned(0.94 + 0.05 * (n % 2))
                s.box((-1.30, 0.90), (v - 0.08, v + 0.08), (1.43, 1.48), plank)


def _roof_rack(s: Scene, u: Flat, half: float, z: float) -> None:
    with s.thin():
        for side in (-half, half):
            s.bar((u[0], side, z + 0.05), (u[1], side, z + 0.05), 0.026, DARK)
        for k in range(4):
            at = u[0] + (u[1] - u[0]) * k / 3
            s.bar((at, -half, z + 0.05), (at, half, z + 0.05), 0.022, DARK)


HATCH = Shape(
    top=(
        (-1.85, 0.74),
        (-1.83, 0.86),
        (-1.78, 0.95),
        (-1.42, 1.34),
        (-1.00, 1.40),
        (-0.20, 1.41),
        (0.32, 1.35),
        (0.88, 0.95),
        (1.45, 0.88),
        (1.82, 0.78),
        (1.86, 0.68),
    ),
    waist=((-1.85, 0.72), (-1.74, 0.88), (-1.2, 0.91), (0.85, 0.88), (1.50, 0.83), (1.86, 0.66)),
    sill=((-1.85, 0.34), (-1.62, 0.24), (1.62, 0.24), (1.86, 0.36)),
    side=((-1.85, 0.73), (-1.65, 0.785), (-1.2, 0.805), (1.25, 0.805), (1.70, 0.775), (1.86, 0.72)),
    roof=((-1.85, 0.66), (-1.42, 0.60), (0.32, 0.585), (0.88, 0.67), (1.86, 0.65)),
)
HATCHES: tuple[RGB, ...] = (
    (204, 52, 44),
    (232, 188, 62),
    (84, 136, 92),
    (232, 232, 226),
    (78, 118, 176),
    (128, 80, 60),
)


def hatch(s: Scene, look: int = 0) -> None:
    """The first of the family hatchbacks, after the one of 1974 from Wolfsburg: all straight
    lines, round lamps in a black grille, its tail cut off short."""
    k = look % len(HATCHES)
    colour = HATCHES[k]
    skin = pressed(s, HATCH, sheen(s, colour, 0.5))
    glazed(s, skin, ((-1.40, -0.98), (-0.90, -0.28), (-0.20, 0.62)), (0.40, 0.84), (-1.74, -1.48))
    on_wheels(s, HATCH, (-1.22, 1.16), 0.29, Paint((188, 190, 192)), 0.16, DARK, 0.62, lip=PLASTIC)
    seam = Paint(colour).toned(0.55)
    for u in (-0.94, -0.24, 0.72):
        skin.line(s, ((u, 0.4), (u, 2.95)), 0.014, seam)
    skin.line(s, ((-1.60, 2.15), (1.60, 2.15)), 0.034, PLASTIC)
    girdle(s, HATCH, 1.0, (0.36, 0.49), PLASTIC, 0.07, 0.34)
    girdle(s, HATCH, -1.0, (0.40, 0.53), PLASTIC, 0.07, 0.34)
    grille(s, 1.866, 0.64, (0.50, 0.67), 4, PLASTIC)
    for side in (-1.0, 1.0):
        disc(s, (1.872, side * 0.50, 0.585), 0.088, 1.0, LAMP)
    square_lamp(s, 1.935, (0.40, 0.60), (0.40, 0.45), 1.0, AMBER)
    square_lamp(s, -1.856, (0.48, 0.70), (0.58, 0.72), -1.0, TAIL)
    plate(s, -1.856, 0.66, -1.0)
    plate(s, 1.935, 0.425, 1.0)


_BOXY_NOSE: tuple[Flat, ...] = (
    (0.44, 1.395),
    (1.04, 0.98),
    (1.70, 0.93),
    (2.26, 0.86),
    (2.32, 0.76),
)
_BOXY_SIDES: tuple[Flat, ...] = (
    (-2.40, 0.78),
    (-2.20, 0.83),
    (-1.6, 0.855),
    (1.60, 0.855),
    (2.15, 0.83),
    (2.32, 0.78),
)
BOXY = Shape(
    top=(
        (-2.40, 0.84),
        (-2.36, 0.95),
        (-1.50, 1.00),
        (-0.98, 1.39),
        (-0.50, 1.45),
        (0.0, 1.455),
        *_BOXY_NOSE,
    ),
    waist=((-2.40, 0.82), (-2.20, 0.91), (1.00, 0.92), (1.90, 0.88), (2.32, 0.74)),
    sill=((-2.40, 0.40), (-2.10, 0.27), (2.00, 0.27), (2.32, 0.38)),
    side=_BOXY_SIDES,
    roof=((-2.40, 0.70), (-1.50, 0.72), (-0.98, 0.64), (0.44, 0.63), (1.04, 0.72), (2.32, 0.70)),
)
ESTATE = Shape(
    top=(
        (-2.40, 0.84),
        (-2.37, 0.97),
        (-2.10, 1.40),
        (-1.60, 1.45),
        (0.0, 1.455),
        *_BOXY_NOSE,
    ),
    waist=BOXY.waist,
    sill=BOXY.sill,
    side=_BOXY_SIDES,
    roof=((-2.40, 0.70), (-2.10, 0.66), (0.44, 0.63), (1.04, 0.72), (2.32, 0.70)),
)
BOXIES: tuple[RGB, ...] = (
    (70, 100, 140),
    (206, 190, 150),
    (140, 52, 48),
    (96, 126, 98),
    (200, 204, 202),
)


def _boxy_ends(s: Scene, shape: Shape, colour: RGB) -> None:
    """The square grille, lamps and great bumpers of a Swedish car of the 1970s and 80s."""
    grille(s, 2.326, 0.40, (0.50, 0.76), 5, CHROME)
    with s.thin():
        s.bar((2.336, -0.34, 0.74), (2.336, 0.34, 0.52), 0.03, CHROME)
    square_lamp(s, 2.326, (0.43, 0.70), (0.53, 0.74), 1.0, LAMP)
    square_lamp(s, 2.326, (0.71, 0.78), (0.53, 0.74), 1.0, AMBER)
    square_lamp(s, -2.406, (0.50, 0.77), (0.56, 0.80), -1.0, TAIL)
    square_lamp(s, -2.408, (0.50, 0.60), (0.56, 0.64), -1.0, Paint(WHITE))
    girdle(s, shape, 1.0, (0.34, 0.49), PLASTIC, 0.12, 0.42)
    girdle(s, shape, -1.0, (0.36, 0.51), PLASTIC, 0.12, 0.42)
    plate(s, -2.406, 0.70, -1.0)
    plate(s, 2.446, 0.415, 1.0)


def _boxy(s: Scene, shape: Shape, colour: RGB, side: Sequence[Flat], rear: Flat) -> Skin:
    skin = pressed(s, shape, sheen(s, colour, 0.5))
    glazed(s, skin, side, (0.52, 1.00), rear)
    on_wheels(s, shape, (-1.22, 1.44), 0.315, Paint((196, 198, 200)), 0.175, DARK, 0.64)
    seam = Paint(colour).toned(0.55)
    for u in (-0.98, -0.16, 0.84):
        skin.line(s, ((u, 0.4), (u, 2.95)), 0.014, seam)
    skin.line(s, ((-2.15, 1.75), (2.15, 1.75)), 0.04, PLASTIC)
    skin.line(s, ((-2.05, 3.04), (1.0, 3.04)), 0.018, CHROME)
    _boxy_ends(s, shape, colour)
    return skin


_BOXY_WINDOWS: tuple[Flat, ...] = ((-0.94, -0.20), (-0.12, 0.80))


def boxy(s: Scene, look: int = 0) -> None:
    """A large family car of the 1970s and 80s, after the Volvo 240: a box on a longer box with
    bumpers to lean on."""
    _boxy(s, BOXY, BOXIES[look % len(BOXIES)], ((-1.28, -1.02), *_BOXY_WINDOWS), (-1.44, -1.06))


def estate(s: Scene, look: int = 0) -> None:
    """The same car as an estate off on holiday, its roof rack full."""
    k = look % 2
    _boxy(
        s,
        ESTATE,
        ((92, 122, 96), (226, 222, 210))[k],
        ((-2.04, -1.04), *_BOXY_WINDOWS),
        (-2.34, -2.14),
    )
    _roof_rack(s, (-1.50, 0.20), 0.56, 1.45)
    if k == 0:
        for n, (u, colour) in enumerate(
            ((-1.16, (146, 92, 56)), (-0.50, (70, 92, 130)), (0.02, (190, 74, 62)))
        ):
            s.box((u - 0.28, u + 0.24), (-0.46, 0.40), (1.52, 1.70 + 0.05 * (n % 2)), Paint(colour))
    else:
        canoe = Paint((206, 84, 52))
        hull = [
            [
                (u, w * v, 1.58 + z)
                for v, z in ((-1, 0.12), (-0.8, 0.0), (0, -0.04), (0.8, 0.0), (1, 0.12))
            ]
            for u, w in ((-2.30, 0.03), (-1.80, 0.20), (-0.70, 0.31), (0.40, 0.20), (0.90, 0.03))
        ]
        loft(s, hull, canoe, closed=False)
        for rib in (hull,):
            for one, two in itertools.pairwise(rib):
                panel(s, [one[0], two[0], two[4], one[4]], Paint((236, 206, 150)), (0, 0, 1))


def boxy_taxi(s: Scene, look: int = 0) -> None:
    """The same car as a taxi of the 1980s."""
    k = look % 2
    colour: RGB = ((236, 184, 40), (228, 214, 172))[k]
    skin = _boxy(s, BOXY, colour, ((-1.28, -1.02), *_BOXY_WINDOWS), (-1.44, -1.06))
    if k == 0:
        for n in range(22):
            for row in range(2):
                if (n + row) % 2:
                    u = -1.0 + 0.085 * n
                    skin.patch(
                        s, (u, u + 0.085), (2.42 + 0.22 * row, 2.64 + 0.22 * row), DARK, 0.012
                    )
    _taxi_sign(s, -0.20, 1.45)


def _taxi_sign(s: Scene, u: float, z: float) -> None:
    s.box((u - 0.09, u + 0.09), (-0.25, 0.25), (z, z + 0.14), Paint((250, 246, 226)))
    for side in (-1.0, 1.0):
        at: Vec = (u + side * 0.094, 0.0, z + 0.07)
        lettered(s, "TAXI", at, (0, -side, 0), (0, 0, 1), (0.078, 0.088), DARK, 0.004)


# The cars of today.

MODERN = Shape(
    top=(
        (-2.17, 0.62),
        (-2.12, 0.90),
        (-1.98, 1.04),
        (-1.66, 1.36),
        (-1.10, 1.43),
        (-0.30, 1.455),
        (0.34, 1.40),
        (1.10, 1.01),
        (1.60, 0.92),
        (1.96, 0.76),
        (2.09, 0.56),
    ),
    waist=((-2.17, 0.60), (-2.00, 0.95), (-1.5, 0.98), (1.05, 0.92), (1.70, 0.82), (2.09, 0.54)),
    sill=((-2.17, 0.36), (-1.95, 0.24), (1.85, 0.22), (2.09, 0.30)),
    side=((-2.17, 0.72), (-1.95, 0.85), (-1.4, 0.90), (1.25, 0.90), (1.75, 0.84), (2.09, 0.62)),
    roof=((-2.17, 0.60), (-1.66, 0.58), (0.34, 0.59), (1.10, 0.74), (1.70, 0.70), (2.09, 0.52)),
    edge=0.09,
)
MODERNS: tuple[RGB, ...] = (
    (196, 44, 42),
    (74, 150, 148),
    (58, 104, 168),
    (236, 236, 234),
    (226, 148, 52),
    (120, 126, 134),
)
ALLOY = Paint((176, 180, 186))


def modern(s: Scene, look: int = 0) -> None:
    """A hatchback of today: higher and rounder, its waist rising to its tail, long lamps swept
    back round its corners."""
    k = look % len(MODERNS)
    colour = MODERNS[k]
    skin = pressed(s, MODERN, sheen(s, colour, 0.7))
    glazed(
        s,
        skin,
        ((-1.56, -1.12), (-1.06, -0.30), (-0.24, 0.66)),
        (0.42, 1.06),
        (-1.94, -1.72),
        SMOKED,
    )
    on_wheels(s, MODERN, (-1.38, 1.25), 0.33, ALLOY, 0.20, DARK, 0.76)
    _spokes(s, MODERN, (-1.38, 1.25), 0.33, 5)
    seam = Paint(colour).toned(0.55)
    for u in (-1.08, -0.27, 0.74):
        skin.line(s, ((u, 0.4), (u, 2.95)), 0.014, seam)
    skin.patch(s, (1.66, 2.00), (2.35, 2.95), LAMP)
    skin.patch(s, (-2.14, -1.92), (2.30, 2.95), TAIL)
    _modern_nose(s, 2.096, 0.50, (0.33, 0.50))
    for side in (-1.0, 1.0):
        s.box((0.62, 0.76), (side * 0.98 - 0.09, side * 0.98 + 0.09), (0.94, 1.06), Paint(colour))
    plate(s, 2.10, 0.42, 1.0)
    plate(s, -2.176, 0.52, -1.0)


def _modern_nose(s: Scene, u: float, half: float, z: Flat) -> None:
    grille(s, u, half, z, 3, PLASTIC, DARK)


def _spokes(s: Scene, shape: Shape, axles: Sequence[float], radius: float, count: int) -> None:
    """The dark gaps between the spokes of alloy wheels."""
    with s.thin():
        for at, side in itertools.product(axles, (-1.0, 1.0)):
            out = side * (_wide(shape, at) + 0.036)
            for k in range(count):
                a = 2 * math.pi * (k + 0.3) / count
                gap = []
                for far, turn in ((0.22, 0.0), (0.66, -0.42), (0.70, 0.0), (0.66, 0.42)):
                    x, z = radius * far * math.cos(a + turn), radius * far * math.sin(a + turn)
                    gap.append((at + x, out, radius + z))
                s.face(gap, Paint((52, 54, 58)), (0, side, 0))


def _wide(shape: Shape, u: float) -> float:
    return max(v for _, v, _ in shape.half(u))


SUV = Shape(
    top=(
        (-2.33, 0.70),
        (-2.28, 1.02),
        (-2.14, 1.18),
        (-1.86, 1.55),
        (-1.40, 1.64),
        (-0.20, 1.675),
        (0.38, 1.60),
        (1.08, 1.17),
        (1.72, 1.08),
        (2.06, 0.92),
        (2.15, 0.66),
    ),
    waist=((-2.33, 0.68), (-2.12, 1.08), (-1.5, 1.11), (1.04, 1.06), (1.80, 0.98), (2.15, 0.64)),
    sill=((-2.33, 0.44), (-2.10, 0.32), (1.95, 0.32), (2.15, 0.40)),
    side=((-2.33, 0.78), (-2.10, 0.88), (-1.5, 0.92), (1.35, 0.92), (1.85, 0.87), (2.15, 0.70)),
    roof=((-2.33, 0.66), (-1.86, 0.62), (0.38, 0.62), (1.08, 0.78), (1.80, 0.76), (2.15, 0.60)),
    edge=0.09,
)
SUVS: tuple[RGB, ...] = (
    (62, 66, 74),
    (206, 210, 210),
    (164, 100, 60),
    (70, 104, 92),
    (92, 124, 168),
    (126, 40, 46),
)


def suv(s: Scene, look: int = 0) -> None:
    """One of the tall cars of today, dark cladding round its wheels and rails along its roof."""
    k = look % len(SUVS)
    colour = SUVS[k]
    skin = pressed(s, SUV, sheen(s, colour, 0.7), PLASTIC)
    glazed(
        s,
        skin,
        ((-1.74, -1.20), (-1.12, -0.30), (-0.24, 0.68)),
        (0.46, 1.04),
        (-2.10, -1.92),
        SMOKED,
    )
    on_wheels(s, SUV, (-1.38, 1.30), 0.365, ALLOY, 0.22, DARK, 0.74, 1.12, lip=PLASTIC)
    _spokes(s, SUV, (-1.38, 1.30), 0.365, 5)
    seam = Paint(colour).toned(0.55)
    for u in (-1.16, -0.27, 0.76):
        skin.line(s, ((u, 1.2), (u, 2.95)), 0.014, seam)
    skin.patch(s, (1.74, 2.08), (2.45, 2.95), LAMP)
    skin.patch(s, (-2.30, -2.00), (2.40, 2.95), TAIL)
    grille(s, 2.156, 0.56, (0.46, 0.64), 3, CHROME)
    skin.line(s, ((-1.66, 4.12), (0.22, 4.12)), 0.05, Paint((176, 180, 184)))
    for side in (-1.0, 1.0):
        s.box((0.64, 0.80), (side * 1.0 - 0.09, side * 1.0 + 0.09), (1.08, 1.22), Paint(colour))
    plate(s, 2.162, 0.42, 1.0)
    plate(s, -2.336, 0.60, -1.0)


ELECTRIC = Shape(
    top=(
        (-2.42, 0.62),
        (-2.38, 0.96),
        (-2.00, 1.09),
        (-1.40, 1.25),
        (-0.85, 1.39),
        (-0.25, 1.44),
        (0.34, 1.385),
        (1.34, 0.93),
        (1.86, 0.82),
        (2.16, 0.68),
        (2.24, 0.50),
    ),
    waist=((-2.42, 0.60), (-2.26, 0.94), (-1.5, 0.96), (1.20, 0.86), (1.85, 0.74), (2.24, 0.48)),
    sill=((-2.42, 0.36), (-2.15, 0.21), (2.00, 0.20), (2.24, 0.28)),
    side=((-2.42, 0.72), (-2.20, 0.84), (-1.5, 0.92), (1.45, 0.92), (1.92, 0.84), (2.24, 0.60)),
    roof=((-2.42, 0.64), (-1.95, 0.66), (-0.85, 0.57), (0.34, 0.57), (1.34, 0.76), (2.24, 0.50)),
    edge=0.09,
)
ELECTRICS: tuple[RGB, ...] = (
    (236, 238, 238),
    (74, 108, 152),
    (150, 36, 42),
    (120, 126, 132),
    (54, 56, 62),
    (206, 192, 162),
)


def electric(s: Scene, look: int = 0, colour: RGB | None = None) -> None:
    """An electric car of today: no grille, a roof of dark glass in one sweep from its nose to its
    tail."""
    colour = colour or ELECTRICS[look % len(ELECTRICS)]
    skin = pressed(s, ELECTRIC, sheen(s, colour, 0.75))
    side = ((-1.46, -1.04), (-0.98, -0.22), (-0.16, 0.86))
    glazed(s, skin, side, (0.36, 1.28), (-1.90, -0.92), SMOKED)
    skin.patch(s, (-0.84, 0.30), (BROW + 0.06, CROWN + 1.0), Paint((44, 50, 58)))
    on_wheels(s, ELECTRIC, (-1.46, 1.42), 0.335, ALLOY, 0.21, DARK, 0.78)
    _spokes(s, ELECTRIC, (-1.46, 1.42), 0.335, 7)
    seam = Paint(colour).toned(0.55)
    for u in (-1.0, -0.19, 0.84):
        skin.line(s, ((u, 0.4), (u, 2.95)), 0.014, seam)
    skin.patch(s, (1.80, 2.12), (2.50, 2.95), LAMP)
    skin.patch(s, (-2.40, -2.14), (2.35, 2.90), TAIL)
    s.face(
        [(2.246, -0.46, 0.28), (2.246, 0.46, 0.28), (2.246, 0.40, 0.36), (2.246, -0.40, 0.36)],
        DARK,
        (1, 0, 0),
    )
    for way in (-1.0, 1.0):
        s.box((0.74, 0.88), (way * 0.99 - 0.09, way * 0.99 + 0.09), (0.90, 1.01), Paint(colour))
    plate(s, 2.25, 0.42, 1.0)
    plate(s, -2.426, 0.52, -1.0)


def modern_taxi(s: Scene, look: int = 0) -> None:
    """The same car as a taxi."""
    k = look % 2
    colour: RGB = ((238, 190, 48), (236, 236, 232))[k]
    electric(s, colour=colour)
    if k == 1:
        skin = Skin(ELECTRIC)
        skin.patch(s, (-0.98, 0.84), (2.30, 2.62), Paint((70, 140, 96)), 0.012)
    _taxi_sign(s, -0.20, 1.44)
