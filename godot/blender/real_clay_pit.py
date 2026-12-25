"""The clay pit, after the brickworks' pits dug by hand, in the red and grey clays of Krasiejów near Opole, in metres: a hole in the
meadow, cut down in steps as high as a man with a pond at its bottom, and a ramp left standing along its back, up which an engine
hauls the tubs on a rope to the heaps beside it.

The hole is a real one, drawn below the ground and brought up by `Place.sunk`. The front, -y, looks to the lower left of the
picture. It takes two sixths of a cell and never turns.
"""

import math
import random
from itertools import pairwise

from mathutils import Vector, noise
from real_kit import (
    GREY_TIMBER,
    IRON_GREY,
    SKIN,
    TIMBER,
    Place,
    like,
    off_line,
    weathered,
)
from train_kit import Outline, Paint
from train_people import BROWN_HAIR, GREY_HAIR, STRAW, Look

SOIL = like((92, 74, 58), "clayface")
LOAM = like((178, 144, 104), "clayface")
RED = like((182, 112, 86), "clayface")
GREY = like((160, 150, 130), "clayface")
DARK_RED = like((154, 100, 84), "clayface")
DEEP = like((134, 108, 94), "clayface")
BEDS = ((-0.28, SOIL), (-0.80, LOAM), (-2.05, RED), (-2.42, GREY), (-3.55, DARK_RED), (-99.0, DEEP))
"""What the clay is like down to each depth."""
TROD = like((188, 134, 104), "earth")
WET = like((140, 98, 80), "earth")
CLOD = like((178, 110, 82))
HEAP = like((178, 112, 86), "clayface")
POND = like((112, 104, 78), "paint")
SKY = like((158, 184, 180), "paint")
MUDDY = like((132, 92, 72), "paint")
EARTH = like((160, 128, 102), "earth")
TUB = like((104, 128, 96))
"""A touch of the green that common goods, such as clay, have everywhere in the game."""
RUSTY = like((116, 88, 70))
RAIL = like((112, 100, 92))
IRON_ROOF = like((138, 104, 88), "ribbed")
BOARDS = like((146, 122, 98), "boards")

MIDDLE, HALF = (-2.2, 0.6), (8.5, 6.2)
STEPS = 84
DEPTH = 4.4


def clay_pit() -> None:
    b = Place()
    rim = outline()
    with b.sunk([(p.x, p.y) for p in rim]):
        terraces(b, rim)
        ramp(b)
        pond(b)
        diggers(b)
    head(b)
    engine_house(b)
    heaps(b)
    ground(b, rim)
    fringe(b, rim)
    b.drop_far_sides()
    b.save("clay_pit")


def outline() -> list[Vector]:
    """The edge of the hole, bending in nowhere, in even steps, anticlockwise from its right end."""
    spots = []
    for k in range(180):
        t = math.tau * k / 180
        r = 1.0 + 0.055 * noise.noise(Vector((math.cos(t) * 1.3, math.sin(t) * 1.3, 4.0)))
        c, s = math.cos(t), math.sin(t)
        # a little squarer than round
        fat = (abs(c) ** 2.6 + abs(s) ** 2.6) ** (-1 / 2.6)
        spots.append((MIDDLE[0] + HALF[0] * r * fat * c, MIDDLE[1] + HALF[1] * r * fat * s))
    hull = _hull(spots)
    run = [0.0]
    ring = [Vector((*p, 0.0)) for p in (*hull, hull[0])]
    for p, q in pairwise(ring):
        run.append(run[-1] + (q - p).length)
    out = []
    for i in range(STEPS):
        s = run[-1] * i / STEPS
        k = next(k for k in range(len(run) - 1) if run[k + 1] >= s)
        out.append(ring[k].lerp(ring[k + 1], (s - run[k]) / (run[k + 1] - run[k])))
    return out


