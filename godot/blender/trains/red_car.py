"""The Pacific Electric's big red car No. 219, as she ran the first day to Long Beach, 4 July 1902: a wooden interurban of
the St. Louis Car Company built for California, her front third open over wire mesh, the rest closed behind sash windows.

Shapes, sizes and colours are the old game's drawing's (`RedCar` in `trains.py`), measured off her photograph at Long Beach
and two of her sister No. 224, on the opening day and at 7th and Central in Los Angeles. The same three, laid flat on her
sides, her ends and the planes of her gear, gave what that drawing left out: her trucks with their arch bars and coil
springs, the wire fender, the drawbar on its carrier, the seats' castings, the blinds, the grab poles, the trolley's base
and the pair of lamps over the sign. x is forward from her middle, towards the open end, y to her left and z up from the
rails.
"""

import math
import random
import sys
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_kit import (
    REST,
    Outline,
    Paint,
    Point,
    Train,
    arc,
    circle,
    curved,
    half_round,
    patches,
    rect,
    rounded,
)
from train_parts import (
    heads,
    nut,
    only_afar,
    side,
)

RED = Paint((190, 40, 36), "gloss")
"""Pacific Electric red, varnished."""
SHADED = Paint((150, 34, 32))
"""The same where it stands in the shade or in dirt: jambs, recesses, the timber of the bumpers."""
SASH = Paint((132, 72, 38), "gloss")
CHERRY = Paint((134, 76, 44))
"""The varnished wood inside her."""
GOLD = Paint((234, 188, 98))
CANVAS = Paint((206, 196, 172), "matte")
RIM = Paint((168, 158, 136), "matte")
SLATS = Paint((198, 152, 98))
FLOOR = Paint((116, 90, 66), "matte")
RATTAN = Paint((190, 156, 96), "matte")
CAST = Paint((168, 156, 122))
"""The seats' castings, in bronze paint."""
TRUCK = Paint((84, 80, 76))
BARS = Paint((112, 107, 100), "iron")
DIM = Paint((48, 46, 45), "matte")
"""Thin iron as it shows from afar: dull, so that no light breaks it into dots."""
IRON = Paint((60, 58, 58), "iron")
DARK = Paint((34, 32, 32), "matte")
JAPAN = Paint((30, 30, 33), "gloss")
"""Black enamel: the controller, the signs."""
SIGN = Paint((32, 31, 34))
WHITE = Paint((236, 234, 224))
OPAL = Paint((214, 218, 194), "glass")
WINDOW = Paint((96, 108, 116), "window")
BRASS = Paint((232, 184, 92), "metal")
NICKEL = Paint((196, 198, 202), "polish")
TREAD = Paint((150, 146, 142), "iron")
TYRE = Paint((132, 130, 128), "iron")
CABLE = Paint((36, 35, 35), "matte")
BLIND = Paint((126, 116, 92), "matte")
"""The blinds of pantasote that roll down over the open part."""
MESH = Paint((206, 184, 140))
"""The wire of the open part, which shows light on every photograph."""
ROPE = Paint((196, 184, 154), "matte")
WOOD = Paint((150, 112, 70), "matte")

W = 1.242
"""How far out her walls stand."""
END = 6.05
BEND = (5.763, 0.97)
"""Where the flat of an end stops and its corner begins: how far along and how far out."""
ROUND = (0.287, 0.272)
WRAP = 0.439
"""How long the wall of a corner is, from the flat of the end to the side."""
SILL = (0.784, 0.965)
BELT = (1.65, 1.72)
GLASS = (1.77, 2.735)
RAIL = 2.465
"""How high the rail between a window's two sashes is."""
HEAD = 2.755
"""The foot of the beam over her openings."""
EAVE = (2.885, 1.33)
"""How high the roof's edge is and how far out."""
DECK = (0.7, 3.22, 3.45)
"""The sides of the roof's raised middle: how far out, and from where to where they go up."""
CABIN = (-4.767, 1.839)
"""Where the closed part ends and begins."""
POSTS = (2.85, 3.845, 4.863)
WINDOWS = (
    (1.053, 1.698),
    (0.134, 0.776),
    (-0.574, 0.05),
    (-2.098, -0.854),
    (-3.03, -2.386),
    (-3.748, -3.1),
    (-4.662, -4.011),
)
PILLARS = (0.9145, -0.714, -2.242, -3.88)
FLOORED = 0.98
TRUCKS = (3.573, -3.559)
AXLE = 0.7924
WHEEL_R = 0.419
TIP = (-4.075, 4.94)
"""Where the trolley's wheel is: under the wire as the game hangs it, 5.03 metres over the rails."""


def _bend(p: Vector) -> Point:
    """Where what is drawn flat across an end stands on it: bent round its corners and on along its sides."""
    way, out = 1 if p.y > 0 else -1, p.x - END
    past = abs(p.y) - BEND[1]
    if past <= 0:
        return p
    turn = min(1.0, past / WRAP) * math.pi / 2
    x = BEND[0] + (ROUND[0] + out) * math.cos(turn) - max(0.0, past - WRAP)
    return (x, way * (BEND[1] + (ROUND[1] + out) * math.sin(turn)), p.z)


def _loop(
    long: float,
    wide: float,
    corner: tuple[float, float],
    n: int = 8,
    along: Sequence[float] = (),
) -> list[tuple[float, float]]:
    """An oblong with rounded corners seen from above, anticlockwise from the right of the front, as long and as wide from the
    middle as said, its sides cut at the places `along`."""
    (a, b), points = corner, []
    for x, y, start in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(n + 1):
            turn = math.radians(start + 90 * i / n)
            points.append(
                (x * (long - a) + a * math.cos(turn), y * (wide - b) + b * math.sin(turn))
            )
        if x == y or (x, y) == (-1, -1):
            points += [(u, y * wide) for u in sorted(along, reverse=y > 0)]
    return points


def _band(
    t: Train,
    low: Sequence[Point],
    high: Sequence[Point],
    paint: Paint,
    up: float = 0.0,
    closed: bool = True,
) -> None:
    """A band round her between two lines of as many points, facing out and, if said, up or down."""
    n = len(low)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        a, b = Vector(low[i]), Vector(low[j])
        way = b - a if (b - a).length > 1e-5 else Vector(high[j]) - Vector(high[i])
        t.face([a, b, high[j], high[i]], paint, (way.y, -way.x, up * Vector((way.x, way.y)).length))


def _at(points: Sequence[tuple[float, float]], z: float) -> list[Point]:
    return [(x, y, z) for x, y in points]


def trucks(t: Train) -> None:
    """Her two trucks, each on four iron wheels between side frames of arch bars."""
    for c in TRUCKS:
        for a in (-AXLE, AXLE):
            t.wheels(c + a, WHEEL_R, IRON, 0, TREAD, TYRE, boss=0.1, sides=36, thick=0.055)
        with t.moved(c):
            for s in (1, -1):
                with side(t, s):
                    _truck_side(t)
            for x in (-0.24, 0.24):
                t.box((x - 0.05, x + 0.05), (-0.82, 0.82), (0.3, 0.52), DARK)
            t.box((-0.15, 0.15), (-0.84, 0.84), (0.6, 0.7), DARK)
            for x in (-1.29, 1.29):
                t.box((x - 0.03, x + 0.03), (-0.9, 0.9), (0.445, 0.505), TRUCK.shaded(0.8), 0.008)
            for x in (-0.46, 0.46):
                t.tube((x, -0.5, 0.4), (x, 0.5, 0.4), 0.25, DARK, 12)


def _truck_side(t: Train) -> None:
    """The left side of a truck about its own middle: the boxes in their cast pedestals, the arch bars over and between
    them, the pair of coil springs in the middle and the rod that pulls the brakes."""
    y = 0.87
    lines = [
        [
            (-1.29, 0.475),
            (-1.03, 0.659),
            (-0.55, 0.659),
            (0.0, 0.676),
            (0.55, 0.659),
            (1.03, 0.659),
            (1.29, 0.475),
        ],
        [(-0.55, 0.56), (-0.25, 0.278)],
        [(0.55, 0.56), (0.25, 0.278)],
        [(-1.29, 0.475), (-0.98, 0.262)],
        [(1.29, 0.475), (0.98, 0.262)],
        [(-0.72, 0.27), (0.72, 0.27)],
    ]
    for line in lines:
        t.bar([(x, y, z) for x, z in line], 0.02, 0.06, DIM, (0, 1, 0))
        with t.fine():
            t.bar([(x, y, z) for x, z in line], 0.028, 0.076, BARS, (0, 1, 0))
    pedestal = [
        (-0.135, 0.245),
        (0.135, 0.245),
        (0.15, 0.4),
        (0.215, 0.475),
        (0.245, 0.55),
        (0.15, 0.645),
    ]
    pedestal += [(-x, z) for x, z in reversed(pedestal[2:])]
    for a in (-AXLE, AXLE):
        with t.moved(a):
            t.sheet("side", pedestal, (0.845, 0.925), TRUCK, bevel=0.006)
            t.box((-0.105, 0.105), (0.92, 1.0), (0.268, 0.43), TRUCK.shaded(0.7), 0.012)
            with t.fine():
                t.box((-0.078, 0.078), (0.9, 0.9262), (0.482, 0.546), DARK)
                t.moulding(
                    "left",
                    0.925,
                    rect(-0.085, 0.085, 0.476, 0.552),
                    half_round(0.014, 0.006),
                    TRUCK.shaded(1.15),
                )
                t.box((-0.05, 0.05), (0.905, 0.94), (0.49, 0.512), BARS, 0.004)
                lid = [
                    (-0.09, 0.285),
                    (0.09, 0.285),
                    (0.096, 0.36),
                    (0.075, 0.418),
                    (-0.075, 0.418),
                    (-0.096, 0.36),
                ]
                t.sheet("side", lid, (0.998, 1.016), TRUCK.shaded(0.8), bevel=0.005)
                t.tube((-0.07, 1.008, 0.424), (0.07, 1.008, 0.424), 0.013, BARS, 8)
                t.turned(
                    (0.0, 1.014, 0.34),
                    (0.0, 9, 0.34),
                    [(0.0, 0.04), (0.01, 0.034), (0.014, 0.0)],
                    TRUCK.shaded(0.9),
                    14,
                )
                t.box((-0.17, 0.17), (0.86, 0.94), (0.228, 0.245), BARS, 0.003)
                for x in (-0.145, 0.145):
                    nut(t, (x, 0.9, 0.228), (0, 0, -1), BARS, 0.018)
                    nut(t, (x, 0.875, 0.673), (0, 0, 1), BARS, 0.018)
    t.box((-0.205, 0.205), (0.82, 0.985), (0.585, 0.66), TRUCK, 0.012)
    t.box((-0.215, 0.215), (0.82, 0.985), (0.24, 0.305), TRUCK, 0.01)
    for x in (-0.195, 0.195):
        t.box((x - 0.022, x + 0.022), (0.84, 0.95), (0.3, 0.59), TRUCK.shaded(0.9))
        with t.fine():
            t.box((x - 0.034, x + 0.034), (0.845, 0.965), (0.3, 0.45), TRUCK, 0.006)
            nut(t, (x, 0.965, 0.38), (0, 1, 0), BARS, 0.014)
    for x in (-0.07, 0.07):
        t.tube((x, 0.9, 0.3), (x, 0.9, 0.59), 0.05, DARK, 8)
        with t.fine():
            t.coil((x, 0.9, 0.312), (x, 0.9, 0.578), 0.052, 5, 0.0135, BARS)
    for a in (-AXLE, AXLE):
        w = 1 if a > 0 else -1
        r = WHEEL_R
        shoe = [*arc(a, r, r + 0.052, -20, 20, 6), *arc(a, r, r + 0.004, 20, -20, 6)]
        t.sheet("side", shoe if w > 0 else [(2 * a - x, z) for x, z in shoe], (0.69, 0.79), IRON)
        with t.fine():
            t.bar(
                [(w * 1.3, 0.8, 0.48), (w * 1.275, 0.8, 0.4), (w * 1.26, 0.86, 0.2)],
                0.018,
                0.045,
                BARS,
                (1, 0, 0),
            )
    with t.fine():
        t.tube((-1.26, 0.93, 0.192), (-0.42, 0.95, 0.138), 0.019, BARS, 8)
        t.box((-0.44, -0.33), (0.925, 0.975), (0.115, 0.165), BARS, 0.008)
        t.tube((-0.34, 0.95, 0.15), (1.26, 0.93, 0.16), 0.0125, BARS, 8)
        for x, z in ((-1.26, 0.192), (1.26, 0.16)):
            t.box((x - 0.045, x + 0.045), (0.9, 0.96), (z - 0.026, z + 0.026), BARS, 0.008)


