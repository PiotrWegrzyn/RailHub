"""What is eaten and drunk, on its wagons: fish and bread, cheese and meat, tins, tea, and everything in casks and bottles."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

from goods_kit import (
    BRASS,
    CRATE,
    HOOP,
    ICE,
    INK,
    LINEN,
    PALE_OAK,
    ROPE,
    STRAW,
    TIN,
    WICKER,
    ball,
    bead,
    between,
    bottle,
    cask,
    cord,
    crate,
    dome,
    even_run,
    lathe,
    line_on,
    mound,
    nail,
    packed,
    profile_at,
    pyramid,
    round_boards,
    scattered,
    sheet_over,
    skin,
    slab,
    slope,
    spun,
    stencil,
    top_of,
    twisted,
    under,
)
from loads_land import in_baskets, oranges, tub
from mathutils import Vector, noise
from train_kit import Paint, Train, grain, patches
from wagon_kit import DARK_IRON, Bed
from wagon_loads import casks, matte, standing

BAMBOO = matte(204, 164, 92)


def two_layers(
    bed: Bed, along: float, across: float, rows: int, high: float, upper: tuple[float, float]
) -> list[tuple[int, int, int, float, float, float, bool]]:
    """Where boxes stand in two layers: the layer, which one along and across, where, and whether another stands on it."""
    above = bed.part(*upper)
    out = []
    for level, on in ((0, bed), (1, above)):
        for i, j, x, y in on.spots(along, across, rows):
            covered = level == 0 and abs(x - above.x) < above.half - 0.5 * along
            out.append((level, i, j, x, y, on.z + high * level, covered))
    return out


def honey(t: Train, bed: Bed, rng: random.Random) -> None:
    """Straw hives at the front, and trays of honey jars tied up in red and white cloth behind them."""
    straw, amber = matte(214, 170, 82), Paint((222, 142, 34), "gloss")
    cloths = [matte(200, 60, 50), matte(236, 226, 210), matte(206, 70, 58)]
    under(t, bed, CRATE.shaded(0.35), 0.22)
    for _, j, x, y in bed.part(0.6, 1.0).spots(0.95, 0.95, 2):
        skep(
            t,
            (x, y, bed.z - 0.2),
            0.4,
            0.66,
            straw.varied(rng, 0.06),
            rng,
            math.pi / 2 if j else -math.pi / 2,
        )
    for _, _, _, x, y, z, covered in two_layers(
        bed.part(0.0, 0.585).up(-0.14), 1.0, 1.0, 2, 0.25, (0.12, 0.88)
    ):
        a, b = (x - 0.48, x + 0.48), (y - 0.485, y + 0.485)
        crate(t, a, b, (z, z + 0.13), CRATE.varied(rng, 0.08), rng, 1)
        for i in range(5):
            for k in range(5):
                if covered and i in (1, 2, 3) and k in (1, 2, 3):
                    continue
                p = (a[0] + 0.06 + 0.21 * i, b[0] + 0.065 + 0.21 * k, z + 0.02)
                jar(t, p, 0.088, 0.21, amber.varied(rng, 0.12), rng.choice(cloths), rng)


def jar(
    t: Train,
    at: Sequence[float],
    r: float,
    high: float,
    glass: Paint,
    cloth: Paint,
    rng: random.Random,
) -> None:
    """A jar of honey, a cloth tied over its mouth."""
    turn = rng.uniform(0, 1)
    with t.soft():
        lathe(t, at, [(0, 0.95 * r), (0.72 * high, r), (0.8 * high, 0.8 * r)], glass, 8, turn=turn)
    lathe(
        t,
        at,
        [(0.74 * high, 1.1 * r), (0.84 * high, 0.86 * r), (0.96 * high, 0.9 * r)],
        [cloth.shaded(0.86), cloth],
        8,
        cloth.shaded(1.06),
        turn,
    )
    with t.fine():
        x, y, z = at
        lathe(t, at, [(0.825 * high, 0.92 * r), (0.862 * high, 0.92 * r)], ROPE, 8, turn=turn)
        side = 1 if y > 0 else -1
        w = 0.05
        t.face([(x - w, y + side * 0.99 * r, z + 0.3 * high), (x + w, y + side * 0.99 * r, z + 0.3 * high), (x + w, y + side * 0.99 * r, z + 0.62 * high),
                (x - w, y + side * 0.99 * r, z + 0.62 * high)], LINEN, (0, side, 0))  # fmt: skip


def skep(
    t: Train,
    at: Sequence[float],
    r: float,
    high: float,
    straw: Paint,
    rng: random.Random,
    face: float,
) -> None:
    """A beehive of straw rope coiled up and stitched, its little door at the foot and a loop to lift it by."""
    coils = 11
    line = []
    for k in range(coils):
        for s, out in ((0.0, -0.011), (0.5, 0.012)):
            a = math.pi / 2 * (k + s) / coils
            line.append((high * math.sin(a), r * math.cos(a) ** 0.72 + out))
    line.append((high, 0.02))
    tones = [straw.varied(rng, 0.1) for _ in range(len(line))]
    x, y, z = at
    with t.tinted(patches(0.1, 0.14, rng.uniform(0, 50))), t.soft():
        lathe(t, at, line, lambda k, i: tones[k // 2].shaded(0.84 if k % 2 else 1.06), 16)
    out = Vector((math.cos(face), math.sin(face), 0))
    aside = Vector((-out.y, out.x, 0))
    near = Vector((x, y, z)) + out * (r + 0.016)
    arch = [
        (-0.085, 0.0),
        (0.085, 0.0),
        (0.085, 0.075),
        (0.05, 0.125),
        (0.0, 0.14),
        (-0.05, 0.125),
        (-0.085, 0.075),
    ]
    t.face(
        [near + aside * u + Vector((0, 0, v + 0.09)) - out * 0.1 * v for u, v in arch],
        matte(48, 34, 22),
        out,
    )
    with t.fine():
        t.pipe([near + aside * u * 1.12 + Vector((0, 0, v * 1.05 + 0.09)) - out * (0.1 * v - 0.004) for u, v in [arch[1], *arch[2:], arch[0]]], 0.014,
               straw.shaded(0.8), 5, 0.01)  # fmt: skip
        for k in range(coils - 1):
            h, far = line[2 * k + 1]
            n = max(6, round(math.tau * far / 0.14))
            for a in spun(n, k * 0.37):
                c, s = math.cos(a), math.sin(a)
                p = Vector((x + (far + 0.003) * c, y + (far + 0.003) * s, z + h))
                along = Vector((-s, c, 0)) * 0.006
                up = (
                    Vector((-c * 0.35, -s * 0.35, 1.0)).normalized() * 0.022
                    + Vector((-s, c, 0)) * 0.012
                )
                t.face(
                    [p - along - up, p + along - up, p + along + up, p - along + up],
                    matte(150, 104, 52),
                    (c, s, 0.3),
                )
        top = Vector((x, y, z + high))
        twisted(
            t,
            [
                top + Vector((0.05 * math.cos(b), 0, 0.07 * math.sin(b) - 0.01))
                for b in [math.pi * k / 6 for k in range(7)]
            ],
            0.014,
            straw.shaded(0.9),
            0.06,
        )


# Fish


BLUES = [
    Paint(c, "paint") for c in ((76, 118, 150), (90, 132, 162), (62, 102, 136), (80, 112, 126))
]


def fish(t: Train, bed: Bed, rng: random.Random) -> None:
    """Boxes of blue and silver fish on ice, the upper ones stood on the lower."""
    under(t, bed, CRATE.shaded(0.35), 0.22)
    for _, _, _, x, y, z, covered in two_layers(bed.up(-0.08), 1.29, 0.95, 2, 0.31, (0.13, 0.87)):
        a, b = (x - 0.62, x + 0.62), (y - 0.46, y + 0.46)
        wood = matte(176, 146, 104).varied(rng, 0.1)
        crate(
            t, a, b, (z, z + 0.24), wood, rng, 2, words=rng.choice(("GRIMSBY", "HULL", "YARMOUTH"))
        )
        if covered:
            continue
        with t.moved(x, y, 0):
            ice = Bed(0.6, 0.44, z + 0.17)
            level = top_of(ice, 0.05, 0.0, 3.0, rng.uniform(0, 50), 0.03)
            mound(t, ice, level, ICE, 0.12, 0.05, rng.uniform(0, 50), 0.12, 0.06)
            with t.fine():
                for u, v in scattered(ice, 0.07, rng):
                    bead(
                        t,
                        Vector((u, v, level(u, v) - 0.004)),
                        slope(level, u, v),
                        rng.uniform(0.016, 0.034),
                        ICE.varied(rng, 0.08),
                        rng.uniform(0, 6),
                        1.2,
                        0.9,
                    )
            for k in range(6):
                for s in (-1, 1):
                    long = rng.uniform(0.5, 0.6)
                    p = Vector(
                        (
                            s * 0.295 + rng.uniform(-0.02, 0.02),
                            -0.375 + 0.15 * k + rng.uniform(-0.012, 0.012),
                            z + 0.218 + rng.uniform(0, 0.012),
                        )
                    )
                    a_fish(
                        t,
                        p,
                        rng.uniform(-0.07, 0.07) + (math.pi if rng.random() < 0.5 else 0),
                        long,
                        rng.choice(BLUES).varied(rng, 0.1),
                        rng,
                    )


def a_fish(t: Train, at: Vector, turn: float, long: float, back: Paint, rng: random.Random) -> None:
    """A fish lying on its side: blue along its back, silver below, with its eye, gill and fins."""
    c, s = math.cos(turn), math.sin(turn)
    side = rng.choice((-1, 1))
    silver = Paint((196, 210, 220), "metal").towards(back, 0.28)
    tones = [back.shaded(0.72), back, silver.towards(back, 0.3), silver, matte(206, 218, 226)]

    def place(u: float, v: float, w: float) -> Vector:
        u, v = u * long, v * long * side
        return at + Vector((u * c - v * s, u * s + v * c, w * long))

    rings = []
    for u, deep, thick in (
        (-0.5, 0.012, 0.012),
        (-0.42, 0.06, 0.05),
        (-0.28, 0.108, 0.078),
        (-0.06, 0.128, 0.086),
        (0.16, 0.098, 0.066),
        (0.34, 0.044, 0.034),
        (0.42, 0.028, 0.02),
    ):
        rings.append(
            [
                place(u, deep * math.cos(b), thick * math.sin(b))
                for b in (-0.2, 0.42, 0.98, 1.6, 2.35, 3.3)
            ]
        )
    axis = place(0, 0, -0.05)
    with t.soft():
        for p, q in pairwise(rings):
            for i in range(5):
                t.face([p[i], q[i], q[i + 1], p[i + 1]], tones[i], (p[i] + q[i + 1]) / 2 - axis)
    fin = back.shaded(0.7)
    for flip in (1, -1):
        t.face(
            [place(0.4, 0, 0.008), place(0.5, 0.1 * flip, 0.012), place(0.47, 0.02 * flip, 0.012)],
            fin,
            (0, 0, 1),
        )
    with t.fine():
        for line in (
            ((-0.14, 0.118), (0.0, 0.17), (0.06, 0.12)),
            ((0.1, 0.105), (0.2, 0.135), (0.24, 0.075)),
            ((0.06, -0.115), (0.16, -0.15), (0.2, -0.082)),
            ((-0.2, -0.112), (-0.1, -0.155), (-0.08, -0.12)),
        ):
            t.face([place(u, v, 0.02) for u, v in line], fin, (0, 0, 1))
        eye = place(-0.4, 0.018, 0.053)
        t.lump(eye, 0.013, matte(232, 222, 170), rng)
        t.lump(eye + Vector((0, 0, 0.004)), 0.009, matte(26, 26, 30), rng)
        gill = [
            (-0.31, 0.07, 0.066),
            (-0.292, 0.03, 0.083),
            (-0.296, -0.02, 0.083),
            (-0.32, -0.065, 0.062),
        ]
        t.pipe([place(u, v, w) for u, v, w in gill], 0.0035, back.shaded(0.55), 3, 0)
        t.face(
            [place(-0.24, -0.02, 0.086), place(-0.13, -0.045, 0.092), place(-0.12, -0.005, 0.094)],
            fin.shaded(1.3),
            (0, 0, 1),
        )


def dried_fish(t: Train, bed: Bed, rng: random.Random) -> None:
    """Fish cut open and dried flat, golden, side by side in roped piles with their heads to the wagon's sides."""
    golds = [matte(*c) for c in ((222, 166, 84), (208, 148, 70), (230, 182, 106), (196, 134, 64))]
    under(t, bed, golds[1].shaded(0.35), 0.22)
    for i, j, x, y in bed.spots(1.29, 0.97, 2):
        layers = 5 + (i * 2 + j) % 2
        base, thick, out = bed.z - 0.14, 0.088, 1 if j == 0 else -1
        t.box(
            (x - 0.54, x + 0.54),
            (y - 0.38, y + 0.38),
            (base, base + thick * layers - 0.05),
            golds[1].shaded(0.62),
        )
        for k in range(layers):
            z, depth = base + thick * (k + 1) - 0.03, layers - 1 - k
            for n in range(4 if depth % 2 == 0 else 3):
                shake, paint = rng.uniform(-0.014, 0.014), rng.choice(golds).varied(rng, 0.1)
                if depth % 2 == 0:
                    at = Vector((x + (n - 1.5) * 0.288 + shake, y + rng.uniform(-0.018, 0.018), z))
                    split(
                        t,
                        at,
                        out * math.pi / 2 + rng.uniform(-0.04, 0.04),
                        0.95,
                        0.278,
                        paint,
                        min(depth, 2),
                    )
                elif depth == 1 or n != 1:
                    at = Vector((x + rng.uniform(-0.018, 0.018), y + (n - 1) * 0.3 + shake, z))
                    split(
                        t,
                        at,
                        math.pi * (n % 2) + rng.uniform(-0.04, 0.04),
                        1.16,
                        0.29,
                        paint,
                        min(depth, 2),
                    )
        with t.fine():
            for v in (-0.24, 0.2):
                z1, far, w = base + thick * layers + 0.024, 0.585, y - out * v
                line = [
                    (x - far + 0.02, w, base + 0.06),
                    (x - far, w, z1 - 0.08),
                    (x - far + 0.05, w, z1 - 0.004),
                ]
                line += [
                    (x + 0.288 * (n - 1.5) + d, w, z1 + (0.008 if d else -0.004))
                    for n in range(4)
                    for d in (-0.1, 0.0, 0.1)
                ]
                line += [
                    (x + far - 0.05, w, z1 - 0.004),
                    (x + far, w, z1 - 0.08),
                    (x + far - 0.02, w, base + 0.06),
                ]
                twisted(t, line, 0.015, ROPE.shaded(0.86), 0.08, 2)
                t.pipe([(x + 0.02, w, z1 + 0.012), (x + 0.07, w + 0.05, z1 + 0.018), (x + 0.1, w + 0.02, z1 + 0.012), (x + 0.02, w, z1 + 0.016), (x - 0.05, w + 0.06, z1 + 0.014), (x - 0.09, w + 0.03, z1 + 0.01)],
                       0.008, ROPE.shaded(0.8), 5, 0.01)  # fmt: skip


