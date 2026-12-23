"""The Union Pacific's Big Boy No. 4014 of 1941, two engines of eight coupled wheels under one boiler, with her tender on
fourteen wheels.

Shape and sizes are the old game's drawing's (`BigBoy` in `trains.py`, measured off a photograph of her broadside). After
photographs of her on the road in 2019 and 2024 everything else is drawn anew: the black jacket with its bands, plugs and rails
and the graphite smokebox with its clamped door, the deck with the headlight, the air pumps behind their louvred shield and the
cast pilot, the exhaust and steam pipes along her sides, the firebox's stayed sheets, both engines on their Boxpok wheels, the
cylinders in their jackets, the cab, and her tender's rivets, boxes and ladders. x is forward, y to her left and z up from the
rails.
"""

import math
import sys
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    RUBBER,
    Motion,
    backhead,
    brakes,
    cab_floor,
    cab_side,
    grille,
    jumper,
    knuckle,
    sand_pipe,
    seat,
)
from old_drawing import Old
from steam_parts import clad_cylinder
from train_kit import (
    BRASS,
    REST,
    Outline,
    Paint,
    Point,
    Train,
    around,
    rect,
    rounded,
    spaced,
)
from train_parts import heads, joint, nut, side

JACKET = Paint((32, 32, 34), "gloss")
BLACK = Paint((33, 33, 36), "gloss")
DULL = Paint((40, 40, 43), "matte")
GRAPHITE = Paint((98, 97, 95), "matte")
SHEETS = Paint((106, 106, 106), "matte")
RIVET = Paint((74, 74, 78))
FRAME = Paint((34, 34, 37), "iron")
WHEEL = Paint((56, 56, 58))
TYRE = Paint((112, 112, 114), "iron")
STEEL = Paint((176, 178, 180), "metal")
ROD = Paint((172, 164, 142))
COVER = Paint((158, 140, 106), "metal")
PIPE = Paint((38, 38, 41), "gloss")
CAST = Paint((74, 73, 72), "matte")
CAP = Paint((206, 206, 202))
WHITE = Paint((236, 236, 230))
AMBER = Paint((236, 142, 50), "glass")
LAMP = Paint((252, 236, 180), "glass")
BELL = Paint((150, 122, 66), "metal")
INSIDE = Paint((74, 88, 80))
FLOOR = Paint((92, 74, 58), "matte")
SOOT = Paint((14, 14, 15), "matte")

R, THROW, ANGLE = 0.864, 0.406, 60.0
FRONT, REAR = (1.685, 3.557, 5.414, 7.286), (-7.157, -5.299, -3.427, -1.555)
TOP, BOARD, DECK, WIDE = 4.817, 2.952, 2.563, 1.685
SMOKE = (4.925, 9.216)
AXIS, SMOKE_R = 3.542, 1.152
CAB = (-13.018, -10.31)


def girth(x: float) -> tuple[float, float]:
    """The boiler's radius and how high its middle is at a place along it."""
    if x >= SMOKE[0]:
        return SMOKE_R, AXIS
    share = min(1.0, max(0.0, (2.16 - x) / 2.16))
    r = 1.26 + 0.101 * share
    top = TOP - 0.2376 * min(1.0, max(0.0, (-6.05 - x) / 4.26))
    return r, top - r


def on(x: float, a: float, s: int = 1, lift: float = 0.0) -> tuple[Vector, Vector]:
    """A spot on the boiler `a` degrees up from its middle on side s, and the way it faces there."""
    r, z = girth(x)
    c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
    return Vector((x, s * (r + lift) * c, z + (r + lift) * n)), Vector((0, s * c, n))


def level(x: float, z: float) -> float:
    """How many degrees up the boiler a height is."""
    r, middle = girth(x)
    return math.degrees(math.asin(max(-1.0, min(1.0, (z - middle) / r))))


def strip(
    t: Train, a: float, b: float, paint: Paint, lift: float, low: float = -25.0, n: int = 40
) -> None:
    """The boiler's skin from one place to another, or a band over it."""
    for k in range(n):
        u, v = low + (180 - 2 * low) * k / n, low + (180 - 2 * low) * (k + 1) / n
        four = [on(x, h, 1, lift)[0] for x, h in ((a, u), (b, u), (b, v), (a, v))]
        t.face(four, paint, on(a, (u + v) / 2)[1])


def boiler(t: Train) -> None:
    """The jacketed boiler and firebox, the smokebox, what stands along their top and the rails and pipes along their sides."""
    for a, b in ((0.0, 2.16), (2.16, SMOKE[0]), (-4.766, 0.0)):
        strip(t, a, b, JACKET, 0.0)
    for a, b in ((-10.4, -6.05), (-6.05, -4.766)):
        strip(t, a, b, JACKET, 0.02, 0.0)
        for s in (1, -1):
            four = [
                (x, s * (girth(x)[0] + 0.02), z)
                for x, z in ((a, 2.9), (b, 2.9), (b, girth(b)[1]), (a, girth(a)[1]))
            ]
            t.face(four, JACKET, (0, s, 0))
    r, z = girth(-4.766)
    t.sheet(
        "front",
        [(r + 0.02, 2.9), *[(r * math.cos(q) * 1.015, z + r * math.sin(q) * 1.015) for q in [math.pi * k / 24 for k in range(25)]], (-r - 0.02, 2.9)],
        (-4.78, -4.76), JACKET,
    )  # fmt: skip
    ring = [
        (0.0, SMOKE_R + 0.055), (0.05, SMOKE_R + 0.055), (0.055, SMOKE_R), (2.1, SMOKE_R), (2.105, SMOKE_R + 0.012), (2.2, SMOKE_R + 0.012),
        (2.205, SMOKE_R), (4.2, SMOKE_R), (4.205, SMOKE_R + 0.028), (4.291, SMOKE_R + 0.028), (4.296, SMOKE_R - 0.02),
    ]  # fmt: skip
    t.turned((SMOKE[0], 0, AXIS), (99, 0, AXIS), ring, GRAPHITE, 64, caps=False)
    with t.fine():
        for x in (4.0, 3.05, 2.16, 1.1, 0.0, -1.05, -2.1, -3.15, -4.2, -5.4, -6.8, -8.2, -9.4):
            low = -20.0 if x > -4.7 else 0.0
            up = 0.0 if x > -4.7 else 0.02
            strip(t, x - 0.03, x + 0.03, DULL.shaded(1.05), up + 0.007, low, 36)
            for s in (1, -1):
                for a in (20.0, 62.0):
                    p, n = on(x, a, s, up + 0.02)
                    q, _ = on(x, a + 6.0, s, up + 0.02)
                    t.tube(p, q, 0.013, DULL, 7)
        for x in (4.985, 7.08, 9.17):
            spots = [p for p in around((x, 0, AXIS), (1, 0, 0), SMOKE_R + 0.01, 64) if p.z > 2.95]
            for p in spots:
                heads(t, [p], (0, p.y, p.z - AXIS), GRAPHITE.shaded(0.8), 0.014)
    for s in (1, -1):
        for x in (-9.0, -7.95, -6.75, -5.5, -4.3, -3.2, -2.2, -1.3):
            p, n = on(x, 33.0 if x > -8.5 else 28.0, s, 0.02 if x < -4.7 else 0.0)
            line = [(0.0, 0.066), (0.014, 0.06), (0.014, 0.04), (0.004, 0.04)]
            t.turned(p, p + n, line, STEEL, 18, caps=False)
            t.turned(
                p,
                p + n,
                [(0.005, 0.04), (0.005, 0.02), (0.03, 0.02), (0.03, 0.0)],
                JACKET,
                10,
                caps=False,
            )
    _rails(t)
    _mountings(t)


