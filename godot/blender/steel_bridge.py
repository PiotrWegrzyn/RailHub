"""The steel bridge of the trial's double line, in metres: a through truss with a curved top over the river, and plate girders
down to either bank, on slender piers of masonry. It is measured and placed as `bridges.py` says.
"""

from __future__ import annotations

import math
import random
from collections.abc import Iterable, Sequence
from itertools import pairwise

from bridges import ASIDE, DECK, HALF, SUNK, Bridge, deck
from building_kit import Paint, cuts
from mathutils import Vector
from train_kit import Point

STEEL = Paint((166, 162, 158), "matte")
PLATE = Paint((178, 174, 168), "matte")
HOLLOW = Paint((128, 125, 121), "matte")
"""What is seen of the inside of a laced post between its bars."""
CAST = Paint((92, 90, 88), "matte")
DARK = Paint((50, 46, 42), "matte")
BEARER = Paint((84, 75, 66), "matte")
WALK = Paint((122, 102, 77), "matte")
LIMESTONE = Paint((184, 168, 138), "matte")
DRESSED = Paint((194, 178, 148), "matte")
CAP = Paint((202, 187, 156), "matte")
SIGN = Paint((58, 40, 32), "matte")
CREAM = Paint((238, 224, 190), "matte")

SPAN = 19.5
"""Half the length of the truss, and `SIDE` how far each of its two sides stands from the bridge's middle."""
SIDE = 5.2
FLOOR = deck(0)
NODES = ((14.625, 6.4), (9.75, 8.3), (4.875, 9.25), (0.0, 9.6))
"""Where the posts of the truss stand on either side of its middle, and how high over the deck each reaches."""
LOW = FLOOR - 0.45
BED = FLOOR - 1.7
PIERS = (36.2, 50.4, 62.4)
ABUTMENT = 72.0
GIRDER = 4.55


def steel_bridge(quick: bool = False) -> None:
    b = Bridge()
    with b.both_sides():
        with b.even(), b.slight():
            truss(b)
        for way in (1, -1):
            girders(b, way)
    floor(b)
    with b.even(), b.slight():
        for turn in (0, 180):
            with b.moved(turn=turn):
                portal(b)
        overhead(b)
    piers(b)
    for way in (1, -1):
        b.low_walls(way, ABUTMENT, LIMESTONE, DRESSED, CAP, 600, STEEL)
    if not quick:
        b.drop_hidden()
    b.save("bridge_steel")


def member(
    b: Bridge,
    a: Point,
    c: Point,
    wide: float,
    thick: float,
    kind: str = "plain",
    up: Point = (0, 0, 1),
    paint: Paint = STEEL,
) -> None:
    """A bar of a truss from a to c, `wide` along the way `up` and `thick` across. A `laced` one is two channels with flat bars
    zigzagging between them, which from afar are a darker stripe down its middle."""
    start = Vector(a)
    along = Vector(c) - start
    long = along.length
    along.normalize()
    high = Vector(up)
    high = (high - along * high.dot(along)).normalized()
    side = high.cross(along)
    h, t = wide / 2, thick / 2
    with b.bent(lambda p: start + along * p.x + side * p.y + high * p.z):
        if kind == "plain":
            b.box((0, long), (-t, t), (-h, h), paint)
            return
        flange = 0.3 * wide
        for low in (-h, h - flange):
            b.box((0, long), (-t, t), (low, low + flange), paint)
        b.box((0, long), (0.06 - t, t - 0.06), (flange - h, h - flange), HOLLOW)
        n = max(2, round(long / (0.95 * wide)))
        with b.fine(), b.slight():
            for face in (-1, 1):
                y = face * (t + 0.006)
                for i in range(n):
                    u, v = long * i / n, long * (i + 1) / n
                    w = (h - flange / 2) * (1 if i % 2 else -1)
                    bar = [
                        (u - 0.035, y, -w),
                        (u + 0.035, y, -w),
                        (v + 0.035, y, w),
                        (v - 0.035, y, w),
                    ]
                    b.face(bar, PLATE, (0, face, 0))


