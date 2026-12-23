"""The German railways' express electric 101 012 of 1996, by Adtranz, in traffic red under a grey roof.

A first pass: shape, colours and lettering are the old game's drawing's (`Class101` in `trains.py`), as solid parts and
stretched to her true 19.10 m. The bogies with their wheels, springs and dampers, brakes, the one-armed pantographs, couplings
and hoses are drawn anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import axlebox, bogie_side, coil_spring, damper, jumper, sand_pipe, single_arm
from old_drawing import Old, glassy
from train_kit import REST, Paint, Train, rounded
from train_parts import screw_coupling

DARK = Paint((50, 52, 55), "iron")
FRAME = Paint((92, 96, 100), "iron")
TREAD = Paint((146, 143, 140), "iron")
PAN = Paint((96, 100, 106))
PORCELAIN = Paint((150, 84, 60), "gloss")

LONG = 1.213
MIDDLES = (5.48, -5.48)
R, HALF = 0.625, 1.325


def _bogies(t: Train) -> None:
    for middle in MIDDLES:
        with t.moved(middle):
            for u in (-HALF, HALF):
                t.wheels(u, R, DARK, 0, TREAD, TREAD, sides=60, boss=0.18, thick=0.07)
                t.box((u - 0.5, u + 0.5), (-0.6, 0.6), (0.24, 1.0), DARK, 0.05)
            t.box((-0.35, 0.35), (-1.1, 1.1), (0.55, 0.95), FRAME, 0.03)
            shape = rounded(
                [(-2.0, 0.72), (-1.75, 0.95), (-0.75, 0.95), (-0.45, 0.72), (0.45, 0.72), (0.75, 0.95), (1.75, 0.95), (2.0, 0.72), (1.75, 0.68), (0.8, 0.68), (0.5, 0.46), (-0.5, 0.46), (-0.8, 0.68), (-1.75, 0.68)],
                0.05, 3,
            )  # fmt: skip
            with t.both_sides():
                bogie_side(t, shape, (1.0, 1.12), FRAME)
                for u in (-HALF, HALF):
                    axlebox(t, u, R, (0.92, 1.16), 0.34, 0.36, FRAME, round_=True)
                    for v in (-0.3, 0.3):
                        coil_spring(t, (u + v, 1.06, R - 0.05), 0.26, 0.075, 4, 0.018, DARK)
                for v in (-0.2, 0.2):
                    coil_spring(t, (v, 1.1, 0.72), 0.42, 0.11, 5, 0.024, DARK)
                damper(t, (0.55, 1.18, 0.62), (1.35, 1.2, 0.86), 0.045, DARK)
    for middle in MIDDLES:
        way = 1 if middle > 0 else -1
        sand_pipe(t, middle + way * HALF, 1.0, R, way)


def engine() -> Train:
    """101 012, her rear pantograph up."""
    t = Train()
    Old("eng_db101", (LONG, 1.0, 1.0)).draw(t, made={"_pan"}, paint=glassy)
    _bogies(t)
    single_arm(t, -3.94 * LONG, 3.81, -1, PAN, PORCELAIN, 1.6, lower=1.75, upper=1.95, head=0.98)
    single_arm(t, 3.94 * LONG, 3.81, 1, PAN, PORCELAIN, head=0.98, folded=True)
    for way in (1, -1):
        screw_coupling(t, way * 8.98, 1.05, way, FRAME)
        for y in (-0.42, 0.42):
            jumper(t, way * 9.0, y, 0.92, way, 0.42)
    t.grime(0.22, 1.1)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_db101", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
