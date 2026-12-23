"""The Sierra Railway's No. 3 with her tender, a ten-wheeler of the Rogers works of 1891, as she ran films and excursions
in the 1970s: black, lined in white, under a tall diamond stack.

Shapes, sizes and colours are the old game's drawing's (`SierraThree` and `SierraTender` in `trains.py`), measured off
photographs. Two of the 1970s, laid flat on her sides, her front and the planes of her gear, gave what that drawing left
out: where her cranks stand, the slide bars over the piston rod, the yoke that holds them, the pump, the injector, the
pipes, the maker's plates and the flags. Her left side is from pictures of the same years, and what is in the cab from one
of her backhead. Her tender carries coal in place of the films' logs, as the game's does. x is forward from each vehicle's
middle, y to its left and z up from the rails.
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
    heads,
    hose,
    leaf_spring,
    lined,
    nut,
    oil_can,
    only_afar,
    panel,
    side,
    valve,
)

BLACK = Paint((42, 43, 48), "gloss")
FLAT = Paint((44, 45, 50))
DEEP = Paint((26, 26, 30))
LIGHT = Paint((58, 59, 65))
SMOKE = Paint((60, 59, 62))
"""Her smokebox, which has no jacket and burns to a dull black."""
SOOTY = Paint((47, 46, 48), "matte")
SOOT = Paint((18, 17, 17), "matte")
GEAR = Paint((36, 35, 37), "iron")
FORGED = Paint((58, 58, 63), "iron")
WHITE = Paint((240, 238, 226))
RED = Paint((192, 38, 32), "gloss")
ROOF = Paint((74, 73, 75), "matte")
BOARD = Paint((56, 55, 56), "matte")
ROD = Paint((164, 166, 168))
TYRE = Paint((132, 130, 128), "iron")
TREAD = Paint((150, 146, 142), "iron")
PLATE = Paint((60, 60, 64), "matte")
BRASS = Paint((250, 196, 96), "metal")
"""Brighter than the kit's: standing upright it mirrors the ground."""
OILY = Paint((96, 84, 58), "metal")
"""Brass fittings that nobody polishes."""
DULL = Paint((186, 148, 80), "metal")
PIPE = Paint((112, 112, 116), "iron")
JACKET = Paint((136, 134, 130), "iron")
GREEN = Paint((112, 134, 92), "matte")
"""The inside of her cab."""
CHERRY = Paint((168, 46, 34))
"""The sashes of her cab, seen from inside."""
VARNISH = Paint((86, 44, 34))
FLOORING = Paint((104, 78, 52), "matte")
OAKEN = Paint((128, 84, 48))
CUSHION = Paint((56, 44, 38), "matte")
BARE = Paint((112, 106, 102), "iron")
"""The backhead's plate, which has no jacket."""
WINDOW = Paint((104, 118, 128), "window")
CORD = Paint((186, 176, 154), "matte")
HOSE = Paint((38, 36, 36), "matte")
LAGGING = Paint((176, 164, 136), "matte")
FLAG = Paint((236, 235, 228), "matte")

DRIVERS = (0.634, -0.9, -3.55)
DRIVER_R = 0.7
MAIN = DRIVERS[1]
TRUCK, TRUCK_R = (3.706, 1.997), 0.353
THROW, CRANK = 0.305, 110.0
SPOKES = 14
CYLINDER = (1.025, 0.755, 0.325)
"""How far out a cylinder's middle is, how high and how big round."""
ENDS = (2.31, 3.3)
REACH = 2.4
"""How long her connecting rods are, pin to pin."""
SLIDE = (0.985, 2.24)
"""From where to where her slide bars go."""
BARREL = ((-2.73, 2.21, 0.785), (-1.7, 2.19, 0.77), (-0.85, 2.1, 0.685), (2.47, 2.1, 0.685))
"""Her boiler in its jacket: x, how high its middle is and how big round, back to front."""
SMOKEBOX = (2.47, 4.0)
SHELL = 0.7
FRONT = 4.04
BACKHEAD = -3.1
BOARDS = 1.64
BOARD_OUT = 1.35
CAB = (-4.65, -2.72)
CAB_OUT = 1.317
DECK = 1.19
BEAM = (4.09, 4.3)


def _boiler(x: float) -> tuple[float, float]:
    """The boiler's middle and radius at x."""
    for (a, za, ra), (b, zb, rb) in pairwise(BARREL):
        if x <= b:
            share = max(0.0, (x - a) / (b - a))
            return za + (zb - za) * share, ra + (rb - ra) * share
    return BARREL[-1][1:]


def _on_boiler(x: float, turn: float, out: float = 0.0) -> Vector:
    """A point on the boiler, `turn` degrees from its top down to the left."""
    z, r = (BARREL[-1][1], SHELL) if x > SMOKEBOX[0] else _boiler(x)
    a = math.radians(turn)
    return Vector((x, (r + out) * math.sin(a), z + (r + out) * math.cos(a)))


def _away(x: float, turn: float) -> Vector:
    """The way out of the boiler there."""
    return _on_boiler(x, turn, 1.0) - _on_boiler(x, turn)


def _star(t: Train, x: float, z: float, r: float, out: float) -> None:
    """The white star on the hubs of a pair of wheels, `out` from their backs, a point up."""
    turns = [(math.radians(90.0 + 36.0 * k), r * (0.42 if k % 2 else 1.0)) for k in range(10)]
    points = [(x + reach * math.cos(a), z + reach * math.sin(a)) for a, reach in turns]
    with t.both_sides():
        t.sheet("side", points, (0.68 + out - 0.004, 0.68 + out + 0.003), WHITE)


# The engine


def frames(t: Train) -> None:
    """The bar frames inside the wheels with a pedestal round each driving box, the springs over them and the levers that
    share the load from wheel to wheel, and the firebox with its ashpan between the frames."""
    out = (0.5, 0.585)
    with t.both_sides():
        t.box((-4.58, 2.35), out, (1.02, 1.115), GEAR, 0.008)
        t.box((2.2, 4.1), (0.44, 0.52), (0.99, 1.08), GEAR, 0.008)
        t.bar([(1.3, 0.545, 0.47), (2.3, 0.52, 0.5)], 0.08, 0.08, GEAR)
        for x in DRIVERS:
            for a, b in ((-0.27, -0.17), (0.17, 0.27)):
                t.box((x + a, x + b), out, (0.43, 1.03), GEAR, 0.006)
            t.box((x - 0.33, x + 0.33), (0.49, 0.595), (0.35, 0.435), GEAR, 0.006)
            t.box((x - 0.165, x + 0.165), (0.46, 0.635), (0.52, 0.94), FORGED, 0.008)
            t.box((x - 0.065, x + 0.065), (0.49, 0.595), (0.94, 1.2), FORGED, 0.006)
            t.bolts([(x + a, 0.545, 0.35) for a in (-0.22, 0.22)], (0, 0, -1), FORGED, 0.022)
            leaf_spring(t, x, (0.5, 0.585), 1.36, 0.42, (1.19, 1.325), FORGED, leaves=6, leaf=0.016)
        for ahead, behind in pairwise(DRIVERS):
            t.box((behind + 0.27, ahead - 0.27), out, (0.45, 0.53), GEAR, 0.006)
            middle, half = (ahead + behind) / 2, (ahead - behind) / 2 - 0.42
            lever = [
                (-half - 0.05, 1.18),
                (-half + 0.05, 1.16),
                (-0.06, 1.13),
                (0.06, 1.13),
                (half - 0.05, 1.16),
                (half + 0.05, 1.18),
                (half + 0.05, 1.225),
                (0.07, 1.27),
                (-0.07, 1.27),
                (-half - 0.05, 1.225),
            ]
            t.sheet("side", [(middle + u, v) for u, v in lever], (0.515, 0.57), FORGED, bevel=0.006)
            t.box((middle - 0.05, middle + 0.05), (0.495, 0.59), (1.1, 1.23), GEAR, 0.008)
            nut(t, (middle, 0.59, 1.205), (0, 1, 0), FORGED, 0.026)
            for way in (-1, 1):
                at = middle + way * half
                t.box((at - 0.016, at + 0.016), (0.525, 0.56), (1.14, 1.4), GEAR)
        for at in (DRIVERS[0] + 0.42, DRIVERS[-1] - 0.42):
            t.box((at - 0.016, at + 0.016), (0.525, 0.56), (1.08, 1.4), GEAR)

    half = 0.465
    t.box((-3.02, -1.36), (-half, half), (0.95, 1.7), GEAR.shaded(1.15))
    rows = [
        [(a, -y, z), (b, -y, z), (b, y, z), (a, y, z)]
        for y, z, a, b in (
            (half, 0.96, -3.0, -1.36),
            (half - 0.01, 0.6, -3.0, -1.36),
            (0.36, 0.34, -2.85, -1.55),
        )
    ]
    t.loft(rows, SOOTY.shaded(0.8))
    with t.fine(), t.both_sides():
        spots = [(x.x, half, z) for x in spaced((-2.92, 0), (-1.46, 0), 0.12) for z in (1.16, 1.28)]
        heads(t, spots, (0, 1, 0), GEAR.shaded(1.3), 0.012)
        row = [(x.x, half, 0.985) for x in spaced((-2.95, 0), (-1.42, 0), 0.07)]
        heads(t, row, (0, 1, 0), GEAR.shaded(1.3))
    for x, deep in ((2.1, 0.09), (1.32, 0.08), (-0.1, 0.08), (-4.1, 0.09)):
        t.box((x - deep / 2, x + deep / 2), (-0.5, 0.5), (0.96, 1.1), GEAR, 0.006)


def truck(t: Train) -> None:
    """The truck that leads her, on four plate wheels with a white star on each hub: a square frame hung inside them with
    the levers and the long springs that share its load, under the pin of the cylinders' saddle."""

    def hub() -> None:
        cap = [(0.09, 0.132), (0.118, 0.128), (0.124, 0.1), (0.146, 0.08), (0.155, 0.066)]
        t.turned((0, 0, 0), (0, 9, 0), [*cap, (0.169, 0.058), (0.169, 0.0)], BLACK, 28, caps=False)
        with t.fine():
            for r in (0.2, 0.268):
                bead = [(0.0, r + 0.012), (0.008, r), (0.0, r - 0.012)]
                level = 0.095 - 0.02 * (r - 0.11) / 0.18
                t.turned((0, level, 0), (0, 9, 0), bead, BLACK.shaded(1.25), 32, caps=False)
            for a in (45.0, 225.0):
                at = Vector(
                    (0.235 * math.cos(math.radians(a)), 0, 0.235 * math.sin(math.radians(a)))
                )
                shape = [(0.0, 0.026), (0.006, 0.024), (0.0015, 0.018), (0.0015, 0.0)]
                t.turned(
                    at + Vector((0, 0.082, 0)), at + Vector((0, 9, 0)), shape, DEEP, 12, caps=False
                )

    for x in TRUCK:
        t.wheels(x, TRUCK_R, BLACK, 0, TREAD, TYRE, boss=0.11, sides=36, dress=hub, thick=0.055)
        _star(t, x, TRUCK_R, 0.05, 0.169)
    front, back = TRUCK
    middle = (front + back) / 2
    with t.both_sides():
        t.box((back - 0.34, front + 0.34), (0.52, 0.6), (0.5, 0.57), GEAR, 0.008)
        for x in TRUCK:
            t.box((x - 0.1, x + 0.1), (0.48, 0.63), (0.24, 0.46), FORGED, 0.008)
            for a in (-0.16, 0.11):
                t.box((x + a, x + a + 0.05), (0.52, 0.6), (0.17, 0.51), GEAR, 0.005)
            t.box((x - 0.18, x + 0.18), (0.53, 0.59), (0.13, 0.18), GEAR, 0.005)
        lever = [(back - 0.09, 0.47), (back + 0.1, 0.44), (back + 0.3, 0.33), (front - 0.3, 0.33)]
        lever += [(front - 0.1, 0.44), (front + 0.09, 0.47)]
        t.bar([(x, 0.625, z) for x, z in lever], 0.03, 0.07, FORGED)
        leaf_spring(
            t,
            middle,
            (0.645, 0.72),
            0.4,
            0.46,
            (0.44, 0.56),
            FORGED,
            leaves=7,
            leaf=0.013,
            eyes=False,
        )
        with t.fine():
            for a in (-0.42, 0.42):
                t.box(
                    (middle + a - 0.02, middle + a + 0.02), (0.64, 0.725), (0.3, 0.44), GEAR, 0.004
                )
            spots = [(x + a, 0.6, 0.535) for x in TRUCK for a in (-0.24, 0.24)]
            t.bolts(spots, (0, 1, 0), FORGED, 0.018)
        t.bar([(back + 0.18, 0.56, 0.155), (front - 0.18, 0.56, 0.155)], 0.05, 0.035, PIPE)
    for x in (back - 0.32, front + 0.32):
        t.box((x - 0.035, x + 0.035), (-0.52, 0.52), (0.5, 0.57), GEAR, 0.006)
    t.box((middle - 0.24, middle + 0.24), (-0.52, 0.52), (0.4, 0.5), GEAR, 0.01)
    t.tube((middle, 0, 0.45), (middle, 0, 0.62), 0.17, FORGED, 24)


def drivers(t: Train) -> dict[float, dict[int, tuple[float, float]]]:
    """The six drivers: black, a white star on each hub and the lead of the balance weights let in between the spokes
    across from the cranks. Gives back where each axle's crank pins are."""

    def dress() -> None:
        cap = [(0.14, 0.2), (0.156, 0.186), (0.156, 0.092), (0.166, 0.082)]
        t.turned((0, 0, 0), (0, 1, 0), [*cap, (0.169, 0.0)], BLACK, 26, caps=False)
        inner, outer = DRIVER_R - 0.387, DRIVER_R - 0.108
        weight = [*arc(0.0, 0.0, outer, 121.0, 239.0, 18), *arc(0.0, 0.0, inner, 239.0, 121.0, 14)]
        t.sheet("side", weight, (0.024, 0.112), BLACK, bevel=0.008)
        with t.fine():
            lip = [*arc(0.0, 0.0, inner + 0.024, 123.0, 237.0, 14)]
            lip += arc(0.0, 0.0, inner + 0.012, 237.0, 123.0, 14)
            t.sheet("side", lip, (0.111, 0.1175), BLACK.shaded(1.5))
            for a in (128.0, 180.0, 232.0):
                at = 0.46 * math.cos(math.radians(a)), 0.46 * math.sin(math.radians(a))
                nut(t, (at[0], 0.112, at[1]), (0, 1, 0), FORGED, 0.018)

    pins = {}
    for x in DRIVERS:
        pins[x] = t.wheels(
            x,
            DRIVER_R,
            BLACK,
            SPOKES,
            TREAD,
            TYRE,
            (0.066, 0.044),
            0.2,
            THROW,
            CRANK,
            pin=0.235 if x == MAIN else 0.155,
            sides=48,
            skew=180.0 / SPOKES,
            dress=dress,
        )
        _star(t, x, DRIVER_R, 0.066, 0.1675)
    return pins


def _strap(
    t: Train,
    at: float,
    way: int,
    y: tuple[float, float],
    size: tuple[float, float, float],
    key: float = 0.085,
) -> None:
    """A rod's end, laid level about its pin at `at`: the strap round its brasses with its key, its two bolts and an oil
    cup. `way` is where the rod goes from it and `size` how far it reaches past the pin, along the rod, and up."""
    past, along, half = size
    u0, u1 = sorted((at - way * past, at + way * along))
    t.sheet("side", rect(u0, u1, -half, half, 0.016, 2), y, ROD, bevel=0.007)
    middle = sum(y) / 2
    with t.fine():
        u = at + way * key
        t.box(
            (u - 0.009, u + 0.009),
            (middle - 0.018, middle + 0.018),
            (-half - 0.04, half + 0.045),
            ROD.shaded(0.8),
            0.003,
        )
        slit = u + way * 0.022
        t.box(
            (slit - 0.004, slit + 0.004), (y[1], y[1] + 0.0012), (-half + 0.004, half - 0.004), DEEP
        )
        t.box((at - 0.055, at + 0.055), (y[0] - 0.004, y[1] + 0.003), (-0.058, 0.058), OILY, 0.005)
        for u in (along - 0.075, along - 0.028):
            for up in (-1, 1):
                t.bolts([(at + way * u, middle, up * half)], (0, 0, up), ROD.shaded(0.85), 0.015)
        cup(t, (at, middle, half), 1.25)


def _shank(
    t: Train, spots: Sequence[tuple[float, float]], y: tuple[float, float], white: bool = True
) -> None:
    """The bar of a rod laid level, `spots` how far along and half how high, its outer face painted white."""
    outline = [(u, -v) for u, v in spots] + [(u, v) for u, v in spots[::-1]]
    t.sheet("side", outline, y, ROD, bevel=0.006)
    if white:
        inner = [(u, -v + 0.007) for u, v in spots] + [(u, v - 0.007) for u, v in spots[::-1]]
        t.sheet("side", inner, (y[1] - 0.001, y[1] + 0.0014), WHITE)


def rods(t: Train, pins: dict[float, dict[int, tuple[float, float]]]) -> None:
    """The motion outside her wheels, white as her crews painted it: the coupling rods, jointed behind the main pins, the
    connecting rods to the middle pair, and the crossheads that hang under their slide bars from the yoke."""
    out, high, _ = CYLINDER
    inner, big = (0.932, 0.977), (0.998, 1.052)
    for s in (-1, 1):
        crank = Vector((pins[MAIN][s][0], 0.0, pins[MAIN][s][1]))
        wrist = Vector((crank.x + math.sqrt(REACH**2 - (crank.z - high) ** 2), 0.0, high))
        lead, trail = (
            Vector((pins[x][s][0], 0.0, pins[x][s][1])) for x in (DRIVERS[0], DRIVERS[2])
        )
        knuckle = 0.245
        with side(t, s):
            with t.moved(crank.x, 0.0, crank.z):
                run = lead.x - crank.x
                _shank(t, [(-0.1, 0.044), (run * 0.5, 0.05), (run - 0.2, 0.05)], inner, white=False)
                block = rect(run - 0.31, run + 0.11, -0.072, 0.072, 0.02, 3)
                t.sheet("side", block, inner, ROD, bevel=0.008)
                hub = [*arc(0, 0, 0.095, -60, 60, 8), *arc(-knuckle, 0, 0.058, 120, 240, 8)]
                t.sheet("side", hub, inner, ROD, bevel=0.007)
                cap = [(0.0, 0.058), (0.012, 0.058), (0.017, 0.05), (0.019, 0.032), (0.03, 0.03)]
                t.turned((run, inner[1], 0), (run, 9, 0), cap, STEEL, 18)
                with t.fine():
                    t.turned((run, 0.93, 0), (run, 9, 0), [(0.0, 0.074), (0.049, 0.074)], OILY, 22)
                    cup(t, (run, sum(inner) / 2, 0.072), 1.25)

                back = trail.x - crank.x
                for y in ((0.908, 0.93), (0.979, 1.001)):
                    cheek = [*arc(-knuckle, 0, 0.066, -90, 90, 9), (-knuckle - 0.13, 0.066)]
                    t.sheet("side", [*cheek, (-knuckle - 0.13, -0.066)], y, ROD, bevel=0.005)
                t.box(
                    (-knuckle - 0.17, -knuckle - 0.09), (0.908, 1.001), (-0.066, 0.066), ROD, 0.008
                )
                pin = [(0.0, 0.034), (0.11, 0.034), (0.113, 0.026)]
                t.turned((-knuckle, 0.899, 0), (-knuckle, 9, 0), pin, STEEL, 16)
                with t.fine():
                    ring = [(0.102, 0.052), (0.107, 0.05), (0.107, 0.036)]
                    t.turned((-knuckle, 0.899, 0), (-knuckle, 9, 0), ring, ROD.shaded(0.8), 18)
                    cup(t, (-knuckle - 0.05, 0.955, 0.066), 1.0)
                bar = [(back + 0.2, 0.052), (back / 2, 0.056), (-knuckle - 0.15, 0.052)]
                _shank(t, bar, (0.93, 0.995))
                with t.moved(back, 0.0, 0.0):
                    _strap(t, 0.0, 1, (0.925, 1.001), (0.11, 0.25, 0.078), 0.095)
                    t.turned((0, 1.001, 0), (0, 9, 0), cap, STEEL, 18)

            lean = math.degrees(math.atan2(crank.z - wrist.z, wrist.x - crank.x))
            with t.moved(crank.x, 0.0, crank.z, lean, "Y"):
                _shank(t, [(0.16, 0.053), (REACH - 0.12, 0.043)], big)
                _strap(t, 0.0, 1, (0.991, 1.059), (0.12, 0.23, 0.088), 0.1)
                _strap(t, REACH, -1, (0.994, 1.056), (0.055, 0.15, 0.05), 0.075)
                t.turned((0, 1.059, 0), (0, 9, 0), cap, STEEL, 18)

            x, z = wrist.x, high
            t.box((x - 0.185, x + 0.185), (0.968, 1.082), (z + 0.084, z + 0.146), ROD, 0.006)
            t.box((x - 0.15, x + 0.15), (0.997, 1.053), (z + 0.05, z + 0.09), ROD, 0.004)
            for y in ((0.966, 0.99), (1.06, 1.084)):
                wing = [(-0.15, 0.03), (-0.075, -0.09), (0.075, -0.09), (0.19, 0.03)]
                t.sheet(
                    "side", [(x + u, z + v) for u, v in rounded(wing, 0.02, 3)], y, ROD, bevel=0.006
                )
            t.box((x + 0.09, x + 0.2), (0.985, 1.065), (z - 0.05, z + 0.05), ROD, 0.012)
            t.sheet(
                "side",
                [(x + u, z + v) for u, v in rect(-0.185, 0.185, 0.034, 0.15, 0.014, 2)],
                (1.09, 1.112),
                FORGED,
                bevel=0.005,
            )
            t.tube((x, 0.95, z), (x, 1.095, z), 0.036, STEEL, 16)
            with t.fine():
                nut(t, (x, 1.092, z), (0, 1, 0), ROD, 0.034)
                for u, v in product((-0.15, 0.0, 0.15), (0.058, 0.126)):
                    nut(t, (x + u, 1.112, z + v), (0, 1, 0), FORGED, 0.014)
                gland = [(0.0, 0.056), (0.035, 0.052), (0.04, 0.034)]
                t.turned((x + 0.2, out, z), (9, out, z), gland, ROD, 16)
            t.tube((x + 0.15, out, z), (ENDS[0], out, z), 0.028, STEEL, 14)

    start, end = SLIDE
    with t.both_sides():
        bars = [((0.968, 1.082), (0.906, 0.948), start + 0.05)]
        bars += [((a, b), (0.79, 0.835), start) for a, b in ((0.96, 0.988), (1.062, 1.09))]
        for y, z, first in bars:
            t.box((first, end), y, z, ROD, 0.006)
            if y[1] > 1.05:
                face = (y[1] - 0.001, y[1] + 0.0014)
                t.box((first + 0.01, end - 0.02), face, (z[0] + 0.005, z[1] - 0.005), WHITE)
        for a, b in ((start + 0.05, start + 0.1), (end - 0.09, end)):
            t.box((a, b), (0.968, 1.082), (0.834, 0.907), ROD, 0.005)
            with t.fine():
                spots = [((a + b) / 2, y, 0.948) for y in (0.99, 1.06)]
                t.bolts(spots, (0, 0, 1), ROD.shaded(0.85), 0.018)
        t.box((end - 0.02, end + 0.03), (0.965, 1.085), (0.77, 0.96), FLAT, 0.01)
        for x in (1.3, 1.86):
            cup(t, (x, out, 0.948), 1.25)

    yoke = [
        (0.5, 1.02),
        (0.5, 1.33),
        *arc(1.08, 1.155, 0.175, 90, 0, 8),
        (1.255, 0.98),
        (1.24, 0.955),
    ]
    yoke += [(0.9, 0.955), (0.87, 1.0)]
    with t.both_sides():
        t.sheet("front", yoke, (1.49, 1.525), GEAR, [circle(1.015, 1.24, 0.034, 14)], bevel=0.007)
        t.box((1.44, 1.57), (0.95, 1.11), (0.947, 0.985), GEAR, 0.008)
        t.box((1.46, 1.49), (0.62, 0.78), (1.3, 1.61), GEAR, 0.006)
        with t.fine():
            spots = [(0.56, 1.1), (0.56, 1.26), (0.75, 1.28), (1.0, 1.29), (1.17, 1.2), (1.2, 1.03)]
            for y, z in (*spots, (0.95, 1.03)):
                nut(t, (1.525, y, z), (1, 0, 0), FORGED, 0.017)
            for x, y in product((1.465, 1.55), (0.975, 1.085)):
                t.bolts([(x, y, 0.985)], (0, 0, 1), FORGED, 0.015)
            t.turned(
                (1.507, 0.975, 1.33), (1.507, 0.975, 9), [(0.0, 0.02), (0.03, 0.02)], FORGED, 6
            )
        cup(t, (1.507, 0.975, 1.355), 1.1)


