"""The Polish State Railways' Ty2-559, one of the wartime 2-10-0s of 1942, as she stands before the AGH university in Krakow:
gloss black with red wheels in white tyres, with her tub tender.

Shape, sizes and lettering are the old game's drawing's (`KrakowTy2` in `trains.py`), as solid parts. After photographs of her
at the AGH her cab with its leaning sides and its windows cut through, the plates that lift the smoke, the cylinders with their
covers and tail tubes, the rods fluted in red, the front with its big buffers, half white and half red lamps and red ploughs, the
pipes and pumps along her sides, and the tender's plate trucks, ladder, lockers and lamps are drawn anew. x is forward, y to her
left and z up from the rails.
"""

import math
import sys
from itertools import pairwise
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    RUBBER,
    Motion,
    backhead,
    brakes,
    cab_floor,
    cab_side,
    pin_of,
    sand_pipe,
    seat,
)
from old_drawing import Old
from steam_parts import clad_cylinder
from train_kit import COAL, REST, Paint, Point, Train, around, rect, rounded, spaced
from train_parts import heads, leaf_spring, nut, screw_coupling, side

RED = Paint((184, 32, 28), "gloss")
WHITE = Paint((236, 236, 228))
"""Her tyres are painted white, as engines on show are."""
TREAD = Paint((128, 125, 122), "iron")
BLACK = Paint((34, 34, 37), "gloss")
DULL = Paint((44, 44, 47), "matte")
FRAME = Paint((36, 36, 39), "iron")
RIVET = Paint((72, 72, 76))
ROD = Paint((146, 148, 150))
STEEL = Paint((176, 178, 180), "metal")
WORN = Paint((126, 114, 104), "iron")
FORGED = Paint((86, 84, 84), "iron")
FLOOR = Paint((112, 86, 60), "matte")
ROOM = Paint((96, 104, 92), "matte")
CLEAR = Paint((70, 82, 90), "window")
LENS = Paint((236, 238, 236), "glass")
GLASSES = {(66, 78, 102), (44, 52, 68)}

R, THROW, ANGLE = 0.7, 0.33, 60.0
AXLES = (-4.032, -2.354, -0.685, 0.989, 2.661)
CYLINDER = (3.281, 4.333)
AXIS, BARREL, SHELL = 3.093, 0.943, 0.962
BOARD, WIDE = 2.254, 1.39
CAB = (-6.7, -4.66)


def darker(rgb: tuple[int, int, int], look: Paint) -> Paint:
    """The old drawing's paints as they look in the scene's stronger light."""
    if rgb in GLASSES:
        return look.as_("glass")
    if max(rgb) < 72 and max(rgb) - min(rgb) < 12:
        return Paint(tuple(c * 0.82 for c in rgb), look.finish)
    if rgb[0] > 150 and rgb[1] < 60:
        return RED if look.finish != "matte" else RED.as_("matte")
    return look


def motion(t: Train) -> None:
    """The wheels, the rods fluted in red, one guide bar, the valve gear under its red girder, brakes, frames and the leading
    truck."""
    for x in AXLES:
        driven = x == AXLES[2]
        t.wheels(
            x, R, RED, 15, TREAD, WHITE, spoke=(0.066, 0.045), boss=0.15, crank=THROW, angle=ANGLE,
            weight=(110 if driven else 80, 0.22 if driven else 0.13), pin=0.32 if driven else 0.09, sides=52, thick=0.065,
        )  # fmt: skip
    m = Motion(
        AXLES, R, THROW, ANGLE, AXLES[2], (*CYLINDER, 1.1, 0.733, 0.36), 2.76, paint=ROD, ground=RED
    )
    m.coupling(t, 0.052, 0.115, 0.125, y=0.86)
    m.connecting(t, 1.0, 0.065, (0.16, 0.12), (0.16, 0.11))
    m.crossheads(t, 1.05, (1.98, 3.28), 0.2, 0.11, 0.05, single=True, plate=RED, carried=1.94)
    m.walschaerts(
        t, 1.17, (1.04, 1.24), 1.346, tall=0.5, drop=0.32, shaft=(0.96, 1.62), bracket=RED
    )
    for s in (-1, 1):
        turn = m.turn(s)
        pins = [pin_of(x, R, THROW, turn) for x in AXLES]
        with side(t, s):
            for p, q in pairwise(pins):
                _flute(t, p, q, 0.913, 0.15, 0.066)
            _flute(t, pins[2], m.head(s), 1.066, 0.22, 0.09)
    brakes(t, AXLES, R, hung=0.4, pull=0.26, paint=RED)
    for x in (AXLES[4], AXLES[2]):
        sand_pipe(t, x, 1.6, R)
    t.box((-6.8, 6.1), (-0.56, 0.56), (0.45, 1.25), FRAME, 0.01)
    t.box((-4.5, 3.2), (-0.56, 0.56), (1.25, 2.15), FRAME, 0.01)
    t.wheels(5.297, 0.425, RED, 0, TREAD, WHITE, boss=0.12, sides=44, thick=0.06)
    with t.both_sides():
        t.sheet(
            "side",
            [(4.5, 0.5), (5.1, 0.3), (5.5, 0.3), (5.6, 0.62), (5.0, 0.72), (4.5, 0.66)],
            (0.57, 0.61),
            RED,
        )
        t.box((1.3, 3.27), (1.12, 1.24), (1.72, 1.9), RED, 0.012)
        t.box((1.3, 3.27), (1.1, 1.29), (1.89, 1.915), RED, 0.006)
        t.sheet(
            "side",
            [(1.02, 1.3), (1.42, 1.3), (1.42, 1.5), (1.72, 1.74), (1.72, 1.9), (1.02, 1.9)],
            (1.2, 1.225),
            RED,
        )
        for x in [(p + q) / 2 for p, q in pairwise(AXLES)]:
            t.box((x - 0.05, x + 0.05), (0.56, 0.7), (1.05, 1.32), FRAME, 0.01)
            for k in range(6):
                half = 0.6 - 0.07 * k
                t.box(
                    (x - half, x + half),
                    (0.64, 0.74),
                    (1.2 + 0.021 * k, 1.218 + 0.021 * k),
                    FRAME.shaded(1.35 if k % 2 else 0.9),
                )
        with t.fine():
            heads(t, spaced((1.4, 1.24, 1.81), (3.2, 1.24, 1.81), 0.18), (0, 1, 0), RED, 0.015)
            heads(t, [(1.12, 1.225, z) for z in (1.38, 1.5, 1.62, 1.74)], (0, 1, 0), RED, 0.015)


