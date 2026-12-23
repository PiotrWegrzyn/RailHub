"""The Polish State Railways' heavy freight electric ET22 of 1969, built by Pafawag in Wroclaw on two bogies of three axles,
pale blue over petrol with a yellow front.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`Et22` in `trains.py`), as solid parts. The
wheels, coil springs, what stands between the bogies' frames, brakes, the diamond pantographs, couplings and hoses are drawn
anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import brakes, coil_spring, diamond, jumper, sand_pipe
from old_drawing import Old, glassy
from train_kit import REST, Paint, Train
from train_parts import screw_coupling

DARK = Paint((46, 47, 52), "iron")
FRAME = Paint((78, 80, 84), "iron")
TREAD = Paint((140, 137, 134), "iron")
RED = Paint((206, 44, 40))
PORCELAIN = Paint((206, 200, 190), "gloss")

AXLES = (-6.899, -5.149, -3.4, 3.4, 5.149, 6.899)
SPRINGS = (2.817, 3.983, 4.566, 5.733, 6.316, 7.482)
R = 0.625


def _bogies(t: Train) -> None:
    for x in AXLES:
        t.wheels(x, R, DARK, 0, TREAD, TREAD, sides=60, boss=0.18, thick=0.07)
        t.box((x - 0.48, x + 0.48), (-0.6, 0.6), (0.24, 1.0), DARK, 0.05)
    with t.both_sides():
        for x in SPRINGS:
            for way in (1, -1):
                coil_spring(t, (way * x, 1.0, 0.62), 0.36, 0.085, 5, 0.019, FRAME)
    for xs, way in ((AXLES[:3], 1), (AXLES[3:], -1)):
        brakes(t, xs, R, way=way, hung=0.35, pull=0.3)
    for x, way in ((AXLES[5], 1), (AXLES[0], -1)):
        sand_pipe(t, x, 1.1, R, way)


def engine() -> Train:
    """An ET22, her front pantograph up."""
    t, old = Train(), Old("eng_et22")
    old.draw(t, skip={"_collector", "_coil"}, paint=glassy)
    _bogies(t)
    for x, up, knee in ((5.4, 1.22, 1.75), (-5.4, 0.14, 1.95)):
        diamond(t, x, 3.96, RED, PORCELAIN, up, 0.95, 0.6, knee, 0.98)
    for way in (1, -1):
        screw_coupling(t, way * 8.98, 1.05, way, FRAME)
        for y in (-0.42, 0.42):
            jumper(t, way * 9.0, y, 0.98, way, 0.42)
    t.grime(0.3, 1.1)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_et22", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
