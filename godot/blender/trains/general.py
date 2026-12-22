"""The Western & Atlantic's "General" of 1855 with her tender, after the engine kept at Kennesaw, and the same engine in
the red, brass and Russia iron of the Central Pacific's "Jupiter".

Shapes, sizes and colours are the old game's drawing's (`General`, `GeneralTender` and `GeneralPaint` in `trains.py`),
measured off seven photos. What that drawing left out, or had another way round, such as the coupling rods outside the
connecting rods, is from the same photos looked at closer. x is forward from each vehicle's middle, y to its left and z
up from the rails.
"""

import math
import random
import sys
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from itertools import pairwise, product
from pathlib import Path
from typing import NamedTuple

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_kit import (
    BILLET,
    COPPER,
    GLASS,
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
    half_round,
    patches,
    rect,
    rounded,
    spaced,
    strung,
)

BLACKED = Paint((43, 43, 48), "gloss")
DULL = Paint((50, 49, 52))
SOOTY = Paint((47, 46, 48), "matte")
GEAR = Paint((33, 32, 35), "iron")
FORGED = Paint((56, 56, 61), "iron")
RED = Paint((200, 42, 30), "gloss")
PALE = Paint((178, 179, 170))
MOTION = Paint((184, 184, 174))
GOLD = Paint((250, 204, 84))
BRASS = Paint((250, 194, 92), "metal")
"""Brighter than the kit's: standing upright it mirrors the ground."""
RAIL_COPPER = Paint((232, 152, 100), "metal")
PLATE = Paint((148, 38, 30))
RUSSIA = Paint((140, 150, 164), "polish")
GREEN = Paint((38, 74, 54))
CREAM = Paint((240, 236, 214))
WHITED = Paint((232, 232, 224))
TREAD = Paint((134, 128, 120), "iron")
FLOORING = Paint((124, 88, 54), "matte")
CORD = Paint((172, 162, 142), "matte")
WINDOW = Paint((104, 118, 128), "window")
CUSHION = Paint((116, 118, 122), "matte")
SOOT = Paint((20, 19, 19), "matte")


class Livery(NamedTuple):
    """What the two engines are painted in, where they differ."""

    boiler: Paint
    hoop: Paint
    boards: Paint
    """The running boards, the fenders over the drivers and the caps on the ends of the beam."""
    heads: Paint
    lamp: Paint
    rim: Paint
    shelf: Paint
    pane: Paint
    number: Paint
    line: Paint
    drum: Paint
    """The domes between their brasses."""
    sand_foot: Paint
    steam_foot: Paint
    lips: bool
    """Whether the sand dome has brass at its foot and cornice."""
    roof: Paint
    truck: Paint
    tyre: Paint
    hub: Paint
    rail: Paint
    tank: Paint
    inside: Paint
    bogie: Paint
    named: bool
    """Whether the cab carries her name on a gold plate, in place of a lined panel."""
    framed: bool
    """Whether the tender's letters stand in a gold frame."""


KENNESAW = Livery(
    boiler=BLACKED,
    hoop=Paint((66, 66, 72), "gloss"),
    boards=PALE,
    heads=PALE,
    lamp=BLACKED,
    rim=BLACKED,
    shelf=BLACKED,
    pane=Paint((84, 88, 92), "glass"),
    number=Paint((206, 208, 204)),
    line=Paint((86, 86, 92)),
    drum=BLACKED,
    sand_foot=BLACKED,
    steam_foot=BRASS,
    lips=False,
    roof=Paint((182, 36, 28)),
    truck=Paint((38, 37, 40), "gloss"),
    tyre=WHITED,
    hub=WHITED,
    rail=RAIL_COPPER,
    tank=BLACKED,
    inside=DULL,
    bogie=PALE,
    named=False,
    framed=False,
)
JUPITER = Livery(
    boiler=RUSSIA,
    hoop=BRASS,
    boards=BLACKED,
    heads=BRASS,
    lamp=RED,
    rim=BRASS,
    shelf=BRASS,
    pane=PLATE,
    number=GOLD,
    line=GOLD,
    drum=RED,
    sand_foot=RUSSIA,
    steam_foot=RUSSIA,
    lips=True,
    roof=Paint((44, 44, 49)),
    truck=RED,
    tyre=Paint((176, 178, 182), "iron"),
    hub=BRASS,
    rail=BRASS,
    tank=RED,
    inside=RED.shaded(0.5),
    bogie=GEAR,
    named=True,
    framed=True,
)

DRIVERS = (-1.617, -3.7)
DRIVER_R = 0.762
TRUCK = (0.897, 2.463)
TRUCK_R = 0.37
THROW = 0.28
CYLINDER = (0.95, 0.935, 0.225)
"""How far out a cylinder's middle is, how high and how big round."""
ROD = 1.957
BARREL = (1.705, 0.555)
"""How high the boiler's middle is and how big round, ahead of the slope up to the firebox."""
WAIST = (1.81, 0.7)
SLOPE = (-1.32, -1.98)
SMOKEBOX = (1.08, 1.97)
BACKHEAD = -4.02
BOARDS = 1.8
BOARD_OUT = 1.08
CAB = (-4.84, -3.13)


def _boiler(x: float) -> tuple[float, float]:
    """The boiler's middle and radius at x."""
    share = min(1.0, max(0.0, (SLOPE[0] - x) / (SLOPE[0] - SLOPE[1])))
    return tuple(a + (b - a) * share for a, b in zip(BARREL, WAIST, strict=True))


def _on_boiler(x: float, turn: float, out: float = 0.0) -> Vector:
    """A point on the boiler, `turn` degrees from its top down to the left."""
    z, r = _boiler(x)
    a = math.radians(turn)
    return Vector((x, (r + out) * math.sin(a), z + (r + out) * math.cos(a)))


@contextmanager
def _side(t: Train, s: int) -> Iterator[None]:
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


def _cup(t: Train, at: Point, paint: Paint = BRASS, big: float = 1.0) -> None:
    """A brass oil cup standing on its stem."""
    shape = [(0.0, 0.012), (0.012, 0.012), (0.014, 0.022), (0.05, 0.024), (0.055, 0.018)]
    shape += [(0.064, 0.018), (0.068, 0.008), (0.078, 0.009), (0.082, 0.0)]
    with t.fine():
        up = (at[0], at[1], at[2] + 1.0)
        t.turned(at, up, [(u * big, r * big) for u, r in shape], paint, 10, caps=False)


def _nut(t: Train, at: Point, way: Point, paint: Paint, r: float = 0.022) -> None:
    """A nut on its washer with the bolt's end standing out of it."""
    with t.fine():
        tip = Vector(at) + Vector(way)
        t.turned(at, tip, [(0.0, 1.35 * r), (0.2 * r, 1.35 * r)], paint, 12)
        t.turned(at, tip, [(0.2 * r, r), (1.15 * r, r)], paint, 6)
        t.turned(at, tip, [(1.15 * r, 0.5 * r), (1.55 * r, 0.45 * r)], paint, 6)


# The engine


def frames(t: Train) -> None:
    """The bar frames inside the wheels with their pedestals and driving boxes, the firebox and ashpan between them, and
    what ties the two sides together."""
    with t.both_sides():
        out = (0.5, 0.58)
        t.box((-4.02, 1.32), out, (1.02, 1.12), GEAR, 0.008)
        t.box((-4.72, -3.95), out, (0.9, 1.01), GEAR, 0.008)
        t.box((1.2, 2.56), (0.42, 0.5), (0.94, 1.04), GEAR, 0.008)
        t.bolts([(x, 0.58, 1.07) for x in (1.22, 1.28)], (0, 1, 0), FORGED, 0.02)
        for x in DRIVERS:
            for a, b in ((-0.25, -0.15), (0.15, 0.25)):
                t.box((x + a, x + b), out, (0.48, 1.0), GEAR, 0.006)
            t.box((x - 0.3, x + 0.3), (0.49, 0.59), (0.4, 0.48), GEAR, 0.006)
            t.box((x - 0.145, x + 0.145), (0.46, 0.63), (0.58, 0.95), FORGED, 0.008)
            t.bolts([(x + a, 0.54, 0.4) for a in (-0.2, 0.2)], (0, 0, -1), FORGED, 0.022)
        t.box((-3.45, -1.867), out, (0.54, 0.62), GEAR, 0.006)
        t.bar([(-1.36, 0.54, 0.46), (-0.4, 0.54, 0.62), (0.75, 0.54, 1.04)], 0.08, 0.07, GEAR)
        for x in DRIVERS:
            t.spring(x, 0.54, 1.31, 0.94, FORGED, 7, -0.1, 0.08, 0.014)
            with t.fine():
                for a in (-0.44, 0.44):
                    t.box((x + a - 0.014, x + a + 0.014), (0.52, 0.56), (1.1, 1.33), GEAR)
        t.box((-3.2, -2.1), (0.515, 0.565), (1.19, 1.27), FORGED, 0.01)
        t.box((-2.7, -2.62), (0.5, 0.58), (1.12, 1.3), GEAR, 0.006)

    front, back, half = -1.93, -3.42, 0.47
    t.box((back, front), (-half, half), (0.62, 1.3), GEAR.shaded(1.15))
    t.box((BACKHEAD, back), (-half, half), (0.98, 1.3), GEAR.shaded(1.15))
    pan = []
    for z, a, b, y in ((0.63, back, front, half), (0.52, back + 0.02, front - 0.02, half - 0.01)):
        pan.append([(a, -y, z), (b, -y, z), (b, y, z), (a, y, z)])
    pan.append([(-3.2, -0.38, 0.3), (-2.15, -0.38, 0.3), (-2.15, 0.38, 0.3), (-3.2, 0.38, 0.3)])
    t.loft(pan, SOOTY.shaded(0.8))
    with t.fine(), t.both_sides():
        t.rivets(
            spaced((back + 0.05, half, 0.66), (front - 0.05, half, 0.66), 0.075), (0, 1, 0), GEAR
        )
        stays = [
            (x, half, z)
            for x in spaced((back + 0.09, 0), (front - 0.09, 0), 0.12)
            for z in (0.78, 0.9)
        ]
        t.rivets([(x.x, y, z) for x, y, z in stays], (0, 1, 0), GEAR, 0.011)
    for x, deep in ((1.1, 0.1), (-0.62, 0.07)):
        t.box((x - deep / 2, x + deep / 2), (-0.5, 0.5), (0.98, 1.1), GEAR, 0.006)
    t.box((-4.84, -4.62), (-0.52, 0.52), (0.72, 1.06), GEAR, 0.01)
    t.box((-4.62, BACKHEAD), (-0.5, 0.5), (0.9, 1.0), GEAR)


def truck(t: Train, look: Livery) -> None:
    """The four wheels that lead her, with their bar frame inside them, the long springs and what she turns on."""

    def hub() -> None:
        disc = [
            (0.15, 0.086),
            (0.162, 0.086),
            (0.168, 0.078),
            (0.172, 0.04),
            (0.18, 0.036),
            (0.182, 0.0),
        ]
        t.turned((0, 0, 0), (0, 1, 0), disc, look.hub, 24, caps=False)

    for x in TRUCK:
        t.wheels(
            x, TRUCK_R, look.truck, 10, TREAD, look.tyre, (0.07, 0.046), 0.11, sides=44, dress=hub
        )
    middle = sum(TRUCK) / 2
    with t.both_sides():
        t.box((0.62, 2.74), (0.5, 0.58), (0.5, 0.58), GEAR, 0.008)
        for x in TRUCK:
            t.box((x - 0.1, x + 0.1), (0.48, 0.61), (0.27, 0.48), FORGED, 0.008)
            for a in (-0.15, 0.11):
                t.box((x + a, x + a + 0.04), (0.5, 0.58), (0.2, 0.5), GEAR)
            t.box((x - 0.17, x + 0.17), (0.51, 0.57), (0.17, 0.21), GEAR)
        t.spring(middle, 0.54, 0.62, 1.2, FORGED, 6, 0.1, 0.07, 0.013)
        t.bar(
            [(0.72, 0.6, 0.62), (0.95, 0.6, 0.66), (2.41, 0.6, 0.66), (2.64, 0.6, 0.62)],
            0.03,
            0.06,
            FORGED,
        )
        with t.fine():
            t.bolts(
                [(x, 0.58, 0.54) for x in (0.68, 1.2, 1.5, 1.86, 2.16, 2.68)],
                (0, 1, 0),
                FORGED,
                0.018,
            )
    for x in (0.64, 2.72):
        t.box((x - 0.035, x + 0.035), (-0.5, 0.5), (0.5, 0.57), GEAR, 0.006)
    t.box((middle - 0.26, middle + 0.26), (-0.5, 0.5), (0.44, 0.52), GEAR, 0.01)
    t.turned(
        (middle, 0, 0.52),
        (middle, 0, 1),
        [(0.0, 0.24), (0.05, 0.24), (0.06, 0.16), (0.34, 0.14)],
        FORGED,
        28,
    )
    t.loft(
        [
            [(1.2, -0.42, 1.08), (1.92, -0.42, 1.08), (1.92, 0.42, 1.08), (1.2, 0.42, 1.08)],
            [(1.24, -0.46, 0.98), (1.88, -0.46, 0.98), (1.88, 0.46, 0.98), (1.24, 0.46, 0.98)],
            [(1.38, -0.3, 0.82), (1.76, -0.3, 0.82), (1.76, 0.3, 0.82), (1.38, 0.3, 0.82)],
        ],
        GEAR,
    )


def _spoke_lines(t: Train, r: float, n: int, boss: float) -> None:
    """The gold line along each edge of a driver's spokes, in a wheel's own places: see `Train.wheels`."""
    low, high = 0.9 * boss, r - 0.11
    for k in range(n):
        a = math.tau * k / n
        along, across = (
            Vector((math.cos(a), 0, math.sin(a))),
            Vector((-math.sin(a), 0, math.cos(a))),
        )
        for edge in (-1, 1):
            strip = []
            for reach, share in (
                (0.15, 0.06),
                (0.99 * high, 0.06),
                (0.99 * high, 0.5),
                (0.15, 0.5),
            ):
                wide = 0.075 - 0.025 * (reach - low) / (high - low)
                proud = 0.0675 + wide / 2 * (0.7071 + 0.2929 * share) + 0.0012
                strip.append(
                    along * reach
                    + across * edge * wide / 2 * 0.7071 * (1 - share)
                    + Vector((0, proud, 0))
                )
            t.face(strip, GOLD, (0, 1, 0))


def _balance(t: Train, r: float, n: int) -> None:
    """The two iron blocks bolted between the spokes across from a driver's crank."""
    for k in (-1, 1):
        near, far = 180.0, 180.0 + k * 360.0 / n
        shape = []
        for reach, order in ((0.36, (near, far)), (r - 0.112, (far, near))):
            for turn in order:
                inward = math.degrees(math.asin(0.032 / reach)) * (
                    1 if (turn == near) == (k > 0) else -1
                )
                a = math.radians(turn + inward)
                shape.append((reach * math.cos(a), reach * math.sin(a)))
        t.sheet("side", shape, (0.03, 0.118), RED, bevel=0.006)
        with t.fine():
            middle = Vector((sum(p[0] for p in shape) / 4, sum(p[1] for p in shape) / 4))
            t.lining("left", 0.118, [Vector(p).lerp(middle, 0.13) for p in shape], 0.007, GOLD)
            for share in (0.44, 0.61):
                a = math.radians(180.0 + k * 180.0 / n)
                _nut(
                    t,
                    (share * math.cos(a), 0.118, share * math.sin(a)),
                    (0, 1, 0),
                    RED.shaded(0.8),
                    0.014,
                )


def drivers(t: Train) -> dict[float, dict[int, tuple[float, float]]]:
    """The red drivers, their spokes edged with gold. Gives back where each axle's crank pins are."""

    def dress() -> None:
        cap = [
            (0.15, 0.1),
            (0.166, 0.1),
            (0.172, 0.092),
            (0.176, 0.058),
            (0.186, 0.054),
            (0.189, 0.0),
        ]
        t.turned((0, 0, 0), (0, 1, 0), cap, RED, 28, caps=False)
        with t.fine():
            _spoke_lines(t, DRIVER_R, 14, 0.13)
            t.turned((0, 0, 0), (0, 1, 0), [(0.1405, 0.118), (0.1412, 0.112)], GOLD, 28, caps=False)
        _balance(t, DRIVER_R, 14)

    return {
        x: t.wheels(
            x,
            DRIVER_R,
            RED,
            14,
            TREAD,
            Paint((172, 173, 167)),
            crank=THROW,
            angle=55.0,
            pin=0.21,
            sides=72,
            dress=dress,
        )
        for x in DRIVERS
    }


def _strap(
    t: Train, x: tuple[float, float], half: float, y: tuple[float, float], bolts: Sequence[float]
) -> None:
    """A rod's squared end, laid level: the strap round its brasses, the key that tightens it and its bolts."""
    t.sheet("side", rect(*x, -half, half, 0.012, 2), y, MOTION, bevel=0.007)
    with t.fine():
        for u in bolts:
            t.tube((u, sum(y) / 2, -half - 0.035), (u, sum(y) / 2, half + 0.012), 0.009, MOTION, 6)
            t.bolts([(u, sum(y) / 2, -half - 0.004)], (0, 0, -1), MOTION.shaded(0.85), 0.017)
            t.bolts([(u, sum(y) / 2, half)], (0, 0, 1), MOTION.shaded(0.85), 0.017)