def _rails(t: Train) -> None:
    """The two rails along either side of the boiler on their brackets, the upper one bending down over the smokebox's front."""
    for s in (1, -1):
        line, posts = [], []
        for x in (-10.2, -8.0, -6.0, -4.0, -2.0, 0.0, 2.2, 4.4, 5.0, 7.0, 8.9):
            line.append(on(x, level(x, 4.33), s, 0.13)[0])
        line += [(9.35, s * 1.0, 4.12), (9.6, s * 1.16, 3.84), (9.62, s * 1.22, DECK)]
        t.pipe(line, 0.024, BLACK, 9, 0.12)
        low = [on(x, level(x, 3.88), s, 0.11)[0] for x in (-1.0, 1.0, 2.6, 4.4, 5.9)]
        t.pipe(low, 0.018, BLACK, 8, 0.05)
        for x in [-9.7 + 1.06 * k for k in range(18)]:
            a = level(x, 4.33)
            p, n = on(x, a, s)
            q, _ = on(x, a, s, 0.13)
            posts.append((p, q))
        for x in (-0.6, 0.7, 2.0, 3.2, 4.5, 5.7):
            a = level(x, 3.88)
            posts.append((on(x, a, s)[0], on(x, a, s, 0.11)[0]))
        for p, q in posts:
            t.bar([p, q], 0.045, 0.02, BLACK, (1, 0, 0))
        with t.fine():
            for p, q in posts:
                n = (Vector(q) - Vector(p)).normalized()
                t.turned(q - n * 0.03, q + n, [(0.0, 0.034), (0.05, 0.034), (0.058, 0.0)], BLACK, 9)
            for x, a, w, h in (
                (3.6, 5.0, 0.24, 0.2),
                (0.6, 5.0, 0.24, 0.2),
                (3.0, 34.0, 0.3, 0.2),
                (3.7, 34.0, 0.3, 0.2),
                (-2.9, 40.0, 0.26, 0.2),
                (-3.4, 40.0, 0.26, 0.2),
            ):
                p, n = on(x, a, s, 0.004)
                up = Vector((0, -n.z * s, abs(n.y))) if s > 0 else Vector((0, n.z, abs(n.y)))
                up = Vector((0, -s * n.z, s * n.y))
                four = [
                    p + Vector((u, 0, 0)) + up * v
                    for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))
                ]
                t.face(four, JACKET.shaded(1.35), n)
                for u, v in ((-0.42, -0.4), (0.42, -0.4), (0.42, 0.4), (-0.42, 0.4)):
                    heads(t, [p + Vector((u * w, 0, 0)) + up * v * h], n, JACKET.shaded(1.9), 0.013)
            p, n = on(8.82, -1.0, s, 0.002)
            t.box(
                (8.6, 9.02),
                tuple(sorted((s * 1.13, s * 1.162))),
                (3.43, 3.68),
                GRAPHITE.shaded(0.9),
                0.008,
            )
            t.box((8.64, 8.98), tuple(sorted((s * 1.14, s * 1.165))), (3.47, 3.64), SOOT)
            for x, words in (
                (6.15, ("AMERICAN", "LOCOMOTIVE", "COMPANY")),
                (7.47, ("BUILT 1941", "SCHENECTADY", "NEW YORK")),
            ):
                t.box(
                    (x - 0.22, x + 0.22),
                    tuple(sorted((s * 1.14, s * 1.17))),
                    (3.44, 3.66),
                    GRAPHITE.shaded(0.75),
                    0.006,
                )
                for k, word in enumerate(words):
                    t.lettering(
                        word,
                        "left" if s > 0 else "right",
                        s * 1.17,
                        (x, 3.61 - 0.06 * k),
                        0.034,
                        STEEL.shaded(0.8),
                        "gill",
                        depth=0.002,
                    )
            blow = [
                on(5.05, 5.0, s, 0.03)[0],
                on(6.0, 1.0, s, 0.04)[0],
                on(6.6, -10.0, s, 0.04)[0],
                on(7.0, -24.0, s, 0.03)[0],
            ]
            t.pipe(blow, 0.028, GRAPHITE.shaded(0.85), 9, 0.2)


def _mound(
    t: Train, x: tuple[float, float], half: float, high: float, paint: Paint, round_: float = 0.17
) -> None:
    """A flat dome along the boiler's top with round corners and a rounded brow."""
    a, b = x
    foot = min(girth(u)[1] + math.sqrt(girth(u)[0] ** 2 - half**2) for u in x) - 0.05
    rows = []
    for up, by in (
        (0.0, 0.0),
        (high - foot - 0.12, 0.0),
        (high - foot - 0.055, 0.018),
        (high - foot - 0.018, 0.055),
        (high - foot, 0.12),
    ):
        plan = rounded(rect(a + by, b - by, -half + by, half - by), round_, 6)
        rows.append([(u, v, foot + up) for u, v in plan])
    t.loft(rows, paint)
    with t.fine():
        plan = rounded(rect(a - 0.03, b + 0.03, -half - 0.03, half + 0.03), round_ + 0.03, 5)
        for u, v in plan[::2]:
            r, z = girth(u)
            heads(t, [(u, v, z + math.sqrt(r * r - v * v))], (0, v, r), paint.shaded(1.5), 0.014)


def _mountings(t: Train) -> None:
    """The sand domes, the steam dome, the turret before the cab, the safety valves, the whistle and the box round her stacks."""
    for x, half, high in (
        ((1.8, 4.27), 0.5, 5.0),
        ((-0.21, 0.98), 0.42, 4.965),
        ((-4.74, -2.15), 0.5, 4.97),
    ):
        _mound(t, x, half, high, JACKET, 0.2 if half > 0.45 else 0.3)
    _mound(t, (-10.5, -7.7), 0.55, 4.79, JACKET, 0.2)
    with t.fine():
        for x in (2.45, 3.6, -4.1, -2.8):
            t.turned(
                (x, 0, 4.96),
                (x, 0, 9),
                [(0.0, 0.17), (0.06, 0.17), (0.07, 0.14), (0.085, 0.14), (0.09, 0.0)],
                JACKET.shaded(1.2),
                24,
                caps=False,
            )
            t.tube((x - 0.12, 0, 5.055), (x + 0.12, 0, 5.055), 0.012, BLACK, 7)
        for s in (1, -1):
            for a, b in ((1.95, 4.1), (-4.6, -2.3)):
                t.pipe([(a, s * 0.53, 4.72), (b, s * 0.53, 4.72)], 0.012, BLACK, 7)
            for x, foot in (
                (2.2, 1.685),
                (2.9, 3.557),
                (3.6, 5.414),
                (-4.3, -5.299),
                (-3.4, -3.427),
                (-2.6, -1.555),
            ):
                path = [on(x, a, s, 0.03)[0] for a in (63, 50, 35, 20, 5)]
                path += [
                    (x + (foot + 0.5 - x) * k / 3, s * 1.42, 3.15 - 0.09 * k) for k in range(1, 4)
                ]
                t.pipe(path, 0.021, DULL, 7, 0.1)
    for x, high, r in ((-1.1, 0.19, 0.085), (-0.86, 0.15, 0.095), (-0.62, 0.15, 0.095)):
        z = girth(x)[0] + girth(x)[1]
        line = [
            (-0.02, 0.8 * r),
            (0.03, 0.8 * r),
            (0.035, 1.25 * r),
            (0.06, 1.25 * r),
            (0.065, r),
            (high - 0.03, r),
            (high - 0.02, 1.15 * r),
            (high, 1.1 * r),
            (high + 0.012, 0.0),
        ]
        t.turned((x, 0, z), (x, 0, 9), line, BELL.shaded(0.7), 18, caps=False)
    a, b, half, high = 6.32, 8.4, 0.5, 5.03
    plan = rounded(rect(a, b, -half, half), 0.16, 6)
    foot = AXIS + math.sqrt(SMOKE_R**2 - half**2) - 0.03
    rows = [[(u, v, z) for u, v in plan] for z in (foot, high - 0.03)]
    rows += [
        [
            (u, v, high)
            for u, v in rounded(rect(a + 0.02, b - 0.02, -half + 0.02, half - 0.02), 0.15, 6)
        ]
    ]
    t.loft(rows, GRAPHITE)
    for x in (6.93, 7.79):
        t.turned(
            (x, 0, high - 0.35),
            (x, 0, 9),
            [(0.355, 0.36), (0.385, 0.35), (0.385, 0.31), (0.1, 0.3), (0.1, 0.0)],
            GRAPHITE.shaded(0.8),
            32,
            caps=False,
        )
        t.turned((x, 0, high), (x, 0, 9), [(0.004, 0.31), (0.004, 0.0)], SOOT, 32, caps=False)
    with t.fine():
        for s in (1, -1):
            for x in (6.75, 7.36, 7.97):
                t.box(
                    (x - 0.03, x + 0.03),
                    tuple(sorted((s * half, s * (half + 0.05)))),
                    (4.62, 4.98),
                    GRAPHITE.shaded(0.85),
                    0.006,
                )
            heads(
                t,
                spaced((a + 0.15, s * half, 4.6), (b - 0.15, s * half, 4.6), 0.15),
                (0, s, 0),
                GRAPHITE.shaded(0.8),
                0.014,
            )
        t.tube((5.55, 0.32, 4.6), (5.55, 0.32, 4.95), 0.05, GRAPHITE.shaded(0.8), 12)
        t.handwheel((5.55, 0.32, 5.02), (0, 0, 1), 0.09, BLACK, 5)


