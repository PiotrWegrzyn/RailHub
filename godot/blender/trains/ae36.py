"""The Swiss Federal Railways' Ae 3/6 II No. 10439 of 1921, a rod-driven electric in brown: three coupled axles moved by two
motors through a yoke of rods, with a truck of two axles behind and one axle ahead.

Where everything stands is the old game's drawing's (`Ae36` in `trains.py`), measured off photographs of her and stretched to
her true 14.09 m. The same photographs, her right side at Duedingen above all, gave what that drawing left out: the rivets
and the sashes with their bars, the louvres in the body's own paint, the yoke's shape with the oil boxes on its pins, the
steps, the sand boxes, the pantographs on their spools and what can be seen of the cabs. The machine room behind the windows
is a guess after others of her years. x is forward, y to her left and z up from the rails.
"""

import math
import sys
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import (
    FORGED,
    RUBBER,
    WINDOW,
    axlebox,
    brakes,
    sand_pipe,
    wiper,
)
from train_kit import (
    BRASS,
    IRON,
    REST,
    Outline,
    Paint,
    Point,
    Train,
    arc,
    around,
    curved,
    half_round,
    rect,
    rounded,
    spaced,
)
from train_parts import cup, dial, heads, leaf_spring, nut, only_afar, screw_coupling, side

BROWN = Paint((152, 88, 69))
EDGE = BROWN.shaded(1.16)
"""Beads and frames, whose rounded edges are worn pale."""
SHADE = BROWN.shaded(0.72)
RIVET = BROWN.shaded(1.22)
SLOT = Paint((44, 26, 22), "matte")
BLACK = Paint((46, 46, 49))
PITCH = Paint((38, 38, 40), "matte")
WORN = Paint((128, 130, 132), "iron")
"""Black iron that boots and hands have polished."""
ROOF = Paint((82, 80, 78), "matte")
BOARD = Paint((86, 70, 62), "matte")
HUMP = Paint((112, 112, 112), "matte")
WHEEL = Paint((56, 54, 52))
TYRE = Paint((172, 168, 160))
TREAD = Paint((146, 143, 140), "iron")
ROD = Paint((124, 126, 118))
MILLED = Paint((58, 58, 56))
HEAD = Paint((122, 124, 120), "iron")
WEIGHT = Paint((50, 50, 50))
PLATE = Paint((30, 29, 30), "gloss")
DIGITS = Paint((206, 172, 108))
MARK = Paint((214, 178, 88))
SASH = Paint((176, 122, 104))
BAR = Paint((206, 204, 196))
ROOM = Paint((120, 124, 118))
MACHINE = Paint((70, 74, 74))
PAN = Paint((74, 75, 78))
SPOOL = Paint((44, 42, 44), "gloss")
BELL = Paint((58, 92, 76), "gloss")
COPPER = Paint((196, 62, 48))
LENS = Paint((250, 240, 208), "glass")

W, CAB, NOSE = 1.354, 1.310, 0.965
"""How far out the machine room's sides stand, the cabs' and the corners of their fronts."""
BACK, FRONT = -5.144, 4.977
DECK, EAVE, BEAD = 1.505, 3.42, 2.556
ENDS = ((-1, 5.144, 5.906), (1, 4.977, 5.843))
"""For each end which way it looks, where its cab begins and where its side turns in."""
FACE = 6.4
GLASS, VENTS = (2.652, 3.272), (1.822, 2.474)
WINDOWS = ((-4.586, -3.928), (-3.009, -2.360), (-0.486, 0.169), (1.675, 2.347), (3.609, 4.280))
LOUVRES = ((-4.650, -3.840), (-3.085, -2.269), (3.523, 4.364))
FLAP = ((-1.66, -1.316), (2.70, 2.985))
JOINTS = (-1.870, -1.083, 0.934, 2.974)
RIBS = (-3.988, -2.941, -1.983, -1.066, -0.498, 2.382, 2.980, 3.968)
DRIVERS = (-1.376, 0.997, 3.400)
CARRIED = (-5.284, -3.210, 5.304)
SHAFTS = (-0.189, 2.198)
R, SMALL, HIGH = 0.805, 0.475, 0.985
OFF = {-1: (-0.245, 0.18), 1: (0.18, 0.245)}
"""Where the crank pins stand from their shafts' middles on the right and on the left."""
WALK = (0.77, 0.986)
PANS = (4.554, -4.660)
BEAM = 6.428


def arch(y: float) -> float:
    """How high the roof is so far out."""
    return 3.622 + 0.245 * (1.0 - (y / 1.375) ** 2)


def opening(
    u: tuple[float, float], v: tuple[float, float], low: float = 0.07, high: float = 0.07
) -> Outline:
    """An oblong with round corners, one radius at its foot and one at its head."""
    corners = [(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])]
    return rounded(corners, [low, low, high, high], 4)


def grown(
    u: tuple[float, float], v: tuple[float, float], by: float
) -> tuple[tuple[float, float], tuple[float, float]]:
    return (u[0] - by, u[1] + by), (v[0] - by, v[1] + by)


def bent_sheet(
    t: Train,
    x: tuple[float, float],
    line: Sequence[tuple[float, float]],
    paint: Paint,
    thick: float = 0.02,
    inside: Paint | None = None,
) -> None:
    """A sheet from one place along to another, bent along a line (y, z) across the engine that runs from her right to her
    left."""
    outs = []
    for i in range(len(line)):
        p, q = Vector(line[max(0, i - 1)]), Vector(line[min(len(line) - 1, i + 1)])
        way = (q - p).normalized()
        outs.append(Vector((-way.y, way.x)))
    outer = [Vector(p) for p in line]
    inner = [p - n * thick for p, n in zip(outer, outs, strict=True)]
    for i in range(len(line) - 1):
        out = outs[i] + outs[i + 1]
        for row, way, look in ((outer, 1, paint), (inner, -1, inside or paint)):
            corners = [
                (a, *row[k]) for a, k in ((x[0], i), (x[1], i), (x[1], i + 1), (x[0], i + 1))
            ]
            t.face(corners, look, (0, way * out.x, way * out.y))
        for a, way in ((x[0], -1), (x[1], 1)):
            t.face(
                [(a, *outer[i]), (a, *outer[i + 1]), (a, *inner[i + 1]), (a, *inner[i])],
                paint,
                (way, 0, 0),
            )
    for i in (0, -1):
        p, q = outer[i], inner[i]
        way = Vector(line[i]) - Vector(line[1 if i == 0 else -2])
        t.face([(x[0], *p), (x[1], *p), (x[1], *q), (x[0], *q)], paint, (0, way.x, way.y))


def _shoulder(s: int) -> list[tuple[float, float]]:
    """How the machine room's side rounds over to the roof, from the eave up on her left and down to it on her right."""
    top = arch(1.008)
    return [
        (s * (1.008 + 0.346 * math.cos(a)), EAVE + (top - EAVE) * math.sin(a))
        for a in (math.pi / 2 * k / 7 for k in range(8))
    ]


# The machine room


def _pane(t: Train, u: tuple[float, float], slid: bool) -> None:
    """A window of the machine room: a sash in a moulded frame, three bars across the glass, and in the outer ones the half
    that slides open."""
    a, b = u
    low, high = GLASS
    loop, y = opening(u, GLASS), W - 0.03
    inner = opening(*grown(u, GLASS, -0.026), 0.05, 0.05)
    t.sheet("side", loop, (y - 0.014, y + 0.006), SASH, [inner])
    t.sheet("side", inner, (y - 0.006, y - 0.002), WINDOW)
    with t.fine():
        t.moulding("left", W, loop, half_round(0.024, 0.011), EDGE)
        for k in range(3):
            z = low + 0.12 + 0.1 * k
            t.tube((a + 0.015, y + 0.016, z), (b - 0.015, y + 0.016, z), 0.007, BAR, 6)
        if slid:
            m = (a + b) / 2
            t.box(
                (m - 0.018, m + 0.018),
                (y - 0.004, y + 0.013),
                (low + 0.02, high - 0.02),
                BAR,
                0.003,
            )
            t.box((a + 0.03, m), (y - 0.024, y - 0.02), (low + 0.02, low + 0.05), BAR)
        t.box((a - 0.03, b + 0.03), (W - 0.01, W + 0.024), (low - 0.042, low - 0.022), EDGE, 0.005)


def _louvre(t: Train, u: tuple[float, float]) -> None:
    """The slats the motors' cooling air goes in by, pressed out of a panel with round upper corners."""
    inner = opening(u, VENTS, 0.012, 0.06)
    n, (low, high) = 17, VENTS
    t.sheet("side", inner, (W - 0.004, W + 0.0008), BROWN.towards(SLOT, 0.42))
    with t.fine():
        t.sheet("side", inner, (W - 0.003, W + 0.0018), SLOT)
        outer = opening(*grown(u, VENTS, 0.026), 0.03, 0.085)
        t.sheet("side", outer, (W, W + 0.017), EDGE.shaded(0.94), [inner])
        step = (high - low) / n
        for k in range(n):
            z = low + step * k
            by = max(0.0, 0.05 - (high - z - step)) if k > n - 3 else 0.0
            a, b = u[0] + by, u[1] - by
            foot, brow = (W + 0.0085, z + 0.05 * step), (W + 0.004, z + 0.6 * step)
            t.face(
                [(a, *foot), (b, *foot), (b, *brow), (a, *brow)], BROWN.shaded(1.06), (0, 1, 0.4)
            )


def _strip(t: Train, x: float, y: float, low: float, high: float, wide: float = 0.038) -> None:
    """A strap over the joint of two plates, with a row of rivets down either side of it."""
    with t.fine():
        t.box((x - wide, x + wide), (y - 0.002, y + 0.006), (low, high), BROWN.shaded(0.96), 0.003)
        for u in (x - 0.72 * wide, x + 0.72 * wide):
            heads(
                t,
                spaced((u, y + 0.006, low + 0.05), (u, y + 0.006, high - 0.05), 0.155),
                (0, 1, 0),
                RIVET,
                0.0115,
            )