def _hull(spots: Outline) -> Outline:
    spots = sorted(set(spots))

    def half(points: Outline) -> Outline:
        kept: Outline = []
        for p in points:
            while len(kept) > 1 and (kept[-1][0] - kept[-2][0]) * (p[1] - kept[-2][1]) <= (
                kept[-1][1] - kept[-2][1]
            ) * (p[0] - kept[-2][0]):
                kept.pop()
            kept.append(p)
        return kept[:-1]

    return half(spots) + half(spots[::-1])


# Down the side of the hole: how far in from its rim and how deep each row lies, by how many of the two steps it lies further in, and
# whether a step to stand on lies between it and the next one down.
ROWS = (
    (0.00, 0, 0.0, False), (0.05, 0, -0.30, False), (0.13, 0, -0.80, False), (0.21, 0, -1.15, False), (0.30, 0, -1.50, True),
    (0.30, 1, -1.56, False), (0.38, 1, -1.95, False), (0.46, 1, -2.40, False), (0.60, 1, -2.95, True),
    (0.60, 2, -3.02, False), (0.72, 2, -3.50, False), (0.80, 2, -3.95, False), (0.92, 2, -DEPTH, False),
)  # fmt: skip


def bedded(ring: list[Vector], run: list[float]) -> Paint:
    """The clay of a face by how deep it lies, one bed going over into the next in a line that wanders."""
    depth = [
        p.z
        + 0.16 * noise.noise(Vector((s * 0.45, 1.0, 6.0)))
        + 0.07 * noise.noise(Vector((s * 1.7, p.z, 2.0)))
        for p, s in zip(ring, run, strict=True)
    ]
    mean = sum(depth) / len(depth)
    k = min(range(len(BEDS) - 1), key=lambda k: abs(BEDS[k][0] - mean))
    floor, over, under = BEDS[k][0], BEDS[k][1], BEDS[k + 1][1]
    return over._replace(
        under=under.rgb, bare=tuple(max(0.0, min(1.0, 0.5 + (floor - d) / 0.24)) for d in depth)
    )


def terraces(b: Place, rim: list[Vector]) -> None:
    """Three faces cut one below the other with the steps the men stand on between them, each cut a spade's reach at a time, so that
    they run in and out."""
    n = len(rim)
    rng = random.Random(14)
    long = sum((rim[(i + 1) % n] - rim[i]).length for i in range(n))
    each = long / n
    bays = [[rng.uniform(-0.26, 0.26) for _ in range(60)] for _ in range(3)]
    ways = []
    for i in range(n):
        along = (rim[(i + 1) % n] - rim[i - 1]).normalized()
        ways.append(Vector((-along.y, along.x, 0)))

    def spot(i: int, k: int) -> Vector:
        i %= n
        back, step, deep, _ = ROWS[k]
        s = i * each
        wide = 0.0
        if step >= 1:
            wide += 1.25 + 0.75 * noise.noise(Vector((s * 0.13, 3.0, 8.0)))
        if step >= 2:
            wide += 1.15 + 0.7 * noise.noise(Vector((s * 0.15, 9.0, 2.0)))
        cut = bays[step][int(s / (1.5 + 0.35 * step)) % 60] * (deep < -0.2)
        rough = 0.07 * noise.noise(Vector((s * 1.4, deep * 1.6, 5.0))) * (deep < -0.2)
        z = deep + (
            0.09 * noise.noise(Vector((s * 0.8, deep * 2.0, 11.0))) if 0 > deep > -DEPTH else 0.0
        )
        p = rim[i] + ways[i] * (back + wide + cut + rough)
        return Vector((p.x, p.y, z))

    old = weathered(6.0, 0.09, 0.07, 1.9)
    for i in range(n):
        for k in range(len(ROWS) - 1):
            flat = ROWS[k][3]
            rows = 1 if not flat else 2
            for r in range(rows):
                corners = []
                for j, m in ((i, r + 1), (i + 1, r + 1), (i + 1, r), (i, r)):
                    corners.append(spot(j, k).lerp(spot(j, k + 1), m / rows))
                spots = ()
                if not flat:
                    spots = [
                        ((j * each) / 8.0, -q.z / 8.0)
                        for j, q in zip((i, i + 1, i + 1, i), corners, strict=True)
                    ]
                tints = [old(q) for q in corners]
                paint = TROD if flat else bedded(corners, [j * each for j in (i, i + 1, i + 1, i)])
                b.facing(corners, paint, Vector((0, 0, 1)) if flat else ways[i], spots, tints)
    # the floor, wet round its pond
    foot = [spot(i, len(ROWS) - 1) for i in range(n)]
    middle = sum(foot, Vector()) / n
    rings = 6
    for i in range(n):
        for r in range(rings):
            corners = []
            for j, m in ((i, r), (i + 1, r), (i + 1, r + 1), (i, r + 1)):
                p = foot[j % n].lerp(middle, m / rings)
                p.z = (
                    -DEPTH
                    - 0.05 * m / rings
                    + 0.05 * noise.noise(Vector((p.x * 0.8, p.y * 0.8, 3.0))) * (m > 0)
                )
                corners.append(p)
            if r == rings - 1:
                corners = corners[:3]
            b.facing(corners, WET, (0, 0, 1), (), [old(q) * 0.95 for q in corners])


