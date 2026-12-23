"""The Lehigh Valley's "Consolidation", No. 63, of 1866 with her tender: the engine every 2-8-0 after her is named for,
painted and mounted as those that followed her looked, black with a silver smokebox and a maroon roof on her cab.

Shapes, sizes and colours are the old game's drawing's (`LehighConsolidation` and `LehighTender` in `trains.py`), which
the user chose. What that drawing left out is from her builder's photograph, such as the pump worked off her last wheels,
and from Baldwin's Consolidations of the 1880s kept at Golden and Strasburg. x is forward from each vehicle's middle, y to
its left and z up from the rails.
"""

import math
import random
import sys
from collections.abc import Sequence
from itertools import pairwise, product
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_kit import (
    COAL,
    COPPER,
    REST,
    STEEL,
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
    joint,
    leaf_spring,
    lined,
    nut,
    oil_can,
    only_afar,
    panel,
    side,
    valve,
)

BLACK = Paint((44, 45, 50), "gloss")
FLAT = Paint((44, 45, 50))
DEEP = Paint((26, 26, 30))
LIGHT = Paint((56, 57, 63))
SOOTY = Paint((47, 46, 48), "matte")
SOOT = Paint((20, 19, 19), "matte")
GEAR = Paint((33, 32, 35), "iron")
FORGED = Paint((56, 56, 61), "iron")
SILVER = Paint((174, 178, 186))
ROOF = Paint((98, 23, 35), "matte")
PLATE = Paint((64, 64, 68), "matte")
WHITE = Paint((232, 228, 216))
VERMILION = Paint((206, 62, 36))
BRASS = Paint((250, 194, 92), "metal")
"""Brighter than the kit's: standing upright it mirrors the ground."""
PIPE = Paint((206, 130, 88), "metal")
MOTION = Paint((184, 184, 174))
TREAD = Paint((134, 128, 120), "iron")
TYRE = Paint((112, 110, 106), "iron")
GREEN = Paint((98, 122, 98), "matte")
CREAM = Paint((226, 218, 196), "matte")
FLOORING = Paint((112, 82, 54), "matte")
OAKEN = Paint((116, 72, 40))
CUSHION = Paint((58, 44, 38), "matte")
WINDOW = Paint((104, 118, 128), "window")
CORD = Paint((172, 162, 142), "matte")
HOSE = Paint((38, 36, 36), "matte")
LENS = Paint((236, 226, 176), "glass")

DRIVERS = (1.498, 0.135, -1.228, -2.592)
DRIVER_R = 0.604
MAIN = DRIVERS[2]
PONY, PONY_R = 3.601, 0.366
THROW, CRANK = 0.302, 58.0
CYLINDER = (1.01, 0.629, 0.302)
"""How far out a cylinder's middle is, how high and how big round."""
ENDS = (2.212, 3.226)
WRIST = 1.636
"""Where the crosshead's pin stands on the right side, whose crank is `CRANK` up from straight ahead."""
SPOKES = 14
BARREL = (1.74, 0.72)
"""How high the boiler's middle is and how big round, ahead of the slope up to the firebox."""
WAIST = (1.826, 0.778)
SLOPE = (-1.152, -1.544)
SMOKEBOX = (2.788, 4.6)
SHELL = 0.734
BACKHEAD = -3.95
BOARDS = 1.457
BOARD_OUT = 1.083
CAB = (-4.838, -2.719)
CAB_OUT = 1.152
DECK = 1.089
BEAM = (4.631, 4.838)


def _boiler(x: float) -> tuple[float, float]:
    """The boiler's middle and radius at x."""
    share = min(1.0, max(0.0, (SLOPE[0] - x) / (SLOPE[0] - SLOPE[1])))
    return tuple(a + (b - a) * share for a, b in zip(BARREL, WAIST, strict=True))


def _on_boiler(x: float, turn: float, out: float = 0.0) -> Vector:
    """A point on the boiler, `turn` degrees from its top down to the left."""
    z, r = (BARREL[0], SHELL) if x > SMOKEBOX[0] else _boiler(x)
    a = math.radians(turn)
    return Vector((x, (r + out) * math.sin(a), z + (r + out) * math.cos(a)))


def _away(x: float, turn: float) -> Vector:
    """The way out of the boiler there."""
    return _on_boiler(x, turn, 1.0) - _on_boiler(x, turn)


# The engine


def frames(t: Train) -> None:
    """The bar frames inside the wheels with a pedestal round each driving box, the springs over them and the levers that
    share the load from wheel to wheel, and the firebox with its ashpans between the frames."""
    out = (0.5, 0.58)
    with t.both_sides():
        t.box((-4.6, 2.3), out, (0.95, 1.045), GEAR, 0.008)
        t.box((2.2, 4.66), (0.44, 0.52), (0.87, 0.96), GEAR, 0.008)
        t.box((2.05, 4.66), (0.44, 0.52), (0.52, 0.6), GEAR, 0.008)
        t.bar([(1.75, 0.54, 0.44), (2.06, 0.5, 0.56)], 0.08, 0.08, GEAR)
        for x in DRIVERS:
            for a, b in ((-0.25, -0.155), (0.155, 0.25)):
                t.box((x + a, x + b), out, (0.42, 0.96), GEAR, 0.006)
            t.box((x - 0.31, x + 0.31), (0.49, 0.59), (0.335, 0.42), GEAR, 0.006)
            t.box((x - 0.15, x + 0.15), (0.46, 0.63), (0.43, 0.84), FORGED, 0.008)
            t.box((x - 0.06, x + 0.06), (0.49, 0.59), (0.84, 1.11), FORGED, 0.006)
            t.bolts([(x + a, 0.54, 0.335) for a in (-0.2, 0.2)], (0, 0, -1), FORGED, 0.022)
        for ahead, behind in pairwise(DRIVERS):
            t.box((behind + 0.25, ahead - 0.25), out, (0.44, 0.52), GEAR, 0.006)
        for x in DRIVERS:
            leaf_spring(t, x, (0.5, 0.58), 1.262, 0.4, (1.1, 1.225), FORGED, leaves=8, leaf=0.012)
        for ahead, behind in pairwise(DRIVERS):
            middle, half = (ahead + behind) / 2, (ahead - behind) / 2 - 0.4
            lever = [
                (-half - 0.05, 1.1),
                (-half + 0.03, 1.085),
                (-0.05, 1.065),
                (0.05, 1.065),
                (half - 0.03, 1.085),
                (half + 0.05, 1.1),
                (half + 0.05, 1.145),
                (0.06, 1.185),
                (-0.06, 1.185),
                (-half - 0.05, 1.145),
            ]
            t.sheet(
                "side", [(middle + u, v) for u, v in lever], (0.515, 0.565), FORGED, bevel=0.006
            )
            t.box((middle - 0.045, middle + 0.045), (0.495, 0.585), (1.03, 1.15), GEAR, 0.008)
            nut(t, (middle, 0.585, 1.125), (0, 1, 0), FORGED, 0.026)
            for way in (-1, 1):
                at = middle + way * half
                t.box((at - 0.016, at + 0.016), (0.525, 0.555), (1.06, 1.3), GEAR)
                with t.fine():
                    t.box((at - 0.035, at + 0.035), (0.51, 0.57), (1.285, 1.305), FORGED, 0.003)
                    t.box((at - 0.035, at + 0.035), (0.51, 0.57), (1.055, 1.072), FORGED, 0.003)
        for at in (DRIVERS[0] + 0.4, DRIVERS[-1] - 0.4):
            t.box((at - 0.016, at + 0.016), (0.525, 0.555), (1.0, 1.3), GEAR)

    half = 0.465
    for a, b, low in ((-3.93, -1.9, 0.86), (-1.9, -1.86, 1.0)):
        t.box((a, b), (-half, half), (low, 1.4), GEAR.shaded(1.15))
    for a, b in ((-3.85, -2.78), (-2.4, -1.95)):
        rows = [
            [(a, -y, z), (b, -y, z), (b, y, z), (a, y, z)]
            for y, z in ((half, 0.87), (half - 0.01, 0.66), (0.33, 0.36))
        ]
        rows[-1] = [(x + (0.12 if x == a else -0.12), y, z) for x, y, z in rows[-1]]
        t.loft(rows, SOOTY.shaded(0.8))
    with t.fine(), t.both_sides():
        spots = [
            (x.x, half, z) for x in spaced((-3.85, 0), (-1.95, 0), 0.12) for z in (0.94, 1.06, 1.18)
        ]
        heads(t, spots, (0, 1, 0), GEAR.shaded(1.3), 0.012)
        row = [(x.x, half, 0.885) for x in spaced((-3.9, 0), (-1.93, 0), 0.07)]
        heads(t, row, (0, 1, 0), GEAR.shaded(1.3))
    for x, deep in ((2.0, 0.09), (0.82, 0.08), (-0.55, 0.08), (-4.2, 0.09)):
        t.box((x - deep / 2, x + deep / 2), (-0.5, 0.5), (0.9, 1.03), GEAR, 0.006)
    t.box((CAB[0] + 0.02, -4.56), (-0.6, 0.6), (0.74, 1.09), GEAR, 0.01)
    with t.fine():
        for y in (-0.42, 0.42):
            for z in (0.82, 1.0):
                nut(t, (CAB[0] + 0.02, y, z), (-1, 0, 0), FORGED, 0.03)


def pony(t: Train) -> None:
    """The truck that leads her: one pair of plate wheels in a frame that swings on a long radius bar, its spring and the
    lever that shares its load with the first drivers."""

    def hub() -> None:
        with t.fine():
            for r in (0.13, 0.225):
                bead = [(0.0, r + 0.012), (0.008, r), (0.0, r - 0.012)]
                t.turned((0, 0.088, 0), (0, 9, 0), bead, BLACK.shaded(1.25), 30, caps=False)

    t.wheels(PONY, PONY_R, BLACK, 0, TREAD, TYRE, boss=0.1, sides=40, dress=hub)
    _white_ring(t, PONY, PONY_R, 0.287, 0.301)
    with t.both_sides():
        t.box((PONY - 0.44, PONY + 0.44), (0.5, 0.58), (0.44, 0.52), GEAR, 0.008)
        t.box((PONY - 0.1, PONY + 0.1), (0.47, 0.62), (0.24, 0.48), FORGED, 0.008)
        for a in (-0.15, 0.11):
            t.box((PONY + a, PONY + a + 0.04), (0.5, 0.58), (0.18, 0.45), GEAR)
        t.box((PONY - 0.17, PONY + 0.17), (0.51, 0.57), (0.15, 0.19), GEAR)
        t.bar([(PONY - 0.4, 0.5, 0.48), (2.5, 0.12, 0.42), (2.1, 0.05, 0.42)], 0.07, 0.05, GEAR)
        with t.fine():
            spots = [(PONY + a, 0.58, 0.48) for a in (-0.4, -0.25, 0.25, 0.4)]
            t.bolts(spots, (0, 1, 0), FORGED, 0.018)
    for x in (PONY - 0.42, PONY + 0.42):
        t.box((x - 0.035, x + 0.035), (-0.5, 0.5), (0.45, 0.52), GEAR, 0.006)
    t.box((PONY - 0.2, PONY + 0.2), (-0.5, 0.5), (0.5, 0.58), GEAR, 0.01)
    drum = [(0.0, 0.2), (0.06, 0.2), (0.07, 0.13), (0.36, 0.12)]
    t.turned((PONY, 0, 0.56), (PONY, 0, 9), drum, FORGED, 24)
    t.bar([(PONY, 0, 0.8), (2.6, 0, 0.86), (2.02, 0, 0.98)], 0.07, 0.11, GEAR)
    t.tube((2.1, -0.09, 0.42), (2.1, 0.09, 0.42), 0.045, FORGED, 14)
    t.box((2.04, 2.16), (-0.44, 0.44), (0.46, 0.56), GEAR, 0.008)


def _white_ring(t: Train, x: float, r: float, low: float, high: float) -> None:
    """The white line round the rim of a pair of wheels, r their radius."""
    with t.both_sides(), t.faint(BLACK, 0.55):
        line = [(0.0012, high), (0.0012, low)]
        t.turned((x, 0.795, r), (x, 9, r), line, WHITE, 48, caps=False)


def _balance(t: Train) -> None:
    """The lead let in between a driver's spokes across from its crank, each piece lined white, in the wheel's own
    places: see `Train.wheels`."""
    step = 360.0 / SPOKES
    for k in (-1.5, -0.5, 0.5, 1.5):
        turn = 180.0 + k * step
        shape: Outline = []
        for reach, order in ((0.29, (-1, 1)), (0.475, (1, -1))):
            half = step / 2 - math.degrees(math.asin(0.017 / reach))
            turns = [
                turn + order[0] * half + (order[1] - order[0]) * half * i / 3 for i in range(4)
            ]
            shape += [
                (reach * math.cos(math.radians(a)), reach * math.sin(math.radians(a)))
                for a in turns
            ]
        t.sheet("side", shape, (0.03, 0.108), BLACK)
        with t.fine():
            middle = Vector((sum(p[0] for p in shape) / 8, sum(p[1] for p in shape) / 8))
            inner = [Vector(p).lerp(middle, 0.1) for p in shape]
            t.lining("left", 0.108, inner, 0.0075, WHITE)


def drivers(t: Train) -> dict[float, dict[int, tuple[float, float]]]:
    """The eight small drivers, black and lined white. Gives back where each axle's crank pins are."""

    def dress() -> None:
        cap = [(0.14, 0.155), (0.148, 0.15), (0.15, 0.142), (0.15, 0.098), (0.165, 0.09)]
        t.turned((0, 0, 0), (0, 1, 0), [*cap, (0.168, 0.0)], BLACK, 26, caps=False)
        with t.fine():
            ring = [(0.1512, 0.144), (0.1512, 0.133)]
            t.turned((0, 0, 0), (0, 1, 0), ring, WHITE, 32, caps=False)
            for a in range(20, 341, 40):
                at = (0.115 * math.cos(math.radians(a)), 0.158, 0.115 * math.sin(math.radians(a)))
                t.bolts([at], (0, 1, 0), FORGED, 0.0095)
        _balance(t)

    pins = {}
    for x in DRIVERS:
        pins[x] = t.wheels(
            x,
            DRIVER_R,
            BLACK,
            SPOKES,
            TREAD,
            TYRE,
            (0.062, 0.043),
            0.15,
            THROW,
            CRANK,
            pin=0.215 if x == MAIN else 0.13,
            sides=44,
            skew=180.0 / SPOKES,
            dress=dress,
        )
        _white_ring(t, x, DRIVER_R, 0.513, 0.529)
    return pins


def _strap(
    t: Train,
    at: float,
    way: int,
    y: tuple[float, float],
    size: tuple[float, float, float] = (0.1, 0.17, 0.085),
) -> None:
    """A rod's end, laid level about its pin at `at`: the strap round its brasses with its key, its two bolts and an oil
    cup. `way` is where the rod goes from it and `size` how far it reaches past the pin, along the rod, and up."""
    past, along, half = size
    u0, u1 = sorted((at - way * past, at + way * along))
    t.sheet("side", rect(u0, u1, -half, half, 0.014, 2), y, MOTION, bevel=0.007)
    middle = sum(y) / 2
    with t.fine():
        key = at + way * 0.072
        t.box(
            (key - 0.008, key + 0.008),
            (middle - 0.017, middle + 0.017),
            (-half - 0.035, half + 0.04),
            MOTION.shaded(0.8),
            0.003,
        )
        t.box((at - 0.053, at + 0.053), (y[0] - 0.004, y[1] + 0.003), (-0.056, 0.056), BRASS, 0.005)
        for u in (along - 0.055, along - 0.018):
            for up in (-1, 1):
                t.bolts([(at + way * u, middle, up * half)], (0, 0, up), MOTION.shaded(0.85), 0.014)
        cup(t, (at, middle, half), 1.1)