def underframe(t: Train) -> None:
    """What is under her floor: the sills, the truss rods over their posts with a turnbuckle, and what hangs between her
    trucks: on her right a box of boards, the air tank and the brake cylinder, on her left the grids of the resistances."""
    t.box((-5.72, 5.72), (-1.17, 1.17), (0.8, 0.955), DARK)
    for c in TRUCKS:
        t.box((c - 0.16, c + 0.16), (-1.12, 1.12), (0.7, 0.8), DARK)
    line = [(-2.85, 1.1, 0.768), (-0.91, 1.1, 0.513), (0.91, 1.1, 0.513), (2.85, 1.1, 0.768)]
    for x in (-0.91, 0.91):
        t.box((x - 0.06, x + 0.06), (-1.15, 1.15), (0.71, 0.8), DARK)
    for s in (1, -1):
        with side(t, s):
            t.pipe(line, 0.011, DIM, 5, 0.1)
            for x in (-0.91, 0.91):
                t.box((x - 0.024, x + 0.024), (1.07, 1.13), (0.53, 0.72), TRUCK.shaded(0.8))
            with t.fine():
                t.pipe(line, 0.0145, BARS, 8, 0.12)
                for x in (-0.91, 0.91):
                    t.sheet(
                        "side",
                        [
                            (x - 0.05, 0.525),
                            (x + 0.05, 0.525),
                            (x + 0.026, 0.57),
                            (x - 0.026, 0.57),
                        ],
                        (1.065, 1.135),
                        BARS,
                        bevel=0.004,
                    )
                    t.box((x - 0.07, x + 0.07), (1.05, 1.15), (0.695, 0.712), BARS, 0.004)
                    for u in (-0.05, 0.05):
                        nut(t, (x + u, 1.1, 0.695), (0, 0, -1), BARS, 0.014)
                for v in (-0.032, 0.032):
                    t.box(
                        (-0.1, 0.1), (1.1 + v - 0.008, 1.1 + v + 0.008), (0.502, 0.524), BARS, 0.003
                    )
                for x in (-0.115, 0.115):
                    t.tube((x - 0.022, 1.1, 0.513), (x + 0.022, 1.1, 0.513), 0.034, BARS, 10)
                for x in (-2.86, 2.86):
                    t.box((x - 0.06, x + 0.06), (1.05, 1.15), (0.755, 0.785), BARS, 0.005)
    _hung(t)


def _hung(t: Train) -> None:
    """What hangs between her trucks."""
    box = Paint((138, 122, 98), "matte")
    t.box((-1.79, -1.07), (-0.99, -0.5), (0.325, 0.745), box, 0.006)
    with t.fine():
        for z in (0.46, 0.6):
            t.box((-1.785, -1.075), (-0.9912, -0.9895), (z - 0.004, z + 0.004), box.shaded(0.5))
        for x in (-1.74, -1.12):
            t.box((x - 0.02, x + 0.02), (-1.0, -0.98), (0.32, 0.8), BARS, 0.003)
            for z in (0.39, 0.53, 0.67):
                nut(t, (x, -1.0, z), (0, -1, 0), BARS, 0.012)
    tank = [
        (0.0, 0.0),
        (0.012, 0.08),
        (0.04, 0.13),
        (0.075, 0.15),
        (1.215, 0.15),
        (1.25, 0.13),
        (1.278, 0.08),
        (1.29, 0.0),
    ]
    t.turned((-0.28, -0.72, 0.52), (9, -0.72, 0.52), tank, IRON, 20, caps=False)
    with t.fine():
        for x in (0.02, 0.72):
            t.turned(
                (x, -0.72, 0.52),
                (9, -0.72, 0.52),
                [(0.0, 0.151), (0.002, 0.155), (0.038, 0.155), (0.04, 0.151)],
                BARS,
                20,
                caps=False,
            )
        t.tube((-0.42, -0.98, 0.62), (0.2, -0.98, 0.62), 0.05, IRON, 14)
        for x in (-0.42, 0.18):
            t.tube((x, -0.98, 0.62), (x + 0.02, -0.98, 0.62), 0.066, BARS, 14)
        t.tube((0.2, -0.98, 0.62), (0.62, -0.98, 0.6), 0.012, BARS, 8)
        for points in (
            [
                (1.02, -1.04, 0.78),
                (1.05, -1.05, 0.56),
                (1.2, -1.05, 0.47),
                (1.36, -1.04, 0.56),
                (1.4, -1.03, 0.78),
            ],
            [
                (0.72, -1.05, 0.78),
                (0.74, -1.06, 0.6),
                (0.82, -1.06, 0.52),
                (0.92, -1.05, 0.6),
                (0.94, -1.04, 0.78),
            ],
            [
                (1.5, -1.0, 0.78),
                (1.56, -1.02, 0.5),
                (1.78, -1.0, 0.4),
                (2.02, -0.95, 0.5),
                (2.12, -0.88, 0.62),
            ],
        ):
            t.pipe(curved(points, 5), 0.012, CABLE, 6, 0.0)
        for s in (1, -1):
            t.links(
                [
                    (2.05, s * 0.98, 0.76),
                    (2.1, s * 0.96, 0.4),
                    (2.16, s * 0.93, 0.3),
                    (2.23, s * 0.91, 0.38),
                    (2.28, s * 0.9, 0.47),
                ],
                BARS,
                0.07,
                0.0075,
            )
            t.links(
                [
                    (-2.05, s * 0.98, 0.76),
                    (-2.1, s * 0.96, 0.4),
                    (-2.16, s * 0.93, 0.3),
                    (-2.23, s * 0.91, 0.38),
                    (-2.27, s * 0.9, 0.47),
                ],
                BARS,
                0.07,
                0.0075,
            )
    for a, b, low in ((-1.62, -1.02, 0.36), (0.35, 1.7, 0.46)):
        t.box((a, b), (0.62, 0.94), (low, 0.8), DARK)
        with t.fine():
            n = round((b - a) / 0.05)
            for k in range(n):
                x = a + (b - a) * (k + 0.5) / n
                t.box((x - 0.011, x + 0.011), (0.93, 0.965), (low + 0.03, 0.74), TRUCK)
            for z in (low + 0.012, 0.752):
                t.box((a - 0.02, b + 0.02), (0.925, 0.975), (z - 0.014, z + 0.014), BARS, 0.004)


def closed_side(t: Train, s: int) -> None:
    """A side of the closed part: narrow upright boards under the belt, over it the sashes between panelled pillars, and at
    its front end the rod that ties the corner down."""
    back, front = CABIN
    holes = [(a, b, *GLASS) for a, b in WINDOWS]
    inner = W - 0.07
    with side(t, s):
        t.wall("left", W, (back, front), (SILL[0], HEAD + 0.1), RED, holes, (9.0, 9.0))
        t.wall("right", inner, (back, front), (FLOORED, HEAD), CHERRY, holes, (9.0, 9.0))
        for x, way in ((back, -1), (front, 1)):
            t.face(
                [(x, W, SILL[0]), (x, inner, SILL[0]), (x, inner, HEAD + 0.1), (x, W, HEAD + 0.1)],
                SHADED,
                (way, 0, 0),
            )
        for k, (a, b) in enumerate(WINDOWS):
            low, high = GLASS
            t.face([(a, W, low), (b, W, low), (b, inner, low), (a, inner, low)], SHADED, (0, 0, 1))
            t.face(
                [(a, W, high), (b, W, high), (b, inner, high), (a, inner, high)], SHADED, (0, 0, -1)
            )
            for x, way in ((a, 1), (b, -1)):
                t.face(
                    [(x, W, low), (x, inner, low), (x, inner, high), (x, W, high)],
                    SHADED,
                    (way, 0, 0),
                )
            foot = RAIL if k in (1, 4) else low
            t.face(
                [
                    (a, W - 0.034, foot),
                    (b, W - 0.034, foot),
                    (b, W - 0.034, high),
                    (a, W - 0.034, high),
                ],
                WINDOW,
                (0, 1, 0),
            )
            with t.fine():
                _sash(t, a, b, k in (1, 4))
        t.face(
            [(x, W + 0.001, z) for x, z in rect(back, front, *SILL)], RED.shaded(0.88), (0, 1, 0)
        )
        with t.fine():
            t.box(
                (back, front),
                (W - 0.004, W + 0.02),
                (BELT[0] + 0.004, BELT[1]),
                RED.shaded(1.06),
                0.007,
            )
            t.box(
                (back, front),
                (W - 0.004, W + 0.012),
                (SILL[0], SILL[1] - 0.002),
                RED.shaded(0.88),
                0.004,
            )
            _boarding(t, back, front)
            t.moulding(
                "left",
                W,
                [(back, 1.645), (front, 1.645)],
                half_round(0.016, 0.01),
                RED,
                closed=False,
            )
            for c in PILLARS:
                loop = rounded(
                    [(c - 0.064, 1.79), (c + 0.064, 1.79), (c + 0.064, 2.7), (c - 0.064, 2.7)],
                    [0, 0, 0.063, 0.063],
                    5,
                )
                t.face([(x, W + 0.0008, z) for x, z in loop], RED.shaded(0.78), (0, 1, 0))
                t.moulding("left", W, loop, half_round(0.018, 0.009), RED.shaded(1.05))
            for c in (0.092, -3.065):
                t.moulding(
                    "left",
                    W,
                    [(c, BELT[1]), (c, 2.74)],
                    half_round(0.03, 0.013),
                    RED.shaded(1.05),
                    closed=False,
                )
            _sill_bolts(t, back, front)
            x, y = 1.81, W + 0.038
            t.tube((x, y, 0.95), (x, y, 2.86), 0.0085, IRON, 8)
            t.turned(
                (x, y, 2.86),
                (x, y, 9),
                [(0.0, 0.0085), (0.01, 0.014), (0.05, 0.004), (0.06, 0.0)],
                IRON,
                8,
            )
            for z in (2.56, 2.02, 1.485):
                t.tube((x - 0.03, W, z), (x - 0.03, y, z), 0.007, IRON, 8)
                t.pipe(
                    [
                        (x - 0.03, y, z),
                        (x - 0.012, y + 0.014, z),
                        (x + 0.014, y + 0.01, z + 0.004),
                        (x + 0.018, y, z + 0.03),
                    ],
                    0.006,
                    IRON,
                    6,
                    0.0,
                )
                t.turned(
                    (x - 0.03, W + 0.001, z),
                    (x - 0.03, 9, z),
                    [(0.0, 0.018), (0.004, 0.018), (0.006, 0.0)],
                    IRON,
                    10,
                )


