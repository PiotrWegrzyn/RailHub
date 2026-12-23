"""Amtrak's General Electric E60 No. 972 of 1974, a heavy American electric in white with red and blue stripes under a black
roof, on two trucks of three axles.

A first pass: shape, colours and lettering are the old game's drawing's (`AmtrakE60` in `trains.py`), as solid parts and
stretched to her true 21.72 m by 3.23 m. The wheels, springs, brakes, both one-armed pantographs, couplers and hoses are drawn
anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import brakes, coil_spring, jumper, knuckle, sand_pipe, single_arm
from old_drawing import Old, glassy
from train_kit import REST, Paint, Train

DARK = Paint((44, 45, 49), "iron")
FRAME = Paint((58, 59, 63), "iron")
TREAD = Paint((146, 143, 140), "iron")
SILVER = Paint((176, 180, 184))
BLACK = Paint((60, 60, 66))
PORCELAIN = Paint((150, 84, 60), "gloss")
WHITE = Paint((240, 240, 236))
JET = Paint((24, 24, 28))

LONG, WIDE = 1.166, 1.114
AXLES = tuple(way * x * LONG for way in (1, -1) for x in (4.003, 5.76, 7.517))
R = 0.508


def _trucks(t: Train) -> None:
    for x in AXLES:
        t.wheels(x, R, DARK, 0, TREAD, TREAD, sides=52, boss=0.15, thick=0.06)
        t.box((x - 0.55, x + 0.55), (-0.6, 0.6), (0.2, 1.05), DARK, 0.05)
    with t.both_sides():
        for x in AXLES:
            for u in (-0.36, 0.36):
                coil_spring(t, (x + u, 1.2, 0.62), 0.4, 0.09, 5, 0.02, FRAME)
    brakes(t, AXLES[:3], R, way=-1, hung=0.35, pull=0.26)
    brakes(t, AXLES[3:], R, way=1, hung=0.35, pull=0.26)
    sand_pipe(t, AXLES[2], 1.1, R)
    sand_pipe(t, AXLES[5], 1.1, R, -1)


def engine() -> Train:
    """No. 972, one pantograph up and the other folded."""
    t = Train()

    def roof(low, high) -> bool:
        return not (high.z > 3.9 or low.y < -0.35 or high.y - low.y > 0.7) and low.x < 2.2 * LONG

    Old("eng_e60", (LONG, WIDE, 1.0)).draw(
        t, skip={"_bogies", "_pantographs", "_front_letters", "_board"}, paint=glassy
    )
    Old("eng_e60", (LONG, WIDE, 1.0)).draw(t, only={"_pantographs"}, where=roof)
    Old("eng_e60", (LONG, 1.06, R / 0.49)).draw(t, only={"_bogies"})
    _trucks(t)
    for way, name in ((1, "front"), (-1, "back")):
        nose, brow = way * 8.905 * LONG, way * 8.532 * LONG
        for paint, bold, proud in ((WHITE, 0.05, 0.003), (JET, 0.0, 0.007)):
            t.lettering(
                "Amtrak", name, nose, (0.0, 2.405), 0.27, paint, "gill", depth=proud, bold=bold
            )
        for y in (-0.72, 0.72):
            t.lettering("972", name, brow, (y * WIDE, 3.735), 0.19, WHITE, "gill", bold=0.01)
    single_arm(t, 2.95 * LONG, 3.62, -1, BLACK, PORCELAIN, 1.55, lower=1.75, upper=2.0, head=0.98)
    single_arm(t, 5.35 * LONG, 3.62, 1, SILVER, PORCELAIN, head=0.98, folded=True)
    for way in (1, -1):
        knuckle(t, way * 10.25, 0.88, way)
        for y in (-0.45, 0.45):
            jumper(t, way * 10.33, y, 0.95, way, 0.45)
    t.grime(0.28, 1.1)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_e60", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
