"""What stands about a housing estate of the 1970s and the game's own plots have none of: a playground's sandpit, slide, climbing frames,
roundabout and seesaw, the frame carpets are beaten on, a table for table tennis of concrete, benches with who sits on them, bowls of
flowers, a football goal, the place for the bins and a bus stop.

They are built as the game builds its own (`railroads.ui.pixel.art.lit_scene`), in metres round their own middle, facing along u with v
to their right, so `build_things.py` writes them out along with the rest.
"""

from __future__ import annotations

import itertools
import math
import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace

from railroads.ui.pixel.art.figures import (
    BENT,
    FORTH,
    HANGING,
    RAISED,
    Man,
    Woman,
    child,
    man,
    woman,
)
from railroads.ui.pixel.art.garden_folk import on_a_swing
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.street_parts import egg, lettered, limb

RED, YELLOW = Paint((204, 62, 48)), Paint((236, 186, 58))
BLUE, GREEN = Paint((56, 114, 168)), Paint((72, 134, 88))
ORANGE, WHITE = Paint((228, 124, 44)), Paint((236, 234, 226))
SHEET = Paint((190, 196, 200))
STEEL = Paint((128, 134, 138))
CONCRETE = Paint((186, 180, 168), Stuff.CONCRETE)
SAND = Paint((228, 204, 150))
SEAT = 0.45
BLOOMS = ((226, 70, 74), (238, 178, 60), (226, 128, 176))


def tubes(s: Scene, lines: Iterable[tuple[Vec, Vec]], r: float, paint: Paint) -> None:
    """Bent or straight steel tubes, each from one spot to another."""
    with s.thin():
        for a, b in lines:
            limb(s, (a, b), (r, r), paint, 6)


def sandpit(s: Scene, look: int = 0) -> None:
    """A sandpit in a rim of beams with corners to sit on, a heap, cakes of sand, a bucket and two children at it."""
    half, rim = 1.6, 0.2
    beam, corner = ((RED, YELLOW), (BLUE, ORANGE))[look % 2]
    for side in (-1, 1):
        a, b = sorted((side * half, side * (half - rim)))
        s.box((a, b), (-half, half), (0, 0.32), beam)
        s.box((-half + rim, half - rim), (a, b), (0, 0.32), beam)
    for su, sv in itertools.product((-1, 1), (-1, 1)):
        spot = (
            (su * half, sv * half),
            (su * (half - 0.75), sv * half),
            (su * half, sv * (half - 0.75)),
        )
        s.prism([(u * 1.02, v * 1.02) for u, v in spot], (0.32, 0.37), corner)
    inner = half - rim
    s.face(
        [(-inner, -inner, 0.2), (inner, -inner, 0.2), (inner, inner, 0.2), (-inner, inner, 0.2)],
        SAND,
        (0, 0, 1),
    )
    for u, v, r, high in (
        (0.35, -0.5, 0.62, 0.36),
        (-0.6, 0.62, 0.5, 0.24),
        (0.9, 0.7, 0.36, 0.16),
    ):
        profile = [(0.2 + high * (1 - k * k), r * k) for k in (1.0, 0.75, 0.5, 0.25, 0.0)]
        s.lathe(profile, SAND.toned(1.03), at=(u, v), sides=12)
    for k in range(4):
        s.lathe([(0.2, 0.1), (0.33, 0.075)], SAND.toned(0.94), SAND, (-0.75 + 0.27 * k, -0.95), 9)
    s.lathe(
        [(0.2, 0.09), (0.4, 0.13)],
        (YELLOW, RED)[look % 2],
        Paint((206, 178, 124)),
        (0.75, 0.05),
        10,
    )
    s.bar((0.05, 0.3, 0.24), (0.42, 0.2, 0.28), 0.05, BLUE)
    girl = Woman(
        (232, 120, 120), "full", hair="fair", locks="plaits", seated=True, right=BENT, left=BENT
    )
    boy = Man(
        (238, 196, 70),
        (70, 96, 140),
        seated=True,
        right=BENT,
        left=HANGING,
        hair="brown",
        shorts=True,
    )
    with s.placed(1.3, -1.2, 0.36, 150):
        child(s, lambda one: woman(one, girl), 0.62)
    with s.placed(-1.45, 0.1, 0.32, -10):
        child(s, lambda one: man(one, boy), 0.62)


