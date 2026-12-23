"""LKAB's IORE of 2000, two electrics coupled back to back that take the longest ore trains of Europe from Kiruna to Narvik, in
blue over red: 134 Notviken ahead and 133 Narvik behind her.

A first pass: shape, colours and lettering are the old game's drawing's (`Iore` in `trains.py`), as solid parts and stretched
to their true 22.91 m by 2.95 m. The bogies with their wheels, springs and dampers, brakes, the one-armed pantographs, couplers
and hoses are drawn anew. x is forward, y to their left and z up from the rails.
"""

import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    axlebox,
    bogie_side,
    brakes,
    coil_spring,
    damper,
    jumper,
    knuckle,
    sand_pipe,
    single_arm,
)
from old_drawing import Old, glassy
from train_kit import REST, Paint, Train, rounded

DARK = Paint((44, 45, 49), "iron")
FRAME = Paint((66, 68, 72), "iron")
TREAD = Paint((146, 143, 140), "iron")
RED = Paint((206, 46, 40))
PORCELAIN = Paint((196, 190, 180), "gloss")
WHITE = Paint((240, 240, 236))

LONG, WIDE = 1.201, 1.017
MIDDLES = (5.62, -5.62)
R, HALF = 0.625, 1.92


def _bogies(t: Train) -> None:
    for middle in MIDDLES:
        with t.moved(middle):
            for u in (-HALF, 0.0, HALF):
                t.wheels(u, R, DARK, 0, TREAD, TREAD, sides=60, boss=0.18, thick=0.07)
                t.box((u - 0.5, u + 0.5), (-0.6, 0.6), (0.24, 1.05), DARK, 0.05)
            t.box((-2.4, 2.4), (-1.0, 1.0), (0.9, 1.1), FRAME, 0.03)
            shape = rounded(
                [
                    (-2.55, 0.82),
                    (-2.35, 1.12),
                    (2.35, 1.12),
                    (2.55, 0.82),
                    (1.4, 0.8),
                    (1.2, 0.62),
                    (0.7, 0.62),
                    (0.5, 0.8),
                    (-0.5, 0.8),
                    (-0.7, 0.62),
                    (-1.2, 0.62),
                    (-1.4, 0.8),
                ],
                0.05,
                3,
            )
            with t.both_sides():
                bogie_side(t, shape, (1.0, 1.14), FRAME)
                for u in (-HALF, 0.0, HALF):
                    axlebox(t, u, R, (0.92, 1.18), 0.36, 0.38, FRAME, round_=True)
                    for v in (-0.32, 0.32):
                        coil_spring(t, (u + v, 1.08, R - 0.06), 0.28, 0.08, 4, 0.02, DARK)
                damper(t, (0.45, 1.2, 0.75), (1.4, 1.22, 1.1), 0.05, DARK)
        way = 1 if middle > 0 else -1
        brakes(t, (middle - HALF, middle, middle + HALF), R, way=-way, hung=0.35, pull=0.3)
        sand_pipe(t, middle + way * HALF, 1.1, R, way)


def _half(t: Train, name: str, number: str) -> None:
    """One of the pair, her cab ahead."""

    def between(low: Vector, high: Vector) -> bool:
        return low.x > 7.9 or high.x < -10.4 or (low.x > -2.0 and high.x < 2.0)

    old = Old("eng_iore", (LONG, WIDE, 1.0))
    old.draw(
        t, skip={"_running_gear", "_pantograph"}, paint=glassy, kinds={"text"}, made={"coupler"}
    )
    old.draw(t, only={"_running_gear"}, where=between, made={"coupler"})
    _bogies(t)
    for y, side in ((1.455, "left"), (-1.455, "right")):
        for words, z in ((name, 2.563), (f"IORE {number}", 2.203)):
            t.lettering(words, side, y, (3.528 * LONG, z), 0.262, WHITE, "gill")
    t.lettering(number, "front", 8.91 * LONG, (0.0, 2.153), 0.343, WHITE, "gill")
    single_arm(t, -5.184 * LONG, 3.57, 1, RED, PORCELAIN, 1.6, lower=1.75, upper=1.95, head=0.98)
    single_arm(t, 5.184 * LONG, 3.57, 1, RED, PORCELAIN, head=0.98, folded=True)
    knuckle(t, 10.95, 1.06, 1)
    t.box((-10.97, -10.6), (-0.09, 0.09), (0.95, 1.12), DARK, 0.012)
    for y in (-0.5, 0.5):
        jumper(t, 10.9, y, 0.98, 1, 0.45)
        jumper(t, -10.72, y, 1.2, -1, 0.5)
    t.grime(0.3, 1.2)
    t.drop_hidden(20.0)


def leading() -> Train:
    t = Train()
    _half(t, "NOTVIKEN", "134")
    return t


def trailing() -> Train:
    t = Train()
    with t.moved(turn=180.0):
        _half(t, "NARVIK", "133")
    return t


for name, make in (("eng_iore", leading), ("unit_iore_0", trailing)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
