"""The Union Pacific's Big Boy No. 4014 of 1941, two engines of eight coupled wheels under one boiler, with her tender on
fourteen wheels.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`BigBoy` in `trains.py`), as solid parts. The
wheels, both engines' motion and valve gear, the cab with its open windows and the backhead, brakes, couplers and hoses are
drawn anew. x is forward, y to her left and z up from the rails.
"""

import sys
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
    jumper,
    knuckle,
    sand_pipe,
    seat,
    steps,
)
from old_drawing import Old
from train_kit import REST, Paint, Train, rect
from train_parts import side

BLACK = Paint((42, 43, 49), "gloss")
FRAME = Paint((36, 36, 40), "iron")
WHEEL = Paint((50, 50, 54))
TYRE = Paint((136, 136, 140), "iron")
INSIDE = Paint((86, 104, 92))
FLOOR = Paint((92, 74, 58), "matte")
GLASSES = {(44, 52, 68), (66, 78, 102)}

R, THROW, ANGLE = 0.864, 0.406, 60.0
FRONT, REAR = (1.685, 3.557, 5.414, 7.286), (-7.157, -5.299, -3.427, -1.555)


def _engines(t: Train) -> None:
    for xs, back in ((FRONT, 9.4), (REAR, -0.58)):
        driven = xs[1]
        for x in xs:
            main = x == driven
            t.wheels(
                x, R, WHEEL, 9, TYRE, TYRE, spoke=(0.17, 0.16), boss=0.22, crank=THROW, angle=ANGLE,
                weight=(100 if main else 75, 0.24 if main else 0.16), pin=0.34 if main else 0.1, sides=64, thick=0.08,
            )  # fmt: skip
        m = Motion(
            xs, R, THROW, ANGLE, driven, (back, back + 1.3, 1.17, 1.008, 0.44), 3.9, ground=FRAME
        )
        m.coupling(t, 0.062, 0.14, 0.14)
        m.connecting(t, 1.03, 0.075, (0.18, 0.13), (0.19, 0.12))
        m.crossheads(
            t,
            1.1,
            (back - 2.3, back),
            0.24,
            0.13,
            0.075,
            single=True,
            plate=FRAME,
            carried=back - 2.33,
        )
        m.cylinders(t, BLACK, BLACK, (0.0, 0.0, 0.576, 0.27), 14, web=FRAME)
        m.walschaerts(
            t,
            1.24,
            (driven + 1.78, 1.62),
            1.584,
            tall=0.62,
            drop=0.42,
            shaft=(driven + 1.7, 2.12),
            bracket=FRAME,
        )
        brakes(t, xs, R, hung=0.45, pull=0.3)
        for x in xs[1:]:
            sand_pipe(t, x, 2.4, R)
    t.box((-8.6, 11.4), (-0.56, 0.56), (0.55, 1.75), FRAME, 0.02)
    for x in (11.16, 8.798):
        t.wheels(x, 0.457, WHEEL, 0, TYRE, TYRE, sides=44, boss=0.13, thick=0.055)
    for x in (-9.619, -11.232):
        t.wheels(x, 0.533, WHEEL, 0, TYRE, TYRE, sides=48, boss=0.13, thick=0.055)
    with t.both_sides():
        shape = [
            (8.3, 0.5),
            (8.6, 0.34),
            (9.0, 0.34),
            (9.3, 0.6),
            (10.66, 0.6),
            (10.96, 0.34),
            (11.36, 0.34),
            (11.6, 0.5),
            (11.6, 0.76),
            (8.3, 0.76),
        ]
        t.sheet("side", shape, (0.585, 0.63), FRAME)


def _cab(t: Train) -> None:
    wall = [(-13.018, 1.728), (-10.31, 1.728), (-10.31, 4.14), (-13.018, 4.14)]
    lights = [
        rect(-12.83, -12.02, 2.995, 3.888, 0.07, 3),
        rect(-11.97, -11.16, 2.995, 3.888, 0.07, 3),
        rect(-11.117, -10.512, 3.096, 3.845, 0.06, 3),
    ]
    for s in (-1, 1):
        with side(t, s):
            cab_side(t, wall, 1.688, BLACK, INSIDE, lights, FRAME, rim=0.04)
    cab_floor(t, (-13.0, -10.33), 1.64, 2.36, FLOOR, 9)
    t.turned((-12.1, 0, 3.25), (-10.2, 0, 3.25), [(0.0, 1.2), (1.9, 1.2)], BLACK, 48, caps=False)
    backhead(t, -12.1, 3.25, 1.2, 2.36, driver=-1, screw=False)
    for y in (-1.36, 1.36):
        seat(t, -12.5, y, 2.36, 0.6)


def engine() -> Train:
    """No. 4014 without her tender."""
    t, old = Train(), Old("eng_big_boy")

    def glass(rgb: tuple[int, int, int], look: Paint) -> Paint:
        return look.as_("glass") if rgb in GLASSES else look

    def cab(low: Vector, high: Vector) -> bool:
        wall = high.y - low.y < 0.05 and abs(high.y) > 1.6 and high.x - low.x > 0.3
        return not wall and not (high.x < -12.9 and high.y - low.y > 2 and low.z < 3)

    old.draw(t, skip={"_chassis", "_trucks", "_cylinders", "_motion", "_cab"}, paint=glass)
    old.draw(t, only={"_chassis"}, where=lambda low, high: low.z > 1.75)
    old.draw(t, only={"_trucks"}, kinds={"box"}, where=lambda low, high: high.x < 0)
    old.draw(t, only={"_cab"}, where=cab, made={"_pane", "_backhead"}, paint=glass)
    _engines(t)
    _cab(t)
    for y in (-0.45, 0.45):
        jumper(t, 12.62, y, 1.0, 1, 0.45, RUBBER, 0.028)
    knuckle(t, 12.55, 0.88, 1)
    steps(t, 12.25, 1.64, (0.46, 0.88), 1.32, FRAME, 0.36, 0.34)
    t.grime(0.25, 1.1, soot=0.1, chimney=7.4)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    """Her tender, a truck of two axles ahead of five in the frame."""
    t, old = Train(), Old("tnd_big_boy")
    old.draw(
        t,
        skip={"_running"},
        where=lambda low, high: not (high.x < -6.6 and high.x - low.x < 0.4 and high.z < 1.1),
    )
    for x in (-4.614, -3.093, -1.584, -0.063, 1.446, 3.128, 5.293):
        t.wheels(x, 0.52, WHEEL, 0, TYRE, TYRE, sides=48, boss=0.13, thick=0.055)
        with t.both_sides():
            line = [
                (0.0, 0.17),
                (0.03, 0.17),
                (0.036, 0.14),
                (0.036, 0.09),
                (0.046, 0.08),
                (0.046, 0.0),
            ]
            t.turned(
                (x, 1.584, 0.5), (x, 9, 0.5), line, Paint((150, 152, 156), "metal"), 24, caps=False
            )
    knuckle(t, -6.55, 0.88, -1)
    for y in (-0.5, 0.5):
        jumper(t, -6.67, y, 0.95, -1, 0.42)
    t.grime(0.25, 1.1)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_big_boy", engine), ("tnd_big_boy", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