def heads(
    b: Bridge, points: Iterable[Point], way: Point, paint: Paint = PLATE, r: float = 0.028
) -> None:
    """The heads of rivets on a plate that faces a way, up close only: four sides each, as so many of them hold a bridge."""
    out = Vector(way).normalized()
    first = Vector((0, 0, 1)) if abs(out.z) < 0.9 else Vector((1, 0, 0))
    first = (first - out * first.dot(out)).normalized() * r
    second = out.cross(first)
    with b.fine(), b.slight():
        for p in points:
            middle = Vector(p)
            rim = [middle + first, middle + second, middle - first, middle - second]
            top = middle + out * 0.6 * r
            for u, v in zip(rim, rim[1:] + rim[:1], strict=True):
                b.face([u, v, top], paint, (u + v) / 2 - middle + out * r)


def row(a: tuple[float, float], c: tuple[float, float], every: float) -> list[tuple[float, float]]:
    n = max(1, round(math.dist(a, c) / every))
    return [(a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n) for i in range(n + 1)]


def top_line() -> list[tuple[float, float]]:
    """The line of the end posts and the top chord, from the west end of a truss to its east end."""
    half = [(SPAN, LOW)] + [(x, FLOOR + z) for x, z in NODES]
    return [(-x, z) for x, z in half[:-1]] + half[::-1]


def gusset(b: Bridge, x: float, z: float, shape: Sequence[tuple[float, float]]) -> None:
    """The plates riveted over a joint on both sides of a truss."""
    outline = [(x + u, z + v) for u, v in shape]
    for y0, y1, way in ((-0.29, -0.25, -1), (0.25, 0.29, 1)):
        b.sheet("side", outline, (y0 - SIDE, y1 - SIDE), PLATE)
        face = y0 - SIDE if way < 0 else y1 - SIDE
        inner = [(x + 0.86 * u, z + 0.84 * v) for u, v in shape]
        spots = [
            p
            for a, c in zip(inner, inner[1:] + inner[:1], strict=True)
            for p in row(a, c, 0.17)[:-1]
        ]
        heads(b, [(u, face, v) for u, v in spots], (0, way, 0))


