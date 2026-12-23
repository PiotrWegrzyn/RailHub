"""The Midland Railway's No. 158A of 1866, one of Matthew Kirtley's outside-framed 2-4-0s, with her tender, as she is kept.

Shapes, sizes and colours are the old game's drawings' (`Kirtley158` and `KirtleyTender` in `trains.py`), measured off six
photographs. What those drawings left out, such as every leaf of her springs, the bolts of her horn guides, the clack
and the pipe from her cab, what hangs on the walls inside it and the brakes, is read off the same photographs laid flat on
her sides. What stands between her frames is the usual inside motion of her day. x is forward from her middle, y to her
left and z up from the rails.
"""

import math
import random
import sys
from collections.abc import Callable, Sequence
from itertools import pairwise
from pathlib import Path

from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_kit import (
    COAL,
    COPPER,
    REST,
    Outline,
    Paint,
    Train,
    arc,
    around,
    circle,
    curved,
    rect,
    rounded,
    spaced,
    strung,
)
from train_parts import (
    cock,
    dial,
    glass,
    hangers,
    heads,
    hose,
    joint,
    lamp_iron,
    leaf_spring,
    lined,
    lubricator,
    nut,
    oil_can,
    only_afar,
    panel,
    plate_oval,
    ribbon_of,
    round_bar,
    screw_coupling,
    shovel,
    side,
    standpipe,
    valve,
)

RED = Paint((124, 24, 34), "gloss")
"""Crimson lake."""
DEEP = Paint((88, 18, 26))
"""The same in the dirt between the wheels."""
GOLD = Paint((240, 198, 92))
VERMILION = Paint((232, 86, 42), "gloss")
INNARDS = Paint((186, 62, 34))
"""What moves between the frames was painted to show up a crack."""
JET = Paint((20, 20, 23), "gloss")
INK = Paint((22, 24, 34))
BLOCK = Paint((72, 106, 134))
NAVY = Paint((30, 58, 88))
DUSK = Paint((62, 16, 24))
SMOKY = Paint((36, 36, 40), "gloss")
DULL = Paint((46, 46, 50))
TOPS = Paint((62, 61, 62), "matte")
TREAD = Paint((92, 88, 82), "matte")
TYRE = Paint((58, 56, 58), "iron")
GEAR = Paint((48, 47, 50), "iron")
HEADS = Paint((84, 68, 56), "iron")
"""The buffers' heads, bare iron rubbed brown."""
RODS = Paint((158, 156, 152))
BRIGHT = Paint((188, 190, 194), "metal")
BRASS = Paint((250, 194, 94), "metal")
OLD_BRASS = Paint((206, 158, 78), "metal")
BRONZE = Paint((132, 106, 88))
BUFF = Paint((206, 154, 84))
CEILING = Paint((196, 172, 138))
ROOF = Paint((84, 86, 90), "matte")
FLOORING = Paint((124, 92, 60), "matte")
PANE = Paint((86, 104, 114), "window")
FIRE = Paint((66, 26, 16), "matte")
SOOT = Paint((18, 17, 17), "matte")
BLOCKS = Paint((112, 84, 58), "matte")
WOOD = Paint((170, 140, 116), "matte")

DRIVERS = (-0.3555, -2.9465)
DRIVER_R = 0.925
LEADING = 2.0825
LEADING_R = 0.62
DECK = 1.312
PLATE = 1.159
PLATE_ENDS = (-4.0465, 3.5636)
BEAM = 3.5436
FRAME = 0.98
BOILER = (2.146, 0.68)
"""How high the boiler's middle is and how big round."""
FIREBOX = (-2.6685, -0.9675)
SMOKEBOX = (2.2836, 3.0305)
SMOKE_R = 0.735
SPLASHER = (0.69, 0.868)
RIM = (0.97, 1.029)
"""The black rim of a splasher, from the axle."""
CAB_Y = 0.872
CAB = (-3.9015, -2.6685)
ROOF_X = (-3.4665, -2.6165)
EAVE = 3.198
CROWN = 3.407
PIN = (0.13, -0.276)
"""Where a crank's pin stands from its axle on the right; the left side's runs a quarter turn ahead."""
CHIMNEY = 2.6806


def rise(x: float) -> float:
    """How high the running plate lies: in a wave over each driving axle."""
    off = min(abs(x - at) for at in DRIVERS)
    return DECK + (0.2 * math.cos(math.pi / 2 * off / 0.93) ** 2 if off < 0.93 else 0.0)


def wavy(a: float, b: float, step: float = 0.06) -> list[float]:
    """Places from a to b along the running plate, close together where it waves."""
    spots = {a, b}
    for at in DRIVERS:
        n = round(1.86 / step)
        spots |= {at - 0.93 + 1.86 * k / n for k in range(n + 1)}
    return [x for x in sorted(spots) if a <= x <= b]


def turns(n: int) -> list[float]:
    return [math.tau * k / n for k in range(n)]


def both(
    t: Train, line: Outline, at: float, wide: float, paint: Paint, closed: bool = False
) -> None:
    """A painted line on both sides of her, from afar fainter as a line narrower than a pixel looks."""
    t.lining("left", at, line, wide, paint, closed, 0.0022)
    t.lining("right", -at, line, wide, paint, closed, 0.0022)


def beside(line: Outline, far: float, closed: bool = False) -> Outline:
    """A line so far to the left of another's way."""
    points, n = [Vector(p) for p in line], len(line)
    out = []
    for i, p in enumerate(points):
        before = (p - points[i - 1]).normalized() if closed or i else (points[1] - p).normalized()
        after = (points[(i + 1) % n] - p).normalized() if closed or i < n - 1 else before
        across = Vector((-(before + after).y, (before + after).x)).normalized()
        out.append(p + across * far / max(0.35, across.dot(Vector((-before.y, before.x)))))
    return [(p.x, p.y) for p in out]


def gold(
    t: Train, line: Outline, at: float, wide: float = 0.013, closed: bool = False, hand: int = 1
) -> None:
    """A gold line on both sides of her with the crimson to the left of its way, or with `hand` -1 to its right. From afar a
    broad band there, only a little golden, stands in for what would break into dots."""
    with t.fine():
        t.lining("left", at, line, wide, GOLD, closed, 0.0032)
        t.lining("right", -at, line, wide, GOLD, closed, 0.0032)

    def band(reach: float, up: float, paint: Paint) -> None:
        near, far = beside(line, -hand * wide / 2, closed), beside(line, hand * reach, closed)
        for i in range(len(line) if closed else len(line) - 1):
            j = (i + 1) % len(line)
            for s in (-1, 1):
                t.face(
                    [(p[0], s * (at + up), p[1]) for p in (near[i], near[j], far[j], far[i])],
                    paint,
                    (0, s, 0),
                )

    band(0.055, 0.0006, RED.towards(GOLD, 0.3))
    with t.fine():
        band(0.0575, 0.0016, RED)


def shifted(points: Sequence[tuple[float, float]], u: float, v: float = 0.0) -> Outline:
    return [(p[0] + u, p[1] + v) for p in points]


# What she runs on


def wheels(t: Train) -> None:
    """Her two coupled pairs with sixteen spokes and the leading one with ten, all inside the frames, crimson with a gold
    line where the rim meets the tyre, and the axles that run out through the frames to the cranks."""

    def line(r: float, n: int) -> Callable[[], None]:
        inner = r - 0.065

        def dress() -> None:
            ring = [(0.1168, inner - 0.001), (0.1168, inner - 0.015)]
            with t.faint(RED, 0.45):
                t.turned((0, 0, 0), (0, 1, 0), ring, GOLD, n, caps=False)
            with t.fine():
                t.turned(
                    (0, 0, 0), (0, 1, 0), [(0.1565, 0.13), (0.1565, 0.118)], GOLD, 28, caps=False
                )

        return dress

    for x in DRIVERS:
        lead = x == DRIVERS[0]
        t.wheels(
            x,
            DRIVER_R,
            RED,
            16,
            TYRE,
            TYRE,
            (0.066, 0.05),
            0.175,
            angle=145.0 if lead else 40.0,
            weight=(66.0, 0.3) if lead else (44.0, 0.2),
            sides=64,
            skew=6.0,
            dress=line(DRIVER_R, 60),
            axle=not lead,
        )
        t.tube((x, -1.02, DRIVER_R), (x, 1.02, DRIVER_R), 0.088, GEAR, 20)
    t.wheels(
        LEADING,
        LEADING_R,
        RED,
        10,
        TYRE,
        TYRE,
        (0.066, 0.05),
        0.15,
        sides=52,
        dress=line(LEADING_R, 48),
    )
    t.tube((LEADING, -1.0, LEADING_R), (LEADING, 1.0, LEADING_R), 0.075, GEAR, 18)


FOOT = [
    (3.36, 0.838),
    (2.9235, 0.838),
    (2.8185, 0.828),
    (2.7135, 0.794),
    (2.6284, 0.742),
    (2.5435, 0.654),
    (2.4585, 0.522),
    (2.4055, 0.408),
    (1.7585, 0.408),
    (1.7335, 0.517),
    (1.6885, 0.568),
    (1.6186, 0.592),
    (1.5335, 0.594),
    (-3.312, 0.588),
]
"""The lower edge of her outside frames, from the front back."""
ARCH = [
    (-3.312, 0.625),
    (-3.334, 0.714),
    (-3.366, 0.785),
    (-3.411, 0.849),
    (-3.473, 0.908),
    (-3.546, 0.956),
    (-3.625, 0.992),
    (-3.705, 1.013),
    (-3.784, 1.021),
    (-4.0, 1.019),
]
"""Where they end behind in a round over the sheet with the steps."""


def dee(x: tuple[float, float], z: tuple[float, float], lean: float, inset: float = 0.0) -> Outline:
    """A hole cut through the frames: flat along its top and its foot, its shoulders falling away in a quarter of an oval."""
    (x0, x1), (z0, z1) = (x[0] + inset, x[1] - inset), (z[0] + inset, z[1] - inset)
    waist = z0 + 0.42 * (z1 - z0) if lean < 0.5 else z0 + 0.22 * (z1 - z0)
    low = waist - z0
    right = [(x1 - 0.1, z0), (x1 - 0.055, z0 + 0.1 * low), (x1 - 0.02, z0 + 0.4 * low), (x1, waist)]
    right += [
        (x1 - lean * (1 - math.cos(a)), waist + (z1 - waist) * math.sin(a))
        for a in (math.pi / 2 * k / 8 for k in range(1, 9))
    ]
    left = [(x0 + x1 - u, v) for u, v in right[::-1]]
    return right + left


HOLES = [(-2.535, -0.76), (0.045, 1.632)]
HOLE_Z = (0.668, 0.996)


def frames(t: Train) -> None:
    """The deep plate frames outside the wheels, cut through between them, black where the axle boxes slide and lined in
    gold everywhere, and what stands on their faces: the guides with their bolts, the keeps, the ties below."""
    top = [(x, rise(x) - 0.026) for x in wavy(-4.0, 3.36)]
    edge = [*top, *FOOT, *ARCH]
    with t.both_sides():
        cut = [dee(h, HOLE_Z, 0.4) for h in HOLES]
        t.sheet("side", edge, (FRAME - 0.026, FRAME), RED, cut, edge=JET)
        for h in HOLES:
            t.sheet(
                "side",
                dee(h, HOLE_Z, 0.4, -0.012),
                (FRAME, FRAME + 0.0012),
                JET,
                [dee(h, HOLE_Z, 0.4)],
            )
        # Inside the wheels stands a second pair, which carries the cranked axle.
        inner = [
            (-3.96, 1.27),
            (3.4, 1.27),
            (3.4, 0.84),
            (2.7, 0.8),
            (2.3, 0.5),
            (1.86, 0.5),
            (1.5, 0.66),
        ]
        for x in DRIVERS:
            inner += [(x + 0.3, 0.66), (x + 0.2, 0.52), (x - 0.2, 0.52), (x - 0.3, 0.66)]
        t.sheet("side", [*inner, (-3.96, 0.72)], (0.575, 0.6), DULL)
    for h in HOLES:
        gold(t, dee(h, HOLE_Z, 0.4, -0.0185), FRAME, closed=True, hand=-1)
    horns(t)
    # The gold line along the edge of each stretch of crimson.
    z, reach, stem, high = 0.606, 0.253, 0.042, 1.264
    behind, before = DRIVERS[1], DRIVERS[0]
    up = rise(before) - 0.03

    def flank(x: float, s: int) -> Outline:
        return [(x + s * reach, z), (x + s * reach, high), (x + s * stem, high), (x + s * stem, up)]

    gold(t, [*ARCH[:0:-1], (-3.318, z), *flank(behind, -1)], FRAME)
    gold(t, [*flank(behind, 1)[::-1], *flank(before, -1)], FRAME)
    toe = [(1.612, 0.606), (1.688, 0.584), (1.742, 0.53), (1.776, 0.424)]
    lead = [(LEADING - 0.222, 0.424), (LEADING - 0.222, 0.938), (LEADING - stem, 0.938)]
    gold(t, [*flank(before, 1)[::-1], *toe, *lead, (LEADING - stem, 1.215)], FRAME)
    lead = [(LEADING + stem, 1.215), (LEADING + stem, 0.938), (LEADING + 0.222, 0.938)]
    sweep = [(p[0] - 0.014, p[1] + 0.018) for p in FOOT[7:0:-1]]
    gold(t, [*lead, (LEADING + 0.222, 0.424), *sweep, (3.34, 0.856)], FRAME)
    with t.both_sides():
        spots = [(2.735, 1.12), (2.87, 1.12), (3.0, 1.12), (-3.29, 0.9), (-2.61, 0.9), (-0.72, 0.9)]
        spots += [(-1.95, 1.235), (-1.95, 1.13), (0.36, 1.235), (0.36, 1.13), (1.5, 1.235)]
        t.rivets([(x, FRAME, h) for x, h in spots], (0, 1, 0), RED, 0.016)
    plates(t)


def horns(t: Train) -> None:
    """Where the axle boxes slide in the frames: guides bolted on, boxes, keeps over them, the rods up to the springs."""
    out = FRAME
    for x in (*DRIVERS, LEADING):
        big = x != LEADING
        half, low, high = (0.25, 0.592, 1.26) if big else (0.218, 0.41, 0.934)
        stem = rise(x) - 0.026
        with t.both_sides():
            t.sheet("side", rect(x - half, x + half, low, high), (out, out + 0.0012), JET)
            t.sheet("side", rect(x - 0.036, x + 0.036, high - 0.01, stem), (out, out + 0.0012), JET)
            deep = 0.53 if big else 0.4
            for a in (-1, 1):
                rail = sorted((x + a * (half - 0.095), x + a * (half - 0.01)))
                t.box(tuple(rail), (out - 0.03, out + 0.02), (deep, high - 0.012), GEAR, 0.004)
                rib = sorted((x + a * (half - 0.095), x + a * (half - 0.072)))
                t.box(tuple(rib), (out + 0.02, out + 0.05), (deep, high - 0.075), GEAR, 0.004)
                n = 8 if big else 6
                run = (1.15, 0.61) if big else (0.815, 0.445)
                spots = [run[0] + (run[1] - run[0]) * k / (n - 1) for k in range(n)]
                t.bolts(
                    [(x + a * (half - 0.036), out + 0.02, h) for h in spots],
                    (0, 1, 0),
                    GEAR.shaded(1.3),
                    0.016,
                )
            # The keep that ties the guides together over the box, and the bar that ties them below it.
            wide, (h0, h1) = (0.176, (1.176, 1.236)) if big else (0.15, (0.836, 0.896))
            t.box((x - wide, x + wide), (out, out + 0.034), (h0, h1), RED, 0.003)
            with t.fine():
                t.lining(
                    "left",
                    out + 0.034,
                    rect(x - wide + 0.005, x + wide - 0.005, h0 + 0.005, h1 - 0.005),
                    0.01,
                    GOLD,
                )
            foot = (0.505, 0.594) if big else (0.318, 0.405)
            tie = 0.375 if big else 0.27
            t.box((x - tie, x + tie), (out - 0.045, out + 0.012), foot, GEAR, 0.005)
            for a in (-1, 1):
                for b in (tie - 0.05, tie - 0.15):
                    nut(
                        t,
                        (x + a * b, out + 0.012, sum(foot) / 2),
                        (0, 1, 0),
                        GEAR.shaded(1.25),
                        0.022,
                    )
            t.box(
                (x - 0.022, x + 0.022),
                (out - 0.018, out + 0.016),
                (h1 - 0.02, stem + 0.24),
                GEAR,
                0.004,
            )
            if big:
                box = (x - 0.15, x + 0.15)
                t.box(box, (out - 0.05, out + 0.034), (0.66, 1.135), GEAR.shaded(1.12), 0.01)
                t.box(
                    (x - 0.15, x + 0.15),
                    (out - 0.02, out + 0.044),
                    (1.12, 1.137),
                    GEAR.shaded(1.4),
                    0.003,
                )
            else:
                axle_box(t, x, LEADING_R, 1.114)
                t.box((x - 0.07, x + 0.07), (out, out + 0.022), (1.215, stem), RED, 0.004)


def axle_box(t: Train, x: float, z: float, out: float) -> None:
    """A leading or a tender axle's box, black, with a crimson face lined in gold and a lid to pour the oil under."""
    low, high = z - 0.205, z + 0.11
    t.box((x - 0.112, x + 0.112), (FRAME - 0.04, out - 0.05), (low, high), GEAR, 0.008)
    t.box(
        (x - 0.096, x + 0.096), (out - 0.06, out - 0.008), (low - 0.004, high - 0.01), DULL, 0.006
    )
    t.box((x - 0.102, x + 0.102), (out - 0.01, out), (low - 0.006, high - 0.012), RED, 0.002)
    ring = lambda d: rect(x - 0.1012 + d, x + 0.1012 - d, low - 0.0052 + d, high - 0.0128 - d)
    lined(t, "left", out, ring, [(0.0, 0.0125, GOLD), (0.0125, 0.06, RED)], RED, 0.0018, share=1.3)
    lid = [
        (x - 0.112, high - 0.012),
        (x + 0.112, high - 0.012),
        (x + 0.112, high + 0.036),
        (x + 0.09, high + 0.052),
    ]
    t.sheet(
        "side",
        [*lid, (x - 0.09, high + 0.052), (x - 0.112, high + 0.036)],
        (FRAME + 0.004, out + 0.014),
        GEAR.shaded(1.35),
        bevel=0.004,
    )
    with t.fine():
        t.tube(
            (x - 0.12, FRAME + 0.03, high + 0.04),
            (x + 0.12, FRAME + 0.03, high + 0.04),
            0.011,
            GEAR,
            8,
        )


def plates(t: Train) -> None:
    """The oval works plate on each frame, cast letters on vermilion."""
    at, z = 0.895, 1.13
    for s, name in ((-1, "right"), (1, "left")):
        face = s * FRAME
        ring = plate_oval((0.134, 0.072))
        t.sheet(
            "side",
            shifted(ring(0.0), at, z),
            tuple(sorted((face, face + s * 0.007))),
            VERMILION,
            bevel=0.002,
        )
        with t.fine():
            rim = shifted(ring(0.004), at, z)
            hole = shifted(ring(0.0085), at, z)
            t.sheet(
                "side", rim, tuple(sorted((face + s * 0.007, face + s * 0.0085))), BRASS, [hole]
            )
            top = face + s * 0.007
            for words, dz, high, long in (
                ("MIDLAND RY. CO.", 0.026, 0.0185, 0.165),
                ("DERBY", 0.0, 0.02, 0.1),
                ("1866", -0.031, 0.0215, 0.078),
            ):
                t.lettering(
                    words,
                    name,
                    top,
                    (at, z + dz),
                    high,
                    BRASS,
                    "block",
                    long,
                    depth=0.0015,
                    curves=2,
                )


# What makes her go


def drop(r0: float, r1: float, du: float, dv: float, inset: float = 0.0, n: int = 9) -> Outline:
    """The outline round two circles, one at nothing and one at (du, dv): a crank."""
    a, b = r0 - inset, r1 - inset
    way, far = math.atan2(dv, du), math.hypot(du, dv)
    open_ = math.acos((a - b) / far)
    big = [way + open_ + (math.tau - 2 * open_) * k / (2 * n) for k in range(2 * n + 1)]
    small = [way - open_ + 2 * open_ * k / n for k in range(n + 1)]
    return [(a * math.cos(q), a * math.sin(q)) for q in big] + [
        (du + b * math.cos(q), dv + b * math.sin(q)) for q in small
    ]


