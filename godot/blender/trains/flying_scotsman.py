"""The London and North Eastern Railway's Pacific No. 4472 Flying Scotsman of 1923, Gresley's class A1 as she ran in apple
green, with her corridor tender.

Shape and sizes are the old game's drawing's (`GresleyPacific` in `trains.py`), as solid parts. After photographs of her at
Doncaster, Carnforth and on the road in 2005 her cab with its sliding windows in wood, the lined bands, the clad cylinders with
their covers, the steam pipes, the smokebox door on its bright straps, the motion with its Walschaerts gear and the levers
for her middle cylinder, the lamps, the drain pipes and her tender's frames are drawn anew, and her green is the green she wears
there. x is forward, y to her left and z up from the rails.
"""

import math
import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    Motion,
    arched_name,
    axlebox,
    backhead,
    brakes,
    cab_floor,
    cab_side,
    rod,
    sand_pipe,
    seat,
    smokebox_door,
    steps,
)
from old_drawing import Old
from steam_parts import (
    LINE,
    buffer,
    clad_cylinder,
    door_straps,
    head_lamp,
    lined_band,
    plug,
    radius_of,
    recoloured,
    ring_rivets,
    steam_pipe,
)
from train_kit import (
    BRASS,
    COAL,
    COPPER,
    REST,
    Outline,
    Paint,
    Train,
    around,
    rect,
    rounded,
    spaced,
)
from train_parts import heads, hose, joint, leaf_spring, lined, nut, screw_coupling, side, standpipe

GREEN = Paint((102, 156, 68), "gloss")
BLACK = Paint((40, 40, 44), "gloss")
EDGE = Paint((18, 18, 21), "gloss")
SMOKE = Paint((40, 40, 44), "matte")
FRAME = Paint((44, 42, 44), "iron")
STEEL = Paint((176, 180, 184), "metal")
ROD = Paint((150, 151, 148))
TREAD = Paint((150, 146, 142), "iron")
FORGED = Paint((86, 84, 84), "iron")
FLOOR = Paint((112, 86, 60), "matte")
JET = Paint((26, 26, 30))
NAME = Paint((224, 182, 92))
RED = Paint((188, 38, 30))
LINING = Paint((196, 58, 44))
WHITE = Paint((226, 224, 214))
WOOD = Paint((126, 76, 42))
CREAM = Paint((196, 184, 146))
OLD_GREEN = (120, 188, 76)

R, THROW, ANGLE = 1.016, 0.33, -99.6
AXLES = (-2.695, -0.461, 1.775)
BOGIE = (5.398, 3.478)
Z = 3.02
BARREL = [(-5.37, 1.035), (-3.09, 1.03), (-1.54, 1.0), (0.01, 0.963), (1.56, 0.933), (3.11, 0.93)]
BANDS = (3.025, 1.635, 0.26, -1.36, -2.885)
OVER = ((-4.29, 1.5), (-5.3, 1.36))
"""The bands over her firebox and how low each comes down its sides."""
CAB = (-6.955, -5.37)
SIDE = 1.388


