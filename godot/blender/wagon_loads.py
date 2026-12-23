"""What each good looks like on its wagon, after the old game's loads (`wagon_loads.py` there): the same things in the same
places and colours, now at their true sizes.

Every load is a function of the train it is drawn on, the bed it stands on and a random source of its own.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

from goods_kit import (
    BRASS,
    DARK_WOOD,
    HOOP,
    INK,
    case,
    cask,
    cord,
    even_run,
    frame,
    lathe,
    line_on,
    profile_at,
    pyramid,
    rocks,
    sheet_over,
    skin,
    slab,
    spun,
    stencil,
    top_of,
    under,
)
from mathutils import Vector, noise
from train_kit import Paint, Train, grain, patches
from wagon_kit import DARK_IRON, Bed, marks

Load = Callable[[Train, Bed, random.Random], None]


def matte(*rgb: int) -> Paint:
    return Paint(rgb, "matte")


# The land's


def sheaf(
    t: Train, at: Sequence[float], r: float, high: float, stalk: Paint, ear: Paint, twine: Paint, rng: random.Random,
    head: Callable[[Train, Vector, Vector, random.Random], None], count: int, stems: Paint | None = None, upright: float = 1.0,
) -> None:  # fmt: skip
    """A sheaf standing on its cut end, tied round its waist, its heads spread out over that. Up close the `stems` they
    stand on show between them, which from afar are lost in the colour of the `ear`. The heads lean out by `upright` times
    as much as flowers do: ears that lean out far would be seen end on."""
    x, y, z = at
    lean = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05))
    profile = [(0, 0.86 * r), (0.28 * high, 0.71 * r), (0.36 * high, 0.71 * r), (0.62 * high, 0.92 * r),
               (0.8 * high, 0.86 * r), (0.91 * high, 0.55 * r), (0.95 * high, 0.0)]  # fmt: skip
    stripes = [rng.uniform(0.74, 1.12) for _ in range(20)]
    bands = [stalk.shaded(0.86), twine, stalk, ear.shaded(0.85), ear.shaded(0.81), ear.shaded(0.78)]
    with t.soft(), t.tinted(patches(0.07, 0.2, rng.uniform(0, 50))):
        lathe(
            t,
            at,
            profile,
            lambda k, i: bands[k].shaded(1.0 if k == 1 else stripes[i]),
            20,
            lean=lean,
        )

    def spot(a: float, h: float, out: float) -> Vector:
        far = profile_at(profile, h) + out
        return Vector(
            (x + lean[0] * h + far * math.cos(a), y + lean[1] * h + far * math.sin(a), z + h)
        )

    with t.fine():
        if stems:
            with t.soft(), t.tinted(patches(0.05, 0.4, rng.uniform(0, 50))):
                lathe(
                    t,
                    at,
                    [(h, w + 0.004) for h, w in profile[3:]],
                    lambda k, i: stems.shaded(stripes[i]),
                    20,
                    lean=lean,
                )
        for a in spun(20, rng.uniform(0, 1)):
            a += rng.uniform(-0.1, 0.1)
            tone = stalk.varied(rng, 0.22)
            aside = Vector((-math.sin(a), math.cos(a), 0)) * 0.006
            heights = [0.0, 0.28 * high, 0.36 * high, 0.66 * high]
            line = [
                spot(a + 0.05 * k * rng.uniform(-1, 1), h, 0.006) for k, h in enumerate(heights)
            ]
            for k, (p, q) in enumerate(pairwise(line)):
                if k != 1:
                    t.face(
                        [p - aside, p + aside, q + aside, q - aside],
                        tone,
                        (math.cos(a), math.sin(a), 0),
                    )
        for h in (0.3, 0.335):
            cord(t, [spot(a, h * high, 0.006) for a in spun(12)], 0.009, twine, 4, True)
        whorls = (
            (0.62, 0.27, 0.42),
            (0.74, 0.29, 0.6),
            (0.84, 0.21, 0.75),
            (0.905, 0.15, 0.7),
            (0.94, 0.08, 0.3),
        )
        for k, (h, part, droop) in enumerate(whorls):
            n = max(3, round(part * count))
            for a in spun(n, k * 0.37 + rng.uniform(0, 0.2)):
                a += rng.uniform(-0.5, 0.5) * math.tau / n
                up = (h + rng.uniform(-0.035, 0.03)) * high
                foot = spot(a, up, 0.008 - 0.014 * upright if k < 4 else rng.uniform(-0.1, 0.0) * r)
                droop *= upright
                out = Vector((math.cos(a), math.sin(a), 0))
                way = (
                    out * droop
                    + Vector((0, 0, 1.0 - 0.45 * droop))
                    + Vector([rng.uniform(-0.17, 0.17) for _ in range(3)])
                )
                head(t, foot, way.normalized(), rng)


def wheat(t: Train, bed: Bed, rng: random.Random) -> None:
    """Sheaves stood close together, tied with red twine, their ears over the sides."""
    stalk, gold = matte(206, 164, 82), matte(236, 192, 92)

    def ear(t: Train, foot: Vector, way: Vector, rng: random.Random) -> None:
        _, first, second = frame(way)
        long, thick = rng.uniform(0.17, 0.23), 0.027
        tone = gold.varied(rng, 0.15)
        middle = foot + way * long * 0.42
        ring = [middle + (first * math.cos(b) + second * math.sin(b)) * thick for b in spun(4, 0.4)]
        tip = foot + way * long
        for k, (a, b) in enumerate(pairwise([*ring, ring[0]])):
            out = (a + b) / 2 - middle
            t.face([foot, b, a], tone.shaded(0.88 if k % 2 else 0.98), out - way * 0.005)
            t.face([a, b, tip], tone.shaded(0.92 if k % 2 else 1.06), out + way * 0.005)
        end = (
            tip
            + way * long * 0.4
            + first * rng.uniform(-0.02, 0.02)
            + second * rng.uniform(-0.02, 0.02)
        )
        t.face(
            [tip - way * 0.04 - second * 0.004, tip - way * 0.04 + second * 0.004, end],
            tone.shaded(1.15),
            first,
        )

    under(t, bed, stalk.shaded(0.5))
    for _, _, x, y in bed.spots(0.62, 0.6):
        at = (x + rng.uniform(-0.03, 0.03), y + rng.uniform(-0.02, 0.02), bed.z - 0.08)
        sheaf(
            t,
            at,
            0.335,
            rng.uniform(0.98, 1.14),
            stalk,
            gold,
            matte(166, 58, 40),
            rng,
            ear,
            92,
            gold.shaded(0.62),
            0.42,
        )


# The forest's and the mines'


def coal(t: Train, bed: Bed, rng: random.Random) -> None:
    """Coal in big black lumps, a few of them catching the light."""
    tones = [
        Paint(c, "matte") for c in ((36, 36, 40), (28, 28, 32), (50, 50, 56), (40, 40, 45))
    ] + [Paint((74, 76, 86), "paint")]
    rocks(t, bed, top_of(bed, 0.52, -0.06, seed=3), tones, (0.13, 0.3), rng, 0.76)


def iron(t: Train, bed: Bed, rng: random.Random) -> None:
    """Red iron ore in heavy lumps."""
    tones = [
        matte(*c)
        for c in ((146, 78, 56), (124, 62, 44), (168, 96, 68), (108, 58, 46), (132, 84, 70))
    ]
    rocks(t, bed, top_of(bed, 0.44, -0.06, seed=8), tones, (0.13, 0.32), rng, 0.76)


def trunk(
    t: Train, a: Sequence[float], b: Sequence[float], r: float, bark: Paint, wood: Paint, rng: random.Random, stubs: int = 2,
    marked: str = "",
) -> None:  # fmt: skip
    """A felled tree cut to length: its bark furrowed, stubs where branches were, and at its ends the rings of its years."""
    foot, far = Vector(a), Vector(b)
    way, first, second = frame(far - foot)
    long = (far - foot).length
    sides, n = 16, max(4, round(long / 0.42))
    seed, taper = rng.uniform(0, 90), rng.uniform(-0.09, 0.09)
    bow = (first * rng.uniform(-1, 1) + second * rng.uniform(-1, 1)) * 0.02

    def at(s: float, turn: float, out: float = 0.0) -> Vector:
        lump = noise.noise(Vector((math.cos(turn) * 1.3, math.sin(turn) * 1.3, s * 3.0 + seed)))
        wide = r * (1 + taper * (s - 0.5) + 0.07 * lump) + out
        return (
            foot
            + way * long * s
            + bow * math.sin(math.pi * s)
            + (first * math.cos(turn) + second * math.sin(turn)) * wide
        )

    turns = spun(sides)
    tones = [bark.varied(rng, 0.07) for _ in range(sides)]
    with t.tinted(grain(way, 0.34, seed)):
        skin(t, [[at(k / n, c) for c in turns] for k in range(n + 1)], lambda k, i: tones[i])
    for s, out in ((0.0, -way), (1.0, way)):
        rim = [at(s, c) for c in turns]
        middle = (
            sum(rim, Vector()) / sides
            + (first * rng.uniform(-1, 1) + second * rng.uniform(-1, 1)) * 0.08 * r
        )
        ring = lambda share: [middle + (p - middle) * share for p in rim]  # noqa: B023
        order = 1 if s else -1
        with t.tinted(patches(0.09, 0.16, seed)):
            skin(t, [rim[::order], ring(0.93)[::order]], bark.shaded(0.72))
            t.face([p for p in ring(0.93)], wood, out)
        with t.fine():
            for share, tone in (
                (0.8, 0.86),
                (0.66, 0.9),
                (0.53, 0.84),
                (0.4, 0.88),
                (0.27, 0.8),
                (0.14, 0.72),
            ):
                outer, inner = ring(share), ring(share - 0.035)
                lift = out * 0.0012
                skin(
                    t,
                    [[p + lift for p in outer][::order], [p + lift for p in inner][::order]],
                    wood.shaded(tone),
                )
            for _ in range(5):
                c = rng.uniform(0, math.tau)
                tip, wing = Vector(at(s, c)), Vector(at(s, c + 0.09))
                p, q = (
                    middle + (tip - middle) * rng.uniform(0.2, 0.5),
                    middle + (tip - middle) * 0.92,
                )
                aside = (wing - tip).normalized() * 0.006
                t.face(
                    [p + out * 0.002, q - aside + out * 0.002, q + aside + out * 0.002],
                    wood.shaded(0.4),
                    out,
                )
    with t.fine():
        for _ in range(int(86 * long * r / 0.29)):
            c, s0 = rng.uniform(0, math.tau), rng.uniform(0.01, 0.94)
            run = rng.uniform(0.16, 0.7) / long
            wide = rng.uniform(0.018, 0.04)
            dark = rng.random() < 0.65
            tone = bark.shaded(rng.uniform(0.46, 0.66) if dark else rng.uniform(1.12, 1.3))
            s1 = min(0.99, s0 + run)
            line = [at(s0, c, 0.003), at((s0 + s1) / 2, c - wide, 0.005), at(s1, c + rng.uniform(-0.03, 0.03), 0.003),
                    at((s0 + s1) / 2, c + wide, 0.005)]  # fmt: skip
            t.face(line, tone, line[1] - foot - way * (line[1] - foot).dot(way))
    for _ in range(stubs):
        c, s = rng.uniform(0, math.tau), rng.uniform(0.12, 0.88)
        root = at(s, c, -0.03)
        out = (
            first * math.cos(c) + second * math.sin(c) + way * rng.uniform(0.1, 0.5)
        ).normalized()
        big = rng.uniform(0.035, 0.06)
        t.turned(
            root,
            root + out,
            [(0, big * 1.5), (0.045, big * 1.1), (0.075, big)],
            bark,
            9,
            caps=False,
        )
        tip = root + out * 0.0755
        _, u, v = frame(out)
        t.face(
            [tip + (u * math.cos(d) + v * math.sin(d)) * big for d in spun(9)],
            wood.shaded(0.92),
            out,
        )
    if marked:
        with t.fine():
            end = at(1.0, 0.0)
            t.lettering(marked, "front", end.x + 0.003, ((foot.y + far.y) / 2, (foot.z + far.z) / 2), 0.7 * r, matte(232, 226, 208),
                        "slab", None, depth=0.001, curves=2)  # fmt: skip


def chained(t: Train, x: float, line: Sequence[tuple[float, float]], r: float = 0.0085) -> None:
    """A chain over a load from one side to the other, through some (y, z)."""
    t.links(
        [(x + 0.012 * (k % 2), y, z) for k, (y, z) in enumerate(line)],
        DARK_IRON,
        0.075,
        r,
        plain=True,
    )


def logs(t: Train, bed: Bed, rng: random.Random) -> None:
    """Trunks with their bark on piled the length of the wagon, their cut ends pale."""
    barks = [
        matte(*c)
        for c in ((124, 87, 57), (100, 74, 52), (138, 101, 69), (112, 85, 63), (90, 68, 50))
    ]
    r, floor = 0.292, bed.z + 0.02
    x0, x1 = bed.span
    k = 0
    for row in range(3):
        many = 3 - row
        for i in range(many):
            y, z = (i - (many - 1) / 2) * 2.06 * r, floor + r * (1.0 + 1.72 * row)
            size = r * rng.uniform(0.9, 1.0)
            shift = rng.uniform(-0.05, 0.05)
            trunk(t, (x0 + 0.06 + shift, y, z), (x1 - 0.06 + shift, y, z), size, barks[(row * 2 + i * 3) % 5], matte(222, 180, 122), rng,
                  2, str(rng.randint(11, 98)) if rng.random() < 0.7 else "")  # fmt: skip
            k += 1
    for y, z in ((-0.33, floor + 0.13), (0.3, floor + 0.13)):
        size = 0.085
        trunk(
            t,
            (x0 + 0.3, y, z - 0.03),
            (x1 - 0.4, y, z - 0.03),
            size,
            barks[3],
            matte(222, 180, 122),
            rng,
            0,
        )
    top = floor + r * 5.4
    for x in (-1.42, 1.42):
        line = [(-1.12, bed.z - 0.06), (-1.0, floor + 0.42), (-0.62, floor + 1.02), (-0.3, top - 0.1), (0, top + 0.03), (0.3, top - 0.1),
                (0.62, floor + 1.02), (1.0, floor + 0.42), (1.12, bed.z - 0.06)]  # fmt: skip
        chained(t, x, line)


def planks(t: Train, bed: Bed, rng: random.Random) -> None:
    """Sawn boards in two stacks with laths between the layers."""
    pine = [matte(*c) for c in ((222, 180, 116), (206, 162, 98), (234, 196, 136), (214, 174, 118))]
    x0, x1 = bed.span
    long = (x1 - x0) / 2
    wide, thick, gap = 0.226, 0.066, 0.024
    rows = int(2 * bed.wide * 0.97 / wide)
    layers = 10
    for s in range(2):
        a, b = x0 + long * s + 0.03, x0 + long * (s + 1) - 0.03
        for k in range(layers):
            z = bed.z + 0.02 + (thick + gap) * k
            for at in (a + 0.22, (a + b) / 2, b - 0.22):
                slab(
                    t,
                    "top",
                    (at - 0.025, at + 0.025),
                    (-0.96, 0.96),
                    (z - gap, z),
                    DARK_WOOD.varied(rng, 0.1),
                    0,
                )
            for j in range(rows):
                y = (j - rows / 2) * wide + 0.004
                nudge = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03))
                tone = rng.choice(pine).varied(rng, 0.09)
                ends = (a + nudge[0], b + nudge[1])
                outer = k == layers - 1 or j in (0, rows - 1)
                if outer:
                    with t.tinted(grain((1, 0, 0), 0.2, rng.uniform(0, 90))):
                        t.box(ends, (y, y + wide - 0.008), (z, z + thick), tone, 0.004)
                    board_grain(
                        t,
                        ends,
                        (y, y + wide - 0.008),
                        (z, z + thick),
                        tone,
                        rng,
                        j == 0,
                        j == rows - 1,
                        k == layers - 1,
                    )
                else:
                    t.box(ends, (y, y + wide - 0.008), (z, z + thick), tone)
                with t.fine():
                    for end, way in ((ends[0], -1), (ends[1], 1)):
                        for m in range(3):
                            c = y + wide * (m + 0.6) / 3.4
                            v = z + thick * rng.uniform(0.2, 0.5)
                            line_on(
                                t,
                                "front",
                                (c - 0.028, c + 0.028),
                                (v, v + 0.006),
                                end + way * 0.0012,
                                way,
                                tone.shaded(0.72),
                            )
        for x in (a + 0.45, b - 0.45):
            z = bed.z + 0.02 + (thick + gap) * layers
            edge, z = rows * wide / 2 + 0.014, z - gap + 0.012
            hang = [(x, -1.0, bed.z - 0.06), (x, -edge - 0.004, z - 0.12), (x, -edge, z - 0.02), (x, -edge + 0.02, z), (x, 0, z + 0.004),
                    (x, edge - 0.02, z), (x, edge, z - 0.02), (x, edge + 0.004, z - 0.12), (x, 1.0, bed.z - 0.06)]  # fmt: skip
            with t.fine():
                cord(t, hang, 0.013)


def board_grain(
    t: Train, x: tuple[float, float], y: tuple[float, float], z: tuple[float, float], tone: Paint, rng: random.Random, right: bool,
    left: bool, top: bool,
) -> None:  # fmt: skip
    """The figure of new sawn wood on a board's outer faces, a knot here and there."""
    long = x[1] - x[0]
    dark = tone.shaded(0.8)
    if top:
        marks(
            t,
            (x[0], y[0], z[1]),
            (long, 0, 0),
            (0, y[1] - y[0], 0),
            7,
            (0.3, 1.1),
            (0.004, 0.012),
            dark,
            rng,
        )
        with t.fine():
            for _ in range(rng.choice((0, 1, 1, 2))):
                u, v, r = (
                    rng.uniform(x[0] + 0.1, x[1] - 0.1),
                    rng.uniform(y[0] + 0.05, y[1] - 0.05),
                    rng.uniform(0.012, 0.022),
                )
                t.face(
                    [
                        (u + 1.4 * r * math.cos(a), v + r * math.sin(a), z[1] + 0.0016)
                        for a in spun(8)
                    ],
                    tone.shaded(0.6),
                    (0, 0, 1),
                )
    if right:
        marks(
            t,
            (x[0], y[0], z[0]),
            (long, 0, 0),
            (0, 0, z[1] - z[0]),
            4,
            (0.3, 1.0),
            (0.003, 0.008),
            dark,
            rng,
        )
    if left:
        marks(
            t,
            (x[1], y[1], z[0]),
            (-long, 0, 0),
            (0, 0, z[1] - z[0]),
            4,
            (0.3, 1.0),
            (0.003, 0.008),
            dark,
            rng,
        )


