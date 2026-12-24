"""The Prussian T 3 No. 16 of the Almstedt-Segeste railway, built by Hanomag in 1901 to the design of 1882, a six-coupled
tank engine as she is kept, without the air pump, the dynamo, the cables and the yellow boxes of today's rules.

Shapes, sizes and colours are the old game's drawing's (`PrussianT3` in `trains.py`), measured off photographs. Three of
them, laid flat on her sides, her ends and the planes of her gear, gave what the drawing left out: Allan's valve gear outside
the wheels with its two eccentrics on a return crank, the springs over the running plate with a beam between two of them, the
shape of the steam chests, the plates that hold the slide bars, the pipes, the rivets and the letters. Her right side is the
left one over again but for the cranks, which stand a quarter turn on. No photograph looks into her cab, so what is in there
is the usual furniture of Prussian engines round what shows through the windows. x is forward from her middle, y to her left
and z up from the rails.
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
    COAL,
    COPPER,
    REST,
    Outline,
    Paint,
    Point,
    Train,
    arc,
    around,
    circle,
    curved,
    patches,
    rect,
    ribbon,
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
    leaf_spring,
    nut,
    oil_can,
    panel,
    ribbon_of,
    shovel,
    side,
    valve,
)

BLACK = Paint((40, 41, 46), "gloss")
FLAT = Paint((58, 57, 58))
"""Sheets and castings painted black but dulled by heat and oil."""
DEEP = Paint((24, 24, 27))
DULL = Paint((36, 37, 41), "matte")
"""What stands in from afar for black things too thin to shine there."""
SOOT = Paint((18, 17, 17), "matte")
RED = Paint((214, 60, 36), "gloss")
"""Everything below the running plate that isn't bright."""
RUST = Paint((150, 44, 30))
"""The same red where the sun never comes."""
SHUT = Paint((60, 26, 22))
GEAR = Paint((40, 39, 42), "iron")
FORGED = Paint((60, 60, 65), "iron")
TYRE = Paint((44, 43, 45), "iron")
TREAD = Paint((112, 108, 104), "iron")
MOTION = Paint((122, 115, 101))
"""The rods, which are bare steel under a film of oil."""
BRIGHT = Paint((192, 193, 196), "metal")
PIPE = Paint((44, 45, 50), "gloss")
STEEL = Paint((128, 129, 134), "metal")
CREAM = Paint((238, 226, 194))
"""The cones the lamps' glasses sit in."""
SASH = Paint((226, 206, 158))
WHITE = Paint((236, 236, 230))
SHIELD = Paint((214, 162, 104), "gloss")
BRASS = Paint((222, 176, 92), "metal")
OLD_BRASS = Paint((178, 146, 82), "metal")
WHEEL_BLOCK = Paint((126, 120, 112), "iron")
"""Cast iron worn by the wheels."""
DECK = Paint((50, 50, 52), "matte")
ROOF = Paint((66, 67, 72), "matte")
INSIDE = Paint((206, 190, 152))
"""The cream the cab is painted within over a brown dado."""
DADO = Paint((104, 74, 50))
FLOOR = Paint((104, 90, 74), "matte")
LAGGED = Paint((52, 52, 56))
FIRE = Paint((70, 26, 16), "matte")
LENS = Paint((206, 210, 204), "glass")
PANE = Paint((96, 112, 116), "window")
RUBBER = Paint((52, 51, 52), "matte")
JET = Paint((26, 26, 28))
OAK = Paint((142, 104, 66), "matte")
IRON_RED = Paint((168, 46, 34))
"""The taps and handles that must be found at once."""
WORN = Paint((120, 92, 74), "iron")
"""The middles of the buffers, where they rub on others."""

AXLES = (1.772, 0.065, -1.228)
WHEEL_R = 0.544
THROW = 0.275
CRANK = 208.7
"""Where the right side's pins stand from straight ahead; the left ones are a quarter turn on."""
FRAME = 0.62
PLATE = (1.215, 1.24)
"""The running plate from below to its top."""
EDGE = 1.15
VALANCE = 1.07
TANK_EDGE = 1.2
"""How far out the running plate reaches under the tanks and the cab."""
CYLINDER = (0.998, 0.57, 0.238)
"""The cylinders' middle line, out from hers and up from the rails, and how thick they are."""
CYLINDER_ENDS = (2.40, 3.125)
SPINDLE = 1.13
BOILER = (1.86, 0.62)
DRUM = (1.81, 0.672)
SMOKEBOX = (2.385, 3.015)
TANK = (-3.701, -0.685)
TANK_Y = 1.195
WAIST = 2.24
CAB = (-3.701, -1.744)
CAB_Y = 1.155
EAVE, CROWN = 3.325, 3.437
BACKHEAD = -1.98
"""Where her firebox ends, inside the cab."""
CHIMNEY = 2.692
DOME = 1.765
SANDBOX = 0.756
BEAMS = (-3.595, 3.601)
"""The faces of her buffer beams."""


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


def met(a: Point, ra: float, b: Point, rb: float, right: bool) -> Vector:
    """Where two bars of given lengths from two pins (x, z) meet, on the right or the left of the way from a to b."""
    p, q = Vector(a), Vector(b)
    way = q - p
    d = way.length
    along = (ra * ra - rb * rb + d * d) / (2 * d)
    high = math.sqrt(max(0.0, ra * ra - along * along))
    way /= d
    return p + way * along + Vector((way.y, -way.x)) * (high if right else -high)


# What she runs on


def crank(s: int) -> float:
    """Where the crank pins stand on side s, 1 the left and -1 the right, in degrees from straight ahead."""
    return CRANK + (90.0 if s > 0 else 0.0)


def pin(x: float, s: int) -> tuple[float, float]:
    turn = math.radians(crank(s))
    return (x + THROW * math.cos(turn), WHEEL_R + THROW * math.sin(turn))


def far_pipe(t: Train, points: Sequence[Point], r: float, sides: int = 10) -> None:
    """A black pipe that stands clear of her: glossy and round up close, and from afar dull, so that no light breaks it
    into dots."""
    with t.fine():
        t.pipe(points, r, PIPE, sides, 0)
    t.pipe(points, r - 0.0009, DULL, 5, 0)


def chequer(
    t: Train, x: tuple[float, float], y: tuple[float, float], z: float, step: float, paint: Paint
) -> None:
    """The short raised bars of a chequered plate, leaning to and fro in rows."""
    nx, ny = round((x[1] - x[0]) / step), round((y[1] - y[0]) / step)
    for i in range(nx + 1):
        for j in range(ny + 1):
            at = Vector((x[0] + (x[1] - x[0]) * i / nx, y[0] + (y[1] - y[0]) * j / ny, z + 0.0012))
            lean = Vector((0.0095, 0.0095 if (i + j) % 2 else -0.0095, 0))
            wide = Vector((-lean.y, lean.x, 0)) * 0.24
            t.face(
                [at - lean - wide, at + lean - wide, at + lean + wide, at - lean + wide],
                paint,
                (0, 0, 1),
            )


def wheels(t: Train) -> None:
    """Her six wheels, all coupled: twelve slender spokes, a crescent of a weight across from each crank, the biggest on
    the middle pair, which the pistons drive, and black tyres with a red rim inside."""

    for k, x in enumerate(AXLES):
        half = (39.0, 75.0, 45.0)[k]

        def dress(half: float = half, driven: bool = k == 1) -> None:
            reach = WHEEL_R - 0.065 - 0.045
            outer = arc(0, 0, reach, 180 - half, 180 + half, 22)
            inner = []
            deep = 0.17 if driven else 0.085
            for i in range(23):
                share = 2 * i / 22 - 1
                a = math.radians(180 + half * (1 - 2 * i / 22))
                near = reach - deep * (1 - share**2)
                inner.append((near * math.cos(a), near * math.sin(a)))
            t.sheet("side", outer + inner[1:-1], (0.05, 0.112), RED)
            cap = [(0.1545, 0.112), (0.158, 0.11), (0.158, 0.078), (0.168, 0.076), (0.168, 0.0)]
            if driven:
                cap = [(0.1545, 0.112), (0.158, 0.11), (0.158, 0.0)]
            t.turned((0, 0, 0), (0, 1, 0), cap, RED, 22, caps=False)
            with t.fine():
                t.turned(
                    (0, 0, 0), (0, 1, 0), [(0.1684, 0.017), (0.1686, 0.0)], SOOT, 10, caps=False
                )
                line = [(0.1158, WHEEL_R - 0.061), (0.1158, WHEEL_R - 0.069)]
                t.turned((0, 0, 0), (0, 1, 0), line, Paint((116, 34, 24)), 48, caps=False)
                step = [(0.117, reach + 0.046), (0.117, reach + 0.008), (0.112, reach + 0.002)]
                t.turned((0, 0, 0), (0, 1, 0), step, RED.shaded(1.04), 48, caps=False)

        t.wheels(
            x,
            WHEEL_R,
            RED,
            12,
            TREAD,
            TYRE,
            (0.05, 0.036),
            0.146,
            crank=THROW,
            angle=CRANK,
            pin=0.2 if k == 1 else 0.06,
            sides=48,
            skew=15.0,
            dress=dress,
            flare=0.04,
        )


# What carries her


def frames(t: Train) -> None:
    """Her two inside frames with their openings, the plates that tie them together, the ash pan between them and the plates
    across that the running plate and the slide bars rest on."""
    inner, outer = FRAME - 0.002, FRAME + 0.028
    top = PLATE[0]
    line: Outline = [(-3.58, top), (-3.58, 0.87), (-2.6, 0.85), (-2.52, 0.8), (-2.52, 0.4)]
    for x in AXLES[::-1]:
        line += [(x - 0.16, 0.39), (x - 0.15, 0.78), (x + 0.15, 0.78), (x + 0.16, 0.39)]
    line += [(2.98, 0.39), (3.06, 0.3), (3.15, 0.3), (3.15, 0.858), (3.58, 0.862), (3.58, top)]
    window = rect(-2.272, -1.79, 0.56, 0.866, 0.055, 4)
    eyes = [circle(-2.29, 1.087, 0.05, 14), circle(-0.8, 1.042, 0.062, 14)]
    with t.both_sides():
        t.sheet("side", line, (inner, outer), RED, [window, *eyes])
        t.sheet("side", swollen(window, 0.02), (inner - 0.03, inner - 0.004), RUST, [window])
        for x in AXLES:
            t.box((x - 0.15, x + 0.15), (inner - 0.06, outer - 0.004), (0.4, 0.72), GEAR, 0.008)
            t.box((x - 0.22, x + 0.22), (inner - 0.01, outer + 0.012), (0.375, 0.425), RED, 0.006)
            for way in (-1, 1):
                cheek = [(x + way * 0.15, 0.4), (x + way * 0.21, 0.4), (x + way * 0.21, 0.86)]
                t.sheet("side", [*cheek, (x + way * 0.15, 0.86)], (outer, outer + 0.012), RED)
        with t.fine():
            rows = [(x, z) for z in (1.09, 0.992, 0.893) for x in (0.863, 0.937, 1.012)]
            rows += [(1.126, z) for z in (1.05, 0.9, 0.755, 0.607, 0.46)]
            rows += [(0.514, 1.08), (0.565, 1.015), (0.56, 1.13), (0.51, 0.99)]
            rows += [(p.x, 0.455) for p in spaced((-2.44, 0), (-1.86, 0), 0.115)]
            rows += [(-2.48, z) for z in (0.52, 0.64, 0.76, 0.88, 1.0, 1.1)]
            rows += [(p.x, 1.165) for p in spaced((-2.42, 0), (-0.9, 0), 0.12)]
            rows += [(p.x, 1.165) for p in spaced((1.3, 0), (3.4, 0), 0.12)]
            heads(t, [(x, outer, z) for x, z in rows], (0, 1, 0), RED, 0.014)
            seams = [
                ((1.085, 0.42), (1.085, 1.2)),
                ((0.61, 0.9), (0.61, 1.2)),
                ((0.495, 0.93), (0.495, 1.2)),
            ]
            seams += [((-2.44, 0.88), (-2.44, 1.2)), ((0.495, 0.93), (0.61, 0.93))]
            for (a, b), (c, d) in seams:
                t.lining("left", outer, [(a, b), (c, d)], 0.006, RUST.shaded(0.8), False, 0.0012)

    for x, low, high in ((1.45, 0.62, 1.2), (0.62, 0.62, 1.2), (-0.62, 0.72, 1.2)):
        t.box((x - 0.012, x + 0.012), (-inner, inner), (low, high), RUST)
    tie = [(-0.62, 0.84), (-0.62, 0.42), (0.62, 0.42), (0.62, 0.84)]
    holes = [rect(s * 0.3 - 0.2, s * 0.3 + 0.2, 0.47, 0.76, 0.07, 3) for s in (-1, 1)]
    t.sheet("front", tie, (-2.6, -2.58), RED, holes)
    t.box((-2.6, -2.5), (-inner, inner), (0.84, 0.86), RED)
    t.box((-3.58, -2.5), (-inner, inner), (1.17, 1.2), RUST)

    pan = [(-2.0, 0.5), (-1.4, 0.5), (-1.34, 0.98), (-2.0, 0.98)]
    t.sheet("side", pan, (-0.55, 0.55), GEAR)
    t.sheet(
        "side", [(-1.1, 0.98), (-1.05, 0.62), (-0.68, 0.55), (-0.68, 0.98)], (-0.55, 0.55), GEAR
    )
    t.box((-2.02, -0.66), (-0.57, 0.57), (0.97, 1.21), GEAR)
    with t.fine():
        for y in (-0.36, 0.0, 0.36):
            t.box((-2.012, -1.998), (y - 0.13, y + 0.13), (0.56, 0.86), FORGED, 0.004)
            t.tube((-2.016, y - 0.13, 0.87), (-2.016, y + 0.13, 0.87), 0.011, FORGED, 8)


def motion_plates(t: Train) -> None:
    """The plates that stand out from the frames: the one between the first two wheels, whose jaws hold the slide bars'
    ends with the connecting rod passing between them, and a plain one before the tanks."""
    jaw = [(0.65, 0.905), (0.945, 1.128), (0.985, 1.12), (0.982, 0.79), (0.905, 0.79)]
    jaw += [(0.905, 0.87), (0.875, 0.905), (0.8, 0.905), (0.768, 0.87), (0.768, 0.45)]
    jaw += [(0.785, 0.35), (0.83, 0.27), (0.9, 0.265), (0.935, 0.3), (0.94, 0.362), (1.062, 0.362)]
    jaw += [(1.062, 0.32), (1.02, 0.25), (0.88, 0.186), (0.8, 0.2), (0.71, 0.28), (0.65, 0.4)]
    with t.both_sides():
        t.sheet("front", jaw, (1.15, 1.164), RED)
        t.bar([(1.19, 0.655, 0.9), (1.19, 0.95, 1.13)], 0.075, 0.012, RED, (0, -0.6, 0.8))
        t.box((1.152, 1.206), (0.975, 0.99), (0.8, 1.125), RED, 0.003)
        t.sheet(
            "front", [(0.93, 1.1), (1.05, 1.19), (1.05, 1.214), (0.72, 1.214)], (1.15, 1.164), RED
        )
        t.box((1.1, 1.15), (FRAME + 0.028, FRAME + 0.04), (0.41, 1.2), RED, 0.003)
        t.box((1.152, 1.262), (0.915, 1.05), (0.772, 0.8), RED, 0.004)
        t.box((1.152, 1.262), (0.94, 1.062), (0.335, 0.363), RED, 0.004)
        web = [(1.164, 0.336), (1.25, 0.336), (1.164, 0.25)]
        t.sheet("side", web, (0.99, 1.004), RED)
        with t.fine():
            spots = [(1.164, *p) for p in ((0.94, 1.075), (0.72, 0.89), (0.71, 0.62), (0.71, 0.5))]
            heads(t, [*spots, (1.164, 0.72, 0.76)], (1, 0, 0), RED, 0.015)
            for y in (0.955, 1.02):
                nut(t, (1.215, y, 0.8), (0, 0, 1), FORGED, 0.019)
                nut(t, (1.215, y, 0.335), (0, 0, -1), FORGED, 0.018)

        stay = [(0.65, 0.98), (1.15, 1.186), (1.15, 1.214), (0.65, 1.214)]
        t.sheet("front", stay, (-0.7, -0.688), RED)
        t.bar([(-0.665, 0.652, 0.975), (-0.665, 1.15, 1.182)], 0.06, 0.011, RED, (0, -0.4, 0.9))
        t.sheet("front", [(0.65, 0.95), (0.94, 1.19), (0.65, 1.19)], (2.33, 2.342), RED)


def brakes(t: Train) -> None:
    """The brake: a cast block before each middle and rear wheel on a bowed red hanger, the shafts that join them across,
    the rods to the shaft under the cab, and the hand brake's weighted lever behind."""
    with t.both_sides():
        for x in AXLES[1:]:
            u = x + WHEEL_R
            bow = [
                (0.012, 1.12),
                (0.03, 0.95),
                (0.075, 0.74),
                (0.105, 0.55),
                (0.11, 0.36),
                (0.1, 0.18),
            ]
            spine = [(u + a, z) for a, z in smooth(bow, 3)]
            wide = [
                0.07 + 0.045 * math.sin(math.pi * k / (len(spine) - 1)) for k in range(len(spine))
            ]
            t.sheet("side", ribbon(spine, wide), (0.752, 0.776), RED, bevel=0.004)
            top = (u + 0.012, 1.12)
            t.turned(
                (top[0], 0.64, top[1]), (top[0], 9, top[1]), [(0.0, 0.035), (0.15, 0.03)], RED, 14
            )
            inside = arc(x, WHEEL_R, WHEEL_R + 0.004, -19, 21, 8)
            back = arc(x, WHEEL_R, WHEEL_R + 0.06, 21, 4, 4) + [(u + 0.045, WHEEL_R)]
            back += arc(x, WHEEL_R, WHEEL_R + 0.06, -3, -19, 4)
            t.sheet("side", inside + back, (0.7, 0.81), WHEEL_BLOCK, bevel=0.004)
            knob = (u + 0.108, 0.55)
            boss = [(0.0, 0.043), (0.03, 0.043), (0.036, 0.036), (0.036, 0.0)]
            t.turned((knob[0], 0.77, knob[1]), (knob[0], 9, knob[1]), boss, RED, 16, caps=False)
            foot = (u + 0.1, 0.19)
            t.turned(
                (foot[0], 0.77, foot[1]),
                (foot[0], 9, foot[1]),
                [(0, 0.034), (0.03, 0.034)],
                WORN.shaded(1.2),
                14,
            )
            with t.fine():
                nut(t, (foot[0], 0.8, foot[1]), (0, 1, 0), FORGED, 0.021)
                t.tube((foot[0] + 0.0, 0.6, foot[1]), (foot[0], 0.76, foot[1]), 0.026, GEAR, 10)
    for x in AXLES[1:]:
        t.tube((x + WHEEL_R + 0.1, -0.76, 0.19), (x + WHEEL_R + 0.1, 0.76, 0.19), 0.026, GEAR, 10)
    ends = (AXLES[1] + WHEEL_R + 0.1, -2.545)
    for y in (-0.42, 0.42):
        t.tube((ends[0], y, 0.2), (ends[1] + 0.03, y, 0.27), 0.017, GEAR, 8)
        with t.fine():
            for a in (-1.98, 0.36):
                line = [(0.0, 0.019), (0.02, 0.03), (0.2, 0.03), (0.22, 0.019)]
                z = 0.2 + 0.07 * (ends[0] - a) / (ends[0] - ends[1])
                t.turned((a, y, z), (a + 9, y, z - 0.18), line, FORGED, 8)
    x = -2.545
    t.tube((x, -0.68, 0.47), (x, 0.68, 0.47), 0.034, GEAR, 14)
    with t.both_sides():
        lever = [(x - 0.03, 0.5), (x + 0.045, 0.5), (x + 0.03, 0.24), (x - 0.015, 0.24)]
        t.sheet("side", rounded(lever, 0.02, 2), (0.4, 0.44), GEAR)
        t.turned(
            (x, 0.6, 0.47), (x, 9, 0.47), [(0.0, 0.065), (0.09, 0.065), (0.095, 0.05)], GEAR, 16
        )
    arm = [(x - 0.04, 0.44), (x - 0.75, 0.42), (x - 0.75, 0.47), (x - 0.04, 0.52)]
    t.sheet("side", arm, (0.03, 0.07), GEAR)
    t.sheet(
        "side",
        rounded([(-3.48, 0.3), (-3.28, 0.3), (-3.28, 0.55), (-3.48, 0.55)], 0.05, 3),
        (0.02, 0.17),
        GEAR,
        bevel=0.012,
    )
    with t.fine():
        for y in (0.075, 0.115):
            t.bar([(-3.24, y, 0.45), (-3.24, y, 0.7)], 0.012, 0.04, GEAR, (1, 0, 0))
        t.tube((-3.24, 0.095, 0.68), (-3.24, 0.095, 1.28), 0.019, FORGED, 10)


