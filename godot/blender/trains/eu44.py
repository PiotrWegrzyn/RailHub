"""PKP Intercity's Husarz EU44-010 of 2009, a Siemens Taurus for all of Europe's voltages, silver and blue with orange lines.

A first pass: shape, colours and lettering are the old game's drawing's (`Taurus` in `trains.py`), as solid parts and stretched
to her true 19.58 m by 3.02 m. The wheels, springs and dampers, brakes, couplings and hoses are drawn anew. x is forward, y to
her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import coil_spring, damper, jumper, sand_pipe
from old_drawing import Old, glassy
from train_kit import REST, Paint, Train
from train_parts import screw_coupling

DARK = Paint((56, 52, 48), "iron")
FRAME = Paint((92, 84, 74), "iron")
TREAD = Paint((146, 143, 140), "iron")
INK = Paint((34, 62, 176))

LONG, WIDE = 1.197, 1.049
AXLES = (6.448, 3.449, -3.449, -6.448)
R = 0.575


def _bogies(t: Train) -> None:
    for x in AXLES:
        t.wheels(x, R, DARK, 0, TREAD, TREAD, sides=60, boss=0.17, thick=0.065)
        t.box((x - 0.55, x + 0.55), (-0.6, 0.6), (0.22, 0.95), DARK, 0.05)
        with t.both_sides():
            for u in (-0.38, 0.38):
                coil_spring(t, (x + u, 1.1, 0.56), 0.3, 0.085, 4, 0.02, FRAME)
    for middle in (4.95, -4.95):
        t.box((middle - 0.4, middle + 0.4), (-1.1, 1.1), (0.5, 0.9), DARK, 0.03)
        with t.both_sides():
            for u in (-0.22, 0.22):
                coil_spring(t, (middle + u, 1.2, 0.55), 0.42, 0.11, 5, 0.024, FRAME)
            damper(t, (middle + 0.6, 1.3, 0.6), (middle + 1.3, 1.32, 0.86), 0.045, FRAME)
    sand_pipe(t, AXLES[0], 0.95, R)
    sand_pipe(t, AXLES[3], 0.95, R, -1)


def engine() -> Train:
    """EU44-010, one of her pantographs up."""
    t = Train()
    Old("eng_eu44", (LONG, WIDE, 1.0)).draw(t, skip={"_bogie", "_italic"}, paint=glassy)
    for name, way in (("right", 1), ("left", -1)):
        with t.bent(lambda p, way=way: (p.x + way * 0.2 * (p.z - 1.91), p.y, p.z)):
            t.lettering(
                "PKP INTERCITY",
                name,
                -way * 1.4685,
                (-way * 0.253, 1.912),
                0.25,
                INK,
                "gill",
                length=2.36,
                bold=0.008,
            )
    Old("eng_eu44", (LONG, 1.0, R / 0.518)).draw(t, only={"_bogie"}, made={"_coil"})
    _bogies(t)
    for way in (1, -1):
        screw_coupling(t, way * 9.2, 1.05, way, DARK)
        for y in (-0.42, 0.42):
            jumper(t, way * 9.22, y, 0.92, way, 0.42)
    t.grime(0.22, 1.1)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_eu44", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