def boiler(t: Train, old: Old) -> None:
    """Her barrel, firebox and smokebox with what stands on them, the lined bands, the plugs, and the rails and pipes along
    both sides."""
    paint = recoloured(OLD_GREEN, GREEN)

    def kept(low: Vector, high: Vector) -> bool:
        size = high - low
        thin = size.x < 0.13 and size.z > 0.75
        spot = size.x < 0.12 and size.z < 0.12 and abs(low.y) > 1.0
        front = low.x > 4.93 and size.x < 0.05
        foot = 3.7 < low.x < 4.3 and high.z < 1.9 and abs(low.y + high.y) > 1.2
        return not (thin or spot or front or foot)

    old.draw(
        t,
        only={"_boiler", "_firebox", "_smokebox", "_mountings"},
        kinds={"flat", "pipe", "heads"},
        where=kept,
        paint=paint,
    )
    r = radius_of(BARREL)
    for x in BANDS:
        lined_band(t, x, r(x), Z, EDGE)
    for x, foot in OVER:
        lined_band(t, x, 1.037, Z, EDGE, foot=foot)
    for s in (1, -1):
        for x, z in ((-3.73, 2.78), (-4.73, 2.43), (-5.06, 2.43), (-4.83, 1.7), (-3.55, 2.3)):
            plug(t, (x, s * 1.039, z), (0, s, 0), 0.042, EDGE)
        rail = [
            (-5.37, s * 1.09, 3.49),
            (-3.0, s * 1.08, 3.49),
            (0.0, s * 1.03, 3.49),
            (2.6, s * 1.0, 3.49),
            (4.86, s * 1.0, 3.49),
            (5.0, s * 0.94, 3.5),
        ]
        rail += [
            (5.02, s * 0.84 * math.cos(a), Z + 0.02 + 0.84 * math.sin(a))
            for a in (0.75, 1.0, 1.25, math.pi / 2)
        ]
        posts = []
        for x in (-5.01, -4.03, -3.09, -2.02, -0.97, 0.07, 1.11, 2.16, 3.34, 4.52):
            out = 1.09 - 0.0118 * (x + 5.37) if x < 2.6 else 1.0
            body = 0.95 if x > 3.1 else r(x)
            foot = math.sqrt(max(0.01, body**2 - (3.49 - Z) ** 2))
            posts.append(((x, s * foot, 3.49), (x, s * out, 3.49)))
        t.handrail(rail, posts, STEEL, 0.019)
    pipe = [
        (-5.37, 1.07, 3.24),
        (-2.9, 1.07, 3.24),
        (0.4, 1.0, 3.24),
        (3.05, 0.965, 3.24),
        (3.3, 0.94, 3.24),
        (3.55, 0.85, 3.24),
    ]
    t.pipe(pipe, 0.042, GREEN.shaded(0.92), 12, 0.1)
    with t.fine():
        for x in (-4.6, -2.2, -0.6, 1.0, 2.5):
            y = r(x) + 0.03
            t.turned(
                (x - 0.02, y + 0.01, 3.24),
                (x + 1, y + 0.01, 3.24),
                [(0.0, 0.052), (0.04, 0.052)],
                GREEN.shaded(0.8),
                12,
            )
        for x in (3.16, 4.86):
            ring_rivets(t, x, Z, 0.952, SMOKE.shaded(1.4), 0.085, 0.012, 2.2)
        for x in (3.62, 4.42):
            t.turned(
                (x, 0, Z), (x + 1, 0, Z), [(-0.02, 0.951), (0.02, 0.951)], SMOKE.shaded(1.18), 56
            )
    smokebox_door(t, 4.932, Z, 0.76, SMOKE, STEEL, straps=(), front=0.93, deep=0.13)
    door_straps(t, 4.932, Z, 0.76, 0.13, (0.33, -0.33), 1, STEEL)
    with t.fine():
        t.tube((4.98, 0.84, Z - 0.48), (4.98, 0.84, Z + 0.48), 0.018, STEEL, 10)
        bow = [
            (5.0, -0.36, Z + 0.52),
            (5.08, -0.36, Z + 0.52),
            (5.1, 0.0, Z + 0.53),
            (5.08, 0.36, Z + 0.52),
            (5.0, 0.36, Z + 0.52),
        ]
        t.pipe(bow, 0.013, STEEL, 8, 0.04)
        t.box((4.98, 5.0), (-0.035, 0.035), (Z + 0.82, Z + 1.0), FORGED, 0.004)
    with t.both_sides():
        steam_pipe(t, (4.0, 0.99, 1.84), (4.14, 0.79, 2.7), 0.15, BLACK)


