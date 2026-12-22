"""LNWR No. 578, one of the DX Goods built from 1858 on, and her tender.

After the photo of her and those of three of her sisters, each measured through a camera of its own, and after the old
game's drawing of her.
"""

import math
import random
import sys
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mathutils import Vector, noise
from train_kit import (
    BLACK,
    BRASS,
    COAL,
    COPPER,
    IRON,
    SMOKEBOX,
    STEEL,
    Paint,
    Train,
    arc,
    around,
    circle,
    curved,
    patches,
    rect,
    rounded,
    spaced,
    strung,
)

type Line = list[tuple[float, float]]
type Point = Sequence[float]

GREEN = Paint((50, 98, 66))
DIM = GREEN.shaded(0.72)
GILT = Paint((240, 212, 130))
LINE = Paint((18, 18, 22))
BEAM_RED = Paint((178, 38, 33))
PLATE = Paint((46, 46, 50))
WORN = Paint((92, 92, 94), "iron")
RODS = Paint((184, 188, 194), "iron")
SEAT_BRASS = Paint((222, 180, 92), "metal")
BRIGHT_BRASS = Paint((232, 196, 112), "metal")
SOOT = Paint((10, 10, 11), "matte")
PLANK = Paint((128, 98, 70), "matte")
FIRE = Paint((244, 128, 44))

BOILER = (1.883, 0.643)
BANDS = (0.824, -0.276, -1.196)
SMOKE, BOX = 0.682, (1.974, 2.752)
"""The smokebox's radius about the boiler's middle, and its ends."""
FLANK = [(0.6, 1.13), (0.575, 1.18), (0.563, 1.26), (0.56, 1.36), (0.566, 1.45)]
"""Half the smokebox from its foot to where it rounds over, (y, z)."""
CHIMNEY, DOME, VALVES = 2.179, 0.171, -1.83
FIREBOX, CASE = (-2.791, -1.2195), 0.648
"""The firebox's cladding: its ends and half its width, a little more than the boiler's."""
WHEELS, WHEEL = (1.834, -0.376, -2.891), 0.787
THROW, CRANK = 0.306, 281.3
ENDS, DECK, HALF = (-3.816, 3.205), 1.13, 1.036
"""The running plate: its ends, its top and half its width."""
COVER, FACE = 0.838, 0.9
"""The splashers: how far from the axle they stand, and their outer face."""
ARCH, BROW = 0.513, 1.026
"""The small ones in front of them, which the crank pins turn under."""
SHEET, SIDE, TOP = (-3.646, -1.78), 0.985, 2.19
"""The side sheets of the footplate, up to where they round to the front, their outer face and top."""

# The tender, about its own middle.
TOPS = Paint((58, 58, 62))
WOOD = Paint((132, 96, 64), "matte")
SPRINGS = Paint((92, 94, 98), "iron")
AXLES, SMALL = (2.1, 0.085, -1.8), 0.572
TANK, WALL, ARM = (-2.315, 2.987), 0.964, 0.554
"""The tank: its ends, half its width, and half the width of the space for coal between its arms."""
FOOT, LID, BEND = 1.19, 2.105, 0.249
"""The tank's foot and top, and how round its front corners are."""
FRAME, FLOOR = 1.024, 1.125
"""The outer face of the tender's frames, and the floor in front of its tank."""


def on_boiler(x: float, turn: float, out: float = 0.0) -> Vector:
    """A spot on the boiler, `turn` degrees from its top to the left."""
    a = math.radians(turn)
    r = BOILER[1] + out
    return Vector((x, r * math.sin(a), BOILER[0] + r * math.cos(a)))


def from_boiler(p: Vector) -> tuple[float, float, float]:
    return (0.0, p.y, p.z - BOILER[0])


def hood(x: float, r: float, n: int = 28) -> Line:
    """The line of a cover round over an axle, from the running plate in front of it to that behind it."""
    a = math.degrees(math.asin((DECK - WHEEL) / r))
    return arc(x, WHEEL, r, a, 180.0 - a, n)


def slot(x: float, r: float, half: float, start: float, end: float) -> Line:
    """A long hole bent about an axle, round at both ends."""
    line = arc(x, WHEEL, r + half, start, end, 10)
    for turn, first in ((end, end), (start, start + 180.0)):
        a = math.radians(turn)
        middle = (x + r * math.cos(a), WHEEL + r * math.sin(a))
        line += arc(*middle, half, first, first + 180.0, 6)
        if turn == end:
            line += arc(x, WHEEL, r - half, end, start, 10)
    return line


# Wheels, rods and what lies under the running plate


def wheels(t: Train) -> list[dict[int, tuple[float, float]]]:
    """Three pairs of wheels as big as each other, an arm forged on each out to its pin."""

    def dress() -> None:
        hub = [(0.1, 0.196), (0.16, 0.196), (0.168, 0.188), (0.168, 0.118), (0.156, 0.112)]
        t.turned((0, 0, 0), (0, 1, 0), hub, GREEN, 32, caps=False)
        end = [(0.156, 0.112), (0.151, 0.075), (0.157, 0.05), (0.166, 0.046), (0.167, 0.0)]
        t.turned((0, 0, 0), (0, 1, 0), end, WORN, 24, caps=False)
        lean = math.degrees(math.acos((0.19 - 0.084) / THROW))
        arm = arc(0, 0, 0.19, lean, 360.0 - lean, 20) + arc(THROW, 0, 0.084, -lean, lean, 10)
        t.sheet("side", arm, (0.1, 0.163), GREEN, bevel=0.008)
        with t.fine():
            ring = [(0.163, 0.07), (0.17, 0.068), (0.174, 0.052)]
            t.turned((THROW, 0, 0), (THROW, 1, 0), ring, GREEN, 20)
            for r in (0.182, 0.13):
                line = [(0.1675, r), (0.1695, r - 0.002), (0.1675, r - 0.004)]
                t.turned((0, 0, 0), (0, 1, 0), line, GREEN.shaded(1.5), 32, caps=False)
            t.turned((0, 0, 0), (0, 1, 0), [(0.1672, 0.009), (0.1672, 0.0)], SOOT, 10, caps=False)
            line = [(0.1165, 0.694), (0.1165, 0.686)]
            t.turned((0, 0, 0), (0, 1, 0), line, GREEN.shaded(1.6), 56, caps=False)

    pins = []
    for k, x in enumerate(WHEELS):
        pins.append(
            t.wheels(
                x,
                WHEEL,
                GREEN,
                16,
                tyre=WORN,
                rim=Paint((38, 38, 42)),
                spoke=(0.052, 0.036),
                boss=0.194,
                crank=THROW,
                angle=CRANK,
                pin=0.135,
                left=-90.0,
                skew=11.25,
                web=False,
                sides=60,
                dress=dress,
                axle=k != 1,
            )
        )
    return pins


def rods(t: Train, pins: list[dict[int, tuple[float, float]]]) -> None:
    """A rod between the first two pins and one behind it that hangs on a joint of the first, with a square strap at
    every pin."""
    for s in (-1, 1):
        front, middle, back = (p[s][0] for p in pins)
        z = pins[0][s][1]
        joint = middle - 0.185
        for a, b in ((middle, front), (back, joint)):
            half = (a + b) / 2
            line = [(a, z - 0.04), (half, z - 0.046), (b, z - 0.04)]
            line += [(b, z + 0.04), (half, z + 0.046), (a, z + 0.04)]
            t.sheet("side", line, (s * 0.888, s * 0.932), RODS, bevel=0.006)
        for x, way in ((front, -1), (middle, 1), (back, 1)):
            strap(t, s, x, z, way, x == back)
        fork = rounded(
            [
                (middle - 0.1, z - 0.058),
                (middle - 0.1, z + 0.058),
                (joint - 0.062, z + 0.058),
                (joint - 0.062, z - 0.058),
            ],
            (0.0, 0.0, 0.05, 0.05),
        )
        t.sheet("side", fork, (s * 0.874, s * 0.946), RODS, bevel=0.006)
        bolt = [(0.0, 0.036), (0.01, 0.036), (0.013, 0.026), (0.02, 0.024), (0.022, 0.0)]
        t.turned((joint, s * 0.946, z), (joint, s * 9, z), bolt, WORN, 16)


def strap(t: Train, s: int, x: float, z: float, way: int, last: bool) -> None:
    """The end of a rod on a pin: a strap round two brasses, drawn tight by a cotter on the side the rod goes, `way`, and
    a brass cup of oil on top."""
    high = 0.096
    if last:
        shape = [(x + 0.108, z - high), (x + 0.108, z + high), *arc(x, z, high, 90.0, 270.0, 10)]
    else:
        shape = rounded(rect(x - 0.11, x + 0.11, z - high, z + high), 0.016, 2)
    t.sheet("side", shape, (s * 0.869, s * 0.95), RODS, bevel=0.007)
    t.box((x - 0.05, x + 0.05), (s * 0.95, s * 0.955), (z - 0.06, z + 0.06), BRASS, 0.003)
    pin = [(0.0, 0.042), (0.012, 0.042), (0.016, 0.034), (0.02, 0.012), (0.018, 0.0)]
    t.turned((x, s * 0.953, z), (x, s * 9, z), pin, STEEL, 18)
    with t.fine():
        key = x + way * 0.078
        t.box((key - 0.011, key + 0.011), (s * 0.897, s * 0.923), (z - 0.14, z + 0.13), WORN, 0.003)
        t.box(
            (key + way * 0.012, key + way * 0.026),
            (s * 0.897, s * 0.923),
            (z - 0.118, z + 0.118),
            WORN,
            0.002,
        )
        cup = [(0.0, 0.017), (0.012, 0.017), (0.016, 0.024), (0.045, 0.026), (0.052, 0.023)]
        cup += [(0.057, 0.014), (0.07, 0.012), (0.073, 0.0)]
        t.turned(
            (x - way * 0.03, s * 0.91, z + high), (x - way * 0.03, s * 0.91, 9), cup, BRASS, 12
        )
        t.bolts([(x - way * 0.078, s * 0.95, z)], (0, s, 0), RODS, 0.013)


def frames(t: Train) -> None:
    """The plate frames inside the wheels, joined by a row of rivets behind the front pair, with the axleboxes in their
    horns, and the springs over the first two axles, whose hangers show behind the splashers."""
    low = [(3.17, 0.8), (2.64, 0.8), (2.5, 0.84)]
    for x in WHEELS:
        low += [(x + 0.22, 0.84), (x + 0.2, 0.5), (x - 0.2, 0.5), (x - 0.22, 0.84)]
        if x == WHEELS[0]:
            low += [
                (1.02, 0.86),
                (1.0, 0.745),
                (0.8, 0.745),
                (0.77, 0.79),
                (0.69, 0.84),
                (0.58, 0.86),
            ]
    line = [*low, (-3.5, 0.84), (ENDS[0] + 0.02, 0.86), (ENDS[0] + 0.02, 1.119), (3.17, 1.119)]
    with t.both_sides():
        t.sheet("side", line, (0.604, 0.632), PLATE)
        for x in WHEELS:
            t.box((x - 0.12, x + 0.12), (0.585, 0.66), (0.655, 0.92), PLATE.shaded(1.25), 0.01)
            t.box((x - 0.21, x + 0.21), (0.6, 0.645), (0.47, 0.51), PLATE.shaded(1.15), 0.006)
        t.bolts(
            [(x, 0.632, z) for x in (0.855, 0.95) for z in (0.775, 0.85, 0.925, 1.0)],
            (0, 1, 0),
            PLATE.shaded(1.3),
            0.018,
        )
        with t.fine():
            t.bolts([(x, 0.632, 0.9) for x in (2.72, 2.84, 2.96, 3.08)], (0, 1, 0), PLATE, 0.018)
            for x in WHEELS[:2]:
                t.spring(x, 0.62, 1.49, 0.744, PLATE.shaded(1.2), 7, 0.09, 0.062, 0.013)
                t.box((x - 0.035, x + 0.035), (0.606, 0.634), (0.9, 1.32), PLATE)
                for u in (x - 0.372, x + 0.372):
                    t.tube((u, 0.62, 0.95), (u, 0.62, 1.53), 0.012, PLATE, 8)
                    t.nut((u, 0.62, 1.49), (u, 0.62, 1.512), 0.024, PLATE.shaded(1.3))
                    knob = [(0.0, 0.02), (0.022, 0.02), (0.03, 0.013), (0.034, 0.0)]
                    t.turned((u, 0.62, 1.512), (u, 0.62, 9), knob, WORN, 10)


def motion(t: Train) -> None:
    """What the cylinders drive between the frames: the rods to the cranks of the middle axle, the shaft the driver turns
    the valves over with and the curved links that hang from it."""
    axle, throw = WHEELS[1], 0.3
    turns = {-0.29: CRANK + 180.0, 0.29: CRANK + 90.0}
    pins = t.crank_axle(axle, WHEEL, [(y, throw, a) for y, a in turns.items()], WORN)
    rise = 0.08
    for y, pin in pins.items():
        cross = pin[0] + 1.72

        def on_axis(x: float, lift: float = 0.0, y: float = y) -> tuple[float, float, float]:
            return (x, y, WHEEL + rise * (x - axle) + lift)

        t.rod(pin, (cross, on_axis(cross)[2]), y - 0.03, WORN, (0.11, 0.07), 0.085, 0.06)
        t.tube(on_axis(cross), on_axis(2.0), 0.03, STEEL, 10)
        block = on_axis(cross)[2]
        t.box((cross - 0.1, cross + 0.1), (y - 0.055, y + 0.055), (block - 0.1, block + 0.1), IRON)
        for lift in (-0.125, 0.125):
            t.bar([on_axis(0.93, lift), on_axis(1.95, lift)], 0.06, 0.036, WORN)
        gear = 0.13 if y > 0 else -0.13
        link(t, gear, axle)
    t.box((0.9, 0.935), (-0.604, 0.604), (0.76, 1.1), PLATE)
    shaft(t)


def link(t: Train, y: float, axle: float) -> None:
    """The curved link that slides the valve, the two rods that rock it from the axle and the arm it hangs from."""
    middle = (0.56, 1.06)
    curve = arc(middle[0] - 1.0, middle[1], 1.0, -9.5, 9.5, 8)
    shape = [(x + 0.036, z) for x, z in curve] + [(x - 0.036, z) for x, z in curve[::-1]]
    gap = [(x + 0.012, middle[1] + 0.8 * (z - middle[1])) for x, z in curve]
    gap += [(x - 0.012, middle[1] + 0.8 * (z - middle[1])) for x, z in curve[::-1]]
    t.sheet("side", shape, (y - 0.024, y + 0.024), WORN, [gap])
    for z, turn, side in ((curve[0][1], 40.0, -0.05), (curve[-1][1], 150.0, 0.05)):
        a = math.radians(turn)
        eye = (axle + 0.07 * math.cos(a), y + side, WHEEL + 0.07 * math.sin(a))
        disc = [(-0.026, 0.13), (0.026, 0.13)]
        t.turned(eye, (eye[0], 9, eye[2]), disc, IRON, 16)
        t.bar(
            [(eye[0] + 0.1, eye[1], eye[2] + 0.02), (curve[0][0], y + side, z)], 0.024, 0.05, WORN
        )
    t.tube((middle[0], y, middle[1]), (1.98, y, 1.03), 0.018, STEEL, 8)
    for side in (-0.045, 0.045):
        t.bar([(0.83, y + side, 1.27), (curve[0][0] + 0.03, y + side, 0.95)], 0.014, 0.034, WORN)
    arm = [(1.02, 1.17), (1.08, 1.225), (0.84, 1.295), (0.82, 1.25)]
    t.sheet("side", arm, (y - 0.03, y + 0.03), WORN)


