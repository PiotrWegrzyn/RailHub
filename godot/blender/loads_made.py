"""What works and craftsmen make, on its wagons: furniture, paper, china, glass, trunks, castings, steel, guns, and everything
in drums and bottles."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from itertools import pairwise

from goods_kit import (
    BRASS,
    INK,
    LINEN,
    ROPE,
    STRAW,
    ball,
    between,
    cask,
    cord,
    crate,
    drape,
    even_run,
    frame,
    lathe,
    line_on,
    profile_at,
    skin,
    spun,
    stencil,
    strands,
    twisted,
    under,
)
from loads_cloth import chest, disc
from loads_food import in_two_tiers
from mathutils import Vector, noise
from train_kit import Paint, Train, grain, patches
from train_parts import only_afar
from wagon_kit import DARK_IRON, RUST, Bed, rust
from wagon_loads import matte

SHEET = matte(244, 240, 226)


# Furniture


def furniture(t: Train, bed: Bed, rng: random.Random) -> None:
    """Two wardrobes back to back, a table on its back with a rolled carpet between its legs, and chairs, some of them upside
    down on the others."""
    oak, pale = Paint((146, 88, 44), "gloss"), Paint((188, 128, 72), "gloss")
    under(t, bed, matte(60, 46, 36), 0.24)
    x0, _ = bed.span
    for s in (-1, 1):
        wardrobe(
            t,
            (x0 + 0.05, x0 + 1.2),
            s,
            0.93,
            (bed.z - 0.3, bed.z + 1.14),
            oak.varied(rng, 0.05),
            rng,
        )
    with t.fine():
        for u in (x0 + 0.3, x0 + 0.95):
            line = [
                (u, -0.99, bed.z),
                (u, -0.99, bed.z + 1.1),
                (u, -0.94, bed.z + 1.2),
                (u, 0.94, bed.z + 1.2),
                (u, 0.99, bed.z + 1.1),
                (u, 0.99, bed.z),
            ]
            cord(t, line, 0.012)
    table(t, (x0 + 2.18, 0.0, bed.z - 0.06), 1.62, 1.72, pale, rng)
    carpet(t, (x0 + 1.3, x0 + 3.06), bed.z + 0.25, 0.235, rng)
    woods = (oak, Paint((164, 98, 48), "gloss"), Paint((126, 74, 40), "gloss"))
    for i, j, x, y in bed.part(0.605, 1.0).spots(0.52, 0.98, 2):
        wood = woods[(i + 2 * j) % 3].varied(rng, 0.05)
        out = 1 if j else -1
        chair(t, (x, y, bed.z - 0.24), out * 90 + rng.uniform(-4, 4), wood, rng)
        if (i + j) % 2 == 0:
            with t.moved(x, y - out * 0.04, bed.z - 0.24 + 0.93, 180, "Y"):
                chair(
                    t,
                    (0, 0, 0),
                    -out * 90 + 180 * (out > 0) + (0 if out > 0 else 180),
                    woods[(i + j + 1) % 3].varied(rng, 0.05),
                    rng,
                    0.42,
                )


def wardrobe(
    t: Train,
    x: tuple[float, float],
    side: int,
    deep: float,
    z: tuple[float, float],
    wood: Paint,
    rng: random.Random,
) -> None:
    """A wardrobe with a cornice, two panelled doors, a drawer under them and turned feet, facing out over the side."""
    (x0, x1), (z0, z1) = x, z
    front, middle = side * deep, (x0 + x1) / 2
    y = tuple(sorted((side * 0.02, front)))
    with t.tinted(grain((0, 0, 1), 0.16, rng.uniform(0, 50))):
        t.box(x, y, z, wood)
    out = lambda a, b: tuple(sorted((front + side * a, front + side * b)))
    for grow, low, high, tone in (
        (0.02, z1 - 0.01, z1 + 0.03, 0.85),
        (0.045, z1 + 0.03, z1 + 0.06, 1.1),
        (0.065, z1 + 0.06, z1 + 0.085, 1.0),
    ):
        far = tuple(sorted((side * 0.02, front + side * grow)))
        t.box((x0 - grow, x1 + grow), far, (low, high), wood.shaded(tone), 0.004)
    drawer = z0 + 0.42
    t.box(
        (x0 - 0.012, x1 + 0.012),
        out(-0.01, 0.016),
        (drawer - 0.02, drawer + 0.005),
        wood.shaded(1.1),
        0.003,
    )
    for a, b in ((x0 + 0.05, middle - 0.012), (middle + 0.012, x1 - 0.05)):
        lo, hi = drawer + 0.04, z1 - 0.06
        t.box((a, b), out(-0.004, 0.018), (lo, hi), wood.shaded(1.22), 0.004)
        for v0, v1 in (
            (lo + 0.07, lo + 0.34 * (hi - lo)),
            (lo + 0.34 * (hi - lo) + 0.05, hi - 0.07),
        ):
            t.box((a + 0.07, b - 0.07), out(0.016, 0.0195), (v0, v1), wood.shaded(0.7))
            with t.fine():
                t.box(
                    (a + 0.095, b - 0.095),
                    out(0.016, 0.028),
                    (v0 + 0.025, v1 - 0.025),
                    wood.shaded(1.05),
                    0.008,
                )
    with t.fine():
        line_on(
            t,
            "side",
            (middle - 0.004, middle + 0.004),
            (drawer, z1 - 0.05),
            front + side * 0.0185,
            side,
            matte(40, 26, 18),
        )
        t.box(
            (x0 + 0.05, x1 - 0.05),
            out(-0.004, 0.014),
            (z0 + 0.17, drawer - 0.05),
            wood.shaded(1.15),
            0.004,
        )
        for u in (middle - 0.3, middle + 0.3):
            p = Vector((u, front + side * 0.014, z0 + 0.29))
            t.turned(
                p,
                p + Vector((0, side, 0)),
                [(0, 0.012), (0.012, 0.01), (0.022, 0.024), (0.03, 0.02), (0.034, 0.0)],
                BRASS,
                9,
            )
        for s in (-1, 1):
            p = Vector((middle + s * 0.045, front + side * 0.018, drawer + 0.5))
            t.box(
                (p.x - 0.014, p.x + 0.014),
                out(0.016, 0.0215),
                (p.z - 0.055, p.z + 0.045),
                BRASS.shaded(0.86),
                0.002,
            )
            t.turned(
                p,
                p + Vector((0, side, 0)),
                [(0, 0.009), (0.014, 0.008), (0.022, 0.018), (0.032, 0.015), (0.036, 0.0)],
                BRASS,
                9,
            )
        for k in range(9):
            u = x0 + 0.06 + (x1 - x0 - 0.12) * k / 8
            t.box(
                (u - 0.014, u + 0.014),
                out(0.008, 0.034),
                (z1 + 0.005, z1 + 0.03),
                wood.shaded(1.25),
                0.003,
            )
        for u in (x0 + 0.012, x1 - 0.012):
            p = Vector((u, front - side * 0.0, drawer + 0.03))
            t.turned(p, p + Vector((0, 0, 1)), [(0, 0.02), (0.05, 0.024), (0.09, 0.014), (0.5, 0.022), (z1 - drawer - 0.13, 0.014), (z1 - drawer - 0.09, 0.024), (z1 - drawer - 0.06, 0.02)],
                     wood.shaded(1.12), 8)  # fmt: skip


def table(
    t: Train, at: Sequence[float], long: float, wide: float, wood: Paint, rng: random.Random
) -> None:
    """A table lying on its top, its turned legs in the air."""
    x, y, z = at
    a, b, c, d = x - long / 2, x + long / 2, y - wide / 2, y + wide / 2
    boards = 6
    for k in range(boards):
        v = (c + wide * k / boards, c + wide * (k + 1) / boards)
        with t.tinted(grain((1, 0, 0), 0.2, rng.uniform(0, 50))):
            t.box((a, b), v, (z, z + 0.034), wood.varied(rng, 0.07).shaded(0.92), 0.003)
    e = 0.09
    for v in (c + e, d - e):
        t.box(
            (a + e, b - e), (v - 0.014, v + 0.014), (z + 0.034, z + 0.15), wood.shaded(0.96), 0.002
        )
    for u in (a + e, b - e):
        t.box(
            (u - 0.014, u + 0.014), (c + e, d - e), (z + 0.034, z + 0.15), wood.shaded(0.96), 0.002
        )
    for u in (a + e, b - e):
        for v in (c + e, d - e):
            t.box(
                (u - 0.042, u + 0.042), (v - 0.042, v + 0.042), (z + 0.034, z + 0.18), wood, 0.004
            )
            line = [
                (0.18, 0.03),
                (0.2, 0.044),
                (0.225, 0.03),
                (0.25, 0.046),
                (0.31, 0.05),
                (0.4, 0.04),
                (0.6, 0.027),
                (0.62, 0.036),
                (0.64, 0.027),
                (0.7, 0.03),
                (0.71, 0.0),
            ]
            with t.soft():
                lathe(t, (u, v, z), line, wood.shaded(1.05), 9)
            with t.fine():
                t.turned(
                    (u, v, z + 0.7),
                    (u, v, z + 1),
                    [(0, 0.022), (0.025, 0.022), (0.03, 0.014)],
                    BRASS.shaded(0.8),
                    8,
                )


def carpet(t: Train, x: tuple[float, float], z: float, r: float, rng: random.Random) -> None:
    """A carpet rolled up, its pattern on the outside, its fringe at both ends and two ties round it."""
    red, gold, blue = matte(170, 44, 46), matte(222, 178, 96), matte(52, 66, 110)
    x0, x1 = x
    cuts = [(x0, gold), (x0 + 0.05, red), (x0 + 0.17, blue), (x0 + 0.26, red), ((x0 + x1) / 2 - 0.3, gold), ((x0 + x1) / 2 - 0.26, blue), ((x0 + x1) / 2 + 0.26, gold),
            ((x0 + x1) / 2 + 0.3, red), (x1 - 0.26, blue), (x1 - 0.17, red), (x1 - 0.05, gold), (x1, gold)]  # fmt: skip
    with t.soft():
        skin(
            t,
            [
                [Vector((u, -r * math.sin(a), z + r * math.cos(a) * 0.96)) for a in spun(16)][::-1]
                for u, _ in cuts
            ],
            [p for _, p in cuts[:-1]],
        )
    for end, s in ((x0, -1), (x1, 1)):
        t.face(
            [Vector((end, r * math.cos(a), z + 0.96 * r * math.sin(a))) for a in spun(16)],
            matte(120, 40, 40),
            (s, 0, 0),
        )
    with t.fine():
        for end, s in ((x0, -1), (x1, 1)):
            steps = 26
            line = [
                (math.tau * 2.6 * k / steps, r * (0.98 - 0.74 * k / steps))
                for k in range(steps + 1)
            ]
            for (a0, r0), (a1, r1) in pairwise(line):
                points = [(a0, r0), (a1, r1), (a1, r1 - 0.02), (a0, r0 - 0.02)]
                t.face(
                    [
                        Vector((end + s * 0.002, f * math.cos(a), z + 0.96 * f * math.sin(a)))
                        for a, f in points
                    ],
                    matte(214, 176, 130),
                    (s, 0, 0),
                )
            for a in spun(30):
                p = Vector((end, r * 0.99 * math.cos(a), z + 0.95 * r * math.sin(a)))
                aside = Vector((0, -math.sin(a), math.cos(a))) * 0.006
                tip = p + Vector((s * 0.055, 0, -0.012))
                t.face(
                    [p - aside, p + aside, tip], matte(236, 214, 164), (0, math.cos(a), math.sin(a))
                )
        motif = [(x0 + 0.38, gold), (x0 + 0.52, blue), (x1 - 0.52, blue), (x1 - 0.38, gold)]
        motif += [((x0 + x1) / 2 + d, gold) for d in (-0.16, 0.0, 0.16)]
        for u, paint in motif:
            for a in spun(10, 0.2):
                points = []
                for du, da in ((-0.045, 0), (0, -0.16), (0.045, 0), (0, 0.16)):
                    points.append(
                        Vector(
                            (
                                u + du,
                                (r + 0.003) * math.cos(a + da),
                                z + 0.96 * (r + 0.003) * math.sin(a + da),
                            )
                        )
                    )
                t.face(points, paint, (0, math.cos(a), math.sin(a)))
        for u in (x0 + 0.62, x1 - 0.62):
            cord(
                t,
                [
                    Vector((u, (r + 0.008) * math.cos(a), z + 0.96 * (r + 0.008) * math.sin(a)))
                    for a in spun(14)
                ],
                0.012,
                ROPE,
                5,
                True,
            )


def chair(
    t: Train, at: Sequence[float], turn: float, wood: Paint, rng: random.Random, low: float = 0.0
) -> None:
    """A dining chair with a cane seat and a ladder back, its front along +x before it is turned. `low` leaves out what is under
    that height: the back of one standing on its head."""
    cane = matte(206, 158, 92)
    with t.moved(*at, turn):
        for u, v in ((0.19, -0.19), (0.19, 0.19)):
            with t.soft():
                lathe(
                    t,
                    (u, v, 0),
                    [
                        (0, 0.014),
                        (0.05, 0.017),
                        (0.1, 0.013),
                        (0.14, 0.021),
                        (0.34, 0.024),
                        (0.38, 0.016),
                        (0.4, 0.024),
                        (0.43, 0.024),
                    ],
                    wood,
                    7,
                )
        for v in (-0.17, 0.17):
            back = [(-0.21, v, 0.0), (-0.185, v, 0.43), (-0.2, v, 0.66), (-0.255, v, 0.92)]
            t.bar(back, 0.03, 0.034, wood, (1, 0, 0))
        for v0, v1, u0, u1 in (
            (-0.205, -0.175, -0.19, 0.205),
            (0.175, 0.205, -0.19, 0.205),
            (-0.175, 0.175, 0.18, 0.212),
            (-0.175, 0.175, -0.205, -0.175),
        ):
            t.box((u0, u1), (v0, v1), (0.42, 0.462), wood.shaded(1.06), 0.004)
        t.box((-0.18, 0.185), (-0.178, 0.178), (0.44, 0.459), cane)
        for z, high in ((0.6, 0.05), (0.72, 0.05), (0.85, 0.075)):
            lean = -0.2 - 0.055 * max(0.0, (z - 0.66) / 0.26) + 0.016
            bow = [(lean, -0.165, z), (lean - 0.022, 0.0, z + 0.008), (lean, 0.165, z)]
            t.bar(bow, 0.014, high, wood.shaded(1.12))
        with t.fine():
            for k in range(1, 8):
                w = -0.178 + 0.0445 * k
                line_on(
                    t, "top", (-0.175, 0.18), (w - 0.003, w + 0.003), 0.4605, 1, cane.shaded(0.66)
                )
                line_on(
                    t, "top", (w - 0.003, w + 0.003), (-0.175, 0.175), 0.461, 1, cane.shaded(0.76)
                )
            for v in (-0.18, 0.18):
                for z in (0.14, 0.24):
                    t.tube((-0.2, v, z), (0.19, v, z), 0.0095, wood.shaded(0.92), 6)
            t.tube((0.19, -0.19, 0.19), (0.19, 0.19, 0.19), 0.011, wood.shaded(1.05), 6)
            for v in (-0.17, 0.17):
                t.turned(
                    (-0.255, v, 0.92),
                    (-0.262, v, 1.0),
                    [(0, 0.014), (0.012, 0.018), (0.03, 0.021), (0.045, 0.012), (0.05, 0)],
                    wood.shaded(1.1),
                    7,
                )


# Paper


def paper(t: Train, bed: Bed, rng: random.Random) -> None:
    """Stacks of paper in brown bands, the top ones in their wrappers with string round them."""
    brown, wrap = matte(178, 126, 74), matte(204, 166, 116)
    under(t, bed, matte(120, 100, 76), 0.22)
    long, high = 0.6, 0.2
    for level, (share, rows) in enumerate(((0.0, 4), (0.0, 4), (0.03, 4), (0.13, 2))):
        on = bed.part(share, 1 - share)
        half = bed.wide * rows / 4 * (0.98 if level > 1 else 1.0)
        for i, j, x, y in Bed(on.half, half, on.z, on.floor, on.x).spots(
            long + 0.03, 2 * half / rows, rows
        ):
            z = bed.z - 0.18 + high * level
            if (
                level < 3
                and j in (1, 2)
                and 0 < i < 6
                and level < (3 if j in (1, 2) and 0.13 < (i + 0.5) / 8 < 0.87 else 2)
            ):
                continue
            x, y = x + rng.uniform(-0.008, 0.008), y + rng.uniform(-0.005, 0.005)
            a, b = (x - long / 2, x + long / 2), (y - 0.235, y + 0.235)
            if level == 3 and (i + j) % 3 == 0 or level == 2 and j in (0, 3) and i % 4 == 1:
                parcel(
                    t, a, b, (z, z + high - 0.006), wrap.varied(rng, 0.08), rng, 1 if y > 0 else -1
                )
            else:
                ream(
                    t,
                    a,
                    b,
                    (z, z + high - 0.006),
                    SHEET.shaded(rng.uniform(0.95, 1.02)),
                    brown,
                    rng,
                )


def ream(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    white: Paint,
    band: Paint,
    rng: random.Random,
) -> None:
    """A stack of sheets, their edges showing, a paper band round it."""
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    middle = (x0 + x1) / 2
    t.box(x, y, z, white)
    t.box((middle - 0.075, middle + 0.075), (y0 - 0.004, y1 + 0.004), (z0, z1 + 0.004), band)
    with t.fine():
        for k in range(1, 9):
            v = z0 + (z1 - z0) * (k + rng.uniform(-0.25, 0.25)) / 9
            tone = white.shaded(rng.choice((0.7, 0.8, 0.86)))
            for plane, a, b, near, far in (("side", x0, x1, y0, y1), ("front", y0, y1, x0, x1)):
                for at, way in ((near, -1), (far, 1)):
                    line_on(
                        t, plane, (a, b), (v - 0.0018, v + 0.0018), at + way * 0.0012, way, tone
                    )
        for s, at in ((-1, y0), (1, y1)):
            t.lettering(
                "BOND",
                "left" if s > 0 else "right",
                at + s * 0.0045,
                (middle, (z0 + z1) / 2),
                0.034,
                matte(74, 44, 28),
                "slab",
                depth=0.0015,
                curves=1,
            )
        for k in range(2):
            u, v = rng.uniform(-0.01, 0.01), rng.uniform(-0.008, 0.008)
            c = [(x0 + u, y0 + v), (x1 + u, y0 + v), (x1 + u, y1 + v), (x0 + u, y1 + v)]
            h = z1 + 0.0012 * (k + 1)
            for part in ((0, middle - 0.076), (middle + 0.076, 1)):
                low, high = (c[0][0], part[1]) if part[0] == 0 else (part[0], c[1][0])
                t.face(
                    [(low, c[0][1], h), (high, c[0][1], h), (high, c[2][1], h), (low, c[2][1], h)],
                    white.shaded(0.97 + 0.04 * k),
                    (0, 0, 1),
                )


def parcel(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    brown: Paint,
    rng: random.Random,
    side: int,
) -> None:
    """A ream wrapped in brown paper, sealed, labelled and tied with string."""
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    with t.tinted(patches(0.12, 0.12, rng.uniform(0, 50))):
        t.box(x, y, z, brown, 0.008)
    middle, half = (x0 + x1) / 2, (y0 + y1) / 2
    string = matte(226, 206, 160)
    with t.fine():
        for s, at in ((-1, x0), (1, x1)):
            for v in (-1, 1):
                fold = [
                    (at + s * 0.0015, half + v * 0.21, z0 + 0.02),
                    (at + s * 0.0015, half + v * 0.21, z1 - 0.02),
                    (at + s * 0.0015, half + v * 0.09, (z0 + z1) / 2),
                ]
                t.face(fold, brown.shaded(0.8), (s, 0, 0))
        t.pipe(
            [
                (middle, y0 - 0.004, z0),
                (middle, y0 - 0.004, z1 + 0.004),
                (middle, y1 + 0.004, z1 + 0.004),
                (middle, y1 + 0.004, z0),
            ],
            0.005,
            string,
            4,
            0,
        )
        t.pipe(
            [
                (x0 - 0.004, half, z0),
                (x0 - 0.004, half, z1 + 0.004),
                (x1 + 0.004, half, z1 + 0.004),
                (x1 + 0.004, half, z0),
            ],
            0.005,
            string,
            4,
            0,
        )
        for s in (-1, 1):
            loop = [
                (middle, half, z1 + 0.006),
                (middle + s * 0.04, half + 0.02, z1 + 0.018),
                (middle + s * 0.045, half - 0.016, z1 + 0.012),
                (middle, half, z1 + 0.006),
            ]
            t.pipe(loop, 0.004, string, 4, 0)
        turn = 0 if side < 0 else 180
        u = middle + (0.15 if side < 0 else -0.15)
        v = half - 0.12 if side < 0 else half + 0.12
        line_on(
            t,
            "top",
            (u - 0.095, u + 0.095),
            (v - 0.06, v + 0.06),
            z1 + 0.0014,
            1,
            matte(250, 246, 234),
        )
        t.lettering(
            "PAPER",
            "top",
            z1 + 0.0014,
            (u, v + (0.018 if not turn else -0.018)),
            0.034,
            INK,
            "slab",
            depth=0.001,
            turn=turn,
            curves=1,
        )
        line_on(
            t,
            "top",
            (u - 0.07, u + 0.07),
            (v - (0.026 if not turn else -0.02), v - (0.02 if not turn else -0.026)),
            z1 + 0.0026,
            1,
            INK,
        ) if not turn else line_on(
            t, "top", (u - 0.07, u + 0.07), (v + 0.02, v + 0.026), z1 + 0.0026, 1, INK
        )


def newspapers(t: Train, bed: Bed, rng: random.Random) -> None:
    """Bundles of newspapers tied with string, the front page up."""
    under(t, bed, matte(110, 108, 102), 0.22)
    names = ("DAILY NEWS", "GAZETTE", "MORNING POST", "HERALD")
    long, wide = 0.5, 0.66
    for level, (share, rows) in enumerate(((0.0, 3), (0.035, 3), (0.16, 2))):
        on = bed.part(share, 1 - share)
        half = bed.wide * rows / 3 * (0.96 if level else 1.0)
        for i, j, x, y in Bed(on.half, half, on.z, on.floor, on.x).spots(
            long + 0.02, 2 * half / rows, rows
        ):
            z = bed.z - 0.16 + 0.265 * level
            if (
                level < 2
                and rows == 3
                and j == 1
                and 0 < i < 9
                and (level == 0 or 0.2 < (i + 0.5) / 10 < 0.8)
            ):
                continue
            high = 0.262 if level < 2 else rng.choice((0.2, 0.26, 0.26))
            page = Paint((236, 231, 218), "matte").shaded(rng.uniform(0.92, 1.0))
            covered = level == 0 and 0.06 < (i + 0.5) / 10 < 0.94
            facing = -1 if y < 0.05 else 1
            bundle(
                t,
                (x + rng.uniform(-0.008, 0.008), y),
                (long - 0.01, wide - 0.02),
                (z, z + high),
                page,
                names[(i + 2 * j + level) % 4],
                rng,
                facing,
                covered,
            )


def bundle(t: Train, at: tuple[float, float], size: tuple[float, float], z: tuple[float, float], page: Paint, name: str, rng: random.Random, facing: int,
           covered: bool) -> None:  # fmt: skip
    """Folded newspapers in a bundle: layers that swell at their fold, the top one read from the side the wagon is seen from."""
    x, y = at
    a, b = size[0] / 2, size[1] / 2
    z0, z1 = z
    t.box((x - a, x + a), (y - b, y + b), z, page.shaded(0.95), 0.006)
    grey, black = matte(128, 126, 124), matte(58, 56, 58)
    string = matte(172, 112, 58)
    with t.fine():
        for k in range(1, 8):
            v = z0 + (z1 - z0) * k / 8 + rng.uniform(-0.004, 0.004)
            for plane, c, d, near, far in (
                ("side", x - a, x + a, y - b, y + b),
                ("front", y - b, y + b, x - a, x + a),
            ):
                for wall, way in ((near, -1), (far, 1)):
                    line_on(
                        t,
                        plane,
                        (c + 0.006, d - 0.006),
                        (v - 0.0022, v + 0.0022),
                        wall + way * 0.0012,
                        way,
                        page.shaded(rng.choice((0.6, 0.72))),
                    )
        for u in (-0.12, 0.12):
            loop = [
                (x + u, y - b - 0.004, z0),
                (x + u, y - b - 0.004, z1 + 0.003),
                (x + u, y + b + 0.004, z1 + 0.003),
                (x + u, y + b + 0.004, z0),
            ]
            t.pipe(loop, 0.006, string, 4, 0)
    if covered:
        return
    turn = 0 if facing < 0 else 180
    s = 1 if facing < 0 else -1
    top = z1 + 0.0032
    place = lambda u, v: (x + s * u, y + s * v)

    def patch(u0: float, u1: float, v0: float, v1: float, paint: Paint, up: float = 0.0) -> None:
        (p, q), (r, w) = place(u0, v0), place(u1, v1)
        line_on(t, "top", tuple(sorted((p, r))), tuple(sorted((q, w))), top + up, 1, paint)

    with only_afar(t, page.shaded(0.95), 0.32):
        patch(-0.235, 0.235, -b + 0.012, b - 0.012, grey, -0.0026)
    patch(-0.215, 0.215, b - 0.115, b - 0.108, black)
    patch(-0.215, -0.01, -0.1, 0.1, grey)
    with t.faint(page, 0.5):
        for k in range(2):
            patch(0.015 + 0.105 * k, 0.105 + 0.105 * k, -b + 0.04, 0.1, page.towards(grey, 0.62))
        patch(-0.215, -0.11, -b + 0.04, -0.125, page.towards(grey, 0.62))
        patch(-0.1, -0.01, -b + 0.04, -0.125, page.towards(grey, 0.62))
    with t.fine():
        t.lettering(
            name,
            "top",
            top,
            place(0, b - 0.062),
            0.05,
            black,
            "clarendon",
            0.41,
            depth=0.001,
            turn=turn,
            curves=2,
        )
        for v in (0.165, 0.13):
            patch(-0.215, 0.215 if v > 0.15 else 0.12, v - 0.009, v + 0.009, black)
        rows = 11
        for u0, u1, v0, v1 in (
            (0.015, 0.105, -b + 0.04, 0.1),
            (0.12, 0.21, -b + 0.04, 0.1),
            (-0.215, -0.11, -b + 0.04, -0.125),
            (-0.1, -0.01, -b + 0.04, -0.125),
        ):
            n = max(3, round(rows * (v1 - v0) / 0.39))
            for k in range(n):
                v = v1 - (v1 - v0) * (k + 0.5) / n
                patch(
                    u0,
                    u1 - (0.03 if k % 4 == 3 else 0),
                    v - 0.0055,
                    v + 0.0055,
                    page.shaded(1.02),
                    0.001,
                )
        patch(-0.2, -0.025, -0.085, -0.03, matte(84, 82, 80), 0.001)
        patch(-0.17, -0.12, -0.05, 0.04, matte(70, 68, 68), 0.0016)
        patch(-0.09, -0.05, -0.05, 0.02, matte(96, 94, 92), 0.0016)
        patch(-0.2, -0.025, 0.05, 0.086, matte(176, 174, 170), 0.001)


# China, pots and tiles


BLUE = Paint((72, 106, 204), "gloss")
CHINA = Paint((250, 250, 252), "gloss")


def straw_bed(
    t: Train, bed: Bed, rng: random.Random, level: float = -0.12
) -> Callable[[float, float], float]:
    """Straw the china stands in, tufts of it standing up between the pieces."""
    seed = rng.uniform(0, 50)
    up = lambda x, y: (
        bed.z
        + level
        + 0.09 * noise.noise(Vector((x * 2.4, y * 2.4, seed)))
        + 0.04 * noise.noise(Vector((x * 9, y * 9, seed)))
    )
    nx, ny = 30, 12
    grid = [
        [
            Vector((bed.x + bed.half * (2 * i / nx - 1), bed.wide * (2 * j / ny - 1), 0))
            for j in range(ny + 1)
        ]
        for i in range(nx + 1)
    ]
    for row in grid:
        for p in row:
            p.z = up(p.x, p.y)
    with t.tinted(patches(0.12, 0.3, seed)):
        for i in range(nx):
            for j in range(ny):
                t.face(
                    [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]],
                    STRAW.shaded(0.8),
                    (0, 0, 1),
                )
    strands(t, bed, up, 620, rng, STRAW, (0.12, 0.34), 0.013)
    return up


def porcelain(t: Train, bed: Bed, rng: random.Random) -> None:
    """Blue and white china packed in straw: vases, ginger jars, teapots, bowls, and plates on edge."""
    up = straw_bed(t, bed, rng)
    kinds = ("vase", "ginger", "teapot", "vase", "bowls", "ginger", "plates", "vase", "teapot")
    for n, (i, j, x, y) in enumerate(bed.spots(0.575, 0.66, 3)):
        kind = kinds[(i * 2 + j * 3) % 9]
        at = Vector((x + rng.uniform(-0.03, 0.03), y + rng.uniform(-0.02, 0.02), up(x, y) - 0.05))
        side = 1 if y > 0.1 else -1
        if kind == "vase":
            vase(t, at, rng.uniform(0.92, 1.12), rng, n)
        elif kind == "ginger":
            ginger(t, at, rng.uniform(0.9, 1.05), rng, n)
        elif kind == "teapot":
            teapot(t, at, rng.uniform(-40, 40) + (180 if n % 2 else 0), rng)
        elif kind == "bowls":
            bowls(t, at, rng)
        else:
            plates(t, at, rng, side)


def painted_round(t: Train, at: Vector, line: Sequence[tuple[float, float]], bands: Sequence[tuple[float, float]], flowers: tuple[float, float, int] | None, turn: float,
                  sides: int = 14, ink: Paint = BLUE) -> None:  # fmt: skip
    """Blue drawing on a round piece of china: lines round it at some heights, and flowers with leaves round its belly."""
    with t.fine():
        for h, wide in bands:
            r0, r1 = profile_at(line, h) + 0.002, profile_at(line, h + wide) + 0.002
            skin(
                t,
                [
                    [at + Vector((r * math.cos(a), r * math.sin(a), v)) for a in spun(sides, turn)]
                    for v, r in ((h, r0), (h + wide, r1))
                ],
                ink,
            )
        if not flowers:
            return
        h, size, count = flowers

        def on(a: float, v: float) -> Vector:
            r = profile_at(line, h + v) + 0.003
            return at + Vector((r * math.cos(a), r * math.sin(a), h + v))

        r = profile_at(line, h)
        for k in range(count):
            a = turn + math.tau * k / count
            for p in range(5):
                b = math.tau * p / 5 + 0.3
                petal = [(0, 0), (0.42, 0.3), (1.0, 0.24), (1.1, 0.0), (1.0, -0.24), (0.42, -0.3)]
                points = []
                for far, off in petal:
                    u, v = (
                        size * (far * math.cos(b) - off * math.sin(b)),
                        size * (far * math.sin(b) + off * math.cos(b)),
                    )
                    points.append(on(a + u / r, v))
                t.face(points, ink.shaded(1.0 if p % 2 else 1.18), (math.cos(a), math.sin(a), 0))
            for s in (-1, 1):
                leaf = [(1.3, 0.3), (2.0, 0.9), (2.5, 0.55), (1.9, 0.2)]
                t.face(
                    [on(a + s * size * u / r, -size * v) for u, v in leaf],
                    ink.shaded(0.86),
                    (math.cos(a), math.sin(a), 0),
                )


def vase(t: Train, at: Vector, big: float, rng: random.Random, n: int) -> None:
    line = [
        (0.0, 0.1),
        (0.03, 0.105),
        (0.12, 0.13),
        (0.27, 0.185),
        (0.38, 0.19),
        (0.46, 0.15),
        (0.52, 0.082),
        (0.6, 0.066),
        (0.66, 0.084),
        (0.685, 0.105),
    ]
    line = [(h * big, r * big) for h, r in line]
    paints = [BLUE, CHINA, CHINA, CHINA, CHINA, BLUE.shaded(1.16), CHINA, CHINA, BLUE]
    cobalt = n % 4 < 2
    if cobalt:
        paints = [CHINA, BLUE, BLUE, BLUE, BLUE, CHINA, BLUE, BLUE, CHINA]
    with t.soft():
        lathe(t, at, line, paints, 14, Paint((60, 72, 116), "gloss"), n)
    painted_round(
        t,
        at,
        line,
        ((0.13 * big, 0.012), (0.42 * big, 0.012), (0.545 * big, 0.01), (0.575 * big, 0.01)),
        (0.3 * big, 0.05, 5),
        n,
        ink=CHINA if cobalt else BLUE,
    )


def ginger(t: Train, at: Vector, big: float, rng: random.Random, n: int) -> None:
    line = [(0.0, 0.1), (0.05, 0.13), (0.17, 0.185), (0.28, 0.195), (0.36, 0.16), (0.39, 0.095)]
    line = [(h * big, r * big) for h, r in line]
    lid = [
        (0.385, 0.105),
        (0.43, 0.112),
        (0.46, 0.1),
        (0.48, 0.04),
        (0.5, 0.022),
        (0.515, 0.034),
        (0.535, 0.0),
    ]
    with t.soft():
        lathe(t, at, line, [CHINA, CHINA, CHINA, CHINA, BLUE], 14, turn=n)
        lathe(
            t,
            at,
            [(h * big, r * big) for h, r in lid],
            [CHINA, BLUE.shaded(1.16), CHINA, BLUE, BLUE, BLUE],
            12,
            turn=n,
        )
    painted_round(
        t, at, line, ((0.06 * big, 0.014), (0.335 * big, 0.012)), (0.2 * big, 0.055, 5), n
    )


def teapot(t: Train, at: Vector, turn: float, rng: random.Random) -> None:
    line = [(0.0, 0.085), (0.02, 0.09), (0.08, 0.15), (0.15, 0.17), (0.22, 0.145), (0.255, 0.09)]
    with t.moved(*at, turn):
        zero = Vector((0, 0, 0.03))
        with t.soft():
            lathe(t, zero, line, [BLUE, CHINA, CHINA, CHINA, CHINA], 14)
            lathe(
                t,
                zero,
                [
                    (0.25, 0.098),
                    (0.265, 0.096),
                    (0.29, 0.05),
                    (0.3, 0.018),
                    (0.315, 0.026),
                    (0.335, 0.0),
                ],
                [BLUE, CHINA, CHINA, BLUE, BLUE],
                12,
            )
            spout = [
                Vector((0.13, 0, 0.12)),
                Vector((0.21, 0, 0.15)),
                Vector((0.245, 0, 0.21)),
                Vector((0.29, 0, 0.26)),
            ]
            rings = []
            for k, p in enumerate(spout):
                ahead = spout[min(3, k + 1)] - spout[max(0, k - 1)]
                rings.append(disc(p, ahead.normalized(), (0.05, 0.034, 0.024, 0.021)[k], 8))
            skin(t, rings, [CHINA, CHINA, BLUE], top=BLUE.shaded(0.5))
            t.pipe(
                [
                    (-0.14, 0, 0.23),
                    (-0.215, 0, 0.25),
                    (-0.25, 0, 0.19),
                    (-0.215, 0, 0.12),
                    (-0.15, 0, 0.1),
                ],
                0.014,
                CHINA,
                7,
                0.03,
            )
        painted_round(t, zero, line, ((0.225, 0.01),), (0.14, 0.036, 6), 0.4)


def bowls(t: Train, at: Vector, rng: random.Random) -> None:
    """A nest of bowls, one in another."""
    for k in range(4):
        z = 0.05 * k + 0.02
        line = [
            (0.0, 0.075),
            (0.03, 0.08),
            (0.07, 0.15),
            (0.14, 0.205),
            (0.145, 0.198),
            (0.08, 0.14),
        ]
        with t.soft():
            lathe(
                t,
                at + Vector((0, 0, z)),
                line,
                [BLUE, CHINA, CHINA, BLUE, CHINA],
                16,
                CHINA.shaded(0.9),
                k,
            )
        if k == 3:
            painted_round(t, at + Vector((0, 0, z)), line[:4], ((0.105, 0.012),), None, 0)
            with t.fine():
                middle = at + Vector((0, 0, z + 0.0815))
                for b in spun(6):
                    c, s = math.cos(b), math.sin(b)
                    t.face([middle + Vector((0.02 * c, 0.02 * s, 0)), middle + Vector((0.07 * c - 0.025 * s, 0.07 * s + 0.025 * c, 0)), middle + Vector((0.11 * c, 0.11 * s, 0)),
                            middle + Vector((0.07 * c + 0.025 * s, 0.07 * s - 0.025 * c, 0))], BLUE, (0, 0, 1))  # fmt: skip


def plates(t: Train, at: Vector, rng: random.Random, side: int) -> None:
    """Plates packed on edge, leaning on one another, the foremost facing the side."""
    lean = Vector((0, side * math.cos(0.32), math.sin(0.32)))
    for k in range(7):
        middle = at + Vector((0, side * (0.2 - 0.062 * k), 0.17))
        line = [(0.0, 0.1), (0.008, 0.11), (0.024, 0.2), (0.028, 0.2), (0.014, 0.115), (0.01, 0.0)]
        with t.soft():
            t.turned(middle - lean * 0.01, middle + lean, line, CHINA, 18, caps=False)
        for r0, r1, up in (
            ((0.158, 0.186, 0.029), (0.115, 0.123, 0.017)) if k == 0 else ((0.176, 0.19, 0.029),)
        ):
            _, first, second = frame(lean)
            outer, inner = (
                [
                    middle + lean * (by - 0.01) + (first * math.cos(a) + second * math.sin(a)) * far
                    for a in spun(18)
                ]
                for far, by in ((r1, up - 0.001), (r0, up - 0.006))
            )
            with nullcontext() if r0 > 0.15 else t.fine():
                for i in range(18):
                    n = (i + 1) % 18
                    t.face([outer[i], outer[n], inner[n], inner[i]], BLUE, lean)
        if k == 0:
            with t.fine():
                _, first, second = frame(lean)
                for b in spun(7):
                    way, off = (
                        first * math.cos(b) + second * math.sin(b),
                        second * math.cos(b) - first * math.sin(b),
                    )
                    foot = middle + lean * 0.004
                    t.face(
                        [
                            foot + way * 0.012,
                            foot + way * 0.05 + off * 0.022,
                            foot + way * 0.088,
                            foot + way * 0.05 - off * 0.022,
                        ],
                        BLUE.shaded(1.1),
                        lean,
                    )


def pots(t: Train, bed: Bed, rng: random.Random) -> None:
    """Clay pots in straw: lidded ones, jugs, and wide pans stacked."""
    clays = [Paint(c, "paint") for c in ((190, 104, 66), (172, 90, 56), (206, 124, 82))]
    up = straw_bed(t, bed, rng)
    for i, j, x, y in bed.spots(0.645, 0.66, 3):
        clay = clays[(i + j * 2) % 3].varied(rng, 0.06)
        at = Vector((x + rng.uniform(-0.03, 0.03), y + rng.uniform(-0.015, 0.015), up(x, y) - 0.05))
        kind = (i * 2 + j) % 5
        if kind in (0, 3):
            lidded(t, at, clay, rng)
        elif kind == 2:
            jug(t, at, rng.uniform(-50, 50) + (180 if i % 2 else 0), clay, rng)
        elif kind == 1:
            pans(t, at, clay, rng)
        else:
            crock(t, at, clay, rng)


def glazed(
    t: Train, at: Vector, line: Sequence[tuple[float, float]], h: float, glaze: Paint, turn: float
) -> None:
    """Glaze run down from a pot's shoulder, in tongues."""
    with t.fine():
        n = 28
        rng = random.Random(turn)
        lows = [h - rng.uniform(0.01, 0.075) * (1.6 if k % 4 == 0 else 0.7) for k in range(n)]
        spot = lambda a, v: (
            at
            + Vector(
                (
                    (profile_at(line, v) + 0.0025) * math.cos(a),
                    (profile_at(line, v) + 0.0025) * math.sin(a),
                    v,
                )
            )
        )
        for k in range(n):
            a, b = turn + math.tau * k / n, turn + math.tau * (k + 1) / n
            t.face(
                [spot(a, lows[k]), spot(b, lows[(k + 1) % n]), spot(b, h), spot(a, h)],
                glaze,
                (math.cos(a), math.sin(a), 0.1),
            )


