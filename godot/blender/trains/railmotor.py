"""The Great Western Railway's steam railmotor No. 25 as she stood at Stourport in 1905: a long wooden coach that carries her
own engine, chocolate below and cream above.

Shapes, sizes and colours are the old game's drawing's (`Railmotor` in `trains.py`), measured off two postcards of her at
Stourport. Her engine is laid out after the workshop's drawings printed with a talk on these cars at Swindon in 1906: the
bogie in elevation and plan, the section through the boiler and the arrangement of the valve gear, all to scale. How it all
looks, and what hangs under the floor and on her ends, is from photographs of the preserved No. 93. x is forward from her
middle, towards the engine, y to her left and z up from the rails.
"""

import math
import sys
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from itertools import pairwise, product
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_kit import (
    COAL,
    COPPER,
    REST,
    Outline,
    Paint,
    Point,
    Train,
    arc,
    around,
    curved,
    half_round,
    patches,
    rect,
    rounded,
    spaced,
)
from train_parts import (
    cup,
    dial,
    glass,
    heads,
    hose,
    nut,
    only_afar,
    screw_coupling,
    shovel,
    side,
    valve,
)

BROWN = Paint((116, 69, 44), "gloss")
"""The railway's chocolate."""
CREAM = Paint((250, 238, 206), "gloss")
GOLD = Paint((240, 196, 98))
LINE = Paint((206, 158, 84))
"""The gold lines round her panels."""
SASH = Paint((124, 56, 36), "gloss")
"""Mahogany in varnish: the frames of her windows."""
WHITE = Paint((240, 237, 226))
ROOF = Paint((186, 184, 178), "matte")
"""White lead, greyed by two years of soot."""
LEAD = Paint((206, 204, 198), "matte")
SOOTY = Paint((92, 90, 88), "matte")
SOOT = Paint((20, 19, 19), "matte")
IRON = Paint((42, 41, 44))
"""The black of everything below her floor."""
BLACK = Paint((34, 34, 37), "gloss")
GEAR = Paint((58, 56, 58), "iron")
FORGED = Paint((86, 84, 84), "iron")
DARK = Paint((28, 27, 28), "matte")
DIM = Paint((44, 43, 44), "matte")
ROD = Paint((170, 170, 168))
"""Bright steel out of the oil rag."""
MILLED = Paint((126, 126, 126))
WHEEL = Paint((74, 71, 72))
TREAD = Paint((150, 146, 142), "iron")
TYRE = Paint((112, 109, 108), "iron")
COVER = Paint((168, 170, 172), "metal")
BRASS = Paint((236, 188, 94), "metal")
OILY = Paint((132, 108, 66), "metal")
BOILER = Paint((44, 47, 54), "gloss")
LAGGING = Paint((166, 154, 130), "matte")
RED = Paint((190, 40, 32), "gloss")
GREEN = Paint((54, 92, 62))
WINDOW = Paint((96, 108, 116), "window")
PANE = Paint((120, 132, 138), "glass")
HOSE = Paint((40, 38, 38), "matte")
INNER = Paint((196, 190, 172))
"""The boards inside the engine's room, painted stone."""
OAKEN = Paint((176, 124, 74))
FLOOR = Paint((112, 92, 72), "matte")
RATTAN = Paint((186, 152, 96), "matte")
LAMP = Paint((250, 236, 196), "glass")
TAIL = Paint((214, 36, 26), "glass")

W = 1.305
"""How far out her sides stand."""
FOOT, WAIST, BELT = 1.224, 1.821, 2.072
"""The foot of her panels, the line between their two rows and the foot of her windows."""
EAVE, CROWN = 3.047, 3.765
REACH = 1.36
"""How far out her roof goes."""
BENT = (7.9, 3.65)
"""From where along it the roof falls to its ends, and how low."""
SIDE, END, FACET = 8.708, 9.068, 0.406
"""How far along her sides end and the middle wall of an end stands, and how wide that is to each side."""
SLANT = (math.hypot(END - SIDE, W - FACET), math.degrees(math.atan2(END - SIDE, W - FACET)))
"""How wide the walls beside it are, and how far they are turned."""
SALOON = 3.906
"""Where the saloon begins: from there back her walls are cream round the windows."""
WINDOWS = (
    (1.269, 2.478),
    (-0.125, 1.011),
    (-1.486, -0.32),
    (-2.43, -1.645),
    (-3.385, -2.62),
    (-4.582, -3.549),
    (-5.916, -4.766),
    (-7.314, -6.153),
)
GLASS, LIGHTS = (2.135, 2.785), (2.87, 3.022)
ROOM = ((6.849, 7.331), (4.824, 6.334))
"""The windows of the engine's room."""
LEAVES = ((3.479, 3.882), (2.948, 3.307))
"""The two leaves of the luggage door."""
CREW = ((7.675, 8.284), (-8.54, -7.668))
PLAIN = (
    (8.308, 8.597),
    (7.337, 7.654),
    (6.346, 6.838),
    (4.385, 4.809),
    (3.93, 4.349),
    (-7.649, -7.337),
)
"""The cream panels between them all."""
SEAMS = (7.664, 5.579, 3.906, 2.713, -0.222, -2.525, -4.674, -6.035, -7.336)
"""Where the panels under the windows are parted."""
SILLS, HEAD = (2.32, 2.1), 3.03
"""The sills of her ends' windows, at the engine and at the other end, and their head."""

FRONT, REAR = 7.163, 4.725
WHEEL_R = 0.54
MIDDLE = 5.944
"""The boiler's middle, halfway between the wheels."""
THROW, ANGLE = 0.203, 200.0
"""How far out her crank pins are, and where the right side's stands."""
CYLINDER = (1.005, 0.514, 0.21)
"""How far out a cylinder is, how high, and how big its cover is round."""
BLOCK = (7.766, 8.389)
TRUCK, AXLE, TRUCK_R = -6.27, 1.219, 0.546
STACK = 5.944


def _turn_under(p: Vector) -> Point:
    """Her sides turn in below the waist, towards the foot."""
    if p.z >= WAIST:
        return p
    deep = 0.042 * min(1.0, (WAIST - p.z) / (WAIST - FOOT)) ** 2
    share = max(0.0, min(1.0, (abs(p.y) - 0.6) / (W - 0.6)))
    return (p.x, p.y - math.copysign(deep * share, p.y), p.z)


def _turned(
    t: Train, line: Sequence[tuple[float, float]], a: Point, b: Point, paint: Paint, sides: int = 14
) -> None:
    """A round part turned between two points, open at its ends where its line does not reach the axis."""
    t.turned(a, b, line, paint, sides, caps=False)


@contextmanager
def _wall_of(t: Train, k: int) -> Iterator[None]:
    """What is drawn in here on a wall that faces forward at 0, its middle at 0, stands on the front's middle wall or on the one
    beside it to the left (1) or the right (-1)."""
    if k == 0:
        with t.moved(END):
            yield
    else:
        with t.moved((END + SIDE) / 2, k * (FACET + W) / 2, 0.0, k * SLANT[1]):
            yield


def _meet(a: Vector, p: float, b: Vector, q: float, up: float) -> Vector:
    """Where two rods meet, one so long from `a` and one so long from `b`: the higher place or the lower."""
    way = b - a
    d = way.length
    along = (p * p - q * q + d * d) / (2 * d)
    high = math.sqrt(max(0.0, p * p - along * along))
    side_ = Vector((-way.y, way.x)) / d * high
    spots = [a + way / d * along + side_, a + way / d * along - side_]
    return max(spots, key=lambda s: s.y * up)


def engine_wheels(t: Train) -> None:
    """Her four coupled wheels with the coupling rods between their pins."""
    paint = WHEEL
    for x, pin in ((FRONT, 0.09), (REAR, 0.25)):
        t.wheels(
            x,
            WHEEL_R,
            paint,
            12,
            TREAD,
            TYRE,
            spoke=(0.062, 0.046),
            boss=0.125,
            crank=THROW,
            angle=ANGLE,
            pin=pin,
            sides=48,
            thick=0.06,
            flare=0.008,
        )
    for s in (-1, 1):
        a = math.radians(ANGLE + (0 if s < 0 else 90))
        u, z = THROW * math.cos(a), WHEEL_R + THROW * math.sin(a)
        with side(t, s):
            _rod(
                t, (REAR + u, z), (FRONT + u, z), 0.862, 0.048, 0.072, (0.085, 0.085), slight=False
            )
            t.tube((FRONT + u, 0.9, z), (FRONT + u, 0.925, z), 0.05, ROD, 16)


def _rod(
    t: Train,
    a: tuple[float, float],
    b: tuple[float, float],
    y: float,
    thick: float,
    high: float,
    eyes: tuple[float, float],
    oiled: bool = True,
    slight: bool = True,
) -> None:
    """A rod of I section on the left side between two pins (x, z), with a round eye at each end under an oil cup. A slight
    one is left out from afar, where it would only glitter, and a stouter one looks duller there."""
    one, two = Vector(a), Vector(b)
    lean = math.degrees(math.atan2(two.y - one.y, two.x - one.x))
    long = (two - one).length
    with t.moved(one.x, 0.0, one.y, -lean, "Y"):
        with t.fine() if slight else t.faint(IRON, 0.45):
            t.box((0.0, long), (y + 0.006, y + thick - 0.006), (-high / 2, high / 2), ROD, 0.005)
            for u, r in ((0.0, eyes[0]), (long, eyes[1])):
                _turned(
                    t,
                    [(0.0, 0.0), (0.0, r), (thick, r), (thick, 0.0)],
                    (u, y, 0),
                    (u, 9, 0),
                    ROD,
                    20,
                )
        with t.fine():
            groove = [(eyes[0] + 0.03, -high * 0.27), (long - eyes[1] - 0.03, -high * 0.27)]
            groove += [(long - eyes[1] - 0.03, high * 0.27), (eyes[0] + 0.03, high * 0.27)]
            t.face([(u, y + thick - 0.0052, v) for u, v in groove], MILLED, (0, 1, 0))
            for u, r in ((0.0, eyes[0]), (long, eyes[1])):
                _turned(
                    t,
                    [(0.0, r * 0.62), (0.008, r * 0.62), (0.01, 0.0)],
                    (u, y + thick, 0),
                    (u, 9, 0),
                    ROD.shaded(0.86),
                    14,
                )
    if oiled:
        with t.fine():
            for p, r in ((one, eyes[0]), (two, eyes[1])):
                cup(t, (p.x, y + thick / 2, p.y + r), 0.75, OILY)


def motion(t: Train) -> None:
    """The motion on both sides, set out by the drawing's lengths from where each side's crank stands: Walschaerts gear with
    all of it in sight, the crosshead between its two bars and the motion plate that carries it all."""
    for s in (-1, 1):
        angle = ANGLE + (0 if s < 0 else 90)
        with side(t, s):
            _driven(t, angle)
            _bars(t)


def _driven(t: Train, angle: float) -> None:
    """What moves on the left side with the crank at an angle."""
    turn, high = math.radians(angle), CYLINDER[1]
    pin = Vector((REAR + THROW * math.cos(turn), WHEEL_R + THROW * math.sin(turn)))
    head = Vector((pin.x + math.sqrt(2.21**2 - (pin.y - high) ** 2), high))
    small = Vector(
        (
            REAR + 0.0825 * math.cos(turn + math.pi / 2),
            WHEEL_R + 0.0825 * math.sin(turn + math.pi / 2),
        )
    )
    pivot = Vector((6.692, 0.707))
    tail = _meet(small, 1.968, pivot, 0.185, -1.0)
    foot = Vector((head.x + 0.531, 0.222))
    block = Vector((pivot.x + 0.771, 0.713))
    spindle = block + (block - foot) * (0.08 / (block.y - foot.y))

    _big_end(t, pin, head)
    back = Vector((small.x - pin.x, small.y - pin.y))
    with t.moved(pin.x, 0.0, pin.y, -math.degrees(math.atan2(back.y, back.x)), "Y"):
        arm = [*arc(0.0, 0.0, 0.062, 90, 270, 8), *arc(back.length, 0.0, 0.045, -90, 90, 8)]
        with t.fine():
            t.sheet("side", arm, (1.062, 1.108), ROD, bevel=0.004)
    with t.fine():
        t.tube((small.x, 1.1, small.y), (small.x, 1.178, small.y), 0.026, ROD, 12)
    _rod(t, tuple(small), tuple(tail), 1.128, 0.044, 0.05, (0.055, 0.045))

    down = (tail - pivot).normalized()
    up = Vector((-down.y, down.x))
    lean = math.degrees(math.atan2(up.y, up.x)) - 8.0
    with t.fine(), t.moved(pivot.x, 0.0, pivot.y, -lean, "Y"):
        outer = [(0.045 - 0.35 * v * v, v) for v in (-0.17, -0.1, 0.0, 0.1, 0.17)]
        inner = [(-0.045 - 0.35 * v * v, v) for v in (0.17, 0.1, 0.0, -0.1, -0.17)]
        slot = [(0.018 - 0.35 * v * v, v) for v in (-0.135, -0.07, 0.0, 0.07, 0.135)]
        slot += [(-0.018 - 0.35 * v * v, v) for v in (0.135, 0.07, 0.0, -0.07, -0.135)]
        for near, far in ((1.076, 1.096), (1.144, 1.164)):
            t.sheet("side", [*outer, *inner], (near, far), ROD, holes=[slot], bevel=0.003)
        for v in (-0.155, 0.155):
            t.box(
                (-0.35 * v * v - 0.04, -0.35 * v * v + 0.04),
                (1.09, 1.15),
                (v - 0.014, v + 0.014),
                ROD,
                0.004,
            )
        t.box((-0.03, 0.03), (1.096, 1.144), (-0.035, 0.035), MILLED, 0.004)
    with t.fine():
        for y0, y1 in ((1.056, 1.076), (1.164, 1.214)):
            _turned(
                t,
                [(0.0, 0.03), (0.0, 0.052), (y1 - y0, 0.05), (y1 - y0, 0.0)],
                (pivot.x, y0, pivot.y),
                (pivot.x, 9, pivot.y),
                ROD,
                16,
            )

    _rod(t, tuple(pivot), tuple(block), 1.098, 0.044, 0.056, (0.05, 0.044), False)
    lifted = Vector((6.882, 0.71))
    arm = Vector((6.88, 0.236))
    _rod(t, tuple(arm), tuple(lifted), 1.15, 0.022, 0.044, (0.036, 0.036), False)
    _rod(t, tuple(foot), tuple(spindle), 1.066, 0.03, 0.044, (0.036, 0.034), False)
    _rod(t, (head.x, 0.243), tuple(foot), 1.034, 0.03, 0.044, (0.036, 0.036), False)
    with t.fine():
        t.tube((block.x, 1.05, block.y), (block.x, 1.152, block.y), 0.018, MILLED, 10)
        t.tube((foot.x, 1.03, foot.y), (foot.x, 1.106, foot.y), 0.017, MILLED, 10)
        for p, y in (
            (foot, 1.106),
            (block, 1.152),
            (lifted, 1.172),
            (arm, 1.172),
            (tail, 1.172),
            (small, 1.178),
        ):
            nut(t, (p.x, y, p.y), (0, 1, 0), ROD, 0.017)

    y = CYLINDER[0]
    with t.fine():
        t.box(
            (spindle.x - 0.038, spindle.x + 0.038),
            (y - 0.032, y + 0.06),
            (0.752, 0.834),
            ROD,
            0.008,
        )
        t.tube((spindle.x - 0.03, y, 0.793), (BLOCK[0] - 0.03, y, 0.793), 0.016, ROD, 10)
        t.tube((spindle.x - 0.42, y, 0.793), (spindle.x - 0.03, y, 0.793), 0.022, ROD, 10)
        cup(t, (spindle.x, y, 0.834), 0.8, OILY)
    _crosshead(t, head)