def rods(t: Train, pins: dict[float, dict[int, tuple[float, float]]]) -> None:
    """The motion outside her wheels: the coupling rods in three lengths, the connecting rods to the third pair, the
    crossheads in their guides, and the small cranks that work her pumps."""
    out, high, _ = CYLINDER
    inner, big = (0.897, 0.943), (0.984, 1.036)
    main = pins[MAIN][-1]
    reach = math.hypot(WRIST - main[0], main[1] - high)
    for s in (-1, 1):
        crank = Vector((pins[MAIN][s][0], 0.0, pins[MAIN][s][1]))
        wrist = Vector((crank.x + math.sqrt(reach**2 - (crank.z - high) ** 2), 0.0, high))
        with side(t, s):
            for ahead, behind in pairwise(DRIVERS):
                a, b = pins[behind][s], pins[ahead][s]
                run = b[0] - a[0]
                with t.moved(a[0], 0.0, a[1]):
                    belly = [(0.1, -0.036), (run / 2, -0.043), (run - 0.1, -0.036)]
                    shank = [*belly, *[(u, -v) for u, v in belly[::-1]]]
                    t.sheet("side", shank, (0.902, 0.938), MOTION, bevel=0.006)
            for k, x in enumerate(DRIVERS):
                with t.moved(pins[x][s][0], 0.0, pins[x][s][1]):
                    way = 1 if k > 1 else -1
                    if k in (1, 2):
                        t.sheet(
                            "side",
                            rect(-0.17, 0.17, -0.083, 0.083, 0.014, 2),
                            inner,
                            MOTION,
                            bevel=0.007,
                        )
                        with t.fine():
                            knuckle = 0.235 * (1 if k == 1 else -1)
                            t.turned(
                                (knuckle, 0.89, 0),
                                (knuckle, 9, 0),
                                [(0.0, 0.055), (0.058, 0.055), (0.062, 0.03), (0.068, 0.03)],
                                MOTION,
                                20,
                            )
                            for u in (-0.105, 0.105):
                                t.box(
                                    (u - 0.008, u + 0.008),
                                    (0.905, 0.935),
                                    (-0.12, 0.125),
                                    MOTION.shaded(0.8),
                                    0.003,
                                )
                            t.box((-0.053, 0.053), (0.893, 0.947), (-0.056, 0.056), BRASS, 0.005)
                            cup(t, (0.0, 0.92, 0.083), 1.0)
                    else:
                        _strap(t, 0.0, way, inner)
                    if x != MAIN:
                        cap = [(0.0, 0.05), (0.012, 0.05), (0.016, 0.043), (0.018, 0.028)]
                        cap += [(0.036, 0.028), (0.04, 0.022)]
                        t.turned((0, 0.945, 0), (0, 9, 0), cap, STEEL, 16)

            lean = math.degrees(math.atan2(crank.z - wrist.z, wrist.x - crank.x))
            with t.moved(crank.x, 0.0, crank.z, lean, "Y"):
                shank = [(0.15, -0.05), (reach - 0.1, -0.036), (reach - 0.1, 0.036), (0.15, 0.05)]
                t.sheet("side", shank, (0.989, 1.031), MOTION, bevel=0.007)
                _strap(t, 0.0, 1, big, (0.115, 0.2, 0.1))
                _strap(t, reach, -1, (0.984, 1.036), (0.055, 0.14, 0.052))
                cap = [(0.0, 0.055), (0.012, 0.055), (0.017, 0.047), (0.019, 0.03)]
                t.turned((0, 1.036, 0), (0, 9, 0), [*cap, (0.036, 0.03)], STEEL, 18)

            x, z = wrist.x, high
            for y in ((0.948, 0.978), (1.042, 1.098)):
                shoe = [(-0.19, -0.14), (0.2, -0.14), (0.2, 0.14), (-0.19, 0.14)]
                t.sheet("side", [(x + u, z + v) for u, v in shoe], y, MOTION, bevel=0.008)
            for low, top in ((-0.145, -0.105), (0.105, 0.145)):
                t.box((x - 0.19, x + 0.2), (0.96, 1.06), (z + low, z + top), MOTION, 0.004)
            t.box((x + 0.07, x + 0.2), (0.95, 1.07), (z - 0.11, z + 0.11), MOTION, 0.008)
            t.tube((x, 0.94, z), (x, 1.106, z), 0.036, STEEL, 16)
            with t.fine():
                nut(t, (x, 1.1, z), (0, 1, 0), MOTION, 0.034)
                for u, v in product((-0.15, 0.16), (-0.1, 0.1)):
                    nut(t, (x + u, 1.098, z + v), (0, 1, 0), MOTION, 0.016)
                t.box((x + 0.1, x + 0.116), (0.99, 1.03), (z - 0.16, z + 0.16), MOTION.shaded(0.8))
                gland = [(0.0, 0.055), (0.035, 0.05), (0.04, 0.034)]
                t.turned((x + 0.2, out, z), (9, out, z), gland, MOTION, 16)
                for u in (-0.12, 0.13):
                    cup(t, (x + u, 1.01, z + 0.19), 0.9)
            t.tube((x + 0.15, out, z), (ENDS[0], out, z), 0.026, STEEL, 14)

            _pump(t, pins[DRIVERS[-1]][s], s)

    with t.both_sides():
        for z0, z1 in ((high - 0.192, high - 0.147), (high + 0.147, high + 0.19)):
            t.box((1.07, ENDS[0]), (0.957, 1.063), (z0, z1), MOTION, 0.006)
        with t.fine():
            for x in (1.103, ENDS[0] - 0.035):
                for up, z in ((1, high + 0.19), (-1, high - 0.192)):
                    spots = [(x, y, z) for y in (0.982, 1.038)]
                    t.bolts(spots, (0, 0, up), MOTION.shaded(0.85), 0.018)
        for x in (1.36, 1.98):
            cup(t, (x, 1.01, high + 0.19), 0.9)
        t.box((ENDS[0] - 0.075, ENDS[0] - 0.005), (0.95, 1.07), (high - 0.2, high + 0.2), MOTION)

        yoke = [(0.5, 0.96), (0.56, 1.2), (0.9, 1.24), (1.1, 1.24), (1.12, 1.2)]
        yoke += [(1.12, 0.44), (1.09, 0.41), (0.93, 0.41), (0.9, 0.46), (0.9, 0.86), (0.6, 0.9)]
        window, slot = rect(0.957, 1.063, high - 0.147, high + 0.147), rect(0.96, 1.04, 1.03, 1.15)
        t.sheet("front", yoke, (1.077, 1.129), GEAR, [window, slot], bevel=0.006)
        with t.fine():
            for y, z in ((0.62, 1.1), (0.74, 1.13), (1.1, 1.2), (1.1, 0.9), (1.1, 0.46)):
                nut(t, (1.129, y, z), (1, 0, 0), FORGED, 0.017)
                t.bolts([(1.077, y, z)], (-1, 0, 0), FORGED, 0.017)
        t.box((1.06, 1.15), (0.62, 0.72), (1.2, 1.385), GEAR, 0.006)


def _pump(t: Train, pin: tuple[float, float], s: int) -> None:
    """The pump that feeds her boiler, as on the engine of 1866: a brass barrel under the cab whose plunger the last
    wheels work by a small crank set on their pin."""
    x, z = DRIVERS[-1], DRIVER_R
    turn = math.radians(CRANK + (0.0 if s < 0 else 90.0) - 58.0)
    small = (x + 0.12 * math.cos(turn), z + 0.12 * math.sin(turn))
    y = 1.012
    way = (Vector(pin) - Vector(small)).normalized()
    across = Vector((-way.y, way.x))
    outline = []
    for at, r, first in ((Vector(pin), 0.052, -1), (Vector(small), 0.04, 1)):
        for k in range(9):
            a = math.radians(-90 + 180 * k / 8)
            go = way * math.cos(a) * -first + across * math.sin(a) * -first
            outline.append(tuple(at + go * r))
    t.sheet("side", outline, (0.963, 0.992), MOTION, bevel=0.005)
    t.tube((*_at(small, 0.99),), (*_at(small, 1.045),), 0.026, STEEL, 12)
    nut(t, _at(small, 1.036), (0, 1, 0), STEEL, 0.02)
    back = -3.4
    low = z
    with t.fine():
        t.turned(_at(small, 0.994), _at(small, 9), [(0.0, 0.045), (0.036, 0.045)], MOTION, 18)
    lean = Vector((back - small[0], 0, low - small[1]))
    t.tube(_at(small, y), (small[0] + lean.x, y, small[1] + lean.z), 0.019, STEEL, 12)
    barrel = [(0.0, 0.03), (0.005, 0.058), (0.05, 0.058), (0.055, 0.042), (0.1, 0.042)]
    barrel += [(0.105, 0.062), (0.125, 0.062), (0.13, 0.05), (0.56, 0.05), (0.565, 0.062)]
    barrel += [(0.585, 0.062), (0.6, 0.045), (0.66, 0.04), (0.67, 0.0)]
    t.turned((back, y, low), (back - 9, y, low), barrel, BRASS, 24, caps=False)
    with t.fine():
        for u in (0.02, 0.115):
            spots = around((back - u, y, low), (-1, 0, 0), 0.05, 4, 45.0)
            t.bolts(spots, (-1, 0, 0), FORGED, 0.009)
    x = back - 0.35
    chest = [(-0.19, 0.03), (-0.185, 0.05), (-0.16, 0.05), (-0.15, 0.036), (0.13, 0.036)]
    chest += [(0.14, 0.055), (0.165, 0.055), (0.17, 0.04), (0.2, 0.04)]
    t.turned((x, y, low), (x, y, 9), chest, BRASS, 20)
    pot = [(0.2, 0.04), (0.21, 0.065), (0.24, 0.078), (0.38, 0.078), (0.42, 0.06), (0.44, 0.02)]
    t.turned((x, y, low), (x, y, 9), [*pot, (0.445, 0.0)], BRASS, 22, caps=False)
    t.box((x - 0.05, x + 0.05), (0.56, y - 0.03), (low + 0.02, low + 0.09), GEAR, 0.006)
    t.box((x - 0.05, x + 0.05), (0.54, 0.6), (low - 0.03, 1.0), GEAR, 0.006)
    feed = [(x + 0.03, y, low + 0.17), (x + 0.22, y, low + 0.17), (x + 0.22, y, 1.32)]
    feed += [(x + 0.4, y, 1.33), (0.55, 1.0, 1.335), (0.62, 0.95, 1.335), (1.6, 0.93, 1.335)]
    t.pipe([*feed, (1.693, 0.79, 1.36), (1.693, 0.766, 1.46)], 0.027, PIPE, 12, 0.08)
    suck = [(x, y, low - 0.18), (x, y, low - 0.27), (x - 0.5, 0.86, low - 0.27)]
    t.pipe([*suck, (CAB[0] + 0.12, 0.6, 0.42), (CAB[0] - 0.02, 0.56, 0.45)], 0.03, GEAR, 12, 0.08)
    end = CAB[0] - 0.02
    t.pipe(
        [(end + 0.04, 0.565, 0.447), (end - 0.2, 0.56, 0.455), (-5.22, 0.56, 0.46)],
        0.038,
        HOSE,
        12,
        0.04,
    )
    for u in (end + 0.02, -5.15):
        t.turned((u, 0.561, 0.456), (-9, 0.561, 0.456), [(0.0, 0.046), (0.07, 0.046)], BRASS, 12)
    with t.fine():
        for a, b in (
            ((x + 0.22, y, 0.98), (x + 0.22, y, 1.02)),
            ((x - 0.12, y, low - 0.27), (x - 0.16, y, low - 0.27)),
        ):
            t.nut(a, b, 0.044, BRASS)


def _at(spot: tuple[float, float], y: float) -> Point:
    return (spot[0], y, spot[1])


def valve_gear(t: Train) -> None:
    """What moves her valves: two eccentrics a side on the main axle, their long rods bent over the axle ahead, the links
    between the frames, and the rockers that carry it out to the rods of the steam chests."""
    shaft = (0.82, 0.8)
    with t.fine(), t.both_sides():
        for y, turn, foot in ((0.16, 160.0, 1.02), (0.29, -40.0, 0.72)):
            a = math.radians(turn)
            at = (MAIN + 0.07 * math.cos(a), DRIVER_R + 0.07 * math.sin(a))
            sheave = [(0.0, 0.17), (0.07, 0.17)]
            t.turned((at[0], y - 0.035, at[1]), (at[0], 9, at[1]), sheave, FORGED, 24)
            strap = [(0.0, 0.19), (0.04, 0.19)]
            t.turned((at[0], y - 0.02, at[1]), (at[0], 9, at[1]), strap, GEAR, 24)
            line = [(at[0] + 0.17, y, at[1] + 0.05), (-0.45, y, 0.76), (0.135, y, 0.82)]
            line += [(0.45, y, 0.8 if foot < 0.8 else 0.9), (0.64, y, foot)]
            t.bar([tuple(p) for p in curved(line, 4)], 0.03, 0.055, FORGED)
        link = curved([(0.7, 0.68), (0.745, 0.87), (0.7, 1.06)], 4)
        t.bar([(p.x, 0.225, p.y) for p in link], 0.05, 0.07, STEEL, (1, 0, 0))
        t.bar([(0.72, 0.32, 0.87), (0.6, 0.32, 1.2)], 0.02, 0.04, FORGED)
        crank = [(0.57, 1.15), (0.64, 1.18), (0.53, 1.26), (0.46, 1.26), (0.46, 1.18)]
        t.sheet("side", crank, (0.29, 0.35), FORGED)
        t.bar([(shaft[0], 0.38, shaft[1]), (0.76, 0.32, 0.87)], 0.04, 0.05, FORGED, (0, 1, 0))
    t.tube((0.5, -0.7, 1.21), (0.5, 0.46, 1.21), 0.03, FORGED, 12)
    with t.both_sides():
        t.tube((shaft[0], 0.3, shaft[1]), (shaft[0], 1.03, shaft[1]), 0.034, FORGED, 14)
        t.box((shaft[0] - 0.09, shaft[0] + 0.09), (0.47, 0.6), (0.72, 0.96), GEAR, 0.02)
        arm = [*arc(*shaft, 0.066, 165.0, 375.0, 12), *arc(shaft[0], 1.09, 0.038, 5.0, 175.0, 8)]
        t.sheet("side", arm, (1.02, 1.054), MOTION, bevel=0.005)
        nut(t, (shaft[0], 1.054, shaft[1]), (0, 1, 0), MOTION, 0.028)
        nut(t, (shaft[0], 1.054, 1.09), (0, 1, 0), STEEL, 0.02)
        t.tube((shaft[0], 0.95, 1.09), (shaft[0], 1.06, 1.09), 0.018, STEEL, 10)
        for y in ((0.96, 0.98), (0.998, 1.018)):
            t.box((shaft[0] - 0.045, shaft[0] + 0.12), y, (1.058, 1.122), MOTION, 0.005)
        t.box((shaft[0] + 0.09, shaft[0] + 0.19), (0.956, 1.022), (1.045, 1.135), MOTION, 0.007)
        rod = [(0.0, 0.032), (0.05, 0.032), (0.14, 0.023), (2.36 - shaft[0] - 0.19, 0.023)]
        t.turned((shaft[0] + 0.19, 0.989, 1.09), (9, 0.989, 1.09), rod, MOTION, 14)
        gland = [(0.0, 0.062), (0.03, 0.06), (0.04, 0.042), (0.075, 0.04)]
        t.turned((2.435, 0.989, 1.09), (0, 0.989, 1.09), gland, BRASS, 16)
        with t.fine():
            for y in (0.945, 1.033):
                nut(t, (2.405, y, 1.09), (-1, 0, 0), FORGED, 0.011)
    reach = [(0.5, -0.68, 1.42), (0.2, -0.665, 1.35), (-2.4, -0.665, 1.32), (-3.7, -0.7, 1.4)]
    t.bar(reach, 0.018, 0.05, FORGED)
    lever = [(0.47, 1.19), (0.53, 1.19), (0.52, 1.44), (0.48, 1.44)]
    t.sheet("side", lever, (-0.7, -0.675), FORGED)


def cylinders(t: Train) -> None:
    """The cylinders with their bright covers under square steam chests, the casting between them that carries the
    smokebox, and the taps that let the water out."""
    y, z, r = CYLINDER
    back, front = ENDS
    with t.both_sides():
        long = front - back
        barrel = [(0.0, 0.318), (0.066, 0.318), (0.072, r), (long - 0.072, r)]
        barrel += [(long - 0.066, 0.318), (long, 0.318)]
        t.turned((back, y, z), (front, y, z), barrel, BLACK, 44)
        cover = [(0.0, 0.316), (0.018, 0.316), (0.024, 0.308), (0.024, 0.225), (0.04, 0.21)]
        cover += [(0.05, 0.11), (0.05, 0.0)]
        t.turned((front, y, z), (9, y, z), cover[:4], STEEL, 44, caps=False)
        t.turned((front, y, z), (9, y, z), cover[3:5], BLACK, 44, caps=False)
        t.turned((front, y, z), (9, y, z), cover[4:], STEEL, 44, caps=False)
        with t.fine():
            ring = [(0.05, 0.115), (0.0515, 0.113), (0.0515, 0.106), (0.05, 0.104)]
            t.turned((front, y, z), (9, y, z), ring, BLACK, 32, caps=False)
            nut(t, (front + 0.05, y, z), (1, 0, 0), STEEL, 0.026)
            for p in around((front + 0.024, y, z), (1, 0, 0), 0.268, 12, 15.0):
                nut(t, p, (1, 0, 0), STEEL.shaded(0.9), 0.019)
            for a in (0.069, long - 0.069):
                hoop = [(a - 0.0045, 0.319), (a, 0.3205), (a + 0.0045, 0.319)]
                t.turned((back, y, z), (9, y, z), hoop, WHITE, 44, caps=False)
        rear = [(0.0, 0.3), (0.02, 0.297), (0.026, 0.25), (0.04, 0.12), (0.05, 0.08)]
        t.turned((back, y, z), (0, y, z), [*rear, (0.1, 0.074), (0.104, 0.045)], MOTION, 36)
        with t.fine():
            spots = around((back - 0.021, y, z), (-1, 0, 0), 0.268, 12, 15.0)
            t.bolts(spots, (-1, 0, 0), MOTION, 0.017)

        x0, x1, y0, y1 = 2.431, 3.07, 0.737, 1.25
        t.box((x0 - 0.03, x1 + 0.03), (y0, y1 + 0.02), (0.86, 0.94), BLACK, 0.01)
        t.box((x0, x1), (y0, y1), (0.93, 1.215), BLACK, 0.008)
        t.box((x0 - 0.018, x1 + 0.018), (y0 - 0.012, y1 + 0.016), (1.205, 1.23), BLACK, 0.008)
        t.box((x0 - 0.03, x1 + 0.03), (y0 - 0.024, y1 + 0.028), (1.23, 1.262), BLACK, 0.01)
        with t.fine():
            lid = [
                (x.x, b, 1.262) for x in spaced((2.46, 0), (3.04, 0), 0.145) for b in (0.75, 1.235)
            ]
            lid += [(x, b, 1.262) for x in (2.46, 3.04) for b in (0.91, 1.07)]
            for p in lid:
                nut(t, p, (0, 0, 1), FORGED, 0.016)
            foot = [(x.x, y1 + 0.008, 0.94) for x in spaced((2.47, 0), (3.03, 0), 0.14)]
            for p in foot:
                nut(t, p, (0, 0, 1), FORGED, 0.013)
        for x in (2.6, 2.9):
            shape = [(0.0, 0.05), (0.01, 0.05), (0.016, 0.03), (0.03, 0.03), (0.035, 0.044)]
            shape += [(0.075, 0.05), (0.08, 0.04), (0.105, 0.02), (0.11, 0.024), (0.12, 0.0)]
            t.turned((x, 0.99, 1.262), (x, 0.99, 9), shape, BRASS, 18, caps=False)
        box = panel((2.471, 3.03), (0.975, 1.165), 0.02, 2)
        lined(t, "left", y1, box, [(0.0, 0.013, WHITE), (0.013, 0.05, BLACK)], BLACK, share=1.2)
        lined(
            t,
            "front",
            x1,
            panel((0.775, 1.212), (0.975, 1.165), 0.02, 2),
            [(0.0, 0.013, WHITE), (0.013, 0.05, BLACK)],
            BLACK,
            share=1.2,
        )

        for x in (back + 0.09, front - 0.09):
            shape = [(0.0, 0.028), (0.03, 0.028), (0.035, 0.016), (0.07, 0.016)]
            t.turned((x, y, z - 0.292), (x, y, 0), shape, BRASS, 10)
            with t.fine():
                way = 1 if x < 2.5 else -1
                spout = [(x, y, z - 0.35), (x, y, z - 0.39), (x + way * 0.18, y, z - 0.405)]
                t.pipe(spout, 0.013, COPPER, 8, 0.03)
                t.tube((x, y - 0.03, z - 0.345), (x, y + 0.055, z - 0.345), 0.008, BRASS, 6)
        with t.fine():
            t.box(
                (back + 0.02, front - 0.06), (y + 0.048, y + 0.056), (z - 0.352, z - 0.337), FORGED
            )

    saddle = []
    for z0, half, a, b in (
        (0.5, 0.66, 2.3, 3.14),
        (0.86, 0.72, 2.3, 3.14),
        (0.98, 0.6, 2.4, 3.1),
        (1.12, 0.4, 2.48, 3.06),
    ):
        saddle.append([(a, -half, z0), (b, -half, z0), (b, half, z0), (a, half, z0)])
    for one, two in pairwise(saddle):
        for i in range(4):
            j = (i + 1) % 4
            corners = [one[i], one[j], two[j], two[i]]
            middle = sum((Vector(p) for p in corners), Vector()) / 4 - Vector((2.72, 0, 0.9))
            t.face(corners, FLAT, (middle.x, middle.y, 0.01))
    t.box((2.44, 3.12), (-0.56, 0.56), (1.1, 1.13), FLAT, 0.004)
    with t.fine():
        for x in (2.42, 3.13):
            spots = [(x, y.y, 1.0) for y in spaced((0, -0.44), (0, 0.44), 0.11)]
            t.bolts(spots, (1 if x > 3 else -1, 0, 0), FORGED, 0.016)
    with t.both_sides():
        elbow = [(2.72, 0.5, 1.2), (2.72, 0.66, 1.2), (2.72, 0.78, 1.2)]
        t.pipe(elbow, 0.075, FLAT, 18, 0.05)
        joint(t, (2.72, 0.69, 1.2), (2.72, 0.8, 1.2), 0.105, FLAT, 6, 0.04, 22)