def truss(b: Bridge) -> None:
    """One side of the truss: its top chord with the end posts, its bottom chord, the posts and the diagonals between them that
    fall towards the middle, and the plates over their joints."""
    line = top_line()
    b.bar([(x, -SIDE, z) for x, z in line], 0.5, 0.52, STEEL)
    b.bar([(x, -SIDE, z + 0.28) for x, z in line], 0.62, 0.05, PLATE)
    b.bar([(x, -SIDE, z - 0.27) for x, z in line], 0.6, 0.04, STEEL)
    b.box((-SPAN, SPAN), (-SIDE - 0.24, -SIDE + 0.24), (LOW - 0.25, LOW + 0.25), STEEL)
    for z in (LOW - 0.28, LOW + 0.25):
        b.box((-SPAN, SPAN), (-SIDE - 0.31, -SIDE + 0.31), (z, z + 0.045), PLATE)
    for (x0, z0), (x1, z1) in pairwise(line):
        for off in (-0.19, 0.19):
            spots = row((x0, z0 + off), (x1, z1 + off), 0.26)
            heads(b, [(u, -SIDE - 0.25, v) for u, v in spots], (0, -1, 0))
    for off in (-0.17, 0.17):
        spots = row((-SPAN, LOW + off), (SPAN, LOW + off), 0.26)
        heads(b, [(u, -SIDE - 0.24, v) for u, v in spots], (0, -1, 0))
    tops = {x: FLOOR + z for x, z in NODES}
    for way in (1, -1):
        for x, z in tops.items():
            if x or way > 0:
                foot, head = (way * x, -SIDE, LOW), (way * x, -SIDE, z)
                kind = ("plain", 0.24) if x > 14 else ("laced", 0.42)
                member(b, foot, head, kind[1], 0.4, kind[0], (1, 0, 0))
        for (x0, z0), (x1, _) in pairwise(NODES):
            head, foot = (way * x0, -SIDE, FLOOR + z0), (way * x1, -SIDE, LOW)
            member(b, head, foot, 0.34, 0.34, "laced")
        member(b, (way * 4.875, -SIDE, LOW), (0, -SIDE, FLOOR + 9.6), 0.13, 0.12)
        hip = [
            (-0.78, -0.62),
            (-0.2, -1.0),
            (0.42, -1.0),
            (0.8, -0.34),
            (0.74, 0.1),
            (0.3, 0.22),
            (-0.34, -0.06),
        ]
        gusset(b, -way * 14.625, FLOOR + 6.4, hip if way > 0 else [(-u, v) for u, v in hip[::-1]])
        shoe = [(-0.45, -0.24), (1.15, -0.24), (1.15, 0.26), (0.98, 0.98), (0.5, 0.98), (-0.1, 0.3)]
        gusset(b, -way * SPAN, LOW, shoe if way > 0 else [(-u, v) for u, v in shoe[::-1]])
        for x, _ in NODES:
            if x or way > 0:
                low = [
                    (-0.72, -0.24),
                    (0.72, -0.24),
                    (0.72, 0.26),
                    (0.34, 0.86),
                    (-0.34, 0.86),
                    (-0.72, 0.26),
                ]
                gusset(b, way * x, LOW, low)
                if x < 14:
                    high = [
                        (-0.62, -0.4),
                        (-0.3, -0.82),
                        (0.3, -0.82),
                        (0.62, -0.4),
                        (0.66, 0.12),
                        (-0.66, 0.12),
                    ]
                    gusset(b, way * x, FLOOR + dict(NODES)[x], high)
    for x in (-SPAN, SPAN):
        b.box(
            (x - 0.5, x + 0.5), (-SIDE - 0.42, -SIDE + 0.42), (BED + 0.02, BED + 0.26), CAST, 0.03
        )
        b.box((x - 0.3, x + 0.3), (-SIDE - 0.3, -SIDE + 0.3), (BED + 0.26, LOW - 0.25), CAST, 0.04)
        b.tube((x, -SIDE - 0.4, LOW - 0.42), (x, -SIDE + 0.4, LOW - 0.42), 0.13, CAST, 10)
    for y in (-SIDE + 0.34,):
        for z in (0.62, 1.15):
            with b.fine(), b.slight():
                b.box(
                    (-SPAN + 0.4, SPAN - 0.4),
                    (y - 0.025, y + 0.025),
                    (FLOOR + z, FLOOR + z + 0.05),
                    STEEL,
                )


