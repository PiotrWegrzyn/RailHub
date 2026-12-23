"""The French National Railways' 141 R of 1945, one of the Mikados America built to set France's railways going again: No. 1187
in green lined in red as she gleams in the museum at Mulhouse, with her tender.

Shape and sizes are the old game's drawing's (`LiberationMikado` in `trains.py`), as solid parts. After photographs of her and
of her sisters 420 and 1244 the plates that curl over her smokebox, the lined green cylinders with the valves on them, the Boxpok
wheels, the rods fluted in red, the front with its air pumps and tanks, the pipes, drums and stayed sheets along her sides, the
cab with its windows cut through, the red number plates, and her tender's bunker and cast trucks are drawn anew. x is forward, y
to her left and z up from the rails.
"""

import math
import sys
from itertools import pairwise
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    RUBBER,
    Motion,
    backhead,
    brakes,
    cab_floor,
    cab_side,
    pin_of,
    sand_pipe,
    seat,
    steps,
)
from steam_parts import boxpok, clad_cylinder, flute, jacket
from train_kit import (
    BRASS,
    COAL,
    COPPER,
    REST,
    Paint,
    Train,
    around,
    rect,
    rounded,
    spaced,
)
from train_parts import heads, nut, screw_coupling, side

GREEN = Paint((50, 80, 50), "gloss")
DEEP = Paint((40, 64, 41), "gloss")
BLACK = Paint((32, 33, 35), "gloss")
DULL = Paint((44, 45, 47), "matte")
FRAME = Paint((36, 36, 39), "iron")
RIVET = Paint((66, 98, 66))
LINE = Paint((206, 58, 40))
RED = Paint((190, 38, 32), "gloss")
CREAM = Paint((234, 228, 208))
TYRE = Paint((122, 122, 120))
TREAD = Paint((132, 130, 128), "iron")
ROD = Paint((162, 164, 166))
STEEL = Paint((178, 180, 182), "metal")
CHROME = Paint((206, 210, 214), "metal")
FORGED = Paint((86, 84, 84), "iron")
FLOOR = Paint((112, 86, 60), "matte")
ROOM = Paint((92, 104, 92), "matte")
CLEAR = Paint((70, 82, 90), "window")
LAMP = Paint((248, 242, 220), "glass")

R, THROW, ANGLE = 0.825, 0.355, 60.0
AXLES = (-2.031, -0.271, 1.489, 3.249)
CYLINDER = (4.24, 5.45)
BOARD, WIDE = 2.588, 1.51
CAB, SIDE = (-6.78, -4.8), 1.468
SMOKE = (3.65, 5.82)
AXIS = 2.957


def girth(x: float) -> tuple[float, float]:
    """The boiler's radius and how high its middle is at a place along it: its foot is level."""
    share = min(1.0, max(0.0, (x + 0.417) / 2.087))
    r = 1.224 - 0.055 * share
    return r, 1.76 + r + 0.028 * share


def on(x: float, a: float, s: int = 1, lift: float = 0.0) -> tuple[Vector, Vector]:
    """A spot on the boiler `a` degrees up from its middle on side s, and the way it faces there."""
    r, z = girth(x)
    c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
    return Vector((x, s * (r + lift) * c, z + (r + lift) * n)), Vector((0, s * c, n))


def strip(t: Train, a: float, b: float, paint: Paint, lift: float, n: int = 44) -> None:
    """The boiler's skin from one place to another, or a band over it, down to where the running boards hide it."""
    for k in range(n):
        u, v = -36 + 252 * k / n, -36 + 252 * (k + 1) / n
        four = [on(x, h, 1, lift)[0] for x, h in ((a, u), (b, u), (b, v), (a, v))]
        t.face(four, paint, on(a, (u + v) / 2)[1])


def boiler(t: Train) -> None:
    """The boiler in its green jacket with its bands and plugs, the black smokebox and its door, and what stands on them."""
    for a, b in ((-4.85, -0.417), (-0.417, 1.67), (1.67, SMOKE[0])):
        strip(t, a, b, GREEN, 0.0)
    shell = [
        (0.0, 1.17),
        (0.0, 1.195),
        (0.05, 1.195),
        (0.055, 1.18),
        (2.1, 1.18),
        (2.105, 1.2),
        (2.17, 1.2),
        (2.175, 1.16),
    ]
    t.turned((SMOKE[0], 0, AXIS), (99, 0, AXIS), shell, BLACK, 60, caps=False)
    with t.fine():
        for x in (-4.5, -3.55, -2.55, -1.5, -0.417, 0.62, 1.67, 2.7, 3.45):
            strip(t, x - 0.026, x + 0.026, GREEN.shaded(0.72), 0.006, 40)
            strip(t, x - 0.032, x - 0.026, GREEN.shaded(1.4), 0.006, 40)
        for s in (1, -1):
            for x, a in (
                (-4.05, 38),
                (-3.1, 38),
                (-2.1, 38),
                (-4.05, 8),
                (-3.1, 8),
                (-1.0, 20),
                (2.2, 12),
            ):
                p, n = on(x, a, s)
                t.turned(
                    p,
                    p + n,
                    [(0.0, 0.07), (0.014, 0.066), (0.014, 0.044), (0.002, 0.044)],
                    DEEP,
                    18,
                    caps=False,
                )
                t.turned(
                    p,
                    p + n,
                    [(0.003, 0.044), (0.003, 0.024), (0.026, 0.022), (0.026, 0.0)],
                    BLACK,
                    10,
                    caps=False,
                )
        for p in around((3.68, 0, AXIS), (1, 0, 0), 1.196, 56):
            if p.z > 2.55:
                heads(t, [p], (0, p.y, p.z - AXIS), BLACK.shaded(1.9), 0.0135)
    _domes(t)
    _door(t)


