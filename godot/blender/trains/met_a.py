"""The Metropolitan Railway's A Class tank engine No. 23 of 1864, the first engines of London's underground, in the bright
olive green they ran in when new.

Shapes, sizes and colours are the old game's drawing's (`MetropolitanTank` in `trains.py`), measured off a photograph of
her sister No. 27. What that drawing left out, or had another way round, such as how many spokes she has, the brakes ahead
of her wheels, the motion between her frames and all that stands before her driver, is from photographs of No. 23 herself in
the London Transport Museum. x is forward from her middle, y to her left and z up from the rails.
"""

import math
import random
import sys
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from itertools import pairwise
from pathlib import Path

from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_kit import (
    COAL,
    COPPER,
    POLISHED_COPPER,
    REST,
    WHITE,
    Outline,
    Paint,
    Point,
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

OLIVE = Paint((130, 138, 56), "gloss")
SHADED = Paint((92, 98, 40))
"""The insides of her tanks and what else of the olive stands in dirt."""
YELLOW = Paint((240, 208, 112))
JET = Paint((20, 20, 23))
DULL = Paint((44, 44, 48))
SMOKY = Paint((40, 40, 45), "matte")
PIPES = Paint((42, 42, 47), "gloss")
TOPS = Paint((56, 56, 60), "matte")
FRAME = Paint((36, 35, 37))
GEAR = Paint((48, 47, 50), "iron")
RED = Paint((200, 42, 30), "gloss")
INNARDS = Paint((186, 52, 34))
"""What moves between the frames, and what ties them together there, was painted red to show up a crack."""
RODS = Paint((186, 190, 196))
BRIGHT = Paint((188, 190, 194), "metal")
BRASS = Paint((250, 196, 96), "metal")
DOME = Paint((244, 196, 98), "polish")
OLD_BRASS = Paint((206, 158, 78), "metal")
CREAM = Paint((238, 226, 184))
DIAL = Paint((244, 244, 238))
FLOORING = Paint((124, 88, 54), "matte")
WINDOW = Paint((70, 88, 104), "window")
WATER = Paint((104, 158, 158), "glass")
LENS = Paint((206, 214, 204), "glass")
FIRE = Paint((66, 26, 16), "matte")
SOOT = Paint((18, 17, 17), "matte")
BLOCKS = Paint((104, 74, 48), "matte")

DRIVERS = (0.306, -2.43)
DRIVER_R = 0.888
TRUCK = (3.984, 2.742)
TRUCK_R = 0.462
THROW = 0.305
CRANK = -107.5
TANK = (-3.57, 1.404)
TANK_Z = (1.236, 2.484)
TANK_Y = (0.6, 1.128)
BOILER = (1.98, 0.636)
"""How high the boiler's middle is and how big round."""
SMOKEBOX = (3.024, 3.876)
SMOKE_R = 0.69
CAB = -1.884
"""Where the board before the driver stands."""
BACKHEAD = -2.124
BUNKER = (-4.572, -3.918)
RIM = 2.424
FLOOR = 1.2
BEAM = 4.644
CYLINDER = (3.492, 0.93, 1.332, 0.314)
"""The middle of a cylinder, forward, out and up, and how big round."""
SLOPE = 7.125
PIPE_Z = 2.694
PIPE_Y = 0.738
CROWN = BOILER[0] + BOILER[1]


@contextmanager
def side(t: Train, s: int) -> Iterator[None]:
    """What is drawn in here for the left side stands on side s, 1 the left and -1 the right."""
    start = len(t.faces)
    yield
    if s < 0:
        t.faces[start:] = [
            (
                [Vector((p.x, -p.y, p.z)) for p in reversed(points)],
                paint._replace(tints=paint.tints[::-1]),
                fine,
            )
            for points, paint, fine in t.faces[start:]
        ]


def on_boiler(x: float, turn: float, out: float = 0.0) -> Vector:
    """A point on the boiler, `turn` degrees from its top down to the left."""
    a = math.radians(turn)
    r = BOILER[1] + out
    return Vector((x, r * math.sin(a), BOILER[0] + r * math.cos(a)))


def cup(t: Train, at: Point, big: float = 1.0, paint: Paint = BRASS) -> None:
    """A brass oil cup on its stem."""
    shape = [(0.0, 0.012), (0.012, 0.012), (0.014, 0.022), (0.05, 0.024), (0.055, 0.018)]
    shape += [(0.064, 0.018), (0.068, 0.008), (0.078, 0.009), (0.082, 0.0)]
    with t.fine():
        up = (at[0], at[1], at[2] + 1.0)
        t.turned(at, up, [(u * big, r * big) for u, r in shape], paint, 10, caps=False)


def nut(t: Train, at: Point, way: Point, paint: Paint = GEAR, r: float = 0.02) -> None:
    """A nut with the bolt's end standing out of it, a big one on its washer."""
    with t.fine():
        tip = Vector(at) + Vector(way)
        if r > 0.021:
            t.turned(at, tip, [(0.0, 1.35 * r), (0.2 * r, 1.35 * r)], paint, 10)
        t.turned(at, tip, [(0.2 * r, r), (1.15 * r, r)], paint, 6)
        t.turned(at, tip, [(1.15 * r, 0.5 * r), (1.55 * r, 0.5 * r)], paint, 4)


def heads(t: Train, points: Sequence[Point], way: Point, paint: Paint, r: float = 0.0125) -> None:
    """Rows of rivets, so many that each is only a low cone."""
    out = Vector(way).normalized()
    with t.fine():
        for p in points:
            t.turned(p, Vector(p) + out, [(0.0, r), (0.62 * r, 0.0)], paint, 6, caps=False)


def joint(
    t: Train, a: Point, b: Point, r: float, paint: Paint, n: int = 8, thick: float = 0.045
) -> None:
    """Two flanges bolted face to face where two lengths of a pipe about the line from a to b meet, the first at a."""
    start = Vector(a)
    way = (Vector(b) - start).normalized()
    rim = [(-thick / 2, r), (-0.003, r), (0.0, 0.94 * r), (0.003, r), (thick / 2, r)]
    t.turned(start, start + way, rim, paint, 28)
    for turn in (1, -1):
        spots = around(start + way * turn * thick / 2, way, 0.8 * r, n)
        t.bolts(spots, way * turn, paint, 0.1 * r)


def cock(t: Train, at: Point, way: Point, size: float = 1.0, paint: Paint = BRASS) -> None:
    """A small brass tap out of a plate, its key above it and its mouth turned down."""
    foot, out = Vector(at), Vector(way).normalized()
    up = Vector((0, 0, 1))
    body = [(0.0, 0.03), (0.01, 0.03), (0.012, 0.016), (0.09, 0.016), (0.095, 0.0)]
    with t.fine():
        t.turned(foot, foot + out, [(u * size, r * size) for u, r in body], paint, 12, caps=False)
        middle = foot + out * 0.055 * size
        plug = [(-0.03, 0.013), (-0.026, 0.02), (0.026, 0.024), (0.03, 0.013), (0.05, 0.009)]
        t.turned(middle, middle + up, [(u * size, r * size) for u, r in plug], paint, 10)
        across = out.cross(up)
        tip = middle + up * 0.048 * size
        t.bar(
            [tip - across * 0.03 * size, tip + across * 0.055 * size],
            0.009 * size,
            0.006 * size,
            paint,
        )
        mouth = foot + out * 0.085 * size
        t.tube(mouth, mouth - up * 0.055 * size, 0.009 * size, paint, 8)


# What she runs on


def frames(t: Train) -> None:
    """The plate frames inside the wheels with their axleboxes and springs, and what ties the two sides together."""
    low = 0.62
    edge = [(-4.53, 1.19), (4.53, 1.19), (4.53, 0.84), (3.05, 0.84), (1.95, 0.74), (1.35, low)]
    for x in DRIVERS:
        edge += [(x + 0.27, low), (x + 0.2, 0.47), (x - 0.2, 0.47), (x - 0.27, low)]
    edge += [(-3.5, low), (-4.53, 0.74)]
    with t.both_sides():
        t.sheet("side", edge, (0.585, 0.615), FRAME)
        for x in DRIVERS:
            t.box((x - 0.135, x + 0.135), (0.56, 0.672), (0.72, 1.06), GEAR, 0.008)
            for a in (-0.17, 0.17):
                t.box((x + a - 0.035, x + a + 0.035), (0.6, 0.655), (0.5, 1.12), FRAME, 0.006)
            t.box((x - 0.24, x + 0.24), (0.58, 0.64), (0.42, 0.485), GEAR, 0.008)
            t.spring(x, 0.645, 0.4, 0.98, GEAR, 7, 0.08, 0.056, 0.013)
            with t.fine():
                for a in (-0.475, 0.475):
                    t.tube((x + a, 0.645, 0.38), (x + a, 0.645, 0.66), 0.011, GEAR, 8)
                    t.nut((x + a, 0.645, 0.345), (x + a, 0.645, 0.375), 0.021, GEAR)
                    t.box((x + a - 0.03, x + a + 0.03), (0.612, 0.668), (0.62, 0.68), GEAR, 0.004)
        rows = [spaced((-0.62, 0.615, z), (-1.5, 0.615, z), 0.088) for z in (1.14, 0.68)]
        heads(t, [p for row in rows for p in row], (0, 1, 0), FRAME.shaded(1.25), 0.011)
        t.box((-1.42, -0.72), (0.612, 0.622), (0.7, 1.12), FRAME, 0.003)
        hole = [(-1.07 + 0.09 * math.cos(a), 0.95 + 0.05 * math.sin(a)) for a in _turns(20)]
        t.sheet("side", hole, (0.6225, 0.624), SOOT)
        with t.fine():
            rim = [(x, 0.624, z) for x, z in hole]
            t.pipe(rim, 0.007, FRAME, 6, 0, closed=True)
            t.bolts([(-1.07 + a, 0.622, 0.95) for a in (-0.15, 0.15)], (0, 1, 0), GEAR, 0.016)
    # The ash pan under the fire, between the driving wheels.
    pan = []
    for z, a, b, y in (
        (0.66, -2.02, -0.52, 0.56),
        (0.4, -1.95, -0.6, 0.5),
        (0.34, -1.9, -0.64, 0.46),
    ):
        pan.append([(a, -y, z), (b, -y, z), (b, y, z), (a, y, z)])
    t.loft(pan, SOOT.shaded(1.6))
    for x, deep in ((2.94, 0.24), (4.2, 0.1), (-4.0, 0.08)):
        t.box((x - deep / 2, x + deep / 2), (-0.585, 0.585), (0.86, 1.16), FRAME)


def _turns(n: int) -> list[float]:
    return [math.tau * k / n for k in range(n)]


def truck(t: Train) -> None:
    """The four-wheeled truck that leads her into the bends, with its own plates, boxes and springs."""
    middle = sum(TRUCK) / 2

    def hub() -> None:
        rings(t, TRUCK_R, 0.115, 40)

    for x in TRUCK:
        t.wheels(
            x, TRUCK_R, OLIVE, 9, GEAR, GEAR, (0.07, 0.05), 0.125, sides=48, dress=hub, skew=10
        )
    plate = [(2.52, 0.62), (4.21, 0.62), (4.21, 0.52)]
    for x in TRUCK:
        plate += [(x + 0.17, 0.42), (x + 0.15, 0.3), (x - 0.15, 0.3), (x - 0.17, 0.42)]
    plate += [(2.52, 0.52)]
    with t.both_sides():
        t.sheet("side", plate, (0.55, 0.578), FRAME)
        for x in TRUCK:
            t.box((x - 0.1, x + 0.1), (0.54, 0.668), (0.36, 0.56), GEAR, 0.008)
        t.spring(middle, 0.615, 0.68, 1.1, GEAR, 6, -0.09, 0.06, 0.013)
        # The link that hangs between the wheels and carries her weight across to them.
        t.box((middle - 0.05, middle + 0.05), (0.6, 0.66), (0.2, 0.86), FRAME, 0.01)
        t.turned((middle, 0.64, 0.25), (middle, 9, 0.25), [(0.0, 0.055), (0.05, 0.055)], GEAR, 20)
        nut(t, (middle, 0.69, 0.25), (0, 1, 0), GEAR, 0.026)
        t.bolts([(middle + a, 0.622, 1.02) for a in (-0.1, 0.0, 0.1)], (0, 1, 0), GEAR, 0.017)
    t.box((middle - 0.24, middle + 0.24), (-0.55, 0.55), (0.5, 0.6), FRAME, 0.01)
    t.tube((middle, 0, 0.6), (middle, 0, 0.9), 0.14, GEAR, 24)
    for s in (-1, 1):
        t.bar([(2.55, s * 0.4, 0.56), (1.55, s * 0.08, 0.6)], 0.09, 0.05, FRAME)
    t.tube((1.55, 0, 0.5), (1.55, 0, 0.78), 0.07, GEAR, 16)


def rings(t: Train, r: float, hub: float, n: int) -> None:
    """The yellow lines on a wheel: one round its boss and one where its rim meets the tyre."""
    inner = r - 0.065
    with t.fine():
        for out, a, b in ((0.1575, hub - 0.014, hub), (0.1165, inner - 0.016, inner - 0.002)):
            t.turned((0, 0, 0), (0, 1, 0), [(out, b), (out, a)], YELLOW, n, caps=False)
        t.turned(
            (0, 0, 0), (0, 1, 0), [(0.156, hub * 0.8), (0.16, hub * 0.76), (0.16, 0)], OLIVE, 28
        )
    t.turned((0, 0, 0), (0, 1, 0), [(0.18, 0.084), (0.187, 0.078), (0.187, 0)], OLIVE, 20)


def drivers(t: Train) -> list[dict[int, tuple[float, float]]]:
    """The two big pairs of driving wheels, olive with yellow lines, twenty spokes each, and where their pins are."""

    def hub() -> None:
        rings(t, DRIVER_R, 0.17, 56)

    return [
        t.wheels(
            x,
            DRIVER_R,
            OLIVE,
            20,
            GEAR,
            GEAR,
            (0.056, 0.04),
            0.2,
            THROW,
            CRANK,
            pin=0.14 if x == DRIVERS[0] else 0.07,
            sides=72,
            skew=9,
            dress=hub,
        )
        for x in DRIVERS
    ]


def local(u: float, w: float) -> tuple[float, float]:
    """Where a spot of the slanting cylinders stands: u forward from a cylinder's middle and w up from its axis, as (x, z)."""
    a = math.radians(SLOPE)
    x, _, z, _ = CYLINDER
    return x + u * math.cos(a) - w * math.sin(a), z + u * math.sin(a) + w * math.cos(a)


HEAD = -1.235
"""Where the crossheads' pins are, from the cylinders' middles."""


def rods(t: Train, pins: list[dict[int, tuple[float, float]]]) -> None:
    """The coupling rods and, outside them, the connecting rods with their big square ends, straps, keys and oil cups."""
    grey = RODS.shaded(0.86)
    for s in (-1, 1):
        lead, rear = (Vector((p[s][0], 0.0, p[s][1])) for p in pins)
        wrist_x, wrist_z = local(HEAD, 0.0)
        wrist = Vector((wrist_x, 0.0, wrist_z))
        with side(t, s):
            run = lead.x - rear.x
            with t.moved(rear.x, 0.0, rear.z):
                shank = [(0.05, -0.044), (run / 2, -0.05), (run - 0.05, -0.044)]
                bar = [*shank, *[(u, -w) for u, w in shank[::-1]]]
                t.sheet("side", bar, (0.853, 0.893), RODS, bevel=0.006)
                for at in (0.0, run):
                    boss = [(0.0, 0.115), (0.006, 0.12), (0.048, 0.12), (0.056, 0.112)]
                    t.turned((at, 0.845, 0), (at, 9, 0), boss, RODS, 28)
                    if at == 0.0:
                        cap = [(0.056, 0.07), (0.066, 0.068), (0.07, 0.05), (0.088, 0.046)]
                        t.turned((at, 0.845, 0), (at, 9, 0), cap, grey, 20)
                        nut(t, (at, 0.933, 0), (0, 1, 0), grey, 0.024)
                        lug = [(-0.05, 0.1), (0.05, 0.1), (0.032, 0.15), (-0.032, 0.15)]
                        t.sheet("side", lug, (0.855, 0.89), RODS, bevel=0.004)
                        cup(t, (at, 0.872, 0.15), 0.9)
            way = wrist - lead
            long = way.length
            with t.moved(lead.x, 0.0, lead.z, math.degrees(math.atan2(-way.z, way.x)), "Y"):
                shank = [(0.1, -0.078), (long - 0.06, -0.048), (long - 0.06, 0.048), (0.1, 0.078)]
                t.sheet("side", shank, (0.91, 0.95), RODS, bevel=0.007)
                block = rounded(
                    [
                        (-0.15, -0.115),
                        (0.13, -0.115),
                        (0.2, -0.08),
                        (0.2, 0.08),
                        (0.13, 0.115),
                        (-0.15, 0.115),
                    ],
                    [0.02, 0.02, 0.01, 0.01, 0.02, 0.02],
                    3,
                )
                t.sheet("side", block, (0.9, 0.968), RODS, bevel=0.009)
                t.turned(
                    (0, 0.968, 0),
                    (0, 9, 0),
                    [(0.0, 0.078), (0.012, 0.076), (0.016, 0.055)],
                    grey,
                    24,
                )
                nut(t, (0, 0.982, 0), (0, 1, 0), grey, 0.034)
                with t.fine():
                    for u in (-0.075, 0.078):
                        t.box(
                            (u - 0.004, u + 0.004),
                            (0.899, 0.9695),
                            (-0.114, 0.114),
                            grey.shaded(0.6),
                        )
                    for u, high in ((0.11, 0.175), (0.142, 0.155)):
                        t.box((u - 0.011, u + 0.011), (0.915, 0.95), (-0.15, high), grey, 0.004)
                    for u in (-0.115, 0.168):
                        for w, out in ((0.115, 1), (-0.115, -1)):
                            if u < 0.15:
                                nut(t, (u, 0.934, w), (0, 0, out), grey, 0.017)
                cup(t, (0.0, 0.934, 0.113), 1.3)
                eye = [(-0.045, 0.075), (-0.04, 0.08), (0.0, 0.08), (0.004, 0.075)]
                t.turned((long, 0.95, 0), (long, 9, 0), eye, RODS, 24)


def cylinders(t: Train) -> None:
    """The big cylinders outside her smokebox, lagged and lined, leaning to the wheels they drive, with their covers,
    glands, slide bars and crossheads."""
    x, y, z, r = CYLINDER
    back, front = -0.432, 0.432
    with t.both_sides(), t.moved(x, 0.0, z, -SLOPE, "Y"):
        axis = (9, y, 0)
        lagged = [(back + 0.035, r), (0.0, r), (front - 0.035, r)]
        t.turned((0, y, 0), axis, lagged, OLIVE, 56, caps=False)
        for a, b in ((back, back + 0.036), (front - 0.036, front)):
            rim = [(a, r + 0.004), (a, r + 0.022), (b, r + 0.022), (b, r + 0.004)]
            t.turned((0, y, 0), axis, rim, DULL, 56, closed=True)
        cover = [
            (front, r + 0.018),
            (front + 0.02, r + 0.018),
            (front + 0.024, r + 0.012),
            (front + 0.024, 0.236),
            (front + 0.032, 0.228),
            (front + 0.028, 0.12),
            (front + 0.03, 0.0),
        ]
        t.turned((0, y, 0), axis, cover, BRIGHT, 56)
        for k in range(14):
            a = math.tau * (k + 0.5) / 14
            spot = (front + 0.024, y + 0.285 * math.sin(a), 0.285 * math.cos(a))
            nut(t, spot, (1, 0, 0), BRIGHT, 0.021)
        nut(t, (front + 0.029, y, 0), (1, 0, 0), BRIGHT, 0.024)
        rear = [(back - 0.018, 0.0), (back - 0.018, r + 0.016), (back, r + 0.018)]
        t.turned((0, y, 0), axis, rear, DULL, 48, caps=False)
        t.turned(
            (0, y, 0),
            axis,
            [(back - 0.019, r - 0.004), (back - 0.019, r + 0.008)],
            BRIGHT,
            48,
            caps=False,
        )
        for k in range(10):
            a = math.tau * (k + 0.5) / 10
            spot = (back - 0.018, y + 0.265 * math.sin(a), 0.265 * math.cos(a))
            nut(t, spot, (-1, 0, 0), DULL, 0.018)
        box = [
            (back - 0.08, 0.0),
            (back - 0.08, 0.075),
            (back - 0.075, 0.09),
            (back - 0.018, 0.095),
        ]
        t.turned((0, y, 0), axis, box, DULL, 24, caps=False)
        flange = [(y - 0.06, -0.045), (y + 0.06, -0.045), (y + 0.06, 0.045), (y - 0.06, 0.045)]
        gland = rounded([(y, -0.062), (y + 0.115, 0), (y, 0.062), (y - 0.115, 0)], 0.045, 4)
        t.sheet("front", gland, (back - 0.108, back - 0.085), BRIGHT, bevel=0.004)
        t.sheet("front", rounded(flange, 0.02, 3), (back - 0.13, back - 0.108), BRIGHT, bevel=0.003)
        with t.fine():
            for a in (-0.082, 0.082):
                t.tube((back - 0.02, y + a, 0), (back - 0.135, y + a, 0), 0.009, BRIGHT, 8)
                nut(t, (back - 0.108, y + a, 0), (-1, 0, 0), BRIGHT, 0.016)
        t.tube((back - 0.1, y, 0), (HEAD + 0.1, y, 0), 0.041, BRIGHT, 20)
        slides(t, y)
        crosshead(t, y)
        with t.fine():
            for a, way in ((back + 0.055, 1), (front - 0.055, -1)):
                for d, wide, paint in (
                    (0.0, 0.05, JET),
                    (-0.013, 0.013, YELLOW),
                    (0.05, 0.013, YELLOW),
                ):
                    spots = sorted((a + way * d, a + way * (d + wide)))
                    ring = [(spots[0], r + 0.0025), (spots[1], r + 0.0025)]
                    t.turned((0, y, 0), axis, ring, paint, 56, caps=False)
        # From afar the lines are one dark band.
        for a, b in ((back + 0.042, back + 0.118), (front - 0.118, front - 0.042)):
            t.turned(
                (0, y, 0),
                axis,
                [(a, r + 0.0005), (b, r + 0.0005)],
                OLIVE.shaded(0.62),
                56,
                caps=False,
            )
        drains(t, y, r)
        tallow(t, y, r)


def slides(t: Train, y: float) -> None:
    """Four bars behind each cylinder, two over and two under the crosshead, with an oil cup or two on each of the upper."""
    near, far = -0.45, -1.655
    bar = [
        (far, 0.106),
        (near, 0.106),
        (near, 0.142),
        (near - 0.3, 0.166),
        (far + 0.42, 0.166),
        (far, 0.138),
    ]
    for a, b in ((y - 0.13, y - 0.056), (y + 0.056, y + 0.13)):
        t.sheet("side", bar, (a, b), BRIGHT, bevel=0.004)
        t.sheet("side", [(u, -w) for u, w in bar], (a, b), BRIGHT.shaded(0.8), bevel=0.004)
        middle = (a + b) / 2
        for u in (near + 0.045, near + 0.1):
            nut(t, (u, middle, 0.146), (0, 0, 1), GEAR, 0.017)
        nut(t, (far + 0.05, middle, 0.14), (0, 0, 1), BRIGHT, 0.02)
        with t.fine():
            for u in (near - 0.27, near - 0.6):
                foot = rounded(
                    [
                        (u - 0.05, middle),
                        (u, middle - 0.034),
                        (u + 0.05, middle),
                        (u, middle + 0.034),
                    ],
                    0.02,
                    3,
                )
                t.sheet("top", foot, (0.164, 0.171), BRASS)
                pot = [
                    (0.171, 0.026),
                    (0.207, 0.026),
                    (0.209, 0.03),
                    (0.218, 0.03),
                    (0.222, 0.024),
                    (0.223, 0),
                ]
                t.turned((u, middle, 0), (u, middle, 1), pot, BRASS, 16, caps=False)
                t.box(
                    (u - 0.043, u - 0.022),
                    (middle - 0.01, middle + 0.01),
                    (0.207, 0.221),
                    BRASS,
                    0.003,
                )
                t.bolts([(u + 0.04, middle, 0.171)], (0, 0, 1), GEAR, 0.008)


def crosshead(t: Train, y: float) -> None:
    """What joins the piston's rod to the connecting rod and slides between the bars."""
    u = HEAD
    for a, b in ((y - 0.128, y - 0.055), (y + 0.055, y + 0.128)):
        t.box((u - 0.155, u + 0.155), (a, b), (-0.1, 0.1), RODS.shaded(0.8), 0.006)
        t.box((u - 0.15, u + 0.15), (a + 0.004, b - 0.004), (-0.105, 0.105), OLD_BRASS, 0.004)
    socket = [(u + 0.05, 0.062), (u + 0.18, 0.062), (u + 0.215, 0.05)]
    t.turned((0, y, 0), (9, y, 0), socket, BRIGHT, 20)
    t.box((u - 0.12, u + 0.12), (y - 0.056, y - 0.03), (-0.075, 0.095), RODS, 0.005)
    t.box((u - 0.12, u + 0.12), (y + 0.03, y + 0.056), (-0.075, 0.095), RODS, 0.005)
    t.box((u + 0.02, u + 0.13), (y - 0.05, y + 0.05), (-0.07, 0.096), RODS, 0.005)
    t.tube((u, y - 0.06, 0), (u, y + 0.138, 0), 0.036, BRIGHT, 16)
    nut(t, (u, y + 0.128, 0), (0, 1, 0), BRIGHT, 0.03)
    with t.fine():
        t.box((u + 0.14, u + 0.158), (y - 0.012, y + 0.012), (-0.1, 0.108), GEAR, 0.003)
        for d in (-0.08, -0.03, 0.02):
            nut(t, (u + d, y + 0.043, 0.095), (0, 0, 1), GEAR, 0.016)
        cup(t, (u + 0.08, y - 0.02, 0.095), 0.7)


def drains(t: Train, y: float, r: float) -> None:
    """The taps that let the water out of each end of a cylinder, opened together from the footplate."""
    low = -r - 0.004
    for u in (-0.33, 0.33):
        with t.fine():
            tap = [
                (0.0, 0.022),
                (0.02, 0.022),
                (0.024, 0.014),
                (0.07, 0.014),
                (0.074, 0.02),
                (0.105, 0.018),
            ]
            tap += [(0.11, 0.008), (0.15, 0.008)]
            t.turned((u, y, low + 0.02), (u, y, -9), tap, BRASS, 10)
            t.tube((u, y - 0.03, low - 0.065), (u, y + 0.05, low - 0.065), 0.009, BRIGHT, 8)
            t.bar(
                [(u, y + 0.047, low - 0.065), (u + 0.03, y + 0.047, low - 0.14)],
                0.009,
                0.018,
                BRIGHT,
            )
    with t.fine():
        t.bar(
            [
                (0.37, y + 0.055, low - 0.135),
                (-1.1, y + 0.055, low - 0.135),
                (-1.35, y - 0.07, low - 0.06),
            ],
            0.01,
            0.024,
            RODS,
        )


def tallow(t: Train, y: float, r: float) -> None:
    """The brass globe a cylinder gets its tallow from."""
    u = 0.24
    with t.fine():
        foot = [(r - 0.004, 0.034), (r + 0.045, 0.028), (r + 0.05, 0.018)]
        t.turned((u, y, 0), (u, y, 1), foot, OLIVE, 14)
        stem = [
            (r + 0.05, 0.013),
            (r + 0.075, 0.013),
            (r + 0.078, 0.02),
            (r + 0.095, 0.02),
            (r + 0.1, 0.013),
        ]
        ball = [
            (r + 0.155 - 0.042 * math.cos(a), max(0.012, 0.042 * math.sin(a)))
            for a in (math.pi * k / 10 for k in range(11))
        ]
        top = [(r + 0.2, 0.018), (r + 0.218, 0.018), (r + 0.222, 0.0)]
        t.turned((u, y, 0), (u, y, 1), [*stem, *ball, *top], BRASS, 18, caps=False)
        t.bar([(u, y - 0.012, r + 0.087), (u, y + 0.06, r + 0.087)], 0.012, 0.007, BRASS)


def motion_plate(t: Train) -> None:
    """The black bracket that carries the ends of the slide bars, with the plate over it, and what stands on that."""
    x0, x1 = 1.404, 1.875
    y0, y1 = 0.612, 1.095
    end_x, end_z = local(-1.655, 0.0)
    with t.both_sides():
        t.sheet(
            "top",
            rounded([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [0, 0, 0.05, 0.03], 4),
            (1.285, 1.305),
            DULL,
            bevel=0.004,
        )
        hole = rect(0.875, 0.985, 0.9, 1.19, 0.03, 3)
        t.sheet("front", rect(y0, y1, 0.86, 1.29), (x1 - 0.045, x1 - 0.015), DULL, [hole])
        t.sheet(
            "side",
            [(x0, 1.29), (x1 - 0.03, 1.29), (x1 - 0.03, 1.2), (1.76, 1.235), (x0, 1.235)],
            (y1 - 0.024, y1 - 0.008),
            DULL,
        )
        heads(
            t,
            spaced((x0 + 0.04, y1 - 0.008, 1.262), (x1 - 0.07, y1 - 0.008, 1.262), 0.075),
            (0, 1, 0),
            DULL.shaded(1.2),
            0.0105,
        )
        for a in (0.837, 1.023):
            for w in (-0.124, 0.124):
                u, h = local(-1.63, w)
                t.box(
                    (u - 0.06, u + 0.05),
                    (a - 0.036, a + 0.036),
                    (h - 0.03, h + 0.03),
                    BRIGHT,
                    0.006,
                )
                nut(t, (u + 0.05, a, h), (1, 0, 0), BRIGHT, 0.017)
        t.turned(
            (1.58, 0.93, 1.305),
            (1.58, 0.93, 9),
            [(0.0, 0.082), (0.03, 0.082), (0.038, 0.07), (0.038, 0)],
            DULL,
            28,
        )
        with t.fine():
            t.bar([(2.2, 0.86, 0.79), (1.8, 0.66, 1.16), (-3.3, 0.66, 1.16)], 0.01, 0.024, RODS)
        for x, y in (
            (1.44, 1.05),
            (1.63, 1.055),
            (1.8, 1.05),
            (1.84, 0.95),
            (1.44, 0.68),
            (1.75, 0.66),
        ):
            nut(t, (x, y, 1.305), (0, 0, 1), DULL, 0.019)
        # A post on it holds up the pipe that takes the steam back to the tank.
        post = 1.5
        t.tube((post, 0.775, 1.3), (post, 0.775, 2.6), 0.021, PIPES, 12)
        with t.fine():
            t.nut((post, 0.775, 1.305), (post, 0.775, 1.345), 0.036, PIPES)
            t.turned((post, 0.775, 1.36), (post, 0.775, 9), [(0, 0.027), (0.02, 0.027)], PIPES, 12)
        t.sheet(
            "side",
            rounded(
                [(post - 0.03, 2.35), (post + 0.03, 2.35), (post + 0.1, 2.6), (post - 0.1, 2.6)],
                0.02,
                3,
            ),
            (0.763, 0.787),
            PIPES,
        )
        ring = [(-0.03, 0.09), (-0.03, 0.1), (0.03, 0.1), (0.03, 0.09)]
        t.turned((post, PIPE_Y, PIPE_Z), (9, PIPE_Y, PIPE_Z), ring, PIPES, 24, closed=True)
    t.box((x1 - 0.045, x1 - 0.015), (-0.585, 0.585), (0.86, 1.27), INNARDS)
    t.box((x1 - 0.1, x1 + 0.04), (-0.585, 0.585), (1.255, 1.275), INNARDS, 0.004)
    del end_x, end_z


def motion(t: Train) -> None:
    """The valve gear between the frames, seen from above between the boiler and the tanks: two eccentrics a side, their
    rods, the links they swing, the spindles to the valves, and the pumps that feed the boiler."""
    axle, deep = DRIVERS[0], INNARDS.shaded(0.8)
    link_x = 1.6
    with t.both_sides():
        y = 0.3
        for d, turn in ((-0.045, 62.0), (0.045, -118.0)):
            a = math.radians(turn)
            at = Vector((axle + 0.08 * math.cos(a), y + d, DRIVER_R + 0.08 * math.sin(a)))
            t.turned(
                at - Vector((0, 0.03, 0)), at + Vector((0, 1, 0)), [(0, 0.2), (0.06, 0.2)], deep, 28
            )
            high = 1.14 if d < 0 else 0.86
            end = Vector((link_x, y + d, high))
            t.bar([at + (end - at) * 0.16, end], 0.035, 0.06, deep, (0, 0, 1))
        bow = [
            (link_x + 0.32 - 0.32 * math.cos(a), 1.0 + 0.32 * math.sin(a))
            for a in (math.radians(v) for v in range(-32, 33, 8))
        ]
        t.sheet("side", ribbon_of(bow, 0.085), (y - 0.02, y + 0.02), INNARDS, bevel=0.004)
        t.tube((link_x, y - 0.075, 1.02), (link_x, y + 0.075, 1.02), 0.026, BRIGHT, 12)
        t.tube((link_x + 0.02, y, 1.02), (3.1, y, 1.06), 0.026, INNARDS, 12)
        t.box((2.02, 2.16), (y - 0.055, y + 0.055), (0.98, 1.11), INNARDS, 0.008)
        nut(t, (2.09, y, 1.11), (0, 0, 1), INNARDS, 0.022)
        t.bar([(1.62, y + 0.075, 1.14), (1.45, y + 0.075, 1.2)], 0.022, 0.05, INNARDS)
        # A pump: its barrel, the valve box over it with a square cap, and the flange the pipe to the boiler starts at.
        p = 0.47
        t.tube((1.86, p, 1.04), (2.36, p, 1.04), 0.058, INNARDS, 18)
        t.turned(
            (2.36, p, 1.04),
            (9, p, 1.04),
            [(0, 0.075), (0.03, 0.075), (0.034, 0.05), (0.08, 0.045)],
            INNARDS,
            18,
        )
        t.tube((2.4, p, 1.04), (3.0, p, 1.09), 0.022, BRIGHT, 12)
        t.turned(
            (2.06, p, 1.04),
            (2.06, p, 9),
            [(0, 0.07), (0.17, 0.07), (0.174, 0.082), (0.2, 0.082), (0.206, 0.06)],
            INNARDS,
            20,
        )
        t.box((2.03, 2.09), (p - 0.03, p + 0.03), (1.24, 1.285), INNARDS, 0.006)
        with t.fine():
            t.bolts(around((2.06, p, 1.24), (0, 0, 1), 0.068, 6), (0, 0, 1), INNARDS, 0.011)
        t.turned(
            (2.1, p, 1.13),
            (2.4, p + 0.14, 1.28),
            [(0, 0.046), (0.1, 0.046), (0.104, 0.07), (0.125, 0.07)],
            INNARDS,
            18,
        )
    t.tube((1.45, -0.56, 1.2), (1.45, 0.56, 1.2), 0.032, INNARDS, 14)
    t.box((2.5, 2.56), (-0.585, 0.585), (0.92, 1.12), INNARDS)
    t.box((2.44, 2.62), (-0.585, 0.585), (1.12, 1.135), INNARDS, 0.003)


def ribbon_of(line: Sequence[tuple[float, float]], wide: float) -> Outline:
    """A bar as wide all along a line."""
    spots = [Vector(p) for p in line]
    one, other = [], []
    for i, p in enumerate(spots):
        way = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
        across = Vector((-way.y, way.x)) * wide / 2
        one.append(tuple(p + across))
        other.append(tuple(p - across))
    return one + other[::-1]


def condensing(t: Train) -> None:
    """What makes her an engine for tunnels: over each cylinder a valve that turns its steam from the chimney into a long
    pipe back to the tank, where the water swallows it, and the vent that lets out what is left."""
    x, _, _, _ = CYLINDER
    u, y = 3.444, 0.87
    foot = CYLINDER[2] + math.sqrt(CYLINDER[3] ** 2 - (CYLINDER[1] - y) ** 2) - 0.03
    black = PIPES
    with t.both_sides():
        body = [
            (foot, 0.12),
            (foot + 0.055, 0.118),
            (foot + 0.06, 0.158),
            (foot + 0.095, 0.158),
            (foot + 0.1, 0.1),
            (1.745, 0.098),
            (1.8, 0.128),
            (1.845, 0.14),
        ]
        t.turned((u, y, 0), (u, y, 1), body, black, 32, caps=False)
        for k in range(8):
            a = math.tau * (k + 0.5) / 8
            nut(
                t,
                (u + 0.13 * math.cos(a), y + 0.13 * math.sin(a), foot + 0.095),
                (0, 0, 1),
                black,
                0.017,
            )
        half = 0.165
        for z0, z1, paint, grow in (
            (1.845, 1.872, black, 0.0),
            (1.872, 1.93, BRIGHT, -0.012),
            (1.93, 1.957, black, 0.0),
        ):
            h = half + grow
            t.box((u - h, u + h), (y - h, y + h), (z0, z1), paint, 0.006)
        with t.fine():
            spots = [
                (u + a, y + b) for a in (-0.14, 0.0, 0.14) for b in (-0.14, 0.0, 0.14) if a or b
            ]
            for a, b in spots:
                nut(t, (a, b, 1.957), (0, 0, 1), black, 0.015)
                nut(t, (a, b, 1.845), (0, 0, -1), black, 0.015)
        upper = [(1.957, 0.142), (2.03, 0.14), (2.09, 0.118), (2.13, 0.098), (2.16, 0.096)]
        t.turned((u, y, 0), (u, y, 1), upper, black, 32, caps=False)
        joint(t, (u, y, 2.185), (u, y, 9), 0.142, black, 8, 0.056)
        # The way to the chimney, into the smokebox's side.
        t.tube((u, y - 0.05, 2.03), (u, 0.6, 2.03), 0.092, black, 24)
        wall = math.sqrt(SMOKE_R**2 - 0.05**2)
        t.turned(
            (u, wall - 0.012, 2.03),
            (u, 9, 2.03),
            [(0, 0.14), (0.026, 0.14), (0.03, 0.12)],
            black,
            28,
        )
        t.bolts(around((u, wall + 0.014, 2.03), (0, 1, 0), 0.118, 8, 22), (0, 1, 0), black, 0.013)
        run = [
            (u, y, 2.2),
            (u, y - 0.004, 2.34),
            (u - 0.012, y - 0.02, 2.47),
            (u - 0.06, y - 0.05, 2.59),
            (u - 0.15, y - 0.088, 2.67),
            (u - 0.27, PIPE_Y + 0.016, PIPE_Z),
            (u - 0.45, PIPE_Y, PIPE_Z),
        ]
        down = -0.94
        bend = [
            (down + 0.24, PIPE_Y, PIPE_Z),
            (down + 0.12, PIPE_Y, PIPE_Z - 0.02),
            (down + 0.03, PIPE_Y, PIPE_Z - 0.08),
            (down, PIPE_Y, PIPE_Z - 0.16),
            (down, PIPE_Y, TANK_Z[1]),
        ]
        line = [*curved(run, 5), *curved(bend, 4)]
        t.pipe(line, 0.084, black, 24, 0)
        joint(t, (down + 0.3, PIPE_Y, PIPE_Z), (9, PIPE_Y, PIPE_Z), 0.118, black, 6, 0.05)
        t.turned(
            (down, PIPE_Y, TANK_Z[1]),
            (down, PIPE_Y, 9),
            [(0, 0.14), (0.028, 0.14), (0.034, 0.1), (0.06, 0.09)],
            black,
            28,
        )
        t.bolts(
            around((down, PIPE_Y, TANK_Z[1] + 0.03), (0, 0, 1), 0.118, 6, 30),
            (0, 0, 1),
            black,
            0.014,
        )
        vent(t, -1.0, 0.965)
        # The arm that turns the valve.
        t.tube((u + half - 0.01, y - 0.02, 1.9), (u + half + 0.1, y - 0.02, 1.9), 0.013, BRIGHT, 10)
        with t.fine():
            t.nut(
                (u + half - 0.012, y - 0.02, 1.9), (u + half + 0.022, y - 0.02, 1.9), 0.032, BRASS
            )
    del x


def vent(t: Train, x: float, y: float) -> None:
    """The square vent standing on a tank, open at its top."""
    low, high, half = TANK_Z[1], 3.09, 0.115
    outer, inner = (
        rect(x - half, x + half, y - half, y + half, 0.012, 2),
        rect(x - half + 0.014, x + half - 0.014, y - half + 0.014, y + half - 0.014),
    )
    t.sheet("top", outer, (low, high), PIPES, [inner])
    t.sheet("top", inner, (high - 0.1, high - 0.09), SOOT)
    lip = rect(x - half - 0.012, x + half + 0.012, y - half - 0.012, y + half + 0.012, 0.014, 2)
    t.sheet("top", lip, (high - 0.05, high - 0.012), PIPES, [inner])
    base = rect(x - half - 0.05, x + half + 0.05, y - half - 0.045, y + half + 0.045, 0.02, 3)
    t.sheet("top", base, (low, low + 0.022), PIPES, bevel=0.003)
    for a in (-1, 1):
        for b in (-1, 1):
            nut(
                t,
                (x + a * (half + 0.026), y + b * (half + 0.022), low + 0.022),
                (0, 0, 1),
                PIPES,
                0.015,
            )


def boiler(t: Train) -> None:
    """The boiler, low between the tanks, with its bands lined in black and yellow."""
    z, r = BOILER
    t.turned(
        (CAB - 0.02, 0, z),
        (9, 0, z),
        [(0, r), (1.6, r), (3.3, r), (SMOKEBOX[0] - CAB + 0.02, r)],
        OLIVE,
        72,
        caps=False,
    )
    for x in (-1.2, -0.144, 0.834, 2.112, 2.952):
        wide = 0.1 if x < 2.9 else 0.11
        t.turned(
            (x - wide / 2, 0, z),
            (9, 0, z),
            [(0, r), (0.003, r + 0.005), (wide - 0.003, r + 0.005), (wide, r)],
            OLIVE.shaded(0.62),
            72,
            caps=False,
        )
        with t.fine():
            for a, b, paint in (
                (0.0, 0.016, YELLOW),
                (0.016, wide - 0.016, JET),
                (wide - 0.016, wide, YELLOW),
            ):
                t.turned(
                    (x - wide / 2, 0, z),
                    (9, 0, z),
                    [(a, r + 0.0065), (b, r + 0.0065)],
                    paint,
                    72,
                    caps=False,
                )
    with t.fine():
        for x in (-1.2, -0.144, 0.834, 2.112):
            low = on_boiler(x, 158.0, 0.012)
            t.box(
                (x - 0.035, x + 0.035),
                (low.y - 0.02, low.y + 0.02),
                (low.z - 0.02, low.z + 0.012),
                OLIVE,
            )


def smokebox_line(inset: float = 0.0) -> Outline:
    """The outline of the smokebox seen from ahead: round, then drawn in to a waist and out again to the frames, (y, z)."""
    r, z = SMOKE_R - inset, BOILER[0]
    right = arc(0.0, z, r, -38.0, 90.0, 26)
    foot = [
        (0.518, 1.49),
        (0.502, 1.42),
        (0.508, 1.35),
        (0.532, 1.28),
        (0.575, 1.225),
        (0.612, FLOOR),
    ]
    line = [*[(y - inset, h) for y, h in foot[::-1]], *right]
    return [*line, *[(-y, h) for y, h in line[-2::-1]]]


def smokebox(t: Train) -> None:
    """The smokebox, riveted round its edges and drawn in to its foot between the cylinders."""
    back, front = SMOKEBOX
    z = BOILER[0]
    line = smokebox_line()
    rows = [[(x, y, h) for y, h in line] for x in (back, back + 0.3, front - 0.3, front - 0.012)]
    for a, b in pairwise([[Vector(p) for p in row] for row in rows]):
        for i, p in enumerate(a):
            j = (i + 1) % len(a)
            t.face([p, a[j], b[j], b[i]], SMOKY, (0, a[j].z - p.z, p.y - a[j].y))
    t.sheet("front", smokebox_line(), (front - 0.012, front), SMOKY)
    t.sheet("front", smokebox_line(0.003), (back, back + 0.01), SMOKY)
    t.turned(
        (back - 0.012, 0, z),
        (9, 0, z),
        [(0, BOILER[1]), (0, SMOKE_R - 0.004), (0.012, SMOKE_R)],
        SMOKY,
        60,
        caps=False,
    )
    light = SMOKY.shaded(1.3)
    inner = smokebox_line(0.028)
    row = strung([(front, y, h) for y, h in inner], 0.088)
    heads(t, row, (1, 0, 0), light, 0.0125)
    with t.fine():
        for x, step in ((back + 0.035, 5.6), (front - 0.045, 5.6), (front - 0.3, 5.6)):
            n = round(252 / step)
            for k in range(n + 1):
                a = math.radians(-126 + 252 * k / n)
                spot = Vector((x, SMOKE_R * math.sin(a), z + SMOKE_R * math.cos(a)))
                heads(t, [spot], (0, math.sin(a), math.cos(a)), light, 0.0115)
        for s in (-1, 1):
            heads(
                t,
                [(x, s * 0.532, 1.28) for x in (back + 0.035, front - 0.045)],
                (0, s, 0.3),
                light,
                0.0115,
            )
    door(t)
    shaft(t)
    # The plates that stay its foot to the deck before it.
    with t.both_sides():
        stay = [
            (front, FLOOR),
            (front, 1.53),
            (front + 0.03, 1.5),
            (front + 0.1, 1.38),
            (front + 0.24, 1.28),
            (front + 0.44, 1.225),
            (front + 0.6, 1.215),
            (front + 0.6, FLOOR),
        ]
        t.sheet("side", stay, (0.6, 0.618), SMOKY)
        heads(
            t,
            [
                (front + a, 0.618, h)
                for a, h in ((0.03, 1.42), (0.08, 1.33), (0.16, 1.27), (0.28, 1.235), (0.42, 1.22))
            ],
            (0, 1, 0),
            light,
            0.011,
        )
        t.box((front, front + 0.014), (0.56, 0.6), (FLOOR, 1.5), SMOKY)
        heads(
            t,
            spaced((front + 0.014, 0.58, 1.24), (front + 0.014, 0.58, 1.47), 0.075),
            (1, 0, 0),
            light,
            0.011,
        )


HINGE = 2.205
"""How high the smokebox door hangs."""


def door(t: Train) -> None:
    """The dished door, which hangs from three hinges across its top and is held by a dart with two handles."""
    x, z, r = SMOKEBOX[1], 1.985, 0.565
    cut, high = HINGE - z, 0.085

    def reach(a: float, big: float) -> float:
        rise = math.sin(a)
        return min(big, cut / rise) if rise > 1e-6 else big

    def ring(big: float, share: float, out: float | None = None) -> list[Vector]:
        points = []
        for k in range(64):
            a = math.tau * k / 64
            far = reach(a, big) * share
            deep = 0.022 + high * (1.0 - (far / r) ** 2) if out is None else out
            points.append(Vector((x + deep, far * math.cos(a), z + far * math.sin(a))))
        return points

    leaf = Paint((54, 54, 60))
    rows = [ring(r, 1.0, 0.0), ring(r, 1.0, 0.014), ring(r, 0.985)]
    rows += [ring(r, share) for share in (0.85, 0.7, 0.55, 0.4, 0.25, 0.1)]
    t.loft(rows, leaf)
    seat = [ring(r + 0.03, 1.0, 0.004), ring(r + 0.004, 1.0, 0.007)]
    t.loft(seat, SMOKY.shaded(0.7), caps=False)
    with t.fine():
        for y in (-0.33, 0.0, 0.33):
            t.box(
                (x + 0.012, x + 0.05),
                (y - 0.045, y + 0.045),
                (HINGE - 0.075, HINGE + 0.012),
                leaf,
                0.006,
            )
            t.tube(
                (x + 0.034, y - 0.052, HINGE + 0.012),
                (x + 0.034, y + 0.052, HINGE + 0.012),
                0.021,
                leaf,
                12,
            )
            heads(
                t,
                [(x + 0.05, y + a, HINGE - 0.05) for a in (-0.024, 0.024)],
                (1, 0, 0),
                leaf,
                0.009,
            )
        heads(t, [(x, 0.1 * k, 2.36) for k in range(-3, 4)], (1, 0, 0), SMOKY.shaded(1.3), 0.0115)
    middle = x + 0.022 + high
    hub = [(-0.012, 0.085), (0.004, 0.085), (0.012, 0.074), (0.014, 0.045), (0.05, 0.04)]
    t.turned((middle, 0, z), (9, 0, z), hub, leaf, 28)
    t.turned((middle, 0, z), (9, 0, z), [(0.05, 0.03), (0.13, 0.028), (0.134, 0.018)], BRIGHT, 16)
    for out, turn, long in ((0.07, 208.0, 0.42), (0.105, 24.0, 0.29)):
        a = math.radians(turn)
        way = Vector((0, math.cos(a), math.sin(a)))
        at = Vector((middle + out, 0, z))
        bar = [
            (-0.03, 0.021),
            (0.03, 0.021),
            (0.05, 0.0135),
            (long - 0.05, 0.0145),
            (long - 0.01, 0.017),
            (long, 0.01),
        ]
        t.turned(at, at + way, bar, BRIGHT, 12)
    nut(t, (middle + 0.134, 0, z), (1, 0, 0), BRIGHT, 0.02)


def shaft(t: Train) -> None:
    """The shaft across the smokebox that turns both condensing valves at once, with the lever on its left end and the
    long rod back to the driver."""
    x, z = SMOKEBOX[1] + 0.085, 2.262
    with t.fine():
        t.tube((x, -0.66, z), (x, 0.66, z), 0.019, BRIGHT, 14)
        with t.both_sides():
            plate = rounded(
                [(0.56, z - 0.085), (0.625, z - 0.085), (0.625, z + 0.085), (0.56, z + 0.085)],
                0.03,
                4,
            )
            t.sheet("front", plate, (x - 0.034, x + 0.03), BRIGHT.shaded(0.94), bevel=0.005)
            t.box((SMOKEBOX[1] - 0.01, x - 0.03), (0.565, 0.62), (z - 0.05, z + 0.05), SMOKY, 0.004)
            for h in (-0.055, 0.055):
                nut(t, (x + 0.03, 0.592, z + h), (1, 0, 0), BRIGHT, 0.017)
            arm = curved(
                [
                    (x, 0.65, z),
                    (x - 0.004, 0.735, z - 0.006),
                    (x - 0.018, 0.8, z - 0.06),
                    (x - 0.03, 0.835, z - 0.17),
                    (x - 0.036, 0.85, z - 0.3),
                    (x - 0.036, 0.85, 1.93),
                ],
                5,
            )
            t.pipe(arm, 0.0165, BRIGHT, 12, 0)
            t.turned(
                (x - 0.036, 0.825, 1.9),
                (x - 0.036, 9, 1.9),
                [(0, 0.032), (0.05, 0.032)],
                BRIGHT,
                18,
            )
            t.bar([(x - 0.036, 0.888, 1.9), (3.444 + 0.24, 0.888, 1.9)], 0.014, 0.036, BRIGHT)
            t.tube((3.444 + 0.25, 0.84, 1.9), (3.444 + 0.25, 0.9, 1.9), 0.02, BRIGHT, 12)
            with t.fine():
                nut(t, (x - 0.036, 0.876, 1.9), (0, 1, 0), BRIGHT, 0.015)
                nut(t, (3.444 + 0.25, 0.896, 1.9), (0, 1, 0), BRIGHT, 0.013)
        top = Vector((x - 0.055, 0.6, z + 0.42))
        t.bar([(x, 0.592, z + 0.05), top], 0.022, 0.046, BRIGHT, (1, 0, 0))
        t.turned(
            top - Vector((0, 0.022, 0)),
            top + Vector((0, 1, 0)),
            [(0, 0.032), (0.044, 0.032)],
            PIPES,
            18,
        )
        end = Vector((CAB - 0.2, 0.245, 2.712))
        t.pipe(
            [top, (top.x - 0.12, 0.6, top.z + 0.01), (2.7, 0.5, 2.745), end],
            0.0135,
            PIPES,
            10,
            0.05,
        )
        t.tube(
            (top.x - 0.05, 0.6, top.z + 0.004), (top.x - 0.17, 0.6, top.z + 0.018), 0.02, PIPES, 10
        )
        with t.fine():
            t.tube(end, end - Vector((0.12, 0, 0)), 0.02, FLOORING, 12)
            for way in (-1, 1):
                eye = Vector((CAB + way * 0.011, 0.252, 2.714))
                t.turned(
                    eye,
                    eye + Vector((way, 0, 0)),
                    [(0, 0.034), (0.008, 0.034), (0.01, 0.026)],
                    BRASS,
                    16,
                )
            for at in (1.9, 0.1):
                share = (2.7 - at) / (2.7 - end.x)
                spot = Vector((2.7, 0.5, 2.745)).lerp(end, share)
                foot = on_boiler(at, 28.0 if at < 1.0 else 36.0)
                t.bar([foot, spot], 0.012, 0.03, PIPES, (1, 0, 0))
                t.turned(
                    spot - Vector((0.02, 0, 0)),
                    spot + Vector((1, 0, 0)),
                    [(0, 0.024), (0.04, 0.024)],
                    PIPES,
                    12,
                )


CHIMNEY = 3.462


def chimney(t: Train) -> None:
    """The tall chimney on its saddle, black iron with a flared copper cap and her number on its front in brass."""
    x = CHIMNEY
    top = BOILER[0] + SMOKE_R
    foot = [(0.0, 0.345), (0.012, 0.335), (0.04, 0.28), (0.085, 0.232), (0.156, 0.203)]
    t.seated(x, (BOILER[0], SMOKE_R), foot, PIPES, 0.13, 48, caps=False)
    with t.fine():
        for k in range(12):
            a = math.tau * (k + 0.5) / 12
            y = 0.31 * math.sin(a)
            drop = SMOKE_R - math.sqrt(SMOKE_R**2 - y * y)
            nut(
                t,
                (x + 0.31 * math.cos(a), y, top + 0.012 - 0.9 * drop),
                (0.2 * math.cos(a), y / SMOKE_R, 1),
                GEAR,
                0.015,
            )
    high = 3.755
    shaft = [(top + 0.15, 0.204), (top + 0.156, 0.2), (3.1, 0.193), (3.35, 0.197), (3.53, 0.205)]
    t.turned((x, 0, 0), (x, 0, 1), shaft, PIPES, 48, caps=False)
    cap = [
        (3.515, 0.207),
        (3.515, 0.222),
        (3.528, 0.228),
        (3.546, 0.228),
        (3.556, 0.22),
        (3.59, 0.223),
        (3.64, 0.241),
        (3.685, 0.269),
        (3.718, 0.301),
        (3.734, 0.328),
        (3.746, 0.334),
        (high, 0.329),
        (high, 0.306),
        (3.728, 0.24),
        (3.685, 0.196),
        (3.6, 0.174),
        (3.45, 0.17),
    ]
    t.turned((x, 0, 0), (x, 0, 1), cap, POLISHED_COPPER, 56, caps=False)
    t.turned((x, 0, 0), (x, 0, 1), [(3.45, 0.17), (3.15, 0.165), (3.15, 0.0)], SOOT, 32, caps=False)
    with t.fine():
        wrapped(t, "23", x, 0.1965, 3.3, 0.17)


def wrapped(t: Train, words: str, x: float, r: float, z: float, height: float) -> None:
    """Brass figures bent round the front of the chimney."""
    start = len(t.faces)
    t.lettering(
        words, "front", 0.0, (0.0, z), height, BRASS, "clarendon", 0.27, depth=0.0, curves=6
    )
    out = []
    for points, paint, fine in t.faces[start:]:
        for piece in _slices(points, 0.03):
            out.append(
                (
                    [
                        Vector(
                            (
                                x + (r + 0.006) * math.cos(p.y / r),
                                (r + 0.006) * math.sin(p.y / r),
                                p.z,
                            )
                        )
                        for p in piece
                    ],
                    paint,
                    fine,
                )
            )
    t.faces[start:] = out


def _slices(points: Sequence[Vector], step: float) -> Iterator[list[Vector]]:
    """A flat outline cut across at every step of y, so that it can be bent."""
    low, high = min(p.y for p in points), max(p.y for p in points)
    first, last = math.floor(low / step), math.ceil(high / step)

    def clip(line: list[Vector], at: float, keep: int) -> list[Vector]:
        out = []
        for p, q in zip(line, line[1:] + line[:1], strict=True):
            a, b = (p.y - at) * keep, (q.y - at) * keep
            if a >= 0:
                out.append(p)
            if a * b < 0:
                out.append(p.lerp(q, a / (a - b)))
        return out

    for k in range(first, last):
        piece = clip(clip(list(points), k * step, 1), (k + 1) * step, -1)
        if len(piece) > 2 and max(p.y for p in piece) - min(p.y for p in piece) > 1e-5:
            yield piece


def dome(t: Train) -> None:
    """The great polished dome."""
    x = 1.452
    skirt = [(0.0, 0.485), (0.012, 0.477), (0.035, 0.442), (0.065, 0.407), (0.102, 0.386)]
    t.seated(x, BOILER, skirt, DOME, 0.102, 64, caps=False)
    bell = [
        (2.718, 0.386),
        (2.75, 0.372),
        (2.79, 0.364),
        (2.886, 0.356),
        (3.0, 0.355),
        (3.095, 0.355),
        (3.16, 0.351),
        (3.222, 0.338),
        (3.278, 0.315),
        (3.328, 0.28),
        (3.371, 0.234),
        (3.404, 0.181),
        (3.426, 0.122),
        (3.437, 0.061),
        (3.44, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), bell, DOME, 64, caps=False)
    with t.fine():
        t.turned(
            (x, 0, 3.438),
            (x, 0, 9),
            [(0, 0.022), (0.008, 0.02), (0.012, 0.012), (0.024, 0.01), (0.028, 0)],
            BRASS,
            12,
        )
        for s in (-1, 1):
            t.bolts(
                [
                    (
                        x + a,
                        s * math.sin(math.radians(21)) * 0.66,
                        BOILER[0] + 0.66 * math.cos(math.radians(21)) - 0.004,
                    )
                    for a in (-0.36, 0.36)
                ],
                (0, s * 0.36, 0.93),
                OLD_BRASS,
                0.012,
            )


def safety_valves(t: Train) -> None:
    """The two valves on the firebox in their brass pillars, with the levers that hold them shut."""
    base = rounded([(-1.38, -0.12), (-0.86, -0.12), (-0.86, 0.12), (-1.38, 0.12)], 0.115, 6)
    t.sheet("top", base, (CROWN - 0.012, CROWN + 0.03), BRASS, bevel=0.005)
    with t.fine():
        for x in (-1.335, -1.119, -0.905):
            for y in (-0.085, 0.085) if x == -1.119 else (0.0,):
                nut(t, (x, y, CROWN + 0.03), (0, 0, 1), OLD_BRASS, 0.013)
    for x in (-0.996, -1.242):
        pillar = [
            (CROWN + 0.03, 0.098),
            (CROWN + 0.055, 0.096),
            (CROWN + 0.07, 0.075),
            (2.72, 0.07),
            (2.93, 0.07),
            (2.945, 0.086),
            (2.96, 0.09),
            (3.02, 0.09),
            (3.036, 0.084),
            (3.036, 0.066),
            (2.98, 0.062),
        ]
        t.turned((x, 0, 0), (x, 0, 1), pillar, BRASS, 28, caps=False)
        t.turned(
            (x, 0, 2.985),
            (x, 0, 9),
            [(0, 0.064), (0.004, 0.04), (0.022, 0.034), (0.026, 0)],
            OLD_BRASS,
            20,
        )
        with t.fine():
            t.turned((x, 0, 3.0), (x, 0, 9), [(0, 0.012), (0.06, 0.011), (0.064, 0)], BRIGHT, 8)
    with t.fine():
        t.bar([(-0.93, 0, 3.055), (-1.3, 0, 3.055)], 0.022, 0.03, BRIGHT)
        t.tube((-1.119, 0, CROWN + 0.03), (-1.119, 0, 3.07), 0.012, BRIGHT, 8)
        t.coil((-1.119, 0, 2.7), (-1.119, 0, 2.97), 0.026, 7, 0.006, GEAR)
        nut(t, (-1.119, 0, 3.07), (0, 0, 1), BRIGHT, 0.013)


def whistle(t: Train) -> None:
    """The whistle on the firebox before the board, and the cord to it."""
    x, y = -1.62, -0.16
    foot = CROWN - 0.03
    shape = [
        (foot, 0.05),
        (foot + 0.03, 0.05),
        (foot + 0.034, 0.024),
        (foot + 0.1, 0.022),
        (foot + 0.104, 0.032),
        (foot + 0.125, 0.032),
        (foot + 0.13, 0.019),
        (foot + 0.17, 0.019),
        (foot + 0.176, 0.046),
        (foot + 0.196, 0.05),
        (foot + 0.202, 0.044),
    ]
    t.turned((x, y, 0), (x, y, 1), shape, BRASS, 20)
    bell = [
        (foot + 0.216, 0.044),
        (foot + 0.214, 0.047),
        (foot + 0.3, 0.047),
        (foot + 0.318, 0.04),
        (foot + 0.326, 0.018),
        (foot + 0.345, 0.014),
        (foot + 0.352, 0),
    ]
    t.turned((x, y, 0), (x, y, 1), bell, BRASS, 20)
    with t.fine():
        t.bar(
            [(x, y - 0.01, foot + 0.114), (x - 0.13, y - 0.01, foot + 0.14)], 0.01, 0.016, OLD_BRASS
        )
        t.pipe([(x - 0.13, y - 0.01, foot + 0.14), (CAB, y - 0.01, foot + 0.15)], 0.0045, GEAR, 6)


def clacks(t: Train) -> None:
    """The valve on each side of the boiler where the feed goes in, with its copper pipe up from the pump."""
    x, turn = 2.544, 76.0
    with t.both_sides():
        seat = on_boiler(x, turn)
        out = (seat - Vector((x, 0, BOILER[0]))).normalized()
        t.turned(
            seat - out * 0.01,
            seat + out,
            [(0, 0.085), (0.026, 0.085), (0.03, 0.075), (0.034, 0.04), (0.1, 0.04)],
            BRASS,
            24,
        )
        t.bolts(around(seat + out * 0.017, out, 0.064, 6), out, OLD_BRASS, 0.011)
        at = seat + out * 0.1
        body = [
            (-0.13, 0.058),
            (-0.1, 0.058),
            (-0.096, 0.042),
            (-0.06, 0.044),
            (0.0, 0.052),
            (0.055, 0.046),
            (0.06, 0.054),
            (0.085, 0.054),
            (0.09, 0.03),
            (0.115, 0.028),
            (0.12, 0.0),
        ]
        t.turned(at, at + Vector((0, 0, 1)), body, BRASS, 22)
        with t.fine():
            for k in range(4):
                a = math.tau * (k + 0.5) / 4
                spot = at + Vector((0.045 * math.cos(a), 0.045 * math.sin(a), -0.1))
                t.bolts([spot], (0, 0, 1), OLD_BRASS, 0.009)
        end = Vector((2.215, 0.555, 1.22))
        feed = [
            at - Vector((0, 0, 0.12)),
            at + Vector((0.0, 0.004, -0.3)),
            at + Vector((-0.03, -0.012, -0.52)),
            at + Vector((-0.12, -0.05, -0.69)),
            at + Vector((-0.23, -0.1, -0.79)),
            end,
        ]
        t.pipe(curved(feed, 6), 0.031, COPPER, 14, 0)
        t.turned(at - Vector((0, 0, 0.16)), at, [(0, 0.05), (0.03, 0.05)], BRASS, 6)


# Her tanks, with her name


def tanks(t: Train) -> None:
    """The long tanks on both sides, plated and riveted, lined out in black between yellow, with black tops."""
    (x0, x1), (z0, z1), (y0, y1) = TANK, TANK_Z, TANK_Y
    plan = rounded([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [0.02, 0.02, 0.15, 0.06], 8)
    lid = rounded(
        [
            (x0 + 0.004, y0 + 0.004),
            (x1 - 0.004, y0 + 0.004),
            (x1 - 0.004, y1 - 0.004),
            (x0 + 0.004, y1 - 0.004),
        ],
        [0.02, 0.02, 0.146, 0.056],
        8,
    )
    with t.both_sides():
        t.sheet("top", plan, (z0, z1 - 0.006), OLIVE)
        t.sheet("top", lid, (z1 - 0.006, z1), TOPS)
        n = 38
        run = [x0 + (x1 - x0) * (k + 0.5) / n for k in range(n)]
        long = [x for x in run if x0 + 0.08 < x < x1 - 0.17]
        for z in (z0 + 0.04, z1 - 0.046):
            heads(t, [(x, y1, z) for x in long], (0, 1, 0), OLIVE.shaded(1.1))
        heads(t, [(x, y1 - 0.045, z1) for x in long], (0, 0, 1), TOPS.shaded(1.3), 0.0125)
        for x in (x0 + (x1 - x0) / 3, x0 + (x1 - x0) * 2 / 3):
            with t.fine():
                t.box(
                    (x - 0.0035, x + 0.0035),
                    (y1 - 0.004, y1 + 0.0006),
                    (z0 + 0.01, z1 - 0.012),
                    OLIVE.shaded(0.55),
                )
        for x, way in ((x1, 1), (x0, -1)):
            for y in (y0 + 0.045, y1 - (0.18 if way > 0 else 0.1)):
                heads(
                    t,
                    spaced((x, y, z0 + 0.06), (x, y, z1 - 0.06), 0.1),
                    (way, 0, 0),
                    OLIVE.shaded(1.1),
                )
            for z in (z0 + 0.045, z1 - 0.045):
                heads(
                    t,
                    spaced((x, y0 + 0.13, z), (x, y1 - 0.27, z), 0.1),
                    (way, 0, 0),
                    OLIVE.shaded(1.1),
                )
        # The angle iron along the edge that the crew sees.
        with t.fine():
            t.box(
                (x0 + 0.01, CAB - 0.02),
                (y0 - 0.012, y0 + 0.004),
                (z1 - 0.07, z1 - 0.002),
                OLIVE,
                0.002,
            )
        heads(
            t,
            spaced((x0 + 0.06, y0 - 0.012, z1 - 0.036), (CAB - 0.07, y0 - 0.012, z1 - 0.036), 0.1),
            (0, -1, 0),
            OLIVE.shaded(1.1),
            0.0125,
        )
        tank_front(t)
        filler(t, -2.36, 0.87)
        t.box((-3.3, 1.2), (0.7, 0.76), (1.17, z0), FRAME)
        for x in (-3.42, -1.06, 1.3):
            t.box((x - 0.03, x + 0.03), (0.6, 1.06), (1.14, z0), FRAME, 0.005)
    panel = [(x0 + 0.102, x1 - 0.102), (z0 + 0.102, z1 - 0.102)]
    for name in ("left", "right"):
        lined(t, name, y1 if name == "left" else -y1, *panel, 0.126)


def lined(
    t: Train,
    name: str,
    at: float,
    u: tuple[float, float],
    v: tuple[float, float],
    corner: float,
    lines: tuple[float, float] = (0.0245, 0.054),
) -> None:
    """A panel lined out on a face: a black band between two yellow lines, its corners rounded."""
    line, band = lines
    way = 1 if name in ("left", "front", "top") else -1

    def ring(d: float) -> Outline:
        return rect(u[0] + d, u[1] - d, v[0] + d, v[1] - d, max(0.01, corner - d), 6)

    plane = {"left": "side", "right": "side", "front": "front", "back": "front"}[name]
    hidden = OLIVE.towards(JET, 0.42).towards(YELLOW, 0.2)
    t.sheet(
        plane, ring(0.0), tuple(sorted((at, at + way * 0.0012))), hidden, [ring(2 * line + band)]
    )
    with t.fine():
        for a, b, paint in (
            (0.0, line, YELLOW),
            (line, line + band, JET),
            (line + band, 2 * line + band, YELLOW),
        ):
            t.sheet(plane, ring(a), tuple(sorted((at, at + way * 0.0026))), paint, [ring(b)])


def tank_front(t: Train) -> None:
    """What is fixed to a tank's front end: the cover of its hand hole and the glass that shows how full it is."""
    x, z0, z1 = TANK[1], *TANK_Z
    with t.fine():
        t.turned(
            (x, 0.86, 1.62),
            (9, 0.86, 1.62),
            [(0, 0.115), (0.012, 0.115), (0.016, 0.108), (0.016, 0)],
            OLIVE,
            32,
        )
        t.bolts(
            around((x + 0.016, 0.86, 1.62), (1, 0, 0), 0.09, 10),
            (1, 0, 0),
            OLIVE.shaded(0.85),
            0.011,
        )
        y = 0.705
        for z, up in ((z0 + 0.09, 1), (z1 + 0.05, -1)):
            if up > 0:
                cock(t, (x, y, z), (1, 0, 0), 1.05)
            else:
                t.pipe(
                    [
                        (x - 0.1, y, z1 - 0.01),
                        (x - 0.1, y, z),
                        (x + 0.055, y, z),
                        (x + 0.055, y, z - 0.12),
                    ],
                    0.0115,
                    BRASS,
                    8,
                    0.025,
                )
        t.tube((x + 0.055, y, z0 + 0.12), (x + 0.055, y, z1 + 0.02), 0.0095, BRASS, 10)
        for z in (1.5, 1.86, 2.2):
            t.box(
                (x - 0.002, x + 0.068), (y - 0.012, y + 0.012), (z - 0.012, z + 0.012), BRASS, 0.003
            )
    # The pipe under it that lets the tank run over.
    pipe = [
        (x - 0.1, 0.99, z0 - 0.02),
        (x + 0.22, 0.99, z0 - 0.02),
        (x + 0.3, 0.99, z0 - 0.09),
        (x + 0.3, 0.99, 0.62),
        (x + 0.24, 0.985, 0.4),
        (x + 0.1, 0.98, 0.3),
    ]
    with t.fine():
        t.pipe(curved([Vector(p) for p in pipe], 5), 0.021, COPPER, 12, 0)
        t.turned(
            (x + 0.06, 0.99, z0 - 0.02),
            (9, 0.99, z0 - 0.02),
            [(0, 0.036), (0.045, 0.036)],
            BRASS,
            6,
        )
        t.bar([(x + 0.3, 0.99, 0.86), (x + 0.3, 0.86, 0.86)], 0.026, 0.01, FRAME)


def filler(t: Train, x: float, y: float) -> None:
    """The mouth a tank is filled by, under a hinged lid with a clamp."""
    z = TANK_Z[1]
    neck = [(0.0, 0.225), (0.012, 0.225), (0.016, 0.19), (0.052, 0.188)]
    t.turned((x, y, z), (x, y, 9), neck, TOPS, 36, caps=False)
    lid = [(0.052, 0.2), (0.056, 0.206), (0.074, 0.206), (0.082, 0.198), (0.09, 0.12), (0.092, 0.0)]
    t.turned((x, y, z), (x, y, 9), lid, DULL, 36)
    with t.fine():
        t.bolts(
            around((x, y, z + 0.012), (0, 0, 1), 0.208, 12, 15), (0, 0, 1), TOPS.shaded(1.25), 0.011
        )
        for a in (-0.05, 0.05):
            t.box(
                (x - 0.262, x - 0.12),
                (y + a - 0.017, y + a + 0.017),
                (z + 0.076, z + 0.094),
                GEAR,
                0.003,
            )
        t.tube((x - 0.25, y - 0.085, z + 0.077), (x - 0.25, y + 0.085, z + 0.077), 0.013, GEAR, 10)
        t.box((x - 0.272, x - 0.225), (y - 0.03, y + 0.03), (z, z + 0.075), GEAR, 0.004)
        t.bar([(x - 0.2, y, z + 0.1), (x + 0.24, y, z + 0.1)], 0.036, 0.014, GEAR)
        t.tube((x + 0.225, y, z + 0.01), (x + 0.225, y, z + 0.15), 0.01, BRIGHT, 8)
        t.box((x + 0.195, x + 0.255), (y - 0.022, y + 0.022), (z, z + 0.035), GEAR, 0.004)
        t.tube(
            (x + 0.225, y - 0.055, z + 0.135), (x + 0.225, y + 0.055, z + 0.135), 0.0085, BRIGHT, 8
        )
        t.pipe(
            [
                (x + 0.02, y - 0.05, z + 0.093),
                (x + 0.02, y - 0.05, z + 0.135),
                (x + 0.02, y + 0.05, z + 0.135),
                (x + 0.02, y + 0.05, z + 0.093),
            ],
            0.0075,
            GEAR,
            6,
            0.02,
        )


def names(t: Train) -> None:
    """METROPOLITAN RAILWAY along both tanks, the company's arms between the words, and her number behind."""
    z = 1.872
    for s, name in ((-1, "right"), (1, "left")):
        at = s * TANK_Y[1]
        words = ((-1.938, -0.633, 0.222), (-0.228, -1.533, -2.388))[s > 0]
        for text, x, long in (("METROPOLITAN", words[0], 2.16), ("RAILWAY", words[2], 1.26)):
            with t.faint(OLIVE, 0.34):
                t.lettering(
                    text,
                    name,
                    at,
                    (x, z),
                    0.2,
                    YELLOW,
                    "roman",
                    long,
                    JET.towards(OLIVE, 0.25),
                    0.004,
                    bold=0.018,
                    curves=2,
                )
        arms(t, name, at, (words[1], z))
        middle = sum(BUNKER) / 2
        with t.faint(OLIVE, 0.34):
            t.lettering(
                "23",
                name,
                s * 1.128,
                (middle, 1.95),
                0.2,
                YELLOW,
                "roman",
                0.23,
                JET.towards(OLIVE, 0.25),
                0.004,
                bold=0.018,
                curves=2,
            )


def arms(t: Train, name: str, at: float, middle: tuple[float, float]) -> None:
    """The company's arms: on red in a gold ring a white shield with London's red cross and sword."""
    way = 1 if name == "left" else -1
    u, v = middle

    def on(outline: Outline, high: float, paint: Paint) -> None:
        t.sheet("side", outline, tuple(sorted((at, at + way * high))), paint)

    on(circle(u, v, 0.158, 40), 0.003, Paint((222, 176, 84)))
    on(circle(u, v, 0.137, 36), 0.0045, Paint((196, 46, 34)))
    shield = [
        (-0.082, 0.084),
        (-0.082, -0.01),
        *[
            (0.082 * math.cos(a), -0.01 - 0.094 * abs(math.sin(a)) ** 0.8)
            for a in (math.pi * (1 + k / 12) for k in range(1, 12))
        ],
        (0.082, -0.01),
        (0.082, 0.084),
    ]
    on([(u + a, v + b) for a, b in shield], 0.006, WHITE)
    with t.fine():
        for outline in (rect(-0.013, 0.013, -0.102, 0.084), rect(-0.082, 0.082, 0.004, 0.03)):
            on([(u + a, v + b) for a, b in outline], 0.0075, Paint((196, 46, 34)))
        s = 1 if name == "right" else -1
        on(
            [(u - s * 0.047 + a, v + b) for a, b in rect(-0.0045, 0.0045, 0.038, 0.078)],
            0.0075,
            Paint((196, 46, 34)),
        )
        on(
            [(u - s * 0.047 + a, v + b) for a, b in rect(-0.014, 0.014, 0.046, 0.051)],
            0.0075,
            Paint((196, 46, 34)),
        )
        for a in range(0, 360, 30):
            spot = (u + 0.1475 * math.cos(math.radians(a)), v + 0.1475 * math.sin(math.radians(a)))
            on(circle(*spot, 0.0055, 8), 0.0045, Paint((140, 96, 34)))


# Where her crew stands


def board_line(inset: float = 0.0) -> Outline:
    """The board's edge from its foot on the left tank over its top to the right one, (y, z), so far inside it."""
    foot = [
        (1.122, 2.4835),
        (1.06, 2.503),
        (1.0, 2.545),
        (0.95, 2.606),
        (0.915, 2.683),
        (0.89, 2.77),
        (0.872, 2.86),
        (0.862, 2.93),
    ]
    line = [Vector(p) for p in [*foot, *arc(0.582, 2.924, 0.28, 8.0, 90.0, 12), (0.0, 3.204)]]
    out = []
    for i, p in enumerate(line):
        way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        out.append((p.x - way.y * inset, p.y + way.x * inset))
    return [*out, *[(-y, z) for y, z in out[-2::-1]]]


def weatherboard(t: Train) -> None:
    """The board that is all the shelter her crew has, with its two round windows, edged in brass."""
    x, thick = CAB, 0.011
    z, r = BOILER
    a = math.asin((2.2 - z) / r)
    seat = [
        ((r + 0.004) * math.cos(b), z + (r + 0.004) * math.sin(b))
        for b in (a + (math.pi - 2 * a) * k / 28 for k in range(29))
    ]
    outline = [*board_line(), (-0.6, 2.4835), *seat[::-1], (0.6, 2.4835)]
    eyes = [(0.522, 2.886), (-0.522, 2.886)]
    holes = [circle(*eye, 0.152, 32) for eye in eyes]
    t.sheet("front", outline, (x - thick, x + thick), OLIVE, holes)
    edge = [Vector((x, *p)) for p in board_line()]
    with t.faint(OLIVE, 0.45):
        t.pipe(edge, 0.017, BRASS, 8, 0)
    for eye in eyes:
        t.turned((x - 0.004, *eye), (9, *eye), [(0, 0.156), (0.008, 0.156)], WINDOW, 32)
        for way in (-1, 1):
            at = x + way * thick
            ring = [(0.0, 0.186), (0.01, 0.184), (0.016, 0.174), (0.013, 0.153), (0.0, 0.15)]
            with t.faint(OLIVE, 0.5):
                t.turned((at, *eye), (at + way, *eye), ring, BRASS, 32, caps=False)
            with t.fine():
                t.bolts(
                    around((at + way * 0.013, *eye), (way, 0, 0), 0.169, 8),
                    (way, 0, 0),
                    OLD_BRASS,
                    0.0075,
                )
                for r0, r1, paint in ((0.2, 0.226, JET), (0.226, 0.238, YELLOW)):
                    t.turned(
                        (at, *eye),
                        (at + way, *eye),
                        [(0.0012, r1), (0.0012, r0)],
                        paint,
                        40,
                        caps=False,
                    )
    with t.fine():
        for name, at in (("front", x + thick), ("back", x - thick)):
            for inset, wide, paint in (
                (0.072, 0.014, YELLOW),
                (0.096, 0.034, JET),
                (0.12, 0.014, YELLOW),
            ):
                line = _above(board_line(inset), 2.505)
                t.lining(name, at, line, wide, paint, closed=False, lift=0.0014)
            low = [
                (s * y, h) for s in (1, -1) for y, h in ((0.72, 2.52), (0.86, 2.52), (0.98, 2.515))
            ]
            heads(t, [(at, *p) for p in low], (1 if name == "front" else -1, 0, 0), OLIVE, 0.011)
        for s in (-1, 1):
            t.box(
                (x + thick, x + 0.055),
                (min(s * 0.62, s * 1.08), max(s * 0.62, s * 1.08)),
                (2.484, 2.492),
                OLIVE,
            )
            t.box(
                (x + thick, x + 0.02),
                (min(s * 0.62, s * 1.0), max(s * 0.62, s * 1.0)),
                (2.484, 2.535),
                OLIVE,
            )
    gauges(t)


def _above(line: Outline, low: float) -> Outline:
    """What of an arch stands over a level, cut off there."""
    middle = len(line) // 2
    foot = next(i for i in range(middle, -1, -1) if line[i][1] < low)
    (y0, z0), (y1, z1) = line[foot], line[foot + 1]
    end = (y0 + (y1 - y0) * (low - z0) / (z1 - z0), low)
    half = [end, *line[foot + 1 : middle + 1]]
    return [*half, *[(-y, z) for y, z in half[-2::-1]]]


def gauges(t: Train) -> None:
    """The two steam gauges on the board over the fire, with their pipes and the lamp that lights them in the tunnels."""
    x = CAB - 0.011
    for y, r, hand in ((0.13, 0.1, 38.0), (-0.155, 0.088, -62.0)):
        at = Vector((x, y, 2.985))
        t.turned(
            at,
            at - Vector((1, 0, 0)),
            [(0.0, 0.92 * r), (0.03, r), (0.055, r), (0.06, 0.88 * r)],
            BRASS,
            28,
        )
        t.turned(
            at - Vector((0.0605, 0, 0)),
            at - Vector((1, 0, 0)),
            [(0, 0.88 * r), (0.0005, 0.88 * r)],
            DIAL,
            28,
        )
        with t.fine():
            out = Vector((-1, 0, 0))
            face = at + out * 0.0625
            for k in range(13):
                a = math.radians(-135 + 270 * k / 12)
                way = Vector((0, -math.sin(a), math.cos(a)))
                t.bar([face + way * 0.62 * r, face + way * 0.8 * r], 0.0035, 0.001, JET, out)
            a = math.radians(hand)
            way = Vector((0, -math.sin(a), math.cos(a)))
            t.bar(
                [face + out * 0.003 - way * 0.2 * r, face + out * 0.003 + way * 0.7 * r],
                0.005,
                0.0015,
                JET,
                out,
            )
            t.turned(face, face + out, [(0, 0.012), (0.006, 0.01), (0.006, 0)], BRASS, 10)
            t.pipe(
                curved(
                    [
                        at + Vector((-0.025, 0, -r)),
                        at + Vector((-0.03, 0.01, -r - 0.06)),
                        Vector((x - 0.05, 0.6 * y, 2.72)),
                        Vector((x - 0.07, 0.5 * y, CROWN)),
                    ],
                    5,
                ),
                0.0065,
                COPPER,
                8,
                0,
            )


def backhead(t: Train) -> None:
    """The back of the firebox with its door, and the brass round it that covers what stands out behind the board."""
    x, z, r = BACKHEAD, *BOILER
    half, turn = 0.564, 27.5
    top = arc(0.0, z, r, turn, 180.0 - turn, 30)
    shape = [(-half, FLOOR - 0.35), (half, FLOOR - 0.35), *top]
    t.sheet("front", shape, (x - 0.012, x + 0.01), GEAR, bevel=0.004)
    over = arc(0.0, z, r + 0.005, turn, 180.0 - turn, 30)
    wrap = [[(at, *p) for p in over] for at in (x - 0.018, x - 0.012, CAB)]
    for a, b in pairwise(wrap):
        for i in range(len(top) - 1):
            y, h = top[i]
            t.face([a[i], a[i + 1], b[i + 1], b[i]], BRASS, (0, y, h - z))
    with t.both_sides():
        t.box((x, CAB), (half - 0.02, TANK_Y[0] + 0.002), (FLOOR, 2.262), GEAR)
        rim = [(half - 0.034, FLOOR + 0.02), *arc(0.0, z, r - 0.034, turn, 90.0, 14)]
        heads(
            t, strung([(x - 0.012, *p) for p in rim], 0.075), (-1, 0, 0), GEAR.shaded(1.2), 0.0125
        )
    with t.fine():
        ring = arc(0.0, z, r - 0.004, turn, 180.0 - turn, 30)
        t.pipe([(x - 0.018, *p) for p in ring], 0.0095, BRASS, 6, 0)
        stays = [(y, h) for h in (1.36, 1.52, 1.93, 2.03) for y in (-0.44, -0.3, 0.3, 0.44)]
        heads(t, [(x - 0.012, *p) for p in stays], (-1, 0, 0), GEAR.shaded(1.15), 0.0095)
    hole = [(0.17 * math.cos(a), 1.66 + 0.135 * math.sin(a)) for a in _turns(28)]
    t.sheet("front", hole, (x - 0.0135, x - 0.012), FIRE)
    with t.fine():
        blaze = ((214, 86, 30), (232, 112, 36), (246, 146, 50), (255, 184, 80), (255, 216, 128))
        for k, colour in enumerate(blaze):
            size = 1.0 - 0.19 * k
            ring = [(size * y, 1.66 - 0.012 * k + size * (h - 1.66)) for y, h in hole]
            t.face([(x - 0.0145 - 0.0012 * k, *p) for p in ring], Paint(colour), (-1, 0, 0))
        lip = [(x - 0.014, 1.12 * y, 1.66 + 1.14 * (h - 1.66)) for y, h in hole]
        t.pipe(lip, 0.017, GEAR.shaded(1.5), 8, 0, closed=True)
    with t.moved(x - 0.034, 0.222, 1.66, -138.0):
        oval = [(math.cos(a), math.sin(a)) for a in _turns(24)]
        t.sheet(
            "front",
            [(-0.2 + 0.172 * u, 0.15 * v) for u, v in oval],
            (-0.03, -0.012),
            DULL,
            bevel=0.004,
        )
        with t.fine():
            t.sheet(
                "front",
                [(-0.2 + 0.13 * u, 0.11 * v) for u, v in oval],
                (0.002, 0.008),
                Paint((112, 84, 70), "iron"),
            )
            for h in (-0.07, 0.07):
                t.box((-0.036, -0.028), (-0.33, 0.012), (h - 0.014, h + 0.014), GEAR, 0.002)
            t.tube((-0.017, 0, -0.11), (-0.017, 0, 0.11), 0.013, GEAR, 10)
            grip = [
                (-0.03, -0.35, 0.035),
                (-0.075, -0.36, 0.035),
                (-0.075, -0.36, -0.045),
                (-0.03, -0.35, -0.045),
            ]
            t.pipe(grip, 0.0075, BRIGHT, 6, 0.015)
    t.box((x - 0.15, x - 0.01), (-0.26, 0.26), (1.862, 1.876), GEAR, 0.003)
    with t.fine():
        for y in (-0.21, 0.21):
            t.sheet(
                "side",
                [(x - 0.01, 1.862), (x - 0.125, 1.862), (x - 0.01, 1.76)],
                (y - 0.005, y + 0.005),
                GEAR,
            )
        oil_can(t, Vector((x - 0.085, -0.13, 1.876)), 1.0, BRASS)
        oil_can(t, Vector((x - 0.08, 0.05, 1.876)), 0.8, COPPER)
    regulator(t, x - 0.012)
    for y in (-0.216, 0.216):
        glass(t, x - 0.012, y)
    valves(t, x - 0.012)


def oil_can(t: Train, at: Vector, size: float, paint: Paint) -> None:
    body = [
        (0.0, 0.0),
        (0.0, 0.045),
        (0.005, 0.047),
        (0.075, 0.044),
        (0.1, 0.03),
        (0.115, 0.012),
        (0.13, 0.013),
        (0.133, 0.0),
    ]
    t.turned(
        at, at + Vector((0, 0, 1)), [(a * size, r * size) for a, r in body], paint, 14, caps=False
    )
    spout = [at + Vector(p) * size for p in ((0, -0.04, 0.05), (0, -0.09, 0.1), (0, -0.115, 0.165))]
    t.pipe(spout, 0.0065 * size, paint, 6, 0.03)
    grip = [
        at + Vector(p) * size
        for p in ((0, 0.04, 0.02), (0, 0.085, 0.03), (0, 0.085, 0.09), (0, 0.035, 0.095))
    ]
    t.pipe(grip, 0.005 * size, paint, 6, 0.02)


def regulator(t: Train, x: float) -> None:
    """The regulator, an upright handle that swings along a brass quadrant."""
    z = 2.2
    gland = [
        (0.0, 0.08),
        (0.014, 0.08),
        (0.018, 0.056),
        (0.045, 0.052),
        (0.048, 0.064),
        (0.066, 0.064),
        (0.07, 0.03),
        (0.1, 0.028),
    ]
    t.turned((x, 0, z), (-9, 0, z), gland, BRASS, 22)
    hub = Vector((x - 0.105, 0, z))
    t.turned(
        hub, hub - Vector((1, 0, 0)), [(-0.015, 0.042), (0.022, 0.042), (0.028, 0.03)], BRIGHT, 18
    )
    tip = hub + Vector((-0.02, 0.07, 0.4))
    way = (tip - hub).normalized()
    with t.fine():
        t.bolts(
            [(x - 0.014, y, z + v) for y, v in ((0.064, 0), (-0.064, 0), (0, 0.064), (0, -0.064))],
            (-1, 0, 0),
            OLD_BRASS,
            0.011,
        )
        t.bar([hub, hub.lerp(tip, 0.72)], 0.014, 0.034, BRIGHT, (1, 0, 0))
        grip = [(0.0, 0.0), (0.0, 0.014), (0.03, 0.013), (0.07, 0.019), (0.12, 0.016), (0.128, 0.0)]
        t.turned(hub.lerp(tip, 0.7), tip, grip, BRIGHT, 12, caps=False)
        bow = [
            (0.255 * math.cos(math.radians(a)), z + 0.255 * math.sin(math.radians(a)))
            for a in range(58, 123, 6)
        ]
        t.sheet("front", ribbon_of(bow, 0.03), (x - 0.092, x - 0.082), BRASS)
        for y, h in (bow[0], bow[-1]):
            t.tube((x, y, h), (x - 0.088, y, h), 0.009, BRASS, 8)
            nut(t, (x - 0.092, y, h), (-1, 0, 0), OLD_BRASS, 0.012)
    del way


def glass(t: Train, x: float, y: float) -> None:
    """A gauge glass between its two brass cocks, with the drain under it."""
    low, high = 2.0, 2.3
    s = 1 if y > 0 else -1
    with t.fine():
        for z in (low, high):
            t.turned(
                (x, y, z),
                (-9, y, z),
                [(0.0, 0.034), (0.01, 0.034), (0.012, 0.019), (0.085, 0.019), (0.09, 0.012)],
                BRASS,
                12,
            )
            up = 1 if z == low else -1
            t.turned(
                (x - 0.062, y, z - 0.03 * up),
                (x - 0.062, y, z + up),
                [(0.0, 0.019), (0.05, 0.019), (0.052, 0.025), (0.072, 0.025), (0.075, 0.015)],
                BRASS,
                10,
            )
            t.tube(
                (x - 0.062, y + s * 0.02, z), (x - 0.062, y + s * 0.07, z + 0.01), 0.0065, BRIGHT, 8
            )
            t.ball((x - 0.062, y + s * 0.073, z + 0.01), 0.0115, BRIGHT, 8)
        t.tube((x - 0.062, y, low + 0.03), (x - 0.062, y, high - 0.03), 0.011, WATER, 10)
        t.pipe(
            [
                (x - 0.062, y, low - 0.02),
                (x - 0.062, y, low - 0.09),
                (x - 0.03, y + s * 0.1, 1.82),
                (x - 0.03, y + s * 0.1, FLOOR),
            ],
            0.0075,
            COPPER,
            8,
            0.05,
        )


def valves(t: Train, x: float) -> None:
    """The taps on the back of the firebox: one a side with a wheel and a pipe down, and the row to try the water by."""
    with t.fine():
        for y, z, size in ((0.42, 2.12, 0.062), (-0.43, 2.1, 0.07)):
            t.turned(
                (x, y, z),
                (-9, y, z),
                [
                    (0, 0.045),
                    (0.012, 0.045),
                    (0.015, 0.028),
                    (0.06, 0.028),
                    (0.065, 0.038),
                    (0.095, 0.038),
                    (0.1, 0.022),
                    (0.13, 0.016),
                ],
                BRASS,
                16,
            )
            t.tube((x - 0.12, y, z), (x - 0.17, y, z), 0.009, BRIGHT, 8)
            t.handwheel((x - 0.165, y, z), (-1, 0, 0), size, GEAR, 4)
            s = 1 if y > 0 else -1
            for d in (0.0,) if y > 0 else (0.0, 0.05):
                line = [
                    (x - 0.075, y + s * d * 0.6, z - 0.035),
                    (x - 0.075, y + s * d * 0.6, z - 0.2),
                    (x - 0.04 - 0.5 * d, y + s * (0.05 + d), 1.7),
                    (x - 0.04 - 0.5 * d, y + s * (0.05 + d), FLOOR),
                ]
                t.pipe(line, 0.0135, COPPER, 10, 0.06)
        for k, z in enumerate((2.36, 2.27, 2.18)):
            y = -0.33 - 0.02 * k
            cock(t, (x, y + 0.02 * k, z - 0.12), (-1, 0, 0), 0.62)


def footplate(t: Train) -> None:
    """The boarded floor between the tanks and the bunker, the reversing lever in its sector on the left, and the brake."""
    back = BUNKER[1]
    t.boards("top", (back, BACKHEAD), (-0.6, 0.6), (FLOOR - 0.05, FLOOR), 9, FLOORING, seed=3)
    with t.both_sides():
        t.box((back, TANK[0]), (0.6, 1.1), (FLOOR - 0.05, FLOOR), FRAME.shaded(1.3), 0.004)
        with t.fine():
            for k in range(3):
                x = back + 0.07 + 0.105 * k
                t.box(
                    (x - 0.006, x + 0.006), (0.64, 1.07), (FLOOR, FLOOR + 0.005), FRAME.shaded(1.8)
                )
            for x in (TANK[0] - 0.035, back + 0.04):
                y = 1.075
                ends = [(x, y, 1.42), (x, y, 2.36)]
                posts = [
                    ((x + (0.04 if x > -3.7 else -0.045), y - 0.02, z), (x, y, z))
                    for z in (1.46, 2.32)
                ]
                t.handrail(ends, posts, BRIGHT, 0.0145)
    reverser(t)
    brake(t)
    with t.fine():
        shovel(t)


def reverser(t: Train) -> None:
    """The lever that sets her valves and her way, in its notched sector beside the fire."""
    x, y = -2.62, 0.475
    foot = Vector((x, y, FLOOR - 0.12))
    top = Vector((x + 0.16, y, 2.5))
    way = (top - foot).normalized()
    t.bar([foot, top - way * 0.16], 0.02, 0.055, BRIGHT.shaded(0.9), (0, 1, 0))
    grip = [(0, 0.0), (0, 0.013), (0.02, 0.018), (0.09, 0.022), (0.15, 0.018), (0.165, 0.0)]
    t.turned(top - way * 0.17, top, grip, BRIGHT, 12, caps=False)
    r = 0.62
    for d in (-0.032, 0.032):
        bow = [
            (x + r * math.cos(math.radians(a)), FLOOR - 0.12 + r * math.sin(math.radians(a)))
            for a in range(58, 113, 5)
        ]
        t.sheet("side", ribbon_of(bow, 0.06), (y + d - 0.007, y + d + 0.007), GEAR, bevel=0.002)
    with t.fine():
        for a in range(60, 112, 3):
            p = Vector(
                (
                    x + (r + 0.031) * math.cos(math.radians(a)),
                    y,
                    FLOOR - 0.12 + (r + 0.031) * math.sin(math.radians(a)),
                )
            )
            t.box(
                (p.x - 0.004, p.x + 0.004), (y - 0.04, y + 0.04), (p.z - 0.004, p.z + 0.004), BRIGHT
            )
        for a in (59, 111):
            p = (x + r * math.cos(math.radians(a)), FLOOR - 0.12 + r * math.sin(math.radians(a)))
            t.tube((p[0], y - 0.045, p[1]), (p[0], y + 0.045, p[1]), 0.012, GEAR, 8)
            t.box(
                (p[0] - 0.02, p[0] + 0.02),
                (y - 0.035, y + 0.035),
                (FLOOR, p[1] - 0.01),
                GEAR,
                0.003,
            )
        latch = top - way * 0.13 + Vector((-0.06, 0, -0.01))
        t.bar(
            [top - way * 0.19, latch, top - way * 0.02 + Vector((-0.045, 0, 0))],
            0.009,
            0.014,
            BRIGHT,
            (0, 1, 0),
        )
        t.tube(
            foot + way * 0.62 + Vector((-0.036, 0, 0)),
            top - way * 0.18 + Vector((-0.036, 0, 0)),
            0.0065,
            BRIGHT,
            8,
        )


def brake(t: Train) -> None:
    """The hand brake, a column with a crank by the bunker on the fireman's side."""
    x, y = -3.68, -0.44
    column = [
        (0.0, 0.082),
        (0.014, 0.082),
        (0.018, 0.05),
        (0.05, 0.038),
        (0.1, 0.031),
        (0.78, 0.027),
        (0.81, 0.036),
        (0.835, 0.042),
        (0.85, 0.036),
        (0.86, 0.018),
        (1.02, 0.018),
    ]
    t.turned((x, y, FLOOR), (x, y, 9), column, GEAR.shaded(1.3), 16)
    hub = Vector((x, y, FLOOR + 1.02))
    with t.fine():
        t.turned(
            hub - Vector((0, 0, 0.01)),
            hub + Vector((0, 0, 1)),
            [(0, 0.034), (0.04, 0.034), (0.046, 0.02)],
            BRIGHT,
            14,
        )
        for a in (30.0, 210.0):
            out = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            t.bar(
                [hub + Vector((0, 0, 0.015)), hub + out * 0.2 + Vector((0, 0, 0.015))],
                0.026,
                0.016,
                BRIGHT,
            )
            at = hub + out * 0.185 + Vector((0, 0, 0.02))
            t.turned(
                at,
                at + Vector((0, 0, 1)),
                [(0.0, 0.0), (0.0, 0.012), (0.04, 0.019), (0.09, 0.016), (0.1, 0.0)],
                FLOORING.shaded(0.9),
                10,
                caps=False,
            )
        t.bolts(
            [
                (x + 0.06 * u, y + 0.06 * v, FLOOR + 0.014)
                for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1))
            ],
            (0, 0, 1),
            GEAR,
            0.011,
        )


def shovel(t: Train) -> None:
    """The fireman's shovel, stood against the bunker."""
    ash, worn = Paint((146, 112, 74), "matte"), Paint((120, 120, 124), "iron")
    with t.moved(-3.86, 0.36, FLOOR + 0.02, 0.0), t.moved(0, 0, 0, -84.0, "Y"):
        blade = [(-0.0, -0.12), (0.24, -0.13), (0.3, -0.08), (0.3, 0.08), (0.24, 0.13), (0.0, 0.12)]
        t.sheet("top", [(0.3 - u, v) for u, v in blade], (0.0, 0.006), worn)
        t.tube((0.28, 0, 0.004), (0.4, 0, 0.02), 0.022, worn, 8)
        t.pipe(curved([(0.36, 0, 0.02), (0.6, 0.0, 0.05), (0.98, 0.0, 0.04)], 4), 0.0155, ash, 8, 0)
        t.tube((0.98, -0.055, 0.04), (0.98, 0.055, 0.04), 0.0155, ash, 8)


def bunker(t: Train) -> None:
    """The narrow bunker across her back, heaped with coal, with a high plate behind it."""
    (x0, x1), z0, z1, w = BUNKER, FLOOR, RIM, 1.128
    skin = 0.022
    plan = rounded([(x0, -w), (x1, -w), (x1, w), (x0, w)], [0.03, 0.07, 0.07, 0.03], 6)
    inner = rounded(
        [
            (x0 + skin, -w + skin),
            (x1 - skin, -w + skin),
            (x1 - skin, w - skin),
            (x0 + skin, w - skin),
        ],
        [0.02, 0.055, 0.055, 0.02],
        6,
    )
    t.sheet("top", plan, (z0, z1), OLIVE, [inner])
    crest = [(-w, z1 - 0.02), (w, z1 - 0.02), (w, 2.916), (-w, 2.916)]
    t.sheet("front", rounded(crest, [0, 0, 0.16, 0.16], 8), (x0, x0 + 0.02), OLIVE)
    with t.both_sides():
        wing = [
            (x0, z1 - 0.01),
            (x0 + 0.41, z1 - 0.01),
            (x0 + 0.38, 2.46),
            (x0 + 0.312, 2.54),
            (x0 + 0.2, 2.61),
            (x0 + 0.1, 2.68),
            (x0, 2.8),
        ]
        t.sheet("side", wing, (w - 0.02, w), OLIVE)
        rim = [
            (x0 + 0.41, w - 0.01, z1),
            (x1 - 0.05, w - 0.01, z1),
            (x1 - 0.01, w - 0.05, z1),
            (x1 - 0.01, 0, z1),
        ]
        with t.fine():
            t.pipe(rim, 0.016, OLIVE, 8, 0.02)
        lip = [(x0 + 0.41, w - 0.01, z1), *[(u, w - 0.01, z) for u, z in wing[2:-1]]]
        with t.fine():
            t.pipe(lip, 0.015, OLIVE, 8, 0.02)
        top = [
            (x0 + 0.01, w, 2.76),
            *[(x0 + 0.01, y, z) for y, z in arc(w - 0.16, 2.756, 0.16, 5.0, 90.0, 8)],
            (x0 + 0.01, 0, 2.916),
        ]
        with t.fine():
            t.pipe(top, 0.015, OLIVE, 8, 0)
        heads(
            t,
            spaced((x0 + 0.07, w, z0 + 0.045), (x1 - 0.1, w, z0 + 0.045), 0.1),
            (0, 1, 0),
            OLIVE.shaded(1.1),
        )
        heads(
            t,
            spaced((x0 + 0.07, w, z1 - 0.045), (x1 - 0.1, w, z1 - 0.045), 0.1),
            (0, 1, 0),
            OLIVE.shaded(1.1),
        )
        heads(
            t,
            spaced((x0, 0.05, z0 + 0.045), (x0, w - 0.05, z0 + 0.045), 0.1),
            (-1, 0, 0),
            OLIVE.shaded(1.1),
        )
        heads(
            t,
            spaced((x0, 0.05, z1 - 0.012), (x0, w - 0.05, z1 - 0.012), 0.1),
            (-1, 0, 0),
            OLIVE.shaded(1.1),
        )
    lined(t, "back", x0, (-1.032, 1.032), (1.308, 2.334), 0.126)
    lined(t, "back", x0, (-0.996, 0.996), (2.472, 2.844), 0.05)
    for name, s in (("left", 1), ("right", -1)):
        lined(t, name, s * w, (x0 + 0.072, x1 - 0.085), (1.308, 2.334), 0.075)
    # The door the coal is shovelled out by.
    with t.fine():
        for a, b, h in ((-0.32, 0.32, 0.0),):
            frame = rounded(
                [(a, z0 + 0.02), (b, z0 + 0.02), (b, 1.68), (a, 1.68)], [0.0, 0.0, 0.1, 0.1], 5
            )
            hole = rounded(
                [(a + 0.05, z0 + 0.03), (b - 0.05, z0 + 0.03), (b - 0.05, 1.63), (a + 0.05, 1.63)],
                [0.0, 0.0, 0.07, 0.07],
                5,
            )
            t.sheet("front", frame, (x1, x1 + 0.014), OLIVE.shaded(0.9), [hole])
            t.sheet("front", hole, (x1 + 0.001, x1 + 0.003), SOOT)
            heads(
                t,
                strung(
                    [
                        (x1 + 0.014, y * 0.96, z)
                        for y, z in rounded(
                            [(a, z0 + 0.04), (a, 1.66), (b, 1.66), (b, z0 + 0.04)], 0.08, 4
                        )
                    ],
                    0.09,
                ),
                (1, 0, 0),
                OLIVE.shaded(1.05),
                0.009,
            )
            del h
        rng = random.Random(9)
        for _ in range(26):
            at = (x1 + rng.uniform(0.0, 0.1), rng.uniform(-0.22, 0.22), z0 + rng.uniform(0.02, 0.2))
            t.lump(at, rng.uniform(0.03, 0.062), COAL.varied(rng, 0.3), rng)
    heap = (x0 + 0.115, x1 - 0.09)

    def height(x: float, y: float) -> float:
        along = (x - heap[0]) / (heap[1] - heap[0])
        rough = 0.05 * noise.noise(Vector((x * 4, y * 3.2, 4.2))) + 0.03 * noise.noise(
            Vector((x * 11, y * 11, 1.7))
        )
        high = (
            z1
            - 0.05
            + 0.24 * math.sin(math.pi * (0.28 + 0.6 * along)) * (1.0 - abs(y / w) ** 4)
            + rough
        )
        return min(high, z1 - 0.03 + 1.1 * min(w - 0.1 - abs(y), 1.4 * (heap[1] - x)))

    t.sheet("top", inner, (z1 - 0.1, z1 - 0.09), SOOT)
    t.coal(heap, (-w + 0.115, w - 0.115), height, 11, (0.1, 0.19), spread=0.66, loose=0.7)


# Her ends


def beams(t: Train) -> None:
    """The red beams with their buffers, hooks and chains."""
    z0, z1, w = 0.768, 1.212, 1.134
    for way in (1, -1):
        out = way * BEAM
        inner = way * (BEAM - 0.16)
        t.box((min(out, inner), max(out, inner)), (-w, w), (z0, z1), RED, 0.012)
        face = "front" if way > 0 else "back"
        with t.fine():
            t.lining(
                face,
                out,
                rect(-w + 0.035, w - 0.035, z0 + 0.035, z1 - 0.035, 0.02, 3),
                0.014,
                YELLOW,
            )
        for s in (-1, 1):
            buffer(t, out, s * 0.864, 0.99, way)
            with t.fine():
                for y in (0.4, 0.55):
                    for z in (0.86, 1.12):
                        nut(t, (out, s * y, z), (way, 0, 0), RED.shaded(0.8), 0.02)
                ring = Vector((out, s * 0.475, 0.99))
                t.turned(
                    ring,
                    ring + Vector((way, 0, 0)),
                    [(0, 0.05), (0.012, 0.05), (0.016, 0.03), (0.04, 0.03)],
                    GEAR,
                    16,
                )
                t.turned(
                    ring + Vector((way * 0.055, -0.012, 0)),
                    ring + Vector((way * 0.055, 1, 0)),
                    [(0, 0.032), (0.024, 0.032)],
                    GEAR,
                    14,
                )
            chain = [
                ring + Vector((way * 0.06, 0, -0.02)),
                ring + Vector((way * 0.075, 0, -0.2)),
                ring + Vector((way * 0.07, 0, -0.46)),
            ]
            t.links(chain, GEAR, 0.105, 0.0105)
            with t.fine():
                low = chain[-1]
                claw = [
                    low,
                    low + Vector((0, 0, -0.05)),
                    low + Vector((way * 0.03, 0, -0.1)),
                    low + Vector((way * 0.075, 0, -0.085)),
                    low + Vector((way * 0.085, 0, -0.04)),
                ]
                t.pipe(claw, 0.013, GEAR, 8, 0.02)
        plate = rounded([(-0.21, 0.88), (0.21, 0.88), (0.21, 1.1), (-0.21, 1.1)], 0.1, 6)
        t.sheet("front", plate, tuple(sorted((out, out + way * 0.018))), GEAR, bevel=0.004)
        hook(t, out + way * 0.018, way)


def buffer(t: Train, x: float, y: float, z: float, way: int) -> None:
    """A buffer in a tapered red housing on a square plate, with a round dark head, and a wooden block under the plate."""
    ends = tuple(sorted((x, x + way * 0.03)))
    t.box(ends, (y - 0.2, y + 0.2), (z - 0.2, z + 0.2), RED, 0.008)
    for a in (-0.155, 0.155):
        for b in (-0.155, 0.155):
            nut(t, (x + way * 0.03, y + a, z + b), (way, 0, 0), RED.shaded(0.72), 0.022)
    foot, ahead = (x + way * 0.03, y, z), (x + way * 9, y, z)
    case = [
        (0.0, 0.175),
        (0.014, 0.17),
        (0.026, 0.152),
        (0.06, 0.146),
        (0.27, 0.112),
        (0.278, 0.122),
        (0.306, 0.122),
        (0.312, 0.112),
        (0.312, 0.06),
    ]
    t.turned(foot, ahead, case, RED, 28, caps=False)
    t.turned(foot, ahead, [(0.31, 0.058), (0.46, 0.058)], BRIGHT, 20, caps=False)
    head = [
        (0.44, 0.066),
        (0.462, 0.1),
        (0.474, 0.196),
        (0.486, 0.2),
        (0.5, 0.198),
        (0.512, 0.15),
        (0.52, 0.0),
    ]
    t.turned(foot, ahead, head, GEAR.shaded(1.15), 36)


def hook(t: Train, x: float, way: int) -> None:
    """The drawhook in its slot with the three links that couple her."""
    z = 0.99
    shape = [
        (0.0, -0.036),
        (0.13, -0.036),
        (0.2, -0.078),
        (0.272, -0.045),
        (0.286, 0.022),
        (0.25, 0.078),
        (0.214, 0.07),
        (0.234, 0.015),
        (0.205, -0.015),
        (0.16, 0.0),
        (0.13, 0.036),
        (0.0, 0.036),
    ]
    t.sheet(
        "side",
        [(x + way * u, z + v) for u, v in rounded(shape, 0.018, 3)],
        (-0.024, 0.024),
        GEAR,
        bevel=0.005,
    )
    with t.fine():
        slot = rounded([(-0.055, 0.93), (0.055, 0.93), (0.055, 1.05), (-0.055, 1.05)], 0.05, 5)
        t.sheet("front", slot, tuple(sorted((x, x + way * 0.002))), SOOT)
        for y in (-0.14, 0.14):
            nut(t, (x, y, z), (way, 0, 0), GEAR, 0.024)
        at = Vector((x + way * 0.205, 0, z - 0.03))
        spots = [at, at + Vector((way * 0.02, 0, -0.27)), at + Vector((way * 0.02, 0, -0.55))]
        for k, (a, b) in enumerate(pairwise([spots[0], spots[1] + Vector((0, 0, 0.03)), spots[2]])):
            wide, r = 0.045, 0.0165
            middle, half = (a + b) / 2, (a - b).length / 2
            across = Vector((0, 1, 0)) if k % 2 == 0 else Vector((1, 0, 0))
            up = (a - b).normalized()
            oval = rounded(
                [(-half, -wide), (half, -wide), (half, wide), (-half, wide)], wide * 0.98, 5
            )
            t.pipe([middle + up * u + across * v for u, v in oval], r, GEAR, 8, 0, closed=True)


def front_deck(t: Train) -> None:
    """The plate over the truck before the smokebox, with the lamps and the board that tells where she is bound."""
    x0, x1 = SMOKEBOX[1], BEAM - 0.15
    t.box((x0, x1), (-0.618, 0.618), (FLOOR - 0.02, FLOOR), DULL)
    with t.both_sides():
        t.sheet(
            "top",
            [(x1 - 0.34, 0.6), (x1, 0.6), (x1, 1.11), (x1 - 0.1, 1.11), (x1 - 0.34, 0.86)],
            (FLOOR - 0.02, FLOOR),
            DULL,
        )
        t.box((x1 - 0.02, x1 + 0.01), (0.0, 1.1), (FLOOR - 0.05, FLOOR + 0.028), DULL, 0.003)
        heads(
            t,
            spaced((x0 + 0.64, 0.585, FLOOR), (x1 - 0.04, 0.585, FLOOR), 0.09),
            (0, 0, 1),
            DULL.shaded(1.25),
            0.011,
        )
        heads(
            t,
            spaced((x1 - 0.06, 0.1, FLOOR), (x1 - 0.06, 1.06, FLOOR), 0.096),
            (0, 0, 1),
            DULL.shaded(1.25),
            0.011,
        )
        lamp(t, 4.26, 0.79)
    board(t)


def lamp(t: Train, x: float, y: float) -> None:
    """One of her big square lamps."""
    z = FLOOR + 0.03
    t.box((x - 0.12, x + 0.12), (y - 0.115, y + 0.115), (z, z + 0.27), DULL, 0.01)
    roof = [
        [
            (x + a * h, y + b * h, z + up)
            for a, b in ((-0.125, -0.12), (0.125, -0.12), (0.125, 0.12), (-0.125, 0.12))
        ]
        for up, h in ((0.27, 1.0), (0.285, 1.0), (0.345, 0.5))
    ]
    t.loft(roof, DULL)
    chimney_ = [
        (0.34, 0.055),
        (0.36, 0.05),
        (0.4, 0.05),
        (0.402, 0.072),
        (0.415, 0.072),
        (0.435, 0.03),
        (0.44, 0.0),
    ]
    t.turned((x, y, z), (x, y, 9), chimney_, DULL, 18)
    eye = (x + 0.12, y, z + 0.13)
    t.turned(
        eye,
        (9, *eye[1:]),
        [(0, 0.096), (0.02, 0.096), (0.03, 0.088), (0.032, 0.076), (0.01, 0.074)],
        BRASS,
        28,
        caps=False,
    )
    t.turned(
        eye, (9, *eye[1:]), [(0.012, 0.08), (0.03, 0.062), (0.042, 0.034), (0.046, 0.0)], LENS, 24
    )
    with t.fine():
        t.pipe(
            [
                (x, y - 0.1, z + 0.3),
                (x, y - 0.085, z + 0.47),
                (x, y + 0.085, z + 0.47),
                (x, y + 0.1, z + 0.3),
            ],
            0.0075,
            DULL,
            6,
            0.04,
        )
        t.box(
            (x - 0.03, x + 0.03),
            (y - 0.115 - 0.004, y - 0.115),
            (z + 0.04, z + 0.22),
            DULL.shaded(1.25),
        )
        t.box((x - 0.145, x - 0.12), (y - 0.026, y + 0.026), (z - 0.03, z + 0.2), GEAR, 0.003)
        for v in (0.05, 0.215):
            t.box(
                (x + 0.012, x + 0.05), (y + 0.115, y + 0.122), (z + v, z + v + 0.02), BRASS, 0.002
            )


def board(t: Train) -> None:
    """BAKER ST. in black on cream, in its holder between the lamps."""
    x, half, z0, z1 = 4.4, 0.5, FLOOR + 0.05, FLOOR + 0.3
    t.box((x - 0.012, x + 0.012), (-half, half), (z0, z1), CREAM, 0.003)
    with t.fine():
        t.lining(
            "front",
            x + 0.012,
            rect(-half + 0.022, half - 0.022, z0 + 0.022, z1 - 0.022),
            0.008,
            JET,
        )
        t.lettering(
            "BAKER ST.",
            "front",
            x + 0.012,
            (0.0, (z0 + z1) / 2),
            0.135,
            JET,
            "block",
            0.82,
            depth=0.002,
            bold=0.01,
        )
        for y in (-0.36, 0.36):
            t.box((x - 0.03, x - 0.012), (y - 0.022, y + 0.022), (FLOOR, z1 - 0.03), GEAR, 0.003)
            t.box(
                (x - 0.05, x + 0.034), (y - 0.034, y + 0.034), (FLOOR, FLOOR + 0.012), GEAR, 0.003
            )
            t.box((x + 0.012, x + 0.024), (y - 0.022, y + 0.022), (FLOOR, z0 + 0.03), GEAR, 0.003)


def guards(t: Train) -> None:
    """The irons before the first and behind the last wheels that sweep the rails."""
    for way in (1, -1):
        x = way * (BEAM - 0.17)
        with t.both_sides():
            line = [
                (x, 0.755, 0.86),
                (x, 0.755, 0.5),
                (x + way * 0.05, 0.755, 0.3),
                (x + way * 0.05, 0.755, 0.1),
            ]
            t.bar([Vector(p) for p in line], 0.075, 0.03, FRAME, (1, 0, 0))
            t.box(
                (min(x, x + way * 0.05), max(x, x + way * 0.05)),
                (0.7, 0.81),
                (0.78, 0.92),
                FRAME,
                0.006,
            )
            nut(t, (x + way * 0.05, 0.725, 0.85), (way, 0, 0), FRAME, 0.016)
            nut(t, (x + way * 0.05, 0.785, 0.85), (way, 0, 0), FRAME, 0.016)


def steps(t: Train) -> None:
    """The riveted plates below the doorways and the bunker, with the steps up to the footplate."""
    y0, y1 = 1.066, 1.09
    line = [
        (-4.34, 1.25),
        (-3.53, 1.25),
        (-3.53, 0.3),
        (-3.6, 0.25),
        (-3.9, 0.25),
        (-3.95, 0.3),
        (-3.95, 0.7),
        (-4.34, 0.7),
    ]
    eye = [(-3.735 + 0.075 * math.cos(a), 1.04 + 0.048 * math.sin(a)) for a in _turns(20)]
    with t.both_sides():
        t.sheet("side", line, (y0, y1), FRAME, [eye])
        for z in (0.77, 0.33):
            t.box(
                (-3.94, -3.54), (y1 - 0.19, y1 + 0.055), (z - 0.018, z), FRAME.shaded(1.25), 0.004
            )
            t.box((-3.94, -3.54), (y1 - 0.19, y1 - 0.175), (z, z + 0.13), FRAME, 0.003)
            with t.fine():
                for k in range(5):
                    x = -3.9 + 0.08 * k
                    t.box(
                        (x - 0.006, x + 0.006),
                        (y1 - 0.16, y1 + 0.045),
                        (z, z + 0.004),
                        FRAME.shaded(1.9),
                    )
                t.box((-3.94, -3.54), (y1 + 0.047, y1 + 0.055), (z - 0.018, z + 0.012), GEAR, 0.002)
        edge = [(-4.31, 1.2), (-3.57, 1.2), (-3.57, 0.86)]
        heads(t, strung([(u, y1, z) for u, z in edge], 0.07), (0, 1, 0), FRAME.shaded(1.3), 0.011)
        heads(
            t,
            strung([(u, y1, z) for u, z in ((-4.31, 1.13), (-4.31, 0.735), (-3.98, 0.735))], 0.07),
            (0, 1, 0),
            FRAME.shaded(1.3),
            0.011,
        )
        t.box((-4.32, -3.96), (0.62, y0), (0.72, 0.742), FRAME)
        t.box((-3.56, -3.53), (0.62, y0), (0.6, 1.2), FRAME)
        # The pipe that joins the tank with the one under the bunker.
        joint_ = curved(
            [
                (-3.4, 0.86, TANK_Z[0]),
                (-3.4, 0.86, 1.05),
                (-3.42, 0.86, 0.82),
                (-3.52, 0.86, 0.66),
                (-3.7, 0.86, 0.6),
                (-4.1, 0.86, 0.6),
            ],
            5,
        )
        t.pipe(joint_, 0.066, PIPES, 16, 0)
        t.turned(
            (-3.4, 0.86, 1.2), (-3.4, 0.86, -9), [(0, 0.11), (0.05, 0.11), (0.056, 0.08)], PIPES, 24
        )
        t.bolts(around((-3.4, 0.86, 1.15), (0, 0, -1), 0.09, 6), (0, 0, -1), PIPES, 0.013)
    t.box((-4.48, -3.9), (-0.58, 0.58), (0.46, 1.15), FRAME.shaded(0.9), 0.02)


def brakes(t: Train) -> None:
    """Wooden blocks before both driving wheels, hung from the frames and pulled together from the footplate."""
    for x in DRIVERS:
        with t.both_sides():
            shoe = [*arc(x, DRIVER_R, DRIVER_R + 0.012, -44.0, -8.0, 10)]
            back = [*arc(x, DRIVER_R, DRIVER_R + 0.115, -12.0, -40.0, 8)]
            t.sheet("side", [*shoe, *back], (0.69, 0.8), BLOCKS, bevel=0.006)
            holder = [
                *arc(x, DRIVER_R, DRIVER_R + 0.1, -34.0, -18.0, 6),
                *arc(x, DRIVER_R, DRIVER_R + 0.15, -20.0, -32.0, 5),
            ]
            t.sheet("side", holder, (0.715, 0.775), GEAR, bevel=0.005)
            a = math.radians(-26.0)
            spot = Vector(
                (
                    x + (DRIVER_R + 0.12) * math.cos(a),
                    0.745,
                    DRIVER_R + (DRIVER_R + 0.12) * math.sin(a),
                )
            )
            top = Vector((spot.x + 0.02, 0.745, 1.12))
            foot = Vector((spot.x - 0.06, 0.745, 0.26))
            t.bar([top, spot, foot], 0.028, 0.058, FRAME, (0, 1, 0))
            t.tube((spot.x, 0.7, spot.z), (spot.x, 0.8, spot.z), 0.03, GEAR, 12)
            t.tube((top.x, 0.6, top.z), (top.x, 0.79, top.z), 0.032, FRAME, 12)
            nut(t, (top.x, 0.79, top.z), (0, 1, 0), GEAR, 0.022)
            nut(t, (spot.x, 0.8, spot.z), (0, 1, 0), GEAR, 0.022)
        beam = x + (DRIVER_R + 0.12) * math.cos(math.radians(-26.0)) - 0.06
        t.box((beam - 0.03, beam + 0.03), (-0.79, 0.79), (0.23, 0.29), FRAME, 0.006)
    a = DRIVERS[0] + (DRIVER_R + 0.12) * math.cos(math.radians(-26.0)) - 0.06
    with t.both_sides(), t.fine():
        t.bar([(a, 0.36, 0.26), (-3.4, 0.36, 0.26)], 0.036, 0.05, FRAME)
        t.bar([(-3.4, 0.36, 0.26), (-3.4, 0.36, 0.55)], 0.036, 0.06, FRAME, (0, 1, 0))
    t.tube((-3.4, -0.6, 0.57), (-3.4, 0.6, 0.57), 0.045, FRAME, 14)
    t.bar([(-3.4, -0.44, 0.57), (-3.66, -0.44, 0.6)], 0.036, 0.06, FRAME)
    t.tube((-3.68, -0.44, 0.56), (-3.68, -0.44, FLOOR), 0.02, BRIGHT, 10)


def plates(t: Train) -> None:
    """The small brass plates that say who built her."""
    for s, name in ((-1, "right"), (1, "left")):
        x, z, at = sum(BUNKER) / 2, 1.6, s * 1.128
        oval = [(x + 0.128 * math.cos(a), z + 0.082 * math.sin(a)) for a in _turns(32)]
        inner = [(x + 0.119 * math.cos(a), z + 0.073 * math.sin(a)) for a in _turns(32)]
        t.sheet("side", oval, tuple(sorted((at, at + s * 0.006))), BRASS, bevel=0.002)
        with t.fine():
            t.sheet(
                "side", inner, tuple(sorted((at + s * 0.006, at + s * 0.0065))), Paint((60, 50, 34))
            )
            for words, dz, high, long in (
                ("BEYER PEACOCK", 0.034, 0.017, 0.17),
                ("AND CO.", 0.009, 0.015, 0.075),
                ("GORTON FOUNDRY", -0.015, 0.0145, 0.18),
                ("1864", -0.041, 0.017, 0.06),
            ):
                t.lettering(
                    words,
                    name,
                    at + s * 0.0065,
                    (x, z + dz),
                    high,
                    BRASS,
                    "block",
                    long,
                    depth=0.001,
                    curves=2,
                )


def engine() -> Train:
    t = Train()
    frames(t)
    truck(t)
    rods(t, drivers(t))
    cylinders(t)
    motion_plate(t)
    motion(t)
    condensing(t)
    boiler(t)
    smokebox(t)
    chimney(t)
    dome(t)
    safety_valves(t)
    whistle(t)
    clacks(t)
    tanks(t)
    names(t)
    weatherboard(t)
    backhead(t)
    footplate(t)
    bunker(t)
    beams(t)
    front_deck(t)
    guards(t)
    steps(t)
    brakes(t)
    plates(t)
    t.grime(0.3, 1.1, soot=0.18, chimney=CHIMNEY)
    t.drop_hidden(20.0)
    return t


if "eng_met_a" in REST[1:] or len(REST) < 2:
    engine().save("eng_met_a")