def below_the_cab(t: Train) -> None:
    """What hangs under her cab: a tool box and a drum of air a side, steps of chequered steel turned up at both ends, the
    pipes with their unions, and the irons that sweep the rails at both her ends."""
    with t.both_sides():
        x0, x1, z0, z1 = -3.567, -2.556, 0.84, 1.158
        y = 1.2
        t.box((x0, x1), (0.72, y), (z0, z1), RED, 0.003)
        lid = rect(-3.475, -2.605, 0.885, z1 - 0.004)
        with t.fine():
            t.box((x0 - 0.004, x1 + 0.012), (0.74, y + 0.008), (z0 - 0.006, z0 + 0.03), RED, 0.003)
            t.sheet("side", lid, (y, y + 0.005), RED)
            t.lining("left", y, swollen(lid, 0.004), 0.008, SHUT, True, 0.0008)
            for x in (-3.45, -2.79):
                t.box((x - 0.05, x + 0.05), (y + 0.004, y + 0.012), (0.862, 0.888), RED, 0.002)
                t.tube((x - 0.045, y + 0.012, 0.885), (x + 0.045, y + 0.012, 0.885), 0.0085, RED, 8)
            for x in (-3.33, -2.7):
                t.turned((x, y + 0.004, 1.12), (x, 9, 1.12), [(0, 0.02), (0.014, 0.018)], RED, 10)
                t.bar(
                    [(x, y + 0.02, 1.13), (x + 0.012, y + 0.02, 1.06)], 0.012, 0.02, RED, (1, 0, 0)
                )
            spots = [(p.x, y, z0 + 0.012) for p in spaced((x0 + 0.03, 0), (x1 - 0.02, 0), 0.1)]
            heads(t, [(a, b + 0.008, c) for a, b, c in spots], (0, 1, 0), RED, 0.01)
        rib = [
            (x1, 1.155),
            (x1, 0.865),
            (-2.42, 0.865),
            (-2.42, 0.92),
            (-2.5, 0.96),
            (-2.55, 1.155),
        ]
        t.sheet("side", rib, (0.99, 1.004), RED)
        t.box((x1, x1 + 0.055), (0.65, 1.1), (0.862, 0.874), RED, 0.002)
        with t.fine():
            spots = [(-2.535, z) for z in (0.9, 0.99, 1.08)] + [(-2.45, 0.895)]
            heads(t, [(a, 1.004, b) for a, b in spots], (0, 1, 0), RED, 0.013)

        x0, x1, y, z, r = -3.52, -2.6, 0.82, 0.64, 0.187
        body = [
            (0.0, 0.0),
            (0.004, 0.07),
            (0.022, 0.125),
            (0.05, 0.165),
            (0.085, r),
            (x1 - x0 - 0.085, r),
        ]
        body += [
            (x1 - x0 - 0.05, 0.165),
            (x1 - x0 - 0.022, 0.125),
            (x1 - x0 - 0.004, 0.07),
            (x1 - x0, 0.0),
        ]
        t.turned((x0, y, z), (9, y, z), body, RED, 30, caps=False)
        with t.fine():
            t.bolts([(x0 - 0.002, y, z)], (-1, 0, 0), RED, 0.022)
            for x in (-3.4, -2.72):
                t.turned(
                    (x, y, z),
                    (9, y, z),
                    [(0.0, r), (0.0, r + 0.003), (0.012, r + 0.003), (0.012, r)],
                    RED,
                    30,
                    caps=False,
                )
        for x in (-3.27, -2.9):
            hoop = [(-0.02, r), (-0.02, r + 0.007), (0.02, r + 0.007), (0.02, r)]
            t.turned((x, y, z), (9, y, z), hoop, DEEP, 30, caps=False)
            t.box((x - 0.02, x + 0.02), (y - 0.21, y - 0.19), (z, 0.87), DEEP)
        elbow = [
            (x1 - 0.02, y + 0.06, 0.68),
            (x1 + 0.13, y + 0.06, 0.68),
            (x1 + 0.15, y + 0.06, 1.2),
        ]
        t.pipe(elbow, 0.024, RED, 12, 0.07)
        low = [(x1 - 0.01, y - 0.06, 0.6), (x1 + 0.1, y - 0.06, 0.6), (x1 + 0.12, y - 0.06, 0.76)]
        t.pipe([*low, (x1 + 0.02, y - 0.08, 0.85), (x1 + 0.02, 0.6, 0.86)], 0.022, RED, 12, 0.06)
        with t.fine():
            for a, b, big in (
                ((x1 + 0.03, y + 0.06, 0.68), (x1 + 0.075, y + 0.06, 0.68), 0.036),
                ((x1 + 0.149, y + 0.06, 0.76), (x1 + 0.149, y + 0.06, 0.8), 0.036),
                ((x1 + 0.149, y + 0.06, 1.02), (x1 + 0.149, y + 0.06, 1.06), 0.036),
                ((x1 + 0.02, y - 0.06, 0.6), (x1 + 0.06, y - 0.06, 0.6), 0.033),
            ):
                t.nut(a, b, big, RED)
            t.tube((-2.31, 0.66, 1.18), (-2.31, 0.66, 1.0), 0.014, OLD_BRASS, 8)
            cock(t, (-2.31, 0.66, 1.0), (0, 1, 0), 0.9, OLD_BRASS)
            cock(t, (-0.71, 0.67, 1.1), (0, 1, 0), 0.9, OLD_BRASS)

        for z, x0, x1, out in (
            (0.768, -3.14, -2.67, (1.03, 1.235)),
            (0.375, -3.15, -2.655, (1.03, 1.25)),
        ):
            tread = [
                (x0, z + 0.05),
                (x0 + 0.03, z + 0.02),
                (x0 + 0.08, z),
                (x1 - 0.08, z),
                (x1 - 0.03, z + 0.02),
                (x1, z + 0.05),
            ]
            tread = smooth(tread, 3)
            t.sheet("side", ribbon_of(tread, 0.009), out, GEAR)
            with t.fine():
                rows = ((x0 + 0.1, x1 - 0.1), (out[0] + 0.03, out[1] - 0.03))
                chequer(t, *rows, z + 0.005, 0.047, FORGED.shaded(1.35))
        for x in (-3.03, -2.772):
            t.box((x - 0.03, x + 0.03), (1.045, 1.06), (0.375, 0.87), DEEP, 0.003)
            for z in (0.372, 0.764):
                t.box((x - 0.022, x + 0.022), (1.045, 1.2), (z - 0.014, z - 0.004), DEEP)

        sweep = [
            (-2.5, 0.42),
            (-2.36, 0.42),
            (-2.36, 0.36),
            (-2.38, 0.14),
            (-2.47, 0.14),
            (-2.49, 0.34),
        ]
        t.sheet("side", sweep, (0.755, 0.775), RED, bevel=0.003)
        t.box((-2.52, -2.35), (FRAME + 0.028, 0.77), (0.395, 0.415), RED, 0.003)
        t.box((-2.52, -2.35), (FRAME + 0.028, FRAME + 0.044), (0.4, 0.57), RED, 0.003)
        with t.fine():
            for x, z in ((-2.49, 0.45), (-2.49, 0.53), (-2.38, 0.45), (-2.38, 0.53)):
                nut(t, (x, FRAME + 0.044, z), (0, 1, 0), RED.shaded(0.8), 0.014)


# The running plate and her two ends


def running_plate(t: Train) -> None:
    """The running plate, narrow beside the boiler and as wide as the tanks behind it, notched where the valve gear's links
    hang down past its edge, with the angle irons under it, the bolts along its edge and the pipe that runs below."""
    low, top = PLATE
    front, step, back = 3.632, -0.64, -3.62
    notch = [(1.31, EDGE), (1.31, 1.05), (0.945, 1.05), (0.945, EDGE)]
    edge = [(front, EDGE), *notch, (step + 0.03, EDGE), (step, TANK_EDGE), (back, TANK_EDGE)]
    t.sheet("top", [*edge, *((x, -y) for x, y in edge[::-1])], (low, top), DECK, edge=BLACK)
    with t.both_sides():
        for x0, x1 in ((1.32, 3.42), (-0.62, 0.86)):
            t.box((x0, x1), (VALANCE - 0.012, VALANCE), (1.187, low), RED, 0.002)
        for x0, x1 in ((0.86, 1.0), (1.29, 1.42)):
            t.box((x0, x1), (VALANCE - 0.02, VALANCE + 0.004), (1.187, low + 0.008), RED, 0.003)
        t.box((0.98, 1.3), (1.0, 1.012), (1.17, low), RUST)
        t.box((back + 0.03, step), (TANK_EDGE - 0.052, TANK_EDGE - 0.04), (1.15, low), RED, 0.002)
        t.box((back + 0.03, step), (TANK_EDGE - 0.1, TANK_EDGE - 0.04), (1.15, 1.16), RED, 0.002)
        with t.fine():
            for p in spaced((3.55, 0), (1.42, 0), 0.105) + spaced((0.84, 0), (-0.58, 0), 0.105):
                heads(t, [(p.x, EDGE - 0.035, top)], (0, 0, 1), DECK.shaded(1.25), 0.011)
            spots = [(p.x, TANK_EDGE - 0.04, 1.185) for p in spaced((-0.75, 0), (-2.5, 0), 0.13)]
            heads(t, spots, (0, 1, 0), RED, 0.011)
            spots = [(p.x, VALANCE, 1.2) for p in spaced((3.35, 0), (1.5, 0), 0.21)]
            heads(t, spots, (0, 1, 0), RED, 0.009)
            chequer(t, (3.1, 3.6), (0.03, 1.08), top, 0.05, DECK.shaded(1.22))

        y, z, r = 1.05, 1.157, 0.0165
        line = [
            (3.19, y, 0.9),
            (3.3, y, 1.03),
            (3.31, y, z),
            (2.6, y, z),
            (1.26, y, z),
            (1.13, y, z - 0.004),
        ]
        line += [(0.7, y, z), (-0.56, y, z), (-0.62, y - 0.02, z), (-0.64, 0.7, z)]
        t.pipe(line, r, RED, 9, 0.07)
        with t.fine():
            for x in (3.13, 1.24, 1.015, 0.87, 1.12):
                t.turned(
                    (x - 0.013, y, z),
                    (9, y, z),
                    [(0, r), (0, 0.024), (0.026, 0.024), (0.026, r)],
                    RED,
                    9,
                )
            for x in (2.55, 1.615, 0.682, -0.454, 3.0):
                for u in (-0.012, 0.012):
                    ring = [
                        (-0.006, r + 0.001),
                        (-0.006, 0.0225),
                        (0.006, 0.0225),
                        (0.006, r + 0.001),
                    ]
                    t.turned((x + u, y, z), (9, y, z), ring, RED, 9)
                    t.box(
                        (x + u - 0.005, x + u + 0.005),
                        (y - 0.003, y + 0.012),
                        (z + 0.018, 1.195),
                        RED,
                    )


def _head(
    t: Train, x: float, y: float, z: float, way: int, r: float, stock: float, reach: float
) -> None:
    """A buffer on a beam's face at x: a long red stock out of a flange with six bolts, a black plunger and a head rimmed
    white, rubbed brown in the middle."""
    plate = rect(y - 0.18, y + 0.18, z - 0.12, z + 0.12, 0.035, 3)
    t.sheet("front", plate, (x, x + way * 0.02), RED, bevel=0.004)
    foot, ahead = (x + way * 0.02, y, z), (x + way * 9, y, z)
    tube = [
        (0.0, 0.128),
        (0.005, 0.118),
        (0.012, 0.112),
        (stock - 0.004, 0.107),
        (stock, 0.104),
        (stock, 0.098),
        (stock - 0.03, 0.098),
    ]
    t.turned(foot, ahead, tube, RED, 26, caps=False)
    t.turned(foot, ahead, [(stock - 0.03, 0.0965), (reach - 0.075, 0.0965)], BLACK, 26, caps=False)
    back = [(reach - 0.085, 0.09), (reach - 0.06, 0.15), (reach - 0.047, r)]
    t.turned(foot, ahead, back, BLACK, 36, caps=False)
    dome = 0.018

    def face(share: float) -> tuple[float, float]:
        return (reach - 0.03 + dome * (1 - share**2), r * share)

    t.turned(
        foot, ahead, [(reach - 0.047, r), face(1.0), face(0.88), face(0.75)], WHITE, 36, caps=False
    )
    t.turned(foot, ahead, [face(0.75), face(0.58)], BLACK.as_("paint"), 36, caps=False)
    head = Vector(foot) + Vector((way * reach, 0, 0))
    smudge = patches(0.09, 0.5, 5 * x + 3 * y)

    def bare(p: Vector) -> float:
        far = (Vector((p.y, p.z)) - Vector((head.y, head.z))).length / r
        return min(1.0, max(0.0, 2.6 * (0.6 - far) + 1.6 * (smudge(p) - 1.0) + 0.35))

    with t.worn(WORN, bare):
        t.turned(
            foot,
            ahead,
            [face(s) for s in (0.58, 0.4, 0.2, 0.0)],
            BLACK.as_("paint"),
            36,
            caps=False,
        )
    with t.fine():
        for a in (-0.148, 0.148):
            for b in (-0.08, 0.0, 0.08):
                nut(t, (x + way * 0.02, y + a, z + b), (way, 0, 0), RED.shaded(0.95), 0.017)


def _link(a: Vector, b: Vector, r: float, waist: float) -> Outline:
    """A link of the coupling from the pin a to the pin b (x, z): an eye round each and drawn in between them."""
    way = (b - a).normalized()
    across = Vector((-way.y, way.x))

    def end(at: Vector, out: Vector) -> Outline:
        turns_ = [math.radians(k) for k in range(-90, 91, 30)]
        return [
            tuple(at + (out * math.cos(k) + Vector((-out.y, out.x)) * math.sin(k)) * r)
            for k in turns_
        ]

    inner = [tuple(a.lerp(b, share) - across * waist) for share in (0.3, 0.7)]
    outer = [tuple(a.lerp(b, share) + across * waist) for share in (0.7, 0.3)]
    return [*end(a, -way), *inner, *end(b, way), *outer]


def _coupling(t: Train, x: float, z: float, way: int, plate: Paint) -> None:
    """The drawhook on its plate with her screw coupling hung up on it: two links from a pin behind the mouth, the screw from
    their foot outwards with its weighted lever hanging down, and the bow from its nut back over the hook."""

    def at(out: float, up: float, y: float = 0.0) -> Vector:
        return Vector((x + way * out, y, z + up))

    square = rect(-0.115, 0.115, z - 0.128, z + 0.128, 0.02, 2)
    t.sheet("front", square, (x, x + way * 0.024), plate, bevel=0.004)
    with t.fine():
        for y in (-0.082, 0.082):
            for b in (-0.095, 0.095):
                nut(
                    t,
                    at(0.024, b, y),
                    (way, 0, 0),
                    plate.shaded(1.5) if plate is not RED else RED,
                    0.017,
                )
    t.turned(
        at(0, 0), at(9, 0), [(0.02, 0.062), (0.03, 0.05), (0.06, 0.046), (0.1, 0.044)], GEAR, 18
    )
    hook = [
        (0.07, 0.044),
        (0.07, -0.044),
        (0.13, -0.06),
        (0.18, -0.092),
        (0.235, -0.104),
        (0.29, -0.084),
        (0.324, -0.04),
    ]
    hook += [
        (0.333, 0.01),
        (0.324, 0.056),
        (0.298, 0.09),
        (0.258, 0.112),
        (0.264, 0.07),
        (0.27, 0.03),
        (0.26, 0.0),
    ]
    hook += [
        (0.235, -0.015),
        (0.208, -0.008),
        (0.192, 0.02),
        (0.176, 0.05),
        (0.15, 0.062),
        (0.11, 0.058),
    ]
    t.sheet("side", [(x + way * u, z + v) for u, v in hook], (-0.031, 0.031), GEAR, bevel=0.01)

    pin_, foot, nose = at(0.135, 0.005), at(0.076, -0.38), at(0.297, -0.27)
    t.tube(pin_ - Vector((0, 0.094, 0)), pin_ + Vector((0, 0.094, 0)), 0.02, GEAR, 12)
    t.tube(foot - Vector((0, 0.105, 0)), foot + Vector((0, 0.105, 0)), 0.026, GEAR, 12)
    outline = _link(Vector((pin_.x, pin_.z)), Vector((foot.x, foot.z)), 0.038, 0.0165)
    for y in (-1, 1):
        t.sheet("side", outline, tuple(sorted((y * 0.064, y * 0.086))), GEAR, bevel=0.004)
        with t.fine():
            nut(t, (pin_.x, y * 0.09, pin_.z), (0, y, 0), FORGED, 0.0215)
            nut(t, (foot.x, y * 0.1, foot.z), (0, y, 0), FORGED, 0.021)
    t.box(
        (foot.x - 0.034, foot.x + 0.034),
        (-0.04, 0.04),
        (foot.z - 0.034, foot.z + 0.034),
        GEAR,
        0.009,
    )
    t.tube(nose - Vector((0, 0.088, 0)), nose + Vector((0, 0.088, 0)), 0.026, GEAR, 12)
    t.box(
        (nose.x - 0.034, nose.x + 0.034),
        (-0.038, 0.038),
        (nose.z - 0.034, nose.z + 0.034),
        GEAR,
        0.009,
    )
    long = (nose - foot).length
    t.tube(foot, nose + (nose - foot) * 0.22, 0.0185, GEAR, 10)
    with t.fine():
        thread = []
        for k in range(16):
            u = 0.03 + (long - 0.06) * k / 16
            thread += [(u, 0.019), (u + (long - 0.06) / 32, 0.0235)]
        t.turned(foot, nose, thread, BRIGHT.shaded(0.72), 9)
    middle = foot.lerp(nose, 0.5)
    t.turned(
        middle - (nose - foot).normalized() * 0.03, nose, [(0, 0.034), (0.06, 0.034)], GEAR, 12
    )
    tip = middle + Vector((way * 0.02, 0.01, -0.3))
    t.tube(middle, tip, 0.0135, GEAR, 8)
    t.turned(
        tip + Vector((0, 0, 0.02)),
        tip + Vector((way * 0.2, 0, -1)),
        [(0, 0.018), (0.02, 0.03), (0.1, 0.036), (0.13, 0.026), (0.135, 0.0)],
        GEAR,
        12,
    )
    rest = at(0.236, 0.003)
    bow = [
        nose.lerp(rest, u) + Vector((way * 0.02 * math.sin(math.pi * u), s * w, 0))
        for s, u, w in (
            (-1, 0.0, 0.07),
            (-1, 0.45, 0.07),
            (-1, 0.86, 0.056),
            (-1, 1.0, 0.022),
            (1, 1.0, 0.022),
            (1, 0.86, 0.056),
            (1, 0.45, 0.07),
            (1, 0.0, 0.07),
        )
    ]
    t.pipe(curved(bow, 3), 0.0165, FORGED, 9, 0)
    for y in (-0.07, 0.07):
        t.turned(
            nose + Vector((0, y - 0.0125, 0)),
            nose + Vector((0, 9, 0)),
            [(0, 0.035), (0.004, 0.038), (0.021, 0.038), (0.025, 0.035)],
            FORGED,
            14,
        )


def _brake_hose(t: Train, x: float, y: float, z: float, way: int, line: Sequence[Point]) -> None:
    """A red tap under a beam and the rubber hose from it, its head of iron at the end."""
    t.tube((x - way * 0.09, y, z), (x + way * 0.03, y, z), 0.03, RED, 14)
    t.turned(
        (x, y, z + 0.055),
        (x, y, -9),
        [(0, 0.024), (0.02, 0.036), (0.09, 0.036), (0.11, 0.028), (0.15, 0.028)],
        RED,
        14,
    )
    with t.fine():
        t.bar([(x, y, z + 0.06), (x + way * 0.02, y + 0.09, z + 0.075)], 0.02, 0.012, RED)
        t.nut((x + way * 0.03, y, z), (x + way * 0.045, y, z), 0.022, RED)
    spots = [Vector((x, y, z - 0.09)), *[Vector(p) for p in line]]
    path = curved(spots, 5)
    t.pipe(path, 0.0245, RUBBER, 10, 0)
    end, way_ = path[-1], (path[-1] - path[-2]).normalized()
    t.turned(
        end - way_ * 0.02,
        end + way_,
        [(0, 0.03), (0.03, 0.03), (0.032, 0.038), (0.075, 0.038), (0.08, 0.028)],
        GEAR,
        14,
    )
    with t.fine():
        for at in (path[1], path[-2]):
            t.turned(
                at - way_ * 0.0,
                at + (path[2] - path[1] if at == path[1] else way_),
                [(0, 0.026), (0, 0.03), (0.022, 0.03), (0.022, 0.026)],
                FORGED,
                12,
                caps=False,
            )
        lug = end + way_ * 0.05
        t.box(
            (lug.x - 0.012, lug.x + 0.012),
            (lug.y - 0.05, lug.y + 0.05),
            (lug.z - 0.014, lug.z + 0.014),
            GEAR,
            0.004,
        )


def front_end(t: Train) -> None:
    """The front: a red beam boxed at both ends, the big plate that ties the frames together before the cylinders, buffers,
    coupling and hose, the bars a shunter holds on to and the irons that sweep the rails."""
    face, low, top = BEAMS[1], 0.866, PLATE[0]
    half = 1.138
    t.box((face - 0.016, face), (-half, half), (low, top), RED, 0.003)
    t.box((face - 0.1, face - 0.01), (-half, half), (low, low + 0.012), RED)
    with t.both_sides():
        t.box((3.423, face - 0.006), (half - 0.014, half), (low, top), RED, 0.003)
        t.box((3.423, 3.437), (0.66, half - 0.006), (low, top), RED, 0.002)
        t.box((face, face + 0.0025), (0.66, 1.095), (low + 0.034, top - 0.058), RED, 0.001)
    t.box((face, face + 0.011), (-half + 0.02, half - 0.02), (top - 0.052, top - 0.002), RED, 0.003)
    with t.fine():
        spots = [(face + 0.011, p.x, top - 0.03) for p in spaced((-1.08, 0), (1.08, 0), 0.098)]
        heads(t, spots, (1, 0, 0), RED, 0.013)
        for s in (-1, 1):
            for y, z in ((1.115, 0.9), (1.115, 1.02), (1.115, 1.12), (0.62, 0.885), (0.3, 0.885)):
                heads(t, [(face, s * y, z)], (1, 0, 0), RED, 0.012)
            spots = [(x, s * half, z) for x in (3.45, 3.57) for z in (0.93, 1.05, 1.16)]
            heads(t, spots, (0, s, 0), RED, 0.011)
    for y in (-0.873, 0.873):
        _head(t, face, y, 1.04, 1, 0.192, 0.3, 0.551)
    _coupling(t, face, 1.03, 1, DEEP.as_("gloss"))
    _brake_hose(
        t, 3.56, -0.37, 0.78, 1, [(3.585, -0.42, 0.56), (3.6, -0.36, 0.42), (3.61, -0.2, 0.37)]
    )

    x, foot, wide = 3.164, 0.288, FRAME + 0.028
    plate = [
        (-wide, 1.2),
        (-wide, foot + 0.02),
        (-wide + 0.02, foot),
        (wide - 0.02, foot),
        (wide, foot + 0.02),
        (wide, 1.2),
    ]
    t.sheet("front", plate, (x - 0.014, x), RED)
    with t.both_sides():
        t.box((x - 0.07, x - 0.012), (wide - 0.075, wide - 0.002), (foot + 0.02, 1.19), RED, 0.004)
        with t.fine():
            rows = [(x, wide - 0.06, p.x) for p in spaced((foot + 0.09, 0), (1.12, 0), 0.053)]
            heads(t, rows, (1, 0, 0), RED, 0.0135)
        for y in (0.52, 1.02):
            t.tube((3.56, y, low), (3.56, y, low - 0.02), 0.014, GEAR, 8)
        grip = [(3.56, 0.52, low), (3.56, 0.54, 0.755), (3.56, 1.0, 0.75), (3.56, 1.02, low)]
        t.pipe(grip, 0.0095, DEEP.as_("gloss"), 8, 0.05)
        iron = [
            (0.74, 0.288),
            (0.752, 0.288),
            (0.808, 0.15),
            (0.808, 0.132),
            (0.796, 0.132),
            (0.74, 0.27),
        ]
        t.sheet("front", iron, (3.065, 3.168), RED, bevel=0.002)
        t.box((3.065, 3.168), (0.5, 0.75), (foot - 0.012, foot + 0.004), RED, 0.003)
        with t.fine():
            for y in (0.56, 0.68):
                nut(t, (3.12, y, foot - 0.012), (0, 0, -1), RED, 0.0185)
    with t.fine():
        rows = [
            (x, p.x, foot + 0.037) for p in spaced((-wide + 0.075, 0), (wide - 0.075, 0), 0.055)
        ]
        heads(t, rows, (1, 0, 0), RED, 0.0135)
        for y in (-0.39, 0.39):
            nut(t, (x, y, 0.6), (1, 0, 0), RED, 0.018)


