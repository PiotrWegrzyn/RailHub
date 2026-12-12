"""Vans, lorries and tractors along the roads as lit models in metres
(railroads.ui.pixel.art.motor_parts) after real ones of their years: what carried the goods of
villages and towns from the 1910s to today.

Each stands on its own middle facing along u, v running to its right, at its true size: whoever
sets it down draws it MOTOR times that."""

import itertools
import math
import random
from collections.abc import Sequence

from railroads.ui.pixel.art.carriage_parts import BRASS, cushion, first, wrapped
from railroads.ui.pixel.art.carts import cask
from railroads.ui.pixel.art.early_motors import chauffeur
from railroads.ui.pixel.art.figures import Man, man
from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.motor_parts import (
    AMBER,
    BROW,
    CHROME,
    CROWN,
    DARK,
    FLANK,
    GLASS,
    LAMP,
    RUBBER,
    TAIL,
    Shape,
    arch_over,
    bumper,
    disc,
    drum_lamp,
    glazed,
    grille,
    mudguard,
    old_bonnet,
    on_wheels,
    plate,
    pressed,
    radiator,
    square_lamp,
    steering,
    wheels_at,
)
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_animals import dog
from railroads.ui.pixel.art.street_parts import (
    barrel,
    egg,
    lettered,
    limb,
    loft,
    oval,
    panel,
    sheen,
    sheet,
    tyred,
    unit,
)

# The lorries and vans of the 1910s to 50s.

TILT = Paint((196, 186, 156), Stuff.CANVAS)