# What works make


def casks(
    t: Train, bed: Bed, wood: Paint, head: Paint, rng: random.Random, hoop: Paint = HOOP, r: float = 0.46, rows: int = 2,
    brands: Sequence[str] = (), ink: Paint = INK, years: str = "",
) -> None:  # fmt: skip
    """Barrels lying across the wagon in a pyramid, two and two end to end, their branded heads to both sides."""
    for row, k, x, z in pyramid(bed, r, rows):
        for s in (-1, 1):
            y = (0.02, bed.wide * 0.975)
            size = r * rng.uniform(0.97, 1.0)
            tone = wood.shaded(rng.uniform(0.92, 1.06))
            if s > 0:
                cask(t, (x, y[0], z), (x, y[1], z), size, tone, head, rng, hoop, 18)
            else:
                cask(t, (x, -y[0], z), (x, -y[1], z), size, tone, head, rng, hoop, 18)
            if brands:
                with t.fine():
                    at = s * (y[1] - 0.026)
                    side = "left" if s > 0 else "right"
                    words = brands[(row + k) % len(brands)]
                    t.lettering(
                        words,
                        side,
                        at,
                        (x, z + 0.06),
                        0.13,
                        ink,
                        "slab",
                        min(1.24 * r, 0.115 * len(words)),
                        depth=0.0025,
                        curves=2,
                    )
                    if years:
                        t.lettering(
                            years,
                            side,
                            at,
                            (x, z - 0.13),
                            0.075,
                            ink,
                            "slab",
                            None,
                            depth=0.0025,
                            curves=2,
                        )


