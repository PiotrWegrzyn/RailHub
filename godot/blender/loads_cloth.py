"""What people wear and what that is made of, on its wagons: wool, cotton, silk, furs, hides, clothes and boots, and besides
them hops, wax and incense."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

from goods_kit import (
    BRASS,
    CRATE,
    INK,
    LEAF,
    LINEN,
    ROPE,
    WICKER,
    bale,
    basket,
    bead,
    between,
    blade,
    cord,
    crate,
    even_run,
    frame,
    lathe,
    line_on,
    nail,
    pyramid,
    sack,
    skin,
    slab,
    spun,
    strewn,
    top_of,
    twisted,
    under,
)
from loads_food import two_layers
from mathutils import Vector, noise
from train_kit import Paint, Train, patches
from wagon_kit import Bed
from wagon_loads import matte


def disc(at: Vector, way: Vector, r: float, n: int, start: float = 0.0) -> list[Vector]:
    """A circle across a way, anticlockwise seen from where it points."""
    _, first, second = frame(way)
    return [at + first * r * math.cos(a) + second * r * math.sin(a) for a in spun(n, start)]


# Fibres


def wool(t: Train, bed: Bed, rng: random.Random) -> None:
    """Fleeces, each rolled up with its locks outwards and tied with a twist of its own wool."""
    creams = [
        matte(*c) for c in ((238, 229, 206), (226, 214, 188), (244, 237, 220), (216, 202, 174))
    ]
    under(t, bed, creams[1].shaded(0.42), 0.2)
    for level, (start, end, rows, wide) in enumerate(((0.0, 1.0, 3, 1.0), (0.07, 0.93, 2, 0.7))):
        on = bed.part(start, end)
        for i, j, x, y in Bed(on.half, bed.wide * wide, on.z, on.floor, on.x).spots(
            0.74, 0.68, rows
        ):
            r = rng.uniform(0.335, 0.37)
            at = (
                x + rng.uniform(-0.02, 0.02),
                y * (1 - 0.03 * level),
                bed.z - 0.13 + 0.4 * level + rng.uniform(-0.02, 0.02),
            )
            fleece(t, at, r, creams[(i * 3 + j + level) % 4].varied(rng, 0.03), rng)


def fleece(t: Train, at: Sequence[float], r: float, paint: Paint, rng: random.Random) -> None:
    foot, seed, turn = Vector(at), rng.uniform(0, 90), rng.uniform(0, 3)

    def spot(way: Vector, out: float = 0.0) -> Vector:
        swell = 1 + 0.13 * noise.noise(way * 1.9 + Vector((seed, 0, 0)))
        return foot + Vector((way.x, way.y, 0.86 * way.z)) * (r * swell + out)

    def shell(sides: int, rows: int, out: float, tone: float) -> None:
        rings = []
        for k in range(rows + 1):
            b = math.radians(-24 + 106 * k / rows)
            ways = [
                Vector(
                    (
                        math.cos(b) * math.cos(turn + a),
                        math.cos(b) * math.sin(turn + a),
                        math.sin(b),
                    )
                )
                for a in spun(sides, 0.5 * math.tau / sides * (k % 2))
            ]
            rings.append([spot(way, out) for way in ways])
        skin(t, rings, paint.shaded(tone), top=paint.shaded(tone))

    with t.soft():
        shell(11, 4, -0.034, 1.13)
        with t.fine():
            shell(13, 5, -0.012, 0.92)
            locks, low = 48, math.sin(math.radians(-22))
            for k in range(locks):
                up = low + (1 - low) * (k + rng.uniform(0.2, 0.8)) / locks
                a, flat = 2.39996 * k + rng.uniform(-0.12, 0.12), math.sqrt(1 - up * up)
                way = Vector((flat * math.cos(a), flat * math.sin(a), up))
                lock(t, spot(way, -0.016), way, rng.uniform(0.078, 0.1), paint, rng)
    with t.fine():
        for k in range(130):
            up = low + (1 - low) * (k + rng.random()) / 130
            a, flat = 2.39996 * k + rng.uniform(-0.3, 0.3), math.sqrt(1 - up * up)
            curl(
                t,
                spot(Vector((flat * math.cos(a), flat * math.sin(a), up)), 0.024),
                foot,
                paint,
                rng,
            )
    with t.fine():
        lean = rng.uniform(-0.3, 0.3)
        across = Vector((math.cos(turn), math.sin(turn), 0))
        over = Vector((-across.y, across.x, 0)) * math.sin(lean) + Vector((0, 0, 1)) * math.cos(
            lean
        )
        band = [
            spot(across * math.cos(math.pi * k / 12) + over * math.sin(math.pi * k / 12), 0.022)
            for k in range(13)
        ]
        twisted(t, band, 0.026, paint.shaded(0.8), 0.14)


def curl(t: Train, root: Vector, middle: Vector, paint: Paint, rng: random.Random) -> None:
    """A wisp of wool that has come loose of a fleece about its `middle`."""
    out, first, second = frame(root - middle)
    a = rng.uniform(0, math.tau)
    along, aside = (
        first * math.cos(a) + second * math.sin(a),
        second * math.cos(a) - first * math.sin(a),
    )
    wide, bend = rng.uniform(0.007, 0.012), rng.choice((-1, 1)) * rng.uniform(0.012, 0.03)
    bow = root + along * rng.uniform(0.035, 0.055) + aside * bend + out * 0.016
    tip = root + along * rng.uniform(0.06, 0.1) - aside * bend + out * rng.uniform(-0.01, 0.014)
    tone = paint.shaded(rng.choice((0.8, 0.87, 0.95, 1.08)))
    t.face(
        [root - aside * wide, root + aside * wide, bow + aside * wide, bow - aside * wide],
        tone,
        out,
    )
    t.face([bow - aside * wide, bow + aside * wide, tip], tone, out)


def lock(t: Train, at: Vector, out: Vector, r: float, paint: Paint, rng: random.Random) -> None:
    """A lock of wool curled up on its fleece."""
    _, first, second = frame(out)
    aside = first * rng.uniform(-0.2, 0.2) + second * rng.uniform(-0.2, 0.2)
    tip = at + (out * 0.46 + aside) * r
    tone, turn = paint.varied(rng, 0.03), rng.uniform(0, 6)
    ring = [at + (first * math.cos(a) + second * math.sin(a)) * r for a in spun(6, turn)]
    for p, q in pairwise([*ring, ring[0]]):
        t.face([p, q, tip], tone, (p + q) / 2 - at + out * 0.4 * r)


def cotton(t: Train, bed: Bed, rng: random.Random) -> None:
    """Bales of cotton pressed in iron bands, white where it bursts out between them, jute over their ends."""
    white, iron, jute = matte(246, 244, 236), Paint((110, 92, 76), "iron"), matte(206, 186, 148)
    under(t, bed, jute.shaded(0.35), 0.24)
    for level, i, j, x, y, z, covered in two_layers(
        bed.up(-0.16), 1.27, 0.99, 2, 0.56, (0.13, 0.87)
    ):
        a, b = (x - 0.605, x + 0.605), (y - 0.455, y + 0.455)
        paint, ends = white.shaded(rng.uniform(0.95, 1.01)), jute.varied(rng, 0.07)
        bale(
            t,
            a,
            b,
            (z, z + 0.55),
            paint,
            rng,
            4,
            iron,
            0.036,
            iron=True,
            ends=ends,
        )
        side = 1 if j else -1
        for s in (-1, 1):
            rim = []
            for k in range(17):
                c, d = math.cos(math.tau * k / 16), math.sin(math.tau * k / 16)
                full = (abs(c) ** 5 + abs(d) ** 5) ** -0.2
                rim.append((0.472 * c * full, 0.291 * d * full, rng.uniform(0.035, 0.09)))
            for (v0, w0, u0), (v1, w1, u1) in pairwise(rim):
                near, up = x + s * 0.557, z + 0.275
                with t.faint(white, 0.45):
                    t.face(
                        [
                            (near, y + v0, up + w0),
                            (near, y + v1, up + w1),
                            (near - s * u1, y + v1, up + w1),
                            (near - s * u0, y + v0, up + w0),
                        ],
                        ends,
                        (0, v0 + v1, w0 + w1),
                    )
        with t.fine():
            if not covered or level:
                for _ in range(26):
                    u = rng.uniform(-0.48, 0.48)
                    if min(abs(u - tie) for tie in (-0.363, -0.121, 0.121, 0.363)) < 0.035:
                        continue
                    if rng.random() < 0.45 and abs(u) > 0.15:
                        tuft(
                            t,
                            Vector(
                                (x + u, side * abs(y) + side * 0.445, z + rng.uniform(0.09, 0.48))
                            ),
                            Vector((0, side, 0.2)),
                            rng.uniform(0.018, 0.038),
                            white,
                            rng,
                        )
                    else:
                        tuft(
                            t,
                            Vector((x + u, y + rng.uniform(-0.38, 0.38), z + 0.545)),
                            Vector((0, 0, 1)),
                            rng.uniform(0.018, 0.038),
                            white,
                            rng,
                        )
        if (i + level) % 2 == 0:
            word = rng.choice(("GEORGIA", "TEXAS", "MOBILE", "ALABAMA"))
            y1 = y + side * 0.4585
            t.face(
                [
                    (x - 0.108, y1, z + 0.13),
                    (x + 0.108, y1, z + 0.13),
                    (x + 0.108, y1, z + 0.42),
                    (x - 0.108, y1, z + 0.42),
                ],
                jute,
                (0, side, 0),
            )
            with t.fine():
                t.lettering(
                    word,
                    "left" if side > 0 else "right",
                    y1,
                    (x, z + 0.31),
                    0.045,
                    INK,
                    "slab",
                    0.19,
                    depth=0.002,
                    curves=2,
                )
                t.lettering(
                    str(rng.randrange(11, 98)),
                    "left" if side > 0 else "right",
                    y1,
                    (x, z + 0.2),
                    0.07,
                    INK,
                    "slab",
                    depth=0.002,
                    curves=2,
                )


def tuft(t: Train, at: Vector, out: Vector, r: float, paint: Paint, rng: random.Random) -> None:
    """A burst of cotton."""
    way = out.normalized()
    with t.soft():
        bead(
            t,
            at - way * 0.3 * r,
            way,
            r * 1.5,
            paint.shaded(rng.uniform(0.94, 1.0)),
            rng.uniform(0, 6),
            rng.uniform(1.0, 1.7),
            0.42,
        )


def silk(t: Train, bed: Bed, rng: random.Random) -> None:
    """Bolts of silk on their wooden cores, ivory with a few in colour, paper bands round some."""
    shades = [Paint(c, "paint") for c in ((246, 236, 212), (240, 226, 196), (236, 222, 194), (222, 158, 166), (246, 236, 212),
                                          (230, 198, 116), (158, 186, 212), (240, 228, 200))]  # fmt: skip
    r = 0.168
    under(t, bed, matte(120, 96, 70), 0.2)
    low = Bed(bed.half, bed.wide, bed.z - 0.17, bed.floor)
    for row, k, x, z in pyramid(low, r, 3):
        for s in (-1, 1):
            color = shades[(row * 3 + k * 5 + (s > 0) * 3) % len(shades)].varied(rng, 0.04)
            bolt(
                t,
                (x, s * 0.015, z),
                (x, s * rng.uniform(0.93, 0.975), z),
                r * rng.uniform(0.95, 0.995),
                color,
                rng,
            )


def bolt(
    t: Train, a: Sequence[float], b: Sequence[float], r: float, color: Paint, rng: random.Random
) -> None:
    """Cloth wound on a core from its inner end to its outer one."""
    foot, tip = Vector(a), Vector(b)
    way, first, second = frame(tip - foot)
    long = (tip - foot).length
    turn = rng.uniform(0.3, 1.9)
    at = lambda s, a_, far: foot + way * s + (first * math.cos(a_) + second * math.sin(a_)) * far
    with t.soft():
        skin(t, [[at(s, a_, r) for a_ in spun(12)] for s in (0.0, long)], color)
    t.face([at(long, a_, r) for a_ in spun(12)], color.shaded(0.9), way)
    with t.fine():
        for far, tone in ((0.8, 0.72), (0.6, 0.98), (0.42, 0.7)):
            ring = [at(long + 0.0015 + 0.001 * (1 - far), a_, r * far) for a_ in spun(12)]
            t.face(ring, color.shaded(tone), way)
        core = Paint((186, 142, 96), "matte")
        t.turned(
            tip - way * 0.01,
            tip + way * 0.03,
            [(0, 0.05), (0.04, 0.05), (0.038, 0.026), (0.012, 0.024)],
            core,
            9,
        )
        edge = [at(s, turn, r + 0.004) for s in (0.004, long - 0.002)]
        deep = [at(s, turn - 0.16, r) for s in (0.004, long - 0.002)]
        t.face(
            [edge[0], edge[1], deep[1], deep[0]], color.shaded(0.72), at(0, turn - 0.4, 1) - foot
        )
        back = [at(s, turn + 0.5, r + 0.001) for s in (0.004, long - 0.002)]
        t.face(
            [edge[0], edge[1], back[1], back[0]], color.shaded(1.03), at(0, turn + 0.25, 1) - foot
        )
        if rng.random() < 0.4:
            u = long * rng.uniform(0.5, 0.72)
            paper = rng.choice(
                (Paint((206, 172, 92), "metal"), matte(248, 242, 228), matte(148, 60, 66))
            )
            skin(
                t,
                [
                    [at(s, a_, far) for a_ in spun(12)]
                    for s, far in ((u, r), (u, r + 0.004), (u + 0.13, r + 0.004), (u + 0.13, r))
                ],
                paper,
            )


# Skins


PELTS = ((172, 98, 50), (98, 68, 48), (140, 126, 112), (156, 84, 44), (74, 54, 44), (184, 128, 80))
SPREAD = ((-0.5, 0.035), (-0.45, 0.085), (-0.385, 0.1), (-0.33, 0.075), (-0.275, 0.3), (-0.235, 0.34), (-0.19, 0.2), (-0.03, 0.185), (0.15, 0.205),
          (0.25, 0.34), (0.3, 0.36), (0.335, 0.17), (0.375, 0.05))  # fmt: skip
"""How wide a pelt lies spread out, from its nose to its tail, all four legs out."""


ROBES = (
    (172, 98, 50),
    (112, 104, 98),
    (196, 142, 92),
    (92, 64, 46),
    (160, 86, 42),
    (138, 128, 118),
    (190, 134, 84),
    (84, 60, 46),
)
"""Fox, wolf, lynx and beaver furs, as they lie side by side."""


def furs(t: Train, bed: Bed, rng: random.Random) -> None:
    """Thick furs laid across the wagon side by side, and pelts thrown over them with their brushes hanging out."""
    top = top_of(bed.up(-0.03), 0.34, 0.0, 2.6, 4.0, 0.03)
    step = 2 * bed.half / len(ROBES)
    for i, rgb in enumerate(ROBES):
        x = bed.x - bed.half + step * (i + 0.5)
        robe(t, bed, top, x, step * 0.6, matte(*rgb), rng, 0.012 + 0.03 * (i % 2))
    for n, (i, y) in enumerate(((0.62, -0.62), (2.6, -0.6), (3.55, 0.6), (4.5, -0.64), (6.4, -0.6), (1.5, 0.62), (7.3, 0.6))):  # fmt: skip
        out = 1 if y > 0 else -1
        x = bed.x - bed.half + step * (i + 0.5)
        turn = out * math.pi / 2 + rng.uniform(-0.25, 0.25)
        fur = matte(*PELTS[(5, 0, 2, 4, 3, 0, 2)[n]])
        pelt(t, bed, lambda x, y: top(x, y) + 0.1, x, y - out * 0.1, turn, rng.uniform(1.0, 1.12), rng.uniform(0.92, 1.05), fur, rng, 0.012)  # fmt: skip


def robe(t: Train, bed: Bed, top: Callable[[float, float], float], x: float, half: float, fur: Paint, rng: random.Random, lift: float) -> None:  # fmt: skip
    """A big fur spread from side to side, puffed up in its middle, darker down the back and shaggy at its edges."""
    seed = rng.uniform(0, 50)

    def spot(u: float, v: float, up: float = 0.0) -> Vector:
        ragged = 1 + 0.16 * noise.noise(Vector((v * 3.4, math.copysign(2.0, u) + seed, seed)))
        far = min(bed.x + bed.half - 0.01, max(bed.x - bed.half + 0.01, x + half * u * ragged))
        y = bed.wide * v
        puff = 0.1 * max(0.0, 1 - u * u) ** 0.6 * (1 - 0.4 * v**4)
        return Vector((far, y, top(far, y) + lift + puff + up))

    tone = lambda u: 0.7 + 0.42 * min(1.0, abs(u) * 1.2) ** 1.5
    hair = lambda p: tone((p.x - x) / half) * (1 + 0.16 * noise.noise(p * 6))
    us, vs = (-1.0, -0.82, -0.5, -0.17, 0.17, 0.5, 0.82, 1.0), [k / 7 for k in range(-7, 8)]
    with t.soft(), t.tinted(hair):
        for u0, u1 in pairwise(us):
            for v0, v1 in pairwise(vs):
                corners = [spot(u0, v0), spot(u1, v0), spot(u1, v1), spot(u0, v1)]
                t.face(corners, fur, (0, 0, 1))
    with t.fine():
        for k in range(560):
            u = rng.choice((-1, 1)) * rng.uniform(0.86, 1.0) if k % 4 == 0 else rng.uniform(-1, 1)
            v = rng.uniform(-1, 1)
            root, turn = spot(u, v, -0.004), rng.uniform(-0.5, 0.5) + 1.3 * u * abs(u)
            way = Vector((math.sin(turn), math.copysign(math.cos(turn), v), 0))
            thin = Vector((-way.y, way.x, 0)) * rng.uniform(0.007, 0.011)
            tip = root + way * rng.uniform(0.06, 0.1)
            tip.z = root.z + rng.uniform(-0.01, 0.022)
            shade = rng.choice((0.72, 0.86, 1.0, 1.16, 1.3))
            t.face([root - thin, root + thin, tip], fur.shaded(tone(u) * shade), (0, 0, 1))


def pelt(t: Train, bed: Bed, top: Callable[[float, float], float], x: float, y: float, turn: float, long: float, wide: float, fur: Paint, rng: random.Random,
         lift: float) -> None:  # fmt: skip
    """A pelt spread out over what lies under it, darker down its back, its tail bushy."""
    way, aside = (
        Vector((math.cos(turn), math.sin(turn), 0)),
        Vector((-math.sin(turn), math.cos(turn), 0)),
    )
    rim = bed.z + 0.045

    def lay(u: float, v: float, up: float) -> Vector:
        """A spot on the pelt: over the heap, and past the sides hanging down outside them."""
        p = Vector((x, y, 0)) + way * u * long + aside * v * wide
        p.x = min(bed.x + bed.half - 0.01, max(bed.x - bed.half + 0.01, p.x))
        far = abs(p.y)
        s = 1 if p.y > 0 else -1
        if far <= bed.wide:
            z = max(top(p.x, p.y), rim - 1.2 * (bed.wide - far)) + lift
            return Vector((p.x, p.y, z + up))
        if far <= bed.wide + 0.1:
            return Vector((p.x, p.y, rim + up))
        return Vector((p.x, s * (bed.wide + 0.115 + up), rim - (far - bed.wide - 0.1)))

    def tone(v: float, u: float) -> Paint:
        return fur.shaded(0.62 if abs(v) < 0.2 else 1.0 if abs(v) < 0.7 else 1.2)

    rows = [
        [
            lay(u, w * v, h)
            for v, h in ((-1.0, -0.004), (-0.55, 0.026), (0.0, 0.034), (0.55, 0.026), (1.0, -0.004))
        ]
        for u, w in SPREAD
    ]
    with t.soft():
        for (u, _), (here, there) in zip(SPREAD, pairwise(rows), strict=False):
            for k in range(4):
                t.face(
                    [here[k], there[k], there[k + 1], here[k + 1]],
                    tone((-0.8, -0.3, 0.3, 0.8)[k], u),
                    (0, 0, 1),
                )
        ends = fur.shaded(0.5) if rng.random() < 0.5 else matte(236, 226, 206)
        tail = [
            (0.36, 0.022),
            (0.42, 0.045),
            (0.52, 0.066),
            (0.63, 0.064),
            (0.72, 0.045),
            (0.78, 0.012),
        ]
        rings = []
        for u, r in tail:
            middle = lay(u, 0, r * 0.75)
            ahead = (lay(u + 0.03, 0, r * 0.75) - lay(u - 0.03, 0, r * 0.75)).normalized()
            rings.append(disc(middle, ahead, r, 7))
        skin(t, rings, [fur, fur.shaded(0.86), fur.shaded(0.94), ends, ends], top=ends)
    with t.fine():
        for _ in range(88):
            u = rng.uniform(-0.46, 0.34)
            w = next(
                w0 + (w1 - w0) * (u - u0) / (u1 - u0)
                for (u0, w0), (u1, w1) in pairwise(SPREAD)
                if u0 <= u <= u1
            )
            v = rng.uniform(-1.02, 1.02)
            base = lay(u, w * v, 0.03 * (1 - v * v) + 0.002)
            tip = lay(u + rng.uniform(0.03, 0.055), w * v * 1.05, 0.03 * (1 - v * v) + 0.014)
            thin = aside * 0.0055
            t.face(
                [base - thin, base + thin, tip],
                tone(v, u).shaded(rng.choice((0.76, 0.9, 1.12, 1.26))),
                (0, 0, 1),
            )
        for s in (-1, 1):
            ear = lay(-0.4, s * 0.075, 0.03)
            t.face(
                [
                    ear - way * 0.02,
                    ear + way * 0.022,
                    ear + aside * s * 0.012 + Vector((0, 0, 0.045)),
                ],
                fur.shaded(0.55),
                way * -1,
            )
            t.face(
                [
                    ear - way * 0.02,
                    ear + way * 0.022,
                    ear + aside * s * 0.012 + Vector((0, 0, 0.045)),
                ],
                fur.shaded(0.7),
                way,
            )


def leather(t: Train, bed: Bed, rng: random.Random) -> None:
    """Tanned hides rolled and tied with cord, over a stack of flat ones."""
    tans = [
        Paint(c, "paint") for c in ((160, 100, 56), (138, 82, 44), (182, 122, 72), (122, 72, 40))
    ]
    under(t, bed, tans[3].shaded(0.4), 0.2)
    for k in range(3):
        hide_sheet(t, bed, bed.z - 0.09 + 0.045 * k, tans[k % 4], rng, 0.03 * k)
    r = 0.205
    low = Bed(bed.half - 0.05, bed.wide, bed.z + 0.03, bed.floor)
    for row, k, x, z in pyramid(low, r, 3):
        paint = tans[(row + k * 3) % 4].varied(rng, 0.08)
        far = rng.uniform(0.86, 0.97)
        rolled_hide(
            t, x, z, (-far, rng.uniform(0.86, 0.97)), r * rng.uniform(0.93, 0.99), paint, rng
        )


def hide_sheet(
    t: Train, bed: Bed, z: float, paint: Paint, rng: random.Random, inset: float
) -> None:
    """A layer of flat hides, its edge wavy."""
    seed = rng.uniform(0, 50)
    n = 26
    for a, b in pairwise(
        [bed.x - bed.half + inset + 2 * (bed.half - inset) * i / n for i in range(n + 1)]
    ):
        for s in (-1, 1):
            far = [
                bed.wide - inset - 0.05 * abs(noise.noise(Vector((x * 1.8, seed, s))))
                for x in (a, b)
            ]
            lift = [z + 0.022 * noise.noise(Vector((x * 2.6, seed + 9, s))) for x in (a, b)]
            t.face(
                [(a, 0, z), (b, 0, z), (b, s * far[1], lift[1]), (a, s * far[0], lift[0])],
                paint,
                (0, 0, 1),
            )
            t.face(
                [
                    (a, s * far[0], lift[0]),
                    (b, s * far[1], lift[1]),
                    (b, s * far[1], lift[1] - 0.016),
                    (a, s * far[0], lift[0] - 0.016),
                ],
                paint.shaded(1.3),
                (0, s, 0),
            )


def rolled_hide(
    t: Train, x: float, z: float, y: tuple[float, float], r: float, paint: Paint, rng: random.Random
) -> None:
    """A hide rolled up across the wagon: its suede side pale in the coils at both ends, two cords round it."""
    start = rng.uniform(0, 6)
    pale = paint.towards(matte(214, 170, 120), 0.5)
    sides = 14

    def at(a: float, far: float, v: float) -> Vector:
        return Vector((x + far * math.cos(a), v, z + far * math.sin(a)))

    waist = [(y[0], 1.0), (y[0] * 0.5 + 0.0, 0.95), (0.0, 1.0), (y[1] * 0.5, 0.95), (y[1], 1.0)]
    with t.tinted(patches(0.2, 0.14, start)):
        skin(t, [[at(a, r * w, v) for a in spun(sides)][::-1] for v, w in waist], paint)
    for v, s in ((y[0], -1), (y[1], 1)):
        t.face([at(a, r, v) for a in spun(sides)], paint.shaded(0.42), (0, s, 0))
        with t.fine():
            turns, steps = 2.6, 26
            line = [
                (start + math.tau * turns * k / steps, r * (0.985 - 0.72 * k / steps))
                for k in range(steps + 1)
            ]
            for (a0, r0), (a1, r1) in pairwise(line):
                t.face(
                    [
                        at(a0, r0, v + s * 0.003),
                        at(a1, r1, v + s * 0.003),
                        at(a1, r1 - 0.026, v + s * 0.003),
                        at(a0, r0 - 0.026, v + s * 0.003),
                    ],
                    pale,
                    (0, s, 0),
                )
    with t.fine():
        flap = [at(start, r * 0.99 + 0.006, v) for v in (y[0] + 0.01, y[1] - 0.01)]
        tail = [at(start + 0.5, r * 0.97, v) for v in (y[0] + 0.01, y[1] - 0.01)]
        inner = [at(start - 0.05, r * 0.97, v) for v in (y[0] + 0.01, y[1] - 0.01)]
        t.face(
            [flap[0], flap[1], tail[1], tail[0]],
            paint.shaded(1.06),
            at(start + 0.25, 1, 0) - Vector((x, 0, z)),
        )
        t.face(
            [flap[0], flap[1], inner[1], inner[0]], pale, at(start - 1.2, 1, 0) - Vector((x, 0, z))
        )
        for v in (y[0] * 0.5, y[1] * 0.5):
            for d in (-0.012, 0.012):
                cord(t, [at(a, r * 0.95 + 0.011, v + d) for a in spun(11)], 0.0095, ROPE, 4, True)


# Clothes and boots


def clothes(t: Train, bed: Bed, rng: random.Random) -> None:
    """Shirts, frocks and jackets folded and stacked in open boxes, pink and blue and white."""
    cloth = [
        matte(*c)
        for c in (
            (206, 104, 156),
            (232, 224, 212),
            (84, 116, 172),
            (222, 140, 176),
            (184, 58, 64),
            (228, 190, 202),
            (92, 82, 104),
        )
    ]
    under(t, bed, CRATE.shaded(0.35), 0.2)
    for i, j, x, y in bed.spots(0.86, 0.98, 2):
        a, b = (x - 0.42, x + 0.42), (y - 0.47, y + 0.47)
        z = bed.z - 0.12
        crate(t, a, b, (z, z + 0.24), CRATE.varied(rng, 0.08), rng, 2, inside=CRATE.shaded(0.5))
        for u in (-1, 1):
            for v in (-1, 1):
                layers = rng.choice((4, 5, 5, 6, 7))
                start = rng.randrange(7)
                level = z + 0.1
                for k in range(layers):
                    paint = cloth[(start + 2 * k + k // 3) % 7].varied(rng, 0.06)
                    high = rng.uniform(0.055, 0.075)
                    at = (
                        x + u * 0.202 + rng.uniform(-0.012, 0.012),
                        y + v * 0.226 + rng.uniform(-0.012, 0.012),
                        level,
                    )
                    folded(
                        t,
                        at,
                        0.385,
                        0.43,
                        high,
                        paint,
                        v,
                        (i * 3 + j * 5 + (u > 0) * 2 + (v > 0) * 4) % 7 if k == layers - 1 else -1,
                        rng,
                    )
                    level += high - 0.004


def folded(
    t: Train,
    at: Sequence[float],
    long: float,
    wide: float,
    high: float,
    paint: Paint,
    side: int,
    kind: int,
    rng: random.Random,
) -> None:
    """A piece of clothing folded flat, its fold rounded towards the wagon's side. The uppermost of a stack, of some `kind`,
    shows what it is: a shirt, a frock with lace, a jacket with its lapels, a striped shirt or a waistcoat."""
    x, y, z = at
    section = [
        (-0.5, 0.0),
        (0.47, 0.0),
        (0.5, 0.28),
        (0.5, 0.72),
        (0.46, 1.0),
        (-0.47, 1.0),
        (-0.5, 0.8),
    ]
    rings = []
    for u, small in ((-0.5, 0.97), (0.5, 0.97)):
        rings.append(
            [Vector((x + u * long, y + side * v * wide * small, z + w * high)) for v, w in section]
        )
    if side > 0:
        rings = [ring[::-1] for ring in rings]
    ends = paint.shaded(0.84)
    with t.soft():
        skin(t, rings, paint)
    t.face(rings[0], ends, (-1, 0, 0))
    t.face(rings[1], ends, (1, 0, 0))
    level = z + high + 0.0015
    place = lambda u, v: (x + side * u, y + side * v)

    def cut(spots: Sequence[tuple[float, float]], up: float, thick: float, tone: Paint) -> None:
        t.sheet("top", [place(u, v) for u, v in spots], (level + up, level + up + thick), tone)

    def button(u: float, v: float, tone: Paint, r: float = 0.009) -> None:
        p = Vector((*place(u, v), level + 0.004))
        t.turned(p, p + Vector((0, 0, 1)), [(0, r), (0.004, 0.8 * r)], tone, 6)

    with t.fine():
        dark = paint.shaded(0.62)
        for s in (-1, 1):
            for w in (0.36, 0.66):
                line_on(
                    t,
                    "front",
                    (y - 0.47 * wide, y + 0.47 * wide),
                    (z + w * high - 0.0022, z + w * high + 0.0022),
                    x + s * (0.5 * long + 0.0012),
                    s,
                    dark,
                )
        line_on(
            t,
            "side",
            (x - 0.49 * long, x + 0.49 * long),
            (z + 0.5 * high - 0.002, z + 0.5 * high + 0.002),
            y + side * (0.486 * wide + 0.0015),
            side,
            dark,
        )
        if kind < 0:
            return
        pale = paint.towards(LINEN, 0.6)
        if kind in (0, 3, 5):
            if kind == 3:
                for k in range(9):
                    u = -0.168 + 0.042 * k
                    if abs(u) > 0.02:
                        cut(
                            [
                                (u - 0.006, -0.19),
                                (u + 0.006, -0.19),
                                (u + 0.006, 0.19),
                                (u - 0.006, 0.19),
                            ],
                            -0.001,
                            0.0016,
                            paint.shaded(0.64),
                        )
            for s in (-1, 1):
                cut(
                    [
                        (0.0, -0.13),
                        (s * 0.05, -0.085),
                        (s * 0.115, -0.14),
                        (s * 0.1, -0.185),
                        (s * 0.03, -0.18),
                    ],
                    0.004,
                    0.012,
                    pale,
                )
                if kind == 5:
                    cut(
                        [(s * 0.18, -0.16), (s * 0.18, -0.06), (s * 0.05, 0.12), (s * 0.02, 0.05)],
                        0.0,
                        0.01,
                        paint.shaded(1.1),
                    )
                    cut(
                        [(s * 0.05, 0.12), (s * 0.02, 0.05), (s * 0.004, 0.07), (s * 0.03, 0.15)],
                        0.0,
                        0.013,
                        pale,
                    )
            cut([(-0.035, -0.18), (0.035, -0.18), (0.0, -0.13)], 0.0, 0.004, paint.shaded(0.5))
            cut(
                [(-0.014, -0.13), (0.014, -0.13), (0.014, 0.19), (-0.014, 0.19)],
                -0.001,
                0.005,
                paint.shaded(1.1),
            )
            for k in range(5):
                button(0.0, -0.09 + 0.062 * k, matte(250, 246, 236))
        elif kind in (1, 6):
            lapel = paint.shaded(0.7)
            cut([(-0.075, -0.19), (0.075, -0.19), (0.0, -0.02)], 0.0, 0.004, matte(240, 236, 226))
            cut(
                [(-0.012, -0.17), (0.012, -0.17), (0.018, -0.07), (0.0, -0.045), (-0.018, -0.07)],
                0.004,
                0.006,
                matte(150, 40, 48) if kind == 1 else matte(44, 52, 84),
            )
            for s in (-1, 1):
                cut(
                    [
                        (s * 0.06, -0.195),
                        (s * 0.12, -0.17),
                        (s * 0.135, -0.12),
                        (s * 0.1, -0.11),
                        (s * 0.11, -0.09),
                        (0.0, 0.0),
                        (s * 0.03, -0.09),
                    ],
                    0.004,
                    0.008,
                    lapel,
                )
                cut(
                    [(s * 0.165, 0.09), (s * 0.075, 0.1), (s * 0.075, 0.125), (s * 0.165, 0.115)],
                    0.0,
                    0.006,
                    lapel,
                )
            cut(
                [(-0.002, 0.0), (0.002, 0.0), (0.004, 0.19), (0.0, 0.19)],
                0.0,
                0.002,
                paint.shaded(0.5),
            )
            for k in range(3):
                for s in (-1, 1) if kind == 6 else (1,):
                    button(s * 0.032, 0.03 + 0.055 * k, BRASS, 0.011)
        else:
            lace = matte(248, 244, 236)
            n = 10
            for v in (0.17, -0.175):
                for k in range(n):
                    u = -0.178 + 0.356 * (k + 0.5) / n
                    p = Vector((*place(u, v), level + 0.001))
                    t.face(
                        [p + Vector((0.02 * math.cos(a), 0.017 * math.sin(a), 0)) for a in spun(7)],
                        lace,
                        (0, 0, 1),
                    )
            cut(
                [(-0.19, -0.03), (0.19, -0.03), (0.19, 0.012), (-0.19, 0.012)],
                0.0,
                0.004,
                paint.shaded(0.68),
            )
            for s in (-1, 1):
                cut(
                    [(0.0, -0.01), (s * 0.05, -0.045), (s * 0.06, 0.02)],
                    0.004,
                    0.008,
                    paint.shaded(0.8),
                )
                cut(
                    [(0.0, -0.005), (s * 0.05, 0.075), (s * 0.026, 0.085)],
                    0.003,
                    0.004,
                    paint.shaded(0.74),
                )
                cut(
                    [(s * 0.1, 0.03), (s * 0.106, 0.03), (s * 0.112, 0.155), (s * 0.106, 0.155)],
                    -0.001,
                    0.002,
                    paint.shaded(0.72),
                )


def shoes(t: Train, bed: Bed, rng: random.Random) -> None:
    """Boxes of shoes with their lids on, and pairs of boots stood along the top of them."""
    papers = [matte(*c) for c in ((230, 210, 170), (210, 180, 134), (218, 176, 154))]
    hides = [
        Paint(c, "gloss") for c in ((142, 82, 48), (104, 62, 42), (176, 110, 62), (52, 42, 40))
    ]
    under(t, bed, papers[1].shaded(0.4), 0.2)
    long, wide, high = 0.4, 0.29, 0.165
    for level, (share, rows) in enumerate(((0.0, 7), (0.0, 7), (0.035, 5), (0.07, 3))):
        on = bed.part(share, 1 - share)
        half = 0.291 * rows / 2
        for i, j, x, y in Bed(on.half, half, on.z, on.floor, on.x).spots(0.405, 0.291, rows):
            z = bed.z - 0.2 + high * level
            if (
                level < 3
                and 0 < j < rows - 1
                and share < (i + 0.5) / 13 < 1 - share
                and level < (3 if 2 <= j <= rows - 3 else 2)
                and 0 < i < 12
            ):
                continue
            paint = papers[(i * 2 + j + level) % 3].varied(rng, 0.07)
            a, b = (
                (x - long / 2 + 0.004, x + long / 2 - 0.004),
                (y - wide / 2 + 0.004, y + wide / 2 - 0.004),
            )
            t.box(
                (a[0] + 0.004, a[1] - 0.004),
                (b[0] + 0.004, b[1] - 0.004),
                (z, z + high - 0.05),
                paint,
            )
            t.box(a, b, (z + high - 0.055, z + high - 0.004), paint.shaded(0.8))
            if j in (0, rows - 1) and (i + level) % 2 == 0:
                s = 1 if j else -1
                edge = b[1] - 0.004 if j else b[0] + 0.004
                with t.fine():
                    line_on(
                        t,
                        "side",
                        (x - 0.075, x + 0.075),
                        (z + 0.022, z + 0.092),
                        edge + s * 0.0015,
                        s,
                        matte(250, 246, 234),
                    )
                    t.lettering(
                        rng.choice(("BOOTS", "SHOES")),
                        "left" if j else "right",
                        edge + s * 0.0015,
                        (x, z + 0.066),
                        0.026,
                        INK,
                        "slab",
                        depth=0.0012,
                        curves=1,
                    )
                    line_on(
                        t,
                        "side",
                        (x - 0.05, x + 0.05),
                        (z + 0.036, z + 0.041),
                        edge + s * 0.003,
                        s,
                        INK,
                    )
    top = bed.z - 0.2 + 4 * high
    ridge = bed.part(0.09, 0.91)
    for i, j, x, y in Bed(ridge.half, 0.42, ridge.z, ridge.floor, ridge.x).spots(0.42, 0.42, 2):
        if rng.random() < 0.12:
            continue
        paint = hides[(i + 2 * j) % 4]
        out = -1 if j == 0 else 1
        with t.moved(x, y, top - 0.004, out * 90 + rng.uniform(-22, 22)):
            for s in (-1, 1):
                boot(
                    t,
                    (rng.uniform(-0.015, 0.015), s * 0.058, 0.0),
                    paint,
                    rng,
                    s,
                    0.24 + 0.09 * ((i + j) % 2),
                )


def boot(
    t: Train, at: Sequence[float], paint: Paint, rng: random.Random, side: int, high: float
) -> None:
    """A laced boot, its toe forward along x."""
    x, y, z = at
    sole = matte(52, 36, 30)

    def ring(h: float, back: float, front: float, wide: float) -> list[Vector]:
        middle, half = (back + front) / 2, (front - back) / 2
        out = []
        for a in spun(10):
            c, s = math.cos(a), math.sin(a)
            narrow = 1.0 - 0.18 * max(0.0, -c)
            out.append(
                Vector((x + middle + half * c, y + wide * s * narrow + side * 0.008 * c, z + h))
            )
        return out

    with t.soft():
        skin(t, [ring(0.028, -0.066, 0.176, 0.042), ring(0.06, -0.068, 0.168, 0.044), ring(0.088, -0.066, 0.12, 0.041), ring(0.115, -0.064, 0.05, 0.038),
                 ring(0.16, -0.06, 0.036, 0.037), ring(high, -0.066, 0.05, 0.045)], [paint.shaded(0.9), paint.shaded(1.12), paint, paint, paint], top=paint.shaded(0.3))  # fmt: skip
    skin(
        t,
        [ring(0.0, 0.0, 0.182, 0.042), ring(0.026, -0.068, 0.184, 0.046)],
        sole,
        top=sole.shaded(1.3),
    )
    with t.fine():
        t.box(
            (x - 0.066, x - 0.01), (y - 0.032, y + 0.032), (z, z + 0.022), sole.shaded(0.8), 0.002
        )
        skin(
            t,
            [ring(high - 0.022, -0.069, 0.053, 0.048), ring(high, -0.069, 0.054, 0.049)],
            paint.shaded(1.4),
        )
        loop = [
            Vector((x - 0.066, y, z + high - 0.012)),
            Vector((x - 0.082, y, z + high + 0.012)),
            Vector((x - 0.062, y, z + high + 0.02)),
        ]
        t.pipe(loop, 0.004, matte(214, 190, 150), 4, 0.0)
        for k in range(6):
            h = 0.105 + (high - 0.13) * k / 5
            front = 0.075 if h < 0.112 else 0.042 + 0.014 * (h - 0.115) / (high - 0.115)
            for s in (-1, 1):
                a, b = (
                    Vector((x + front - 0.012, y + s * 0.022, z + h)),
                    Vector((x + front - 0.012, y - s * 0.022, z + h + 0.02)),
                )
                t.pipe(
                    [a, (a + b) / 2 + Vector((0.013, 0, 0)), b],
                    0.0028,
                    matte(226, 206, 168),
                    3,
                    0.0,
                )


# Hops, wax and incense


def hops(t: Train, bed: Bed, rng: random.Random) -> None:
    """Long pockets of dried hops, their growers' names on them, and baskets of the green cones."""
    green = [matte(*c) for c in ((150, 192, 84), (126, 172, 66), (176, 212, 108))]
    under(t, bed, matte(92, 84, 56), 0.22)
    back = bed.part(0.0, 0.52)
    r = 0.33
    for row, k, x, z in pyramid(Bed(back.half, back.wide, bed.z - 0.2, back.floor, back.x), r, 2):
        pocket(
            t,
            x,
            z,
            rng.uniform(0.95, 0.99),
            r * 0.985,
            matte(206, 190, 136).varied(rng, 0.05),
            matte(112, 156, 66),
            rng,
            (row + k) % 3,
        )
    for _, _, x, y in bed.part(0.535, 1.0).spots(0.8, 0.98, 2):
        wide, high = 0.395, 0.42
        at = (x, y, bed.z - 0.14)
        basket(t, at, wide, high, WICKER.varied(rng, 0.08), rng, True, 6)
        cones(t, (x, y, at[2] + high - 0.05), wide - 0.03, 0.17, green, rng)


