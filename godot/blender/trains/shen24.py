"""China Energy's Shen 24 of 2020, the most powerful electric engine there is: six sections of four axles coupled into one
106 metres long, white over slate with blue shoulders and a green hill across every joint.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`ShenSection` in `trains.py`), as solid parts.
The bogies with their wheels, springs and dampers, the one-armed pantographs, couplers and hoses are drawn anew. The leading
section is saved as the engine and the five behind her as `unit_shen24_0` to `unit_shen24_4`, the last three turned round. x
is forward, y to the left and z up from the rails.
"""

import sys
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import brakes, coil_spring, damper, jumper, knuckle, sand_pipe, single_arm
from old_drawing import Old, glassy
from train_kit import REST, Paint, Train

DARK = Paint((47, 52, 61), "iron")
FRAME = Paint((70, 77, 88), "iron")
TREAD = Paint((146, 143, 140), "iron")
RED = Paint((206, 46, 48))
PORCELAIN = Paint((142, 44, 40), "gloss")

AXLES = (5.65, 2.85, -3.35, -6.15)
R = 0.625


def _bogies(t: Train) -> None:
    for x in AXLES:
        t.wheels(x, R, DARK, 0, TREAD, TREAD, sides=60, boss=0.18, thick=0.07)
        t.box((x - 0.55, x + 0.55), (-0.6, 0.6), (0.24, 1.0), DARK, 0.05)
        with t.both_sides():
            for u in (-0.4, 0.4):
                coil_spring(t, (x + u, 1.22, 0.52), 0.52, 0.09, 6, 0.02, FRAME)
    for a, b in ((AXLES[1], AXLES[0]), (AXLES[3], AXLES[2])):
        middle = (a + b) / 2
        t.box((middle - 0.35, middle + 0.35), (-1.05, 1.05), (0.5, 0.95), DARK, 0.03)
        with t.both_sides():
            for u in (-0.26, 0.0, 0.26):
                coil_spring(t, (middle + u, 1.18, 0.66), 0.42, 0.1, 5, 0.022, FRAME)
            damper(t, (middle - 0.8, 1.27, 0.66), (middle - 0.15, 1.29, 0.92), 0.045, FRAME)
        brakes(t, (a,), R, way=-1, hung=0.35, pull=0.3)
        brakes(t, (b,), R, way=1, hung=0.35, pull=0.3)
    sand_pipe(t, AXLES[0], 1.0, R)


def section(old: str, arm: tuple[float, bool] | None, cab: bool, turned: bool) -> Train:
    """One section after the old drawing's, with an `arm` so far along, up or folded, and turned round if it runs backwards."""
    t = Train()
    with t.moved(turn=180.0 if turned else 0.0):
        Old(old).draw(t, made={"_arm_pantograph", "_coil", "coupler"}, paint=glassy)
        _bogies(t)
        if arm:
            single_arm(
                t,
                arm[0],
                4.02,
                1,
                RED,
                PORCELAIN,
                1.5,
                lower=1.7,
                upper=1.9,
                head=0.95,
                folded=not arm[1],
            )
        if cab:
            knuckle(t, 8.25, 0.88, 1)
            for y in (-0.5, 0.5):
                jumper(t, 8.3, y, 0.95, 1, 0.42)
    t.grime(0.28, 1.1)
    t.drop_hidden(20.0)
    return t


MADE = (
    ("eng_shen24", partial(section, "eng_shen24", (-4.6, True), True, False)),
    ("unit_shen24_0", partial(section, "unit_shen24_0", None, False, False)),
    ("unit_shen24_1", partial(section, "unit_shen24_1", (6.3, False), False, False)),
    ("unit_shen24_2", partial(section, "unit_shen24_1", (6.3, True), False, True)),
    ("unit_shen24_3", partial(section, "unit_shen24_0", None, False, True)),
    ("unit_shen24_4", partial(section, "eng_shen24", (-4.6, False), True, True)),
)
for name, make in MADE:
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