def _domes(t: Train) -> None:
    for x, r, high, foot in ((1.78, 0.546, 4.56, 0.09), (-0.29, 0.475, 4.63, 0.07)):
        g, z = girth(x)
        rise = high - g - z
        shape = [
            (-0.06, r + 0.07),
            (0.0, r + foot * 0.5),
            (0.03, r + 0.012),
            (0.06, r),
            (rise - 0.13, r),
            (rise - 0.05, r * 0.95),
            (rise - 0.012, r * 0.8),
            (rise, r * 0.5),
            (rise + 0.006, 0.0),
        ]
        t.seated(x, (z, g), shape, GREEN, 0.1, 44)
    with t.fine():
        x, top = 1.78, 4.566
        t.turned(
            (x, 0, top - 0.01),
            (x, 0, 9),
            [(0.0, 0.2), (0.03, 0.2), (0.04, 0.17), (0.05, 0.0)],
            DEEP,
            28,
            caps=False,
        )
        t.tube((x - 0.13, 0, top + 0.05), (x + 0.13, 0, top + 0.05), 0.014, BLACK, 7)
    r, z = 1.18, AXIS
    chimney = [
        (-0.05, 0.47),
        (0.0, 0.43),
        (0.06, 0.35),
        (0.1, 0.34),
        (0.43, 0.345),
        (0.45, 0.383),
        (0.55, 0.386),
        (0.56, 0.36),
        (0.56, 0.31),
        (0.3, 0.3),
    ]
    t.seated(5.18, (z, r), chimney, BLACK, 0.14, 44, caps=False)
    t.turned(
        (5.18, 0, 4.4),
        (5.18, 0, 9),
        [(0.0, 0.305), (0.0, 0.0)],
        Paint((14, 14, 15), "matte"),
        30,
        caps=False,
    )
    for x, y, high in ((-3.38, -0.24, 0.3), (-3.38, 0.24, 0.3), (-3.08, 0.0, 0.32)):
        g, z = girth(x)
        foot = z + math.sqrt(g * g - y * y)
        line = [
            (-0.03, 0.07),
            (0.05, 0.07),
            (0.06, 0.1),
            (0.1, 0.1),
            (0.11, 0.075),
            (high - 0.06, 0.075),
            (high - 0.05, 0.09),
            (high - 0.015, 0.085),
            (high, 0.0),
        ]
        t.turned((x, y, foot), (x, y, 9), line, BRASS.shaded(0.85), 18, caps=False)
    g, z = girth(-2.3)
    foot = z + math.sqrt(g * g - 0.09)
    t.turned(
        (-2.3, -0.3, foot),
        (-2.3, -0.3, 9),
        [
            (-0.03, 0.03),
            (0.12, 0.03),
            (0.13, 0.05),
            (0.16, 0.05),
            (0.17, 0.065),
            (0.34, 0.065),
            (0.36, 0.05),
            (0.37, 0.015),
            (0.4, 0.0),
        ],
        BRASS,
        16,
        caps=False,
    )
    t.box((-4.3, -3.85), (-0.42, 0.42), (4.05, 4.36), BLACK, 0.03)
    for y in (-0.32, -0.11, 0.11, 0.32):
        t.pipe([(-3.85, y, 4.27), (-3.7, y, 4.26), (-3.6, y * 1.4, 4.17)], 0.03, BLACK, 8, 0.05)
    with t.fine():
        for y in (-0.3, 0.0, 0.3):
            t.handwheel((-4.08, y, 4.44), (0, 0, 1), 0.07, RED, 5)
            t.tube((-4.08, y, 4.36), (-4.08, y, 4.44), 0.014, STEEL, 7)


def _door(t: Train) -> None:
    """The smokebox's front in its ring of bolts, the dished door with its hinges and brass ring, the lamp on top and SNCF's disc."""
    x = SMOKE[1]
    t.turned(
        (x, 0, AXIS),
        (99, 0, AXIS),
        [
            (0.0, 1.165),
            (0.02, 1.15),
            (0.022, 0.9),
            (0.03, 0.88),
            (0.06, 0.87),
            (0.09, 0.8),
            (0.135, 0.55),
            (0.16, 0.25),
            (0.165, 0.0),
        ],
        BLACK,
        60,
        caps=False,
    )
    for k in range(22):
        a = math.tau * (k + 0.5) / 22
        y, z = 1.02 * math.cos(a), AXIS + 1.02 * math.sin(a)
        with t.leaning((x + 0.02, y, z), (0, math.cos(a), math.sin(a))):
            t.box((0.0, 0.05), (-0.03, 0.03), (-0.1, 0.05), BLACK.shaded(1.3), 0.008)
        with t.fine():
            nut(t, (x + 0.07, y, z), (1, 0, 0), STEEL.shaded(0.5), 0.022)
    for z in (0.3, -0.3):
        t.bar(
            [(x + 0.06, 0.98, AXIS + z), (x + 0.14, 0.6, AXIS + z), (x + 0.17, 0.2, AXIS + z)],
            0.02,
            0.08,
            BLACK.shaded(1.25),
        )
    t.tube(
        (x + 0.06, 0.99, AXIS - 0.42), (x + 0.06, 0.99, AXIS + 0.42), 0.035, BLACK.shaded(1.25), 12
    )
    t.pipe(
        [(x + 0.08, -0.86, AXIS + 0.06), (x + 0.22, -0.8, AXIS + 0.06), (x + 0.22, 0.0, AXIS)],
        0.02,
        STEEL.shaded(0.7),
        8,
        0.04,
    )
    with t.leaning((x + 0.2, -0.62, AXIS + 0.12), (1, 0, 0)):
        t.turned(
            (0, 0, 0),
            (0, 0, 1),
            [(0.0, 0.095), (0.03, 0.095), (0.03, 0.068), (0.0, 0.068)],
            BRASS,
            24,
            closed=True,
        )
    d = x + 0.24
    t.turned(
        (x + 0.15, 0, AXIS),
        (99, 0, AXIS),
        [(0.0, 0.05), (0.09, 0.05), (0.09, 0.215), (0.112, 0.215), (0.114, 0.19)],
        CREAM,
        40,
        caps=False,
    )
    t.turned(
        (d, 0, AXIS),
        (99, 0, AXIS),
        [(0.02, 0.192), (0.026, 0.19), (0.026, 0.0)],
        RED,
        40,
        caps=False,
    )
    t.lettering(
        "SNCF",
        "front",
        d + 0.026,
        (0.0, AXIS),
        0.135,
        CREAM,
        "gill",
        length=0.31,
        bold=0.04,
        depth=0.006,
    )
    z = 3.72
    t.turned(
        (x - 0.02, 0, z),
        (99, 0, z),
        [(0.0, 0.1), (0.05, 0.13), (0.2, 0.135), (0.21, 0.15), (0.25, 0.15), (0.255, 0.125)],
        BLACK,
        28,
        caps=False,
    )
    t.turned(
        (x + 0.18, 0, z),
        (99, 0, z),
        [(0.0, 0.126), (0.04, 0.08), (0.05, 0.0)],
        LAMP,
        26,
        caps=False,
    )
    t.sheet(
        "front",
        [(-0.16, 4.02), (0.16, 4.02), (0.05, 4.32), (0.0, 4.35), (-0.05, 4.32)],
        (x - 0.02, x + 0.02),
        BLACK,
        [
            [
                (0.03 * math.cos(a), 4.25 + 0.03 * math.sin(a))
                for a in [math.tau * k / 10 for k in range(10)]
            ]
        ],
    )


