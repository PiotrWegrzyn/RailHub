"""The German railways' express electric 101 012 of 1996, by Adtranz, in traffic red under a grey roof.

Shape and sizes are the old game's drawing's (`Class101` in `trains.py`), stretched to her true 19.10 m. After photographs of
her in Cologne and of her sister 092 her cabs are one skin with softly rounded edges and windows cut through, with what shows
of the driver's desk behind them; the front with its sunk lamps, handles, wipers, buffers, hoses and rail guards, the doors
between their long rails, the steps let into the skirts, the grilles along the slopes of the roof, what stands in the trough
between them, and the badges and numbers are drawn anew. x is forward, y to her left and z up from the rails.
"""

import math
import sys
from pathlib import Path

import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    RUBBER,
    axlebox,
    bogie_side,
    coil_spring,
    damper,
    grille,
    insulator,
    sand_pipe,
    single_arm,
)
from train_kit import REST, Outline, Paint, Train, rect, rounded, spaced
from train_parts import heads, nut, screw_coupling, side

RED = Paint((212, 40, 33), "gloss")
DEEP = RED.shaded(0.72)
GREY = Paint((120, 124, 124))
SEAM = Paint((52, 55, 56))
ROOF = Paint((146, 151, 154))
FLOOR = Paint((112, 116, 118), "matte")
WHITE = Paint((236, 236, 230))
BLACK = Paint((28, 28, 30))
SOOT = Paint((18, 18, 19), "matte")
DARK = Paint((50, 52, 55), "iron")
FRAME = Paint((84, 87, 90), "iron")
TREAD = Paint((146, 143, 140), "iron")
STEEL = Paint((176, 178, 180), "metal")
PAN = Paint((74, 76, 80))
PORCELAIN = Paint((116, 66, 50), "gloss")
CLEAR = Paint((66, 78, 86), "window")
LAMP = Paint((255, 240, 200), "glass")
COLD = Paint((150, 160, 170), "glass")
ROOM = Paint((120, 122, 118), "matte")
DESK = Paint((46, 48, 52), "matte")
BLIND = Paint((214, 214, 206), "matte")

SIDE, FOOT, FLAP, SILL, EAVE = 1.411, 0.605, 0.985, 1.361, 3.249
CAB = 5.974
NOSE = (
    (9.24, 1.145, 1.289),
    (8.851, 1.087, 2.563),
    (8.332, 1.048, 3.29),
    (7.878, 1.03, 3.708),
    (7.668, 0.95, 3.802),
)
"""The front from its foot to the roof: how far along, how far out either side, how high."""
CORNER = ((8.716, 1.289), (8.492, 1.915), (7.607, 3.249))
"""Where the cut-off corner meets the side, (x, z)."""
SHOULDER, CREST, TROUGH = (0.92, 3.838), (0.518, 4.018), 3.809
MIDDLES = (5.48, -5.48)
R, HALF = 0.625, 1.325
DOOR = (6.46, 7.09)
RAILS = (6.367, 7.153)


def _hull() -> tuple[list[list[Vector]], Outline]:
    """The skin of the front cab with its edges rounded, but its windscreen and its sides, and the outline of its left side."""
    points = [(x, s * y, z) for x, y, z in NOSE for s in (1, -1)]
    points += [(x, s * SIDE, z) for x, z in CORNER for s in (1, -1)]
    points += [
        (CAB, s * y, z) for y, z in ((SIDE, 1.289), (SIDE, EAVE), (0.77, 4.018)) for s in (1, -1)
    ]
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts, edges=bm.edges)
    bm.normal_update()
    edges = []
    for e in bm.edges:
        a, b = (v.co for v in e.verts)
        way = (b - a).normalized()
        flat = any(f.normal.x < -0.9 or f.normal.z < -0.9 for f in e.link_faces)
        across = abs(way.y) > 0.95 and max(a.z, b.z) < 3.6
        if not flat and not across:
            edges.append(e)
    bmesh.ops.bevel(bm, geom=edges, offset=0.075, segments=4, profile=0.5, affect="EDGES")
    bm.normal_update()
    skin, wall = [], []
    screen = Vector((0.814, 0, 0.581))
    for f in bm.faces:
        corners = [v.co.copy() for v in f.verts]
        if f.normal.x < -0.9 or f.normal.z < -0.9 or f.normal.y < -0.9995:
            continue
        if f.normal.y > 0.9995:
            wall = [(p.x, p.z) for p in corners]
        elif f.normal.dot(screen) > 0.9995 and f.calc_area() > 0.5:
            skin.insert(0, corners)
        else:
            skin.append(corners)
    bm.free()
    return skin, wall