# The ramp

LOW, TOP = Vector((-6.3, 2.1, -DEPTH)), Vector((4.6, 4.85, 0.0))


def on_ramp(t: float) -> Vector:
    return LOW.lerp(TOP, t)


def ramp(b: Place) -> None:
    """A tongue of clay left standing along the back when the rest was dug away, rails up its middle."""
    way = (TOP - LOW) * Vector((1, 1, 0))
    way.normalize()
    side = Vector((-way.y, way.x, 0))
    n = 22
    old = weathered(16.0, 0.09, 0.07, 1.6)

    def at(t: float, across: float, drop: float) -> Vector:
        p = on_ramp(t)
        rough = 0.12 * noise.noise(Vector((t * 9.0, across, drop)))
        return p + side * (across * (1.0 + rough * 0.4)) - Vector((0, 0, drop))

    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        for a, c in ((-0.95, 0.0), (0.0, 0.95)):
            ring = [at(t0, a, 0.0), at(t1, a, 0.0), at(t1, c, 0.0), at(t0, c, 0.0)]
            b.facing(ring, TROD, (0, 0, 1), (), [old(q) for q in ring])
        for s in (-1, 1):
            tall = [
                (0.0, 0.95),
                (0.4, 1.05),
                (0.85, 1.17),
                (1.35, 1.3),
                (1.9, 1.43),
                (2.6, 1.6),
                (3.4, 1.78),
                (DEPTH + 0.2, 2.0),
            ]
            for (d0, w0), (d1, w1) in pairwise(tall):
                low = on_ramp((t0 + t1) / 2).z
                if low - d0 < -DEPTH - 0.1:
                    continue
                ring = [
                    at(t0, s * w1, d1),
                    at(t1, s * w1, d1),
                    at(t1, s * w0, d0),
                    at(t0, s * w0, d0),
                ]
                run = [(q - LOW).dot(way) for q in ring]
                spots = [(u / 8.0, -q.z / 8.0) for u, q in zip(run, ring, strict=True)]
                b.facing(
                    ring,
                    bedded(ring, [u + 40 for u in run]),
                    side * s + Vector((0, 0, 0.2)),
                    spots,
                    [old(q) for q in ring],
                )
    track(b, on_ramp(-0.02) + Vector((0, 0, 0.03)), on_ramp(1.0) + Vector((0, 0, 0.03)))
    floor = [
        Vector((-8.4, 0.2, -DEPTH + 0.05)),
        Vector((-7.7, 1.4, -DEPTH + 0.05)),
        on_ramp(-0.02) + Vector((0, 0, 0.06)),
    ]
    for a, c in pairwise(floor):
        track(b, a, c)
    turn = math.degrees(math.atan2(way.y, way.x))
    lean = math.degrees(math.atan2(DEPTH, ((TOP - LOW) * Vector((1, 1, 0))).length))
    for t, load, seed in ((0.60, 1.0, 1), (0.045, 0.7, 2)):
        p = on_ramp(t) + Vector((0, 0, 0.14))
        with b.moved(p.x, p.y, p.z, turn), b.moved(turn=-lean, axis="Y"):
            tub(b, load, seed)
    with b.slight():
        b.tube(
            on_ramp(0.66) + Vector((0, 0, 0.42)),
            on_ramp(1.0) + Vector((0, 0, 0.35)),
            0.022,
            IRON_GREY.shaded(1.3),
            4,
        )