def boiler(t: Train) -> None:
    """The boiler in its black sheets under four brass bands, sloping up to the firebox; back in the cab it stands bare."""
    n = 72
    step = (SLOPE[1] - SLOPE[0]) / 4
    marks = [2.8, 1.85, 0.6, -0.3, SLOPE[0], *(SLOPE[0] + step * i for i in range(1, 5)), -2.1]
    rings = [[_on_boiler(x, 360.0 * i / n) for i in range(n)] for x in [*marks, CAB[1]]]
    rings[0] = [
        Vector(
            (
                2.8,
                BARREL[1] * math.sin(math.tau * i / n),
                BARREL[0] + BARREL[1] * math.cos(math.tau * i / n),
            )
        )
        for i in range(n)
    ]
    for front, back in pairwise(rings):
        for i in range(n):
            j = (i + 1) % n
            t.face([front[i], front[j], back[j], back[i]], BLACK)
    bare = [
        [_on_boiler(x, 360.0 * i / n, -0.02) for i in range(n)] for x in (CAB[1], BACKHEAD + 0.03)
    ]
    for i in range(n):
        j = (i + 1) % n
        t.face([bare[0][i], bare[0][j], bare[1][j], bare[1][i]], SOOTY)

    for x in (1.843, 0.576, -1.083, -2.655):
        z, r = _boiler(x)
        band = [(0.0, r + 0.001), (0.003, r + 0.009), (0.051, r + 0.009), (0.054, r + 0.001)]
        t.turned((x + 0.027, 0, z), (x - 9, 0, z), band, BRASS, n, caps=False)
        with t.fine(), t.both_sides():
            low, way = _on_boiler(x, 131.0, 0.018), _away(x, 131.0)
            t.box(
                (x - 0.028, x + 0.028),
                (low.y - 0.02, low.y + 0.02),
                (low.z - 0.05, low.z + 0.03),
                BRASS,
                0.004,
            )
            t.bolts([low + way * 0.012], tuple(way), FORGED, 0.013)
    with t.fine(), t.both_sides():
        for a, b, turn in ((2.76, 1.89, 112.0), (1.8, 0.62, 112.0), (0.53, -1.03, 112.0)):
            spots = [_on_boiler(x.x, turn, 0.001) for x in spaced((a, 0), (b, 0), 0.055)]
            heads(t, spots, tuple(_away(0.0, turn)), BLACK.shaded(1.2), 0.008)
            edge = [
                _on_boiler(x, turn + d, 0.0012) for x, d in ((a, 1.3), (b, 1.3), (b, 1.9), (a, 1.9))
            ]
            t.face(edge, BLACK.shaded(0.5), _away(0, turn))
        for x, turn in ((-2.05, 98.0), (-2.5, 98.0), (-2.05, 118.0), (-2.5, 118.0)):
            at, way = _on_boiler(x, turn), _away(x, turn)
            shape = [(0.0, 0.034), (0.006, 0.034), (0.008, 0.026), (0.016, 0.026)]
            t.turned(at, at + way, shape, FORGED, 16)
            t.turned(at + way * 0.016, at + way, [(0.0, 0.015), (0.018, 0.013)], BRASS, 4)


def smokebox(t: Train) -> None:
    """The long silver smokebox reaching out over the pony truck, riveted of two sheets, with a cover to clear its cinders,
    her maker's plate, and the round door under its dogs with her number on it."""
    (back, front), z, r = SMOKEBOX, BARREL[0], SHELL
    marks = [back, 3.24, 3.9, front]
    n = 72
    rings = [
        [(x, r * math.sin(math.tau * i / n), z + r * math.cos(math.tau * i / n)) for i in range(n)]
        for x in marks
    ]
    for ahead, behind in pairwise(rings[::-1]):
        for i in range(n):
            j = (i + 1) % n
            t.face([ahead[i], ahead[j], behind[j], behind[i]], SILVER)
    rim = [(-0.012, r - 0.02), (-0.012, r + 0.008), (0.06, r + 0.008), (0.06, r)]
    t.turned((back, 0, z), (9, 0, z), rim, SILVER, n, caps=False)
    ring = [(-0.055, r), (-0.055, r + 0.012), (0.03, r + 0.012), (0.036, r + 0.004)]
    ring += [(0.036, 0.61)]
    t.turned((front, 0, z), (9, 0, z), ring, SILVER, n, caps=False)

    def out(p: Vector) -> Point:
        return (0.0, p.y, p.z - z)

    def upper(points: Sequence[Vector]) -> list[Vector]:
        return [p for p in points if p.z > DECK + 0.01]

    with t.fine():
        for x, count, by in (
            (back + 0.024, 60, 0.008),
            (3.21, 60, 0.0),
            (3.27, 60, 0.0),
            (front - 0.012, 60, 0.012),
        ):
            for spot in upper(around((x, 0, z), (1, 0, 0), r + by, count, 3.0)):
                heads(t, [spot], out(spot), SILVER.shaded(0.94), 0.0125)
        lap = [(3.236, r), (3.236, r + 0.0025), (3.244, r + 0.0025), (3.244, r)]
        t.turned((0, 0, z), (1, 0, z), lap, SILVER.shaded(0.72), n, caps=False)
        for p in around((front + 0.036, 0, z), (1, 0, 0), 0.68, 28, 180.0 / 28):
            nut(t, p, (1, 0, 0), SILVER.shaded(0.94), 0.017)

    face = front + 0.036
    door = [(0.0, 0.612), (0.0, 0.6), (-0.012, 0.598), (-0.012, 0.59), (0.012, 0.588)]
    door += [(0.026, 0.578), (0.028, 0.545), (0.02, 0.535), (0.02, 0.36), (0.026, 0.345)]
    t.turned((face, 0, z), (9, 0, z), [*door, (0.034, 0.27), (0.034, 0.0)], SILVER, 60, caps=False)
    pale = SILVER.shaded(0.96)
    with t.fine():
        for k in range(10):
            a = math.radians(18 + 36 * k)
            if k in (0, 9):
                continue
            to = Vector((0, math.cos(a), math.sin(a)))
            at = Vector((face, 0, z))
            t.bar(
                [at + to * 0.51 + Vector((0.036, 0, 0)), at + to * 0.655 + Vector((0.03, 0, 0))],
                0.046,
                0.022,
                pale,
                tuple(Vector((1, 0, 0)).cross(to)),
            )
            t.tube(at + to * 0.627, at + to * 0.627 + Vector((0.028, 0, 0)), 0.018, pale, 10)
            nut(t, at + to * 0.6 + Vector((0.04, 0, 0)), (1, 0, 0), pale, 0.019)
        for h in (-0.185, 0.185):
            wide = math.sqrt(0.612**2 - h**2)
            strap = [(face + 0.044, 0.29), (face + 0.034, 0.36), (face + 0.034, wide - 0.05)]
            strap += [(face + 0.042, wide + 0.02)]
            t.bar([(x, y, z + h) for x, y in strap], 0.014, 0.052, pale, (0, 0, 1))
            pin = (face + 0.034, wide + 0.035)
            t.tube((*pin, z + h - 0.05), (*pin, z + h + 0.05), 0.02, pale, 12)
            t.box(
                (face - 0.002, face + 0.03),
                (wide + 0.01, wide + 0.06),
                (z + h - 0.045, z + h - 0.015),
                pale,
            )
            t.box(
                (face - 0.002, face + 0.03),
                (wide + 0.01, wide + 0.06),
                (z + h + 0.015, z + h + 0.045),
                pale,
            )
            t.bolts([(face + 0.041, y, z + h) for y in (0.37, 0.46)], (1, 0, 0), pale, 0.013)
    bar = [(face + 0.09, y, z + 0.415) for y in (-0.3, 0.3)]
    with t.fine():
        t.tube(*bar, 0.014, FORGED, 12)
        for y in (-0.22, 0.22):
            t.turned(
                (face + 0.022, y, z + 0.415),
                (9, y, z + 0.415),
                [(0.0, 0.028), (0.01, 0.028), (0.016, 0.014), (0.055, 0.014)],
                FORGED,
                12,
            )
            t.ball((face + 0.09, y, z + 0.415), 0.022, FORGED, 10)
        for y in bar:
            t.ball(y, 0.018, FORGED, 10)

    at = face + 0.034
    rim = [(0.0, 0.262), (0.014, 0.262), (0.021, 0.256), (0.021, 0.232), (0.012, 0.226)]
    t.turned((at, 0, z), (9, 0, z), rim, BRASS, 52, caps=False)
    t.turned((at, 0, z), (9, 0, z), [(0.012, 0.227), (0.012, 0.0)], VERMILION, 52, caps=False)
    with t.fine():
        ring = [(0.0, 0.208), (0.0015, 0.206), (0.0015, 0.199), (0.0, 0.197)]
        t.turned((at + 0.012, 0, z), (9, 0, z), ring, WHITE, 52, caps=False)
        t.bolts([(at + 0.021, y, z) for y in (-0.244, 0.244)], (1, 0, 0), BRASS, 0.011)
    with t.faint(VERMILION, 0.15):
        t.lettering("63", "front", at + 0.012, (0.0, z), 0.2, WHITE, "clarendon", bold=0.008)

    with t.both_sides():
        a = math.radians(47.0)
        foot = Vector((face, 0.655 * math.sin(a), z + 0.655 * math.cos(a)))
        t.box(
            (face, face + 0.03),
            (foot.y - 0.055, foot.y + 0.055),
            (foot.z - 0.035, foot.z + 0.035),
            pale,
            0.006,
        )
        with t.fine():
            t.bar(
                [
                    foot + Vector((0.02, 0, 0)),
                    foot + Vector((0.075, 0, 0)),
                    foot + Vector((0.08, 0, 0.12)),
                ],
                0.034,
                0.012,
                FORGED,
                (0, 1, 0),
            )
            t.bolts([foot + Vector((0.03, y, 0)) for y in (-0.038, 0.038)], (1, 0, 0), pale, 0.012)

        turn = 74.0
        middle, way = _on_boiler(3.62, turn), _away(3.62, turn)
        shape = [
            (-0.02, 0.16),
            (0.012, 0.16),
            (0.016, 0.153),
            (0.016, 0.1),
            (0.034, 0.094),
            (0.034, 0.0),
        ]
        t.turned(middle, middle + way, shape, SILVER, 30, caps=False)
        with t.fine():
            for p in around(middle + way * 0.016, tuple(way), 0.128, 8, 22.5):
                nut(t, p, tuple(way), SILVER.shaded(0.94), 0.012)
            grip = middle + way * 0.034
            t.pipe(
                [
                    grip + Vector((-0.05, 0, 0)),
                    grip + Vector((-0.05, 0, 0)) + way * 0.045,
                    grip + Vector((0.05, 0, 0)) + way * 0.045,
                    grip + Vector((0.05, 0, 0)),
                ],
                0.0095,
                FORGED,
                8,
                0.02,
            )
            t.links(
                [
                    grip + way * 0.045,
                    grip + way * 0.03 + Vector((0.09, 0, -0.1)),
                    grip + Vector((0.17, 0, -0.02)),
                ],
                FORGED,
                0.036,
                0.0045,
            )
        turn = 58.0
        line = [_on_boiler(x, turn, 0.022) for x in (CAB[1], SLOPE[1], SLOPE[0], 1.0, 3.04)]
        line += [_on_boiler(3.13, turn + 3.0, 0.03), _on_boiler(3.13, turn + 3.0, -0.01)]
        with t.fine():
            t.pipe(line, 0.0145, GEAR, 8, 0.05)
            for x in (2.42, 1.1, -0.2, -2.3):
                at = _on_boiler(x, turn, 0.022)
                t.turned(
                    at - Vector((0.02, 0, 0)),
                    at + Vector((9, 0, 0)),
                    [(0.0, 0.021), (0.04, 0.021)],
                    GEAR,
                    8,
                )
            foot, up = _on_boiler(3.13, turn + 3.0), _away(3.13, turn + 3.0)
            t.turned(foot, foot + up, [(0.0, 0.034), (0.01, 0.034), (0.014, 0.024)], SILVER, 8)
    _maker(t)


def _maker(t: Train) -> None:
    """The round brass plate of her makers on each side of the smokebox."""
    turn = 88.0
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        at = Vector((3.05, SHELL * math.sin(math.radians(turn)), BARREL[0] + 0.03))
        t.turned(
            (at.x, s * (at.y - 0.02), at.z),
            (at.x, s * 9, at.z),
            [
                (0.0, 0.142),
                (0.03, 0.142),
                (0.034, 0.137),
                (0.034, 0.126),
                (0.03, 0.123),
                (0.03, 0.0),
            ],
            BRASS,
            40,
            caps=False,
        )
        flat = at.y + 0.01
        red = Paint((92, 26, 22))
        with t.fine():
            t.turned(
                (at.x, s * flat, at.z),
                (at.x, s * 9, at.z),
                [(0.0, 0.122), (0.0008, 0.122), (0.0008, 0.0)],
                red,
                40,
                caps=False,
            )

            def over(p: Vector, s: int = s, at: Vector = at) -> Point:
                a, reach = (p.x - at.x) / 0.098, 0.098 + p.z - at.z
                return at.x + reach * math.sin(a), p.y, at.z + reach * math.cos(a)

            def under(p: Vector, s: int = s, at: Vector = at) -> Point:
                a, reach = (p.x - at.x) / 0.1, 0.1 - p.z + at.z
                return at.x + reach * math.sin(a), p.y, at.z - reach * math.cos(a)

            for words, by, length in (
                ("M. W. BALDWIN & CO.", over, 0.34),
                ("PHILADELPHIA", under, 0.21),
            ):
                with t.bent(by):
                    t.lettering(
                        words,
                        name,
                        s * (flat + 0.001),
                        (at.x, at.z),
                        0.021,
                        BRASS,
                        "block",
                        length,
                        curves=0,
                    )
            t.lettering(
                "63",
                name,
                s * (flat + 0.001),
                (at.x, at.z + 0.026),
                0.05,
                BRASS,
                "clarendon",
                curves=1,
            )
            t.lettering(
                "1866",
                name,
                s * (flat + 0.001),
                (at.x, at.z - 0.035),
                0.036,
                BRASS,
                "clarendon",
                curves=1,
            )


def stack(t: Train) -> None:
    """The short straight stack on its riveted foot, rolled of one sheet with a lip round its mouth."""
    x, black, top = 3.709, Paint((46, 45, 48)), 3.283
    foot = [(0.0, 0.385), (0.014, 0.385), (0.02, 0.376), (0.04, 0.325), (0.07, 0.292), (0.1, 0.283)]
    t.seated(
        x, (BARREL[0], SHELL), [*foot, (0.13, 0.283), (0.135, 0.27)], black, 0.07, 44, caps=False
    )
    skin = [(2.59, 0.27), (3.1, 0.263), (3.2, 0.263), (3.204, 0.27), (3.224, 0.27), (3.23, 0.285)]
    skin += [
        (3.24, 0.306),
        (3.256, 0.313),
        (3.274, 0.313),
        (top, 0.306),
        (top, 0.236),
        (3.24, 0.23),
    ]
    with t.tinted(patches(0.3, 0.15, 4.0)):
        t.turned((x, 0, 0), (x, 0, 1), skin, black, 44, caps=False)
    mouth = [(3.24, 0.23), (2.9, 0.22), (2.9, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), mouth, SOOT, 28, caps=False)
    with t.fine():
        for h in spaced((0, 0, 2.63), (0, 0, 3.17), 0.05):
            t.rivets([(x - 0.27 + 0.002, 0.018, h.z)], (-1, 0, 0), black.shaded(1.2), 0.0085)
        t.box((x - 0.272, x - 0.262), (-0.004, 0.0), (2.61, 3.2), black.shaded(0.7))
        for a in range(0, 360, 30):
            turn = math.radians(a + 15)
            u, y = x + 0.352 * math.cos(turn), 0.352 * math.sin(turn)
            z = BARREL[0] + math.sqrt(SHELL**2 - y**2) + 0.026
            nut(t, (u, y, z), (0, y / SHELL, 1), black.shaded(1.15), 0.015)
        for z, r in ((3.214, 0.27), (2.59, 0.283)):
            for spot in around((x, 0, z), (0, 0, 1), r, 26):
                heads(t, [spot], (spot.x - x, spot.y, 0), black.shaded(1.3), 0.0105)
        wire = Paint((74, 73, 76), "iron")
        for u in spaced((-0.2, 0), (0.2, 0), 0.05):
            half = math.sqrt(0.228**2 - u.x**2)
            t.bar([(x + u.x, -half, 3.236), (x + u.x, half, 3.236)], 0.007, 0.004, wire)
            t.bar([(x - half, u.x, 3.24), (x + half, u.x, 3.24)], 0.007, 0.004, wire)


