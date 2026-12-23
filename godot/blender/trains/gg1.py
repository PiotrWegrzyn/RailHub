"""The Pennsylvania Railroad's GG1 No. 4935 of 1935, the long welded electric Raymond Loewy styled, in Brunswick green with five
gold lines.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`GG1` in `trains.py`), as solid parts. The
wheels with their quill drives, the springs, brakes, couplers and what hangs between her frames are drawn anew. x is forward,
y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import brakes, jumper, knuckle, sand_pipe
from old_drawing import Old
from train_kit import REST, Paint, Train, around
from train_parts import nut

IRON = Paint((66, 64, 63), "iron")
DARK = Paint((40, 39, 39), "iron")
TREAD = Paint((140, 137, 134), "iron")
CUP = Paint((104, 101, 100), "iron")
GLASSES = {(44, 52, 68), (66, 78, 102)}

DRIVERS = (5.7, 3.62, 1.536, -1.536, -3.62, -5.7)
TRUCKS = (10.515, 8.096, -8.096, -10.515)


def _wheels(t: Train) -> None:
    for x in DRIVERS:
        t.wheels(
            x, 0.724, DARK, 12, TREAD, TREAD, spoke=(0.09, 0.07), boss=0.2, sides=60, thick=0.075
        )
        t.box((x - 0.55, x + 0.55), (-0.6, 0.6), (0.34, 1.1), DARK, 0.03)
        with t.both_sides():
            for p in around((x, 0.812, 0.724), (0, 1, 0), 0.4, 6):
                t.turned(
                    p,
                    (p.x, 9, p.z),
                    [(0.0, 0.085), (0.05, 0.085), (0.06, 0.06), (0.06, 0.0)],
                    CUP,
                    16,
                    caps=False,
                )
                nut(t, (p.x, 0.872, p.z), (0, 1, 0), CUP, 0.02)
    for x in TRUCKS:
        t.wheels(x, 0.456, DARK, 0, TREAD, TREAD, sides=44, boss=0.12, thick=0.055)
    for xs, way in ((DRIVERS[:3], -1), (DRIVERS[3:], 1)):
        brakes(t, xs, 0.724, way=way, hung=0.4, pull=0.3)
    for x, way in ((DRIVERS[0], 1), (DRIVERS[2], -1), (DRIVERS[3], 1), (DRIVERS[5], -1)):
        sand_pipe(t, x, 1.15, 0.724, way)


def engine() -> Train:
    """No. 4935, her rear pantograph up."""
    t, old = Train(), Old("eng_gg1")
    old.draw(t, paint=lambda rgb, look: look.as_("glass") if rgb in GLASSES else look)
    _wheels(t)
    for way in (1, -1):
        knuckle(t, way * 11.75, 0.88, way)
        for y in (-0.42, 0.42):
            jumper(t, way * 11.86, y, 0.92, way, 0.45)
    t.grime(0.3, 1.2)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_gg1", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