def lidded(t: Train, at: Vector, clay: Paint, rng: random.Random) -> None:
    turn = rng.uniform(0, 6)
    line = [
        (0.0, 0.17),
        (0.05, 0.215),
        (0.16, 0.275),
        (0.27, 0.28),
        (0.36, 0.235),
        (0.39, 0.215),
        (0.41, 0.23),
        (0.425, 0.23),
    ]
    with t.soft():
        lathe(
            t,
            at,
            line,
            [
                clay.shaded(0.8),
                clay,
                clay,
                clay,
                clay.shaded(0.7),
                clay.shaded(1.1),
                clay.shaded(1.1),
            ],
            15,
            turn=turn,
        )
        lathe(
            t,
            at,
            [
                (0.42, 0.222),
                (0.45, 0.205),
                (0.49, 0.12),
                (0.505, 0.04),
                (0.52, 0.03),
                (0.545, 0.048),
                (0.565, 0.0),
            ],
            clay.shaded(1.08),
            13,
            turn=turn,
        )
        for s in (-1, 1):
            c, d = math.cos(turn + s * math.pi / 2), math.sin(turn + s * math.pi / 2)
            ear = [(0.27, 0.345), (0.325, 0.325), (0.325, 0.265), (0.265, 0.235)]
            t.pipe(
                [at + Vector((r * c, r * d, h)) for r, h in ear], 0.021, clay.shaded(0.95), 7, 0.03
            )
    glazed(t, at, line, 0.35, Paint((96, 52, 34), "gloss"), turn)
    with t.fine():
        for h in (0.13, 0.15):
            t.pipe(
                [
                    at
                    + Vector(
                        (
                            0.27 * math.cos(a) * (0.97 if h < 0.14 else 1.0),
                            0.27 * math.sin(a) * (0.97 if h < 0.14 else 1.0),
                            h,
                        )
                    )
                    for a in spun(20)
                ],
                0.004,
                clay.shaded(0.66),
                3,
                0,
                True,
            )