def cranks(t: Train) -> None:
    """The vermilion cranks on the ends of the coupled axles, outside the frames, and the rod between their pins."""
    for s in (-1, 1):
        du, dv = PIN if s < 0 else (-PIN[1], PIN[0])
        with side(t, s):
            for x in DRIVERS:
                with t.moved(x, 0, DRIVER_R):
                    t.sheet(
                        "side", drop(0.185, 0.102, du, dv), (1.0, 1.164), VERMILION, bevel=0.004
                    )
                    lines = [(0.0055, 0.0125, INK), (0.0125, 0.0235, GOLD)]
                    lined(
                        t,
                        "left",
                        1.164,
                        lambda d, du=du, dv=dv: drop(0.185, 0.102, du, dv, d),
                        lines,
                        VERMILION,
                        0.0022,
                    )
                    with t.fine():
                        for r in (0.108,):
                            ring = [(1.1655, r), (1.1655, r - 0.0035)]
                            t.turned(
                                (0, 0, 0), (0, 1, 0), ring, VERMILION.shaded(0.6), 36, caps=False
                            )
                        t.turned((0, 1.1645, 0), (0, 9, 0), [(0, 0.016), (0.0008, 0.016)], SOOT, 12)
                        t.turned(
                            (0, 1.1645, 0),
                            (0, 9, 0),
                            [(0, 0.022), (0.0004, 0.022)],
                            VERMILION.shaded(0.7),
                            14,
                        )
            low, high = ((x + du, DRIVER_R + dv) for x in DRIVERS[::-1])
            y = 1.182
            for x, z in (low, high):
                collar = [(1.16, 0.08), (y, 0.08)]
                t.turned((x, 0, z), (x, 1, z), collar, BRIGHT.shaded(0.8), 20)
            t.rod(low, high, y, RODS, (0.096, 0.096), 0.1, 0.044)
            for x, z in (low, high):
                eye = [
                    (x - 0.066, z + 0.06),
                    (x + 0.066, z + 0.06),
                    (x + 0.048, z + 0.13),
                    (x + 0.03, z + 0.152),
                ]
                eye += [(x - 0.03, z + 0.152), (x - 0.048, z + 0.13)]
                t.sheet("side", eye, (y + 0.002, y + 0.042), RODS, bevel=0.005)
                cap = [(y + 0.044, 0.07), (y + 0.05, 0.068), (y + 0.052, 0.052)]
                t.turned((x, 0, z), (x, 1, z), cap, BRIGHT, 22)
                with t.fine():
                    t.turned(
                        (x, 0, z),
                        (x, 1, z),
                        [(y + 0.052, 0.05), (y + 0.09, 0.05), (y + 0.094, 0.046)],
                        BRIGHT,
                        6,
                    )
                    t.turned(
                        (x, 0, z),
                        (x, 1, z),
                        [(y + 0.094, 0.028), (y + 0.104, 0.028), (y + 0.107, 0.02)],
                        BRIGHT.shaded(0.85),
                        12,
                    )
                    t.turned(
                        (x, y + 0.022, z + 0.15),
                        (x, y + 0.022, 9),
                        [(0, 0.022), (0.008, 0.022), (0.012, 0.013), (0.022, 0.011)],
                        RODS,
                        6,
                    )


def motion(t: Train) -> None:
    """What drives her, between the frames: two cylinders under the smokebox, the slide bars and crossheads behind them, the
    rods to the cranked axle and the eccentrics and links that move her valves."""
    x, r = DRIVERS[0], DRIVER_R
    y, z = 0.31, 1.02
    turn = math.degrees(math.atan2(PIN[1], PIN[0]))
    pins = t.crank_axle(x, r, [(-y, 0.28, turn + 180.0), (y, 0.28, turn + 270.0)], INNARDS, 0.085)
    t.box((2.36, 3.02), (-0.572, 0.572), (0.7, 1.3), SMOKY, 0.02)
    for at in sorted(pins):
        px, pz = pins[at]
        cross = px + math.sqrt(1.95**2 - (pz - z) ** 2)
        t.turned(
            (2.36, at, z),
            (-9, at, z),
            [
                (0, 0.24),
                (0.035, 0.235),
                (0.05, 0.2),
                (0.055, 0.09),
                (0.13, 0.08),
                (0.135, 0.055),
                (0.17, 0.05),
            ],
            GEAR,
            24,
        )
        with t.faint(DULL, 0.6):
            t.tube((2.25, at, z), (cross, at, z), 0.034, BRIGHT, 12)
        with t.faint(DULL, 0.6):
            for h in (0.115, -0.115):
                t.box((1.1, 2.3), (at - 0.045, at + 0.045), (z + h - 0.022, z + h + 0.022), RODS)
        t.box(
            (cross - 0.14, cross + 0.14),
            (at - 0.06, at + 0.06),
            (z - 0.092, z + 0.092),
            INNARDS.shaded(1.1),
            0.008,
        )
        t.tube((cross, at - 0.09, z), (cross, at + 0.09, z), 0.045, BRIGHT, 14)
        t.rod(
            (cross, z),
            (px, pz),
            at - 0.035 if at > 0 else at + 0.035,
            INNARDS.shaded(1.1),
            (0.085, 0.125),
            0.1,
            0.07,
        )
        # Two eccentrics a side beside the crank, their rods to a slotted link and the valve's spindle out of the chest.
        s = 1 if at > 0 else -1
        for k, bent in enumerate((62.0, 205.0)):
            q = s * (0.045 + 0.075 * k)
            a = math.radians(turn + (180.0 if at < 0 else 270.0) + bent)
            ex, ez = x + 0.075 * math.cos(a), r + 0.075 * math.sin(a)
            t.turned((ex, q - 0.028, ez), (ex, 9, ez), [(0, 0.16), (0.056, 0.16)], INNARDS, 24)
            t.turned((ex, q - 0.02, ez), (ex, 9, ez), [(0, 0.178), (0.04, 0.178)], BRONZE, 24)
            t.bar(
                [(ex + 0.15, q, ez), (1.0, q, 1.09 + (0.14 if k else -0.14))],
                0.024,
                0.045,
                INNARDS,
                (0, 0, 1),
            )
        link = [
            (1.03 + 0.05 * math.cos(a) * 1.2 - 0.05, 1.09 + 0.2 * a)
            for a in (-1.0, -0.5, 0.0, 0.5, 1.0)
        ]
        t.sheet("side", ribbon_of(link, 0.07), (s * 0.05, s * 0.105), INNARDS, bevel=0.004)
        with t.fine():
            t.tube((1.02, s * 0.08, 1.09), (2.4, s * 0.12, 1.12), 0.021, BRIGHT, 10)
        t.bar([(1.02, s * 0.12, 1.29), (0.8, s * 0.12, 1.33)], 0.022, 0.05, INNARDS)
    # The plate that holds the far ends of the slide bars, and the weigh shaft over the links.
    hole = [circle(at, z, 0.1, 20) for at in (-y, y)]
    t.sheet("front", rect(-0.575, 0.575, 0.78, 1.27), (1.06, 1.1), INNARDS.shaded(0.85), hole)
    t.tube((0.8, -0.575, 1.33), (0.8, 0.575, 1.33), 0.035, INNARDS, 14)
    for a, low in ((-3.98, 0.86), (0.3, 1.18), (3.3, 0.86)):
        t.box((a - 0.02, a + 0.02), (-0.955, 0.955), (low, 1.285), DULL)
    # The fire's box hangs down between the axles, with the ash pan under it.
    t.box((-2.6, -1.02), (-0.565, 0.565), (0.62, 1.4), DULL.shaded(0.7))
    pan = []
    for h, a, b, w in (
        (0.62, -2.62, -1.0, 0.57),
        (0.42, -2.5, -1.1, 0.52),
        (0.36, -2.46, -1.16, 0.48),
    ):
        pan.append([(a, -w, h), (b, -w, h), (b, w, h), (a, w, h)])
    t.loft(pan, DULL.shaded(0.85))


def brakes(t: Train) -> None:
    """A wooden block ahead of each coupled wheel on its hanger, the beams across and the rods back to the shaft under the
    cab, and the pipes that sand the rails."""
    rust = Paint((92, 84, 76), "iron")
    for x in DRIVERS:
        with t.both_sides():
            shoe = [
                *arc(x, DRIVER_R, DRIVER_R + 0.012, -40.0, -4.0, 9),
                *arc(x, DRIVER_R, DRIVER_R + 0.11, -8.0, -36.0, 7),
            ]
            t.sheet("side", shoe, (0.69, 0.8), BLOCKS, bevel=0.006)
            strap = [
                *arc(x, DRIVER_R, DRIVER_R + 0.105, -31.0, -13.0, 5),
                *arc(x, DRIVER_R, DRIVER_R + 0.145, -15.0, -29.0, 4),
            ]
            t.sheet("side", strap, (0.715, 0.775), rust, bevel=0.004)
            head, foot = Vector((x + 1.085, 0.815, 0.985)), Vector((x + 0.85, 0.815, 0.27))
            t.bar([head, foot], 0.026, 0.075, rust, (1, 0, 0))
            spot = head.lerp(foot, 0.52)
            for at, r in ((head, 0.05), (spot, 0.038), (foot, 0.045)):
                t.turned(
                    (at.x, 0.79, at.z),
                    (at.x, 9, at.z),
                    [(0, r), (0.05, r), (0.056, r * 0.8)],
                    rust,
                    16,
                )
                nut(t, (at.x, 0.846, at.z), (0, 1, 0), rust, 0.022)
            t.tube((head.x, 0.6, head.z), (head.x, 0.8, head.z), 0.032, GEAR, 12)
            t.tube((spot.x, 0.72, spot.z), (spot.x, 0.8, spot.z), 0.024, rust, 10)
        t.box((x + 0.82, x + 0.88), (-0.8, 0.8), (0.235, 0.305), rust, 0.006)
        t.bar(
            [(x + 0.85, 0, 0.27), (x - 1.72 if x == DRIVERS[0] else -3.55, 0, 0.27)],
            0.05,
            0.026,
            rust,
        )
    t.tube((-3.55, -0.58, 0.5), (-3.55, 0.58, 0.5), 0.05, GEAR, 14)
    t.bar([(-3.55, 0, 0.5), (-3.55, 0, 0.25)], 0.04, 0.08, GEAR, (1, 0, 0))
    with t.both_sides():
        t.box((0.86, 1.2), (0.66, 0.92), (0.62, DECK - 0.02), DULL, 0.012)
        sand = [(0.96, 0.755, 0.64), (0.96, 0.755, 0.27), (0.86, 0.755, 0.165), (0.08, 0.755, 0.15)]
        t.pipe([Vector(p) for p in sand], 0.019, rust, 10, 0.09)
        with t.fine():
            t.box((0.93, 0.99), (0.72, 0.79), (0.47, 0.5), rust, 0.003)
            t.turned(
                (1.055, 0.79, DECK),
                (1.055, 0.79, 9),
                [
                    (0, 0.07),
                    (0.018, 0.07),
                    (0.02, 0.112),
                    (0.045, 0.112),
                    (0.052, 0.1),
                    (0.056, 0.0),
                ],
                SMOKY,
                24,
            )
            t.turned(
                (1.055, 0.79, DECK + 0.055),
                (1.055, 0.79, 9),
                [(0, 0.02), (0.02, 0.022), (0.026, 0.012), (0.026, 0)],
                SMOKY,
                12,
            )


# The running plate and what stands on it


def running_plate(t: Train) -> None:
    """The plate along her sides, rising in a wave over each driving axle, with its worn edge."""
    worn = Paint((112, 109, 106), "iron")
    spots = wavy(*PLATE_ENDS)
    for cut in (CAB[0], CAB[1], *SMOKEBOX, 3.36):
        spots = sorted({*spots, cut})
    thick = 0.024
    with t.both_sides():
        for a, b in pairwise(spots):
            za, zb = rise(a), rise(b)
            middle = (a + b) / 2
            inner = (
                0.0
                if middle > SMOKEBOX[1] or middle < CAB[0]
                else 0.668
                if middle < CAB[1]
                else 0.6
            )
            for out, z0, z1, paint in ((1, za, zb, TOPS), (-1, za - thick, zb - thick, DULL)):
                ring = [
                    (a, inner, z0),
                    (b, inner, z1),
                    (b, PLATE - 0.004, z1),
                    (a, PLATE - 0.004, z0),
                ]
                t.face(ring, paint, (0, 0, out))
            edge = [(0.0, PLATE - 0.004), (-0.005, PLATE), (-thick, PLATE - 0.002)]
            for (h0, y0), (h1, y1) in pairwise(edge):
                ring = [(a, y0, za + h0), (b, y0, zb + h0), (b, y1, zb + h1), (a, y1, za + h1)]
                t.face(ring, worn, (0, 1, 0.2))
            if b > 3.37:
                continue
            # The angle that joins it to the frames.
            low = [
                (a, FRAME, za - 0.075),
                (b, FRAME, zb - 0.075),
                (b, FRAME + 0.012, zb - 0.075),
                (a, FRAME + 0.012, za - 0.075),
            ]
            t.face(low, DEEP, (0, 0, -1))
            face = [
                (a, FRAME + 0.012, za - 0.075),
                (b, FRAME + 0.012, zb - 0.075),
                (b, FRAME + 0.012, zb - thick),
                (a, FRAME + 0.012, za - thick),
            ]
            t.face(face, DEEP.towards(RED, 0.5), (0, 1, 0))
        for x in PLATE_ENDS:
            way = 1 if x > 0 else -1
            t.box(
                tuple(sorted((x, x - way * 0.012))),
                (0.0, PLATE - 0.004),
                (DECK - thick, DECK),
                worn,
            )
        # Bolts through its edge, and the seams between its sheets.
        n = 46
        run = [
            PLATE_ENDS[0] + 0.08 + (PLATE_ENDS[1] - PLATE_ENDS[0] - 0.16) * k / n
            for k in range(n + 1)
        ]
        spots = [
            (x, 0.995, rise(x))
            for x in run
            if all(abs(abs(x - at) - 0.455) > 0.05 for at in DRIVERS)
        ]
        heads(t, spots, (0, 0, 1), TOPS.shaded(1.25), 0.013)
        with t.fine():
            for x in (-1.62, 1.33):
                t.box((x - 0.002, x + 0.002), (0.88, PLATE - 0.006), (DECK, DECK + 0.0008), SOOT)


def crest(x: float, at: float, r: float) -> float:
    return DRIVER_R + math.sqrt(max(0.0, r * r - (x - at) ** 2))


def strip(
    at: float,
    low: Callable[[float], float],
    high: Callable[[float], float],
    reach: float,
    n: int = 30,
) -> Outline:
    """What lies between two lines over a wheel, out to where the upper one comes down to the lower."""
    spots = [at - reach + 2 * reach * k / n for k in range(n + 1)]
    under = [(x, low(x)) for x in spots]
    return under + [(x, high(x)) for x in spots[::-1] if high(x) > low(x) + 1e-4]


def splashers(t: Train) -> None:
    """Over each coupled wheel a crimson sheet in a broad black rim lined in gold, its black top bolted to angle irons that
    run round both its edges, and another iron along its foot."""
    (inner, outer), (small, big) = SPLASHER, RIM
    foot = math.sqrt(big**2 - (DECK - DRIVER_R) ** 2)
    turn = math.degrees(math.asin((DECK - DRIVER_R) / big))
    for x in DRIVERS:
        rear = x == DRIVERS[1]
        # In the cab the sheet stands clear of the wheel's flange, elsewhere the boiler is in its way.
        inner = 0.664 if rear else SPLASHER[0]
        with t.both_sides():
            t.sheet(
                "side",
                strip(x, lambda u: rise(u) - 0.01, lambda u, x=x: crest(u, x, big), foot),
                (outer - 0.012, outer),
                RED,
            )
            ring = [
                *arc(x, DRIVER_R, big, turn, 180 - turn, 40),
                *arc(
                    x,
                    DRIVER_R,
                    small,
                    180 - math.degrees(math.asin((DECK - DRIVER_R) / small)),
                    math.degrees(math.asin((DECK - DRIVER_R) / small)),
                    38,
                ),
            ]
            t.sheet("side", ring, (outer, outer + 0.0085), JET, bevel=0.0025)
            # The angle along the running plate, its bolts and the gold line over it.
            reach = 0.885
            t.sheet(
                "side",
                strip(x, rise, lambda u: rise(u) + 0.046, reach),
                (outer, outer + 0.009),
                JET,
            )
            line = [(x - 0.86 + 1.72 * k / 26, 0.0) for k in range(27)]
            bolts = [(x - 0.8 + 1.6 * k / 12) for k in range(13)]
            heads(
                t,
                [(u, outer + 0.009, rise(u) + 0.024) for u in bolts],
                (0, 1, 0),
                JET.shaded(1.7),
                0.013,
            )
            # The top, in three breadths: the lip over the face, the sheet and the iron along its back.
            for a, b, r, paint in (
                (outer + 0.012, outer - 0.03, big + 0.007, DULL),
                (outer - 0.03, inner + 0.035, big + 0.002, TOPS),
                (inner + 0.035, inner - 0.006, big + 0.009, DULL),
            ):
                top = arc(x, DRIVER_R, r, turn, 180 - turn, 40)
                for (u0, v0), (u1, v1) in pairwise(top):
                    ring_ = [(u0, a, v0), (u1, a, v1), (u1, b, v1), (u0, b, v0)]
                    t.face(
                        ring_,
                        paint,
                        (0, 0, 1) if abs((u0 + u1) / 2 - x) < 0.7 else ((u0 + u1) / 2 - x, 0, 0.3),
                    )
            lip = arc(x, DRIVER_R, big + 0.007, turn, 180 - turn, 40)
            under = arc(x, DRIVER_R, big - 0.006, turn, 180 - turn, 40)
            for (p0, p1), (q0, q1) in zip(pairwise(lip), pairwise(under), strict=True):
                t.face(
                    [
                        (p0[0], outer + 0.012, p0[1]),
                        (p1[0], outer + 0.012, p1[1]),
                        (q1[0], outer + 0.012, q1[1]),
                        (q0[0], outer + 0.012, q0[1]),
                    ],
                    DULL,
                    (0, 1, 0),
                )
            spots = []
            for k in range(17):
                a = math.radians(turn + 6 + (168 - 2 * turn) * k / 16)
                spots.append(Vector((math.cos(a), 0, math.sin(a))))
            for y in (outer - 0.012, inner + 0.015):
                for up in spots:
                    at = Vector((x, y, DRIVER_R)) + up * (big + 0.008)
                    if not (rear and y > outer - 0.03 and CAB[0] < at.x < CAB[1]):
                        heads(t, [at], up, DULL.shaded(1.5), 0.012)
            wall = arc(x, DRIVER_R, big, turn, 180 - turn, 24)
            paint = BUFF.shaded(0.8) if rear else JET
            t.sheet(
                "side",
                [*wall, (x - foot, DECK - 0.02), (x + foot, DECK - 0.02)],
                (inner, inner + 0.004),
                paint,
            )
        for r in (small - 0.0065, big + 0.0135):
            low = math.degrees(math.asin((DECK - DRIVER_R + (0.05 if r < 1 else 0.015)) / r))
            at = outer + 0.0085 if r < 1 else (CAB_Y if rear else 0.6865)
            span = arc(x, DRIVER_R, r, low, 180 - low, 40)
            if r > 1 and rear:
                span = [p for p in span if p[0] < CAB[1] - 0.03 and p[0] > CAB[0] + 0.02]
            if r > 1 and not rear:
                continue
            gold(t, span, at if r > 1 else outer, 0.012, hand=-1 if r > 1 else 1)
        gold(t, [(u, rise(u) + 0.053) for u, _ in line], outer, 0.012)
    # The iron that joins the front pair's to the boiler, black with a gold line round it.
    x, inner = DRIVERS[0], SPLASHER[0]
    with t.both_sides():
        ring = [
            *arc(x, DRIVER_R, 1.078, 21.5, 158.5, 40),
            *arc(x, DRIVER_R, RIM[1], 159.0, 21.0, 40),
        ]
        t.sheet("side", ring, (inner - 0.01, inner), JET.towards(GOLD, 0.2))
        with t.fine():
            t.sheet("side", ring, (inner - 0.009, inner + 0.001), JET)
            t.lining(
                "left",
                inner - 0.0085,
                arc(x, DRIVER_R, 1.0845, 24.0, 158.5, 40),
                0.012,
                GOLD,
                False,
                0.0022,
            )