def _boarding(t: Train, back: float, front: float) -> None:
    """The narrow upright boards under the belt, tongued and grooved, each with a bead along its edge."""
    n, y = round((front - back) / 0.063), W + 0.0045
    wide = (front - back) / n
    chance = random.Random(219)
    for k in range(n):
        x = back + wide * k
        paint = RED.varied(chance, 0.03)
        marks = (
            (0.0, -0.004),
            (0.004, 0.0),
            (wide - 0.0135, 0.0),
            (wide - 0.0115, -0.0025),
            (wide - 0.0085, 0.0005),
            (wide - 0.0035, 0.0005),
            (wide, -0.004),
        )
        for (a, p), (b, q) in pairwise(marks):
            corners = [
                (x + a, y + p, SILL[1] - 0.002),
                (x + b, y + q, SILL[1] - 0.002),
                (x + b, y + q, BELT[0] + 0.004),
                (x + a, y + p, BELT[0] + 0.004),
            ]
            t.face(corners, paint, (p - q, b - a, 0))


def _sash(t: Train, a: float, b: float, up: bool) -> None:
    """A window's two sashes in their varnish, the upper with rounded corners, the lower pushed up behind it if said."""
    low, high = GLASS
    y0, y1, post = W - 0.05, W - 0.022, 0.044
    top = rounded(
        [
            (a + post, RAIL + 0.02),
            (b - post, RAIL + 0.02),
            (b - post, high - 0.048),
            (a + post, high - 0.048),
        ],
        [0, 0, 0.055, 0.055],
        4,
    )
    frame = [(a, RAIL - 0.02), (b, RAIL - 0.02), (b, high), (a, high)]
    t.sheet("side", frame, (y0, y1), SASH, holes=[top])
    if up:
        t.box(
            (a, b), (y0 - 0.02, y0 - 0.002), (RAIL - 0.07, RAIL - 0.018), SASH.shaded(0.85), 0.004
        )
        t.box((a, b), (W - 0.068, W - 0.004), (low, low + 0.022), SASH.shaded(0.8), 0.004)
    else:
        glass = rect(a + post, b - post, low + 0.066, RAIL - 0.03)
        t.sheet(
            "side",
            rect(a, b, low, RAIL - 0.02),
            (y0 - 0.012, y1 - 0.012),
            SASH.shaded(0.94),
            holes=[glass],
        )
        c = (a + b) / 2
        for x in (c - 0.18, c + 0.18) if b - a > 0.9 else (c,):
            t.box(
                (x - 0.03, x + 0.03),
                (y1 - 0.012, y1 + 0.004),
                (low + 0.028, low + 0.04),
                BRASS,
                0.003,
            )
    for x, way in ((a, 1), (b, -1)):
        corner = [
            (x, high),
            *((x + way * (0.05 - p), high - 0.05 + q) for p, q in arc(0.0, 0.0, 0.05, 0, 90, 4)),
        ]
        t.sheet("side", corner, (W - 0.021, W + 0.0004), RED)
    line = rounded(
        [
            (a - 0.006, BELT[1]),
            (a - 0.006, high + 0.006),
            (b + 0.006, high + 0.006),
            (b + 0.006, BELT[1]),
        ],
        [0, 0.056, 0.056, 0],
        4,
    )
    t.moulding("left", W, line, half_round(0.016, 0.009), RED.shaded(1.06), closed=False)


def _sill_bolts(t: Train, back: float, front: float) -> None:
    """The heads of the bolts through her sill, two rows of them."""
    y = W + 0.012
    n = round((front - back) / 0.46)
    for k in range(n + 1):
        x = back + 0.16 + (front - back - 0.3) * k / n
        heads(t, [(x, y, 0.908)], (0, 1, 0), RED.shaded(1.1), 0.013)
        heads(t, [(x + 0.23, y, 0.868)] if k < n else [], (0, 1, 0), RED.shaded(1.1), 0.019)
        heads(t, [(x + 0.06, y, 0.806)], (0, 1, 0), RED.shaded(1.1), 0.013)


def open_side(t: Train, s: int) -> None:
    """A side of the open part: posts from the sill to the beam, wire mesh between them as high as the belt, and the blinds
    rolled up under the beam, the hindmost let down a little as at Long Beach."""
    front = POSTS[-1] + 0.037
    with side(t, s):
        t.box((CABIN[1], front), (W - 0.07, W), SILL, RED.shaded(0.88))
        with t.fine():
            t.box((CABIN[1], front), (W - 0.004, W + 0.012), SILL, RED.shaded(0.88), 0.004)
        t.box((CABIN[1], 5.79), (W - 0.06, W), (HEAD, HEAD + 0.1), RED)
        for c in POSTS:
            t.box((c - 0.037, c + 0.037), (W - 0.075, W), (SILL[1], HEAD + 0.002), RED, 0.007)
            with t.fine():
                for x in (c - 0.043, c + 0.043):
                    t.box((x - 0.007, x + 0.007), (W - 0.058, W - 0.028), (SILL[1], HEAD), SHADED)
                t.tube((c, W, 1.69), (c, W + 0.006, 1.69), 0.012, BRASS, 8)
        ends = (CABIN[1], *POSTS)
        for k, (a, b) in enumerate(pairwise(ends)):
            a, b = a + (0.037 if k else 0.012), b - 0.037
            t.box((a, b), (W - 0.046, W - 0.016), (1.652, 1.72), RED)
            with t.fine():
                _mesh(t, a, b)
                y = W - 0.05
                foot = 2.4 if k == 0 else 2.68
                t.tube((a, y, 2.722), (b, y, 2.722), 0.028, BLIND, 10)
                t.box(
                    (a + 0.01, b - 0.01), (y - 0.009, y + 0.012), (foot, foot + 0.028), SLATS, 0.004
                )
                c = (a + b) / 2
                t.box(
                    (c - 0.07, c + 0.07),
                    (y + 0.01, y + 0.018),
                    (foot + 0.006, foot + 0.022),
                    NICKEL,
                    0.002,
                )
            if k == 0:
                t.face(
                    [
                        (a + 0.012, W - 0.049, 2.42),
                        (b - 0.012, W - 0.049, 2.42),
                        (b - 0.012, W - 0.049, 2.74),
                        (a + 0.012, W - 0.049, 2.74),
                    ],
                    BLIND,
                    (0, 1, 0),
                )
        with t.fine():
            y = W + 0.012
            for x in (1.93, 2.545, 2.985, 3.54, 4.15, 4.82):
                heads(t, [(x, y, 0.89)], (0, 1, 0), RED.shaded(1.1), 0.013)
            for x in (2.77, 3.175, 3.8, 4.5, 4.823):
                heads(t, [(x, y, 0.825)], (0, 1, 0), RED.shaded(1.1), 0.013)


def _mesh(t: Train, a: float, b: float) -> None:
    """Woven wire between two posts in a frame that stands on short feet over the sill."""
    wire, (low, high), y = MESH, (1.022, 1.668), W - 0.03
    n = round((b - a) / 0.0548)
    for k in range(n + 1):
        x = a + (b - a) * k / n
        t.box((x - 0.0042, x + 0.0042), (y - 0.003, y + 0.003), (low, high), wire)
    m = round((high - low) / 0.0548)
    for k in range(m):
        z = low + (high - low) * k / m
        t.box((a, b), (y - 0.0045, y + 0.0045), (z - 0.0042, z + 0.0042), wire)
    t.box((a, b), (y - 0.01, y + 0.01), (low - 0.014, low + 0.006), RED, 0.003)
    for x in (a + 0.28, b - 0.28):
        t.box((x - 0.012, x + 0.012), (y - 0.01, y + 0.01), (SILL[1], low - 0.01), RED)