def smokebox_front(t: Train) -> None:
    """The big round door in its ring of clamps, the number boards, the bell and the lamps at its top."""
    x = SMOKE[1]
    door = [
        (0.0, SMOKE_R + 0.028),
        (0.03, SMOKE_R + 0.02),
        (0.03, 1.06),
        (0.05, 1.05),
        (0.058, 1.02),
        (0.07, 0.8),
        (0.084, 0.4),
        (0.09, 0.0),
    ]
    t.turned((x, 0, AXIS), (99, 0, AXIS), door, GRAPHITE, 64, caps=False)
    for k in range(34):
        a = math.tau * (k + 0.5) / 34
        y, z = math.cos(a), math.sin(a)
        if AXIS + z < DECK:
            continue
        with t.leaning((x + 0.03, 1.07 * y, AXIS + 1.07 * z), (0, y, z)):
            t.box((0.0, 0.05), (-0.028, 0.028), (-0.075, 0.045), GRAPHITE.shaded(0.72), 0.01)
        with t.fine():
            nut(t, (x + 0.08, 1.075 * y, AXIS + 1.075 * z), (1, 0, 0), GRAPHITE.shaded(0.62), 0.02)
    t.handrail(
        [(x + 0.16, -0.72, AXIS + 0.3), (x + 0.16, 0.72, AXIS + 0.3)],
        [((x + 0.06, y, AXIS + 0.3), (x + 0.16, y, AXIS + 0.3)) for y in (-0.7, 0.0, 0.7)],
        GRAPHITE.shaded(0.7),
        0.02,
    )
    for z in (0.62, -0.62):
        t.box(
            (x + 0.06, x + 0.085),
            (0.12, 1.06),
            (AXIS + z - 0.05, AXIS + z + 0.05),
            GRAPHITE.shaded(0.85),
            0.008,
        )
        t.tube(
            (x + 0.07, 1.1, AXIS + z - 0.09),
            (x + 0.07, 1.1, AXIS + z + 0.09),
            0.035,
            GRAPHITE.shaded(0.75),
            12,
        )
        with t.fine():
            heads(
                t,
                [(x + 0.085, y, AXIS + z) for y in (0.2, 0.42, 0.64, 0.86)],
                (1, 0, 0),
                GRAPHITE.shaded(0.6),
                0.018,
            )
    for s in (1, -1):
        with t.moved(x - 0.02, s * 0.66, 4.66, s * 34.0):
            t.box((-0.12, 0.13), (-0.34, 0.34), (0.0, 0.3), BLACK, 0.012)
            t.box((0.13, 0.14), (-0.32, 0.32), (0.02, 0.28), DULL)
            t.lettering(
                "X4014", "front", 0.14, (0.0, 0.15), 0.19, WHITE, "block", length=0.56, bold=0.02
            )
            t.box((-0.05, 0.05), (-0.05, 0.05), (-0.14, 0.0), GRAPHITE.shaded(0.8))
        p = (x + 0.1, s * 0.9, 4.42)
        t.box(
            (x - 0.05, x + 0.05),
            tuple(sorted((s * 0.84, s * 0.96))),
            (4.3, 4.42),
            GRAPHITE.shaded(0.8),
            0.01,
        )
        t.turned(
            (x - 0.05, p[1], p[2]),
            (99, p[1], p[2]),
            [
                (0.0, 0.07),
                (0.02, 0.085),
                (0.15, 0.085),
                (0.16, 0.095),
                (0.19, 0.095),
                (0.19, 0.075),
            ],
            BLACK,
            20,
            caps=False,
        )
        t.turned(
            (x + 0.13, p[1], p[2]),
            (99, p[1], p[2]),
            [(0.0, 0.076), (0.025, 0.06), (0.035, 0.0)],
            AMBER,
            18,
            caps=False,
        )
    x0 = x + 0.14
    for y in (-0.21, 0.21):
        t.pipe(
            [(x - 0.12, y, 4.64), (x - 0.02, y, 4.86), (x0, y, 4.93)],
            0.032,
            GRAPHITE.shaded(0.78),
            9,
            0.08,
        )
        t.turned((x0, y - 0.05, 4.93), (x0, y + 0.05, 4.93), [(0.0, 0.05), (0.1, 0.05)], BLACK, 14)
    t.pipe(
        [(x0, -0.2, 4.93), (x0, -0.15, 5.02), (x0, 0.0, 5.055), (x0, 0.15, 5.02), (x0, 0.2, 4.93)],
        0.027,
        BLACK,
        9,
        0.05,
    )
    bell = [
        (0.0, 0.0),
        (0.005, 0.045),
        (0.03, 0.085),
        (0.075, 0.105),
        (0.17, 0.12),
        (0.25, 0.145),
        (0.31, 0.195),
        (0.335, 0.2),
        (0.335, 0.175),
        (0.24, 0.12),
        (0.1, 0.09),
        (0.06, 0.0),
    ]
    t.turned((x0, 0, 5.03), (x0, 0, 0), bell, BELL, 32, caps=False)
    t.ball((x0, 0, 4.69), 0.04, FRAME, 10)


def deck(t: Train) -> None:
    """The deck before the smokebox with its rails and the headlight, the air pumps, the shield with its louvred doors, the beam
    and the cast pilot."""
    t.box((9.05, 11.35), (-1.62, 1.62), (DECK - 0.04, DECK), DULL, 0.008)
    t.box((9.05, 11.35), (-0.75, 0.75), (1.9, DECK - 0.04), FRAME)
    with t.fine():
        for x in (9.6, 10.2, 10.8):
            t.box((x - 0.004, x + 0.004), (-1.6, 1.6), (DECK, DECK + 0.002), SOOT)
            for d in (-0.05, 0.05):
                heads(
                    t,
                    spaced((x + d, -1.55, DECK), (x + d, 1.55, DECK), 0.16),
                    (0, 0, 1),
                    DULL.shaded(1.4),
                    0.013,
                )
    for s in (1, -1):
        y = s * 1.56
        rail = [
            (9.66, y, DECK),
            (9.66, y, 3.46),
            (11.0, y, 3.46),
            (12.02, y, 2.66),
            (12.24, s * 1.4, 1.6),
        ]
        t.pipe(rail, 0.027, BLACK, 9, 0.1)
        t.tube((10.95, y, DECK), (10.95, y, 3.46), 0.024, BLACK, 8)
        t.tube((10.3, y, DECK), (10.3, y, 3.46), 0.02, BLACK, 8)
        t.pipe([(10.95, y, 3.0), (10.4, s * 1.15, DECK)], 0.024, BLACK, 8, 0)
        t.box(
            (9.2, 9.95),
            tuple(sorted((s * 1.0, s * 1.66))),
            (DECK - 0.42, DECK - 0.04),
            BLACK,
            0.012,
        )
        t.box((10.1, 11.3), tuple(sorted((s * 1.45, s * 1.62))), (DECK - 0.12, DECK - 0.04), FRAME)
    loop = [(10.86, -0.74, DECK), (10.86, -0.74, 3.48), (10.86, 0.74, 3.48), (10.86, 0.74, DECK)]
    t.pipe(loop, 0.027, BLACK, 9, 0.12)
    for y in (-0.2, 0.2):
        t.sheet(
            "side",
            [
                (10.72, DECK),
                (11.24, DECK),
                (11.08, 2.78),
                (11.05, 2.86),
                (10.85, 2.86),
                (10.84, 2.78),
            ],
            (y - 0.02, y + 0.02),
            BLACK,
        )
    x, z = 10.8, 3.1
    lamp = [
        (0.0, 0.0),
        (0.0, 0.15),
        (0.03, 0.2),
        (0.1, 0.235),
        (0.4, 0.245),
        (0.405, 0.262),
        (0.44, 0.262),
        (0.44, 0.235),
        (0.4, 0.225),
    ]
    t.turned((x, 0, z), (99, 0, z), lamp, BLACK, 36, caps=False)
    t.turned(
        (x, 0, z), (99, 0, z), [(0.405, 0.226), (0.425, 0.14), (0.432, 0.0)], LAMP, 32, caps=False
    )
    for s in (1, -1):
        with t.moved(x + 0.2, s * 0.42, z - 0.1, s * 20.0):
            t.box((-0.06, 0.06), (-0.17, 0.17), (0.0, 0.2), BLACK, 0.01)
            t.lettering("4014", "front", 0.06, (0.0, 0.1), 0.11, WHITE, "block", bold=0.02)
    _pumps(t)
    _shield(t)
    _pilot(t)