def machine_room(t: Train) -> None:
    """Her sides between the cabs, with everything in them and the shoulders that round over to the roof."""
    for s in (1, -1):
        holes = [opening(u, GLASS) for u in WINDOWS]
        if s < 0:
            holes.append(opening(*FLAP, 0.05, 0.05))
        with side(t, s):
            t.sheet("side", rect(BACK, FRONT, DECK, EAVE), (W - 0.02, W), BROWN, holes, edge=SHADE)
            t.sheet("side", rect(BACK, FRONT, DECK, EAVE), (W - 0.052, W - 0.046), ROOM, holes)
            for k, u in enumerate(WINDOWS):
                _pane(t, u, k in (0, 4))
            for u in LOUVRES:
                _louvre(t, u)
            for x in JOINTS:
                _strip(t, x, W, DECK + 0.05, EAVE - 0.01)
            for x in (BACK + 0.04, FRONT - 0.04):
                _strip(t, x, W, DECK, EAVE - 0.01, 0.04)
            with t.fine():
                t.moulding(
                    "left",
                    W,
                    [(BACK, BEAD), (FRONT, BEAD)],
                    half_round(0.022, 0.009),
                    EDGE,
                    closed=False,
                )
                t.moulding(
                    "left",
                    W,
                    [(BACK, EAVE - 0.012), (FRONT, EAVE - 0.012)],
                    half_round(0.026, 0.01),
                    EDGE,
                    closed=False,
                )
                t.box(
                    (BACK, FRONT),
                    (W - 0.004, W + 0.01),
                    (DECK - 0.012, DECK + 0.05),
                    BROWN.shaded(0.94),
                    0.003,
                )
                heads(
                    t,
                    spaced(
                        (BACK + 0.06, W + 0.01, DECK + 0.02),
                        (FRONT - 0.06, W + 0.01, DECK + 0.02),
                        0.262,
                    ),
                    (0, 1, 0),
                    WORN,
                    0.014,
                )
                for x in (-4.95, -3.75, -3.23, -2.12, 3.38, 4.52):
                    for z in (1.75, 1.83, 2.26, 2.34, 2.72, 2.80, 3.16, 3.24):
                        heads(t, [(x, W, z)], (0, 1, 0), RIVET, 0.0105)
            if s < 0:
                _flap(t)
            line = _shoulder(1)
            bent_sheet(t, (BACK, FRONT), line[::-1], BROWN, 0.02, ROOM)
            with t.fine():
                for x in (*RIBS, BACK + 0.03, FRONT - 0.03):
                    outer = [
                        (y + 0.006 * math.cos(a), z + 0.006 * math.sin(a))
                        for (y, z), a in zip(
                            line, (math.pi / 2 * k / 7 for k in range(8)), strict=True
                        )
                    ]
                    bent_sheet(t, (x - 0.03, x + 0.03), outer[::-1], EDGE.shaded(0.97), 0.007)
                    for k in (0, 2, 4, 6):
                        a = math.pi / 2 * (k + 0.5) / 7
                        y, z = (
                            1.008 + 0.352 * math.cos(a),
                            EAVE + (arch(1.008) - EAVE + 0.006) * math.sin(a),
                        )
                        for u in (x - 0.018, x + 0.018):
                            heads(t, [(u, y, z)], (0, math.cos(a), math.sin(a)), RIVET, 0.0095)
    for x, way in ((BACK, -1), (FRONT, 1)):
        y1 = CAB - 0.02
        for s in (1, -1):
            step = [
                (s * y1, DECK),
                (s * W, DECK),
                *[(y, z) for y, z in _shoulder(s)],
                (s * 1.008, 3.55),
                (s * y1, 3.3),
            ]
            t.sheet("front", step, (x - 0.004, x + 0.004), SHADE)


def _flap(t: Train) -> None:
    """The small shutter between the joints on her right side, standing in a raised frame of its own."""
    u, v = FLAP
    y = W - 0.012
    with t.fine():
        t.sheet(
            "side",
            opening(*grown(u, v, 0.055), 0.08, 0.08),
            (W, W + 0.007),
            BROWN.shaded(0.98),
            [opening(*grown(u, v, 0.018), 0.05, 0.05)],
            bevel=0.003,
        )
        t.moulding(
            "left",
            W + 0.007,
            opening(*grown(u, v, 0.012), 0.05, 0.05),
            half_round(0.03, 0.016),
            EDGE,
        )
        t.box((u[0] + 0.05, u[1] - 0.05), (y, W + 0.012), (v[0] + 0.012, v[0] + 0.03), WORN, 0.004)
    t.sheet("side", opening(u, v, 0.05, 0.05), (y - 0.012, y), SHADE)
    t.sheet("side", opening(*grown(u, v, -0.05), 0.03, 0.03), (y, y + 0.004), Paint((70, 44, 36)))


def works_inside(t: Train) -> None:
    """What stands in the machine room, as far as it shows through the windows: the transformer in its tank between two
    gangways, the blowers over the motors, the switchgear behind bars and the pipes along the walls."""
    t.box((BACK, FRONT), (-W + 0.06, W - 0.06), (DECK - 0.06, DECK), MACHINE.shaded(0.8))
    t.box((-0.75, 1.55), (-0.62, 0.62), (DECK, 3.15), MACHINE, 0.04)
    for k in range(9):
        x = -0.62 + 0.255 * k
        for s in (-1, 1):
            t.box(
                (x - 0.03, x + 0.03),
                tuple(sorted((s * 0.62, s * 0.72))),
                (1.7, 3.0),
                MACHINE.shaded(0.85),
                0.01,
            )
    for x in (-3.2, 3.0):
        t.turned(
            (x - 0.55, 0, 2.35),
            (9, 0, 2.35),
            [(0.0, 0.0), (0.0, 0.62), (0.08, 0.68), (1.0, 0.68), (1.08, 0.6), (1.08, 0.0)],
            MACHINE.shaded(1.15),
            28,
            caps=False,
        )
        t.box((x - 0.5, x + 0.5), (-0.55, 0.55), (DECK, 1.95), MACHINE.shaded(0.75), 0.02)
    for x, wide, tall in ((-4.35, 0.42, 3.05), (-1.6, 0.34, 2.9), (4.25, 0.36, 3.0)):
        t.box((x - wide / 2, x + wide / 2), (-0.75, 0.75), (DECK, tall), MACHINE.shaded(0.7), 0.015)
        with t.fine():
            for k in range(6):
                y = -0.6 + 0.24 * k
                t.box(
                    (x - wide / 2 - 0.03, x + wide / 2 + 0.03),
                    (y - 0.05, y + 0.05),
                    (2.55, 2.95),
                    ROOM.shaded(0.7),
                    0.01,
                )
    with t.fine():
        for y, z, r, paint in (
            (0.98, 3.3, 0.035, COPPER.shaded(0.7)),
            (0.86, 3.34, 0.03, BELL),
            (-0.98, 3.3, 0.04, ROOM),
            (-0.84, 3.34, 0.025, BRASS),
        ):
            t.tube((BACK + 0.1, y, z), (FRONT - 0.1, y, z), r, paint, 8)


# The cabs


def _front_line(n: int = 9) -> list[tuple[float, float]]:
    return [(NOSE - 2 * NOSE * k / n, arch(NOSE - 2 * NOSE * k / n) - 0.03) for k in range(n + 1)]


def _lamp(t: Train, x: float, y: float, z: float, r: float, long: float = 0.2) -> None:
    """A lamp on a cab's front: a black drum with a bail to carry it by, a bright rim, its dish and a clear glass."""
    at, way = Vector((x, y, z)), Vector((1, 0, 0))
    t.turned(
        at,
        at + way,
        [(0.0, 0.0), (0.0, 0.7 * r), (0.05, 0.92 * r), (long - 0.02, r), (long - 0.02, 0.0)],
        BLACK,
        24,
        caps=False,
    )
    tip = at + way * (long - 0.02)
    t.turned(
        tip,
        tip + way,
        [(0.0, 1.06 * r), (0.022, 1.06 * r), (0.028, 0.98 * r), (0.02, 0.86 * r), (0.0, 0.84 * r)],
        WORN,
        24,
        caps=False,
    )
    t.turned(
        tip,
        tip + way,
        [(-0.045, 0.0), (-0.03, 0.42 * r), (0.008, 0.88 * r)],
        Paint((226, 222, 204), "polish"),
        20,
        caps=False,
    )
    t.turned(
        tip, tip + way, [(0.008, 0.88 * r), (0.016, 0.5 * r), (0.019, 0.0)], LENS, 20, caps=False
    )
    with t.fine():
        top = [
            (x + 0.03, y - 0.5 * r, z + 0.86 * r),
            (x + 0.03, y - 0.3 * r, z + 1.36 * r),
            (x + 0.03, y + 0.3 * r, z + 1.36 * r),
            (x + 0.03, y + 0.5 * r, z + 0.86 * r),
        ]
        t.pipe(top, 0.007, BLACK, 6)
        t.turned(
            tip + way * -0.01,
            tip + way,
            [(-0.004, 0.022), (0.012, 0.016), (0.016, 0.0)],
            Paint((255, 250, 226)),
            10,
            caps=False,
        )
        t.box(
            (x - 0.002, x + 0.05),
            (y - 0.05, y + 0.05),
            (z - 1.12 * r - 0.03, z - 0.8 * r),
            BLACK,
            0.004,
        )


