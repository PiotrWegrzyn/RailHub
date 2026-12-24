"""The London and North Eastern Railway's streamlined Pacific No. 4468 Mallard of 1938, Gresley's class A4 in garter blue, with
her tender.

The lines of her casing, sizes and lettering are the old game's drawing's (`Mallard` in `trains.py`). After photographs of her
at York and Grantham the casing is one smooth skin, with the black sweeping back over the blue along its red and white line, its
seams, rivets, doors and the louvres beside the nose; her cab has its V front and its windows cut through; the nameplate, the
plaque of her record, the ejector's pipe with its brass elbow on her left, the whistle, the front with its big buffers, the
motion under the valances and her tender's frames are drawn anew. x is forward, y to her left and z up from the rails.
"""

import math
import sys
from collections.abc import Callable, Sequence
from itertools import pairwise
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_parts import Motion, backhead, brakes, cab_floor, cab_side, sand_pipe, seat, steps
from steam_parts import buffer, gresley_frame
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
from train_parts import heads, hose, nut, plate_oval, screw_coupling, side

BLUE = Paint((47, 90, 160), "gloss")
BLACK = Paint((36, 36, 41), "gloss")
SEAM = Paint((14, 14, 17), "matte")
RED = Paint((140, 32, 42), "gloss")
RIM = Paint((170, 167, 158))
TREAD = Paint((150, 146, 142), "iron")
FRAME = Paint((44, 42, 44), "iron")
STEEL = Paint((176, 180, 184), "metal")
ROD = Paint((150, 151, 148))
FORGED = Paint((86, 84, 84), "iron")
FLOOR = Paint((112, 86, 60), "matte")
GOLD = Paint((248, 208, 116))
SHADE = Paint((160, 36, 28))
WHITE = Paint((228, 226, 216))
VERMILION = Paint((196, 44, 34))
WOOD = Paint((126, 72, 40))
ROOM = Paint((92, 88, 76), "matte")
JET = Paint((22, 22, 25))
BRONZE = Paint((176, 136, 70), "metal")

U = 14.4
R, THROW, ANGLE = 1.016, 0.33, -99.6
AXLES = (-2.792, -0.465, 1.863)
BOGIE = (5.565, 3.583)
WIDE, FILLET = 1.405, 0.13
NOSE = 6.887
CAB = (-7.267, -5.913)
SIDE = 1.3705
EAVE, RIDGE = 3.43, 3.986
VEE = -4.661
SEAMS = (2.643, 1.287, -0.07, -1.426, -2.783)


def smooth(points: Sequence[tuple[float, float]]) -> Callable[[float], float]:
    """How high a smooth line through points, (along, height) in the old drawing's cells, runs at a place in metres."""
    at = [(a * U, b * U) for a, b in points]
    rises = [(q - p) / (b - a) for (a, p), (b, q) in pairwise(at)]
    lean = [rises[0]]
    lean += [0.0 if m * n <= 0 else 2 * m * n / (m + n) for m, n in pairwise(rises)]
    lean.append(rises[-1])

    def line(x: float) -> float:
        if x <= at[0][0]:
            return at[0][1]
        for k, ((a, p), (b, q)) in enumerate(pairwise(at)):
            if x <= b:
                w = b - a
                s = (x - a) / w
                return (
                    p * (1 + 2 * s) * (1 - s) ** 2
                    + q * s * s * (3 - 2 * s)
                    + w * lean[k] * s * (1 - s) ** 2
                    - w * lean[k + 1] * s * s * (1 - s)
                )
        return at[-1][1]

    return line


top = smooth(
    (
        (0.17391, 0.27101), (0.23092, 0.26957), (0.26618, 0.26425), (0.30271, 0.25556), (0.343, 0.24203), (0.38029, 0.22609),
        (0.41063, 0.20531), (0.43527, 0.18164), (0.45671, 0.15169), (0.46908, 0.12657), (0.47826, 0.10483),
    )
)  # fmt: skip
shoulder = smooth(
    (
        (0.17391, 0.19903), (0.28986, 0.19565), (0.34783, 0.18792), (0.38647, 0.17536), (0.41546, 0.1599), (0.43527, 0.14686),
        (0.45671, 0.1256), (0.46908, 0.10628), (0.47826, 0.09179),
    )
)  # fmt: skip
crest = smooth(
    (
        (-0.50464, 0.09324), (-0.41546, 0.1), (-0.36715, 0.1087), (-0.29952, 0.12029), (-0.23188, 0.13063), (-0.16425, 0.13913),
        (-0.09662, 0.14493), (-0.02899, 0.1486), (0.04831, 0.15072), (0.1256, 0.15121), (0.19324, 0.15024), (0.25121, 0.14783),
        (0.29952, 0.14415), (0.34783, 0.13836), (0.38647, 0.13121), (0.41546, 0.12415), (0.43961, 0.11643), (0.45411, 0.11014),
        (0.46377, 0.10435),
    )
)  # fmt: skip
foot = smooth(
    (
        (-0.50464, 0.08551), (-0.38647, 0.08841), (0.19324, 0.09034), (0.2058, 0.08937), (0.22947, 0.07198), (0.25314, 0.05459),
        (0.27536, 0.05072), (0.43478, 0.05072), (0.44638, 0.05266), (0.45604, 0.05942), (0.4628, 0.07005),
    )
)  # fmt: skip
plan = smooth(
    ((0.36715, 0.07198), (0.4058, 0.06618), (0.43478, 0.06039), (0.45633, 0.05459), (0.47826, 0.04879))
)  # fmt: skip
edge_up = smooth(
    (
        (0.1449, 0.2), (0.14705, 0.28019), (0.14812, 0.30145), (0.15121, 0.32077), (0.15604, 0.3372), (0.16329, 0.34899),
        (0.1715, 0.35594), (0.1799, 0.35691), (0.193, 0.35411),
    )
)  # fmt: skip
OVER = (0.35411, 0.34638, 0.33478, 0.32029, 0.30242, 0.28164, 0.25845, 0.23382, 0.20966)
edge_over = smooth([(k / 8 / U, u) for k, u in enumerate(OVER)])


def skin(x: float, r: float) -> Vector:
    """A point of her casing on the left: r from -1 at the running plate over 0, where its side starts to round over, and 1, the
    edge of what is flat on top of the nose, to 2 at the ridge."""
    share = min(1.0, max(0.0, (-2.783 - x) / 2.783)) ** 1.3
    half = plan(x) + 0.118 * share
    level = shoulder(x)
    low = crest(x) - 0.05
    if x > 6.05:
        low += (0.918 - low) * min(1.0, (x - 6.05) / 0.5)
    ahead = min(1.0, max(0.0, (x - 2.783) / (NOSE - 2.783)))
    flat = half * 0.62 * ahead**0.75
    high = top(x)
    brow = high - 0.11 * flat
    if r <= 0:
        spread = share * U * (-0.01836 * r - 0.0058 * r * r)
        return Vector((x, half + spread, level + r * (level - low)))
    if r <= 1:
        a = r * math.pi / 2
        return Vector((x, flat + (half - flat) * math.cos(a), level + (brow - level) * math.sin(a)))
    q = r - 1
    return Vector((x, flat * (1 - q), high - (high - brow) * (1 - q) ** 2))