def shaft(t: Train) -> None:
    """The shaft across the frames, turned over by the flat lever outside them on the left, with the coil that balances
    it, and the long rod back to the driver, which runs past an upright iron."""
    x, y = 1.06, 0.8
    t.tube((x, -0.64, 1.195), (x, 0.86, 1.195), 0.028, WORN, 12)
    lever = arc(x, 1.195, 0.04, 180.0, 360.0, 8) + arc(x, 1.487, 0.03, 0.0, 180.0, 8)
    t.sheet("side", lever, (0.806, 0.828), RODS, bevel=0.004)
    t.turned(
        (x, 0.828, 1.487), (x, 9, 1.487), [(0.0, 0.03), (0.02, 0.03), (0.028, 0.018)], RODS, 16
    )
    t.bar([(x, y - 0.012, 1.487), (SHEET[1] + 0.08, y - 0.012, 1.473)], 0.016, 0.042, RODS)
    with t.fine():
        t.turned((x, 0.828, 1.195), (x, 9, 1.195), [(0.0, 0.028), (0.014, 0.026)], WORN, 14)
        t.coil((1.02, 0.76, 1.196), (0.88, 0.76, 1.196), 0.043, 3, 0.011, WORN)
        t.box((0.845, 0.885), (0.752, 0.774), (1.51, 1.62), WORN, 0.003)
        t.tube((0.865, 0.763, DECK), (0.865, 0.763, 1.52), 0.0095, WORN, 8)
        t.bolts([(0.865, 0.774, 1.565)], (0, 1, 0), IRON, 0.012)
        foot = [(0.0, 0.03), (0.01, 0.03), (0.014, 0.014)]
        t.turned((0.865, 0.763, DECK), (0.865, 0.763, 9), foot, PLATE, 12)
        t.rivets(
            [(x - u, y - 0.004, 1.486) for u in (0.045, 0.1, 1.22, 1.27)], (0, 1, 0), RODS, 0.007
        )
    with t.both_sides():
        t.box((x - 0.05, x + 0.05), (0.6, 0.68), (1.12, 1.25), PLATE, 0.008)


def under(t: Train) -> None:
    """The firebox below the running plate, riveted all over, the ashpan under it and the pipes of the injectors."""
    black = PLATE.shaded(0.9)
    back, fore = FIREBOX[0] + 0.03, FIREBOX[1] - 0.04
    t.box((back, fore), (-0.565, 0.565), (0.6, 1.12), black, 0.01)
    t.box((back - 0.012, fore + 0.012), (-0.578, 0.578), (0.565, 0.605), black.shaded(1.2), 0.006)
    pan = [(-0.5, 0.18), (0.5, 0.18), (0.555, 0.32), (0.555, 0.56), (-0.555, 0.56), (-0.555, 0.32)]
    t.sheet("front", pan, (back + 0.03, fore - 0.02), black)
    with t.both_sides():
        for z in (0.64, 0.75, 0.86):
            t.rivets(
                spaced((back + 0.05, 0.565, z), (fore - 0.05, 0.565, z), 0.1),
                (0, 1, 0),
                black,
                0.014,
            )
        t.rivets(
            spaced((back + 0.08, 0.517, 0.222), (fore - 0.07, 0.517, 0.222), 0.095),
            (0, 0.93, -0.36),
            black,
            0.014,
        )
        t.rivets(
            spaced((back + 0.08, 0.555, 0.5), (fore - 0.07, 0.555, 0.5), 0.12),
            (0, 1, 0),
            black,
            0.012,
        )
        with t.fine():
            plug = [(0.0, 0.034), (0.012, 0.034), (0.014, 0.02), (0.035, 0.018)]
            t.turned((-1.93, 0.565, 0.74), (-1.93, 9, 0.74), plug, WORN, 12)
            feed = [(-3.86, 0.5, 0.5), (-3.3, 0.5, 0.46), (-2.95, 0.52, 0.46), (-2.95, 0.6, 1.1)]
            t.pipe(feed, 0.026, COPPER.shaded(0.75), 10, 0.1)
        # The block across the frames where the tender's bar takes hold.
    t.box((ENDS[0] + 0.004, ENDS[0] + 0.12), (-0.96, 0.96), (0.8, DECK - 0.012), PLATE, 0.01)
    t.box((ENDS[0] - 0.012, ENDS[0] + 0.01), (-0.2, 0.2), (0.86, 1.03), PLATE.shaded(1.3), 0.006)
    t.box((1.95, 2.74), (-0.603, 0.603), (0.72, 1.119), PLATE.shaded(0.8))


# The running plate and what stands on it


def deck(t: Train) -> None:
    """The running plate from end to end, open over the wheels and between the frames, with an edge turned down along
    its sides."""
    back, fore = ENDS
    wide, narrow = (math.sqrt(r**2 - (DECK - WHEEL) ** 2) - 0.012 for r in (COVER, ARCH))
    holes = [rect(-1.19, 1.95, -0.6, 0.6)]
    for x in WHEELS:
        shape = [(x - wide, 0.662), (x + wide, 0.662), (x + wide, FACE - 0.012)]
        shape += [(x + narrow, FACE - 0.012), (x + narrow, BROW - 0.014)]
        shape += [(2 * x - u, v) for u, v in shape[:1:-1]]
        holes += [shape, [(u, -v) for u, v in shape]]
    plate = rect(back, fore, -HALF, HALF)
    t.sheet("top", plate, (DECK - 0.012, DECK), PLATE, holes)
    with t.both_sides():
        t.box((back, fore), (1.01, 1.025), (1.078, DECK - 0.012), PLATE)
        t.box((back, fore), (0.985, HALF - 0.002), (1.066, 1.078), PLATE)
        with t.fine():
            t.rivets(
                spaced((back + 0.06, 1.025, 1.098), (fore - 0.05, 1.025, 1.098), 0.16),
                (0, 1, 0),
                PLATE,
                0.009,
            )
            spots = [
                p
                for p in spaced((back + 0.08, 1.004, DECK), (fore - 0.05, 1.004, DECK), 0.16)
                if all(abs(p.x - x) > narrow + 0.03 for x in WHEELS) and not SHEET[0] < p.x < -1.68
            ]
            t.rivets(spots, (0, 0, 1), PLATE.shaded(1.2), 0.008)
    t.box((fore - 0.012, fore), (-HALF, HALF), (1.06, DECK - 0.012), PLATE)


def bent_cover(t: Train, x: float, r: float, near: float, far: float, paint: Paint) -> None:
    """A sheet bent round over a wheel and the bead along its outer edge."""
    line = hood(x, r)
    t.sheet("side", [*line, *hood(x, r - 0.01)[::-1]], (near, far), paint)
    with t.fine():
        t.pipe([(u, far, v) for u, v in hood(x, r + 0.001)], 0.0115, paint.shaded(1.12), 8, 0)


def splashers(t: Train) -> None:
    """The covers over the first two pairs of wheels, two long holes in the face of each, and in front of all three pairs
    the small ones that the crank pins and their straps turn under, each with a hole to reach them by."""
    with t.both_sides():
        for x in WHEELS:
            moon = arc(x, WHEEL, 0.478, 69.2, 110.8, 8)
            moon += [(x - 0.2, 1.205), (x - 0.188, 1.187), (x + 0.188, 1.187), (x + 0.2, 1.205)]
            t.sheet("side", hood(x, ARCH - 0.004, 20), (BROW - 0.012, BROW), GREEN, [moon])
            bent_cover(t, x, ARCH, SIDE - 0.02 if x == WHEELS[2] else FACE - 0.012, BROW, GREEN)
            if x == WHEELS[2]:
                continue
            holes = [slot(x, 0.64, 0.044, 44.0, 79.0), slot(x, 0.64, 0.044, 101.0, 134.0)]
            t.sheet("side", hood(x, COVER - 0.004), (FACE - 0.012, FACE), GREEN, holes)
            t.sheet("side", hood(x, COVER - 0.012), (0.655, 0.663), DIM)
            bent_cover(t, x, COVER, 0.655, FACE, GREEN)
            with t.fine():
                for hole in holes:
                    t.pipe(
                        [(u, FACE, v) for u, v in hole],
                        0.0045,
                        GREEN.shaded(0.8),
                        6,
                        0,
                        closed=True,
                    )
                feet = [(x + s * u, FACE, 1.148) for s in (-1, 1) for u in (0.46, 0.58, 0.7)]
                t.rivets(feet, (0, 1, 0), GREEN, 0.009)
        x = WHEELS[1]
        plate = arc(x, WHEEL, 0.792, 59.0, 121.0, 20) + arc(x, WHEEL, 0.725, 121.0, 59.0, 20)
        with t.faint(GREEN, 0.4):
            t.sheet("side", plate, (FACE - 0.002, FACE + 0.006), BRIGHT_BRASS)
        with t.fine():
            rim = [(u, FACE + 0.006, v) for u, v in plate]
            t.pipe(rim, 0.003, BRIGHT_BRASS.shaded(0.8), 6, 0, closed=True)
            for turn in (61.0, 119.0):
                a = math.radians(turn)
                spot = (x + 0.758 * math.cos(a), FACE + 0.006, WHEEL + 0.758 * math.sin(a))
                t.rivets([spot], (0, 1, 0), BRIGHT_BRASS.shaded(0.7), 0.007)
    for side, way, out in (("left", 1, FACE + 0.006), ("right", -1, -FACE - 0.006)):
        for k, letter in enumerate("CREWE"):
            # On the left the engine's front is at the reader's left, so the word starts there.
            turn = 90.0 + way * (k - 2) * 10.6
            a = math.radians(turn)
            spot = (WHEELS[1] + 0.758 * math.cos(a), WHEEL + 0.758 * math.sin(a))
            with t.fine():
                t.lettering(
                    letter,
                    side,
                    out,
                    spot,
                    0.04,
                    LINE,
                    "clarendon",
                    depth=0.002,
                    turn=-(k - 2) * 10.6,
                )


def sandboxes(t: Train) -> None:
    """The boxes of sand before the front splashers, which run into them, each with a round lid."""
    fore, high = 2.864, 1.497
    start = math.degrees(math.asin((high - WHEEL) / COVER))
    end = math.degrees(math.asin((DECK - WHEEL) / COVER))
    shape = [(fore, DECK), (fore, high), *arc(WHEELS[0], WHEEL, COVER, start, end, 10)]
    black = Paint((40, 40, 44))
    with t.both_sides():
        t.sheet("side", shape, (0.7, FACE - 0.003), black, bevel=0.005)
        x, y = 2.62, 0.8
        lid = [(0.0, 0.1), (0.016, 0.1), (0.02, 0.092), (0.032, 0.09), (0.038, 0.08), (0.042, 0.0)]
        t.turned((x, y, high), (x, y, 9), lid, black.shaded(1.25), 28, caps=False)
        with t.fine():
            knob = [(0.038, 0.012), (0.05, 0.01), (0.056, 0.018), (0.068, 0.018), (0.074, 0.0)]
            t.turned((x, y, high), (x, y, 9), knob, WORN, 12)
            row = spaced(
                (fore - 0.022, FACE - 0.003, 1.17), (fore - 0.022, FACE - 0.003, 1.47), 0.06
            )
            row += spaced(
                (2.36, FACE - 0.003, high - 0.024), (2.8, FACE - 0.003, high - 0.024), 0.062
            )
            t.rivets(row, (0, 1, 0), black.shaded(1.2), 0.008)
            row = spaced((fore, 0.725, 1.17), (fore, 0.725, 1.47), 0.06)
            t.rivets(row, (1, 0, 0), black.shaded(1.2), 0.008)
            t.box((2.62, 2.7), (0.78, 0.84), (1.05, DECK - 0.012), PLATE, 0.006)
        pipe = [(2.655, 0.81, 1.09), (2.655, 0.81, 0.34), (2.605, 0.775, 0.09)]
        t.pipe(pipe, 0.0175, PLATE, 10, 0.12)


def smokebox_line(inset: float = 0.0, n: int = 40) -> Line:
    """The smokebox seen from the front, (y, z), from its right foot over the top to its left one."""
    low = math.degrees(math.asin((1.53 - BOILER[0]) / SMOKE))
    flank = [(y - inset, z) for y, z in FLANK]
    top = arc(0.0, BOILER[0], SMOKE - inset, 180.0 - low, low, n)
    return [(-y, z) for y, z in flank] + top + flank[::-1]


def softness(y: float, z: float) -> float:
    """How round the smokebox's front edge is at a spot of its line: well rounded on top and nearly sharp at the sides."""
    up = (z - BOILER[0]) / SMOKE
    return 0.03 + 0.15 * max(0.0, up) ** 1.5