def _front(t: Train) -> None:
    """A cab's flat front: two big windows under sheet metal visors, the door between them with a window of its own, three lamps
    with a red one over the topmost, the number, a bent rail either side and the plate folded up against the door."""
    wall = [(-NOSE, DECK), (NOSE, DECK), *_front_line()]
    panes = [
        opening((s * 0.5975 - 0.264, s * 0.5975 + 0.264), (2.866, 3.521), 0.05, 0.07)
        for s in (1, -1)
    ]
    door = opening((-0.17, 0.17), (2.94, 3.58), 0.05, 0.07)
    x = FACE
    t.sheet("front", wall, (x - 0.02, x), BROWN, [*panes, door], edge=SHADE)
    t.sheet("front", wall, (x - 0.05, x - 0.044), ROOM, [*panes, door])
    for s, loop in zip((1, -1), panes, strict=True):
        inner = opening((s * 0.5975 - 0.238, s * 0.5975 + 0.238), (2.892, 3.495), 0.035, 0.05)
        t.sheet("front", loop, (x - 0.036, x - 0.014), SASH, [inner])
        t.sheet("front", inner, (x - 0.03, x - 0.026), WINDOW)
        _visor(t, s * 0.5975)
        with t.fine():
            t.moulding("front", x, loop, half_round(0.024, 0.011), EDGE)
            wiper(
                t,
                (x + 0.004, s * 0.5975 + 0.05, 3.52),
                (x + 0.012, s * 0.5975 - 0.04, 3.14),
                (1, 0, 0),
                PITCH,
            )
    inner = opening((-0.145, 0.145), (2.965, 3.555), 0.035, 0.05)
    t.sheet("front", door, (x - 0.036, x - 0.014), SASH, [inner])
    t.sheet("front", inner, (x - 0.03, x - 0.026), WINDOW)
    with t.fine():
        t.moulding("front", x, door, half_round(0.022, 0.011), EDGE)
        leaf = opening((-0.262, 0.262), (1.9, 3.7), 0.02, 0.1)
        t.moulding("front", x, leaf, half_round(0.03, 0.013), EDGE)
        t.moulding(
            "front",
            x,
            opening((-0.228, 0.228), (1.94, 3.665), 0.02, 0.08),
            half_round(0.01, -0.004),
            SHADE,
        )
        for s in (1, -1):
            line = [(s * 0.29, BEAD), (s * (NOSE - 0.002), BEAD)]
            t.moulding("front", x, line, half_round(0.022, 0.009), EDGE, closed=False)
            heads(
                t,
                spaced((x, s * 0.93, DECK + 0.08), (x, s * 0.93, 3.62), 0.16),
                (1, 0, 0),
                RIVET,
                0.0115,
            )
            heads(
                t,
                spaced((x, s * 0.31, DECK + 0.03), (x, s * 0.9, DECK + 0.03), 0.15),
                (1, 0, 0),
                RIVET,
                0.0115,
            )
            for z in (2.1, 2.9, 3.4):
                t.tube((x + 0.012, -0.275, z - 0.05), (x + 0.012, -0.275, z + 0.05), 0.013, EDGE, 8)
        t.box(
            (x, x + 0.007),
            (-NOSE + 0.004, NOSE - 0.004),
            (DECK - 0.012, DECK + 0.045),
            BROWN.shaded(0.94),
            0.003,
        )
    _lamp(t, x, 0.0, 2.743, 0.135)
    for s in (1, -1):
        _lamp(t, x + 0.01, s * 0.742, 1.985, 0.135, 0.21)
    at = Vector((x, 0.0, 3.0))
    t.turned(
        at,
        at + Vector((1, 0, 0)),
        [
            (0.0, 0.0),
            (0.0, 0.09),
            (0.13, 0.095),
            (0.17, 0.1),
            (0.17, 0.085),
            (0.12, 0.08),
            (0.12, 0.0),
        ],
        PITCH,
        18,
        caps=False,
    )
    with t.fine():
        t.turned(
            at + Vector((0.12, 0, 0)),
            at + Vector((1, 0, 0)),
            [(0.002, 0.08), (0.018, 0.05), (0.024, 0.0)],
            Paint((150, 34, 26), "glass"),
            16,
            caps=False,
        )
        t.sheet(
            "front",
            opening((-0.215, 0.215), (2.186, 2.378), 0.02, 0.02),
            (x, x + 0.008),
            DIGITS,
            [rect(-0.201, 0.201, 2.2, 2.364)],
        )
        t.sheet("front", rect(-0.203, 0.203, 2.198, 2.366), (x, x + 0.004), PLATE)
        t.lettering(
            "10439", "front", x + 0.005, (0.0, 2.282), 0.118, Paint((232, 226, 206)), "narrow", 0.35
        )
        for s in (1, -1):
            rail = [
                (x, s * 0.31, 2.55),
                (x + 0.075, s * 0.33, 2.545),
                (x + 0.085, s * 0.42, 2.5),
                (x + 0.085, s * 0.43, 2.18),
                (x + 0.075, s * 0.335, 2.03),
                (x, s * 0.33, 2.0),
            ]
            t.pipe(rail, 0.0135, PITCH, 8, 0.05)
            for y, z in ((s * 0.31, 2.55), (s * 0.33, 2.0)):
                t.turned(
                    (x, y, z),
                    (9, y, z),
                    [(0.0, 0.032), (0.006, 0.03), (0.012, 0.0)],
                    PITCH,
                    10,
                    caps=False,
                )
            flex = curved(
                [
                    (x + 0.06, s * 0.6, 1.98),
                    (x + 0.05, s * 0.52, 2.12),
                    (x + 0.02, s * 0.5, 2.32),
                    (x + 0.006, s * 0.55, 2.47),
                ],
                4,
            )
            t.pipe(flex, 0.008, Paint((178, 150, 104)), 6, 0)
            t.box((x, x + 0.03), (s * 0.55 - 0.035, s * 0.55 + 0.035), (2.45, 2.52), SHADE, 0.006)
        flex = curved(
            [
                (x + 0.06, 0.1, 2.68),
                (x + 0.03, 0.2, 2.62),
                (x + 0.012, 0.24, 2.5),
                (x + 0.006, 0.34, 2.44),
            ],
            4,
        )
        t.pipe(flex, 0.008, Paint((178, 150, 104)), 6, 0)
    _crossing_plate(t)


def _visor(t: Train, y: float) -> None:
    """The sheet metal hood that keeps rain and sun off a front window."""
    a, b, x = y - 0.315, y + 0.315, FACE
    root, lip, foot = (x, 3.672), (x + 0.165, 3.585), 3.53
    t.face(
        [(root[0], a, root[1]), (lip[0], a, lip[1]), (lip[0], b, lip[1]), (root[0], b, root[1])],
        BROWN,
        (0.4, 0, 1),
    )
    t.face(
        [
            (root[0], a, root[1] - 0.014),
            (lip[0], a, lip[1] - 0.014),
            (lip[0], b, lip[1] - 0.014),
            (root[0], b, root[1] - 0.014),
        ],
        SHADE,
        (-0.4, 0, -1),
    )
    t.box((lip[0] - 0.012, lip[0]), (a, b), (foot, lip[1]), BROWN.shaded(0.94), 0.003)
    for at in (a, b):
        shape = [root, lip, (lip[0], foot), (x, 3.38)]
        t.sheet("side", shape, (at - 0.006, at + 0.006), BROWN.shaded(0.94))


def _crossing_plate(t: Train) -> None:
    """The plate that is let down to cross over to the next engine, folded up before the door on two straps."""
    x = BEAM
    t.sheet("front", rect(-0.31, 0.31, 1.04, 1.47), (x, x + 0.02), PITCH)
    top = opening((-0.31, 0.31), (1.485, 1.9), 0.0, 0.045)
    t.sheet("front", top, (FACE + 0.03, FACE + 0.05), PITCH)
    with t.fine():
        t.tube((x + 0.012, -0.31, 1.478), (x + 0.012, 0.31, 1.478), 0.016, BLACK, 10)
        for y in (-0.2, 0.2):
            t.box(
                (FACE + 0.05, FACE + 0.062),
                (y - 0.022, y + 0.022),
                (1.5, 1.82),
                WORN.shaded(0.8),
                0.004,
            )
            t.box(
                (x + 0.02, x + 0.03), (y - 0.022, y + 0.022), (1.24, 1.46), WORN.shaded(0.8), 0.004
            )
            for z in (1.56, 1.76):
                nut(t, (FACE + 0.062, y, z), (1, 0, 0), BLACK, 0.014)
        heads(
            t,
            spaced((x + 0.02, -0.27, 1.08), (x + 0.02, 0.27, 1.08), 0.09),
            (1, 0, 0),
            BLACK,
            0.011,
        )
        ring = [(FACE + 0.05, y, z) for y, z in opening((-0.29, 0.29), (1.5, 1.88), 0.0, 0.04)]
        t.pipe(ring, 0.006, BLACK, 5, 0, True)


def _corner(t: Train, corner: float) -> None:
    """The part of a cab's side that turns in towards the front, with a window in it, on her left."""
    dx, dy = FACE - corner, NOSE - CAB
    long = math.hypot(dx, dy)
    top = [(long * k / 4, arch(CAB + dy * k / 4) - 0.03) for k in range(4, -1, -1)]
    pane, inner = (
        opening((0.155, 0.505), (2.866, 3.521), 0.05, 0.06),
        opening((0.18, 0.48), (2.892, 3.495), 0.035, 0.045),
    )
    with t.moved(corner, CAB, 0.0, math.degrees(math.atan2(dy, dx))):
        t.sheet("side", [(0.0, DECK), (long, DECK), *top], (-0.02, 0.0), BROWN, [pane], edge=SHADE)
        t.sheet(
            "side",
            [(0.03, DECK), (long - 0.03, DECK), (long - 0.03, 3.6), (0.03, 3.6)],
            (-0.05, -0.044),
            ROOM,
            [pane],
        )
        t.sheet("side", pane, (-0.036, -0.014), SASH, [inner])
        t.sheet("side", inner, (-0.03, -0.026), WINDOW)
        with t.fine():
            t.moulding("left", 0.0, pane, half_round(0.022, 0.011), EDGE)
            t.moulding(
                "left",
                0.0,
                [(0.0, BEAD), (long, BEAD)],
                half_round(0.022, 0.009),
                EDGE,
                closed=False,
            )
            t.box(
                (0.0, long),
                (-0.002, 0.007),
                (DECK - 0.012, DECK + 0.045),
                BROWN.shaded(0.94),
                0.003,
            )
            for u in (0.03, long - 0.03):
                heads(
                    t, spaced((u, 0.0, DECK + 0.08), (u, 0.0, 3.6), 0.16), (0, 1, 0), RIVET, 0.0115
                )
            t.box((0.12, 0.54), (-0.004, 0.02), (2.826, 2.846), EDGE, 0.004)


