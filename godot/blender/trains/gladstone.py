"""The London, Brighton and South Coast Railway's No. 214 Gladstone of 1882, William Stroudley's express engine, with her
tender, as she is kept at York but without the arms and crowns of the royal train.

Shapes, sizes and colours are the old game's drawings' (`Gladstone` and `GladstoneTender` in `trains.py`), measured off
photographs. Those photographs, laid flat on her sides, others into her cab and one of her sister Hayling from the side in
service gave what the drawings left out: the springs, the brakes on both sides of each big wheel, the pipe of the pump's steam
under the valance, the lids of the sandboxes, the letters of the driver's name in the cab and all that he and his fireman work
with. What stands between her frames is Stroudley's usual motion, with the cylinders sloping down to the second axle. x is
forward from her middle, y to her left and z up from the rails.
"""

import math
import random
import sys
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from itertools import pairwise
from pathlib import Path

from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_kit import (
    COAL,
    COPPER,
    POLISHED_COPPER,
    REST,
    Outline,
    Paint,
    Train,
    arc,
    around,
    circle,
    curved,
    patches,
    rect,
    rounded,
    spaced,
    strung,
)
from train_parts import (
    cock,
    heads,
    hose,
    leaf_spring,
    lined,
    nut,
    oil_can,
    only_afar,
    plate_oval,
    ribbon_of,
    shovel,
    side,
)

OCHRE = Paint((236, 146, 48), "gloss")
"""Stroudley's improved engine green, which is a deep golden ochre."""
WHEEL = Paint((232, 142, 52), "gloss")
OLIVE = Paint((40, 50, 36), "gloss")
"""The dark border round every ochre panel."""
JET = Paint((20, 20, 23), "gloss")
INK = Paint((19, 19, 22))
RED = Paint((224, 58, 42))
"""The fine line between the black and the olive."""
CREAM = Paint((252, 242, 212))
CRIMSON = Paint((176, 38, 34), "gloss")
"""The valances and the buffer beams."""
CLARET = Paint((108, 32, 34), "gloss")
"""The frames, the rods and what else is painted between the wheels."""
DUSK = Paint((62, 28, 28))
YELLOW = Paint((250, 214, 90))
VERMILION = Paint((236, 84, 42), "gloss")
GILT = Paint((255, 206, 90), "gloss")
VERDIGRIS = Paint((74, 128, 84))
SCARLET = Paint((196, 52, 36))
SMOKY = Paint((30, 30, 33), "gloss")
DULL = Paint((42, 41, 43))
GEAR = Paint((50, 48, 50), "iron")
TYRE = Paint((44, 43, 45), "iron")
TREAD = Paint((112, 108, 104), "iron")
DECK = Paint((44, 44, 46), "matte")
"""The tops of the running plates."""
RODS = Paint((164, 162, 158))
BRIGHT = Paint((192, 193, 196), "metal")
WORN = Paint((146, 145, 142), "iron")
BRASS = Paint((250, 196, 96), "metal")
OLD_BRASS = Paint((206, 160, 84), "metal")
ROOF = Paint((226, 218, 198), "matte")
UNDER = Paint((214, 206, 184))
INSIDE = Paint((128, 66, 36), "gloss")
"""The brown the cab is painted within."""
GREEN = Paint((34, 66, 48), "gloss")
FLOORING = Paint((96, 88, 80), "matte")
LEAD = Paint((160, 68, 44), "matte")
"""The red lead the top of the tender is painted with."""
BLACKED = Paint((58, 42, 36), "matte")
"""Where coal dust lies on that."""
FIRE_IRON = Paint((104, 96, 90), "iron")
FIRE = Paint((66, 26, 16), "matte")
SOOT = Paint((18, 17, 17), "matte")
BLOCKS = Paint((70, 67, 66), "iron")
PANE = Paint((96, 112, 116), "window")
NAVY = Paint((26, 32, 56))
"""The enamel behind the figures of her number plate."""

DRIVERS = (1.786, -0.525)
DRIVER_R = 0.9906
TRAILER = -2.963
TRAILER_R = 0.686
THROW = 0.205
CRANK = 227.0
"""Where the right side's crank pins stand from straight ahead; the left ones are a quarter turn behind them."""
FRAME = 0.602
PLATE = 1.235
"""How high the running plate is on top, and its edge out from her middle."""
EDGE = 1.14
VALANCE = 1.10
ENDS = (-4.254, 3.569)
BOILER = (2.255, 0.735)
BANDS = (-1.536, -0.354, 0.766, 1.96)
THROAT = -1.464
"""Where the firebox begins, whose sides run straight down behind it."""
SMOKEBOX = (1.986, 2.856)
DRUM = (2.285, 0.712)
CAB = (-4.149, -2.874)
CAB_Y = 0.935
EAVE = 3.2
WAIST = 2.245
FACE = 0.908
"""How far out the splashers' faces stand."""
SANDBOX = 2.055
CHIMNEY = 2.396
DOME = -0.884

LINES = (0.047, 0.0405, 0.0075)
"""How far out of an ochre panel's edge its red line ends, its black one and its cream one."""


def turns(n: int) -> list[float]:
    return [math.tau * k / n for k in range(n)]


def smooth(line: Outline, n: int = 3) -> Outline:
    return [(p.x, p.y) for p in curved([Vector((u, v, 0)) for u, v in line], n)]


def swollen(loop: Outline, by: float) -> Outline:
    """A closed outline with every side of it moved out by so much."""
    n = len(loop)
    twice = sum(
        loop[i][0] * loop[(i + 1) % n][1] - loop[(i + 1) % n][0] * loop[i][1] for i in range(n)
    )
    way = 1 if twice > 0 else -1
    out = []
    for i, p in enumerate(loop):
        at = Vector(p)
        before = (at - Vector(loop[i - 1])).normalized()
        after = (Vector(loop[(i + 1) % n]) - at).normalized()
        a, b = Vector((before.y, -before.x)) * way, Vector((after.y, -after.x)) * way
        q = at + (a + b) * by / max(0.12, 1.0 + a.dot(b))
        out.append((q.x, q.y))
    return out


def moved_aside(line: Outline, by: float) -> Outline:
    """An open line moved to its left."""
    spots = [Vector(p) for p in line]
    out = []
    for i, p in enumerate(spots):
        before = (p - spots[i - 1]).normalized() if i else (spots[1] - p).normalized()
        after = (spots[i + 1] - p).normalized() if i < len(spots) - 1 else before
        a, b = Vector((-before.y, before.x)), Vector((-after.y, after.x))
        q = p + (a + b) * by / max(0.3, 1.0 + a.dot(b))
        out.append((q.x, q.y))
    return out


def rings(outline: Outline, bitten: dict[int, float] | None = None) -> Callable[[float], Outline]:
    """The rings of the lines round an ochre panel of an outline, each so far in from the outermost, for `lined`. `bitten`
    says which corners step in as Stroudley's painters drew them, two small rounds that meet in a nick, and how deep: a
    little deeper and rounder in the lines further out."""

    def ring(inset: float) -> Outline:
        far = LINES[0] - inset
        loop = swollen(outline, far)
        if not bitten:
            return loop
        n, out = len(loop), []
        for i, p in enumerate(loop):
            if i not in bitten:
                out.append(p)
                continue
            at, deep = Vector(p), bitten[i] + 0.15 * far
            r = min(0.8 * bitten[i] + 0.3 * far, deep - 0.001)
            one = (Vector(loop[i - 1]) - at).normalized()
            two = (Vector(loop[(i + 1) % n]) - at).normalized()
            bend = [(math.sin(a), math.cos(a)) for a in (math.pi / 2 * k / 5 for k in range(6))]
            step = [(deep + r - r * u, r - r * v) for u, v in bend]
            for u, v in (*step, (deep, deep), *((v, u) for u, v in step[::-1])):
                q = at + one * u + two * v
                out.append((q.x, q.y))
        return out

    return ring


def framed(
    t: Train,
    name: str,
    at: float,
    ring: Callable[[float], Outline],
    ground: Paint = OLIVE,
    paint: Paint = OCHRE,
) -> None:
    """An ochre panel on a dark face that stands at `at`, with its lines: red, black and cream from the outside in."""
    way = 1 if name in ("left", "front") else -1
    plane = "side" if name in ("left", "right") else "front"
    t.sheet(plane, ring(LINES[0] - 0.004), tuple(sorted((at, at + way * 0.0012))), paint)
    red, black, cream = LINES
    lines = [(0.0, red - black, RED), (red - black, red - cream, INK), (red - cream, red, CREAM)]
    lined(t, name, at + way * 0.0004, ring, lines, ground, 0.0022, 1.0)


def oblong(
    u: tuple[float, float], v: tuple[float, float], bite: float
) -> Callable[[float], Outline]:
    """The rings of an oblong panel with its four corners bitten."""
    a, b = sorted(u)
    return rings([(a, v[0]), (b, v[0]), (b, v[1]), (a, v[1])], dict.fromkeys(range(4), bite))


# What she runs on


def dress(t: Train, r: float, hub: float, eye: float, crank: bool) -> Callable[[], None]:
    """What is drawn on the outside of a wheel: the dark middle of its hub, the weight across from a crank, the line where the
    tyre is shrunk on and the heads of the screws that hold it."""
    inner = r - 0.112

    def draw() -> None:
        t.turned(
            (0, 0, 0),
            (0, 1, 0),
            [(0.1562, eye), (0.166, eye - 0.003), (0.1675, eye - 0.01), (0.1675, 0)],
            OLIVE,
            28,
        )
        if crank:
            half = 34.0
            outer = arc(0, 0, inner - 0.03, 180 - half, 180 + half, 16)
            inside = arc(0, 0, 0.615, 180 + half - 5, 180 - half + 5, 4)
            t.sheet("side", outer + inside, (0.042, 0.073), OLIVE.shaded(1.25))
        with t.fine():
            line = [(0.1158, inner + 0.004), (0.1158, inner - 0.004)]
            t.turned((0, 0, 0), (0, 1, 0), line, Paint((130, 66, 26)), 64, caps=False)
            t.turned((0, 0, 0), (0, 1, 0), [(0.1675, 0.009), (0.168, 0.0)], SOOT, 8, caps=False)
            rim = [(0.1552, hub * 0.87), (0.1568, hub * 0.85), (0.1552, hub * 0.83)]
            t.turned((0, 0, 0), (0, 1, 0), rim, WHEEL.shaded(0.8), 32, caps=False)
            for k in range(10 if crank else 7):
                a = math.tau * (k + 0.5) / (10 if crank else 7) + 0.07
                far, near = inner - 0.05, inner - 0.082
                foot = Vector((far * math.cos(a), 0.092, far * math.sin(a)))
                head = Vector((near * math.cos(a), 0.092, near * math.sin(a)))
                t.tube(foot, head, 0.0115, WHEEL, 6)

    return draw


def carrying(t: Train, x: float, r: float, angle: float) -> None:
    """A pair of the smaller wheels, with fourteen spokes: the one under her cab and the three of her tender."""
    t.wheels(
        x,
        r,
        WHEEL,
        14,
        TYRE,
        TYRE,
        (0.066, 0.046),
        0.168,
        angle=angle,
        sides=60,
        dress=dress(t, r, 0.168, 0.092, False),
        thick=0.112,
        flare=0.05,
    )


def wheels(t: Train) -> None:
    """Her four big wheels coupled in front, with twenty-two spokes, and the smaller pair under the cab, with fourteen: ochre
    in thick black tyres, their hubs dark olive in the middle, a weight across from each crank and the heads of the screws
    that hold the tyres inside the rims."""

    for x in DRIVERS:
        t.wheels(
            x,
            DRIVER_R,
            WHEEL,
            22,
            TYRE,
            TYRE,
            (0.062, 0.042),
            0.195,
            crank=THROW,
            angle=CRANK,
            pin=0.16,
            sides=72,
            left=-90.0,
            skew=10.27,
            dress=dress(t, DRIVER_R, 0.195, 0.1, True),
            axle=x == DRIVERS[0],
            thick=0.112,
            flare=0.045,
        )
    carrying(t, TRAILER, TRAILER_R, 8.0)


FOOT = [
    (-4.2, 0.9),
    (-3.86, 0.86),
    (-3.5, 0.62),
    (-3.28, 0.44),
    (-3.1, 0.44),
    (-3.1, 0.9),
    (-2.826, 0.9),
    (-2.826, 0.44),
    (-2.64, 0.44),
    (-2.44, 0.6),
    (-2.2, 0.72),
    (-1.26, 0.72),
    (-0.98, 0.66),
    (-0.82, 0.62),
    (-0.665, 0.62),
    (-0.665, 1.15),
    (-0.385, 1.15),
    (-0.385, 0.62),
    (-0.23, 0.62),
    (-0.08, 0.66),
    (0.2, 0.72),
    (1.1, 0.72),
    (1.34, 0.66),
    (1.49, 0.62),
    (1.646, 0.62),
    (1.646, 1.15),
    (1.926, 1.15),
    (1.926, 0.62),
    (2.08, 0.62),
    (2.32, 0.7),
    (2.74, 0.8),
    (3.1, 0.9),
    (3.46, 0.94),
]
"""The lower edge of her frames, with the gaps her axles run in."""


def axlebox(t: Train, x: float, z: float) -> None:
    """The box an axle runs in, between its two horns, on the left frame."""
    low = z - 0.2
    t.box((x - 0.136, x + 0.136), (FRAME - 0.05, FRAME + 0.052), (low, z + 0.155), GEAR, 0.008)
    for way in (-1, 1):
        a, b = x + way * 0.138, x + way * 0.205
        t.box(
            tuple(sorted((a, b))),
            (FRAME + 0.028, FRAME + 0.05),
            (z - 0.36, z + 0.22),
            CLARET,
            0.006,
        )
        spots = [(x + way * 0.18, FRAME + 0.05, h) for h in (z - 0.31, z - 0.2, z + 0.08, z + 0.17)]
        t.bolts(spots, (0, 1, 0), CLARET.shaded(1.3), 0.014)
    t.box((x - 0.2, x + 0.2), (FRAME + 0.002, FRAME + 0.046), (z - 0.4, z - 0.352), GEAR, 0.005)


def underhung(t: Train, x: float, z: float, eye: float, reach: float) -> None:
    """A leaf spring under an axle's box, on the left, hung from the frame by its ends."""
    low = eye - 0.21
    leaf_spring(
        t, x, (0.576, 0.656), eye, reach, (low, low + 0.15), GEAR, leaves=9, leaf=0.0125, bends=6
    )
    t.tube((x, 0.616, low + 0.14), (x, 0.616, z - 0.19), 0.022, GEAR, 8)
    for way in (-1, 1):
        at = x + way * reach
        t.box((at - 0.022, at + 0.022), (0.6, 0.632), (eye - 0.03, eye + 0.2), GEAR, 0.004)


def frames(t: Train) -> None:
    """The two long plates her wheels stand outside of, the boxes and the springs of the axles, the guard irons before the
    leading wheels and what ties the plates together."""
    with t.both_sides():
        t.sheet(
            "side",
            [*FOOT, (3.46, 1.216), (-4.2, 1.216)],
            (FRAME, FRAME + 0.028),
            CLARET.shaded(0.8),
        )
        for x, z in ((DRIVERS[0], DRIVER_R), (DRIVERS[1], DRIVER_R), (TRAILER, TRAILER_R)):
            axlebox(t, x, z)
        # A leaf spring under the leading axle and another under the trailing one, coils under the cranked one.
        underhung(t, DRIVERS[0], DRIVER_R, 0.63, 0.44)
        underhung(t, TRAILER, TRAILER_R, 0.4, 0.46)
        for way in (-1, 1):
            x = DRIVERS[1] + way * 0.1
            t.tube((x, 0.616, 0.37), (x, 0.616, 0.63), 0.034, GEAR.shaded(0.6), 10)
            with t.fine():
                t.coil((x, 0.616, 0.375), (x, 0.616, 0.625), 0.042, 6, 0.011, GEAR.shaded(1.25))
                nut(t, (x, 0.616, 0.345), (0, 0, -1), GEAR, 0.022)
        t.box((DRIVERS[1] - 0.17, DRIVERS[1] + 0.17), (0.56, 0.67), (0.345, 0.372), GEAR, 0.005)
        # Before the leading wheels stand her guard irons.
        iron = [
            (2.97, 0.98),
            (3.08, 0.98),
            (3.0, 0.62),
            (2.985, 0.2),
            (3.01, 0.075),
            (2.92, 0.075),
            (2.875, 0.24),
            (2.89, 0.66),
        ]
        with t.moved(0, 0.69, 0.98, 6.5, "X"):
            t.sheet(
                "side",
                rounded([(u, h - 0.98) for u, h in iron], 0.05, 3),
                (0.0, 0.025),
                CRIMSON.shaded(0.85),
                bevel=0.004,
            )
            t.bolts(
                [(u, 0.025, h - 0.98) for u, h in ((3.0, 0.93), (3.05, 0.93), (3.0, 0.86))],
                (0, 1, 0),
                CRIMSON,
                0.014,
            )
        t.box((2.95, 3.1), (FRAME + 0.02, 0.7), (0.9, 1.05), DUSK, 0.006)
    for x, low in ((3.2, 0.92), (0.9, 0.76), (-0.98, 0.7), (-2.4, 0.74), (-3.55, 0.7)):
        t.box((x - 0.016, x + 0.016), (-FRAME, FRAME), (low, 1.21), DUSK)
    t.box((-4.2, -2.9), (-FRAME, FRAME), (0.98, 1.2), DULL)
    # The ash pan hangs under the fire between the frames.
    pan = []
    for h, a, b, w in (
        (0.76, -2.42, -1.16, 0.56),
        (0.42, -2.36, -1.22, 0.53),
        (0.33, -2.28, -1.3, 0.48),
    ):
        pan.append([(a, -w, h), (b, -w, h), (b, w, h), (a, w, h)])
    t.loft(pan, DULL.shaded(0.8))
    t.box((-2.42, -1.16), (-0.56, 0.56), (0.75, 1.24), DULL.shaded(0.7))


WEIGH = (0.665, 1.15)
"""Where the shaft that lifts the valves' links runs across, before the second axle."""
SLOPE = 1 / 11.5
"""How steeply her cylinders lie, so that the rods of the pistons clear the leading axle."""


def motion(t: Train) -> None:
    """What drives her, between the frames: two cylinders under the smokebox, their pistons' rods over the leading axle, the
    long rods to the cranks of the second one, and beside those the eccentrics and links that move her valves."""
    x, r, y = DRIVERS[1], DRIVER_R, 0.3
    pins = t.crank_axle(
        x, r, [(-y, 0.33, CRANK), (y, 0.33, CRANK - 90.0)], CLARET, 0.088, (0.2, 0.1)
    )
    level = lambda u: r + (u - x) * SLOPE
    lean = math.degrees(math.atan(SLOPE))
    back, front = 1.98, 2.74
    block = [
        (back, level(back) - 0.36),
        (front, level(front) - 0.36),
        (front, level(front) + 0.25),
        (back, level(back) + 0.25),
    ]
    t.sheet("side", rounded(block, 0.05, 3), (-FRAME, FRAME), SMOKY)
    for at in sorted(pins):
        px, pz = pins[at]
        cross = px + 1.9
        cz = level(cross)
        for face, way in ((back, -1), (front, 1)):
            cover = [(0, 0.25), (0.03, 0.245), (0.045, 0.2), (0.06, 0.1), (0.07, 0.0)]
            t.turned((face, at, level(face)), (face + way, at, level(face + way)), cover, GEAR, 20)
        t.tube((back, at, level(back)), (cross, at, cz), 0.036, BRIGHT.shaded(0.8), 10)
        with t.moved(cross, at, cz, -lean, "Y"):
            for h in (0.1, -0.1):
                t.box((-0.34, 0.6), (-0.045, 0.045), (h - 0.02, h + 0.02), RODS.shaded(0.8))
            t.box((-0.13, 0.13), (-0.055, 0.055), (-0.078, 0.078), CLARET, 0.008)
        s = 1 if at > 0 else -1
        t.rod((cross, cz), (px, pz), at - s * 0.035, CLARET.shaded(0.9), (0.08, 0.12), 0.1, 0.07)
        for k, bent in enumerate((112.0, 248.0)):
            q = s * (0.05 + 0.075 * k)
            a = math.radians((CRANK if at < 0 else CRANK - 90.0) + bent)
            ex, ez = x + 0.075 * math.cos(a), r + 0.075 * math.sin(a)
            t.turned((ex, q - 0.028, ez), (ex, 9, ez), [(0, 0.16), (0.056, 0.16)], CLARET, 20)
            tip = (0.42, q, 1.06 + (0.14 if k else -0.14))
            t.bar([(ex + 0.14, q, ez), tip], 0.024, 0.045, CLARET, (0, 0, 1))
        link = [(0.46 - 0.05 * a * a, 1.06 + 0.2 * a) for a in (-1.0, -0.5, 0.0, 0.5, 1.0)]
        t.sheet("side", ribbon_of(link, 0.07), tuple(sorted((s * 0.05, s * 0.12))), CLARET)
        t.tube((0.46, s * 0.09, 1.06), (2.2, s * 0.12, 0.9), 0.022, RODS.shaded(0.8), 8)
    # The shaft that lifts the links, with the arm the driver's long rod moves.
    t.tube((WEIGH[0], -0.6, WEIGH[1]), (WEIGH[0], 0.84, WEIGH[1]), 0.036, CLARET, 12)
    for y in (-0.16, 0.16):
        t.bar([(WEIGH[0], y, WEIGH[1]), (0.47, y, 1.24)], 0.022, 0.05, CLARET)


def rods(t: Train) -> None:
    """The claret coupling rods between their bright ends, square behind the pins and round before them, each pin with its
    collar and its nut."""
    for s in (-1, 1):
        turn = math.radians(CRANK if s < 0 else CRANK - 90.0)
        du, dv = THROW * math.cos(turn), THROW * math.sin(turn)
        near, far = 0.94, 0.992
        with side(t, s):
            z = DRIVER_R + dv
            back, front = DRIVERS[1] + du, DRIVERS[0] + du
            t.box(
                (back + 0.17, front - 0.17),
                (near + 0.004, far - 0.004),
                (z - 0.05, z + 0.05),
                CLARET.shaded(1.15),
                0.005,
            )
            for x, way in ((back, 1), (front, -1)):
                boss = [
                    *arc(x, z, 0.108, 32.0 if way > 0 else -148.0, 328.0 if way > 0 else 148.0, 24),
                    (x + way * 0.215, z - way * 0.053),
                    (x + way * 0.215, z + way * 0.053),
                ]
                t.sheet("side", boss, (near - 0.004, far + 0.004), RODS, bevel=0.006)
                t.turned((x, 0, z), (x, 1, z), [(0.8, 0.09), (near, 0.09)], RODS.shaded(0.7), 20)
                cap = [
                    (far, 0.078),
                    (far + 0.012, 0.076),
                    (far + 0.014, 0.066),
                    (far + 0.05, 0.064),
                    (far + 0.055, 0.056),
                ]
                t.turned((x, 0, z), (x, 1, z), cap, BRIGHT, 22)
                with t.fine():
                    t.turned(
                        (x, 0, z),
                        (x, 1, z),
                        [(far + 0.055, 0.03), (far + 0.07, 0.028), (far + 0.073, 0.02)],
                        BRIGHT,
                        14,
                    )
                    t.turned(
                        (x + way * 0.008, near + 0.026, z + 0.106),
                        (x + way * 0.008, near + 0.026, 9),
                        [(0, 0.026), (0.02, 0.026), (0.024, 0.017), (0.036, 0.016), (0.038, 0.0)],
                        RODS,
                        12,
                    )
                    for u in (0.142, 0.19):
                        t.bolts(
                            [(x + way * u, far + 0.004, z)], (0, 1, 0), BRIGHT.shaded(0.8), 0.013
                        )


HANGERS = (
    (-1.553, 0.784, -1.47, 1),
    (0.535, 0.81, 0.508, 1),
    (0.657, 0.81, 0.765, 0),
    (2.868, 0.784, 2.77, 0),
)
"""Her brakes: where each hanger swings from and how high, where its foot is, and which big wheel its block presses."""