def _crates(s: Scene, at: Sequence[tuple[float, float]], z: float, goods: Sequence[RGB]) -> None:
    """Crates of fruit, bottles or whatever comes in two colours, side by side."""
    wood = Paint((196, 156, 100), Stuff.PLANKS, 0.12)
    for n, (u, v) in enumerate(at):
        with s.placed(u, v, z):
            s.box((-0.30, 0.30), (-0.24, 0.24), (0.0, 0.26), wood.toned(0.94 + 0.05 * (n % 3)))
            for k in range(6):
                colour = Paint(goods[(n + k) % len(goods)])
                spot: Vec = (-0.20 + 0.20 * (k % 3), -0.11 + 0.22 * (k // 3), 0.27)
                egg(s, spot, (0.11, 0.11, 0.07), colour, 7, 4)


OLD_LORRIES: tuple[tuple[RGB, RGB], ...] = (
    ((62, 106, 78), (206, 66, 52)),
    ((62, 84, 130), (236, 206, 120)),
    ((158, 52, 46), (238, 214, 140)),
)


def old_lorry(s: Scene, look: int = 0) -> None:
    """A lorry of the 1910s and 20s: solid tyres on spoked wheels, the driver under a roof with
    nothing at his sides, and barrels, sacks or furniture on the open bed behind him."""
    k = look % len(OLD_LORRIES)
    paint, wheels = OLD_LORRIES[k]
    gloss, plain, rim = sheen(s, paint, 0.55), Paint(paint), Paint(wheels)
    black = sheen(s, (54, 53, 57), 0.5)
    for side in (-1.0, 1.0):
        s.box((-2.50, 2.10), (side * 0.40 - 0.05, side * 0.40 + 0.05), (0.60, 0.76), DARK)
    wheels_at(s, (1.60,), 0.84, 0.42, rim, 0.13, 0.80, rim, spokes=10)
    wheels_at(s, (-1.45,), 0.92, 0.47, rim, 0.22, 0.80, rim, spokes=12)
    mudguard(s, [*arch_over(1.60, 0.50, 18, 152), (0.98, 0.56)], (0.46, 0.88), black, 0.02)
    old_bonnet(
        s,
        ((1.06, 0.40, 0.70, 1.42), (1.40, 0.36, 0.70, 1.38), (2.04, 0.32, 0.70, 1.32)),
        gloss,
        (1.22, 1.92),
    )
    radiator(s, 2.16, 0.36, (0.66, 1.40), BRASS)
    for side in (-1.0, 1.0):
        drum_lamp(s, (2.20, side * 0.52, 1.02), 0.12, BRASS, BRASS)
    # The cab: a scuttle, a seat, a back with a window in it and a roof on four posts.
    s.box((0.92, 1.08), (-0.66, 0.66), (0.76, 1.44), plain)
    s.box((0.02, 0.96), (-0.72, 0.72), (0.74, 0.80), DARK)
    s.box((0.04, 0.50), (-0.64, 0.64), (0.80, 1.12), plain.toned(0.9))
    cushion(s, (0.06, 0.52), (-0.62, 0.62), (1.12, 1.22), Paint((98, 66, 52)))
    s.box((-0.06, 0.02), (-0.74, 0.74), (0.76, 2.18), plain)
    for side in (-1.0, 1.0):
        s.bar((1.02, side * 0.64, 1.44), (0.96, side * 0.70, 2.18), 0.05, plain)
        quarter = [
            (0.0, side * 0.74, 0.78),
            (0.50, side * 0.74, 0.78),
            (0.30, side * 0.74, 1.34),
            (0.0, side * 0.74, 1.50),
        ]
        panel(s, quarter, first(gloss, (0, side, 0)), (0, side, 0))
        panel(s, [(u, v * 0.96, z) for u, v, z in quarter], plain.toned(0.7), (0, -side, 0))
    screen = [(1.04, -0.60, 1.50), (1.04, 0.60, 1.50), (0.98, 0.62, 2.10), (0.98, -0.62, 2.10)]
    panel(s, screen, Paint((158, 180, 192)), (1, 0, 0))
    panel(s, [(u - 0.01, v, z) for u, v, z in screen], Paint((146, 168, 182)), (-1, 0, 0))
    s.box((-0.16, 1.20), (-0.80, 0.80), (2.18, 2.26), plain.toned(0.92), plain.toned(1.05))
    steering(s, 0.72, -0.30, 1.46)
    with s.placed(0.22, -0.30, 1.22):
        chauffeur(s, k)
    s.box(
        (-2.80, -0.10),
        (-0.98, 0.98),
        (0.98, 1.06),
        Paint((166, 126, 82), Stuff.PLANKS, 0.2),
        ends=plain,
    )
    for side in (-1.0, 1.0):
        s.box((-2.80, -0.10), (side * 0.98 - 0.03, side * 0.98 + 0.03), (0.94, 1.30), plain)
        s.box((-2.82, -0.08), (side * 1.015 - 0.008, side * 1.015 + 0.008), (1.24, 1.30), rim)
    s.box((-2.83, -2.77), (-0.98, 0.98), (0.96, 1.30), plain)
    if k == 0:
        staves = Paint((188, 132, 80), Stuff.BOARDS, 0.12)
        for row in range(4):
            for side in (-0.46, 0.46):
                cask(
                    s,
                    (-2.44 + 0.66 * row, side, 1.40),
                    0.32,
                    0.82,
                    staves.toned(0.95 + 0.05 * (row % 2)),
                    90,
                )
        for row in range(3):
            cask(s, (-2.11 + 0.66 * row, 0.0, 1.95), 0.32, 0.82, staves, 90)
    elif k == 1:
        jute = Paint((206, 184, 138), Stuff.CANVAS)
        for row in range(5):
            for place in range(3):
                u, v = -2.50 + 0.52 * row, -0.58 + 0.58 * place
                tall = 0.60 + 0.06 * ((row * 2 + place) % 3)
                levels = [
                    (1.06, u, 0.20, 0.24),
                    (1.06 + tall * 0.5, u, 0.23, 0.26),
                    (1.06 + tall, u, 0.12, 0.15),
                ]
                oval(
                    s,
                    levels,
                    jute.toned(0.94 + 0.05 * ((row + place) % 3)),
                    9,
                    (None, jute),
                    aside=v,
                )
    else:
        _furniture(s, 1.06)


def _furniture(s: Scene, z: float) -> None:
    """A household's goods on their way to a new home."""
    wood, dark = Paint((164, 108, 66), Stuff.TIMBER), Paint((112, 72, 48), Stuff.TIMBER)
    s.box((-2.66, -2.02), (-0.84, 0.16), (z, z + 1.36), dark, dark.toned(1.15))
    s.box((-2.01, -1.98), (-0.80, -0.36), (z + 0.08, z + 1.28), wood)
    s.box((-2.01, -1.98), (-0.32, 0.12), (z + 0.08, z + 1.28), wood)
    s.box((-2.60, -2.0), (0.28, 0.86), (z, z + 0.62), wood)
    cover = Paint((176, 72, 64))
    s.box((-1.72, -0.62), (-0.80, -0.14), (z, z + 0.42), cover)
    s.box((-1.72, -0.62), (-0.92, -0.74), (z, z + 0.86), cover.toned(1.1))
    for u in (-1.72, -0.70):
        s.box((u, u + 0.16), (-0.82, -0.12), (z, z + 0.58), cover.toned(0.95))
    s.box((-1.70, -0.60), (0.20, 0.84), (z + 0.62, z + 0.70), wood)
    for u in (-1.64, -0.66):
        for v in (0.26, 0.78):
            s.bar((u, v, z), (u, v, z + 0.64), 0.06, wood)
    s.box((-1.36, -0.96), (0.36, 0.72), (z + 0.70, z + 1.0), Paint((208, 178, 118)))
    s.lathe(
        [(z + 0.70, 0.10), (z + 0.86, 0.06), (z + 1.14, 0.17)],
        Paint((224, 196, 120)),
        None,
        (-0.76, 0.52),
        9,
    )


_PICKUP_FRONT: tuple[Flat, ...] = (
    (0.78, 1.28),
    (1.30, 1.22),
    (1.90, 1.12),
    (2.24, 0.96),
    (2.32, 0.80),
)
PICKUP = Shape(
    top=(
        (-0.46, 1.10),
        (-0.44, 1.62),
        (-0.26, 1.84),
        (0.10, 1.90),
        (0.42, 1.84),
        *_PICKUP_FRONT,
    ),
    waist=((-0.46, 1.04), (-0.30, 1.16), (0.76, 1.18), (1.40, 1.04), (2.32, 0.76)),
    sill=((-0.46, 0.48), (2.32, 0.50)),
    side=((-0.46, 0.80), (0.60, 0.82), (0.86, 0.72), (1.50, 0.56), (2.10, 0.46), (2.32, 0.36)),
    roof=((-0.46, 0.60), (-0.20, 0.64), (0.42, 0.62), (0.78, 0.66), (1.50, 0.44), (2.32, 0.28)),
    edge=0.11,
)
PICKUPS: tuple[RGB, ...] = ((104, 158, 140), (186, 60, 50), (206, 178, 118))


def pickup(s: Scene, look: int = 0) -> None:
    """A pickup of the late 1940s and 50s, after the Chevrolet of 1947: round wings, a five-barred
    grille and a short bed with apples, hay and a dog, or planks in it."""
    k = look % len(PICKUPS)
    colour = PICKUPS[k]
    coat, plain = sheen(s, colour, 0.7), Paint(colour)
    with s.placed(0.10):
        wheels_at(s, (-1.48, 1.52), 0.90, 0.37, Paint((232, 226, 208)), 0.17, 0.62, CHROME)
        skin = pressed(s, PICKUP, coat)
        glazed(s, skin, ((-0.16, 0.54),), (0.47, 0.73), share=(0.06, 0.86))
        skin.patch(s, (-0.42, -0.30), (CROWN + 0.10, CROWN + 1.0), Paint(GLASS))
        front = [(2.36, 0.56), (2.34, 0.78), (2.16, 0.94), (1.84, 1.00), (1.50, 0.98), (1.18, 0.84)]
        mudguard(s, [*front, (0.94, 0.60), (0.84, 0.46)], (0.40, 0.93), coat, 0.10, 0.10)
        rear = [(-0.94, 0.50), (-1.06, 0.74), (-1.28, 0.88), (-1.52, 0.92), (-1.78, 0.84)]
        mudguard(s, [*rear, (-1.98, 0.66), (-2.06, 0.48)], (0.74, 0.96), coat, 0.07, 0.06)
        seam = plain.toned(0.5)
        for u in (-0.36, 0.68):
            skin.line(s, ((u, 0.4), (u, 3.0)), 0.016, seam)
        for side in (-1.0, 1.0):
            s.box((-0.90, 0.86), (side * 0.84 - 0.08, side * 0.84 + 0.08), (0.42, 0.47), DARK)
            egg(s, (2.20, side * 0.68, 0.86), (0.12, 0.14, 0.14), coat, 10, 6)
            disc(s, (2.325, side * 0.68, 0.87), 0.115, 1.0, LAMP)
            with s.thin():
                s.bar((-0.14, side * 0.835, 1.04), (-0.26, side * 0.835, 1.04), 0.03, CHROME)
        s.face(
            [(2.33, -0.50, 0.50), (2.33, 0.50, 0.50), (2.33, 0.46, 0.82), (2.33, -0.46, 0.82)],
            DARK,
            (1, 0, 0),
        )
        for n in range(4):
            z = 0.53 + 0.075 * n
            s.bar((2.35, -0.56, z), (2.35, 0.56, z), 0.04, CHROME)
        # The bed behind the cab.
        planks = Paint((166, 126, 82), Stuff.PLANKS, 0.16)
        s.box((-2.50, -0.52), (-0.74, 0.74), (0.66, 0.72), planks, ends=plain)
        for side in (-1.0, 1.0):
            s.box((-2.50, -0.52), (side * 0.74 - 0.03, side * 0.74 + 0.03), (0.60, 1.14), plain)
            s.box(
                (-2.50, -0.52),
                (side * 0.76 - 0.05, side * 0.76 + 0.05),
                (1.11, 1.15),
                plain.toned(1.1),
            )
            disc(s, (-2.545, side * 0.70, 0.84), 0.05, -1.0, TAIL)
        s.box((-2.54, -2.48), (-0.74, 0.74), (0.62, 1.12), plain)
        s.box((-0.56, -0.50), (-0.74, 0.74), (0.62, 1.14), plain)
        if k == 0:
            apples: tuple[RGB, ...] = ((190, 46, 38), (204, 72, 44), (176, 178, 70))
            _crates(
                s,
                [(-2.14 + 0.62 * (n % 3), -0.48 + 0.48 * (n // 3)) for n in range(9)],
                0.72,
                apples,
            )
            _crates(
                s,
                [(-1.84 + 0.62 * (n % 2), -0.24 + 0.48 * (n // 2)) for n in range(4)],
                0.98,
                apples,
            )
        elif k == 1:
            bale = Paint((206, 182, 112), Stuff.HAY)
            for n, (u, v) in enumerate(((-2.06, -0.36), (-2.06, 0.36), (-1.10, -0.36))):
                with s.placed(u, v, 0.72):
                    s.box(
                        (-0.44, 0.44), (-0.33, 0.33), (0.0, 0.42), bale.toned(0.95 + 0.05 * (n % 2))
                    )
            with s.placed(-2.0, 0.0, 1.14):
                s.box((-0.44, 0.44), (-0.33, 0.33), (0.0, 0.42), bale)
            with s.placed(-1.06, 0.34, 0.72, 180):
                dog(s, "collie", trotting=False)
        else:
            for n in range(5):
                for row in range(2):
                    v = -0.52 + 0.26 * n
                    plank = Paint((212, 172, 114)).toned(0.93 + 0.04 * ((n + row) % 3))
                    s.box(
                        (-3.05 + 0.1 * (n % 2), -0.58),
                        (v - 0.11, v + 0.11),
                        (1.15 + 0.07 * row, 1.21 + 0.07 * row),
                        plank,
                    )
            s.box((-2.98, -2.94), (-0.10, 0.10), (1.18, 1.32), Paint((206, 46, 40)))
        bumper(s, 2.48, 0.92, 0.44, 1.0, thick=0.05, wrap=0.2)
        plate(s, -2.55, 0.74, -1.0)


LORRY = Shape(
    top=(
        (0.56, 1.30),
        (0.58, 1.96),
        (0.74, 2.16),
        (1.10, 2.22),
        (1.46, 2.14),
        (1.74, 1.54),
        (2.30, 1.46),
        (2.80, 1.34),
        (3.06, 1.16),
        (3.14, 0.98),
    ),
    waist=((0.56, 1.24), (0.70, 1.42), (1.72, 1.44), (2.40, 1.26), (3.14, 0.92)),
    sill=((0.56, 0.62), (3.14, 0.62)),
    side=((0.56, 0.92), (1.50, 0.94), (1.80, 0.82), (2.40, 0.64), (2.96, 0.52), (3.14, 0.42)),
    roof=((0.56, 0.72), (0.80, 0.76), (1.46, 0.72), (1.74, 0.76), (2.40, 0.50), (3.14, 0.32)),
    edge=0.12,
)
LORRIES: tuple[RGB, ...] = ((74, 108, 84), (70, 98, 146), (190, 92, 50))


def lorry(s: Scene, look: int = 0) -> None:
    """A lorry of the late 1940s and 50s with its bonnet before it: milk churns for the dairy,
    bricks, or a load under its canvas."""
    k = look % len(LORRIES)
    colour = LORRIES[k]
    coat, plain = sheen(s, colour, 0.6), Paint(colour)
    for side in (-1.0, 1.0):
        s.box((-3.10, 2.90), (side * 0.42 - 0.06, side * 0.42 + 0.06), (0.62, 0.82), DARK)
    wheels_at(s, (2.14,), 1.04, 0.46, Paint((226, 218, 198)), 0.22, 0.58, CHROME)
    wheels_at(s, (-1.70,), 1.10, 0.46, Paint((226, 218, 198)), 0.36, 0.58, DARK)
    skin = pressed(s, LORRY, coat)
    glazed(s, skin, ((0.86, 1.50),), (1.50, 1.70), share=(0.08, 0.86))
    skin.patch(s, (0.60, 0.70), (CROWN + 0.10, CROWN + 1.0), Paint(GLASS))
    front = [(3.02, 0.66), (2.98, 0.90), (2.80, 1.10), (2.48, 1.20), (2.14, 1.20), (1.82, 1.06)]
    mudguard(s, [*front, (1.56, 0.82), (1.44, 0.60)], (0.50, 1.08), coat, 0.09, 0.10)
    for u in (0.64, 1.64):
        skin.line(s, ((u, 0.3), (u, 3.0)), 0.018, plain.toned(0.5))
    for side in (-1.0, 1.0):
        s.box((0.70, 1.50), (side * 1.0 - 0.09, side * 1.0 + 0.09), (0.50, 0.56), DARK)
        drum_lamp(s, (3.06, side * 0.70, 1.04), 0.14, coat)
    s.face(
        [(3.15, -0.40, 0.66), (3.15, 0.40, 0.66), (3.15, 0.40, 1.04), (3.15, -0.40, 1.04)],
        DARK,
        (1, 0, 0),
    )
    with s.thin():
        for n in range(9):
            v = -0.36 + 0.09 * n
            s.bar((3.165, v, 0.68), (3.165, v, 1.02), 0.026, CHROME)
    s.box((3.20, 3.28), (-1.0, 1.0), (0.54, 0.70), plain.toned(0.8))
    # The bed and what is on it.
    planks = Paint((162, 122, 80), Stuff.PLANKS, 0.2)
    s.box((-3.20, 0.42), (-1.10, 1.10), (0.98, 1.08), planks, ends=plain)
    for side in (-1.0, 1.0):
        s.box((-3.20, 0.42), (side * 1.10 - 0.03, side * 1.10 + 0.03), (0.94, 1.46), plain)
        for u in (-3.16, -2.0, -0.80, 0.38):
            s.box(
                (u - 0.04, u + 0.04),
                (side * 1.14 - 0.02, side * 1.14 + 0.02),
                (0.92, 1.50),
                plain.toned(0.75),
            )
        disc(s, (-3.245, side * 0.92, 0.90), 0.06, -1.0, TAIL)
    for u in (-3.22, 0.40):
        s.box((u - 0.03, u + 0.03), (-1.10, 1.10), (0.94, 1.46), plain)
    if k == 0:
        churn = Paint((196, 200, 204))
        for row in range(7):
            for place in range(4):
                if (row * 3 + place * 5) % 11 == 0:
                    continue
                u, v = -2.94 + 0.48 * row, -0.80 + 0.53 * place
                profile = [
                    (1.08, 0.18),
                    (1.56, 0.18),
                    (1.70, 0.10),
                    (1.80, 0.10),
                    (1.82, 0.14),
                    (1.88, 0.14),
                ]
                s.lathe(
                    profile,
                    churn.toned(0.95 + 0.04 * ((row + place) % 3)),
                    churn.toned(1.12),
                    (u, v),
                    10,
                )
    elif k == 1:
        brick = Paint((178, 84, 60), Stuff.BRICK)
        for n, (u, high) in enumerate(((-2.56, 0.74), (-1.40, 0.90), (-0.24, 0.66))):
            for side in (-0.53, 0.53):
                tall = high - 0.12 * ((n + (side > 0)) % 2)
                s.box(
                    (u - 0.50, u + 0.50),
                    (side - 0.45, side + 0.45),
                    (1.08, 1.08 + tall),
                    brick,
                    brick.toned(1.12),
                )
    else:
        hoops = [
            (-1.10, 1.44),
            (-1.08, 2.10),
            (-0.84, 2.48),
            (0.0, 2.62),
            (0.84, 2.48),
            (1.08, 2.10),
            (1.10, 1.44),
        ]
        ribs = [
            [(u, v, z - (0.05 if n % 2 else 0.0)) for v, z in hoops]
            for n, u in enumerate((-3.20, -2.48, -1.76, -1.04, -0.32, 0.40))
        ]
        loft(s, ribs, lambda i, j, way: TILT.toned(0.94 + 0.05 * ((i + j) % 3)), closed=False)
        for rib, way in ((ribs[0], -1.0), (ribs[-1], 1.0)):
            panel(s, rib, TILT.toned(0.92), (way, 0, 0))
        panel(
            s,
            [(-3.21, -0.46, 1.48), (-3.21, 0.46, 1.48), (-3.21, 0.40, 2.30), (-3.21, -0.40, 2.30)],
            DARK.toned(1.3),
            (-1, 0, 0),
        )
    plate(s, 3.285, 0.62, 1.0)
    plate(s, -3.25, 0.80, -1.0)


CORRUGATED: tuple[tuple[RGB, str, RGB], ...] = (
    ((168, 176, 178), "FLOWERS", (170, 60, 90)),
    ((96, 128, 150), "BAKERY", (240, 226, 182)),
    ((214, 196, 150), "CHEESE", (152, 62, 44)),
)


def corrugated_van(s: Scene, look: int = 0) -> None:
    """A tradesman's van of 1947 on, after the Citroen H: a box of ribbed sheet with a nose like a
    pig's, its back hung low between the wheels."""
    k = look % len(CORRUGATED)
    colour, word, ink = CORRUGATED[k]
    coat, plain = sheen(s, colour, 0.35), Paint(colour)
    shape = Shape(
        top=(
            (-2.08, 2.10),
            (-1.96, 2.20),
            (0.96, 2.20),
            (1.16, 2.12),
            (1.42, 1.36),
            (1.96, 1.22),
            (2.10, 1.10),
        ),
        waist=((-2.08, 1.24), (1.36, 1.24), (1.80, 1.06), (2.10, 0.96)),
        sill=((-2.08, 0.34), (2.10, 0.40)),
        side=((-2.08, 0.92), (-1.96, 0.96), (1.20, 0.96), (1.46, 0.88), (2.10, 0.70)),
        roof=((-2.08, 0.82), (1.10, 0.82), (1.42, 0.66), (2.10, 0.50)),
        edge=0.14,
        tucked=0.03,
    )
    skin = pressed(s, shape, coat)
    glazed(s, skin, ((0.50, 1.18),), (1.19, 1.39), share=(0.08, 0.72))
    on_wheels(s, shape, (-1.26, 1.36), 0.35, Paint((226, 220, 202)), 0.16, CHROME, 0.60, 1.16)
    rib = plain.toned(0.74)
    for level in (1.35, 1.75, 2.15, 2.55, 2.95, 3.20, 3.80):
        if level < 3.0:
            skin.line(s, ((-2.02, level), (0.92, level)), 0.018, rib)
            skin.line(s, ((1.76, min(level, 2.8)), (2.06, min(level, 2.8))), 0.018, rib)
        else:
            skin.line(s, ((-2.02, level), (0.42, level)), 0.018, rib)
    for n in range(9):
        across_roof = [
            skin.at(-1.80 + 0.32 * n, BROW + 0.2 + 1.8 * t, 0.012) for t in (0.0, 0.5, 1.0)
        ]
        with s.thin():
            for side in (-1.0, 1.0):
                for a, b in itertools.pairwise(across_roof):
                    s.bar((a[0], side * a[1], a[2]), (b[0], side * b[1], b[2]), 0.018, rib)
    for side in (-1.0, 1.0):
        sign = [
            (-1.74, side * 0.985, 1.34),
            (0.34, side * 0.985, 1.34),
            (0.34, side * 0.945, 1.78),
            (-1.74, side * 0.945, 1.78),
        ]
        panel(s, sign, plain.toned(1.06) if k != 1 else plain, (0, side, 0))
        lettered(
            s,
            word,
            (-0.70, side * 0.972, 1.56),
            (side, 0, 0),
            (0, -side * 0.09, 0.996),
            (0.25, 0.30),
            Paint(ink),
            0.012,
        )
        for u in (0.46, 1.24):
            skin.line(s, ((u, 0.4), (u, 3.0)), 0.016, plain.toned(0.5))
        drum_lamp(s, (2.10, side * 0.72, 0.90), 0.13, coat)
        s.box((-2.12, -2.07), (side * 0.80 - 0.05, side * 0.80 + 0.05), (0.60, 0.74), TAIL)
    panel(
        s,
        [(2.11, -0.46, 0.50), (2.11, 0.46, 0.50), (2.11, 0.40, 1.04), (2.11, -0.40, 1.04)],
        DARK,
        (1, 0, 0),
    )
    with s.thin():
        for n in range(6):
            z = 0.55 + 0.09 * n
            s.bar((2.12, -0.42, z), (2.12, 0.42, z), 0.022, plain.toned(1.1))
        for side in (-1.0, 1.0):
            s.bar((2.13, side * 0.30, 0.58), (2.13, 0.0, 0.84), 0.04, CHROME)
            s.bar((2.13, side * 0.30, 0.72), (2.13, 0.0, 0.98), 0.04, CHROME)
    panel(
        s,
        [(-2.09, -0.02, 0.40), (-2.09, 0.02, 0.40), (-2.09, 0.02, 2.04), (-2.09, -0.02, 2.04)],
        plain.toned(0.5),
        (-1, 0, 0),
    )
    for side in (-0.40, 0.40):
        glass = [
            (-2.092, side - 0.22, 1.50),
            (-2.092, side + 0.22, 1.50),
            (-2.092, side + 0.22, 1.86),
            (-2.092, side - 0.22, 1.86),
        ]
        panel(s, glass, Paint(GLASS), (-1, 0, 0))
    bumper(s, 2.24, 0.82, 0.46, 1.0, Paint((206, 202, 190)), 0.045, 0.2)
    plate(s, -2.095, 0.80, -1.0)


# The van and the tractor of the 1950s and 60s.

SPLIT_VANS: tuple[tuple[RGB, RGB, str, RGB], ...] = (
    ((178, 60, 46), (236, 230, 214), "", (0, 0, 0)),
    ((92, 138, 128), (236, 230, 214), "", (0, 0, 0)),
    ((232, 222, 196), (232, 222, 196), "BREAD", (150, 60, 40)),
    ((58, 92, 138), (58, 92, 138), "MILK", (238, 236, 226)),
)


def van(s: Scene, look: int = 0) -> None:
    """The box on wheels of the 1950s and 60s with its engine behind, as a bus for eight or a
    tradesman's van: two colours parted by a moulding that comes to a point on its nose."""
    low, high, word, ink = SPLIT_VANS[look % len(SPLIT_VANS)]
    waist = 1.02
    upper, under = sheen(s, high, 0.55), sheen(s, low, 0.6)
    outline = (
        (-2.13, 0.42, 1.62, 0.70),
        (-2.07, 0.30, 1.72, 0.79),
        (-1.80, 0.27, 1.80, 0.845),
        (-0.60, 0.26, 1.82, 0.86),
        (0.80, 0.26, 1.82, 0.86),
        (1.55, 0.28, 1.80, 0.85),
        (1.80, 0.30, 1.74, 0.835),
        (1.94, 0.34, 1.56, 0.80),
        (2.06, 0.40, 1.16, 0.75),
        (2.12, 0.48, 0.96, 0.68),
    )
    sections = []
    for u, sill, top, wide in outline:
        half = [
            (wide * 0.84, sill),
            (wide * 0.97, sill + 0.10),
            (wide, sill + (waist - sill) * 0.7),
            (wide * 0.995, waist),
            (wide * 0.965, waist + (top - waist) * 0.55),
            (wide * 0.91, top - 0.02),
            (wide * 0.78, top + 0.06),
            (wide * 0.45, top + 0.11),
        ]
        sections.append(
            [
                *((u, v, z) for v, z in half),
                (u, 0.0, top + 0.12),
                *((u, -v, z) for v, z in reversed(half)),
            ]
        )
    s.thing()
    loft(s, sections, lambda i, j, n: (under if j <= 2 or j >= 13 else upper)(i, j, n))
    panel(s, sections[0], upper(0, 0, (-1.0, 0.0, 0.0)), (-1, 0, 0))
    panel(s, sections[-1], upper(0, 0, (1.0, 0.0, 0.0)), (1, 0, 0))
    for u, way in ((-2.135, -1.0), (2.125, 1.0)):
        half, foot = (0.69, 0.44) if way < 0 else (0.655, 0.50)
        panel(
            s,
            [(u, -half, foot), (u, half, foot), (u, half, waist), (u, -half, waist)],
            under(0, 0, (way, 0.0, 0.0)),
            (way, 0, 0),
        )
    # The V of the second colour on its nose, and the badge in it.
    nose = 2.135
    panel(
        s, [(nose, -0.655, waist), (nose, 0.655, waist), (nose, 0.0, 0.58)], Paint(high), (1, 0, 0)
    )
    with s.thin():
        for side in (-1.0, 1.0):
            s.bar((nose + 0.006, side * 0.655, waist), (nose + 0.006, 0.0, 0.58), 0.022, CHROME)
    disc(s, (nose + 0.008, 0.0, 0.88), 0.115, 1.0, Paint(low), CHROME)
    glass = Paint(GLASS)
    for side in (-1.0, 1.0):
        # The split screen, leaning back from the nose and round its corners.
        screen = [
            (2.125, side * 0.04, 1.13),
            (2.115, side * 0.63, 1.13),
            (1.94, side * 0.62, 1.66),
            (1.95, side * 0.04, 1.68),
        ]
        panel(s, screen, glass.toned(1.16), (1, 0, 0.3))
        gleam = [
            (2.129, side * 0.18, 1.13),
            (2.126, side * 0.36, 1.13),
            (1.952, side * 0.50, 1.665),
            (1.954, side * 0.32, 1.67),
        ]
        panel(s, gleam, glass.toned(1.5), (1, 0, 0.3))
        disc(s, (nose + 0.004, side * 0.50, 0.67), 0.10, 1.0, LAMP)
        s.box((2.08, 2.14), (side * 0.55 - 0.04, side * 0.55 + 0.04), (0.82, 0.87), AMBER)
        s.box((-2.15, -2.11), (side * 0.60 - 0.05, side * 0.60 + 0.05), (0.62, 0.78), TAIL)
        wall = 0.868
        panes = (
            ((-1.72, -1.02), (-0.92, -0.18), (-0.08, 0.66), (0.80, 1.46))
            if not word
            else ((0.80, 1.46),)
        )
        for a, b in panes:
            panel(
                s,
                [
                    (a, side * wall, 1.10),
                    (b, side * wall, 1.10),
                    (b - 0.02 * (b > 1), side * 0.835, 1.60),
                    (a, side * 0.835, 1.60),
                ],
                glass,
                (0, side, 0.1),
            )
            m = a + (b - a) * 0.4
            panel(
                s,
                [
                    (m, side * (wall + 0.004), 1.10),
                    (m + 0.16, side * (wall + 0.004), 1.10),
                    (m + 0.26, side * 0.839, 1.60),
                    (m + 0.12, side * 0.839, 1.60),
                ],
                glass.toned(1.34),
                (0, side, 0.1),
            )
        if word:
            lettered(
                s,
                word,
                (-0.75, side * 0.862, 1.32),
                (side, 0, 0),
                (0, 0, 1),
                (0.24, 0.30),
                Paint(ink),
                0.008,
            )
        with s.thin():
            s.bar(
                (-2.08, side * 0.862, waist),
                (1.95, side * 0.862, waist),
                0.026,
                CHROME if not word else Paint(low).toned(0.8),
            )
            for u in (0.72, 1.52):
                s.bar(
                    (u, side * 0.866, 0.36), (u, side * 0.866, 1.04), 0.014, Paint(low).toned(0.55)
                )
        radius = 0.325
        for at in (-1.18, 1.22):
            arch = [
                (
                    at + radius * 1.14 * math.cos(math.pi * k / 12),
                    side * 0.868,
                    radius + radius * 1.14 * math.sin(math.pi * k / 12),
                )
                for k in range(13)
            ]
            panel(
                s,
                [
                    (at + radius * 1.14, side * 0.868, 0.26),
                    *arch,
                    (at - radius * 1.14, side * 0.868, 0.26),
                ],
                DARK.toned(0.7),
                (0, side, 0),
            )
            tyred(s, (at, side * 0.80, radius), radius, 0.16, Paint(high), CHROME, tyre=RUBBER)
    panel(
        s,
        [(-2.15, -0.42, 1.14), (-2.15, 0.42, 1.14), (-2.13, 0.40, 1.52), (-2.13, -0.40, 1.52)],
        glass,
        (-1, 0, 0),
    )
    bumper(s, 2.20, 0.80, 0.42, 1.0, Paint((232, 228, 214)), 0.06, 0.3)
    bumper(s, -2.20, 0.80, 0.42, -1.0, Paint((232, 228, 214)), 0.06, 0.3)
    plate(s, -2.155, 0.86, -1.0)


TRACTORS: tuple[tuple[RGB, RGB], ...] = (
    ((186, 48, 40), (228, 222, 204)),
    ((72, 116, 156), (214, 92, 48)),
    ((78, 122, 66), (226, 190, 70)),
)


def tractor(s: Scene, look: int = 0) -> None:
    """A small farm tractor of the 1950s and 60s drawing a trailer of milk churns and sacks, the
    farmer at its wheel."""
    paint, rims = TRACTORS[look % len(TRACTORS)]
    body, wheel = sheen(s, paint, 0.5), Paint(rims)
    plain = Paint(paint)
    with s.placed(1.80):
        for side in (-1.0, 1.0):
            tyred(s, (-0.72, side * 0.66, 0.70), 0.70, 0.30, wheel, plain, 0.60)
            with s.thin():
                for k in range(16):
                    a = 2 * math.pi * k / 16
                    c, n = math.cos(a), math.sin(a)
                    s.bar(
                        (-0.72 + 0.70 * c, side * 0.52, 0.70 + 0.70 * n),
                        (
                            -0.72 + 0.70 * math.cos(a + 0.2),
                            side * 0.80,
                            0.70 + 0.70 * math.sin(a + 0.2),
                        ),
                        0.05,
                        RUBBER,
                    )
            tyred(s, (1.12, side * 0.52, 0.34), 0.34, 0.15, wheel, plain, 0.58)
            guard = [
                [(-0.72 + r * math.cos(a), side * v, 0.70 + r * math.sin(a)) for v in (0.44, 0.82)]
                for r in (0.79,)
                for a in (math.radians(d) for d in range(36, 169, 19))
            ]
            for one, two in itertools.pairwise(guard):
                middle = (one[0][0] + 0.72, 0.0, one[0][2] - 0.70)
                panel(s, [one[0], two[0], two[1], one[1]], body(0, 0, unit(middle)), middle)
            disc(s, (1.50, side * 0.22, 0.98), 0.09, 1.0, LAMP)
        s.bar((1.12, -0.52, 0.34), (1.12, 0.52, 0.34), 0.07, DARK)
        s.box((-1.05, 0.30), (-0.22, 0.22), (0.46, 0.84), Paint((86, 84, 82)))
        s.box((0.20, 1.40), (-0.17, 0.17), (0.48, 0.80), Paint((86, 84, 82)))
        bonnet = [
            [
                (u, v, z)
                for v, z in (
                    (-0.23, 0.78),
                    (-0.24, 1.06),
                    (-0.14, 1.19),
                    (0.0, 1.22),
                    (0.14, 1.19),
                    (0.24, 1.06),
                    (0.23, 0.78),
                )
            ]
            for u in (0.12, 0.60, 1.10, 1.44)
        ]
        loft(s, bonnet, body, (plain, plain), closed=False)
        s.box((1.44, 1.47), (-0.19, 0.19), (0.62, 1.10), DARK)
        for k in range(5):
            s.bar((1.48, -0.18, 0.68 + 0.085 * k), (1.48, 0.18, 0.68 + 0.085 * k), 0.02, wheel)
        limb(s, ((0.92, 0.13, 1.18), (0.92, 0.13, 1.82)), (0.035, 0.03), DARK, 7, ends=True)
        limb(s, ((0.16, 0.0, 1.12), (-0.10, 0.0, 1.36)), (0.025, 0.025), DARK, 6)
        rim = [
            (-0.12 + 0.07 * math.sin(a), 0.19 * math.cos(a), 1.37 + 0.17 * math.sin(a))
            for a in (2 * math.pi * k / 12 for k in range(13))
        ]
        limb(s, rim, [0.016] * 13, DARK, 5)
        s.box((-0.86, -0.46), (-0.22, 0.22), (1.02, 1.09), DARK)
        s.box((-0.92, -0.84), (-0.22, 0.22), (1.06, 1.34), DARK)
        with s.placed(-0.64, 0.0, 1.10):
            man(
                s,
                Man(
                    ((90, 116, 152), (150, 92, 66), (112, 118, 92))[look % 3],
                    (94, 88, 78),
                    ("cap", "straw", "cap")[look % 3],
                    ((92, 88, 80), (224, 198, 134), (84, 72, 60))[look % 3],
                    sleeves=((226, 220, 204), (222, 210, 186), (186, 70, 58))[look % 3],
                    hair="brown",
                    right=(0.42, -0.02, -0.18),
                    left=(0.42, -0.02, -0.18),
                    seated=True,
                ),
            )
        s.bar((-1.05, 0.0, 0.48), (-1.75, 0.0, 0.62), 0.06, DARK)
    with s.placed(-1.70):
        planks = Paint((166, 126, 82), Stuff.PLANKS, 0.2)
        edge = Paint(((58, 92, 120), (150, 60, 46), (64, 98, 62))[look % 3])
        for u in (-0.95, 0.95):
            s.bar((u, -0.62, 0.36), (u, 0.62, 0.36), 0.07, DARK)
            for side in (-1.0, 1.0):
                tyred(s, (u, side * 0.66, 0.36), 0.36, 0.17, wheel, DARK, 0.58)
        s.box((-1.55, 1.55), (-0.80, 0.80), (0.74, 0.82), planks, ends=edge)
        for side in (-1.0, 1.0):
            s.box((-1.55, 1.55), (side * 0.80 - 0.025, side * 0.80 + 0.025), (0.76, 1.10), edge)
        s.box((-1.575, -1.53), (-0.80, 0.80), (0.76, 1.10), edge)
        s.box((1.53, 1.575), (-0.80, 0.80), (0.76, 1.10), edge)
        if look % 3 == 1:
            bale = Paint((204, 180, 110), Stuff.HAY)
            for layer, rows in enumerate(((-1.0, 0.0, 1.0), (-0.95, 0.05, 0.95), (-0.5, 0.5))):
                for u in rows:
                    for v in (-0.37, 0.37):
                        with s.placed(u, v, 0.82 + 0.40 * layer):
                            s.box(
                                (-0.47, 0.47),
                                (-0.35, 0.35),
                                (0.0, 0.39),
                                bale.toned(0.95 + 0.07 * ((layer + (v > 0)) % 2)),
                            )
        else:
            churn = Paint((188, 192, 196))
            for k in range(8):
                u, v = -1.25 + 0.42 * (k // 2), (-0.40, 0.36)[k % 2]
                s.lathe(
                    [
                        (0.82, 0.16),
                        (1.28, 0.16),
                        (1.40, 0.09),
                        (1.50, 0.09),
                        (1.52, 0.12),
                        (1.57, 0.12),
                    ],
                    churn,
                    churn.toned(1.1),
                    (u, v),
                    10,
                )
            sack = Paint((206, 186, 142), Stuff.CANVAS)
            for u, v in ((0.62, -0.38), (0.66, 0.36), (1.15, -0.34), (1.18, 0.40)):
                oval(
                    s,
                    [
                        (0.82, u, 0.19, 0.22),
                        (1.10, u, 0.21, 0.24),
                        (1.32, u, 0.14, 0.16),
                        (1.42, u, 0.04, 0.05),
                    ],
                    sack,
                    9,
                    (None, sack),
                    aside=v,
                )


# The vans, lorries and tractors of the 1970s on.

BLACK_PLASTIC = Paint((58, 58, 62))

SQUARE_VAN = Shape(
    top=(
        (-2.30, 1.88),
        (-2.22, 1.97),
        (0.90, 1.98),
        (1.14, 1.90),
        (1.62, 1.16),
        (2.14, 1.04),
        (2.26, 0.94),
    ),
    waist=((-2.30, 1.10), (1.56, 1.10), (2.00, 0.98), (2.26, 0.90)),
    sill=((-2.30, 0.38), (2.00, 0.34), (2.26, 0.42)),
    side=((-2.30, 0.92), (-2.20, 0.95), (1.40, 0.95), (2.00, 0.92), (2.26, 0.86)),
    roof=((-2.30, 0.80), (1.14, 0.80), (1.62, 0.80), (2.26, 0.76)),
    edge=0.12,
    tucked=0.05,
)
SQUARE_VANS: tuple[tuple[RGB, str, RGB], ...] = (
    ((236, 234, 226), "PLUMBER", (46, 84, 150)),
    ((206, 52, 44), "POST", (244, 208, 70)),
    ((92, 134, 100), "", (0, 0, 0)),
)


def square_van(s: Scene, look: int = 0) -> None:
    """The van every trade drove in the 1970s and 80s, after the Ford Transit."""
    k = look % len(SQUARE_VANS)
    colour, word, ink = SQUARE_VANS[k]
    skin = pressed(s, SQUARE_VAN, sheen(s, colour, 0.45))
    glazed(s, skin, ((0.56, 1.30),), (1.20, 1.56), share=(0.06, 0.84))
    on_wheels(s, SQUARE_VAN, (-1.10, 1.56), 0.33, Paint((206, 206, 202)), 0.18, DARK, 0.60)
    seam = Paint(colour).toned(0.6)
    for u in (-0.40, 0.48, 1.36):
        skin.line(s, ((u, 0.4), (u, 3.9)), 0.016, seam)
    skin.line(s, ((-2.20, 2.2), (1.90, 2.2)), 0.030, BLACK_PLASTIC)
    if word:
        for side in (-1.0, 1.0):
            lettered(
                s,
                word,
                (-1.0, side * 0.905, 1.50),
                (side, 0, 0),
                (0, -side * 0.15, 0.989),
                (1.9 / len(word) / 1.28 * 0.86, 0.34),
                Paint(ink),
                0.03,
            )
    else:
        _roof_load(s)
    _van_ends(s, 2.262, -2.302, 0.86)


def _van_ends(s: Scene, nose: float, tail: float, half: float) -> None:
    """The black grille and round lamps, the doors behind and the bumpers of a van of the 1970s."""
    grille(s, nose + 0.004, 0.74, (0.60, 0.88), 4, BLACK_PLASTIC.toned(1.6))
    for side in (-1.0, 1.0):
        disc(s, (nose + 0.014, side * 0.58, 0.74), 0.12, 1.0, LAMP)
        for v in (0.42,):
            glass = [
                (tail - 0.004, side * v - 0.30, 1.26),
                (tail - 0.004, side * v + 0.30, 1.26),
                (tail - 0.004, side * v + 0.28, 1.72),
                (tail - 0.004, side * v - 0.28, 1.72),
            ]
            panel(s, glass, Paint(GLASS), (-1, 0, 0))
    square_lamp(s, tail - 0.006, (0.74, 0.86), (0.72, 1.02), -1.0, TAIL)
    panel(
        s,
        [
            (tail - 0.005, -0.015, 0.50),
            (tail - 0.005, 0.015, 0.50),
            (tail - 0.005, 0.015, 1.84),
            (tail - 0.005, -0.015, 1.84),
        ],
        DARK,
        (-1, 0, 0),
    )
    s.box((nose, nose + 0.10), (-half - 0.06, half + 0.06), (0.40, 0.56), BLACK_PLASTIC)
    s.box((tail - 0.10, tail), (-half - 0.06, half + 0.06), (0.40, 0.52), BLACK_PLASTIC)
    plate(s, nose + 0.104, 0.48, 1.0)
    plate(s, tail - 0.008, 0.64, -1.0)


def _roof_load(s: Scene) -> None:
    """A builder's ladder and pipes on the roof of his van."""
    with s.thin():
        for u in (-1.80, -0.60, 0.60):
            s.bar((u, -0.80, 2.06), (u, 0.80, 2.06), 0.04, DARK)
        for v in (-0.62, -0.26):
            s.bar((-2.40, v, 2.12), (1.10, v, 2.12), 0.06, Paint((206, 170, 112)))
        for n in range(10):
            u = -2.26 + 0.36 * n
            s.bar((u, -0.62, 2.12), (u, -0.26, 2.12), 0.04, Paint((206, 170, 112)))
        for v in (0.20, 0.34, 0.48):
            s.bar((-2.20, v, 2.12), (0.90, v, 2.12), 0.09, Paint((196, 120, 66)))


ICE_CREAMS: tuple[tuple[RGB, RGB], ...] = (
    ((240, 176, 190), (246, 242, 232)),
    ((150, 206, 212), (246, 242, 232)),
)


def ice_cream_van(s: Scene, look: int = 0) -> None:
    """An ice cream van with a cone as tall as a child on its roof, someone leaning out at its
    hatch under a striped awning."""
    k = look % len(ICE_CREAMS)
    colour, cream = ICE_CREAMS[k]
    skin = pressed(s, SQUARE_VAN, sheen(s, colour, 0.45))
    glazed(s, skin, ((0.56, 1.30),), (1.20, 1.56), share=(0.06, 0.84))
    on_wheels(s, SQUARE_VAN, (-1.10, 1.56), 0.33, Paint(cream), 0.18, DARK, 0.60)
    skin.patch(s, (-2.24, 2.10), (FLANK + 0.0, FLANK + 0.50), Paint(cream))
    high = Paint(cream)
    s.box((-2.20, 0.56), (-0.86, 0.86), (1.90, 2.44), high)
    s.box((-2.28, 0.64), (-0.92, 0.92), (2.44, 2.52), Paint(colour).toned(0.95))
    for side in (-1.0, 1.0):
        hatch = [
            (-1.60, side * 0.968, 1.30),
            (-0.10, side * 0.968, 1.30),
            (-0.10, side * 0.90, 1.98),
            (-1.60, side * 0.90, 1.98),
        ]
        panel(s, hatch, Paint((92, 84, 92)), (0, side, 0.1))
        s.box((-1.66, -0.04), (side * 1.02 - 0.10, side * 1.02 + 0.10), (1.26, 1.31), high)
        lettered(
            s,
            "ICE CREAM",
            (-0.82, side * 0.868, 2.18),
            (side, 0, 0),
            (0, 0, 1),
            (0.20, 0.30),
            Paint((206, 70, 84) if k == 0 else (46, 110, 140)),
            0.006,
        )
        for n in range(8):
            a, b = -1.70 + 0.21 * n, -1.70 + 0.21 * (n + 1)
            stripe = Paint((214, 72, 80)) if n % 2 else high
            awning = [
                (a, side * 0.90, 2.02),
                (b, side * 0.90, 2.02),
                (b, side * 1.42, 1.78),
                (a, side * 1.42, 1.78),
            ]
            sheet(s, awning, stripe)
    with s.placed(-0.85, 0.72, 0.36, 90):
        man(
            s,
            Man(
                (244, 242, 236),
                (96, 96, 102),
                "cup",
                (244, 242, 236),
                apron=(236, 120, 140),
                hair="brown",
                right=(0.34, 0.05, -0.22),
                left=(0.30, 0.0, -0.30),
                stride=0.02,
            ),
        )
    cone = Paint((222, 168, 96), Stuff.PLANKS, 0.1)
    s.lathe([(2.52, 0.06), (3.20, 0.30)], cone, None, (0.10, 0.0), 10)
    for z, r, tone in (
        (3.26, 0.34, (250, 240, 214)),
        (3.50, 0.27, (246, 186, 198)),
        (3.72, 0.18, (250, 240, 214)),
    ):
        ball(s, 0.10, 0.0, z, r, Paint(tone), 12)
    ball(s, 0.10, 0.0, 3.92, 0.09, Paint((206, 44, 48)), 8)
    _van_ends(s, 2.262, -2.302, 0.86)


BOXES: tuple[tuple[RGB, RGB, str, RGB], ...] = (
    ((58, 102, 164), (238, 236, 228), "FURNITURE", (58, 102, 164)),
    ((214, 92, 46), (240, 210, 110), "FRUIT", (64, 122, 66)),
    ((88, 132, 98), (226, 230, 226), "REMOVALS", (72, 112, 84)),
)


def box_lorry(s: Scene, look: int = 0) -> None:
    """A lorry of the 1970s to 90s, its driver over the engine and a great box behind him."""
    k = look % len(BOXES)
    colour, box, word, ink = BOXES[k]
    cab = Shape(
        top=((1.60, 2.16), (1.72, 2.34), (2.66, 2.36), (2.94, 2.26), (3.20, 1.32), (3.28, 1.20)),
        waist=((1.60, 1.34), (3.18, 1.30), (3.28, 1.12)),
        sill=((1.60, 0.56), (3.28, 0.56)),
        side=((1.60, 1.04), (1.76, 1.08), (3.04, 1.08), (3.28, 1.0)),
        roof=((1.60, 0.92), (2.94, 0.92), (3.28, 0.90)),
        edge=0.12,
        tucked=0.03,
    )
    for side in (-1.0, 1.0):
        s.box((-3.30, 2.20), (side * 0.46 - 0.06, side * 0.46 + 0.06), (0.60, 0.84), DARK)
    skin = pressed(s, cab, sheen(s, colour, 0.5))
    glazed(s, skin, ((1.92, 2.94),), (2.97, 3.17), share=(0.04, 0.84))
    on_wheels(s, cab, (2.46,), 0.46, Paint((206, 206, 204)), 0.26, DARK, 0.54)
    for u in (1.82, 2.98):
        skin.line(s, ((u, 0.4), (u, 3.9)), 0.018, Paint(colour).toned(0.55))
    wheels_at(s, (-1.90,), 1.12, 0.46, Paint((206, 206, 204)), 0.40, 0.54, DARK)
    grille(s, 3.286, 0.82, (0.76, 1.06), 4, BLACK_PLASTIC.toned(1.5))
    square_lamp(s, 3.292, (0.62, 0.92), (0.80, 1.00), 1.0, LAMP)
    s.box((3.26, 3.40), (-1.08, 1.08), (0.42, 0.66), BLACK_PLASTIC)
    body = Paint(box)
    s.thing()
    s.box((-3.36, 1.46), (-1.18, 1.18), (0.96, 3.10), body, body.toned(1.04))
    trim = body.toned(0.72)
    for side in (-1.0, 1.0):
        lettered(
            s,
            word,
            (-0.95, side * 1.186, 2.10),
            (side, 0, 0),
            (0, 0, 1),
            (4.1 / len(word) / 1.28, 0.62),
            Paint(ink),
            0.006,
        )
        s.box((-3.38, 1.48), (side * 1.185 - 0.02, side * 1.185 + 0.02), (0.94, 1.04), trim)
        s.box((-3.38, 1.48), (side * 1.185 - 0.02, side * 1.185 + 0.02), (3.04, 3.12), trim)
        s.box((-0.90, 1.30), (side * 1.04 - 0.02, side * 1.04 + 0.02), (0.52, 0.90), trim)
        s.box((3.00, 3.04), (side * 1.24 - 0.10, side * 1.24 + 0.10), (1.42, 1.80), DARK)
    panel(
        s,
        [(-3.366, -0.02, 1.0), (-3.366, 0.02, 1.0), (-3.366, 0.02, 3.06), (-3.366, -0.02, 3.06)],
        trim,
        (-1, 0, 0),
    )
    s.box((-3.40, -3.30), (-1.14, 1.14), (0.62, 0.80), BLACK_PLASTIC)
    square_lamp(s, -3.405, (0.84, 1.10), (0.64, 0.78), -1.0, TAIL)
    plate(s, 3.404, 0.54, 1.0)
    plate(s, -3.406, 0.70, -1.0)


PARCEL_VAN = Shape(
    top=(
        (-2.74, 2.44),
        (-2.66, 2.56),
        (0.86, 2.58),
        (1.18, 2.40),
        (2.06, 1.30),
        (2.52, 1.14),
        (2.70, 1.00),
        (2.76, 0.80),
    ),
    waist=((-2.74, 1.26), (1.98, 1.22), (2.40, 1.04), (2.76, 0.76)),
    sill=((-2.74, 0.40), (2.50, 0.30), (2.76, 0.38)),
    side=((-2.74, 0.96), (-2.60, 1.0), (1.70, 1.0), (2.30, 0.95), (2.76, 0.76)),
    roof=((-2.74, 0.84), (1.18, 0.84), (2.06, 0.82), (2.76, 0.62)),
    edge=0.14,
    tucked=0.04,
)
PARCEL_VANS: tuple[tuple[RGB, str, RGB], ...] = (
    ((240, 238, 234), "PARCELS", (44, 96, 164)),
    ((238, 188, 48), "EXPRESS", (186, 42, 40)),
    ((60, 70, 86), "FLORIST", (236, 168, 190)),
)


def parcel_van(s: Scene, look: int = 0) -> None:
    """A tall van of today bringing what people bought, after the Sprinter."""
    k = look % len(PARCEL_VANS)
    colour, word, ink = PARCEL_VANS[k]
    skin = pressed(s, PARCEL_VAN, sheen(s, colour, 0.55))
    glazed(s, skin, ((0.86, 1.62),), (1.26, 2.00), tint=(58, 70, 82), share=(0.05, 0.56))
    on_wheels(s, PARCEL_VAN, (-1.56, 1.86), 0.36, Paint((176, 180, 186)), 0.22, DARK, 0.64)
    seam = Paint(colour).toned(0.62)
    for u in (-0.46, 0.76, 1.68):
        skin.line(s, ((u, 0.4), (u, 3.9)), 0.016, seam)
    skin.line(s, ((-2.60, 1.95), (2.10, 1.95)), 0.06, BLACK_PLASTIC)
    for side in (-1.0, 1.0):
        lettered(
            s,
            word,
            (-0.98, side * 0.93, 1.84),
            (side, 0, 0),
            (0, -side * 0.12, 0.993),
            (0.31, 0.46),
            Paint(ink),
            0.03,
        )
        s.box((1.50, 1.66), (side * 1.12 - 0.11, side * 1.12 + 0.11), (1.30, 1.62), BLACK_PLASTIC)
    skin.patch(s, (2.34, 2.72), (2.45, 2.95), LAMP)
    grille(s, 2.766, 0.50, (0.50, 0.72), 3, CHROME)
    s.box((2.70, 2.80), (-0.78, 0.78), (0.34, 0.46), BLACK_PLASTIC)
    square_lamp(s, -2.746, (0.82, 0.94), (0.90, 1.40), -1.0, TAIL)
    panel(
        s,
        [
            (-2.746, -0.015, 0.50),
            (-2.746, 0.015, 0.50),
            (-2.746, 0.015, 2.40),
            (-2.746, -0.015, 2.40),
        ],
        DARK,
        (-1, 0, 0),
    )
    s.box((-2.82, -2.72), (-0.96, 0.96), (0.40, 0.52), BLACK_PLASTIC)
    plate(s, 2.806, 0.40, 1.0)
    plate(s, -2.748, 0.70, -1.0)


def dustcart(s: Scene, look: int = 0) -> None:
    """A dustcart of today, its two men riding on the step behind in bright jackets."""
    k = look % 2
    colour: RGB = ((232, 128, 44), (98, 158, 92))[k]
    cab = Shape(
        top=((1.94, 2.36), (2.04, 2.50), (2.96, 2.50), (3.16, 2.40), (3.40, 1.30), (3.48, 1.10)),
        waist=((1.94, 1.28), (3.38, 1.24), (3.48, 1.04)),
        sill=((1.94, 0.42), (3.48, 0.42)),
        side=((1.94, 1.12), (2.10, 1.16), (3.20, 1.16), (3.48, 1.06)),
        roof=((1.94, 1.0), (3.16, 1.0), (3.48, 0.96)),
        edge=0.12,
        tucked=0.02,
    )
    white = Paint((240, 240, 236))
    for side in (-1.0, 1.0):
        s.box((-3.10, 2.40), (side * 0.46 - 0.06, side * 0.46 + 0.06), (0.60, 0.88), DARK)
    skin = pressed(s, cab, sheen(s, (238, 238, 234) if k == 0 else colour, 0.5))
    glazed(s, skin, ((2.20, 3.14),), (3.19, 3.38), tint=(58, 70, 82), share=(0.04, 0.86))
    on_wheels(s, cab, (2.66,), 0.48, Paint((214, 214, 210)), 0.28, DARK, 0.54)
    wheels_at(s, (-1.10, -2.10), 1.16, 0.48, Paint((214, 214, 210)), 0.40, 0.54, DARK)
    square_lamp(s, 3.486, (0.66, 1.00), (0.64, 0.80), 1.0, LAMP)
    grille(s, 3.486, 0.56, (0.86, 1.06), 3, BLACK_PLASTIC.toned(1.5))
    s.box((3.46, 3.56), (-1.12, 1.12), (0.40, 0.58), BLACK_PLASTIC)
    body = [(-2.40, 1.02), (-2.40, 2.92), (-1.60, 3.10), (1.80, 3.10), (1.80, 1.02)]
    paint = Paint(colour)
    s.thing()
    for side in (-1.0, 1.0):
        panel(s, [(u, side * 1.18, z) for u, z in body], paint, (0, side, 0))
        with s.thin():
            for n in range(7):
                u = -2.30 + 0.66 * n
                s.bar((u, side * 1.20, 1.06), (u, side * 1.20, 2.94), 0.07, paint.toned(0.84))
        s.box((-2.36, 1.76), (side * 1.20 - 0.02, side * 1.20 + 0.02), (1.84, 2.06), white)
    wrapped(s, body, 1.18, paint)
    # The hopper at its back, a man either side of its mouth.
    tail = [
        (-2.40, 2.96),
        (-2.86, 2.86),
        (-3.44, 1.96),
        (-3.44, 1.36),
        (-3.10, 0.80),
        (-2.40, 0.80),
    ]
    for side in (-1.0, 1.0):
        panel(s, [(u, side * 1.14, z) for u, z in tail], paint.toned(0.95), (0, side, 0))
    wrapped(s, [(-3.10, 0.80), (-3.44, 1.36)], 1.14, paint.toned(0.8))
    wrapped(s, [(-3.44, 1.96), (-2.86, 2.86), (-2.40, 2.96)], 1.14, paint)
    panel(
        s,
        [(-3.43, -1.14, 1.36), (-3.43, 1.14, 1.36), (-3.43, 1.14, 1.96), (-3.43, -1.14, 1.96)],
        DARK.toned(0.8),
        (-1, 0, 0),
    )
    s.box((-3.66, -3.02), (-1.14, 1.14), (0.46, 0.52), DARK)
    for side in (-1.0, 1.0):
        with s.placed(-3.50, side * 0.96, 0.52, 0):
            jacket: RGB = (240, 214, 60) if side > 0 else (244, 128, 50)
            man(
                s,
                Man(
                    jacket,
                    (70, 80, 104),
                    "ball" if side > 0 else "",
                    (60, 72, 100),
                    hair="black",
                    skin=1 if side > 0 else 0,
                    belt=(230, 232, 234),
                    right=(0.30, 0.0, 0.10),
                    left=(0.24, 0.0, -0.30),
                    stride=0.02,
                ),
            )
        s.bar((-3.40, side * 1.10, 1.30), (-3.40, side * 1.10, 2.00), 0.04, white)
    s.box((2.30, 2.50), (-0.30, 0.30), (2.50, 2.62), AMBER)
    plate(s, 3.564, 0.49, 1.0)


CAB_TRACTORS: tuple[tuple[RGB, RGB], ...] = (
    ((206, 70, 46), (238, 234, 222)),
    ((232, 168, 48), (240, 236, 224)),
    ((62, 110, 168), (238, 236, 228)),
)


def cab_tractor(s: Scene, look: int = 0) -> None:
    """A tractor of the 1970s to 90s, its driver in a cab at last, after the Ursus of the Polish
    fields, with a trailer of potatoes, straw or beet."""
    k = look % len(CAB_TRACTORS)
    colour, cab = CAB_TRACTORS[k]
    body, plain, rim = sheen(s, colour, 0.5), Paint(colour), Paint(cab)
    with s.placed(1.92):
        for side in (-1.0, 1.0):
            _tractor_wheel(s, (-0.78, side * 0.74, 0.74), 0.74, 0.36, rim, plain)
            _tractor_wheel(s, (1.22, side * 0.66, 0.42), 0.42, 0.22, rim, plain)
        mudguard(s, arch_over(-0.78, 0.86, 30, 165), (0.50, 0.96), plain, 0.03)
        s.bar((1.22, -0.60, 0.44), (1.22, 0.60, 0.44), 0.09, DARK)
        s.box((-1.05, 1.36), (-0.22, 0.22), (0.50, 0.92), Paint((92, 90, 88)))
        bonnet = [
            [
                (u, v, z)
                for v, z in (
                    (-0.28, 0.86),
                    (-0.29, 1.22),
                    (-0.22, 1.32),
                    (0.0, 1.35),
                    (0.22, 1.32),
                    (0.29, 1.22),
                    (0.28, 0.86),
                )
            ]
            for u in (0.30, 1.00, 1.66)
        ]
        loft(s, bonnet, body, (plain, plain), closed=False)
        s.box((1.64, 1.68), (-0.25, 0.25), (0.82, 1.28), DARK)
        square_lamp(s, 1.685, (0.08, 0.22), (1.08, 1.22), 1.0, LAMP)
        limb(s, ((1.10, 0.20, 1.30), (1.10, 0.20, 2.10)), (0.04, 0.035), DARK, 7, ends=True)
        _tractor_cab(s, (-1.06, 0.30), 0.60, (1.02, 2.28), Paint(cab))
        with s.placed(-0.62, 0.0, 1.26):
            man(
                s,
                Man(
                    ((84, 110, 150), (156, 84, 62), (96, 112, 88))[k],
                    (92, 88, 82),
                    "cap",
                    ((96, 90, 80), (70, 88, 124), (110, 92, 66))[k],
                    hair="brown",
                    right=(0.36, -0.03, -0.20),
                    left=(0.36, -0.03, -0.20),
                    seated=True,
                ),
            )
        s.bar((-1.10, 0.0, 0.50), (-1.80, 0.0, 0.66), 0.07, DARK)
    with s.placed(-1.78):
        edge = Paint(((86, 128, 92), (176, 62, 50), (214, 130, 52))[k])
        s.bar((0.0, -0.80, 0.44), (0.0, 0.80, 0.44), 0.08, DARK)
        for u in (-0.46, 0.46):
            for side in (-1.0, 1.0):
                tyred(s, (u, side * 0.86, 0.42), 0.42, 0.24, rim, DARK, 0.56)
        s.box((-1.80, 1.80), (-0.96, 0.96), (0.84, 0.94), edge.toned(0.8))
        for side in (-1.0, 1.0):
            s.box((-1.80, 1.80), (side * 0.96 - 0.03, side * 0.96 + 0.03), (0.92, 1.50), edge)
            for u in (-1.2, -0.4, 0.4, 1.2):
                s.box(
                    (u - 0.04, u + 0.04),
                    (side * 1.0 - 0.02, side * 1.0 + 0.02),
                    (0.90, 1.52),
                    edge.toned(0.75),
                )
        for u in (-1.80, 1.80):
            s.box((u - 0.03, u + 0.03), (-0.96, 0.96), (0.92, 1.50), edge)
        if k == 1:
            bale = Paint((214, 190, 118), Stuff.HAY)
            for layer, rows in enumerate(((-1.2, 0.0, 1.2), (-1.2, 0.0, 1.2), (-0.6, 0.6))):
                for u in rows:
                    for v in (-0.46, 0.46):
                        with s.placed(u, v, 0.94 + 0.46 * layer):
                            s.box(
                                (-0.58, 0.58),
                                (-0.44, 0.44),
                                (0.0, 0.45),
                                bale.toned(0.95 + 0.07 * ((layer + (v > 0)) % 2)),
                            )
        else:
            rng = random.Random(7 + k)
            root: RGB = (196, 156, 100) if k == 0 else (176, 112, 104)
            s.box((-1.76, 1.76), (-0.93, 0.93), (1.30, 1.40), Paint(root).toned(0.8))
            for _ in range(90):
                u, v = rng.uniform(-1.6, 1.6), rng.uniform(-0.8, 0.8)
                heap = 0.34 * (1 - (u / 1.9) ** 2) * (1 - (v / 1.1) ** 2)
                egg(
                    s,
                    (u, v, 1.40 + heap),
                    (0.17, 0.13, 0.12),
                    Paint(root).toned(rng.uniform(0.86, 1.14)),
                    6,
                    3,
                )


def _tractor_wheel(s: Scene, at: Vec, radius: float, wide: float, rim: Paint, hub: Paint) -> None:
    """A tractor's wheel with the bars of its tread."""
    u, v, z = at
    tyred(s, at, radius, wide, rim, hub, 0.60)
    with s.thin():
        for k in range(16):
            a = 2 * math.pi * k / 16
            inner = (u + radius * math.cos(a), v - wide * 0.46, z + radius * math.sin(a))
            outer = (
                u + radius * math.cos(a + 0.2),
                v + wide * 0.46,
                z + radius * math.sin(a + 0.2),
            )
            s.bar(inner, outer, 0.05, RUBBER)


def _tractor_cab(s: Scene, u: Flat, half: float, z: Flat, paint: Paint) -> None:
    """A cab of glass between thin posts under a white roof."""
    (u0, u1), (low, high) = u, z
    glass = Paint((120, 146, 160))
    corners = [(u0, -half), (u1, -half), (u1, half), (u0, half)]
    for (a, b), (c, d) in zip(corners, [*corners[1:], corners[0]], strict=True):
        way = (b - d, c - a, 0.0)
        middle = ((a + c) / 2 - (u0 + u1) / 2, (b + d) / 2)
        if way[0] * middle[0] + way[1] * middle[1] < 0:
            way = (-way[0], -way[1], 0.0)
        low_pane = low + 0.22
        panel(s, [(a, b, low), (c, d, low), (c, d, low_pane), (a, b, low_pane)], paint, way)
        if way[0] >= 0 or way[1]:
            continue
        panel(s, [(a, b, low_pane), (c, d, low_pane), (c, d, high), (a, b, high)], glass, way)
    for a, b in corners:
        s.bar((a, b, low), (a * 0.98 + 0.01, b * 0.96, high), 0.07, paint)
    for side in (-1.0, 1.0):
        pane = [
            (u0 + 0.46, side * half * 0.99, low + 0.24),
            (u1 - 0.10, side * half * 0.99, low + 0.24),
            (u1 - 0.12, side * half * 0.96, high - 0.06),
            (u0 + 0.46, side * half * 0.96, high - 0.06),
        ]
        panel(s, pane, glass.toned(0.9), (0, side, 0))
        s.bar((u0 + 0.42, side * half, low), (u0 + 0.42, side * half * 0.97, high), 0.05, paint)
    roof = [
        [
            (a, b * half * 1.08, high + c)
            for b, c in ((-1, 0.0), (-0.8, 0.10), (0, 0.14), (0.8, 0.10), (1, 0.0))
        ]
        for a in (u0 - 0.06, u1 + 0.14)
    ]
    loft(s, roof, paint.toned(1.04), (paint, paint), closed=False)
    s.box(
        (u0 - 0.06, u1 + 0.14), (-half * 1.08, half * 1.08), (high - 0.06, high), paint.toned(0.9)
    )


def great_tractor(s: Scene, look: int = 0) -> None:
    """A tractor of today, taller than the van behind it, drawing a tanker or round bales."""
    k = look % 2
    colour: RGB = ((74, 138, 72), (190, 48, 42))[k]
    rim = Paint(((238, 206, 70), (236, 234, 228))[k])
    body, plain = sheen(s, colour, 0.55), Paint(colour)
    with s.placed(2.21):
        for side in (-1.0, 1.0):
            _tractor_wheel(s, (-0.92, side * 0.90, 0.96), 0.96, 0.52, rim, plain)
            _tractor_wheel(s, (1.56, side * 0.84, 0.70), 0.70, 0.42, rim, plain)
        mudguard(s, arch_over(-0.92, 1.10, 35, 160), (0.60, 1.20), plain, 0.03)
        mudguard(s, arch_over(1.56, 0.82, 50, 145), (0.60, 1.06), DARK, 0.02)
        s.box((-1.20, 1.80), (-0.28, 0.28), (0.64, 1.14), Paint((70, 70, 72)))
        bonnet = [
            [
                (u, v * w, z)
                for v, z in (
                    (-0.36, 1.06),
                    (-0.38, 1.50),
                    (-0.28, top - 0.04),
                    (0.0, top),
                    (0.28, top - 0.04),
                    (0.38, 1.50),
                    (0.36, 1.06),
                )
            ]
            for u, w, top in (
                (0.36, 1.0, 1.82),
                (1.30, 0.96, 1.74),
                (2.00, 0.88, 1.62),
                (2.20, 0.74, 1.50),
            )
        ]
        loft(s, bonnet, body, (plain, plain), closed=False)
        s.box((2.18, 2.24), (-0.24, 0.24), (1.02, 1.44), DARK)
        square_lamp(s, 2.215, (0.10, 0.27), (1.40, 1.50), 1.0, LAMP)
        limb(s, ((0.46, 0.50, 1.40), (0.46, 0.50, 2.70)), (0.06, 0.05), DARK, 7, ends=True)
        s.box((-1.12, 0.36), (-0.70, 0.70), (1.14, 1.40), DARK)
        _tractor_cab(s, (-1.10, 0.36), 0.74, (1.36, 2.88), DARK.toned(1.15))
        s.box((-1.18, 0.52), (-0.80, 0.80), (2.90, 3.02), plain)
        with s.placed(-0.50, 0.0, 1.72):
            man(
                s,
                Man(
                    (96, 120, 92),
                    (84, 96, 124),
                    "ball",
                    (206, 70, 52),
                    hair="brown",
                    right=(0.36, -0.03, -0.20),
                    left=(0.36, -0.03, -0.20),
                    seated=True,
                ),
            )
        s.bar((-1.30, 0.0, 0.62), (-2.20, 0.0, 0.72), 0.09, DARK)
    with s.placed(-2.19):
        for u in (-0.60, 0.60):
            for side in (-1.0, 1.0):
                tyred(s, (u, side * 0.98, 0.56), 0.56, 0.38, rim, DARK, 0.54)
        if k == 0:
            tank = [
                (u, 1.36, 0.86 * r, 0.82 * r)
                for u, r in (
                    (-2.10, 0.30),
                    (-1.96, 0.78),
                    (-1.70, 1.0),
                    (1.50, 1.0),
                    (1.76, 0.78),
                    (1.90, 0.30),
                )
            ]
            loft(
                s,
                barrel(tank, sides=14),
                sheen(s, (214, 218, 214), 0.5),
                (Paint((200, 204, 200)),) * 2,
            )
            for u in (-1.2, 0.0, 1.0):
                loft(
                    s,
                    barrel(((u, 1.36, 0.875, 0.835), (u + 0.10, 1.36, 0.875, 0.835)), sides=14),
                    plain,
                )
        else:
            s.box((-2.30, 2.20), (-1.10, 1.10), (0.96, 1.08), plain)
            straw = Paint((216, 192, 122), Stuff.HAY)
            for layer, rows in enumerate(((-1.60, -0.36, 0.88), (-0.98, 0.26))):
                for u in rows:
                    with s.placed(u + 0.30, 0.0, 1.70 + 1.02 * layer, 90):
                        bale = barrel(
                            (
                                (-1.06, 0.0, 0.58, 0.58),
                                (-1.0, 0.0, 0.62, 0.62),
                                (1.0, 0.0, 0.62, 0.62),
                                (1.06, 0.0, 0.58, 0.58),
                            ),
                            sides=14,
                        )
                        loft(s, bale, straw.toned(0.95 + 0.06 * layer), (straw.toned(1.06),) * 2)