def _door_side(t: Train, back: float, corner: float) -> None:
    """The straight part of a cab's side with the door in it, between two long black rails, on her left."""
    m = back + 0.367
    pane, inner = (
        opening((m - 0.204, m + 0.204), (2.664, 3.478), 0.03, 0.075),
        opening((m - 0.18, m + 0.18), (2.7, 3.454), 0.02, 0.055),
    )
    wall = [(back, DECK), (corner, DECK), (corner, arch(CAB) - 0.03), (back, arch(CAB) - 0.03)]
    y = CAB
    t.sheet("side", wall, (y - 0.02, y), BROWN, [pane], edge=SHADE)
    t.sheet(
        "side",
        [(back, DECK), (corner, DECK), (corner, 3.58), (back, 3.58)],
        (y - 0.05, y - 0.044),
        ROOM,
        [pane],
    )
    t.sheet("side", pane, (y - 0.036, y - 0.014), SASH, [inner])
    t.sheet("side", inner, (y - 0.03, y - 0.026), WINDOW)
    with t.fine():
        t.moulding("left", y, pane, half_round(0.022, 0.011), EDGE)
        t.moulding(
            "left",
            y,
            opening((m - 0.262, m + 0.262), (1.62, 3.55), 0.02, 0.1),
            half_round(0.034, 0.012),
            EDGE.shaded(0.97),
        )
        t.moulding(
            "left",
            y,
            opening((m - 0.225, m + 0.225), (1.68, 3.515), 0.02, 0.08),
            half_round(0.01, -0.004),
            SHADE,
        )
        t.moulding(
            "left",
            y,
            [(corner - 0.1, DECK), (corner - 0.1, 3.57)],
            half_round(0.03, 0.012),
            EDGE.shaded(0.95),
            closed=False,
        )
        t.moulding(
            "left",
            y,
            [(corner - 0.1, BEAD), (corner, BEAD)],
            half_round(0.022, 0.009),
            EDGE,
            closed=False,
        )
        t.box(
            (back, corner),
            (y - 0.002, y + 0.008),
            (DECK - 0.012, DECK + 0.04),
            BROWN.shaded(0.94),
            0.003,
        )
        for u in (back + 0.035, corner - 0.045):
            heads(t, spaced((u, y, DECK + 0.08), (u, y, 3.56), 0.155), (0, 1, 0), RIVET, 0.0115)
        t.box((m - 0.215, m + 0.215), (y - 0.002, y + 0.04), (1.625, 1.645), WORN, 0.004)
        t.box((m + 0.09, m + 0.13), (y - 0.002, y + 0.008), (2.5, 2.6), BRASS, 0.004)
        t.pipe(
            [(m + 0.11, y, 2.555), (m + 0.11, y + 0.045, 2.555), (m + 0.2, y + 0.045, 2.55)],
            0.009,
            BRASS,
            8,
            0.02,
        )
        t.box((m - 0.2, m + 0.2), (y - 0.022, y - 0.01), (2.7, 2.735), BAR, 0.003)
        for u in (m - 0.325, m + 0.325):
            rail = [
                (u, y, 3.0),
                (u, y + 0.075, 2.985),
                (u, y + 0.075, 1.5),
                (u, 1.37, 1.35),
                (u, 1.37, 0.36),
            ]
            t.pipe(rail, 0.0145, PITCH, 8, 0.05)
            for z in (3.0,):
                t.turned(
                    (u, y, z),
                    (u, 9, z),
                    [(0.0, 0.034), (0.006, 0.032), (0.014, 0.0)],
                    PITCH,
                    10,
                    caps=False,
                )
            t.box((u - 0.012, u + 0.012), (y, y + 0.076), (1.56, 1.59), PITCH, 0.003)


def _steps(t: Train, m: float) -> None:
    """The steps under a cab's door, each a strap bent into a bracket with its tread worn bright, on her left."""
    for z in (0.345, 0.7, 1.06):
        t.box((m - 0.245, m + 0.245), (1.15, 1.385), (z, z + 0.022), BLACK)
        with t.fine():
            t.box((m - 0.245, m + 0.245), (1.375, 1.394), (z - 0.004, z + 0.025), WORN, 0.004)
            for k in range(7):
                x = m - 0.195 + 0.065 * k
                t.box(
                    (x - 0.006, x + 0.006), (1.17, 1.37), (z + 0.022, z + 0.027), WORN.shaded(0.75)
                )
    for u in (m - 0.255, m + 0.255):
        t.box((u - 0.011, u + 0.011), (1.31, 1.36), (0.33, 1.44), PITCH, 0.003)
        with t.fine():
            t.bar([(u, 1.31, 0.36), (u, 0.98, 0.82)], 0.02, 0.012, PITCH)


def _inside(t: Train, back: float) -> None:
    """What the driver works with, behind the windows: the controller's drum with its wheel, the brake's stand, the dials
    over the front window's sill, a stool and the wall to the machine room."""
    t.box(
        (back, FACE - 0.05),
        (-CAB + 0.06, CAB - 0.06),
        (DECK - 0.03, DECK),
        Paint((92, 74, 58), "matte"),
    )
    door = opening((-0.98, -0.42), (DECK + 0.02, 3.35), 0.01, 0.05)
    t.sheet(
        "front",
        [(-1.24, DECK), (1.24, DECK), (1.24, 3.6), (-1.24, 3.6)],
        (back - 0.03, back),
        ROOM.shaded(0.96),
        [door],
    )
    t.sheet("front", door, (back - 0.05, back - 0.03), ROOM.shaded(0.72))
    desk = (FACE - 0.42, FACE - 0.06)
    for s in (1, -1):
        t.box(desk, tuple(sorted((s * 0.34, s * 0.9))), (2.5, 2.56), Paint((104, 72, 48)), 0.01)
        t.box(
            (desk[0] + 0.05, desk[1]),
            tuple(sorted((s * 0.36, s * 0.88))),
            (DECK, 2.5),
            ROOM.shaded(0.8),
            0.01,
        )
    at = Vector((FACE - 0.5, 0.62, DECK))
    t.turned(
        at,
        at + Vector((0, 0, 1)),
        [(0.0, 0.2), (0.95, 0.2), (1.0, 0.17), (1.02, 0.0)],
        MACHINE,
        20,
        caps=False,
    )
    with t.fine():
        top = at + Vector((0, 0, 1.02))
        t.tube(top, top + Vector((0, 0, 0.1)), 0.025, BRASS, 10)
        t.handwheel(top + Vector((0, 0, 0.1)), (0, 0, 1), 0.2, BRASS, 4)
        t.tube((FACE - 0.45, -0.6, DECK), (FACE - 0.45, -0.6, 2.6), 0.04, MACHINE, 10)
        t.handwheel((FACE - 0.45, -0.6, 2.62), (0, 0, 1), 0.17, IRON, 5)
        t.tube((FACE - 0.3, 0.34, 2.56), (FACE - 0.3, 0.34, 2.78), 0.03, BRASS, 10)
        t.pipe(
            [(FACE - 0.3, 0.34, 2.78), (FACE - 0.42, 0.34, 2.82), (FACE - 0.5, 0.36, 2.8)],
            0.012,
            BRASS,
            8,
        )
        for y in (0.62, -0.5):
            dial(t, (FACE - 0.12, y, 2.68), (-1, 0, 0.35), 0.075, BRASS, 30 + 40 * y, 9)
        for x in (back + 0.45,):
            t.tube((x, 0.55, DECK), (x, 0.55, 2.0), 0.03, IRON, 8)
            t.turned(
                (x, 0.55, 2.0),
                (x, 0.55, 9),
                [(0.0, 0.0), (0.0, 0.17), (0.04, 0.18), (0.06, 0.15), (0.065, 0.0)],
                Paint((86, 56, 40)),
                16,
                caps=False,
            )
        t.box((back, back + 0.12), (0.2, 1.1), (2.3, 3.3), MACHINE.shaded(1.2), 0.015)


def _deck(t: Train, back: float, corner: float) -> None:
    """The black plate a cab stands on, standing out all round it, with the engine's shed painted on its edge."""
    half = [(back, 1.385), (corner + 0.02, 1.385), (FACE + 0.1, 1.025)]
    shape = [*half, *[(x, -y) for x, y in reversed(half)]]
    t.sheet("top", shape, (1.43, DECK - 0.004), BLACK)
    with t.fine():
        for a, b in pairwise(half):
            for s in (1, -1):
                t.bar(
                    [(a[0], s * a[1], DECK - 0.004), (b[0], s * b[1], DECK - 0.004)],
                    0.02,
                    0.012,
                    WORN.shaded(0.8),
                )


def cab(t: Train, back: float, corner: float) -> None:
    _front(t)
    with t.both_sides():
        _corner(t, corner)
        _door_side(t, back, corner)
        _steps(t, back + 0.367)
    _inside(t, back)
    _deck(t, back, corner)
    _cab_roof(t, back, corner)
    _beam(t)