def track(b: Place, a: Vector, c: Vector, gauge: float = 0.55) -> None:
    rng = random.Random(int(abs(a.x) * 10))
    way = c - a
    along = way.normalized()
    side = along.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(along)
    n = max(1, round(way.length / 0.62))
    with b.slight():
        for k in range(n):
            p = a + way * (k + 0.5) / n
            half, wide = 0.45 + rng.uniform(-0.04, 0.04), along * 0.075
            wood = GREY_TIMBER.varied(rng, 0.2)
            top = [
                p - side * half - wide + up * 0.07,
                p + side * half - wide + up * 0.07,
                p + side * half + wide + up * 0.07,
                p - side * half + wide + up * 0.07,
            ]
            b.face(top, wood, up)
            for i in range(4):
                u, v = top[i], top[(i + 1) % 4]
                b.face(
                    [u, v, v - up * 0.07, u - up * 0.07],
                    wood.shaded(0.75),
                    (u + v) / 2 - p - up * 0.07,
                )
        for off in (-gauge / 2, gauge / 2):
            b.bar(
                [a + side * off + up * 0.11, c + side * off + up * 0.11],
                0.045,
                0.09,
                RAIL,
                tuple(up),
            )


def tub(b: Place, load: float, seed: int) -> None:
    """A clay tub: a box of boards bound with iron, wider at its top, on four small wheels; it stands about the origin on its rails
    and runs along x."""
    rng = random.Random(seed)
    wood = TUB.varied(rng, 0.1)
    low, high = (0.5, 0.34, 0.34), (0.66, 0.5, 0.98)
    with b.slight():
        for x in (-0.36, 0.36):
            for y in (-0.275, 0.275):
                b.turned(
                    (x, y - 0.035, 0.16), (x, 1, 0.16), [(0.0, 0.16), (0.07, 0.16)], IRON_GREY, 9
                )
        b.box((-0.58, 0.58), (-0.24, 0.24), (0.24, 0.35), RUSTY)
    for turn, (x0, y0), (x1, y1) in (
        (0, low[:2], high[:2]),
        (180, low[:2], high[:2]),
        (90, low[1::-1], high[1::-1]),
        (270, low[1::-1], high[1::-1]),
    ):
        with b.moved(turn=turn):
            for k in range(3):
                s, t = k / 3, (k + 1) / 3 - 0.02
                z0, z1 = low[2] + (high[2] - low[2]) * s, low[2] + (high[2] - low[2]) * t
                a, c = x0 + (x1 - x0) * s, x0 + (x1 - x0) * t
                e, f = y0 + (y1 - y0) * s, y0 + (y1 - y0) * t
                b.face(
                    [(-a, -e, z0), (a, -e, z0), (c, -f, z1), (-c, -f, z1)],
                    wood.varied(rng, 0.09),
                    (0, -1, 0),
                )
            b.face(
                [
                    (-x1, -y1 + 0.04, high[2]),
                    (x1, -y1 + 0.04, high[2]),
                    (x0, -y0 + 0.04, low[2]),
                    (-x0, -y0 + 0.04, low[2]),
                ],
                wood.shaded(0.55),
                (0, 1, 0),
            )
            b.box(
                (-x1 - 0.02, x1 + 0.02),
                (-y1 - 0.02, -y1 + 0.03),
                (high[2] - 0.04, high[2] + 0.03),
                RUSTY,
            )
    if load:
        with b.moved(0, 0, 0.42 + 0.5 * load):
            lumps(b, (0.52, 0.38), 0.24, seed)


