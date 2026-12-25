"""The sand pit, after small ones dug into a rise of the land, as at Zárybník in Bohemia and round Leighton Buzzard in England, in
metres: a worked face of golden sand in its beds under a rim of dark soil and turf, with the sand that slid down at its foot, and
before it skips on a narrow track, a trestle they are pushed up and tipped from, and the heap that makes.

The map's ground cannot be dug, so the pit is dug into a bank that stands on it, its floor level with the meadow and open to the
front, -y. The bank runs out into the grass all round. It takes half a cell and may be turned a quarter.
"""

import math
import random
from collections.abc import Callable
from itertools import pairwise

from mathutils import Vector, noise
from mathutils.geometry import normal
from real_kit import (
    DARK,
    GREY_TIMBER,
    IRON_GREY,
    SKIN,
    TIMBER,
    Place,
    like,
    off_line,
    weathered,
)
from train_kit import Paint, curved
from train_people import BROWN_HAIR, GREY_HAIR, STRAW, Look

FACE = like((224, 180, 118), "sandface")
LOOSE = like((230, 198, 142), "sand")
FLOOR = like((222, 194, 146), "sand")
DAMP = like((166, 138, 98), "sand")
SOIL = like((92, 72, 52), "earth")
TURF = like((106, 128, 66), "turf")
GRAVEL = like((172, 160, 142), "gravel")
SKIP = like((106, 134, 98))
"""A touch of the green that common goods, such as sand, have everywhere in the game."""
RUSTY = like((116, 88, 70))
RAIL = like((120, 112, 106))
TAR = like((112, 104, 96), "boards")
FELT = like((118, 114, 110))
POOL = like((104, 108, 88), "paint")

# from the left tip of the bank round its back to the right one: where its face stands on the floor, where its rim is and how high,
# and where its outer slope runs out
BANK = (
    ((-17.2, -7.4), (-18.0, -7.9, 0.12), (-19.6, -8.8)),
    ((-16.9, -4.4), (-18.5, -4.8, 1.9), (-21.3, -5.6)),
    ((-15.9, -0.6), (-17.4, 0.0, 4.5), (-21.4, 1.0)),
    ((-13.2, 2.6), (-14.6, 4.2, 6.6), (-18.4, 7.8)),
    ((-8.3, 4.4), (-8.8, 6.3, 7.7), (-10.6, 10.0)),
    ((-2.6, 3.7), (-2.4, 5.7, 7.2), (-2.4, 10.1)),
    ((3.0, 4.5), (3.2, 6.4, 6.6), (3.8, 10.2)),
    ((8.6, 4.0), (9.3, 5.7, 5.8), (11.2, 9.4)),
    ((13.0, 1.8), (14.4, 3.0, 3.9), (17.8, 6.0)),
    ((15.0, -0.7), (16.3, -0.5, 1.8), (19.4, 0.4)),
    ((15.6, -2.7), (16.3, -2.9, 0.1), (17.9, -3.4)),
)
SEGMENTS = 84


def sand_pit() -> None:
    b = Place(turns=True)
    foot, rim, edge = rounded()
    face(b, foot, rim)
    turf(b, rim, edge)
    railway(b)
    trestle(b)
    camp(b)
    people(b)
    ground(b, foot, edge)
    b.drop_far_sides()
    b.save("sand_pit")


def rounded() -> tuple[list[Vector], list[Vector], list[Vector]]:
    """The three lines of the bank with no corners, all in as many steps."""
    lines = []
    for k in range(3):
        spots = [Vector((*one[k], 0.0)) if len(one[k]) == 2 else Vector(one[k]) for one in BANK]
        fine = curved(spots, 20)
        n = len(fine) - 1
        lines.append([fine[round(i * n / SEGMENTS)] for i in range(SEGMENTS + 1)])
    return tuple(lines)


def along(line: list[Vector]) -> list[float]:
    out = [0.0]
    for p, q in pairwise(line):
        out.append(out[-1] + (q - p).length)
    return out


STEEP, SLACK = 3.4, 0.66
"""How many metres the standing face rises for each metre back, and the sand that slid down from it."""
UP = (0.0, 0.05, 0.05, 0.17, 0.34, 0.55, 0.76, 0.9, 1.0)
"""Down the standing face, its second and third rows together the lower edge of the soil, which hangs a hand's breadth over the sand."""
DOWN = (0.18, 0.42, 0.7, 0.9, 1.0)