def _cab_roof(t: Train, back: float, corner: float) -> None:
    """The roof's end over a cab, standing out over its walls on every side, with a brown rim."""
    tip, edge = FACE + 0.136, 1.375
    ys = [0.0, 0.26, 0.51, WALK[0], NOSE + 0.045, 1.19, edge]
    far = lambda y: (
        tip
        if y <= NOSE + 0.045
        else tip + (corner + 0.02 - tip) * (y - NOSE - 0.045) / (edge - NOSE - 0.045)
    )
    with t.both_sides():
        for a, b in pairwise(ys):
            top = [
                (back, a, arch(a)),
                (far(a), a, arch(a)),
                (far(b), b, arch(b)),
                (back, b, arch(b)),
            ]
            t.face(top, ROOF, (0, 0, 1))
            t.face([(x, y, z - 0.05) for x, y, z in top], SHADE, (0, 0, -1))
        rim = [(back, edge), *[(far(y), y) for y in reversed(ys)]]
        for p, q in pairwise(rim):
            way = (abs(p[1] - q[1]) + 1e-6, abs(p[0] - q[0]) + (1e-6 if p[1] == edge else 0), 0)
            t.face(
                [
                    (*p, arch(p[1])),
                    (*q, arch(q[1])),
                    (*q, arch(q[1]) - 0.055),
                    (*p, arch(p[1]) - 0.055),
                ],
                SHADE,
                way,
            )
            with t.fine():
                t.pipe(
                    [(*p, arch(p[1]) - 0.006), (*q, arch(q[1]) - 0.006)],
                    0.01,
                    EDGE.shaded(0.8),
                    6,
                    0,
                )
    at = Vector((FACE - 0.09, 0.86, arch(0.86)))
    whistle = [
        (0.0, 0.036),
        (0.05, 0.036),
        (0.055, 0.026),
        (0.08, 0.026),
        (0.085, 0.05),
        (0.19, 0.05),
        (0.2, 0.036),
        (0.215, 0.018),
        (0.25, 0.018),
        (0.255, 0.0),
    ]
    t.turned(at, at + Vector((0, 0, 1)), whistle, BRASS, 16, caps=False)


# The ends


def _beam(t: Train) -> None:
    """The beam with its big buffers, the coupling, the hoses and the plates that clear the rails."""
    x = BEAM
    t.box((x - 0.2, x), (-1.195, 1.195), (0.72, 1.43), BLACK, 0.012)
    t.box((5.9, x - 0.1), (-0.62, 0.62), (0.75, 1.4), PITCH)
    with t.fine():
        for z in (0.79, 1.36):
            for s in (1, -1):
                heads(
                    t,
                    spaced((x, s * 0.4, z), (x, s * 1.12, z), 0.12),
                    (1, 0, 0),
                    BLACK.shaded(1.35),
                    0.014,
                )
    for s in (1, -1):
        at = Vector((x, s * 0.8, 1.087))
        t.box((x, x + 0.03), (s * 0.8 - 0.2, s * 0.8 + 0.2), (0.9, 1.275), BLACK, 0.012)
        stock = [
            (0.03, 0.15),
            (0.3, 0.135),
            (0.32, 0.145),
            (0.345, 0.145),
            (0.345, 0.09),
            (0.5, 0.088),
        ]
        t.turned(at, at + Vector((1, 0, 0)), stock, BLACK, 24, caps=False)
        dish = 0.028 if s > 0 else 0.008
        plate = [
            (0.5, 0.088),
            (0.51, 0.16),
            (0.53, 0.245),
            (0.55, 0.25),
            (0.562, 0.244),
            (0.562 + dish, 0.12),
            (0.562 + dish * 1.1, 0.0),
        ]
        t.turned(at, at + Vector((1, 0, 0)), plate, Paint((92, 92, 94), "iron"), 32, caps=False)
        with t.fine():
            for y, z in ((-0.16, -0.14), (0.16, -0.14), (-0.16, 0.14), (0.16, 0.14)):
                nut(t, at + Vector((0.03, y, z)), (1, 0, 0), BLACK, 0.02)
            ring = [(0.004 + 0.562 + dish * 0.6, 0.18), (0.004 + 0.562 + dish * 0.62, 0.165)]
            t.turned(at, at + Vector((1, 0, 0)), ring, WORN.shaded(0.62), 24, caps=False)
    screw_coupling(t, x, 0.95, 1, FORGED, WORN)
    with t.fine():
        t.sheet(
            "front",
            opening((-0.13, 0.13), (0.8, 1.02), 0.03, 0.03),
            (x, x + 0.014),
            BLACK.shaded(1.2),
        )
        for y, sag, r in (
            (0.4, 0.42, 0.026),
            (0.5, 0.5, 0.03),
            (-0.4, 0.42, 0.026),
            (-0.5, 0.5, 0.03),
        ):
            out = 1 if y > 0 else -1
            t.turned(
                (x, y, 0.98),
                (9, y, 0.98),
                [(0.0, 0.05), (0.02, 0.05), (0.024, 0.032), (0.1, 0.03), (0.1, 0.0)],
                BLACK,
                12,
                caps=False,
            )
            line = curved(
                [
                    (x + 0.09, y, 0.98),
                    (x + 0.2, y + out * 0.02, 0.9),
                    (x + 0.22, y + out * 0.05, 0.62),
                    (x + 0.13, y + out * 0.08, sag),
                    (x + 0.03, y + out * 0.07, sag + 0.05),
                ],
                4,
            )
            t.pipe(line, r, RUBBER, 9, 0)
            for a, b in ((line[0], line[2]), (line[-1], line[-3])):
                t.turned(a, b, [(0.0, 1.3 * r), (0.05, 1.3 * r)], FORGED, 10)
        for y in (0.24, -0.24):
            loop = curved(
                [
                    (x + 0.03, y, 1.3),
                    (x + 0.14, y * 1.02, 1.22),
                    (x + 0.12, y * 1.15, 0.95),
                    (x + 0.04, y * 1.5, 1.08),
                ],
                4,
            )
            t.pipe(loop, 0.017, RUBBER, 8, 0)
            t.box((x, x + 0.06), (y - 0.04, y + 0.04), (1.26, 1.35), BLACK, 0.008)
    guard = Paint((104, 108, 114), "iron")
    for s in (1, -1):
        blade = [(5.86, s * 1.27), (6.27, s * 1.27), (6.36, s * 1.2), (6.43, s * 0.86)]
        for p, q in pairwise(blade):
            way = (abs(q[1] - p[1]) + 0.01, s * abs(q[0] - p[0]) + s * 0.01, 0)
            low, high = 0.13, 0.52 if p[0] > 5.9 else 0.46
            corners = [(*p, low), (*q, low), (*q, high), (*p, high)]
            t.face(corners, guard, way)
            t.face(
                [(a - 0.014 * (way[0] > 0.1), b - s * 0.014, c) for a, b, c in corners],
                guard.shaded(0.7),
                (-way[0], -way[1], 0),
            )
        for u, y in ((5.98, 1.24), (6.33, 0.98)):
            t.box((u - 0.03, u + 0.03), (s * y - 0.012, s * y + 0.012), (0.4, 0.78), BLACK, 0.003)


# The running gear


def _wheels(t: Train) -> None:
    for x in DRIVERS:
        t.wheels(
            x, R, WHEEL, 16, TREAD, TYRE, spoke=(0.056, 0.044), boss=0.175, crank=0.304, angle=143.7, left=-90.0,
            weight=(84, 0.17), pin=0.13, sides=56, thick=0.07,
        )  # fmt: skip
        with t.fine(), t.both_sides():
            t.turned(
                (x, 0.8, R),
                (x, 9, R),
                [
                    (0.0, 0.11),
                    (0.052, 0.11),
                    (0.056, 0.1),
                    (0.056, 0.045),
                    (0.02, 0.04),
                    (0.02, 0.0),
                ],
                Paint((176, 168, 146), "iron"),
                24,
                caps=False,
            )
    for x in CARRIED:
        t.wheels(
            x, SMALL, WHEEL, 10, TREAD, TYRE, spoke=(0.05, 0.04), boss=0.115, sides=40, thick=0.055
        )


def _yoke(du: float, dv: float) -> tuple[Outline, list[Outline]]:
    """The outline of the yoke that joins the two shafts' pins to the middle wheel's, and what is cut out of it."""
    a, b, m = SHAFTS[0] + du, SHAFTS[1] + du, DRIVERS[1] + du
    top, low = HIGH + dv, R + dv
    outer = [
        *arc(a, top, 0.105, 100, 262, 8),
        (m - 0.42, low - 0.055),
        *arc(m - 0.265, low, 0.105, 205, 262, 4),
        (m - 0.14, low - 0.2),
        (m + 0.14, low - 0.2),
        *arc(m + 0.265, low, 0.105, 278, 335, 4),
        (m + 0.42, low - 0.055),
        *arc(b, top, 0.105, -82, 80, 8),
        (b - 0.1, top + 0.062),
        (a + 0.1, top + 0.062),
    ]
    slot = [
        (m - 0.115, low - 0.135),
        (m + 0.115, low - 0.135),
        (m + 0.115, top + 0.012),
        (m - 0.115, top + 0.012),
    ]
    left = [
        (a + 0.2, top - 0.018),
        (m - 0.3, low + 0.11),
        (m - 0.17, low + 0.1),
        (m - 0.165, top + 0.012),
        (a + 0.2, top + 0.012),
    ]
    right = [(2 * m - x, z) for x, z in left]
    right = [(b - 0.2 if abs(x - (2 * m - a - 0.2)) < 1e-6 else x, z) for x, z in right]
    return outer, [slot, left, right]