def standing(
    t: Train,
    at: Sequence[float],
    r: float,
    high: float,
    wood: Paint,
    head: Paint,
    rng: random.Random,
    hoop: Paint = HOOP,
    **more: object,
) -> None:
    """A barrel on its end."""
    x, y, z = at
    cask(t, (x, y, z), (x, y, z + high), r, wood, head, rng, hoop, bung=False, **more)


def beer(t: Train, bed: Bed, rng: random.Random) -> None:
    """Barrels of amber wood hooped in brass, and smaller ones with pale heads on their ends in front."""
    amber, brass = matte(206, 136, 56), Paint((222, 188, 106), "iron")
    low = bed.up(-0.12)
    under(t, bed.part(0, 0.62), amber.shaded(0.4), 0.2)
    casks(
        t,
        low.part(0.0, 0.62),
        amber,
        matte(238, 190, 104),
        rng,
        brass,
        0.46,
        2,
        ("XXX", "PALE", "BURTON"),
        INK,
        "1856",
    )
    under(t, bed.part(0.62, 1.0), amber.shaded(0.4), 0.2)
    for _, _, x, y in bed.part(0.635, 1.0).spots(0.86, 0.9, 2):
        standing(
            t,
            (x, y, bed.z - 0.1),
            0.425,
            0.76,
            amber.shaded(rng.uniform(0.95, 1.06)),
            matte(244, 230, 198),
            rng,
            brass,
        )