def pocket(
    t: Train,
    x: float,
    z: float,
    far: float,
    r: float,
    cloth: Paint,
    band: Paint,
    rng: random.Random,
    word: int,
) -> None:
    """A sack two metres long, stamped down tight, its ends gathered into ears."""
    seed = rng.uniform(0, 50)
    cuts = [
        (-1.0, 0.62),
        (-0.96, 0.84),
        (-0.84, 0.97),
        (-0.3, 1.0),
        (0.3, 1.0),
        (0.84, 0.97),
        (0.96, 0.84),
        (1.0, 0.62),
    ]
    rings = []
    for v, w in cuts:
        ring = []
        for a in spun(16):
            by = (
                r
                * w
                * (
                    1
                    + 0.035
                    * noise.noise(Vector((v * 3 + seed, math.cos(a) * 1.4, math.sin(a) * 1.4)))
                )
            )
            ring.append(Vector((x + by * math.cos(a), v * far, z + by * math.sin(a))))
        rings.append(ring[::-1])
    with t.tinted(patches(0.14, 0.12, seed)):
        skin(t, rings, [cloth] * 3 + [band] + [cloth] * 3, cloth.shaded(0.86), cloth.shaded(0.86))
    with t.fine():
        for s in (-1, 1):
            for a in (0.8, 2.34):
                p = Vector((x + 0.72 * r * math.cos(a), s * far, z + 0.72 * r * math.sin(a)))
                out = Vector((math.cos(a) * 0.5, s * 0.6, math.sin(a) * 0.6)).normalized()
                t.turned(
                    p - out * 0.04,
                    p + out,
                    [(0, 0.045), (0.06, 0.035), (0.075, 0.018), (0.085, 0.022), (0.13, 0.04)],
                    cloth.shaded(0.92),
                    7,
                )
                t.turned(p + out * 0.03, p + out, [(0, 0.024), (0.014, 0.024)], ROPE.shaded(0.7), 7)
            line = [
                Vector((x + 0.63 * r * u, s * (far + 0.004), z + 0.02 * math.sin(9 * u)))
                for u in (-1, -0.5, 0, 0.5, 1)
            ]
            cord(t, line, 0.006, ROPE.shaded(0.7), 3)
        for v in (-0.62, 0.62):
            for a0, a1 in pairwise([math.radians(20 + 14 * k) for k in range(11)]):
                p, q = (
                    Vector((x + (r + 0.003) * math.cos(a), v * far, z + (r + 0.003) * math.sin(a)))
                    for a in (a0, a1)
                )
                t.face(
                    [
                        p + Vector((0, 0.004, 0)),
                        q + Vector((0, 0.004, 0)),
                        q - Vector((0, 0.004, 0)),
                        p - Vector((0, 0.004, 0)),
                    ],
                    cloth.shaded(0.66),
                    p + q - Vector((2 * x, 2 * v * far, 2 * z)),
                )
        words = (("KENT", "1856"), ("SAAZ", "1856"), ("SUSSEX", "1856"))[word]
        for s in (-1, 1):
            t.lettering(
                words[0],
                "left" if s > 0 else "right",
                s * (far + 0.002),
                (x, z + 0.05),
                0.085,
                INK,
                "slab",
                0.3,
                depth=0.002,
                curves=2,
            )
            t.lettering(
                words[1],
                "left" if s > 0 else "right",
                s * (far + 0.002),
                (x, z - 0.1),
                0.06,
                INK,
                "slab",
                depth=0.002,
                curves=2,
            )