def cab(t: Train, old: Old) -> None:
    """Her cab: two windows a side in wooden frames, one of them slid open, the spectacles over the firebox, a cream ceiling, and
    what the men work with."""
    old.draw(t, only={"_cab"}, kinds={"flat", "lathe", "text"}, where=lambda low, high: low.z > 3.6)
    a, b = CAB
    wall = [(a, 1.26), (b, 1.26), (b, 3.68), (a, 3.68)]
    panes = [
        rounded([(u, 2.88), (v, 2.88), (v, 3.58), (u, 3.58)], 0.05, 4)
        for u, v in ((-6.74, -6.2), (-6.13, -5.58))
    ]
    for s in (1, -1):
        with side(t, s):
            cab_side(t, wall, SIDE, GREEN, CREAM, panes[1:], WOOD, rim=0.04, open_=panes[:1])
            t.sheet(
                "side",
                panes[0],
                (SIDE - 0.034, SIDE - 0.01),
                WOOD,
                [rounded([(-6.7, 2.92), (-6.24, 2.92), (-6.24, 3.54), (-6.7, 3.54)], 0.03, 3)],
            )
            with t.fine():
                t.box(
                    (-6.76, -5.56),
                    (SIDE - 0.002, SIDE + 0.014),
                    (2.84, 2.862),
                    WOOD.shaded(0.8),
                    0.003,
                )
                t.box((-6.78, -5.54), (SIDE - 0.002, SIDE + 0.03), (3.6, 3.62), BLACK, 0.004)
            t.tube((a - 0.03, SIDE + 0.02, 1.36), (a - 0.03, SIDE + 0.02, 2.78), 0.016, STEEL, 10)
        name = "left" if s > 0 else "right"
        ring = lambda q: rounded(
            [
                (a + 0.075 + q, 1.33 + q),
                (b - 0.05 - q, 1.33 + q),
                (b - 0.05 - q, 2.78 - q),
                (a + 0.075 + q, 2.78 - q),
            ],
            max(0.012, 0.07 - q),
            4,
        )
        lined(
            t,
            name,
            s * SIDE,
            ring,
            ((0.0, 0.01, LINE), (0.01, 0.045, EDGE), (0.045, 0.053, LINE)),
            GREEN,
        )
        middle = (a + b) / 2
        t.lettering(
            "4472",
            name,
            s * SIDE,
            (middle, 2.36),
            0.33,
            NAME,
            "gill",
            1.02,
            Paint((150, 34, 24)),
            bold=0.02,
        )
        with t.fine():
            oval = [
                (
                    middle + 0.115 * math.cos(math.tau * k / 28),
                    1.72 + 0.075 * math.sin(math.tau * k / 28),
                )
                for k in range(28)
            ]
            t.sheet("side", oval, tuple(sorted((s * SIDE, s * (SIDE + 0.007)))), BRASS)
            t.lettering("LNER", name, s * (SIDE + 0.007), (middle, 1.745), 0.024, JET, "gill", 0.09)
            t.lettering(
                "DONCASTER", name, s * (SIDE + 0.007), (middle, 1.71), 0.016, JET, "gill", 0.13
            )
            t.lettering("1564", name, s * (SIDE + 0.007), (middle, 1.682), 0.016, JET, "gill", 0.05)
    front = [
        (-1.36, 1.3),
        (1.36, 1.3),
        (1.36, 3.66),
        *[
            (1.36 * math.cos(math.pi * k / 12), 3.66 + 0.5 * math.sin(math.pi * k / 12))
            for k in range(1, 12)
        ],
        (-1.36, 3.66),
    ]
    eyes = [
        rounded(
            [
                (s * 1.075 - 0.17, 3.12),
                (s * 1.075 + 0.17, 3.12),
                (s * 1.075 + 0.15, 3.68),
                (s * 1.075 - 0.12, 3.72),
            ],
            0.05,
            4,
        )
        for s in (1, -1)
    ]
    t.sheet("front", front, (b - 0.03, b), GREEN, eyes)
    for eye in eyes:
        t.sheet("front", eye, (b - 0.02, b - 0.014), Paint((74, 86, 94), "window"))
        with t.fine():
            t.pipe([(b + 0.004, y, z) for y, z in eye], 0.012, BRASS, 6, 0, True)
    t.sheet(
        "front",
        [(-1.35, 3.64), (1.35, 3.64), (1.3, 3.82), (-1.3, 3.82)],
        (a - 0.01, a + 0.02),
        CREAM.shaded(0.8),
    )
    cab_floor(t, (-6.95, -5.45), 1.28, 1.42, FLOOR)
    backhead(t, -5.5, 2.95, 0.98, 1.42, driver=1)
    for y in (-1.06, 1.06):
        seat(t, -6.35, y, 1.42, 0.55)


