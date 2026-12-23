"""LKAB's IORE of 2000, two electrics coupled back to back that take the longest ore trains of Europe from Kiruna to Narvik, in
blue over red: 134 Notviken ahead and 133 Narvik behind her.

Where things stand along her is the old game's drawing's (`Iore` in `trains.py`), stretched to their true 22.91 m by 2.95 m.
That drawing was too low: over her rails and beside her windows she measures 4.34 m to the ridge of her roof on photographs of
110 at Gallivare, and so she stands here. Those, and pictures of 134 and 133 on the line from above, gave the cab with its
rounded edges and its windows cut through, the lamps, hoses and buffer plates, the curved plough, the panels in the roof, the
pale bogies, LKAB's letters with their badge along her right side and the white mountain along her left. x is forward, y to
their left and z up from the rails.
"""

import math
import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cab_parts import above, rounded_skin, shrunk
from engine_parts import (
    RUBBER,
    brakes,
    coil_spring,
    damper,
    grille,
    insulator,
    knuckle,
    sand_pipe,
    single_arm,
)
from train_kit import REST, Outline, Paint, Train, around, rect, rounded, spaced
from train_parts import heads, nut, side

BLUE = Paint((38, 92, 150), "gloss")
DEEP = BLUE.shaded(0.62)
MESH = Paint((96, 126, 152), "matte")
RED = Paint((206, 58, 36))
FACE = Paint((40, 45, 52), "gloss")
TOP = Paint((70, 78, 86), "matte")
WHITE = Paint((238, 238, 232))
BLACK = Paint((28, 28, 30))
SOOT = Paint((18, 18, 19), "matte")
DARK = Paint((48, 48, 50), "iron")
PALE = Paint((150, 146, 138), "matte")
ALLOY = Paint((172, 172, 166))
TREAD = Paint((146, 143, 140), "iron")
STEEL = Paint((180, 182, 184), "metal")
ARM = Paint((190, 40, 34))
PORCELAIN = Paint((70, 92, 82), "gloss")
CLEAR = Paint((66, 78, 86), "window")
LAMP = Paint((252, 246, 226), "glass")
ROOM = Paint((128, 128, 120), "matte")
DESK = Paint((48, 50, 54), "matte")
BLIND = Paint((214, 214, 206), "matte")
SKY = Paint((116, 188, 214))

SIDE, FOOT, EAVE, RIDGE, WELL = 1.475, 1.54, 3.521, 4.34, 3.964
REAR, CAB = -10.688, 7.15
NOSE = (
    (10.67, 1.15, 1.5),
    (10.63, 1.14, 2.82),
    (10.2, 1.09, 3.88),
    (9.86, 1.0, 4.19),
    (9.4, 0.92, 4.29),
)
"""The front from its foot to the roof: how far along, how far out either side, how high."""
CORNER = ((9.96, 1.5), (9.9, 2.3), (9.36, EAVE))
"""Where the cut-off corner meets the side, (x, z)."""
MIDDLES = (5.62, -5.62)
R, HALF = 0.625, 1.92
PANELS = ((5.22, 2.42, 3), (2.18, -2.18, 5), (-2.42, -5.22, 3))
WELLS = (6.226, -6.226)


def _hull() -> tuple[list[list[Vector]], Outline]:
    """The cab's skin with its edges rounded, the windscreen's face first and its sides left out, and the outline of its left
    side."""
    points = [(x, s * y, z) for x, y, z in NOSE for s in (1, -1)]
    points += [(x, s * SIDE, z) for x, z in CORNER for s in (1, -1)]
    points += [
        (CAB, s * y, z) for y, z in ((SIDE, 1.5), (SIDE, EAVE), (0.86, 4.27)) for s in (1, -1)
    ]

    def soft(a: Vector, b: Vector, ways: list[Vector]) -> bool:
        across = abs((b - a).normalized().y) > 0.95 and max(a.z, b.z) < 3.4
        return not across and all(n.x > -0.9 and n.z > -0.9 for n in ways)

    skin, wall = [], []
    lean = math.atan2(NOSE[1][0] - NOSE[2][0], NOSE[2][2] - NOSE[1][2])
    screen = Vector((math.cos(lean), 0, math.sin(lean)))
    for corners, n, size in rounded_skin(points, soft, 0.09, 4, 3.0):
        if n.x < -0.9 or n.z < -0.9 or n.y < -0.9995:
            continue
        if n.y > 0.9995:
            wall = [(p.x, p.z) for p in corners]
        elif n.dot(screen) > 0.9995 and size > 0.5:
            skin.insert(0, corners)
        else:
            skin.append(corners)
    return skin, wall


