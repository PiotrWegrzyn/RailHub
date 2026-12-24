"""What rides in sight on the goods wagons from the 1870s on: ore and coal, timber, steel, stock, machines, cars, tanks and
parts of planes, sized to the wagon it lies on. `wagon_loads` and its neighbours hold those of the 1850s, some of which are
used here as well."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

from car_parts import BLACK, IRONWORK, RUBBER, RUSTY, SOOTY
from goods_kit import bead, mound, ridge, rocks, scattered, sheet_over, slope, top_of
from loads_food import barrels
from loads_land import chip, clod, sugar
from loads_live import chickens, cow, pigs, settle, sheep
from loads_made import cast_pipe, castings
from loads_made import steel as girders
from loads_made import wheel as cast_wheel
from mathutils import Vector
from train_kit import STEEL, Paint, Train, arc, grain, patches, ribbon, rounded
from wagon_kit import Bed
from wagon_loads import bricks, planks


def matte(*rgb: int) -> Paint:
    return Paint(rgb, "matte")


STONES = {
    "coal": ((36, 36, 40), (28, 28, 32), (50, 50, 56), (40, 40, 45), (72, 74, 84)),
    "iron": ((146, 78, 56), (124, 62, 44), (168, 96, 68), (108, 58, 46), (132, 84, 70)),
    "copper": ((168, 100, 62), (184, 114, 70), (146, 84, 54), (92, 142, 122), (198, 130, 84)),
    "limestone": ((222, 218, 202), (204, 198, 180), (234, 231, 220), (188, 182, 166)),
}
"""The colours of what is mined in lumps."""


def heap(t: Train, good: str, bed: Bed, n: int, rng: random.Random) -> None:
    """Something mined, poured into a wagon of a generation as high as it holds: the longer the wagon the coarser its lumps,
    so that a big one is no dearer to draw."""
    big = (2 * bed.half * 2 * bed.wide / 10.6) ** 0.5
    if good in STONES:
        tones = [matte(*c) for c in STONES[good]]
        if good == "coal":
            tones[-1] = Paint(STONES[good][-1], "paint")
        low, high = {"coal": (0.14, 0.31), "limestone": (0.17, 0.42)}.get(good, (0.14, 0.33))
        rise = 0.34 if n < 5 else 0.3
        rocks(t, bed, top_of(bed, rise, -0.07, 3.0, rng.uniform(0, 9)), tones, (low * big, high * big), rng, 0.8, 0.42 / big)  # fmt: skip
        return
    if good == "sand":
        tones = [matte(*c) for c in ((230, 204, 136), (220, 194, 126), (240, 218, 154), (200, 172, 108))]  # fmt: skip
        top = ridge(bed, 0.5, -0.08, 7.0, 0.07)
        shape = lambda x, y: top(x, y) + 0.014 * math.sin(9 * x + 5 * math.sin(3 * y))
        mound(t, bed, shape, tones[0], 0.1 * big, 0.012, 1.0, 0.1, 0.3)
        with t.fine():
            for x, y in scattered(bed, 0.12 * big, rng, 1.0):
                bead(t, Vector((x, y, shape(x, y) + 0.003)), slope(shape, x, y), rng.uniform(0.01, 0.02), rng.choice(tones), rng.uniform(0, 6), 1.3, 0.6)  # fmt: skip
        return
    if good == "clay":
        tones = [Paint(c, "paint") for c in ((186, 104, 66), (170, 90, 56), (200, 120, 80), (156, 80, 52))]  # fmt: skip
        top = top_of(bed, 0.36, -0.08, 2.4, 2.0, 0.06)
        mound(t, bed, lambda x, y: top(x, y) - 0.05, tones[1].shaded(0.62), 0.17 * big, 0.05, 4.0, 0.16)  # fmt: skip
        for x, y in scattered(bed, 0.26 * big, rng, 0.7):
            r = rng.uniform(0.13, 0.22) * big
            x = min(bed.x + bed.half - 1.15 * r, max(bed.x - bed.half + 1.15 * r, x))
            y = min(bed.wide - 1.15 * r, max(-bed.wide + 1.15 * r, y))
            clod(t, Vector((x, y, top(x, y) - 0.03)), r, rng.choice(tones).varied(rng, 0.1), rng, 7)
        return
    tones = [matte(*c) for c in ((222, 184, 122), (202, 160, 98), (236, 204, 148), (186, 142, 84), (210, 172, 116))]  # fmt: skip
    top = top_of(bed, 0.46, -0.06, 2.2, 3.0, 0.05)
    mound(t, bed, top, tones[1].shaded(0.94), 0.13 * big, 0.04, 1.0, 0.34, 0.09)
    with t.fine():
        for x, y in scattered(bed, 0.088 * big, rng, 1.0):
            out = (slope(top, x, y) + Vector([rng.uniform(-0.45, 0.45) for _ in range(3)])).normalized()  # fmt: skip
            chip(t, Vector((x, y, top(x, y) + rng.uniform(0.0, 0.02))), out, rng.uniform(0.03, 0.055) * big, rng.choice(tones).varied(rng, 0.12), rng)  # fmt: skip


# Timber and steel ------------------------------------------------------------------------------


def trunk(t: Train, a: Vector, b: Vector, r: float, rng: random.Random) -> None:
    """A trunk cut to length, its bark in streaks, its ends pale with a few rings."""
    bark = matte(*rng.choice(((112, 80, 54), (94, 70, 50), (126, 94, 66), (104, 80, 60)))).varied(
        rng, 0.08
    )
    sides, n = 11, max(2, round((b - a).length / 1.1))
    way = (b - a).normalized()
    thin = 1 - rng.uniform(0.02, 0.12)
    turn = rng.uniform(0, 360)
    line = [
        ((b - a).length * k / n, r * (1 + (thin - 1) * k / n) * (1 + rng.uniform(-0.02, 0.02)))
        for k in range(n + 1)
    ]
    with t.tinted(grain(way, 0.4, rng.uniform(0, 90))):
        t.turned(a, b, line, bark, sides, caps=False, start=turn)
    wood = matte(214, 174, 118).varied(rng, 0.08)
    for spot, out, big in ((a, -way, line[0][1]), (b, way, line[-1][1])):
        t.turned(
            spot,
            spot + out,
            [(0.0, big), (0.004, 0.9 * big), (0.004, 0.0)],
            wood,
            sides,
            caps=False,
            start=turn,
        )
        with t.fine():
            for share in (0.72, 0.46, 0.2):
                t.turned(
                    spot,
                    spot + out,
                    [(0.006, share * big), (0.006, (share - 0.05) * big)],
                    wood.shaded(0.78),
                    sides,
                    caps=False,
                )


def logs(t: Train, bed: Bed, n: int, rng: random.Random) -> None:
    """Trunks piled between the stakes, lengthways, in one pile or on long wagons in two."""
    piles = 1 if n < 5 else 2
    r = 0.26 if n < 5 else 0.22
    across = 2 * bed.wide
    for k in range(piles):
        part = bed.part(k / piles, (k + 1) / piles)
        x0, x1 = part.span
        rows = {3: 3, 4: 4, 5: 5, 6: 6, 7: 6}[n]
        many = int(across / (2.02 * r))
        for row in range(rows):
            count = many - (row % 2) - max(0, row - rows + 2)
            for j in range(count):
                big = r * rng.uniform(0.82, 1.0)
                y = (j - (count - 1) / 2) * 2.02 * r
                z = bed.z + r + 1.76 * r * row
                a = x0 + 0.05 + rng.uniform(0, 0.16)
                b = x1 - 0.05 - rng.uniform(0, 0.16)
                one, two = Vector((a, y, z)), Vector((b, y, z))
                trunk(t, *((one, two) if rng.random() < 0.5 else (two, one)), big, rng)
        top = bed.z + r + 1.76 * r * (rows - 1) + r
        for x in (x0 + 0.9, x1 - 0.9):
            edge = [
                (x, -bed.wide - 0.02, bed.z),
                (x, -bed.wide - 0.02, top - 1.2 * r),
                (x, -0.5 * bed.wide, top + 0.03),
                (x, 0.5 * bed.wide, top + 0.03),
                (x, bed.wide + 0.02, top - 1.2 * r),
                (x, bed.wide + 0.02, bed.z),
            ]
            with t.fine():
                t.pipe(edge, 0.014, IRONWORK, 5, 0.12)


def boards(t: Train, bed: Bed, n: int, rng: random.Random) -> None:
    """Sawn boards: loose ones roped down on the older wagons, packs held by steel bands on the later."""
    if n < 5:
        planks(t, bed, rng)
        return
    pine = ((222, 184, 122), (208, 166, 104), (232, 196, 138), (200, 156, 98))
    many, rows = (3, 1) if n == 5 else (3, 2) if n == 6 else (4, 2)
    if n == 5:
        rows = 2
    wide = (2 * bed.wide - 0.06) / 2
    high = {5: 0.62, 6: 0.86, 7: 0.98}[n]
    long = 2 * bed.half / many
    for i in range(many):
        for j in (-1, 1):
            for level in range(rows):
                x0 = bed.x - bed.half + long * i + 0.05
                x1 = x0 + long - 0.1 - rng.uniform(0, 0.12)
                y0 = 0.02 if j > 0 else -0.02 - wide
                z0 = bed.z + 0.03 + (high + 0.08) * level
                pack(t, (x0, x1), (y0, y0 + wide), (z0, z0 + high), matte(*rng.choice(pine)), rng)
                for x in (x0 + 0.4, (x0 + x1) / 2, x1 - 0.4):
                    t.box(
                        (x - 0.05, x + 0.05),
                        (y0 + 0.02, y0 + wide - 0.02),
                        (z0 - 0.08, z0),
                        matte(150, 116, 78),
                    )


def pack(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    rng: random.Random,
) -> None:
    """A pack of sawn boards laid close, a line between each two of them seen from near by, held by two steel bands."""
    layers = max(4, round((z[1] - z[0]) / 0.09))
    step = (z[1] - z[0]) / layers
    for k in range(layers):
        nudge = rng.uniform(-0.012, 0.012)
        t.box(
            (x[0] + nudge, x[1] + nudge),
            y,
            (z[0] + step * k + 0.004, z[0] + step * (k + 1)),
            paint.varied(rng, 0.1),
        )
    count = max(3, round((y[1] - y[0]) / 0.17))
    dark = paint.shaded(0.45)
    with t.fine():
        for k in range(1, count):
            v = y[0] + (y[1] - y[0]) * k / count
            t.face(
                [
                    (x[0], v - 0.004, z[1] + 0.002),
                    (x[1], v - 0.004, z[1] + 0.002),
                    (x[1], v + 0.004, z[1] + 0.002),
                    (x[0], v + 0.004, z[1] + 0.002),
                ],
                dark,
                (0, 0, 1),
            )
            for u, w in ((x[0] - 0.014, -1), (x[1] + 0.014, 1)):
                t.face(
                    [
                        (u, v - 0.004, z[0]),
                        (u, v + 0.004, z[0]),
                        (u, v + 0.004, z[1]),
                        (u, v - 0.004, z[1]),
                    ],
                    dark,
                    (w, 0, 0),
                )
        for u in (x[0] + 0.55, x[1] - 0.55):
            loop = [
                (u, y[0] - 0.004, z[0]),
                (u, y[0] - 0.004, z[1] + 0.004),
                (u, y[1] + 0.004, z[1] + 0.004),
                (u, y[1] + 0.004, z[0]),
            ]
            t.bar(loop, 0.03, 0.003, IRONWORK, (1, 0, 0))


def coil(t: Train, x: float, r: float, half: float, z: float, paint: Paint) -> None:
    """A coil of steel strip lying across a wagon, wound tight, held by three bands."""
    bore = 0.3 * r + 0.04
    a, b = (x, -half, z), (x, half, z)
    turns = [(0.0, bore), (0.0, r), (2 * half, r), (2 * half, bore)]
    t.turned(a, b, turns, paint, 30, closed=True)
    t.turned((x, 0, z), (x, 1, z), [(0.0, bore), (0.0, 0.0)], SOOTY, 20, caps=False)
    with t.fine():
        for k in range(1, 9):
            at = bore + (r - bore) * k / 9
            for end, out in ((-half - 0.002, -1), (half + 0.002, 1)):
                t.turned(
                    (x, end, z),
                    (x, end + out, z),
                    [(0.0, at + 0.004), (0.0, at - 0.004)],
                    paint.shaded(0.62),
                    30,
                    caps=False,
                )
    for y in (-0.6 * half, 0.0, 0.6 * half):
        t.turned(
            (x, 0, z),
            (x, 1, z),
            [(y - 0.02, r), (y - 0.02, r + 0.005), (y + 0.02, r + 0.005), (y + 0.02, r)],
            IRONWORK,
            30,
            caps=False,
        )


def coils(t: Train, bed: Bed, n: int, rng: random.Random, many: int | None = None) -> None:
    """Coils of steel strip in their cradles across the wagon."""
    many = many or (5 if n == 6 else 6)
    step = 2 * bed.half / many
    r = min(0.72, step / 2 - 0.08)
    for k in range(many):
        x = bed.x - bed.half + step * (k + 0.5)
        big = r * rng.uniform(0.86, 1.0)
        coil(
            t,
            x,
            big,
            rng.uniform(0.56, 0.68),
            bed.z + 0.12 + big,
            Paint((136, 148, 164), "metal").shaded(rng.uniform(0.86, 1.08)),
        )
        for w in (-1, 1):
            wedge = [
                (x + w * 0.2, bed.z),
                (x + w * (big + 0.06), bed.z),
                (x + w * (big + 0.06), bed.z + 0.42),
                (x + w * 0.86 * big, bed.z + 0.42),
                (x + w * 0.42, bed.z + 0.12),
            ]
            t.sheet("side", wedge, (-0.8, 0.8), RUSTY)


def rolled(t: Train, bed: Bed, n: int, rng: random.Random) -> None:
    """Steel from the mill: girders chained down on the older wagons, coils on the later."""
    if n < 6:
        start = len(t.faces)
        girders(t, bed, rng)
        rusted = Paint((118, 96, 84), "iron")
        t.faces[start:] = [
            (
                points,
                paint.shaded(0.8).towards(rusted, 0.3) if paint.finish == "iron" else paint,
                fine,
            )
            for points, paint, fine in t.faces[start:]
        ]
    else:
        coils(t, bed, n, rng)


def stalks(t: Train, bed: Bed, n: int, rng: random.Random) -> None:
    """Sugar cane in bundles, one length after another."""
    parts = 1 if n < 5 else 2
    for k in range(parts):
        sugar(t, bed.part(k / parts, (k + 1) / parts), rng)


def cast(t: Train, bed: Bed, n: int, rng: random.Random) -> None:
    """Things cast in iron: a stove, wheels and drain pipes on the older wagons, great pipes and gear wheels on the later."""
    if n < 5:
        castings(t, bed, rng)
        return
    iron = Paint((92, 92, 98), "iron")
    shares = (
        ((0.0, 0.56, "pipes"), (0.58, 1.0, "wheels"))
        if n == 5
        else ((0.0, 0.4, "pipes"), (0.42, 0.58, "wheels"), (0.6, 1.0, "pipes"))
    )
    z = bed.floor + 0.12
    for start, end, kind in shares:
        a, b = bed.part(start, end).span
        for u in (a + 0.5, b - 0.5):
            t.box(
                (u - 0.07, u + 0.07),
                (-bed.wide + 0.05, bed.wide - 0.05),
                (bed.floor, z),
                matte(142, 108, 72),
                0.006,
            )
        if kind == "pipes":
            r = 0.27
            for row in range(3):
                many = 4 - row
                for k in range(many):
                    y = (k - (many - 1) / 2) * 0.62
                    cast_pipe(
                        t,
                        (a + 0.02, b - 0.02),
                        (y, z + 0.32 + 0.53 * row),
                        r,
                        iron.shaded(rng.uniform(0.86, 1.1)),
                        (k + row) % 2 == 0,
                        rng,
                    )
        else:
            many = max(2, int((b - a) / 0.62))
            for k in range(many):
                for y in (-0.68, 0.0, 0.68):
                    x = a + (b - a) * (k + 0.5) / many
                    cast_wheel(
                        t,
                        (x, y + rng.uniform(-0.03, 0.03), z + 0.66),
                        0.66,
                        iron.shaded(rng.uniform(0.86, 1.12)),
                        rng,
                        6,
                    )


def cooperage(t: Train, bed: Bed, n: int, rng: random.Random) -> None:
    barrels(t, bed, rng)


def laid_bricks(t: Train, bed: Bed, n: int, rng: random.Random) -> None:
    """Bricks: stacked by hand on the older wagons, on pallets in steel bands on the later."""
    if n < 5:
        bricks(t, bed, rng)
        return
    many = {5: 6, 6: 9, 7: 10}[n]
    step = 2 * bed.half / many
    for k in range(many):
        for w in (-1, 1):
            if rng.random() < 0.05:
                continue
            x, y = bed.x - bed.half + step * (k + 0.5), w * 0.5 * bed.wide
            half, wide = step / 2 - 0.06, bed.wide / 2 - 0.05
            high = 1.02 if rng.random() < 0.85 else 0.68
            red = matte(*rng.choice(((158, 66, 48), (172, 78, 54), (146, 58, 44), (164, 84, 62))))
            t.box(
                (x - half, x + half),
                (y - wide, y + wide),
                (bed.z, bed.z + 0.12),
                matte(168, 132, 88),
            )
            courses = round(high / 0.085)
            for c in range(courses):
                z0 = bed.z + 0.12 + 0.085 * c
                s = 0.004 * (c % 2)
                t.box(
                    (x - half + s, x + half - s),
                    (y - wide + s, y + wide - s),
                    (z0, z0 + 0.079),
                    red.varied(rng, 0.1),
                )
            with t.fine():
                for c in range(courses):
                    z0 = bed.z + 0.12 + 0.085 * c
                    for i in range(1, 5):
                        u = x - half + 2 * half * (i - 0.5 * (c % 2)) / 4.5
                        for s in (-1, 1):
                            v = y + s * (wide + 0.001)
                            t.face(
                                [
                                    (u, v, z0),
                                    (u + 0.007, v, z0),
                                    (u + 0.007, v, z0 + 0.079),
                                    (u, v, z0 + 0.079),
                                ],
                                red.shaded(0.42),
                                (0, s, 0),
                            )
                top = bed.z + 0.12 + 0.085 * courses
                for i in range(1, 9):
                    v = y - wide + 2 * wide * i / 9
                    t.face(
                        [
                            (x - half, v - 0.0035, top + 0.001),
                            (x + half, v - 0.0035, top + 0.001),
                            (x + half, v + 0.0035, top + 0.001),
                            (x - half, v + 0.0035, top + 0.001),
                        ],
                        red.shaded(0.42),
                        (0, 0, 1),
                    )
                for i in range(1, 5):
                    u = x - half + 2 * half * i / 5
                    t.face(
                        [
                            (u - 0.0035, y - wide, top + 0.001),
                            (u + 0.0035, y - wide, top + 0.001),
                            (u + 0.0035, y + wide, top + 0.001),
                            (u - 0.0035, y + wide, top + 0.001),
                        ],
                        red.shaded(0.42),
                        (0, 0, 1),
                    )
                for u in (x - 0.5 * half, x + 0.5 * half):
                    t.bar(
                        [
                            (u, y - wide - 0.004, bed.z + 0.1),
                            (u, y - wide - 0.004, top + 0.004),
                            (u, y + wide + 0.004, top + 0.004),
                            (u, y + wide + 0.004, bed.z + 0.1),
                        ],
                        0.02,
                        0.003,
                        SOOTY,
                        (1, 0, 0),
                    )


# Animals ------------------------------------------------------------------------------------------


def herd(t: Train, good: str, bed: Bed, above: float, rng: random.Random) -> None:
    """The stock in a pen: cows in two rows, pigs, sheep and hens on two decks, the upper one `above` the bed's edge. Of the small
    ones only those along the sides are kept, as nobody sees past them."""
    if good == "cattle":
        white, black, brown, tan = (
            matte(236, 230, 218),
            matte(50, 47, 48),
            matte(146, 78, 44),
            matte(184, 122, 74),
        )
        pink, grey = matte(212, 160, 144), matte(74, 66, 64)
        kinds = (
            (brown, white, white, "faced", pink),
            (white, black, black, "patched", grey),
            (tan, None, tan.shaded(0.86), "plain", grey),
            (black, white, black, "patched", grey),
            (white, brown, brown, "patched", pink),
        )
        many = max(2, int(2 * bed.half / 1.78))
        for i in range(many):
            for y in (-0.55, 0.55):
                x = bed.x - bed.half + 2 * bed.half * (i + 0.5) / many
                way = rng.choice((-1, 1))
                coat, other, face, kind, nose = rng.choice(kinds)
                start = len(t.faces)
                cow(
                    t,
                    coat.varied(rng, 0.05),
                    other,
                    face,
                    kind,
                    rng,
                    rng.uniform(-30, 30),
                    rng.uniform(-4, 18),
                    nose,
                )
                settle(t, start, 0.9, x - 0.14 * way, y, bed.floor + 0.02, 0 if way > 0 else 180)
        return
    start = len(t.faces)
    upper = bed.z + above
    if good == "pigs":
        pigs(t, bed, rng)
        pigs(t, Bed(bed.half, bed.wide, bed.z, upper, bed.x), rng)
    else:
        {"sheep": sheep, "chickens": chickens}[good](t, bed, rng, above)
    shy = 0.42 * bed.wide
    t.faces[start:] = [
        face
        for face in t.faces[start:]
        if any(abs(p.y) > shy for p in face[0])
        or any(
            max(p.z for p in face[0]) < floor + 0.07
            for floor in (bed.floor, upper)
            if min(p.z for p in face[0]) > floor - 0.05
        )
    ]


# Machines -----------------------------------------------------------------------------------------


def tyre(t: Train, at: Sequence[float], r: float, wide: float, hub: Paint, lugs: int = 0) -> None:
    """A wheel with a rubber tyre standing along x, its outer face towards the side it stands on."""
    x, y, z = at
    s = 1 if y >= 0 else -1
    a, b = (x, y - s * wide / 2, z), (x, y + s * wide / 2, z)
    t.turned(
        a,
        b,
        [
            (0.0, 0.55 * r),
            (0.0, 0.9 * r),
            (0.18 * wide, r),
            (0.82 * wide, r),
            (wide, 0.9 * r),
            (wide, 0.6 * r),
        ],
        RUBBER,
        16,
        caps=False,
    )
    t.turned(
        a,
        b,
        [
            (0.96 * wide, 0.6 * r),
            (0.8 * wide, 0.5 * r),
            (0.8 * wide, 0.2 * r),
            (0.98 * wide, 0.16 * r),
            (0.98 * wide, 0.0),
        ],
        hub,
        16,
        caps=False,
    )
    for k in range(lugs):
        turn = math.tau * k / lugs
        c, q = math.cos(turn), math.sin(turn)
        p = Vector((x + (r + 0.012) * c, y, z + (r + 0.012) * q))
        side, out = Vector((-q, 0, c)) * 0.03, Vector((c, 0, q))
        t.face(
            [
                p - side - Vector((0, wide / 2, 0)),
                p + side - Vector((0, wide / 2, 0)),
                p + side + Vector((0.0, wide / 2, 0)),
                p - side + Vector((0, wide / 2, 0)),
            ],
            RUBBER.shaded(1.3),
            out,
        )


def tractor(
    t: Train, x: float, z: float, paint: Paint, cab: bool, way: int = 1, big: float = 1.0
) -> None:
    """A farm tractor chained down: one with an open seat of the 1940s, or a new one with a cab."""
    start = len(t.faces)
    hub = Paint((206, 60, 44)) if not cab else Paint((222, 214, 190))
    rear, fore = 0.66, 0.36
    for s in (-1, 1):
        tyre(t, (-0.62, s * 0.66, rear), rear, 0.34, hub, 14)
        tyre(t, (1.05, s * 0.58, fore), fore, 0.2, hub)
        guard = arc(-0.62, rear, rear + 0.07, 25, 165, 8)
        t.sheet(
            "side",
            [*guard, *arc(-0.62, rear, rear + 0.03, 165, 25, 8)],
            tuple(sorted((s * 0.46, s * 0.84))),
            paint,
        )
    hood = rounded([(-0.25, 0.62), (0.25, 0.62), (0.25, 1.22), (-0.25, 1.22)], 0.09, 3)
    t.sheet("front", hood, (0.1, 1.42), paint)
    t.sheet(
        "front",
        rounded([(-0.22, 0.66), (0.22, 0.66), (0.22, 1.18), (-0.22, 1.18)], 0.07, 3),
        (1.42, 1.45),
        SOOTY,
    )
    with t.fine():
        for k in range(6):
            t.box((1.45, 1.458), (-0.2, 0.2), (0.7 + 0.08 * k, 0.725 + 0.08 * k), STEEL)
    for y in (-0.15, 0.15):
        t.turned(
            (1.44, y * 1.9, 1.02),
            (2, y * 1.9, 1.02),
            [(0, 0.075), (0.06, 0.08), (0.065, 0.0)],
            Paint((236, 230, 206)),
            10,
            caps=False,
        )
    t.box((-0.75, 0.2), (-0.17, 0.17), (0.4, 0.78), paint.shaded(0.8), 0.03)
    t.tube((0.5, 0.0, 1.2), (0.5, 0.0, 1.72), 0.035, IRONWORK, 8)
    t.tube((-0.62, -0.6, rear), (-0.62, 0.6, rear), 0.09, IRONWORK, 8)
    t.tube((1.05, -0.5, fore), (1.05, 0.5, fore), 0.05, IRONWORK, 8)
    if cab:
        glass = Paint((58, 74, 82), "glass")
        body = [
            (-0.98, 1.05),
            (0.05, 1.05),
            (0.12, 1.4),
            (-0.02, 2.02),
            (-0.92, 2.02),
            (-1.02, 1.4),
        ]
        t.sheet("side", body, (-0.52, 0.52), glass)
        t.sheet(
            "top",
            rounded([(-1.04, -0.6), (0.14, -0.6), (0.14, 0.6), (-1.04, 0.6)], 0.12, 4),
            (2.02, 2.12),
            paint.shaded(1.05),
        )
        for a, b in ((body[1], body[3]), (body[0], body[4]), (body[2], body[3])):
            for y in (-0.525, 0.505):
                t.sheet("side", ribbon([a, b], [0.05, 0.05]), (y, y + 0.02), BLACK)
        t.box((-1.0, 0.1), (-0.54, 0.54), (0.98, 1.06), paint, 0.01)
    else:
        t.box((-0.72, -0.36), (-0.24, 0.24), (0.98, 1.05), BLACK, 0.02)
        t.box((-0.78, -0.72), (-0.22, 0.22), (1.04, 1.3), BLACK, 0.02)
        t.turned(
            (-0.1, 0, 1.36),
            (-0.35, 0, 1.6),
            [(0, 0.2), (0.02, 0.2), (0.02, 0.17), (0.0, 0.17)],
            BLACK,
            14,
            closed=True,
        )
        t.tube((0.12, 0, 1.12), (-0.1, 0, 1.36), 0.018, BLACK, 6)
    with t.fine():
        for a, b in ((-1.2, -0.75), (1.55, 1.2)):
            for y in (-0.5, 0.5):
                t.tube((a, y * 1.3, 0.0), (b, y * 0.4, 0.5), 0.012, IRONWORK, 5)
    settle(t, start, big, x, 0.0, z, 0 if way > 0 else 180)


def portable_engine(t: Train, x: float, z: float, paint: Paint, way: int = 1) -> None:
    """A steam engine on wheels for threshing: a boiler with its chimney laid back, a flywheel over it and iron wheels."""
    start = len(t.faces)
    r, h = 0.4, 1.12
    t.turned(
        (-0.72, 0, h),
        (1, 0, h),
        [
            (0, r),
            (0.5, r),
            (1.62, r),
            (1.62, r + 0.02),
            (1.9, r + 0.02),
            (1.92, 0.3 * r),
            (1.93, 0),
        ],
        paint,
        22,
        caps=False,
    )
    t.sheet(
        "front",
        [(-r, h), *arc(0, h, r, 180, 0, 10), (r, h), (r, 0.5), (-r, 0.5)],
        (-1.3, -0.7),
        paint.shaded(0.94),
    )
    for u in (-0.68, -0.05, 0.6):
        t.turned(
            (u, 0, h),
            (u + 1, 0, h),
            [(0, r), (0, r + 0.008), (0.05, r + 0.008), (0.05, r)],
            Paint((190, 152, 76), "metal"),
            22,
            caps=False,
        )
    red = Paint((168, 48, 40))
    for u, big in ((-0.98, 0.52), (0.92, 0.38)):
        for s in (-1, 1):
            at, far = (u, s * 0.62, big), (u, s * 1.62, big)
            t.turned(
                at,
                far,
                [(0, big), (0.11, big), (0.11, big - 0.03), (0, big - 0.03)],
                IRONWORK,
                20,
                closed=True,
            )
            t.turned(at, far, [(-0.02, 0.07), (0.14, 0.07), (0.14, 0)], red, 10, caps=False)
            for k in range(10):
                a = math.tau * k / 10
                t.bar(
                    [
                        (u, s * 0.675, big),
                        (
                            u + (big - 0.02) * math.cos(a),
                            s * 0.675,
                            big + (big - 0.02) * math.sin(a),
                        ),
                    ],
                    0.05,
                    0.012,
                    red,
                    (0, 1, 0),
                )
        t.tube((u, -0.66, big), (u, 0.66, big), 0.035, IRONWORK, 8)
    t.box((-0.1, 0.34), (-0.13, 0.17), (h + r - 0.03, h + r + 0.24), paint.shaded(0.82), 0.02)
    fly = (-0.42, 0.5, h + r + 0.16)
    t.turned(
        fly,
        (fly[0], 2, fly[2]),
        [(0, 0.46), (0.12, 0.46), (0.12, 0.41), (0, 0.41)],
        IRONWORK,
        24,
        closed=True,
    )
    for k in range(6):
        a = math.tau * k / 6 + 0.3
        t.bar(
            [
                (fly[0], 0.56, fly[2]),
                (fly[0] + 0.43 * math.cos(a), 0.56, fly[2] + 0.43 * math.sin(a)),
            ],
            0.055,
            0.03,
            IRONWORK,
            (0, 1, 0),
        )
    t.tube((fly[0], -0.2, fly[2]), (fly[0], 0.66, fly[2]), 0.035, STEEL, 10)
    t.box((-0.5, -0.34), (-0.16, 0.2), (h + r - 0.02, h + r + 0.2), IRONWORK, 0.01)
    t.tube((-0.4, 0.02, h + r + 0.16), (0.0, 0.02, h + r + 0.1), 0.02, STEEL, 8)
    t.turned(
        (0.98, 0, h + r - 0.04), (0.98, 0, 9), [(0, 0.15), (0.12, 0.13)], IRONWORK, 14, caps=False
    )
    t.turned(
        (0.94, 0, h + r + 0.2),
        (-1, 0, h + r + 0.52),
        [(0, 0.12), (1.5, 0.1), (1.52, 0.17), (1.64, 0.17), (1.64, 0.0)],
        IRONWORK,
        14,
        caps=False,
    )
    settle(t, start, 1.0, x, 0.0, z, 0 if way > 0 else 180)


def machines(t: Train, bed: Bed, n: int, rng: random.Random) -> None:
    """Machines for farms and works, chained down and one of them under a sheet: steam engines on wheels, later tractors."""
    z, green, red, blue = (
        bed.floor + 0.01,
        Paint((44, 86, 58)),
        Paint((172, 46, 36)),
        Paint((52, 88, 148)),
    )
    x0, x1 = bed.span
    if n < 5:
        portable_engine(t, x0 + 1.55, z, green)
        top = lambda x, y: z + 1.5 - 0.5 * abs(2 * (x - x1 + 1.3) / 2.2) ** 3 - 0.16 * abs(y)
        a, b = x1 - 2.35, x1 - 0.2
        sheet_over(t, (a, b), top, 0.92, 0.72, matte(92, 96, 78), rng, 2)
        t.box((a + 0.05, b - 0.05), (-0.86, 0.86), (z, z + 0.85), matte(128, 96, 64))
        return
    many = {5: 2, 6: 3, 7: 4}[n]
    paints = (red, Paint((92, 98, 96)), red) if n == 5 else (red, blue, green, red)
    step = 2 * bed.half / many
    for k in range(many):
        tractor(
            t,
            x0 + step * (k + 0.5),
            z,
            paints[k % len(paints)],
            n > 5,
            1 if n == 7 or k % 2 == 0 else -1,
            1.1 if n == 5 else 1.0,
        )


def field_gun(t: Train, x: float, z: float, paint: Paint, way: int = 1, long: float = 2.3) -> None:
    """A field gun with its shield, its trail on the floor and its wheels chocked."""
    start = len(t.faces)
    r = 0.56
    for s in (-1, 1):
        at, far = (0, s * 0.72, r), (0, s * 1.72, r)
        t.turned(
            at, far, [(0, r), (0.1, r), (0.1, r - 0.07), (0, r - 0.07)], RUBBER, 20, closed=True
        )
        t.turned(at, far, [(-0.03, 0.09), (0.13, 0.09), (0.13, 0)], paint, 10, caps=False)
        for k in range(8):
            a = math.tau * k / 8 + 0.2
            t.bar(
                [
                    (0, s * 0.77, r),
                    ((r - 0.05) * math.cos(a), s * 0.77, r + (r - 0.05) * math.sin(a)),
                ],
                0.07,
                0.03,
                paint,
                (0, 1, 0),
            )
        t.sheet(
            "side",
            ribbon([(0.0, 0.62), (-1.0, 0.3), (-1.75, 0.06)], [0.16, 0.13, 0.1]),
            tuple(sorted((s * 0.18, s * 0.26))),
            paint,
        )
        t.box(
            (-0.72, -0.5),
            tuple(sorted((s * 0.66, s * 0.92))),
            (0.0, 0.2),
            matte(150, 116, 78),
            0.01,
        )
    t.tube((0, -0.72, r), (0, 0.72, r), 0.05, paint, 8)
    t.box((-1.85, -1.7), (-0.3, 0.3), (0.0, 0.16), paint)
    t.sheet(
        "front",
        [(-0.72, 0.42), (0.72, 0.42), (0.72, 1.06), (0.46, 1.36), (-0.46, 1.36), (-0.72, 1.06)],
        (0.16, 0.19),
        paint.shaded(1.04),
    )
    t.turned(
        (-0.5, 0, 0.86),
        (1, 0, 0.98),
        [
            (0, 0.0),
            (0, 0.13),
            (0.55, 0.12),
            (0.6, 0.085),
            (long - 0.2, 0.06),
            (long - 0.2, 0.1),
            (long, 0.1),
            (long, 0.045),
            (long - 0.06, 0.0),
        ],
        paint,
        14,
        caps=False,
    )
    t.box((-0.35, 0.75), (-0.1, 0.1), (0.68, 0.8), paint.shaded(0.88), 0.01)
    settle(t, start, 1.0, x, 0.0, z, 0 if way > 0 else 180)


def guns(t: Train, bed: Bed, n: int, rng: random.Random) -> None:
    """Field guns in a row, and boxes of shells at the end."""
    olive = Paint((96, 104, 66), "matte")
    x0, x1 = bed.span
    many = {3: 2, 4: 2, 5: 3, 6: 4, 7: 5}[n] if x1 - x0 > 5 else 1
    step = (x1 - x0 - 0.9) / many
    for k in range(many):
        field_gun(
            t,
            x0 + 0.95 + step * k + (step - 1.0) * 0.5,
            bed.floor + 0.01,
            olive.shaded(1.0 - 0.04 * (k % 2)),
            1,
            min(2.3, step - 0.1),
        )
    for y in (-0.62, 0.0, 0.62):
        t.box(
            (x1 - 0.85, x1 - 0.15),
            (y - 0.26, y + 0.26),
            (bed.floor, bed.floor + 0.5),
            olive.shaded(0.9),
            0.012,
        )
        with t.fine():
            t.box(
                (x1 - 0.85, x1 - 0.15),
                (y - 0.27, y + 0.27),
                (bed.floor + 0.34, bed.floor + 0.37),
                olive.shaded(0.6),
            )


def skin_of(
    t: Train,
    sections: Sequence[tuple[float, Sequence[tuple[float, float]]]],
    paint: Paint | Callable[[int, int], Paint],
    caps: bool = True,
) -> None:
    """A skin over outlines (y, z) at places along a car's body."""
    for (xa, a), (xb, b) in pairwise(sections):
        middle = Vector(
            (
                0,
                sum(p[0] for p in (*a, *b)) / (2 * len(a)),
                sum(p[1] for p in (*a, *b)) / (2 * len(a)),
            )
        )
        for i in range(len(a)):
            j = (i + 1) % len(a)
            corners = [
                Vector((xa, *a[i])),
                Vector((xb, *b[i])),
                Vector((xb, *b[j])),
                Vector((xa, *a[j])),
            ]
            out = sum(corners, Vector()) / 4 - middle
            out.x = 0
            t.face(corners, paint(i, len(a)) if callable(paint) else paint, out)
    if caps:
        for (x, line), w in ((sections[0], -1), (sections[-1], 1)):
            t.face([(x, *p) for p in line], paint(0, 1) if callable(paint) else paint, (w, 0, 0))