def _at(spot: tuple[float, float], y: float) -> Point:
    return (spot[0], y, spot[1])


def valve_gear(t: Train) -> None:
    """What moves her valves: two eccentrics a side on the main axle, their long rods over the axle ahead, the links between
    the frames, and the rockers that carry it out to the bright rods of the steam chests."""
    shaft, top = (1.42, 1.03), 1.24
    with t.fine(), t.both_sides():
        for y, turn, foot in ((0.16, 150.0, 1.05), (0.29, -30.0, 0.78)):
            a = math.radians(turn)
            at = (MAIN + 0.07 * math.cos(a), DRIVER_R + 0.07 * math.sin(a))
            sheave = [(0.0, 0.18), (0.07, 0.18)]
            t.turned(_at(at, y - 0.035), (at[0], 9, at[1]), sheave, FORGED, 22)
            t.turned(_at(at, y - 0.02), (at[0], 9, at[1]), [(0.0, 0.2), (0.04, 0.2)], GEAR, 22)
            line = [(at[0] + 0.18, y, at[1] + 0.06), (0.1, y, 0.87), (0.68, y, 0.92)]
            line += [(1.0, y, 0.86 if foot < 0.9 else 0.98), (1.2, y, foot)]
            t.bar([tuple(p) for p in curved(line, 4)], 0.03, 0.055, FORGED)
        link = curved([(1.26, 0.72), (1.305, 0.915), (1.26, 1.11)], 4)
        t.bar([(p.x, 0.225, p.y) for p in link], 0.05, 0.07, STEEL, (1, 0, 0))
        t.bar([(1.28, 0.32, 0.92), (1.1, 0.32, 1.26)], 0.02, 0.04, FORGED)
        t.bar([(shaft[0], 0.38, 0.86), (1.31, 0.32, 0.91)], 0.04, 0.05, FORGED, (0, 1, 0))
        t.box((shaft[0] - 0.035, shaft[0] + 0.035), (0.36, 0.4), (0.84, 1.05), FORGED, 0.006)
    t.tube((1.02, -0.72, 1.27), (1.02, 0.46, 1.27), 0.032, FORGED, 12)
    lever = [(0.985, 1.25), (1.055, 1.25), (1.04, 1.52), (1.0, 1.52)]
    t.sheet("side", lever, (-0.73, -0.7), FORGED)
    reach = [(1.02, -0.735, 1.5), (0.7, -0.76, 1.56), (-2.6, -0.8, 1.57), (-2.95, -0.86, 1.72)]
    t.bar(reach, 0.018, 0.05, FORGED)
    with t.both_sides():
        t.tube(_at(shaft, 0.36), _at(shaft, 1.0), 0.036, FORGED, 14)
        t.box((shaft[0] - 0.08, shaft[0] + 0.08), (0.47, 0.61), (0.95, 1.13), GEAR, 0.02)
        arm = [*arc(*shaft, 0.062, 165.0, 375.0, 12), *arc(shaft[0], top, 0.036, 5.0, 175.0, 8)]
        t.sheet("side", arm, (0.955, 0.988), ROD, bevel=0.005)
        nut(t, _at(shaft, 0.988), (0, 1, 0), ROD, 0.028)
        t.tube((shaft[0], 0.95, top), (shaft[0], 1.06, top), 0.018, STEEL, 10)
        t.box(
            (shaft[0] - 0.045, shaft[0] + 0.12),
            (0.99, 1.042),
            (top - 0.032, top + 0.032),
            ROD,
            0.007,
        )
        rod = [(0.0, 0.03), (0.05, 0.03), (0.09, 0.021), (0.82, 0.021)]
        t.turned((shaft[0] + 0.12, 1.015, top), (9, 1.015, top), rod, STEEL, 14)
        with t.fine():
            t.nut((1.66, 1.015, top), (1.7, 1.015, top), 0.034, ROD)
        gland = [(0.0, 0.062), (0.03, 0.06), (0.04, 0.042), (0.2, 0.042), (0.205, 0.055)]
        t.turned((2.55, 1.015, top), (0, 1.015, top), [*gland, (0.25, 0.055)], FLAT, 18)
        with t.fine():
            for y in (0.972, 1.058):
                nut(t, (2.52, y, top), (-1, 0, 0), FORGED, 0.012)


def _edge(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    ground: Paint = BLACK,
) -> None:
    """The white line round the edge of a plate, wider and fainter from afar, where a true one would break into dots."""
    tall = max(z[1] - z[0], 0.062)
    share = (z[1] - z[0]) / tall

    def ring(low: float, high: float, out: float, paint: Paint) -> None:
        plan = [
            (x[0] - out, y[0] - out),
            (x[1] + out, y[0] - out),
            (x[1] + out, y[1] + out),
            (x[0] - out, y[1] + out),
        ]
        for a, b in zip(plan, [*plan[1:], plan[0]], strict=True):
            way = (b[1] - a[1], a[0] - b[0], 0)
            t.face([(*a, low), (*b, low), (*b, high), (*a, high)], paint, way)

    with only_afar(t, ground, share):
        ring(z[1] - tall, z[1], 0.0008, WHITE)
    with t.fine():
        ring(z[0], z[1], 0.0032, WHITE)
        for high, up in ((z[1], 1), (z[0], -1)):
            corners = [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])]
            outer = [
                (x[0] - 0.0032, y[0] - 0.0032),
                (x[1] + 0.0032, y[0] - 0.0032),
                (x[1] + 0.0032, y[1] + 0.0032),
                (x[0] - 0.0032, y[1] + 0.0032),
            ]
            for i in range(4):
                j = (i + 1) % 4
                strip = [
                    (*outer[i], high),
                    (*outer[j], high),
                    (*corners[j], high),
                    (*corners[i], high),
                ]
                t.face(strip, WHITE, (0, 0, up))


def cylinders(t: Train) -> None:
    """The cylinders in their jackets under square steam chests edged white, the casting between them that carries the
    smokebox, and the taps that let the water out."""
    y, z, r = CYLINDER
    back, front = ENDS
    with t.both_sides():
        long = front - back
        barrel = [(0.0, r + 0.018), (0.075, r + 0.018), (0.082, r), (long - 0.075, r)]
        barrel += [(long - 0.068, r + 0.018), (long, r + 0.018)]
        t.turned((back, y, z), (front, y, z), barrel, BLACK, 44)
        cover = [(0.0, r + 0.016), (0.018, r + 0.014), (0.03, r - 0.004), (0.034, 0.255)]
        cover += [(0.044, 0.24), (0.05, 0.12), (0.056, 0.1), (0.062, 0.06), (0.062, 0.0)]
        t.turned((front, y, z), (9, y, z), cover, BLACK, 36, caps=False)
        with t.fine():
            for p in around((front + 0.0335, y, z), (1, 0, 0), 0.287, 12, 15.0):
                nut(t, p, (1, 0, 0), BLACK.shaded(1.3), 0.018)
            nut(t, (front + 0.062, y, z), (1, 0, 0), FORGED, 0.026)
            for a in (0.0785, long - 0.0715):
                hoop = [(a - 0.012, r + 0.0012), (a, r + 0.0195), (a + 0.012, r + 0.0012)]
                t.turned((back, y, z), (9, y, z), hoop, BLACK.shaded(1.35), 44, caps=False)
            t.box((2.6, 3.0), (y + 0.285, y + 0.29), (z - 0.156, z - 0.152), DEEP)
        rear = [(0.0, r), (0.02, r - 0.004), (0.026, 0.26), (0.04, 0.13), (0.05, 0.085)]
        t.turned((back, y, z), (0, y, z), [*rear, (0.1, 0.078), (0.104, 0.045)], FLAT, 28)
        with t.fine():
            spots = around((back - 0.021, y, z), (-1, 0, 0), 0.288, 12, 15.0)
            t.bolts(spots, (-1, 0, 0), FORGED, 0.017)

        x0, x1, y0, y1 = 2.565, 3.255, 0.715, 1.31
        t.box((x0 + 0.025, x1 - 0.12), (y0 + 0.04, y1 - 0.02), (0.92, 1.14), BLACK, 0.012)
        t.box((x0 - 0.014, x1 + 0.014), (y0 - 0.012, y1 + 0.014), (1.136, 1.182), BLACK, 0.006)
        _edge(t, (x0 - 0.014, x1 + 0.014), (y0 - 0.012, y1 + 0.014), (1.139, 1.18))
        t.box((x0, x1), (y0, y1), (1.18, 1.35), BLACK, 0.012)
        lid = [(x0 - 0.018, x1 + 0.018, y0 - 0.016, y1 + 0.018)]
        t.box(lid[0][:2], lid[0][2:], (1.345, 1.39), BLACK, 0.004)
        _edge(t, lid[0][:2], lid[0][2:], (1.348, 1.387))
        rows = []
        for inset, high in ((0.002, 1.39), (0.004, 1.412), (0.02, 1.426), (0.05, 1.432)):
            a, b, c, d = lid[0]
            plan = rect(a + inset, b - inset, c + inset, d - inset, 0.07, 4)
            rows.append([(u, v, high) for u, v in plan])
        t.loft(rows, BLACK)
        with t.fine():
            for x in spaced((x0 + 0.05, 0), (x1 - 0.05, 0), 0.118):
                nut(t, (x.x, y1 + 0.004, 1.182), (0, 0, 1), FORGED, 0.013)
            for u in (y0 + 0.1, y0 + 0.24, y0 + 0.38, y0 + 0.52):
                nut(t, (x1 + 0.004, u, 1.182), (0, 0, 1), FORGED, 0.013)
            pot = [(0.0, 0.03), (0.01, 0.03), (0.014, 0.018), (0.03, 0.018), (0.034, 0.036)]
            pot += [(0.085, 0.036), (0.092, 0.024), (0.105, 0.022), (0.108, 0.012), (0.12, 0.0)]
            at = (x1 + 0.055, 1.02, 1.225)
            t.tube((x1, 1.02, 1.25), (x1 + 0.06, 1.02, 1.25), 0.013, OILY, 8)
            t.turned(at, (at[0], at[1], 9), pot, OILY, 16, caps=False)
            t.turned(
                (2.91, 1.02, 1.43),
                (2.91, 1.02, 9),
                [(0.0, 0.032), (0.012, 0.03), (0.018, 0.018)],
                FLAT,
                12,
            )
            feed = [(2.91, 1.02, 1.44), (2.91, 1.02, 1.62), (2.83, 0.93, 1.72), (2.62, 0.72, 1.78)]
            t.pipe([*feed, (2.35, 0.71, 1.74), (1.5, 0.71, 1.7)], 0.011, PIPE, 8, 0.05)
            t.nut((2.91, 1.02, 1.5), (2.91, 1.02, 1.53), 0.021, OILY)

        for x in (back + 0.1, front - 0.1):
            shape = [(0.0, 0.028), (0.03, 0.028), (0.035, 0.016), (0.07, 0.016)]
            t.turned((x, y, z - r), (x, y, 0), shape, OILY, 10)
            with t.fine():
                way = 1 if x < 2.8 else -1
                spout = [
                    (x, y, z - r - 0.06),
                    (x, y, z - r - 0.1),
                    (x + way * 0.18, y, z - r - 0.115),
                ]
                t.pipe(spout, 0.013, COPPER, 8, 0.03)
                t.tube((x, y - 0.03, z - r - 0.055), (x, y + 0.055, z - r - 0.055), 0.008, OILY, 6)
        with t.fine():
            t.box(
                (back + 0.04, front - 0.06),
                (y + 0.048, y + 0.056),
                (z - r - 0.063, z - r - 0.048),
                FORGED,
            )

    saddle = []
    for high, half, a, b in (
        (0.5, 0.72, 2.42, 3.24),
        (0.92, 0.76, 2.42, 3.24),
        (1.06, 0.56, 2.5, 3.22),
        (1.2, 0.36, 2.54, 3.2),
        (1.42, 0.36, 2.54, 3.2),
        (1.6, 0.44, 2.52, 3.22),
        (1.72, 0.6, 2.52, 3.22),
    ):
        saddle.append([(a, -half, high), (b, -half, high), (b, half, high), (a, half, high)])
    for one, two in pairwise(saddle):
        for i in range(4):
            j = (i + 1) % 4
            corners = [one[i], one[j], two[j], two[i]]
            middle = sum((Vector(p) for p in corners), Vector()) / 4 - Vector((2.87, 0, 0.9))
            t.face(corners, FLAT, (middle.x, middle.y, 0.01))
    flange = []
    for k in range(17):
        turn = 122.0 + 116.0 * k / 16
        a, b = _on_boiler(3.0, turn, -0.01), _on_boiler(3.0, turn, 0.03)
        flange.append([(x, p.y, p.z) for x, p in ((2.49, a), (2.49, b), (3.25, b), (3.25, a))])
    t.loft(flange, FLAT)
    with t.fine():
        for k in range(8):
            for turn in (125.0, 235.0):
                at = _on_boiler(2.55 + 0.64 * k / 7, turn, 0.03)
                nut(t, at, _away(3.0, turn), FORGED, 0.018)
        for x, way in ((2.49, -1), (3.25, 1)):
            for turn in range(134, 230, 13):
                at = _on_boiler(3.0, turn, 0.012)
                t.bolts([(x, at.y, at.z)], (way, 0, 0), FORGED, 0.014)
        for x in (2.415, 3.245):
            spots = [(x, u.y, 1.0) for u in spaced((0, -0.48), (0, 0.48), 0.12)]
            t.bolts(spots, (1 if x > 3 else -1, 0, 0), FORGED, 0.018)


def boiler(t: Train) -> None:
    """The boiler in black sheets under white bands, rising to the firebox, whose sides go straight down to the running
    board; back in the cab it stands bare."""
    n = 64

    def ring(x: float, out: float = 0.0) -> list[Vector]:
        z, r = _boiler(x)
        rows = []
        for i in range(n):
            a = math.tau * i / n
            y, up = (r + out) * math.sin(a), z + (r + out) * math.cos(a)
            if x < -1.31 and math.cos(a) < 0:
                y = math.copysign(r + out, math.sin(a)) if abs(math.sin(a)) > 0.35 else y * 2.6
                up = max(BOARDS - 0.02, z - 1.5 * (z - up))
            rows.append(Vector((x, y, up)))
        return rows

    marks = (2.47, 0.8, -0.85, -1.3, -1.32, -1.7, -2.2, CAB[1])
    for front, back in pairwise([ring(x) for x in marks]):
        for i in range(n):
            j = (i + 1) % n
            t.face([front[i], front[j], back[j], back[i]], BLACK)
    throat = [p for p in ring(-1.31) if p.z < _boiler(-1.31)[0]]
    z, r = _boiler(-1.31)
    skirt = [(-r, z), *((p.y, p.z) for p in throat[::-1]), (r, z)]
    t.sheet("front", [*skirt, *arc(0, z, r - 0.02, 0, 180, 10)], (-1.335, -1.315), BLACK)
    bare = [ring(x) for x in (CAB[1], BACKHEAD + 0.02)]
    for i in range(n):
        j = (i + 1) % n
        t.face([bare[0][i], bare[0][j], bare[1][j], bare[1][i]], SOOTY)

    for x, paint, wide in (
        (2.385, WHITE, 0.058),
        (0.8, WHITE, 0.058),
        (-0.28, BLACK, 0.05),
        (-0.77, WHITE, 0.058),
        (-1.23, BLACK, 0.05),
    ):
        z, r = _boiler(x)
        band = [(0.0, r + 0.001), (0.002, r + 0.008), (wide - 0.002, r + 0.008), (wide, r + 0.001)]
        way = 9 if x > -0.85 else 1
        if paint is BLACK:
            with t.fine():
                low = [(a, r + 0.003 + (b - r) * 0.5) for a, b in band]
                t.turned((x + wide / 2, 0, z), (x - way, 0, z), low, paint, n, caps=False)
        else:
            t.turned((x + wide / 2, 0, z), (x - way, 0, z), band, paint, n, caps=False)
        with t.fine(), t.both_sides():
            low, way = _on_boiler(x, 141.0, 0.014), _away(x, 141.0)
            t.box(
                (x - 0.026, x + 0.026),
                (low.y - 0.014, low.y + 0.014),
                (low.z - 0.06, low.z + 0.03),
                paint,
                0.004,
            )
            t.bolts([low + way * 0.012], tuple(way), FORGED, 0.012)
    x, wide = -1.49, 0.058
    rows = []
    for u, out in (
        (x + wide / 2, 0.001),
        (x + wide / 2 - 0.002, 0.008),
        (x - wide / 2 + 0.002, 0.008),
        (x - wide / 2, 0.001),
    ):
        rows.append(ring(u, out))
    for front, back in pairwise(rows):
        for i in range(n):
            j = (i + 1) % n
            if min(front[i].z, front[j].z) > BOARDS + 0.01:
                t.face([front[i], front[j], back[j], back[i]], WHITE)

    with t.fine(), t.both_sides():
        for a, b in ((2.34, 0.84), (0.76, -0.25), (-0.31, -0.74)):
            spots = [_on_boiler(u.x, 118.0, 0.001) for u in spaced((a, 0), (b, 0), 0.075)]
            heads(t, spots, tuple(_away(0.0, 118.0)), BLACK.shaded(1.25), 0.008)
            edge = [
                _on_boiler(u, 118.0 + d, 0.0012)
                for u, d in ((a, 1.4), (b, 1.4), (b, 2.0), (a, 2.0))
            ]
            t.face(edge, BLACK.shaded(0.5), _away(0, 118.0))
        for x, z in ((-1.42, 1.74), (-2.0, 1.74), (-2.6, 1.74), (-1.9, 2.3), (-2.3, 2.3)):
            y = _boiler(x)[1] - 0.001
            t.turned(
                (x, y, z),
                (x, 9, z),
                [(0.0, 0.036), (0.006, 0.036), (0.009, 0.026), (0.018, 0.026)],
                FORGED,
                10,
            )
            t.turned((x, y + 0.017, z), (x, 9, z), [(0.0, 0.0145), (0.018, 0.013)], OILY, 4)