def _big_end(t: Train, pin: Vector, head: Vector) -> None:
    """The connecting rod with the strap of its big end, the cotters that tighten it and its oil cups."""
    lean = math.degrees(math.atan2(head.y - pin.y, head.x - pin.x))
    y0, y1 = 0.978, 1.034
    with t.moved(pin.x, 0.0, pin.y, -lean, "Y"):
        with t.faint(IRON, 0.45):
            web = [(0.1, -0.052), (2.12, -0.036), (2.12, 0.036), (0.1, 0.052)]
            t.sheet("side", web, (y0 + 0.008, y1 - 0.008), ROD, bevel=0.004)
            strap = rounded(
                [(-0.1, -0.082), (0.15, -0.082), (0.15, 0.082), (-0.1, 0.082)],
                [0.03, 0.01, 0.01, 0.03],
                3,
            )
            t.sheet("side", strap, (y0 - 0.004, y1 + 0.006), ROD, bevel=0.006)
        with t.fine():
            _turned(
                t,
                [(0.0, 0.0), (0.0, 0.055), (0.066, 0.055), (0.066, 0.0)],
                (2.21, y0 - 0.005, 0),
                (2.21, 9, 0),
                ROD,
                18,
            )
        with t.fine():
            groove = [(0.2, -0.027), (2.08, -0.018), (2.08, 0.018), (0.2, 0.027)]
            t.face([(u, y1 - 0.0072, v) for u, v in groove], MILLED, (0, 1, 0))
            t.box((0.085, 0.112), (y0 + 0.012, y1 - 0.012), (-0.13, 0.12), ROD.shaded(0.9), 0.003)
            nut(t, (0.098, (y0 + y1) / 2, -0.13), (0, 0, -1), FORGED, 0.018)
            for u in (0.03, 0.132):
                nut(t, (u, y1 + 0.006, 0.0 if u > 0.1 else 0.066), (0, 1, 0), FORGED, 0.013)
    _turned(
        t,
        [(0.0, 0.0), (0.0, 0.058), (0.02, 0.058), (0.024, 0.0)],
        (pin.x, y1 + 0.004, pin.y),
        (pin.x, 9, pin.y),
        ROD.shaded(0.92),
        16,
    )
    with t.fine():
        cup(t, (pin.x, (y0 + y1) / 2, pin.y + 0.082), 1.0, OILY)


def _crosshead(t: Train, head: Vector) -> None:
    """The crosshead at a place between its bars, with the piston's rod in it and below it the arm that swings the lever."""
    y, z = CYLINDER[0], CYLINDER[1]
    x = head.x
    slipper = [
        (x - 0.14, 0.632),
        (x + 0.14, 0.632),
        (x + 0.14, 0.6),
        (x + 0.075, 0.585),
        (x + 0.075, 0.443),
    ]
    slipper += [
        (x + 0.14, 0.428),
        (x + 0.14, 0.396),
        (x - 0.14, 0.396),
        (x - 0.14, 0.428),
        (x - 0.075, 0.443),
    ]
    slipper += [(x - 0.075, 0.585), (x - 0.14, 0.6)]
    with t.faint(IRON, 0.45):
        t.sheet("side", slipper, (y - 0.046, y + 0.036), ROD.shaded(0.92), bevel=0.006)
    with t.fine():
        t.tube((x, y - 0.06, z), (x, y + 0.058, z), 0.045, ROD, 16)
        t.tube((x + 0.07, y, z), (x + 0.15, y, z), 0.052, ROD, 16)
        t.tube((x + 0.14, y, z), (BLOCK[0] - 0.03, y, z), 0.0286, ROD, 14)
        t.box((x - 0.025, x + 0.025), (1.03, 1.05), (0.225, 0.42), ROD, 0.004)
        nut(t, (x, y + 0.058, z), (0, 1, 0), FORGED, 0.026)
        cup(t, (x, y, 0.632), 0.6, OILY)
        for u in (-0.1, 0.1):
            nut(t, (x + u, y + 0.036, 0.413), (0, 1, 0), FORGED, 0.01)


def _bars(t: Train) -> None:
    """The two slide bars, the cast motion plate they end in, the shaft that reverses her and the guide of the valve's
    spindle."""
    y = CYLINDER[0]
    for low, high in ((0.637, 0.676), (0.352, 0.391)):
        with t.fine():
            t.box((6.55, BLOCK[0] + 0.01), (y - 0.044, y + 0.044), (low, high), ROD, 0.005)
            for x in (6.6, 7.7):
                nut(t, (x, y, high), (0, 0, 1), FORGED, 0.018)
            if low > 0.5:
                for x in (6.95, 7.35):
                    cup(t, (x, y, high), 0.7, OILY)
    plate = [
        (0.66, 0.3),
        (0.72, 0.21),
        (1.0, 0.2),
        (1.09, 0.26),
        (1.09, 0.36),
        (1.0, 0.38),
        (0.93, 0.345),
        (0.86, 0.36),
        (0.82, 0.44),
    ]
    plate += [
        (0.82, 0.58),
        (0.86, 0.665),
        (0.93, 0.685),
        (1.0, 0.68),
        (1.06, 0.7),
        (1.06, 0.8),
        (1.21, 0.82),
        (1.21, 0.9),
        (1.0, 0.93),
        (0.66, 0.88),
    ]
    with t.both_sides():
        t.sheet("front", plate, (6.522, 6.548), IRON, bevel=0.004)
        t.box((6.43, 6.64), (0.655, 0.68), (0.26, 0.9), IRON, 0.004)
        t.box((6.5, 6.57), (0.7, 1.2), (0.9, 0.918), IRON, 0.004)
        t.box((6.5, 6.7), (1.176, 1.214), (0.64, 0.86), IRON, 0.008)
        with t.fine():
            for z in (0.36, 0.5, 0.64, 0.78, 0.86):
                heads(t, [(x, 0.68, z) for x in (6.46, 6.61)], (0, 1, 0), IRON.shaded(1.2), 0.015)
            for z in (0.67, 0.83):
                nut(t, (6.55, 1.214, z), (0, 1, 0), FORGED, 0.014)
    t.tube((6.612, 0.6, 0.235), (6.612, 1.19, 0.235), 0.032, FORGED, 14)
    t.bar([(6.612, 1.13, 0.235), (6.88, 1.13, 0.236)], 0.036, 0.062, FORGED, (0, 0, 1))
    _turned(
        t,
        [(0.0, 0.0), (0.0, 0.055), (0.08, 0.055), (0.08, 0.0)],
        (6.612, 1.09, 0.235),
        (6.612, 9, 0.235),
        FORGED,
        16,
    )
    t.box((7.25, 7.37), (y - 0.1, y + 0.035), (0.67, 0.69), IRON, 0.004)
    t.box((7.28, 7.34), (y - 0.03, y + 0.03), (0.68, 0.76), IRON)
    t.box((7.245, 7.375), (y - 0.04, y + 0.04), (0.756, 0.832), FORGED, 0.008)
    with t.fine():
        cup(t, (7.31, y, 0.832), 0.8, OILY)


def cylinders(t: Train) -> None:
    """Her cylinders in their black casings, each under its steam chest, with bright covers and what drains them."""
    y, z, r = CYLINDER
    back, front = BLOCK
    casing = [
        (0.7, 0.36),
        (0.74, 0.3),
        (0.92, 0.284),
        (1.05, 0.287),
        (1.16, 0.32),
        (1.25, 0.4),
        (1.284, 0.51),
    ]
    casing += [(1.278, 0.735), (1.2, 0.845), (1.06, 0.93), (0.76, 0.93), (0.7, 0.88)]
    for s in (1, -1):
        with side(t, s):
            t.sheet("front", casing, (back, front), IRON.shaded(1.1), bevel=0.012)
            _turned(
                t,
                [(0.0, 0.0), (0.0, r + 0.012), (0.022, r + 0.012), (0.022, 0.0)],
                (back - 0.022, y, z),
                (9, y, z),
                IRON,
                28,
            )
            cover = [
                (0.0, r + 0.014),
                (0.02, r + 0.014),
                (0.026, r),
                (0.034, r * 0.94),
                (0.036, 0.05),
                (0.04, 0.0),
            ]
            _turned(t, cover, (front, y, z), (front + 9, y, z), COVER, 36)
            _turned(
                t,
                [(0.0, 0.05), (0.03, 0.045), (0.032, 0.0)],
                (back - 0.022, y, z),
                (back - 9, y, z),
                FORGED,
                14,
            )
            _turned(
                t,
                [(0.0, 0.044), (0.045, 0.04), (0.047, 0.0)],
                (back - 0.0, y, 0.793),
                (back - 9, y, 0.793),
                FORGED,
                14,
            )
            with t.fine():
                nut(t, (front + 0.038, y, z), (1, 0, 0), ROD, 0.03)
                for x in (back + 0.01, front - 0.01):
                    ring = [(p * 1.0, q) for p, q in casing]
                    t.bar(
                        [(x, p + 0.001, q) for p, q in ring[3:9]],
                        0.02,
                        0.006,
                        IRON.shaded(1.35),
                        (0, 0.7, 0.7),
                    )
                for x in (back + 0.06, (back + front) / 2, front - 0.06):
                    heads(t, [(x, 1.281, 0.7), (x, 1.283, 0.53)], (0, 1, 0), ROD.shaded(0.8), 0.011)
                    heads(t, [(x, 1.235, 0.8)], (0, 0.8, 0.6), ROD.shaded(0.8), 0.011)
                for x in (back + 0.07, front - 0.07):
                    t.tube((x, y, 0.29), (x, y, 0.235), 0.018, OILY, 10)
                    t.box((x - 0.022, x + 0.022), (y - 0.03, y + 0.03), (0.236, 0.262), OILY, 0.005)
                    t.pipe(
                        [(x, y, 0.24), (x, y, 0.19), (x + 0.12, y - 0.06, 0.13)],
                        0.011,
                        COPPER,
                        8,
                        0.03,
                    )
                    t.bar(
                        [(x, y + 0.036, 0.25), (x + 0.045, y + 0.036, 0.195)],
                        0.018,
                        0.01,
                        FORGED,
                        (0, 1, 0),
                    )
                t.tube(
                    (back + 0.115, y + 0.036, 0.195),
                    (front - 0.025, y + 0.036, 0.195),
                    0.009,
                    FORGED,
                    8,
                )
                t.turned(
                    (front + 0.012, 1.0, 0.8),
                    (9, 1.0, 0.8),
                    [(0.0, 0.03), (0.06, 0.03), (0.065, 0.0)],
                    OILY,
                    10,
                )
                _turned(
                    t,
                    [(0.0, 0.034), (0.05, 0.034), (0.056, 0.02), (0.08, 0.018), (0.083, 0.0)],
                    (front + 0.05, 1.0, 0.8),
                    (front + 0.05, 1.0, 9),
                    OILY,
                    12,
                )