def section(
    foot: list[Vector], rim: list[Vector]
) -> tuple[Callable[[int, int], Vector], int, list[float]]:
    """The face as a sheet: where its spot lies at a step along the rim and a row down from it, from which row on it is what slid, and
    how far along the rim each step is."""
    run = along(rim)
    ways = [((foot[i] - rim[i]) * Vector((1, 1, 0))).normalized() for i in range(len(rim))]

    def slid(i: int) -> float:
        """How high up the face lies what came down from it."""
        s = run[i]
        broad = (
            0.5
            + 0.5 * noise.noise(Vector((s * 0.115, 2.0, 40.0)))
            + 0.35 * noise.noise(Vector((s * 0.33, 9.0, 41.0)))
        )
        return rim[i].z * max(0.08, min(0.46, 0.03 + 0.42 * broad))

    def spot(i: int, k: int) -> Vector:
        s, high, low, way = run[i], rim[i].z, slid(i), ways[i]
        base = Vector((rim[i].x, rim[i].y, 0))
        lean = STEEP * (1.0 + 0.35 * noise.noise(Vector((s * 0.21, 4.0, 11.0))))
        back = (high - low) / lean
        if k < len(UP):
            soil = min(0.5, 0.24 * high) * (
                1.0
                + 0.5 * noise.noise(Vector((s * 0.7, 1.0, 4.0)))
                + 0.35 * noise.noise(Vector((s * 2.3, 1.0, 7.0)))
            )
            t = UP[k] if k > 2 else min(0.14, soil / max(0.6, high - low)) * (k > 0)
            z = high - (high - low) * t
            ledge = 0.9 * max(0.0, 1.0 - abs(s - 15.5) / 4.5) * (1.0 if t > 0.5 else 0.0)
            rough = (
                0.42 * noise.noise(Vector((s * 0.42, z * 0.30, 3.0)))
                + 0.30 * noise.noise(Vector((s * 1.05, z * 0.62, 9.0)))
                + 0.12 * noise.noise(Vector((s * 2.6, z * 1.5, 19.0)))
            )
            out = (
                back * t
                + ledge
                + rough * min(1.0, high / 3.0) * (min(1.0, 4 * (t - 0.12)) if k > 2 else 0.0)
            )
            out += (
                (0.12 + 0.05 * noise.noise(Vector((s * 1.9, 5.0, 2.0))))
                * (k < 2)
                * min(1.0, high / 2)
            )
            z += 0.10 * noise.noise(Vector((s * 1.3, z, 23.0))) * (2 < k < len(UP) - 1)
        else:
            t = DOWN[k - len(UP)]
            ledge = 0.9 * max(0.0, 1.0 - abs(s - 15.5) / 4.5)
            z = low * (1.0 - t) ** 1.12
            out = (
                back
                + ledge
                + low * t / SLACK * (1.0 + 0.10 * noise.noise(Vector((s * 0.6, t * 2, 29.0))))
                + 0.25 * t * t
            )
            z += (
                0.07
                * noise.noise(Vector((s * 1.1, t * 3.0, 33.0)))
                * (t < 0.95)
                * min(1.0, high / 2)
            )
        p = base + way * out
        return Vector((p.x, p.y, max(0.0, z)))

    return spot, len(UP) - 1, run


def face(b: Place, foot: list[Vector], rim: list[Vector]) -> None:
    """The face as the shovels left it: beds of sand, hollowed and worn, with what slid down lying against it as steep as it will,
    and the dark soil on top."""
    spot, slide, run = section(foot, rim)
    rows = len(UP) + len(DOWN) - 1
    top = 3
    old = weathered(3.0, 0.07, 0.05, 2.2)
    with b.soft():
        for i in range(SEGMENTS):
            for k in range(rows):
                ring = [spot(i, k + 1), spot(i + 1, k + 1), spot(i + 1, k), spot(i, k)]
                standing = k < slide
                if standing:
                    spots = tuple(
                        (run[j] / 8.0, -q.z / 8.0)
                        for j, q in zip((i, i + 1, i + 1, i), ring, strict=True)
                    )
                else:
                    spots = tuple((q.x / 6.0, -q.y / 6.0) for q in ring)
                under = [0.62 if r == 2 else 0.84 if r == 3 else 1.0 for r in (k + 1, k + 1, k, k)]
                tints = tuple(old(q) * u for q, u in zip(ring, under, strict=True))
                way = (foot[i] - rim[i]) * Vector((1, 1, 0)) + Vector(
                    (0, 0, -0.6 if k == 1 else 1.2)
                )
                paint = SOIL if k < 2 else FACE if standing else LOOSE
                b.facing(
                    ring,
                    paint,
                    way,
                    () if k < 2 else spots,
                    (1.0, 1.0, 0.85, 0.85) if k == 0 else tints,
                )
    # sand martins have dug their holes in a row under the soil
    rng = random.Random(8)
    with b.fine(), b.slight(), b.even():
        for _ in range(26):
            i = rng.randrange(26, 50)
            t = rng.random()
            p, q = (
                spot(i, top).lerp(spot(i + 1, top), t),
                spot(i, top + 1).lerp(spot(i + 1, top + 1), t),
            )
            at = p.lerp(q, rng.uniform(0.05, 0.75))
            out = ((foot[i] - rim[i]) * Vector((1, 1, 0))).normalized()
            side = out.cross(Vector((0, 0, 1))).normalized()
            ring = [
                at + out * 0.16 + side * 0.07 * math.cos(t_) + Vector((0, 0, 0.05 * math.sin(t_)))
                for t_ in (math.tau * n / 7 for n in range(7))
            ]
            b.face(ring, DARK, out)