def shell(wide: float, low: float, high: float, soft: float) -> list[tuple[float, float]]:
    """The outline across a car's body: straight below, rounded off above."""
    half = [
        (wide, low),
        (wide * 1.02, low + 0.45 * (high - low)),
        (wide, high - soft),
        (wide - 0.3 * soft, high - 0.3 * soft),
        (wide - soft, high),
    ]
    return half + [(-y, z) for y, z in reversed(half)]


def motor_car(
    t: Train, x: float, z: float, paint: Paint, age: int, way: int = 1, big: float = 1.0
) -> None:
    """A motor car of the 1920s, 1940s, 1960s or 2000s."""
    start = len(t.faces)
    glass = Paint((44, 56, 64), "glass")
    chrome = Paint((196, 198, 200), "metal")
    if age == 1926:
        r = 0.33
        t.box((-1.3, 1.3), (-0.4, 0.4), (0.34, 0.44), BLACK, 0.01)
        skin_of(
            t,
            [
                (-1.25, shell(0.5, 0.42, 0.98, 0.1)),
                (-0.9, shell(0.58, 0.42, 1.02, 0.08)),
                (0.25, shell(0.56, 0.42, 1.0, 0.08)),
                (0.45, shell(0.42, 0.44, 0.98, 0.14)),
                (1.2, shell(0.3, 0.46, 0.94, 0.14)),
            ],
            paint,
        )
        t.sheet(
            "front",
            rounded([(-0.28, 0.46), (0.28, 0.46), (0.28, 0.97), (-0.28, 0.97)], 0.09, 3),
            (1.2, 1.25),
            chrome,
        )
        t.sheet(
            "side", [(-1.2, 1.0), (0.22, 0.99), (0.16, 1.44), (-1.1, 1.44)], (-0.52, 0.52), glass
        )
        t.sheet(
            "side",
            [(-1.32, 1.42), (0.3, 1.42), (0.24, 1.5), (-0.5, 1.54), (-1.24, 1.5)],
            (-0.58, 0.58),
            BLACK,
        )
        for u in (-1.16, -0.48, 0.18):
            for s in (-1, 1):
                t.box(
                    (u - 0.03, u + 0.03),
                    tuple(sorted((s * 0.52, s * 0.545))),
                    (0.98, 1.44),
                    paint.shaded(0.8),
                )
        for s in (-1, 1):
            for u in (-0.95, 0.98):
                spoked(t, (u, s * 0.55, r), r, paint)
                line = arc(u, r, r + 0.06, 5, 175, 8)
                t.sheet(
                    "side",
                    [*line, *arc(u, r, r + 0.03, 175, 5, 8)],
                    tuple(sorted((s * 0.42, s * 0.68))),
                    BLACK,
                )
            t.box((-0.6, 0.62), tuple(sorted((s * 0.48, s * 0.68))), (0.34, 0.37), BLACK)
            t.turned(
                (1.16, s * 0.34, 0.86),
                (2, s * 0.34, 0.86),
                [(0, 0.03), (0.08, 0.085), (0.09, 0.0)],
                chrome,
                10,
                caps=False,
            )
    else:
        long, wide, r, base, belt, top = {
            1948: (3.75, 0.74, 0.31, 1.12, 0.86, 1.46),
            1965: (3.3, 0.68, 0.28, 1.0, 0.82, 1.36),
            2005: (4.0, 0.84, 0.31, 1.26, 0.94, 1.46),
        }[age]
        h, low = long / 2, 0.24
        nose, tail = {1948: (0.62, 0.6), 1965: (0.6, 0.6), 2005: (0.66, 0.78)}[age]
        soft = {1948: 0.2, 1965: 0.12, 2005: 0.14}[age]
        t_ = [
            (-h, shell(0.78 * wide, low + 0.08, tail, soft)),
            (-h + 0.16, shell(0.94 * wide, low, tail + 0.1, soft)),
            (-0.62 * h, shell(wide, low, belt, soft)),
            (0.42 * h, shell(wide, low, belt, soft)),
            (h - 0.2, shell(0.95 * wide, low, nose + 0.1, soft)),
            (h, shell(0.8 * wide, low + 0.06, nose - 0.04, soft)),
        ]
        skin_of(t, t_, paint)
        a, b, c, d = {
            1948: (-0.88, -0.5, 0.12, 0.42),
            1965: (-0.82, -0.56, 0.16, 0.46),
            2005: (-0.98, -0.76, 0.1, 0.62),
        }[age]
        roof_wide = 0.76 * wide
        house = [
            (a * h, 0.92 * wide, belt - 0.03),
            (b * h, roof_wide, top - 0.03),
            (c * h, roof_wide, top - 0.03),
            (d * h, 0.92 * wide, belt - 0.03),
        ]
        for s in (-1, 1):
            t.face(
                [
                    (house[0][0], s * house[0][1], house[0][2]),
                    (house[3][0], s * house[3][1], house[3][2]),
                    (house[2][0], s * house[2][1], house[2][2]),
                    (house[1][0], s * house[1][1], house[1][2]),
                ],
                glass,
                (0, s, 0.3),
            )
        for p, q, w in ((house[0], house[1], -1), (house[3], house[2], 1)):
            t.face(
                [(p[0], -p[1], p[2]), (p[0], p[1], p[2]), (q[0], q[1], q[2]), (q[0], -q[1], q[2])],
                glass,
                (w, 0, 0.5),
            )
        roof_line = lambda w: rounded(
            [(-w, top - 0.05), (w, top - 0.05), (0.86 * w, top + 0.02), (-0.86 * w, top + 0.02)],
            0.03,
            2,
        )
        skin_of(
            t,
            [
                (b * h - 0.06, roof_line(roof_wide * 0.92)),
                (b * h + 0.12, roof_line(roof_wide * 1.03)),
                (c * h - 0.12, roof_line(roof_wide * 1.03)),
                (c * h + 0.06, roof_line(roof_wide * 0.92)),
            ],
            paint,
        )
        for s in (-1, 1):
            middle = (b + c) / 2 * h
            for (u0, y0, z0), (u1, y1, z1) in (
                (house[0], house[1]),
                (house[3], house[2]),
                ((middle, 0.92 * wide, belt - 0.03), (middle, roof_wide, top - 0.03)),
            ):
                t.bar(
                    [(u0, s * (y0 + 0.004), z0), (u1, s * (y1 + 0.006), z1)],
                    0.06,
                    0.014,
                    paint,
                    (0, 1, 0),
                )
            for u in (-base, base * 0.98):
                tyre(
                    t,
                    (u, s * (wide - 0.055), r),
                    r,
                    0.18,
                    chrome if age < 2000 else Paint((150, 152, 156), "metal"),
                )
                well = [*arc(u, r, r + 0.055, -8, 188, 12)]
                t.sheet(
                    "side",
                    well,
                    tuple(sorted((s * (wide - 0.1), s * (wide * 1.02 + 0.004)))),
                    SOOTY,
                )
            lamp = (h - 0.02, s * 0.66 * wide, nose - 0.06)
            t.turned(
                lamp,
                (9, lamp[1], lamp[2]),
                [(0, 0.085), (0.03, 0.08), (0.035, 0.0)],
                Paint((238, 234, 214)),
                10,
                caps=False,
            )
            t.box(
                (-h - 0.01, -h + 0.05),
                tuple(sorted((s * 0.52 * wide, s * 0.74 * wide))),
                (tail - 0.16, tail - 0.06),
                Paint((176, 34, 30)),
            )
        for u in (-h - 0.04, h - 0.02):
            t.box(
                (u, u + 0.07),
                (-0.84 * wide, 0.84 * wide),
                (low + 0.12, low + 0.2),
                chrome if age < 2000 else paint.shaded(0.7),
                0.01,
            )
        with t.fine():
            t.box(
                (h - 0.03, h + 0.012), (-0.36 * wide, 0.36 * wide), (low + 0.22, nose - 0.08), SOOTY
            )
            for s in (-1, 1):
                for u in ((b + c) / 2 * h, a * h * 0.4 + 0.02):
                    t.box(
                        (u - 0.004, u + 0.004),
                        tuple(sorted((s * wide, s * (wide * 1.025)))),
                        (low + 0.1, belt - 0.1),
                        paint.shaded(0.5),
                    )
    settle(t, start, big, x, 0.0, z, 0 if way > 0 else 180)