def headlight(t: Train) -> None:
    """The big oil headlight ahead of the stack: a square iron case with a round glass, its flue on top and her number on both
    sides, standing on a shelf over two cast brackets."""
    x0, x1, half, z0, z1 = 4.15, 4.598, 0.24, 2.548, 2.94
    crest = BARREL[0] + SHELL
    t.box((x0 - 0.04, x1 + 0.03), (-half - 0.05, half + 0.05), (2.522, z0), FLAT, 0.006)
    with t.fine():
        spots = [
            (x, y, z0) for x in (x0 - 0.015, x1 + 0.005) for y in (-half - 0.025, half + 0.025)
        ]
        for p in spots:
            nut(t, p, (0, 0, 1), FORGED, 0.012)
    with t.both_sides():
        leg = [
            (x0 + 0.02, 2.522),
            (x1 - 0.02, 2.522),
            (x1 - 0.06, 2.47),
            (x1 - 0.11, 2.4),
            (x0 + 0.1, 2.4),
            (x0 + 0.06, 2.47),
        ]
        t.sheet(
            "side", leg, (0.17, 0.2), GEAR, [circle((x0 + x1) / 2, 2.482, 0.026, 14)], bevel=0.006
        )
        t.box((x0 + 0.05, x1 - 0.07), (0.14, 0.26), (crest - 0.045, crest - 0.02), GEAR, 0.004)
    skin = Paint((44, 45, 50), "gloss")
    t.box((x0, x1), (-half, half), (z0, z1), skin, 0.006)
    t.box((x0 - 0.008, x1 + 0.008), (-half - 0.008, half + 0.008), (z0, z0 + 0.03), skin, 0.004)
    lid = [
        [
            (x0 - 0.026, -half - 0.026, z1),
            (x1 + 0.03, -half - 0.026, z1),
            (x1 + 0.03, half + 0.026, z1),
            (x0 - 0.026, half + 0.026, z1),
        ],
        [
            (x0 - 0.026, -half - 0.026, z1 + 0.018),
            (x1 + 0.03, -half - 0.026, z1 + 0.018),
            (x1 + 0.03, half + 0.026, z1 + 0.018),
            (x0 - 0.026, half + 0.026, z1 + 0.018),
        ],
        [
            (x0 + 0.08, -half + 0.09, z1 + 0.062),
            (x1 - 0.08, -half + 0.09, z1 + 0.062),
            (x1 - 0.08, half - 0.09, z1 + 0.062),
            (x0 + 0.08, half - 0.09, z1 + 0.062),
        ],
    ]
    t.loft(lid, DEEP.as_("gloss"))
    u = (x0 + x1) / 2
    flue = [(3.0, 0.088), (3.012, 0.08), (3.06, 0.068), (3.07, 0.06), (3.13, 0.06), (3.135, 0.09)]
    flue += [(3.142, 0.096), (3.155, 0.09), (3.185, 0.05), (3.195, 0.02), (3.2, 0.0)]
    t.turned((u, 0, 0), (u, 0, 1), flue, DEEP.as_("gloss"), 24, caps=False)
    with t.fine():
        for a in range(0, 360, 45):
            to = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            t.turned(
                Vector((u, 0, 3.1)) + to * 0.058,
                Vector((u, 0, 3.1)) + to,
                [(0.0, 0.011), (0.003, 0.0)],
                SOOT,
                8,
            )

    z = (z0 + z1) / 2 + 0.006
    front = x1 + 0.004
    frame = [(-0.022, 0.0), (-0.02, 0.012), (0.0, 0.014), (0.006, 0.004), (0.01, 0.0)]
    with t.fine():
        t.moulding(
            "front",
            x1,
            rect(-half + 0.03, half - 0.03, z0 + 0.045, z1 - 0.025),
            frame,
            skin.shaded(1.3),
        )
    rim = [
        (-0.004, 0.186),
        (0.018, 0.186),
        (0.03, 0.178),
        (0.034, 0.166),
        (0.03, 0.156),
        (0.006, 0.152),
    ]
    t.turned((front, 0, z), (9, 0, z), rim, BRASS, 44, caps=False)
    bowl = [(0.006, 0.152), (0.004, 0.148), (0.003, 0.09), (0.002, 0.0)]
    t.turned((front, 0, z), (9, 0, z), bowl, Paint((196, 200, 206), "polish"), 40, caps=False)
    with t.fine():
        for r in (0.05, 0.09, 0.125):
            ring = [(0.0045, r + 0.003), (0.0065, r), (0.0045, r - 0.003)]
            t.turned((front, 0, z), (9, 0, z), ring, Paint((150, 154, 160), "iron"), 32, caps=False)
        t.turned(
            (front + 0.004, 0, z - 0.05),
            (front + 0.004, 0, 9),
            [(0.0, 0.02), (0.03, 0.02), (0.035, 0.012), (0.1, 0.01)],
            BRASS,
            12,
        )
        t.ball((front + 0.012, 0, z + 0.008), 0.018, Paint((255, 226, 150), "glass"), 10, 1.5)
    glass_ = [(0.03, 0.156), (0.036, 0.11), (0.04, 0.05), (0.041, 0.0)]
    t.turned((front, 0, z), (9, 0, z), glass_, Paint((214, 220, 214), "window"), 36, caps=False)
    with t.fine():
        t.box(
            (x1 + 0.004, x1 + 0.016),
            (half - 0.062, half - 0.03),
            (z - 0.03, z + 0.03),
            BRASS,
            0.003,
        )
        for h in (-0.11, 0.11):
            t.tube(
                (x1 + 0.012, -half + 0.022, z + h - 0.026),
                (x1 + 0.012, -half + 0.022, z + h + 0.026),
                0.0095,
                BRASS,
                8,
            )
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        box = panel((x0 + 0.035, x1 - 0.035), (z0 + 0.05, z1 - 0.03), 0.02, 2)
        lined(t, name, s * half, box, [(0.0, 0.009, WHITE)], skin, share=0.15)
        with t.faint(skin, 0.3):
            t.lettering("63", name, s * half, (u, z), 0.2, WHITE, "clarendon", bold=0.008)


def domes(t: Train) -> None:
    """The round-topped sand dome ahead with its lid and the taps of its pipes, and before the cab the steam dome with two
    brass safety valves and the whistle on it."""
    x, r = 1.354, 0.294
    crest = sum(BARREL)
    foot = [(0.0, 0.39), (0.012, 0.39), (0.018, 0.38), (0.036, 0.336), (0.058, 0.312)]
    t.seated(x, BARREL, [*foot, (0.075, r + 0.006)], BLACK, 0.055, 44, caps=False)
    skin = [(crest + 0.07, r + 0.006), (crest + 0.085, r), (3.018, r), (3.03, r + 0.008)]
    skin += [(3.046, r + 0.008), (3.056, r - 0.002)]
    skin += [(3.056 + 0.175 * math.sin(a), 0.292 * math.cos(a)) for a in _turns(8, 88, 7)]
    t.turned((x, 0, 0), (x, 0, 1), [*skin, (3.231, 0.0)], BLACK, 44, caps=False)
    lid = [(3.212, 0.135), (3.236, 0.135), (3.243, 0.126), (3.25, 0.03), (3.256, 0.02)]
    lid += [(3.266, 0.018), (3.274, 0.03), (3.29, 0.032), (3.3, 0.02), (3.302, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), lid, BLACK, 30, caps=False)
    with t.fine():
        for a in range(0, 360, 45):
            turn = math.radians(a + 22.5)
            y = 0.362 * math.sin(turn)
            z = BARREL[0] + math.sqrt(BARREL[1] ** 2 - y**2) + 0.02
            nut(t, (x + 0.362 * math.cos(turn), y, z), (0, y, 0.72), BLACK, 0.013)
        for s in (-1, 1):
            at, way = _on_boiler(1.354, s * 27.0, 0.0), _away(0, s * 27.0)
            t.turned(
                at, at + way, [(0.0, 0.05), (0.02, 0.05), (0.03, 0.034), (0.07, 0.03)], GEAR, 14
            )
            hand = at + way * 0.05
            t.bar([hand, hand + Vector((-0.05, s * 0.02, 0.05))], 0.014, 0.01, FORGED)
        rod = [(x - 0.05, -0.38, 2.42), (0.6, -0.42, 2.45), (-1.0, -0.42, 2.45), (-1.7, -0.5, 2.54)]
        t.pipe([*rod, (CAB[1] - 0.02, -0.56, 2.56)], 0.0095, FORGED, 6, 0.2)

    x, r, crest = -1.935, 0.313, sum(WAIST)
    foot = [(0.0, 0.452), (0.014, 0.452), (0.022, 0.44), (0.05, 0.38), (0.082, 0.342)]
    t.seated(x, WAIST, [*foot, (0.1, r + 0.008)], BLACK, 0.075, 44, caps=False)
    skin = [(crest + 0.09, r + 0.008), (crest + 0.115, r), (3.1, r), (3.108, r + 0.01)]
    skin += [(3.128, r + 0.01), (3.138, r - 0.002)]
    skin += [(3.138 + 0.215 * math.sin(a), 0.311 * math.cos(a)) for a in _turns(8, 62, 6)]
    skin += [(3.336, 0.144), (3.352, 0.14), (3.36, 0.13), (3.362, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), skin, BLACK, 44, caps=False)
    with t.fine():
        for spot in around((x, 0, 3.118), (0, 0, 1), r + 0.01, 30):
            heads(t, [spot], (spot.x - x, spot.y, 0), BLACK.shaded(1.3), 0.0095)
        for a in range(0, 360, 36):
            turn = math.radians(a + 18)
            y = 0.422 * math.sin(turn)
            z = WAIST[0] + math.sqrt(WAIST[1] ** 2 - y**2) + 0.024
            nut(t, (x + 0.422 * math.cos(turn), y, z), (0, y, 0.78), BLACK, 0.014)
    for y in (-0.109, 0.109):
        valve_ = [(3.33, 0.062), (3.362, 0.062), (3.37, 0.05), (3.386, 0.046), (3.392, 0.054)]
        valve_ += [(3.44, 0.054), (3.446, 0.046), (3.458, 0.044), (3.47, 0.03), (3.474, 0.012)]
        t.turned(
            (x + 0.04, y, 0),
            (x + 0.04, y, 1),
            [*valve_, (3.492, 0.01), (3.494, 0.0)],
            BRASS,
            20,
            caps=False,
        )
        with t.fine():
            for a in range(0, 360, 60):
                turn = math.radians(a)
                spot = Vector(
                    (x + 0.04 + 0.0545 * math.cos(turn), y + 0.0545 * math.sin(turn), 3.416)
                )
                t.turned(
                    spot,
                    spot + Vector((math.cos(turn), math.sin(turn), 0)),
                    [(0.0, 0.008), (0.0008, 0.0)],
                    SOOT,
                    6,
                    caps=False,
                )
            t.bar([(x + 0.03, y, 3.486), (x - 0.18, y * 0.8, 3.47)], 0.01, 0.018, BRASS)
            t.tube((x - 0.16, y * 0.8, 3.33), (x - 0.16, y * 0.8, 3.485), 0.006, BRASS, 6)
    whistle = [(3.33, 0.04), (3.352, 0.04), (3.36, 0.026), (3.405, 0.024), (3.41, 0.036)]
    whistle += [(3.422, 0.046), (3.434, 0.046), (3.438, 0.03), (3.446, 0.026), (3.45, 0.046)]
    whistle += [(3.575, 0.046), (3.582, 0.036), (3.59, 0.014), (3.606, 0.012), (3.61, 0.0)]
    t.turned((x - 0.09, 0, 0), (x - 0.09, 0, 1), whistle, BRASS, 18, caps=False)
    with t.fine():
        t.bar([(x - 0.06, 0, 3.385), (x - 0.17, 0, 3.4), (x - 0.21, 0, 3.36)], 0.01, 0.018, BRASS)
        line = curved([(x - 0.2, 0, 3.366), (-2.4, 0.02, 3.2), (CAB[1] + 0.01, 0.04, 3.14)], 5)
        t.pipe(line, 0.005, FORGED, 5, 0.0)


def _turns(a: float, b: float, n: int) -> list[float]:
    return [math.radians(a + (b - a) * i / (n - 1)) for i in range(n)]


def bell(t: Train) -> None:
    """The brass bell between the domes, swinging in an iron cradle, with the cord that rings it from the cab."""
    x, crest = -0.207, sum(BARREL)
    t.box((x - 0.055, x + 0.055), (-0.3, 0.3), (crest - 0.02, crest + 0.022), GEAR, 0.008)
    shape = [(2.58, 0.176), (2.568, 0.187), (2.576, 0.191), (2.586, 0.187), (2.606, 0.164)]
    shape += [(2.636, 0.143), (2.68, 0.128), (2.735, 0.119), (2.785, 0.107), (2.817, 0.084)]
    shape += [(2.834, 0.052), (2.84, 0.034), (2.862, 0.034)]
    t.turned((x, 0, 0), (x, 0, 1), shape, BRASS, 40, caps=False)
    inside = [(2.58, 0.176), (2.68, 0.11), (2.79, 0.07), (2.8, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), inside, BRASS.shaded(0.35), 28, caps=False)
    with t.fine():
        for z, r in ((2.64, 0.1415), (2.652, 0.1375)):
            t.turned(
                (x, 0, 0),
                (x, 0, 1),
                [(z - 0.004, r - 0.001), (z, r + 0.0025), (z + 0.004, r - 0.003)],
                BRASS,
                40,
                caps=False,
            )
        t.tube((x, 0, 2.6), (x, 0, 2.8), 0.01, FORGED, 8)
        t.ball((x, 0, 2.578), 0.03, FORGED, 10)
    with t.both_sides():
        post = curved([(0.14, 2.475), (0.205, 2.52), (0.232, 2.63), (0.226, 2.78), (0.221, 2.9)], 4)
        t.bar([(x, p.x, p.y) for p in post], 0.05, 0.024, GEAR, (0, 1, 0))
        t.turned(
            (x, 0.2, 2.9),
            (x, 9, 2.9),
            [(0.0, 0.036), (0.042, 0.036), (0.05, 0.026), (0.056, 0.0)],
            GEAR,
            16,
        )
        with t.fine():
            for a in (-0.032, 0.032):
                nut(t, (x + a, 0.2, crest - 0.006), (0, 0.3, 1), FORGED, 0.012)
    yoke = [
        (x, -0.2, 2.9),
        (x, -0.08, 2.905),
        (x, -0.05, 2.872),
        (x, 0.05, 2.872),
        (x, 0.08, 2.905),
    ]
    t.bar([*yoke, (x, 0.2, 2.9)], 0.044, 0.03, GEAR)
    t.turned(
        (x, 0, 0),
        (x, 0, 1),
        [(2.85, 0.04), (2.9, 0.036), (2.91, 0.018), (2.925, 0.018), (2.928, 0.0)],
        GEAR,
        14,
    )
    with t.fine():
        arm = curved([(x, 0.25, 2.9), (x - 0.04, 0.27, 2.98), (x - 0.12, 0.27, 3.03)], 4)
        t.pipe(arm, 0.012, GEAR, 8, 0.0)
        ends = [(x - 0.12, 0.27, 3.03), (-0.9, 0.28, 2.93), (-1.55, 0.4, 2.9), (CAB[1], 0.42, 3.07)]
        t.pipe(curved(ends, 7), 0.0085, CORD, 6, 0.0)
        t.turned(
            (CAB[1], 0.42, 3.07),
            (9, 0.42, 3.07),
            [(0.0, 0.026), (0.01, 0.026), (0.014, 0.016), (0.03, 0.016)],
            BRASS,
            10,
        )