def cones(
    t: Train,
    at: Sequence[float],
    reach: float,
    rise: float,
    greens: Sequence[Paint],
    rng: random.Random,
) -> None:
    """Hop cones heaped in a basket, their scales standing off them, a leaf here and there."""
    x, y, z = at
    level = lambda far: rise * max(0.0, 1 - (far / reach) ** 2)
    sides = 12
    profile = [(level(reach * s) - 0.012, reach * s) for s in (1.0, 0.75, 0.42)] + [
        (rise - 0.012, 0.0)
    ]
    tones = [
        [rng.choice(greens).varied(rng, 0.2).shaded(0.82) for _ in range(sides)] for _ in profile
    ]
    lathe(t, at, profile, lambda k, i: tones[k][i], sides)
    with t.fine():
        lathe(t, at, [(h + 0.004, far) for h, far in profile], greens[1].shaded(0.7), sides)
        with t.soft():
            for far, a in strewn(92, reach * 0.96, rng):
                p = Vector((x + far * math.cos(a), y + far * math.sin(a), z + level(far) + 0.008))
                b, tilt = rng.uniform(0, math.tau), rng.uniform(0.0, 0.6)
                way = Vector(
                    (math.cos(b) * math.cos(tilt), math.sin(b) * math.cos(tilt), math.sin(tilt))
                )
                paint = rng.choice(greens).varied(rng, 0.14)
                big = rng.uniform(1.1, 1.45)
                _, first, second = frame(way)
                rings = []
                for k, (h, r) in enumerate(((-0.024, 0.004), (-0.004, 0.025), (0.032, 0.014))):
                    rings.append(
                        [
                            p
                            + way * h * big
                            + (first * math.cos(c) + second * math.sin(c)) * r * big
                            for c in spun(5, 0.63 * k)
                        ]
                    )
                skin(t, rings, [paint.shaded(0.86), paint])
                tip = p + way * 0.052 * big
                for c, d in zip(rings[-1], rings[-1][1:] + rings[-1][:1], strict=True):
                    t.face([c, d, tip], paint.shaded(1.12), (c + d) / 2 - p)
        for _ in range(5):
            far, a = reach * 0.8 * math.sqrt(rng.random()), rng.uniform(0, math.tau)
            blade(
                t,
                Vector((x + far * math.cos(a), y + far * math.sin(a), z + level(far) + 0.03)),
                rng.uniform(0, 6),
                0.13,
                0.1,
                LEAF.varied(rng, 0.2),
                0.3,
            )