def wings(t: Train) -> None:
    """The two great plates that curl over the smokebox to lift the smoke, with their legs down to the beam, slotted along their
    front edges and lined in red, the maker's plate on each."""
    line = [
        (1.51, 2.6),
        (1.51, 3.0),
        (1.51, 3.53),
        (1.497, 3.67),
        (1.46, 3.81),
        (1.4, 3.95),
        (1.33, 4.07),
        (1.23, 4.19),
        (1.12, 4.29),
        (1.0, 4.375),
        (0.88, 4.44),
        (0.74, 4.495),
    ]
    back = lambda z: 3.72 if z < 3.62 else 3.72 + 0.95 * ((z - 3.62) / 0.88) ** 1.25
    nose = lambda z: 6.32 - 0.07 * (z - 2.6) if z < 4.1 else 6.215 - 0.3 * ((z - 4.1) / 0.4) ** 2
    skin = [Vector((y - 0.016, z - 0.005)) for y, z in line]
    with t.both_sides():
        rows = []
        for k in range(9):
            u = k / 8
            out = [(back(z) + (nose(z) - back(z)) * u, y, z) for y, z in line]
            rows.append(
                [
                    *out,
                    *[(back(q.y) + (nose(q.y) - back(q.y)) * u, q.x, q.y) for q in reversed(skin)],
                ]
            )
        t.loft(rows, GREEN)
        slot = lambda x, z0, z1, k: rounded(
            [(x - 0.045 + k, z0), (x + 0.045 + k, z0), (x + 0.045, z1), (x - 0.045, z1)], 0.042, 4
        )
        leg = [(5.5, 2.6), (6.32, 2.6), (6.62, 1.46), (6.4, 1.46)]
        t.sheet("side", leg, (1.494, 1.51), GREEN, [slot(6.36, 1.86, 2.44, 0.13)])
        t.box((6.2, 6.255), (1.505, 1.513), (2.75, 3.5), Paint((12, 12, 13), "matte"), 0.0)
        t.sheet("side", [(5.42, 2.6), (5.5, 2.6), (6.4, 1.46), (6.3, 1.46)], (1.47, 1.5), BLACK)
        with t.fine():
            off = 0.0015
            low = [(3.8, 3.62), (3.8, 2.69), (5.55, 2.69), (6.36, 1.62), (6.44, 1.62)]
            flat = [(x, 1.51 + off, z) for x, z in low]
            flat += [(nose(2.7) - 0.17, 1.51 + off, 2.7), (nose(3.53) - 0.17, 1.51 + off, 3.53)]
            up = [
                (nose(z) - 0.17 - 0.1 * max(0.0, (z - 4.2) / 0.25), y + off, z + off)
                for y, z in line[3:-1]
            ]
            over = [(back(z) + 0.13, y + off, z + off) for y, z in reversed(line[3:-1])]
            t.pipe([*flat, *up, *over, flat[0]], 0.0095, LINE, 5, 0)
            edge = [(5.42, 1.512, 2.61), (6.32, 1.512, 1.47)]
            t.pipe(edge, 0.0095, LINE, 5, 0)
            heads(t, spaced((3.78, 1.51, 2.63), (5.4, 1.51, 2.63), 0.18), (0, 1, 0), RIVET, 0.0125)
            heads(
                t,
                [
                    (x, 1.51, z)
                    for x, z in ((5.75, 2.35), (5.95, 2.1), (6.15, 1.85), (6.52, 1.7), (6.46, 1.95))
                ],
                (0, 1, 0),
                RIVET,
                0.0135,
            )
        plate = [(4.72, 3.0), (5.1, 3.0), (5.1, 3.2), (5.0, 3.29), (4.82, 3.29), (4.72, 3.2)]
        t.sheet("side", plate, (1.5, 1.522), CHROME.shaded(0.72), bevel=0.004)
        for x in (4.2, 5.4):
            t.tube((x, 1.0, 3.5), (x, 1.5, 3.5), 0.022, BLACK, 8)
        for x in (4.75, 5.6):
            t.tube((x, 0.7, 4.02), (x, 1.05, 4.32), 0.022, BLACK, 8)
    for s in (1, -1):
        for k, words in enumerate(("THE BALDWIN", "LOCOMOTIVE WORKS", "1947")):
            with t.fine():
                t.lettering(
                    words,
                    "left" if s > 0 else "right",
                    s * 1.522,
                    (4.91, 3.19 - 0.065 * k),
                    0.032,
                    BLACK,
                    "gill",
                    depth=0.002,
                )


def sides(t: Train) -> None:
    """The running boards, the green drums and the stayed sheets under them, the pipes, pumps and lubricators along her sides."""
    with t.both_sides():
        t.box((-4.78, 3.9), (1.02, WIDE), (BOARD - 0.03, BOARD), DULL, 0.006)
        t.box((3.9, 5.5), (0.9, 1.48), (BOARD - 0.03, BOARD), DULL, 0.006)
        t.box((-4.78, 5.5), (WIDE - 0.02, WIDE), (BOARD - 0.12, BOARD + 0.004), GREEN, 0.005)
        t.box((-4.78, 5.45), (WIDE, WIDE + 0.003), (BOARD - 0.114, BOARD - 0.092), LINE)
        t.pipe(
            [
                (-4.7, 1.49, 2.38),
                (5.35, 1.49, 2.38),
                (5.72, 1.49, 2.2),
                (5.86, 1.47, 1.7),
                (5.9, 1.42, 0.75),
            ],
            0.036,
            BLACK,
            10,
            0.2,
        )
        t.pipe(
            [
                (-4.4, 1.27, 2.68),
                (-4.35, 1.3, 2.86),
                (2.35, 1.24, 2.86),
                (2.55, 1.18, 3.05),
                (2.56, 1.17, 3.5),
                (2.3, 0.95, 3.75),
            ],
            0.036,
            DEEP,
            10,
            0.14,
        )
        for x in (-4.2, -2.6, -1.0, 0.6, 2.2, 3.8):
            t.box((x - 0.02, x + 0.02), (1.44, 1.53), (2.34, 2.48), BLACK, 0.006)
        drum = [
            (0.0, 0.0),
            (0.006, 0.09),
            (0.03, 0.17),
            (0.07, 0.21),
            (0.13, 0.228),
            (2.62, 0.228),
            (2.68, 0.21),
            (2.72, 0.17),
            (2.744, 0.09),
            (2.75, 0.0),
        ]
        t.turned((-2.2, 1.24, 2.16), (99, 1.24, 2.16), drum, GREEN, 34, caps=False)
        for x in (-1.6, 0.0):
            t.turned(
                (x, 1.24, 2.16),
                (99, 1.24, 2.16),
                [(0, 0.23), (0, 0.24), (0.05, 0.24), (0.05, 0.23)],
                BLACK,
                30,
                caps=False,
            )
            t.box((x, x + 0.05), (1.2, 1.28), (2.38, 2.57), BLACK)
        sheet = [(-4.76, 1.5), (-3.5, 1.62), (-2.6, 2.3), (-2.6, 2.56), (-4.76, 2.56)]
        t.sheet("side", sheet, (1.14, 1.17), DULL)
        with t.fine():
            for k in range(20):
                x = -4.68 + 0.105 * k
                low = 1.56 + (
                    0.12 * max(0.0, x + 4.76) / 1.26 if x < -3.5 else 0.12 + 0.68 * (x + 3.5) / 0.9
                )
                heads(
                    t,
                    spaced((x, 1.17, low), (x, 1.17, 2.5), 0.11),
                    (0, 1, 0),
                    DULL.shaded(1.45),
                    0.014,
                )
        t.pipe(
            [
                (-4.58, 1.05, 3.65),
                (-4.62, 1.3, 3.3),
                (-4.62, 1.4, 2.5),
                (-4.62, 1.4, 1.95),
                (-4.95, 1.38, 1.72),
                (-6.3, 1.32, 1.66),
            ],
            0.052,
            BLACK,
            11,
            0.16,
        )
        t.pipe(
            [
                (-3.2, 1.3, 2.4),
                (-3.25, 1.34, 1.95),
                (-3.7, 1.34, 1.78),
                (-3.8, 1.34, 1.5),
                (-6.4, 1.3, 1.42),
            ],
            0.04,
            BLACK,
            10,
            0.12,
        )
        for x, w in ((0.95, 0.17), (2.75, 0.24)):
            t.box((x - w, x + w), (1.02, 1.36), (1.92, 2.2), BLACK, 0.02)
            t.box((x - w - 0.02, x + w + 0.02), (1.0, 1.38), (2.2, 2.225), BLACK, 0.008)
            t.box((x - 0.05, x + 0.05), (1.1, 1.3), (2.22, 2.44), FRAME, 0.01)
            with t.fine():
                for k in range(5):
                    u = x - w + 0.05 + (2 * w - 0.1) * k / 4
                    t.pipe(
                        [(u, 1.36, 1.98), (u, 1.4, 1.97), (u, 1.4, 1.88), (u, 1.2, 1.82)],
                        0.0085,
                        COPPER,
                        6,
                        0.02,
                    )
                    t.turned(
                        (u, 1.36, 2.1),
                        (u, 9, 2.1),
                        [(0, 0.02), (0.03, 0.018), (0.035, 0.0)],
                        BRASS,
                        8,
                    )
        t.turned(
            (2.05, 1.3, 2.12),
            (0, 1.3, 2.12),
            [(0.0, 0.0), (0.0, 0.13), (0.03, 0.15), (0.42, 0.15), (0.45, 0.13), (0.45, 0.0)],
            BLACK,
            22,
            caps=False,
        )
        rail = [(x, *on(x, 50, 1, 0.1)[0][1:]) for x in (-4.75, -2.5, -0.4, 1.7, 3.6)]
        posts = [
            (on(x, 50)[0], on(x, 50, 1, 0.1)[0]) for x in (-4.3, -3.0, -1.55, -0.1, 1.3, 2.7, 3.5)
        ]
        t.handrail(rail, posts, STEEL, 0.02)
        for foot, a in ((-0.35, 1.45), (0.75, 1.62), (1.0, 1.9), (2.45, 2.1)):
            path = [on(a + (foot - a) * k / 7, 70 - 11 * k, 1, 0.03)[0] for k in range(8)]
            t.pipe(path, 0.026, DEEP, 8, 0.1)