def portal(b: Bridge) -> None:
    """The gate at the west end of the truss, in the slope of its end posts: a lattice between them on two round knees, with
    the year on it."""
    foot = Vector((-SPAN, 0, LOW))
    up = Vector((SPAN - NODES[0][0], 0, FLOOR + NODES[0][1] - LOW)).normalized()
    out = Vector((-up.z, 0, up.x))
    with b.bent(lambda p: foot + up * p.z - out * p.y + Vector((0, -p.x, 0))):
        half, low, high = SIDE - 0.25, 6.85, 8.12
        for z in (low, high):
            b.box((-half, half), (-0.16, 0.16), (z - 0.13, z + 0.13), STEEL)
            b.box((-half, half), (-0.2, 0.2), (z + 0.13, z + 0.16), PLATE)
        n = 9
        for i in range(n):
            u, v = -half + 2 * half * i / n, -half + 2 * half * (i + 1) / n
            for p, q in (((u, low), (v, high)), ((u, high), (v, low))):
                member(b, (p[0], 0, p[1]), (q[0], 0, q[1]), 0.1, 0.08)
        for side in (-1, 1):
            bow = [math.radians(a) for a in range(0, 91, 15)]
            knee = [
                (side * (half - 1.5 * (1 - math.cos(a))), 0, low - 1.62 + 1.5 * math.sin(a))
                for a in bow
            ]
            b.bar(knee, 0.2, 0.14, STEEL, (side, 0, 0.01))
            with b.fine():
                for u, w, r in ((0.32, 0.44, 0.24), (0.78, 0.22, 0.12)):
                    ring = [
                        (side * (half - u + r * math.cos(t)), 0, low - w + r * math.sin(t))
                        for t in (math.tau * i / 12 for i in range(12))
                    ]
                    b.pipe(ring, 0.03, STEEL, 5, 0, closed=True)
        b.box((-1.35, 1.35), (-0.3, -0.2), (7.02, 7.98), SIGN, 0.02, PLATE)
        b.lettering("1891", "right", -0.3, (0.0, 7.5), 0.56, CREAM, "roman", depth=0.006)


def overhead(b: Bridge) -> None:
    """What holds the two sides of the truss upright over the trains: a strut at every post with a light frame under it, and
    bars crossing between one strut and the next."""
    tops = [(x, FLOOR + z) for x, z in NODES]
    spots = [(-x, z) for x, z in tops[:-1]] + tops[::-1]
    y = SIDE - 0.24
    for x, z in spots:
        member(b, (x, -y, z), (x, y, z), 0.4, 0.34, "laced")
        if z - FLOOR > 8:
            low = FLOOR + 6.35
            member(b, (x, -y, low), (x, y, low), 0.2, 0.2)
            middle = (z - 0.2 + low + 0.1) / 2
            for side in (-1, 1):
                for end in (z - 0.2, low + 0.1):
                    member(b, (x, side * y, end), (x, side * 0.12, middle), 0.09, 0.09)
            for side in (-1, 1):
                member(b, (x, side * y, low - 1.0), (x, side * (y - 1.0), low), 0.11, 0.1)
    for (x0, z0), (x1, z1) in pairwise(spots):
        for side in (-1, 1):
            member(b, (x0, side * y, z0 + 0.1), (x1, -side * y, z1 + 0.1), 0.13, 0.12)


def floor(b: Bridge) -> None:
    """The open deck: rail bearers and cross girders with the dark between them, and planks to walk on beside the tracks."""
    for x in [s * n[0] for n in NODES for s in (-1, 1)] + [-SPAN, SPAN]:
        b.box((x - 0.17, x + 0.17), (-SIDE + 0.3, SIDE - 0.3), (FLOOR - 1.35, FLOOR - 0.46), STEEL)
        for z in (FLOOR - 1.38, FLOOR - 0.46):
            b.box((x - 0.26, x + 0.26), (-SIDE + 0.3, SIDE - 0.3), (z, z + 0.04), PLATE)
    with b.following():
        for a, c in pairwise(cuts(-ABUTMENT, ABUTMENT, 1.5)):
            dark = [(a, -4.6, -0.2), (c, -4.6, -0.2), (c, 4.6, -0.2), (a, 4.6, -0.2)]
            b.face(dark, DARK, (0, 0, 1))
            for track in (-ASIDE, ASIDE):
                for y in (track - 0.75, track + 0.75):
                    top = [
                        (a, y - 0.16, 0.12),
                        (c, y - 0.16, 0.12),
                        (c, y + 0.16, 0.12),
                        (a, y + 0.16, 0.12),
                    ]
                    b.face(top, BEARER, (0, 0, 1))
    b.walk((-ABUTMENT, ABUTMENT), (-1.08, 1.08), WALK, 7)
    for side in (-1, 1):
        b.walk((-SPAN, SPAN), tuple(sorted((side * 3.94, side * 4.9))), WALK, 8 + side)
        for way in (-1, 1):
            run = tuple(sorted((way * (SPAN + 0.5), way * ABUTMENT)))
            b.walk(run, tuple(sorted((side * 3.94, side * 5.24))), WALK, 12 + side + 3 * way)


