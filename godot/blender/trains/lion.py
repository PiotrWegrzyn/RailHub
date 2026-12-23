"""The Liverpool and Manchester Railway's Lion, built in 1838 by Todd, Kitson and Laird of Leeds, with her tender: a boiler in
varnished boards, a haystack firebox all of brass, green splashers and a copper-topped chimney over black timber frames.

A first pass, drawn from photographs of her in the Museum of Liverpool, as the old game's drawing was made of parts shared by
several pioneers. Her five-foot wheels, the coupling rods outside her frames, the springs on top of them, the doors of her
smokebox and what stands on her backhead are after those photographs; her other sizes are read off them by the size of her
wheels. x is forward, y to her left and z up from the rails.
"""

import math
import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import FIRE, rod
from train_kit import COAL, REST, Outline, Paint, Train, arc, around, curved, rect, rounded, spaced
from train_parts import cock, dial, glass, hangers, heads, leaf_spring, lined, nut, side

MAHOGANY = Paint((132, 62, 34), "gloss")
BRASS = Paint((226, 178, 78), "metal")
COPPER = Paint((206, 118, 74), "metal")
GREEN = Paint((40, 104, 58), "gloss")
RED = Paint((186, 34, 28), "gloss")
GOLD = Paint((244, 206, 112))
BLACK = Paint((36, 36, 39))
SMOKE = Paint((44, 43, 45), "matte")
SOOT = Paint((14, 14, 15), "matte")
TIMBER = Paint((52, 44, 40))
IRON = Paint((62, 61, 63), "iron")
TREAD = Paint((132, 129, 126), "iron")
STEEL = Paint((166, 168, 170))
FLOOR = Paint((136, 104, 72), "matte")
LEATHER = Paint((58, 48, 44))

FRONT, REAR, TRAIL = 1.34, -0.36, -2.02
R, SMALL = 0.762, 0.533
MIDDLE, SHELL = 1.62, 0.56
"""How high the boiler's middle is and how big round it is in its boards."""
BARREL = (-0.7, 1.82)
SMOKEBOX, SMOKE_R = (1.82, 2.56), 0.66
FIREBOX, HALF = (-1.78, -0.7), 0.63
TOP = 2.66
"""How high the haystack rises."""
FRAME = (0.94, 1.05)
SILL, DECK = 0.93, 1.14
"""How high the foot and the head of her outside frames are."""
THROW, ANGLE = 0.229, 215.0
STACK = 2.16


def _arched(half: float, middle: float, low: float, n: int = 28) -> Outline:
    """A smokebox's outline: straight sides under a half round top."""
    return [(-half, low), (half, low), *arc(0.0, middle, half, 0, 180, n)]


def _frames(t: Train) -> None:
    for s in (-1, 1):
        with side(t, s):
            t.box((-2.95, 2.78), FRAME, (SILL, DECK), TIMBER, 0.012)
            for y in (FRAME[0] - 0.012, FRAME[1]):
                t.box((-2.93, 2.76), (y, y + 0.012), (SILL + 0.015, DECK - 0.015), BLACK, 0.003)
            for x in (FRONT, REAR, TRAIL):
                r = R if x != TRAIL else SMALL
                for u in (-1, 1):
                    leg = [
                        (x + u * 0.09, SILL + 0.02),
                        (x + u * 0.24, SILL + 0.02),
                        (x + u * 0.16, r - 0.17),
                        (x + u * 0.09, r - 0.17),
                    ]
                    t.sheet("side", leg, (FRAME[0] + 0.02, FRAME[1] - 0.01), BLACK, bevel=0.006)
                t.box(
                    (x - 0.09, x + 0.09),
                    (FRAME[0] - 0.01, FRAME[1] + 0.03),
                    (r - 0.13, r + 0.13),
                    IRON,
                    0.012,
                )
                t.bar([(x - 0.17, 1.0, r - 0.18), (x + 0.17, 1.0, r - 0.18)], 0.05, 0.03, IRON)
            points = [
                (x, FRAME[1] + 0.012, z)
                for x in spaced((-2.8, 0, 0), (2.65, 0, 0), 0.26)
                for z in (0,)
            ]
            t.bolts([(p[0].x, p[1], SILL + 0.06) for p in points], (0, 1, 0), IRON, 0.012)
            t.bolts([(p[0].x, p[1], DECK - 0.06) for p in points], (0, 1, 0), IRON, 0.012)
    for x0, x1 in ((2.78, 2.93), (-3.05, -2.95)):
        t.box((x0, x1), (-1.12, 1.12), (0.86, 1.18), TIMBER, 0.016)
    for x in (-2.5, -0.95, 0.5, 2.5):
        t.box((x - 0.05, x + 0.05), (-0.94, 0.94), (SILL + 0.02, DECK - 0.02), TIMBER)
    for y in (-0.52, 0.52):
        t.box((-1.6, 2.5), (y - 0.02, y + 0.02), (0.72, 0.98), BLACK)