def end(t: Train) -> None:
    """An end, drawn as the front: the dash in three pieces lined in gold, the belt, three windows across it between posts and
    a bent one round each corner, the timber bumper, and at the front the rod of the sunshade."""
    across, whole = BEND[1], BEND[1] + WRAP
    piece = WRAP / 8 + 0.001
    windows = [(a, b, 1.775, 2.72) for a, b in ((-0.915, -0.354), (-0.286, 0.286), (0.354, 0.915))]
    dash, over = (SILL[1] - 0.02, BELT[0] + 0.02), (BELT[0] + 0.02, HEAD + 0.1)
    t.wall("front", END, (-across, across), dash, RED, (), (9.0, 9.0))
    t.wall("front", END, (-across, across), over, RED, windows, (9.0, 9.0))
    t.wall(
        "back",
        END - 0.05,
        (-across, across),
        (FLOORED, over[0]),
        CHERRY.shaded(0.8),
        (),
        (9.0, 9.0),
    )
    t.wall("back", END - 0.05, (-across, across), over, CHERRY, windows, (9.0, 9.0))
    for a, b, low, high in windows:
        _reveal(t, a, b, low, high)
        t.face(
            [
                (END - 0.03, a, low),
                (END - 0.03, b, low),
                (END - 0.03, b, high),
                (END - 0.03, a, high),
            ],
            WINDOW,
            (1, 0, 0),
        )
        with t.fine():
            top = rounded(
                [
                    (a + 0.05, low + 0.055),
                    (b - 0.05, low + 0.055),
                    (b - 0.05, high - 0.045),
                    (a + 0.05, high - 0.045),
                ],
                [0, 0, 0.045, 0.045],
                4,
            )
            t.sheet("front", rect(a, b, low, high), (END - 0.042, END - 0.016), SASH, holes=[top])
    with t.bent(_bend):
        for s in (1, -1):
            u = (across, whole) if s > 0 else (-whole, -across)
            pane = (across + 0.062, whole - 0.045)
            hole = (*pane, 1.775, 2.72) if s > 0 else (-pane[1], -pane[0], 1.775, 2.72)
            t.wall("front", END, u, dash, RED, (), (piece, 9.0))
            t.wall("front", END, u, over, RED, [hole], (piece, 9.0))
            t.wall("back", END - 0.05, u, (FLOORED, over[0]), CHERRY.shaded(0.8), (), (piece, 9.0))
            t.wall("back", END - 0.05, u, over, CHERRY, [hole], (piece, 9.0))
            t.wall("front", END - 0.03, hole[:2], hole[2:], WINDOW, (), (piece, 9.0))
            _reveal(t, *hole, 6)
            y = s * whole
            t.face(
                [
                    (END, y, dash[0]),
                    (END - 0.05, y, dash[0]),
                    (END - 0.05, y, over[1]),
                    (END, y, over[1]),
                ],
                SHADED,
                (0, s, 0),
            )
            with t.fine():
                line = _cut(
                    rounded(
                        [
                            (hole[0], hole[2]),
                            (hole[1], hole[2]),
                            (hole[1], hole[3]),
                            (hole[0], hole[3]),
                        ],
                        [0, 0, 0.05, 0.05],
                        4,
                    )
                )
                frame = [(0.0, -0.05), (0.0, -0.014), (0.036, -0.014), (0.036, -0.05), (0.0, -0.05)]
                t.moulding("front", END, line, frame, SASH)
                t.moulding("front", END, line, half_round(0.014, 0.008), RED.shaded(1.06))
        spots = [
            *(-whole + WRAP * i / 8 for i in range(8)),
            -across,
            across,
            *(across + WRAP * i / 8 for i in range(1, 9)),
        ]
        belt = [(-0.036, 0.0), (-0.034, 0.012), (0.0, 0.018), (0.034, 0.02), (0.036, 0.0)]
        t.moulding("front", END, [(y, 1.684) for y in spots], belt, RED.shaded(1.06), closed=False)
        foot = [(-0.03, 0.0), (-0.03, 0.036), (0.012, 0.03), (0.026, 0.0)]
        t.moulding("front", END, [(y, 0.968) for y in spots], foot, RED.shaded(0.95), closed=False)
        with t.fine():
            for z, w in ((1.706, 0.02), (1.664, 0.016)):
                t.moulding(
                    "front",
                    END + 0.017,
                    [(y, z) for y in spots],
                    half_round(w, 0.009),
                    RED.shaded(1.1),
                    closed=False,
                )
            _dash(t)
    for c in (-0.96, -0.32, 0.32, 0.96):
        t.moulding(
            "front",
            END,
            [(c, 1.72), (c, HEAD)],
            half_round(0.07, 0.024, 5),
            RED.shaded(1.04),
            closed=False,
        )
    _bumper(t)
    with only_afar(t, RED, 0.4):
        t.face([(END + 0.0006, y, z) for y, z in rect(-0.22, 0.22, 1.27, 1.39)], GOLD, (1, 0, 0))
    with t.fine():
        t.lettering(
            "219", "front", END + 0.0022, (0.0, 1.33), 0.15, GOLD, "slab", 0.486, depth=0.002
        )
        for y in (-0.14, 0.14):
            hook = [
                (END + 0.012, y, 1.69),
                (END + 0.05, y, 1.684),
                (END + 0.062, y, 1.7),
                (END + 0.06, y, 1.73),
            ]
            t.pipe(hook, 0.006, IRON, 6, 0.0)
        t.tube((END + 0.055, -0.95, 2.795), (END + 0.055, 0.95, 2.795), 0.009, IRON, 8)
        for y in (-0.93, 0.0, 0.93):
            t.box((END - 0.002, END + 0.06), (y - 0.014, y + 0.014), (2.79, 2.808), IRON, 0.003)


def _reveal(t: Train, a: float, b: float, low: float, high: float, n: int = 1) -> None:
    """The four sides of an opening through the wall of an end."""
    out, deep = END, END - 0.05
    for i in range(n):
        p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        t.face([(out, p, low), (out, q, low), (deep, q, low), (deep, p, low)], SHADED, (0, 0, 1))
        t.face(
            [(out, p, high), (out, q, high), (deep, q, high), (deep, p, high)], SHADED, (0, 0, -1)
        )
    for y, way in ((a, 1), (b, -1)):
        t.face(
            [(out, y, low), (deep, y, low), (deep, y, high), (out, y, high)], SHADED, (0, way, 0)
        )


def _cut(line: Outline, step: float = 0.06) -> Outline:
    """A line round a face with more points on its level stretches, for `bent` to bend."""
    cut = []
    for (a, b), (c, d) in pairwise([*line, line[0]]):
        n = max(1, math.ceil(abs(c - a) / step))
        cut += [(a + (c - a) * i / n, b + (d - b) * i / n) for i in range(n)]
    return cut


def _dash(t: Train) -> None:
    """What is painted on a dash and holds it: a gold line round each of its three pieces, her number, and screws."""
    y = END + 0.0008
    for a, b in ((-0.917, 0.917), (1.012, 1.366), (-1.366, -1.012)):
        t.moulding("front", y, _cut(rect(a, b, 1.052, 1.592)), [(0.0, 0.0), (0.015, 0.0)], GOLD)
    for k in range(-4, 5):
        heads(t, [(END, 0.3 * k, 1.33 if abs(k) > 1 else 1.2)], (1, 0, 0), RED.shaded(1.15), 0.007)


def _bumper(t: Train) -> None:
    """The bent timber bumper round an end, with its end pieces beside the doorways."""
    low, high = 0.778, 0.94
    turns = [math.radians(90 * i / 10) for i in range(11)]
    outer = [(BEND[0] + 0.497 * math.cos(a), BEND[1] + 0.4 * math.sin(a)) for a in turns]
    inner = [(BEND[0] + ROUND[0] * math.cos(a), BEND[1] + ROUND[1] * math.sin(a)) for a in turns]
    outer = [*((x, -y) for x, y in reversed(outer)), *outer]
    inner = [*((x, -y) for x, y in reversed(inner)), *inner]
    timber = RED.shaded(0.84)
    round_ = [(x - 0.008, y * 0.995) for x, y in outer]
    _band(t, _at(outer, low), _at(outer, high - 0.012), timber, closed=False)
    _band(t, _at(outer, high - 0.012), _at(round_, high), timber.shaded(1.08), 1.0, closed=False)
    _band(t, _at(round_, high), _at(inner, high), RED.shaded(0.78), 9.0, closed=False)
    _band(t, _at(inner[::-1], low), _at(inner[::-1], high), DARK, closed=False)
    for i, way in ((0, 1), (-1, 1)):
        (a, b), (c, d) = outer[i], inner[i]
        t.face([(a, b, low), (c, d, low), (c, d, high), (a, b, high)], timber, (-way, 0, 0))
    with t.fine():
        for y in (-0.7, 0.0, 0.7):
            nut(t, (6.26, y, 0.86), (1, 0, 0), IRON, 0.018)


def platform(t: Train, jamb: float, rear: bool) -> None:
    """A platform, drawn as the front's: the posts of its two doorways with their grab poles, and below each two slotted iron
    treads between curved boards."""
    for s in (1, -1):
        with side(t, s):
            t.box((5.752, 5.79), (W - 0.06, W), (SILL[1], HEAD + 0.1), RED, 0.006)
            t.box((jamb - 0.04, 5.77), (W - 0.09, W - 0.002), (0.8, FLOORED), SHADED)
            with t.fine():
                t.box(
                    (jamb, 5.752),
                    (W - 0.03, W + 0.004),
                    (FLOORED - 0.03, FLOORED + 0.004),
                    TYRE,
                    0.003,
                )
            a, b = jamb - 0.1, 5.65
            board = curved(
                [
                    (0.92, 0.785),
                    (1.21, 0.785),
                    (1.18, 0.64),
                    (1.21, 0.52),
                    (1.32, 0.4),
                    (1.385, 0.32),
                    (1.37, 0.265),
                ],
                3,
            )
            board += [(1.04, 0.262), (0.96, 0.42)]
            for x in (a, b):
                t.sheet("front", board, (x - 0.018, x + 0.018), SHADED.shaded(1.1), bevel=0.004)
            t.box((a, b), (0.93, 0.96), (0.33, 0.64), DARK)
            for (near, far), z in (((1.03, 1.35), 0.302), ((0.93, 1.19), 0.668)):
                tread = Paint((128, 124, 118), "iron")
                t.box((a + 0.018, b - 0.018), (near, far), (z - 0.022, z), tread)
                with t.fine():
                    c = (near + far) / 2 + 0.03
                    for k in range(17):
                        x = a + (b - a) * (k + 2) / 20
                        t.face(
                            [
                                (x - 0.009, c - 0.055, z + 0.0008),
                                (x + 0.009, c - 0.055, z + 0.0008),
                                (x + 0.009, c + 0.055, z + 0.0008),
                                (x - 0.009, c + 0.055, z + 0.0008),
                            ],
                            DARK,
                            (0, 0, 1),
                        )
                    t.tube(
                        (a + 0.018, far, z - 0.011),
                        (b - 0.018, far, z - 0.011),
                        0.013,
                        tread.shaded(1.15),
                        8,
                    )
            with t.fine():
                for x in (jamb - 0.04, 5.77):
                    y = W + 0.056
                    t.tube((x, y, 1.39), (x, y, 2.26), 0.0135, BRASS, 10)
                    for z in (1.4, 1.84, 2.25):
                        t.ball((x, y, z), 0.022, BRASS, 8)
                        t.tube((x, W - 0.002, z), (x, y, z), 0.009, BRASS, 8)
                        t.turned(
                            (x, W, z),
                            (x, 9, z),
                            [(0.0, 0.024), (0.005, 0.022), (0.007, 0.0)],
                            BRASS,
                            10,
                        )
    _fender(t)
    _controller(t, rear)


def _fender(t: Train) -> None:
    """The fender that catches who falls before her wheels: wires hanging from the frame that bend forward to a wooden roller
    bound with cord, and before it the drawbar resting on its carrier."""
    path = [(4.87, 0.72), (4.87, 0.36), (4.885, 0.235), (4.94, 0.165), (5.08, 0.138), (5.39, 0.112)]
    with t.fine():
        for k in range(17):
            y = 0.96 * (k - 8) / 8
            t.pipe([(x, y, z) for x, z in path], 0.0055, BARS, 5, 0.0)
        t.box((4.852, 4.862), (-1.0, 1.0), (0.29, 0.335), TRUCK, 0.002)
        t.tube((4.87, -1.0, 0.7), (4.87, 1.0, 0.7), 0.016, BARS, 8)
        for y in (-0.98, 0.98):
            t.pipe([(x, y, z) for x, z in path], 0.012, BARS, 6, 0.0)
            t.bar([(5.3, y, 0.8), (5.22, y, 0.45), (5.0, y, 0.16)], 0.02, 0.035, BARS, (0, 1, 0))
        for k in range(28):
            y = -1.04 + 2.08 * (k + 0.5) / 28
            ring = [(0.0, 0.0335), (0.008, 0.037), (0.064, 0.037), (0.0742, 0.0335)]
            t.turned(
                (5.41, y - 0.0371, 0.112),
                (5.41, 9, 0.112),
                ring,
                WOOD.shaded(1.0 if k % 2 else 0.92),
                10,
                caps=False,
            )
    t.tube((5.41, -1.05, 0.112), (5.41, 1.05, 0.112), 0.034, WOOD.shaded(0.8), 8)
    with t.fine():
        carrier = [
            (6.0, -0.44, 0.8),
            (5.99, -0.44, 0.66),
            (5.97, -0.36, 0.6),
            (5.97, 0.38, 0.6),
            (5.99, 0.46, 0.66),
            (6.0, 0.46, 0.8),
        ]
        t.pipe(carrier, 0.014, BARS, 8, 0.05)
        t.bar([(4.95, 0.05, 0.64), (6.02, 0.33, 0.632)], 0.05, 0.03, BARS, (0, 0, 1))
        with t.moved(6.05, 0.34, 0.0, 14.0):
            t.box((-0.03, 0.09), (-0.055, 0.055), (0.585, 0.605), BARS, 0.004)
            t.box((-0.03, 0.09), (-0.055, 0.055), (0.67, 0.69), BARS, 0.004)
            t.box((-0.03, 0.0), (-0.055, 0.055), (0.6, 0.675), BARS, 0.004)
            t.tube((0.055, 0.0, 0.57), (0.055, 0.0, 0.73), 0.013, IRON, 8)
            t.ball((0.055, 0.0, 0.735), 0.02, IRON, 8)
            t.links(
                [(0.055, 0.0, 0.73), (0.02, 0.09, 0.62), (-0.04, 0.09, 0.7), (-0.06, 0.02, 0.78)],
                BARS,
                0.04,
                0.0045,
            )