def fittings(t: Train) -> None:
    """What runs along her boiler: the brass rails on their posts, the pipes that bring sand before her wheels, the copper
    feed pipe over the board and the check valve it leads to."""
    rail = [
        (4.585, 0.545, 2.304),
        (-1.037, 0.545, 2.304),
        (-1.578, 0.62, 2.35),
        (CAB[1], 0.72, 2.35),
    ]
    with t.both_sides():
        for a, b, turns, ground in (
            (4.56, SMOKEBOX[0], (45.0, 50.5), SILVER),
            (SMOKEBOX[0], SLOPE[0], (45.0, 50.5), BLACK),
            (SLOPE[1], CAB[1], (54.0, 60.0), BLACK),
        ):
            with only_afar(t, ground, 0.55):
                quad = [
                    _on_boiler(x, turn, 0.003)
                    for x, turn in (
                        (a - 0.001, turns[0]),
                        (a - 0.001, turns[1]),
                        (b + 0.001, turns[1]),
                        (b + 0.001, turns[0]),
                    )
                ]
                t.face(quad, BRASS, _away(a, sum(turns) / 2))
        with t.fine():
            t.pipe(rail, 0.0195, BRASS, 10, 0.12)
            t.ball((4.588, 0.545, 2.304), 0.03, BRASS, 12)
            t.turned(
                (CAB[1], 0.72, 2.35),
                (9, 0.72, 2.35),
                [(0.0, 0.042), (0.01, 0.042), (0.016, 0.03), (0.03, 0.026)],
                BRASS,
                14,
            )
        for x in (4.28, 3.571, 2.86, 2.189, 1.02, 0.0, -0.979, -2.3):
            head = Vector((x, 0.545, 2.304)) if x > -1.0 else Vector((x, 0.684, 2.35))
            z, r = (BARREL[0], SHELL) if x > SMOKEBOX[0] else _boiler(x)
            out = Vector((0, head.y, head.z - z))
            reach = out.length - r
            foot = head - out.normalized() * reach
            post = [(0.0, 0.026), (0.008, 0.026), (0.012, 0.014), (reach - 0.024, 0.0115)]
            post += [(reach - 0.018, 0.02), (reach - 0.01, 0.028), (reach + 0.006, 0.031)]
            with t.fine():
                t.turned(
                    foot,
                    head,
                    [*post, (reach + 0.022, 0.024), (reach + 0.032, 0.0)],
                    BRASS,
                    10,
                    caps=False,
                )

        line = [_on_boiler(1.34, turn, 0.03) for turn in (27, 34)]
        line += [
            _on_boiler(1.42 + 0.0028 * (turn - 40), turn, 0.024)
            for turn in (42, 54, 66, 78, 90, 102)
        ]
        t.pipe(
            [*line, (1.66, 0.72, BOARDS + 0.06), (1.7, 0.75, BOARDS - 0.12)], 0.0205, GEAR, 10, 0.05
        )
        down = [
            (1.7, 0.75, BOARDS - 0.12),
            (1.8, 0.78, 1.2),
            (2.06, 0.815, 0.95),
            (2.19, 0.79, 0.66),
        ]
        t.pipe([*down, (2.17, 0.75, 0.13)], 0.0205, GEAR, 10, 0.1)
        with t.fine():
            for turn in (54, 90):
                at = _on_boiler(1.42 + 0.0028 * (turn - 40), turn, 0.024)
                t.turned(
                    at - Vector((0.03, 0, 0)),
                    at + Vector((9, 0, 0)),
                    [(0.0, 0.026), (0.06, 0.026)],
                    GEAR,
                    10,
                )
            t.turned(
                (1.688, 0.742, BOARDS),
                (1.688, 0.742, 9),
                [(0.0, 0.05), (0.008, 0.05), (0.012, 0.03), (0.03, 0.028)],
                GEAR,
                14,
            )

        feed = [
            (CAB[1], 0.847, 1.561),
            (0.7, 0.847, 1.561),
            (0.806, 0.881, 1.5),
            (0.806, 0.881, 1.3),
        ]
        t.pipe(feed, 0.034, PIPE, 12, 0.09)
        with t.fine():
            for x in (-0.55, -1.95):
                t.turned(
                    (x, 0.847, 1.561),
                    (9, 0.847, 1.561),
                    [(0.0, 0.036), (0.004, 0.05), (0.05, 0.05), (0.054, 0.036)],
                    BRASS,
                    8,
                )
            for x in (0.35, -1.25, -2.55):
                t.box((x - 0.012, x + 0.012), (0.8, 0.894), (BOARDS, 1.545), GEAR, 0.004)
                t.turned(
                    (x - 0.012, 0.847, 1.561),
                    (9, 0.847, 1.561),
                    [(0.0, 0.043), (0.024, 0.043)],
                    GEAR,
                    14,
                )
            t.turned(
                (0.806, 0.881, BOARDS),
                (0.806, 0.881, 9),
                [(0.0, 0.062), (0.01, 0.062), (0.014, 0.045), (0.026, 0.042)],
                BRASS,
                16,
            )
        t.turned(
            (CAB[1], 0.847, 1.561),
            (9, 0.847, 1.561),
            [(0.0, 0.056), (0.012, 0.056), (0.018, 0.042), (0.034, 0.038)],
            BRASS,
            16,
        )

        x, y = 1.693, 0.79
        t.pipe([(x, 0.8, 1.4), (x, y, 1.72)], 0.026, PIPE, 12)
        body = [(1.68, 0.032), (1.686, 0.05), (1.722, 0.05), (1.728, 0.036), (1.745, 0.036)]
        body += [(1.76, 0.056), (1.8, 0.068), (1.86, 0.068), (1.89, 0.054), (1.896, 0.06)]
        body += [
            (1.916, 0.06),
            (1.922, 0.044),
            (1.94, 0.03),
            (1.948, 0.018),
            (1.966, 0.016),
            (1.97, 0.0),
        ]
        t.turned((x, y, 0), (x, y, 1), body, BRASS, 22, caps=False)
        at, way = _on_boiler(x, 83.0), _away(x, 83.0)
        neck = [(0.0, 0.082), (0.014, 0.082), (0.02, 0.046), (0.09, 0.044)]
        t.turned(at, at + way, neck, BRASS, 20, caps=False)
        with t.fine():
            for p in around(at + way * 0.014, tuple(way), 0.064, 6, 30.0):
                nut(t, p, tuple(way), BRASS, 0.01)


OUTSIDE = 1.02
"""How far out the bead along her fenders runs over the tops of the wheels."""


def boards(t: Train) -> None:
    """The running boards under a brass edge with the brackets that carry them, and over the wheels the black fenders,
    beaded with brass: one long one over the last three pairs and one of its own over the first."""
    back, front = CAB[1], 2.834
    low, top = BOARDS - 0.07, BOARDS

    def inner(x: float) -> float:
        z, r = _boiler(x)
        return math.sqrt(max(0.0, r**2 - (top - z) ** 2)) - 0.015

    with t.both_sides():
        stops = [front, SLOPE[0], SLOPE[1], back]
        plan = [(x, inner(x)) for x in stops]
        plate = [(front, inner(front)), (front, BOARD_OUT - 0.02), (back - 0.04, BOARD_OUT - 0.02)]
        t.sheet("top", [*plate, (back - 0.04, inner(back)), *plan[2:0:-1]], (low, top), PLATE)
        with only_afar(t, DEEP, 0.55):
            t.box(
                (back - 0.04, front + 0.008),
                (BOARD_OUT - 0.02, BOARD_OUT - 0.006),
                (low - 0.008, top + 0.0005),
                BRASS,
            )
            t.box(
                (front - 0.02, front + 0.008),
                (0.62, BOARD_OUT - 0.02),
                (low - 0.008, top + 0.0005),
                BRASS,
            )
        with t.fine():
            t.box(
                (back - 0.04, front + 0.014),
                (BOARD_OUT - 0.024, BOARD_OUT),
                (top - 0.03, top + 0.0065),
                BRASS,
                0.005,
            )
            t.box(
                (front - 0.022, front + 0.016),
                (0.62, BOARD_OUT),
                (top - 0.03, top + 0.0065),
                BRASS,
                0.005,
            )
        with t.fine():
            for x in (1.42, 0.02, -1.4):
                t.box(
                    (x - 0.003, x + 0.003),
                    (inner(x) + 0.02, BOARD_OUT - 0.02),
                    (top, top + 0.0012),
                    PLATE.shaded(0.45),
                )
                spots = [
                    (x + a, y.y, top)
                    for a in (-0.035, 0.035)
                    for y in spaced((0, inner(x) + 0.08), (0, 1.02), 0.09)
                ]
                heads(t, spots, (0, 0, 1), PLATE.shaded(1.25), 0.01)
            rows = [(p.x, 1.035, top) for p in spaced((front - 0.05, 0), (back + 0.05, 0), 0.14)]
            heads(t, rows, (0, 0, 1), PLATE.shaded(1.25), 0.009)
            strip = [(x, inner(x) + 0.04) for x in stops]
            curb = [*[(x, y - 0.05) for x, y in strip], *strip[::-1]]
            t.sheet("top", curb, (top, top + 0.06), GEAR)
        for x in (2.6, 1.129, 0.45, -0.546, -1.91, -2.66):
            y = inner(x)
            arm = [(y - 0.02, low), (1.04, low), (1.04, low - 0.03), (y + 0.16, low - 0.07)]
            arm += [(y + 0.02, low - 0.2), (y - 0.1, low - 0.22)]
            if x != 1.129:
                t.sheet("front", arm, (x - 0.012, x + 0.012), GEAR)

        long = [
            *_over(DRIVERS[3], 186.0, 90.0, 16),
            *_over(DRIVERS[1], 90.0, -6.0, 16),
        ]
        for line, wide in ((long, OUTSIDE), (_over(DRIVERS[0], 184.0, -2.0, 28), 0.945)):
            edge = []
            for _, z in line:
                share = min(1.0, max(0.0, (z - 0.94) / 0.31))
                share = share * share * (3 - 2 * share)
                edge.append(0.887 + (wide - 0.887) * share)
            for k in range(len(line) - 1):
                (a, b), (c, d) = line[k], line[k + 1]
                e, f = edge[k], edge[k + 1]
                up = (Vector((d - b, 0, a - c)) * (-1 if c > a else 1)).normalized()
                up = up if up.z > 0 or abs(up.z) < 0.02 else -up
                quad = [
                    Vector((a, 0.6, b)),
                    Vector((c, 0.6, d)),
                    Vector((c, f, d)),
                    Vector((a, e, b)),
                ]
                middle = Vector((x_near(line, k), 0, DRIVER_R))
                away = sum(quad, Vector()) / 4 - middle
                away.y = 0
                t.face(quad, BLACK, away)
                t.face([p - away.normalized() * 0.008 for p in quad], SOOTY, -away)
            rim = [(x, y + 0.004, z) for (x, z), y in zip(line, edge, strict=True)]
            with only_afar(t, BLACK, 0.5):
                t.bar(
                    [p - Vector((0, 0.007, 0)) for p in map(Vector, rim)],
                    0.066,
                    0.004,
                    BRASS,
                    (0, 1, 0),
                )
            with t.fine():
                t.bar(rim, 0.034, 0.014, BRASS, (0, 1, 0))
            back_ = [(x, 0.605, z - 0.02) for x, z in line]
            with t.fine():
                t.bar(back_, 0.04, 0.01, SOOTY, (0, 1, 0))
        for x, z, y in ((0.0, 1.266, 0.8), (-1.9, 1.266, 0.8), (1.4, 1.26, 0.8)):
            t.box((x - 0.02, x + 0.02), (y - 0.02, y + 0.02), (z, low + 0.002), GEAR)


def x_near(line: Sequence[tuple[float, float]], k: int) -> float:
    """The x a fender's piece bends about."""
    middle = (line[k][0] + line[k + 1][0]) / 2
    if line[0][0] < DRIVERS[1] and DRIVERS[3] < middle < DRIVERS[1]:
        return middle
    return min(DRIVERS, key=lambda x: abs(x - middle))


def _over(x: float, a: float, b: float, n: int) -> list[tuple[float, float]]:
    """The line of a fender round the wheel at x."""
    r = 0.662
    return [
        (x + r * math.cos(math.radians(w)), DRIVER_R + r * math.sin(math.radians(w)))
        for w in (a + (b - a) * i / n for i in range(n + 1))
    ]


def front_end(t: Train) -> None:
    """The deck the smokebox stands in, the timber beam with a link-and-pin drawhead, and the pilot of level bars bent round
    a middle rib, with the irons that carry it."""
    z0, z1 = 0.99, DECK
    skin = math.sqrt(SHELL**2 - (BARREL[0] - z1) ** 2) - 0.01
    with t.both_sides():
        t.boards(
            "top",
            (3.13, BEAM[0]),
            (skin, 0.76),
            (z0 + 0.03, z1),
            4,
            PLATE,
            seed=4,
            spread=0.05,
            groove=0.004,
        )
        t.box((3.1, BEAM[0]), (0.7, 0.765), (0.93, 1.03), GEAR, 0.006)
        t.box((3.1, 3.18), (0.4, 0.76), (0.9, 1.02), GEAR, 0.006)
        for x in (3.6, 4.2):
            t.box((x - 0.04, x + 0.04), (0.3, 0.72), (0.94, 1.021), GEAR)
        with t.fine():
            spots = [(x.x, y, z1) for x in spaced((3.2, 0), (4.58, 0), 0.23) for y in (0.5, 0.71)]
            heads(t, spots, (0, 0, 1), FORGED, 0.01)
    a, b = BEAM
    t.box((a, b), (-CAB_OUT, CAB_OUT), (0.818, 1.14), FLAT, 0.012)
    with t.both_sides():
        t.box(
            (a - 0.004, b + 0.005), (CAB_OUT - 0.05, CAB_OUT + 0.006), (0.812, 1.146), GEAR, 0.008
        )
        with t.fine():
            nut(t, ((a + b) / 2, CAB_OUT + 0.006, 0.98), (0, 1, 0), FORGED, 0.03)
            for y in (0.44, 0.78):
                shape = [(0.0, 0.05), (0.008, 0.05), (0.014, 0.042)]
                t.turned((b, y, 0.98), (9, y, 0.98), shape, GEAR, 18)
                nut(t, (b + 0.01, y, 0.98), (1, 0, 0), FORGED, 0.028)
            for y in (0.3, 0.62, 0.94):
                nut(t, ((a + b) / 2, y, 1.14), (0, 0, 1), FORGED, 0.02)
    lined(
        t,
        "front",
        b,
        panel((-CAB_OUT + 0.075, CAB_OUT - 0.075), (0.845, 1.113), 0.02, 2),
        [(0.0, 0.011, WHITE), (0.011, 0.055, FLAT)],
        FLAT,
        share=1.3,
    )

    x, middle = b, 0.98
    head = Paint((48, 48, 52), "iron")
    t.box((x, x + 0.035), (-0.2, 0.2), (0.85, 1.11), head, 0.008)
    rows = [
        [(u, -v, middle - w), (u, v, middle - w), (u, v, middle + w), (u, -v, middle + w)]
        for u, v, w in ((x + 0.035, 0.1, 0.07), (x + 0.11, 0.105, 0.072), (x + 0.165, 0.144, 0.09))
    ]
    t.loft(rows, head)
    face = x + 0.165
    t.sheet(
        "front",
        rect(-0.144, 0.144, middle - 0.09, middle + 0.09, 0.03, 3),
        (face, face + 0.028),
        head,
        [rect(-0.092, 0.092, middle - 0.042, middle + 0.042, 0.02, 2)],
        bevel=0.005,
    )
    t.box((face - 0.03, face - 0.02), (-0.092, 0.092), (middle - 0.042, middle + 0.042), SOOT)
    with t.fine():
        for y in (-0.165, 0.165):
            for z in (0.885, 1.075):
                nut(t, (x + 0.035, y, z), (1, 0, 0), FORGED, 0.018)
        t.tube((face - 0.05, 0, middle - 0.13), (face - 0.05, 0, middle + 0.14), 0.02, FORGED, 12)
        t.pipe(
            around((face - 0.05, 0, middle + 0.165), (0, 1, 0), 0.03, 12),
            0.0085,
            FORGED,
            6,
            0.0,
            closed=True,
        )
        t.links(
            [
                (face - 0.05, 0.0, middle + 0.14),
                (x + 0.06, 0.1, middle + 0.11),
                (x + 0.03, 0.17, middle + 0.16),
            ],
            FORGED,
            0.04,
            0.0045,
        )

    base, wide = 4.7, 0.99
    bars = 7
    levels = [0.137 + 0.1025 * k for k in range(bars)]
    nose = [5.4 - 0.062 * k - 0.0035 * k * k for k in range(bars)]
    iron = Paint((38, 38, 42), "gloss")
    for k, (z, tip) in enumerate(zip(levels, nose, strict=True)):
        half = [
            (base, wide),
            (base + 0.12, wide - 0.05),
            (tip - 0.1, 0.13),
            (tip - 0.035, 0.045),
            (tip - 0.02, 0.0),
        ]
        line = [Vector(p) for p in rounded(half, [0, 0.1, 0.06, 0.03, 0], 3)]
        line = [(p.x, p.y) for p in line]
        whole = [*line, *[(u, -v) for u, v in line[-2::-1]]]
        section = [
            (0.0, z),
            (0.026, z + 0.008),
            (0.03, z + 0.032),
            (0.026, z + 0.056),
            (0.0, z + 0.064),
        ]
        plan = whole[::-1]
        t.coping(plan, lambda u, v, s=section: s, iron, iron.shaded(0.7), thick=0.03)
        if k == 0:
            shoe = [(0.0, z - 0.026), (0.034, z - 0.024), (0.036, z - 0.004), (0.0, z)]
            t.coping(plan, lambda u, v, s=shoe: s, GEAR, thick=0.05)
    with t.both_sides():
        foot = [(base + 0.02, wide - 0.05, 0.13), (base + 0.02, wide - 0.05, 0.83)]
        t.bar(foot, 0.035, 0.07, GEAR, (1, 0, 0))
        for share in (0.36, 0.7):
            rib = []
            for z, tip in zip(levels, nose, strict=True):
                u, v = (
                    base + 0.12 + (tip - 0.1 - base - 0.12) * share,
                    wide - 0.05 + (0.13 - wide + 0.05) * share,
                )
                rib.append((u - 0.02, v - 0.02, z + 0.032))
            t.bar([rib[0], rib[-1]], 0.05, 0.024, GEAR, (1, 0.5, 0))
            with t.fine():
                way = Vector((0.78, tip - base, 0)).normalized()
                for u, v, z in rib:
                    spot = Vector((u, v, z)) + way * 0.055
                    t.bolts([spot], tuple(way), FORGED, 0.013)
        stay = [(BEAM[1] - 0.02, 0.34, 0.83), (5.1, 0.14, 0.2)]
        t.bar(stay, 0.05, 0.022, GEAR, (0, 1, 0))
    rib = [(tip + 0.008, 0, z + 0.03) for z, tip in zip(levels, nose, strict=True)]
    t.bar([(rib[0][0], 0, 0.115), *rib, (BEAM[1] + 0.005, 0, 0.9)], 0.07, 0.016, GEAR, (1, 0, 0.4))
    with t.fine():
        t.bolts([Vector(p) + Vector((0.008, 0, 0.003)) for p in rib], (1, 0, 0.5), FORGED, 0.014)


EAVES, CROWN = 3.203, 3.37
SPAN = ((-5.253, -2.488), 1.238)
"""How far the cab's roof reaches along, and to each side."""
FLOOR = 1.16
"""Where the enginemen stand, between the seats."""
SHELF = 1.42
INSIDE = CAB_OUT - 0.045


def _roof_height(y: float) -> float:
    """How high the outside of the cab's roof is, y metres from its middle: a flat arch."""
    half, rise = SPAN[1], CROWN - EAVES
    r = (half**2 + rise**2) / (2 * rise)
    return CROWN - r + math.sqrt(r**2 - y**2)