def cab(t: Train) -> None:
    """The cab: its skin, the windscreen, the sides with their windows, and what is inside."""
    (screen, *skin), wall = _hull()
    heart = Vector((8.6, 0.0, 2.8))
    for corners in skin:
        middle = sum(corners, Vector()) / len(corners)
        n = (corners[1] - corners[0]).cross(corners[2] - corners[1]).normalized()
        paint = BLUE
        if abs(n.x) > 0.97 and middle.z < 2.9 and len(corners) > 3:
            paint = FACE
        elif abs(n.z) > 0.97:
            paint = TOP
        t.face(corners, paint, middle - heart)
        t.face([heart + (p - heart) * 0.965 for p in corners], ROOM, heart - middle)
    _windscreen(t, screen)
    outline = above(wall, FOOT)
    glass = rounded([(7.92, 2.74), (9.4, 2.74), (9.17, 3.45), (7.92, 3.45)], 0.07, 4)
    for s in (1, -1):
        with side(t, s):
            t.sheet("side", outline, (SIDE - 0.03, SIDE), BLUE, [glass])
            t.sheet("side", outline, (SIDE - 0.036, SIDE - 0.031), ROOM, [glass])
            inner = shrunk(glass, 0.9, 0.82)
            t.sheet(
                "side", glass, (SIDE - 0.035, SIDE + 0.018), WHITE.shaded(0.9), [inner], bevel=0.006
            )
            t.sheet("side", inner, (SIDE - 0.02, SIDE - 0.016), CLEAR)
            for x in (8.52, 8.6):
                t.box(
                    (x - 0.016, x + 0.016),
                    (SIDE - 0.022, SIDE + 0.006),
                    (2.8, 3.39),
                    WHITE.shaded(0.85),
                )
            t.box(
                (7.98, 8.5),
                (SIDE - 0.06, SIDE - 0.05),
                (2.8, 3.39),
                Paint((206, 178, 112), "matte"),
            )
            t.box((9.28, 9.4), (SIDE + 0.06, SIDE + 0.24), (2.9, 3.3), WHITE.shaded(0.8), 0.02)
            t.box((9.274, 9.28), (SIDE + 0.08, SIDE + 0.22), (2.93, 3.27), BLACK)
            for z in (2.86, 3.34):
                t.pipe([(9.34, SIDE, z), (9.34, SIDE + 0.12, z)], 0.014, BLACK, 7)
            t.handrail(
                [(7.86, SIDE + 0.07, 2.56), (9.5, SIDE + 0.07, 2.56)],
                [((x, SIDE, 2.56), (x, SIDE + 0.07, 2.56)) for x in (7.9, 9.46)],
                STEEL,
                0.02,
            )
            t.box((CAB - 0.006, CAB + 0.006), (SIDE - 0.002, SIDE + 0.003), (FOOT, EAVE), DEEP)
            with t.fine():
                t.pipe(
                    [
                        (9.1, SIDE + 0.004, 3.5),
                        (9.3, SIDE + 0.004, 3.5),
                        (9.52, SIDE + 0.004, 2.95),
                    ],
                    0.011,
                    DEEP,
                    6,
                    0.05,
                )
    ring = [
        (-SIDE + 0.03, 1.5),
        (SIDE - 0.03, 1.5),
        (SIDE - 0.03, EAVE),
        (0.86, 4.24),
        (-0.86, 4.24),
        (-SIDE + 0.03, EAVE),
    ]
    t.sheet("front", ring, (CAB + 0.02, CAB + 0.05), ROOM)
    floor = [(CAB, 1.42), (9.85, 1.42), (10.55, 1.08), (10.55, -1.08), (9.85, -1.42), (CAB, -1.42)]
    t.sheet("top", floor[::-1], (1.9, 1.95), DESK)
    desk = [
        (10.5, 1.95),
        (10.45, 2.62),
        (10.1, 2.78),
        (9.75, 2.66),
        (9.75, 2.58),
        (10.0, 2.55),
        (10.05, 1.95),
    ]
    t.sheet("side", desk, (-1.0, 1.0), DESK)
    with t.fine():
        for y in (-0.62, -0.36, -0.1):
            t.box(
                (9.98, 10.0),
                (y - 0.1, y + 0.1),
                (2.76, 2.9),
                Paint((120, 150, 170), "glass"),
                0.006,
            )
    for y in (-0.45, 0.6):
        t.box((8.75, 9.25), (y - 0.25, y + 0.25), (2.36, 2.46), DESK.shaded(1.3), 0.04)
        t.box((8.7, 8.82), (y - 0.25, y + 0.25), (2.46, 3.15), DESK.shaded(1.3), 0.04)
        t.tube((9.0, y, 1.95), (9.0, y, 2.36), 0.06, DARK, 12)