def _over(line: Outline, z: float) -> Outline:
    """What of an outline stands over a height."""
    found = []
    for k, (a, b) in enumerate(line):
        c, d = line[k - 1]
        if (b >= z) != (d >= z):
            found.append((c + (a - c) * (z - d) / (b - d), z))
        if b >= z:
            found.append((a, b))
    return found


def _leaning(t: Train, k: int):
    """The frame of the front's plane from its row k up: y as it is, z along the slope from that row, x out of it."""
    (x, _, z), (u, _, v) = NOSE[k], NOSE[k + 1]
    return t.moved(x, 0.0, z), t.moved(turn=-math.degrees(math.atan2(x - u, v - z)), axis="Y")


def cab(t: Train) -> None:
    """One cab, the front one: the skin, the windscreen, the sides with their windows and doors, and what is inside."""
    (screen, *skin), wall = _hull()
    for corners in skin:
        middle = sum(corners, Vector()) / len(corners)
        heart = Vector((7.2, 0.0, 2.6))
        t.face(corners, RED, middle - heart)
        t.face([heart + (p - heart) * 0.965 for p in corners], ROOM, heart - middle)
    _windscreen(t, screen)
    _lower(t)
    outline = _over(wall, SILL)
    glass = rounded(
        [(7.24, 2.575), (7.84, 2.575), (7.47, 3.165), (7.24, 3.165)], [0.06, 0.03, 0.05, 0.07], 4
    )
    for s in (1, -1):
        with side(t, s):
            t.sheet("side", outline, (SIDE - 0.03, SIDE), RED, [glass])
            t.sheet("side", outline, (SIDE - 0.036, SIDE - 0.031), ROOM, [glass])
            t.sheet(
                "side", glass, (SIDE - 0.035, SIDE + 0.004), RUBBER, [_shrunk(glass, 0.9, 0.92)]
            )
            t.sheet("side", _shrunk(glass, 0.9, 0.92), (SIDE - 0.018, SIDE - 0.014), CLEAR)
            t.box((7.5, 7.525), (SIDE - 0.025, SIDE - 0.004), (2.6, 3.1), RUBBER)
            a, b = DOOR
            seam = rounded(rect(a, b, 1.42, 3.19), 0.09, 5)
            t.lining("left", SIDE, seam, 0.014, DEEP)
            t.box((7.02, 7.06), (SIDE, SIDE + 0.035), (2.16, 2.2), STEEL, 0.006)
            t.box((6.94, 7.06), (SIDE + 0.03, SIDE + 0.04), (2.165, 2.195), STEEL, 0.004)
            t.box((6.98, 7.05), (SIDE - 0.002, SIDE + 0.004), (1.9, 2.05), DEEP, 0.003)
            for x in RAILS:
                rail = [
                    (x, SIDE - 0.01, 1.17),
                    (x, SIDE + 0.065, 1.18),
                    (x, SIDE + 0.065, 2.7),
                    (x, SIDE - 0.01, 2.71),
                ]
                t.pipe(rail, 0.0155, STEEL, 9, 0.05)
                with t.fine():
                    for z in (1.17, 2.71):
                        t.turned(
                            (x, SIDE, z),
                            (x, 9, z),
                            [(0, 0.032), (0.012, 0.03), (0.014, 0.0)],
                            STEEL,
                            12,
                        )
            t.box((6.1, 7.5), (SIDE - 0.004, SIDE + 0.016), (3.205, 3.222), DEEP, 0.005)
            t.pipe(
                [
                    (7.49, SIDE + 0.006, 3.215),
                    (7.56, SIDE + 0.006, 3.17),
                    (7.62, SIDE + 0.006, 3.06),
                ],
                0.009,
                DEEP,
                6,
                0.04,
            )
    with t.moved(CAB):
        ring = [
            (-SIDE + 0.03, 1.3),
            (SIDE - 0.03, 1.3),
            (SIDE - 0.03, EAVE),
            (0.77, 3.99),
            (-0.77, 3.99),
            (-SIDE + 0.03, EAVE),
        ]
        t.sheet("front", ring, (0.02, 0.05), ROOM)
    floor = [(CAB, 1.36), (8.45, 1.36), (9.02, 1.06), (9.02, -1.06), (8.45, -1.36), (CAB, -1.36)]
    t.sheet("top", floor[::-1], (1.62, 1.68), DESK)
    desk = [(8.86, 1.7), (8.62, 2.5), (8.3, 2.62), (8.0, 2.5), (8.0, 2.42), (8.25, 2.4), (8.3, 1.7)]
    t.sheet("side", desk, (-0.98, 0.98), DESK)
    t.box((8.12, 8.5), (-0.85, -0.1), (2.55, 2.66), DESK.shaded(1.3), 0.03)
    with t.fine():
        for y in (-0.72, -0.5, -0.28):
            t.box((8.2, 8.22), (y - 0.08, y + 0.08), (2.67, 2.78), COLD, 0.006)
    t.box((7.1, 7.55), (-0.7, -0.22), (2.1, 2.2), DESK.shaded(1.2), 0.04)
    t.box((7.08, 7.18), (-0.7, -0.22), (2.2, 2.85), DESK.shaded(1.2), 0.04)
    t.tube((7.32, -0.46, 1.68), (7.32, -0.46, 2.1), 0.06, DARK, 12)