def brakes(t: Train) -> None:
    """A block before and one behind each coupled wheel on its hanger, and outside the wheels the rods that pull their feet
    together, with the pipes that sand the rails."""
    low = 0.325
    with t.both_sides():
        for top, high, foot, k in HANGERS:
            x = DRIVERS[k]
            way = 1 if top > x else -1
            hang = [(top, 0.99), (top, high), (top * 0.45 + foot * 0.55, 0.56), (foot, low)]
            for y in (0.765, 0.835):
                shape = ribbon_wide(hang, (0.13, 0.115, 0.07, 0.062))
                t.sheet("side", shape, (y - 0.007, y + 0.007), GEAR.shaded(0.85), bevel=0.002)
            middle = 180.0 - 24.0 if way < 0 else -24.0
            angle = lambda a, m=middle, w=way: m + a if w > 0 else m + 48.0 - a
            shoe = [
                *arc(x, DRIVER_R, DRIVER_R + 0.012, angle(-13), angle(13), 7),
                *arc(x, DRIVER_R, DRIVER_R + 0.085, angle(11), angle(-11), 5),
            ]
            t.sheet("side", shoe, (0.69, 0.81), BLOCKS, bevel=0.006)
            nut_at = [(top, high), (foot, low)]
            for u, h in nut_at:
                t.turned(
                    (u, 0.75, h), (u, 9, h), [(0, 0.03), (0.1, 0.03), (0.106, 0.022)], WORN, 12
                )
            with t.fine():
                t.turned(
                    (top, 0.842, high),
                    (top, 9, high),
                    [(0, 0.052), (0.004, 0.052), (0.008, 0.046)],
                    GEAR,
                    18,
                )
            t.tube((top, FRAME, 0.99), (top, 0.86, 0.99), 0.035, GEAR, 10)
        for a, b in ((-1.47, 0.508), (0.765, 2.77)):
            t.box(
                (a - 0.02, b + 0.02),
                (0.985, 1.0),
                (low - 0.022, low + 0.022),
                GEAR.shaded(1.1),
                0.003,
            )
            for u, inner in ((a, a < 0), (b, b > 1)):
                bright = GEAR.shaded(1.2) if inner else WORN
                t.tube((u, 0.74, low), (u, 1.012, low), 0.024, bright, 12)
                with t.fine():
                    nut(t, (u, 1.012, low), (0, 1, 0), WORN, 0.021)
                    out = 1 if u in (b, 0.508) else -1
                    if inner:
                        t.tube(
                            (u, 0.992, low),
                            (u + (0.13 if u > 1 else -0.13), 0.992, low),
                            0.014,
                            WORN,
                            8,
                        )
                        nut(
                            t,
                            (u + (0.075 if u > 1 else -0.075), 0.992, low),
                            (1 if u > 1 else -1, 0, 0),
                            WORN,
                            0.018,
                        )
                    else:
                        fork = rect(u - 0.075, u + 0.075, low - 0.052, low + 0.04, 0.025, 3)
                        t.sheet("side", fork, (1.0, 1.01), WORN, bevel=0.002)
                        for d in (-0.05, 0.05):
                            t.turned(
                                (u + d, 1.0102, low),
                                (u + d, 9, low),
                                [(0, 0.01), (0.0006, 0.01)],
                                SOOT,
                                8,
                            )
                        clip = [
                            (u + 0.03 * out, 1.0, low - 0.05),
                            (u + 0.036 * out, 1.0, low - 0.085),
                            (u + 0.015 * out, 1.0, low - 0.105),
                        ]
                        t.pipe(clip, 0.006, WORN, 6, 0.01)
        # A pipe before the leading wheel lets sand down on the rail, and another before the second one.
        for top, foot in ((2.94, 2.72), (0.6, 0.44)):
            line = [
                (top, 0.79, 1.2),
                (top, 0.79, 0.5),
                (foot + 0.1, 0.76, 0.16),
                (foot, 0.755, 0.065),
            ]
            t.pipe([Vector(p) for p in line], 0.02, GEAR, 8, 0.12)


def ribbon_wide(line: Outline, widths: Sequence[float]) -> Outline:
    """The outline of a hanger, as wide at each of its points as said, its ends round."""
    spots = [Vector(p) for p in line]
    one, other = [], []
    for i, (p, wide) in enumerate(zip(spots, widths, strict=True)):
        way = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
        across = Vector((-way.y, way.x)) * wide / 2
        one.append(tuple(p + across))
        other.append(tuple(p - across))
    last = (spots[-1] - spots[-2]).normalized() * widths[-1] * 0.55
    tip = [tuple(spots[-1] + last + Vector((-last.y, last.x)) * k) for k in (0.45, -0.45)]
    return one + tip + other[::-1]


# The running plate and what stands on it


def striped(
    t: Train,
    line: Outline,
    at: float,
    stripes: Sequence[tuple[float, float, Paint]],
    ground: Paint,
    share: float = 1.0,
) -> None:
    """Stripes painted side by side along an open line on both her sides, each from so far to the left of its way to so far.
    From afar they are one band at least as wide as a pixel is there, as dark as they are together."""

    def lay(a: float, b: float, up: float, paint: Paint) -> None:
        one, two = moved_aside(line, a), moved_aside(line, b)
        for i in range(len(line) - 1):
            ring = (one[i], one[i + 1], two[i + 1], two[i])
            t.face([(u, at + up, v) for u, v in ring], paint, (0, 1, 0))

    a, b = stripes[0][0], stripes[-1][1]
    wide = sum(q - p for p, q, _ in stripes)
    mean = Paint(tuple(sum(c.rgb[k] * (q - p) for p, q, c in stripes) / wide for k in range(3)))
    reach = max(wide, 0.055)
    with t.both_sides():
        lay(a + 0.0006, a + reach - 0.0006, 0.0008, ground.towards(mean, share * wide / reach))
        with t.fine():
            if reach > wide:
                lay(b - 0.001, a + reach + 0.002, 0.0016, ground)
            for p, q, paint in stripes:
                lay(p, q, 0.0024, paint)


HEM = [
    (-4.246, 0.835),
    (-3.959, 0.835),
    (-4.004, 0.845),
    (-4.045, 0.872),
    (-4.069, 0.905),
    (-4.08, 0.95),
    (-4.08, 1.0),
    (-4.066, 1.041),
    (-4.036, 1.074),
    (-3.995, 1.094),
    (-3.934, VALANCE),
    (3.351, VALANCE),
    (3.4, 1.094),
    (3.434, 1.071),
    (3.453, 1.038),
    (3.464, 0.998),
    (3.474, 0.962),
    (3.492, 0.936),
    (3.516, 0.921),
    (3.545, 0.915),
    (3.569, 0.915),
]
"""The foot of her valance from behind forward, which drops at both ends to the beams."""


STRIPES = [
    (0.0, 0.010, INK),
    (0.010, 0.0205, YELLOW),
    (0.0205, 0.0345, INK),
    (0.0345, 0.0385, SCARLET),
]
"""What runs along the foot of a valance, from its edge up."""


def valances(t: Train, hem: Outline, ends: tuple[float, float], line: Outline) -> None:
    """The crimson plates that hang under the edges of a running plate, with their lines along the foot."""
    out = EDGE - 0.006
    rear, fore = ends
    with t.both_sides():
        with t.fine():
            t.box(
                (rear, fore - 0.002),
                (EDGE, EDGE + 0.0008),
                (PLATE - 0.0145, PLATE - 0.003),
                Paint((104, 104, 102)),
            )
        t.sheet(
            "side",
            [*hem, (fore, PLATE - 0.016), (rear, PLATE - 0.016)],
            (out - 0.012, out),
            CRIMSON,
        )
    striped(t, line, out, STRIPES, CRIMSON)
    head = [(fore, PLATE - 0.0232), (rear, PLATE - 0.0232)]
    with t.fine():
        for s in (-1, 1):
            t.lining("left" if s > 0 else "right", s * out, head, 0.014, INK, False, 0.0022)
        with t.both_sides():
            for x, way, low in ((rear, -1, hem[0][1]), (fore, 1, hem[-1][1])):
                up = PLATE - 0.016
                t.face(
                    [(x, out, low), (x, out + 0.0026, low), (x, out + 0.0026, up), (x, out, up)],
                    CRIMSON,
                    (way, 0, 0),
                )


def step(t: Train, x0: float, x1: float) -> None:
    """The upper step, which hangs from the valance's drop on a black angle."""
    out = EDGE - 0.006
    with t.both_sides():
        t.box((x0, x1), (out - 0.016, out + 0.004), (0.765, 0.836), JET)
        t.box((x0, x1), (out, 1.335), (0.747, 0.765), DULL, 0.003)
        with t.faint(DULL, 0.3):
            t.box((x0 + 0.006, x1 - 0.006), (out + 0.02, 1.33), (0.765, 0.7675), TREAD)
        t.box((x0, x1), (1.327, 1.335), (0.747, 0.782), WORN)
        with t.fine():
            t.bolts(
                [(u, out + 0.004, 0.803) for u in (x0 + 0.05, x1 - 0.05)], (0, 1, 0), JET, 0.013
            )


def running_plate(t: Train) -> None:
    """The plate all along her with the motion open between the frames, the crimson valance under its edge, lined in yellow,
    the steps behind and the pump's fat pipe along under it."""
    hole = rect(-1.1, 1.93, -0.57, 0.57)
    t.sheet("top", rect(*ENDS, -EDGE, EDGE), (PLATE - 0.016, PLATE), DECK, [hole])
    out = EDGE - 0.006
    valances(
        t, [(ENDS[0], 0.835), *HEM[1:]], ENDS, [(ENDS[0], PLATE - 0.03), (ENDS[0], 0.836), *HEM[1:]]
    )
    step(t, ENDS[0], -3.974)
    with t.fine():
        for name, s in (("left", 1), ("right", -1)):
            t.lettering("B’TON", name, s * out, (3.35, 1.172), 0.034, GILT, "roman", depth=0.003)
    # The steam the pump has used goes off along under the valance.
    fat = [(-4.2, -1.0, 1.052), (-1.23, -1.0, 1.052), (-1.13, -0.93, 1.052), (-1.13, -0.62, 1.052)]
    t.pipe([Vector(p) for p in fat], 0.037, GEAR, 14, 0.08)
    with t.fine():
        for x in (-3.98, -2.2, -1.62):
            t.box((x - 0.015, x + 0.015), (-1.04, -0.96), (1.01, 1.2), GEAR.shaded(0.8), 0.003)


def hump(x: float, half: float, high: float, base: float, n: int = 16) -> Outline:
    """A wave of a line over a crank's pin at the top of its turn."""
    spots = [2 * k / n - 1 for k in range(n + 1)]
    return [(x + half * k, base + high * math.cos(math.pi / 2 * k) ** 2) for k in spots]


def bell(x: float, z: float, r: float, angle: float, out: float = 0.15, n: int = 5) -> Outline:
    """How the edge of a splasher leaves its round and runs out over the plate."""
    a = math.radians(angle)
    p = Vector((x + r * math.cos(a), z + r * math.sin(a)))
    way = Vector((math.sin(a), -math.cos(a))) if angle < 90 else Vector((-math.sin(a), math.cos(a)))
    q = p + way * (p.y - PLATE) / -way.y
    e = Vector((q.x + (out if angle < 90 else -out), PLATE))
    steps = [k / n for k in range(1, n + 1)]
    return [tuple(p * (1 - k) ** 2 + q * 2 * k * (1 - k) + e * k * k) for k in steps]


ROUNDS = ((DRIVERS[0], 1.005, 1.05), (DRIVERS[1], 1.0, 1.06))
"""The rounds of her two splashers a side."""
PANELS = ((1.741, 1.083, 0.892), (DRIVERS[1], 1.0, 0.965))
"""And those of the ochre panels on them."""


def splash(k: int, out: float = 0.0) -> Outline:
    """The outline of a splasher, `out` metres bigger than it is, from its foot in front to its foot behind."""
    x, z, r = ROUNDS[k]
    r += out
    if k == 0:
        front = [(SMOKEBOX[1], PLATE), (SMOKEBOX[1], SANDBOX + out)]
        return [*front, *arc(x, z, r, 90.0, 159.0, 18), *bell(x, z, r, 159.0)]
    return [*bell(x, z, r, 21.0, 0.11)[::-1], *arc(x, z, r, 21.0, 159.0, 34), *bell(x, z, r, 159.0)]


def splashers(t: Train) -> None:
    """The boxes over her coupled wheels, black on top and olive in front round their ochre panels, the front ones running on
    into the sandboxes; and the wave over each crank's pin before them."""
    foot = 1.357
    with t.both_sides():
        for k in range(2):
            t.sheet("side", splash(k), (0.58, FACE), OLIVE, edge=JET)
            with t.fine():
                line = splash(k)[1:] if k == 0 else splash(k)
                for a, b in pairwise(line):
                    ring = [(a[0], FACE - 0.012, a[1]), (b[0], FACE - 0.012, b[1])]
                    up = Vector((a[1] - b[1], b[0] - a[0])).normalized() * -0.004
                    high = [
                        (p[0] + up.x, y, p[1] + up.y)
                        for y in (FACE - 0.012, FACE + 0.003)
                        for p in (a, b)
                    ]
                    t.face([high[0], high[1], high[3], high[2]], SMOKY.shaded(1.5), (up.x, 0, up.y))
                    low = [(b[0], FACE + 0.003, b[1]), (a[0], FACE + 0.003, a[1])]
                    t.face([high[2], high[3], *low], OLIVE, (0, 1, 0))
                    t.face([*ring, high[1], high[0]], SMOKY, (0, -1, 0))
                    t.face([*low, (a[0], FACE, a[1]), (b[0], FACE, b[1])], SMOKY, (-up.x, 0, -up.y))
            x, z, r = PANELS[k]
            lean = math.degrees(math.asin((foot - z) / r))
            wave = hump(DRIVERS[k], 0.4, 0.098, foot)
            ochre = [*arc(x, z, r, lean, 180.0 - lean, 34), *wave]
            framed(t, "left", FACE, rings(ochre))
            # The wave stands out in front.
            cover = hump(DRIVERS[k], 0.46, 0.17, PLATE)
            t.sheet("side", cover, (FACE - 0.02, 1.045), OLIVE, edge=JET)
            with t.fine():
                t.lining(
                    "left",
                    1.045,
                    [(u, v - 0.004) for u, v in cover[1:-1]],
                    0.007,
                    SMOKY.shaded(1.5),
                    False,
                    0.0016,
                )
        corner = [*arc(1.623, 0.907, 1.207, 26.4, 62.9, 12), (2.723, 1.984)]
        corner[0] = (2.723, 1.444)
        framed(t, "left", FACE, rings(corner, {len(corner) - 1: 0.031}))
        # The lid of the sandbox beside the smokebox.
        lid = [
            (0, 0.075),
            (0.016, 0.075),
            (0.018, 0.064),
            (0.03, 0.064),
            (0.036, 0.055),
            (0.04, 0.016),
            (0.056, 0.02),
            (0.062, 0.01),
        ]
        t.turned((2.56, 0.8, SANDBOX), (2.56, 0.8, 9), [*lid, (0.062, 0.0)], SMOKY, 24)
    name(t)
    works_plates(t)


def works_plates(t: Train) -> None:
    """The small brass plate on each front splasher that says where and when she was built, an oval drawn to a point at both
    ends inside a raised edge."""
    x, z = DRIVERS[0], 1.724
    half, high = 0.081, 0.051
    big = (half * half + high * high) / 2 / high

    def oval(d: float, n: int = 11) -> Outline:
        r = big - d
        turn = math.acos((big - high) / r)
        ends = [
            (r * math.sin(a), r * math.cos(a) - big + high)
            for a in (turn - 2 * turn * k / n for k in range(n + 1))
        ]
        return [(x + u, z + v) for u, v in [*ends[1:], *[(-u, -v) for u, v in ends[1:]]]]

    for side_, s in (("left", 1), ("right", -1)):
        y = lambda a, b, s=s: tuple(sorted((s * (FACE + a), s * (FACE + b))))
        t.sheet("side", oval(0.0), y(0.0, 0.0085), OLD_BRASS, bevel=0.0015)
        with t.fine():
            t.sheet("side", oval(0.001), y(0.0084, 0.0115), BRASS, [oval(0.0075)], bevel=0.0012)
            t.sheet("side", oval(0.0085), y(0.0085, 0.0089), OLD_BRASS.shaded(0.92))
            for words, up, tall, long in (
                ("BRIGHTON", 0.0245, 0.0145, 0.066),
                ("1882", 0.0, 0.021, 0.056),
                ("WORKS", -0.0245, 0.0145, 0.05),
            ):
                t.lettering(
                    words,
                    side_,
                    s * (FACE + 0.0088),
                    (x, z + up),
                    tall,
                    DUSK,
                    "block",
                    length=long,
                    depth=0.0012,
                    curves=2,
                )


def name(t: Train) -> None:
    """GLADSTONE round the rear splashers, in gilt with red and green in the thickness of its letters and a shadow under it."""
    x, z, _ = ROUNDS[1]
    high, foot, step = 0.125, 0.715, 11.5
    word = "GLADSTONE"
    for side_, s in (("left", 1), ("right", -1)):
        for k, letter in enumerate(word):
            turn = step * ((len(word) - 1) / 2 - k)
            a = math.radians(90.0 + (turn if s < 0 else -turn))
            r = foot + high / 2
            u, v = x + r * math.cos(a), z + r * math.sin(a)
            reading = 1 if s < 0 else -1
            up = Vector((math.cos(a), math.sin(a)))
            along = Vector((up.y, -up.x)) * reading

            def put(
                right: float,
                down: float,
                paint: Paint,
                depth: float,
                u=u,
                v=v,
                up=up,
                along=along,
                turn=turn,
                letter=letter,
                side_=side_,
                s=s,
            ) -> None:
                p = Vector((u, v)) + along * right * high - up * down * high
                t.lettering(
                    letter,
                    side_,
                    s * FACE,
                    (p.x, p.y),
                    high,
                    paint,
                    "block",
                    depth=depth,
                    turn=turn,
                    bold=0.01,
                )

            with t.faint(OCHRE, 0.25):
                put(0, 0, GILT, 0.0058)
            with t.fine():
                put(0.1, 0.12, INK, 0.0018)
                put(0.065, 0.03, SCARLET, 0.003)
                put(0.02, 0.085, VERDIGRIS, 0.0042)


# Her boiler and what stands on it


def clad(out: float = 0.0, foot: float = PLATE) -> list[tuple[float, float]]:
    """Her firebox seen from in front, `out` metres bigger than it is, from its foot on the right over to that on the left."""
    middle, r = BOILER
    r += out
    return [
        (-r, foot),
        *(
            (-r * math.cos(a), middle + r * math.sin(a))
            for a in (math.pi * k / 24 for k in range(25))
        ),
        (r, foot),
    ]


def flank(x: float, z: float) -> float:
    """How far out from her middle the boiler's clothing is at a height below the boiler's own. Before the firebox, whose
    sides are upright, it draws in little by little to the round of the boiler."""
    middle, r = BOILER
    drop = max(0.0, middle - z)
    bow = math.sqrt(max(0.0, r * r - drop * drop))
    k = min(1.0, max(0.0, (-0.72 - x) / (-0.72 - THROAT)))
    return bow + (r - bow) * k * k * (3 - 2 * k)


def clothing(t: Train) -> None:
    """The boiler's clothing over the rear splashers, between the upright sides of the firebox and the round boiler, and the
    ochre moulding that hides its edge along the tops of all four splashers."""
    middle, r = BOILER
    x, z, big = ROUNDS[1]
    us = [THROAT + (-0.72 - THROAT) * k / 8 for k in range(9)]
    with t.both_sides():
        for a, b in pairwise(us):
            for one, two in pairwise(math.radians(7.5 * k) for k in range(13)):
                ring = [
                    (u, r * math.sin(c), middle + r * math.cos(c))
                    for u, c in ((a, one), (b, one), (b, two), (a, two))
                ]
                t.face(ring, OCHRE, (0, math.sin(one + two), 1))
            for k in range(9):
                spots = []
                for u in (a, b):
                    foot = z + math.sqrt(big * big - (u - x) ** 2) - 0.02
                    for j in (k, k + 1):
                        h = max(foot, middle - r * math.sin(math.radians(7.5 * j)))
                        spots.append((u, flank(u, h), h))
                one, two, three, four = spots
                if abs(one[2] - two[2]) + abs(three[2] - four[2]) > 1e-4:
                    ring = [
                        p
                        for i, p in enumerate((one, three, four, two))
                        if i == 0 or p != (one, three, four, two)[i - 1]
                    ]
                    t.face(ring, OCHRE, (0, 1, -0.2))
        for k, front, fade, end in (
            (0, 90.0, (112.0, 131.0), 131.0),
            (1, 56.0, (56.0, 76.0), 159.0),
        ):
            x, z, big = ROUNDS[k]
            n = 26 if k else 10
            line = [
                (
                    x + big * math.cos(a),
                    z + big * math.sin(a),
                    math.cos(a),
                    math.sin(a),
                    math.degrees(a),
                )
                for a in (math.radians(front + (end - front) * i / n) for i in range(n + 1))
            ]
            if k == 0:
                line = [(SMOKEBOX[0] + 0.004, z + big, 0.0, 1.0, 90.0), *line]
            else:
                tail = [line[-1][:2], *bell(x, z, big, 159.0)]
                for (u0, v0), (u, v) in pairwise(tail):
                    way = Vector((u - u0, v - v0)).normalized()
                    line.append((u, v, way.y, -way.x, 159.0))
            sections, grooves = [], [[], []]
            for u, v, nx, nz, turn in line:
                size = 1.0
                if fade[1] < 120.0:
                    size = min(1.0, max(0.02, (turn - fade[0]) / (fade[1] - fade[0])))
                elif turn > fade[0]:
                    size = max(0.02, (fade[1] - turn) / (fade[1] - fade[0]))
                size = math.sin(size * math.pi / 2)
                y = flank(u, v)
                shape = [
                    (-0.006, -0.03),
                    (-0.006, 0.05),
                    (0.008, 0.05),
                    (0.014, 0.0445),
                    (0.018, 0.034),
                    (0.027, 0.02),
                    (0.04, 0.0105),
                    (0.05, 0.006),
                    (0.053, -0.006),
                    (0.05, -0.03),
                ]
                place = lambda h, w, u=u, v=v, nx=nx, nz=nz, y=y, size=size: (
                    u + nx * h * size,
                    y + w * (size if w > 0 else 1.0),
                    v + nz * h * size,
                )
                sections.append([place(h, w) for h, w in shape])
                for groove, (h, w) in zip(
                    grooves, ((0.0165, 0.0405), (0.034, 0.0155)), strict=True
                ):
                    groove.append((place(h - 0.002, w + 0.002), place(h + 0.0015, w - 0.0015)))
            t.loft(sections, OCHRE)
            with t.fine():
                for groove in grooves:
                    for (a, b), (c, d) in pairwise(groove):
                        lift = Vector((0, 0.0012, 0.0012))
                        t.face(
                            [Vector(q) + lift for q in (a, c, d, b)],
                            OCHRE.shaded(0.62),
                            (0, 0.7, 0.7),
                        )


STRAP = (
    (-0.0815, -0.0745, CREAM),
    (-0.0745, -0.028, OLIVE),
    (-0.028, -0.021, RED),
    (-0.021, 0.021, JET),
    (0.021, 0.028, RED),
    (0.028, 0.0745, OLIVE),
    (0.0745, 0.0815, CREAM),
)
"""How a band round her boiler is painted, across it."""
FOREMOST = (
    (-0.072, -0.065, CREAM),
    (-0.065, -0.028, OLIVE),
    (-0.028, -0.021, RED),
    (-0.021, 0.019, JET),
    (0.019, 0.026, RED),
)
"""And the one beside the smokebox."""
BANDED = Paint((70, 60, 48), "gloss")
"""What those stripes run together into from afar."""