def _controller(t: Train, rear: bool) -> None:
    """The motorman's controller, and beside it the staff of the hand brake and the valve of the air."""
    x, y = 5.78, 0.36
    case = [(-0.1, -0.13), (0.1, -0.13), (0.1, 0.13), (0.03, 0.17), (-0.06, 0.17), (-0.1, 0.13)]
    with t.moved(x, y):
        t.sheet("top", case, (FLOORED, 1.8), JAPAN, bevel=0.01)
        t.sheet(
            "top",
            [(p * 1.12, q * 1.1) for p, q in case],
            (1.8, 1.85),
            JAPAN.shaded(1.3),
            bevel=0.012,
        )
        with t.fine():
            for at, r, high, turn in (
                ((0.0, -0.045), 0.028, 0.055, 30.0),
                ((-0.02, 0.09), 0.02, 0.04, -60.0),
            ):
                foot = (*at, 1.85)
                t.turned(
                    foot,
                    (*at, 9),
                    [(0.0, r), (high * 0.5, r * 0.8), (high, r * 0.7), (high + 0.004, 0.0)],
                    BRASS,
                    12,
                )
                a = math.radians(turn)
                tip = (at[0] + 0.15 * math.cos(a), at[1] + 0.15 * math.sin(a), 1.85 + high)
                t.bar([(*at, 1.85 + high), tip], 0.026, 0.012, BRASS)
                t.turned(
                    tip,
                    (*tip[:2], 9),
                    [(0.0, 0.012), (0.03, 0.018), (0.07, 0.014), (0.075, 0.0)],
                    CHERRY,
                    10,
                )
            t.box((-0.108, -0.1), (-0.09, 0.09), (1.2, 1.6), JAPAN.shaded(1.25), 0.002)
    with t.fine():
        t.tube((5.84, -0.36, FLOORED), (5.84, -0.36, 1.98), 0.016, IRON, 10)
        t.turned(
            (5.84, -0.36, 1.96),
            (5.84, -0.36, 9),
            [(0.0, 0.035), (0.03, 0.035), (0.045, 0.02), (0.05, 0.0)],
            BRASS,
            12,
        )
        t.bar([(5.84, -0.36, 1.99), (5.66, -0.42, 2.0)], 0.028, 0.014, BRASS)
        t.turned(
            (5.665, -0.42, 2.0),
            (5.665, -0.42, 9),
            [(0.0, 0.014), (0.05, 0.019), (0.11, 0.015), (0.115, 0.0)],
            CHERRY,
            10,
        )
        t.turned(
            (5.86, -0.12, 1.7),
            (5.86, -0.12, 9),
            [(0.0, 0.05), (0.05, 0.05), (0.06, 0.03), (0.11, 0.022), (0.115, 0.0)],
            BRASS,
            12,
        )
        t.tube((5.86, -0.12, FLOORED), (5.86, -0.12, 1.7), 0.013, BRASS, 8)
        t.bar([(5.86, -0.12, 1.81), (5.74, -0.06, 1.815)], 0.022, 0.012, BRASS)
        if not rear:
            t.tube((5.98, 0.02, 1.96), (5.955, 0.02, 1.96), 0.06, BRASS, 16)
            t.tube((5.955, 0.02, 1.96), (5.95, 0.02, 1.96), 0.05, WHITE, 16)
            t.pipe(
                [(5.97, 0.02, 1.9), (5.97, 0.02, 1.78), (5.92, -0.05, 1.72), (5.87, -0.11, 1.72)],
                0.008,
                BRASS,
                6,
                0.03,
            )


def inside(t: Train) -> None:
    """What shows through her openings and windows: the boards of the floor, the varnished walls that close the cabin off, and
    the seats: slatted benches in the open part, rattan ones behind the windows."""
    wide = W - 0.07
    t.box((1.8, 5.78), (-wide, wide), (0.93, FLOORED), FLOOR)
    t.box((-5.78, CABIN[0]), (-wide, wide), (0.93, FLOORED), FLOOR)
    t.box((CABIN[0], 1.8), (-wide, wide), (0.93, FLOORED), FLOOR.shaded(0.8))
    for a, b in ((5.78, 6.0), (-6.0, -5.78)):
        t.box((a, b), (-1.0, 1.0), (0.93, FLOORED), FLOOR)
    with t.fine():
        for k in range(1, 30):
            y = -wide + 2 * wide * k / 30
            for a, b in ((1.84, 5.78), (-5.78, CABIN[0])):
                t.face(
                    [
                        (a, y - 0.0025, FLOORED + 0.0008),
                        (b, y - 0.0025, FLOORED + 0.0008),
                        (b, y + 0.0025, FLOORED + 0.0008),
                        (a, y + 0.0025, FLOORED + 0.0008),
                    ],
                    FLOOR.shaded(0.4),
                    (0, 0, 1),
                )
    _bulkhead(t, CABIN[1] - 0.05, CABIN[1], 1)
    _bulkhead(t, CABIN[0], CABIN[0] + 0.05, -1)
    for k in range(4):
        for a, b in ((0.31, 1.1), (-1.1, -0.31)):
            _bench(t, 1.97 + 0.75 * k, a, b)
    for k in range(8):
        for a, b in ((0.3, 1.15), (-1.15, -0.3)):
            _settee(t, -4.52 + 0.8 * k, a, b)


def _bulkhead(t: Train, a: float, b: float, way: int) -> None:
    """A wall across her with a door between two windows; `way` is where its platform lies."""
    wide, top = W - 0.07, HEAD + 0.1
    holes = [(-1.03, -0.48, 1.74, 2.5), (-0.25, 0.25, 1.7, 2.42), (0.48, 1.03, 1.74, 2.5)]
    t.wall("front", b, (-wide, wide), (FLOORED, top), CHERRY, holes, (9.0, 9.0))
    t.wall("back", a, (-wide, wide), (FLOORED, top), CHERRY, holes, (9.0, 9.0))
    for p, q, low, high in holes:
        x = (a + b) / 2
        t.face([(x, p, low), (x, q, low), (x, q, high), (x, p, high)], WINDOW, (way, 0, 0))
        t.face([(a, p, low), (a, q, low), (b, q, low), (b, p, low)], CHERRY.shaded(0.7), (0, 0, 1))
        for y, inward in ((p, 1), (q, -1)):
            t.face(
                [(a, y, low), (b, y, low), (b, y, high), (a, y, high)],
                CHERRY.shaded(0.7),
                (0, inward, 0),
            )
    name, at = ("front", b) if way > 0 else ("back", a)
    with t.fine():
        for p, q, low, high in holes:
            t.moulding(
                name,
                at,
                rect(p - 0.012, q + 0.012, low - 0.012, high + 0.012),
                half_round(0.03, 0.012),
                CHERRY.shaded(1.15),
            )
        t.moulding(
            name,
            at,
            [(-0.36, FLOORED), (-0.36, 2.52), (0.36, 2.52), (0.36, FLOORED)],
            half_round(0.05, 0.018),
            CHERRY.shaded(1.15),
            closed=False,
        )
        t.moulding(
            name, at, rect(-0.26, 0.26, 1.08, 1.6), half_round(0.022, 0.01), CHERRY.shaded(1.15)
        )
        for c in (-0.755, 0.755):
            t.moulding(
                name,
                at,
                rect(c - 0.26, c + 0.26, 1.08, 1.62),
                half_round(0.022, 0.01),
                CHERRY.shaded(1.15),
            )
        x = at + way * 0.035
        t.tube((x, 0.3, 1.5), (x, 0.3, 1.72), 0.01, BRASS, 8)
        for z in (1.51, 1.71):
            t.tube((at, 0.3, z), (x, 0.3, z), 0.008, BRASS, 8)


def _bench(t: Train, x: float, a: float, b: float) -> None:
    """A seat of slats for two whose back swings over for the way home: x is where its back's top is, `a` and `b` its ends."""
    c, wide = (a + b) / 2, b - a
    foot, top = Vector((x + 0.155, c, 1.43)), Vector((x, c, 1.872))
    t.bar([foot, top], 0.026, wide, SLATS, (0, 1, 0))
    t.box((x + 0.15, x + 0.57), (a, b), (1.376, 1.404), SLATS.shaded(0.95))
    out = -1 if c < 0 else 1
    near = b if out > 0 else a
    with t.fine():
        up = (top - foot).normalized()
        aside = Vector((up.z, 0, -up.x))
        for k in range(1, 7):
            at = foot.lerp(top, k / 7)
            for w in (-1, 1):
                p, q = at - up * 0.005 + aside * w * 0.0138, at + up * 0.005 + aside * w * 0.0138
                t.face(
                    [(p.x, a, p.z), (p.x, b, p.z), (q.x, b, q.z), (q.x, a, q.z)],
                    SLATS.shaded(0.35),
                    aside * w,
                )
        for k in range(1, 6):
            u = x + 0.15 + 0.07 * k
            t.face(
                [
                    (u - 0.005, a, 1.4048),
                    (u + 0.005, a, 1.4048),
                    (u + 0.005, b, 1.4048),
                    (u - 0.005, b, 1.4048),
                ],
                SLATS.shaded(0.35),
                (0, 0, 1),
            )
        for y in (a - 0.004, b + 0.004):
            t.bar(
                [(x - 0.006, y, 1.89), (x + 0.15, y, 1.445), (x + 0.25, y, 1.33)],
                0.03,
                0.014,
                CAST,
                (0, 1, 0),
            )
            t.bar([(x + 0.14, y, 1.362), (x + 0.58, y, 1.362)], 0.034, 0.016, CAST, (0, 1, 0))
        for y in (a + 0.06, b - 0.06):
            for u, v in ((0.28, 0.14), (0.42, 0.56)):
                t.bar(
                    [(x + u, y, 1.2), (x + (u + v) / 2, y, 1.06), (x + v, y, 0.985)],
                    0.026,
                    0.022,
                    CAST,
                    (0, 1, 0),
                )
            if abs(y - near) < 0.07:
                _rosette(t, x + 0.35, y, 1.255)
            else:
                t.box((x + 0.27, x + 0.43), (y - 0.012, y + 0.012), (1.17, 1.35), CAST)