def rods(t: Train, pins: dict[float, dict[int, tuple[float, float]]]) -> None:
    """The motion outside her wheels: crossheads on their guides, connecting rods and, outside them, coupling rods."""
    middle, high, _ = CYLINDER
    for s in (-1, 1):
        lead, rear = (Vector((pins[x][s][0], 0.0, pins[x][s][1])) for x in DRIVERS)
        wrist = Vector((lead.x + math.sqrt(ROD**2 - (lead.z - high) ** 2), 0.0, high))
        with _side(t, s):
            lean = math.degrees(math.atan2(lead.z - wrist.z, wrist.x - lead.x))
            with t.moved(lead.x, 0.0, lead.z, lean, "Y"):
                shank = [(0.15, -0.052), (ROD - 0.1, -0.034), (ROD - 0.1, 0.034), (0.15, 0.052)]
                t.sheet("side", shank, (0.926, 0.97), MOTION, bevel=0.007)
                _strap(t, (-0.115, 0.185), 0.1, (0.914, 0.981), (0.095, 0.15))
                with t.fine():
                    t.box((0.056, 0.074), (0.93, 0.965), (-0.13, 0.135), MOTION.shaded(0.8), 0.003)
                    t.box((-0.055, 0.045), (0.9, 0.983), (-0.062, 0.062), BRASS.shaded(0.85), 0.005)
                _cup(t, (0.0, 0.948, 0.1), big=1.15)
                _strap(t, (ROD - 0.13, ROD + 0.05), 0.048, (0.922, 0.974), (ROD - 0.085,))
            run = (lead - rear).length
            with t.moved(rear.x, 0.0, rear.z, 0.0, "Y"):
                belly = [(0.1, -0.038), (run / 2, -0.047), (run - 0.1, -0.038)]
                t.sheet(
                    "side",
                    [*belly, *[(u, -v) for u, v in belly[::-1]]],
                    (0.996, 1.036),
                    MOTION,
                    bevel=0.007,
                )
                for at, way in ((0.0, 1), (run, -1)):
                    ends = tuple(sorted((at - way * 0.1, at + way * 0.15)))
                    _strap(t, ends, 0.082, (0.986, 1.047), (at + way * 0.118,))
                    with t.fine():
                        key = at + way * 0.076
                        t.box(
                            (key - 0.008, key + 0.008),
                            (1.0, 1.033),
                            (-0.115, 0.118),
                            MOTION.shaded(0.8),
                            0.003,
                        )
                        t.box(
                            (at - 0.05, at + 0.05),
                            (0.98, 1.049),
                            (-0.052, 0.052),
                            BRASS.shaded(0.85),
                            0.005,
                        )
                    _cup(t, (at, 1.016, 0.082))
                    cap = [
                        (0.0, 0.05),
                        (0.01, 0.05),
                        (0.014, 0.044),
                        (0.014, 0.03),
                        (0.034, 0.03),
                        (0.038, 0.024),
                    ]
                    t.turned((at, 1.049, 0), (at, 2, 0), cap, STEEL, 16)

            x, z = wrist.x, high
            body = [(-0.13, -0.05), (0.13, -0.05), (0.13, 0.05), (-0.13, 0.05)]
            for y in ((0.884, 0.92), (0.976, 1.014)):
                t.sheet("side", [(x + u, z + v) for u, v in body], y, MOTION, bevel=0.005)
            t.box((x + 0.06, x + 0.15), (0.89, 1.01), (z - 0.048, z + 0.048), MOTION, 0.008)
            t.tube((x, 0.87, z), (x, 1.03, z), 0.032, STEEL, 14)
            with t.fine():
                t.turned(
                    (x, 1.014, z),
                    (x, 2, z),
                    [(0.0, 0.05), (0.008, 0.05), (0.014, 0.042)],
                    MOTION,
                    18,
                )
                t.turned(
                    (x + 0.15, middle, z),
                    (9, middle, z),
                    [(0.0, 0.05), (0.03, 0.046), (0.034, 0.03)],
                    MOTION,
                    14,
                )
            t.tube((x + 0.1, middle, z), (1.16, middle, z), 0.026, STEEL, 14)
            _cup(t, (x + 0.02, 0.995, z + 0.085), big=1.3)

    with t.both_sides():
        for y in ((0.884, 0.922), (0.976, 1.014)):
            for z0, z1 in ((high - 0.092, high - 0.052), (high + 0.052, high + 0.088)):
                t.box((-0.06, 1.15), y, (z0, z1), MOTION, 0.006)
        with t.fine():
            for x in (0.0, 1.1):
                for z0, z1 in ((high - 0.108, high - 0.092), (high + 0.088, high + 0.104)):
                    t.box((x - 0.03, x + 0.03), (0.884, 1.014), (z0, z1), MOTION, 0.004)
                t.bolts([(x, y, high + 0.104) for y in (0.903, 0.995)], (0, 0, 1), MOTION, 0.016)
                t.bolts([(x, y, high - 0.108) for y in (0.903, 0.995)], (0, 0, -1), MOTION, 0.016)
        for x in (0.3, 0.86):
            _cup(t, (x, 0.995, high + 0.088), big=0.9)
        fin = [(-0.02, high + 0.088), (0.3, high + 0.088), (0.0, high + 0.18), (-0.02, high + 0.18)]
        t.sheet("side", fin, (0.988, 1.0), MOTION)
        t.box((1.1, 1.17), (0.876, 1.022), (high - 0.11, high + 0.11), MOTION, 0.008)

        yoke = [(0.52, 1.02), (0.56, 1.14), (0.84, 1.14), (0.9, 1.17), (1.04, 1.17), (1.06, 1.12)]
        yoke += [(1.06, 0.76), (1.02, 0.73), (0.88, 0.73), (0.82, 0.8), (0.82, 1.02)]
        t.sheet(
            "front",
            yoke,
            (-0.075, -0.03),
            GEAR,
            [rect(0.913, 0.983, 0.8, 1.08, 0.02, 2)],
            bevel=0.005,
        )
        with t.fine():
            spots = [
                (-0.03, y, z)
                for y, z in ((0.62, 1.08), (0.74, 1.08), (1.035, 0.8), (1.035, 1.1), (0.85, 1.1))
            ]
            t.bolts(spots, (1, 0, 0), FORGED, 0.018)
            t.bolts([(-0.075, y, z) for _, y, z in spots], (-1, 0, 0), FORGED, 0.018)


def valve_gear(t: Train) -> None:
    """What moves her valves: two eccentrics a side on the leading axle, their rods and links between the frames, and the
    rockers that carry it out over the guides to the steam chests. The driver's reach rod runs along the right side."""
    axle = (DRIVERS[0], DRIVER_R)
    shaft = (0.41, 1.09)
    with t.fine(), t.both_sides():
        for y, turn, foot in ((0.14, 150.0, 1.13), (0.27, -30.0, 0.83)):
            a = math.radians(turn)
            at = (axle[0] + 0.07 * math.cos(a), axle[1] + 0.07 * math.sin(a))
            t.turned(
                (at[0], y - 0.035, at[1]),
                (at[0], 9, at[1]),
                [(0.0, 0.17), (0.07, 0.17)],
                FORGED,
                24,
            )
            t.turned(
                (at[0], y - 0.02, at[1]), (at[0], 9, at[1]), [(0.0, 0.19), (0.04, 0.19)], GEAR, 24
            )
            t.bar([(at[0] + 0.17, y, at[1]), (0.24, y, foot)], 0.028, 0.05, FORGED)
        link = curved([(0.3, 0.78), (0.345, 0.98), (0.3, 1.18)], 4)
        t.bar([(p.x, 0.205, p.y) for p in link], 0.05, 0.07, STEEL, (1, 0, 0))
        t.bar([(0.32, 0.3, 0.98), (0.2, 0.3, 1.36)], 0.02, 0.04, FORGED)
        t.sheet(
            "side",
            [(0.17, 1.31), (0.24, 1.34), (0.13, 1.42), (0.06, 1.42), (0.06, 1.34)],
            (0.27, 0.33),
            FORGED,
        )
        t.bar([(shaft[0], 0.36, shaft[1]), (0.36, 0.3, 0.98)], 0.04, 0.05, FORGED, (0, 1, 0))
    t.tube((0.1, -0.7, 1.38), (0.1, 0.46, 1.38), 0.03, FORGED, 12)
    with t.both_sides():
        t.tube((shaft[0], 0.3, shaft[1]), (shaft[0], 0.985, shaft[1]), 0.032, FORGED, 14)
        t.box((0.33, 0.49), (0.46, 0.62), (1.12, 1.16), GEAR, 0.006)
        t.turned(
            (shaft[0], 0.47, shaft[1]),
            (shaft[0], 9, shaft[1]),
            [(0.0, 0.06), (0.13, 0.06)],
            GEAR,
            18,
        )
        arm = [*arc(*shaft, 0.062, 165.0, 375.0, 12), *arc(shaft[0], 1.315, 0.036, 5.0, 175.0, 8)]
        t.sheet("side", arm, (0.978, 1.012), MOTION, bevel=0.005)
        with t.fine():
            t.turned(
                (shaft[0], 1.012, shaft[1]),
                (shaft[0], 9, shaft[1]),
                [(0.0, 0.036), (0.012, 0.036)],
                MOTION,
                14,
            )
            t.turned(
                (shaft[0], 1.012, 1.315),
                (shaft[0], 9, 1.315),
                [(0.0, 0.026), (0.016, 0.024)],
                STEEL,
                12,
            )
            t.tube((shaft[0], 0.9, 1.315), (shaft[0], 1.02, 1.315), 0.016, STEEL, 10)
        for y in ((0.905, 0.925), (0.952, 0.972)):
            t.box((0.365, 0.53), y, (1.283, 1.347), MOTION, 0.005)
        t.box((0.5, 0.6), (0.9, 0.976), (1.268, 1.362), MOTION, 0.007)
        shape = [(0.0, 0.03), (0.05, 0.03), (0.14, 0.022), (0.68, 0.022)]
        t.turned((0.6, 0.938, 1.315), (9, 0.938, 1.315), shape, MOTION, 14)
        with t.fine():
            for x in (0.525, 0.575):
                t.bolts([(x, 0.938, 1.362)], (0, 0, 1), MOTION.shaded(0.85), 0.014)
                t.bolts([(x, 0.938, 1.268)], (0, 0, -1), MOTION.shaded(0.85), 0.014)
        t.turned(
            (1.27, 0.938, 1.315),
            (0, 0.938, 1.315),
            [(0.0, 0.06), (0.03, 0.058), (0.04, 0.04), (0.075, 0.038)],
            BRASS,
            16,
        )

    reach = [(0.1, -0.68, 1.6), (-0.5, -0.74, 1.655), (-3.0, -0.75, 1.68), (-4.3, -0.66, 1.66)]
    t.bar(reach, 0.018, 0.05, FORGED)
    t.sheet(
        "side", [(0.07, 1.36), (0.13, 1.36), (0.12, 1.62), (0.08, 1.62)], (-0.695, -0.67), FORGED
    )


def cylinders(t: Train, look: Livery) -> None:
    """The cylinders with their dished covers, the steam chests over them, and the pipes and cocks about them."""
    y, z, r = CYLINDER
    back, front = 1.17, 2.07
    with t.both_sides():
        barrel = [
            (0.0, 0.25),
            (0.062, 0.25),
            (0.068, r),
            (front - back - 0.078, r),
            (front - back - 0.072, 0.25),
        ]
        t.turned((back, y, z), (front, y, z), [*barrel, (front - back, 0.25)], BLACKED, 44)
        cover = [
            (0.0, 0.25),
            (0.018, 0.25),
            (0.024, 0.243),
            (0.024, 0.178),
            (0.006, 0.156),
            (0.004, 0.0),
        ]
        t.turned((front, y, z), (9, y, z), cover, look.heads, 44, caps=False)
        for p in around((front + 0.024, y, z), (1, 0, 0), 0.21, 9, 12.0):
            _nut(t, p, (1, 0, 0), look.heads.shaded(0.96), 0.019)
        rear = [
            (0.0, 0.235),
            (0.02, 0.232),
            (0.026, 0.2),
            (0.04, 0.1),
            (0.05, 0.07),
            (0.1, 0.066),
            (0.104, 0.045),
        ]
        t.turned((back, y, z), (0, y, z), rear, MOTION, 32)
        t.bolts(
            around((back - 0.021, y, z), (-1, 0, 0), 0.205, 10, 18.0), (-1, 0, 0), MOTION, 0.017
        )

        t.box((1.2, 2.02), (0.6, 1.13), (1.1, 1.2), BLACKED, 0.008)
        t.box((1.25, 2.0), (0.6, 1.1), (1.2, 1.445), BLACKED, 0.008)
        t.box((1.235, 2.015), (0.59, 1.115), (1.445, 1.472), BLACKED, 0.006)
        with t.fine():
            apron = [
                (x, 1.13, h) for x in spaced((1.25, 0), (1.97, 0), 0.24) for h in (1.125, 1.178)
            ]
            t.rivets([(x.x, a, b) for x, a, b in apron], (0, 1, 0), BLACKED.shaded(1.5), 0.012)
            lid = [
                (x.x, b, 1.472) for x in spaced((1.27, 0), (1.98, 0), 0.142) for b in (0.63, 1.085)
            ]
            lid += [(x, b, 1.472) for x in (1.27, 1.98) for b in (0.78, 0.935)]
            for p in lid:
                _nut(t, p, (0, 0, 1), FORGED, 0.015)
        flange = [(1.24, 1.46), (1.96, 1.46), (1.96, 1.6), (1.24, 1.6)]
        t.sheet("side", flange, (0.57, 0.597), BLACKED, bevel=0.004)
        with t.fine():
            for x in spaced((1.3, 0), (1.9, 0), 0.15):
                _nut(t, (x.x, 0.597, 1.55), (0, 1, 0), FORGED, 0.017)
        valve = [
            (0.0, 0.072),
            (0.014, 0.072),
            (0.02, 0.062),
            (0.03, 0.05),
            (0.05, 0.034),
            (0.1, 0.031),
        ]
        valve += [(0.108, 0.038), (0.14, 0.038), (0.147, 0.03), (0.15, 0.0)]
        t.turned((2.0, 0.82, 1.31), (9, 0.82, 1.31), valve, BRASS, 18, caps=False)

        with t.fine():
            oil = [(1.36, 0.575, 1.745), (1.36, 0.66, 1.75), (1.36, 0.76, 1.66), (1.36, 0.76, 1.52)]
            t.pipe(oil, 0.01, COPPER, 8, 0.05)
            t.turned(
                (1.36, 0.76, 1.472),
                (1.36, 0.76, 9),
                [(0.0, 0.022), (0.03, 0.022), (0.034, 0.016), (0.055, 0.016)],
                BRASS,
                10,
            )
            t.turned(
                (1.36, 0.57, 1.745),
                (1.36, 9, 1.745),
                [(0.0, 0.026), (0.02, 0.026), (0.026, 0.014), (0.04, 0.014)],
                BRASS,
                10,
            )
            t.pipe(
                [(1.7, 0.6, 1.63), (1.5, 0.63, 1.63), (1.3, 0.67, 1.56), (1.12, 0.67, 1.55)],
                0.009,
                FORGED,
                8,
                0.05,
            )
            for x, way in ((1.29, 1), (1.95, -1)):
                t.turned(
                    (x, y, z - 0.215),
                    (x, y, 0),
                    [(0.0, 0.026), (0.03, 0.026), (0.034, 0.015), (0.065, 0.015)],
                    BRASS,
                    10,
                )
                t.pipe(
                    [(x, y, 0.66), (x, y, 0.625), (x + way * 0.17, y, 0.61)], 0.013, COPPER, 8, 0.03
                )
                t.tube((x, y - 0.03, 0.655), (x, y + 0.05, 0.655), 0.008, BRASS, 6)
            t.box((1.24, 2.0), (y + 0.045, y + 0.053), (0.65, 0.665), FORGED)
            t.sheet(
                "side",
                [(1.55, 0.555), (1.66, 0.555), (1.665, 0.64), (1.545, 0.64)],
                (y + 0.02, y + 0.026),
                BRASS,
            )


def boiler(t: Train, look: Livery) -> None:
    """The boiler in its sheet, sloping up to the firebox, under flat hoops; back in the cab it stands bare."""
    n = 72
    marks = [
        1.04,
        0.05,
        -0.65,
        SLOPE[0],
        *(SLOPE[0] + (SLOPE[1] - SLOPE[0]) * i / 4 for i in range(1, 5)),
        -2.6,
        CAB[1],
    ]
    rings = [[_on_boiler(x, 360.0 * i / n) for i in range(n)] for x in marks]
    for front, back in pairwise(rings):
        for i in range(n):
            j = (i + 1) % n
            t.face([front[i], front[j], back[j], back[i]], look.boiler)
    bare = [
        [_on_boiler(x, 360.0 * i / n, -0.02) for i in range(n)] for x in (CAB[1], BACKHEAD + 0.03)
    ]
    for i in range(n):
        j = (i + 1) % n
        t.face([bare[0][i], bare[0][j], bare[1][j], bare[1][i]], SOOTY)

    for x in (0.05, -1.25, -2.04, -3.06):
        z, r = _boiler(x)
        band = [(0.0, r + 0.001), (0.004, r + 0.013), (0.054, r + 0.013), (0.058, r + 0.001)]
        t.turned((x + 0.029, 0, z), (x - 9, 0, z), band, look.hoop, n, caps=False)
        with t.fine(), t.both_sides():
            low = _on_boiler(x, 128.0, 0.02)
            way = _on_boiler(x, 128.0, 1.0) - _on_boiler(x, 128.0)
            t.box(
                (x - 0.03, x + 0.03),
                (low.y - 0.02, low.y + 0.02),
                (low.z - 0.05, low.z + 0.03),
                look.hoop,
                0.004,
            )
            t.bolts([low + way * 0.012], tuple(way), FORGED, 0.013)
    with t.fine(), t.both_sides():
        for a, b, turn in ((1.02, 0.09, 104.0), (0.01, -1.21, 104.0), (-2.08, -3.02, 78.0)):
            seam = [_on_boiler(x.x, turn, 0.0012) for x in spaced((a, 0), (b, 0), 0.05)]
            t.rivets(
                seam,
                lambda p: _on_boiler(p.x, 104.0, 1.0) - _on_boiler(p.x, 104.0),
                look.boiler,
                0.0065,
            )
            edge = [
                _on_boiler(x, turn + d, 0.001) for x, d in ((a, 1.4), (b, 1.4), (b, 1.9), (a, 1.9))
            ]
            t.face(edge, look.boiler.shaded(0.55), _on_boiler(0, turn, 1.0) - _on_boiler(0, turn))


def smokebox(t: Train, look: Livery) -> None:
    """The smokebox on its flat sides, its stepped door on two hinges and the round plate with her number."""
    back, front = SMOKEBOX
    (z, _), r = BARREL, 0.575
    black = Paint((45, 45, 49))
    hood = [(r, 1.05), *arc(0.0, z, r, 0.0, 180.0, 44), (-r, 1.05)]
    rows = [[(x, *p) for p in hood] for x in (back, front)]
    t.loft(rows, black)
    hoop = [(0.0, r - 0.01), (0.0, r + 0.012), (0.055, r + 0.012), (0.055, r - 0.01)]
    t.turned((1.025, 0, z), (9, 0, z), hoop, black, 64, caps=False)

    turns = [math.radians(a) for a in range(0, 181, 5)]
    with t.fine():
        for x in (1.125, 1.93):
            row = [(x, r * math.cos(a), z + r * math.sin(a)) for a in turns]
            row += [(x, s * r, h.y) for s in (-1, 1) for h in spaced((0, 1.09), (0, 1.66), 0.055)]
            t.rivets(row, lambda p: (0.0, p.y, max(0.0, p.z - z)), black, 0.011)

    door = [
        (0.0, 0.552),
        (0.012, 0.552),
        (0.017, 0.545),
        (0.017, 0.436),
        (0.02, 0.432),
        (0.046, 0.43),
    ]
    door += [
        (0.056, 0.42),
        (0.058, 0.345),
        (0.064, 0.334),
        (0.09, 0.33),
        (0.104, 0.316),
        (0.108, 0.29),
    ]
    t.turned((front, 0, z), (9, 0, z), [*door, (0.108, 0.0)], black, 60, caps=False)
    for p in around((front + 0.017, 0, z), (1, 0, 0), 0.497, 18, 10.0):
        _nut(t, p, (1, 0, 0), black, 0.015)
    with t.fine():
        for h in (-0.19, 0.19):
            strap = [
                (front + 0.113, 0.06),
                (front + 0.113, 0.265),
                (front + 0.068, 0.335),
                (front + 0.064, 0.44),
                (front + 0.05, 0.53),
            ]
            t.bar([(x, y, z + h) for x, y in strap], 0.014, 0.05, black.shaded(1.25))
            t.tube(
                (front + 0.045, 0.53, z + h - 0.055),
                (front + 0.045, 0.53, z + h + 0.055),
                0.02,
                black.shaded(1.25),
                12,
            )
            t.box((front, front + 0.04), (0.5, 0.56), (z + h - 0.02, z + h + 0.02), black)
            t.bolts(
                [(front + 0.121, y, z + h) for y in (0.1, 0.22)],
                (1, 0, 0),
                black.shaded(1.25),
                0.013,
            )
            t.bar(
                [(front + 0.05, -0.39, z + h), (front + 0.05, -0.52, z + h)],
                0.05,
                0.05,
                black.shaded(1.25),
            )
            _nut(t, (front + 0.075, -0.45, z + h), (1, 0, 0), black.shaded(1.25), 0.02)

    face = front + 0.108
    ring = [(0.0, 0.225), (0.02, 0.225), (0.027, 0.219), (0.027, 0.211), (0.02, 0.207)]
    t.turned((face, 0, z), (9, 0, z), ring, BRASS, 56, caps=False)
    t.turned(
        (face, 0, z), (9, 0, z), [(0.02, 0.208), (0.02, 0.0)], PLATE.shaded(1.15), 56, caps=False
    )
    at = face + 0.02
    with t.fine():
        t.turned(
            (at, 0, z),
            (9, 0, z),
            [(0.0, 0.146), (0.003, 0.144), (0.003, 0.134), (0.0, 0.132)],
            GOLD,
            48,
            caps=False,
        )
        upper, lower = PLATES[look.named]

        def over(p: Vector) -> Point:
            a, reach = p.y / 0.177, 0.177 + p.z
            return p.x, reach * math.sin(a), z + reach * math.cos(a)

        def under(p: Vector) -> Point:
            a, reach = p.y / 0.177, 0.177 - p.z
            return p.x, reach * math.sin(a), z - reach * math.cos(a)

        for words, by in ((upper, over), (lower, under)):
            with t.bent(by):
                t.lettering(words, "front", at, (0.0, 0.0), 0.028, GOLD, "clarendon", curves=2)
        for a in (-1, 1):
            t.turned(
                (at, a * 0.176, z - 0.02),
                (9, a * 0.176, z - 0.02),
                [(0.0, 0.008), (0.003, 0.0)],
                GOLD,
                8,
            )
    with t.faint(PLATE.shaded(1.15)):
        t.lettering("3", "front", at, (0.0, z), 0.19, GOLD, "clarendon", bold=0.01)