def _pumps(t: Train) -> None:
    """Two compound air pumps side by side behind the shield, and the ribbed cooler over them."""
    for y in (-0.62, 0.62):
        for d, r in ((-0.21, 0.19), (0.21, 0.17)):
            for low, high, big in ((1.56, 1.98, r), (2.12, 2.52, r * 1.04)):
                line = [
                    (0.0, big + 0.025),
                    (0.05, big + 0.025),
                    (0.055, big),
                    (high - low - 0.055, big),
                    (high - low - 0.05, big + 0.025),
                    (high - low, big + 0.025),
                    (high - low + 0.02, 0.6 * big),
                    (high - low + 0.03, 0.0),
                ]
                t.turned((11.7, y + d, low), (11.7, y + d, 9), line, PIPE, 22, caps=False)
                with t.fine():
                    for p in around((11.7, y + d, high), (0, 0, 1), big + 0.004, 8):
                        nut(t, p, (0, 0, 1), FRAME.shaded(1.4), 0.014)
            t.box((11.6, 11.8), (y + d - 0.09, y + d + 0.09), (1.98, 2.12), FRAME)
    for z in (2.62, 2.75):
        t.tube((11.98, -0.44, z), (11.98, 0.44, z), 0.045, PIPE, 12)
        with t.fine():
            for k in range(26):
                y = -0.41 + 0.0328 * k
                t.turned((11.98, y, z), (11.98, y + 1, z), [(0.0, 0.066), (0.012, 0.066)], PIPE, 12)
        for s in (1, -1):
            t.pipe(
                [
                    (11.98, s * 0.44, z),
                    (11.98, s * 0.6, z),
                    (11.86, s * 0.66, z),
                    (11.76, s * 0.66, 2.5),
                ],
                0.034,
                PIPE,
                9,
                0.06,
            )
    for y, h in ((-0.95, 0.24), (0.86, 0.2), (0.98, 0.14)):
        t.turned(
            (11.9, y, 2.5),
            (11.9, y, 9),
            [
                (0, 0.05),
                (0.06, 0.05),
                (0.07, 0.03),
                (h, 0.03),
                (h + 0.01, 0.045),
                (h + 0.06, 0.045),
                (h + 0.065, 0.0),
            ],
            CAST,
            12,
            caps=False,
        )


def _shield(t: Train) -> None:
    x = 12.16
    face = [
        (-1.24, 1.57),
        (1.24, 1.57),
        (1.24, 2.86),
        (0.98, 2.86),
        (0.72, 2.62),
        (-0.72, 2.62),
        (-0.98, 2.86),
        (-1.24, 2.86),
    ]
    t.sheet("front", face, (x - 0.03, x), BLACK, bevel=0.006)
    for s in (1, -1):
        t.sheet(
            "side",
            [(x - 0.34, 2.62), (x, 2.62), (x, 2.86), (x - 0.16, 2.86)],
            tuple(sorted((s * 1.215, s * 1.24))),
            BLACK,
        )
        t.box((x - 0.4, x), tuple(sorted((s * 1.215, s * 1.24))), (1.57, 2.62), BLACK)
        lo, hi = sorted((s * 0.09, s * 0.66))
        t.box((x - 0.002, x + 0.014), (lo, hi), (1.78, 2.5), BLACK.shaded(1.12), 0.004)
        grille(
            t,
            "front",
            x + 0.014,
            tuple(sorted((s * 0.15, s * 0.56))),
            (1.88, 2.4),
            13,
            BLACK.shaded(1.5),
            BLACK.shaded(1.2),
            SOOT,
            proud=0.012,
            rim=0.014,
        )
        t.turned(
            (x, s * 1.02, 1.86),
            (99, s * 1.02, 1.86),
            [(0.0, 0.07), (0.012, 0.068), (0.014, 0.05), (0.02, 0.028), (0.022, 0.0)],
            BLACK.shaded(1.25),
            18,
            caps=False,
        )
        with t.fine():
            for z in (1.95, 2.33):
                t.box(
                    (x + 0.01, x + 0.03),
                    tuple(sorted((s * 0.62, s * 0.74))),
                    (z - 0.055, z + 0.055),
                    BLACK.shaded(1.3),
                    0.004,
                )
                t.tube(
                    (x + 0.03, s * 0.685, z - 0.06),
                    (x + 0.03, s * 0.685, z + 0.06),
                    0.012,
                    BLACK,
                    7,
                )
                heads(
                    t,
                    [(x, s * 0.8, z + d) for d in (-0.05, 0.05)],
                    (1, 0, 0),
                    BLACK.shaded(1.6),
                    0.018,
                )
            t.box(
                (x + 0.012, x + 0.035),
                tuple(sorted((s * 0.0, s * 0.09))),
                (2.3, 2.33),
                BLACK.shaded(1.4),
                0.004,
            )
            heads(
                t,
                [(x, s * u, 2.57) for u in (0.2, 0.45, 0.7, 0.9, 1.1)]
                + [(x, s * u, 1.63) for u in (0.3, 0.7, 0.8, 0.9, 1.15)],
                (1, 0, 0),
                BLACK.shaded(1.6),
                0.017,
            )
            t.box(
                (x, x + 0.05),
                tuple(sorted((s * 0.85, s * 0.93))),
                (2.56, 2.72),
                BLACK.shaded(1.2),
                0.008,
            )
    cy, z0 = 0.06, 2.9
    crest = [
        (-0.2, 0.27),
        (-0.13, 0.31),
        (-0.06, 0.285),
        (0.0, 0.315),
        (0.06, 0.285),
        (0.13, 0.31),
        (0.2, 0.27),
        (0.17, 0.2),
        (0.17, 0.08),
        (0.215, -0.04),
        (0.2, -0.14),
        (0.11, -0.2),
        (0.0, -0.25),
        (-0.11, -0.2),
        (-0.2, -0.14),
        (-0.215, -0.04),
        (-0.17, 0.08),
        (-0.17, 0.2),
    ]
    grown = lambda k: [(cy + u * k, z0 + 0.03 + (v - 0.03) * k) for u, v in crest]
    t.sheet("front", grown(1.12), (x + 0.02, x + 0.04), STEEL.shaded(0.85))
    t.sheet("front", grown(1.03), (x + 0.03, x + 0.046), BLACK)
    for words, z, high in (
        ("UNION", 0.19, 0.055),
        ("PACIFIC", 0.115, 0.055),
        ("4014", -0.045, 0.125),
    ):
        t.lettering(
            words, "front", x + 0.046, (cy, z0 + z), high, STEEL, "gill", bold=0.02, depth=0.006
        )
    t.box((x - 0.02, x + 0.02), (cy - 0.03, cy + 0.03), (2.6, 2.7), BLACK)