def _shrunk(line: Outline, ku: float, kv: float) -> Outline:
    """An outline drawn in about the middle of its box."""
    us, vs = [p[0] for p in line], [p[1] for p in line]
    mu, mv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
    return [(mu + (u - mu) * ku, mv + (v - mv) * kv) for u, v in line]


def _windscreen(t: Train, plane: list[Vector]) -> None:
    """The front's plane with the windscreen: two panes in a black frame, blinds behind them, and the wipers."""
    x0, _, z0 = NOSE[1]
    lean = math.atan2(NOSE[1][0] - NOSE[2][0], NOSE[2][2] - NOSE[1][2])
    along = Vector((-math.sin(lean), 0, math.cos(lean)))
    flat = [(p.y, (p - Vector((x0, 0, z0))).dot(along)) for p in plane]
    hole = rounded([(-1.0, 0.05), (1.0, 0.05), (0.965, 0.845), (-0.965, 0.845)], 0.05, 4)
    move, tilt = _leaning(t, 1)
    with move, tilt:
        t.sheet("front", flat, (-0.03, 0.0), RED, [hole])
        panes = [
            rounded(
                [(s * 0.03, 0.09), (s * 0.955, 0.09), (s * 0.925, 0.805), (s * 0.03, 0.805)],
                0.035,
                4,
            )
            for s in (1, -1)
        ]
        t.sheet("front", hole, (-0.035, 0.006), BLACK.as_("gloss"), panes)
        for s, pane in zip((1, -1), panes, strict=True):
            t.sheet("front", pane, (-0.02, -0.016), CLEAR)
            t.box((-0.08, -0.07), tuple(sorted((s * 0.04, s * 0.93))), (0.55, 0.83), BLIND)
            with t.fine():
                t.tube((-0.08, s * 0.04, 0.545), (-0.08, s * 0.93, 0.545), 0.012, STEEL, 7)
            foot, elbow, tip = (
                (0.03, s * 0.86, 0.02),
                (0.05, s * 0.8, 0.36),
                (0.022, s * 0.72, 0.62),
            )
            t.pipe([foot, elbow, tip], 0.011, BLACK, 7, 0.03)
            t.bar([(0.018, s * 0.8, 0.24), (0.018, s * 0.68, 0.78)], 0.014, 0.022, BLACK, (1, 0, 0))
            t.turned(
                (0.0, s * 0.86, 0.02),
                (1, s * 0.86, 0.02),
                [(0.0, 0.035), (0.03, 0.03), (0.035, 0.0)],
                BLACK,
                12,
            )
            t.turned(
                (0.0, s * 0.45, 0.03),
                (1, s * 0.45, 0.03),
                [(0.0, 0.02), (0.03, 0.02), (0.035, 0.0)],
                BLACK,
                9,
            )


def _badge(t: Train, name: str, at: float, u: float, v: float, high: float) -> None:
    """The railway's badge as red engines wear it: the letters and the frame round them in white."""
    s = 1 if name in ("left", "front") else -1
    plane = "side" if name in ("left", "right") else "front"
    lie = tuple(sorted((at, at + s * 0.003)))
    wide = 1.42 * high
    outer = rounded(rect(u - wide / 2, u + wide / 2, v - high / 2, v + high / 2), 0.16 * high, 5)
    k = 0.085 * high
    inner = rounded(
        rect(u - wide / 2 + k, u + wide / 2 - k, v - high / 2 + k, v + high / 2 - k), 0.1 * high, 5
    )
    t.sheet(plane, outer, lie, WHITE, [inner])
    t.lettering(
        "DB",
        name,
        at,
        (u, v),
        0.6 * high,
        WHITE,
        "gill",
        length=0.98 * high,
        bold=0.045,
        depth=0.003,
    )