def split(
    t: Train, at: Vector, turn: float, long: float, wide: float, paint: Paint, deep: int
) -> None:
    """A fish cut open along its belly and dried flat: its head in two halves with an eye on each, golden flesh with ribs
    either side of the backbone, and a dark forked tail. How `deep` it lies in its pile says how much of it is drawn: 2 its
    edges alone."""
    c, s = math.cos(turn), math.sin(turn)
    shape = (
        (-0.5, 0.5),
        (-0.46, 0.7),
        (-0.38, 0.84),
        (-0.3, 0.94),
        (-0.16, 1.0),
        (0.0, 0.88),
        (0.16, 0.6),
        (0.28, 0.32),
        (0.36, 0.17),
    )
    curl, thick = 0.014, 0.03
    skin_, fin = matte(120, 100, 78), matte(98, 80, 62)

    def place(u: float, v: float, w: float) -> Vector:
        return at + Vector((u * long * c - v * s, u * long * s + v * c, w))

    rows = []
    for k, (u, w) in enumerate(shape):
        half, notch = w * wide / 2, (0.055, 0.03, 0.01)[k] if k < 3 else 0.0
        rows.append(
            [
                place(u, -half, curl),
                place(u + 0.35 * notch, -0.62 * half, 0.002),
                place(u + notch, 0, 0.004),
                place(u + 0.35 * notch, 0.62 * half, 0.002),
                place(u, half, curl),
            ]
        )
    low = Vector((0, 0, -thick))
    tones = (0.92, 1.03, 0.98, 0.88)
    with t.soft():
        for j, (here, there) in enumerate(pairwise(rows)):
            tone = skin_ if j < 2 else paint
            for k in range(4) if deep < 2 else (0, 3):
                t.face(
                    [here[k], there[k], there[k + 1], here[k + 1]], tone.shaded(tones[k]), (0, 0, 1)
                )
            for k in (0, 4):
                t.face(
                    [here[k], there[k], there[k] + low, here[k] + low],
                    tone.shaded(0.62),
                    here[k] - here[2],
                )
    for p, q in pairwise(rows[0]):
        t.face([p, q, q + low, p + low], skin_.shaded(0.7), place(-1, 0, 0) - at)
    for flip in (1, -1):
        root, back = place(0.352, 0, 0.007), place(0.36, flip * 0.085 * wide, 0.009)
        tail = [
            root,
            back,
            place(0.44, flip * 0.3 * wide, 0.012),
            place(0.52, flip * 0.5 * wide, 0.016),
            place(0.5, flip * 0.3 * wide, 0.01),
            place(0.448, 0, 0.006),
        ]
        t.face(tail, fin.shaded(1.0 if flip > 0 else 0.86), (0, 0, 1))
        t.face([p + Vector((0, 0, -0.008)) for p in tail], fin.shaded(0.6), (0, 0, -1))
    if deep:
        return
    with t.fine():
        for flip in (1, -1):
            rim = [
                [
                    place(u, flip * w * wide / 2, curl + 0.0015),
                    place(u, flip * (w * wide / 2 - 0.011), curl * 0.84 + 0.0015),
                ]
                for u, w in shape
            ]
            for (a, b), (d, e) in pairwise(rim):
                t.face([a, d, e, b], skin_.shaded(0.76), (0, 0, 1))
            eye = place(-0.425, flip * 0.245 * wide, 0.0065)
            for r, h, tone in (
                (0.017, 0.0, matte(214, 196, 150)),
                (0.0095, 0.0015, matte(34, 28, 26)),
            ):
                t.face(
                    [eye + Vector((r * math.cos(a), r * math.sin(a), h)) for a in spun(8)],
                    tone,
                    (0, 0, 1),
                )
            gill = [
                place(-0.375, flip * 0.02, 0.0065),
                place(-0.35, flip * 0.2 * wide, 0.0055),
                place(-0.375, flip * 0.36 * wide, 0.0115),
            ]
            t.pipe(gill, 0.0045, skin_.shaded(0.55), 3, 0)
            for k in range(5):
                u = -0.29 + 0.085 * k
                w = profile_at(list(shape), u) * wide / 2
                t.pipe(
                    [
                        place(u, flip * 0.012, 0.006),
                        place(u + 0.03, flip * 0.45 * w, 0.0045),
                        place(u + 0.065, flip * 0.76 * w, 0.0075),
                    ],
                    0.0034,
                    paint.shaded(0.72),
                    3,
                    0,
                )
            for k in range(3):
                t.pipe(
                    [
                        place(0.4, flip * (0.03 + 0.035 * k) * wide, 0.0115),
                        place(0.488 + 0.007 * k, flip * (0.1 + 0.15 * k) * wide, 0.0145),
                    ],
                    0.0026,
                    fin.shaded(0.62),
                    3,
                    0,
                )
        t.pipe(
            [place(-0.36, 0, 0.0075), place(0.0, 0, 0.01), place(0.36, 0, 0.011)],
            0.0085,
            paint.shaded(1.16),
            5,
            0,
        )