def turf(b: Place, rim: list[Vector], edge: list[Vector]) -> None:
    """The grass on top of the bank and down its outer sides, a ragged lip hanging over the soil, running out into the meadow."""
    run = along(rim)
    rows = (-0.03, 0.07, 0.22, 0.42, 0.62, 0.80, 1.0)
    tone = weathered(11.0, 0.13, 0.08, 2.6)

    def spot(i: int, k: int) -> Vector:
        t = rows[k]
        a, c = rim[i], edge[i]
        p = a.lerp(Vector((c.x, c.y, 0)), max(0.0, t))
        # flat on top, then rounding over and running out hollow
        fall = 1.0 - (3 * t * t - 2 * t * t * t) if t > 0 else 1.0
        z = a.z * fall
        z += (
            0.16
            * noise.noise(Vector((run[i] * 0.5, t * 4.0, 13.0)))
            * min(1.0, a.z)
            * (0 < t < 0.95)
        )
        if t < 0:
            out = (Vector((a.x, a.y, 0)) - Vector((c.x, c.y, 0))).normalized()
            p += out * (
                0.26
                + 0.16 * noise.noise(Vector((run[i] * 1.4, 0.0, 31.0)))
                + 0.08 * noise.noise(Vector((run[i] * 4.1, 0.0, 17.0)))
            )
            z -= 0.10 + 0.08 * noise.noise(Vector((run[i] * 2.7, 2.0, 5.0)))
        return Vector((p.x, p.y, max(0.045, z)))

    with b.soft():
        for i in range(SEGMENTS):
            for k in range(len(rows) - 1):
                ring = [spot(i, k), spot(i + 1, k), spot(i + 1, k + 1), spot(i, k + 1)]
                shade = [
                    tone(p) * (0.78 if rows[r] < 0 else 1.0)
                    for p, r in zip(ring, (k, k, k + 1, k + 1), strict=True)
                ]
                low = max(p.z for p in ring) < 1.1 or k == len(rows) - 2
                if not low:
                    b.facing(ring, TURF, (0, 0, 1), (), shade)
                else:
                    cover = []
                    for p, r, j in zip(
                        ring, (k, k, k + 1, k + 1), (i, i + 1, i + 1, i), strict=True
                    ):
                        ends = min(1.0, min(j, SEGMENTS - j) / 5.0)
                        out = 1.0 - max(0.0, (rows[r] - 0.62) / 0.38)
                        cover.append(
                            max(0.0, min(1.0, out * ends * (0.5 + p.z / 0.9)))
                            if rows[r] < 0.99
                            else 0.0
                        )
                    if normal(ring).z < 0:
                        ring, shade, cover = ring[::-1], shade[::-1], cover[::-1]
                    b.grounds.append(
                        (ring, TURF._replace(tints=tuple(shade), soft=True), tuple(cover))
                    )
    rng = random.Random(5)
    spots = []
    for _ in range(320):
        i = rng.randrange(6, SEGMENTS - 6)
        t = rng.random() ** 1.6 * 0.6
        a, c = rim[i], edge[i]
        fall = 1.0 - (3 * t * t - 2 * t * t * t)
        p = a.lerp(Vector((c.x, c.y, 0)), t)
        spots.append(Vector((p.x, p.y, a.z * fall - 0.02)))
    with b.fine(), b.slight():
        for p in spots:
            with b.moved(p.x, p.y, p.z):
                for _ in range(rng.randint(4, 7)):
                    turn, lean, high = (
                        rng.uniform(0, math.tau),
                        rng.uniform(0.15, 0.6),
                        rng.uniform(0.12, 0.34),
                    )
                    root = Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), 0))
                    tip = root + Vector((math.cos(turn) * lean, math.sin(turn) * lean, 1.0)) * high
                    side = Vector((0.7071, 0.7071, 0)) * 0.016
                    blade = like(
                        rng.choice(((132, 150, 74), (108, 134, 62), (158, 160, 92)))
                    ).varied(rng, 0.15)
                    b.face([root - side, root + side, tip], blade, (0.6, -0.6, 0.5))
    for i, size, seed in ((25, 1.5, 3), (37, 1.15, 4), (51, 1.35, 6), (63, 1.0, 8)):
        a, c = rim[i], edge[i]
        p = a.lerp(Vector((c.x, c.y, 0)), 0.2)
        with b.moved(p.x, p.y, a.z * 0.88):
            b.bush(size, seed, Paint((78, 112, 34), "matte"))