def _flute(t: Train, p: Vector, q: Vector, y: float, clear: float, high: float) -> None:
    """The red bottom of a rod's flute between two pins."""
    way = (q - p).normalized()
    a, b, n = p + way * clear, q - way * clear, Vector((-way.y, way.x)) * high / 2
    t.sheet(
        "side",
        [tuple(a - n), tuple(b - n), tuple(b + n), tuple(a + n)],
        (y - 0.02, y + 0.0015),
        RED,
    )


def cylinders(t: Train) -> None:
    """The cylinders in their black casings, flat outside and round below, with their covers, the tubes for the pistons' tails and
    the stays up to the smokebox."""
    back, front = CYLINDER
    shape = [
        (0.76, 0.357), (0.95, 0.335), (1.12, 0.352), (1.25, 0.42), (1.34, 0.53), (1.386, 0.68), (1.396, 0.82), (1.396, 1.55), (1.37, 1.61),
        (1.31, 1.64), (0.76, 1.64),
    ]  # fmt: skip
    with t.both_sides():
        clad_cylinder(
            t,
            (back, front),
            shape,
            (1.058, 0.733, 0.33),
            (1.058, 1.346, 0.215),
            BLACK,
            BLACK.shaded(1.25),
            14,
        )
        tail = [
            (0.1, 0.17),
            (0.13, 0.15),
            (0.24, 0.15),
            (0.26, 0.11),
            (0.3, 0.1),
            (0.72, 0.1),
            (0.722, 0.098),
        ]
        t.turned((front, 1.058, 0.733), (99, 1.058, 0.733), tail, BLACK, 24, caps=False)
        t.turned(
            (front, 1.058, 0.733),
            (99, 1.058, 0.733),
            [(0.69, 0.1015), (0.725, 0.1015), (0.735, 0.09), (0.735, 0.0)],
            WHITE,
            24,
            caps=False,
        )
        t.turned(
            (front, 1.058, 1.346),
            (99, 1.058, 1.346),
            [(0.1, 0.12), (0.2, 0.12), (0.21, 0.07), (0.3, 0.065), (0.31, 0.0)],
            BLACK.shaded(1.2),
            20,
            caps=False,
        )
        t.box((back + 0.18, front - 0.2), (0.84, 1.25), (1.63, 1.83), BLACK, 0.03)
        t.sheet(
            "side",
            [(3.6, 1.63), (4.06, 1.63), (3.96, 2.5), (3.72, 2.5)],
            (0.95, 0.98),
            BLACK,
            bevel=0.006,
        )
        t.sheet(
            "front",
            [(0.55, 1.63), (0.96, 1.63), (0.96, 2.46), (0.8, 2.5), (0.55, 2.3)],
            (3.9, 3.93),
            BLACK,
        )
        at = 3.807
        ring = lambda k: [
            (at + 0.095 * k * math.cos(q), 1.13 + 0.155 * k * math.sin(q))
            for q in [math.tau * n / 26 for n in range(26)]
        ]
        t.sheet("side", ring(1.0), (1.39, 1.412), BLACK, bevel=0.008)
        t.sheet("side", ring(0.72), (1.41, 1.424), BLACK.shaded(1.15), bevel=0.008)
        for z in (0.9, 1.36):
            t.box((at - 0.022, at + 0.022), (1.39, 1.42), (z - 0.05, z + 0.05), DULL, 0.006)
        with t.fine():
            for x in (back + 0.05, front - 0.05):
                heads(t, spaced((x, 1.396, 0.86), (x, 1.396, 1.52), 0.11), (0, 1, 0), RIVET, 0.0135)
            for x in (back + 0.12, front - 0.12):
                t.turned(
                    (x, 1.06, 0.37),
                    (x, 1.06, 0),
                    [(0, 0.035), (0.08, 0.035), (0.09, 0.02), (0.13, 0.02), (0.13, 0.0)],
                    FORGED,
                    10,
                )
                t.pipe(
                    [(x, 1.06, 0.26), (x + 0.12, 1.1, 0.2), (4.9, 1.1, 0.2)], 0.014, FORGED, 7, 0.04
                )
            wire = [
                (front + 0.09, 1.2, 1.45),
                (front + 0.1, 1.27, 1.3),
                (front + 0.1, 1.22, 1.0),
                (front + 0.12, 1.12, 0.92),
            ]
            t.pipe(wire, 0.009, BLACK.shaded(1.4), 6, 0.06)