# Bread, tins and tea


def cans(t: Train, bed: Bed, rng: random.Random) -> None:
    """Tins in orange and white labels, stacked."""
    orange, white = Paint((234, 132, 48), "paint"), Paint((246, 240, 226), "paint")
    under(t, bed, matte(76, 60, 48), 0.24)
    r, high = 0.125, 0.27
    words = ("BEEF", "PEAS", "HAM", "PLUMS")
    for level, share, rows in ((0, 0.0, 8), (1, 0.12, 6), (2, 0.3, 3)):
        on = bed.part(share, 1 - share)
        wide = 0.254 * rows / 2
        for i, j, x, y in Bed(on.half, wide, on.z, on.floor, on.x).spots(0.256, 0.254, rows):
            z = bed.z - 0.2 + high * level
            turn = rng.uniform(0, 1)
            tone = rng.uniform(0.95, 1.04)
            lathe(
                t,
                (x, y, z),
                [(0, r), (0.3 * high, r), (0.7 * high, r), (high - 0.004, r)],
                [orange.shaded(tone), white.shaded(tone), orange.shaded(tone)],
                11,
                TIN.shaded(0.8),
                turn,
            )
            above = (
                level < 2
                and abs(x - bed.x) < bed.half * (0.76, 0.4)[level] - 0.14
                and abs(y) < (0.75, 0.37)[level] - 0.13
            )
            with t.fine():
                lathe(
                    t,
                    (x, y, z),
                    [(high - 0.012, r + 0.002), (high, r + 0.002)]
                    + ([] if above else [(high, r - 0.014)]),
                    TIN,
                    11,
                    turn=turn,
                )
                if not above:
                    t.face(
                        [
                            (x + 0.05 * math.cos(a), y + 0.05 * math.sin(a), z + high - 0.002)
                            for a in spun(7, turn)
                        ],
                        TIN.shaded(0.94),
                        (0, 0, 1),
                    )
                if j in (0, rows - 1) and (i + level) % 3 == 0:
                    stencil(
                        t,
                        words[(i + level) % 4],
                        (x, y, z),
                        lambda a, h: r,
                        math.pi / 2 if j else -math.pi / 2,
                        0.5 * high,
                        0.07,
                        matte(150, 52, 34),
                        0.17,
                    )


def bread(t: Train, bed: Bed, rng: random.Random) -> None:
    """Loaves in long wicker hampers."""
    crusts = [matte(*c) for c in ((196, 124, 56), (210, 142, 70), (180, 108, 48), (204, 132, 62))]
    under(t, bed, WICKER.shaded(0.35), 0.22)
    for level, i, j, x, y, z, covered in two_layers(bed.up(-0.1), 1.29, 0.95, 2, 0.3, (0.13, 0.87)):
        a, b = (x - 0.6, x + 0.6), (y - 0.44, y + 0.44)
        hamper(t, a, b, (z, z + 0.25), matte(178, 132, 74).varied(rng, 0.08), rng)
        if covered:
            continue
        round_ones = (i + j + level) % 3 == 0
        if round_ones:
            for k in range(5):
                for n in range(3):
                    p = (
                        a[0] + 0.14 + 0.23 * k,
                        b[0] + 0.16 + 0.28 * n + rng.uniform(-0.01, 0.01),
                        z + 0.17 + rng.uniform(0, 0.02),
                    )
                    cob(t, p, 0.135, 0.13, rng.choice(crusts).varied(rng, 0.08), rng)
        else:
            for k in range(7):
                for n in range(2):
                    p = Vector(
                        (
                            a[0] + 0.12 + 0.16 * k,
                            b[0] + 0.235 + 0.41 * n,
                            z + 0.17 + rng.uniform(0, 0.02),
                        )
                    )
                    loaf(
                        t,
                        p,
                        math.pi / 2 + rng.uniform(-0.12, 0.12),
                        0.4,
                        0.165,
                        0.12,
                        rng.choice(crusts).varied(rng, 0.08),
                        rng,
                    )
        for _ in range(2):
            p = Vector((x + rng.uniform(-0.35, 0.35), y + rng.uniform(-0.2, 0.2), z + 0.275))
            loaf(
                t, p, rng.uniform(0, 3), 0.42, 0.17, 0.12, rng.choice(crusts).varied(rng, 0.08), rng
            )


def loaf(
    t: Train,
    at: Vector,
    turn: float,
    long: float,
    wide: float,
    high: float,
    crust: Paint,
    rng: random.Random,
) -> None:
    """A long loaf, slashed across and pale where it burst open."""
    c, s = math.cos(turn), math.sin(turn)
    seed = rng.uniform(0, 50)

    def place(u: float, b: float, lift: float = 0.0) -> Vector:
        fat = max(0.0, 1 - abs(u) ** 3.2) ** 0.5 * (
            1 + 0.06 * noise.noise(Vector((u * 2, b, seed)))
        )
        v, w = wide / 2 * fat * math.cos(b), (high + lift) * fat * math.sin(b)
        x = u * long / 2
        return at + Vector((x * c - v * s, x * s + v * c, w))

    turns = (-0.15, 0.5, 1.15, 2.0, 2.64, 3.3)
    tones = [crust.shaded(0.8), crust, crust.shaded(1.12), crust, crust.shaded(0.8)]
    cuts = (-1.0, -0.8, -0.35, 0.35, 0.8, 1.0)
    with t.soft():
        for u0, u1 in pairwise(cuts):
            for i, (b0, b1) in enumerate(pairwise(turns)):
                points = [place(u0, b0), place(u1, b0), place(u1, b1), place(u0, b1)]
                points = [p for k, p in enumerate(points) if (p - points[k - 1]).length > 1e-5]
                if len(points) > 2:
                    t.face(
                        points,
                        tones[i],
                        sum(points, Vector()) / len(points) - at + Vector((0, 0, 0.02)),
                    )
    with t.fine():
        for u in (-0.5, -0.17, 0.17, 0.5):
            line = [(u - 0.1 + 0.2 * k / 3, 0.85 + 1.4 * k / 3) for k in range(4)]
            for (u0, b0), (u1, b1) in pairwise(line):
                t.face(
                    [
                        place(u0 - 0.035, b0, 0.003),
                        place(u0 + 0.035, b0, 0.003),
                        place(u1 + 0.035, b1, 0.003),
                        place(u1 - 0.035, b1, 0.003),
                    ],
                    matte(236, 204, 150),
                    (0, 0, 1),
                )


def cob(
    t: Train, at: Sequence[float], r: float, high: float, crust: Paint, rng: random.Random
) -> None:
    """A round loaf with a cross cut in its top, dusted with flour."""
    line = [(high * math.sin(a), r * math.cos(a) ** 0.8) for a in (0.0, 0.4, 0.85, 1.25)] + [
        (high, 0.0)
    ]
    tones = [
        crust.shaded(0.78),
        crust,
        crust.shaded(1.08),
        crust.towards(matte(240, 226, 200), 0.4),
    ]
    with t.soft():
        lathe(t, at, line, tones, 10, turn=rng.uniform(0, 1))
    with t.fine():
        turn = rng.uniform(0, 2)
        for k in range(2):
            way = Vector((math.cos(turn + k * math.pi / 2), math.sin(turn + k * math.pi / 2), 0))
            aside = Vector((-way.y, way.x, 0)) * 0.009
            spots = [
                Vector(at)
                + way * u * r
                + Vector((0, 0, profile_at([(-b, a) for a, b in line], -abs(u) * r) + 0.003))
                for u in (-0.72, -0.4, 0, 0.4, 0.72)
            ]
            for p, q in pairwise(spots):
                t.face(
                    [p - aside, q - aside, q + aside, p + aside], matte(238, 210, 160), (0, 0, 1)
                )


def hamper(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    rng: random.Random,
) -> None:
    """A long basket: withies woven between upright ones, a plaited rim, and handles at its ends."""
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    dark = paint.shaded(0.42)
    for plane, a, b, near, far in (("side", x0, x1, y0, y1), ("front", y0, y1, x0, x1)):
        for at, way in ((near, 1), (far, -1)):
            with t.tinted(patches(0.12, 0.2, at)):
                line_on(t, plane, (a, b), (z0, z1), at + way * 0.006, -way, paint.shaded(0.92))
            line_on(t, plane, (a, b), (z0 + 0.02, z1), at + way * 0.028, way, dark)
            with t.fine():
                n, m = round((b - a) / 0.08), 6
                for i in range(n):
                    for k in range(m):
                        u = (a + (b - a) * i / n, a + (b - a) * (i + 1) / n)
                        v = (z0 + (z1 - z0 - 0.02) * k / m, z0 + (z1 - z0 - 0.02) * (k + 1) / m)
                        out = (i + k) % 2
                        tone = paint.varied(rng, 0.13).shaded(1.14 if out else 0.78)
                        line_on(t, plane, u, v, at - way * (0.005 if out else -0.002), -way, tone)
    line_on(t, "top", (x0, x1), (y0, y1), z0 + 0.03, 1, dark)
    for a, b in (
        ((x0, y0), (x1, y0)),
        ((x1, y0), (x1, y1)),
        ((x1, y1), (x0, y1)),
        ((x0, y1), (x0, y0)),
    ):
        p, q = Vector((*a, z1)), Vector((*b, z1))
        t.tube(p, q, 0.02, paint.shaded(1.06), 6)
        with t.fine():
            twisted(t, [p.lerp(q, k / 14) for k in range(15)], 0.028, paint.shaded(1.14), 0.09)