def smokebox(t: Train) -> None:
    """The smokebox, bare and burnt dull, riveted of two sheets, with the cover its cinders are raked out by on her left and
    her makers' plate on both sides, and the front with its door under sixteen dogs."""
    (back, front), z, r = SMOKEBOX, BARREL[-1][1], SHELL
    n = 64
    rings = [
        [(x, r * math.sin(math.tau * i / n), z + r * math.cos(math.tau * i / n)) for i in range(n)]
        for x in (back, 3.34, front)
    ]
    for ahead, behind in pairwise(rings[::-1]):
        for i in range(n):
            j = (i + 1) % n
            t.face([ahead[i], ahead[j], behind[j], behind[i]], SMOKE)
    rim = [(-0.012, BARREL[-1][2]), (-0.012, r + 0.012), (0.03, r + 0.012), (0.034, r)]
    t.turned((back, 0, z), (9, 0, z), rim, BLACK, n, caps=False)

    def out(p: Vector) -> Point:
        return (0.0, p.y, p.z - z)

    rusty = SMOKE.shaded(0.86)
    with t.fine():
        for x, count in ((2.56, 56), (3.28, 56), (3.4, 56), (3.955, 64)):
            for spot in around((x, 0, z), (1, 0, 0), r, count, 2.0 if x == 3.28 else 5.2):
                if spot.z > 1.72:
                    heads(t, [spot], out(spot), rusty, 0.0125)
        lap = [(3.337, r), (3.337, r + 0.0025), (3.343, r + 0.0025), (3.343, r)]
        t.turned((0, 0, z), (1, 0, z), lap, SMOKE.shaded(0.6), n, caps=False)

    edge = [(-0.02, r), (-0.02, 0.715), (0.036, 0.715), (0.044, 0.708), (0.044, 0.632)]
    edge += [(0.03, 0.617), (0.014, 0.585), (0.008, 0.545), (0.012, 0.507), (0.024, 0.489)]
    edge += [
        (0.028, 0.462),
        (0.05, 0.457),
        (0.058, 0.446),
        (0.063, 0.42),
        (0.074, 0.3),
        (0.08, 0.0),
    ]
    t.turned((front, 0, z), (9, 0, z), edge, SMOKE.shaded(0.92), n, caps=False)
    dull = FORGED.shaded(1.1)
    with t.fine():
        for p in around((front + 0.044, 0, z), (1, 0, 0), 0.669, 26, 0.5 * 360 / 26):
            nut(t, p, (1, 0, 0), dull, 0.0215)
        for turn in (-39, -13, 13, 43, 66, 90, 114, 137, 159, 182, 205, 228, 252, 275, 298):
            a = math.radians(turn)
            to, at = Vector((0, math.cos(a), math.sin(a))), Vector((front, 0, z))
            along = [at + to * 0.425 + Vector((0.074, 0, 0)), at + to * 0.53 + Vector((0.05, 0, 0))]
            t.bar(along, 0.022, 0.044, dull, tuple(Vector((1, 0, 0)).cross(to)))
            t.tube(
                at + to * 0.51 + Vector((0.005, 0, 0)),
                at + to * 0.51 + Vector((0.05, 0, 0)),
                0.017,
                dull,
                8,
            )
            nut(t, at + to * 0.478 + Vector((0.07, 0, 0)), (1, 0, 0), dull, 0.0205)
        for h, inner in ((0.17, 0.17), (-0.17, 0.25)):
            strap = [
                (front + 0.083, inner),
                (front + 0.068, 0.42),
                (front + 0.05, 0.5),
                (front + 0.05, 0.6),
            ]
            t.bar([(x, y, z + h) for x, y in strap], 0.013, 0.05, dull, (0, 0, 1))
            t.tube(
                (front + 0.042, 0.6, z + h - 0.045),
                (front + 0.042, 0.6, z + h + 0.045),
                0.02,
                dull,
                12,
            )
            spots = [
                (front + 0.084 - 0.06 * max(0.0, y - inner - 0.02), y, z + h)
                for y in (inner + 0.03, 0.33, 0.4)
            ]
            t.rivets(spots, (1, 0, 0), dull.shaded(1.2), 0.012)

    at = front + 0.076
    ring = [(0.0, 0.226), (0.012, 0.226), (0.014, 0.2125), (0.03, 0.2125), (0.036, 0.206)]
    t.turned((at, 0, z), (9, 0, z), ring[:3], BLACK, 44, caps=False)
    t.turned(
        (at, 0, z), (9, 0, z), [*ring[2:], (0.036, 0.192), (0.028, 0.185)], BRASS, 44, caps=False
    )
    t.turned((at, 0, z), (9, 0, z), [(0.028, 0.186), (0.028, 0.0)], RED, 44, caps=False)
    with t.fine():
        t.bolts([(at + 0.036, y, z) for y in (-0.199, 0.199)], (1, 0, 0), OILY, 0.01)
    with t.faint(RED, 0.15):
        t.lettering("3", "front", at + 0.028, (0.0, z), 0.25, WHITE, "clarendon", bold=0.005)

    turn = 69.0
    middle, way = _on_boiler(3.69, turn), _away(3.69, turn)
    cover = [
        (-0.02, 0.115),
        (0.012, 0.115),
        (0.016, 0.108),
        (0.016, 0.082),
        (0.03, 0.076),
        (0.034, 0.03),
    ]
    t.turned(
        middle,
        middle + way,
        [*cover, (0.048, 0.026), (0.05, 0.0)],
        SMOKE.shaded(0.9),
        28,
        caps=False,
    )
    with t.fine():
        for p in around(middle + way * 0.016, tuple(way), 0.096, 8, 22.5):
            nut(t, p, tuple(way), dull, 0.011)
        grip = middle + way * 0.066
        t.tube(middle + way * 0.04, grip, 0.011, dull, 8)
        t.tube(grip - Vector((0.07, 0, 0)), grip + Vector((0.07, 0, 0)), 0.011, dull, 8)
        for u in (-0.07, 0.07):
            t.ball(grip + Vector((u, 0, 0)), 0.016, dull, 8)
        low, way = _on_boiler(3.69, 96.0, 0.004), _away(3.69, 96.0)
        t.box(
            (3.6, 3.78), (low.y - 0.012, low.y + 0.008), (low.z - 0.05, low.z + 0.05), rusty, 0.004
        )
        spots = [(x, low.y + 0.008, low.z + h) for x in (3.62, 3.76) for h in (-0.032, 0.032)]
        heads(t, spots, (0, 1, 0), dull, 0.01)
    _maker(t)


def _maker(t: Train) -> None:
    """The brass plate of her makers, with its corners cut, on each side of the smokebox."""
    middle, half = (2.885, 2.105), (0.178, 0.071)
    cut = 0.032

    def ring(d: float) -> Outline:
        (u, v), (a, b), c = middle, (half[0] - d, half[1] - d), cut - 0.41 * d
        corners = [
            (-a + c, -b),
            (a - c, -b),
            (a, -b + c),
            (a, b - c),
            (a - c, b),
            (-a + c, b),
            (-a, b - c),
            (-a, -b + c),
        ]
        return [(u + p, v + q) for p, q in corners]

    y = SHELL + 0.012
    field = Paint((74, 58, 40), "matte")
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        t.sheet(
            "side",
            ring(0.0),
            tuple(sorted((s * (SHELL - 0.03), s * y))),
            OILY.shaded(1.15),
            bevel=0.003,
        )
        with t.fine():
            t.sheet("side", ring(0.009), tuple(sorted((s * (y - 0.001), s * (y + 0.0008)))), field)
            for words, h, high, length in (
                ("ROGERS", 0.029, 0.034, 0.22),
                ("PATERSON, N.J.", -0.012, 0.021, 0.24),
                ("No. 4493  1891", -0.044, 0.017, 0.19),
            ):
                t.lettering(
                    words,
                    name,
                    s * (y + 0.0008),
                    (middle[0], middle[1] + h),
                    high,
                    BRASS,
                    "block",
                    length,
                    curves=0,
                )
            for u in (-0.16, 0.16):
                t.rivets([(middle[0] + u, s * (y + 0.0008), middle[1])], (0, s, 0), OILY, 0.0065)


def flags(t: Train) -> None:
    """The white flags of an extra train on slanting staffs either side of her front, and the braces that hold the smokebox
    up from the deck."""
    for s in (1, -1):
        with side(t, s):
            foot, top = Vector((4.075, 0.475, 2.56)), Vector((4.1, 1.092, 3.3))
            way = (top - foot).normalized()
            with t.fine():
                t.box((4.04, 4.062), (0.45, 0.525), (2.52, 2.58), FORGED, 0.004)
                t.turned(
                    foot - way * 0.02,
                    top,
                    [(0.0, 0.017), (0.09, 0.017), (0.095, 0.0115)],
                    FORGED,
                    10,
                )
            t.tube(foot, top, 0.0095, FORGED, 7)
            with t.fine():
                t.ball(top, 0.014, FORGED, 8)
            cols, rows, high = 9, 5, 0.42
            net = []
            for i in range(cols + 1):
                u = i / cols
                line = []
                for k in range(rows + 1):
                    v = k / rows
                    sway = 0.05 * math.sin(6.5 * u + 1.2 * v + (0.7 if s > 0 else 2.1)) * u
                    at = top - way * (0.012 + v * high * (1 - 0.1 * u))
                    line.append(
                        at
                        + Vector(
                            (-0.46 * u, -0.1 * u + sway, -0.17 * u**1.5 - 0.02 * math.sin(5 * u))
                        )
                    )
                net.append(line)
            for a, b in pairwise(net):
                for k in range(rows):
                    quad = [a[k], b[k], b[k + 1], a[k + 1]]
                    normal = (quad[1] - quad[0]).cross(quad[3] - quad[0])
                    for d in (1, -1):
                        lift = normal.normalized() * 0.0012 * d
                        t.face([p + lift for p in quad], FLAG, tuple(normal * d))

            high, low = Vector((3.43, 0.665, 2.04)), Vector((4.03, 0.8, 1.215))
            run = (low - high).normalized()
            t.tube(high + run * 0.03, low - run * 0.05, 0.027, PIPE, 12)
            t.box(
                (high.x - 0.055, high.x + 0.055),
                (0.66, 0.725),
                (high.z - 0.06, high.z + 0.045),
                FLAT,
                0.01,
            )
            t.box(
                (low.x - 0.07, low.x + 0.07),
                (low.y - 0.07, low.y + 0.07),
                (DECK, DECK + 0.022),
                FLAT,
                0.005,
            )
            t.box(
                (low.x - 0.03, low.x + 0.03),
                (low.y - 0.03, low.y + 0.03),
                (DECK + 0.02, DECK + 0.075),
                FLAT,
                0.008,
            )
            with t.fine():
                nut(t, (high.x, 0.725, high.z), (0, 1, 0), FORGED, 0.022)
                nut(t, (low.x, low.y + 0.03, DECK + 0.05), (0, 1, 0), FORGED, 0.018)
                for u, y in product((-0.05, 0.05), repeat=2):
                    nut(t, (low.x + u, low.y + y, DECK + 0.022), (0, 0, 1), FORGED, 0.012)


def stack(t: Train) -> None:
    """The tall diamond stack ringed in white: a straight pipe on a flared foot, the bonnet that catches the sparks, closing
    again above its widest, and a collar round the mouth."""
    x, black = 2.923, Paint((40, 40, 44))
    foot = [
        (0.0, 0.345),
        (0.014, 0.345),
        (0.02, 0.334),
        (0.05, 0.292),
        (0.085, 0.264),
        (0.1, 0.262),
    ]
    t.seated(
        x,
        (BARREL[-1][1], SHELL),
        [*foot, (0.13, 0.262), (0.136, 0.229)],
        black,
        0.1,
        40,
        caps=False,
    )
    skin = [
        (2.93, 0.229),
        (3.6, 0.229),
        (4.02, 0.505),
        (4.034, 0.516),
        (4.066, 0.516),
        (4.08, 0.505),
    ]
    skin += [
        (4.3, 0.275),
        (4.312, 0.262),
        (4.4, 0.262),
        (4.404, 0.275),
        (4.43, 0.275),
        (4.432, 0.27),
    ]
    skin += [(4.432, 0.226), (4.3, 0.222)]
    with t.tinted(patches(0.4, 0.12, 4.0)):
        t.turned((x, 0, 0), (x, 0, 1), skin, black, 40, caps=False)
    t.turned((x, 0, 0), (x, 0, 1), [(4.31, 0.223), (4.0, 0.2), (4.0, 0.0)], SOOT, 24, caps=False)
    for low, high, r in ((3.0, 3.036, 0.229), (3.562, 3.598, 0.229), (4.03, 4.07, 0.516)):
        middle, half = (low + high) / 2, 0.03
        band = [(middle - half, r + 0.002), (middle + half, r + 0.002)]
        if r > 0.4:
            band = [(4.022, 0.512), (4.034, 0.52), (4.066, 0.52), (4.078, 0.512)]
        with only_afar(t, black, 0.75):
            t.turned((x, 0, 0), (x, 0, 1), band, WHITE, 40, caps=False)
        with t.fine():
            true = [
                (low, r + 0.001),
                (low + 0.002, r + 0.0065),
                (high - 0.002, r + 0.0065),
                (high, r + 0.001),
            ]
            t.turned((x, 0, 0), (x, 0, 1), true, WHITE, 40, caps=False)
    with t.fine():
        for h in spaced((0, 0, 3.07), (0, 0, 3.53), 0.05):
            t.rivets([(x - 0.23, 0.02, h.z)], (-1, 0, 0), black.shaded(1.3), 0.008)
        for a in range(0, 360, 30):
            turn = math.radians(a + 15)
            u, y = x + 0.316 * math.cos(turn), 0.316 * math.sin(turn)
            z = BARREL[-1][1] + math.sqrt(SHELL**2 - y**2) + 0.026
            nut(t, (u, y, z), (0, y / SHELL, 1), black.shaded(1.3), 0.015)
        for z, r, count in ((4.005, 0.496, 48), (4.1, 0.485, 48), (4.35, 0.262, 24)):
            lean = 0.0 if r < 0.3 else (-0.65 if z < 4.03 else 1.05)
            for spot in around((x, 0, z), (0, 0, 1), r, count):
                heads(t, [spot], (spot.x - x, spot.y, lean * r), black.shaded(1.35), 0.009)
        wire = Paint((74, 73, 76), "iron")
        for u in spaced((-0.2, 0), (0.2, 0), 0.05):
            half = math.sqrt(0.224**2 - u.x**2)
            t.bar([(x + u.x, -half, 4.41), (x + u.x, half, 4.41)], 0.007, 0.004, wire)
            t.bar([(x - half, u.x, 4.414), (x + half, u.x, 4.414)], 0.007, 0.004, wire)


def headlight(t: Train) -> None:
    """The great box headlight on its shelf before the stack: a round glass in front, shoulders drawn in to a chimney with a
    square cap, and in each side a door with her number on its pane."""
    x0, x1, half, z0, z1 = 3.6, 4.085, 0.34, 2.94, 3.6
    skin = Paint((44, 45, 50))
    shelf = rounded(
        [(x0 - 0.07, -0.43), (x1 + 0.05, -0.43), (x1 + 0.05, 0.43), (x0 - 0.07, 0.43)], 0.05, 4
    )
    t.sheet("top", shelf, (2.905, z0), FLAT, bevel=0.006)
    with t.both_sides():
        for x in (3.66, 3.98):
            leg = [(0.36, 2.906), (0.3, 2.906), (0.2, 2.8), (0.2, 2.76), (0.31, 2.72), (0.33, 2.76)]
            t.sheet("front", leg, (x - 0.02, x + 0.02), GEAR, bevel=0.005)
            with t.fine():
                nut(t, (x, 0.27, 2.94), (0, 0, 1), FORGED, 0.013)
    t.box((x0, x1), (-half, half), (z0, z1), skin, 0.006)
    with t.fine():
        t.box(
            (x0 - 0.007, x1 + 0.007), (-half - 0.007, half + 0.007), (z0, z0 + 0.035), skin, 0.004
        )
        t.box(
            (x0 - 0.009, x1 + 0.009),
            (-half - 0.009, half + 0.009),
            (z1 - 0.012, z1 + 0.008),
            skin,
            0.004,
        )
    rows = []
    for z, a, b, deep in (
        (z1 + 0.004, x0, x1, half),
        (3.645, 3.625, 4.082, 0.327),
        (3.69, 3.665, 4.072, 0.29),
        (3.73, 3.705, 4.056, 0.24),
        (3.775, 3.745, 4.034, 0.187),
        (3.825, 3.773, 4.014, 0.152),
        (3.875, 3.782, 4.004, 0.138),
        (3.92, 3.768, 4.012, 0.144),
        (3.945, 3.722, 4.035, 0.182),
        (3.952, 3.716, 4.04, 0.188),
        (4.03, 3.716, 4.04, 0.188),
        (4.04, 3.728, 4.028, 0.176),
    ):
        rows.append([(u, v, z) for u, v in rect(a, b, -deep, deep, 0.012, 1)])
    t.loft(rows, skin)
    with t.fine():
        t.sheet("top", rect(3.75, 4.006, -0.154, 0.154, 0.01, 1), (4.03, 4.0415), SOOT)

    z, front = 3.262, x1 + 0.001
    rim = [(-0.002, 0.312), (0.03, 0.312), (0.05, 0.306), (0.058, 0.296), (0.058, 0.283)]
    t.turned((front, 0, z), (9, 0, z), [*rim, (0.022, 0.278)], skin.shaded(0.9), 48, caps=False)
    with t.fine():
        lip = [(0.056, 0.292), (0.0605, 0.289), (0.0605, 0.283), (0.05, 0.28)]
        t.turned((front, 0, z), (9, 0, z), lip, BRASS, 48, caps=False)
    bowl = [(0.022, 0.279), (0.014, 0.2), (0.008, 0.1), (0.006, 0.0)]
    t.turned((front, 0, z), (9, 0, z), bowl, Paint((172, 174, 176), "polish"), 40, caps=False)
    with t.fine():
        for r in (0.09, 0.15, 0.21):
            level = 0.0085 + 0.03 * (r / 0.28) ** 2 * 0.35
            ring = [(level, r + 0.003), (level + 0.002, r), (level, r - 0.003)]
            t.turned((front, 0, z), (9, 0, z), ring, Paint((142, 144, 148), "iron"), 36, caps=False)
        t.turned(
            (front + 0.004, 0, z), (9, 0, z), [(0.0, 0.03), (0.012, 0.028), (0.014, 0.0)], DEEP, 14
        )
        t.ball((front + 0.024, 0, z), 0.02, Paint((255, 232, 170), "glass"), 10)
    pane = [(0.05, 0.283), (0.058, 0.2), (0.062, 0.1), (0.063, 0.0)]
    t.turned((front, 0, z), (9, 0, z), pane, Paint((214, 218, 212), "window"), 36, caps=False)
    with t.fine():
        t.box((x1, x1 + 0.03), (0.3, 0.336), (z - 0.06, z + 0.06), skin, 0.004)
        t.tube((x1 + 0.03, 0.322, z - 0.066), (x1 + 0.03, 0.322, z + 0.066), 0.009, FORGED, 8)
        t.box((x1, x1 + 0.036), (-0.335, -0.305), (z - 0.022, z + 0.022), FORGED, 0.004)

    grey = Paint((70, 69, 72), "matte")
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        door = panel((x0 + 0.03, x1 - 0.045), (z0 + 0.03, z1 - 0.045), 0.012, 1)
        t.sheet(
            "side",
            door(0.0),
            tuple(sorted((s * (half - 0.01), s * (half + 0.006)))),
            grey,
            bevel=0.002,
        )
        at = s * (half + 0.006)
        with t.fine():
            frame = [(-0.013, 0.0), (-0.011, 0.007), (0.011, 0.007), (0.013, 0.0)]
            t.moulding(name, at, door(0.016), frame, skin)
            pane = rect(3.7, 3.965, z0 + 0.32, z0 + 0.58, 0.008, 1)
            t.moulding(
                name, at, pane, [(-0.01, 0.0), (-0.008, 0.006), (0.008, 0.006), (0.01, 0.0)], skin
            )
        t.sheet(
            "side",
            rect(3.7, 3.965, z0 + 0.32, z0 + 0.58),
            tuple(sorted((at, s * (half + 0.0075)))),
            DEEP,
        )
        with t.faint(DEEP, 0.2):
            t.lettering(
                "3",
                name,
                s * (half + 0.0075),
                (3.832, z0 + 0.45),
                0.215,
                WHITE,
                "clarendon",
                bold=0.005,
            )
        with t.fine(), side(t, s):
            for h in (0.12, 0.44):
                t.tube(
                    (x0 + 0.03, half + 0.012, z0 + h - 0.03),
                    (x0 + 0.03, half + 0.012, z0 + h + 0.03),
                    0.009,
                    FORGED,
                    8,
                )
            t.box(
                (x1 - 0.075, x1 - 0.04), (half, half + 0.016), (z0 + 0.25, z0 + 0.29), FORGED, 0.004
            )
            ring = [
                (x1 - 0.057 + 0.02 * math.sin(a), half + 0.018, z0 + 0.235 + 0.026 * math.cos(a))
                for a in _turns(0, 330, 10)
            ]
            t.pipe(ring, 0.0035, FORGED, 6, 0.0, closed=True)


def _turns(a: float, b: float, n: int) -> list[float]:
    return [math.radians(a + (b - a) * i / (n - 1)) for i in range(n)]


