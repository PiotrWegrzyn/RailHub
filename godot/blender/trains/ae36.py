"""The Swiss Federal Railways' Ae 3/6 II No. 10439 of 1921, a rod-driven electric in brown: three coupled axles moved by two
motors through a triangle of rods, with a truck of two axles behind and one axle ahead.

A first pass: shape, colours and lettering are the old game's drawing's (`Ae36` in `trains.py`), as solid parts and stretched
to her true 14.09 m. The wheels and rods, the frames, springs, brakes and pantographs are drawn anew. x is forward, y to her
left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import ROD, axlebox, brakes, diamond, sand_pipe
from old_drawing import Old
from train_kit import REST, Paint, Train, arc
from train_parts import cup, leaf_spring, nut, side

GREY = Paint((84, 82, 80))
FRAME = Paint((44, 44, 47), "iron")
RIM = Paint((214, 212, 206))
"""The white edge of her tyres."""
TREAD = Paint((140, 137, 134), "iron")
WEIGHT = Paint((176, 176, 179))
SHAFT = Paint((112, 112, 115), "iron")
PAN = Paint((104, 110, 116))
PORCELAIN = Paint((70, 112, 90), "gloss")

LONG = 1.049
DRIVERS = tuple(x * LONG for x in (-1.312, 0.95, 3.241))
CARRIED = tuple(x * LONG for x in (-5.037, -3.06, 5.056))
SHAFTS = tuple(x * LONG for x in (-0.18, 2.095))
R, HIGH = 0.805, 0.985
OFF = {-1: (-0.245, 0.18), 1: (0.18, 0.245)}
"""Where the crank pins stand from their shafts' middles on the right and on the left."""


def _wheels(t: Train) -> None:
    for x in DRIVERS:
        t.wheels(
            x, R, GREY, 16, TREAD, RIM, spoke=(0.066, 0.05), boss=0.17, crank=0.304, angle=143.7, left=-90.0,
            weight=(80, 0.18), pin=0.14, sides=64, thick=0.065,
        )  # fmt: skip
    for x in CARRIED:
        t.wheels(
            x, 0.475, GREY, 10, TREAD, RIM, spoke=(0.06, 0.045), boss=0.11, sides=44, thick=0.05
        )


def _rods(t: Train) -> None:
    """On each side the motors' two shafts, their cranks with round weights, and the triangle of rods between their pins, in
    whose slot the middle wheel's pin slides, so that the wheels are free on their springs."""
    for s in (-1, 1):
        du, dv = OFF[s]
        with side(t, s):
            for x in SHAFTS:
                t.turned((x, 0.6, HIGH), (x, 9, HIGH), [(0.0, 0.12), (0.25, 0.12)], SHAFT, 20)
                line = [(0.0, 0.0), (0.0, 0.5), (0.07, 0.5), (0.078, 0.47), (0.078, 0.0)]
                t.turned((x, 0.84, HIGH), (x, 9, HIGH), line, WEIGHT, 44, caps=False)
                ring = [(0.0, 0.22), (0.02, 0.22), (0.026, 0.15), (0.05, 0.14), (0.05, 0.0)]
                t.turned((x, 0.918, HIGH), (x, 9, HIGH), ring, SHAFT, 28, caps=False)
                t.tube((x + du, 0.9, HIGH + dv), (x + du, 1.06, HIGH + dv), 0.06, ROD, 16)
            y0, y1 = 0.965, 1.02
            a, b, m = SHAFTS[0] + du, SHAFTS[1] + du, DRIVERS[1] + du
            top, low = HIGH + dv, R + dv
            frame = [
                *arc(a, top, 0.11, 60, 250, 8),
                (m - 0.17, low - 0.2),
                (m + 0.17, low - 0.2),
                *arc(b, top, 0.11, -70, 120, 8),
            ]
            left = [(a + 0.26, top - 0.02), (m - 0.17, low - 0.05), (m - 0.17, top - 0.02)]
            right = [(m + 0.17, low - 0.05), (b - 0.26, top - 0.02), (m + 0.17, top - 0.02)]
            with t.faint(SHAFT, 0.4):
                t.sheet("side", frame, (y0, y1), ROD, [left, right], bevel=0.006)
            with t.fine():
                t.box(
                    (m - 0.1, m + 0.1),
                    (y1 - 0.01, y1 + 0.012),
                    (low - 0.15, low + 0.15),
                    SHAFT,
                    0.006,
                )
            for u, v in ((a, top), (b, top), (m, low)):
                line = [(0.0, 0.0), (0.0, 0.085), (0.03, 0.085), (0.036, 0.05), (0.036, 0.0)]
                t.turned((u, y1, v), (u, 9, v), line, ROD, 22, caps=False)
                nut(t, (u, y1 + 0.036, v), (0, 1, 0), ROD, 0.024)
                cup(t, (u, (y0 + y1) / 2, v + 0.1), 0.8)
            for p, q in ((DRIVERS[0] + du, m), (m, DRIVERS[2] + du)):
                with t.faint(SHAFT, 0.4):
                    t.box(
                        (min(p, q), max(p, q)), (0.895, 0.945), (low - 0.05, low + 0.05), ROD, 0.006
                    )
                with t.fine():
                    t.box(
                        (min(p, q) + 0.2, max(p, q) - 0.2),
                        (0.94, 0.947),
                        (low - 0.022, low + 0.022),
                        SHAFT,
                    )
            for u in (DRIVERS[0] + du, DRIVERS[2] + du):
                line = [
                    (0.0, 0.0),
                    (0.0, 0.12),
                    (0.075, 0.12),
                    (0.082, 0.09),
                    (0.09, 0.05),
                    (0.09, 0.0),
                ]
                t.turned((u, 0.885, low), (u, 9, low), line, ROD, 24, caps=False)
                cup(t, (u, 0.92, low + 0.118), 0.8)


def _under(t: Train) -> None:
    t.box((-5.85, 5.85), (-0.52, 0.52), (0.52, 1.4), FRAME, 0.012)
    brakes(t, DRIVERS, R, hung=0.42, pull=0.3)
    for x in (DRIVERS[0], DRIVERS[2]):
        sand_pipe(t, x, 1.4, R, 1 if x > 0 else -1)
    with t.both_sides():
        t.box((CARRIED[0] - 0.3, CARRIED[1] + 0.3), (0.86, 0.91), (0.6, 0.78), FRAME, 0.012)
        for x in CARRIED:
            axlebox(t, x, 0.475, (0.82, 0.98), 0.26, 0.28, FRAME)
        leaf_spring(
            t, (CARRIED[0] + CARRIED[1]) / 2, (0.92, 1.0), 0.78, 0.62, (0.5, 0.72), FRAME, leaves=9
        )
        leaf_spring(t, CARRIED[2], (0.86, 0.94), 0.95, 0.5, (0.64, 0.86), FRAME, leaves=8)


def engine() -> Train:
    """No. 10439, her front pantograph up."""
    t, old = Train(), Old("eng_ae36", (LONG, 1.0, 1.0))
    old.draw(t, skip={"_running_gear", "_rods", "_weights"}, made={"_diamond_pan"})
    _wheels(t)
    _rods(t)
    _under(t)
    for x, up, knee in ((4.342, 1.5, 1.2), (-4.442, 0.13, 1.5)):
        diamond(t, x * LONG, 3.84, PAN, PORCELAIN, up, 0.95, 0.62, knee, 0.95)
    t.grime(0.3, 1.1)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_ae36", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