PLATES = {
    False: ("WESTERN & ATLANTIC R.R. CO.", "ATLANTA GA."),
    True: ("ROGERS KETCHUM & GROSVENOR", "PATERSON N.J. 1855"),
}
"""What stands round the number on the smokebox door, by whether she is in Jupiter's paint."""


def stack(t: Train) -> None:
    """The balloon stack a wood burner needs: a cone of riveted sheets with wire over its mouth and a toothed crown."""
    x, black = 1.46, Paint((52, 51, 56))
    foot = [
        (0.0, 0.372),
        (0.014, 0.372),
        (0.02, 0.362),
        (0.045, 0.3),
        (0.075, 0.24),
        (0.105, 0.212),
    ]
    t.seated(x, (BARREL[0], 0.575), foot, black, 0.09, 52, caps=False)
    skin = [
        (2.38, 0.209),
        (2.4, 0.205),
        (2.69, 0.205),
        (2.694, 0.247),
        (2.7, 0.252),
        (2.786, 0.252),
        (2.792, 0.246),
    ]
    skin += [
        (2.8, 0.237),
        (3.06, 0.345),
        (3.3, 0.45),
        (3.5, 0.545),
        (3.68, 0.635),
        (3.694, 0.652),
        (3.704, 0.658),
    ]
    skin += [(3.9, 0.66), (3.912, 0.652), (3.912, 0.618)]
    with t.tinted(patches(0.3, 0.18, 4.0)):
        t.turned((x, 0, 0), (x, 0, 1), skin, black, 60, caps=False)
    mouth = [(3.912, 0.618), (3.72, 0.6), (3.6, 0.5), (3.6, 0.42), (3.76, 0.24), (3.8, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), mouth, SOOT.shaded(1.25), 60, caps=False)

    slope = math.atan2(0.635 - 0.237, 3.68 - 2.8)
    with t.fine():
        for k in range(8):
            a = math.radians(22.5 + 45.0 * k)
            out = Vector((math.cos(a), math.sin(a), 0))
            away = out * math.cos(slope) - Vector((0, 0, math.sin(slope)))
            line = [
                Vector((x, 0, h)) + out * (0.237 + (h - 2.8) * 0.4523)
                for h in (2.83, 3.05, 3.3, 3.5, 3.66)
            ]
            aside = Vector((-math.sin(a), math.cos(a), 0))
            t.bar(
                [p + away * 0.0015 + aside * 0.012 for p in line],
                0.004,
                0.036,
                black.shaded(1.12),
                tuple(aside),
            )
            row = strung([p + away * 0.0035 + aside * 0.014 for p in line], 0.062)
            t.rivets(row, tuple(away), black.shaded(1.12), 0.0085)
        for h, n, r in (
            (2.72, 26, 0.252),
            (2.766, 26, 0.252),
            (3.735, 44, 0.659),
            (3.878, 44, 0.66),
        ):
            t.rivets(
                around((x, 0, h), (0, 0, 1), r, n),
                lambda p: (p.x - x, p.y, 0),
                black.shaded(1.12),
                0.0105,
            )
        t.rivets(
            around((x, 0, 2.62), (0, 0, 1), 0.205, 22),
            lambda p: (p.x - x, p.y, 0),
            black.shaded(1.12),
            0.009,
        )
        for u in spaced((-0.56, 0), (0.56, 0), 0.075):
            half = math.sqrt(0.612**2 - u.x**2)
            for a, b, h in (((u.x, -half), (u.x, half), 3.895), ((-half, u.x), (half, u.x), 3.899)):
                wire = [(x + a[0], a[1], h), (x + b[0], b[1], h)]
                t.bar(wire, 0.009, 0.004, Paint((74, 73, 76), "iron"))
    for k in range(30):
        a, wide = math.tau * k / 30, math.tau / 30
        base = [
            (x + r * math.cos(a + w), r * math.sin(a + w), h)
            for r, w, h in (
                (0.652, -0.46 * wide, 3.905),
                (0.652, 0.46 * wide, 3.905),
                (0.668, 0.12 * wide, 4.01),
                (0.668, -0.12 * wide, 4.01),
            )
        ]
        back = [(x + (p[0] - x) * 0.985, p[1] * 0.985, p[2]) for p in base]
        out = (math.cos(a), math.sin(a), 0)
        t.face(base, black, out)
        t.face(back, black.shaded(0.8), tuple(-v for v in out))
        for i, j in ((1, 2), (2, 3), (3, 0)):
            edge = (Vector(base[i]) + Vector(base[j]) - Vector(base[0]) - Vector(base[2])) / 2
            t.face([base[i], base[j], back[j], back[i]], black, edge)

    with t.both_sides():
        a = math.radians(48.0)
        middle = Vector((x, 0, 2.52))
        out = Vector((math.cos(a), math.sin(a), 0))
        lid = [
            (0.17, 0.102),
            (0.206, 0.102),
            (0.212, 0.096),
            (0.212, 0.074),
            (0.224, 0.072),
            (0.23, 0.062),
            (0.232, 0.0),
        ]
        t.turned(middle, middle + out, lid, black.shaded(1.08), 28, caps=False)
        t.rivets(
            around(middle + out * 0.212, tuple(out), 0.086, 12),
            tuple(out),
            black.shaded(1.12),
            0.008,
        )
        with t.fine():
            t.turned(
                middle,
                middle + out,
                [(0.232, 0.018), (0.25, 0.016), (0.256, 0.0)],
                black.shaded(1.12),
                10,
            )


def headlight(t: Train, look: Livery) -> None:
    """The big oil headlight before the stack, on a shelf over pierced brackets, with a brass staff at each corner."""
    x0, x1, half, z0, z1 = 2.16, 2.56, 0.335, 2.3, 2.98

    def level(grow: float, z: float, shrink: float = 0.0) -> list[Point]:
        a, b, c = x0 - grow + shrink * 0.15, x1 + grow - shrink * 0.12, half + grow - shrink * 0.15
        return [(a, -c, z), (b, -c, z), (b, c, z), (a, c, z)]

    t.loft([level(0.0, z0), level(0.0, z1 - 0.004)], look.lamp)
    t.loft([level(0.016, z0), level(0.016, z0 + 0.03), level(0.0, z0 + 0.042)], look.lamp)
    roof = [
        (0.0, z1 - 0.012, 0),
        (0.014, z1, 0),
        (0.034, z1 + 0.012, 0),
        (0.036, z1 + 0.028, 0),
        (0.022, z1 + 0.036, 0),
    ]
    roof += [
        (0.0, z1 + 0.046, 0.3),
        (0.0, z1 + 0.064, 0.62),
        (0.0, z1 + 0.09, 0.86),
        (0.0, z1 + 0.125, 0.98),
        (0.0, z1 + 0.165, 1.0),
    ]
    roof += [
        (0.012, z1 + 0.172, 1.0),
        (0.022, z1 + 0.18, 1.0),
        (0.022, z1 + 0.202, 1.0),
        (0.01, z1 + 0.212, 1.0),
    ]
    t.loft([level(g, z, s) for g, z, s in roof], look.lamp)

    lens = 2.665
    drum = [
        (0.0, 0.292),
        (0.014, 0.292),
        (0.02, 0.274),
        (0.078, 0.272),
        (0.082, 0.284),
        (0.1, 0.284),
        (0.106, 0.276),
    ]
    drum += [(0.106, 0.258), (0.088, 0.25)]
    t.turned((x1, 0, lens), (9, 0, lens), drum, look.rim, 52, caps=False)
    dish = [(0.088, 0.251), (0.07, 0.205), (0.07, 0.0)]
    t.turned(
        (x1, 0, lens), (9, 0, lens), dish[:2], Paint((206, 208, 206), "polish"), 44, caps=False
    )
    t.turned((x1, 0, lens), (9, 0, lens), dish[1:], CREAM, 44, caps=False)
    with t.faint(CREAM, 0.4):
        t.lettering(
            "3", "front", x1 + 0.07, (0.0, lens), 0.21, GEAR.as_("paint"), "clarendon", bold=0.012
        )
    with t.fine():
        for a in (45.0, 135.0, 225.0, 315.0):
            p = around((x1 + 0.106, 0, lens), (1, 0, 0), 0.267, 1, a)[0]
            t.bolts([p], (1, 0, 0), look.rim, 0.011)
        t.tube((x1 + 0.05, -0.3, lens), (x1 + 0.05, -0.268, lens), 0.014, look.rim, 10)
        t.tube(
            (x1 + 0.05, 0.268, lens + 0.05), (x1 + 0.05, 0.268, lens - 0.05), 0.022, look.rim, 10
        )

    with t.both_sides():
        middle = ((x0 + x1) / 2, 2.66)
        door = rect(middle[0] - 0.175, middle[0] + 0.175, middle[1] - 0.285, middle[1] + 0.285)
        with t.fine():
            t.moulding("left", half, door, half_round(0.02, 0.008), look.line)
            for low, high in ((2.41, 2.53),):
                t.moulding(
                    "left",
                    half,
                    rect(middle[0] - 0.13, middle[0] + 0.13, low, high),
                    half_round(0.014, 0.006),
                    look.line,
                )
        pane = rect(middle[0] - 0.13, middle[0] + 0.13, 2.575, 2.905, 0.012, 2)
        t.moulding(
            "left",
            half,
            pane,
            [(-0.02, 0.0), (-0.014, 0.012), (0.014, 0.012), (0.02, 0.0)],
            look.lamp.shaded(1.2),
        )
        t.sheet("side", pane, (half - 0.01, half + 0.003), look.pane)
        with t.fine():
            for h in (2.5, 2.83):
                t.tube(
                    (x0 + 0.02, half + 0.008, h - 0.035),
                    (x0 + 0.02, half + 0.008, h + 0.035),
                    0.011,
                    look.lamp.shaded(1.3),
                    8,
                )
            t.ball((x1 - 0.022, half + 0.014, 2.62), 0.014, BRASS, 10)
            t.box((x1 - 0.034, x1 - 0.01), (half, half + 0.008), (2.585, 2.655), BRASS, 0.002)
    with t.fine():
        for side, s in (("left", 1), ("right", -1)):
            t.lettering(
                "3",
                side,
                s * (half + 0.003),
                (middle[0], 2.775),
                0.17,
                look.number,
                "clarendon",
                bold=0.006,
            )

    plan = [(1.94, -0.56), (2.68, -0.56), (2.68, 0.56), (1.94, 0.56)]
    for grow, z in ((0.0, (2.262, 2.3)), (-0.014, (2.248, 2.262)), (-0.03, (2.232, 2.248))):
        a, b = rounded([(x, y) for x, y in plan], 0.1, 5), z
        shape = [
            (1.94 if p[0] < 1.95 else p[0] + grow, p[1] + (grow if p[1] < 0 else -grow) * -1)
            for p in a
        ]
        t.sheet("top", shape, b, look.shelf, bevel=0.004)
    with t.both_sides():
        for y in (0.3, 0.44):
            top = BARREL[0] + math.sqrt(0.575**2 - y**2)
            web = [
                (1.8, top + 0.004),
                (1.965, top + 0.004),
                (1.98, top - 0.17),
                (2.02, top - 0.17),
                (2.12, 2.03),
                (2.32, 2.13),
            ]
            web += [(2.6, 2.205), (2.62, 2.232), (1.86, 2.232), (1.8, top + 0.03)]
            holes = [
                circle(2.075, 2.135, 0.06, 18),
                circle(2.245, 2.165, 0.045, 16),
                circle(2.385, 2.193, 0.026, 12),
            ]
            if y == 0.3:
                t.sheet("side", web, (y - 0.014, y + 0.014), GEAR, holes, bevel=0.004)
        with t.fine():
            _nut(
                t, (1.9, 0.33, BARREL[0] + math.sqrt(0.575**2 - 0.33**2)), (0, 0.5, 1), GEAR, 0.018
            )
            t.box((1.82, 1.96), (0.27, 0.36), (2.175, 2.215), GEAR, 0.006)
        x, y = 2.575, 0.617
        t.sheet(
            "top",
            [(2.46, 0.5), (2.66, 0.5), (2.62, 0.655), (2.53, 0.655)],
            (2.236, 2.262),
            look.shelf,
        )
        staff = [
            (2.262, 0.042),
            (2.275, 0.042),
            (2.283, 0.03),
            (2.3, 0.034),
            (2.318, 0.022),
            (2.345, 0.02),
            (2.36, 0.027),
        ]
        staff += [(2.372, 0.019), (2.95, 0.0165), (2.962, 0.026), (2.974, 0.026), (2.984, 0.014)]
        with t.fine():
            t.turned((x, y, 0), (x, y, 1), staff, BRASS, 14, caps=False)
            t.ball((x, y, 3.006), 0.026, BRASS, 12)
            stub = [(2.3, 0.018), (2.312, 0.018), (2.32, 0.01), (2.35, 0.012), (2.362, 0.0)]
            t.turned((2.44, 0.5, 0), (2.44, 0.5, 1), stub, BRASS, 10, caps=False)
            t.box((2.655, 2.71), (0.3, 0.36), (2.165, 2.25), BRASS, 0.005)
            t.tube((2.695, 0.33, 2.19), (2.695, 0.4, 2.19), 0.028, BRASS, 14)
            t.ball((2.695, 0.7, 2.19), 0.031, BRASS, 12)
            t.turned(
                (2.695, 0.63, 2.19),
                (2.695, 9, 2.19),
                [(0.0, 0.019), (0.01, 0.028), (0.02, 0.028), (0.03, 0.019)],
                BRASS,
                12,
            )
    with t.fine():
        t.tube((2.695, -0.7, 2.19), (2.695, 0.7, 2.19), 0.0185, BRASS, 12)


def _fluted(
    t: Train, x: float, rows: Sequence[tuple[float, float]], n: int, deep: float, paint: Paint
) -> None:
    """A lid cast in n flutes, narrowing upwards: (height, radius) from its foot."""
    m = 8 * n
    rings = []
    for z, r in rows:
        ring = []
        for i in range(m):
            wave = abs(math.sin(math.pi * i / 8))
            reach = r * (1.0 - deep * (1.0 - wave))
            a = math.tau * i / m
            ring.append(Vector((x + reach * math.cos(a), reach * math.sin(a), z)))
        rings.append(ring)
    for low, high in pairwise(rings):
        for i in range(m):
            j = (i + 1) % m
            t.face([low[i], low[j], high[j], high[i]], paint)


