"""Live animals in their pens: cattle, pigs, sheep and hens, each at its true size and no two standing alike.

An animal is drawn about the origin with its feet on the ground and its nose forward along x, then its neck is bent to one
side or down and it is stood in the pen.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from goods_kit import STRAW, cord, skin, spun, strands, woolly
from mathutils import Vector, noise
from train_kit import Paint, Train, patches
from wagon_kit import DARK, Bed
from wagon_loads import matte

Oval = tuple[tuple[float, float, float], float, float, float]
"""A slice of an animal: its middle, and how far it reaches up, down and to each side."""


def fuller(line: Sequence[Oval], steps: int) -> list[Oval]:
    """The slices of a body with others put in between on a smooth curve through them."""
    rows = [(*middle, *rest) for middle, *rest in line]
    out = []
    for k in range(len(rows) - 1):
        before, a, b, after = (
            rows[max(0, k - 1)],
            rows[k],
            rows[k + 1],
            rows[min(len(rows) - 1, k + 2)],
        )
        for i in range(steps):
            u = i / steps
            row = [
                0.5
                * (
                    2 * q
                    + (r - p) * u
                    + (2 * p - 5 * q + 4 * r - s) * u * u
                    + (3 * q - p - 3 * r + s) * u**3
                )
                for p, q, r, s in zip(before, a, b, after, strict=True)
            ]
            out.append((tuple(row[:3]), *(max(0.004, v) for v in row[3:])))
    return [*out, line[-1]]


def flesh(t: Train, line: Sequence[Oval], paint: Paint | Sequence[Paint], n: int = 12, power: float = 2.0, ends: tuple[bool, bool] = (True, True),
          swell: Callable[[Vector], float] | None = None) -> None:  # fmt: skip
    """A body, a neck, a head or a leg, through slices along it."""
    spots = [Vector(middle) for middle, *_ in line]
    rings = []
    for k, (_, up, down, wide) in enumerate(line):
        way = (spots[min(k + 1, len(spots) - 1)] - spots[max(k - 1, 0)]).normalized()
        side = Vector((0, 0, 1)).cross(way)
        if side.length < 0.35:
            side = Vector((0, 1, 0)) - way * way.y
        side.normalize()
        over = way.cross(side)
        ring = []
        for a in spun(n):
            c, s = math.cos(a), math.sin(a)
            full = (abs(c) ** power + abs(s) ** power) ** (-1 / power)
            p = spots[k] + side * wide * c * full + over * (up if s > 0 else down) * s * full
            if swell:
                p = spots[k] + (p - spots[k]) * swell(p)
            ring.append(p)
        rings.append(ring)
    first, last = (paint, paint) if isinstance(paint, Paint) else (paint[0], paint[-1])
    skin(t, rings, paint, first if ends[0] else None, last if ends[1] else None)


def turning(
    at: float, reach: float, turn: float, dip: float, high: float
) -> Callable[[Vector], Vector]:
    """Bends what is forward of `at`: `turn` degrees to the left by `reach` further on, and `dip` degrees down about a point
    `high` over the ground."""
    side, down = math.radians(turn), math.radians(dip)

    def by(p: Vector) -> Vector:
        share = min(1.0, max(0.0, (p.x - at) / reach))
        share = share * share * (3 - 2 * share)
        if not share:
            return p
        u, w = p.x - at, p.z - high
        c, s = math.cos(down * share), math.sin(down * share)
        u, w = u * c + w * s, w * c - u * s
        c, s = math.cos(side * share), math.sin(side * share)
        return Vector((at + u * c - p.y * s, u * s + p.y * c, high + w))

    return by


def blend(edge: float, soft: float, value: float) -> float:
    return min(1.0, max(0.0, (value - edge) / soft + 0.5))


def litter(t: Train, bed: Bed, z: float, rng: random.Random, n: int = 420) -> None:
    """Straw trodden into the floor."""
    seed = rng.uniform(0, 50)
    level = lambda x, y: z + 0.012 + 0.02 * noise.noise(Vector((x * 3, y * 3, seed)))
    nx, ny = 24, 8
    at = lambda i, j: Vector((bed.x + bed.half * (2 * i / nx - 1), bed.wide * (2 * j / ny - 1), 0))
    with t.tinted(patches(0.25, 0.4, seed)):
        for i in range(nx):
            for j in range(ny):
                corners = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
                for p in corners:
                    p.z = level(p.x, p.y)
                t.face(corners, STRAW.shaded(0.68), (0, 0, 1))
    strands(t, bed, level, n, rng, STRAW.shaded(0.95), (0.12, 0.32), 0.012)


# Cattle


COW: list[Oval] = [
    ((-0.735, 0, 0.98), 0.09, 0.13, 0.09), ((-0.69, 0, 0.965), 0.18, 0.25, 0.185), ((-0.56, 0, 0.94), 0.255, 0.31, 0.25), ((-0.34, 0, 0.91), 0.26, 0.345, 0.275),
    ((-0.08, 0, 0.88), 0.27, 0.39, 0.3), ((0.2, 0, 0.88), 0.28, 0.39, 0.29), ((0.42, 0, 0.91), 0.305, 0.385, 0.24), ((0.56, 0, 0.94), 0.275, 0.33, 0.185),
    ((0.67, 0, 0.98), 0.2, 0.24, 0.12), ((0.72, 0, 1.0), 0.09, 0.12, 0.06),
]  # fmt: skip
COW_NECK: list[Oval] = [
    ((0.36, 0, 0.98), 0.21, 0.28, 0.15),
    ((0.6, 0, 1.055), 0.185, 0.26, 0.125),
    ((0.78, 0, 1.15), 0.145, 0.195, 0.1),
    ((0.91, 0, 1.24), 0.085, 0.13, 0.08),
]
COW_HEAD: list[Oval] = [
    ((0.835, 0, 1.3), 0.035, 0.06, 0.06), ((0.875, 0, 1.28), 0.085, 0.13, 0.105), ((0.96, 0, 1.232), 0.088, 0.148, 0.116), ((1.06, 0, 1.17), 0.07, 0.108, 0.088),
    ((1.15, 0, 1.108), 0.056, 0.074, 0.07), ((1.215, 0, 1.066), 0.056, 0.066, 0.075), ((1.25, 0, 1.045), 0.034, 0.044, 0.056),
]  # fmt: skip


def bones(p: Vector) -> float:
    """By how much a cow's hide stands out at a spot: at her hips and shoulders and along her back, and sinks at her flanks."""
    near = lambda q, r: math.exp(-((q / r) ** 2))
    side = min(1.0, abs(p.y) / 0.2)
    hips = near(p.x + 0.43, 0.075) * near(abs(p.y) - 0.19, 0.075) * near(p.z - 1.13, 0.1)
    flank = near(p.x + 0.25, 0.12) * near(p.z - 0.98, 0.15) * side
    shoulder = near(p.x - 0.42, 0.11) * near(p.z - 0.93, 0.22) * side
    spine = near(p.y, 0.045) if p.z > 1.05 else 0.0
    ribs = (
        0.4 * side * near(p.z - 0.9, 0.2) * max(0.0, math.cos(p.x * 62))
        if -0.12 < p.x < 0.26
        else 0.0
    )
    return 1 + 0.1 * hips - 0.075 * flank + 0.045 * shoulder + 0.03 * spine + 0.012 * ribs