def lumps(b: Place, reach: tuple[float, float], high: float, seed: int, many: int = 16) -> None:
    """Clay as it comes off the spade: blocks thrown on one another."""
    rng = random.Random(seed + 40)
    b.box((-reach[0], reach[0]), (-reach[1], reach[1]), (-0.1, 0.02), CLOD.shaded(0.7))
    for k in range(many):
        t, r = 2.39996 * k + rng.uniform(-0.3, 0.3), math.sqrt((k + 0.5) / many)
        u, v = reach[0] * 0.86 * r * math.cos(t), reach[1] * 0.86 * r * math.sin(t)
        with (
            b.moved(u, v, high * (1 - r * r) * 0.8, rng.uniform(0, 360)),
            b.moved(turn=rng.uniform(-35, 35), axis="X"),
        ):
            size = rng.uniform(0.09, 0.14)
            b.box(
                (-size * 1.3, size * 1.3),
                (-size, size),
                (-size * 0.7, size * 0.7),
                CLOD.varied(rng, 0.16),
                0.02,
                CLOD.shaded(1.15),
            )


def pond(b: Place) -> None:
    """Water in the lowest corner, muddy at its edge: the sky lies in the half of it nearest the viewer and the wall of clay in the
    other, as they do in still water."""
    x, y = -4.2, 0.1
    middle = Vector((x, y, -DEPTH + 0.09))
    many, shares = 40, (1.0, 0.93, 0.78, 0.6, 0.4, 0.2)

    def spot(k: int, share: float) -> Vector:
        t = math.tau * k / many
        way = Vector((math.cos(t), math.sin(t), 0))
        r = (
            1.0
            + 0.26 * noise.noise(way * 1.2 + Vector((0, 0, 9.0)))
            + 0.08 * noise.noise(way * 3.9)
        )
        return middle + Vector((3.0 * way.x, 1.45 * way.y, 0)) * r * share

    def sky(p: Vector) -> float:
        near = (p.x - x - (p.y - y)) / 2.6
        ripple = 0.22 * noise.noise(Vector(((p.x + p.y) * 0.5, (p.x - p.y) * 2.4, 5.0)))
        return max(0.0, min(1.0, 0.42 + 0.5 * near + ripple))

    with b.soft():
        for k in range(many):
            for out, in_ in pairwise((*shares, 0.0)):
                ring = [spot(k, out), spot(k + 1, out), spot(k + 1, in_), spot(k, in_)][
                    : 4 if in_ else 3
                ]
                if out == 1.0:
                    b.facing(
                        ring, MUDDY._replace(under=POND.rgb, bare=(0.0, 0.0, 1.0, 1.0)), (0, 0, 1)
                    )
                else:
                    b.facing(
                        ring,
                        POND._replace(under=SKY.rgb, bare=tuple(sky(p) for p in ring)),
                        (0, 0, 1),
                    )
    # planks to walk on, from the ramp's foot along the water
    rng = random.Random(6)
    for a, c in (((-1.4, 2.3), (0.6, 1.3)), ((-0.9, 1.9), (1.2, 0.6))):
        p, q = Vector((*a, -DEPTH + 0.12)), Vector((*c, -DEPTH + 0.1))
        b.bar([p, q], 0.28, 0.05, GREY_TIMBER.varied(rng, 0.12))


def spade(b: Place, grip: Vector, blade: Vector, load: bool) -> None:
    way = (blade - grip).normalized()
    b.tube(grip, blade, 0.018, TIMBER.shaded(1.3), 5)
    side = way.cross(Vector((0, 0, 1))).normalized() * 0.1
    tip = blade + way * 0.34
    b.face(
        [blade - side, blade + side, tip + side * 0.85, tip - side * 0.85],
        IRON_GREY.shaded(1.7),
        (0, 0, 1),
    )
    if load:
        spot = blade + way * 0.17 + Vector((0, 0, 0.09))
        b.box(
            (spot.x - 0.11, spot.x + 0.11),
            (spot.y - 0.1, spot.y + 0.1),
            (spot.z - 0.07, spot.z + 0.07),
            CLOD,
            0.02,
        )