def cylinders(t: Train) -> None:
    """The green cylinders lined in red, their plain covers, the two valves joined by a pipe on top, and the steam pipes."""
    back, front = CYLINDER
    bore, chest = (1.21, 0.87, 0.47), (1.17, 1.58, 0.285)
    shape = jacket(bore, chest, 0.02)
    with t.both_sides():
        clad_cylinder(
            t, (back, front), shape, (1.21, 0.87, 0.4), (1.17, 1.58, 0.225), GREEN, GREEN, 16
        )
        cap = [(0.03, 0.43), (0.1, 0.42), (0.13, 0.38), (0.15, 0.25), (0.156, 0.0)]
        t.turned((front, 1.21, 0.87), (99, 1.21, 0.87), cap, GREEN, 40, caps=False)
        cap = [(0.03, 0.255), (0.12, 0.25), (0.15, 0.22), (0.165, 0.13), (0.17, 0.0)]
        t.turned((front, 1.17, 1.58), (99, 1.17, 1.58), cap, GREEN, 32, caps=False)
        t.turned(
            (front + 0.15, 1.21, 0.87),
            (99, 1.21, 0.87),
            [(0.0, 0.05), (0.015, 0.045), (0.018, 0.0)],
            DEEP,
            16,
        )
        t.turned(
            (front + 0.12, 1.21, 0.52),
            (99, 1.21, 0.52),
            [
                (0.0, 0.05),
                (0.04, 0.05),
                (0.05, 0.035),
                (0.16, 0.035),
                (0.17, 0.05),
                (0.2, 0.04),
                (0.22, 0.0),
            ],
            BRASS,
            14,
            caps=False,
        )
        t.box((back + 0.03, front - 0.03), (0.5, 1.05), (0.6, 1.5), FRAME, 0.02)
        with t.fine():
            for x in (back + 0.09, front - 0.09):
                run = jacket(bore, chest, 0.0215)
                t.pipe([(x, y, z) for y, z in run], 0.0095, LINE, 5, 0, True)
            t.lining("left", 1.70, rect(4.72, 4.92, 0.98, 1.36), 0.008, DEEP.shaded(0.7))
            heads(
                t, [(x, 1.7, z) for x in (4.74, 4.9) for z in (1.0, 1.34)], (0, 1, 0), DEEP, 0.012
            )
        for x in (4.52, 5.12):
            pot = [
                (-0.03, 0.1),
                (0.02, 0.1),
                (0.025, 0.06),
                (0.1, 0.06),
                (0.11, 0.105),
                (0.27, 0.105),
                (0.28, 0.085),
                (0.33, 0.07),
                (0.33, 0.0),
            ]
            t.turned((x, 1.25, 1.87), (x, 1.25, 9), pot, BLACK, 22, caps=False)
            t.turned(
                (x, 1.25, 1.87),
                (x, 1.25, 9),
                [(0.215, 0.106), (0.215, 0.11), (0.24, 0.11), (0.24, 0.106)],
                BRASS,
                22,
                caps=False,
            )
            t.pipe(
                [(x, 1.36, 1.93), (x + 0.02, 1.44, 1.9), (x + 0.1, 1.44, 1.82)],
                0.022,
                BLACK,
                8,
                0.04,
            )
        t.pipe(
            [(4.52, 1.25, 2.2), (4.52, 1.25, 2.27), (5.12, 1.25, 2.27), (5.12, 1.25, 2.2)],
            0.042,
            BLACK,
            12,
            0.06,
        )
        neck = [
            (0.0, 0.3),
            (0.1, 0.22),
            (0.25, 0.19),
            (0.5, 0.18),
            (0.62, 0.22),
            (0.64, 0.25),
            (0.7, 0.25),
            (0.72, 0.2),
        ]
        t.turned((4.85, 1.0, 1.78), (4.85, 0.86, 2.7), neck, GREEN, 28)
        for x in (back + 0.12, front - 0.12):
            t.turned(
                (x, 1.2, 0.4),
                (x, 1.2, 0),
                [
                    (0, 0.04),
                    (0.07, 0.04),
                    (0.08, 0.055),
                    (0.13, 0.055),
                    (0.14, 0.02),
                    (0.18, 0.02),
                    (0.18, 0.0),
                ],
                BLACK,
                12,
            )
        t.tube((back + 0.12, 1.28, 0.3), (front + 0.3, 1.28, 0.3), 0.014, STEEL.shaded(0.6), 7)


