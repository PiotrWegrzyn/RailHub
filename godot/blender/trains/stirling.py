"""The Great Northern Railway's No. 1 of 1870, the first of Patrick Stirling's eight-foot singles, with her tender, as she is
kept at York.

Shapes, sizes and colours are the old game's drawings' (`StirlingSingle` and `StirlingTender` in `trains.py`), measured off
photographs. Those photographs, laid flat on her sides, and others from above, from behind and into her cab gave what the
drawings left out: the strips that guard her bogie's wheels, the works plate on the crown of her running plate, the slots right
through her splashers, the feed cocks, the brakes, the drain cocks under her cylinders and what hangs in her cab. What stands
between her frames is the usual inside valve gear of her day. x is forward from her middle, y to her left and z up from the
rails.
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
    cup,
    dial,
    glass,
    heads,
    hose,
    lamp_iron,
    lined,
    nut,
    oil_can,
    only_afar,
    panel,
    ribbon_of,
    round_bar,
    screw_coupling,
    shovel,
    side,
    standpipe,
    valve,
)

GREEN = Paint((102, 150, 40), "gloss")
"""Doncaster's apple green."""
DARK = Paint((44, 88, 38), "gloss")
"""The deeper green round the tender's panels and inside the cab."""
WHITE = Paint((238, 238, 224))
BROWN = Paint((98, 47, 36), "gloss")
"""The frames and the valances."""
UMBER = Paint((64, 34, 28))
"""The same between the wheels, in the dirt."""
LINE = Paint((206, 74, 52))
"""The fine red line on all that is brown."""
VERMILION = Paint((228, 72, 40), "gloss")
GOLD = Paint((244, 200, 90))
SHADE = Paint((184, 44, 32))
BLACK = Paint((23, 23, 26), "gloss")
SMOKY = Paint((34, 34, 38), "gloss")
TOPS = Paint((52, 52, 55), "matte")
TREAD = Paint((104, 102, 100), "matte")
TYRE = Paint((60, 59, 58), "iron")
GEAR = Paint((46, 46, 49), "iron")
DULL = Paint((44, 43, 46))
RODS = Paint((164, 162, 158))
BRIGHT = Paint((190, 191, 194), "metal")
WORN = Paint((150, 148, 144), "iron")
BRASS = Paint((250, 196, 96), "metal")
OLD_BRASS = Paint((204, 158, 82), "metal")
OCHRE = Paint((214, 166, 82), "metal")
"""The brass edge of the guards low over the bogie's wheels, duller there than on the splashers."""
RED = Paint((190, 40, 42), "gloss")
"""The feed cocks and the ejector."""
FLOORING = Paint((116, 88, 60), "matte")
PANE = Paint((92, 108, 114), "window")
FIRE = Paint((66, 26, 16), "matte")
SOOT = Paint((18, 17, 17), "matte")
BLOCKS = Paint((74, 70, 68), "iron")
PLAQUE = Paint((58, 33, 27))
"""The dark bronze of the maker's plate between its letters."""
DECK = Paint((27, 27, 30), "paint")
"""The black tops of the running plate and the platform."""
WOOD = Paint((168, 136, 108), "matte")

AXLE = (-0.990, 1.232)
"""Where the eight-foot driving wheel's axle is, and so how big round it is."""
BOGIE = (3.352, 1.371)
BOGIE_R = 0.6
TRAILER = (-3.632, 0.625)
THROW = 0.357
CRANK = -35.0
"""Where the right side's crank stands from straight ahead; the left one is a quarter turn on."""
FRAME = 0.645
PLATE = 1.184
PLATE_ENDS = (-4.600, 4.188)
BOILER = (2.295, 0.665)
"""How high the boiler's middle is and how big round."""
FIREBOX = (-3.280, -1.576)
SMOKEBOX = (1.940, 2.809)
CYLINDER = (0.985, 1.278, 0.278)
"""How far out, how high and how big round a cylinder is in its lagging."""
CYLINDER_X = (1.965, 2.862)
CAB = (-4.121, -3.280)
CAB_Y = 0.959
CHIMNEY = 2.375

SWEEP = [
    (4.300, 1.387),
    (1.949, 1.387),
    (1.948, 1.517),
    (0.700, 1.514),
    (0.420, 1.512),
    (0.210, 1.511),
    (0.030, 1.519),
    (-0.141, 1.550),
    (-0.310, 1.625),
    (-0.481, 1.729),
    (-0.650, 1.833),
    (-0.821, 1.905),
    (-0.990, 1.927),
    (-1.160, 1.905),
    (-1.331, 1.843),
    (-1.480, 1.755),
    (-1.625, 1.639),
    (-1.770, 1.511),
    (-1.914, 1.395),
    (-2.090, 1.307),
    (-2.261, 1.269),
    (-2.441, 1.257),
    (-2.700, 1.255),
    (-4.700, 1.255),
]
"""The top of the running plate from the front back: level, up over the crank and down again behind."""


def _swept() -> list[tuple[float, float]]:
    """The same with the bends between those points filled in, from behind forward."""
    line = curved([Vector((x, 0, z)) for x, z in SWEEP[2:]], 4)
    return [(p.x, p.z) for p in reversed(line)]


SWEPT = _swept()


def rise(x: float) -> float:
    """How high the running plate lies."""
    if x > 1.948:
        return SWEEP[0][1]
    k = next((i for i in range(1, len(SWEPT)) if SWEPT[i][0] >= x), len(SWEPT) - 1)
    (x0, z0), (x1, z1) = SWEPT[k - 1], SWEPT[k]
    return z0 + (z1 - z0) * max(0.0, min(1.0, (x - x0) / (x1 - x0)))


def wavy(a: float, b: float, step: float = 0.055) -> list[float]:
    """Places from a to b along the running plate, close together where it bends."""
    spots = {a, b}
    n = round(2.9 / step)
    spots |= {0.3 - 2.9 * k / n for k in range(n + 1)}
    return [x for x in sorted(spots) if a <= x <= b]


def slope(x: float) -> Vector:
    """The way straight up off the running plate at x."""
    d = 0.01
    x = min(x, 1.936)
    return Vector((-(rise(x + d) - rise(x - d)), 0, 2 * d)).normalized()


def turns(n: int) -> list[float]:
    return [math.tau * k / n for k in range(n)]


def shifted(points: Sequence[tuple[float, float]], u: float, v: float = 0.0) -> Outline:
    return [(p[0] + u, p[1] + v) for p in points]


def smooth(line: Outline, n: int = 3) -> Outline:
    return [(p.x, p.y) for p in curved([Vector((u, v, 0)) for u, v in line], n)]


def offset(line: Sequence[tuple[float, float]], by: float) -> Outline:
    """A line moved to its left."""
    spots = [Vector(p) for p in line]
    out = []
    for i, p in enumerate(spots):
        way = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
        out.append((p.x - way.y * by, p.y + way.x * by))
    return out


def drop(r0: float, r1: float, du: float, dv: float, inset: float = 0.0, n: int = 12) -> Outline:
    """The outline round two circles, one at nothing and one at (du, dv): a crank, the pear of a wheel's boss."""
    a, b = r0 - inset, r1 - inset
    way, far = math.atan2(dv, du), math.hypot(du, dv)
    open_ = math.acos((a - b) / far)
    big = [way + open_ + (math.tau - 2 * open_) * k / (2 * n) for k in range(2 * n + 1)]
    small = [way - open_ + 2 * open_ * k / n for k in range(n + 1)]
    return [(a * math.cos(q), a * math.sin(q)) for q in big] + [
        (du + b * math.cos(q), dv + b * math.sin(q)) for q in small
    ]


def notched(
    u: tuple[float, float], v: tuple[float, float], cut: float, d: float = 0.0, n: int = 5
) -> Outline:
    """A panel with its corners cut in, d in from its edge all round."""
    return rect(u[0] + d, u[1] - d, v[0] + d, v[1] - d, -cut, n)


def red(
    t: Train,
    line: Outline,
    at: float,
    wide: float = 0.0095,
    closed: bool = False,
    ground: Paint = BROWN,
) -> None:
    """The fine red line on both sides of her, y from 0 to `at`; from afar only a breath of it is left."""
    with t.fine():
        t.lining("left", at, line, wide, LINE, closed, 0.0022)
        t.lining("right", -at, line, wide, LINE, closed, 0.0022)
    with t.both_sides(), only_afar(t, ground, 0.16, 0.0004):
        t.lining("left", at, line, 0.05, LINE, closed, 0.0006)


def pin(s: int) -> tuple[float, float]:
    """Where the crank's pin stands on side s, (x, z)."""
    turn = math.radians(CRANK if s < 0 else CRANK + 90.0)
    return AXLE[0] + THROW * math.cos(turn), AXLE[1] + THROW * math.sin(turn)


# What she runs on


def wheels(t: Train) -> None:
    """The pair of eight-foot drivers with their pear-shaped bosses, the bogie's four wheels and the trailing pair, all
    apple green with black rings and bright axle ends."""

    def small(boss: float) -> Callable[[], None]:
        def dress() -> None:
            axis = ((0, 0, 0), (0, 1, 0))
            hub = [(0.10, boss + 0.012), (0.148, boss + 0.004), (0.158, boss - 0.006)]
            t.turned(*axis, [*hub, (0.160, 0.6 * boss)], GREEN, 28, caps=False)
            t.turned(
                *axis, [(0.158, 0.6 * boss), (0.160, 0.083), (0.166, 0.082)], GREEN, 24, caps=False
            )
            t.turned(*axis, [(0.158, 0.08), (0.171, 0.08), (0.174, 0.076)], WORN, 20)
            with t.fine():
                ring = [(0.1612, 0.88 * boss), (0.1614, 0.88 * boss - 0.011)]
                t.turned(*axis, ring, BLACK, 40, caps=False)
                t.turned((0, 0.1742, 0), (0, 9, 0), [(0, 0.011), (0.0006, 0.011)], SOOT, 12)
                for r in (0.03, 0.052):
                    t.turned(
                        *axis, [(0.1744, r + 0.002), (0.1744, r)], WORN.shaded(0.8), 24, caps=False
                    )

        return dress

    def driver() -> None:
        axis = ((0, 0, 0), (0, 1, 0))
        t.sheet("side", drop(0.27, 0.165, THROW, 0), (0.02, 0.152), GREEN, bevel=0.012)
        t.sheet("side", drop(0.236, 0.135, THROW, 0), (0.15, 0.17), GREEN, bevel=0.006)
        t.turned(*axis, [(0.165, 0.112), (0.182, 0.112), (0.187, 0.107)], WORN, 40)
        with t.fine():
            groove = drop(0.236, 0.135, THROW, 0, -0.0035)
            t.sheet("side", groove, (0.152, 0.1532), BLACK, [drop(0.236, 0.135, THROW, 0, 0.004)])
            t.turned((0, 0.187, 0), (0, 9, 0), [(0, 0.013), (0.0008, 0.013)], SOOT, 14)
            for r in (0.045, 0.075, 0.098):
                t.turned(
                    *axis, [(0.1876, r + 0.0025), (0.1876, r)], WORN.shaded(0.8), 32, caps=False
                )
        # A little lug on the rim to swing the wheel by.
        with t.fine():
            for a in (20.0, 200.0):
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                at = Vector((1.1 * c, 0.115, 1.1 * s))
                t.turned(
                    at, at + Vector((0, 1, 0)), [(0, 0.02), (0.02, 0.018), (0.02, 0)], GREEN, 10
                )

    x, r = AXLE
    t.wheels(
        x,
        r,
        GREEN,
        24,
        TYRE,
        BLACK,
        (0.078, 0.052),
        0.25,
        angle=CRANK,
        weight=(66.0, 0.2),
        sides=72,
        skew=7.5,
        dress=driver,
        axle=False,
    )
    for x in BOGIE:
        turn = 4.0 if x == BOGIE[0] else 17.0
        t.wheels(
            x,
            BOGIE_R,
            GREEN,
            12,
            TYRE,
            BLACK,
            (0.07, 0.05),
            0.145,
            angle=turn,
            sides=44,
            dress=small(0.145),
        )
    x, r = TRAILER
    t.wheels(
        x,
        r,
        GREEN,
        12,
        TYRE,
        BLACK,
        (0.072, 0.05),
        0.15,
        angle=11.0,
        sides=48,
        dress=small(0.15),
    )


def frames(t: Train) -> None:
    """The plate frames inside her wheels, brown lined red, raised beside the smokebox to hold it, with the slots her axle
    boxes slide in."""
    back, front = -4.56, 4.15
    raised = [(1.94, 1.845), (1.76, 1.834), (1.65, 1.812), (1.549, 1.757), (1.47, 1.694)]
    raised += [(1.389, 1.645), (1.31, 1.617), (1.229, 1.605), (0.81, 1.592)]
    nose = [(3.499, 1.395), (3.430, 1.440), (3.349, 1.515), (3.290, 1.615), (3.209, 1.727)]
    nose += [(3.110, 1.817), (3.04, 1.846), (2.970, 1.860), (2.809, 1.860)]
    under = [(front, 0.99), (3.95, 0.96), (3.8, 1.06), (0.9, 1.06), (0.62, 0.86), (0.35, 0.78)]
    x = AXLE[0]
    under += [(x + 0.34, 0.78), (x + 0.3, 0.9), (x - 0.3, 0.9), (x - 0.34, 0.78), (-2.9, 0.78)]
    x = TRAILER[0]
    under += [(x + 0.28, 0.78), (x + 0.24, 0.42), (x - 0.24, 0.42), (x - 0.28, 0.78)]
    top = [(back, 1.23), *[(u, rise(u) - 0.03) for u in wavy(-2.5, -2.0)]]
    top += [(-1.7, 1.45), (0.80, 1.45)]
    line = [*top, *raised[::-1], (2.809, 1.86), *nose[::-1], (front, 1.36), *under, (back, 0.78)]
    span = (FRAME - 0.025, FRAME)
    with t.both_sides():
        # The part inside the wheels is in the dirt and in the dark; what rises out of the plate is not.
        t.sheet("side", line, span, UMBER)
        t.sheet("side", [(1.94, 1.5), *raised, (0.81, 1.5)], (FRAME, FRAME + 0.0012), BROWN)
        beak = [(2.809, 1.38), *nose[::-1][1:], (3.52, 1.38)]
        t.sheet(
            "side", beak, (FRAME - 0.026, FRAME + 0.001), BROWN, [circle(3.183, 1.655, 0.046, 20)]
        )
        edge = [Vector((u, FRAME - 0.0125, v)) for u, v in smooth([*nose, (2.812, 1.86)], 2)]
        t.bar(edge, 0.029, 0.008, WORN, (0, 0, 1))
        with t.fine():
            ring = [Vector((u, FRAME + 0.001, v)) for u, v in circle(3.183, 1.655, 0.049, 20)]
            t.pipe(ring, 0.004, WORN, 6, 0, closed=True)
        # Behind the smokebox's front corner a black casting ties the frame to it with four bolts, and an angle inside.
        lump = [
            (2.80, 1.40),
            (2.93, 1.40),
            (2.952, 1.44),
            (2.952, 1.68),
            (2.925, 1.735),
            (2.80, 1.735),
        ]
        t.sheet("side", lump, (FRAME, FRAME + 0.05), SMOKY, bevel=0.012)
        t.bolts(
            [(2.865, FRAME + 0.05, h) for h in (1.47, 1.66)], (0, 1, 0), SMOKY.shaded(1.3), 0.026
        )
        t.box((2.80, 2.93), (FRAME - 0.09, FRAME - 0.026), (1.387, 1.84), SMOKY, 0.006)
        t.bolts(
            [(2.93, FRAME - 0.06, h) for h in (1.47, 1.6, 1.74)], (1, 0, 0), SMOKY.shaded(1.3), 0.02
        )
        for x, z in (AXLE, TRAILER, *((b, BOGIE_R) for b in BOGIE)):
            wide = 0.15 if x == AXLE[0] else 0.12
            t.box((x - wide, x + wide), (0.52, 0.668), (z - wide, z + wide), GEAR, 0.012)
    ring = offset([(0.84, 1.53), (0.84, 1.592), *raised[::-1][1:], (1.93, 1.845)], -0.026)
    red(t, ring, FRAME + 0.0012)
    lip = [(p[0] - 0.021, p[1] - 0.021) for p in nose[1:-1]]
    hem = [(2.962, 1.42), (2.974, 1.45), (2.974, 1.68), (2.955, 1.725), (2.90, 1.757), (2.83, 1.76)]
    red(
        t,
        [(3.42, 1.408), *lip, (2.83, 1.838), *hem[::-1], (2.94, 1.408)],
        FRAME + 0.001,
        closed=True,
    )
    low = [(0.30, 0.80), (-0.62, 0.80), (-0.66, 0.92), (-1.32, 0.92), (-1.36, 0.80), (-3.0, 0.80)]
    with t.fine():
        for s in (-1, 1):
            t.lining(
                "left" if s > 0 else "right", s * FRAME, low, 0.011, LINE.shaded(0.75), lift=0.0022
            )
    # The stretchers across, and the drag box under the footplate.
    for a, low_ in ((-4.5, 0.8), (-2.9, 0.9), (0.45, 0.86), (1.2, 1.1), (3.6, 1.1)):
        t.box((a - 0.02, a + 0.02), (-0.62, 0.62), (low_, 1.24 if a < 0 else 1.38), DULL)
    t.box((2.0, 2.79), (-0.62, 0.62), (1.02, 1.5), SMOKY.shaded(0.8), 0.02)


def bogie(t: Train) -> None:
    """The bogie between her four small wheels: a brown frame inside them, its pivot and its springs, and the brown sheet
    that shows between the wheels under each cylinder."""
    a, b = BOGIE[1], BOGIE[0]
    z = BOGIE_R
    middle = (a + b) / 2
    with t.both_sides():
        plate = [
            (a - 0.42, 0.93),
            (a - 0.42, 0.72),
            (a - 0.2, 0.42),
            (a + 0.2, 0.42),
            (a + 0.35, 0.60),
        ]
        plate += [
            (b - 0.35, 0.60),
            (b - 0.2, 0.42),
            (b + 0.2, 0.42),
            (b + 0.52, 0.62),
            (b + 0.52, 0.93),
        ]
        t.sheet("side", plate, (0.6, 0.625), UMBER)
        hang = [(a + 0.1, 0.66), (middle, 0.55), (b - 0.1, 0.66), (b - 0.1, 0.60), (middle, 0.47)]
        t.sheet("side", [*hang, (a + 0.1, 0.60)], (0.45, 0.56), GEAR, bevel=0.006)
        for x in (a, b):
            t.tube((x, 0.5, z), (x, 0.7, z), 0.1, GEAR, 18)
    t.box((middle - 0.3, middle + 0.3), (-0.6, 0.6), (0.86, 0.98), DULL, 0.02)
    t.turned(
        (middle, 0, 0.86),
        (middle, 0, 9),
        [(0, 0.2), (0.16, 0.2), (0.17, 0.1), (0.3, 0.1)],
        GEAR,
        24,
    )
    t.box((b + 0.5, b + 0.54), (-0.625, 0.625), (0.66, 0.93), BROWN, 0.004)
    with t.fine():
        t.lining("front", b + 0.54, [(-0.6, 0.69), (0.6, 0.69)], 0.011, LINE)
        t.lining("front", b + 0.54, [(-0.6, 0.90), (0.6, 0.90)], 0.011, LINE)


TOP = [
    (3.893, 1.002),
    (3.777, 1.107),
    (3.690, 1.171),
    (3.600, 1.216),
    (3.475, 1.265),
    (3.347, 1.2815),
    (3.230, 1.266),
    (3.120, 1.227),
    (3.015, 1.159),
    (2.925, 1.074),
    (2.842, 0.960),
    (2.772, 0.845),
    (2.734, 0.760),
    (2.685, 0.681),
    (2.625, 0.625),
    (2.554, 0.593),
    (2.475, 0.572),
    (2.396, 0.565),
    (2.310, 0.575),
    (2.226, 0.600),
    (2.165, 0.632),
    (2.117, 0.670),
    (2.056, 0.779),
    (2.000, 0.905),
    (1.930, 1.030),
    (1.840, 1.135),
    (1.735, 1.212),
    (1.610, 1.261),
    (1.490, 1.281),
    (1.371, 1.281),
    (1.250, 1.262),
    (1.130, 1.213),
    (1.010, 1.133),
    (0.915, 1.030),
    (0.840, 0.925),
    (0.784, 0.823),
    (0.758, 0.735),
    (0.745, 0.648),
    (0.724, 0.572),
    (0.692, 0.506),
]
"""The upper edge of the green strip that guards the bogie's wheels, from its point in front back over the first of them, down
between them, over the second and out behind that."""
FOOT = [
    (3.893, 1.002),
    (3.777, 0.993),
    (3.700, 1.044),
    (3.624, 1.085),
    (3.490, 1.146),
    (3.347, 1.168),
    (3.210, 1.146),
    (3.078, 1.074),
    (2.990, 1.000),
    (2.925, 0.921),
    (2.893, 0.850),
    (2.870, 0.779),
    (2.830, 0.690),
    (2.772, 0.604),
    (2.710, 0.540),
    (2.641, 0.495),
    (2.520, 0.457),
    (2.396, 0.445),
    (2.275, 0.455),
    (2.160, 0.484),
    (2.090, 0.523),
    (2.030, 0.571),
    (1.965, 0.665),
    (1.920, 0.779),
    (1.878, 0.880),
    (1.815, 0.975),
    (1.720, 1.066),
    (1.610, 1.126),
    (1.490, 1.160),
    (1.371, 1.166),
    (1.250, 1.147),
    (1.160, 1.100),
    (1.079, 1.030),
    (0.980, 0.930),
    (0.904, 0.823),
    (0.868, 0.725),
    (0.850, 0.626),
    (0.825, 0.580),
    (0.784, 0.539),
    (0.740, 0.518),
    (0.692, 0.506),
]


def guards(t: Train) -> None:
    """The strip low over the bogie's wheels that keeps their dirt off the motion: green between white lines, edged in brass,
    dipping between the wheels, where a brown sheet fills it."""
    top, foot = smooth(TOP, 1), smooth(FOOT, 1)
    out = 0.874
    strip = [*top, *foot[::-1][1:-1]]
    with t.both_sides():
        t.sheet("side", strip, (out - 0.012, out), GREEN, edge=BLACK)
        rim = offset(top, -0.026)[1:]
        t.sheet("side", ribbon_of(rim[1:], 0.036), (out - 0.02, out + 0.006), OCHRE)
        inner = [Vector((u, out - 0.095, v)) for u, v in rim[1:]]
        for p, q in pairwise(inner):
            lid = [p, q, q + Vector((0, 0.09, 0)), p + Vector((0, 0.09, 0))]
            t.face(lid, OCHRE.shaded(0.8), (0, 0, 1))
            t.face(lid, UMBER, (0, 0, -1))
        dip = [p for p in offset(top, -0.05) if 2.0 < p[0] < 2.80 and p[1] < 0.94]
        t.sheet(
            "side", [*dip, (dip[-1][0], 0.99), (dip[0][0], 0.99)], (out - 0.02, out - 0.004), BLACK
        )
        ring = [p for p in offset(top, -0.062) if 2.0 < p[0] < 2.79 and p[1] < 0.93]
        t.sheet("side", [*ring, (ring[-1][0], 0.93), (ring[0][0], 0.93)], (out - 0.004, out), BROWN)
        with t.fine():
            seam = [offset(line, 0.0065) for line in (top, foot[::-1])]
            for line in seam:
                t.sheet("side", ribbon_of(line, 0.0125), (out, out + 0.0026), WHITE)
            t.sheet("side", ribbon_of(offset(top, -0.004), 0.008), (out, out + 0.0026), BLACK)
        with only_afar(t, GREEN, 0.24):
            pale = [*offset(top, 0.004)[2:-2], *offset(foot, -0.004)[::-1][2:-2]]
            t.sheet("side", pale, (out, out + 0.0006), WHITE)
        inside = [p for p in offset(top, -0.084) if 2.0 < p[0] < 2.77 and p[1] < 0.905]
    red(t, [(inside[0][0], 0.905), *inside, (inside[-1][0], 0.905)], out, closed=True)


# What makes her go


ROD = 2.130
LINE_Z = 1.272
"""How high the piston goes to and fro."""
LEG_X = (0.500, 0.532)
"""The bracket that hangs from the running plate and holds the slide bar's end."""


def cross(s: int) -> float:
    """Where the crosshead is on side s."""
    x, z = pin(s)
    return x + math.sqrt(ROD**2 - (z - LINE_Z) ** 2)