def rice(t: Train, bed: Bed, rng: random.Random) -> None:
    """Rice in straw bales roped round, as it goes in the East, piled across the wagon."""
    straw = matte(208, 180, 114)
    low = bed.up(-0.16)
    under(t, bed, straw.shaded(0.35), 0.22)
    r = 0.36
    for _, _, x, z in pyramid(low, r, 3):
        straw_bale(
            t, x, z, r * rng.uniform(0.96, 0.99), bed.wide * 0.95, straw.varied(rng, 0.08), rng
        )


def straw_bale(
    t: Train, x: float, z: float, r: float, half: float, straw: Paint, rng: random.Random
) -> None:
    """A drum of plaited straw lying across the wagon, swelling between its ropes, a round straw lid at either end."""
    ties = [-0.82, -0.46, -0.1, 0.1, 0.46, 0.82]
    cuts = [(-1.0, 0.86), (-0.97, 0.94)]
    marks = [-0.97, *ties, 0.97]
    for a, b in pairwise(marks):
        if a != -0.97:
            cuts.append((a, 0.955))
        cuts.append(((a + b) / 2, 1.0))
    cuts += [(0.97, 0.94), (1.0, 0.86)]
    sides, turn = 14, rng.uniform(0, 1)
    rings = [
        [
            Vector((x + r * w * math.sin(a), half * s, z + r * w * math.cos(a)))
            for a in spun(sides, turn)
        ]
        for s, w in cuts
    ]
    tones = [straw.varied(rng, 0.12) for _ in range(sides)]
    with t.tinted(grain((0, 1, 0), 0.26, rng.uniform(0, 50))), t.soft():
        skin(t, rings, lambda k, i: tones[i])
    rope = matte(158, 120, 68)
    for s, ring in ((-1, rings[0]), (1, rings[-1])):
        face = ring if s > 0 else ring[::-1]
        middle = Vector((x, s * half * 1.0, z))
        for k in range(sides):
            p, q = face[k], face[(k + 1) % sides]
            t.face([middle, p, q], straw.shaded(1.1 if k % 2 else 0.9), (0, s, 0))
        with t.fine():
            for far in (0.3, 0.6):
                cord(
                    t,
                    [middle + (p - middle) * far + Vector((0, s * 0.004, 0)) for p in face],
                    0.009,
                    rope.shaded(1.1),
                    4,
                    True,
                )
    with t.fine():
        for s in ties:
            loop = [
                Vector((x + 0.972 * r * math.sin(a), half * s, z + 0.972 * r * math.cos(a)))
                for a in spun(14, turn)
            ]
            cord(t, loop, 0.017, rope, 5, True)
        for _ in range(26):
            a, s, long = rng.uniform(-1.9, 1.9), rng.uniform(-0.95, 0.8), rng.uniform(0.06, 0.16)
            p = Vector((x + 1.0 * r * math.sin(a), half * s, z + 1.0 * r * math.cos(a)))
            q = Vector(
                (
                    x + 1.02 * r * math.sin(a + rng.uniform(-0.12, 0.12)),
                    half * s + long,
                    z + 1.03 * r * math.cos(a),
                )
            )
            aside = Vector((math.cos(a), 0, -math.sin(a))) * 0.004
            t.face(
                [p - aside, p + aside, q],
                straw.varied(rng, 0.25).shaded(1.08),
                (math.sin(a), 0, math.cos(a)),
            )


def tea(t: Train, bed: Bed, rng: random.Random) -> None:
    """Tea chests edged in tin under green labels, some standing open on the leaves."""
    leaves = [matte(*c) for c in ((66, 88, 42), (86, 116, 52), (54, 72, 36), (112, 142, 70))]
    names = ("ASSAM", "CEYLON", "CHINA", "OOLONG")
    under(t, bed, matte(60, 52, 40), 0.22)
    high = 0.55
    for level, i, j, x, y, z, covered in two_layers(
        bed.up(-0.16), 0.94, 0.95, 2, high, (0.16, 0.84)
    ):
        a, b = (x - 0.44, x + 0.44), (y - 0.44, y + 0.44)
        opened = not covered and (level == 1) == ((i + j) % 2 == 0)
        chest(
            t,
            a,
            b,
            (z, z + high - 0.01),
            matte(206, 176, 128).varied(rng, 0.08),
            rng,
            names[(i * 3 + j + level) % 4],
            opened,
        )
        if not opened:
            continue
        with t.moved(x, y, 0):
            inner = Bed(0.41, 0.41, z + high - 0.07)
            heap = top_of(inner, 0.17, 0.0, 2.4, rng.uniform(0, 50), 0.02)
            mound(t, inner, heap, leaves[1], 0.1, 0.03, rng.uniform(0, 50), 0.4, 0.05)
            with t.fine():
                for u, v in scattered(inner, 0.042, rng):
                    bead(
                        t,
                        Vector((u, v, heap(u, v) + 0.004)),
                        slope(heap, u, v),
                        rng.uniform(0.009, 0.015),
                        rng.choice(leaves).varied(rng, 0.18),
                        rng.uniform(0, 6),
                        2.6,
                        0.9,
                    )


def chest(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    ply: Paint,
    rng: random.Random,
    words: str,
    opened: bool,
) -> None:
    """A tea chest: thin boards, strips of tin nailed along every edge, a paper label on each side."""
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    green, gilt = matte(66, 122, 66), matte(232, 212, 146)
    metal = Paint((172, 176, 174), "iron")
    with t.tinted(grain((1, 0, 0), 0.12, rng.uniform(0, 50))):
        t.box(x, y, (z0, z1 - (0.08 if opened else 0)), ply)
    w = 0.045
    if opened:
        for plane, a, b, near, far in (("side", x0, x1, y0, y1), ("front", y0, y1, x0, x1)):
            for at, way in ((near, 1), (far, -1)):
                line_on(t, plane, (a, b), (z1 - 0.09, z1), at, -way, ply)
                line_on(t, plane, (a, b), (z1 - 0.09, z1), at + way * 0.016, way, TIN.shaded(0.7))
                slab(t, plane, (a, b), (z1 - 0.012, z1 + 0.002), (at, at + way * 0.02), metal, 0)
    for plane, a, b, near, far in (("side", x0, x1, y0, y1), ("front", y0, y1, x0, x1)):
        for at, way in ((near, -1), (far, 1)):
            out = at + way * 0.003
            for u, v in (
                ((a, a + w), (z0, z1)),
                ((b - w, b), (z0, z1)),
                ((a + w, b - w), (z1 - w, z1)),
                ((a + w, b - w), (z0, z0 + w)),
            ):
                line_on(t, plane, u, v, out, way, metal.varied(rng, 0.08))
            with t.fine():
                for u in (a + w / 2, b - w / 2):
                    for v in even_run(z0 + 0.03, z1 - 0.03, 0.09):
                        nail(t, plane, u, v, out, way, 0.005, TIN.shaded(0.6))
                for u in even_run(a + 0.08, b - 0.08, 0.1):
                    nail(t, plane, u, z1 - w / 2, out, way, 0.005, TIN.shaded(0.6))
            if plane == "side":
                m, v = (a + b) / 2, (z0 + z1) / 2 + 0.02
                line_on(
                    t,
                    plane,
                    (m - 0.2, m + 0.2),
                    (v - 0.13, v + 0.13),
                    at + way * 0.0025,
                    way,
                    green,
                )
                with t.fine():
                    for u0, u1, v0, v1 in (
                        (-0.185, 0.185, 0.105, 0.115),
                        (-0.185, 0.185, -0.115, -0.105),
                        (-0.185, -0.175, -0.115, 0.115),
                        (0.175, 0.185, -0.115, 0.115),
                    ):
                        line_on(
                            t,
                            plane,
                            (m + u0, m + u1),
                            (v + v0, v + v1),
                            at + way * 0.0042,
                            way,
                            gilt,
                        )
                    side = "right" if way < 0 else "left"
                    t.lettering(
                        words,
                        side,
                        at + way * 0.0025,
                        (m, v + 0.035),
                        0.075,
                        gilt,
                        "roman",
                        0.32,
                        depth=0.002,
                        curves=2,
                    )
                    t.lettering(
                        "FINEST TEA",
                        side,
                        at + way * 0.0025,
                        (m, v - 0.05),
                        0.04,
                        gilt,
                        "block",
                        0.3,
                        depth=0.002,
                        curves=1,
                    )
    if not opened:
        for u, v in (
            ((x0, x1), (y0, y0 + w)),
            ((x0, x1), (y1 - w, y1)),
            ((x0, x0 + w), (y0 + w, y1 - w)),
            ((x1 - w, x1), (y0 + w, y1 - w)),
        ):
            line_on(t, "top", u, v, z1 + 0.003, 1, metal.varied(rng, 0.08))
        with t.fine():
            for k in (1, 2, 3):
                v = y0 + (y1 - y0) * k / 4
                line_on(
                    t,
                    "top",
                    (x0 + w, x1 - w),
                    (v - 0.004, v + 0.004),
                    z1 + 0.0015,
                    1,
                    ply.shaded(0.5),
                )


# Eggs, cheese and meat