def smokebox(t: Train) -> None:
    """The smokebox, drawn in under its round top, its front edge rounded over on top, with rivets along all its edges."""
    back, front = BOX
    line = smokebox_line()

    def outward(y: float, z: float) -> Vector:
        if z > 1.5:
            return Vector((0.0, y, z - BOILER[0])).normalized()
        return Vector((0.0, math.copysign(1.0, y), 0.0))

    def ring(turn: float) -> list[Vector]:
        a, points = math.radians(turn), []
        for y, z in line:
            soft = softness(y, z)
            points.append(
                Vector((front - soft * (1 - math.sin(a)), y, z))
                - outward(y, z) * soft * (1 - math.cos(a))
            )
        return points

    shell = [[Vector((back, y, z)) for y, z in line], *(ring(18.0 * k) for k in range(6))]
    t.loft(shell, SMOKEBOX, caps=False)
    face = [(p.y, p.z) for p in shell[-1]]
    t.sheet("front", face, (front - 0.004, front + 0.004), SMOKEBOX.shaded(1.08))
    foot = [(0.588, DECK), (0.566, 1.19), (0.556, 1.27), (0.553, 1.36), (0.558, 1.43)]
    foot = [(-y, z) for y, z in foot] + foot[::-1]
    t.sheet("front", foot, (front - 0.008, front + 0.0045), SMOKEBOX.shaded(1.08), bevel=0.002)
    pale = SMOKEBOX.shaded(1.25)
    side = [Vector((back + 0.045, y, z)) for y, z in line if z > 1.2]
    t.rivets(strung(side, 0.0625), from_smokebox, pale, 0.014)
    edge = [Vector((front - softness(y, z) - 0.026, y, z)) for y, z in line if z > 1.2]
    t.rivets(strung(edge, 0.0625), from_smokebox, pale, 0.014)
    ring = [p - outward(p.y, p.z) * 0.036 + Vector((0.004, 0, 0)) for p in shell[-1] if p.z > 1.62]
    t.rivets(strung(ring, 0.0625), (1, 0, 0), pale, 0.0135)
    # The ring that joins it to the boiler.
    joint = [
        (1.908, 0.643),
        (1.91, 0.653),
        (1.94, 0.653),
        (1.942, 0.667),
        (1.968, 0.668),
        (1.976, 0.683),
    ]
    t.turned((0, 0, BOILER[0]), (9, 0, BOILER[0]), joint, SMOKEBOX, 64, caps=False)
    with t.both_sides():
        sweep = arc(front + 0.158, 1.288, 0.158, 180.0, 270.0, 8)
        t.sheet(
            "side",
            [(front - 0.02, 1.4), (front, 1.4), *sweep, (front - 0.02, DECK)],
            (0.566, 0.582),
            SMOKEBOX.shaded(1.2),
        )
        with t.fine():
            t.pipe([(x, 0.574, z) for x, z in [(front + 0.002, 1.41), *sweep]], 0.0105, WORN, 8, 0)
        with t.fine():
            foot = [
                (0.0, 0.0),
                (0.0, 0.07),
                (0.012, 0.07),
                (0.012, 0.012),
                (0.07, 0.012),
                (0.07, 0.0),
            ]
            angle = [(0.592 + y, DECK + z) for y, z in foot]
            t.sheet("front", angle, (back + 0.02, front - 0.02), PLATE)
            t.bolts(
                spaced((2.05, 0.64, DECK + 0.012), (2.68, 0.64, DECK + 0.012), 0.125),
                (0, 0, 1),
                IRON,
                0.013,
            )
    covers(t, front + 0.0045)
    door(t, front + 0.004)


def from_smokebox(p: Vector) -> tuple[float, float, float]:
    if p.z < 1.5:
        return (0.0, p.y, 0.0)
    return (0.0, p.y, p.z - BOILER[0])


def covers(t: Train, x: float) -> None:
    """The upper halves of the cylinders' covers over the running plate, a ring of nuts on each and a capped boss in its
    middle, with the cup that oils the valves above."""
    black = SMOKEBOX.shaded(1.3)
    for y in (-0.318, 0.318):
        t.sheet("front", arc(y, DECK, 0.298, 0.0, 180.0, 28), (x, x + 0.026), black, bevel=0.005)
        t.sheet(
            "front", arc(y, DECK, 0.2, 0.0, 180.0, 24), (x + 0.02, x + 0.036), black, bevel=0.006
        )
        nuts = [(x + 0.026, *p) for p in arc(y, DECK, 0.258, 14.0, 166.0, 7)]
        t.bolts(nuts, (1, 0, 0), IRON, 0.021)
        boss = [(0.0, 0.06), (0.04, 0.056), (0.044, 0.035), (0.06, 0.035)]
        t.turned((x + 0.034, y, DECK + 0.07), (9, y, DECK + 0.07), boss, black, 20)
        with t.fine():
            for p in nuts:
                t.tube(p, (p[0] + 0.036, *p[1:]), 0.0105, IRON, 8)
            cap = [(0.0, 0.03), (0.014, 0.03), (0.02, 0.022), (0.023, 0.0)]
            t.turned((x + 0.094, y, DECK + 0.07), (9, y, DECK + 0.07), cap, STEEL, 16)
    with t.fine():
        t.rivets([(x, 0.043 * k, 1.425) for k in range(-3, 4)], (1, 0, 0), black, 0.012)
    y = -0.375
    stem = [(0.0, 0.024), (0.022, 0.024), (0.024, 0.014), (0.05, 0.014)]
    t.turned((x, y, 1.45), (9, y, 1.45), stem, BRASS, 12)
    cup = [
        (-0.03, 0.0),
        (-0.028, 0.018),
        (-0.01, 0.034),
        (0.03, 0.036),
        (0.036, 0.03),
        (0.05, 0.02),
        (0.054, 0.0),
    ]
    t.turned((x + 0.06, y, 1.45), (x + 0.06, y, 9), cup, BRIGHT_BRASS, 16)


def door(t: Train, x: float) -> None:
    """The door, round below and straight on top where it hangs from a flat bar on three straps, with a catch low in its
    middle, a rod to hold it open by and an iron for a lamp."""
    level, r, high = 1.97, 0.53, 2.222
    lean = math.degrees(math.asin((high - level) / r))
    edge = arc(0.0, level, r, 180.0 - lean, 360.0 + lean, 44)
    middle = 1.95
    skins = []
    for share, out in (
        (1.0, 0.0),
        (1.0, 0.012),
        (0.985, 0.017),
        (0.93, 0.022),
        (0.8, 0.033),
        (0.6, 0.044),
        (0.35, 0.052),
        (0.05, 0.055),
    ):
        skins.append([(x + out, y * share, middle + (z - middle) * share) for y, z in edge])
    paint = SMOKEBOX.shaded(1.14)
    t.loft(skins, paint, caps=True)
    black = SMOKEBOX.shaded(1.5)
    t.box((x + 0.03, x + 0.05), (-0.5, 0.5), (2.212, 2.252), black, 0.004)
    with t.fine():
        for y in (-0.33, 0.0, 0.33):
            for side in (-0.03, 0.03):
                lug = [(x, 2.2), (x + 0.056, 2.2), (x + 0.066, 2.235), (x + 0.05, 2.31), (x, 2.31)]
                t.sheet("side", lug, (y + side - 0.009, y + side + 0.009), black, bevel=0.002)
            t.box((x, x + 0.012), (y - 0.055, y + 0.055), (2.262, 2.33), black, 0.003)
            t.rivets([(x + 0.012, y + u, 2.315) for u in (-0.04, 0.04)], (1, 0, 0), black, 0.009)
            t.tube((x + 0.04, y - 0.045, 2.232), (x + 0.04, y + 0.045, 2.232), 0.016, IRON, 12)
            reach = 0.0 if y else 0.02
            hang = [(x + 0.052, y, 2.24), (x + 0.05 + reach, y, 2.17), (x + 0.045 + reach, y, 2.03)]
            t.bar(hang, 0.034, 0.012, black, up=(1, 0, 0))
            t.turned(
                (x + 0.036 + reach, y, 2.03),
                (9, y, 2.03),
                [(0.0, 0.026), (0.018, 0.024)],
                black,
                14,
            )
            t.rivets([(x + 0.054 + reach, y, z) for z in (2.03, 2.1)], (1, 0, 0), WORN, 0.009)
        catch = [
            (0.0, 0.055),
            (0.012, 0.053),
            (0.018, 0.032),
            (0.045, 0.03),
            (0.05, 0.022),
            (0.062, 0.02),
            (0.066, 0.0),
        ]
        t.turned((x + 0.042, 0, 1.74), (9, 0, 1.74), catch, black, 18)
        grip = [(x + 0.092, 0, 1.74), (x + 0.098, 0.02, 1.66), (x + 0.092, 0.036, 1.575)]
        t.pipe(grip, 0.0105, STEEL, 8, 0.05)
        t.ball(grip[-1], 0.0165, STEEL, 10)
        stay = [(x + 0.104, 0.014, 2.27), (x + 0.108, 0.05, 1.93)]
        t.tube(*stay, 0.0075, WORN, 8)
        eye = [(x + 0.108, 0.051 + u, 1.9 + v) for u, v in circle(0.0, 0.0, 0.026, 12)]
        t.pipe(eye, 0.0065, WORN, 6, 0, closed=True)
        t.box((x + 0.066, x + 0.11), (-0.014, 0.024), (2.258, 2.28), black, 0.003)
    iron = [(x + 0.046, 0, 2.246), (x + 0.082, 0, 2.262), (x + 0.082, 0, 2.47)]
    t.bar(iron, 0.042, 0.012, IRON, up=(1, 0, 0.01))


def chimney(t: Train) -> None:
    """The chimney on its riveted foot: a long stem with a bead under a thin wide lip, and a plain crown on that."""
    x = CHIMNEY
    top = BOILER[0] + SMOKE
    skirt = [
        (0.0, 0.33),
        (0.012, 0.329),
        (0.016, 0.312),
        (0.03, 0.276),
        (0.05, 0.246),
        (0.08, 0.223),
    ]
    skirt += [(0.12, 0.209), (0.17, 0.2015), (0.235, 0.199)]
    t.seated(x, (BOILER[0], SMOKE), skirt, BLACK, 0.12, 40, caps=False)
    stem = [
        (2.795, 0.1992),
        (3.0, 0.1937),
        (3.2, 0.192),
        (3.4, 0.1923),
        (3.55, 0.1945),
        (3.656, 0.197),
    ]
    stem += [(3.658, 0.203), (3.664, 0.206), (3.674, 0.206), (3.68, 0.203), (3.681, 0.1995)]
    stem += [
        (3.7, 0.2015),
        (3.722, 0.21),
        (3.742, 0.225),
        (3.758, 0.246),
        (3.77, 0.272),
        (3.779, 0.3),
    ]
    stem += [
        (3.783, 0.313),
        (3.793, 0.316),
        (3.801, 0.312),
        (3.81, 0.286),
        (3.824, 0.242),
        (3.836, 0.214),
    ]
    stem += [(3.841, 0.2045), (3.87, 0.2035), (3.89, 0.2), (3.899, 0.192), (3.901, 0.181)]
    t.turned((x, 0, 0), (x, 0, 9), stem, BLACK, 48, caps=False)
    inside = [(3.901, 0.181), (3.893, 0.174), (3.86, 0.171), (3.3, 0.168), (3.3, 0.0)]
    t.turned((x, 0, 0), (x, 0, 9), inside, SOOT, 32, caps=False)
    with t.fine():
        for k in range(14):
            a = math.radians(360 / 14 * k)
            y = 0.306 * math.sin(a)
            foot = Vector(
                (x + 0.306 * math.cos(a), y, BOILER[0] + math.sqrt(SMOKE**2 - y**2) + 0.012)
            )
            t.rivets([foot], (0, y, top - 0.68), BLACK.shaded(1.2), 0.016)
        seam = [(x - 0.1995, 0, 2.82), (x - 0.1925, 0, 3.2), (x - 0.1955, 0, 3.63)]
        t.rivets(strung(seam, 0.045), (-1, 0, 0), BLACK, 0.007)


# The boiler


def boiler(t: Train) -> None:
    """The boiler's cladding under black bands, and the firebox's, flat at its sides down to the running plate and round
    on top."""
    middle, r = BOILER
    ahead = (9, 0, middle)
    back, seam = FIREBOX
    # From afar each band is paler and wider, as a line narrower than a pixel looks.
    reach, edges = 0.045, [seam]
    for x in BANDS[::-1]:
        edges += [x - reach, x + reach]
    del edges[1]
    for k, (a, b) in enumerate(pairwise([*edges, 1.93])):
        paint = GREEN if k % 2 else GREEN.towards(LINE, 0.047 / (b - a))
        t.turned((a, 0, middle), ahead, [(0.0, r), (b - a, r)], paint, 64, caps=False)
        if not k % 2:
            with t.fine():
                skin = [(0.0, r + 0.0012), (b - a + 0.01, r + 0.0012)]
                t.turned((a - 0.005, 0, middle), ahead, skin, GREEN, 64, caps=False)
    with t.fine():
        t.bands(BANDS, (middle, r + 0.001), LINE, 0.047)
        for x in BANDS:
            clip = middle - r - 0.03
            for y in (-0.03, 0.012):
                t.box((x - 0.02, x + 0.02), (y, y + 0.018), (clip, clip + 0.03), LINE)
            t.tube((x, -0.05, clip + 0.012), (x, 0.05, clip + 0.012), 0.008, IRON, 8)
    line = [(-CASE, DECK - 0.02), *arc(0.0, middle, CASE, 180.0, 0.0, 44), (CASE, DECK - 0.02)]
    t.loft([[Vector((x, y, z)) for y, z in line] for x in (back, seam)], GREEN, caps=False)
    t.sheet("front", line, (seam - 0.003, seam), GREEN)
    with t.both_sides(), t.fine():
        row = spaced((seam - 0.026, CASE, DECK + 0.05), (seam - 0.026, CASE, 1.86), 0.055)
        t.rivets(row, (0, 1, 0), GREEN, 0.009)
        joint = [(seam - 0.056, DECK), (seam - 0.056, 1.88)]
        t.lining("left", CASE, joint, 0.004, GREEN.shaded(0.5), closed=False)
        for u, z in ((-1.57, 1.726), (-1.407, 1.3)):
            plug = [(0.0, 0.03), (0.005, 0.03), (0.007, 0.022), (0.02, 0.021), (0.022, 0.0)]
            t.turned((u, CASE, z), (u, 9, z), plug, BRASS, 16)
            t.box((u - 0.0085, u + 0.0085), (0.668, 0.686), (z - 0.0085, z + 0.0085), BRASS, 0.002)


def mountings(t: Train) -> None:
    """The dome, and Ramsbottom's safety valves: two brass columns on a round seat with one spring between them and the
    lever they are both held down by, which the driver can lift them with."""
    bell = [
        (0.0, 0.405),
        (0.008, 0.404),
        (0.013, 0.394),
        (0.026, 0.376),
        (0.05, 0.361),
        (0.085, 0.353),
        (0.13, 0.35),
    ]
    bell += [(0.3, 0.35), (0.5, 0.35), (0.55, 0.3485)]
    bell += [
        (0.55 + 0.324 * math.sin(a), 0.3485 * math.cos(a))
        for a in (math.radians(7.5 * k) for k in range(1, 12))
    ]
    t.seated(DOME, BOILER, [*bell, (0.874, 0.0)], GREEN, 0.09, 48, caps=False)
    top = BOILER[0] + BOILER[1]
    knob = [(0.0, 0.03), (0.008, 0.028), (0.012, 0.016), (0.028, 0.015), (0.034, 0.0)]
    t.turned((DOME, 0, top + 0.871), (DOME, 0, 9), knob, GREEN.shaded(0.8), 16, caps=False)
    seat = [
        (0.0, 0.312),
        (0.007, 0.311),
        (0.011, 0.298),
        (0.026, 0.277),
        (0.05, 0.264),
        (0.09, 0.257),
    ]
    seat += [
        (0.14, 0.254),
        (0.17, 0.249),
        (0.198, 0.237),
        (0.222, 0.217),
        (0.239, 0.19),
        (0.247, 0.16),
        (0.248, 0.0),
    ]
    t.seated(VALVES, BOILER, seat, SEAT_BRASS, 0.06, 44, caps=False)
    with t.fine():
        for x, r, n in ((DOME, 0.39, 18), (VALVES, 0.297, 12)):
            for k in range(n):
                a = math.tau * (k + 0.5) / n
                y = r * math.sin(a)
                foot = Vector(
                    (x + r * math.cos(a), y, BOILER[0] + math.sqrt(BOILER[1] ** 2 - y**2) + 0.011)
                )
                paint = GREEN if x == DOME else SEAT_BRASS.shaded(0.8)
                t.rivets([foot], (0, y, 0.6), paint, 0.009)
    valves(t, top + 0.247)