def motion(t: Train) -> None:
    """The long rods from the crossheads to the drivers: brass bearings held by bright straps with an upright cotter behind
    them, crossheads in brass slippers on one slide bar below and one above, the brackets that hold those and what drains the
    cylinders."""
    y = CYLINDER[0]
    for s in (-1, 1):
        px, pz = pin(s)
        pivot, end = Vector((px, 0, pz)), cross(s)
        along = Vector((end - px, 0, LINE_Z - pz)).normalized()
        up = Vector((-along.z, 0, along.x))

        def spot(
            u: float, v: float, w: float = 0.0, p: Vector = pivot, a: Vector = along, b: Vector = up
        ) -> Vector:
            return p + a * u + b * v + Vector((0, w, 0))

        def flat(points: Outline, f: Callable[..., Vector] = spot) -> Outline:
            return [(f(u, v).x, f(u, v).z) for u, v in points]

        with side(t, s):
            t.tube((px, 0.84, pz), (px, 1.075, pz), 0.066, BRIGHT, 24)
            # The rod itself, deepest at the crank.
            rod = [
                (0.17, 0.088),
                (0.32, 0.076),
                (ROD - 0.16, 0.046),
                (ROD - 0.06, 0.05),
                (ROD, 0.052),
            ]
            t.sheet(
                "side",
                flat([*rod, *[(u, -v) for u, v in rod[::-1]]]),
                (0.962, 1.008),
                RODS,
                bevel=0.004,
            )
            # Its strap round the brasses, and behind them the cotter's upright cylinder.
            strap = rounded(
                [(-0.14, -0.118), (0.2, -0.118), (0.2, 0.118), (-0.14, 0.118)], 0.022, 3
            )
            t.sheet("side", flat(strap), (0.94, 1.03), RODS, bevel=0.005)
            brass = rounded(
                [(-0.118, -0.104), (0.122, -0.104), (0.122, 0.104), (-0.118, 0.104)], 0.02, 3
            )
            t.sheet("side", flat(brass), (0.932, 1.042), BRASS, bevel=0.005)
            t.turned(
                (px, 1.04, pz), (px, 9, pz), [(0, 0.088), (0.012, 0.088), (0.017, 0.082)], BRASS, 30
            )
            t.turned(
                (px, 1.05, pz),
                (px, 9, pz),
                [(0, 0.068), (0.026, 0.068), (0.031, 0.062)],
                BRIGHT,
                28,
            )
            low, high = spot(-0.168, -0.15, 0.985), spot(-0.168, 0.135, 0.985)
            t.turned(
                low, high, [(0, 0.046), (0.006, 0.05), (0.279, 0.05), (0.285, 0.046)], BRIGHT, 24
            )
            with t.fine():
                for u in (-0.012, 0.014):
                    foot = spot(-0.168 + u, -0.15, 0.985)
                    t.turned(
                        foot,
                        foot - up,
                        [(0, 0.012), (0.024, 0.012), (0.026, 0.007), (0.05, 0.007)],
                        BRIGHT,
                        8,
                    )
                for u in (-0.15, 0.03):
                    head = spot(u, 0.118 if u > 0 else 0.13, 0.985)
                    t.turned(
                        head,
                        head + up,
                        [(0, 0.024), (0.024, 0.024), (0.03, 0.013), (0.055, 0.012)],
                        BRIGHT,
                        12,
                    )
                cup(t, spot(0.03, 0.17, 0.985), 0.7)
                for v in (-0.08, 0.08):
                    nut(t, spot(0.16, v, 1.03), (0, 1, 0), RODS, 0.011)
            crosshead(t, end)
            # The slide bars: the lower one in sight, the upper one behind the valance.
            a, b = LEG_X[1] - 0.012, CYLINDER_X[0]
            for z0, z1 in ((1.050, 1.105), (1.438, 1.493)):
                t.box((a, b), (y - 0.055, y + 0.055), (z0, z1), RODS, 0.004)
            t.box((b - 0.12, b + 0.004), (y - 0.065, y + 0.065), (0.975, 1.052), RODS, 0.006)
            t.box((a, a + 0.085), (y - 0.07, y + 0.07), (0.985, 1.052), RODS, 0.006)
            for d in (-0.035, 0.035):
                nut(t, (a + 0.045, y + d, 0.985), (0, 0, -1), RODS, 0.017)
            bracket(t)
            gland(t, end)
            cylinder(t)
            drains(t)


def crosshead(t: Train, x: float) -> None:
    """A slab of bright steel waisted in the middle, with the pin's nut and the brass slippers it slides on."""
    y, z = CYLINDER[0], LINE_Z
    half = [(0.148, 0.128), (0.148, 0.104), (0.118, 0.086), (0.094, 0.052), (0.094, -0.052)]
    half += [(0.118, -0.086), (0.148, -0.104), (0.148, -0.134)]
    slab = [(x + u, z + v) for u, v in [*half, *[(-u, v) for u, v in half[::-1]]]]
    for a in (y + 0.028, y - 0.062):
        t.sheet("side", slab, (a, a + 0.034), WORN.shaded(1.08), bevel=0.004)
    for a, b in ((0.126, 0.166), (-0.167, -0.13)):
        t.box((x - 0.156, x + 0.156), (y - 0.078, y + 0.078), (z + a, z + b), BRASS, 0.004)
    t.box((x - 0.13, x + 0.13), (y - 0.028, y + 0.028), (z + 0.066, z + 0.13), WORN)
    t.box((x - 0.13, x + 0.13), (y - 0.028, y + 0.028), (z - 0.132, z - 0.066), WORN)
    out = y + 0.062
    t.turned((x, out, z), (x, 9, z), [(0, 0.074), (0.01, 0.074), (0.014, 0.068)], WORN, 28)
    with t.fine():
        t.turned(
            (x, out + 0.014, z),
            (x, 9, z),
            [(0, 0.04), (0.006, 0.043), (0.026, 0.043), (0.032, 0.037)],
            BRIGHT,
            6,
        )
        t.turned(
            (x, out + 0.046, z),
            (x, 9, z),
            [(0, 0.024), (0.02, 0.024), (0.026, 0.017)],
            BRIGHT.shaded(0.85),
            14,
        )
        cup(t, (x + 0.07, y, z + 0.166), 0.6)
        cup(t, (x - 0.07, y, z + 0.166), 0.6)


def bracket(t: Train) -> None:
    """The bracket under the running plate, a brown plate across her with a hole for the rod and a bright edge, turned in below
    to the frames."""
    top = 1.49
    corner = [
        (1.162 - 0.15 * (1 - math.cos(a)), 0.99 - 0.16 * math.sin(a))
        for a in (math.pi / 2 * k / 8 for k in range(9))
    ]
    line = [(FRAME, top), (1.162, top), *corner, (0.80, 0.822), (0.70, 0.80), (FRAME, 0.79)]
    hole = rounded([(0.86, 1.0), (1.105, 1.0), (1.105, 1.41), (0.86, 1.41)], 0.03, 3)
    t.sheet("front", line, LEG_X, BROWN, [hole])
    rim = [Vector((sum(LEG_X) / 2, u, v)) for u, v in line[1:]]
    t.bar(rim, 0.044, 0.009, WORN, (0, 1, 0))
    with t.fine():
        ring = [(FRAME + 0.03, 1.38), (FRAME + 0.03, 0.825), (0.80, 0.852), (1.0, 0.86)]
        ring += [(1.055, 0.88), (1.105, 0.925), (1.132, 0.99), (1.132, 1.44)]
        inner = rounded([(0.835, 0.975), (1.0, 0.975), (1.0, 0.975)], 0.02, 2)
        for name, x in (("front", LEG_X[1]), ("back", LEG_X[0])):
            t.lining(name, x, ring, 0.0095, LINE)
            t.lining(name, x, [(0.835, 1.435), *inner[:1], (1.115, 0.975)], 0.0095, LINE)
    t.box((LEG_X[0] - 0.05, LEG_X[1] + 0.05), (0.66, 1.15), (1.462, 1.488), BROWN, 0.004)


def gland(t: Train, x: float) -> None:
    """What the piston's rod comes out through: a flange with studs, a brass gland and the boss where rod and crosshead join."""
    y, z = CYLINDER[0], LINE_Z
    back = CYLINDER_X[0]
    t.tube((x + 0.09, y, z), (back, y, z), 0.031, BRIGHT, 18)
    boss = [(0.09, 0.05), (0.098, 0.054), (0.2, 0.054), (0.208, 0.05), (0.214, 0.033)]
    t.turned((x, y, z), (9, y, z), boss, WORN, 22, caps=False)
    with t.fine():
        t.box((x + 0.13, x + 0.15), (y - 0.062, y + 0.066), (z - 0.026, z + 0.026), BRIGHT, 0.002)
    foot = [(0, 0.15), (0.03, 0.15), (0.034, 0.142)]
    t.turned((back + 0.004, y, z), (-9, y, z), foot, GEAR, 28)
    t.turned((back - 0.03, y, z), (-9, y, z), [(0, 0.09), (0.05, 0.088), (0.054, 0.07)], GEAR, 22)
    flat = [(0.088 * math.cos(a), 0.053 * math.sin(a)) for a in turns(24)]
    t.sheet(
        "front", [(y + v, z + u) for u, v in flat], (back - 0.138, back - 0.116), BRASS, bevel=0.003
    )
    t.turned(
        (back - 0.138, y, z),
        (-9, y, z),
        [(-0.05, 0.047), (0.012, 0.047), (0.018, 0.036)],
        BRASS,
        20,
    )
    with t.fine():
        for d in (-0.066, 0.066):
            t.tube((back - 0.165, y, z + d), (back - 0.03, y, z + d), 0.0095, BRIGHT, 8)
            nut(t, (back - 0.138, y, z + d), (-1, 0, 0), BRIGHT, 0.016)
        t.bolts(
            around((back - 0.03, y, z), (-1, 0, 0), 0.122, 6, 0.52),
            (-1, 0, 0),
            GEAR.shaded(1.5),
            0.017,
        )
        cup(t, (back - 0.127, y, z + 0.088), 0.75)


def cylinder(t: Train) -> None:
    """A cylinder in black lagging between two bright rings, with a polished cover in front whose nuts run on in over the
    plate that ties it to the frame."""
    y, z, r = CYLINDER
    back, front = CYLINDER_X
    t.turned((back, y, z), (9, y, z), [(0.02, r), (front - back - 0.02, r)], BLACK, 56, caps=False)
    t.turned(
        (back, y, z),
        (9, y, z),
        [(0, 0.12), (0, r + 0.004), (0.026, r + 0.007), (0.028, r)],
        WORN.shaded(1.1),
        56,
        caps=False,
    )
    ring = [(-0.04, r), (-0.037, r + 0.008), (-0.004, r + 0.01), (0.0, r + 0.006), (0.0, r - 0.02)]
    t.turned((front, y, z), (9, y, z), ring, BRIGHT, 56, caps=False)
    # Behind, black sheet closes the lagging in towards the frames.
    with t.fine():
        t.turned(
            (back - 0.001, y, z),
            (-9, y, z),
            [(0, r - 0.012), (0.004, r - 0.012), (0.004, 0.14)],
            BLACK,
            48,
            caps=False,
        )
    rad = r + 0.004
    round_ = [
        (y + rad * math.cos(a), z + rad * math.sin(a))
        for a in (math.radians(-90 + 180 * k / 24) for k in range(25))
    ]
    plate = [(FRAME + 0.01, z - rad), *round_, (FRAME + 0.01, z + rad)]
    t.sheet("front", plate, (front - 0.002, front + 0.03), WORN.shaded(1.12), bevel=0.004)
    t.turned(
        (front + 0.03, y, z),
        (9, y, z),
        [(0, 0.195), (0.004, 0.19), (0.004, 0)],
        WORN.shaded(1.16),
        40,
    )
    with t.fine():
        for a in range(-90, 91, 30):
            c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            nut(t, (front + 0.03, y + 0.245 * c, z + 0.245 * s_), (1, 0, 0), BRIGHT, 0.021)
        for u in (0.86, 0.735):
            for way in (-1, 1):
                nut(t, (front + 0.03, u, z + way * 0.245), (1, 0, 0), BRIGHT, 0.021)
        for a in (28.0, 100.0):
            c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            for x in (back + 0.07, front - 0.09):
                at = Vector((x, y + r * c, z + r * s_))
                t.turned(
                    at,
                    at + Vector((0, c, s_)),
                    [(0, 0.017), (0.006, 0.016), (0.008, 0)],
                    BLACK.shaded(1.4),
                    10,
                )
    # Above it the smokebox runs down, below it is closed in to the frames.
    t.box((back + 0.03, front), (0.62, y), (z - r + 0.004, z - r + 0.03), SMOKY)


def drains(t: Train) -> None:
    """The brass cocks that let the water out of a cylinder, one at each end, and the bright link that opens both."""
    y, z, r = CYLINDER
    xs = (CYLINDER_X[0] + 0.055, CYLINDER_X[1] - 0.075)
    y -= 0.015
    low = z - r
    with t.fine():
        for x in xs:
            stem = [
                (0.0, 0.032),
                (-0.012, 0.032),
                (-0.015, 0.021),
                (-0.045, 0.021),
                (-0.049, 0.029),
                (-0.066, 0.029),
            ]
            stem += [
                (-0.07, 0.017),
                (-0.105, 0.017),
                (-0.108, 0.024),
                (-0.15, 0.022),
                (-0.156, 0.012),
                (-0.18, 0.011),
            ]
            t.turned((x, y, low), (x, y, -9), [(-u, v) for u, v in stem], BRASS, 10)
            t.turned(
                (x, y - 0.03, low - 0.128),
                (x, 9, low - 0.128),
                [(0, 0.016), (0.075, 0.019), (0.082, 0.012)],
                BRASS,
                10,
            )
            t.pipe(
                [(x, y, low - 0.13), (x - 0.045, y, low - 0.14), (x - 0.06, y, low - 0.185)],
                0.01,
                BRASS,
                8,
                0.02,
            )
            t.box(
                (x - 0.012, x + 0.012),
                (y + 0.048, y + 0.058),
                (low - 0.17, low - 0.115),
                BRIGHT,
                0.002,
            )
        t.box(
            (xs[0] - 0.02, xs[1] + 0.03),
            (y + 0.056, y + 0.066),
            (low - 0.178, low - 0.155),
            BRIGHT,
            0.002,
        )
        for x in (xs[0], xs[1], xs[0] + 0.2):
            nut(t, (x, y + 0.066, low - 0.166), (0, 1, 0), BRIGHT, 0.011)
        arm = [
            Vector((xs[0] + 0.2, y + 0.05, low - 0.166)),
            Vector((xs[0] + 0.185, y + 0.045, low - 0.075)),
        ]
        t.bar(arm, 0.012, 0.026, WORN, (1, 0, 0))
        t.turned(
            (arm[1].x, 0.6, arm[1].z),
            (arm[1].x, 9, arm[1].z),
            [(0, 0.017), (y - 0.545, 0.017), (y - 0.54, 0.026), (y - 0.515, 0.026)],
            WORN,
            12,
        )


def valve_gear(t: Train) -> None:
    """Between the frames: the driving axle with two eccentrics a side, their rods to a slotted link, the spindle on into the
    chest between the cylinders, and the shaft that lifts the links."""
    x, r = AXLE
    t.tube((x, -0.7, r), (x, 0.7, r), 0.1, GEAR, 20)
    ruddy = Paint((150, 62, 40))
    for s in (-1, 1):
        turn = CRANK + (0.0 if s < 0 else 90.0)
        for k, bent in enumerate((105.0, 255.0)):
            q = s * (0.16 + 0.09 * k)
            a = math.radians(turn + bent)
            ex, ez = x + 0.075 * math.cos(a), r + 0.075 * math.sin(a)
            t.turned((ex, q - 0.03, ez), (ex, 9, ez), [(0, 0.17), (0.06, 0.17)], ruddy, 24)
            t.turned(
                (ex, q - 0.021, ez),
                (ex, 9, ez),
                [(0, 0.19), (0.042, 0.19)],
                OLD_BRASS.shaded(0.7),
                24,
            )
            t.bar(
                [(ex + 0.17, q, ez), (0.55, q, 1.27 + (0.16 if k else -0.16))],
                0.024,
                0.05,
                ruddy,
                (0, 0, 1),
            )
        link = [
            (0.60 + 0.06 * math.cos(1.2 * a), 1.27 + 0.22 * a) for a in (-1.0, -0.5, 0.0, 0.5, 1.0)
        ]
        t.sheet("side", ribbon_of(link, 0.07), (s * 0.17, s * 0.235), ruddy, bevel=0.004)
        t.tube((0.64, s * 0.2, 1.27), (2.05, s * 0.16, 1.3), 0.022, BRIGHT, 10)
        t.bar([(0.62, s * 0.25, 1.49), (0.32, s * 0.25, 1.53)], 0.022, 0.05, ruddy)
    t.tube((0.3, -0.62, 1.53), (0.3, 0.62, 1.53), 0.036, ruddy, 14)
    # The fire's box hangs down between the axles behind, with the ash pan under it.
    t.box((FIREBOX[0], FIREBOX[1]), (-0.6, 0.6), (0.66, 1.3), DULL.shaded(0.75))
    pan = []
    for h, a, b, w in (
        (0.66, -3.26, -1.6, 0.6),
        (0.46, -3.0, -1.75, 0.54),
        (0.40, -2.94, -1.8, 0.5),
    ):
        pan.append([(a, -w, h), (b, -w, h), (b, w, h), (a, w, h)])
    t.loft(pan, DULL.shaded(0.85))


def brakes(t: Train) -> None:
    """An iron block ahead of each driving and trailing wheel on its hanger, the flat rods low outside the wheels that pull
    both on, with a turnbuckle between them, and the shaft under the footplate."""
    iron = GEAR.shaded(1.15)
    y = 0.885
    foot = {}
    for x, r, high in ((*AXLE, 1.0), (*TRAILER, 0.92)):
        with t.both_sides():
            a0, a1 = (-34.0, -8.0) if r > 1 else (-22.0, 24.0)
            shoe = [
                *arc(x, r, r + 0.012, a0, a1, 9),
                *arc(x, r, r + (0.095 if r > 1 else 0.085), a1 - 3, a0 + 3, 7),
            ]
            t.sheet("side", shoe, (0.69, 0.80), BLOCKS, bevel=0.006)
            top = Vector(
                (x + (r + 0.12) * math.cos(math.radians(-10 if r > 1 else 28)), 0.835, high)
            )
            low = Vector(
                (x + (r + 0.13) * math.cos(math.radians(-48 if r > 1 else -40)), 0.835, 0.27)
            )
            spot = top.lerp(low, 0.42 if r > 1 else 0.5)
            bow = [top, top.lerp(low, 0.4) + Vector((0.045, 0, 0)), low]
            t.bar(curved(bow, 4), 0.03, 0.085, iron, (1, 0, 0))
            t.bar([spot + Vector((-0.1, 0, 0.03)), spot + Vector((0.05, 0, 0))], 0.05, 0.08, iron)
            for at, size in ((top, 0.06), (spot + Vector((0.03, 0, 0)), 0.042), (low, 0.045)):
                t.turned(
                    (at.x, 0.80, at.z),
                    (at.x, 9, at.z),
                    [(0, size), (0.06, size), (0.066, 0.8 * size)],
                    iron,
                    16,
                )
                nut(t, (at.x, 0.866, at.z), (0, 1, 0), iron, 0.022)
            t.tube((top.x, 0.62, top.z), (top.x, 0.82, top.z), 0.034, iron, 12)
            foot[x] = low
        t.box((low.x - 0.03, low.x + 0.03), (-0.9, 0.9), (0.235, 0.305), iron, 0.006)
    one, two = foot[AXLE[0]], foot[TRAILER[0]]
    with t.both_sides():
        ends = (-2.30, -2.55)
        for a, b in ((one.x + 0.02, ends[0]), (ends[1], two.x - 0.02), (two.x + 0.02, -4.30)):
            t.box(tuple(sorted((a, b))), (y - 0.009, y + 0.009), (0.238, 0.302), iron, 0.003)
        for a in (one.x, two.x):
            t.turned(
                (a, 0.86, 0.27),
                (a, 9, 0.27),
                [(0, 0.047), (0.05, 0.047), (0.054, 0.034), (0.075, 0.03)],
                iron,
                16,
            )
        t.tube((ends[1] - 0.05, y, 0.27), (ends[0] + 0.05, y, 0.27), 0.019, WORN, 12)
        t.turned(
            (-2.49, y, 0.27),
            (9, y, 0.27),
            [(0, 0.03), (0.02, 0.036), (0.11, 0.036), (0.13, 0.03)],
            WORN,
            6,
        )
        for a, way in ((ends[0], 1), (ends[1], -1)):
            t.box(
                tuple(sorted((a + way * 0.09, a - way * 0.02))),
                (y - 0.022, y + 0.022),
                (0.235, 0.305),
                iron,
                0.004,
            )
            with t.fine():
                t.turned(
                    (a + way * 0.04, y + 0.022, 0.27),
                    (a + way * 0.04, 9, 0.27),
                    [(0, 0.017), (0.012, 0.015), (0.012, 0)],
                    WORN,
                    10,
                )
        # A thin rod up behind the driver to the footplate, and the sand pipe down before it.
        t.tube((-2.262, 0.93, 0.3), (-2.262, 0.93, 1.2), 0.011, iron, 8)
        sand = [(0.60, 0.80, 1.44), (0.58, 0.80, 1.2), (0.505, 0.79, 0.94)]
        sand += [
            (
                AXLE[0] + 1.36 * math.cos(math.radians(a)),
                0.765,
                1.232 + 1.36 * math.sin(math.radians(a)),
            )
            for a in (-26, -36, -46, -55)
        ]
        t.pipe(curved([Vector(p) for p in sand], 3), 0.02, iron, 10, 0)
    t.tube((-4.30, -0.9, 0.42), (-4.30, 0.9, 0.42), 0.042, iron, 14)
    with t.both_sides():
        t.bar([(-4.30, y - 0.005, 0.45), (-4.30, y - 0.005, 0.25)], 0.03, 0.07, iron, (1, 0, 0))


def feeds(t: Train) -> None:
    """The two feed cocks behind each driver: red spindles up through the running plate to brass handles, and the red injector
    under it with its brass nuts and copper pipes."""
    y = 0.975
    with t.both_sides():
        for x, high in ((-2.505, 1.443), (-2.396, 1.512)):
            t.tube((x, y, 0.5), (x, y, high), 0.0165, RED, 12)
            with t.fine():
                collar = [(0, 0.034), (0.008, 0.034), (0.012, 0.024), (0.042, 0.022)]
                t.turned((x, y, rise(x)), (x, y, 9), collar, BRASS, 16)
                grip = [
                    (0, 0.012),
                    (0.004, 0.02),
                    (0.012, 0.066),
                    (0.02, 0.068),
                    (0.024, 0.03),
                    (0.04, 0.012),
                    (0.046, 0),
                ]
                t.turned((x, y, high - 0.012), (x, y, 9), grip, BRASS, 14)
                for h in (0.6, 1.12):
                    t.turned(
                        (x, y, h), (x, y, 9), [(0, 0.0225), (0.02, 0.0225)], RED.shaded(0.9), 10
                    )
        body = [
            (0, 0.03),
            (0.03, 0.05),
            (0.09, 0.05),
            (0.1, 0.036),
            (0.22, 0.036),
            (0.23, 0.052),
            (0.3, 0.052),
            (0.31, 0.034),
            (0.36, 0.03),
        ]
        t.turned((-2.66, y - 0.02, 0.47), (9, y - 0.02, 0.47), body, RED, 20)
        for x in (-2.505, -2.396):
            t.turned(
                (x, y - 0.01, 0.47),
                (x, y, 9),
                [(-0.055, 0.03), (-0.04, 0.04), (0.055, 0.04), (0.07, 0.024)],
                RED,
                16,
            )
        with t.fine():
            for x in (-2.675, -2.312):
                t.turned(
                    (x, y - 0.02, 0.47), (9, y - 0.02, 0.47), [(0, 0.042), (0.03, 0.042)], BRASS, 6
                )
            t.turned(
                (-2.505, y, 0.42),
                (-2.505, y, -9),
                [(0, 0.03), (0.02, 0.03), (0.024, 0.02)],
                BRASS,
                6,
            )
        spout = [(-2.396, y - 0.01, 0.46), (-2.35, y + 0.01, 0.40), (-2.30, y + 0.035, 0.36)]
        t.pipe(curved([Vector(p) for p in spout], 3), 0.022, COPPER, 12, 0)
        t.pipe(
            [
                (-2.66, y - 0.02, 0.47),
                (-2.84, y - 0.06, 0.47),
                (-2.9, 0.78, 0.62),
                (-2.9, 0.74, 1.2),
            ],
            0.024,
            COPPER,
            12,
            0.06,
        )
        t.pipe(
            [
                (-2.3, y - 0.02, 0.47),
                (-2.24, y - 0.05, 0.5),
                (-2.21, 0.70, 0.62),
                (-2.21, 0.66, 1.2),
            ],
            0.022,
            COPPER,
            12,
            0.05,
        )


# The running plate and what stands on it


HEM = 0.095
"""How deep the valance under the running plate's edge is."""
CROWN = (-1.236, -0.832)
"""Where the works plate is let into it."""
WHEEL_AT = (-0.980, 1.240)
SPLASH_R = 1.318
"""Round what point the splasher's rim runs, and how far out."""
SPLASH_Y = 0.925
SAND = (0.797, 2.302)
SAND_ROD = (0.862, 2.371)
"""Where the bar that works the sand lies, out and up: it runs through the splasher over the wheel."""
"""How far forward and how high the sandbox ahead of the splasher reaches."""


def under(x: float, d: float) -> tuple[float, float]:
    """A place on the valance, d down from the plate's top, square to it."""
    way = slope(x)
    return x - way.x * d, rise(x) - way.z * d


def hem(t: Train, spots: Sequence[float], a: float, b: float, y: float, paint: Paint) -> None:
    """A band along the valance's face between two depths."""
    for x0, x1 in pairwise(spots):
        ring = [under(x0, b), under(x1, b), under(x1, a), under(x0, a)]
        t.face([(u, y, v) for u, v in ring], paint, (0, 1, 0))