def lifters(t: Train) -> None:
    """The plates beside the smokebox that lift the smoke, bent in a little at their edges, on their stays."""
    a, b = 3.63, 6.25
    line = [
        (1.33, 2.86),
        (1.375, 2.92),
        (1.388, 3.0),
        (1.388, 3.5),
        (1.375, 3.62),
        (1.3, 3.75),
        (1.17, 3.9),
    ]
    thick = [(y - 0.014, z) for y, z in line]
    with t.both_sides():
        t.loft([[(x, y, z) for y, z in [*line, *reversed(thick)]] for x in (a, b)], BLACK)
        for x in (3.91, 4.98):
            t.tube((x, 0.9, 3.04), (x, 1.38, 3.04), 0.022, DULL, 9)
            t.tube((x, 0.62, 3.81), (x, 1.24, 3.81), 0.022, DULL, 9)
            t.box((x - 0.025, x + 0.025), (1.355, 1.376), (2.9, 3.6), DULL, 0.005)
        with t.fine():
            spots = [
                (x, 1.388, z)
                for x in (a + 0.06, 3.91, 4.45, 4.98, 5.6, b - 0.06)
                for z in (3.04, 3.48)
            ]
            heads(t, spots, (0, 1, 0), RIVET, 0.016)
            for x in (3.91, 4.98):
                nut(t, (x, 1.388, 3.2), (0, 1, 0), BLACK.shaded(1.5), 0.022)


def boiler(t: Train, old: Old) -> None:
    """Her boiler, smokebox and what stands on and beside them: the old drawing's, with rivets, plugs, more of her pipes, and
    smoother drums under the running boards."""

    def kept(low: Vector, high: Vector) -> bool:
        drum = -2.1 < low.x and high.x < -0.45 and 0.8 < abs(low.y) and low.z > 1.5 and high.z < 2.1
        ledge = low.x > 3.0 and high.z < 2.3 and abs(high.y) > 0.9
        return not drum and not ledge

    old.draw(
        t,
        only={
            "_boiler",
            "_smokebox_front",
            "_mountings",
            "_boards",
            "_rails",
            "_left_side",
            "_right_side",
        },
        where=kept,
        paint=darker,
    )
    old.draw(t, only={"_finest"}, kinds={"lathe"}, paint=darker)
    with t.both_sides():
        for x in (-0.745, -1.82):
            dome = [
                (0.0, 0.232),
                (0.24, 0.232),
                (0.3, 0.2),
                (0.345, 0.14),
                (0.365, 0.07),
                (0.37, 0.0),
            ]
            t.turned((x, 0.87, 1.79), (x, 9, 1.79), dome, RED, 32, caps=False)
            for z in (1.57, 2.01):
                t.box(
                    (x - 0.05, x + 0.05),
                    (0.9, 0.95),
                    (z - 0.03, 2.2 if z > 1.8 else z + 0.03),
                    DULL,
                )
        t.box((3.155, 3.9), (1.0, 1.345), (BOARD - 0.07, BOARD - 0.005), DULL, 0.008)
        step = (
            [(3.8, 0.985)]
            + [
                (3.88 + 0.18 * math.cos(q), 1.167 + 0.182 * math.sin(q))
                for q in [math.pi * (k / 10 - 0.5) for k in range(11)]
            ]
            + [(3.8, 1.35)]
        )
        t.sheet("top", step, (BOARD - 0.11, BOARD + 0.02), RED, bevel=0.008)
        for x in (-4.1, -2.9, -1.3, 0.2, 1.7, 2.9):
            t.sheet(
                "front",
                [(0.62, 1.95), (0.66, 1.95), (1.34, 2.15), (1.34, 2.19), (0.62, 2.19)],
                (x - 0.012, x + 0.012),
                DULL,
            )
        with t.fine():
            heads(
                t,
                spaced((-4.5, WIDE, BOARD - 0.05), (3.1, WIDE, BOARD - 0.05), 0.24),
                (0, 1, 0),
                RED,
                0.013,
            )
    with t.fine():
        for k in range(5):
            z = 2.44 + 0.062 * k
            loop = [
                (-1.0, -1.0, z),
                (0.9, -1.0, z),
                (1.02, -0.99, z + 0.03),
                (1.02, -0.93, z + 0.16),
            ]
            t.pipe(loop, 0.017, STEEL.shaded(0.62), 7, 0.05)
        for x in (-0.85, 0.75):
            t.box((x - 0.02, x + 0.02), (-1.03, -0.97), (2.4, 2.74), DULL, 0.004)
    _pump(t)