def rear_end(t: Train) -> None:
    """The rear beam with its buffers, coupling, hose and grips."""
    face, low, top = BEAMS[0], 0.893, PLATE[0]
    half = 1.19
    t.box((face, face + 0.016), (-half, half), (low, top), RED, 0.003)
    t.box((face + 0.01, face + 0.1), (-half, half), (low, low + 0.012), RED)
    t.box((face - 0.01, face), (-half + 0.01, half - 0.01), (top - 0.05, top - 0.002), RED, 0.003)
    with t.fine():
        for z in (1.165 + 0.02, 0.93):
            out = 0.01 if z > 1 else 0.0
            spots = [(face - out, p.x, z) for p in spaced((-0.64, 0), (0.64, 0), 0.098)]
            heads(t, spots, (-1, 0, 0), RED, 0.013)
        for s in (-1, 1):
            spots = [(face, s * 1.155, z) for z in (0.93, 1.02, 1.11)]
            heads(t, spots, (-1, 0, 0), RED, 0.012)
    for y in (-0.873, 0.873):
        _head(t, face, y, 1.046, -1, 0.222, 0.3, 0.557)
    _coupling(t, face, 1.05, -1, RED)
    _brake_hose(
        t, -3.55, -0.3, 0.86, -1, [(-3.58, -0.3, 0.68), (-3.6, -0.32, 0.52), (-3.6, -0.4, 0.42)]
    )
    with t.both_sides():
        for y in (0.55, 1.05):
            t.tube((-3.57, y, low), (-3.57, y, low - 0.02), 0.014, GEAR, 8)
        grip = [(-3.57, 0.55, low), (-3.57, 0.57, 0.785), (-3.57, 1.03, 0.78), (-3.57, 1.05, low)]
        t.pipe(grip, 0.0095, DEEP.as_("gloss"), 8, 0.05)
    case = [
        (-3.545, 1.2),
        (-3.69, 1.2),
        (-3.69, 1.462),
        (-3.683, 1.481),
        (-3.664, 1.488),
        (-3.58, 1.488),
    ]
    t.sheet("side", case, (0.0, 0.24), DEEP.as_("gloss"), bevel=0.005)
    with t.fine():
        t.tube((-3.668, -0.012, 1.471), (-3.668, 0.252, 1.471), 0.015, FORGED, 8)
        nut(t, (-3.69, 0.12, 1.33), (-1, 0, 0), FORGED, 0.014)


# The cylinders and what they drive

LIFTER = (1.0945, 1.283)
"""The shaft that lifts one end of the gear and lowers the other, and where on its arm the two sets of links hang."""
LINK_PIN, ROD_PIN = (1.0245, 1.277), (1.228, 1.297)
ECCENTRIC = 0.0645
SHEAVES = (191.7, 45.7)
"""Where the outer and the inner eccentric stand on her left side, from straight ahead."""
LINK = ((1.097, 0.5115), (1.131, 0.885))
"""The pins at the foot and the head of the link on her left side, where the photograph has them."""
VALVE_ROD = ((1.11, 0.705), (1.305, 0.732), (2.121, 0.841))
"""The rod of the valve there: its block in the link, the pin it hangs from and its joint with the spindle."""


def gear(s: int) -> dict[str, tuple[float, float]]:
    """Where the pins of the valve gear are on side s: as photographed on her left, and worked out from the lengths of the
    rods for the right, whose cranks stand a quarter turn back."""

    def sheave(k: int, side_: int) -> Vector:
        turn = math.radians(SHEAVES[k] - (0.0 if side_ > 0 else 90.0))
        return Vector((AXLES[1] + ECCENTRIC * math.cos(turn), WHEEL_R + ECCENTRIC * math.sin(turn)))

    foot, head = Vector(LINK[0]), Vector(LINK[1])
    block, held, joint_ = (Vector(p) for p in VALVE_ROD)
    outer, inner = sheave(0, s), sheave(1, s)
    if s < 0:
        lengths = [(foot - sheave(0, 1)).length, (head - sheave(1, 1)).length, (head - foot).length]
        hung = (foot - Vector(LINK_PIN)).length
        foot = met(LINK_PIN, hung, outer, lengths[0], False)
        head = met(inner, lengths[1], foot, lengths[2], False)
        long, carried = (joint_ - block).length, (held - Vector(ROD_PIN)).length
        way = (joint_ - block).normalized()
        across = Vector((-way.y, way.x))
        reach, aside = (held - block).dot(way), (held - block).dot(across)
        run, best = Vector((1.0, 0.075)).normalized(), None
        for k in range(-160, 161):
            to = joint_ + run * k / 1000
            along = (head - foot).normalized()
            near = (to - foot).dot(along)
            off = (to - foot - along * near).length
            at = foot + along * (near - math.sqrt(max(0.0, long**2 - off**2)) * 0)
            low, high = 0.05, (head - foot).length - 0.03
            for _ in range(30):
                mid = (low + high) / 2
                at = foot + along * mid
                if (to - at).length > long:
                    low, high = (mid, high) if at.y < to.y else (low, mid)
                else:
                    low, high = (low, mid) if at.y < to.y else (mid, high)
            now = (to - at).normalized()
            pin_ = at + now * reach + Vector((-now.y, now.x)) * aside
            miss = abs((pin_ - Vector(ROD_PIN)).length - carried) + 3 * abs((to - at).length - long)
            if best is None or miss < best[0]:
                best = (miss, at, pin_, to)
        _, block, held, joint_ = best
    found = {"outer": outer, "inner": inner, "foot": foot, "head": head}
    found |= {"block": block, "held": held, "joint": joint_}
    return {name: (p.x, p.y) for name, p in found.items()}


def _bar(
    t: Train, a: Point, b: Point, y: tuple[float, float], high: tuple[float, float], paint: Paint
) -> None:
    """A flat rod between two spots (x, z), so high at each."""
    p, q = Vector(a), Vector(b)
    way = (q - p).normalized()
    up = Vector((-way.y, way.x))
    line = [p - up * high[0] / 2, q - up * high[1] / 2, q + up * high[1] / 2, p + up * high[0] / 2]
    t.sheet("side", [(c.x, c.y) for c in line], y, paint, bevel=0.005)


def _eye(
    t: Train,
    at: tuple[float, float],
    y: tuple[float, float],
    r: float,
    paint: Paint,
    sides: int = 14,
) -> None:
    ring = [(0.0, r - 0.004), (0.004, r), (y[1] - y[0] - 0.004, r), (y[1] - y[0], r - 0.004)]
    t.turned((at[0], y[0], at[1]), (at[0], 9, at[1]), ring, paint, sides)


def _eccentric(
    t: Train, at: tuple[float, float], to: tuple[float, float], y: tuple[float, float], outer: bool
) -> None:
    """An eccentric in its strap of two halves bolted together above and below, and the rod from it to one end of the link."""
    r = 0.098
    x, z = at
    strap = [(-0.136, 0.05), (-0.136, 0.128), (-0.062, 0.128), (-0.062, 0.152), (0.072, 0.152)]
    strap += [(0.072, 0.128), (0.098, 0.098), (0.136, 0.075), (0.136, -0.075), (0.098, -0.098)]
    strap += [
        (0.072, -0.128),
        (0.072, -0.155),
        (-0.062, -0.155),
        (-0.062, -0.128),
        (-0.1, -0.1),
        (-0.136, -0.05),
    ]
    way = Vector(to) - Vector(at)
    lean = math.degrees(math.atan2(way.y, way.x))
    with t.moved(x, 0.0, z, -lean, "Y"):
        t.sheet("side", strap, y, MOTION, [circle(0, 0, r, 28)], bevel=0.006)
        reach = way.length
        half = 0.024
        neck = [
            (0.13, -0.075),
            (0.16, -0.05),
            (0.215, -half - 0.004),
            (0.3, -half),
            (reach - 0.05, -half),
        ]
        neck += [
            (reach - 0.05, half),
            (0.3, half),
            (0.215, half + 0.004),
            (0.16, 0.05),
            (0.13, 0.075),
        ]
        t.sheet("side", neck, (y[0] + 0.004, y[1] - 0.004), MOTION, bevel=0.005)
        with t.fine():
            middle = sum(y) / 2
            for up in (-1, 1):
                a, b = (-0.085, middle, up * 0.14), (0.135, middle, up * 0.14)
                t.tube(a, b, 0.01, FORGED, 8)
                t.nut((0.072, middle, up * 0.14), (0.094, middle, up * 0.14), 0.0195, FORGED)
                t.nut((0.097, middle, up * 0.14), (0.111, middle, up * 0.14), 0.018, FORGED)
                t.nut((-0.062, middle, up * 0.14), (-0.078, middle, up * 0.14), 0.0185, FORGED)
            t.lining("left", y[1], [(0.004, 0.103), (0.004, 0.15)], 0.005, GEAR, False, 0.0008)
            t.lining("left", y[1], [(0.004, -0.103), (0.004, -0.153)], 0.005, GEAR, False, 0.0008)
        for wide in (-0.026, 0.026):
            _bar(
                t,
                (reach - 0.08, 0),
                (reach + 0.005, 0),
                (middle + wide - 0.007, middle + wide + 0.007),
                (0.05, 0.05),
                MOTION,
            )
        _eye(t, (reach, 0.0), (middle - 0.034, middle + 0.034), 0.03, MOTION)
    t.turned(
        (x, y[0] + 0.003, z),
        (x, 9, z),
        [(0.0, r + 0.001), (y[1] - y[0] - 0.008, r + 0.001)],
        FORGED,
        28,
    )
    if outer:
        face = y[1] - 0.005
        t.turned(
            (x, face, z),
            (x, 9, z),
            [(0.0, 0.086), (0.0035, 0.084), (0.0035, 0.0)],
            FORGED.shaded(1.25),
            26,
            caps=False,
        )
        with t.fine():
            slot = arc(x + 0.055, z + 0.02, 0.1, 150, 218, 8) + arc(
                x + 0.055, z + 0.02, 0.08, 218, 150, 8
            )
            t.sheet("side", slot, (face + 0.003, face + 0.0042), SOOT)
            for u, v in ((0.034, 0.05), (0.058, -0.004)):
                nut(t, (x + u, face + 0.0035, z + v), (0, 1, 0), FORGED.shaded(1.3), 0.0165)
    with t.fine():
        cup(t, (x - 0.035, sum(y) / 2, z + 0.15), 0.8, OLD_BRASS)
        cup(t, (x + 0.04, sum(y) / 2, z + 0.15), 0.7, MOTION)


def pot(t: Train, at: Point, high: float) -> None:
    """One of the brass oil pots that stand on her gear: a straight cup under a flat lid with its hinge in front."""
    x, y, z = at
    line = [
        (0.0, 0.02),
        (0.008, 0.02),
        (0.012, 0.028),
        (high - 0.012, 0.028),
        (high - 0.01, 0.0315),
    ]
    line += [(high, 0.0305), (high + 0.002, 0.0)]
    t.turned((x, y, z), (x, y, 9), line, OLD_BRASS, 12, caps=False)
    with t.fine():
        t.box(
            (x + 0.024, x + 0.046),
            (y - 0.006, y + 0.006),
            (z + high - 0.02, z + high - 0.002),
            OLD_BRASS,
            0.003,
        )
        t.tube(
            (x + 0.04, y - 0.011, z + high - 0.008),
            (x + 0.04, y + 0.011, z + high - 0.008),
            0.0055,
            OLD_BRASS,
            6,
        )


def rods(t: Train) -> None:
    """The coupling rods, the connecting rods to the middle wheels with a big end held by two bolts, and the crossheads
    between their bars."""
    y, z, _ = CYLINDER
    for s in (-1, 1):
        pins = [pin(x, s) for x in AXLES]
        with side(t, s):
            low, high = 0.86, 0.9
            for a, b in pairwise(pins[::-1]):
                _bar(
                    t,
                    (a[0] + 0.05, a[1]),
                    (b[0] - 0.05, b[1]),
                    (low + 0.002, high - 0.002),
                    (0.06, 0.06),
                    MOTION,
                )
            for k, (px, pz) in enumerate(pins):
                long = 0.105 if k != 1 else 0.13
                shape = rounded(
                    [(-long, -0.075), (long, -0.075), (long, 0.078), (-long, 0.078)], 0.03, 3
                )
                ahead = [(px + u, pz + v) for u, v in shape]
                t.sheet("side", ahead, (low, high), MOTION, bevel=0.006)
                if k == 1:
                    t.tube((px, high, pz), (px, 0.972, pz), 0.05, BRIGHT.shaded(0.8), 18)
                    continue
                t.box(
                    (px - 0.056, px + 0.056),
                    (low + 0.004, high + 0.0035),
                    (pz - 0.056, pz + 0.056),
                    OLD_BRASS,
                    0.004,
                )
                t.turned(
                    (px, high, pz),
                    (px, 9, pz),
                    [(0.0, 0.046), (0.012, 0.046), (0.016, 0.038), (0.016, 0.0)],
                    MOTION,
                    18,
                    caps=False,
                )
                with t.fine():
                    t.turned(
                        (px, high + 0.016, pz),
                        (px, 9, pz),
                        [(0, 0.012), (0.004, 0.01), (0.004, 0)],
                        FORGED,
                        8,
                        caps=False,
                    )
                    t.box(
                        (px - 0.04, px + 0.045),
                        (low + 0.006, high - 0.006),
                        (pz + 0.077, pz + 0.105),
                        MOTION,
                        0.005,
                    )
                    t.turned(
                        (px + 0.02, 0.88, pz + 0.1),
                        (px + 0.02, 0.88, 9),
                        [(0, 0.014), (0.02, 0.014), (0.022, 0.009), (0.03, 0)],
                        OLD_BRASS,
                        8,
                        caps=False,
                    )
                    for u in (-0.082, 0.082):
                        t.box(
                            (px + u - 0.007, px + u + 0.007),
                            (low + 0.008, high - 0.008),
                            (pz - 0.1, pz + 0.1),
                            FORGED,
                            0.002,
                        )

            main = pins[1]
            reach = 1.62
            cross = main[0] + math.sqrt(reach**2 - (z - main[1]) ** 2)
            lean = math.degrees(math.atan2(z - main[1], cross - main[0]))
            low, high = 0.97, 1.014
            with t.moved(main[0], 0.0, main[1], -lean, "Y"):
                shank = [(0.09, -0.068), (0.13, -0.052), (0.2, -0.047), (reach - 0.1, -0.034)]
                shank += [(u, -v) for u, v in shank[::-1]]
                t.sheet("side", shank, (low + 0.002, high - 0.002), MOTION, bevel=0.006)
                big = rounded(
                    [(-0.185, -0.082), (0.1, -0.082), (0.1, 0.082), (-0.185, 0.082)], 0.018, 2
                )
                t.sheet("side", big, (low - 0.006, high + 0.003), MOTION, bevel=0.007)
                t.box(
                    (-0.062, 0.062), (low - 0.008, high + 0.006), (-0.066, 0.066), OLD_BRASS, 0.004
                )
                with t.fine():
                    t.lining(
                        "left",
                        high + 0.003,
                        [(-0.075, -0.08), (-0.075, 0.08)],
                        0.005,
                        GEAR,
                        False,
                        0.0008,
                    )
                    for u in (-0.145, -0.1):
                        for up in (-1, 1):
                            t.nut((u, 0.992, up * 0.082), (u, 0.992, up * 0.112), 0.0205, FORGED)
                            t.tube((u, 0.992, up * 0.112), (u, 0.992, up * 0.126), 0.01, FORGED, 6)
                    cup(t, (0.03, 0.992, 0.082), 1.1, OLD_BRASS)
                small = rounded(
                    [
                        (reach - 0.11, -0.05),
                        (reach + 0.045, -0.05),
                        (reach + 0.045, 0.05),
                        (reach - 0.11, 0.05),
                    ],
                    0.02,
                    2,
                )
                t.sheet("side", small, (low, high), MOTION, bevel=0.005)

            arm = Vector((AXLES[1] - main[0], WHEEL_R - main[1]))
            long = arm.length
            lean = math.degrees(math.atan2(arm.y, arm.x))
            with t.moved(main[0], 0.0, main[1], -lean, "Y"):
                shape = [
                    (-0.075, -0.058),
                    (long + 0.03, -0.055),
                    (long + 0.03, 0.055),
                    (-0.075, 0.058),
                    (-0.1, 0.03),
                    (-0.1, -0.03),
                ]
                t.sheet("side", shape, (1.02, 1.05), MOTION.shaded(0.94), bevel=0.006)
            t.turned(
                (main[0], 1.048, main[1]),
                (main[0], 9, main[1]),
                [(0, 0.05), (0.004, 0.05), (0.008, 0.044), (0.008, 0.0)],
                MOTION.shaded(0.86),
                22,
                caps=False,
            )
            with t.fine():
                lettered_round(t, main, 1.0565)
            t.tube((AXLES[1], 1.04, WHEEL_R), (AXLES[1], 1.14, WHEEL_R), 0.03, FORGED, 12)

            x = cross
            for lay in ((0.944, 0.966), (1.018, 1.04)):
                web = [
                    (x - 0.165, z - 0.13),
                    (x + 0.125, z - 0.13),
                    (x + 0.06, z - 0.095),
                    (x + 0.045, z - 0.04),
                ]
                web += [
                    (x + 0.1, z - 0.036),
                    (x + 0.1, z + 0.036),
                    (x + 0.045, z + 0.04),
                    (x + 0.06, z + 0.095),
                ]
                web += [
                    (x + 0.125, z + 0.125),
                    (x - 0.15, z + 0.125),
                    (x - 0.07, z + 0.09),
                    (x - 0.055, z + 0.04),
                ]
                web += [(x - 0.055, z - 0.04), (x - 0.07, z - 0.095)]
                t.sheet("side", web, lay, MOTION, bevel=0.005)
            for low, high in ((-0.16, -0.128), (0.123, 0.155)):
                t.box((x - 0.17, x + 0.13), (0.93, 1.052), (z + low, z + high), MOTION, 0.005)
                t.box(
                    (x + 0.13, x + 0.158),
                    (0.935, 1.047),
                    (z + low + 0.002, z + high - 0.002),
                    OLD_BRASS,
                    0.003,
                )
            t.box((x + 0.045, x + 0.1), (0.95, 1.034), (z - 0.05, z + 0.05), MOTION, 0.006)
            t.tube((x, 0.938, z), (x, 1.046, z), 0.036, MOTION, 18)
            sleeve = [
                (0.0, 0.05),
                (0.06, 0.05),
                (0.065, 0.058),
                (0.078, 0.058),
                (0.082, 0.05),
                (0.095, 0.05),
            ]
            t.turned((x + 0.09, y, z), (9, y, z), [*sleeve, (0.1, 0.034)], MOTION, 20)
            with t.fine():
                nut(t, (x, 1.044, z), (0, 1, 0), MOTION, 0.032)
                for up in (-0.078, 0.078):
                    nut(t, (x - 0.008, 1.04, z + up), (0, 1, 0), MOTION, 0.0165)
                t.box(
                    (x + 0.125, x + 0.137),
                    (y - 0.012, y + 0.012),
                    (z - 0.075, z + 0.075),
                    FORGED,
                    0.002,
                )
                cup(t, (x - 0.09, 1.0, z + 0.125), 0.7, OLD_BRASS)
            t.tube((x + 0.14, y, z), (CYLINDER_ENDS[0] - 0.02, y, z), 0.0285, BRIGHT, 16)

    with t.both_sides():
        for low, high in ((-0.205, -0.16), (0.155, 0.2)):
            t.box(
                (1.152, CYLINDER_ENDS[0] - 0.012),
                (0.946, 1.036),
                (z + low, z + high),
                MOTION,
                0.005,
            )
        t.box((2.318, 2.352), (0.93, 1.05), (z - 0.23, z + 0.225), GEAR, 0.005)
        pot(t, (1.64, 0.99, z + 0.2), 0.062)
        with t.fine():
            for z_ in (0.68, 0.425):
                nut(t, (2.335, 1.05, z_), (0, 1, 0), FORGED, 0.017)


def lettered_round(t: Train, at: tuple[float, float], y: float) -> None:
    """The stamps on the end of a main pin: four little bars, too small to be read."""
    for k in range(4):
        a = math.radians(40 + 90 * k)
        p = Vector((at[0] + 0.03 * math.cos(a), y, at[1] + 0.03 * math.sin(a)))
        t.box((p.x - 0.006, p.x + 0.006), (y - 0.001, y + 0.001), (p.z - 0.004, p.z + 0.004), GEAR)