def wax(t: Train, bed: Bed, rng: random.Random) -> None:
    """Cakes of beeswax stacked crosswise, and boxes of candles."""
    cream = Paint((240, 214, 128), "paint")
    under(t, bed, matte(110, 92, 58), 0.2)
    back = bed.part(0.0, 0.56)
    for layer in range(5):
        along = layer % 2 == 0
        share = (0.0, 0.0, 0.0, 0.02, 0.17)[layer]
        on = back.part(share, 1 - share)
        z = bed.z - 0.19 + 0.17 * layer
        rows = 6 if along else 4
        for i, j, x, y in on.spots(0.49 if along else 0.33, 2 * bed.wide / rows, rows):
            hidden = (
                layer < 4
                and 0 < j < rows - 1
                and 0.8 < i
                and x < on.x + on.half - 0.5
                and layer < 3
            )
            if hidden:
                continue
            du, dv = (0.236, 0.158) if along else (0.155, 0.243)
            paint = cream.shaded(rng.uniform(0.9, 1.03)).towards(
                matte(222, 170, 80), rng.choice((0.0, 0.0, 0.2, 0.4))
            )
            x += rng.uniform(-0.006, 0.006)
            t.box(
                (x - du, x + du), (y - dv, y + dv), (z, z + 0.163), paint, 0.014, paint.shaded(1.07)
            )
            if layer in (3, 4) and rng.random() < 0.5:
                with t.fine():
                    face = 0 if y < 0 else 180
                    seal = [
                        (x + 0.066 * math.cos(a), y + 0.066 * math.sin(a)) for a in spun(6, 0.3)
                    ]
                    t.sheet("top", seal, (z + 0.162, z + 0.1655), paint.shaded(0.88))
                    t.lettering(
                        "PURE",
                        "top",
                        z + 0.1655,
                        (x, y + (0.012 if not face else -0.012)),
                        0.026,
                        paint.shaded(0.66),
                        "slab",
                        depth=0.0012,
                        turn=face,
                        curves=1,
                    )
                    t.lettering(
                        "WAX",
                        "top",
                        z + 0.1655,
                        (x, y - (0.024 if not face else -0.024)),
                        0.026,
                        paint.shaded(0.66),
                        "slab",
                        depth=0.0012,
                        turn=face,
                        curves=1,
                    )
    whites = [Paint(c, "paint") for c in ((255, 250, 234), (248, 236, 200), (250, 228, 176))]
    for i, _, x, y in bed.part(0.575, 1.0).spots(0.73, 0.98, 2):
        a, b = (x - 0.35, x + 0.35), (y - 0.46, y + 0.46)
        z = bed.z - 0.12
        crate(
            t,
            a,
            b,
            (z, z + 0.27),
            CRATE.varied(rng, 0.08),
            rng,
            3,
            inside=CRATE.shaded(0.4),
            words="CANDLES",
        )
        tall = rng.uniform(0.38, 0.46)
        inner = (a[0] + 0.014, a[1] - 0.014), (b[0] + 0.014, b[1] - 0.014)
        between(t, *inner, z + 0.33, CRATE.shaded(0.3), whites[1].shaded(0.86))
        for k in range(6):
            for n in range(8):
                p = Vector(
                    (
                        a[0] + 0.067 + 0.113 * k + rng.uniform(-0.006, 0.006),
                        b[0] + 0.07 + 0.111 * n + rng.uniform(-0.006, 0.006),
                        z + 0.05,
                    )
                )
                r, high = 0.042, tall + rng.uniform(-0.05, 0.05) + (0.09 if (k + n) % 5 == 0 else 0)
                paint = whites[(k * 2 + n + i) % 3].varied(rng, 0.03)
                with t.soft():
                    lathe(
                        t,
                        p,
                        [(0.14, r), (high - 0.012, r), (high, 0.6 * r)],
                        paint,
                        7,
                        paint.shaded(1.03),
                    )
                with t.fine():
                    tip = p + Vector((0, 0, high))
                    t.box(
                        (tip.x - 0.003, tip.x + 0.003),
                        (tip.y - 0.003, tip.y + 0.003),
                        (tip.z - 0.002, tip.z + 0.03),
                        matte(70, 54, 44),
                    )


