"""The Polish State Railways' Ty2-559, one of the wartime 2-10-0s of 1942, as she stands before the AGH university in Krakow:
gloss black with red wheels in white tyres, with her tub tender.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`KrakowTy2` in `trains.py`), as solid parts.
The wheels, the motion with its valve gear, brakes, the backhead and the coal are drawn anew. x is forward, y to her left and
z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import Motion, backhead, brakes, cab_floor, sand_pipe, seat
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train
from train_parts import screw_coupling

RED = Paint((200, 34, 28), "gloss")
WHITE = Paint((240, 240, 234))
"""Her tyres are painted white, as engines on show are."""
TREAD = Paint((150, 146, 142), "iron")
BLACK = Paint((43, 45, 51), "gloss")
FRAME = Paint((34, 34, 38), "iron")
ROD = Paint((172, 176, 180))
FORGED = Paint((86, 84, 84), "iron")
FLOOR = Paint((112, 86, 60), "matte")
GLASSES = {(66, 78, 102), (44, 52, 68)}

R, THROW, ANGLE = 0.7, 0.33, 60.0
AXLES = (-4.032, -2.354, -0.685, 0.989, 2.661)


def _running(t: Train) -> None:
    for x in AXLES:
        driven = x == AXLES[2]
        t.wheels(
            x, R, RED, 15, TREAD, WHITE, spoke=(0.066, 0.045), boss=0.15, crank=THROW, angle=ANGLE,
            weight=(110 if driven else 80, 0.22 if driven else 0.13), pin=0.32 if driven else 0.09, sides=60, thick=0.065,
        )  # fmt: skip
    m = Motion(
        AXLES,
        R,
        THROW,
        ANGLE,
        AXLES[2],
        (3.281, 4.333, 1.1, 0.733, 0.36),
        2.76,
        paint=ROD,
        ground=RED,
    )
    m.coupling(t, 0.052, 0.105, 0.115)
    m.connecting(t, 1.0, 0.065, (0.15, 0.11), (0.15, 0.1))
    m.crossheads(t, 1.05, (1.98, 3.28), 0.2, 0.11, 0.05, single=True, plate=RED, carried=1.94)
    m.walschaerts(
        t, 1.17, (1.04, 1.24), 1.346, tall=0.5, drop=0.32, shaft=(0.96, 1.62), bracket=RED
    )
    brakes(t, AXLES, R, hung=0.4, pull=0.26, paint=RED)
    for x in (AXLES[4], AXLES[2]):
        sand_pipe(t, x, 1.6, R)
    t.box((-6.8, 6.1), (-0.56, 0.56), (0.45, 1.25), FRAME, 0.01)
    t.box((-4.5, 3.2), (-0.56, 0.56), (1.25, 2.15), FRAME, 0.01)
    t.wheels(
        5.297, 0.425, RED, 10, TREAD, WHITE, spoke=(0.048, 0.036), boss=0.1, sides=44, thick=0.055
    )
    with t.both_sides():
        t.sheet(
            "side",
            [(4.5, 0.5), (5.1, 0.3), (5.5, 0.3), (5.6, 0.62), (5.0, 0.72), (4.5, 0.66)],
            (0.57, 0.61),
            RED,
        )


def engine() -> Train:
    """Ty2-559 without her tender."""
    t, old = Train(), Old("eng_ty2")

    def glass(rgb: tuple[int, int, int], look: Paint) -> Paint:
        return look.as_("glass") if rgb in GLASSES else look

    old.draw(t, skip={"_chassis", "_motion", "_brakes"}, paint=glass)
    _running(t)
    cab_floor(t, (-6.7, -4.75), 1.3, 1.66, FLOOR)
    backhead(t, -5.2, 2.95, 0.98, 1.66, driver=-1)
    for y in (-1.1, 1.1):
        seat(t, -6.1, y, 1.66, 0.55)
    screw_coupling(t, 6.42, 1.06, 1, FORGED)
    t.grime(0.2, 1.0, soot=0.08, chimney=4.107)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    """Her tub-shaped tender on two trucks."""
    t, old = Train(), Old("tnd_ty2")
    old.draw(t, made={"_heap", "_dark_fill"})
    for x in (3.431, 1.502, -0.52, -2.448):
        t.wheels(x, 0.47, RED, 0, TREAD, WHITE, sides=44, boss=0.12, thick=0.055)
    t.box((-3.6, 3.85), (-0.56, 0.56), (0.45, 1.24), FRAME, 0.01)

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 1.6) / 2.5) ** 2)
        return 3.88 + 0.52 * along**0.6 * max(0.0, 1 - (y / 0.98) ** 2) ** 0.7

    t.coal((-0.88, 3.86), (-0.84, 0.84), heap, 52, (0.07, 0.15), COAL)
    brakes(t, (3.431, 1.502, -0.52, -2.448), 0.47, hung=0.35, pull=0.24, paint=RED)
    screw_coupling(t, -3.95, 1.06, -1, FORGED)
    t.grime(0.2, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_ty2", engine), ("tnd_ty2", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