def _pilot(t: Train) -> None:
    """The beam, and the cast pilot under it with its slots, the coupler folded away behind its doors."""
    t.box((12.16, 12.62), (-1.66, 1.66), (1.2, 1.55), BLACK, 0.02)
    t.box((12.615, 12.635), (-0.5, 0.5), (1.24, 1.5), BLACK.shaded(1.15), 0.006)
    for s in (1, -1):
        t.turned(
            (12.63, s * 1.5, 1.37),
            (0, s * 1.5, 1.37),
            [(-0.012, 0.11), (0.0, 0.1), (0.05, 0.06), (0.06, 0.0)],
            DULL,
            20,
            caps=False,
        )
        t.pipe(
            [
                (12.5, s * 1.62, 1.2),
                (12.5, s * 1.7, 1.1),
                (12.5, s * 1.7, 0.62),
                (12.62, s * 1.32, 0.55),
            ],
            0.018,
            BLACK,
            8,
            0.05,
        )
        t.pipe(
            [
                (12.64, s * 1.38, 0.94),
                (12.76, s * 1.38, 0.96),
                (12.76, s * 1.38, 1.66),
                (12.6, s * 1.38, 1.72),
            ],
            0.018,
            BLACK,
            8,
            0.04,
        )
        t.box((12.2, 12.6), tuple(sorted((s * 1.3, s * 1.66))), (0.5, 0.535), BLACK, 0.006)
        t.box((12.2, 12.6), tuple(sorted((s * 1.34, s * 1.64))), (0.86, 0.89), BLACK, 0.006)
        t.box((12.22, 12.25), tuple(sorted((s * 1.36, s * 1.4))), (0.5, 1.2), BLACK)
        t.box((12.22, 12.25), tuple(sorted((s * 1.6, s * 1.64))), (0.5, 1.2), BLACK)
        t.sheet(
            "front",
            [(s * 1.27, 1.62), (s * 1.66, 1.62), (s * 1.6, 2.1), (s * 1.27, 2.1)],
            (12.1, 12.14),
            BLACK,
        )
    t.pipe([(12.7, -1.3, 1.62), (12.7, 1.3, 1.62)], 0.02, BLACK, 8)
    for y in (-1.3, -0.45, 0.45, 1.3):
        t.tube((12.6, y, 1.53), (12.7, y, 1.62), 0.022, BLACK, 7)
    lean = math.degrees(math.atan2(0.62, 1.02))
    slot = lambda y, a, b, w: rounded(rect(y - w, y + w, a, b), w * 0.96, 4)
    long = math.hypot(0.62, 1.02)
    for s in (0, 1, -1):
        with (
            t.moved(12.55, 0.0, 1.2, 0.0),
            t.moved(0.0, s * 0.56, 0.0, s * 22.0),
            t.moved(turn=-lean, axis="Y"),
        ):
            if s == 0:
                holes = [slot(-0.5 + 0.143 * k, -long + 0.1, -long + 0.42, 0.034) for k in range(8)]
                plate = [
                    (-0.68, -long),
                    (0.68, -long),
                    (0.56, 0.0),
                    (0.42, 0.0),
                    (0.42, -0.55),
                    (-0.42, -0.55),
                    (-0.42, 0.0),
                    (-0.56, 0.0),
                ]
            else:
                edge = lambda u, way=s: way * u
                holes = [
                    slot(edge(0.1 + 0.143 * k), -long + 0.1, -long + 0.42, 0.034) for k in range(5)
                ]
                holes += [slot(edge(0.13 + 0.17 * k), -0.6, -0.12, 0.042) for k in range(3)]
                plate = [
                    (edge(-0.12), -long),
                    (edge(0.76), -long),
                    (edge(0.7), -0.5),
                    (edge(0.6), 0.0),
                    (0.0, 0.0),
                ]
            t.sheet("front", plate, (-0.04, 0.0), BLACK, holes, bevel=0.006)
            if s == 0:
                for q in (1, -1):
                    t.box(
                        (-0.03, 0.008),
                        tuple(sorted((q * 0.2, q * 0.41))),
                        (-0.53, -0.02),
                        BLACK.shaded(1.12),
                        0.008,
                    )
                    with t.fine():
                        for v in (-0.42, -0.14):
                            t.tube(
                                (0.012, q * 0.4, v - 0.05),
                                (0.012, q * 0.4, v + 0.05),
                                0.014,
                                BLACK,
                                7,
                            )
                bulge = [
                    [(u, k * w, v) for k, v in ((-1, a), (1, a), (1, b), (-1, b))]
                    for u, w, a, b in ((-0.03, 0.24, -0.54, 0.0), (0.12, 0.15, -0.46, -0.1))
                ]
                t.loft(bulge, BLACK)
    t.pipe(
        [
            (12.76, -0.36, 1.02),
            (12.92, -0.32, 0.98),
            (13.1, -0.12, 0.66),
            (13.2, 0.18, 0.4),
            (13.2, 0.36, 0.34),
        ],
        0.03,
        RUBBER,
        10,
        0.14,
    )
    t.turned(
        (12.7, -0.36, 1.02),
        (99, -0.36, 1.02),
        [(0.0, 0.045), (0.05, 0.045), (0.06, 0.03), (0.09, 0.03)],
        BRASS.shaded(0.8),
        12,
    )


def sides(t: Train) -> None:
    """The running boards, the firebox's stayed sheets, the pipes that carry steam to and from the four cylinders, and what else
    hangs along her sides."""
    for s in (1, -1):
        with side(t, s):
            for a, b in ((CAB[1], -3.9), (-3.95, 9.72)):
                low = 0.0 if a < -5 else 0.045
                t.box((a, b), (1.14, WIDE), (BOARD - 0.03 - low, BOARD - low), DULL, 0.006)
                t.box((a, b), (WIDE - 0.03, WIDE), (BOARD - 0.1 - low, BOARD - low), BLACK, 0.006)
            for k in range(17):
                x = -9.6 + 1.14 * k
                t.sheet(
                    "front",
                    [
                        (1.2, 2.55),
                        (1.24, 2.55),
                        (WIDE - 0.05, 2.86),
                        (WIDE - 0.05, 2.9),
                        (1.2, 2.9),
                    ],
                    (x - 0.012, x + 0.012),
                    FRAME,
                )
            t.box((-9.35, -4.74), (1.2, 1.36), (1.84, 2.66), SHEETS, 0.012)
            t.box((-9.4, -4.7), (1.15, 1.38), (1.77, 1.85), SHEETS.shaded(0.8), 0.01)
            with t.fine():
                for k in range(34):
                    x = -9.2 + 0.131 * k
                    heads(
                        t,
                        [(x, 1.36, z) for z in (1.98, 2.1, 2.22, 2.34, 2.46, 2.58)],
                        (0, 1, 0),
                        SHEETS.shaded(1.18),
                        0.014,
                    )
                for z in (1.9, 2.62):
                    heads(
                        t,
                        spaced((-9.28, 1.36, z), (-4.8, 1.36, z), 0.085),
                        (0, 1, 0),
                        SHEETS.shaded(0.75),
                        0.017,
                    )
                for x in (-9.28, -7.55, -4.82):
                    heads(
                        t,
                        spaced((x, 1.36, 1.92), (x, 1.36, 2.6), 0.09),
                        (0, 1, 0),
                        SHEETS.shaded(0.75),
                        0.017,
                    )
                for z, a, b in ((2.8, -9.8, 9.0), (2.7, -9.5, -1.2)):
                    t.pipe([(a, 1.55, z), (b, 1.55, z)], 0.02, PIPE.shaded(1.3), 8)
                    for k in range(int((b - a) / 1.5)):
                        t.box(
                            (a + 0.4 + 1.5 * k, a + 0.45 + 1.5 * k),
                            (1.5, 1.58),
                            (z - 0.03, z + 0.1),
                            FRAME,
                            0.004,
                        )
                for k in range(4):
                    path = [
                        (-9.3 - 0.09 * k, 1.5, 2.86),
                        (-9.3 - 0.09 * k, 1.5, 2.34 - 0.07 * k),
                        (-9.62 - 0.05 * k, 1.5, 2.12 - 0.085 * k),
                        (-11.2, 1.5, 2.12 - 0.085 * k),
                    ]
                    t.pipe(path, 0.019, PIPE.shaded(1.4), 8, 0.12)
            _steam_ways(t)
            air = [
                (-0.12, 0.0),
                (-0.12, 0.05),
                (-0.03, 0.06),
                (0.0, 0.12),
                (0.06, 0.165),
                (0.12, 0.178),
                (3.3, 0.178),
                (3.36, 0.165),
                (3.42, 0.12),
                (3.45, 0.05),
                (3.54, 0.045),
                (3.54, 0.0),
            ]
            t.turned((-0.25, 1.42, 2.6), (99, 1.42, 2.6), air, PIPE, 26, caps=False)
            for x in (0.3, 1.5, 2.7):
                t.turned(
                    (x, 1.42, 2.6),
                    (99, 1.42, 2.6),
                    [(0.0, 0.182), (0.0, 0.192), (0.05, 0.192), (0.05, 0.182)],
                    FRAME.shaded(1.2),
                    24,
                    caps=False,
                )
                t.box((x, x + 0.05), (1.4, 1.44), (2.76, 2.88), FRAME)
            t.pipe(
                [
                    (-12.9, 1.45, 1.5),
                    (-9.0, 1.45, 1.62),
                    (-6.0, 1.5, 1.74),
                    (-4.7, 1.5, 1.8),
                    (-4.2, 1.5, 2.1),
                    (-3.6, 1.5, 2.14),
                ],
                0.045,
                PIPE,
                10,
                0.2,
            )
            t.pipe(
                [(-12.6, 1.4, 0.7), (-12.55, 1.42, 1.32), (-12.2, 1.45, 1.42), (-8.2, 1.42, 1.5)],
                0.05,
                PIPE.shaded(1.2),
                10,
                0.2,
            )
            for x, r in ((-3.1, 0.11), (4.35, 0.085)):
                t.turned(
                    (x, 1.36, 2.42),
                    (x, 1.36, 9),
                    [(0, 0.0), (0, 0.6 * r), (0.03, r), (0.24, r), (0.27, 0.6 * r), (0.27, 0.0)],
                    PIPE,
                    16,
                    caps=False,
                )
            t.sheet(
                "side",
                [
                    (-2.72, 2.62),
                    (-2.6, 2.62),
                    (-2.42, 1.9),
                    (-2.5, 1.8),
                    (-2.62, 1.84),
                    (-2.74, 2.55),
                ],
                (1.5, 1.54),
                STEEL.shaded(0.8),
            )
            t.turned(
                (-2.5, 1.38, 1.87),
                (-2.5, 9, 1.87),
                [(0.0, 0.1), (0.18, 0.1), (0.19, 0.06), (0.21, 0.0)],
                STEEL.shaded(0.8),
                18,
            )
            t.tube((-2.66, 1.52, 2.58), (-1.0, 1.5, 2.6), 0.045, STEEL.shaded(0.85), 12)
            t.turned(
                (-1.55, 1.5, 2.6),
                (0, 1.5, 2.6),
                [(0.0, 0.0), (0.0, 0.09), (0.05, 0.1), (0.75, 0.1), (0.8, 0.09), (0.8, 0.0)],
                PIPE,
                18,
                caps=False,
            )