def _pin(t: Train, u: float, v: float, y: float, r: float) -> None:
    """The head of a crank pin in its eye: a cap held by a cross of four screws, and the oil box over it."""
    t.turned(
        (u, y, v),
        (u, 9, v),
        [(0.0, r), (0.03, r), (0.042, 0.86 * r), (0.046, 0.0)],
        HEAD,
        24,
        caps=False,
    )
    with t.fine():
        for p in around((u, y + 0.043, v), (0, 1, 0), 0.52 * r, 4, 45.0):
            nut(t, p, (0, 1, 0), HEAD.shaded(0.8), 0.013)
        t.turned(
            (u, y + 0.04, v),
            (u, 9, v),
            [(0.0, 0.2 * r), (0.018, 0.18 * r), (0.02, 0.0)],
            WORN,
            10,
            caps=False,
        )
        t.box(
            (u - 0.06, u + 0.06),
            (y - 0.045, y + 0.012),
            (v + 0.9 * r, v + 0.9 * r + 0.075),
            ROD,
            0.008,
        )
        t.box(
            (u - 0.066, u + 0.066),
            (y - 0.05, y + 0.017),
            (v + 0.9 * r + 0.07, v + 0.9 * r + 0.085),
            ROD.shaded(1.1),
            0.004,
        )


def _rods(t: Train) -> None:
    """On each side the motors' two shafts with their round weights, flat at the foot, the yoke between their pins, in whose
    slot the middle wheel's pin slides, and the rods from the yoke's corners to the outer wheels."""
    for s in (-1, 1):
        du, dv = OFF[s]
        with side(t, s):
            for x in SHAFTS:
                t.tube((x, 0.55, HIGH), (x, 0.86, HIGH), 0.13, FORGED, 20)
                rim = [*arc(x, HIGH, 0.66, -56, 236, 30)]
                t.sheet("side", rim, (0.835, 0.905), WEIGHT, bevel=0.012)
                t.turned(
                    (x, 0.905, HIGH),
                    (x, 9, HIGH),
                    [(0.0, 0.42), (0.008, 0.41), (0.008, 0.36), (0.0, 0.35)],
                    WEIGHT.shaded(1.4),
                    36,
                    caps=False,
                )
                t.turned(
                    (x, 0.905, HIGH),
                    (x, 9, HIGH),
                    [(0.0, 0.22), (0.016, 0.21), (0.022, 0.13), (0.04, 0.12), (0.04, 0.0)],
                    WEIGHT.shaded(1.3),
                    28,
                    caps=False,
                )
                with t.fine():
                    t.turned(
                        (x, 0.945, HIGH),
                        (x, 9, HIGH),
                        [(0.0, 0.1), (0.006, 0.095), (0.006, 0.0)],
                        Paint((168, 162, 142), "iron"),
                        20,
                        caps=False,
                    )
                    for p in around((x, 0.921, HIGH), (0, 1, 0), 0.172, 8):
                        nut(t, p, (0, 1, 0), WEIGHT.shaded(1.5), 0.016)
                t.tube((x + du, 0.9, HIGH + dv), (x + du, 1.0, HIGH + dv), 0.06, FORGED, 16)
            y0, y1 = 0.985, 1.045
            outer, holes = _yoke(du, dv)
            a, b, m = SHAFTS[0] + du, SHAFTS[1] + du, DRIVERS[1] + du
            top, low = HIGH + dv, R + dv
            with t.faint(WEIGHT, 0.25):
                t.sheet("side", outer, (y0, y1), ROD, holes, bevel=0.006)
            for u, v in ((a, top), (b, top)):
                _pin(t, u, v, y1, 0.115)
            t.box(
                (m - 0.105, m + 0.105),
                (y0 - 0.02, y1 + 0.004),
                (low - 0.115, low + 0.115),
                ROD.shaded(1.06),
                0.01,
            )
            with t.fine():
                t.nut((m, y1 + 0.004, low), (m, y1 + 0.045, low), 0.085, HEAD)
                t.turned(
                    (m, y1 + 0.045, low),
                    (m, 9, low),
                    [(0.0, 0.04), (0.01, 0.036), (0.012, 0.0)],
                    WORN,
                    12,
                    caps=False,
                )
                t.box((m - 0.05, m + 0.05), (y0, y1), (top + 0.055, top + 0.13), ROD, 0.008)
                cup(t, (m, (y0 + y1) / 2, top + 0.13), 0.7)
            for joint in (m - 0.265, m + 0.265):
                t.turned(
                    (joint, y1 - 0.004, low),
                    (joint, 9, low),
                    [(0.0, 0.075), (0.012, 0.072), (0.014, 0.0)],
                    MILLED,
                    20,
                    caps=False,
                )
                with t.fine():
                    t.turned(
                        (joint, y1 + 0.01, low),
                        (joint, 9, low),
                        [(0.0, 0.03), (0.012, 0.028), (0.014, 0.0)],
                        WORN,
                        12,
                        caps=False,
                    )
            for near, far in ((m - 0.265, DRIVERS[0] + du), (m + 0.265, DRIVERS[2] + du)):
                p, q = sorted((near, far))
                r0, r1 = 0.915, 0.972
                with t.faint(WEIGHT, 0.25):
                    t.box((p, q), (r0, r1), (low - 0.046, low + 0.046), ROD, 0.006)
                with t.fine():
                    t.box(
                        (p + 0.16, q - 0.16),
                        (r1 - 0.003, r1 + 0.0015),
                        (low - 0.022, low + 0.022),
                        MILLED,
                    )
                t.turned(
                    (far, r0 - 0.004, low),
                    (far, 9, low),
                    [(0.0, 0.0), (0.0, 0.105), (0.064, 0.105), (0.064, 0.0)],
                    ROD,
                    24,
                    caps=False,
                )
                _pin(t, far, low, r1 + 0.002, 0.1)


def _tank(t: Train) -> None:
    """The air tank along the frame over the truck, on her left."""
    z, y, r = 1.215, 1.08, 0.186
    a, b = -5.03, -3.36
    dome = [(0.0, 0.0), (0.012, 0.09), (0.035, 0.15), (0.075, r)]
    line = [*dome, (b - a - 0.075, r), *[(b - a - u, v) for u, v in reversed(dome)]]
    t.turned((a, y, z), (9, y, z), line, BLACK, 28, caps=False)
    with t.fine():
        for x in (a + 0.3, b - 0.32):
            t.turned(
                (x, y, z),
                (9, y, z),
                [(-0.022, r + 0.007), (0.022, r + 0.007)],
                BLACK.shaded(1.25),
                28,
                caps=False,
            )
            t.box((x - 0.02, x + 0.02), (y - 0.02, y + 0.02), (z + r, 1.48), BLACK, 0.003)
        t.pipe(
            [
                (b - 0.01, y, z),
                (b + 0.09, y, z),
                (b + 0.1, y, z - 0.12),
                (b + 0.12, y - 0.1, z - 0.3),
            ],
            0.017,
            FORGED,
            8,
        )
        t.pipe(
            [(a + 0.4, y, z - r), (a + 0.4, y, z - r - 0.1), (a + 0.4, y - 0.2, z - r - 0.12)],
            0.013,
            FORGED,
            8,
        )


def _sand_box(t: Train, a: float, b: float, low: float) -> None:
    """A box under the floor with two doors, on her left: sand behind, tools ahead."""
    t.box((a, b), (0.86, 1.29), (low, 1.43), BLACK, 0.012)
    with t.fine():
        t.box((a + 0.03, b - 0.03), (1.288, 1.298), (low + 0.05, 1.39), BLACK.shaded(1.1), 0.004)
        heads(
            t,
            [
                (x, 1.298, z)
                for x in (a + 0.06, b - 0.06)
                for z in (low + 0.1, (low + 1.43) / 2, 1.34)
            ],
            (0, 1, 0),
            WORN.shaded(0.8),
            0.013,
        )
        for x in (a + 0.25 * (b - a), b - 0.25 * (b - a)):
            t.box(
                (x - 0.012, x + 0.012),
                (1.298, 1.318),
                (low + 0.03, low + 0.16),
                WORN.shaded(0.75),
                0.003,
            )
            t.tube(
                (x - 0.03, 1.31, low + 0.17),
                (x + 0.03, 1.31, low + 0.17),
                0.012,
                WORN.shaded(0.8),
                8,
            )