def _windscreen(t: Train, plane: list[Vector]) -> None:
    """The windscreen: two panes in steel frames, blinds behind them, and the wipers."""
    (x0, _, z0), (x1, _, z1) = NOSE[1], NOSE[2]
    lean = math.atan2(x0 - x1, z1 - z0)
    long = math.hypot(x0 - x1, z1 - z0)
    along = Vector((-math.sin(lean), 0, math.cos(lean)))
    flat = [(p.y, (p - Vector((x0, 0, z0))).dot(along)) for p in plane]
    panes = [
        rounded(
            [(s * 0.05, 0.06), (s * 1.07, 0.06), (s * 1.02, long - 0.09), (s * 0.05, long - 0.09)],
            0.05,
            4,
        )
        for s in (1, -1)
    ]
    with t.moved(x0, 0.0, z0), t.moved(turn=-math.degrees(lean), axis="Y"):
        t.sheet("front", flat, (-0.03, 0.0), FACE, panes)
        for s, pane in zip((1, -1), panes, strict=True):
            inner = shrunk(pane, 0.93, 0.93)
            t.sheet("front", pane, (-0.03, 0.01), STEEL.shaded(0.75), [inner])
            t.sheet("front", inner, (-0.02, -0.016), CLEAR)
            lie = tuple(sorted((s * 0.1, s * 1.0)))
            t.box((-0.08, -0.07), lie, (long - 0.4, long - 0.12), BLIND)
            foot, elbow = (0.03, s * 0.62, -0.02), (0.05, s * 0.66, 0.3)
            t.pipe([foot, elbow, (0.022, s * 0.8, 0.62)], 0.012, BLACK, 7, 0.03)
            t.bar([(0.018, s * 0.72, 0.2), (0.018, s * 0.86, 0.94)], 0.014, 0.024, BLACK, (1, 0, 0))
            t.turned(
                (0.0, s * 0.62, -0.02),
                (1, s * 0.62, -0.02),
                [(0.0, 0.035), (0.03, 0.03), (0.035, 0.0)],
                BLACK,
                12,
            )
    for s in (1, -1):
        with t.fine():
            t.box((10.63, 10.66), tuple(sorted((s * 0.66, s * 0.96))), (2.62, 2.65), BLACK, 0.006)