def valves(t: Train, base: float) -> None:
    column = [
        (0.0, 0.058),
        (0.012, 0.058),
        (0.016, 0.048),
        (0.024, 0.043),
        (0.12, 0.0415),
        (0.208, 0.0405),
    ]
    column += [
        (0.21, 0.046),
        (0.216, 0.049),
        (0.224, 0.046),
        (0.228, 0.042),
        (0.245, 0.045),
        (0.268, 0.056),
    ]
    column += [
        (0.284, 0.066),
        (0.29, 0.068),
        (0.299, 0.068),
        (0.303, 0.062),
        (0.303, 0.044),
        (0.29, 0.04),
    ]
    for x in (VALVES - 0.118, VALVES + 0.118):
        t.turned((x, 0, base), (x, 0, 9), column, BRIGHT_BRASS, 24, caps=False)
        t.turned((x, 0, base), (x, 0, 9), [(0.292, 0.041), (0.292, 0.0)], IRON, 16, caps=False)
        with t.fine():
            t.turned(
                (x, 0, base + 0.29),
                (x, 0, 9),
                [(0.0, 0.03), (0.012, 0.026), (0.026, 0.008), (0.03, 0.0)],
                STEEL,
                12,
            )
            t.bolts(
                [
                    (x + 0.05 * u, 0.05 * v, base + 0.012)
                    for u, v in ((0.6, 1), (-0.6, 1), (0.6, -1), (-0.6, -1))
                ],
                (0, 0, 1),
                BRASS,
                0.009,
            )
    lift = base + 0.325
    tail = [(-2.02, lift + 0.002), (-2.21, 3.074), (-2.45, 3.026), (-2.695, 2.968)]
    lever = [
        (VALVES + 0.17, 0.0, lift - 0.004),
        (VALVES + 0.1, 0.0, lift),
        (VALVES, 0.0, lift + 0.004),
    ]
    lever += [(x, 0.0, z) for x, z in tail]
    t.bar(lever[:4], 0.034, 0.022, STEEL)
    t.bar(lever[3:], 0.024, 0.012, STEEL)
    with t.fine():
        t.coil((VALVES, 0, base + 0.035), (VALVES, 0, base + 0.215), 0.037, 8, 0.0085, IRON)
        t.tube((VALVES, 0, base), (VALVES, 0, base + 0.045), 0.013, IRON, 10)
        t.tube((VALVES, 0, base + 0.2), (VALVES, 0, lift), 0.012, IRON, 10)
        for z in (base + 0.034, base + 0.216):
            t.turned((VALVES, 0, z - 0.004), (VALVES, 0, 9), [(0.0, 0.03), (0.008, 0.03)], IRON, 14)
        t.box(
            (VALVES - 0.02, VALVES + 0.02),
            (-0.022, 0.022),
            (lift - 0.018, lift + 0.026),
            IRON,
            0.004,
        )
        t.tube((VALVES, -0.03, lift), (VALVES, 0.03, lift), 0.009, STEEL, 8)
        t.ball(lever[-1], 0.017, STEEL, 10)


def whistle(t: Train) -> None:
    """The upright on the boiler's left shoulder before the driver, a cock on it for the whistle on top and for the steam
    that draws the fire, with the pressure gauge behind."""
    x, y = -2.5, 0.43
    foot, up = (x, y, 2.33), (x, y, 9)
    post = [(0.0, 0.014), (0.1, 0.02), (0.22, 0.029), (0.26, 0.031), (0.27, 0.044), (0.284, 0.044)]
    post += [(0.29, 0.033), (0.335, 0.033), (0.342, 0.043), (0.354, 0.043), (0.36, 0.028)]
    t.turned(foot, up, post, BRIGHT_BRASS, 14, caps=False)
    cup = [
        (0.36, 0.024),
        (0.372, 0.02),
        (0.385, 0.03),
        (0.396, 0.042),
        (0.408, 0.046),
        (0.411, 0.04),
        (0.411, 0.0),
    ]
    t.turned(foot, up, cup, BRIGHT_BRASS, 16, caps=False)
    bell = [
        (0.42, 0.0),
        (0.42, 0.041),
        (0.424, 0.044),
        (0.485, 0.044),
        (0.5, 0.039),
        (0.512, 0.024),
        (0.516, 0.01),
    ]
    bell += [(0.528, 0.009), (0.534, 0.015), (0.545, 0.013), (0.549, 0.0)]
    t.turned(foot, up, bell, BRIGHT_BRASS, 16, caps=False)
    with t.fine():
        t.turned(foot, up, [(0.41, 0.02), (0.421, 0.02)], SOOT, 12, caps=False)
        seat = Vector((x, y, BOILER[0] + math.sqrt(CASE**2 - y**2)))
        pad = [(-0.01, 0.05), (0.01, 0.05), (0.013, 0.036), (0.022, 0.03), (0.03, 0.02)]
        t.turned(seat, seat + from_boiler_way(seat), pad, BRIGHT_BRASS, 16)
        for way in (-1, 1):
            spindle = [(0.03, 0.02), (0.05, 0.02), (0.052, 0.012), (0.07, 0.011)]
            t.turned((x, y, 2.642), (x + way, y, 2.642), spindle, BRIGHT_BRASS, 12)
        t.handwheel((x + 0.082, y, 2.642), (1, 0, 0), 0.034, IRON, 3)
        pull = [(x, y - 0.03, 2.655), (x - 0.04, y - 0.05, 2.7), (x - 0.12, y - 0.05, 2.72)]
        t.pipe(pull, 0.0055, STEEL, 6, 0.02)
        steam = [
            (x, y + 0.03, 2.62),
            (x, y + 0.1, 2.61),
            (x + 0.02, 0.56, 2.48),
            (x + 0.07, 0.64, 2.34),
        ]
        steam += [(x + 0.18, 0.7, 2.27), (x + 0.36, 0.72, 2.252), (-1.98, 0.72, 2.248)]
        t.pipe(curved(steam, 4), 0.0145, COPPER, 8, 0)
    dial = Vector((x - 0.085, y, 2.775))
    t.gauge(dial, (-1, 0, 0), 0.085, BRASS, 30.0)
    with t.fine():
        t.pipe(
            [(x - 0.01, y, 2.6), (x - 0.055, y, 2.6), (x - 0.062, y, 2.7)], 0.0075, COPPER, 8, 0.02
        )
        t.box((x - 0.07, x), (y - 0.008, y + 0.008), (2.758, 2.785), IRON, 0.002)


def steam_pipes(t: Train) -> None:
    """On each side the cock on the firebox that gives the injector its steam, with its pipe down behind the side sheet,
    and further forward the valve that lets the feed water into the boiler."""
    with t.both_sides():
        x = -1.965
        seat = on_boiler(x, 44.0, -0.005)
        body = seat + Vector((0, 0.05, 0.075))
        t.tube(seat, body, 0.024, BRIGHT_BRASS, 12)
        t.ball(body, 0.036, BRIGHT_BRASS, 14)
        with t.fine():
            pad = [(0.0, 0.055), (0.012, 0.055), (0.014, 0.034), (0.03, 0.03)]
            t.turned(seat, seat + from_boiler_way(seat), pad, BRIGHT_BRASS, 16)
            spindle = [
                (0.03, 0.022),
                (0.058, 0.022),
                (0.06, 0.028),
                (0.074, 0.028),
                (0.076, 0.012),
                (0.115, 0.011),
            ]
            t.turned(body, body + Vector((0, 0, 1)), spindle, BRIGHT_BRASS, 12)
            t.handwheel(body + Vector((0, 0, 0.12)), (0, 0, 1), 0.052, IRON, 4)
            t.nut(
                body + Vector((0, 0.02, -0.022)),
                body + Vector((0, 0.045, -0.05)),
                0.032,
                BRIGHT_BRASS,
            )
            down = [
                body + Vector((0, 0.03, -0.033)),
                (x, 0.69, 2.36),
                (x, 0.79, 2.24),
                (x, 0.83, 2.08),
                (x, 0.83, 1.7),
            ]
            t.pipe(curved(down, 4), 0.019, COPPER, 10, 0)
        clack(t, 0.7)


def from_boiler_way(p: Vector) -> Vector:
    return Vector(from_boiler(p)).normalized()


def clack(t: Train, x: float) -> None:
    """The valve on the boiler's side that lets the feed water in and never out, on its pipe from below."""
    y = 0.672
    at, up = (x, y, 0), (x, y, 9)
    pot = [
        (1.452, 0.026),
        (1.456, 0.036),
        (1.5, 0.037),
        (1.505, 0.03),
        (1.56, 0.03),
        (1.565, 0.038),
        (1.58, 0.038),
    ]
    pot += [(1.584, 0.028), (1.6, 0.026), (1.61, 0.016), (1.628, 0.015), (1.632, 0.0)]
    t.turned(at, up, pot, BRIGHT_BRASS, 16)
    inward = Vector((0, -y, BOILER[0] - 1.53)).normalized()
    t.turned(
        (x, y, 1.53),
        Vector((x, y, 1.53)) + inward,
        [(0.0, 0.026), (0.075, 0.026), (0.077, 0.05), (0.12, 0.05)],
        BRIGHT_BRASS,
        16,
    )
    with t.fine():
        t.box((x - 0.055, x + 0.055), (y - 0.032, y + 0.032), (1.438, 1.452), BRIGHT_BRASS, 0.004)
        t.box((x - 0.055, x + 0.055), (y - 0.032, y + 0.032), (1.422, 1.436), PLATE, 0.004)
        for u in (-0.042, 0.042):
            t.nut((x + u, y, 1.452), (x + u, y, 1.466), 0.012)
            t.nut((x + u, y, 1.408), (x + u, y, 1.422), 0.012)
    pipe = [(x, y, 1.425), (x, y, 1.27), (x - 0.015, 0.66, 1.16), (x - 0.015, 0.66, 1.0)]
    t.pipe(pipe, 0.023, COPPER, 10, 0.08)


def handrails(t: Train) -> None:
    """The rail along each side of the boiler on four posts. The left one is hollow and brings the steam to the blower
    through the thick sleeve at its end."""
    fore, back = Vector((2.3, 0.72, 2.203)), Vector((-1.99, 0.72, 2.242))
    middle = BOILER[0]
    for s in (-1, 1):
        flip = Vector((1, s, 1))
        end = Vector((-1.77, 0.72, 2.24)) if s < 0 else back
        with t.fine():
            t.tube(fore * flip, end * flip, 0.0145, STEEL, 10)
            for x in (*((2.285,) if s < 0 else ()), 1.815, 0.62, -0.6, -1.7):
                at = fore.lerp(back, (fore.x - x) / (fore.x - back.x))
                hub = Vector((x, 0, middle))
                foot = hub + (at - hub).normalized() * ((SMOKE if x > 2.0 else BOILER[1]) - 0.002)
                post = [
                    (0.0, 0.026),
                    (0.008, 0.026),
                    (0.014, 0.017),
                    (0.045, 0.0135),
                    ((at - foot).length, 0.0115),
                ]
                t.turned(foot * flip, at * flip, post, STEEL, 10)
                t.ball(at * flip, 0.0245, STEEL, 12)
    at = fore.lerp(back, 0.0)
    sleeve = [
        (0.0, 0.0),
        (0.0, 0.021),
        (0.006, 0.0245),
        (0.36, 0.0245),
        (0.366, 0.02),
        (0.372, 0.031),
        (0.4, 0.031),
        (0.404, 0.016),
    ]
    t.turned(at + Vector((0.008, 0, 0)), at - Vector((9, 0, 0)), sleeve, PLATE, 14, caps=False)
    with t.fine():
        t.ball(fore * Vector((1, -1, 1)), 0.0205, STEEL, 10)
        union = [(0.0, 0.03), (0.03, 0.03), (0.033, 0.02), (0.125, 0.018)]
        t.turned((2.27, 0.72, 2.203), (2.27, 0, 2.17), union, PLATE, 12)


# The footplate


def side_sheets(t: Train) -> None:
    """The sheets either side of the footplate, rounded to a front that joins them to the firebox, each with a thin black
    line inside its edge that rises over the crank pin's cover, and her number."""
    (back, fore), low, r = SHEET, DECK, 0.08
    arch = [p for p in arc(WHEELS[2], WHEEL, 0.5, 136.7, 43.3, 16)]
    shape = [(fore, low), (fore, TOP), (back, TOP), (back, low), *arch]
    with t.both_sides():
        t.sheet("side", shape, (SIDE - 0.012, SIDE), GREEN)
        t.sheet("side", shape, (SIDE - 0.016, SIDE - 0.012), DIM)
        round_ = [
            (fore + r * math.sin(a), SIDE - r + r * math.cos(a))
            for a in (math.radians(11.25 * k) for k in range(9))
        ]
        for (a, b), (c, d) in pairwise(round_):
            t.face([(a, b, low), (c, d, low), (c, d, TOP), (a, b, TOP)], GREEN, (1, 1, 0))
            t.face(
                [
                    (a - 0.01, b - 0.01, low),
                    (c - 0.01, d - 0.01, low),
                    (c - 0.01, d - 0.01, TOP),
                    (a - 0.01, b - 0.01, TOP),
                ],
                DIM,
                (-1, -1, 0),
            )
        t.sheet("front", rect(0.64, SIDE - r, low, TOP), (fore + r - 0.012, fore + r), GREEN)
        t.sheet("front", rect(0.64, SIDE - r, low, TOP), (fore + r - 0.016, fore + r - 0.012), DIM)
        rim = [
            (back, SIDE - 0.007),
            *[(u, v - 0.007) for u, v in round_],
            (fore + r - 0.006, 0.645),
        ]
        t.pipe([(u, v, TOP) for u, v in rim], 0.013, PLATE, 8, 0)
        line = [(-3.538, 1.256), (-3.538, 2.085), (-1.894, 2.085), (-1.894, 1.256)]
        frame = framed(line, 0.115)
        with t.faint(GREEN, 0.45):
            t.lining("left", SIDE, frame, 0.022, LINE, lift=0.0024)
        with t.fine():
            t.rivets(
                spaced((back + 0.02, SIDE, 1.2), (back + 0.02, SIDE, 2.15), 0.044),
                (0, 1, 0),
                GREEN,
                0.008,
            )
            t.rivets(
                spaced((back + 0.05, SIDE, low + 0.02), (-3.32, SIDE, low + 0.02), 0.075),
                (0, 1, 0),
                GREEN,
                0.008,
            )
            t.rivets(
                spaced((-2.45, SIDE, low + 0.02), (fore - 0.02, SIDE, low + 0.02), 0.075),
                (0, 1, 0),
                GREEN,
                0.008,
            )
            t.box((back - 0.002, back + 0.004), (SIDE - 0.03, SIDE), (low, TOP), GREEN)
            stub = [(0.0, 0.017), (0.075, 0.017), (0.08, 0.013)]
            t.turned((fore + r - 0.01, 0.9, 2.075), (9, 0.9, 2.075), stub, PLATE, 10)
        t.tube((-3.7, 0.955, low), (-3.7, 0.955, TOP + 0.02), 0.0165, STEEL, 12)
        with t.fine():
            t.turned(
                (-3.7, 0.955, low),
                (-3.7, 0.955, 9),
                [(0.0, 0.034), (0.014, 0.034), (0.02, 0.02)],
                STEEL,
                14,
            )
            t.ball((-3.7, 0.955, TOP + 0.024), 0.023, STEEL, 12)
            for z in (1.5, 2.12):
                t.box((-3.7, back), (0.946, 0.964), (z - 0.012, z + 0.012), PLATE, 0.002)
    for side, way, out in (("left", -1, SIDE), ("right", 1, -SIDE)):
        for k, figure in enumerate("578"):
            spot = (-2.715 + way * (k - 1) * 0.213, 1.694)
            with t.fine():
                t.lettering(
                    figure, side, out, spot, 0.158, GILT, "clarendon", shade=LINE, depth=0.003
                )