def _lower(t: Train) -> None:
    """The lower half of the front: white panels beside the badge, the number, the lamps sunk in their frames, and handles."""
    move, tilt = _leaning(t, 0)
    with move, tilt:
        for s in (1, -1):
            t.box((-0.002, 0.004), tuple(sorted((s * 0.225, s * 0.965))), (0.655, 0.965), WHITE)
            u = tuple(sorted((s * 0.55, s * 1.04)))
            frame, inner = (
                rect(*u, 0.25, 0.55, 0.03, 3),
                rect(u[0] + 0.045, u[1] - 0.045, 0.295, 0.505, 0.02, 3),
            )
            t.sheet("front", frame, (-0.002, 0.014), RED.shaded(0.94), [inner], bevel=0.004)
            t.sheet("front", inner, (-0.004, 0.003), DEEP.shaded(0.5))
            for y, lens, r in ((s * 0.89, LAMP, 0.088), (s * 0.7, COLD, 0.074)):
                dish = [(0.002, r + 0.012), (0.012, r + 0.01), (0.012, r - 0.006)]
                t.turned((0.0, y, 0.4), (1, y, 0.4), dish, STEEL, 24, caps=False)
                t.turned(
                    (0.0, y, 0.4),
                    (1, y, 0.4),
                    [(0.008, r), (0.018, 0.5 * r), (0.021, 0.0)],
                    lens,
                    24,
                    caps=False,
                )
            with t.fine():
                heads(
                    t,
                    [(0.014, y, z) for y in (u[0] + 0.02, u[1] - 0.02) for z in (0.272, 0.528)],
                    (1, 0, 0),
                    RED,
                    0.009,
                )
            t.pipe(
                [
                    (0.0, s * 1.07, 0.24),
                    (0.05, s * 1.07, 0.26),
                    (0.05, s * 1.065, 0.54),
                    (0.0, s * 1.065, 0.56),
                ],
                0.012,
                RED,
                8,
                0.025,
            )
            t.pipe(
                [
                    (0.0, s * 0.6, 1.17),
                    (0.045, s * 0.61, 1.17),
                    (0.045, s * 0.83, 1.17),
                    (0.0, s * 0.84, 1.17),
                ],
                0.013,
                RED,
                8,
                0.025,
            )
            t.box(
                (0.0, 0.05), tuple(sorted((s * 0.3, s * 0.4))), (1.17, 1.25), RED.shaded(0.8), 0.01
            )
            t.turned(
                (0.05, s * 0.35, 1.21),
                (1, s * 0.35, 1.21),
                [(0.0, 0.028), (0.008, 0.02), (0.01, 0.0)],
                BLACK,
                12,
            )
        _badge(t, "front", 0.001, 0.0, 0.81, 0.31)
        t.lettering(
            "101 012-3", "front", 0.0, (0.0, 0.4), 0.135, WHITE, "narrow", length=0.7, depth=0.003
        )
        t.sheet(
            "front",
            rect(-0.12, 0.12, 1.1, 1.31, 0.02, 3),
            (-0.002, 0.012),
            RED.shaded(0.94),
            [rect(-0.09, 0.09, 1.13, 1.28, 0.015, 3)],
        )
        t.box((-0.004, 0.003), (-0.095, 0.095), (1.125, 1.285), DEEP.shaded(0.5))
        t.turned(
            (0.0, 0.0, 1.205),
            (1, 0.0, 1.205),
            [(0.004, 0.07), (0.016, 0.066), (0.02, 0.0)],
            LAMP,
            22,
            caps=False,
        )
        t.box((-0.03, 0.004), (-1.14, 1.14), (-0.012, 0.012), DEEP, 0.004)