def engine_frame(t: Train) -> None:
    """The bogie's plate frames, the riveted plate across its front with her engine's oval plate, the springs that carry the
    coach on it, the cross girders below them and the scroll irons they hang from the coach by."""
    line = [
        (3.98, 0.93),
        (3.98, 0.5),
        (4.35, 0.5),
        (4.4, 0.36),
        (5.06, 0.36),
        (5.12, 0.46),
        (6.76, 0.46),
        (6.82, 0.36),
        (7.5, 0.36),
        (7.56, 0.3),
        (8.4, 0.3),
    ]
    line += [(8.4, 0.77), (7.72, 0.8), (7.5, 1.0), (4.4, 1.0), (4.25, 0.93)]
    with t.both_sides():
        t.sheet("side", line, (0.624, 0.65), IRON)
        for x in (FRONT, REAR):
            t.box((x - 0.15, x + 0.15), (0.56, 0.66), (0.33, 0.74), GEAR)
        t.box((8.39, 8.42), (0.64, 0.7), (0.29, 0.77), IRON)
        guard = [(8.44, 0.36), (8.54, 0.36), (8.53, 0.2), (8.57, 0.06), (8.49, 0.06), (8.45, 0.2)]
        t.sheet("side", guard, (0.71, 0.74), IRON.shaded(1.2), bevel=0.004)
        with t.fine():
            shoe = [
                *arc(FRONT, WHEEL_R, WHEEL_R + 0.055, -42, -12, 7),
                *arc(FRONT, WHEEL_R, WHEEL_R + 0.004, -12, -42, 7),
            ]
            t.sheet("side", shoe, (0.7, 0.79), GEAR.shaded(1.3), bevel=0.004)
            t.bar(
                [(FRONT + 0.6, 0.745, 0.42), (FRONT + 0.52, 0.745, 0.2)],
                0.022,
                0.05,
                FORGED,
                (0, 1, 0),
            )
            t.pipe(
                [(8.05, 0.76, 0.86), (7.86, 0.76, 0.6), (7.78, 0.75, 0.2), (7.72, 0.745, 0.07)],
                0.015,
                GEAR,
                8,
                0.1,
            )
    for x in (4.2, 6.75, 8.0):
        t.box((x - 0.02, x + 0.02), (-0.63, 0.63), (0.45, 0.9), DARK)
    t.box((8.4, 8.424), (-0.79, 0.79), (0.285, 0.775), IRON.shaded(1.08), 0.004)
    with t.fine():
        for z in (0.5, 0.6):
            heads(
                t,
                [(8.424, p.x, z) for p in spaced((-0.6, 0), (0.6, 0), 0.1)],
                (1, 0, 0),
                IRON.shaded(1.3),
                0.0165,
            )
        for y in (-0.72, 0.72):
            heads(
                t,
                [(8.424, y, z) for z in (0.34, 0.44, 0.54, 0.64, 0.73)],
                (1, 0, 0),
                IRON.shaded(1.3),
                0.0165,
            )
        oval = [
            (0.085 * math.cos(a), 0.4 + 0.055 * math.sin(a))
            for a in (math.tau * k / 24 for k in range(24))
        ]
        t.sheet("front", oval, (8.424, 8.431), BRASS)
        inside = [(p * 0.88, 0.4 + (q - 0.4) * 0.84) for p, q in oval]
        t.face([(8.4318, p, q) for p, q in inside], RED.shaded(0.8), (1, 0, 0))
        t.lettering("G.W.R.", "front", 8.432, (0.0, 0.418), 0.026, BRASS, "block", curves=0)
        t.lettering("SWINDON", "front", 8.432, (0.0, 0.383), 0.018, BRASS, "block", curves=0)
    for x in (MIDDLE - 0.4445, MIDDLE + 0.4445):
        beam = [
            (-1.27, 0.2),
            (-0.86, 0.19),
            (-0.5, 0.25),
            (0.5, 0.25),
            (0.86, 0.19),
            (1.27, 0.2),
            (1.27, 0.3),
            (0.86, 0.295),
            (0.5, 0.345),
            (-0.5, 0.345),
            (-0.86, 0.295),
            (-1.27, 0.3),
        ]
        t.sheet("front", beam, (x - 0.045, x + 0.045), IRON, bevel=0.008)
        with t.both_sides():
            t.tube((x, 0.759, 0.3), (x, 0.759, 0.62), 0.021, FORGED, 10)
            t.tube((x, 0.759, 0.63), (x, 0.759, 0.93), 0.05, DARK, 10)
            _turned(
                t,
                [(0.0, 0.0), (0.0, 0.07), (0.03, 0.07), (0.03, 0.0)],
                (x, 0.759, 0.6),
                (x, 0.759, 9),
                IRON,
                16,
            )
            with t.fine():
                t.coil((x, 0.759, 0.64), (x, 0.759, 0.92), 0.054, 6, 0.0135, FORGED)
                for z in (0.2, 0.15):
                    nut(t, (x, 0.759, z + 0.03), (0, 0, -1), FORGED, 0.032)
            loop = [
                (1.12, 1.15),
                (1.22, 1.165),
                (1.286, 1.12),
                (1.292, 1.03),
                (1.292, 0.58),
                (1.274, 0.5),
                (1.24, 0.42),
                (1.228, 0.35),
                (1.228, 0.3),
            ]
            t.pipe([(x, y, z) for y, z in curved(loop, 3)], 0.035, IRON.shaded(1.05), 10, 0.0)
            _turned(
                t,
                [(0.0, 0.0), (0.0, 0.05), (0.01, 0.056), (0.13, 0.056), (0.14, 0.05), (0.14, 0.0)],
                (x, 1.228, 0.18),
                (x, 1.228, 9),
                IRON.shaded(1.15),
                16,
            )
            with t.fine():
                nut(t, (x, 1.228, 0.18), (0, 0, -1), FORGED, 0.03)
                t.tube((x - 0.075, 1.228, 0.25), (x + 0.075, 1.228, 0.25), 0.014, FORGED, 8)


def trailing_bogie(t: Train) -> None:
    """The bogie under her other end: solid wheels between frames of a deep riveted plate, an axle guard at each wheel with its
    box, and the leaf springs slung below them."""
    for a in (-AXLE, AXLE):
        t.wheels(TRUCK + a, TRUCK_R, WHEEL, 0, TREAD, TYRE, boss=0.12, sides=44, thick=0.06)
    with t.moved(TRUCK):
        for s, name in ((1, "left"), (-1, "right")):
            with side(t, s):
                _bogie_side(t)
            with t.fine():
                for a in (-AXLE, AXLE):
                    t.lettering(
                        "GWR",
                        name,
                        s * 1.146,
                        (a, 0.53),
                        0.034,
                        GEAR.shaded(1.5),
                        "block",
                        depth=0.003,
                        curves=0,
                    )
        for x in (-0.3, 0.3):
            t.box((x - 0.05, x + 0.05), (-1.0, 1.0), (0.5, 0.86), DARK)
        for x in (-1.72, 1.72):
            t.box((x - 0.035, x + 0.035), (-1.02, 1.02), (0.62, 0.84), IRON, 0.008)
        t.box((-0.2, 0.2), (-1.05, 1.05), (0.84, 0.97), DARK)


def _bogie_side(t: Train) -> None:
    y = 1.0
    plate = [
        (-1.8, 0.92),
        (-1.8, 0.62),
        (-1.56, 0.58),
        (-0.96, 0.58),
        (-0.86, 0.5),
        (0.86, 0.5),
        (0.96, 0.58),
        (1.56, 0.58),
        (1.8, 0.62),
        (1.8, 0.92),
    ]
    dusty = IRON.shaded(1.25)
    t.sheet("side", plate, (y, y + 0.02), dusty, bevel=0.003)
    with t.fine():
        t.box((-1.8, 1.8), (y, y + 0.05), (0.905, 0.92), dusty, 0.003)
        t.box((-0.86, 0.86), (y, y + 0.045), (0.5, 0.514), dusty, 0.003)
        rows = [(p.x, 0.55) for p in spaced((-0.78, 0), (0.78, 0), 0.12)]
        rows += [(p.x, 0.87) for p in spaced((-1.72, 0), (1.72, 0), 0.132)]
        rows += [(x, z) for x in (-0.42, -0.34, 0.34, 0.42) for z in (0.63, 0.71, 0.79)]
        rows += [(x, z) for x in (-0.8, 0.8) for z in (0.62, 0.7, 0.78)]
        heads(t, [(x, y + 0.02, z) for x, z in rows], (0, 1, 0), dusty.shaded(1.2), 0.014)
        for x in (-0.38, 0.38):
            t.box((x - 0.1, x + 0.1), (y + 0.02, y + 0.03), (0.58, 0.85), dusty, 0.003)
    for a in (-AXLE, AXLE):
        with t.moved(a):
            guard = [
                (-0.2, 0.9),
                (-0.2, 0.5),
                (-0.17, 0.34),
                (-0.105, 0.34),
                (-0.105, 0.72),
                (0.105, 0.72),
                (0.105, 0.34),
                (0.17, 0.34),
                (0.2, 0.5),
                (0.2, 0.9),
            ]
            t.sheet("side", guard, (y + 0.018, y + 0.04), IRON, bevel=0.003)
            t.box((-0.1, 0.1), (y - 0.02, y + 0.13), (0.42, 0.68), GEAR, 0.012)
            t.box((-0.21, 0.21), (y + 0.012, y + 0.05), (0.315, 0.345), IRON, 0.004)
            with t.fine():
                lid = rounded([(-0.085, 0.44), (0.085, 0.44), (0.085, 0.6), (-0.085, 0.6)], 0.03, 3)
                t.sheet("side", lid, (y + 0.13, y + 0.146), GEAR.shaded(1.15), bevel=0.005)
                t.tube((-0.05, y + 0.14, 0.61), (0.05, y + 0.14, 0.61), 0.012, FORGED, 8)
                for x in (-0.15, 0.15):
                    heads(
                        t,
                        [(x, y + 0.04, z) for z in (0.42, 0.5, 0.58, 0.66, 0.74, 0.82)],
                        (0, 1, 0),
                        IRON.shaded(1.35),
                        0.013,
                    )
                    nut(t, (x, y + 0.03, 0.315), (0, 0, -1), FORGED, 0.017)
            _slung_spring(t, y)
    t.tube((-1.0, y + 0.03, 0.33), (1.0, y + 0.03, 0.33), 0.013, GEAR, 6)


def _slung_spring(t: Train, y: float) -> None:
    """A leaf spring slung under an axle box from two links."""
    reach = 0.46
    leaves = 7
    for k in range(leaves):
        half = reach * (1 - 0.72 * k / leaves)
        line = []
        for i in range(9):
            u = -half + 2 * half * i / 8
            line.append(
                (u, y + 0.03, 0.205 + 0.0115 * (leaves - k) + 0.085 * (u / reach) ** 2 - 0.02)
            )
        t.bar(line, 0.075, 0.0105, GEAR if k % 2 else GEAR.shaded(1.3), (0, 0.001, 1))
    t.box((-0.04, 0.04), (y - 0.015, y + 0.075), (0.18, 0.315), GEAR, 0.006)
    for x in (-reach, reach):
        t.bar(
            [(x, y + 0.03, 0.35), (x + (0.02 if x > 0 else -0.02), y + 0.03, 0.6)],
            0.022,
            0.05,
            GEAR,
            (0, 1, 0),
        )
        with t.fine():
            nut(t, (x, y + 0.055, 0.35), (0, 1, 0), FORGED, 0.018)
            t.box((x - 0.05, x + 0.05), (y + 0.02, y + 0.07), (0.59, 0.64), IRON, 0.006)


def underframe(t: Train) -> None:
    """The iron frame of the coach: sole bars with their rivets, the bent beams at both ends, the truss rods over their posts,
    the water tank, the gas cylinders and the steps."""
    t.box((-8.66, 8.66), (-1.21, 1.21), (1.17, 1.222), DARK)
    for s in (1, -1):
        with side(t, s):
            t.box((-SIDE, SIDE), (1.2, 1.256), (0.968, 1.222), IRON, 0.003)
            with t.fine():
                t.box((-SIDE, SIDE), (1.19, 1.296), (0.956, 0.97), IRON.shaded(1.15), 0.003)
                bright = IRON.shaded(1.5)
                heads(
                    t,
                    [(p.x, 1.256, 1.19) for p in spaced((-8.6, 0), (8.6, 0), 0.245)],
                    (0, 1, 0),
                    bright,
                    0.009,
                )
                for x in (-8.5, -7.3, -4.9, -3.6, -1.9, -0.1, 1.05, 2.2, 4.1, 5.5, 6.39, 7.4, 8.5):
                    heads(
                        t,
                        [(x + u, 1.256, z) for u in (-0.045, 0.045) for z in (1.02, 1.08, 1.14)],
                        (0, 1, 0),
                        bright,
                        0.0125,
                    )
                for x in (-6.27, 2.75, 5.0, 6.9):
                    t.box(
                        (x - 0.012, x + 0.012), (1.25, 1.285), (0.97, 1.2), IRON.shaded(1.2), 0.003
                    )
            line = [
                (2.65, 1.08, 0.955),
                (0.42, 1.08, 0.62),
                (-0.8, 1.08, 0.62),
                (-3.0, 1.08, 0.955),
            ]
            t.bar(line, 0.02, 0.04, DARK, (0, 1, 0))
            with t.fine():
                t.bar(line, 0.028, 0.05, IRON.shaded(1.2), (0, 1, 0))
            for x in (0.42, -0.8):
                t.tube((x, 1.08, 0.64), (x, 1.08, 0.97), 0.022, IRON.shaded(1.15), 8)
                with t.fine():
                    t.box(
                        (x - 0.06, x + 0.06), (1.03, 1.13), (0.602, 0.65), IRON.shaded(1.25), 0.006
                    )
                    nut(t, (x, 1.08, 0.602), (0, 0, -1), FORGED, 0.018)
                    t.box(
                        (x - 0.08, x + 0.08), (1.02, 1.14), (0.945, 0.96), IRON.shaded(1.2), 0.004
                    )
            gas = [
                (0.0, 0.0),
                (0.012, 0.1),
                (0.05, 0.165),
                (0.1, 0.19),
                (1.7, 0.19),
                (1.75, 0.165),
                (1.788, 0.1),
                (1.8, 0.0),
            ]
            _turned(t, gas, (-3.05, 0.78, 0.74), (9, 0.78, 0.74), IRON.shaded(1.2), 20)
            with t.fine():
                for x in (-2.75, -1.6):
                    _turned(
                        t,
                        [(0.0, 0.191), (0.002, 0.196), (0.05, 0.196), (0.052, 0.191)],
                        (x, 0.78, 0.74),
                        (9, 0.78, 0.74),
                        FORGED,
                        20,
                    )
            _steps(t)
    t.box((0.0, 2.0), (-0.95, 0.95), (0.41, 0.945), IRON.shaded(1.15), 0.012)
    with t.both_sides(), t.fine():
        shade = IRON.shaded(1.45)
        for z in (0.445, 0.91):
            heads(
                t,
                [(p.x, 0.95, z) for p in spaced((0.05, 0), (1.95, 0), 0.075)],
                (0, 1, 0),
                shade,
                0.0085,
            )
        for x in (0.03, 0.68, 1.33, 1.97):
            heads(
                t,
                [(x, 0.95, z) for z in (0.52, 0.595, 0.67, 0.745, 0.82)],
                (0, 1, 0),
                shade,
                0.0085,
            )
        t.tube((2.0, 0.5, 0.5), (2.35, 0.5, 0.5), 0.03, OILY, 12)
        t.pipe([(2.35, 0.5, 0.5), (3.0, 0.5, 0.47), (3.7, 0.45, 0.6)], 0.022, HOSE, 8, 0.1)
    for x, r in ((3.15, 0.26), (-3.9, 0.2)):
        t.tube((x, 0.0, 0.55), (x, 0.0, 1.17), r, DARK, 18)
    t.tube((-5.2, 0.0, 0.72), (4.0, 0.0, 0.72), 0.024, DIM, 6)


def _steps(t: Train) -> None:
    """The footboards by her doors: planks on irons by the luggage door and the engine's room, and a stirrup of two treads by
    the driver's door at the other end."""
    wood = Paint((92, 80, 66), "matte")
    for a, b, out in ((2.93, 3.93, 1.4), (7.74, 8.22, 1.36)):
        t.box((a, b), (1.25, out), (0.962, 0.985), wood, 0.004)
        with t.fine():
            for x in (a + 0.03, b - 0.03):
                t.box((x - 0.02, x + 0.02), (1.24, out), (0.985, 1.04), IRON.shaded(1.2), 0.004)
            for x in (a + 0.15, b - 0.15):
                t.bar(
                    [(x, 1.22, 0.95), (x, out - 0.03, 0.957)],
                    0.04,
                    0.012,
                    IRON.shaded(1.2),
                    (0, 0, 1),
                )
    with t.moved(-8.104):
        for z, out in ((0.5, 1.37), (0.79, 1.34)):
            t.box((-0.2, 0.2), (out - 0.2, out), (z - 0.022, z), wood, 0.004)
        for x in (-0.2, 0.2):
            t.bar(
                [(x, 1.24, 1.05), (x, 1.31, 0.94), (x, 1.36, 0.5)],
                0.045,
                0.014,
                IRON.shaded(1.2),
                (1, 0, 0),
            )
            with t.fine():
                t.bar([(x, 1.17, 0.48), (x, 1.37, 0.48)], 0.04, 0.012, IRON.shaded(1.2), (0, 0, 1))