def valve_gear(t: Train) -> None:
    """Allan's valve gear, all of it outside: two eccentrics on a crank set back from the main pin, their rods to the ends of a
    straight link, the shaft over the running plate whose arm lifts the link as it lowers the rod of the valve, and the
    spindle that goes into the steam chest."""
    for s in (-1, 1):
        at = gear(s)
        with side(t, s):
            _eccentric(t, at["inner"], at["head"], (1.056, 1.098), False)
            _eccentric(t, at["outer"], at["foot"], (1.103, 1.145), True)
            foot, head = Vector(at["foot"]), Vector(at["head"])
            along = (head - foot).normalized()
            ahead = Vector((along.y, -along.x))
            shape = [foot + ahead * u + along * v for u, v in ((-0.016, -0.03), (0.042, -0.03))]
            far = (head - foot).length
            shape += [
                foot + ahead * u + along * v
                for u, v in ((0.042, far + 0.065), (-0.016, far + 0.065))
            ]
            slot = [foot + ahead * u + along * v for u, v in ((0.004, 0.06), (0.026, 0.06))]
            slot += [
                foot + ahead * u + along * v for u, v in ((0.026, far - 0.05), (0.004, far - 0.05))
            ]
            t.sheet(
                "side",
                [(p.x, p.y) for p in shape],
                (1.062, 1.106),
                MOTION,
                [[(p.x, p.y) for p in slot]],
                bevel=0.005,
            )
            for end in ("foot", "head"):
                _eye(t, at[end], (1.05, 1.13), 0.026, MOTION)
                with t.fine():
                    ring = [(0, 0.03), (0.006, 0.03), (0.008, 0.024), (0.008, 0.0)]
                    t.turned(
                        (at[end][0], 1.13, at[end][1]),
                        (at[end][0], 9, at[end][1]),
                        ring,
                        OLD_BRASS,
                        16,
                        caps=False,
                    )

            for y in ((1.02, 1.034), (1.135, 1.149)):
                _bar(t, LINK_PIN, at["foot"], y, (0.042, 0.042), MOTION)
                for spot in (LINK_PIN, at["foot"]):
                    _eye(t, spot, y, 0.03, MOTION, 12)
            t.tube(
                (at["foot"][0], 1.015, at["foot"][1]),
                (at["foot"][0], 1.15, at["foot"][1]),
                0.014,
                FORGED,
                10,
            )
            _bar(t, ROD_PIN, at["held"], (1.068, 1.1), (0.038, 0.038), MOTION)
            _eye(t, ROD_PIN, (1.04, 1.1), 0.032, MOTION, 16)
            block, joint_ = at["block"], at["joint"]
            _bar(
                t, (block[0] + 0.02, block[1] + 0.003), joint_, (1.107, 1.133), (0.05, 0.05), MOTION
            )
            _eye(t, block, (1.1, 1.134), 0.031, MOTION)
            _eye(t, at["held"], (1.064, 1.137), 0.028, MOTION, 12)
            with t.fine():
                nut(t, (at["foot"][0], 1.149, at["foot"][1]), (0, 1, 0), FORGED, 0.018)
                nut(t, (at["held"][0], 1.137, at["held"][1]), (0, 1, 0), FORGED, 0.018)
                t.turned(
                    (block[0], 1.134, block[1]),
                    (block[0], 9, block[1]),
                    [(0, 0.022), (0.006, 0.02), (0.006, 0)],
                    OLD_BRASS,
                    12,
                    caps=False,
                )
            for z_, wide in ((-0.029, 0.016), (0.029, 0.016)):
                _bar(
                    t,
                    (joint_[0] - 0.05, joint_[1] + z_ - 0.007),
                    (joint_[0] + 0.035, joint_[1] + z_ + 0.003),
                    (1.1, 1.16),
                    (wide, wide),
                    MOTION,
                )
            _eye(t, joint_, (1.098, 1.165), 0.03, MOTION)
            x0 = joint_[0] + 0.02
            spindle = Vector((1.0, 0.0, 0.075)).normalized()
            start = Vector((x0, SPINDLE, joint_[1]))
            end = Vector((2.56, SPINDLE, VALVE_ROD[2][1] + 0.075 * (2.56 - VALVE_ROD[2][0])))
            t.tube(start, end, 0.0175, BRIGHT, 12)
            t.tube(start, start + spindle * 0.07, 0.026, MOTION, 12)

    with t.both_sides():
        arm = [
            (LINK_PIN[0] - 0.036, 1.262),
            (LINK_PIN[0] - 0.03, 1.305),
            (1.06, 1.322),
            (1.15, 1.334),
            (1.24, 1.33),
        ]
        arm += [(1.264, 1.306), (1.258, 1.272), (1.2, 1.258), (1.1, 1.238), (1.04, 1.244)]
        t.sheet("side", rounded(arm, 0.012, 2), (1.104, 1.128), GEAR, bevel=0.005)
        t.tube((LIFTER[0], 0.3, LIFTER[1]), (LIFTER[0], 1.135, LIFTER[1]), 0.029, GEAR, 16)
        t.tube((LINK_PIN[0], 1.02, LINK_PIN[1]), (LINK_PIN[0], 1.15, LINK_PIN[1]), 0.015, GEAR, 10)
        with t.fine():
            for p, out in ((LINK_PIN, 1.149), (LIFTER, 1.13), (ROD_PIN, 1.128)):
                nut(t, (p[0], out, p[1]), (0, 1, 0), FORGED, 0.0185)
            t.turned(
                (LIFTER[0], 1.128, LIFTER[1]),
                (LIFTER[0], 9, LIFTER[1]),
                [(0, 0.034), (0.005, 0.033), (0.005, 0)],
                GEAR,
                16,
                caps=False,
            )
        y = 0.92
        t.box(
            (LIFTER[0] - 0.075, LIFTER[0] + 0.075),
            (y - 0.035, y + 0.035),
            (PLATE[1], PLATE[1] + 0.02),
            GEAR,
            0.004,
        )
        t.turned(
            (LIFTER[0], y - 0.035, LIFTER[1]),
            (LIFTER[0], 9, LIFTER[1]),
            [(0, 0.045), (0.07, 0.045)],
            GEAR,
            18,
        )
        with t.fine():
            for u in (-0.058, 0.058):
                nut(t, (LIFTER[0] + u, y, PLATE[1] + 0.02), (0, 0, 1), FORGED, 0.013)
            cup(t, (LIFTER[0], y, LIFTER[1] + 0.043), 1.0, GEAR.shaded(1.3))

        x0, x1 = 2.225, 2.31
        t.box((x0, x1), (SPINDLE - 0.05, SPINDLE + 0.055), (0.812, 0.912), GEAR, 0.006)
        t.box((x0 + 0.015, x1 + 0.06), (0.98, SPINDLE - 0.03), (0.79, 0.86), GEAR, 0.005)
        t.box((2.33, 2.52), (1.03, SPINDLE - 0.03), (0.79, 0.84), GEAR, 0.005)
        gland = [
            (0.0, 0.026),
            (0.004, 0.036),
            (0.05, 0.036),
            (0.052, 0.05),
            (0.08, 0.05),
            (0.084, 0.036),
            (0.13, 0.036),
        ]
        t.turned((2.425, SPINDLE, 0.864), (9, SPINDLE, 0.864 + 0.075 * 6.575), gland, GEAR, 16)
        pot(t, (2.268, SPINDLE, 0.912), 0.07)
        pot(t, (2.478, SPINDLE, 0.905), 0.085)
        with t.fine():
            for up in (-0.04, 0.04):
                nut(t, (2.477, SPINDLE + up * 0.9, 0.868 + up * 0.3), (-1, 0, 0), FORGED, 0.01)
            for z in (0.835, 0.89):
                nut(t, ((x0 + x1) / 2, SPINDLE + 0.055, z), (0, 1, 0), FORGED, 0.012)


def cylinders(t: Train) -> None:
    """Her two cylinders outside the frames, each cast in one with a steam chest that leans out over it: a sheet drawn from
    the chest's lid down round the cylinder, the bare casting running into its front flange, covers held by rings of studs,
    a lid that slopes down forward with a pipe's stub on it, and the brass cocks under it all."""
    y, z, r = CYLINDER
    x0, x1 = CYLINDER_ENDS
    back, front = 2.536, 3.0
    inner, outer = 0.655, 1.348
    wrap = r + 0.008

    def lid(x: float, out: float) -> float:
        return 0.866 + (3.002 - x) * 0.32 + (1.36 - out) * 0.0725

    off = Vector((outer - y, 0.95 - z))
    turn = math.degrees(math.atan2(off.y, off.x) - math.acos(wrap / off.length))
    ways = [turn + (45 - turn) * k / 4 for k in range(5)] + [45 + 90 * k / 6 for k in range(1, 7)]
    ways += [135 + 65 * k / 4 for k in range(1, 5)] + [
        200 + (160 + turn) * k / 12 for k in range(1, 12)
    ]

    def ring(size: float) -> list[Vector]:
        turned = [math.radians(a) for a in ways]
        return [Vector((y + size * math.cos(a), z + size * math.sin(a))) for a in turned]

    def section(x: float) -> list[Vector]:
        line = ring(wrap)
        corner = Vector((outer, lid(x, outer) - 0.026))
        start = line[0]
        rows = [start.lerp(corner, k / 4) for k in range(5)]
        inside = Vector((inner, lid(x, inner) - 0.026))
        rows += [corner.lerp(inside, k / 6) for k in range(1, 7)]
        foot = Vector((inner, z - 0.1))
        rows += [inside.lerp(foot, k / 3) for k in range(1, 4)] + [line[14]]
        return rows + line[15:]

    def placed(x: float, line: Sequence[Vector]) -> list[Vector]:
        return [Vector((x, p.x, p.y)) for p in line]

    with t.both_sides():
        t.loft(
            [
                placed(back + (front - back) * k / 5, section(back + (front - back) * k / 5))
                for k in range(6)
            ],
            FLAT,
        )
        casting = []
        round_ = ring(r - 0.006)
        chest = section(front)
        for u in (0.0, 0.06, 0.18, 0.36, 0.62, 1.0):
            high = 1.0 - math.sqrt(1.0 - (1.0 - u) ** 2)
            casting.append(
                placed(
                    front - 0.002 + 0.1 * u,
                    [a.lerp(b, high * 0.985) for a, b in zip(round_, chest, strict=True)],
                )
            )
        t.loft(casting, GEAR, caps=False)
        t.turned(
            (x0 + 0.02, y, z),
            (9, y, z),
            [(0, r - 0.004), (back - x0 + 0.02, r - 0.004)],
            BLACK,
            36,
            caps=False,
        )

        for x, way in ((x0, -1), (x1, 1)):
            rim = [
                (-0.034, r - 0.01),
                (-0.034, 0.257),
                (-0.03, 0.261),
                (-0.006, 0.261),
                (-0.002, 0.257),
                (-0.002, 0.2),
            ]
            t.turned((x, y, z), (x + way, y, z), rim, GEAR, 36, caps=False)
            lip = [
                (-0.003, 0.202),
                (0.009, 0.194),
                (0.011, 0.189),
                (0.011, 0.186),
                (0.008, 0.183),
                (0.009, 0.0),
            ]
            if way > 0:
                t.turned((x, y, z), (x + way, y, z), lip, FLAT, 36, caps=False)
            else:
                t.turned(
                    (x, y, z),
                    (x + way, y, z),
                    [(-0.004, 0.2), (0.012, 0.19), (0.02, 0.1), (0.02, 0.0)],
                    GEAR,
                    32,
                    caps=False,
                )
            with t.fine():
                for p in around((x + way * -0.002, y, z), (1, 0, 0), 0.226, 12, 15.0):
                    nut(t, p, (way, 0, 0), FORGED.shaded(1.15), 0.0165)
                for p in around((x - way * 0.034, y, z), (1, 0, 0), 0.248, 12, 15.0):
                    nut(t, p, (-way, 0, 0), GEAR, 0.0125)

        gland = [
            (-0.02, 0.09),
            (0.02, 0.088),
            (0.024, 0.068),
            (0.05, 0.066),
            (0.052, 0.082),
            (0.072, 0.082),
            (0.075, 0.06),
            (0.09, 0.05),
            (0.094, 0.029),
        ]
        t.turned((x0 - 0.004, y, z), (-9, y, z), gland, GEAR, 20, caps=False)
        with t.fine():
            for up in (-0.069, 0.069):
                t.tube((x0 - 0.02, y, z + up), (x0 - 0.1, y, z + up), 0.0085, FORGED, 8)
                nut(t, (x0 - 0.076, y, z + up), (-1, 0, 0), FORGED, 0.0165)

        plate = [
            (back - 0.018, inner),
            (front + 0.02, inner),
            (front + 0.02, outer + 0.012),
            (back - 0.018, outer + 0.012),
        ]
        up = [Vector((a, b, lid(a, b))) for a, b in plate]
        down = [p - Vector((0, 0, 0.026)) for p in up]
        rise = Vector((0, 0, 0.003))
        middle = sum(up, Vector()) / 4
        soft = [p + (middle - p).normalized() * 0.006 + rise for p in up]
        t.loft([down, up, soft], GEAR)
        with t.fine():
            spots = [(a, outer - 0.03) for a in (2.56, 2.66, 2.76, 2.86, 2.965)]
            spots += [(2.545, b) for b in (0.8, 0.93, 1.06, 1.19)] + [
                (2.985, b) for b in (0.78, 0.92, 1.2)
            ]
            tilt = Vector((0.32, 0.0725, 1.0)).normalized()
            for a, b in spots:
                nut(t, (a, b, lid(a, b) + 0.002), tilt, FORGED, 0.0165)

        def raised(inset: float, height: float | None) -> list[Vector]:
            line = rounded(
                [
                    (2.6 + inset, 0.85 + inset),
                    (2.95 - inset, 0.85 + inset),
                    (2.95 - inset, 1.215 - inset),
                    (2.6 + inset, 1.215 - inset),
                ],
                0.05,
                3,
            )
            return [
                Vector((a, b, lid(a, b) if height is None else max(height, lid(a, b) + 0.004)))
                for a, b in line
            ]

        t.loft(
            [
                raised(-0.012, None),
                raised(0.0, 1.0),
                raised(0.0, 1.04),
                raised(0.006, 1.049),
                raised(0.022, 1.054),
            ],
            GEAR,
        )
        stub = [
            (0.0, 0.05),
            (0.02, 0.043),
            (0.085, 0.043),
            (0.088, 0.052),
            (0.125, 0.052),
            (0.133, 0.045),
            (0.133, 0.0),
        ]
        t.turned((2.93, 1.06, 0.968), (9, 1.06, 0.968), stub, GEAR, 20, caps=False)
        for b in (0.93, 1.16):
            rib = [(2.94, 1.035), (2.94, lid(2.94, b)), (2.985, lid(2.985, b)), (2.955, 1.02)]
            t.sheet("side", rib, (b - 0.008, b + 0.008), GEAR)
        with t.fine():
            nut(t, (3.063, 1.06, 0.968), (1, 0, 0), FORGED, 0.02)
            nut(t, (2.985, 1.103, 0.968), (0, 1, 0), FORGED, 0.015)
            t.nut((2.755, 1.124, 1.05), (2.755, 1.124, 1.07), 0.019, FORGED)
            t.nut((2.755, 1.124, 1.074), (2.755, 1.124, 1.095), 0.015, OLD_BRASS)
            line = [
                (2.755, 1.124, 1.09),
                (2.752, 1.12, 1.13),
                (2.725, 1.085, 1.152),
                (2.7, 1.06, 1.157),
            ]
            t.pipe(line, 0.0055, COPPER, 8, 0.02)
            t.nut((3.0, 0.75, lid(3.0, 0.75)), (3.0, 0.75, lid(3.0, 0.75) + 0.045), 0.02, OLD_BRASS)
            t.pipe(
                [(3.0, 0.75, 0.93), (3.0, 0.75, 1.05), (2.98, 0.74, 1.22)], 0.0055, COPPER, 8, 0.03
            )
            t.turned(
                (2.98, 0.86, lid(2.98, 0.86)),
                (2.98, 0.86, 9),
                [
                    (0, 0.034),
                    (0.018, 0.034),
                    (0.02, 0.022),
                    (0.045, 0.022),
                    (0.048, 0.03),
                    (0.062, 0.028),
                    (0.064, 0.0),
                ],
                GEAR,
                14,
                caps=False,
            )

            edge = [(a, outer - 0.004, lid(a, outer) - 0.055) for a in (2.56, 2.7, 2.84, 2.975)]
            slope = Vector((0, math.cos(math.radians(turn)), math.sin(math.radians(turn))))
            line = section(2.7)
            low, high = line[0], line[4]
            for x in (back + 0.018, front - 0.02):
                for share in (0.1, 0.42, 0.72):
                    p = low.lerp(high, share)
                    edge.append((x, p.x, p.y))
            heads(t, edge, slope, FORGED, 0.0085)
            p = low.lerp(high, 0.12)
            t.tube((2.83, p.x - 0.01, p.y), (2.83, p.x + 0.035, p.y + 0.008), 0.0085, BRIGHT, 8)

        for x in (2.455, 2.66, 3.065):
            foot = z - r - 0.004
            tap = [
                (-0.02, 0.026),
                (0.012, 0.026),
                (0.014, 0.016),
                (0.03, 0.016),
                (0.034, 0.024),
                (0.066, 0.024),
                (0.07, 0.014),
                (0.112, 0.012),
            ]
            t.turned((x, y + 0.01, foot), (x, y + 0.01, -9), tap, OLD_BRASS, 12)
            with t.fine():
                t.nut((x, y + 0.01, foot - 0.002), (x, y + 0.01, foot - 0.012), 0.028, OLD_BRASS)
                t.tube((x, y - 0.03, foot - 0.05), (x, y + 0.05, foot - 0.05), 0.009, OLD_BRASS, 8)
                t.bar(
                    [(x, y + 0.046, foot - 0.05), (x - 0.012, y + 0.046, foot - 0.012)],
                    0.006,
                    0.016,
                    FORGED,
                    (1, 0, 0),
                )
        t.bar([(3.07, y + 0.056, 0.32 - 0.002), (2.43, y + 0.056, 0.318)], 0.007, 0.018, FORGED)
        with t.fine():
            t.tube((2.43, y + 0.056, 0.318), (2.3, 0.72, 0.4), 0.0085, FORGED, 8)

        t.box((back - 0.03, front + 0.05), (FRAME + 0.028, inner + 0.006), (0.4, 1.2), GEAR, 0.004)
        with t.fine():
            for x in (back - 0.012, front + 0.032):
                for up in (0.47, 0.62, 0.77, 0.92, 1.07, 1.16):
                    nut(t, (x, inner + 0.006, up), (0, 1, 0), GEAR, 0.0165)


# The boiler

BARREL = 0.628


def on_barrel(turn: float, out: float = 0.0) -> tuple[float, float]:
    """The spot (y, z) on the boiler's cladding so many degrees up from her left side, or so far out of it."""
    a = math.radians(turn)
    return ((BARREL + out) * math.cos(a), BOILER[0] + (BARREL + out) * math.sin(a))


def boiler(t: Train) -> None:
    """The boiler in its smooth black sheets with a lapped seam between them and a band drawn together under it, the
    firebox's sides that go straight down behind it, and the round plates screwed over its plugs."""
    z = BOILER[0]
    back, front, box = BACKHEAD, SMOKEBOX[0] + 0.01, -0.42
    line = (
        [(0.0, BARREL)]
        + [(x - box, BARREL) for x in (0.235, 0.8, 1.206, 1.8)]
        + [(front - box, BARREL)]
    )
    t.turned((box, 0, z), (9, 0, z), line, BLACK, 64, caps=False)
    arch = [
        (BARREL * math.cos(a), z + BARREL * math.sin(a))
        for a in (math.pi * k / 32 for k in range(33))
    ]
    skirt = [(BARREL, PLATE[1] - 0.01), *arch, (-BARREL, PLATE[1] - 0.01)]
    t.loft([[(x, y, h) for y, h in skirt] for x in (back, -1.1, box)], BLACK, caps=False)
    t.face([(box, y, h) for y, h in skirt], BLACK, (1, 0, 0))
    for x, wide, high in ((1.206, 0.038, 0.0035), (0.245, 0.034, 0.005)):
        hoop = [
            (-wide / 2, BARREL),
            (-wide / 2, BARREL + high),
            (wide / 2, BARREL + high),
            (wide / 2, BARREL),
        ]
        t.turned((x, 0, z), (9, 0, z), hoop, BLACK.shaded(1.12), 64, caps=False)
    with t.fine():
        t.turned(
            (1.226, 0, z),
            (9, 0, z),
            [(0, BARREL + 0.0015), (0.003, BARREL + 0.0015)],
            SOOT,
            64,
            caps=False,
        )
        for turn in range(-58, 240, 17):
            y, h = on_barrel(turn, 0.0035)
            a = math.radians(turn)
            heads(t, [(1.206, y, h)], (0, math.cos(a), math.sin(a)), BLACK.shaded(1.2), 0.0085)
        for x in (-0.405, -1.1):
            rows = []
            for u, up in ((-0.018, -0.0005), (-0.017, 0.0025), (0.017, 0.0025), (0.018, -0.0005)):
                outs = [Vector((y, max(0.0, h - z))).normalized() * up for y, h in skirt]
                rows.append(
                    [(x + u, y + out.x, h + out.y) for (y, h), out in zip(skirt, outs, strict=True)]
                )
            t.loft(rows, BLACK.shaded(1.25), caps=False)
    with t.both_sides():
        with t.fine():
            t.box((0.228, 0.27), (0.452, 0.482), (1.375, 1.43), GEAR, 0.004)
            t.tube((0.249, 0.468, 1.32), (0.249, 0.468, 1.47), 0.008, FORGED, 8)
            nut(t, (0.249, 0.468, 1.375), (0, 0, -1), FORGED, 0.016)
            nut(t, (0.249, 0.468, 1.43), (0, 0, 1), FORGED, 0.016)
        for x, turn, r in ((0.947, 18.4, 0.124), (2.005, 2.0, 0.131)):
            a = math.radians(turn)
            out = Vector((0, math.cos(a), math.sin(a)))
            up = Vector((0, math.sin(a), -math.cos(a)))

            def lying(p: Vector, x: float = x, out: Vector = out, up: Vector = up) -> Vector:
                across = p.y
                drop = BARREL - math.sqrt(max(0.0, BARREL**2 - across**2))
                at = Vector((x + p.x, 0, z)) + up * across + out * (BARREL - drop + p.z)
                return at

            with t.bent(lying):
                for a_, b_ in ((0.0, 0.35), (0.35, 0.7), (0.7, 0.97)):
                    for k in range(28):
                        p, q = math.tau * k / 28, math.tau * (k + 1) / 28
                        ring = [
                            (r * b_ * math.cos(p), r * b_ * math.sin(p), 0.004),
                            (r * b_ * math.cos(q), r * b_ * math.sin(q), 0.004),
                        ]
                        ring += [(r * a_ * math.cos(q), r * a_ * math.sin(q), 0.004)] + (
                            [(r * a_ * math.cos(p), r * a_ * math.sin(p), 0.004)] if a_ else []
                        )
                        t.face(ring, BLACK, (0, 0, 1))
                for k in range(28):
                    p, q = math.tau * k / 28, math.tau * (k + 1) / 28
                    edge = [
                        (r * 0.97 * math.cos(p), r * 0.97 * math.sin(p), 0.004),
                        (r * 0.97 * math.cos(q), r * 0.97 * math.sin(q), 0.004),
                    ]
                    edge += [
                        (r * math.cos(q), r * math.sin(q), -0.001),
                        (r * math.cos(p), r * math.sin(p), -0.001),
                    ]
                    t.face(edge, BLACK.shaded(0.8), (math.cos(p), math.sin(p), 0.5))
            if x < 1:
                for k in range(4):
                    a_ = math.tau * k / 4
                    at = lying(Vector((r * 0.84 * math.cos(a_), r * 0.84 * math.sin(a_), 0.004)))
                    heads(t, [at], out, FORGED.shaded(1.2), 0.0095)