def _rosette(t: Train, x: float, y: float, z: float) -> None:
    """The cast rose in the side of a seat."""
    t.sheet(
        "side", circle(x, z, 0.098, 18), (y - 0.01, y + 0.01), CAST, holes=[circle(x, z, 0.068, 12)]
    )
    for k in range(6):
        turn = math.tau * k / 6
        u, v = math.cos(turn), math.sin(turn)
        t.bar(
            [(x + 0.02 * u, y, z + 0.02 * v), (x + 0.072 * u, y, z + 0.072 * v)],
            0.022,
            0.014,
            CAST,
            (0, 1, 0),
        )
    t.tube((x, y - 0.014, z), (x, y + 0.014, z), 0.026, CAST.shaded(1.1), 8)


def _settee(t: Train, x: float, a: float, b: float) -> None:
    """A seat behind the windows, of woven rattan over springs on two cast legs, bound along its edges, with a brass grip on
    the aisle's corner of its back."""
    rear = [(0.13, 1.3), (0.05, 1.56), (-0.02, 1.79), (-0.032, 1.845)]
    top = [(-0.022, 1.88), (0.01, 1.893), (0.042, 1.876), (0.056, 1.84)]
    seat = [
        (0.09, 1.69),
        (0.145, 1.52),
        (0.195, 1.43),
        (0.24, 1.418),
        (0.4, 1.428),
        (0.5, 1.424),
        (0.562, 1.4),
    ]
    shape = [
        (x + u, z) for u, z in (*rear, *top, *seat, (0.585, 1.36), (0.572, 1.31), (0.54, 1.29))
    ]
    middle = Vector((x + 0.12, 1.45))
    for (u, v), (p, q) in pairwise([*shape, shape[0]]):
        way = Vector((q - v, u - p))
        out = (
            way
            if way.dot(Vector(((u + p) / 2, (v + q) / 2)) - middle) > 0 or len(shape) < 3
            else -way
        )
        if u > x + 0.06 and 1.41 < (v + q) / 2 < 1.8:
            out = Vector((abs(way.x), abs(way.y)))
        t.face([(u, a, v), (u, b, v), (p, b, q), (p, a, q)], RATTAN, (out.x, 0, out.y))
    for y, way in ((a, -1), (b, 1)):
        t.face([(u, y, v) for u, v in shape], RATTAN.shaded(0.82), (0, way, 0))
        t.box(
            (x + 0.26, x + 0.46),
            (y - way * 0.09, y - way * 0.06),
            (FLOORED, 1.31),
            CAST.shaded(0.8),
        )
    with t.fine():
        edge = shape[2:-2]
        for y in (a, b):
            t.pipe([(u, y, v) for u, v in edge], 0.009, RATTAN.shaded(0.7), 5, 0.0)
        for y in (a + 0.075, b - 0.075):
            t.box(
                (x + 0.16, x + 0.56),
                (y - 0.022, y + 0.022),
                (FLOORED, FLOORED + 0.03),
                CAST.shaded(0.8),
                0.006,
            )
        y, w = (a, 0.05) if a > 0 else (b, -0.05)
        grip = [
            (0.01, y + w * 0.3, 1.87),
            (0.0, y - w * 0.4, 1.905),
            (0.0, y + w, 1.955),
            (0.0, y + 2.2 * w, 1.94),
            (0.01, y + 2.6 * w, 1.885),
        ]
        t.pipe([(x + u, v, z) for u, v, z in grip], 0.009, BRASS, 6, 0.02)


HOOD = (
    (5.0, 3.45, 5.0, 3.72),
    (5.35, 3.42, 5.37, 3.67),
    (5.6, 3.335, 5.64, 3.59),
    (5.8, 3.2, 5.86, 3.49),
    (5.95, 3.06, 6.03, 3.37),
    (6.05, 2.98, 6.15, 3.23),
    (6.1, 2.95, 6.225, 3.055),
)
"""The roof's raised middle where it comes down over an end like a hood: how far along and how high its edge is, then its
crown."""
REACH = 0.78
"""How far out that roof goes."""
STEPS = (0.0, 0.035, 0.09, 0.16, 0.25, 0.36, 0.49, 0.63)
"""How far in from its edge the lower roof bends."""
ALONG = tuple(-5.4 + 0.9 * k for k in range(13))
PANES = (
    (4.421, 4.805),
    (3.973, 4.375),
    (3.425, 3.811),
    (2.979, 3.383),
    (2.42, 2.813),
    (1.969, 2.387),
    (1.15, 1.73),
    (0.3, 0.8),
    (-0.38, 0.05),
    (-0.86, -0.42),
    (-1.4, -0.97),
    (-1.88, -1.44),
    (-2.43, -2.0),
    (-2.9, -2.47),
    (-3.45, -3.02),
    (-3.93, -3.49),
    (-4.58, -4.05),
)
"""The panes of milky glass along the raised middle."""


def _rise(d: float) -> float:
    """How high the lower roof is so far in from its edge."""
    return 2.888 + 0.337 * math.sin(math.pi / 2 * min(1.0, d / 0.63))


def _edge(d: float, z: float | None = None) -> list[Point]:
    """The line round the lower roof so far in from its edge."""
    r = max(0.03, 0.42 - 0.62 * d)
    return _at(_loop(6.2 - d, EAVE[1] - d, (r, r), 8, ALONG), _rise(d) if z is None else z)


def _hood_rows() -> list[tuple[float, float, float, float]]:
    """Where the upper roof is along her, back to front: how far along and how high its edge is, and its crown."""
    edges = curved([(row[0], row[1]) for row in HOOD], 3)
    crowns = curved([(row[2], row[3]) for row in HOOD], 3)
    ahead = [(*a, *b) for a, b in zip(edges, crowns, strict=True)]
    middle = [(x, 3.45, x, 3.72) for x in (-4.0, -3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0, 4.0)]
    return [*((-a, b, -c, d) for a, b, c, d in reversed(ahead)), *middle, *ahead]


def _over(row: tuple[float, float, float, float], turn: float, lift: float = 0.0) -> Vector:
    """A point of the upper roof on one of its rows, `turn` degrees over from its crown."""
    (a, low, b, high), share = row, math.sin(math.radians(turn))
    up = max(0.0, 1.0 - share**2) ** 0.4
    return Vector((a + (b - a) * up, REACH * share, low + (high - low) * up + lift))


def roof(t: Train) -> None:
    """Her canvas roof: the lower part rising in a curve from the eaves all round, the raised middle with panes of milky glass
    along its sides, and the roof of that, which comes down over both ends."""
    rows = [_edge(d) for d in STEPS]
    with t.tinted(patches(0.7, 0.07, 3.0)):
        for low, high in pairwise(rows):
            _band(t, low, high, CANVAS, 1.2)
    _band(t, _edge(0.0, 2.846), rows[0], RED.shaded(0.95))
    wall = _loop(END, W, ROUND)
    _band(
        t,
        _at(wall, HEAD + 0.09),
        _at(_loop(6.19, EAVE[1] - 0.01, (0.4, 0.4)), 2.848),
        RED.shaded(0.6),
        -3.0,
    )
    with t.fine():
        _band(t, _edge(0.0, 2.872), _edge(-0.006, 2.88), RED.shaded(1.1), -1.0)
        _band(t, _edge(-0.006, 2.88), _edge(0.0, 2.89), RED.shaded(1.15), 1.0)
        for z, out, tall in ((2.785, 0.01, 0.016), (2.822, 0.018, 0.02)):
            grown = _loop(END + out, W + out, (ROUND[0] + out, ROUND[1] + out))
            _band(t, _at(wall, z), _at(grown, z + 0.004), RED, -2.0)
            _band(t, _at(grown, z + 0.004), _at(grown, z + tall - 0.004), RED.shaded(1.06))
            _band(t, _at(grown, z + tall - 0.004), _at(wall, z + tall), RED.shaded(1.1), 2.0)
    for s in (1, -1):
        with side(t, s):
            _raised_side(t)
    rows = _hood_rows()
    turns = [-90 + 180 * i / 16 for i in range(17)]
    with t.tinted(patches(0.8, 0.07, 9.0)):
        for one, two in pairwise(rows):
            for a, b in pairwise(turns):
                corners = [_over(one, a), _over(two, a), _over(two, b), _over(one, b)]
                t.face(
                    corners,
                    CANVAS,
                    (corners[0] + corners[2]) / 2 - Vector(((one[0] + two[0]) / 2, 0.0, 2.2)),
                )
    for one, two in pairwise(rows):
        for turn, y in ((-90, -1), (90, 1)):
            a, b = _over(one, turn), _over(two, turn)
            down = Vector((0.0, -0.012 * y, -0.036))
            t.face([a, b, b + down, a + down], CANVAS.shaded(0.94), (0, y, 0))
            with t.fine():
                lift = Vector((0.0, 0.0012 * y, 0.0))
                t.face([p + lift for p in (a, b, b + down, a + down)], RIM, (0, y, 0))
    for row, x in ((rows[0], -1), (rows[-1], 1)):
        for a, b in pairwise(turns):
            p, q = _over(row, a), _over(row, b)
            t.face([p, q, (q.x - 0.03 * x, q.y, 2.92), (p.x - 0.03 * x, p.y, 2.92)], RIM, (x, 0, 0))
    _canvas_seams(t, rows)
    for s in (1, -1):
        with side(t, s):
            _climb(t)
    for y in (-0.21, 0.21):
        with t.leaning((4.92, y, 3.7), (0.05, y * 0.55, 1.0)):
            t.box((-0.13, 0.13), (-0.13, 0.13), (-0.02, 0.05), DIM, 0.012)
            with t.fine():
                t.box((-0.15, 0.15), (-0.15, 0.15), (0.045, 0.058), TRUCK.shaded(0.85), 0.004)


def _raised_side(t: Train) -> None:
    """The left side of the raised middle: painted boards with the panes in their frames, closed towards each end under the
    hood."""
    y, low, high = DECK[0], DECK[1] - 0.02, DECK[2] + 0.02
    paint = RED.shaded(0.86)
    t.face([(-4.95, y, low), (4.95, y, low), (4.95, y, high), (-4.95, y, high)], paint, (0, 1, 0))
    for x in (1, -1):
        foot = [(4.95, low), (5.62, low), (5.82, 3.15), (5.95, 3.06), (6.04, 2.94)]
        top = [(a - 0.015, b + 0.05) for a, b, _, _ in reversed(HOOD[1:6])]
        t.face([(x * u, y, z) for u, z in (*foot, *top, (4.95, high))], paint, (0, 1, 0))
        with t.fine():
            t.tube((x * 5.0, y + 0.012, 3.2), (x * 5.0, y + 0.012, 3.46), 0.013, DARK, 8)
    for a, b in PANES:
        z0, z1 = 3.228, 3.375
        t.face(
            [(a, y + 0.001, z0), (b, y + 0.001, z0), (b, y + 0.001, high), (a, y + 0.001, high)],
            OPAL,
            (0, 1, 0),
        )
        with t.fine():
            t.face([(x, y + 0.002, z) for x, z in rect(a, b, z1, high)], paint, (0, 1, 0))
            frame = [(-0.022, 0.0), (-0.022, 0.012), (0.004, 0.01), (0.004, 0.0)]
            t.moulding("left", y, rect(a, b, z0, z1), frame, SASH)
            with t.tinted(patches(0.045, 0.34, 7.0 + a)):
                t.wall(
                    "left",
                    y + 0.002,
                    (a + 0.003, b - 0.003),
                    (z0 + 0.003, z1 - 0.003),
                    OPAL,
                    (),
                    (0.037, 0.037),
                )
    for (_, a), (b, _) in pairwise(PANES[::-1]):
        if b - a > 0.08:
            c = (a + b) / 2
            t.box((c - 0.034, c + 0.034), (y, y + 0.03), (_rise(0.6), high), SHADED)