def _pump(t: Train) -> None:
    """The feed pump and the lubricator on the running board on her right, before the cab, with their red wheels."""
    x, y, z = -3.95, -1.12, BOARD
    t.box((x - 0.4, x + 0.4), (y - 0.13, y + 0.13), (z, z + 0.05), DULL, 0.01)
    line = [
        (0.0, 0.0),
        (0.0, 0.1),
        (0.03, 0.12),
        (0.3, 0.12),
        (0.31, 0.06),
        (0.42, 0.06),
        (0.43, 0.1),
        (0.72, 0.1),
        (0.75, 0.07),
        (0.75, 0.0),
    ]
    t.turned((x - 0.38, y, z + 0.17), (99, y, z + 0.17), line, DULL.as_("iron"), 22, caps=False)
    t.pipe(
        [
            (x - 0.2, y, z + 0.28),
            (x - 0.2, y + 0.08, z + 0.5),
            (x + 0.5, y + 0.2, z + 0.62),
            (x + 1.4, y + 0.2, z + 0.62),
        ],
        0.027,
        DULL.shaded(1.3),
        9,
        0.1,
    )
    with t.fine():
        for u in (x - 0.05, x + 0.28):
            t.handwheel((u, y - 0.17, z + 0.2), (0, -1, 0), 0.07, RED, 4)
            t.tube((u, y - 0.1, z + 0.2), (u, y - 0.17, z + 0.2), 0.012, STEEL, 7)
        for p in around((x - 0.08, y, z + 0.17), (1, 0, 0), 0.105, 8):
            nut(t, p, (1, 0, 0), DULL.shaded(1.6), 0.014)


def _slant(p: Vector) -> Point:
    """The cab's sides lean in over the sill."""
    if p.z <= 2.698:
        return (p.x, p.y, p.z)
    return (p.x, p.y - math.copysign(0.148 * (p.z - 2.698), p.y), p.z)


def cab(t: Train) -> None:
    """The closed cab: its sides leaning in over the sill with two panes in each, windows in its front, red rails by the doors, the
    plates with her number, the roof with its vents, and what stands inside."""
    a, b = CAB
    panes = [rounded(rect(p, q, 2.84, 3.6), 0.05, 3) for p, q in ((-5.58, -4.84), (-6.42, -5.66))]
    with t.both_sides(), t.bent(_slant):
        for lo, hi, holes in ((1.68, 2.698, []), (2.698, 3.74, panes)):
            cab_side(t, rect(a, b, lo, hi), WIDE, BLACK, ROOM, holes, DULL, CLEAR, rim=0.04)
        with t.fine():
            for p, q in ((-5.58, -4.84), (-6.42, -5.66)):
                for u in (p + 0.12, q - 0.12):
                    for z in (2.88, 3.56):
                        t.box(
                            (u - 0.05, u + 0.05),
                            (WIDE - 0.012, WIDE + 0.012),
                            (z - 0.012, z + 0.012),
                            DULL.shaded(1.5),
                            0.003,
                        )
            for x in (a + 0.05, b - 0.05):
                heads(t, spaced((x, WIDE, 1.76), (x, WIDE, 2.62), 0.12), (0, 1, 0), RIVET, 0.0135)
                heads(t, spaced((x, WIDE, 2.8), (x, WIDE, 3.66), 0.12), (0, 1, 0), RIVET, 0.0135)
    with t.both_sides():
        t.box((a, b), (WIDE - 0.01, WIDE + 0.022), (2.67, 2.71), RED, 0.006)
        t.box((a, b), (WIDE - 0.02, WIDE + 0.012), (1.66, 1.7), BLACK, 0.006)
        door = rect(-6.95, -6.71, 1.68, 3.66)
        t.sheet("side", door, (1.28, 1.31), BLACK, [rect(-6.91, -6.75, 2.92, 3.4, 0.03, 3)])
        t.sheet("side", rect(-6.91, -6.75, 2.92, 3.4), (1.29, 1.294), CLEAR)
        for x in (-6.97, -6.66):
            t.pipe(
                [(x, 1.4, 1.72), (x, 1.45, 1.76), (x, 1.45, 3.0), (x, 1.4, 3.04)],
                0.021,
                RED,
                9,
                0.03,
            )
            for z in (1.76, 3.0):
                t.ball((x, 1.45, z), 0.034, RED, 10)
        t.box((-6.44, -4.17), (1.3, 1.412), (1.57, 1.65), RED, 0.008)
        t.box((-6.44, -4.17), (1.15, 1.412), (1.29, 1.36), RED, 0.008)
        t.box((-6.44, -6.38), (1.3, 1.412), (1.3, 1.6), RED, 0.008)
        t.box((-6.4, -4.2), (1.12, 1.18), (1.3, 1.62), BLACK)
        for z in (0.44, 0.75, 1.06, 1.37):
            t.box((-6.91, -6.48), (1.1, 1.37), (z - 0.015, z + 0.015), DULL, 0.005)
            t.box((-6.91, -6.48), (1.36, 1.375), (z - 0.02, z + 0.02), WHITE, 0.004)
        for x in (-6.89, -6.5):
            t.box((x - 0.012, x + 0.012), (1.28, 1.33), (0.42, 1.68), DULL)
        t.pipe(
            [(-4.6, 1.39, 2.5), (-4.55, 1.42, 2.54), (-4.55, 1.42, 2.88), (-4.62, 1.36, 2.92)],
            0.019,
            RED,
            8,
            0.04,
        )
        for low, high, half in ((2.39, 2.6, 0.1), (2.18, 2.345, 0.13), (2.0, 2.165, 0.13)):
            t.box(
                (-5.52 - half, -5.52 + half),
                (WIDE - 0.005, WIDE + 0.012),
                (low, high),
                WHITE.shaded(0.9),
                0.004,
            )
            t.box(
                (-5.52 - half + 0.012, -5.52 + half - 0.012),
                (WIDE, WIDE + 0.0135),
                (low + 0.012, high - 0.012),
                BLACK,
            )
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        for words, z, high in (("PKP", 2.495, 0.075), ("Ty2", 2.262, 0.1), ("559", 2.082, 0.1)):
            t.lettering(
                words, name, s * (WIDE + 0.0135), (-5.52, z), high, WHITE, "gill", bold=0.03
            )
    turns = [math.pi * k / 26 for k in range(27)]
    sign = lambda c: 1 if c >= 0 else -1
    arch = lambda w, high: [
        (
            sign(math.cos(q)) * w * abs(math.cos(q)) ** 0.78,
            3.68 + (high - 3.68) * abs(math.sin(q)) ** 0.78,
        )
        for q in turns
    ]
    outer, inner = arch(1.33, 4.24), arch(1.28, 4.2)
    t.loft(
        [[(x, v, z) for v, z in [*outer, *reversed(inner)]] for x in (-7.05, -6.2, -5.4, -4.5)],
        DULL,
    )
    front = [
        (WIDE, 1.68),
        (WIDE, 2.698),
        *[(v * 0.985, z - 0.02) for v, z in arch(1.26, 4.22)],
        (-WIDE, 2.698),
        (-WIDE, 1.68),
    ]
    eyes = [rounded(rect(*sorted((s * 0.99, s * 1.19)), 3.02, 3.56), 0.03, 3) for s in (1, -1)]
    t.sheet("front", front, (b - 0.03, b), BLACK, eyes)
    for shape in eyes:
        mu = sum(u for u, _ in shape) / len(shape)
        inner_ = [(mu + (u - mu) * 0.8, 3.29 + (v - 3.29) * 0.92) for u, v in shape]
        t.sheet("front", shape, (b - 0.02, b + 0.012), WHITE.shaded(0.72), [inner_])
        t.sheet("front", inner_, (b - 0.012, b - 0.008), CLEAR)
    t.box((-6.5, -5.05), (-0.41, 0.41), (4.2, 4.33), DULL, 0.02)
    for x in (-6.26, -5.78, -5.3):
        t.box((x - 0.23, x + 0.23), (-0.45, 0.45), (4.33, 4.35), DULL.shaded(1.15), 0.006)
    with t.fine():
        for x in (-6.98, -5.95, -4.98, -4.56):
            heads(t, [(x, v, z + 0.001) for v, z in outer[2:-2]], (0, 0, 1), RIVET, 0.0135)
        t.pipe([(-7.03, v, z + 0.012) for v, z in outer], 0.012, BLACK, 6, 0)
    cab_floor(t, (-6.98, -4.75), 1.3, 1.66, FLOOR)
    backhead(t, -5.2, 2.95, 0.98, 1.66, driver=-1)
    for y in (-1.1, 1.1):
        seat(t, -6.1, y, 1.66, 0.55)