def _springs(t: Train) -> None:
    for x, r in ((FRONT, R), (REAR, R)):
        for s in (-1, 1):
            with side(t, s):
                leaf_spring(t, x, (0.955, 1.035), 1.52, 0.38, (1.2, 1.38), IRON, leaves=9)
                hangers(t, x, (0.955, 1.035), 1.52, 0.38, DECK, IRON)
                t.tube((x, 0.995, r + 0.1), (x, 0.995, 1.22), 0.024, IRON, 10)
    for s in (-1, 1):
        with side(t, s):
            leaf_spring(t, TRAIL, (0.955, 1.035), 1.5, 0.36, (1.2, 1.36), IRON, leaves=8)
            hangers(t, TRAIL, (0.955, 1.035), 1.5, 0.36, DECK, IRON)


def _wheels(t: Train) -> None:
    for x in (FRONT, REAR):
        t.wheels(
            x,
            R,
            GREEN,
            14,
            TREAD,
            BLACK,
            spoke=(0.07, 0.05),
            boss=0.15,
            sides=64,
            thick=0.05,
            flare=0.012,
        )
        t.tube((x, -1.1, R), (x, 1.1, R), 0.07, IRON, 14)
    t.wheels(
        TRAIL,
        SMALL,
        GREEN,
        12,
        TREAD,
        BLACK,
        spoke=(0.055, 0.04),
        boss=0.12,
        sides=52,
        thick=0.045,
        flare=0.01,
    )
    t.tube((TRAIL, -1.02, SMALL), (TRAIL, 1.02, SMALL), 0.06, IRON, 14)
    for s in (-1, 1):
        a = math.radians(ANGLE + (0 if s < 0 else 90))
        u, v = THROW * math.cos(a), THROW * math.sin(a)
        with side(t, s):
            for x in (FRONT, REAR):
                lean = -math.degrees(a)
                with t.moved(x, 0.0, R, lean, "Y"):
                    arm = [*arc(0, 0, 0.12, 90, 270, 8), *arc(THROW, 0, 0.085, -90, 90, 8)]
                    t.sheet("side", arm, (1.1, 1.17), IRON, bevel=0.008)
            rod(
                t,
                (REAR + u, R + v),
                (FRONT + u, R + v),
                1.175,
                0.055,
                (0.07, 0.07),
                (0.095, 0.095),
                STEEL,
                False,
            )
    for s, x0 in ((-1, FRONT), (1, FRONT), (-1, REAR), (1, REAR)):
        with side(t, s):
            for r0, paint, y0, y1 in (
                (R + 0.09, GREEN, 0.655, 0.9),
                (R + 0.105, BRASS, 0.9, 0.925),
            ):
                low = math.degrees(math.asin((DECK - R) / r0))
                out = arc(x0, R, r0, low, 180 - low, 22)
                inner = arc(x0, R, r0 - (0.02 if y0 < 0.8 else 0.04), 180 - low, low, 22)
                t.sheet("side", out + inner, (y0, y1), paint)
            low = math.degrees(math.asin((DECK - R) / (R + 0.075)))
            t.sheet("side", arc(x0, R, R + 0.075, low, 180 - low, 22), (0.885, 0.9), GREEN)
    t.box((-1.75, 2.5), (0.6, 0.945), (DECK - 0.03, DECK - 0.005), BLACK)
    t.box((-1.75, 2.5), (-0.945, -0.6), (DECK - 0.03, DECK - 0.005), BLACK)