def girders(b: Bridge, way: int) -> None:
    """The plate girders of a ramp from the truss's pier to the abutment, with brackets that carry a walk outside them."""
    stops = [SPAN + 0.95, *PIERS, ABUTMENT]
    top, low = DECK - 0.3, DECK - 1.55
    for u, v in pairwise(stops):
        x0, x1 = sorted((way * (u + 0.05), way * (v - 0.05)))
        with b.following():
            marks = cuts(x0, x1, 1.2)
            for i, (a, c) in enumerate(pairwise(marks)):
                y = -GIRDER
                b.face([(a, y, low), (c, y, low), (c, y, top), (a, y, top)], STEEL, (0, -1, 0))
                for z in (low - 0.02, top - 0.03):
                    b.box((a, c), (y - 0.2, y + 0.2), (z, z + 0.05), PLATE)
                for z in (low + 0.1, top - 0.12):
                    heads(
                        b,
                        [(p, y - 0.004, z) for p, _ in row((a + 0.1, 0), (c - 0.1, 0), 0.2)],
                        (0, -1, 0),
                    )
                    b.box((a, c), (y - 0.045, y), (z - 0.06, z + 0.06), STEEL)
                b.box((a - 0.05, a + 0.05), (y - 0.13, y), (low, top), STEEL)
                if i % 2 == 0:
                    bracket = [
                        (y, top - 0.75),
                        (y, top + 0.02),
                        (y - 0.7, top + 0.02),
                        (y - 0.7, top - 0.12),
                    ]
                    b.sheet("front", bracket, (a - 0.035, a + 0.035), STEEL)
            b.box((x1 - 0.05, x1 + 0.05), (y - 0.13, y), (low, top), STEEL)
            for a, c in pairwise(marks):
                b.box((a, c), (-HALF + 0.02, -HALF + 0.1), (DECK - 0.28, DECK + 0.12), PLATE)
        b.handrail((x0, x1), -HALF + 0.08, DECK + 0.1, STEEL)
    for x in PIERS:
        for u in (x - 0.42, x + 0.42):
            z = deck(u) - 1.57
            spot = way * u
            b.box(
                (spot - 0.24, spot + 0.24),
                (-GIRDER - 0.3, -GIRDER + 0.3),
                (z - 0.16, z),
                CAST,
                0.02,
            )


def piers(b: Bridge) -> None:
    for way in (1, -1):
        x = way * (SPAN + 0.55)
        b.shaft(x, (SUNK, BED - 0.4), 2.5, 13.2, LIMESTONE, CAP, 640 + way, 0.045)
        rng = random.Random(660 + way)
        if way > 0:
            stones = [(x - 1.62 - 0.12 * (k % 3), -6.9 + 0.36 * k) for k in range(36)]
            b.rubble(stones, 644, 0.0, (0.16, 0.42))
        else:
            foot = [(x - 1.65 - rng.uniform(0, 0.35), rng.uniform(-6.4, 6.4)) for _ in range(24)]
            b.grass(foot, 646)
        for k, u in enumerate(PIERS):
            b.shaft(
                way * u,
                (SUNK, deck(u) - 1.57 - 0.56),
                1.6,
                11.4,
                LIMESTONE,
                CAP,
                650 + 2 * k + way,
                0.04,
            )
            rng = random.Random(670 + 2 * k + way)
            spots = [
                (way * u - 0.95 - rng.uniform(0, 0.3), rng.uniform(-5.6, 5.6)) for _ in range(12)
            ]
            b.grass(spots, 680 + 2 * k + way)


BUILDS = {"bridge_steel": steel_bridge}