def churn(
    t: Train,
    at: Sequence[float],
    r: float,
    high: float,
    tin: Paint,
    band: Paint,
    rng: random.Random,
    words: str = "",
) -> None:
    """A railway milk churn: a tall cone of tinned steel with a hooped foot, a wide collar and a mushroom lid."""
    x, y, z = at
    h = high
    profile = [(0, 0.99 * r), (0.05 * h, 0.99 * r), (0.055 * h, 0.955 * r), (0.35 * h, 0.87 * r), (0.45 * h, 0.84 * r),
               (0.66 * h, 0.78 * r), (0.75 * h, 0.58 * r), (0.8 * h, 0.52 * r), (0.86 * h, 0.52 * r), (0.9 * h, 0.7 * r),
               (0.915 * h, 0.72 * r), (0.93 * h, 0.66 * r), (0.95 * h, 0.4 * r), (0.955 * h, 0.12 * r), (0.985 * h, 0.12 * r),
               (h, 0.17 * r), (1.02 * h, 0.1 * r)]  # fmt: skip
    dull = tin.shaded(0.88)
    paints = [
        dull,
        dull,
        tin,
        band,
        tin,
        tin.shaded(1.04),
        dull,
        tin,
        dull,
        tin,
        tin,
        tin.shaded(1.05),
        dull,
        dull,
        dull,
        dull,
    ]
    turn = rng.uniform(0, 6)
    with t.tinted(patches(0.14, 0.1, rng.uniform(0, 50))):
        lathe(t, at, profile, paints, 16, top=dull, turn=turn)
    with t.fine():
        for s in (0.23, 0.68):
            near = 0.9 * r if s < 0.5 else 0.77 * r
            lathe(
                t,
                (x, y, z + s * h),
                [(0, near), (0.004, near + 0.008), (0.022, near + 0.007), (0.026, near - 0.004)],
                dull.shaded(0.86),
                16,
            )
        for a in (turn + 0.4, turn + 0.4 + math.pi):
            c, s = math.cos(a), math.sin(a)
            loop = [(0.73, 0.62), (0.76, 0.86), (0.7, 0.96), (0.6, 0.94), (0.565, 0.81)]
            cord(
                t,
                [(x + f * r * c, y + f * r * s, z + v * h) for v, f in loop],
                0.012,
                dull.shaded(0.8),
                5,
            )
        a = turn + 0.4 + math.pi / 2
        c, s = math.cos(a), math.sin(a)
        for v in (0.875, 0.8):
            p = Vector(
                (
                    x + (0.71 if v > 0.85 else 0.55) * r * c,
                    y + (0.71 if v > 0.85 else 0.55) * r * s,
                    z + v * h,
                )
            )
            t.turned(
                p - Vector((c, s, 0)) * 0.01,
                p + Vector((c, s, 0)),
                [(0, 0.016), (0.02, 0.013)],
                BRASS,
                6,
            )
    if words:
        stencil(
            t,
            words,
            at,
            lambda _, v: profile_at(profile, v),
            math.pi / 2 if y > 0 else -math.pi / 2,
            0.56 * h,
            0.06,
            matte(48, 66, 96),
            0.34,
        )