def eggs(t: Train, bed: Bed, rng: random.Random) -> None:
    """Straw baskets heaped with white and brown eggs."""
    shells = [
        Paint(c, "paint")
        for c in (
            (250, 240, 222),
            (226, 184, 138),
            (248, 244, 232),
            (214, 168, 122),
            (244, 226, 200),
        )
    ]

    def fill(at: tuple[float, float, float], reach: float) -> None:
        x, y, z = at
        level = lambda far: 0.15 * max(0.0, 1 - (far / reach) ** 2)
        profile = [(level(reach * s) - 0.03, reach * s) for s in (1.0, 0.7, 0.35)] + [(0.12, 0)]
        nest = STRAW.shaded(0.72)
        lathe(t, at, profile, lambda k, i: shells[(i * 3 + k) % 5].towards(nest, 0.3), 14)
        with t.fine():
            lathe(t, at, [(h + 0.004, far) for h, far in profile], nest, 14)
            for u, v in packed(reach - 0.035, 0.093, rng):
                far, turn = math.hypot(u, v), rng.uniform(0, 6)
                oval = lambda a, h, turn=turn: (
                    1.14 + 0.1 * math.cos(a - turn) + 0.14 * math.cos(2 * (a - turn))
                )
                ball(
                    t,
                    (x + u, y + v, z + level(far) - 0.004),
                    0.042 * rng.uniform(0.94, 1.06),
                    rng.choice(shells).varied(rng, 0.05),
                    6,
                    2,
                    1.0,
                    oval,
                )
            for _ in range(12):
                a, far = rng.uniform(0, 6), reach * rng.uniform(0.75, 1.02)
                p = Vector((x + far * math.cos(a), y + far * math.sin(a), z + level(far) + 0.02))
                b = a + rng.uniform(-1.2, 1.2)
                q = p + Vector((math.cos(b), math.sin(b), rng.uniform(-0.1, 0.5))) * rng.uniform(
                    0.07, 0.14
                )
                aside = Vector((-math.sin(b), math.cos(b), 0)) * 0.004
                t.face([p - aside, p + aside, q], STRAW.varied(rng, 0.2), (0, 0, 1))

    in_baskets(t, bed, rng, matte(214, 172, 90), fill)


def dairy(t: Train, bed: Bed, rng: random.Random) -> None:
    """Wheels of yellow cheese piled up, here and there one in red wax or cut open, and tubs of butter."""
    rinds = [
        Paint(c, "paint") for c in ((226, 178, 76), (236, 194, 98), (214, 162, 62), (228, 184, 88))
    ]
    wax = Paint((186, 58, 46), "gloss")
    under(t, bed, matte(90, 74, 44), 0.24)
    r, high = 0.31, 0.165
    for i, j, x, y in bed.part(0.0, 0.745).spots(0.655, 0.65, 3):
        count = 3 + (i * 2 + j) % 3
        for k in range(count):
            red = (i + 2 * j + 3 * k) % 7 == 3
            top = k == count - 1
            at = (
                x + rng.uniform(-0.012, 0.012),
                y + rng.uniform(-0.012, 0.012),
                bed.z - 0.2 + high * k,
            )
            cheese(
                t,
                at,
                r * rng.uniform(0.96, 1.0),
                high - 0.006,
                wax if red else rinds[(i + j + k) % 4].varied(rng, 0.06),
                rng,
                top and (i + j) % 2 == 0,
                top and not red,
            )
    butter = Paint((246, 228, 150), "paint")
    for _, _, x, y in bed.part(0.765, 1.0).spots(0.62, 0.66, 3):
        at = (x, y, bed.z - 0.2)
        tub(t, at, 0.29, 0.44, matte(222, 200, 160).varied(rng, 0.06), rng, matte(150, 118, 76), 14)
        dome(
            t,
            (x, y, at[2] + 0.4),
            0.262,
            0.11,
            [butter, butter.shaded(1.03)],
            rng,
            0.05,
            14,
            0.0,
            ground=1.0,
        )
        with t.fine():
            turn = rng.uniform(0, 3)
            for v in (-0.16, -0.095, -0.03, 0.035, 0.1, 0.165):
                far = 0.94 * math.sqrt(0.24**2 - v * v)
                line = [
                    (
                        u * math.cos(turn) - v * math.sin(turn),
                        u * math.sin(turn) + v * math.cos(turn),
                    )
                    for u in (-far, -far / 2, 0, far / 2, far)
                ]
                cord(
                    t,
                    [
                        (x + a, y + b, at[2] + 0.403 + 0.11 * (1 - (a * a + b * b) / 0.262**2))
                        for a, b in line
                    ],
                    0.0075,
                    butter.shaded(0.86),
                    3,
                )
            stencil(
                t,
                "BUTTER",
                at,
                lambda a, h: 0.29 * (0.88 + 0.12 * h / 0.44),
                math.pi / 2 if y > 0 else -math.pi / 2,
                0.205,
                0.055,
                matte(110, 84, 52),
                0.26,
            )


def cheese(
    t: Train,
    at: Sequence[float],
    r: float,
    high: float,
    rind: Paint,
    rng: random.Random,
    cut: bool,
    stamped: bool,
) -> None:
    """A wheel of cheese, or one with a wedge gone and its pale inside showing."""
    x, y, z = at
    sides = 16
    turn = (
        -math.pi / 2 + rng.uniform(-0.7, 0.7) if y <= 0.05 else math.pi / 2 + rng.uniform(-0.7, 0.7)
    )
    gap = 0.95 if cut else 0.0
    angles = [turn + gap / 2 + (math.tau - gap) * i / sides for i in range(sides + 1)]
    line = [(0, 0.95 * r), (0.16 * high, r), (0.84 * high, r), (high, 0.95 * r)]
    rings = [
        [Vector((x + w * math.cos(a), y + w * math.sin(a), z + h)) for a in angles] for h, w in line
    ]
    middle = Vector((x, y, z + high))
    with t.tinted(patches(0.1, 0.13, rng.uniform(0, 50))):
        for k in range(3):
            for i in range(sides):
                p = [rings[k][i], rings[k][i + 1], rings[k + 1][i + 1], rings[k + 1][i]]
                t.face(
                    p,
                    rind.shaded(0.94 if k != 1 else 1.0),
                    (p[0] + p[2]) / 2 - Vector((x, y, z + high / 2)),
                )
        if cut:
            for i in range(sides):
                t.face([middle, rings[3][i], rings[3][i + 1]], rind.shaded(1.05), (0, 0, 1))
        else:
            t.face(rings[3][:-1], rind.shaded(1.05), (0, 0, 1))
    if cut:
        paste = matte(248, 228, 160)
        for a, way in ((angles[0], -1), (angles[-1], 1)):
            c, s = math.cos(a), math.sin(a)
            out = Vector((-s, c, 0)) * way
            t.face(
                [
                    (x, y, z),
                    (x + 0.97 * r * c, y + 0.97 * r * s, z),
                    (x + 0.97 * r * c, y + 0.97 * r * s, z + high),
                    (x, y, z + high),
                ],
                paste,
                out,
            )
            with t.fine():
                for _ in range(7):
                    f, h, q = (
                        rng.uniform(0.15, 0.85) * r,
                        rng.uniform(0.2, 0.8) * high,
                        rng.uniform(0.006, 0.014),
                    )
                    p = Vector((x + f * c, y + f * s, z + h)) + out * 0.0015
                    t.face(
                        [
                            p
                            + Vector((c, s, 0)) * q * math.cos(b)
                            + Vector((0, 0, q * math.sin(b)))
                            for b in spun(6)
                        ],
                        paste.shaded(0.72),
                        out,
                    )
    if stamped and not cut:
        with t.fine():
            t.lettering(
                "DAIRY",
                "top",
                z + high,
                (x, y),
                0.07,
                rind.shaded(0.62),
                "roman",
                0.3,
                depth=0.0015,
                curves=2,
            )
            loop = [
                (x + 0.6 * r * math.cos(a), y + 0.6 * r * math.sin(a), z + high + 0.001)
                for a in spun(18)
            ]
            t.pipe(loop, 0.004, rind.shaded(0.68), 3, 0, True)


def hung(
    t: Train,
    bed: Bed,
    rng: random.Random,
    thing: Callable[[Train, Vector, int, int, random.Random], None],
    every: float,
) -> None:
    """Two rails on wooden frames with hooks along them, the back of the load under a white cloth."""
    post = matte(150, 112, 72)
    under(t, bed, matte(70, 56, 46), 0.24)
    open_ = bed.part(0.29, 1.0)
    x0, x1 = open_.span
    base, high = bed.z - 0.24, bed.z + 1.0
    rail = 0.56
    for x in (x0 + 0.05, (x0 + x1) / 2, x1 - 0.05):
        for s in (-1, 1):
            with t.tinted(grain((0, 0, 1), 0.16, x)):
                t.box(
                    (x - 0.04, x + 0.04),
                    (s * rail - 0.04, s * rail + 0.04),
                    (base, high),
                    post.varied(rng, 0.06),
                    0.006,
                )
            t.bar(
                [(x, s * (rail - 0.03), high - 0.24), (x, s * (rail - 0.3), high + 0.01)],
                0.05,
                0.05,
                post.shaded(0.9),
            )
        with t.tinted(grain((0, 1, 0), 0.16, x)):
            t.box(
                (x - 0.045, x + 0.045),
                (-rail - 0.1, rail + 0.1),
                (high, high + 0.08),
                post.varied(rng, 0.06),
                0.006,
            )
    count = int((x1 - x0 - 0.2) / every)
    for s in (-1, 1):
        t.tube(
            (x0 - 0.02, s * rail, high - 0.05),
            (x1 + 0.0, s * rail, high - 0.05),
            0.022,
            DARK_IRON,
            8,
        )
        for k in range(count):
            x = x0 + 0.1 + (x1 - x0 - 0.2) * (k + 0.5) / count
            if abs(x - (x0 + x1) / 2) < 0.055:
                continue
            thing(t, Vector((x, s * rail, high - 0.05)), k, s, rng)
    first = bed.part(0.0, 0.275)
    a, b = first.span
    t.box((a + 0.05, b - 0.06), (-0.9, 0.9), (base, high - 0.3), matte(120, 112, 100))
    lift = lambda x, y: (
        high - 0.12 - 0.1 * abs(2 * (x - first.x) / (b - a)) ** 3 - 0.12 * abs(y / bed.wide) ** 3
    )
    sheet_over(
        t,
        (a + 0.05, b - 0.05),
        lift,
        bed.wide * 0.93,
        0.98,
        matte(238, 233, 220),
        rng,
        2,
        matte(170, 150, 120),
        folds=0.035,
    )


def s_hook(t: Train, top: Vector, drop: float) -> None:
    with t.fine():
        line = [
            (0.026, 0.01),
            (0.012, 0.033),
            (-0.014, 0.028),
            (-0.018, -0.03),
            (0.02, -0.75 * drop),
            (0.012, -drop),
            (-0.012, -0.96 * drop),
        ]
        cord(t, [top + Vector((0, u, v)) for u, v in line], 0.0068, TIN.shaded(0.7), 4)