def domes(t: Train) -> None:
    """The sand dome between the bell and the generator, with her number on it, and the steam dome before the cab, both
    ringed in white, with two safety valves and the whistle standing on the steam dome's lid."""
    x, r = -0.233, 0.35
    crest = sum(_boiler(0.0))
    foot = [
        (0.0, 0.47),
        (0.012, 0.47),
        (0.018, 0.46),
        (0.045, 0.4),
        (0.08, 0.365),
        (0.11, r + 0.004),
    ]
    t.seated(x, _boiler(0.0), [*foot, (0.13, r)], BLACK, 0.1, 40, caps=False)
    skin = [(crest + 0.13, r), (3.41, r), (3.42, r - 0.004)]
    skin += [
        (3.42 + 0.29 * math.sin(a), 0.16 + (r - 0.164) * math.cos(a)) for a in _turns(8, 86, 8)
    ]
    t.turned((x, 0, 0), (x, 0, 1), [*skin, (3.716, 0.0)], BLACK, 40, caps=False)
    lid = [
        (3.708, 0.17),
        (3.722, 0.172),
        (3.73, 0.166),
        (3.738, 0.14),
        (3.744, 0.03),
        (3.75, 0.018),
    ]
    lid += [(3.776, 0.016), (3.786, 0.03), (3.806, 0.036), (3.826, 0.03), (3.836, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), lid, BLACK, 28, caps=False)
    bands = [(x, 3.02, 3.055, r), (x, 3.35, 3.385, r)]

    x2, r2 = -2.135, 0.345
    crest = sum(_boiler(x2))
    foot = [(0.0, 0.48), (0.013, 0.48), (0.02, 0.468), (0.055, 0.412), (0.1, 0.372), (0.14, 0.352)]
    t.seated(x2, _boiler(x2), [*foot, (0.17, r2)], BLACK, 0.12, 44, caps=False)
    skin = [
        (crest + 0.17, r2),
        (3.24, r2),
        (3.262, 0.36),
        (3.28, 0.388),
        (3.285, 0.395),
        (3.71, 0.395),
    ]
    skin += [(3.72, 0.391)]
    skin += [(3.72 + 0.295 * math.sin(a), 0.165 + 0.228 * math.cos(a)) for a in _turns(8, 78, 7)]
    skin += [
        (4.04, 0.194),
        (4.07, 0.196),
        (4.082, 0.232),
        (4.088, 0.236),
        (4.108, 0.236),
        (4.114, 0.23),
    ]
    t.turned((x2, 0, 0), (x2, 0, 1), [*skin, (4.116, 0.0)], BLACK, 44, caps=False)
    bands += [(x2, 3.29, 3.325, 0.395), (x2, 3.67, 3.705, 0.395)]
    for u, low, high, reach in bands:
        middle, half = (low + high) / 2, 0.03
        wide = [(middle - half, reach + 0.002), (middle + half, reach + 0.002)]
        with only_afar(t, BLACK, 0.7):
            t.turned((u, 0, 0), (u, 0, 1), wide, WHITE, 40, caps=False)
        with t.fine():
            true = [
                (low, reach + 0.001),
                (low + 0.002, reach + 0.006),
                (high - 0.002, reach + 0.006),
            ]
            t.turned((u, 0, 0), (u, 0, 1), [*true, (high, reach + 0.001)], WHITE, 40, caps=False)

    for s in (1, -1):
        name = "left" if s > 0 else "right"

        def round_it(p: Vector, s: int = s) -> Point:
            a = (p.x - x) / r
            reach = r + s * p.y
            return x + reach * math.sin(a), s * reach * math.cos(a), p.z

        with t.bent(round_it), t.faint(BLACK, 0.2):
            t.lettering("3", name, s * 0.0004, (x, 3.2), 0.24, WHITE, "clarendon", bold=0.005)

    with t.fine():
        for u, reach, skin_, count in ((x, 0.44, _boiler(0.0), 10), (x2, 0.448, _boiler(x2), 12)):
            for k in range(count):
                turn = math.tau * (k + 0.5) / count
                y = reach * math.sin(turn)
                z = skin_[0] + math.sqrt(skin_[1] ** 2 - y**2) + 0.02
                nut(
                    t,
                    (u + reach * math.cos(turn), y, z),
                    (0, y / skin_[1], 1),
                    BLACK.shaded(1.3),
                    0.014,
                )
        for spot in around((x2, 0, 4.108), (0, 0, 1), 0.214, 12, 15.0):
            nut(t, (spot.x, spot.y, 4.115), (0, 0, 1), FORGED, 0.012)

    tall = [(4.1, 0.05), (4.13, 0.05), (4.136, 0.036), (4.18, 0.036), (4.19, 0.058), (4.2, 0.062)]
    tall += [(4.5, 0.062), (4.506, 0.056), (4.52, 0.05), (4.522, 0.0)]
    t.turned((x2 - 0.1, 0, 0), (x2 - 0.1, 0, 1), tall, DULL, 20, caps=False)
    with t.fine():
        for a in range(0, 360, 45):
            turn = math.radians(a)
            to = Vector((math.cos(turn), math.sin(turn), 0))
            for h in (4.43, 4.465):
                spot = Vector((x2 - 0.1, 0, h)) + to * 0.0622
                t.turned(spot, spot + to, [(0.0, 0.0085), (0.0008, 0.0)], SOOT, 6, caps=False)
        t.box((x2 - 0.195, x2 - 0.15), (-0.018, 0.018), (4.2, 4.39), FORGED, 0.006)
        t.bar([(x2 - 0.17, 0, 4.385), (x2 - 0.24, 0, 4.38)], 0.012, 0.02, FORGED)
    squat = [
        (4.1, 0.046),
        (4.126, 0.046),
        (4.132, 0.036),
        (4.15, 0.036),
        (4.158, 0.055),
        (4.29, 0.055),
    ]
    squat += [
        (4.298, 0.046),
        (4.33, 0.04),
        (4.336, 0.014),
        (4.352, 0.012),
        (4.356, 0.02),
        (4.372, 0.02),
    ]
    t.turned((x2 + 0.11, 0, 0), (x2 + 0.11, 0, 1), [*squat, (4.378, 0.0)], DULL, 16, caps=False)
    with t.fine():
        t.tube((x2 + 0.16, 0, 4.27), (x2 + 0.26, 0, 4.27), 0.008, OILY, 8)
        t.handwheel((x2 + 0.262, 0, 4.27), (1, 0, 0), 0.036, FORGED, 4)
        t.bar(
            [(x2 + 0.1, 0.0, 4.34), (x2 + 0.02, 0.07, 4.345), (x2 - 0.08, 0.1, 4.33)],
            0.01,
            0.018,
            OILY,
        )

    whistle = [
        (4.1, 0.036),
        (4.12, 0.036),
        (4.126, 0.02),
        (4.165, 0.018),
        (4.17, 0.028),
        (4.184, 0.036),
    ]
    whistle += [
        (4.196, 0.036),
        (4.2, 0.022),
        (4.206, 0.02),
        (4.21, 0.036),
        (4.33, 0.036),
        (4.338, 0.026),
    ]
    whistle += [(4.345, 0.01), (4.362, 0.009), (4.366, 0.0)]
    t.turned((x2 - 0.02, 0.13, 0), (x2 - 0.02, 0.13, 1), whistle, BRASS, 16, caps=False)
    with t.fine():
        spout = curved(
            [(x2 - 0.2, 0, 4.11), (x2 - 0.38, 0, 4.15), (x2 - 0.56, 0, 4.1), (x2 - 0.76, 0, 4.02)],
            5,
        )
        t.pipe(spout, 0.012, OILY, 8, 0.0)
        t.ball((x2 - 0.77, 0, 4.015), 0.017, OILY, 8)
        t.tube((x2 - 0.768, 0, 4.0), (x2 - 0.768, 0, 3.94), 0.004, FORGED, 5)
        t.bar(
            [(x2 - 0.02, 0.13, 4.145), (x2 - 0.12, 0.13, 4.155), (x2 - 0.15, 0.13, 4.12)],
            0.009,
            0.016,
            OILY,
        )
        cord = curved(
            [(x2 - 0.148, 0.13, 4.12), (x2 - 0.4, 0.12, 3.94), (CAB[1] + 0.02, 0.1, 3.86)], 6
        )
        t.pipe(cord, 0.0045, CORD, 5, 0.0)

    with t.both_sides():
        for u in (-0.17, 0.17):
            at, way = _on_boiler(x + u, 38.0), _away(x + u, 38.0)
            t.turned(
                at, at + way, [(0.0, 0.05), (0.02, 0.05), (0.026, 0.036), (0.07, 0.034)], GEAR, 14
            )
            turns = (38.0, 46.0, 58.0, 70.0, 82.0, 94.0, 106.0)
            lean = 0.6 if u > 0 else -0.75
            line = [
                _on_boiler(
                    x + u + lean * max(0.0, (a - 46.0) / 100.0), a, 0.05 if a < 40 else 0.024
                )
                for a in turns
            ]
            foot = line[-1].x
            tail = [
                (foot + lean * 0.08, 0.72, BOARDS + 0.07),
                (foot + lean * 0.1, 0.735, BOARDS - 0.12),
            ]
            to = DRIVERS[0] + 0.44 if u > 0 else MAIN + 0.5
            tail += [
                (foot + 0.4 * (to - foot), 0.76, 1.3),
                (to + 0.02, 0.77, 0.9),
                (to - 0.06, 0.755, 0.4),
            ]
            with t.fine():
                t.pipe([*line, *tail, (to - 0.14, 0.75, 0.14)], 0.0165, GEAR, 7, 0.03)


def bell(t: Train) -> None:
    """The brass bell between the stack and the sand dome, swinging in a bow on a single foot, and the generator that lights
    her lamps."""
    x, crest = 1.485, sum(BARREL[-1][1:])
    foot = [
        (0.0, 0.12),
        (0.012, 0.12),
        (0.018, 0.112),
        (0.034, 0.07),
        (0.07, 0.05),
        (0.12, 0.046),
        (0.121, 0.0),
    ]
    t.seated(x, BARREL[-1][1:], foot, GEAR, 0.03, 20, caps=False)
    shape = [
        (3.12, 0.192),
        (3.108, 0.203),
        (3.116, 0.208),
        (3.128, 0.203),
        (3.15, 0.18),
        (3.185, 0.158),
    ]
    shape += [
        (3.235, 0.142),
        (3.295, 0.132),
        (3.35, 0.12),
        (3.385, 0.096),
        (3.405, 0.06),
        (3.41, 0.036),
    ]
    t.turned((x, 0, 0), (x, 0, 1), [*shape, (3.44, 0.034)], BRASS, 36, caps=False)
    inside = [(3.12, 0.192), (3.22, 0.125), (3.35, 0.08), (3.36, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), inside, BRASS.shaded(0.35), 24, caps=False)
    with t.fine():
        for z, r in ((3.19, 0.1565), (3.204, 0.152)):
            ring = [(z - 0.005, r - 0.001), (z, r + 0.003), (z + 0.005, r - 0.004)]
            t.turned((x, 0, 0), (x, 0, 1), ring, BRASS, 36, caps=False)
        t.tube((x, 0, 3.08), (x, 0, 3.36), 0.01, FORGED, 8)
        t.ball((x, 0, 3.075), 0.034, FORGED, 10)
        t.tube((x, 0, 3.02), (x, 0, 3.06), 0.011, FORGED, 8)
    bow = curved([(0.0, 2.94), (0.13, 2.975), (0.215, 3.07), (0.245, 3.2), (0.24, 3.33)], 5)
    with t.both_sides():
        t.bar([(x, p.x, p.y) for p in bow], 0.026, 0.052, GEAR, (1, 0, 0))
        ear = [(0.0, 0.036), (0.05, 0.036), (0.058, 0.028), (0.075, 0.024), (0.08, 0.0)]
        t.turned((x, 0.205, 3.33), (x, 9, 3.33), ear, GEAR, 16)
        horn = curved([(x, 0.262, 3.34), (x, 0.275, 3.4), (x, 0.325, 3.47), (x, 0.335, 3.56)], 4)
        t.pipe(horn, 0.013, GEAR, 8, 0.0)
        t.ball((x, 0.336, 3.575), 0.024, GEAR, 10)
    yoke = curved([(0.215, 3.33), (0.2, 3.4), (0.13, 3.455), (0.0, 3.47)], 4)
    t.bar(
        [(x, p.x, p.y) for p in yoke] + [(x, -p.x, p.y) for p in yoke[-2::-1]],
        0.028,
        0.046,
        GEAR,
        (1, 0, 0),
    )
    knob = [
        (3.43, 0.05),
        (3.48, 0.046),
        (3.5, 0.034),
        (3.545, 0.016),
        (3.555, 0.022),
        (3.575, 0.024),
    ]
    t.turned((x, 0, 0), (x, 0, 1), [*knob, (3.6, 0.008), (3.602, 0.0)], GEAR, 14)
    with t.fine():
        way = [
            (x, 0.336, 3.575),
            (0.9, 0.36, 3.3),
            (0.1, 0.42, 3.05),
            (-1.2, 0.52, 3.08),
            (CAB[1] + 0.01, 0.6, 3.2),
        ]
        t.pipe(curved(way, 8), 0.0055, CORD, 5, 0.0)

    x, crest = -1.19, sum(_boiler(-1.19))
    with t.both_sides():
        leg = [
            (-0.02, crest - 0.03),
            (0.02, crest - 0.03),
            (0.016, crest + 0.09),
            (-0.016, crest + 0.09),
        ]
        for u in (-0.1, 0.12):
            with t.moved(x + u, 0, 0):
                t.sheet("side", leg, (0.1, 0.13), GEAR, bevel=0.004)
    t.box((x - 0.14, x + 0.16), (-0.15, 0.15), (crest + 0.075, crest + 0.09), GEAR, 0.004)
    middle = crest + 0.24
    dynamo = [(0.0, 0.0), (0.002, 0.1), (0.012, 0.115), (0.1, 0.12), (0.11, 0.15), (0.17, 0.152)]
    dynamo += [(0.18, 0.14), (0.19, 0.06), (0.21, 0.056), (0.22, 0.12), (0.23, 0.128), (0.36, 0.13)]
    dynamo += [(0.375, 0.118), (0.385, 0.05), (0.4, 0.045), (0.402, 0.0)]
    t.turned((x + 0.2, 0, middle), (x - 9, 0, middle), dynamo, FLAT.shaded(1.15), 24, caps=False)
    with t.fine():
        for p in around((x + 0.09, 0, middle), (-1, 0, 0), 0.151, 12):
            heads(t, [p], (0, p.y, p.z - middle), FORGED, 0.01)
        t.box((x - 0.12, x - 0.02), (-0.05, 0.05), (middle + 0.115, middle + 0.165), FLAT, 0.01)
        steam = [
            (x + 0.06, 0.1, middle - 0.1),
            (x + 0.06, 0.24, middle - 0.12),
            (x - 0.2, 0.34, crest - 0.05),
        ]
        t.pipe(
            [*steam, (x - 0.8, 0.42, crest - 0.06), (CAB[1], 0.46, crest - 0.02)],
            0.013,
            PIPE,
            8,
            0.08,
        )
        out_ = [
            (x + 0.06, -0.06, middle + 0.13),
            (x + 0.06, -0.06, middle + 0.33),
            (x + 0.1, -0.06, middle + 0.4),
        ]
        t.pipe(out_, 0.017, PIPE, 10, 0.05)
        wire = [_on_boiler(u, 40.0, 0.012) for u in (x - 0.1, -0.85, 0.5, 2.44, 2.5, 3.5)]
        t.pipe(
            [
                (x - 0.07, 0.04, middle + 0.14),
                (x - 0.09, 0.2, middle + 0.08),
                *wire,
                (3.63, 0.4, 2.84),
                (3.68, 0.35, 2.95),
            ],
            0.008,
            HOSE,
            6,
            0.04,
        )


RAIL = (
    (CAB[1], 0.72, 2.95),
    (-1.3, 0.68, 2.92),
    (0.3, 0.66, 2.88),
    (2.1, 0.66, 2.86),
    (3.65, 0.66, 2.84),
    (3.96, 0.64, 2.81),
)
"""The handrail along her boiler, from the cab to the joint where the piece round her front begins."""


def _pipe(t: Train, points: Sequence[Point]) -> None:
    """A pipe along her side, round and bright up close, and from afar dull, so that no light breaks it into dots."""
    with t.fine():
        t.pipe(points, 0.03, PIPE, 12, 0.12)
    t.pipe(points, 0.029, PIPE.towards(BLACK, 0.4).as_("matte"), 6, 0.12)


def fittings(t: Train) -> None:
    """What runs along her boiler: the handrails on their long posts, round her front too, the feed pipes with their check
    valves, and before the cab on her right the pump that makes the air for the brakes."""
    with t.both_sides(), t.fine():
        t.pipe(RAIL, 0.0165, PIPE, 10, 0.15)
        for x in (-1.9, -0.8, 0.5, 1.8, 2.5, 3.6):
            (a, ya, za), (b, yb, zb) = next(
                (p, q) for p, q in pairwise(RAIL) if p[0] - 1e-6 <= x <= q[0] + 1e-6
            )
            f = (x - a) / (b - a)
            head = Vector((x, ya + (yb - ya) * f, za + (zb - za) * f))
            z, r = (BARREL[-1][1], SHELL) if x > SMOKEBOX[0] else _boiler(x)
            out = Vector((0, head.y, head.z - z))
            reach = out.length - r
            foot = head - out.normalized() * reach
            post = [(0.0, 0.028), (0.01, 0.028), (0.016, 0.016), (reach - 0.03, 0.012)]
            post += [(reach - 0.024, 0.02), (reach - 0.012, 0.027), (reach + 0.004, 0.03)]
            t.turned(
                foot,
                head,
                [*post, (reach + 0.02, 0.022), (reach + 0.029, 0.0)],
                PIPE,
                8,
                caps=False,
            )
        t.ball(RAIL[-1], 0.03, PIPE, 12)
        ear = [(0.0, 0.042), (0.01, 0.042), (0.016, 0.03), (0.034, 0.026)]
        t.turned((CAB[1], 0.72, 2.95), (9, 0.72, 2.95), ear, PIPE, 14)
    with t.fine():
        half = [
            (3.96, 0.64, 2.81),
            (4.1, 0.6, 2.785),
            (4.19, 0.54, 2.74),
            (4.19, 0.5, 2.69),
            (4.12, 0.44, 2.672),
            (4.105, 0.36, 2.67),
        ]
        half = [tuple(p) for p in curved(half, 3)]
        t.pipe([*half, *((x, -y, z) for x, y, z in half[::-1])], 0.0165, PIPE, 8, 0.0)

    level, top = 2.087, 2.81
    with t.both_sides():
        _pipe(t, [(-0.65, 0.79, level), (0.2, 0.775, level), (1.85, 0.768, level)])
        body = [
            (0.0, 0.03),
            (0.01, 0.075),
            (0.03, 0.08),
            (0.034, 0.06),
            (0.06, 0.066),
            (0.1, 0.087),
        ]
        body += [(0.17, 0.087), (0.21, 0.07), (0.23, 0.05), (0.235, 0.0)]
        t.turned(
            (1.84, 0.785, level + 0.012), (9, 0.785, level + 0.012), body, OILY, 22, caps=False
        )
        at, way = _on_boiler(1.98, 88.0), _away(1.98, 88.0)
        t.turned(at, at + way, [(0.0, 0.1), (0.016, 0.1), (0.022, 0.06), (0.06, 0.056)], OILY, 20)
        with t.fine():
            for p in around(at + way * 0.016, tuple(way), 0.08, 6, 30.0):
                nut(t, p, tuple(way), OILY, 0.011)
            for a in (0, 60, 120, 180, 240, 300):
                turn = math.radians(a + 30)
                nut(
                    t,
                    (1.874, 0.785 + 0.066 * math.sin(turn), level + 0.012 + 0.066 * math.cos(turn)),
                    (1, 0, 0),
                    OILY,
                    0.009,
                )
            t.turned(
                (1.98, 0.785, level + 0.09),
                (1.98, 0.785, 9),
                [(0.0, 0.04), (0.02, 0.038), (0.026, 0.02), (0.04, 0.0)],
                OILY,
                12,
            )
            valve(t, (1.6, 0.77, level), (0, 0.3, 1), 0.045, 1.15, OILY, FORGED)
            cock(t, (-0.6, 0.815, level), (0, 1, 0), 1.3, OILY)
            for x in (1.15, 0.3):
                t.nut((x - 0.03, 0.774, level), (x + 0.03, 0.774, level), 0.048, OILY)
            for x in (1.4, -0.1):
                hang = _on_boiler(x, 78.0)
                t.bar(
                    [hang, (x, 0.79, level + 0.045), (x, 0.815, level)],
                    0.012,
                    0.03,
                    GEAR,
                    (1, 0, 0),
                )
    left = [
        (-0.62, 0.79, level),
        (-1.3, 0.83, level),
        (-1.72, 0.87, level + 0.02),
        (-1.8, 0.89, level + 0.12),
    ]
    _pipe(t, [*left, (-1.8, 0.9, 2.72), (-1.9, 0.9, top), (CAB[1], 0.9, top)])
    right = [(-0.62, -0.79, level), (-1.3, -0.84, level), (-1.56, -0.87, 2.11), (-1.75, -0.9, 2.33)]
    _pipe(t, [*right, (-1.75, -0.9, 2.7), (-1.84, -0.9, top), (CAB[1], -0.9, top)])
    t.pipe([(-1.75, -0.9, 2.36), (-2.0, -0.9, 2.36), (CAB[1], -0.9, 2.36)], 0.022, PIPE, 10, 0.05)
    with t.fine():
        t.ball((-1.75, -0.9, 2.36), 0.042, OILY, 12)
        for y, z, r in ((0.9, top, 0.03), (-0.9, top, 0.03), (-0.9, 2.36, 0.022)):
            t.turned(
                (CAB[1], y, z),
                (9, y, z),
                [(0.0, r + 0.024), (0.01, r + 0.024), (0.016, r + 0.01), (0.03, r + 0.008)],
                OILY,
                14,
            )
        for spot, way in (
            ((-1.05, 0.81, level), (1, 0, 0)),
            ((-1.05, -0.82, level), (1, 0, 0)),
            ((-1.75, -0.9, 2.56), (0, 0, 1)),
            ((-1.8, 0.9, 2.46), (0, 0, 1)),
            ((-2.35, -0.9, top), (1, 0, 0)),
            ((-2.35, 0.9, top), (1, 0, 0)),
        ):
            d = Vector(way) * 0.03
            t.nut(Vector(spot) - d, Vector(spot) + d, 0.046, OILY)
    _pump(t)