def running_plate(t: Train) -> None:
    """The plate along her sides, level, up in a wave over the cranks and down again behind, and the brown valance under its
    edge lined in red; in front of the cylinders it is a wide platform."""
    back, front = PLATE_ENDS
    thick = 0.014
    spots = wavy(back, 1.945)
    spots = sorted({*spots, *CROWN, CAB[0], CAB[1], 0.33, SAND[0], -2.30})
    with t.both_sides():
        for a, b in pairwise(spots):
            za, zb = rise(a), rise(b)
            middle = (a + b) / 2
            inner = 0.90 if -2.30 < middle < SAND[0] else 0.62
            if middle < CAB[1]:
                inner = 0.0 if middle < CAB[0] else 0.66
            for out, dz, paint in ((1, 0.0, DECK), (-1, thick, DULL)):
                ring = [
                    (a, inner, za - dz),
                    (b, inner, zb - dz),
                    (b, PLATE - 0.004, zb - dz),
                    (a, PLATE - 0.004, za - dz),
                ]
                t.face(ring, paint, (0, 0, out))
            edge = [(0.0, PLATE - 0.005), (0.0045, PLATE), (0.016, PLATE)]
            for (d0, y0), (d1, y1) in pairwise(edge):
                p, q, r, s = under(a, d0), under(b, d0), under(b, d1), under(a, d1)
                ring = [(p[0], y0, p[1]), (q[0], y0, q[1]), (r[0], y1, r[1]), (s[0], y1, s[1])]
                t.face(ring, WORN if d0 == 0.0 else BLACK, (0, 1, 0.3))
            # The valance's back and its foot.
            for y, out in ((PLATE - 0.016, -1),):
                p, q, r, s = under(a, thick), under(b, thick), under(b, HEM), under(a, HEM)
                t.face(
                    [(p[0], y, p[1]), (q[0], y, q[1]), (r[0], y, r[1]), (s[0], y, s[1])],
                    UMBER,
                    (0, out, 0),
                )
            r, s = under(b, HEM), under(a, HEM)
            ring = [
                (s[0], PLATE - 0.016, s[1]),
                (r[0], PLATE - 0.016, r[1]),
                (r[0], PLATE - 0.002, r[1]),
                (s[0], PLATE - 0.002, s[1]),
            ]
            t.face(ring, BLACK, (0, 0, -1))
        for x0, x1 in ((back, CROWN[0]), (CROWN[1], 1.945)):
            run = [x for x in spots if x0 <= x <= x1]
            hem(t, run, 0.016, HEM, PLATE - 0.002, BROWN)
            hem(t, run, HEM - 0.007, HEM, PLATE - 0.0008, BLACK)
            with only_afar(t, BROWN, 0.2):
                hem(t, run, 0.018, HEM - 0.008, PLATE - 0.0014, LINE)
            inside = [
                x0 + (0.03 if x0 > back else 0.022),
                *[x for x in run if x0 + 0.035 < x < x1 - 0.035],
                x1 - 0.03,
            ]
            with t.fine():
                for a, b in ((0.0245, 0.0335), (0.0745, 0.0835)):
                    ends = [inside[0] + 0.012, *inside[1:-1], inside[-1] - 0.012]
                    hem(t, ends, a, b, PLATE + 0.0008, LINE)
                for x, way in ((inside[0], 1), (inside[-1], -1)):
                    # Each end closes with its corners cut in.
                    path = [
                        (x + way * 0.013, 0.029),
                        (x + way * 0.013, 0.039),
                        (x, 0.0405),
                        (x, 0.0675),
                        (x + way * 0.013, 0.069),
                        (x + way * 0.013, 0.079),
                    ]
                    line = [Vector((*under(u, d), 0)).xzy for u, d in path]
                    t.bar(
                        [p + Vector((0, PLATE, 0)) for p in line], 0.0085, 0.0016, LINE, (0, 1, 0)
                    )
        p = [under(back, 0.0), under(back, HEM)]
        ring = [
            (p[0][0], PLATE - 0.016, p[0][1]),
            (p[0][0], PLATE, p[0][1]),
            (p[1][0], PLATE, p[1][1]),
            (p[1][0], PLATE - 0.016, p[1][1]),
        ]
        t.face(ring, BLACK, (-1, 0, 0))
        t.box(
            (back, back + 0.012),
            (0.0, PLATE - 0.005),
            (rise(back) - 0.05, rise(back) - 0.001),
            BLACK,
        )
    works_plate(t)
    # The platform in front, level from the smokebox to the beam.
    z = SWEEP[0][1]
    for s in (-1, 1):
        ring = [
            (2.78, 0.0, z),
            (front, 0.0, z),
            (front, s * (PLATE - 0.012), z),
            (2.78, s * (PLATE - 0.012), z),
        ]
        t.face(ring, DECK, (0, 0, 1))
        t.face([(x, y, h - 0.014) for x, y, h in ring], DULL, (0, 0, -1))
        t.box(
            (2.87, front),
            tuple(sorted((s * (PLATE - 0.014), s * PLATE))),
            (z - 0.018, z),
            BLACK,
            0.004,
            edge=WORN,
        )
    studs(t)


def studs(t: Train) -> None:
    """The small raised dots that keep a boot from slipping on the wave, and the rows of rivets along the edges."""
    with t.both_sides():
        dots = []
        x, k = -2.24, 0
        while x < 0.30:
            for j in range(4):
                y = 0.955 + 0.050 * j + (0.025 if k % 2 else 0.0)
                off = min(abs(x + 0.43), abs(x + 1.745))
                if off > 0.10:
                    dots.append((x, y))
            x += 0.055 * slope(x).z
            k += 1
        with t.fine():
            for x, y in dots:
                at = Vector((x, y, rise(x)))
                t.turned(
                    at,
                    at + slope(x),
                    [(0.0, 0.0085), (0.004, 0.0)],
                    TOPS.shaded(1.25),
                    4,
                    caps=False,
                )
        run = [x for x in (-4.52 + 0.098 * k for k in range(67)) if x < 1.9]
        for x in run:
            at = (x, PLATE - 0.032, rise(x))
            heads(t, [at], slope(x), TOPS.shaded(1.5), 0.0115)
        ahead = [2.96 + 0.1025 * k for k in range(12)]
        z = SWEEP[0][1]
        heads(t, [(x, PLATE - 0.034, z) for x in ahead], (0, 0, 1), TOPS.shaded(1.6), 0.0125)
        heads(
            t,
            [(x, FRAME - 0.05, z) for x in (3.56, 3.66, 3.76, 3.86, 3.96)],
            (0, 0, 1),
            TOPS.shaded(1.5),
            0.0125,
        )
        heads(
            t,
            [(4.142, 0.06 + 0.111 * k, z) for k in range(10)],
            (0, 0, 1),
            TOPS.shaded(1.6),
            0.0125,
        )
        heads(
            t, [(3.52, 0.76 + 0.105 * k, z) for k in range(4)], (0, 0, 1), TOPS.shaded(1.5), 0.0125
        )
        # Brass caps over the oil pipes to the slide bar and the crosshead, and an oil cup by the smokebox.
        for x in (0.985, 1.335):
            shape = [
                (0, 0.029),
                (0.006, 0.029),
                (0.008, 0.02),
                (0.03, 0.02),
                (0.034, 0.026),
                (0.046, 0.024),
                (0.048, 0),
            ]
            t.turned((x, 1.08, rise(x)), (x, 1.08, 9), shape, BRASS, 16)
        pot = [
            (0, 0.02),
            (0.014, 0.018),
            (0.02, 0.012),
            (0.045, 0.012),
            (0.05, 0.026),
            (0.066, 0.036),
            (0.088, 0.036),
            (0.104, 0.024),
            (0.112, 0.008),
            (0.126, 0.008),
            (0.13, 0),
        ]
        t.turned((1.735, 1.06, 1.517), (1.735, 1.06, 9), pot, BRASS, 18)
        with t.fine():
            t.pipe(
                [(1.735, 1.06, 1.55), (1.66, 1.06, 1.55), (1.62, 1.06, 1.545), (1.60, 1.06, 1.52)],
                0.009,
                BRASS,
                8,
                0.02,
            )
            t.ball((1.585, 1.06, 1.54), 0.018, BRASS, 10)
            t.pipe(
                [(1.80, 1.03, 1.39), (1.80, 1.03, 1.35), (1.88, 1.03, 1.345), (1.97, 1.03, 1.345)],
                0.009,
                BRASS,
                8,
                0.03,
            )
            for x in (0.47, 0.56):
                nut(t, (x, 1.03, rise(x)), (0, 0, 1), SMOKY.shaded(1.2), 0.021)


def works_plate(t: Train) -> None:
    """The maker's plate that follows the crown of the wave, brass letters raised on dark bronze."""
    a, b = CROWN
    middle = (a + b) / 2
    run = [a + (b - a) * k / 10 for k in range(11)]
    with t.both_sides():
        hem(t, run, 0.016, HEM, PLATE - 0.002, UMBER)
        with t.fine():
            hem(t, [a + 0.008, *run[1:-1], b - 0.008], 0.018, HEM - 0.003, PLATE + 0.001, PLAQUE)

    def onto(at: float) -> Callable[[Vector], tuple[float, float, float]]:
        def bend(p: Vector) -> tuple[float, float, float]:
            u, v = under(middle + p.x, -p.z)
            return u, p.y, v

        return bend

    rows = [
        ("GREAT NORTHERN RAILWAY C", -0.0095, -0.031, 0.0165, 0.322, "block"),
        ("o", 0.1595, -0.0285, 0.0085, 0.009, "block"),
        ("N", -0.1335, -0.0545, 0.0155, 0.013, "block"),
        ("o", -0.1215, -0.052, 0.008, 0.008, "block"),
        ("50", -0.099, -0.0545, 0.0155, 0.026, "block"),
        ("MAKERS", 0.0, -0.0535, 0.0175, 0.118, "clarendon"),
        ("1870", 0.108, -0.0545, 0.0155, 0.058, "block"),
        ("DONCASTER", -0.002, -0.0775, 0.0155, 0.17, "block"),
    ]
    with t.fine():
        for s, name in ((-1, "right"), (1, "left")):
            with t.bent(onto(s)):
                for words, u, v, high, long, font in rows:
                    t.lettering(
                        words,
                        name,
                        s * (PLATE + 0.001),
                        (-s * u, v),
                        high,
                        OLD_BRASS,
                        font,
                        long,
                        depth=0.0016,
                        curves=1,
                    )
                for u in (-0.076, 0.07):
                    t.box(
                        (-s * u - 0.003, -s * u + 0.003),
                        tuple(sorted((s * PLATE, s * (PLATE + 0.0022)))),
                        (-0.056, -0.053),
                        OLD_BRASS,
                    )
            at = under(middle - s * -0.1535, 0.057)
            t.turned(
                (at[0], s * PLATE, at[1]),
                (at[0], s * 9, at[1]),
                [(0, 0.0065), (0.002, 0.0062), (0.002, 0)],
                GEAR,
                10,
            )
    with t.both_sides(), only_afar(t, UMBER, 0.18, 0.0004):
        hem(t, run, 0.022, HEM - 0.008, PLATE - 0.0006, OLD_BRASS)


def splash(r: float, up: float = 0.0, n: int = 50) -> Outline:
    """The outline of all that is within r of the middle of the splasher's rim and over the running plate by `up`."""
    (cx, cz), line = WHEEL_AT, []
    for k in range(n + 1):
        a = math.radians(-10 + 200 * k / n)
        x, z = cx + r * math.cos(a), cz + r * math.sin(a)
        if z > rise(x) + up + 0.004:
            line.append((x, z))
    ahead, behind = line[0][0], line[-1][0]
    low = []
    for x in wavy(behind + 0.002, ahead - 0.002):
        way = slope(x)
        u, v = x + way.x * up, rise(x) + way.z * up
        if (u - cx) ** 2 + (v - cz) ** 2 < r * r and behind < u < ahead:
            low.append((u, v))
    return [*line, *low]


def slot(k: int, grow: float = 0.0) -> Outline:
    """The k-th of the eleven slots through the splasher, a little wider all round by `grow`."""
    a = math.radians(153.5 - 12.65 * k)
    low, high, half = 0.858, 1.087, 0.0665
    if k in (0, 10):
        low += 0.045
    cx, cz = WHEEL_AT
    c, s = math.cos(a), math.sin(a)
    r = half + grow
    line = [(high + r * math.sin(b), r * math.cos(b)) for b in (math.pi * j / 7 for j in range(8))]
    line += [(low - r * math.sin(b), -r * math.cos(b)) for b in (math.pi * j / 7 for j in range(8))]
    return [(cx + u * c - v * s, cz + u * s + v * c) for u, v in line]


def splashers(t: Train) -> None:
    """The great splasher over each driver: a green face with eleven slots through it, each edged in white, in a broad brass
    rim, its green top back to the boiler, and the sandbox that stands against it in front."""
    (cx, cz), r, out = WHEEL_AT, SPLASH_R, SPLASH_Y
    slots = [slot(k) for k in range(11)]
    rim = [math.radians(a) for a in (11.9 + (178.6 - 11.9) * k / 52 for k in range(53))]

    def at(a: float, far: float) -> tuple[float, float]:
        return cx + far * math.cos(a), cz + far * math.sin(a)

    with t.both_sides():
        t.sheet("side", splash(r - 0.01), (out - 0.008, out), GREEN, slots, edge=BLACK)
        band = [at(a, r) for a in rim] + [at(a, r - 0.052) for a in rim[::-1]]
        t.sheet("side", band, (out - 0.004, out + 0.011), BRASS)
        # From afar the slots' white edges run together over all the green between them.
        field = [at(math.radians(a), 1.172) for a in range(16, 165, 4)]
        field += [at(math.radians(a), 0.745) for a in range(152, 27, -4)]
        with only_afar(t, GREEN, 0.27):
            t.sheet("side", field, (out, out + 0.0006), WHITE, slots)
        with t.fine():
            black = [at(a, r - 0.05) for a in rim] + [at(a, r - 0.071) for a in rim[::-1]]
            t.sheet("side", black, (out, out + 0.0026), BLACK)
            t.sheet(
                "side",
                splash(r - 0.071, 0.026),
                (out, out + 0.0032),
                WHITE,
                [splash(r - 0.083, 0.038)],
            )
            for k in range(11):
                t.sheet("side", slot(k, 0.0225), (out, out + 0.0034), WHITE, [slot(k, 0.0105)])
                t.sheet("side", slot(k, 0.0105), (out, out + 0.0026), BLACK, [slot(k)])
        with only_afar(t, GREEN, 0.2):
            low = splash(r - 0.071, 0.012)
            t.sheet("side", low, (out, out + 0.0004), WHITE, [splash(r - 0.13, 0.072)])
        # The top, back to the boiler, with a flange turned up against it, and the dark behind the wheel.
        for a, b in pairwise(rim):
            (x0, z0), (x1, z1) = at(a, r), at(b, r)
            for y0, y1, h0, h1 in (
                (out + 0.008, 0.72, 0.0, 0.0),
                (0.72, 0.69, 0.0, 0.012),
                (0.69, 0.665, 0.012, 0.045),
            ):
                (p0, q0), (p1, q1) = at(a, r + h0), at(b, r + h0)
                (p2, q2), (p3, q3) = at(b, r + h1), at(a, r + h1)
                t.face(
                    [(p0, y0, q0), (p1, y0, q1), (p2, y1, q2), (p3, y1, q3)],
                    GREEN,
                    ((x0 + x1) / 2 - cx, 0.1, (z0 + z1) / 2 - cz),
                )
        t.sheet("side", splash(r - 0.004), (0.662, 0.668), Paint((24, 34, 20), "matte"))
    sandbox(t)
    treads(t)


def sandbox(t: Train) -> None:
    """The box of sand between the splasher and the boiler's front barrel, green, lined all round, under a black lid."""
    front, top = SAND
    out, inner = SPLASH_Y, 0.688
    low = rise(front)
    (cx, cz), r = WHEEL_AT, SPLASH_R

    def face(d: float) -> Outline:
        """Its side within its edges, d in from them."""
        far = r + 0.004 + d
        a0 = math.asin((low + d - cz) / far)
        a1 = math.asin((top - 0.012 - d - cz) / far)
        curve = [
            (cx + far * math.cos(a), cz + far * math.sin(a))
            for a in (a0 + (a1 - a0) * k / 14 for k in range(15))
        ]
        return [*curve, (front - d, top - 0.012 - d), (front - d, low + d)]

    with t.both_sides():
        t.sheet("side", face(-0.02), (out - 0.01, out), GREEN, edge=BLACK)
        end = [(inner, low), (out, low), (out, top), (inner, top)]
        t.sheet("front", end, (front - 0.012, front), GREEN, edge=BLACK)
        t.sheet(
            "front",
            rect(inner + 0.004, out + 0.004, low, 1.745),
            (front, front + 0.022),
            GREEN,
            edge=BLACK,
            bevel=0.003,
        )
        lid = [
            (cx + (r - 0.01) * math.cos(a), cz + (r - 0.01) * math.sin(a))
            for a in (math.asin((top - cz) / r) + d for d in (0.0, 0.03))
        ]
        t.box(
            (lid[0][0] - 0.02, front + 0.014),
            (inner - 0.05, out + 0.012),
            (top, top + 0.022),
            BLACK,
            0.006,
        )
        with t.fine():
            t.sheet("side", face(0.0), (out, out + 0.0022), BLACK, [face(0.014)])
            t.sheet("side", face(0.014), (out, out + 0.003), WHITE, [face(0.0265)])
            for z0, z1, x in ((1.765, top - 0.006, front), (low + 0.004, 1.74, front + 0.022)):
                ring = panel((inner + 0.012, out - 0.004), (z0, z1), 0.004, 2)
                t.sheet("front", ring(0.0), (x, x + 0.0018), BLACK, [ring(0.014)])
                t.sheet("front", ring(0.014), (x, x + 0.0026), WHITE, [ring(0.026)])
        with only_afar(t, GREEN, 0.2):
            t.sheet("side", face(0.001), (out, out + 0.0004), WHITE, [face(0.062)])
            t.sheet(
                "front",
                rect(inner + 0.02, out - 0.01, 1.77, top - 0.012),
                (front, front + 0.0004),
                WHITE,
                [rect(inner + 0.082, out - 0.072, 1.832, top - 0.074)],
            )
        # A bright rod from the cab works the sand, with a fork and a short lever at its end.
        y, z = SAND_ROD
        with t.fine():
            t.box(
                (CAB[1] - 0.02, 0.36), (y - 0.007, y + 0.007), (z - 0.017, z + 0.017), RODS, 0.002
            )
            for d in (-0.016, 0.016):
                t.box(
                    (0.33, 0.432),
                    (y + d - 0.005, y + d + 0.005),
                    (z - 0.017, z + 0.017),
                    RODS.shaded(1.08),
                    0.002,
                )
            t.tube((0.415, y - 0.034, z), (0.415, y + 0.034, z), 0.011, BRIGHT, 10)
            t.bar([(0.415, y, z + 0.026), (0.415, y, top + 0.01)], 0.012, 0.03, RODS, (1, 0, 0))
            t.turned(
                (0.415, y, top + 0.02),
                (0.415, y, 9),
                [(0, 0.05), (0.012, 0.05), (0.016, 0.02), (0.03, 0.016)],
                SMOKY,
                14,
            )
            t.box(
                (0.10, 0.26),
                (y - 0.05, y + 0.05),
                (top + 0.022, top + 0.034),
                BRIGHT.shaded(0.8),
                0.003,
            )


def treads(t: Train) -> None:
    """The two small steps on the slopes of the wave to climb over it by, each on a bracket edged in white."""
    with t.both_sides():
        for a, b, z, way in ((-0.515, -0.335, 1.752, 1), (-1.832, -1.655, 1.600, -1)):
            t.box(
                (a, b),
                (SPLASH_Y + 0.002, PLATE - 0.012),
                (z - 0.006, z + 0.006),
                SMOKY,
                0.002,
                edge=WORN,
            )
            root, tip = (a, a + 0.085) if way > 0 else (b, b - 0.085)
            fall = z - 0.10
            gusset = [(root, z - 0.006), (tip, z - 0.006), (root + way * 0.045, fall + 0.03)]
            t.sheet("side", gusset, (PLATE - 0.024, PLATE - 0.018), GREEN, edge=BLACK)
            with t.fine():
                line = [Vector(p) for p in gusset]
                middle = sum(line, Vector((0, 0))) / 3
                rings = [[tuple(middle + (p - middle) * k) for p in line] for k in (0.98, 0.66)]
                t.sheet("side", rings[0], (PLATE - 0.018, PLATE - 0.0165), WHITE, [rings[1]])
                n = 5
                for k in range(1, n):
                    u = a + (b - a) * k / n
                    t.box(
                        (u - 0.004, u + 0.004),
                        (SPLASH_Y + 0.02, PLATE - 0.03),
                        (z + 0.006, z + 0.0085),
                        SMOKY.shaded(1.3),
                    )


# The boiler, the smokebox and what stands on them


BAND = Paint((92, 96, 84), "gloss")
"""What a black band between two white lines comes to from afar."""


def box_line(out: float = 0.0) -> Outline:
    """The firebox across, (y, z), from its foot on the left over the top to the right: as round as the boiler above, drawn in
    below its middle to pass between the wheels."""
    z, r = BOILER
    foot = [
        (0.565, 1.255),
        (0.565, 1.55),
        (0.565, 1.80),
        (0.572, 1.88),
        (0.592, 1.96),
        (0.622, 2.045),
        (0.6465, 2.13),
    ]
    line = [*foot, *arc(0.0, z, r, -7.0, 187.0, 48), *[(-y, h) for y, h in foot[::-1]]]
    return offset(line, -out) if out else line


def clad(t: Train, x: tuple[float, float], out: float, paint: Paint) -> None:
    """A sheet round the firebox from one place along it to another."""
    a, b = x
    for (y0, z0), (y1, z1) in pairwise(box_line(out)):
        ring = [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)]
        t.face(ring, paint, (0, z1 - z0, y0 - y1))


def hoop(t: Train, x: float, box: bool) -> None:
    """A black band round the boiler between two white lines."""
    z, r = BOILER
    lines = ((-0.035, -0.023, WHITE), (-0.023, 0.023, BLACK), (0.023, 0.035, WHITE))

    def ring(a: float, b: float, up: float, paint: Paint) -> None:
        if box:
            clad(t, (x + a, x + b), up, paint)
        else:
            t.turned((x, 0, z), (9, 0, z), [(a, r + up), (b, r + up)], paint, 64, caps=False)

    with only_afar(t, GREEN, 1.0):
        ring(-0.037, 0.037, 0.0008, BAND)
    with t.fine():
        for a, b, paint in lines:
            ring(a, b, 0.0046 if paint is BLACK else 0.0036, paint)
        if not box:
            for a in (-0.023, 0.023):
                t.turned(
                    (x, 0, z),
                    (9, 0, z),
                    [(a, r), (a, r + 0.0046)][:: 1 if a < 0 else -1],
                    BLACK,
                    64,
                    caps=False,
                )


def boiler(t: Train) -> None:
    """The boiler and the firebox under one round of apple green, without a dome, held by black bands lined in white."""
    z, r = BOILER
    t.turned(
        (FIREBOX[1], 0, z),
        (9, 0, z),
        [(0, r), (SMOKEBOX[0] - FIREBOX[1] + 0.01, r)],
        GREEN,
        80,
        caps=False,
    )
    clad(t, FIREBOX, 0.0, GREEN)
    throat = [(y, h) for y, h in box_line() if h < z + 0.01]
    t.sheet("front", throat, (FIREBOX[1] - 0.012, FIREBOX[1]), GREEN.shaded(0.8))
    hoop(t, -2.517, True)
    hoop(t, -1.613, True)
    for x in (-0.341, 0.829, 1.876):
        hoop(t, x, False)
    # A broad one where it goes into the cab, a white line along its foot and the angle it stands on.
    x = CAB[1]
    swell = [(0.0, 0.046), (0.009, 0.044), (0.018, 0.026), (0.030, 0.012), (0.046, 0.004)]
    for (a, h), (b, k) in pairwise(swell):
        for p, q in pairwise(list(zip(box_line(h), box_line(k), strict=True))):
            flat = [(x + a, *p[0]), (x + a, *q[0]), (x + b, *q[1]), (x + b, *p[1])]
            t.face(flat, BLACK, (0.6, p[0][0], p[0][1] - BOILER[0]))
    with t.fine():
        clad(t, (x + 0.046, x + 0.058), 0.0036, WHITE)
        t.sheet("front", [*box_line(0.056), *box_line(0.044)[::-1]], (x, x + 0.004), WHITE)
    with only_afar(t, GREEN, 0.6):
        clad(t, (x + 0.046, x + 0.11), 0.0008, WHITE)
    with t.both_sides():
        a, b = CAB[1] + 0.06, -2.24
        t.box((a, b), (0.56, 0.63), (rise(a) - 0.002, rise(a) + 0.012), BLACK, 0.002)
        t.box((a, b), (0.56, 0.573), (rise(a), rise(a) + 0.028), BLACK, 0.002)
        with t.fine():
            t.lining(
                "left", 0.565, [(a + 0.01, 1.300), (b - 0.02, 1.300)], 0.012, WHITE, lift=0.0024
            )
        with only_afar(t, GREEN, 0.2):
            t.lining("left", 0.565, [(a + 0.01, 1.32), (b - 0.02, 1.32)], 0.06, WHITE, lift=0.0006)
        for x in (-3.085, -2.350, -1.720):
            plug(t, x, 2.50)
        for x, h in ((-3.0, 1.72), (-2.8, 1.72), (-3.0, 1.5), (-2.8, 1.5)):
            with t.fine():
                t.turned(
                    (x, 0.565, h),
                    (x, 9, h),
                    [(0, 0.011), (0.004, 0.009), (0.006, 0)],
                    GREEN.shaded(0.92),
                    8,
                    caps=False,
                )
        oil_box(t)
        rods(t)
    rail(t)


def plug(t: Train, x: float, high: float) -> None:
    """A brass plug with a square end that the firebox is washed out by."""
    z, r = BOILER
    a = math.asin((high - z) / r)
    way = Vector((0, math.cos(a), math.sin(a)))
    at = Vector((x, 0, z)) + way * r
    t.turned(
        at, at + way, [(-0.01, 0.036), (0.006, 0.036), (0.01, 0.027), (0.018, 0.026)], OLD_BRASS, 18
    )
    t.turned(
        at + way * 0.018,
        at + way * 9,
        [(0, 0.0195), (0.028, 0.018), (0.031, 0.015)],
        OLD_BRASS.shaded(0.95),
        4,
    )