# The narrow track

LINE = [
    (-14.4, -4.0),
    (-12.9, -1.4),
    (-9.4, 0.1),
    (-4.8, 0.2),
    (-0.6, -0.8),
    (2.4, -2.9),
    (4.4, -4.5),
    (6.4, -5.0),
]
GAUGE = 0.6
RISE = (6.4, 13.6, 3.3)
"""Where the trestle starts to climb, where it is level, and how high that is."""


def track(b: Place, line: list[Vector], sleepers: float = 0.62) -> None:
    """Light rails on short sleepers, half buried in the sand."""
    rng = random.Random(4)
    spots = [Vector(p) for p in line]
    run = along(spots)

    def at(s: float) -> tuple[Vector, Vector]:
        k = next((k for k in range(len(run) - 1) if run[k + 1] >= s), len(run) - 2)
        way = spots[k + 1] - spots[k]
        return spots[k] + way * ((s - run[k]) / max(1e-6, run[k + 1] - run[k])), way.normalized()

    with b.slight():
        n = int(run[-1] / sleepers)
        for k in range(n + 1):
            p, way = at(k * sleepers)
            side = way.cross(Vector((0, 0, 1))).normalized()
            half, wide = 0.5 + rng.uniform(-0.05, 0.05), way * 0.075
            wood = GREY_TIMBER.varied(rng, 0.2)
            z = Vector((0, 0, 0.075))
            top = [
                p - side * half - wide + z,
                p + side * half - wide + z,
                p + side * half + wide + z,
                p - side * half + wide + z,
            ]
            b.face(top, wood, (0, 0, 1))
            for i in range(4):
                a, c = top[i], top[(i + 1) % 4]
                b.face([a, c, c - z, a - z], wood.shaded(0.75), (a + c) / 2 - p)
        for off in (-GAUGE / 2, GAUGE / 2):
            rail = []
            for k, p in enumerate(spots):
                way = (spots[min(k + 1, len(spots) - 1)] - spots[max(k - 1, 0)]).normalized()
                rail.append(
                    p + way.cross(Vector((0, 0, 1))).normalized() * off + Vector((0, 0, 0.125))
                )
            b.bar(rail, 0.045, 0.1, RAIL)


def railway(b: Place) -> None:
    line = curved([(*p, 0.03) for p in LINE], 6)
    track(b, line)
    spots = [Vector(p) for p in line]
    run = along(spots)

    def stand(s: float) -> tuple[Vector, float]:
        k = next(k for k in range(len(run) - 1) if run[k + 1] >= s)
        way = spots[k + 1] - spots[k]
        return spots[k] + way * ((s - run[k]) / (run[k + 1] - run[k])), math.degrees(
            math.atan2(way.y, way.x)
        )

    for s, load, seed in ((5.6, 0.8, 1), (7.9, 1.0, 2), (10.2, 0.45, 3), (17.6, 1.0, 4)):
        p, turn = stand(s)
        with b.moved(p.x, p.y, p.z + 0.15, turn):
            skip(b, load, seed)