def _pump(t: Train) -> None:
    """The air pump: a steam cylinder in its lagging above, the air cylinder with its cooling fins below, and what joins
    them, on a bracket off the boiler."""
    x, y = -2.36, -1.07
    steam = [(2.17, 0.075), (2.172, 0.108), (2.196, 0.108), (2.2, 0.1), (2.49, 0.1), (2.494, 0.11)]
    steam += [
        (2.516, 0.11),
        (2.52, 0.098),
        (2.53, 0.05),
        (2.55, 0.05),
        (2.556, 0.03),
        (2.6, 0.03),
        (2.604, 0.0),
    ]
    t.turned((x, y, 0), (x, y, 1), [(2.17, 0.0), *steam], JACKET, 26, caps=False)
    air = [(1.69, 0.0), (1.69, 0.1), (1.712, 0.118), (1.73, 0.118), (1.736, 0.104)]
    for k in range(7):
        h = 1.745 + 0.029 * k
        air += [(h, 0.1), (h + 0.004, 0.121), (h + 0.013, 0.121), (h + 0.017, 0.1)]
    air += [(1.95, 0.104), (1.956, 0.12), (1.98, 0.12), (1.986, 0.06), (2.0, 0.0)]
    t.turned((x, y, 0), (x, y, 1), air, FLAT.shaded(1.2), 26, caps=False)
    t.tube((x, y, 1.96), (x, y, 2.19), 0.02, STEEL, 12)
    for a in (45, 135, 225, 315):
        turn = math.radians(a)
        u, v = x + 0.082 * math.cos(turn), y + 0.082 * math.sin(turn)
        t.tube((u, v, 1.96), (u, v, 2.19), 0.014, FLAT, 8)
    with t.fine():
        t.turned((x, y, 0), (x, y, 1), [(1.99, 0.045), (2.03, 0.045), (2.036, 0.03)], OILY, 14)
        t.turned((x, y, 0), (x, y, 1), [(2.14, 0.03), (2.146, 0.045), (2.18, 0.045)], OILY, 14)
        for z, r, up in ((2.516, 0.094, 1), (1.98, 0.104, 1)):
            for p in around((x, y, z), (0, 0, 1), r, 8, 22.5):
                nut(t, p, (0, 0, up), FORGED, 0.012)
        for z in (2.24, 2.45):
            hoop = [(z - 0.01, 0.1), (z - 0.008, 0.1035), (z + 0.008, 0.1035), (z + 0.01, 0.1)]
            t.turned((x, y, 0), (x, y, 1), hoop, OILY, 26, caps=False)
        t.turned(
            (x + 0.12, y - 0.02, 0),
            (x + 0.12, y - 0.02, 1),
            [(1.8, 0.034), (1.86, 0.034), (1.868, 0.02), (1.9, 0.0)],
            OILY,
            12,
        )
        t.tube((x, y, 1.84), (x + 0.12, y - 0.02, 1.84), 0.018, OILY, 8)
    for z in (1.74, 2.18):
        t.box((x - 0.07, x + 0.07), (y + 0.06, -0.72), (z - 0.03, z + 0.03), GEAR, 0.008)
    t.box((x - 0.09, x + 0.09), (-0.79, -0.755), (1.68, 2.26), GEAR, 0.006)
    t.pipe(
        [(x + 0.02, y, 2.55), (x + 0.02, y, 2.66), (x + 0.02, -0.92, 2.72), (x + 0.02, -0.6, 2.87)],
        0.02,
        PIPE,
        10,
        0.06,
    )
    t.pipe(
        [
            (x - 0.09, y, 2.24),
            (x - 0.18, y + 0.02, 2.24),
            (x - 0.2, -0.94, 2.3),
            (x - 0.2, -0.86, 2.62),
            (-2.1, -0.62, 2.86),
        ],
        0.02,
        PIPE,
        10,
        0.06,
    )
    t.pipe(
        [
            (x + 0.02, y - 0.09, 1.8),
            (x + 0.02, y - 0.17, 1.8),
            (x + 0.02, y - 0.19, BOARDS),
            (x + 0.02, y - 0.17, 1.5),
        ],
        0.016,
        PIPE,
        8,
        0.05,
    )
    with t.fine():
        cock(t, (x + 0.02, -0.76, 2.82), (0, -0.7, 0.7), 1.3, OILY)
        for spot in ((x + 0.02, y, 2.6), (x + 0.02, y - 0.19, BOARDS + 0.07)):
            t.nut(
                Vector(spot) - Vector((0, 0, 0.02)),
                Vector(spot) + Vector((0, 0, 0.02)),
                0.032,
                OILY,
            )
        t.pipe(
            [
                (x + 0.3, -0.92, 2.36),
                (x + 0.3, -1.05, 2.3),
                (x + 0.12, y, 2.5),
                (x + 0.03, y, 2.58),
            ],
            0.007,
            COPPER,
            6,
            0.04,
        )


def boards(t: Train) -> None:
    """The running boards along the boiler with a white line down their edges, the brackets under them, and below the right
    one the coils that cool the pump's air."""
    low, top = BOARDS - 0.05, BOARDS
    front = 2.78

    def inner(x: float) -> float:
        z, r = _boiler(x)
        return math.sqrt(max(0.0, r**2 - (top - z) ** 2)) - 0.012 if x > -1.31 else r - 0.012

    with t.both_sides():
        stops = [front, 2.47, 0.0, -0.85, -1.29]
        plan = [
            (front, inner(front)),
            (front, BOARD_OUT - 0.004),
            (CAB[1] - 0.02, BOARD_OUT - 0.004),
        ]
        plan += [(CAB[1] - 0.02, inner(-2.6)), (-1.32, inner(-1.35))]
        t.sheet("top", [*plan, *((x, inner(x)) for x in stops[:0:-1])], (low, top), BOARD)
        z0, z1 = BOARDS - 0.03, BOARDS + 0.014
        with only_afar(t, BLACK, 0.7):
            t.box(
                (CAB[1] - 0.02, front),
                (BOARD_OUT - 0.006, BOARD_OUT - 0.002),
                (z1 - 0.064, z1 - 0.002),
                WHITE,
            )
        with t.fine():
            t.box(
                (CAB[1] - 0.02, front + 0.004),
                (BOARD_OUT - 0.012, BOARD_OUT),
                (z0, z1),
                WHITE,
                0.002,
            )
            t.box((front - 0.008, front + 0.004), (0.56, BOARD_OUT - 0.01), (z0, z1), WHITE, 0.002)
            for x in (1.45, 0.1, -1.4):
                t.box(
                    (x - 0.003, x + 0.003),
                    (inner(x) + 0.05, BOARD_OUT - 0.02),
                    (top, top + 0.0012),
                    BOARD.shaded(0.45),
                )
                spots = [
                    (x + a, y.y, top)
                    for a in (-0.035, 0.035)
                    for y in spaced((0, inner(x) + 0.1), (0, 1.28), 0.1)
                ]
                heads(t, spots, (0, 0, 1), BOARD.shaded(1.3), 0.01)
            rows = [(p.x, 1.31, top) for p in spaced((front - 0.06, 0), (CAB[1] + 0.06, 0), 0.15)]
            heads(t, rows, (0, 0, 1), BOARD.shaded(1.3), 0.009)
        angle = [(CAB[1], BOARD_OUT - 0.03), (front - 0.01, BOARD_OUT - 0.03)]
        t.box(
            (angle[0][0], angle[1][0]),
            (BOARD_OUT - 0.035, BOARD_OUT - 0.022),
            (low - 0.045, low + 0.002),
            GEAR,
        )
        for x in (2.42, 1.9, 0.0, -1.45, -2.55):
            y = inner(x)
            arm = [
                (y - 0.03, low),
                (1.31, low),
                (1.31, low - 0.035),
                (y + 0.2, low - 0.08),
                (y + 0.02, low - 0.24),
            ]
            t.sheet("front", [*arm, (y - 0.08, low - 0.26)], (x - 0.012, x + 0.012), GEAR)
        with t.fine():
            line = [
                (3.02, 0.48, 1.6),
                (3.0, 0.8, 1.655),
                (2.84, 1.1, 1.67),
                (2.7, 1.17, 1.66),
                (-1.65, 1.17, 1.658),
            ]
            t.pipe(
                [*line, (-1.75, 1.05, 1.67), (-1.78, _boiler(-1.78)[1], 1.8)], 0.013, PIPE, 8, 0.06
            )
            for x in (2.3, 1.1, -0.4, -1.3):
                t.box((x - 0.012, x + 0.012), (1.14, 1.2), (top, top + 0.014), GEAR, 0.002)

    coil = []
    for k, z in enumerate((1.5, 1.36, 1.22)):
        ends = (-2.02, -2.82) if k % 2 == 0 else (-2.82, -2.02)
        coil += [(u, -1.02, z) for u in ends]
    t.pipe(
        [(-2.34, -1.05, 1.5), *coil, (-2.02, -1.02, 1.09), (-2.9, -1.02, 1.09)],
        0.0185,
        PIPE,
        10,
        0.069,
    )
    with t.fine():
        for x in (-2.18, -2.66):
            t.box((x - 0.015, x + 0.015), (-1.012, -0.99), (1.05, low), GEAR, 0.003)
            for z in (1.5, 1.36, 1.22, 1.09):
                t.box((x - 0.018, x + 0.018), (-1.046, -1.0), (z - 0.026, z + 0.026), GEAR, 0.004)


def brakes(t: Train) -> None:
    """The brake shoes that hang ahead of her drivers, with the beams and rods that pull them on."""
    r = DRIVER_R
    with t.both_sides():
        for x in DRIVERS:
            shoe = [*arc(x, r, r + 0.052, -20, 20, 7), *arc(x, r, r + 0.004, 20, -20, 7)]
            t.sheet("side", shoe, (0.7, 0.79), GEAR.shaded(1.15), bevel=0.004)
            pin = (x + r + 0.075, 0.745, r)
            t.box((pin[0] - 0.045, pin[0] + 0.02), (0.72, 0.77), (r - 0.07, r + 0.07), GEAR, 0.008)
            t.bar(
                [(pin[0], 0.62, 1.05), (pin[0], 0.68, r + 0.02), (pin[0] - 0.02, 0.68, 0.36)],
                0.022,
                0.06,
                GEAR,
                (1, 0, 0),
            )
            t.box((pin[0] - 0.045, pin[0] + 0.045), (0.58, 0.66), (0.99, 1.1), GEAR, 0.008)
            with t.fine():
                nut(t, (pin[0], 0.77, r), (0, 1, 0), FORGED, 0.02)
                nut(t, (pin[0], 0.66, 1.05), (0, 1, 0), FORGED, 0.02)
    for x in DRIVERS:
        t.box((x + r + 0.03, x + r + 0.08), (-0.7, 0.7), (0.33, 0.4), GEAR, 0.01)
    t.bar(
        [(DRIVERS[0] + r + 0.05, 0, 0.29), (DRIVERS[-1] - 0.5, 0, 0.29)],
        0.05,
        0.03,
        GEAR,
        (0, 1, 0),
    )
    t.turned((-4.3, 0.18, 0.78), (-3.9, 0.18, 0.78), [(0.0, 0.14), (0.34, 0.14)], GEAR, 24)
    t.tube((-3.96, 0.18, 0.78), (-3.86, 0.18, 0.76), 0.022, STEEL, 10)
    t.box((-3.9, -3.84), (-0.52, 0.52), (0.72, 0.79), GEAR, 0.01)
    t.bar([(-3.87, 0.0, 0.76), (-3.95, 0.0, 0.29)], 0.03, 0.07, GEAR, (0, 1, 0))


def front_end(t: Train) -> None:
    """The deck before the smokebox, the timber beam with its ends rounded in plate, the rod that lifts the coupler's pin over
    it, and the red pilot of slats with a gap for the coupler, a white step at each of its corners."""
    z0, z1 = BEAM[0], BEAM[1]
    low, high = 0.807, 1.17
    skin = 0.42
    with t.both_sides():
        t.box((3.2, BEAM[0] + 0.01), (skin, 0.95), (DECK - 0.03, DECK), PLATE, 0.003)
        t.box((3.2, BEAM[0]), (0.9, 0.95), (1.06, DECK - 0.025), GEAR, 0.005)
        t.box((3.62, 3.7), (0.44, 0.92), (1.05, DECK - 0.025), GEAR)
        with t.fine():
            spots = [
                (x.x, y, DECK) for x in spaced((3.26, 0), (4.05, 0), 0.158) for y in (0.5, 0.92)
            ]
            heads(t, spots, (0, 0, 1), PLATE.shaded(1.3), 0.0105)
            t.box((3.25, BEAM[0]), (0.94, 0.955), (DECK - 0.026, DECK - 0.004), PIPE, 0.003)
    t.box((3.22, BEAM[0]), (-0.43, 0.43), (DECK - 0.05, DECK - 0.03), PLATE)
    ends = 1.386
    middle, r = (z0 + z1) / 2, (z1 - z0) / 2
    plan = [*arc(middle, ends - r, r, 0, 180, 12), *arc(middle, r - ends, r, 180, 360, 12)]
    t.sheet("top", plan, (low, high), BLACK, bevel=0.005)
    with t.both_sides():
        wrap = [
            *arc(middle, ends - r, r + 0.004, -8, 188, 14),
            *arc(middle, ends - r, r - 0.01, 188, -8, 14),
        ]
        t.sheet("top", wrap, (low - 0.003, high + 0.004), GEAR.shaded(1.35), bevel=0.003)
        with t.fine():
            for z in (low + 0.06, high - 0.06):
                t.rivets([(z1 + 0.003, ends - r - 0.004, z)], (1, 0, 0), FORGED, 0.014)
            for y in (0.42, 0.78):
                nut(t, (middle, y, high), (0, 0, 1), FORGED, 0.024)
            nut(t, (z1, 1.19, 1.02), (1, 0, 0), FORGED, 0.026)

    rod = 1.288
    x = middle + 0.03
    with t.fine():
        bent = [
            (x, 1.1, rod),
            (x, 1.235, rod),
            (x + 0.005, 1.3, rod - 0.015),
            (x + 0.03, 1.31, rod - 0.09),
        ]
        bent += [(x + 0.1, 1.31, 1.14), (x + 0.115, 1.3, 0.93), (x + 0.15, 1.24, 0.88)]
        t.pipe([(x, 0.0, rod), *bent], 0.0125, PIPE, 8, 0.03)
        t.pipe([(x, 0.0, rod), *((u, -v, w) for u, v, w in bent)], 0.0125, PIPE, 8, 0.03)
    with t.both_sides():
        t.box((x - 0.028, x + 0.028), (1.135, 1.195), (high, high + 0.014), GEAR, 0.003)
        t.tube((x, 1.165, high), (x, 1.165, rod + 0.055), 0.0125, GEAR, 8)
        with t.fine():
            t.ball((x, 1.165, rod), 0.026, GEAR, 10)
            nut(t, (x, 1.165, rod + 0.05), (0, 0, 1), FORGED, 0.018)
            t.box((x - 0.05, x + 0.02), (0.66, 0.82), (high, high + 0.045), GEAR, 0.006)
            nut(t, (x - 0.015, 0.74, high + 0.045), (0, 0, 1), FORGED, 0.018)
    _coupler(t, z1, 0.86, 1)
    with t.fine():
        t.box((x - 0.014, x + 0.014), (-0.02, 0.02), (rod - 0.03, rod + 0.03), GEAR, 0.004)
        t.bar([(x, 0.0, rod), (x + 0.13, 0.0, rod - 0.02)], 0.02, 0.012, GEAR)
        links = [(x + 0.125, 0.0, rod - 0.03), (x + 0.2, 0.01, rod - 0.17), (z1 + 0.19, 0.03, 1.02)]
        t.links(links, FORGED, 0.046, 0.0052)
    _pilot(t)

    y = -0.43
    out = z1 + 0.33
    t.pipe(
        [(4.0, y, high + 0.05), (z1 + 0.02, y, high + 0.05), (z1 + 0.12, y, high + 0.03)],
        0.024,
        GEAR,
        10,
        0.0,
    )
    hang = curved(
        [
            (z1 + 0.12, y, high + 0.03),
            (z1 + 0.2, y, high - 0.03),
            (z1 + 0.26, y + 0.01, 0.92),
            (out, y + 0.03, 0.62),
            (out + 0.05, y + 0.05, 0.46),
        ],
        6,
    )
    hose(t, hang, 0.029, HOSE, 0.032, STEEL)
    with t.fine():
        end, way = Vector(hang[-1]), (Vector(hang[-1]) - Vector(hang[-2])).normalized()
        t.turned(
            end - way * 0.03,
            end + way,
            [(0.0, 0.03), (0.07, 0.032), (0.075, 0.046), (0.11, 0.046), (0.115, 0.02)],
            FORGED,
            12,
        )
        t.nut((z1 + 0.05, y, high + 0.044), (z1 + 0.09, y, high + 0.036), 0.036, FORGED)
        _handle(t, (z1 - 0.05, y, high + 0.05))


def _handle(t: Train, at: Point) -> None:
    """The handle that shuts a brake pipe at the end of a vehicle."""
    x, y, z = at
    t.tube(at, (x, y, z + 0.052), 0.013, FORGED, 8)
    t.bar(
        [
            (x - 0.02, y, z + 0.052),
            (x + 0.03, y + 0.02, z + 0.052),
            (x + 0.075, y + 0.09, z + 0.045),
        ],
        0.02,
        0.008,
        FORGED,
    )


def _coupler(t: Train, x: float, z: float, way: int) -> None:
    """An automatic coupler with its knuckle, reaching out `way` from a beam's face at x, with the plate it is held in."""
    iron = Paint((58, 50, 48), "iron")
    with t.moved(x, 0.0, z, 0.0 if way > 0 else 180.0):
        t.box((0.0, 0.03), (-0.235, 0.235), (-0.16, 0.37), GEAR, 0.006)
        t.box((0.02, 0.05), (-0.2, 0.2), (-0.13, 0.17), FLAT, 0.008)
        with t.fine():
            for y in (-0.19, 0.19):
                nut(t, (0.03, y, 0.32), (1, 0, 0), FORGED, 0.018)
                shape = [(0.0, 0.05), (0.012, 0.05), (0.018, 0.04), (0.022, 0.0)]
                t.turned((0.03, y, 0.22), (9, y, 0.22), shape, GEAR, 16)
                nut(t, (0.045, y, 0.22), (1, 0, 0), FORGED, 0.03)
        shank = [
            [
                (0.03, -0.085, -0.085),
                (0.03, 0.085, -0.085),
                (0.03, 0.085, 0.085),
                (0.03, -0.085, 0.085),
            ],
            [
                (0.13, -0.075, -0.08),
                (0.13, 0.075, -0.08),
                (0.13, 0.075, 0.08),
                (0.13, -0.075, 0.08),
            ],
        ]
        t.loft(shank, iron)
        guard = [
            (0.11, -0.085),
            (0.2, -0.105),
            (0.31, -0.185),
            (0.325, -0.165),
            (0.27, -0.06),
            (0.235, 0.0),
            (0.2, 0.055),
            (0.12, 0.085),
        ]
        t.sheet("top", guard, (-0.13, 0.13), iron, bevel=0.012)
        jaw = [
            *arc(0.225, 0.11, 0.062, 80, 260, 8),
            (0.225, 0.02),
            (0.28, -0.005),
            (0.335, 0.02),
            (0.36, 0.075),
        ]
        jaw += [(0.33, 0.13), (0.26, 0.172)]
        t.sheet("top", jaw, (-0.118, 0.118), iron.shaded(1.15), bevel=0.014)
        t.tube((0.235, 0.115, -0.15), (0.235, 0.115, 0.155), 0.02, FORGED, 12)
        with t.fine():
            t.turned(
                (0.235, 0.115, 0.0),
                (0.235, 0.115, 9),
                [(0.15, 0.03), (0.168, 0.03), (0.17, 0.0)],
                FORGED,
                6,
            )
            t.box((0.15, 0.2), (-0.025, 0.035), (0.125, 0.165), FORGED, 0.006)
            t.box((0.33, 0.337), (-0.0, 0.075), (-0.03, 0.03), DEEP, 0.002)


def _pilot(t: Train) -> None:
    x = BEAM[1]
    timber = RED.shaded(0.97)

    def nose(y: float) -> float:
        return 4.83 - 0.3 * abs(y) / 1.05

    foot = [(nose(1.05) + 0.045, -1.05), (nose(0.0) + 0.045, 0.0), (nose(1.05) + 0.045, 1.05)]
    behind = [(u - 0.1, v) for u, v in foot[::-1]]
    t.sheet("top", [*foot, *behind], (0.165, 0.262), RED, bevel=0.006)
    with t.both_sides():
        t.box((x, x + 0.13), (0.3, 0.84), (0.7, 0.985), timber.shaded(0.8), 0.006)
        t.box((x, x + 0.22), (0.835, 1.105), (0.7, 1.005), RED, 0.008)
        t.box((x + 0.01, x + 0.1), (0.86, 1.04), (0.25, 0.71), timber.shaded(0.9), 0.006)
        long = [(0.34 + 0.11 * k, 0.99) for k in range(5)]
        for y, top in [*long, (0.22, 0.6), (0.11, 0.6)]:
            _slat(t, y, top, nose(y))
        with t.fine():
            for y in (0.47, 0.965):
                shape = [(0.0, 0.034), (0.012, 0.034), (0.02, 0.022), (0.05, 0.02), (0.056, 0.0)]
                h = 0.985 if y < 0.8 else 1.005
                t.turned((x + 0.085, y, h), (x + 0.085, y, 9), shape, RED, 8)
            shape = [(0.0, 0.034), (0.008, 0.034), (0.014, 0.026)]
            t.turned((x + 0.22, 0.965, 0.86), (9, 0.965, 0.86), shape, RED, 14)
            nut(t, (x + 0.232, 0.965, 0.86), (1, 0, 0), RED, 0.02)
            for y in (0.17, 0.46, 0.76):
                spot = Vector((nose(y) + 0.045, y, 0.212))
                nut(t, spot, (1, 0.29, 0), RED, 0.018)
        t.box((x + 0.02, x + 0.1), (-0.001, 0.31), (0.545, 0.615), timber.shaded(0.8), 0.005)
        t.bar(
            [(x + 0.02, 0.62, 0.72), (nose(0.6) - 0.06, 0.62, 0.25)], 0.045, 0.02, GEAR, (0, 1, 0)
        )
        tread = [(x + 0.03, 0.8), (x + 0.3, 0.8), *arc(x + 0.165, 1.17, 0.135, 0, 180, 10)]
        t.sheet("top", tread, (0.268, 0.296), WHITE, bevel=0.005)
        t.box((x + 0.03, x + 0.05), (0.84, 1.06), (0.29, 0.39), WHITE, 0.004)
        with t.fine():
            for y in (0.88, 1.02):
                nut(t, (x + 0.05, y, 0.345), (1, 0, 0), WHITE.shaded(0.8), 0.014)
            for k in range(5):
                y = 0.86 + 0.085 * k
                t.box((x + 0.07, x + 0.26), (y, y + 0.008), (0.2955, 0.2985), WHITE.shaded(0.72))
        brace = [(x + 0.06, 1.0, 0.27), (x + 0.02, 0.98, 0.2), (x - 0.1, 0.92, 0.55)]
        t.bar(brace, 0.03, 0.014, GEAR, (0, 1, 0))
    _slat(t, 0.0, 0.6, nose(0.0))


def _slat(t: Train, y: float, top: float, tip: float) -> None:
    """One wedge of the pilot, wider and standing further out at its foot than at its head."""
    head = BEAM[1] + 0.2 if top > 0.8 else BEAM[1] + 0.2 + (tip - BEAM[1] - 0.2) * 0.5
    rows = []
    for x, z, half, deep in ((tip + 0.02, 0.262, 0.034, 0.13), (head, top, 0.021, 0.085)):
        rows.append(
            [
                (x - deep, y - half, z),
                (x, y - half * 0.55, z),
                (x, y + half * 0.55, z),
                (x - deep, y + half, z),
            ]
        )
    t.loft(rows, RED)
    with t.fine():
        way = Vector((top - 0.262, 0, tip + 0.02 - head)).normalized()
        for share in (0.1, 0.43) if top > 0.8 and abs(abs(y) - 0.34) < 0.01 else (0.12,):
            at = Vector((head, y, top)).lerp(Vector((tip + 0.02, y, 0.262)), share)
            shape = [(0.0004, 0.0125), (0.0012, 0.0115), (0.0012, 0.0)]
            t.turned(at, at + way, shape, RED.shaded(0.35), 8, caps=False)


