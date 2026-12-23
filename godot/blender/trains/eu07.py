"""The Polish State Railways' EU07-001 of 1965, the "siodemka" Pafawag built in Wroclaw, in pale and dark green with an orange
beam.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`EU07` in `trains.py`), as solid parts. The
wheels, coil springs, what stands between the bogies' frames, brakes, the diamond pantographs, couplings and hoses are drawn
anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import brakes, coil_spring, damper, diamond, jumper, sand_pipe
from old_drawing import Old, glassy
from train_kit import REST, Paint, Train
from train_parts import screw_coupling

FRAME = Paint((92, 88, 84), "iron")
DARK = Paint((46, 44, 42), "iron")
TREAD = Paint((140, 137, 134), "iron")
SPRING = Paint((150, 134, 114), "iron")
RED = Paint((128, 48, 42))
PORCELAIN = Paint((214, 214, 204), "gloss")

AXLES = (-5.8, -2.75, 2.75, 5.8)
R = 0.625


def _bogies(t: Train) -> None:
    for x in AXLES:
        t.wheels(x, R, DARK, 0, TREAD, TREAD, sides=60, boss=0.18, thick=0.07)
        t.box((x - 0.5, x + 0.5), (-0.6, 0.6), (0.24, 1.0), DARK, 0.05)
    for middle in (-4.275, 4.275):
        t.box((middle - 0.35, middle + 0.35), (-1.1, 1.1), (0.5, 1.05), FRAME, 0.03)
        with t.both_sides():
            for u in (-0.26, 0.0, 0.26):
                coil_spring(t, (middle + u, 1.267, 0.262), 0.485, 0.095, 5, 0.021, SPRING)
            damper(t, (middle - 0.75, 1.24, 0.6), (middle - 0.75, 1.24, 1.15), 0.045, FRAME)
        brakes(t, (middle - 1.525,), R, way=-1, hung=0.35, pull=0.3)
        brakes(t, (middle + 1.525,), R, way=1, hung=0.35, pull=0.3)
    for x, way in ((AXLES[3], 1), (AXLES[0], -1)):
        sand_pipe(t, x, 1.1, R, way)


def engine() -> Train:
    """EU07-001, her rear pantograph up."""
    t, old = Train(), Old("eng_eu07")
    old.draw(t, made={"_diamond_pan", "_coil"}, paint=glassy)
    _bogies(t)
    for x, up, knee in ((-3.55, 1.25, 1.42), (3.55, 0.12, 1.72)):
        diamond(t, x, 4.02, RED, PORCELAIN, up, 0.8, 0.6, knee, 0.95)
    for way in (1, -1):
        screw_coupling(t, way * 7.33, 1.05, way, FRAME)
        for y in (-0.42, 0.42):
            jumper(t, way * 7.36, y, 0.98, way, 0.42)
    t.grime(0.3, 1.1)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_eu07", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