def cow(
    t: Train,
    coat: Paint,
    other: Paint | None,
    face: Paint,
    kind: str,
    rng: random.Random,
    turn: float,
    dip: float,
    nose: Paint,
) -> None:
    """A cow of the 1850s, about 1.2 m at the shoulder: horned, bony at the hips, her coat of two colours."""
    seed = rng.uniform(0, 90)
    horn, hoof = Paint((226, 214, 180), "paint"), Paint((62, 52, 46), "paint")
    under = other or coat
    bend = turning(0.4, 0.42, turn, dip, 1.0)

    def spots(p: Vector) -> float:
        if kind == "patched":
            v = noise.noise(Vector((p.x * 2.1 + seed, p.y * 2.4, p.z * 2.4)))
            return blend(0.05, 0.05, v) * blend(0.42, 0.08, p.z)
        belly = blend(0.62, 0.06, 1.24 - p.z - 0.05 * noise.noise(p * 5)) if p.x > -0.55 else 0.0
        chest = blend(0.52, 0.07, p.x + 0.05 * noise.noise(p * 6)) * blend(0.0, 0.06, 1.0 - p.z)
        mane = (
            blend(0.0, 0.05, 0.05 - abs(p.y)) * blend(0.36, 0.1, p.x) * blend(1.1, 0.05, p.z)
            if kind == "faced"
            else 0.0
        )
        return max(belly * 0.96, chest, mane)

    blaze = lambda p: (
        blend(0.0, 0.03, 0.038 - abs(p.y)) * blend(0.9, 0.08, p.x) if kind == "patched" else 0.0
    )
    with t.soft(), t.bent(bend):
        with t.worn(under, spots), t.tinted(patches(0.16, 0.1, seed)):
            flesh(
                t,
                [((x, y, z), a * 0.975, b * 0.975, c * 0.975) for (x, y, z), a, b, c in COW],
                coat,
                11,
                2.2,
            )
            flesh(t, COW_NECK, coat, 10, ends=(False, True))
            with t.fine():
                flesh(t, fuller(COW, 4), coat, 22, 2.2, swell=bones)
                flesh(
                    t,
                    fuller(
                        [
                            ((x, y, z), a * 1.02, b * 1.02, c * 1.02)
                            for (x, y, z), a, b, c in COW_NECK
                        ],
                        3,
                    ),
                    coat,
                    18,
                    ends=(False, True),
                )
        with t.worn(matte(244, 238, 228), blaze):
            flesh(t, fuller(COW_HEAD[:5], 2), face, 14, 2.3, ends=(True, False))
        flesh(t, fuller(COW_HEAD[4:], 2), nose, 12, 2.4, ends=(False, True))
        for s in (-1, 1):
            ear = [
                ((0.885, s * 0.09, 1.315), 0.02, 0.02, 0.02),
                ((0.865, s * 0.165, 1.31), 0.05, 0.05, 0.014),
                ((0.85, s * 0.24, 1.285), 0.038, 0.038, 0.01),
                ((0.845, s * 0.275, 1.27), 0.008, 0.008, 0.005),
            ]
            leaf(t, ear, (coat if kind == "faced" else face).shaded(0.84))
            line = [
                (0.885, s * 0.06, 1.355),
                (0.88, s * 0.135, 1.372),
                (0.91, s * 0.19, 1.392),
                (0.972, s * 0.196, 1.418),
                (1.008, s * 0.18, 1.438),
            ]
            tapered(t, line, (0.026, 0.025, 0.02, 0.012, 0.003), horn, 8)
    with t.soft(), t.tinted(patches(0.16, 0.1, seed)):
        for x, sy, back in (
            (0.42, -1, False),
            (0.45, 1, False),
            (-0.5, -1, True),
            (-0.46, 1, True),
        ):
            y, step = sy * 0.155, rng.uniform(-0.05, 0.05)
            sock = under if other else coat.shaded(0.86)
            if back:
                line = [((x + 0.01, y * 0.9, 0.98), 0.15, 0.13, 0.06), ((x + 0.02, y, 0.76), 0.145, 0.12, 0.078), ((x, y, 0.6), 0.075, 0.08, 0.055), ((x - 0.075, y, 0.44), 0.044, 0.05, 0.04),
                        ((x - 0.06 + 0.4 * step, y, 0.27), 0.032, 0.034, 0.03), ((x - 0.045 + 0.8 * step, y, 0.12), 0.036, 0.038, 0.035), ((x - 0.02 + step, y, 0.065), 0.045, 0.04, 0.042)]  # fmt: skip
            else:
                line = [((x + 0.02, y * 0.72, 0.9), 0.09, 0.09, 0.04), ((x + 0.01, y * 0.94, 0.7), 0.082, 0.09, 0.066), ((x, y, 0.52), 0.052, 0.054, 0.046), ((x + 0.012, y, 0.4), 0.05, 0.046, 0.044),
                        ((x + 0.4 * step, y, 0.25), 0.032, 0.032, 0.03), ((x + 0.8 * step, y, 0.12), 0.036, 0.036, 0.035), ((x + 0.02 + step, y, 0.065), 0.045, 0.04, 0.042)]  # fmt: skip
            with t.worn(sock, lambda p: 0.0 if kind == "plain" else blend(0.42, 0.08, 0.85 - p.z)):
                flesh(t, line, coat, 9, ends=(False, False))
            x_ = line[-1][0][0]
            flesh(
                t,
                [((x_, y, 0.07), 0.043, 0.04, 0.041), ((x_ + 0.012, y, 0.0), 0.058, 0.05, 0.048)],
                hoof,
                9,
            )
        flesh(
            t,
            [
                ((-0.46, 0, 0.6), 0.05, 0.05, 0.08),
                ((-0.4, 0, 0.555), 0.1, 0.1, 0.13),
                ((-0.28, 0, 0.545), 0.09, 0.08, 0.125),
                ((-0.2, 0, 0.57), 0.04, 0.04, 0.07),
            ],
            matte(224, 176, 160),
            9,
        )
        swing = rng.uniform(-0.09, 0.09)
        tapered(
            t,
            [
                (-0.6, 0, 1.12),
                (-0.735, swing * 0.1, 1.09),
                (-0.785, swing * 0.4, 0.98),
                (-0.79, swing * 0.7, 0.78),
                (-0.785, swing, 0.6),
            ],
            (0.03, 0.032, 0.024, 0.017, 0.017),
            coat.shaded(0.94),
            7,
        )
        brush = under if other and kind != "patched" else coat.shaded(0.6)
        tapered(
            t,
            [
                (-0.785, swing, 0.62),
                (-0.79, swing * 1.1, 0.53),
                (-0.785, swing * 1.2, 0.42),
                (-0.78, swing * 1.2, 0.36),
            ],
            (0.018, 0.04, 0.034, 0.006),
            brush,
            7,
        )
        for s in (-1, 1):
            for x in (-0.36, -0.3):
                t.turned(
                    (x, s * 0.055, 0.49),
                    (x + 0.004, s * 0.058, 0.43),
                    [(0, 0.014), (0.035, 0.013), (0.045, 0.006)],
                    matte(214, 158, 144),
                    6,
                )
    with t.fine(), t.bent(bend):
        for s in (-1, 1):
            eye = Vector((0.984, s * 0.104, 1.262))
            t.turned(
                eye - Vector((0, s * 0.012, 0)),
                eye + Vector((0.1, s, 0.25)),
                [(0, 0.021), (0.012, 0.018), (0.018, 0.0)],
                Paint((30, 22, 20), "gloss"),
                8,
            )
            t.pipe(
                [
                    eye + Vector((-0.024, 0.0, 0.006)),
                    eye + Vector((0.0, s * 0.008, 0.026)),
                    eye + Vector((0.026, 0.0, 0.0)),
                ],
                0.006,
                face.shaded(0.72),
                4,
                0,
            )
            hole = Vector((1.247, s * 0.034, 1.074))
            t.turned(
                hole,
                hole + Vector((0.8, s * 0.5, 0.35)),
                [(0, 0.014), (0.004, 0.012)],
                nose.shaded(0.4),
                7,
            )
            t.turned(
                (0.882, s * 0.115, 1.367),
                (0.88, s * 0.135, 1.372),
                [(0, 0.026), (0.006, 0.0262)],
                horn.shaded(0.6),
                8,
            )
        t.pipe(
            [(1.2, -0.066, 1.028), (1.245, 0, 1.01), (1.2, 0.066, 1.028)],
            0.004,
            nose.shaded(0.5),
            3,
            0,
        )
        for _ in range(22):
            a = rng.uniform(-1, 1)
            root = Vector((0.9 + rng.uniform(-0.02, 0.05), a * 0.055, 1.366))
            tip = root + Vector((rng.uniform(0.03, 0.085), a * 0.03, rng.uniform(-0.03, 0.012)))
            t.face(
                [root + Vector((0, 0.011, 0)), root - Vector((0, 0.011, 0)), tip],
                face.shaded(rng.uniform(0.8, 1.05)),
                (0, 0, 1),
            )
        halter = matte(168, 128, 78)
        over = Vector((0.54, 0, 0.84))
        noseband = Vector((1.11, 0, 1.137))
        cord(
            t,
            [
                noseband
                + Vector((0, 0.086 * math.cos(a), 0))
                + over * math.sin(a) * (0.069 if math.sin(a) > 0 else 0.1)
                for a in spun(14)
            ],
            0.0085,
            halter,
            4,
            True,
        )
        for s in (-1, 1):
            cord(
                t,
                [
                    noseband + Vector((0, s * 0.087, 0)),
                    Vector((0.97, s * 0.118, 1.215)),
                    Vector((0.9, s * 0.112, 1.29)),
                    Vector((0.872, s * 0.05, 1.372)),
                    Vector((0.868, 0.0, 1.376)),
                ],
                0.008,
                halter,
                4,
            )


