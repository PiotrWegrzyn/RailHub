"""The motor cars of the first third of the century as lit models in metres
(railroads.ui.pixel.art.motor_parts) after real ones: the cab of the 1900s, the open tourer of the
1910s and the upright saloon of the 1920s, with wooden wheels, brass lamps and running boards.

Each stands on its own middle facing along u, v running to its right, at its true size: whoever
sets it down draws it MOTOR times that."""

import itertools

from railroads.ui.pixel.art.carriage_parts import cushion, first, hull, wrapped
from railroads.ui.pixel.art.figures import Man, Woman, child, man, woman
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Vec
from railroads.ui.pixel.art.motor_parts import (
    CHROME,
    DARK,
    GLASS,
    LAMP,
    TAIL,
    arch_over,
    disc,
    drum_lamp,
    mudguard,
    old_bonnet,
    plate,
    radiator,
    steering,
    wheels_at,
)
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import limb, loft, panel, sheen

BRASS = Paint((224, 184, 96))
NICKEL = Paint((200, 200, 196))
HOOD = Paint((66, 62, 62))
AT_THE_WHEEL: Vec = (0.36, -0.03, -0.20)


def chauffeur(s: Scene, look: int = 0) -> None:
    """Someone at the wheel in a cap and a dust coat."""
    k = look % 3
    man(
        s,
        Man(
            ((204, 186, 150), (96, 104, 124), (136, 96, 68))[k],
            (92, 86, 82),
            ("peaked", "cap", "cap")[k],
            ((92, 96, 112), (120, 100, 76), (150, 116, 80))[k],
            hair=("brown", "black", "red")[k],
            beard=k == 1,
            scarf=(None, (222, 212, 190), None)[k],
            right=AT_THE_WHEEL,
            left=AT_THE_WHEEL,
            seated=True,
        ),
    )


def motoring_lady(s: Scene, look: int = 0) -> None:
    """A lady out for a drive, her hat tied down with a veil."""
    k = look % 3
    woman(
        s,
        Woman(
            ((226, 206, 170), (150, 172, 196), (196, 112, 106))[k],
            "bell",
            hat=("wide", "cloche", "wide")[k],
            hat_colour=((238, 226, 200), (112, 136, 166), (238, 226, 206))[k],
            ribbon=((170, 140, 190), (232, 224, 206), (112, 48, 50))[k],
            shawl=((238, 232, 220), None, None)[k],
            hair=("brown", "fair", "black")[k],
            locks="bob" if k == 1 else "bun",
            right=(0.26, -0.10, -0.36),
            left=(0.26, -0.10, -0.36),
            seated=True,
        ),
    )


CABS: tuple[tuple[RGB, RGB], ...] = (
    ((186, 46, 42), (240, 196, 60)),
    ((54, 112, 84), (236, 222, 180)),
)