def band(t: Train, x: float, box: bool = False) -> None:
    """A band round the boiler or, further back, over the firebox and down both its sides. The foremost ends at the
    smokebox."""
    middle, r = BOILER
    strap = FOREMOST if x == BANDS[-1] else STRAP

    def hoop(a: float, b: float, up: float, paint: Paint) -> None:
        if not box:
            t.turned(
                (x + a, 0, middle),
                (x + 9, 0, middle),
                [(0.0, r + up), (b - a, r + up)],
                paint,
                48,
                caps=False,
            )
            return
        for p, q in pairwise(clad(up)):
            ring = [(x + a, *p), (x + b, *p), (x + b, *q), (x + a, *q)]
            t.face(ring, paint, (0, p[0] + q[0], max(0.0, p[1] + q[1] - 2 * middle)))

    hoop(strap[0][0], strap[-1][1], 0.0012, BANDED)
    with t.fine():
        for a, b, paint in strap:
            hoop(a, b, 0.0055 if paint is JET else 0.0026, paint)
        # The iron strap is drawn tight by a clip low on each side.
        for s in (-1, 1):
            turn = math.radians(112.0)
            y, z = (r + 0.0055) * math.sin(turn), middle + (r + 0.0055) * math.cos(turn)
            if box:
                y, z = r + 0.0055, 1.42
            with t.moved(x, s * y, z, s * (90.0 - 112.0) if not box else 0.0, "X"):
                t.box((-0.017, 0.017), (-0.004, 0.006), (-0.034, 0.034), JET, 0.002)
                t.bolts([(0, s * 0.005, h) for h in (-0.018, 0.018)], (0, s, 0), WORN, 0.008)


SIDE = [
    (-2.412, PLATE),
    (-2.495, 1.313),
    (-2.556, 1.36),
    (-2.64, 1.404),
    (-2.73, 1.448),
    (-2.805, 1.512),
    (-2.853, 1.597),
    (-2.87, 1.7),
    (CAB[1], 1.82),
]
"""How the edge of the cab's side runs up from the plate, sweeping forward at its foot, and the plate before the driver too."""
SWEEP = [
    (-2.246, PLATE),
    (-2.305, 1.297),
    (-2.395, 1.37),
    (-2.5, 1.447),
    (-2.6, 1.503),
    (-2.69, 1.556),
    (-2.747, 1.622),
    (-2.774, 1.7),
    (-2.786, 1.8),
    (-2.792, 1.95),
    (-2.794, 2.12),
    (-2.794, 2.255),
]
"""The edge of the firebox's ochre before it."""


def boiler(t: Train) -> None:
    """The boiler in its ochre clothing with three bands, and the firebox behind it with straight sides down to the plate."""
    middle, r = BOILER
    cuts = [
        (THROAT, r - 0.005),
        (-0.7205, r - 0.005),
        *((x, r) for x in (-0.72, -0.3, 0.4, 1.0, 1.5, SMOKEBOX[0])),
    ]
    t.turned(
        (THROAT, 0, middle),
        (9, 0, middle),
        [(x - THROAT, big) for x, big in cuts],
        OCHRE,
        48,
        caps=False,
    )
    t.loft([[(x, *p) for p in clad()] for x in (CAB[1] + 0.01, -2.2, THROAT)], OCHRE)
    for x in BANDS[1:]:
        band(t, x)
    band(t, BANDS[0], True)
    # The end of the clothing behind the smokebox, which is a little smaller.
    t.turned(
        (SMOKEBOX[0] - 0.003, 0, middle),
        (9, 0, middle),
        [(0, r + 0.0054), (0.004, r + 0.0054), (0.004, 0.6)],
        JET,
        48,
        caps=False,
    )
    # Before the cab lines like a panel's run over the top and down along the sweep of the cab's sides, and olive on to it.
    red, black, cream = LINES
    half = [(0.0, cream, CREAM), (cream, black, INK), (black, red, RED), (red, 0.08, OLIVE)]
    path = smooth(SWEEP, 3)
    behind = strung(
        [Vector(p) for p in moved_aside([*smooth(SIDE, 3), (CAB[1], SWEEP[-1][1])], 0.004)], 0.02
    )
    behind = [behind[round((len(behind) - 1) * k / (len(path) - 1))] for k in range(len(path))]
    edges = [*(moved_aside(path, a) for a, _, _ in half), behind]
    with t.both_sides():
        for (one, two), (_, _, paint) in zip(pairwise(edges), half, strict=True):
            fine = t.fine() if paint is not OLIVE else nullcontext()
            with fine:
                for i in range(len(path) - 1):
                    ring = (one[i], one[i + 1], two[i + 1], two[i])
                    t.face([(p[0], r + 0.0024, p[1]) for p in ring], paint, (0, 1, 0))
        dark = INK.towards(CREAM, 0.16).towards(RED, 0.14)
        for i in range(len(path) - 1):
            ring = (edges[0][i], edges[0][i + 1], edges[3][i + 1], edges[3][i])
            t.face([(p[0], r + 0.0012, p[1]) for p in ring], dark, (0, 1, 0))
    x = SWEEP[-1][0]
    over = lambda a, b, up, paint: t.turned(
        (x - b, 0, middle),
        (x + 9, 0, middle),
        [(0.0, r + up), (b - a, r + up)],
        paint,
        24,
        caps=False,
        start=-90.0,
        sweep=180.0,
    )
    over(0.0, 0.08, 0.0012, BANDED)
    with t.fine():
        for a, b, paint in half:
            over(a, b, 0.0026, paint)
    with t.both_sides():
        # An angle with rivets holds the clothing's foot down on the plate.
        end = -1.672
        t.box((-2.39, end), (r - 0.01, r + 0.045), (PLATE, PLATE + 0.012), SMOKY)
        t.box((-2.39, end), (r - 0.01, r + 0.01), (PLATE, PLATE + 0.05), SMOKY)
        heads(
            t,
            spaced((-2.35, r + 0.03, PLATE + 0.012), (end - 0.04, r + 0.03, PLATE + 0.012), 0.058),
            (0, 0, 1),
            SMOKY.shaded(1.3),
            0.011,
        )


def smoke_front(out: float = 0.0) -> Outline:
    """Her smokebox seen from in front, one plate from the round top out over the sandboxes: (y, z) up one side and down the
    other."""
    middle, r = DRUM
    side_ = [
        (0.893, PLATE),
        (0.893, SANDBOX),
        *smooth(
            [
                (0.89, 2.056),
                (0.866, 2.068),
                (0.838, 2.092),
                (0.81, 2.125),
                (0.783, 2.165),
                (0.758, 2.215),
                (0.738, 2.27),
            ],
            2,
        ),
    ]
    turn = math.radians(5.0)
    top = [
        (r * math.cos(a), middle + r * math.sin(a))
        for a in (turn + (math.pi / 2 - turn) * k / 15 for k in range(16))
    ]
    half = [
        (u + (out if u > 0.01 else 0.0), v + (out if v > SANDBOX else 0.0))
        for u, v in [*side_, *top]
    ]
    return half + [(-u, v) for u, v in half[-2::-1]]


def smokebox(t: Train) -> None:
    """The smokebox, black and flat in front, with its dished door on two long straps, the rail bent round over it, a lamp's
    irons, the taps low on both sides and the curved cover before its foot."""
    x0, x1 = SMOKEBOX
    middle, r = DRUM
    drum = [(0.655, PLATE), *arc(0.0, middle, r, -22.5, 202.5, 30), (-0.655, PLATE)]
    t.loft([[(x, *p) for p in drum] for x in (x0, 2.4, x1 - 0.02)], JET)
    t.sheet("front", smoke_front(), (x1 - 0.026, x1), JET, bevel=0.005)
    with t.fine():
        # Rivets hold the drum to the ring behind her front plate.
        spots = [math.radians(-4.0 + 188.0 * k / 40) for k in range(41)]
        rim = [
            (x1 - 0.062, (r - 0.0015) * math.cos(a), middle + (r - 0.0015) * math.sin(a))
            for a in spots
        ]
        for p in rim:
            t.bolts([p], (0, p[1], p[2] - middle), JET.shaded(1.5), 0.0085)
    # The door.
    z, big = 2.27, 0.565
    dish = [
        (0.0, big + 0.018),
        (0.01, big + 0.016),
        (0.0115, big + 0.002),
        (0.022, big),
        (0.034, big - 0.016),
    ]
    dish += [
        (0.034 + 0.062 * math.sin(a), (big - 0.02) * math.cos(a))
        for a in (math.pi / 2 * k / 7 for k in range(1, 8))
    ]
    t.turned((x1, 0, z), (9, 0, z), dish, JET, 56, caps=False)

    def out(y: float, h: float) -> float:
        """How far the door stands out there."""
        far = min(1.0, math.hypot(y, h - z) / (big - 0.02))
        return x1 + 0.034 + 0.062 * math.sqrt(1.0 - far * far)

    for h in (z + 0.18, z - 0.18):
        spots = [0.11 + (0.54 - 0.11) * k / 6 for k in range(7)]
        line = [(out(y, h) + 0.012, y) for y in spots] + [(x1 + 0.052, 0.585)]
        with t.faint(JET, 0.35, 0.002):
            for (a, p), (b, q) in pairwise(line):
                ring = [(a, p, h - 0.028), (b, q, h - 0.028), (b, q, h + 0.028), (a, p, h + 0.028)]
                t.face(ring, WORN, (1, 0, 0))
                for v, up in ((h + 0.028, 1), (h - 0.028, -1)):
                    t.face(
                        [(a, p, v), (b, q, v), (b - 0.02, q, v), (a - 0.02, p, v)],
                        WORN.shaded(0.8),
                        (0, 0, up),
                    )
        with t.fine():
            t.face(
                [(line[0][0], 0.11, h + v) for v in (-0.028, 0.028)]
                + [(line[0][0] - 0.02, 0.11, h + v) for v in (0.028, -0.028)],
                WORN.shaded(0.8),
                (0, -1, 0),
            )
            for y in (0.16, 0.33, 0.49):
                t.bolts([(out(y, h) + 0.012, y, h)], (1, 0, 0), WORN, 0.012)
            t.tube((x1 + 0.045, 0.602, h - 0.04), (x1 + 0.045, 0.602, h + 0.04), 0.024, WORN, 12)
    with t.faint(JET, 0.4, 0.002):
        t.tube((x1 + 0.045, 0.602, z - 0.25), (x1 + 0.045, 0.602, z + 0.25), 0.017, WORN, 12)
    with t.fine():
        for h in (z - 0.27, z + 0.27):
            t.turned(
                (x1, 0.602, h),
                (9, 0.602, h),
                [(0, 0.028), (0.008, 0.028), (0.01, 0.016), (0.045, 0.016)],
                WORN,
                12,
            )
            t.ball((x1 + 0.047, 0.602, h), 0.024, WORN, 12)
        # Two handles one over the other on the spindle that holds it shut.
        at = out(0, z)
        t.turned(
            (at, 0, z),
            (9, 0, z),
            [
                (-0.004, 0.062),
                (0.01, 0.06),
                (0.016, 0.036),
                (0.05, 0.03),
                (0.054, 0.02),
                (0.1, 0.018),
                (0.104, 0.0),
            ],
            WORN,
            20,
        )
        for reach, a, push in ((0.17, 172.0, 0.03), (0.2, 268.0, 0.075)):
            tip = Vector(
                (
                    at + push,
                    reach * math.cos(math.radians(a)),
                    z + reach * math.sin(math.radians(a)),
                )
            )
            t.turned((at + push - 0.014, 0, z), (9, 0, z), [(0, 0.028), (0.028, 0.028)], WORN, 14)
            t.turned(
                (at + push, 0, z),
                tip,
                [(0.0, 0.013), (0.6 * reach, 0.01), (reach, 0.015), (reach + 0.012, 0.0)],
                WORN,
                10,
            )
    # The rail over the door, bent as it is, on two knobs, its ends drawn out thin.
    rail = [
        (x1 + 0.06, 0.625 * math.cos(a), DRUM[0] + 0.625 * math.sin(a))
        for a in (math.radians(34 + 112 * k / 20) for k in range(21))
    ]
    with t.faint(JET, 0.45, 0.0015):
        t.pipe(rail, 0.0135, BRIGHT, 10, 0)
    with t.fine():
        for a, b in ((rail[0], rail[1]), (rail[-1], rail[-2])):
            way = (Vector(a) - Vector(b)).normalized()
            t.turned(
                a,
                Vector(a) + way,
                [(0, 0.0135), (0.05, 0.009), (0.06, 0.0)],
                BRIGHT,
                10,
                caps=False,
            )
        for a in (56.0, 124.0):
            y, h = 0.625 * math.cos(math.radians(a)), DRUM[0] + 0.625 * math.sin(math.radians(a))
            t.turned(
                (x1, y, h),
                (9, y, h),
                [
                    (0, 0.02),
                    (0.006, 0.02),
                    (0.01, 0.011),
                    (0.04, 0.011),
                    (0.046, 0.022),
                    (0.06, 0.026),
                    (0.074, 0.022),
                    (0.084, 0.0),
                ],
                BRIGHT,
                14,
            )
    # The lamps' irons, pointed on top, and a tap on each side.
    with t.both_sides():
        iron = [
            (0.78, 1.625),
            (0.832, 1.625),
            (0.832, 1.755),
            (0.815, 1.79),
            (0.797, 1.79),
            (0.78, 1.755),
        ]
        with t.faint(JET, 0.5):
            t.sheet("front", iron, (x1 + 0.012, x1 + 0.02), WORN)
        with t.fine():
            t.box((x1, x1 + 0.014), (0.785, 0.827), (1.625, 1.65), WORN)
        t.turned(
            (x1, 0.565, 1.84),
            (9, 0.565, 1.84),
            [(0, 0.034), (0.012, 0.034), (0.014, 0.018), (0.05, 0.018)],
            OLD_BRASS,
            14,
        )
        cock(t, (x1 + 0.02, 0.565, 1.84), (1, 0, 0), 1.25, BRASS)
    with t.fine():
        top = [(x1 + 0.02, h) for h in (2.94, 3.06, 3.09)]
        t.bar([(u, 0, h) for u, h in top], 0.05, 0.009, WORN, (1, 0, 0))
        t.box((x1 - 0.002, x1 + 0.02), (-0.025, 0.025), (2.94, 2.965), WORN)
    # The cover over the front of the cylinders.
    fall = smooth(
        [
            (x1, 1.64),
            (2.884, 1.625),
            (2.926, 1.56),
            (2.961, 1.46),
            (3.021, 1.36),
            (3.106, 1.285),
            (3.206, 1.25),
            (3.246, PLATE),
        ],
        3,
    )
    t.sheet("side", [*fall, (x1, PLATE)], (-0.62, 0.62), JET)
    with t.fine():
        for s in (-1, 1):
            heads(
                t,
                [Vector((u, s * 0.6, v)) + Vector((0.004, 0, 0.004)) for u, v in fall[3:-2:3]],
                (1, 0, 1),
                SMOKY.shaded(1.4),
                0.012,
            )


def chimney(t: Train) -> None:
    """Stroudley's chimney, black with a copper cap that spreads like a trumpet."""
    foot = [
        (0.0, 0.4),
        (0.008, 0.398),
        (0.02, 0.37),
        (0.036, 0.33),
        (0.056, 0.29),
        (0.08, 0.258),
        (0.106, 0.238),
        (0.14, 0.228),
        (0.18, 0.222),
        (0.5, 0.217),
        (0.756, 0.222),
    ]
    t.seated(CHIMNEY, DRUM, foot, JET, 0.12, 48, caps=False)
    with t.fine():
        for a in range(8):
            turn = math.radians(22.5 + 45 * a)
            y = 0.372 * math.sin(turn)
            drop = DRUM[1] - math.sqrt(DRUM[1] ** 2 - y * y)
            t.bolts(
                [(CHIMNEY + 0.372 * math.cos(turn), y, DRUM[0] + DRUM[1] + 0.017 - drop)],
                (0, 0.5 * math.sin(turn), 1),
                SMOKY,
                0.013,
            )
    cap = [
        (3.748, 0.224),
        (3.75, 0.2365),
        (3.772, 0.2375),
        (3.81, 0.2385),
        (3.838, 0.2435),
        (3.865, 0.252),
        (3.892, 0.2665),
        (3.915, 0.285),
        (3.935, 0.308),
        (3.951, 0.33),
        (3.96, 0.342),
        (3.968, 0.347),
        (3.977, 0.3475),
        (3.985, 0.343),
        (3.991, 0.333),
        (3.992, 0.322),
    ]
    cap += [(3.984, 0.31), (3.96, 0.285), (3.92, 0.258), (3.86, 0.225), (3.78, 0.205)]
    t.turned((CHIMNEY, 0, 0), (CHIMNEY, 0, 1), cap, POLISHED_COPPER, 48, caps=False)
    t.turned(
        (CHIMNEY, 0, 0),
        (CHIMNEY, 0, 1),
        [(3.78, 0.205), (3.5, 0.19), (3.5, 0.0)],
        SOOT,
        32,
        caps=False,
    )
    with t.fine():
        bead = [(3.744, 0.2225), (3.747, 0.2305), (3.753, 0.2325), (3.759, 0.2305), (3.761, 0.236)]
        t.turned((CHIMNEY, 0, 0), (CHIMNEY, 0, 1), bead, COPPER, 48, caps=False)


def dome(t: Train) -> None:
    """The dome in ochre with the two safety valves on its top, held down by levers and the brass spring balances behind it,
    and the whistle before the cab."""
    shape = [
        (0.0, 0.345),
        (0.008, 0.342),
        (0.022, 0.32),
        (0.042, 0.303),
        (0.07, 0.296),
        (0.1, 0.293),
        (0.37, 0.293),
        (0.415, 0.29),
    ]
    shape += [
        (0.46, 0.28),
        (0.495, 0.266),
        (0.525, 0.247),
        (0.55, 0.226),
        (0.575, 0.198),
        (0.598, 0.162),
        (0.618, 0.118),
        (0.632, 0.072),
        (0.644, 0.03),
        (0.647, 0.0),
    ]
    t.seated(DOME, BOILER, shape, OCHRE, 0.1, 48, caps=False)
    low = BOILER[0] + BOILER[1]
    top = 3.637
    for y in (-0.095, 0.095):
        # A valve on the dome with its lever and the balance that holds it.
        x = DOME + 0.03
        seat = [
            (3.585, 0.045),
            (3.612, 0.045),
            (3.616, 0.03),
            (3.65, 0.028),
            (3.654, 0.012),
            (3.668, 0.01),
            (3.67, 0.0),
        ]
        t.turned((x, y, 0), (x, y, 1), seat, SMOKY, 16, caps=False)
        lever = [(-1.272, 3.702), (-0.814, 3.662)]
        with t.faint(OCHRE, 0.2):
            t.bar([(u, y, v) for u, v in lever], 0.012, 0.028, GEAR, (0, 0, 1))
        with t.fine():
            t.box((DOME + 0.062, DOME + 0.082), (y - 0.017, y + 0.017), (3.55, 3.69), SMOKY, 0.003)
            t.tube(
                (DOME + 0.071, y - 0.024, 3.664), (DOME + 0.071, y + 0.024, 3.664), 0.007, WORN, 8
            )
        at = -1.244
        t.turned(
            (at, y, low - 0.01),
            (at, y, 9),
            [
                (0, 0.034),
                (0.03, 0.034),
                (0.034, 0.018),
                (0.1, 0.018),
                (0.104, 0.034),
                (0.136, 0.034),
                (0.138, 0.02),
            ],
            SMOKY,
            14,
            caps=False,
        )
        barrel = [
            (low + 0.13, 0.026),
            (3.52, 0.026),
            (3.524, 0.034),
            (3.548, 0.035),
            (3.556, 0.028),
            (3.562, 0.01),
        ]
        t.turned((at, y, 0), (at, y, 1), barrel, BRASS, 16, caps=False)
        with t.fine():
            t.turned(
                (at, y, 0),
                (at, y, 1),
                [
                    (low + 0.13, 0.026),
                    (low + 0.132, 0.036),
                    (low + 0.148, 0.036),
                    (low + 0.154, 0.03),
                    (low + 0.16, 0.026),
                ],
                BRASS,
                16,
                caps=False,
            )
            t.box(
                (at - 0.007, at + 0.007),
                (y + 0.0245, y + 0.0275) if y > 0 else (y - 0.0275, y - 0.0245),
                (3.17, 3.48),
                SMOKY,
            )
            t.box(
                (at - 0.004, at + 0.004),
                (y + 0.027, y + 0.029) if y > 0 else (y - 0.029, y - 0.027),
                (3.36, 3.376),
                WORN,
            )
        t.tube((at, y, 3.55), (at, y, 3.735), 0.0085, BRIGHT, 8)
        with t.fine():
            nut(t, (at, y, 3.708), (0, 0, 1), WORN, 0.017)
            t.tube((at - 0.03, y, 3.737), (at + 0.03, y, 3.737), 0.006, WORN, 6)
    with t.fine():
        for turn in (0.0, 120.0, 240.0):
            a = math.radians(turn + 60.0)
            p = (DOME - 0.08 + 0.05 * math.cos(a), 0.05 * math.sin(a), top - 0.012)
            t.turned(p, (p[0], p[1], 9), [(0, 0.012), (0.012, 0.012), (0.014, 0.0)], SMOKY, 8)
    x = -2.094
    bell_ = [
        (low - 0.01, 0.04),
        (3.03, 0.04),
        (3.036, 0.022),
        (3.1, 0.022),
        (3.104, 0.03),
        (3.112, 0.045),
        (3.15, 0.046),
        (3.156, 0.028),
        (3.17, 0.026),
        (3.176, 0.045),
        (3.27, 0.045),
        (3.285, 0.041),
        (3.3, 0.03),
        (3.306, 0.012),
        (3.33, 0.014),
        (3.338, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), bell_, BRASS, 20, caps=False)
    with t.fine():
        t.turned((x, 0, 0), (x, 0, 1), [(3.151, 0.036), (3.176, 0.036)], SOOT, 16, caps=False)
        t.tube((x, 0, 3.064), (x - 0.09, 0, 3.064), 0.012, BRASS, 8)
        t.bar([(x - 0.075, 0, 3.07), (x - 0.1, 0, 3.12), (-2.88, 0, 3.1)], 0.01, 0.006, WORN)


def rails(t: Train) -> None:
    """The bright rail along both sides of the boiler on dark-footed knobs, which ends beside the smokebox in a brass drum."""
    middle, r = BOILER
    y, z = 0.712, 2.63
    way = Vector((0, y, z - middle)).normalized()
    x0 = CAB[1]
    with t.both_sides():
        with t.fine():
            t.tube((x0, y, z), (2.37, y, z), 0.0142, BRIGHT, 12)
        a0, a1 = math.radians(22.5), math.radians(30.0)
        for ground, a, b, big, high in (
            (OCHRE, x0 + 0.09, SMOKEBOX[0] - 0.09, r, middle),
            (JET, SMOKEBOX[0] + 0.01, 2.36, DRUM[1], DRUM[0]),
        ):
            with only_afar(t, ground, 0.32, 0.0004):
                for p, q in pairwise(spaced((a, 0, 0), (b, 0, 0), 1.1)):
                    ring = [
                        (u, (big + 0.0005) * math.cos(v), high + (big + 0.0005) * math.sin(v))
                        for u, v in ((p.x, a0), (q.x, a0), (q.x, a1), (p.x, a1))
                    ]
                    t.face(ring, BRIGHT, (0, 0.9, 0.4))
        drum = [
            (0.0, 0.03),
            (0.004, 0.036),
            (0.012, 0.041),
            (0.07, 0.042),
            (0.082, 0.037),
            (0.09, 0.03),
            (0.09, 0.012),
            (0.1, 0.01),
            (0.1, 0.0),
        ]
        t.turned((2.366, y, z), (9, y, z), drum, OLD_BRASS, 20)
        with t.fine():
            for x in (-2.474, -0.454, 1.576, 2.411):
                foot = Vector((x, 0, middle)) + way * (r - 0.002 if x < SMOKEBOX[0] else r - 0.014)
                head = Vector((x, y, z))
                far = (head - foot).length
                t.turned(
                    foot,
                    head,
                    [(0, 0.027), (0.012, 0.028), (0.022, 0.021), (0.03, 0.013)],
                    SMOKY,
                    14,
                )
                if x < 2:
                    post = [
                        (0.03, 0.011),
                        (far - 0.02, 0.011),
                        (far - 0.013, 0.019),
                        (far - 0.004, 0.0235),
                        (far + 0.006, 0.0235),
                        (far + 0.015, 0.019),
                        (far + 0.022, 0.0),
                    ]
                    t.turned(foot, head, post, BRIGHT, 14, caps=False)
                    t.turned(
                        head,
                        head + Vector((1, 0, 0)),
                        [(-0.024, 0.0145), (-0.022, 0.019), (0.022, 0.019), (0.024, 0.0145)],
                        BRIGHT,
                        12,
                        caps=False,
                    )