def under(t: Train) -> None:
    """The frame between the wheels with the motors' casings hanging in it, brakes, sand pipes, springs and axle boxes, the
    tank and the boxes along her sides."""
    frame = [
        (-5.85, 0.72), (-4.5, 0.62), (-2.4, 0.55), (-2.2, 0.42), (4.2, 0.42), (4.5, 0.6), (5.9, 0.72), (5.9, 1.45), (-5.85, 1.45),
    ]  # fmt: skip
    for s in (1, -1):
        t.sheet("side", frame, tuple(sorted((s * 0.56, s * 0.6))), PITCH)
    t.box((-5.8, 5.85), (-0.56, 0.56), (1.0, 1.45), PITCH)
    for x in SHAFTS:
        t.turned(
            (x, -0.54, HIGH),
            (x, 9, HIGH),
            [(0.0, 0.0), (0.0, 0.5), (1.08, 0.5), (1.08, 0.0)],
            MACHINE.shaded(0.6),
            28,
            caps=False,
        )
    t.box((BACK, FRONT), (-1.29, 1.29), (1.435, 1.462), PITCH)
    with t.both_sides():
        t.box((BACK, FRONT), (1.255, 1.31), (1.41, 1.5), BLACK, 0.006)
    brakes(t, DRIVERS, R, hung=0.42, pull=0.3)
    for x in (DRIVERS[0], DRIVERS[2]):
        sand_pipe(t, x, 1.4, R, 1 if x > 0 else -1)
    middle = (CARRIED[0] + CARRIED[1]) / 2
    with t.both_sides():
        _tank(t)
        _sand_box(t, -3.14, -2.33, 0.9)
        _sand_box(t, 4.36, 4.78, 0.88)
        bogie = rounded(
            [
                (CARRIED[0] - 0.32, 0.6),
                (CARRIED[0] + 0.5, 0.56),
                (middle - 0.3, 0.38),
                (middle + 0.3, 0.38),
                (CARRIED[1] - 0.5, 0.56),
                (CARRIED[1] + 0.32, 0.6),
                (CARRIED[1] + 0.32, 0.8),
                (CARRIED[0] - 0.32, 0.8),
            ],
            0.05,
            3,
        )
        t.sheet("side", bogie, (0.86, 0.9), BLACK, bevel=0.005)
        for x in CARRIED:
            axlebox(t, x, SMALL, (0.84, 1.0), 0.25, 0.27, BLACK)
        leaf_spring(t, middle, (0.92, 1.0), 0.78, 0.6, (0.46, 0.7), BLACK, leaves=10)
        leaf_spring(t, CARRIED[2], (0.88, 0.96), 0.98, 0.48, (0.66, 0.9), BLACK, leaves=9)
        with t.fine():
            t.box((middle - 0.36, middle + 0.36), (0.98, 1.24), (0.18, 0.21), BLACK, 0.006)
            for u in (-0.3, 0.3):
                t.bar([(middle + u, 1.16, 0.21), (middle + u * 0.7, 1.0, 0.44)], 0.05, 0.014, BLACK)
            t.pipe(
                [(4.86, 0.95, 1.4), (4.9, 1.05, 1.05), (4.78, 1.08, 0.55), (4.6, 0.95, 0.42)],
                0.016,
                FORGED,
                8,
            )
            t.bar([(4.35, 1.0, 1.2), (4.95, 1.0, 0.7)], 0.03, 0.06, FORGED)
    t.tube((4.45, -0.4, 0.92), (4.45, 0.4, 0.92), 0.2, BLACK, 24)


# The roof


def _bell(t: Train, x: float, y: float, top: float, r: float = 0.09) -> None:
    """A porcelain bell on an iron foot, with the clamp over it that holds the bar at `top`."""
    foot = Vector((x, y, arch(y) - 0.01))
    high = top - foot.z
    t.turned(
        foot,
        foot + Vector((0, 0, 1)),
        [(0.0, 0.075), (0.035, 0.075), (0.045, 0.045), (0.07, 0.045)],
        FORGED,
        14,
        caps=False,
    )
    line = [
        (0.055, 0.5 * r),
        (0.065, r),
        (0.1, 0.94 * r),
        (0.125, 0.58 * r),
        (0.135, 0.8 * r),
        (0.16, 0.74 * r),
        (0.18, 0.46 * r),
        (0.188, 0.6 * r),
        (0.21, 0.5 * r),
        (0.23, 0.3 * r),
        (high - 0.03, 0.28 * r),
    ]
    t.turned(foot, foot + Vector((0, 0, 1)), line, BELL, 20, caps=False)
    t.turned(
        foot,
        foot + Vector((0, 0, 1)),
        [
            (high - 0.05, 0.03),
            (high - 0.045, 0.045),
            (high - 0.01, 0.045),
            (high + 0.012, 0.03),
            (high + 0.012, 0.0),
        ],
        COPPER,
        12,
        caps=False,
    )


def _spool(t: Train, x: float, y: float, z: float, long: float, r: float) -> None:
    """A ribbed insulator lying along the roof on an iron pedestal, as the pantographs stand on."""
    line: Outline = [(0.0, 0.0), (0.0, 0.42 * r)]
    n = 5
    for k in range(n):
        u = long * (k + 0.5) / n
        w = long / n
        line += [
            (u - 0.34 * w, 0.62 * r),
            (u - 0.22 * w, r),
            (u + 0.22 * w, r),
            (u + 0.34 * w, 0.62 * r),
        ]
    line += [(long, 0.42 * r), (long, 0.0)]
    t.turned((x - long / 2, y, z), (9, y, z), line, SPOOL, 13, caps=False)
    low = arch(y)
    for u in (-1, 1):
        at = x + u * (long / 2 + 0.025)
        t.box(
            (at - 0.025, at + 0.025),
            (y - 0.05, y + 0.05),
            (low - 0.01, z + 0.05),
            PAN.shaded(0.8),
            0.006,
        )
    t.box(
        (x - long / 2 - 0.09, x + long / 2 + 0.09),
        (y - 0.07, y + 0.07),
        (low - 0.01, low + 0.025),
        PAN.shaded(0.8),
        0.005,
    )


def _tubes(t: Train, a: Point, b: Point, r: float) -> None:
    """A tube of a pantograph, whole up close, and from afar a duller one of fewer sides."""
    with t.fine():
        t.tube(a, b, r, PAN, 10)
    far = max(0.021, r)
    t.turned(
        a, b, [(0.0, far), ((Vector(b) - Vector(a)).length, far)], PAN.shaded(0.9), 5, caps=False
    )


def pantograph(t: Train, x: float, knee: tuple[float, float], top: float) -> None:
    """A pantograph on its spools: a frame of tubes, the two shafts it turns on with the bundle of springs between them, and the
    diamond of its arms, its knees so far out and so high and its bow at `top`."""
    z, wide = arch(0.55) + 0.17, 0.55
    for u in (-0.82, 0.62):
        for s in (1, -1):
            _spool(t, x + u, s * wide, z, 0.26, 0.082)
    for s in (1, -1):
        t.tube((x - 0.7, s * wide, z), (x + 0.5, s * wide, z), 0.034, PAN, 12)
    for u in (-0.52, 0.3):
        t.tube((x + u, -wide, z), (x + u, wide, z), 0.026, PAN, 10)
    base = z + 0.05
    with t.fine():
        for y in (-0.12, 0.12):
            t.coil((x - 0.44, y, base), (x + 0.22, y, base), 0.055, 15, 0.012, PAN.shaded(0.8))
    t.box((x - 0.4, x + 0.18), (-0.2, 0.2), (base - 0.03, base + 0.03), PAN.shaded(0.62), 0.02)
    out, high = knee
    for way in (1, -1):
        shaft, far = x - 0.11 + way * 0.32, x - 0.11 + way * out
        t.tube((shaft, -wide * 0.96, base), (shaft, wide * 0.96, base), 0.036, PAN, 12)
        tip = x - 0.11 + way * 0.1
        for s in (1, -1):
            hinge, elbow, hand = (
                (shaft, s * wide * 0.8, base),
                (far, s * wide, high),
                (tip, s * 0.3, top - 0.06),
            )
            _tubes(t, hinge, elbow, 0.026)
            _tubes(t, elbow, hand, 0.017)
            with t.fine():
                t.tube((shaft, s * wide * 0.25, base), elbow, 0.009, PAN, 6)
                t.tube(elbow, (tip, -s * 0.3, top - 0.06), 0.007, PAN, 6)
                t.turned(
                    (far, s * (wide - 0.05), high),
                    (far, s * 9, high),
                    [(0.0, 0.0), (0.0, 0.04), (0.1, 0.04), (0.1, 0.0)],
                    PAN,
                    12,
                    caps=False,
                )
        t.tube((far, -wide, high), (far, wide, high), 0.02, PAN, 10)
        t.tube((tip, -0.32, top - 0.06), (tip, 0.32, top - 0.06), 0.016, PAN, 8)
    middle = x - 0.11
    for u in (-0.13, 0.13):
        t.box(
            (middle + u - 0.026, middle + u + 0.026),
            (-0.56, 0.56),
            (top - 0.012, top + 0.018),
            Paint((66, 60, 58), "matte"),
            0.005,
        )
        for s in (1, -1):
            horn = [
                (middle + u, s * y, top + 0.004 - d)
                for y, d in ((0.54, 0.0), (0.66, 0.0), (0.78, 0.035), (0.88, 0.11), (0.93, 0.21))
            ]
            t.pipe(horn, 0.016, PAN, 8, 0)
    with t.fine():
        for s in (1, -1):
            t.tube(
                (middle - 0.13, s * 0.92, top - 0.2),
                (middle + 0.13, s * 0.92, top - 0.2),
                0.012,
                PAN,
                8,
            )
            t.box(
                (middle - 0.15, middle + 0.15),
                (s * 0.3 - 0.018, s * 0.3 + 0.018),
                (top - 0.075, top - 0.012),
                PAN,
                0.004,
            )
            t.coil(
                (middle, s * 0.3, top - 0.12), (middle, s * 0.3, top - 0.03), 0.022, 5, 0.006, PAN
            )
        t.links(
            [(x + 0.5, 0.0, base), (x + 0.75, 0.05, z - 0.04), (x + 0.95, 0.05, z)],
            PAN,
            0.05,
            0.005,
        )