def milk(t: Train, bed: Bed, rng: random.Random) -> None:
    """Tall churns of tinned steel with lids on, banded in blue."""
    tin, blue = Paint((224, 228, 228), "iron"), Paint((92, 140, 198), "paint")
    under(t, bed, matte(70, 72, 76), 0.3)
    for _, j, x, y in bed.spots(0.605, 0.6, 3):
        churn(t, (x + rng.uniform(-0.012, 0.012), y, bed.z - 0.2), 0.29, 0.98, tin.shaded(rng.uniform(0.95, 1.04)), blue, rng,
              "DAIRY" if j != 1 else "")  # fmt: skip


def bricks(t: Train, bed: Bed, rng: random.Random) -> None:
    """Bricks stacked in courses, each a red of its own, dark in the joints."""
    reds = [
        matte(*c)
        for c in ((206, 92, 66), (186, 76, 56), (218, 110, 80), (170, 70, 54), (194, 98, 76))
    ]
    joint = matte(112, 58, 46)
    long, deep, high = 0.232, 0.112, 0.078
    stacks, courses = 4, 13
    base = bed.z - 0.1
    for s in range(stacks):
        on = bed.part(s / stacks, (s + 1) / stacks)
        nx = int((2 * on.half - 0.04) / long)
        ny = int(2 * bed.wide * 0.98 / long)
        half_x, half_y = nx * long / 2, ny * long / 2
        layers = courses - (0, 2, 0, 1)[s]
        core = 0.006
        with t.tinted(patches(0.3, 0.12, s)):
            for k in range(layers):
                tone = joint.towards(reds[k % 5], 0.72)
                t.box(
                    (on.x - half_x + core, on.x + half_x - core),
                    (-half_y + core, half_y - core),
                    (base + high * k, base + high * (k + 1)),
                    tone,
                )
        with t.fine():
            z1 = base + high * layers
            line_on(
                t,
                "side",
                (on.x - half_x, on.x + half_x),
                (base, z1),
                -half_y + core - 0.001,
                -1,
                joint.shaded(0.62),
            )
            line_on(
                t,
                "side",
                (on.x - half_x, on.x + half_x),
                (base, z1),
                half_y - core + 0.001,
                1,
                joint.shaded(0.62),
            )
            line_on(
                t,
                "front",
                (-half_y, half_y),
                (base, z1),
                on.x - half_x + core - 0.001,
                -1,
                joint.shaded(0.62),
            )
            line_on(
                t,
                "front",
                (-half_y, half_y),
                (base, z1),
                on.x + half_x - core + 0.001,
                1,
                joint.shaded(0.62),
            )
            line_on(
                t,
                "top",
                (on.x - half_x, on.x + half_x),
                (-half_y, half_y),
                z1 + 0.001,
                1,
                joint.shaded(0.62),
            )
            for k in range(layers):
                z = (base + high * k + 0.003, base + high * (k + 1) - 0.002)
                headers = k % 2 == 1
                for a, b in coursed(on.x - half_x, on.x + half_x, long, headers):
                    for y, way in ((-half_y, -1), (half_y, 1)):
                        lie(
                            t,
                            "side",
                            (a, b),
                            z,
                            y + way * rng.uniform(-0.003, 0.006),
                            way,
                            0.0,
                            rng.choice(reds).varied(rng, 0.12),
                        )
                for a, b in coursed(-half_y, half_y, long, not headers):
                    for x, way in ((on.x - half_x, -1), (on.x + half_x, 1)):
                        lie(
                            t,
                            "front",
                            (a, b),
                            z,
                            x + way * rng.uniform(-0.003, 0.006),
                            way,
                            0.0,
                            rng.choice(reds).varied(rng, 0.12),
                        )
            for i in range(nx):
                for j in range(2 * ny):
                    a, b = on.x - half_x + long * i, -half_y + long / 2 * j
                    lift = rng.uniform(0.001, 0.007)
                    lie(
                        t,
                        "top",
                        (a + 0.002, a + long - 0.003),
                        (b + 0.002, b + long / 2 - 0.002),
                        z1 + lift,
                        1,
                        0.012,
                        rng.choice(reds).varied(rng, 0.13),
                    )
            for _ in range(5):
                x, y = on.x + rng.uniform(-0.8, 0.8) * half_x, rng.uniform(-0.8, 0.8) * half_y
                a = rng.uniform(0, 3)
                with t.moved(x, y, z1 + 0.006, math.degrees(a)):
                    t.box(
                        (-long / 2, long / 2),
                        (-deep / 2, deep / 2),
                        (0, high * 0.9),
                        rng.choice(reds).varied(rng, 0.12),
                        0.003,
                    )