def _canvas_seams(t: Train, rows: Sequence[tuple[float, float, float, float]]) -> None:
    """Where the sheets of her canvas lap over each other, and the tacks along its edge."""
    with t.fine():
        for k in range(9):
            x = -4.8 + 1.2 * k
            line = [_over((x, 3.45, x, 3.72), -90 + 180 * i / 16, 0.0015) for i in range(17)]
            t.bar(line, 0.03, 0.004, CANVAS.shaded(0.93), (0, 0.001, 1))
            for y in (1, -1):
                line = [(x + 0.6, y * (EAVE[1] - d), _rise(d) + 0.0015) for d in STEPS]
                t.bar(line, 0.03, 0.004, CANVAS.shaded(0.93), (0, 0.001 * y, 1))


def _climb(t: Train) -> None:
    """The slats on a side of the roof that lead up to the trolley, on two bent irons, and the grip over them."""
    with t.fine():
        for x in (1.42, 1.8):
            line = [
                (x + 0.18 * d, EAVE[1] - d, _rise(d) + 0.02)
                for d in (0.07, 0.16, 0.26, 0.38, 0.5, 0.57)
            ]
            t.bar(line, 0.024, 0.012, IRON, (0, 0.5, 1))
            for d in (0.1, 0.52):
                t.box(
                    (x + 0.18 * d - 0.012, x + 0.18 * d + 0.012),
                    (EAVE[1] - d - 0.012, EAVE[1] - d + 0.012),
                    (_rise(d) - 0.01, _rise(d) + 0.02),
                    IRON,
                )
        for k in range(5):
            d = 0.1 + 0.105 * k
            x = 1.3 + 0.18 * d
            t.box(
                (x, x + 0.58),
                (EAVE[1] - d - 0.018, EAVE[1] - d + 0.018),
                (_rise(d) + 0.026, _rise(d) + 0.046),
                WOOD,
                0.004,
            )
        for x in (1.58, -0.52):
            grip = [
                (x, 0.735, 3.47),
                (x + 0.005, 0.735, 3.545),
                (x + 0.045, 0.73, 3.568),
                (x + 0.225, 0.73, 3.568),
                (x + 0.265, 0.735, 3.545),
                (x + 0.27, 0.735, 3.47),
            ]
            t.pipe(grip, 0.0085, IRON, 8, 0.02)
            for u in (x, x + 0.27):
                t.turned(
                    (u, 0.735, 3.51),
                    (u, 0.735, 9),
                    [(0.0, 0.028), (0.008, 0.024), (0.01, 0.0085)],
                    IRON,
                    10,
                )


SIGN_WORDS = "LONG BEACH"


def _curve_of_sign(p: Vector) -> Point:
    return (p.x - 0.19 * (p.y / 0.93) ** 2, p.y, p.z)


def end_sign(t: Train) -> None:
    """The board over the front, bent as the roof is, that says where she runs."""
    x, low, high, wide = 6.35, 2.94, 3.17, 0.93
    marks = [-wide, -wide + 0.055, *(-0.8 + 0.16 * k for k in range(11)), wide - 0.055, wide]
    with t.bent(_curve_of_sign):
        for a, b in pairwise(marks):
            p, q = (0.06 if abs(v) > wide - 0.01 else 0.0 for v in (a, b))
            front = [(x, a, low + p), (x, b, low + q), (x, b, high - q), (x, a, high - p)]
            t.face(front, SIGN, (1, 0, 0))
            t.face([(x - 0.028, y, z) for _, y, z in front], SIGN, (-1, 0, 0))
            for i, j, up in ((0, 1, -1), (3, 2, 1)):
                t.face(
                    [front[i], front[j], (x - 0.028, *front[j][1:]), (x - 0.028, *front[i][1:])],
                    SIGN.shaded(1.2),
                    (0, 0, up),
                )
        for y, way in ((-wide, -1), (wide, 1)):
            t.face(
                [
                    (x, y, low + 0.06),
                    (x, y, high - 0.06),
                    (x - 0.028, y, high - 0.06),
                    (x - 0.028, y, low + 0.06),
                ],
                SIGN,
                (0, way, 0),
            )
        with only_afar(t, SIGN, 0.5):
            for a, b in pairwise(marks[2:-2]):
                if abs(a + b) > 0.2:
                    t.face(
                        [(x + 0.0006, y, z) for y, z in rect(a, b, low + 0.055, high - 0.055)],
                        WHITE,
                        (1, 0, 0),
                    )
        with t.fine():
            t.lettering(
                SIGN_WORDS,
                "front",
                x + 0.002,
                (0.0, (low + high) / 2),
                0.165,
                WHITE,
                "slab",
                1.66,
                depth=0.002,
                bold=0.01,
            )
            for y in (-0.6, 0.0, 0.6):
                t.box((x - 0.05, x - 0.028), (y - 0.014, y + 0.014), (2.9, 3.1), IRON, 0.003)
                t.box((x - 0.16, x - 0.03), (y - 0.014, y + 0.014), (2.9, 2.912), IRON, 0.003)


def side_sign(t: Train, s: int) -> None:
    """The board on two irons over the roof's edge along the closed part."""
    a, b, low, high = -3.44, 0.3, 3.02, 3.255
    c, y = (a + b) / 2, 1.262
    board = rounded(rect(a, b, low, high), 0.055, 3)
    with side(t, s):
        t.sheet("side", board, (y - 0.028, y), SIGN)
        with only_afar(t, SIGN, 0.5):
            for p, q in ((c - 1.7, c - 0.22), (c + 0.02, c + 1.7)):
                t.face(
                    [(x, y + 0.0006, z) for x, z in rect(p, q, low + 0.055, high - 0.055)],
                    WHITE,
                    (0, 1, 0),
                )
        with t.fine():
            for x in (-2.607, -0.535):
                iron = [
                    (x, y - 0.035, high - 0.05),
                    (x, y - 0.035, 2.96),
                    (x, y - 0.12, _rise(0.19) + 0.008),
                ]
                t.bar(iron, 0.03, 0.01, IRON, (0, 1, 0.2))
                for z in (low + 0.05, high - 0.05):
                    nut(t, (x, y, z), (0, 1, 0), SIGN.shaded(1.5), 0.01)
    with t.fine():
        t.lettering(
            SIGN_WORDS,
            "left" if s > 0 else "right",
            s * (y + 0.002),
            (c, (low + high) / 2),
            0.172,
            WHITE,
            "slab",
            3.42,
            depth=0.002,
            bold=0.01,
        )


def lamps(t: Train) -> None:
    """The pair of plated shades over the front's board that light it at night, on their post under a wire guard, and the red
    lamp hung on the hooks of the hindmost dash."""
    x = 6.09
    t.box((x - 0.045, x + 0.045), (-0.055, 0.055), (3.24, 3.325), JAPAN, 0.01)
    plate = NICKEL.shaded(0.84).as_("metal")
    for y in (-0.086, 0.086):
        with t.moved(x, y, 3.395, 12.0 if y < 0 else -12.0, "X"):
            shade = [
                (0.0, 0.104),
                (0.02, 0.102),
                (0.045, 0.088),
                (0.068, 0.06),
                (0.081, 0.028),
                (0.084, 0.0),
            ]
            t.turned((0, 0, 0), (0, 0, 1), shade, plate, 20, caps=False)
            inner = [(0.0, 0.1), (0.04, 0.082), (0.072, 0.03), (0.075, 0.0)]
            t.turned((0, 0, 0), (0, 0, 1), inner[::-1], WHITE, 20, caps=False)
            with t.fine():
                t.ball((0.0, 0.0, 0.01), 0.032, OPAL, 10)
                t.tube((0.0, 0.0, 0.03), (0.0, 0.0, 0.074), 0.017, BRASS, 8)
    with t.fine():
        t.tube((x, 0.0, 3.32), (x, 0.0, 3.43), 0.015, JAPAN, 8)
        t.tube((x, -0.09, 3.43), (x, 0.09, 3.43), 0.01, JAPAN, 8)
        for u in (0.06, -0.05):
            at, foot = x + u, 3.13 if u > 0 else 3.25
            hoop = [
                (at, -0.215, foot),
                (at, -0.215, 3.45),
                (at, -0.15, 3.5),
                (at, 0.15, 3.5),
                (at, 0.215, 3.45),
                (at, 0.215, foot),
            ]
            t.pipe(hoop, 0.0052, IRON, 6, 0.05)
        for y in (-0.215, 0.215):
            t.turned(
                (x + 0.06, y, 3.2),
                (x + 0.12, y, 3.3),
                [(0.0, 0.024), (0.026, 0.02), (0.03, 0.0)],
                IRON,
                10,
                caps=False,
            )
    z = 1.44
    with t.moved(-END - 0.085, -0.62, 0.0):
        t.box((-0.06, 0.06), (-0.075, 0.075), (z, z + 0.17), JAPAN, 0.012)
        t.turned(
            (0, 0, z + 0.17),
            (0, 0, 9),
            [(0.0, 0.055), (0.03, 0.05), (0.04, 0.03), (0.07, 0.03), (0.08, 0.042), (0.095, 0.0)],
            JAPAN,
            12,
            caps=False,
        )
        t.turned(
            (-0.058, 0, z + 0.085),
            (-9, 0, z + 0.085),
            [(0.0, 0.062), (0.018, 0.062), (0.022, 0.052)],
            BRASS,
            16,
            caps=False,
        )
        t.turned(
            (-0.058, 0, z + 0.085),
            (-9, 0, z + 0.085),
            [(0.016, 0.053), (0.032, 0.036), (0.038, 0.0)],
            Paint((214, 36, 26), "glass"),
            16,
            caps=False,
        )
        with t.fine():
            t.pipe(
                [
                    (0.0, -0.07, z + 0.16),
                    (0.03, -0.075, z + 0.23),
                    (0.045, 0.0, z + 0.262),
                    (0.03, 0.075, z + 0.23),
                    (0.0, 0.07, z + 0.16),
                ],
                0.005,
                IRON,
                6,
                0.03,
            )
            t.turned(
                (0, 0, z),
                (0, 0, -9),
                [(0.0, 0.058), (0.012, 0.058), (0.016, 0.0)],
                JAPAN,
                12,
                caps=False,
            )
            t.pipe(
                [
                    (0.085, 0.0, z + 0.25),
                    (0.05, 0.0, z + 0.245),
                    (0.038, 0.0, z + 0.262),
                    (0.042, 0.0, z + 0.285),
                ],
                0.006,
                IRON,
                6,
                0.0,
            )