def incense(t: Train, bed: Bed, rng: random.Random) -> None:
    """Lilac chests with gilt edges, brass jars of incense sticks and sacks of amber resin."""
    lilac = Paint((176, 134, 200), "paint")
    under(t, bed, matte(70, 52, 80), 0.24)
    for _, i, j, x, y, z, covered in two_layers(
        bed.part(0.0, 0.6).up(-0.14), 1.0, 0.98, 2, 0.47, (0.17, 0.83)
    ):
        a, b = (x - 0.46, x + 0.46), (y - 0.45, y + 0.45)
        chest(
            t,
            a,
            b,
            (z, z + 0.46),
            lilac.shaded(rng.uniform(0.92, 1.04)),
            BRASS,
            rng,
            "MYRRH" if (i + j) % 2 else "OUD",
            covered,
        )
    amber = [Paint(c, "gloss") for c in ((222, 150, 52), (240, 182, 84), (198, 120, 40))]
    for i, j, x, y in bed.part(0.615, 1.0).spots(0.7, 0.98, 2):
        if (i + j) % 2:
            sack(
                t,
                (x, y, bed.z - 0.2),
                0.34,
                0.5,
                matte(190, 150, 196),
                rng,
                amber,
                0.026,
                0.15,
                "RESIN",
                matte(92, 56, 104),
                math.pi / 2 if j else -math.pi / 2,
                share=0.62,
                long=1.15,
            )
            continue
        jar_of_sticks(t, (x, y, bed.z - 0.2), rng)