def _roof(t: Train) -> None:
    """The arched roof in its maroon paint, three lengths of tin with seams standing between them, on a black cornice, with
    a hatch to let the heat out."""
    (rear, ahead), half = SPAN
    ys = [-half + 2 * half * i / 18 for i in range(19)]
    stops = [ahead, -3.26, -4.32, rear]
    for k, (a, b) in enumerate(pairwise(stops)):
        with t.tinted(patches(0.55, 0.09, 5.0 * k)):
            for (p, q), (y, w) in product(
                pairwise([a + (b - a) * i / 4 for i in range(5)]), pairwise(ys)
            ):
                skin = [(p, y), (q, y), (q, w), (p, w)]
                t.face([(m, n, _roof_height(n)) for m, n in skin], ROOF, (0, 0, 1))
    seam = ROOF.shaded(0.72)
    for x in stops[1:-1]:
        t.bar([(x, y, _roof_height(y) + 0.004) for y in ys], 0.028, 0.014, seam)
    edge = [(y, _roof_height(y)) for y in ys]
    beneath = [(y, z - 0.07) for y, z in edge[::-1]]
    for x, way in ((ahead, 1), (rear, -1)):
        rim = [(x, y, z) for y, z in (*edge, *beneath)]
        for i in range(18):
            quad = [rim[i], rim[i + 1], rim[36 - i], rim[37 - i]]
            t.face(quad, ROOF.shaded(0.82), (way, 0, 0))
        with t.fine():
            t.bar([(x + way * 0.006, y, z - 0.02) for y, z in edge], 0.012, 0.02, DEEP)
    with t.both_sides():
        t.face(
            [
                (rear, half, EAVES),
                (ahead, half, EAVES),
                (ahead, half, EAVES - 0.07),
                (rear, half, EAVES - 0.07),
            ],
            ROOF.shaded(0.82),
            (0, 1, 0),
        )
        with t.fine():
            t.box(
                (rear, ahead),
                (half - 0.002, half + 0.01),
                (EAVES - 0.042, EAVES - 0.014),
                DEEP,
                0.004,
            )
            rows = [
                (x.x, half - 0.045, _roof_height(half - 0.045))
                for x in spaced((rear + 0.06, 0), (ahead - 0.06, 0), 0.16)
            ]
            heads(t, rows, (0, 0.2, 1), ROOF.shaded(0.85), 0.009)
        inside = [*[y for y in ys[9:] if y < INSIDE - 0.02], INSIDE]
        for (a, b), (c, d) in pairwise([(y, _roof_height(y) - 0.07) for y in (*inside, half)]):
            under = GREEN if a < INSIDE else ROOF.shaded(0.6)
            t.face([(rear, a, b), (ahead, a, b), (ahead, c, d), (rear, c, d)], under, (0, 0, -1))
        with t.fine():
            for x in (rear + 0.05, -4.55, -3.8, -3.05):
                line = [(x, y, _roof_height(y) - 0.092) for y in inside]
                t.bar(line, 0.045, 0.045, GREEN.shaded(0.84))
    x0, x1, wide = -4.13, -3.45, 0.36
    ridge = [(y, _roof_height(y)) for y in (-wide, -wide / 2, 0.0, wide / 2, wide)]
    for (a, b), (c, d) in pairwise(ridge):
        lift = 0.055
        t.face(
            [(x0, a, b + lift), (x1, a, b + lift), (x1, c, d + lift), (x0, c, d + lift)],
            ROOF.shaded(0.94),
            (0, 0, 1),
        )
        for x, way in ((x0, -1), (x1, 1)):
            t.face(
                [(x, a, b), (x, c, d), (x, c, d + lift), (x, a, b + lift)],
                ROOF.shaded(0.75),
                (way, 0, 0),
            )
    for y in (-wide, wide):
        z = _roof_height(y)
        t.face(
            [(x0, y, z), (x1, y, z), (x1, y, z + 0.055), (x0, y, z + 0.055)],
            ROOF.shaded(0.75),
            (0, y, 0),
        )
    with t.fine():
        for y in (-wide * 0.6, wide * 0.6):
            t.box(
                (x1 - 0.02, x1 + 0.05),
                (y - 0.03, y + 0.03),
                (_roof_height(y) + 0.006, _roof_height(y) + 0.018),
                FORGED,
                0.003,
            )
        t.pipe(
            [
                (x0 + 0.03, -0.06, CROWN + 0.055),
                (x0 + 0.03, -0.06, CROWN + 0.09),
                (x0 + 0.03, 0.06, CROWN + 0.09),
                (x0 + 0.03, 0.06, CROWN + 0.055),
            ],
            0.008,
            FORGED,
            6,
            0.015,
        )


def _sash(t: Train, name: str, at: float, u: tuple[float, float], v: tuple[float, float]) -> None:
    """A window of two panes by two in its frame, on a wall whose outside is at `at`; seen from inside too."""
    way = 1 if at > 0 or name == "front" else -1
    plane = "side" if name in ("left", "right") else "front"

    def lay(a: float, b: float) -> tuple[float, float]:
        return min(at + way * a, at + way * b), max(at + way * a, at + way * b)

    t.sheet(
        plane,
        rect(u[0] - 0.003, u[1] + 0.003, v[0] - 0.003, v[1] + 0.003),
        lay(-0.03, -0.026),
        WINDOW,
    )
    middle, half = (sum(p) / 2 for p in (u, v)), 0.011
    a, b = middle
    wood = BLACK.shaded(1.12)
    with t.fine():
        frame = [(-0.034, -0.016), (-0.03, -0.006), (-0.004, -0.006), (0.0, -0.016)]
        t.moulding(
            name, at, rect(u[0] + 0.036, u[1] - 0.036, v[0] + 0.036, v[1] - 0.036), frame, wood
        )
    ring = rect(u[0] + 0.035, u[1] - 0.035, v[0] + 0.035, v[1] - 0.035)
    t.sheet(plane, rect(u[0], u[1], v[0], v[1]), lay(-0.038, -0.016), wood, [ring])
    t.sheet(plane, rect(a - half, a + half, v[0] + 0.03, v[1] - 0.03), lay(-0.036, -0.015), wood)
    t.sheet(plane, rect(u[0] + 0.03, u[1] - 0.03, b - half, b + half), lay(-0.036, -0.0145), wood)


def _name(t: Train) -> None:
    """Her name in white on both sides of the cab, in an oblong whose ends run out into brackets, inside a white line."""
    middle, z = -3.779, 1.705
    lines = panel((-4.758, -2.799), (1.545, 1.865), 0.02, 3)
    half, high = 0.79, 0.112
    end = arc(half + 0.02, high / 2, high / 2, 90.0, 0.0, 6)
    end += arc(half + 0.02 + high, high / 2, high / 2, 180.0, 270.0, 6)[1:]
    end += [(u, -v) for u, v in end[-2::-1]]
    for name, s in (("left", 1), ("right", -1)):
        at = s * CAB_OUT
        lined(t, name, at, lines, [(0.0, 0.016, WHITE), (0.016, 0.06, BLACK)], BLACK, share=1.4)
        with t.fine():
            inner = panel((middle - half, middle + half), (z - high, z + high), 0.012, 2)
            t.lining(name, at, inner(0.0055), 0.011, WHITE)
            for way in (-1, 1):
                t.lining(
                    name,
                    at,
                    [(middle + way * u, z + v) for u, v in end],
                    0.0095,
                    WHITE,
                    closed=False,
                )
        with t.faint(BLACK, 0.45):
            t.lettering(
                "CONSOLIDATION",
                name,
                at + s * 0.001,
                (middle, z),
                0.135,
                WHITE,
                "clarendon",
                1.42,
                bold=0.004,
            )


def cab(t: Train) -> None:
    """The wooden cab in black gloss: three sashes a side between moulded posts, panels under them, her name in white along
    the foot, and in front a door out to each running board and two small windows over the boiler."""
    back, front = CAB
    out, low, top = CAB_OUT, 1.377, 3.18
    sashes = [(-4.717, -4.153), (-4.055, -3.491), (-3.393, -2.828)]
    sill, head = 2.218, 3.036
    dark, light = BLACK.shaded(0.72), BLACK.shaded(1.3)
    with t.both_sides():
        holes = [rect(a, b, sill, head) for a, b in sashes]
        t.sheet("side", rect(back, front, low, top), (out - 0.02, out), BLACK, holes)
        t.sheet(
            "side",
            rect(back + 0.03, front - 0.03, low, top),
            (out - 0.045, out - 0.02),
            GREEN,
            holes,
        )
        for a, b in sashes:
            _sash(t, "left", out, (a, b), (sill, head))
            with t.fine():
                edge = [(-0.013, 0.0), (-0.009, 0.009), (0.007, 0.007), (0.013, 0.0)]
                t.moulding(
                    "left", out, rect(a - 0.012, b + 0.012, sill - 0.012, head + 0.012), edge, light
                )
                sunk = [
                    (-0.02, 0.0),
                    (-0.015, 0.011),
                    (-0.003, 0.009),
                    (0.004, 0.0),
                    (0.012, 0.004),
                    (0.02, 0.0),
                ]
                t.moulding(
                    "left",
                    out,
                    rect(a + 0.03, b - 0.03, 1.99, 2.158),
                    sunk,
                    [light, light, dark, BLACK, BLACK],
                )
        with t.fine():
            for x, wide in (
                (back + 0.05, 0.085),
                (-4.104, 0.062),
                (-3.442, 0.062),
                (front - 0.045, 0.08),
            ):
                t.box(
                    (x - wide / 2, x + wide / 2),
                    (out, out + 0.014),
                    (1.964, 3.09),
                    BLACK,
                    0.005,
                    light,
                )
                t.box(
                    (x - wide / 2 - 0.012, x + wide / 2 + 0.012),
                    (out, out + 0.022),
                    (3.03, 3.052),
                    BLACK,
                    0.005,
                    light,
                )
        t.box(
            (back - 0.012, front + 0.012),
            (out - 0.01, out + 0.024),
            (1.906, 1.95),
            BLACK,
            0.008,
            light,
        )
        t.box(
            (back - 0.012, front + 0.012),
            (out - 0.02, out + 0.018),
            (low - 0.03, low + 0.045),
            BLACK,
            0.008,
            light,
        )
        t.box((back - 0.012, front + 0.012), (out, out + 0.03), (3.075, 3.12), BLACK, 0.008, light)
        t.box(
            (back - 0.012, front + 0.012),
            (out - 0.02, out + 0.056),
            (3.12, 3.17),
            BLACK,
            0.014,
            light,
        )
        with t.faint(BLACK, 0.7):
            t.box((back - 0.012, front + 0.012), (out + 0.03, out + 0.0312), (3.088, 3.106), WHITE)
    _name(t)

    crown = [(y, _roof_height(y) - 0.068) for y in (out, 0.8, 0.4, 0.0, -0.4, -0.8, -out)]
    hug = arc(0.0, WAIST[0], WAIST[1] + 0.002, 209.0, -29.0, 40)
    wall = [(-out, low), *hug, (out, low), *crown]
    doors = [rect(*sorted((s * 0.83, s * 1.066)), 2.246, 3.018) for s in (-1, 1)]
    small = [rect(*sorted((s * 0.13, s * 0.6)), 2.74, 3.06) for s in (-1, 1)]
    t.sheet("front", wall, (front - 0.02, front), BLACK, doors + small)
    lining = [(max(-out + 0.03, min(out - 0.03, a)), b) for a, b in wall]
    t.sheet("front", lining, (front - 0.045, front - 0.02), GREEN, doors + small)
    for hole in doors + small:
        us, vs = zip(*hole, strict=True)
        _sash(t, "front", front, (min(us), max(us)), (min(vs), max(vs)))
        with t.fine():
            edge = [(-0.012, 0.0), (-0.008, 0.008), (0.006, 0.006), (0.012, 0.0)]
            t.moulding(
                "front",
                front,
                rect(min(us) - 0.011, max(us) + 0.011, min(vs) - 0.011, max(vs) + 0.011),
                edge,
                light,
            )
    with t.both_sides():
        with t.fine():
            edge = [(-0.018, 0.0), (-0.013, 0.01), (0.0, 0.007), (0.018, 0.0)]
            t.moulding("front", front, rect(0.845, 1.05, 1.62, 2.13), edge, light)
            t.lining("front", front, rect(0.79, 1.098, 1.49, 3.05), 0.006, SOOT)
            for z in (1.7, 2.3, 2.9):
                t.tube(
                    (front + 0.004, 1.1, z - 0.04), (front + 0.004, 1.1, z + 0.04), 0.012, FORGED, 8
                )
            t.turned(
                (front, 0.815, 2.19),
                (9, 0.815, 2.19),
                [
                    (0.0, 0.017),
                    (0.006, 0.017),
                    (0.01, 0.008),
                    (0.03, 0.02),
                    (0.045, 0.014),
                    (0.048, 0.0),
                ],
                BRASS,
                12,
            )
        t.box((front - 0.012, front + 0.03), (0.0, out + 0.02), (3.1, 3.13), BLACK, 0.006, light)
        t.box((back - 0.004, back + 0.05), (out - 0.09, out), (low, 3.2), BLACK, 0.006, light)
        arch = curved(
            [(out - 0.08, 2.72), (out - 0.1, 2.9), (out - 0.22, 3.03), (out - 0.45, 3.09)], 4
        )
        lintel = [
            *[(p.x, p.y) for p in arch],
            (0.0, 3.11),
            (0.0, CROWN - 0.068),
            (0.55, _roof_height(0.55) - 0.068),
            (out - 0.02, _roof_height(out) - 0.068),
        ]
        t.sheet("front", lintel, (back + 0.006, back + 0.032), BLACK)
        x, y = back - 0.041, out - 0.03
        t.tube((x, y, 1.555), (x, y, 2.304), 0.0165, BRASS, 12)
        with t.fine():
            for z in (1.555, 2.304):
                t.ball((x, y, z), 0.029, BRASS, 12)
                t.turned(
                    (back, y, z),
                    (x, y, z),
                    [(0.0, 0.03), (0.008, 0.03), (0.014, 0.015), (0.05, 0.014)],
                    BRASS,
                    10,
                )
        with t.fine():
            grab = [
                (front + 0.002, 1.1, 1.75),
                (front + 0.045, 1.1, 1.76),
                (front + 0.045, 1.1, 2.1),
                (front + 0.002, 1.1, 2.11),
            ]
            t.pipe(grab, 0.011, BRASS, 8, 0.02)
    _roof(t)