def front(t: Train) -> None:
    """The dark front with its number, lamps, marker lights, rail and hoses, the lamps in the roof's brow, the red beam with its
    buffer plates and coupler, and the curved plough."""
    x = NOSE[0][0]
    tilt = math.degrees(math.atan2(NOSE[0][0] - NOSE[1][0], NOSE[1][2] - NOSE[0][2]))
    with t.moved(x, 0.0, 1.5), t.moved(turn=-tilt, axis="Y"):
        t.lettering(
            "134" if t.number == "134" else t.number,
            "front",
            0.0,
            (0.0, 0.86),
            0.24,
            WHITE,
            "gill",
            bold=0.02,
        )
        t.handrail(
            [(0.07, -0.64, 1.16), (0.07, 0.64, 1.16)],
            [((0.0, y, 1.16), (0.07, y, 1.16)) for y in (-0.62, 0.62)],
            STEEL,
            0.019,
        )
        for s in (1, -1):
            u = tuple(sorted((s * 0.8, s * 1.05)))
            t.sheet("front", rect(*u, 0.12, 0.72, 0.02, 3), (-0.002, 0.012), BLACK, bevel=0.004)
            for z in (0.27, 0.55):
                y = s * 0.925
                t.turned(
                    (0.01, y, z),
                    (1, y, z),
                    [(0.0, 0.1), (0.012, 0.098), (0.012, 0.086)],
                    STEEL,
                    24,
                    caps=False,
                )
                t.turned(
                    (0.01, y, z),
                    (1, y, z),
                    [(0.006, 0.086), (0.018, 0.05), (0.022, 0.0)],
                    LAMP,
                    22,
                    caps=False,
                )
        for y, paint in ((-0.16, Paint((36, 140, 84))), (0.16, Paint((206, 40, 44)))):
            t.box((0.0, 0.08), (y - 0.09, y + 0.09), (0.36, 0.52), paint, 0.03)
            t.turned(
                (0.06, y, 0.45),
                (1, y, 0.45),
                [(0.0, 0.07), (0.06, 0.065), (0.075, 0.04), (0.08, 0.0)],
                paint,
                18,
                caps=False,
            )
            t.pipe(
                [
                    (0.06, y + 0.09, 0.44),
                    (0.1, y + 0.13, 0.4),
                    (0.1, y + 0.08, 0.3),
                    (0.06, y - 0.08, 0.3),
                ],
                0.017,
                paint,
                8,
                0.03,
            )
    lamp = 10.02
    t.loft(
        [
            [(9.62, -0.42, 4.12), (9.62, 0.42, 4.12), (9.62, 0.34, 4.3), (9.62, -0.34, 4.3)],
            [(lamp, -0.42, 3.98), (lamp, 0.42, 3.98), (lamp, 0.36, 4.26), (lamp, -0.36, 4.26)],
        ],
        BLACK,
    )  # fmt: skip
    for y in (-0.2, 0.2):
        t.turned(
            (lamp, y, 4.12),
            (99, y, 4.12),
            [(0.0, 0.11), (0.012, 0.108), (0.012, 0.094)],
            STEEL,
            24,
            caps=False,
        )
        t.turned(
            (lamp, y, 4.12),
            (99, y, 4.12),
            [(0.004, 0.095), (0.02, 0.05), (0.024, 0.0)],
            LAMP,
            22,
            caps=False,
        )
    for y in (-0.62, 0.62):
        t.turned(
            (9.0, y, 4.25),
            (9.0, y, 9),
            [(0.0, 0.06), (0.04, 0.05), (0.3, 0.012), (0.31, 0.0)],
            WHITE.shaded(0.8),
            12,
        )
    t.box((10.02, 10.72), (-1.42, 1.42), (1.44, 1.5), DARK, 0.008)
    t.box((9.9, 10.62), (-1.2, 1.2), (0.98, 1.44), RED, 0.02)
    t.box((10.0, 10.66), (-0.5, 0.5), (0.86, 1.36), RED.shaded(0.8), 0.02)
    for s in (1, -1):
        skirt = [(8.55, FOOT), (8.75, 0.95), (9.95, 0.95), (9.95, FOOT)]
        with side(t, s):
            t.sheet("side", skirt, (SIDE - 0.04, SIDE - 0.004), RED, bevel=0.006)
            t.sheet(
                "side", [(9.92, 0.95), (10.4, 1.05), (10.62, 1.44), (9.92, 1.44)], (1.38, 1.42), RED
            )
            with t.fine():
                for k in range(4):
                    t.box(
                        (8.8 + 0.42 * k, 8.86 + 0.42 * k),
                        (SIDE - 0.01, SIDE + 0.05),
                        (1.44, 1.52),
                        RED.shaded(1.1),
                        0.006,
                    )
        y = s * 0.98
        t.box((10.6, 10.72), (y - 0.22, y + 0.22), (0.86, 1.3), RED.shaded(0.85), 0.02)
        t.box((10.72, 10.92), (y - 0.12, y + 0.12), (0.98, 1.18), RED.shaded(0.8), 0.02)
        t.sheet(
            "front",
            rounded(rect(y - 0.25, y + 0.25, 0.88, 1.26), 0.05, 3),
            (10.9, 10.96),
            PALE.shaded(0.7),
            bevel=0.01,
        )
        with t.fine():
            for u in (y - 0.17, y + 0.17):
                for z in (0.94, 1.22):
                    nut(t, (10.72, u, z), (1, 0, 0), DARK, 0.026)
        for u, cap in ((s * 0.42, Paint((226, 186, 40))), (s * 0.62, RED)):
            loop = [
                (10.66, u, 1.6),
                (10.84, u + s * 0.02, 1.56),
                (10.92, u + s * 0.04, 1.3),
                (10.86, u + s * 0.12, 1.02),
                (10.74, u + s * 0.2, 1.0),
            ]
            t.pipe(loop, 0.032, RUBBER, 10, 0.12)
            t.box(
                (10.64, 10.74),
                (u - 0.045, u + 0.045),
                (1.56, 1.66),
                cap if s < 0 else STEEL.shaded(0.7),
                0.012,
            )
    knuckle(t, 10.66, 1.06, 1)
    rows = []
    for k in range(17):
        y = -1.42 + 2.84 * k / 16
        prow = 10.98 - 0.52 * abs(y / 1.42) ** 1.4
        row = []
        for n in range(7):
            q = n / 6
            back = 0.24 * math.sin(math.pi * (0.12 + 0.66 * q)) - 0.08
            row.append((prow - back + 0.06 * q, y, 0.13 + 0.55 * q))
        rows.append([*row, *[(px - 0.02, py, pz) for px, py, pz in reversed(row)]])
    t.loft(rows, RED)
    for y in (-0.9, 0.9):
        t.box((10.2, 10.6), (y - 0.05, y + 0.05), (0.45, 1.0), RED.shaded(0.8), 0.01)
    with t.fine():
        for k in (4, 8, 12):
            p = [Vector(q) + Vector((0.004, 0, 0)) for q in rows[k][:7]]
            t.pipe(p, 0.006, SOOT, 5, 0)