def ends(t: Train) -> None:
    """What hangs under the front: the red cheeks with a step let into each, the buffer beam with its buffers, coupling and hoses,
    and the guards before the wheels."""
    (x0, y0, high), (x1, _) = NOSE[0], CORNER[0]
    long = math.hypot(x0 - x1, SIDE - y0)
    turn = math.degrees(math.atan2(SIDE - y0, x1 - x0))
    with t.both_sides():
        with t.moved(x0, y0, 0.0, turn):
            cheek = [
                (0.0, high),
                (long, high),
                (long, 0.59),
                (0.42 * long, 0.59),
                (0.36 * long, 0.62),
                (0.03, 0.9),
                (0.0, 0.95),
            ]
            step = rounded(rect(0.28 * long, 0.74 * long, 0.93, 1.12), 0.045, 4)
            t.sheet("side", cheek, (0.0, 0.03), RED, [step], bevel=0.006)
            t.sheet("side", step, (0.09, 0.1), SOOT)
            t.box((0.29 * long, 0.73 * long), (0.0, 0.12), (0.93, 0.95), STEEL.shaded(0.8))
            t.box((0.3 * long, 0.7 * long), (-0.003, 0.0), (1.165, 1.25), WHITE)
            with t.fine():
                t.sheet(
                    "side",
                    [(0.5 * long, 0.64), (0.6 * long, 0.64), (0.55 * long, 0.72)],
                    (-0.003, 0.0),
                    Paint((230, 190, 40)),
                )
                for k in range(4):
                    t.box(
                        (0.33 * long + 0.05 * k, 0.33 * long + 0.035 + 0.05 * k),
                        (-0.004, -0.002),
                        (1.2, 1.206),
                        SEAM,
                    )
        t.sheet(
            "side",
            [(8.5, 0.59), (x1, 0.59), (x1, high), (x1 - 0.01, SILL), (8.69, SILL)],
            (SIDE - 0.03, SIDE),
            RED,
        )
    x = 9.02
    t.box((8.5, x), (-1.12, 1.12), (0.86, 1.3), DARK, 0.01)
    t.box((8.55, x + 0.012), (-0.5, 0.5), (0.9, 1.22), FRAME, 0.01)
    for s in (1, -1):
        y = s * 0.875
        t.box((x, x + 0.16), (y - 0.2, y + 0.2), (0.86, 1.24), DARK, 0.03)
        t.turned(
            (x + 0.1, y, 1.05),
            (99, y, 1.05),
            [(0.0, 0.15), (0.2, 0.145), (0.2, 0.12), (0.4, 0.12)],
            DARK,
            24,
            caps=False,
        )
        t.sheet(
            "front",
            rounded(rect(y - 0.3, y + 0.3, 0.86, 1.24), 0.06, 4),
            (9.5, 9.54),
            BLACK.as_("iron"),
            bevel=0.012,
        )
        with t.fine():
            for u in (s * 0.6, s * 0.68):
                for z in (0.95, 1.05, 1.15):
                    nut(
                        t,
                        (x + 0.012 if abs(u) < 0.5 else x, u, z),
                        (1, 0, 0),
                        STEEL.shaded(0.7),
                        0.022,
                    )
        for u, reach in ((s * 0.36, 0.19), (s * 0.47, 0.15)):
            t.box((x, x + 0.08), (u - 0.035, u + 0.035), (0.9, 0.98), DARK, 0.01)
            loop = [
                (x + 0.06, u, 0.92),
                (x + reach, u, 0.86),
                (x + reach + 0.02, u - s * 0.02, 0.6),
                (x + reach - 0.06, u - s * 0.09, 0.4),
                (x + 0.02, u - s * 0.12, 0.44),
            ]
            t.pipe(loop, 0.026, RUBBER, 10, 0.1)
        t.pipe(
            [
                (x + 0.02, s * 1.09, 1.2),
                (x + 0.13, s * 1.12, 1.2),
                (x + 0.13, s * 1.12, 0.9),
                (x + 0.02, s * 1.06, 0.88),
            ],
            0.014,
            DARK,
            8,
            0.03,
        )
        t.box((8.6, 8.9), (s * 0.98 - 0.12, s * 0.98 + 0.12), (0.62, 0.76), FRAME, 0.02)
        t.box((8.72, 8.95), (s * 1.12 - 0.13, s * 1.12 + 0.13), (0.5, 0.53), FRAME, 0.006)
        t.box((8.76, 8.8), (s * 1.12 - 0.02, s * 1.12 + 0.02), (0.52, 0.66), FRAME)
    guard = [
        (-1.08, 0.18),
        (-0.62, 0.16),
        (-0.5, 0.24),
        (0.5, 0.24),
        (0.62, 0.16),
        (1.08, 0.18),
        (1.0, 0.72),
        (0.62, 0.72),
        (0.5, 0.34),
        (-0.5, 0.34),
        (-0.62, 0.72),
        (-1.0, 0.72),
    ]
    t.sheet("front", guard, (8.6, 8.625), DARK, bevel=0.005)
    for y in (-0.75, 0.75):
        t.bar([(8.6, y, 0.4), (8.25, y, 0.75)], 0.05, 0.03, DARK)
    screw_coupling(t, x + 0.02, 1.05, 1, FRAME, STEEL)