def jar_of_sticks(t: Train, at: Sequence[float], rng: random.Random) -> None:
    """A brass jar chased with bands, bundles of incense sticks standing in it."""
    x, y, z = at
    brass = Paint((196, 148, 62), "metal")
    line = [
        (0.0, 0.2),
        (0.03, 0.22),
        (0.06, 0.17),
        (0.1, 0.2),
        (0.2, 0.3),
        (0.31, 0.33),
        (0.4, 0.3),
        (0.46, 0.24),
        (0.5, 0.24),
        (0.53, 0.28),
        (0.535, 0.25),
    ]
    lathe(
        t,
        at,
        line,
        [brass.shaded(s) for s in (1.0, 1.1, 0.8, 1.0, 1.0, 1.0, 1.0, 0.8, 1.15, 1.2)],
        16,
        matte(60, 42, 34),
    )
    with t.fine():
        for h, r in ((0.31, 0.332), (0.25, 0.322), (0.37, 0.316)):
            t.pipe(
                [(x + r * math.cos(a), y + r * math.sin(a), z + h) for a in spun(16)],
                0.007,
                BRASS,
                4,
                0,
                True,
            )
        for a in spun(12):
            c, s = math.cos(a), math.sin(a)
            p = Vector((x + 0.334 * c, y + 0.334 * s, z + 0.31))
            t.turned(
                p - Vector((c, s, 0)) * 0.01,
                p + Vector((c, s, 0)),
                [(0, 0.03), (0.016, 0.02), (0.022, 0.0)],
                BRASS.shaded(0.86),
                6,
            )
    sticks, tips = matte(112, 62, 48), matte(196, 90, 60)
    for k in range(7):
        a = math.tau * k / 6
        far = 0.145 if k < 6 else 0.0
        foot = Vector((x + far * math.cos(a), y + far * math.sin(a), z + 0.44))
        way = Vector((0.3 * math.cos(a) * (k < 6), 0.3 * math.sin(a) * (k < 6), 1)).normalized()
        high = rng.uniform(0.4, 0.5)
        t.turned(foot, foot + way, [(0, 0.052), (high, 0.058)], sticks, 7)
        t.face(disc(foot + way * high, way, 0.058, 7), tips, way)
        with t.fine():
            ring = disc(foot + way * high * 0.55, way, 0.061, 8)
            t.pipe(ring, 0.008, matte(206, 58, 60), 4, 0, True)
            for _ in range(9):
                b, near = rng.uniform(0, 6.28), 0.05 * math.sqrt(rng.random())
                _, first, second = frame(way)
                p = foot + (first * math.cos(b) + second * math.sin(b)) * near + way * (high - 0.05)
                tall = rng.uniform(0.07, 0.13)
                t.tube(p, p + way * tall, 0.0055, sticks.varied(rng, 0.2), 4)
                t.tube(p + way * tall, p + way * (tall + 0.02), 0.0055, tips, 4)