def drawgear(t: Train, rear: bool) -> None:
    """An end's beam, bent like the walls over it, and what stands on it: the buffers with their broad heads, the screw
    coupling, the brake pipe with its hose and the steps for the shunter. Drawn as the front's."""
    low, high = 0.95, 1.225
    for k in (0, 1, -1):
        wide = FACET if k == 0 else SLANT[0] / 2
        with _wall_of(t, k):
            t.box((-0.03, 0.006), (-wide - 0.002, wide + 0.002), (low, high), IRON.shaded(1.08))
            with t.fine():
                bright = IRON.shaded(1.55)
                if k == 0:
                    spots = [
                        (0.006, y, z) for y in (-0.36, -0.28, 0.28, 0.36) for z in (1.0, 1.08, 1.17)
                    ]
                    t.box((0.004, 0.022), (-0.17, 0.17), (0.965, 1.165), IRON.shaded(1.15), 0.006)
                    for y, z in product((-0.13, 0.13), (1.0, 1.13)):
                        nut(t, (0.022, y, z), (1, 0, 0), FORGED, 0.018)
                else:
                    spots = [
                        (0.006, k * y, z)
                        for y in (-0.41, -0.3, 0.33, 0.42)
                        for z in (1.0, 1.08, 1.17)
                    ]
                heads(t, spots, (1, 0, 0), bright, 0.0125)
    with t.both_sides():
        _buffer(t)
        with t.fine():
            iron = [(END - 0.1, 0.62, 0.97), (END - 0.05, 0.72, 0.8), (END + 0.02, 0.98, 0.4)]
            t.bar(iron, 0.05, 0.014, IRON.shaded(1.2), (1, 0, 0))
            t.box((END - 0.1, END + 0.12), (0.84, 1.13), (0.375, 0.393), IRON.shaded(1.2), 0.004)
            t.box((END - 0.1, END - 0.086), (0.84, 1.13), (0.39, 0.45), IRON.shaded(1.2), 0.003)
    screw_coupling(t, END + 0.02, 1.054, 1, GEAR, FORGED, hung=False)
    top = 1.98 if not rear else 1.83
    y = -0.2
    t.pipe(
        [
            (END + 0.07, y, 0.9),
            (END + 0.07, y, top - 0.06),
            (END + 0.085, y + 0.02, top),
            (END + 0.13, y + 0.06, top),
        ],
        0.03,
        BLACK,
        10,
        0.06,
    )
    line = [
        (END + 0.13, y + 0.06, top),
        (END + 0.21, y + 0.13, top - 0.09),
        (END + 0.25, y + 0.16, top - 0.35),
        (END + 0.2, y + 0.12, top - 0.62),
        (END + 0.1, y + 0.05, top - 0.72),
    ]
    hose(t, [tuple(p) for p in curved(line, 4)], 0.034, HOSE, 0.03, GEAR)
    with t.fine():
        for z in (1.3, 1.62, 1.86):
            if z < top - 0.08:
                t.box(
                    (END, END + 0.1), (y - 0.045, y + 0.045), (z - 0.016, z + 0.016), BLACK, 0.004
                )
        _turned(
            t,
            [(0.0, 0.0), (0.0, 0.045), (0.05, 0.045), (0.06, 0.03), (0.06, 0.0)],
            (END + 0.07, y, 0.98),
            (END + 0.07, y, 9),
            GEAR,
            12,
        )


def _buffer(t: Train) -> None:
    """The left buffer of the front: a tapered casting on a square foot with a tread on top, and a broad oval head."""
    y, z, x = 0.87, 1.054, END - 0.17
    with t.moved((END + SIDE) / 2, (FACET + W) / 2, 0.0, SLANT[1]):
        t.box((0.004, 0.03), (-0.17, 0.2), (z - 0.15, z + 0.15), IRON.shaded(1.15), 0.01)
        with t.fine():
            for a, b in product((-0.13, 0.16), (-0.11, 0.11)):
                nut(t, (0.03, a, z + b), (1, 0, 0), FORGED, 0.02)
    body = [
        (0.0, 0.0),
        (0.0, 0.135),
        (0.12, 0.118),
        (0.4, 0.092),
        (0.42, 0.105),
        (0.47, 0.105),
        (0.475, 0.06),
        (0.475, 0.0),
    ]
    _turned(t, body, (x, y, z), (9.9, y, z), IRON.shaded(1.12), 20)
    t.box(
        (x + 0.12, x + 0.32), (y - 0.075, y + 0.075), (z + 0.07, z + 0.118), IRON.shaded(1.2), 0.006
    )
    t.tube((x + 0.46, y, z), (9.61, y, z), 0.045, ROD.shaded(0.8), 14)
    oval = []
    for k in range(28):
        a = math.tau * k / 28
        c, d = math.cos(a), math.sin(a)
        oval.append(
            (
                y + 0.205 * math.copysign(abs(c) ** 0.8, c),
                z + 0.15 * math.copysign(abs(d) ** 0.8, d),
            )
        )
    inner = [(y + (p - y) * 0.93, z + (q - z) * 0.93) for p, q in oval]
    face = IRON.shaded(1.75)
    for i in range(28):
        j = (i + 1) % 28
        (a, b), (c, d) = oval[i], oval[j]
        (e, f), (g, h) = inner[i], inner[j]
        away = (0.0, (a + c) / 2 - y, (b + d) / 2 - z)
        t.face([(9.6, a, b), (9.6, c, d), (9.635, c, d), (9.635, a, b)], IRON.shaded(1.2), away)
        t.face([(9.635, a, b), (9.635, c, d), (9.648, g, h), (9.648, e, f)], face, (1, 0, 0))
    t.face([(9.648, p, q) for p, q in inner], face, (1, 0, 0))
    t.face([(9.6, p, q) for p, q in oval], IRON, (-1, 0, 0))
    with t.fine():
        for i in range(2):
            t.box(
                (x + 0.125, x + 0.315),
                (y - 0.06 + 0.07 * i, y - 0.01 + 0.07 * i),
                (z + 0.118, z + 0.121),
                IRON.shaded(1.5),
            )


def _roof_over(y: float, x: float = 0.0) -> float:
    """How high the outside of her roof is so far out from its middle, at a place along her."""
    start, low = BENT
    bend = max(0.0, (abs(x) - start) / (END + 0.05 - start))
    crown = CROWN - (CROWN - low) * bend**2
    share = min(1.0, abs(y) / REACH)
    return EAVE + (crown - EAVE) * (1 - share**2.4) ** 0.59


def _cut(line: Sequence[tuple[float, float]], step: float = 0.13, closed: bool = True) -> Outline:
    """A line on a face with more points on its upright stretches, for the turn under to bend."""
    cut: Outline = []
    for (a, b), (c, d) in pairwise([*line, line[0]] if closed else line):
        n = max(1, math.ceil(abs(d - b) / step)) if min(b, d) < WAIST else 1
        cut += [(a + (c - a) * i / n, b + (d - b) * i / n) for i in range(n)]
    return cut if closed else [*cut, line[-1]]


def _panel(
    t: Train,
    name: str,
    at: float,
    u: tuple[float, float],
    v: tuple[float, float],
    paint: Paint,
    corner: float = 0.05,
    fill: Paint | None = None,
    gold: Paint | None = LINE,
) -> None:
    """A panel with rounded corners inside its bead, with a gold line along the inside of that."""
    way = {"left": (0, 1, 0), "right": (0, -1, 0), "front": (1, 0, 0)}[name]
    place = (lambda p, q, w: (p, w, q)) if name != "front" else (lambda p, q, w: (w, p, q))
    sign = -1 if name == "right" else 1
    line = rounded([(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])], corner, 4)
    if fill:
        t.face([place(p, q, at + sign * 0.001) for p, q in line], fill, way)
    with t.fine():
        ring = _cut(line)
        t.moulding(name, at, ring, half_round(0.028, 0.011), paint)
        if gold:
            t.moulding(name, at + sign * 0.0014, ring, [(0.017, 0.0), (0.026, 0.0)], gold)


def _opening(
    t: Train, u: tuple[float, float], v: tuple[float, float], deep: float, paint: Paint
) -> None:
    """The four sides of a window through the left wall."""
    (a, b), (low, high) = u, v
    t.face([(a, W, low), (b, W, low), (b, W - deep, low), (a, W - deep, low)], paint, (0, 0, 1))
    t.face(
        [(a, W, high), (b, W, high), (b, W - deep, high), (a, W - deep, high)], paint, (0, 0, -1)
    )
    for x, way in ((a, 1), (b, -1)):
        t.face(
            [(x, W, low), (x, W - deep, low), (x, W - deep, high), (x, W, high)], paint, (way, 0, 0)
        )


def _light(
    t: Train,
    u: tuple[float, float],
    v: tuple[float, float],
    around: Paint,
    post: float = 0.036,
    corner: float = 0.045,
) -> None:
    """A window in the left wall: the pane, its mahogany frame with rounded corners and the bead round the opening."""
    (a, b), (low, high) = u, v
    t.face(
        [(a, W - 0.03, low), (b, W - 0.03, low), (b, W - 0.03, high), (a, W - 0.03, high)],
        WINDOW,
        (0, 1, 0),
    )
    with t.fine():
        inner = rounded(
            [
                (a + post, low + post),
                (b - post, low + post),
                (b - post, high - post),
                (a + post, high - post),
            ],
            corner,
            4,
        )
        t.sheet("side", rect(a, b, low, high), (W - 0.042, W - 0.016), SASH, holes=[inner])
        loop = rounded(
            [
                (a - 0.004, low - 0.004),
                (b + 0.004, low - 0.004),
                (b + 0.004, high + 0.004),
                (a - 0.004, high + 0.004),
            ],
            corner + 0.02,
            4,
        )
        t.moulding("left", W, loop, half_round(0.03, 0.014), around)
        for x, z, p, q in ((a, low, 1, 1), (b, low, -1, 1), (b, high, -1, -1), (a, high, 1, -1)):
            r = corner + 0.012
            spots = [
                (x, z),
                *(
                    (x + p * (r - r * math.sin(c)), z + q * (r - r * math.cos(c)))
                    for c in (math.pi / 2 * i / 4 for i in range(5))
                ),
            ]
            t.face([(u_, W + 0.0004, w) for u_, w in spots], around, (0, 1, 0))


def body_side(t: Train, s: int) -> None:
    """A side: two rows of chocolate panels under the windows, over them the engine's room behind louvres between cream panels,
    the luggage door and the eight windows of the saloon, all cream round them, each under a pair of ventilators."""
    lit = [(a, b, *GLASS) for a, b in WINDOWS]
    room = [(a, b, 2.125, 2.768) for a, b in ROOM]
    leaves = [(a + 0.04, b - 0.04, 2.14, 2.745) for a, b in LEAVES]
    crew = [(7.762, 8.198, 2.16, 2.86), (-8.327, -7.881, 2.16, 2.86)]
    open_door = s > 0
    ways = [(CREW[0][0], CREW[0][1], FOOT, 3.0)] if open_door else []
    ahead = [*room, *(crew[:1] if not open_door else []), *ways]
    inner = W - 0.075
    with side(t, s):
        cuts = [FOOT + (WAIST - FOOT) * k / 4 for k in range(5)]
        with t.bent(_turn_under):
            for low, high in pairwise(cuts):
                for a, b in (
                    ((-SIDE, CREW[0][0]), (CREW[0][1], SIDE)) if open_door else ((-SIDE, SIDE),)
                ):
                    t.wall("left", W, (a, b), (low, high), BROWN, (), (99.0, 99.0))
        lows = [(a, b, FOOT - 1, 3.0) for a, b, *_ in ways]
        t.wall("left", W, (-SIDE, SIDE), (WAIST, BELT), BROWN, lows, (99.0, 99.0))
        t.wall("left", W, (SALOON, SIDE), (BELT, EAVE), BROWN, ahead, (99.0, 99.0))
        t.wall(
            "left", W, (-SIDE, SALOON), (BELT, EAVE), CREAM, [*lit, *leaves, crew[1]], (99.0, 99.0)
        )
        t.wall("right", inner, (3.95, SIDE), (FOOT, EAVE), INNER, ahead, (99.0, 99.0))
        t.wall(
            "right",
            inner,
            (-SIDE, 3.88),
            (FOOT, EAVE),
            OAKEN,
            [*lit, *leaves, crew[1]],
            (99.0, 99.0),
        )

        with t.bent(_turn_under):
            for b, a in pairwise((SIDE, *SEAMS, -SIDE)):
                if open_door and b == SIDE:
                    a = CREW[0][1]
                _panel(
                    t,
                    "left",
                    W,
                    (a + 0.03, b - 0.03),
                    (FOOT + 0.03, WAIST - 0.018),
                    BROWN.shaded(1.06),
                )
                _panel(
                    t,
                    "left",
                    W,
                    (a + 0.03, b - 0.03),
                    (WAIST + 0.018, BELT - 0.03),
                    BROWN.shaded(1.06),
                )
        for a, b in PLAIN:
            wide = (a + 0.022, b - 0.022)
            _panel(
                t,
                "left",
                W,
                wide,
                (BELT + 0.028, 3.02),
                BROWN.shaded(1.06) if a > SALOON else CREAM,
                0.05,
                CREAM,
                GOLD if a > SALOON else LINE,
            )
        for u in WINDOWS:
            _opening(t, u, GLASS, 0.075, CREAM.shaded(0.85))
            _light(t, u, GLASS, CREAM)
            _ventilators(t, *u)
        for u in ROOM:
            _opening(t, u, (2.125, 2.768), 0.075, SASH.shaded(0.8))
            _room_window(t, *u)
        for k, u in enumerate(LEAVES):
            _leaf(t, *u, leaves[k])
        _crew_door(t, CREW[1], crew[1], CREAM)
        if open_door:
            _doorway(t, *CREW[0])
        else:
            _crew_door(t, CREW[0], crew[0], BROWN)
        with t.fine():
            gutter = [(W - 0.002, 3.04), (W + 0.03, 3.045), (W + 0.036, 3.06), (W - 0.002, 3.065)]
            t.sheet("front", gutter, (-SIDE, SIDE), BROWN.shaded(1.05))
            for a, b in ((-SIDE, SIDE),):
                t.box((a, b), (W - 0.05, W - 0.03), (1.216, 1.226), BROWN.shaded(0.8))