def outward(x: float, r: float) -> Vector:
    """The way the casing faces there."""
    e = 0.004
    along = skin(x + e, r) - skin(x - e, r)
    up = skin(x, min(2.0, r + e)) - skin(x, r - e)
    n = along.cross(up).normalized()
    return n if n.y > 0 or n.z > 0 else -n


def height(x: float, z: float) -> float:
    """Which r of the casing is so high at a place."""
    a, b = -1.0, 1.95
    for _ in range(30):
        m = (a + b) / 2
        a, b = (m, b) if skin(x, m).z < z else (a, m)
    return (a + b) / 2


def through(points: Sequence[tuple[float, float]], n: int = 6) -> list[tuple[float, float]]:
    """A smooth curve through points, n steps from each to the next."""
    found = []
    at = [Vector(p) for p in points]
    for k in range(len(at) - 1):
        p, q = at[k], at[k + 1]
        a = at[k - 1] if k else 2 * p - q
        b = at[k + 2] if k + 2 < len(at) else 2 * q - p
        for m in range(n):
            s = m / n
            v = (
                2 * p
                + (q - a) * s
                + (2 * a - 5 * p + 4 * q - b) * s * s
                + (3 * p - a - 3 * q + b) * s**3
            )
            found.append((0.5 * v.x, 0.5 * v.y))
    return [*found, tuple(at[-1])]


def border(r: float) -> float:
    """How far forward the blue goes at a height of the casing."""
    if r >= 0:
        return edge_over(min(r, 1.0))
    a, b = 2.7, 5.3
    for _ in range(24):
        x = (a + b) / 2
        a, b = (x, b) if edge_up(skin(x, r).z) > x else (a, x)
    return (a + b) / 2


ROWS = [-1 + k / 14 for k in range(14)] + [k / 16 for k in range(17)] + [1.25, 1.5, 1.75, 2.0]


def shell(t: Train, spans: Callable[[float], tuple[float, float]], n: int, paint: Paint) -> None:
    """A stretch of the casing on both sides, from one place along to another at every height."""
    for r, s in pairwise(ROWS):
        (a, b), (c, d) = spans(r), spans(s)
        for k in range(n):
            u, v = k / n, (k + 1) / n
            ring = [
                (a + (b - a) * u, r),
                (a + (b - a) * v, r),
                (c + (d - c) * v, s),
                (c + (d - c) * u, s),
            ]
            corners = [skin(x, h) for x, h in ring]
            out = outward(*[sum(c) / 4 for c in zip(*ring, strict=True)])
            t.face(corners, paint, out)
            t.face([(p.x, -p.y, p.z) for p in corners], paint, (out.x, -out.y, out.z))


def ribbon(
    t: Train,
    path: Sequence[tuple[float, float]],
    way: tuple[float, float],
    paint: Paint,
    lift: float = 0.0025,
    both: bool = True,
) -> None:
    """A painted line on the casing along a path of (x, r), from `way[0]` to `way[1]` metres to the back or below of it."""
    points = [skin(*p) for p in path]
    rows = []
    for k, (x, r) in enumerate(path):
        n = outward(x, r)
        along = (points[min(k + 1, len(path) - 1)] - points[max(k - 1, 0)]).normalized()
        w = along.cross(n).normalized()
        up = (skin(x, min(2.0, r + 0.01)) - skin(x, r - 0.01)) / (min(2.0, r + 0.01) - r + 0.01)
        if up.length < 1e-6:
            up = Vector((0, -1, 0))
        rows.append(
            [
                skin(x + w.x * d, min(2.0, r + w.dot(up) * d / up.length_squared)) + n * lift
                for d in way
            ]
        )
    for (a, b), (c, d), (x, r) in zip(rows, rows[1:], path, strict=False):
        n = outward(x, r)
        t.face([a, b, d, c], paint, n)
        if both:
            t.face([(p.x, -p.y, p.z) for p in (a, b, d, c)], paint, (n.x, -n.y, n.z))


def spot(x: float, z: float, s: int, lift: float = 0.0) -> tuple[Vector, Vector]:
    """A place on the casing's side s, so high, and the way it faces there."""
    r = height(x, z)
    p, n = skin(x, r), outward(x, r)
    p += n * lift
    return Vector((p.x, s * p.y, p.z)), Vector((n.x, s * n.y, n.z))


def casing(t: Train) -> None:
    """The skin itself, blue behind and black before the line, the seams, the doors and the rivets."""
    shell(t, lambda r: (CAB[1] + 0.02, SEAMS[-1]), 12, BLUE)
    shell(t, lambda r: (SEAMS[-1], SEAMS[0]), 8, BLUE)
    shell(t, lambda r: (SEAMS[0], border(r) - 0.108), 10, BLUE)
    shell(t, lambda r: (border(r) - 0.108, border(r) - 0.036), 1, BLUE.towards(WHITE, 0.42))
    shell(t, lambda r: (border(r) - 0.036, border(r)), 1, BLACK.towards(VERMILION, 0.35))
    shell(t, lambda r: (border(r), 5.45), 10, BLACK)
    shell(t, lambda r: (5.45, NOSE), 26, BLACK)
    front = [skin(NOSE, r) for r in ROWS]
    outline = [(p.y, p.z) for p in front] + [(-p.y, p.z) for p in reversed(front[:-1])]
    t.sheet("front", outline, (NOSE - 0.02, NOSE), BLACK)
    low = [
        (2.65, 2.176),
        (3.1, 2.157),
        (3.55, 2.131),
        (4.035, 2.1175),
        (4.341, 2.133),
        (4.619, 2.177),
        (4.856, 2.247),
        (5.026, 2.351),
    ]
    low += [(5.1255, 2.4696), (5.1395, 2.5906), (5.128, 2.7)]
    line = [(x, height(x, z)) for x, z in through(low)]
    line += [(border(r), r) for r in [k / 24 for k in range(25)]]
    line += [(border(1.0), 1.5), (border(1.0), 2.0)]
    with t.fine():
        ribbon(t, line, (0.0, 0.021), VERMILION)
        ribbon(t, line, (0.021, 0.046), BLUE)
        ribbon(t, line, (0.046, 0.076), WHITE)
        ribbon(t, line[24:], (0.076, 0.112), BLUE)
        for x in SEAMS:
            path = [(x, -0.95 + k / 12) for k in range(36)]
            ribbon(t, path, (-0.006, 0.006), BLUE.shaded(0.42), 0.004)
            ribbon(t, path, (0.006, 0.016), BLUE.shaded(1.16), 0.004)
            for s in (1, -1):
                for k in range(9):
                    p, n = spot(x - 0.045, crest(x) + 0.1 + 0.1 * k, s)
                    heads(t, [p], n, BLUE.shaded(1.12), 0.011)
        for x in (6.254, 6.824):
            ribbon(t, [(x, 1.0 + k / 8) for k in range(9)], (-0.006, 0.006), SEAM, 0.004)
        ribbon(t, [(3.4 + 0.12 * k, 1.0) for k in range(29)], (-0.005, 0.005), SEAM, 0.004)
        for s in (1, -1):
            for k in range(20):
                x = 4.9 + 0.095 * k
                for d in (0.035, -0.035):
                    p = skin(x, 1.0 + d if d > 0 else 1.0 + 0.6 * d)
                    n = outward(x, 1.0)
                    heads(t, [(p.x, s * p.y, p.z)], (n.x, s * n.y, n.z), BLACK.shaded(1.5), 0.011)
            for x, z, w, h in (
                (1.85, 2.42, 0.3, 0.2),
                (0.647, 2.42, 0.26, 0.2),
                (0.216, 2.42, 0.26, 0.2),
                (-1.134, 2.36, 0.26, 0.2),
                (-2.108, 2.35, 0.26, 0.2),
            ):
                door(t, x, z, w, h, s)
            for x, z in ((2.25, 2.33), (-3.6, 2.45), (-4.05, 2.32), (-3.4, 2.95), (-3.95, 2.9)):
                p, n = spot(x, z, s)
                t.turned(
                    p, p + n, [(0, 0.04), (0.008, 0.036), (0.008, 0.024), (0.0, 0.0)], BLUE.shaded(0.7), 14, caps=False
                )  # fmt: skip