def walls(t: Train) -> None:
    """The sides between the cabs with their badges, and the grey skirts: niches, steps, bolts and small letters."""
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        with t.moved(turn=0.0 if s > 0 else 180.0):
            t.sheet("side", rect(-CAB, CAB, SILL, EAVE), (SIDE - 0.03, SIDE), RED)
            top = [(-8.7, SILL), (-8.66, FLAP), (8.66, FLAP), (8.7, SILL)]
            low = [(-8.655, FLAP - 0.012), (-8.5, FOOT), (8.5, FOOT), (8.655, FLAP - 0.012)]
            step = lambda x, z: rounded(rect(x - 0.18, x + 0.18, z, z + 0.17), 0.05, 4)
            holes = [step(x, 1.087) for x in (-6.76, 6.76)]
            lower = [step(x, 0.742) for x in (-6.76, 6.76)]
            niche = [
                rect(x - 0.075, x + 0.075, 0.7, 0.93, 0.015, 3) for x in (-7.99, -2.87, 2.87, 7.99)
            ]
            t.sheet("side", top, (SIDE - 0.03, SIDE), GREY, holes)
            t.sheet("side", low, (SIDE - 0.03, SIDE - 0.006), GREY.shaded(0.97), [*lower, *niche])
            for shape in (*holes, *lower):
                t.sheet("side", shape, (SIDE - 0.2, SIDE - 0.19), SOOT)
            for x in (-6.76, 6.76):
                for z in (1.1, 0.755, 0.42):
                    t.box(
                        (x - 0.17, x + 0.17),
                        (SIDE - 0.18, SIDE + 0.008),
                        (z - 0.012, z + 0.012),
                        STEEL.shaded(0.8),
                        0.003,
                    )
                for u in (x - 0.15, x + 0.12):
                    t.box((u, u + 0.03), (SIDE - 0.05, SIDE - 0.02), (0.42, FOOT + 0.02), FRAME)
            for shape in niche:
                t.sheet("side", shape, (SIDE - 0.06, SIDE - 0.05), GREY.shaded(0.62))
                x = sum(u for u, _ in shape) / len(shape)
                t.tube(
                    (x - 0.02, SIDE - 0.03, 0.76), (x - 0.02, SIDE - 0.03, 0.88), 0.014, STEEL, 8
                )
                for u in (x - 0.11, x + 0.11):
                    t.box(
                        (u - 0.004, u + 0.004),
                        (SIDE - 0.006, SIDE - 0.003),
                        (FOOT, FLAP - 0.012),
                        SEAM,
                    )
            t.box((-8.66, 8.66), (SIDE - 0.028, SIDE - 0.002), (FLAP - 0.014, FLAP + 0.002), SEAM)
            t.box((-8.69, 8.69), (SIDE - 0.002, SIDE + 0.001), (SILL - 0.004, SILL + 0.004), DEEP)
            with t.fine():
                for x in (-5.2, -1.2, 0.6, 1.9, 5.1):
                    t.box(
                        (x - 0.004, x + 0.004),
                        (SIDE - 0.006, SIDE - 0.003),
                        (FOOT, FLAP - 0.012),
                        SEAM,
                    )
                spots = [(-8.2 + 0.41 * k, SIDE - 0.006, 0.945) for k in range(41)]
                heads(
                    t,
                    [
                        p
                        for p in spots
                        if all(
                            abs(p[0] - u) > 0.25 for u in (-6.76, 6.76, -7.99, 7.99, -2.87, 2.87)
                        )
                    ],
                    (0, 1, 0),
                    GREY.shaded(0.7),
                    0.014,
                )
                for x, z, w, h in (
                    (8.2, 1.09, 0.05, 0.1),
                    (-8.2, 1.09, 0.05, 0.1),
                    (4.4, 1.03, 0.035, 0.09),
                    (3.3, 1.04, 0.03, 0.09),
                    (-3.4, 1.03, 0.03, 0.09),
                    (-4.6, 1.04, 0.035, 0.09),
                    (-7.55, 1.18, 0.06, 0.05),
                ):
                    t.box((x - w / 2, x + w / 2), (SIDE, SIDE + 0.002), (z, z + h), WHITE)
                t.box((5.04, 5.26), (SIDE, SIDE + 0.002), (1.09, 1.3), SEAM)
        turned = lambda x, s=s: x if s > 0 else -x
        at = s * SIDE
        _badge(t, name, at, 0.0, 2.1, 0.42)
        t.lettering(
            "101 012-3", name, at, (0.0, 1.62), 0.13, WHITE, "narrow", length=0.68, depth=0.003
        )
        for x, words in ((7.93, "1"), (-7.93, "2")):
            t.lettering(words, name, at, (x, 1.62), 0.17, WHITE, "narrow", depth=0.003)
        with t.fine():
            for x, z, words, high in (
                (turned(4.72), 1.25, "Adtranz 1996", 0.035),
                (turned(4.05), 1.27, "19,10 m", 0.045),
                (turned(4.05), 1.2, "10,95 m", 0.045),
                (turned(-4.3), 1.27, "D-DB 91 80 6101 012-3", 0.045),
                (turned(-4.3), 1.2, "84,0 t   R 80 t   P 83 t", 0.04),
            ):
                t.lettering(words, name, at, (x, z), high, WHITE, "narrow", depth=0.001)