def footplate(t: Train) -> None:
    """Where her crew work: the sunken floor before the fire, the seats on their boxes at the windows, the backhead with its
    cocks, gauges and pipes, the tall reversing lever, and outside the steps up and the plate that falls to the tender."""
    back, front = CAB
    x = BACKHEAD
    t.boards(
        "top",
        (back - 0.02, x + 0.1),
        (-0.56, 0.56),
        (FLOOR - 0.035, FLOOR),
        7,
        FLOORING,
        seed=3,
        groove=0.004,
    )
    with t.both_sides():
        t.boards(
            "top",
            (back, front - 0.05),
            (0.56, INSIDE),
            (SHELF - 0.04, SHELF),
            4,
            FLOORING,
            seed=5,
            groove=0.004,
        )
        t.box((back, x + 0.2), (0.545, 0.565), (FLOOR - 0.03, SHELF), DEEP)
        for u in (back + 0.09, -3.55, front - 0.12):
            t.box((u - 0.04, u + 0.04), (0.5, CAB_OUT - 0.03), (1.27, 1.38), GEAR, 0.006)
        t.box((back + 0.01, front), (CAB_OUT - 0.06, CAB_OUT - 0.004), (1.3, 1.38), GEAR)
        t.box((-4.62, -3.96), (0.8, INSIDE), (SHELF, 1.8), GREEN.shaded(0.9), 0.008)
        t.box((-4.64, -3.94), (0.78, INSIDE), (1.8, 1.87), CUSHION, 0.024)
        with t.fine():
            sunk = [(-0.014, 0.0), (-0.01, 0.008), (0.01, 0.008), (0.014, 0.0)]
            t.moulding("right", 0.8, rect(-4.56, -4.02, 1.48, 1.74), sunk, GREEN)
            t.box((-4.66, -4.62), (0.84, INSIDE - 0.02), (1.95, 2.13), CUSHION, 0.015)
        pipe = [
            (front - 0.03, 0.847, 1.561),
            (-3.3, 0.89, 1.561),
            (-3.62, 0.89, 1.62),
            (-3.7, 0.89, 1.95),
        ]
        t.pipe([*pipe, (-3.72, 0.86, 2.12), (-3.72, 0.6, 2.35)], 0.027, PIPE, 10, 0.06)
        with t.fine():
            t.turned(
                (-3.7, 0.89, 1.72),
                (-3.7, 0.89, 9),
                [
                    (0.0, 0.035),
                    (0.01, 0.05),
                    (0.05, 0.05),
                    (0.06, 0.06),
                    (0.14, 0.06),
                    (0.15, 0.045),
                    (0.2, 0.045),
                    (0.21, 0.03),
                ],
                BRASS,
                16,
            )
            t.handwheel((-3.77, 0.89, 1.83), (-1, 0, 0), 0.05, FORGED, 4)
            t.tube((-3.7, 0.89, 1.83), (-3.77, 0.89, 1.83), 0.011, BRASS, 8)

        for z, u0, u1 in ((0.945, -4.575, -4.295), (0.553, -4.585, -4.285)):
            t.box(
                (u0, u1), (0.96, 1.135), (z - 0.012, z + 0.012), Paint((96, 97, 100), "iron"), 0.005
            )
            with t.fine():
                t.box((u0, u1), (0.955, 0.965), (z - 0.012, z + 0.05), GEAR)
                studs = [
                    (a.x, b, z + 0.012)
                    for a in spaced((u0 + 0.03, 0), (u1 - 0.03, 0), 0.05)
                    for b in (1.0, 1.045, 1.09)
                ]
                for p in studs:
                    t.turned(p, (p[0], p[1], 9), [(0.0, 0.011), (0.004, 0.0)], STEEL, 4, caps=False)
        for u in (-4.565, -4.305):
            t.bar([(u, 0.95, 1.32), (u, 0.95, 0.541)], 0.016, 0.045, FORGED, (1, 0, 0))
            with t.fine():
                for z in (1.3, 0.96, 0.57):
                    nut(t, (u, 0.959, z), (0, 1, 0), FORGED, 0.012)

    skin, z, r = Paint((40, 40, 43)), WAIST[0], WAIST[1] - 0.02
    shape = [(0.6, FLOOR), *arc(0.0, z, r, -38.0, 218.0, 44), (-0.6, FLOOR)]
    t.sheet("front", shape, (x, x + 0.03), skin)
    with t.fine():
        rows = around((x, 0, z), (-1, 0, 0), r - 0.045, 60)
        heads(t, [p for p in rows if p.z > FLOOR + 0.06], (-1, 0, 0), skin.shaded(1.5), 0.012)
        stays = [(x, b, c) for b in (-0.48, -0.32, 0.32, 0.48) for c in (1.3, 1.46, 1.62, 1.78)]
        heads(t, stays, (-1, 0, 0), skin.shaded(1.4), 0.011)

    def oval(v: float, wide: float, high: float, n: int = 28) -> Outline:
        return [(wide * a, v + high * b) for a, b in circle(0, 0, 1.0, n)]

    door = 1.56
    t.sheet("front", oval(door, 0.25, 0.19), (x - 0.028, x), FORGED, bevel=0.006)
    t.sheet("front", oval(door, 0.205, 0.15), (x - 0.05, x - 0.028), skin.shaded(1.25), bevel=0.006)
    with t.fine():
        for h in (door - 0.07, door + 0.07):
            t.box((x - 0.062, x - 0.048), (-0.02, 0.27), (h - 0.015, h + 0.015), FORGED, 0.003)
        t.tube((x - 0.042, 0.268, door - 0.12), (x - 0.042, 0.268, door + 0.12), 0.013, STEEL, 10)
        t.bar(
            [
                (x - 0.056, -0.13, door + 0.01),
                (x - 0.09, -0.17, door + 0.01),
                (x - 0.09, -0.29, door + 0.04),
            ],
            0.016,
            0.02,
            STEEL,
        )
        t.links(
            [
                (x - 0.066, -0.05, door + 0.1),
                (x - 0.1, -0.1, door + 0.12),
                (x - 0.12, -0.18, door + 0.23),
            ],
            STEEL,
            0.045,
            0.006,
        )
        t.pipe(
            around((x - 0.12, -0.18, 1.79), (1, 0, 0), 0.014, 10),
            0.0045,
            STEEL,
            6,
            0.0,
            closed=True,
        )
        for a in range(0, 360, 45):
            u, v = 0.0, door
            p = (
                x - 0.028,
                u + 0.228 * math.cos(math.radians(a + 20)),
                v + 0.172 * math.sin(math.radians(a + 20)),
            )
            t.bolts([p], (-1, 0, 0), FORGED, 0.01)
    t.box((x - 0.16, x), (-0.3, 0.3), (1.8, 1.815), FORGED, 0.004)
    oil_can(t, (x - 0.08, 0.17, 1.815), 1.15, COPPER, 60.0)
    oil_can(t, (x - 0.08, -0.02, 1.815), 0.9, BRASS, -100.0)

    with t.fine():
        gland = [
            (0.0, 0.075),
            (0.015, 0.075),
            (0.02, 0.048),
            (0.08, 0.046),
            (0.085, 0.06),
            (0.11, 0.06),
            (0.115, 0.022),
            (0.18, 0.022),
        ]
        t.turned((x, 0, 2.2), (x - 9, 0, 2.2), gland, BRASS, 18)
        t.bar(
            [(x - 0.16, 0.26, 2.23), (x - 0.16, 0.0, 2.2), (x - 0.17, -0.56, 2.13)],
            0.02,
            0.036,
            STEEL,
        )
        t.turned(
            (x - 0.17, -0.42, 2.148),
            (x - 0.17, -9, 1.0),
            [(0.0, 0.014), (0.02, 0.023), (0.08, 0.025), (0.14, 0.02), (0.15, 0.0)],
            OAKEN,
            12,
        )
        sweep = [
            (x - 0.14, -0.3 - 0.22 * math.sin(a), 1.99 + 0.24 * math.cos(a))
            for a in _turns(-10, 80, 7)
        ]
        t.bar(sweep, 0.012, 0.03, BRASS)
        t.tube((x - 0.07, -0.44, 2.7), (x - 0.07, 0.4, 2.7), 0.042, BRASS, 16)
        for y in (-0.44, 0.4):
            t.ball((x - 0.07, y, 2.7), 0.048, BRASS, 12)
        for y in (-0.2, 0.16):
            t.turned(
                (x - 0.04, y, 2.52),
                (x - 0.07, y, 2.7),
                [(0.0, 0.05), (0.02, 0.05), (0.03, 0.03), (0.17, 0.03)],
                BRASS,
                12,
            )
        for k, y in enumerate((-0.36, -0.12, 0.06, 0.32)):
            leaves = valve(t, (x - 0.1, y, 2.7), (-1, 0, 0), 0.045, 0.85, BRASS, FORGED)
            to = (x - 0.03, y * 1.6, 2.2 if k in (0, 3) else 2.0)
            t.pipe(
                [leaves, leaves - Vector((0, 0, 0.12)), to, (x - 0.02, y * 1.7, 1.25)],
                0.0105,
                COPPER,
                6,
                0.05,
            )
        glass(t, (x, 0.4, 1.96), 1, 0.27, -1.0, FLOOR + 0.03)
        for k in range(3):
            cock(t, (x, -0.42 - 0.03 * k, 2.02 - 0.095 * k), (-1, 0, 0), 1.0)
        t.turned(
            (x - 0.085, -0.46, 1.66),
            (x - 0.085, -0.46, 9),
            [(0.0, 0.012), (0.03, 0.07), (0.035, 0.07)],
            COPPER,
            14,
        )
        t.pipe(
            [
                (x - 0.085, -0.46, 1.67),
                (x - 0.085, -0.46, 1.5),
                (x - 0.04, -0.5, 1.4),
                (x - 0.04, -0.5, FLOOR),
            ],
            0.009,
            COPPER,
            6,
            0.04,
        )
    dial(t, (x - 0.02, -0.11, 2.9), (-1, 0, 0), 0.115, BRASS, 60.0)
    dial(t, (x - 0.02, 0.17, 2.87), (-1, 0, 0), 0.085, BRASS, -35.0)
    with t.fine():
        for y, z in ((-0.11, 2.9), (0.17, 2.87)):
            t.pipe(
                [(x - 0.03, y, z - 0.08), (x - 0.05, y, 2.76), (x - 0.06, y, 2.72)],
                0.009,
                COPPER,
                6,
                0.02,
            )
            t.box((x + 0.0, x + 0.03), (y - 0.02, y + 0.02), (2.55, z), FORGED)
        for y, big in ((-0.02, 1.0), (0.1, 0.8)):
            cup(t, (x + 0.08, y, 2.6), 1.5 * big)

        foot, top = (-4.02, -0.72, 1.3), (-4.1, -0.72, 2.42)
        t.bar([foot, top], 0.018, 0.06, STEEL, (1, 0, 0))
        t.turned(
            top,
            (-4.112, -0.72, 2.6),
            [(0.0, 0.018), (0.02, 0.024), (0.13, 0.024), (0.15, 0.014), (0.155, 0.0)],
            OAKEN,
            12,
        )
        t.bar([(-4.045, -0.72, 2.1), (-4.055, -0.72, 2.5)], 0.008, 0.012, STEEL, (1, 0, 0))
        rack = [
            (-4.02 + 0.76 * math.cos(math.radians(a)), 1.3 + 0.76 * math.sin(math.radians(a)))
            for a in range(70, 131, 5)
        ]
        for y in (-0.752, -0.688):
            t.bar([(p, y, q) for p, q in rack], 0.012, 0.05, FORGED)
        t.box((-4.53, -4.49), (-0.758, -0.682), (SHELF, 1.92), FORGED)
        t.box((-3.79, -3.75), (-0.758, -0.682), (SHELF, 2.02), FORGED)

    steel = Paint((118, 119, 122), "iron")
    plate = rounded(
        [(-4.86, -0.47), (-4.86, 0.47), (-5.24, 0.42), (-5.24, -0.42)], [0, 0, 0.08, 0.08], 4
    )
    with t.leaning((-4.86, 0, FLOOR + 0.006), (0.14, 0, 1)):
        t.sheet("top", [(u + 4.86, v) for u, v in plate], (0.0, 0.012), steel, bevel=0.004)
        with t.fine():
            for i, j in product(range(7), range(17)):
                u, v = -0.045 - 0.045 * i, -0.36 + 0.045 * j
                a = 0.009 if (i + j) % 2 else -0.009
                quad = [
                    (u - 0.011, v - a),
                    (u - a * 0.3, v + 0.004),
                    (u + 0.011, v + a),
                    (u + a * 0.3, v - 0.004),
                ]
                t.face([(p, q, 0.0132) for p, q in quad], steel.shaded(1.35), (0, 0, 1))
    with t.fine():
        for y in (-0.3, 0.3):
            t.box((-4.9, -4.78), (y - 0.035, y + 0.035), (FLOOR, FLOOR + 0.022), GEAR, 0.004)
            nut(t, (-4.81, y, FLOOR + 0.022), (0, 0, 1), FORGED, 0.013)


# The tender

TANK = ((-2.696, 2.742), 1.06)
"""How far the tender's tank reaches along and to each side, its own middle being 0."""
LEG = (-1.35, 0.56)
"""Where the hollow for the coal ends, and how far out of the middle each leg of the tank begins."""
SOLE, TOP, LIP = 1.083, 2.189, 2.391
"""The tender's floor, the top of its tank, and the lip of the collar round that."""
TRUCKS, AXLES, TENDER_R = (1.705, -1.705), 0.53, 0.374
HALF = 2.88
RUSTY = Paint((62, 60, 61), "matte")
GATE = Paint((74, 52, 36), "matte")


def _plan() -> list[tuple[float, float]]:
    """The line of the tank's outside seen from above, from the right leg's front round the back to the left one's."""
    (back, front), half = TANK
    left = [(front, half - 0.06), *arc(front - 0.06, half - 0.06, 0.06, 0.0, 90.0, 4)[1:]]
    left += arc(back + 0.3, half - 0.3, 0.3, 90.0, 180.0, 9)
    return left + [(x, -y) for x, y in reversed(left)]


def _flare(z: float) -> float:
    """How far the tank's collar leans out at a height."""
    return 0.086 * max(0.0, (z - TOP) / (LIP - TOP)) ** 1.5


def tank(t: Train) -> None:
    """The riveted water tank, a leg to each side of the coal, with the collar flaring out over it under a white bead, the
    hatch she takes water through and the boards that keep the coal in."""
    (back, front), half = TANK
    plan, skin = _plan(), Paint((40, 41, 45), "gloss")
    t.coping(plan, lambda x, y: [(0.0, SOLE), (0.0, TOP)], skin, thick=0.02)
    levels = [TOP, 2.24, 2.29, 2.34, LIP]
    rim = t.coping(plan, lambda x, y: [(_flare(z), z) for z in levels], skin, SOOTY, 0.012)
    lip = [r[-1] + Vector((0, 0, 0.004)) for r in rim]
    with only_afar(t, skin, 0.42):
        t.coping(plan, lambda x, y: [(_flare(z) + 0.001, z) for z in (LIP - 0.06, LIP)], WHITE)
    with only_afar(t, SOOTY, 0.42):
        t.coping(
            plan[::-1], lambda x, y: [(-_flare(z) + 0.013, z) for z in (LIP - 0.06, LIP)], WHITE
        )
    with t.fine():
        t.pipe(lip, 0.014, WHITE, 8, 0.0)
    with t.fine():
        for low, tall, proud in ((TOP - 0.03, 0.028, 0.006), (SOLE + 0.002, 0.05, 0.006)):
            t.coping(
                plan,
                lambda x, y, a=low, b=tall, c=proud: [
                    (0.0, a),
                    (c, a + 0.006),
                    (c, a + b - 0.006),
                    (0.0, a + b),
                ],
                skin,
                thick=0.006,
            )
        for z in (TOP - 0.016, SOLE + 0.027):
            line = strung([(x, y, z) for x, y in plan], 0.075)
            for p, q in pairwise(line):
                way = Vector((q.y - p.y, p.x - q.x, 0))
                if way.length > 1e-6:
                    out = way.normalized()
                    heads(t, [p + out * 0.006], out, skin.shaded(1.5), 0.0085)

    hollow = LEG[0]
    with t.both_sides():
        t.sheet("side", rect(hollow, front, SOLE, TOP), (LEG[1], LEG[1] + 0.015), SOOTY)
        t.sheet(
            "front",
            rounded([(LEG[1], SOLE), (half - 0.05, SOLE), (half - 0.05, TOP), (LEG[1], TOP)], 0.01),
            (front - 0.02, front),
            skin,
        )
        with t.fine():
            spots = [
                (front, y, z.z)
                for z in spaced((0, 0, SOLE + 0.06), (0, 0, TOP - 0.05), 0.075)
                for y in (LEG[1] + 0.03, half - 0.05)
            ]
            heads(t, spots, (1, 0, 0), skin.shaded(1.5), 0.0085)
    t.sheet("front", rect(-LEG[1], LEG[1], SOLE, TOP), (hollow, hollow + 0.015), SOOTY)
    stops = [back + 0.012, back + 0.03, back + 0.07, back + 0.14, back + 0.3]
    stops += [back + 0.3 + (hollow - back - 0.3) * i / 3 for i in range(1, 4)]

    def wide(x: float) -> float:
        return half - 0.3 + math.sqrt(max(0.0, 0.3**2 - max(0.0, back + 0.3 - x) ** 2)) - 0.01

    with t.tinted(patches(0.35, 0.16, 3.0)):
        for a, b in pairwise(stops):
            for c, d in pairwise([i / 3 for i in range(-3, 4)]):
                quad = [(a, c * wide(a)), (b, c * wide(b)), (b, d * wide(b)), (a, d * wide(a))]
                t.face([(p, q, TOP - 0.004) for p, q in quad], RUSTY, (0, 0, 1))
        for s in (-1, 1):
            for a, b in pairwise([hollow + (front - hollow) * i / 9 for i in range(10)]):
                y0, y1 = sorted((s * LEG[1], s * (half - 0.01)))
                t.face(
                    [
                        (a, y0, TOP - 0.004),
                        (b, y0, TOP - 0.004),
                        (b, y1, TOP - 0.004),
                        (a, y1, TOP - 0.004),
                    ],
                    RUSTY,
                    (0, 0, 1),
                )
    with t.fine():
        for x in (-2.35, hollow - 0.04):
            t.box(
                (x - 0.03, x + 0.03),
                (-half + 0.05, half - 0.05),
                (TOP - 0.004, TOP + 0.003),
                RUSTY.shaded(0.92),
            )
            heads(
                t,
                [(x, y.y, TOP + 0.003) for y in spaced((0, -0.96), (0, 0.96), 0.085)],
                (0, 0, 1),
                RUSTY.shaded(1.3),
                0.009,
            )
        for s in (-1, 1):
            heads(
                t,
                [
                    (x.x, s * (LEG[1] + 0.05), TOP - 0.003)
                    for x in spaced((hollow, 0), (front - 0.05, 0), 0.1)
                ],
                (0, 0, 1),
                RUSTY.shaded(1.3),
                0.009,
            )

    x = -1.907
    lid = Paint((54, 54, 58))
    t.turned((x, 0, 0), (x, 0, 1), [(TOP, 0.213), (2.33, 0.213)], lid.shaded(0.92), 40, caps=False)
    cover = [(2.322, 0.214), (2.322, 0.236), (2.362, 0.236), (2.37, 0.226), (2.379, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), cover, lid, 40, caps=False)
    with t.fine():
        ring = [(TOP - 0.004, 0.25), (TOP + 0.01, 0.25), (TOP + 0.01, 0.213)]
        t.turned((x, 0, 0), (x, 0, 1), ring, lid.shaded(0.85), 40, caps=False)
        for p in around((x, 0, TOP + 0.01), (0, 0, 1), 0.232, 16):
            nut(t, p, (0, 0, 1), lid.shaded(1.3), 0.01)
        grip = [
            (x - 0.09, 0.0, 2.374),
            (x - 0.085, 0.0, 2.43),
            (x + 0.085, 0.0, 2.43),
            (x + 0.09, 0.0, 2.374),
        ]
        t.pipe(grip, 0.0125, FORGED, 10, 0.03)
        t.box((x + 0.17, x + 0.29), (-0.028, 0.028), (2.366, 2.38), FORGED, 0.003)
        t.tube((x + 0.265, -0.05, 2.352), (x + 0.265, 0.05, 2.352), 0.014, FORGED, 10)
        t.links(
            [(x - 0.235, 0.0, 2.34), (x - 0.29, 0.04, 2.25), (x - 0.27, 0.09, TOP + 0.015)],
            FORGED,
            0.045,
            0.005,
        )

    for k in range(6):
        low = SOLE + 0.02 + 0.2 * k
        board = GATE.varied(random.Random(k + 3), 0.1)
        t.box(
            (2.6, 2.645),
            (-LEG[1] + 0.01, LEG[1] - 0.01),
            (low, low + 0.195),
            board,
            0.006,
            board.shaded(0.5),
        )
    with t.both_sides():
        t.box((2.645, 2.7), (LEG[1] - 0.07, LEG[1] + 0.004), (SOLE, 2.24), GEAR, 0.005)
        t.box((2.56, 2.6), (LEG[1] - 0.07, LEG[1] + 0.004), (TOP - 0.1, 2.24), GEAR)


def livery(t: Train) -> None:
    """The white lines round each side of the tank and the railroad's name on it."""
    half, skin = TANK[1], Paint((40, 41, 45), "gloss")
    ring = panel((-2.321, 2.667), (1.158, 2.114), 0.03, 3)
    for name, s in (("left", 1), ("right", -1)):
        lines = [(0.0, 0.03, WHITE), (0.03, 0.055, skin), (0.055, 0.069, WHITE)]
        lined(t, name, s * half, ring, lines, skin, share=1.0)
        with t.faint(skin, 0.12):
            t.lettering(
                "LEHIGH VALLEY",
                name,
                s * (half + 0.001),
                (0.138, 1.636),
                0.371,
                WHITE,
                "clarendon",
                3.93,
                bold=0.006,
            )