def reversing_rod(t: Train) -> None:
    """The long flat rod on her left from the driver's screw over the rear splasher, and the arm it turns between the two."""
    y, high = 0.815, 2.1025
    front = 0.552
    rod = [
        (CAB[1], high - 0.0325),
        (front - 0.1, high - 0.0325),
        (front - 0.02, high - 0.028),
        (front + 0.024, high - 0.02),
        (front + 0.036, high),
    ]
    rod += [(u, 2 * high - v) for u, v in rod[-2::-1]]
    with t.fine():
        t.sheet("side", rod, (y, y + 0.02), BRIGHT.shaded(0.92), bevel=0.002)
    for face, paint, way in (
        ((y + 0.0185, y + 0.0185), 0.92, (0, 1, 0)),
        ((y + 0.001, y + 0.0185), 0.62, (0, 0, 1)),
    ):
        low, top = (high - 0.0315, high + 0.0315) if way[1] else (high + 0.0315, high + 0.0315)
        ring = [
            (CAB[1], face[0], low),
            (front, face[0], low),
            (front, face[1], top),
            (CAB[1], face[1], top),
        ]
        t.face(ring, BRIGHT.shaded(paint).towards(OCHRE, 0.3).as_("matte"), way)
    arm = ribbon_wide([(front, high), (WEIGH[0], WEIGH[1])], (0.05, 0.09))
    t.sheet("side", arm, (y - 0.022, y - 0.003), BRIGHT.shaded(0.85), bevel=0.002)
    t.turned(
        (WEIGH[0], y - 0.05, WEIGH[1]),
        (WEIGH[0], 9, WEIGH[1]),
        [(0, 0.062), (0.05, 0.062)],
        CLARET,
        16,
    )
    t.turned(
        (front, y - 0.034, high),
        (front, 9, high),
        [
            (0, 0.024),
            (0.012, 0.024),
            (0.012, 0.016),
            (0.056, 0.016),
            (0.056, 0.027),
            (0.066, 0.027),
            (0.07, 0.02),
        ],
        WORN,
        14,
    )


def pump(t: Train) -> None:
    """The Westinghouse pump that makes the air for her brakes, on her right beside the firebox: a steam cylinder over an air
    cylinder, both in ochre between black covers, and its copper pipes."""
    x, y = -2.014, -0.885
    up = lambda shape, paint, sides=28, at=(0.0, 0.0), caps=False: t.turned(
        (x + at[0], y + at[1], 0), (x + at[0], y + at[1], 1), shape, paint, sides, caps=caps
    )
    for low, high, r in ((1.36, 1.70, 0.106), (1.85, 2.145, 0.118)):
        rim = [
            (low - 0.012, 0.0),
            (low - 0.012, r + 0.014),
            (low + 0.012, r + 0.014),
            (low + 0.014, r),
        ]
        up([*rim, (low + 0.062, r)], JET)
        up([(low + 0.062, r), (high - 0.062, r)], OCHRE)
        up(
            [
                (high - 0.062, r),
                (high - 0.014, r),
                (high - 0.012, r + 0.014),
                (high + 0.01, r + 0.014),
                (high + 0.012, r + 0.004),
                (high + 0.012, 0.0),
            ],
            JET,
        )
        with t.fine():
            for a, b, paint in ((0.062, 0.069, CREAM), (0.03, 0.034, RED)):
                up([(low + a, r + 0.0008), (low + b, r + 0.0008)], paint)
                up([(high - b, r + 0.0008), (high - a, r + 0.0008)], paint)
            for h, way in ((low - 0.012, -1), (high + 0.012, 1)):
                t.bolts(
                    around((x, y, h), (0, 0, way), r + 0.001, 8, 20.0), (0, 0, way), SMOKY, 0.0125
                )
    # The valve that sends the steam up and down stands on top in two pots.
    t.box((x - 0.1, x + 0.055), (y - 0.055, y + 0.055), (2.155, 2.178), SMOKY, 0.006)
    for q, tall in ((-0.062, 0.022), (0.046, 0.0)):
        pot = [
            (2.17, 0.046),
            (2.2 + tall, 0.045),
            (2.202 + tall, 0.05),
            (2.212 + tall, 0.05),
            (2.217 + tall, 0.04),
            (2.226 + tall, 0.036),
        ]
        up([*pot, (2.228 + tall, 0.0)], SMOKY, 18, (q, 0.0))
        with t.fine():
            up([(2.226 + tall, 0.022), (2.25 + tall, 0.022)], SMOKY.shaded(1.4), 6, (q, 0.0), True)
            up(
                [(2.25 + tall, 0.016), (2.272 + tall, 0.016), (2.276 + tall, 0.0)],
                SMOKY,
                12,
                (q, 0.0),
            )
    # Between the two the rod shows, bright in its glands, among three posts.
    up([(1.7, 0.015), (1.86, 0.015)], BRIGHT, 10)
    for k in range(3):
        a = math.radians(30.0 + 120.0 * k)
        up([(1.7, 0.021), (1.84, 0.021)], SMOKY, 10, (0.078 * math.cos(a), 0.078 * math.sin(a)))
    with t.fine():
        up(
            [
                (1.712, 0.036),
                (1.732, 0.036),
                (1.736, 0.03),
                (1.752, 0.03),
                (1.756, 0.036),
                (1.772, 0.036),
                (1.776, 0.022),
                (1.784, 0.0),
            ],
            BRASS,
            8,
        )
        up([(1.84, 0.034), (1.818, 0.034), (1.814, 0.024), (1.8, 0.022)][::-1], BRASS, 8)
        at = Vector((x - 0.075, y - 0.05, 1.712))
        t.turned(
            at,
            at + Vector((0, 0, 1)),
            [
                (0, 0.012),
                (0.018, 0.012),
                (0.022, 0.02),
                (0.04, 0.02),
                (0.046, 0.009),
                (0.062, 0.011),
                (0.066, 0.0),
            ],
            BRASS,
            10,
        )
        t.bar([at + Vector((-0.03, 0, 0.03)), at + Vector((0.03, 0, 0.03))], 0.008, 0.012, BRASS)
        # The maker's plate, and the brass valve at the air cylinder's side.
        with t.moved(x, y, 0, -52.0):
            t.box(
                (0.103, 0.1085),
                (-0.033, 0.033),
                (1.5, 1.578),
                Paint((206, 192, 150), "metal"),
                0.0015,
            )
            t.box(
                (0.1085, 0.1092), (-0.027, 0.027), (1.506, 1.572), Paint((172, 158, 116), "metal")
            )
        q = x + 0.132
        t.turned(
            (q, y, 0),
            (q, y, 1),
            [
                (1.4, 0.0),
                (1.402, 0.012),
                (1.425, 0.016),
                (1.43, 0.024),
                (1.452, 0.028),
                (1.474, 0.024),
                (1.48, 0.013),
                (1.5, 0.013),
                (1.506, 0.024),
                (1.53, 0.029),
                (1.554, 0.024),
                (1.56, 0.014),
                (1.58, 0.014),
                (1.586, 0.024),
                (1.606, 0.028),
                (1.628, 0.022),
                (1.634, 0.012),
                (1.655, 0.013),
                (1.66, 0.0),
            ],
            BRASS,
            14,
            caps=False,
        )
        for h in (1.452, 1.606):
            t.tube((x + 0.1, y, h), (q, y, h), 0.013, BRASS, 8)
    # Two brackets hold it to the firebox.
    for h in (1.655, 1.905):
        t.box((x - 0.05, x + 0.05), (y + 0.09, -BOILER[1] + 0.004), (h - 0.03, h + 0.03), SMOKY)
        t.box(
            (x - 0.155, x - 0.085),
            (y + 0.02, -BOILER[1] + 0.004),
            (h - 0.035, h + 0.035),
            SMOKY,
            0.004,
        )
        with t.fine():
            t.box((x - 0.17, x - 0.156), (y + 0.05, y + 0.12), (h - 0.03, h + 0.03), WORN, 0.003)
    # Steam comes to it from the cab and leaves it down through the plate, with what drips from its glands.
    steam = [
        (CAB[1], -0.8, 2.225),
        (-2.714, -0.8, 2.21),
        (-2.614, -0.8, 2.16),
        (-2.494, -0.8, 2.06),
        (-2.404, -0.81, 2.005),
        (-2.294, -0.83, 1.985),
        (-2.15, -0.87, 1.995),
    ]
    t.pipe(curved([Vector(p) for p in steam], 3), 0.0155, POLISHED_COPPER, 10, 0)
    with t.fine():
        t.turned(
            (-2.185, -0.86, 1.993), (-2.12, -0.875, 1.997), [(0, 0.026), (0.026, 0.026)], BRASS, 6
        )
        t.turned(
            (-2.16, -0.866, 1.995), (-2.12, -0.875, 1.997), [(0, 0.021), (0.03, 0.021)], BRASS, 14
        )
    side_ = x + 0.118
    waste = [
        (side_, y, 1.965),
        (side_ + 0.075, y, 1.965),
        (side_ + 0.075, y, 0.62),
        (side_ + 0.02, y, 0.51),
        (side_ - 0.34, y + 0.02, 0.43),
        (side_ - 0.36, y + 0.2, 0.43),
    ]
    t.pipe([Vector(p) for p in waste], 0.0135, POLISHED_COPPER, 10, 0.07)
    with t.fine():
        t.turned(
            (side_ - 0.004, y, 1.965),
            (9, y, 1.965),
            [(0, 0.022), (0.014, 0.022), (0.016, 0.025), (0.04, 0.025)],
            BRASS,
            6,
        )
        drip = [
            (x + 0.09, y - 0.05, 1.8),
            (side_ + 0.03, y - 0.034, 1.8),
            (side_ + 0.062, y - 0.026, 1.76),
            (side_ + 0.062, y - 0.026, 1.0),
        ]
        t.pipe([Vector(p) for p in drip], 0.0085, COPPER, 8, 0.03)
        t.turned(
            (side_ + 0.075, y, 0.86),
            (side_ + 0.075, y, 9),
            [(0, 0.02), (0.02, 0.02), (0.022, 0.024), (0.05, 0.024), (0.052, 0.018), (0.07, 0.018)],
            OLD_BRASS,
            6,
        )
        t.box(
            (side_ + 0.045, side_ + 0.1),
            (y - 0.045, y + 0.03),
            (PLATE, PLATE + 0.006),
            SMOKY,
            0.002,
        )


# The cab

CUT = [
    (-3.714, EAVE),
    (-3.614, 3.188),
    (-3.534, 3.15),
    (-3.464, 3.08),
    (-3.419, 2.98),
    (-3.404, 2.87),
    (-3.404, 2.56),
    (-3.419, 2.46),
    (-3.462, 2.37),
    (-3.528, 2.299),
    (-3.608, 2.258),
    (-3.7, WAIST),
    (-3.78, WAIST),
    (-4.114, WAIST),
    (CAB[0], 2.21),
]
"""The edge of the opening in it, from the roof down and back."""
SWEPT = smooth(SIDE, 3)[::-1]
BACK = -3.16
"""Where the plate stands that she is fired through, well back in the cab."""
EYE = (0.647, 2.962, 0.205)
"""Where the windows before her driver and her fireman are, and how big their glass is."""
FLOOR = 1.247
ARCH = (
    (0.0, 0.245),
    (0.12, 0.241),
    (0.24, 0.23),
    (0.35, 0.212),
    (0.46, 0.185),
    (0.56, 0.152),
    (0.65, 0.108),
    (0.72, 0.062),
    (0.79, 0.018),
    (0.86, 0.0),
    (0.952, 0.0),
)
"""How high the roof stands behind, over its edge, so far out from the middle."""
ROOF_X = (-4.269, -2.844)


def cab_sides(t: Train) -> None:
    """Both sides of the cab: olive round one ochre panel, brown within over ochre, the edge of the opening bound in bright
    metal, and the number in its oval plate."""
    # The sides stand a hair before the plate in front, which hides the edges of its lines.
    ahead = [(u + 0.003, v) for u, v in [*smooth(SIDE, 3), (CAB[1], EAVE)]]
    line = [*ahead, *smooth(CUT[:-2], 2), *CUT[-2:], (CAB[0], PLATE)]
    ochre = [
        (-2.758, 1.368),
        *smooth(
            [
                (-2.8, 1.401),
                (-2.85, 1.446),
                (-2.904, 1.518),
                (-2.942, 1.602),
                (-2.957, 1.7),
                (-2.961, 1.82),
            ],
            2,
        ),
        (-2.961, 3.121),
    ]
    top = len(ochre) - 1
    ochre += [
        (-3.411, 3.121),
        *smooth(
            [
                (-3.373, 3.045),
                (-3.349, 2.94),
                (-3.342, 2.5),
                (-3.36, 2.4),
                (-3.406, 2.294),
                (-3.475, 2.218),
                (-3.556, 2.175),
                (-3.65, 2.157),
                (-3.74, 2.156),
            ],
            2,
        ),
        (-4.049, 2.156),
        (-4.049, 1.368),
    ]
    bitten = {top: 0.031, len(ochre) - 2: 0.031, len(ochre) - 1: 0.031}
    foot = [*smooth(SIDE, 3), (CAB[1], 2.215), (CAB[0] + 0.004, 2.215), (CAB[0], PLATE)]
    for s in (-1, 1):
        with side(t, s):
            t.sheet("side", line, (CAB_Y - 0.007, CAB_Y), OLIVE)
            t.sheet("side", line, (CAB_Y - 0.014, CAB_Y - 0.007), INSIDE)
            t.sheet("side", foot, (CAB_Y - 0.0155, CAB_Y - 0.014), OCHRE.shaded(0.9))
            framed(t, "left", CAB_Y, rings(ochre, bitten))
            edge = [*smooth(CUT[:-2], 3), (CUT[-3][0] - 0.1, WAIST), (-4.18, WAIST)]
            t.bar([(u, CAB_Y - 0.03, v + 0.003) for u, v in edge], 0.009, 0.076, BRIGHT, (0, 1, 0))
            with t.fine():
                t.pipe([(u, CAB_Y + 0.008, v + 0.003) for u, v in edge], 0.0065, BRIGHT, 8, 0)
                t.pipe([(u, CAB_Y - 0.068, v + 0.003) for u, v in edge], 0.0065, BRIGHT, 8, 0)
                rows = [(CAB[1] - 0.02, CAB_Y - 0.014, h) for h in spacing(1.4, 3.1, 0.09)]
                heads(t, rows, (0, -1, 0), INSIDE.shaded(1.25), 0.009)
            pillar(t, s)
        plate = "left" if s > 0 else "right"
        number(t, plate, s)


def spacing(a: float, b: float, step: float) -> list[float]:
    n = max(1, round((b - a) / step))
    return [a + (b - a) * k / n for k in range(n + 1)]


def pillar(t: Train, s: int) -> None:
    """The bright post behind that carries the roof, on a nut at the height of the cab's sides. Drawn for the left."""
    x, y = -4.199, 0.93
    t.tube((x, y, PLATE), (x, y, 3.2), 0.021, BRIGHT, 14)
    t.turned(
        (x, y, 0), (x, y, 1), [(3.155, 0.03), (3.165, 0.036), (3.188, 0.036), (3.2, 0.046)], JET, 16
    )
    t.turned(
        (x, y, 0),
        (x, y, 1),
        [(PLATE, 0.04), (PLATE + 0.014, 0.04), (PLATE + 0.03, 0.027)],
        BRIGHT,
        16,
    )
    t.turned(
        (x, y, 0),
        (x, y, 1),
        [(2.222, 0.027), (2.23, 0.037), (2.246, 0.041), (2.262, 0.037), (2.264, 0.03)],
        BRIGHT,
        18,
    )
    t.turned((x, y, 0), (x, y, 1), [(2.264, 0.034), (2.302, 0.034), (2.308, 0.026)], BRIGHT, 6)
    with t.fine():
        for h in (1.5, 1.82, 2.12):
            t.turned(
                (x, y, 0),
                (x, y, 1),
                [(h, 0.022), (h + 0.003, 0.0265), (h + 0.013, 0.0265), (h + 0.016, 0.022)],
                WORN,
                14,
                caps=False,
            )
            t.ball((x - 0.03, y, h + 0.008), 0.0075, WORN, 8)


def number(t: Train, name: str, s: int) -> None:
    """Her number in raised brass on dark blue enamel, the company's name round it, and a screw at each end."""
    x, z = -3.509, 1.755
    outer = plate_oval((0.221, 0.148), 44)
    at = lambda d: [(x + u, z + v) for u, v in outer(d)]
    y = lambda a, b: tuple(sorted((s * (CAB_Y + a), s * (CAB_Y + b))))
    t.sheet("side", at(0.0), y(0.001, 0.007), OLD_BRASS, bevel=0.002)
    inner = plate_oval((0.172, 0.112), 44)
    middle = lambda d: [(x + u, z + v) for u, v in inner(d)]
    t.sheet("side", middle(0.0), y(0.0072, 0.0082), NAVY)
    with t.fine():
        for d, ring in ((0.0, at), (0.0, middle)):
            loop = [
                Vector((u, s * (CAB_Y + 0.008), v))
                for u, v in ring(0.004 if ring is at else -0.003)
            ]
            t.pipe(loop, 0.0032 + d, BRASS, 6, 0, closed=True)
        for u in (-0.197, 0.197):
            t.turned(
                (x + u, s * CAB_Y, z),
                (x + u, s * 9, z),
                [(0.006, 0.011), (0.0095, 0.0105), (0.0105, 0.0)],
                BRIGHT,
                12,
            )
    with t.faint(NAVY, 0.75):
        t.lettering(
            "214",
            name,
            s * CAB_Y,
            (x, z),
            0.128,
            BRASS,
            "clarendon",
            length=0.262,
            depth=0.013,
            bold=0.012,
        )
    reading = 1 if s < 0 else -1
    with t.fine():
        for words, upper, spread in (
            ("LONDON BRIGHTON &", True, 134.0),
            ("SOUTH COAST RAILWAY", False, 136.0),
        ):
            weights = [0.45 if c == " " else 0.5 if c == "I" else 1.0 for c in words]
            total = sum(weights) - (weights[0] + weights[-1]) / 2
            run = 0.0
            for k, letter in enumerate(words):
                if k:
                    run += (weights[k - 1] + weights[k]) / 2
                turn = spread * (run / total - 0.5)
                a = math.radians(turn)
                u, v = 0.1965 * math.sin(a), 0.13 * math.cos(a)
                if not upper:
                    v = -v
                slope = math.degrees(math.atan2(0.13 * math.sin(a), 0.1965 * math.cos(a)))
                if letter == " ":
                    continue
                t.lettering(
                    letter,
                    name,
                    s * CAB_Y,
                    (x + reading * u, z + v),
                    0.0215,
                    INK,
                    "block",
                    depth=0.0085,
                    turn=-slope if upper else slope,
                    curves=2,
                )


def front_ring() -> Callable[[float], Outline]:
    """The rings of the ochre panel on the cab's front, which runs over the boiler and down both sides of it. Heights go on
    along the sweep of the cab's sides below where those are upright."""
    outer, inner, high, low = 0.87, 0.81, 3.129, along_sweep(1.4)
    middle = BOILER[0]
    legs = [low, *(h for h in stations() if h > low + 0.004)]
    up = spacing(SWEPT[0][1], high, 0.09)[1:-1]
    right = [(outer, h) for h in (*legs, *up)]
    top = [(outer - 2 * outer * k / 88, high) for k in range(89)]
    arch = [
        (-inner * math.cos(a), middle + inner * math.sin(a))
        for a in (math.pi * k / 40 for k in range(41))
    ]
    loop = [
        *right,
        *top,
        *[(-u, v) for u, v in right[::-1]],
        *[(-inner, h) for h in legs],
        *arch,
        *[(inner, h) for h in legs[::-1]],
    ]
    return rings(loop)


def stations() -> list[float]:
    """Where the plate before the driver bends on its way down, from the lowest up, as `swept` counts heights."""
    out = [SWEPT[0][1]]
    for (a, b), (c, d) in pairwise(SWEPT):
        out.append(out[-1] - math.hypot(c - a, d - b))
    return out[::-1]


def along_sweep(z: float) -> float:
    """How far down along the sweep the height z lies, counted on from where it begins."""
    run = 0.0
    for (a, b), (c, d) in pairwise(SWEPT):
        if d <= z:
            part = (b - z) / (b - d)
            return SWEPT[0][1] - run - math.hypot(c - a, d - b) * part
        run += math.hypot(c - a, d - b)
    return SWEPT[0][1] - run


def swept(y: float, s: float, out: float = 0.0) -> Vector:
    """A point of the cab's front, `out` metres before it: straight up over where its sides begin to sweep forward."""
    if s >= SWEPT[0][1]:
        return Vector((CAB[1] + out, y, s))
    left = SWEPT[0][1] - s
    for (a, b), (c, d) in pairwise(SWEPT):
        far = math.hypot(c - a, d - b)
        if left <= far or (c, d) == SWEPT[-1]:
            way = Vector((c - a, d - b)) / far
            return Vector((a + way.x * left - way.y * out, y, b + way.y * left + way.x * out))
        left -= far
    return Vector((0, 0, 0))