SHIRT = Look(
    like((212, 200, 178)),
    "straw",
    STRAW,
    trim=SKIN,
    skin=SKIN,
    hair=BROWN_HAIR,
    legs=like((92, 80, 70)),
)
VEST = Look(
    like((108, 122, 140)),
    "cap",
    like((82, 72, 64)),
    trim=SKIN,
    skin=SKIN,
    hair=GREY_HAIR,
    beard=True,
    legs=like((86, 76, 68)),
)


def diggers(b: Place) -> None:
    """Men on the steps cutting clay and throwing it down to the next, and one at the tubs."""
    for x, y, z, turn, look, load in (
        (-9.3, 0.9, -1.55, 176, SHIRT, False),
        (-6.4, 5.0, -1.55, 112, VEST, True),
        (-8.0, -1.0, -3.0, 200, SHIRT, False),
    ):
        with b.somebody(x, y, turn, z):
            b.worker(look, ((0.56, -0.14, 0.84), (0.24, 0.2, 0.94)), 26, 0.22, 0, 6)
            spade(b, Vector((0.08, 0.32, 1.02)), Vector((0.9, -0.3, 0.62)), load)
    with b.somebody(-7.55, 1.0, 40, -DEPTH + 0.04):
        b.worker(VEST, ((0.6, -0.22, 1.0), (0.6, 0.22, 1.0)), 30, 0.3, 0, -6)
    with b.slight():
        for off in (-0.2, 0.2):
            b.tube((-8.9 + off, 3.5, -1.55), (-9.2 + off, 4.2, 0.0), 0.03, TIMBER.shaded(1.3), 5)
        for k in range(1, 6):
            t = k / 6
            b.tube(
                (-9.1 - 0.3 * t, 3.5 + 0.7 * t, -1.55 + 1.55 * t),
                (-8.7 - 0.3 * t, 3.5 + 0.7 * t, -1.55 + 1.55 * t),
                0.02,
                TIMBER.shaded(1.2),
                4,
            )


# Beside the hole


def head(b: Place) -> None:
    """Where the ramp comes out: the rope runs on to its drum, and the tubs are pushed along to the heaps."""
    way = (TOP - LOW) * Vector((1, 1, 0))
    way.normalize()
    a = Vector((TOP.x, TOP.y, 0.04))
    end = a + way * 2.3
    track(b, a, end)
    b.box(
        (end.x - 0.62, end.x + 0.62), (end.y - 0.62, end.y + 0.62), (0.03, 0.09), RUSTY.shaded(0.9)
    )
    line = [
        Vector((end.x, end.y - 0.6, 0.04)),
        Vector((end.x + 0.15, 2.4, 0.04)),
        Vector((end.x + 0.25, -0.6, 0.04)),
        Vector((end.x + 0.2, -4.4, 0.04)),
    ]
    for p, q in pairwise(line):
        track(b, p, q)
    for (x, y), turn, load, seed in (
        ((end.x + 0.17, 2.0), -88, 1.0, 5),
        ((end.x + 0.24, 0.35), -90, 0.8, 6),
    ):
        with b.moved(x, y, 0.14, turn):
            tub(b, load, seed)
    with (
        b.moved(end.x + 0.2, -3.6, 0.14, -90),
        b.moved(0, 0, 0.3, 0),
        b.moved(turn=40, axis="X"),
        b.moved(0, 0, -0.3),
    ):
        tub(b, 0.5, 7)
    with b.slight():
        b.tube(
            (a.x, a.y, 0.35),
            (8.8, a.y + (8.8 - a.x) * way.y / way.x, 0.9),
            0.022,
            IRON_GREY.shaded(1.3),
            4,
        )
    with b.somebody(end.x + 0.15, 3.15, -90, 0.03):
        b.worker(SHIRT, ((0.6, -0.22, 1.0), (0.6, 0.22, 1.0)), 28, 0.3, 0, -6)
    with b.somebody(end.x - 0.85, -3.5, 0, 0.03):
        b.worker(VEST, ((0.5, -0.2, 0.95), (0.5, 0.2, 0.95)), 16, 0.16, 0, 8)