def splashers(t: Train, old: Old) -> None:
    """The splashers over her coupled wheels with their lining, her name bent over the middle ones."""
    old.draw(t, only={"_running_plate"}, made={"_arched_plate"}, paint=recoloured(OLD_GREEN, GREEN))
    for name in ("left", "right"):
        arched_name(
            t, "FLYING SCOTSMAN", name, (-0.461, 0.851), 1.615, 1.25, 0.125, 26.0, JET, NAME
        )
    with t.both_sides():
        for x in (-3.5, -1.93, -1.34, 0.42, 0.95, 2.575):
            t.sheet(
                "front",
                [(0.86, 1.9), (1.24, 1.9), (1.24, 2.11), (0.86, 2.15)],
                (x - 0.006, x + 0.006),
                GREEN.shaded(0.8),
            )
    with t.fine():
        for s in (1, -1):
            for x in (3.23, 3.4, 3.58):
                t.turned(
                    (x, s * 1.24, 1.8),
                    (x, s * 1.24, 9),
                    [(0.0, 0.045), (0.09, 0.045), (0.1, 0.03), (0.13, 0.028), (0.135, 0.0)],
                    BRASS,
                    12,
                    caps=False,
                )
        for x in (0.62, 0.98):
            t.box((x - 0.13, x + 0.13), (-1.3, -1.1), (2.0, 2.2), BLACK, 0.012)
            t.box((x - 0.14, x + 0.14), (-1.31, -1.09), (2.2, 2.215), BLACK.shaded(1.5), 0.004)
            t.turned(
                (x + 0.13, -1.2, 2.1),
                (9, -1.2, 2.1),
                [(0.0, 0.05), (0.03, 0.05), (0.03, 0.0)],
                BRASS,
                12,
                caps=False,
            )
            for k in range(4):
                t.tube(
                    (x - 0.09 + 0.06 * k, -1.13, 2.2),
                    (x - 0.09 + 0.06 * k, -1.13, 2.245),
                    0.009,
                    BRASS,
                    6,
                )