def _ventilators(t: Train, a: float, b: float) -> None:
    """The pair of small lights over a window, each two panes under a cream hood that keeps the rain out."""
    half, (low, high) = (b - a) / 2, LIGHTS
    for c in (a + half / 2, b - half / 2):
        wide = half * 0.38
        t.face(
            [
                (c - wide, W + 0.001, low),
                (c + wide, W + 0.001, low),
                (c + wide, W + 0.001, high - 0.05),
                (c - wide, W + 0.001, high - 0.05),
            ],
            PANE.shaded(0.45),
            (0, 1, 0),
        )
        with t.fine():
            t.moulding(
                "left",
                W,
                rect(c - wide - 0.008, c + wide + 0.008, low - 0.008, high + 0.004),
                half_round(0.02, 0.01),
                CREAM.shaded(0.96),
            )
            t.box(
                (c - 0.008, c + 0.008), (W, W + 0.012), (low, high - 0.05), CREAM.shaded(0.9), 0.003
            )
            top, lip = high + 0.002, high - 0.058
            t.face(
                [
                    (c - wide, W + 0.04, lip),
                    (c + wide, W + 0.04, lip),
                    (c + wide, W + 0.004, top),
                    (c - wide, W + 0.004, top),
                ],
                CREAM,
                (0, 0.6, 0.6),
            )
            t.face(
                [
                    (c - wide, W + 0.04, lip),
                    (c + wide, W + 0.04, lip),
                    (c + wide, W + 0.034, lip - 0.004),
                    (c - wide, W + 0.034, lip - 0.004),
                ],
                CREAM.shaded(0.8),
                (0, 0.2, -1),
            )
            for x, way in ((c - wide, -1), (c + wide, 1)):
                t.face(
                    [(x, W, lip), (x, W + 0.04, lip), (x, W + 0.004, top), (x, W, top)],
                    CREAM.shaded(0.88),
                    (way, 0, 0),
                )


def _room_window(t: Train, a: float, b: float) -> None:
    """A window of the engine's room, the wide one of two sliding halves, under its louvres."""
    low, high = 2.125, 2.768
    middle = (a + b) / 2
    halves = [(a, b)] if b - a < 0.8 else [(a, middle + 0.02), (middle - 0.02, b)]
    t.face(
        [(a, W - 0.034, low), (b, W - 0.034, low), (b, W - 0.034, high), (a, W - 0.034, high)],
        WINDOW,
        (0, 1, 0),
    )
    t.face([(x, W + 0.001, z) for x, z in rect(a, b, 2.82, 3.022)], BROWN.shaded(0.42), (0, 1, 0))
    with t.fine():
        for k, (p, q) in enumerate(halves):
            hole = rounded(
                [
                    (p + 0.04, low + 0.05),
                    (q - 0.04, low + 0.05),
                    (q - 0.04, high - 0.04),
                    (p + 0.04, high - 0.04),
                ],
                0.03,
                3,
            )
            t.sheet(
                "side",
                rect(p, q, low, high),
                (W - 0.05 + 0.014 * k, W - 0.028 + 0.014 * k),
                SASH,
                holes=[hole],
            )
            t.box(
                (p + 0.012, p + 0.026),
                (W - 0.03, W - 0.006),
                ((low + high) / 2 - 0.05, (low + high) / 2 + 0.05),
                BRASS,
                0.003,
            )
        t.moulding(
            "left",
            W,
            rect(a - 0.006, b + 0.006, low - 0.006, high + 0.006),
            half_round(0.028, 0.013),
            SASH.shaded(1.05),
        )
        t.box(
            (a - 0.02, b + 0.02),
            (W - 0.01, W + 0.03),
            (low - 0.03, low - 0.012),
            BROWN.shaded(1.1),
            0.004,
        )
        posts = [a, b] if b - a < 0.8 else [a, a + (b - a) / 3, a + 2 * (b - a) / 3, b]
        for p, q in pairwise(posts):
            for k in range(5):
                z = 2.835 + 0.038 * k
                blade = [
                    (p + 0.012, W + 0.002, z + 0.03),
                    (q - 0.012, W + 0.002, z + 0.03),
                    (q - 0.012, W + 0.026, z + 0.004),
                    (p + 0.012, W + 0.026, z + 0.004),
                ]
                t.face(blade, BROWN.shaded(1.25), (0, 0.6, 0.6))
                under = [Vector(c) - Vector((0, 0.001, 0.006)) for c in blade]
                t.face(under, BROWN.shaded(0.6), (0, -0.4, -1))
                t.face([blade[3], blade[2], under[2], under[3]], BROWN.shaded(1.1), (0, 1, 0))
        for p in posts:
            t.box((p - 0.012, p + 0.012), (W, W + 0.028), (2.818, 3.026), BROWN.shaded(1.06), 0.003)
        for z in (2.818, 3.026):
            t.box(
                (a - 0.012, b + 0.012),
                (W, W + 0.028),
                (z - 0.008, z + 0.008),
                BROWN.shaded(1.06),
                0.003,
            )


def _leaf(t: Train, a: float, b: float, hole: tuple[float, float, float, float]) -> None:
    """One leaf of the luggage door, with its window under a cream panel, its hinges and its gap."""
    p, q, low, high = hole
    _opening(t, (p, q), (low, high), 0.075, SASH.shaded(0.8))
    _light(t, (p, q), (low, high), CREAM, 0.028, 0.035)
    _panel(t, "left", W, (p, q), (2.82, 3.01), CREAM, 0.035, None, LINE)
    with t.fine(), t.bent(_turn_under):
        for x in (a, b):
            for low_, high_ in pairwise(
                [FOOT + (WAIST - FOOT) * k / 4 for k in range(5)] + [BELT, 3.03]
            ):
                t.face(
                    [
                        (x - 0.004, W + 0.0016, low_),
                        (x + 0.004, W + 0.0016, low_),
                        (x + 0.004, W + 0.0016, high_),
                        (x - 0.004, W + 0.0016, high_),
                    ],
                    BROWN.shaded(0.35),
                    (0, 1, 0),
                )
        front = a > 3.4
        for z in (1.4, 1.95, 2.8):
            x = b if front else a
            t.box(
                (x - 0.022, x + 0.022),
                (W, W + 0.016),
                (z - 0.045, z + 0.045),
                BROWN.shaded(1.15),
                0.004,
            )
            t.tube((x, W + 0.016, z - 0.05), (x, W + 0.016, z + 0.05), 0.009, BROWN.shaded(1.3), 8)
        if front:
            _handle(t, a + 0.05, 1.93)
            _rail(t, a - 0.02, 1.86, 2.42)


def _handle(t: Train, x: float, z: float) -> None:
    """The brass handle of a door."""
    _turned(
        t,
        [(0.0, 0.026), (0.006, 0.024), (0.01, 0.012), (0.035, 0.011), (0.037, 0.0)],
        (x, W, z),
        (x, 9, z),
        BRASS,
        12,
    )
    t.bar([(x, W + 0.036, z), (x + 0.085, W + 0.04, z - 0.004)], 0.012, 0.018, BRASS, (0, 0, 1))


def _rail(t: Train, x: float, low: float, high: float) -> None:
    """A brass rail beside a door."""
    out = W + 0.055
    t.pipe(
        [(x, W - 0.002, low), (x, out, low + 0.01), (x, out, high - 0.01), (x, W - 0.002, high)],
        0.0115,
        BRASS,
        8,
        0.03,
    )
    for z in (low, high):
        t.box((x - 0.016, x + 0.016), (W, W + 0.007), (z - 0.04, z + 0.04), BRASS, 0.003)


def _crew_door(
    t: Train, door: tuple[float, float], hole: tuple[float, float, float, float], paint: Paint
) -> None:
    """A door for the crew, shut: its window in a cream panel, hinges, handle and a rail on either side."""
    (a, b), (p, q, low, high) = door, hole
    _opening(t, (p, q), (low, high), 0.075, SASH.shaded(0.8))
    if paint is BROWN:
        t.face(
            [(x, W + 0.001, z) for x, z in rect(a + 0.02, b - 0.02, BELT + 0.02, low)],
            CREAM,
            (0, 1, 0),
        )
        t.face(
            [(x, W + 0.001, z) for x, z in rect(a + 0.02, b - 0.02, high, 3.02)], CREAM, (0, 1, 0)
        )
        for u, v in ((a + 0.02, p), (q, b - 0.02)):
            t.face([(x, W + 0.001, z) for x, z in rect(u, v, low, high)], CREAM, (0, 1, 0))
    _light(t, (p, q), (low, high), CREAM, 0.034, 0.045)
    _panel(
        t,
        "left",
        W,
        (a + 0.02, b - 0.02),
        (BELT + 0.02, 3.02),
        paint.shaded(1.06) if paint is BROWN else CREAM,
        0.05,
        None,
    )
    with t.fine(), t.bent(_turn_under):
        for x in (a, b):
            for low_, high_ in pairwise(
                [FOOT + (WAIST - FOOT) * k / 4 for k in range(5)] + [BELT, 3.03]
            ):
                t.face(
                    [
                        (x - 0.0045, W + 0.0016, low_),
                        (x + 0.0045, W + 0.0016, low_),
                        (x + 0.0045, W + 0.0016, high_),
                        (x - 0.0045, W + 0.0016, high_),
                    ],
                    BROWN.shaded(0.35),
                    (0, 1, 0),
                )
        hinge = b if a > 0 else a
        for z in (1.4, 1.95, 2.85):
            t.box(
                (hinge - 0.022, hinge + 0.022),
                (W, W + 0.016),
                (z - 0.045, z + 0.045),
                BROWN.shaded(1.15),
                0.004,
            )
            t.tube(
                (hinge, W + 0.016, z - 0.05),
                (hinge, W + 0.016, z + 0.05),
                0.009,
                BROWN.shaded(1.3),
                8,
            )
        _handle(t, (a + 0.06) if a > 0 else (b - 0.15), 1.95)
        for x in (a - 0.045, b + 0.045):
            _rail(t, x, 1.5, 2.3)


def _doorway(t: Train, a: float, b: float) -> None:
    """The doorway of the engine's room with its door slid back behind the wall, as it stood at Stourport."""
    low, high = FOOT, 3.0
    deep = 0.075
    for x, way in ((a, 1), (b, -1)):
        t.face(
            [(x, W, WAIST), (x, W - deep, WAIST), (x, W - deep, high), (x, W, high)],
            BROWN.shaded(0.75),
            (way, 0, 0),
        )
        foot = [_turn_under(Vector((x, W, z))) for z in (FOOT, 1.37, 1.52, 1.67, WAIST)]
        t.face([*foot, (x, W - deep, WAIST), (x, W - deep, FOOT)], BROWN.shaded(0.75), (way, 0, 0))
    t.face(
        [(a, W, high), (b, W, high), (b, W - deep, high), (a, W - deep, high)],
        BROWN.shaded(0.6),
        (0, 0, -1),
    )
    t.box((a, b), (W - deep - 0.02, W - 0.045), (low - 0.02, low + 0.012), GEAR, 0.003)
    with t.fine():
        for x in (a - 0.045, b + 0.045):
            _rail(t, x, 1.5, 1.92)
            _rail(t, x, 2.0, 2.42)
        for x in (a, b):
            t.box(
                (x - 0.01, x + 0.01),
                (W - 0.004, W + 0.012),
                (WAIST, high),
                BROWN.shaded(1.1),
                0.004,
            )


def ends(t: Train, rear: bool) -> None:
    """One end, drawn as the front's: three walls in a shallow bow, each with a big window between two chocolate panels and a
    cream one under the arch of the roof."""
    sill, waist, foot = SILLS[1 if rear else 0], 1.776, HEAD + 0.05
    lining = OAKEN if rear else INNER
    rows = [FOOT - 0.01 + (waist - FOOT + 0.01) * k / 4 for k in range(5)]
    tint = BROWN.shaded(1.06)
    for k in (0, 1, -1):
        half = FACET if k == 0 else SLANT[0] / 2
        lean = 1.0 if k == 0 else math.cos(math.radians(SLANT[1]))
        off = k * (FACET + W) / 2

        def top(y: float, off: float = off, lean: float = lean) -> float:
            return _roof_over(off + y * lean, END) - 0.03

        hole = {0: (-0.32, 0.32), 1: (0.05 - half, half - 0.11), -1: (0.11 - half, half - 0.05)}[k]
        view = (*hole, sill, HEAD)
        with t.bent(_turn_under), _wall_of(t, k):
            for low, high in pairwise(rows):
                t.wall("front", 0.0, (-half, half), (low, high), BROWN, (), (99.0, 99.0))
            _panel(
                t, "front", 0.0, (0.016 - half, half - 0.016), (FOOT + 0.006, waist - 0.012), tint
            )
            _panel(
                t, "front", 0.0, (0.016 - half, half - 0.016), (waist + 0.012, sill - 0.034), tint
            )
        with _wall_of(t, k):
            t.wall("front", 0.0, (-half, half), (waist, foot), BROWN, [view], (99.0, 99.0))
            within = (-half + (0.08 if k < 0 else 0.0), half - (0.08 if k > 0 else 0.0))
            t.wall("back", -0.07, within, (FOOT, foot), lining, [view], (99.0, 99.0))
            ys = [half - 2 * half * i / 10 for i in range(11)]
            arch = [(y, max(foot, top(y))) for y in ys]
            t.face([(0.0, y, z) for y, z in ((-half, foot), (half, foot), *arch)], BROWN, (1, 0, 0))
            t.face(
                [(-0.07, y, z) for y, z in ((-half, foot), (half, foot), *arch)], lining, (-1, 0, 0)
            )
            _arched_panel(t, half, foot, top)
            with t.moved(-W, 0.0, 0.0, -90.0):
                turned = (-hole[1], -hole[0])
                _opening(t, turned, (sill, HEAD), 0.07, SASH.shaded(0.8))
                _light(t, turned, (sill, HEAD), tint, 0.045, 0.06)
            with t.fine():
                if k:
                    z = sill - 0.075
                    c = sum(hole) / 2
                    line = [
                        (0.0, c - 0.19, z),
                        (0.035, c - 0.19, z),
                        (0.035, c + 0.19, z),
                        (0.0, c + 0.19, z),
                    ]
                    t.pipe(line, 0.008, BLACK, 6, 0.015)
                    for y in (c - 0.19, c + 0.19):
                        t.box(
                            (0.0, 0.007), (y - 0.03, y + 0.03), (z - 0.012, z + 0.012), BLACK, 0.002
                        )
                else:
                    for y in (-0.365, 0.365):
                        line = [(0.0, y, 2.46), (0.055, y, 2.47), (0.055, y, 2.89), (0.0, y, 2.9)]
                        t.pipe(line, 0.011, BLACK, 8, 0.03)
                        for z in (2.45, 2.91):
                            t.box(
                                (0.0, 0.008),
                                (y - 0.016, y + 0.016),
                                (z - 0.04, z + 0.04),
                                BLACK,
                                0.003,
                            )
                    for y in (-0.33, 0.31):
                        t.box((0.0, 0.01), (y - 0.03, y + 0.03), (1.55, 1.66), BLACK, 0.003)
                        t.box((0.0, 0.1), (y - 0.055, y + 0.055), (1.6, 1.612), BLACK, 0.002)
    for a, b, c, d in ((FACET, END, W, SIDE), (-FACET, END, -W, SIDE)):
        for y, x in ((a, b), (c, d)):
            t.tube(
                (x - 0.004, y, waist), (x - 0.004, y, top_of_post(y)), 0.02, BROWN.shaded(1.03), 8
            )
    _number(t, 2.12 if not rear else 1.94)