def cab_front(t: Train) -> None:
    """The plate before the driver over the boiler, which sweeps forward on both sides at its foot as the cab's sides do, with
    its ochre panel and two round windows in brass rings."""
    x, (y0, z0, big) = CAB[1], EYE
    seat, start = BOILER[1] - 0.004, SWEPT[0][1]
    arch = [
        (-seat * math.cos(a), BOILER[0] + seat * math.sin(a))
        for a in (math.pi * k / 32 for k in range(33))
    ]
    line = [
        (CAB_Y - 0.007, start),
        (CAB_Y - 0.007, EAVE),
        (-CAB_Y + 0.007, EAVE),
        (-CAB_Y + 0.007, start),
        (-seat, start),
        *arch,
        (seat, start),
    ]
    eyes = [circle(s * y0, z0, big, 36) for s in (-1, 1)]
    t.sheet("front", line, (x - 0.006, x), OLIVE, eyes)
    t.sheet("front", line, (x - 0.012, x - 0.006), INSIDE, eyes)
    for s in (-1, 1):
        for (a, b), (c, d) in pairwise(SWEPT):
            ring = [
                (u, s * y, v)
                for (u, v), y in (
                    ((a, b), seat),
                    ((c, d), seat),
                    ((c, d), CAB_Y - 0.006),
                    ((a, b), CAB_Y - 0.006),
                )
            ]
            t.face(ring, OLIVE, (1, 0, 0.5))
            t.face(
                [(u - 0.012, y, v - 0.002) for u, y, v in ring], OCHRE.shaded(0.9), (-1, 0, -0.5)
            )
    # The panel, its lines and the ochre inside them.
    ring = front_ring()
    red, black, cream = LINES
    clear = lambda p: all(math.hypot(p[0] - s * y0, p[1] - z0) > big + 0.018 for s in (-1, 1))

    def stripe(a: float, b: float, out: float, paint: Paint) -> None:
        one, two = ring(a), ring(b)
        n = len(one)
        for i in range(n):
            j = (i + 1) % n
            corners = [one[i], one[j], two[j], two[i]]
            if clear(corners[0]) or clear(corners[1]):
                way = swept(corners[0][0], corners[0][1], 1.0) - swept(*corners[0])
                t.face([swept(*p, out) for p in corners], paint, way)

    mean = Paint(
        tuple(
            (RED.rgb[k] * (red - black) + INK.rgb[k] * (black - cream) + CREAM.rgb[k] * cream) / red
            for k in range(3)
        )
    )
    stripe(0.0006, red - 0.0006, 0.0007, mean)
    with t.fine():
        stripe(0.0, red - black, 0.0022, RED)
        stripe(red - black, red - cream, 0.0022, INK)
        stripe(red - cream, red, 0.0022, CREAM)
    outer, inner, high = 0.87, 0.81, 3.129
    low = along_sweep(1.4)
    legs = [low, *(h for h in stations() if h > low + 0.004)]
    # What is left of the olive beside the lines.
    border = [
        (BOILER[0], EAVE, True),
        (start, BOILER[0], True),
        (start, BOILER[0], False),
        *((a, b, k) for a, b in pairwise(stations()) for k in (True, False)),
    ]
    for s in (-1, 1):
        for a, b, outside in border:
            across = (0.913, CAB_Y - 0.0065) if outside else (seat, 0.768)
            ring = [
                swept(s * u, v, 0.0004)
                for u, v in ((across[0], a), (across[1], a), (across[1], b), (across[0], b))
            ]
            t.face(ring, OLIVE, (1, 0, 0.3))
    round_ = [math.pi * k / 32 for k in range(33)]
    for a, b in pairwise(round_):
        ring = [
            (x + 0.0004, -r * math.cos(c), BOILER[0] + r * math.sin(c))
            for r, c in ((seat, a), (0.768, a), (0.768, b), (seat, b))
        ]
        t.face(ring, OLIVE, (1, 0, 0))
    for s in (-1, 1):
        for a, b in pairwise(legs):
            t.face(
                [
                    swept(s * u, v, 0.0012)
                    for u, v in ((inner, a), (outer, a), (outer, b), (inner, b))
                ],
                OCHRE,
                (1, 0, 0.3),
            )
    # The windows reach down over the lines round the boiler, so the ochre is in three: between them and outside each.
    hem = big + 0.001
    turn = math.degrees(math.asin((high - z0) / hem))
    far = math.hypot(y0, z0 - BOILER[0])
    toward = math.atan2(z0 - BOILER[0], y0)
    reach = (inner * inner - hem * hem + far * far) / 2 / far
    apart = math.acos(reach / inner)
    over = lambda a: (inner * math.cos(a), BOILER[0] + inner * math.sin(a))
    seen = lambda p: math.degrees(math.atan2(p[1] - z0, p[0] - y0))
    near, away = over(toward + apart), over(toward - apart)
    crown = [
        over(math.pi - toward - apart + (2 * (toward + apart) - math.pi) * k / 12)
        for k in range(13)
    ]
    edge_in = arc(y0, z0, hem, seen(near) % 360.0, 180.0 - turn, 10)
    middle_piece = [*crown, *edge_in[1:], *[(-u, v) for u, v in edge_in[:0:-1]]]
    t.sheet("front", middle_piece, (x, x + 0.0012), OCHRE)
    edge_out = arc(y0, z0, hem, turn, seen(away), 12)
    leg = [over((toward - apart) * (1 - k / 10)) for k in range(1, 11)]
    beside = [(inner, start), (outer, start), (outer, high), *edge_out, *leg]
    for s in (-1, 1):
        t.sheet("front", [(s * u, v) for u, v in beside], (x, x + 0.0012), OCHRE)
    for s in (-1, 1):
        y = s * y0
        t.turned((x - 0.009, y, z0), (9, y, z0), [(0, big + 0.003), (0.004, big + 0.003)], PANE, 36)
        for way, face, r1 in ((1, x + 0.001, 0.236), (-1, x - 0.012, 0.232)):
            shape = [
                (0.0, r1),
                (0.007, r1),
                (0.012, r1 - 0.006),
                (0.012, big + 0.008),
                (0.017, big + 0.006),
                (0.017, big - 0.001),
                (0.0, big - 0.004),
                (0.0, big + 0.004),
            ]
            t.turned(
                (face, y, z0),
                (face + way, y, z0),
                shape,
                BRASS if way > 0 else OLD_BRASS,
                40,
                caps=False,
            )
            with t.fine():
                t.bolts(
                    around((face + way * 0.012, y, z0), (way, 0, 0), big + 0.0185, 10, 18.0),
                    (way, 0, 0),
                    OLD_BRASS.shaded(0.7),
                    0.0062,
                )
    with t.both_sides(), t.fine():
        # A small brown handle on each side inside lets in some air.
        p = Vector((x - 0.012, 0.77, 2.63))
        t.turned(
            p,
            p - Vector((1, 0, 0)),
            [(0, 0.022), (0.006, 0.022), (0.01, 0.009), (0.05, 0.009)],
            OLD_BRASS.shaded(0.7),
            12,
        )
        t.turned(
            p + Vector((-0.045, -0.012, 0.045)),
            p + Vector((-0.045, 0.012, -0.045)),
            [(0.0, 0.0), (0.004, 0.008), (0.045, 0.006), (0.086, 0.008), (0.093, 0.0)],
            OLD_BRASS.shaded(0.6),
            8,
            caps=False,
        )
    with t.fine():
        # The driver's name, as every one of Stroudley's engines had it, with what he ran over it.
        for words, at, high_, long in (
            ("WILLIAM LOVE,", (0.0, 3.17), 0.036, 0.5),
            ("DRIVER.", (0.0, 3.115), 0.026, 0.205),
        ):
            t.lettering(
                words,
                "back",
                x - 0.012,
                at,
                high_,
                GILT,
                "roman",
                length=long,
                depth=0.0012,
                curves=2,
            )
        for v in (-0.225, 0.225):
            t.lettering(
                "From ÷ To ÷ Miles",
                "back",
                x - 0.012,
                (v, 3.075),
                0.018,
                GILT.shaded(0.85),
                "roman",
                length=0.17,
                depth=0.0012,
                curves=2,
            )


def roof_height(x: float, y: float) -> float:
    """How high the roof is: level along its front edge, arched behind and straight from one to the other."""
    far = abs(y)
    for (a, p), (b, q) in pairwise(ARCH):
        if far <= b:
            rise = p + (q - p) * (far - a) / (b - a)
            break
    else:
        rise = 0.0
    return EAVE + 0.055 + rise * min(1.0, max(0.0, (ROOF_X[1] - x) / (ROOF_X[1] - ROOF_X[0])))


def roof(t: Train) -> None:
    """The roof, white on top and below over a dark edge: level in front and arched behind, of two sheets lapped halfway."""
    (a, b), half = ROOF_X, 0.952
    ys = sorted(
        {s * y for y, _ in ARCH for s in (-1, 1)}
        | {
            s * y
            for y in (0.06, 0.18, 0.3, 0.405, 0.51, 0.605, 0.685, 0.755, 0.825)
            for s in (-1, 1)
        }
    )
    xs = [a, -3.9, -3.556, -3.2, b]
    for x0, x1 in pairwise(xs):
        for y0, y1 in pairwise(ys):
            for drop, paint, way in ((0.0, ROOF, 1), (0.014, UNDER, -1)):
                ring = [
                    (u, v, roof_height(u, v) - drop)
                    for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
                ]
                t.face(ring, paint, (0, 0, way))
    for y0, y1 in pairwise(ys):
        ring = [
            (a, y0, roof_height(a, y0)),
            (a, y1, roof_height(a, y1)),
            (a, y1, roof_height(a, y1) - 0.014),
            (a, y0, roof_height(a, y0) - 0.014),
        ]
        t.face(ring, ROOF, (-1, 0, 0))
    with t.fine():
        for y0, y1 in pairwise(ys):
            for drop, out in ((0.0, 1), (0.014, -1)):
                rim = [(-3.575, 0.0), (-3.575, 0.004), (-3.535, 0.004), (-3.535, 0.0)]
                for (p, h), (q, k) in pairwise(rim):
                    ring = [
                        (p, y0, roof_height(p, y0) - drop + out * h),
                        (q, y0, roof_height(q, y0) - drop + out * k),
                    ]
                    ring += [
                        (q, y1, roof_height(q, y1) - drop + out * k),
                        (p, y1, roof_height(p, y1) - drop + out * h),
                    ]
                    t.face(
                        ring,
                        (ROOF if out > 0 else UNDER).shaded(0.94),
                        (0 if h == k else (p - q or (-1 if h < k else 1)), 0, out),
                    )
        for v in spacing(-0.9, 0.9, 0.082):
            t.turned(
                (-3.555, v, roof_height(-3.555, v) + 0.004),
                (-3.555, v, 9),
                [(0, 0.009), (0.004, 0.0)],
                ROOF.shaded(0.9),
                6,
                caps=False,
            )
    # The dark edge: an angle along the front and both sides.
    low, high = EAVE, EAVE + 0.055
    t.box((b - 0.014, b), (-half, half), (low, high + 0.002), OLIVE)
    t.box((b - 0.05, b - 0.014), (-half, half), (low, low + 0.008), OLIVE)
    with t.both_sides():
        t.box((a, b - 0.014), (half - 0.014, half), (low, high + 0.002), OLIVE)
        t.box((a, b - 0.05), (half - 0.055, half - 0.014), (low, low + 0.008), OLIVE)
        with t.fine():
            t.box((a, b), (half - 0.004, half + 0.001), (high + 0.002, high + 0.005), WORN)
    with t.fine():
        t.box((b - 0.004, b + 0.001), (-half, half), (high + 0.002, high + 0.005), WORN)


# What her driver and her fireman work with


def bulge(out: float, foot: float, n: int = 28) -> Outline:
    """A round top over upright sides, seen from in front: `out` metres from her middle, down to a foot."""
    middle = BOILER[0]
    return [
        (-out, foot),
        *(
            (-out * math.cos(a), middle + out * math.sin(a))
            for a in (math.pi * k / n for k in range(n + 1))
        ),
        (out, foot),
    ]


def backhead(t: Train) -> None:
    """The end of the firebox in the cab: a green plate in an ochre casing rounded over at its edge, black and riveted below,
    with the fire behind its door, the regulator, two gauge glasses, the taps and their pipes."""
    x, green, low = BACK, 0.52, 1.83
    steps = [
        (CAB[1] - 0.006, 0.735),
        (-2.98, 0.733),
        (-3.045, 0.72),
        (-3.095, 0.695),
        (-3.13, 0.655),
        (-3.15, 0.605),
        (-3.16, 0.55),
        (-3.161, 0.515),
    ]
    t.loft([[(u, *p) for p in bulge(out, low)] for u, out in steps], OCHRE, caps=False)
    t.sheet("front", bulge(green + 0.004, 1.98), (x - 0.001, x + 0.01), GREEN)
    # The bare iron below, with its rivets.
    t.loft(
        [
            [(u, *p) for p in [(-out, FLOOR), (-out, 1.86), (out, 1.86), (out, FLOOR)]]
            for u, out in ((CAB[1], 0.68), (x + 0.03, 0.68), (x + 0.004, 0.655))
        ],
        GEAR,
    )
    arch = [
        (-0.5, FLOOR),
        *(
            (-0.5 * math.cos(a), 1.8 + 0.3 * math.sin(a))
            for a in (math.pi * k / 20 for k in range(21))
        ),
        (0.5, FLOOR),
    ]
    t.sheet("front", arch, (x - 0.004, x + 0.004), GEAR.shaded(1.15), bevel=0.002)
    rows = [(y, h) for y in (-0.44, 0.44) for h in spacing(1.32, 1.86, 0.09)]
    rows += [(y, h) for y in (-0.3, 0.3) for h in spacing(1.36, 1.96, 0.1)]
    rows += [
        (-0.44 * math.cos(math.radians(a)), 1.8 + 0.245 * math.sin(math.radians(a)))
        for a in (24, 44, 136, 156)
    ]
    with t.fine():
        for y, h in rows:
            t.turned(
                (x - 0.004, y, h),
                (-9, y, h),
                [(0, 0.017), (0.006, 0.0155), (0.011, 0.009), (0.012, 0.0)],
                GEAR.shaded(1.3),
                10,
                caps=False,
            )
        for y in (-0.44, 0.44):
            for h in (1.5, 1.72):
                nut(t, (x - 0.004, y * 1.32, h), (-1, 0, 0), GEAR.shaded(1.2), 0.012)
    firehole(t)
    # An iron ledge over the door, bolted on, for an oil can to keep warm on.
    ledge = [
        (x, 2.176),
        (x - 0.012, 2.176),
        (x - 0.014, 2.118),
        (x - 0.09, 2.112),
        (x - 0.112, 2.1),
        (x - 0.112, 2.062),
        (x - 0.095, 2.05),
        (x, 2.05),
    ]
    t.sheet("side", ledge, (-0.37, 0.36), GEAR.shaded(1.25), bevel=0.003)
    with t.fine():
        for y in (-0.2, 0.0, 0.2):
            nut(t, (x - 0.012, y, 2.147), (-1, 0, 0), WORN, 0.014)
        nut(t, (x - 0.112, -0.3, 2.081), (-1, 0, 0), WORN, 0.012)
        oil_can(t, (x - 0.056, 0.12, 2.116), 0.8, OLD_BRASS, 60.0)
        oil_can(t, (x - 0.054, -0.07, 2.116), 0.95, COPPER, 110.0)
        for y in (-0.512, 0.0, 0.512):
            t.turned(
                (x - 0.001, y, 2.255),
                (-9, y, 2.255),
                [(0, 0.03), (0.004, 0.03), (0.006, 0.021), (0.02, 0.02)],
                OLD_BRASS.shaded(0.8),
                14,
            )
            t.box((x - 0.055, x - 0.018), (y - 0.0155, y + 0.0155), (2.2395, 2.2705), BRASS, 0.003)
    regulator(t)
    for y in (0.222, -0.19):
        gauge_glass(t, y)
    taps(t)


def firehole(t: Train) -> None:
    """The mouth of the fire with its flap leaned open, and the iron tray below it."""
    x, z = BACK - 0.004, 1.885
    hole = rounded(
        [(-0.2, z - 0.115), (0.2, z - 0.115), (0.2, z + 0.115), (-0.2, z + 0.115)], 0.05, 4
    )
    t.sheet("front", hole, (x - 0.0015, x), FIRE)
    with t.fine():
        for k, colour in enumerate(
            ((206, 80, 28), (230, 110, 36), (246, 146, 50), (255, 184, 80), (255, 216, 128))
        ):
            size = 0.95 - 0.16 * k
            t.face(
                [
                    (x - 0.0025 - 0.0012 * k, size * y, z - 0.012 * k + size * (h - z))
                    for y, h in hole
                ],
                Paint(colour),
                (-1, 0, 0),
            )
    frame = rounded(
        [(-0.25, z - 0.15), (0.25, z - 0.15), (0.25, z + 0.14), (-0.25, z + 0.14)], 0.06, 4
    )
    t.sheet("front", frame, (x - 0.024, x), GEAR.shaded(1.35), [hole], bevel=0.004)
    # The flap turns on a pin along its foot and leans out, so that air comes in over it.
    flap = [(x - 0.03, z - 0.105), (x - 0.125, z + 0.07)]
    t.bar([(u, 0, v) for u, v in flap], 0.38, 0.012, GEAR.shaded(1.5), (-0.88, 0, 0.48))
    with t.fine():
        t.tube((x - 0.03, -0.21, z - 0.108), (x - 0.03, 0.21, z - 0.108), 0.011, WORN, 8)
        for y in (-0.16, 0.16):
            t.bar(
                [(x - 0.034, y, z - 0.09), (x - 0.128, y, z + 0.082)],
                0.03,
                0.026,
                GEAR.shaded(1.3),
                (-0.88, 0, 0.48),
            )
        for s in (-1, 1):
            # Two arms hold it, each on a bolt.
            y = s * 0.215
            arm = [(x - 0.03, y, z + 0.11), (x - 0.09, y, z + 0.115), (x - 0.13, y, z + 0.07)]
            t.pipe([Vector(p) for p in arm], 0.009, WORN, 8, 0.03)
            t.turned(
                (x - 0.024, y, z + 0.11),
                (-9, y, z + 0.11),
                [(0, 0.024), (0.012, 0.024), (0.014, 0.014), (0.024, 0.013)],
                WORN,
                12,
            )
    tray = [
        (-0.19, x - 0.012),
        (0.19, x - 0.012),
        (0.19, x - 0.17),
        (0.15, x - 0.215),
        (-0.15, x - 0.215),
        (-0.19, x - 0.17),
    ]
    ring = [(u, y, 1.695 + 0.1 * (u - x)) for y, u in tray]
    t.loft([ring, [(u, y, h - 0.012) for u, y, h in ring]], GEAR.shaded(1.4))
    with t.fine():
        t.tube((x - 0.02, -0.23, 1.7), (x - 0.02, 0.23, 1.7), 0.012, WORN, 8)
        for y in (-0.225, 0.225):
            t.box((x - 0.05, x), (y - 0.012, y + 0.012), (1.68, 1.72), GEAR.shaded(1.3), 0.003)


def regulator(t: Train) -> None:
    """The brass disc of the regulator, lettered OPEN and SHUT, and its long flat steel handle with a grip at each end."""
    x, z = BACK, 2.666
    t.turned(
        (x, 0, z),
        (-9, 0, z),
        [(0, 0.111), (0.013, 0.111), (0.017, 0.106), (0.0175, 0.0)],
        OLD_BRASS,
        40,
        caps=False,
    )
    with t.fine():
        for words, middle in (("OPEN", 52.0), ("SHUT", -52.0)):
            for k, letter in enumerate(words):
                turn = middle - 17.0 * (k - 1.5)
                a = math.radians(turn)
                t.lettering(
                    letter,
                    "back",
                    x - 0.0175,
                    (0.088 * math.sin(a), z + 0.088 * math.cos(a)),
                    0.02,
                    INK,
                    "block",
                    depth=0.0008,
                    turn=turn,
                    curves=2,
                )
        # A brass bridge over the rod's gland on two studs.
        gland = [
            (-0.066, -0.026),
            (0.0, -0.046),
            (0.066, -0.026),
            (0.066, 0.026),
            (0.0, 0.046),
            (-0.066, 0.026),
        ]
        t.sheet(
            "front",
            [(y, z + h) for y, h in rounded(gland, 0.014, 3)],
            (x - 0.05, x - 0.0175),
            BRASS,
            bevel=0.004,
        )
        for y in (-0.05, 0.05):
            nut(t, (x - 0.05, y, z), (-1, 0, 0), BRIGHT, 0.0125)
    t.tube((x - 0.01, 0, z), (x - 0.145, 0, z), 0.018, BRIGHT, 12)
    ends = [
        Vector((x - 0.128, -0.062, 2.897)),
        Vector((x - 0.128, 0, z)),
        Vector((x - 0.128, 0.128, 2.42)),
    ]
    way = (ends[0] - ends[2]).normalized()
    across = Vector((0, way.z, -way.y))
    wide = ((0, 0.016), (1, 0.034), (2, 0.016))
    one = [(ends[i] + across * w)[1:] for i, w in wide]
    other = [(ends[i] - across * w)[1:] for i, w in wide]
    t.sheet(
        "front",
        [tuple(p) for p in [*one, *other[::-1]]],
        (x - 0.135, x - 0.122),
        BRIGHT,
        bevel=0.002,
    )
    t.turned((x - 0.12, 0, z), (-9, 0, z), [(0, 0.033), (0.03, 0.033), (0.034, 0.026)], BRIGHT, 18)
    with t.fine():
        t.turned(
            (x - 0.154, 0, z),
            (-9, 0, z),
            [(0, 0.021), (0.016, 0.021), (0.018, 0.012), (0.028, 0.011)],
            BRASS,
            6,
        )
        for p, side_ in ((ends[0], 1), (ends[2], 1)):
            t.ball(p, 0.019, BRIGHT, 12)
            grip = [
                (0.0, 0.009),
                (0.012, 0.008),
                (0.03, 0.012),
                (0.055, 0.017),
                (0.078, 0.015),
                (0.092, 0.008),
                (0.096, 0.0),
            ]
            t.turned(p, p + Vector((-1, side_ * 0.35, 0)), grip, BRIGHT, 12, caps=False)


def gauge_glass(t: Train, y: float) -> None:
    """A gauge glass that shows how high the water stands, in a square guard of thick panes with a striped back to it, between
    two brass cocks, and the pipe that drains it."""
    x, low, high = BACK, 2.53, 2.792
    q = x - 0.072
    with t.fine():
        for z, up in ((low, 1), (high, -1)):
            t.turned(
                (x, y, z),
                (-9, y, z),
                [(0, 0.046), (0.008, 0.046), (0.011, 0.04), (0.012, 0.021), (0.05, 0.021)],
                OLD_BRASS,
                18,
            )
            for a in (90.0, 210.0, 330.0):
                p = (
                    x - 0.008,
                    y + 0.034 * math.cos(math.radians(a)),
                    z + 0.034 * math.sin(math.radians(a)),
                )
                nut(t, p, (-1, 0, 0), BRIGHT, 0.0062)
            t.box(
                (q - 0.024, q + 0.024), (y - 0.024, y + 0.024), (z - 0.021, z + 0.021), BRASS, 0.005
            )
            t.turned(
                (q - 0.022, y, z),
                (-9, y, z),
                [(0, 0.016), (0.014, 0.016), (0.016, 0.011), (0.032, 0.011)],
                BRASS,
                6,
            )
            grip = [(q, y - 0.022, z), (q, y - 0.062, z), (q, y - 0.066, z - 0.085)]
            t.pipe([Vector(p) for p in grip], 0.0085, BRASS, 8, 0.012)
            edge = z + up * 0.034
            t.box(
                (q - 0.043, q + 0.043),
                (y - 0.047, y + 0.047),
                (edge - 0.007, edge + 0.007),
                OLD_BRASS,
                0.002,
            )
        a, b = low + 0.041, high - 0.041
        t.tube((q, y, a), (q, y, b), 0.0085, PANE, 10)
        t.tube((q, y, a), (q, y, a + 0.1), 0.0065, Paint((168, 196, 204), "glass"), 8)
        t.box((q + 0.038, q + 0.041), (y - 0.044, y + 0.044), (a, b), Paint((232, 232, 226)))
        for k in range(9):
            h = a + 0.004 + (b - a - 0.026) * k / 8
            ring = [
                (q + 0.0375, y - 0.034, h),
                (q + 0.0375, y + 0.034, h + 0.014),
                (q + 0.0375, y + 0.034, h + 0.022),
                (q + 0.0375, y - 0.034, h + 0.008),
            ]
            t.face(ring, Paint((60, 66, 72)), (-1, 0, 0))
        for v in (y - 0.0445, y + 0.0415):
            t.box((q - 0.04, q + 0.038), (v, v + 0.003), (a, b), PANE)
        t.box((q - 0.043, q - 0.04), (y - 0.0445, y + 0.0445), (a, b), PANE)
        for du, dv in ((-0.041, -0.045), (-0.041, 0.045), (0.04, -0.045), (0.04, 0.045)):
            t.tube((q + du, y + dv, a), (q + du, y + dv, b), 0.0032, BRASS, 6)
        t.turned(
            (q, y, low - 0.018),
            (q, y, -9),
            [(0, 0.014), (0.02, 0.014), (0.022, 0.009), (0.04, 0.0085)],
            BRASS,
            6,
        )
        s = 1 if y > 0 else -1
        drain = [
            (q, y, low - 0.05),
            (q, y, 2.36),
            (x - 0.03, y + s * 0.09, 2.24),
            (x - 0.03, y + s * 0.2, 2.17),
            (x - 0.03, y + s * 0.2, FLOOR),
        ]
        t.pipe([Vector(p) for p in drain], 0.0065, COPPER, 8, 0.07)