def _lamp(t: Train, x: float, y: float, z: float, way: int, tail: bool) -> None:
    """One of her big electric lamps, its rim white above and red below."""
    body = [(-0.33, 0.0), (-0.33, 0.12), (-0.29, 0.185), (-0.2, 0.203), (-0.02, 0.203)]
    t.turned((x, y, z), (x + way, y, z), body, BLACK, 32, caps=False)
    for start, paint in ((0.0, WHITE), (180.0, RED)):
        rim = [
            (-0.03, 0.203),
            (-0.03, 0.23),
            (0.03, 0.23),
            (0.04, 0.215),
            (0.036, 0.186),
            (0.0, 0.18),
        ]
        t.turned(
            (x, y, z), (x + way, y, z), rim, paint, 20, caps=False, start=start - 90.0, sweep=180.0
        )
    t.turned(
        (x, y, z),
        (x + way, y, z),
        [(-0.15, 0.0), (-0.12, 0.09), (-0.03, 0.17), (0.0, 0.182)][::-1],
        STEEL,
        28,
        caps=False,
    )
    t.turned(
        (x, y, z),
        (x + way, y, z),
        [(0.004, 0.182), (0.022, 0.1), (0.028, 0.0)],
        CLEAR,
        28,
        caps=False,
    )
    t.ball((x - way * 0.04, y, z + 0.02), 0.035, LENS, 10)
    if tail:
        t.ball((x + way * 0.0, y, z - 0.09), 0.045, Paint((210, 40, 30), "glass"), 12)
    t.box(
        (min(x - way * 0.28, x - way * 0.1), max(x - way * 0.28, x - way * 0.1)),
        (y - 0.09, y + 0.09),
        (z - 0.36, z - 0.18),
        BLACK,
        0.01,
    )


