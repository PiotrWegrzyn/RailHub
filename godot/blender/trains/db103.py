"""The German Federal Railway's 103 of 1970 in cream and red, the fastest engine of its day, on two bogies of three axles.

A first pass: shape, colours and lettering are the old game's drawing's (`Class103` in `trains.py`), as solid parts and
stretched to her true 19.50 m by 3.09 m. The wheels and brake discs, springs, what stands between the bogies' frames, the
one-armed pantographs, couplings and hoses are drawn anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import brakes, coil_spring, jumper, single_arm
from old_drawing import Old, glassy
from train_kit import REST, Paint, Train
from train_parts import screw_coupling

DARK = Paint((50, 52, 55), "iron")
FRAME = Paint((74, 77, 80), "iron")
TREAD = Paint((146, 143, 140), "iron")
RED = Paint((206, 46, 36))
PORCELAIN = Paint((150, 84, 60), "gloss")

LONG, WIDE = 1.156, 1.058
AXLES = tuple(way * x for way in (1, -1) for x in (2.46, 4.63, 6.81))
R = 0.625


def _bogies(t: Train) -> None:
    for x in AXLES:
        t.wheels(x, R, DARK, 0, TREAD, TREAD, sides=60, boss=0.18, thick=0.07)
        t.box((x - 0.55, x + 0.55), (-0.6, 0.6), (0.24, 1.0), DARK, 0.05)
    with t.both_sides():
        for x in AXLES:
            for u in (-0.42, 0.42):
                coil_spring(t, (x + u, 1.02, 0.6), 0.36, 0.08, 5, 0.018, FRAME)
    brakes(t, AXLES[:3], R, way=-1, hung=0.35, pull=0.3)
    brakes(t, AXLES[3:], R, way=1, hung=0.35, pull=0.3)


def engine() -> Train:
    """A 103, her rear pantograph up."""
    t = Train()
    Old("eng_db103", (LONG, WIDE, 1.0)).draw(t, skip={"_bogie"}, made={"_pan"}, paint=glassy)
    Old("eng_db103", (LONG, 1.02, R / 0.526)).draw(t, only={"_bogie"})
    _bogies(t)
    single_arm(t, -4.55, 4.12, -1, RED, PORCELAIN, 1.35, head=0.98)
    single_arm(t, 4.55, 4.12, 1, RED, PORCELAIN, head=0.98, folded=True)
    for way in (1, -1):
        screw_coupling(t, way * 9.1, 1.05, way, FRAME)
        for y in (-0.42, 0.42):
            jumper(t, way * 9.12, y, 0.96, way, 0.42)
    t.grime(0.25, 1.1)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_db103", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