def leaf(t: Train, line: Sequence[Oval], paint: Paint) -> None:
    """An ear: a flat leaf through some slices."""
    rows = []
    for (x, y, z), up, _, thick in line:
        rows.append(
            [
                Vector((x - up, y, z - 0.3 * up)),
                Vector((x, y, z + thick)),
                Vector((x + up, y, z - 0.2 * up)),
                Vector((x, y, z - thick - 0.4 * up)),
            ]
        )
    if line[-1][0][1] > line[0][0][1]:
        rows = [row[::-1] for row in rows]
    skin(t, rows, [paint, paint, paint.shaded(0.9)][: len(rows) - 1], paint, paint)


def tapered(
    t: Train, line: Sequence[Sequence[float]], radii: Sequence[float], paint: Paint, n: int = 7
) -> None:
    """A horn or a tail: round, along a bent line."""
    flesh(t, [(tuple(p), r, r, r) for p, r in zip(line, radii, strict=True)], paint, n)


def cattle(t: Train, bed: Bed, rng: random.Random) -> None:
    """Cows standing along the wagon, brown with white faces, black and white, and tan, their heads turned out over the
    rails."""
    litter(t, bed, bed.floor, rng)
    white, black, brown, tan = (
        matte(236, 230, 218),
        matte(50, 47, 48),
        matte(146, 78, 44),
        matte(184, 122, 74),
    )
    pink, grey = matte(212, 160, 144), matte(74, 66, 64)
    herd = [
        (brown, white, white, "faced", pink), (white, black, black, "patched", grey), (tan, None, tan.shaded(0.86), "plain", grey),
        (black, white, black, "patched", grey), (brown, white, white, "faced", pink), (white, matte(150, 78, 44), matte(150, 78, 44), "patched", pink),
    ]  # fmt: skip
    places = [
        (-1.72, -0.5, 1),
        (0.02, -0.52, 1),
        (1.72, -0.5, -1),
        (-1.76, 0.5, 1),
        (-0.02, 0.52, -1),
        (1.74, 0.5, -1),
    ]
    turns = [-46, -30, 44, 40, -44, -34]
    for (x, y, way), turn, (coat, other, face, kind, nose) in zip(places, turns, herd, strict=True):
        start = len(t.faces)
        cow(t, coat.varied(rng, 0.05), other, face, kind, rng, turn, rng.uniform(-4, 18), nose)
        settle(
            t,
            start,
            rng.uniform(0.9, 0.95),
            x - 0.14 * way + rng.uniform(-0.03, 0.03),
            y,
            bed.floor + 0.012,
            0 if way > 0 else 180,
        )