def jug(t: Train, at: Vector, turn: float, clay: Paint, rng: random.Random) -> None:
    line = [
        (0.0, 0.13),
        (0.04, 0.16),
        (0.16, 0.22),
        (0.3, 0.225),
        (0.42, 0.16),
        (0.5, 0.095),
        (0.57, 0.088),
        (0.62, 0.115),
        (0.625, 0.1),
        (0.56, 0.075),
    ]
    with t.moved(*at, turn):
        zero = Vector((0, 0, 0))
        with t.soft():
            lathe(
                t,
                zero,
                line,
                [
                    clay.shaded(0.8),
                    clay,
                    clay,
                    clay,
                    clay,
                    clay.shaded(0.85),
                    clay.shaded(1.1),
                    clay.shaded(1.15),
                    clay.shaded(0.5),
                ],
                14,
                clay.shaded(0.35),
            )
            t.pipe(
                [
                    (-0.095, 0, 0.585),
                    (-0.2, 0, 0.6),
                    (-0.255, 0, 0.5),
                    (-0.24, 0, 0.36),
                    (-0.19, 0, 0.32),
                ],
                0.02,
                clay.shaded(0.96),
                7,
                0.05,
            )
        glazed(t, zero, line[:8], 0.46, Paint((84, 98, 62), "gloss"), 1.0)


def crock(t: Train, at: Vector, clay: Paint, rng: random.Random) -> None:
    """A tall crock, a cloth tied over its mouth."""
    line = [(0.0, 0.19), (0.04, 0.215), (0.3, 0.235), (0.4, 0.21), (0.43, 0.19), (0.45, 0.215)]
    turn = rng.uniform(0, 6)
    with t.soft():
        lathe(
            t,
            at,
            line,
            [clay.shaded(0.8), clay, clay, clay.shaded(0.8), clay.shaded(1.1)],
            14,
            turn=turn,
        )
        ruffle = lambda a, h: 1 + 0.05 * math.sin(9 * a) * (h < 0.42)
        lathe(
            t,
            at,
            [
                (0.36, 0.25),
                (0.41, 0.215),
                (0.445, 0.222),
                (0.47, 0.21),
                (0.482, 0.12),
                (0.485, 0.0),
            ],
            LINEN,
            18,
            turn=turn,
            shape=ruffle,
        )
    with t.fine():
        cord(
            t,
            [at + Vector((0.222 * math.cos(a), 0.222 * math.sin(a), 0.415)) for a in spun(16)],
            0.008,
            ROPE.shaded(0.8),
            4,
            True,
        )
        for h in (0.1, 0.2):
            r = 0.215 + 0.077 * (h - 0.04)
            t.pipe(
                [at + Vector((r * math.cos(a), r * math.sin(a), h)) for a in spun(20)],
                0.0045,
                clay.shaded(0.62),
                3,
                0,
                True,
            )


def pans(t: Train, at: Vector, clay: Paint, rng: random.Random) -> None:
    """Wide pans stacked in one another."""
    for k in range(5):
        z = 0.075 * k
        line = [
            (0.0, 0.16),
            (0.02, 0.17),
            (0.12, 0.26),
            (0.14, 0.285),
            (0.155, 0.28),
            (0.13, 0.245),
            (0.04, 0.16),
        ]
        with t.soft():
            lathe(t, at + Vector((rng.uniform(-0.008, 0.008), rng.uniform(-0.008, 0.008), z)), line, [clay.shaded(0.8), clay, clay.shaded(1.1), clay.shaded(1.16), clay.shaded(0.9), clay.shaded(0.8)],
                  16, clay.shaded(0.72), k)  # fmt: skip


def stove_tiles(t: Train, bed: Bed, rng: random.Random) -> None:
    """Blue stove tiles packed on edge in straw, their faces out along both sides, and a few laid on top."""
    clay, blue, pale = (
        matte(206, 150, 104),
        Paint((72, 124, 178), "gloss"),
        Paint((190, 214, 232), "gloss"),
    )
    under(t, bed, STRAW.shaded(0.42), 0.2)
    size, count = 0.268, 19
    step = 2 * bed.half / count
    for level in range(4):
        for k in range(count):
            if level == 3 and not 1 < k < count - 2 or level == 2 and not 0 <= k < count:
                continue
            x, z = bed.x - bed.half + step * (k + 0.5), bed.z - 0.2 + (size + 0.004) * level
            tone = rng.uniform(0.92, 1.05)
            for s in (-1, 1):
                far = s * (bed.wide - 0.03)
                t.box(
                    (x - size / 2, x + size / 2),
                    tuple(sorted((far, far - s * 0.07))),
                    (z, z + size),
                    clay.shaded(tone),
                )
                tile_face(t, "side", (x, z + size / 2), far, s, size, blue.shaded(tone), pale, rng)
            if level == 3 or level == 2 and not 1 < k < count - 2:
                n = 13
                for i in range(1, n - 1):
                    y = bed.wide * 0.94 * (2 * (i + 0.5) / n - 1)
                    t.box(
                        (x - size / 2, x + size / 2),
                        (y - 0.052, y + 0.052),
                        (z + size - 0.12, z + size - rng.uniform(0.0, 0.012)),
                        clay.shaded(rng.uniform(0.86, 1.08)),
                    )
                    with t.fine():
                        line_on(
                            t,
                            "top",
                            (x - size / 2 + 0.02, x + size / 2 - 0.02),
                            (y + 0.03, y + 0.05),
                            z + size + 0.0012,
                            1,
                            blue.shaded(tone),
                        )
                        line_on(
                            t,
                            "top",
                            (x - 0.09, x + 0.09),
                            (y - 0.022, y + 0.012),
                            z + size + 0.0012,
                            1,
                            clay.shaded(0.6),
                        )
    top = bed.z - 0.2 + (size + 0.004) * 4
    for k in range(9):
        x = bed.x - bed.half + step * (3.1 + 1.55 * k)
        for s in (-1, 1):
            y = s * (0.42 + rng.uniform(-0.12, 0.12))
            if rng.random() < 0.18:
                continue
            with (
                t.moved(x, y, top + 0.075, rng.uniform(-14, 14)),
                t.moved(0, 0, 0, rng.uniform(6, 14) * s, "X"),
            ):
                t.box((-size / 2, size / 2), (-size / 2, size / 2), (-0.06, 0), clay)
                tile_face(t, "top", (0, 0), 0.0, 1, size, blue, pale, rng)
    level = lambda x, y: top - 0.002
    strands(t, bed.part(0.12, 0.88), level, 300, rng, STRAW, (0.1, 0.3), 0.012)


