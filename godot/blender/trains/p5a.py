"""The Pennsylvania Railroad's P5a Modified No. 4744 of 1935, an electric with her cab in the middle behind long hoods, her
Brunswick green gone grey in service.

A first pass: shape, colours and lettering are the old game's drawing's (`P5Modified` in `trains.py`), as solid parts and
stretched to her true 18.90 m by 3.26 m. The big spoked wheels, trucks, brakes, couplers and hoses are drawn anew. x is
forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import brakes, jumper, knuckle, sand_pipe
from old_drawing import Old
from train_kit import REST, Paint, Train, around, rect
from train_parts import nut

DARK = Paint((52, 52, 52), "iron")
TREAD = Paint((140, 137, 134), "iron")
CUP = Paint((104, 103, 102), "iron")
FRAME = Paint((62, 63, 63), "iron")
GLASSES = {(44, 52, 68), (66, 78, 102)}

LONG, WIDE, TALL = 1.24, 1.14, 1.05
DRIVERS = (-3.05, 0.0, 3.05)
R, SMALL = 0.914, 0.457
TRUCKS = (-7.5, -5.49, 5.49, 7.5)
GOLD = Paint((244, 200, 92))
SKIN = Paint((97, 111, 111))
SPREAD = (-4.234, -3.398, -2.57, -1.8, -1.073, -0.094, 0.569, 1.174, 1.8, 2.426, 3.01, 3.607)
"""Where the letters of the railroad's name stand along her side as one reads it."""


def _name(t: Train) -> None:
    for name, way in (("right", 1), ("left", -1)):
        y = -way * (1.405 * WIDE + 0.002)
        for letter, x in zip("PENNSYLVANIA", SPREAD, strict=True):
            t.lettering(letter, name, y, (way * x * LONG, 1.459), 0.29, GOLD, "slab", bold=0.015)
        for x in (-5.278, 5.134):
            t.lettering("4744", name, y, (way * x * LONG, 1.459), 0.27, GOLD, "slab", bold=0.01)


def _door(t: Train, way: int) -> None:
    """The door in the nose, closed, and her number on the keystone on it."""
    x = way * 6.861 * LONG
    side = "front" if way > 0 else "back"
    t.sheet("front", rect(-0.3, 0.3, 1.66, 3.63), (x - way * 0.02, x), SKIN)
    t.lettering(
        "4744", side, way * (6.873 * LONG + 0.002), (0.0, 2.725), 0.085, GOLD, "slab", bold=0.01
    )


def _wheels(t: Train) -> None:
    for x in DRIVERS:
        t.wheels(x, R, DARK, 12, TREAD, TREAD, spoke=(0.1, 0.075), boss=0.24, sides=68, thick=0.08)
        t.box((x - 0.7, x + 0.7), (-0.58, 0.58), (0.36, 1.35), DARK, 0.04)
        with t.both_sides():
            for p in around((x, 0.812, R), (0, 1, 0), 0.5, 6):
                line = [(0.0, 0.1), (0.05, 0.1), (0.06, 0.07), (0.06, 0.0)]
                t.turned(p, (p.x, 9, p.z), line, CUP, 16, caps=False)
                nut(t, (p.x, 0.872, p.z), (0, 1, 0), CUP, 0.022)
    for x in TRUCKS:
        t.wheels(x, SMALL, DARK, 0, TREAD, TREAD, sides=44, boss=0.12, thick=0.055)
    brakes(t, DRIVERS, R, hung=0.4, pull=0.32)
    sand_pipe(t, DRIVERS[2], 1.3, R)
    sand_pipe(t, DRIVERS[0], 1.3, R, -1)
    t.box((-8.4, 8.4), (-0.5, 0.5), (0.7, 1.25), FRAME, 0.02)


def engine() -> Train:
    """No. 4744, her rear pantograph up."""
    t = Train()
    glass = lambda rgb, look: look.as_("glass") if rgb in GLASSES else look
    Old("eng_p5a", (LONG, WIDE, TALL)).draw(t, skip={"_running_gear", "_name"}, paint=glass)
    _name(t)
    for way in (1, -1):
        _door(t, way)
    Old("eng_p5a", (LONG, 1.08, R / 0.662)).draw(t, only={"_driving_box", "_spring"})
    Old("eng_p5a", (LONG, 1.08, SMALL / 0.377)).draw(t, only={"_cast_frame"})
    _wheels(t)
    for way in (1, -1):
        knuckle(t, way * 8.95, 0.88, way)
        for y in (-0.42, 0.42):
            jumper(t, way * 9.0, y, 0.92, way, 0.45)
    t.grime(0.32, 1.2)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_p5a", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