ROOFLINE = (
    (0.0, 3.955),
    (0.2, 3.95),
    (0.4, 3.935),
    (0.57, 3.915),
    (0.74, 3.89),
    (0.88, 3.86),
    (1.01, 3.825),
    (1.12, 3.783),
    (1.22, 3.735),
    (1.3, 3.685),
    (1.36, 3.63),
    (1.405, 3.575),
    (1.43, 3.52),
    (1.445, 3.465),
    (1.45, 3.41),
)
"""The section of the cab's roof from its crown out: a broad arch turned down over the windows."""
ROOF_REACH = (-5.45, -2.6)
INSIDE = CAB_OUT - 0.03
FLOOR, SIDE = 1.2, 1.62
"""The floor between the frames where they fire her, and the one over the wheels at each side."""


def _roof_height(y: float) -> float:
    for (a, za), (b, zb) in pairwise(ROOFLINE):
        if abs(y) <= b:
            return za + (zb - za) * (abs(y) - a) / (b - a)
    return ROOFLINE[-1][1]


def _roof(t: Train) -> None:
    """The tin roof, arched and turned down over the windows, reaching far back over the tender, with its hatch half up."""
    rear, ahead = ROOF_REACH
    across = [(-y, z) for y, z in ROOFLINE[:0:-1]] + list(ROOFLINE)
    stops = [ahead, -3.2, -4.25, -4.85, rear]
    for k, (a, b) in enumerate(pairwise(stops)):
        with t.tinted(patches(0.5, 0.1, 5.0 * k)):
            for i in range(3 if a - b > 0.9 else 2):
                n = 3 if a - b > 0.9 else 2
                p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                for (y, z), (w, v) in pairwise(across):
                    t.face(
                        [(p, y, z), (q, y, z), (q, w, v), (p, w, v)], ROOF, (0, (y + w) * 0.6, 1.2)
                    )
    for (y, z), (w, v) in pairwise(across):
        inner = [(y * 0.988, z - 0.03), (w * 0.988, v - 0.03)]
        t.face(
            [(rear, *inner[0]), (ahead, *inner[0]), (ahead, *inner[1]), (rear, *inner[1])],
            GREEN,
            (0, -(y + w) * 0.6, -1.2),
        )
        for x, way in ((rear, -1), (ahead, 1)):
            t.face(
                [(x, y, z), (x, w, v), (x, *inner[1]), (x, *inner[0])],
                ROOF.shaded(0.75),
                (way, 0, 0),
            )
    with t.both_sides():
        y, z = ROOFLINE[-1]
        t.face(
            [
                (rear, y, z),
                (ahead, y, z),
                (ahead, y * 0.988, z - 0.03),
                (rear, y * 0.988, z - 0.03),
            ],
            ROOF.shaded(0.7),
            (0, 0.5, -1),
        )
        gutter = [
            (y - 0.012, z - 0.012),
            (y + 0.034, z - 0.012),
            (y + 0.04, z + 0.018),
            (y + 0.028, z + 0.018),
            (y + 0.024, z),
            (y - 0.004, z),
        ]
        with t.fine():
            t.sheet("front", gutter, (CAB[0] - 0.06, ahead - 0.03), ROOF.shaded(0.85))
            rows = [
                (x.x, y - 0.006, z + 0.05)
                for x in spaced((rear + 0.05, 0), (ahead - 0.05, 0), 0.14)
            ]
            heads(t, rows, (0, 1, 0.1), ROOF.shaded(0.85), 0.01)
    with t.fine():
        for x in stops[1:-1]:
            t.bar([(x, y, z + 0.003) for y, z in across[2:-2]], 0.03, 0.01, ROOF.shaded(0.72))
        for x in (rear + 0.06, -4.6, -3.9, -3.2):
            rib = [(x, y * 0.985, z - 0.05) for y, z in across[4:-4:2]]
            t.bar(rib, 0.04, 0.04, GREEN.shaded(0.84))
        for x, way in ((rear, -1), (ahead, 1)):
            bead = [(x + way * 0.004, y, z - 0.012) for y, z in across]
            t.bar(bead, 0.014, 0.024, ROOF.shaded(0.6))
    x0, x1, wide = -4.8, -3.74, 0.4
    lid, dark = ROOF.shaded(1.06), ROOF.shaded(0.75)
    ridge = [(y, _roof_height(y)) for y in (-wide, -wide / 2, 0.0, wide / 2, wide)]
    for (a, b), (c, d) in pairwise(ridge):
        t.face(
            [(x0, a, b + 0.008), (x1, a, b + 0.008), (x1, c, d + 0.008), (x0, c, d + 0.008)],
            lid,
            (0, 0, 1),
        )
    with t.fine():
        for (a, b), (c, d) in pairwise(ridge):
            quad = [(x0, a, b + 0.075), (x1, a, b + 0.045), (x1, c, d + 0.045), (x0, c, d + 0.075)]
            t.face(quad, lid, (0, 0, 1))
            t.face([Vector(p) - Vector((0, 0, 0.014)) for p in quad], SOOTY, (0, 0, -1))
            for x, way, lift in ((x0, -1, 0.075), (x1, 1, 0.045)):
                t.face(
                    [
                        (x, a, b + lift - 0.014),
                        (x, c, d + lift - 0.014),
                        (x, c, d + lift),
                        (x, a, b + lift),
                    ],
                    dark,
                    (way, 0, 0),
                )
        with t.both_sides():
            z = _roof_height(wide)
            t.face(
                [
                    (x0, wide, z + 0.061),
                    (x1, wide, z + 0.031),
                    (x1, wide, z + 0.045),
                    (x0, wide, z + 0.075),
                ],
                dark,
                (0, 1, 0),
            )
            t.box((x0 + 0.03, x1 - 0.03), (wide - 0.05, wide - 0.03), (z - 0.01, z + 0.03), dark)
            t.tube(
                (x1, 0.12, _roof_height(0.2) + 0.04),
                (x1, 0.3, _roof_height(0.2) + 0.035),
                0.011,
                FORGED,
                8,
            )
        for x in (x0 + 0.03, x1 - 0.03):
            t.box((x - 0.01, x + 0.01), (-wide + 0.03, wide - 0.03), (3.93, 3.985), dark)


def _sash(
    t: Train,
    name: str,
    at: float,
    u: tuple[float, float],
    v: tuple[float, float],
    rail: float | None = None,
) -> None:
    """A glazed window in its varnished frame, on a wall whose outside is at `at`, with one bar across it at `rail`."""
    way = 1 if at > 0 or name == "front" else -1
    plane = "side" if name in ("left", "right") else "front"

    def lay(a: float, b: float) -> tuple[float, float]:
        return min(at + way * a, at + way * b), max(at + way * a, at + way * b)

    ring = rect(u[0] + 0.034, u[1] - 0.034, v[0] + 0.034, v[1] - 0.034)
    outer = rect(u[0] - 0.004, u[1] + 0.004, v[0] - 0.004, v[1] + 0.004)
    t.sheet(plane, outer, lay(-0.016, -0.008), VARNISH, [ring])
    t.sheet(plane, outer, lay(-0.027, -0.0165), CHERRY, [ring])
    t.sheet(
        plane, rect(u[0] + 0.03, u[1] - 0.03, v[0] + 0.03, v[1] - 0.03), lay(-0.019, -0.016), WINDOW
    )
    if rail is not None:
        t.sheet(
            plane,
            rect(u[0] + 0.03, u[1] - 0.03, rail - 0.02, rail + 0.02),
            lay(-0.015, -0.006),
            VARNISH,
        )
        t.sheet(
            plane,
            rect(u[0] + 0.03, u[1] - 0.03, rail - 0.02, rail + 0.02),
            lay(-0.025, -0.0195),
            CHERRY,
        )
    with t.fine():
        edge = [(-0.011, 0.0), (-0.008, 0.007), (0.007, 0.007), (0.011, 0.0)]
        t.moulding(
            name,
            at,
            rect(u[0] - 0.01, u[1] + 0.01, v[0] - 0.01, v[1] + 0.01),
            edge,
            BLACK.shaded(1.25),
        )


def cab(t: Train) -> None:
    """The steel cab, riveted and black, with her number in a white frame on each side, a window of two sashes and an open one
    with an arm rest behind it, and in front a narrow window each side of the boiler and two low ones over it."""
    back, front = CAB
    out, low, top = CAB_OUT, BOARDS, 3.43
    gap, pane = rect(-4.46, -3.72, 2.47, 3.33, 0.03, 2), (-3.6, -2.85)
    high = (2.43, 3.31)
    with t.both_sides():
        holes = [gap, rect(*pane, *high)]
        t.sheet("side", rect(back, front, low, top), (out - 0.012, out), BLACK, holes)
        t.sheet(
            "side",
            rect(back + 0.02, front - 0.02, low, top),
            (out - 0.03, out - 0.012),
            GREEN,
            holes,
        )
        _sash(t, "left", out, pane, high, 2.835)
        with t.fine():
            edge = [(-0.012, 0.0), (-0.009, 0.009), (0.009, 0.009), (0.012, 0.0)]
            t.moulding(
                "left", out, rect(-4.47, -3.71, 2.46, 3.34, 0.035, 2), edge, BLACK.shaded(1.25)
            )
            for x in (back + 0.035, front - 0.035):
                rows = [(x, out, z.x) for z in spaced((low + 0.05, 0), (top - 0.04, 0), 0.085)]
                heads(t, rows, (0, 1, 0), BLACK.shaded(1.3), 0.011)
            row = [(x.x, out, 2.355) for x in spaced((back + 0.1, 0), (front - 0.1, 0), 0.085)]
            heads(t, row, (0, 1, 0), BLACK.shaded(1.3), 0.011)
            post = [(x, out, z.x) for x in (-3.66,) for z in spaced((2.46, 0), (3.34, 0), 0.11)]
            heads(t, post, (0, 1, 0), BLACK.shaded(1.3), 0.011)
        t.box((-4.79, -3.66), (out - 0.06, out + 0.075), (2.425, 2.472), OAKEN, 0.012)
        with t.fine():
            for x in (-4.35, -3.85):
                bracket = [(out, 2.425), (out + 0.065, 2.425), (out + 0.01, 2.33), (out, 2.33)]
                t.sheet("front", bracket, (x - 0.008, x + 0.008), GEAR)
        t.box(
            (back - 0.03, back + 0.04), (out - 0.07, out + 0.003), (low - 0.02, top), BLACK, 0.006
        )
        t.box(
            (back - 0.02, front),
            (BOARD_OUT - 0.09, BOARD_OUT - 0.004),
            (BOARDS - 0.05, BOARDS),
            BOARD,
        )
        t.box(
            (back - 0.09, front),
            (BOARD_OUT - 0.035, BOARD_OUT - 0.022),
            (BOARDS - 0.095, BOARDS - 0.048),
            GEAR,
        )
        with only_afar(t, BLACK, 0.7):
            t.box(
                (back - 0.09, front),
                (BOARD_OUT - 0.006, BOARD_OUT - 0.002),
                (BOARDS - 0.05, BOARDS + 0.012),
                WHITE,
            )
        with t.fine():
            t.box(
                (back - 0.09, front),
                (BOARD_OUT - 0.012, BOARD_OUT),
                (BOARDS - 0.03, BOARDS + 0.014),
                WHITE,
                0.002,
            )
    for name, s in (("left", 1), ("right", -1)):
        ring = panel((-4.57, -2.82), (1.71, 2.29), 0.03, 3)
        lined(
            t, name, s * out, ring, [(0.0, 0.028, WHITE), (0.028, 0.072, BLACK)], BLACK, share=0.95
        )
        with t.faint(BLACK, 0.2):
            t.lettering(
                "3", name, s * (out + 0.001), (-3.695, 2.0), 0.31, WHITE, "clarendon", bold=0.005
            )

    crown = [(y, z - 0.028) for y, z in ROOFLINE if y < 1.3]
    z, r = _boiler(front)
    hug = arc(0.0, z, r + 0.004, 180.0, 0.0, 30)
    wall = [(-out, low), (-r - 0.004, low), *hug, (r + 0.004, low), (out, low), (out, 3.6)]
    wall += [(y, v) for y, v in crown[::-1]] + [(-y, v) for y, v in crown[1:]] + [(-out, 3.6)]
    tall = [(sorted((s * 0.93, s * 1.23)), (2.45, 3.33)) for s in (-1, 1)]
    small = [(sorted((s * 0.25, s * 0.68)), (3.2, 3.46)) for s in (-1, 1)]
    holes = [rect(*u, *v) for u, v in tall + small]
    t.sheet("front", wall, (front - 0.012, front), BLACK, holes)
    lining = [(max(-INSIDE, min(INSIDE, y)), v) for y, v in wall]
    t.sheet("front", lining, (front - 0.03, front - 0.012), GREEN, holes)
    for u, v in tall:
        _sash(t, "front", front, tuple(u), v, 2.88)
    for u, v in small:
        _sash(t, "front", front, tuple(u), v)
    with t.both_sides():
        with t.fine():
            rows = [(front, out - 0.035, q.x) for q in spaced((low + 0.05, 0), (3.6, 0), 0.1)]
            heads(t, rows, (1, 0, 0), BLACK.shaded(1.3), 0.011)
            row = [(front, q.x, 2.37) for q in spaced((r + 0.07, 0), (out - 0.09, 0), 0.075)]
            heads(t, row, (1, 0, 0), BLACK.shaded(1.3), 0.011)
            ring = [_on_boiler(front, a, 0.05) for a in range(4, 88, 7)]
            heads(t, [(front, p.y, p.z) for p in ring], (1, 0, 0), BLACK.shaded(1.3), 0.011)
        angle = [(p.y, p.z) for p in (_on_boiler(front, a, 0.002) for a in range(0, 93, 8))]
        far = [(p.y, p.z) for p in (_on_boiler(front, a, 0.03) for a in range(92, -1, -8))]
        with t.fine():
            t.sheet("front", [*angle, *far], (front, front + 0.012), BLACK.shaded(1.2))
        arch = curved(
            [(out - 0.06, 2.95), (out - 0.09, 3.15), (out - 0.22, 3.33), (out - 0.5, 3.42)], 4
        )
        lintel = [
            *[(p.x, p.y) for p in arch],
            (0.0, 3.47),
            *[(y, v) for y, v in crown],
            (out - 0.02, 3.6),
        ]
        t.sheet("front", lintel, (back + 0.004, back + 0.024), BLACK)

        x, y = back - 0.27, 1.25
        iron = curved(
            [
                (x, y, 1.2),
                (x, y, 2.3),
                (x + 0.02, y, 2.46),
                (x + 0.09, y, 2.525),
                (x + 0.24, y, 2.53),
            ],
            3,
        )
        t.pipe([tuple(p) for p in iron], 0.0165, PIPE, 10, 0.0)
        with t.fine():
            t.turned(
                (back - 0.03, y, 2.53),
                (x, y, 2.53),
                [(0.0, 0.034), (0.008, 0.034), (0.014, 0.02)],
                PIPE,
                10,
            )
        t.bar(
            [(x, y, 1.21), (x + 0.012, y, 1.085), (back - 0.05, y, 1.082)],
            0.05,
            0.02,
            GEAR,
            (0.3, 0, 1),
        )
        for z_, u0, u1 in ((1.06, -4.74, -4.4), (0.5, -4.74, -4.4)):
            t.box((u0, u1), (1.0, 1.3), (z_ - 0.014, z_ + 0.014), PLATE.shaded(1.3), 0.005)
            with t.fine():
                t.box((u0, u1), (1.0, 1.01), (z_, z_ + 0.07), GEAR)
                for a, b in product(range(6), range(4)):
                    p = (u0 + 0.045 + 0.05 * a, 1.07 + 0.055 * b, z_ + 0.014)
                    t.turned(p, (p[0], p[1], 9), [(0.0, 0.011), (0.004, 0.0)], STEEL, 4, caps=False)
        for u in (-4.72, -4.42):
            t.bar([(u, 1.12, 1.6), (u, 1.0, 1.4), (u, 0.99, 0.49)], 0.018, 0.05, GEAR, (1, 0, 0))
    _roof(t)


