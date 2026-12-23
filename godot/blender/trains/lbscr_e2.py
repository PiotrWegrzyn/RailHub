"""The London, Brighton and South Coast Railway's tank engine No. 100 of 1913, Billinton's class E2, in the Caledonian's sky
blue lined in cream, with red bands, valances and beams.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`BrightonTank` in `trains.py`), as solid parts.
The wheels and rods, the sides with their panels, letters and openings, the footplate, springs, brakes and smokebox door are
drawn anew. x is forward, y to her left and z up from the rails.
"""

import math
import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    Motion,
    backhead,
    brakes,
    cab_floor,
    sand_pipe,
    smokebox_door,
    steps,
)
from old_drawing import Old
from train_kit import COAL, REST, Outline, Paint, Train, rect
from train_parts import lined, side

BLUE = Paint((27, 124, 212), "gloss")
DEEP = Paint((16, 74, 124))
CREAM = Paint((250, 246, 226))
JET = Paint((20, 20, 24))
YELLOW = Paint((252, 214, 72))
RED = Paint((224, 54, 42), "gloss")
FRAME = Paint((40, 40, 45), "iron")
SMOKE = Paint((50, 50, 57), "matte")
TREAD = Paint((150, 146, 142), "iron")
FORGED = Paint((86, 84, 84), "iron")
INSIDE = Paint((150, 98, 58))
FLOOR = Paint((112, 86, 60), "matte")
RAIL = Paint((190, 194, 200), "metal")

Y = 1.242
AXLES = (-2.339, 0.076, 2.547)


def _bitten(u: tuple[float, float], v: tuple[float, float], bite: float):
    """The rings of a panel whose corners curve inwards, for `lined`."""

    def ring(d: float) -> Outline:
        r, out = bite + d, []
        spots = (
            (u[1] - d, v[0] + d, 1, -1),
            (u[1] - d, v[1] - d, 1, 1),
            (u[0] + d, v[1] - d, -1, 1),
            (u[0] + d, v[0] + d, -1, -1),
        )
        for x, z, a, b in spots:
            cx, cz = x + a * d, z + b * d
            reach = math.sqrt(max(0.0, r * r - d * d)) + 0.0
            turns = [k / 6 for k in range(7)]
            ends = ((x - a * (reach - d), z), (x, z - b * (reach - d)))
            start = math.atan2(ends[0][1] - cz, ends[0][0] - cx)
            stop = math.atan2(ends[1][1] - cz, ends[1][0] - cx)
            if a * b > 0:
                start, stop = stop, start
            sweep = (stop - start + math.pi) % math.tau - math.pi
            out += [
                (cx + r * math.cos(start + sweep * k), cz + r * math.sin(start + sweep * k))
                for k in turns
            ]
        return out

    return ring