def roof(t: Train) -> None:
    """The grey slopes with their grilles, the plates over them, the trough with the switch and the line between the pantographs,
    and the horns on either cab."""
    (y1, z1), (y2, z2) = SHOULDER, CREST
    deep = math.hypot(SIDE - y1, z1 - EAVE)
    lean = math.degrees(math.atan2(z1 - EAVE, SIDE - y1))
    j = 1.371
    for turn in (0.0, 180.0):
        with t.moved(turn=turn):
            with t.moved(0.0, SIDE, EAVE), t.moved(turn=-lean, axis="X"):
                t.box((-CAB, CAB), (-deep, 0.0), (-0.03, 0.0), ROOF)
                t.box((-CAB, CAB), (-0.05, 0.004), (0.0, 0.012), ROOF.shaded(0.86), 0.004)
                for a, b in ((-5.78, -4.67), (2.645, 3.743), (4.692, 5.803)):
                    t.box(
                        (a - 0.08, b + 0.08), (-0.71, -0.09), (0.0, 0.012), ROOF.shaded(1.04), 0.005
                    )
                    grille(
                        t,
                        "top",
                        0.012,
                        (a, b),
                        (-0.56, -0.2),
                        13,
                        BLACK.shaded(1.6),
                        ROOF.shaded(0.8),
                        SOOT,
                        proud=0.014,
                        rim=0.025,
                        share=0.25,
                    )
                    with t.fine():
                        for k in range(8):
                            u = a + 0.07 + (b - a - 0.14) * k / 7
                            t.box((u - 0.025, u + 0.025), (-0.155, -0.135), (0.011, 0.014), SOOT)
                        heads(
                            t,
                            [
                                (u, v, 0.012)
                                for u in (a - 0.05, b + 0.05)
                                for v in (-0.66, -0.4, -0.14)
                            ],
                            (0, 0, 1),
                            ROOF.shaded(0.7),
                            0.011,
                        )
                for u in (-j, j):
                    t.box((u - 0.012, u + 0.012), (-deep, 0.0), (0.0, 0.002), SEAM)
                with t.fine():
                    heads(
                        t,
                        spaced((-CAB + 0.1, -0.03, 0.012), (CAB - 0.1, -0.03, 0.012), 0.3),
                        (0, 0, 1),
                        ROOF.shaded(0.7),
                        0.011,
                    )
            plate = [
                (y1 + 0.01, z1 - 0.01),
                (y1 + 0.004, z1 + 0.004),
                (y2, z2),
                (y2 - 0.02, z2 - 0.006),
                (y2 - 0.02, TROUGH),
                (y1 - 0.05, TROUGH),
            ]
            t.sheet("front", plate, (-5.05, 5.05), ROOF.shaded(1.05))
            for u in (-j, j):
                line = [(u, y1 + 0.004, z1 + 0.007), (u, y2, z2 + 0.003)]
                t.bar(line, 0.024, 0.004, SEAM)
    t.box((-CAB, CAB), (-0.97, 0.97), (TROUGH - 0.03, TROUGH), FLOOR)
    for y in (-0.32, 0.0, 0.32):
        t.box((-5.0, 5.0), (y - 0.012, y + 0.012), (TROUGH, TROUGH + 0.012), FLOOR.shaded(0.85))
    single_arm(t, -4.779, TROUGH, -1, PAN, PORCELAIN, 1.6, lower=1.75, upper=1.95, head=0.98)
    single_arm(t, 4.779, TROUGH, 1, PAN, PORCELAIN, head=0.98, folded=True)
    line = [(-3.7, 0.2, TROUGH + 0.36), (3.7, 0.2, TROUGH + 0.36)]
    t.pipe(
        [(-4.2, 0.1, TROUGH + 0.27), *line, (4.2, 0.1, TROUGH + 0.27)],
        0.02,
        STEEL.shaded(0.8),
        9,
        0.1,
    )
    for x in (-3.5, -2.0, -0.5, 1.0, 2.4, 3.5):
        insulator(t, (x, 0.2, TROUGH), 0.33, 0.065, PORCELAIN, 5)
    t.box((-0.3, 0.75), (-0.36, -0.06), (TROUGH, TROUGH + 0.16), FRAME, 0.02)
    insulator(t, (-0.1, -0.2, TROUGH + 0.16), 0.3, 0.08, PORCELAIN, 5)
    insulator(t, (0.5, -0.2, TROUGH + 0.16), 0.3, 0.08, PORCELAIN, 5)
    t.tube((-0.18, -0.2, TROUGH + 0.48), (0.58, -0.2, TROUGH + 0.48), 0.05, STEEL.shaded(0.75), 14)
    t.tube((-0.1, -0.2, TROUGH + 0.48), (-0.5, 0.2, TROUGH + 0.36), 0.016, STEEL.shaded(0.8), 8)
    t.box((-2.6, -1.5), (-0.38, -0.08), (TROUGH, TROUGH + 0.12), FRAME, 0.02)
    insulator(t, (1.7, -0.22, TROUGH), 0.4, 0.075, PORCELAIN, 6)
    t.tube((1.7, -0.22, TROUGH + 0.4), (1.7, 0.2, TROUGH + 0.37), 0.014, STEEL.shaded(0.8), 8)
    for turn in (0.0, 180.0):
        with t.moved(turn=turn):
            t.box((5.6, 5.9), (-0.42, 0.42), (TROUGH, TROUGH + 0.2), FRAME, 0.02)
            for y, long, r in ((-0.24, 0.34, 0.08), (0.0, 0.42, 0.095), (0.22, 0.3, 0.07)):
                trumpet = [
                    (0.0, 0.0),
                    (0.0, 0.05),
                    (0.05, 0.055),
                    (0.07, 0.03),
                    (0.5 * long, 0.036),
                    (0.8 * long, 0.55 * r),
                    (0.95 * long, 0.86 * r),
                    (long, r),
                    (long + 0.008, 0.95 * r),
                    (0.8 * long, 0.4 * r),
                    (0.6 * long, 0.0),
                ]
                t.turned((5.88, y, 4.12), (99, y, 4.12), trumpet, RED.shaded(0.7), 22, caps=False)
                t.box((5.98, 6.04), (y - 0.03, y + 0.03), (4.0, 4.1), FRAME)
            t.turned(
                (6.62, -0.45, 3.93),
                (6.62, -0.45, 9),
                [(0, 0.12), (0.03, 0.12), (0.06, 0.09), (0.1, 0.03), (0.3, 0.02), (0.31, 0.0)],
                BLACK,
                16,
            )