def footplate(t: Train) -> None:
    """Where her crew work, after a picture of her backhead: the bare plate with its rows of stays, the throttle lever that
    runs across to the driver, the big gauge on its bracket, the lubricator, lagged steam pipes to an injector each side,
    guarded water glasses, and a shelf with the oil cans over the fire door."""
    back, front = CAB
    x = BACKHEAD
    t.boards(
        "top",
        (back - 0.03, x + 0.05),
        (-0.46, 0.46),
        (FLOOR - 0.035, FLOOR),
        6,
        FLOORING,
        seed=3,
        groove=0.004,
    )
    with t.both_sides():
        t.boards(
            "top",
            (back, front - 0.03),
            (0.46, INSIDE),
            (SIDE - 0.04, SIDE),
            5,
            FLOORING,
            seed=5,
            groove=0.004,
        )
        t.box((back, x + 0.1), (0.455, 0.475), (FLOOR - 0.03, SIDE), DEEP)
        t.box((back + 0.02, front), (0.47, 1.28), (SIDE - 0.075, SIDE - 0.04), DEEP)
        t.box((-4.6, -3.9), (0.84, INSIDE), (SIDE, 2.02), GREEN.shaded(0.9), 0.008)
        t.box((-4.62, -3.88), (0.82, INSIDE), (2.02, 2.1), CUSHION, 0.025)
        with t.fine():
            t.box((-4.64, -4.58), (0.86, INSIDE - 0.02), (2.2, 2.42), CUSHION, 0.018)
            sunk = [(-0.014, 0.0), (-0.01, 0.008), (0.01, 0.008), (0.014, 0.0)]
            t.moulding("right", 0.84, rect(-4.54, -3.96, 1.68, 1.96), sunk, GREEN)

    z, r = _boiler(-2.73)
    r += 0.002
    low = SIDE - 0.02
    shape = [
        (0.46, FLOOR),
        (0.46, low),
        (r - 0.01, low),
        *arc(0.0, z, r - 0.01, 0.0, 180.0, 36),
        (-r + 0.01, low),
        (-0.46, low),
        (-0.46, FLOOR),
    ]
    with t.tinted(patches(0.22, 0.2, 9.0)):
        t.sheet("front", shape, (x, x + 0.03), BARE)
    rim = [
        (r, low),
        *arc(0.0, z, r, 0.0, 180.0, 36),
        (-r, low),
        (0.07 - r, low),
        *arc(0.0, z, r - 0.07, 180.0, 0.0, 36),
        (r - 0.07, low),
    ]
    t.sheet("front", rim, (x - 0.012, x + 0.005), FORGED.shaded(1.2), bevel=0.004)
    with t.fine():
        rows = [p for p in around((x - 0.012, 0, z), (-1, 0, 0), r - 0.034, 58) if p.z > z]
        rows += [
            (x - 0.012, s * (r - 0.034), z - 0.04 - 0.083 * k) for s in (-1, 1) for k in range(7)
        ]
        heads(t, rows, (-1, 0, 0), FORGED.shaded(1.4), 0.013)
        stays = [
            (x, y, v) for y in (-0.21, -0.07, 0.07, 0.21) for v in (2.72, 2.57, 2.42, 2.28, 2.13)
        ]
        stays += [
            (x, s * y, v)
            for s in (-1, 1)
            for y, v in ((0.36, 2.66), (0.5, 2.5), (0.52, 2.32), (0.52, 2.13), (0.38, 2.13))
        ]
        for p in stays:
            if abs(p[1]) > 0.1 or p[2] < 2.6:
                t.turned(
                    p,
                    (-9, p[1], p[2]),
                    [(0.0, 0.026), (0.008, 0.023), (0.015, 0.012), (0.017, 0.0)],
                    BARE.shaded(0.6),
                    8,
                    caps=False,
                )

    def oval(v: float, wide: float, high: float, n: int = 24) -> Outline:
        return [(wide * a, v + high * b) for a, b in circle(0, 0, 1.0, n)]

    door = 1.5
    t.sheet("front", oval(door, 0.27, 0.2), (x - 0.03, x), FORGED, bevel=0.006)
    t.sheet(
        "front", oval(door, 0.225, 0.158), (x - 0.055, x - 0.028), SOOTY.shaded(1.2), bevel=0.006
    )
    with t.fine():
        for h in (door - 0.08, door + 0.08):
            t.box((x - 0.067, x - 0.05), (-0.03, 0.29), (h - 0.016, h + 0.016), FORGED, 0.003)
        t.tube((x - 0.045, 0.29, door - 0.13), (x - 0.045, 0.29, door + 0.13), 0.014, STEEL, 10)
        latch = [(x - 0.062, -0.13, door), (x - 0.1, -0.17, door), (x - 0.1, -0.3, door + 0.03)]
        t.bar(latch, 0.016, 0.022, STEEL)
    shelf = [
        (x - 0.2, 1.775),
        (x, 1.775),
        (x, 1.75),
        (x - 0.19, 1.75),
        (x - 0.215, 1.72),
        (x - 0.225, 1.73),
    ]
    t.sheet("side", shelf, (-0.42, 0.42), GEAR.shaded(1.15))
    for y, words, paint in ((0.1, "ENGINE", OILY), (-0.16, "VALVE", COPPER)):
        can = [
            (0.0, 0.0),
            (0.0, 0.085),
            (0.006, 0.09),
            (0.13, 0.09),
            (0.14, 0.084),
            (0.15, 0.04),
            (0.17, 0.038),
        ]
        t.turned(
            (x - 0.1, y, 1.775),
            (x - 0.1, y, 9),
            [*can, (0.176, 0.0)],
            paint.shaded(0.8),
            18,
            caps=False,
        )
        with t.fine():

            def wrap(p: Vector, y: float = y) -> Point:
                a = -(p.y - y) / 0.0905
                reach = 0.0905 - p.x
                return x - 0.1 - reach * math.cos(a), y - reach * math.sin(a), p.z

            with t.bent(wrap):
                for word, h in ((words, 1.86), ("OIL", 1.822)):
                    t.lettering(
                        word,
                        "back",
                        0.0,
                        (y, h),
                        0.028,
                        WHITE if y > 0 else Paint((226, 120, 40)),
                        "block",
                        curves=0,
                    )
            grip = [
                (x - 0.1, y - 0.085, 1.88),
                (x - 0.1, y - 0.13, 1.87),
                (x - 0.1, y - 0.13, 1.8),
                (x - 0.1, y - 0.085, 1.79),
            ]
            t.pipe(grip, 0.007, paint, 6, 0.02)
    oil_can(t, (x - 0.09, 0.32, 1.775), 1.35, OILY, 40.0)

    with t.fine():
        gland = [
            (0.0, 0.1),
            (0.016, 0.1),
            (0.02, 0.06),
            (0.05, 0.056),
            (0.055, 0.03),
            (0.13, 0.026),
        ]
        t.turned((x, 0.03, 2.71), (-9, 0.03, 2.71), gland, FORGED.shaded(1.3), 20)
        for p in around((x - 0.016, 0.03, 2.71), (-1, 0, 0), 0.08, 6):
            nut(t, p, (-1, 0, 0), FORGED, 0.015)
        lever = [
            (x - 0.12, 0.27, 2.68),
            (x - 0.13, 0.03, 2.69),
            (x - 0.15, -0.45, 2.73),
            (x - 0.2, -1.02, 2.74),
        ]
        t.bar(lever, 0.018, 0.034, STEEL)
        t.turned(
            (x - 0.19, -0.9, 2.735),
            (x - 0.21, -9, 2.735),
            [(0.0, 0.016), (0.02, 0.024), (0.13, 0.026), (0.2, 0.02), (0.21, 0.0)],
            STEEL,
            10,
        )
        t.bar([(x - 0.1, 0.25, 2.65), (x - 0.12, 0.25, 2.76)], 0.02, 0.03, FORGED)
        sweep = [(x - 0.14 - 0.02 * k, -0.42 - 0.05 * k, 2.63) for k in range(5)]
        t.bar(sweep, 0.012, 0.04, OILY)
        t.box((x - 0.02, x + 0.05), (-0.11, 0.11), (2.92, 3.04), GEAR.shaded(1.2), 0.006)
        t.sheet(
            "front",
            [(-0.1, 3.0), (0.1, 3.0), (0.05, 3.1), (0.045, 3.2), (-0.045, 3.2), (-0.05, 3.1)],
            (x - 0.012, x + 0.004),
            GEAR.shaded(1.2),
        )
    dial(t, (x - 0.01, 0.0, 3.29), (-1, 0, 0), 0.15, BRASS, 70.0)
    dial(t, (x - 0.01, -0.19, 3.61), (-1, 0, 0), 0.11, BRASS, -30.0, ticks=9)
    with t.fine():
        for y in (-0.21, -0.17):
            t.pipe(
                [
                    (x - 0.01, y, 3.5),
                    (x - 0.03, y, 3.4),
                    (x - 0.03, y - 0.05, 3.1),
                    (x - 0.04, -0.42, 2.9),
                    (x - 0.03, -0.6, 2.4),
                ],
                0.006,
                COPPER,
                6,
                0.06,
            )
        t.pipe(
            [(x - 0.02, 0.1, 3.18), (x - 0.03, 0.2, 3.14), (x - 0.03, 0.22, 3.02)],
            0.008,
            COPPER,
            6,
            0.04,
        )

        at = Vector((x - 0.09, -0.5, 3.3))
        fat = [
            (-0.16, 0.0),
            (-0.16, 0.05),
            (-0.13, 0.075),
            (0.02, 0.085),
            (0.1, 0.07),
            (0.12, 0.04),
            (0.2, 0.034),
            (0.21, 0.0),
        ]
        t.turned(at, at + Vector((0, 0, 1)), fat, SOOTY.shaded(0.9), 16, caps=False)
        for k, y in enumerate((-0.075, 0.0, 0.075)):
            p = at + Vector((-0.07, y, -0.05 - 0.02 * (k % 2)))
            t.tube(p, p + Vector((-0.06, 0, 0)), 0.013, OILY, 8)
            t.tube(p + Vector((-0.045, 0, 0.03)), p + Vector((-0.045, 0, -0.13)), 0.012, OILY, 8)
            t.bar([p + Vector((-0.06, -0.03, 0)), p + Vector((-0.06, 0.03, 0))], 0.012, 0.01, OILY)
        t.box((at.x + 0.02, x + 0.03), (-0.535, -0.465), (2.68, 3.24), GEAR, 0.004)

        for s, y in ((1, 0.44), (-1, -0.38)):
            t.turned(
                (x - 0.07, y, 2.24),
                (x - 0.07, y, 9),
                [(0.0, 0.03), (0.02, 0.048), (0.26, 0.048), (0.28, 0.03)],
                BLACK,
                16,
            )
            for v in (2.2, 2.55):
                t.tube((x, y, v), (x - 0.08, y, v), 0.018, OILY, 10)
                t.ball((x - 0.08, y, v), 0.026, OILY, 8)
            t.pipe(
                [
                    (x - 0.07, y, 2.2),
                    (x - 0.07, y, 1.95),
                    (x - 0.04, y + s * 0.06, 1.7),
                    (x - 0.04, y + s * 0.06, 1.3),
                ],
                0.01,
                COPPER,
                6,
                0.05,
            )
        for y in (0.3, 0.0, -0.28):
            cock(t, (x, y, 2.05), (-1, 0, 0), 1.25, OILY)
    with t.both_sides():
        lag = curved(
            [
                (x + 0.12, 0.16, 3.12),
                (x + 0.06, 0.26, 3.36),
                (x + 0.0, 0.46, 3.42),
                (x - 0.04, 0.66, 3.2),
                (x - 0.045, 0.76, 2.92),
            ],
            4,
        )
        t.pipe([tuple(p) for p in lag], 0.036, LAGGING, 10, 0.0)
        with t.fine():
            body = [
                (0.0, 0.03),
                (0.02, 0.055),
                (0.1, 0.055),
                (0.12, 0.04),
                (0.2, 0.04),
                (0.22, 0.05),
                (0.27, 0.05),
                (0.28, 0.03),
            ]
            t.turned((x - 0.045, 0.76, 2.94), (x - 0.045, 0.76, 0), body, OILY, 14)
            t.handwheel((x - 0.125, 0.76, 2.86), (-1, 0, 0), 0.055, FORGED, 5)
            t.tube((x - 0.045, 0.76, 2.86), (x - 0.125, 0.76, 2.86), 0.01, OILY, 6)
            down = [
                (x - 0.045, 0.76, 2.68),
                (x - 0.045, 0.78, 2.3),
                (x - 0.045, 0.84, 1.95),
                (x - 0.045, 0.84, SIDE),
            ]
            t.pipe(down, 0.024, PIPE, 10, 0.08)
            for y in (0.62, 0.68):
                t.pipe(
                    [
                        (x - 0.05, y, 2.62),
                        (x - 0.05, y, 2.0),
                        (x - 0.06, y + 0.04, 1.8),
                        (x - 0.06, y + 0.04, SIDE),
                    ],
                    0.013,
                    PIPE,
                    7,
                    0.06,
                )
                t.handwheel((x - 0.095, y, 2.34), (-1, 0, 0), 0.034, FORGED, 4)
                t.tube((x - 0.05, y, 2.34), (x - 0.095, y, 2.34), 0.008, OILY, 6)
    with t.fine():
        links = [
            (x - 0.17, -0.44, 2.72),
            (x - 0.14, -0.45, 2.4),
            (x - 0.15, -0.43, 2.1),
            (x - 0.12, -0.42, 1.85),
        ]
        t.links(links, STEEL, 0.058, 0.0075)
        funnel = [
            (0.0, 0.012),
            (0.09, 0.014),
            (0.1, 0.02),
            (0.24, 0.1),
            (0.245, 0.1),
            (0.245, 0.095),
            (0.1, 0.014),
            (0.09, 0.0),
        ]
        t.turned((x - 0.12, -0.72, 2.12), (x - 0.12, -0.72, 9), funnel, SOOTY, 14, caps=False)
        t.tube((x - 0.09, 0.03, 3.42), (x - 0.09, 0.03, 3.68), 0.055, BLACK, 14)

        foot, high = (-3.72, -0.74, 1.35), (-3.86, -0.74, 2.74)
        t.bar([foot, high], 0.02, 0.066, STEEL, (1, 0, 0))
        t.turned(
            high,
            (-3.88, -0.74, 2.94),
            [(0.0, 0.02), (0.02, 0.025), (0.14, 0.025), (0.16, 0.014), (0.165, 0.0)],
            STEEL,
            12,
        )
        t.bar([(-3.79, -0.74, 2.4), (-3.805, -0.74, 2.84)], 0.009, 0.013, STEEL, (1, 0, 0))
        rack = [
            (-3.72 + 0.86 * math.cos(math.radians(a)), 1.35 + 0.86 * math.sin(math.radians(a)))
            for a in range(70, 126, 5)
        ]
        for y in (-0.774, -0.706):
            t.bar([(p, y, q) for p, q in rack], 0.012, 0.05, FORGED)
        for u, v in ((-4.18, 2.05), (-3.45, 2.14)):
            t.box((u - 0.02, u + 0.02), (-0.78, -0.7), (SIDE, v), FORGED)
        t.tube((-4.0, -1.0, SIDE), (-4.0, -1.0, SIDE + 0.62), 0.022, FORGED, 10)
        t.turned(
            (-4.0, -1.0, SIDE + 0.62),
            (-4.0, -1.0, 9),
            [(0.0, 0.05), (0.06, 0.06), (0.12, 0.05), (0.13, 0.0)],
            OILY,
            14,
        )
        t.bar([(-4.0, -1.0, SIDE + 0.75), (-4.14, -0.86, SIDE + 0.77)], 0.016, 0.02, OILY)

    steel = Paint((68, 64, 61))
    with t.leaning((-4.7, 0, FLOOR + 0.0115), (0.14, 0, 1)):
        apron = rounded(
            [(0.0, -0.44), (0.0, 0.44), (-0.84, 0.44), (-0.84, -0.44)], [0, 0, 0.06, 0.06], 3
        )
        t.sheet("top", apron, (0.0, 0.012), steel, bevel=0.003)
        with t.fine():
            for i, j in product(range(12), range(13)):
                u, v = -0.07 - 0.064 * i, -0.39 + 0.065 * j
                a = 0.012 if (i + j) % 2 else -0.012
                quad = [
                    (u - 0.014, v - a),
                    (u - a * 0.3, v + 0.005),
                    (u + 0.014, v + a),
                    (u + a * 0.3, v - 0.005),
                ]
                t.face([(p, q, 0.0132) for p, q in quad], steel.shaded(1.35), (0, 0, 1))
    t.box((-4.72, -4.56), (-0.5, 0.5), (0.9, 1.14), GEAR, 0.01)
    t.box((-5.2, -4.7), (-0.055, 0.055), (0.86, 0.94), GEAR, 0.008)
    with t.fine():
        for y in (-0.3, 0.3):
            t.box((-4.76, -4.66), (y - 0.04, y + 0.04), (FLOOR, FLOOR + 0.03), GEAR, 0.004)
        for y in (-0.35, 0.35):
            line = curved(
                [
                    (-4.6, y, 0.98),
                    (-4.76, y, 0.9),
                    (-4.94, y, 0.7),
                    (-5.1, y, 0.62),
                    (-5.29, y, 0.65),
                ],
                4,
            )
            hose(t, line, 0.03, HOSE, 0.04, STEEL)


# The tender

TANK = ((-2.88, 2.92), 1.335)
"""How far her tank reaches along and to each side, the tender's own middle being 0."""
LEG = (-1.2, 0.74)
"""Where the hollow for the coal ends, and how far out of the middle each leg of the tank begins."""
SOLE, TOP, LIP = 1.3, 2.46, 2.84
"""The tender's floor, the top of her tank, and the lip of the collar round that."""
BED = (-3.02, 3.02)
"""From where to where her frame reaches between its end beams."""
TRUCKS, AXLES, TENDER_R = (1.74, -1.76), 0.84, 0.419
TAIL = -3.2
SKIN = Paint((42, 43, 48), "gloss")
RUSTY = Paint((60, 58, 59), "matte")
TIMBER = Paint((50, 47, 46), "matte")


def _plan() -> list[tuple[float, float]]:
    """The line of the tank's outside seen from above, from the right leg's front round the back to the left one's."""
    (back, front), half = TANK
    left = [(front, half), *((x, half) for x in (2.88, 2.82, 2.74, 2.64, 2.5, 0.8, -1.0))]
    left += arc(back + 0.3, half - 0.3, 0.3, 90.0, 180.0, 9)
    return left + [(x, -y) for x, y in reversed(left)]


def _lip(x: float) -> float:
    """How high the collar's edge is: level, then falling in a curve to nothing at the tank's front."""
    share = min(1.0, max(0.0, (x - 2.48) / (TANK[0][1] - 2.48)))
    return TOP + 0.012 + (LIP - TOP - 0.012) * math.sqrt(max(0.0, 1 - share**2.2))


def _flare(z: float) -> float:
    """How far the tank's collar leans out at a height."""
    return 0.125 * max(0.0, (z - TOP) / (LIP - TOP)) ** 1.35


def tank(t: Train) -> None:
    """The riveted tank, a leg to each side of the coal, its collar leaning out over it all round and falling in a curve at
    the front, the hatches she takes water through and the board that keeps the coal off them."""
    (back, front), half = TANK
    plan = _plan()
    with t.tinted(patches(0.6, 0.06, 2.0)):
        t.coping(plan, lambda x, y: [(0.0, SOLE), (0.0, 1.88), (0.0, TOP)], SKIN, thick=0.02)

    def collar(x: float, y: float, add: float = 0.0) -> Outline:
        top = _lip(x)
        return [
            (_flare(z) + add, z) for z in (TOP, *(TOP + (top - TOP) * s for s in (0.33, 0.67, 1.0)))
        ]

    rim = t.coping(plan, collar, SKIN, SOOTY, 0.01)
    lip = [r[-1] + Vector((0, 0, 0.002)) for r in rim]
    with t.fine():
        t.pipe(lip, 0.012, PIPE, 6, 0.0)
        for low, tall in ((TOP - 0.028, 0.044), (SOLE + 0.002, 0.052)):
            strip = [
                (0.0, low),
                (0.006, low + 0.005),
                (0.006, low + tall - 0.005),
                (0.0, low + tall),
            ]
            t.coping(plan, lambda x, y, s=strip: s, SKIN, thick=0.006)
        for z in (TOP - 0.006, SOLE + 0.028):
            line = strung([(x, y, z) for x, y in plan], 0.078)
            for p, q in pairwise(line):
                way = Vector((q.y - p.y, p.x - q.x, 0))
                if way.length > 1e-6:
                    out = way.normalized()
                    heads(t, [p + out * 0.006], out, SKIN.shaded(1.5), 0.0085)
    with t.fine(), t.both_sides():
        for x, a in ((-2.62, 0.013), (-2.56, -0.013), (2.8, 0.0)):
            rows = [(x, half, z.x) for z in spaced((SOLE + 0.09, 0), (TOP - 0.06, 0), 0.075)]
            heads(t, rows, (0, 1, 0), SKIN.shaded(1.5), 0.0085)
            t.box(
                (x + a - 0.002, x + a + 0.002),
                (half, half + 0.001),
                (SOLE + 0.06, TOP - 0.03),
                SKIN.shaded(0.5),
            )
        for x in (-1.3, 0.05, 1.4):
            rows = [(x, half, z.x) for z in spaced((SOLE + 0.09, 0), (TOP - 0.06, 0), 0.075)]
            heads(t, rows, (0, 1, 0), SKIN.shaded(1.25), 0.0075)
        rows = [
            (back + 0.0, y, z.x)
            for y in (half - 0.34, half - 0.4)
            for z in spaced((SOLE + 0.09, 0), (TOP - 0.06, 0), 0.08)
        ]
        heads(t, rows, (-1, 0, 0), SKIN.shaded(1.5), 0.0085)
        for h in (-0.02, 0.02):
            row = [(back, y.x, 1.83 + h) for y in spaced((0.05, 0), (0.9, 0), 0.08)]
            heads(t, row, (-1, 0, 0), SKIN.shaded(1.5), 0.0085)
        t.box((back - 0.001, back), (0.0, 0.93), (1.827, 1.833), SKIN.shaded(0.5))

    hollow = LEG[0]
    with t.both_sides():
        t.sheet("side", rect(hollow, front, SOLE, TOP), (LEG[1], LEG[1] + 0.015), SOOTY)
        t.sheet(
            "front",
            rounded([(LEG[1], SOLE), (half, SOLE), (half, TOP + 0.01), (LEG[1], TOP + 0.01)], 0.01),
            (front - 0.02, front),
            SKIN,
        )
        with t.fine():
            spots = [
                (front, y, z.x)
                for z in spaced((SOLE + 0.06, 0), (TOP - 0.05, 0), 0.08)
                for y in (LEG[1] + 0.03, half - 0.03)
            ]
            heads(t, spots, (1, 0, 0), SKIN.shaded(1.5), 0.0085)
            nut(t, (front, 1.05, 1.42), (1, 0, 0), FORGED, 0.03)
    t.sheet("front", rect(-LEG[1], LEG[1], SOLE, TOP), (hollow, hollow + 0.015), SOOTY)

    def wide(x: float) -> float:
        return half - 0.3 + math.sqrt(max(0.0, 0.3**2 - max(0.0, back + 0.3 - x) ** 2)) - 0.008

    stops = [back + 0.012, back + 0.05, back + 0.14, back + 0.3, -1.9, hollow]
    with t.tinted(patches(0.35, 0.16, 3.0)):
        for a, b in pairwise(stops):
            for c, d in pairwise((-1.0, -0.4, 0.4, 1.0)):
                quad = [(a, c * wide(a)), (b, c * wide(b)), (b, d * wide(b)), (a, d * wide(a))]
                t.face([(p, q, TOP - 0.004) for p, q in quad], RUSTY, (0, 0, 1))
        for s in (-1, 1):
            for a, b in pairwise([hollow + (front - hollow) * i / 6 for i in range(7)]):
                y0, y1 = sorted((s * LEG[1], s * (half - 0.008)))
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

    board = Paint((58, 56, 57), "matte")
    slope = [
        (-half + 0.02, TOP),
        (half - 0.02, TOP),
        (half + 0.03, 2.72),
        (half - 0.06, 2.9),
        (-half + 0.06, 2.9),
        (-half - 0.03, 2.72),
    ]
    t.sheet("front", slope, (hollow - 0.012, hollow), board)
    t.box(
        (hollow - 0.05, hollow),
        (-half + 0.07, half - 0.07),
        (2.88, 2.915),
        board.shaded(1.1),
        0.006,
    )
    with t.both_sides():
        stay = [
            (hollow - 0.019, 0.62, 2.86),
            (hollow - 0.022, 0.62, 2.78),
            (hollow - 0.34, 0.62, TOP + 0.008),
            (hollow - 0.42, 0.62, TOP + 0.006),
        ]
        t.bar(stay, 0.06, 0.013, board.shaded(1.15), (-1, 0, 0.4))
        with t.fine():
            nut(t, (hollow - 0.026, 0.62, 2.84), (-1, 0, 0), FORGED, 0.018)
            nut(t, (hollow - 0.39, 0.62, TOP + 0.012), (0, 0, 1), FORGED, 0.018)

    lid = Paint((50, 50, 55))
    for x, y, r in ((-2.18, 0.0, 0.37),):
        t.turned(
            (x, y, 0),
            (x, y, 1),
            [(TOP, r - 0.03), (2.61, r - 0.03)],
            lid.shaded(0.9),
            36,
            caps=False,
        )
        cover = [
            (2.6, r - 0.03),
            (2.6, r),
            (2.635, r),
            (2.645, r - 0.012),
            (2.66, r - 0.1),
            (2.668, 0.0),
        ]
        t.turned((x, y, 0), (x, y, 1), cover, lid, 36, caps=False)
        with t.fine():
            ring = [(TOP - 0.004, r + 0.02), (TOP + 0.012, r + 0.02), (TOP + 0.012, r - 0.03)]
            t.turned((x, y, 0), (x, y, 1), ring, lid.shaded(0.85), 36, caps=False)
            for p in around((x, y, TOP + 0.012), (0, 0, 1), r - 0.004, 16):
                nut(t, p, (0, 0, 1), lid.shaded(1.4), 0.0105)
            grip = [
                (x - 0.12, y, 2.66),
                (x - 0.115, y, 2.725),
                (x + 0.115, y, 2.725),
                (x + 0.12, y, 2.66),
            ]
            t.pipe(grip, 0.013, FORGED, 8, 0.03)
            t.box((x + r - 0.08, x + r + 0.06), (y - 0.05, y + 0.05), (2.635, 2.655), FORGED, 0.004)
            t.tube(
                (x + r + 0.05, y - 0.08, 2.63), (x + r + 0.05, y + 0.08, 2.63), 0.017, FORGED, 10
            )
    with t.fine():
        t.pipe(
            [(-1.55, 0.86, TOP), (-1.55, 0.86, 2.98), (-1.55, 0.94, 3.08), (-1.55, 1.05, 3.08)],
            0.032,
            PIPE,
            12,
            0.07,
        )
        t.turned(
            (-1.55, 0.86, TOP),
            (-1.55, 0.86, 9),
            [(0.0, 0.07), (0.014, 0.07), (0.02, 0.045)],
            GEAR,
            14,
        )


def livery(t: Train) -> None:
    """The white frame on each side of the tank with the railroad's name in tall slab letters, and her number behind."""
    (back, _), half = TANK
    ring = panel((-2.51, 2.6), (1.42, 2.37), 0.035, 3)
    for name, s in (("left", 1), ("right", -1)):
        lined(t, name, s * half, ring, [(0.0, 0.03, WHITE), (0.03, 0.074, SKIN)], SKIN, share=0.95)
        with t.faint(SKIN, 0.15):
            for word, x, length in (("SIERRA", -1.17, 1.484), ("RAILROAD", 0.916, 2.055)):
                x = x if s < 0 else {"SIERRA": 1.26, "RAILROAD": -0.826}[word]
                t.lettering(
                    word,
                    name,
                    s * (half + 0.001),
                    (x, 1.893),
                    0.29,
                    WHITE,
                    "slab",
                    length,
                    bold=0.012,
                    curves=3,
                )
    with t.faint(SKIN, 0.15):
        t.lettering("3", "back", back - 0.001, (0.3, 2.13), 0.4, WHITE, "clarendon", bold=0.006)