def smokebox(t: Train) -> None:
    """The smokebox, whose sides spread to the running plate like a bell, closed by a flat plate with a round door on two
    straps, its handwheel and lever, and the angle iron and the riveted gussets at its foot."""
    z, r = DRUM
    back, front = SMOKEBOX
    foot = [(0.92, PLATE[1] + 0.005), (0.8, 1.5), (0.715, 1.69), (r, 1.82)]
    flare = smooth(foot, 4)
    arch = [
        (r * math.cos(a), z + r * math.sin(a)) for a in (math.pi * k / 40 for k in range(1, 40))
    ]
    outline = [
        *flare[:-1],
        (r, z + 0.012),
        *arch,
        (-r, z + 0.012),
        *((-y, h) for y, h in flare[-2::-1]),
    ]
    t.loft(
        [[(x, y, h) for y, h in outline] for x in (back, (back + front) / 2, front - 0.012)], BLACK
    )
    t.sheet("front", swollen(outline, 0.004), (front - 0.012, front), FLAT, bevel=0.003)
    inside = swollen(outline, -0.022)
    with t.fine():
        for a, b, c, d in zip(outline, outline[1:], inside[1:], inside, strict=False):
            t.face([(front + 0.0012, *p) for p in (a, b, c, d)], BLACK.shaded(1.25), (1, 0, 0))
        spots = [
            (p.x, p.y)
            for p in strung([Vector((y, h, 0)) for y, h in swollen(outline, -0.02)[2:-2]], 0.12)
        ]
        heads(t, [(front, *p) for p in spots], (1, 0, 0), FLAT, 0.0095)
        for x in (back + 0.024, front - 0.036):
            line = [Vector((y, h, 0)) for y, h in outline]
            for p in strung(line, 0.085)[1:-1]:
                out = Vector(
                    (0, p.x, max(0.12, p.y - z) if abs(p.x) < r + 0.001 and p.y > z else 0.12)
                )
                heads(t, [(x, p.x, p.y)], out.normalized(), BLACK, 0.0095)

    t.box((front, front + 0.012), (-0.9, 0.9), (PLATE[1], PLATE[1] + 0.075), FLAT, 0.003)
    t.box((front, front + 0.07), (-0.9, 0.9), (PLATE[1], PLATE[1] + 0.012), FLAT, 0.003)
    with t.both_sides():
        gusset = [
            (0.53, 1.315),
            (0.655, 1.315),
            (0.655, 1.43),
            (0.62, 1.475),
            (0.555, 1.475),
            (0.53, 1.44),
        ]
        t.sheet("front", gusset, (front, front + 0.012), FLAT, bevel=0.003)
        t.box((front + 0.01, front + 0.022), (0.53, 0.655), (1.25, 1.33), FLAT, 0.003)
        with t.fine():
            rows = [(0.592 + 0.036 * k, h) for h in (1.27, 1.305) for k in (-1, 0, 1)]
            heads(t, [(front + 0.022, *p) for p in rows], (1, 0, 0), FLAT.shaded(1.1), 0.0135)
            rows = [(0.592 + 0.036 * k, h) for h in (1.375, 1.415) for k in (-1, 0, 1)] + [
                (0.575, 1.452),
                (0.61, 1.452),
            ]
            heads(t, [(front + 0.012, *p) for p in rows], (1, 0, 0), FLAT.shaded(1.1), 0.0135)
            for y in (0.12, 0.23, 0.34, 0.45, 0.72, 0.8):
                nut(t, (front + 0.012, y, PLATE[1] + 0.04), (1, 0, 0), FLAT.shaded(1.15), 0.0165)
                nut(
                    t,
                    (front + 0.045, y + 0.03, PLATE[1] + 0.012),
                    (0, 0, 1),
                    FLAT.shaded(1.15),
                    0.0145,
                )

    middle = 1.763
    at, ahead = (front, 0, middle), (9, 0, middle)
    t.turned(
        at, ahead, [(0, 0.488), (0.014, 0.486), (0.018, 0.48), (0.018, 0.455)], FLAT, 56, caps=False
    )
    door = [
        (0.01, 0.468),
        (0.034, 0.467),
        (0.043, 0.461),
        (0.045, 0.45),
        (0.046, 0.3),
        (0.047, 0.14),
        (0.047, 0.0),
    ]
    t.turned(at, ahead, door, FLAT, 56, caps=False)
    with t.fine():
        t.turned(at, ahead, [(0.0455, 0.44), (0.0462, 0.434)], SOOT, 56, caps=False)
        for p in around((front + 0.046, 0, middle), (1, 0, 0), 0.408, 8, 22.5):
            heads(t, [p], (1, 0, 0), FLAT.shaded(1.1), 0.013)
    y = 0.478
    t.tube((front + 0.055, y, 1.64), (front + 0.055, y, 2.085), 0.0145, FORGED, 12)
    for h in (1.965, 1.56):
        strap = [
            (0.165, h - 0.024),
            (0.44, h - 0.024),
            (0.44, h + 0.024),
            (0.165, h + 0.024),
            (0.15, h),
        ]
        t.sheet("front", strap, (front + 0.046, front + 0.06), FLAT, bevel=0.003)
        t.turned(
            (front + 0.055, y, h - 0.034),
            (front + 0.055, y, 9),
            [(0, 0.026), (0.068, 0.026)],
            FLAT,
            14,
        )
        t.box((front + 0.043, front + 0.067), (0.43, y), (h - 0.024, h + 0.024), FLAT, 0.004)
        with t.fine():
            spots = [(front + 0.06, b, h) for b in (0.19, 0.265, 0.345)]
            heads(t, spots, (1, 0, 0), FLAT.shaded(1.15), 0.0145)
    for h, high in ((2.075, 0.1), (1.665, 0.09)):
        t.box(
            (front, front + 0.02), (y - 0.026, y + 0.028), (h - high / 2, h + high / 2), FLAT, 0.004
        )
        t.turned(
            (front + 0.055, y, h - 0.03),
            (front + 0.055, y, 9),
            [(0, 0.024), (0.05, 0.024)],
            FLAT,
            14,
        )
        t.box(
            (front + 0.01, front + 0.055),
            (y - 0.016, y + 0.016),
            (h - 0.022, h + 0.012),
            FLAT,
            0.003,
        )
        with t.fine():
            heads(
                t,
                [(front + 0.02, y, h + 0.032), (front + 0.02, y, h - 0.034)],
                (1, 0, 0),
                FLAT.shaded(1.1),
                0.011,
            )

    hub = [
        (0.045, 0.045),
        (0.056, 0.043),
        (0.06, 0.03),
        (0.085, 0.027),
        (0.09, 0.019),
        (0.128, 0.019),
        (0.134, 0.012),
        (0.134, 0.0),
    ]
    t.turned(at, ahead, hub, GEAR, 20, caps=False)
    wheel = [
        Vector((front + 0.088, 0.108 * math.cos(a), middle + 0.108 * math.sin(a)))
        for a in turns(28)
    ]
    t.pipe(wheel, 0.0125, FORGED, 8, 0, closed=True)
    for k in range(4):
        a = math.radians(38 + 90 * k)
        bend = [(0.02, 0.0), (0.05, 0.012), (0.08, 0.01), (0.106, 0.0)]
        spoke = [
            (
                front + 0.094 - 0.008 * j,
                u * math.cos(a) - v * math.sin(a),
                middle + u * math.sin(a) + v * math.cos(a),
            )
            for j, (u, v) in enumerate(bend)
        ]
        t.pipe(curved(spoke, 2), 0.0085, FORGED, 8, 0)
    grip = [
        (front + 0.118, 0.012, middle + 0.01),
        (front + 0.122, -0.004, middle - 0.07),
        (front + 0.128, -0.018, middle - 0.2),
    ]
    t.pipe(curved(grip, 2), 0.0095, FORGED, 8, 0)
    t.turned(
        grip[-1],
        Vector(grip[-1]) + Vector((0.03, -0.075, -1)),
        [(-0.07, 0.0), (-0.066, 0.012), (-0.02, 0.0155), (0.0, 0.0)],
        FORGED,
        10,
        caps=False,
    )


def chimney(t: Train) -> None:
    """The tall chimney, drawn in above its foot and widening to a rounded rim, with a riveted seam up its front."""
    z, r = DRUM
    top = z + r
    base = [
        (0.004, 0.285),
        (0.008, 0.282),
        (0.03, 0.235),
        (0.055, 0.205),
        (0.09, 0.185),
        (0.13, 0.172),
    ]
    t.seated(CHIMNEY, (z, r), base, BLACK, 0.1, 40, caps=False)
    line = [
        (top + 0.13, 0.172),
        (top + 0.2, 0.158),
        (2.8, 0.1515),
        (3.0, 0.156),
        (3.25, 0.1685),
        (3.5, 0.1845),
    ]
    line += [
        (3.545, 0.188),
        (3.555, 0.196),
        (3.57, 0.199),
        (3.585, 0.196),
        (3.592, 0.188),
        (3.59, 0.176),
    ]
    line += [(3.5, 0.166), (3.3, 0.158), (3.2, 0.152)]
    t.turned((CHIMNEY, 0, 0), (CHIMNEY, 0, 1), line[:11], BLACK, 40, caps=False)
    t.turned((CHIMNEY, 0, 0), (CHIMNEY, 0, 1), line[10:], SOOT, 40, caps=False)
    t.turned((CHIMNEY, 0, 0), (CHIMNEY, 0, 1), [(3.21, 0.16), (3.21, 0.0)], SOOT, 24, caps=False)
    with t.fine():
        spots = around((CHIMNEY, 0, 0), (0, 0, 1), 0.255, 10, 18.0)
        for p in spots:
            drop = r - math.sqrt(max(0.0, r**2 - p.y**2))
            heads(
                t,
                [(p.x, p.y, top + 0.021 - drop * 0.8)],
                (0, p.y * 0.6, 1),
                BLACK.shaded(1.15),
                0.0145,
            )
        seam = [(h, w) for h, w in line[:6] if h > 2.6]
        for (a, ra), (b, rb) in pairwise(seam):
            strip = [
                (CHIMNEY - ra - 0.0018, 0.021, a),
                (CHIMNEY - rb - 0.0018, 0.021, b),
                (CHIMNEY - rb - 0.0018, -0.021, b),
            ]
            t.face([*strip, (CHIMNEY - ra - 0.0018, -0.021, a)], BLACK.shaded(1.15), (-1, 0, 0))
        for h in [2.68 + 0.095 * k for k in range(9)]:
            near = min(
                range(len(seam) - 1), key=lambda k: abs((seam[k][0] + seam[k + 1][0]) / 2 - h)
            )
            (a, ra), (b, rb) = seam[near], seam[near + 1]
            w = ra + (rb - ra) * min(1.0, max(0.0, (h - a) / (b - a)))
            heads(t, [(CHIMNEY - w - 0.0018, 0, h)], (-1, 0, 0), BLACK.shaded(1.2), 0.0085)


def domes(t: Train) -> None:
    """What stands along the boiler's top: the tall steam dome, the small one the sand is in, the low lid over the feed's
    valves and the safety valve before the cab with its spring beside it."""
    z, crown = BOILER[0], BOILER[0] + BARREL
    for x, r, knee, top, soft in (
        (DOME, 0.373, 3.352, 3.475, 0.13),
        (SANDBOX, 0.235, 2.9, 2.998, 0.085),
        (-0.215, 0.305, 2.545, 2.605, 0.07),
    ):
        foot = [
            (0.003, r + 0.034),
            (0.01, r + 0.03),
            (0.018, r + 0.012),
            (0.034, r + 0.003),
            (0.06, r),
        ]
        if x < 0:
            foot = [(0.002, r + 0.012), (0.006, r + 0.008), (0.012, r), (0.032, r)]
        t.seated(x, (z, BARREL), foot, BLACK, 0.06 if x > 0 else 0.03, 36, caps=False)
        low = crown + foot[-1][0]
        rows = [(low, r), (knee, r)]
        flat = r - soft
        for k in range(1, 6):
            a = math.pi / 2 * k / 5
            rows.append((knee + (top - knee) * 0.72 * math.sin(a), flat + soft * math.cos(a)))
        crest = knee + (top - knee) * 0.72
        rows += [
            (crest + (top - crest) * (1 - (1 - u) ** 2), flat * (1 - u)) for u in (0.4, 0.75, 1.0)
        ]
        t.turned((x, 0, 0), (x, 0, 1), rows, BLACK, 36, caps=False)
        with t.fine():
            if x == DOME:
                for s in (-1, 1):
                    w = r + 0.0014
                    strip = [
                        Vector((x + w * math.sin(b), s * w * math.cos(b), 0)) for b in (0.36, 0.39)
                    ]
                    low_, high_ = Vector((0, 0, crown + 0.07)), Vector((0, 0, knee))
                    t.face(
                        [strip[0] + low_, strip[1] + low_, strip[1] + high_, strip[0] + high_],
                        BLACK.shaded(0.6),
                        (0.36, s, 0),
                    )
                for k in range(16):
                    a = math.tau * (k + 0.5) / 16
                    p = Vector((x + (r + 0.017) * math.cos(a), (r + 0.017) * math.sin(a), 0))
                    drop = BARREL - math.sqrt(max(0.0, BARREL**2 - p.y**2))
                    heads(
                        t,
                        [(p.x, p.y, crown + 0.012 - drop * 0.86)],
                        (0.2 * math.cos(a), p.y * 1.2, 1),
                        BLACK.shaded(1.2),
                        0.0105,
                    )
            if x == SANDBOX:
                for turn, h in ((97, 2.835), (78, 2.745), (78, 2.71), (40, 2.75), (140, 2.75)):
                    for s in (-1, 1):
                        a = math.radians(turn)
                        way = Vector((math.cos(a), s * math.sin(a), 0))
                        heads(t, [Vector((x, 0, h)) + way * r], way, FORGED.shaded(1.2), 0.0125)
                lid = [
                    (top - 0.006, 0.105),
                    (top + 0.006, 0.104),
                    (top + 0.01, 0.098),
                    (top + 0.012, 0.0),
                ]
                t.turned((x, 0, 0), (x, 0, 1), lid, BLACK, 28, caps=False)
                t.pipe(
                    [
                        (x - 0.045, 0, top + 0.008),
                        (x - 0.04, 0, top + 0.045),
                        (x + 0.04, 0, top + 0.045),
                        (x + 0.045, 0, top + 0.008),
                    ],
                    0.008,
                    FORGED,
                    8,
                    0.02,
                )
            if x < 0:
                for k in range(3):
                    a = math.pi / 2 + (k - 1) * 0.5
                    for s in (-1, 1):
                        w = r + 0.0012
                        p, q = (
                            Vector((x + w * math.cos(b), s * w * math.sin(b), 0))
                            for b in (a - 0.006, a + 0.006)
                        )
                        t.face(
                            [
                                p + Vector((0, 0, crown - 0.02)),
                                q + Vector((0, 0, crown - 0.02)),
                                q + Vector((0, 0, knee)),
                                p + Vector((0, 0, knee)),
                            ],
                            BLACK.shaded(0.55),
                            (0, s, 0),
                        )
    pipe = [(-0.44, 0.11, 2.52), (-0.55, 0.13, 2.575), (-0.62, 0.145, 2.59)]
    t.pipe(pipe, 0.026, GEAR, 12, 0.05)
    with t.fine():
        t.turned(
            pipe[-1],
            Vector(pipe[-1]) + Vector((-1, 0.2, 0.2)),
            [(-0.01, 0.034), (0.03, 0.034), (0.032, 0.026), (0.04, 0.0)],
            GEAR,
            12,
            caps=False,
        )


def safety_valve(t: Train) -> None:
    """Her safety valve: a forked casting with a closed pillar on one arm and a pillar of open coils on the other, held down
    by two levers under a crossbar."""
    x, crown = -1.405, BOILER[0] + BARREL
    iron, pale = Paint((74, 70, 68), "iron"), Paint((96, 92, 88), "iron")
    t.seated(
        x,
        (BOILER[0], BARREL),
        [(0.004, 0.115), (0.024, 0.113), (0.03, 0.07), (0.06, 0.055), (0.061, 0.0)],
        iron,
        0.03,
        20,
        caps=False,
    )
    with t.fine():
        for p in around((x, 0, 0), (0, 0, 1), 0.092, 6, 30.0):
            drop = BARREL - math.sqrt(BARREL**2 - p.y**2)
            nut(t, (p.x, p.y, crown + 0.022 - drop), (0, 0, 1), FORGED, 0.0155)
    stem = [
        (-0.058, crown + 0.05),
        (0.058, crown + 0.05),
        (0.07, 2.62),
        (0.125, 2.7),
        (0.125, 2.74),
        (0.055, 2.74),
    ]
    stem += [
        (0.036, 2.7),
        (-0.036, 2.7),
        (-0.055, 2.74),
        (-0.125, 2.74),
        (-0.125, 2.7),
        (-0.07, 2.62),
    ]
    t.sheet(
        "front",
        smooth(stem[1:4], 3) + stem[4:9] + [stem[9]] + smooth([stem[10], stem[11], stem[0]], 3),
        (x - 0.042, x + 0.042),
        iron,
        bevel=0.012,
    )
    y = 0.088
    pillar = [
        (2.735, 0.036),
        (2.75, 0.036),
        (2.752, 0.05),
        (2.764, 0.05),
        (2.766, 0.036),
        (2.9, 0.036),
        (2.985, 0.034),
        (2.99, 0.042),
        (3.0, 0.042),
        (3.005, 0.03),
        (3.02, 0.018),
    ]
    t.turned((x, y, 0), (x, y, 1), pillar, pale, 18)
    t.tube((x, -y, 2.735), (x, -y, 3.09), 0.012, FORGED, 10)
    seat = [(2.735, 0.044), (2.75, 0.044), (2.752, 0.02)]
    t.turned((x, -y, 0), (x, -y, 1), seat, pale, 18)
    t.turned(
        (x, -y, 0),
        (x, -y, 1),
        [(3.0, 0.02), (3.004, 0.044), (3.018, 0.044), (3.022, 0.02)],
        pale,
        18,
    )
    t.turned((x, -y, 0), (x, -y, 1), [(2.75, 0.027), (3.005, 0.027)], SOOT, 10, caps=False)
    t.coil((x, -y, 2.752), (x, -y, 3.002), 0.037, 7, 0.0095, FORGED)
    t.tube((x, y, 3.0), (x, y, 3.15), 0.0125, FORGED, 10)
    t.box((x - 0.018, x + 0.018), (-0.15, 0.15), (3.088, 3.108), pale, 0.004)
    for s in (-1, 1):
        lever = [
            (x - 0.028, 3.115),
            (x + 0.012, 3.118),
            (x + 0.2, 3.1),
            (x + 0.205, 3.112),
            (x + 0.012, 3.142),
            (x - 0.028, 3.138),
        ]
        t.sheet("side", lever, (s * y - 0.0085, s * y + 0.0085), FORGED)
        with t.fine():
            nut(t, (x, s * y, 3.142), (0, 0, 1), FORGED, 0.018)
            t.tube((x, s * y, 3.142), (x, s * y, 3.19), 0.0085, FORGED, 8)
    t.tube((x, 0.0, 3.1), (x, 0.0, 3.27), 0.0085, FORGED, 8)
    t.box((x - 0.012, x + 0.012), (-y, y), (2.86, 2.875), pale, 0.003)


# Beside the boiler


def springs(t: Train) -> None:
    """The leaf springs of the front and the middle wheels, which stand over the running plate beside the boiler, and the
    beam between the two that shares out the load."""
    y0, y1 = 0.578, 0.655
    middle, iron = (y0 + y1) / 2, GEAR
    with t.both_sides():
        for x in (0.0815, 1.7705):
            leaf_spring(
                t,
                x,
                (y0, y1),
                1.517,
                0.51,
                (1.337, 1.499),
                Paint((66, 65, 67), "iron"),
                None,
                8,
                0.0135,
                FORGED,
                0.34,
                False,
                10,
            )
            post = [
                (0.0, 0.066),
                (0.016, 0.066),
                (0.02, 0.05),
                (0.034, 0.047),
                (0.036, 0.034),
                (0.066, 0.034),
                (0.07, 0.044),
                (0.099, 0.044),
            ]
            t.turned((x, middle, PLATE[1] - 0.002), (x, middle, 9), post, iron, 14)
            with t.fine():
                for u in (-0.05, 0.05):
                    nut(t, (x + u, middle, PLATE[1] + 0.014), (0, 0, 1), FORGED, 0.0145)
        links = ((-0.365, 1.291), (0.524, 1.369), (1.322, 1.393), (2.213, 1.284))
        for k, (x, eye) in enumerate(links):
            t.tube((x, middle, eye), (x, middle, 1.585), 0.0135, FORGED, 10)
            t.turned(
                (x, middle, 1.512),
                (x, middle, 9),
                [(0.0, 0.03), (0.012, 0.03), (0.016, 0.019), (0.062, 0.019)],
                FORGED,
                6,
            )
            with t.fine():
                t.turned(
                    (x, middle, 1.528),
                    (x, middle, 9),
                    [(0.0, 0.026), (0.022, 0.026), (0.024, 0.023), (0.044, 0.023)],
                    FORGED.shaded(1.15),
                    6,
                )
            t.turned(
                (x, y0 + 0.008, eye),
                (x, 9, eye),
                [(0, 0.027), (0.005, 0.03), (y1 - y0 - 0.022, 0.03), (y1 - y0 - 0.016, 0.026)],
                FORGED,
                14,
            )
            if k in (0, 3):
                for y in (y0 - 0.004, y1 - 0.016):
                    lug = [
                        (x - 0.035, PLATE[1]),
                        (x + 0.035, PLATE[1]),
                        (x + 0.026, eye),
                        (x + 0.013, eye + 0.026),
                        (x - 0.013, eye + 0.026),
                        (x - 0.026, eye),
                    ]
                    t.sheet("side", lug, (y, y + 0.016), iron)
                t.box(
                    (x - 0.05, x + 0.05),
                    (y0 - 0.012, y1 + 0.012),
                    (PLATE[1], PLATE[1] + 0.012),
                    iron,
                    0.003,
                )
                with t.fine():
                    nut(t, (x, y1, eye), (0, 1, 0), FORGED, 0.019)

        beam = [
            (0.494, 1.362),
            (0.51, 1.342),
            (0.558, 1.334),
            (1.307, 1.334),
            (1.345, 1.356),
            (1.36, 1.388),
        ]
        beam += [(1.346, 1.418), (1.3, 1.43)]
        beam += smooth(
            [(1.24, 1.445), (1.1, 1.471), (0.933, 1.482), (0.76, 1.466), (0.62, 1.434)], 3
        )
        beam += [(0.54, 1.403), (0.5, 1.388)]
        t.sheet("side", beam, (y0 + 0.012, y1 + 0.002), FLAT, bevel=0.005)
        t.turned(
            (0.933, y1, 1.399),
            (0.933, 9, 1.399),
            [(0, 0.047), (0.007, 0.047), (0.01, 0.043), (0.01, 0.0)],
            FORGED,
            20,
            caps=False,
        )
        for x, z in links[1:3]:
            t.turned(
                (x, y1, z),
                (x, 9, z),
                [(0, 0.034), (0.008, 0.034), (0.012, 0.028), (0.012, 0.0)],
                FORGED,
                16,
                caps=False,
            )
        with t.fine():
            for x, z in ((0.731, 1.384), (1.132, 1.395)):
                nut(t, (x, y1 + 0.002, z), (0, 1, 0), FORGED, 0.021)
        saddle = [
            (0.86, PLATE[1]),
            (1.0, PLATE[1]),
            (0.985, 1.317),
            (0.965, 1.37),
            (0.9, 1.37),
            (0.876, 1.317),
        ]
        t.sheet("side", saddle, (y0 - 0.02, y0 + 0.01), iron)
        t.box((0.874, 0.985), (y0 - 0.02, y1), (PLATE[1], 1.32), iron, 0.006)
        t.box((0.71, 0.786), (y0, y1 - 0.004), (PLATE[1], 1.305), iron, 0.006)


