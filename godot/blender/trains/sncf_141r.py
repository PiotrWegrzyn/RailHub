"""The French National Railways' 141 R of 1945, one of the Mikados America built to set France's railways going again, in green
lined in red, with her tender.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`LiberationMikado` in `trains.py`), as solid
parts. The wheels, the motion with its valve gear, brakes, the backhead and the coal are drawn anew. x is forward, y to her
left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import Motion, backhead, brakes, cab_floor, sand_pipe, seat
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train
from train_parts import screw_coupling

GREEN = Paint((62, 95, 62), "gloss")
WHITE = Paint((206, 206, 198))
"""The painted edge of her tyres."""
TREAD = Paint((150, 146, 142), "iron")
FRAME = Paint((36, 36, 40), "iron")
ROD = Paint((180, 184, 190))
FORGED = Paint((86, 84, 84), "iron")
FLOOR = Paint((112, 86, 60), "matte")
GLASSES = {(66, 78, 102), (44, 52, 68)}

R, THROW, ANGLE = 0.825, 0.355, 60.0
AXLES = (-2.031, -0.271, 1.489, 3.249)


def _running(t: Train) -> None:
    for x in AXLES:
        driven = x == AXLES[1]
        t.wheels(
            x, R, GREEN, 9, TREAD, WHITE, spoke=(0.17, 0.15), boss=0.2, crank=THROW, angle=ANGLE,
            weight=(110 if driven else 80, 0.24 if driven else 0.15), pin=0.34 if driven else 0.1, sides=64, thick=0.07,
        )  # fmt: skip
    m = Motion(
        AXLES,
        R,
        THROW,
        ANGLE,
        AXLES[1],
        (4.3, 5.47, 1.16, 0.87, 0.36),
        3.0,
        paint=ROD,
        ground=GREEN,
    )
    m.coupling(t, 0.058, 0.13, 0.135)
    m.connecting(t, 1.02, 0.07, (0.17, 0.12), (0.17, 0.11))
    m.crossheads(t, 1.08, (2.5, 4.3), 0.22, 0.12, 0.06, single=True, plate=FRAME, carried=2.46)
    m.walschaerts(
        t, 1.21, (1.75, 1.42), 1.579, tall=0.56, drop=0.38, shaft=(1.66, 1.85), bracket=FRAME
    )
    brakes(t, AXLES, R, hung=0.42, pull=0.3)
    for x in (AXLES[3], AXLES[1]):
        sand_pipe(t, x, 1.8, R)
    t.box((-6.7, 6.4), (-0.56, 0.56), (0.5, 1.4), FRAME, 0.01)
    t.box((-2.7, 4.1), (-0.56, 0.56), (1.4, 1.85), FRAME, 0.01)
    t.wheels(5.85, 0.457, GREEN, 0, TREAD, WHITE, sides=44, boss=0.12, thick=0.055)
    t.wheels(-4.981, 0.533, GREEN, 0, TREAD, WHITE, sides=48, boss=0.13, thick=0.055)
    with t.both_sides():
        t.sheet(
            "side",
            [(5.0, 0.5), (5.66, 0.32), (6.04, 0.32), (6.14, 0.66), (5.5, 0.78), (5.0, 0.7)],
            (0.57, 0.61),
            FRAME,
        )


def engine() -> Train:
    """The engine without her tender."""
    t, old = Train(), Old("eng_sncf_141r")

    def glass(rgb: tuple[int, int, int], look: Paint) -> Paint:
        return look.as_("glass") if rgb in GLASSES else look

    old.draw(t, skip={"_chassis", "_motion"}, paint=glass)
    old.draw(
        t,
        only={"_chassis"},
        made={"_dark_fill"},
        where=lambda low, high: high.x < -3.0 and low.y * high.y > 0,
    )
    _running(t)
    cab_floor(t, (-7.05, -4.85), 1.4, 2.0, FLOOR, 8)
    backhead(t, -5.7, 3.05, 1.05, 2.0, driver=1)
    for y in (-1.2, 1.2):
        seat(t, -6.4, y, 2.0, 0.55)
    screw_coupling(t, 6.45, 1.06, 1, FORGED)
    t.grime(0.22, 1.0, soot=0.08, chimney=5.0)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    """Her tender on two cast trucks."""
    t, old = Train(), Old("tnd_sncf_141r")
    old.draw(t, made={"_heap", "_dark_fill"})
    for x in (3.527, 1.704, -1.203, -3.026):
        t.wheels(x, 0.5, GREEN, 0, TREAD, WHITE, sides=46, boss=0.12, thick=0.055)
    t.box((-3.9, 4.1), (-0.56, 0.56), (0.5, 1.2), FRAME, 0.01)

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 1.8) / 2.6) ** 2)
        return 3.86 + 0.56 * along**0.6 * max(0.0, 1 - (y / 1.12) ** 2) ** 0.7

    t.coal((-0.7, 4.1), (-0.99, 0.99), heap, 53, (0.07, 0.15), COAL)
    brakes(t, (3.527, 1.704, -1.203, -3.026), 0.5, hung=0.35, pull=0.26)
    screw_coupling(t, -4.1, 1.06, -1, FORGED)
    t.grime(0.22, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_sncf_141r", engine), ("tnd_sncf_141r", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