def springs(t: Train) -> None:
    """The leaf springs, standing on the running plate over every axle in links that go down through it to the frames."""
    y = (0.93, 1.031)
    for x in DRIVERS:
        with t.both_sides():
            leaf_spring(t, x, y, 1.796, 0.449, (1.552, 1.7), RED, GOLD, 8, 0.0106, JET, 0.57)
            hangers(t, x, y, 1.796, 0.449, 1.168, RED)
            t.box((x - 0.06, x + 0.06), (0.94, 1.02), (rise(x) - 0.004, 1.555), JET, 0.006)
    x = LEADING - 0.015
    with t.both_sides():
        leaf_spring(t, x, y, 1.692, 0.4425, (1.343, 1.552), RED, GOLD, 14, 0.0107, JET, 0.44)
        hangers(t, x, y, 1.692, 0.4425, 1.112, RED)
        t.box((x - 0.055, x + 0.055), (0.94, 1.02), (DECK - 0.004, 1.346), JET, 0.006)


def tread(
    t: Train, x: tuple[float, float], y: tuple[float, float], z: float, curl: int = 1
) -> None:
    """A step: a chequered plate, its ends turned up."""
    x0, x1 = x
    line = [
        (x0, z + 0.034),
        (x0 + 0.012, z + 0.006),
        (x0 + 0.04, z),
        (x1 - 0.04, z),
        (x1 - 0.012, z + 0.006),
        (x1, z + 0.034),
    ]
    if curl < 0:
        line = [(x0, z), *line[3:]]
    t.sheet("side", [*line, *[(u, v - 0.015) for u, v in line[::-1]]], y, TREAD)
    with t.fine():
        n = max(2, round((x1 - x0) / 0.045))
        for k in range(1, n):
            u = x0 + (x1 - x0) * k / n
            t.box(
                (u - 0.005, u + 0.005),
                (y[0] + 0.02, y[1] - 0.012),
                (z, z + 0.004),
                TREAD.shaded(1.25),
            )


def steps(t: Train) -> None:
    """The steps behind the cab's and beside the leading wheels, on crimson sheets lined in gold inside the frames, and the
    irons that sweep the rails."""
    at = FRAME - 0.026
    sheet = [
        (-4.0265, 1.27),
        (-3.3, 1.27),
        (-3.3, 0.6),
        (-3.384, 0.565),
        (-3.4265, 0.494),
        (-3.4345, 0.392),
        (-4.0265, 0.392),
    ]
    with t.both_sides():
        t.sheet("side", sheet, (at - 0.02, at), RED, edge=JET)
        for a, b, z, deep in ((-4.0265, -3.4165, 0.362, 0.1), (-4.0265, -3.6765, 0.807, 0.095)):
            t.box(
                (a, b - 0.012 if z < 0.5 else b),
                (at, at + 0.012),
                (z - 0.012, z + deep),
                GEAR,
                0.003,
            )
            tread(t, (a, b + 0.02), (at + 0.01, 1.15), z, -1)
            spots = [
                (a + 0.05 + (b - a - 0.1) * k / 4, at + 0.012, z + deep * 0.62) for k in range(5)
            ]
            t.bolts(spots, (0, 1, 0), GEAR.shaded(1.3), 0.012)
    line = [
        (-3.325, 0.608),
        (-3.4, 0.578),
        (-3.436, 0.515),
        (-3.447, 0.472),
        (-4.013, 0.472),
        (-4.013, 0.79),
    ]
    gold(t, line, at, hand=-1)
    gold(t, [(-4.013, 0.914), (-3.664, 0.914), (-3.664, 0.822)], at)
    with t.both_sides():
        for a, b, way in ((1.5735, 1.8335, -1), (2.3535, 2.6735, 1)):
            toe = a if way < 0 else b
            root = b if way < 0 else a
            curve = [
                (toe, 0.403),
                (toe - way * 0.008, 0.48),
                (toe - way * 0.035, 0.55),
                (toe - way * 0.09, 0.61),
                (toe - way * 0.16, 0.655),
            ]
            sheet = [(root, 0.403), *curve, (root, 0.7)]
            t.sheet("side", sheet, (at - 0.018, at), RED, edge=JET)
            tread(
                t,
                (a - (0.02 if way < 0 else 0), b + (0.02 if way > 0 else 0)),
                (at - 0.005, 1.15),
                0.397,
            )
            t.box((a + 0.02, b - 0.02), (at, at + 0.012), (0.385, 0.45), GEAR, 0.003)
        iron = [
            (2.985, 0.85),
            (3.245, 0.85),
            (3.238, 0.72),
            (3.2, 0.56),
            (3.182, 0.4),
            (3.17, 0.2),
            (3.155, 0.185),
            (3.095, 0.185),
            (3.08, 0.2),
            (3.058, 0.46),
            (3.035, 0.62),
            (3.01, 0.75),
        ]
        t.sheet("side", iron, (at - 0.018, at), GEAR, bevel=0.004)
        for u in (3.05, 3.18):
            nut(t, (u, at, 0.795), (0, 1, 0), BRIGHT, 0.02)
        t.box((2.99, 3.24), (at - 0.05, at - 0.018), (0.76, 0.9), GEAR)
    for way, a, b in ((-1, 1.5735, 1.8335), (1, 2.3535, 2.6735)):
        toe = a if way < 0 else b
        root = b if way < 0 else a
        line = [
            (root - way * 0.0, 0.468),
            (toe - way * 0.017, 0.468),
            (toe - way * 0.025, 0.505),
            (toe - way * 0.052, 0.548),
            (toe - way * 0.1, 0.594),
            (toe - way * 0.15, 0.625),
        ]
        gold(t, line, at, hand=way)


# The boiler and what stands on it


def firebox_line(out: float = 0.0) -> Outline:
    """The firebox across, (y, z), from its foot on the left over the top to the right: its sides run down from the boiler's
    round and turn in at the foot."""
    z, r = BOILER
    r += out
    foot = [
        (0.62, 1.362 - out),
        (0.652 + out * 0.6, 1.372 - out * 0.6),
        (0.673 + out, 1.398),
        (r, 1.44),
        (r, 1.75),
    ]
    return [*foot, *arc(0.0, z, r, 0.0, 180.0, 40), *[(-y, h) for y, h in foot[::-1]]]


def clad(t: Train, x: tuple[float, float], out: float, paint: Paint) -> None:
    """A sheet round the firebox from one place along it to another."""
    line = firebox_line(out)
    a, b = x
    for (y0, z0), (y1, z1) in pairwise(line):
        ring = [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)]
        t.face(
            ring, paint, (0, (y0 + y1) / 2, (z0 + z1) / 2 - (BOILER[0] if z0 + z1 > 3.2 else 1.6))
        )


BAND = Paint((114, 76, 47))
"""What a black band between two gold lines comes to from afar."""


def hoop(t: Train, x: float, box: bool) -> None:
    """A black band round the boiler between two gold lines."""
    z, r = BOILER
    lines = ((-0.029, -0.0185, GOLD), (-0.0185, 0.0185, JET), (0.0185, 0.029, GOLD))

    def ring(a: float, b: float, up: float, paint: Paint) -> None:
        if box:
            clad(t, (x + a, x + b), up, paint)
        else:
            t.turned((x, 0, z), (9, 0, z), [(a, r + up), (b, r + up)], paint, 72, caps=False)

    with only_afar(t, RED, 1.0):
        ring(-0.036, 0.036, 0.0008, BAND)
    with t.fine():
        for a, b, paint in lines:
            ring(a, b, 0.0045 if paint is JET else 0.0034, paint)
        if not box:
            for a in (-0.0185, 0.0185):
                t.turned(
                    (x, 0, z),
                    (9, 0, z),
                    [(a, r), (a, r + 0.0045)][:: 1 if a < 0 else -1],
                    JET,
                    72,
                    caps=False,
                )


def boiler(t: Train) -> None:
    """The boiler and the firebox in one round, crimson, its sheets held by black bands lined in gold."""
    z, r = BOILER
    t.turned(
        (FIREBOX[1], 0, z), (9, 0, z), [(0, r), (SMOKEBOX[0] - FIREBOX[1], r)], RED, 72, caps=False
    )
    clad(t, FIREBOX, 0.0, RED)
    # The firebox's front, down behind the front wheels, and the dark within.
    throat = [(y, h) for y, h in firebox_line() if h < z + 0.01]
    t.sheet("front", throat, (FIREBOX[1] - 0.012, FIREBOX[1]), RED.shaded(0.8))
    for x in (-1.0066, 0.1215, 1.1534, 2.2415):
        hoop(t, x, x < FIREBOX[1])
    # Its foot between the splashers: the angle iron along it and the gold line over that.
    rear, front = DRIVERS[1] + 0.985, DRIVERS[0] - 1.02
    for s in (-1, 1):
        with side(t, s):
            foot_of_firebox(t, rear, front)
    with t.both_sides():
        # Plugs on the shoulder of the firebox, to wash it out by.
        for x in (-2.32, -1.82, -1.32):
            a = math.radians(47.0)
            out = Vector((0, math.sin(a), math.cos(a)))
            at = Vector((x, 0, z)) + out * r
            with t.fine():
                t.turned(
                    at, at + out, [(0, 0.034), (0.008, 0.034), (0.012, 0.022)], RED.shaded(0.9), 14
                )
                t.box(
                    (at.x - 0.011, at.x + 0.011),
                    (at.y - 0.004, at.y + 0.018),
                    (at.z - 0.006, at.z + 0.018),
                    RED.shaded(0.8),
                )
    rail(t)
    clacks(t)


def foot_of_firebox(t: Train, rear: float, front: float) -> None:
    """The angle iron it stands on between the splashers, with its bolts, and the gold line over that."""
    t.box((rear - 0.1, front + 0.05), (0.62, 0.7), (DECK, 1.348), JET, 0.003)
    heads(
        t,
        spaced((rear + 0.03, 0.7, 1.334), (front - 0.03, 0.7, 1.334), 0.13),
        (0, 1, 0),
        JET.shaded(1.7),
        0.013,
    )
    t.box((rear, front), (0.64, 0.683), (1.35, 1.384), RED)
    with t.fine():
        t.lining(
            "left",
            0.683,
            [(rear + 0.02, 1.3635), (front - 0.02, 1.3635)],
            0.013,
            GOLD,
            False,
            0.0032,
        )
    with only_afar(t, RED, 0.3):
        t.lining(
            "left", 0.683, [(rear + 0.02, 1.387), (front - 0.02, 1.387)], 0.06, GOLD, False, 0.0006
        )


def rail(t: Train) -> None:
    """The handrail along each side, a pipe on turned knobs that takes steam forward to the blower on the left and on the
    right down from her ejector."""
    z, r = BOILER
    high, y = 2.392, 0.79
    iron = JET.shaded(1.5)
    knobs = (-2.6065, -1.5205, -0.4395, 0.5705, 1.5805, 2.8535)
    for s in (-1, 1):
        with side(t, s):
            # From afar a dark stripe on the boiler stands for it.
            with only_afar(t, RED, 0.5):
                q0, q1 = math.radians(20.0), math.radians(25.0)
                for a, b in ((CAB[1] + 0.05, FIREBOX[1]), (FIREBOX[1], SMOKEBOX[0] - 0.05)):
                    t.face(
                        [
                            (p, (r + 0.0014) * math.cos(q), z + (r + 0.0014) * math.sin(q))
                            for p, q in ((a, q0), (b, q0), (b, q1), (a, q1))
                        ],
                        iron,
                        (0, 0.9, 0.4),
                    )
            with t.fine():
                t.tube((-2.64, y, high), (3.06, y, high), 0.022, iron, 14)
                for x in knobs:
                    a = math.atan2(y, high - z)
                    way = Vector((0, math.sin(a), math.cos(a)))
                    at = Vector((x, 0, z)) + way * ((SMOKE_R if x > SMOKEBOX[0] else r) - 0.004)
                    end = Vector((x, y, high))
                    far = (end - at).length
                    t.turned(
                        at,
                        end,
                        [
                            (0, 0.03),
                            (0.01, 0.028),
                            (0.02, 0.016),
                            (far - 0.03, 0.013),
                            (far - 0.012, 0.02),
                        ],
                        iron,
                        12,
                        caps=False,
                    )
                    t.turned(
                        (x, y, high),
                        (9, y, high),
                        [(-0.034, 0.024), (-0.024, 0.033), (0.024, 0.033), (0.034, 0.024)],
                        iron,
                        14,
                        caps=False,
                    )
                t.turned(
                    (3.06, y, high),
                    (9, y, high),
                    [(-0.03, 0.026), (-0.02, 0.034), (0.0, 0.036), (0.016, 0.028), (0.022, 0.0)],
                    iron,
                    14,
                )
                t.turned(
                    (CAB[1], y, high),
                    (9, y, high),
                    [(0, 0.05), (0.012, 0.05), (0.016, 0.032), (0.05, 0.03)],
                    iron,
                    16,
                )
                t.bolts(
                    around((CAB[1] + 0.012, y, high), (1, 0, 0), 0.041, 4, 0.8),
                    (1, 0, 0),
                    iron,
                    0.008,
                )


def clacks(t: Train) -> None:
    """On both sides the clack that lets the feed water into the boiler, with its pipe from below; beside it the block on the
    handrail with a pipe of its own, and over it the small tap for her sanding gear."""
    z, r = BOILER
    x, y = 1.62, 0.8
    iron = SMOKY
    with t.both_sides():
        body = [
            (1.935, 0.05),
            (1.935, 0.085),
            (1.957, 0.085),
            (1.957, 0.08),
            (1.961, 0.085),
            (1.982, 0.085),
            (1.984, 0.05),
            (2.02, 0.058),
            (2.15, 0.058),
            (2.156, 0.076),
            (2.182, 0.078),
            (2.184, 0.072),
            (2.188, 0.078),
            (2.212, 0.078),
            (2.214, 0.05),
            (2.222, 0.04),
            (2.222, 0.0),
        ]
        t.turned((x, y, 0), (x, y, 1), body, iron, 26, caps=False)
        for h, way, n in ((2.212, 1, 4), (1.935, -1, 4)):
            for k in range(n):
                a = math.radians(45 + 90 * k)
                nut(
                    t,
                    (x + 0.06 * math.cos(a), y + 0.06 * math.sin(a), h),
                    (0, 0, way),
                    iron.shaded(1.3),
                    0.0155,
                )
        seat = 2.1
        a = math.acos((seat - z) / r)
        way = Vector((0, math.sin(a), math.cos(a)))
        at = Vector((x, 0, z)) + way * (r - 0.004)
        t.turned(
            at,
            at + way,
            [
                (0, 0.108),
                (0.022, 0.108),
                (0.024, 0.098),
                (0.044, 0.096),
                (0.046, 0.05),
                (0.13, 0.048),
            ],
            iron,
            28,
        )
        t.bolts(around(at + way * 0.044, way, 0.076, 6), way, iron.shaded(1.3), 0.014)
        with t.fine():
            ring = [(0.0055, 0.121), (0.0055, 0.109)]
            t.turned(at, at + way, ring, GOLD, 30, caps=False)
        feed = curved(
            [
                (x, y, 1.94),
                (x, y, 1.84),
                (x, y - 0.045, 1.7),
                (x, y - 0.17, 1.52),
                (x, y - 0.25, 1.36),
                (x, y - 0.26, 1.22),
            ],
            4,
        )
        t.pipe(feed, 0.03, iron, 14, 0)
        # The block on the rail, where the pipe from the cab turns down to the injector.
        b = 1.86
        t.box((b - 0.078, b + 0.078), (y - 0.036, y + 0.036), (2.35, 2.436), iron, 0.006)
        drain = curved(
            [
                (b, y, 2.35),
                (b, y, 2.2),
                (b, y - 0.012, 2.02),
                (b, y - 0.06, 1.82),
                (b, y - 0.16, 1.6),
                (b, y - 0.25, 1.42),
                (b, y - 0.27, 1.24),
            ],
            4,
        )
        t.pipe(drain, 0.031, iron, 14, 0)
        t.turned(
            (b, y, 2.35),
            (b, y, -9),
            [(0, 0.05), (0.02, 0.052), (0.024, 0.042), (0.05, 0.042)],
            iron,
            8,
        )
        t.tube((b + 0.078, y, 2.392), (2.4, y, 2.392), 0.028, iron, 14)
        with t.fine():
            for u in (-0.042, 0.042):
                nut(t, (b + u, y, 2.436), (0, 0, 1), iron.shaded(1.3), 0.02)
                nut(t, (b + u, y, 2.35), (0, 0, -1), iron.shaded(1.3), 0.016)
            t.turned(
                (b, y + 0.036, 2.393),
                (b, 9, 2.393),
                [(0, 0.028), (0.002, 0.028), (0.002, 0.024)],
                iron.shaded(1.4),
                18,
                caps=False,
            )
            for u in (b + 0.09, 2.05, 2.38):
                t.turned(
                    (u, y, 2.392),
                    (9, y, 2.392),
                    [(-0.014, 0.03), (-0.01, 0.037), (0.01, 0.037), (0.014, 0.03)],
                    iron,
                    6,
                )
            # A thin oil pipe out of the smokebox, tied to the rail.
            thin = [
                (2.43, 0.715, 2.25),
                (2.39, 0.746, 2.235),
                (2.3, 0.743, 2.206),
                (2.255, 0.728, 2.2),
                (2.2, 0.706, 2.198),
                (1.96, 0.715, 2.196),
                (1.925, 0.72, 2.15),
                (1.92, 0.728, 1.95),
                (1.94, 0.69, 1.75),
                (1.95, 0.56, 1.48),
                (1.95, 0.53, 1.25),
            ]
            t.pipe(curved([Vector(p) for p in thin], 4), 0.0065, iron, 6, 0)
            t.pipe(
                [(2.08, y - 0.006, 2.37), (2.08, 0.755, 2.28), (2.08, 0.718, 2.2)],
                0.0065,
                iron,
                6,
                0.02,
            )
            for p in ((2.08, y - 0.014, 2.345), (2.08, 0.722, 2.215)):
                t.turned(p, (p[0], p[1], 9), [(-0.014, 0.015), (0.014, 0.015)], iron, 6)
            tap(t, 2.06)


def tap(t: Train, x: float) -> None:
    """The small two-way tap low on the boiler's shoulder with its bent handle."""
    z, r = BOILER
    iron = SMOKY
    a = math.radians(61.0)
    way = Vector((0, math.sin(a), math.cos(a)))
    foot = Vector((x + 0.03, 0, z)) + way * r
    t.turned(foot, foot + way, [(0, 0.04), (0.01, 0.04), (0.014, 0.022), (0.06, 0.02)], iron, 14)
    middle = foot + way * 0.075
    body = [
        (-0.13, 0.016),
        (-0.12, 0.028),
        (-0.07, 0.03),
        (-0.066, 0.038),
        (-0.03, 0.038),
        (-0.026, 0.03),
        (0.05, 0.03),
        (0.054, 0.038),
        (0.09, 0.036),
        (0.1, 0.02),
        (0.12, 0.018),
    ]
    t.turned(middle, middle + Vector((1, 0, 0)), body, iron, 14)
    t.turned(
        middle + Vector((0.12, 0, 0)),
        middle + Vector((9, 0, 0)),
        [(0, 0.024), (0.03, 0.024)],
        VERMILION,
        12,
    )
    key = middle + way * 0.03 + Vector((-0.05, 0, 0))
    t.tube(middle + Vector((-0.05, 0, 0)), key, 0.013, iron, 8)
    grip = [
        key,
        key + Vector((-0.05, 0.0, 0.03)),
        key + Vector((-0.115, 0, 0.018)),
        key + Vector((-0.14, 0.004, -0.03)),
        key + Vector((-0.135, 0.01, -0.13)),
    ]
    t.bar(curved(grip, 3), 0.03, 0.008, iron, way)
    t.tube(key + Vector((-0.02, 0, -0.03)), key + Vector((-0.17, 0, -0.03)), 0.0085, BRASS, 8)


def smoke_line(out: float = 0.0) -> Outline:
    """The smokebox across, (y, z), from its foot on the left over the top to the right: a round drawn in below its middle to
    a narrow foot on the running plate."""
    z = BOILER[0]
    half = [
        (0.602 + out, DECK),
        (0.602 + out, 1.52),
        (0.606 + out, 1.6),
        (0.618 + out, 1.68),
        (0.641 + out, 1.76),
        (0.67 + out, 1.835),
        (0.697 + out, 1.905),
    ]
    top = arc(0.0, z, SMOKE_R + out, -14.0, 194.0, 44)
    return [*half, *top, *[(-y, h) for y, h in half[::-1]]]