def slide(s: Scene, look: int = 0) -> None:
    """A slide of sheet metal down from a platform with a ladder behind, a child half way down it."""
    frame, sides = ((BLUE, RED), (GREEN, YELLOW))[look % 2]
    top, foot, wide = 1.7, 0.3, 0.26
    chute = [(-0.75, top), (-0.35, top - 0.06), (1.35, foot + 0.1), (1.75, foot)]
    for (u0, z0), (u1, z1) in itertools.pairwise(chute):
        s.face([(u0, -wide, z0), (u1, -wide, z1), (u1, wide, z1), (u0, wide, z0)], SHEET, (0, 0, 1))
        s.face(
            [
                (u0, -wide, z0 - 0.03),
                (u1, -wide, z1 - 0.03),
                (u1, wide, z1 - 0.03),
                (u0, wide, z0 - 0.03),
            ],
            STEEL,
            (0, 0, -1),
        )
        for v in (-wide, wide):
            s.bar((u0, v, z0 + 0.06), (u1, v, z1 + 0.06), 0.05, sides, 0.18)
    s.box((-1.3, -0.72), (-wide - 0.03, wide + 0.03), (top - 0.05, top), sides)
    legs = [((-1.3, v, 0.0), (-1.3, v, top)) for v in (-wide, wide)]
    legs += [((-0.72, v, 0.0), (-0.72, v, top)) for v in (-wide, wide)]
    legs += [((0.9, v * 1.3, 0.0), (0.9, v, 0.72)) for v in (-wide, wide)]
    legs += [((-2.0, v, 0.0), (-1.3, v, top)) for v in (-wide, wide)]
    tubes(s, legs, 0.032, frame)
    rungs = [(-2.0 + 0.7 * k / 6, 0.0 + top * k / 6) for k in range(1, 6)]
    tubes(s, [((u, -wide, z), (u, wide, z)) for u, z in rungs], 0.024, STEEL)
    for v in (-wide - 0.03, wide + 0.03):
        rail = [(-1.62, v, 1.35), (-1.34, v, 2.35), (-0.78, v, 2.35), (-0.4, v, 1.82)]
        tubes(s, itertools.pairwise(rail), 0.024, frame)
    with s.placed(0.35, 0.0, 1.2, 0, lean=-32):
        on_a_swing(s, look)


def climbing(s: Scene, look: int = 0) -> None:
    """A climbing frame of painted tubes: a cube of cells, or a rocket with fins and a red nose."""
    if look % 2:
        rocket(s)
        return
    n, cell = 3, 0.62
    marks = [cell * (k - n / 2) for k in range(n + 1)]
    levels = [cell * (k + 1) for k in range(n)]
    tubes(s, [((u, v, 0.0), (u, v, levels[-1])) for u in marks for v in marks], 0.026, RED)
    tubes(s, [((marks[0], v, z), (marks[-1], v, z)) for v in marks for z in levels], 0.024, YELLOW)
    tubes(s, [((u, marks[0], z), (u, marks[-1], z)) for u in marks for z in levels], 0.024, BLUE)
    with s.placed(marks[2], 0.0, levels[-1] + 0.02, 180):
        on_a_swing(s, 1)
    boy = Man(
        (70, 134, 96), (206, 188, 150), hair="black", skin=2, right=RAISED, left=RAISED, shorts=True
    )
    with s.placed(marks[-1] + 0.2, marks[1] + 0.3, 0.42, 180):
        child(s, lambda one: man(one, boy), 0.68)