def door(t: Train, x: float, z: float, w: float, h: float, s: int) -> None:
    """A lid in the casing on side s: its joint, two hinges on top and a bent handle."""
    dark = BLUE.shaded(0.45)
    r0, r1 = height(x, z - h / 2), height(x, z + h / 2)
    corners = [(x - w / 2, r0), (x + w / 2, r0), (x + w / 2, r1), (x - w / 2, r1)]
    for (a, p), (b, q) in pairwise([*corners, corners[0]]):
        pa, pb = skin(a, p), skin(b, q)
        n = outward(x, (r0 + r1) / 2)
        way = (pb - pa).normalized().cross(n) * 0.005
        four = [pa - way, pb - way, pb + way, pa + way]
        t.face(
            [(c.x + n.x * 0.002, s * (c.y + n.y * 0.002), c.z + n.z * 0.002) for c in four],
            dark,
            (n.x, s * n.y, n.z),
        )
    for u in (-0.3 * w, 0.3 * w):
        p, n = spot(x + u, z + h / 2, s, 0.006)
        t.tube((p.x - 0.03, p.y, p.z), (p.x + 0.03, p.y, p.z), 0.009, BLUE.shaded(0.85), 7)
    p, n = spot(x, z - 0.02, s)
    q, _ = spot(x, z - 0.09, s)
    t.pipe([p, p + n * 0.035, q + n * 0.035, q], 0.0075, STEEL, 6, 0.012)


def valances(t: Train) -> None:
    """The deep plates over her wheels, rounded in to the running plate at their top and to the buffers in front, their rivets
    and lids, and the running plate with its louvres."""
    stations = [(CAB[0] + (5.983 - CAB[0]) * k / 60, WIDE, 0.0) for k in range(60)]
    for k in range(15):
        a = math.pi / 2 * k / 14
        u, v = 5.983 + 0.679 * math.sin(a), 0.758 + 0.647 * math.cos(a)
        stations.append((u, v, math.atan2(math.sin(a) / 0.679, math.cos(a) / 0.647)))
    turns = [math.pi / 2 * k / 6 for k in range(7)]
    rows = []
    for u, v, way in stations:
        high, low = crest(u), foot(u)
        r = min(FILLET, (high - low) * 0.45)
        tuck = 0.09 * max(0.0, (u - 5.7) / 0.9)
        column = [(tuck, low), (tuck * 0.35, low + 0.1), (0.0, low + 0.22)]
        column += [(0.0, (low + high) / 2 + 0.06)]
        column += [(r * (1 - math.cos(a)), high - r + r * math.sin(a)) for a in turns]
        rows.append([Vector((u - d * math.sin(way), v - d * math.cos(way), z)) for d, z in column])
    for one, two in pairwise(rows):
        for k in range(len(one) - 1):
            four = [one[k], two[k], two[k + 1], one[k + 1]]
            middle = sum(four, Vector()) / 4
            out = middle - Vector((min(middle.x, 5.6), 0.5, middle.z - (0.4 if k > 3 else 0.0)))
            for s in (1, -1):
                t.face([(p.x, s * p.y, p.z) for p in four], BLUE, (out.x, s * out.y, out.z))
    inner = [row[-1] for row in rows]
    for a, b in pairwise(inner):
        if b.x < CAB[1]:
            continue
        near = [max(0.3, skin(min(p.x, NOSE - 0.02), -0.9).y - 0.03) for p in (a, b)]
        paint = BLACK if a.x > 2.4 else BLUE.shaded(0.82)
        for s in (1, -1):
            t.face(
                [(a.x, s * near[0], a.z), (b.x, s * near[1], b.z), (b.x, s * b.y, b.z), (a.x, s * a.y, a.z)],
                paint, (0, 0, 1),
            )  # fmt: skip
    with t.both_sides():
        for k in range(46):
            x = 2.86 + 0.05 * k
            z, y = crest(x), skin(x, -0.9).y
            t.box((x, x + 0.024), (y - 0.01, WIDE - FILLET - 0.015), (z - 0.004, z + 0.014), SEAM)
        t.box((2.8, 5.18), (WIDE - FILLET - 0.02, WIDE - FILLET), (2.0, 2.02), BLACK)
        with t.fine():
            for k in range(76):
                x = 5.9 - 0.155 * k
                if x < -5.8:
                    break
                heads(t, [(x, WIDE, crest(x) - 0.17)], (0, 1, 0), BLUE.shaded(1.12), 0.0125)
            for x, twin in (
                (5.62, 0), (4.59, 1), (3.65, 0), (2.643, 1), (1.287, 1), (-0.07, 1), (-1.426, 1), (-2.783, 1), (-4.313, 1),
            ):  # fmt: skip
                low, high = foot(x) + 0.07, crest(x) - 0.26
                n = max(3, round((high - low) / 0.13))
                for u in (-0.028, 0.028) if twin else (0.0,):
                    row = [(x + u, WIDE, low + (high - low) * k / n) for k in range(n + 1)]
                    heads(t, row, (0, 1, 0), BLUE.shaded(1.12), 0.0125)
                t.box(
                    (x - 0.004, x + 0.004),
                    (WIDE - 0.002, WIDE + 0.003),
                    (foot(x), crest(x) - FILLET),
                    BLUE.shaded(0.5),
                )
            for x, z, w, h in (
                (3.165, 1.7, 0.36, 0.17), (1.94, 1.69, 0.3, 0.24), (0.605, 1.69, 0.3, 0.2), (-0.758, 1.685, 0.32, 0.2),
                (-2.108, 1.65, 0.3, 0.22),
            ):  # fmt: skip
                ring = rounded(rect(x - w / 2, x + w / 2, z - h / 2, z + h / 2), 0.07, 5)
                t.lining("left", WIDE, ring, 0.009, BLUE.shaded(0.45), lift=0.0015)
                heads(t, [(x, WIDE, z)], (0, 1, 0), BLUE.shaded(1.3), 0.016)
            t.turned(
                (5.03, WIDE, 1.363),
                (5.03, 9, 1.363),
                [(0, 0.062), (0.003, 0.06), (0.003, 0.04), (0.0, 0.04)],
                WHITE,
                22,
                caps=False,
            )
            t.turned(
                (5.03, WIDE, 1.363),
                (5.03, 9, 1.363),
                [(0.002, 0.04), (0.002, 0.0)],
                SEAM,
                18,
                caps=False,
            )