def motion(t: Train) -> None:
    """The Boxpok wheels, the rods fluted in red, crossheads, valve gear, brakes, frames, and the trucks at either end."""
    disc = lambda: boxpok(t, 0.73, 0.52, GREEN, 11, (0.125, 0.066))
    for x in AXLES:
        driven = x == AXLES[1]
        t.wheels(
            x, R, GREEN, 2, TREAD, TYRE, spoke=(0.05, 0.05), boss=0.22, crank=THROW, angle=ANGLE,
            weight=(120 if driven else 85, 0.3 if driven else 0.18), pin=0.34 if driven else 0.1, sides=52, thick=0.075, dress=disc,
        )  # fmt: skip
    m = Motion(
        AXLES, R, THROW, ANGLE, AXLES[1], (*CYLINDER, 1.16, 0.87, 0.36), 3.0, paint=ROD, ground=RED
    )
    m.coupling(t, 0.058, 0.13, 0.135, y=0.87)
    m.connecting(t, 1.02, 0.07, (0.18, 0.13), (0.18, 0.12))
    m.crossheads(t, 1.08, (2.5, 4.3), 0.22, 0.12, 0.06, single=True, plate=FRAME, carried=2.46)
    m.walschaerts(
        t, 1.21, (1.75, 1.42), 1.579, tall=0.56, drop=0.38, shaft=(1.66, 1.85), bracket=FRAME
    )
    for s in (-1, 1):
        turn = m.turn(s)
        with side(t, s):
            flute(t, pin_of(AXLES[1], R, THROW, turn), m.head(s), 1.091, 0.24, 0.1, RED)
    brakes(t, AXLES, R, hung=0.42, pull=0.3)
    for x in (AXLES[3], AXLES[1]):
        sand_pipe(t, x, 1.8, R)
    t.box((-6.7, 6.4), (-0.56, 0.56), (0.5, 1.4), FRAME, 0.01)
    t.box((-2.7, 4.1), (-0.56, 0.56), (1.4, 1.85), FRAME, 0.01)
    t.box((-4.7, 4.2), (-0.9, 0.9), (1.85, 2.5), Paint((22, 22, 24), "matte"))
    t.wheels(5.85, 0.457, GREEN, 0, TREAD, TYRE, sides=44, boss=0.12, thick=0.06)
    t.wheels(-4.981, 0.533, GREEN, 0, TREAD, TYRE, sides=44, boss=0.13, thick=0.06)
    with t.both_sides():
        t.turned(
            (5.85, 0.68, 0.457),
            (5.85, 9, 0.457),
            [(0.13, 0.33), (0.155, 0.32), (0.155, 0.28), (0.13, 0.26)],
            GREEN.shaded(1.15),
            32,
            caps=False,
        )
        t.sheet(
            "side",
            [(5.0, 0.5), (5.66, 0.32), (6.04, 0.32), (6.14, 0.66), (5.5, 0.78), (5.0, 0.7)],
            (0.57, 0.61),
            FRAME,
        )
        for x in [(p + q) / 2 for p, q in pairwise(AXLES)]:
            t.box((x - 0.2, x + 0.2), (0.56, 0.72), (1.5, 1.74), FRAME, 0.02)
            for k in range(6):
                half = 0.6 - 0.07 * k
                t.box(
                    (x - half, x + half),
                    (0.66, 0.77),
                    (1.64 + 0.023 * k, 1.66 + 0.023 * k),
                    FRAME.shaded(1.35 if k % 2 else 0.9),
                )
        frame = [
            (-6.2, 0.62), (-5.9, 0.42), (-5.45, 0.36), (-5.3, 0.24), (-4.66, 0.24), (-4.5, 0.36), (-4.0, 0.5), (-3.1, 0.74), (-3.1, 0.92), (-3.9, 0.98),
            (-4.42, 1.1), (-4.7, 1.24), (-5.26, 1.24), (-5.55, 1.1), (-6.0, 0.98), (-6.2, 0.86),
        ]  # fmt: skip
        gaps = [
            rounded(rect(-5.95, -5.55, 0.58, 0.86), 0.07, 3),
            rounded([(-4.4, 0.56), (-3.75, 0.68), (-3.75, 0.84), (-4.4, 0.92)], 0.05, 3),
        ]
        t.sheet("side", frame, (1.16, 1.26), BLACK, gaps, bevel=0.012)
        t.box((-5.24, -4.72), (1.14, 1.31), (0.3, 0.86), BLACK.shaded(1.15), 0.03)
        t.turned(
            (-4.981, 1.31, 0.533),
            (-4.981, 9, 0.533),
            [(0.0, 0.17), (0.03, 0.17), (0.05, 0.14), (0.06, 0.05), (0.065, 0.0)],
            STEEL.shaded(0.75),
            24,
            caps=False,
        )
        with t.fine():
            for p in around((-4.981, 1.34, 0.533), (0, 1, 0), 0.155, 6):
                nut(t, p, (0, 1, 0), FORGED, 0.018)