def _boiler(t: Train) -> None:
    t.lagging(BARREL, (MIDDLE, SHELL), 36, MAHOGANY, 7, 0.16)
    for x in (BARREL[0] + 0.05, -0.02, 0.62, 1.25, BARREL[1] - 0.03):
        line = [(-0.026, SHELL), (-0.024, SHELL + 0.007), (0.024, SHELL + 0.007), (0.026, SHELL)]
        t.turned((x, 0, MIDDLE), (9, 0, MIDDLE), line, BRASS, 56, caps=False)
        t.box(
            (x - 0.028, x + 0.028),
            (-0.03, 0.03),
            (MIDDLE - SHELL - 0.03, MIDDLE - SHELL + 0.01),
            BRASS,
        )
    for name, s in (("left", 1), ("right", -1)):
        ends = sorted((s * (SHELL - 0.02), s * (SHELL + 0.035)))
        t.box((0.12, 0.54), tuple(ends), (1.67, 1.85), RED, 0.006)
        t.lettering(
            "LION", name, s * (SHELL + 0.035), (0.33, 1.76), 0.105, GOLD, "roman", depth=0.006
        )
        lined(
            t,
            name,
            s * (SHELL + 0.035),
            lambda d: rect(0.13 + d, 0.53 - d, 1.68 + d, 1.84 - d, 0.004),
            ((0.0, 0.01, GOLD),),
            RED,
        )
        with side(t, s):
            t.tube((0.86, 0.52, 1.72), (0.86, 0.66, 1.72), 0.05, IRON, 16)
            t.box((0.78, 0.94), (0.63, 0.7), (1.76, 1.84), BRASS, 0.006)
            t.tube((0.86, 0.665, 1.2), (0.86, 0.665, 1.78), 0.03, IRON, 12)


def _smokebox(t: Train) -> None:
    x0, x1 = SMOKEBOX
    t.sheet("front", _arched(SMOKE_R, 1.66, 0.94), (x0, x1), SMOKE, bevel=0.012)
    t.sheet(
        "front",
        [(-0.6, 0.42), (0.6, 0.42), (0.6, 0.94), (-0.6, 0.94)],
        (1.75, 2.5),
        BLACK,
        bevel=0.01,
    )
    for x in (x0 + 0.03, x1 - 0.03):
        turns = [math.pi * k / 26 for k in range(27)]
        spots = [(x, SMOKE_R * math.cos(a), 1.66 + SMOKE_R * math.sin(a)) for a in turns]
        for p in spots:
            heads(t, [p], (0, p[1], p[2] - 1.66), SMOKE.shaded(1.3), 0.015)
        for z in (1.0, 1.13, 1.26, 1.39, 1.52):
            heads(t, [(x, SMOKE_R, z)], (0, 1, 0), SMOKE.shaded(1.3), 0.015)
            heads(t, [(x, -SMOKE_R, z)], (0, -1, 0), SMOKE.shaded(1.3), 0.015)
    rim = [
        (x1, 0.6 * math.cos(a), 1.66 + 0.6 * math.sin(a))
        for a in (math.pi * k / 24 for k in range(25))
    ]
    heads(t, rim, (1, 0, 0), SMOKE.shaded(1.3), 0.015)
    leaf = rounded(
        [(-0.5, 1.02), (0.5, 1.02), (0.5, 1.86), (0.3, 1.96), (-0.3, 1.96), (-0.5, 1.86)], 0.02, 3
    )
    t.sheet("front", leaf, (x1, x1 + 0.014), SMOKE.shaded(0.9), bevel=0.004)
    with t.fine():
        t.box((x1 + 0.014, x1 + 0.02), (-0.004, 0.004), (1.03, 1.95), SOOT)
        t.box((x1 + 0.014, x1 + 0.034), (-0.022, 0.018), (1.1, 1.9), IRON, 0.004)
        for y in (-1, 1):
            for z in (1.16, 1.4, 1.72):
                strap = [
                    (y * 0.5, z - 0.022),
                    (y * 0.26, z - 0.022),
                    (y * 0.26, z + 0.022),
                    (y * 0.5, z + 0.022),
                ]
                t.sheet("front", strap, (x1 + 0.014, x1 + 0.024), IRON, bevel=0.002)
                for u in (0.3, 0.38, 0.46):
                    nut(t, (x1 + 0.024, y * u, z), (1, 0, 0), IRON, 0.011)
                t.tube(
                    (x1 + 0.02, y * 0.515, z - 0.04),
                    (x1 + 0.02, y * 0.515, z + 0.04),
                    0.014,
                    IRON,
                    8,
                )
        t.pipe(
            [(x1 + 0.03, 0.0, 1.55), (x1 + 0.07, 0.03, 1.55), (x1 + 0.075, 0.14, 1.53)],
            0.011,
            STEEL,
            8,
            0.02,
        )
        for y in (-0.3, 0.3):
            line = [(0.0, 0.17), (0.02, 0.17), (0.026, 0.13), (0.05, 0.11), (0.05, 0.0)]
            t.turned((2.5, y, 0.68), (9, y, 0.68), line, IRON, 24, caps=False)
            t.bolts(around((2.52, y, 0.68), (1, 0, 0), 0.15, 8), (1, 0, 0), IRON, 0.011)
            cock(t, (2.5, y, 0.5), (1, 0, 0), 1.1)
    for s in (-1, 1):
        t.bar([(2.52, s * 0.62, 1.42), (2.8, s * 0.98, DECK)], 0.05, 0.02, IRON, (0, 0, 1))