def motor_cab(s: Scene, look: int = 0) -> None:
    """A motor cab, after the Renault of 1908 that the taxis of Paris were: a bonnet like a coal
    scuttle before its radiator, the driver out in front under a canopy and the fare behind him in
    a carriage with a leather hood."""
    paint, wheels = CABS[look % len(CABS)]
    gloss, bright = sheen(s, paint, 0.65), Paint(wheels)
    black = sheen(s, (56, 54, 58), 0.6)
    wheels_at(s, (-1.16, 1.26), 0.78, 0.41, bright, 0.10, 0.80, BRASS, spokes=10)
    for side in (-1.0, 1.0):
        s.box((-1.50, 1.60), (side * 0.50 - 0.04, side * 0.50 + 0.04), (0.50, 0.60), bright)
        s.box((-0.62, 0.74), (side * 0.68 - 0.12, side * 0.68 + 0.12), (0.36, 0.40), DARK)
        # The wings, flat strips bent over the wheels and down to the running boards.
    mudguard(
        s, [(1.80, 0.60), *arch_over(1.26, 0.50, 28, 150), (0.60, 0.40)], (0.50, 0.84), black, 0.02
    )
    mudguard(s, [(-0.66, 0.42), *arch_over(-1.16, 0.50, 30, 160)], (0.58, 0.84), black, 0.02)
    old_bonnet(
        s,
        (
            (0.66, 0.37, 0.58, 1.16),
            (1.06, 0.36, 0.58, 1.12),
            (1.40, 0.31, 0.58, 0.94),
            (1.64, 0.25, 0.58, 0.70),
        ),
        gloss,
        (0.80, 1.20),
    )
    s.box((0.52, 0.68), (-0.46, 0.46), (0.58, 1.26), DARK, BRASS)
    for side in (-1.0, 1.0):
        s.box((0.50, 0.70), (side * 0.47 - 0.015, side * 0.47 + 0.015), (0.58, 1.27), BRASS)
        drum_lamp(s, (1.72, side * 0.40, 0.84), 0.12, BRASS, BRASS)
        disc(s, (0.72, side * 0.57, 1.16), 0.07, 1.0, LAMP, BRASS)
        s.box((0.58, 0.71), (side * 0.57 - 0.06, side * 0.57 + 0.06), (1.06, 1.26), BRASS)
    # The driver's seat, open at the sides, and the closed body behind it.
    s.box((-0.16, 0.50), (-0.60, 0.60), (0.58, 0.66), DARK)
    s.box((-0.16, 0.22), (-0.56, 0.56), (0.66, 0.96), Paint(paint).toned(0.9))
    cushion(s, (-0.14, 0.24), (-0.54, 0.54), (0.94, 1.06), Paint((96, 66, 52)))
    steering(s, 0.40, -0.26, 1.26)
    with s.placed(-0.02, -0.26, 1.06):
        chauffeur(s, look)
    half = 0.66
    stations: list[tuple[float, list[Flat]]] = [
        (u, [(0.40, low), (0.58, low + 0.06), (half, 1.00), (half, 1.36)])
        for u, low in ((-1.44, 0.86), (-1.30, 0.66), (-0.18, 0.58))
    ]
    hull(s, stations, gloss)
    for side in (-1.0, 1.0):
        out = side * half
        panel(
            s,
            [(-0.72, out, 1.36), (-0.18, out, 1.36), (-0.18, out, 2.06), (-0.72, out, 2.06)],
            first(gloss, (0, side, 0)),
            (0, side, 0),
        )
        pane = side * (half + 0.008)
        panel(
            s,
            [(-0.64, pane, 1.40), (-0.25, pane, 1.40), (-0.25, pane, 1.98), (-0.64, pane, 1.98)],
            Paint(GLASS),
            (0, side, 0),
        )
        gleam = [
            (-0.52, pane * 1.006, 1.40),
            (-0.42, pane * 1.006, 1.40),
            (-0.34, pane * 1.006, 1.98),
            (-0.44, pane * 1.006, 1.98),
        ]
        panel(s, gleam, Paint(GLASS).toned(1.35), (0, side, 0))
        hood = [
            (-1.46, out, 1.36),
            (-0.72, out, 1.36),
            (-0.72, out, 2.08),
            (-1.28, out, 2.08),
            (-1.46, out, 1.90),
        ]
        panel(s, hood, HOOD, (0, side, 0))
        with s.thin():
            s.bar((-1.36, pane, 1.56), (-0.80, pane, 1.94), 0.035, BRASS)
            s.bar((0.60, side * 0.58, 1.24), (0.60, side * 0.62, 2.08), 0.032, BRASS)
            s.bar((-1.44, pane, 1.36), (-0.18, pane, 1.36), 0.03, bright)
    wrapped(s, [(-1.46, 1.36), (-1.46, 1.90), (-1.28, 2.08)], half, HOOD)
    panel(
        s,
        [(-0.175, -half, 1.36), (-0.175, half, 1.36), (-0.175, half, 2.06), (-0.175, -half, 2.06)],
        Paint(GLASS).toned(1.1),
        (1, 0, 0),
    )
    s.box((-1.30, 0.74), (-half - 0.05, half + 0.05), (2.06, 2.13), Paint((166, 146, 112)))
    s.box((-1.86, -1.48), (-0.46, 0.46), (0.62, 1.04), Paint((110, 72, 50)))
    for v in (-0.26, 0.26):
        s.box((-1.87, -1.47), (v - 0.03, v + 0.03), (0.61, 1.05), DARK)


TOURERS: tuple[tuple[RGB, RGB, RGB], ...] = (
    ((58, 56, 62), (206, 180, 132), (238, 226, 196)),
    ((66, 112, 84), (222, 188, 92), (232, 220, 190)),
    ((170, 52, 46), (230, 206, 140), (236, 228, 208)),
    ((88, 122, 168), (236, 228, 206), (90, 72, 62)),
)