def _pipe_run(
    t: Train, points: Sequence[Point], r: float, paint: Paint, clips: Sequence[int] = ()
) -> None:
    """A thick bent steam pipe with a flange wherever `clips` says."""
    t.pipe(points, r, paint, 22, 2.0 * r)
    for k in clips:
        a, b = Vector(points[k]), Vector(points[k + 1])
        way = (b - a).normalized()
        joint(t, a + way * 0.42 * (b - a).length, b, r, paint.shaded(1.2), 10, 0.05, 24)


def _steam_ways(t: Train) -> None:
    """On her left: the exhaust from the rear cylinder forward and up into the smokebox, and the steam pipe with its ball joints
    down to the front one."""
    y = 1.43
    _pipe_run(
        t,
        [
            (0.15, y, 1.9),
            (0.15, y, 2.16),
            (0.45, y, 2.17),
            (3.55, y, 2.17),
            (4.55, y, 2.52),
            (5.45, y, 2.55),
        ],
        0.155,
        PIPE,
        (2, 3),
    )
    for x in (0.62, 1.7, 3.3):
        t.turned(
            (x, y, 2.17),
            (99, y, 2.17),
            [(0.0, 0.157), (0.0, 0.18), (0.1, 0.18), (0.1, 0.157)],
            PIPE.shaded(1.25),
            24,
            caps=False,
        )
    t.turned(
        (0.15, y - 0.12, 1.7),
        (0.15, y - 0.12, 9),
        [(0.0, 0.27), (0.12, 0.25), (0.2, 0.18), (0.36, 0.17)],
        PIPE,
        24,
    )
    _pipe_run(
        t,
        [
            (5.4, y, 2.55),
            (5.75, y, 2.66),
            (6.6, y - 0.06, 2.66),
            (7.05, y - 0.12, 2.6),
            (7.05, y - 0.12, 2.2),
        ],
        0.19,
        CAST,
    )
    t.turned(
        (5.35, y, 2.55),
        (99, y, 2.6),
        [(0.0, 0.16), (0.0, 0.225), (0.12, 0.225), (0.14, 0.19)],
        CAST.shaded(0.9),
        26,
        caps=False,
    )
    t.pipe([(6.3, y - 0.05, 2.66), (6.3, 1.0, 2.8), (6.3, 0.7, 2.95)], 0.2, CAST, 20, 0.2)
    for z in (2.42, 2.36):
        t.turned(
            (7.05, y - 0.12, z),
            (7.05, y - 0.12, 0),
            [(0.0, 0.19), (0.0, 0.27), (0.045, 0.27), (0.045, 0.19)],
            CAST.shaded(1.1),
            28,
            caps=False,
        )
    with t.fine():
        for p in around((7.05, y - 0.12, 2.43), (0, 0, 1), 0.235, 10):
            nut(t, p, (0, 0, 1), CAST.shaded(0.7), 0.022)
    t.ball((7.05, y - 0.12, 2.18), 0.24, CAST, 22)
    _pipe_run(
        t,
        [
            (7.2, y - 0.14, 2.17),
            (7.7, y - 0.14, 2.17),
            (9.1, y - 0.2, 2.14),
            (9.75, y - 0.24, 2.06),
            (9.95, y - 0.26, 1.8),
        ],
        0.17,
        PIPE,
        (1,),
    )
    for x, r in ((7.42, 0.235), (7.75, 0.22)):
        t.turned(
            (x, y - 0.14, 2.17),
            (99, y - 0.14, 2.17),
            [(0.0, 0.17), (0.0, r), (0.16, r), (0.18, 0.17)],
            PIPE.shaded(1.15),
            26,
            caps=False,
        )
    t.pipe(
        [(6.8, y - 0.2, 2.1), (6.1, 1.05, 2.0), (5.3, 0.9, 1.95)], 0.13, CAST.shaded(0.8), 16, 0.2
    )


def jacket(
    ends: tuple[float, float, float], chest: tuple[float, float, float], more: float
) -> Outline:
    """The outline round a cylinder and the valve over it, (y, z), as its sheet iron runs."""
    (y0, z0, r0), (y1, z1, r1) = ends, chest
    r0, r1 = r0 + more, r1 + more
    far = math.hypot(y1 - y0, z1 - z0)
    way = math.atan2(z1 - z0, y1 - y0)
    open_ = math.acos((r0 - r1) / far)
    low = [way + open_ + (math.tau - 2 * open_) * k / 26 for k in range(27)]
    high = [way - open_ + 2 * open_ * k / 16 for k in range(17)]
    line = [(y0 + r0 * math.cos(a), z0 + r0 * math.sin(a)) for a in low]
    return line + [(y1 + r1 * math.cos(a), z1 + r1 * math.sin(a)) for a in high]


def engines(t: Train) -> None:
    """Both engines: the Boxpok wheels, rods, crossheads, valve gear, the cylinders in their jackets, brakes, frames and trucks."""

    def disc() -> None:
        holes = []
        for k in range(12):
            a = math.tau * (k + 0.5) / 12
            size = (0.095, 0.062) if k % 2 else (0.075, 0.055)
            middle = (0.56 * math.cos(a), 0.56 * math.sin(a))
            holes.append(
                [
                    (
                        middle[0]
                        + size[0] * math.cos(b) * math.cos(a)
                        - size[1] * math.sin(b) * math.sin(a),
                        middle[1]
                        + size[0] * math.cos(b) * math.sin(a)
                        + size[1] * math.sin(b) * math.cos(a),
                    )
                    for b in [math.tau * n / 12 for n in range(12)]
                ]
            )
        ring = [
            (0.755 * math.cos(a), 0.755 * math.sin(a))
            for a in [math.tau * n / 48 for n in range(48)]
        ]
        t.sheet("side", ring, (0.05, 0.112), WHEEL, holes)

    for xs, back in ((FRONT, 9.4), (REAR, -0.58)):
        driven = xs[1]
        for x in xs:
            main = x == driven
            t.wheels(
                x, R, WHEEL, 2, TYRE, TYRE, spoke=(0.05, 0.05), boss=0.24, crank=THROW, angle=ANGLE,
                weight=(110 if main else 70, 0.3 if main else 0.17), pin=0.34 if main else 0.1, sides=44, thick=0.08, dress=disc,
            )  # fmt: skip
        m = Motion(
            xs,
            R,
            THROW,
            ANGLE,
            driven,
            (back, back + 1.3, 1.17, 1.008, 0.44),
            3.9,
            paint=ROD,
            ground=FRAME,
        )
        m.coupling(t, 0.062, 0.15, 0.14)
        m.connecting(t, 1.03, 0.075, (0.19, 0.14), (0.2, 0.13))
        bars = (back - 2.3, back)
        m.crossheads(t, 1.1, bars, 0.24, 0.13, 0.075, single=True, plate=FRAME, carried=back - 2.33)
        m.walschaerts(
            t,
            1.24,
            (driven + 1.78, 1.62),
            1.584,
            tall=0.62,
            drop=0.42,
            shaft=(driven + 1.7, 2.12),
            bracket=FRAME,
        )
        bore, valve = (1.17, 1.008, 0.5), (1.1, 1.63, 0.28)
        with t.both_sides():
            shape = jacket(bore, valve, 0.045)
            clad_cylinder(
                t,
                (back + 0.04, back + 1.27),
                shape,
                (1.17, 1.008, 0.44),
                (1.1, 1.63, 0.22),
                JACKET,
                COVER,
                18,
            )
            t.box((back + 0.02, back + 1.3), (0.5, 1.0), (0.7, 1.75), FRAME, 0.02)
            with t.fine():
                for x in (back + 0.08, back + 1.22):
                    for y, z in shape[3:24:2]:
                        if y > 1.2:
                            heads(t, [(x, y, z)], (0, y - 1.17, z - 1.0), JACKET.shaded(1.7), 0.014)
                t.lining(
                    "left",
                    1.17 + 0.545,
                    rect(back + 0.5, back + 0.8, 0.86, 1.2),
                    0.008,
                    JACKET.shaded(1.9),
                )
                for x in (back + 0.12, back + 1.18):
                    t.turned(
                        (x, 1.17, 0.5),
                        (x, 1.17, 0),
                        [(0.0, 0.035), (0.07, 0.035), (0.08, 0.02), (0.14, 0.02), (0.14, 0.0)],
                        CAST,
                        10,
                    )
                t.tube(
                    (back + 0.12, 1.3, 0.42), (back + 1.18, 1.3, 0.42), 0.014, STEEL.shaded(0.7), 7
                )
        brakes(t, xs, R, hung=0.45, pull=0.3)
        for x in xs[1:]:
            sand_pipe(t, x, 2.4, R)
        with t.both_sides():
            for x in [(p + q) / 2 for p, q in pairwise(xs)]:
                t.box((x - 0.28, x + 0.28), (0.56, 0.72), (1.55, 1.82), FRAME, 0.02)
                for k in range(6):
                    half = 0.62 - 0.07 * k
                    t.box(
                        (x - half, x + half),
                        (0.66, 0.78),
                        (1.72 + 0.025 * k, 1.741 + 0.025 * k),
                        FRAME.shaded(1.3 if k % 2 else 0.9),
                    )
    t.box((-8.6, 11.4), (-0.56, 0.56), (0.55, 1.75), FRAME, 0.02)
    t.box((-8.7, 9.3), (-0.95, 0.95), (1.95, 2.9), SOOT)
    t.box((-10.33, -4.9), (-1.12, 1.12), (1.2, 2.92), SOOT)
    _trucks(t)