def meat(t: Train, bed: Bed, rng: random.Random) -> None:
    """Hams and sides of bacon hung on two rails, the back of them under a white cloth."""
    hung(
        t,
        bed,
        rng,
        lambda t, top, k, s, rng: (side_of if k % 3 == 1 else ham)(t, top, k, s, rng),
        0.36,
    )


RED, FAT, RIND = (
    Paint((206, 84, 70), "paint"),
    matte(246, 228, 202),
    Paint((222, 172, 124), "paint"),
)


def ham(t: Train, top: Vector, k: int, s: int, rng: random.Random) -> None:
    """A ham on its hook, its cut side red in a rim of fat, the rest in its golden skin."""
    s_hook(t, top, 0.12)
    long = rng.uniform(0.64, 0.74)
    face = (
        (math.pi / 2 if s > 0 else -math.pi / 2)
        + (math.pi if k % 4 == 2 else 0)
        + rng.uniform(-0.5, 0.5)
    )
    at = top - Vector((0, 0, 0.1 + long))
    line = [
        (0, 0.03),
        (0.03 * long, 0.1),
        (0.14 * long, 0.155),
        (0.34 * long, 0.17),
        (0.55 * long, 0.125),
        (0.74 * long, 0.065),
        (0.9 * long, 0.045),
        (long, 0.05),
    ]

    def flat(a: float, h: float) -> float:
        near = math.cos(a - face)
        lean = 1 + 0.16 * math.cos(a - face + math.pi / 2) * (1 - h / long)
        return lean * (min(1.0, 0.62 / near) if near > 0.62 and h < 0.72 * long else 1.0)

    sides = 14

    def paint(k: int, i: int) -> Paint:
        near = math.cos(math.tau * (i + 0.5) / sides - face)
        if k <= 4 and near > 0.72:
            return RED if 1 <= k <= 3 and near > 0.86 else RED.shaded(1.08)
        if k <= 4 and near > 0.5:
            return FAT
        return RIND if k < 5 else RIND.shaded(1.12)

    with t.tinted(patches(0.09, 0.16, rng.uniform(0, 50))), t.soft():
        lathe(t, at, line, paint, sides, top=FAT.shaded(0.9), shape=flat)
    with t.fine():
        out = Vector((math.cos(face), math.sin(face), 0))
        p = at + out * 0.108 + Vector((0, 0, 0.24 * long))
        ring = [
            p
            + Vector((-out.y, out.x, 0)) * 0.026 * math.cos(b)
            + Vector((0, 0, 0.022 * math.sin(b)))
            for b in spun(8)
        ]
        t.face(ring, FAT, out)
        t.face([p + (q - p) * 0.55 + out * 0.001 for q in ring], RED.shaded(0.6), out)
        cord(
            t,
            [at + Vector((0.052 * math.cos(b), 0.052 * math.sin(b), 0.93 * long)) for b in spun(8)],
            0.007,
            ROPE,
            4,
            True,
        )


def side_of(t: Train, top: Vector, k: int, s: int, rng: random.Random) -> None:
    """A side of bacon: skin on one face, on the other the lean between its ribs."""
    s_hook(t, top, 0.12)
    turn = rng.uniform(-0.3, 0.3) + (math.pi if k % 2 else 0)
    long, wide, thick = rng.uniform(0.82, 0.9), 0.3, 0.075
    outline = [
        (-0.05, 0.0),
        (0.05, 0.0),
        (0.12, -0.08),
        (0.15, -0.3),
        (0.15, -0.62),
        (0.13, -0.8),
        (0.05, -0.9),
        (-0.06, -0.92),
        (-0.14, -0.82),
        (-0.15, -0.5),
        (-0.13, -0.2),
        (-0.1, -0.06),
    ]
    outline = [(u * wide / 0.3, v * long / 0.92 - 0.1) for u, v in outline]
    out = 1 if s > 0 else -1
    with t.moved(top.x, top.y, top.z, math.degrees(turn)):
        with t.tinted(patches(0.08, 0.2, rng.uniform(0, 50))):
            t.sheet(
                "side", outline, (-thick / 2, thick / 2), RIND.shaded(1.06), edge=FAT, bevel=0.014
            )
        lean = [(u * 0.76, -0.1 + (v + 0.1) * 0.93 - 0.02) for u, v in outline]
        t.face([(u, -out * (thick / 2 + 0.0025), v) for u, v in lean], RED, (0, -out, 0))
        with t.fine():
            for n in range(8):
                v = -0.24 - 0.075 * n
                spots = [(-0.095, v - 0.03), (-0.03, v), (0.045, v + 0.005), (0.095, v - 0.012)]
                t.pipe(
                    [(u, -out * (thick / 2 + 0.002), w) for u, w in spots],
                    0.0085,
                    FAT.shaded(0.96),
                    4,
                    0,
                )
            t.pipe(
                [
                    (0.1, -out * (thick / 2 + 0.002), -0.17),
                    (0.108, -out * (thick / 2 + 0.002), -0.5),
                    (0.095, -out * (thick / 2 + 0.002), -0.82),
                ],
                0.012,
                FAT,
                5,
                0,
            )


def sausages(t: Train, bed: Bed, rng: random.Random) -> None:
    """Strings of sausages looped over hooks on two rails, the back of them under a white cloth."""
    skins = [
        Paint(c, "paint") for c in ((204, 88, 60), (218, 108, 72), (184, 72, 52), (166, 62, 46))
    ]

    def string(t: Train, top: Vector, k: int, s: int, rng: random.Random) -> None:
        s_hook(t, top, 0.09)
        tone = skins[(k * 3 + (1 if s > 0 else 0)) % 4]
        links = rng.choice((4, 5, 5))
        long, r = 0.165, 0.036
        wide = rng.uniform(0.055, 0.075)
        line = []
        for n in range(2 * links + 1):
            u = n / links - 1
            line.append(
                top
                + Vector(
                    (
                        wide * math.sin(u * math.pi * 0.62) * (1.2 if abs(u) < 0.7 else 0.9),
                        0.018 * math.sin(3.0 * u),
                        -0.1 - long * links * (1 - abs(u)) * 0.97,
                    )
                )
            )
        for a, b in pairwise(line):
            link(t, a, b, r * rng.uniform(0.94, 1.05), tone.varied(rng, 0.09))
        with t.fine():
            for p in line[1:-1]:
                t.lump(p, 0.011, tone.shaded(1.2), rng)

    hung(t, bed, rng, string, 0.205)


def link(t: Train, a: Vector, b: Vector, r: float, paint: Paint) -> None:
    """One sausage, a little bent, tied off at both ends."""
    way = (b - a).normalized()
    up = Vector((0, 1, 0))
    first = way.cross(up).normalized()
    second = way.cross(first)
    rings = []
    for s, w in ((0.03, 0.4), (0.27, 1.0), (0.73, 1.0), (0.97, 0.4)):
        rings.append(
            [a.lerp(b, s) + (first * math.cos(c) + second * math.sin(c)) * r * w for c in spun(6)]
        )
    with t.soft():
        skin(t, rings, [paint.shaded(0.82), paint, paint.shaded(0.88)])


# Sugar, tofu and what is fermented


def refined_sugar(t: Train, bed: Bed, rng: random.Random) -> None:
    """Sugar loaves: white cones standing in their blue paper. From afar both are nearer the colour of the whole load, as the
    rows of white tips dance otherwise."""
    white, blue = Paint((248, 247, 244), "paint"), matte(92, 122, 188)
    amid = matte(132, 154, 198)
    under(t, bed, matte(60, 72, 104), 0.24)
    span = bed.x - bed.half + 0.02, bed.x + bed.half - 0.02
    across = -bed.wide + 0.02, bed.wide - 0.02
    between(t, span, across, bed.z - 0.12, matte(44, 54, 82), amid.shaded(0.85))
    for _, _, x, y in bed.spots(0.43, 0.405, 5):
        at = (x + rng.uniform(-0.012, 0.012), y + rng.uniform(-0.01, 0.01), bed.z - 0.2)
        r, high = 0.192 * rng.uniform(0.95, 1.0), rng.uniform(0.6, 0.72)
        turn = rng.uniform(0, 6)
        wide = lambda h, r=r, high=high: r * (1 - (h / high) ** 1.25 * 0.86)
        paper = blue.varied(rng, 0.1)
        far = [(h * high, 0.9 * wide(h * high)) for h in (0.1, 0.43, 0.92)]
        lathe(
            t,
            at,
            far,
            [amid.towards(paper, 0.4), amid.towards(white, 0.95)],
            6,
            turn=turn,
            top=amid.towards(white, 0.95),
        )
        pleat = lambda a, h, turn=turn: 1 + 0.022 * math.sin(12 * a + turn)
        with t.fine():
            lathe(t, at, [(0.3 * high, wide(0.3 * high) - 0.008), (0.55 * high, wide(0.55 * high)), (0.78 * high, wide(0.78 * high)), (0.93 * high, wide(0.93 * high)), (0.99 * high, 0.3 * wide(0.99 * high))],
                  white, 12, white, turn)  # fmt: skip
            lathe(t, at, [(0.08 * high, wide(0.08 * high) + 0.006), (0.42 * high, wide(0.42 * high) + 0.012), (0.44 * high, wide(0.44 * high) + 0.002)],
                  lambda k, i, paper=paper: (paper if k < 1 else paper.shaded(1.3)).shaded(1.08 if i % 2 else 0.92), 12, turn=turn, shape=pleat)  # fmt: skip
            h = 0.31 * high
            cord(
                t,
                [
                    (
                        at[0] + (wide(h) + 0.016) * math.cos(a),
                        at[1] + (wide(h) + 0.016) * math.sin(a),
                        at[2] + h,
                    )
                    for a in spun(12)
                ],
                0.006,
                ROPE,
                4,
                True,
            )
            for _ in range(22):
                a, h = rng.uniform(0, 6), rng.uniform(0.46, 0.95) * high
                c, s = math.cos(a), math.sin(a)
                bead(
                    t,
                    Vector((at[0] + wide(h) * c, at[1] + wide(h) * s, at[2] + h)),
                    Vector((c, s, 0.3)).normalized(),
                    0.007,
                    white.shaded(rng.choice((0.86, 1.04))),
                    a,
                    1.0,
                    0.7,
                )