def funnel(t: Train) -> None:
    """Her double chimney, long and flat like a fin, its foot running out into the casing, with two flues in its top."""
    fin = (
        (0.0, 0.0), (0.0029, 0.00725), (0.00918, 0.01179), (0.02029, 0.0144), (0.03671, 0.01507), (0.05604, 0.01411),
        (0.07295, 0.01179), (0.08889, 0.00754), (0.1029, 0.0),
    )  # fmt: skip
    whole = [(a * U, b * U) for a, b in fin]
    ends = [(whole[1][0], -whole[1][1])], [(whole[-2][0], -whole[-2][1])]
    outline = [Vector(p) for p in through([*ends[0], *whole, *ends[1]], 4)[4:-4]]
    fore, high = 4.8, 4.181
    lid = lambda d: high - 0.2435 * max(0.0, (d - 0.95) / 0.532) ** 1.3
    rows = []
    for p in outline:
        d, v = max(0.0, p.x), max(0.0, p.y)
        out = Vector(
            (0.105 * (1 - d / 0.53) if d < 1.2 else -0.14, v * 0.5 + (0.05 if v > 0 else 0))
        )
        row = []
        for share in (1.0, 0.72, 0.48, 0.28, 0.13, 0.04, 0.0):
            x, y = fore - d + out.x * share, v + out.y * share
            a, b = 0.0, 2.0
            for _ in range(22):
                m = (a + b) / 2
                a, b = (m, b) if skin(x, m).y > y else (a, m)
            row.append(Vector((x, y, skin(x, a).z - 0.012 + 0.15 * (1 - share) ** 2.2)))
        row.append(Vector((fore - d, v * 1.03, lid(d))))
        row.append(
            Vector(
                (
                    fore - d - 0.012 * (1 if d < 0.5 else -1),
                    max(0.0, v * 1.03 - 0.014),
                    lid(d) + 0.004,
                )
            )
        )
        rows.append(row)
    for one, two in pairwise(rows):
        for k in range(len(one) - 1):
            four = [one[k], two[k], two[k + 1], one[k + 1]]
            middle = sum(four, Vector()) / 4
            out = (
                middle.x - min(4.5, max(4.0, middle.x)),
                middle.y + 0.001,
                0.6 if k < 6 else 0.02,
            )
            for s in (1, -1):
                t.face([(p.x, s * p.y, p.z) for p in four], BLACK, (out[0], s * out[1], out[2]))
    rim = [row[-1] for row in rows]
    for a, b in pairwise(rim):
        four = [(a.x, a.y, a.z), (b.x, b.y, b.z), (b.x, -b.y, b.z), (a.x, -a.y, a.z)]
        t.face(four, BLACK.shaded(0.9).towards(SEAM, 0.5), (0, 0, 1))
    for x in (fore - 0.313, fore - 0.717):
        ring = [(0.0, 0.17), (0.022, 0.168), (0.024, 0.14), (0.006, 0.136)]
        t.turned((x, 0, high), (x, 0, 9), ring, FRAME, 32, caps=False)
        t.turned((x, 0, high), (x, 0, 9), [(0.007, 0.137), (0.007, 0.0)], SEAM, 24, caps=False)


def fittings(t: Train) -> None:
    """The nameplate, the plaque, the handrails, the ejector's pipe, the whistle and the safety valves."""
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        y = plan(3.388)
        with side(t, s):
            t.box((2.888, 3.888), (y - 0.01, y + 0.02), (2.636, 2.838), BRASS, 0.004)
            t.box((2.906, 3.87), (y + 0.01, y + 0.0215), (2.654, 2.82), JET)
            with t.fine():
                nut(t, (2.93, y + 0.0215, 2.737), (0, 1, 0), BRASS, 0.01)
                nut(t, (3.846, y + 0.0215, 2.737), (0, 1, 0), BRASS, 0.01)
        t.lettering(
            "MALLARD",
            name,
            s * (y + 0.0215),
            (3.388, 2.737),
            0.108,
            GOLD,
            "gill",
            length=0.8,
            bold=0.03,
            depth=0.006,
        )
        y = plan(-0.633)
        ring = plate_oval((0.118, 0.15))
        with side(t, s):
            for q, deep, paint in ((0.0, 0.018, BRONZE), (0.032, 0.021, Paint((70, 54, 34)))):
                t.sheet(
                    "side",
                    [(-0.633 + u, 2.664 + v) for u, v in ring(q)],
                    (y - 0.01, y + deep),
                    paint,
                )
            with t.fine():
                for k in range(26):
                    a = math.tau * k / 26
                    p = (-0.633 + 0.102 * math.cos(a), y + 0.018, 2.664 + 0.134 * math.sin(a))
                    heads(t, [p], (0, 1, 0), BRONZE.shaded(1.15), 0.013)
        for k, words in enumerate(("3 JULY 1938", "MALLARD", "126 MILES", "PER HOUR")):
            with t.fine():
                t.lettering(
                    words,
                    name,
                    s * (y + 0.021),
                    (-0.633, 2.73 - 0.044 * k),
                    0.022,
                    BRONZE,
                    "gill",
                    depth=0.002,
                )
        rail, posts = [], []
        for x in [VEE - 0.75 + 0.5 * k for k in range(19)]:
            if x < 4.1:
                p, n = spot(x, 3.4, s, 0.085)
                rail.append(p)
        for x, z in (
            (4.2, 3.4),
            (4.54, 3.345),
            (4.856, 3.22),
            (5.14, 3.053),
            (5.37, 2.873),
            (5.54, 2.7),
            (5.62, 2.6),
        ):
            rail.append(spot(x, z, s, 0.085)[0])
        for x in (-4.5, -3.23, -1.89, -0.53, 0.826, 2.183, 3.55, 4.54):
            z = 3.345 if x > 4.5 else 3.4
            posts.append((spot(x, z, s)[0], spot(x, z, s, 0.085)[0]))
        p, n = spot(5.62, 2.6, s)
        rail.append(p + n * 0.02)
        t.handrail(rail, posts, STEEL, 0.019)
        with t.fine():
            t.turned(
                p,
                p + n,
                [
                    (0.0, 0.032),
                    (0.012, 0.03),
                    (0.02, 0.018),
                    (0.085, 0.018),
                    (0.11, 0.03),
                    (0.135, 0.0),
                ],
                STEEL,
                12,
            )
    pipe = [spot(-5.1 + 0.6 * k, 3.123, 1, 0.075)[0] for k in range(15)]
    pipe.append(spot(3.5, 3.123, 1, 0.075)[0])
    t.pipe(pipe, 0.055, BLUE.shaded(1.04), 14, 0)
    p, n = spot(3.72, 3.123, 1)
    end = pipe[-1]
    t.pipe(
        [end, (3.66, end.y, end.z), (3.74, end.y - 0.03, end.z), tuple(p + n * 0.01)],
        0.06,
        BRASS,
        14,
        0.06,
    )
    t.turned(
        end,
        (9, end.y, end.z),
        [(-0.05, 0.057), (-0.05, 0.072), (0.02, 0.072), (0.02, 0.06)],
        BRASS,
        20,
        caps=False,
    )
    t.turned(p, p + n, [(0.0, 0.105), (0.022, 0.103), (0.026, 0.06)], BRASS, 24, caps=False)
    with t.fine():
        for q in around(p + n * 0.022, n, 0.083, 6):
            nut(t, q, n, BRASS, 0.012)
        for x in (-3.6, -1.9, -0.2, 1.5, 2.9):
            q, m = spot(x, 3.123, 1, 0.075)
            t.turned(
                (x - 0.03, q.y, q.z),
                (x + 9, q.y, q.z),
                [(0, 0.056), (0, 0.063), (0.06, 0.063), (0.06, 0.056)],
                BLUE.shaded(0.8),
                16,
                caps=False,
            )
        a, m = spot(4.16, 2.88, 1, 0.045)
        b, _ = spot(2.86, 2.885, 1, 0.045)
        t.pipe([a, b], 0.0085, STEEL, 7)
        t.ball(a, 0.024, BRASS, 12)
        t.tube(a, a - m * 0.045, 0.012, BRASS, 8)
        c, m = spot(2.76, 2.93, 1)
        t.turned(
            c,
            c + m,
            [
                (0, 0.05),
                (0.02, 0.05),
                (0.02, 0.034),
                (0.07, 0.034),
                (0.08, 0.02),
                (0.11, 0.02),
                (0.115, 0.0),
            ],
            BRASS,
            14,
            caps=False,
        )
        t.tube((2.62, c.y + 0.05, 2.93), (2.93, c.y + 0.05, 2.93), 0.022, BRASS, 10)
        t.tube((2.76, c.y + 0.05, 2.93), (2.76, c.y + 0.05, 3.03), 0.012, BRASS, 8)
    x, z = 4.995, skin(4.995, 2.0).z
    whistle = [
        (-0.03, 0.05), (0.015, 0.05), (0.02, 0.022), (0.075, 0.022), (0.085, 0.036), (0.1, 0.036), (0.11, 0.02), (0.13, 0.02), (0.15, 0.056),
        (0.185, 0.066), (0.205, 0.066), (0.21, 0.05), (0.25, 0.05), (0.25, 0.062), (0.42, 0.062), (0.44, 0.05), (0.45, 0.016), (0.49, 0.012), (0.5, 0.0),
    ]  # fmt: skip
    t.turned((x, 0, z), (x, 0, 9), whistle, BRASS, 24, caps=False)
    for x in (-3.729, -4.056):
        z = top(x)
        base = [
            (-0.02, 0.125),
            (0.02, 0.122),
            (0.03, 0.092),
            (0.075, 0.088),
            (0.082, 0.1),
            (0.1, 0.1),
            (0.108, 0.06),
            (0.125, 0.045),
            (0.13, 0.0),
        ]
        t.turned((x, 0, z), (x, 0, 9), base, BRASS, 28, caps=False)


