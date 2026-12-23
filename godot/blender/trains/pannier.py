"""The Great Western Railway's pannier tank No. 5764 of 1929, Collett's class 5700, in green with a copper-ringed chimney and
her tanks slung from the boiler.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`Pannier` in `trains.py`), as solid parts. The
wheels and rods, the open cab with what stands in it, frames, brakes, smokebox door and coal are drawn anew. x is forward, y
to her left and z up from the rails.
"""

import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    Motion,
    backhead,
    brakes,
    cab_floor,
    cab_side,
    sand_pipe,
    seat,
    smokebox_door,
)
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train
from train_parts import hose, leaf_spring, screw_coupling, side

GREEN = Paint((60, 98, 56), "gloss")
INSIDE = Paint((150, 146, 128))
SMOKE = Paint((44, 44, 50), "matte")
FRAME = Paint((34, 34, 37), "iron")
WHEEL = Paint((62, 62, 68))
TREAD = Paint((150, 146, 142), "iron")
FORGED = Paint((86, 84, 84), "iron")
FLOOR = Paint((112, 86, 60), "matte")
RED = Paint((196, 34, 28), "gloss")

AXLES = (-2.208, 0.36, 2.664)
R = 0.703


def _cab(t: Train) -> None:
    """Her cab, open at the sides above the doorways."""
    wall = [
        (-3.402, 1.092),
        (-1.8, 1.092),
        (-1.8, 3.324),
        (-3.804, 3.324),
        (-3.804, 2.814),
        (-3.402, 2.814),
    ]
    door = [
        (-3.38, 1.152), (-2.964, 1.152), (-2.945, 2.202), (-2.808, 2.223), (-2.681, 2.275), (-2.573, 2.355), (-2.491, 2.457),
        (-2.44, 2.575), (-2.424, 2.701), (-2.444, 2.826), (-2.498, 2.943), (-2.583, 3.043), (-2.694, 3.12), (-2.724, 3.198),
        (-3.744, 3.198), (-3.744, 2.838), (-3.594, 2.838), (-3.45, 2.766), (-3.38, 2.646),
    ]  # fmt: skip
    for s in (-1, 1):
        with side(t, s):
            cab_side(t, wall, 1.14, GREEN, INSIDE, open_=[door])
    cab_floor(t, (-3.79, -1.86), 1.08, 1.2, FLOOR)
    backhead(t, -2.02, 2.2, 0.78, 1.2, driver=-1, screw=False)
    for y in (-0.92, 0.92):
        seat(t, -3.5, y, 1.2, 0.5)


def _running(t: Train) -> None:
    for x in AXLES:
        t.wheels(
            x, R, WHEEL, 16, TREAD, TREAD, spoke=(0.06, 0.04), boss=0.145, crank=0.277, angle=25.0, weight=(70, 0.15),
            pin=0.09, sides=56, thick=0.065, flare=0.01,
        )  # fmt: skip
    m = Motion(AXLES, R, 0.277, 25.0, AXLES[1], (3.0, 3.8, 0.3, 0.8, 0.25), 1.8, ground=FRAME)
    m.coupling(t, 0.05, 0.105, 0.105)
    t.box((-4.2, 4.3), (-0.56, 0.56), (0.42, 1.09), FRAME, 0.01)
    brakes(t, AXLES, R, hung=0.4, pull=0.24)
    sand_pipe(t, AXLES[2], 1.05, R)
    sand_pipe(t, AXLES[0], 1.05, R, -1)
    for x in AXLES:
        for s in (-1, 1):
            with side(t, s):
                leaf_spring(t, x, (0.58, 0.64), 0.42, 0.4, (0.2, 0.4), FRAME, leaves=7)


def engine() -> Train:
    """No. 5764, with her coal and water aboard."""
    t, old = Train(), Old("eng_pannier")

    def wanted(low: Vector, high: Vector) -> bool:
        door = (
            low.x > 4.33 and high.x < 4.6 and 1.4 < low.z and high.z < 2.9 and high.y - low.y < 1.5
        )
        coal = 2.74 < low.z < 2.76 and high.x < -3.6
        return not door and not coal

    def cab(low: Vector, high: Vector) -> bool:
        flat = (
            abs(high.y - low.y) < 0.01
            and abs(high.y) > 1.13
            and high.x - low.x > 1.0
            and high.z - low.z > 1.0
        )
        lined = low.y < -1.1 and high.y > 1.1 and high.z < 3.33 and high.z - low.z > 1.8
        return not flat and not lined

    old.draw(t, skip={"_chassis", "_cab"}, where=wanted, made={"lumps"})
    old.draw(t, only={"_chassis"}, made={"_boxes_along", "box", "cylinder_across", "ring", "plate"})
    old.draw(t, only={"_cab"}, where=cab)
    _cab(t)
    _running(t)
    smokebox_door(t, 4.35, 2.136, 0.62, SMOKE, straps=(0.4, -0.4), front=0.78)
    for way in (1, -1):
        screw_coupling(t, way * 4.45, 0.83, way, FORGED)
        y = -way * 0.32
        hose(
            t,
            [
                (way * 4.5, y, 1.2),
                (way * 4.58, y, 1.06),
                (way * 4.6, 0.94 * y, 0.76),
                (way * 4.55, 0.8 * y, 0.58),
            ],
            0.034,
        )
        t.pipe(
            [
                (way * 4.47, y, 0.7),
                (way * 4.47, y, 1.22),
                (way * 4.51, y, 1.26),
                (way * 4.52, y, 1.18),
            ],
            0.028,
            RED,
            10,
            0.03,
        )

    def heap(x: float, y: float) -> float:
        return (
            2.66
            + 0.3
            * max(0.0, 1 - (y / 1.1) ** 2) ** 0.6
            * max(0.0, 1 - ((x + 4.2) / 0.62) ** 2) ** 0.5
        )

    t.coal((-4.69, -3.78), (-1.06, 1.06), heap, 57, (0.06, 0.13), COAL)
    t.grime(0.25, 1.0, soot=0.12, chimney=3.528)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_pannier", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