def tanks(t: Train) -> None:
    """The side tanks, rounded at their front corners and riveted along their edges, which run back as the lower sides of the
    cab with a narrow doorway in them, and the two tall filling pipes before them."""
    foot, high, half, r = PLATE[1], WAIST, TANK_Y, 0.13
    front, door0, door1 = TANK[1], -3.096, -2.68
    inner = 0.672
    corner = arc(front - r, half - r, r, 0, 90, 8)
    body = [(door1, inner), (front, inner), *corner, (-1.744, half), (door1, half)]
    behind = -3.567
    with t.both_sides():
        t.sheet("top", body, (foot, high), BLACK)
        lip = [(door1, inner), (front + 0.006, inner)]
        lip += arc(front - r, half - r, r + 0.007, 0, 90, 8) + [(door1, half + 0.007)]
        with t.fine():
            t.sheet("top", lip, (high - 0.022, high + 0.004), BLACK)
            t.sheet("top", lip, (foot, foot + 0.034), BLACK)
        rear = [(behind, foot), (door0, foot), (door0, high), (TANK[0], high)]
        t.sheet("side", rear, (half - 0.012, half), BLACK)
        with t.fine():
            t.box(
                (TANK[0] - 0.004, door0),
                (half - 0.02, half + 0.007),
                (high - 0.022, high + 0.004),
                BLACK,
                0.003,
            )
            t.box((behind, door0), (half - 0.02, half + 0.007), (foot, foot + 0.034), BLACK, 0.003)
        t.box((door0 - 0.02, door0), (half - 0.05, half), (foot, high), BLACK, 0.003)
        t.box(
            (door0, door1),
            (half - 0.09, half + 0.012),
            (foot, foot + 0.02),
            WORN.shaded(1.25),
            0.003,
        )
        with t.fine():
            row = [(p.x, half, high - 0.036) for p in spaced((-0.86, 0), (door1 + 0.03, 0), 0.098)]
            row += [(p.x, half, high - 0.036) for p in spaced((door0 - 0.03, 0), (-3.66, 0), 0.098)]
            for a in (18, 40, 62):
                spin = math.radians(a)
                way = (math.cos(spin), math.sin(spin), 0)
                heads(
                    t,
                    [(front - r + r * way[0], half - r + r * way[1], high - 0.036)],
                    way,
                    BLACK.shaded(1.15),
                    0.0095,
                )
            row += [(-2.052, half, p.x) for p in spaced((foot + 0.08, 0), (high - 0.08, 0), 0.098)]
            row += [
                (door0 - 0.05, half, p.x) for p in spaced((foot + 0.08, 0), (high - 0.08, 0), 0.098)
            ]
            for p in spaced((foot + 0.08, 0), (high - 0.08, 0), 0.098):
                slope = behind + (TANK[0] - behind) * (p.x - foot) / (high - foot)
                row.append((slope + 0.034, half, p.x))
            heads(t, row, (0, 1, 0), BLACK.shaded(1.15), 0.0095)
            t.lining(
                "left",
                half,
                [(-2.066, foot + 0.036), (-2.066, high - 0.024)],
                0.0035,
                SOOT,
                False,
                0.0008,
            )
            spots = [(front, b, high - 0.036) for b in (0.74, 0.85, 0.96)] + [
                (front, 0.7, c) for c in (1.4, 1.6, 1.8, 2.0)
            ]
            heads(t, spots, (1, 0, 0), BLACK.shaded(1.15), 0.0095)

        x, y = -0.525, 0.9
        pipe = [
            (0.0, 0.122),
            (0.012, 0.12),
            (0.016, 0.103),
            (0.03, 0.099),
            (1.045, 0.099),
            (1.05, 0.103),
        ]
        pipe += [
            (1.115, 0.118),
            (1.155, 0.124),
            (1.162, 0.127),
            (1.166, 0.124),
            (1.162, 0.114),
            (1.1, 0.11),
        ]
        t.turned((x, y, foot - 0.002), (x, y, 9), pipe, BLACK, 26, caps=False)
        t.turned(
            (x, y, foot),
            (x, y, 9),
            [(1.13, 0.114), (1.138, 0.09), (1.142, 0.0)],
            FLAT,
            26,
            caps=False,
        )
        t.box((front - 0.02, x - 0.06), (y - 0.05, y + 0.05), (1.28, 1.4), BLACK, 0.012)
        with t.fine():
            ring = [(1.05, 0.1045), (1.055, 0.1065), (1.066, 0.1085), (1.07, 0.107)]
            t.turned((x, y, foot), (x, y, 9), ring, BLACK.shaded(1.15), 26, caps=False)
            t.tube((x - 0.045, y, foot + 1.142), (x + 0.045, y, foot + 1.142), 0.008, FORGED, 8)
            for p in around((x, y, foot + 0.012), (0, 0, 1), 0.111, 6, 20.0):
                heads(t, [p], (0, 0, 1), BLACK.shaded(1.2), 0.0085)
            t.box((x - 0.018, x + 0.018), (y + 0.094, y + 0.108), (1.79, 1.85), BLACK, 0.003)
            nut(t, (x, y + 0.108, 1.82), (0, 1, 0), FORGED, 0.0125)

        with t.fine():
            for x_ in (-0.95, -1.35):
                t.turned(
                    (x_, 1.02, high),
                    (x_, 1.02, 9),
                    [(0.002, 0.034), (0.012, 0.034), (0.014, 0.02), (0.03, 0.018), (0.032, 0.0)],
                    GEAR,
                    12,
                    caps=False,
                )
            t.box((-1.72, -1.68), (0.75, 1.1), (high + 0.004, high + 0.02), BLACK, 0.003)


# The cab

ROOF_HALF = 1.235
FRONT_PANE = (0.805, 2.752, 0.252, 0.372)
"""The middle of an oval window in the cab's front, out from hers and up from the rails, and half its width and height."""
BACK_PANE = (0.82, 2.744, 0.252, 0.358)


def bow(y: float, under: float = 0.0) -> float:
    """How high the roof's top is so far out from the middle, or so much under it."""
    rise = CROWN - EAVE + 0.012
    bend = (ROOF_HALF**2 + rise**2) / (2 * rise)
    return CROWN - bend + math.sqrt(bend**2 - y * y) - under


def oval(y: float, z: float, a: float, b: float, grow: float = 0.0) -> Outline:
    """A window with straight sides and round ends."""
    ring = panel((-a - grow, a + grow), (-b - grow, b + grow), a + grow - 0.004, 6)(0.0)
    return [(y + u, z + v) for u, v in ring]


def _window(
    t: Train, x: float, way: int, y: float, pane: tuple[float, float, float, float], ajar: float
) -> None:
    """An oval window in a wall whose outer face is at x: an iron rim with a lug at its top and its foot, where the sash
    turns, and the sash in its cream frame, ajar by so many degrees."""
    _, z, a, b = pane
    t.sheet(
        "front",
        oval(y, z, a, b, 0.026),
        tuple(sorted((x, x + way * 0.011))),
        BLACK,
        [oval(y, z, a, b)],
    )
    with t.fine():
        for up in (z + b + 0.012, z - b - 0.012):
            t.turned(
                (x, y, up),
                (x + way, y, up),
                [(0.004, 0.025), (0.014, 0.024), (0.018, 0.016), (0.018, 0.0)],
                BLACK,
                12,
                caps=False,
            )
            nut(t, (x + way * 0.018, y, up), (way, 0, 0), FORGED, 0.0085)
        spots = []
        for k in range(12):
            turn = math.radians(15 + 30 * k)
            high = b - a if math.sin(turn) > 0 else a - b
            spots.append(
                (
                    x + way * 0.011,
                    y + (a + 0.013) * math.cos(turn),
                    z + high + (a + 0.013) * math.sin(turn),
                )
            )
        heads(t, spots, (way, 0, 0), BLACK.shaded(1.2), 0.0065)
    inner = x - way * 0.012
    with t.moved(inner, y, z, ajar):
        frame, hole = oval(0, 0, a - 0.016, b - 0.016), oval(0, 0, a - 0.048, b - 0.048)
        with t.faint(PANE.as_("paint"), 0.35):
            t.sheet("front", frame, (-0.011, 0.011), SASH, [hole])
        for s in (-1, 1):
            t.face([(s * 0.002, u, v) for u, v in hole], PANE, (s, 0, 0))
        with t.fine():
            for s in (-1, 1):
                t.tube((0, 0, s * (b - 0.018)), (0, 0, s * (b + 0.006)), 0.011, OLD_BRASS, 8)
                heads(
                    t,
                    [(s * 0.011, 0.0, v) for v in (b - 0.035, 0.035 - b)],
                    (s, 0, 0),
                    OLD_BRASS,
                    0.0065,
                )
            t.box((-0.02, 0.02), (a - 0.045, a - 0.026), (-0.03, 0.03), OLD_BRASS, 0.004)


def cab(t: Train) -> None:
    """The cab over her rear overhang: its sides with a round-cornered doorway, its front round the boiler and its back with
    their oval windows, the angle irons and rivets that hold them, all cream within over a brown dado."""
    back, front = CAB
    waist, w = WAIST, CAB_Y
    d0, d1, high, r = -3.283, -2.465, 3.206, 0.19
    door = [
        (d0, waist),
        *arc(d0 + r, high - r, r, 180, 90, 7),
        *arc(d1 - r, high - r, r, 90, 0, 7),
        (d1, waist),
    ]
    eave = bow(w, 0.01)
    side_ = [(back, waist), *door, (front, waist), (front, eave), (back, eave)]
    with t.both_sides():
        t.sheet("side", side_, (w - 0.009, w), BLACK)
        lined_ = [(min(front - 0.012, max(back + 0.012, x)), h) for x, h in side_]
        t.sheet("side", lined_, (w - 0.015, w - 0.0092), INSIDE)
        lip = ribbon(door, [0.021] * len(door))
        t.sheet("side", lip, (w - 0.018, w + 0.0085), Paint((104, 106, 112), "iron"), bevel=0.004)
        with t.fine():
            t.box(
                (back - 0.002, front + 0.002),
                (w - 0.002, TANK_Y),
                (waist - 0.004, waist + 0.005),
                BLACK,
            )
        t.box(
            (back - 0.002, front + 0.002),
            (w - 0.002, TANK_Y),
            (waist - 0.004, waist + 0.0035),
            DEEP.as_("matte"),
        )
        with t.fine():
            row = [(p.x, w, waist + 0.035) for p in spaced((back + 0.03, 0), (d0 - 0.05, 0), 0.098)]
            row += [
                (p.x, w, waist + 0.035) for p in spaced((d1 + 0.05, 0), (front - 0.03, 0), 0.098)
            ]
            for x in (back + 0.03, d0 - 0.13, d1 + 0.085, front - 0.03):
                row += [(x, w, p.x) for p in spaced((waist + 0.13, 0), (eave - 0.07, 0), 0.098)]
            row += [(p.x, w, eave - 0.03) for p in spaced((back + 0.1, 0), (front - 0.1, 0), 0.15)]
            heads(t, row, (0, 1, 0), BLACK.shaded(1.15), 0.0095)
        t.bar(
            [(back + 0.02, w - 0.03, eave - 0.03), (front - 0.02, w - 0.03, eave - 0.03)],
            0.05,
            0.03,
            INSIDE,
            (0, 1, 0),
        )
        t.box((front - 0.015, front), (0.6, 0.69), (PLATE[1], waist), BLACK)

    over = [(BARREL + 0.004) * math.cos(a) for a in (math.pi * k / 24 for k in range(25))]
    rise = [
        BOILER[0] + (BARREL + 0.004) * math.sin(a) for a in (math.pi * k / 24 for k in range(25))
    ]
    arch = [(y, z) for y, z in zip(over, rise, strict=True) if z > waist + 0.01]
    edge = math.sqrt((BARREL + 0.004) ** 2 - (waist - BOILER[0]) ** 2)
    top = [(w * (1 - k / 8), bow(w * (1 - k / 8), 0.009)) for k in range(17)]
    wall = [
        (-w, waist),
        (-edge, waist),
        *arch[::-1],
        (edge, waist),
        (w, waist),
        *top[:-1],
        (-w, bow(w, 0.009)),
    ]
    y, z, a, b = FRONT_PANE
    holes = [oval(s * y, z, a, b) for s in (-1, 1)]
    t.sheet("front", wall, (front - 0.009, front), BLACK, holes)
    trim = [(max(-w + 0.012, min(w - 0.012, y_)), h) for y_, h in wall]
    t.sheet("front", trim, (front - 0.015, front - 0.0092), INSIDE, holes)
    _window(t, front, 1, y, FRONT_PANE, 80.0)
    _window(t, front, 1, -y, FRONT_PANE, 0.0)
    y, z, a, b = BACK_PANE
    middle = panel((-0.27, 0.27), (2.388, 3.132), 0.1, 5)(0.0)
    holes = [oval(s * y, z, a, b) for s in (-1, 1)] + [middle]
    wall = [(-w, waist), (w, waist), *top[:-1], (-w, bow(w, 0.009))]
    t.sheet("front", wall, (back, back + 0.009), BLACK, holes)
    trim = [(max(-w + 0.012, min(w - 0.012, y_)), h) for y_, h in wall]
    t.sheet("front", trim, (back + 0.0092, back + 0.015), INSIDE, holes)
    _window(t, back, -1, y, BACK_PANE, -32.0)
    _window(t, back, -1, -y, BACK_PANE, 77.0)
    t.sheet("front", swollen(middle, 0.03), (back - 0.011, back), BLACK, [middle], bevel=0.003)
    t.face([(back + 0.004, u, v) for u, v in middle], PANE, (-1, 0, 0))
    t.face([(back + 0.0045, u, v) for u, v in middle], PANE, (1, 0, 0))

    foot = -3.567
    slope = Vector((back - foot, 0, waist - PLATE[1]))
    for lay, paint in ((0.0, BLACK), (0.011, DADO)):
        corners = [(foot + lay, -TANK_Y + 0.006, PLATE[1]), (foot + lay, TANK_Y - 0.006, PLATE[1])]
        corners += [(back + lay, TANK_Y - 0.006, waist), (back + lay, -TANK_Y + 0.006, waist)]
        t.face(corners, paint, (-1, 0, 0) if lay == 0 else (1, 0, 0))
    with t.fine():
        t.box(
            (back - 0.011, back + 0.02),
            (-TANK_Y, TANK_Y),
            (waist - 0.012, waist + 0.004),
            BLACK,
            0.003,
        )
    t.box(
        (foot - 0.012, foot + 0.01), (-TANK_Y, TANK_Y), (PLATE[1], PLATE[1] + 0.036), BLACK, 0.003
    )
    out = Vector((-slope.z, 0, slope.x)).normalized()
    with t.fine():
        row = [(back + 0.004, p.x, waist - 0.036) for p in spaced((-1.12, 0), (1.12, 0), 0.08)]
        for y in (-1.168, -0.4, 0.4, 1.168):
            for share in (k / 12 for k in range(1, 12)):
                row.append((foot + slope.x * share, y, PLATE[1] + slope.z * share))
        heads(t, row, out, BLACK.shaded(1.15), 0.0095)
        for x, way, posts in (
            (back, -1, (-1.125, -0.41, 0.41, 1.125)),
            (front, 1, (-1.125, -0.47, 0.47, 1.125)),
        ):
            row = [
                (x, p.x, bow(p.x, 0.062))
                for p in spaced((-1.12, 0), (1.12, 0), 0.08 if way < 0 else 0.11)
            ]
            for y in posts:
                low = waist + 0.13 if abs(y) > 0.45 or way < 0 else 2.55
                row += [(x, y, p.x) for p in spaced((low, 0), (bow(y, 0.12), 0), 0.098)]
            heads(t, row, (way, 0, 0), BLACK.shaded(1.15), 0.0095)
        t.sheet(
            "front",
            rect(-0.28, 0.22, 3.225, 3.315, 0.006, 1),
            (front, front + 0.004),
            BLACK.shaded(1.2),
        )
        heads(
            t,
            [(front + 0.004, b_, c) for b_ in (-0.26, 0.2) for c in (3.243, 3.297)],
            (1, 0, 0),
            BLACK,
            0.007,
        )

    rail = (back - 0.045, 2.272)
    with t.fine():
        t.tube((rail[0], -1.11, rail[1]), (rail[0], 1.13, rail[1]), 0.0145, BLACK.shaded(1.25), 12)
        for y in (-0.785, 0.01, 0.805):
            t.tube((back + 0.002, y, rail[1]), (rail[0], y, rail[1]), 0.012, BLACK, 10)
            t.ball((rail[0], y, rail[1]), 0.023, BLACK.shaded(1.15), 12)
            t.turned(
                (back, y, rail[1]),
                (-9, y, rail[1]),
                [(0, 0.026), (0.006, 0.024), (0.008, 0.013)],
                BLACK,
                12,
            )


def roof(t: Train) -> None:
    """The lightly arched roof over the cab, bent down at its eaves, with the bolts of its angle irons under both ends, two
    rain strips that end in hooks for a sheet, a round lid over its vent, the bell and the whistle."""
    x0, x1 = -3.722, -1.716
    ys = [ROOF_HALF * (1 - k / 10) for k in range(21)]
    upper = [(y, bow(y)) for y in ys]
    lower = [(y, bow(y, 0.012)) for y in ys[::-1]]
    t.sheet("front", upper + lower, (x0, x1), ROOF)
    with t.both_sides():
        t.box(
            (x0, x1),
            (ROOF_HALF - 0.008, ROOF_HALF + 0.004),
            (bow(ROOF_HALF) - 0.03, bow(ROOF_HALF)),
            ROOF.shaded(0.8),
            0.003,
        )
    liner = [(y * 0.92, bow(y * 0.92, 0.0125)) for y in ys]
    liner += [(y * 0.92, bow(y * 0.92, 0.018)) for y in ys[::-1]]
    t.sheet("front", liner, (CAB[0] + 0.012, CAB[1] - 0.012), INSIDE)
    for x, way in ((x0, -1), (x1, 1)):
        rim = [(y, bow(y, -0.002)) for y in ys] + [(y, bow(y, 0.026)) for y in ys[::-1]]
        t.sheet("front", rim, tuple(sorted((x, x - way * 0.008))), ROOF.shaded(0.75))
        with t.fine():
            for p in spaced((-1.1, 0), (1.1, 0), 0.146):
                nut(t, (x - way * 0.012, p.x, bow(p.x, 0.012)), (0, 0, -1), BLACK, 0.0115)
                heads(t, [(x - way * 0.03, p.x, bow(p.x))], (0, 0, 1), ROOF.shaded(0.9), 0.0115)
    for x in (-3.12, -2.4):
        band = [(y, bow(y, -0.004)) for y in ys] + [(y, bow(y, 0.004)) for y in ys[::-1]]
        with t.fine():
            t.sheet("front", band, (x - 0.03, x + 0.03), ROOF.shaded(0.88))
        for a, b in pairwise(ys):
            strip = [
                (u, y, bow(y, -0.002))
                for u, y in ((x - 0.03, a), (x + 0.03, a), (x + 0.03, b), (x - 0.03, b))
            ]
            t.face(strip, ROOF.shaded(0.88), (0, 0, 1))
        with t.fine():
            for p in spaced((-1.15, 0), (1.15, 0), 0.115):
                heads(t, [(x, p.x, bow(p.x, -0.004))], (0, 0, 1), ROOF, 0.0095)
    with t.both_sides():
        y = 0.955
        z = bow(y)
        with t.fine():
            t.box(
                (x0 + 0.03, x1 - 0.03),
                (y - 0.055, y + 0.055),
                (z - 0.014, z + 0.012),
                ROOF.shaded(0.8),
                0.003,
            )
        strip = [(x0 + 0.03, a, bow(a) + 0.003) for a in (y - 0.055, y + 0.055)]
        t.face(
            [*strip, *[(x1 - 0.03, b, c) for _, b, c in strip[::-1]]], ROOF.shaded(0.82), (0, 0, 1)
        )
        for x in (x0 + 0.03, x1 - 0.05):
            low = bow(0.88)
            hook = [
                (0.89, 0.002),
                (0.862, 0.008),
                (0.85, 0.032),
                (0.866, 0.055),
                (0.893, 0.063),
                (0.92, 0.06),
            ]
            with t.fine():
                t.pipe(
                    curved([(x, a, low + b) for a, b in hook], 2), 0.0095, ROOF.shaded(0.7), 7, 0
                )

    x, y = -2.485, -0.1
    vent = [
        (-0.02, 0.172),
        (0.012, 0.168),
        (0.018, 0.138),
        (0.05, 0.134),
        (0.052, 0.172),
        (0.066, 0.17),
        (0.092, 0.1),
        (0.1, 0.03),
        (0.101, 0.0),
    ]
    t.turned((x, y, bow(y)), (x, y, 9), vent, ROOF.shaded(0.94), 28, caps=False)
    with t.fine():
        for p in around((x, y, bow(y) + 0.013), (0, 0, 1), 0.153, 8):
            heads(t, [p], (0, 0, 1), ROOF, 0.0085)


def bell(t: Train) -> None:
    """The bell that steam rings as she crosses roads, over the front edge of the cab's roof, and her brass whistle beside it
    with the rod that pulls it down the cab's front."""
    x, y, low = -1.745, 0.476, 3.472
    iron = Paint((62, 62, 67), "iron")
    line = [
        (0.0, 0.1785),
        (0.006, 0.179),
        (0.022, 0.1755),
        (0.1, 0.166),
        (0.155, 0.157),
        (0.195, 0.1455),
        (0.23, 0.131),
    ]
    line += [
        (0.26, 0.11),
        (0.284, 0.08),
        (0.296, 0.052),
        (0.3, 0.046),
        (0.328, 0.042),
        (0.334, 0.03),
        (0.335, 0.0),
    ]
    t.turned((x, y, low), (x, y, 9), line, iron, 30, caps=False)
    t.turned(
        (x, y, low),
        (x, y, 9),
        [(0.0, 0.1785), (0.004, 0.168), (0.05, 0.158), (0.2, 0.11), (0.24, 0.0)],
        SOOT,
        24,
        caps=False,
    )
    head = low + 0.366
    t.ball((x + 0.03, y, head), 0.036, iron.shaded(0.8), 12)
    t.box(
        (x - 0.045, x + 0.03),
        (y - 0.022, y + 0.022),
        (head - 0.02, head + 0.022),
        iron.shaded(0.8),
        0.006,
    )
    arm = [
        (x - 0.02, y, head),
        (x - 0.135, y + 0.012, head - 0.002),
        (x - 0.19, y + 0.022, head - 0.03),
        (x - 0.2, y + 0.026, head - 0.13),
        (x - 0.206, y + 0.028, bow(y) - 0.002),
    ]
    t.pipe(curved(arm, 2), 0.0155, iron.shaded(0.75), 10, 0)
    t.turned(
        (arm[-1][0], arm[-1][1], bow(y) - 0.012),
        (arm[-1][0], arm[-1][1], 9),
        [(0, 0.05), (0.014, 0.05), (0.018, 0.026), (0.05, 0.023)],
        GEAR,
        14,
    )
    t.tube((x, y, low - 0.09), (x, y, low + 0.24), 0.02, GEAR, 12)
    t.box((x - 0.05, x + 0.07), (y - 0.06, y + 0.06), (bow(y) - 0.016, bow(y) + 0.012), GEAR, 0.005)
    with t.fine():
        for a, b in ((-0.035, -0.045), (-0.035, 0.045), (0.045, -0.045), (0.045, 0.045)):
            nut(t, (x + a, y + b, bow(y) + 0.012), (0, 0, 1), FORGED, 0.0115)
        t.turned(
            (x + 0.02, y - 0.07, low - 0.02),
            (x + 0.02, 9, low - 0.02),
            [(0, 0.022), (0.04, 0.022), (0.044, 0.012)],
            OLD_BRASS,
            10,
        )
    feed = [
        (x + 0.055, y - 0.03, low - 0.03),
        (x + 0.06, y - 0.05, 3.3),
        (x + 0.045, y - 0.02, 3.0),
        (x + 0.05, y + 0.03, 2.72),
    ]
    feed += [
        (x + 0.065, y + 0.1, 2.5),
        (x + 0.075, y + 0.1, 2.37),
        (x + 0.115, y + 0.02, 2.31),
        (x + 0.255, y - 0.12, 2.33),
    ]
    t.pipe(curved(feed, 2), 0.0135, PIPE.shaded(1.3), 9, 0)
    t.turned(
        (x + 0.185, y - 0.06, 2.335),
        (x + 1.185, y - 0.9, 2.2),
        [(0.0, 0.02), (0.03, 0.02), (0.034, 0.034), (0.08, 0.034)],
        GEAR,
        12,
    )
    with t.fine():
        drain = [
            (x + 0.05, y + 0.05, low - 0.05),
            (x + 0.045, y + 0.11, 3.2),
            (x + 0.044, y + 0.09, 2.95),
            (x + 0.044, y + 0.1, 2.6),
        ]
        t.pipe(curved(drain, 2), 0.0065, PIPE.shaded(1.3), 6, 0)
        for h, a in ((3.05, -0.024), (2.62, 0.055)):
            t.box(
                (x + 0.0, x + 0.065),
                (y + a - 0.022, y + a + 0.022),
                (h - 0.009, h + 0.009),
                GEAR,
                0.002,
            )

    x, y, z = -1.795, 0.08, bow(0.08)
    line = [
        (-0.01, 0.036),
        (0.012, 0.036),
        (0.014, 0.02),
        (0.05, 0.02),
        (0.054, 0.034),
        (0.082, 0.034),
        (0.086, 0.019),
        (0.1, 0.019),
    ]
    line += [
        (0.104, 0.036),
        (0.112, 0.037),
        (0.114, 0.026),
        (0.128, 0.026),
        (0.13, 0.035),
        (0.215, 0.035),
        (0.224, 0.026),
        (0.232, 0.013),
        (0.262, 0.012),
        (0.265, 0.0),
    ]
    t.turned((x, y, z), (x, y, 9), [(h * 1.13, r) for h, r in line], BRASS, 16)
    top = z + 0.292
    pull = [
        (x, y, top),
        (x + 0.03, y - 0.05, top + 0.05),
        (x + 0.075, y - 0.2, top + 0.085),
        (x + 0.1, y - 0.33, top + 0.02),
        (x + 0.105, y - 0.375, top - 0.1),
    ]
    pull += [(x + 0.105, y - 0.39, 3.2), (x + 0.095, y - 0.43, 2.56)]
    t.pipe(curved(pull, 3), 0.0072, FORGED, 7, 0)
    with t.fine():
        t.box((x + 0.05, x + 0.115), (y - 0.445, y - 0.415), (2.545, 2.575), GEAR, 0.004)