def cab(t: Train) -> None:
    """Her cab: the V of its front with a window in each half, sides with two sliding windows in wood and cut away at the back,
    the roof, and what stands inside."""
    power = 2.6
    arch = lambda v: (
        EAVE + (RIDGE - 0.02 - EAVE) * max(0.0, 1 - (abs(v) / SIDE) ** power) ** (1 / power)
    )
    lean = (VEE - CAB[1]) / SIDE
    size = math.hypot(1.0, lean)
    turn = math.degrees(math.atan(lean))
    eye = [(1.0, 3.5), (1.27, 3.385), (1.3, 2.96), (1.2, 2.96), (1.09, 3.24)]
    hole = rounded([(v * size, z) for v, z in eye], 0.04, 4)
    ups = [SIDE * k / 12 for k in range(13)]
    wall = [(0.62 * size, foot(CAB[1])), (SIDE * size, foot(CAB[1]))]
    wall += [(v * size, arch(v) - 0.004) for v in reversed(ups)] + [(0.0, 2.6), (0.62 * size, 2.6)]
    a, b = CAB
    windows = [rounded(rect(u, v, 2.66, 3.24), 0.05, 4) for u, v in ((-6.8, -6.44), (-6.4, -6.04))]
    cut = [
        (a, 2.72),
        (a + 0.12, 2.7),
        (a + 0.27, 2.76),
        (a + 0.34, 2.9),
        (a + 0.35, 3.18),
        (a + 0.31, 3.32),
        (a + 0.2, EAVE - 0.03),
        (a, EAVE - 0.03),
    ]
    shape = [(a, foot(a)), (b, foot(b)), (b, EAVE), (a, EAVE), *reversed(cut)]
    with t.both_sides():
        with t.moved(VEE, 0.0, 0.0, turn):
            t.sheet("front", wall, (-0.03, 0.0), BLUE, [hole])
            t.sheet("front", wall, (-0.036, -0.031), ROOM, [hole])
            middle = Vector((sum(u for u, _ in hole), sum(v for _, v in hole))) / len(hole)
            inner = [tuple(middle + (Vector(p) - middle) * 0.86) for p in hole]
            t.sheet("front", hole, (-0.034, 0.008), BRASS.shaded(0.94), [inner])
            t.sheet("front", inner, (-0.014, -0.01), Paint((74, 86, 94), "window"))
        cab_side(t, shape, SIDE, BLUE, ROOM, windows, WOOD, thick=0.03, rim=0.045)
        with t.fine():
            for u in (-6.62, -6.22):
                t.box(
                    (u - 0.005, u + 0.005),
                    (SIDE - 0.024, SIDE - 0.012),
                    (2.7, 3.2),
                    WOOD.shaded(0.8),
                )
            t.box(
                (-6.86, -5.99), (SIDE - 0.01, SIDE + 0.012), (2.612, 2.632), BLUE.shaded(0.9), 0.004
            )
            line = [(CAB[0] + 1.354 * k / 8, crest(CAB[0] + 1.354 * k / 8)) for k in range(9)]
            t.bar([(x, SIDE + 0.016, z) for x, z in line], 0.03, 0.02, BLUE.shaded(0.7))
            heads(
                t,
                [(x + 0.05, SIDE, z - 0.05) for x, z in line[:-1]],
                (0, 1, 0),
                BLUE.shaded(1.12),
                0.011,
            )
            heads(
                t,
                spaced((b - 0.04, SIDE, 1.55), (b - 0.04, SIDE, 3.36), 0.14),
                (0, 1, 0),
                BLUE.shaded(1.12),
                0.011,
            )
        t.handrail(
            [(-6.93, SIDE + 0.05, 2.53), (-6.0, SIDE + 0.05, 2.53)],
            [((u, SIDE, 2.53), (u, SIDE + 0.05, 2.53)) for u in (-6.9, -6.03)],
            STEEL,
            0.014,
        )
        t.handrail(
            [(a + 0.05, SIDE + 0.055, 1.42), (a + 0.05, SIDE + 0.055, 2.9)],
            [((a + 0.05, SIDE, z), (a + 0.05, SIDE + 0.055, z)) for z in (1.48, 2.66)],
            STEEL,
            0.017,
        )
        t.sheet(
            "side",
            [
                (-6.42 + 0.085 * math.cos(q), 1.87 + 0.062 * math.sin(q))
                for q in [math.tau * k / 24 for k in range(24)]
            ],
            (SIDE - 0.01, SIDE + 0.008),
            BRASS,
        )
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        t.lettering(
            "4468", name, s * SIDE, (-6.45, 2.24), 0.315, GOLD, "gill", shade=SHADE, bold=0.02
        )
        with t.fine():
            t.lettering(
                "DONCASTER",
                name,
                s * (SIDE + 0.008),
                (-6.42, 1.885),
                0.02,
                JET,
                "gill",
                depth=0.001,
            )
            t.lettering(
                "No 1870 1938",
                name,
                s * (SIDE + 0.008),
                (-6.42, 1.85),
                0.018,
                JET,
                "gill",
                depth=0.001,
            )
    angles = [math.pi * k / 28 for k in range(29)]

    def over(w: float, high: float) -> list[tuple[float, float]]:
        sign = lambda c: 1 if c >= 0 else -1
        return [
            (
                sign(math.cos(q)) * w * abs(math.cos(q)) ** (2 / power),
                EAVE - 0.02 + (high - EAVE + 0.02) * math.sin(q) ** (2 / power),
            )
            for q in angles
        ]

    outer, inner_ = over(SIDE + 0.03, RIDGE), over(SIDE - 0.0, RIDGE - 0.03)
    rows = []
    for share in (0.0, 0.25, 0.5, 0.75, 1.0):
        row = []
        for v, z in [*outer, *reversed(inner_)]:
            tip = VEE + 0.118 - lean * abs(v)
            row.append((a - 0.174 + (tip - a + 0.174) * share, v, z))
        rows.append(row)
    t.loft(rows, BLUE.shaded(0.8))
    t.box((-6.957, -6.56), (-0.36, 0.36), (RIDGE - 0.02, RIDGE + 0.035), BLUE.shaded(0.72), 0.012)
    with t.fine():
        for y in (-0.38, 0.38):
            t.box(
                (-6.98, -6.1),
                (y - 0.012, y + 0.012),
                (RIDGE - 0.03, RIDGE + 0.028),
                BLUE.shaded(0.6),
                0.004,
            )
        for x in (a - 0.12, -6.4):
            heads(
                t, [(x, v, z + 0.001) for v, z in outer[2:-2]], (0, 0, 1), BLUE.shaded(0.95), 0.011
            )
    cab_floor(t, (-7.26, -5.95), 1.3, 1.42, FLOOR)
    backhead(t, -5.97, 2.85, 0.98, 1.42, driver=1, plate=None)
    for y in (-1.06, 1.06):
        seat(t, -6.7, y, 1.42, 0.55)