def smokebox(t: Train) -> None:
    """The black smokebox, riveted round both its ends, with a rolled rim in front, and the wide dished door."""
    (back, front), z = SMOKEBOX, BOILER[0]
    line = smoke_line()
    cuts = [
        back,
        back + 0.045,
        *[back + 0.045 + (front - 0.07 - back) * k / 4 for k in range(1, 5)],
    ]
    middle = Vector((0, 1.95))
    for a, b in pairwise(cuts):
        for (y0, z0), (y1, z1) in pairwise(line):
            t.face(
                [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)],
                SMOKY,
                (0, (y0 + y1) / 2, (z0 + z1) / 2 - middle.y),
            )
    t.sheet("front", line, (back - 0.001, back + 0.004), SMOKY)
    t.sheet(
        "front",
        smoke_line(0.0),
        (front - 0.035, front - 0.004),
        SMOKY,
        [circle(0.0, 2.132, 0.6, 40)],
    )
    rim = [Vector((front - 0.014, y, h)) for y, h in smoke_line(0.008)]
    t.pipe(rim, 0.021, SMOKY.shaded(1.15), 8, 0)
    t.pipe(
        [Vector((front - 0.005, y, h)) for y, h in smoke_line(-0.034)],
        0.0085,
        SMOKY.shaded(1.15),
        6,
        0,
    )
    edge = [p for p in strung([Vector((0, y, h)) for y, h in line], 0.073)]
    for x in (back + 0.022, front - 0.062):
        for p in edge[1:-1]:
            out = (
                Vector((0, p.y, 0))
                if p.z < 1.7
                else Vector((0, p.y, p.z - z if p.z > 1.95 else -0.12))
            )
            heads(t, [Vector((x, p.y, p.z))], out, SMOKY.shaded(1.55), 0.0145)
    with t.both_sides():
        # The angle along its foot, bolted down.
        t.box((back, front - 0.01), (0.6, 0.655), (DECK, DECK + 0.012), SMOKY, 0.003)
        t.box((back, front - 0.01), (0.6, 0.613), (DECK, DECK + 0.055), SMOKY, 0.003)
        spots = spaced(
            (back + 0.07, 0.634, DECK + 0.012), (front - 0.08, 0.634, DECK + 0.012), 0.13
        )
        t.bolts(spots, (0, 0, 1), SMOKY.shaded(1.4), 0.014)
    t.box((front - 0.02, front + 0.05), (-0.6, 0.6), (DECK, DECK + 0.012), SMOKY, 0.003)
    t.bolts(
        spaced((front + 0.025, -0.55, DECK + 0.012), (front + 0.025, 0.55, DECK + 0.012), 0.157),
        (0, 0, 1),
        SMOKY.shaded(1.4),
        0.014,
    )
    with t.both_sides(), t.fine():
        plug = [(-0.02, 0.05), (0.008, 0.05), (0.012, 0.03), (0.03, 0.028), (0.03, 0)]
        t.turned((2.62, 0.735, z - 0.05), (2.62, 9, z - 0.05), plug, SMOKY, 16)
    door(t)
    lamp_iron(t, front + 0.02, 0.0, 2.872, 1, 0.15, SMOKY)
    with t.fine():
        t.box((front - 0.012, front + 0.018), (-0.04, 0.04), (2.858, 2.905), SMOKY, 0.003)
        for y in (-0.02, 0.02):
            nut(t, (front + 0.018, y, 2.878), (1, 0, 0), SMOKY.shaded(1.4), 0.012)


def door(t: Train) -> None:
    """The dished door on its two long hinges, the dogs that press it shut all round and the rail across it."""
    x, z = SMOKEBOX[1] - 0.004, 2.132
    iron = SMOKY.shaded(1.12)
    dish = [
        (0.0, 0.638),
        (0.012, 0.638),
        (0.022, 0.63),
        (0.026, 0.618),
        (0.026, 0.556),
        (0.019, 0.546),
        (0.019, 0.535),
        (0.034, 0.522),
        (0.056, 0.505),
        (0.08, 0.468),
        (0.101, 0.405),
        (0.118, 0.31),
        (0.129, 0.19),
        (0.134, 0.08),
        (0.135, 0.0),
    ]
    t.turned((x, 0, z), (9, 0, z), dish, iron, 60)
    with t.fine():
        t.turned(
            (x, 0, z),
            (9, 0, z),
            [(0.0195, 0.6365), (0.0265, 0.624)],
            SMOKY.shaded(1.9),
            60,
            caps=False,
        )
    for angle in (88, 150, 208, 250, 291, 332, 28):
        a = math.radians(angle)
        way = Vector((0, math.cos(a), math.sin(a)))
        at = Vector((x + 0.026, 0, z)) + way * 0.585
        with t.fine():
            lug = [at + way * 0.028, at - way * 0.06]
            t.bar(
                [p + Vector((0.026, 0, 0)) for p in lug], 0.042, 0.018, iron.shaded(1.15), (1, 0, 0)
            )
            t.tube(at, at + Vector((0.08, 0, 0)), 0.0105, GEAR.shaded(1.5), 8)
            t.turned(
                at + Vector((0.036, 0, 0)),
                at + Vector((9, 0, 0)),
                [(0, 0.021), (0.024, 0.021), (0.026, 0.017)],
                GEAR.shaded(1.35),
                6,
            )
            t.turned(
                at + Vector((0.062, 0, 0)),
                at + Vector((9, 0, 0)),
                [(0, 0.018), (0.016, 0.018)],
                GEAR.shaded(1.35),
                6,
            )
    for h in (2.392, 1.912):
        strap = [
            (0.69, -0.036),
            (0.6, -0.034),
            (0.0, -0.031),
            (-0.008, -0.022),
            (-0.008, 0.022),
            (0.0, 0.031),
            (0.52, 0.034),
            (0.6, 0.05),
            (0.69, 0.054),
        ]
        dy = [(y, h + v) for y, v in strap]
        # It follows the dish: a flat strap standing off it.
        t.sheet("front", dy, (x + 0.118, x + 0.152), iron, bevel=0.005)
        t.turned(
            (x + 0.118, 0.69, h - 0.05),
            (x + 0.118, 0.69, 9),
            [(0, 0.034), (0.108, 0.034)],
            iron,
            16,
        )
        t.box((x, x + 0.115), (0.655, 0.715), (h - 0.04, h + 0.05), iron, 0.004)
        with t.fine():
            t.bolts(
                [(x + 0.152, y, h) for y in (0.42, 0.29, 0.16, 0.03)],
                (1, 0, 0),
                iron.shaded(1.4),
                0.012,
            )
    t.tube((x + 0.118, 0.69, 1.82), (x + 0.118, 0.69, 2.475), 0.0165, iron.shaded(1.3), 12)
    t.turned(
        (x + 0.118, 0.69, 2.475),
        (x + 0.118, 0.69, 9),
        [(0, 0.024), (0.014, 0.024), (0.022, 0.012), (0.022, 0)],
        iron.shaded(1.3),
        12,
    )
    y0, y1, h = 0.555, -0.31, 2.51
    out = x + 0.19
    t.tube((out, y1, h), (out, y0, h), 0.0145, JET.shaded(1.6), 12)
    with t.fine():
        for y in (y1, y0):
            t.ball((out, y, h), 0.025, JET.shaded(1.6), 12)
        for y in (0.36, -0.12):
            t.ball((out, y, h), 0.026, JET.shaded(1.6), 12)
            t.tube((x + 0.05, y, h - 0.01), (out, y, h), 0.0125, JET.shaded(1.6), 10)


def chimney(t: Train) -> None:
    """The tall black chimney, a casting with a wide rolled lip."""
    z = BOILER[0]
    t.seated(
        CHIMNEY,
        (z, SMOKE_R),
        [
            (0.0, 0.33),
            (0.012, 0.302),
            (0.034, 0.27),
            (0.07, 0.242),
            (0.121, 0.222),
            (0.181, 0.208),
            (0.3, 0.203),
        ],
        SMOKY,
        0.106,
        48,
        caps=False,
    )
    foot = z + SMOKE_R + 0.3
    stack = [
        (foot, 0.203),
        (3.372, 0.202),
        (3.672, 0.204),
        (3.712, 0.219),
        (3.74, 0.252),
        (3.757, 0.279),
        (3.77, 0.29),
        (3.782, 0.293),
        (3.794, 0.29),
        (3.803, 0.279),
        (3.812, 0.252),
        (3.822, 0.222),
        (3.832, 0.21),
        (3.857, 0.208),
        (3.857, 0.166),
        (3.7, 0.16),
    ]
    t.turned((CHIMNEY, 0, 0), (CHIMNEY, 0, 1), stack, SMOKY, 48, caps=False)
    t.turned((CHIMNEY, 0, 3.72), (CHIMNEY, 0, 9), [(0, 0.162), (0.001, 0.162)], SOOT, 28)
    with t.fine():
        for x in (-0.24, 0.24):
            for y in (-0.16, 0.16):
                at = Vector((CHIMNEY + x, y, z + math.sqrt((SMOKE_R + 0.01) ** 2 - y * y)))
                nut(t, at, (0, y, SMOKE_R), SMOKY.shaded(1.3), 0.02)


def dome(t: Train) -> None:
    """The tall crimson dome that steam is taken from, with its safety valves in a cup on top, held down by two long levers
    to the brass balances behind it."""
    z, r = BOILER
    x = 0.5835
    t.seated(
        x,
        BOILER,
        [
            (0.0, 0.446),
            (0.012, 0.42),
            (0.036, 0.394),
            (0.072, 0.375),
            (0.116, 0.365),
            (0.206, 0.355),
            (0.366, 0.35),
        ],
        RED,
        0.1,
        64,
        caps=False,
    )
    base = z + r + 0.366
    bell = [
        (base, 0.35),
        (3.292, 0.341),
        (3.342, 0.329),
        (3.392, 0.311),
        (3.432, 0.29),
        (3.47, 0.262),
        (3.502, 0.229),
        (3.528, 0.192),
        (3.545, 0.158),
        (3.556, 0.136),
        (3.562, 0.138),
        (3.568, 0.165),
        (3.572, 0.178),
        (3.584, 0.181),
        (3.592, 0.176),
        (3.594, 0.12),
        (3.632, 0.116),
        (3.637, 0.108),
        (3.637, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), bell, RED, 64)
    # The line round its foot, gold on both sides of black.
    ring = []
    for k in range(72):
        a = math.tau * k / 72
        u, y = 0.4515 * math.cos(a), 0.4515 * math.sin(a)
        ring.append(Vector((x + u, y, z + math.sqrt((r + 0.003) ** 2 - y * y))))
    with t.fine():
        t.pipe(ring, 0.0085, JET, 6, 0, closed=True)
        for far in (0.463, 0.4405):
            path = []
            for k in range(72):
                a = math.tau * k / 72
                y = far * math.sin(a)
                lift = 0.003 if far > 0.45 else 0.0045
                path.append(
                    Vector((x + far * math.cos(a), y, z + math.sqrt((r + lift) ** 2 - y * y)))
                )
            t.pipe(path, 0.0045, GOLD, 5, 0, closed=True)
    with t.both_sides():
        y = 0.07
        # A valve under each lever, the lever itself and its balance.
        t.turned(
            (x, y, 3.637),
            (x, y, 9),
            [(0, 0.032), (0.012, 0.032), (0.016, 0.02), (0.04, 0.018), (0.05, 0.008), (0.056, 0)],
            BRASS,
            14,
        )
        t.box((x + 0.06, x + 0.12), (y - 0.026, y + 0.026), (3.636, 3.652), JET, 0.003)
        t.bar([(x + 0.09, y, 3.645), (x + 0.09, y, 3.705)], 0.05, 0.022, JET, (1, 0, 0))
        lever = [
            (x + 0.115, 3.672),
            (x + 0.11, 3.7),
            (x + 0.02, 3.716),
            (x - 0.1, 3.712),
            (x - 0.35, 3.684),
            (x - 0.565, 3.655),
        ]
        low = [(x - 0.565, 3.63), (x - 0.35, 3.65), (x - 0.1, 3.672), (x + 0.02, 3.68)]
        with t.fine():
            t.sheet("side", lever + low, (y - 0.009, y + 0.009), DULL.shaded(1.25), bevel=0.002)
            for u in (0.09, 0.0):
                t.tube((x + u, y - 0.032, 3.692), (x + u, y + 0.032, 3.692), 0.009, BRASS, 8)
        q = 0.0385
        case = [(2.862, 0.02), (2.868, 0.034), (2.895, 0.036), (2.9, 0.033), (3.0, 0.033)]
        t.turned((q, y, 0), (q, y, 1), case, BRONZE, 14, caps=False)
        tube = [
            (3.0, 0.037),
            (3.006, 0.041),
            (3.03, 0.041),
            (3.036, 0.0365),
            (3.352, 0.0365),
            (3.358, 0.041),
            (3.378, 0.041),
            (3.386, 0.03),
            (3.39, 0.013),
            (3.41, 0.012),
        ]
        t.turned((q, y, 0), (q, y, 1), tube, BRASS, 16, caps=False)
        t.turned((q, y, 2.866), (q, y, 9), [(0, 0.04), (0.026, 0.04)], BRASS, 14)
        t.tube((q, y, 3.4), (q, y, 3.79), 0.0105, BRIGHT, 8)
        t.turned(
            (q, y, 0),
            (q, y, 1),
            [(3.45, 0.014), (3.47, 0.022), (3.545, 0.019), (3.56, 0.012)],
            WOOD,
            10,
            caps=False,
        )
        t.turned(
            (q, y, 0),
            (q, y, 1),
            [(3.655, 0.022), (3.678, 0.024), (3.682, 0.018), (3.7, 0.02), (3.71, 0.016)],
            BRASS,
            12,
        )
        t.turned(
            (q, y, 0),
            (q, y, 1),
            [(3.71, 0.017), (3.8, 0.0165), (3.812, 0.012), (3.812, 0)],
            WOOD,
            10,
            caps=False,
        )
        with t.fine():
            t.box(
                (q - 0.03, q + 0.03),
                (y - 0.022, y + 0.022),
                (z + r - 0.006, 2.868),
                VERMILION,
                0.004,
            )
            for h in range(12):
                t.box(
                    (q - 0.0372, q - 0.036),
                    (y - 0.008, y + 0.008),
                    (3.06 + 0.022 * h, 3.0625 + 0.022 * h),
                    JET,
                )
            t.box((q - 0.022, q + 0.022), (y - 0.014, y + 0.014), (3.622, 3.655), GEAR, 0.003)


def trumpet(t: Train) -> None:
    """The tall brass cone over the lock-up safety valve on the firebox, and the whistle behind it with her brass cap."""
    x, (z, r) = -1.8166, BOILER
    t.seated(
        x,
        BOILER,
        [
            (0.0, 0.33),
            (0.01, 0.306),
            (0.028, 0.287),
            (0.06, 0.267),
            (0.166, 0.212),
            (0.296, 0.156),
            (0.406, 0.11),
        ],
        BRASS,
        0.062,
        56,
        caps=False,
    )
    top = [
        (3.232, 0.11),
        (3.256, 0.1),
        (3.274, 0.0965),
        (3.29, 0.104),
        (3.306, 0.128),
        (3.32, 0.148),
        (3.33, 0.153),
        (3.338, 0.15),
        (3.344, 0.13),
        (3.348, 0.101),
        (3.36, 0.097),
        (3.382, 0.092),
        (3.384, 0.072),
        (3.3, 0.066),
    ]
    t.turned((x, 0, 0), (x, 0, 1), top, BRASS, 48, caps=False)
    t.turned((x, 0, 3.31), (x, 0, 9), [(0, 0.068), (0.001, 0.068)], OLD_BRASS.shaded(0.5), 24)
    with t.fine():
        t.turned(
            (x, 0, 3.311),
            (x, 0, 9),
            [(0, 0.03), (0.03, 0.03), (0.034, 0.014), (0.055, 0.012), (0.055, 0)],
            OLD_BRASS,
            14,
        )
    at = -2.4915
    y = -0.03
    post = [
        (z + r - 0.01, 0.045),
        (z + r + 0.016, 0.045),
        (z + r + 0.02, 0.028),
        (2.93, 0.024),
        (2.936, 0.034),
        (2.97, 0.034),
        (2.976, 0.02),
        (3.0, 0.018),
    ]
    t.turned((at, y, 0), (at, y, 1), post, SMOKY, 16, caps=False)
    bell = [
        (3.0, 0.02),
        (3.004, 0.046),
        (3.04, 0.048),
        (3.045, 0.034),
        (3.062, 0.02),
        (3.066, 0.02),
    ]
    t.turned((at, y, 0), (at, y, 1), bell, OLD_BRASS.shaded(0.8), 20, caps=False)
    cap = [
        (3.074, 0.04),
        (3.074, 0.0465),
        (3.17, 0.0465),
        (3.192, 0.041),
        (3.206, 0.028),
        (3.212, 0.014),
        (3.222, 0.011),
        (3.236, 0.015),
        (3.25, 0.011),
        (3.29, 0.004),
        (3.31, 0.0),
    ]
    t.turned((at, y, 0), (at, y, 1), cap, BRASS, 24, caps=False)
    with t.fine():
        t.tube((at, y, 3.05), (at, y, 3.09), 0.009, OLD_BRASS, 8)
        t.box((at - 0.02, at + 0.02), (y - 0.02, y + 0.02), (2.93, 2.98), SMOKY)
        t.tube((at - 0.17, y, 2.95), (at, y, 2.95), 0.009, BRIGHT, 8)
        t.pipe(
            [(at, y - 0.02, 2.955), (at, y - 0.06, 2.955), (at, y - 0.065, 3.0)],
            0.007,
            SMOKY,
            6,
            0.02,
        )


# The cab


CUT = [
    (-3.4465, 3.132),
    (-3.3646, 3.126),
    (-3.2835, 3.107),
    (-3.2085, 3.061),
    (-3.1535, 2.993),
    (-3.1195, 2.909),
    (-3.1085, 2.823),
    (-3.1195, 2.722),
    (-3.1504, 2.619),
    (-3.2036, 2.515),
    (-3.2725, 2.423),
    (-3.3535, 2.344),
    (-3.4465, 2.283),
    (-3.5515, 2.241),
    (-3.6544, 2.22),
    (-3.9015, 2.218),
]
"""Where the cab's side is cut away, from the roof round to the low sheet behind."""


def smooth(line: Outline, n: int = 3) -> Outline:
    return [(p.x, p.y) for p in curved([Vector((u, v, 0)) for u, v in line], n)]


def offset(line: Outline, by: float) -> Outline:
    """A line moved to its left."""
    spots = [Vector(p) for p in line]
    out = []
    for i, p in enumerate(spots):
        way = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
        out.append((p.x - way.y * by, p.y + way.x * by))
    return out


def bow(y: float) -> float:
    """How high the roof lies across the cab."""
    high = CROWN - EAVE
    r = (0.95**2 + high**2) / (2 * high)
    return CROWN - r + math.sqrt(r * r - y * y)


def cab_side() -> Outline:
    x, (back, front) = DRIVERS[1], CAB
    seat = [(front - (front - back) * k / 20) for k in range(21)]
    saddle = [(u, crest(u, x, RIM[1])) for u in seat]
    return [(front, bow(CAB_Y) - 0.028), *saddle, *smooth(CUT)[::-1], (-3.4465, bow(CAB_Y) - 0.028)]


def cab_panel(inset: float = 0.0) -> Outline:
    """The crimson of the cab's side within its black edge."""
    x, (back, front) = DRIVERS[1], CAB
    ahead, behind = front - 0.032 - inset, back + 0.0135 + inset
    r = RIM[1] + 0.012 + inset
    seat = [ahead + (behind - ahead) * k / 24 for k in range(25)]
    saddle = [(u, crest(u, x, r)) for u in seat]
    top = 3.151 - inset
    edge = [p for p in offset(smooth(CUT), 0.062 + inset) if p[0] > behind and p[1] < top]
    first = next(i for i, p in enumerate(edge) if p[0] > -3.33)
    return [
        (ahead, top),
        *saddle,
        (behind, edge[-1][1]),
        *edge[first:][::-1],
        (edge[first][0] - 0.05, top),
    ]