def motion(t: Train) -> None:
    """Her wheels, rods and gear, the clad cylinders and the two levers that work the middle cylinder's valve."""
    for x in AXLES:
        driven = x == AXLES[1]
        t.wheels(
            x, R, GREEN, 20, TREAD, TREAD, spoke=(0.06, 0.042), boss=0.17, crank=THROW, angle=ANGLE, left=120.0,
            weight=(70 if driven else 55, 0.18 if driven else 0.13), pin=0.32 if driven else 0.09, sides=64, thick=0.07,
        )  # fmt: skip
        with t.fine(), t.both_sides():
            for near, far, up in ((0.152, 0.16, 0.001), (0.13, 0.152, 0.0012), (0.0, 0.055, 0.02)):
                t.turned(
                    (x, 0.809, R),
                    (x, 9, R),
                    [(-0.01, far), (up, far), (up, near)],
                    LINE if near == 0.152 else EDGE if near else STEEL,
                    28,
                    caps=False,
                )
            t.turned(
                (x, 0.8155, R),
                (x, 9, R),
                [(-0.004, 0.925), (0.0012, 0.925), (0.0012, 0.915), (-0.004, 0.915)],
                LINE,
                64,
                caps=False,
            )
    m = Motion(
        AXLES,
        R,
        THROW,
        ANGLE,
        AXLES[1],
        (3.652, 4.543, 1.08, 1.176, 0.3),
        3.4,
        left=120.0,
        paint=ROD,
        ground=FRAME,
    )
    m.coupling(t, 0.052, 0.12, 0.125)
    m.connecting(t, 1.0, 0.065, (0.15, 0.105), (0.16, 0.1))
    m.crossheads(t, 1.05, (2.42, 3.652), 0.17, 0.11, 0.05, single=True, plate=FRAME, carried=2.38)
    m.walschaerts(t, 1.17, (1.62, 1.5), 1.596, tall=0.5, drop=0.4, shaft=(1.5, 1.86), bracket=FRAME)
    shape: Outline = rounded(
        [
            (0.72, 1.8),
            (1.37, 1.8),
            (1.405, 1.7),
            (1.405, 1.0),
            (1.26, 0.85),
            (0.86, 0.85),
            (0.72, 1.0),
        ],
        [0.01, 0.03, 0.05, 0.14, 0.12, 0.12, 0.05],
        5,
    )
    with t.both_sides():
        clad_cylinder(t, (3.65, 4.54), shape, (1.06, 1.176, 0.262), (1.06, 1.596, 0.125), BLACK)
        t.box((3.7, 4.5), (0.55, 0.75), (0.95, 1.85), FRAME)
        with t.fine():
            for k in range(3):
                y = 1.19 + 0.035 * k
                line = [
                    (3.78 + 0.33 * k, 1.12, 0.87),
                    (3.82 + 0.33 * k, y, 0.74),
                    (4.3 + 0.2 * k, y, 0.62),
                    (6.02, y, 0.56 + 0.03 * k),
                    (6.1, y, 0.5 + 0.03 * k),
                ]
                t.pipe(line, 0.013, COPPER, 8, 0.05)
            for x in (3.78, 4.44):
                t.turned(
                    (x, 1.12, 0.87),
                    (x, 1.12, -9),
                    [(0.0, 0.03), (0.05, 0.03), (0.06, 0.018), (0.09, 0.018), (0.09, 0.0)],
                    BRASS,
                    10,
                    caps=False,
                )
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        ring = lambda q: rounded(
            [
                (3.73 + q, 1.08 + q),
                (4.46 - q, 1.08 + q),
                (4.46 - q, 1.66 - q),
                (3.73 + q, 1.66 - q),
            ],
            0.05,
            4,
        )
        lined(t, name, s * 1.405, ring, ((0.0, 0.009, LINING),), BLACK)
    with t.fine():
        for s in (1, -1):
            t.tube((4.7, s * 1.06, 1.596), (4.86, s * 1.06, 1.596), 0.022, STEEL, 10)
    y = Vector((4.88, 0, 1.6))
    t.bar([(4.9, -1.1, 1.6), (4.95, -0.35, 1.62), (4.9, 0.42, 1.64)], 0.075, 0.07, ROD)
    t.bar([(4.84, 0.02, 1.68), (4.89, 0.56, 1.67), (4.84, 1.1, 1.6)], 0.065, 0.055, ROD)
    with t.fine():
        for p in ((4.95, -0.35, 1.66), (4.89, 0.56, 1.71), (4.9, 0.42, 1.7)):
            nut(t, p, (0, 0, 1), FORGED, 0.04)
        for s in (1, -1):
            joint(
                t,
                (y.x - 0.03, s * 1.08, 1.6),
                (y.x + 0.03, s * 1.08, 1.6),
                0.02,
                STEEL,
                4,
                0.03,
                12,
            )
    brakes(t, AXLES, R, hung=0.5, pull=0.3)
    sand_pipe(t, AXLES[2], 1.7, R)
    sand_pipe(t, AXLES[1], 1.7, R)
    for x in BOGIE:
        t.wheels(
            x, 0.482, GREEN, 10, TREAD, TREAD, spoke=(0.052, 0.038), boss=0.1, sides=44, thick=0.055
        )
        with t.fine(), t.both_sides():
            t.turned(
                (x, 0.81, 0.482),
                (x, 9, 0.482),
                [(-0.01, 0.1), (0.004, 0.1), (0.004, 0.05), (0.016, 0.045), (0.016, 0.0)],
                EDGE,
                20,
                caps=False,
            )
    with t.both_sides():
        shape = [
            (3.16, 0.4),
            (3.34, 0.34),
            (3.62, 0.34),
            (3.86, 0.5),
            (5.02, 0.5),
            (5.26, 0.34),
            (5.54, 0.34),
            (5.72, 0.4),
            (5.72, 0.62),
            (5.0, 0.74),
            (3.9, 0.74),
            (3.16, 0.62),
        ]
        t.sheet("side", shape, (0.585, 0.615), FRAME)
        for x in BOGIE:
            t.box((x - 0.12, x + 0.12), (0.5, 0.66), (0.36, 0.62), FRAME, 0.01)
    t.box((-6.5, 6.44), (-0.56, 0.56), (0.62, 1.32), FRAME, 0.01)
    t.box((-4.2, 3.6), (-0.56, 0.56), (1.32, 2.0), FRAME, 0.01)
    for s in (-1, 1):
        with side(t, s):
            rod(
                t,
                (-6.3, 0.62),
                (-5.0, 0.62),
                0.9,
                0.05,
                (0.07, 0.07),
                (0.05, 0.05),
                FORGED,
                fluted=False,
            )