def domes(t: Train, look: Livery) -> None:
    """The sand dome under its fluted lid and the great steam dome with the whistle and the safety valves on it, their
    drums painted between turned brasses."""
    x, lip = -0.67, BRASS if look.lips else look.drum
    crest = sum(BARREL)
    foot = [(0.0, 0.352), (0.012, 0.352), (0.018, 0.342), (0.04, 0.3), (0.06, 0.28)]
    t.seated(x, BARREL, foot, look.sand_foot, 0.055, 52, caps=False)
    ring = [
        (crest + 0.06, 0.28),
        (crest + 0.064, 0.292),
        (2.35, 0.294),
        (2.36, 0.282),
        (2.42, 0.276),
        (2.436, 0.262),
        (2.45, 0.25),
    ]
    t.turned((x, 0, 0), (x, 0, 1), ring, lip, 52, caps=False)
    t.turned((x, 0, 0), (x, 0, 1), [(2.45, 0.248), (2.796, 0.248)], look.drum, 52, caps=False)
    cornice = [
        (2.794, 0.248),
        (2.802, 0.262),
        (2.815, 0.268),
        (2.826, 0.29),
        (2.835, 0.296),
        (2.858, 0.296),
        (2.866, 0.284),
        (2.876, 0.264),
    ]
    t.turned((x, 0, 0), (x, 0, 1), cornice, lip, 52, caps=False)
    lid = [
        (2.876, 0.268),
        (2.888, 0.276),
        (2.902, 0.272),
        (2.95, 0.222),
        (2.99, 0.166),
        (3.018, 0.108),
        (3.032, 0.064),
    ]
    _fluted(t, x, lid, 12, 0.1, BRASS)
    t.turned((x, 0, 0), (x, 0, 1), [(2.876, 0.27), (2.88, 0.2)], BRASS, 40, caps=False)
    acorn = [
        (3.03, 0.062),
        (3.036, 0.058),
        (3.06, 0.055),
        (3.066, 0.03),
        (3.074, 0.028),
        (3.084, 0.038),
        (3.1, 0.047),
        (3.122, 0.046),
        (3.15, 0.034),
        (3.18, 0.014),
        (3.196, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), acorn, BRASS, 20, caps=False)

    def wrap(p: Vector) -> Point:
        a = (p.x - x) / 0.248
        reach = 0.248 + abs(p.y) - 0.248
        return x + reach * math.sin(a), math.copysign(reach * math.cos(a), p.y), p.z

    with t.fine():
        for side, s in (("left", 1), ("right", -1)):
            with t.bent(wrap):
                t.lettering(
                    "3",
                    side,
                    s * 0.2485,
                    (x, 2.622),
                    0.2,
                    GOLD,
                    "clarendon",
                    bold=0.008,
                    depth=0.003,
                )
        _nut(t, (x + 0.33, 0, crest + 0.012), (0, 0, 1), look.sand_foot, 0.013)
        _nut(t, (x - 0.33, 0, crest + 0.012), (0, 0, 1), look.sand_foot, 0.013)

    x, crest = -2.55, sum(WAIST)
    foot = [(0.0, 0.478), (0.014, 0.478), (0.022, 0.466), (0.045, 0.436)]
    t.seated(x, WAIST, foot, look.steam_foot, 0.045, 60, caps=False)
    skirt = [
        (crest + 0.045, 0.436),
        (crest + 0.05, 0.442),
        (2.58, 0.442),
        (2.59, 0.432),
        (2.616, 0.43),
        (2.632, 0.412),
        (2.65, 0.41),
    ]
    skirt += [(2.7, 0.408), (2.712, 0.396), (2.732, 0.38), (2.744, 0.374)]
    t.turned((x, 0, 0), (x, 0, 1), skirt, BRASS, 60, caps=False)
    t.turned((x, 0, 0), (x, 0, 1), [(2.744, 0.37), (3.1, 0.37)], look.drum, 60, caps=False)
    crown = [
        (3.098, 0.37),
        (3.106, 0.386),
        (3.118, 0.392),
        (3.126, 0.41),
        (3.136, 0.415),
        (3.158, 0.415),
        (3.166, 0.405),
        (3.178, 0.392),
    ]
    crown += [
        (3.19, 0.392),
        (3.198, 0.382),
        (3.23, 0.375),
        (3.275, 0.353),
        (3.315, 0.322),
        (3.35, 0.284),
        (3.38, 0.243),
        (3.398, 0.214),
    ]
    crown += [
        (3.406, 0.204),
        (3.47, 0.2),
        (3.482, 0.212),
        (3.494, 0.256),
        (3.502, 0.272),
        (3.518, 0.274),
        (3.526, 0.264),
        (3.534, 0.16),
        (3.548, 0.11),
        (3.55, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), crown, BRASS, 60, caps=False)

    whistle = [
        (3.545, 0.052),
        (3.555, 0.052),
        (3.56, 0.034),
        (3.635, 0.034),
        (3.642, 0.05),
        (3.655, 0.068),
        (3.664, 0.074),
        (3.684, 0.074),
    ]
    whistle += [
        (3.69, 0.05),
        (3.7, 0.032),
        (3.738, 0.032),
        (3.742, 0.05),
        (3.75, 0.066),
        (3.756, 0.071),
        (3.94, 0.071),
        (3.95, 0.064),
    ]
    whistle += [
        (3.968, 0.046),
        (3.98, 0.03),
        (3.99, 0.03),
        (3.996, 0.044),
        (4.01, 0.044),
        (4.016, 0.02),
        (4.05, 0.021),
        (4.07, 0.014),
        (4.08, 0.0),
    ]
    a = x - 0.1
    t.turned((a, 0, 0), (a, 0, 1), whistle, BRASS, 24, caps=False)
    with t.fine():
        t.turned((a, 0, 0), (a, 0, 1), [(3.742, 0.0715), (3.758, 0.0722)], SOOT, 24, caps=False)
    for y in (-0.115, 0.115):
        valve = [
            (3.53, 0.05),
            (3.545, 0.05),
            (3.55, 0.036),
            (3.6, 0.034),
            (3.606, 0.044),
            (3.622, 0.044),
            (3.628, 0.022),
            (3.672, 0.02),
            (3.68, 0.0),
        ]
        t.turned((x + 0.1, y, 0), (x + 0.1, y, 1), valve, BRASS, 16, caps=False)
        with t.fine():
            t.bar([(x + 0.17, y, 3.655), (x - 0.28, y, 3.675)], 0.012, 0.022, BRASS)
            t.tube((x + 0.17, y, 3.52), (x + 0.17, y, 3.67), 0.009, BRASS, 8)
            t.tube((x - 0.24, y, 3.5), (x - 0.24, y, 3.69), 0.007, BRASS, 8)
            t.ball((x - 0.28, y, 3.675), 0.017, BRASS, 10)
    with t.fine():
        t.bar(
            [(a + 0.045, 0.0, 3.6), (a - 0.05, 0.0, 3.72), (-3.67, 0.0, 3.72), (-3.67, 0.0, 3.5)],
            0.012,
            0.022,
            FORGED,
        )
        t.tube((a, -0.03, 3.6), (a, 0.03, 3.6), 0.012, BRASS, 8)


def bell(t: Train, look: Livery) -> None:
    """The brass bell in its lyre, the crank that swings it and the cord back to the cab."""
    x = 0.97
    t.box((x - 0.05, x + 0.05), (-0.15, 0.15), (2.245, 2.29), GEAR, 0.008)
    shape = [
        (2.602, 0.152),
        (2.592, 0.16),
        (2.598, 0.163),
        (2.606, 0.16),
        (2.625, 0.14),
        (2.65, 0.122),
        (2.69, 0.11),
        (2.735, 0.104),
    ]
    shape += [(2.775, 0.095), (2.803, 0.077), (2.818, 0.05), (2.824, 0.03), (2.846, 0.03)]
    t.turned((x, 0, 0), (x, 0, 1), shape, BRASS, 36, caps=False)
    t.turned(
        (x, 0, 0),
        (x, 0, 1),
        [(2.602, 0.152), (2.7, 0.09), (2.8, 0.05), (2.8, 0.0)],
        BRASS.shaded(0.35),
        28,
        caps=False,
    )
    with t.fine():
        t.turned(
            (x, 0, 0),
            (x, 0, 1),
            [(2.655, 0.121), (2.66, 0.1245), (2.666, 0.1185)],
            BRASS,
            36,
            caps=False,
        )
        t.tube((x, 0, 2.62), (x, 0, 2.8), 0.01, FORGED, 8)
        t.ball((x, 0, 2.6), 0.028, FORGED, 10)
    with t.both_sides():
        lyre = curved(
            [(0.05, 2.3), (0.12, 2.4), (0.235, 2.52), (0.252, 2.68), (0.205, 2.8), (0.2, 2.87)], 5
        )
        t.pipe([(x, p.x, p.y) for p in lyre], 0.021, GEAR, 10, 0.0)
        with t.fine():
            turns = [(1.2 - 0.42 * i, 0.062 - 0.0036 * i) for i in range(13)]
            curl = [(x, 0.125 + r * math.cos(a), 2.475 + r * math.sin(a)) for a, r in turns]
            t.pipe([(x, 0.19, 2.46), *curl[2:]], 0.013, GEAR, 8, 0.0)
            t.turned(
                (x, 0.178, 2.86),
                (x, 9, 2.86),
                [(0.0, 0.03), (0.055, 0.03), (0.062, 0.022)],
                GEAR,
                14,
            )
            t.bolts([(x + a, 0.1, 2.29) for a in (-0.03, 0.03)], (0, 0, 1), FORGED, 0.012)
    t.bar(
        [(x, -0.19, 2.86), (x, -0.06, 2.862), (x, 0.06, 2.862), (x, 0.19, 2.86)], 0.05, 0.036, RED
    )
    t.turned(
        (x, 0, 0),
        (x, 0, 1),
        [(2.842, 0.045), (2.88, 0.042), (2.89, 0.026), (2.908, 0.024), (2.912, 0.0)],
        RED,
        16,
        caps=False,
    )
    arm = curved(
        [
            (x, 0.25, 2.86),
            (x + 0.03, 0.27, 2.95),
            (x - 0.06, 0.29, 3.02),
            (x - 0.16, 0.31, 3.03),
            (x - 0.2, 0.32, 3.11),
        ],
        5,
    )
    with t.fine():
        t.pipe(arm, 0.0135, RED, 8, 0.0)
        ring = around((x - 0.2, 0.32, 3.13), (0, 1, 0), 0.02, 12)
        t.pipe(ring, 0.006, RED, 6, 0.0, closed=True)
        ends = [
            (x - 0.2, 0.32, 3.115),
            (-0.6, 0.31, 2.97),
            (-1.6, 0.35, 2.955),
            (-2.5, 0.5, 3.05),
            (CAB[1] + 0.05, 0.6, 3.115),
        ]
        t.pipe(curved(ends, 8), 0.009, CORD, 6, 0.0)
        t.turned(
            (CAB[1], 0.6, 3.115),
            (9, 0.6, 3.115),
            [
                (0.0, 0.03),
                (0.01, 0.03),
                (0.014, 0.018),
                (0.05, 0.016),
                (0.056, 0.024),
                (0.062, 0.024),
            ],
            BRASS,
            12,
        )


def fittings(t: Train, look: Livery) -> None:
    """What stands on her boiler's sides: the name plates, the long rails on their posts, sand pipes, feed pipes and
    pumps, the pots over them and the bright braces down to the guides."""
    middle, z, long, high = 0.16, 1.95, 0.87, 0.2
    a, b = middle - long / 2, middle + long / 2
    with t.both_sides():
        t.box((a + 0.02, b - 0.02), (0.44, 0.535), (z - 0.085, z + 0.09), GEAR)
        t.box((a, b), (0.53, 0.55), (z - high / 2, z + high / 2), PLATE.shaded(1.25))
        frame = [(-0.012, 0.0), (-0.01, 0.014), (0.004, 0.018), (0.012, 0.012), (0.014, 0.0)]
        with t.faint(PLATE.shaded(1.25), 0.45):
            t.moulding(
                "left",
                0.55,
                rect(a + 0.012, b - 0.012, z - high / 2 + 0.012, z + high / 2 - 0.012),
                frame,
                BRASS,
            )
        with t.fine():
            for x in (a + 0.07, b - 0.07):
                t.turned(
                    (x, 0.525, z - high / 2 - 0.03),
                    (x, 0.525, 9),
                    [(0.0, 0.02), (0.012, 0.024), (0.03, 0.024)],
                    BRASS,
                    12,
                )
                t.bar([(x, 0.525, z - 0.12), (x, 0.545, 1.8)], 0.022, 0.016, GEAR)
    for side, s in (("left", 1), ("right", -1)):
        with t.faint(PLATE.shaded(1.25)):
            t.lettering(
                "GENERAL",
                side,
                s * 0.55,
                (middle, z),
                0.115,
                GOLD,
                "clarendon",
                0.72,
                depth=0.008,
                bold=0.008,
            )

    start, end = Vector((1.64, 0.44, 2.44)), Vector((CAB[1], 0.8, 2.31))
    posts = []
    for x in (1.6, 0.75, -0.25, -1.15, -1.9):
        head = start.lerp(end, (start.x - x) / (start.x - end.x))
        z0, r = _boiler(x) if x < 1.08 else (BARREL[0], 0.575)
        foot = head - Vector((0, 0, 0.27))
        skin = math.sqrt(max(0.0, r**2 - (foot.z - 0.012 - z0) ** 2))
        posts.append((foot, head, min(skin, foot.y - 0.06)))
    with t.both_sides():
        with t.fine():
            t.tube(start, end, 0.021, look.rail, 14)
            horn = [
                (0.0, 0.021),
                (0.03, 0.026),
                (0.07, 0.034),
                (0.1, 0.046),
                (0.106, 0.05),
                (0.106, 0.044),
                (0.08, 0.02),
                (0.08, 0.0),
            ]
            t.turned(start, start + (start - end), horn, look.rail, 16, caps=False)
            t.turned(
                end,
                start,
                [(0.0, 0.045), (0.01, 0.045), (0.016, 0.032), (0.03, 0.026)],
                look.rail,
                16,
            )
            for foot, head, skin in posts:
                reach = (head - foot).length
                t.tube(
                    (foot.x, skin - 0.03, foot.z - 0.012),
                    (foot.x, foot.y, foot.z - 0.012),
                    0.012,
                    GEAR,
                    8,
                )
                t.turned(
                    (foot.x, foot.y, foot.z - 0.03),
                    (foot.x, foot.y, 9),
                    [(0.0, 0.02), (0.03, 0.022)],
                    GEAR,
                    10,
                )
                post = [
                    (0.0, 0.034),
                    (0.012, 0.034),
                    (0.018, 0.022),
                    (0.03, 0.026),
                    (0.044, 0.014),
                    (reach - 0.07, 0.012),
                    (reach - 0.052, 0.02),
                ]
                post += [
                    (reach - 0.04, 0.013),
                    (reach - 0.03, 0.026),
                    (reach, 0.032),
                    (reach + 0.022, 0.026),
                    (reach + 0.032, 0.012),
                    (reach + 0.044, 0.014),
                    (reach + 0.052, 0.0),
                ]
                t.turned(foot, head, post, look.rail, 12, caps=False)

        with t.fine():
            line = [_on_boiler(-0.98, turn, 0.032) for turn in (24, 34, 46, 58, 70, 80)]
            t.pipe([(-0.86, 0.17, 2.31), *line, (-0.98, 0.6, BOARDS - 0.02)], 0.022, GEAR, 10, 0.05)
            t.turned(
                (-0.87, 0.16, 2.3),
                (-0.98, 0.3, 2.28),
                [(0.0, 0.036), (0.05, 0.036), (0.055, 0.03)],
                GEAR,
                12,
            )
            t.box((-1.0, -0.96), (0.585, 0.615), (1.8, 1.84), GEAR)
        t.pipe(
            [(-0.98, 0.6, 1.75), (-0.9, 0.62, 1.5), (-0.7, 0.72, 0.95), (-0.74, 0.745, 0.13)],
            0.02,
            GEAR,
            8,
            0.12,
        )

        feed = [(1.26, 0.8, 1.41), (-0.14, 0.8, 1.395), (-0.14, 0.8, 1.32)]
        t.pipe(feed, 0.034, COPPER, 14, 0.12)
        with t.fine():
            t.turned(
                (-0.14, 0.8, 1.345),
                (-0.14, 0.8, 0),
                [(0.0, 0.036), (0.004, 0.05), (0.05, 0.05), (0.055, 0.036)],
                BRASS,
                8,
            )
            t.turned(
                (0.3, 0.8, 1.4),
                (0.36, 0.8, 1.4),
                [(0.0, 0.036), (0.004, 0.052), (0.05, 0.052), (0.054, 0.036)],
                BRASS,
                8,
            )
            t.pipe(
                [(-0.18, 0.8, 1.19), (-0.42, 0.81, 1.2), (-0.5, 0.83, 1.19)], 0.011, COPPER, 8, 0.05
            )
            t.turned(
                (-0.42, 0.81, 1.2), (-0.5, 0.825, 1.195), [(0.0, 0.017), (0.06, 0.017)], BRASS, 8
            )
            t.bar([(-0.45, 0.8, 1.215), (-0.45, 0.85, 1.235)], 0.008, 0.012, BRASS)
        pump = [
            (0.72, 0.05),
            (0.76, 0.066),
            (1.02, 0.066),
            (1.03, 0.08),
            (1.06, 0.08),
            (1.07, 0.056),
            (1.13, 0.05),
            (1.15, 0.056),
        ]
        pump += [
            (1.17, 0.068),
            (1.2, 0.073),
            (1.23, 0.068),
            (1.26, 0.05),
            (1.29, 0.042),
            (1.3, 0.042),
        ]
        t.turned((-0.14, 0.8, 0), (-0.14, 0.8, 1), pump[:6], GEAR, 20)
        t.turned((-0.14, 0.8, 0), (-0.14, 0.8, 1), pump[5:], BRASS, 22)
        t.box((-0.12, 0.02), (0.76, 0.84), (0.86, 0.92), GEAR, 0.006)

        x, y = 0.66, 0.73
        nut = [(1.43, 0.03), (1.44, 0.052), (1.485, 0.052), (1.492, 0.034), (1.52, 0.034)]
        t.turned((x, y, 0), (x, y, 1), nut, BRASS, 12)
        pot = [
            (1.515, 0.09),
            (1.525, 0.116),
            (1.545, 0.118),
            (1.552, 0.102),
            (1.56, 0.1),
            (1.772, 0.1),
            (1.778, 0.115),
            (1.795, 0.115),
        ]
        pot += [(1.802, 0.104), (1.826, 0.088), (1.846, 0.06), (1.856, 0.03)]
        t.turned((x, y, 0), (x, y, 1), pot, BLACKED, 28)
        with t.fine():
            knob = [
                (1.855, 0.024),
                (1.862, 0.028),
                (1.868, 0.016),
                (1.878, 0.014),
                (1.892, 0.024),
                (1.906, 0.022),
                (1.92, 0.01),
                (1.926, 0.0),
            ]
            t.turned((x, y, 0), (x, y, 1), knob, BRASS, 14, caps=False)
            t.turned((x, y - 0.1, 1.66), (x, 0, 1.66), [(0.0, 0.03), (0.14, 0.03)], GEAR, 10)

        t.bar(
            [(-0.052, 0.545, 1.585), (-0.052, 1.0, 1.13)],
            0.05,
            0.02,
            STEEL.as_("polish"),
            (0, 1, 1),
        )
        with t.fine():
            _nut(t, (-0.052, 0.57, 1.59), (0, 1, 0.3), FORGED, 0.018)
            _nut(t, (-0.052, 0.985, 1.165), (0, 1, 1), STEEL, 0.015)
            t.tube((-0.32, 0.93, 1.17), (-0.28, 0.93, BOARDS - 0.05), 0.011, GEAR, 8)