def settle(t: Train, start: int, big: float, x: float, y: float, z: float, turn: float) -> None:
    """Stands what was drawn since `start` in its place: made bigger or smaller, turned and moved."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    t.faces[start:] = [
        (
            [
                Vector(
                    (x + big * (p.x * c - p.y * s), y + big * (p.x * s + p.y * c), z + big * p.z)
                )
                for p in points
            ],
            *rest,
        )
        for points, *rest in t.faces[start:]
    ]


# Pigs


PIG: list[Oval] = [
    ((-0.505, 0, 0.42), 0.05, 0.08, 0.06), ((-0.475, 0, 0.41), 0.14, 0.16, 0.14), ((-0.36, 0, 0.395), 0.205, 0.215, 0.2), ((-0.1, 0, 0.375), 0.23, 0.235, 0.225), ((0.16, 0, 0.37), 0.225, 0.23, 0.215),
    ((0.33, 0, 0.375), 0.205, 0.215, 0.185), ((0.44, 0, 0.375), 0.175, 0.185, 0.155), ((0.53, 0, 0.36), 0.14, 0.155, 0.128), ((0.6, 0, 0.33), 0.1, 0.12, 0.1), ((0.67, 0, 0.3), 0.066, 0.076, 0.066),
    ((0.725, 0, 0.283), 0.054, 0.058, 0.055), ((0.74, 0, 0.28), 0.056, 0.06, 0.058),
]  # fmt: skip


def pig(t: Train, pink: Paint, rng: random.Random, turn: float, dip: float, lying: bool) -> None:
    """A pig: a long back, lop ears, a flat snout, and mud up to its belly."""
    mud = matte(120, 88, 62)
    seed = rng.uniform(0, 90)
    dirty = lambda p: max(
        0.85
        * blend(
            0.0, 0.16, 0.2 - p.z + 0.2 * noise.noise(Vector((p.x * 5 + seed, p.y * 5, p.z * 5)))
        ),
        0.7 * blend(0.3, 0.1, noise.noise(Vector((p.x * 3.4, p.y * 3.4 + seed, p.z * 3.4)))),
    )
    bend = turning(0.28, 0.32, turn, dip, 0.38)
    with t.soft(), t.worn(mud, dirty), t.tinted(patches(0.2, 0.08, seed)):
        with t.bent(bend):
            flesh(
                t,
                [((x, y, z), a * 0.975, b * 0.975, c * 0.975) for (x, y, z), a, b, c in PIG],
                pink,
                10,
                2.15,
                ends=(True, False),
            )
            with t.fine():
                flesh(t, fuller(PIG, 2), pink, 18, 2.15, ends=(True, False))
            tip = Vector((0.7405, 0, 0.278))
            t.face(
                [tip + Vector((0, 0.058 * math.cos(a), 0.058 * math.sin(a))) for a in spun(10)],
                pink.shaded(0.84),
                (1, 0, 0),
            )
            for s in (-1, 1):
                root, wide, end = (
                    Vector((0.465, s * 0.045, 0.535)),
                    Vector((0.44, s * 0.15, 0.5)),
                    Vector((0.69, s * 0.16, 0.395)),
                )
                ridge, inner, outer = (
                    Vector((0.57, s * 0.125, 0.51)),
                    Vector((0.59, s * 0.07, 0.468)),
                    Vector((0.58, s * 0.2, 0.43)),
                )
                for points, tone in (
                    ((root, ridge, end, inner), 0.94),
                    ((root, wide, outer, ridge), 0.88),
                    ((ridge, outer, end), 0.82),
                ):
                    t.face(points, pink.shaded(tone), (0.2, s * 0.4, 1))
                    t.face(
                        [p - Vector((0.004, 0, 0.012)) for p in points],
                        pink.shaded(0.68),
                        (-0.2, -s * 0.4, -1),
                    )
        for x, sy in ((0.3, -1), (0.33, 1), (-0.36, -1), (-0.33, 1)):
            step, y = rng.uniform(-0.03, 0.03), sy * 0.115
            if lying:
                flesh(
                    t,
                    [
                        ((x - 0.04, sy * 0.15, 0.24), 0.07, 0.07, 0.07),
                        ((x + 0.08, sy * 0.24, 0.225), 0.045, 0.045, 0.045),
                        ((x + 0.16, sy * 0.27, 0.215), 0.03, 0.03, 0.03),
                    ],
                    pink,
                    8,
                )
                continue
            flesh(
                t,
                [
                    ((x, y, 0.36), 0.1, 0.1, 0.075),
                    ((x - 0.01, y, 0.22), 0.068, 0.072, 0.056),
                    ((x, y, 0.12), 0.036, 0.038, 0.034),
                    ((x + 0.01 + step, y, 0.045), 0.032, 0.032, 0.03),
                ],
                pink,
                8,
                ends=(False, False),
            )
            flesh(
                t,
                [
                    ((x + 0.01 + step, y, 0.05), 0.033, 0.032, 0.031),
                    ((x + 0.02 + step, y, 0.0), 0.042, 0.034, 0.034),
                ],
                matte(110, 84, 74),
                8,
            )
    with t.fine():
        curl = []
        for k in range(15):
            a, r = 0.9 * k, 0.03 * min(1.0, k / 4)
            curl.append((-0.5 - 0.0085 * k, r * math.sin(a), 0.47 + r * math.cos(a)))
        t.pipe(curl, 0.0095, pink.shaded(0.94), 5, 0)
        with t.bent(bend):
            for s in (-1, 1):
                hole = Vector((0.7415, s * 0.022, 0.283))
                t.face(
                    [
                        hole + Vector((0.0008, 0.009 * math.cos(a), 0.013 * math.sin(a)))
                        for a in spun(7)
                    ],
                    matte(96, 52, 50),
                    (1, 0, 0),
                )
                eye = Vector((0.6, s * 0.082, 0.378))
                t.turned(
                    eye,
                    eye + Vector((0.35, s, 0.4)),
                    [(0, 0.012), (0.007, 0.01), (0.01, 0)],
                    Paint((34, 24, 24), "gloss"),
                    6,
                )
                t.pipe(
                    [(0.71, s * 0.05, 0.236), (0.64, s * 0.082, 0.232), (0.6, s * 0.094, 0.25)],
                    0.004,
                    pink.shaded(0.6),
                    3,
                    0,
                )
                t.pipe(
                    [(0.36, s * 0.13, 0.5), (0.4, s * 0.17, 0.42), (0.39, s * 0.165, 0.32)],
                    0.006,
                    pink.shaded(0.8),
                    3,
                    0.03,
                )
            for u in (0.655, 0.675, 0.695):
                t.pipe(
                    [
                        (u, -0.04, 0.338 - 0.35 * (u - 0.655)),
                        (u + 0.004, 0, 0.349 - 0.35 * (u - 0.655)),
                        (u, 0.04, 0.338 - 0.35 * (u - 0.655)),
                    ],
                    0.003,
                    pink.shaded(0.7),
                    3,
                    0,
                )
        for _ in range(36):
            x = rng.uniform(-0.42, 0.4)
            root = Vector(
                (x, rng.uniform(-0.05, 0.05), 0.602 - 0.13 * x * x - (0.035 if x > 0.25 else 0))
            )
            t.face(
                [
                    root + Vector((0, 0.004, 0)),
                    root - Vector((0, 0.004, 0)),
                    root + Vector((-0.035, rng.uniform(-0.01, 0.01), 0.018)),
                ],
                pink.shaded(rng.choice((0.8, 1.14))),
                (0, 0, 1),
            )


def pigs(t: Train, bed: Bed, rng: random.Random) -> None:
    """Pink pigs crowded together, some of them lying down."""
    litter(t, bed, bed.floor, rng)
    pinks = [
        matte(*c) for c in ((228, 152, 140), (234, 166, 154), (212, 134, 122), (222, 160, 142))
    ]
    ways = ((1, -1, 1), (-1, 1, 1), (1, 1, -1), (-1, 1, -1))
    for i, j, x, y in bed.spots(1.27, 0.66, 3):
        way = ways[i % 4][j]
        lying = (i, j) in ((0, 1), (2, 2), (3, 0))
        start = len(t.faces)
        pig(
            t,
            pinks[(i * 3 + j) % 4].varied(rng, 0.05),
            rng,
            rng.choice((-1, 1)) * rng.uniform(12, 44),
            rng.uniform(-8, 18),
            lying,
        )
        settle(t, start, rng.uniform(0.88, 0.98), x - 0.11 * way + rng.uniform(-0.03, 0.03), y * 0.98 + rng.uniform(-0.03, 0.03), bed.floor + (0.012 if not lying else -0.135),
               (0 if way > 0 else 180) + rng.uniform(-9, 9))  # fmt: skip


# Sheep


SHEEP: list[Oval] = [
    ((-0.42, 0, 0.41), 0.06, 0.09, 0.07), ((-0.385, 0, 0.405), 0.15, 0.17, 0.145), ((-0.23, 0, 0.395), 0.2, 0.2, 0.195), ((0.04, 0, 0.385), 0.205, 0.205, 0.205), ((0.24, 0, 0.395), 0.2, 0.2, 0.185),
    ((0.35, 0, 0.42), 0.17, 0.17, 0.145), ((0.41, 0, 0.44), 0.08, 0.09, 0.08),
]  # fmt: skip
SHEEP_NECK: list[Oval] = [
    ((0.22, 0, 0.46), 0.13, 0.13, 0.12),
    ((0.34, 0, 0.53), 0.115, 0.13, 0.105),
    ((0.42, 0, 0.615), 0.075, 0.1, 0.08),
]
SHEEP_HEAD: list[Oval] = [((0.36, 0, 0.675), 0.03, 0.03, 0.035), ((0.4, 0, 0.668), 0.055, 0.062, 0.058), ((0.455, 0, 0.642), 0.056, 0.068, 0.061), ((0.52, 0, 0.605), 0.045, 0.05, 0.047),
                          ((0.568, 0, 0.576), 0.036, 0.037, 0.039), ((0.588, 0, 0.564), 0.018, 0.02, 0.025)]  # fmt: skip


def sheep_(
    t: Train,
    wool: Paint,
    face: Paint,
    rng: random.Random,
    turn: float,
    dip: float,
    mark: Paint | None,
) -> None:
    """A black-faced sheep in full wool."""
    seed = rng.uniform(0, 90)
    locks = woolly(11.0, seed)
    swell = lambda p: 1 + 0.2 * (locks(p) - 0.62) + 0.05 * noise.noise(p * 4 + Vector((seed, 0, 0)))
    raddle = lambda p: blend(0.5, 0.5, 1.4 - math.dist(p, (-0.26, 0.05, 0.6)) / 0.09)
    bend = turning(0.24, 0.26, turn, dip, 0.46)
    with t.soft():
        with t.bent(bend):
            flesh(
                t,
                [((x, y, z), a * 0.93, b * 0.93, c * 0.93) for (x, y, z), a, b, c in SHEEP],
                wool.shaded(0.92),
                9,
            )
            flesh(t, SHEEP_NECK, wool.shaded(0.92), 8, ends=(False, True))
            with (
                t.fine(),
                t.tinted(lambda p: 0.62 + 0.46 * locks(p)),
                t.worn(mark or wool, raddle if mark else lambda p: 0.0),
            ):
                flesh(t, fuller(SHEEP, 2), wool, 19, swell=swell)
                flesh(
                    t,
                    fuller(
                        [
                            ((x, y, z), a * 1.08, b * 1.08, c * 1.08)
                            for (x, y, z), a, b, c in SHEEP_NECK
                        ],
                        2,
                    ),
                    wool,
                    11,
                    ends=(False, True),
                    swell=swell,
                )
            flesh(t, SHEEP_HEAD, face, 9)
            with t.tinted(lambda p: 0.72 + 0.34 * locks(p)):
                flesh(
                    t,
                    fuller(
                        [
                            ((0.35, 0, 0.7), 0.03, 0.03, 0.04),
                            ((0.395, 0, 0.715), 0.044, 0.05, 0.056),
                            ((0.445, 0, 0.7), 0.024, 0.04, 0.04),
                        ],
                        2,
                    ),
                    wool,
                    8,
                    swell=swell,
                )
            for s in (-1, 1):
                leaf(
                    t,
                    [
                        ((0.4, s * 0.045, 0.68), 0.014, 0, 0.01),
                        ((0.392, s * 0.1, 0.682), 0.03, 0, 0.007),
                        ((0.385, s * 0.155, 0.664), 0.012, 0, 0.004),
                    ],
                    face.shaded(1.2),
                )
        for x, sy in ((0.24, -1), (0.26, 1), (-0.29, -1), (-0.27, 1)):
            y, step = sy * 0.095, rng.uniform(-0.03, 0.03)
            flesh(
                t,
                [
                    ((x, y, 0.27), 0.036, 0.036, 0.034),
                    ((x, y, 0.14), 0.021, 0.021, 0.021),
                    ((x + step, y, 0.03), 0.019, 0.019, 0.019),
                    ((x + step + 0.01, y, 0.0), 0.028, 0.022, 0.024),
                ],
                face.shaded(0.92),
                5,
            )
        tapered(
            t,
            [(-0.4, 0, 0.5), (-0.45, 0, 0.44), (-0.455, 0, 0.33)],
            (0.035, 0.038, 0.02),
            wool.shaded(0.9),
            6,
        )
    with t.fine(), t.bent(bend):
        for s in (-1, 1):
            eye = Vector((0.468, s * 0.058, 0.655))
            t.turned(
                eye,
                eye + Vector((0.3, s, 0.3)),
                [(0, 0.011), (0.005, 0.009), (0.008, 0)],
                Paint((196, 156, 74), "gloss"),
                6,
            )
            t.turned(
                eye + Vector((0.002, s * 0.007, 0.003)),
                eye + Vector((0.3, s, 0.3)),
                [(0, 0.005), (0.003, 0.004)],
                DARK,
                5,
            )
            hole = Vector((0.583, s * 0.014, 0.583))
            t.face(
                [
                    hole + Vector((0.004 * math.sin(a), 0.007 * math.cos(a), 0.006 * math.sin(a)))
                    for a in spun(5)
                ],
                matte(150, 120, 112),
                (1, s * 0.3, 0.8),
            )


def sheep(t: Train, bed: Bed, rng: random.Random, above: float = 0.0) -> None:
    """White sheep with black faces on two decks."""
    wools = [matte(*c) for c in ((228, 214, 182), (212, 196, 162), (236, 224, 196))]
    face = matte(58, 52, 50)
    marks_ = [None, matte(186, 62, 52), None, matte(66, 96, 160), None]
    litter(t, bed, bed.floor, rng, 200)
    for level, z in enumerate((bed.floor, bed.z + above)):
        for i, j, x, y in bed.spots(0.84, 0.66, 3):
            if level == 0 and j == 1:
                continue
            way = 1 if rng.random() < 0.55 else -1
            start = len(t.faces)
            sheep_(
                t,
                wools[(i + j * 2 + level) % 3].varied(rng, 0.03),
                face.varied(rng, 0.12),
                rng,
                rng.uniform(-60, 60),
                rng.uniform(-10, 26),
                marks_[(i * 2 + j + level) % 5],
            )
            settle(
                t,
                start,
                rng.uniform(0.88, 0.97),
                x - 0.07 * way + rng.uniform(-0.04, 0.04),
                y + rng.uniform(-0.03, 0.03),
                z + 0.01,
                (0 if way > 0 else 180) + rng.uniform(-14, 14),
            )
    strands(t, bed, lambda x, y: bed.z + above + 0.004, 260, rng, STRAW, (0.1, 0.28), 0.011)


# Hens


HEN: list[Oval] = [
    ((-0.155, 0, 0.245), 0.018, 0.02, 0.018), ((-0.115, 0, 0.225), 0.045, 0.055, 0.045), ((-0.04, 0, 0.195), 0.068, 0.082, 0.072), ((0.04, 0, 0.19), 0.074, 0.088, 0.074), ((0.1, 0, 0.21), 0.066, 0.078, 0.058),
    ((0.135, 0, 0.255), 0.04, 0.05, 0.038), ((0.145, 0, 0.3), 0.026, 0.03, 0.026),
]  # fmt: skip


def hen(t: Train, plume: Paint, rng: random.Random, turn: float, low: float = 0.0) -> None:
    """A hen: her tail up, a red comb and wattles, a yellow beak."""
    red, yellow = matte(206, 48, 42), matte(226, 168, 62)
    dark = plume.shaded(0.74)
    foot = Vector((0, 0, -low))
    head = turning(0.1, 0.05, turn, 0, 0.3)
    with t.soft():
        with t.tinted(patches(0.05, 0.14, rng.uniform(0, 50))):
            flesh(t, [((x, y, z - low), a, b, c) for (x, y, z), a, b, c in HEN], plume, 8)
        with t.bent(head):
            flesh(
                t,
                [
                    ((0.115, 0, 0.32 - low), 0.012, 0.012, 0.012),
                    ((0.135, 0, 0.332 - low), 0.03, 0.03, 0.025),
                    ((0.165, 0, 0.332 - low), 0.024, 0.026, 0.021),
                    ((0.18, 0, 0.328 - low), 0.01, 0.012, 0.01),
                ],
                plume,
                7,
            )
            tapered(
                t, [(0.176, 0, 0.328 - low), (0.212, 0, 0.32 - low)], (0.0115, 0.002), yellow, 5
            )
    with t.bent(head):
        comb = [
            (0.112, 0.35),
            (0.106, 0.378),
            (0.122, 0.368),
            (0.13, 0.392),
            (0.143, 0.372),
            (0.155, 0.388),
            (0.165, 0.366),
            (0.178, 0.356),
            (0.165, 0.345),
        ]
        for s in (-1, 1):
            t.face([(u, s * 0.004, v - low) for u, v in comb], red, (0, s, 0))
            t.face(
                [
                    (0.166, s * 0.008, 0.316 - low),
                    (0.182, s * 0.009, 0.312 - low),
                    (0.178, s * 0.011, 0.286 - low),
                    (0.166, s * 0.01, 0.29 - low),
                ],
                red.shaded(0.9),
                (0, s, 0),
            )
        with t.fine():
            for s in (-1, 1):
                eye = Vector((0.158, s * 0.0215, 0.34 - low))
                t.turned(
                    eye,
                    eye + Vector((0, s, 0)),
                    [(0, 0.0055), (0.0025, 0.004)],
                    Paint((26, 22, 20), "gloss"),
                    5,
                )
    root = Vector((-0.12, 0, 0.245)) + foot
    for k in range(5):
        a = math.radians(38 + 21 * k)
        long = 0.13 - 0.012 * abs(k - 2)
        tip = root + Vector((-math.cos(a) * long, 0, math.sin(a) * long))
        side = Vector((math.sin(a), 0, math.cos(a))) * 0.021
        tone = (dark, plume)[k % 2]
        spread = Vector((0, 0.013 * (k % 2 * 2 - 1), 0))
        for s in (-1, 1):
            t.face(
                [root - side * 0.5, root + side * 0.5, tip + side + spread, tip - side + spread],
                tone,
                (0, s, 0),
            )
    with t.fine():
        for s in (-1, 1):
            wing = [
                (0.07, 0.226),
                (0.03, 0.246),
                (-0.05, 0.244),
                (-0.13, 0.226),
                (-0.12, 0.2),
                (-0.04, 0.172),
                (0.03, 0.172),
                (0.065, 0.196),
            ]
            bulge = [0.068, 0.062, 0.062, 0.042, 0.052, 0.082, 0.084, 0.078]
            t.face(
                [Vector((u, s * w, v)) + foot for (u, v), w in zip(wing, bulge, strict=True)],
                dark.shaded(1.12),
                (0, s, 0.3),
            )
            for k in range(3):
                v = 0.19 + 0.014 * k
                t.pipe(
                    [
                        Vector((0.02, s * (0.086 - 0.005 * k), v)) + foot,
                        Vector((-0.05, s * (0.083 - 0.006 * k), v + 0.004)) + foot,
                        Vector((-0.12, s * (0.058 - 0.004 * k), v + 0.018)) + foot,
                    ],
                    0.0028,
                    dark.shaded(0.7),
                    3,
                    0,
                )
            if not low:
                t.tube((0.012, s * 0.034, 0.12), (0.02, s * 0.036, 0.0), 0.006, yellow, 5)
                for a in (-0.6, 0.0, 0.6):
                    t.tube(
                        (0.02, s * 0.036, 0.004),
                        (0.02 + 0.045 * math.cos(a), s * 0.036 + 0.045 * math.sin(a), 0.004),
                        0.004,
                        yellow,
                        3,
                    )


def chickens(t: Train, bed: Bed, rng: random.Random, above: float = 0.0) -> None:
    """White and brown hens with red combs on two decks."""
    plumes = [
        matte(*c)
        for c in ((252, 248, 238), (252, 248, 238), (206, 134, 78), (240, 232, 214), (120, 84, 62))
    ]
    litter(t, bed, bed.floor, rng, 200)
    upper = bed.z + above
    for level, z in enumerate((bed.floor + 0.02, upper + 0.006)):
        for _, j, x, y in bed.spots(0.5, 0.45, 4):
            if level == 0 and 0 < j < 3 or rng.random() < 0.06:
                continue
            start = len(t.faces)
            low = 0.09 if rng.random() < 0.22 else 0.0
            hen(t, plumes[rng.randrange(5)].varied(rng, 0.05), rng, rng.uniform(-60, 60), low)
            settle(
                t,
                start,
                rng.uniform(1.0, 1.16),
                x + rng.uniform(-0.08, 0.08),
                y + rng.uniform(-0.05, 0.05),
                z,
                rng.uniform(0, 360),
            )
    strands(t, bed, lambda x, y: upper + 0.004, 380, rng, STRAW, (0.1, 0.28), 0.011)
    with t.fine():
        for _ in range(30):
            x, y = bed.x + bed.half * rng.uniform(-0.95, 0.95), bed.wide * rng.uniform(-0.9, 0.9)
            a = rng.uniform(0, 6)
            way, off = (
                Vector((math.cos(a), math.sin(a), 0)) * 0.035,
                Vector((-math.sin(a), math.cos(a), 0)) * 0.009,
            )
            p = Vector((x, y, upper + 0.016))
            t.face(
                [p - way, p + off, p + way + Vector((0, 0, 0.012)), p - off], plumes[0], (0, 0, 1)
            )


LIVE: dict[str, Callable[..., None]] = {
    "cattle": cattle,
    "pigs": pigs,
    "sheep": sheep,
    "chickens": chickens,
}