def tofu(t: Train, bed: Bed, rng: random.Random) -> None:
    """Trays of white tofu cut in blocks, standing in water, stacked up."""
    tray, water = matte(206, 172, 122), Paint((120, 158, 188), "glass")
    curd = Paint((248, 246, 236), "paint")
    under(t, bed, matte(80, 84, 88), 0.22)
    base = bed.z - 0.16
    for level, (a, b) in enumerate(((0.0, 1.0), (0.13, 0.87), (0.29, 0.71))):
        on = bed.part(a, b)
        for _, _, x, y in on.spots(1.09, 0.95, 2):
            z = base + 0.33 * level
            u, v = (x - 0.51, x + 0.51), (y - 0.455, y + 0.455)
            crate(
                t, u, v, (z, z + 0.2), tray.varied(rng, 0.07), rng, 1, 0.03, 0.05, 0.02, floor=0.03
            )
            line_on(
                t, "top", (u[0] + 0.02, u[1] - 0.02), (v[0] + 0.02, v[1] - 0.02), z + 0.14, 1, water
            )
            for k in range(4):
                for n in range(3):
                    p = (
                        u[0] + 0.14 + 0.247 * k + rng.uniform(-0.006, 0.006),
                        v[0] + 0.165 + 0.29 * n + rng.uniform(-0.006, 0.006),
                    )
                    high = z + 0.3 + rng.uniform(-0.006, 0.006)
                    t.box(
                        (p[0] - 0.105, p[0] + 0.105),
                        (p[1] - 0.125, p[1] + 0.125),
                        (z + 0.05, high),
                        curd.shaded(rng.uniform(0.96, 1.02)),
                        0.014,
                    )
                    with t.fine():
                        for _ in range(4):
                            q = Vector(
                                (
                                    p[0] + rng.uniform(-0.08, 0.08),
                                    p[1] + rng.uniform(-0.1, 0.1),
                                    high + 0.0012,
                                )
                            )
                            t.face(
                                [
                                    q + Vector((0.006 * math.cos(c), 0.005 * math.sin(c), 0))
                                    for c in spun(5)
                                ],
                                curd.shaded(0.86),
                                (0, 0, 1),
                            )


def bamboo_hoops(
    t: Train,
    at: Sequence[float],
    wide: Callable[[float], float],
    heights: Sequence[float],
    cane: Paint,
) -> None:
    """Hoops of split bamboo plaited round a tub."""
    x, y, z = at
    for h in heights:
        with t.faint(cane.shaded(0.7), 0.05):
            lathe(
                t,
                at,
                [
                    (h - 0.034, wide(h)),
                    (h - 0.028, wide(h) + 0.02),
                    (h + 0.028, wide(h) + 0.02),
                    (h + 0.034, wide(h)),
                ],
                cane,
                16,
            )
        with t.fine():
            for lift, tone in ((-0.015, 1.0), (0.015, 1.1)):
                ring = [
                    (
                        x + (wide(h) + 0.018) * math.cos(a),
                        y + (wide(h) + 0.018) * math.sin(a),
                        z + h + lift,
                    )
                    for a in spun(16)
                ]
                cord(t, ring, 0.013, cane.shaded(tone), 3, True)


def in_two_tiers(
    bed: Bed, along: float, across: float, high: float
) -> list[tuple[float, float, float]]:
    """Casks stood in two rows, and one more row of them over the middle."""
    spots = [(x, y, bed.z) for _, _, x, y in bed.spots(along, across, 2)]
    return spots + [
        (x, 0.0, bed.z + high) for _, _, x, _ in bed.part(0.17, 0.83).spots(along, across, 1)
    ]


def patch_on(
    t: Train,
    at: Sequence[float],
    r: float,
    side: float,
    z: tuple[float, float],
    wide: float,
    paint: Paint,
    lift: float = 0.003,
) -> None:
    """A label pasted round a cask or a jar."""
    x, y, foot = at
    n = 5
    for k in range(n):
        a, b = (side + wide / r * (f - 0.5) for f in (k / n, (k + 1) / n))
        t.face([(x + (r + lift) * math.cos(c), y + (r + lift) * math.sin(c), foot + h) for c, h in ((a, z[0]), (b, z[0]), (b, z[1]), (a, z[1]))], paint,
               (math.cos(a), math.sin(a), 0))  # fmt: skip


def soy_sauce(t: Train, bed: Bed, rng: random.Random) -> None:
    """Dark casks bound with bamboo, a red label on each."""
    wood, red = matte(100, 62, 44), matte(206, 58, 46)
    under(t, bed, wood.shaded(0.4), 0.24)
    high, r = 0.66, 0.425
    for x, y, z in in_two_tiers(bed.up(-0.18), 0.91, 0.93, high):
        at = (x, y, z)
        wide = lambda h, r=r, high=high: r * (0.93 + 0.07 * h / high)
        tones = [wood.varied(rng, 0.14) for _ in range(16)]
        with t.tinted(grain((0, 0, 1), 0.2, rng.uniform(0, 50))):
            lathe(t, at, [(0, wide(0)), (high, r)], lambda k, i, tones=tones: tones[i], 16)
            lathe(
                t,
                at,
                [(high, r), (high, r - 0.03), (high - 0.05, r - 0.032)],
                [wood.shaded(1.3), wood.shaded(0.7)],
                16,
                wood.shaded(1.16),
            )
        bamboo_hoops(t, at, wide, (0.07, 0.15, 0.5, 0.58), BAMBOO)
        with t.fine():
            round_boards(
                t,
                Vector((x, y, z + high - 0.049)),
                Vector((1, 0, 0)),
                Vector((0, 1, 0)),
                r - 0.033,
                6,
                wood.shaded(1.1),
                rng,
            )
            t.box(
                (x - 0.03, x + 0.03),
                (y - r + 0.06, y + r - 0.06),
                (z + high - 0.048, z + high - 0.02),
                wood.shaded(1.2),
                0.004,
            )
            t.turned(
                (x + 0.2, y, z + high - 0.05),
                (x + 0.2, y, z + high),
                [(0, 0.03), (0.05, 0.026)],
                PALE_OAK,
                8,
            )
        far = wide(0.33) + 0.002
        for side in (math.pi / 2, -math.pi / 2):
            patch_on(t, at, wide(0.33), side, (0.2, 0.45), 0.36, red)
            with t.fine():
                patch_on(t, at, wide(0.33), side, (0.215, 0.225), 0.33, BRASS.as_("matte"), 0.005)
                patch_on(t, at, wide(0.33), side, (0.425, 0.435), 0.33, BRASS.as_("matte"), 0.005)
                stencil(
                    t,
                    "SHOYU",
                    at,
                    lambda a, h, far=far: far,
                    side,
                    0.325,
                    0.1,
                    matte(240, 224, 180),
                    0.31,
                )


def sake(t: Train, bed: Bed, rng: random.Random) -> None:
    """Casks wrapped in white straw and roped, a red sun painted on each."""
    straw, rope = matte(234, 226, 204), matte(186, 144, 86)
    under(t, bed, straw.shaded(0.35), 0.24)
    high, r = 0.68, 0.415
    for x, y, z in in_two_tiers(bed.up(-0.18), 0.91, 0.93, high):
        at = (x, y, z)
        line = [
            (0, 0.88 * r),
            (0.06, 0.97 * r),
            (0.3 * high, 1.0 * r),
            (0.7 * high, 1.02 * r),
            (high - 0.08, 0.99 * r),
            (high - 0.02, 0.88 * r),
            (high, 0.7 * r),
        ]
        tones = [straw.varied(rng, 0.09) for _ in range(18)]
        with t.tinted(grain((0, 0, 1), 0.16, rng.uniform(0, 50))), t.soft():
            lathe(t, at, line, lambda k, i, tones=tones: tones[i], 18, straw.shaded(0.94))
        with t.faint(straw.shaded(0.7), 0.1):
            for h in (0.09, high - 0.11):
                lathe(
                    t,
                    at,
                    [
                        (h - 0.03, profile_at(line, h)),
                        (h - 0.02, profile_at(line, h) + 0.018),
                        (h + 0.02, profile_at(line, h) + 0.018),
                        (h + 0.03, profile_at(line, h)),
                    ],
                    rope,
                    16,
                )
        with t.fine():
            for h in (0.075, 0.105, high - 0.125, high - 0.095):
                twisted(
                    t,
                    [
                        (
                            x + (profile_at(line, h) + 0.012) * math.cos(a),
                            y + (profile_at(line, h) + 0.012) * math.sin(a),
                            z + h,
                        )
                        for a in [*spun(16), 0]
                    ],
                    0.022,
                    rope,
                    0.13,
                    2,
                )
            n = 9
            for k in range(n):
                a = math.tau * k / n + 0.17
                for way in (-1, 1):
                    net = []
                    for s in (0.0, 0.25, 0.5, 0.75, 1.0):
                        h = 0.12 + (high - 0.25) * s
                        b = a + way * s * math.tau / n
                        net.append(
                            (
                                x + (profile_at(line, h) + 0.005) * math.cos(b),
                                y + (profile_at(line, h) + 0.005) * math.sin(b),
                                z + h,
                            )
                        )
                    if not any(
                        abs(math.sin(math.atan2(p[1] - y, p[0] - x))) > 0.86 for p in net[1:4]
                    ):
                        cord(t, net, 0.007, rope.shaded(1.06), 4)
            for a in (0.4, 0.4 + math.pi / 2):
                ends = [
                    (f * r * math.cos(a), f * r * math.sin(a), h)
                    for f, h in (
                        (-0.99, high - 0.09),
                        (-0.86, high - 0.005),
                        (-0.6, high + 0.012),
                        (0, high + 0.02),
                        (0.6, high + 0.012),
                        (0.86, high - 0.005),
                        (0.99, high - 0.09),
                    )
                ]
                twisted(t, [(x + p[0], y + p[1], z + p[2]) for p in ends], 0.022, rope, 0.13, 2)
            t.lump((x, y, z + high + 0.02), 0.05, rope, rng)
        red = matte(206, 50, 44)
        for side in (math.pi / 2, -math.pi / 2):

            def by(
                p: Vector,
                side: float = side,
                line: list = line,
                x: float = x,
                y: float = y,
                z: float = z,
            ) -> Vector:
                h = p.z
                far = profile_at(line, h) + 0.005 + p.y
                b = side - p.x / r
                return Vector((x + far * math.cos(b), y + far * math.sin(b), z + h))

            middle = Vector((0, 0, 0.375))
            ring = [
                middle + Vector((0.135 * math.cos(b), 0, 0.135 * math.sin(b))) for b in spun(16)
            ]
            inner = [middle + (p - middle) * 0.5 for p in ring]
            with t.bent(by):
                for k in range(16):
                    n = (k + 1) % 16
                    t.face([ring[k], ring[n], inner[n], inner[k]], red, (0, 1, 0))
                    t.face([inner[k], inner[n], middle], red, (0, 1, 0))
            stencil(
                t,
                "SAKE",
                at,
                lambda a, h, line=line: profile_at(line, h) + 0.003,
                side,
                0.175,
                0.075,
                INK,
                0.3,
            )