def boards(t: Train, look: Livery) -> None:
    """The running boards along her boiler and under the cab, with a bright rounded edge, the brackets that carry them,
    and the riveted fenders over the drivers."""
    paint = look.boards
    ahead, back = 0.36, CAB[0]
    low, top = BOARDS - 0.055, BOARDS

    def inner(x: float) -> float:
        z, r = _boiler(x)
        return math.sqrt(max(0.0, r**2 - (top - z) ** 2)) - 0.015

    with t.both_sides():
        stops = [ahead, SLOPE[0], SLOPE[1], CAB[1] - 0.02]
        plan = [(x, inner(x)) for x in stops]
        outer = BOARD_OUT - 0.03
        plate = [
            *rounded(
                [(ahead, inner(ahead)), (ahead, outer), (ahead - 0.3, outer)], [0, 0.05, 0], 4
            ),
            (CAB[1] - 0.02, outer),
            *plan[:0:-1],
        ]
        t.sheet("top", plate, (low, top), paint)
        t.box((back, CAB[1] - 0.02), (0.72, outer), (low, top), paint)
        edge = Paint((206, 205, 198), "iron") if paint is PALE else Paint((66, 66, 72), "gloss")
        lip = arc(outer, (low + top) / 2, 0.0295, -90.0, 90.0, 8)
        rim = [
            [(x, u, v) for u, v in [(outer - 0.03, low - 0.002), *lip, (outer - 0.03, top + 0.002)]]
            for x in (back, ahead - 0.01)
        ]
        with t.fine():
            t.loft(rim, edge)
        strip = [(x, inner(x) + 0.045) for x in stops]
        curb = [*[(x, y - 0.06) for x, y in strip], *strip[::-1]]
        t.sheet("top", curb, (top, top + 0.075), GEAR)
        with t.fine():
            for x in (-0.55, -1.72, -2.42):
                t.box(
                    (x - 0.0025, x + 0.0025),
                    (inner(x) + 0.05, outer - 0.03),
                    (top, top + 0.0012),
                    paint.shaded(0.45),
                )
                t.rivets(
                    [
                        (x + a, y.y, top)
                        for a in (-0.03, 0.03)
                        for y in spaced((0, inner(x) + 0.1), (0, outer - 0.06), 0.085)
                    ],
                    (0, 0, 1),
                    paint,
                    0.008,
                )
            t.rivets(
                [
                    (p.x, outer - 0.05, top)
                    for p in spaced((ahead - 0.08, 0), (CAB[1] + 0.05, 0), 0.115)
                ],
                (0, 0, 1),
                paint,
                0.008,
            )
            for x in (0.2, -0.18, -0.36):
                t.turned(
                    (x, 0.86, top + 0.001), (x, 0.86, 9), [(0.0, 0.018), (0.0005, 0.0)], SOOT, 14
                )
            grate = (-3.08, -2.74, 0.78, 0.98)
            t.box((grate[0], grate[1]), (grate[2], grate[3]), (top, top + 0.003), SOOT)
            for x in spaced((grate[0], 0), (grate[1], 0), 0.034):
                t.box(
                    (x.x - 0.005, x.x + 0.005),
                    (grate[2], grate[3]),
                    (top, top + 0.012),
                    paint.shaded(0.8),
                )
            for y in (grate[2], grate[3]):
                t.box(
                    (grate[0], grate[1]),
                    (y - 0.006, y + 0.006),
                    (top, top + 0.013),
                    paint.shaded(0.8),
                )
        for x in (0.2, -0.62, -2.66):
            bracket = [
                (inner(x) - 0.02, low),
                (1.03, low),
                (1.03, low - 0.03),
                (inner(x) + 0.14, low - 0.1),
                (0.56, low - 0.3),
                (0.5, low - 0.3),
            ]
            t.sheet("front", bracket, (x - 0.012, x + 0.012), GEAR)
        for x in DRIVERS:
            r, turns = DRIVER_R + 0.093, (-5.0, 185.0)
            t.turned(
                (x, 0.6, DRIVER_R),
                (x, 9, DRIVER_R),
                [(0.0, r), (0.285, r)],
                paint,
                44,
                caps=False,
                start=turns[0] - 90,
                sweep=turns[1] - turns[0],
            )
            inside = [(0.285, r - 0.006), (0.0, r - 0.006)]
            t.turned(
                (x, 0.6, DRIVER_R),
                (x, 9, DRIVER_R),
                inside,
                SOOTY,
                44,
                caps=False,
                start=turns[0] - 90,
                sweep=turns[1] - turns[0],
            )
            ring = [
                *arc(x, DRIVER_R, r + 0.004, *turns, 44),
                *arc(x, DRIVER_R, r - 0.058, turns[1], turns[0], 44),
            ]
            t.sheet("side", ring, (0.884, 0.897), paint)
            with t.fine():
                spots = [math.radians(a) for a in range(0, 181, 6)]
                for y in (0.625, 0.86):
                    row = [(x + r * math.cos(a), y, DRIVER_R + r * math.sin(a)) for a in spots]
                    t.rivets(row, lambda p, x=x: (p.x - x, 0, p.z - DRIVER_R), paint, 0.0085)
                row = [
                    (x + (r - 0.028) * math.cos(a), 0.897, DRIVER_R + (r - 0.028) * math.sin(a))
                    for a in spots
                ]
                t.rivets(row, (0, 1, 0), paint, 0.0085)
            t.sheet(
                "side",
                [*arc(x, DRIVER_R, r - 0.004, 20.0, 160.0, 24), (x - 0.4, 1.3), (x + 0.4, 1.3)],
                (0.605, 0.618),
                SOOTY,
            )
        bottle = [
            (0.62, 0.04),
            (0.64, 0.07),
            (0.94, 0.07),
            (0.98, 0.05),
            (1.0, 0.032),
            (1.06, 0.03),
            (1.07, 0.04),
            (1.1, 0.038),
            (1.12, 0.0),
        ]
        t.turned((-2.66, 0.74, 0), (-2.66, 0.74, 1), bottle, BLACKED, 20)
        t.box((-2.69, -2.63), (0.56, 0.7), (0.8, 0.86), GEAR)
        for x in DRIVERS:
            shoe = arc(x, DRIVER_R, DRIVER_R + 0.012, 158.0, 196.0, 8)
            block = [*shoe, *arc(x, DRIVER_R, DRIVER_R + 0.062, 196.0, 158.0, 8)]
            t.sheet("side", block, (0.69, 0.8), GEAR)
            t.bar([(x - 0.84, 0.74, 1.02), (x - 0.83, 0.74, 0.56)], 0.05, 0.04, GEAR, (1, 0, 0))


def front_end(t: Train, look: Livery) -> None:
    """The deck before the smokebox, the beam with its pyramid caps, the long stays, and the red pilot that threw cattle off
    the line, with its push bar."""
    t.box((1.92, 2.58), (-0.69, 0.69), (0.99, 1.05), BLACKED, 0.006)
    t.box((2.0, 2.56), (-0.5, 0.5), (0.86, 0.99), GEAR)
    t.box((2.56, 2.87), (-1.0, 1.0), (0.86, 1.06), BLACKED, 0.01)
    with t.fine():
        rows = [(x.x, s * 0.655, 1.05) for x in spaced((2.0, 0), (2.5, 0), 0.075) for s in (-1, 1)]
        t.rivets(rows, (0, 0, 1), BLACKED.shaded(1.5), 0.011)
        t.bolts([(2.715, y, 1.06) for y in (-0.82, -0.36, 0.36, 0.82)], (0, 0, 1), FORGED, 0.024)
        for y in (-0.21, 0.21):
            t.box((2.02, 2.5), (y - 0.003, y + 0.003), (1.05, 1.0512), SOOT)
    with t.both_sides():
        a, b, c, d = 2.605, 2.835, 0.845, 1.065
        t.box((a, b), (0.985, 1.195), (c, d), look.boards, 0.006)
        tip = ((a + b) / 2, 1.24, (c + d) / 2)
        base = [(a, 1.195, c), (b, 1.195, c), (b, 1.195, d), (a, 1.195, d)]
        for p, q in zip(base, base[1:] + base[:1], strict=True):
            t.face([p, q, tip], look.boards, (0, 1, 0))
        t.bolts([(tip[0], 1.232, tip[2])], (0, 1, 0), GEAR, 0.022)
        with t.fine():
            t.tube((tip[0], 1.23, tip[2]), (tip[0], 1.268, tip[2]), 0.014, GEAR, 8)
            _nut(t, (tip[0], 1.09, d), (0, 0, 1), GEAR, 0.022)

        stay = [(2.5, 0.63, 1.085), (1.9, 0.588, 1.79)]
        with t.faint(BLACKED, 0.35):
            t.tube(*stay, 0.022, STEEL.as_("polish"), 14)
        t.box((2.43, 2.58), (0.55, 0.71), (1.05, 1.072), GEAR, 0.005)
        t.bar(
            [(2.56, 0.632, 1.075), (2.5, 0.63, 1.085), (2.47, 0.628, 1.12)],
            0.06,
            0.02,
            STEEL,
            (0, 0, 1),
        )
        _nut(t, (2.545, 0.68, 1.072), (0, 0, 1), FORGED, 0.018)
        _nut(t, (2.545, 0.58, 1.072), (0, 0, 1), FORGED, 0.018)
        t.box((1.82, 1.95), (0.57, 0.59), (1.72, 1.88), GEAR, 0.005)
        t.turned(
            (1.89, 0.57, 1.8), (1.89, 9, 1.8), [(0.0, 0.04), (0.045, 0.04), (0.05, 0.03)], STEEL, 16
        )
        with t.fine():
            t.bolts(
                [(x, 0.59, z) for x in (1.838, 1.932) for z in (1.74, 1.86)],
                (0, 1, 0),
                FORGED,
                0.014,
            )

    wide, foot_z = 0.96, 0.12
    dark = RED.shaded(0.3)

    def top(y: float) -> Vector:
        return Vector((3.03 - 0.052 * abs(y) / wide, y, 1.035))

    def foot(y: float) -> Vector:
        return Vector((4.49 - 1.65 * abs(y) / wide, y, foot_z))

    for s in (-1, 1):
        ys = [s * wide * i / 6 for i in range(7)]
        for a, b in pairwise(ys):
            t.face([top(a), top(b), foot(b), foot(a)], RED.shaded(0.72), (1, 0, 1))
            inner = Vector((-0.09, 0, -0.03))
            t.face(
                [top(a) + inner, top(b) + inner, foot(b) + inner, foot(a) + inner],
                dark,
                (-1, 0, -1),
            )
        rim = [top(s * wide), foot(s * wide), foot(s * wide) + inner, top(s * wide) + inner]
        t.face(rim, RED.shaded(0.6), (0, s, 0))
        n = 9
        with t.fine():
            for k in range(n):
                y0, y1 = (s * (0.012 + (wide - 0.012) * (k + e) / n) for e in (0.0, 1.0))
                mid, half = (y0 + y1) / 2, 0.0365
                out = (foot(y1) - foot(y0)).cross(top(y0) - foot(y0))
                out = (out if out.x > 0 else -out).normalized()
                t.face(
                    [p + out * 0.002 for p in (top(y0), top(y1), foot(y1), foot(y0))],
                    dark,
                    tuple(out),
                )
                section = [
                    (mid - half, 0.0),
                    (mid - half, 0.03),
                    (mid - half + 0.012, 0.042),
                    (mid + half - 0.012, 0.042),
                    (mid + half, 0.03),
                    (mid + half, 0.0),
                ]
                ends = [[at(y) + out * o for y, o in section] for at in (top, foot)]
                for i, j in pairwise(range(6)):
                    side = [ends[0][i], ends[0][j], ends[1][j], ends[1][i]]
                    t.face(
                        side,
                        RED if i in (1, 2, 3) else RED.shaded(0.55),
                        tuple(out + Vector((0, (i - 2) * 0.8, 0))),
                    )
                t.face(ends[0], RED, (0, 0, 1))
                t.face(ends[1], RED.shaded(0.6), (0, 0, -1))
                for share in (0.06, 0.94):
                    t.bolts(
                        [top(mid).lerp(foot(mid), share) + out * 0.042], tuple(out), GEAR, 0.013
                    )
        rail = [
            foot(0.0) + Vector((0.02, 0, -0.02)),
            foot(s * wide) + Vector((0.02, s * 0.02, -0.02)),
        ]
        t.bar(rail, 0.075, 0.05, GEAR)
        with _side(t, s):
            t.box((2.87, 2.975), (0.8, 0.98), (0.86, 1.035), RED, 0.02)
            with t.fine():
                t.box((2.975, 2.992), (0.83, 0.95), (0.9, 1.0), GEAR, 0.004)
                t.bolts([(2.992, 0.89, z) for z in (0.925, 0.975)], (1, 0, 0), GEAR, 0.018)
    cap = [(2.86, -wide), (2.86, wide), (3.0, wide), (3.05, 0.0), (3.0, -wide)]
    t.sheet("top", cap, (1.035, 1.062), RED, bevel=0.005)
    back = [(2.87, -0.8), (2.87, 0.8), (2.93, 0.8), (2.93, -0.8)]
    t.sheet("top", back, (0.86, 1.035), dark)
    with t.fine():
        t.bolts(
            [(2.95, y.x, 1.062) for y in spaced((-0.88, 0), (0.88, 0), 0.22)],
            (0, 0, 1),
            GEAR,
            0.016,
        )

    bar = Paint((50, 48, 53), "iron")
    line = [(2.99, 0, 1.085), (3.2, 0, 0.99), (4.45, 0, 0.27)]
    t.pipe(line, 0.04, bar, 14, 0.2)
    t.turned(
        (4.45, 0, 0.27),
        (5.7, 0, -0.45),
        [(0.0, 0.04), (0.02, 0.052), (0.06, 0.052), (0.075, 0.03)],
        bar,
        16,
    )
    for y in ((-0.1, -0.055), (0.055, 0.1)):
        t.box((2.9, 3.06), y, (1.055, 1.15), GEAR, 0.008)
    t.box((2.88, 2.96), (-0.12, 0.12), (1.055, 1.08), GEAR, 0.006)
    t.tube((3.0, -0.125, 1.09), (3.0, 0.125, 1.09), 0.022, FORGED, 12)
    with t.fine():
        t.bar([(4.36, 0, 0.36), (4.36, 0, 0.13)], 0.05, 0.03, GEAR, (1, 0, 0))
        t.links([(3.0, 0.11, 1.07), (3.05, 0.14, 0.98), (3.02, 0.15, 0.9)], GEAR, 0.05, 0.006)


EAVES, RIDGE = 3.235, 3.43
"""How high the cab's roof is at its eaves and along the middle."""
ROOF = ((-5.66, -3.02), 1.18)
"""How far the roof reaches along, and to each side."""


def _roof_height(y: float) -> float:
    """How high the outside of the cab's roof is, y metres from its middle."""
    return RIDGE - (RIDGE - EAVES) * abs(y) / ROOF[1]


def _roof(t: Train, look: Livery) -> None:
    """The cab's roof: two slopes of sheet iron, reaching back over the footplate, on a deep cornice that runs level along
    the eaves and climbs with the slopes at both ends."""
    (rear, ahead), half = ROOF
    pitch = (RIDGE - EAVES) / half
    light = RED.shaded(1.1)

    def ring(out: float, up: float) -> list[Point]:
        y, a, b, z = half - 0.12 + out, rear + 0.12 - out, ahead - 0.12 + out, EAVES + up
        return [
            (b, y, z),
            (b, 0.0, z + pitch * y),
            (b, -y, z),
            (a, -y, z),
            (a, 0.0, z + pitch * y),
            (a, y, z),
        ]

    def cornice(shape: Sequence[tuple[float, float]], bright: Sequence[int]) -> None:
        rings = [ring(*p) for p in shape]
        for k, (one, two) in enumerate(pairwise(rings)):
            middles = [sum((Vector(p) for p in r), Vector()) / 6 for r in (one, two)]
            for i in range(6):
                j = (i + 1) % 6
                corners = [Vector(one[i]), Vector(one[j]), Vector(two[j]), Vector(two[i])]
                out = sum(corners, Vector()) / 4 - (middles[0] + middles[1]) / 2
                out.z = 0.0
                step = Vector((shape[k + 1][0] - shape[k][0], shape[k + 1][1] - shape[k][1], 0))
                way = out.normalized() * step.y + Vector((0, 0, -step.x))
                t.face(corners, light if k in bright else RED, -out if k == 0 else way)

    cornice(
        [
            (0.0, -0.04),
            (0.0, -0.17),
            (0.018, -0.17),
            (0.062, -0.1),
            (0.067, -0.066),
            (0.113, -0.014),
            (0.116, 0.002),
            (0.09, 0.007),
        ],
        (),
    )
    shape = [
        (0.0, -0.04),
        (0.0, -0.172),
        (0.02, -0.172),
        (0.024, -0.142),
        (0.032, -0.138),
        (0.036, -0.122),
        (0.048, -0.108),
    ]
    shape += [
        (0.066, -0.101),
        (0.07, -0.096),
        (0.071, -0.064),
        (0.08, -0.06),
        (0.09, -0.052),
        (0.096, -0.034),
        (0.106, -0.027),
    ]
    shape += [(0.116, -0.022), (0.12, -0.012), (0.12, 0.004), (0.112, 0.009), (0.09, 0.009)]
    with t.fine():
        cornice(shape, (3, 7, 9, 13))

    y1, x0, x1 = half - 0.004, rear + 0.004, ahead - 0.004
    stops = [ahead - (ahead - rear) * k / 4 for k in range(5)]
    for k, (a, b) in enumerate(pairwise(stops)):
        lap = 0.011 + 0.003 * (k % 2)
        u0, u1 = min(a, x1), max(b, x0)
        with t.tinted(patches(0.6, 0.07, 3.0 * k)), t.both_sides():
            for (p, q), (y, w) in product(
                pairwise([u0 + (u1 - u0) * i / 4 for i in range(5)]), pairwise((y1, 0.8, 0.4, 0.0))
            ):
                corners = [(p, y), (q, y), (q, w), (p, w)]
                t.face([(m, n, _roof_height(n) + lap) for m, n in corners], look.roof, (0, 0, 1))
    seam = look.roof.shaded(0.8) if look.roof.rgb[0] > 100 else look.roof.shaded(1.6)

    def strip(x: tuple[float, float], y: tuple[float, float], up: float, paint: Paint) -> None:
        t.face(
            [
                (m, n, _roof_height(n) + up)
                for m, n in ((x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1]))
            ],
            paint,
            (0, 0, 1),
        )

    with t.both_sides():
        for x in stops[1:-1]:
            strip((x - 0.026, x + 0.026), (y1, 0.0), 0.0152, look.roof.towards(seam, 0.4))
            with t.fine():
                strip((x - 0.028, x + 0.028), (y1, 0.0), 0.0162, look.roof)
                strip((x - 0.011, x + 0.011), (y1, 0.0), 0.0175, seam)
                for y in spaced((0.05, 0), (y1 - 0.04, 0), 0.105):
                    t.rivets(
                        [(x + a, y.x, _roof_height(y.x) + 0.0135) for a in (-0.034, 0.034)],
                        (0, pitch, 1),
                        look.roof,
                        0.0075,
                    )
        with t.fine():
            strip((x0, x1), (y1, y1 - 0.028), 0.0168, RED)
            for x in ((x0, x0 + 0.028), (x1 - 0.028, x1)):
                strip(x, (y1 - 0.028, 0.0), 0.0168, RED)
            rim = [
                (x0 - 0.001, 0.0),
                (x0 - 0.001, y1 + 0.001),
                (x1 + 0.001, y1 + 0.001),
                (x1 + 0.001, 0.0),
            ]
            for p, q in pairwise(rim):
                edge = [
                    (*p, _roof_height(p[1]) + 0.0168),
                    (*q, _roof_height(q[1]) + 0.0168),
                    (*q, _roof_height(q[1])),
                    (*p, _roof_height(p[1])),
                ]
                t.face(
                    edge,
                    RED,
                    ((p[0] + q[0]) / 2 - (x0 + x1) / 2, 0.01, 0) if p[0] == q[0] else (0, 1, 0),
                )
            for x in spaced((rear + 0.08, 0), (ahead - 0.08, 0), 0.155):
                t.rivets(
                    [(x.x, half - 0.055, _roof_height(half - 0.055) + 0.012)],
                    (0, pitch, 1),
                    look.roof,
                    0.0075,
                )
            strip((x0 + 0.028, x1 - 0.028), (0.012, 0.0), 0.0182, look.roof.shaded(0.92))

    ceiling = Paint((92, 74, 52), "matte")
    with t.both_sides():
        rows = [half - 0.12 - (half - 0.12) * i / 7 for i in range(8)]
        for k, (y, w) in enumerate(pairwise(rows)):
            corners = [(rear + 0.12, y), (ahead - 0.12, y), (ahead - 0.12, w), (rear + 0.12, w)]
            t.face(
                [(m, n, _roof_height(n) - 0.045) for m, n in corners],
                ceiling.shaded(0.94 + 0.12 * (k % 2)),
                (0, 0, -1),
            )
        with t.fine():
            for x in spaced((rear + 0.3, 0), (CAB[0] - 0.12, 0), 0.3):
                t.bar(
                    [(x.x, n, _roof_height(n) - 0.072) for n in (half - 0.125, 0.0)],
                    0.05,
                    0.045,
                    ceiling.shaded(0.8),
                    (0, 0, 1),
                )
    t.box((-3.72, -3.62), (-0.05, 0.05), (3.4, 3.56), RED, 0.01)
    with t.fine():
        t.turned(
            (-3.56, 0.12, 3.415),
            (-3.56, 0.12, 9),
            [(0.0, 0.035), (0.02, 0.035), (0.045, 0.016), (0.06, 0.0)],
            RED,
            10,
        )
        t.turned(
            (-3.86, -0.3, 3.39),
            (-3.86, -0.3, 9),
            [(0.0, 0.03), (0.02, 0.03), (0.04, 0.014), (0.05, 0.0)],
            RED,
            10,
        )