def _trucks(t: Train) -> None:
    for x in (11.16, 8.798):
        t.wheels(x, 0.457, WHEEL, 0, TYRE, TYRE, sides=36, boss=0.13, thick=0.07)
        with t.both_sides():
            line = [(0.13, 0.3), (0.15, 0.3), (0.15, 0.26), (0.13, 0.24)]
            t.turned((x, 0.68, 0.457), (x, 9, 0.457), line, WHEEL.shaded(1.3), 32, caps=False)
    for x in (-9.619, -11.232):
        t.wheels(x, 0.533, WHEEL, 0, TYRE, TYRE, sides=36, boss=0.13, thick=0.07)
    with t.both_sides():
        shape = [
            (8.3, 0.5), (8.6, 0.34), (9.0, 0.34), (9.3, 0.6), (10.66, 0.6), (10.96, 0.34), (11.36, 0.34), (11.6, 0.5), (11.6, 0.76), (8.3, 0.76),
        ]  # fmt: skip
        t.sheet("side", shape, (0.585, 0.63), FRAME)
        frame = [
            (-12.1, 0.62), (-11.78, 0.3), (-10.7, 0.3), (-10.55, 0.52), (-10.3, 0.52), (-10.15, 0.3), (-9.08, 0.3), (-8.75, 0.62), (-8.6, 1.0),
            (-8.85, 1.14), (-9.4, 1.24), (-11.45, 1.24), (-11.95, 1.12), (-12.15, 0.9),
        ]  # fmt: skip
        gaps = [
            rounded(rect(-11.86, -11.62, 0.62, 1.05), 0.08, 3),
            rounded(rect(-10.85, -10.0, 0.66, 1.06), 0.12, 4),
            rounded(rect(-9.24, -9.0, 0.62, 1.05), 0.08, 3),
        ]
        t.sheet("side", frame, (1.24, 1.36), BLACK, gaps, bevel=0.012)
        t.bar(
            [(-12.1, 1.38, 0.96), (-11.4, 1.38, 1.18), (-9.4, 1.38, 1.18), (-8.7, 1.38, 1.02)],
            0.05,
            0.05,
            BLACK.shaded(1.2),
        )
        for x in (-9.619, -11.232):
            t.box((x - 0.3, x + 0.3), (1.2, 1.4), (0.28, 0.82), BLACK.shaded(1.15), 0.03)
            cap = [
                (0.0, 0.235),
                (0.03, 0.235),
                (0.035, 0.2),
                (0.05, 0.2),
                (0.06, 0.17),
                (0.075, 0.08),
                (0.08, 0.0),
            ]
            t.turned((x, 1.4, 0.533), (x, 9, 0.533), cap, CAP, 26, caps=False)
            with t.fine():
                for p in around((x, 1.432, 0.533), (0, 1, 0), 0.215, 8):
                    nut(t, p, (0, 1, 0), CAP.shaded(0.6), 0.017)
                t.pipe(
                    [(x + 0.32, 1.42, 1.1), (x + 0.32, 1.44, 0.8), (x + 0.2, 1.44, 0.72)],
                    0.012,
                    BRASS.shaded(0.8),
                    6,
                    0.04,
                )
        t.turned(
            (-10.75, 1.42, 1.0),
            (0, 1.42, 1.0),
            [(0.0, 0.0), (0.0, 0.07), (0.03, 0.085), (0.42, 0.085), (0.45, 0.07), (0.45, 0.0)],
            PIPE.shaded(1.3),
            14,
            caps=False,
        )


def cab(t: Train) -> None:
    """The closed cab: big windows with their panes slid back, the number, the roof with its hatch and gutter, and inside the
    backhead and the seats."""
    a, b = CAB
    wall = [(a, 2.36), (b, 2.36), (b, 4.14), (a, 4.14)]
    big = rect(-12.74, -11.14, 3.14, 3.96, 0.05, 3)
    small = rect(-10.98, -10.46, 3.2, 3.9, 0.05, 3)
    for s in (-1, 1):
        name = "left" if s > 0 else "right"
        y = 1.688
        with side(t, s):
            cab_side(t, wall, y, BLACK, INSIDE, (), FRAME, rim=0.04, open_=(big, small))
            t.sheet(
                "side",
                rect(-11.98, -11.12, 3.12, 3.98),
                (y - 0.075, y - 0.05),
                FRAME.shaded(1.2),
                [rect(-11.92, -11.18, 3.2, 3.9, 0.05, 3)],
            )
            t.sheet(
                "side",
                rect(-11.92, -11.18, 3.2, 3.9),
                (y - 0.065, y - 0.06),
                Paint((70, 82, 90), "window"),
            )
            t.sheet(
                "side",
                rect(-10.98, -10.46, 3.2, 3.9),
                (y - 0.03, y - 0.026),
                Paint((70, 82, 90), "window"),
            )
            t.box((-12.78, -11.1), (y - 0.02, y + 0.06), (3.09, 3.135), DULL, 0.012)
            t.box((a, b - 0.05), (y - 0.01, y + 0.07), (4.03, 4.075), BLACK, 0.012)
            t.sheet(
                "side",
                [
                    (a, 2.36),
                    (b + 0.25, 2.36),
                    (b + 0.25, 1.85),
                    (b - 0.9, 1.72),
                    (a + 1.2, 1.78),
                    (a, 2.2),
                ],
                (1.5, 1.53),
                BLACK,
            )
            t.box((a, b), (y - 0.12, y + 0.004), (2.3, 2.37), BLACK, 0.008)
            t.pipe([(a - 0.02, y + 0.04, 1.3), (a - 0.02, y + 0.04, 3.9)], 0.02, BLACK, 8)
            t.pipe([(a + 0.16, y + 0.05, 2.5), (a + 0.16, y + 0.05, 3.8)], 0.018, BLACK, 8)
            with t.fine():
                for x in (a + 0.05, -11.06, -10.9, b - 0.05):
                    heads(t, spaced((x, y, 2.45), (x, y, 4.0), 0.105), (0, 1, 0), RIVET, 0.014)
                for z in (2.43, 4.0):
                    heads(
                        t, spaced((a + 0.12, y, z), (b - 0.1, y, z), 0.105), (0, 1, 0), RIVET, 0.014
                    )
                t.box((-10.86, -10.7), (y, y + 0.02), (2.5, 2.86), BLACK.shaded(1.3), 0.004)
        t.lettering("4014", name, s * y, (-11.73, 2.84), 0.36, WHITE, "gill", bold=0.025)
        with t.fine():
            t.lettering(
                "4-8-8-4-1  68  23¾-23¾  540 DB",
                name,
                s * y,
                (-11.73, 2.57),
                0.055,
                WHITE,
                "gill",
                length=1.0,
                bold=0.02,
                depth=0.001,
            )
            t.lettering(
                "U.P.",
                name,
                s * y,
                (-11.73 - s * -1.13 if s < 0 else -12.86, 2.57),
                0.055,
                WHITE,
                "gill",
                depth=0.001,
            )
    turns = [math.pi * k / 28 for k in range(29)]
    sign = lambda c: 1 if c >= 0 else -1
    arch = lambda w, high: [
        (
            sign(math.cos(q)) * w * abs(math.cos(q)) ** 0.72,
            4.08 + (high - 4.08) * math.sin(q) ** 0.72,
        )
        for q in turns
    ]
    outer, inner = arch(1.76, 4.7), arch(1.7, 4.66)
    rows = [
        [(x, v, z) for v, z in [*outer, *reversed(inner)]] for x in (-13.38, -12.0, -11.0, -10.12)
    ]
    t.loft(rows, BLACK)
    ends = [(1.68, 2.36), *[(v * 0.985, z - 0.02) for v, z in arch(1.7, 4.68)], (-1.68, 2.36)]
    z = girth(b)[1]
    hole = [
        (1.0 * math.cos(q), z + 1.0 * math.sin(q)) for q in [math.tau * k / 30 for k in range(30)]
    ]
    t.sheet(
        "front",
        ends,
        (b - 0.03, b),
        BLACK,
        [hole, *[rect(*sorted((s * 1.43, s * 1.6)), 3.3, 3.95, 0.04, 3) for s in (1, -1)]],
    )
    with t.fine():
        for x in (-13.3, -12.05, -10.95, -10.2):
            heads(t, [(x, v, z + 0.001) for v, z in outer[2:-2]], (0, 0, 1), RIVET, 0.014)
    with t.moved(-11.55, 0.0, 4.72), t.moved(turn=-24.0, axis="Y"):
        t.box((-0.45, 0.45), (-0.5, 0.5), (0.0, 0.03), BLACK, 0.008)
    t.box((-12.1, -11.0), (-0.56, 0.56), (4.66, 4.725), DULL, 0.01)
    cab_floor(t, (-13.0, -10.33), 1.64, 2.36, FLOOR, 9)
    t.turned((-12.1, 0, 3.25), (-10.2, 0, 3.25), [(0.0, 1.2), (1.9, 1.2)], BLACK, 48, caps=False)
    backhead(t, -12.1, 3.25, 1.2, 2.36, driver=-1, screw=False)
    for y in (-1.36, 1.36):
        seat(t, -12.5, y, 2.36, 0.6)