def spoked(t: Train, at: Sequence[float], r: float, paint: Paint) -> None:
    """A light wheel with wooden spokes and a thin tyre."""
    x, y, z = at
    s = 1 if y > 0 else -1
    t.turned(
        (x, y, z),
        (x, y + s, z),
        [(0, r), (0.07, r), (0.07, r - 0.05), (0, r - 0.05)],
        RUBBER,
        16,
        closed=True,
    )
    t.turned((x, y, z), (x, y + s, z), [(0.0, 0.05), (0.09, 0.05), (0.09, 0)], STEEL, 8, caps=False)
    for k in range(10):
        a = math.tau * k / 10
        t.bar(
            [
                (x, y + s * 0.035, z),
                (x + (r - 0.04) * math.cos(a), y + s * 0.035, z + (r - 0.04) * math.sin(a)),
            ],
            0.026,
            0.02,
            paint,
            (0, 1, 0),
        )


BODYWORK = {
    1926: ((44, 66, 104), (128, 36, 34), (58, 82, 60)),
    1948: ((120, 40, 48), (92, 118, 128), (212, 204, 180), (56, 92, 72)),
    1965: ((226, 222, 208), (176, 40, 34), (66, 128, 170), (210, 160, 56), (64, 118, 88), (168, 160, 144)),
    2005: ((176, 180, 184), (164, 26, 30), (32, 62, 118), (232, 232, 230), (54, 58, 64), (60, 108, 160)),
}  # fmt: skip
"""What cars were painted, by their years."""