def taps(t: Train) -> None:
    """What else stands on the backhead: the steam tap of the pump and the blower with its bent handle, their copper pipes, a
    black grip on the casing and on the left the notched iron with the lever that opens the dampers."""
    x = BACK
    with t.fine():
        # From the top of the right glass a pipe runs along the casing to the pump outside.
        y = -0.19
        top = [
            (x - 0.072, y, 2.81),
            (x - 0.072, y, 2.93),
            (x + 0.02, y - 0.03, 2.965),
            (CAB[1] - 0.035, y - 0.1, 2.975),
        ]
        r = 0.762
        around_ = [
            (CAB[1] - 0.033, -r * math.cos(a), BOILER[0] + r * math.sin(a))
            for a in (math.radians(68.0 - 6.0 * k) for k in range(8))
        ]
        t.pipe(
            curved(
                [
                    Vector(p)
                    for p in [
                        *top,
                        *around_,
                        (CAB[1] - 0.033, -0.84, 2.47),
                        (CAB[1] - 0.033, -0.9, 2.45),
                    ]
                ],
                2,
            ),
            0.0105,
            COPPER,
            8,
            0,
        )
        t.turned(
            (x - 0.072, y, 2.808),
            (x - 0.072, y, 9),
            [(0, 0.0145), (0.02, 0.0145), (0.022, 0.012), (0.034, 0.0115)],
            BRASS,
            6,
        )
        # The blower.
        y, z = -0.373, 2.44
        t.turned(
            (x, y, z),
            (-9, y, z),
            [(0, 0.055), (0.009, 0.055), (0.012, 0.046), (0.013, 0.026), (0.055, 0.026)],
            OLD_BRASS,
            20,
        )
        for a in (90.0, 210.0, 330.0):
            nut(
                t,
                (
                    x - 0.009,
                    y + 0.041 * math.cos(math.radians(a)),
                    z + 0.041 * math.sin(math.radians(a)),
                ),
                (-1, 0, 0),
                BRIGHT,
                0.007,
            )
        t.ball((x - 0.066, y, z), 0.033, BRASS, 14)
        t.turned(
            (x - 0.09, y, z),
            (-9, y, z),
            [(0, 0.02), (0.02, 0.02), (0.022, 0.012), (0.035, 0.012)],
            BRASS,
            6,
        )
        t.pipe(
            [
                Vector(p)
                for p in (
                    (x - 0.115, y, z),
                    (x - 0.125, y + 0.045, z + 0.004),
                    (x - 0.12, y + 0.055, z - 0.13),
                )
            ],
            0.01,
            BRASS,
            8,
            0.02,
        )
        for way, far in (((0, -1, 0), 0.05), ((0, 0, -1), 0.05)):
            at = Vector((x - 0.066, y, z)) + Vector(way) * 0.026
            t.turned(
                at,
                at + Vector(way),
                [
                    (0, 0.018),
                    (0.012, 0.018),
                    (0.013, 0.023),
                    (0.036, 0.023),
                    (0.037, 0.016),
                    (far, 0.0155),
                ],
                BRASS,
                6,
            )
        down = [
            (x - 0.066, y, z - 0.07),
            (x - 0.066, y - 0.002, 2.3),
            (x - 0.045, y - 0.035, 2.19),
            (x - 0.03, y - 0.04, 2.05),
            (x - 0.03, y - 0.035, FLOOR),
        ]
        t.pipe(curved([Vector(p) for p in down], 3), 0.0135, COPPER, 9, 0)
        over = [
            (x - 0.066, y - 0.07, z),
            (x - 0.064, -0.5, 2.436),
            (x - 0.05, -0.6, 2.39),
            (x - 0.02, -0.72, 2.28),
            (x + 0.08, -0.84, 2.2),
            (CAB[1] - 0.02, -0.86, 2.2),
        ]
        t.pipe(curved([Vector(p) for p in over], 3), 0.0135, COPPER, 9, 0)
        rail = [
            (CAB[1] - 0.03, -0.9, 2.41),
            (CAB[1] - 0.03, -0.84, 2.4),
            (CAB[1] - 0.03, -0.815, 2.3),
            (CAB[1] - 0.03, -0.81, 2.12),
            (CAB[1] - 0.035, -0.85, 1.95),
            (CAB[1] - 0.04, -0.87, 1.8),
        ]
        t.pipe(curved([Vector(p) for p in rail], 3), 0.0105, COPPER, 8, 0)
        for y in (-0.358, 0.4):
            slip = [(y - 0.0155, 2.59), (y + 0.0155, 2.59), (y + 0.0155, 2.69), (y - 0.0155, 2.69)]
            t.sheet("front", rounded(slip, 0.0145, 4), (x - 0.03, x), JET, bevel=0.002)
    # The dampers' lever stands in its notched iron.
    y = 0.452
    teeth = [(0.13 + (0.011 if k % 2 else 0.0), 100.0 + 3.7 * k) for k in range(24)]
    outer = [
        (x - 0.02 + r * math.cos(math.radians(a)), 2.05 + r * math.sin(math.radians(a)))
        for r, a in teeth
    ]
    inner = [
        (x - 0.02 + 0.1 * math.cos(math.radians(a)), 2.05 + 0.1 * math.sin(math.radians(a)))
        for a in (185.0 - 85.0 * k / 6 for k in range(7))
    ]
    with t.fine():
        t.sheet("side", outer + inner, (y - 0.02, y - 0.008), GEAR.shaded(1.4))
        lever = [
            (x - 0.03, y, 2.03),
            (x - 0.075, y, 2.2),
            (x - 0.08, y, 2.44),
            (x - 0.095, y - 0.012, 2.49),
            (x - 0.095, y - 0.11, 2.5),
        ]
        t.pipe([Vector(p) for p in lever[2:]], 0.0105, WORN, 9, 0.03)
        t.sheet(
            "side",
            ribbon_of([(p[0], p[2]) for p in lever[:3]], 0.03),
            (y - 0.006, y + 0.006),
            GEAR.shaded(1.35),
            bevel=0.002,
        )
        nut(t, (x - 0.03, y + 0.006, 2.06), (0, 1, 0), WORN, 0.013)


def lockers(t: Train) -> None:
    """The ochre boxes over the trailing wheels on both sides, the worn boards between them and what stands about: a bucket,
    a shovel, the fireman's cloth."""
    x0, x1, y0, high = -4.08, CAB[1] - 0.012, 0.5, 2.03
    inner = CAB_Y - 0.0155
    for s in (-1, 1):
        with side(t, s):
            tall = high if s > 0 else 1.78
            t.box((x0, x1), (y0, inner), (FLOOR - 0.01, tall), OCHRE.shaded(0.95))
            t.box(
                (x0 - 0.02, x1),
                (y0 - 0.028, inner),
                (tall, tall + 0.02),
                OCHRE if s > 0 else WORN,
                0.004,
            )
    with t.fine():
        slot = rounded([(-3.98, 1.8), (-3.82, 1.8), (-3.82, 1.89), (-3.98, 1.89)], 0.018, 3)
        t.sheet("side", slot, (y0 - 0.0015, y0), SOOT)
        hole = [(-3.4 + u, 1.5 + v) for u, v in plate_oval((0.13, 0.05), 24)(0.0)]
        t.sheet("side", hole, (y0 - 0.0015, y0), SOOT)
        pipe = [
            (-3.5, y0 + 0.02, 1.47),
            (-3.47, y0 - 0.02, 1.49),
            (-3.4, y0 - 0.025, 1.51),
            (-3.33, y0 + 0.02, 1.53),
        ]
        t.pipe([Vector(p) for p in pipe], 0.008, COPPER, 8, 0.03)
        # The lids of the box on the right, on hinges.
        for u in (-3.86, -3.12):
            t.box(
                (u - 0.03, u + 0.03), (-inner + 0.02, -inner + 0.1), (1.8, 1.806), OLD_BRASS, 0.002
            )
        t.lining(
            "right",
            y0,
            [(-4.04, 1.29), (-2.93, 1.29), (-2.93, 1.74), (-4.04, 1.74)],
            0.006,
            OCHRE.shaded(0.6),
            True,
            -0.0012,
        )
    t.box((ENDS[0] + 0.004, BACK), (-y0, y0), (PLATE - 0.004, FLOOR - 0.008), DULL)
    t.boards(
        "top",
        (ENDS[0] + 0.004, BACK - 0.002),
        (-y0 + 0.004, y0 - 0.004),
        (FLOOR - 0.012, FLOOR + 0.004),
        9,
        FLOORING,
        seed=5,
        spread=0.13,
        groove=0.004,
        plain=True,
    )
    # A bucket painted as she is, and a few lumps the shovel dropped.
    bx, by = -3.42, 0.3
    side_ = [
        (0.0, 0.0),
        (0.0, 0.098),
        (0.012, 0.1),
        (0.235, 0.136),
        (0.24, 0.141),
        (0.246, 0.136),
        (0.23, 0.13),
        (0.03, 0.095),
        (0.03, 0.0),
    ]
    t.turned((bx, by, FLOOR + 0.004), (bx, by, 9), side_, YELLOW.shaded(0.92), 24, caps=False)
    with t.fine():
        bail = [
            (bx + 0.139 * math.cos(a), by + 0.02, FLOOR + 0.225 - 0.05 * math.sin(a))
            for a in (math.pi * k / 10 for k in range(11))
        ]
        bail = [
            (
                p[0],
                by + 0.139 * math.sin(math.pi * k / 10),
                FLOOR + 0.23 + 0.012 * math.sin(math.pi * k / 10),
            )
            for k, p in enumerate(bail)
        ]
        t.pipe([Vector(p) for p in bail], 0.0045, WORN, 6, 0)
        for d in (-0.139, 0.139):
            t.ball((bx + d, by, FLOOR + 0.225), 0.013, WORN, 8)
        rng = random.Random(14)
        for _ in range(16):
            u, v, r = rng.uniform(-4.1, -3.3), rng.uniform(-0.42, 0.3), rng.uniform(0.008, 0.024)
            t.ball((u, v, FLOOR + 0.004 + r * 0.5), r, COAL, 6, 0.7)
    shovel(t, (BACK - 0.2, -0.36, FLOOR + 0.004), 172.0, 78.0)


def reverser(t: Train) -> None:
    """The screw her driver reverses her with, on the left: two bright bars on the locker, the block that runs between them and
    moves the long rod outside, and the wheel that turns it. Beside it the clock of the brakes' air, its valve, and the
    driver's tap for the brakes."""
    y0, y1 = 0.515, 0.6
    middle, z = (y0 + y1) / 2, 2.142
    for low in (2.056, 2.2):
        t.box((-4.0, -3.12), (y0, y1), (low, low + 0.028), BRIGHT.shaded(0.95), 0.003)
    t.box((-4.012, -3.985), (y0 - 0.004, y1 + 0.004), (2.05, 2.234), GEAR, 0.004)
    t.box((-3.2, -3.04), (y0 + 0.004, y1 - 0.004), (2.05, 2.2), OCHRE, 0.006)
    t.tube((-3.99, middle, z), (-3.2, middle, z), 0.022, GEAR.shaded(1.2), 12)
    with t.fine():
        t.coil((-3.98, middle, z), (-3.7, middle, z), 0.0235, 17, 0.0055, WORN)
        t.coil((-3.46, middle, z), (-3.22, middle, z), 0.0235, 14, 0.0055, WORN)
        for u in (-3.93, -3.1):
            nut(t, (u, middle, 2.23), (0, 0, 1), BRIGHT, 0.0145)
    # The block and the rod that goes on outside.
    plate = rounded([(-3.72, 2.052), (-3.48, 2.052), (-3.48, 2.222), (-3.72, 2.222)], 0.024, 4)
    t.sheet("side", plate, (y0 - 0.022, y0 - 0.004), BRIGHT, bevel=0.004)
    with t.fine():
        t.turned(
            (-3.6, y0 - 0.022, z),
            (-3.6, -9, z),
            [(0, 0.034), (0.006, 0.034), (0.008, 0.026)],
            BRIGHT,
            18,
        )
        t.turned(
            (-3.6, y0 - 0.028, z),
            (-3.6, -9, z),
            [(0, 0.026), (0.022, 0.026), (0.024, 0.015), (0.036, 0.014), (0.037, 0.0)],
            BRIGHT,
            6,
        )
    t.box((-3.7, -3.5), (y0 + 0.004, 0.7), (2.085, 2.198), GEAR, 0.006)
    t.sheet(
        "side",
        [(-3.66, 2.074), (CAB[1] - 0.012, 2.074), (CAB[1] - 0.012, 2.131), (-3.66, 2.131)],
        (0.7, 0.72),
        GEAR.shaded(1.2),
        bevel=0.002,
    )
    t.handwheel((-4.075, middle, z), (-1, 0, 0), 0.158, WORN, 5)
    t.tube((-3.99, middle, z), (-4.1, middle, z), 0.018, BRIGHT, 10)
    with t.fine():
        nut(t, (-4.1, middle, z), (-1, 0, 0), BRIGHT, 0.017)
    # The clock and the valve stand on an ochre post against the cab's side.
    way = Vector((-1, -0.42, 0)).normalized()
    t.box((-3.03, -3.0), (0.86, CAB_Y - 0.0155), (2.05, 2.62), OCHRE)
    for h, r, deep in ((2.758, 0.086, 0.075), (2.47, 0.08, 0.085)):
        foot = Vector((-3.03, 0.835, h))
        t.tube(foot, foot + Vector((0.06, 0.08, 0)), 0.02, OLD_BRASS, 10)
        case = [
            (0.0, 0.03),
            (0.0, r * 0.94),
            (0.006, r),
            (0.016, r * 1.08),
            (0.022, r),
            (deep, r),
            (deep + 0.006, r * 0.95),
            (deep + 0.006, 0.0),
        ]
        t.turned(foot, foot + way, case, OLD_BRASS, 28, caps=False)
        end = foot + way * (deep + 0.0065)
        across = Vector((0, 0, 1)).cross(way)
        with t.fine():
            if h > 2.6:
                t.turned(
                    end,
                    end + way,
                    [(0.0, r * 0.86), (0.0008, r * 0.86)],
                    Paint((240, 238, 230)),
                    28,
                )
                on = lambda u, v, e=end, a=across, r=r: (
                    e + a * u * r + Vector((0, 0, v * r)) + way * 0.0016
                )
                for s in (-1, 1):
                    for k in range(9):
                        a = math.radians(-60.0 + 15.0 * k)
                        ends = [
                            on(s * (0.12 + m * math.cos(a)), m * math.sin(a) - 0.05)
                            for m in (0.58, 0.68)
                        ]
                        t.bar(ends, 0.0022, 0.0006, INK, way)
                    t.bar([on(-s * 0.02, -0.58), on(s * 0.52, 0.14)], 0.0036, 0.001, INK, way)
                for k in range(3):
                    t.bar(
                        [on(-0.14 + 0.14 * k, 0.03), on(-0.1 + 0.14 * k, 0.13)],
                        0.004,
                        0.0006,
                        INK,
                        way,
                    )
            else:
                t.turned(end, end + way, [(0.0, r * 0.86), (0.0008, r * 0.86)], BRASS, 28)
                on = lambda u, v, e=end, a=across, r=r: (
                    e + a * u * r + Vector((0, 0, v * r)) + way * 0.0018
                )
                t.face(
                    [
                        on(u, v)
                        for u, v in ((-0.62, 0.42), (0.62, 0.42), (0.62, -0.3), (-0.62, -0.3))
                    ],
                    OLD_BRASS.shaded(0.62),
                    way,
                )
                for k in range(6):
                    v = 0.33 - 0.11 * k
                    t.bar(
                        [on(-0.52, v) + way * 0.0004, on(0.5 - 0.06 * (k % 3), v) + way * 0.0004],
                        0.0034,
                        0.0004,
                        BRASS,
                        way,
                    )
    with t.fine():
        for k in (0, 1):
            a = Vector((-3.06 - 0.012 * k, 0.8 + 0.03 * k, 2.665))
            t.turned(
                a + Vector((0, 0, 0.012)),
                a - Vector((0, 0, 1)),
                [(0, 0.011), (0.03, 0.011)],
                BRASS,
                6,
            )
            line = [
                a,
                a - Vector((0, 0, 0.07)),
                (-3.15 - 0.03 * k, 0.8 + 0.035 * k, 2.52),
                (-3.17 - 0.03 * k, 0.8 + 0.035 * k, 2.34),
                (-3.22 - 0.03 * k, 0.8 + 0.03 * k, 2.2),
                (-3.22 - 0.03 * k, 0.8 + 0.03 * k, 2.05),
            ]
            t.pipe(curved([Vector(p) for p in line], 3), 0.0075, COPPER, 7, 0)
        lean = [
            (-3.25, 0.76, 2.09),
            (-3.22, 0.74, 2.24),
            (-3.1, 0.75, 2.27),
            (CAB[1] - 0.02, 0.77, 2.31),
        ]
        t.pipe(curved([Vector(p) for p in lean], 4), 0.0075, COPPER, 7, 0)
    # The driver's brake valve: a drilled brass disc with a handle, and two fat pipes to the floor.
    x, y, h = -3.6, 0.43, 1.905
    with t.fine():
        t.box((x - 0.04, x + 0.04), (y + 0.02, y0 + 0.002), (h - 0.03, h + 0.035), OLD_BRASS, 0.006)
        t.turned(
            (x, y + 0.03, h),
            (x, -9, h),
            [
                (0, 0.05),
                (0.014, 0.052),
                (0.018, 0.048),
                (0.03, 0.05),
                (0.034, 0.044),
                (0.036, 0.018),
                (0.06, 0.016),
            ],
            BRASS,
            22,
        )
        for a in range(10):
            p = around((x, y - 0.0045, h), (0, -1, 0), 0.036, 10)[a]
            t.turned(p, p - Vector((0, 1, 0)), [(0, 0.0042), (0.0006, 0.0042)], SOOT, 6)
        t.bar(
            [
                (x + 0.04, y - 0.02, h - 0.012),
                (x - 0.02, y - 0.022, h + 0.004),
                (x - 0.12, y - 0.026, h + 0.07),
            ],
            0.008,
            0.02,
            WORN,
            (0, 0, 1),
        )
        for u, lean_ in ((-0.05, -0.012), (0.045, 0.014)):
            t.turned(
                (x + u, y + 0.012, h - 0.045),
                (x + u, y + 0.012, -9),
                [
                    (-0.035, 0.022),
                    (0, 0.022),
                    (0.002, 0.03),
                    (0.03, 0.03),
                    (0.032, 0.022),
                    (0.05, 0.021),
                ],
                BRASS,
                6,
            )
            line = [
                (x + u, y + 0.012, h - 0.09),
                (x + u + lean_, y + 0.012, 1.7),
                (x + u - lean_, y + 0.016, 1.45),
                (x + u, y + 0.012, FLOOR),
            ]
            t.pipe(curved([Vector(p) for p in line], 3), 0.0185, COPPER, 10, 0)
        # Before it the iron catch of the sanding gear and a brass block on the floor.
        catch = ribbon_of([(-3.98, 1.72), (-3.86, 1.735), (-3.83, 1.7), (-3.835, 1.56)], 0.034)
        t.sheet("side", catch, (y0 - 0.05, y0 - 0.032), GEAR, bevel=0.003)
        t.tube((-3.835, y0, 1.6), (-3.835, y0 - 0.052, 1.6), 0.014, GEAR.shaded(1.3), 8)
        t.box((-3.33, -3.23), (0.42, 0.48), (1.32, 1.375), OLD_BRASS, 0.004)
        t.tube((-3.28, 0.45, FLOOR), (-3.28, 0.45, 1.32), 0.016, BRASS, 8)
        t.tube((-3.28, 0.45, 1.3), (-3.2, 0.4, 1.29), 0.011, BRASS, 8)


# Her ends


def lobed(wide: float, high: float) -> Callable[[float], Outline]:
    """The rings of the panel on a buffer beam, whose ends bulge out in a half round between two cusps."""
    end, turn, bulge_ = wide - 0.1, 0.048, 0.06
    cusp = (end + 0.043, bulge_)

    def ring(d: float) -> Outline:
        d = max(d, 0.0008)
        half = [*arc(end, high - turn, turn - d if turn > d + 0.002 else 0.002, 90.0, 6.0, 5)]
        half += arc(cusp[0], cusp[1], d, 176.0, 266.0, 4)
        half += arc(end + 0.04, 0.0, bulge_ - d, 86.0, -86.0, 12)
        half += arc(cusp[0], -cusp[1], d, 94.0, 184.0, 4)
        half += arc(end, turn - high, turn - d if turn > d + 0.002 else 0.002, -6.0, -90.0, 5)
        return [*half, *((-u, -v) for u, v in half)]

    return ring


def beam(t: Train, x: float, half: float, way: int, panel: bool = True) -> None:
    """A crimson buffer beam seen end on, with Stroudley's vermilion panel in front, between its lines in yellow, black and
    cream, and his long buffers, whose crimson barrels have black hoops."""
    low, middle = 0.915, 1.075
    t.box(
        (x - way * 0.03, x) if way > 0 else (x, x - way * 0.03),
        (-half, half),
        (low, PLATE - 0.016),
        CRIMSON,
    )
    with t.fine():
        for h, tall in ((PLATE - 0.0235, 0.0145), (low, 0.008)):
            t.box(tuple(sorted((x, x + way * 0.0012))), (-half, half), (h, h + tall), INK)
    if panel:
        ring = lobed(0.6, 0.108)
        at = lambda d: [(y, middle + z) for y, z in ring(d)]
        name = "front" if way > 0 else "back"
        t.sheet("front", at(0.036), tuple(sorted((x, x + way * 0.0014))), VERMILION)
        lined(
            t,
            name,
            x + way * 0.0004,
            at,
            [(0.0, 0.0085, YELLOW), (0.0085, 0.027, INK), (0.027, 0.037, CREAM)],
            CRIMSON,
            0.0024,
            1.0,
        )
    stages = (
        ((0.0, 0.158), (0.014, 0.16), (0.022, 0.156), CRIMSON),
        ((0.022, 0.156), (0.026, 0.141), (0.055, 0.137), (0.062, 0.116), CRIMSON),
        ((0.062, 0.114), (0.1, 0.112), CRIMSON),
        ((0.1, 0.112), (0.1, 0.118), (0.117, 0.118), (0.117, 0.112), JET),
        ((0.117, 0.112), (0.166, 0.112), CRIMSON),
        ((0.166, 0.112), (0.166, 0.118), (0.182, 0.118), (0.182, 0.112), JET),
        ((0.182, 0.112), (0.215, 0.112), CRIMSON),
        ((0.215, 0.112), (0.219, 0.127), (0.246, 0.129), (0.251, 0.124), (0.251, 0.08), JET),
        ((0.24, 0.079), (0.405, 0.079), BRIGHT),
    )
    head = (
        (0.392, 0.082),
        (0.41, 0.094),
        (0.428, 0.13),
        (0.436, 0.15),
        (0.448, 0.153),
        (0.458, 0.15),
        (0.466, 0.13),
        (0.478, 0.085),
        (0.485, 0.03),
        (0.486, 0.0),
    )
    for y in (-0.8715, 0.8715):
        for *shape, paint in stages:
            t.turned((x, y, 1.06), (x + way, y, 1.06), shape, paint, 28, caps=False)
        t.turned((x, y, 1.06), (x + way, y, 1.06), head, BRIGHT, 36, caps=False)
        with t.fine():
            for a in (0.0935, 0.1175, 0.1595, 0.1825):
                t.turned(
                    (x, y, 1.06),
                    (x + way, y, 1.06),
                    [(a, 0.1128), (a + 0.0055, 0.1128)],
                    YELLOW,
                    28,
                    caps=False,
                )
            t.bolts(
                around((x + way * 0.022, y, 1.06), (way, 0, 0), 0.149, 4, 45.0),
                (way, 0, 0),
                CRIMSON.shaded(1.25),
                0.0105,
            )


def coupling(t: Train, x: float, way: int) -> None:
    """The bright hook in the middle of the beam, the long link that hangs from it and another at its end."""
    z = 1.06
    shape = [
        (-0.02, -0.032),
        (0.1, -0.034),
        (0.15, -0.07),
        (0.205, -0.066),
        (0.236, -0.02),
        (0.232, 0.042),
        (0.206, 0.085),
        (0.19, 0.094),
    ]
    shape += [
        (0.182, 0.07),
        (0.188, 0.028),
        (0.172, 0.0),
        (0.146, 0.004),
        (0.12, 0.03),
        (0.09, 0.036),
        (-0.02, 0.036),
    ]
    t.sheet(
        "side",
        [(x + way * u, z + v) for u, v in rounded(shape, 0.012, 3)],
        (-0.021, 0.021),
        BRIGHT,
        bevel=0.005,
    )
    with t.fine():
        t.turned((x, 0, z), (x + way, 0, z), [(0, 0.058), (0.012, 0.058), (0.016, 0.05)], WORN, 24)
        at = Vector((x + way * 0.07, 0, z))
        t.tube(at - Vector((0, 0.03, 0)), at + Vector((0, 0.03, 0)), 0.015, BRIGHT, 10)

    # The link's eyes hold on a pin through the hook, and its foot goes round a pin in the next one.
    def link(top: Vector, foot: Vector, wide: float, r: float) -> None:
        down = (foot - top).normalized()
        turn_ = [math.pi * k / 8 for k in range(9)]
        bow = [
            foot - down * wide + down * wide * math.sin(a) + Vector((0, wide * math.cos(a), 0))
            for a in turn_
        ]
        t.pipe([top + Vector((0, wide, 0)), *bow, top - Vector((0, wide, 0))], r, BRIGHT, 10, 0)

    eye = Vector((x + way * 0.165, 0, z - 0.032))
    low = eye + Vector((way * 0.018, 0, -0.33))
    link(eye, low, 0.046, 0.0165)
    with t.fine():
        t.tube(eye - Vector((0, 0.074, 0)), eye + Vector((0, 0.074, 0)), 0.019, BRIGHT, 12)
        for y in (-0.046, 0.046):
            t.turned(
                eye + Vector((0, y - 0.014, 0)),
                eye + Vector((0, y + 1, 0)),
                [(0, 0.031), (0.028, 0.031)],
                BRIGHT,
                14,
            )
        # The last link hangs from the first, turned a quarter round.
        a, r = low + Vector((0, 0, 0.0325)), 0.0135
        oval = rounded([(-0.036, 0.0), (0.036, 0.0), (0.036, -0.2), (-0.036, -0.2)], 0.035, 5)
        t.pipe([a + Vector((u, 0, v + 0.012)) for u, v in oval], r, BRIGHT, 9, 0, closed=True)