def front(t: Train, old: Old) -> None:
    """Her buffer beam with its number, the buffers, coupling and hoses, the raised frames before her smokebox and the two lamps."""
    old.draw(
        t,
        only={"_front"},
        kinds={"pipe", "lathe", "text"},
        where=lambda low, high: high.z > 1.95 and low.x > 5.0 and abs(low.y) > 0.6,
    )
    t.box((4.6, 4.93), (-0.72, 0.72), (1.75, 2.24), SMOKE, 0.02)
    with t.fine():
        slope = lambda u: 1.99 - 0.36 * max(0.0, (u - 5.1) / 1.4) ** 1.15
        for y in (-0.6, 0.6):
            heads(
                t,
                [(5.15 + 0.13 * k, y, slope(5.15 + 0.13 * k)) for k in range(10)],
                (0, 0, 1),
                BLACK.shaded(1.5),
                0.013,
            )
        for u in (5.35, 5.85):
            at = [
                (u, slope(u) + 0.004),
                (u + 0.36, slope(u + 0.36) + 0.004),
                (u + 0.36, slope(u + 0.36) + 0.02),
                (u, slope(u) + 0.02),
            ]
            t.sheet("side", at, (-0.36, 0.36), BLACK.shaded(1.15))
            heads(
                t,
                [
                    (u + v, y, slope(u + v) + 0.02)
                    for v in (0.04, 0.32)
                    for y in (-0.31, -0.1, 0.1, 0.31)
                ],
                (0.2, 0, 1),
                BLACK.shaded(1.6),
                0.013,
            )
    x = 6.59
    t.box((x - 0.06, x), (-1.34, 1.34), (0.885, 1.4), RED, 0.004)
    t.lettering("No", "front", x, (-0.5, 1.16), 0.15, NAME, "gill", 0.26, Paint((40, 20, 18)))
    t.lettering("4472", "front", x, (0.42, 1.16), 0.17, NAME, "gill", 0.5, Paint((40, 20, 18)))
    for s in (1, -1):
        buffer(t, x, s * 0.875, 1.12, 1, BLACK, STEEL, 0.66, 0.225, 0.2)
        head_lamp(t, 6.4, s * 1.12, 1.52, 1, WHITE)
    ring = lambda q: [
        (-1.32 + q, 0.905 + q),
        (1.32 - q, 0.905 + q),
        (1.32 - q, 1.38 - q),
        (-1.32 + q, 1.38 - q),
    ]
    lined(t, "front", x, ring, ((0.0, 0.012, EDGE), (0.012, 0.02, LINE)), RED)
    screw_coupling(t, x + 0.005, 1.1, 1, FORGED, STEEL)
    with t.fine():
        heads(
            t,
            [
                (x + 0.002, y, z)
                for y in (-1.26, -0.62, -0.25, 0.25, 0.62, 1.26)
                for z in (0.96, 1.33)
            ],
            (1, 0, 0),
            RED,
            0.016,
        )
        t.sheet("front", rect(-0.12, 0.12, 0.98, 1.24), (x, x + 0.012), RED.shaded(0.85))
    start = standpipe(
        t, (x + 0.09, -0.24, 0.9), 1.74, (x + 0.3, -0.24, 1.7), 0.042, BLACK, (0, 0, -1)
    )
    hose(
        t,
        [
            start,
            start + Vector((0.03, 0.0, -0.3)),
            start + Vector((0.02, 0.05, -0.62)),
            start + Vector((-0.08, 0.12, -0.78)),
        ],
        0.036,
        Paint((60, 54, 50), "matte"),
    )
    with t.fine():
        t.pipe(
            [(x, 0.3, 0.95), (x + 0.1, 0.3, 0.92), (x + 0.16, 0.32, 0.68), (x + 0.08, 0.36, 0.5)],
            0.026,
            FORGED,
            10,
            0.06,
        )