def tourer(s: Scene, look: int = 0) -> None:
    """An open tourer, after the Ford of 1912: brass radiator and lamps, an upright windscreen and
    the whole family in the open under their hats, the hood folded behind them."""
    k = look % len(TOURERS)
    paint, wheels, hood = TOURERS[k]
    gloss, black = sheen(s, paint, 0.65), sheen(s, (54, 52, 56), 0.6)
    wheels_at(s, (-1.22, 1.28), 0.80, 0.385, Paint(wheels), 0.09, 0.80, BRASS, spokes=10)
    for side in (-1.0, 1.0):
        s.box((-0.66, 0.72), (side * 0.70 - 0.13, side * 0.70 + 0.13), (0.36, 0.40), DARK)
        s.box((-1.40, 1.50), (side * 0.36 - 0.04, side * 0.36 + 0.04), (0.46, 0.56), DARK)
    mudguard(s, [*arch_over(1.28, 0.47, 8, 150), (0.66, 0.40)], (0.50, 0.84), black, 0.03)
    mudguard(s, [(-0.62, 0.40), *arch_over(-1.22, 0.47, 30, 172)], (0.52, 0.84), black, 0.03)
    old_bonnet(
        s,
        ((0.62, 0.40, 0.56, 1.16), (0.86, 0.32, 0.56, 1.12), (1.44, 0.25, 0.56, 1.06)),
        gloss,
        (0.90, 1.36),
    )
    radiator(s, 1.54, 0.27, (0.52, 1.12), BRASS)
    for side in (-1.0, 1.0):
        drum_lamp(s, (1.66, side * 0.42, 0.88), 0.12, BRASS, BRASS)
        disc(s, (0.72, side * 0.53, 1.04), 0.06, 1.0, LAMP, BRASS)
    # The tub, its back higher behind the second seat.
    stations: list[tuple[float, list[Flat]]] = [
        (u, [(half * 0.82, low), (half, low + 0.12), (half * 0.99, high)])
        for u, half, low, high in (
            (-1.50, 0.50, 0.84, 1.40),
            (-1.34, 0.60, 0.62, 1.38),
            (-0.80, 0.64, 0.54, 1.24),
            (-0.62, 0.64, 0.54, 1.16),
            (0.40, 0.60, 0.54, 1.14),
            (0.64, 0.44, 0.54, 1.18),
        )
    ]
    hull(s, stations, gloss, Paint((104, 74, 58)))
    leather = Paint((122, 78, 56))
    for seat, back in ((-0.22, -0.40), (-1.06, -1.28)):
        cushion(s, (seat - 0.18, seat + 0.26), (-0.52, 0.52), (0.86, 1.00), leather)
        cushion(s, (back - 0.08, back + 0.06), (-0.54, 0.54), (0.96, 1.36), leather)
    with s.thin():
        for side in (-1.0, 1.0):
            for u in (-0.70, -0.06):
                s.bar(
                    (u, side * 0.648, 0.60), (u, side * 0.636, 1.16), 0.016, Paint(paint).toned(0.5)
                )
            s.bar((0.58, side * 0.46, 1.14), (0.54, side * 0.48, 1.78), 0.028, BRASS)
        for z in (1.18, 1.48, 1.78):
            s.bar((0.57, -0.47, z), (0.55, 0.47, z), 0.026, BRASS)
    screen = [(0.575, -0.46, 1.18), (0.575, 0.46, 1.18), (0.55, 0.47, 1.77), (0.55, -0.47, 1.77)]
    panel(s, screen, Paint((158, 182, 196)), (1, 0, 0))
    panel(s, [(u - 0.006, v, z) for u, v, z in screen], Paint((146, 170, 186)), (-1, 0, 0))
    cloth = Paint(hood)
    for n, (u, z, thick) in enumerate(
        ((-1.54, 1.48, 0.10), (-1.66, 1.44, 0.10), (-1.77, 1.37, 0.08))
    ):
        limb(
            s,
            ((u, -0.62, z), (u, 0.62, z)),
            (thick, thick),
            cloth.toned(1.08 - 0.08 * n),
            8,
            ends=True,
        )
    steering(s, 0.30, -0.24, 1.26)
    with s.placed(-0.20, -0.25, 1.00):
        chauffeur(s, look + 1)
    with s.placed(-0.20, 0.25, 1.00):
        motoring_lady(s, look)
    with s.placed(-1.04, -0.24, 1.00):
        motoring_lady(s, look + 1)
    if k != 2:
        with s.placed(-1.04, 0.26, 1.00):

            def build(inner: Scene) -> None:
                man(
                    inner,
                    Man(
                        (84, 108, 152),
                        (90, 84, 80),
                        "cap",
                        (120, 104, 84),
                        hair="fair",
                        right=(0.2, 0.0, -0.4),
                        left=(0.2, 0.0, -0.4),
                        seated=True,
                    ),
                )

            child(s, build, 0.8)
    plate(s, -1.52, 0.70, -1.0)