def skip(b: Place, load: float, seed: int, tipped: float = 0.0) -> None:
    """A tipping skip: a trough of iron with a V for its end on a frame with four small wheels, standing about the origin on its
    rails and running along x. `load` is how full it is."""
    rng = random.Random(seed)
    green = SKIP.varied(rng, 0.12)
    with b.slight():
        for y in (-0.36, 0.36):
            b.box((-0.86, 0.86), (y - 0.04, y + 0.04), (0.2, 0.32), RUSTY.shaded(0.8))
        for x in (-0.86, 0.86):
            b.box((x - 0.05, x + 0.05), (-0.4, 0.4), (0.2, 0.32), RUSTY.shaded(0.8))
            b.box(
                (x + math.copysign(0.05, x) - 0.05, x + math.copysign(0.05, x) + 0.05),
                (-0.13, 0.13),
                (0.18, 0.34),
                RUSTY,
            )
        for x in (-0.42, 0.42):
            for y in (-GAUGE / 2, GAUGE / 2):
                b.turned(
                    (x, y - 0.035, 0.16), (x, 1, 0.16), [(0.0, 0.16), (0.07, 0.16)], IRON_GREY, 10
                )
        for x in (-0.72, 0.72):
            b.sheet(
                "front",
                [(-0.28, 0.32), (0.28, 0.32), (0.1, 0.62), (-0.1, 0.62)],
                (x - 0.03, x + 0.03),
                RUSTY.shaded(0.85),
            )
    shape = [
        (-0.68, 1.16),
        (-0.66, 0.98),
        (-0.2, 0.46),
        (0.0, 0.4),
        (0.2, 0.46),
        (0.66, 0.98),
        (0.68, 1.16),
    ]
    with b.moved(0, 0, 0.55, tipped, "X"), b.moved(0, 0, -0.55):
        for (y0, z0), (y1, z1) in pairwise(shape):
            ring = [(-0.72, y0, z0), (0.72, y0, z0), (0.72, y1, z1), (-0.72, y1, z1)]
            out = Vector((0, (z1 - z0), -(y1 - y0)))
            b.face(ring, green, out)
            b.face([(x * 0.98, y * 0.96, z + 0.02) for x, y, z in ring], green.shaded(0.62), -out)
        for x in (-0.72, 0.72):
            b.face([(x, y, z) for y, z in shape], green.shaded(0.94), (x, 0, 0))
            b.face([(x * 0.97, y, z) for y, z in shape], green.shaded(0.6), (-x, 0, 0))
        for y in (-0.68, 0.68):
            b.box((-0.74, 0.74), (y - 0.025, y + 0.025), (1.13, 1.18), green.shaded(1.15))
        for x in (-0.74, 0.74):
            b.box((x - 0.02, x + 0.02), (-0.68, 0.68), (1.13, 1.18), green.shaded(1.15))
        if load:
            half = 0.2 + 0.46 * load
            z = 0.5 + 0.6 * load
            with b.moved(0, 0, z):
                b.heap(
                    (0, 0, 0), (0.7, half), 0.30 * load, LOOSE, seed, rings=3, sides=12, rough=0.05
                )


def trestle(b: Place) -> None:
    """The timber ramp the skips are pushed up, and its head, where they are tipped."""
    x0, x1, high = RISE
    y, end = -5.0, 16.4
    rng = random.Random(15)

    def deck(x: float) -> float:
        return 0.03 + high * max(0.0, min(1.0, (x - x0) / (x1 - x0)))

    track(
        b,
        [
            Vector((x, y, deck(x) + 0.12 * min(1.0, (x - x0) / 1.5)))
            for x in (x0, 7.4, 9.0, 11.0, 12.4, x1, end)
        ],
        0.55,
    )
    for off in (-0.44, 0.44):
        for a, c in ((x0 + 0.9, x1), (x1, end + 0.1)):
            b.bar(
                [(a, y + off, deck(a) - 0.02), (c, y + off, deck(c) - 0.02)],
                0.16,
                0.26,
                GREY_TIMBER.varied(rng, 0.1),
            )
    for x in (8.4, 10.4, 12.2, x1 + 0.1, end - 0.15):
        top = deck(x) - 0.14
        for side in (-1, 1):
            b.bar(
                [(x, y + side * (0.42 + 0.22 * top), 0.0), (x, y + side * 0.42, top)],
                0.18,
                0.18,
                GREY_TIMBER.varied(rng, 0.14),
                (1, 0, 0),
            )
        b.box(
            (x - 0.1, x + 0.1),
            (y - 0.85, y + 0.85),
            (top - 0.04, top + 0.12),
            GREY_TIMBER.varied(rng, 0.1),
        )
        if top > 1.3:
            for side in (-1, 1):
                b.bar(
                    [
                        (x + 0.1, y - side * (0.42 + 0.19 * top), 0.35),
                        (x + 0.1, y + side * 0.45, top - 0.15),
                    ],
                    0.05,
                    0.14,
                    GREY_TIMBER.varied(rng, 0.14),
                    (0, 0, 1),
                )
    # the head: a deck of planks with a rail on the side away from the heap
    for k in range(11):
        u = x1 + 0.05 + 0.25 * k
        b.box(
            (u + 0.01, u + 0.24),
            (y - 1.15, y + 1.3),
            (high + 0.0, high + 0.07),
            GREY_TIMBER.varied(rng, 0.16),
        )
    with b.slight():
        for u in (x1 + 0.1, x1 + 1.4, end + 0.05):
            b.box((u - 0.05, u + 0.05), (y + 1.2, y + 1.3), (high, high + 1.05), GREY_TIMBER)
        for z in (0.55, 1.0):
            b.box(
                (x1 + 0.05, end + 0.1),
                (y + 1.22, y + 1.27),
                (high + z - 0.05, high + z + 0.05),
                GREY_TIMBER,
            )
            b.box(
                (end + 0.02, end + 0.08),
                (y - 0.2, y + 1.3),
                (high + z - 0.05, high + z + 0.05),
                GREY_TIMBER,
            )
    with b.moved(15.1, y, high + 0.27):
        skip(b, 0.55, 7, 38)
    # what has been tipped: a tall cone of clean sand under the head, still running down
    b.heap(
        (15.3, y - 2.35, -0.02),
        (3.5, 3.0),
        2.75,
        LOOSE,
        51,
        rings=8,
        sides=30,
        rough=0.035,
        flat=0.03,
    )
    with b.soft():
        fall = [
            Vector((15.1 + dx, y - 0.95 - 0.5 * t, high + 0.62 - 1.5 * t * t - 0.2 * t))
            for t in (0.0, 0.35, 0.7, 1.0)
            for dx in (-0.42 + 0.16 * t, 0.42 - 0.16 * t)
        ]
        for k in range(3):
            ring = [fall[2 * k], fall[2 * k + 1], fall[2 * k + 3], fall[2 * k + 2]]
            b.face(ring, LOOSE.shaded(1.03), (0, -1, 0.4))


