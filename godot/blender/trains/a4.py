"""The London and North Eastern Railway's streamlined Pacific No. 4468 Mallard of 1938, Gresley's class A4 in garter blue, with
her tender.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`Mallard` in `trains.py`), as solid parts. The
wheels, the motion under her valances, the bogie, springs, brakes, backhead and coal are drawn anew. x is forward, y to her
left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import Motion, axlebox, backhead, brakes, cab_floor, seat
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train
from train_parts import hose, leaf_spring, screw_coupling, side

RED = Paint((168, 34, 44), "gloss")
RIM = Paint((196, 194, 186))
"""Her tyres were polished bright for the record run."""
TREAD = Paint((150, 146, 142), "iron")
BLACK = Paint((44, 44, 49), "gloss")
FRAME = Paint((41, 38, 41), "iron")
STEEL = Paint((166, 172, 178), "metal")
FORGED = Paint((86, 84, 84), "iron")
FLOOR = Paint((112, 86, 60), "matte")

R, THROW, ANGLE = 1.016, 0.33, -99.6
AXLES = (-2.792, -0.465, 1.863)


def _running(t: Train) -> None:
    for x in AXLES:
        driven = x == AXLES[1]
        t.wheels(
            x, R, RED, 20, TREAD, RIM, spoke=(0.062, 0.04), boss=0.17, crank=THROW, angle=ANGLE, left=120.0,
            weight=(70 if driven else 55, 0.18 if driven else 0.13), pin=0.32 if driven else 0.09, sides=72, thick=0.07,
            flare=0.01,
        )  # fmt: skip
    m = Motion(
        AXLES,
        R,
        THROW,
        ANGLE,
        AXLES[1],
        (3.82, 4.7, 1.06, 1.176, 0.3),
        3.45,
        left=120.0,
        ground=FRAME,
    )
    m.coupling(t, 0.052, 0.12, 0.125)
    m.connecting(t, 1.0, 0.065, (0.15, 0.105), (0.16, 0.1))
    m.crossheads(t, 1.05, (2.5, 3.82), 0.17, 0.11, 0.05, single=True, plate=FRAME, carried=2.46)
    m.cylinders(t, BLACK, STEEL, (0.0, 0.02, 0.4, 0.16))
    m.walschaerts(t, 1.17, (1.7, 1.45), 1.576, tall=0.5, drop=0.4)
    brakes(t, AXLES, R, hung=0.5, pull=0.3)
    for x in (5.565, 3.583):
        t.wheels(
            x, 0.482, RED, 10, TREAD, RIM, spoke=(0.05, 0.036), boss=0.1, sides=44, thick=0.055
        )
    with t.both_sides():
        shape = [
            (3.26, 0.4),
            (3.44, 0.34),
            (3.72, 0.34),
            (3.96, 0.5),
            (5.18, 0.5),
            (5.42, 0.34),
            (5.7, 0.34),
            (5.88, 0.4),
            (5.88, 0.62),
            (5.16, 0.74),
            (4.0, 0.74),
            (3.26, 0.62),
        ]
        t.sheet("side", shape, (0.585, 0.615), FRAME)
        for x in (5.565, 3.583):
            t.box((x - 0.12, x + 0.12), (0.5, 0.66), (0.36, 0.62), FRAME, 0.01)
    t.box((-6.8, 6.5), (-0.56, 0.56), (0.62, 1.32), FRAME, 0.01)
    t.box((-4.2, 5.0), (-0.56, 0.56), (1.32, 1.95), FRAME, 0.01)


def engine() -> Train:
    """No. 4468 without her tender."""
    t, old = Train(), Old("eng_a4")
    old.draw(t, made={"_gresley_gear", "_gresley_footplate", "_girder"}, skip={"_roof"})
    old.draw(t, only={"_roof"})
    _running(t)
    t.wheels(-5.823, 0.557, RED, 10, TREAD, RIM, spoke=(0.055, 0.04), boss=0.12, sides=48)
    cab_floor(t, (-7.26, -5.95), 1.3, 1.42, FLOOR)
    backhead(t, -5.97, 2.85, 0.98, 1.42, driver=1, plate=None)
    for y in (-1.06, 1.06):
        seat(t, -6.7, y, 1.42, 0.55)
    screw_coupling(t, 6.7, 1.1, 1, FORGED)
    t.grime(0.22, 1.0, soot=0.08, chimney=4.3)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    """Her eight-wheeled tender."""
    t, old = Train(), Old("tnd_a4")
    old.draw(t, skip={"_chassis", "_coal"})
    old.draw(t, only={"_chassis"}, where=lambda low, high: high.x - low.x > 2.5 or low.x > 3.45)
    for x in (3.095, 1.218, -0.741, -2.631):
        t.wheels(x, 0.61, RED, 10, TREAD, RIM, spoke=(0.055, 0.04), boss=0.12, sides=48)
        for s in (-1, 1):
            with side(t, s):
                axlebox(t, x, 0.61, (1.19, 1.39), 0.34, 0.36, FRAME)
                leaf_spring(t, x, (1.26, 1.345), 1.02, 0.5, (0.76, 0.99), FRAME, leaves=10)
                for u in (-0.225, 0.225):
                    t.box((x + u - 0.03, x + u + 0.03), (1.2, 1.26), (0.4, 0.95), FRAME, 0.005)

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 1.5) / 2.7) ** 2)
        return 3.62 + 0.6 * along**0.6 * max(0.0, 1 - (y / 1.15) ** 2) ** 0.7

    t.coal((-1.3, 3.6), (-1.0, 1.0), heap, 45, (0.07, 0.15), COAL)
    brakes(t, (3.095, 1.218, -0.741, -2.631), 0.61, hung=0.4, pull=0.28)
    t.box((-3.5, 3.85), (-0.56, 0.56), (0.7, 1.2), FRAME, 0.01)
    screw_coupling(t, -3.69, 1.12, -1, FORGED)
    hose(
        t, [(-3.74, 0.3, 1.38), (-3.82, 0.3, 1.15), (-3.82, 0.27, 0.86), (-3.77, 0.22, 0.68)], 0.034
    )
    t.grime(0.22, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_a4", engine), ("tnd_a4", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