def _ends(t: Train, x: float, way: int) -> None:
    """A red beam's big buffers, white posts and steps, and between them the coupling and the hoses with their red taps."""
    for s in (1, -1):
        y = s * 0.83
        t.box(
            (min(x, x + way * 0.02), max(x, x + way * 0.02)),
            (y - 0.2, y + 0.2),
            (0.87, 1.25),
            DULL,
            0.006,
        )
        stock = [
            (0.0, 0.17),
            (0.02, 0.17),
            (0.03, 0.15),
            (0.42, 0.145),
            (0.42, 0.158),
            (0.46, 0.158),
            (0.46, 0.115),
        ]
        t.turned((x + way * 0.02, y, 1.06), (x + way * 99, y, 1.06), stock, BLACK, 28, caps=False)
        t.turned(
            (x + way * 0.02, y, 1.06),
            (x + way * 99, y, 1.06),
            [(0.44, 0.112), (0.68, 0.112), (0.69, 0.18)],
            WORN.shaded(1.2),
            24,
            caps=False,
        )
        head = [
            (0.68, 0.24),
            (0.685, 0.262),
            (0.705, 0.262),
            (0.722, 0.2),
            (0.73, 0.1),
            (0.732, 0.0),
        ]
        t.turned((x + way * 0.02, y, 1.06), (x + way * 99, y, 1.06), head, WORN, 36, caps=False)
        t.turned(
            (x + way * 0.02, y, 1.06),
            (x + way * 99, y, 1.06),
            [(0.684, 0.26), (0.68, 0.24), (0.68, 0.1)][::-1],
            DULL,
            28,
            caps=False,
        )
        with t.fine():
            for u in (y - 0.165, y + 0.165):
                for z in (0.91, 1.21):
                    nut(t, (x + way * 0.02, u, z), (way, 0, 0), STEEL.shaded(0.7), 0.026)
            grip = [
                (x - way * 0.03, s * 0.68, 0.84),
                (x + way * 0.03, s * 0.68, 0.67),
                (x + way * 0.03, s * 1.22, 0.67),
                (x - way * 0.03, s * 1.22, 0.84),
            ]
            t.pipe(grip, 0.017, WHITE, 8, 0.04)
        for u, r in ((s * 0.3, 0.033),):
            path = [
                (x + way * 0.05, u, 0.97),
                (x + way * 0.17, u, 0.9),
                (x + way * 0.19, u * 0.92, 0.7),
                (x + way * 0.15, u * 0.7, 0.5),
                (x + way * 0.1, u * 0.5, 0.46),
            ]
            t.pipe(path, r, RUBBER, 11, 0.09)
            t.turned(
                path[-1], (x + way * 0.0, u * 0.42, 0.47), [(0.0, 0.05), (0.08, 0.05)], RED, 12
            )
            t.box(
                (min(x, x + way * 0.1), max(x, x + way * 0.1)),
                (u - 0.045, u + 0.045),
                (0.92, 1.02),
                RED,
                0.012,
            )
            t.tube((x + way * 0.05, u, 1.0), (x + way * 0.05, u, 1.12), 0.016, RED, 7)
    screw_coupling(t, x + way * 0.02, 1.06, way, FORGED, STEEL)


def front(t: Train) -> None:
    """The deck over the leading wheels, the red beam with all that hangs on it, the lamps and the ploughs."""
    t.box((4.4, 6.22), (-1.23, 1.23), (1.23, 1.3), DULL, 0.01)
    t.box((4.4, 6.2), (-0.62, 0.62), (0.9, 1.24), BLACK, 0.01)
    t.sheet("front", [(-0.78, 1.3), (0.78, 1.3), (0.56, 2.26), (-0.56, 2.26)], (4.9, 4.93), BLACK)
    t.loft(
        [
            [(5.13, -0.78, 1.3), (5.13, 0.78, 1.3), (5.13, 0.62, 2.2), (5.13, -0.62, 2.2)],
            [(6.08, -0.6, 1.3), (6.08, 0.6, 1.3), (5.5, 0.55, 2.2), (5.5, -0.55, 2.2)],
        ],
        BLACK,
    )
    t.box((6.22, 6.39), (-1.33, 1.33), (0.83, 1.3), RED, 0.012)
    with t.both_sides():
        t.box((5.95, 6.24), (1.28, 1.335), (0.83, 1.3), RED, 0.012)
        t.box((4.45, 6.2), (0.6, 0.64), (0.55, 1.24), BLACK)
        guard = [
            (5.297 + 0.56 * math.cos(q), 0.46 + 0.5 * math.sin(q))
            for q in [math.pi * (0.12 + 0.76 * k / 12) for k in range(13)]
        ]
        t.loft(
            [
                [(x, y, z) for y in (0.66, 1.1)] + [(x, y, z - 0.015) for y in (1.1, 0.66)]
                for x, z in guard
            ],
            BLACK,
        )
        for z in (1.02, 1.12):
            with t.fine():
                heads(t, spaced((4.6, 0.64, z), (6.1, 0.64, z), 0.14), (0, 1, 0), RIVET, 0.016)
        rows = []
        for k in range(9):
            u = k / 8
            x, y = 6.26 - 0.62 * u**1.3, 0.42 + 0.92 * u
            row = []
            for n in range(6):
                q = n / 5
                lean = 0.13 * (1 - math.sin(math.pi * (0.15 + 0.6 * q)))
                low = 0.11 + 0.05 * u
                row.append((x + lean + 0.02, y - lean * 0.3, low + (0.47 - low) * q))
            rows.append([*row, *[(px - 0.016, py - 0.01, pz) for px, py, pz in reversed(row)]])
        t.loft(rows, RED)
        t.pipe([(6.05, 1.12, 0.84), (6.0, 1.12, 0.56)], 0.024, BLACK, 8, 0)
        t.box((5.93, 6.22), (1.02, 1.3), (0.535, 0.56), DULL, 0.005)
        t.box((5.92, 6.23), (1.01, 1.31), (0.555, 0.57), WHITE, 0.004)
        t.tube((6.0, 0.7, 0.45), (6.05, 0.7, 0.85), 0.024, BLACK, 8)
        t.turned(
            (6.29, 1.27, 1.3),
            (6.29, 1.27, 9),
            [
                (0.0, 0.022),
                (0.66, 0.022),
                (0.665, 0.03),
                (0.7, 0.042),
                (0.74, 0.04),
                (0.77, 0.02),
                (0.775, 0.0),
            ],
            WHITE,
            14,
            caps=False,
        )
        t.box((6.1, 6.26), (0.94, 1.08), (1.3, 1.42), RED, 0.01)
    for s in (1, -1):
        _lamp(t, 6.24, s * 0.845, 1.67, 1, False)
        t.box((5.94, 6.16), (s * 0.845 - 0.13, s * 0.845 + 0.13), (1.29, 1.36), BLACK, 0.008)
    t.lettering("Ty2", "front", 6.39, (-0.31, 1.12), 0.12, WHITE, "gill", bold=0.02)
    t.lettering("559", "front", 6.39, (0.31, 1.12), 0.12, WHITE, "gill", bold=0.02)
    _ends(t, 6.39, 1)