def camp(b: Place) -> None:
    """What else is about: the screens the gravel is sifted out with, the men's hut, planks, a pool where the water comes up."""
    rng = random.Random(23)
    # two screens propped before their heaps, and the gravel that would not go through
    for x, y, turn in ((3.0, -7.6, 8), (5.9, -8.0, -6)):
        with b.moved(x, y, 0, turn):
            screen(b)
        b.heap(
            (x - 0.1, y + 1.15, -0.02),
            (1.35, 1.05),
            0.95,
            LOOSE,
            int(60 + x),
            rings=5,
            sides=16,
            rough=0.04,
        )
        b.heap(
            (x + 0.2, y - 0.95, -0.02),
            (0.95, 0.65),
            0.42,
            GRAVEL,
            int(70 + x),
            rings=3,
            sides=12,
            rough=0.1,
        )
    hut(b, (-10.4, -6.7), 14)
    for k in range(4):
        with b.moved(-6.4 + 0.1 * k, -5.0 + 0.32 * k, 0.03 + 0.055 * k, rng.uniform(-7, 7)):
            b.box((-1.7, 1.7), (-0.13, 0.13), (0.0, 0.05), GREY_TIMBER.varied(rng, 0.15))
    # a ladder up the face to the ledge
    with b.slight():
        for side in (-0.2, 0.2):
            b.tube((-7.0 + side, 1.9, 0.0), (-7.0 + side, 3.9, 4.6), 0.035, TIMBER.shaded(1.3), 5)
        for k in range(1, 13):
            t = k / 13
            b.tube(
                (-7.2, 1.9 + 2.0 * t, 4.6 * t),
                (-6.8, 1.9 + 2.0 * t, 4.6 * t),
                0.02,
                TIMBER.shaded(1.2),
                4,
            )


def screen(b: Place) -> None:
    """A sieve as high as a man, its wire in a frame, leaning on two props."""
    lean = 0.62
    with b.slight():
        for u in (-0.6, 0.6):
            b.bar([(u, -0.35, 0.0), (u, -0.35 + 1.75 * lean, 1.75)], 0.07, 0.07, TIMBER, (0, -1, 1))
            b.bar(
                [(u, 1.05, 0.0), (u, -0.35 + 1.6 * lean, 1.6)],
                0.05,
                0.05,
                TIMBER.shaded(0.85),
                (0, 1, 1),
            )
        for t in (0.08, 1.7):
            b.bar(
                [(-0.63, -0.35 + t * lean, t), (0.63, -0.35 + t * lean, t)],
                0.07,
                0.07,
                TIMBER,
                (0, -1, 1),
            )
        b.face(
            [
                (-0.57, -0.33 + 0.1 * lean, 0.1),
                (0.57, -0.33 + 0.1 * lean, 0.1),
                (0.57, -0.33 + 1.68 * lean, 1.68),
                (-0.57, -0.33 + 1.68 * lean, 1.68),
            ],
            like((104, 100, 96)),
            (0, -1, 0.6),
        )
        for k in range(9):
            u = -0.5 + 0.125 * k
            b.bar(
                [(u, -0.36 + 0.1 * lean, 0.1), (u, -0.36 + 1.68 * lean, 1.68)],
                0.018,
                0.02,
                IRON_GREY.shaded(1.8),
                (0, -1, 0.6),
            )