ONE = [
    (-288, 182),
    (-232, 182),
    (-232, 23),
    (-228, 17),
    (-214, 13),
    (-214, 0),
    (-288, 0),
    (-288, 13),
    (-275, 17),
    (-271, 23),
    (-271, 162),
    (-278, 165),
    (-288, 167),
]
FIVE = [
    (-188, 103),
    (-188, 182),
    (-46, 182),
    (-47, 170),
    (-54, 158),
    (-67, 150),
    (-79, 149),
    (-177, 149),
]
FIVE_OUT = [
    (-177, 116),
    (-155, 126),
    (-130, 131),
    (-103, 129),
    (-76, 118),
    (-54, 97),
    (-44, 72),
    (-44, 47),
    (-54, 24),
    (-76, 9),
    (-103, 1),
    (-130, 3),
    (-155, 11),
    (-176, 29),
    (-187, 53),
    (-186, 73),
    (-178, 90),
    (-165, 99),
    (-150, 100),
    (-134, 93),
    (-125, 79),
    (-125, 64),
    (-133, 52),
    (-146, 46),
    (-160, 48),
    (-169, 55),
]
FIVE_IN = [
    (-169, 55),
    (-166, 42),
    (-154, 30),
    (-137, 24),
    (-118, 22),
    (-101, 28),
    (-88, 43),
    (-80, 64),
    (-82, 86),
    (-91, 105),
    (-107, 116),
    (-130, 118),
    (-154, 115),
    (-172, 109),
    (-188, 103),
]
EIGHT = [
    (63, 182),
    (93, 179),
    (118, 167),
    (132, 150),
    (133, 133),
    (124, 113),
    (109, 101),
    (98, 94),
    (113, 87),
    (128, 73),
    (136, 52),
    (133, 31),
    (120, 13),
    (97, 2),
    (64, -1),
    (31, 2),
    (7, 13),
    (-6, 31),
    (-9, 52),
    (-2, 72),
    (12, 86),
    (30, 93),
    (16, 100),
    (0, 113),
    (-10, 133),
    (-8, 150),
    (5, 167),
    (31, 179),
    (63, 182),
]
LETTER = [
    (211, 146),
    (237, 146),
    (241, 141),
    (279, 22),
    (283, 16),
    (289, 13),
    (289, 5),
    (286, 3),
    (249, 3),
    (246, 5),
    (246, 13),
    (250, 18),
    (247, 23),
    (237, 54),
    (197, 54),
    (186, 23),
    (188, 17),
    (190, 13),
    (190, 5),
    (187, 3),
    (167, 3),
    (163, 5),
    (163, 12),
    (168, 16),
    (173, 22),
    (209, 139),
]
SCREWS = [
    (-253, 170),
    (-252, 15),
    (-169, 170),
    (-72, 170),
    (-151, 72),
    (-65, 71),
    (14, 138),
    (111, 138),
    (14, 51),
    (114, 52),
    (231, 132),
    (177, 12),
    (268, 11),
]
"""Her number's brass figures, in millimetres from the number's middle and its foot, traced off a photograph."""


def number(t: Train, s: int, at: float) -> None:
    """158A in brass figures cut out of plate, screwed to the cab's side."""
    middle, foot = -3.2105, 1.975
    place = lambda points: [(middle - s * u / 1000, foot + v / 1000) for u, v in points]
    eight = [circle(u, v, 32.7, 24) for u, v in ((64.5, 132), (64, 53))]
    eight[1] = [(u, 53 + (v - 53) * 1.04) for u, v in eight[1]]
    plates = [
        (ONE, []),
        (FIVE + smooth(FIVE_OUT, 2) + smooth(FIVE_IN, 2)[1:-1], []),
        (smooth(EIGHT, 2)[:-1], eight),
        (LETTER, [[(222, 126), (233, 66), (201, 66)]]),
    ]
    face = at + s * 0.007
    with t.faint(RED, 0.12, 0.003):
        for outline, holes in plates:
            t.sheet(
                "side",
                place(outline),
                tuple(sorted((at, face))),
                BRASS,
                [place(hole) for hole in holes],
                bevel=0.0012,
            )
    with t.fine():
        for u, v in place(SCREWS):
            t.turned(
                (u, face - s * 0.002, v),
                (u, face + s, v),
                [(0, 0.0042), (0.0024, 0.0042), (0.0024, 0)],
                BRASS.shaded(0.62),
                8,
                caps=False,
            )


def cab(t: Train) -> None:
    """The short cab: its sides cut away in a round with a polished edge, its front with a round window on either side of the
    firebox and the arched roof."""
    line = cab_side()
    with t.both_sides():
        t.sheet("side", line, (CAB_Y - 0.007, CAB_Y), RED, edge=JET)
        t.sheet("side", line, (CAB_Y - 0.014, CAB_Y - 0.007), BUFF, edge=JET)
        t.sheet("side", line, (CAB_Y, CAB_Y + 0.0012), JET, [cab_panel()])
        rim = [Vector((u, CAB_Y - 0.006, v)) for u, v in smooth(CUT)]
        with t.faint(JET, 0.75, 0.0):
            t.bar(rim, 0.013, 0.032, RODS.shaded(1.12), (0, 1, 0))
        # The seam across it with its two rows of rivets.
        with t.fine():
            t.box(
                (-3.37, CAB[1] - 0.034), (CAB_Y, CAB_Y + 0.0009), (2.233, 2.2355), RED.shaded(0.55)
            )
        rows = [
            (-2.73, 2.191),
            *((-2.73 - 0.0435 * k, 2.192 if k % 2 else 2.214) for k in range(16)),
        ]
        heads(t, [(u, CAB_Y, v) for u, v in rows], (0, 1, 0), RED.shaded(1.12), 0.0108)
        # Up its front corner runs the angle that holds side and front together.
        heads(
            t,
            spaced(
                (CAB[1] - 0.014, CAB_Y + 0.001, 1.965), (CAB[1] - 0.014, CAB_Y + 0.001, 3.1), 0.083
            ),
            (0, 1, 0),
            JET.shaded(1.7),
            0.0105,
        )
        # A pillar to hold on by at the doorway.
        x, y = -3.9825, 1.05
        t.tube((x, y, DECK), (x, y, 2.2), 0.0145, GEAR.shaded(1.25), 12)
        with t.fine():
            t.turned(
                (x, y, DECK),
                (x, y, 9),
                [(0, 0.042), (0.012, 0.042), (0.016, 0.024), (0.05, 0.02)],
                GEAR,
                14,
            )
            t.turned(
                (x, y, 2.18),
                (x, y, 9),
                [
                    (0, 0.022),
                    (0.03, 0.024),
                    (0.04, 0.018),
                    (0.055, 0.02),
                    (0.066, 0.012),
                    (0.07, 0),
                ],
                GEAR.shaded(1.25),
                12,
            )
            t.bar(
                [
                    (x - 0.07, y + 0.01, 2.196),
                    (x + 0.02, y, 2.205),
                    (x + 0.085, CAB_Y + 0.05, 2.21),
                    (x + 0.1, CAB_Y - 0.004, 2.21),
                ],
                0.03,
                0.012,
                GEAR.shaded(1.25),
            )
    for s in (-1, 1):
        at = s * CAB_Y
        lined(
            t,
            "left" if s > 0 else "right",
            at,
            cab_panel,
            [(0.0, 0.013, GOLD), (0.013, 0.062, RED)],
            RED,
            0.0024,
            share=1.4,
        )
        number(t, s, at)
    cab_front(t)
    roof(t)


EYES = (0.52, 2.943, 0.18)


def front_line(inset: float = 0.0) -> Outline:
    """The crimson of the cab's front within its black edge, (y, z), from the foot on the left up round over the boiler."""
    z, r = BOILER
    r += 0.066 + inset
    low, wide, top = 1.985 + inset, CAB_Y - 0.0235 - inset, 0.078 + inset
    inside = [(r, low), *arc(0.0, z, r, 0.0, 180.0, 40), (-r, low)]
    high = [(-wide + 2 * wide * k / 24) for k in range(25)]
    return [*inside, (-wide, low), *[(y, bow(y) - top) for y in high], (wide, low)]


def cab_front(t: Train) -> None:
    x, thick = CAB[1], 0.012
    z, r = BOILER
    seat = [(r + 0.003, 1.93), *arc(0.0, z, r + 0.003, 0.0, 180.0, 44), (-r - 0.003, 1.93)]
    ys = [(-CAB_Y + 2 * CAB_Y * k / 24) for k in range(25)]
    line = [*seat, (-CAB_Y, 1.93), *[(y, bow(y) - 0.02) for y in ys], (CAB_Y, 1.93)]
    eyes = [circle(s * EYES[0], EYES[1], EYES[2], 36) for s in (-1, 1)]
    t.sheet("front", line, (x - thick / 2, x), RED, eyes)
    t.sheet("front", line, (x - thick, x - thick / 2), BUFF, eyes)
    t.sheet("front", line, (x, x + 0.0012), JET, [front_line()])
    with t.faint(RED, 0.27, 0.0012):
        t.sheet("front", front_line(), (x, x + 0.0024), GOLD, [front_line(0.013)])
    ring = []
    for a in range(0, 181, 5):
        b = math.radians(a)
        ring.append(Vector((x + 0.008, (r + 0.012) * math.cos(b), z + (r + 0.012) * math.sin(b))))
    t.pipe(
        [Vector((x + 0.008, r + 0.012, 1.95)), *ring, Vector((x + 0.008, -r - 0.012, 1.95))],
        0.012,
        JET,
        8,
        0,
    )
    for s in (-1, 1):
        y, h, big = s * EYES[0], EYES[1], EYES[2]
        t.turned((x - 0.008, y, h), (9, y, h), [(0, big + 0.004), (0.004, big + 0.004)], PANE, 32)
        for way, paint in ((1, BRONZE), (-1, GEAR)):
            face = x if way > 0 else x - thick
            shape = [
                (0.0, big + 0.02),
                (0.008, big + 0.018),
                (0.011, big + 0.008),
                (0.009, big - 0.002),
                (0.0, big - 0.004),
            ]
            t.turned((face, y, h), (face + way, y, h), shape, paint, 36, caps=False)
            with t.fine():
                t.bolts(
                    around((face + way * 0.0095, y, h), (way, 0, 0), big + 0.0095, 8, 0.39),
                    (way, 0, 0),
                    paint.shaded(1.3),
                    0.0065,
                )
        with t.fine():
            face = x - thick
            t.box(
                (face - 0.022, face),
                (
                    min(y + s * (big + 0.012), y + s * (big + 0.05)),
                    max(y + s * (big + 0.012), y + s * (big + 0.05)),
                ),
                (h - 0.07, h + 0.07),
                BRONZE,
                0.004,
            )


def roof(t: Train) -> None:
    (a, b), half = ROOF_X, 0.95
    ys = [(-half + 2 * half * k / 26) for k in range(27)]
    for y0, y1 in pairwise(ys):
        for lift, paint, out in ((0.0, ROOF, 1), (-0.022, CEILING, -1)):
            ring = [
                (a, y0, bow(y0) + lift),
                (b, y0, bow(y0) + lift),
                (b, y1, bow(y1) + lift),
                (a, y1, bow(y1) + lift),
            ]
            t.face(ring, paint, (0, 0, out))
        for x, way in ((a, -1), (b, 1)):
            ring = [
                (x, y0, bow(y0) - 0.022),
                (x, y1, bow(y1) - 0.022),
                (x, y1, bow(y1)),
                (x, y0, bow(y0)),
            ]
            t.face(ring, JET, (way, 0, 0))
    with t.both_sides():
        t.box((a, b), (half - 0.004, half + 0.006), (EAVE - 0.03, EAVE + 0.004), JET, 0.003)
        # The irons it rests on, along the sides, over the front and round the open back.
        t.box(
            (-3.4465, CAB[1]),
            (CAB_Y - 0.05, CAB_Y - 0.013),
            (bow(CAB_Y) - 0.066, bow(CAB_Y) - 0.02),
            JET,
            0.004,
        )
        with t.fine():
            for x in (a + 0.05, a + 0.42):
                hook = [
                    (x, half - 0.03, EAVE + 0.012),
                    (x, half - 0.02, EAVE + 0.05),
                    (x + 0.03, half - 0.03, EAVE + 0.055),
                ]
                t.pipe(curved([Vector(p) for p in hook], 3), 0.007, JET, 6, 0)
    for x, deep in ((CAB[1] - 0.03, 0.05), (a + 0.022, 0.044)):
        run = [Vector((x, y, bow(y) - 0.022 - deep / 2)) for y in ys[1:-1]]
        t.bar(run, 0.03, deep, JET, (0, 0, 1))
    with t.fine():
        bead = [Vector((a + 0.002, y, bow(y) - 0.068)) for y in ys[2:-2]]
        t.pipe(bead, 0.0075, BRIGHT, 6, 0)


BACK = -2.7315
"""The back of the boiler, a little way into the cab."""
FLOOR = 1.342


def backhead(t: Train) -> None:
    """The back of the firebox: its door, two gauge glasses, the regulator with its long handle, and the valves that work her
    whistle, blower and injectors."""
    z, r = BOILER
    plate = [
        (-r + 0.01, FLOOR - 0.02),
        (r - 0.01, FLOOR - 0.02),
        *arc(0.0, z, r - 0.004, 0.0, 180.0, 34),
    ]
    t.sheet("front", plate, (BACK, BACK + 0.02), GEAR, bevel=0.006)
    clad(t, (BACK + 0.004, FIREBOX[0]), 0.0, GEAR)
    x = BACK
    rim = [
        (r - 0.045, FLOOR + 0.08),
        *arc(0.0, z, r - 0.045, 0.0, 180.0, 24),
        (-r + 0.045, FLOOR + 0.08),
    ]
    heads(t, strung([(x, *p) for p in rim], 0.078), (-1, 0, 0), GEAR.shaded(1.3), 0.0125)
    stays = [(y, h) for h in (1.52, 1.68, 1.9, 2.02) for y in (-0.5, -0.36, 0.36, 0.5)]
    heads(t, [(x, *p) for p in stays], (-1, 0, 0), GEAR.shaded(1.2), 0.01)
    # The fire behind its half open door.
    mid = 1.732
    hole = [(0.18 * math.cos(a), mid + 0.145 * math.sin(a)) for a in turns(28)]
    t.sheet("front", hole, (x - 0.0015, x), FIRE)
    with t.fine():
        blaze = ((214, 86, 30), (232, 112, 36), (246, 146, 50), (255, 184, 80), (255, 216, 128))
        for k, colour in enumerate(blaze):
            size = 1.0 - 0.19 * k
            ring = [(size * y, mid - 0.012 * k + size * (h - mid)) for y, h in hole]
            t.face([(x - 0.0025 - 0.0012 * k, *p) for p in ring], Paint(colour), (-1, 0, 0))
        lip = [(x - 0.002, 1.12 * y, mid + 1.14 * (h - mid)) for y, h in hole]
        t.pipe(lip, 0.018, GEAR.shaded(1.5), 8, 0, closed=True)
    with t.moved(x - 0.022, 0.235, mid, -128.0):
        oval = [(math.cos(a), math.sin(a)) for a in turns(24)]
        t.sheet(
            "front",
            [(-0.21 + 0.185 * u, 0.16 * v) for u, v in oval],
            (-0.03, -0.012),
            DULL,
            bevel=0.004,
        )
        with t.fine():
            t.sheet(
                "front",
                [(-0.21 + 0.14 * u, 0.12 * v) for u, v in oval],
                (0.002, 0.008),
                Paint((112, 84, 70), "iron"),
            )
            for h in (-0.07, 0.07):
                t.box((-0.036, -0.028), (-0.35, 0.012), (h - 0.014, h + 0.014), GEAR, 0.002)
            t.tube((-0.017, 0, -0.12), (-0.017, 0, 0.12), 0.013, GEAR, 10)
            grip = [
                (-0.03, -0.36, 0.035),
                (-0.075, -0.37, 0.035),
                (-0.075, -0.37, -0.045),
                (-0.03, -0.36, -0.045),
            ]
            t.pipe(grip, 0.0075, BRIGHT, 6, 0.015)
    # A shelf over the door for the oil cans.
    t.box((x - 0.15, x), (-0.27, 0.27), (1.935, 1.949), GEAR, 0.003)
    with t.fine():
        oil_can(t, (x - 0.08, -0.12, 1.949), 1.0, BRASS)
        oil_can(t, (x - 0.08, 0.1, 1.949), 0.85, COPPER, 40.0)
    for y in (-0.31, 0.31):
        glass(t, (x, y, 2.1), 1 if y > 0 else -1, 0.3, -1.0, FLOOR)
    regulator(t)
    with t.fine():
        for y, h, wheel in (
            (-0.2, 2.6, 0.055),
            (0.13, 2.64, 0.05),
            (0.47, 2.3, 0.062),
            (-0.47, 2.3, 0.062),
        ):
            out = valve(t, (x, y, h), (-1, 0, 0), wheel, 1.0, OLD_BRASS, GEAR)
            if h < 2.4:
                s = 1 if y > 0 else -1
                line = [
                    out - Vector((0, 0, 0.03)),
                    out + Vector((0, s * 0.02, -0.25)),
                    Vector((x - 0.05, s * 0.6, 1.85)),
                    Vector((x - 0.05, s * 0.62, FLOOR)),
                ]
                t.pipe(line, 0.0165, COPPER, 10, 0.07)
        for k, h in enumerate((2.0, 2.09, 2.18)):
            cock(t, (x, 0.0 + 0.055 * (k - 1), h + 0.05), (-1, 0, 0), 0.62)
        steam = [
            (x - 0.075, 0.13, 2.61),
            (x - 0.08, 0.17, 2.54),
            (x - 0.08, 0.3, 2.47),
            (x - 0.07, 0.56, 2.46),
            (x - 0.06, 0.845, 2.46),
        ]
        t.pipe(curved([Vector(p) for p in steam], 4), 0.026, SMOKY, 12, 0)
        joint(t, (x - 0.072, 0.5, 2.462), (x - 0.07, 9, 2.462), 0.06, SMOKY, 6, 0.036, 20)
        feed = [
            (x - 0.09, 0.13, 2.68),
            (x - 0.1, 0.24, 2.78),
            (x - 0.06, 0.5, 2.79),
            (-2.78, 0.79, 2.76),
            (-2.835, 0.812, 2.735),
        ]
        t.pipe(curved([Vector(p) for p in feed], 5), 0.0075, COPPER, 8, 0)
    # The two gauges stand high on the cab's front.
    wall = CAB[1] - 0.012
    for y, hand in ((0.088, 42.0), (-0.088, -58.0)):
        dial(t, (wall, y, 3.2), (-1, 0, 0), 0.08, GEAR.shaded(1.2), hand)
        with t.fine():
            tail = [
                (wall - 0.03, y, 3.12),
                (wall - 0.035, y * 1.1, 3.04),
                (wall - 0.03, y * 0.3, 2.97),
                (wall - 0.03, y * 0.4, 2.83),
            ]
            t.pipe(curved([Vector(p) for p in tail], 5), 0.0065, COPPER, 7, 0)


def regulator(t: Train) -> None:
    x, z = BACK, 2.575
    gland = [
        (0.0, 0.085),
        (0.014, 0.085),
        (0.018, 0.058),
        (0.045, 0.054),
        (0.048, 0.066),
        (0.066, 0.066),
        (0.07, 0.03),
        (0.1, 0.028),
    ]
    t.turned((x, 0, z), (-9, 0, z), gland, OLD_BRASS, 22)
    hub = Vector((x - 0.1, 0, z))
    t.turned(
        hub, hub - Vector((1, 0, 0)), [(-0.015, 0.045), (0.022, 0.045), (0.028, 0.03)], BRIGHT, 18
    )
    tip = hub + Vector((-0.012, -0.29, 0.375))
    with t.fine():
        t.bolts(
            [(x - 0.014, y, z + v) for y, v in ((0.068, 0), (-0.068, 0), (0, 0.068), (0, -0.068))],
            (-1, 0, 0),
            OLD_BRASS,
            0.011,
        )
        t.bar([hub, hub.lerp(tip, 0.5), tip], 0.016, 0.042, RODS.shaded(1.1), (1, 0, 0))
        t.turned(
            tip + Vector((0.02, 0, 0)),
            tip + Vector((-9, 0, 0)),
            [
                (0, 0.018),
                (0.036, 0.018),
                (0.04, 0.012),
                (0.05, 0.0155),
                (0.13, 0.017),
                (0.16, 0.014),
                (0.165, 0),
            ],
            GEAR,
            12,
        )