def tile_face(
    t: Train,
    plane: str,
    at: tuple[float, float],
    w: float,
    way: int,
    size: float,
    blue: Paint,
    pale: Paint,
    rng: random.Random,
) -> None:
    """A tile's glazed face: a raised border, a rosette in the middle and a quarter of another in each corner."""
    u0, v0 = at
    h = size / 2

    def patch(points: Sequence[tuple[float, float]], paint: Paint, up: float) -> None:
        if plane == "side":
            t.face([(u0 + u, w + way * up, v0 + v) for u, v in points], paint, (0, way, 0))
        else:
            t.face([(u0 + u, v0 + v, w + up) for u, v in points], paint, (0, 0, 1))

    square = lambda a: [(-a, -a), (a, -a), (a, a), (-a, a)]
    patch(square(h - 0.012), blue, 0.002)
    with t.faint(blue, 0.35):
        patch([(0.062 * math.cos(a), 0.062 * math.sin(a)) for a in spun(8)], pale, 0.0045)
    with t.fine():
        for a, b, paint, up in ((h - 0.02, h - 0.034, pale, 0.0035),):
            outer, inner = square(a), square(b)
            for k in range(4):
                n = (k + 1) % 4
                patch([outer[k], outer[n], inner[n], inner[k]], paint, up)
        for a in spun(8):
            c, s = math.cos(a), math.sin(a)
            petal = [(0.02, 0), (0.05, 0.016), (0.085, 0), (0.05, -0.016)]
            patch(
                [(u * c - v * s, u * s + v * c) for u, v in petal],
                pale if round(a / (math.pi / 4)) % 2 == 0 else pale.towards(blue, 0.4),
                0.0055,
            )
        patch(
            [(0.018 * math.cos(a), 0.018 * math.sin(a)) for a in spun(7)],
            Paint((222, 178, 84), "gloss"),
            0.0065,
        )
        for su in (-1, 1):
            for sv in (-1, 1):
                c = h - 0.036
                patch(
                    [
                        (su * c, sv * c),
                        (su * (c - 0.04), sv * c),
                        (su * (c - 0.03), sv * (c - 0.03)),
                        (su * c, sv * (c - 0.04)),
                    ],
                    pale,
                    0.0035,
                )


def glass(t: Train, bed: Bed, rng: random.Random) -> None:
    """Panes of glass leant on wooden frames along both sides, their feet in straw."""
    pane, glint, wood = (
        Paint((122, 164, 178), "gloss"),
        Paint((196, 220, 226), "gloss"),
        matte(178, 130, 80),
    )
    under(t, bed, matte(96, 74, 50), 0.2)
    count = 4
    step = 2 * bed.half / count
    foot, head, high, low = bed.wide * 0.9, 0.05, 1.02, bed.z - 0.14
    for k in range(count):
        x = bed.x - bed.half + step * (k + 0.5)
        a, b = x - step * 0.45, x + step * 0.45

        def on(u: float, s: float, w: float, out: int) -> Vector:
            """A spot on the slope of a frame: along the wagon, up it, and off it."""
            slope = Vector((0, -out * (foot - head), high)).normalized()
            away = Vector((0, out * slope.z, abs(slope.y)))
            return (
                Vector((u, out * foot, low + 0.05))
                + slope * s * math.hypot(foot - head, high)
                + away * w
            )

        def patch(
            u0: float, u1: float, s0: float, s1: float, w: float, out: int, paint: Paint
        ) -> None:
            corners = [
                on(u0, s0, w, out),
                on(u1, s0, w, out),
                on(u1, s1, w, out),
                on(u0, s1, w, out),
            ]
            t.face(corners, paint, on(u0, 0.5, 1, out) - on(u0, 0.5, 0, out))

        def board(
            u0: float, u1: float, s0: float, s1: float, w0: float, w1: float, out: int, paint: Paint
        ) -> None:
            corner = [
                [on(u, s, w, out) for u, s in ((u0, s0), (u1, s0), (u1, s1), (u0, s1))]
                for w in (w0, w1)
            ]
            middle = sum(corner[0] + corner[1], Vector()) / 8
            faces = [corner[0], corner[1]] + [
                [corner[0][i], corner[0][(i + 1) % 4], corner[1][(i + 1) % 4], corner[1][i]]
                for i in range(4)
            ]
            for face in faces:
                t.face(face, paint, sum(face, Vector()) / 4 - middle)

        for out in (-1, 1):
            board(a, b, -0.02, 0.025, -0.02, 0.12, out, wood.shaded(0.9))
            for u in (a, x - 0.03, b - 0.06):
                board(u, u + 0.06, -0.02, 1.02, -0.05, 0.0, out, wood.varied(rng, 0.08))
            sheets = 6
            tops = [1.0 - 0.03 * n - rng.uniform(0, 0.012) for n in range(sheets)]
            thick = 0.013
            c, d = a + 0.03, b - 0.03
            board(c, d, 0.03, tops[0], 0.002, thick * (sheets - 1), out, pane.shaded(0.8))
            last = tops[-1] - 0.03
            board(c + 0.012, d - 0.012, 0.03, last, thick * (sheets - 1), thick * sheets, out, pane)
            w = thick * sheets
            for u0, u1, s0, s1 in (
                (0.07, 0.2, 0.48, 0.9),
                (0.27, 0.33, 0.6, 0.9),
                (0.7, 0.76, 0.14, 0.4),
            ):
                shift = 0.09
                p = [on(c + (d - c) * u0, last * s0, w + 0.0012, out), on(c + (d - c) * u1, last * s0, w + 0.0012, out),
                     on(c + (d - c) * (u1 + shift), last * s1, w + 0.0012, out), on(c + (d - c) * (u0 + shift), last * s1, w + 0.0012, out)]  # fmt: skip
                t.face(p, glint, on(x, 0.5, 1, out) - on(x, 0.5, 0, out))
            with t.fine():
                for n in range(1, sheets):
                    w = thick * n
                    board(
                        c + 0.002 * n,
                        d - 0.002 * n,
                        tops[n - 1] - 0.03,
                        tops[n],
                        w - 0.004,
                        w,
                        out,
                        Paint((118, 190, 186), "gloss"),
                    )
                    for u, face in ((c, -1), (d, 1)):
                        edge = [
                            on(u + face * 0.0015, s, v, out)
                            for s, v in (
                                (0.03, w - 0.003),
                                (tops[n], w - 0.003),
                                (tops[n], w + 0.001),
                                (0.03, w + 0.001),
                            )
                        ]
                        t.face(edge, Paint((96, 168, 166), "gloss"), (face, 0, 0))
                for u in (c + 0.25, d - 0.25):
                    board(
                        u - 0.025,
                        u + 0.025,
                        -0.03,
                        1.05,
                        thick * sheets + 0.001,
                        thick * sheets + 0.012,
                        out,
                        wood.varied(rng, 0.12),
                    )
                    p = on(u, 0.93, thick * sheets + 0.012, out)
                    way = on(x, 0.5, 1, out) - on(x, 0.5, 0, out)
                    t.turned(p, p + way, [(0, 0.012), (0.006, 0.01)], DARK_IRON, 6)
        ridge = low + 0.05 + high
        t.box(
            (a - 0.01, b + 0.01),
            (-head - 0.03, head + 0.03),
            (ridge - 0.02, ridge + 0.05),
            wood,
            0.004,
        )
        with t.fine():
            for u in (a + 0.12, b - 0.12):
                loop = [
                    Vector((u, -0.09, ridge - 0.05)),
                    Vector((u, -0.085, ridge + 0.058)),
                    Vector((u, 0.085, ridge + 0.058)),
                    Vector((u, 0.09, ridge - 0.05)),
                ]
                cord(t, loop, 0.012)
    for s in (-1, 1):
        for n in range(26):
            x = bed.x - bed.half + 2 * bed.half * (n + 0.5) / 26
            r = rng.uniform(0.07, 0.11)
            with t.soft():
                lathe(
                    t,
                    (x, s * 0.95, bed.z - 0.14),
                    [(0, r * 1.25), (0.05, r), (0.1, 0.0)],
                    STRAW.varied(rng, 0.2),
                    7,
                    shape=lambda a, h: 1.3 if abs(math.cos(a)) > 0.7 else 0.8,
                )
    for s in (-1, 1):
        with t.moved(0, s * 0.93, 0):
            strands(
                t,
                Bed(bed.half, 0.08, bed.z, bed.floor, bed.x),
                lambda x, y: bed.z - 0.06,
                170,
                rng,
                STRAW,
                (0.1, 0.3),
                0.012,
            )


# Trunks and strongboxes


def luxuries(t: Train, bed: Bed, rng: random.Random) -> None:
    """Purple trunks with gilt corners, a casket open on pearls and gold, and striped hat boxes with bows."""
    purple = Paint((112, 56, 130), "paint")
    under(t, bed, matte(50, 34, 56), 0.24)
    back = bed.part(0.0, 0.565)
    for i, j, x, y in back.spots(0.97, 0.98, 2):
        z = bed.z - 0.14
        chest(
            t,
            (x - 0.46, x + 0.46),
            (y - 0.455, y + 0.455),
            (z, z + 0.5),
            purple.shaded(rng.uniform(0.92, 1.1)),
            BRASS,
            rng,
            "PARIS" if (i + j) % 2 else "LYON",
        )
    casket(t, (back.x - 0.3, 0.0, bed.z + 0.36), purple.shaded(1.24), rng)
    candlestick(t, (back.x + 0.62, -0.42, bed.z + 0.362), rng)
    clock(t, (back.x + 0.66, 0.42, bed.z + 0.362), rng)
    pairs = (((206, 150, 206), (244, 232, 240)), ((226, 176, 74), (112, 56, 130)))
    for i, j, x, y in bed.part(0.585, 1.0).spots(0.72, 0.98, 2):
        a, b = (Paint(c, "paint") for c in pairs[(i + j) % 2])
        hat_box(t, (x, y, bed.z - 0.16), 0.335, rng.uniform(0.4, 0.52), a, b, rng)
        if (i + j) % 2 == 0 and i != 1:
            a, b = (Paint(c, "paint") for c in pairs[(i + j + 1) % 2])
            hat_box(t, (x, y, bed.z + 0.36), 0.26, 0.27, a, b, rng, False)


def casket(t: Train, at: Sequence[float], paint: Paint, rng: random.Random) -> None:
    """An open casket on trunks: its lid thrown back, pearls, coins and a goblet in it."""
    x, y, z = at
    half, deep, high = 0.5, 0.36, 0.3
    inside = matte(64, 30, 76)
    d = 0.035
    for v in (y - deep, y + deep - d):
        t.box((x - half, x + half), (v, v + d), (z, z + high), paint)
    for u in (x - half, x + half - d):
        t.box((u, u + d), (y - deep + d, y + deep - d), (z, z + high), paint)
    e = 0.04
    for u in (x - half - 0.006, x + half + 0.006 - e):
        for v in (y - deep - 0.006, y + deep + 0.006 - e):
            t.box((u, u + e), (v, v + e), (z, z + high + 0.004), BRASS)
    for v in (y - deep - 0.006, y + deep - d - 0.003):
        t.box(
            (x - half + e, x + half - e),
            (v, v + d + 0.009),
            (z + high - 0.03, z + high + 0.004),
            BRASS,
        )
    for u in (x - half - 0.006, x + half - d - 0.003):
        t.box(
            (u, u + d + 0.009),
            (y - deep + e, y + deep - e),
            (z + high - 0.03, z + high + 0.004),
            BRASS,
        )
    t.box((x - half + d, x + half - d), (y - deep + d, y + deep - d), (z, z + high - 0.09), inside)
    hinge = x - half
    with t.moved(hinge, y, z + high + 0.01, -18, "Y"):
        t.box((-0.05, 0.0), (-deep, deep), (0.0, 0.62), paint, 0.006)
        t.box((-0.13, -0.05), (-deep + 0.03, deep - 0.03), (0.03, 0.59), paint.shaded(0.9), 0.02)
        for v in (-deep - 0.004, deep + 0.004 - e):
            t.box((-0.056, 0.004), (v, v + e), (0.0, 0.624), BRASS)
        t.box((-0.056, 0.004), (-deep + e, deep - e), (0.584, 0.624), BRASS)
        t.box((-0.002, 0.006), (-deep + e, deep - e), (0.03, 0.584), inside.shaded(1.3))
        with t.fine():
            for i in range(6):
                for k in range(5):
                    p = Vector((0.006, -deep + 0.1 + 0.112 * i + 0.056 * (k % 2), 0.09 + 0.105 * k))
                    if abs(p.y) < deep - 0.05:
                        t.turned(
                            p,
                            p + Vector((1, 0, 0)),
                            [(0, 0.012), (0.006, 0.009), (0.009, 0)],
                            BRASS,
                            6,
                        )
    colors = [Paint((250, 244, 236), "gloss"), BRASS, Paint((244, 204, 96), "metal")]
    level = z + high - 0.06
    for k in range(5):
        for n in range(4):
            p = (
                x - 0.36 + 0.18 * k + rng.uniform(-0.02, 0.02),
                y - 0.24 + 0.16 * n + rng.uniform(-0.02, 0.02),
                level + 0.05 * rng.random(),
            )
            ball(t, p, 0.075, colors[(k + 2 * n) % 3].shaded(rng.uniform(0.9, 1.04)), 8, 3)
    with t.fine():
        for _ in range(130):
            p = Vector(
                (
                    x + rng.uniform(-0.42, 0.42),
                    y + rng.uniform(-0.29, 0.29),
                    level + 0.07 + rng.uniform(-0.02, 0.05),
                )
            )
            if rng.random() < 0.5:
                ball(t, p, 0.018, colors[0], 6, 2)
            else:
                way = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 1)).normalized()
                t.turned(p, p + way, [(0, 0.026), (0.006, 0.026)], colors[2].varied(rng, 0.1), 9)
        for v in (-0.2, 0.18):
            string = drape(
                [
                    (x + 0.1, y + v, z + high + 0.05),
                    (x + half + 0.015, y + v * 0.8, z + high + 0.015),
                ],
                0.0,
                5,
            ) + drape(
                [
                    (x + half + 0.018, y + v * 0.8, z + high),
                    (x + half + 0.02, y + v * 0.5, z + 0.12),
                ],
                0.02,
                6,
            )
            for p in string:
                ball(t, p, 0.0165, colors[0], 6, 2)