def engine() -> Train:
    """Ty2-559 without her tender."""
    t, old = Train(), Old("eng_ty2")
    boiler(t, old)
    lifters(t)
    cylinders(t)
    motion(t)
    cab(t)
    front(t)
    t.grime(0.18, 0.9, soot=0.05, chimney=4.107)
    t.drop_hidden(20.0)
    return t


WHEELS = (3.431, 1.502, -0.52, -2.448)


def trucks(t: Train) -> None:
    """The tender's two trucks: a plate each side, arched over the axleboxes, with a spring over each box."""
    for x in WHEELS:
        t.wheels(x, 0.47, FRAME.shaded(1.3), 0, TREAD, WHITE, sides=44, boss=0.12, thick=0.06)
    with t.both_sides():
        for c in (2.4665, -1.484):
            line = [(-1.52, 0.6)]
            for a in (-0.9645, 0.9645):
                line += [(a - 0.42, 0.52), (a - 0.3, 0.27), (a + 0.3, 0.27), (a + 0.42, 0.52)]
            line += [(1.52, 0.6), (1.55, 0.84)]
            for a in (0.9645, -0.9645):
                line += [
                    (a + 0.5, 0.96),
                    (a + 0.36, 1.1),
                    (a + 0.14, 1.18),
                    (a - 0.14, 1.18),
                    (a - 0.36, 1.1),
                    (a - 0.5, 0.96),
                ]
            line += [(-1.55, 0.84)]
            gap = rounded(rect(-0.2, 0.2, 0.6, 0.9), 0.07, 4)
            spots = [
                [
                    (a + 0.055 * math.cos(q), 0.78 + 0.055 * math.sin(q))
                    for q in [math.tau * n / 12 for n in range(12)]
                ]
                for a in (-0.36, 0.36)
            ]
            t.sheet(
                "side",
                [(c + u, v) for u, v in line],
                (1.0, 1.03),
                FRAME,
                [[(c + u, v) for u, v in h] for h in (gap, *spots)],
                bevel=0.005,
            )
            for a in (c - 0.9645, c + 0.9645):
                leaf_spring(t, a, (1.05, 1.14), 0.97, 0.48, (0.68, 0.94), FRAME, leaves=8, bends=8)
                t.box((a - 0.17, a + 0.17), (1.02, 1.12), (0.3, 0.66), FRAME.shaded(1.15), 0.015)
                cap = [(0.0, 0.14), (0.06, 0.14), (0.09, 0.12), (0.11, 0.07), (0.115, 0.0)]
                t.turned((a, 1.12, 0.47), (a, 9, 0.47), cap, FRAME.shaded(1.3), 24, caps=False)
                with t.fine():
                    for p in around((a, 1.15, 0.47), (0, 1, 0), 0.165, 4, 45.0):
                        nut(t, p, (0, 1, 0), FRAME.shaded(1.6), 0.018)
                    for z in (0.4, 0.5, 0.6):
                        t.box(
                            (a + 0.18, a + 0.36),
                            (1.03, 1.06),
                            (z - 0.008, z + 0.008),
                            FRAME.shaded(1.4),
                        )
                    for u in (-0.2, 0.0, 0.2):
                        t.sheet(
                            "front",
                            [(1.03, 1.06), (1.08, 1.06), (1.03, 1.14)],
                            (a + u - 0.006, a + u + 0.006),
                            FRAME.shaded(1.3),
                        )
                for u in (-0.52, 0.52):
                    t.box(
                        (a + u - 0.035, a + u + 0.035),
                        (1.03, 1.15),
                        (0.9, 1.03),
                        FRAME.shaded(1.2),
                        0.008,
                    )
        t.pipe(
            [(-3.0, 1.2, 1.36), (0.6, 1.27, 1.5), (2.3, 1.27, 1.5), (3.9, 1.2, 1.32)],
            0.024,
            BLACK.shaded(1.5),
            9,
            0.2,
        )
        t.pipe(
            [
                (-3.05, 1.14, 1.0),
                (-2.95, 1.17, 1.24),
                (-2.6, 1.2, 1.31),
                (1.7, 1.21, 1.36),
                (3.95, 1.1, 1.1),
            ],
            0.026,
            BLACK.shaded(1.3),
            9,
            0.14,
        )
    brakes(t, WHEELS, 0.47, hung=0.35, pull=0.24, paint=RED)
    t.box((-3.6, 3.85), (-0.56, 0.56), (0.45, 1.24), FRAME, 0.01)