def cab(t: Train, look: Livery) -> None:
    """The red wooden cab: lined panels, sashes and an open side window with its arm rail, under a low gabled roof on a
    moulded cornice."""
    back, front = CAB
    out, thick = 1.06, 0.04
    glazed, opened = rect(-3.87, -3.31, 2.27, 2.98), rect(-4.77, -4.08, 2.27, 2.98)
    light, dark = RED.shaded(1.16), RED.shaded(0.62)

    with t.both_sides():
        side = rect(back, front, BOARDS, 3.1)
        t.sheet("side", side, (out - 0.026, out), RED, [glazed, opened])
        t.sheet(
            "side",
            rect(back + 0.04, front - 0.04, BOARDS, 3.1),
            (out - thick, out - 0.026),
            GREEN,
            [glazed, opened],
        )
        frame = [
            (-0.045, 0.0),
            (-0.043, 0.012),
            (-0.02, 0.016),
            (-0.012, 0.004),
            (0.002, 0.004),
            (0.002, -0.026),
        ]
        with t.fine():
            for hole in (glazed, opened):
                t.moulding("left", out, hole, frame, [light, light, dark, RED, dark])
        t.sheet("side", rect(-3.873, -3.307, 2.267, 2.983), (out - 0.024, out - 0.02), WINDOW)
        with t.fine():
            for x in (-3.73, -3.59, -3.45):
                t.box((x - 0.012, x + 0.012), (out - 0.026, out - 0.006), (2.27, 2.98), RED, 0.004)
        sash = [rect(-4.09, -4.03, 2.27, 2.98)]
        for part in sash:
            t.sheet("side", part, (out - 0.05, out - 0.03), dark)

        with t.fine():
            for x in ((back, back + 0.085), (front - 0.085, front)):
                t.box(x, (out, out + 0.014), (BOARDS, 3.04), RED, 0.004, light)
            t.box((-4.03, -3.92), (out, out + 0.01), (2.2, 3.04), RED, 0.004, light)
            for z0, z1, proud in (
                (BOARDS, 1.838, 0.02),
                (2.168, 2.186, 0.012),
                (2.186, 2.224, 0.026),
                (3.012, 3.03, 0.014),
                (3.03, 3.048, 0.03),
            ):
                t.box(
                    (back - 0.004, front + 0.004), (out, out + proud), (z0, z1), RED, 0.004, light
                )
        rest = curved(
            [
                (-4.78, out + 0.02, 2.245),
                (-4.7, out + 0.055, 2.243),
                (-4.42, out + 0.07, 2.225),
                (-4.14, out + 0.055, 2.243),
                (-4.06, out + 0.02, 2.245),
            ],
            4,
        )
        with t.fine():
            t.bar(rest, 0.05, 0.032, light)
            t.ball((back + 0.02, out + 0.02, 3.03), 0.021, RED, 10)
            for x in (-4.62, -4.22):
                t.bar([(x, out + 0.02, 2.15), (x, out + 0.055, 2.215)], 0.03, 0.016, dark)
            for x in (-4.8, -3.17, -3.975):
                for z in (1.9, 2.1) if x != -3.975 else (2.32, 2.62, 2.92):
                    t.rivets(
                        [(x, out + (0.014 if x != -3.975 else 0.01), z)], (0, 1, 0), dark, 0.008
                    )

        middle, z = -3.985, 2.0
        edge = [(-0.022, 0.0), (-0.012, 0.013), (0.0, 0.011), (0.014, -0.002), (0.022, 0.0)]
        with t.fine():
            t.moulding(
                "left",
                out,
                rect(middle - 0.755, middle + 0.755, z - 0.14, z + 0.14),
                edge,
                [light, light, dark, RED],
            )
        if not look.named:
            line = rect(middle - 0.71, middle + 0.71, z - 0.098, z + 0.098, 0.02, 2)
            t.lining("left", out, line, 0.04, GOLD.towards(RED, 0.66), lift=0.0015)
            with t.fine():
                t.lining("left", out, line, 0.046, RED, lift=0.003)
                t.lining("left", out, line, 0.016, GOLD, lift=0.0045)
        with t.fine():
            grab = [
                (-4.79, out + 0.01, 1.9),
                (-4.79, out + 0.06, 1.91),
                (-4.79, out + 0.06, 2.11),
                (-4.79, out + 0.01, 2.12),
            ]
            t.pipe(grab, 0.011, GEAR, 8, 0.02)
            t.bolts([(-4.79, out + 0.014, h) for h in (1.885, 2.135)], (0, 1, 0), GEAR, 0.012)
    if look.named:
        shape = rounded(
            [
                (middle - 0.52, z - 0.125),
                (middle + 0.52, z - 0.125),
                (middle + 0.52, z + 0.125),
                (middle - 0.52, z + 0.125),
            ],
            -0.05,
            4,
        )
        for side, s in (("left", 1), ("right", -1)):
            t.sheet("side", shape, (s * out, s * (out + 0.012)), GOLD, bevel=0.004)
            with t.fine():
                inner = rounded(
                    [
                        (middle - 0.5, z - 0.105),
                        (middle + 0.5, z - 0.105),
                        (middle + 0.5, z + 0.105),
                        (middle - 0.5, z + 0.105),
                    ],
                    -0.05,
                    4,
                )
                t.lining(side, s * (out + 0.012), inner, 0.008, PLATE)
            with t.faint(GOLD, 0.35):
                t.lettering(
                    "GENERAL",
                    side,
                    s * (out + 0.012),
                    (middle, z),
                    0.135,
                    PLATE,
                    "clarendon",
                    0.86,
                    depth=0.004,
                    bold=0.01,
                )

    crown = [(y, _roof_height(y) - 0.03) for y in (1.0, 0.0, -1.0)]
    hug = arc(0.0, WAIST[0], WAIST[1] - 0.004, 180.0, 0.0, 28)
    wall = [
        (-out, BOARDS),
        (-WAIST[1], BOARDS),
        *hug,
        (WAIST[1], BOARDS),
        (out, BOARDS),
        (out, 3.1),
        *crown,
        (-out, 3.1),
    ]
    holes = []
    for s in (-1, 1):
        holes.append(rect(*sorted((s * 0.755, s * 0.975)), 2.27, 2.95))
        holes.append(rect(*sorted((s * 0.17, s * 0.56)), 2.73, 2.985))
    t.sheet("front", wall, (front - 0.028, front), RED, holes)
    t.sheet("front", wall, (front - thick, front - 0.028), GREEN, holes)
    for hole in holes:
        with t.fine():
            t.moulding(
                "front",
                front,
                hole,
                [(-0.045, 0.0), (-0.043, 0.012), (-0.016, 0.014), (-0.006, 0.004), (0.0, 0.0)],
                [light, light, RED, dark],
            )
        ys, zs = zip(*hole, strict=True)
        pane = rect(min(ys) - 0.003, max(ys) + 0.003, min(zs) - 0.003, max(zs) + 0.003)
        t.sheet("front", pane, (front - 0.022, front - 0.018), WINDOW)
    with t.both_sides():
        for a, b, sill, head in ((0.66, 1.045, 2.19, 3.02), (0.13, 0.64, 2.675, 3.045)):
            for z in (sill, head):
                with t.fine():
                    t.box((front, front + 0.022), (a, b), (z - 0.012, z + 0.012), RED, 0.005, light)
        t.box((front - 0.026, front - 0.004), (0.755, 0.975), (2.405, 2.45), RED, 0.004)
    with t.both_sides(), t.fine():
        edge = [(-0.014, 0.0), (-0.01, 0.008), (0.006, 0.006), (0.014, 0.0)]
        t.moulding("front", front, rect(0.8, 0.985, 1.85, 2.15), edge, light)
        t.lining("front", front, rect(0.822, 0.963, 1.875, 2.125), 0.01, GOLD)

    with t.both_sides():
        for y, wide in ((1.02, 0.08), (0.73, 0.06)):
            t.box(
                (back - 0.004, back + 0.05),
                (y - wide / 2, y + wide / 2),
                (BOARDS, _roof_height(y) - 0.045),
                RED,
                0.004,
                light,
            )
        foot = curved([(1.0, 2.07), (0.95, 1.985), (0.876, 1.92), (0.74, 1.868)], 4)
        t.sheet(
            "front",
            [(1.0, 2.33), *[(p.x, p.y) for p in foot], (0.74, 2.33)],
            (back + 0.006, back + 0.036),
            RED,
        )
        t.box((back + 0.006, back + 0.036), (0.75, 0.99), (2.95, 3.22), RED)
        t.box((back + 0.018, back + 0.022), (0.75, 0.99), (2.33, 2.95), WINDOW)
        with t.fine():
            t.moulding(
                "back",
                back + 0.006,
                rect(0.775, 0.975, 2.355, 2.925),
                [(-0.025, 0.0), (-0.02, 0.01), (-0.004, 0.01), (0.0, 0.0)],
                light,
            )
            t.box((back + 0.008, back + 0.03), (0.75, 0.99), (2.635, 2.652), RED)
            t.rivets([(back, 1.02, z) for z in (1.85, 2.15, 2.6, 2.95)], (-1, 0, 0), dark, 0.011)
    lintel = [
        (0.76, _roof_height(0.76) - 0.045),
        (0.0, RIDGE - 0.045),
        (-0.76, _roof_height(0.76) - 0.045),
    ]
    t.sheet(
        "front",
        [(-0.76, 3.07), (0.0, 3.2), (0.76, 3.07), *lintel],
        (back + 0.004, back + 0.036),
        RED,
    )
    _roof(t, look)


def footplate(t: Train) -> None:
    """Where her crew stand: the low floor behind the cab with its steps and handles, the backhead with everything they work
    her by, the seats, the locker and the covers over the drivers."""
    back = CAB[0]
    t.box((-5.03, -4.6), (-1.0, 1.0), (0.96, 1.03), GEAR, 0.006)
    t.boards(
        "top",
        (-5.03, back + 0.02),
        (-1.015, 1.015),
        (1.03, 1.062),
        9,
        FLOORING,
        seed=3,
        groove=0.004,
    )
    t.boards(
        "top",
        (back + 0.02, BACKHEAD),
        (-0.6, 0.6),
        (1.03, 1.062),
        6,
        FLOORING,
        seed=5,
        groove=0.004,
    )
    with t.both_sides():
        sweep = curved(
            [(1.045, 2.12), (1.0, 2.07), (0.95, 1.985), (0.876, 1.92), (0.735, 1.868)], 4
        )
        plate = [
            (0.6, 1.06),
            (1.045, 1.06),
            *[(p.x, p.y) for p in sweep],
            *curved([(0.7, 1.72), (0.66, 1.45), (0.6, 1.3)], 5),
        ]
        t.sheet("front", plate, (back - 0.006, back + 0.006), BLACKED)
        with t.fine():
            t.rivets(
                [(back - 0.004, 1.02, z.z) for z in spaced((0, 0, 1.12), (0, 0, 1.75), 0.09)],
                (-1, 0, 0),
                BLACKED.shaded(1.4),
                0.009,
            )
        handle = [(-4.9, 1.05, 1.24), (-4.9, 1.05, 1.68)]
        with t.fine():
            t.tube(*handle, 0.013, BRASS, 10)
            for p in handle:
                t.ball(p, 0.024, BRASS, 10)
                t.tube((-4.83, 1.03, p[2]), p, 0.012, BRASS, 8)
        hump = [
            (BACKHEAD + 0.02, 1.06),
            *[
                (p.x, p.y)
                for p in curved(
                    [(BACKHEAD + 0.02, 2.02), (-4.25, 2.03), (-4.55, 1.985), (back + 0.01, 1.87)], 5
                )
            ],
            (back + 0.01, 1.06),
        ]
        t.sheet("side", hump, (0.57, 0.585), BLACKED)
        for a, b in pairwise(hump[1:-1]):
            t.face(
                [(a[0], 0.57, a[1]), (b[0], 0.57, b[1]), (b[0], 0.735, b[1]), (a[0], 0.735, a[1])],
                BLACKED,
                (0, 0, 1),
            )
        t.boards(
            "top",
            (back + 0.02, -4.57),
            (0.6, 1.0),
            (1.03, 1.062),
            4,
            FLOORING,
            seed=7,
            groove=0.004,
        )

        for z, a, b, y0, y1 in ((0.74, -4.94, -4.66, 0.86, 1.1), (0.42, -4.96, -4.64, 0.84, 1.12)):
            t.box((a, b), (y0, y1), (z - 0.012, z + 0.012), Paint((120, 121, 122), "iron"), 0.005)
            with t.fine():
                studs = [
                    (x.x, y.y, z + 0.012)
                    for x in spaced((a + 0.04, 0), (b - 0.04, 0), 0.045)
                    for y in spaced((0, y0 + 0.04), (0, y1 - 0.04), 0.045)
                ]
                for p in studs:
                    t.turned(p, (p[0], p[1], 9), [(0.0, 0.012), (0.004, 0.0)], STEEL, 4, caps=False)
                t.box((b, b + 0.01), (y0, y1), (z - 0.012, z + 0.045), GEAR)
        for y in (0.87, 1.085):
            t.bar([(-4.8, y, 1.0), (-4.8, y, 0.41)], 0.035, 0.018, FORGED, (0, 1, 0))
            with t.fine():
                t.bolts([(-4.8, y + 0.009, z) for z in (0.98, 0.9)], (0, 1, 0), FORGED, 0.014)

    x = BACKHEAD
    skin = Paint((41, 40, 43))
    shape = [(0.52, 1.06), *arc(0.0, WAIST[0], 0.665, 0.0, 180.0, 40), (-0.52, 1.06)]
    t.sheet("front", shape, (x, x + 0.03), skin)
    t.sheet("front", [(u * 1.0, max(1.06, v)) for u, v in shape], (x + 0.03, x + 0.3), SOOTY)
    with t.fine():
        ring = [
            (x, 0.63 * math.cos(a), WAIST[0] + 0.63 * math.sin(a))
            for a in (math.pi * i / 36 for i in range(37))
        ]
        t.rivets(ring, (-1, 0, 0), skin.shaded(1.5), 0.011)
        t.rivets(
            [(x, y.y, z) for y in spaced((0, -0.42), (0, 0.42), 0.12) for z in (1.14, 1.74)],
            (-1, 0, 0),
            skin.shaded(1.5),
            0.009,
        )

    def oval(u: float, v: float, wide: float, high: float, n: int = 28) -> Outline:
        return [
            (u + wide * math.cos(a), v + high * math.sin(a))
            for a in (math.tau * i / n for i in range(n))
        ]

    t.sheet("front", oval(0.0, 1.44, 0.24, 0.19), (x - 0.03, x), FORGED, bevel=0.006)
    t.sheet(
        "front", oval(0.0, 1.44, 0.2, 0.155), (x - 0.055, x - 0.03), skin.shaded(1.25), bevel=0.006
    )
    with t.fine():
        t.sheet("front", oval(0.0, 1.44, 0.11, 0.075, 18), (x - 0.062, x - 0.055), SOOT)
        for h in (1.36, 1.52):
            t.box((x - 0.066, x - 0.052), (-0.02, 0.26), (h - 0.016, h + 0.016), FORGED, 0.003)
        t.tube((x - 0.045, 0.26, 1.32), (x - 0.045, 0.26, 1.56), 0.013, STEEL, 10)
        t.bar(
            [(x - 0.06, -0.14, 1.46), (x - 0.09, -0.17, 1.46), (x - 0.09, -0.27, 1.49)],
            0.016,
            0.02,
            STEEL,
        )
        t.links(
            [(x - 0.07, -0.05, 1.56), (x - 0.12, -0.02, 1.72), (x - 0.03, 0.02, 1.9)],
            STEEL,
            0.05,
            0.006,
        )
        t.box((x - 0.02, x), (-0.27, 0.27), (1.12, 1.19), FORGED, 0.004)

        t.turned(
            (x, 0, 2.06),
            (x - 9, 0, 2.06),
            [
                (0.0, 0.07),
                (0.015, 0.07),
                (0.02, 0.045),
                (0.07, 0.042),
                (0.075, 0.055),
                (0.1, 0.055),
                (0.105, 0.02),
                (0.16, 0.02),
            ],
            BRASS,
            18,
        )
        t.bar(
            [(x - 0.14, 0.2, 2.09), (x - 0.14, 0.0, 2.06), (x - 0.15, -0.52, 2.0)],
            0.018,
            0.034,
            STEEL,
        )
        t.turned(
            (x - 0.15, -0.4, 2.013),
            (x - 0.15, -9, 1.0),
            [(0.0, 0.013), (0.02, 0.022), (0.08, 0.024), (0.14, 0.02), (0.15, 0.0)],
            BRASS,
            12,
        )
        sweep = [
            (x - 0.125, -0.3 - 0.22 * math.sin(a), 1.86 + 0.24 * math.cos(a))
            for a in (math.radians(d) for d in range(-10, 81, 15))
        ]
        t.bar(sweep, 0.012, 0.03, BRASS)
        for y, z, hand in ((0.23, 2.33, 60.0), (-0.42, 2.12, -30.0)):
            t.gauge((x - 0.03, y, z), (-1, 0, 0), 0.105, BRASS, hand)
            t.pipe(
                [(x - 0.03, y, z - 0.09), (x - 0.05, y, z - 0.16), (x, y, z - 0.19)],
                0.008,
                COPPER,
                6,
                0.03,
            )
        for k in range(4):
            at = (x, -0.1 - 0.045 * k, 2.34 - 0.064 * k)
            t.turned(
                at,
                (x - 9, at[1], at[2]),
                [
                    (0.0, 0.022),
                    (0.02, 0.022),
                    (0.025, 0.012),
                    (0.08, 0.012),
                    (0.085, 0.018),
                    (0.1, 0.0),
                ],
                BRASS,
                10,
            )
            t.tube((x - 0.06, at[1], at[2] - 0.05), (x - 0.06, at[1], at[2]), 0.007, BRASS, 6)
        t.turned(
            (x - 0.06, -0.25, 2.02),
            (x - 0.06, -0.25, 9),
            [(0.0, 0.012), (0.03, 0.05), (0.035, 0.05)],
            COPPER,
            14,
        )
        t.pipe(
            [
                (x - 0.06, -0.25, 2.03),
                (x - 0.06, -0.25, 1.75),
                (x - 0.03, -0.36, 1.6),
                (x - 0.03, -0.42, 1.08),
            ],
            0.009,
            COPPER,
            6,
            0.04,
        )
        t.tube((x - 0.06, 0.4, 1.76), (x - 0.06, 0.4, 2.02), 0.013, GLASS, 10)
        for z in (1.74, 2.02):
            t.box((x - 0.085, x), (0.38, 0.42), (z, z + 0.035), BRASS, 0.004)
        t.tube((x - 0.06, -0.38, 2.62), (x - 0.06, 0.3, 2.62), 0.036, BRASS, 14)
        t.turned(
            (x + 0.04, -0.05, 2.44),
            (x - 0.06, -0.05, 2.62),
            [(0.0, 0.05), (0.02, 0.05), (0.03, 0.03), (0.19, 0.03)],
            BRASS,
            14,
        )
        for y in (-0.34, -0.17, 0.08, 0.26):
            t.turned(
                (x - 0.06, y, 2.62),
                (x - 9, y, 2.62),
                [(0.0, 0.024), (0.06, 0.022), (0.065, 0.01), (0.12, 0.01)],
                BRASS,
                10,
            )
            t.turned(
                (x - 0.17, y, 2.62),
                (x - 9, y, 2.62),
                [(0.0, 0.032), (0.006, 0.045), (0.018, 0.045), (0.024, 0.032)],
                PLATE if y > 0 else BRASS,
                14,
            )
            t.pipe(
                [
                    (x - 0.06, y, 2.6),
                    (x - 0.055, y * 1.3, 2.42),
                    (x - 0.04, y * 1.75, 2.1),
                    (x - 0.02, y * 1.75, 1.2),
                ],
                0.011,
                COPPER,
                6,
                0.06,
            )
        cup = [
            (0.0, 0.018),
            (0.02, 0.018),
            (0.025, 0.045),
            (0.12, 0.05),
            (0.13, 0.035),
            (0.15, 0.035),
            (0.155, 0.015),
            (0.18, 0.015),
            (0.185, 0.0),
        ]
        t.turned((x - 0.09, 0.3, 2.13), (x - 0.09, 0.3, 9), cup, BRASS, 16)

        t.bar([(-4.34, -0.62, 1.1), (-4.42, -0.62, 2.06)], 0.016, 0.055, STEEL, (1, 0, 0))
        t.turned(
            (-4.42, -0.62, 2.06),
            (-4.45, -0.62, 2.4),
            [(0.0, 0.016), (0.02, 0.022), (0.12, 0.022), (0.14, 0.012), (0.145, 0.0)],
            BRASS,
            12,
        )
        t.bar([(-4.36, -0.62, 1.88), (-4.36, -0.62, 2.16)], 0.008, 0.012, BRASS, (1, 0, 0))
        rack = [
            (-4.34 + 0.72 * math.cos(math.radians(a)), -0.6, 1.1 + 0.72 * math.sin(math.radians(a)))
            for a in range(68, 126, 6)
        ]
        t.bar(rack, 0.03, 0.04, FORGED, (0, 0, 1))
        t.box((-4.66, -4.62), (-0.615, -0.585), (1.06, 1.75), FORGED)

    t.box((-4.62, -3.72), (-1.018, -0.72), (BOARDS, 2.04), GREEN.shaded(1.15), 0.008)
    t.box((-4.6, -3.74), (-1.01, -0.7), (2.04, 2.105), CUSHION, 0.022)
    t.box((-4.5, -4.14), (0.72, 1.018), (BOARDS, 2.09), GREEN.shaded(1.15), 0.008)
    t.box((-4.52, -4.12), (0.7, 1.01), (2.09, 2.15), CUSHION, 0.022)
    t.box((-3.5, -3.175), (-1.018, -0.74), (BOARDS, 2.47), GREEN.shaded(1.2), 0.012)
    with t.fine():
        t.moulding(
            "left",
            -0.74,
            rect(-3.465, -3.21, 1.86, 2.41),
            [(-0.015, 0.0), (-0.01, 0.008), (0.01, 0.008), (0.015, 0.0)],
            GREEN,
        )
        t.ball((-3.45, -0.728, 2.16), 0.014, BRASS, 8)
        t.bar([(-4.6, -0.74, 2.06), (-4.72, -0.98, 2.24)], 0.03, 0.03, GREEN)
        t.turned(
            (-3.34, -0.88, 2.47),
            (-3.34, -0.88, 9),
            [(0.0, 0.07), (0.11, 0.07), (0.12, 0.05), (0.15, 0.022), (0.19, 0.018)],
            Paint((122, 76, 52), "metal"),
            16,
        )

    plate = Paint((132, 133, 134), "iron")
    with t.fine():
        t.sheet(
            "top",
            rounded(
                [(-5.03, -0.46), (-5.03, 0.46), (-5.36, 0.4), (-5.36, -0.4)], [0, 0, 0.09, 0.09], 4
            ),
            (1.066, 1.078),
            plate,
        )
        for i in range(8):
            for j in range(20):
                u, v = -5.32 + 0.036 * i, -0.38 + 0.04 * j
                a = 0.008 if (i + j) % 2 else -0.008
                t.face(
                    [
                        (u - 0.01, v - a, 1.0792),
                        (u - a * 0.3, v + 0.004, 1.0792),
                        (u + 0.01, v + a, 1.0792),
                        (u + a * 0.3, v - 0.004, 1.0792),
                    ],
                    plate.shaded(1.35),
                    (0, 0, 1),
                )
        for y in (-0.3, 0.3):
            t.box((-5.08, -4.95), (y - 0.035, y + 0.035), (1.062, 1.084), GEAR, 0.004)
            t.bolts([(-4.98, y, 1.084)], (0, 0, 1), FORGED, 0.013)