def candlestick(t: Train, at: Sequence[float], rng: random.Random) -> None:
    """A gilt candlestick with three arms."""
    x, y, z = at
    gold = Paint((226, 180, 78), "metal")
    with t.soft():
        lathe(
            t,
            at,
            [
                (0, 0.13),
                (0.02, 0.135),
                (0.035, 0.08),
                (0.06, 0.035),
                (0.1, 0.05),
                (0.13, 0.026),
                (0.26, 0.022),
                (0.3, 0.04),
                (0.33, 0.022),
                (0.4, 0.03),
            ],
            gold,
            12,
        )
        for a in (0.0, 2.1, 4.2):
            c, s = math.cos(a + 0.5), math.sin(a + 0.5)
            t.pipe(
                [
                    (x, y, z + 0.32),
                    (x + 0.1 * c, y + 0.1 * s, z + 0.27),
                    (x + 0.17 * c, y + 0.17 * s, z + 0.33),
                    (x + 0.17 * c, y + 0.17 * s, z + 0.4),
                ],
                0.012,
                gold,
                7,
                0.05,
            )
            lathe(
                t,
                (x + 0.17 * c, y + 0.17 * s, z + 0.39),
                [(0, 0.016), (0.015, 0.045), (0.022, 0.045), (0.026, 0.02), (0.05, 0.022)],
                gold,
                9,
            )
            lathe(
                t,
                (x + 0.17 * c, y + 0.17 * s, z + 0.43),
                [(0, 0.016), (0.17, 0.015), (0.178, 0)],
                matte(250, 244, 226),
                7,
            )
        lathe(t, (x, y, z + 0.4), [(0, 0.02), (0.015, 0.05), (0.022, 0.05), (0.03, 0.022)], gold, 9)
        lathe(t, (x, y, z + 0.42), [(0, 0.017), (0.2, 0.016), (0.208, 0)], matte(250, 244, 226), 7)


def clock(t: Train, at: Sequence[float], rng: random.Random) -> None:
    """A gilt mantel clock, its dial towards the side."""
    x, y, z = at
    gold, dark = Paint((222, 174, 72), "metal"), Paint((70, 38, 50), "gloss")
    side = 1 if y > 0 else -1
    t.box((x - 0.2, x + 0.2), (y - 0.1, y + 0.1), (z, z + 0.05), dark, 0.006)
    t.box((x - 0.16, x + 0.16), (y - 0.08, y + 0.08), (z + 0.05, z + 0.34), dark, 0.006)
    outline = [(0.17, 0.34)] + [
        (0.17 * math.cos(a), 0.34 + 0.13 * math.sin(a))
        for a in [math.pi * k / 10 for k in range(11)]
    ]
    t.sheet("side", [(x + u, z + v) for u, v in outline[1:]], (y - 0.08, y + 0.08), dark)
    for u in (-0.185, 0.185):
        lathe(
            t,
            (x + u, y + side * 0.06, z + 0.05),
            [(0, 0.024), (0.02, 0.018), (0.27, 0.015), (0.29, 0.026)],
            gold,
            8,
        )
    t.box((x - 0.215, x + 0.215), (y - 0.105, y + 0.105), (z + 0.335, z + 0.36), gold, 0.004)
    face = Vector((x, y + side * 0.081, z + 0.21))
    t.turned(
        face,
        face + Vector((0, side, 0)),
        [(0, 0.115), (0.014, 0.112), (0.014, 0.094)],
        gold,
        18,
        caps=False,
    )
    t.face(
        [face + Vector((0.1 * math.cos(a), side * 0.01, 0.1 * math.sin(a))) for a in spun(18)],
        matte(250, 248, 240),
        (0, side, 0),
    )
    with t.fine():
        for k in range(12):
            a = math.tau * k / 12
            c, s = math.cos(a), math.sin(a)
            p, q = (
                face + Vector((0.072 * c, side * 0.0115, 0.072 * s)),
                face + Vector((0.088 * c, side * 0.0115, 0.088 * s)),
            )
            w = Vector((-s, 0, c)) * 0.004
            t.face([p - w, p + w, q + w, q - w], INK, (0, side, 0))
        for a, long in ((1.05, 0.05), (2.6, 0.075)):
            c, s = math.cos(a), math.sin(a)
            w = Vector((-s, 0, c)) * 0.004
            p, q = (
                face + Vector((0, side * 0.013, 0)),
                face + Vector((long * c, side * 0.013, long * s)),
            )
            t.face([p - w, p + w, q + w * 0.4, q - w * 0.4], matte(24, 22, 24), (0, side, 0))
        lathe(
            t,
            (x, y, z + 0.465),
            [(0, 0.03), (0.02, 0.014), (0.045, 0.034), (0.075, 0.03), (0.1, 0.008), (0.13, 0)],
            gold,
            9,
        )


def hat_box(
    t: Train,
    at: Sequence[float],
    r: float,
    high: float,
    a: Paint,
    b: Paint,
    rng: random.Random,
    bow: bool = True,
) -> None:
    """A round hat box striped up and down, its lid edged in the other colour, a ribbon tied over it."""
    x, y, z = at
    sides, turn = 24, rng.uniform(0, 1)
    lathe(t, at, [(0, r), (high - 0.06, r)], lambda k, i: a if i % 4 < 2 else b, sides, turn=turn)
    lathe(
        t,
        at,
        [
            (high - 0.075, r + 0.004),
            (high - 0.075, r + 0.014),
            (high, r + 0.014),
            (high + 0.006, r + 0.004),
        ],
        b.shaded(0.94),
        sides,
        b.shaded(1.02),
        turn,
    )
    ribbon = Paint((150, 36, 66), "gloss") if a.rgb[2] > 150 else Paint((246, 238, 226), "gloss")
    with t.fine():
        for h in (high - 0.07, high - 0.008):
            t.pipe(
                [
                    (x + (r + 0.015) * math.cos(c), y + (r + 0.015) * math.sin(c), z + h)
                    for c in spun(sides, turn)
                ],
                0.0035,
                BRASS,
                3,
                0,
                True,
            )
        for flip in (0, 1):
            c, s = math.cos(turn + flip * math.pi / 2), math.sin(turn + flip * math.pi / 2)
            way, off = Vector((c, s, 0)), Vector((-s, c, 0)) * 0.024
            far = r + 0.018
            line = [way * -far + Vector((0, 0, 0.02)), way * -far + Vector((0, 0, high + 0.004)), way * -(far - 0.02) + Vector((0, 0, high + 0.0095)),
                    way * (far - 0.02) + Vector((0, 0, high + 0.0095)), way * far + Vector((0, 0, high + 0.004)), way * far + Vector((0, 0, 0.02))]  # fmt: skip
            for p, q in pairwise([Vector(at) + v for v in line]):
                middle = (p + q) / 2 - Vector((x, y, z + high * 0.5))
                t.face([p - off, q - off, q + off, p + off], ribbon, middle)
        if bow:
            top = Vector((x, y, z + high + 0.012))
            for s in (-1, 1):
                c, d = math.cos(turn + 0.6) * s, math.sin(turn + 0.6) * s
                way, off = Vector((c, d, 0)), Vector((-d, c, 0))
                loop = [
                    (0.0, 0.0, 0.012),
                    (0.05, 0.05, 0.03),
                    (0.12, 0.075, 0.034),
                    (0.145, 0.035, 0.032),
                    (0.1, 0.004, 0.03),
                    (0.0, 0.0, 0.012),
                ]
                spots = [(top + way * u + Vector((0, 0, h)), off * w) for u, h, w in loop]
                for (p, w0), (q, w1) in pairwise(spots):
                    t.face([p - w0, q - w1, q + w1, p + w0], ribbon, (0, 0, 1))
                    t.face([p - w0, q - w1, q + w1, p + w0], ribbon.shaded(0.72), (0, 0, -1))
                tail = [
                    (top, 0.012),
                    (top + way * 0.08 - off * 0.07 + Vector((0, 0, 0.012)), 0.024),
                    (top + way * 0.17 - off * 0.1 + Vector((0, 0, -0.004)), 0.03),
                ]
                for (p, w0), (q, w1) in pairwise(tail):
                    t.face(
                        [p - off * w0, q - off * w1, q + off * w1, p + off * w0],
                        ribbon.shaded(0.92),
                        (0, 0, 1),
                    )
            ball(t, top + Vector((0, 0, 0.004)), 0.022, ribbon.shaded(0.86), 7, 2)


def bullion(t: Train, bed: Bed, rng: random.Random, metal: Paint, words: str) -> None:
    """Ingots stacked crosswise on boards, each stamped."""
    t.box(
        (bed.x - bed.half, bed.x + bed.half),
        (-bed.wide, bed.wide),
        (bed.z - 0.06, bed.z - 0.012),
        matte(120, 92, 64),
    )
    with t.fine():
        for k in range(12):
            u = bed.x - bed.half + 2 * bed.half * (k + 0.5) / 12
            half = bed.half / 12 - 0.004
            t.box(
                (u - half, u + half),
                (-bed.wide - 0.004, bed.wide + 0.004),
                (bed.z - 0.012, bed.z),
                matte(142, 110, 76).varied(rng, 0.14),
                0.003,
            )
    high = 0.105
    for level in range(6):
        along = level % 2 == 0
        inset = (0.0, 0.0, 0.03, 0.05, 0.1, 0.15)[level]
        on = bed.part(inset, 1 - inset)
        rows = 7 if along else 4
        half = bed.wide * (1 - 0.03 * level) * (1.0 if level < 4 else 0.86 if level == 4 else 0.74)
        if level >= 4:
            rows = 6 if along else 3
        for _, j, x, y in Bed(on.half, half, on.z, on.floor, on.x).spots(
            0.42 if along else 0.235, 2 * half / rows, rows
        ):
            inner = (
                0 < j < rows - 1 and level < 4 and on.x - on.half + 0.5 < x < on.x + on.half - 0.5
            )
            if inner and level < 3:
                continue
            du, dv = (
                (0.2, min(0.112, half / rows - 0.006))
                if along
                else (0.108, min(0.215, half / rows - 0.008))
            )
            ingot(
                t,
                (x + rng.uniform(-0.004, 0.004), y, bed.z + high * level),
                du,
                dv,
                high - 0.004,
                metal.shaded(rng.uniform(0.9, 1.06)),
                along,
                words if level >= 4 or j in (0, rows - 1) and level % 2 else "",
                1 if y > 0 else -1,
            )


