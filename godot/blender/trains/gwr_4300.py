"""The Great Western Railway's Mogul No. 2137, lent to the Railway Operating Division in 1917 and painted in its khaki, with
her tender: Churchward's 4300 class of 1911.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`ChurchwardMogul` in `trains.py`), as solid
parts. The wheels, motion, truck, springs, brakes, smokebox door, backhead and coal are drawn anew. x is forward, y to her
left and z up from the rails.
"""

import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    Motion,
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
from train_parts import hose, leaf_spring, screw_coupling, side

KHAKI = Paint((206, 180, 118))
BLACK = Paint((46, 46, 50))
SMOKE = Paint((42, 42, 47), "matte")
FRAME = Paint((36, 34, 36), "iron")
WHEEL = Paint((58, 58, 62))
TREAD = Paint((150, 146, 142), "iron")
FORGED = Paint((86, 84, 84), "iron")
FLOOR = Paint((110, 82, 56), "matte")

R, THROW, ANGLE = 0.86, 0.385, -66.0
AXLES = (-2.861, -0.341, 1.92)


def _wheels(t: Train) -> None:
    for x in AXLES:
        driven = x == AXLES[1]
        t.wheels(
            x, R, WHEEL, 18, TREAD, TREAD, spoke=(0.062, 0.04), boss=0.16, crank=THROW, angle=ANGLE,
            weight=(80 if driven else 60, 0.18 if driven else 0.13), pin=0.26 if driven else 0.09, sides=64, thick=0.07,
            flare=0.01,
        )  # fmt: skip
    m = Motion(AXLES, R, THROW, ANGLE, AXLES[1], (2.45, 3.3, 1.07, 0.934, 0.29), 2.07, ground=BLACK)
    m.coupling(t, 0.052, 0.11, 0.115)
    m.connecting(t, 1.0, 0.062, (0.15, 0.11), (0.15, 0.095), strap=True)
    m.crossheads(t, 1.04, (1.44, 2.45), 0.15, 0.1, 0.05, plate=BLACK, carried=1.4)
    m.cylinders(t, BLACK, Paint((78, 78, 84)), (0.0, 0.03, 0.467, 0.17))
    brakes(t, AXLES, R, hung=0.45, pull=0.3)
    sand_pipe(t, AXLES[2], 1.6, R)
    sand_pipe(t, AXLES[0], 1.6, R, -1)
    t.wheels(
        4.489, 0.483, WHEEL, 10, TREAD, TREAD, spoke=(0.05, 0.036), boss=0.1, sides=44, thick=0.055
    )
    with t.both_sides():
        shape = [
            (3.6, 0.72),
            (4.1, 0.5),
            (4.3, 0.36),
            (4.7, 0.36),
            (4.8, 0.5),
            (4.8, 0.74),
            (3.6, 0.84),
        ]
        t.sheet("side", shape, (0.56, 0.59), FRAME)
        t.box((4.37, 4.61), (0.5, 0.64), (0.36, 0.6), FRAME, 0.01)


def engine() -> Train:
    """No. 2137 without her tender."""
    t, old = Train(), Old("eng_gwr_4300")

    def wanted(low: Vector, high: Vector) -> bool:
        return not (low.x > 4.54 and high.x < 4.7 and high.z - low.z < 1.4 and high.y - low.y < 1.4)

    old.draw(t, skip={"_rods", "_cylinders", "_chassis"}, where=wanted)
    old.draw(t, only={"_rods"}, where=lambda low, high: low.z > 1.6)
    t.box((-5.5, 4.95), (-0.55, 0.55), (0.55, 1.33), FRAME, 0.01)
    t.box((-3.3, 3.3), (-0.55, 0.55), (1.33, 1.76), FRAME, 0.01)
    t.box((-5.591, -5.488), (-1.103, 1.103), (0.908, 1.531), BLACK, 0.01)
    _wheels(t)
    smokebox_door(t, 4.541, 2.569, 0.62, SMOKE, straps=(0.36, -0.36), front=0.8)
    cab_floor(t, (-5.15, -3.5), 1.24, 1.56, FLOOR)
    backhead(t, -3.6, 2.6, 0.78, 1.56, driver=-1, screw=False)
    for y in (-1.02, 1.02):
        seat(t, -4.75, y, 1.56, 0.45)
    screw_coupling(t, 5.05, 1.03, 1, FORGED)
    hose(
        t,
        [(5.08, -0.182, 1.28), (5.12, -0.18, 1.1), (5.13, -0.15, 0.82), (5.09, -0.11, 0.64)],
        0.034,
    )
    t.grime(0.25, 1.0, soot=0.12, chimney=3.503)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    """Her tender of 3,500 gallons."""
    t, old = Train(), Old("tnd_gwr_4300")
    old.draw(t, skip={"_springs", "_load"}, kinds={"text"})
    for text, xs in (("ROD", (-1.991, -1.317, -0.642)), ("2137", (0.681, 1.317, 1.952, 2.588))):
        for letter, x in zip(text, xs, strict=True):
            for s in (1, -1):
                name, at = ("right", -1.275) if s > 0 else ("left", 1.275)
                place = x if s > 0 else -x + 0.22
                t.lettering(
                    letter,
                    name,
                    at,
                    (place, 1.894),
                    0.58,
                    Paint((250, 248, 240)),
                    "gill",
                    bold=0.012,
                )
    for x in (2.53, 0.259, -2.011):
        t.wheels(x, 0.625, WHEEL, 10, TREAD, TREAD, spoke=(0.055, 0.04), boss=0.12, sides=48)
        for s in (-1, 1):
            with side(t, s):
                axlebox(t, x, 0.625, (1.08, 1.24), 0.3, 0.32, BLACK)
                leaf_spring(t, x, (1.1, 1.18), 1.1, 0.44, (0.8, 1.06), BLACK, leaves=9)
                for u in (-0.2, 0.2):
                    t.box((x + u - 0.03, x + u + 0.03), (1.09, 1.17), (0.46, 1.12), BLACK, 0.005)

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 1.3) / 2.0) ** 2)
        return 2.45 + 0.62 * along**0.6 * max(0.0, 1 - (y / 1.35) ** 2) ** 0.7

    t.coal((-0.52, 2.93), (-1.2, 1.2), heap, 21, (0.07, 0.14), COAL)
    brakes(t, (2.53, 0.259, -2.011), 0.625, hung=0.4, pull=0.28)
    screw_coupling(t, -2.89, 1.03, -1, FORGED)
    t.grime(0.25, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_gwr_4300", engine), ("tnd_gwr_4300", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