def top_of_post(y: float) -> float:
    """How high the post between two walls of an end goes."""
    return _roof_over(y, END) - 0.03


def _arched_panel(t: Train, half: float, foot: float, top: Callable[[float], float]) -> None:
    """The cream panel over an end's window, its top following the roof."""
    reach, low = half - 0.03, foot + 0.012
    ys = [reach - 2 * reach * i / 16 for i in range(17)]
    arch = [(y, top(y) - 0.05) for y in ys if top(y) - 0.05 > low + 0.02]
    left, right = min(y for y, _ in arch), max(y for y, _ in arch)
    corners = [(left, low), (right, low), *arch]
    radii = [0.05 if left < 0.02 - reach else 0.02, 0.05 if right > reach - 0.02 else 0.02]
    bends = [0.0] * len(arch)
    for i, y in ((0, right), (-1, left)):
        if abs(y) > reach - 0.02 and arch[i][1] > low + 0.12:
            bends[i] = 0.05
    line = rounded(corners, [*radii, *bends], 4)
    t.face([(0.0012, y, z) for y, z in line], CREAM, (1, 0, 0))
    with t.fine():
        t.moulding("front", 0.0, line, half_round(0.032, 0.013), BROWN.shaded(1.05))


def _number(t: Train, z: float) -> None:
    """Her number in gold on an end, under the middle window."""
    with only_afar(t, BROWN, 0.45):
        for a, b in ((-0.31, -0.08), (0.03, 0.32)):
            t.face(
                [(END + 0.0008, y, w) for y, w in rect(a, b, z - 0.05, z + 0.05)], GOLD, (1, 0, 0)
            )
    with t.fine():
        at = END + 0.0026
        t.lettering(
            "N", "front", at, (-0.258, z), 0.15, GOLD, "slab", 0.135, depth=0.002, bold=0.01
        )
        t.lettering(
            "o",
            "front",
            at,
            (-0.108, z + 0.045),
            0.085,
            GOLD,
            "slab",
            0.092,
            depth=0.002,
            bold=0.01,
        )
        t.box((at, at + 0.002), (-0.154, -0.062), (z - 0.03, z - 0.016), GOLD)
        t.lettering(
            "25", "front", at, (0.176, z), 0.15, GOLD, "slab", 0.292, depth=0.002, bold=0.01
        )


def lamp(t: Train, rear: bool) -> None:
    """The red oil lamp on its iron at an end, its glass white ahead and red behind. Drawn as the front's."""
    x, y, z = END + 0.115, 0.1, 1.5
    with t.moved(x, y, z):
        t.box((-0.068, 0.068), (-0.075, 0.075), (0.0, 0.19), RED, 0.01)
        _turned(
            t,
            [
                (0.0, 0.062),
                (0.03, 0.055),
                (0.036, 0.04),
                (0.075, 0.04),
                (0.08, 0.052),
                (0.092, 0.05),
                (0.1, 0.0),
            ],
            (0, 0, 0.188),
            (0, 0, 9),
            RED,
            16,
        )
        _turned(
            t,
            [(0.0, 0.056), (0.022, 0.056), (0.026, 0.046), (0.018, 0.046)],
            (0.066, 0, 0.095),
            (9, 0, 0.095),
            BRASS,
            18,
        )
        _turned(
            t,
            [(0.018, 0.047), (0.03, 0.032), (0.035, 0.0)],
            (0.066, 0, 0.095),
            (9, 0, 0.095),
            TAIL if rear else LAMP,
            18,
        )
        with t.fine():
            t.pipe(
                [
                    (0, -0.066, 0.17),
                    (0, -0.072, 0.31),
                    (0, -0.05, 0.355),
                    (0, 0.05, 0.355),
                    (0, 0.072, 0.31),
                    (0, 0.066, 0.17),
                ],
                0.0055,
                GEAR,
                6,
                0.03,
            )
            t.box((-0.115, -0.105), (-0.02, 0.02), (-0.08, 0.13), BLACK, 0.002)
            t.box((-0.115, 0.0), (-0.024, 0.024), (-0.012, 0.0), BLACK, 0.002)
            t.box((-0.082, -0.068), (-0.03, 0.03), (0.03, 0.14), RED.shaded(0.8), 0.003)
            for s in (-1, 1):
                t.box(
                    (-0.03, 0.03),
                    (s * 0.075 - 0.003, s * 0.075 + 0.003),
                    (0.05, 0.14),
                    RED.shaded(0.85),
                    0.002,
                )


HATCH = (4.69, 7.1, 0.5, 3.8)
"""The raised part of the roof that lifts off over the boiler: from where to where, how far out and how high."""
VENTS = (2.15, -0.205, -2.356, -5.03, -7.156)


def _sooty(p: Vector) -> float:
    """How light the roof's paint is: the soot lies thickest behind the chimney."""
    table = (
        (-9.2, 1.0),
        (-1.5, 1.0),
        (1.5, 0.95),
        (3.6, 0.88),
        (5.2, 0.8),
        (5.9, 0.78),
        (6.8, 0.86),
        (8.0, 0.95),
        (9.2, 0.97),
    )
    for (a, u), (b, v) in pairwise(table):
        if p.x <= b:
            share = max(0.0, (p.x - a) / (b - a))
            return u + (v - u) * share
    return 0.97


def _tip(y: float) -> float:
    """How far along her the roof goes, so far out from its middle: it follows the bow of the end under it."""
    out = max(0.0, (abs(y) - FACET) / (W - FACET))
    return END + 0.05 - (END - SIDE) * out


def roof(t: Train) -> None:
    """Her roof of white lead, arched across and bent down at both ends, with its rim, the strips that lead the rain from her
    doors, the hatch over the boiler and what stands on it."""
    ys = [REACH, 1.35, 1.32, 1.26, 1.16, 1.02, 0.84, 0.64, 0.5, 0.25, 0.0]
    ys = [*ys, *(-y for y in reversed(ys[:-1]))]
    near = [HATCH[0], HATCH[1], 7.9, 8.2, 8.5, -7.9, -8.2, -8.5]
    stops = sorted(
        {
            *near,
            *(
                round(-7.4 + 0.86 * k, 3)
                for k in range(18)
                if abs(-7.4 + 0.86 * k - 7.1) > 0.3 and abs(-7.4 + 0.86 * k - 4.69) > 0.3
            ),
        }
    )
    wear = patches(0.6, 0.06, 4.0)
    with t.tinted(lambda p: _sooty(p) * wear(p)):
        rows = [
            [(-_tip(y), y) for y in ys],
            *([(x, y) for y in ys] for x in stops),
            [(_tip(y), y) for y in ys],
        ]
        for one, two in pairwise(rows):
            for i in range(len(ys) - 1):
                spots = [one[i], two[i], two[i + 1], one[i + 1]]
                corners = [Vector((x, y, _roof_over(y, x))) for x, y in spots]
                t.face(
                    corners,
                    ROOF,
                    (corners[0] + corners[2]) / 2 - Vector(((one[i][0] + two[i][0]) / 2, 0.0, 2.0)),
                )
    deep = 0.045
    for s in (1, -1):
        long = SIDE + 0.05
        rim = rect(-long, long, EAVE - deep, EAVE)
        t.face([(x, s * REACH, z) for x, z in rim], ROOF.shaded(0.94), (0, s, 0))
        with t.fine():
            t.face([(x, s * (REACH + 0.0012), z) for x, z in rim], BROWN.shaded(0.62), (0, s, 0))
        t.face(
            [
                (-SIDE - 0.05, s * REACH, EAVE - deep),
                (SIDE + 0.05, s * REACH, EAVE - deep),
                (SIDE + 0.05, s * (W - 0.01), EAVE - 0.03),
                (-SIDE - 0.05, s * (W - 0.01), EAVE - 0.03),
            ],
            BROWN.shaded(0.6),
            (0, 0, -1),
        )
    for way in (1, -1):
        for a, b in pairwise(ys):
            p, q = (way * _tip(a), a), (way * _tip(b), b)
            za, zb = _roof_over(a, p[0]), _roof_over(b, q[0])
            t.face(
                [(*p, za), (*q, zb), (*q, zb - deep), (*p, za - deep)],
                BROWN.shaded(0.66),
                (way, 0, 0),
            )
            back = [(way * (_tip(v) - 0.05), v * 0.985) for v in (a, b)]
            t.face(
                [(*p, za - deep), (*q, zb - deep), (*back[1], zb - 0.032), (*back[0], za - 0.032)],
                BROWN.shaded(0.6),
                (0, 0, -1),
            )
        for s in (1, -1):
            x, z = way * _tip(REACH), EAVE - deep
            t.face(
                [
                    (x, s * REACH, EAVE),
                    (x, s * REACH, z),
                    (way * (SIDE + 0.05), s * REACH, z),
                    (way * (SIDE + 0.05), s * REACH, EAVE),
                ],
                BROWN.shaded(0.62),
                (0, s, 0),
            )
        with t.fine():
            line = [(way * (_tip(y) - 0.03), y * 0.985, _roof_over(y, END) - 0.062) for y in ys]
            t.bar(line, 0.03, 0.03, BROWN.shaded(1.05), (way, 0, 0.001))
    _on_the_roof(t, ys)


def _on_the_roof(t: Train, ys: Sequence[float]) -> None:
    """The laps of the canvas and the strips against the rain, and over the saloon the ventilators, each a ribbed shell, with
    between them the covers of the gas lamps and the pipe that feeds these."""
    with t.fine(), t.tinted(_sooty):
        for k in range(11):
            x = -8.0 + 1.6 * k
            for part in (ys[:9], ys[8:13], ys[12:]) if HATCH[0] < x < HATCH[1] else (ys,):
                if part is ys or abs(sum(part) / len(part)) > 0.3:
                    t.bar(
                        [(x, y, _roof_over(y, x) + 0.0015) for y in part],
                        0.035,
                        0.004,
                        ROOF.shaded(0.94),
                        (0, 0.001, 1),
                    )
    with t.fine():
        for s in (1, -1):
            for a, b, y in ((4.3, 8.4, 0.96), (-8.4, -7.5, 1.12)):
                falls = [(0.25 * k / 5, 0.12 * (1 - k / 5)) for k in range(6)]
                spots = [
                    *((a + u, y + v) for u, v in falls),
                    *((b - u, y + v) for u, v in reversed(falls)),
                ]
                if b > 7.9:
                    spots[6:6] = [(7.9, y)]
                line = [(u, s * v, _roof_over(v, u) + 0.013) for u, v in spots]
                t.bar(line, 0.008, 0.034, LEAD.shaded(0.86), (0, 0.001 * s, 1))
    for x in VENTS:
        with t.moved(x, 0.0, CROWN):
            _turned(
                t,
                [(-0.03, 0.05), (0.03, 0.046), (0.036, 0.0)],
                (0, 0, 0),
                (0, 0, 9),
                LEAD.shaded(0.85),
                12,
            )
            shell = [
                (-0.085, 0.0),
                (-0.085, 0.03),
                (-0.06, 0.056),
                (-0.01, 0.07),
                (0.04, 0.074),
                (0.085, 0.066),
                (0.087, 0.05),
                (0.06, 0.0),
            ]
            _turned(t, shell, (0, 0, 0.1), (1, 0, 0.1), LEAD, 16)
            with t.fine():
                for u, r in ((-0.058, 0.058), (-0.012, 0.071), (0.036, 0.0755)):
                    _turned(
                        t,
                        [
                            (-0.006, r - 0.004),
                            (-0.004, r + 0.004),
                            (0.004, r + 0.004),
                            (0.006, r - 0.004),
                        ],
                        (u, 0, 0.1),
                        (9, 0, 0.1),
                        LEAD.shaded(0.8),
                        16,
                    )
                _turned(t, [(0.0, 0.048), (0.001, 0.0)], (0.086, 0, 0.1), (9, 0, 0.1), DARK, 16)
    for x in (3.2, 0.97, -1.28, -3.69, -6.09, -8.0):
        with t.moved(x, 0.0, _roof_over(0.0, x)):
            _turned(
                t,
                [(-0.02, 0.1), (0.022, 0.096), (0.03, 0.08), (0.045, 0.05), (0.05, 0.0)],
                (0, 0, 0),
                (0, 0, 9),
                LEAD.shaded(0.93),
                16,
            )
            with t.fine():
                _turned(
                    t,
                    [(0.0, 0.125), (0.006, 0.122), (0.008, 0.098)],
                    (0, 0, 0),
                    (0, 0, 9),
                    LEAD.shaded(0.8),
                    16,
                )
                t.pipe([(0.0, 0.1, 0.012), (0.0, 0.225, 0.004)], 0.008, LEAD.shaded(0.75), 6, 0.0)
    with t.fine():
        t.pipe(
            [(x, 0.23, _roof_over(0.23, x) + 0.007) for x in (3.2, 0.0, -3.0, -6.0, -7.9, -8.3)],
            0.009,
            LEAD.shaded(0.75),
            6,
            0.0,
        )
    with t.moved(3.78, 0.0, CROWN):
        _turned(
            t,
            [(-0.03, 0.085), (0.05, 0.08), (0.06, 0.05), (0.1, 0.05), (0.11, 0.07), (0.13, 0.0)],
            (0, 0, 0),
            (0, 0, 9),
            LEAD.shaded(0.85),
            14,
        )