def tank(t: Train, x: float, z: float, age: int, way: int = 1) -> None:
    """A tank with its gun turned back over its engine: a sloped one of the 1940s with big wheels or a later, broader one."""
    start = len(t.faces)
    paint = matte(88, 98, 58) if age < 1960 else matte(84, 92, 66)
    long, wide, belly, deck = (5.9, 1.5, 0.42, 1.42) if age < 1960 else (6.6, 1.55, 0.44, 1.5)
    h = long / 2
    hull = [
        (-h + 0.35, belly),
        (h - 0.75, belly),
        (h, belly + 0.48),
        (h - 1.15, deck),
        (-h + 0.55, deck),
        (-h, belly + 0.6),
    ]
    t.sheet("side", hull, (-0.94, 0.94), paint)
    t.sheet(
        "side",
        [(-h + 0.1, 0.98), (h - 0.3, 0.98), (h - 1.0, deck - 0.02), (-h + 0.5, deck - 0.02)],
        (-wide + 0.05, wide - 0.05),
        paint,
    )
    n = 5 if age < 1960 else 6
    r = 0.41 if age < 1960 else 0.33
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.98, s * (wide - 0.02)))
        ring = rounded(
            [
                (-h + 0.62, 0.02),
                (h - 0.7, 0.02),
                (h - 0.08, 0.6),
                (h - 0.2, 0.95),
                (-h + 0.15, 0.95),
                (-h + 0.02, 0.55),
            ],
            0.16,
            3,
        )
        inner = rounded(
            [
                (-h + 0.68, 0.08),
                (h - 0.74, 0.08),
                (h - 0.15, 0.6),
                (h - 0.25, 0.88),
                (-h + 0.2, 0.88),
                (-h + 0.09, 0.55),
            ],
            0.13,
            3,
        )
        t.sheet("side", ring, (y0, y1), Paint((62, 58, 56), "iron"), [inner])
        with t.fine():
            for k in range(30):
                u = -h + 0.6 + (long - 1.3) * k / 29
                t.box((u - 0.012, u + 0.012), (y0 - 0.004, y1 + 0.004), (0.0, 0.03), IRONWORK)
                t.box((u - 0.012, u + 0.012), (y0 - 0.004, y1 + 0.004), (0.94, 0.965), IRONWORK)
        for k in range(n):
            u = -h + 0.98 + (long - 1.95) * k / (n - 1)
            t.turned(
                (u, s * 1.0, 0.07 + r),
                (u, s * 9, 0.07 + r),
                [
                    (0, r),
                    (0.4, r),
                    (0.4, 0.8 * r),
                    (0.36, 0.72 * r),
                    (0.38, 0.2 * r),
                    (0.42, 0.16 * r),
                    (0.42, 0),
                ],
                paint.shaded(0.86),
                18,
                caps=False,
            )
        for u, big in ((-h + 0.42, 0.3), (h - 0.42, 0.27)):
            t.turned(
                (u, s * 1.05, 0.6),
                (u, s * 9, 0.6),
                [(0, big), (0.34, big), (0.32, 0.5 * big), (0.36, 0)],
                paint.shaded(0.8),
                14,
                caps=False,
            )
    turret = [
        (-1.05, -0.5),
        (-0.7, -0.92),
        (0.55, -0.98),
        (1.05, -0.5),
        (1.05, 0.5),
        (0.55, 0.98),
        (-0.7, 0.92),
        (-1.05, 0.5),
    ]
    grown = lambda k, dx=0.0: [Vector((u * k + dx, v * k, 0)) for u, v in turret]
    rows_ = [(deck, 1.0), (deck + 0.3, 1.04), (deck + 0.66, 0.78)]
    t.loft([[p + Vector((0, 0, q)) for p in grown(k)] for q, k in rows_], paint.shaded(1.04))
    t.turned(
        (-0.2, 0.32, deck + 0.64),
        (-0.2, 0.32, 9),
        [(0, 0.26), (0.14, 0.25), (0.17, 0.2), (0.18, 0)],
        paint,
        16,
        caps=False,
    )
    muzzle = deck + 0.42
    reach = 3.1 if age < 1960 else 4.0
    t.turned(
        (0.9, 0, muzzle),
        (9, 0, muzzle),
        [
            (0, 0.2),
            (0.25, 0.16),
            (0.27, 0.085),
            (0.55 * reach, 0.075),
            (0.55 * reach, 0.1),
            (0.68 * reach, 0.1),
            (0.68 * reach, 0.07),
            (reach - 0.25, 0.065),
            (reach - 0.25, 0.1),
            (reach, 0.1),
            (reach, 0.05),
            (reach - 0.05, 0),
        ],
        paint,
        14,
        caps=False,
    )
    for y in (-0.55, 0.0, 0.55):
        t.box(
            (-h + 0.62, -h + 1.5),
            (y - 0.22, y + 0.22),
            (deck, deck + 0.04),
            paint.shaded(0.85),
            0.01,
        )
    for s in (-1, 1):
        t.box(
            (-1.9, -0.3),
            tuple(sorted((s * 1.06, s * 1.38))),
            (deck - 0.02, deck + 0.2),
            paint.shaded(0.92),
            0.02,
        )
    with t.fine():
        for k in range(7):
            t.box(
                (-h + 0.66 + 0.12 * k, -h + 0.7 + 0.12 * k),
                (-0.75, 0.75),
                (deck + 0.04, deck + 0.055),
                SOOTY,
            )
        for s in (-1, 1):
            t.lettering(
                "214",
                "left" if s > 0 else "right",
                s * 0.985,
                (-0.1, deck + 0.24),
                0.26,
                matte(226, 222, 206),
                "block",
                curves=2,
            )
    settle(t, start, 1.0, x, 0.0, z, 0 if way > 0 else 180)


