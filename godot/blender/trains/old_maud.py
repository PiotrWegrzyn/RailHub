"""The Baltimore and Ohio's No. 2400 of 1904, the first Mallet in America, with her tender: black and slate grey, called Old
Maud.

A first pass: shape, sizes and colours are the old game's drawing's (`OldMaud` in `trains.py`), as solid parts. The wheels,
both engines' motion and cylinders, the cab with its open windows and the backhead, the pilot's coupler, the tender's trucks
and the coal are drawn anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    Motion,
    archbar_truck,
    backhead,
    brakes,
    cab_floor,
    cab_side,
    knuckle,
    sand_pipe,
    seat,
    smokebox_door,
)
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train, rect
from train_parts import side

BLACK = Paint((46, 47, 52), "gloss")
SLATE = Paint((66, 72, 80), "gloss")
FRAME = Paint((38, 38, 41), "iron")
SMOKE = Paint((72, 71, 72), "matte")
SASH = Paint((142, 84, 44))
INSIDE = Paint((70, 82, 72))
FLOOR = Paint((112, 86, 62), "matte")
WHITE = Paint((236, 233, 222))
TYRE = Paint((124, 122, 122), "iron")

R, THROW, ANGLE = 0.72, 0.41, 60.0
REAR, FRONT = (-4.723, -3.162, -1.601), (1.728, 3.288, 4.847)
HIGH = (-0.92, 0.24, 1.16, 0.729, 0.3)
LOW = (5.6, 6.8, 1.1, 0.7, 0.48)


def _engines(t: Train) -> None:
    """Both engines: six coupled wheels each under a frame of their own, the rear one's cylinders fed from the boiler and the
    front one's, far bigger, from those."""
    for xs, cylinder, link in ((REAR, HIGH, (-2.82, 1.42)), (FRONT, LOW, (3.63, 1.42))):
        for x in xs:
            driven = x == xs[0]
            t.wheels(
                x, R, BLACK, 15, TYRE, TYRE, spoke=(0.062, 0.042), boss=0.16, crank=THROW,
                angle=ANGLE, weight=(95 if driven else 70, 0.2 if driven else 0.13), pin=0.34 if driven else 0.09,
                sides=60, thick=0.075,
            )  # fmt: skip
        m = Motion(xs, R, THROW, ANGLE, xs[0], cylinder, 2.97, ground=BLACK)
        m.coupling(t, 0.055, 0.12, 0.12)
        m.connecting(t, 1.03, 0.07, (0.16, 0.12), (0.15, 0.1))
        guides = (cylinder[0] - 1.3, cylinder[0])
        m.crossheads(t, 1.07, guides, 0.21, 0.12, 0.055, plate=FRAME, carried=guides[0] - 0.03)
        if cylinder is HIGH:
            m.cylinders(t, SLATE, BLACK, (0.02, 0.02, 0.56, 0.2), web=SLATE)
        else:
            m.cylinders(t, SLATE, BLACK, studs=16, web=SLATE)
        m.walschaerts(
            t, 1.2, link, 1.46, tall=0.56, drop=0.34, shaft=(link[0] - 0.02, 1.86), bracket=FRAME
        )
        brakes(t, xs, R, hung=0.42, pull=0.26)
    t.box((-7.4, -0.95), (-0.56, 0.56), (0.5, 1.06), FRAME, 0.01)
    t.box((0.95, 5.6), (-0.56, 0.56), (0.5, 1.06), FRAME, 0.01)
    t.box((-3.0, 5.3), (-0.45, 0.45), (1.06, 1.85), FRAME, 0.01)
    t.box((-5.2, -3.0), (-0.64, 0.64), (1.1, 1.87), FRAME, 0.01)
    t.box((-0.95, 0.95), (-0.32, 0.32), (0.5, 0.9), FRAME, 0.01)
    with t.both_sides():
        t.box((5.66, 6.74), (0.66, 1.5), (1.05, 1.62), BLACK, 0.02)
        t.box((5.63, 6.77), (0.64, 1.53), (1.62, 1.68), SLATE, 0.012)