def framed(corners: Line, cut: float) -> Line:
    """The black line on a side sheet: its corners cut in round, and an arch in its foot over the crank pin's cover."""
    (x0, z0), (_, z1), (x1, _), _ = corners
    r, axle = 1.418 - WHEEL, WHEELS[2]
    lean = math.degrees(math.asin((z0 - WHEEL) / r))
    line = arc(x0, z0, cut, 90.0, 0.0, 5)
    line += arc(axle, WHEEL, r, 180.0 - lean, lean, 16)
    line += arc(x1, z0, cut, 180.0, 90.0, 5)
    line += arc(x1, z1, cut, 270.0, 180.0, 5)
    line += arc(x0, z1, cut, 0.0, -90.0, 5)
    return line


def footplate(t: Train) -> None:
    """The planks the crew stand on, the round covers over the back wheels on both sides of them, and the back of the
    firebox."""
    back, fore = ENDS[0] + 0.012, FIREBOX[0]
    with t.tinted(patches(0.3, 0.22, 4.0)):
        t.boards(
            "top",
            (back, fore),
            (-0.655, 0.655),
            (DECK, DECK + 0.028),
            6,
            PLANK,
            True,
            5,
            0.1,
            0.005,
            True,
        )
    x = WHEELS[2]
    with t.both_sides():
        t.sheet("side", [*hood(x, COVER), *hood(x, COVER - 0.01)[::-1]], (0.655, SIDE - 0.014), DIM)
        t.sheet("side", hood(x, COVER - 0.004), (0.655, 0.664), DIM)
        with t.fine():
            t.pipe([(u, 0.655, v) for u, v in hood(x, COVER)], 0.01, DIM.shaded(1.15), 8, 0)
        t.box((back, x - 0.76), (0.655, 0.95), (DECK, DECK + 0.02), PLANK.shaded(0.85), 0.004)
    backhead(t)
    reverser(t)


def backhead(t: Train) -> None:
    """The back of the firebox with the fire showing in its hole, the door swung aside, and round it what the driver
    works: the regulator, the gauge glass, the cocks to try the water by and a shelf for the oil cans."""
    x = FIREBOX[0]
    middle, r = BOILER
    iron = Paint((62, 60, 62), "iron")
    away = (-1, 0, 0)
    rim = CASE + 0.003
    shape = [*arc(0.0, middle, rim, 0.0, 180.0, 44), (-rim, DECK), (rim, DECK)]
    t.sheet("front", shape, (x - 0.012, x + 0.01), iron, bevel=0.003)
    hole = [
        (0.17 * math.cos(math.tau * k / 28), 1.54 + 0.135 * math.sin(math.tau * k / 28))
        for k in range(28)
    ]
    t.sheet("front", hole, (x - 0.0135, x - 0.012), FIRE)
    with t.fine():
        blaze = ((214, 86, 30), (232, 112, 36), (246, 146, 50), (255, 184, 80), (255, 216, 128))
        for k, colour in enumerate(blaze):
            size = 1.0 - 0.19 * k
            ring = [(size * y, 1.54 - 0.012 * k + size * (z - 1.54)) for y, z in hole]
            t.sheet("front", ring, (x - 0.0143 - 0.0008 * k, x - 0.0135), Paint(colour))
        lip = [(1.12 * y, 1.54 + 1.14 * (z - 1.54)) for y, z in hole]
        t.pipe([(x - 0.014, *p) for p in lip], 0.017, WORN, 8, 0, closed=True)
        rim = [p for p in arc(0.0, middle, r - 0.035, -4.0, 184.0, 40)]
        t.rivets(strung([(x - 0.012, *p) for p in rim], 0.075), away, iron, 0.012)
        for s in (-1, 1):
            t.rivets(
                spaced((x - 0.012, s * 0.612, 1.2), (x - 0.012, s * 0.612, 1.8), 0.075),
                away,
                iron,
                0.012,
            )
        for z in (1.28, 1.76):
            t.rivets([(x - 0.012, 0.12 * k, z) for k in range(-4, 5)], away, iron, 0.01)
        t.rivets(
            [(x - 0.012, s * y, 1.54) for s in (-1, 1) for y in (0.33, 0.46)], away, iron, 0.01
        )
    with t.moved(x - 0.034, -0.222, 1.54, 138.0):
        oval = [(math.cos(math.tau * k / 24), math.sin(math.tau * k / 24)) for k in range(24)]
        door = [(0.2 + 0.172 * u, 0.15 * v) for u, v in oval]
        t.sheet("front", door, (-0.03, -0.012), PLATE, bevel=0.004)
        # The plate inside it that keeps the fire off it, burnt brown.
        baffle = [(0.2 + 0.128 * u, 0.108 * v) for u, v in oval]
        t.sheet("front", baffle, (0.002, 0.008), Paint((112, 84, 70), "iron"), bevel=0.002)
        with t.fine():
            t.tube((-0.012, 0.2, 0), (0.002, 0.2, 0), 0.05, PLATE, 10)
            studs = [(0.008, 0.2 + 0.09 * u, 0.074 * v) for u, v in oval[3::6]]
            t.rivets(studs, (1, 0, 0), WORN, 0.009)
            for z in (-0.07, 0.07):
                t.box(
                    (-0.03, -0.004),
                    (-0.014, 0.16),
                    (z - 0.015, z + 0.015),
                    PLATE.shaded(1.4),
                    0.002,
                )
            t.tube((-0.017, 0, -0.11), (-0.017, 0, 0.11), 0.013, IRON, 10)
            grip = [
                (-0.02, 0.36, 0.035),
                (0.03, 0.385, 0.035),
                (0.03, 0.385, -0.045),
                (-0.02, 0.36, -0.045),
            ]
            t.pipe(grip, 0.0075, STEEL, 6, 0.015)
    t.box((x - 0.13, x - 0.01), (-0.24, 0.24), (1.83, 1.842), PLATE, 0.003)
    with t.fine():
        for s in (-1, 1):
            t.sheet(
                "side",
                [(x - 0.01, 1.83), (x - 0.11, 1.83), (x - 0.01, 1.73)],
                (s * 0.2 - 0.005, s * 0.2 + 0.005),
                PLATE,
            )
        t.box((x - 0.133, x - 0.127), (-0.24, 0.24), (1.83, 1.866), PLATE, 0.002)
        oil_can(t, Vector((x - 0.07, 0.12, 1.842)), 1.0, BRIGHT_BRASS)
        oil_can(t, Vector((x - 0.065, -0.05, 1.842)), 0.8, COPPER)
    regulator(t, x - 0.012)
    with t.fine():
        water(t, x - 0.012)


def oil_can(t: Train, at: Vector, size: float, paint: Paint) -> None:
    body = [
        (0.0, 0.0),
        (0.0, 0.045),
        (0.005, 0.047),
        (0.075, 0.044),
        (0.1, 0.03),
        (0.115, 0.012),
        (0.13, 0.013),
        (0.133, 0.0),
    ]
    t.turned(
        at, at + Vector((0, 0, 1)), [(a * size, r * size) for a, r in body], paint, 14, caps=False
    )
    spout = [at + Vector(p) * size for p in ((0, -0.04, 0.05), (0, -0.09, 0.1), (0, -0.115, 0.165))]
    t.pipe(spout, 0.0065 * size, paint, 6, 0.03)
    grip = [
        at + Vector(p) * size
        for p in ((0, 0.04, 0.02), (0, 0.085, 0.03), (0, 0.085, 0.09), (0, 0.035, 0.095))
    ]
    t.pipe(grip, 0.005 * size, paint, 6, 0.02)


def regulator(t: Train, x: float) -> None:
    """The regulator: a gland high on the firebox with the long bright handle across it."""
    z = 2.27
    gland = [
        (0.0, 0.085),
        (0.014, 0.085),
        (0.018, 0.06),
        (0.045, 0.055),
        (0.048, 0.068),
        (0.066, 0.068),
        (0.07, 0.034),
        (0.1, 0.032),
    ]
    t.turned((x, 0, z), (-9, 0, z), gland, BRIGHT_BRASS, 22)
    hub = Vector((x - 0.105, 0, z))
    t.turned(
        hub, hub - Vector((1, 0, 0)), [(-0.015, 0.046), (0.022, 0.046), (0.028, 0.034)], STEEL, 18
    )
    tip = hub + Vector((-0.012, 0.36, -0.13))
    t.bar([hub, hub.lerp(tip, 0.72)], 0.014, 0.036, STEEL)
    with t.fine():
        t.bolts(
            [(x - 0.014, y, z + v) for y, v in ((0.068, 0), (-0.068, 0), (0, 0.068), (0, -0.068))],
            (-1, 0, 0),
            BRASS,
            0.011,
        )
        t.nut(hub - Vector((0.026, 0, 0)), hub - Vector((0.044, 0, 0)), 0.024, STEEL)
    way = (tip - hub).normalized()
    grip = [(0.0, 0.0), (0.0, 0.014), (0.03, 0.013), (0.07, 0.019), (0.12, 0.016), (0.128, 0.0)]
    t.turned(hub.lerp(tip, 0.7), tip, grip, STEEL, 12, caps=False)
    t.tube(hub, hub - way * 0.12, 0.013, STEEL, 10)


def water(t: Train, x: float) -> None:
    """The gauge glass between its two cocks, and across from it the three cocks to try the water by."""
    y, low, high = 0.3, 2.0, 2.36
    glass = Paint((196, 214, 216), "glass")
    for z in (low, high):
        t.turned(
            (x, y, z),
            (-9, y, z),
            [(0.0, 0.036), (0.01, 0.036), (0.012, 0.02), (0.085, 0.02), (0.09, 0.012)],
            BRIGHT_BRASS,
            12,
        )
        up = 1 if z == low else -1
        t.turned(
            (x - 0.062, y, z - 0.03 * up),
            (x - 0.062, y, z + up),
            [(0.0, 0.02), (0.05, 0.02), (0.052, 0.026), (0.075, 0.026), (0.078, 0.016)],
            BRIGHT_BRASS,
            10,
        )
        t.tube((x - 0.062, y - 0.02, z), (x - 0.062, y - 0.075, z + 0.01), 0.0065, STEEL, 8)
        t.ball((x - 0.062, y - 0.078, z + 0.01), 0.011, STEEL, 8)
    t.tube((x - 0.062, y, low + 0.03), (x - 0.062, y, high - 0.03), 0.0105, glass, 10)
    t.pipe(
        [
            (x - 0.062, y, low - 0.02),
            (x - 0.062, y, low - 0.1),
            (x - 0.03, y + 0.02, 1.7),
            (x - 0.03, y + 0.02, 1.2),
        ],
        0.0075,
        COPPER,
        8,
        0.05,
    )
    for z in (2.0, 2.13, 2.26):
        t.turned(
            (x, -0.33, z),
            (-9, -0.33, z),
            [(0.0, 0.026), (0.008, 0.026), (0.01, 0.015), (0.075, 0.014), (0.08, 0.0)],
            BRIGHT_BRASS,
            12,
        )
        t.tube((x - 0.055, -0.33, z), (x - 0.055, -0.33, z - 0.05), 0.0065, BRIGHT_BRASS, 8)
        t.tube((x - 0.045, -0.33, z + 0.01), (x - 0.045, -0.39, z + 0.026), 0.0055, STEEL, 6)
        t.ball((x - 0.045, -0.393, z + 0.027), 0.0095, STEEL, 8)


def reverser(t: Train) -> None:
    """The gear these engines were the first to have: a screw turned by a wheel at the driver's left hand, whose nut draws
    the long rod to the valves."""
    y, z = 0.8, 1.78
    front, back = -2.26, -2.8
    foot = [
        (front - 0.05, 1.32),
        (front + 0.06, 1.32),
        (front + 0.03, z - 0.05),
        (front - 0.03, z - 0.05),
    ]
    t.sheet("side", foot, (y - 0.055, y + 0.055), PLATE, bevel=0.006)
    t.box((back + 0.02, back + 0.1), (y - 0.055, y + 0.055), (1.6, z - 0.05), PLATE, 0.006)
    for x in (front, back + 0.06):
        t.turned((x - 0.035, y, z), (9, y, z), [(0.0, 0.05), (0.07, 0.05)], PLATE, 18)
    t.box((back + 0.02, front), (y - 0.05, y + 0.05), (z - 0.11, z - 0.085), PLATE, 0.004)
    t.tube((back - 0.05, y, z), (front, y, z), 0.02, STEEL, 12)
    nut = -2.47
    t.box(
        (nut - 0.045, nut + 0.045),
        (y - 0.045, y + 0.045),
        (z - 0.05, z + 0.05),
        BRIGHT_BRASS,
        0.008,
    )
    t.bar([(nut, y + 0.06, z), (-2.17, y + 0.04, 1.48)], 0.014, 0.045, RODS)
    t.bar([(-2.17, y + 0.012, 1.475), (SHEET[1] + 0.07, y - 0.012, 1.473)], 0.016, 0.042, RODS)
    t.handwheel((back - 0.075, y, z), (-1, 0, 0), 0.15, Paint((64, 64, 68), "iron"), 4)
    with t.fine():
        n = 44
        thread = [(0.02 + 0.0105 * k, 0.0245 if k % 2 else 0.0195) for k in range(n)]
        t.turned((back + 0.07, y, z), (9, y, z), thread, STEEL, 10, caps=False)
        grip = Vector((back - 0.075, y + 0.09, z + 0.116))
        knob = [
            (0.0, 0.01),
            (0.012, 0.01),
            (0.016, 0.014),
            (0.06, 0.018),
            (0.078, 0.013),
            (0.082, 0.0),
        ]
        t.turned(grip, grip - Vector((1, 0, 0)), knob, STEEL, 12, caps=False)
        t.box(
            (back + 0.12, front - 0.05),
            (y + 0.052, y + 0.058),
            (z + 0.035, z + 0.062),
            BRASS,
            0.001,
        )
        t.turned(
            (-2.17, y + 0.03, 1.476),
            (-2.17, 9, 1.476),
            [(0.0, 0.03), (0.03, 0.03), (0.034, 0.018)],
            RODS,
            14,
        )