def front(t: Train) -> None:
    """The deck with the air pumps and the green tanks, the red beam with its plates, lamps, posts, buffers and coupling."""
    t.box((5.47, 6.52), (-1.39, 1.39), (1.36, 1.44), DULL, 0.01)
    t.box((5.5, 6.45), (-0.6, 0.6), (0.9, 1.37), FRAME, 0.01)
    t.box((6.5, 6.67), (-1.44, 1.44), (0.92, 1.44), RED, 0.012)
    t.box((6.46, 6.69), (-1.45, 1.45), (1.435, 1.455), BLACK, 0.004)
    t.sheet("front", [(-0.9, 1.44), (0.9, 1.44), (0.72, 1.95), (-0.72, 1.95)], (5.6, 5.64), BLACK)
    tank = [
        (-0.02, 0.24),
        (0.0, 0.267),
        (0.98, 0.267),
        (1.09, 0.25),
        (1.18, 0.2),
        (1.235, 0.12),
        (1.255, 0.0),
    ]
    t.turned((6.2, -0.63, 1.44), (6.2, -0.63, 9), tank, GREEN, 36, caps=False)
    for z in (1.62, 2.3):
        t.turned(
            (6.2, -0.63, z),
            (6.2, -0.63, 9),
            [(0, 0.268), (0, 0.276), (0.035, 0.276), (0.035, 0.268)],
            DEEP,
            32,
            caps=False,
        )
    t.turned(
        (6.12, 0.05, 1.75),
        (6.12, 1, 1.75),
        [
            (0.0, 0.0),
            (0.01, 0.15),
            (0.05, 0.24),
            (0.11, 0.268),
            (0.62, 0.268),
            (0.68, 0.24),
            (0.72, 0.15),
            (0.73, 0.0),
        ],
        GREEN,
        32,
        caps=False,
    )
    for y in (0.2, 0.62):
        t.box((5.98, 6.26), (y - 0.03, y + 0.03), (1.44, 1.55), BLACK)
    for y in (-0.72, -0.28):
        for z, high, r in ((1.5, 0.36, 0.17), (2.0, 0.4, 0.18)):
            pump = [
                (0.0, r + 0.025),
                (0.04, r + 0.025),
                (0.045, r),
                (high - 0.045, r),
                (high - 0.04, r + 0.025),
                (high, r + 0.025),
                (high + 0.02, 0.6 * r),
                (high + 0.03, 0.0),
            ]
            t.turned((5.83, y, z), (5.83, y, 9), pump, BLACK, 24, caps=False)
        t.box((5.75, 5.91), (y - 0.08, y + 0.08), (1.85, 2.02), FRAME)
        with t.fine():
            for p in around((5.83, y, 2.4), (0, 0, 1), 0.183, 8):
                nut(t, p, (0, 0, 1), STEEL.shaded(0.5), 0.014)
            t.turned(
                (5.83, y + 0.02, 2.43),
                (5.83, y + 0.02, 9),
                [(0, 0.04), (0.06, 0.04), (0.07, 0.02), (0.14, 0.02), (0.15, 0.0)],
                BRASS.shaded(0.8),
                10,
            )
    t.pipe(
        [
            (5.83, -0.28, 2.44),
            (5.83, -0.1, 2.52),
            (5.95, 0.1, 2.4),
            (6.05, 0.3, 2.1),
            (6.1, 0.36, 2.0),
        ],
        0.034,
        BLACK,
        10,
        0.1,
    )
    t.pipe([(5.83, -0.9, 1.7), (6.0, -0.95, 1.7), (6.2, -0.93, 1.75)], 0.03, COPPER, 9, 0.06)
    for s in (1, -1):
        y = s * 1.0
        t.turned(
            (6.36, y, 1.74),
            (99, y, 1.74),
            [
                (0.0, 0.0),
                (0.0, 0.08),
                (0.06, 0.13),
                (0.14, 0.15),
                (0.15, 0.172),
                (0.2, 0.172),
                (0.2, 0.15),
            ],
            CHROME,
            30,
            caps=False,
        )
        t.turned(
            (6.36, y, 1.74),
            (99, y, 1.74),
            [(0.17, 0.152), (0.2, 0.1), (0.21, 0.0)],
            LAMP,
            26,
            caps=False,
        )
        t.box((6.4, 6.5), (y - 0.04, y + 0.04), (1.44, 1.6), BLACK, 0.008)
        t.turned(
            (6.58, s * 1.36, 1.45),
            (6.58, s * 1.36, 9),
            [(0.0, 0.03), (0.5, 0.026), (0.52, 0.0)],
            BLACK,
            12,
        )
        y = s * 0.87
        t.box((6.67, 6.7), (y - 0.19, y + 0.19), (0.97, 1.35), BLACK, 0.006)
        stock = [
            (0.0, 0.16),
            (0.03, 0.145),
            (0.3, 0.14),
            (0.3, 0.155),
            (0.34, 0.155),
            (0.34, 0.11),
            (0.5, 0.11),
        ]
        t.turned((6.7, y, 1.16), (99, y, 1.16), stock, BLACK, 28, caps=False)
        t.sheet(
            "front",
            rounded(rect(y - 0.32, y + 0.32, 0.93, 1.39), 0.17, 7),
            (7.17, 7.2),
            FORGED.shaded(1.15),
            bevel=0.012,
        )
        with t.fine():
            for u in (y - 0.155, y + 0.155):
                for z in (1.0, 1.32):
                    nut(t, (6.7, u, z), (1, 0, 0), STEEL.shaded(0.6), 0.024)
        path = [
            (6.7, s * 0.27, 1.04),
            (6.84, s * 0.27, 0.98),
            (6.86, s * 0.25, 0.78),
            (6.82, s * 0.2, 0.58),
        ]
        t.pipe(path, 0.032, RUBBER, 11, 0.09)
        t.box((6.67, 6.75), (s * 0.27 - 0.04, s * 0.27 + 0.04), (0.99, 1.09), BLACK, 0.01)
    x = 6.67
    t.lettering("141 R", "front", x, (-0.4, 1.2), 0.16, CREAM, "gill", bold=0.02)
    t.lettering("1187", "front", x, (0.4, 1.2), 0.16, CREAM, "gill", bold=0.02)
    for s, words in ((-1, "5"), (1, "5")):
        y = s * 1.27
        t.box((x, x + 0.008), (y - 0.12, y + 0.12), (1.03, 1.33), CREAM)
        t.box((x, x + 0.011), (y - 0.1, y + 0.1), (1.05, 1.31), RED)
        t.lettering(words, "front", x + 0.011, (y, 1.18), 0.17, CREAM, "gill", bold=0.03)
    screw_coupling(t, x + 0.01, 1.12, 1, FORGED, STEEL)
    with t.both_sides():
        t.sheet(
            "front",
            [(0.68, 0.2), (0.76, 0.2), (0.84, 0.5), (0.84, 0.92), (0.7, 0.92)],
            (6.42, 6.47),
            BLACK,
        )
        t.box((6.3, 6.6), (1.12, 1.4), (0.52, 0.55), DULL, 0.006)
        t.tube((6.45, 1.26, 0.54), (6.45, 1.26, 0.94), 0.022, BLACK, 8)


def plates(t: Train, name: str, at: float, x: float, z: float, words: tuple[str, str]) -> None:
    """A red number plate of the SNCF's with its raised rim and words."""
    s = 1 if at > 0 else -1
    lie = lambda d: tuple(sorted((at, at + s * d)))
    shape = [
        (-0.27, -0.2),
        (0.27, -0.2),
        (0.27, 0.17),
        (0.12, 0.17),
        (0.12, 0.25),
        (-0.12, 0.25),
        (-0.12, 0.17),
        (-0.27, 0.17),
    ]
    t.sheet("side", [(x + u, z + v) for u, v in shape], lie(0.014), CREAM)
    t.sheet(
        "side", [(x + u * 0.93, z + (v - 0.02) * 0.92 + 0.02) for u, v in shape], lie(0.017), RED
    )
    t.lettering(
        words[0], name, at + s * 0.017, (x, z + 0.085), 0.075, CREAM, "gill", bold=0.02, depth=0.005
    )
    t.lettering(
        words[1],
        name,
        at + s * 0.017,
        (x, z - 0.075),
        0.1,
        CREAM,
        "gill",
        length=0.42,
        bold=0.02,
        depth=0.005,
    )