def body(t: Train, name: str) -> None:
    """The long sides behind the cab with their doors, letters and mountain, the red sole bar dipping between the bogies, the
    transformer under it, and the back with its bellows."""
    line = [(REAR, FOOT), (CAB, FOOT), (CAB, EAVE), (REAR, EAVE)]
    bar = [
        (REAR, FOOT),
        (REAR, 1.26),
        (-2.35, 1.26),
        (-1.5, 0.98),
        (1.5, 0.98),
        (2.35, 1.26),
        (8.65, 1.26),
        (8.6, FOOT),
    ]
    for s in (1, -1):
        face = "left" if s > 0 else "right"
        at = s * SIDE
        with side(t, s):
            t.sheet("side", line, (SIDE - 0.03, SIDE), BLUE)
            t.sheet("side", bar, (SIDE - 0.04, SIDE + 0.004), RED, bevel=0.004)
            t.box(
                (REAR, CAB),
                (SIDE - 0.02, SIDE + 0.03),
                (EAVE - 0.012, EAVE + 0.014),
                BLUE.shaded(0.9),
                0.005,
            )
            t.box((0.32, 0.5), (SIDE, SIDE + 0.02), (1.12, 1.36), BLACK, 0.008)
            with t.fine():
                heads(
                    t,
                    spaced((REAR + 0.1, SIDE + 0.03, EAVE), (CAB - 0.1, SIDE + 0.03, EAVE), 0.33),
                    (0, 1, 0),
                    BLUE.shaded(1.2),
                    0.013,
                )
                for x in (-7.4, -3.7, 0.0, 3.7):
                    t.box((x - 0.004, x + 0.004), (SIDE - 0.001, SIDE + 0.0015), (FOOT, EAVE), DEEP)
            if s < 0:
                for a, b in ((-10.42, -9.74), (6.36, 7.02)):
                    _door(t, a, b)
            else:
                t.box((6.45, 6.95), (SIDE, SIDE + 0.012), (2.5, 3.2), BLUE, 0.006)
                grille(
                    t,
                    "left",
                    SIDE + 0.01,
                    (6.5, 6.9),
                    (2.55, 3.15),
                    9,
                    BLUE,
                    BLUE.shaded(0.9),
                    SOOT,
                    proud=0.012,
                    rim=0.03,
                    upright=True,
                )
        middle = s * -0.1 + 4.75
        for words, z in ((name, 2.86), (f"IORE {t.number}", 2.48)):
            t.lettering(
                words, face, at, (middle, z), 0.27, WHITE, "narrow", bold=0.012, depth=0.002
            )
        if s < 0:
            t.lettering(
                "LKAB",
                face,
                at,
                (-6.15, 2.6),
                0.98,
                WHITE,
                "block",
                length=2.75,
                bold=0.02,
                depth=0.003,
            )
            _emblem(t, face, at, -8.15, 2.6, 0.5)
        else:
            _mountain(t)
    back = [(-SIDE, 1.26), (SIDE, 1.26), (SIDE, EAVE), (0.86, 4.27), (-0.86, 4.27), (-SIDE, EAVE)]
    t.sheet("front", back, (REAR - 0.01, REAR + 0.03), BLUE)
    t.sheet(
        "front",
        rounded(rect(-0.78, 0.78, 1.5, 3.86), 0.12, 4),
        (REAR - 0.06, REAR),
        DARK,
        bevel=0.01,
    )
    for k in range(4):
        x = REAR - 0.06 - 0.062 * k
        t.sheet(
            "front",
            rounded(rect(-0.72, 0.72, 1.54, 3.82), 0.12, 4),
            (x - 0.05, x),
            RUBBER.shaded(1.3 if k % 2 else 1.0),
            bevel=0.014,
        )
    t.box((-10.97, -10.6), (-0.1, 0.1), (0.95, 1.14), DARK, 0.012)
    for y in (-1.05, 1.05):
        for k, z in enumerate((1.75, 2.1, 2.5)):
            t.pipe(
                [
                    (REAR, y, z),
                    (REAR - 0.16, y, z - 0.06),
                    (REAR - 0.28, y * 0.98, z - 0.3 - 0.05 * k),
                ],
                0.028,
                RUBBER,
                9,
                0.08,
            )
    _transformer(t)