def _sides(t: Train) -> None:
    """Her sides, tank, cab and bunker in one, with the openings of the cab in their yellow frames."""
    foot = [
        (-4.497, 1.24),
        (-4.13, 1.24),
        (-4.01, 1.28),
        (-3.9, 1.355),
        (-3.78, 1.436),
        (-3.66, 1.475),
        (1.52, 1.475),
    ]
    wall = [
        *foot,
        (1.52, 2.801),
        (-1.937, 2.801),
        (-1.937, 3.52),
        (-3.81, 3.52),
        (-3.81, 2.801),
        (-4.497, 2.801),
    ]
    hole = rect(-3.502, -2.355, 2.64, 3.446, 0.17, 5)
    inner = rect(-3.45, -2.407, 2.692, 3.394, 0.12, 5)
    lines = ((0.0, 0.026, CREAM), (0.026, 0.04, JET), (0.04, 0.066, CREAM), (0.066, 0.082, BLUE))
    for s in (-1, 1):
        name = "left" if s > 0 else "right"
        with side(t, s):
            t.sheet("side", wall, (Y - 0.03, Y), BLUE, [hole])
            t.sheet("side", wall, (Y - 0.034, Y - 0.03), INSIDE, [hole])
            t.sheet("side", hole, (Y - 0.036, Y + 0.012), YELLOW, [inner])
            with t.fine():
                t.box((-3.5, -3.02), (Y, Y + 0.003), (1.49, 2.62), DEEP.towards(BLUE, 0.55))
            for x in (-3.54, -2.98):
                t.pipe(
                    [(x, Y, 1.55), (x, Y + 0.05, 1.58), (x, Y + 0.05, 2.55), (x, Y, 2.58)],
                    0.014,
                    RAIL,
                    8,
                    0.02,
                )
        for u, v in (((-2.86, 1.39), (1.6, 2.7)), ((-4.42, -3.6), (1.6, 2.7))):
            lined(t, name, s * Y, _bitten(u, v, 0.075), lines, BLUE)
        for letter, x in zip("LBSC", (-1.429, -0.482, 0.473, 1.429), strict=True):
            t.lettering(
                letter,
                name,
                s * Y,
                (-0.735 + (-s) * x, 2.15),
                0.42,
                YELLOW,
                "gill",
                shade=JET,
                bold=0.012,
            )
        t.lettering("100", name, s * Y, (-4.01, 2.15), 0.26, YELLOW, "gill", shade=JET, bold=0.012)


def _running(t: Train) -> None:
    for x in AXLES:
        t.wheels(
            x, 0.687, BLUE, 13, TREAD, TREAD, spoke=(0.062, 0.042), boss=0.145, crank=0.26, angle=-45.0,
            weight=(80, 0.15), pin=0.09, sides=56, thick=0.065, flare=0.01,
        )  # fmt: skip
    m = Motion(AXLES, 0.687, 0.26, -45.0, AXLES[1], (3.2, 3.9, 0.3, 0.8, 0.25), 1.8, ground=BLUE)
    m.coupling(t, 0.05, 0.1, 0.105)
    t.box((-4.5, 4.5), (-0.56, 0.56), (0.5, 1.24), FRAME, 0.01)
    t.box((-3.6, 2.8), (-0.52, 0.52), (1.24, 1.7), FRAME, 0.01)
    brakes(t, AXLES, 0.687, hung=0.42, pull=0.24)
    sand_pipe(t, AXLES[2], 1.2, 0.687)
    sand_pipe(t, AXLES[0], 1.2, 0.687, -1)
    steps(t, 1.828, 1.33, (0.52, 0.95), 1.24, FORGED, 0.42)
    steps(t, -3.318, 1.33, (0.52, 0.95), 1.24, FORGED, 0.42)


def engine() -> Train:
    """No. 100, with her coal and water aboard."""
    t, old = Train(), Old("eng_lbscr_e2")

    def wanted(low: Vector, high: Vector) -> bool:
        door = (
            low.x > 4.03
            and high.x < 4.34
            and high.z < 3.3
            and low.z > 1.75
            and high.y - low.y < 1.3
        )
        coal = (
            high.z > 2.75
            and low.x > -4.45
            and high.x < -3.8
            and high.x - low.x > 0.05
            and high.y - low.y < 2.4
        )
        return not door and not coal

    old.draw(t, skip={"_chassis", "_sides", "_letters"}, where=wanted)
    _sides(t)
    _running(t)
    smokebox_door(t, 4.047, 2.437, 0.58, SMOKE, straps=(0.36, -0.36), front=0.73)
    cab_floor(t, (-3.79, -2.0), 1.2, 1.52, FLOOR)
    backhead(t, -2.12, 2.437, 0.76, 1.52, driver=-1, screw=False)

    def heap(x: float, y: float) -> float:
        return 2.72 + 0.24 * max(0.0, 1 - (y / 1.2) ** 2) ** 0.6

    t.coal((-4.46, -3.84), (-1.16, 1.16), heap, 31, (0.06, 0.12), COAL)
    t.grime(0.22, 1.0, soot=0.12, chimney=3.375)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_lbscr_e2", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