def driver_gear(t: Train) -> None:
    """The boarded floor, the reversing lever in its sector on the left, the lubricator and the hooks on the wall there."""
    lead = CAB[1] - 0.06
    t.boards(
        "top",
        (PLATE_ENDS[0] + 0.02, lead),
        (-0.69, 0.69),
        (DECK, FLOOR),
        11,
        FLOORING,
        upright=True,
        seed=5,
    )
    with t.both_sides():
        t.box((PLATE_ENDS[0] + 0.02, CAB[0]), (0.69, 0.98), (DECK, FLOOR), GEAR, 0.004)
        # The tops of the splashers inside the cab, boarded over for a seat.
        t.boards(
            "top",
            (-3.3, -2.72),
            (0.69, 0.86),
            (DRIVER_R + RIM[1] + 0.012, DRIVER_R + RIM[1] + 0.036),
            2,
            FLOORING.shaded(1.1),
            seed=8,
        )
    y, x = 0.6, -3.0
    foot = Vector((x, y, FLOOR - 0.1))
    top = Vector((-2.82, y, 2.79))
    way = (top - foot).normalized()
    t.bar([foot, top - way * 0.3], 0.02, 0.055, RODS.shaded(0.95), (0, 1, 0))
    grip = [
        (0, 0.0),
        (0, 0.014),
        (0.02, 0.018),
        (0.12, 0.0215),
        (0.27, 0.0215),
        (0.3, 0.017),
        (0.31, 0.0),
    ]
    t.turned(top - way * 0.31, top, grip, WOOD, 12, caps=False)
    r = 0.95
    for d in (-0.032, 0.032):
        t.sheet(
            "side",
            round_bar((x, FLOOR - 0.1), r, 0.06, 66, 108, 9),
            (y + d - 0.007, y + d + 0.007),
            GEAR,
            bevel=0.002,
        )
    with t.fine():
        for a in range(68, 107, 3):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            px, pz = x + (r + 0.031) * c, FLOOR - 0.1 + (r + 0.031) * s
            t.box((px - 0.004, px + 0.004), (y - 0.04, y + 0.04), (pz - 0.004, pz + 0.004), BRIGHT)
        for a in (67, 107):
            px, pz = x + r * math.cos(math.radians(a)), FLOOR - 0.1 + r * math.sin(math.radians(a))
            t.tube((px, y - 0.045, pz), (px, y + 0.045, pz), 0.012, GEAR, 8)
            t.box((px - 0.02, px + 0.02), (y - 0.035, y + 0.035), (FLOOR, pz - 0.01), GEAR, 0.003)
        latch = top - way * 0.22 + Vector((-0.07, 0, 0))
        t.bar(
            [top - way * 0.36, latch, top - way * 0.06 + Vector((-0.05, 0, 0))],
            0.009,
            0.014,
            BRIGHT,
            (0, 1, 0),
        )
        t.tube(
            foot + way * 0.94 + Vector((-0.036, 0, 0)),
            top - way * 0.34 + Vector((-0.036, 0, 0)),
            0.0065,
            BRIGHT,
            8,
        )
    lubricator(t, (-2.84, 0.725, 2.58), 1.0, OLD_BRASS.shaded(0.85))
    with t.fine():
        for s in (-1, 1):
            with side(t, s):
                wall = CAB_Y - 0.014
                t.box((-3.02, -2.9), (wall - 0.012, wall), (3.03, 3.055), GEAR, 0.003)
                hook = [
                    (-2.96, wall - 0.012, 3.04),
                    (-2.96, wall - 0.012, 2.95),
                    (-2.965, wall - 0.03, 2.925),
                    (-2.99, wall - 0.075, 2.935),
                    (-3.0, wall - 0.09, 2.965),
                ]
                t.bar(curved([Vector(p) for p in hook], 3), 0.024, 0.008, GEAR, (0, 1, 0.3))
        shovel(t, (-3.55, -0.56, FLOOR + 0.02), 0.0, 80.0)


# Her ends


def buffer(t: Train, x: float, y: float, z: float, way: int) -> None:
    """A sprung buffer: a tapered vermilion socket on two square plates bolted to the beam, black and gold round its mouth, and
    a flat steel head on a long shank."""
    lift = [(0.035, 0.2, 0.165, 0.028), (0.075, 0.172, 0.142, 0.022)]
    at = 0.0
    for far, wide, high, corner in lift:
        plate = shifted(
            rounded([(-wide, -high), (wide, -high), (wide, high), (-wide, high)], corner, 4), y, z
        )
        t.sheet(
            "front", plate, tuple(sorted((x + way * at, x + way * far))), VERMILION, bevel=0.005
        )
        at = far
    for a in (-0.128, 0.128):
        for b in (-0.1, 0.1):
            nut(t, (x + way * at, y + a, z + b), (way, 0, 0), VERMILION.shaded(0.86), 0.022)
    foot, out = (x, y, z), (x + way, y, z)
    case = [(0.075, 0.136), (0.082, 0.128), (0.1, 0.121), (0.18, 0.117), (0.294, 0.112)]
    t.turned(foot, out, case, VERMILION, 32, caps=False)
    t.turned(
        foot,
        out,
        [
            (0.294, 0.112),
            (0.296, 0.118),
            (0.31, 0.118),
            (0.318, 0.112),
            (0.35, 0.11),
            (0.352, 0.07),
        ],
        JET,
        32,
        caps=False,
    )
    with t.fine():
        t.turned(foot, out, [(0.292, 0.1195), (0.304, 0.1195)], GOLD, 32, caps=False)
    t.turned(foot, out, [(0.34, 0.096), (0.47, 0.096)], JET, 24, caps=False)
    head = [
        (0.46, 0.1),
        (0.474, 0.124),
        (0.48, 0.16),
        (0.488, 0.1665),
        (0.5, 0.1665),
        (0.507, 0.16),
        (0.514, 0.09),
        (0.516, 0.0),
    ]
    t.turned(foot, out, head, HEADS, 40)


def beam_face(t: Train, x: float, half: float, z: tuple[float, float], way: int) -> None:
    """The gold line round a beam's face and its bolts."""
    name = "front" if way > 0 else "back"
    ring = panel((-half + 0.004, half - 0.004), (z[0] + 0.004, z[1] - 0.004), 0.008, 2)
    lined(t, name, x, ring, [(0.0, 0.0035, INK), (0.0035, 0.0165, GOLD)], VERMILION, 0.0018)


def shaded_letter(
    t: Train,
    word: str,
    name: str,
    at: float,
    spot: tuple[float, float],
    size: tuple[float, float],
    ground: Paint,
    block: Paint,
    dusk: Paint,
    fall: tuple[float, float],
    cast: tuple[float, float],
    curves: int = 3,
) -> None:
    """One of the company's letters as they are painted: gold, standing on a blue block that falls to the reader's left,
    with a dark shadow to the right behind that."""
    u, z = spot
    left = 1 if name == "left" else -1
    out = 1 if name in ("left", "front") else -1
    wide, high = size
    with t.faint(ground, 0.15, 0.001):
        for d in (0.35, 0.7, 1.0):
            t.lettering(
                word,
                name,
                at,
                (u - left * cast[0] * d, z - cast[1] * d),
                high,
                dusk,
                "clarendon",
                wide,
                depth=0.0008,
                bold=0.02,
                curves=curves,
            )
        for k, d in enumerate((1.0, 0.66, 0.33)):
            spread = (u + left * fall[0] * d, z - fall[1] * d)
            t.lettering(
                word,
                name,
                at + out * 0.0008 * (k + 1),
                spread,
                high,
                block,
                "clarendon",
                wide,
                depth=0.0008,
                bold=0.02,
                curves=curves,
            )
        t.lettering(
            word,
            name,
            at + out * 0.0034,
            (u, z),
            high,
            GOLD,
            "clarendon",
            wide,
            depth=0.001,
            bold=0.02,
            curves=curves,
        )


def front_beam(t: Train) -> None:
    """The vermilion beam in front, lined in gold and lettered M R, with crimson ends, the buffers, the screw coupling and the
    hose of the vacuum brake."""
    x, half, (z0, z1) = BEAM, 1.183, (0.847, 1.287)
    t.box((3.362, x), (-half, half), (z0, z1), VERMILION, 0.004)
    beam_face(t, x, half, (z0, z1), 1)
    for s in (-1, 1):
        t.box(
            (3.35, PLATE_ENDS[1]),
            tuple(sorted((s * (PLATE - 0.004), s * (half + 0.008)))),
            (DECK - 0.024, DECK),
            TOPS,
            edge=Paint((112, 109, 106), "iron"),
        )
    t.box((3.356, 3.363), (-half + 0.003, half - 0.003), (z0 + 0.003, z1 - 0.003), RED)
    with t.both_sides():
        t.rivets([(3.356, 1.09, h) for h in (0.88, 1.06, 1.23)], (-1, 0, 0), RED.shaded(1.1), 0.019)
        t.box(
            (3.352, x - 0.004), (half - 0.02, half + 0.0035), (z0 + 0.003, z1 - 0.003), JET, 0.002
        )
        t.box((3.376, x - 0.034), (half, half + 0.005), (z0 + 0.012, z1 - 0.014), RED)
        with t.faint(RED, 0.27, 0.0012):
            t.lining(
                "left",
                half + 0.005,
                rect(3.3825, x - 0.0405, z0 + 0.0185, z1 - 0.0205),
                0.013,
                GOLD,
            )
        buffer(t, x, 0.87, 1.052, 1)
        spots = [(y, h) for y in (0.36, 0.575, 1.1) for h in (0.89, 1.235)] + [
            (0.575, 1.06),
            (1.1, 1.06),
        ]
        t.rivets([(x, y, h) for y, h in spots], (1, 0, 0), VERMILION.shaded(0.93), 0.021)
        lamp_iron(t, x + 0.004, 0.87, DECK, 1, 0.22, SMOKY)
    for word, y in (("M", -0.236), ("R", 0.222)):
        wide = 0.152 if word == "M" else 0.15
        shaded_letter(
            t,
            word,
            "front",
            x,
            (y, 1.066),
            (wide, 0.18),
            VERMILION,
            NAVY,
            JET,
            (0.0145, 0.026),
            (0.033, 0.042),
        )
    plate = [(-0.15, 0.94), (0.15, 0.94), (0.15, 1.12), (-0.15, 1.12)]
    t.sheet("front", rounded(plate, 0.03, 3), (x, x + 0.014), VERMILION.shaded(0.96), bevel=0.004)
    t.bolts(
        [(x + 0.014, a, b) for a in (-0.115, 0.115) for b in (0.975, 1.085)],
        (1, 0, 0),
        VERMILION.shaded(0.85),
        0.015,
    )
    screw_coupling(t, x + 0.012, 1.036, 1, GEAR, BRIGHT.shaded(0.8))
    # The vacuum pipe stands against the beam, vermilion as far as that goes, and its hose is hung up on it.
    y, out = -0.41, x + 0.075
    neck = standpipe(t, (out, y, 1.27), 1.83, (out, y + 0.2, 0), 0.034, SMOKY, (0, 0.32, -1))
    t.tube((out, y, 0.8), (out, y, 1.27), 0.036, VERMILION, 16)
    for h in (0.9, 1.2):
        t.box((x, out), (y - 0.055, y + 0.055), (h - 0.018, h + 0.018), VERMILION, 0.003)
        t.turned((out, y, h - 0.024), (out, y, 9), [(0, 0.05), (0.048, 0.05)], VERMILION, 16)
    under = [
        (out, y, 0.801),
        (out, y, 0.77),
        (out, y, 0.73),
        (out - 0.02, y - 0.005, 0.66),
        (x - 0.12, y - 0.04, 0.6),
        (x - 0.5, y - 0.1, 0.64),
        (x - 1.1, y - 0.08, 0.72),
    ]
    t.pipe(curved([Vector(p) for p in under], 4), 0.034, SMOKY, 14, 0)
    line = [
        neck,
        (out, y + 0.31, 1.67),
        (out + 0.01, y + 0.4, 1.54),
        (out + 0.015, y + 0.42, 1.4),
        (out + 0.01, y + 0.35, 1.26),
        (out, y + 0.25, 1.19),
        (out, y + 0.13, 1.17),
    ]
    hose(t, curved([Vector(p) for p in line], 5), 0.037)
    t.turned(
        (out, y + 0.15, 1.17),
        (out, -9, 1.17),
        [(0, 0.045), (0.02, 0.05), (0.06, 0.05), (0.066, 0.03), (0.12, 0.028)],
        VERMILION,
        18,
    )


def rear_beam(t: Train) -> None:
    """The drag beam under the cab, with the bar that draws the tender."""
    x0, x1 = -4.0465 + 0.0, -3.965
    t.box((x0 + 0.012, x1), (-0.985, 0.985), (0.862, 1.288), GEAR, 0.006)
    t.box((x0 - 0.0, x0 + 0.02), (-0.16, 0.16), (0.96, 1.16), GEAR.shaded(1.2), 0.004)
    with t.fine():
        t.box((x0 - 0.004, x0 + 0.004), (-0.1, 0.1), (1.02, 1.1), SOOT)
        for y in (-0.13, 0.13):
            for h in (0.99, 1.13):
                nut(t, (x0, y, h), (-1, 0, 0), GEAR, 0.018)
        with t.both_sides():
            t.bolts(
                [(x0 + 0.012, y, h) for y in (0.4, 0.62, 0.86) for h in (0.92, 1.23)],
                (-1, 0, 0),
                GEAR.shaded(1.2),
                0.018,
            )


def engine() -> Train:
    t = Train()
    wheels(t)
    frames(t)
    cranks(t)
    motion(t)
    brakes(t)
    running_plate(t)
    splashers(t)
    springs(t)
    steps(t)
    boiler(t)
    smokebox(t)
    chimney(t)
    dome(t)
    trumpet(t)
    cab(t)
    backhead(t)
    driver_gear(t)
    front_beam(t)
    rear_beam(t)
    t.grime(0.25, 1.0, soot=0.12, chimney=CHIMNEY)
    t.drop_hidden(20.0)
    return t


# The tender. Everything here is measured from its own middle


AXLES = (2.214, 0.2326, -1.757)
WHEEL_R = 0.603
T_DECK = 1.3
T_PLATE = (-3.141, 3.579)
T_FRAME = (-3.011, 3.379)
T_BEAM = -3.131
T_FOOT = [
    (3.379, 0.872),
    (3.329, 0.777),
    (3.284, 0.722),
    (3.259, 0.662),
    (3.246, 0.592),
    (3.238, 0.417),
    (-2.106, 0.407),
    (-2.126, 0.502),
    (-2.174, 0.6),
    (-2.236, 0.692),
    (-2.311, 0.76),
    (-2.439, 0.818),
    (-2.581, 0.839),
    (-3.011, 0.839),
]
"""The lower edge of the tender's frames, from the front back."""
T_HOLES = [(0.594, 1.839), (-1.391, -0.151)]
T_HOLE_Z = (0.502, 0.962)
TANK = (-2.401, 3.199)
TANK_Y = 0.88
SOLE = 1.372
BRIM = 2.532
SEAMS = (1.247, -0.665)
LEG = 0.42
"""How far in the tank's two legs reach beside the way the coal is shovelled out by."""
EDGING = Paint((104, 58, 42))
"""What the tank's black edge with the gold line inside it comes to from afar."""
WELL = 1.7
"""Where that way ends behind."""
CORNER = 0.07


def tender_wheels(t: Train) -> None:
    def dress() -> None:
        with t.faint(RED, 0.45):
            t.turned((0, 0, 0), (0, 1, 0), [(0.1168, 0.537), (0.1168, 0.523)], GOLD, 48, caps=False)

    for k, x in enumerate(AXLES):
        t.wheels(
            x,
            WHEEL_R,
            RED,
            10,
            TYRE,
            TYRE,
            (0.066, 0.05),
            0.15,
            angle=8.0 + 11.0 * k,
            sides=40,
            dress=dress,
        )
        t.tube((x, -1.0, WHEEL_R), (x, 1.0, WHEEL_R), 0.07, GEAR, 12)


def tender_frames(t: Train) -> None:
    """The deep outside frames, cut through between the axles, with their guides, boxes and rivets."""
    (back, front), top = T_FRAME, T_DECK - 0.024
    edge = [(back, top), (front, top), *T_FOOT]
    with t.both_sides():
        t.sheet(
            "side",
            edge,
            (FRAME - 0.026, FRAME),
            RED,
            [dee(h, T_HOLE_Z, 0.5) for h in T_HOLES],
            edge=JET,
        )
        for h in T_HOLES:
            t.sheet(
                "side",
                dee(h, T_HOLE_Z, 0.5, -0.014),
                (FRAME, FRAME + 0.0012),
                JET,
                [dee(h, T_HOLE_Z, 0.5)],
            )
        inner = [
            (back, 1.26),
            (front, 1.26),
            (front, 0.86),
            (3.0, 0.7),
            (-1.9, 0.7),
            (-2.4, 0.86),
            (back, 0.86),
        ]
        t.sheet("side", inner, (0.56, 0.58), DULL)
        # The angle under the running plate, riveted to them.
        t.box((back, front), (FRAME, FRAME + 0.013), (1.2, top), RED, 0.003)
        t.box((back, front), (FRAME, FRAME + 0.075), (top - 0.012, top), DEEP)
        places = [
            x
            for x in spaced((back + 0.06, 0, 0), (front - 0.1, 0, 0), 0.105)
            if all(abs(x[0] - a) > 0.1 for a in AXLES)
        ]
        heads(t, [(p[0], FRAME + 0.013, 1.227) for p in places], (0, 1, 0), RED, 0.0145)
        spots = [(u, 1.03) for u in (0.79 + 0.10625 * k for k in range(9))] + [
            (u, 1.13) for u in (0.79, 0.9, 1.54, 1.64)
        ]
        spots += [(u, 1.03) for u in (-1.17 + 0.1 * k for k in range(9))] + [
            (u, 1.13) for u in (-1.17, -1.06, -0.48, -0.37)
        ]
        spots += [(-2.37, 0.86 + 0.07 * k) for k in range(5)]
        spots += [(u, h) for u in (2.82, 2.92) for h in (1.12, 1.02)] + [
            (2.82 + 0.1225 * k, 0.92) for k in range(5)
        ]
        heads(t, [(u, FRAME, h) for u, h in spots], (0, 1, 0), RED, 0.0155)
        # What closes them at both ends: the corner of the beam behind, a black post in front.
        t.box(
            (T_BEAM + 0.03, back + 0.004), (FRAME - 0.05, FRAME + 0.01), (0.847, 1.262), JET, 0.003
        )
        t.box((front - 0.075, front + 0.004), (FRAME, FRAME + 0.012), (0.885, 1.2), JET, 0.003)
        t.bolts(
            [(front - 0.036, FRAME + 0.012, h) for h in (0.93, 1.0, 1.07, 1.14)],
            (0, 1, 0),
            JET.shaded(1.7),
            0.012,
        )
    for h in T_HOLES:
        gold(t, dee(h, T_HOLE_Z, 0.5, -0.0205), FRAME, closed=True, hand=-1)
    for x in AXLES:
        tender_horns(t, x)
    z, reach, stem, high = 0.425, 0.21, 0.042, 0.908
    one, two, three = AXLES

    def flank(x: float, s: int) -> Outline:
        return [
            (x + s * reach, z),
            (x + s * reach, high),
            (x + s * stem, high),
            (x + s * stem, 1.19),
        ]

    gold(t, [*flank(two, 1)[::-1], *flank(one, -1)], FRAME)
    gold(t, [*flank(three, 1)[::-1], *flank(two, -1)], FRAME)
    round_ = [(3.224, 0.6), (3.238, 0.67), (3.265, 0.73), (3.294, 0.768)]
    boss = [
        (2.95 + 0.115 * math.cos(math.radians(a)), 0.428 + 0.092 * math.sin(math.radians(a)))
        for a in range(165, 10, -15)
    ]
    lower = [
        *flank(one, 1)[::-1],
        (2.55, z),
        (2.55, 0.445),
        (2.83, 0.445),
        *boss,
        (3.07, 0.445),
        (3.222, 0.445),
    ]
    gold(t, [*lower, *round_], FRAME)
    gold(t, [(2.975, 0.768), (2.975, 0.89), (3.29, 0.89), (3.29, 1.188)], FRAME)
    sweep = [(p[0] - 0.01, p[1] + 0.0165) for p in T_FOOT[7:-1]]
    gold(
        t,
        [*flank(three, -1)[::-1][:-1], (three - reach, z), (-2.112, z), *sweep, (-2.99, 0.856)],
        FRAME,
        hand=-1,
    )