def _chimney(t: Train) -> None:
    top = 4.12
    base = [(0.0, 0.31), (0.03, 0.31), (0.035, 0.235), (0.12, 0.215), (0.34, 0.205)]
    t.seated(STACK, (1.66, SMOKE_R), base, SMOKE, flare=0.06, sides=40, caps=False)
    foot = 1.66 + SMOKE_R
    line = [
        (foot + 0.34, 0.205),
        (foot + 0.345, 0.216),
        (foot + 0.4, 0.216),
        (foot + 0.405, 0.195),
        (3.72, 0.178),
    ]
    t.turned((STACK, 0, 0), (STACK, 0, 9), line, SMOKE, 40, caps=False)
    cap = [
        (3.7, 0.19),
        (3.72, 0.2),
        (3.76, 0.2),
        (3.78, 0.186),
        (3.9, 0.2),
        (3.99, 0.245),
        (4.06, 0.32),
        (4.1, 0.37),
        (top, 0.375),
        (top + 0.012, 0.36),
    ]
    cap += [(top - 0.02, 0.31), (4.02, 0.22), (3.94, 0.17), (3.7, 0.16)]
    t.turned((STACK, 0, 0), (STACK, 0, 9), cap, COPPER, 48, caps=False)
    t.turned((STACK, 0, 3.72), (STACK, 0, 9), [(0.0, 0.165), (0.0001, 0.0)], SOOT, 24, caps=False)
    with t.fine():
        spots = around((STACK, 0, foot + 0.372), (0, 0, 1), 0.216, 22)
        for p in spots:
            heads(t, [p], p - Vector((STACK, 0, p.z)), SMOKE.shaded(1.3), 0.013)


def _loaf(z: float) -> tuple[float, float, float]:
    """The haystack's half length, half width and corners so high: straight up to its shoulders, then rounding in to its crown."""
    long, half = (FIREBOX[1] - FIREBOX[0]) / 2, HALF
    if z <= 2.2:
        return long, half, 0.1
    share = (z - 2.2) / (TOP - 2.2)
    in_ = 1.0 - math.sqrt(max(0.0, 1.0 - share**2))
    return long - 0.46 * in_, half - 0.52 * in_, 0.1 + 0.04 * in_