def engine() -> Train:
    """No. 4472 without her tender."""
    t, old = Train(), Old("eng_flying_scotsman")
    boiler(t, old)
    splashers(t, old)
    cab(t, old)
    motion(t)
    front(t, old)
    old.draw(t, only={"_chassis"}, made={"_girder", "_dark_fill"})
    t.wheels(-5.618, 0.557, GREEN, 10, TREAD, TREAD, spoke=(0.055, 0.04), boss=0.12, sides=48)
    steps(t, -6.75, 1.24, (0.48, 0.87), 1.28, FRAME)
    t.grime(0.22, 1.0, soot=0.12, chimney=4.216)
    t.drop_hidden(20.0)
    return t


WHEELS = (2.669, 1.05, -0.639, -2.268)


def _tender_frame(t: Train) -> None:
    """The deep plates outside her tender's wheels, cut out between the axles, with their boxes, springs and brake rods."""
    holes = [
        rounded([(x - 0.42, 0.84), (x + 0.42, 0.84), (x + 0.36, 1.12), (x - 0.36, 1.12)], 0.09, 4)
        for x in (1.86, 0.205, -1.4535)
    ]
    foot = [(-2.98, 0.98), (-2.7, 0.78)]
    for x in reversed(WHEELS):
        foot += [
            (x - 0.36, 0.76),
            (x - 0.24, 0.42),
            (x - 0.2, 0.42),
            (x - 0.2, 0.9),
            (x + 0.2, 0.9),
            (x + 0.2, 0.42),
            (x + 0.24, 0.42),
            (x + 0.36, 0.76),
        ]
    foot += [(3.1, 0.78), (3.45, 0.98), (3.45, 1.22), (-2.98, 1.22)]
    with t.both_sides():
        t.sheet("side", foot, (1.2, 1.232), FRAME, holes, bevel=0.004)
        with t.fine():
            heads(
                t,
                spaced((-2.9, 1.232, 1.18), (3.38, 1.232, 1.18), 0.16),
                (0, 1, 0),
                FRAME.shaded(1.4),
                0.012,
            )
        for x in WHEELS:
            axlebox(t, x, 0.61, (1.19, 1.39), 0.34, 0.36, FRAME)
            leaf_spring(t, x, (1.26, 1.345), 1.02, 0.5, (0.76, 0.99), FRAME, leaves=9)
            for u in (-0.5, 0.5):
                t.box((x + u - 0.02, x + u + 0.02), (1.23, 1.36), (0.98, 1.1), FRAME, 0.005)
        t.tube((-2.8, 1.12, 0.3), (2.9, 1.12, 0.3), 0.02, FORGED, 8)