def _cab(t: Train) -> None:
    """Her cab, all of steel, with two windows to a side, and what stands on the backhead inside."""
    wall = [(-7.531, 2.16), (-5.342, 2.16), (-5.342, 4.12), (-7.531, 4.12)]
    lights = [rect(-7.358, -6.713, 3.19, 3.81, 0.03, 3), rect(-6.679, -6.034, 3.19, 3.81, 0.03, 3)]
    for s in (-1, 1):
        with side(t, s):
            cab_side(t, wall, 1.54, BLACK, INSIDE, lights, SASH)
            t.pipe([(-7.5, 1.6, 3.12), (-5.96, 1.6, 3.12)], 0.03, SASH, 8, 0)
    cab_floor(t, (-7.5, -5.36), 1.5, 2.2, FLOOR, 8)
    t.turned((-6.62, 0, 3.05), (-5.3, 0, 3.05), [(0.0, 1.1), (1.3, 1.1)], BLACK, 48, caps=False)
    backhead(t, -6.62, 3.05, 1.1, 2.2, driver=-1, screw=False, door=0.12)
    for y in (-1.27, 1.27):
        seat(t, -7.1, y, 2.2, 0.55)
    for y, name in ((1.545, "left"), (-1.545, "right")):
        t.lettering("2400", name, y, (-6.466, 2.664), 0.26, WHITE, "gill")


def engine() -> Train:
    """No. 2400 without her tender."""
    t, old = Train(), Old("eng_old_maud")
    old.draw(t, skip={"_frames", "_cylinders", "_motion", "_cab", "_finest", "_boiler", "_front"})
    old.draw(t, only={"_boiler"}, where=lambda low, high: low.x < 5.58)
    old.draw(t, only={"_front"}, where=lambda low, high: not (high.x < 6.83 and high.z < 1.4))
    old.draw(t, only={"_cab"}, where=lambda low, high: low.z > 3.95 and high.x - low.x > 2.3)
    old.draw(t, only={"_cab"}, where=lambda low, high: low.x > -5.36)
    _engines(t)
    _cab(t)
    smokebox_door(
        t,
        5.605,
        3.12,
        0.93,
        SMOKE,
        dogs=14,
        dart="none",
        straps=(0.2, -0.2),
        front=1.165,
        deep=0.13,
    )
    with t.fine():
        t.box((5.74, 5.755), (-0.38, 0.38), (2.42, 2.69), Paint((206, 162, 70), "metal"), 0.004)
        t.box((5.755, 5.761), (-0.36, 0.36), (2.44, 2.67), BLACK)
        t.lettering("2400", "front", 5.761, (0.0, 2.555), 0.16, WHITE, "gill")
    for x in (*REAR, *FRONT):
        if x in (REAR[-1], FRONT[-1], FRONT[1]):
            sand_pipe(t, x, 2.2, R)
    knuckle(t, 7.5, 1.03, 1)
    t.grime(0.25, 1.0, soot=0.12, chimney=4.301)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    """Her tender on two archbar trucks."""
    t, old = Train(), Old("tnd_old_maud")

    def wanted(low: Vector, high: Vector) -> bool:
        return not (low.x < -3.9 and high.x - low.x < 0.3 and high.z < 1.2)

    old.draw(t, skip={"_running", "_load"}, where=wanted)
    old.draw(t, only={"_load"}, where=lambda low, high: high.x < -0.9)
    for x in (2.318, -2.318):
        with t.moved(x):
            archbar_truck(t, 0.842, 0.43, FRAME)

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 1.4) / 2.6) ** 2)
        return 3.42 + 0.72 * along**0.6 * max(0.0, 1 - (y / 1.35) ** 2) ** 0.7

    t.coal((-0.86, 3.72), (-1.28, 1.28), heap, 12, (0.08, 0.16), COAL)
    knuckle(t, -3.95, 0.95, -1)
    t.grime(0.25, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_old_maud", engine), ("tnd_old_maud", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