def _firebox(t: Train) -> None:
    middle = (FIREBOX[0] + FIREBOX[1]) / 2
    levels = [
        DECK - 0.04,
        2.0,
        2.2,
        *[2.2 + (TOP - 2.2) * math.sin(math.radians(a)) for a in range(12, 90, 11)],
        TOP - 0.0005,
    ]
    rings = []
    for z in levels:
        long, half, r = _loaf(z)
        rings.append(
            [
                (middle + x, y, z)
                for x, y in rect(-long, long, -half, half, min(r, long - 0.005, half - 0.005), 6)
            ]
        )
    t.loft(rings, BRASS)
    t.box((FIREBOX[0] + 0.05, FIREBOX[1] - 0.05), (-0.56, 0.56), (0.42, DECK), BLACK, 0.02)
    with t.fine():
        for z in (DECK + 0.03,):
            line = rect(-0.55, 0.55, -HALF - 0.004, HALF + 0.004, 0.1, 6)
            t.pipe([(middle + x, y, z) for x, y in line], 0.014, BRASS, 8, 0, True)
        t.turned(
            (middle, 0, TOP - 0.03),
            (middle, 0, 9),
            [(0.0, 0.17), (0.05, 0.16), (0.06, 0.13), (0.09, 0.12), (0.095, 0.0)],
            BRASS,
            28,
            caps=False,
        )
        for y in (-0.17, 0.17):
            x = middle - 0.1
            t.turned(
                (x, y, TOP - 0.08),
                (x, y, 9),
                [(0.0, 0.05), (0.13, 0.05), (0.14, 0.065), (0.17, 0.065), (0.175, 0.0)],
                BRASS,
                18,
                caps=False,
            )
            t.bar(
                [(x + 0.12, y, TOP + 0.13), (FIREBOX[0] - 0.12, y, TOP + 0.09)], 0.012, 0.026, STEEL
            )
            low = (FIREBOX[0] - 0.12, y, 2.15)
            t.tube(low, (low[0], y, TOP + 0.14), 0.009, BRASS, 8)
            t.turned(
                low,
                (low[0], y, 9),
                [(0.0, 0.0), (0.0, 0.026), (0.26, 0.026), (0.26, 0.0)],
                BRASS,
                14,
                caps=False,
            )
            t.pipe(
                [low, (low[0] + 0.03, y, 2.1), (FIREBOX[0] + 0.02, y, 2.09)], 0.008, IRON, 6, 0.02
            )
        t.tube((middle + 0.2, 0.0, TOP - 0.05), (middle + 0.2, 0.0, TOP + 0.12), 0.022, BRASS, 12)
        t.turned(
            (middle + 0.2, 0, TOP + 0.12),
            (middle + 0.2, 0, 9),
            [(0.0, 0.045), (0.02, 0.045), (0.03, 0.02), (0.05, 0.045), (0.12, 0.04), (0.14, 0.0)],
            BRASS,
            16,
            caps=False,
        )