def ends(t: Train) -> None:
    """What stands on the tank's ends: the ladder hooked over the collar behind, the lamp for running backwards, the grab
    irons at the corners and the wheel of the hand brake in front."""
    (back, front), half = TANK
    for y in (-0.8, -0.52):
        rail = [
            (back - 0.055, y, 1.34),
            (back - 0.055, y, 2.46),
            (back - 0.09, y, 2.62),
            (back - 0.175, y, 2.84),
        ]
        rail += [
            (back - 0.17, y, 2.94),
            (back - 0.11, y, 2.975),
            (back - 0.05, y, 2.94),
            (back - 0.04, y, 2.8),
        ]
        t.bar(rail, 0.05, 0.016, GEAR.shaded(1.25), (0, 1, 0))
        with t.fine():
            for z in (1.42, 2.36):
                t.box((back - 0.05, back), (y - 0.02, y + 0.02), (z - 0.02, z + 0.02), GEAR)
                nut(t, (back - 0.066, y, z), (-1, 0, 0), FORGED, 0.013)
    for k in range(6):
        z = 1.47 + 0.235 * k
        x = back - 0.055 if z < 2.5 else back - 0.095
        t.tube((x, -0.8, z), (x, -0.52, z), 0.0125, GEAR.shaded(1.25), 8)
    lamp = Paint((46, 46, 50))
    x, y, z = back - 0.18, 0.0, 2.95
    t.box((back - 0.25, back - 0.02), (y - 0.1, y + 0.1), (2.81, 2.825), GEAR, 0.003)
    t.bar(
        [(back - 0.15, y, 2.82), (back - 0.13, y, 2.66), (back - 0.03, y, 2.52)],
        0.014,
        0.06,
        GEAR,
        (0, 1, 0),
    )
    drum = [
        (-0.1, 0.0),
        (-0.1, 0.07),
        (-0.06, 0.1),
        (0.05, 0.128),
        (0.1, 0.132),
        (0.118, 0.13),
        (0.118, 0.118),
        (0.1, 0.114),
    ]
    t.turned((x, y, z), (x - 9, y, z), drum, lamp, 28, caps=False)
    t.turned(
        (x - 0.09, y, z),
        (x - 9, y, z),
        [(0.008, 0.115), (0.0, 0.0)],
        Paint((180, 182, 184), "polish"),
        24,
        caps=False,
    )
    t.turned(
        (x - 0.1, y, z),
        (x - 9, y, z),
        [(0.0, 0.116), (0.01, 0.06), (0.012, 0.0)],
        Paint((214, 218, 212), "window"),
        24,
        caps=False,
    )
    with t.fine():
        t.turned(
            (x + 0.01, y, z + 0.1),
            (x + 0.01, y, 9),
            [(0.0, 0.04), (0.035, 0.04), (0.04, 0.055), (0.05, 0.05), (0.06, 0.0)],
            lamp,
            14,
        )
        t.pipe(
            [
                (x + 0.05, y + 0.03, z - 0.06),
                (x + 0.1, y + 0.1, 2.8),
                (back + 0.12, y + 0.25, 2.75),
                (back + 0.2, y + 0.3, TOP),
            ],
            0.007,
            HOSE,
            6,
            0.04,
        )
    with t.both_sides():
        for line in (
            [
                (back + 0.12, half - 0.03, 1.45),
                (back + 0.07, half + 0.02, 1.45),
                (back + 0.07, half + 0.02, 2.3),
                (back + 0.12, half - 0.03, 2.3),
            ],
            [
                (2.86, half - 0.004, 1.4),
                (2.86, half + 0.055, 1.4),
                (2.86, half + 0.055, 2.36),
                (2.86, half - 0.004, 2.36),
            ],
        ):
            t.pipe(line, 0.0135, PIPE, 8, 0.03)
            with t.fine():
                for p in (line[0], line[-1]):
                    way = (Vector(line[1]) - Vector(line[0])).normalized()
                    t.turned(
                        Vector(p) + way * (0.02 if p[0] < 0 else 0.0),
                        Vector(p) + way * 9,
                        [(0.0, 0.03), (0.012, 0.028)],
                        FORGED,
                        10,
                    )
    x, y = 3.02, 1.02
    t.tube((x, y, 0.72), (x, y, 2.55), 0.018, FORGED, 10)
    t.pipe(around((x, y, 2.55), (0, 0, 1), 0.165, 22), 0.0145, FORGED, 7, 0.0, closed=True)
    with t.fine():
        for a in range(0, 360, 72):
            to = Vector((math.cos(math.radians(a + 20)), math.sin(math.radians(a + 20)), 0))
            t.bar(
                [Vector((x, y, 2.535)) + to * 0.02, Vector((x, y, 2.55)) + to * 0.16],
                0.024,
                0.012,
                FORGED,
            )
        t.turned(
            (x, y, 2.51),
            (x, y, 9),
            [(0.0, 0.03), (0.05, 0.034), (0.055, 0.018), (0.075, 0.018), (0.08, 0.0)],
            FORGED,
            12,
        )
        for z in (1.5, 2.3):
            t.box(
                (front - 0.01, x + 0.03), (y - 0.03, y + 0.03), (z - 0.015, z + 0.015), GEAR, 0.004
            )
        t.turned(
            (x, y, SOLE),
            (x, y, 9),
            [(0.0, 0.07), (0.03, 0.07), (0.036, 0.045), (0.06, 0.045)],
            FORGED,
            14,
        )
        t.bar(
            [(x + 0.05, y - 0.02, SOLE + 0.06), (x + 0.02, y - 0.17, SOLE + 0.06)],
            0.03,
            0.012,
            FORGED,
        )
        for s in (-1, 1):
            at = (front + 0.02, s * 0.6, 1.62)
            t.tube((front - 0.005, at[1], 1.62), (front + 0.05, at[1], 1.62), 0.02, OILY, 8)
            t.handwheel((front + 0.06, at[1], 1.62), (1, 0, 0), 0.05, FORGED, 4)


def tender_frame(t: Train) -> None:
    """The tender's channel frame under a plank floor edged white, the timber beams at both ends, the air tank slung on her
    right, the stirrup steps at the corners and what couples her."""
    out = 1.39
    back, front = BED
    with t.both_sides():
        shape = [(out - 0.13, 1.23), (out - 0.03, 1.23), (out - 0.03, 1.2), (out - 0.105, 1.185)]
        shape += [(out - 0.105, 0.985), (out - 0.03, 0.965), (out - 0.03, 0.93), (out - 0.13, 0.93)]
        t.sheet("front", shape, (back, front), GEAR.shaded(1.15))
        t.box((back, front), (out - 0.034, out - 0.028), (0.932, 0.962), PIPE.shaded(0.8))
        t.box((back - 0.14, front + 0.18), (out - 0.3, out - 0.004), (1.23, SOLE), BOARD, 0.004)
        middle = 1.265
        with only_afar(t, BLACK, 0.95):
            t.box(
                (back - 0.14, front + 0.18),
                (out - 0.006, out - 0.002),
                (middle - 0.033, middle + 0.033),
                WHITE,
            )
        with t.fine():
            t.box(
                (back - 0.14, front + 0.18),
                (out - 0.012, out),
                (1.236, SOLE + 0.0015),
                WHITE,
                0.002,
            )
            spots = [
                (x.x, out - 0.03, 0.948) for x in spaced((back + 0.14, 0), (front - 0.14, 0), 0.36)
            ]
            t.bolts(spots, (0, 1, 0), FORGED, 0.015)
            spots = [
                (x.x, out - 0.105, 1.08) for x in spaced((back + 0.3, 0), (front - 0.3, 0), 0.6)
            ]
            t.bolts(spots, (0, 1, 0), FORGED, 0.017)
        t.box((back, front), (0.27, 0.37), (0.88, 1.2), GEAR)
    for x in (*TRUCKS, 0.5, -0.5):
        t.box((x - 0.07, x + 0.07), (-1.26, 1.26), (0.95, 1.2), GEAR)
    t.box((back - 0.14, front + 0.18), (-1.1, 1.1), (1.23, SOLE - 0.004), BOARD)

    for a, b in ((front - 0.02, front + 0.18), (TAIL, back + 0.02)):
        way = 1 if a > 0 else -1
        face = b if way > 0 else a
        t.box((a, b), (-1.34, 1.34), (0.93, 1.226), TIMBER, 0.014)
        with t.fine():
            grain = random.Random(4)
            for k in range(7):
                z = 0.955 + 0.038 * k
                y0 = -1.3 + grain.uniform(0, 0.5)
                y1 = 1.3 - grain.uniform(0, 0.5)
                t.box(
                    tuple(sorted((face, face + way * 0.0009))),
                    (y0, y1),
                    (z, z + 0.004),
                    TIMBER.shaded(0.6),
                )
            for y in (-1.1, -0.62, 0.62, 1.1):
                shape = [(0.0, 0.05), (0.01, 0.05), (0.016, 0.04)]
                t.turned((face, y, 1.08), (face + way, y, 1.08), shape, GEAR, 14)
                nut(t, (face + way * 0.012, y, 1.08), (way, 0, 0), FORGED, 0.028)
        with t.both_sides():
            t.box((a - 0.004, b + 0.004), (1.3, 1.346), (0.925, 1.232), GEAR, 0.008)

    x0, x1, y, z, r = -0.76, 0.6, -1.285, 1.085, 0.14
    drum = [
        (0.0, 0.0),
        (0.006, 0.07),
        (0.03, 0.115),
        (0.06, r),
        (x1 - x0 - 0.06, r),
        (x1 - x0 - 0.03, 0.115),
    ]
    t.turned(
        (x0, y, z),
        (9, y, z),
        [*drum, (x1 - x0 - 0.006, 0.07), (x1 - x0, 0.0)],
        FLAT,
        28,
        caps=False,
    )
    for x in (-0.41, 0.25):
        band = [(-0.02, r + 0.001), (-0.018, r + 0.006), (0.018, r + 0.006), (0.02, r + 0.001)]
        with t.fine():
            t.turned((x, y, z), (9, y, z), band, GEAR.shaded(1.3), 28, caps=False)
        t.box((x - 0.02, x + 0.02), (-1.33, -1.24), (1.2, 1.235), GEAR)
    with t.fine():
        t.tube((x1, y, z), (x1 + 0.06, y, z), 0.022, OILY, 10)
        cock(t, (x1 + 0.045, y, z - 0.01), (0, -1, 0), 1.1, OILY)
        t.pipe(
            [(x1 + 0.05, y, z), (x1 + 0.16, y, z), (x1 + 0.2, -1.1, 0.98), (x1 + 0.24, -0.5, 0.92)],
            0.014,
            PIPE,
            8,
            0.05,
        )

    with t.both_sides():
        for x in (-3.1, 3.06):
            iron = Paint((78, 78, 82), "iron")
            line = [
                (x - 0.13, 1.33, 1.12),
                (x - 0.13, 1.36, 0.9),
                (x - 0.13, 1.3, 0.4),
                (x + 0.13, 1.3, 0.4),
                (x + 0.13, 1.36, 0.9),
                (x + 0.13, 1.33, 1.12),
            ]
            t.bar(line, 0.045, 0.014, GEAR.shaded(1.2), (0, 1, 0))
            t.box((x - 0.17, x + 0.17), (1.14, 1.37), (0.405, 0.43), iron, 0.006)
            with t.fine():
                for a, b in product(range(5), range(3)):
                    p = (x - 0.12 + 0.06 * a, 1.19 + 0.06 * b, 0.43)
                    t.turned(p, (p[0], p[1], 9), [(0.0, 0.011), (0.004, 0.0)], STEEL, 4, caps=False)
                t.box((x - 0.17, x + 0.17), (1.135, 1.147), (0.405, 0.48), GEAR)

    _coupler(t, TAIL, 0.86, -1)
    rod, x = 1.36, TAIL + 0.06
    with t.fine():
        for s in (-1, 1):
            bent = [
                (x, 0.0, rod),
                (x, s * 0.98, rod),
                (x - 0.03, s * 1.05, rod - 0.02),
                (x - 0.14, s * 1.06, 1.2),
                (x - 0.15, s * 1.0, 1.02),
            ]
            t.pipe(bent, 0.0125, PIPE, 8, 0.04)
            t.box(
                (x - 0.02, x + 0.02),
                (s * 0.86 - 0.03, s * 0.86 + 0.03),
                (SOLE, rod + 0.03),
                GEAR,
                0.004,
            )
        t.bar([(x, 0.0, rod), (x - 0.13, 0.0, rod - 0.02)], 0.02, 0.012, GEAR)
        t.links(
            [(x - 0.125, 0.0, rod - 0.03), (x - 0.22, -0.01, 1.2), (TAIL - 0.19, -0.03, 1.02)],
            FORGED,
            0.046,
            0.0052,
        )
    y = -0.42
    line = curved(
        [
            (TAIL - 0.02, y, 0.89),
            (TAIL - 0.14, y, 0.9),
            (TAIL - 0.24, y - 0.01, 0.78),
            (TAIL - 0.3, y - 0.02, 0.55),
            (TAIL - 0.33, y - 0.03, 0.36),
        ],
        5,
    )
    hose(t, line, 0.029, HOSE, 0.034, STEEL)
    with t.fine():
        end, way = Vector(line[-1]), (Vector(line[-1]) - Vector(line[-2])).normalized()
        t.turned(
            end - way * 0.03,
            end + way,
            [(0.0, 0.03), (0.07, 0.032), (0.075, 0.046), (0.11, 0.046), (0.115, 0.02)],
            FORGED,
            12,
        )
        with t.moved(TAIL - 0.04, y, 0.895, 180.0):
            _handle(t, (0.0, 0.0, 0.0))

    t.box((front + 0.17, front + 0.21), (-0.2, 0.2), (0.78, 1.02), GEAR, 0.008)
    t.box((front + 0.15, front + 0.286), (-0.055, 0.055), (0.86, 0.94), GEAR, 0.008)
    with t.fine():
        for s in (-1, 1):
            t.turned(
                (front + 0.16, s * 0.35, 0.72),
                (front + 0.28, s * 0.35, 0.66),
                [(0.0, 0.036), (0.05, 0.036), (0.055, 0.046), (0.1, 0.046)],
                OILY,
                14,
            )


def bogies(t: Train) -> None:
    """Her two trucks: arch bars bowed up over the bolster and down under it, plate wheels, oil boxes with sloping lids, a
    nest of coils at each side, and the brakes hung between the wheels."""
    disc, pale = Paint((46, 45, 47), "iron"), Paint((62, 62, 66), "iron")

    def dress() -> None:
        with t.fine():
            for r in (0.17, 0.28):
                bead = [(0.0, r + 0.012), (0.008, r), (0.0, r - 0.012)]
                t.turned((0, 0.09, 0), (0, 9, 0), bead, disc.shaded(1.25), 28, caps=False)

    for c in TRUCKS:
        for x in (c - AXLES, c + AXLES):
            t.wheels(x, TENDER_R, disc, 0, TREAD, TYRE, boss=0.1, sides=40, dress=dress)
        with t.moved(c):
            t.box((-0.17, 0.17), (-1.06, 1.06), (0.56, 0.72), GEAR, 0.008)
            t.box((-0.19, 0.19), (-1.0, 1.0), (0.27, 0.33), GEAR, 0.008)
            t.turned(
                (0, 0, 0.7),
                (0, 0, 9),
                [(0.0, 0.2), (0.07, 0.2), (0.09, 0.15), (0.26, 0.15)],
                GEAR,
                20,
            )
            for y in (-0.7, 0.7):
                t.box((-0.12, 0.12), (y - 0.07, y + 0.07), (0.71, 0.95), GEAR, 0.006)
            with t.both_sides():
                _truck_side(t, pale)
            for s in (-1, 1):
                at = s * (AXLES - TENDER_R - 0.075)
                t.box((at - 0.035, at + 0.035), (-0.86, 0.86), (0.3, 0.38), GEAR.shaded(1.2), 0.008)
                with t.both_sides():
                    low, high = (158.0, 200.0) if s > 0 else (22.0, -20.0)
                    shoe = [
                        *arc(s * AXLES, TENDER_R, TENDER_R + 0.006, low, high, 5),
                        *arc(s * AXLES, TENDER_R, TENDER_R + 0.05, high, low, 5),
                    ]
                    t.sheet("side", shoe, (0.7, 0.79), GEAR)
                    t.bar([(at, 0.66, 0.36), (at * 0.9, 0.66, 0.66)], 0.02, 0.03, FORGED, (1, 0, 0))


def _truck_side(t: Train, iron: Paint) -> None:
    """One side of a truck about its middle."""
    y0, y1 = 0.985, 1.065
    middle = (y0 + y1) / 2
    top = curved([(-1.04, 0.648), (-0.68, 0.652), (-0.46, 0.7), (-0.2, 0.772), (0.0, 0.784)], 3)
    top = [(p.x, p.y) for p in top]
    top += [(-u, v) for u, v in top[-2::-1]]
    low = [(-1.04, 0.62), (-0.7, 0.62), (-0.3, 0.455), (0.3, 0.455), (0.7, 0.62), (1.04, 0.62)]
    t.bar([(u, middle, v) for u, v in top], y1 - y0, 0.03, iron)
    t.bar(
        [(u, middle, v) for u, v in rounded(low, [0, 0.08, 0.06, 0.06, 0.08, 0], 2)][:],
        y1 - y0,
        0.026,
        iron,
    )
    t.box((-1.0, 1.0), (y0, y1), (0.235, 0.257), iron, 0.004)
    for s in (-1, 1):
        t.box(
            (s * 0.235 - 0.035, s * 0.235 + 0.035),
            (y0 + 0.005, y1 - 0.005),
            (0.26, 0.76),
            GEAR,
            0.006,
        )
        t.turned(
            (s * 0.09, middle, 0.47),
            (s * 0.09, middle, 9),
            [(0.0, 0.056), (0.125, 0.056)],
            SOOT,
            12,
        )
        with t.fine():
            t.coil(
                (s * 0.09, middle, 0.475),
                (s * 0.09, middle, 0.585),
                0.062,
                3,
                0.013,
                iron.shaded(1.1),
            )
            nut(t, (s * 0.235, middle, 0.775), (0, 0, 1), FORGED, 0.02)
            nut(t, (s * 0.235, middle, 0.235), (0, 0, -1), FORGED, 0.02)
        x = s * AXLES
        box = [(0.9, 0.27), (1.09, 0.27), (1.14, 0.3), (1.14, 0.44), (1.075, 0.585), (0.9, 0.61)]
        t.sheet("front", box, (x - 0.12, x + 0.12), iron, bevel=0.01)
        with t.fine():
            face = Vector((0, 0.145, 0.065)).normalized()
            with t.leaning((x, 1.1075, 0.5125), tuple(face)):
                t.box((-0.1, 0.1), (-0.075, 0.075), (0.0, 0.012), iron.shaded(1.15), 0.004)
            t.tube((x - 0.07, 1.082, 0.588), (x + 0.07, 1.082, 0.588), 0.013, FORGED, 8)
            for a in (-0.15, 0.15):
                nut(t, (x + a, middle, 0.668), (0, 0, 1), FORGED, 0.018)
                t.tube((x + a, middle, 0.23), (x + a, middle, 0.66), 0.013, FORGED, 7)
                nut(t, (x + a, middle, 0.236), (0, 0, -1), FORGED, 0.018)
    t.box((-0.19, 0.19), (0.88, 1.1), (0.585, 0.72), iron, 0.012)
    with t.fine():
        t.bolts([(u, 1.1, 0.655) for u in (-0.13, 0.13)], (0, 1, 0), FORGED, 0.018)


def coal(t: Train) -> None:
    """Soft coal heaped high over the hollow and run down towards the shovel, with the fireman's tools on it."""

    def top(x: float, y: float) -> float:
        across = max(0.0, 1.0 - (abs(y) / 1.26) ** 3.4)
        behind = min(1.0, max(0.0, (x - LEG[0] + 0.05) / 0.5))
        ahead = 1.0 if x < 1.55 else max(0.0, 1.0 - ((x - 1.55) / 1.5) ** 1.5)
        heap = 0.66 * across * behind * (0.2 + 0.8 * ahead)
        return TOP - 0.06 + heap + 0.045 * math.sin(2.1 * x + 1.9 * y) * across

    t.coal((LEG[0] + 0.02, 2.78), (-1.24, 1.24), top, 11, (0.14, 0.27), COAL, 0.68, 0.6)
    rng = random.Random(8)
    for u, v in ((-1.42, -0.5), (-1.5, 0.2), (-1.38, 0.72), (-1.62, -0.85)):
        t.lump((u, v, TOP + 0.03), rng.uniform(0.035, 0.06), COAL.varied(rng, 0.3), rng)
    with t.fine():
        poker = [(-0.9, 0.95, 2.98), (0.8, 1.0, 2.92), (2.4, 1.05, 2.8)]
        t.pipe(poker, 0.014, FORGED, 8, 0.0)
        ring = around((2.455, 1.052, 2.797), (0, 0.2, 1), 0.05, 12)
        t.pipe(ring, 0.012, FORGED, 6, 0.0, closed=True)
        with t.moved(1.3, -0.45, top(1.3, -0.45) + 0.05, 162.0), t.moved(0, 0, 0, 10.0, "Y"):
            blade = [
                (0.0, -0.13),
                (0.26, -0.14),
                (0.34, -0.09),
                (0.34, 0.09),
                (0.26, 0.14),
                (0.0, 0.13),
            ]
            t.sheet("top", blade, (0.03, 0.038), Paint((122, 122, 126), "iron"))
            ash = Paint((150, 118, 80), "matte")
            t.pipe(
                curved([(0.02, 0, 0.045), (-0.3, 0, 0.1), (-0.75, 0, 0.1)], 4), 0.0165, ash, 8, 0.0
            )
            t.tube((-0.75, -0.06, 0.1), (-0.75, 0.06, 0.1), 0.0165, ash, 8)


def engine() -> Train:
    t = Train()
    frames(t)
    truck(t)
    pins = drivers(t)
    rods(t, pins)
    valve_gear(t)
    cylinders(t)
    boiler(t)
    smokebox(t)
    flags(t)
    stack(t)
    headlight(t)
    domes(t)
    bell(t)
    fittings(t)
    boards(t)
    brakes(t)
    front_end(t)
    cab(t)
    footplate(t)
    t.grime(0.25, 1.0, soot=0.12, chimney=2.923)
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
    t.grime(0.28, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_sierra3", engine), ("tnd_sierra3", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