def engine_house(b: Place) -> None:
    """A shed of boards under rusty iron, its drum showing in the open front towards the ramp, a tall thin stack behind."""
    x0, x1, y0, y1, eave, top = 8.4, 11.0, 4.3, 7.3, 2.3, 3.25
    mid, half = (y0 + y1) / 2, (y1 - y0) / 2
    long = (x1 - x0) / 2
    with b.moved((x0 + x1) / 2, 0, 0), b.on_wall(0, -y0):
        b.wall([(-long, 0.0), (long, 0.0), (long, eave), (-long, eave)], BOARDS, (), 5.0, 1.1)
        with b.moved(0, -0.02):
            b.barn_boards(
                [(-0.95, 0.05), (-0.1, 0.05), (-0.1, 1.95), (-0.95, 1.95)], TUB, (), 3, 0.17, 0.08
            )
            b.box((0.3, 1.0), (-0.03, 0.0), (1.0, 1.65), like((208, 200, 186)))
            b.face(
                [
                    (0.36, -0.035, 1.06),
                    (0.94, -0.035, 1.06),
                    (0.94, -0.035, 1.59),
                    (0.36, -0.035, 1.59),
                ],
                Paint((48, 60, 72), "glass"),
                (0, -1, 0),
            )
    with b.moved(0, mid, 0):
        with b.on_wall(90, x1):
            b.wall(
                [(-half, 0.0), (half, 0.0), (half, eave), (0, top), (-half, eave)],
                BOARDS,
                (),
                6.0,
                1.1,
            )
        with b.on_wall(270, -x0):
            hole = (-0.9, 0.9, 0.1, 1.9)
            b.wall(
                [(-half, 0.0), (half, 0.0), (half, eave), (0, top), (-half, eave)],
                BOARDS,
                (hole,),
                7.0,
                1.1,
            )
    b.box((x0 + 0.1, x0 + 1.0), (mid - 0.9, mid + 0.9), (0.02, 0.06), IRON_GREY)
    b.turned(
        (x0 + 0.55, mid - 0.7, 0.95),
        (x0 + 0.55, mid + 1, 0.95),
        [(0.0, 0.62), (0.06, 0.62), (0.06, 0.4), (1.34, 0.4), (1.34, 0.62), (1.4, 0.62)],
        IRON_GREY.shaded(1.3),
        16,
    )
    over = 0.25
    pitch = (top - eave) / half
    low = eave - over * pitch + 0.06
    for way in (-1, 1):
        eaves = [
            (x0 - 0.35, mid + way * (half + over), low),
            (x1 + 0.25, mid + way * (half + over), low),
        ]
        ridge = [(x0 - 0.35, mid, top + 0.06), (x1 + 0.25, mid, top + 0.06)]
        if way > 0:
            eaves, ridge = eaves[::-1], ridge[::-1]
        b.slope(
            tuple(eaves),
            tuple(ridge),
            IRON_ROOF,
            8.0 + way,
            0.05,
            0.9,
            weathered(8.0 + way, 0.2, 0.12, 1.2),
            sag=0.0,
        )
    b.turned(
        (10.4, mid + 0.75, 2.4),
        (10.4, mid + 0.75, 9),
        [(0.0, 0.16), (2.9, 0.14), (2.9, 0.2), (3.05, 0.2), (3.05, 0.1)],
        RUSTY.shaded(0.85),
        12,
        caps=False,
    )