def cab(t: Train) -> None:
    """The cab: lined green sides with two panes, one slid back, windows in its front, the plates, the roof and what is inside."""
    a, b = CAB
    window = rounded(rect(-6.62, -5.3, 2.93, 3.76), 0.05, 3)
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        with side(t, s):
            cab_side(t, rect(a, b, 1.97, 3.9), SIDE, GREEN, ROOM, (), open_=(window,))
            t.sheet(
                "side",
                window,
                (SIDE - 0.05, SIDE + 0.01),
                DEEP,
                [rounded(rect(-6.57, -5.35, 2.98, 3.71), 0.04, 3)],
            )
            for p, q, deep in ((-5.98, -5.35, 0.03), (-6.36, -5.72, 0.055)):
                t.sheet(
                    "side",
                    rect(p, q, 2.97, 3.72),
                    (SIDE - deep - 0.02, SIDE - deep),
                    DULL,
                    [rect(p + 0.05, q - 0.05, 3.03, 3.66, 0.03, 3)],
                )
                t.sheet(
                    "side",
                    rect(p + 0.05, q - 0.05, 3.03, 3.66),
                    (SIDE - deep - 0.012, SIDE - deep - 0.008),
                    CLEAR,
                )
            t.box((a, b), (SIDE - 0.01, SIDE + 0.02), (2.85, 2.885), DEEP, 0.006)
            t.box((-6.66, -5.26), (SIDE - 0.02, SIDE + 0.04), (2.885, 2.92), DEEP, 0.008)
            t.box((a, b), (SIDE - 0.06, SIDE + 0.006), (1.93, 1.98), BLACK, 0.006)
            t.pipe([(a - 0.03, SIDE - 0.02, 1.4), (a - 0.03, SIDE - 0.02, 3.5)], 0.02, BLACK, 9)
            t.pipe(
                [
                    (a + 0.09, SIDE, 2.1),
                    (a + 0.09, SIDE + 0.06, 2.14),
                    (a + 0.09, SIDE + 0.06, 2.72),
                    (a + 0.09, SIDE, 2.76),
                ],
                0.016,
                STEEL,
                8,
                0.03,
            )
            with t.fine():
                ring = rect(a + 0.05, b - 0.05, 2.03, 2.8)
                t.lining("left", SIDE, ring, 0.016, LINE)
                for x in (a + 0.02, b - 0.02):
                    heads(t, spaced((x, SIDE, 2.05), (x, SIDE, 3.8), 0.13), (0, 1, 0), RIVET, 0.012)
                t.turned(
                    (-5.05, SIDE, 2.18),
                    (-5.05, 9, 2.18),
                    [(0, 0.035), (0.003, 0.035), (0.003, 0.0)],
                    Paint((236, 196, 60)),
                    14,
                )
        plates(t, name, s * SIDE, -5.85, 2.44, ("SNCF", "141 R 1187"))
        with t.fine():
            t.lettering("MULHOUSE", name, s * SIDE, (-5.85, 2.14), 0.05, CREAM, "gill", depth=0.001)
    turns = [math.pi * k / 28 for k in range(29)]
    sign = lambda c: 1 if c >= 0 else -1
    arch = lambda w, high: [
        (
            sign(math.cos(q)) * w * abs(math.cos(q)) ** 0.8,
            3.8 + (high - 3.8) * abs(math.sin(q)) ** 0.8,
        )
        for q in turns
    ]
    outer, inner = arch(1.54, 4.64), arch(1.49, 4.6)
    t.loft(
        [[(x, v, z) for v, z in [*outer, *reversed(inner)]] for x in (-7.12, -6.3, -5.5, -4.68)],
        DULL,
    )
    wall = [
        (SIDE, 1.97),
        (SIDE, 3.82),
        *[(v * 0.97, z - 0.02) for v, z in arch(1.49, 4.62)],
        (-SIDE, 3.82),
        (-SIDE, 1.97),
    ]
    eyes = [rounded(rect(*sorted((s * 1.24, s * 1.41)), 3.1, 3.66), 0.03, 3) for s in (1, -1)]
    t.sheet("front", wall, (b - 0.03, b), GREEN, eyes)
    for shape in eyes:
        mu = sum(u for u, _ in shape) / len(shape)
        hole = [(mu + (u - mu) * 0.72, 3.38 + (v - 3.38) * 0.9) for u, v in shape]
        t.sheet("front", shape, (b - 0.02, b + 0.014), BRASS.shaded(0.8), [hole])
        t.sheet("front", hole, (b - 0.012, b - 0.008), CLEAR)
    t.box((-6.3, -5.7), (-0.4, 0.4), (4.58, 4.71), DULL, 0.02)
    t.box((-6.34, -5.66), (-0.44, 0.44), (4.71, 4.735), DULL.shaded(1.15), 0.008)
    with t.fine():
        for x in (-7.05, -5.9, -4.74):
            heads(
                t, [(x, v, z + 0.001) for v, z in outer[2:-2]], (0, 0, 1), DULL.shaded(1.5), 0.0135
            )
        for y in (-1.545, 1.545):
            t.tube((-7.1, y, 3.79), (-4.7, y, 3.79), 0.016, BLACK, 7)
    cab_floor(t, (-7.05, -4.85), 1.4, 2.0, FLOOR, 8)
    backhead(t, -5.7, 3.05, 1.05, 2.0, driver=1)
    for y in (-1.2, 1.2):
        seat(t, -6.4, y, 2.0, 0.55)
    steps(t, -6.66, 1.35, (0.6, 1.06, 1.52), 1.97, BLACK, 0.4, 0.24)


def engine() -> Train:
    """No. 1187 without her tender."""
    t = Train()
    boiler(t)
    wings(t)
    sides(t)
    cylinders(t)
    motion(t)
    front(t)
    cab(t)
    t.grime(0.18, 0.9, soot=0.05, chimney=5.0)
    t.drop_hidden(20.0)
    return t


WHEELS = (3.527, 1.704, -1.203, -3.026)


def tender() -> Train:
    """Her tender: a square tank lined in red, a black bunker with its sides curled in, on two cast trucks."""
    t = Train()
    a, b, y = -3.78, 4.26, 1.452
    t.box((a, b), (-y, y), (1.41, 3.5), GREEN, 0.02)
    t.box((a - 0.03, b + 0.02), (-y - 0.02, y + 0.02), (1.31, 1.42), BLACK, 0.012)
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        with side(t, s):
            with t.fine():
                t.lining("left", y, rect(a + 0.1, b - 0.1, 1.5, 3.4), 0.02, LINE)
                for x in (-2.15, -0.55, 1.05, 2.65):
                    t.box(
                        (x - 0.004, x + 0.004),
                        (y - 0.002, y + 0.002),
                        (1.46, 3.46),
                        DEEP.shaded(0.6),
                    )
                    for d in (-0.05, 0.05):
                        heads(
                            t,
                            spaced((x + d, y, 1.56), (x + d, y, 3.36), 0.12),
                            (0, 1, 0),
                            RIVET,
                            0.012,
                        )
                for z in (1.46, 3.45):
                    heads(
                        t, spaced((a + 0.06, y, z), (b - 0.06, y, z), 0.12), (0, 1, 0), RIVET, 0.012
                    )
                t.turned(
                    (3.9, y, 1.68),
                    (3.9, 9, 1.68),
                    [(0, 0.04), (0.003, 0.04), (0.003, 0.0)],
                    Paint((236, 196, 60)),
                    14,
                )
            curl = [(1.2, 3.48), (1.2, 3.78), (1.18, 3.9), (1.12, 4.01), (1.02, 4.09), (0.9, 4.13)]
            thin = [(u - 0.02, v - 0.012) for u, v in curl]
            t.loft([[(x, u, v) for u, v in [*curl, *reversed(thin)]] for x in (-0.98, b)], BLACK)
            t.pipe([(b + 0.04, y - 0.06, 1.5), (b + 0.04, y - 0.06, 3.3)], 0.02, STEEL, 9)
            t.pipe([(a, 1.5, 1.2), (b - 0.3, 1.5, 1.2)], 0.03, BLACK, 9)
        plates(t, name, s * y, 2.95, 2.5, ("SNCF", "30 R 1187"))
    t.sheet(
        "front",
        [
            (-1.2, 3.48),
            (1.2, 3.48),
            (1.2, 3.8),
            (1.1, 4.02),
            (0.9, 4.13),
            (-0.9, 4.13),
            (-1.1, 4.02),
            (-1.2, 3.8),
        ],
        (-1.0, -0.97),
        BLACK,
    )
    t.box((a + 0.03, -1.0), (-1.42, 1.42), (3.49, 3.515), DULL)
    for y_ in (-0.72, 0.72):
        t.turned(
            (-2.92, y_, 3.51),
            (-2.92, y_, 9),
            [(0.0, 0.34), (0.04, 0.34), (0.045, 0.31), (0.12, 0.31), (0.14, 0.28), (0.15, 0.0)],
            DEEP,
            34,
            caps=False,
        )
        with t.fine():
            t.pipe(
                [
                    (-3.05, y_ - 0.12, 3.65),
                    (-3.05, y_ - 0.12, 3.71),
                    (-3.05, y_ + 0.12, 3.71),
                    (-3.05, y_ + 0.12, 3.65),
                ],
                0.012,
                BLACK,
                7,
                0.02,
            )
            for p in around((-2.92, y_, 3.555), (0, 0, 1), 0.325, 10):
                nut(t, p, (0, 0, 1), BLACK, 0.015)
    with t.fine():
        for x in (-3.6, -2.2, -1.2):
            heads(
                t,
                spaced((x, -1.35, 3.515), (x, 1.35, 3.515), 0.14),
                (0, 0, 1),
                DULL.shaded(1.5),
                0.012,
            )
    _trucks(t)
    _rear(t, a)

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 1.6) / 2.75) ** 2)
        return 3.72 + 0.66 * along**0.6 * max(0.0, 1 - (y / 1.2) ** 2) ** 0.7

    t.coal((-0.95, 4.2), (-1.12, 1.12), heap, 53, (0.07, 0.16), COAL)
    t.grime(0.18, 0.9)
    t.drop_hidden(20.0)
    return t