def _footplate(t: Train) -> None:
    x = FIREBOX[0]
    plate = _arched(0.5, 1.66, DECK, 20)
    t.sheet("front", plate, (x - 0.025, x + 0.01), BLACK, bevel=0.004)
    with t.fine():
        rim = [
            (x - 0.025, 0.45 * math.cos(a), 1.66 + 0.45 * math.sin(a))
            for a in (math.pi * k / 16 for k in range(17))
        ]
        rim += [(x - 0.025, q, z) for q in (-0.45, 0.45) for z in (1.22, 1.36, 1.5)]
        rim += [(x - 0.025, q, z) for q in (-0.2, 0.2) for z in (1.75, 1.95)]
        heads(t, rim, (-1, 0, 0), IRON, 0.02)
        door = [(0.0, 0.19), (0.016, 0.19), (0.02, 0.18), (0.02, 0.0)]
        t.turned((x - 0.025, 0, 1.36), (x - 1, 0, 1.36), door, IRON, 28, caps=False)
        t.turned(
            (x - 0.0455, 0, 1.36),
            (x - 1, 0, 1.36),
            [(0.0, 0.05), (0.0005, 0.0)],
            FIRE.shaded(0.6),
            14,
            caps=False,
        )
        for z in (1.28, 1.44):
            t.bar([(x - 0.05, -0.22, z), (x - 0.05, 0.18, z)], 0.008, 0.03, IRON.shaded(1.3))
        ring = [(0.0, 0.13), (0.02, 0.13), (0.03, 0.1), (0.05, 0.09), (0.055, 0.0)]
        t.turned((x - 0.025, 0, 1.82), (x - 1, 0, 1.82), ring, BRASS, 26, caps=False)
        t.pipe(
            [(x - 0.1, 0.0, 1.82), (x - 0.13, -0.12, 1.86), (x - 0.14, -0.42, 2.02)],
            0.012,
            STEEL,
            8,
            0.03,
        )
        for y, z in ((-0.34, 1.7), (-0.34, 1.86), (-0.34, 1.54)):
            cock(t, (x - 0.02, y, z), (-1, 0, 0), 1.0)
    glass(t, (x - 0.03, 0.36, 1.5), 1, 0.3, -1.0, DECK, BRASS)
    dial(t, (x + 0.12, 0.0, 2.34), (-1, 0, 0.25), 0.085, BRASS, 30)
    n = 6
    for k in range(n):
        a = -2.95 + (x + 2.95) * k / n
        t.box(
            (a + 0.004, a + (x + 2.95) / n - 0.004),
            (-1.0, 1.0),
            (DECK, DECK + 0.03),
            FLOOR.shaded(0.88 + 0.08 * (k * 3 % 4)),
            0.004,
        )
    for s in (-1, 1):
        with side(t, s):
            for k in range(6):
                u = -2.86 + 0.2 * k
                t.pipe(
                    curved(
                        [
                            (u, 0.99, DECK + 0.03),
                            (u + 0.05, 0.99, 1.4),
                            (u - 0.02, 0.99, 1.75),
                            (u, 0.99, 2.02),
                        ],
                        5,
                    ),
                    0.012,
                    GREEN,
                    6,
                    0,
                )
            t.bar([(-2.9, 0.99, 2.03), (-1.82, 0.99, 2.03)], 0.03, 0.03, BLACK)
            t.pipe(
                curved(
                    [
                        (-1.82, 0.99, 2.03),
                        (-1.72, 0.99, 1.98),
                        (-1.72, 0.99, 1.86),
                        (-1.8, 0.99, 1.85),
                    ],
                    4,
                ),
                0.015,
                BLACK,
                8,
                0,
            )
            for u in (-2.9, -1.84):
                t.tube((u, 0.99, DECK), (u, 0.99, 2.05), 0.017, BLACK, 8)
            t.box((-2.75, -2.35), (0.98, 1.12), (0.42, 0.45), IRON, 0.006)
            for u in (-2.72, -2.38):
                t.box((u - 0.015, u + 0.015), (0.99, 1.01), (0.43, SILL), IRON)


def _ends(t: Train, x: float, way: int) -> None:
    for y in (-0.88, 0.88):
        t.leather_buffer(x, y, 1.03, way, 0.42, 0.17, LEATHER, BLACK)
    t.hook(x, 1.0, way, IRON)