def coursed(start: float, end: float, long: float, headers: bool) -> list[tuple[float, float]]:
    """Where the bricks of a course begin and end: whole ones end to end, or the ends of those lying across, a quarter of a
    brick along so that no joint stands over another."""
    if not headers:
        return [(a + 0.0025, a + long - 0.0025) for a in even_run(start, end, long)[:-1]]
    cuts = [start, *[a + long / 4 for a in even_run(start, end, long / 2)[:-1]], end]
    return [(a + 0.0025, b - 0.0025) for a, b in pairwise(cuts)]


def lie(
    t: Train,
    plane: str,
    u: tuple[float, float],
    v: tuple[float, float],
    w: float,
    way: int,
    deep: float,
    paint: Paint,
) -> None:
    """The outer face of a brick or a tile with its edges, let into what it is laid in, or with no edges if it goes no way in."""
    if not deep:
        line_on(t, plane, u, v, w, way, paint)
        return
    c = 0.003
    face = [(u[0] + c, v[0] + c), (u[1] - c, v[0] + c), (u[1] - c, v[1] - c), (u[0] + c, v[1] - c)]
    edge = [(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])]
    if plane == "side":
        at, out = (lambda p, d: Vector((p[0], w - way * d, p[1]))), Vector((0, way, 0))
    elif plane == "front":
        at, out = (lambda p, d: Vector((w - way * d, p[0], p[1]))), Vector((way, 0, 0))
    else:
        at, out = (lambda p, d: Vector((p[0], p[1], w - way * d))), Vector((0, 0, way))
    t.face([at(p, 0) for p in face], paint, out)
    middle = at(((u[0] + u[1]) / 2, (v[0] + v[1]) / 2), deep)
    for k in range(4):
        j = (k + 1) % 4
        corners = [at(face[k], 0), at(face[j], 0), at(edge[j], deep), at(edge[k], deep)]
        t.face(corners, paint.shaded(0.9), sum(corners, Vector()) / 4 - middle)