def ends(t: Train) -> None:
    """What stands on the tank's ends: the rungs and handles behind, the grab irons in front and the wheel of the hand
    brake."""
    (back, front), half = TANK
    iron = Paint((150, 152, 156), "iron")
    for z in (1.244, 1.498, 1.751, 2.004):
        rung = [
            (back + 0.004, -0.253, z),
            (back - 0.07, -0.253, z),
            (back - 0.07, -0.553, z),
            (back + 0.004, -0.553, z),
        ]
        t.pipe(rung, 0.0135, iron, 8, 0.03)
        with t.fine():
            t.turned(
                (back, -0.253, z), (back - 9, -0.253, z), [(0.0, 0.028), (0.008, 0.026)], FORGED, 10
            )
            t.turned(
                (back, -0.553, z), (back - 9, -0.553, z), [(0.0, 0.028), (0.008, 0.026)], FORGED, 10
            )
    with t.both_sides():
        for line in (
            [
                (back + 0.004, 0.714, 1.22),
                (back - 0.075, 0.714, 1.22),
                (back - 0.075, 0.714, 2.07),
                (back + 0.004, 0.714, 2.07),
            ],
            [
                (2.673, half - 0.004, 1.22),
                (2.673, half + 0.05, 1.22),
                (2.673, half + 0.05, 2.12),
                (2.673, half - 0.004, 2.12),
            ],
        ):
            t.pipe(line, 0.0135, iron, 8, 0.03)
            with t.fine():
                for p in (line[0], line[-1]):
                    way = (Vector(line[1]) - Vector(line[0])).normalized()
                    t.turned(p, Vector(p) + way, [(0.0, 0.03), (0.012, 0.028)], FORGED, 10)
    x, y = 2.79, 0.91
    t.tube((x, y, 0.8), (x, y, 2.6), 0.017, STEEL, 12)
    t.pipe(around((x, y, 2.59), (0, 0, 1), 0.156, 26), 0.015, FORGED, 8, 0.0, closed=True)
    with t.fine():
        for a in range(0, 360, 90):
            to = Vector((math.cos(math.radians(a + 20)), math.sin(math.radians(a + 20)), 0))
            t.bar(
                [Vector((x, y, 2.575)) + to * 0.02, Vector((x, y, 2.59)) + to * 0.15],
                0.026,
                0.012,
                FORGED,
            )
        t.turned(
            (x, y, 2.55),
            (x, y, 9),
            [(0.0, 0.03), (0.05, 0.034), (0.055, 0.018), (0.075, 0.018), (0.08, 0.0)],
            FORGED,
            14,
        )
        for z in (1.25, 2.13):
            t.box((front, x + 0.03), (y - 0.03, y + 0.03), (z - 0.014, z + 0.014), GEAR, 0.004)
        t.turned(
            (x, y, 1.12),
            (x, y, 9),
            [(0.0, 0.06), (0.03, 0.06), (0.034, 0.04), (0.05, 0.04)],
            FORGED,
            14,
        )
        t.bar([(x + 0.05, y - 0.02, 1.17), (x + 0.02, y - 0.16, 1.17)], 0.03, 0.012, FORGED)
        t.links([(x, y, 0.8), (x - 0.1, y - 0.08, 0.72), (2.1, 0.5, 0.62)], FORGED, 0.06, 0.007)


def tender_frame(t: Train) -> None:
    """The tender's frame of channel iron with its white line, the timber beams at both ends, the steps at the four corners
    and what couples her."""
    with t.both_sides():
        shape = [
            (0.945, SOLE),
            (1.025, SOLE),
            (1.025, SOLE - 0.02),
            (0.965, SOLE - 0.03),
            (0.965, 0.93),
            (1.025, 0.92),
            (1.025, 0.899),
            (0.945, 0.899),
        ]
        t.sheet("front", shape, (-2.74, 2.74), GEAR)
        t.box((-2.74, 2.74), (1.02, 1.035), (1.0, SOLE), FLAT, 0.004)
        with only_afar(t, FLAT, 0.24):
            t.box((-2.72, 2.72), (1.035, 1.0356), (1.002, 1.066), WHITE)
        with t.fine():
            t.box((-2.72, 2.72), (1.035, 1.038), (1.02, 1.036), WHITE)
        t.box((-2.74, 2.74), (0.25, 0.35), (0.85, 1.06), GEAR)
        for x in (*TRUCKS, 0.0, 0.7, -0.7):
            t.box((x - 0.06, x + 0.06), (0.0, 0.95), (0.87, 1.06), GEAR)
        with t.fine():
            spots = [(x.x, 1.035, 1.06) for x in spaced((-2.6, 0), (2.6, 0), 0.4)]
            t.bolts(spots, (0, 1, 0), FORGED, 0.013)
        for x in (2.615, -2.615):
            for z, wide in ((0.668, 0.115), (0.415, 0.127)):
                t.box(
                    (x - wide, x + wide),
                    (0.9, 1.094),
                    (z - 0.012, z + 0.012),
                    Paint((96, 97, 100), "iron"),
                    0.005,
                )
                with t.fine():
                    t.box((x - wide, x + wide), (0.895, 0.905), (z - 0.012, z + 0.045), GEAR)
                    for a, b in product((-0.07, -0.02, 0.03, 0.08), (0.95, 1.0, 1.05)):
                        t.turned(
                            (x + a, b, z + 0.012),
                            (x + a, b, 9),
                            [(0.0, 0.011), (0.004, 0.0)],
                            STEEL,
                            4,
                            caps=False,
                        )
            for a in (-0.105, 0.105):
                t.bar([(x + a, 0.89, 0.93), (x + a, 0.89, 0.403)], 0.016, 0.045, FORGED, (1, 0, 0))
    t.box((-2.74, 2.74), (-0.95, 0.95), (SOLE - 0.03, SOLE - 0.005), GEAR)
    t.box((-2.735, -2.3), (-1.03, 1.03), (SOLE - 0.006, SOLE + 0.002), FLAT)
    for a, b in ((2.73, HALF), (-HALF, -2.73)):
        t.box((a, b), (-1.06, 1.06), (0.829, 1.094), FLAT, 0.012)
        way = 1 if a > 0 else -1
        face = b if way > 0 else a
        with t.fine():
            for y in (-0.82, -0.46, 0.46, 0.82):
                t.turned(
                    (face, y, 0.96),
                    (face + way, y, 0.96),
                    [(0.0, 0.05), (0.008, 0.05), (0.014, 0.04)],
                    GEAR,
                    16,
                )
                nut(t, (face + way * 0.01, y, 0.96), (way, 0, 0), FORGED, 0.026)
        with t.both_sides():
            t.box((a - 0.005, b + 0.005), (1.02, 1.066), (0.823, 1.1), GEAR, 0.008)
    lined(
        t,
        "back",
        -HALF,
        panel((-0.985, 0.985), (0.858, 1.066), 0.02, 2),
        [(0.0, 0.011, WHITE), (0.011, 0.055, FLAT)],
        FLAT,
        share=1.3,
    )

    x, middle = -HALF, 0.8
    head = Paint((48, 48, 52), "iron")
    t.box((x - 0.035, x), (-0.21, 0.21), (0.68, 0.94), head, 0.008)
    rows = [
        [(u, -v, middle - w), (u, v, middle - w), (u, v, middle + w), (u, -v, middle + w)]
        for u, v, w in ((x - 0.035, 0.12, 0.08), (x - 0.13, 0.125, 0.084), (x - 0.27, 0.17, 0.115))
    ]
    t.loft(rows, head)
    a = x - 0.27
    t.sheet(
        "front",
        rect(-0.17, 0.17, middle - 0.115, middle + 0.115, 0.03, 4),
        (a - 0.03, a),
        head,
        [rect(-0.105, 0.105, middle - 0.05, middle + 0.05, 0.02, 3)],
        bevel=0.005,
    )
    t.box((a + 0.02, a + 0.03), (-0.105, 0.105), (middle - 0.05, middle + 0.05), SOOT)
    with t.fine():
        for y, z in product((-0.18, 0.18), (0.71, 0.91)):
            nut(t, (x - 0.035, y, z), (-1, 0, 0), FORGED, 0.018)
        t.tube((a + 0.05, 0, middle - 0.15), (a + 0.05, 0, middle + 0.17), 0.021, FORGED, 12)
        t.pipe(
            around((a + 0.05, 0, middle + 0.2), (0, 1, 0), 0.032, 14),
            0.009,
            FORGED,
            8,
            0.0,
            closed=True,
        )
        t.links(
            [
                (a + 0.05, 0.0, middle + 0.17),
                (x - 0.12, 0.1, middle + 0.13),
                (x - 0.03, 0.17, middle + 0.12),
            ],
            FORGED,
            0.04,
            0.0045,
        )
        with t.both_sides():
            hose = curved(
                [
                    (2.5, 0.5, 0.86),
                    (2.56, 0.5, 0.72),
                    (2.7, 0.52, 0.58),
                    (2.88, 0.55, 0.48),
                    (3.05, 0.56, 0.46),
                ],
                5,
            )
            t.pipe(hose, 0.038, HOSE, 12, 0.0)
            t.tube((2.5, 0.5, 0.92), (2.5, 0.5, 0.84), 0.045, BRASS, 14)
            t.tube((2.97, 0.558, 0.466), (3.05, 0.56, 0.46), 0.045, BRASS, 14)
        t.tube((HALF, 0, 0.95), (3.02, 0, 0.95), 0.05, FORGED, 12)
        t.box((HALF, HALF + 0.03), (-0.16, 0.16), (0.86, 1.05), head, 0.006)


def bogies(t: Train) -> None:
    """The two trucks with their arch bars: plate wheels, oil boxes with lids, and between the posts coil springs under the
    bolster; brakes hang on the one ahead."""
    disc, pale = Paint((44, 43, 45), "iron"), Paint((58, 58, 62), "iron")

    def dress() -> None:
        with t.fine():
            for r in (0.14, 0.24):
                bead = [(0.0, r + 0.012), (0.008, r), (0.0, r - 0.012)]
                t.turned((0, 0.092, 0), (0, 9, 0), bead, disc.shaded(1.25), 28, caps=False)

    for c in TRUCKS:
        for x in (c - AXLES, c + AXLES):
            t.wheels(x, TENDER_R, disc, 0, TREAD, TYRE, boss=0.09, sides=44, dress=dress)
        with t.moved(c):
            t.box((-0.18, 0.18), (-0.9, 0.9), (0.5, 0.645), GEAR, 0.008)
            t.box((-0.2, 0.2), (-0.9, 0.9), (0.24, 0.3), GEAR, 0.008)
            t.turned(
                (0, 0, 0.64),
                (0, 0, 9),
                [(0.0, 0.2), (0.06, 0.2), (0.08, 0.14), (0.24, 0.14)],
                GEAR,
                20,
            )
            for y in (-0.62, 0.62):
                t.box((-0.12, 0.12), (y - 0.06, y + 0.06), (0.64, 0.86), GEAR, 0.006)
            with t.both_sides():
                _truck_side(t, pale)
            if c > 0:
                for s in (-1, 1):
                    at = s * (AXLES - TENDER_R - 0.055)
                    t.box(
                        (at - 0.035, at + 0.035),
                        (-0.84, 0.84),
                        (0.3, 0.38),
                        Paint((88, 62, 42), "matte"),
                        0.008,
                    )
                    with t.both_sides():
                        shoe = arc(
                            s * AXLES,
                            TENDER_R,
                            TENDER_R + 0.012,
                            *((158.0, 200.0) if s > 0 else (22.0, -20.0)),
                            6,
                        )
                        back_ = arc(
                            s * AXLES,
                            TENDER_R,
                            TENDER_R + 0.055,
                            *((200.0, 158.0) if s > 0 else (-20.0, 22.0)),
                            6,
                        )
                        t.sheet("side", [*shoe, *back_], (0.69, 0.79), GEAR)
                        t.bar(
                            [(at, 0.66, 0.36), (at * 0.9, 0.66, 0.64)],
                            0.02,
                            0.03,
                            FORGED,
                            (1, 0, 0),
                        )


def _truck_side(t: Train, iron: Paint) -> None:
    """One side of a tender's truck about its middle."""
    y0, y1 = 0.955, 1.025
    top = [
        (-0.7, 0.495),
        (-0.36, 0.495),
        (-0.215, 0.672),
        (0.215, 0.672),
        (0.36, 0.495),
        (0.7, 0.495),
    ]
    low = [
        (-0.7, 0.472),
        (-0.37, 0.472),
        (-0.225, 0.238),
        (0.225, 0.238),
        (0.37, 0.472),
        (0.7, 0.472),
    ]
    for line, thick in ((top, 0.026), (low, 0.026)):
        t.bar([(u, (y0 + y1) / 2, v) for u, v in line], y1 - y0, thick, iron)
    t.box((-0.7, 0.7), (y0, y1), (0.206, 0.226), iron, 0.004)
    for s in (-1, 1):
        t.box(
            (s * 0.213 - 0.032, s * 0.213 + 0.032),
            (y0 + 0.005, y1 - 0.005),
            (0.25, 0.66),
            GEAR,
            0.006,
        )
        t.turned(
            (s * 0.086, 0.985, 0.3), (s * 0.086, 0.985, 9), [(0.0, 0.066), (0.195, 0.066)], SOOT, 14
        )
        with t.fine():
            t.coil(
                (s * 0.086, 0.985, 0.31),
                (s * 0.086, 0.985, 0.49),
                0.062,
                4,
                0.0125,
                iron.shaded(1.1),
            )
            nut(t, (s * 0.213, 0.99, 0.685), (0, 0, 1), FORGED, 0.018)
            nut(t, (s * 0.213, 0.99, 0.206), (0, 0, -1), FORGED, 0.018)
        t.box((s * AXLES - 0.125, s * AXLES + 0.125), (0.881, 1.04), (0.24, 0.46), iron, 0.02)
        with t.fine():
            for a in (-0.1, 0.1):
                nut(t, (s * AXLES + a, 0.99, 0.508), (0, 0, 1), FORGED, 0.017)
                t.tube((s * AXLES + a, 0.99, 0.2), (s * AXLES + a, 0.99, 0.5), 0.012, FORGED, 8)
                nut(t, (s * AXLES + a, 0.99, 0.206), (0, 0, -1), FORGED, 0.017)
            lid = [
                (s * AXLES - 0.092, 0.262),
                (s * AXLES + 0.092, 0.262),
                (s * AXLES + 0.092, 0.4),
                (s * AXLES + 0.05, 0.436),
                (s * AXLES - 0.05, 0.436),
                (s * AXLES - 0.092, 0.4),
            ]
            t.sheet("side", lid, (1.04, 1.054), iron.shaded(1.12), bevel=0.005)
            t.tube(
                (s * AXLES - 0.05, 1.052, 0.437), (s * AXLES + 0.05, 1.052, 0.437), 0.012, FORGED, 8
            )
            t.box(
                (s * AXLES - 0.012, s * AXLES + 0.012), (1.054, 1.064), (0.29, 0.34), FORGED, 0.003
            )
    t.box((-0.179, 0.179), (0.84, 1.045), (0.5, 0.645), iron, 0.012)
    with t.fine():
        t.bolts([(u, 1.045, 0.572) for u in (-0.12, 0.12)], (0, 1, 0), FORGED, 0.018)


def coal(t: Train) -> None:
    """Hard coal in lumps heaped over the hollow, run down towards the shovel, and the fireman's tools."""

    def top(x: float, y: float) -> float:
        across = max(0.0, 1.0 - (abs(y) / 1.0) ** 4)
        behind = min(1.0, max(0.0, (x + 1.5) / 0.5))
        ahead = 1.0 if x < 1.2 else max(0.0, 1.0 - ((x - 1.2) / 1.75) ** 1.6)
        heap = 0.46 * across * behind * (0.35 + 0.65 * ahead)
        return 2.1 + heap + 0.04 * math.sin(2.3 * x + 1.7 * y) * across

    black = COAL
    t.coal((-1.4, 2.6), (-0.97, 0.97), top, 7, (0.13, 0.24), black, 0.68, 0.6)
    rng = random.Random(5)
    for u, v in (
        (-1.52, -0.7),
        (-1.6, -0.45),
        (-1.5, 0.3),
        (-1.56, 0.62),
        (-1.68, 0.5),
        (-1.55, -0.2),
    ):
        t.lump((u, v, TOP + 0.025), rng.uniform(0.035, 0.06), black.varied(rng, 0.3), rng)
    with t.fine():
        ash = Paint((150, 118, 80), "matte")
        poker = [(-0.2, 0.86, 2.42), (1.2, 0.88, 2.4), (2.5, 0.9, 2.36)]
        t.pipe(poker, 0.014, FORGED, 8, 0.0)
        ring = around((2.555, 0.902, 2.358), (0, 0.2, 1), 0.05, 12)
        t.pipe(ring, 0.012, FORGED, 6, 0.0, closed=True)
        with t.moved(1.0, -0.5, top(1.0, -0.5) + 0.02, 158.0), t.moved(0, 0, 0, 14.0, "Y"):
            blade = [
                (0.0, -0.13),
                (0.26, -0.14),
                (0.34, -0.09),
                (0.34, 0.09),
                (0.26, 0.14),
                (0.0, 0.13),
            ]
            t.sheet("top", blade, (0.03, 0.038), Paint((122, 122, 126), "iron"))
            t.pipe(
                curved([(0.02, 0, 0.045), (-0.3, 0, 0.1), (-0.75, 0, 0.1)], 4), 0.0165, ash, 8, 0.0
            )
            t.tube((-0.75, -0.06, 0.1), (-0.75, 0.06, 0.1), 0.0165, ash, 8)


def engine() -> Train:
    t = Train()
    frames(t)
    pony(t)
    rods(t, drivers(t))
    valve_gear(t)
    cylinders(t)
    boiler(t)
    smokebox(t)
    stack(t)
    headlight(t)
    domes(t)
    bell(t)
    fittings(t)
    boards(t)
    front_end(t)
    cab(t)
    footplate(t)
    t.grime(0.26, 1.0, soot=0.16, chimney=3.709)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    t = Train()
    bogies(t)
    tender_frame(t)
    tank(t)
    livery(t)
    ends(t)
    coal(t)
    t.grime(0.3, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_consolidation", engine), ("tnd_consolidation", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