def hatch(t: Train) -> None:
    """The hatch over the boiler with the rails along it, the saucer round the chimney, that, and the whistle before it."""
    a, b, wide, top = HATCH
    iron = SOOTY.shaded(0.86)
    foot = wide + 0.07
    low = _roof_over(foot) - 0.004
    wear = patches(0.35, 0.16, 8.0)
    with t.tinted(wear):
        xs = [a + (b - a) * i / 6 for i in range(7)]
        for p, q in pairwise(xs):
            for v, w in ((-wide, 0.0), (0.0, wide)):
                t.face([(p, v, top), (q, v, top), (q, w, top), (p, w, top)], iron, (0, 0, 1))
    for s in (1, -1):
        t.face(
            [(a, s * wide, top), (b, s * wide, top), (b, s * foot, low), (a, s * foot, low)],
            iron.shaded(0.8),
            (0, s, 0.4),
        )
    for x, way in ((a, -1), (b, 1)):
        spots = [(v, _roof_over(v) - 0.004) for v in (-foot, -0.35, 0.0, 0.35, foot)]
        t.face(
            [(x, v, z) for v, z in (*spots, (wide, top), (-wide, top))],
            iron.shaded(0.72),
            (way, 0, 0),
        )
    with t.fine():
        for x in (5.2, 6.68):
            t.box((x - 0.02, x + 0.02), (-wide, wide), (top, top + 0.008), iron.shaded(0.8), 0.002)
        for s in (1, -1):
            heads(
                t,
                [(p.x, s * (wide - 0.03), top) for p in spaced((a + 0.06, 0), (b - 0.06, 0), 0.14)],
                (0, 0, 1),
                iron.shaded(1.25),
                0.011,
            )
            rail = [
                (4.8, s * 0.535, 3.72),
                (4.8, s * 0.535, 3.915),
                (6.98, s * 0.535, 3.915),
                (6.98, s * 0.535, 3.72),
            ]
            t.pipe(rail, 0.0125, GEAR, 8, 0.04)
            for x in (5.52, 6.26):
                t.tube((x, s * 0.535, 3.72), (x, s * 0.535, 3.915), 0.0105, GEAR, 8)
    _saucer(t)
    pipe = [
        (-0.3, 0.145),
        (0.13, 0.145),
        (0.14, 0.158),
        (0.165, 0.17),
        (0.185, 0.17),
        (0.2, 0.158),
        (0.215, 0.15),
        (0.275, 0.15),
        (0.275, 0.122),
        (0.02, 0.12),
        (0.02, 0.0),
    ]
    _turned(t, pipe, (STACK, 0, 3.83), (STACK, 0, 9), BLACK.shaded(0.9), 28)
    _turned(t, [(0.0, 0.1215), (0.001, 0.0)], (STACK, 0, 3.98), (STACK, 0, 9), SOOT, 20)
    x = 6.73
    pipe = [
        (0.0, 0.016),
        (0.1, 0.016),
        (0.105, 0.03),
        (0.12, 0.03),
        (0.125, 0.02),
        (0.14, 0.036),
        (0.225, 0.036),
        (0.235, 0.03),
        (0.24, 0.01),
        (0.262, 0.01),
        (0.265, 0.0),
    ]
    _turned(t, pipe, (x, 0, 3.79), (x, 0, 9), OILY, 14)
    with t.fine():
        _turned(t, [(0.0, 0.045), (0.008, 0.045), (0.01, 0.016)], (x, 0, 3.8), (x, 0, 9), OILY, 12)
        t.bar([(x, 0.03, 3.9), (x, 0.16, 3.93)], 0.014, 0.008, GEAR, (0, 0, 1))
        t.pipe([(x, 0.155, 3.93), (x, 0.17, 3.86), (x, 0.172, 3.79)], 0.004, GEAR, 5, 0.0)


def _saucer(t: Train) -> None:
    """The bent sheet round the chimney that keeps its soot and rain off the hatch: it follows the roof across her and turns up
    towards the front and the back."""

    def at(u: float, v: float, lift: float = 0.0) -> Vector:
        """A place on it, both counted from the middle to its edge."""
        out = max(1e-6, math.hypot(u, v))
        size = max(abs(u), abs(v)) / out
        x, y = 0.49 * u * size * 1.08, 0.547 * v * size * 1.08
        return Vector((STACK + x, y, CROWN + 0.112 - 0.2 * y * y + 0.2 * x * x + lift))

    n = 6
    marks = [-1 + 2 * i / n for i in range(n + 1)]
    for a, b in pairwise(marks):
        for c, d in pairwise(marks):
            t.face([at(a, c), at(b, c), at(b, d), at(a, d)], SOOTY.shaded(0.62), (0, 0, 1))
            t.face(
                [at(a, c, -0.008), at(b, c, -0.008), at(b, d, -0.008), at(a, d, -0.008)],
                DARK,
                (0, 0, -1),
            )
    edge = [
        *((m, -1.0) for m in marks),
        *((1.0, m) for m in marks[1:]),
        *((m, 1.0) for m in marks[-2::-1]),
        *((-1.0, m) for m in marks[-2:0:-1]),
    ]
    for (a, b), (c, d) in pairwise([*edge, edge[0]]):
        p, q = at(a, b), at(c, d)
        t.face(
            [p, q, q - Vector((0, 0, 0.008)), p - Vector((0, 0, 0.008))],
            SOOTY.shaded(0.8),
            p - Vector((STACK, 0, p.z)),
        )
    with t.fine():
        for x, y in ((0.32, 0.36), (0.32, -0.36), (-0.32, 0.36), (-0.32, -0.36)):
            p = at(x / 0.49, y / 0.547)
            t.tube((p.x, p.y, 3.79), (p.x, p.y, p.z + 0.01), 0.012, GEAR, 8)
            nut(t, (p.x, p.y, p.z), (0, 0, 1), GEAR, 0.014)


DECK = 1.236
"""How high her floor is."""


def inside(t: Train) -> None:
    """What shows through her windows and the open door: the floor, the walls across her, the engine's room with its boiler, the
    luggage room, the saloon's seats and what the driver has before them at the other end."""
    wide = W - 0.075
    t.box((-8.7, 4.7), (-wide, wide), (DECK - 0.03, DECK), FLOOR)
    boards = Paint((104, 90, 76), "matte")
    t.box((4.7, 8.7), (-wide, wide), (DECK - 0.03, DECK), boards)
    for way, paint in ((1, boards), (-1, FLOOR)):
        plan = [(8.68, -1.15), (8.98, -0.38), (8.98, 0.38), (8.68, 1.15)]
        t.sheet("top", [(way * x, y) for x, y in plan], (DECK - 0.03, DECK), paint)
    with t.fine():
        for k in range(1, 26):
            x = 4.72 + 0.155 * k
            t.face(
                [
                    (x - 0.004, -wide, DECK + 0.0008),
                    (x + 0.004, -wide, DECK + 0.0008),
                    (x + 0.004, wide, DECK + 0.0008),
                    (x - 0.004, wide, DECK + 0.0008),
                ],
                boards.shaded(0.4),
                (0, 0, 1),
            )
        for k in range(1, 20):
            y = -wide + 2 * wide * k / 20
            t.face(
                [
                    (-8.6, y - 0.003, DECK + 0.0008),
                    (4.7, y - 0.003, DECK + 0.0008),
                    (4.7, y + 0.003, DECK + 0.0008),
                    (-8.6, y + 0.003, DECK + 0.0008),
                ],
                FLOOR.shaded(0.45),
                (0, 0, 1),
            )
    _across(t, 4.71, INNER, OAKEN, False)
    _across(t, 2.74, OAKEN, OAKEN, True)
    _across(t, -7.49, OAKEN, OAKEN, True)
    boiler(t)
    footplate(t)
    _luggage(t)
    saloon(t)
    _driving_end(t)


def _across(t: Train, x: float, ahead: Paint, behind: Paint, glazed: bool) -> None:
    """A wall across her, with a door in its middle and, if glazed, a pane in that and one on either side."""
    wide = W - 0.075
    tops = [
        (y, _roof_over(y) - 0.06) for y in (wide, 1.1, 0.8, 0.45, 0.0, -0.45, -0.8, -1.1, -wide)
    ]
    line = [(-wide, DECK), (wide, DECK), *tops]
    panes = (
        [
            rect(-0.24, 0.24, 2.0, 2.75, 0.04, 3),
            rect(0.52, 1.08, 2.0, 2.75, 0.04, 3),
            rect(-1.08, -0.52, 2.0, 2.75, 0.04, 3),
        ]
        if glazed
        else []
    )
    t.sheet("front", line, (x - 0.025, x + 0.025), ahead, holes=panes)
    if behind is not ahead:
        t.face([(x - 0.026, y, z) for y, z in line], behind, (-1, 0, 0))
    for pane in panes:
        t.face([(x, y, z) for y, z in pane], WINDOW, (1, 0, 0))
    with t.fine():
        for name, at in (("front", x + 0.025), ("back", x - 0.025)):
            t.moulding(
                name,
                at,
                [(-0.36, DECK), (-0.36, 3.05), (0.36, 3.05), (0.36, DECK)],
                half_round(0.05, 0.016),
                ahead.shaded(0.86),
                closed=False,
            )
        _turned(
            t,
            [(0.0, 0.02), (0.03, 0.016), (0.05, 0.028), (0.075, 0.02), (0.078, 0.0)],
            (x + 0.025, 0.3, 2.0),
            (9, 0.3, 2.0),
            BRASS,
            12,
        )
        if not glazed:
            for k in range(-9, 10):
                y = 0.13 * k
                t.box(
                    (x + 0.025, x + 0.0265),
                    (y - 0.003, y + 0.003),
                    (DECK, _roof_over(y) - 0.08),
                    ahead.shaded(0.6),
                )


def boiler(t: Train) -> None:
    """The upright boiler, standing on the bogie right through the floor: swollen round its water line, black, with its bands and
    mud plugs, the safety valves and the pipes wound in woven asbestos."""
    x = MIDDLE
    shell = [
        (0.0, 0.7),
        (0.62, 0.72),
        (1.42, 0.745),
        (1.45, 0.75),
        (1.76, 0.905),
        (2.06, 0.915),
        (2.38, 0.66),
        (2.4, 0.61),
        (2.5, 0.61),
        (2.5, 0.0),
    ]
    _turned(t, shell, (x, 0, 1.2), (x, 0, 9), BOILER, 36)
    with t.fine():
        for z, r in ((1.55, 0.713), (2.1, 0.731), (2.6, 0.745)):
            _turned(
                t,
                [(-0.02, r), (-0.018, r + 0.007), (0.018, r + 0.007), (0.02, r)],
                (x, 0, z),
                (x, 0, 9),
                BOILER.shaded(1.35),
                36,
            )
        heads(t, around((x, 0, 2.93), (0, 0, 1), 0.912, 30), (0, 0, 1), BOILER.shaded(1.4), 0.013)
        for turn in (35, 80, 125, 215, 260, 305):
            a = math.radians(turn)
            way = (math.cos(a), math.sin(a), 0.0)
            at = Vector((x, 0, 1.75)) + Vector(way) * 0.717
            nut(t, tuple(at), way, OILY, 0.026)
    for y in (0.36, -0.36):
        pipe = [
            (x + 0.86, y, DECK),
            (x + 0.86, y, 2.3),
            (x + 0.84, y * 0.92, 2.8),
            (x + 0.7, y * 0.8, 3.18),
            (x + 0.4, y * 0.6, 3.42),
        ]
        with t.tinted(patches(0.12, 0.16, 6.0 + y)):
            t.pipe(curved(pipe, 3), 0.062, LAGGING, 12, 0.0)
        with t.fine():
            for z in (1.5, 1.8, 2.1, 2.4):
                _turned(
                    t,
                    [(-0.006, 0.0625), (0.0, 0.066), (0.006, 0.0625)],
                    (x + 0.86, y, z),
                    (x + 0.86, y, 9),
                    LAGGING.shaded(0.7),
                    12,
                )
    for y in (-0.62, -0.74):
        _turned(
            t,
            [
                (0.0, 0.055),
                (0.05, 0.055),
                (0.055, 0.045),
                (0.16, 0.045),
                (0.17, 0.02),
                (0.2, 0.02),
                (0.205, 0.0),
            ],
            (x + 0.32, y, 3.2),
            (x + 0.32, y, 9),
            BRASS,
            14,
        )