def rear(t: Train) -> None:
    """The lockers across the tender's back with their doors, the lamps on them, the beam, and the ladder on her left."""
    x = -3.72
    t.box((x, -3.2), (-1.19, 1.19), (1.23, 2.15), BLACK, 0.02)
    t.box((x - 0.03, -3.2), (-1.22, 1.22), (2.14, 2.17), BLACK, 0.008)
    t.box((-3.87, x), (-1.3, 1.3), (0.83, 1.3), RED, 0.012)
    with t.fine():
        for y in (-0.6, 0.0, 0.6):
            t.box((x - 0.004, x), (y - 0.006, y + 0.006), (1.32, 2.12), Paint((12, 12, 13)))
        for y in (-0.6, 0.0, 0.6):
            for z in (1.48, 1.96):
                t.box(
                    (x - 0.018, x),
                    (y - 0.055, y + 0.055),
                    (z - 0.03, z + 0.03),
                    DULL.shaded(1.4),
                    0.004,
                )
                t.tube((x - 0.018, y, z - 0.035), (x - 0.018, y, z + 0.035), 0.011, DULL, 7)
        for y in (0.42, -0.42):
            t.pipe(
                [(x, y, 1.6), (x - 0.05, y, 1.61), (x - 0.05, y, 1.81), (x, y, 1.82)],
                0.013,
                WHITE,
                8,
                0.02,
            )
        for y in (1.0, -1.0):
            t.pipe(
                [(x - 0.03, y, 1.82), (x - 0.04, y - 0.3, 1.5), (x - 0.04, y - 0.42, 1.5)],
                0.013,
                BLACK,
                7,
                0.02,
            )
            t.tube((x - 0.04, y - 0.42, 1.5), (x - 0.04, y - 0.56, 1.5), 0.016, WHITE, 8)
    for s in (1, -1):
        t.box((x - 0.12, x), (s * 1.0 - 0.055, s * 1.0 + 0.055), (1.9, 2.0), BLACK, 0.008)
        t.box((x - 0.135, x - 0.115), (s * 1.0 - 0.055, s * 1.0 + 0.055), (1.9, 2.0), RED, 0.004)
        _lamp(t, x - 0.02, s * 0.83, 2.41, -1, True)
        t.box((x - 0.2, x + 0.1), (s * 1.18 - 0.14, s * 1.18 + 0.14), (0.43, 0.455), WHITE, 0.004)
        t.tube((x - 0.05, s * 1.13, 0.45), (x - 0.05, s * 1.13, 0.86), 0.022, BLACK, 8)
        t.pipe(
            [
                (x + 0.1, s * 1.2, 2.17),
                (x + 0.1, s * 1.2, 2.86),
                (x - 0.12, s * 1.2, 2.98),
                (x - 0.42, s * 1.2, 2.98),
            ],
            0.022,
            BLACK,
            8,
            0.05,
        )
    for u in (-3.42, -3.1):
        t.tube((u, 1.42, 0.98), (u, 1.42, 3.06), 0.022, WHITE, 9)
    for k in range(6):
        t.tube((-3.42, 1.42, 1.16 + 0.34 * k), (-3.1, 1.42, 1.16 + 0.34 * k), 0.016, WHITE, 8)
    for z in (1.6, 2.7):
        t.tube((-3.1, 1.3, z), (-3.1, 1.42, z), 0.018, BLACK, 7)
    t.pipe(
        [
            (-3.3, -1.4, 1.35),
            (-3.3, -1.42, 1.4),
            (-3.3, -1.42, 3.0),
            (-3.24, -1.36, 3.08),
            (-3.12, -1.3, 3.05),
            (-3.1, -1.3, 2.92),
        ],
        0.021,
        WHITE,
        9,
        0.05,
    )
    _ends(t, -3.87, -1)


def tender() -> Train:
    """Her tub-shaped tender on two trucks."""
    t, old = Train(), Old("tnd_ty2")
    old.draw(t, only={"_tub", "_lids", "_bunker", "_stays", "_hung"}, made={"_heap"}, paint=darker)
    trucks(t)
    rear(t)
    with t.fine(), t.both_sides():
        heads(t, spaced((-3.1, 1.39, 2.84), (3.9, 1.39, 2.84), 0.14), (0, 1, 0), RIVET, 0.013)
        for x in (-1.44, 2.155):
            for u in (-0.05, 0.05):
                heads(
                    t,
                    spaced((x + u, 1.392, 2.0), (x + u, 1.392, 2.78), 0.12),
                    (0, 1, 0),
                    RIVET,
                    0.013,
                )

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 1.6) / 2.5) ** 2)
        return 3.88 + 0.52 * along**0.6 * max(0.0, 1 - (y / 0.98) ** 2) ** 0.7

    t.coal((-0.88, 3.86), (-0.84, 0.84), heap, 52, (0.07, 0.15), COAL)
    t.grime(0.18, 0.9)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_ty2", engine), ("tnd_ty2", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