def chest(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    trim: Paint,
    rng: random.Random,
    words: str = "",
    covered: bool = False,
    e: float = 0.045,
    ink: Paint | None = None,
) -> None:
    """A chest or a trunk: its edges bound in metal with nails along them, a lock on each long side, the line where its lid
    shuts, and a handle at each end."""
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    d = 0.006
    with t.tinted(patches(0.3, 0.1, rng.uniform(0, 50))):
        t.box((x0 + d, x1 - d), (y0 + d, y1 - d), (z0, z1 - d), paint)
    seam = z0 + 0.68 * (z1 - z0)
    for u in ((x0, x0 + e), (x1 - e, x1)):
        for v in ((y0, y0 + e), (y1 - e, y1)):
            t.box(u, v, (z0, z1), trim)
    if not covered:
        t.box((x0, x1), (y0, y0 + e), (z1 - e, z1 + 0.001), trim)
        t.box((x0, x1), (y1 - e, y1), (z1 - e, z1 + 0.001), trim)
        for u in ((x0, x0 + e), (x1 - e, x1)):
            t.box(u, (y0 + e, y1 - e), (z1 - e, z1 + 0.001), trim)
    with t.fine():
        for plane, a, b, near, far in (("side", x0, x1, y0, y1), ("front", y0, y1, x0, x1)):
            for at, way in ((near, -1), (far, 1)):
                slab(
                    t,
                    plane,
                    (a + e, b - e),
                    (z0, z0 + 0.6 * e),
                    (at - way * 0.003, at + way * 0.001),
                    trim.shaded(0.92),
                    0.002,
                )
                line_on(
                    t,
                    plane,
                    (a + e, b - e),
                    (seam - 0.004, seam + 0.004),
                    at - way * (d - 0.0012),
                    way,
                    paint.shaded(0.4),
                )
                for v in even_run(z0 + 0.05, z1 - 0.05, 0.09):
                    for u in (a + 0.5 * e, b - 0.5 * e):
                        nail(t, plane, u, v, at, way, 0.0055, trim.shaded(0.62))
                if not covered:
                    for u in even_run(a + 0.1, b - 0.1, 0.09):
                        nail(t, plane, u, z1 - 0.5 * e, at, way, 0.0055, trim.shaded(0.62))
        middle = (x0 + x1) / 2
        for s, at in ((-1, y0), (1, y1)):
            t.box(
                (middle - 0.05, middle + 0.05),
                tuple(sorted((at - s * 0.004, at + s * 0.006))),
                (seam - 0.07, seam + 0.035),
                trim,
                0.003,
            )
            t.box(
                (middle - 0.018, middle + 0.018),
                tuple(sorted((at, at + s * 0.013))),
                (seam - 0.03, seam + 0.05),
                trim.shaded(0.86),
                0.003,
            )
            line_on(
                t,
                "side",
                (middle - 0.006, middle + 0.006),
                (seam - 0.058, seam - 0.034),
                at + s * 0.0075,
                s,
                matte(36, 28, 24),
            )
            if words:
                t.lettering(
                    words,
                    "left" if s > 0 else "right",
                    at - s * d,
                    (middle, z0 + 0.3 * (z1 - z0)),
                    0.075,
                    ink or trim,
                    "engraved",
                    depth=0.002,
                    curves=2,
                )
        half = (y0 + y1) / 2
        for s, at in ((-1, x0), (1, x1)):
            h = z0 + 0.52 * (z1 - z0)
            line = [
                (at, half - 0.08, h + 0.03),
                (at + s * 0.03, half - 0.08, h),
                (at + s * 0.034, half + 0.08, h),
                (at, half + 0.08, h + 0.03),
            ]
            t.pipe(line, 0.009, trim.shaded(0.8), 6, 0.02)
        if not covered:
            for v in even_run(y0 + 0.1, y1 - 0.1, 0.1):
                for u in (x0 + 0.5 * e, x1 - 0.5 * e):
                    nail(t, "top", u, v, z1 + 0.001, 1, 0.0055, trim.shaded(0.62))
            for v in (0.34, 0.66):
                line_on(
                    t,
                    "top",
                    (x0 + e, x1 - e),
                    (y0 + v * (y1 - y0) - 0.012, y0 + v * (y1 - y0) + 0.012),
                    z1 - d + 0.0015,
                    1,
                    trim.shaded(0.9),
                )


CLOTH: dict[str, Callable[[Train, Bed, random.Random], None]] = {
    "wool": wool,
    "cotton": cotton,
    "silk": silk,
    "furs": furs,
    "leather": leather,
    "clothes": clothes,
    "shoes": shoes,
    "hops": hops,
    "wax": wax,
    "incense": incense,
}