def tender_horns(t: Train, x: float) -> None:
    out = FRAME
    with t.both_sides():
        t.sheet("side", rect(x - 0.205, x + 0.205, 0.41, 0.904), (out, out + 0.0012), JET)
        t.sheet("side", rect(x - 0.036, x + 0.036, 0.9, 1.2), (out, out + 0.0012), JET)
        t.box((x - 0.08, x + 0.08), (out, out + 0.03), (1.19, 1.262), RED, 0.004)
        for a in (-1, 1):
            t.box(
                tuple(sorted((x + a * 0.115, x + a * 0.197))),
                (out - 0.03, out + 0.018),
                (0.4, 0.885),
                GEAR,
                0.004,
            )
            t.box(
                tuple(sorted((x + a * 0.115, x + a * 0.137))),
                (out + 0.018, out + 0.05),
                (0.4, 0.84),
                GEAR,
                0.004,
            )
            heads(
                t,
                [(x + a * 0.17, out + 0.018, h) for h in (0.86, 0.78, 0.7, 0.62, 0.54, 0.45)],
                (0, 1, 0),
                GEAR.shaded(1.3),
                0.0165,
            )
        t.box((x - 0.132, x + 0.132), (out, out + 0.034), (0.805, 0.86), RED, 0.003)
        with t.fine():
            t.lining("left", out + 0.034, rect(x - 0.127, x + 0.127, 0.81, 0.855), 0.0095, GOLD)
            for a in (-0.09, 0.09):
                nut(t, (x + a, out + 0.034, 0.832), (0, 1, 0), RED, 0.012)
        axle_box(t, x, 0.627, 1.1)
        t.box((x - 0.33, x + 0.33), (out - 0.045, out + 0.012), (0.33, 0.402), GEAR, 0.005)
        for a in (-0.27, -0.19, 0.19, 0.27):
            nut(t, (x + a, out + 0.012, 0.366), (0, 1, 0), GEAR.shaded(1.25), 0.019)
        t.box(
            (x - 0.022, x + 0.022), (out - 0.018, out + 0.016), (0.86, T_DECK + 0.06), GEAR, 0.004
        )
        leaf_spring(
            t, x, (0.93, 1.031), 1.614, 0.405, (1.356, 1.547), RED, GOLD, 13, 0.0108, JET, bends=7
        )
        hangers(t, x, (0.93, 1.031), 1.614, 0.405, 1.112, RED, sides=8)


def tender_brakes(t: Train) -> None:
    """A wooden block behind each wheel, the flat rods outside the wheels that pull them all on, and the shaft they hang
    from."""
    rust = Paint((92, 84, 76), "iron")
    for x in AXLES:
        with t.both_sides():
            shoe = [
                *arc(x, WHEEL_R, WHEEL_R + 0.012, 184.0, 224.0, 9),
                *arc(x, WHEEL_R, WHEEL_R + 0.1, 220.0, 188.0, 7),
            ]
            t.sheet("side", shoe, (0.69, 0.8), BLOCKS)
            strap = [
                *arc(x, WHEEL_R, WHEEL_R + 0.095, 192.0, 214.0, 5),
                *arc(x, WHEEL_R, WHEEL_R + 0.135, 212.0, 194.0, 4),
            ]
            t.sheet("side", strap, (0.715, 0.775), rust)
            head, foot = Vector((x - 0.76, 0.815, 0.98)), Vector((x - 0.6, 0.815, 0.29))
            t.bar([head, foot], 0.026, 0.07, rust, (1, 0, 0))
            for at, r in ((head, 0.045), (head.lerp(foot, 0.62), 0.036), (foot, 0.042)):
                t.turned(
                    (at.x, 0.79, at.z),
                    (at.x, 9, at.z),
                    [(0, r), (0.05, r), (0.056, r * 0.8)],
                    rust,
                    10,
                )
                nut(t, (at.x, 0.846, at.z), (0, 1, 0), rust, 0.02)
            t.tube((head.x, 0.57, head.z), (head.x, 0.8, head.z), 0.03, GEAR, 12)
        t.box((x - 0.63, x - 0.57), (-0.92, 0.92), (0.26, 0.32), rust, 0.006)
    with t.both_sides():
        for a, b in pairwise([AXLES[2] - 0.6, AXLES[1] - 0.6, AXLES[0] - 0.6, 3.05]):
            t.box((a + 0.05, b - 0.05), (0.888, 0.906), (0.272, 0.328), rust, 0.003)
            for u in (a + 0.05, b - 0.05):
                t.box(
                    (u - 0.075, u + 0.075), (0.88, 0.914), (0.266, 0.334), rust.shaded(1.1), 0.004
                )
                t.bolts(
                    [(u + d, 0.914, 0.3) for d in (-0.045, 0.045)],
                    (0, 1, 0),
                    rust.shaded(1.2),
                    0.013,
                )
    t.tube((3.05, -0.95, 0.45), (3.05, 0.95, 0.45), 0.045, GEAR, 14)
    with t.both_sides():
        t.bar([(3.05, 0.9, 0.47), (3.05, 0.9, 0.28)], 0.03, 0.07, GEAR, (1, 0, 0))
    for a, low in ((-2.95, 0.88), (-0.9, 0.8), (1.1, 0.8), (3.3, 0.88)):
        t.box((a - 0.02, a + 0.02), (-0.955, 0.955), (low, 1.27), DULL)
    # The tank's well hangs between the frames.
    t.box((-1.35, 1.9), (-0.54, 0.54), (0.82, 1.27), DULL.shaded(0.8), 0.02)


def tender_plate(t: Train) -> None:
    """The running plate, with its edge angle and its bolts, and the boarded footplate in front."""
    worn = Paint((112, 109, 106), "iron")
    (a, b), thick = T_PLATE, 0.024
    cuts = [a, TANK[0] - 0.05, *[TANK[0] + 0.4 * k for k in range(1, 14)], TANK[1] + 0.04, b]
    for u, v in pairwise(cuts):
        for s in (-1, 1):
            inner = 0.0 if u < TANK[0] - 0.1 or u > 3.2 else 0.85
            for up, z, paint in ((1, T_DECK, TOPS), (-1, T_DECK - thick, DULL)):
                ring = [
                    (u, s * inner, z),
                    (v, s * inner, z),
                    (v, s * (PLATE - 0.004), z),
                    (u, s * (PLATE - 0.004), z),
                ]
                t.face(ring, paint, (0, 0, up))
    with t.both_sides():
        t.box((a, b), (PLATE - 0.012, PLATE), (T_DECK - thick, T_DECK - 0.001), worn, 0.003)
        run = [p for p in spaced((a + 0.09, 1.075, T_DECK), (b - 0.09, 1.075, T_DECK), 0.152)]
        heads(t, run, (0, 0, 1), TOPS.shaded(1.25), 0.012)
    for x in (a, b):
        way = 1 if x > 0 else -1
        t.box(
            tuple(sorted((x, x - way * 0.012))),
            (-PLATE + 0.004, PLATE - 0.004),
            (T_DECK - thick, T_DECK),
            worn,
        )
    t.boards(
        "top",
        (TANK[1] + 0.045, b - 0.015),
        (-0.86, 0.86),
        (T_DECK, T_DECK + 0.02),
        3,
        FLOORING,
        seed=11,
    )


def tender_steps(t: Train) -> None:
    at = FRAME
    with t.both_sides():
        for a, b, z, low, high, n in (
            (2.559, 3.229, 0.382, 0.322, 0.432, 7),
            (2.989, 3.379, 0.817, 0.77, 0.876, 4),
        ):
            t.box((a, b), (at, at + 0.012), (low, high), GEAR, 0.003)
            tread(t, (a - 0.01, b + 0.01), (at + 0.008, 1.15), z)
            spots = [
                (a + 0.05 + (b - a - 0.1) * k / (n - 1), at + 0.012, high - 0.026) for k in range(n)
            ]
            t.bolts(spots, (0, 1, 0), GEAR.shaded(1.3), 0.0125)
        boss = [
            (0.0, 0.088),
            (0.014, 0.088),
            (0.018, 0.06),
            (0.03, 0.056),
            (0.034, 0.03),
            (0.05, 0.028),
            (0.052, 0.0),
        ]
        t.turned((2.95, at + 0.01, 0.425), (2.95, 9, 0.425), boss, GEAR, 18)
        t.bolts(
            around((2.95, at + 0.024, 0.425), (0, 1, 0), 0.071, 3, 1.57),
            (0, 1, 0),
            GEAR.shaded(1.3),
            0.014,
        )
        x, y = 3.389, 1.05
        t.tube((x, y, T_DECK), (x, y, 2.2), 0.0145, GEAR.shaded(1.25), 12)
        with t.fine():
            t.turned(
                (x, y, T_DECK),
                (x, y, 9),
                [(0, 0.042), (0.012, 0.042), (0.016, 0.024), (0.05, 0.02)],
                GEAR,
                14,
            )
            t.turned(
                (x, y, 2.18),
                (x, y, 9),
                [
                    (0, 0.022),
                    (0.03, 0.024),
                    (0.04, 0.018),
                    (0.055, 0.02),
                    (0.066, 0.012),
                    (0.07, 0),
                ],
                GEAR.shaded(1.25),
                12,
            )
            t.bar(
                [
                    (x + 0.06, y, 2.205),
                    (x, y, 2.205),
                    (x - 0.1, y - 0.06, 2.21),
                    (TANK[1] + 0.02, TANK_Y - 0.04, 2.21),
                ],
                0.03,
                0.012,
                GEAR.shaded(1.25),
            )
        # The short rail low on the tank to climb up by.
        for u in (2.784, 3.064):
            t.turned(
                (u, TANK_Y, 1.507),
                (u, 9, 1.507),
                [(0, 0.028), (0.008, 0.028), (0.012, 0.013), (0.045, 0.012)],
                RED.shaded(1.05),
                12,
            )
        t.tube(
            (2.76, TANK_Y + 0.045, 1.507),
            (3.088, TANK_Y + 0.045, 1.507),
            0.0135,
            RED.shaded(1.05),
            10,
        )
        for u in (2.76, 3.088):
            t.ball((u, TANK_Y + 0.045, 1.507), 0.019, RED.shaded(1.05), 8)


def tank_plan() -> list[tuple[float, float]]:
    """The tank from above, from its front on the left round behind to its front on the right."""
    back, y, r = TANK[0], TANK_Y, CORNER
    sides = [3.199, 3.1, 3.02, 2.94, 2.86, 2.78, 2.7]
    near = [(x, y) for x in sides] + [(x, y) for x in (1.9, 1.1, 0.3, -0.5, -1.3, -2.0)]
    corner = arc(back + r, y - r, r, 90.0, 180.0, 6)
    half = [*near, *corner, (back, 0.4), (back, 0.0)]
    return [*half, *[(x, -v) for x, v in half[-2::-1]]]


def sweep_of(x: float) -> float:
    """How much of the flare along the tank's top is left: at the front it sweeps down to nothing."""
    a, b = 2.76, 3.13
    k = min(1.0, max(0.0, (x - a) / (b - a)))
    return 1.0 - 0.93 * (0.5 - 0.5 * math.cos(math.pi * k))


def tank(t: Train) -> None:
    """The riveted tank on its black sole: a horseshoe round the coal, its top flared out all round, lined in gold inside
    black, lettered on both sides and with its brass plates behind."""
    (back, front), r = TANK, CORNER
    plan = tank_plan()
    t.coping(
        plan,
        lambda x, _: [(0.0, SOLE - 0.01), (0.0, BRIM - 0.03), (0.0, BRIM + 0.004)],
        RED,
        thick=0.01,
    )
    flare = [
        (0.0, 0.0),
        (0.004, 0.03),
        (0.013, 0.062),
        (0.029, 0.097),
        (0.052, 0.13),
        (0.078, 0.156),
        (0.1, 0.175),
    ]
    rows = t.coping(
        plan,
        lambda x, _: [(o * sweep_of(x), BRIM + h * sweep_of(x)) for o, h in flare],
        RED,
        RED.shaded(0.62),
        0.011,
    )
    rim = [row[-1] for row in rows]
    t.pipe(rim, 0.0105, RED.shaded(1.06), 6, 0)
    # The sole it stands on, a broad black angle all round.
    foot = [(x + (0.0 if x > 3 else -0.012 if x < back + r else 0.0), v) for x, v in plan]
    t.coping(
        foot,
        lambda x, _: [
            (0.055, T_DECK),
            (0.055, T_DECK + 0.016),
            (0.014, T_DECK + 0.018),
            (0.014, SOLE),
            (0.0, SOLE + 0.002),
        ],
        JET,
        thick=0.02,
    )
    t.box((-2.75, back - 0.05), (-0.8, 0.8), (T_DECK, T_DECK + 0.03), JET, 0.004)
    t.box((back + 0.05, front + 0.012), (-TANK_Y, TANK_Y), (T_DECK - 0.004, SOLE - 0.008), JET)
    with t.both_sides():
        heads(
            t,
            spaced(
                (back + 0.1, TANK_Y + 0.036, T_DECK + 0.016),
                (front - 0.1, TANK_Y + 0.036, T_DECK + 0.016),
                0.205,
            ),
            (0, 0, 1),
            JET.shaded(1.7),
            0.014,
        )
    t.bolts(
        spaced((-2.7, -0.7, T_DECK + 0.03), (-2.7, 0.7, T_DECK + 0.03), 0.28),
        (0, 0, 1),
        JET.shaded(1.7),
        0.014,
    )
    dark = RED.shaded(0.6)
    # The legs in front, and between them the way to the coal.
    face = front
    for s in (-1, 1):
        name = "front"
        leg = sorted((s * LEG, s * (TANK_Y - 0.004)))
        t.sheet(name, rect(*leg, SOLE - 0.01, BRIM + 0.012), (face - 0.012, face), RED)
        t.sheet(
            name,
            rect(*leg, SOLE - 0.01, BRIM + 0.012),
            (face, face + 0.0012),
            JET,
            [rect(leg[0] + 0.055, leg[1] - 0.055, SOLE + 0.04, BRIM - 0.045, 0.025, 3)],
        )
        with t.faint(RED, 0.27, 0.0012):
            line = rect(leg[0] + 0.0615, leg[1] - 0.0615, SOLE + 0.0465, BRIM - 0.0515, 0.022, 3)
            t.lining(name, face, line, 0.013, GOLD, True, 0.0022)
        heads(
            t,
            [
                (face, u, h)
                for u in (leg[0] + 0.026, leg[1] - 0.026)
                for h in (SOLE + 0.04 + 0.0905 * k for k in range(13))
            ],
            (1, 0, 0),
            JET.shaded(1.7),
            0.013,
        )
        side_name, plane = ("right", s * LEG) if s > 0 else ("left", s * LEG)
        span = tuple(sorted((plane, plane + s * 0.01)))
        t.sheet("side", rect(WELL - 0.6, front, SOLE - 0.01, BRIM + 0.004), span, RED.shaded(0.92))
        with t.faint(RED, 0.27, 0.0012):
            t.lining(
                side_name,
                plane,
                rect(WELL + 0.65, front - 0.06, SOLE + 0.0465, BRIM - 0.0515, 0.022, 3),
                0.013,
                GOLD,
                True,
                0.0022,
            )
        t.box(
            (front - 0.05, front + 0.004),
            tuple(sorted((plane - s * 0.012, plane))),
            (SOLE - 0.01, BRIM + 0.004),
            JET,
            0.003,
        )
    # The top of the tank, a hand's breadth under the brim, and the floor of the way in.
    top = BRIM - 0.02
    for x0, x1 in pairwise([back + 0.006, -1.6, -0.8, 0.0, 0.8, WELL]):
        wide = TANK_Y - 0.006
        t.face(
            [(x0, -wide, top), (x1, -wide, top), (x1, wide, top), (x0, wide, top)], TOPS, (0, 0, 1)
        )
    for s in (-1, 1):
        ring = [
            (WELL, s * LEG, top),
            (front, s * LEG, top),
            (front, s * (TANK_Y - 0.006), top),
            (WELL, s * (TANK_Y - 0.006), top),
        ]
        t.face(ring, TOPS, (0, 0, 1))
        t.box(
            (WELL, front + 0.004),
            tuple(sorted((s * LEG, s * (LEG + 0.03)))),
            (top, top + 0.024),
            JET,
            0.003,
        )
    t.box((WELL - 0.6, front + 0.03), (-LEG, LEG), (SOLE - 0.03, SOLE), TREAD.shaded(0.8))
    t.face(
        [
            (WELL - 0.4, -LEG, SOLE),
            (WELL - 0.4, LEG, SOLE),
            (WELL - 0.4, LEG, top),
            (WELL - 0.4, -LEG, top),
        ],
        dark,
        (1, 0, 0),
    )
    seams(t)
    panels(t)


def seams(t: Train) -> None:
    """The rows of rivets along the tank's plates."""
    head = RED.shaded(1.25)
    (back, front), y = TANK, TANK_Y
    with t.both_sides():
        run = [
            p
            for p in spaced((back + 0.09, y, 2.546), (front - 0.06, y, 2.546), 0.066)
            if p[0] < 2.9
        ]
        heads(t, run, (0, 1, 0), head, 0.0105)
        for at in SEAMS:
            for d in (-0.0235, 0.0235):
                heads(
                    t,
                    spaced((at + d, y, SOLE + 0.06), (at + d, y, BRIM - 0.06), 0.055),
                    (0, 1, 0),
                    head,
                    0.0112,
                )
        for k, h in enumerate((1.912, 1.992)):
            row = spaced((back + 0.12 + 0.054 * k, y, h), (front - 0.14, y, h), 0.108)
            heads(
                t,
                [p for p in row if all(abs(p[0] - at) > 0.06 for at in SEAMS)],
                (0, 1, 0),
                head,
                0.0112,
            )
    heads(t, spaced((back, -0.8, 2.546), (back, 0.8, 2.546), 0.058), (-1, 0, 0), head, 0.0105)
    for at in (0.79, 0.757, -0.655, -0.69):
        heads(
            t,
            spaced((back, at, SOLE + 0.07), (back, at, BRIM - 0.07), 0.0535),
            (-1, 0, 0),
            head,
            0.0112,
        )
    for k, h in enumerate((1.91, 2.01)):
        row = spaced((back, -0.6 + 0.04 * k, h), (back, 0.71, h), 0.083)
        heads(t, [p for p in row if not 0.0 < p[1] < 0.22], (-1, 0, 0), head, 0.0112)