def rocket(s: Scene) -> None:
    around = [math.tau * k / 8 for k in range(8)]
    shape = [(0.0, 0.62), (0.35, 0.72), (1.2, 0.74), (1.9, 0.6), (2.35, 0.36)]

    def at(k: int, step: int) -> Vec:
        z, r = shape[step]
        return r * math.cos(around[k % 8]), r * math.sin(around[k % 8]), z

    steps = range(len(shape))
    tubes(s, [(at(k, i), at(k, i + 1)) for k in range(8) for i in steps[:-1]], 0.026, BLUE)
    tubes(s, [(at(k, i), at(k + 1, i)) for k in range(8) for i in steps[1:]], 0.024, YELLOW)
    s.lathe([(2.35, 0.38), (2.65, 0.26), (2.95, 0.12), (3.15, 0.0)], RED, sides=12)
    s.lathe([(2.29, 0.4), (2.35, 0.4)], WHITE, WHITE, sides=12)
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        c, n = math.cos(a), math.sin(a)
        fin = [(0.72 * c, 0.72 * n, 0.95), (1.2 * c, 1.2 * n, 0.0), (0.68 * c, 0.68 * n, 0.12)]
        s.face(fin, RED, None)
    with s.placed(0.0, 0.0, 1.2):
        s.lathe([(0.0, 0.7), (0.04, 0.7)], ORANGE, ORANGE, sides=12)
    girl = Woman((240, 150, 70), "mini", hair="brown", locks="tail", right=RAISED, left=RAISED)
    with s.placed(0.0, 0.0, 1.24, 215):
        child(s, lambda one: woman(one, girl), 0.6)