def bogies(t: Train) -> None:
    """The bogies behind the skirts, of which the wheels, the boxes and the hoses show, and what hangs between them."""
    for middle in MIDDLES:
        with t.moved(middle):
            for u in (-HALF, HALF):
                t.wheels(u, R, DARK, 0, TREAD, TREAD, sides=52, boss=0.2, thick=0.075)
                t.box((u - 0.5, u + 0.5), (-0.6, 0.6), (0.24, 1.0), DARK, 0.05)
                with t.both_sides():
                    ring = [(0.13, 0.42), (0.16, 0.42), (0.16, 0.24), (0.13, 0.22)]
                    t.turned((u, 0.68, R), (u, 9, R), ring, FRAME, 32, caps=False)
            t.box((-0.35, 0.35), (-1.1, 1.1), (0.45, 0.95), FRAME, 0.03)
            shape = rounded(
                [(-2.0, 0.72), (-1.75, 0.95), (-0.75, 0.95), (-0.45, 0.72), (0.45, 0.72), (0.75, 0.95), (1.75, 0.95), (2.0, 0.72), (1.75, 0.68), (0.8, 0.68), (0.5, 0.4), (-0.5, 0.4), (-0.8, 0.68), (-1.75, 0.68)],
                0.05, 3,
            )  # fmt: skip
            with t.both_sides():
                bogie_side(t, shape, (1.0, 1.12), FRAME)
                for u in (-HALF, HALF):
                    axlebox(t, u, R, (0.92, 1.16), 0.34, 0.36, FRAME, round_=True)
                    for v in (-0.3, 0.3):
                        coil_spring(t, (u + v, 1.06, R - 0.05), 0.26, 0.075, 4, 0.018, DARK)
                    way = 1 if u > 0 else -1
                    t.box(
                        (u - way * 0.82, u - way * 0.68),
                        (0.72, 0.84),
                        (0.3, 0.75),
                        FRAME.shaded(0.8),
                        0.02,
                    )
                    loop = [
                        (u - way * 0.5, 1.16, 0.7),
                        (u - way * 0.55, 1.22, 0.42),
                        (u - way * 0.72, 1.22, 0.3),
                        (u - way * 0.88, 1.2, 0.42),
                        (u - way * 0.9, 1.14, 0.7),
                    ]
                    t.pipe(loop, 0.018, RUBBER, 8, 0.1)
                damper(t, (0.55, 1.18, 0.55), (1.35, 1.2, 0.8), 0.045, DARK)
                damper(t, (-1.45, 1.2, 0.5), (-0.6, 1.2, 0.5), 0.05, DARK)
    for middle in MIDDLES:
        way = 1 if middle > 0 else -1
        sand_pipe(t, middle + way * HALF, 1.0, R, way)
        sand_pipe(t, middle - way * HALF, 1.0, R, -way)
    t.box((-2.4, 2.4), (-1.28, 1.28), (0.26, 0.6), DARK, 0.03)
    with t.both_sides():
        for x in (-1.6, -0.5, 0.6, 1.7):
            t.box((x - 0.4, x + 0.4), (1.27, 1.3), (0.3, 0.56), FRAME, 0.01)
    t.box((-8.4, 8.4), (-1.3, 1.3), (1.0, 1.3), DARK)


def engine() -> Train:
    """101 012, her rear pantograph up."""
    t = Train()
    for turn in (0.0, 180.0):
        with t.moved(turn=turn):
            cab(t)
            ends(t)
    walls(t)
    roof(t)
    bogies(t)
    t.grime(0.16, 0.9)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_db101", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