def engine() -> Train:
    """No. 4014 without her tender."""
    t = Train()
    boiler(t)
    smokebox_front(t)
    deck(t)
    sides(t)
    engines(t)
    cab(t)
    t.grime(0.22, 1.0, soot=0.05, chimney=7.4)
    t.drop_hidden(20.0)
    return t


AXLES = (-4.614, -3.093, -1.584, -0.063, 1.446, 3.128, 5.293)


def tender() -> Train:
    """Her tender, a truck of two axles ahead of five in the frame."""
    t, old = Train(), Old("tnd_big_boy")
    old.draw(
        t,
        skip={"_running"},
        where=lambda low, high: not (high.x < -6.6 and high.x - low.x < 0.4 and high.z < 1.1),
        paint=lambda rgb, look: (
            BLACK if max(rgb) < 70 and look.finish in ("gloss", "paint", "iron") else look
        ),
    )
    for x in AXLES:
        t.wheels(x, 0.52, WHEEL, 0, TYRE, TYRE, sides=36, boss=0.13, thick=0.07)
        with t.both_sides():
            t.box((x - 0.27, x + 0.27), (1.42, 1.6), (0.26, 0.78), BLACK.shaded(1.15), 0.025)
            cap = [
                (0.0, 0.215),
                (0.03, 0.215),
                (0.035, 0.18),
                (0.05, 0.18),
                (0.06, 0.15),
                (0.075, 0.07),
                (0.08, 0.0),
            ]
            t.turned((x, 1.6, 0.5), (x, 9, 0.5), cap, CAP, 24, caps=False)
            with t.fine():
                for p in around((x, 1.632, 0.5), (0, 1, 0), 0.197, 8):
                    nut(t, p, (0, 1, 0), CAP.shaded(0.6), 0.016)
    with t.both_sides():
        for x in (-3.85, -2.34, -0.82, 0.69):
            for n in range(7):
                half = 0.52 - 0.055 * n
                t.box(
                    (x - half, x + half),
                    (1.46, 1.58),
                    (0.92 - 0.022 * n, 0.939 - 0.022 * n),
                    FRAME.shaded(1.4 if n % 2 else 0.9),
                )
            t.box((x - 0.06, x + 0.06), (1.44, 1.6), (0.74, 1.0), FRAME.shaded(1.2), 0.01)
        t.pipe(
            [(-6.0, 1.6, 1.12), (2.6, 1.6, 1.12), (3.2, 1.6, 1.22), (5.8, 1.6, 1.22)],
            0.026,
            PIPE.shaded(1.3),
            9,
            0.1,
        )
        t.pipe(
            [(-5.9, 1.58, 1.03), (1.2, 1.58, 1.03), (1.4, 1.56, 0.9)],
            0.018,
            PIPE.shaded(1.3),
            8,
            0.08,
        )
        for a, b, low, high in ((-2.55, -1.1, 1.45, 2.17), (3.2, 5.5, 1.35, 2.35)):
            t.box((a, b), (1.65, 1.69), (low, high), BLACK, 0.008)
            with t.fine():
                for z in (low + 0.05, high - 0.05):
                    heads(
                        t,
                        spaced((a + 0.05, 1.69, z), (b - 0.05, 1.69, z), 0.12),
                        (0, 1, 0),
                        RIVET,
                        0.0135,
                    )
                for u in (a + 0.25, b - 0.25):
                    t.tube(
                        (u - 0.08, 1.7, high + 0.01), (u + 0.08, 1.7, high + 0.01), 0.016, DULL, 8
                    )
                t.box(
                    ((a + b) / 2 - 0.05, (a + b) / 2 + 0.05),
                    (1.69, 1.71),
                    (low + 0.12, low + 0.15),
                    RIVET,
                    0.004,
                )
        with t.fine():
            for k in range(21):
                x = -5.75 + 0.57 * k
                if -2.4 < x < 2.2:
                    spans = ((1.5, 2.3), (3.05, 3.6))
                else:
                    spans = ((1.5, 3.6),)
                for lo, hi in spans:
                    heads(
                        t, spaced((x, 1.662, lo), (x, 1.662, hi), 0.115), (0, 1, 0), RIVET, 0.0135
                    )
            for z in (1.42, 3.66):
                heads(t, spaced((-5.9, 1.662, z), (5.8, 1.662, z), 0.115), (0, 1, 0), RIVET, 0.0135)
    with t.fine():
        for s in (1, -1):
            for x, z, words in (
                (5.4, 1.72, ("UNION PACIFIC RAILROAD", "WATER 25000 GALS", "OIL 5700 GALS")),
            ):
                t.box(
                    (x - 0.24, x + 0.24),
                    tuple(sorted((s * 1.66, s * 1.675))),
                    (z - 0.12, z + 0.12),
                    BLACK.shaded(1.3),
                    0.003,
                )
                for k, line in enumerate(words):
                    t.lettering(
                        line,
                        "left" if s > 0 else "right",
                        s * 1.675,
                        (x, z + 0.06 - 0.06 * k),
                        0.028,
                        WHITE,
                        "gill",
                        depth=0.001,
                    )
        for u in (-1.2, -0.85):
            t.tube((-6.32, u, 1.25), (-6.32, u, 4.55), 0.02, BLACK.shaded(1.3), 8)
        for k in range(10):
            t.tube(
                (-6.32, -1.2, 1.4 + 0.32 * k),
                (-6.32, -0.85, 1.4 + 0.32 * k),
                0.015,
                BLACK.shaded(1.3),
                7,
            )
        for z in (1.5, 2.6, 3.7):
            heads(t, spaced((-6.1, -1.45, z), (-6.1, 1.45, z), 0.13), (-1, 0, 0), RIVET, 0.0135)
        t.turned(
            (-6.15, 0.9, 3.4), (-9, 0.9, 3.4), [(0, 0.09), (0.1, 0.1), (0.12, 0.08)], BLACK, 16
        )
        t.turned(
            (-6.27, 0.9, 3.4),
            (-9, 0.9, 3.4),
            [(0, 0.078), (0.02, 0.05), (0.025, 0.0)],
            Paint((206, 40, 30), "glass"),
            14,
            caps=False,
        )
    knuckle(t, -6.55, 0.88, -1)
    for y in (-0.5, 0.5):
        jumper(t, -6.67, y, 0.95, -1, 0.42)
    t.grime(0.22, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_big_boy", engine), ("tnd_big_boy", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