TANK = ((-2.73, 2.45), 1.0)
"""How far the tender's tank reaches along and to each side, its own middle being 0."""
LEGS = (1.7, 0.5)
"""Where the gap between the tank's legs ends, and how far out of the middle each leg begins."""
SOLE, BELT, LIP, DECK = 1.118, 2.0, 2.32, 2.067
"""The tender's floor, the foot of the tank's collar, its lip, and the top of the tank inside it."""
TRUCKS, AXLES, TENDER_R = (1.34, -1.55), 0.6, 0.38
HALF = 2.87
WOOD = (-1.68, 2.32)
SPLIT_SHADE = Paint((46, 33, 26), "matte")
RUSTY = Paint((74, 73, 74), "matte")


def _plan() -> list[tuple[float, float]]:
    """The line of the tank's sides seen from above: from the gap between its legs round the left one, along that side, round
    the back and up the other side to the gap again."""
    (back, front), half = TANK
    left = [(LEGS[0], LEGS[1]), *arc(front - 0.2, LEGS[1] + 0.2, 0.2, 270.0, 360.0, 6)]
    left += [
        *arc(front - 0.22, half - 0.22, 0.22, 0.0, 90.0, 7),
        *arc(back + 0.22, half - 0.22, 0.22, 90.0, 180.0, 7),
    ]
    return left + [(x, -y) for x, y in reversed(left)]


def _flare(z: float) -> float:
    """How far the tank's collar leans out at a height."""
    share = max(0.0, (z - BELT) / (LIP - BELT))
    return 0.14 * share**1.25


def _ahead(x: float) -> float:
    """How much of its flare the collar has there: less round the front."""
    front = TANK[0][1]
    return 1.0 - 0.5 * min(1.0, max(0.0, (x - front + 0.22) / 0.22))


def _round(
    t: Train,
    z: float,
    tall: float,
    paint: Paint,
    out: float = 0.0,
    proud: float | None = None,
    below: float = 9.0,
) -> None:
    """A strip round the tank from a height up, `out` in front of it, or a bead if it stands `proud`, folded over the collar's
    edge if it reaches past that."""
    plan = [Vector(p) for p in _plan()]
    n = len(plan)
    rows = []
    for i, p in enumerate(plan):
        before = p - plan[i - 1] if i else plan[1] - p
        after = plan[i + 1] - p if i < n - 1 else before
        one, two = (Vector((d.y, -d.x)).normalized() for d in (before, after))
        way = (one + two) / max(0.3, 1.0 + one.dot(two))
        heights = [(z, out), (z + tall, out)]
        if proud is not None:
            heights = [
                (z, out),
                (z + tall * 0.2, out + proud),
                (z + tall * 0.8, out + proud),
                (z + tall, out),
            ]
            if z + tall > LIP:
                heights += [(z + tall, out - 0.01), (z, out - 0.013)]
        rows.append([Vector((*(p + way * (_flare(h) * _ahead(p.x) + o)), h)) for h, o in heights])
    for i in range(n - 1):
        if min(plan[i].x, plan[i + 1].x) < below:
            away = Vector((*(plan[i + 1] - plan[i]), 0)).cross(Vector((0, 0, 1)))
            for k in range(len(rows[i]) - 1):
                facing = away if k < 3 else -away if k > 3 else (0, 0, 1)
                t.face(
                    [rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]], paint, facing
                )


def tank(t: Train, look: Livery) -> None:
    """The riveted water tank with a leg to each side of the way in from the engine, the collar flaring out over it that
    holds the wood, and the plates of its top with the round hatch for water behind."""
    (back, front), half = TANK
    plan = _plan()
    skin, heads = look.tank, look.tank.shaded(1.75 if look.tank.rgb[0] < 100 else 1.22)
    t.coping(plan, lambda x, y: [(0.0, SOLE), (0.0, BELT)], skin)
    levels = [BELT, 2.04, 2.09, 2.15, 2.22, 2.285, 2.312]
    collar = lambda x, y: [(_flare(z) * _ahead(x), z) for z in levels]
    t.coping(plan, collar, skin, look.inside, 0.01)
    with t.fine():
        _round(t, 2.303, 0.02, skin.shaded(1.25), 0.0, 0.007)
        _round(t, 1.982, 0.018, skin.shaded(1.3), 0.0, 0.008)
        line = strung([(x, y, 0.0) for x, y in plan], 0.047)
        for p, q in pairwise(line):
            way = Vector((q.y - p.y, p.x - q.x, 0))
            if way.length > 1e-6:
                t.rivets([(p.x, p.y, 1.962)], way, heads, 0.0075)

    deck = [
        (back + 0.004, 0.0),
        *[(x, y) for x, y in plan if y > 0][::-1],
        *[(x, -y) for x, y in plan if y > 0],
    ]
    edges = [back + 0.02, -1.92, -0.87, -0.04, 0.8, LEGS[0]]
    for k, (a, b) in enumerate(pairwise(edges)):
        lap = 0.004 * (k % 2)
        with t.tinted(patches(0.35, 0.2, 4.0 * k)):
            for (p, q), (y, w) in product(
                pairwise([a + (b - a) * i / 4 for i in range(5)]),
                pairwise([-half + 0.01 + 2 * (half - 0.01) * i / 6 for i in range(7)]),
            ):
                t.face(
                    [
                        (p, y, DECK + lap),
                        (q, y, DECK + lap),
                        (q, w, DECK + lap),
                        (p, w, DECK + lap),
                    ],
                    RUSTY,
                    (0, 0, 1),
                )
        with t.fine():
            if k:
                t.box(
                    (a - 0.03, a + 0.03),
                    (-half + 0.02, half - 0.02),
                    (DECK, DECK + 0.007),
                    RUSTY.shaded(0.9),
                )
                t.rivets(
                    [(a, y.y, DECK + 0.007) for y in spaced((0, -0.94), (0, 0.94), 0.07)],
                    (0, 0, 1),
                    RUSTY.shaded(1.25),
                    0.008,
                )
    with t.both_sides():
        t.sheet(
            "top",
            [
                (LEGS[0] - 0.01, LEGS[1]),
                (front - 0.05, LEGS[1]),
                (front - 0.01, 0.7),
                (front - 0.05, half - 0.01),
                (LEGS[0] - 0.01, half - 0.01),
            ],
            (DECK - 0.01, DECK),
            RUSTY,
        )
    del deck

    x = back + 0.69
    lid = Paint((58, 57, 60))
    t.turned((x, 0, 0), (x, 0, 1), [(DECK, 0.238), (2.27, 0.238)], lid.shaded(0.9), 40, caps=False)
    t.turned(
        (x, 0, 0),
        (x, 0, 1),
        [(2.262, 0.24), (2.262, 0.259), (2.304, 0.259), (2.312, 0.25), (2.322, 0.0)],
        lid,
        40,
        caps=False,
    )
    with t.fine():
        t.turned(
            (x, 0, 0),
            (x, 0, 1),
            [(DECK, 0.275), (DECK + 0.012, 0.275), (DECK + 0.012, 0.238)],
            lid.shaded(0.8),
            40,
            caps=False,
        )
        t.rivets(
            around((x, 0, DECK + 0.012), (0, 0, 1), 0.257, 22), (0, 0, 1), lid.shaded(1.5), 0.008
        )
        t.pipe(
            [
                (x - 0.085, 0.02, 2.315),
                (x - 0.08, 0.02, 2.372),
                (x + 0.08, 0.02, 2.372),
                (x + 0.085, 0.02, 2.315),
            ],
            0.0125,
            FORGED,
            10,
            0.03,
        )
        for s in (-1, 1):
            t.turned(
                (x + s * 0.085, 0.02, 2.312),
                (x + s * 0.085, 0.02, 9),
                [(0.0, 0.026), (0.008, 0.026), (0.012, 0.016)],
                FORGED,
                12,
            )
        t.box((x + 0.18, x + 0.3), (-0.028, 0.028), (2.31, 2.322), FORGED, 0.003)
        t.tube((x + 0.283, -0.05, 2.3), (x + 0.283, 0.05, 2.3), 0.014, FORGED, 10)
        t.box((x + 0.262, x + 0.27), (-0.03, 0.03), (2.1, 2.29), FORGED, 0.002)
        t.pipe(
            [
                (x - 0.255, -0.03, 2.3),
                (x - 0.29, -0.03, 2.28),
                (x - 0.29, 0.03, 2.28),
                (x - 0.255, 0.03, 2.3),
            ],
            0.008,
            FORGED,
            8,
            0.012,
        )
        t.links(
            [(x - 0.29, 0.0, 2.275), (x - 0.31, 0.03, 2.18), (x - 0.3, 0.06, DECK + 0.02)],
            FORGED,
            0.045,
            0.005,
        )

    gate = Paint((42, 42, 46), "gloss")
    t.sheet("front", rect(-LEGS[1] - 0.02, 0.24, SOLE, 2.14), (2.35, 2.362), gate)
    t.box((2.345, 2.375), (0.235, 0.3), (SOLE, 2.13), gate.shaded(1.2), 0.004)
    t.box((2.2, 2.21), (-LEGS[1], LEGS[1]), (SOLE, DECK), SPLIT_SHADE)
    with t.fine():
        t.rivets(
            [
                (2.362, y.y, z)
                for y in spaced((0, -0.44), (0, 0.16), 0.15)
                for z in (1.2, 1.37, 1.54, 1.71, 1.88, 2.05)
            ],
            (1, 0, 0),
            gate.shaded(1.8),
            0.009,
        )
        for z in (1.3, 1.9):
            t.tube((2.362, 0.27, z - 0.05), (2.362, 0.27, z + 0.05), 0.02, FORGED, 10)
            t.box((2.362, 2.372), (-0.02, 0.26), (z - 0.022, z + 0.022), FORGED, 0.003)

    with t.both_sides(), t.fine():
        for k, u in enumerate((1.69, 0.955, 0.225, -0.505, -1.235, -1.965)):
            for i in range(9):
                z = 1.18 + 0.092 * i + 0.046 * (0 if i % 2 else 1) * 0
                for du, dz in ((-0.036, 0.0), (0.036, 0.046)):
                    if 1.39 < z + dz < 1.79 and 0 < k < 5:
                        continue
                    t.rivets([(u + du, half, z + dz)], (0, 1, 0), heads, 0.0085)
        for u in (1.08, -2.19):
            t.box((u - 0.03, u + 0.03), (half, half + 0.004), (SOLE + 0.005, 1.98), skin)
            t.rivets(
                [(u, half + 0.004, z.z) for z in spaced((0, 0, SOLE + 0.05), (0, 0, 1.945), 0.034)],
                (0, 1, 0),
                heads,
                0.0075,
            )
        for y in (0.21, 0.27):
            t.rivets(
                [(back, y, 1.18 + 0.092 * i + (0.046 if y > 0.25 else 0.0)) for i in range(9)],
                (-1, 0, 0),
                heads,
                0.0085,
            )

    with t.both_sides():
        t.box((back - 0.018, back), (0.655, 0.745), (SOLE + 0.02, 1.6), skin.shaded(1.15), 0.005)
        t.turned(
            (back, 0.7, 1.6),
            (back - 0.018, 0.7, 1.6),
            [(0.0, 0.045), (0.018, 0.045)],
            skin.shaded(1.15),
            20,
        )
        t.box((back - 0.075, back), (0.635, 0.765), (SOLE, SOLE + 0.028), skin.shaded(1.15), 0.005)
        with t.fine():
            t.rivets(
                [(back - 0.018, 0.7, z) for z in (1.22, 1.33, 1.44, 1.55)], (-1, 0, 0), heads, 0.013
            )
            t.bolts(
                [(back - 0.048, y, SOLE + 0.028) for y in (0.665, 0.735)], (0, 0, 1), FORGED, 0.018
            )
        iron = Paint((128, 128, 126), "iron")
        with t.fine():
            for u, low, high, ball in ((2.26, 1.585, 1.935, BRASS), (-2.56, 1.635, 1.955, iron)):
                y = 1.11
                t.tube((u, y, low), (u, y, high), 0.0125, iron, 10)
                for z in (low, high):
                    t.ball((u, y, z), 0.027, ball, 12)
                    foot = (u - 0.05 * (1 if u > 0 else -1), half - 0.004, z)
                    t.turned(
                        foot,
                        (u, y, z),
                        [(0.0, 0.026), (0.012, 0.026), (0.022, 0.013), (0.11, 0.012)],
                        ball,
                        10,
                    )


def livery(t: Train, look: Livery) -> None:
    """The signwriter's gold on the tender: the lines round the tank and its collar, the letters and her number."""
    (back, _), half = TANK
    skin = look.tank
    pairs = (
        (1.225, 1.301, ((1.225, 0.035), (1.283, 0.018)), 0.5),
        (1.875, 1.95, ((1.875, 0.018), (1.915, 0.035)), 0.5),
    )
    if look.framed:
        pairs = ((1.2, 1.27, ((1.225, 0.018),), 0.76), (1.89, 1.96, ((1.915, 0.018),), 0.76))
    pairs += ((2.02, 2.09, ((2.044, 0.021),), 0.74), (2.228, 2.298, ((2.253, 0.021),), 0.74))
    for low, high, lines, share in pairs:
        _round(t, low, high - low, GOLD.towards(skin, share), 0.0015)
        with t.fine():
            _round(t, low - 0.004, high - low + 0.008, skin, 0.003)
            for z, tall in lines:
                _round(t, z, tall, GOLD, 0.0045)
    middle = (-0.14, 1.59)
    for side, s in (("left", 1), ("right", -1)):
        with t.faint(skin, 0.12):
            if look.framed:
                t.lettering(
                    "P & P . W",
                    side,
                    s * (half + 0.001),
                    middle,
                    0.283,
                    GOLD,
                    "clarendon",
                    1.95,
                    depth=0.004,
                    bold=0.006,
                )
            else:
                t.lettering(
                    "P & P . W",
                    side,
                    s * (half + 0.001),
                    middle,
                    0.349,
                    GOLD,
                    "slab",
                    2.2,
                    depth=0.004,
                    bold=0.02,
                )
        if look.framed:
            _cartouche(t, side, s * half, middle)
        else:
            lean = lambda p, s=s: (p.x, p.y + s * _flare(p.z), p.z)
            with t.bent(lean), t.fine():
                t.lettering(
                    "3", side, s * (half + 0.001), (-0.2, 2.165), 0.13, GOLD, "clarendon", bold=0.01
                )
    with t.faint(skin, 0.12):
        t.lettering("3", "back", back - 0.001, (0.0, 1.59), 0.293, GOLD, "clarendon", bold=0.016)