def _door(t: Train, a: float, b: float) -> None:
    ring = rounded(rect(a, b, FOOT + 0.05, 3.44), 0.08, 4)
    t.lining("left", SIDE, ring, 0.018, DEEP)
    for x in (a - 0.09, b + 0.07):
        t.pipe(
            [(x, SIDE, 1.62), (x, SIDE + 0.06, 1.64), (x, SIDE + 0.06, 2.75), (x, SIDE, 2.77)],
            0.016,
            STEEL,
            9,
            0.03,
        )
    t.box((b - 0.13, b - 0.04), (SIDE, SIDE + 0.03), (2.4, 2.44), STEEL, 0.006)
    t.box((a + 0.22, a + 0.36), (SIDE, SIDE + 0.002), (2.0, 2.16), WHITE)
    for z in (0.5, 0.85, 1.2):
        t.box(
            (a + 0.05, b - 0.05),
            (SIDE - 0.28, SIDE + 0.02),
            (z - 0.014, z + 0.014),
            STEEL.shaded(0.75),
            0.004,
        )
    for x in (a + 0.05, b - 0.08):
        t.box((x, x + 0.03), (SIDE - 0.06, SIDE - 0.03), (0.5, 1.3), DARK)


def _emblem(t: Train, face: str, at: float, u: float, v: float, r: float) -> None:
    """LKAB's round badge: the sky over a white mountain, black at its foot."""
    s = 1 if at > 0 else -1
    lie = lambda d: tuple(sorted((at, at + s * d)))
    disc = lambda a, b: [
        (u + r * math.cos(q), v + r * math.sin(q))
        for q in [a + (b - a) * k / 26 for k in range(27)]
    ]
    t.sheet("side", disc(0.0, math.tau * 26 / 27), lie(0.002), SKY)
    t.sheet(
        "side",
        [
            *disc(math.pi * 1.02, math.pi * 1.98),
            (u + 0.3 * r, v + 0.12 * r),
            (u - 0.1 * r, v + 0.42 * r),
            (u - 0.45 * r, v + 0.1 * r),
        ],
        lie(0.003),
        WHITE,
    )
    t.sheet(
        "side",
        [
            *disc(math.pi * 1.1, math.pi * 1.9),
            (u + 0.3 * r, v - 0.14 * r),
            (u - 0.1 * r, v + 0.14 * r),
            (u - 0.45 * r, v - 0.14 * r),
        ],
        lie(0.004),
        BLACK,
    )


def _mountain(t: Train) -> None:
    base = FOOT + 0.006
    peak = [(-2.07, base), (-4.7, 3.36), (-7.43, base)]
    ridge = [(-5.22, 3.24), (-5.7, 3.46), (-8.65, base), (-7.82, base)]
    shadow = [(-4.0, base), (-5.1, 2.42), (-5.45, 2.1), (-5.62, 2.16), (-6.1, base)]
    for shape, deep, paint in ((peak, 0.002, WHITE), (ridge, 0.002, WHITE), (shadow, 0.0035, FACE)):
        t.sheet("side", shape, (SIDE, SIDE + deep), paint)


def _transformer(t: Train) -> None:
    """The pale transformer between the bogies, slanting in under its upper half, with its ribs and pipes."""
    t.box((-2.2, 2.2), (-1.0, 1.0), (0.42, 1.25), DARK, 0.02)
    with t.both_sides():
        line = [(0.9, 0.98), (1.44, 0.98), (1.44, 0.72), (1.2, 0.27), (0.9, 0.27)]
        t.sheet("front", line, (-1.5, 1.5), ALLOY, bevel=0.006)
        for k in range(13):
            x = -1.42 + 0.2367 * k
            t.sheet(
                "front",
                [(1.2, 0.29), (1.228, 0.28), (1.468, 0.72), (1.44, 0.735)],
                (x - 0.012, x + 0.012),
                ALLOY.shaded(0.86),
            )
        t.box((-1.52, 1.52), (1.42, 1.465), (0.93, 0.97), ALLOY.shaded(0.8), 0.006)
        t.pipe([(1.5, 1.2, 0.8), (1.75, 1.2, 0.85), (2.1, 1.05, 1.0)], 0.06, DARK, 12, 0.1)
        with t.fine():
            heads(t, spaced((-1.4, 1.465, 0.95), (1.4, 1.465, 0.95), 0.22), (0, 1, 0), DARK, 0.014)