def panels(t: Train) -> None:
    """The gold lines inside black round the tank's sides and its back, the letters and the plates."""
    (back, front), y, r = TANK, TANK_Y, CORNER
    u, v = (back + 0.041, front - 0.099), (1.405, 2.5)
    hole = rounded([(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])], 0.032, 4)
    line = rounded(
        [
            (u[0] + 0.0065, v[0] + 0.0065),
            (u[1] - 0.0065, v[0] + 0.0065),
            (u[1] - 0.0065, v[1] - 0.0065),
            (u[0] + 0.0065, v[1] - 0.0065),
        ],
        0.026,
        4,
    )
    with t.both_sides():
        # From afar the black edge and the gold line inside it run together along the top and the foot.
        t.sheet("side", rect(front - 0.099, front, SOLE, BRIM), (y, y + 0.0011), JET)
        for low, high in ((SOLE, SOLE + 0.068), (BRIM - 0.068, BRIM)):
            t.sheet("side", rect(back + r, front - 0.099, low, high), (y, y + 0.0011), EDGING)
        with t.fine():
            for low, high in ((v[0] - 0.001, SOLE + 0.0695), (BRIM - 0.0695, v[1] + 0.001)):
                t.sheet("side", rect(back + r, front - 0.0985, low, high), (y, y + 0.002), RED)
            t.sheet(
                "side",
                rect(back + r, front, SOLE, BRIM),
                (y, y + 0.0024),
                JET,
                [[(max(p[0], back + r + 0.0001), p[1]) for p in hole]],
            )
            t.lining("left", y, line, 0.013, GOLD, True, 0.0032)
        t.box(
            (front - 0.014, front + 0.0024),
            (y - 0.002, y + 0.0045),
            (SOLE, BRIM + 0.01),
            JET,
            0.002,
        )
        heads(
            t,
            [(front - 0.05, y + 0.001, SOLE + 0.05 + 0.0905 * k) for k in range(12)],
            (0, 1, 0),
            JET.shaded(1.7),
            0.013,
        )
    # The black band round the corners behind.
    for s in (-1, 1):
        turn = arc(back + r, y - r, r + 0.0011, 90.0, 180.0, 8)
        for (x0, y0), (x1, y1) in pairwise(turn):
            ring = [(x0, s * y0, SOLE), (x1, s * y1, SOLE), (x1, s * y1, BRIM), (x0, s * y0, BRIM)]
            t.face(ring, JET, (x0 + x1 - 2 * (back + r), s * (y0 + y1 - 2 * (y - r)), 0))
    wide = (-0.806, 0.806)
    hole = rounded(
        [(wide[0], 1.395), (wide[1], 1.395), (wide[1], 2.493), (wide[0], 2.493)], 0.032, 4
    )
    line = rounded(
        [
            (wide[0] + 0.0065, 1.4015),
            (wide[1] - 0.0065, 1.4015),
            (wide[1] - 0.0065, 2.4865),
            (wide[0] + 0.0065, 2.4865),
        ],
        0.026,
        4,
    )
    t.sheet("front", rect(-y + r, y - r, SOLE, BRIM), (back - 0.0011, back), JET, [hole])
    with t.faint(RED, 0.27, 0.0012):
        t.lining("back", back, line, 0.013, GOLD, True, 0.0022)
    for s, name in ((-1, "right"), (1, "left")):
        for word, x in (("M", -0.833), ("R", 1.458)) if s < 0 else (("R", -0.833), ("M", 1.458)):
            wide = 0.232 if word == "M" else 0.196
            shaded_letter(
                t,
                word,
                name,
                s * y,
                (x, 2.122),
                (wide, 0.17),
                RED,
                BLOCK,
                DUSK,
                (0.0165, 0.0235),
                (0.02, 0.035),
                2,
            )
    for h, rows in (
        (2.325, (("MIDLAND RY. CO.", 0.036, 0.021, 0.168), ("158A", -0.018, 0.044, 0.108))),
        (
            1.725,
            (
                ("WATER CAPACITY", 0.038, 0.0185, 0.165),
                ("2000", -0.001, 0.036, 0.1),
                ("GALLONS", -0.043, 0.0185, 0.093),
            ),
        ),
    ):
        ring = plate_oval((0.1325, 0.0775))
        spot = 0.062
        t.sheet(
            "front", shifted(ring(0.0), spot, h), (back - 0.008, back), RED.shaded(0.9), bevel=0.002
        )
        t.sheet(
            "front",
            shifted(ring(0.003), spot, h),
            (back - 0.0098, back - 0.008),
            BRASS,
            [shifted(ring(0.0105), spot, h)],
        )
        with t.fine():
            for words, dz, high, long in rows:
                t.lettering(
                    words,
                    "back",
                    back - 0.008,
                    (spot, h + dz),
                    high,
                    BRASS,
                    "block",
                    long,
                    depth=0.0018,
                    curves=2,
                )
    iron = RED.shaded(1.05)
    t.box((back - 0.012, back), (0.135, 0.195), (1.84, 2.02), iron, 0.003)
    t.box((back - 0.07, back), (0.12, 0.2), (1.84, 1.852), iron, 0.003)
    t.box((back - 0.042, back - 0.03), (0.145, 0.185), (1.85, 2.02), iron, 0.003)
    with t.fine():
        t.turned(
            (back, 0.05, 1.862),
            (-9, 0.05, 1.862),
            [
                (0, 0.032),
                (0.012, 0.032),
                (0.016, 0.018),
                (0.05, 0.018),
                (0.052, 0.026),
                (0.075, 0.026),
                (0.078, 0.0),
            ],
            iron,
            12,
        )


def coal_and_tools(t: Train) -> None:
    """The coal heaped between the brims and falling away to where it is shovelled from, the chest of tools before it, the
    filler behind it and the irons for the fire."""
    first, last, half = -1.56, 1.72, 0.775

    def top(x: float, y: float) -> float:
        along = (x - first) / (last - first)
        ridge = 0.45 * max(0.0, math.sin(math.pi * min(1.0, 0.1 + along * 0.8))) ** 0.8
        rough = 0.08 * noise.noise(Vector((x * 2.6, y * 2.6, 4.3))) + 0.03 * noise.noise(
            Vector((x * 9, y * 9, 1.7))
        )
        return min(
            BRIM - 0.03 + ridge * (1.0 - 0.62 * (y / half) ** 2) + rough,
            BRIM + 0.05 + 1.15 * min(half + 0.06 - abs(y), x - first + 0.03, last - x + 0.35),
        )

    t.coal((first, last), (-half, half), top, 4, (0.13, 0.24), spread=0.62, loose=0.6)
    # Between the legs it slides down to the footplate.
    slope = lambda x, y: max(
        SOLE + 0.03,
        min(top(last, y), BRIM - 0.04 - 1.02 * (x - last))
        + 0.05 * noise.noise(Vector((x * 4, y * 4, 9.0))),
    )
    t.coal(
        (last - 0.05, 3.0),
        (-LEG + 0.02, LEG - 0.02),
        slope,
        6,
        (0.12, 0.22),
        spread=0.62,
        loose=0.6,
    )
    rng = random.Random(8)
    for _ in range(16):
        x, y = rng.uniform(-1.2, 1.4), rng.uniform(-0.5, 0.5)
        t.lump((x, y, top(x, y) + 0.05), rng.uniform(0.11, 0.165), COAL.varied(rng, 0.3), rng)
    with t.fine():
        for _ in range(34):
            x, y = rng.uniform(first, last), rng.uniform(-half, half)
            t.lump((x, y, top(x, y) + 0.012), rng.uniform(0.02, 0.05), COAL.varied(rng, 0.35), rng)
        for _ in range(18):
            x, y = 3.02 + abs(rng.gauss(0.0, 0.12)), rng.gauss(0.0, 0.2)
            z = SOLE + 0.005 if x < TANK[1] + 0.03 else T_DECK + 0.026
            t.lump((x, y, z), rng.uniform(0.01, 0.03), COAL.varied(rng, 0.35), rng)
        for _ in range(18):
            x, y = rng.uniform(-2.2, 3.0), rng.choice((-1, 1)) * rng.uniform(0.78, 0.86)
            t.lump((x, y, BRIM - 0.016), rng.uniform(0.007, 0.022), COAL.varied(rng, 0.35), rng)
    chest(t)
    # The filler for water behind the coal, with its hinged lid.
    x, z = -1.971, BRIM - 0.02
    t.turned(
        (x, 0, z),
        (x, 0, 9),
        [
            (0, 0.225),
            (0.02, 0.225),
            (0.022, 0.205),
            (0.13, 0.205),
            (0.134, 0.222),
            (0.158, 0.222),
            (0.17, 0.2),
            (0.178, 0.06),
            (0.178, 0),
        ],
        SMOKY,
        26,
    )
    with t.fine():
        t.bolts(around((x, 0, z + 0.02), (0, 0, 1), 0.214, 12), (0, 0, 1), SMOKY.shaded(1.4), 0.011)
        t.box((x - 0.27, x - 0.17), (-0.05, 0.05), (z + 0.12, z + 0.17), SMOKY, 0.004)
        t.tube((x - 0.245, -0.07, z + 0.146), (x - 0.245, 0.07, z + 0.146), 0.017, SMOKY, 10)
        t.pipe(
            [
                (x + 0.14, -0.05, z + 0.172),
                (x + 0.15, -0.05, z + 0.22),
                (x + 0.15, 0.05, z + 0.22),
                (x + 0.14, 0.05, z + 0.172),
            ],
            0.009,
            SMOKY.shaded(1.3),
            8,
            0.02,
        )
    # The long irons for the fire lie along the left leg on their rests.
    for u in (1.95, 2.98):
        t.box((u - 0.012, u + 0.012), (0.5, 0.8), (BRIM - 0.02, BRIM + 0.02), GEAR, 0.003)
        t.box((u - 0.012, u + 0.012), (0.785, 0.8), (BRIM - 0.02, BRIM + 0.11), GEAR, 0.003)
        t.box((u - 0.012, u + 0.012), (0.5, 0.515), (BRIM - 0.02, BRIM + 0.09), GEAR, 0.003)
    iron = GEAR.shaded(1.2)
    for y, end in ((0.56, "rake"), (0.64, "dart"), (0.72, "slice")):
        z = BRIM + 0.034
        with t.fine():
            t.tube((1.35, y, z), (3.16, y, z), 0.0125, iron, 8)
            grip = [
                (3.16, y, z),
                (3.22, y - 0.035, z),
                (3.29, y, z),
                (3.22, y + 0.035, z),
                (3.165, y + 0.004, z),
            ]
            t.pipe(curved([Vector(p) for p in grip], 3), 0.0105, iron, 6, 0)
        if end == "rake":
            t.box((1.335, 1.355), (y - 0.09, y + 0.09), (z - 0.03, z + 0.03), iron, 0.003)
        elif end == "slice":
            t.box((1.1, 1.37), (y - 0.055, y + 0.055), (z - 0.006, z + 0.006), iron, 0.002)
        else:
            t.sheet(
                "top",
                [(1.36, y - 0.02), (1.36, y + 0.02), (1.3, y + 0.07), (1.2, y), (1.3, y - 0.07)],
                (z - 0.006, z + 0.006),
                iron,
            )


def chest(t: Train) -> None:
    """The iron-bound chest for tools on the tank's right, on two timbers over the way in."""
    (a, b), (c, d), low, high = (1.76, 2.83), (-0.75, -0.08), BRIM + 0.04, 2.8
    wood = Paint((44, 43, 45), "matte")
    for u in (a + 0.12, b - 0.12):
        t.box(
            (u - 0.05, u + 0.05),
            (-0.86, LEG + 0.12),
            (BRIM - 0.012, low),
            Paint((74, 62, 50), "matte"),
            0.004,
        )
    for x in ((a, a + 0.02), (b - 0.02, b)):
        t.boards("front", (c, d), (low, high), x, 2, wood, seed=3, groove=0.004)
    for y in ((c, c + 0.02), (d - 0.02, d)):
        t.boards("side", (a, b), (low, high), y, 2, wood, seed=6, groove=0.004)
    lid = [
        (c - 0.02, high),
        (d + 0.02, high),
        (d + 0.02, high + 0.03),
        ((c + d) / 2, high + 0.052),
        (c - 0.02, high + 0.03),
    ]
    t.sheet("front", lid, (a - 0.02, b + 0.02), wood.shaded(1.25), bevel=0.004)
    iron = GEAR.shaded(1.15)
    for x in (a, b):
        for y in (c, d):
            t.box(
                (x - (0.004 if x == a else 0.05), x + (0.05 if x == a else 0.004)),
                (y - 0.004 if y == c else y - 0.05, y + 0.05 if y == c else y + 0.004),
                (low, high),
                iron,
                0.002,
            )
    for x in (a + 0.26, b - 0.26):
        t.box(
            (x - 0.022, x + 0.022), (d + 0.002, d + 0.026), (high - 0.09, high + 0.034), iron, 0.003
        )
        t.box(
            (x - 0.022, x + 0.022), (c - 0.026, c - 0.002), (high - 0.09, high + 0.034), iron, 0.003
        )
    with t.fine():
        for x in (a, b):
            for h in (low + 0.03, low + 0.11, high - 0.03):
                t.rivets(
                    [
                        (x + (0.025 if x == a else -0.025), d + 0.004, h),
                        (x + (0.025 if x == a else -0.025), c - 0.004, h),
                    ],
                    (0, 1, 0),
                    iron.shaded(1.3),
                    0.007,
                )
        middle = (a + b) / 2
        t.box(
            (middle - 0.03, middle + 0.03),
            (d + 0.004, d + 0.014),
            (high - 0.085, high + 0.03),
            iron,
            0.002,
        )
        t.box(
            (middle - 0.024, middle + 0.024),
            (d + 0.016, d + 0.034),
            (high - 0.115, high - 0.065),
            OLD_BRASS,
            0.004,
        )
        t.pipe(
            [
                (middle - 0.015, d + 0.025, high - 0.066),
                (middle - 0.015, d + 0.025, high - 0.04),
                (middle + 0.015, d + 0.025, high - 0.04),
                (middle + 0.015, d + 0.025, high - 0.066),
            ],
            0.0045,
            BRIGHT,
            6,
            0.01,
        )
        for x, way in ((a - 0.004, -1), (b + 0.004, 1)):
            y = (c + d) / 2
            grip = [
                (x, y - 0.07, high - 0.1),
                (x + way * 0.035, y - 0.065, high - 0.13),
                (x + way * 0.035, y + 0.065, high - 0.13),
                (x, y + 0.07, high - 0.1),
            ]
            t.pipe([Vector(p) for p in grip], 0.008, iron, 8, 0.02)


def fall_plate(t: Train) -> None:
    """The hinged plate over the gap to the engine, that slides on her floor."""
    a, b, half = 3.5, 3.81, 0.52
    line = [(a, 1.323), (a + 0.03, 1.334), (b - 0.1, 1.356), (b, 1.35)]
    t.sheet("side", [*line, *[(u, v - 0.008) for u, v in line[::-1]]], (-half, half), TREAD)
    with t.fine():
        for k in range(14):
            y = -half + 0.03 + (2 * half - 0.06) * k / 13
            for j in range(3):
                u = a + 0.06 + 0.075 * j
                t.box(
                    (u - 0.012, u + 0.012),
                    (y - 0.003, y + 0.003),
                    (1.334 + 0.09 * (u - a - 0.03), 1.34 + 0.09 * (u - a - 0.03)),
                    TREAD.shaded(1.25),
                )
        for y in (-0.4, 0.0, 0.4):
            t.tube((a, y - 0.06, 1.328), (a, y + 0.06, 1.328), 0.011, GEAR.shaded(1.3), 8)


def tender_front(t: Train) -> None:
    """The brake's column with its cross handle, the small wheel that lets the water through to her injectors, the drag box
    and the two buffers between tender and engine."""
    x, y = 3.319, -0.6
    shaft = [
        (0.0, 0.085),
        (0.02, 0.085),
        (0.026, 0.05),
        (0.09, 0.034),
        (0.75, 0.028),
        (0.76, 0.04),
        (0.8, 0.044),
        (0.86, 0.036),
        (0.865, 0.02),
    ]
    t.turned((x, y, T_DECK + 0.02), (x, y, 9), shaft, SMOKY, 16)
    t.tube((x, y, 2.15), (x, y, 2.47), 0.017, BRIGHT.shaded(0.85), 12)
    t.tube((x - 0.03, y - 0.19, 2.44), (x + 0.03, y + 0.19, 2.44), 0.013, GEAR.shaded(1.3), 10)
    with t.fine():
        t.turned(
            (x, y, 2.415),
            (x, y, 9),
            [(0, 0.03), (0.05, 0.03), (0.06, 0.018), (0.075, 0.018), (0.08, 0)],
            GEAR.shaded(1.3),
            14,
        )
        for s in (-1, 1):
            at = Vector((x + s * 0.03, y + s * 0.19, 2.44))
            t.turned(
                at,
                at + Vector((0, 0, 9)),
                [(-0.03, 0.014), (-0.02, 0.018), (0.07, 0.02), (0.1, 0.017), (0.108, 0)],
                WOOD,
                12,
            )
        t.bolts(
            around((x, y, T_DECK + 0.04), (0, 0, 1), 0.068, 4, 0.8),
            (0, 0, 1),
            SMOKY.shaded(1.4),
            0.011,
        )
        t.turned(
            (x, 0.6, T_DECK + 0.02),
            (x, 0.6, 9),
            [(0, 0.05), (0.014, 0.05), (0.02, 0.02), (0.55, 0.016)],
            SMOKY,
            14,
        )
        t.handwheel((x, 0.6, T_DECK + 0.57), (0, 0, 1), 0.085, GEAR.shaded(1.3), 5)
        lamp_iron(t, 3.215, -0.52, BRIM, 1, 0.19, SMOKY)
    fall_plate(t)
    face = T_FRAME[1]
    t.box((face - 0.03, face), (-0.955, 0.955), (0.88, 1.27), GEAR, 0.004)
    t.box((face, face + 0.09), (-0.24, 0.24), (0.93, 1.2), GEAR.shaded(1.15), 0.006)
    with t.fine():
        t.box((face + 0.088, face + 0.092), (-0.13, 0.13), (1.0, 1.12), SOOT)
    t.bolts(
        [(face, s * u, h) for s in (-1, 1) for u in (0.42, 0.8) for h in (0.94, 1.2)],
        (1, 0, 0),
        GEAR.shaded(1.2),
        0.018,
    )
    for y in (-0.6, 0.6):
        t.turned(
            (face, y, 1.06),
            (9, y, 1.06),
            [
                (0, 0.115),
                (0.02, 0.115),
                (0.024, 0.08),
                (0.13, 0.076),
                (0.13, 0.055),
                (0.19, 0.055),
                (0.192, 0.095),
                (0.215, 0.1),
                (0.235, 0.088),
                (0.242, 0.0),
            ],
            GEAR,
            18,
        )


def tender_beam(t: Train) -> None:
    """The vermilion beam behind, lined in gold, with its buffers, the coupling and the hose of the brake."""
    x, half, (z0, z1) = T_BEAM, 0.99, (0.847, 1.262)
    t.box((x, x + 0.15), (-half, half), (z0, z1), VERMILION, 0.004)
    beam_face(t, x, half, (z0, z1), -1)
    with t.both_sides():
        t.box(
            (x + 0.004, x + 0.15), (half - 0.02, half + 0.004), (z0 + 0.003, z1 - 0.003), JET, 0.002
        )
        buffer(t, x, 0.87, 1.052, -1)
        t.rivets(
            [(x, y, h) for y in (0.3, 0.6) for h in (0.885, 1.225)],
            (-1, 0, 0),
            VERMILION.shaded(0.93),
            0.02,
        )
        lamp_iron(t, x + 0.03, 0.75, T_DECK, -1, 0.215, SMOKY)
    plate = rounded([(-0.15, 0.94), (0.15, 0.94), (0.15, 1.12), (-0.15, 1.12)], 0.03, 3)
    t.sheet("front", plate, (x - 0.014, x), VERMILION.shaded(0.96), bevel=0.004)
    t.bolts(
        [(x - 0.014, a, b) for a in (-0.115, 0.115) for b in (0.975, 1.085)],
        (-1, 0, 0),
        VERMILION.shaded(0.85),
        0.015,
    )
    screw_coupling(t, x - 0.012, 1.036, -1, GEAR, BRIGHT.shaded(0.8))
    y, out = 0.24, x - 0.03
    neck = standpipe(t, (out, y, 1.27), 1.962, (out, y + 0.2, 0), 0.034, SMOKY, (0, 0.32, -1))
    t.tube((out, y, 0.8), (out, y, 1.27), 0.036, SMOKY, 16)
    for h in (0.9, 1.2):
        t.box((out - 0.01, x), (y - 0.055, y + 0.055), (h - 0.018, h + 0.018), SMOKY, 0.003)
    under = [
        (out, y, 0.82),
        (out + 0.02, y, 0.72),
        (x + 0.2, y - 0.02, 0.66),
        (x + 0.7, y - 0.05, 0.7),
    ]
    t.pipe(curved([Vector(p) for p in under], 4), 0.034, SMOKY, 14, 0)
    line = [
        neck,
        (out, y + 0.33, 1.8),
        (out - 0.01, y + 0.46, 1.66),
        (out - 0.015, y + 0.5, 1.53),
        (out - 0.01, y + 0.44, 1.42),
        (out, y + 0.32, 1.37),
        (out, y + 0.2, 1.33),
    ]
    hose(t, curved([Vector(p) for p in line], 5), 0.037, ring=0.04)
    t.turned(
        (out, y + 0.2, 1.33),
        (out, -9, 1.3),
        [(0, 0.045), (0.02, 0.05), (0.06, 0.05), (0.066, 0.03), (0.2, 0.028)],
        SMOKY,
        18,
    )


def tender() -> Train:
    t = Train()
    tender_wheels(t)
    tender_frames(t)
    tender_brakes(t)
    tender_plate(t)
    tender_steps(t)
    tank(t)
    coal_and_tools(t)
    tender_front(t)
    tender_beam(t)
    t.grime(0.25, 1.0)
    t.drop_hidden(20.0)
    return t


if "eng_midland_158a" in REST[1:] or len(REST) < 2:
    engine().save("eng_midland_158a")
if "tnd_midland_158a" in REST[1:] or len(REST) < 2:
    tender().save("tnd_midland_158a")