def lamp_iron(t: Train, x: float, y: float, way: int) -> None:
    """The iron a lamp is hung on, bent up from a foot on the plate; `way` is where it looks."""
    iron = [
        (-0.024, PLATE),
        (0.024, PLATE),
        (0.0185, 1.385),
        (0.012, 1.404),
        (0.0, 1.41),
        (-0.012, 1.404),
        (-0.0185, 1.385),
    ]
    with t.faint(DECK, 0.3):
        t.sheet("front", [(y + u, v) for u, v in iron], tuple(sorted((x, x - way * 0.009))), WORN)
    with t.fine():
        t.box(
            tuple(sorted((x, x - way * 0.085))),
            (y - 0.024, y + 0.024),
            (PLATE, PLATE + 0.009),
            WORN,
            0.002,
        )
        nut(t, (x - way * 0.055, y, PLATE + 0.009), (0, 0, 1), WORN, 0.013)


def brake_hose(t: Train, x: float, y: float, way: int) -> None:
    """The pipe of the brakes comes out under a beam, with a tap and a hose that hangs with its brass end hooked up."""
    at = lambda u, v, h: Vector((x + way * u, y + v, h))
    t.pipe(
        [at(-0.269, 0, 0.86), at(0.031, 0, 0.86), at(0.091, 0, 0.9)],
        0.021,
        CRIMSON.shaded(0.8),
        10,
        0.05,
    )
    with t.fine():
        t.turned(
            at(-0.069, 0, 0.86),
            at(9, 0, 0.86),
            [(0, 0.024), (0.004, 0.03), (0.05, 0.03), (0.054, 0.024)],
            OLD_BRASS,
            12,
        )
        t.bar(
            [at(-0.042, 0, 0.89), at(-0.042, 0, 0.905), at(-0.042, 0.075, 0.91)],
            0.016,
            0.008,
            WORN,
            (0, 0, 1),
        )
    line = [
        (0.086, 0, 0.895),
        (0.121, 0, 0.89),
        (0.151, -0.005, 0.83),
        (0.156, -0.03, 0.7),
        (0.131, -0.07, 0.56),
        (0.091, -0.11, 0.49),
        (0.051, -0.14, 0.5),
    ]
    hose(t, curved([at(*p) for p in line], 5), 0.0235, INK, 0.03, WORN)
    with t.fine():
        p = at(*line[-1])
        t.turned(
            p,
            p + Vector((-0.04 * way, -0.03, 0.012)),
            [(0, 0.025), (0.03, 0.027), (0.034, 0.034), (0.066, 0.034), (0.07, 0.02)],
            OLD_BRASS,
            14,
        )


def front(t: Train) -> None:
    """The beam before her with all it carries, and under it the bar between the guard irons."""
    x = ENDS[1]
    beam(t, x, 1.13, 1)
    coupling(t, x, 1)
    lamp_iron(t, 3.505, 0.0, 1)
    brake_hose(t, x, 0.3, 1)
    # A bar ties the two guard irons together under the plate, on a strut to the frames.
    t.box((2.925, 2.96), (-0.75, 0.75), (0.575, 0.645), CRIMSON.shaded(0.85), 0.004)
    with t.both_sides():
        t.bar(
            [(2.95, 0.7, 0.62), (3.3, FRAME + 0.03, 1.1)],
            0.028,
            0.05,
            CRIMSON.shaded(0.75),
            (1, 0, 0),
        )
        with t.fine():
            t.bolts([(2.96, y_, 0.61) for y_ in (0.7, 0.735)], (1, 0, 0), CRIMSON, 0.012)


# Her tender, about its own middle: what it runs on

AXLES = (2.494, 0.358, -1.766)
AXLE_R = 0.684
TENDER = (-3.033, 3.739)
"""The face of its beam behind and the edge of its plate before her engine."""
TENDER_HEM = [
    (TENDER[0], 0.915),
    (-3.006, 0.915),
    (-2.97, 0.925),
    (-2.94, 0.955),
    (-2.926, 1.0),
    (-2.911, 1.055),
    (-2.876, 1.09),
    (-2.816, VALANCE),
    (3.424, VALANCE),
    (3.49, 1.09),
    (3.54, 1.055),
    (3.561, 1.0),
    (3.561, 0.935),
    (3.54, 0.88),
    (3.49, 0.845),
    (3.444, 0.835),
    (TENDER[1], 0.835),
]
PULL = 0.473
"""How high the rod of its brakes runs, and how far out."""
PULL_Y = 0.905


def tender_wheels(t: Train) -> None:
    for k, x in enumerate(AXLES):
        carrying(t, x, AXLE_R, 8.0 + 9.0 * k)


def tender_frames(t: Train) -> None:
    """The frames inside the wheels with an axle's box and a spring under it at each of them, what ties them together, and the
    part of the tank that hangs down between them."""
    low = 0.66
    foot = [(-2.98, 0.93), (-2.74, 0.9), (-2.5, 0.74)]
    for x in AXLES[::-1]:
        foot += [(x - 0.42, low), (x - 0.34, 0.44), (x - 0.137, 0.44), (x - 0.137, 0.88)]
        foot += [(x + 0.137, 0.88), (x + 0.137, 0.44), (x + 0.34, 0.44), (x + 0.42, low)]
    foot += [(3.22, 0.7), (3.4, 0.86), (3.66, 0.92)]
    with t.both_sides():
        t.sheet(
            "side",
            [*foot, (3.66, 1.216), (-2.98, 1.216)],
            (FRAME, FRAME + 0.028),
            CLARET.shaded(0.8),
        )
        for x in AXLES:
            axlebox(t, x, AXLE_R)
            underhung(t, x, AXLE_R, 0.41, 0.46)
        rows = [
            (u, FRAME + 0.028, h)
            for u in (1.14, 1.42, 1.7, -0.98, -0.7, -0.42)
            for h in (0.74, 1.05)
        ]
        with t.fine():
            t.bolts(rows, (0, 1, 0), CLARET.shaded(1.1), 0.016)
    for x in (-2.75, -0.7, 1.42, 3.1):
        t.box((x - 0.016, x + 0.016), (-FRAME, FRAME), (0.72, 1.21), DUSK)
    t.box((-2.3, 2.9), (-0.56, 0.56), (0.97, 1.22), DULL)
    # The drag box before it takes the pull, with a buffer on each side of the bar.
    t.box((3.42, 3.7), (-FRAME, FRAME), (0.86, 1.2), DUSK, 0.006)
    t.box((3.5, 3.9), (-0.05, 0.05), (0.99, 1.04), GEAR, 0.008)
    for y in (-0.36, 0.36):
        shape = [
            (0, 0.075),
            (0.03, 0.075),
            (0.034, 0.055),
            (0.05, 0.05),
            (0.055, 0.085),
            (0.07, 0.085),
            (0.076, 0.07),
        ]
        t.turned((3.69, y, 1.01), (9, y, 1.01), shape, WORN, 18)
    with t.fine():
        t.tube((3.72, 0, 0.93), (3.72, 0, 1.1), 0.03, WORN, 12)


def tender_brakes(t: Train) -> None:
    """A block behind every wheel on its hanger and the long rods outside the wheels that pull them all, from a shaft before
    the leading pair that the hand brake turns."""
    fore = 3.36
    feet = [x - 0.735 for x in AXLES]
    with t.both_sides():
        for x, foot in zip(AXLES, feet, strict=True):
            top = x - 0.745
            hang = [(top, 1.03), (top - 0.014, 0.82), (top - 0.006, 0.63), (foot, PULL)]
            for y in (0.765, 0.835):
                shape = ribbon_wide(hang, (0.1, 0.104, 0.076, 0.064))
                t.sheet("side", shape, (y - 0.007, y + 0.007), GEAR.shaded(0.85), bevel=0.002)
            shoe = [
                *arc(x, AXLE_R, AXLE_R + 0.012, 166, 201, 7),
                *arc(x, AXLE_R, AXLE_R + 0.076, 199, 168, 5),
            ]
            t.sheet("side", shoe, (0.69, 0.81), BLOCKS, bevel=0.006)
            t.tube((top, FRAME, 1.03), (top, 0.86, 1.03), 0.03, GEAR, 10)
            t.turned(
                (top, 0.842, 1.03),
                (top, 9, 1.03),
                [(0, 0.03), (0.014, 0.03), (0.02, 0.022)],
                WORN,
                12,
            )
            t.turned(
                (top - 0.008, 0.75, 0.66),
                (top, 9, 0.66),
                [(0, 0.024), (0.094, 0.024), (0.1, 0.018)],
                WORN,
                10,
            )
            t.tube((foot, 0.745, PULL), (foot, PULL_Y + 0.032, PULL), 0.022, WORN, 12)
            t.box(
                (foot - 0.06, foot + 0.2),
                (PULL_Y - 0.019, PULL_Y + 0.019),
                (PULL - 0.031, PULL + 0.031),
                GEAR.shaded(1.15),
                0.007,
            )
            with t.fine():
                nut(t, (foot, PULL_Y + 0.02, PULL), (0, 1, 0), WORN, 0.023)
                for u in (0.09, 0.155):
                    t.bolts([(foot + u, PULL_Y + 0.019, PULL)], (0, 1, 0), WORN, 0.013)
        for a, b in pairwise([fore, *feet]):
            t.box(
                (b + 0.1, a),
                (PULL_Y - 0.009, PULL_Y + 0.009),
                (PULL - 0.024, PULL + 0.024),
                GEAR.shaded(1.1),
                0.003,
            )
        # The nut the rods are drawn up by stands behind the middle wheel.
        u = feet[1] - 0.5
        t.tube((u, PULL_Y, PULL), (u + 0.24, PULL_Y, PULL), 0.03, GEAR.shaded(1.2), 6)
        t.bar(
            [(3.33, PULL_Y - 0.035, 0.69), (fore, PULL_Y - 0.035, PULL - 0.02)],
            0.03,
            0.07,
            GEAR,
            (1, 0, 0),
        )
        t.turned(
            (fore, 0.83, PULL),
            (fore, 9, PULL),
            [(0, 0.024), (0.1, 0.024), (0.106, 0.018)],
            WORN,
            12,
        )
        # Behind the last wheel a crimson iron sweeps down to the rail from under the beam.
        line = [
            (-2.95, 0.93),
            (-2.95, 0.72),
            (-2.93, 0.56),
            (-2.86, 0.4),
            (-2.74, 0.27),
            (-2.6, 0.17),
            (-2.5, 0.085),
        ]
        line = smooth(line, 2)
        t.sheet(
            "side",
            ribbon_wide(line, [0.058] * (len(line) - 2) + [0.066, 0.075]),
            (0.735, 0.76),
            CRIMSON.shaded(0.9),
            bevel=0.004,
        )
        t.box((-2.985, -2.915), (0.6, 0.79), (0.84, 0.92), CRIMSON.shaded(0.7), 0.006)
        with t.fine():
            nut(t, (-2.915, 0.745, 0.88), (1, 0, 0), CRIMSON, 0.019)
    t.tube((3.33, -PULL_Y, 0.69), (3.33, PULL_Y, 0.69), 0.034, GEAR, 14)


def tender_plate(t: Train) -> None:
    """The plate the tank stands on, its valances and the two steps on each side up to the footplate."""
    t.sheet("top", rect(*TENDER, -EDGE, EDGE), (PLATE - 0.016, PLATE), DECK)
    b = TENDER[1]
    valances(t, TENDER_HEM, TENDER, [*TENDER_HEM[:-1], (b, 0.836), (b, PLATE - 0.03)])
    step(t, 3.444, b)
    leg = [(3.734, 0.75), (3.544, 0.75), (3.374, 0.357), (3.564, 0.357)]
    with t.both_sides():
        t.sheet("side", leg, (1.1, 1.112), CRIMSON)
        with t.fine():
            for (u0, h0), (u1, h1), by in ((leg[1], leg[2], 0.007), (leg[3], leg[0], -0.007)):
                t.lining(
                    "left",
                    1.112,
                    [(u0 + by, h0), (u1 + by, h1)],
                    0.0085,
                    YELLOW.shaded(0.86),
                    False,
                )
        t.box((3.3, 3.585), (1.09, 1.29), (0.337, 0.357), DULL, 0.003)
        with t.faint(DULL, 0.3):
            t.box((3.306, 3.579), (1.115, 1.284), (0.357, 0.3595), TREAD)
        t.box((3.3, 3.585), (1.282, 1.29), (0.337, 0.374), WORN)
        t.bar(
            [(3.45, 1.1, 0.4), (3.38, 0.8, 0.9), (3.36, FRAME + 0.02, 1.0)],
            0.04,
            0.014,
            CLARET.shaded(0.7),
            (1, 0, 0),
        )
        with t.fine():
            t.bolts(
                [(u, 1.112, 0.72) for u in (3.57, 3.68)], (0, 1, 0), CRIMSON.shaded(1.15), 0.013
            )


# Her tender's tank

TANK = (-2.626, 3.429)
"""Its back and the fronts of its two arms, which reach forward beside the fireman's footplate."""
TANK_Y = 0.945
CORNER = (0.17, 0.10)
"""The rounds of its corners behind and in front."""
SHEET = 3.28
"""Where the sheet stands between the arms that the coal is shovelled through."""
ARM = 0.55
TOP = 2.3
"""Where the sides end and the rim begins to flare out, and how high the top of the tank lies within the rim."""
DECKING = 2.355
FLARE = (
    (TOP, 0.0),
    (2.328, 0.014),
    (2.367, 0.035),
    (2.378, 0.04),
    (2.425, 0.082),
    (2.436, 0.088),
    (2.478, 0.104),
    (2.496, 0.1),
)
RIM = 2.496

Spot = tuple[Vector, Vector, float]


def flare(z: float) -> float:
    """How far the rim stands out at a height."""
    if z <= TOP:
        return 0.0
    for (a, p), (b, q) in pairwise(FLARE):
        if z <= b:
            return p + (q - p) * (z - a) / (b - a)
    return FLARE[-1][1]


def around_tank() -> list[Spot]:
    """The line of the tank's sides seen from above, from the inner end of its left arm's front round behind to the right
    one's: each point, the way out from there and how high the rim is, which dies away round the corners in front."""
    left: list[Spot] = [
        (Vector((TANK[1], y)), Vector((1, 0)), TOP + 0.001) for y in (ARM, 0.7, 0.835)
    ]
    r = CORNER[1]
    for turn, high in (
        (90, 2.303),
        (75, 2.327),
        (60, 2.358),
        (45, 2.393),
        (30, 2.428),
        (15, 2.457),
        (0, 2.474),
    ):
        way = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn))))
        left.append((Vector((TANK[1] - r, TANK_Y - r)) + way * r, way, high))
    left += [
        (Vector((x, TANK_Y)), Vector((0, 1)), h)
        for x, h in ((3.27, 2.484), (3.19, 2.492), (3.08, RIM), (0.42, RIM))
    ]
    r = CORNER[0]
    for k in range(9):
        a = math.pi / 2 * k / 8
        way = Vector((-math.sin(a), math.cos(a)))
        left.append((Vector((TANK[0] + r, TANK_Y - r)) + way * r, way, RIM))
    flip = lambda v: Vector((v.x, -v.y))
    return left + [(flip(p), flip(way), high) for p, way, high in left[::-1]]


def strip(
    t: Train,
    spots: Sequence[Spot],
    low: Callable[[float], float],
    high: Callable[[float], float],
    paint: Paint,
    lift: float = 0.0,
    inside: bool = False,
    steps: int = 1,
) -> None:
    """A band along the tank between two heights, each a function of how high its rim is there."""
    s = -1 if inside else 1
    rows = []
    for p, way, crest in spots:
        a, b = low(crest), high(crest)
        row = []
        for k in range(steps + 1):
            z = a + (b - a) * k / steps
            out = flare(z) + s * lift * 0.75
            row.append(Vector((*(p + way * out), z - (s * lift * 0.66 if z > TOP else 0.0))))
        rows.append(row)
    for (one, two), (a, b) in zip(pairwise(rows), pairwise(spots), strict=True):
        way = Vector((*(a[1] + b[1]), 0)) * s
        for k in range(steps):
            if max((one[k + 1] - one[k]).length, (two[k + 1] - two[k]).length) > 0.0008:
                t.face([one[k], two[k], two[k + 1], one[k + 1]], paint, way)