# The ends


def front(t: Train) -> None:
    """The red beam with the buffers and the hook, a chain either side of it, and the irons that clear the rails."""
    face, low, high = 3.384, 0.79, 1.108
    t.box((3.165, face), (-1.1, 1.1), (low, high), BEAM_RED, 0.012)
    with t.fine():
        for y in (-0.42, -0.2, 0.2, 0.42, -1.045, 1.045):
            for z in (low + 0.06, high - 0.06):
                washer = [(0.0, 0.03), (0.006, 0.03), (0.008, 0.024)]
                t.turned((face, y, z), (9, y, z), washer, BEAM_RED.shaded(0.85), 14)
                t.bolts([(face + 0.008, y, z)], (1, 0, 0), BEAM_RED.shaded(0.8), 0.019)
        # Where the beam's two planks meet.
        t.lining(
            "front",
            face,
            [(-1.08, 0.955), (1.08, 0.955)],
            0.004,
            BEAM_RED.shaded(0.45),
            closed=False,
        )
        t.bolts([(3.26, y, high) for y in (-0.95, -0.55, 0.55, 0.95)], (0, 0, 1), IRON, 0.018)
    buffers(t, face, 1)
    t.hook(face, 0.95, 1, IRON)
    t.links([(face + 0.215, 0, 0.97), (face + 0.225, 0, 0.42)], IRON, 0.19, 0.0145)
    side_chains(t, 3.2, 0.34, low, 1)
    with t.both_sides():
        guard = [
            (2.66, 0.83),
            (2.84, 0.83),
            (2.835, 0.5),
            (2.822, 0.065),
            (2.668, 0.065),
            (2.662, 0.5),
        ]
        t.sheet("side", guard, (0.737, 0.761), PLATE, bevel=0.004)
        t.box((2.665, 2.835), (0.632, 0.74), (0.82, 0.846), PLATE, 0.004)
        with t.fine():
            t.bolts([(u, 0.761, 0.79) for u in (2.7, 2.8)], (0, 1, 0), IRON, 0.016)
    t.lamp(3.084, 0.0, DECK, 1, PLATE)
    with t.fine():
        t.box((2.96, 3.16), (-0.1, 0.1), (DECK, DECK + 0.014), PLATE.shaded(1.3), 0.003)
        t.rivets(
            [(u, v, DECK + 0.014) for u in (2.98, 3.14) for v in (-0.08, 0.08)],
            (0, 0, 1),
            IRON,
            0.009,
        )


def side_chains(t: Train, x: float, y: float, z: float, way: int) -> None:
    """A chain on each side of the hook: a link through an eye under the beam and a long hook hanging from it."""
    for s in (-1, 1):
        v = s * y
        with t.fine():
            t.turned(
                (x, v, z + 0.01),
                (x, v, -9),
                [(0.0, 0.05), (0.02, 0.05), (0.022, 0.018), (0.05, 0.018)],
                IRON,
                12,
            )
            eye = [(x + u, v, z - 0.075 + w) for u, w in circle(0.0, 0.0, 0.03, 14)]
            t.pipe(eye, 0.011, IRON, 8, 0, closed=True)
            t.links([(x, v, z - 0.1), (x, v, z - 0.225)], IRON, 0.16, 0.0125)
        shape = [
            (0.0, -0.215),
            (0.0, -0.4),
            (way * 0.005, -0.445),
            (way * 0.04, -0.475),
            (way * 0.08, -0.45),
            (way * 0.1, -0.395),
        ]
        t.pipe(curved([(x + u, v, z + w) for u, w in shape], 4), 0.0165, IRON, 8, 0)


def buffers(t: Train, face: float, way: int) -> None:
    """The two buffers on a beam, forward (way 1) or back (-1): a round red stock on its flange, and a bright ram with a
    flat head."""
    z = 0.955
    stock = [
        (0.0, 0.168),
        (0.02, 0.167),
        (0.026, 0.142),
        (0.04, 0.129),
        (0.07, 0.122),
        (0.16, 0.112),
    ]
    stock += [(0.165, 0.121), (0.171, 0.124), (0.19, 0.124), (0.196, 0.12), (0.198, 0.062)]
    head = [
        (0.372, 0.056),
        (0.386, 0.075),
        (0.398, 0.12),
        (0.404, 0.16),
        (0.409, 0.166),
        (0.421, 0.166),
    ]
    head += [(0.429, 0.156), (0.437, 0.1), (0.44, 0.0)]
    with t.both_sides():
        y = 0.87
        foot, away = (face, y, z), (face + way * 9, y, z)
        t.turned(foot, away, stock, BEAM_RED, 32, caps=False)
        t.turned(foot, away, [(0.19, 0.054), (0.38, 0.054)], STEEL, 20, caps=False)
        t.turned(foot, away, head, WORN, 36, caps=False)
        spots = around((face + way * 0.02, y, z), (1, 0, 0), 0.152, 4, math.pi / 4)
        t.bolts(spots, (way, 0, 0), BEAM_RED.shaded(0.8), 0.016)
        with t.fine():
            ring = [(0.052, 0.128), (0.056, 0.131), (0.066, 0.1295), (0.07, 0.122)]
            t.turned(foot, away, ring, BEAM_RED, 32, caps=False)


def rear(t: Train) -> None:
    """Behind the back wheels on each side a plate cut to a curve with a step at its foot and one half way, and the pipe
    that sands the rails when she runs backwards."""
    with t.both_sides():
        outer = [
            (-3.815, 1.07),
            (-3.815, 0.88),
            (-3.8, 0.8),
            (-3.765, 0.755),
            (-3.705, 0.735),
            (-3.7, 0.5),
            (-3.72, 0.43),
            (-3.77, 0.385),
        ]
        inner = [
            (-3.58, 0.385),
            (-3.53, 0.45),
            (-3.49, 0.6),
            (-3.462, 0.75),
            (-3.435, 0.9),
            (-3.4, 1.0),
            (-3.385, 1.07),
        ]
        t.sheet("side", outer + inner, (0.955, 0.972), PLATE, bevel=0.003)
        for z, (a, b), reach in ((0.735, (-3.8, -3.55), 1.035), (0.385, (-3.86, -3.6), 1.045)):
            t.box((a, b), (0.85, reach), (z - 0.016, z), PLATE.shaded(1.2), 0.003)
            with t.fine():
                t.box((a, b), (reach - 0.008, reach), (z - 0.03, z + 0.008), WORN, 0.002)
                t.rivets(
                    spaced((a + 0.04, 0.99, z), (b - 0.04, 0.99, z), 0.06), (0, 0, 1), WORN, 0.007
                )
        with t.fine():
            t.bolts(
                [(x, 0.972, 1.03) for x in (-3.77, -3.66, -3.55, -3.44)], (0, 1, 0), PLATE, 0.012
            )
        pipe = [(-3.72, 0.8, 1.06), (-3.72, 0.8, 0.36), (-3.68, 0.765, 0.09)]
        t.pipe(pipe, 0.0165, PLATE, 10, 0.12)


def main() -> None:
    engine()
    tender()


def engine() -> None:
    t = Train()
    pins = wheels(t)
    rods(t, pins)
    frames(t)
    with t.fine():
        motion(t)
    under(t)
    deck(t)
    splashers(t)
    sandboxes(t)
    smokebox(t)
    chimney(t)
    boiler(t)
    mountings(t)
    whistle(t)
    steam_pipes(t)
    handrails(t)
    side_sheets(t)
    footplate(t)
    front(t)
    rear(t)
    t.grime(0.25, 1.0, 0.38, CHIMNEY)
    t.drop_hidden(20.0)
    t.save("eng_dx_goods")


# The tender


def tank_plan(inset: float = 0.0) -> Line:
    """The tank's outside seen from above, from its back's middle round the left side to the inner edge of its arm."""
    back, fore = TANK
    line = [(back + inset, 0.0)]
    line += arc(back + 0.05, WALL - 0.05, 0.05 - inset, 180.0, 90.0, 4)
    line += arc(fore - BEND, WALL - BEND, BEND - inset, 90.0, 0.0, 12)
    return [*line, (fore - inset, ARM)]


def from_tank(p: Vector) -> tuple[float, float, float]:
    """Which way the tank's outside faces at a spot on it."""
    side = math.copysign(1.0, p.y)
    if p.x > TANK[1] - BEND + 0.001:
        return (p.x - TANK[1] + BEND, p.y - side * (WALL - BEND), 0.0)
    if p.x < TANK[0] + 0.02:
        return (-1.0, 0.0, 0.0)
    return (0.0, side, 0.0)


def tank(t: Train) -> None:
    """The tank, two arms round the coal, of plates riveted together, with a thin black line along its foot and top."""
    left = tank_plan()[1:]
    left = [*left, (-0.56, ARM)]
    whole = left + [(x, -y) for x, y in left[::-1]]
    t.sheet("top", whole, (FOOT, LID - 0.006), GREEN)
    t.sheet("top", whole, (LID - 0.006, LID), TOPS)
    around_ = tank_plan()
    with t.both_sides():
        t.box((-0.56, TANK[1] - 0.012), (ARM - 0.004, ARM + 0.01), (1.2, LID - 0.006), DIM)
        for z in (1.297, 1.971):
            with t.faint(GREEN, 0.45):
                stripe(t, around_[5:], z, 0.024, LINE)
        rows = strung([(x, y, 0.0) for x, y in around_], 0.041)
        for z in (1.234, 2.072):
            row = [Vector((p.x, p.y, z)) for p in rows if p.y > 0.01]
            t.rivets(row, from_tank, GREEN, 0.0105)
        with t.fine():
            for x in (2.571, 1.094, -0.419, -1.909):
                row = spaced((x, WALL, 1.27), (x, WALL, 2.04), 0.07)
                t.rivets(row, (0, 1, 0), GREEN, 0.011)
            for x in (1.847, 0.343, -1.162):
                t.box((x, x + 0.052), (WALL - 0.002, WALL + 0.0022), (FOOT, LID - 0.013), GREEN)
                row = spaced(
                    (x + 0.026, WALL + 0.0022, 1.27), (x + 0.026, WALL + 0.0022, 2.04), 0.041
                )
                t.rivets(row, (0, 1, 0), GREEN, 0.0105)
                line = [(x + 0.0535, FOOT), (x + 0.0535, LID)]
                t.lining("left", WALL, line, 0.0045, GREEN.shaded(0.5), closed=False)
            grip = [
                (2.734, WALL, 1.975),
                (2.734, 1.018, 1.975),
                (2.734, 1.018, 1.315),
                (2.734, WALL, 1.315),
            ]
            t.pipe(grip, 0.0145, STEEL, 10, 0.035)
            for z in (1.315, 1.975):
                foot = [(0.0, 0.028), (0.006, 0.028), (0.01, 0.018)]
                t.turned((2.734, WALL, z), (2.734, 9, z), foot, GREEN, 14)
        for y in (0.14, 0.62):
            t.rivets(spaced((TANK[0], y, 1.27), (TANK[0], y, 2.04), 0.07), (-1, 0, 0), GREEN, 0.011)
    coping(t)
    arms(t)


def stripe(t: Train, line: Line, z: float, width: float, paint: Paint) -> None:
    """A painted line along the tank at one height."""
    low, high = z - width / 2, z + width / 2
    for (a, b), (c, d) in pairwise(line):
        one, two = (
            Vector(from_tank(Vector((*p, 0.0)))).normalized() * 0.0024 for p in ((a, b), (c, d))
        )
        if abs(a - c) < 1e-6:
            one = two = Vector((0.0024, 0, 0))
        p, q = Vector((a, b, 0)) + one, Vector((c, d, 0)) + two
        lift = Vector((0, 0, 1))
        t.face([p + lift * low, q + lift * low, q + lift * high, p + lift * high], paint, one + two)


def coping(t: Train) -> None:
    """The black sheet leaning out along the tank's sides and back that keeps the coal on, round where it ends in
    front."""
    ends = [2.738 - 0.13 * (1 - math.cos(math.radians(15.0 * k))) for k in range(7)]
    side = [(x, WALL) for x in ends] + arc(TANK[0] + 0.05, WALL - 0.05, 0.05, 90.0, 180.0, 5)
    plan = side + [(x, -y) for x, y in side[::-1]]

    def shape(x: float, _: float) -> Line:
        high = 0.165
        if x > ends[-1]:
            high = 0.035 + 0.13 * math.sqrt(max(0.0, 1.0 - ((x - ends[-1]) / 0.13) ** 2))
        return [
            (0.55 * u * u + 0.02 * u, LID - 0.012 + u) for u in (k * high / 5 for k in range(6))
        ]

    rows = t.coping(plan, shape, PLATE, PLATE.shaded(1.15), 0.007)
    with t.fine():
        t.pipe([row[-1] for row in rows], 0.0105, PLATE.shaded(1.2), 8, 0)
        for s in (1, -1):
            for x in (2.2, 1.45, 0.7, -0.05, -0.8, -1.55, -2.15):
                # The strips inside that hold it up.
                leg = [
                    (x, s * (WALL - 0.09), LID + 0.004),
                    (x, s * (WALL - 0.012), LID + 0.012),
                    (x, s * (WALL + 0.004), LID + 0.13),
                ]
                t.bar(leg, 0.007, 0.03, PLATE.shaded(1.25), up=(1, 0, 0))
                t.rivets([(x, s * (WALL - 0.07), LID + 0.008)], (0, 0, 1), TOPS, 0.009)


