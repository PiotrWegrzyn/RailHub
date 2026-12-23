"""What the land gives, on its wagons: fruit, beans, roots and cane, stone, salt and earth."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

from goods_kit import (
    CRATE,
    DARK_LEAF,
    DARK_WOOD,
    HOOP,
    INK,
    LEAF,
    OAK,
    PALE_JUTE,
    ROPE,
    WICKER,
    ball,
    basket,
    bead,
    blade,
    cord,
    crate,
    dome,
    frame,
    fruit,
    lathe,
    mound,
    packed,
    ridge,
    rocks,
    sack,
    scattered,
    sheet_over,
    skin,
    slope,
    spun,
    top_of,
    under,
)
from mathutils import Vector, noise
from train_kit import Paint, Train, grain, patches
from wagon_kit import IRONWORK, Bed
from wagon_loads import matte, sheaf


def flax(t: Train, bed: Bed, rng: random.Random) -> None:
    """Sheaves of flax in flower, green stalks under blue heads."""
    stalk = matte(150, 156, 88)
    blues = [matte(*c) for c in ((88, 110, 208), (102, 124, 218), (78, 98, 192), (118, 138, 224))]
    heart = matte(226, 226, 190)

    def flower(t: Train, foot: Vector, way: Vector, rng: random.Random) -> None:
        _, first, second = frame(way)
        tone = rng.choice(blues).varied(rng, 0.1)
        at, r = foot + way * rng.uniform(0.015, 0.075), rng.uniform(0.046, 0.064)
        side = first * 0.006
        t.face([foot - way * 0.03 - side, foot - way * 0.03 + side, at], stalk, second)
        for a in spun(5):
            p, q = (
                at + (first * math.cos(b) + second * math.sin(b)) * r for b in (a - 0.52, a + 0.52)
            )
            t.face([p, q, at - way * 0.012], tone, way)
        t.face(
            [
                at + (first * math.cos(a) + second * math.sin(a)) * 0.011 + way * 0.003
                for a in spun(3)
            ],
            heart,
            way,
        )

    under(t, bed, stalk.shaded(0.5))
    for _, _, x, y in bed.spots(0.62, 0.6):
        at = (x + rng.uniform(-0.03, 0.03), y + rng.uniform(-0.02, 0.02), bed.z - 0.08)
        sheaf(
            t,
            at,
            0.325,
            rng.uniform(0.98, 1.12),
            stalk,
            matte(146, 172, 250),
            matte(186, 140, 78),
            rng,
            flower,
            104,
            matte(74, 92, 118),
        )


def in_baskets(
    t: Train, bed: Bed, rng: random.Random, wicker: Paint, fill: Callable[[tuple[float, float, float], float], None], r: float = 0.415,
    high: float = 0.35,
) -> None:  # fmt: skip
    """Two rows of baskets and a few stood on top of them; `fill` heaps each, given the middle of its mouth and its reach."""
    under(t, bed, wicker.shaded(0.4), 0.2)
    above = bed.part(0.26, 0.74)
    for level, part, rows in ((bed.z - 0.14, bed, 2), (bed.z + high - 0.02, above, 1)):
        for _, _, x, y in part.spots(0.871, 0.864, rows):
            at = (x + rng.uniform(-0.02, 0.02), y + rng.uniform(-0.015, 0.015), level)
            basket(t, at, r * rng.uniform(0.97, 1.0), high, wicker.varied(rng, 0.08), rng)
            fill((at[0], at[1], level + high - 0.05), r - 0.045)


def apples(t: Train, bed: Bed, rng: random.Random) -> None:
    """Baskets heaped with red apples."""
    reds = [
        matte(*c).as_("paint")
        for c in ((204, 40, 38), (214, 56, 44), (178, 32, 32), (218, 104, 58), (206, 60, 40))
    ]
    in_baskets(
        t,
        bed,
        rng,
        WICKER,
        lambda at, reach: fruit(t, at, reach, 0.17, 0.061, reds, rng, LEAF, DARK_WOOD),
    )


def dates(t: Train, bed: Bed, rng: random.Random) -> None:
    """Baskets of brown dates."""
    browns = [
        matte(*c).as_("paint") for c in ((132, 72, 40), (102, 52, 30), (164, 94, 52), (118, 62, 34))
    ]

    def fill(at: tuple[float, float, float], reach: float) -> None:
        dome(t, at, reach, 0.17, browns, rng, 0.025, 14, 0.95, 1.7, 1.0, 0.45)
        with t.fine():
            for _ in range(3):
                a, far = rng.uniform(0, 6), rng.uniform(0, 0.5) * reach
                root = Vector((at[0] + far * math.cos(a), at[1] + far * math.sin(a), at[2] + 0.17))
                blade(t, root, rng.uniform(0, 6), 0.3, 0.022, LEAF.varied(rng, 0.2), 0.35, 0.5)

    in_baskets(t, bed, rng, matte(204, 172, 112), fill)


def cocoa(t: Train, bed: Bed, rng: random.Random) -> None:
    """Baskets of cocoa pods, orange and red over the dark beans."""
    pods = [matte(*c) for c in ((206, 104, 42), (186, 78, 36), (224, 136, 56), (196, 120, 52))]
    beans = [matte(*c) for c in ((108, 62, 38), (88, 50, 32), (126, 78, 50))]

    def fill(at: tuple[float, float, float], reach: float) -> None:
        dome(t, at, reach, 0.13, beans, rng, 0.022, 12, 0.34)
        x, y, z = at
        many, start = 15, rng.uniform(0, 6)
        for k in range(many):
            far = 0.88 * reach * math.sqrt((k + 0.4) / many)
            a = start + 2.4 * k + rng.uniform(-0.2, 0.2)
            p = Vector(
                (
                    x + far * math.cos(a),
                    y + far * math.sin(a),
                    z + 0.15 * (1 - (far / reach) ** 2) + 0.03,
                )
            )
            pod(
                t,
                p,
                rng.uniform(0, 6),
                rng.uniform(-0.2, 0.3),
                rng.choice(pods).varied(rng, 0.1),
                rng,
            )

    in_baskets(t, bed, rng, matte(128, 90, 58), fill)


def pod(t: Train, at: Vector, turn: float, tilt: float, paint: Paint, rng: random.Random) -> None:
    """A cocoa pod, ribbed along, pointed at one end."""
    way = Vector((math.cos(turn) * math.cos(tilt), math.sin(turn) * math.cos(tilt), math.sin(tilt)))
    long, r = rng.uniform(0.2, 0.25), rng.uniform(0.05, 0.06)
    _, first, second = frame(way)
    rings = []
    for s, w in ((0.0, 0.3), (0.27, 0.96), (0.68, 0.88), (1.0, 0.06)):
        ring = []
        for i in range(6):
            a = math.tau * i / 6
            rib = 1.0 if i % 2 else 0.86
            ring.append(
                at
                + way * (s - 0.5) * long
                + (first * math.cos(a) + second * math.sin(a)) * r * w * rib
            )
        rings.append(ring)
    with t.soft():
        skin(t, rings, lambda k, i: paint.shaded(1.08 if i % 2 else 0.86), paint.shaded(0.6))


def oranges(t: Train, bed: Bed, rng: random.Random) -> None:
    """Open crates of oranges in two rows, and half as many again on top of them."""
    fruits = [
        matte(*c).as_("paint")
        for c in ((207, 129, 60), (212, 140, 66), (194, 116, 52), (208, 134, 62))
    ]
    under(t, bed, CRATE.shaded(0.4), 0.2)
    high = 0.29
    above = bed.part(0.26, 0.74)
    for level, part in ((bed.z - 0.06, bed), (bed.z - 0.06 + high + 0.01, above)):
        for _, _, x, y in part.spots(1.03, 0.9, 2):
            a = (x - 0.49, x + 0.49)
            b = (y - 0.445, y + 0.445)
            crate(
                t,
                a,
                b,
                (level, level + high),
                CRATE.varied(rng, 0.08),
                rng,
                3,
                words="VALENCIA" if rng.random() < 0.5 else "SEVILLA",
            )
            covered = part is bed and abs(x - bed.x) < above.half - 0.5
            if not covered:
                in_rows(
                    t,
                    (a[0] + 0.03, a[1] - 0.03),
                    (b[0] + 0.03, b[1] - 0.03),
                    level + high - 0.035,
                    0.058,
                    fruits,
                    rng,
                )


def in_rows(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: float,
    r: float,
    paints: Sequence[Paint],
    rng: random.Random,
) -> None:
    """Round fruit packed in rows in a box, each row in the gaps of the last."""
    with t.tinted(patches(0.1, 0.2, x[0])):
        t.box(x, y, (z - 0.1, z - 0.02), paints[0].shaded(0.93))
    n, m = int((x[1] - x[0]) / (1.95 * r)), int((y[1] - y[0]) / (1.75 * r))
    with t.fine():
        for j in range(m):
            for i in range(n - j % 2):
                u = x[0] + (x[1] - x[0]) * (i + 0.5 + 0.5 * (j % 2)) / n
                v = y[0] + (y[1] - y[0]) * (j + 0.5) / m
                p = (
                    u + rng.uniform(-0.1, 0.1) * r,
                    v + rng.uniform(-0.1, 0.1) * r,
                    z + rng.uniform(-0.15, 0.25) * r,
                )
                ball(t, p, r * rng.uniform(0.94, 1.04), rng.choice(paints).varied(rng, 0.08), 8, 2)
                if rng.random() < 0.5:
                    bead(
                        t,
                        Vector((p[0], p[1], p[2] + 0.94 * r)),
                        Vector((0, 0, 1)),
                        0.008,
                        DARK_LEAF,
                        0.0,
                        1.0,
                        1.0,
                    )
                if rng.random() < 0.05:
                    blade(
                        t,
                        Vector((p[0], p[1], p[2] + r)),
                        rng.uniform(0, 6),
                        0.11,
                        0.05,
                        LEAF.varied(rng, 0.2),
                    )


def bananas(t: Train, bed: Bed, rng: random.Random) -> None:
    """Hands of bananas in rows on straw and two smaller tiers on top of them, yellow with green stalks and dark tips."""
    yellows = [matte(*c) for c in ((212, 180, 66), (218, 178, 60), (208, 170, 58), (206, 178, 70))]

    def straw(x: float, y: float) -> float:
        """It lies higher in the middle, up to the hands of the top tier."""
        inside = min((bed.half * 0.56 - abs(x - bed.x)) / 0.2, (0.52 - abs(y)) / 0.16)
        level = bed.z - 0.07 + 0.19 * max(0.0, min(1.0, inside))
        return level + 0.03 * noise.noise(Vector((x * 3, y * 3, 4.0)))

    mound(t, bed, straw, matte(150, 124, 62), 0.18, 0.02, 3.0, 0.3, 0.1)
    tiers = ((1.0, 6, -0.05), (0.78, 4, 0.075), (0.58, 2, 0.2))
    for tier, (share, many, up) in enumerate(tiers):
        long = bed.half * share - 0.2
        rows = round(2 * long / 0.262)
        inner = tiers[tier + 1] if tier + 1 < len(tiers) else (0.0, 0, 0.0)
        for i in range(rows + 1):
            for k in range(many):
                x = long * (2 * i / rows - 1)
                y = 0.358 * (k - (many - 1) / 2)
                if abs(x) < bed.half * inner[0] - 0.45 and abs(y) < 0.179 * inner[1] - 0.15:
                    continue
                over = math.copysign(1.0, y) if tier == 1 and k in (0, many - 1) else 0.0
                y += 0.01 * over + (0.02 if tier == 2 else 0.0) * math.copysign(1.0, y)
                at = Vector((bed.x + x, y + rng.uniform(-0.012, 0.012), bed.z + up))
                turn = math.pi * (tier % 2) + rng.uniform(-0.17, 0.17)
                hand(t, at, turn, Vector((0, 0.42 * over, 1)).normalized(), yellows, rng)


def hand(
    t: Train, at: Vector, turn: float, out: Vector, paints: Sequence[Paint], rng: random.Random
) -> None:
    """A hand of bananas lying on its face: six fingers side by side arched up from one stalk, more tips under theirs."""
    level = out.rotation_difference(Vector((0, 0, 1))).inverted()
    ripe, big = rng.choice(paints), rng.uniform(1.36, 1.5)
    c, s = math.cos(turn), math.sin(turn)
    stalk, tip = matte(140, 142, 66), matte(72, 54, 34)
    n, up = 6, level @ Vector((0, 0, 1))
    curve = ((-0.125, 0.066, 0.5), (-0.07, 0.1, 0.9), (0.03, 0.098, 1.0), (0.1, 0.04, 0.72))

    def place(x: float, y: float, z: float) -> Vector:
        x, y = x * big, y * big
        return at + level @ Vector((x * c - y * s, x * s + y * c, z * big))

    def across(k: float, x: float) -> float:
        """The fingers lie closer together at their stalk than at their tips."""
        return (k - (n - 1) / 2) * 0.0405 * (0.86 + 0.95 * (x + 0.12))

    tones = [ripe.varied(rng, 0.08) for _ in range(n)]
    with t.soft():
        for k in range(n):
            for j, ((x0, z0, w0), (x1, z1, w1)) in enumerate(pairwise(curve)):
                y0, y1 = across(k, x0), across(k, x1)
                t.face(
                    [
                        place(x0, y0 - 0.02 * w0, z0),
                        place(x1, y1 - 0.02 * w1, z1),
                        place(x1, y1 + 0.02 * w1, z1),
                        place(x0, y0 + 0.02 * w0, z0),
                    ],
                    stalk.towards(tones[k], 0.55)
                    if j == 0
                    else tones[k].shaded((0.92, 0.94, 0.8)[j]),
                    up,
                )
        with t.fine():
            for k in range(n):
                finger(
                    t, place, lambda x, k=k: across(k, x), curve, 0.0215, tones[k], stalk, tip, up
                )
            for k in range(n - 1):
                low = ((0.05, 0.05, 1.0), (0.118, 0.012, 0.75))
                tone = tones[k].shaded(0.9)
                finger(t, place, lambda x, k=k: across(k + 0.5, x), low, 0.02, tone, tone, tip, up)
    with t.fine():
        crown = [place(-0.128, across(k, -0.128), 0.068) for k in (0.4, n / 2 - 0.5, n - 1.4)]
        t.pipe(crown, 0.024, stalk.shaded(0.8), 6, 0)


def finger(
    t: Train,
    place: Callable[[float, float, float], Vector],
    across: Callable[[float], float],
    curve: Sequence[tuple[float, float, float]],
    r: float,
    paint: Paint,
    foot: Paint,
    tip: Paint,
    up: Vector,
) -> None:
    """One banana of a hand along its curve, with the three flat sides that show and a dark tip."""
    rows = [
        [
            place(x, across(x) + r * w * math.cos(b), z + r * w * math.sin(b))
            for b in (0.0, 1.05, 2.09, math.pi)
        ]
        for x, z, w in curve
    ]
    for j, (here, there) in enumerate(pairwise(rows)):
        for i in range(3):
            tone = foot.towards(paint, 0.4) if j == 0 else paint
            t.face(
                [here[i], here[i + 1], there[i + 1], there[i]],
                tone.shaded((0.82, 1.08, 0.88)[i]),
                up,
            )
    x, z = curve[-1][:2]
    point = place(x + 0.02, across(x + 0.02), z - 0.012)
    for i in range(3):
        t.face([rows[-1][i], rows[-1][i + 1], point], tip, up)


def grapes(t: Train, bed: Bed, rng: random.Random) -> None:
    """Wooden tubs heaped with purple grapes and a few vine leaves."""
    purple = [
        matte(*c).as_("paint")
        for c in ((98, 50, 118), (120, 66, 142), (72, 36, 92), (108, 56, 128))
    ]
    under(t, bed, OAK.shaded(0.35), 0.25)
    for _, _, x, y in bed.spots(0.871, 0.9, 2):
        at = (x, y, bed.z - 0.2)
        tub(t, at, 0.42, 0.52, OAK.varied(rng, 0.08), rng)
        mouth = (x, y, at[2] + 0.44)
        rise = 0.24
        dome(t, mouth, 0.385, rise, purple, rng, 0.026, 16, 0.94, 1.05, 0.95, 0.5)
        with t.fine():
            for k in range(9):
                far = 0.33 * math.sqrt((k + 0.4) / 9)
                a = 2.4 * k + rng.uniform(-0.2, 0.2)
                top = mouth[2] + rise * (1 - (far / 0.385) ** 2)
                bunch(
                    t,
                    Vector((x + far * math.cos(a), y + far * math.sin(a), top + 0.006)),
                    rng.uniform(0, 6),
                    purple,
                    rng,
                )
            for _ in range(5):
                a, far = rng.uniform(0, 6), rng.uniform(0.1, 0.34)
                top = mouth[2] + 0.05 + rise * (1 - (far / 0.385) ** 2)
                vine_leaf(
                    t,
                    Vector((x + far * math.cos(a), y + far * math.sin(a), top)),
                    a,
                    rng.choice((LEAF, DARK_LEAF)).varied(rng, 0.15),
                    rng,
                )


def bunch(t: Train, at: Vector, turn: float, paints: Sequence[Paint], rng: random.Random) -> None:
    """A bunch of grapes lying on its side, broad at its stalk."""
    c, s = math.cos(turn), math.sin(turn)
    tone = rng.choice(paints)
    for k, (u, wide) in enumerate(((-0.05, 1), (-0.015, 1), (0.02, 1), (0.055, 1), (0.085, 0))):
        for j in range(-wide, wide + 1):
            v = j * 0.031 + (0.015 if k % 2 else 0)
            lift = 0.034 - 0.009 * abs(j) - 0.1 * abs(u)
            p = at + Vector((u * c - v * s, u * s + v * c, lift + rng.uniform(-0.005, 0.005)))
            grape(t, p, 0.019, tone.varied(rng, 0.2), rng.uniform(0, 2))
    a, b = at + Vector((-0.06 * c, -0.06 * s, 0.03)), at + Vector((-0.11 * c, -0.11 * s, 0.05))
    t.pipe([a, b], 0.004, matte(110, 124, 62), 4, 0)


def grape(t: Train, at: Vector, r: float, paint: Paint, turn: float) -> None:
    ring = [at + Vector((r * math.cos(a), r * math.sin(a), 0)) for a in spun(6, turn)]
    with t.soft():
        for p, q in pairwise([*ring, ring[0]]):
            t.face([p, q, at + Vector((0, 0, 1.05 * r))], paint, (p + q) / 2 - at)


def vine_leaf(t: Train, at: Vector, turn: float, paint: Paint, rng: random.Random) -> None:
    """A leaf of five points, creased along its veins."""
    r = rng.uniform(0.07, 0.095)
    tilt = Vector((math.cos(turn), math.sin(turn), 0)) * 0.35
    ring = []
    for k, a in enumerate(spun(10, turn)):
        far = r * (1.0 if k % 2 == 0 else 0.62)
        p = Vector((math.cos(a) * far, math.sin(a) * far, 0))
        ring.append(at + p - Vector((0, 0, p.dot(tilt))) + Vector((0, 0, 0.012 if k % 2 else 0.0)))
    for k, (p, q) in enumerate(pairwise([*ring, ring[0]])):
        t.face([p, q, at + Vector((0, 0, 0.014))], paint.shaded(1.0 if k % 2 else 0.86), (0, 0, 1))


def tub(
    t: Train, at: Sequence[float], r: float, high: float, wood: Paint, rng: random.Random, hoop: Paint = HOOP, staves: int = 16,
    foot: float = 0.88, hoops: Sequence[float] = (0.16, 0.7),
) -> None:  # fmt: skip
    """An open tub of staves, wider at its mouth, bound with two hoops."""
    x, y, z = at
    wide = lambda h: r * (foot + (1 - foot) * h / high)
    tones = [wood.varied(rng, 0.1) for _ in range(staves)]
    turn = rng.uniform(0, 1)
    with t.tinted(grain((0, 0, 1), 0.18, rng.uniform(0, 50))):
        lathe(t, at, [(0, wide(0)), (high, r)], lambda k, i: tones[i], staves, turn=turn)
        lathe(
            t,
            at,
            [(high, r), (high, r - 0.028), (high - 0.12, r - 0.03)],
            [wood.shaded(1.14), wood.shaded(0.7)],
            staves,
            turn=turn,
        )
    for h in hoops:
        a, b = h * high, h * high + 0.05
        with t.faint(wood.towards(hoop, 0.6), 0.5):
            lathe(
                t,
                at,
                [(a, wide(a)), (a, wide(a) + 0.006), (b, wide(b) + 0.006), (b, wide(b))],
                hoop,
                staves,
                turn=turn,
            )
    with t.fine():
        for h in hoops:
            for d in (-0.03, 0.03):
                a = turn + 0.7 + h * 3 + d / r
                p = Vector(
                    (
                        x + (wide(h * high) + 0.006) * math.cos(a),
                        y + (wide(h * high) + 0.006) * math.sin(a),
                        z + h * high + 0.025,
                    )
                )
                t.turned(
                    p,
                    p + Vector((math.cos(a), math.sin(a), 0)),
                    [(0, 0.009), (0.005, 0.006)],
                    hoop.shaded(0.8),
                    5,
                )


def in_sacks(
    t: Train, bed: Bed, rng: random.Random, cloth: Paint, inside: Sequence[Paint], words: Sequence[str], size: float, ink: Paint = INK,
    long: float = 1.5,
) -> None:  # fmt: skip
    """Rows of open sacks."""
    under(t, bed, cloth.shaded(0.35), 0.25)
    for i, j, x, y in bed.spots(0.778, 0.9, 2):
        at = (x + rng.uniform(-0.03, 0.03), y + rng.uniform(-0.02, 0.02), bed.z - 0.2)
        facing = math.pi / 2 if j else -math.pi / 2
        sack(t, at, 0.385, rng.uniform(0.66, 0.74), cloth.varied(rng, 0.08), rng, inside, size, 0.15, words[(i + j) % len(words)], ink,
             facing + rng.uniform(-0.25, 0.25), long=long)  # fmt: skip


def coffee(t: Train, bed: Bed, rng: random.Random) -> None:
    """Sacks of coffee beans, roasted dark."""
    beans = [
        matte(*c).as_("paint") for c in ((82, 48, 28), (104, 64, 38), (62, 36, 22), (90, 54, 32))
    ]
    in_sacks(
        t,
        bed,
        rng,
        matte(206, 176, 124),
        beans,
        ("SANTOS", "JAVA", "MOCHA"),
        0.018,
        matte(74, 50, 36),
    )


def soybeans(t: Train, bed: Bed, rng: random.Random) -> None:
    """Sacks of soybeans, yellow and green."""
    beans = [matte(*c) for c in ((214, 190, 98), (200, 178, 84), (226, 206, 122), (166, 168, 76))]
    in_sacks(
        t,
        bed,
        rng,
        matte(196, 172, 124),
        beans,
        ("SOYA", "SOYA BEANS"),
        0.016,
        matte(64, 90, 52),
        1.15,
    )


def potatoes(t: Train, bed: Bed, rng: random.Random) -> None:
    """A heap of potatoes between two rows of full sacks at its ends."""
    earth = [matte(*c) for c in ((204, 164, 104), (184, 142, 86), (220, 184, 126), (168, 126, 76))]
    middle = bed.part(0.15, 0.85)
    top = top_of(middle, 0.36, -0.06, 2.4, 6.0, 0.05)
    low = lambda x, y: top(x, y) - 0.03
    mound(t, middle, low, earth[0].shaded(0.87), 0.13, 0.05, 2.0, 0.42, 0.1, earth[1].shaded(0.7))
    with t.fine():
        for x, y in scattered(middle, 0.108, rng, 0.7):
            r = rng.uniform(0.045, 0.066)
            potato(t, Vector((x, y, top(x, y))), r, rng.choice(earth).varied(rng, 0.12), rng)
    for start in (0.0, 0.855):
        part = bed.part(start, start + 0.145)
        under(t, part, PALE_JUTE.shaded(0.35), 0.2)
        for _, _, x, y in part.spots(0.75, 0.65, 3):
            at = (x, y, bed.z - 0.16)
            high = rng.uniform(0.58, 0.66)
            sack(
                t,
                at,
                0.33,
                high,
                PALE_JUTE.varied(rng, 0.08),
                rng,
                [earth[1]],
                0.05,
                0.14,
                "",
                share=0.0,
            )
            with t.fine():
                for u, v in packed(0.235, 0.088, rng):
                    lift = (
                        at[2] + 0.945 * high + 0.14 * (1 - (math.hypot(u, v) / 0.28) ** 2) - 0.005
                    )
                    potato(
                        t,
                        Vector((x + u, y + v, lift)),
                        rng.uniform(0.045, 0.056),
                        rng.choice(earth).varied(rng, 0.12),
                        rng,
                    )


def potato(t: Train, at: Vector, r: float, paint: Paint, rng: random.Random) -> None:
    """One potato, longer than it is thick and a little crooked."""
    turn, seed = rng.uniform(0, 6), rng.uniform(0, 90)
    rows = [(-0.35, 0.94), (0.25, 0.97), (0.72, 0.62)]
    rings = []
    for h, w in rows:
        ring = []
        for a in spun(7):
            far = r * w * (1 + 0.22 * noise.noise(Vector((math.cos(a), math.sin(a), h + seed))))
            u, v = 1.28 * far * math.cos(a), 0.92 * far * math.sin(a)
            ring.append(
                at
                + Vector(
                    (
                        u * math.cos(turn) - v * math.sin(turn),
                        u * math.sin(turn) + v * math.cos(turn),
                        0.8 * r * h,
                    )
                )
            )
        rings.append(ring)
    with t.soft():
        skin(t, rings, paint, top=paint.shaded(1.06))


def maize(t: Train, bed: Bed, rng: random.Random) -> None:
    """Cobs of maize heaped, yellow with their green husks here and there."""
    gold = [matte(*c) for c in ((206, 173, 64), (196, 160, 54), (216, 187, 88), (201, 165, 68))]
    husks = [LEAF, matte(142, 170, 84), matte(204, 196, 130)]
    top = top_of(bed, 0.5, -0.06, 2.4, 9.0, 0.05)
    low = lambda x, y: top(x, y) - 0.03
    mound(t, bed, low, gold[1].shaded(0.84), 0.15, 0.05, 2.0, 0.36, 0.12, gold[1].shaded(0.72))
    with t.fine():
        for x, y in scattered(bed, 0.1, rng, 1.0):
            deep(
                t,
                Vector((x, y, top(x, y) - 0.004)),
                slope(top, x, y),
                gold[rng.randrange(4)].varied(rng, 0.12),
                rng,
            )
    for step, near_to in ((0.17, False), (0.165, True)):
        for x, y in scattered(bed, step, rng, 0.8):
            near = bed.wide - abs(y) < 0.16
            turn = rng.uniform(-0.4, 0.4) if near else rng.uniform(0, math.tau)
            out = slope(top, x, y)
            way = Vector((math.cos(turn), math.sin(turn), rng.uniform(-0.12, 0.2)))
            way = (way - out * way.dot(out) * 0.85).normalized()
            at = Vector((x, y, top(x, y) + (0.02 if near_to else 0.0)))
            with t.fine() if near_to else t.moved():
                cob(t, at, way, rng.choice(gold), husks, rng, near_to)


def deep(t: Train, at: Vector, out: Vector, paint: Paint, rng: random.Random) -> None:
    """What shows of a cob that lies under others: its back, a shade darker than theirs."""
    _, first, second = frame(out)
    a, long, wide = rng.uniform(0, math.tau), rng.uniform(0.1, 0.125), rng.uniform(0.028, 0.034)
    u, v = first * math.cos(a) + second * math.sin(a), second * math.cos(a) - first * math.sin(a)
    ridge = (at - u * 0.8 * long + out * 0.02, at + u * long)
    for s, tone in ((-1, 0.72), (1, 0.86)):
        t.face(
            [
                ridge[0],
                ridge[1],
                at + u * 0.3 * long + v * s * wide,
                at - u * long + v * s * 0.8 * wide,
            ],
            paint.shaded(tone),
            out,
        )


def cob(
    t: Train,
    at: Vector,
    way: Vector,
    paint: Paint,
    husks: Sequence[Paint],
    rng: random.Random,
    grains: bool,
) -> None:
    """A cob, its grains in rows, with or without the leaves it grew in."""
    long, r = rng.uniform(0.21, 0.27), rng.uniform(0.033, 0.04)
    _, first, second = frame(way)
    rings = []
    sides = 6 if grains else 5
    shape = (
        ((0.0, 0.75), (0.2, 1.02), (0.6, 0.96), (1.0, 0.2))
        if grains
        else ((0.0, 0.8), (0.5, 1.05), (1.0, 0.25))
    )
    for s, w in shape:
        rings.append(
            [
                at + way * (s - 0.5) * long + (first * math.cos(a) + second * math.sin(a)) * r * w
                for a in spun(sides)
            ]
        )
    tone = paint.varied(rng, 0.08)
    with t.soft():
        skin(
            t,
            rings,
            lambda k, i: tone.shaded(1.08 if (i + k) % 2 else 0.84) if grains else tone,
            tone.shaded(0.7),
            tone.shaded(0.8),
        )
    if rng.random() < 0.2:
        leaf = rng.choice(husks).varied(rng, 0.14)
        foot = at - way * 0.5 * long
        for a in (0.2, 1.7, 3.1, 4.6)[: rng.choice((2, 3))]:
            out = first * math.cos(a) + second * math.sin(a)
            side = way.cross(out) * 0.028
            middle, tip = (
                foot + way * 0.1 + out * r * 1.5,
                foot + way * rng.uniform(0.17, 0.24) + out * r * rng.uniform(1.6, 3.0),
            )
            root = foot - way * 0.03
            t.face([root - side * 0.4, middle - side, middle + side, root + side * 0.4], leaf, out)
            t.face([middle - side, tip, middle + side], leaf.shaded(1.1), out)


def sugar(t: Train, bed: Bed, rng: random.Random) -> None:
    """Bundles of sugar cane, green and yellow stalks tied up with their leaves on."""
    greens = [
        matte(*c)
        for c in ((156, 178, 78), (204, 200, 104), (126, 156, 64), (222, 212, 128), (170, 150, 84))
    ]
    leaves = [matte(*c) for c in ((110, 176, 64), (82, 146, 52), (150, 200, 84))]
    x0, x1 = bed.span
    back, front = x0 + 0.06, x1 - 0.72
    r = 0.235
    lift = bed.z + 0.02
    for row in range(3):
        count = 4 - row
        for k in range(count):
            y, z = (k - (count - 1) / 2) * 2.03 * r, lift + r + r * 1.72 * row
            shift = rng.uniform(-0.06, 0.06)
            cane(t, (back + shift, front + shift), y, z, r * 0.97, greens, leaves, rng)


def cane(
    t: Train,
    x: tuple[float, float],
    y: float,
    z: float,
    r: float,
    greens: Sequence[Paint],
    leaves: Sequence[Paint],
    rng: random.Random,
) -> None:
    """A bundle of cane: the stalks round its outside, jointed every foot, tied in three places."""
    stalks = 15
    tones = [rng.choice(greens).varied(rng, 0.12) for _ in range(stalks)]
    start = rng.uniform(0, 1)
    ties = [0.12, 0.5, 0.86]

    def ring(u: float, tight: float = 1.0) -> list[Vector]:
        out = []
        for i in range(stalks):
            for part, far in ((0.0, 0.86), (0.5, 1.0)):
                a = start + math.tau * (i + part) / stalks
                out.append(
                    Vector(
                        (u, y + r * far * tight * math.sin(-a), z + r * far * tight * math.cos(a))
                    )
                )
        return out

    cuts = [0.0, 0.1, 0.12, 0.14, 0.3, 0.48, 0.5, 0.52, 0.7, 0.84, 0.86, 0.88, 1.0]
    rows = [ring(x[0] + (x[1] - x[0]) * s, 0.95 if s in ties else 1.0) for s in cuts]
    with t.tinted(grain((1, 0, 0), 0.24, start * 40)):
        skin(t, [row[::-1] for row in rows], lambda k, i: tones[(2 * stalks - 1 - i) // 2 % stalks])
        t.face(rows[0], matte(214, 206, 150).shaded(0.6), (-1, 0, 0))
        t.face(rows[-1], greens[2].shaded(0.5), (1, 0, 0))
    with t.fine():
        for i in range(stalks):
            a = start + math.tau * (i + 0.5) / stalks
            out = Vector((0, -math.sin(a), math.cos(a)))
            aside = Vector((0, -math.cos(a), -math.sin(a))) * 0.032
            u = x[0] + rng.uniform(0.05, 0.3)
            while u < x[1] - 0.05:
                if all(abs(u - x[0] - (x[1] - x[0]) * s) > 0.05 for s in ties):
                    p = Vector((u, y, z)) + out * (r + 0.0015)
                    tone = tones[i].shaded(0.55)
                    t.face([p - aside * 0.8 - Vector((0.008, 0, 0)), p - Vector((0.008, 0, 0)) + out * 0.004, p + aside * 0.8 - Vector((0.008, 0, 0)),
                            p + aside * 0.8 + Vector((0.008, 0, 0)), p + Vector((0.008, 0, 0)) + out * 0.004,
                            p - aside * 0.8 + Vector((0.008, 0, 0))], tone, out)  # fmt: skip
                u += rng.uniform(0.24, 0.36)
            for far, end, way in ((0.82, x[0], -1), (0.45, x[0], -1)):
                b = a + (0.2 if far < 0.6 else 0)
                c = Vector((end + way * 0.02, y - r * far * math.sin(b), z + r * far * math.cos(b)))
                t.turned(
                    c - Vector((way * 0.05, 0, 0)),
                    c + Vector((way, 0, 0)),
                    [(0, 0.03), (0.05, 0.028)],
                    rng.choice(greens),
                    7,
                    caps=False,
                )
                t.face(
                    [c + Vector((0.0, 0.028 * math.cos(d), 0.028 * math.sin(d))) for d in spun(7)],
                    matte(240, 232, 184).varied(rng, 0.08),
                    (way, 0, 0),
                )
        for s in ties:
            u = x[0] + (x[1] - x[0]) * s
            loop = [
                Vector(
                    (u, y + (0.96 * r + 0.012) * math.cos(a), z + (0.96 * r + 0.012) * math.sin(a))
                )
                for a in spun(16)
            ]
            cord(t, loop, 0.014, ROPE.shaded(0.8), 5, True)
    for k in range(17):
        a, far = rng.uniform(0, math.tau), r * math.sqrt(rng.random()) * 0.9
        root = Vector((x[1] - 0.03, y + far * math.cos(a), z + far * math.sin(a)))
        long = rng.uniform(0.45, 0.72)
        spread = Vector(
            (
                1.0,
                0.55 * math.cos(a) + rng.uniform(-0.12, 0.12),
                0.5 * math.sin(a) + rng.uniform(0.0, 0.25),
            )
        )
        droop = rng.uniform(0.18, 0.5)
        line = [
            root + spread * long * s - Vector((0, 0, droop * long * s * s))
            for s in (0, 0.35, 0.7, 1.0)
        ]
        for q in line:
            q.x, q.y = min(q.x, 2.71), max(-1.12, min(1.12, q.y))
        wide = rng.uniform(0.022, 0.036)
        aside = spread.cross(Vector((0, 0, 1))).normalized() * wide
        tone = rng.choice(leaves).varied(rng, 0.12)
        with t.fine() if k % 3 == 2 else t.moved():
            t.face(
                [line[0] - aside * 0.5, line[1] - aside, line[1] + aside, line[0] + aside * 0.5],
                tone.shaded(0.9),
                (0, 0, 1),
            )
            t.face(
                [line[1] - aside, line[2] - aside * 0.7, line[2] + aside * 0.7, line[1] + aside],
                tone,
                (0, 0, 1),
            )
            t.face(
                [line[2] - aside * 0.7, line[3], line[2] + aside * 0.7], tone.shaded(1.1), (0, 0, 1)
            )


# Out of the ground


def shovel(
    t: Train, at: Sequence[float], lean: tuple[float, float] = (0.35, 0.1), long: float = 0.95
) -> None:
    """A shovel stuck in a heap, its ash handle up, with a cross-piece to hold it by."""
    foot = Vector(at)
    way = Vector((lean[0], lean[1], 1)).normalized()
    ash = matte(150, 106, 62)
    top = foot + way * long
    aside = way.cross(Vector((0, 1, 0))).normalized() if abs(way.y) < 0.9 else Vector((1, 0, 0))
    across = way.cross(aside).normalized()
    t.tube(foot + way * 0.1, top, 0.02, ash, 8)
    t.tube(top - across * 0.065, top + across * 0.065, 0.019, ash, 8)
    plate = [
        foot - way * 0.18 - across * 0.1,
        foot - way * 0.18 + across * 0.1,
        foot + way * 0.1 + across * 0.115,
        foot + way * 0.13,
        foot + way * 0.1 - across * 0.115,
    ]
    for lift, out in ((0.006, 1), (-0.006, -1)):
        t.face([p + aside * lift for p in plate], IRONWORK, aside * out)
    t.turned(foot + way * 0.08, top, [(0, 0.03), (0.24, 0.024)], IRONWORK, 8)


def salt(t: Train, bed: Bed, rng: random.Random) -> None:
    """White salt heaped up, half of it under a grey sheet."""
    white = [
        matte(*c) for c in ((236, 239, 243), (222, 227, 235), (244, 246, 248), (206, 214, 226))
    ]
    top = ridge(bed, 0.84, -0.06, 5.0, 0.07)
    heap = bed.part(0.3, 1.0)
    mound(t, heap, lambda x, y: top(x, y), white[0].shaded(0.95), 0.1, 0.045, 1.0, 0.09, 0.09)
    with t.fine():
        for x, y in scattered(heap, 0.1, rng):
            if rng.random() < 0.55:
                t.lump((x, y, top(x, y)), rng.uniform(0.018, 0.045), rng.choice(white), rng)
        for x, y in scattered(heap, 0.055, rng):
            bead(
                t,
                Vector((x, y, top(x, y) + 0.004)),
                slope(top, x, y),
                rng.uniform(0.007, 0.014),
                rng.choice(white),
                rng.uniform(0, 6),
            )
    first = bed.part(0.0, 0.38)
    x0, x1 = first.span
    sheet_over(t, (x0 + 0.05, x1), lambda x, y: top(x, min(bed.wide * 0.96, max(-bed.wide * 0.96, y))) + 0.05, bed.wide * 0.95, 0.12, matte(78, 86, 98),
               rng, 2, ends=(True, False))  # fmt: skip
    shovel(t, (1.05, 0.12, top(1.05, 0.12) + 0.1), (0.38, -0.12))


def sand(t: Train, bed: Bed, rng: random.Random) -> None:
    """Smooth sand heaped up."""
    tones = [
        matte(*c) for c in ((236, 214, 148), (226, 202, 134), (244, 224, 162), (206, 180, 116))
    ]
    top = ridge(bed, 0.86, -0.07, 7.0, 0.07)

    def poured(x: float, y: float) -> float:
        dug = min(1.0, 1.5 * math.exp(-(((x - 1.3) / 0.46) ** 2) - ((y + 0.42) / 0.4) ** 2))
        return top(x, y) - 0.32 * dug + 0.014 * math.sin(9 * x + 5 * math.sin(3 * y)) * (1 - dug)

    mound(t, bed, poured, tones[0], 0.085, 0.012, 1.0, 0.1, 0.3)
    with t.fine():
        for x, y in scattered(bed, 0.075, rng, 1.0):
            bead(
                t,
                Vector((x, y, poured(x, y) + 0.003)),
                slope(poured, x, y),
                rng.uniform(0.006, 0.013),
                rng.choice(tones),
                rng.uniform(0, 6),
                1.3,
                0.6,
            )
        for x, y in scattered(bed, 0.3, rng, 1.0):
            t.lump(
                (x, y, poured(x, y) + 0.004),
                rng.uniform(0.012, 0.028),
                matte(168, 150, 118).varied(rng, 0.2),
                rng,
            )
    shovel(t, (0.95, -0.1, poured(0.95, -0.1) + 0.1), (0.36, 0.14))


def clay(t: Train, bed: Bed, rng: random.Random) -> None:
    """Wet clay in big lumps with a spade stuck in it."""
    tones = [
        Paint(c, "paint") for c in ((190, 108, 68), (174, 94, 58), (204, 124, 82), (160, 84, 54))
    ]
    top = top_of(bed, 0.5, -0.08, 2.2, 2.0, 0.06)
    mound(t, bed, lambda x, y: top(x, y) - 0.05, tones[1].shaded(0.62), 0.16, 0.05, 4.0, 0.16)
    within = lambda x, y, r: (
        min(bed.x + bed.half - r, max(bed.x - bed.half + r, x)),
        min(bed.wide - r, max(-bed.wide + r, y)),
    )
    for x, y in scattered(bed, 0.235, rng, 0.7):
        r = rng.uniform(0.12, 0.2)
        x, y = within(x, y, 1.15 * r)
        clod(t, Vector((x, y, top(x, y) - 0.03)), r, rng.choice(tones).varied(rng, 0.1), rng)
    with t.fine():
        for x, y in scattered(bed, 0.12, rng):
            if rng.random() < 0.7:
                r = rng.uniform(0.025, 0.055)
                x, y = within(x, y, 1.4 * r)
                clod(t, Vector((x, y, top(x, y))), r, rng.choice(tones).varied(rng, 0.1), rng, 5)
    shovel(t, (-0.4, 0.1, top(-0.4, 0.1) + 0.12), (0.34, 0.1))


def clod(t: Train, at: Vector, r: float, paint: Paint, rng: random.Random, sides: int = 8) -> None:
    """A lump of clay as the spade cut it: smooth flat cuts where that went through, crooked where the lump broke off."""
    seed = rng.uniform(0, 90)
    cuts = []
    for up in (1.6, 0.5, 0.15):
        turn = rng.uniform(0, 6)
        cuts.append(
            (
                Vector((math.cos(turn), math.sin(turn), rng.uniform(0.3, 1.0) * up)).normalized(),
                rng.uniform(0.42, 0.68) * r,
            )
        )
    rings = []
    for h, w in ((-0.4, 1.0), (0.1, 1.06), (0.5, 0.94), (0.85, 0.62)):
        ring = []
        for a in spun(sides, seed):
            far = (
                r
                * w
                * (1 + 0.42 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, h + seed))))
            )
            p = Vector((far * math.cos(a) * 1.2, far * math.sin(a) * 0.95, r * h))
            for cut, reach in cuts:
                p -= cut * max(0.0, p.dot(cut) - reach)
            ring.append(at + p)
        rings.append(ring)
    skin(t, rings, lambda k, i: paint.shaded(0.94 + 0.05 * ((i + k) % 3)), top=paint.shaded(1.05))


def limestone(t: Train, bed: Bed, rng: random.Random) -> None:
    """Blocks of pale stone, broken as they came off the face."""
    tones = [
        matte(*c) for c in ((222, 218, 202), (204, 198, 180), (234, 231, 220), (188, 182, 166))
    ]
    rocks(t, bed, top_of(bed, 0.42, -0.06, seed=12), tones, (0.17, 0.42), rng, 0.76)


def wood_chips(t: Train, bed: Bed, rng: random.Random) -> None:
    """Pale wood chips heaped high."""
    tones = [
        matte(*c)
        for c in (
            (226, 190, 128),
            (206, 164, 102),
            (240, 210, 154),
            (190, 146, 86),
            (214, 176, 120),
        )
    ]
    top = top_of(bed, 0.72, -0.06, 2.0, 3.0, 0.05)
    mound(t, bed, top, tones[1].shaded(0.92), 0.12, 0.04, 1.0, 0.34, 0.09)
    with t.fine():
        for x, y in scattered(bed, 0.066, rng, 1.0):
            out = (
                slope(top, x, y) + Vector([rng.uniform(-0.45, 0.45) for _ in range(3)])
            ).normalized()
            chip(
                t,
                Vector((x, y, top(x, y) + rng.uniform(0.0, 0.02))),
                out,
                rng.uniform(0.024, 0.05),
                rng.choice(tones).varied(rng, 0.12),
                rng,
            )


def chip(t: Train, at: Vector, out: Vector, r: float, paint: Paint, rng: random.Random) -> None:
    """A flat chip lying any way up."""
    _, first, second = frame(out)
    a = rng.uniform(0, 6)
    u = (first * math.cos(a) + second * math.sin(a)) * r * rng.uniform(1.0, 1.6)
    v = out.cross(u).normalized() * r * rng.uniform(0.5, 0.8)
    lift = out * r * 0.28
    top = [
        at - u - v + lift,
        at + u - v * 0.7 + lift,
        at + u * 0.8 + v + lift,
        at - u * 0.9 + v * 0.8 + lift,
    ]
    t.face(top, paint, out)
    for p, q in pairwise([*top, top[0]]):
        t.face([p - lift * 1.6, q - lift * 1.6, q, p], paint.shaded(0.82), (p + q) / 2 - at)


LAND = {
    "flax": flax,
    "apples": apples,
    "dates": dates,
    "cocoa": cocoa,
    "oranges": oranges,
    "bananas": bananas,
    "grapes": grapes,
    "coffee": coffee,
    "soybeans": soybeans,
    "potatoes": potatoes,
    "maize": maize,
    "sugar": sugar,
    "salt": salt,
    "sand": sand,
    "clay": clay,
    "limestone": limestone,
    "wood_chips": wood_chips,
}