def tank(t: Train) -> None:
    """The tank: olive sides with rounded corners round their ochre panels, and a rim that flares out over them, lined like
    them under a thick bead, and sweeps down round the corners in front."""
    spots = around_tank()
    flat = lambda z: lambda crest: z
    strip(t, spots, flat(PLATE), flat(TOP), OLIVE)
    brim = [s for s in spots if s[2] > TOP + 0.0015]
    half = len(brim) // 2
    low = [s for s in spots if s[2] < DECKING]
    for ends in (low[: len(low) // 2], low[len(low) // 2 :]):
        for (p, way, _), (q, other, _) in pairwise(ends):
            t.face(
                [(*p, TOP), (*q, TOP), (*q, DECKING - 0.001), (*p, DECKING - 0.001)],
                OLIVE,
                (*(way + other), 0),
            )
    strip(t, brim, flat(TOP), lambda c: min(2.328, c), OLIVE)
    # From afar the lines along the rim run together into one dark colour.
    dark = INK.towards(OCHRE, 0.32)
    strip(t, brim, lambda c: min(2.328, c), lambda c: max(min(2.328, c), c - 0.018), dark, steps=3)
    with t.fine():
        strip(
            t,
            brim,
            lambda c: min(2.328, c),
            lambda c: max(min(2.328, c), c - 0.018),
            INK,
            0.001,
            steps=3,
        )
    strip(t, brim, lambda c: max(min(2.328, c), c - 0.018), lambda c: c, OLIVE)
    # From where the rim is high enough an ochre band runs along it between two cream lines.
    foot, head = 2.378, lambda c: max(2.378, c - 0.071)
    lit = [s for s in brim if s[2] > 2.44]
    with t.fine():
        strip(t, lit, flat(foot), head, OCHRE, 0.002, steps=2)
        strip(t, brim, lambda c: min(2.328, c), lambda c: min(2.338, c), RED, 0.0022)
        strip(t, lit, flat(foot - 0.011), flat(foot), CREAM, 0.0022)
        strip(t, lit, head, lambda c: head(c) + 0.011, CREAM, 0.0022)
    edge = [Vector((*(p + way * (flare(c) - 0.008)), c - 0.006)) for p, way, c in brim]
    with t.fine():
        t.pipe(edge, 0.02, OLIVE, 10, 0)
    t.pipe(edge, 0.0185, OLIVE.shaded(0.8).as_("matte"), 6, 0)
    strip(
        t,
        [(p - way * 0.009, way, c) for p, way, c in brim],
        flat(2.33),
        lambda c: max(2.33, c - 0.004),
        LEAD,
        0.0,
        True,
        3,
    )
    for name_, s in (("left", 1), ("right", -1)):
        for a, b in ((0.506, 3.191), (-2.397, 0.317)):
            framed(t, name_, s * TANK_Y, oblong((a, b), (1.38, 2.209), 0.036))
            with t.fine():
                for h in (1.349, 2.25):
                    for u in spacing(a + 0.02, b - 0.02, 0.44):
                        head_ = [(0.0, 0.0085), (0.0042, 0.0078), (0.0052, 0.0)]
                        t.turned((u, s * TANK_Y, h), (u, s * 9, h), head_, WORN, 8, caps=False)
    framed(t, "back", TANK[0], oblong((-0.76, 0.76), (1.38, 2.209), 0.036))
    # The rivets of the rim stand in a row all round within it, and in pairs where its plates join.
    with t.fine():
        rows = []
        for one in (brim[:half], brim[half:]):
            line = [
                Vector((*(p + way * (flare(c - 0.036) - 0.0095)), c - 0.036))
                for p, way, c in one[4:-4]
            ]
            rows += strung(line, 0.095)
        for p in rows:
            way = (
                Vector((0, -math.copysign(1, p.y), 0.55))
                if abs(p.y) > 0.85
                else Vector((1, 0, 0.55))
            )
            t.turned(
                p,
                p + way,
                [(0, 0.015), (0.006, 0.012), (0.0095, 0.0)],
                LEAD.shaded(1.12),
                7,
                caps=False,
            )
        for x in (-1.75, 0.12, 1.95):
            for s in (-1, 1):
                for u in (x - 0.03, x + 0.03):
                    for h in (2.385, 2.42):
                        at = Vector((u, s * (TANK_Y + flare(h) - 0.0095), h))
                        t.turned(
                            at,
                            at + Vector((0, -s, 0.7)),
                            [(0, 0.014), (0.009, 0.0)],
                            LEAD.shaded(1.12),
                            6,
                            caps=False,
                        )
    top_plate(t)
    with t.both_sides():
        # The inner side of each arm.
        t.sheet("side", rect(SHEET, TANK[1], PLATE, DECKING - 0.012), (ARM, ARM + 0.01), OLIVE)
        t.box((SHEET, TANK[1] + 0.012), (ARM - 0.002, ARM + 0.01), (DECKING - 0.012, DECKING), LEAD)


def top_plate(t: Train) -> None:
    """The top of the tank within the rim, black with coal dust near the heap and where the rain leaves it."""

    def wide(x: float) -> float:
        for end, r, out in ((TANK[0], CORNER[0], 0.021), (TANK[1], CORNER[1], 0.012)):
            by = x - (end + r if end < 0 else end - r)
            if by * end > 0:
                return TANK_Y - r + math.sqrt(max(0.0, (r + out) ** 2 - by * by))
        return TANK_Y + 0.021

    def dusty(p: Vector) -> float:
        coal = smoothly(1.0 - (0.75 - p.x) / 1.1) if p.x < 0.75 else 0.75
        edge = smoothly(1.0 - (wide(p.x) - abs(p.y)) / 0.2)
        wet = smoothly(1.0 - math.hypot(p.x + 1.376, p.y) / 0.55)
        rough = noise.noise(p * 2.1) + 0.6 * noise.noise(p * 5.3)
        return min(0.75, max(0.0, 0.14 + 0.5 * coal + 0.3 * edge + 0.22 * wet + 0.36 * rough))

    behind = [TANK[0] - 0.021 + d for d in (0.0, 0.006, 0.025, 0.06, 0.11, 0.191)]
    ahead = [SHEET + d for d in (0.0, 0.049, 0.09, 0.12, 0.14, 0.1555)]
    with t.worn(BLACKED, dusty), t.tinted(patches(0.7, 0.16, 2.0)):
        for a, b in pairwise(
            [*behind, *spacing(behind[-1], 0.75, 0.15)[1:], *spacing(0.75, SHEET, 0.32)[1:]]
        ):
            for k in range(12):
                f, g = (k / 6 - 1 for k in (k, k + 1))
                t.face(
                    [
                        (a, wide(a) * f, DECKING),
                        (b, wide(b) * f, DECKING),
                        (b, wide(b) * g, DECKING),
                        (a, wide(a) * g, DECKING),
                    ],
                    LEAD,
                    (0, 0, 1),
                )
        for a, b in pairwise(ahead):
            for s in (-1, 1):
                ring = [(a, ARM), (b, ARM), (b, wide(b)), (a, wide(a))]
                t.face([(u, s * v, DECKING) for u, v in ring], LEAD, (0, 0, 1))
        t.box((TANK[1] - 0.006, TANK[1] + 0.012), (ARM, 0.85), (DECKING - 0.012, DECKING), LEAD)
        t.box((TANK[1] - 0.006, TANK[1] + 0.012), (-0.85, -ARM), (DECKING - 0.012, DECKING), LEAD)
        with t.fine():
            # Two plates lap across the middle, and an angle ties them to the sides.
            t.box((-0.66, -0.6), (-0.93, 0.93), (DECKING, DECKING + 0.004), LEAD)
    pale = LEAD.towards(BLACKED, 0.1).shaded(1.1)
    heads(
        t, [(-0.63, y, DECKING + 0.004) for y in spacing(-0.88, 0.88, 0.09)], (0, 0, 1), pale, 0.014
    )
    for s in (-1, 1):
        heads(
            t,
            [(x, s * 0.905, DECKING) for x in spacing(-2.42, 0.66, 0.095)],
            (0, 0, 1),
            pale,
            0.014,
        )
    heads(
        t,
        [(TANK[0] + 0.03, y, DECKING) for y in spacing(-0.74, 0.74, 0.095)],
        (0, 0, 1),
        pale,
        0.014,
    )


def toolbox(t: Train) -> None:
    """The box on the plate behind the tank, with a sloping lid of two ochre boards."""
    back, half = -3.016, 0.77
    outline = [(back, PLATE), (TANK[0], PLATE), (TANK[0], 1.838), (back, 1.774)]
    t.sheet("side", outline, (-half, half), OLIVE)
    framed(t, "back", back, oblong((-0.7, 0.7), (1.385, 1.727), 0.031))
    for name_, s in (("left", 1), ("right", -1)):
        framed(t, name_, s * half, oblong((-2.92, -2.702), (1.385, 1.727), 0.028))
    slope = (1.865 - 1.8) / (TANK[0] - back)
    for a, b in ((-3.036, -2.836), (-2.832, TANK[0] - 0.004)):
        lid = [
            (u, 1.8 + slope * (u - back) + d)
            for u, d in ((a, -0.028), (b, -0.028), (b, 0.0), (a, 0.0))
        ]
        t.sheet("side", lid, (-0.8, 0.8), OCHRE, bevel=0.005)
    with t.fine():
        for y in (-0.62, -0.2, 0.2, 0.62):
            for u in (-2.98, -2.69):
                h = 1.8 + slope * (u - back)
                t.turned(
                    (u, y, h),
                    (u - slope, y, h + 1),
                    [(0, 0.011), (0.002, 0.0105), (0.0026, 0.0)],
                    OLD_BRASS,
                    10,
                    caps=False,
                )


# What stands on it


def filler(t: Train) -> None:
    """The mouth the tank is filled through, under a domed lid that a fork and a screw hold down."""
    x = -1.376
    neck = [
        (DECKING, 0.262),
        (DECKING + 0.012, 0.262),
        (DECKING + 0.018, 0.236),
        (2.524, 0.235),
        (2.529, 0.252),
    ]
    t.turned((x, 0, 0), (x, 0, 1), neck, LEAD, 32)
    lid = [
        (2.531, 0.258),
        (2.535, 0.264),
        (2.566, 0.264),
        (2.571, 0.256),
        (2.574, 0.243),
        (2.594, 0.232),
        (2.618, 0.19),
        (2.634, 0.12),
        (2.64, 0.04),
        (2.64, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), lid, LEAD.shaded(1.05), 32)
    with t.fine():
        t.bolts(around((x, 0, DECKING + 0.012), (0, 0, 1), 0.25, 12), (0, 0, 1), LEAD, 0.012)
        t.turned(
            (x, 0, 0),
            (x, 0, 1),
            [
                (2.638, 0.014),
                (2.66, 0.014),
                (2.664, 0.034),
                (2.678, 0.034),
                (2.682, 0.01),
                (2.682, 0.0),
            ],
            LEAD,
            12,
        )
        t.box((x + 0.255, x + 0.3), (-0.022, 0.022), (2.543, 2.598), LEAD, 0.004)
    at = x - 0.285
    fork = [(-0.03, 2.5), (0.03, 2.5), (0.03, 2.66), (0.018, 2.682), (-0.018, 2.682), (-0.03, 2.66)]
    for y in (-0.028, 0.028):
        t.sheet(
            "side",
            [(at + u, v) for u, v in fork],
            (y - 0.01, y + 0.01),
            LEAD.shaded(0.95),
            bevel=0.002,
        )
    t.box((at - 0.03, x - 0.23), (-0.036, 0.036), (2.47, 2.52), LEAD, 0.005)
    with t.fine():
        t.tube((at, 0, 2.52), (at, 0, 2.735), 0.0105, LEAD, 8)
        t.bar([(at, -0.042, 2.74), (at, 0.042, 2.74)], 0.017, 0.014, LEAD, (0, 0, 1))
        t.tube((at, -0.045, 2.545), (at, 0.045, 2.545), 0.013, LEAD.shaded(1.1), 8)
        t.bolts([(x - 0.2345 + 0.004, y, 2.43) for y in (-0.05, 0.05)], (-1, 0, 0), LEAD, 0.012)


def vent(t: Train) -> None:
    """The tall pipe with a round head through which the tank breathes."""
    x = 0.364
    shape = [
        (DECKING, 0.15),
        (DECKING + 0.014, 0.15),
        (DECKING + 0.02, 0.117),
        (2.96, 0.115),
        (3.01, 0.109),
        (3.045, 0.094),
        (3.07, 0.066),
        (3.083, 0.03),
        (3.085, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), shape, LEAD.shaded(0.94), 28)
    with t.fine():
        t.bolts(around((x, 0, DECKING + 0.014), (0, 0, 1), 0.134, 6), (0, 0, 1), LEAD, 0.011)


def decks(t: Train) -> None:
    """What is fixed on the top of the tank: the boards that keep the coal, the lids of the lockers in its arms, the eyes it is
    lifted by, the fork her fire irons lie in and the tap of the water."""
    pale = LEAD.towards(BLACKED, 0.14).shaded(1.06)
    t.box((0.04, 0.06), (-0.9, 0.9), (DECKING, 2.462), LEAD, 0.003)
    with t.fine():
        for y in (-0.7, 0.0, 0.7):
            t.sheet(
                "side",
                [(0.06, DECKING), (0.13, DECKING), (0.06, 2.43)],
                (y - 0.006, y + 0.006),
                LEAD,
            )
    t.box((0.706, 0.736), (-0.86, 0.86), (DECKING, 2.5), LEAD.shaded(0.9), 0.004)
    with t.fine():
        for y in (-0.6, 0.0, 0.6):
            t.box((0.66, 0.706), (y - 0.03, y + 0.03), (DECKING, 2.47), LEAD, 0.004)
            t.bolts([(0.66, y, h) for h in (2.39, 2.44)], (-1, 0, 0), LEAD, 0.012)
    # A board over the sheet in front, on two irons.
    t.box(
        (SHEET - 0.016, SHEET + 0.014),
        (-ARM - 0.02, ARM + 0.02),
        (2.36, 2.47),
        LEAD.shaded(0.85),
        0.004,
    )
    with t.both_sides():
        # Each arm's plate has a seam along it, a lid behind and a lifting eye before that.
        t.box((2.52, 2.985), (0.425, 0.84), (DECKING, DECKING + 0.018), pale, 0.004)
        with t.fine():
            t.box(
                (3.0, TANK[1] - 0.012),
                (ARM + 0.02, ARM + 0.024),
                (DECKING, DECKING + 0.0012),
                LEAD.shaded(0.6),
            )
            for u in (2.64, 2.88):
                t.tube(
                    (u - 0.075, 0.418, DECKING + 0.026),
                    (u + 0.075, 0.418, DECKING + 0.026),
                    0.0155,
                    pale,
                    10,
                )
                for v in (-0.026, 0.026):
                    t.tube(
                        (u + v - 0.001, 0.418, DECKING + 0.026),
                        (u + v + 0.001, 0.418, DECKING + 0.026),
                        0.016,
                        LEAD.shaded(0.6),
                        10,
                    )
                t.box(
                    (u - 0.075, u + 0.075),
                    (0.425, 0.49),
                    (DECKING + 0.018, DECKING + 0.026),
                    pale,
                    0.003,
                )
                for v in (-0.05, 0.0, 0.05):
                    top = [(0, 0.0115), (0.004, 0.011), (0.008, 0.007), (0.009, 0.0)]
                    t.turned(
                        (u + v, 0.458, DECKING + 0.026), (u + v, 0.458, 9), top, pale, 9, caps=False
                    )
            knob = [
                (0, 0.012),
                (0.012, 0.012),
                (0.018, 0.026),
                (0.03, 0.03),
                (0.041, 0.024),
                (0.046, 0.0),
            ]
            t.turned((2.86, 0.755, DECKING + 0.018), (2.86, 0.755, 9), knob, pale, 14, caps=False)
        x, y = 3.16, 0.7
        t.box(
            (x - 0.085, x + 0.085), (y - 0.032, y + 0.032), (DECKING, DECKING + 0.012), pale, 0.004
        )
        stem = [(0.01, 0.03), (0.03, 0.023), (0.125, 0.0175), (0.14, 0.02)]
        t.turned((x, y, DECKING), (x, y, 9), stem, pale, 12)
        t.turned(
            (x, y - 0.0125, DECKING + 0.162),
            (x, 9, DECKING + 0.162),
            [(0, 0.024), (0.004, 0.028), (0.021, 0.028), (0.025, 0.024)],
            pale,
            16,
        )
        with t.fine():
            t.turned(
                (x, y - 0.0131, DECKING + 0.162),
                (x, 9, DECKING + 0.162),
                [(0, 0.0125), (0.0262, 0.0125)],
                SOOT,
                12,
            )
            for u in (-0.06, 0.06):
                t.nut((x + u, y, DECKING + 0.012), (x + u, y, DECKING + 0.03), 0.019, pale)
    for y, out in ((-0.27, 1), (-0.434, -1)):
        line = [
            (1.945, y, DECKING),
            (1.945, y + 0.004 * out, 2.52),
            (1.945, y + 0.022 * out, 2.63),
            (1.945, y + 0.056 * out, 2.72),
        ]
        t.pipe(curved([Vector(p) for p in line], 4), 0.0155, pale, 10, 0)
    x, y = 3.2, -0.38
    t.tube((x, y, 2.05), (x, y, 2.33), 0.032, pale, 12)
    t.nut((x, y, 2.33), (x, y, 2.355), 0.042, pale)
    t.turned(
        (x, y, 0), (x, y, 1), [(2.355, 0.029), (2.405, 0.031), (2.41, 0.027), (2.412, 0.0)], JET, 16
    )
    with t.fine():
        t.tube((x - 0.055, y, 2.38), (x + 0.055, y, 2.38), 0.0075, WORN, 8)
        t.bar(
            [(x, y, 2.41), (x, y, 2.452), (x + 0.01, y - 0.035, 2.468)],
            0.012,
            0.016,
            OLD_BRASS,
            (1, 0, 0),
        )


def coals(t: Train) -> None:
    """The coal heaped before the board, narrower between the arms in front, and what has rolled down to the shovel."""
    first, last, back = 0.76, 3.25, 0.80

    def half(x: float) -> float:
        return back - 0.40 * smoothly((x - 2.12) / 0.34)

    def heap(x: float, y: float) -> float:
        along = (x - first) / (last - first)
        ridge = 0.36 * max(0.0, math.sin(math.pi * min(1.0, 0.18 + 0.72 * along))) ** 0.7
        rough = 0.06 * noise.noise(Vector((x * 2.6, y * 2.6, 3.7))) + 0.03 * noise.noise(
            Vector((x * 8, y * 8, 1.9))
        )
        wide = half(x)
        high = DECKING + 0.03 + ridge * (1.0 - 0.6 * min(1.0, abs(y) / wide) ** 2.0) + rough
        high -= 0.15 * math.exp(-(((y + 0.35) / 0.12) ** 2)) * smoothly((x - 1.0) / 0.4)
        return min(
            high,
            DECKING + 0.02 + 0.95 * min(wide + 0.08 - abs(y), x - first + 0.13, last - x + 0.06),
        )

    t.coal((first, 2.3), (-back, back), heap, 5, (0.12, 0.23), spread=0.7, loose=0.5)
    t.coal((2.3, last), (-0.46, 0.46), heap, 7, (0.12, 0.22), spread=0.7, loose=0.5)
    rng = random.Random(4)
    for _ in range(12):
        x, y = rng.uniform(0.95, 3.0), rng.uniform(-0.4, 0.4)
        t.lump((x, y, heap(x, y) + 0.045), rng.uniform(0.09, 0.15), COAL.varied(rng, 0.3), rng)
    with t.fine():
        for _ in range(34):
            x = rng.uniform(first, last)
            y = rng.uniform(-1, 1) * (half(x) + 0.02)
            t.lump((x, y, heap(x, y) + 0.012), rng.uniform(0.02, 0.05), COAL.varied(rng, 0.35), rng)
        for _ in range(16):
            x, y = SHEET + 0.05 + abs(rng.gauss(0, 0.1)), rng.gauss(0, 0.17)
            t.lump((x, y, 1.266), rng.uniform(0.008, 0.024), COAL.varied(rng, 0.35), rng)

    def slope(x: float, y: float) -> float:
        return 1.29 + 0.9 * (SHEET + 0.06 - x) + 0.04 * noise.noise(Vector((x * 5, y * 5, 3.0)))

    t.coal((2.86, SHEET + 0.05), (-0.26, 0.26), slope, 9, (0.09, 0.15), spread=0.75, loose=0.6)
    with t.both_sides():
        t.box((2.84, SHEET), (0.27, 0.284), (1.24, 1.8), SOOT)
    t.box((2.84, SHEET), (-0.284, 0.284), (1.78, 1.8), SOOT)
    # A rake and a pricker lie in their fork along the coal.
    for y, z, turn, end in ((-0.31, 2.655, 0.03, "rake"), (-0.36, 2.625, -0.02, "pricker")):
        a, b = Vector((0.9, y - turn, z + 0.02)), Vector((3.36, y + turn * 2, z + 0.03))
        t.tube(a, b, 0.0125, FIRE_IRON, 8)
        with t.fine():
            ring = around(b + Vector((0.045, 0, 0)), (0, 0.4, 1), 0.045, 12)
            t.pipe(ring, 0.0085, FIRE_IRON, 6, 0, closed=True)
            if end == "rake":
                t.box(
                    (a.x - 0.015, a.x),
                    (a.y - 0.13, a.y + 0.13),
                    (a.z - 0.055, a.z + 0.02),
                    FIRE_IRON,
                    0.003,
                )
            else:
                t.bar(
                    [a, a + Vector((-0.09, 0, 0)), a + Vector((-0.12, 0, -0.07))],
                    0.02,
                    0.014,
                    FIRE_IRON,
                )


def smoothly(k: float) -> float:
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def footplate(t: Train) -> None:
    """The fireman's end of her tender: the sheet with the hole he shovels through under its bright rolled edge, the boards
    before it, the plate over the gap to the engine, and the bright posts and handles at its corners."""
    hole = [
        (-0.28, 1.285),
        (0.28, 1.285),
        (0.28, 1.65),
        (0.262, 1.7),
        (0.21, 1.72),
        (-0.21, 1.72),
        (-0.262, 1.7),
        (-0.28, 1.65),
    ]
    t.sheet("front", rect(-ARM, ARM, PLATE, 2.31), (SHEET - 0.006, SHEET), OLIVE, [hole])
    t.sheet("front", rect(-ARM, ARM, 2.2, 2.31), (SHEET - 0.014, SHEET - 0.006), LEAD)
    t.box((SHEET - 0.022, SHEET + 0.024), (-ARM, ARM), (2.306, 2.334), BRIGHT.shaded(0.9), 0.009)
    with t.fine():
        line = [Vector((SHEET + 0.002, u, v)) for u, v in hole]
        t.pipe(line, 0.009, OLIVE.shaded(1.2), 6, 0, closed=True)
        heads(
            t,
            [(SHEET, y, 2.275) for y in spacing(-0.5, 0.5, 0.085)],
            (1, 0, 0),
            OLIVE.shaded(1.5),
            0.012,
        )
        for y in (-0.42, 0.42):
            heads(
                t,
                [(SHEET, y, h) for h in spacing(1.32, 2.2, 0.1)],
                (1, 0, 0),
                OLIVE.shaded(1.5),
                0.012,
            )
    t.boards(
        "top",
        (SHEET + 0.004, 3.728),
        (-ARM + 0.012, ARM - 0.012),
        (PLATE, PLATE + 0.022),
        9,
        FLOORING,
        seed=11,
        spread=0.13,
        groove=0.004,
        plain=True,
    )
    # A bent plate lies over the gap to the engine's floor, hinged on this side.
    plate = [(3.6, 1.265), (3.64, 1.276), (3.733, 1.3008), (3.99, 1.3012)]
    t.sheet("side", [*plate, *[(u, v + 0.009) for u, v in plate[::-1]]], (-0.5, 0.5), WORN)
    with t.fine():
        for y in (-0.36, 0.0, 0.36):
            t.tube((3.6, y - 0.07, 1.27), (3.6, y + 0.07, 1.27), 0.0115, WORN.shaded(0.85), 8)
        for k in range(12):
            y = -0.47 + 0.94 * k / 11
            for u in (3.77, 3.85, 3.93):
                t.box(
                    (u - 0.016, u + 0.016),
                    (y - 0.0035, y + 0.0035),
                    (1.3101, 1.3125),
                    WORN.shaded(1.25),
                )
    with t.both_sides():
        x, y = 3.572, 0.93
        t.tube((x, y, PLATE), (x, y, 2.262), 0.019, BRIGHT, 14)
        t.turned(
            (x, y, 0),
            (x, y, 1),
            [(PLATE, 0.036), (PLATE + 0.012, 0.036), (PLATE + 0.026, 0.024)],
            BRIGHT,
            16,
        )
        with t.fine():
            for h in (1.5, 1.82, 2.12):
                t.turned(
                    (x, y, 0),
                    (x, y, 1),
                    [(h, 0.02), (h + 0.003, 0.0245), (h + 0.013, 0.0245), (h + 0.016, 0.02)],
                    WORN,
                    14,
                    caps=False,
                )
                t.ball((x + 0.028, y, h + 0.008), 0.0075, WORN, 8)
        # Its head is held by a polished arm that turns down on the tank's corner.
        arm = curved(
            [
                Vector(p)
                for p in (
                    (3.39, 0.93, 2.13),
                    (3.396, 0.93, 2.2),
                    (3.43, 0.93, 2.25),
                    (3.5, 0.93, 2.264),
                    (3.61, 0.93, 2.266),
                )
            ],
            4,
        )
        t.bar(arm, 0.066, 0.013, BRIGHT, (-0.4, 0, 1))
        t.turned((3.61, 0.93, 2.2595), (3.61, 0.93, 9), [(0, 0.033), (0.013, 0.033)], BRIGHT, 18)
        with t.fine():
            nut(t, (3.572, 0.93, 2.272), (0, 0, 1), BRIGHT, 0.019)
        # A bent handle on the round of the corner.
        way = Vector((0.68, 0.733, 0))
        foot = Vector((TANK[1] - CORNER[1], TANK_Y - CORNER[1], 0)) + way * CORNER[1]
        up = lambda out, h: foot + way * out + Vector((0, 0, h))
        with t.faint(OLIVE, 0.3):
            t.pipe(
                [up(0.0, 2.055), up(0.056, 2.045), up(0.056, 1.46), up(0.0, 1.45)],
                0.0125,
                BRIGHT,
                10,
                0.028,
            )
        with t.fine():
            for h in (2.055, 1.45):
                t.turned(
                    up(-0.002, h),
                    up(1, h),
                    [(0, 0.026), (0.006, 0.026), (0.012, 0.016)],
                    BRIGHT,
                    14,
                )


def hand_brake(t: Train) -> None:
    """The column her fireman screws the brakes on with: a hub with two bright arms, one of them turned up into a grip."""
    x, y = 3.63, -0.5
    foot = [
        (PLATE + 0.02, 0.07),
        (PLATE + 0.036, 0.07),
        (PLATE + 0.044, 0.045),
        (PLATE + 0.12, 0.034),
        (2.05, 0.03),
    ]
    t.turned((x, y, 0), (x, y, 1), foot, JET, 16)
    t.tube((x, y, 2.05), (x, y, 2.35), 0.0215, WORN, 12)
    t.sheet(
        "side",
        [(TANK[1], 2.2), (TANK[1] + 0.06, 2.24), (3.72, 2.262), (3.72, 2.282), (TANK[1], 2.282)],
        (y - 0.05, y + 0.05),
        JET,
    )
    t.box((3.53, 3.735), (y - 0.115, y + 0.115), (2.27, 2.29), JET, 0.006)
    t.box((3.562, 3.7), (y - 0.095, y + 0.095), (2.29, 2.31), JET.shaded(1.2), 0.006)
    t.turned((x, y, 2.31), (x, y, 9), [(0, 0.042), (0.012, 0.04), (0.016, 0.028)], WORN, 16)
    with t.fine():
        for v in (-0.068, 0.068):
            nut(t, (x, y + v, 2.31), (0, 0, 1), WORN, 0.02)
        for u in (3.548, 3.718):
            nut(t, (u, y - 0.09, 2.29), (0, 0, 1), JET, 0.014)
    hub = [(0, 0.03), (0.004, 0.036), (0.082, 0.036), (0.09, 0.03), (0.094, 0.0)]
    t.turned((x, y, 2.348), (x, y, 9), hub, BRIGHT, 20)
    for s, points in (
        (1, [(0.0, 2.402), (0.05, 2.404), (0.2, 2.426)]),
        (-1, [(0.0, 2.402), (0.05, 2.4), (0.198, 2.384), (0.2, 2.56)]),
    ):
        spots = [Vector((x + 0.02 * abs(u), y + s * u, h)) for u, h in points]
        t.pipe(spots, 0.0145, BRIGHT, 12, 0.035)
        t.ball(spots[-1], 0.0148, BRIGHT, 10)
    # Under the plate its screw draws the shaft of the brakes round.
    t.tube((x, y, 0.62), (x, y, PLATE), 0.02, WORN, 10)
    t.box((x - 0.05, x + 0.05), (y - 0.05, y + 0.05), (0.72, 0.8), GEAR, 0.006)
    t.bar([(3.33, y, 0.69), (x - 0.02, y, 0.76)], 0.03, 0.055, GEAR, (0, 0, 1))


def rear(t: Train) -> None:
    """The beam behind her tender with its buffers, its coupling, the hose of the brakes and the irons for the lamps."""
    x = TENDER[0]
    beam(t, x, 1.13, -1)
    coupling(t, x, -1)
    brake_hose(t, x, -0.34, -1)
    for y in (-0.79, 0.0, 0.79):
        lamp_iron(t, x + 0.005, y, -1)


def engine() -> Train:
    t = Train()
    wheels(t)
    frames(t)
    motion(t)
    rods(t)
    brakes(t)
    running_plate(t)
    splashers(t)
    boiler(t)
    clothing(t)
    smokebox(t)
    chimney(t)
    dome(t)
    rails(t)
    reversing_rod(t)
    pump(t)
    cab_sides(t)
    cab_front(t)
    roof(t)
    backhead(t)
    lockers(t)
    reverser(t)
    front(t)
    t.grime(0.25, 1.0, soot=0.12, chimney=CHIMNEY)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    t = Train()
    tender_wheels(t)
    tender_frames(t)
    tender_brakes(t)
    tender_plate(t)
    tank(t)
    toolbox(t)
    filler(t)
    vent(t)
    decks(t)
    coals(t)
    footplate(t)
    hand_brake(t)
    rear(t)
    t.grime(0.25, 1.0)
    t.drop_hidden(20.0)
    return t


if "eng_gladstone" in REST[1:] or len(REST) < 2:
    engine().save("eng_gladstone")
if "tnd_gladstone" in REST[1:] or len(REST) < 2:
    tender().save("tnd_gladstone")