def trolley(t: Train) -> None:
    """The trolley on its board along the roof's middle: a base that turns, the barrel of springs that pushes the pole up,
    the pole reaching back to the wire with a wheel in its harp, and the rope that hangs from it to the dash."""
    foot, tip = Vector((0.1, 0.0, 3.85)), Vector((TIP[0], 0.0, TIP[1]))
    way = (tip - foot).normalized()
    t.box((-0.62, 0.92), (-0.15, 0.15), (3.728, 3.765), WOOD, 0.006)
    with t.fine():
        for x in (-0.45, 0.1, 0.75):
            t.box((x - 0.05, x + 0.05), (-0.25, 0.25), (3.695, 3.735), WOOD.shaded(0.85), 0.005)
        for y in (-0.05, 0.05):
            t.box((-0.615, 0.915), (y - 0.002, y + 0.002), (3.7645, 3.7658), WOOD.shaded(0.4))
    t.turned(
        (0.1, 0, 3.764),
        (0.1, 0, 9),
        [(0.0, 0.13), (0.014, 0.13), (0.02, 0.085), (0.05, 0.07), (0.055, 0.0)],
        IRON,
        20,
        caps=False,
    )
    t.turned(
        (0.2, 0, 3.835),
        (9, 0, 3.822),
        [(0.0, 0.0), (0.0, 0.05), (0.56, 0.05), (0.6, 0.03), (0.6, 0.0)],
        IRON,
        14,
        caps=False,
    )
    with t.fine():
        for a in (45, 135, 225, 315):
            p = (0.1 + 0.105 * math.cos(math.radians(a)), 0.105 * math.sin(math.radians(a)), 3.778)
            nut(t, p, (0, 0, 1), BARS, 0.014)
        t.coil((0.26, 0, 3.834), (0.74, 0, 3.824), 0.053, 13, 0.0085, BARS)
        for x in (0.21, 0.75):
            t.turned(
                (x, 0, 3.835),
                (9, 0, 3.822),
                [(0.0, 0.03), (0.0, 0.064), (0.03, 0.064), (0.03, 0.03)],
                BARS,
                14,
                caps=False,
            )
        t.ball((0.83, 0, 3.822), 0.03, BARS, 10)
        for y in (-0.055, 0.055):
            t.bar([(0.3, y, 3.835), (0.1, y, 3.85), (-0.1, y, 3.845)], 0.05, 0.014, BARS, (0, 1, 0))
        t.tube((0.1, -0.085, 3.85), (0.1, 0.085, 3.85), 0.022, BARS, 10)
        t.tube((-0.05, 0, 3.83), (-0.46, 0, 3.822), 0.014, BARS, 8)
        t.ball((-0.47, 0, 3.822), 0.026, BARS, 8)
        socket = [
            (0.0, 0.02),
            (0.0, 0.036),
            (0.2, 0.034),
            (0.22, 0.044),
            (0.27, 0.044),
            (0.29, 0.034),
            (0.5, 0.031),
            (0.52, 0.02),
        ]
        t.turned(foot + way * 0.06, tip, socket, BARS, 12, caps=False)
    reach = (tip - foot).length
    pole = [(0.0, 0.032), (reach * 0.5, 0.03), (reach - 0.1, 0.027)]
    t.turned(foot, tip, pole, Paint((38, 37, 38), "matte"), 8, caps=False)
    harp = tip - way * 0.17
    with t.fine():
        t.turned(
            harp,
            tip,
            [(0.0, 0.02), (0.0, 0.032), (0.07, 0.032), (0.075, 0.02)],
            BRASS,
            12,
            caps=False,
        )
        for y in (-0.034, 0.034):
            t.bar(
                [
                    harp + way * 0.05 + Vector((0, y * 0.6, 0)),
                    harp + way * 0.1 + Vector((0, y, 0)),
                    tip + Vector((0, y, 0)),
                ],
                0.036,
                0.01,
                BRASS,
                (0, 1, 0),
            )
        t.tube(tip + Vector((0, -0.045, 0)), tip + Vector((0, 0.045, 0)), 0.013, BARS, 8)
    wheel = [
        (-0.024, 0.0),
        (-0.024, 0.08),
        (-0.012, 0.085),
        (0.0, 0.066),
        (0.012, 0.085),
        (0.024, 0.08),
        (0.024, 0.0),
    ]
    t.turned(tip, tip + Vector((0, 1, 0)), wheel, BRASS, 18, caps=False)
    with t.fine():
        start, dash = tip - way * 0.2, Vector((-6.17, 0.3, 1.76))
        hood = Vector((-6.4, 0.27, 3.21))
        sag = [
            start,
            start.lerp(hood, 0.35) + Vector((0, 0, -0.07)),
            start.lerp(hood, 0.7) + Vector((0, 0, -0.06)),
            hood,
        ]
        t.pipe(
            [
                *curved(sag, 5),
                *curved([hood, hood.lerp(dash, 0.5) + Vector((-0.04, 0, 0)), dash], 3)[1:],
            ],
            0.0065,
            ROPE,
            6,
            0.0,
        )
        t.box((-6.12, -6.06), (0.285, 0.315), (1.7, 1.8), BRASS, 0.004)
        t.bar([(-6.13, 0.3, 1.7), (-6.13, 0.3, 1.82)], 0.016, 0.014, BRASS, (1, 0, 0))


def _stroke(
    t: Train,
    side_: str,
    at: float,
    line: Sequence[tuple[float, float]],
    wide: float,
    paint: Paint = GOLD,
) -> None:
    """A stroke of a brush on a side of her, thinner towards its ends."""
    way = 1 if side_ == "left" else -1
    spots, n = [Vector(p) for p in line], len(line)
    pairs = []
    for i, p in enumerate(spots):
        along = (spots[min(i + 1, n - 1)] - spots[max(i - 1, 0)]).normalized()
        half = wide / 2 * (0.35 + 0.65 * math.sin(math.pi * (0.12 + 0.76 * i / (n - 1))))
        across = Vector((-along.y, along.x)) * half
        pairs.append((p + across, p - across))
    for (a, b), (c, d) in pairwise(pairs):
        t.face([(q.x, way * at, q.y) for q in (a, b, d, c)], paint, (0, way, 0))


def _curl(
    c: tuple[float, float], big: float, small: float, start: float, sweep: float, n: int = 14
) -> Outline:
    """A spiral about a middle, from one radius to another."""
    spots = []
    for i in range(n + 1):
        a, r = math.radians(start + sweep * i / n), big + (small - big) * i / n
        spots.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    return spots


def writing(t: Train) -> None:
    """What the painters put on her sides in gold: the railway's name between two numbers, a scroll at each end of it, the
    lines along the sill and the panel under the open part."""
    name = (
        ("PACIFIC", -2.727, 1.11),
        ("ELECTRIC", -1.32, 1.37),
        ("RY.", -0.318, 0.38),
        ("CO.", 0.198, 0.4),
    )
    middle = -1.5
    for s, face in ((1, "left"), (-1, "right")):

        def spot(x: float, s: int = s) -> float:
            """Where on the left what stands at x on the right has to stand to be read from the front."""
            return x if s < 0 else 2 * middle - x

        at = W + 0.0055
        with only_afar(t, RED, 0.38, 0.001):
            for x, wide in ((-3.853, 0.5), (0.93, 0.5), *((x, wide - 0.06) for _, x, wide in name)):
                t.face(
                    [
                        (u, s * (W + 0.0004), z)
                        for u, z in rect(spot(x) - wide / 2, spot(x) + wide / 2, 1.25, 1.35)
                    ],
                    GOLD,
                    (0, s, 0),
                )
        with t.fine():
            for x in (-3.853, 0.93):
                t.lettering(
                    "219", face, s * at, (spot(x), 1.3), 0.15, GOLD, "slab", 0.54, depth=0.002
                )
            for word, x, wide in name:
                t.lettering(
                    word, face, s * at, (spot(x), 1.3), 0.128, GOLD, "clarendon", wide, depth=0.002
                )
            y = W + 0.0128
            for z in (0.948, 0.85):
                for a, b in ((CABIN[0] + 0.02, CABIN[1] - 0.03),):
                    t.face(
                        [
                            (a, s * y, z - 0.0045),
                            (b, s * y, z - 0.0045),
                            (b, s * y, z + 0.0045),
                            (a, s * y, z + 0.0045),
                        ],
                        GOLD,
                        (0, s, 0),
                    )
            loop = rounded(rect(2.34, 4.36, 0.806, 0.918), 0.045, 4)
            for a, b in pairwise([*loop, loop[0]]):
                _stroke(t, face, y, [a, tuple((Vector(a) + Vector(b)) / 2), b], 0.013)
            for x, way in ((2.28, -1), (4.42, 1)):
                for u, r in ((0.02, 0.04), (0.13, 0.03)):
                    _stroke(
                        t, face, y, _curl((x + way * u, 0.862), r, 0.008, 90, -way * 520, 18), 0.011
                    )
                _stroke(
                    t,
                    face,
                    y,
                    [
                        (x + way * 0.05, 0.9),
                        (x + way * 0.1, 0.875),
                        (x + way * 0.14, 0.895),
                        (x + way * 0.2, 0.862),
                        (x + way * 0.27, 0.862),
                    ],
                    0.01,
                )
            for x, way in ((-4.55, 1), (1.6, -1)):
                _scroll(t, face, at, x, way)


def _scroll(t: Train, face: str, at: float, x: float, way: int) -> None:
    """A scroll at an end of the boards under the belt: two curls one over the other below a stem with a leaf."""
    _stroke(
        t,
        face,
        at,
        _curl((x + way * 0.01, 1.0), 0.075, 0.012, 180 if way < 0 else 0, way * 560, 26),
        0.015,
    )
    _stroke(t, face, at, _curl((x, 1.17), 0.05, 0.01, 0 if way < 0 else 180, -way * 500, 22), 0.013)
    _stroke(
        t,
        face,
        at,
        [
            (x - way * 0.065, 1.03),
            (x - way * 0.075, 1.09),
            (x - way * 0.03, 1.13),
            (x + way * 0.05, 1.15),
        ],
        0.013,
    )
    _stroke(
        t,
        face,
        at,
        [(x - way * 0.06, 0.98), (x - way * 0.05, 0.93), (x, 0.905), (x + way * 0.05, 0.885)],
        0.013,
    )
    _stroke(t, face, at, [(x, 1.22), (x - way * 0.006, 1.3), (x, 1.38), (x, 1.49)], 0.012)
    for z, r in ((1.27, 0.028), (1.34, 0.022)):
        for u in (-1, 1):
            _stroke(
                t,
                face,
                at,
                [
                    (x, z - 0.02),
                    (x + u * r, z),
                    (x + u * r * 0.7, z + 0.022),
                    (x + u * 0.004, z + 0.012),
                ],
                0.011,
            )


def engine() -> Train:
    t = Train()
    trucks(t)
    underframe(t)
    inside(t)
    for s in (1, -1):
        closed_side(t, s)
        open_side(t, s)
        side_sign(t, s)
    for turn, jamb in ((0.0, 4.9), (180.0, 4.8)):
        with t.moved(turn=turn):
            end(t)
            platform(t, jamb, turn > 0)
            end_sign(t)
    roof(t)
    lamps(t)
    trolley(t)
    writing(t)
    t.grime(0.22, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_red_car", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