def roof(t: Train) -> None:
    """The roof: the ridge with its panels in the slopes, the two wells with their red pantographs, the end over the machine
    room, and the line between the pantographs."""
    slope = lambda top, inset: [
        (-SIDE, EAVE),
        (-SIDE + inset, top),
        (SIDE - inset, top),
        (SIDE, EAVE),
    ]
    ends, low, high = slope(4.27, 0.615), slope(WELL, 0.385), slope(RIDGE, 0.62)
    runs = [
        (REAR, -7.15, ends, ends),
        (-7.15, -7.02, ends, low),
        (-7.02, -5.45, low, low),
        (-5.45, -5.3, low, high),
        (-5.3, 5.3, high, high),
    ]
    runs += [(5.3, 5.45, high, low), (5.45, 7.02, low, low), (7.02, CAB, low, ends)]
    for a, b, p, q in runs:
        for k in range(3):
            four = [(a, *p[k]), (b, *q[k]), (b, *q[k + 1]), (a, *p[k + 1])]
            flat = k == 1 and (p is low or q is low or a < -7)
            way = ((0, -1, 0.8), (0, 0, 1), (0, 1, 0.8))[k]
            t.face(four, TOP if flat else BLUE, way)
    deep = math.hypot(0.62, RIDGE - EAVE)
    lean = math.degrees(math.atan2(RIDGE - EAVE, 0.62))
    for turn in (0.0, 180.0):
        with t.moved(turn=turn), t.moved(0.0, SIDE, EAVE), t.moved(turn=-lean, axis="X"):
            for start, stop, count in PANELS:
                a, b = (stop, start) if turn == 0.0 else (-start, -stop)
                wide = (b - a) / count
                for k in range(count):
                    u, v = a + wide * k + 0.035, a + wide * (k + 1) - 0.035
                    t.sheet(
                        "top",
                        rect(u, v, -deep + 0.09, -0.12, 0.03, 3),
                        (0.0, 0.018),
                        BLUE.shaded(1.06),
                        [rect(u + 0.05, v - 0.05, -deep + 0.14, -0.17, 0.02, 3)],
                        bevel=0.004,
                    )
                    t.box((u + 0.04, v - 0.04), (-deep + 0.13, -0.16), (0.0, 0.006), MESH)
                    with t.fine():
                        n = 9
                        for m in range(1, n):
                            w = u + 0.05 + (v - u - 0.1) * m / n
                            t.box(
                                (w - 0.0035, w + 0.0035),
                                (-deep + 0.14, -0.17),
                                (0.005, 0.009),
                                MESH.shaded(0.7),
                            )
                        for m in range(1, 8):
                            w = -deep + 0.14 + (deep - 0.31) * m / 8
                            t.box(
                                (u + 0.05, v - 0.05),
                                (w - 0.0035, w + 0.0035),
                                (0.005, 0.0095),
                                MESH.shaded(0.7),
                            )
                        for w in (u + 0.12, v - 0.12):
                            t.box((w - 0.04, w + 0.04), (-0.12, -0.09), (0.0, 0.022), DEEP, 0.004)
                t.box((a - 0.05, a - 0.02), (-deep, -0.02), (0.0, 0.02), BLUE.shaded(1.2), 0.004)
    for x in (-4.0, -2.3, 0.0, 2.3, 4.0):
        t.box((x - 0.01, x + 0.01), (-0.84, 0.84), (RIDGE, RIDGE + 0.004), DEEP)
    with t.fine():
        for x in (-3.2, -1.1, 1.1, 3.2):
            for y in (-0.6, 0.6):
                t.turned(
                    (x, y, RIDGE),
                    (x, y, 9),
                    [(0, 0.05), (0.02, 0.05), (0.03, 0.03), (0.05, 0.028), (0.052, 0.0)],
                    BLUE.shaded(0.8),
                    12,
                )
        for x in (-10.4, -7.4):
            heads(
                t, spaced((x, -0.8, 4.27), (x, 0.8, 4.27), 0.2), (0, 0, 1), TOP.shaded(1.3), 0.013
            )
    t.box((-9.6, -8.6), (-0.5, 0.5), (4.26, 4.33), TOP.shaded(1.15), 0.02)
    raised, folded = WELLS if t.number == "133" else WELLS[::-1]
    single_arm(t, raised, WELL, 1, ARM, PORCELAIN, 1.62, lower=1.75, upper=1.95, head=0.98)
    single_arm(t, folded, WELL, 1, ARM, PORCELAIN, head=0.98, folded=True)
    for x in (-7.0, -5.4, 5.4, 7.0):
        insulator(t, (x, -0.72, WELL), 0.3, 0.07, PORCELAIN, 5)
    for a, b in ((-7.0, -5.4), (5.4, 7.0)):
        t.tube((a, -0.72, WELL + 0.31), (b, -0.72, WELL + 0.31), 0.018, STEEL.shaded(0.8), 9)