# Inside the cab


def inside(t: Train) -> None:
    """What the crew work with: the boarded floor, the end of the firebox with its doors, glasses, taps and valves, the
    regulator on the front wall under the steam gauge, the reversing lever on her right, the coal on her left, the brake
    lever with its weight, half doors that open inwards, a seat and the things that lie about."""
    x, low = BACKHEAD, 1.29
    t.boards(
        "top",
        (-3.556, x + 0.02),
        (-TANK_Y + 0.02, TANK_Y - 0.02),
        (PLATE[1], low),
        9,
        FLOOR,
        False,
        6,
        0.1,
        0.005,
        True,
    )

    z, r = BOILER[0], BARREL
    arch = [
        (-r, PLATE[1]),
        *((-r * math.cos(a), z + r * math.sin(a)) for a in (math.pi * k / 28 for k in range(29))),
        (r, PLATE[1]),
    ]
    plate = FLAT.shaded(1.05)
    t.loft(
        [
            [(x + 0.03, y, h) for y, h in arch],
            [(x + 0.008, y * 0.992, z + (h - z) * 0.992) for y, h in arch],
            [(x, y * 0.965, z + (h - z) * 0.965) for y, h in arch],
        ],
        plate,
    )
    with t.fine():
        rows = [
            (-0.572 * math.cos(math.radians(a)), z + 0.572 * math.sin(math.radians(a)))
            for a in range(6, 180, 12)
        ]
        rows += [(s * 0.572, h) for s in (-1, 1) for h in (1.36, 1.48, 1.6, 1.72)]
        rows += [(y, h) for y in (-0.4, -0.2, 0.2, 0.4) for h in (1.4, 1.52)]
        heads(t, [(x, y, h) for y, h in rows], (-1, 0, 0), plate.shaded(1.15), 0.0145)

    mouth = circle(0, 1.76, 0.185, 28)
    t.sheet(
        "front",
        [(y * 1.22, 1.76 + (h - 1.76) * 1.2) for y, h in mouth],
        (x - 0.02, x),
        GEAR,
        [mouth],
        bevel=0.004,
    )
    t.sheet("front", mouth, (x - 0.004, x - 0.002), FIRE)
    with t.fine():
        for k, colour in enumerate(((200, 76, 28), (230, 112, 36), (248, 150, 54), (255, 196, 96))):
            size = 0.94 - 0.17 * k
            glow = [
                (x - 0.005 - 0.0012 * k, size * y, 1.76 - 0.014 * k + size * (h - 1.76))
                for y, h in mouth
            ]
            t.face(glow, Paint(colour), (-1, 0, 0))
    for s, turn in ((-1, 62.0), (1, -20.0)):
        with t.moved(x - 0.024, s * 0.215, 1.76, turn):
            half = [
                (0.0, -0.2),
                *(
                    (-s * (0.02 + 0.19 * math.sin(a)), -0.2 * math.cos(a))
                    for a in (math.pi * k / 10 for k in range(1, 10))
                ),
                (0.0, 0.2),
            ]
            t.sheet("front", half, (-0.012, 0.004), GEAR.shaded(1.25), bevel=0.003)
            with t.fine():
                t.tube((-0.004, 0.0, -0.21), (-0.004, 0.0, 0.21), 0.012, WORN, 8)
                for up in (-0.11, 0.11):
                    t.bar([(-0.014, 0, up), (-0.014, -s * 0.15, up)], 0.03, 0.006, WORN, (0, 0, 1))
                t.pipe(
                    [
                        (-0.014, -s * 0.15, -0.03),
                        (-0.05, -s * 0.16, -0.03),
                        (-0.05, -s * 0.16, 0.05),
                        (-0.014, -s * 0.15, 0.05),
                    ],
                    0.007,
                    BRIGHT,
                    8,
                    0.02,
                )

    for y in (-0.33, 0.33):
        s = 1 if y > 0 else -1
        glass(t, (x, y, 1.96), s, 0.27, -1.0, low + 0.01)
        with t.fine():
            guard = [
                (x - 0.038, y - 0.03, 1.94),
                (x - 0.094, y - 0.03, 1.94),
                (x - 0.094, y - 0.03, 2.27),
                (x - 0.038, y - 0.03, 2.27),
            ]
            t.pipe(guard, 0.004, OLD_BRASS, 6, 0.02)
            t.pipe([(a, b + 0.06, c) for a, b, c in guard], 0.004, OLD_BRASS, 6, 0.02)
    for k, h in enumerate((1.98, 2.09, 2.2)):
        cock(t, (x, 0.12 + 0.05 * k, h), (-1, 0, 0), 1.0, OLD_BRASS)
    turret = (x - 0.05, 0.0, 2.4)
    t.tube((turret[0], -0.3, turret[2]), (turret[0], 0.3, turret[2]), 0.045, OLD_BRASS, 16)
    t.tube((x + 0.02, 0, turret[2]), (turret[0], 0, turret[2]), 0.05, OLD_BRASS, 14)
    for y in (-0.22, 0.16):
        valve(t, (turret[0] - 0.02, y, turret[2]), (-1, 0, 0.12), 0.052, 0.95, OLD_BRASS, IRON_RED)
    for s in (-1, 1):
        steam = [
            (turret[0], s * 0.3, turret[2]),
            (turret[0], s * 0.5, turret[2] - 0.02),
            (x + 0.04, s * 0.76, 2.42),
            (x + 0.12, s * 0.8, 2.3),
        ]
        t.pipe(steam, 0.02, COPPER, 10, 0.08)

    wall = CAB[1] - 0.0155
    dial(t, (wall, 0.06, 3.06), (-1, 0, 0), 0.085, OLD_BRASS, 26.0)
    dial(t, (wall, -0.17, 3.03), (-1, 0, 0), 0.062, OLD_BRASS, -58.0)
    with t.fine():
        t.pipe(
            [
                (wall - 0.03, 0.06, 2.98),
                (wall - 0.03, 0.06, 2.86),
                (wall - 0.05, 0.09, 2.7),
                (turret[0], 0.09, turret[2] + 0.03),
            ],
            0.0065,
            COPPER,
            8,
            0.05,
        )
        t.pipe(
            [
                (wall - 0.03, -0.17, 2.97),
                (wall - 0.03, -0.17, 2.9),
                (wall - 0.03, -0.3, 2.8),
                (wall - 0.03, -0.5, 2.6),
                (wall - 0.03, -0.72, 2.3),
            ],
            0.0065,
            COPPER,
            8,
            0.05,
        )
    at = (wall, -0.13, 2.68)
    gland = [
        (0, 0.1),
        (0.014, 0.098),
        (0.018, 0.075),
        (0.05, 0.07),
        (0.054, 0.048),
        (0.09, 0.045),
        (0.094, 0.028),
        (0.12, 0.027),
    ]
    t.turned(at, (-9, *at[1:]), gland, Paint((166, 158, 140), "iron"), 22)
    lever = [
        (at[0] - 0.108, at[1], at[2] + 0.06),
        (at[0] - 0.108, at[1], at[2]),
        (at[0] - 0.12, at[1] - 0.05, at[2] - 0.13),
        (at[0] - 0.13, at[1] - 0.11, at[2] - 0.29),
    ]
    t.pipe(curved(lever, 2), 0.0135, STEEL, 10, 0)
    t.turned(
        lever[-1],
        Vector(lever[-1]) + Vector((-0.02, -0.33, -1)),
        [(-0.12, 0.012), (-0.1, 0.019), (-0.03, 0.021), (0.0, 0.012)],
        IRON_RED,
        10,
    )
    with t.fine():
        for p in around((at[0] - 0.014, at[1], at[2]), (1, 0, 0), 0.086, 4, 45.0):
            nut(t, p, (-1, 0, 0), FORGED, 0.013)
        for a in range(-30, 41, 10):
            turn = math.radians(270 + a)
            p = Vector(
                (at[0] - 0.016, at[1] + 0.066 * math.cos(turn), at[2] + 0.066 * math.sin(turn))
            )
            t.box((p.x - 0.003, p.x), (p.y - 0.003, p.y + 0.003), (p.z - 0.003, p.z + 0.003), JET)

    y = -0.615
    foot = (-2.36, y, low)
    rack = arc(foot[0], low + 0.05, 0.62, 58, 122, 14)
    sector = rack + arc(foot[0], low + 0.05, 0.56, 122, 58, 14)
    for off in (-0.022, 0.022):
        t.sheet("side", sector, (y + off - 0.005, y + off + 0.005), GEAR.shaded(1.3), bevel=0.0015)
    for way in (-1, 1):
        a = math.radians(90 + way * 30)
        t.bar(
            [
                (foot[0] + way * 0.16, y, low),
                (foot[0] + 0.57 * math.cos(a), y, low + 0.05 + 0.57 * math.sin(a)),
            ],
            0.03,
            0.03,
            GEAR,
        )
    lean = math.radians(74)
    tip = Vector((foot[0] + 1.12 * math.cos(lean), y, low + 0.05 + 1.12 * math.sin(lean)))
    t.bar([(foot[0], y, low + 0.02), tip], 0.02, 0.04, FORGED.shaded(1.3), (0, 0, 1))
    way = (tip - Vector((foot[0], y, low + 0.05))).normalized()
    t.turned(
        tip - way * 0.03,
        tip + way,
        [(0, 0.015), (0.02, 0.02), (0.12, 0.021), (0.14, 0.014), (0.145, 0.0)],
        BRIGHT,
        12,
    )
    with t.fine():
        hand = Vector((-way.z, 0, way.x)) * 0.045
        t.tube(tip + hand - way * 0.02, tip + hand + way * 0.1, 0.008, BRIGHT, 8)
        t.tube(tip + hand - way * 0.02, tip + hand * 0.6 - way * 0.52, 0.006, FORGED, 6)
        for a in range(60, 121, 6):
            turn = math.radians(a)
            p = Vector((foot[0] + 0.622 * math.cos(turn), low + 0.05 + 0.622 * math.sin(turn)))
            t.box(
                (p.x - 0.006, p.x + 0.006), (y - 0.028, y + 0.028), (p.y - 0.006, p.y + 0.002), WORN
            )

    side_wall = 0.672
    top = WAIST
    for a, b, c in (
        ((-2.68, -2.66), (side_wall, TANK_Y - 0.05), 2.62),
        ((-2.68, CAB[1] - 0.016), (side_wall, side_wall + 0.014), 2.62),
    ):
        t.box(a, b, (top - 0.01, c), DADO.as_("paint"), 0.003)
    t.box(
        (-2.685, CAB[1] - 0.016), (side_wall - 0.006, side_wall + 0.02), (2.612, 2.632), WORN, 0.003
    )
    t.box((-2.685, -2.655), (side_wall, TANK_Y - 0.05), (2.612, 2.632), WORN, 0.003)

    def heap(u: float, v: float) -> float:
        rise = 0.33 * (1 - ((u + 2.2) / 0.62) ** 2 * 0.55) * (1 - ((v - 0.95) / 0.42) ** 2 * 0.5)
        return top + 0.02 + max(0.06, rise)

    t.coal(
        (-2.655, CAB[1] - 0.05), (side_wall + 0.018, 1.06), heap, 5, (0.07, 0.15), COAL, 0.85, 0.8
    )
    with t.fine():
        rng = random.Random(8)
        for _ in range(16):
            u, v = rng.uniform(-2.9, -2.3), rng.uniform(0.15, 0.62)
            t.ball((u, v, low + 0.01), rng.uniform(0.012, 0.028), COAL, 6, 0.8)

    pillar = (-3.44, 0.02)
    t.box(
        (pillar[0] - 0.06, pillar[0] + 0.06),
        (pillar[1] - 0.05, pillar[1] + 0.05),
        (low, 1.76),
        GEAR,
        0.008,
    )
    arm = [
        (pillar[0], pillar[1], 1.68),
        (pillar[0] + 0.03, pillar[1] + 0.22, 1.86),
        (pillar[0] + 0.05, pillar[1] + 0.44, 2.1),
    ]
    t.pipe(curved(arm, 2), 0.018, FORGED, 10, 0)
    t.ball((pillar[0] + 0.02, pillar[1] - 0.17, 1.6), 0.1, GEAR.shaded(1.15), 18)
    t.tube(
        (pillar[0] + 0.02, pillar[1] - 0.17, 1.6), (pillar[0], pillar[1], 1.68), 0.022, FORGED, 10
    )
    t.turned(
        arm[-1],
        Vector(arm[-1]) + Vector((0.02, 0.22, 0.24)),
        [(-0.16, 0.018), (-0.14, 0.024), (-0.02, 0.025), (0.0, 0.012)],
        IRON_RED,
        10,
    )
    with t.fine():
        t.turned(
            (pillar[0] + 0.06, pillar[1], 1.68),
            (9, pillar[1], 1.68),
            [(0, 0.045), (0.02, 0.045), (0.024, 0.02), (0.04, 0.018)],
            FORGED,
            14,
        )

    for s, turn in ((1, -98.0), (-1, 94.0)):
        with t.moved(-3.082, s * 1.165, 0, turn):
            leaf = [(0.0, 1.275), (0.4, 1.275), (0.4, 2.11), (0.36, 2.16), (0.0, 2.16)]
            t.sheet("side", leaf, (-0.007, 0.007), BLACK, bevel=0.002)
            for h in (1.36, 1.98):
                t.box((-0.012, 0.11), (-0.012, 0.012), (h - 0.022, h + 0.022), GEAR, 0.003)
            with t.fine():
                t.tube((0.0, 0.0, 1.27), (0.0, 0.0, 2.15), 0.0105, FORGED, 8)
                t.pipe(
                    [
                        (0.35, 0.012, 1.98),
                        (0.35, 0.045, 1.98),
                        (0.28, 0.045, 1.98),
                        (0.28, 0.012, 1.98),
                    ],
                    0.0065,
                    OLD_BRASS,
                    8,
                    0.015,
                )

    seat = (-3.36, -0.86)
    t.boards(
        "top",
        (seat[0] - 0.17, seat[0] + 0.17),
        (seat[1] - 0.2, seat[1] + 0.2),
        (1.83, 1.865),
        3,
        OAK,
        False,
        3,
        0.1,
        0.004,
        True,
    )
    for a in (-0.13, 0.13):
        t.box(
            (seat[0] + a - 0.02, seat[0] + a + 0.02),
            (seat[1] - 0.17, seat[1] - 0.13),
            (low, 1.835),
            OAK.shaded(0.8),
            0.004,
        )
        t.box(
            (seat[0] + a - 0.02, seat[0] + a + 0.02),
            (seat[1] + 0.13, seat[1] + 0.17),
            (low, 1.835),
            OAK.shaded(0.8),
            0.004,
        )
    with t.fine():
        oil_can(t, (-2.0, -0.88, top + 0.004), 1.25, OLD_BRASS, 40.0)
        oil_can(t, (-2.28, -0.98, top + 0.004), 0.9, COPPER, 150.0)
        t.box((-2.6, -2.42), (-1.08, -0.86), (top + 0.004, top + 0.05), DADO, 0.004)
        t.box((-2.57, -2.43), (-1.05, -0.9), (top + 0.05, top + 0.062), CREAM, 0.002)
        hand = (-1.92, -1.05, top + 0.004)
        t.turned(
            hand,
            (hand[0], hand[1], 9),
            [
                (0, 0.05),
                (0.02, 0.052),
                (0.03, 0.04),
                (0.13, 0.04),
                (0.14, 0.05),
                (0.17, 0.03),
                (0.2, 0.012),
                (0.202, 0),
            ],
            BLACK,
            14,
        )
        t.turned(
            (hand[0] - 0.036, hand[1], hand[2] + 0.08),
            (-9, hand[1], hand[2] + 0.08),
            [(0, 0.032), (0.008, 0.032), (0.01, 0.0)],
            LENS,
            12,
        )
        t.pipe(
            [
                (hand[0], hand[1] - 0.05, hand[2] + 0.13),
                (hand[0], hand[1] - 0.055, hand[2] + 0.26),
                (hand[0], hand[1] + 0.055, hand[2] + 0.26),
                (hand[0], hand[1] + 0.05, hand[2] + 0.13),
            ],
            0.004,
            GEAR,
            6,
            0.03,
        )
    shovel(t, (-2.76, 0.55, low), 12.0, 80.0)


def plates(t: Train) -> None:
    """Her number in white on plates bordered white, the maker's brass shield, and the small print of her weights and home."""
    y = TANK_Y
    u0, u1, h0, h1 = -1.935, -1.596, 1.742, 1.994
    middle = ((u0 + u1) / 2, (h0 + h1) / 2)
    with t.both_sides():
        t.box((u0, u1), (y, y + 0.006), (h0, h1), JET.towards(WHITE, 0.3))
        far = JET.towards(WHITE, 0.62)
        t.box((u0 + 0.052, u1 - 0.052), (y + 0.0055, y + 0.0066), (h0 + 0.05, h1 - 0.05), JET)
        for a, b in ((-0.062, -0.012), (0.012, 0.076)):
            t.box(
                (middle[0] - b, middle[0] - a),
                (y + 0.006, y + 0.0074),
                (h0 + 0.052, h1 - 0.052),
                far,
            )
        with t.fine():
            t.box((u0, u1), (y + 0.002, y + 0.009), (h0, h1), WHITE, 0.002)
            t.box((u0 + 0.017, u1 - 0.017), (y + 0.008, y + 0.0105), (h0 + 0.017, h1 - 0.017), JET)
        with t.fine():
            spots = [
                (a, y + 0.0105, b)
                for a in (u0 + 0.034, u1 - 0.034)
                for b in (h0 + 0.034, h1 - 0.034)
            ]
            heads(t, spots, (0, 1, 0), WHITE.shaded(0.9), 0.0065)
    shield = [
        (-0.5, 0.47),
        (-0.44, 0.5),
        (-0.4, 0.44),
        (-0.26, 0.44),
        (-0.14, 0.49),
        (0.0, 0.5),
        (0.14, 0.49),
        (0.26, 0.44),
        (0.4, 0.44),
        (0.44, 0.5),
        (0.5, 0.47),
    ]
    shield += [
        (0.48, 0.32),
        (0.475, -0.12),
        (0.5, -0.24),
        (0.45, -0.3),
        (0.38, -0.24),
        (0.26, -0.25),
        (0.2, -0.34),
        (0.15, -0.47),
        (0.0, -0.5),
    ]
    shield += [
        (-0.15, -0.47),
        (-0.2, -0.34),
        (-0.26, -0.25),
        (-0.38, -0.24),
        (-0.45, -0.3),
        (-0.5, -0.24),
        (-0.475, -0.12),
        (-0.48, 0.32),
    ]
    mark, wide, high = (-2.114, 2.573), 0.359, 0.268
    w = CAB_Y
    outline = [(mark[0] + a * wide, mark[1] + b * high) for a, b in shield]
    ground = Paint((44, 46, 58))
    with t.both_sides():
        t.sheet("side", swollen(outline, -0.002), (w, w + 0.0055), ground.towards(SHIELD, 0.3))
        with t.fine():
            t.sheet("side", outline, (w, w + 0.008), SHIELD, bevel=0.002)
            t.sheet("side", swollen(outline, -0.012), (w + 0.0075, w + 0.0092), ground)
        with t.fine():
            spots = [
                (mark[0] + a * wide, w + 0.0092, mark[1] + b * high)
                for a, b in ((-0.44, 0.41), (0.44, 0.41), (-0.44, -0.22), (0.44, -0.22))
            ]
            heads(t, spots, (0, 1, 0), SHIELD, 0.0085)
    for s, name in ((1, "left"), (-1, "right")):
        with t.fine():
            t.lettering(
                "16",
                name,
                s * (y + 0.0105),
                (middle[0], middle[1] + 0.017),
                0.142,
                WHITE,
                "narrow",
                0.165,
                None,
                0.002,
                bold=0.015,
            )
            t.lettering(
                "AHE",
                name,
                s * (y + 0.0105),
                (middle[0], h0 + 0.047),
                0.024,
                WHITE,
                "gill",
                0.07,
                None,
                0.0015,
            )
            on = s * (w + 0.0092)
            for words, up, tall, long in (
                ("HANOMAG", 0.052, 0.054, 0.27),
                ("HANNOVER-LINDEN", 0.006, 0.027, 0.27),
                ("F No 3653", -0.036, 0.029, 0.16),
                ("1901", -0.084, 0.034, 0.075),
            ):
                t.lettering(
                    words,
                    name,
                    on,
                    (mark[0], mark[1] + up),
                    tall,
                    SHIELD,
                    "narrow",
                    long,
                    None,
                    0.002,
                    bold=0.02,
                    curves=1,
                )
            for k, (words, long) in enumerate(
                (
                    ("Dienstgew. 29,1 t", 0.31),
                    ("Wasser      4,0 m³", 0.31),
                    ("Kohle        1,0 t", 0.29),
                )
            ):
                t.lettering(
                    words,
                    name,
                    s * y,
                    (-3.41, 2.06 - 0.058 * k),
                    0.034,
                    WHITE,
                    "gill",
                    long,
                    None,
                    0.0012,
                    curves=1,
                )
            t.lettering(
                "Lbf",
                name,
                s * y,
                (-2.205 if s > 0 else -2.392, 1.407),
                0.036,
                WHITE,
                "gill",
                0.066,
                None,
                0.0012,
                bold=0.02,
                curves=2,
            )
            for words, up in (("Almstedt-", 1.42), ("Segeste", 1.394)):
                t.lettering(
                    words,
                    name,
                    s * y,
                    (-2.33 if s > 0 else -2.265, up),
                    0.018,
                    WHITE,
                    "gill",
                    0.12 if up > 1.41 else 0.095,
                    None,
                    0.0012,
                    curves=1,
                )


# Pipes, rails and lamps


def off(z: float, out: float) -> float:
    """How far from her middle something lies that runs so high up along the boiler and so far out of its cladding."""
    return math.sqrt((BARREL + out) ** 2 - (z - BOILER[0]) ** 2)