def footplate(t: Train) -> None:
    """The engine's room: the red regulator handle before the boiler with the gauges round it, the injectors on both sides, the
    lever that reverses her, the hand brake and the coal in its bunker under the front windows."""
    x = MIDDLE + 0.745
    box = [(-0.13, 1.93), (0.13, 1.93), (0.13, 2.12), (0.09, 2.21), (-0.09, 2.21), (-0.13, 2.12)]
    t.sheet("front", box, (x - 0.02, x + 0.13), GEAR, bevel=0.01)
    with t.fine():
        for y, z in ((-0.1, 1.96), (0.0, 1.96), (0.1, 1.96), (-0.1, 2.08), (0.1, 2.08)):
            nut(t, (x + 0.13, y, z), (1, 0, 0), FORGED, 0.015)
        t.bar([(x + 0.16, 0.0, 2.08), (x + 0.16, 0.13, 2.52)], 0.012, 0.045, RED, (1, 0, 0))
        t.bar([(x + 0.16, 0.0, 2.08), (x + 0.16, -0.3, 2.2)], 0.012, 0.04, RED, (1, 0, 0))
        t.tube((x + 0.12, 0.0, 2.08), (x + 0.18, 0.0, 2.08), 0.035, ROD, 12)
        t.tube((x + 0.16, 0.13, 2.52), (x + 0.28, 0.13, 2.52), 0.014, ROD, 10)
        t.tube((x + 0.16, -0.3, 2.2), (x + 0.16, -0.3, DECK), 0.014, GEAR, 8)
        glass(t, (MIDDLE + 0.78, 0.56, 2.72), 1, 0.3, 1.0, DECK)
        dial(t, (MIDDLE + 0.92, 0.12, 3.02), (1, 0, 0), 0.085, BRASS, 60.0, 11)
        dial(t, (MIDDLE + 0.92, -0.12, 3.02), (1, 0, 0), 0.07, BRASS, -30.0, 9)
        for y in (-0.24, 0.24):
            valve(t, (MIDDLE + 0.9, y, 2.86), (1, 0, 0), 0.05, 1.0, OILY, GEAR)
            pipe = [
                (MIDDLE + 0.96, y, 2.8),
                (MIDDLE + 0.96, y * 1.6, 2.5),
                (MIDDLE + 0.7, y * 2.8, 2.0),
                (MIDDLE + 0.62, y * 3.0, 1.75),
            ]
            t.pipe(curved(pipe, 3), 0.015, COPPER, 8, 0.0)
        _turned(
            t,
            [(0.0, 0.05), (0.02, 0.06), (0.2, 0.06), (0.22, 0.045), (0.24, 0.0)],
            (MIDDLE + 0.98, -0.42, 2.2),
            (MIDDLE + 0.98, -0.42, 9),
            BRASS,
            14,
        )
        for y in (-0.52, -0.47):
            t.tube((MIDDLE + 1.0, y, 2.12), (MIDDLE + 1.0, y, 2.4), 0.011, BRASS, 8)
    for s in (1, -1):
        with side(t, s):
            t.tube((MIDDLE + 0.3, 0.8, 1.5), (MIDDLE + 0.62, 0.74, 1.62), 0.045, OILY, 12)
            t.pipe(
                curved(
                    [
                        (MIDDLE + 0.3, 0.8, 1.5),
                        (MIDDLE + 0.1, 0.84, 1.42),
                        (MIDDLE + 0.02, 0.84, DECK),
                    ],
                    3,
                ),
                0.022,
                COPPER,
                8,
                0.0,
            )
            _turned(
                t,
                [(0.0, 0.07), (0.03, 0.07), (0.035, 0.05), (0.09, 0.045), (0.1, 0.0)],
                (MIDDLE, 0.72, 2.1),
                (MIDDLE, 9, 2.1),
                OILY,
                14,
            )

    with t.fine():
        lever = [(6.98, 0.72, 1.3), (7.0, 0.72, 1.9), (7.06, 0.72, 2.42)]
        t.bar(lever, 0.05, 0.016, ROD, (0, 1, 0))
        t.tube((7.06, 0.72, 2.3), (7.075, 0.72, 2.45), 0.018, ROD, 10)
        rack = [
            (6.98 + 0.42 * math.sin(math.radians(a)), 1.3 + 0.42 * math.cos(math.radians(a)))
            for a in range(-48, 49, 12)
        ]
        t.bar([(u, 0.695, z) for u, z in rack], 0.05, 0.014, GEAR, (0, 1, 0))
        for a in (0, -1):
            t.bar(
                [(rack[a][0], 0.695, rack[a][1]), (6.98, 0.695, DECK)], 0.04, 0.012, GEAR, (0, 1, 0)
            )
        t.tube((8.2, -0.92, DECK), (8.2, -0.92, 2.3), 0.022, GEAR, 10)
        t.tube((8.2, -1.08, 2.32), (8.2, -0.76, 2.32), 0.014, ROD, 8)
        t.tube((8.04, -0.92, 2.32), (8.36, -0.92, 2.32), 0.014, ROD, 8)
        shovel(t, (7.6, -1.05, DECK), 200.0, 80.0)
        for y, z in ((-1.12, 2.35), (-0.98, 2.4)):
            t.tube((7.25, y, DECK), (7.18, y - 0.06, z), 0.011, GEAR, 8)
        t.box((5.0, 5.3), (-1.2, -0.95), (DECK, 1.9), GEAR.shaded(0.9), 0.01)

    plan = [(8.33, -1.2), (8.62, -1.2), (8.98, -0.4), (8.98, 0.4), (8.62, 1.2), (8.33, 1.2)]
    t.sheet("top", plan, (DECK, 2.04), GEAR.shaded(0.8))
    t.box((8.31, 8.33), (-1.2, 1.2), (DECK, 2.26), GEAR.shaded(0.85), 0.004)

    def heap(p: float, q: float) -> float:
        return 2.12 + 0.12 * math.cos(q * 1.2) - 0.35 * max(0.0, p - 8.75)

    t.coal((8.34, 8.62), (-1.12, 1.12), heap, 7, (0.1, 0.19), COAL, 0.75, 0.6)
    t.coal((8.6, 8.9), (-0.45, 0.45), heap, 9, (0.1, 0.19), COAL, 0.75, 0.6)


def _luggage(t: Train) -> None:
    """Two milk churns and a trunk in the luggage room."""
    tin = Paint((176, 180, 184), "metal")
    for x, y in ((4.1, 0.75), (3.6, 0.9)):
        churn = [
            (0.0, 0.18),
            (0.04, 0.185),
            (0.05, 0.175),
            (0.5, 0.135),
            (0.62, 0.11),
            (0.66, 0.12),
            (0.7, 0.125),
            (0.72, 0.1),
            (0.73, 0.0),
        ]
        _turned(t, churn, (x, y, DECK), (x, y, 9), tin, 18)
        with t.fine():
            for z, r in ((0.12, 0.17), (0.44, 0.142)):
                _turned(
                    t,
                    [(-0.012, r), (-0.01, r + 0.006), (0.01, r + 0.006), (0.012, r)],
                    (x, y, DECK + z),
                    (x, y, 9),
                    tin.shaded(0.8),
                    18,
                )
            for s in (1, -1):
                t.pipe(
                    [
                        (x + s * 0.135, y, DECK + 0.5),
                        (x + s * 0.185, y, DECK + 0.54),
                        (x + s * 0.17, y, DECK + 0.64),
                        (x + s * 0.115, y, DECK + 0.64),
                    ],
                    0.008,
                    tin,
                    6,
                    0.02,
                )
    hide = Paint((112, 72, 46))
    t.box((3.0, 3.7), (-1.15, -0.72), (DECK, DECK + 0.42), hide, 0.02)
    with t.fine():
        for x in (3.14, 3.35, 3.56):
            t.box(
                (x - 0.02, x + 0.02),
                (-1.155, -0.715),
                (DECK, DECK + 0.426),
                hide.shaded(0.6),
                0.004,
            )
        t.box((3.32, 3.38), (-0.722, -0.712), (DECK + 0.24, DECK + 0.32), BRASS, 0.004)


def saloon(t: Train) -> None:
    """The saloon: benches along its sides at both ends and between them seats in pairs either side of the gangway, all in woven
    cane on oak, with straps to hold on to."""
    for s in (1, -1):
        with side(t, s):
            for a, b in ((0.95, 2.62), (-7.36, -5.82)):
                _side_bench(t, a, b)
            for k in range(8):
                _seat(t, 0.2 - 0.78 * k, 0.3, 1.17)
            with t.fine():
                t.tube((-7.4, 0.34, 2.82), (2.7, 0.34, 2.82), 0.014, BRASS, 6)
                for k in range(14):
                    x = 2.2 - 0.7 * k
                    strap = [
                        (x, 0.34, 2.835),
                        (x, 0.352, 2.6),
                        (x, 0.334, 2.52),
                        (x, 0.328, 2.6),
                        (x, 0.336, 2.835),
                    ]
                    t.bar(strap, 0.03, 0.005, Paint((92, 58, 38)), (0, 1, 0.001))


def _seat(t: Train, x: float, a: float, b: float) -> None:
    """A seat for two in woven cane, whose back swings over: `x` is its middle, `a` and `b` its ends."""
    c, wide = (a + b) / 2, b - a
    t.box((x - 0.2, x + 0.22), (a, b), (DECK + 0.36, DECK + 0.46), RATTAN, 0.025)
    t.bar(
        [(x - 0.2, c, DECK + 0.5), (x - 0.3, c, DECK + 0.92)],
        0.05,
        wide,
        RATTAN.shaded(0.94),
        (0, 1, 0),
    )
    t.box((x - 0.12, x + 0.14), (a + 0.08, b - 0.02), (DECK, DECK + 0.37), OAKEN.shaded(0.6))
    with t.fine():
        t.tube(
            (x - 0.303, a - 0.005, DECK + 0.935),
            (x - 0.303, b + 0.005, DECK + 0.935),
            0.022,
            OAKEN,
            8,
        )
        for y in (a - 0.012, b + 0.012):
            t.bar(
                [(x - 0.3, y, DECK + 0.93), (x - 0.17, y, DECK + 0.4), (x, y, DECK + 0.3)],
                0.016,
                0.034,
                OAKEN.shaded(0.8),
                (0, 1, 0),
            )
            t.bar(
                [(x - 0.21, y, DECK + 0.41), (x + 0.22, y, DECK + 0.41)],
                0.016,
                0.07,
                OAKEN.shaded(0.8),
                (0, 1, 0),
            )


def _side_bench(t: Train, a: float, b: float) -> None:
    """A bench along the side in woven cane with an oak arm at both ends."""
    t.box((a, b), (0.74, 1.18), (DECK + 0.35, DECK + 0.46), RATTAN, 0.025)
    t.box((a, b), (1.14, 1.225), (DECK + 0.46, DECK + 0.86), RATTAN.shaded(0.94), 0.02)
    t.box((a, b), (0.8, 1.2), (DECK, DECK + 0.35), OAKEN.shaded(0.65))
    for x in (a, b):
        t.box((x - 0.02, x + 0.02), (0.74, 1.22), (DECK, DECK + 0.68), OAKEN.shaded(0.9), 0.006)


def _driving_end(t: Train) -> None:
    """What the driver has at the coach's end: the rod that works the regulator under the floor, the brake, a dial and a bell."""
    with t.fine():
        t.tube((-8.72, -0.42, DECK), (-8.72, -0.42, 2.12), 0.022, GEAR, 10)
        t.bar([(-8.72, -0.42, 2.13), (-8.5, -0.34, 2.14)], 0.02, 0.034, RED, (0, 0, 1))
        t.tube((-8.51, -0.342, 2.13), (-8.51, -0.342, 2.26), 0.014, ROD, 8)
        t.tube((-8.75, 0.5, DECK), (-8.75, 0.5, 2.05), 0.02, OILY, 10)
        _turned(
            t,
            [(0.0, 0.05), (0.06, 0.055), (0.09, 0.03), (0.12, 0.0)],
            (-8.75, 0.5, 2.03),
            (-8.75, 0.5, 9),
            BRASS,
            14,
        )
        t.bar([(-8.75, 0.5, 2.13), (-8.62, 0.4, 2.14)], 0.02, 0.014, BRASS, (0, 0, 1))
        dial(t, (-8.94, 0.0, 2.0), (1, 0, 0), 0.075, BRASS, 45.0, 9)
        t.tube((-8.35, 0.95, DECK), (-8.35, 0.95, 2.1), 0.02, GEAR, 10)
        t.pipe(
            curved(
                [
                    (-8.35 + 0.17 * math.cos(a), 0.95 + 0.17 * math.sin(a), 2.12)
                    for a in (math.tau * k / 12 for k in range(13))
                ],
                1,
            ),
            0.013,
            ROD,
            6,
            0.0,
        )
        for k in range(4):
            a = math.tau * k / 4
            t.tube(
                (-8.35, 0.95, 2.11),
                (-8.35 + 0.17 * math.cos(a), 0.95 + 0.17 * math.sin(a), 2.12),
                0.008,
                ROD,
                6,
            )


def writing(t: Train) -> None:
    """What is painted on her sides in gold: the railway's letters, her number near both ends and the railway's arms in their
    garter."""
    z, middle = 1.947, -1.28
    for s, name in ((1, "left"), (-1, "right")):
        marks = [
            (letter, middle - s * 0.46 * k, 0.115)
            for k, letter in zip((-1, 0, 1), "GWR", strict=True)
        ]
        marks += [("25", x, 0.22) for x in (6.6, -6.75)]
        with only_afar(t, BROWN, 0.4):
            for _, x, wide in marks:
                t.face(
                    [
                        (u, s * (W + 0.0004), v)
                        for u, v in rect(x - wide * 0.45, x + wide * 0.45, z - 0.05, z + 0.05)
                    ],
                    GOLD,
                    (0, s, 0),
                )
        with t.fine():
            at = W + 0.0022
            for word, x, wide in marks:
                t.lettering(word, name, s * at, (x, z), 0.13, GOLD, "clarendon", wide, depth=0.002)
        with side(t, s), t.bent(_turn_under):
            _arms(t, middle, 1.52)


def _arms(t: Train, x: float, z: float) -> None:
    """The arms of London and Bristol side by side in a red garter."""

    def disc(r: float, tall: float, lift: float, paint: Paint, n: int = 20) -> None:
        t.face(
            [
                (
                    x + r * math.sin(math.tau * k / n),
                    W + lift,
                    z + tall * math.cos(math.tau * k / n),
                )
                for k in range(n)
            ],
            paint,
            (0, 1, 0),
        )

    disc(0.105, 0.128, 0.0008, GOLD.towards(RED, 0.5).towards(BROWN, 0.35))
    with t.fine():
        disc(0.105, 0.128, 0.0012, GOLD)
        disc(0.1, 0.123, 0.0016, RED)
        disc(0.074, 0.095, 0.0022, GOLD)
        disc(0.069, 0.09, 0.0028, GREEN)
        for u in (-0.029, 0.029):
            shield = [
                (x + u - 0.025, z + 0.03),
                (x + u + 0.025, z + 0.03),
                (x + u + 0.025, z - 0.01),
                (x + u, z - 0.042),
                (x + u - 0.025, z - 0.01),
            ]
            t.face(
                [(p, W + 0.0034, q) for p, q in shield],
                WHITE if u > 0 else RED.shaded(0.8),
                (0, 1, 0),
            )
        for wide, tall in ((0.05, 0.007), (0.007, 0.06)):
            cross = rect(
                x + 0.029 - wide / 2,
                x + 0.029 + wide / 2,
                z - 0.003 - tall / 2,
                z - 0.003 + tall / 2,
            )
            t.face([(p, W + 0.004, q) for p, q in cross], RED, (0, 1, 0))
        t.face(
            [(p, W + 0.004, q) for p, q in rect(x - 0.05, x - 0.008, z - 0.012, z + 0.006)],
            GOLD,
            (0, 1, 0),
        )
        for k in range(16):
            a = math.tau * k / 16
            p, q = x + 0.0875 * math.sin(a), z + 0.109 * math.cos(a)
            t.face(
                [
                    (p - 0.005, W + 0.003, q - 0.005),
                    (p + 0.005, W + 0.003, q - 0.005),
                    (p + 0.005, W + 0.003, q + 0.005),
                    (p - 0.005, W + 0.003, q + 0.005),
                ],
                GOLD,
                (0, 1, 0),
            )
        wing = [
            (0.0, 0.128),
            (0.035, 0.15),
            (0.03, 0.175),
            (0.0, 0.16),
            (-0.03, 0.175),
            (-0.035, 0.15),
        ]
        t.face([(x + p, W + 0.001, z + q) for p, q in wing], GOLD, (0, 1, 0))


def engine() -> Train:
    t = Train()
    engine_frame(t)
    engine_wheels(t)
    cylinders(t)
    motion(t)
    trailing_bogie(t)
    underframe(t)
    inside(t)
    for s in (1, -1):
        body_side(t, s)
    for turn in (0.0, 180.0):
        with t.moved(turn=turn):
            drawgear(t, turn > 0)
            ends(t, turn > 0)
            lamp(t, turn > 0)
    roof(t)
    hatch(t)
    writing(t)
    t.grime(0.25, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_railmotor", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