def front(t: Train) -> None:
    """The front under her nose: the number, the lamp irons, the hinges of the doors, the buffers, the coupling and the hose."""
    x = NOSE
    for words, y, high, z in (
        ("N", -0.56, 0.17, 1.245),
        ("o", -0.43, 0.115, 1.275),
        ("4468", 0.13, 0.17, 1.245),
    ):
        t.lettering(words, "front", x, (y, z), high, GOLD, "gill", shade=SHADE, bold=0.045)
    t.box((x, x + 0.004), (-0.47, -0.39), (1.165, 1.18), GOLD)
    t.lettering("CLASS", "front", x, (-0.46, 1.05), 0.062, WHITE, "gill", bold=0.03)
    t.lettering("A4", "front", x, (0.38, 1.05), 0.062, WHITE, "gill", bold=0.03)
    with t.fine():
        for u in (-0.4, 0.0, 0.4):
            p, n = skin(6.824, 2.0), outward(6.824, 1.7)
            q = Vector((6.83, u, p.z - 0.004 - 0.03 * (u / 0.4) ** 2)) + n * 0.008
            t.tube((q.x, u - 0.055, q.z), (q.x, u + 0.055, q.z), 0.013, FORGED, 8)
        rows_ = [(x, u, z) for u in (-0.66, 0.66) for z in (0.98, 1.08, 1.18, 1.28)]
        rows_ += [(x, u, 0.955) for u in (-0.5, -0.3, 0.3, 0.5)]
        heads(t, rows_, (1, 0, 0), BLACK.shaded(1.5), 0.012)
    z = skin(5.52, 2.0).z
    for u, y, high in (
        (5.52, 0.0, z),
        (6.79, 0.0, 1.655),
        (6.45, 1.02, crest(6.45)),
        (6.45, -1.02, crest(6.45)),
    ):
        t.box((u, u + 0.018), (y - 0.03, y + 0.03), (high - 0.02, high + 0.23), STEEL, 0.004)
        t.box((u, u + 0.12), (y - 0.03, y + 0.03), (high - 0.004, high + 0.012), STEEL, 0.004)
    for s in (1, -1):
        y, z = s * 0.8626, 1.148
        t.turned(
            (6.35, y, z),
            (9, y, z),
            [(0.0, 0.24), (0.12, 0.215), (0.26, 0.17), (0.36, 0.14), (0.46, 0.13)],
            BLUE,
            32,
            caps=False,
        )
        buffer(t, 6.74, y, z, 1, BLUE, STEEL, 0.62, 0.285, 0.19)
    t.box((6.483, 6.87), (-0.7, 0.7), (0.7, 0.925), FRAME, 0.01)
    screw_coupling(t, 6.89, 1.05, 1, FORGED, STEEL)
    hose(
        t,
        [
            (6.89, -0.34, 0.82),
            (6.98, -0.37, 0.92),
            (7.04, -0.46, 0.93),
            (7.06, -0.55, 0.8),
            (7.04, -0.54, 0.6),
            (6.98, -0.47, 0.44),
        ],
        0.043,
        Paint((128, 128, 124), "matte"),
    )
    with t.both_sides():
        t.sheet(
            "front",
            [(0.8, 0.16), (0.86, 0.16), (0.98, 0.5), (0.98, 0.85), (0.84, 0.85), (0.84, 0.52)],
            (6.15, 6.2),
            STEEL,
        )
        t.sheet(
            "front",
            [(0.3, 0.62), (0.68, 0.62), (0.68, 0.95), (0.3, 0.95)],
            (6.32, 6.34),
            Paint((34, 52, 92), "paint"),
        )
        for k, (y, z) in enumerate(((1.262, 0.6), (1.235, 0.545), (1.262, 0.545))):
            path = [
                (3.68 + 0.36 * k, 1.22, 0.86),
                (3.68 + 0.36 * k, y, z + 0.12),
                (3.78 + 0.36 * k, y, z),
                (6.1, y, z),
                (6.16, y - 0.02, z - 0.02),
                (6.2, y - 0.05, z - 0.09),
            ]
            t.pipe(path, 0.0165, COPPER, 9, 0.05)
        with t.fine():
            for x in (4.62, 5.34, 6.09):
                t.box((x - 0.018, x + 0.018), (1.215, 1.285), (0.515, 0.63), BRASS, 0.004)