# Each look of it: its colour below the waist and above it, its wheels and the cloth of its roof.
SALOONS_OF_THE_TWENTIES: tuple[tuple[RGB, RGB, RGB, RGB], ...] = (
    ((146, 50, 56), (66, 54, 58), (232, 214, 168), (186, 170, 138)),
    ((68, 96, 148), (58, 62, 78), (212, 196, 150), (126, 132, 148)),
    ((218, 200, 156), (112, 74, 58), (176, 62, 50), (140, 94, 68)),
    ((78, 124, 102), (56, 62, 60), (236, 226, 196), (204, 196, 172)),
    ((178, 128, 72), (96, 70, 54), (240, 226, 186), (214, 202, 170)),
)


def upright_saloon(s: Scene, look: int = 0) -> None:
    """A closed car of the late 1920s, as square as a cupboard: two colours parted at its waist, a
    peak over its windscreen, wings, running boards and its spare wheel behind."""
    paint, upper, wheels, cloth = SALOONS_OF_THE_TWENTIES[look % len(SALOONS_OF_THE_TWENTIES)]
    gloss, dark = sheen(s, paint, 0.65), sheen(s, upper, 0.6)
    wing = sheen(s, (48, 47, 52), 0.65)
    wheels_at(s, (-1.28, 1.36), 0.82, 0.37, Paint(wheels), 0.13, 0.70, CHROME, spokes=12)
    mudguard(
        s,
        [
            (1.86, 0.46),
            (1.82, 0.64),
            (1.64, 0.80),
            (1.38, 0.86),
            (1.10, 0.78),
            (0.86, 0.58),
            (0.66, 0.40),
        ],
        (0.42, 0.86),
        wing,
        0.06,
    )
    mudguard(
        s,
        [(-0.72, 0.40), (-0.86, 0.64), (-1.06, 0.80), (-1.32, 0.85), (-1.58, 0.78), (-1.80, 0.56)],
        (0.60, 0.86),
        wing,
        0.06,
    )
    for side in (-1.0, 1.0):
        s.box((-0.74, 0.68), (side * 0.74 - 0.12, side * 0.74 + 0.12), (0.34, 0.39), DARK)
    old_bonnet(
        s,
        ((0.60, 0.50, 0.50, 1.22), (0.90, 0.40, 0.50, 1.18), (1.56, 0.29, 0.50, 1.12)),
        gloss,
        (0.96, 1.46),
    )
    radiator(s, 1.66, 0.31, (0.48, 1.17), NICKEL)
    half, waist, eaves = 0.70, 1.20, 1.74
    stations: list[tuple[float, list[Flat]]] = [
        (u, [(h * 0.84, low), (h, low + 0.10), (h, waist)])
        for u, h, low in (
            (-1.72, 0.58, 0.62),
            (-1.56, 0.67, 0.50),
            (-1.20, half, 0.46),
            (0.46, half, 0.46),
            (0.62, 0.64, 0.46),
        )
    ]
    hull(s, stations, gloss)
    plan = [(0.56, 0.62), (0.46, half), (-1.30, half), (-1.56, 0.64), (-1.64, 0.40)]
    s.thing()
    for side in (-1.0, 1.0):
        for (u0, v0), (u1, v1) in itertools.pairwise(plan):
            way = (v1 - v0, (u0 - u1), 0.0) if u0 > u1 else (v0 - v1, u1 - u0, 0.0)
            way = (way[0] if u0 < 0.5 else 0.3, side * abs(way[1]), 0.0)
            wall = [
                (u0, side * v0, waist),
                (u1, side * v1, waist),
                (u1 + 0.01, side * v1 * 0.97, eaves),
                (u0 - 0.01, side * v0 * 0.97, eaves),
            ]
            panel(s, wall, first(dark, (0.0, side, 0.0)), way)
        for a, b in ((-1.22, -0.92), (-0.82, -0.18), (-0.08, 0.40)):

            def spot(u: float, z: float, off: float, side: float = side) -> Vec:
                share = (z - waist) / (eaves - waist)
                return u, side * (half * (1 - 0.03 * share) + off), z

            panel(
                s,
                [
                    spot(a, 1.27, 0.010),
                    spot(b, 1.27, 0.010),
                    spot(b, 1.68, 0.010),
                    spot(a, 1.68, 0.010),
                ],
                Paint(GLASS),
                (0, side, 0),
            )
            m = a + (b - a) * 0.3
            panel(
                s,
                [
                    spot(m, 1.27, 0.014),
                    spot(m + 0.10, 1.27, 0.014),
                    spot(m + 0.19, 1.68, 0.014),
                    spot(m + 0.09, 1.68, 0.014),
                ],
                Paint(GLASS).toned(1.35),
                (0, side, 0),
            )
        with s.thin():
            s.bar((-1.56, side * 0.70, waist), (0.56, side * 0.70, waist), 0.03, Paint(wheels))
            for u in (-0.87, -0.13):
                s.bar(
                    (u, side * (half + 0.004), 0.52),
                    (u, side * (half + 0.004), waist),
                    0.016,
                    Paint(paint).toned(0.5),
                )
            s.bar((-0.30, side * 0.72, 1.12), (-0.20, side * 0.72, 1.12), 0.03, NICKEL)
        drum_lamp(s, (1.74, side * 0.48, 0.90), 0.13, NICKEL)
        disc(s, (-1.80, side * 0.62, 0.66), 0.05, -1.0, TAIL, None)
    back = [
        (-1.64, -0.40, waist),
        (-1.64, 0.40, waist),
        (-1.63, 0.39, eaves),
        (-1.63, -0.39, eaves),
    ]
    panel(s, back, first(dark, (-1, 0, 0)), (-1, 0, 0))
    panel(
        s,
        [(-1.65, -0.26, 1.36), (-1.65, 0.26, 1.36), (-1.645, 0.26, 1.62), (-1.645, -0.26, 1.62)],
        Paint(GLASS),
        (-1, 0, 0),
    )
    front = [(0.56, -0.62, waist), (0.56, 0.62, waist), (0.53, 0.60, eaves), (0.53, -0.60, eaves)]
    panel(s, front, first(dark, (1, 0, 0)), (1, 0, 0))
    panel(
        s,
        [(0.57, -0.55, 1.26), (0.57, 0.55, 1.26), (0.54, 0.54, 1.68), (0.54, -0.54, 1.68)],
        Paint(GLASS).toned(1.15),
        (1, 0, 0),
    )
    panel(
        s,
        [(0.574, -0.28, 1.26), (0.574, -0.06, 1.26), (0.544, 0.14, 1.68), (0.544, -0.08, 1.68)],
        Paint(GLASS).toned(1.5),
        (1, 0, 0),
    )
    top = [(0.60, 0.62), (0.46, 0.71), (-1.32, 0.71), (-1.58, 0.65), (-1.68, 0.40)]
    roofs = []
    for share, z in ((1.0, eaves), (1.0, eaves + 0.05), (0.90, eaves + 0.11), (0.55, eaves + 0.14)):
        ring = [(u if u < 0.5 else 0.5 + 0.12 * share, v * share) for u, v in top]
        roofs.append([*((u, v, z) for u, v in ring), *((u, -v, z) for u, v in reversed(ring))])
    loft(s, roofs, Paint(cloth), (None, Paint(cloth).toned(1.04)))
    visor = [
        (0.56, -0.60, eaves),
        (0.56, 0.60, eaves),
        (0.78, 0.58, eaves - 0.08),
        (0.78, -0.58, eaves - 0.08),
    ]
    panel(s, visor, HOOD, (0.3, 0, 1))
    panel(s, visor, HOOD.toned(0.6), (-0.3, 0, -1))
    spare: Vec = (-1.86, 0.0, 0.82)
    for far, off, colour in ((0.34, 0.0, DARK), (0.22, 0.010, Paint(wheels)), (0.07, 0.02, NICKEL)):
        disc(s, (spare[0] - off, spare[1], spare[2]), far, -1.0, colour, colour)
    s.box((-1.86, -1.70), (-0.24, 0.24), (0.60, 1.04), DARK)
    for way, u in ((1.0, 1.96), (-1.0, -1.98)):
        for z in (0.46, 0.55):
            s.bar((u, -0.78, z), (u, 0.78, z), 0.03, NICKEL, 0.05)
        for side in (-0.4, 0.4):
            s.bar((u, side, 0.50), (u - way * 0.30, side, 0.50), 0.04, DARK)
    plate(s, 1.98, 0.36, 1.0)
    plate(s, -1.99, 0.36, -1.0)