def hut(b: Place, at: tuple[float, float], turn: float) -> None:
    """The men's hut: tarred boards under a felted roof, a green door, a stovepipe."""
    long, deep, eave, top = 1.75, 1.25, 2.05, 2.85
    with b.moved(*at, 0, turn):
        for way, half, out in ((0, long, deep), (180, long, deep)):
            with b.on_wall(way, out):
                b.wall(
                    [(-half, 0.05), (half, 0.05), (half, eave), (-half, eave)],
                    TAR,
                    (),
                    5.0,
                    1.0,
                    0.05,
                )
        for way in (90, 270):
            with b.on_wall(way, long):
                b.wall(
                    [(-deep, 0.05), (deep, 0.05), (deep, eave), (0, top), (-deep, eave)],
                    TAR,
                    (),
                    6.0,
                    1.0,
                    0.05,
                )
        with b.on_wall(0, deep), b.moved(0, -0.02):
            b.barn_boards(
                [(-1.35, 0.1), (-0.55, 0.1), (-0.55, 1.85), (-1.35, 1.85)], SKIP, (), 3, 0.16, 0.08
            )
            b.box((0.3, 1.2), (-0.03, 0.0), (0.95, 1.6), like((206, 200, 188)))
            b.face(
                [
                    (0.37, -0.035, 1.02),
                    (1.13, -0.035, 1.02),
                    (1.13, -0.035, 1.53),
                    (0.37, -0.035, 1.53),
                ],
                Paint((48, 60, 72), "glass"),
                (0, -1, 0),
            )
            b.box((0.735, 0.765), (-0.045, -0.03), (1.0, 1.55), like((206, 200, 188)))
        over = 0.22
        pitch = (top - eave) / deep
        low = eave - over * pitch + 0.05
        for way in (-1, 1):
            eave_ = [
                (-long - 0.2, way * (deep + over), low),
                (long + 0.2, way * (deep + over), low),
            ]
            ridge = [(-long - 0.2, 0, top + 0.05), (long + 0.2, 0, top + 0.05)]
            if way > 0:
                eave_, ridge = eave_[::-1], ridge[::-1]
            b.slope(tuple(eave_), tuple(ridge), FELT, 7.0 + way, 0.06, 0.9, sag=0.02)
        b.turned(
            (0.9, 0.35, 2.3),
            (0.9, 0.35, 9),
            [(0.0, 0.07), (1.15, 0.07), (1.15, 0.13), (1.3, 0.02)],
            IRON_GREY,
            8,
            caps=False,
        )
        with b.slight():
            b.tube(
                (-0.3, -deep - 0.32, 0.0), (-0.18, -deep - 0.03, 1.5), 0.02, TIMBER.shaded(1.4), 5
            )
            b.tube(
                (-0.05, -deep - 0.3, 0.0), (0.02, -deep - 0.03, 1.45), 0.02, TIMBER.shaded(1.4), 5
            )


def spade(b: Place, grip: Vector, blade: Vector, load: bool) -> None:
    way = (blade - grip).normalized()
    b.tube(grip, blade, 0.018, TIMBER.shaded(1.3), 5)
    side = way.cross(Vector((0, 0, 1))).normalized() * 0.13
    tip = blade + way * 0.32
    b.face(
        [blade - side, blade + side, tip + side * 0.8, tip - side * 0.8],
        IRON_GREY.shaded(1.5),
        (0, 0, 1),
    )
    if load:
        b.ball(tuple(blade + way * 0.16 + Vector((0, 0, 0.05))), 0.13, LOOSE.as_("matte"), 7, 0.6)