def motion(t: Train) -> None:
    """Her wheels and what shows of the motion under the valances, the bogie, the brakes, the frames and the truck under her cab."""
    for x in AXLES:
        driven = x == AXLES[1]
        t.wheels(
            x, R, RED, 20, TREAD, RIM, spoke=(0.06, 0.04), boss=0.17, crank=THROW, angle=ANGLE, left=120.0,
            weight=(70 if driven else 55, 0.18 if driven else 0.13), pin=0.32 if driven else 0.09, sides=64, thick=0.07,
        )  # fmt: skip
    m = Motion(
        AXLES,
        R,
        THROW,
        ANGLE,
        AXLES[1],
        (3.82, 4.7, 1.06, 1.176, 0.3),
        3.45,
        left=120.0,
        paint=ROD,
        ground=FRAME,
    )
    m.coupling(t, 0.052, 0.12, 0.125)
    m.connecting(t, 1.0, 0.065, (0.15, 0.105), (0.16, 0.1))
    m.crossheads(t, 1.05, (2.5, 3.82), 0.17, 0.11, 0.05, single=True, plate=FRAME, carried=2.46)
    m.cylinders(t, BLACK, STEEL, (0.0, 0.02, 0.4, 0.16))
    m.walschaerts(t, 1.17, (1.7, 1.45), 1.576, tall=0.5, drop=0.4)
    brakes(t, AXLES, R, hung=0.5, pull=0.3)
    for x in (AXLES[2], AXLES[1]):
        sand_pipe(t, x, 1.3, R, 1)
    for x in BOGIE:
        t.wheels(
            x, 0.482, RED, 10, TREAD, RIM, spoke=(0.05, 0.036), boss=0.1, sides=44, thick=0.055
        )
    with t.both_sides():
        shape = [
            (3.26, 0.4), (3.44, 0.34), (3.72, 0.34), (3.96, 0.5), (5.18, 0.5), (5.42, 0.34), (5.7, 0.34), (5.88, 0.4), (5.88, 0.62),
            (5.16, 0.74), (4.0, 0.74), (3.26, 0.62),
        ]  # fmt: skip
        t.sheet("side", shape, (0.585, 0.615), FRAME)
        for x in BOGIE:
            t.box((x - 0.12, x + 0.12), (0.5, 0.66), (0.36, 0.62), FRAME, 0.01)
    t.box((-6.8, 6.5), (-0.56, 0.56), (0.62, 1.32), FRAME, 0.01)
    t.box((-4.2, 5.0), (-0.56, 0.56), (1.32, 1.95), FRAME, 0.01)
    t.wheels(-5.823, 0.557, RED, 10, TREAD, RIM, spoke=(0.055, 0.04), boss=0.12, sides=48)
    with t.both_sides():
        truck = [
            (-6.66, 0.98),
            (-6.4, 0.72),
            (-6.08, 0.66),
            (-6.0, 0.4),
            (-5.646, 0.4),
            (-5.56, 0.66),
            (-5.24, 0.72),
            (-4.99, 0.98),
            (-4.99, 1.16),
            (-6.66, 1.16),
        ]
        t.sheet("side", truck, (1.17, 1.2), FRAME, bevel=0.004)
        t.box((-5.98, -5.666), (1.17, 1.36), (0.38, 0.74), FRAME.shaded(1.15), 0.014)
        t.box((-5.94, -5.706), (1.35, 1.375), (0.44, 0.68), FRAME.shaded(1.35), 0.01)
        for k in range(8):
            half = 0.62 - 0.05 * k
            t.box(
                (-5.823 - half, -5.823 + half),
                (1.24, 1.33),
                (0.94 - 0.022 * k, 0.957 - 0.022 * k),
                FRAME.shaded(1.2 if k % 2 else 0.9),
            )
        t.box((-5.88, -5.766), (1.22, 1.35), (0.74, 0.98), FRAME.shaded(1.15), 0.01)
        body = [
            (0.0, 0.0),
            (0.0, 0.05),
            (0.04, 0.05),
            (0.05, 0.075),
            (0.2, 0.08),
            (0.26, 0.055),
            (0.42, 0.045),
            (0.44, 0.065),
            (0.48, 0.065),
            (0.48, 0.0),
        ]
        t.turned((-6.78, 1.12, 0.92), (0, 1.12, 0.92), body, BRASS.shaded(0.7), 18, caps=False)
        t.pipe(
            [(-6.3, 1.12, 0.92), (-4.8, 1.12, 0.92), (-4.6, 1.1, 1.05), (-3.95, 1.05, 1.08)],
            0.026,
            COPPER.shaded(0.8),
            9,
            0.1,
        )
        t.pipe(
            [(-6.66, 1.12, 0.85), (-6.66, 1.12, 0.62), (-7.1, 1.1, 0.62), (-7.26, 1.05, 0.7)],
            0.032,
            FORGED,
            9,
            0.08,
        )
        with t.fine():
            t.pipe(
                [(-6.62, 1.2, 0.98), (-6.62, 1.26, 1.1), (-6.62, 1.26, 1.25)], 0.012, STEEL, 7, 0.03
            )
    steps(t, -7.05, 1.27, (0.47, 0.86), 1.24, FRAME)


def engine() -> Train:
    """No. 4468 without her tender."""
    t = Train()
    casing(t)
    valances(t)
    funnel(t)
    fittings(t)
    cab(t)
    front(t)
    motion(t)
    t.grime(0.2, 1.0, soot=0.05, chimney=4.3)
    t.drop_hidden(20.0)
    return t


WHEELS = (3.095, 1.218, -0.741, -2.631)