def miso(t: Train, bed: Bed, rng: random.Random) -> None:
    """Wide cedar tubs bound with bamboo, heaped with brown paste."""
    pastes = [Paint(c, "paint") for c in ((150, 94, 50), (166, 108, 60), (136, 84, 44))]
    under(t, bed, matte(76, 60, 42), 0.24)
    for i, j, x, y in bed.spots(0.9, 0.95, 2):
        at = (x, y, bed.z - 0.2)
        r, high = 0.435, 0.56
        wood = matte(216, 178, 120).varied(rng, 0.07)
        tub(t, at, r, high, wood, rng, BAMBOO, 18, 0.91, ())
        bamboo_hoops(
            t,
            at,
            lambda h, r=r, high=high: r * (0.91 + 0.09 * h / high),
            (0.1, 0.2, 0.44),
            matte(166, 126, 72),
        )
        paste = pastes[(i + j) % 3].varied(rng, 0.06)
        foot = (x, y, at[2] + high - 0.06)
        swirl = lambda a, h: 1 + 0.05 * math.sin(3 * a + 22 * h)
        with t.tinted(patches(0.1, 0.16, x + y)), t.soft():
            lathe(
                t,
                foot,
                [(0, 0.395), (0.06, 0.34), (0.11, 0.24), (0.15, 0.13), (0.175, 0.05)],
                paste,
                16,
                paste,
                shape=swirl,
            )
        with t.fine():
            for k in range(3):
                line = []
                for n in range(12):
                    f = n / 11
                    a = k * math.tau / 3 + 3.6 * f + i
                    far = 0.36 * (1 - f * 0.86)
                    line.append(
                        (
                            x + far * math.cos(a),
                            y + far * math.sin(a),
                            foot[2] + 0.175 * (1 - (far / 0.395) ** 1.6) + 0.006,
                        )
                    )
                t.pipe(line, 0.015, paste.shaded(1.16), 5, 0)
        if (i * 2 + j) % 5 == 1:
            a, b = (
                Vector((x + 0.08, y, foot[2] + 0.02)),
                Vector((x + 0.3, y + 0.14, foot[2] + 0.62)),
            )
            t.bar([a, a.lerp(b, 0.35)], 0.1, 0.022, matte(190, 146, 90))
            t.tube(a.lerp(b, 0.3), b, 0.018, matte(190, 146, 90), 8)


# Casks and bottles


def barrels(t: Train, bed: Bed, rng: random.Random) -> None:
    """New barrels, pale and hooped in iron, stood on their ends and laid on top."""
    new, head = matte(204, 158, 98), matte(222, 182, 122)
    under(t, bed, new.shaded(0.35), 0.24)
    for _, _, x, y in bed.spots(0.91, 0.93, 2):
        standing(
            t, (x, y, bed.z - 0.2), 0.435, 0.72, new.shaded(rng.uniform(0.93, 1.05)), head, rng
        )
    for _, _, x, _ in bed.part(0.17, 0.83).spots(0.87, 0.9, 1):
        r = 0.4
        z = bed.z + 0.52 + r - 0.04
        cask(
            t,
            (x, -0.42, z),
            (x, 0.42, z),
            r,
            new.shaded(rng.uniform(0.95, 1.07)),
            head,
            rng,
            staves=18,
        )


def wine(t: Train, bed: Bed, rng: random.Random) -> None:
    """Casks of dark oak, their heads stained with wine."""
    under(t, bed, matte(60, 36, 30), 0.24)
    casks(
        t,
        bed.up(-0.12),
        matte(134, 86, 54),
        matte(122, 34, 54),
        rng,
        matte(70, 62, 60).as_("iron"),
        0.46,
        2,
        ("PORTO", "RIOJA", "MEDOC"),
        matte(232, 212, 180),
        "1853",
    )


def juice(t: Train, bed: Bed, rng: random.Random) -> None:
    """Barrels with orange heads, and oranges in a crate."""
    under(t, bed, matte(80, 58, 40), 0.24)
    casks(
        t,
        bed.part(0.0, 0.62).up(-0.12),
        matte(202, 152, 92),
        matte(230, 134, 40),
        rng,
        HOOP,
        0.46,
        2,
        ("JUICE", "ORANGE"),
        matte(250, 236, 206),
    )
    oranges(t, bed.part(0.635, 1.0), rng)


def bottles(
    t: Train, bed: Bed, rng: random.Random, glass: Paint, label: Paint, cap: Paint, wood: Paint, stripe: Paint, words: str, ink: Paint,
    amid: Paint, neck: float = 0.36, shoulder: float = 0.56,
) -> None:  # fmt: skip
    """Crates of bottles standing in rows, a second layer on the middle ones. `amid` is what they look like from afar, where
    one runs into the next."""
    under(t, bed, wood.shaded(0.35), 0.24)
    r, high = 0.068, 0.36
    for _, _, _, x, y, z, covered in two_layers(bed.up(-0.12), 1.03, 0.95, 2, 0.385, (0.2, 0.8)):
        a, b = (x - 0.49, x + 0.49), (y - 0.445, y + 0.445)
        crate(t, a, b, (z, z + 0.19), wood.varied(rng, 0.07), rng, 1, 0.04)
        for side, at, way in (("right", b[0], -1), ("left", b[1], 1)):
            line_on(
                t,
                "side",
                (a[0] + 0.05, a[1] - 0.05),
                (z + 0.045, z + 0.145),
                at + way * 0.0015,
                way,
                stripe,
            )
            with t.fine():
                t.lettering(
                    words,
                    side,
                    at + way * 0.0015,
                    (x, z + 0.095),
                    0.075,
                    ink,
                    "clarendon",
                    0.6,
                    depth=0.002,
                    curves=2,
                )
        if not covered:
            inner = (a[0] + 0.014, a[1] - 0.014), (b[0] + 0.014, b[1] - 0.014)
            between(t, *inner, z + 0.17, wood.shaded(0.32), amid)
        for i in range(6):
            for k in range(5):
                if covered and 0 < k < 4:
                    continue
                p = (a[0] + 0.09 + 0.16 * i, b[0] + 0.095 + 0.175 * k, z + 0.02)
                outer = i in (0, 5) or k in (0, 4)
                with t.soft():
                    bottle(
                        t,
                        p,
                        r,
                        high * rng.uniform(0.99, 1.01),
                        glass.varied(rng, 0.06),
                        cap,
                        amid.towards(cap, 0.1),
                        label if outer else None,
                        6 if outer else 5,
                        neck,
                        shoulder,
                    )
        with t.fine():
            for k in range(1, 5):
                v = b[0] + 0.0075 + 0.175 * k
                line = (a[0] + 0.02, a[1] - 0.02)
                for way in (-1, 1):
                    line_on(t, "side", line, (z + 0.17, z + 0.2), v, way, wood.shaded(0.8))


def vodka(t: Train, bed: Bed, rng: random.Random) -> None:
    """Crates of clear bottles under red caps."""
    bottles(
        t,
        bed,
        rng,
        Paint((190, 214, 228), "gloss"),
        matte(240, 244, 246),
        Paint((200, 48, 50), "paint"),
        matte(202, 172, 126),
        matte(196, 48, 48),
        "VODKA",
        matte(244, 238, 226),
        matte(174, 172, 176),
    )


def cola(t: Train, bed: Bed, rng: random.Random) -> None:
    """Red crates of brown bottles with red labels."""
    bottles(t, bed, rng, Paint((88, 50, 36), "gloss"), matte(208, 42, 44), Paint((232, 228, 220), "paint"), matte(184, 44, 44), matte(240, 234, 222), "COLA", matte(190, 34, 38),
            matte(92, 53, 38), 0.38, 0.5)  # fmt: skip


FOOD = {
    "honey": honey,
    "fish": fish,
    "dried_fish": dried_fish,
    "cans": cans,
    "bread": bread,
    "rice": rice,
    "tea": tea,
    "eggs": eggs,
    "dairy": dairy,
    "meat": meat,
    "sausages": sausages,
    "refined_sugar": refined_sugar,
    "tofu": tofu,
    "soy_sauce": soy_sauce,
    "sake": sake,
    "miso": miso,
    "barrels": barrels,
    "wine": wine,
    "juice": juice,
    "vodka": vodka,
    "cola": cola,
}