def heaps(b: Place) -> None:
    """Clay laid out in long heaps for the frost to break, and a cart by them."""
    rng = random.Random(31)
    for (x, y), reach, high, turn, seed in (
        ((9.25, 0.5), (1.35, 2.3), 1.3, 0, 21),
        ((9.0, -3.7), (1.45, 1.55), 1.05, 0, 22),
    ):
        with b.moved(x, y, 0, turn):
            b.heap((0, 0, -0.02), reach, high, HEAP, seed, rings=5, sides=20, rough=0.3, flat=0.16)
            spots = []
            for _ in range(46):
                t, r = rng.uniform(0, math.tau), math.sqrt(rng.random())
                u, v = reach[0] * 0.95 * r * math.cos(t), reach[1] * 0.95 * r * math.sin(t)
                spots.append((u, v, high * max(0.0, 1.0 - max(0.0, r - 0.16) / 0.84) + 0.03))
            for spot in spots:
                size = rng.uniform(0.09, 0.17)
                with (
                    b.moved(*spot, rng.uniform(0, 360)),
                    b.moved(turn=rng.uniform(-40, 40), axis="X"),
                    b.slight(),
                ):
                    b.box(
                        (-size * 1.25, size * 1.25),
                        (-size, size),
                        (-size * 0.65, size * 0.65),
                        CLOD.varied(rng, 0.18),
                        0.02,
                        CLOD.shaded(1.12),
                    )


def fringe(b: Place, rim: list[Vector]) -> None:
    """Grass hanging over the edge of the hole, nearest the viewer above all, where the edge is all there is to see of it."""
    rng = random.Random(12)
    n = len(rim)
    with b.slight():
        for i in range(n):
            p, q = rim[i], rim[(i + 1) % n]
            out = Vector((q.y - p.y, p.x - q.x, 0)).normalized()
            near = out.x - out.y
            for _ in range(3 if near > -0.2 else 1):
                at = p.lerp(q, rng.random()) + out * rng.uniform(-0.05, 0.4)
                for _ in range(rng.randint(3, 6)):
                    turn, lean, high = (
                        rng.uniform(0, math.tau),
                        rng.uniform(0.2, 0.8),
                        rng.uniform(0.14, 0.4),
                    )
                    root = at + Vector((rng.uniform(-0.09, 0.09), rng.uniform(-0.09, 0.09), 0.03))
                    tip = (
                        root
                        + (Vector((math.cos(turn), math.sin(turn), 0)) * lean + Vector((0, 0, 1)))
                        * high
                    )
                    side = Vector((0.7071, 0.7071, 0)) * 0.026
                    blade = like(
                        rng.choice(((116, 138, 66), (96, 122, 56), (150, 152, 86)))
                    ).varied(rng, 0.14)
                    b.face([root - side, root + side, tip], blade, (0.6, -0.6, 0.5))


def ground(b: Place, rim: list[Vector]) -> None:
    """Clay trodden about beside the hole and where the tubs run, thinning out into the grass."""
    edge = [(p.x, p.y) for p in (*rim, rim[0])]
    busy = [
        [(5.2, 5.0), (7.0, 5.2)],
        [(7.0, 5.2), (7.2, -4.6)],
        [(9.2, 2.0), (9.0, -4.2)],
        [(9.4, 3.9), (10.8, 3.9)],
    ]

    def bare(u: float, v: float) -> float:
        near = off_line(u, v, edge)
        path = min(off_line(u, v, line) for line in busy)
        front = 0.25 * max(0.0, noise.noise(Vector((u * 0.35, v * 0.35, 2.0))))
        return max(0.95 + front - near / 1.15, 1.25 - max(0.0, path - 0.9) / 1.4)

    b.lay(
        bare,
        (-13.0, 12.6),
        (-7.8, 8.8),
        EARTH,
        9,
        0.7,
        tint=weathered(9.0, 0.12, 0.08, 1.7),
        wander=0.8,
    )
    rng = random.Random(2)
    spots = [(rng.uniform(-12, 12.5), rng.uniform(-7, 8), 0.05) for _ in range(150)]
    with b.fine():
        b.clods([p for p in spots if bare(p[0], p[1]) > 0.6], (0.03, 0.08), CLOD, rng, fine=True)