def ingot(
    t: Train,
    at: Sequence[float],
    du: float,
    dv: float,
    high: float,
    metal: Paint,
    along: bool,
    words: str,
    side: int,
) -> None:
    x, y, z = at
    lip = 0.026
    low = [Vector((x + a * du, y + b * dv, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    edge = [
        Vector((x + a * (du - lip * 0.8), y + b * (dv - lip * 0.8), z + high * 0.9))
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    top = [
        Vector((x + a * (du - lip * 1.25), y + b * (dv - lip * 1.25), z + high))
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    skin(t, [low, edge, top], [metal.shaded(0.94), metal.shaded(1.14)], top=metal.shaded(1.02))
    if words:
        with t.fine():
            c, d = du - 0.055, dv - 0.05
            rim = [(x - c, y - d), (x + c, y - d), (x + c, y + d), (x - c, y + d)]
            for (u0, v0), (u1, v1) in zip(rim, rim[1:] + rim[:1], strict=True):
                a, b = sorted((u0, u1)), sorted((v0, v1))
                line_on(
                    t,
                    "top",
                    (a[0] - 0.002, a[1] + 0.002),
                    (b[0] - 0.002, b[1] + 0.002),
                    z + high + 0.0012,
                    1,
                    metal.shaded(0.62),
                )
            turn = (0 if side < 0 else 180) if along else 90
            t.lettering(
                words,
                "top",
                z + high,
                (x, y),
                0.034,
                metal.shaded(0.5),
                "slab",
                None,
                depth=0.0014,
                turn=turn,
                curves=1,
            )


def gold(t: Train, bed: Bed, rng: random.Random) -> None:
    bullion(t, bed, rng, Paint((232, 162, 32), "gloss"), "999 GOLD")


def silver(t: Train, bed: Bed, rng: random.Random) -> None:
    bullion(t, bed, rng, Paint((206, 212, 222), "metal"), "SILVER")


def diamonds(t: Train, bed: Bed, rng: random.Random) -> None:
    """Strongboxes standing open, heaped with cut stones."""
    steel, trim = Paint((74, 82, 104), "metal"), Paint((186, 196, 212), "metal")
    stones = [
        Paint(c, "gloss")
        for c in ((130, 200, 240), (176, 222, 250), (92, 172, 226), (206, 236, 252))
    ]
    t.box(
        (bed.x - bed.half, bed.x + bed.half),
        (-bed.wide, bed.wide),
        (bed.z - 0.06, bed.z),
        matte(96, 78, 62),
    )
    for _, j, x, y in bed.spots(1.12, 0.878, 2):
        strongbox(t, (x, y, bed.z), 1 if j else -1, steel.varied(rng, 0.05), trim, stones, rng)


def strongbox(
    t: Train,
    at: Sequence[float],
    side: int,
    steel: Paint,
    trim: Paint,
    stones: Sequence[Paint],
    rng: random.Random,
) -> None:
    """An iron box riveted together, lined in dark velvet, a heap of cut stones standing over its rim."""
    x, y, z = at
    half, deep, high, d = 0.5, 0.385, 0.42, 0.04
    velvet = matte(36, 44, 74)
    for v in (y - deep, y + deep - d):
        t.box((x - half, x + half), (v, v + d), (z, z + high), steel)
    for u in (x - half, x + half - d):
        t.box((u, u + d), (y - deep + d, y + deep - d), (z, z + high), steel)
    inner = (x - half + d, x + half - d), (y - deep + d, y + deep - d)
    between(t, *inner, z + high - 0.06, velvet, stones[2].shaded(0.62))
    e = 0.05
    with t.faint(steel, 0.5):
        for u in (x - half - 0.006, x + half + 0.006 - e):
            for v in (y - deep - 0.006, y + deep + 0.006 - e):
                t.box((u, u + e), (v, v + e), (z, z + high + 0.004), trim)
        for v in (y - deep - 0.006, y + deep - d - 0.003):
            lid = z + high - 0.045, z + high + 0.004
            t.box((x - half + e, x + half - e), (v, v + d + 0.009), lid, trim)
            t.box((x - half + e, x + half - e), (v, v + d + 0.009), (z, z + 0.04), trim)
        for u in (x - half - 0.006, x + half - d - 0.003):
            lid = z + high - 0.045, z + high + 0.004
            t.box((u, u + d + 0.009), (y - deep + e, y + deep - e), lid, trim)
    wall = y + side * (deep + 0.004)
    t.box(
        (x - 0.075, x + 0.075),
        tuple(sorted((wall, wall - side * 0.012))),
        (z + 0.13, z + 0.32),
        trim,
        0.004,
    )
    with t.fine():
        for s, plate in ((-1, y - deep), (1, y + deep)):
            for u in even_run(x - half + 0.09, x + half - 0.09, 0.1):
                for v in (z + 0.065, z + high - 0.07):
                    p = Vector((u, plate, v))
                    t.turned(
                        p, p + Vector((0, s, 0)), [(0, 0.012), (0.006, 0.008)], steel.shaded(1.4), 5
                    )
        t.turned(
            (x, wall, z + 0.245),
            (x, wall + side, z + 0.245),
            [(0, 0.03), (0.005, 0.028)],
            steel.shaded(0.7),
            12,
        )
        t.box(
            (x - 0.008, x + 0.008),
            tuple(sorted((wall, wall + side * 0.007))),
            (z + 0.19, z + 0.24),
            matte(24, 24, 30),
        )
        for s in (-1, 1):
            u = x + s * 0.3
            t.box(
                (u - 0.028, u + 0.028),
                tuple(sorted((wall, wall + side * 0.008))),
                (z + 0.04, z + high - 0.045),
                trim.shaded(0.8),
                0.002,
            )
        for s, end in ((-1, x - half), (1, x + half)):
            t.pipe(
                [
                    (end, y - 0.09, z + 0.24),
                    (end + s * 0.03, y - 0.09, z + 0.21),
                    (end + s * 0.03, y + 0.09, z + 0.21),
                    (end, y + 0.09, z + 0.24),
                ],
                0.01,
                trim.shaded(0.8),
                6,
                0.02,
            )
    level = z + high - 0.05
    heap = lambda far, up: [
        (x + 0.41 * far * math.cos(a), y + 0.3 * far * math.sin(a), level + up) for a in spun(12)
    ]
    with t.soft(), t.tinted(patches(0.09, 0.5, 9 * x + y)):
        heaped = stones[1].shaded(0.94)
        skin(
            t,
            [heap(0.84, 0.0), heap(0.7, 0.06), heap(0.42, 0.13), heap(0.16, 0.17)],
            heaped,
            top=heaped,
        )
    for count, reach, up, big in (
        (19, 0.92, 0.045, 0.08),
        (11, 0.66, 0.115, 0.086),
        (4, 0.34, 0.185, 0.092),
    ):
        with t.fine() if count > 11 else nullcontext():
            for k in range(count):
                far, a = reach * math.sqrt((k + 0.5) / count), 2.39996 * k + up * 40
                p = Vector(
                    (
                        x + far * 0.4 * math.cos(a) * 1.06,
                        y + far * 0.29 * math.sin(a) * 1.06,
                        level + up + rng.uniform(-0.012, 0.012),
                    )
                )
                gem(t, p, big * rng.uniform(0.85, 1.15), stones[(k * 3 + count) % 4], rng)
    with t.fine():
        for k in range(46):
            far, a = math.sqrt((k + 0.5) / 46), 2.39996 * k
            p = Vector(
                (
                    x + far * 0.41 * math.cos(a),
                    y + far * 0.3 * math.sin(a),
                    level + 0.06 + 0.17 * (1 - far**1.6),
                )
            )
            gem(t, p, rng.uniform(0.02, 0.034), rng.choice(stones), rng)


def gem(t: Train, at: Vector, r: float, paint: Paint, rng: random.Random) -> None:
    """A brilliant: a table, a crown of facets and a pointed foot, lying as it fell."""
    way = Vector((rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7), 1)).normalized()
    _, first, second = frame(way)
    turn = rng.uniform(0, 6)
    ring = lambda far, up, n, off=0.0: [
        at + way * up * r + (first * math.cos(a) + second * math.sin(a)) * far * r
        for a in spun(n, turn + off)
    ]
    girdle, table_, foot = ring(1.0, 0.0, 6), ring(0.55, 0.42, 6, 0.5), at - way * r * 0.8
    tones = (1.0, 0.76, 1.2, 0.9, 1.1, 0.82)
    for k in range(6):
        n = (k + 1) % 6
        t.face([girdle[k], girdle[n], table_[k]], paint.shaded(tones[k]))
        t.face([girdle[n], table_[n], table_[k]], paint.shaded(tones[n] * 1.06))
        t.face([girdle[n], girdle[k], foot], paint.shaded(tones[k] * 0.7))
    t.face(table_, Paint((250, 254, 255), "gloss"), way)


# Iron and steel


def castings(t: Train, bed: Bed, rng: random.Random) -> None:
    """Iron castings: a stove with its pipe, wheels stood in a rack, and pipes, with pots and pans among them."""
    iron = Paint((86, 86, 93), "iron")
    under(t, bed, matte(48, 46, 46), 0.24)
    x0, _ = bed.span
    stove(t, (x0 + 0.56, 0.0, bed.z - 0.22), iron, rng)
    for s in (-1, 1):
        kettle(t, (x0 + 0.3, s * 0.76, bed.z - 0.2), iron.shaded(0.86), rng)
        kettle(t, (x0 + 0.86, s * 0.78, bed.z - 0.2), iron.shaded(0.94), rng)
    for i, _, x, _ in bed.part(0.235, 0.62).spots(0.5, 9, 1):
        for y in (-0.66, -0.22, 0.22, 0.66):
            if (i + round(y * 3)) % 7 == 5:
                continue
            tone = rng.choice((0.94, 1.06, 1.16))
            wheel(
                t,
                (x + rng.uniform(-0.03, 0.03), y, bed.z + 0.26),
                0.44,
                iron.shaded(tone),
                rng,
                6 if i % 2 else 5,
            )
    beam = matte(142, 108, 72)
    for y in (-0.88, 0.0, 0.88):
        a, b = bed.part(0.23, 0.625).span
        t.box((a, b), (y - 0.05, y + 0.05), (bed.z - 0.22, bed.z - 0.06), beam, 0.004)
    r, apart, rise = 0.133, 0.335, 0.285
    a, b = bed.part(0.64, 1.0).span
    for row in range(4):
        many = 6 - row
        for k in range(many):
            y = (k - (many - 1) / 2) * apart
            z = bed.z - 0.06 + rise * row
            flip = (k + row) % 2 == 0
            cast_pipe(
                t,
                (a + 0.02, b - 0.02),
                (y, z),
                r,
                iron.shaded(rng.uniform(0.9, 1.14)),
                flip,
                rng,
            )
    leans, over = math.atan2(apart / 2, rise), r + 0.012
    low, high = (2.5 * apart, bed.z - 0.06), (apart, bed.z - 0.06 + 3 * rise)
    half = [(low[0] + over, bed.z - 0.2)] + [
        (y + over * math.cos(c), z + over * math.sin(c))
        for (y, z), turns in ((low, (0, 0.5, 1)), (high, (1, 1.35, 1.7)))
        for c in (leans * k if k <= 1 else leans + (math.pi / 2 - leans) * (k - 1) for k in turns)
    ]
    half.append((high[0], high[1] + over))
    with t.fine():
        for u in (a + 0.45, b - 0.45):
            cord(t, [(u, -y, z) for y, z in half] + [(u, y, z) for y, z in reversed(half)], 0.013)


def stove(t: Train, at: Sequence[float], iron: Paint, rng: random.Random) -> None:
    """A cast iron stove on lion's feet: ornamented sides, a fire door with a mica window each way, plates on top, its pipe."""
    x, y, z = at
    half, wide, z0, z1 = 0.36, 0.46, z + 0.17, z + 0.8
    t.box((x - half, x + half), (y - wide, y + wide), (z0, z1), iron.shaded(0.82))
    for low, high, grow in ((z0 - 0.02, z0 + 0.04, 0.04), (z1 - 0.02, z1 + 0.03, 0.05)):
        t.box(
            (x - half - grow, x + half + grow),
            (y - wide - grow, y + wide + grow),
            (low, high),
            iron.shaded(1.12),
            0.012,
        )
    for u in (x - half, x + half):
        for v in (y - wide, y + wide):
            t.box((u - 0.03, u + 0.03), (v - 0.03, v + 0.03), (z0, z1), iron, 0.008)
            su, sv = (1 if u > x else -1), (1 if v > y else -1)
            with t.soft():
                leg = [
                    ((0, 0), 0.05),
                    ((0.05, 0.05), 0.042),
                    ((0.045, 0.09), 0.028),
                    ((0.075, 0.16), 0.034),
                    ((0.09, 0.17), 0.04),
                ]
                rings = [
                    disc(
                        Vector((u + su * a * 0.7, v + sv * a * 0.7, z0 - d)),
                        Vector((0, 0, -1)),
                        r,
                        7,
                    )
                    for (a, d), r in leg
                ]
                skin(t, rings, iron.shaded(0.9), top=iron)
    for s in (-1, 1):
        wall = y + s * wide
        t.box(
            (x - 0.2, x + 0.2),
            tuple(sorted((wall, wall + s * 0.025))),
            (z0 + 0.12, z1 - 0.13),
            iron.shaded(0.64),
            0.006,
        )
        t.box(
            (x - 0.12, x + 0.12),
            tuple(sorted((wall + s * 0.024, wall + s * 0.029))),
            (z0 + 0.25, z1 - 0.21),
            Paint((236, 130, 50), "gloss"),
        )
        with t.fine():
            for k in range(-2, 3):
                t.box(
                    (x + 0.046 * k - 0.007, x + 0.046 * k + 0.007),
                    tuple(sorted((wall + s * 0.026, wall + s * 0.038))),
                    (z0 + 0.24, z1 - 0.2),
                    iron.shaded(0.9),
                )
            t.lettering(
                "STOVE",
                "left" if s > 0 else "right",
                wall + s * 0.025,
                (x, z0 + 0.185),
                0.05,
                iron.shaded(1.5),
                "slab",
                depth=0.006,
                curves=2,
            )
            for v in (z0 + 0.18, z1 - 0.2):
                t.tube(
                    (x - 0.205, wall + s * 0.03, v - 0.03),
                    (x - 0.205, wall + s * 0.03, v + 0.03),
                    0.012,
                    iron.shaded(1.2),
                    7,
                )
            t.pipe(
                [
                    (x + 0.17, wall + s * 0.02, z0 + 0.33),
                    (x + 0.17, wall + s * 0.06, z0 + 0.33),
                    (x + 0.12, wall + s * 0.065, z0 + 0.35),
                ],
                0.009,
                Paint((190, 194, 198), "metal"),
                6,
                0.01,
            )
            for u in (-0.285, 0.285):
                p = Vector((x + u, wall + s * 0.002, (z0 + z1) / 2))
                for b in spun(8):
                    c, d = math.cos(b), math.sin(b)
                    petal = [p + Vector((0.012 * c, s * 0.006, 0.012 * d)), p + Vector((0.035 * c - 0.012 * d, s * 0.012, 0.035 * d + 0.012 * c)),
                             p + Vector((0.055 * c, s * 0.006, 0.055 * d)), p + Vector((0.035 * c + 0.012 * d, s * 0.012, 0.035 * d - 0.012 * c))]  # fmt: skip
                    t.face(petal, iron.shaded(1.3), (0, s, 0))
    for u, v in ((x - 0.12, y - 0.22), (x + 0.14, y - 0.22), (x + 0.14, y + 0.2)):
        t.turned(
            (u, v, z1 + 0.03), (u, v, z1 + 1), [(0, 0.115), (0.01, 0.11)], iron.shaded(1.25), 14
        )
        with t.fine():
            for far in (0.085, 0.045):
                t.pipe(
                    [(u + far * math.cos(a), v + far * math.sin(a), z1 + 0.041) for a in spun(14)],
                    0.004,
                    iron.shaded(0.6),
                    3,
                    0,
                    True,
                )
    flue = (x - 0.12, y + 0.2)
    lathe(t, (*flue, z1 + 0.03), [(0, 0.12), (0.03, 0.12), (0.035, 0.095), (0.3, 0.09), (0.3, 0.1), (0.33, 0.1), (0.33, 0.09), (0.52, 0.088), (0.52, 0.1), (0.545, 0.1), (0.545, 0.075), (0.45, 0.07)],
          iron.shaded(0.94), 14, matte(26, 26, 28))  # fmt: skip


def kettle(t: Train, at: Sequence[float], iron: Paint, rng: random.Random) -> None:
    """A three-legged pot with its bail."""
    x, y, z = at
    r = rng.uniform(0.17, 0.2)
    with t.soft():
        lathe(
            t,
            (x, y, z + 0.07),
            [
                (0.0, 0.3 * r),
                (0.03, 0.75 * r),
                (0.11, 1.05 * r),
                (0.2, 1.05 * r),
                (0.27, 0.84 * r),
                (0.3, 0.98 * r),
                (0.31, 0.9 * r),
                (0.25, 0.75 * r),
            ],
            iron,
            13,
            matte(24, 24, 26),
        )
    a = rng.uniform(0, 6)
    with t.fine():
        c, s = math.cos(a), math.sin(a)
        bail = [
            Vector(
                (
                    x + r * 0.98 * math.cos(b) * c,
                    y + r * 0.98 * math.cos(b) * s,
                    z + 0.35 + 0.17 * math.sin(b),
                )
            )
            for b in [math.pi * k / 9 for k in range(10)]
        ]
        t.pipe(bail, 0.0085, iron.shaded(1.2), 5, 0)
        for b in (a, a + math.pi):
            p = Vector((x + r * math.cos(b), y + r * math.sin(b), z + 0.34))
            t.box(
                (p.x - 0.017, p.x + 0.017),
                (p.y - 0.017, p.y + 0.017),
                (p.z - 0.02, p.z + 0.025),
                iron,
                0.004,
            )
        for h in (0.2, 0.225):
            t.pipe(
                [
                    (x + 1.055 * r * math.cos(b), y + 1.055 * r * math.sin(b), z + h)
                    for b in spun(16)
                ],
                0.005,
                iron.shaded(1.25),
                3,
                0,
                True,
            )


def wheel(
    t: Train, at: Sequence[float], r: float, iron: Paint, rng: random.Random, spokes: int
) -> None:
    """A cast wheel stood on edge, its spokes swept, a key way in its boss."""
    x, y, z = at
    a, b = Vector((x, y - 0.045, z)), Vector((x, y + 0.045, z))
    t.turned(
        a,
        b,
        [
            (0.0, r - 0.05),
            (0.0, r),
            (0.09, r),
            (0.09, r - 0.05),
            (0.07, r - 0.062),
            (0.02, r - 0.062),
        ],
        iron,
        22,
        closed=True,
    )
    t.turned(
        a - Vector((0, 0.02, 0)),
        b,
        [(0, 0.07), (0.01, 0.08), (0.12, 0.08), (0.13, 0.07), (0.13, 0.036), (0, 0.036)],
        iron.shaded(1.1),
        12,
        closed=True,
    )
    turn = rng.uniform(0, 1)
    for k in range(spokes):
        a0 = turn + math.tau * k / spokes
        line = []
        for s in (0.0, 0.5, 1.0):
            far, bend = 0.07 + (r - 0.125) * s, a0 + 0.32 * s * (1 - s) * 1.6
            line.append((x + far * math.cos(bend), y, z + far * math.sin(bend)))
        t.bar(line, 0.055, 0.036, iron.shaded(0.94), (0, 1, 0))
    with t.fine():
        for s in (-1, 1):
            t.lettering(
                "8",
                "left" if s > 0 else "right",
                y + s * 0.0455,
                (x, z + r - 0.026),
                0.034,
                iron.shaded(1.4),
                "slab",
                depth=0.004,
                curves=1,
            )


def cast_pipe(
    t: Train,
    x: tuple[float, float],
    at: tuple[float, float],
    r: float,
    iron: Paint,
    flip: bool,
    rng: random.Random,
) -> None:
    """A cast iron pipe with a socket at one end, dark inside."""
    y, z = at
    a, b = Vector((x[0], y, z)), Vector((x[1], y, z))
    if flip:
        a, b = b, a
    long = (b - a).length
    wall = r - 0.03
    line = [
        (0.03, wall),
        (0.0, wall),
        (0.0, r),
        (long - 0.2, r),
        (long - 0.17, r + 0.026),
        (long - 0.02, r + 0.03),
        (long, r + 0.022),
        (long, r - 0.006),
        (long - 0.06, r - 0.006),
    ]
    t.turned(a, b, line, iron, 14, caps=False)
    way = (b - a).normalized()
    t.face(disc(a + way * 0.03, -way, wall, 14), matte(26, 25, 27), -way)
    t.face(disc(b - way * 0.06, way, r - 0.006, 14), matte(26, 25, 27), way)
    with t.fine():
        t.turned(
            a,
            b,
            [
                (long * 0.4, r + 0.0005),
                (long * 0.4, r + 0.004),
                (long * 0.4 + 0.02, r + 0.004),
                (long * 0.4 + 0.02, r + 0.0005),
            ],
            iron.shaded(1.2),
            14,
            caps=False,
        )


def steel(t: Train, bed: Bed, rng: random.Random) -> None:
    """Girders laid side by side on the bolsters, laths between their layers, chained down."""
    grey = Paint((146, 160, 180), "iron")
    x0, x1 = bed.span
    half, high, flange, web = 0.155, 0.335, 0.026, 0.011
    for row in range(3):
        many = 5 - row
        z = bed.z + (high + 0.045) * row
        if row:
            for u in (x0 + 0.6, 0.0, x1 - 0.6):
                reach = (many + 0.55) * 0.37 / 2
                t.box(
                    (u - 0.04, u + 0.04),
                    (-reach - 0.05, reach + 0.05),
                    (z - 0.045, z),
                    matte(146, 112, 74),
                    0.004,
                )
        for k in range(many):
            y = (k - (many - 1) / 2) * 0.37
            shift = rng.uniform(-0.05, 0.05)
            girder(
                t,
                (x0 + 0.05 + shift, x1 - 0.05 + shift),
                y,
                z,
                half,
                high,
                flange,
                web,
                grey.shaded(rng.uniform(0.9, 1.06)),
                rng,
            )
    top = bed.z + 3 * high + 0.09
    for u in (x0 + 1.15, x1 - 1.15):
        reach = [
            (1.0, bed.z + 0.02),
            (0.95, bed.z + high),
            (0.76, bed.z + 2 * high + 0.06),
            (0.58, top + 0.012),
        ]
        line = [(u, y, z) for y, z in reach] + [(u, -y, z) for y, z in reach[::-1]]
        with t.fine():
            t.links(line, DARK_IRON, 0.07, 0.009, plain=True)


def girder(
    t: Train,
    x: tuple[float, float],
    y: float,
    z: float,
    half: float,
    high: float,
    flange: float,
    web: float,
    paint: Paint,
    rng: random.Random,
) -> None:
    """A rolled girder, a letter I at its ends: fillets where its web meets its flanges, rust breaking through, its size in
    chalk."""
    c = 0.022
    outline = [(-half, 0), (half, 0), (half, flange * 0.8), (web + c, flange), (web, flange + c), (web, high - flange - c), (web + c, high - flange), (half, high - flange * 0.8), (half, high),
               (-half, high), (-half, high - flange * 0.8), (-web - c, high - flange), (-web, high - flange - c), (-web, flange + c), (-web - c, flange), (-half, flange * 0.8)]  # fmt: skip
    shades = [
        0.6,
        0.86,
        1.0,
        0.9,
        0.62,
        0.52,
        0.5,
        0.86,
        1.08,
        0.86,
        0.5,
        0.52,
        0.62,
        0.9,
        1.0,
        0.86,
    ]
    n = 7
    cuts = [x[0] + (x[1] - x[0]) * i / n for i in range(n + 1)]
    with t.tinted(patches(0.35, 0.12, rng.uniform(0, 50))):
        for u0, u1 in pairwise(cuts):
            for k, (p, q) in enumerate(zip(outline, outline[1:] + outline[:1], strict=True)):
                out = (0, q[1] - p[1], p[0] - q[0])
                t.face(
                    [
                        (u0, y + p[0], z + p[1]),
                        (u1, y + p[0], z + p[1]),
                        (u1, y + q[0], z + q[1]),
                        (u0, y + q[0], z + q[1]),
                    ],
                    paint.shaded(shades[k]),
                    out,
                )
    for end, s in ((x[0], -1), (x[1], 1)):
        t.face([(end, y + a, z + b) for a, b in outline], paint.shaded(1.16), (s, 0, 0))
    with t.fine():
        for s in (-1, 1):
            t.lettering(
                "I 13",
                "left" if s > 0 else "right",
                y + s * web,
                (rng.uniform(-1.4, 1.4), z + high / 2),
                0.1,
                matte(232, 230, 220),
                "roman",
                depth=0.002,
                curves=2,
            )
            rust(
                t,
                (rng.uniform(x[0] + 0.3, x[1] - 1.2), y + s * (web + 0.001), z + 0.06),
                (0.8, 0, 0),
                (0, 0, 0.05),
                2.0,
                paint,
                0.5,
            )
        for v in (y - half + 0.012, y + half - 0.062):
            rust(
                t,
                (rng.uniform(x[0] + 0.1, x[1] - 2.0), v, z + high + 0.001),
                (1.6, 0, 0),
                (0, 0.05, 0),
                1.6,
                paint,
                0.42,
            )
        for u in (x[0] + 0.12, x[0] + 0.24, x[1] - 0.24, x[1] - 0.12):
            for a in (-0.095, 0.095):
                line_on(
                    t,
                    "top",
                    (u - 0.013, u + 0.013),
                    (y + a - 0.013, y + a + 0.013),
                    z + high + 0.0015,
                    1,
                    matte(34, 34, 38),
                )


# Drums, cans and bottles


def oil(t: Train, bed: Bed, rng: random.Random) -> None:
    """Barrels of oil, black and hooped, blue on their heads, oil run down from their bungs."""
    dark, head = Paint((58, 55, 58), "paint"), Paint((66, 70, 84), "paint")
    hoop = Paint((82, 79, 84), "iron")
    under(t, bed, matte(38, 36, 40), 0.24)
    high = 0.74
    for x, y, z in in_two_tiers(bed.up(-0.18), 0.74, 0.98, high):
        r = 0.355
        cask(
            t,
            (x, y, z),
            (x, y, z + high - 0.01),
            r,
            dark.varied(rng, 0.1),
            head.varied(rng, 0.08),
            rng,
            hoop,
            15,
            0.13,
            bung=False,
            boards=6,
        )
        side = math.pi / 2 if y > 0.1 else -math.pi / 2
        wide = lambda a, h, r=r: r * (1 - 0.13 * (2 * h / high - 1) ** 2)
        stencil(
            t,
            rng.choice(("LAMP OIL", "PETROLEUM", "ROCK OIL")),
            (x, y, z),
            wide,
            side,
            0.5 * high,
            0.068,
            matte(214, 210, 200),
            0.32,
        )
        with t.fine():
            a = rng.uniform(0, 6)
            p = Vector((x + 0.19 * math.cos(a), y + 0.19 * math.sin(a), z + high - 0.036))
            t.turned(
                p,
                p + Vector((0, 0, 1)),
                [(0, 0.042), (0.014, 0.04), (0.018, 0.022), (0.03, 0.02)],
                hoop.shaded(1.2),
                9,
            )
            blot = [
                p
                + Vector(
                    (
                        0.085 * math.cos(b) * (1 + 0.3 * math.sin(3 * b + a)),
                        0.075 * math.sin(b),
                        0.002,
                    )
                )
                for b in spun(12)
            ]
            t.face(blot, Paint((22, 20, 24), "gloss"), (0, 0, 1))
            for b in (side + 0.5, side - 0.75):
                run = rng.uniform(0.25, 0.5)
                for h0, h1, w in (
                    (high - 0.01, high - 0.2, 0.016),
                    (high - 0.2, high - 0.2 - run * 0.6, 0.009),
                ):
                    c0 = [
                        Vector(
                            (
                                x + (wide(0, h) + 0.007) * math.cos(b + s * w / r),
                                y + (wide(0, h) + 0.007) * math.sin(b + s * w / r),
                                z + h,
                            )
                        )
                        for h, s in ((h0, -1), (h0, 1), (h1, 1), (h1, -1))
                    ]
                    t.face(c0, Paint((24, 22, 26), "gloss"), (math.cos(b), math.sin(b), 0))


def fuel(t: Train, bed: Bed, rng: random.Random) -> None:
    """Yellow cans of fuel with a cross pressed in their sides, and drums."""
    yellow = Paint((208, 162, 40), "paint")
    under(t, bed, matte(78, 66, 34), 0.24)
    size, high = 0.33, 0.4
    back = bed.part(0.0, 0.7)
    layers = []
    for level, (share, rows) in enumerate(((0.0, 6), (0.05, 6), (0.16, 4))):
        on = back.part(share * 0.7, 1 - share)
        layers.append(
            (
                Bed(on.half, bed.wide * rows / 6 * (0.98 if level else 1.0), on.z, on.floor, on.x),
                rows,
            )
        )
    for level, (on, rows) in enumerate(layers):
        spots = on.spots(size + 0.012, 2 * on.wide / rows, rows)
        above = layers[level + 1][0] if level < 2 else None
        last = max(i for i, *_ in spots)
        for i, j, x, y in spots:
            if (
                level == 0
                and 0 < j < rows - 1
                and 0 < i < last
                or level == 1
                and 1 < j < rows - 2
                and 1 < i < last - 2
            ):
                continue
            z = bed.z - 0.2 + 0.405 * level
            paint = yellow.varied(rng, 0.07)
            free = above is None or abs(x - above.x) > above.half or abs(y) > above.wide
            can(t, (x, y, z), size - 0.004, high, paint, rng, j == 0, j == rows - 1, free)
    for i, j, x, y in bed.part(0.715, 1.0).spots(0.72, 0.98, 2):
        drum(
            t,
            (x, y, bed.z - 0.2),
            0.335,
            0.86,
            (Paint((196, 150, 40), "paint"), Paint((176, 136, 38), "paint"))[(i + j) % 2],
            rng,
            1 if j else -1,
        )


def can(
    t: Train,
    at: Sequence[float],
    size: float,
    high: float,
    paint: Paint,
    rng: random.Random,
    right: bool,
    left: bool,
    top: bool,
) -> None:
    """A tin can with a pressed cross, a handle and a screw cap."""
    x, y, z = at
    h = size / 2
    t.box((x - h, x + h), (y - h, y + h), (z, z + high - 0.045), paint, 0.014, paint.shaded(1.12))
    if top:
        t.box(
            (x - 0.07, x + 0.05),
            (y - 0.022, y + 0.022),
            (z + high - 0.046, z + high - 0.02),
            paint.shaded(0.78),
            0.004,
        )
        with t.fine():
            cord(
                t,
                [
                    (x - 0.125, y, z + high - 0.046),
                    (x - 0.11, y, z + high - 0.004),
                    (x + 0.03, y, z + high - 0.004),
                    (x + 0.045, y, z + high - 0.046),
                ],
                0.01,
                paint.shaded(0.7),
                4,
            )
            t.turned(
                (x + 0.1, y + 0.08, z + high - 0.046),
                (x + 0.1, y + 0.08, z + 9),
                [(0, 0.034), (0.012, 0.034), (0.013, 0.03), (0.033, 0.028)],
                Paint((166, 160, 150), "metal"),
                9,
            )
    with t.fine():
        for side, on in ((-1, right), (1, left)):
            if not on:
                continue
            wall = y + side * h
            for flip in (1, -1):
                line = [(-0.105, -flip * 0.115), (0.105, flip * 0.115)]
                (u0, v0), (u1, v1) = line
                way = Vector((u1 - u0, v1 - v0)).normalized()
                off = (-way.y * 0.016, way.x * 0.016)
                mid = z + (high - 0.045) / 2
                corners = [
                    (x + u0 - off[0], mid + v0 - off[1]),
                    (x + u1 - off[0], mid + v1 - off[1]),
                    (x + u1 + off[0], mid + v1 + off[1]),
                    (x + u0 + off[0], mid + v0 + off[1]),
                ]
                t.sheet(
                    "side",
                    corners,
                    tuple(sorted((wall, wall + side * 0.007))),
                    paint.shaded(0.76),
                    bevel=0.003,
                )
            for u, v, a, b in ((x, z + 0.028, 0.125, 0.006), (x, z + high - 0.075, 0.125, 0.006)):
                line_on(
                    t,
                    "side",
                    (u - a, u + a),
                    (v - b, v + b),
                    wall + side * 0.0015,
                    side,
                    paint.shaded(0.76),
                )


def drum(
    t: Train,
    at: Sequence[float],
    r: float,
    high: float,
    paint: Paint,
    rng: random.Random,
    side: int,
) -> None:
    """An iron drum with two rolling hoops, its bung and its name."""
    x, y, z = at
    line = [(0, r - 0.004), (0, r + 0.008), (0.025, r + 0.008), (0.03, r), (0.3 * high, r), (0.32 * high, r + 0.016), (0.35 * high, r + 0.016), (0.37 * high, r), (0.63 * high, r),
            (0.65 * high, r + 0.016), (0.68 * high, r + 0.016), (0.7 * high, r), (high - 0.03, r), (high - 0.025, r + 0.008), (high, r + 0.008), (high, r - 0.012), (high - 0.03, r - 0.014)]  # fmt: skip
    with t.tinted(patches(0.2, 0.14, rng.uniform(0, 50))):
        lathe(t, at, line, paint, 20, paint.shaded(0.86))
    stencil(
        t,
        "FUEL",
        at,
        lambda a, h: r,
        side * math.pi / 2,
        0.5 * high,
        0.15,
        matte(48, 40, 30),
        0.42,
        "block",
    )
    with t.fine():
        for u, v, s in ((0.2, 0.05, 0.038), (-0.18, -0.1, 0.024)):
            t.turned(
                (x + u, y + v, z + high - 0.03),
                (x + u, y + v, z + 9),
                [(0, s), (0.014, s), (0.016, 0.55 * s), (0.026, 0.5 * s)],
                Paint((150, 146, 140), "metal"),
                9,
            )
        for _ in range(5):
            a = side * math.pi / 2 + rng.uniform(-1.3, 1.3)
            h, w, tall = (
                rng.uniform(0.06, 0.9) * high,
                rng.uniform(0.02, 0.06),
                rng.uniform(0.02, 0.07),
            )
            spot = lambda b, v, x=x, y=y: Vector(
                (x + (r + 0.002) * math.cos(b), y + (r + 0.002) * math.sin(b), z + v)
            )
            if any(abs(h / high - c) < 0.05 for c in (0.33, 0.66)) or h + tall > high - 0.03:
                continue
            t.face(
                [
                    spot(a - w / r, h),
                    spot(a + w / r, h + 0.1 * tall),
                    spot(a + 0.6 * w / r, h + tall),
                    spot(a - 0.7 * w / r, h + 0.8 * tall),
                ],
                RUST,
                (math.cos(a), math.sin(a), 0),
            )


def gas(t: Train, bed: Bed, rng: random.Random) -> None:
    """Blue bottles of gas stood in rows in a wooden frame, brass valves on top, a white band round the outer ones."""
    blue, white = Paint((96, 156, 214), "paint"), Paint((236, 240, 244), "paint")
    under(t, bed, matte(40, 58, 78), 0.24)
    r = 0.17
    for _, j, x, y in bed.spots(0.396, 0.4, 5):
        base = bed.z - 0.24
        paint = blue.varied(rng, 0.07)
        outer = j in (0, 4)
        line = [
            (0.0, r),
            (0.52, r),
            (0.68, r),
            (0.8, r),
            (0.88, 0.85 * r),
            (0.94, 0.5 * r),
            (0.97, 0.26 * r),
            (1.02, 0.26 * r),
        ]
        with t.soft():
            lathe(
                t,
                (x, y, base),
                line,
                [
                    paint,
                    white if outer else paint,
                    paint,
                    paint.shaded(1.06),
                    paint.shaded(1.1),
                    paint.shaded(1.1),
                    BRASS,
                ],
                11,
                BRASS,
                rng.uniform(0, 1),
            )
        lathe(
            t,
            (x, y, base + 1.0),
            [(0, 0.045), (0.05, 0.045), (0.055, 0.03), (0.1, 0.028)],
            BRASS,
            8,
            BRASS.shaded(1.1),
        )
        with t.fine():
            top = Vector((x, y, base + 1.1))
            turn = rng.uniform(0, 6)
            cord(
                t,
                [
                    top + Vector((0.052 * math.cos(a), 0.052 * math.sin(a), 0.012))
                    for a in spun(8, turn)
                ],
                0.01,
                Paint((170, 44, 40), "paint"),
                4,
                True,
            )
            for a in (turn, turn + 1.57):
                cord(
                    t,
                    [
                        top + Vector((s * 0.05 * math.cos(a), s * 0.05 * math.sin(a), 0.012))
                        for s in (1, -1)
                    ],
                    0.007,
                    Paint((170, 44, 40), "paint"),
                    3,
                )
            out = Vector((math.cos(turn), math.sin(turn), 0))
            p = Vector((x, y, base + 1.035)) + out * 0.03
            t.turned(
                p,
                p + out,
                [(0, 0.02), (0.035, 0.02), (0.036, 0.027), (0.055, 0.027)],
                BRASS.shaded(0.86),
                6,
            )
            if outer:
                stencil(
                    t,
                    "GAS",
                    (x, y, base),
                    lambda a, h: r,
                    math.pi / 2 if j else -math.pi / 2,
                    0.6,
                    0.085,
                    Paint((44, 84, 140), "paint"),
                    0.17,
                    "block",
                )
    rail = matte(164, 122, 78)
    for s in (-1, 1):
        t.box(
            (bed.x - bed.half, bed.x + bed.half),
            tuple(sorted((s * (bed.wide - 0.01), s * (bed.wide + 0.03)))),
            (bed.z + 0.4, bed.z + 0.47),
            rail,
            0.004,
        )
        for k in range(4):
            u = bed.x - bed.half + 0.03 + (2 * bed.half - 0.06) * k / 3
            t.box(
                (u - 0.03, u + 0.03),
                tuple(sorted((s * (bed.wide - 0.01), s * (bed.wide + 0.045)))),
                (bed.z - 0.15, bed.z + 0.5),
                rail.shaded(0.9),
                0.004,
            )
    for u in (bed.x - bed.half + 0.01, bed.x + bed.half - 0.05):
        t.box((u, u + 0.04), (-bed.wide, bed.wide), (bed.z + 0.4, bed.z + 0.47), rail, 0.004)


# Guns


def guns(t: Train, bed: Bed, rng: random.Random) -> None:
    """A field gun lashed down on its wheels between olive cases of rifles, some of them open."""
    olive, bronze, wood = matte(104, 112, 68), Paint((176, 130, 66), "metal"), matte(150, 100, 58)
    under(t, bed.part(0.0, 0.27), matte(50, 54, 36), 0.24)
    under(t, bed.part(0.8, 1.0), matte(50, 54, 36), 0.24)
    for start, end, layers in ((0.0, 0.262, 3), (0.795, 1.0, 2)):
        a, b = bed.part(start, end).span
        for level in range(layers):
            z = bed.z - 0.2 + 0.24 * level
            for k, (c, d) in enumerate(((-0.985, -0.335), (-0.325, 0.325), (0.335, 0.985))):
                paint = olive.varied(rng, 0.08)
                opened = level == layers - 1
                rifle_case(
                    t,
                    (a + 0.01, b - 0.01),
                    (c * bed.wide, d * bed.wide),
                    (z, z + 0.235),
                    paint,
                    rng,
                    opened,
                    k,
                )
    field_gun(t, (bed.x + 0.36, 0.0), bed.floor, wood, bronze, rng)
    for k, (x, y) in enumerate(((bed.x - 0.95, -0.72), (bed.x - 0.95, 0.72))):
        shot_box(t, (x, y, bed.z - 0.32), olive.shaded(1.1), rng, k)


def rifle_case(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    rng: random.Random,
    opened: bool,
    k: int,
) -> None:
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    if not opened:
        t.box(x, y, z, paint, 0.005)
        with t.fine():
            for u in (x0 + 0.16, x1 - 0.16):
                t.box(
                    (u - 0.028, u + 0.028),
                    (y0 - 0.006, y1 + 0.006),
                    (z0, z1 + 0.004),
                    paint.shaded(0.8),
                    0.003,
                )
            for s, wall in ((-1, y0), (1, y1)):
                if abs(wall) > 0.8:
                    t.lettering(
                        "RIFLES",
                        "left" if s > 0 else "right",
                        wall,
                        ((x0 + x1) / 2, (z0 + z1) / 2),
                        0.085,
                        matte(226, 220, 190),
                        "slab",
                        depth=0.002,
                        curves=2,
                    )
        return
    crate(t, x, y, z, paint, rng, 1, 0.06, inside=matte(70, 62, 44), floor=0.12)
    n = 4
    for i in range(n):
        v = y0 + 0.09 + (y1 - y0 - 0.18) * i / (n - 1)
        rifle(
            t,
            ((x0 + 0.05, x1 - 0.05) if (i + k) % 2 else (x1 - 0.05, x0 + 0.05)),
            v,
            z0 + 0.17,
            rng,
        )


def rifle(t: Train, x: tuple[float, float], y: float, z: float, rng: random.Random) -> None:
    """A rifled musket lying on its side: walnut stock, steel barrel in brass bands, its lock and guard."""
    a, b = x
    s = 1 if b > a else -1
    long = abs(b - a)
    wood, steel_ = Paint((150, 92, 48), "gloss"), Paint((96, 98, 108), "metal")
    at = lambda u, v, w=0.0: (a + s * u * long, y + v, z + w)
    stock = [
        (0.0, -0.05),
        (0.0, 0.028),
        (0.16, 0.02),
        (0.27, 0.018),
        (0.34, 0.022),
        (0.86, 0.014),
        (0.86, -0.012),
        (0.34, -0.022),
        (0.27, -0.02),
        (0.2, -0.03),
    ]
    top = [at(u, v, 0.028) for u, v in stock]
    foot = [at(u, v, -0.02) for u, v in stock]
    t.face(top, wood, (0, 0, 1))
    for i in range(len(stock)):
        n = (i + 1) % len(stock)
        out = Vector((s * (stock[n][1] - stock[i][1]), -(stock[n][0] - stock[i][0]) * long, 0))
        t.face(
            [foot[i], foot[n], top[n], top[i]], wood.shaded(0.8), -out if stock[1][1] > 0 else out
        )
    t.tube(at(0.3, 0.004, 0.03), at(1.0, 0.004, 0.03), 0.014, steel_, 7)
    with t.fine():
        for u in (0.48, 0.66, 0.83):
            t.turned(
                at(u, 0.002, 0.018),
                at(u + 0.1, 0.002, 0.018),
                [(0, 0.024), (0.02, 0.024)],
                BRASS.shaded(0.86),
                8,
            )
        t.box(
            tuple(sorted((at(0.0, 0)[0] - s * 0.004, at(0.0, 0)[0] + s * 0.02))),
            (y - 0.051, y + 0.029),
            (z - 0.021, z + 0.0295),
            BRASS.shaded(0.8),
        )
        t.sheet(
            "top",
            [at(u, v)[:2] for u, v in ((0.29, -0.012), (0.29, 0.012), (0.38, 0.01), (0.38, -0.01))],
            (z + 0.027, z + 0.034),
            steel_.shaded(0.8),
        )
        t.pipe(
            [at(0.315, -0.002, 0.034), at(0.305, 0.02, 0.05), at(0.325, 0.03, 0.054)],
            0.006,
            steel_.shaded(0.7),
            5,
            0,
        )
        t.pipe(
            [
                at(0.28, -0.022, 0.0),
                at(0.3, -0.055, 0.0),
                at(0.36, -0.052, 0.0),
                at(0.38, -0.022, 0.0),
            ],
            0.005,
            BRASS,
            5,
            0.01,
        )
        t.tube(at(0.45, -0.014, 0.012), at(0.98, -0.014, 0.014), 0.005, steel_.shaded(0.8), 5)


def field_gun(
    t: Train, at: tuple[float, float], floor: float, wood: Paint, bronze: Paint, rng: random.Random
) -> None:
    """A bronze field gun of the 1850s on its carriage: dished wheels of twelve spokes with iron tyres, cheeks and a trail of
    oak, an elevating screw, its rammer slung under it, roped to the wagon."""
    x, y = at
    r = 0.62
    z = floor + r
    iron = Paint((70, 68, 72), "iron")
    for s in (-1, 1):
        w = y + s * 0.66
        a, b = Vector((x, w - 0.035, z)), Vector((x, w + 0.035, z))
        t.turned(
            a, b, [(0.0, r - 0.014), (0.0, r), (0.07, r), (0.07, r - 0.014)], iron, 28, closed=True
        )
        t.turned(
            a,
            b,
            [(0.004, r - 0.1), (0.004, r - 0.012), (0.066, r - 0.012), (0.066, r - 0.1)],
            wood,
            28,
            closed=True,
        )
        lathe_line = [
            (-0.14, 0.05),
            (-0.13, 0.065),
            (-0.06, 0.075),
            (-0.05, 0.1),
            (0.05, 0.1),
            (0.06, 0.08),
            (0.15, 0.062),
            (0.17, 0.05),
            (0.175, 0.0),
        ]
        t.turned(Vector((x, w, z)), Vector((x, w + s, z)), lathe_line, wood.shaded(0.9), 14)
        for k in range(12):
            a_ = math.tau * (k + 0.5) / 12
            way = Vector((math.cos(a_), 0, math.sin(a_)))
            t.bar(
                [Vector((x, w, z)) + way * 0.08, Vector((x, w + s * 0.008, z)) + way * (r - 0.09)],
                0.045,
                0.036,
                wood.shaded(1.06),
                (0, 1, 0),
            )
        with t.fine():
            for h, r_ in ((-0.13, 0.068), (0.06, 0.085), (0.15, 0.066)):
                t.turned(
                    Vector((x, w + s * h, z)),
                    Vector((x, w + s * 9, z)),
                    [(0, r_), (0.02, r_)],
                    iron,
                    14,
                )
            for k in range(6):
                a_ = math.tau * (k + 0.25) / 6
                p = Vector(
                    (x + (r - 0.055) * math.cos(a_), w + s * 0.035, z + (r - 0.055) * math.sin(a_))
                )
                t.turned(p, p + Vector((0, s, 0)), [(0, 0.014), (0.008, 0.01)], iron, 6)
            t.pipe(
                [
                    (x + 0.02, w + s * 0.165, z + 0.075),
                    (x, w + s * 0.165, z),
                    (x - 0.01, w + s * 0.165, z - 0.09),
                ],
                0.008,
                iron,
                5,
                0,
            )
    t.box(
        (x - 0.06, x + 0.06), (y - 0.62, y + 0.62), (z - 0.07, z + 0.05), wood.shaded(0.86), 0.006
    )
    axis = z + 0.19
    foot = floor + 0.07
    oak = matte(128, 86, 50)
    back = x - 1.62
    for s in (-1, 1):
        cheek = [
            (x + 0.24, z + 0.02),
            (x + 0.24, axis - 0.02),
            (x + 0.14, axis + 0.05),
            (x - 0.12, axis + 0.05),
            (x - 0.42, z + 0.05),
            (x - 0.62, z - 0.05),
            (x - 0.62, z - 0.2),
            (x - 0.1, z - 0.02),
        ]
        t.sheet("side", cheek, tuple(sorted((y + s * 0.13, y + s * 0.2))), oak, bevel=0.004)
    trail = [Vector((x - 0.3, y, z - 0.07)), Vector((back + 0.1, y, foot + 0.06))]
    t.bar(trail, 0.2, 0.17, oak.shaded(0.94))
    t.box((back - 0.02, back + 0.18), (y - 0.11, y + 0.11), (foot - 0.06, foot + 0.05), iron, 0.01)
    barrel = [(-0.83, 0.0), (-0.825, 0.035), (-0.8, 0.045), (-0.775, 0.035), (-0.76, 0.05), (-0.745, 0.115), (-0.72, 0.15), (-0.68, 0.152), (-0.67, 0.14), (-0.3, 0.128), (-0.29, 0.138), (-0.25, 0.138), (-0.24, 0.122),
              (0.1, 0.112), (0.11, 0.12), (0.14, 0.12), (0.15, 0.106), (0.72, 0.088), (0.74, 0.1), (0.78, 0.112), (0.83, 0.115), (0.85, 0.1), (0.85, 0.055), (0.74, 0.052)]  # fmt: skip
    tilt = Vector((math.cos(0.05), 0, math.sin(0.05)))
    pivot = Vector((x + 0.06, y, axis + 0.03))
    t.turned(pivot, pivot + tilt, barrel, bronze, 20)
    t.face(disc(pivot + tilt * 0.75, tilt, 0.053, 12), matte(24, 20, 18), tilt)
    t.tube(
        pivot + Vector((0, -0.24, -0.02)),
        pivot + Vector((0, 0.24, -0.02)),
        0.045,
        bronze.shaded(0.92),
        12,
    )
    with t.fine():
        for s in (-1, 1):
            t.pipe(
                [
                    pivot + Vector((-0.06, s * 0.05, 0.12)),
                    pivot + Vector((-0.04, s * 0.05, 0.175)),
                    pivot + Vector((0.06, s * 0.05, 0.175)),
                    pivot + Vector((0.09, s * 0.05, 0.115)),
                ],
                0.013,
                bronze,
                6,
                0.02,
            )
            strap = [
                (x - 0.03, axis + 0.05),
                (x + 0.0, axis + 0.085),
                (x + 0.12, axis + 0.085),
                (x + 0.15, axis + 0.05),
            ]
            t.bar([(u, y + s * 0.165, v) for u, v in strap], 0.06, 0.01, iron)
            for u, v in (
                (x + 0.18, z + 0.06),
                (x - 0.08, z + 0.04),
                (x - 0.35, z - 0.02),
                (x - 0.52, z - 0.1),
            ):
                p = Vector((u, y + s * 0.2, v))
                t.turned(
                    p,
                    p + Vector((0, s, 0)),
                    [(0, 0.022), (0.004, 0.022), (0.005, 0.013), (0.016, 0.012)],
                    iron,
                    6,
                )
        screw = pivot + tilt * -0.68
        t.tube(
            screw - Vector((0, 0, 0.12)),
            screw - Vector((0, 0, 0.36)),
            0.018,
            Paint((190, 192, 196), "metal"),
            8,
        )
        for a_ in spun(4, 0.4):
            hub = screw - Vector((0, 0, 0.31))
            t.tube(hub, hub + Vector((0.1 * math.cos(a_), 0.1 * math.sin(a_), 0)), 0.009, iron, 5)
        vent = pivot + tilt * -0.62 + Vector((0, 0, 0.143))
        t.turned(
            vent, vent + Vector((0, 0, 1)), [(0, 0.016), (0.006, 0.012)], bronze.shaded(0.6), 7
        )
        staff = [(x - 1.2, y + 0.27, z - 0.12), (x + 0.5, y + 0.27, z - 0.1)]
        t.tube(*staff, 0.016, matte(196, 152, 96), 7)
        t.tube(
            (x + 0.5, y + 0.27, z - 0.1),
            (x + 0.68, y + 0.27, z - 0.098),
            0.05,
            matte(226, 214, 190),
            9,
        )
        for s in (-1, 1):
            t.tube(
                (back + 0.45, y + s * 0.11, foot + 0.17),
                (back + 0.45, y + s * 0.26, foot + 0.2),
                0.012,
                iron,
                6,
            )
            twisted(
                t,
                [(x + 0.02, y + s * 0.62, z + 0.02), (x + 0.62, y + s * 0.98, floor + 0.03)],
                0.017,
            )
            twisted(
                t,
                [(x - 0.02, y + s * 0.62, z + 0.02), (x - 0.62, y + s * 0.98, floor + 0.03)],
                0.017,
            )
        for u in (x - 0.62, x + 0.62):
            t.turned(
                (u, y - 1.0, floor + 0.02),
                (u, y - 0.9, floor + 0.02),
                [(0, 0.03), (0.02, 0.03)],
                iron,
                8,
            )
    for s in (-1, 1):
        for u in (x - 0.45, x + 0.4):
            t.box(
                (u - 0.09, u + 0.09),
                (y + s * 0.56, y + s * 0.78),
                (floor, floor + 0.12),
                matte(150, 118, 82),
                0.01,
            )


def shot_box(t: Train, at: Sequence[float], paint: Paint, rng: random.Random, k: int) -> None:
    """A box of round shot, stacked."""
    x, y, z = at
    crate(
        t,
        (x - 0.3, x + 0.3),
        (y - 0.24, y + 0.24),
        (z, z + 0.3),
        paint,
        rng,
        2,
        inside=matte(50, 50, 40),
    )
    ball_ = Paint((62, 62, 68), "iron")
    r = 0.062
    for level, (nx, ny) in enumerate(((4, 3), (3, 2))):
        for i in range(nx):
            for j in range(ny):
                p = (
                    x + (i - (nx - 1) / 2) * 0.13,
                    y + (j - (ny - 1) / 2) * 0.13,
                    z + 0.26 + 0.095 * level,
                )
                ball(t, p, r, ball_.varied(rng, 0.12), 9, 4)


MADE: dict[str, Callable[[Train, Bed, random.Random], None]] = {
    "furniture": furniture,
    "paper": paper,
    "newspapers": newspapers,
    "porcelain": porcelain,
    "pots": pots,
    "stove_tiles": stove_tiles,
    "glass": glass,
    "luxuries": luxuries,
    "castings": castings,
    "oil": oil,
    "steel": steel,
    "fuel": fuel,
    "gas": gas,
    "guns": guns,
    "gold": gold,
    "silver": silver,
    "diamonds": diamonds,
}