def bogies(t: Train) -> None:
    """The two bogies of three axles with their pale frames: boxes, springs, dampers, sand boxes, brakes and the hoses between."""
    for middle in MIDDLES:
        with t.moved(middle):
            for u in (-HALF, 0.0, HALF):
                t.wheels(u, R, DARK, 0, TREAD, TREAD, sides=48, boss=0.19, thick=0.075)
                t.box((u - 0.5, u + 0.5), (-0.6, 0.6), (0.24, 1.05), DARK, 0.05)
            t.box((-2.4, 2.4), (-1.0, 1.0), (0.9, 1.1), DARK, 0.03)
            frame = [
                (-2.62, 0.86),
                (-2.5, 1.16),
                (2.5, 1.16),
                (2.62, 0.86),
                (2.3, 0.84),
                (1.5, 0.84),
                (1.35, 0.7),
                (0.6, 0.7),
                (0.45, 0.84),
                (-0.45, 0.84),
                (-0.6, 0.7),
                (-1.35, 0.7),
                (-1.5, 0.84),
                (-2.3, 0.84),
            ]
            with t.both_sides():
                t.sheet("side", rounded(frame, 0.05, 3), (1.02, 1.18), PALE, bevel=0.012)
                t.box((-2.5, 2.5), (1.0, 1.22), (1.13, 1.17), PALE.shaded(0.9), 0.008)
                for u in (-HALF, 0.0, HALF):
                    t.box((u - 0.17, u + 0.17), (0.94, 1.2), (0.42, 0.8), PALE.shaded(0.86), 0.03)
                    cover = [(0.0, 0.17), (0.04, 0.17), (0.07, 0.13), (0.09, 0.06), (0.095, 0.0)]
                    t.turned((u, 1.2, R), (u, 9, R), cover, PALE.shaded(1.05), 26, caps=False)
                    for v in (-0.31, 0.31):
                        coil_spring(t, (u + v, 1.08, 0.5), 0.34, 0.095, 5, 0.022, DARK)
                        t.box(
                            (u + v - 0.12, u + v + 0.12),
                            (0.98, 1.18),
                            (0.45, 0.5),
                            PALE.shaded(0.8),
                            0.01,
                        )
                    damper(
                        t, (u + 0.46, 1.23, 0.5), (u + 0.46, 1.23, 1.12), 0.045, PALE.shaded(1.15)
                    )
                    with t.fine():
                        for p in around((u, 1.24, R), (0, 1, 0), 0.145, 6):
                            nut(t, p, (0, 1, 0), DARK, 0.016)
                        loop = [
                            (u - 0.4, 1.2, 1.1),
                            (u - 0.42, 1.27, 0.95),
                            (u - 0.36, 1.27, 0.7),
                            (u - 0.2, 1.22, 0.62),
                        ]
                        t.pipe(loop, 0.013, BLACK, 7, 0.08)
                t.pipe([(-2.4, 1.24, 1.02), (2.4, 1.24, 1.02)], 0.018, DARK, 8)
                t.pipe([(-2.4, 1.24, 0.94), (2.4, 1.24, 0.94)], 0.014, STEEL.shaded(0.6), 7)
                for u in (-1.0, 0.95):
                    t.box((u - 0.09, u + 0.09), (1.16, 1.3), (0.55, 1.2), PALE.shaded(1.05), 0.02)
        way = 1 if middle > 0 else -1
        brakes(t, (middle - HALF, middle, middle + HALF), R, way=-way, hung=0.35, pull=0.3)
        for u in (-HALF, HALF):
            sand_pipe(t, middle + u, 1.1, R, 1 if u > 0 else -1)
        with t.both_sides():
            for u in (-2.95, 2.95):
                t.box(
                    (middle + u - 0.24, middle + u + 0.24),
                    (1.02, 1.4),
                    (0.62, 1.1),
                    ALLOY.shaded(0.86),
                    0.02,
                )
                t.turned(
                    (middle + u, 1.2, 1.08),
                    (middle + u, 1.2, 9),
                    [(0, 0.1), (0.06, 0.1), (0.08, 0.07), (0.1, 0.0)],
                    ALLOY.shaded(0.8),
                    16,
                )
    t.box((-10.4, 10.3), (-1.2, 1.2), (1.2, 1.5), DARK)


def _half(t: Train, name: str, number: str) -> None:
    """One of the pair, her cab ahead."""
    t.number = number
    cab(t)
    front(t)
    body(t, name)
    roof(t)
    bogies(t)
    t.grime(0.24, 1.1)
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