def tender() -> Train:
    """Her eight-wheeled tender with the corridor through it."""
    t, old = Train(), Old("tnd_flying_scotsman")
    paint = recoloured(OLD_GREEN, GREEN)
    old.draw(t, only={"_body"}, made={"_lined_wall"}, kinds={"text"}, paint=paint)
    old.draw(t, only={"_top", "_gangway"}, made={"_heap"}, paint=paint)
    old.draw(t, only={"_fine"}, kinds={"box", "lathe"}, paint=paint)
    old.draw(
        t,
        only={"_chassis"},
        where=lambda low, high: high.x - low.x > 5.0 and abs(low.y) < 0.7,
    )
    steps(t, 3.22, 1.24, (0.44, 0.83), 1.0, FRAME)
    a, b, y = -3.03, 3.42, 1.374
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        with side(t, s):
            t.sheet("side", rect(a, b, 1.22, 3.69), (y - 0.02, y), GREEN)
        ring = lambda q: rounded(
            [
                (a + 0.1 + q, 1.36 + q),
                (b - 0.1 - q, 1.36 + q),
                (b - 0.1 - q, 3.56 - q),
                (a + 0.1 + q, 3.56 - q),
            ],
            max(0.02, 0.13 - q),
            6,
        )
        lined(
            t,
            name,
            s * y,
            ring,
            ((0.0, 0.01, LINE), (0.01, 0.05, EDGE), (0.05, 0.059, LINE)),
            GREEN,
        )
        for letter, x in zip("LNER", (-2.05, -0.55, 0.95, 2.45), strict=True):
            t.lettering(
                letter,
                name,
                s * y,
                (0.2 - s * (x - 0.2) if s > 0 else x, 2.46),
                0.42,
                NAME,
                "gill",
                shade=Paint((150, 34, 24)),
                bold=0.02,
            )
        with t.fine():
            t.box(
                (a, b), tuple(sorted((s * (y - 0.002), s * (y + 0.012)))), (1.2, 1.232), EDGE, 0.003
            )
            for x in (b + 0.03,):
                t.tube((x, s * 1.33, 1.31), (x, s * 1.33, 3.5), 0.017, STEEL, 10)
    _tender_frame(t)
    for x in WHEELS:
        t.wheels(x, 0.61, GREEN, 10, TREAD, TREAD, spoke=(0.055, 0.04), boss=0.12, sides=44)

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 1.3) / 2.4) ** 2)
        return 3.62 + 0.6 * along**0.6 * max(0.0, 1 - (y / 1.15) ** 2) ** 0.7

    t.coal((-1.16, 3.14), (-1.0, 1.0), heap, 44, (0.07, 0.16), COAL)
    brakes(t, WHEELS, 0.61, hung=0.4, pull=0.28)
    t.box((-3.0, 3.3), (-0.56, 0.56), (0.7, 1.2), FRAME, 0.01)
    back = -3.12
    t.box((back, back + 0.05), (-1.34, 1.34), (0.86, 1.36), RED, 0.004)
    for s in (1, -1):
        buffer(t, back, s * 0.875, 1.12, -1, BLACK, STEEL, 0.64, 0.225, 0.2)
    screw_coupling(t, back - 0.01, 1.1, -1, FORGED, STEEL)
    head_lamp(t, back + 0.0, -1.03, 1.72, -1, WHITE, Paint((206, 40, 30), "glass"))
    with t.fine():
        heads(
            t,
            [(back - 0.002, u, z) for u in (-1.26, -0.62, 0.62, 1.26) for z in (0.93, 1.29)],
            (-1, 0, 0),
            RED,
            0.016,
        )
        for u in (0.89, 1.15):
            t.tube((-3.07, u, 1.44), (-3.07, u, 3.66), 0.016, STEEL, 8)
        for k in range(7):
            t.tube((-3.07, 0.89, 1.56 + 0.3 * k), (-3.07, 1.15, 1.56 + 0.3 * k), 0.012, STEEL, 8)
        for u in (-0.7, 0.7):
            t.pipe(
                [(-3.035, u, 1.6), (-3.09, u, 1.62), (-3.09, u, 3.2), (-3.035, u, 3.22)],
                0.014,
                STEEL,
                8,
                0.03,
            )
        for p in around((-2.39, 0, 4.15), (0, 0, 1), 0.27, 8):
            nut(t, p, (0, 0, 1), BLACK, 0.018)
        t.handwheel((-2.9, 0.4, 4.12), (0, 0, 1), 0.12, FORGED, 4)
        t.tube((-2.9, 0.4, 3.96), (-2.9, 0.4, 4.12), 0.02, FORGED, 8)
        for k in range(5):
            u = -2.95 + 0.4 * k
            heads(
                t,
                spaced((u, -0.95, 3.985), (u, 0.95, 3.985), 0.13),
                (0, 0, 1),
                BLACK.shaded(1.3),
                0.011,
            )
    t.grime(0.22, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_flying_scotsman", engine), ("tnd_flying_scotsman", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