def engine() -> Train:
    """The Lion without her tender."""
    t = Train()
    _frames(t)
    _springs(t)
    _wheels(t)
    _boiler(t)
    _smokebox(t)
    _chimney(t)
    _firebox(t)
    _footplate(t)
    _ends(t, 2.93, 1)
    t.grime(0.2, 0.9, soot=0.08, chimney=STACK)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    """Her tender: a riveted green tank round the coke on a black timber frame."""
    t = Train()
    for x in (0.95, -0.95):
        t.wheels(
            x,
            0.483,
            GREEN,
            12,
            TREAD,
            BLACK,
            spoke=(0.052, 0.038),
            boss=0.11,
            sides=48,
            thick=0.045,
            flare=0.01,
        )
        t.tube((x, -1.02, 0.483), (x, 1.02, 0.483), 0.055, IRON, 12)
    for s in (-1, 1):
        with side(t, s):
            t.box((-1.72, 1.72), FRAME, (SILL, DECK), TIMBER, 0.012)
            t.box(
                (-1.7, 1.7),
                (FRAME[1], FRAME[1] + 0.012),
                (SILL + 0.015, DECK - 0.015),
                BLACK,
                0.003,
            )
            for u in spaced((-1.6, 0, 0), (1.6, 0, 0), 0.25):
                t.bolts(
                    [(u.x, FRAME[1] + 0.012, z) for z in (SILL + 0.06, DECK - 0.06)],
                    (0, 1, 0),
                    IRON,
                    0.012,
                )
            for x in (0.95, -0.95):
                for k in (-1, 1):
                    leg = [
                        (x + k * 0.08, SILL + 0.02),
                        (x + k * 0.22, SILL + 0.02),
                        (x + k * 0.14, 0.32),
                        (x + k * 0.08, 0.32),
                    ]
                    t.sheet("side", leg, (FRAME[0] + 0.02, FRAME[1] - 0.01), BLACK, bevel=0.006)
                t.box(
                    (x - 0.08, x + 0.08),
                    (FRAME[0] - 0.01, FRAME[1] + 0.03),
                    (0.37, 0.6),
                    IRON,
                    0.012,
                )
                leaf_spring(t, x, (0.965, 1.035), 0.86, 0.36, (0.6, 0.78), IRON, leaves=8)
    t.box((-1.72, 1.72), (-0.94, 0.94), (DECK - 0.05, DECK), TIMBER, 0.006)
    t.box((-1.83, -1.7), (-1.12, 1.12), (0.86, 1.18), TIMBER, 0.016)
    t.box((1.68, 1.78), (-1.08, 1.08), (0.88, 1.16), TIMBER, 0.016)

    low, high = DECK, 1.98
    outer = rect(-1.68, 1.45, -0.96, 0.96, 0.1, 6)
    t.sheet("top", outer, (low, high), GREEN, bevel=0.004)
    for s in (-1, 1):
        t.sheet(
            "side",
            [(-1.74, high), (1.47, high), (1.47, high + 0.2), (-1.78, high + 0.2)],
            tuple(sorted((s * 0.97, s * 1.0))),
            GREEN,
        )
        t.pipe([(-1.78, s * 0.985, high + 0.2), (1.47, s * 0.985, high + 0.2)], 0.02, BLACK, 8, 0)
    t.sheet(
        "front",
        [(-1.0, high), (1.0, high), (1.0, high + 0.2), (-1.0, high + 0.2)],
        (-1.78, -1.75),
        GREEN,
    )
    t.pipe([(-1.765, -1.0, high + 0.2), (-1.765, 1.0, high + 0.2)], 0.02, BLACK, 8, 0)
    for s in (-1, 1):
        name = "left" if s > 0 else "right"
        lined(
            t,
            name,
            s * 0.96,
            lambda d: rect(
                -1.5 + d, 1.28 - d, low + 0.14 + d, high - 0.12 - d, max(0.01, 0.12 - d), 5
            ),
            ((0.0, 0.016, BLACK), (0.016, 0.022, GOLD)),
            GREEN,
        )
        for z in (low + 0.05, high - 0.04):
            heads(
                t,
                [(u.x, s * 0.96, z) for u in spaced((-1.55, 0, 0), (1.35, 0, 0), 0.075)],
                (0, s, 0),
                GREEN.shaded(0.9),
                0.011,
            )
        for x in (-0.45, 0.5):
            heads(
                t,
                [(x, s * 0.96, low + 0.05 + 0.075 * k) for k in range(1, 10)],
                (0, s, 0),
                GREEN.shaded(0.9),
                0.011,
            )
    for z in (low + 0.05, high - 0.04):
        heads(
            t,
            [(-1.68, y.y, z) for y in spaced((0, -0.85, 0), (0, 0.85, 0), 0.075)],
            (-1, 0, 0),
            GREEN.shaded(0.9),
            0.011,
        )

    def heap(x: float, y: float) -> float:
        return (
            high
            + 0.02
            + 0.26
            * max(0.0, 1 - ((x - 0.1) / 1.65) ** 2) ** 0.6
            * max(0.0, 1 - (y / 1.05) ** 2) ** 0.7
        )

    t.coal((-1.45, 1.42), (-0.9, 0.9), heap, 71, (0.06, 0.12), COAL)
    t.turned(
        (-1.6, 0.0, high),
        (-1.6, 0, 9),
        [(0.0, 0.15), (0.12, 0.15), (0.13, 0.16), (0.15, 0.16), (0.16, 0.0)],
        BLACK,
        22,
        caps=False,
    )
    _ends(t, -1.83, -1)
    t.grime(0.2, 0.9)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_lion", engine), ("tnd_lion", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