def goods(t: Train, bed: Bed, rng: random.Random) -> None:
    """Blue packing cases braced with battens, big and small, the last of them under a sheet."""
    blue, pale = matte(80, 114, 196), matte(150, 174, 226)
    under(t, bed, matte(52, 54, 60), 0.2)
    sizes = ((0.3, 0.55, -1.0, 1.0, 0.0, 0.8, "LEEDS"), (0.56, 0.78, -1.0, -0.02, 0.0, 0.5, "FRAGILE"),
             (0.56, 0.78, 0.02, 1.0, 0.0, 0.62, "HULL"), (0.79, 1.0, -1.0, 1.0, 0.0, 0.53, "GOODS"),
             (0.585, 0.76, -0.88, -0.14, 0.5, 0.92, "TOOLS"), (0.83, 0.965, -0.5, 0.5, 0.53, 0.87, "GLASS"))  # fmt: skip
    base = bed.z - 0.06
    for k, (a, b, c, d, z0, z1, words) in enumerate(sizes):
        x = bed.part(a, b).span
        y = (c * bed.wide * 0.97, d * bed.wide * 0.97)
        wood = k == 4
        paint = matte(178, 134, 84) if wood else blue.shaded(rng.uniform(0.92, 1.1))
        case(t, (x[0] + 0.012, x[1] - 0.012), y, (base + z0, base + z1), paint, rng, None if wood else pale,
             words=words, ink=INK if wood else matte(238, 236, 226))  # fmt: skip
    first = bed.part(0.0, 0.3)
    x0, x1 = first.span
    heap = lambda x, y: (
        base
        + 0.8
        - 0.22 * max(0.0, (first.x - 0.1 - x) / first.half) ** 2
        - 0.16 * abs(y / bed.wide) ** 3
    )
    t.box((x0 + 0.05, x1 - 0.06), (-0.94, 0.94), (base, base + 0.5), matte(60, 66, 62))
    sheet_over(t, (x0 + 0.03, x1 - 0.05), heap, bed.wide * 0.94, 0.5, matte(78, 90, 82), rng, 2)


LOADS: dict[str, Load] = {
    "wheat": wheat,
    "coal": coal,
    "iron": iron,
    "logs": logs,
    "planks": planks,
    "beer": beer,
    "milk": milk,
    "bricks": bricks,
    "goods": goods,
}