def roof(t: Train) -> None:
    """The roof between the cabs, the walkways along its edges, the hump over the motors with its louvres, and what carries
    the current: bars on their bells, the main switch, and the pantographs, the front one up."""
    ys = [-1.012 + 2.024 * k / 12 for k in range(13)]
    bent_sheet(t, (BACK, FRONT), [(y, arch(y)) for y in ys], ROOF, 0.02, ROOM)
    with t.fine():
        for x in (-3.6, -2.3, 3.1):
            bent_sheet(
                t,
                (x - 0.035, x + 0.035),
                [(y, arch(y) + 0.005) for y in ys],
                ROOF.shaded(1.12),
                0.006,
            )
    low, high = WALK
    top = arch(low) + 0.085
    with t.both_sides():
        for k in range(3):
            wide = (high - low - 0.02) / 3
            y = low + (wide + 0.01) * k
            t.box(
                (-6.0, 6.0), (y, y + wide), (top - 0.03, top), BOARD.shaded(0.94 + 0.06 * k), 0.004
            )
        for k in range(13):
            x = -5.7 + 0.95 * k
            t.box(
                (x - 0.03, x + 0.03),
                (low - 0.02, high + 0.03),
                (arch(high) - 0.02, top - 0.03),
                BOARD.shaded(0.62),
                0.004,
            )
            with t.fine():
                t.pipe(
                    [(x, high + 0.03, top - 0.04), (x, 1.12, arch(1.1) - 0.02)],
                    0.011,
                    BOARD.shaded(0.6),
                    6,
                )
    _hump(t)
    bar = 4.163
    for x in (-3.021, -2.659, -1.934, -1.276, -0.72, 2.787, 3.157, 3.6):
        _bell(t, x, 0.0, bar)
    for a, b in ((PANS[1] + 0.82, -0.52), (2.5, PANS[0] - 0.95)):
        with t.faint(ROOF, 0.35):
            t.tube((a, 0, bar), (b, 0, bar), 0.022, COPPER, 10)
    a, b = -1.94, -1.27
    floor = arch(0.38)
    t.box((a, b), (0.24, 0.52), (floor - 0.03, floor + 0.09), MACHINE.shaded(1.1), 0.02)
    with t.fine():
        for x in (a + 0.12, b - 0.12):
            line = [
                (0.0, 0.06),
                (0.03, 0.09),
                (0.06, 0.06),
                (0.09, 0.085),
                (0.12, 0.055),
                (0.15, 0.075),
                (0.18, 0.04),
                (0.24, 0.035),
            ]
            t.turned((x, 0.38, floor + 0.09), (x, 0.38, 9), line, BELL, 18, caps=False)
            t.pipe([(x, 0.38, floor + 0.32), (x, 0.38, bar), (x, 0.0, bar)], 0.016, COPPER, 8)
        t.tube((a + 0.12, 0.38, floor + 0.3), (b - 0.12, 0.38, floor + 0.3), 0.022, COPPER, 8)
        for x in (-2.35, 0.95):
            for s in (1, -1):
                at = (x, s * 0.62, arch(0.62))
                t.pipe(
                    [
                        (x - 0.05, at[1], at[2]),
                        (x - 0.05, at[1], at[2] + 0.07),
                        (x + 0.05, at[1], at[2] + 0.07),
                        (x + 0.05, at[1], at[2]),
                    ],
                    0.013,
                    FORGED,
                    8,
                )
    pantograph(t, PANS[0], (1.24, 4.78), 5.42)
    pantograph(t, PANS[1], (1.66, 4.34), 4.62)


def _hump(t: Train) -> None:
    """The hump the motors' air leaves by: slats along both its sides under an arched lid that stands out all round."""
    a, b, half = -0.498, 2.503, 0.713
    foot, wall, top = arch(half) - 0.02, 4.277, 4.514
    t.box((a, b), (-half, half), (foot, wall), Paint((34, 34, 35), "matte"))
    arcs = [
        (y, wall + (top - wall) * (1 - (abs(y) / (half + 0.04)) ** 2.4))
        for y in [-(half + 0.04) + (2 * half + 0.08) * k / 14 for k in range(15)]
    ]
    bent_sheet(t, (a - 0.05, b + 0.05), arcs, HUMP, 0.03)
    for x, way in ((a, -1), (b, 1)):
        end = [
            (-half, foot),
            (half, foot),
            (half, wall),
            *[(y * half / (half + 0.04), z - 0.02) for y, z in arcs],
            (-half, wall),
        ]
        t.sheet("front", end, tuple(sorted((x, x + way * 0.02))), HUMP.shaded(0.78))
    n = 12
    with t.both_sides():
        with only_afar(t, Paint((34, 34, 35), "matte"), 0.6):
            t.box((a, b), (half, half + 0.004), (foot + 0.08, wall - 0.03), HUMP.shaded(0.6))
        with t.fine():
            step = (wall - foot - 0.1) / n
            for k in range(n):
                z = foot + 0.08 + step * k
                for u, v in ((a + 0.03, 0.96), (1.04, b - 0.03)):
                    corners = [
                        (u, half + 0.014, z),
                        (v, half + 0.014, z),
                        (v, half + 0.007, z + 0.58 * step),
                        (u, half + 0.007, z + 0.58 * step),
                    ]
                    t.face(corners, HUMP.shaded(0.66), (0, 1, 0.6))
        for x in (a, 0.96, b - 0.05):
            t.box(
                (x, x + 0.08 if x == 0.96 else x + 0.05),
                (half - 0.01, half + 0.034),
                (foot, wall),
                HUMP.shaded(0.74),
                0.006,
            )
        t.box((a, b), (half - 0.01, half + 0.03), (foot, foot + 0.075), HUMP.shaded(0.7), 0.006)
        with t.fine():
            heads(
                t,
                spaced(
                    (a + 0.04, half + 0.03, foot + 0.045),
                    (b - 0.04, half + 0.03, foot + 0.045),
                    0.2,
                ),
                (0, 1, 0),
                HUMP.shaded(0.95),
                0.012,
            )
    with t.fine():
        for x in (a + 0.02, 0.98, b - 0.02):
            line = [(y, z + 0.006) for y, z in arcs]
            bent_sheet(t, (x - 0.03, x + 0.03), line, HUMP.shaded(1.08), 0.008)


# What is written on her


def marks(t: Train) -> None:
    """Her number in brass on both sides over the works' plate, her class under it, and what her shed wrote on her."""
    x = JOINTS[2]
    for name, way in (("right", 1), ("left", -1)):
        s = -way
        at = s * W
        plane = lambda a, b, s=s: tuple(sorted((s * (W + a), s * (W + b))))
        with t.fine():
            loop = opening((x - 0.32, x + 0.32), (2.165, 2.42), 0.012, 0.012)
            t.sheet("side", loop, plane(0.006, 0.016), PLATE)
            ring = opening((x - 0.306, x + 0.306), (2.179, 2.406), 0.008, 0.008)
            t.sheet("side", loop, plane(0.016, 0.019), DIGITS.shaded(0.7), [ring])
            t.lettering(
                "10439",
                name,
                at + s * 0.017,
                (x, 2.2925),
                0.165,
                DIGITS,
                "narrow",
                0.52,
                depth=0.01,
            )
            loop = opening((x - 0.235, x + 0.235), (1.83, 2.09), 0.012, 0.012)
            t.sheet("side", loop, plane(0.006, 0.014), PLATE)
            ring = opening((x - 0.225, x + 0.225), (1.84, 2.08), 0.008, 0.008)
            t.sheet("side", loop, plane(0.014, 0.016), DIGITS.shaded(0.8), [ring])
            lines = (
                ("MASCHINENFABRIK", 2.045, 0.024, 0.3),
                ("OERLIKON", 2.0, 0.036, 0.3),
                ("SCHWEIZ. LOKOMOTIV-", 1.955, 0.02, 0.34),
                ("& MASCHINENFABRIK", 1.922, 0.02, 0.34),
                ("WINTERTHUR 1921", 1.876, 0.03, 0.36),
            )
            for words, z, high, long in lines:
                t.lettering(
                    words,
                    name,
                    at + s * 0.0145,
                    (x, z),
                    high,
                    DIGITS,
                    "narrow",
                    long,
                    depth=0.003,
                    curves=2,
                )
            for u in (-0.215, 0.215):
                heads(
                    t,
                    [(x + u, s * (W + 0.014), z) for z in (1.852, 2.068)],
                    (0, s, 0),
                    DIGITS,
                    0.007,
                )
            t.lettering(
                "Ae 3/6", name, at + s * 0.0065, (x - way * 0.05, 1.69), 0.085, MARK, "narrow", 0.24
            )
            t.lettering(
                "II", name, at + s * 0.0065, (x + way * 0.115, 1.715), 0.045, MARK, "narrow", 0.035
            )
            front = FRONT - 0.36 if way > 0 else BACK + 0.42
            t.lettering(
                "CT Yv 29.11.96", name, at + s * 0.001, (front, 1.675), 0.045, MARK, "narrow", 0.36
            )
            t.lettering(
                "R OL 23.12.04", name, at + s * 0.001, (front, 1.605), 0.055, MARK, "narrow", 0.42
            )
            back = BACK + 0.36 if way > 0 else FRONT - 0.36
            for k, words in enumerate(("98 t", "14.09 m")):
                t.lettering(
                    words,
                    name,
                    at + s * 0.001,
                    (back + way * 0.18, 1.675 - 0.07 * k),
                    0.045,
                    MARK,
                    "narrow",
                    0.15 + 0.06 * k,
                )
                t.sheet(
                    "side",
                    rect(
                        back - way * 0.02 - 0.1,
                        back - way * 0.02 + 0.1,
                        1.648 - 0.07 * k,
                        1.702 - 0.07 * k,
                    ),
                    plane(0.0, 0.0012),
                    MARK,
                    [
                        rect(
                            back - way * 0.02 - 0.093,
                            back - way * 0.02 + 0.093,
                            1.655 - 0.07 * k,
                            1.695 - 0.07 * k,
                        )
                    ],
                )
            shed = way * 5.62
            t.sheet(
                "side",
                rect(shed - 0.15, shed + 0.15, 1.44, 1.494),
                tuple(sorted((s * 1.385, s * 1.392))),
                Paint((58, 58, 56)),
            )
            t.lettering(
                "OLTEN",
                name,
                s * 1.3925,
                (shed, 1.467),
                0.034,
                Paint((196, 194, 184)),
                "narrow",
                0.2,
            )


def engine() -> Train:
    """No. 10439, her front pantograph up."""
    t = Train()
    machine_room(t)
    works_inside(t)
    for way, back, corner in ENDS:
        with t.moved(turn=0.0 if way > 0 else 180.0):
            cab(t, back, corner)
    _wheels(t)
    _rods(t)
    under(t)
    roof(t)
    marks(t)
    t.grime(0.3, 1.1)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_ae36", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