def arms(t: Train) -> None:
    """What stands on the tank: the spindles of the water valves and a lidded pot on the left arm in front, and behind
    the coal the lid the tank is filled by."""
    with t.fine():
        for x, y in ((2.86, 0.74), (2.72, 0.84)):
            stem = [
                (0.0, 0.03),
                (0.01, 0.03),
                (0.014, 0.017),
                (0.03, 0.015),
                (0.032, 0.009),
                (0.075, 0.009),
            ]
            t.turned((x, y, LID), (x, y, 9), stem, BRASS, 12)
            t.tube((x - 0.045, y, LID + 0.078), (x + 0.045, y, LID + 0.078), 0.0085, IRON, 8)
            t.ball((x - 0.047, y, LID + 0.078), 0.0125, IRON, 8)
            t.ball((x + 0.047, y, LID + 0.078), 0.0125, IRON, 8)
        with t.both_sides():
            front_edge = strung([(x, y, LID) for x, y in tank_plan(0.028)[6:]], 0.07)
            t.rivets(front_edge, (0, 0, 1), TOPS.shaded(1.15), 0.009)
            t.rivets(
                spaced((2.8, ARM + 0.026, LID), (-0.5, ARM + 0.026, LID), 0.08),
                (0, 0, 1),
                TOPS.shaded(1.15),
                0.009,
            )
    x, y = 2.56, 0.76
    grey = Paint((104, 106, 110), "iron")
    pot = [
        (0.0, 0.0),
        (0.0, 0.07),
        (0.006, 0.073),
        (0.012, 0.07),
        (0.17, 0.072),
        (0.172, 0.077),
        (0.186, 0.077),
        (0.192, 0.066),
        (0.205, 0.03),
        (0.21, 0.0),
    ]
    t.turned((x, y, LID), (x, y, 9), pot, grey, 20, caps=False)
    with t.fine():
        t.turned(
            (x, y, LID + 0.205),
            (x, y, 9),
            [(0.0, 0.01), (0.012, 0.009), (0.018, 0.016), (0.03, 0.012), (0.033, 0.0)],
            grey,
            10,
        )
        bail = [
            (x, y + 0.074 * math.cos(a), LID + 0.14 + 0.12 * math.sin(a))
            for a in (math.pi * k / 10 for k in range(11))
        ]
        t.pipe(bail, 0.0045, IRON, 6, 0)
    x = -1.93
    filler = [
        (0.0, 0.222),
        (0.012, 0.222),
        (0.016, 0.206),
        (0.078, 0.205),
        (0.08, 0.226),
        (0.092, 0.228),
        (0.1, 0.222),
        (0.112, 0.16),
        (0.118, 0.0),
    ]
    t.turned((x, 0, LID), (x, 0, 9), filler, TOPS.shaded(0.9), 36, caps=False)
    with t.fine():
        t.bolts(
            [
                (x + 0.214 * math.cos(a), 0.214 * math.sin(a), LID + 0.01)
                for a in (math.tau * k / 10 for k in range(10))
            ],
            (0, 0, 1),
            IRON,
            0.009,
        )
        t.box((x - 0.26, x - 0.19), (-0.045, 0.045), (LID + 0.02, LID + 0.1), PLATE, 0.004)
        t.tube((x - 0.232, -0.06, LID + 0.088), (x - 0.232, 0.06, LID + 0.088), 0.012, IRON, 10)
        ring = [
            (
                x + 0.1 + 0.02 * math.sin(a),
                0.055 * math.cos(a),
                LID + 0.125 + 0.052 * abs(math.sin(a)),
            )
            for a in (math.pi * k / 10 for k in range(11))
        ]
        t.pipe(ring, 0.0085, STEEL, 8, 0)


def underframe(t: Train) -> None:
    """The tender's frames outside its wheels, in front as high as the floor, under two black beads and a ledge along the
    tank, with the wheels, their springs, axleboxes and guards."""
    black = Paint((26, 26, 29))
    for k, x in enumerate(AXLES):
        t.wheels(
            x,
            SMALL,
            GREEN,
            10,
            tyre=WORN,
            rim=Paint((38, 38, 42)),
            spoke=(0.056, 0.042),
            boss=0.12,
            skew=(6.0, 22.0, 13.0)[k],
            sides=52,
        )
    low, high = 0.945, 1.146
    line = [(-2.37, low)]
    for x in AXLES[::-1]:
        line += [(x - 0.48, low), (x - 0.435, 0.893), (x - 0.4, 0.893), (x - 0.355, low)]
        line += [(x + 0.355, low), (x + 0.4, 0.893), (x + 0.435, 0.893), (x + 0.48, low)]
    line += [
        (3.42, low),
        (3.42, 1.205),
        (2.96, 1.202),
        (2.94, 1.19),
        (2.915, 1.155),
        (2.9, high),
        (-2.37, high),
    ]
    with t.both_sides():
        t.sheet("side", line, (1.006, FRAME), GREEN)
        # The two beads and the ledge between them are too thin for afar, where there is only a step as green as the
        # tank, dark where it faces up, so that no bright line breaks into dots.
        step = [(0.95, 1.135), (0.95, 1.212), (0.98, 1.212), (0.988, 1.203), (0.988, 1.156)]
        step += [(1.025, 1.156), (1.0345, 1.147), (1.0345, 1.135)]
        t.sheet("front", step, (-2.37, 2.91), GREEN)
        for (y, z), (u, v) in (step[1:3], step[2:4], step[4:6], step[5:7]):
            strip = [(-2.37, y, z), (2.91, y, z), (2.91, u, v), (-2.37, u, v)]
            t.face([Vector(q) + Vector((0, 0, 0.0008)) for q in strip], black, (0, 0, 1))
        with t.fine():
            t.sheet("top", rect(-2.36, 2.9, WALL - 0.01, 1.008), (1.158, 1.166), GREEN.shaded(0.9))
            t.box((-2.372, 2.93), (WALL - 0.004, 0.99), (1.164, 1.214), black, 0.008)
            t.box((-2.375, 2.915), (1.0, 1.037), (1.13, 1.166), black, 0.01)
            end = [(0.955, 1.12), (0.955, 1.215), (0.991, 1.215), (0.991, 1.168), (1.038, 1.168)]
            t.sheet("front", [*end, (1.038, 1.12)], (-2.384, -2.366), black)
        with t.fine():
            lap = [(2.73, low), *[p for p in line if p[0] > 2.8], (2.73, high)]
            t.sheet("side", lap, (FRAME - 0.002, FRAME + 0.003), GREEN)
            t.rivets(
                spaced((2.76, FRAME + 0.003, low + 0.02), (3.4, FRAME + 0.003, low + 0.02), 0.08),
                (0, 1, 0),
                GREEN,
                0.009,
            )
            for x in (2.43, 1.03, 0.394, 0.114, -0.171, -0.824, -1.477, -1.757):
                washer = [(0.0, 0.032), (0.006, 0.032), (0.009, 0.026)]
                t.turned((x, FRAME, 1.0), (x, 9, 1.0), washer, GREEN.shaded(1.1), 16)
                t.bolts([(x, FRAME + 0.008, 1.0)], (0, 1, 0), GREEN.shaded(0.7), 0.016)
        for x in AXLES:
            axlebox(t, x)
        t.bar(
            [(AXLES[0] + 0.2, 0.985, 0.402), (AXLES[2] - 0.2, 0.985, 0.402)],
            0.018,
            0.048,
            SPRINGS.shaded(1.2),
        )
        stay = [
            (-0.86, low + 0.02),
            (-0.75, low + 0.02),
            (-0.755, 0.46),
            (-0.72, 0.43),
            (-0.72, 0.378),
            (-0.9, 0.378),
            (-0.9, 0.43),
            (-0.865, 0.46),
        ]
        t.sheet("side", stay, (0.994, 1.006), GREEN.shaded(0.85))
        with t.fine():
            t.bolts([(x, 1.006, 0.404) for x in (-0.87, -0.75)], (0, 1, 0), IRON, 0.016)
    t.box((TANK[0], 2.9), (-0.99, 0.99), (1.09, 1.16), PLATE.shaded(0.7))
    for x in (2.75, 0.9, -0.95):
        t.box((x - 0.03, x + 0.03), (-1.006, 1.006), (0.95, 1.12), PLATE.shaded(0.8))
    t.box((3.29, 3.4), (-1.0, 1.0), (0.86, 1.1), PLATE, 0.008)


def axlebox(t: Train, x: float) -> None:
    """One axlebox under its spring between the legs of its guard."""
    legs = [
        (x - 0.29, 0.96),
        (x - 0.282, 0.76),
        (x - 0.205, 0.38),
        (x - 0.115, 0.38),
        (x - 0.115, 0.735),
    ]
    legs += [(2 * x - u, v) for u, v in legs[::-1]]
    t.sheet("side", legs, (0.99, 1.006), GREEN.shaded(0.92), bevel=0.003)
    for s in (-1, 1):
        ends = sorted((x + s * 0.12, x + s * 0.172))
        t.box(ends, (1.004, 1.016), (0.43, 0.735), PLATE, 0.003)
        t.rivets(
            [(x + s * 0.15, 1.016, z) for z in (0.476, 0.532, 0.588, 0.644, 0.7)],
            (0, 1, 0),
            SPRINGS,
            0.015,
        )
    black = Paint((44, 44, 48))
    box = [(0.93, 0.437), (1.088, 0.437), (1.088, 0.628), (1.0, 0.712), (0.93, 0.712)]
    t.sheet("front", box, (x - 0.116, x + 0.116), black, bevel=0.007)
    t.box((x - 0.07, x + 0.07), (0.92, 1.05), (0.375, 0.44), black.shaded(0.8), 0.008)
    lid = [(1.094, 0.62), (1.099, 0.63), (0.998, 0.727), (0.993, 0.717)]
    t.sheet("front", lid, (x - 0.095, x + 0.095), black.shaded(1.35))
    with t.fine():
        t.tube((x - 0.07, 1.0, 0.727), (x + 0.07, 1.0, 0.727), 0.011, IRON, 8)
        t.box((x - 0.016, x + 0.016), (1.09, 1.108), (0.618, 0.64), IRON, 0.003)
        t.lining("left", 1.088, rect(x - 0.085, x + 0.085, 0.462, 0.6), 0.004, black.shaded(1.6))
        t.bolts([(x + u, 1.088, 0.53) for u in (-0.05, 0.05)], (0, 1, 0), black.shaded(1.3), 0.013)
    t.box((x - 0.036, x + 0.036), (0.99, 1.04), (0.7, 0.765), PLATE)
    t.spring(x, 1.016, 0.902, 0.79, SPRINGS, 10, 0.014, 0.072, 0.0126)
    with t.fine():
        for s in (-1, 1):
            t.tube((x + s * 0.4, 0.985, 0.912), (x + s * 0.4, 1.047, 0.912), 0.019, SPRINGS, 10)


def brakes(t: Train) -> None:
    """The wooden blocks behind the first two pairs of wheels on their iron hangers, the rods that pull them on and the
    shaft across."""
    wood = Paint((112, 82, 56), "matte")
    pull = 0.345
    with t.both_sides():
        for x in AXLES[:2]:
            block = arc(x, SMALL, SMALL + 0.01, 168.5, 209.5, 8) + [
                (x - 0.7, 0.288),
                (x - 0.735, 0.34),
                (x - 0.735, 0.64),
                (x - 0.71, 0.687),
            ]
            t.sheet("side", block, (0.725, 0.868), wood, bevel=0.006)
            hang = [(x - 0.745, 0.797, 1.08), (x - 0.745, 0.797, 0.3)]
            t.bar(hang, 0.055, 0.02, PLATE, up=(1, 0, 0))
            with t.fine():
                t.bolts([(x - 0.756, 0.797, z) for z in (0.42, 0.56)], (-1, 0, 0), IRON, 0.017)
                for z in (0.36, 0.44, 0.53, 0.62):
                    t.lining(
                        "left",
                        0.868,
                        [(x - 0.72, z), (x - 0.61, z + 0.004)],
                        0.003,
                        wood.shaded(0.5),
                        closed=False,
                    )
                t.turned(
                    (x - 0.745, 0.88, pull),
                    (x - 0.745, 9, pull),
                    [(0.0, 0.03), (0.06, 0.03), (0.066, 0.018)],
                    IRON,
                    12,
                )
        with t.fine():
            t.tube(
                (AXLES[0] - 0.745, 0.925, pull), (-0.86, 0.925, pull), 0.0125, PLATE.shaded(1.2), 8
            )
        arm = arc(-0.81, 0.53, 0.045, 0.0, 180.0, 8) + arc(-0.81, pull, 0.03, 180.0, 360.0, 8)
        t.sheet("side", arm, (0.905, 0.925), PLATE, bevel=0.004)
        for x in AXLES[:2]:
            t.tube((x - 0.745, 0.0, pull), (x - 0.745, 0.9, pull), 0.02, PLATE, 10)
        t.tube((-0.81, 0.0, 0.53), (-0.81, 0.99, 0.53), 0.03, PLATE, 12)


def steps(t: Train) -> None:
    """The two steps up to the floor on each side, the upper on a short plate, the lower on a long one that runs back to
    the axlebox, and the upright with its rail that the crew hold on to."""
    with t.both_sides():
        t.sheet("side", rect(2.834, 3.151, 0.735, 0.95), (0.984, 0.998), PLATE, bevel=0.003)
        t.box((2.82, 3.165), (0.86, 1.072), (0.72, 0.737), PLATE.shaded(1.3), 0.003)
        low = [
            (3.115, 0.636),
            (2.882, 0.64),
            (2.855, 0.615),
            (2.83, 0.6),
            (2.785, 0.592),
            (2.27, 0.592),
        ]
        low += [(2.27, 0.44), (2.892, 0.44), (2.98, 0.46), (3.057, 0.512), (3.1, 0.58)]
        t.sheet("side", low, (1.018, 1.032), PLATE, bevel=0.003)
        t.box((2.86, 3.1), (0.86, 1.085), (0.425, 0.44), PLATE.shaded(1.3), 0.003)
        t.box((3.15, 3.195), (1.026, 1.042), (0.394, 1.2), PLATE, 0.003)
        t.box((3.1, 3.2), (0.99, 1.06), (0.385, 0.398), PLATE, 0.003)
        with t.fine():
            for (a, b), reach, z in (((2.82, 3.165), 1.072, 0.737), ((2.86, 3.1), 1.085, 0.44)):
                t.box((a, b), (reach - 0.009, reach), (z - 0.03, z + 0.008), WORN, 0.002)
                t.rivets(
                    spaced((a + 0.03, 0.96, z), (b - 0.03, 0.96, z), 0.06), (0, 0, 1), WORN, 0.007
                )
            t.bolts([(u, 1.032, 0.516) for u in (2.32, 2.4)], (0, 1, 0), IRON, 0.014)
            t.bolts([(3.172, 1.042, z) for z in (0.97, 1.08)], (0, 1, 0), IRON, 0.013)
            post = [(0.0, 0.026), (0.02, 0.026), (0.026, 0.0145), (0.81, 0.0145)]
            t.turned((3.172, 1.0, 1.2), (3.172, 1.0, 9), post, STEEL, 12)
            t.ball((3.172, 1.0, 2.02), 0.024, STEEL, 12)
            rail = [
                (3.345, 1.0, 1.965),
                (3.345, 1.0, 2.02),
                (2.952, 1.0, 2.02),
                (2.952, 1.0, 1.955),
                (2.952, 0.83, 1.95),
            ]
            t.pipe(rail, 0.0135, STEEL, 10, 0.02)
            t.ball(rail[0], 0.019, STEEL, 10)