def fuselage(t: Train, bed: Bed, n: int, rng: random.Random) -> None:
    """The body of a plane on its cradles, without its wings: of bare riveted metal, painted, or as it leaves the works today in
    green primer with its openings taped over."""
    x0, x1 = bed.span
    x0, x1 = x0 + 0.25, x1 - 0.2
    r = {5: 1.06, 6: 1.24, 7: 1.36}[n]
    z = bed.z + 0.34 + r
    skin = {
        5: Paint((176, 180, 184), "metal"),
        6: Paint((224, 226, 226), "gloss"),
        7: Paint((122, 146, 84), "paint"),
    }[n]
    nose = 2.1 if n > 5 else 1.7
    line = [
        (x0, 0.0),
        (x0, r),
        ((x0 + x1 - nose) / 2, r),
        (x1 - nose, r),
        (x1 - 0.72 * nose, 0.97 * r),
        (x1 - 0.42 * nose, 0.8 * r),
        (x1 - 0.18 * nose, 0.55 * r),
        (x1 - 0.05 * nose, 0.28 * r),
        (x1, 0.0),
    ]
    with t.tinted(patches(0.8, 0.07, 3.0)):
        steps = max(4, round((x1 - x0 - nose) / 1.2))
        body = [(x0 + (x1 - nose - x0) * k / steps, r) for k in range(steps + 1)] + line[4:]
        t.turned((0, 0, z), (1, 0, z), body, skin, 36, caps=False)
    tape = Paint((214, 214, 206), "matte")

    def spot(u: float, a: float, s: int) -> Vector:
        """The skin at a place along and an angle up, a little over it."""
        far = (
            next(
                (
                    ra + (rb - ra) * (u - ua) / (ub - ua)
                    for (ua, ra), (ub, rb) in pairwise(line[1:])
                    if ua <= u <= ub
                ),
                r,
            )
            + 0.018
        )
        return Vector((u, s * far * math.cos(a), z + far * math.sin(a)))

    t.turned(
        (x0, 0, z),
        (x0 - 1, 0, z),
        [(0, r), (0.04, 0.96 * r), (0.05, 0)],
        tape if n == 7 else SOOTY,
        36,
        caps=False,
    )
    count = int((x1 - nose - x0 - 1.0) / 0.52)
    for s in (-1, 1):
        for k in range(count):
            u = x0 + 0.7 + 0.52 * k
            a = 0.24
            y, v = r * math.cos(a), z + r * math.sin(a)
            shape = [
                (u + 0.11 * math.cos(c), v + 0.15 * math.sin(c))
                for c in (0.0, 0.7, 1.57, 2.4, 3.14, 3.9, 4.71, 5.5)
            ]
            t.face(
                [(p, s * (y + 0.006 - (q - v) * math.tan(a)), q) for p, q in shape],
                tape if n == 7 else Paint((40, 48, 54), "glass"),
                (0, s, 0.2),
            )
        if n == 6:
            for k in range(steps):
                a, b = x0 + (x1 - nose - x0) * k / steps, x0 + (x1 - nose - x0) * (k + 1) / steps
                for low, tone in ((-0.06, Paint((176, 40, 38))), (-0.13, Paint((40, 66, 128)))):
                    p, q = (r + 0.005) * math.cos(low), (r + 0.005) * math.cos(low - 0.055)
                    t.face(
                        [
                            (a, s * q, z + r * math.sin(low - 0.055)),
                            (b, s * q, z + r * math.sin(low - 0.055)),
                            (b, s * p, z + r * math.sin(low)),
                            (a, s * p, z + r * math.sin(low)),
                        ],
                        tone,
                        (0, s, 0),
                    )
        door = x1 - nose - 0.42
        outline = rounded(
            [
                (door - 0.36, -0.42 * r),
                (door + 0.36, -0.42 * r),
                (door + 0.36, 0.62 * r),
                (door - 0.36, 0.62 * r),
            ],
            0.12,
            3,
        )
        for (u0, v0), (u1, v1) in zip(outline, outline[1:] + outline[:1], strict=True):
            ya, yb = math.sqrt(r * r - v0 * v0) + 0.006, math.sqrt(r * r - v1 * v1) + 0.006
            with t.fine():
                t.tube((u0, s * ya, z + v0), (u1, s * yb, z + v1), 0.008, SOOTY, 4)
        for u0, u1, a0, a1 in (
            (0.32, 0.45, 0.6, 0.94),
            (0.48, 0.65, 0.64, 1.02),
            (0.48, 0.65, 1.07, 1.52),
        ):
            for i in range(4):
                for j in range(4):
                    ua, ub = u0 + (u1 - u0) * i / 4, u0 + (u1 - u0) * (i + 1) / 4
                    va, vb = a0 + (a1 - a0) * j / 4, a0 + (a1 - a0) * (j + 1) / 4
                    pane = [
                        spot(x1 - nose + nose * u, a, s)
                        for u, a in ((ua, va), (ub, va), (ub, vb), (ua, vb))
                    ]
                    t.face(pane, Paint((30, 38, 44), "glass"), (0.5, s * 0.6, 0.6))
    with t.fine():
        for k in range(1, steps):
            u = x0 + (x1 - nose - x0) * k / steps
            t.turned(
                (0, 0, z),
                (1, 0, z),
                [(u - 0.008, r + 0.0025), (u + 0.008, r + 0.0025)],
                skin.shaded(0.74),
                36,
                caps=False,
            )
    yellow = Paint((208, 158, 44))
    for u in (x0 + 0.8, (x0 + x1) / 2 - 0.4, x1 - nose - 0.4):
        cradle = [(-r * 0.92, bed.z), *arc(0, z, r + 0.01, 214, 326, 10), (r * 0.92, bed.z)]
        t.sheet("front", cradle, (u - 0.09, u + 0.09), yellow)


def cars_on(t: Train, bed: Bed, n: int, decks: Sequence[float]) -> None:
    """Motor cars of their day, nose to tail on each deck."""
    age = {4: 1926, 5: 1948, 6: 1965, 7: 2005}[n]
    many = {4: 2, 5: 2, 6: 3, 7: 3}[n]
    step = 2 * bed.half / many
    paints = [Paint(c, "gloss") for c in BODYWORK[age]]
    k = 0
    for z in decks:
        for i in range(many):
            x = bed.x - bed.half + step * (i + 0.5)
            motor_car(
                t,
                x,
                z,
                paints[k % len(paints)],
                age,
                1 if age > 1930 or i % 2 == 0 else -1,
                min(1.0, (step - 0.12) / {1926: 2.9, 1948: 3.8, 1965: 3.4, 2005: 4.1}[age]),
            )
            k += 1


LOADS: dict[str, Callable[[Train, Bed, int, random.Random], None]] = {
    "logs": logs, "planks": boards, "steel": rolled, "sugar": stalks, "castings": cast, "barrels": cooperage, "bricks": laid_bricks,
    "machinery": machines, "guns": guns, "planes": fuselage,
}  # fmt: skip
"""How each good that rides in sight on a flat or between low sides is laid on it."""