def feed(t: Train) -> None:
    """The valve on each side that the water goes into the boiler by, with its wheel, the cross-handled cock under it and the
    drain, and the pipes to it: on her left out of the cab along the boiler, on her right straight down."""
    iron, x, y, z = Paint((78, 76, 76), "iron"), 2.1, 0.7, 1.881
    with t.both_sides():
        t.turned(
            (x - 0.01, 0.62, z - 0.013),
            (x - 0.01, 9, z - 0.013),
            [(0.0, 0.078), (0.022, 0.078), (0.026, 0.072), (0.028, 0.045), (0.08, 0.042)],
            iron,
            22,
            caps=False,
        )
        body = [
            (1.822, 0.056),
            (1.826, 0.06),
            (1.842, 0.06),
            (1.846, 0.046),
            (1.9, 0.046),
            (1.93, 0.048),
            (1.938, 0.044),
            (1.944, 0.03),
            (1.946, 0.0),
        ]
        t.turned((x, y, 0), (x, y, 1), body, iron, 20, caps=False)
        t.turned(
            (x, y, 0),
            (x, y, 1),
            [
                (1.765, 0.046),
                (1.768, 0.059),
                (1.79, 0.059),
                (1.793, 0.05),
                (1.812, 0.05),
                (1.814, 0.057),
                (1.822, 0.056),
            ],
            iron.shaded(1.15),
            20,
            caps=False,
        )
        t.pipe(
            curved(
                [
                    (x, y, 1.77),
                    (x, y, 1.73),
                    (x - 0.012, y, 1.7),
                    (x - 0.045, y - 0.004, 1.69),
                    (x - 0.09, y - 0.012, 1.698),
                ],
                3,
            ),
            0.038,
            iron,
            16,
            0,
        )
        t.turned(
            (x, y, z),
            (x - 0.02, 9, z),
            [(0.03, 0.036), (0.066, 0.034), (0.07, 0.027), (0.098, 0.026)],
            iron,
            14,
        )
        t.turned(
            (x, y, z),
            (x - 0.02, 9, z),
            [(0.096, 0.031), (0.126, 0.03), (0.13, 0.012), (0.186, 0.0095)],
            OLD_BRASS,
            6,
        )
        with t.fine():
            t.handwheel((x - 0.02, y + 0.185, z), (-0.02, 1, 0), 0.054, BRASS)
        cross = (x - 0.03, y + 0.03, 1.692)
        t.turned(
            cross,
            (cross[0] - 0.02, 9, cross[2]),
            [
                (0.0, 0.032),
                (0.03, 0.032),
                (0.034, 0.025),
                (0.06, 0.025),
                (0.064, 0.036),
                (0.1, 0.034),
                (0.104, 0.015),
                (0.112, 0.014),
            ],
            Paint((84, 78, 72), "iron"),
            12,
        )
        for way in (1, -1):
            root = Vector((cross[0] - 0.002, cross[1] + 0.082, cross[2]))
            arm = Vector((0.03 * way, 0.012, way)).normalized()
            t.turned(
                root + arm * 0.02,
                root + arm,
                [(0, 0.015), (0.03, 0.013), (0.1, 0.017), (0.104, 0.013)],
                Paint((92, 85, 78), "iron"),
                8,
            )
        with t.fine():
            for h in (1.834, 1.779):
                for p in around((x, y, h), (0, 0, 1), 0.0585, 6, 20.0):
                    way = (Vector((p.x, p.y, 0)) - Vector((x, y, 0))).normalized()
                    nut(t, p - way * 0.004, way, iron.shaded(1.2), 0.0135)
            nut(
                t,
                (cross[0] + 0.014, cross[1] - 0.01, cross[2] + 0.05),
                (0.2, 0.3, 1),
                iron.shaded(1.3),
                0.018,
            )
            t.turned(
                (x - 0.016, y - 0.002, 1.665),
                (x - 0.016, y - 0.002, 0),
                [
                    (0.0, 0.017),
                    (0.018, 0.017),
                    (0.02, 0.011),
                    (0.04, 0.011),
                    (0.042, 0.022),
                    (0.056, 0.022),
                    (0.058, 0.012),
                    (0.088, 0.011),
                ],
                iron.shaded(1.2),
                10,
            )
            t.tube(
                (x - 0.05, y - 0.002, 1.614),
                (x + 0.02, y - 0.002, 1.614),
                0.0125,
                iron.shaded(1.2),
                10,
            )
            t.bar(
                [(x - 0.046, y + 0.006, 1.614), (x - 0.05, y + 0.014, 1.53)],
                0.009,
                0.013,
                iron.shaded(1.3),
                (1, 0, 0),
            )
            way = [
                (2.0, off(2.31, 0.02), 2.31),
                (2.018, off(2.2, 0.03), 2.2),
                (2.038, off(2.02, 0.036), 2.02),
                (2.043, 0.672, 1.9),
                (2.046, 0.69, 1.8),
            ]
            t.pipe(curved(way, 3), 0.0062, PIPE, 8, 0)
            t.turned(
                (2.0, off(2.33, 0.0), 2.33),
                (2.01, 0.98, 1.95),
                [(-0.03, 0.013), (0.02, 0.013), (0.024, 0.017), (0.036, 0.017), (0.04, 0.0)],
                iron.shaded(1.3),
                10,
            )
            drain = [
                (x - 0.016, y - 0.002, 1.58),
                (x - 0.02, y + 0.004, 1.5),
                (x - 0.055, y + 0.02, 1.38),
                (x - 0.062, y + 0.02, PLATE[1] - 0.005),
            ]
            t.pipe(curved(drain, 3), 0.007, PIPE, 8, 0)

    joined = [(2.0, y - 0.018, 1.7)]
    line = [
        (1.572, 1.7),
        (1.231, 1.733),
        (0.891, 1.774),
        (0.553, 1.824),
        (0.215, 1.862),
        (0.047, 1.899),
        (-0.062, 1.945),
        (-0.138, 1.999),
    ]
    line += [
        (-0.205, 2.1),
        (-0.255, 2.184),
        (-0.31, 2.235),
        (-0.389, 2.259),
        (-0.7, 2.266),
        (-1.2, 2.272),
        (CAB[1] + 0.002, 2.275),
    ]
    upper = joined + [(1.78, off(1.692, 0.036), 1.692)] + [(a, off(b, 0.034), b) for a, b in line]
    with t.fine():
        t.pipe(curved(upper, 2), 0.0175, PIPE, 10, 0)
    low = [
        (-0.69, 1.852),
        (-0.417, 1.862),
        (-0.124, 1.838),
        (0.211, 1.83),
        (0.413, 1.805),
        (0.531, 1.772),
        (0.598, 1.697),
        (0.621, 1.596),
        (0.586, 1.462),
    ]
    lower = [(a, off(b, 0.031) + (0.02 if a > 0.55 else 0.0), b) for a, b in low] + [
        (0.56, 0.6, 1.36),
        (0.55, 0.62, PLATE[1] - 0.005),
    ]
    with t.fine():
        t.pipe(curved(lower, 2), 0.0175, PIPE, 10, 0)
    down = [
        (2.0, -(y - 0.018), 1.7),
        (1.93, -(y - 0.018), 1.692),
        (1.885, -(y - 0.01), 1.64),
        (1.875, -y, 1.5),
        (1.875, -(y + 0.005), PLATE[1] - 0.005),
    ]
    far_pipe(t, curved(down, 2), 0.0175)
    for s in (1, -1):
        t.turned(
            (2.03, s * (y - 0.012), 1.699),
            (0, s * (y - 0.012), 1.699),
            [(0.0, 0.03), (0.022, 0.03), (0.024, 0.023), (0.04, 0.022)],
            OLD_BRASS.shaded(0.85),
            6,
        )


def rails(t: Train) -> None:
    """The handrails along the boiler with the blower's pipe under the left one, the sand pipes from their box to the rails,
    the rod that opens the regulator, the grab irons at the cab's doorways with their curled tops, and the reversing rod on
    her right, a flat bar deepest at its middle."""
    y, z = 0.53, 2.373
    away = Vector((0, y, z - BOILER[0])).normalized()
    with t.both_sides():
        with t.fine():
            t.tube((-0.675, y, z), (1.936, y, z), 0.0165, PIPE, 12)
        for x in (1.936, 0.713, -0.52):
            foot = Vector((x, 0, BOILER[0])) + away * (BARREL - 0.002)
            head = Vector((x, y, z))
            with t.fine():
                t.turned(
                    foot,
                    head,
                    [(0, 0.024), (0.008, 0.023), (0.012, 0.013), (0.08, 0.011), (0.09, 0.02)],
                    BLACK.shaded(1.2),
                    10,
                )
                t.ball(head, 0.0265, BLACK.shaded(1.25), 11)
        run = [
            (0.773, 0.225, 2.585),
            (0.773, 0.27, 2.545),
            (0.771, 0.36, 2.468),
            (0.771, 0.491, 2.352),
            (0.77, 0.6, 2.17),
            (0.768, 0.672, 1.98),
            (0.766, 0.7, 1.801),
            (0.765, 0.73, 1.52),
            (0.764, 0.749, PLATE[1] + 0.03),
        ]
        with t.fine():
            t.pipe(curved(run, 2), 0.022, PIPE, 10, 0)
            t.turned(
                run[0],
                run[2],
                [(-0.02, 0.05), (0.006, 0.05), (0.01, 0.034), (0.03, 0.032)],
                GEAR,
                14,
            )
            t.turned(
                (0.7715, 0.33, 2.494), run[3], [(0, 0.031), (0.036, 0.031)], GEAR.shaded(1.2), 6
            )
        t.turned(
            (0.764, 0.749, PLATE[1]),
            (0.764, 0.749, 9),
            [(0, 0.045), (0.014, 0.044), (0.018, 0.029), (0.06, 0.028)],
            GEAR.shaded(1.15),
            14,
        )
        for x in (-3.192, -2.607):
            a = 1.235
            curl = [
                (0.0, 0.0, 2.244),
                (-0.03, 0.018, 2.268),
                (-0.046, 0.03, 2.33),
                (-0.034, 0.02, 2.388),
                (-0.002, 0.0, 2.41),
            ]
            bend = curved([(x + b, a + c, h) for b, c, h in curl], 2)
            with t.fine():
                t.pipe([Vector((x, a, 1.262)), *bend], 0.0145, PIPE, 10, 0)
                t.ball(bend[-1], 0.0165, PIPE, 8)
            t.turned(
                (x, a, PLATE[1] - 0.02),
                (x, a, 9),
                [(0, 0.024), (0.03, 0.024), (0.034, 0.0145)],
                GEAR,
                12,
            )
            with t.fine():
                t.turned(
                    (x, TANK_Y, 2.2),
                    (x, a, 2.2),
                    [(0, 0.022), (0.008, 0.021), (0.012, 0.012), (0.04, 0.011)],
                    GEAR,
                    10,
                )
                t.turned((x, a, 2.186), (x, a, 9), [(0, 0.0205), (0.028, 0.0205)], GEAR, 12)

    out = (0.486, 2.337)
    thin = [
        (2.47, 0.455, 2.27),
        (2.455, 0.475, 2.345),
        (2.36, 0.486, 2.345),
        (2.22, *out),
        (0.88, *out),
        (0.81, 0.466, 2.318),
        (0.73, 0.466, 2.318),
        (0.66, *out),
        (-0.5, *out),
        (CAB[1] + 0.002, 0.475, 2.345),
    ]
    with t.fine():
        t.pipe([Vector(p) for p in thin], 0.0105, PIPE, 10, 0.04)
    t.turned(
        (2.47, 0.453, 2.262),
        (2.47, 0.7, 2.9),
        [(0.0, 0.034), (0.024, 0.034), (0.028, 0.02), (0.05, 0.019)],
        GEAR,
        14,
    )

    y, z = -0.1, 2.712
    with t.fine():
        t.tube((1.36, y, z), (CAB[1], y, z - 0.012), 0.0165, PIPE, 12)
    t.turned(
        (1.375, y, z),
        (0, y, z),
        [
            (0, 0.06),
            (0.02, 0.06),
            (0.024, 0.04),
            (0.07, 0.038),
            (0.075, 0.05),
            (0.095, 0.05),
            (0.1, 0.03),
            (0.14, 0.028),
        ],
        GEAR,
        16,
    )
    t.turned(
        (-1.49, y, z - 0.01),
        (-9, y, z - 0.01),
        [(0, 0.03), (0.01, 0.036), (0.06, 0.036), (0.07, 0.03)],
        GEAR,
        16,
    )
    t.turned(
        (CAB[1], y, z - 0.012),
        (0, y, z - 0.012),
        [(0, 0.055), (0.012, 0.055), (0.016, 0.036), (0.05, 0.034)],
        GEAR,
        16,
    )
    t.tube((-0.523, y, 2.585), (-0.523, y, z), 0.011, GEAR.shaded(1.2), 10)
    t.turned(
        (-0.545, y, z - 0.005),
        (0, y, z - 0.005),
        [(0, 0.026), (0.044, 0.026)],
        GEAR.shaded(1.2),
        14,
    )
    with t.fine():
        t.turned(
            (-0.523, y, 2.578),
            (-0.523, y, 9),
            [(0, 0.028), (0.014, 0.028), (0.018, 0.014)],
            GEAR,
            12,
        )

    y = -0.651
    ends = ((-2.228, 1.905), (LIFTER[0] - 0.045, 1.728))
    along = Vector((ends[1][0] - ends[0][0], ends[1][1] - ends[0][1]))
    line = []
    for k in range(13):
        u = k / 12
        line.append(
            (
                ends[0][0] + along.x * u,
                ends[0][1] + along.y * u,
                0.019 + 0.023 * math.sin(math.pi * u) ** 0.8,
            )
        )
    belly = [(a, b + c) for a, b, c in line] + [(a, b - c) for a, b, c in line[::-1]]
    t.sheet("side", belly, (y - 0.0075, y + 0.0075), GEAR.shaded(1.35), bevel=0.003)
    for a, b in ends:
        t.turned((a, y - 0.016, b), (a, 9, b), [(0, 0.036), (0.032, 0.036)], GEAR.shaded(1.2), 18)
        with t.fine():
            nut(t, (a, y - 0.016, b), (0, -1, 0), FORGED, 0.021)
    arm = [
        (LIFTER[0] - 0.042, LIFTER[1]),
        (LIFTER[0] - 0.074, 1.728),
        (LIFTER[0] - 0.045, 1.757),
        (LIFTER[0] - 0.016, 1.728),
        (LIFTER[0] + 0.042, LIFTER[1]),
    ]
    for lay in (y - 0.027, y + 0.027):
        t.sheet("side", arm, (lay - 0.009, lay + 0.009), GEAR.shaded(1.1), bevel=0.002)
    t.turned(
        (LIFTER[0], y - 0.05, LIFTER[1]),
        (LIFTER[0], 9, LIFTER[1]),
        [(0, 0.055), (0.1, 0.055)],
        GEAR,
        20,
    )
    # A rod along her right side to a cock before the dome, as the works' photograph of a sister has it.
    y, z = -0.44, 2.462
    seat = BOILER[0] + math.sqrt(BARREL**2 - y * y)
    with t.fine():
        t.tube((CAB[1], y, z), (1.67, y, z), 0.0095, PIPE, 8)
    t.turned(
        (1.7, y, seat - 0.02),
        (1.7, y, 9),
        [
            (0, 0.036),
            (0.03, 0.036),
            (0.034, 0.02),
            (0.1, 0.021),
            (0.106, 0.03),
            (0.13, 0.032),
            (0.176, 0.03),
            (0.18, 0.018),
            (0.196, 0.016),
        ],
        OLD_BRASS,
        14,
    )
    t.tube((1.665, y, z), (1.735, y, z), 0.016, OLD_BRASS, 12)
    with t.fine():
        for x in (0.3, -1.1):
            foot = Vector((x, y, seat))
            t.tube(foot, (x, y, z), 0.007, GEAR, 8)
            t.ball((x, y, z), 0.0165, GEAR.shaded(1.2), 10)


def lamp(
    t: Train, at: Point, way: int, r: float, long: float, foot: float, mouth: float = 1.0
) -> None:
    """One of her lamps looking forwards (way 1) or back, a black drum with its middle at `at` and its front there: a hinged
    ring round a wide cream cone with the glass deep in it, a lid with a wire handle on top, and so long a foot under it. A
    small `mouth` sits on a cone of its own."""
    x, y, z = at
    behind = (x - way, y, z)
    o = r * mouth
    body = [
        (0.034, o * 1.0),
        (0.034 + (r - o) * 1.1, r * 0.97),
        (long - 0.022, r * 0.97),
        (long - 0.006, r * 0.91),
        (long, r * 0.8),
        (long + 0.004, 0.0),
    ]
    t.turned(at, behind, body if mouth < 1 else body[1:], BLACK, 22, caps=False)
    t.turned(
        at,
        behind,
        [(0.001, o * 0.95), (0.002, o * 1.035), (0.012, o * 1.045), (0.036, o * 1.0)],
        BLACK.shaded(1.15),
        22,
        caps=False,
    )
    t.turned(
        at,
        behind,
        [(0.055, o * 0.62), (0.0011, o * 0.95)],
        CREAM.towards(WHITE, 0.6),
        22,
        caps=False,
    )
    t.turned(at, behind, [(0.041, 0.0), (0.044, o * 0.3), (0.055, o * 0.62)], LENS, 22, caps=False)
    with t.fine():
        for a in (0.05, long * 0.63):
            if mouth == 1 or a > 0.06:
                t.turned(
                    at,
                    behind,
                    [(a - 0.007, r * 0.975), (a, r * 1.004), (a + 0.007, r * 0.975)],
                    BLACK,
                    22,
                    caps=False,
                )
        t.turned(at, behind, [(0.0525, o * 0.57), (0.056, o * 0.62)], BLACK, 22, caps=False)
        t.turned(
            at,
            behind,
            [(0.0375, 0.0), (0.038, o * 0.1), (0.0405, o * 0.17)],
            Paint((255, 226, 168)),
            12,
            caps=False,
        )
        for s in (-1, 1):
            t.box(
                tuple(sorted((x - way * 0.004, x - way * 0.06))),
                (y + s * o * 1.03 - 0.009, y + s * o * 1.03 + 0.009),
                (z - 0.022, z + 0.022),
                BLACK.shaded(1.2),
                0.003,
            )
            heads(t, [(x - way * 0.018, y + s * (o * 1.03 + 0.009), z)], (0, s, 0), FORGED, 0.0085)
        a = x - way * long * 0.36
        crest = z + r * 0.94
        t.turned(
            (a, y, crest),
            (a, y, 9),
            [(0, 0.055), (0.012, 0.055), (0.014, 0.047), (0.028, 0.03), (0.031, 0.0)],
            BLACK.shaded(1.15),
            14,
            caps=False,
        )
        wire = [
            (a, y - 0.062, crest - 0.004),
            (a, y - 0.064, crest + 0.04),
            (a, y - 0.03, crest + 0.064),
            (a, y + 0.03, crest + 0.064),
            (a, y + 0.064, crest + 0.04),
            (a, y + 0.062, crest - 0.004),
        ]
        t.pipe(curved(wire, 2), 0.0036, FORGED, 5, 0)
    mid, half = x - way * long * 0.52, long * 0.22
    top = z - r * 0.85
    ring = [(half, 0.062), (half, -0.062), (-half, -0.062), (-half, 0.062)]
    steps = (
        (top + 0.02, 1.0),
        (top - 0.03, 1.0),
        (top - 0.034, 0.78),
        (foot + 0.035, 0.92),
        (foot + 0.03, 1.25),
        (foot, 1.3),
    )
    t.loft([[(mid + a * k, y + b * k, h) for a, b in ring] for h, k in steps], GEAR)
    with t.fine():
        for a in (-1, 1):
            for b in (-1, 1):
                nut(
                    t,
                    (mid + a * half * 1.08, y + b * 0.069, foot + 0.031),
                    (0, 0, 1),
                    FORGED,
                    0.0115,
                )


def lamps(t: Train) -> None:
    """Three lamps at each end, two over the buffers and one high up: before the chimney on a shelf, and behind the cab's roof
    on a bracket."""
    for s in (-1, 1):
        lamp(t, (3.725, s * 0.904, 1.516), 1, 0.15, 0.3, PLATE[1])
        lamp(t, (-3.875, s * 0.88, 1.5), -1, 0.122, 0.2, PLATE[1], 0.74)
    lamp(t, (3.165, -0.17, 2.69), 1, 0.14, 0.3, 2.497)
    shelf = DRUM[0] + DRUM[1]
    t.box((2.86, 3.13), (-0.3, -0.04), (shelf + 0.004, shelf + 0.016), GEAR, 0.003)
    t.box(
        (SMOKEBOX[1] - 0.002, SMOKEBOX[1] + 0.012),
        (-0.27, -0.07),
        (shelf - 0.09, shelf + 0.008),
        GEAR,
        0.003,
    )
    with t.fine():
        for y in (-0.235, -0.105):
            nut(t, (SMOKEBOX[1] + 0.012, y, shelf - 0.055), (1, 0, 0), FORGED, 0.0145)
            gusset = [
                (SMOKEBOX[1], shelf + 0.006),
                (SMOKEBOX[1] + 0.1, shelf + 0.006),
                (SMOKEBOX[1], shelf - 0.075),
            ]
            t.sheet("side", gusset, (y + 0.04, y + 0.048), GEAR)
    lamp(t, (-3.945, -0.03, 3.484), -1, 0.122, 0.2, 3.346, 0.74)
    x = CAB[0]
    t.box((x - 0.215, x - 0.03), (-0.1, 0.04), (3.334, 3.347), GEAR, 0.003)
    t.bar(
        [(x - 0.012, -0.03, 3.17), (x - 0.03, -0.03, 3.28), (x - 0.1, -0.03, 3.34)],
        0.05,
        0.02,
        GEAR,
        (0.7, 0, 0.7),
    )
    t.box((x - 0.016, x), (-0.09, 0.03), (3.152, 3.185), GEAR, 0.003)
    with t.fine():
        for y in (-0.07, 0.01):
            nut(t, (x - 0.016, y, 3.168), (-1, 0, 0), FORGED, 0.0125)
        t.turned(
            (x - 0.011, 0.0, 2.372),
            (-9, 0.0, 2.372),
            [(0, 0.013), (0.012, 0.01), (0.022, 0.02), (0.034, 0.02), (0.042, 0.0)],
            BLACK.shaded(1.2),
            12,
            caps=False,
        )


def engine() -> Train:
    t = Train()
    frames(t)
    motion_plates(t)
    wheels(t)
    brakes(t)
    below_the_cab(t)
    running_plate(t)
    front_end(t)
    rear_end(t)
    cylinders(t)
    rods(t)
    valve_gear(t)
    boiler(t)
    smokebox(t)
    chimney(t)
    domes(t)
    safety_valve(t)
    springs(t)
    tanks(t)
    cab(t)
    roof(t)
    bell(t)
    inside(t)
    plates(t)
    feed(t)
    rails(t)
    lamps(t)
    t.grime(0.25, 1.0, soot=0.12, chimney=CHIMNEY)
    t.drop_hidden(20.0)
    return t


if "eng_prussian_t3" in REST[1:] or len(REST) < 2:
    engine().save("eng_prussian_t3")