def platform(t: Train) -> None:
    """The planked floor in front of the tank, the plate that holds the coal back with a hole to shovel it out by, the
    brake on the right, and the plate the fireman steps over the gap on."""
    with t.tinted(patches(0.3, 0.22, 4.0)):
        t.boards(
            "top",
            (2.875, 3.415),
            (-1.0, 1.0),
            (FLOOR - 0.03, FLOOR),
            4,
            PLANK,
            True,
            8,
            0.1,
            0.005,
            True,
        )
    x, high = 2.862, 1.684
    hole = [
        (-0.27, 1.15),
        (0.27, 1.15),
        (0.27, 1.42),
        *arc(0.14, 1.42, 0.13, 0.0, 90.0, 5),
        *arc(-0.14, 1.42, 0.13, 90.0, 180.0, 5),
    ]
    t.sheet("front", rect(-ARM, ARM, FLOOR - 0.02, high), (x - 0.012, x), GREEN, [hole])
    with t.fine():
        t.pipe([(x, y, z) for y, z in hole], 0.011, GREEN.shaded(0.85), 6, 0, closed=True)
        t.pipe([(x - 0.006, -ARM, high), (x - 0.006, ARM, high)], 0.014, GREEN.shaded(0.85), 8, 0)
        for y in (-ARM + 0.03, ARM - 0.03):
            t.rivets(spaced((x, y, 1.16), (x, y, high - 0.04), 0.05), (1, 0, 0), GREEN, 0.0095)
        for s in (-1, 1):
            t.rivets(
                spaced((TANK[1], s * (ARM + 0.03), 1.24), (TANK[1], s * (ARM + 0.03), 2.06), 0.05),
                (1, 0, 0),
                GREEN,
                0.0095,
            )
        plate = [(3.35, -0.62), (3.605, -0.6), (3.605, 0.6), (3.35, 0.62)]
        t.sheet("top", plate, (1.166, 1.172), WORN)
        t.tube((3.35, -0.62, 1.15), (3.35, 0.62, 1.15), 0.018, IRON, 10)
        t.rivets(
            [(u, 0.1 * k, 1.172) for u in (3.4, 3.57) for k in range(-5, 6)], (0, 0, 1), WORN, 0.008
        )
    hand_brake(t)
    with t.fine():
        shovel(t)


def hand_brake(t: Train) -> None:
    """The brake in front of the right arm: an iron column with a screw in it, turned by a wheel with a handle."""
    x, y = 3.08, -0.737
    column = [
        (0.0, 0.082),
        (0.014, 0.082),
        (0.018, 0.05),
        (0.05, 0.038),
        (0.1, 0.031),
        (0.9, 0.027),
        (0.94, 0.036),
        (0.965, 0.042),
        (0.98, 0.036),
        (0.985, 0.016),
    ]
    column += [(1.2, 0.016)]
    t.turned((x, y, FLOOR), (x, y, 9), column, STEEL, 16)
    way = Vector((0.16, 0.0, 1.0)).normalized()
    hub = Vector((x, y, FLOOR + 1.2))
    t.handwheel(hub, way, 0.145, Paint((56, 56, 60), "iron"), 4)
    with t.fine():
        t.bolts(
            [
                (x + 0.06 * u, y + 0.06 * v, FLOOR + 0.014)
                for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1))
            ],
            (0, 0, 1),
            IRON,
            0.011,
        )
        t.box((TANK[1], x), (y - 0.02, y + 0.02), (1.87, 1.9), PLATE, 0.004)
        t.turned((x, y, 1.86), (x, y, 9), [(0.0, 0.044), (0.05, 0.044)], PLATE, 14)
        grip = hub + Vector((-0.02, 0.135, 0.01))
        knob = [
            (0.0, 0.01),
            (0.014, 0.01),
            (0.018, 0.013),
            (0.06, 0.017),
            (0.08, 0.013),
            (0.085, 0.0),
        ]
        t.turned(grip, grip + way, knob, STEEL, 10, caps=False)


def shovel(t: Train) -> None:
    """The fireman's shovel, laid down in front of the coal."""
    ash = Paint((146, 112, 74), "matte")
    with t.moved(3.02, 0.12, FLOOR + 0.012, 22.0):
        blade = [
            (-0.12, -0.13),
            (0.14, -0.14),
            (0.19, -0.09),
            (0.19, 0.09),
            (0.14, 0.14),
            (-0.12, 0.13),
        ]
        t.sheet("top", [(-u, v) for u, v in blade], (0.0, 0.006), WORN)
        with t.moved(0.12, 0.0, 0.006, 8.0, "Y"):
            t.tube((0.0, 0, 0.0), (0.1, 0, 0.012), 0.022, WORN, 8)
        t.pipe(
            curved([(0.2, 0, 0.02), (0.36, 0.02, 0.055), (0.62, 0.0, 0.06)], 4), 0.0155, ash, 8, 0
        )
        t.tube((0.62, -0.05, 0.06), (0.62, 0.05, 0.06), 0.0155, ash, 8)


def load(t: Train) -> None:
    """The coal, in big lumps heaped up before the tool box and falling away to the hole it is shovelled out by."""
    first, last, half = -0.56, 2.76, ARM

    def top(x: float, y: float) -> float:
        along = (x - first) / (last - first)
        heap = 0.35 * math.exp(-(((along - 0.27) / 0.2) ** 2)) + 0.13 * math.exp(
            -(((along - 0.58) / 0.16) ** 2)
        )
        drop = 0.85 * max(0.0, (along - 0.62) / 0.38) ** 1.3
        rough = 0.09 * noise.noise(Vector((x * 2.6, y * 2.6, 2.3))) + 0.03 * noise.noise(
            Vector((x * 9, y * 9, 7.1))
        )
        height = 2.15 + heap * (1.0 - 0.55 * (y / half) ** 2) - drop + rough
        # Against the sides it lies no higher than the tank, or one would see under it.
        return min(height, LID + 0.035 + 1.1 * min(half - abs(y), x - first))

    t.coal((first, last), (-half, half), top, 5, (0.12, 0.23), spread=0.62, loose=0.6)
    rng = random.Random(21)

    def piece() -> Paint:
        return COAL.varied(rng, 0.35).as_("paint" if rng.random() < 0.1 else "matte")

    for _ in range(20):
        x, y = rng.uniform(-0.4, 1.7), rng.uniform(-0.42, 0.42)
        t.lump((x, y, top(x, y) + 0.05), rng.uniform(0.12, 0.175), COAL.varied(rng, 0.3), rng)
    with t.fine():
        for _ in range(70):
            x, y = rng.uniform(first, last), rng.uniform(-half, half) * 0.95
            t.lump((x, y, top(x, y) + 0.012), rng.uniform(0.022, 0.055), piece(), rng)
        for _ in range(26):
            x, y = 2.86 + abs(rng.gauss(0.0, 0.13)), rng.gauss(0.0, 0.2)
            t.lump((x, y, FLOOR + 0.006), rng.uniform(0.01, 0.032), piece(), rng)
        for _ in range(44):
            x, y = rng.uniform(first, 2.4), half + 0.02 + abs(rng.gauss(0.0, 0.1))
            spot = (x, math.copysign(min(y, 0.9), rng.random() - 0.5), LID + 0.004)
            t.lump(spot, rng.uniform(0.007, 0.022), piece(), rng)


def tool_box(t: Train) -> None:
    """The plank chest across the tank behind the coal under a thick lid, with iron straps and a padlock."""
    (a, b), half, low, high = (-1.554, -0.6), 0.5, LID, 2.55
    with t.tinted(patches(0.16, 0.16, 3.0)):
        for x in ((a, a + 0.03), (b - 0.03, b)):
            t.boards(
                "front", (-half, half), (low, high), x, 2, WOOD, seed=4, groove=0.005, plain=True
            )
        for y in ((-half, -half + 0.03), (half - 0.03, half)):
            t.boards(
                "side",
                (a + 0.03, b - 0.03),
                (low, high),
                y,
                2,
                WOOD,
                seed=6,
                groove=0.005,
                plain=True,
            )
        t.boards(
            "top",
            (a - 0.035, b + 0.035),
            (-half - 0.035, half + 0.035),
            (high, high + 0.032),
            4,
            WOOD,
            seed=3,
            groove=0.005,
            plain=True,
        )
    t.box(
        (a - 0.035, b + 0.035),
        (-half - 0.035, half + 0.035),
        (high - 0.05, high + 0.0055),
        WOOD.shaded(0.94),
    )
    with t.fine():
        for x in (-1.36, -0.8):
            t.box(
                (x - 0.024, x + 0.024),
                (-half - 0.04, half + 0.04),
                (high + 0.03, high + 0.038),
                LINE,
                0.002,
            )
            t.bolts(
                [(x, y, high + 0.038) for y in (-0.42, -0.14, 0.14, 0.42)], (0, 0, 1), IRON, 0.009
            )
            for s in (-1, 1):
                t.box(
                    (x - 0.024, x + 0.024),
                    sorted((s * (half + 0.035), s * (half + 0.042))),
                    (high - 0.05, high + 0.038),
                    LINE,
                    0.002,
                )
                t.box(
                    (x - 0.024, x + 0.024),
                    sorted((s * half, s * (half + 0.007))),
                    (low + 0.02, high - 0.05),
                    LINE,
                    0.002,
                )
                t.bolts(
                    [(x, s * (half + 0.007), z) for z in (low + 0.08, low + 0.28)],
                    (0, s, 0),
                    IRON,
                    0.009,
                )
        t.box((b + 0.034, b + 0.042), (-0.025, 0.025), (high - 0.12, high + 0.02), IRON, 0.002)
        t.box((b + 0.03, b + 0.056), (-0.027, 0.027), (high - 0.185, high - 0.125), BRASS, 0.006)
        for s in (-1, 1):
            loop = [
                (-1.17, s * half, 2.36),
                (-1.17, s * (half + 0.034), 2.35),
                (-0.99, s * (half + 0.034), 2.35),
                (-0.99, s * half, 2.36),
            ]
            t.pipe(loop, 0.009, IRON, 8, 0.02)


def tail(t: Train) -> None:
    """The red beam behind with buffers, hook and chains, the lamp, the rungs up the back of the tank, and the irons that
    clear the rails."""
    face, low, high = -2.49, 0.8, 1.15
    t.box((face, -2.365), (-1.1, 1.1), (low, high), BEAM_RED, 0.012)
    with t.fine():
        for y in (-0.42, -0.2, 0.2, 0.42, -1.045, 1.045):
            for z in (low + 0.06, high - 0.06):
                washer = [(0.0, 0.03), (0.006, 0.03), (0.008, 0.024)]
                t.turned((face, y, z), (-9, y, z), washer, BEAM_RED.shaded(0.85), 14)
                t.bolts([(face - 0.008, y, z)], (-1, 0, 0), BEAM_RED.shaded(0.8), 0.019)
        t.lining(
            "back",
            face,
            [(-1.08, 0.975), (1.08, 0.975)],
            0.004,
            BEAM_RED.shaded(0.45),
            closed=False,
        )
        t.bolts([(-2.42, y, high) for y in (-0.95, -0.55, 0.55, 0.95)], (0, 0, 1), IRON, 0.018)
    buffers(t, face, -1)
    t.hook(face, 0.96, -1, IRON)
    t.links([(face - 0.215, 0, 0.98), (face - 0.222, 0, 0.5)], IRON, 0.19, 0.0145)
    end = face - 0.222
    shape = [(0.0, 0.52), (0.0, 0.36), (-0.012, 0.31), (-0.05, 0.275), (-0.095, 0.3), (-0.11, 0.35)]
    with t.fine():
        t.pipe(curved([(end + u, 0, z) for u, z in shape], 4), 0.018, IRON, 8, 0)
    side_chains(t, -2.43, 0.34, low, -1)
    back = TANK[0]
    for y in (-0.64, 0.64):
        with t.fine():
            t.box((back - 0.03, back), (y - 0.025, y + 0.025), (1.36, 1.56), PLATE, 0.004)
            t.bolts([(back - 0.03, y, z) for z in (1.39, 1.44)], (-1, 0, 0), IRON, 0.01)
    t.lamp(back - 0.105, -0.64, 1.4, -1, PLATE, Paint((214, 40, 34)))
    with t.both_sides():
        with t.fine():
            for z in (1.56, 1.94):
                rung = [
                    (back, 0.232, z),
                    (back - 0.075, 0.232, z),
                    (back - 0.075, 0.432, z),
                    (back, 0.432, z),
                ]
                t.pipe(rung, 0.0125, STEEL, 8, 0.03)
                for y in (0.232, 0.432):
                    t.turned(
                        (back, y, z),
                        (-9, y, z),
                        [(0.0, 0.026), (0.005, 0.026), (0.008, 0.016)],
                        GREEN,
                        12,
                    )
        guard = [
            (-2.5, 0.84),
            (-2.4, 0.84),
            (-2.418, 0.5),
            (-2.425, 0.09),
            (-2.485, 0.09),
            (-2.498, 0.5),
        ]
        t.sheet("side", guard, (0.737, 0.761), PLATE, bevel=0.004)


def couplings(t: Train) -> None:
    """What joins the tender to the engine under the floor: the bar she pulls it by, the chains beside it and the two
    pipes that bring her its water."""
    t.sheet(
        "top",
        [(3.3, -0.05), *arc(3.52, 0.0, 0.07, -90.0, 90.0, 8), (3.3, 0.05)],
        (0.92, 0.955),
        WORN,
    )
    with t.both_sides():
        t.links([(3.4, 0.33, 0.95), (3.47, 0.33, 0.88), (3.56, 0.33, 0.94)], IRON, 0.1, 0.0095)
        x, y = 3.06, 0.5
        t.tube((x, y, 0.62), (x, y, 1.1), 0.042, PLATE, 12)
        t.box((x - 0.08, x + 0.08), (y - 0.07, y + 0.07), (0.41, 0.62), PLATE, 0.012)
        hose = curved(
            [(x + 0.06, y, 0.5), (x + 0.2, y, 0.49), (x + 0.36, y, 0.47), (x + 0.5, y, 0.5)], 5
        )
        t.pipe(hose, 0.034, Paint((58, 46, 40), "matte"), 10, 0)
        t.nut((x + 0.08, y, 0.5), (x + 0.13, y, 0.498), 0.052, BRASS)
        t.nut((x + 0.44, y, 0.485), (x + 0.49, y, 0.497), 0.05, BRASS)


def tender() -> None:
    t = Train()
    underframe(t)
    brakes(t)
    tank(t)
    steps(t)
    platform(t)
    load(t)
    tool_box(t)
    tail(t)
    with t.fine():
        couplings(t)
    t.grime(0.25, 1.0)
    t.drop_hidden(20.0)
    t.save("tnd_dx_goods")


main()