def oil_box(t: Train) -> None:
    """The brass casing on the boiler's shoulder over each splasher, narrower at its foot, on a flange held by nuts."""
    z, r = BOILER
    a = math.radians(24.0)
    way = Vector((0, math.cos(a), math.sin(a)))
    up = Vector((0, -math.sin(a), math.cos(a)))
    base = Vector((-0.67, 0, z)) + way * r

    def put(u: float, v: float, w: float) -> Vector:
        return base + Vector((u, 0, 0)) + up * v + way * w

    rings = [(0.105, 0.075, -0.012), (0.105, 0.075, 0.010)]
    for wide, tall, w in rings[1:]:
        ring = [put(u * wide, v * tall, w) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        t.face(ring, OLD_BRASS, way)
        for p, q in pairwise([*ring, ring[0]]):
            t.face([p, q, q - way * 0.03, p - way * 0.03], OLD_BRASS, (p + q) / 2 - put(0, 0, w))
    shape = [
        (0.066, 0.036, 0.010),
        (0.074, 0.044, 0.072),
        (0.090, 0.058, 0.078),
        (0.090, 0.058, 0.090),
    ]
    loops = [
        [put(u * a_, v * b_, w) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for a_, b_, w in shape
    ]
    for low, high in pairwise(loops):
        for k in range(4):
            j = (k + 1) % 4
            out = (low[k] + low[j]) / 2 - put(0, 0, 0.05)
            t.face([low[k], low[j], high[j], high[k]], BRASS, out - way * out.dot(way))
    t.face(loops[-1], BRASS, way)
    with t.fine():
        for u in (-0.09, -0.045, 0.0, 0.045, 0.09):
            for v in (-0.06, 0.06):
                nut(t, put(u, v, 0.010), way, OLD_BRASS.shaded(0.85), 0.011)
        at = put(0.0, 0.0, 0.09)
        t.turned(
            at,
            at + way,
            [(0, 0.024), (0.008, 0.024), (0.012, 0.014), (0.03, 0.013), (0.032, 0)],
            BRASS,
            12,
        )


def rods(t: Train) -> None:
    """The bright bar along the firebox that works the sand; its other end shows over the sandbox."""
    y, high = SAND_ROD
    with t.fine():
        for x in (-3.2, -2.2):
            t.tube((x, 0.64, high), (x, y, high), 0.012, RODS, 8)
        t.turned(
            (CAB[1], y, high),
            (9, y, high),
            [(0, 0.034), (0.008, 0.034), (0.012, 0.026), (0.03, 0.024)],
            RODS,
            12,
        )
    with only_afar(t, GREEN, 0.3):
        z, r = BOILER
        ring = [math.asin((h - z) / r) for h in (2.33, 2.41)]
        for a, b in ((CAB[1] + 0.07, -2.555), (-2.48, -2.02)):
            t.face(
                [
                    (x, (r + 0.001) * math.cos(q), z + (r + 0.001) * math.sin(q))
                    for x, q in ((a, ring[0]), (b, ring[0]), (b, ring[1]), (a, ring[1]))
                ],
                RODS,
                (0, 1, 0),
            )


def rail(t: Train) -> None:
    """The bright handrail from the cab along both sides, bowed up over the smokebox's door in front, on turned knobs, with a
    brass union on each side of the smokebox that lets steam through it to the blast."""
    z, r = BOILER
    y, high, thick = 0.731, 2.617, 0.0175
    x0, x1 = SMOKEBOX[1] - 0.03, 3.005
    half = [
        (x0, y, high),
        (x0 + 0.09, y, high),
        (x1 - 0.025, y - 0.012, high + 0.002),
        (x1, y - 0.06, high + 0.012),
    ]
    half += [
        (x1, 0.60, 2.668),
        (x1, 0.48, 2.712),
        (x1, 0.351, 2.774),
        (x1, 0.215, 2.842),
        (x1, 0.10, 2.879),
    ]
    front = [*half, (x1, 0, 2.889), *[(x, -v, h) for x, v, h in half[::-1]]]
    t.pipe(curved([Vector(p) for p in front], 2), thick, BRIGHT, 11, 0)
    for s in (-1, 1):
        with side(t, s):
            with t.fine():
                t.tube((CAB[1] + 0.012, y, high), (x0, y, high), thick, BRIGHT, 14)
                for x in (-1.900, -0.420, 0.980):
                    knob(t, x, y, high)
                t.turned(
                    (CAB[1], y, high),
                    (9, y, high),
                    [(0, 0.042), (0.012, 0.042), (0.016, 0.028), (0.05, 0.026)],
                    BRIGHT,
                    16,
                )
                t.bolts(
                    around((CAB[1] + 0.012, y, high), (1, 0, 0), 0.035, 3, 0.4),
                    (1, 0, 0),
                    BRIGHT,
                    0.007,
                )
            # The brass union, with a cock down into the smokebox's side.
            x = 2.359
            t.turned(
                (x, y, high),
                (9, y, high),
                [
                    (-0.055, 0.027),
                    (-0.05, 0.03),
                    (-0.03, 0.03),
                    (-0.028, 0.025),
                    (0.028, 0.025),
                    (0.03, 0.03),
                    (0.05, 0.03),
                    (0.055, 0.027),
                ],
                BRASS,
                6,
            )
            way = Vector((0, -0.55, -0.84)).normalized()
            at = Vector((x, y, high))
            t.turned(
                at,
                at + way,
                [
                    (0.0, 0.017),
                    (0.045, 0.017),
                    (0.05, 0.03),
                    (0.085, 0.03),
                    (0.09, 0.022),
                    (0.16, 0.022),
                ],
                BRASS,
                10,
            )
            with t.fine():
                t.tube(at + way * 0.068, at + way * 0.068 + Vector((0.06, 0, 0)), 0.01, BRASS, 8)
            knob(t, 0.351, 0, 0, True)
            # From afar a pale stripe stands for it, where it is seen against the boiler and the smokebox.
            with only_afar(t, GREEN, 0.42):
                q0, q1 = math.radians(15.8), math.radians(22.4)
                for a, b in pairwise([CAB[1] + 0.05, -1.5, 0.2, SMOKEBOX[0] - 0.02]):
                    t.face(
                        [
                            (p, (r + 0.0014) * math.cos(q), z + (r + 0.0014) * math.sin(q))
                            for p, q in ((a, q0), (b, q0), (b, q1), (a, q1))
                        ],
                        BRIGHT,
                        (0, 0.9, 0.4),
                    )
            with only_afar(t, SMOKY, 0.42):
                t.face(
                    [
                        (SMOKEBOX[0], 0.6905, 2.520),
                        (x0, 0.6905, 2.520),
                        (x0, 0.6555, 2.600),
                        (SMOKEBOX[0], 0.6555, 2.600),
                    ],
                    BRIGHT,
                    (0, 0.9, 0.4),
                )


def knob(t: Train, x: float, y: float, high: float, front: bool = False) -> None:
    """A turned pillar that carries the handrail, off the boiler's side or off the smokebox's front."""
    z, r = BOILER
    if front:
        end = Vector((3.005, x, 2.774))
        at = Vector((SMOKEBOX[1], x, 2.774))
        along = Vector((0, -0.42, 0.24)).normalized()
    else:
        end = Vector((x, y, high))
        a = math.atan2(high - z, y) - 0.12
        at = Vector((x, r * math.cos(a), z + r * math.sin(a)))
        along = Vector((1, 0, 0))
    far = (end - at).length
    stem = [(0, 0.03), (0.008, 0.03), (0.014, 0.017), (far - 0.03, 0.011), (far - 0.01, 0.016)]
    t.turned(at, end, stem, BRIGHT, 12, caps=False)
    t.turned(
        end,
        end + along,
        [(-0.034, 0.018), (-0.02, 0.029), (0.0, 0.0325), (0.02, 0.029), (0.034, 0.018)],
        BRIGHT,
        11,
        caps=False,
    )


def smoke_line(out: float = 0.0) -> Outline:
    """The smokebox across, (y, z), from the left cylinder over the top to the right one: its sides draw in below the middle
    and then sweep out over the cylinders."""
    half = [
        (1.128, 1.516),
        (1.080, 1.553),
        (0.985, 1.617),
        (0.900, 1.695),
        (0.835, 1.795),
        (0.797, 1.915),
        (0.770, 2.075),
    ]
    half += [
        (0.745, 2.235),
        (0.720, 2.395),
        (0.685, 2.535),
        (0.625, 2.660),
        (0.540, 2.778),
        (0.430, 2.879),
        (0.300, 2.955),
    ]
    half += [(0.150, 3.004)]
    line = smooth([*half, (0.0, 3.020), *[(-y, h) for y, h in half[::-1]]], 3)
    return offset(line, -out) if out else line


def smokebox(t: Train) -> None:
    """The black smokebox, swept down over the cylinders on both sides, with its flat front plate and the round door in it."""
    back, front = SMOKEBOX
    line = smoke_line()
    cuts = [back, back + 0.03, *[back + (front - back) * k / 4 for k in range(1, 4)], front]
    for a, b in pairwise(cuts):
        for (y0, z0), (y1, z1) in pairwise(line):
            t.face(
                [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], SMOKY, (0, z1 - z0, y0 - y1)
            )
    plate = [*smoke_line(-0.006), (-1.08, 1.40), (1.08, 1.40)]
    t.sheet("front", plate, (back - 0.004, back + 0.012), SMOKY.shaded(0.92))
    t.sheet(
        "front",
        [*smoke_line(-0.004), (-1.08, 1.388), (1.08, 1.388)],
        (front - 0.02, front + 0.006),
        SMOKY,
        bevel=0.003,
    )
    with t.fine():
        edge = [Vector((front + 0.0005, y, h)) for y, h in smoke_line(0.0005)]
        t.pipe(edge[::2], 0.0052, SMOKY.shaded(1.9), 5, 0)
        # Plugs along the plate's edge and on its sides.
        for s in (-1, 1):
            for y, h in ((0.698, 2.27), (0.725, 2.05), (0.80, 1.72)):
                t.turned(
                    (front + 0.006, s * y, h),
                    (9, s * y, h),
                    [(0, 0.014), (0.004, 0.013), (0.006, 0)],
                    SMOKY.shaded(1.35),
                    10,
                )
            for x, h, y in ((2.02, 1.98, 0.785), (2.72, 1.98, 0.785), (2.36, 2.11, 0.765)):
                t.turned(
                    (x, s * (y - 0.006), h),
                    (x, s * 9, h),
                    [(0, 0.013), (0.008, 0.012), (0.01, 0)],
                    SMOKY.shaded(1.35),
                    10,
                )
    with t.both_sides():
        # The hooded slot over the cylinder that its valve chest is oiled through.
        def lift(y: float) -> float:
            return next(
                z0 + (z1 - z0) * (y - y0) / (y1 - y0)
                for (y0, z0), (y1, z1) in pairwise(line[::-1])
                if y0 <= y <= y1 and y > 0.8
            )

        y0, y1 = 1.005, 1.085
        a, b = 2.249, 2.551
        pit = [
            (a, y0, lift(y0) + 0.0015),
            (b, y0, lift(y0) + 0.0015),
            (b, y1, lift(y1) + 0.0015),
            (a, y1, lift(y1) + 0.0015),
        ]
        t.face(pit, SOOT, (0, 0.5, 1))
        p, q, r, s = a - 0.012, y0 - 0.012, b + 0.012, y0 + 0.049
        t.face(
            [
                (p, q, lift(q) + 0.018),
                (r, q, lift(q) + 0.018),
                (r, s, lift(s) + 0.012),
                (p, s, lift(s) + 0.012),
            ],
            SMOKY.shaded(0.92),
            (0, 0.4, 1),
        )
        t.face(
            [(p, q, lift(q)), (r, q, lift(q)), (r, q, lift(q) + 0.018), (p, q, lift(q) + 0.018)],
            SMOKY,
            (0, -1, 0),
        )
        for x in (a - 0.012, b):
            gusset = [
                (x, y0 - 0.012, lift(y0 - 0.012)),
                (x, y1, lift(y1)),
                (x, y1, lift(y1) + 0.006),
                (x, y0 - 0.012, lift(y0 - 0.012) + 0.018),
            ]
            t.face(gusset, SMOKY.shaded(1.1), (1, 0, 0))
            t.face(gusset, SMOKY.shaded(1.1), (-1, 0, 0))
        # Behind it a black casting ties the plate to the frame, as in front.
        lump = [
            (back - 0.09, 1.535),
            (back, 1.535),
            (back, 1.73),
            (back - 0.035, 1.73),
            (back - 0.07, 1.70),
            (back - 0.09, 1.65),
        ]
        t.sheet("side", lump, (FRAME, FRAME + 0.05), SMOKY, bevel=0.01)
        with t.fine():
            t.bolts(
                [(back - 0.045, FRAME + 0.05, h) for h in (1.58, 1.67)],
                (0, 1, 0),
                SMOKY.shaded(1.3),
                0.018,
            )
    door(t)
    # The lamp's iron on top, before the chimney.
    t.box((front - 0.075, front + 0.06), (-0.045, 0.045), (3.012, 3.026), SMOKY, 0.004)
    t.box((front - 0.052, front - 0.036), (-0.024, 0.024), (3.02, 3.20), SMOKY, 0.003)
    with t.fine():
        for y in (-0.028, 0.028):
            nut(t, (front + 0.02, y, 3.026), (0, 0, 1), SMOKY.shaded(1.3), 0.012)


def door(t: Train) -> None:
    """The round dished door in its raised rim, on two bright straps from the hinge on her left, shut by a dart with two
    handles."""
    x, z = SMOKEBOX[1] + 0.006, 2.240
    ring = [(0.0, 0.512), (0.012, 0.509), (0.017, 0.498), (0.017, 0.482), (0.009, 0.476)]
    t.turned((x, 0, z), (9, 0, z), [*ring, (0.009, 0.42)], SMOKY.shaded(1.06), 56, caps=False)
    dish = [
        (0.009, 0.425),
        (0.022, 0.418),
        (0.036, 0.405),
        (0.062, 0.36),
        (0.083, 0.29),
        (0.096, 0.21),
        (0.104, 0.12),
        (0.107, 0.05),
        (0.107, 0),
    ]
    t.turned((x, 0, z), (9, 0, z), dish, SMOKY, 48)
    bright = WORN.shaded(1.12)
    y0, y1, h0 = -0.37, 0.585, x + 0.075
    for h in (2.420, 2.061):
        run = [
            (y1, h0),
            (0.40, h0),
            (0.30, x + 0.098),
            (0.12, x + 0.113),
            (-0.10, x + 0.113),
            (-0.26, x + 0.101),
            (y0 + 0.03, x + 0.083),
        ]
        # It lies on the dish: a flat strap, narrower and rounded at its end.
        wide = [0.036, 0.036, 0.0355, 0.034, 0.032, 0.030, 0.028]
        for ((u0, p0), w0), ((u1, p1), w1) in pairwise(zip(run, wide, strict=True)):
            t.face(
                [(p0, u0, h - w0), (p1, u1, h - w1), (p1, u1, h + w1), (p0, u0, h + w0)],
                bright,
                (1, 0, 0),
            )
            for s in (-1, 1):
                t.face(
                    [
                        (p0, u0, h + s * w0),
                        (p1, u1, h + s * w1),
                        (p1 - 0.014, u1, h + s * w1),
                        (p0 - 0.014, u0, h + s * w0),
                    ],
                    bright,
                    (0, 0, s),
                )
        end = [
            (run[-1][1], run[-1][0] - 0.028 * math.sin(q), h + 0.028 * math.cos(q))
            for q in (math.pi * k / 8 for k in range(9))
        ]
        t.face(end, bright, (1, 0, 0))
        for p, q in pairwise(end):
            t.face(
                [p, q, (q[0] - 0.014, q[1], q[2]), (p[0] - 0.014, p[1], p[2])],
                bright,
                (0, (p[1] + q[1]) / 2 - run[-1][0], (p[2] + q[2]) / 2 - h),
            )
        with t.fine():
            t.bolts(
                [(x + 0.114, u, h) for u in (0.04, -0.09)], (1, 0, 0), bright.shaded(0.9), 0.012
            )
        # The hinge's eye and the bracket that holds its pin.
        eye = (h0 - 0.012, y1 + 0.004)
        t.turned(
            (*eye, h - 0.05),
            (*eye, h + 9),
            [(0, 0.023), (0.004, 0.026), (0.096, 0.026), (0.1, 0.023)],
            bright,
            16,
        )
        far = h + (0.075 if h > z else -0.075)
        t.turned(
            (*eye, far - 0.026),
            (*eye, 9),
            [(0, 0.021), (0.004, 0.024), (0.048, 0.024), (0.052, 0.021)],
            bright.shaded(0.94),
            16,
        )
        t.box(
            (x - 0.004, h0 - 0.02),
            (y1 - 0.016, y1 + 0.024),
            (far - 0.022, far + 0.022),
            SMOKY,
            0.003,
        )
    t.tube((h0 - 0.012, y1 + 0.004, 2.0), (h0 - 0.012, y1 + 0.004, 2.48), 0.0125, bright, 12)
    # The dart: a round plate, its nut and the two handles.
    out = x + 0.107
    t.turned(
        (out, 0, z + 0.012),
        (9, 0, z + 0.012),
        [(0, 0.096), (0.008, 0.096), (0.013, 0.09), (0.013, 0.05), (0.02, 0.044), (0.03, 0.042)],
        bright,
        32,
    )
    t.turned(
        (out + 0.03, 0, z + 0.012),
        (9, 0, z + 0.012),
        [(0, 0.024), (0.07, 0.022), (0.076, 0.016)],
        bright,
        16,
    )
    for a, w in ((-91.0, 0.018), (47.0, 0.052)):
        way = Vector((0.0, math.cos(math.radians(a)), math.sin(math.radians(a))))
        at = Vector((out + 0.03 + w, 0, z + 0.012))
        t.turned(
            at,
            at + way,
            [
                (-0.03, 0.021),
                (-0.022, 0.026),
                (0.022, 0.026),
                (0.03, 0.0125),
                (0.2, 0.0145),
                (0.238, 0.0165),
                (0.244, 0.011),
            ],
            bright,
            12,
        )
    # The stop on the other side that a man swings the door open by.
    t.turned(
        (x + 0.014, -0.452, z + 0.01),
        (9, -0.452, z + 0.01),
        [(0, 0.022), (0.006, 0.02), (0.012, 0.011), (0.052, 0.01)],
        SMOKY,
        12,
    )
    t.ball((x + 0.077, -0.452, z + 0.01), 0.024, bright, 14)


def chimney(t: Train) -> None:
    """The tall black chimney, a casting that flares wide at its foot and turns out into a lip."""
    top = 3.020
    foot = [
        (0.0, 0.350),
        (0.012, 0.336),
        (0.03, 0.302),
        (0.052, 0.272),
        (0.082, 0.245),
        (0.135, 0.208),
        (0.235, 0.188),
    ]
    t.seated(CHIMNEY, (top - 0.735, 0.735), foot, SMOKY, 0.10, 46, caps=False)
    stack = [
        (top + 0.235, 0.188),
        (3.555, 0.195),
        (3.865, 0.205),
        (3.905, 0.219),
        (3.940, 0.250),
        (3.965, 0.277),
    ]
    stack += [
        (3.985, 0.2855),
        (4.000, 0.283),
        (4.015, 0.268),
        (4.032, 0.243),
        (4.050, 0.235),
        (4.070, 0.231),
    ]
    stack += [(4.074, 0.222), (4.070, 0.178), (3.90, 0.170)]
    t.turned((CHIMNEY, 0, 0), (CHIMNEY, 0, 1), stack, SMOKY, 46, caps=False)
    t.turned((CHIMNEY, 0, 3.92), (CHIMNEY, 0, 9), [(0, 0.172), (0.001, 0.172)], SOOT, 32)
    with t.fine():
        for u, v in ((-0.265, 0.155), (0.265, 0.155), (0.0, 0.31)):
            for s in (-1, 1):
                y = s * v
                at = Vector((CHIMNEY + u, y, top - 0.735 + math.sqrt(0.742**2 - y * y)))
                t.turned(
                    at,
                    at + Vector((0, y, 0.735)),
                    [(0, 0.016), (0.006, 0.014), (0.009, 0)],
                    SMOKY.shaded(1.35),
                    10,
                )


def trumpet(t: Train) -> None:
    """The brass trumpet over the safety valve, which stands for the dome she has not, and behind it the brass cock of the
    whistle with its lever."""
    x, (z, r) = -2.826, BOILER
    shine = BRASS.as_("polish")
    flare = [
        (0.0, 0.384),
        (0.0035, 0.383),
        (0.010, 0.360),
        (0.022, 0.336),
        (0.042, 0.312),
        (0.075, 0.284),
        (0.115, 0.258),
    ]
    flare += [(0.160, 0.231), (0.215, 0.200)]
    t.seated(x, BOILER, [*flare, (0.315, 0.166)], shine, 0.085, 48, caps=False)
    top = [
        (3.275, 0.166),
        (3.345, 0.148),
        (3.410, 0.134),
        (3.470, 0.1245),
        (3.515, 0.120),
        (3.540, 0.123),
        (3.560, 0.134),
    ]
    top += [
        (3.577, 0.156),
        (3.592, 0.184),
        (3.607, 0.2005),
        (3.621, 0.199),
        (3.633, 0.184),
        (3.645, 0.158),
        (3.655, 0.146),
    ]
    top += [(3.672, 0.140), (3.675, 0.132), (3.672, 0.104), (3.58, 0.098)]
    t.turned((x, 0, 0), (x, 0, 1), top, shine, 44, caps=False)
    t.turned((x, 0, 3.60), (x, 0, 9), [(0, 0.099), (0.001, 0.099)], OLD_BRASS.shaded(0.4), 28)
    with t.fine():
        t.turned(
            (x, 0, 3.60),
            (x, 0, 9),
            [(0, 0.034), (0.035, 0.034), (0.04, 0.016), (0.066, 0.014), (0.066, 0)],
            OLD_BRASS,
            14,
        )
    # The whistle: a square-topped cock, and on it the bell.
    at, base, y = -3.214, z + r, -0.02
    post = [
        (base - 0.01, 0.030),
        (base + 0.008, 0.030),
        (base + 0.012, 0.019),
        (base + 0.034, 0.018),
        (base + 0.040, 0.027),
    ]
    post += [(base + 0.074, 0.027), (base + 0.080, 0.017), (base + 0.100, 0.016)]
    t.turned((at, y, 0), (at, y, 1), post, OLD_BRASS, 14, caps=False)
    t.box(
        (at - 0.021, at + 0.021), (y - 0.021, y + 0.021), (base + 0.098, base + 0.134), BRASS, 0.004
    )
    bell = [
        (base + 0.134, 0.013),
        (base + 0.146, 0.013),
        (base + 0.150, 0.029),
        (base + 0.156, 0.030),
        (base + 0.158, 0.012),
    ]
    bell += [
        (base + 0.168, 0.012),
        (base + 0.169, 0.030),
        (base + 0.236, 0.030),
        (base + 0.248, 0.024),
        (base + 0.254, 0.009),
        (base + 0.266, 0.009),
        (base + 0.270, 0.0),
    ]
    t.turned((at, y, 0), (at, y, 1), bell, BRASS, 18, caps=False)
    with t.fine():
        pivot = Vector((at - 0.012, y - 0.05, base + 0.055))
        t.tube((at - 0.012, y, base + 0.055), pivot, 0.014, OLD_BRASS, 10)
        t.bar(
            [
                pivot,
                pivot + Vector((-0.012, -0.012, 0.05)),
                pivot + Vector((-0.030, -0.030, 0.105)),
            ],
            0.008,
            0.017,
            BRIGHT,
            (0, 1, 0),
        )
        t.ball(pivot + Vector((-0.031, -0.031, 0.109)), 0.011, BRIGHT, 10)


# The cab


CAB_X = (-4.145, -3.262)
"""Where the bent sheet of the cab begins and ends along her."""
LOW = (-4.365, 2.255)
"""How far back and how high the low part of its sides reaches."""
KNEE = 0.125
SHOULDER = 2.745
"""Where its sides begin to bend over into the roof."""
FOOT_Z = 1.255
WALL = 0.011
NIGHT = Paint((26, 27, 28))
"""The cab's ceiling, black with smoke."""
DUSK = Paint((36, 66, 36))
"""The dark green inside its front."""
BACK = -3.345
"""The back of the boiler, a little way into the cab."""
FLOOR = 1.300


def _bend() -> Outline:
    half = [
        (0.959, 2.745),
        (0.954, 2.825),
        (0.940, 2.905),
        (0.922, 2.985),
        (0.895, 3.060),
        (0.853, 3.130),
        (0.800, 3.185),
    ]
    half += [(0.735, 3.231), (0.665, 3.263), (0.570, 3.288), (0.470, 3.305), (0.250, 3.327)]
    return [*half, (0.0, 3.337), *[(-y, z) for y, z in half[::-1]]]


BEND = _bend()


def hull(d: float) -> Outline:
    """The cab across, d in from its skin: up the left side, over the roof and down the right."""
    return offset([(CAB_Y, FOOT_Z), (CAB_Y, 2.0), *BEND, (-CAB_Y, 2.0), (-CAB_Y, FOOT_Z)], d)


def side_path(back: float, front: float, foot: float) -> Outline:
    """The edge of the cab's side, so far in from its back, its front and its foot: from the roof behind down round the knee
    to the low part, along the foot and up in front."""
    (x0, x1), (xl, zl) = CAB_X, LOW
    knee = [
        (x0 - KNEE + (KNEE + back) * math.cos(a), zl + KNEE + (KNEE + back) * math.sin(a))
        for a in (math.radians(-9 * k) for k in range(11))
    ]
    line = [(x0 + back, SHOULDER), *knee, (xl + back, zl - back)]
    return [*line, (xl + back, FOOT_Z + foot), (x1 - front, FOOT_Z + foot), (x1 - front, SHOULDER)]


def strip(outer: Outline, inner: Outline) -> Outline:
    return [*outer, *inner[::-1]]


def over(t: Train, x: tuple[float, float], up: float, paint: Paint, inside: bool = False) -> None:
    """A band over the roof from one place along the cab to another."""
    a, b = x
    line = hull(-up)[2:-2]
    for (y0, z0), (y1, z1) in pairwise(line):
        ring = [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)]
        way = (0, z1 - z0, y0 - y1)
        t.face(ring, paint, tuple(-c for c in way) if inside else way)


def cab(t: Train) -> None:
    """The cab, one sheet bent over from side to side, low behind, with black edges inside white lines, and a front with two
    round windows."""
    x0, x1 = CAB_X
    edge, wide = 0.060, 0.012
    front = 0.046
    over(t, CAB_X, 0.0, GREEN)
    over(t, CAB_X, -WALL, NIGHT, inside=True)
    over(t, (x0, x0 + edge), 0.0015, BLACK)
    over(t, (x1 - front, x1), 0.0015, BLACK)
    with t.fine():
        over(t, (x0 + edge, x0 + edge + wide), 0.0032, WHITE)
        over(t, (x1 - front - wide, x1 - front), 0.0032, WHITE)
    with only_afar(t, GREEN, 0.2):
        over(t, (x0 + edge, x0 + edge + 0.06), 0.0004, WHITE)
        over(t, (x1 - front - 0.06, x1 - front), 0.0004, WHITE)
    with t.both_sides():
        out = CAB_Y
        whole = side_path(0.0, 0.0, 0.0)
        t.sheet("side", whole, (out - 0.004, out), GREEN, edge=BLACK)
        t.sheet("side", whole, (out - WALL, out - 0.004), NIGHT)
        dark = strip(whole, side_path(edge, front, 0.026))
        t.sheet("side", dark, (out, out + 0.0015), BLACK)
        with t.fine():
            line = strip(
                side_path(edge, front, 0.026), side_path(edge + wide, front + wide, 0.026 + wide)
            )
            t.sheet("side", line, (out, out + 0.0032), WHITE)
        with only_afar(t, GREEN, 0.2):
            line = strip(
                side_path(edge, front, 0.026), side_path(edge + 0.06, front + 0.06, 0.026 + 0.05)
            )
            t.sheet("side", line, (out, out + 0.0004), WHITE)
    # A half round bead stiffens the edge round the open back.
    for s in (-1, 1):
        lead = [(x, s * (CAB_Y - 0.004), z) for x, z in side_path(0.0, 0.0, 0.0)[:-3]]
        lead = [*lead, (LOW[0], s * (CAB_Y - 0.004), FOOT_Z + 0.004)]
        t.pipe([Vector(p) for p in lead], 0.0105, BLACK.shaded(1.25), 8, 0)
    t.pipe([Vector((x0, y, z)) for y, z in hull(0.004)[2:-2]], 0.0105, BLACK.shaded(1.25), 8, 0)
    t.pipe([Vector((x1 - 0.003, y, z)) for y, z in hull(0.003)[:]], 0.0075, BLACK.shaded(1.2), 6, 0)
    cab_front(t)
    with t.both_sides():
        # The bright pillar rail behind the number.
        x, y = -4.243, CAB_Y + 0.052
        t.tube((x, y, 1.40), (x, y, 2.12), 0.0135, BRIGHT, 14)
        for z in (1.40, 2.12):
            t.ball((x, y, z), 0.027, BRIGHT, 14)
            t.turned(
                (x, CAB_Y, z),
                (x, 9, z),
                [(0, 0.024), (0.006, 0.024), (0.01, 0.013), (0.04, 0.0115)],
                BRIGHT,
                12,
                caps=False,
            )
        with t.fine():
            spots = [(x, CAB_Y, 2.78) for x in (-3.95, -3.72, -3.49)]
            heads(t, spots, (0, 1, 0), GREEN.shaded(0.9), 0.009)
    with t.fine():
        for x in (-3.53, -3.43, -3.33):
            for y in (-0.30, -0.12, 0.12, 0.30):
                heads(t, [(x, y, 3.337 - 0.11 * y * y)], (0, 0, 1), GREEN.shaded(0.85), 0.010)
    number(t)


def front_ring(out: float, boiler: float, foot: float) -> Outline:
    """The cab's front, so far in from its edge, from the boiler and from its foot."""
    line = hull(out)
    line[0], line[-1] = (line[0][0], FOOT_Z + foot), (line[-1][0], FOOT_Z + foot)
    hug = box_line(boiler)
    hug[0], hug[-1] = (hug[0][0], FOOT_Z + foot), (hug[-1][0], FOOT_Z + foot)
    return [*line, *hug[::-1]]


WINDOW = (0.542, 2.946, 0.188)


def cab_front(t: Train) -> None:
    """The cab's front with its two round windows in black rings, dark green inside, and the small hoods over the trailing
    wheels at its foot."""
    x = CAB_X[1] - 0.004
    y, z, r = WINDOW
    panes = [shifted(circle(0, 0, r, 40), s * y, z) for s in (-1, 1)]
    ring = front_ring(0.004, 0.001, 0.0)
    t.sheet("front", ring, (x - 0.005, x), GREEN, panes)
    t.sheet("front", front_ring(0.006, 0.001, 0.0), (x - 0.010, x - 0.005), DUSK, panes)
    line = hull(0.005)
    t.sheet("front", strip(line, hull(0.036)), (x, x + 0.0015), BLACK)
    with t.fine():
        t.sheet(
            "front",
            front_ring(0.036, 0.006, 0.026),
            (x, x + 0.0032),
            WHITE,
            [front_ring(0.047, 0.017, 0.037)],
        )
        t.sheet(
            "front",
            front_ring(0.05, 0.03, 0.05),
            (x - 0.0118, x - 0.010),
            WHITE,
            [front_ring(0.061, 0.041, 0.061)],
        )
    with only_afar(t, GREEN, 0.2):
        t.sheet("front", strip(hull(0.036), hull(0.096)), (x, x + 0.0004), WHITE)
    for s in (-1, 1):
        at, way = (x, s * y, z), (9, s * y, z)
        t.turned(
            at,
            way,
            [
                (0.0, r + 0.019),
                (0.010, r + 0.017),
                (0.014, r + 0.011),
                (0.014, r + 0.004),
                (0.006, r - 0.002),
                (-0.006, r - 0.002),
            ],
            BLACK,
            34,
            caps=False,
        )
        t.sheet("front", panes[0 if s < 0 else 1], (x - 0.005, x - 0.002), PANE)
        t.turned(
            (x - 0.010, s * y, z),
            (-9, s * y, z),
            [(0.0, r + 0.016), (0.012, r + 0.012), (0.012, r + 0.001), (0.004, r - 0.002)],
            BRASS,
            32,
            caps=False,
        )
        with t.fine():
            t.turned(at, way, [(0.0030, r + 0.033), (0.0032, r + 0.020)], WHITE, 48, caps=False)
        with only_afar(t, GREEN, 0.25):
            t.turned(at, way, [(0.0004, r + 0.055), (0.0006, r + 0.017)], WHITE, 40, caps=False)
    with t.both_sides():
        spots = [(x, 0.862, h) for h in (2.80, 2.89, 2.98, 3.04)] + [
            (x, 0.80, h) for h in (2.24, 2.15)
        ]
        spots += [(x, 0.765, 2.03), (x, 0.735, 1.92), (x, 0.70, 1.55), (x, 0.70, 1.75)]
        heads(t, spots, (1, 0, 0), GREEN.shaded(0.88), 0.0105)
        # The hood over the front of the trailing wheel, where it comes through the plate.
        curve = [
            (x + 0.122 * math.sin(a), 1.262 + 0.14 * math.cos(a))
            for a in (math.pi / 2 * k / 8 for k in range(9))
        ]
        for (a, h), (b, k) in pairwise(curve):
            t.face([(a, 0.575, h), (b, 0.575, k), (b, 0.885, k), (a, 0.885, h)], GREEN, (0.3, 0, 1))
        cheek = [(x, 1.262), *curve[::-1]]
        t.sheet("side", cheek, (0.879, 0.885), GREEN, edge=BLACK)
        with t.fine():
            ring = [
                (x + 0.012, 1.274),
                (x + 0.10, 1.274),
                (x + 0.092, 1.312),
                (x + 0.066, 1.352),
                (x + 0.012, 1.382),
            ]
            t.lining("left", 0.885, ring, 0.010, WHITE, True, 0.002)
        t.box((x, x + 0.012), (0.575, 0.885), (1.40, 1.44), GREEN, 0.003)
        with t.fine():
            t.bolts(
                [(x + 0.012, v, 1.42) for v in (0.63, 0.73, 0.83)],
                (1, 0, 0),
                GREEN.shaded(0.85),
                0.010,
            )


def block(
    t: Train,
    name: str,
    at: float,
    place: tuple[float, float],
    size: float,
    glyph: str,
    ground: Paint,
) -> None:
    """One letter as Doncaster painted them: gold edged in white, standing off a red side to the reader's right and a black
    foot. `size` is its height and `place` its lower left corner, as it is read."""
    left = name in ("left", "back")
    plane = "side" if name in ("left", "right") else "front"
    way = 1 if name in ("left", "front") else -1
    u0, z0 = place

    def onto(p: Sequence[float]) -> tuple[float, float]:
        return u0 + (-p[0] if left else p[0]) * size, z0 + p[1] * size

    def deep(a: float, b: float) -> tuple[float, float]:
        return tuple(sorted((at + way * a, at + way * b)))

    fall = Vector((0.185, -0.155))
    with t.faint(ground, 0.45, 0.001):
        for outline, holes in GLYPHS[glyph]:
            loops = [(outline, 1), *[(hole, -1) for hole in holes]]
            for loop, turn in loops:
                area = sum(p[0] * q[1] - q[0] * p[1] for p, q in pairwise([*loop, loop[0]]))
                ring = [Vector(p) for p in (loop if area * turn > 0 else loop[::-1])]
                for p, q in pairwise([*ring, ring[0]]):
                    along = q - p
                    out = Vector((along.y, -along.x)).normalized()
                    if out.dot(fall) <= 0.004:
                        continue
                    paint = SHADE if out.x > abs(out.y) * 0.9 else BLACK
                    face = [onto(p), onto(q), onto(q + fall), onto(p + fall)]
                    lift = 0.0008 if paint is BLACK else 0.0012
                    t.sheet(plane, face, deep(0, lift), paint)
            t.sheet(
                plane,
                [onto(p) for p in outline],
                deep(0.0005, 0.0022),
                GOLD,
                [[onto(p) for p in hole] for hole in holes],
            )
    with t.fine():
        for outline, holes in GLYPHS[glyph]:
            for loop in (outline, *holes):
                ring = [Vector((*onto(p), 0)) for p in loop]
                line = [
                    Vector((p.x, at + way * 0.0022, p.y))
                    if plane == "side"
                    else Vector((at + way * 0.0022, p.x, p.y))
                    for p in [*ring, ring[0]]
                ]
                t.bar(
                    line,
                    0.018 * size,
                    0.0008,
                    WHITE,
                    (0, way, 0) if plane == "side" else (way, 0, 0),
                )


def _round_glyphs() -> dict[str, list[tuple[Outline, list[Outline]]]]:
    """The letters of her name and her owner's, each a unit high, from its lower left corner."""
    n = [
        (0, 0),
        (0.24, 0),
        (0.24, 0.60),
        (0.64, 0),
        (0.88, 0),
        (0.88, 1),
        (0.64, 1),
        (0.64, 0.40),
        (0.24, 1),
        (0, 1),
    ]
    ring = shifted(circle(0, 0, 0.265, 26), 0.265, 0.735)
    eye = shifted(circle(0, 0, 0.118, 20), 0.265, 0.735)
    dot = [(0.145, 0.0), (0.385, 0.0), (0.385, 0.225), (0.145, 0.225)]
    one = [(0, 0), (0.245, 0), (0.245, 1), (0, 1)]
    c, r = (0.46, 0.5), 0.5
    big = [
        (c[0] + 0.94 * r * math.cos(a), c[1] + r * math.sin(a))
        for a in (math.radians(38 + (322 - 38) * k / 28) for k in range(29))
    ]
    small = [
        (c[0] + 0.94 * 0.27 * math.cos(a), c[1] + 0.27 * math.sin(a))
        for a in (math.radians(318 - (318 - 42) * k / 22) for k in range(23))
    ]
    g = [*big, (0.90, 0.52), (0.52, 0.52), (0.52, 0.34), (0.70, 0.34), *small]
    bow = [
        (0.46 + 0.29 * math.cos(a), 0.715 + 0.285 * math.sin(a))
        for a in (math.radians(90 - 180 * k / 12) for k in range(13))
    ]
    r_ = [
        (0, 0),
        (0.23, 0),
        (0.23, 0.42),
        (0.36, 0.42),
        (0.60, 0),
        (0.86, 0),
        (0.60, 0.455),
        *bow[::-1],
        (0, 1),
    ]
    hollow = [
        (0.44 + 0.105 * math.cos(a), 0.715 + 0.105 * math.sin(a))
        for a in (math.radians(90 - 180 * k / 8) for k in range(9))
    ]
    return {
        "N": [(n, [])],
        "o": [(ring, [eye]), (dot, [])],
        "1": [(one, [])],
        "G": [(g, [])],
        "R": [(r_, [[(0.23, 0.82), *hollow, (0.23, 0.61)]])],
    }


GLYPHS = _round_glyphs()


def number(t: Train) -> None:
    """Her number on both sides of the cab: No 1."""
    high, z = 0.193, 1.660
    for glyph, u in (("N", -3.985), ("o", -3.771), ("1", -3.590)):
        block(t, "right", -CAB_Y, (u, z), high, glyph, GREEN)
        block(t, "left", CAB_Y, (-7.47 - u, z), high, glyph, GREEN)


def backhead(t: Train) -> None:
    """What stands before her driver: the firebox's black back with its door and the fire behind it, the water glass in its
    square guard, the regulator with its long flat handle, the red ejector with its two levers and the clocks above them."""
    x = BACK
    line = [(y, max(h, FLOOR - 0.03)) for y, h in box_line(-0.004)]
    t.sheet("front", line, (x, x + 0.02), GEAR, bevel=0.006)
    clad(t, (x + 0.004, FIREBOX[0] + 0.004), 0.0, NIGHT)
    rim = [(y, h) for y, h in offset(box_line(0.0), 0.05) if h > FLOOR + 0.05]
    heads(t, strung([(x, *p) for p in rim], 0.08), (-1, 0, 0), GEAR.shaded(1.4), 0.0125)
    stays = [(y, h) for h in (1.50, 1.66, 1.90, 2.05) for y in (-0.44, -0.32, 0.32, 0.44)]
    heads(t, [(x, *p) for p in stays], (-1, 0, 0), GEAR.shaded(1.25), 0.010)
    mid = 1.745
    hole = [(0.19 * math.cos(a), mid + 0.15 * math.sin(a)) for a in turns(28)]
    t.sheet("front", hole, (x - 0.0015, x), FIRE)
    with t.fine():
        blaze = ((206, 80, 28), (230, 110, 36), (246, 146, 50), (255, 184, 80), (255, 216, 128))
        for k, colour in enumerate(blaze):
            size = 1.0 - 0.19 * k
            ring = [(size * v, mid - 0.012 * k + size * (h - mid)) for v, h in hole]
            t.face([(x - 0.0025 - 0.0012 * k, *p) for p in ring], Paint(colour), (-1, 0, 0))
        lip = [(x - 0.002, 1.12 * v, mid + 1.14 * (h - mid)) for v, h in hole]
        t.pipe(lip, 0.018, GEAR.shaded(1.5), 8, 0, closed=True)
    # Its door slides open on a bar.
    t.box((x - 0.045, x - 0.027), (0.17, 0.55), (mid - 0.17, mid + 0.17), DULL, 0.004)
    with t.fine():
        for h in (mid - 0.205, mid + 0.195):
            t.box((x - 0.05, x), (-0.5, 0.57), (h - 0.012, h + 0.012), GEAR.shaded(1.3), 0.003)
        t.bolts(
            [(x - 0.045, v, mid + h) for v in (0.22, 0.36, 0.5) for h in (-0.12, 0.12)],
            (-1, 0, 0),
            DULL.shaded(1.4),
            0.013,
        )
        t.pipe(
            [
                (x - 0.045, 0.21, mid + 0.06),
                (x - 0.10, 0.21, mid + 0.06),
                (x - 0.10, 0.21, mid - 0.06),
                (x - 0.045, 0.21, mid - 0.06),
            ],
            0.009,
            BRIGHT,
            8,
            0.02,
        )
        t.box((x - 0.14, x), (-0.24, 0.24), (2.0, 2.014), GEAR, 0.003)
        oil_can(t, (x - 0.075, -0.13, 2.014), 0.95, BRASS)
        oil_can(t, (x - 0.075, 0.10, 2.014), 0.85, COPPER, 40.0)
    glass(t, (x, 0.285, 2.18), 1, 0.30, -1.0, FLOOR)
    with t.fine():
        # The guard of thick glass round it.
        for v in (0.285 - 0.05, 0.285 + 0.05):
            t.box((x - 0.115, x - 0.05), (v - 0.004, v + 0.004), (2.24, 2.44), PANE)
        for h in (2.23, 2.442):
            t.box((x - 0.12, x - 0.045), (0.227, 0.343), (h - 0.006, h + 0.006), OLD_BRASS, 0.002)
    regulator(t)
    ejector(t)
    with t.fine():
        for v, h, wheel in ((-0.22, 2.22, 0.058), (0.10, 2.30, 0.045), (-0.02, 2.17, 0.045)):
            valve(t, (x, v, h), (-1, 0, 0), wheel, 1.0, OLD_BRASS, BRASS)
        for s in (-1, 1):
            # A red valve on each shoulder, its copper pipe down to the injector under the plate.
            at = Vector((x - 0.06, s * 0.46, 2.12))
            t.turned(
                at - Vector((0, 0, 0.07)),
                at + Vector((0, 0, 1)),
                [(0, 0.03), (0.02, 0.042), (0.09, 0.042), (0.11, 0.028), (0.15, 0.026)],
                RED,
                16,
            )
            t.tube(at + Vector((0.06, 0, 0)), at, 0.026, RED, 12)
            t.handwheel(at + Vector((0, 0, 0.12)), (0, 0, 1), 0.05, OLD_BRASS, 5)
            t.turned(
                at - Vector((0, 0, 0.07)),
                at - Vector((0, 0, 1)),
                [(0, 0.034), (0.035, 0.034)],
                BRASS,
                6,
            )
            line = [
                at - Vector((0, 0, 0.1)),
                at + Vector((-0.005, s * 0.03, -0.35)),
                at + Vector((0.0, s * 0.06, -0.55)),
                Vector((at.x, s * 0.53, FLOOR)),
            ]
            t.pipe(curved(line, 4), 0.0185, COPPER, 10, 0)
        steam = [
            (x - 0.05, 0.10, 2.38),
            (x - 0.06, 0.13, 2.5),
            (x - 0.05, 0.36, 2.60),
            (x - 0.045, 0.50, 2.52),
            (x - 0.05, 0.46, 2.27),
        ]
        t.pipe(curved([Vector(p) for p in steam], 4), 0.011, COPPER, 8, 0)
    wall = CAB_X[1] - 0.016
    dial(t, (wall, -0.075, 3.135), (-1, 0, 0), 0.098, BRASS, -40.0)
    dial(t, (wall, 0.165, 3.12), (-1, 0, 0), 0.062, BRASS, 35.0)
    with t.fine():
        for v, w in ((-0.075, 0.03), (0.165, 0.06)):
            tail = [
                (wall - 0.03, v, 3.135 - 0.1),
                (wall - 0.04, v + 0.02, 3.0),
                (wall - 0.035, w, 2.965),
                (wall - 0.03, w, 2.9),
            ]
            t.pipe(curved([Vector(p) for p in tail], 5), 0.0065, COPPER, 7, 0)
        cock(t, (wall, -0.30, 3.02), (-1, 0, 0), 0.8)
        t.pipe(
            [(wall - 0.05, -0.30, 2.99), (wall - 0.05, -0.30, 2.86), (wall - 0.045, -0.36, 2.80)],
            0.007,
            COPPER,
            7,
            0.03,
        )


def regulator(t: Train) -> None:
    """The round brass plate of the regulator and its long flat handle, which reaches over to the right."""
    x, z = BACK, 2.62
    gland = [
        (0.0, 0.115),
        (0.014, 0.115),
        (0.018, 0.105),
        (0.018, 0.062),
        (0.045, 0.056),
        (0.048, 0.066),
        (0.066, 0.066),
        (0.07, 0.03),
        (0.1, 0.028),
    ]
    t.turned((x, 0, z), (-9, 0, z), gland, OLD_BRASS, 26)
    hub = Vector((x - 0.1, 0, z))
    t.turned(
        hub, hub - Vector((1, 0, 0)), [(-0.015, 0.042), (0.022, 0.042), (0.028, 0.03)], BRIGHT, 18
    )
    with t.fine():
        t.bolts(around((x - 0.014, 0, z), (-1, 0, 0), 0.09, 8, 0.2), (-1, 0, 0), OLD_BRASS, 0.011)
    tip = hub + Vector((-0.012, -0.62, 0.085))
    t.bar(
        [hub + Vector((0, 0.16, -0.022)), hub, hub.lerp(tip, 0.5), tip],
        0.013,
        0.036,
        RODS.shaded(1.05),
        (1, 0, 0),
    )
    t.turned(
        tip + Vector((0.01, 0, 0)),
        tip - Vector((9, 0, 0)),
        [
            (0, 0.017),
            (0.03, 0.017),
            (0.034, 0.012),
            (0.05, 0.016),
            (0.12, 0.0175),
            (0.14, 0.012),
            (0.144, 0),
        ],
        WOOD.shaded(0.6),
        12,
    )


def ejector(t: Train) -> None:
    """The red ejector of the vacuum brake with two bright levers, on the right by the driver's hand."""
    x, y = BACK - 0.13, -0.60
    body = [
        (2.02, 0.034),
        (2.05, 0.05),
        (2.10, 0.05),
        (2.115, 0.04),
        (2.22, 0.04),
        (2.235, 0.054),
        (2.29, 0.054),
        (2.305, 0.036),
        (2.33, 0.032),
    ]
    t.turned((x, y, 0), (x, y, 1), body, RED, 20)
    t.box((x - 0.045, x + 0.045), (y - 0.06, y + 0.06), (2.12, 2.2), RED, 0.008)
    t.turned((x, y - 0.08, 2.16), (x, 9, 2.16), [(0, 0.03), (0.16, 0.03)], RED.shaded(0.9), 16)
    for d, a, long in ((-0.045, 6.0, 0.36), (0.045, 24.0, 0.27)):
        at = Vector((x - 0.02, y + d, 2.21))
        way = Vector((-math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        t.turned(
            at,
            at + way,
            [
                (0, 0.014),
                (0.05, 0.012),
                (0.12, 0.013),
                (long - 0.03, 0.0175),
                (long - 0.006, 0.0165),
                (long, 0.01),
            ],
            BRIGHT,
            12,
        )
    with t.fine():
        t.turned(
            (x - 0.05, y, 2.16), (-9, y, 2.16), [(0, 0.03), (0.02, 0.03), (0.024, 0.018)], BRASS, 6
        )
        t.handwheel((x - 0.03, y + 0.16, 2.17), (-1, 0, 0), 0.052, OLD_BRASS, 5)
        t.turned(
            (x + 0.04, y + 0.16, 2.17),
            (-9, y + 0.16, 2.17),
            [(0, 0.03), (0.04, 0.03), (0.05, 0.014), (0.07, 0.012)],
            BRASS,
            14,
        )
    t.pipe(
        [(x, y, 2.03), (x, y, 1.75), (x + 0.02, y - 0.03, 1.5), (x + 0.02, y - 0.03, FLOOR)],
        0.03,
        NIGHT.shaded(1.5),
        14,
        0.08,
    )
    t.pipe(
        [(x, y, 2.32), (x, y, 2.42), (x + 0.06, y + 0.03, 2.46), (BACK + 0.01, y + 0.06, 2.46)],
        0.024,
        COPPER,
        12,
        0.05,
    )


def driver_gear(t: Train) -> None:
    """The boarded floor, the splashers over the trailing wheels with their red line, the reversing lever in its sector on the
    right and the black reservoir low on the left."""
    t.boards(
        "top",
        (PLATE_ENDS[0] + 0.02, BACK + 0.01),
        (-0.63, 0.63),
        (rise(-4.0), FLOOR),
        10,
        FLOORING,
        upright=True,
        seed=5,
    )
    with t.both_sides():
        t.box(
            (PLATE_ENDS[0] + 0.02, LOW[0] - 0.02),
            (0.63, 1.0),
            (rise(-4.0), FLOOR - 0.012),
            GEAR,
            0.004,
        )
        a, b = -4.16, CAB_X[1] - 0.012
        top = 1.455
        hood = [
            (b, FLOOR - 0.03),
            (b, top),
            (a + 0.19, top),
            *[
                (a + 0.19 - 0.19 * math.sin(q), top - 0.155 + 0.155 * math.cos(q))
                for q in (math.pi / 2 * k / 7 for k in range(1, 8))
            ],
            (a, FLOOR - 0.03),
        ]
        t.sheet("side", hood, (0.64, 0.944), BLACK)
        with t.fine():
            line = [
                (b - 0.02, 1.33),
                (b - 0.02, top - 0.03),
                (a + 0.19, top - 0.03),
                (a + 0.10, top - 0.06),
                (a + 0.035, 1.40),
                (a + 0.03, 1.33),
            ]
            t.lining("right", 0.64, line, 0.0095, LINE, True, 0.002)
            t.lining(
                "back",
                a,
                [(0.67, 1.31), (0.67, 1.34), (0.91, 1.34), (0.91, 1.31)],
                0.0095,
                LINE,
                lift=0.002,
            )
    # The reversing lever, and the rod it works that runs forward past the firebox.
    x, y = -3.72, -0.80
    foot, tip = Vector((x, y, 1.42)), Vector((x + 0.16, y, 2.52))
    way = (tip - foot).normalized()
    t.bar([foot, tip - way * 0.25], 0.02, 0.052, RODS.shaded(0.95), (0, 1, 0))
    t.turned(
        tip - way * 0.26,
        tip,
        [
            (0, 0.0),
            (0, 0.014),
            (0.02, 0.018),
            (0.12, 0.021),
            (0.22, 0.0205),
            (0.25, 0.015),
            (0.26, 0.0),
        ],
        BRIGHT,
        12,
        caps=False,
    )
    for d in (-0.032, 0.032):
        t.sheet(
            "side",
            round_bar((x, 1.42), 0.66, 0.055, 62, 112, 9),
            (y + d - 0.007, y + d + 0.007),
            GEAR,
            bevel=0.002,
        )
    with t.fine():
        for a in range(64, 111, 4):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            px, pz = x + 0.688 * c, 1.42 + 0.688 * s
            t.box((px - 0.005, px + 0.005), (y - 0.04, y + 0.04), (pz - 0.005, pz + 0.005), BRIGHT)
        for a in (63, 111):
            px, pz = x + 0.66 * math.cos(math.radians(a)), 1.42 + 0.66 * math.sin(math.radians(a))
            t.box((px - 0.02, px + 0.02), (y - 0.035, y + 0.035), (1.45, pz), GEAR, 0.003)
        t.tube(
            foot + way * 0.66 + Vector((-0.036, 0, 0)),
            tip - way * 0.2 + Vector((-0.036, 0, 0)),
            0.0065,
            BRIGHT,
            8,
        )
        t.bar(
            [tip - way * 0.22 + Vector((-0.036, 0, 0)), tip - way * 0.05 + Vector((-0.055, 0, 0))],
            0.009,
            0.014,
            BRIGHT,
            (0, 1, 0),
        )
    bar = [(CAB_X[1] - 0.42, 1.905), (CAB_X[1] - 0.42, 1.995), (-1.9, 2.003), (-1.9, 1.905)]
    t.sheet("side", bar, (-0.752, -0.734), RODS.shaded(0.94), bevel=0.003)
    # On her left a dark rail runs there instead, a hand lower.
    with t.fine():
        t.box((CAB_X[1], -1.98), (0.70, 0.716), (1.695, 1.722), GEAR, 0.003)
    with only_afar(t, GREEN, 0.3):
        t.sheet("side", rect(CAB_X[1] + 0.06, -1.98, 1.530, 1.602), (0.5650, 0.5656), GEAR)
    t.turned(
        (-3.62, 0.44, FLOOR),
        (-3.62, 0.44, 9),
        [(0, 0.15), (0.01, 0.155), (0.40, 0.155), (0.42, 0.14), (0.445, 0.05), (0.46, 0.045)],
        NIGHT.shaded(1.3),
        28,
    )
    with t.fine():
        for h in (0.05, 0.36):
            t.turned(
                (-3.62, 0.44, FLOOR + h),
                (-3.62, 0.44, 9),
                [(0, 0.155), (0, 0.16), (0.025, 0.16), (0.025, 0.155)],
                NIGHT.shaded(1.7),
                28,
                caps=False,
            )
        t.pipe(
            [
                (-3.62, 0.44, FLOOR + 0.45),
                (-3.62, 0.44, FLOOR + 0.52),
                (-3.50, 0.47, FLOOR + 0.56),
                (BACK, 0.48, FLOOR + 0.56),
            ],
            0.012,
            COPPER,
            8,
            0.04,
        )
        shovel(t, (-3.95, -0.42, FLOOR + 0.02), 0.0, 80.0)
        for s in (-1, 1):
            # Inside the edge of the open back a thin rail, gone brown.
            with side(t, s):
                t.pipe(
                    [(CAB_X[0] + 0.02, CAB_Y - 0.03, 1.45), (CAB_X[0] + 0.02, CAB_Y - 0.03, 2.60)],
                    0.011,
                    COPPER.shaded(0.45),
                    8,
                    0,
                )


# Her ends


BEAM = (4.060, 4.188)
BEAM_Y = 1.150
BEAM_Z = (0.937, 1.374)
SIDE_Y = 1.142
BROW = [
    (4.052, 0.937),
    (3.915, 0.937),
    (3.880, 0.950),
    (3.850, 0.975),
    (3.812, 1.024),
    (3.769, 1.078),
    (3.722, 1.132),
    (3.670, 1.180),
    (3.612, 1.222),
    (3.549, 1.255),
    (3.470, 1.281),
    (3.380, 1.297),
    (3.260, 1.301),
    (2.880, 1.301),
]
"""The lower edge of the brown sheet between the front beam and the cylinder, from the beam back."""
ARCH = [
    (-3.480, 1.164),
    (-3.580, 1.146),
    (-3.660, 1.120),
    (-3.730, 1.090),
    (-3.791, 1.055),
    (-3.860, 1.006),
    (-3.921, 0.950),
    (-3.970, 0.884),
    (-4.011, 0.805),
    (-4.058, 0.705),
    (-4.110, 0.595),
    (-4.158, 0.518),
    (-4.211, 0.455),
    (-4.254, 0.398),
    (-4.301, 0.345),
]
"""The front edge of the frame behind the trailing wheel, from the running plate down."""
STEP = (0.755, 0.795)
TAIL = -4.592
RUBBER = Paint((74, 73, 72), "matte")


def buffer(t: Train, x: float, y: float, z: float, way: int) -> None:
    """A black buffer: a swelling barrel on a square plate, a ring at its mouth, and a big steel head on a bright ram."""
    base = shifted(
        rounded([(-0.15, -0.166), (0.15, -0.166), (0.15, 0.166), (-0.15, 0.166)], 0.03, 4), y, z
    )
    t.sheet("front", base, tuple(sorted((x, x + way * 0.032))), BLACK, bevel=0.006)
    with t.fine():
        for a in (-0.122, 0.122):
            for b in (-0.138, 0.138):
                nut(t, (x + way * 0.032, y + a, z + b), (way, 0, 0), BLACK.shaded(1.4), 0.02)
    foot, out = (x, y, z), (x + way, y, z)
    barrel = [
        (0.032, 0.143),
        (0.044, 0.140),
        (0.095, 0.136),
        (0.15, 0.126),
        (0.195, 0.114),
        (0.226, 0.109),
    ]
    barrel += [(0.230, 0.124), (0.236, 0.131), (0.262, 0.131), (0.270, 0.124), (0.274, 0.090)]
    t.turned(foot, out, barrel, BLACK, 30, caps=False)
    t.turned(foot, out, [(0.26, 0.086), (0.385, 0.086)], WORN.shaded(1.12), 24, caps=False)
    head = [
        (0.378, 0.087),
        (0.384, 0.108),
        (0.391, 0.144),
        (0.398, 0.156),
        (0.409, 0.159),
        (0.417, 0.154),
        (0.423, 0.10),
        (0.425, 0.032),
        (0.414, 0.030),
        (0.412, 0),
    ]
    t.turned(foot, out, head, WORN.shaded(1.05), 36)
    with t.fine():
        t.turned(foot, out, [(0.4142, 0.0295), (0.4146, 0)], SOOT, 16)
        for r in (0.06, 0.105):
            t.turned(
                foot,
                out,
                [(0.4236 + (0.10 - r) * 0.03, r + 0.0022), (0.4242 + (0.10 - r) * 0.03, r)],
                WORN.shaded(0.86),
                36,
                caps=False,
            )


def front_sides(t: Train) -> None:
    """The brown sheets under the platform in front, over the leading wheels, and the box of the beam's ends, each lined red
    with its corners cut in."""
    top = 1.373
    line = [(2.880, top), (4.052, top), *smooth(BROW, 2)]
    with t.both_sides():
        t.sheet("side", line, (SIDE_Y - 0.014, SIDE_Y), BROWN, edge=BLACK)
        t.sheet(
            "side",
            [(2.880, top - 0.004), (4.052, top - 0.004), *BROW],
            (SIDE_Y - 0.018, SIDE_Y - 0.014),
            UMBER,
        )
        t.box((4.046, 4.064), (SIDE_Y - 0.02, SIDE_Y + 0.003), (BEAM_Z[0], top), BLACK, 0.002)
        d = 0.021
        brow = offset(smooth(BROW, 2), -d)
        low = [p for p in brow if p[0] < 4.052 - d - 0.012 and p[0] > 2.93]
        ring = [
            (2.912, top - d - 0.012),
            (2.924, top - d - 0.012),
            (2.924, top - d),
            (4.019, top - d),
            (4.019, top - d - 0.012),
            (4.031, top - d - 0.012),
        ]
        ring += [
            (4.031, BEAM_Z[0] + d + 0.012),
            (4.019, BEAM_Z[0] + d + 0.012),
            (4.019, BEAM_Z[0] + d),
            *low[1:],
            (2.924, 1.301 + d),
            (2.924, 1.301 + d + 0.012),
            (2.912, 1.301 + d + 0.012),
        ]
    red(t, ring, SIDE_Y, closed=True)
    a, b = BEAM
    ends = [notched((a + 0.026, b - 0.022), (BEAM_Z[0] + 0.022, BEAM_Z[1] - 0.022), 0.012)]
    with t.both_sides():
        t.box((a, b - 0.004), (0.9, BEAM_Y - 0.001), (BEAM_Z[0], BEAM_Z[1]), BLACK, 0.003)
        t.sheet(
            "side",
            rect(a + 0.011, b - 0.009, BEAM_Z[0] + 0.008, BEAM_Z[1] - 0.008),
            (BEAM_Y - 0.004, BEAM_Y + 0.0006),
            BROWN,
        )
    red(t, ends[0], BEAM_Y + 0.0006, closed=True)


def front_end(t: Train) -> None:
    """The vermilion beam edged in white, lettered No 1, with her buffers, the great steel hook with its screw coupling, two
    short chains, the vacuum pipe and its hose, and the irons that guard her wheels."""
    x, half, (z0, z1) = BEAM[1], BEAM_Y, BEAM_Z
    t.box((x - 0.02, x), (-half, half), (z0, z1), VERMILION, 0.003, edge=BLACK)
    ring = panel((-half + 0.006, half - 0.006), (z0 + 0.006, z1 - 0.006), 0.006, 2)
    lined(
        t,
        "front",
        x,
        ring,
        [(0.0, 0.006, BLACK), (0.006, 0.019, WHITE), (0.019, 0.055, VERMILION)],
        VERMILION,
        0.0018,
        share=0.9,
    )
    platform = SWEEP[0][1]
    t.box(
        (x - 0.05, x + 0.012),
        (-half - 0.012, half + 0.012),
        (platform - 0.013, platform),
        BLACK,
        0.004,
        edge=WORN,
    )
    for glyph, u in (("N", -0.442), ("o", -0.319), ("1", 0.434)):
        block(t, "front", x, (u, 1.228), 0.112, glyph, VERMILION)
    with t.both_sides():
        buffer(t, x, 0.87, 1.105, 1)
        dull = VERMILION.shaded(0.9)
        t.rivets([(x, y, 1.326) for y in (0.17, 0.62, 0.84, 1.085)], (1, 0, 0), dull, 0.0175)
        t.rivets([(x, y, 0.982) for y in (0.36, 0.62, 1.085)], (1, 0, 0), dull, 0.0175)
        # The irons that push what lies on the rails aside: bolted to the frames, they set out to stand over the rails.
        shape = [
            (0.98, 3.955, 4.172, 0.664),
            (0.80, 3.958, 4.160, 0.668),
            (0.66, 3.972, 4.138, 0.690),
            (0.50, 3.982, 4.120, 0.728),
        ]
        shape += [
            (0.36, 3.986, 4.104, 0.752),
            (0.22, 3.992, 4.094, 0.757),
            (0.158, 4.002, 4.098, 0.757),
            (0.135, 4.012, 4.124, 0.757),
        ]
        for (h, a, b, u), (k, c, d, v) in pairwise(shape):
            for w, out in ((0.014, 1), (-0.014, -1)):
                t.face(
                    [(a, u + w, h), (b, u + w, h), (d, v + w, k), (c, v + w, k)], SMOKY, (0, out, 0)
                )
            t.face(
                [(b, u - 0.014, h), (b, u + 0.014, h), (d, v + 0.014, k), (d, v - 0.014, k)],
                GEAR.shaded(1.7),
                (1, 0, 0),
            )
            t.face(
                [(a, u - 0.014, h), (a, u + 0.014, h), (c, v + 0.014, k), (c, v - 0.014, k)],
                SMOKY,
                (-1, 0, 0),
            )
        h, a, b, u = shape[-1]
        t.face(
            [(a, u - 0.014, h), (b, u - 0.014, h), (b, u + 0.014, h), (a, u + 0.014, h)],
            SMOKY,
            (0, 0, -1),
        )
        with t.fine():
            t.bolts(
                [
                    (x_, 0.682, z_)
                    for x_, z_ in ((3.995, 0.90), (4.115, 0.90), (3.995, 0.82), (4.115, 0.82))
                ],
                (0, 1, 0),
                SMOKY.shaded(1.4),
                0.018,
            )
        t.box((3.90, 4.062), (0.60, 0.652), (0.80, 0.95), SMOKY, 0.004)
    plate = rounded([(-0.13, 1.0), (0.13, 1.0), (0.13, 1.21), (-0.13, 1.21)], 0.03, 3)
    t.sheet("front", plate, (x, x + 0.012), VERMILION.shaded(0.94), bevel=0.004)
    with t.fine():
        for y in (-0.1, 0.1):
            for h in (1.03, 1.18):
                nut(t, (x + 0.012, y, h), (1, 0, 0), VERMILION.shaded(0.8), 0.016)
    screw_coupling(t, x + 0.012, 1.105, 1, WORN.shaded(0.72), WORN.shaded(1.1))
    with t.both_sides():
        chain(t, x, 0.285, 0.955)
    # The pipe of the vacuum brake: vermilion as far as the beam goes, black above, its hose hung back on a stub beside it.
    out, y = x + 0.040, -0.135
    neck = standpipe(
        t, (out, y, 1.38), 1.925, (out + 0.105, y + 0.03, 0), 0.0355, SMOKY, (0.78, 0.22, -0.58)
    )
    t.tube((out, y, 0.79), (out, y, 1.38), 0.038, VERMILION, 18)
    for h in (0.99, 1.27):
        t.turned(
            (out, y, h - 0.024),
            (out, y, 9),
            [(0, 0.044), (0.003, 0.049), (0.045, 0.049), (0.048, 0.044)],
            VERMILION,
            18,
        )
        with t.fine():
            for v in (-0.066, 0.066):
                nut(t, (x, y + v, h), (1, 0, 0), VERMILION.shaded(0.85), 0.014)
        t.box((x, x + 0.012), (y - 0.08, y + 0.08), (h - 0.016, h + 0.016), VERMILION, 0.002)
    under = [
        (out, y, 0.80),
        (out, y, 0.73),
        (out - 0.03, y, 0.66),
        (x - 0.14, y - 0.02, 0.62),
        (x - 0.5, y - 0.06, 0.66),
    ]
    t.pipe(curved([Vector(p) for p in under], 4), 0.036, SMOKY, 14, 0)
    line = [
        neck,
        (4.395, -0.075, 1.812),
        (4.480, -0.045, 1.742),
        (4.565, -0.015, 1.682),
        (4.622, 0.012, 1.600),
        (4.600, 0.040, 1.502),
    ]
    line += [
        (4.515, 0.062, 1.438),
        (4.420, 0.056, 1.424),
        (4.330, 0.030, 1.430),
        (4.245, 0.005, 1.436),
    ]
    hose(t, curved([Vector(p) for p in line], 4), 0.037, RUBBER, 0.036)
    t.turned(
        (4.255, 0.008, 1.436),
        (4.10, -0.03, 1.436),
        [(0, 0.030), (0.02, 0.032), (0.075, 0.032), (0.085, 0.022), (0.13, 0.020)],
        SMOKY,
        16,
    )
    t.box((4.115, 4.165), (-0.045, 0.012), (platform, 1.44), SMOKY, 0.004)
    for y in (0.965, 0.02, -0.64, -0.935):
        lamp_iron(t, 3.73, y, platform, -1, 0.185, WORN)


def chain(t: Train, x: float, y: float, z: float, way: int = 1) -> None:
    """A short safety chain with a great open hook at its end."""
    steel = WORN.shaded(0.8)
    t.turned(
        (x, y, z),
        (x + way, y, z),
        [(0, 0.034), (0.012, 0.034), (0.016, 0.022), (0.03, 0.02)],
        steel,
        12,
    )
    ring = [
        Vector((x + way * (0.036 + 0.034 * math.cos(a)), y, z - 0.012 + 0.034 * math.sin(a)))
        for a in turns(12)
    ]
    t.pipe(ring[::2], 0.0125, steel, 7, 0, closed=True)
    at, far = z - 0.066, x + way * 0.040
    for k in range(2):
        wide = Vector((0, 0.026, 0)) if k % 2 == 0 else Vector((0.026, 0, 0))
        c = Vector((far, y, at - 0.066 * k))
        loop = []
        for a in turns(10):
            loop.append(
                c
                + wide * math.cos(a)
                + Vector((0, 0, (0.022 if math.sin(a) > 0 else -0.022) + 0.026 * math.sin(a)))
            )
        t.pipe(loop, 0.0120, steel, 7, 0, closed=True)
    top = at - 0.066 - 0.052
    hook = [
        (-0.004, 0.012),
        (0.0, -0.03),
        (-0.012, -0.075),
        (-0.004, -0.128),
        (0.036, -0.164),
        (0.088, -0.158),
        (0.122, -0.118),
        (0.128, -0.068),
        (0.118, -0.036),
    ]
    path = curved([Vector((far + way * u, y, top + v)) for u, v in hook], 2)
    t.pipe(path, 0.0195, steel, 9, 0)
    t.ball(path[-1], 0.0195, steel, 10)
    t.ball(path[0], 0.025, steel, 10)


def rear_frame(t: Train) -> None:
    """The brown frame behind her trailing wheels, with an arched band round them and a panel above and below the step, the
    guard across behind the wheel, and the riveted plate that closes it towards the tender."""
    y = 1.12
    low = smooth(ARCH, 2)
    foot = 0.345
    top = 1.164
    with t.both_sides():
        t.sheet("side", [(TAIL, top), *low, (TAIL, foot)], (y - 0.014, y), BROWN, edge=BLACK)
        t.sheet("side", [(TAIL, top), *low, (TAIL, foot)], (y - 0.018, y - 0.014), UMBER)
        # The guard across from this sheet to the wheel, after the curve of its edge.
        for (a, h), (b, k) in pairwise(low):
            t.face(
                [(a, 0.83, h), (b, 0.83, k), (b, y - 0.002, k), (a, y - 0.002, h)],
                BROWN,
                (1, 0, -0.6),
            )
            t.face(
                [
                    (a - 0.006, 0.83, h + 0.004),
                    (b - 0.006, 0.83, k + 0.004),
                    (b - 0.006, y - 0.016, k + 0.004),
                    (a - 0.006, y - 0.016, h + 0.004),
                ],
                UMBER,
                (-1, 0, 0.6),
            )
        t.bar([Vector((a, y - 0.007, h)) for a, h in low], 0.017, 0.005, WORN, (0.7, 0, -0.7))
        with t.fine():
            t.bar([Vector((a, 0.832, h)) for a, h in low], 0.006, 0.006, WORN, (0.7, 0, -0.7))
        # Black seams beside the band and round the panels.
        seam = [p for p in offset(low, -0.0985) if p[1] < top - 0.004]
        t.sheet("side", ribbon_of(seam, 0.012), (y, y + 0.0012), BLACK)
        t.box((TAIL, TAIL + 0.028), (0.70, y + 0.004), (foot, top), SMOKY, 0.003)
        for v in (0.78, 0.9, 1.02, 1.09):
            heads(
                t,
                spaced((TAIL, v, foot + 0.05), (TAIL, v, top - 0.05), 0.098),
                (-1, 0, 0),
                SMOKY.shaded(1.6),
                0.012,
            )
        heads(
            t,
            [(TAIL + 0.06, y, h) for h in (1.115, 1.02, 0.925, 0.64, 0.54, 0.44)],
            (0, 1, 0),
            BROWN.shaded(1.7),
            0.0125,
        )
        # The step: a worn tread on an angle, rounded in front.
        t.box(
            (TAIL - 0.004, -4.045), (y - 0.01, y + 0.152), (STEP[1] - 0.014, STEP[1]), TREAD, 0.004
        )
        t.box((TAIL - 0.004, -4.03), (y, y + 0.01), (STEP[0] - 0.04, STEP[1]), SMOKY, 0.003)
        for a in (-4.50, -4.14):
            t.sheet(
                "side",
                [
                    (a, STEP[1] - 0.014),
                    (a + 0.02, STEP[1] - 0.014),
                    (a + 0.02, STEP[0] - 0.05),
                    (a, STEP[0] - 0.05),
                ],
                (y, y + 0.10),
                SMOKY,
            )
        t.box((TAIL, -4.285), (y - 0.01, y + 0.13), (0.352, 0.366), TREAD, 0.004)
    # Each red ring: the band's, above and below the step, and the two panels'.
    split = (STEP[1] + 0.014, STEP[0] - 0.052)
    outer, inner = offset(low, -0.019), offset(low, -0.080)
    panel_edge = offset(low, -0.122)
    for lo, hi in ((split[0], top - 0.016), (foot + 0.02, split[1])):
        a, b, c = (
            [p for p in line if lo <= p[1] <= hi and p[0] > TAIL + 0.05]
            for line in (outer, inner, panel_edge)
        )
        red(t, [*a, *b[::-1]], y, closed=True)
        if c:
            red(t, [(TAIL + 0.088, hi), *c, (TAIL + 0.088, lo)], y, closed=True)
    # The drag box between the frames, and what goes across to the tender: its bar, two chains and the pipes.
    t.box((TAIL + 0.004, TAIL + 0.05), (-0.72, 0.72), (0.72, 1.17), SMOKY, 0.005)
    t.box((TAIL - 0.02, TAIL + 0.02), (-0.18, 0.18), (0.94, 1.10), GEAR.shaded(1.2), 0.004)
    with t.fine():
        t.box((TAIL - 0.024, TAIL - 0.016), (-0.11, 0.11), (0.985, 1.055), SOOT)
        with t.both_sides():
            t.bolts(
                [(TAIL + 0.004, v, h) for v in (0.28, 0.46, 0.64) for h in (0.78, 1.11)],
                (-1, 0, 0),
                SMOKY.shaded(1.4),
                0.018,
            )
            t.turned(
                (TAIL + 0.01, 0.38, 0.62),
                (-9, 0.38, 0.62),
                [(0, 0.032), (0.02, 0.045), (0.05, 0.045), (0.06, 0.036)],
                BRASS,
                6,
            )
    with t.both_sides():
        t.pipe(
            [
                (TAIL - 0.02, 0.38, 0.62),
                (-4.2, 0.38, 0.62),
                (-3.6, 0.42, 0.56),
                (-2.9, 0.50, 0.50),
                (-2.66, 0.60, 0.50),
            ],
            0.030,
            COPPER.shaded(0.6),
            12,
            0.08,
        )


# The tender: what she runs on. All of it is measured from the tender's own middle.


T_AXLES = (2.222, 0.239, -1.743)
T_R = 0.620
T_SIDE = 1.000
"""The outer face of the tender's frames."""
T_ENDS = (-2.756, 3.340)
T_FOOT = 1.222
"""Where the tank stands."""
T_BROW = 1.146
T_HOLES = ((-1.205, -0.305), (0.785, 1.690))
T_HOLE_Z = (0.476, 0.892)
T_SOLE = 0.362
T_TAIL = [
    (-2.085, T_SOLE),
    (-2.106, 0.366),
    (-2.150, 0.425),
    (-2.186, 0.500),
    (-2.245, 0.590),
    (-2.306, 0.660),
    (-2.396, 0.730),
    (-2.496, 0.768),
    (-2.600, 0.774),
]
"""The lower edge of the frames behind the last wheel, from their foot back."""
T_REACH, T_EYE = 0.475, 1.052
T_SPRING_Y = (1.030, 1.130)
CAST = Paint((40, 40, 43), "gloss")
"""The black of her castings and springs, which shines where they are ribbed."""


def tender_wheels(t: Train) -> None:
    """Six green wheels of ten spokes inside the frames."""

    def dress() -> None:
        axis = ((0, 0, 0), (0, 1, 0))
        with t.fine():
            t.turned(*axis, [(0.1505, 0.112), (0.151, 0.102)], BLACK, 36, caps=False)

    for k, x in enumerate(T_AXLES):
        t.wheels(
            x,
            T_R,
            GREEN,
            10,
            TYRE,
            BLACK,
            (0.068, 0.05),
            0.145,
            angle=9.0 + 13.0 * k,
            sides=42,
            dress=dress,
        )
        t.tube((x, -1.02, T_R), (x, 1.02, T_R), 0.068, GEAR, 16)


def hole(x: tuple[float, float], d: float = 0.0) -> Outline:
    """The opening through the frames between two axles, its top a flattened arch, d in from its edge."""
    (x0, x1), (z0, z1) = (x[0] + d, x[1] - d), (T_HOLE_Z[0] + d, T_HOLE_Z[1] - d)
    waist = z0 + 0.155
    right = [(x1 - 0.13, z0), (x1 - 0.066, z0 + 0.022), (x1 - 0.021, z0 + 0.076), (x1, waist)]
    right += [
        (x1 - 0.30 * (1 - math.cos(a)), waist + (z1 - waist) * math.sin(a))
        for a in (math.pi / 2 * k / 8 for k in range(1, 9))
    ]
    left = [(x0 + x1 - u, v) for u, v in right[::-1]]
    return right + left


def guard(x: float, s: int) -> Outline:
    """The edge of the frame beside an axle's guard, from over the box down round it to the sole."""
    return [
        (x + s * u, h)
        for u, h in (
            (0.055, 0.874),
            (0.200, 0.874),
            (0.272, 0.802),
            (0.272, 0.470),
            (0.202, T_SOLE + 0.017),
        )
    ]


def tender_frames(t: Train) -> None:
    """The brown outside frames, pierced between the axles and lined in red round every opening, under the black angle the
    tank stands on."""
    back, front = T_ENDS
    out = T_SIDE
    outline = [
        (back, T_FOOT),
        (front, T_FOOT),
        (front, T_SOLE - 0.03),
        (2.66, T_SOLE - 0.03),
        (2.64, T_SOLE),
        *T_TAIL,
        (back, 0.774),
    ]
    with t.both_sides():
        t.sheet("side", outline, (out - 0.022, out), BROWN, [hole(h) for h in T_HOLES], edge=BLACK)
        inner = [
            (back, 1.2),
            (front, 1.2),
            (front, 0.80),
            (3.0, 0.68),
            (-1.9, 0.68),
            (-2.4, 0.80),
            (back, 0.80),
        ]
        t.sheet("side", inner, (0.56, 0.58), DULL)
        # The angle under the tank, black, riveted along its face.
        t.box(
            (back - 0.1, front + 0.02),
            (out - 0.004, out + 0.013),
            (T_BROW, T_FOOT - 0.004),
            CAST,
            0.003,
        )
        t.box((back - 0.1, front + 0.02), (out, 1.082), (T_FOOT - 0.012, T_FOOT), CAST, 0.002)
        run = spaced((back - 0.02, out + 0.013, 1.180), (front - 0.13, out + 0.013, 1.180), 0.155)
        heads(t, run, (0, 1, 0), CAST.shaded(1.6), 0.0135)
        for a in (-0.797, 1.180):
            heads(
                t,
                [(a + d, out, h) for d in (0.0, 0.109) for h in (1.100, 1.016, 0.932)],
                (0, 1, 0),
                BROWN.shaded(1.25),
                0.0135,
            )
            with t.fine():
                for d in (0.207, 0.303):
                    for h in (1.074, 0.932):
                        nut(t, (a + d, out, h), (0, 1, 0), BROWN.shaded(1.15), 0.018)
        heads(
            t,
            [(2.86 + 0.095 * k, out, h) for k in range(3) for h in (1.112, 1.040)],
            (0, 1, 0),
            BROWN.shaded(1.25),
            0.0125,
        )
        heads(
            t,
            [(a + d, out, 0.425) for a in (-0.99, 0.98) for d in (0.0, 0.1, 0.22, 0.4)],
            (0, 1, 0),
            BROWN.shaded(1.25),
            0.0115,
        )
        # The angle that closes them in front, and the corner of the beam behind.
        t.box((front - 0.095, front + 0.004), (out, out + 0.012), (0.80, T_FOOT), CAST, 0.003)
        t.box((front - 0.012, front + 0.004), (out - 0.09, out + 0.05), (0.80, T_FOOT), CAST, 0.003)
        heads(
            t,
            [(front - 0.053, out + 0.012, h) for h in (1.12, 1.05, 0.98, 0.91)],
            (0, 1, 0),
            CAST.shaded(1.6),
            0.0125,
        )
        t.box((-2.75, -2.50), (out - 0.03, out + 0.075), (0.800, T_FOOT - 0.002), CAST, 0.006)
        t.bolts(
            [(a, out + 0.075, h) for a in (-2.70, -2.55) for h in (0.86, 1.02, 1.16)],
            (0, 1, 0),
            CAST.shaded(1.5),
            0.016,
        )
    for h in T_HOLES:
        red(t, hole(h, -0.013), out, closed=True)
    one, two, three = T_AXLES
    red(t, [*guard(two, 1), *guard(one, -1)[::-1]], out)
    red(t, [*guard(three, 1), *guard(two, -1)[::-1]], out)
    tail = [(p[0] - 0.012, p[1] + 0.017) for p in T_TAIL[1:]]
    red(t, [*guard(three, -1), *tail, (-2.705, 0.791)], out)
    steps = [
        (2.654, T_SOLE + 0.017),
        (2.674, 0.420),
        (2.655, 0.515),
        (3.318, 0.515),
        (3.318, 0.775),
        (2.862, 0.775),
        (2.872, 0.850),
        (2.836, 0.945),
        (3.228, 0.945),
        (3.228, 1.128),
    ]
    red(t, [*guard(one, 1), *steps], out)
    for x in T_AXLES:
        tender_horns(t, x)


def tender_horns(t: Train, x: float) -> None:
    """One axle's cast guards, ribbed and bolted on, its box with a brown face lettered G N R C T, and its spring on hooked
    hangers."""
    out = T_SIDE
    with t.both_sides():
        # A black ground for the opening the box slides in.
        sill = T_SOLE - 0.006
        ground = [
            (x - 0.205, sill),
            (x + 0.205, sill),
            (x + 0.262, 0.472),
            (x + 0.262, 0.800),
            (x + 0.196, 0.864),
            (x - 0.196, 0.864),
            (x - 0.262, 0.800),
            (x - 0.262, 0.472),
        ]
        t.sheet("side", ground, (out - 0.03, out + 0.002), SOOT, edge=CAST)
        for s in (-1, 1):
            cast = [
                (0.098, sill),
                (0.205, sill),
                (0.256, 0.474),
                (0.256, 0.798),
                (0.194, 0.858),
                (0.098, 0.858),
            ]
            t.sheet(
                "side",
                [(x + s * u, h) for u, h in cast],
                (out - 0.004, out + 0.020),
                CAST,
                bevel=0.004,
            )
            # Its ribs: one upright, four across, and the slide the box runs against.
            t.box(
                tuple(sorted((x + s * 0.182, x + s * 0.198))),
                (out + 0.018, out + 0.056),
                (0.430, 0.850),
                CAST,
                0.004,
            )
            for h in (0.468, 0.576, 0.684, 0.792):
                shelf = [
                    (0.112, out + 0.018),
                    (0.112, out + 0.082),
                    (0.188, out + 0.056),
                    (0.252, out + 0.026),
                    (0.252, out + 0.018),
                ]
                t.sheet("top", [(x + s * u, v) for u, v in shelf], (h - 0.007, h + 0.007), CAST)
            t.box(
                tuple(sorted((x + s * 0.098, x + s * 0.116))),
                (out - 0.02, out + 0.086),
                (sill - 0.01, 0.850),
                CAST,
                0.004,
            )
            heads(
                t,
                [
                    (x + s * u, out + 0.020, h)
                    for u in (0.150, 0.228)
                    for h in (0.522, 0.630, 0.738)
                ],
                (0, 1, 0),
                CAST.shaded(1.5),
                0.015,
            )
        # The box.
        t.box((x - 0.096, x + 0.096), (out - 0.04, out + 0.150), (0.402, 0.700), CAST, 0.006)
        t.box(
            (x - 0.104, x + 0.104),
            (out + 0.02, out + 0.158),
            (0.672, 0.700),
            WORN.shaded(0.75),
            0.004,
        )
        t.box((x - 0.078, x + 0.078), (out - 0.02, out + 0.125), (0.698, 0.752), CAST, 0.006)
        face = out + 0.166
        cover = notched((x - 0.088, x + 0.088), (0.398, 0.670), 0.022)
        t.sheet("side", cover, (out + 0.148, face), BROWN, edge=WORN)
        with t.fine():
            for a in (-0.082, 0.082):
                for h in (0.690, 0.392):
                    heads(t, [(x + a, out + 0.150, h)], (0, 1, 0), CAST.shaded(1.4), 0.014)
            t.box((x - 0.024, x + 0.024), (face - 0.002, face + 0.012), (0.446, 0.476), WORN, 0.003)
            t.box((x - 0.012, x + 0.012), (face, face + 0.026), (0.470, 0.512), WORN, 0.004)
        # The stay under the guards.
        t.box((x - 0.212, x + 0.212), (out - 0.052, out + 0.014), (0.292, 0.352), CAST, 0.005)
        for a in (-0.165, 0.165):
            t.box(
                (x + a - 0.036, x + a + 0.036),
                (out - 0.03, out + 0.024),
                (0.284, 0.366),
                CAST,
                0.004,
            )
            nut(t, (x + a, out + 0.024, 0.322), (0, 1, 0), CAST.shaded(1.3), 0.02)
        tender_spring(t, x)
    for s, name in ((-1, "right"), (1, "left")):
        at = s * (T_SIDE + 0.166)

        def ring(d: float, x: float = x) -> Outline:
            return notched((x - 0.080, x + 0.080), (0.406, 0.662), 0.020, d, 3)

        lined(
            t,
            name,
            at,
            ring,
            [(0.0, 0.0085, LINE), (0.0085, 0.055, BROWN)],
            BROWN,
            0.0018,
            share=1.2,
        )
        with t.fine():
            for words, h, long in (("G N R", 0.612, 0.092), ("C T", 0.566, 0.052)):
                t.lettering(
                    words,
                    name,
                    at,
                    (x, h),
                    0.030,
                    BROWN.shaded(1.9),
                    "block",
                    long,
                    depth=0.003,
                    curves=2,
                )


def tender_spring(t: Train, x: float) -> None:
    """A leaf spring over an axle: a straight pack that hangs from hooks at both ends, a buckle lined in red round it."""
    y0, y1 = T_SPRING_Y
    n, leaf, crown = 12, 0.0125, 1.004
    run = T_REACH - 0.02
    lift = (T_EYE - 0.024 - crown) / run**2

    lengths = [run * (1.0 - 0.80 * (k / (n - 1)) ** 0.92) for k in range(n)]
    core = [(x + u, crown + lift * u * u) for u in (-run, -0.6 * run, 0.0, 0.6 * run, run)]
    core += [
        (x + a, crown - leaf * (k + 1) + lift * a * a) for k, a in enumerate(lengths) if k % 2 == 0
    ]
    core += [
        (x - a, crown - leaf * (k + 1) + lift * a * a)
        for k, a in reversed(list(enumerate(lengths)))
        if k % 2 == 0
    ]
    t.sheet("side", core[::-1], (y0 + 0.004, y1 - 0.004), CAST)
    with t.fine():
        # Its leaves, told apart by their shade alone: ledges between them would only flicker.
        for k, a in enumerate(lengths):
            line = [-a + 2 * a * j / 6 for j in range(7)]
            for u, w in pairwise(line):
                low, high = crown - leaf * (k + 1) + 0.0008, crown - leaf * k
                ring = [
                    (x + u, y1 - 0.0028, low + lift * u * u),
                    (x + w, y1 - 0.0028, low + lift * w * w),
                    (x + w, y1 - 0.0028, high + lift * w * w),
                    (x + u, y1 - 0.0028, high + lift * u * u),
                ]
                t.face(ring, CAST.shaded(1.55 if k % 2 else 1.0), (0, 1, 0))
    low, high = 0.792, 1.022
    t.box((x - 0.045, x + 0.045), (y0 - 0.018, y1 + 0.018), (low, high), BROWN, 0.005)
    with t.fine():
        face = y1 + 0.018
        ring = notched((x - 0.041, x + 0.041), (low + 0.006, high - 0.006), 0.010, 0.0, 3)
        t.sheet(
            "side",
            ring,
            (face, face + 0.0014),
            LINE,
            [notched((x - 0.041, x + 0.041), (low + 0.006, high - 0.006), 0.009, 0.0085, 3)],
        )
    t.turned(
        (x, 1.08, 0.745),
        (x, 1.08, 9),
        [(0, 0.036), (0.012, 0.036), (0.016, 0.026), (0.052, 0.026)],
        WORN,
        14,
    )
    for s in (-1, 1):
        at = x + s * T_REACH
        # The hook over the spring's end, forked out of the hanger's black head.
        t.tube((at, y0 - 0.022, T_EYE), (at, y1 + 0.022, T_EYE), 0.036, CAST, 16)
        head = [
            (-0.020, 0.900),
            (0.020, 0.900),
            (0.027, 0.975),
            (0.040, 1.040),
            (0.030, 1.076),
            (0.0, 1.088),
            (-0.030, 1.076),
            (-0.040, 1.040),
            (-0.027, 0.975),
        ]
        for a, b in ((y0 - 0.020, y0 - 0.002), (y1 + 0.002, y1 + 0.020)):
            t.sheet("side", [(at + u, h) for u, h in head], (a, b), CAST)
        t.box((at - 0.022, at + 0.022), (y0 - 0.020, y1 + 0.020), (0.872, 0.935), CAST, 0.008)
        t.tube((at, 1.08, 0.60), (at, 1.08, 0.885), 0.0175, WORN.shaded(0.85), 12)
        # The bright block and nuts it hangs in, on a lug bolted to the frame.
        t.box((at - 0.044, at + 0.044), (1.035, 1.125), (0.712, 0.734), WORN.shaded(0.9), 0.004)
        t.box((at - 0.076, at + 0.076), (T_SIDE, 1.146), (0.602, 0.700), WORN.shaded(0.8), 0.010)
        t.turned(
            (at, 1.08, 0.604),
            (at, 1.08, -9),
            [
                (0, 0.040),
                (0.006, 0.040),
                (0.008, 0.032),
                (0.036, 0.032),
                (0.037, 0.019),
                (0.058, 0.017),
                (0.060, 0),
            ],
            WORN.shaded(0.9),
            6,
        )
        lug = [
            (-0.080, 0.600),
            (0.080, 0.600),
            (0.080, 0.704),
            (0.050, 0.735),
            (0.044, 0.795),
            (0.030, 0.842),
            (0.012, 0.815),
            (-0.024, 0.760),
            (-0.080, 0.704),
        ]
        t.sheet(
            "side",
            [(at + s * u, h) for u, h in (lug if s > 0 else lug[::-1])],
            (T_SIDE, T_SIDE + 0.016),
            CAST,
            bevel=0.003,
        )
        with t.fine():
            nut(t, (at + s * 0.026, T_SIDE + 0.016, 0.795), (0, 1, 0), WORN, 0.013)
            nut(t, (at - s * 0.010, T_SIDE + 0.016, 0.745), (0, 1, 0), WORN, 0.013)


def tender_brakes(t: Train) -> None:
    """An iron block behind each wheel on a straight hanger, and the flat rods inside the frames that pull them all on."""
    iron = GEAR.shaded(1.15)
    y = 0.90
    for x in T_AXLES:
        with t.both_sides():
            shoe = [
                *arc(x, T_R, T_R + 0.012, 172.0, 214.0, 9),
                *arc(x, T_R, T_R + 0.105, 208.0, 178.0, 7),
            ]
            t.sheet("side", shoe, (0.69, 0.80), BLOCKS, bevel=0.006)
            top, low = Vector((x - 0.80, 0.84, 1.10)), Vector((x - 0.77, 0.84, 0.235))
            t.bar([top, low], 0.028, 0.092, iron, (1, 0, 0))
            spot = Vector((x - 0.752, 0.84, 0.545))
            arm = [
                (-0.055, 0.0),
                (0.0, -0.052),
                (0.05, -0.04),
                (0.118, 0.03),
                (0.105, 0.15),
                (0.06, 0.20),
                (0.03, 0.08),
            ]
            t.sheet(
                "side",
                rounded([(spot.x + u, spot.z + v) for u, v in arm], 0.02, 3),
                (0.725, 0.785),
                iron,
                bevel=0.005,
            )
            for at, size in ((spot, 0.046), (low, 0.045)):
                t.turned(
                    (at.x, 0.78, at.z),
                    (at.x, 9, at.z),
                    [(0, size), (0.09, size), (0.096, 0.8 * size)],
                    iron,
                    12,
                )
                nut(t, (at.x, 0.876, at.z), (0, 1, 0), iron, 0.022)
        t.box((x - 0.80, x - 0.74), (-0.93, 0.93), (0.205, 0.265), iron, 0.006)
    with t.both_sides():
        ends = [x - 0.77 for x in T_AXLES[::-1]] + [3.02]
        for a, b in pairwise(ends):
            t.box((a, b), (y - 0.009, y + 0.009), (0.205, 0.265), iron, 0.003)
        for a in ends[:3]:
            t.turned(
                (a, y, 0.235),
                (a, 9, 0.235),
                [(0, 0.044), (0.030, 0.044), (0.034, 0.030), (0.056, 0.028)],
                iron,
                6,
            )
        t.bar([(3.02, y - 0.005, 0.46), (3.02, y - 0.005, 0.21)], 0.03, 0.075, iron, (1, 0, 0))
    t.tube((3.02, -0.95, 0.44), (3.02, 0.95, 0.44), 0.043, iron, 14)
    for a, low in ((-2.70, 0.82), (-0.75, 0.80), (1.24, 0.80), (3.24, 0.82)):
        t.box((a - 0.02, a + 0.02), (-0.975, 0.975), (low, 1.19), DULL)
    # The well of the tank between the frames, with its riveted angle.
    t.box((-1.35, 1.9), (-0.54, 0.54), (0.80, 1.22), DULL.shaded(0.8), 0.02)
    with t.both_sides():
        t.box((-1.38, 1.93), (0.53, 0.60), (0.838, 0.852), CAST, 0.003)
        heads(
            t,
            [(-1.20 + 0.075 * k, 0.60, 0.880) for k in range(12)]
            + [(0.80 + 0.075 * k, 0.60, 0.880) for k in range(12)],
            (0, 1, 0),
            CAST.shaded(1.5),
            0.0115,
        )
        t.box((-1.38, 1.93), (0.585, 0.60), (0.850, 0.915), CAST, 0.003)


def tender_steps(t: Train) -> None:
    """Two worn iron steps on each side in front, their outer edges turned down."""
    out = T_SIDE
    with t.both_sides():
        for a, b, z, high in ((2.690, 3.345, 0.372, 0.495), (2.905, 3.345, 0.826, 0.930)):
            back = [(a, z - 0.008), (b, z - 0.008), (b, high), (a + 0.012, high), (a, high - 0.05)]
            t.sheet("side", back, (out, out + 0.012), CAST, bevel=0.003)
            tread = [
                (out + 0.008, z),
                (out + 0.214, z - 0.004),
                (out + 0.226, z - 0.012),
                (out + 0.232, z - 0.052),
                (out + 0.224, z - 0.053),
                (out + 0.216, z - 0.018),
                (out + 0.206, z - 0.013),
                (out + 0.008, z - 0.010),
            ]
            t.sheet("front", tread, (a - 0.01, b + 0.02), TREAD, edge=CAST)
            for u in (a + 0.03, b - 0.05):
                t.sheet(
                    "front",
                    [(out + 0.01, z - 0.008), (out + 0.18, z - 0.012), (out + 0.01, z - 0.09)],
                    (u, u + 0.012),
                    CAST,
                )
            n = 5 if b - a > 0.5 else 3
            heads(
                t,
                [
                    (a + 0.06 + (b - a - 0.14) * k / (n - 1), out + 0.012, high - 0.035)
                    for k in range(n)
                ],
                (0, 1, 0),
                CAST.shaded(1.6),
                0.0125,
            )
            with t.fine():
                for k in range(1, 9):
                    u = a + (b - a) * k / 9
                    t.box(
                        (u - 0.004, u + 0.004),
                        (out + 0.03, out + 0.19),
                        (z - 0.004, z + 0.0015),
                        TREAD.shaded(1.3),
                    )


# The tender's tank and what stands on it.


TANK_X = (-2.836, 3.122)
TANK_Y = 1.091
COVE = [
    (2.578, 0.0),
    (2.602, 0.003),
    (2.630, 0.010),
    (2.660, 0.022),
    (2.690, 0.041),
    (2.711, 0.058),
    (2.735, 0.078),
    (2.760, 0.097),
    (2.785, 0.112),
]
"""How far the top of the tank flares out at each height."""
LIP = COVE[-1]
NOSE = 0.280
"""The radius of the round its sides end in at their front top corners."""
COALING = 2.700
"""The floor the coal lies on."""
T_BEAM = -2.876
T_BEAM_Z = (0.812, 1.208)
BOARDS = 1.288
RAIL = Paint((38, 38, 42), "gloss")


def flare(h: float) -> float:
    """How far out of its side the tank stands at a height."""
    for (h0, o0), (h1, o1) in pairwise(COVE):
        if h0 <= h <= h1:
            return o0 + (o1 - o0) * (h - h0) / (h1 - h0)
    return 0.0 if h < COVE[0][0] else LIP[1]


def nose(h: float, inset: float = 0.0) -> float:
    """Where the tank's side ends in front at a height, `inset` in from its edge."""
    front, low = TANK_X[1], LIP[0] - NOSE
    up = max(0.0, h - low)
    r = NOSE - inset
    return front - NOSE + math.sqrt(max(0.0, r * r - up * up))


def incurved(
    u: tuple[float, float], v: tuple[float, float], cut: float, step: float
) -> Callable[[float], Outline]:
    """The rings of a panel whose corners are hollowed out by a quarter round between two small steps, for `lined`."""

    def ring(d: float) -> Outline:
        r = math.hypot(cut, step) + d
        c = cut + d
        s = math.sqrt(max(1e-6, r * r - c * c))
        a0 = math.atan2(s, c)
        quarter = [
            (
                -r * math.cos(a0 + (math.pi / 2 - 2 * a0) * k / 7),
                -r * math.sin(a0 + (math.pi / 2 - 2 * a0) * k / 7),
            )
            for k in range(8)
        ]
        corner = [(-c, -d), *quarter, (-d, -c)]
        out: Outline = []
        for (cu, su), (cv, sv), back in (
            ((u[1], 1), (v[1], 1), 0),
            ((u[1], 1), (v[0], -1), 1),
            ((u[0], -1), (v[0], -1), 0),
            ((u[0], -1), (v[1], 1), 1),
        ):
            line = [(cu + su * a, cv + sv * b) for a, b in corner]
            out += line[::-1] if back else line
        return out[::-1]

    return ring


PANEL = [(0.0, 0.012, WHITE), (0.012, 0.047, BLACK), (0.047, 0.060, WHITE)]


def tank(t: Train) -> None:
    """The long green tank, dark round a light panel lined in white, black and white with hollowed corners, its top flared
    out all round into a cove of light green between two white lines under a black lip."""
    (back, front), y = TANK_X, TANK_Y
    foot = T_FOOT
    heights = [foot, LIP[0] - NOSE, 2.545, *[h for h, _ in COVE]]
    rows = [(h, flare(h)) for h in heights]
    with t.both_sides():
        for (h0, o0), (h1, o1) in pairwise(rows):
            ring = [
                (nose(h0), y + o0, h0),
                (back - o0, y + o0, h0),
                (back - o1, y + o1, h1),
                (nose(h1), y + o1, h1),
            ]
            t.face(ring, BLACK if h0 > 2.71 else DARK, (0, 1, -0.3 if o1 > o0 else 0))
            # Within, it is black as far down as the round plate in front goes.
            if h1 > 2.46:
                end0, end1 = (back - o + 0.012 if h0 >= COALING - 0.02 else 2.0 for o in (o0, o1))
                ring = [
                    (nose(h0) - 0.001, y + o0 - 0.012, h0),
                    (end0, y + o0 - 0.012, h0),
                    (end1, y + o1 - 0.012, h1),
                    (nose(h1) - 0.001, y + o1 - 0.012, h1),
                ]
                t.face(ring, SMOKY, (0, -1, 0.3))
        # The light cove, rounded off in front.
        r = COVE[5][0] - COVE[0][0]
        cove = [2.578, 2.602, 2.630, 2.660, 2.685, 2.700, 2.711]

        def end(h: float, r: float = r) -> float:
            return 2.897 + math.sqrt(max(0.0, r * r - (h - 2.578) ** 2))

        for h0, h1 in pairwise(cove):
            o0, o1 = y + flare(h0) + 0.0009, y + flare(h1) + 0.0009
            t.face(
                [
                    (end(h0), o0, h0),
                    (back - o0 + y, o0, h0),
                    (back - o1 + y, o1, h1),
                    (end(h1), o1, h1),
                ],
                GREEN,
                (0, 1, -0.3),
            )
        # The black strip up the front edge and round the corner.
        edge = [
            foot,
            LIP[0] - NOSE,
            *[LIP[0] - NOSE + NOSE * math.sin(math.radians(a)) for a in range(10, 91, 10)],
        ]
        for h0, h1 in pairwise(edge):
            in0, in1 = (
                nose(h, 0.027) if h < LIP[0] - 0.029 else TANK_X[1] - NOSE for h in (h0, h1)
            )
            o0, o1 = y + flare(h0) + 0.0010, y + flare(h1) + 0.0010
            t.face(
                [(nose(h0), o0, h0), (in0, o0, h0), (in1, o1, h1), (nose(h1), o1, h1)],
                BLACK,
                (0, 1, -0.2),
            )
        with t.fine():
            # The white lines: along the foot and the top of the cove and round its end, and beside the front edge.
            path = [(back - flare(h) + 0.0, h) for h in (2.578,)] + [
                (3.0, 2.578),
                (end(2.584), 2.584),
            ]
            path += [(end(h), h) for h in (2.61, 2.64, 2.665, 2.685, 2.700, 2.708)] + [
                (2.86, 2.711),
                (back - flare(2.711), 2.711),
            ]
            for (x0, h0), (x1, h1) in pairwise(path):
                a, b = Vector((x0, 0, h0)), Vector((x1, 0, h1))
                along = (b - a).normalized()
                across = Vector((-along.z, 0, along.x)) * 0.0062
                ring = [
                    (p.x, y + flare(p.z) + 0.0024, p.z)
                    for p in (a - across, b - across, b + across, a + across)
                ]
                t.face(ring, WHITE, (0, 1, -0.2))
            t.lining(
                "left",
                y,
                [(front - 0.033, foot + 0.02), (front - 0.033, 2.50)],
                0.0095,
                WHITE,
                lift=0.0024,
            )
        with only_afar(t, DARK, 0.18):
            t.lining("left", y, [(back, 2.545), (3.0, 2.545)], 0.06, WHITE, lift=0.0004)
            t.lining(
                "left",
                y,
                [(front - 0.058, foot + 0.02), (front - 0.058, 2.50)],
                0.06,
                WHITE,
                lift=0.0004,
            )
    # The back, mitred at its corners.
    for (h0, o0), (h1, o1) in pairwise(rows):
        ring = [
            (back - o0, -y - o0, h0),
            (back - o0, y + o0, h0),
            (back - o1, y + o1, h1),
            (back - o1, -y - o1, h1),
        ]
        t.face(ring, BLACK if h0 > 2.71 else DARK, (-1, 0, -0.3 if o1 > o0 else 0))
        if h0 >= COALING - 0.02:
            ring = [(p[0] + 0.012, p[1], p[2]) for p in ring]
            t.face(ring, SMOKY, (1, 0, 0.3))
    for h0, h1 in pairwise([2.578, 2.602, 2.630, 2.660, 2.690, 2.711]):
        o0, o1 = flare(h0), flare(h1)
        t.face(
            [
                (back - o0 - 0.0009, -y - o0, h0),
                (back - o0 - 0.0009, y + o0, h0),
                (back - o1 - 0.0009, y + o1, h1),
                (back - o1 - 0.0009, -y - o1, h1),
            ],
            GREEN,
            (-1, 0, -0.3),
        )
    with t.fine():
        for h in (2.578, 2.711):
            o = flare(h)
            t.box((back - o - 0.0026, back - o), (-y - o, y + o), (h - 0.0062, h + 0.0062), WHITE)
    with only_afar(t, DARK, 0.18):
        t.face(
            [
                (back - 0.0004, -y, 2.515),
                (back - 0.0004, y, 2.515),
                (back - 0.0004, y, 2.575),
                (back - 0.0004, -y, 2.575),
            ],
            WHITE,
            (-1, 0, 0),
        )
    # The bead round its lip and down the front edges.
    high, out = LIP
    half = [(front, y - 0.004, foot + 0.01), (front, y - 0.004, high - NOSE)]
    half += [
        (nose(h), y + flare(h) - 0.006, h)
        for h in (high - NOSE + NOSE * math.sin(math.radians(a)) for a in range(12, 90, 11))
    ]
    half += [
        (front - NOSE - 0.03, y + out - 0.006, high),
        (1.0, y + out - 0.006, high),
        (-1.0, y + out - 0.006, high),
        (back - out + 0.006, y + out - 0.006, high),
    ]
    t.pipe([*half, *[(x, -v, h) for x, v, h in half[::-1]]], 0.0135, SMOKY, 8, 0)
    t.box((back + 0.004, front - 0.004), (-y + 0.004, y - 0.004), (foot - 0.004, foot + 0.02), DULL)
    ring = incurved((-2.636, 2.887), (1.352, 2.408), 0.100, 0.032)
    for s, name in ((-1, "right"), (1, "left")):
        with side(t, s):
            t.sheet("side", ring(0.05), (y - 0.001, y + 0.0004), GREEN)
        lined(t, name, s * y, ring, PANEL, DARK, 0.0022, share=1.0)
        for glyph, x, wide in (("G", -1.210, 0.90), ("N", 0.122, 0.88), ("R", 1.448, 0.86)):
            size = 0.188
            at = x if s < 0 else 0.244 - x
            block(t, name, s * y, (at + s * wide * size / 2, 1.796), size, glyph, GREEN)
    ring = incurved((-0.893, 0.893), (1.352, 2.408), 0.100, 0.032)
    t.sheet("front", ring(0.05), (back - 0.0004, back + 0.001), GREEN)
    lined(t, "back", back, ring, PANEL, DARK, 0.0022, share=1.0)
    with t.both_sides():
        # The stout bright rail to climb up by.
        x, out = 2.984, y + 0.052
        t.tube((x, out, 1.44), (x, out, 2.345), 0.0165, BRIGHT, 14)
        for h in (1.44, 2.345):
            t.ball((x, out, h), 0.028, BRIGHT, 14)
            t.turned(
                (x, y, h),
                (x, 9, h),
                [(0, 0.030), (0.008, 0.030), (0.012, 0.015), (0.045, 0.014)],
                BRIGHT,
                12,
            )


def rails(t: Train) -> None:
    """Three rails round the coal on upright straps, the topmost bent down to the lip in front."""
    y, back = 1.196, TANK_X[0] - 0.105
    high = LIP[0]
    section = (0.017, 0.038)
    for h, end in ((2.868, 2.292), (2.970, 2.172)):
        t.box(
            (back - section[0] / 2, back + section[0] / 2),
            (-y, y),
            (h - section[1] / 2, h + section[1] / 2),
            RAIL,
            0.005,
        )
        with t.both_sides():
            t.box(
                (back, end),
                (y - section[0] / 2, y + section[0] / 2),
                (h - section[1] / 2, h + section[1] / 2),
                RAIL,
                0.005,
            )
    h = 3.073
    t.box(
        (back - section[0] / 2, back + section[0] / 2),
        (-y, y),
        (h - section[1] / 2, h + section[1] / 2),
        RAIL,
        0.005,
    )
    with t.both_sides():
        path = [
            (back, y, h),
            (0.0, y, h),
            (1.90, y, h),
            (2.03, y, 3.058),
            (2.12, y, 3.008),
            (2.21, y, 2.930),
            (2.30, y, 2.850),
            (2.375, y, 2.802),
            (2.43, y, 2.792),
        ]
        t.bar(path, section[0], section[1], RAIL, (0, 0, 1))
        for x in (1.424, 0.494, -0.716, -1.766, -2.516):
            t.box(
                (x - 0.021, x + 0.021),
                (y - 0.021, y - 0.008),
                (high - 0.02, h + 0.012),
                RAIL,
                0.003,
            )
            with t.fine():
                t.rivets(
                    [(x, y + section[0] / 2, z) for z in (2.868, 2.970, h)],
                    (0, 1, 0),
                    RAIL.shaded(1.4),
                    0.010,
                )
        t.box((back + 0.008, back + 0.021), (0.38, 0.422), (high - 0.02, h + 0.012), RAIL, 0.003)
        with t.fine():
            t.rivets(
                [(back - section[0] / 2, 0.401, z) for z in (2.868, 2.970, h)],
                (-1, 0, 0),
                RAIL.shaded(1.4),
                0.010,
            )


def tank_top(t: Train) -> None:
    """The black floor of the coal space, the plate across behind it, the filler, two vents under cone hats, and in front the
    round plate down to the front sheet with the iron chest on it."""
    back, y = TANK_X[0], TANK_Y
    for a, b in pairwise([back, -1.85, -0.9, 0.0, 0.9, 1.95]):
        t.face(
            [
                (a, -y - 0.06, COALING),
                (b, -y - 0.06, COALING),
                (b, y + 0.06, COALING),
                (a, y + 0.06, COALING),
            ],
            TOPS,
            (0, 0, 1),
        )
    # The plate that keeps the coal off the filler.
    wall = [
        (-1.03, COALING),
        (1.03, COALING),
        (1.03, 3.02),
        (0.97, 3.08),
        (-0.97, 3.08),
        (-1.03, 3.02),
    ]
    t.sheet("front", wall, (-1.862, -1.846), SMOKY, edge=WORN)
    with t.fine():
        t.rivets(
            [(-1.862, v, COALING + 0.045) for v in (-0.96 + 0.16 * k for k in range(13))],
            (-1, 0, 0),
            SMOKY.shaded(1.4),
            0.011,
        )
    with t.both_sides():
        t.sheet("side", [(-2.16, COALING), (-1.862, COALING), (-1.862, 3.0)], (0.62, 0.632), TOPS)
        # A vent.
        x, v = 0.65, 0.945
        t.turned(
            (x, v, COALING),
            (x, v, 9),
            [(0, 0.098), (0.012, 0.098), (0.016, 0.062), (0.365, 0.060)],
            SMOKY,
            20,
            caps=False,
        )
        t.turned(
            (x, v, 3.050),
            (x, v, 9),
            [(0, 0.058), (0.004, 0.130), (0.012, 0.134), (0.130, 0.012), (0.140, 0)],
            SMOKY,
            24,
        )
        with t.fine():
            t.bolts(
                around((x, v, COALING + 0.012), (0, 0, 1), 0.080, 6),
                (0, 0, 1),
                SMOKY.shaded(1.4),
                0.010,
            )
    # The filler and its strapped lid.
    x, z = -2.430, COALING
    neck = [
        (0, 0.245),
        (0.014, 0.245),
        (0.016, 0.205),
        (0.085, 0.205),
        (0.088, 0.226),
        (0.112, 0.228),
        (0.128, 0.205),
        (0.138, 0.06),
        (0.138, 0),
    ]
    t.turned((x, 0, z), (x, 0, 9), neck, SMOKY, 32)
    with t.fine():
        t.bolts(
            around((x, 0, z + 0.014), (0, 0, 1), 0.225, 14), (0, 0, 1), SMOKY.shaded(1.4), 0.011
        )
        t.bar(
            [
                (x - 0.26, 0, z + 0.112),
                (x - 0.19, 0, z + 0.139),
                (x, 0, z + 0.145),
                (x + 0.19, 0, z + 0.139),
                (x + 0.265, 0, z + 0.112),
            ],
            0.05,
            0.010,
            WORN,
        )
        t.tube((x - 0.262, -0.055, z + 0.104), (x - 0.262, 0.055, z + 0.104), 0.016, SMOKY, 10)
        t.pipe(
            [(x + 0.262, 0, z + 0.11), (x + 0.285, 0, z + 0.07), (x + 0.275, 0, z + 0.03)],
            0.011,
            WORN,
            8,
            0.01,
        )
    # The plate that slopes to the front, arched across.

    def crest(v: float) -> float:
        return 2.572 - 0.075 * (abs(v) / 1.08) ** 3

    spots = [3.108, 3.06, 2.98, 2.86, 2.70, 2.50, 2.25, 1.95]
    across = [-1.082, -0.9, -0.6, -0.3, 0.0, 0.3, 0.6, 0.9, 1.082]

    def cover(x: float, v: float) -> tuple[float, float, float]:
        u = min(1.0, (3.108 - x) / 0.80)
        k = math.sqrt(1 - (1 - u) ** 2)
        return x, v, crest(v) + (COALING + 0.003 - crest(v)) * k

    for a, b in pairwise(spots):
        for v, w in pairwise(across):
            t.face([cover(a, v), cover(b, v), cover(b, w), cover(a, w)], SMOKY, (0.4, 0, 1))
    # The front sheet, a white line along its crest and two rows of rivets under it.
    face = 3.110
    sheet = [(-1.086, T_FOOT), (1.086, T_FOOT), *[(v, crest(v) + 0.004) for v in across[::-1]]]
    t.sheet(
        "front",
        sheet,
        (face - 0.012, face),
        DARK,
        [
            rounded(
                [(-0.300, BOARDS), (0.300, BOARDS), (0.300, 2.190), (-0.300, 2.190)],
                [0.001, 0.001, 0.07, 0.07],
                4,
            )
        ],
    )
    with t.fine():
        for v, w in pairwise(across):
            ring = [
                (face + 0.0016, v, crest(v) - 0.014),
                (face + 0.0016, w, crest(w) - 0.014),
                (face + 0.0016, w, crest(w) - 0.003),
                (face + 0.0016, v, crest(v) - 0.003),
            ]
            t.face(ring, WHITE, (1, 0, 0))
    heads(
        t,
        [(face, v, h) for h in (2.312, 2.268) for v in (-1.02 + 0.085 * k for k in range(25))],
        (1, 0, 0),
        DARK.shaded(1.5),
        0.0115,
    )
    heads(
        t,
        [(face, v, h) for v in (-0.40, 0.40) for h in (2.36, 2.42, 2.48)],
        (1, 0, 0),
        DARK.shaded(1.5),
        0.0115,
    )
    t.tube((3.09, 0.78, 2.50), (3.09, 0.78, 2.80), 0.009, SMOKY, 8)
    chest(t)
    fuel(t)
    lockers(t, face)


def chest(t: Train) -> None:
    """The black iron chest for tools, its front carried down to the slope, a knob on its lid."""
    (a, b), (c, d), low, high = (2.24, 2.82), (-1.03, -0.28), 2.60, 2.960
    t.box((a, b), (c, d), (low, high), SMOKY, 0.006, edge=SMOKY.shaded(1.5))
    lid = Paint((58, 57, 56), "iron")
    t.box((a - 0.012, b + 0.018), (c - 0.012, d + 0.012), (high, high + 0.018), lid, 0.005)
    with t.fine():
        t.turned(
            (b - 0.09, (c + d) / 2, high + 0.018),
            (b - 0.09, (c + d) / 2, 9),
            [
                (0, 0.016),
                (0.006, 0.013),
                (0.018, 0.012),
                (0.024, 0.024),
                (0.042, 0.024),
                (0.050, 0.012),
                (0.052, 0),
            ],
            WORN,
            14,
        )
        for v in (c + 0.12, d - 0.12):
            t.box(
                (a - 0.018, a + 0.10),
                (v - 0.022, v + 0.022),
                (high + 0.017, high + 0.023),
                GEAR,
                0.002,
            )
            t.tube(
                (a - 0.016, v - 0.03, high + 0.012),
                (a - 0.016, v + 0.03, high + 0.012),
                0.010,
                GEAR,
                8,
            )
        t.rivets(
            [(b, v, h) for v in (c + 0.03, d - 0.03) for h in (2.66, 2.74, 2.82, 2.90)],
            (1, 0, 0),
            SMOKY.shaded(1.4),
            0.009,
        )
        t.rivets(
            [(u, d, h) for u in (a + 0.03, b - 0.03) for h in (2.76, 2.84, 2.92)],
            (0, 1, 0),
            SMOKY.shaded(1.4),
            0.009,
        )


def fuel(t: Train) -> None:
    """The coal heaped between the rails, and what is left of it behind the door in front."""
    first, last, half = -1.80, 1.80, 1.03

    def top(x: float, y: float) -> float:
        along = (x - first) / (last - first)
        ridge = 0.40 * max(0.0, math.sin(math.pi * min(1.0, 0.16 + 0.80 * along))) ** 0.8
        rough = 0.07 * noise.noise(Vector((x * 2.4, y * 2.4, 7.1))) + 0.03 * noise.noise(
            Vector((x * 8, y * 8, 2.6))
        )
        heap = COALING + 0.06 + ridge * (1.0 - 0.66 * (abs(y) / half) ** 2.2) + rough
        return min(
            heap,
            COALING + 0.03 + 0.95 * min(half + 0.10 - abs(y), x - first + 0.16, last - x + 0.04),
        )

    t.coal((first, last), (-half, half), top, 5, (0.125, 0.240), spread=0.70, loose=0.5)
    rng = random.Random(12)
    for _ in range(14):
        x, y = rng.uniform(-1.4, 1.3), rng.uniform(-0.65, 0.65)
        t.lump((x, y, top(x, y) + 0.05), rng.uniform(0.10, 0.155), COAL.varied(rng, 0.3), rng)
    with t.fine():
        for _ in range(36):
            x, y = rng.uniform(first, last), rng.uniform(-half, half)
            t.lump((x, y, top(x, y) + 0.012), rng.uniform(0.02, 0.05), COAL.varied(rng, 0.35), rng)
        for _ in range(20):
            x, y = 1.80 + abs(rng.gauss(0.0, 0.22)), rng.uniform(-0.9, 0.95)
            if not (x > 2.2 and y < -0.24):
                t.lump(
                    (x, y, COALING + 0.012), rng.uniform(0.008, 0.026), COAL.varied(rng, 0.35), rng
                )
        for _ in range(16):
            x, y = 3.10 + abs(rng.gauss(0.0, 0.10)), rng.gauss(0.0, 0.16)
            t.lump((x, y, BOARDS + 0.006), rng.uniform(0.008, 0.024), COAL.varied(rng, 0.35), rng)

    def slope(x: float, y: float) -> float:
        return BOARDS + 0.03 + 0.95 * (3.12 - x) + 0.04 * noise.noise(Vector((x * 5, y * 5, 3.0)))

    t.coal((2.40, 3.12), (-0.29, 0.29), slope, 9, (0.09, 0.16), spread=0.72, loose=0.6)
    for y in (-0.31, 0.31):
        t.box((2.35, 3.10), (y - 0.006, y + 0.006), (BOARDS - 0.02, 2.24), NIGHT)
    t.box((2.35, 3.10), (-0.31, 0.31), (2.19, 2.24), NIGHT)
    t.box((2.33, 2.36), (-0.31, 0.31), (BOARDS - 0.02, 2.24), NIGHT)


def lockers(t: Train, face: float) -> None:
    """What the fireman finds in front: the moulding round the coal door with its iron slide pushed up, a green locker on each
    side, the brake's column with its cross handle, the water valves' handle and the boards he stands on."""
    ring = [
        (-0.300, BOARDS),
        (-0.300, 2.120),
        (-0.280, 2.170),
        (-0.230, 2.190),
        (0.230, 2.190),
        (0.280, 2.170),
        (0.300, 2.120),
        (0.300, BOARDS),
    ]
    t.bar([(face + 0.006, v, h) for v, h in ring], 0.034, 0.016, SMOKY, (1, 0, 0))
    t.box((face - 0.022, face - 0.012), (-0.305, 0.305), (1.86, 2.20), GEAR, 0.002)
    with t.fine():
        t.pipe(
            [
                (face - 0.012, -0.09, 1.92),
                (face + 0.03, -0.09, 1.92),
                (face + 0.03, 0.09, 1.92),
                (face - 0.012, 0.09, 1.92),
            ],
            0.010,
            WORN,
            8,
            0.02,
        )
        t.rivets(
            [(face - 0.012, v, 1.885) for v in (-0.24, -0.12, 0.12, 0.24)],
            (1, 0, 0),
            GEAR.shaded(1.4),
            0.009,
        )
    with t.both_sides():
        a, b, (c, d), high = face, 3.245, (0.385, 0.985), 2.030
        t.box((a, b), (c, d), (BOARDS - 0.03, high), DARK, 0.006, edge=BLACK)
        lid = [
            (a, high + 0.052),
            (b + 0.020, high + 0.010),
            (b + 0.020, high - 0.006),
            (a, high - 0.002),
        ]
        t.sheet("side", lid, (c - 0.014, d + 0.014), DARK, edge=BLACK, bevel=0.004)
        with t.fine():
            for v0, v1 in ((c + 0.03, d - 0.03),):
                frame = panel((v0, v1), (BOARDS + 0.03, high - 0.04), 0.03, 4)
                t.sheet("front", frame(0.0), (b, b + 0.0016), BLACK, [frame(0.010)])
                t.sheet("front", frame(0.010), (b, b + 0.0022), WHITE, [frame(0.019)])
            for h in (1.46, 1.84):
                t.box((b, b + 0.008), (d - 0.16, d - 0.01), (h - 0.018, h + 0.018), SMOKY, 0.002)
                t.rivets(
                    [(b + 0.008, v, h) for v in (d - 0.14, d - 0.09, d - 0.04)],
                    (1, 0, 0),
                    SMOKY.shaded(1.4),
                    0.007,
                )
            t.turned(
                (b, c + 0.09, 1.66),
                (9, c + 0.09, 1.66),
                [
                    (0, 0.024),
                    (0.005, 0.024),
                    (0.008, 0.010),
                    (0.022, 0.010),
                    (0.030, 0.021),
                    (0.044, 0.018),
                    (0.048, 0),
                ],
                BRASS,
                14,
            )
    for a, b in ((face, 3.355),):
        t.boards("top", (a, b), (-1.02, 1.02), (T_FOOT + 0.004, BOARDS), 3, FLOORING, seed=9)
    with t.both_sides():
        t.box((face, 3.342), (0.985, 1.082), (T_FOOT, T_FOOT + 0.02), TREAD.shaded(0.8), 0.003)
    x, y = 3.305, -0.425
    shaft = [
        (0.0, 0.055),
        (0.014, 0.055),
        (0.020, 0.036),
        (0.06, 0.028),
        (0.70, 0.024),
        (0.71, 0.034),
        (0.75, 0.037),
        (0.80, 0.030),
        (0.805, 0.018),
    ]
    t.turned((x, y, BOARDS), (x, y, 9), shaft, SMOKY, 18)
    t.tube((x, y, 2.06), (x, y, 2.285), 0.015, BRIGHT.shaded(0.85), 12)
    t.tube((x - 0.035, y - 0.165, 2.262), (x + 0.035, y + 0.165, 2.262), 0.012, WORN, 10)
    with t.fine():
        t.turned(
            (x, y, 2.238),
            (x, y, 9),
            [(0, 0.028), (0.045, 0.028), (0.055, 0.017), (0.068, 0.016), (0.073, 0)],
            WORN,
            14,
        )
        for s in (-1, 1):
            at = Vector((x + s * 0.035, y + s * 0.165, 2.262))
            t.turned(
                at,
                at + Vector((0, 0, 9)),
                [(-0.028, 0.013), (-0.02, 0.017), (0.065, 0.019), (0.092, 0.016), (0.10, 0)],
                WOOD,
                12,
            )
        t.turned(
            (x, 0.425, BOARDS),
            (x, 0.425, 9),
            [(0, 0.045), (0.012, 0.045), (0.018, 0.018), (0.50, 0.015)],
            SMOKY,
            14,
        )
        t.handwheel((x, 0.425, BOARDS + 0.52), (0, 0, 1), 0.082, WORN, 5)
    # The hinged plate over the gap, that slides on her floor.
    line = [(3.335, 1.303), (3.38, 1.316), (3.66, 1.330), (3.70, 1.326)]
    t.sheet(
        "side", [*line, *[(u, v - 0.007) for u, v in line[::-1]]], (-0.50, 0.50), TREAD, edge=GEAR
    )
    with t.fine():
        for k in range(15):
            v = -0.45 + 0.90 * k / 14
            for u in (3.44, 3.52, 3.60):
                h = 1.316 + 0.05 * (u - 3.38)
                t.box(
                    (u - 0.012, u + 0.012),
                    (v - 0.003, v + 0.003),
                    (h, h + 0.005),
                    TREAD.shaded(1.3),
                )
        for v in (-0.38, 0.0, 0.38):
            t.tube((3.345, v - 0.06, 1.308), (3.345, v + 0.06, 1.308), 0.010, WORN, 8)
    # Under the boards: the drag box, two short buffers and the hoses to her injectors.
    end = 3.342
    t.box((end - 0.03, end), (-0.975, 0.975), (0.80, T_FOOT), GEAR, 0.004)
    t.box((end - 0.01, end + 0.022), (-0.20, 0.20), (0.90, 1.12), GEAR.shaded(1.2), 0.005)
    with t.fine():
        t.box((end + 0.021, end + 0.024), (-0.12, 0.12), (0.965, 1.055), SOOT)
        t.bolts(
            [(end, s * u, h) for s in (-1, 1) for u in (0.36, 0.86) for h in (0.86, 1.16)],
            (1, 0, 0),
            GEAR.shaded(1.4),
            0.018,
        )
    with t.both_sides():
        t.pipe(
            curved(
                [
                    Vector(p)
                    for p in (
                        (2.5, 0.38, 0.86),
                        (2.75, 0.38, 0.72),
                        (3.05, 0.38, 0.63),
                        (3.25, 0.38, 0.62),
                    )
                ],
                4,
            ),
            0.033,
            SMOKY,
            14,
            0,
        )
        hose(
            t,
            [Vector((3.22, 0.38, 0.62)), Vector((3.28, 0.38, 0.62)), Vector((3.34, 0.38, 0.62))],
            0.036,
            RUBBER,
            0.036,
        )
        t.turned(
            (3.325, 0.38, 0.62),
            (9, 0.38, 0.62),
            [(0, 0.045), (0.03, 0.045), (0.034, 0.03), (0.042, 0.03)],
            BRASS,
            6,
        )


def tender_beam(t: Train) -> None:
    """The vermilion beam behind, edged in white, its brown ends, the buffers, the coupling and chains, the brake's green
    pipe with its hose, and three irons for lamps on the tank's back."""
    x, half, (z0, z1) = T_BEAM, 1.120, T_BEAM_Z
    t.box((x, x + 0.02), (-half, half), (z0, z1), VERMILION, 0.003, edge=BLACK)
    t.box(
        (x + 0.02, x + 0.13), (-half + 0.002, half - 0.002), (z0 + 0.002, z1 - 0.002), BLACK, 0.003
    )
    ring = panel((-half + 0.006, half - 0.006), (z0 + 0.006, z1 - 0.006), 0.006, 2)
    lined(
        t,
        "back",
        x,
        ring,
        [(0.0, 0.006, BLACK), (0.006, 0.019, WHITE), (0.019, 0.055, VERMILION)],
        VERMILION,
        0.0018,
        share=0.9,
    )
    with t.both_sides():
        t.sheet(
            "side",
            rect(x + 0.010, x + 0.122, z0 + 0.008, z1 - 0.008),
            (half - 0.004, half + 0.0006),
            BROWN,
        )
        buffer(t, x, 0.87, 1.035, -1)
        dull = VERMILION.shaded(0.9)
        t.rivets(
            [(x, y, h) for y in (0.36, 0.62, 1.06) for h in (z0 + 0.045, z1 - 0.045)],
            (-1, 0, 0),
            dull,
            0.0175,
        )
        chain(t, x, 0.285, z0 + 0.018, -1)
        lamp_iron(t, TANK_X[0] - 0.012, 0.935, 2.315, 1, 0.150, SMOKY)
    red(
        t,
        notched((x + 0.022, x + 0.110), (z0 + 0.022, z1 - 0.022), 0.012),
        half + 0.0006,
        closed=True,
    )
    lamp_iron(t, TANK_X[0] - 0.012, 0.0, 2.315, 1, 0.150, SMOKY)
    plate = rounded([(-0.13, 0.93), (0.13, 0.93), (0.13, 1.14), (-0.13, 1.14)], 0.03, 3)
    t.sheet("front", plate, (x - 0.012, x), VERMILION.shaded(0.94), bevel=0.004)
    with t.fine():
        for y in (-0.1, 0.1):
            for h in (0.96, 1.11):
                nut(t, (x - 0.012, y, h), (-1, 0, 0), VERMILION.shaded(0.8), 0.016)
    screw_coupling(t, x - 0.012, 1.035, -1, WORN.shaded(0.72), WORN.shaded(1.1))
    out, y = x - 0.042, 0.135
    t.tube((out, y, 1.21), (out, y, 1.800), 0.036, GREEN, 18)
    t.tube((out, y, 0.70), (out, y, 1.21), 0.039, VERMILION, 18)
    for h in (0.88, 1.17):
        t.box((x - 0.010, x), (y - 0.08, y + 0.08), (h - 0.018, h + 0.018), VERMILION, 0.003)
        t.turned(
            (out, y, h - 0.022),
            (out, y, 9),
            [(0, 0.045), (0.003, 0.050), (0.041, 0.050), (0.044, 0.045)],
            VERMILION,
            18,
        )
    t.pipe(
        curved(
            [
                Vector(p)
                for p in (
                    (out, y, 0.71),
                    (out, y, 0.66),
                    (x + 0.03, y, 0.60),
                    (x + 0.20, y - 0.02, 0.58),
                    (x + 0.7, y - 0.05, 0.62),
                )
            ],
            4,
        ),
        0.034,
        SMOKY,
        14,
        0,
    )
    # A brass union on its top turns the hose over.
    top = Vector((out, y, 1.800))
    t.turned(
        top - Vector((0, 0, 0.03)),
        top + Vector((0, 0, 9)),
        [(0, 0.044), (0.02, 0.046), (0.05, 0.046), (0.058, 0.036)],
        BRASS,
        6,
    )
    t.pipe(
        curved(
            [
                top,
                top + Vector((0, 0, 0.045)),
                top + Vector((0, -0.035, 0.085)),
                top + Vector((0, -0.085, 0.062)),
                top + Vector((0, -0.10, 0.02)),
            ],
            4,
        ),
        0.030,
        BRASS,
        14,
        0,
    )
    line = [
        (out, y - 0.100, 1.815),
        (out - 0.005, y - 0.150, 1.70),
        (out - 0.010, y - 0.235, 1.56),
        (out - 0.010, y - 0.262, 1.44),
        (out - 0.005, y - 0.215, 1.335),
        (out, y - 0.140, 1.300),
        (out, y - 0.085, 1.306),
    ]
    hose(t, curved([Vector(p) for p in line], 4), 0.037, RUBBER, 0.036)
    t.box((x - 0.06, x), (y - 0.115, y - 0.065), (T_BEAM_Z[1] - 0.05, 1.33), VERMILION, 0.004)
    t.turned(
        (out, y - 0.05, 1.306),
        (out, -9, 1.306),
        [(0, 0.030), (0.03, 0.030), (0.034, 0.046), (0.07, 0.046), (0.075, 0.035)],
        VERMILION,
        14,
    )


def engine() -> Train:
    t = Train()
    wheels(t)
    frames(t)
    bogie(t)
    guards(t)
    motion(t)
    valve_gear(t)
    brakes(t)
    feeds(t)
    running_plate(t)
    splashers(t)
    boiler(t)
    smokebox(t)
    chimney(t)
    trumpet(t)
    cab(t)
    backhead(t)
    driver_gear(t)
    front_sides(t)
    front_end(t)
    rear_frame(t)
    t.grime(0.25, 1.0, soot=0.12, chimney=CHIMNEY)
    t.drop_hidden(20.0)
    return t


if "eng_stirling" in REST[1:] or len(REST) < 2:
    engine().save("eng_stirling")


def tender() -> Train:
    t = Train()
    tender_wheels(t)
    tender_frames(t)
    tender_brakes(t)
    tender_steps(t)
    tank(t)
    rails(t)
    tank_top(t)
    tender_beam(t)
    t.grime(0.25, 1.0)
    t.drop_hidden(20.0)
    return t


if "tnd_stirling" in REST[1:] or len(REST) < 2:
    tender().save("tnd_stirling")