def _trucks(t: Train) -> None:
    """The two cast trucks: a frame each side arched over its boxes, the bolster on its springs between them."""
    for x in WHEELS:
        t.wheels(x, 0.5, GREEN, 0, TREAD, TYRE, sides=44, boss=0.12, thick=0.06)
    t.box((-3.9, 4.1), (-0.56, 0.56), (0.5, 1.2), FRAME, 0.01)
    with t.both_sides():
        for c in (2.6155, -2.1145):
            h = 0.9115
            cast = [
                (-h - 0.42, 0.72),
                (-h - 0.3, 0.52),
                (-h - 0.24, 0.26),
                (-h + 0.24, 0.26),
                (-h + 0.32, 0.4),
                (-0.4, 0.36),
                (0.4, 0.36),
                (h - 0.32, 0.4),
                (h - 0.24, 0.26),
                (h + 0.24, 0.26),
                (h + 0.3, 0.52),
                (h + 0.42, 0.72),
            ]
            cast += [
                (h + 0.36, 0.94),
                (h + 0.2, 1.06),
                (h - 0.2, 1.06),
                (0.5, 0.96),
                (-0.5, 0.96),
                (-h + 0.2, 1.06),
                (-h - 0.2, 1.06),
                (-h - 0.36, 0.94),
            ]
            gap = rounded(rect(-0.34, 0.34, 0.46, 0.84), 0.08, 4)
            t.sheet(
                "side",
                [(c + u, v) for u, v in cast],
                (1.2, 1.29),
                BLACK,
                [[(c + u, v) for u, v in gap]],
                bevel=0.012,
            )
            for k in range(6):
                half = 0.31 - 0.03 * k
                t.box(
                    (c - half, c + half),
                    (1.16, 1.27),
                    (0.72 - 0.036 * k, 0.75 - 0.036 * k),
                    FRAME.shaded(1.5 if k % 2 else 1.0),
                )
            t.box((c - 0.06, c + 0.06), (1.14, 1.3), (0.5, 0.86), FRAME.shaded(1.2), 0.01)
            for u in (-h, h):
                t.box(
                    (c + u - 0.17, c + u + 0.17),
                    (1.22, 1.35),
                    (0.34, 0.72),
                    BLACK.shaded(1.2),
                    0.025,
                )
                t.turned(
                    (c + u, 1.35, 0.52),
                    (c + u, 9, 0.52),
                    [(0.0, 0.13), (0.025, 0.13), (0.045, 0.1), (0.05, 0.04), (0.055, 0.0)],
                    FORGED,
                    22,
                    caps=False,
                )
                with t.fine():
                    for p in around((c + u, 1.37, 0.52), (0, 1, 0), 0.115, 6):
                        nut(t, p, (0, 1, 0), STEEL.shaded(0.6), 0.014)
            with t.fine():
                heads(
                    t,
                    [(c + u, 1.29, 0.92) for u in (-0.7, -0.5, 0.5, 0.7)],
                    (0, 1, 0),
                    BLACK.shaded(1.8),
                    0.02,
                )
    brakes(t, WHEELS, 0.5, hung=0.35, pull=0.26)


def _rear(t: Train, a: float) -> None:
    """The tender's back: its lining and ladder, the red beam with buffers, lamps and hoses."""
    with t.fine():
        t.lining("back", a, [(-1.36, 1.5), (1.36, 1.5), (1.36, 3.4), (-1.36, 3.4)], 0.02, LINE)
        for z in (1.46, 3.45):
            heads(t, spaced((a, -1.4, z), (a, 1.4, z), 0.12), (-1, 0, 0), RIVET, 0.012)
    for u in (-0.86, -0.5):
        t.pipe(
            [
                (a, u, 1.5),
                (a - 0.08, u, 1.52),
                (a - 0.08, u, 3.62),
                (a + 0.12, u, 3.72),
                (a + 0.12, u, 3.52),
            ],
            0.02,
            BLACK,
            9,
            0.05,
        )
    for k in range(7):
        t.tube(
            (a - 0.08, -0.86, 1.62 + 0.285 * k), (a - 0.08, -0.5, 1.62 + 0.285 * k), 0.017, BLACK, 8
        )
    t.lettering("30 R 1187", "back", a, (0.45, 2.85), 0.14, CREAM, "gill", bold=0.02)
    t.lettering("141 R 1187", "back", a, (0.45, 2.55), 0.14, CREAM, "gill", bold=0.02)
    t.box((-4.2, -4.03), (-1.4, 1.4), (0.92, 1.4), RED, 0.012)
    t.box((-4.03, a), (-0.97, 0.97), (1.15, 1.38), FRAME)
    for s in (1, -1):
        y = s * 0.87
        t.box((-4.23, -4.2), (y - 0.19, y + 0.19), (0.97, 1.35), BLACK, 0.006)
        stock = [
            (0.0, 0.16),
            (0.03, 0.145),
            (0.2, 0.14),
            (0.2, 0.155),
            (0.24, 0.155),
            (0.24, 0.11),
            (0.33, 0.11),
        ]
        t.turned((-4.23, y, 1.16), (-99, y, 1.16), stock, BLACK, 28, caps=False)
        t.sheet(
            "front",
            rounded(rect(y - 0.32, y + 0.32, 0.93, 1.39), 0.17, 7),
            (-4.57, -4.54),
            FORGED.shaded(1.15),
            bevel=0.012,
        )
        t.turned(
            (-3.8, s * 1.12, 1.64),
            (-99, s * 1.12, 1.64),
            [
                (0.0, 0.0),
                (0.0, 0.08),
                (0.06, 0.12),
                (0.15, 0.13),
                (0.16, 0.148),
                (0.2, 0.148),
                (0.2, 0.125),
            ],
            CHROME,
            26,
            caps=False,
        )
        t.turned(
            (-3.8, s * 1.12, 1.64),
            (-99, s * 1.12, 1.64),
            [(0.17, 0.128), (0.2, 0.07), (0.205, 0.0)],
            Paint((206, 40, 30), "glass"),
            22,
            caps=False,
        )
        path = [
            (-4.23, s * 0.27, 1.04),
            (-4.35, s * 0.27, 0.98),
            (-4.37, s * 0.25, 0.78),
            (-4.33, s * 0.2, 0.58),
        ]
        t.pipe(path, 0.032, RUBBER, 11, 0.09)
        t.box((-4.2, -3.9), (s * 1.26 - 0.13, s * 1.26 + 0.13), (0.5, 0.53), DULL, 0.006)
        t.tube((-4.05, s * 1.26, 0.52), (-4.05, s * 1.26, 0.94), 0.022, BLACK, 8)
    screw_coupling(t, -4.21, 1.12, -1, FORGED, STEEL)


for name, make in (("eng_sncf_141r", engine), ("tnd_sncf_141r", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