def roundabout(s: Scene, look: int = 0) -> None:
    """A roundabout: a disc of plates turning low over the ground, with rails to hold on to and two children on it."""
    for k in range(12):
        a, b = math.tau * k / 12, math.tau * (k + 1) / 12
        plate = [(0.0, 0.0, 0.32)] + [
            (1.15 * math.cos(t), 1.15 * math.sin(t), 0.32) for t in (a, b)
        ]
        s.face(plate, (RED, YELLOW, BLUE)[k // 2 % 3], (0, 0, 1))
    s.lathe([(0.24, 1.12), (0.32, 1.17)], STEEL, sides=20)
    s.post(0, 0, (0.0, 0.92), 0.06, STEEL)
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        c, n = math.cos(a), math.sin(a)
        rail = [(1.05 * c, 1.05 * n, 0.32), (1.05 * c, 1.05 * n, 0.92), (0.0, 0.0, 0.92)]
        tubes(s, itertools.pairwise(rail), 0.026, WHITE)
    for turn, way in ((0.0, 0), (180.0, 1)):
        with s.placed(0, 0, 0, turn), s.placed(0.62, 0.0, 0.34, 100):
            on_a_swing(s, way + look)


def seesaw(s: Scene, look: int = 0) -> None:
    """A plank over a trestle with a child at either end, one up and one down."""
    plank = (YELLOW, GREEN)[look % 2]
    for v in (-0.2, 0.2):
        tubes(s, [((-0.3, v, 0.0), (0.0, v, 0.62)), ((0.3, v, 0.0), (0.0, v, 0.62))], 0.03, RED)
    with s.placed(0.0, 0.0, 0.62, 0, lean=13):
        s.box((-1.75, 1.75), (-0.13, 0.13), (0.0, 0.07), plank)
        for side in (-1, 1):
            tubes(
                s,
                [
                    ((side * 1.12, -0.18, 0.28), (side * 1.12, 0.18, 0.28)),
                    ((side * 1.12, 0.0, 0.05), (side * 1.12, 0.0, 0.28)),
                ],
                0.02,
                STEEL,
            )
            with s.placed(side * 1.5, 0.0, 0.07, 90 + 90 * side):
                on_a_swing(s, look + (side > 0))


CARPETS = (
    ((158, 44, 46), (226, 188, 116), (44, 62, 96)),
    ((52, 78, 118), (228, 206, 160), (170, 60, 52)),
)


def carpet_frame(s: Scene, look: int = 0) -> None:
    """The frame of steel tubes carpets are hung over and beaten: with a carpet and a woman at it, or with two children on its bars."""
    paint, half = (GREEN, BLUE)[look % 2], 1.35
    posts = [((0.0, v, 0.0), (0.0, v, 1.95)) for v in (-half, half)]
    posts += [((0.62, v, 0.0), (0.62, v, 1.1)) for v in (-half, half)]
    posts += [((0.0, v, 1.1), (0.62, v, 1.1)) for v in (-half, half)]
    tubes(s, posts, 0.045, paint)
    tubes(
        s,
        [((0.0, -half, 1.95), (0.0, half, 1.95)), ((0.62, -half, 1.1), (0.62, half, 1.1))],
        0.04,
        paint,
    )
    if look % 2:
        with s.placed(0.0, -0.5, 1.99, 0):
            on_a_swing(s, 0)
        with s.placed(0.62, 0.55, 1.14, 0):
            on_a_swing(s, 1)
        return
    ground, border, field = CARPETS[look // 2 % 2]
    for side in (-1, 1):
        u, drop = side * 0.06, (0.72 if side > 0 else 0.95)
        layers = (
            (1.0, 0.0, 0.0, ground),
            (0.86, 0.09, 0.008, border),
            (0.78, 0.13, 0.014, ground),
            (0.4, 0.34, 0.02, field),
        )
        for wide, rim, out, colour in layers:
            low, high = drop + rim, 2.0 - rim * 0.6
            face = [
                (u + side * out, -wide, low),
                (u + side * out, wide, low),
                (u + side * out, wide, high),
                (u + side * out, -wide, high),
            ]
            s.face(face, Paint(colour), (side, 0, 0))
        s.face(
            [(-0.06, -1.0, 2.0), (0.06, -1.0, 2.0), (0.06, 1.0, 2.0), (-0.06, 1.0, 2.0)],
            Paint(ground),
            (0, 0, 1),
        )
        for v in (-1.0, 1.0):
            edge = [
                (-0.06, v, 0.95),
                (0.0, v, 0.95),
                (0.06, v, 0.72),
                (0.06, v, 2.0),
                (-0.06, v, 2.0),
            ]
            s.face(edge, Paint(ground).toned(0.8), (0, v, 0))
    who = Woman(
        (86, 132, 160),
        "flared",
        hair="grey",
        hat="scarf",
        hat_colour=(206, 80, 66),
        apron=(238, 232, 216),
        right=RAISED,
        left=HANGING,
        shoes=(90, 60, 48),
    )
    with s.placed(-1.05, -0.5, 0.0, 12):
        u, v, z = woman(s, who)["right"]
        tubes(s, [((u, v, z), (u + 0.32, v, z + 0.4))], 0.016, Paint((186, 146, 92)))
        egg(s, (u + 0.42, v, z + 0.52), (0.13, 0.03, 0.17), Paint((196, 156, 100)), 8, 5)


def tennis_table(s: Scene, look: int = 0) -> None:
    """A table for table tennis cast of concrete, with a net of sheet steel and two at play."""
    top = Paint((78, 130, 110), Stuff.CONCRETE)
    s.box((-1.37, 1.37), (-0.76, 0.76), (0.68, 0.76), CONCRETE, top)
    for u in (-0.85, 0.85):
        s.box((u - 0.12, u + 0.12), (-0.55, 0.55), (0.0, 0.68), CONCRETE)
    for line in (
        ((-1.37, 1.37), (-0.015, 0.015)),
        ((-1.37, 1.37), (-0.76, -0.72)),
        ((-1.37, 1.37), (0.72, 0.76)),
    ):
        (a, b), (c, d) = line
        s.face([(a, c, 0.763), (b, c, 0.763), (b, d, 0.763), (a, d, 0.763)], WHITE, (0, 0, 1))
    s.box((-0.015, 0.015), (-0.85, 0.85), (0.76, 0.91), STEEL)
    one = Man(
        (236, 98, 66),
        (70, 88, 130),
        hair="brown",
        locks="long",
        short_sleeves=True,
        shorts=True,
        socks=(240, 238, 230),
        shoes=(236, 234, 228),
        right=BENT,
        left=FORTH,
        stride=0.3,
    )
    two = replace(one, coat=(238, 200, 74), trousers=(60, 104, 84), hair="fair")
    for u, turn, who in ((-1.95, 0, one), (1.95, 180, two)):
        with s.placed(u, 0.15 if turn else -0.15, 0, turn):
            hand = man(s, who)["right"]
            egg(s, (hand[0] + 0.12, hand[1], hand[2] + 0.05), (0.1, 0.02, 0.09), RED, 8, 4)


GRANNY = Woman(
    (112, 84, 120),
    "plain",
    hat="scarf",
    hat_colour=(214, 92, 74),
    hair="grey",
    seated=True,
    right=(0.26, -0.08, -0.26),
    left=(0.26, -0.08, -0.26),
)
"""Who has sat before the stairs since the block was built, and knows all that goes on in it."""


def estate_bench(s: Scene, look: int = 0) -> None:
    """A bench of coloured slats between slabs of concrete: with two old women, a man at his newspaper, a mother, or nobody."""
    kind = look % 4
    slats = (ORANGE, GREEN, YELLOW, RED)[kind]
    with s.thin():
        for u in (-0.17, 0.0, 0.17):
            s.box((u - 0.07, u + 0.07), (-1.0, 1.0), (SEAT - 0.05, SEAT), slats)
        for z in (0.6, 0.78):
            s.box((-0.31, -0.26), (-1.0, 1.0), (z, z + 0.13), slats)
    for v in (-0.78, 0.78):
        s.box((-0.24, 0.24), (v - 0.07, v + 0.07), (0.0, SEAT - 0.05), CONCRETE)
        s.bar((-0.2, v, SEAT - 0.1), (-0.3, v, 0.92), 0.05, STEEL)
    if kind == 0:
        other = replace(GRANNY, dress=(74, 96, 120), hat_colour=(238, 226, 196), hat="scarf")
        for v, who, turn in ((-0.42, GRANNY, 14), (0.42, other, -14)):
            with s.placed(0.0, v, SEAT, turn):
                woman(s, who)
        s.box((-0.1, 0.16), (0.78, 0.96), (SEAT, SEAT + 0.24), Paint((96, 66, 48)))
    elif kind == 1:
        reader = Man(
            (120, 128, 110),
            (88, 80, 76),
            hat="cap",
            hat_colour=(96, 92, 88),
            hair="grey",
            seated=True,
            right=(0.34, -0.06, -0.16),
            left=(0.34, -0.06, -0.16),
        )
        with s.placed(0.0, 0.2, SEAT):
            man(s, reader)
            for side in (-1, 1):
                page = [
                    (0.40, 0.0, 0.28),
                    (0.34, side * 0.26, 0.28),
                    (0.34, side * 0.26, 0.66),
                    (0.40, 0.0, 0.66),
                ]
                s.face(page, WHITE, (1, 0, 0))
                s.face(page, WHITE.toned(0.9), (-1, 0, 0))
    elif kind == 2:
        mother = Woman(
            (232, 128, 92),
            "mini",
            hair="brown",
            locks="long",
            seated=True,
            stockings=(214, 176, 146),
            right=(0.26, -0.10, -0.32),
            left=HANGING,
        )
        with s.placed(0.0, -0.3, SEAT):
            woman(s, mother)
        boy = Man(
            (70, 118, 168),
            (96, 84, 74),
            hair="fair",
            seated=True,
            right=(0.2, 0.0, -0.3),
            left=HANGING,
        )
        with s.placed(0.02, 0.42, SEAT - 0.04):
            child(s, lambda one: man(one, boy), 0.64)


def bowl(s: Scene, look: int = 0) -> None:
    """A bowl of concrete planted with flowers."""
    rng, bloom, leaf = random.Random(look), Paint(BLOOMS[look % 3]), Paint((84, 122, 58))
    s.lathe(
        [(0.0, 0.4), (0.12, 0.42), (0.5, 0.86), (0.56, 0.86)],
        CONCRETE,
        Paint((86, 64, 46)),
        sides=18,
    )
    for k in range(70):
        r, a = 0.78 * math.sqrt((k + 0.5) / 70), 2.399963 * k
        z, big = 0.84 - 0.36 * (r / 0.78) ** 2, rng.uniform(0.09, 0.13)
        spot = r * math.cos(a), r * math.sin(a), z + rng.uniform(-0.03, 0.04)
        paint = leaf if k % 3 == 0 else bloom
        egg(s, spot, (big, big, 0.8 * big), paint.toned(rng.uniform(0.9, 1.1)), 5, 3)


def goal(s: Scene, look: int = 0) -> None:
    """A football goal of white tubes as children have it, with a net."""
    half, high = 1.5, 1.7
    frame = [
        ((0, -half, 0), (0, -half, high)),
        ((0, half, 0), (0, half, high)),
        ((0, -half, high), (0, half, high)),
    ]
    tubes(s, frame, 0.045, WHITE)
    back = [((0, v, high), (-0.9, v, 0.0)) for v in (-half, half)] + [
        ((-0.9, -half, 0.04), (-0.9, half, 0.04))
    ]
    tubes(s, back, 0.025, WHITE.toned(0.9))
    net = WHITE.toned(0.92)
    for k in range(1, 10):
        v = -half + 2 * half * k / 10
        s.rope((0, v, high), (-0.9, v, 0.03), 0.012, net)
    for k in range(1, 7):
        z, u = high * (1 - k / 7), -0.9 * k / 7
        s.rope((u, -half, z), (u, half, z), 0.012, net)


def bins(s: Scene, look: int = 0) -> None:
    """The place for the bins: three on wheels, with their lids, between low walls of concrete slabs."""
    s.box((-1.0, -0.86), (-2.3, 2.3), (0.0, 1.25), CONCRETE)
    for v in (-2.3, 2.16):
        s.box((-0.86, 0.95), (v, v + 0.14), (0.0, 1.25), CONCRETE)
    for v in (-1.15, 0.0, 1.15):
        s.box((-1.02, -1.0), (v - 0.03, v + 0.03), (0.02, 1.22), CONCRETE.toned(0.7))
    floor = [(-0.86, -2.16, 0.05), (0.95, -2.16, 0.05), (0.95, 2.16, 0.05), (-0.86, 2.16, 0.05)]
    s.face(floor, CONCRETE.toned(0.9), (0, 0, 1))
    for k, paint in enumerate(
        (Paint((146, 154, 158), Stuff.SEAMED), GREEN, Paint((146, 154, 158), Stuff.SEAMED))
    ):
        v = -1.4 + 1.4 * k
        with s.placed(0.0, v, 0.0, (4, -5, 2)[k]):
            s.box((-0.45, 0.45), (-0.55, 0.55), (0.18, 1.05), paint)
            s.box((-0.48, 0.48), (-0.59, 0.59), (1.0, 1.08), paint.toned(0.9))
            hump = [(-0.46, 1.08), (-0.26, 1.24), (0.26, 1.24), (0.46, 1.08)]
            for (a, y), (b, z) in itertools.pairwise(hump):
                s.face(
                    [(a, -0.56, y), (b, -0.56, z), (b, 0.56, z), (a, 0.56, y)],
                    paint.toned(1.06),
                    (y - z, 0, 1),
                )
            for side in (-0.56, 0.56):
                s.face([(u, side, z) for u, z in hump], paint.toned(0.94), (0, side, 0))
            for u, w in itertools.product((-0.34, 0.34), (-0.44, 0.44)):
                s.post(u, w, (0.0, 0.18), 0.07, Paint((52, 52, 54)))
    s.box((0.2, 0.62), (1.2, 1.7), (0.05, 0.42), Paint((186, 146, 98)))


def bus_stop(s: Scene, look: int = 0) -> None:
    """A shelter of steel and glass under a coloured roof with a bench and two waiting in it, and the stop's sign on its post."""
    paint = (ORANGE, BLUE)[look % 2]
    back, front, half = -0.75, 0.75, 2.1
    s.box(
        (back - 0.15, front + 0.25),
        (-half - 0.2, half + 0.2),
        (2.35, 2.5),
        paint,
        WHITE.toned(0.86),
    )
    s.box((back - 0.17, front + 0.27), (-half - 0.22, half + 0.22), (2.42, 2.46), WHITE)
    posts = [((u, v, 0.0), (u, v, 2.35)) for u in (back, 0.45) for v in (-half, half)]
    posts.append(((back, 0.0, 0.0), (back, 0.0, 2.35)))
    tubes(s, posts, 0.045, STEEL)
    with s.clear():
        glass = Paint((170, 196, 204), Stuff.PANE)
        for a, b in ((-half, 0.0), (0.0, half)):
            s.face([(back, a, 0.35), (back, b, 0.35), (back, b, 2.2), (back, a, 2.2)], glass, None)
        for v in (-half, half):
            s.face([(back, v, 0.35), (0.45, v, 0.35), (0.45, v, 2.2), (back, v, 2.2)], glass, None)
    for z in (0.32, 2.2):
        s.bar((back, -half, z), (back, half, z), 0.05, STEEL)
        for v in (-half, half):
            s.bar((back, v, z), (0.45, v, z), 0.05, STEEL)
    for u in (-0.55, -0.38, -0.21):
        s.box((u - 0.07, u + 0.07), (-1.7, 1.0), (SEAT - 0.05, SEAT), paint)
    for v in (-1.4, 0.7):
        s.box((-0.6, -0.16), (v - 0.05, v + 0.05), (0.0, SEAT - 0.05), STEEL)
    with s.placed(-0.36, -1.0, SEAT):
        woman(s, replace(GRANNY, dress=(96, 122, 96), hat="scarf", hat_colour=(238, 214, 120)))
    waiting = Man(
        (58, 92, 146), (112, 104, 96), hair="black", right=HANGING, left=HANGING, stride=0.05
    )
    with s.placed(0.15, 1.35, 0.0, 8):
        man(s, waiting)
    u, v, wide = 1.2, 3.0, 0.32
    tubes(s, [((u, v, 0.0), (u, v, 2.5))], 0.035, STEEL)
    s.box((u - wide, u + wide), (v - wide, v + wide), (2.45, 3.0), YELLOW)
    ink = Paint((40, 44, 52))
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        middle = (u + a * wide, v + b * wide, 2.72)
        lettered(s, "BUS", middle, (b, -a, 0), (0, 0, 1), (0.14, 0.3), ink, 0.006)


ESTATE_THINGS: dict[str, tuple[Callable[..., None], int, float]] = {
    "sandpit": (sandpit, 2, 1.5),
    "slide": (slide, 2, 1.5),
    "climbing": (climbing, 2, 1.5),
    "roundabout": (roundabout, 2, 1.5),
    "seesaw": (seesaw, 2, 1.5),
    "carpet_frame": (carpet_frame, 4, 1.25),
    "tennis_table": (tennis_table, 1, 1.0),
    "estate_bench": (estate_bench, 4, 1.0),
    "bowl": (bowl, 3, 1.0),
    "goal": (goal, 1, 1.25),
    "bins": (bins, 1, 1.0),
    "bus_stop": (bus_stop, 2, 1.0),
}
"""What builds each, how many looks it has and how many times its true size it stands: what people use half as big again, as the game
draws all that stands in gardens and on squares."""


def room() -> dict[str, tuple[float, float]]:
    """How far each reaches from its middle ahead and to either side."""
    own: Sequence[tuple[str, float, float]] = (
        ("sandpit", 1.7, 1.7),
        ("slide", 2.1, 0.5),
        ("climbing", 1.2, 1.2),
        ("roundabout", 1.2, 1.2),
        ("seesaw", 1.9, 0.4),
        ("carpet_frame", 1.0, 1.5),
        ("tennis_table", 2.4, 1.0),
        ("estate_bench", 0.6, 1.0),
        ("bowl", 0.9, 0.9),
        ("goal", 1.0, 1.6),
        ("bins", 1.1, 2.4),
        ("bus_stop", 1.5, 3.3),
    )
    return {kind: (a * ESTATE_THINGS[kind][2], b * ESTATE_THINGS[kind][2]) for kind, a, b in own}