def people(b: Place) -> None:
    straw = Look(
        like((214, 206, 186)),
        "straw",
        STRAW,
        trim=SKIN,
        skin=SKIN,
        hair=BROWN_HAIR,
        legs=like((94, 82, 70)),
    )
    cap = Look(
        like((114, 126, 142)),
        "cap",
        like((84, 76, 68)),
        trim=SKIN,
        skin=SKIN,
        hair=GREY_HAIR,
        beard=True,
        legs=like((88, 78, 70)),
    )
    # digging at the foot of the face, and filling the skips
    for x, y, turn, look, load in (
        (-12.6, 1.4, 64, straw, False),
        (-9.4, 1.5, 268, cap, True),
        (-6.0, 1.7, 250, straw, True),
    ):
        with b.somebody(x, y, turn, 0.05):
            b.worker(look, ((0.58, -0.14, 0.82), (0.26, 0.2, 0.92)), 30, 0.24, 0, 6)
            spade(b, Vector((0.08, 0.32, 1.0)), Vector((0.92, -0.32, 0.6)), load)
    # pushing a skip to the ramp
    with b.somebody(0.5, -2.05, -38, 0.05):
        b.worker(cap, ((0.62, -0.24, 1.02), (0.62, 0.24, 1.02)), 34, 0.34, 0, -8)
    # tipping at the head
    with b.somebody(14.0, -4.15, -52, RISE[2] + 0.07):
        b.worker(straw, ((0.55, -0.16, 1.18), (0.55, 0.2, 1.1)), 18, 0.16, 0, 10)
    # throwing sand at a screen
    with b.somebody(3.2, -9.0, 78, 0.02):
        b.worker(
            straw._replace(coat=like((166, 138, 104))),
            ((0.5, -0.2, 1.16), (0.24, 0.2, 0.94)),
            6,
            0.2,
            0,
            0,
        )
        spade(b, Vector((0.05, 0.32, 0.8)), Vector((0.78, -0.36, 1.36)), True)
    with b.somebody(-3.6, -6.9, 20, 0.02):
        b.worker(
            cap._replace(coat=like((90, 84, 80)), beard=False),
            ((0.14, -0.24, 1.0), (0.2, 0.2, 1.14)),
            0,
            0.03,
            24,
            0,
        )


def ground(b: Place, foot: list[Vector], edge: list[Vector]) -> None:
    """The floor of the pit: loose sand, trodden and driven, damp round its pool, running out before the bank into the grass."""
    inside = [(p.x, p.y) for p in foot]
    busy = [
        [(-13, -5.6), (-6, -5.6), (1, -6.4), (8, -7.0), (15.6, -7.2)],
        [(-12, -2), (-2, -1.5), (6, -3.4), (13, -4.2)],
        [(-9, 1.5), (4, 2.2), (12, 0.2)],
    ]
    pool = (-2.6, -4.3)

    def bare(u: float, v: float) -> float:
        reach = min(off_line(u, v, line) for line in busy)
        wall = off_line(u, v, inside)
        return max(1.25 - max(0.0, reach - 1.9) / 1.7, 1.2 - wall / 1.2)

    old = weathered(9.0, 0.08, 0.07, 1.8)

    def wet(u: float, v: float) -> float:
        return math.hypot((u - pool[0]) / 1.35, v - pool[1])

    b.lay(bare, (-19.2, 20.2), (-10.6, 5.4), FLOOR, 5, 0.8, tint=old, wander=1.0)
    b.lay(
        lambda u, v: (2.5 - wet(u, v)) / 1.3,
        (-7, 4),
        (-7, 0),
        DAMP,
        6,
        0.55,
        0.047,
        most=0.85,
        wander=0.6,
    )
    rim = []
    for k in range(40):
        t = math.tau * k / 40
        way = Vector((math.cos(t), math.sin(t), 0))
        r = (
            1.0
            + 0.34 * noise.noise(way * 1.3 + Vector((0, 0, 7.0)))
            + 0.12 * noise.noise(way * 4.0 + Vector((0, 0, 3.0)))
        )
        rim.append((Vector((pool[0] + 1.5 * r * way.x, pool[1] + r * way.y, 0.056)), way))
    b.face([p for p, _ in rim], POOL, (0, 0, 1))
    with b.slight(), b.even():
        for (p, way), (q, way_) in zip(rim, [*rim[1:], rim[0]], strict=True):
            b.face(
                [
                    p,
                    q,
                    q + way_ * 0.14 - Vector((0, 0, 0.004)),
                    p + way * 0.14 - Vector((0, 0, 0.004)),
                ],
                DAMP.shaded(0.8),
                (0, 0, 1),
            )
    # tracks of barrows and boots
    rng = random.Random(3)
    stones = [(rng.uniform(-14, 15), rng.uniform(-9, 2), 0.05) for _ in range(120)]
    b.clods(
        [p for p in stones if bare(p[0], p[1]) > 0.8 and wet(p[0], p[1]) > 1.5],
        (0.025, 0.07),
        like((176, 160, 136)),
        rng,
        fine=True,
    )