def _cartouche(t: Train, side: str, at: float, middle: tuple[float, float]) -> None:
    """The gold frame round the red tender's letters: two lines whose ends curve out to a point, with scrolls inside."""
    u, v = middle
    s = 1 if at > 0 else -1

    def panel(by: float) -> list[tuple[float, float]]:
        ends = []
        for k in range(13):
            share = 2 * k / 12 - 1
            ends.append(
                (
                    u + 1.285 - by + (0.27 - 0.5 * by) * (1 - abs(share)) ** 1.6,
                    v + (0.26 - by) * share,
                )
            )
        return ends + [(2 * u - x, 2 * v - z) for x, z in ends]

    t.lining(side, at + s * 0.0015, panel(0.02), 0.05, GOLD.towards(RED, 0.55))
    with t.fine():
        t.lining(side, at + s * 0.003, panel(0.02), 0.06, RED)
        t.lining(side, at + s * 0.0045, panel(0.0), 0.021, GOLD)
        t.lining(side, at + s * 0.0045, panel(0.047), 0.012, GOLD)
        for a, b in product((1, -1), (1, -1)):
            turns = [
                (math.pi * (0.5 + 1.65 * k / 14), 0.127 * (0.5 - 0.36 * k / 14)) for k in range(15)
            ]
            curl = [
                (u + a * (1.307 - r * math.cos(w)), v + b * (0.08 + r * math.sin(w)))
                for w, r in turns
            ]
            t.lining(side, at + s * 0.0045, curl, 0.013, GOLD, closed=False)


def cordwood(t: Train) -> None:
    """Split firewood in ranks across the tender, four layers of it with their sawn ends to the sides, and a few billets
    thrown on top."""
    rng = random.Random(1855)
    back, front = WOOD
    for layer in range(4):
        z = DECK + 0.1 + 0.141 * layer
        core = (back + 0.08 * layer + 0.3, front - 0.056 * layer - 0.3)
        top = z + (0.04 if layer < 3 else -0.03)
        t.box(core, (-0.775, 0.775), (z - 0.1, top - 0.004), SPLIT_SHADE.towards(BILLET, 0.45))
        with t.fine():
            t.box((core[0] - 0.005, core[1] + 0.005), (-0.78, 0.78), (z - 0.1, top), SPLIT_SHADE)
        for rank in (-1, 0, 1):
            x = back + 0.08 * layer + rng.uniform(0.08, 0.15)
            while x < front - 0.056 * layer - 0.07:
                r, half = rng.uniform(0.088, 0.112), rng.uniform(0.27, 0.315)
                y, turn, tip = (
                    rank * 0.607 + rng.uniform(-0.03, 0.03),
                    rng.uniform(-0.03, 0.03),
                    rng.uniform(-0.012, 0.016),
                )
                t.billet((x - turn, y - half, z - tip), (x + turn, y + half, z + tip), r, rng)
                x += r * rng.uniform(1.75, 2.02)
    for x, y, turn, tip in (
        (-0.9, 0.2, 1.1, 0.05),
        (0.35, -0.35, 0.5, 0.03),
        (1.2, 0.3, -0.8, 0.04),
        (1.62, -0.25, 0.25, 0.02),
    ):
        across = Vector((math.sin(turn), math.cos(turn), 0)) * 0.29
        at = Vector((x, y, DECK + 0.1 + 0.141 * 3 + 0.17))
        t.billet(at - across - Vector((0, 0, tip)), at + across + Vector((0, 0, tip)), 0.092, rng)
    with t.both_sides(), t.fine():
        t.sheet(
            "front",
            [(0.6, DECK), (0.65, DECK), (0.65, 2.6), (0.625, 2.64), (0.6, 2.6)],
            (back - 0.035, back - 0.02),
            FORGED,
        )
        t.box((back - 0.1, back - 0.02), (0.58, 0.67), (DECK, DECK + 0.02), FORGED, 0.004)


def tender_frame(t: Train) -> None:
    """The tender's deep moulded frame with the floor her tank stands on, the beams at its ends and what couples her."""
    plan = [(-HALF, -1.06), (HALF, -1.06), (HALF, 1.06), (-HALF, 1.06)]
    rim = [
        (-0.06, 0.842),
        (-0.06, 0.93),
        (-0.048, 0.945),
        (-0.05, 0.975),
        (-0.03, 1.005),
        (-0.018, 1.03),
        (-0.018, 1.058),
    ]
    rim += [(-0.004, 1.066), (0.0, 1.082), (-0.004, 1.104), (-0.016, 1.116), (-0.09, 1.118)]
    t.coping(plan, lambda x, y: rim, BLACKED, thick=0.05, closed=True)
    top = Paint((56, 55, 58))
    with t.tinted(patches(0.3, 0.12, 2.0)):
        for a, b in pairwise([-HALF + 0.08 + (2 * HALF - 0.16) * i / 16 for i in range(17)]):
            t.face(
                [
                    (a, -0.98, SOLE - 0.001),
                    (b, -0.98, SOLE - 0.001),
                    (b, 0.98, SOLE - 0.001),
                    (a, 0.98, SOLE - 0.001),
                ],
                top,
                (0, 0, 1),
            )
    with t.fine():
        for x in (2.52, 2.8, -2.8):
            t.rivets(
                [(x, y.y, SOLE) for y in spaced((0, -0.92), (0, 0.92), 0.115)],
                (0, 0, 1),
                top.shaded(1.5),
                0.008,
            )
    under = GEAR.shaded(1.1)
    for y in (-0.42, 0.42):
        t.box((-2.8, 2.8), (y - 0.06, y + 0.06), (0.86, 1.08), under)
    for x in (-2.3, *TRUCKS, 0.0, 2.3):
        t.box((x - 0.07, x + 0.07), (-0.96, 0.96), (0.88, 1.08), under)
    for y in (-0.8, 0.8):
        t.box((-2.8, 2.8), (y - 0.03, y + 0.03), (0.95, 1.08), under)
    with t.fine():
        for x, way in ((-HALF + 0.06, -1), (HALF - 0.06, 1)):
            for y in (-0.87, 0.87):
                t.turned(
                    (x, y, 0.95),
                    (x + way, y, 0.95),
                    [(0.0, 0.068), (0.014, 0.068), (0.022, 0.054)],
                    FORGED,
                    20,
                )
                _nut(t, (x + way * 0.02, y, 0.95), (way, 0, 0), FORGED, 0.03)
        with t.both_sides():
            t.bolts(
                [(x.x, 1.0, 0.885) for x in spaced((-2.6, 0), (2.6, 0), 0.52)],
                (0, 1, 0),
                BLACKED.shaded(1.4),
                0.014,
            )
            hose = [(2.55, 0.55, 0.9), (2.62, 0.55, 0.76), (2.8, 0.55, 0.68), (3.0, 0.55, 0.7)]
            t.pipe(curved(hose, 5), 0.036, Paint((38, 36, 36), "matte"), 12, 0.0)
            for a, b in (
                ((2.56, 0.55, 0.885), (2.585, 0.55, 0.83)),
                ((2.93, 0.55, 0.69), (3.0, 0.55, 0.7)),
            ):
                t.tube(a, b, 0.043, BRASS, 14)

    x = -HALF + 0.06
    head = Paint((50, 50, 54), "iron")
    t.box((x - 0.05, x), (-0.24, 0.24), (0.835, 1.035), head, 0.008)
    mouth = [(x - 0.05, 0.12, 0.075), (x - 0.12, 0.125, 0.078), (x - 0.2, 0.16, 0.095)]
    rows = [
        [(a, -b, 0.925 - c), (a, b, 0.925 - c), (a, b, 0.925 + c), (a, -b, 0.925 + c)]
        for a, b, c in mouth
    ]
    t.loft(rows, head)
    a, b, c = mouth[-1]
    t.sheet(
        "front",
        rect(-b, b, 0.925 - c, 0.925 + c, 0.03, 4),
        (a - 0.03, a),
        head,
        [rect(-0.1, 0.1, 0.885, 0.965, 0.02, 3)],
        bevel=0.005,
    )
    t.box((a + 0.02, a + 0.03), (-0.1, 0.1), (0.885, 0.965), SOOT)
    with t.fine():
        t.bolts(
            [(x - 0.05, y, z) for y in (-0.2, 0.2) for z in (0.87, 1.0)], (-1, 0, 0), FORGED, 0.018
        )
        t.tube((a + 0.05, 0, 0.8), (a + 0.05, 0, 1.07), 0.021, FORGED, 12)
        t.pipe(around((a + 0.05, 0, 1.1), (0, 1, 0), 0.032, 14), 0.009, FORGED, 8, 0.0, closed=True)
        link = [
            (
                a + 0.075 - 0.17 * (1 - math.cos(w)) * 0.5 - 0.02,
                0.058 * math.sin(w),
                0.925 - 0.05 * (1 - math.cos(w)) * 0.5,
            )
            for w in (math.tau * i / 20 for i in range(20))
        ]
        t.pipe(link, 0.0145, FORGED, 10, 0.0, closed=True)
        t.links(
            [(a + 0.05, 0.0, 1.07), (x - 0.08, 0.1, 1.0), (x - 0.05, 0.17, 1.03)],
            FORGED,
            0.04,
            0.0045,
        )


def bogies(t: Train, look: Livery) -> None:
    """The two four-wheeled trucks: a flat frame round the wheels, ribbed pedestals, and over the lidded boxes the bent bar
    that shares the load between the axles, with a leaf spring standing on it."""
    iron = look.bogie
    pale = look.bogie.shaded(1.06)
    edge = look.bogie.shaded(0.82)
    disc = Paint((44, 42, 43), "iron")
    for c in TRUCKS:
        for x in (c - AXLES, c + AXLES):

            def dress() -> None:
                with t.fine():
                    for r in (0.15, 0.255):
                        t.turned(
                            (0, 0.098, 0),
                            (0, 9, 0),
                            [(0.0, r + 0.012), (0.007, r), (0.0, r - 0.012)],
                            disc.shaded(1.25),
                            32,
                            caps=False,
                        )

            t.wheels(
                x,
                TENDER_R,
                disc,
                spokes=0,
                tyre=TREAD,
                rim=Paint((126, 122, 116), "iron"),
                boss=0.085,
                sides=48,
                dress=dress,
            )
        with t.moved(c):
            ring = rounded(
                [(-1.04, -0.895), (1.04, -0.895), (1.04, 0.895), (-1.04, 0.895)], 0.05, 4
            )
            t.sheet(
                "top", rect(-1.14, 1.14, -0.998, 0.998), (0.563, 0.607), iron, [ring], bevel=0.004
            )
            t.box((-0.17, 0.17), (-0.88, 0.88), (0.44, 0.6), GEAR)
            t.box((-0.3, 0.3), (-0.6, 0.6), (0.36, 0.62), GEAR.shaded(0.9))
            t.turned(
                (0, 0, 0.6),
                (0, 0, 9),
                [(0.0, 0.2), (0.1, 0.2), (0.12, 0.15), (0.3, 0.15)],
                GEAR,
                20,
            )
            with t.both_sides():
                _truck_side(t, iron, pale, edge)
            with t.fine():
                for s in (-1, 1):
                    t.box((s * 0.155 - 0.025, s * 0.155 + 0.025), (-0.8, 0.8), (0.27, 0.35), GEAR)
                    with t.both_sides():
                        t.box(
                            (s * 0.18, s * 0.225),
                            (0.69, 0.79),
                            (0.2, 0.42),
                            Paint((92, 68, 48), "matte"),
                            0.01,
                        )


def _truck_side(t: Train, iron: Paint, pale: Paint, edge: Paint) -> None:
    """One side of a tender's truck about its middle."""
    for x, s in ((-AXLES, -1), (AXLES, 1), (-AXLES, 1), (AXLES, -1)):
        leg = [
            (0.205, 0.563),
            (0.2, 0.515),
            (0.172, 0.46),
            (0.162, 0.34),
            (0.16, 0.25),
            (0.185, 0.245),
            (0.185, 0.21),
        ]
        leg += [(0.085, 0.21), (0.1, 0.3), (0.1, 0.563)]
        t.sheet(
            "side", [(x + s * a, z) for a, z in leg], (0.925, 0.982), iron, edge=edge, bevel=0.005
        )
        with t.fine():
            t.box(
                (x + s * 0.105 - 0.008, x + s * 0.105 + 0.008),
                (0.982, 0.99),
                (0.25, 0.55),
                pale,
                0.002,
            )
            t.box(tuple(sorted((x + s * 0.12, x + s * 0.155))), (0.86, 0.925), (0.23, 0.563), edge)
        for a in (0.125, 0.225):
            with t.fine():
                t.box(
                    (x + s * a - 0.021, x + s * a + 0.021),
                    (0.925, 0.967),
                    (0.607, 0.638),
                    pale,
                    0.005,
                )
                t.box((x + s * a - 0.028, x + s * a + 0.028), (0.918, 0.974), (0.607, 0.612), edge)
                _nut(t, (x + s * a, 0.946, 0.563), (0, 0, -1), edge, 0.02)
    with t.fine():
        t.box((-0.8, 0.8), (0.93, 0.978), (0.202, 0.222), iron, 0.004, edge)
    for x in (-AXLES, AXLES):
        t.box((x - 0.098, x + 0.098), (0.86, 1.03), (0.262, 0.468), iron, 0.022, pale)
        top, foot = (1.036, 0.505), (1.108, 0.33)
        out = Vector((top[1] - foot[1], foot[0] - top[0])).normalized()

        def on(
            u: float,
            share: float,
            up: float,
            x: float = x,
            top: tuple[float, float] = top,
            foot: tuple[float, float] = foot,
            out: Vector = out,
        ) -> Point:
            y, z = top[0] + (foot[0] - top[0]) * share, top[1] + (foot[1] - top[1]) * share
            return (x + u, y + out.x * up, z + out.y * up)

        def slab(
            u: float, low: float, high: float, a: float, b: float, paint: Paint, on: Callable = on
        ) -> None:
            t.loft(
                [[on(-u, low, h), on(u, low, h), on(u, high, h), on(-u, high, h)] for h in (a, b)],
                paint,
            )

        slab(0.09, 0.0, 1.0, -0.03, 0.0, iron)
        slab(0.084, 0.04, 0.97, 0.0, 0.012, pale)
        with t.fine():
            slab(0.088, 0.0, 0.07, 0.0, 0.02, pale)
            slab(0.07, 0.24, 0.9, 0.012, 0.0165, iron)
            peak = [on(-0.024, 0.56, 0.017), on(0.024, 0.56, 0.017), on(0.0, 0.78, 0.017)]
            tip = on(0.0, 0.635, 0.03)
            for a, b in ((0, 1), (1, 2), (2, 0)):
                t.face([peak[a], peak[b], tip], pale, (0, 1, 0.4))
            slab(0.005, 0.1, 0.22, 0.012, 0.0145, edge.shaded(0.4))
            for s in (-1, 1):
                p, q = on(s * 0.088, 0.5, -0.004), on(s * 0.125, 0.5, -0.004)
                t.turned(
                    p,
                    q,
                    [
                        (0.0, 0.016),
                        (0.02, 0.016),
                        (0.022, 0.021),
                        (0.034, 0.021),
                        (0.042, 0.012),
                        (0.044, 0.0),
                    ],
                    pale,
                    12,
                )
    half = [
        (0.0, 0.434),
        (0.202, 0.436),
        (0.31, 0.468),
        (0.39, 0.53),
        (0.45, 0.551),
        (0.66, 0.551),
        (0.705, 0.512),
        (0.705, 0.47),
    ]
    low = [(0.46, 0.468), (0.39, 0.438), (0.3, 0.384), (0.23, 0.356), (0.15, 0.349), (0.0, 0.349)]
    path = [*curved([*half[:5]], 4), *[Vector(p) for p in half[5:]], *curved(low, 4)]
    bar = [(p.x, p.y) for p in path] + [(-p.x, p.y) for p in reversed(path[1:-1])]
    t.sheet("side", bar, (0.99, 1.016), pale, edge=edge, bevel=0.004)
    with t.fine():
        for s in (-1, 1):
            t.turned(
                (s * 0.34, 1.016, 0.442),
                (s * 0.34, 9, 0.442),
                [(0.0, 0.026), (0.006, 0.026), (0.016, 0.018), (0.02, 0.0)],
                pale,
                16,
            )
            t.box((s * 0.4 - 0.016, s * 0.4 + 0.016), (0.93, 0.99), (0.27, 0.44), edge, 0.004)
            t.box((s * 0.4 - 0.03, s * 0.4 + 0.03), (0.935, 0.985), (0.255, 0.272), edge, 0.003)
    t.spring(0.0, 0.94, 0.445, 0.6, iron, leaves=6, camber=-0.075, width=0.1, leaf=0.0125)
    t.box((-0.036, 0.036), (0.885, 0.995), (0.435, 0.53), pale, 0.006)
    t.turned(
        (0, 0.885, 0.545),
        (0, 9, 0.545),
        [(0.0, 0.034), (0.118, 0.034), (0.124, 0.027), (0.124, 0.0)],
        pale,
        18,
    )
    horn = [
        (0.36, 0.607),
        (0.345, 0.64),
        (0.25, 0.672),
        (0.17, 0.72),
        (0.125, 0.79),
        (0.115, 0.862),
    ]
    horn = [
        *horn,
        *[(-x, z) for x, z in reversed(horn)],
        *[
            (p.x, p.y)
            for p in curved(
                [(-0.2, 0.607), (-0.12, 0.64), (0.0, 0.652), (0.12, 0.64), (0.2, 0.607)], 4
            )
        ],
    ]
    t.sheet("side", horn, (0.8, 0.9), BLACKED, bevel=0.012)
    with t.fine():
        t.box((-0.13, 0.13), (0.78, 0.92), (0.835, 0.865), BLACKED, 0.006)
        t.bolts([(x, 0.9, 0.845) for x in (-0.08, 0.08)], (0, 1, 0), FORGED, 0.013)
        for s in (-1, 1):
            t.links(
                [(s * 1.09, 0.62, 0.615), (s * 1.13, 0.64, 0.7), (s * 1.2, 0.66, 0.85)],
                FORGED,
                0.055,
                0.0065,
            )
            t.pipe(
                around((s * 1.09, 0.62, 0.62), (0, 1, 0), 0.024, 12),
                0.007,
                FORGED,
                6,
                0.0,
                closed=True,
            )


def tender(look: Livery) -> Train:
    t = Train()
    bogies(t, look)
    tender_frame(t)
    tank(t, look)
    livery(t, look)
    cordwood(t)
    t.grime(0.32, 1.1)
    t.drop_hidden(20.0)
    return t


def engine(look: Livery) -> Train:
    t = Train()
    frames(t)
    truck(t, look)
    rods(t, drivers(t))
    valve_gear(t)
    cylinders(t, look)
    boiler(t, look)
    smokebox(t, look)
    stack(t)
    headlight(t, look)
    domes(t, look)
    bell(t, look)
    fittings(t, look)
    boards(t, look)
    front_end(t, look)
    cab(t, look)
    footplate(t)
    t.grime(0.3, 1.1, soot=0.2, chimney=1.46)
    t.drop_hidden(20.0)
    return t


for name, make, look in (
    ("eng_general", engine, KENNESAW),
    ("eng_general_jupiter", engine, JUPITER),
    ("tnd_general", tender, KENNESAW),
    ("tnd_general_jupiter", tender, JUPITER),
):
    if name in REST[1:] or len(REST) < 2:
        make(look).save(name)
