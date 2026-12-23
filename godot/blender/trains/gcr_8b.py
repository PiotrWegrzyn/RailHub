"""The Great Central Railway's Atlantic No. 192 of 1903, Robinson's class 8B, with her tender: green lined in white and black,
her frames, splashers and cylinders crimson.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`RobinsonAtlantic` in `trains.py`), as solid
parts, and the wheels, motion, bogie, brakes, smokebox door, backhead and coal are drawn anew. x is forward, y to her left and
z up from the rails.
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
    sand_pipe,
    smokebox_door,
)
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train
from train_parts import heads, hose, leaf_spring, screw_coupling, side

GREEN = Paint((66, 140, 74), "gloss")
CRIMSON = Paint((178, 40, 50), "gloss")
FRAME = Paint((41, 38, 41))
BLACK = Paint((40, 40, 46))
CLAD = Paint((118, 30, 38), "gloss")
TYRE = Paint((214, 214, 206))
"""The white line round her wheels, at the edge of their tyres."""
TREAD = Paint((150, 146, 142), "iron")
FORGED = Paint((86, 84, 84), "iron")

R, THROW, ANGLE = 1.034, 0.33, -113.0


def _bogie(t: Train) -> None:
    """Her bogie: inside frames with a spring between the wheels on each side."""
    for x in (4.701, 2.586):
        t.wheels(
            x, 0.537, GREEN, 10, TREAD, TREAD, spoke=(0.05, 0.036), boss=0.1, sides=44, thick=0.055
        )
    with t.both_sides():
        shape = [
            (2.26, 0.4),
            (2.42, 0.36),
            (2.76, 0.36),
            (3.0, 0.52),
            (4.3, 0.52),
            (4.54, 0.36),
            (4.88, 0.36),
            (5.02, 0.4),
            (5.02, 0.66),
            (4.2, 0.78),
            (3.1, 0.78),
            (2.26, 0.66),
        ]
        t.sheet("side", shape, (0.585, 0.615), FRAME)
        for x in (4.701, 2.586):
            t.box((x - 0.12, x + 0.12), (0.52, 0.66), (0.42, 0.66), FRAME, 0.01)
    with side(t, 1):
        leaf_spring(t, 3.643, (0.625, 0.7), 0.66, 0.82, (0.38, 0.6), FORGED, leaves=8)
    with side(t, -1):
        leaf_spring(t, 3.643, (0.625, 0.7), 0.66, 0.82, (0.38, 0.6), FORGED, leaves=8)
    t.box((3.2, 4.1), (-0.58, 0.58), (0.55, 0.78), FRAME, 0.01)


def _motion(t: Train) -> None:
    for x in (0.726, -1.546):
        t.wheels(
            x, R, GREEN, 20, TREAD, TREAD, spoke=(0.066, 0.042), boss=0.17, crank=THROW, angle=ANGLE,
            weight=(70, 0.17), pin=0.24 if x < 0 else 0.1, sides=72, thick=0.07, flare=0.01,
        )  # fmt: skip
    m = Motion((-1.546, 0.726), R, THROW, ANGLE, -1.546, (3.061, 4.093, 1.018, 1.118, 0.27), 3.67)
    m.coupling(t, 0.05, 0.11, 0.13)
    m.connecting(t, 0.985, 0.06, (0.15, 0.1), (0.15, 0.09), strap=True)
    m.crossheads(t, 1.0, (1.78, 3.06), 0.155, 0.09, 0.045, plate=CRIMSON, carried=1.72)
    m.cylinders(t, CLAD, Paint((168, 176, 186), "metal"), web=CRIMSON)


def engine() -> Train:
    """No. 192 without her tender."""
    t, old = Train(), Old("eng_gcr_8b")

    def wanted(low: Vector, high: Vector) -> bool:
        door = low.x > 4.2 and high.x < 4.36 and low.z > 1.7
        rail = high.y > 0.4 and high.z - low.z > 0.2 and low.x < 4.1
        return not door or rail or high.y - low.y > 1.7

    old.draw(t, skip={"_rods", "_cylinders", "_cab_gear"}, where=wanted)
    old.draw(t, only={"_cab_gear"}, where=lambda low, high: high.z < 1.7 and low.x < -4.55)
    _bogie(t)
    _motion(t)
    t.wheels(-4.027, 0.656, GREEN, 12, TREAD, TREAD, spoke=(0.055, 0.04), boss=0.12, sides=48)
    smokebox_door(t, 4.215, 2.596, 0.66, BLACK, dart="wheel", straps=(0.42, -0.42), front=0.835)
    backhead(t, -4.49, 2.596, 0.83, 1.223, driver=-1)
    brakes(t, (0.726, -1.546), R, way=-1)
    sand_pipe(t, 0.726, 1.5, R)
    screw_coupling(t, 5.62, 1.06, 1, FORGED)
    heads(
        t,
        [(5.622, y, 0.9 + 0.32 * k) for y in (-1.12, -0.5, 0.5, 1.12) for k in (0, 1)],
        (1, 0, 0),
        CRIMSON,
    )
    line = [(5.685, -0.156, 1.31), (5.73, -0.15, 1.15), (5.74, -0.12, 0.85), (5.7, -0.08, 0.66)]
    hose(t, line, 0.034)
    t.grime(0.25, 1.0, soot=0.12, chimney=3.364)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    """Her six-wheeled tender with coal rails round its bunker."""
    t, old = Train(), Old("tnd_gcr_8b")
    old.draw(
        t,
        skip={"_frames"},
        where=lambda low, high: not (high.z > 2.8 and high.x - low.x > 4 and high.y - low.y > 1.6),
    )
    old.draw(
        t,
        only={"_frames"},
        where=lambda low, high: (
            not (low.z > 0.9 and high.x - low.x < 0.8)
            and not (low.z > 0.45 and high.z < 0.85 and high.x - low.x < 0.32)
        ),
    )
    for x in (2.124, 0.252, -1.62):
        t.wheels(x, 0.668, GREEN, 10, TREAD, TREAD, spoke=(0.055, 0.04), boss=0.12, sides=48)
        for s in (-1, 1):
            with side(t, s):
                axlebox(t, x, 0.655, (1.15, 1.33), 0.3, 0.32, CRIMSON, CLAD)
                leaf_spring(t, x, (1.205, 1.285), 1.06, 0.42, (0.83, 1.05), CLAD, leaves=9)

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 0.7) / 2.3) ** 2)
        return 2.55 + 0.62 * along**0.6 * max(0.0, 1 - (y / 1.15) ** 2) ** 0.7

    t.coal((-1.78, 2.66), (-1.0, 1.0), heap, 8, (0.07, 0.14), COAL)
    brakes(t, (2.124, 0.252, -1.62), 0.668, way=-1, hung=0.4, pull=0.28)
    screw_coupling(t, -2.77, 1.06, -1, FORGED)
    t.grime(0.25, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_gcr_8b", engine), ("tnd_gcr_8b", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
