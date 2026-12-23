"""The London and North Eastern Railway's Pacific No. 4472 Flying Scotsman of 1923, Gresley's class A1 as she ran in apple
green, with her corridor tender.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`GresleyPacific` in `trains.py`), as solid
parts. The wheels, the motion with its Walschaerts gear and the levers for her middle cylinder, the bogie, springs, brakes,
smokebox door, backhead and coal are drawn anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    ROD,
    Motion,
    arched_name,
    axlebox,
    backhead,
    brakes,
    cab_floor,
    sand_pipe,
    seat,
    smokebox_door,
)
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train
from train_parts import heads, hose, leaf_spring, screw_coupling, side

GREEN = Paint((120, 188, 76), "gloss")
BLACK = Paint((44, 44, 49), "gloss")
SMOKE = Paint((42, 42, 47), "matte")
FRAME = Paint((41, 38, 41), "iron")
STEEL = Paint((166, 172, 178), "metal")
TREAD = Paint((150, 146, 142), "iron")
FORGED = Paint((86, 84, 84), "iron")
FLOOR = Paint((112, 86, 60), "matte")
JET = Paint((26, 26, 30))
BRASS = Paint((232, 188, 92))

R, THROW, ANGLE = 1.016, 0.33, -99.6
AXLES = (-2.695, -0.461, 1.775)


def _running(t: Train) -> None:
    for x in AXLES:
        driven = x == AXLES[1]
        t.wheels(
            x, R, GREEN, 20, TREAD, TREAD, spoke=(0.062, 0.04), boss=0.17, crank=THROW, angle=ANGLE, left=120.0,
            weight=(70 if driven else 55, 0.18 if driven else 0.13), pin=0.32 if driven else 0.09, sides=72, thick=0.07,
            flare=0.01,
        )  # fmt: skip
    m = Motion(
        AXLES,
        R,
        THROW,
        ANGLE,
        AXLES[1],
        (3.652, 4.543, 1.08, 1.176, 0.3),
        3.4,
        left=120.0,
        ground=FRAME,
    )
    m.coupling(t, 0.052, 0.12, 0.125)
    m.connecting(t, 1.0, 0.065, (0.15, 0.105), (0.16, 0.1))
    m.crossheads(t, 1.05, (2.42, 3.652), 0.17, 0.11, 0.05, single=True, plate=FRAME, carried=2.38)
    m.cylinders(t, BLACK, STEEL, (0.0, 0.02, 0.42, 0.17))
    m.walschaerts(t, 1.17, (1.62, 1.5), 1.596, tall=0.5, drop=0.4, shaft=(1.5, 1.86), bracket=FRAME)
    with side(t, -1), t.fine():
        t.bar([(4.72, 1.0, 1.6), (4.9, 0.9, 1.6)], 0.04, 0.05, ROD)
    t.bar([(4.92, -1.02, 1.6), (4.92, 0.3, 1.62)], 0.07, 0.06, ROD)
    t.bar([(4.86, 0.1, 1.66), (4.86, 1.0, 1.6)], 0.06, 0.05, ROD)
    brakes(t, AXLES, R, hung=0.5, pull=0.3)
    sand_pipe(t, AXLES[2], 1.7, R)
    for x in (5.398, 3.478):
        t.wheels(
            x, 0.482, GREEN, 10, TREAD, TREAD, spoke=(0.05, 0.036), boss=0.1, sides=44, thick=0.055
        )
    with t.both_sides():
        shape = [
            (3.16, 0.4),
            (3.34, 0.34),
            (3.62, 0.34),
            (3.86, 0.5),
            (5.02, 0.5),
            (5.26, 0.34),
            (5.54, 0.34),
            (5.72, 0.4),
            (5.72, 0.62),
            (5.0, 0.74),
            (3.9, 0.74),
            (3.16, 0.62),
        ]
        t.sheet("side", shape, (0.585, 0.615), FRAME)
        for x in (5.398, 3.478):
            t.box((x - 0.12, x + 0.12), (0.5, 0.66), (0.36, 0.62), FRAME, 0.01)
    t.box((-6.5, 6.44), (-0.56, 0.56), (0.62, 1.32), FRAME, 0.01)
    t.box((-4.2, 3.6), (-0.56, 0.56), (1.32, 2.0), FRAME, 0.01)


def engine() -> Train:
    """No. 4472 without her tender."""
    t, old = Train(), Old("eng_flying_scotsman")

    def wanted(low: Vector, high: Vector) -> bool:
        door = low.x > 4.935 and high.x < 5.1 and low.z > 2.1 and high.y - low.y < 1.7
        return not door

    old.draw(
        t,
        skip={"_chassis", "_cylinders"},
        where=wanted,
        made={"_gresley_gear", "_gresley_footplate", "_arched_plate"},
    )
    old.draw(t, only={"_chassis"}, made={"_girder", "_dark_fill"})
    for name in ("left", "right"):
        arched_name(
            t, "FLYING SCOTSMAN", name, (-0.461, 0.851), 1.615, 1.25, 0.125, 26.0, JET, BRASS
        )
    _running(t)
    t.wheels(-5.618, 0.557, GREEN, 10, TREAD, TREAD, spoke=(0.055, 0.04), boss=0.12, sides=48)
    smokebox_door(t, 4.932, 3.019, 0.74, SMOKE, STEEL, straps=(0.45, -0.45), front=0.9, deep=0.11)
    cab_floor(t, (-6.95, -5.45), 1.28, 1.42, FLOOR)
    backhead(t, -5.5, 2.95, 0.98, 1.42, driver=1)
    for y in (-1.06, 1.06):
        seat(t, -6.35, y, 1.42, 0.55)
    screw_coupling(t, 6.6, 1.12, 1, FORGED)
    heads(
        t,
        [(6.597, y, 0.94 + 0.4 * k) for y in (-1.26, -0.6, 0.6, 1.26) for k in (0, 1)],
        (1, 0, 0),
        Paint((196, 34, 28)),
    )
    hose(
        t,
        [(6.943, -0.188, 1.38), (6.96, -0.185, 1.15), (6.95, -0.16, 0.86), (6.9, -0.12, 0.68)],
        0.034,
    )
    t.grime(0.22, 1.0, soot=0.12, chimney=4.216)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    """Her eight-wheeled tender with the corridor through it."""
    t, old = Train(), Old("tnd_flying_scotsman")
    old.draw(t, skip={"_chassis", "_coal"})
    old.draw(t, only={"_chassis"}, where=lambda low, high: high.x - low.x > 2.5 or low.x > 3.0)
    for x in (2.669, 1.05, -0.639, -2.268):
        t.wheels(x, 0.61, GREEN, 10, TREAD, TREAD, spoke=(0.055, 0.04), boss=0.12, sides=48)
        for s in (-1, 1):
            with side(t, s):
                axlebox(t, x, 0.61, (1.19, 1.39), 0.34, 0.36, FRAME)
                leaf_spring(t, x, (1.26, 1.345), 1.02, 0.5, (0.76, 0.99), FRAME, leaves=10)
                for u in (-0.225, 0.225):
                    t.box((x + u - 0.03, x + u + 0.03), (1.2, 1.26), (0.4, 0.95), FRAME, 0.005)

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 1.3) / 2.4) ** 2)
        return 3.62 + 0.6 * along**0.6 * max(0.0, 1 - (y / 1.15) ** 2) ** 0.7

    t.coal((-1.16, 3.14), (-1.0, 1.0), heap, 44, (0.07, 0.15), COAL)
    brakes(t, (2.669, 1.05, -0.639, -2.268), 0.61, hung=0.4, pull=0.28)
    t.box((-3.0, 3.3), (-0.56, 0.56), (0.7, 1.2), FRAME, 0.01)
    screw_coupling(t, -3.13, 1.12, -1, FORGED)
    t.grime(0.22, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_flying_scotsman", engine), ("tnd_flying_scotsman", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