def tender() -> Train:
    """Her eight-wheeled tender, its sides rounded in at the top as her cab's roof is."""
    t = Train()
    a, b, y, dark = -3.6, 3.99, 1.374, -1.42
    bend = [math.pi / 2 * k / 12 for k in range(13)]
    curve = [(y - 0.4 * (1 - math.cos(q)) ** 0.9, 3.44 + 0.5 * math.sin(q)) for q in bend]
    outer = [(y, 1.22), *curve]
    inner = [(u - 0.022, v - 0.006) for u, v in reversed(curve)] + [(y - 0.022, 1.22)]
    hidden = BLUE.shaded(0.55)
    for s in (1, -1):
        name = "left" if s > 0 else "right"
        for line, paint, way in (
            (outer, BLUE, 1),
            (inner, hidden, -1),
            ([outer[-1], inner[0]], BLUE, 0),
        ):
            for (u, v), (p, q) in pairwise(line):
                normal = (0, way * s * abs(q - v), abs(p - u) * way) if way else (0, 0, 1)
                t.face([(a, s * u, v), (b, s * u, v), (b, s * p, q), (a, s * p, q)], paint, normal)
        with side(t, s):
            t.tube((b + 0.03, 1.33, 1.31), (b + 0.03, 1.33, 3.3), 0.017, STEEL, 10)
            with t.fine():
                t.box((a, b), (y - 0.002, y + 0.012), (1.2, 1.232), BLUE.shaded(0.7), 0.003)
                for z in (1.28, 3.4):
                    heads(
                        t,
                        spaced((a + 0.06, y, z), (b - 0.06, y, z), 0.13),
                        (0, 1, 0),
                        BLUE.shaded(1.12),
                        0.011,
                    )
                for x in (-1.72, 0.18, 2.08):
                    t.box(
                        (x - 0.004, x + 0.004),
                        (y - 0.002, y + 0.003),
                        (1.24, 3.43),
                        BLUE.shaded(0.55),
                    )
                    for u in (-0.035, 0.035):
                        heads(
                            t,
                            spaced((x + u, y, 1.36), (x + u, y, 3.32), 0.13),
                            (0, 1, 0),
                            BLUE.shaded(1.12),
                            0.011,
                        )
        for letter, x in zip("LNER", (-2.2, -0.6, 1.0, 2.59), strict=True):
            t.lettering(
                letter,
                name,
                s * y,
                (0.195 - s * (x - 0.195) if s > 0 else x, 2.42),
                0.4,
                GOLD,
                "gill",
                shade=SHADE,
                bold=0.02,
            )
    section = [*outer, *((-u, v) for u, v in reversed(outer))]
    t.sheet("front", section, (a - 0.012, a + 0.012), BLUE, bevel=0.01)
    plate = [(1.3, 1.22), (1.3, 3.5), (0.93, 3.9), (-0.93, 3.9), (-1.3, 3.5), (-1.3, 1.22)]
    t.sheet("front", plate, (b - 0.05, b - 0.02), ROOM.shaded(0.8), [rect(-0.45, 0.45, 1.45, 2.3)])
    t.sheet(
        "front",
        [(1.34, 3.3), (0.99, 3.93), (-0.99, 3.93), (-1.34, 3.3)],
        (dark - 0.02, dark + 0.02),
        BLUE.shaded(0.8),
    )
    deck = 3.71
    t.box((a, dark), (-1.27, 1.27), (deck - 0.03, deck), FRAME)
    t.box((dark, b - 0.04), (-1.33, 1.33), (3.0, 3.3), JET)
    x = -2.75
    t.turned(
        (x, 0.0, deck),
        (x, 0.0, 9),
        [(0.0, 0.34), (0.05, 0.34), (0.055, 0.3), (0.17, 0.3), (0.19, 0.27), (0.2, 0.0)],
        FRAME.shaded(1.15),
        36,
        caps=False,
    )
    t.turned(
        (-1.95, 0.0, deck),
        (-1.95, 0.0, 9),
        [(0.0, 0.22), (0.05, 0.215), (0.12, 0.17), (0.16, 0.1), (0.17, 0.0)],
        FRAME.shaded(1.1),
        28,
        caps=False,
    )
    with t.fine():
        for p in around((x, 0, deck + 0.055), (0, 0, 1), 0.32, 12):
            nut(t, p, (0, 0, 1), FRAME.shaded(1.3), 0.016)
        t.pipe(
            [
                (x - 0.12, -0.27, deck + 0.19),
                (x - 0.12, -0.27, deck + 0.24),
                (x - 0.12, 0.27, deck + 0.24),
                (x - 0.12, 0.27, deck + 0.19),
            ],
            0.012,
            FORGED,
            7,
            0.02,
        )
        t.handwheel((-3.3, 0.55, deck + 0.17), (0, 0, 1), 0.12, FORGED, 4)
        t.tube((-3.3, 0.55, deck), (-3.3, 0.55, deck + 0.17), 0.02, FORGED, 8)
        for u in (-3.45, -2.3, -1.55):
            heads(
                t,
                spaced((u, -0.95, deck), (u, 0.95, deck), 0.13),
                (0, 0, 1),
                FRAME.shaded(1.4),
                0.011,
            )
    gresley_frame(t, WHEELS, (-3.52, 3.93), FRAME)
    for x in WHEELS:
        t.wheels(x, 0.61, RED, 10, TREAD, RIM, spoke=(0.055, 0.04), boss=0.12, sides=44)

    def heap(x: float, y: float) -> float:
        along = max(0.0, 1 - ((x - 1.35) / 2.85) ** 2)
        return 3.42 + 0.68 * along**0.5 * max(0.0, 1 - (y / 1.3) ** 2) ** 0.7

    t.coal((dark + 0.05, b - 0.08), (-1.2, 1.2), heap, 45, (0.07, 0.16), COAL)
    brakes(t, WHEELS, 0.61, hung=0.4, pull=0.28)
    steps(t, 3.72, 1.24, (0.44, 0.83), 1.0, FRAME)
    t.box((-3.5, 3.85), (-0.56, 0.56), (0.7, 1.2), FRAME, 0.01)
    back = -3.68
    t.box((back, back + 0.07), (-1.34, 1.34), (0.86, 1.36), VERMILION, 0.004)
    for s in (1, -1):
        buffer(t, back, s * 0.8626, 1.12, -1, BLACK, STEEL, 0.64, 0.25, 0.2)
        t.tube((a - 0.06, s * 1.24, 1.6), (a - 0.06, s * 1.24, 3.1), 0.016, STEEL, 10)
        for y_, z in ((0.55, 1.62), (1.05, 1.62)):
            t.box((a - 0.09, a), (s * y_ - 0.03, s * y_ + 0.03), (z - 0.012, z), STEEL, 0.003)
            t.box((a - 0.09, a - 0.074), (s * y_ - 0.03, s * y_ + 0.03), (z, z + 0.2), STEEL, 0.003)
    with t.fine():
        heads(
            t,
            [(back, u, z) for u in (-1.26, -0.62, 0.62, 1.26) for z in (0.93, 1.29)],
            (-1, 0, 0),
            VERMILION,
            0.016,
        )
        for z in (1.45, 2.42, 3.4):
            heads(
                t,
                spaced((a - 0.012, -1.3, z), (a - 0.012, 1.3, z), 0.13),
                (-1, 0, 0),
                BLUE.shaded(1.12),
                0.011,
            )
        for u in (0.72, 1.02):
            t.tube((a - 0.07, u, 1.5), (a - 0.07, u, 3.62), 0.015, STEEL, 8)
            for z in (1.52, 3.6):
                t.tube((a, u, z), (a - 0.07, u, z), 0.012, STEEL, 7)
        for k in range(7):
            t.tube(
                (a - 0.07, 0.72, 1.62 + 0.3 * k), (a - 0.07, 1.02, 1.62 + 0.3 * k), 0.012, STEEL, 8
            )
        t.lettering("5642", "back", a - 0.014, (-0.2, 2.0), 0.07, WHITE, "gill", depth=0.002)
    screw_coupling(t, back - 0.01, 1.1, -1, FORGED, STEEL)
    hose(t, [(-3.7, 0.36, 1.4), (-3.8, 0.36, 1.2), (-3.8, 0.33, 0.86), (-3.75, 0.27, 0.68)], 0.034)
    t.grime(0.2, 1.0)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_a4", engine), ("tnd_a4", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
