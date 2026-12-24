"""What carries the goods wagons from the 1870s on, one generation after another: frames of timber and of steel, wheels,
springs and bogies, buffers, couplings and brakes, and what is painted on a wagon's sides: the name of its goods, a picture of
them and the small print. `car_bodies` builds on it.

A wagon's sides look alike from either of them, so what stands left of the door as one looks at it does so on both.
"""

from __future__ import annotations

import math
import random
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import pairwise

from engine_parts import jumper
from mathutils import Vector
from train_kit import (
    FACES,
    PLANES,
    STEEL,
    Paint,
    Train,
    _glyphs,
    arc,
    circle,
    flaking,
    grain,
    patches,
    ribbon,
    rounded,
)

BLACK = Paint((47, 44, 43), "matte")
SOOTY = Paint((36, 34, 34), "matte")
IRONWORK = Paint((66, 62, 60), "iron")
RUSTY = Paint((104, 74, 56), "iron")
CAST = Paint((78, 70, 64), "iron")
WHEEL = Paint((84, 72, 62), "iron")
TREAD = Paint((150, 146, 142), "iron")
BARE_WOOD = Paint((150, 136, 116), "matte")
CHALK = Paint((226, 222, 208), "matte")
CREAM = Paint((236, 226, 200), "matte")
RUBBER = Paint((30, 30, 31), "matte")
LEAD = Paint((132, 132, 130), "matte")
"""The grey of a roof painted with lead."""


@dataclass(frozen=True)
class Era:
    """What a generation's wagons measure, in metres: half their length without buffers and half their width, the floor, the
    wheels, where the axles or the middles of the bogies are, how far the buffers reach, the sills' foot and top, how high the
    sides of a van stand and its roof rises over them."""

    n: int
    half: float
    wide: float
    floor: float
    r: float
    axles: tuple[float, float]
    reach: float
    sill: tuple[float, float]
    eaves: float
    rise: float
    bogies: bool = False
    spokes: int = 0
    timber: bool = False
    couple: tuple[float, float] = (0.875, 1.055)
    """How far out and how high the buffers are."""
    dumb: bool = False
    """Whether the buffers are plain blocks of timber, as they were before springs."""

    @property
    def whole(self) -> float:
        return 2 * (self.half + self.reach)


ERAS = {
    1: Era(3, 2.285, 1.02, 1.04, 0.43, (-1.08, 1.08), 0.3, (0.78, 1.0), 2.42, 0.3, spokes=8, timber=True, couple=(0.8, 0.89), dumb=True),
    2: Era(3, 2.485, 1.13, 1.14, 0.46, (-1.32, 1.32), 0.53, (0.86, 1.1), 2.72, 0.36, spokes=8, timber=True, couple=(0.86, 0.99)),
    3: Era(3, 2.885, 1.225, 1.2, 0.47, (-1.5, 1.5), 0.58, (0.9, 1.16), 3.0, 0.4, spokes=8, timber=True),
    4: Era(4, 3.29, 1.3, 1.22, 0.49, (-1.85, 1.85), 0.6, (0.94, 1.18), 3.12, 0.44, spokes=9),
    5: Era(5, 3.99, 1.36, 1.235, 0.5, (-2.4, 2.4), 0.62, (0.95, 1.19), 3.24, 0.5),
    6: Era(6, 5.43, 1.4, 1.235, 0.46, (-3.55, 3.55), 0.62, (0.92, 1.2), 3.36, 0.5, bogies=True),
    7: Era(7, 6.445, 1.45, 1.235, 0.46, (-4.5, 4.5), 0.62, (0.9, 1.2), 3.45, 0.55, bogies=True),
}  # fmt: skip
"""Over the buffers they are 5.17, 6.03, 6.93, 7.78, 9.22, 12.10 and 14.13 metres long: a car of each generation as the game counts it, and
what real wagons of their years were."""


# What is painted on a side ---------------------------------------------------------------------


@contextmanager
def on_side(t: Train, s: int) -> Iterator[None]:
    """What is drawn in here for the left side, seen as it is there, stands on side `s`, turned round with the wagon."""
    start = len(t.faces)
    yield
    if s < 0:
        t.faces[start:] = [
            ([Vector((-p.x, -p.y, p.z)) for p in points], paint, fine)
            for points, paint, fine in t.faces[start:]
        ]


SIDES = (("right", -1), ("left", 1))


def width_of(words: str, font: str, height: float, bold: float = 0.0) -> float:
    _, low, high, cap = _glyphs(words, font, bold, 2)
    return (high - low) * height / cap


def written(
    t: Train,
    words: str,
    at: float,
    x: float,
    z: float,
    height: float,
    ink: Paint,
    font: str = "block",
    length: float | None = None,
    shade: Paint | None = None,
    bold: float = 0.0,
    fine: bool = False,
    align: int = 0,
    most: float | None = None,
    curves: int = 3,
    depth: float = 0.004,
) -> None:
    """Words on both sides, `at` metres out, about the place x as one looks at the side, or beginning (`align` 1) or ending (-1)
    there, squeezed to be no longer than `most`."""
    if most and (length or width_of(words, font, height, bold)) > most:
        length = most
    if align:
        x += align * (length or width_of(words, font, height, bold)) / 2
    start = len(t.faces)
    for side, way in SIDES:
        reading = 1 if way < 0 else -1
        t.lettering(words, side, way * at, (reading * x, z), height, ink, font, length, shade, depth, bold=bold, curves=curves)  # fmt: skip
    if fine:
        t.faces[start:] = [(points, paint, True) for points, paint, _ in t.faces[start:]]


def small_print(
    t: Train,
    lines: Sequence[str],
    at: float,
    x: float,
    z: float,
    tall: float,
    ink: Paint = CHALK,
    font: str = "narrow",
) -> None:
    """Lines of print, the first at z and each under the last, seen close to."""
    for k, words in enumerate(lines):
        if words:
            written(t, words, at, x, z - 1.55 * tall * k, tall, ink, font, fine=True, align=1, curves=1)  # fmt: skip


def patch(
    t: Train,
    at: float,
    x: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    proud: float = 0.003,
    corner: float = 0.0,
) -> None:
    """An oblong of paint on both sides, x as one looks at the side."""
    outline = [(x[0], z[0]), (x[1], z[0]), (x[1], z[1]), (x[0], z[1])]
    if corner:
        outline = rounded(outline, corner, 4)
    for side, way in SIDES:
        plane, _ = FACES[side]
        points = [PLANES[plane](u if way < 0 else -u, v, way * (at + proud)) for u, v in outline]
        t.face(points, paint, (0, way, 0))


def medal(
    t: Train,
    good: str,
    at: float,
    x: float,
    z: float,
    r: float,
    rim: Paint,
    proud: float = 0.012,
    wide: float = 0.09,
    n: int = 36,
) -> None:
    """The picture of a good on a round board with a painted rim, on both sides."""
    inner = r * (1 - wide)
    for side, way in SIDES:
        plane, _ = FACES[side]
        u = x if way < 0 else -x
        ring, disc = circle(u, z, r, n), circle(u, z, inner, n)
        for i in range(n):
            j = (i + 1) % n
            corners = [
                PLANES[plane](*p, way * (at + proud)) for p in (ring[i], ring[j], disc[j], disc[i])
            ]
            t.face(corners, rim, (0, way, 0))
            if proud > 0.006:
                foot = [PLANES[plane](*p, way * at) for p in (ring[i], ring[j])]
                out = Vector((ring[i][0] + ring[j][0] - 2 * u, 0, ring[i][1] + ring[j][1] - 2 * z))
                t.face([foot[0], foot[1], corners[1], corners[0]], rim.shaded(0.8), out)
        t.picture(
            good, side, disc, way * (at + proud), (u - inner, u + inner, z - inner, z + inner)
        )


def sign_board(
    t: Train,
    at: float,
    x: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    rim: Paint | None = None,
    proud: float = 0.02,
    line: float = 0.03,
) -> None:
    """A painted board screwed to both sides, with a line round it."""
    for s in (-1, 1):
        t.box(
            tuple(sorted(-s * u for u in x)),
            tuple(sorted((s * at, s * (at + proud)))),
            z,
            paint,
            0.006,
        )
    if rim:
        i = line
        for (x0, x1), (z0, z1) in (
            ((x[0] + i, x[1] - i), (z[0] + i, z[0] + 1.6 * i)), ((x[0] + i, x[1] - i), (z[1] - 1.6 * i, z[1] - i)),
            ((x[0] + i, x[0] + 1.6 * i), (z[0] + 1.6 * i, z[1] - 1.6 * i)), ((x[1] - 1.6 * i, x[1] - i), (z[0] + 1.6 * i, z[1] - 1.6 * i)),
        ):  # fmt: skip
            patch(t, at + proud, (x0, x1), (z0, z1), rim, 0.0035)


# Wood and sheets -------------------------------------------------------------------------------


def planks(
    t: Train,
    name: str,
    at: float,
    u: tuple[float, float],
    v: tuple[float, float],
    n: int,
    paint: Paint,
    seed: int = 1,
    upright: bool = False,
    step: float = 0.6,
    spread: float = 0.06,
    groove: float = 0.008,
    share: float = 0.2,
    strength: float = 0.16,
) -> None:
    """A wall of n boards in a face's plane, each a little off its neighbours' colour, their paint worn off along the grain.
    From afar it is one wall in the same colours."""
    rng = random.Random(seed)
    plane, way = FACES[name]
    place = PLANES[plane]
    out = place(0, 0, way) - place(0, 0, 0)
    along, across = (v, u) if upright else (u, v)
    run = place(0, 1, 0) if upright else place(1, 0, 0)
    pieces = max(1, round((along[1] - along[0]) / step))
    cuts = [along[0] + (along[1] - along[0]) * i / pieces for i in range(pieces + 1)]
    flat = lambda a, b, w: place(b, a, w) if upright else place(a, b, w)
    for k in range(n):
        low = across[0] + (across[1] - across[0]) * k / n
        high = across[0] + (across[1] - across[0]) * (k + 1) / n
        board = paint.varied(rng, spread)
        for a, b in pairwise(cuts[:: max(1, pieces // 3)] if pieces > 5 else (cuts[0], cuts[-1])):
            t.face([flat(a, low, at - way * groove), flat(b, low, at - way * groove), flat(b, high, at - way * groove), flat(a, high, at - way * groove)], board.shaded(0.97), out)  # fmt: skip
        with t.fine():
            with (
                t.tinted(grain(run, strength, seed + 3.7 * k)),
                t.worn(BARE_WOOD, lambda p, k=k: 0.4 * flaking(run, share, seed + 1.3 * k)(p)),
            ):
                for a, b in pairwise(cuts):
                    t.face([flat(a, low + groove, at), flat(b, low + groove, at), flat(b, high - groove, at), flat(a, high - groove, at)], board, out)  # fmt: skip
            for edge, inner in ((low, low + groove), (high, high - groove)):
                t.face([flat(cuts[0], edge, at - way * 0.9 * groove), flat(cuts[-1], edge, at - way * 0.9 * groove), flat(cuts[-1], inner, at), flat(cuts[0], inner, at)], board.shaded(0.42), out)  # fmt: skip
    if pieces > 5 and (len(cuts) - 1) % max(1, pieces // 3):
        last = cuts[:: max(1, pieces // 3)][-1]
        rng = random.Random(seed)
        for k in range(n):
            low = across[0] + (across[1] - across[0]) * k / n
            high = across[0] + (across[1] - across[0]) * (k + 1) / n
            board = paint.varied(rng, spread)
            t.face([flat(last, low, at - way * groove), flat(cuts[-1], low, at - way * groove), flat(cuts[-1], high, at - way * groove), flat(last, high, at - way * groove)], board.shaded(0.97), out)  # fmt: skip


def plate(
    t: Train,
    name: str,
    at: float,
    u: tuple[float, float],
    v: tuple[float, float],
    paint: Paint,
    seed: float = 1.0,
    step: float = 0.45,
    strength: float = 0.12,
    rust: float = 0.18,
    holes: Sequence[tuple[float, float, float, float]] = (),
) -> None:
    """A painted steel sheet in a face's plane, a little uneven in its colour, rust coming through it in runs down from its top."""
    with (
        t.tinted(patches(0.5, strength, seed)),
        t.worn(RUSTY, lambda p: 0.5 * flaking((0, 0, 1), rust, seed, 7.0)(p)),
    ):
        t.wall(name, at, u, v, paint, holes, (step, step))


def bead(t: Train, points: Sequence[Sequence[float]], r: float, paint: Paint) -> None:
    """A thin rail bent through some points: a grab iron, a rope, a rod."""
    t.pipe(points, r, paint, 6, 0.05)


def grab(
    t: Train, a: Sequence[float], b: Sequence[float], out: Sequence[float], paint: Paint, r: float = 0.011, reach: float = 0.06
) -> None:  # fmt: skip
    """A grab iron between two feet on a wall, standing `reach` out of it."""
    p, q, o = Vector(a), Vector(b), Vector(out) * reach
    with t.fine():
        t.pipe([p, p + o, q + o, q], r, paint, 6, 0.03)


# What a wagon rolls on -------------------------------------------------------------------------


def disc_wheels(
    t: Train, x: float, r: float, paint: Paint = WHEEL, sides: int = 30, y: float = 0.68
) -> None:
    """A pair of rolled wheels with plain discs on their axle."""
    for s in (-1, 1):
        back, out = (x, s * y, r), (x, s * (y + 1), r)
        rim = [(0.02, r - 0.06), (0.0, r - 0.055), (0.0, r + 0.012), (0.008, r + 0.028), (0.022, r + 0.028), (0.036, r + 0.002), (0.125, r - 0.008), (0.135, r - 0.014)]  # fmt: skip
        t.turned(back, out, rim, TREAD, sides, caps=False)
        face = [(0.135, r - 0.014), (0.135, r - 0.055), (0.112, r - 0.065), (0.07, 0.15), (0.095, 0.11), (0.15, 0.1), (0.155, 0.0)]  # fmt: skip
        t.turned(back, out, face, paint, sides, caps=False)
        t.turned(back, out, [(0.0, 0.0), (-0.01, 0.1), (0.045, 0.13), (0.06, r - 0.06)], paint.shaded(0.7), sides, caps=False)  # fmt: skip
    t.tube((x, -y, r), (x, y, r), 0.075, paint.shaded(0.7), 12)


def laminated(
    t: Train,
    x: float,
    y: tuple[float, float],
    low: float,
    reach: float,
    camber: float = 0.07,
    deep: float = 0.085,
    leaves: int = 7,
    paint: Paint = IRONWORK,
) -> None:
    """A leaf spring on the left side lying on its buckle at a height `low`, its ends up."""
    n = 10
    line = [reach * (2 * i / n - 1) for i in range(n + 1)]
    top = lambda u: low + deep + camber * (u / reach) ** 2
    foot = lambda u: top(u) - deep * max(0.16, 1 - 0.98 * abs(u) / reach)
    outline = [(x + u, foot(u)) for u in line] + [(x + u, top(u)) for u in reversed(line)]
    t.sheet("side", outline, y, paint)
    with t.fine():
        for k in range(1, leaves):
            share = k / leaves
            ends = reach * (1 - share * 0.98)
            for a, b in pairwise([ends * (2 * i / 6 - 1) for i in range(7)] if ends > 0.12 else []):
                za, zb = top(a) - deep * share, top(b) - deep * share
                t.face([(x + a, y[1] + 0.003, za), (x + b, y[1] + 0.003, zb), (x + b, y[1] + 0.003, zb + 0.004), (x + a, y[1] + 0.003, za + 0.004)], SOOTY, (0, 1, 0))  # fmt: skip
    t.box((x - 0.05, x + 0.05), (y[0] - 0.01, y[1] + 0.012), (low - 0.012, low + deep + 0.012), paint.shaded(0.9), 0.005)  # fmt: skip


def guards(t: Train, e: Era, x: float, paint: Paint = BLACK) -> None:
    """The axle guards of a wheel at x on the left side: horns that hold the axle's box, stays up to the sill, the box itself with
    its spring and the shoes that press on that."""
    y, top, foot = 0.905, e.sill[0] + 0.1, e.r - 0.21
    for w in (-1, 1):
        t.box((x + w * 0.165 - 0.035, x + w * 0.165 + 0.035), (y, y + 0.014), (foot, top), paint)
        leg = ribbon([(x + w * 0.17, foot + 0.05), (x + w * 0.52, top)], [0.07, 0.07])
        t.sheet("side", leg, (y, y + 0.014), paint)
    t.box((x - 0.2, x + 0.2), (y - 0.002, y + 0.018), (foot - 0.03, foot + 0.018), paint)
    t.box((x - 0.54, x + 0.54), (y, y + 0.014), (e.sill[0], top), paint)
    with t.fine():
        t.bolts([(x + u, y + 0.014, e.sill[0] + 0.05) for u in (-0.48, -0.3, 0.3, 0.48)], (0, 1, 0), IRONWORK, 0.017)  # fmt: skip
    z = e.r
    t.box((x - 0.115, x + 0.115), (y + 0.02, 1.075), (z - 0.13, z + 0.12), CAST, 0.014)
    if e.timber:
        t.sheet("front", [(1.02, z + 0.12), (1.1, z + 0.02), (1.1, z - 0.1), (1.02, z - 0.1)], (x - 0.09, x + 0.09), CAST.shaded(1.12))  # fmt: skip
    else:
        t.turned((x, 1.07, z), (x, 2, z), [(0.0, 0.098), (0.03, 0.094), (0.042, 0.06), (0.044, 0.0)], CAST.shaded(1.1), 16, caps=False)  # fmt: skip
        with t.fine():
            t.bolts([(x + 0.078 * math.cos(a), 1.098, z + 0.078 * math.sin(a)) for a in (0.5, 2.6, 4.71)], (0, 1, 0), IRONWORK, 0.012)  # fmt: skip
    reach = 0.5 if e.n < 5 else 0.6
    laminated(t, x, (0.955, 1.035), z + 0.13, reach, 0.075, paint=IRONWORK)
    for w in (-1, 1):
        u, high = x + w * (reach - 0.03), z + 0.13 + 0.085 + 0.075
        t.box((u - 0.05, u + 0.05), (0.945, 1.045), (high - 0.004, max(high + 0.03, e.sill[0] + 0.03)), paint, 0.004)  # fmt: skip
        if e.n >= 5:
            with t.fine():
                t.pipe([(u + w * 0.03, 1.05, high + 0.05), (u + w * 0.06, 1.05, high - 0.06), (u - w * 0.02, 1.05, high - 0.07)], 0.014, IRONWORK, 6, 0.02)  # fmt: skip


def shoes(t: Train, e: Era, x: float, ways: Sequence[int], paint: Paint = IRONWORK) -> None:
    """Cast brake blocks against a wheel's tread on the left side, on their hangers."""
    for w in ways:
        a = [math.radians(d) for d in (-34, -12, 10, 32)]
        near, far = e.r + 0.006, e.r + 0.065
        outline = [(x + w * near * math.cos(v), e.r + near * math.sin(v)) for v in a]
        outline += [(x + w * far * math.cos(v), e.r + far * math.sin(v)) for v in reversed(a)]
        t.sheet("side", outline, (0.7, 0.8), RUSTY)
        t.sheet("side", ribbon([(x + w * (e.r + 0.05), e.r - 0.02), (x + w * (e.r + 0.02), e.sill[0] + 0.06)], [0.05, 0.05]), (0.735, 0.765), paint)  # fmt: skip


def hand_lever(t: Train, e: Era, paint: Paint = BLACK, white: Paint | None = None) -> None:
    """The long brake lever on the left side, pinned under the middle and lying in its guard near the right end as one looks at it."""
    y, zs = 1.055, e.sill[0]
    far = -e.half + 0.42
    t.sheet("side", [(-0.16, zs + 0.05), (0.16, zs + 0.05), (0.04, 0.5), (-0.04, 0.5)], (0.94, 0.955), paint)  # fmt: skip
    t.sheet("side", ribbon([(0.14, 0.52), (-0.5, 0.6), (-1.1, 0.72), (far, 0.79)], [0.055, 0.06, 0.05, 0.045]), (y, y + 0.02), paint)  # fmt: skip
    t.box((far - 0.09, far + 0.12), (y - 0.004, y + 0.024), (0.768, 0.812), white or paint)
    for x in (far + 0.3, far + 0.36):
        t.box((x - 0.014, x + 0.014), (y + 0.004, y + 0.034), (0.42, zs + 0.12), paint)
    t.tube((0, -0.94, 0.54), (0, 1.06, 0.54), 0.03, paint, 10)
    for w in (-1, 1):
        with t.fine():
            t.tube((w * 0.06, 0.72, 0.54 + w * 0.05), (e.axles[(w + 1) // 2] - w * (e.r + 0.05), 0.72, e.r - 0.02), 0.016, paint, 6)  # fmt: skip


def buffer(
    t: Train, x: float, way: int, e: Era, stock: Paint, head: Paint = STEEL, ribbed: bool = False
) -> None:
    """A sprung buffer on the left side on an end whose face stands at x: the older ones in ribbed cast guides, the later in
    sleeves of steel tube."""
    y, z = e.couple
    reach, sides = e.reach, 20
    if e.dumb:
        block = tuple(sorted((x, x + way * reach)))
        t.timber(block, (y - 0.11, y + 0.11), (z - 0.13, z + 0.13), stock, 0.014, 0.2, 4.0 + way, 0.15)  # fmt: skip
        for u in (0.07, reach - 0.05):
            t.box(tuple(sorted((x + way * u, x + way * (u + 0.035)))), (y - 0.117, y + 0.117), (z - 0.137, z + 0.137), IRONWORK, 0.004)  # fmt: skip
        return
    a, b = (x, y, z), (x + way, y, z)
    t.box(tuple(sorted((x, x + way * 0.025))), (y - 0.18, y + 0.18), (z - 0.18, z + 0.18), stock, 0.006)  # fmt: skip
    if e.n < 5:
        line = [(0.02, 0.14), (0.05, 0.115), (0.55 * reach, 0.095), (0.58 * reach, 0.11), (0.64 * reach, 0.11), (0.64 * reach, 0.05)]  # fmt: skip
        ram = 0.045
    else:
        line = [(0.02, 0.1), (0.3 * reach, 0.1), (0.3 * reach, 0.125), (0.8 * reach, 0.125), (0.8 * reach, 0.06)]  # fmt: skip
        ram = 0.06
    t.turned(a, b, line, stock, sides, caps=False)
    if ribbed:
        for k in range(4):
            turn = math.radians(45 + 90 * k)
            c, s = math.cos(turn), math.sin(turn)
            t.face([(x + way * 0.03, y + 0.17 * c, z + 0.17 * s), (x + way * 0.5 * reach, y + 0.1 * c, z + 0.1 * s), (x + way * 0.03, y + 0.1 * c, z + 0.1 * s)], stock, (0, -s, c))  # fmt: skip
    r = 0.165 if e.n < 4 else 0.185 if e.n < 5 else 0.225
    face = [(0.6 * reach, ram), (reach - 0.06, ram), (reach - 0.035, r * 0.8), (reach - 0.03, r), (reach - 0.008, r), (reach, 0.93 * r)]  # fmt: skip
    t.turned(a, b, face, stock if e.n >= 5 else head, 24, caps=False)
    t.turned(a, b, [(reach, 0.93 * r), (reach + 0.008, 0.5 * r), (reach + 0.01, 0.0)], head.shaded(0.8), 24, caps=False)  # fmt: skip
    with t.fine():
        t.bolts([(x + way * 0.025, y + c * 0.145, z + s * 0.145) for c in (-1, 1) for s in (-1, 1)], (way, 0, 0), IRONWORK, 0.018)  # fmt: skip


def coupling(t: Train, x: float, way: int, e: Era, paint: Paint = IRONWORK) -> None:
    """A drawhook out of an end at x and, hanging from it, three links or, from the 1900s on, a screw between two shackles; an
    air hose beside it from the 1930s."""
    z = e.couple[1]
    t.box(tuple(sorted((x, x + way * 0.03))), (-0.17, 0.17), (z - 0.1, z + 0.1), paint, 0.005)
    hook = ribbon([(0.0, 0.0), (0.17, 0.0), (0.27, -0.015), (0.31, 0.05), (0.265, 0.115)], [0.075, 0.07, 0.08, 0.06, 0.035])  # fmt: skip
    t.sheet("side", [(x + way * u, z + v) for u, v in hook], (-0.024, 0.024), paint)
    at = x + way * 0.215
    with t.fine():
        if e.n < 5:
            link = lambda c, tall, wide, r: [(at + way * 0.03, c[0] - wide, c[1]), (at + way * 0.03, c[0] - wide, c[1] - tall), (at + way * 0.03, c[0] + wide, c[1] - tall), (at + way * 0.03, c[0] + wide, c[1])]  # fmt: skip
            t.pipe(link((0, z + 0.03), 0.24, 0.05, 0.016), 0.017, paint, 6, 0.045, closed=True)
            t.tube((at + way * 0.03, -0.018, z - 0.19), (at + way * 0.03, -0.018, z - 0.4), 0.017, paint, 6)  # fmt: skip
            t.tube((at + way * 0.03, 0.018, z - 0.19), (at + way * 0.03, 0.018, z - 0.4), 0.017, paint, 6)  # fmt: skip
            t.pipe(link((0, z - 0.36), 0.24, 0.05, 0.016), 0.017, paint, 6, 0.045, closed=True)
        else:
            for w in (-1, 1):
                t.tube((at, w * 0.05, z), (at + way * 0.02, w * 0.05, z - 0.2), 0.015, paint, 6)
                t.tube((at + way * 0.02, w * 0.05, z - 0.32), (at + way * 0.03, w * 0.05, z - 0.5), 0.015, paint, 6)  # fmt: skip
            t.tube((at + way * 0.02, 0, z - 0.17), (at + way * 0.02, 0, z - 0.36), 0.022, paint, 8)
            t.tube((at + way * 0.03, -0.05, z - 0.5), (at + way * 0.03, 0.05, z - 0.5), 0.017, paint, 6)  # fmt: skip
            t.tube((at + way * 0.02, -0.16, z - 0.27), (at + way * 0.02, 0.1, z - 0.24), 0.012, paint, 6)  # fmt: skip
    if e.n >= 5:
        jumper(t, x, 0.34, z - 0.12, way, 0.4)
        if e.n >= 6:
            jumper(t, x, -0.34, z - 0.12, way, 0.4)


# Frames ------------------------------------------------------------------------------------------


def two_axled(
    t: Train,
    e: Era,
    paint: Paint,
    seed: float = 1.0,
    lever: bool = True,
    stock: Paint | None = None,
) -> None:
    """The whole frame of a wagon on two axles: sills and headstocks of timber in the body's paint or of black steel."""
    low, high = e.sill
    steel = not e.timber
    if e.timber:
        with t.both_sides():
            t.timber((-e.half + 0.13, e.half - 0.13), (0.93, 1.05), (low, high), paint, 0.008, 0.2, seed, 0.6)  # fmt: skip
        for w in (-1, 1):
            t.timber(tuple(sorted((w * (e.half - 0.13), w * e.half))), (-e.wide + 0.06, e.wide - 0.06), (low - 0.02, high + 0.02), paint, 0.01, 0.2, seed + w, 0.5)  # fmt: skip
            with t.fine():
                for y in (-0.6, -0.4, 0.4, 0.6):
                    t.bolts([(w * e.half, y, low + 0.06), (w * e.half, y, high - 0.06)], (w, 0, 0), IRONWORK, 0.02)  # fmt: skip
    else:
        with t.both_sides():
            t.box((-e.half + 0.06, e.half - 0.06), (0.945, 0.96), (low, high), paint)
            t.box((-e.half + 0.06, e.half - 0.06), (0.945, 1.03), (low, low + 0.018), paint)
            t.box((-e.half + 0.06, e.half - 0.06), (0.945, 1.03), (high - 0.018, high), paint)
            with t.fine():
                for x in (-0.72, 0.72, -e.half + 0.5, e.half - 0.5):
                    t.box((x - 0.006, x + 0.006), (0.96, 1.02), (low + 0.02, high - 0.02), paint)
        for w in (-1, 1):
            t.box(tuple(sorted((w * (e.half - 0.07), w * e.half))), (-e.wide + 0.05, e.wide - 0.05), (low - 0.02, high + 0.01), paint, 0.008)  # fmt: skip
            with t.fine():
                t.rivets([(w * e.half, y, z) for y in (-0.55, -0.4, 0.4, 0.55) for z in (low + 0.04, high - 0.05)], (w, 0, 0), paint, 0.016)  # fmt: skip
    t.box((-e.half + 0.1, e.half - 0.1), (-0.62, 0.62), (low + 0.05, high - 0.02), SOOTY)
    for w, x in zip((-1, 1), e.axles, strict=True):
        if e.spokes:
            t.wheels(x, e.r, WHEEL, e.spokes, TREAD, spoke=(0.07, 0.05), boss=0.12, sides=28)
        else:
            disc_wheels(t, x, e.r)
        with t.both_sides():
            guards(t, e, x, paint if steel else IRONWORK)
            shoes(t, e, x, (-w,) if e.n < 5 else (-1, 1))
    if lever:
        for s in (-1, 1):
            with on_side(t, s):
                hand_lever(t, e, paint if steel else IRONWORK, CHALK if e.n >= 4 else None)
    if e.n >= 5:
        t.turned((-0.55, 0.5, 0.78), (1, 0.5, 0.78), [(0, 0.0), (0, 0.15), (0.03, 0.17), (0.32, 0.17), (0.35, 0.15), (0.35, 0.0)], SOOTY, 16, caps=False)  # fmt: skip
        t.turned((0.5, -0.45, 0.76), (1.5, -0.45, 0.76), [(0, 0.0), (0, 0.13), (0.04, 0.16), (0.76, 0.16), (0.8, 0.13), (0.8, 0.0)], SOOTY, 16, caps=False)  # fmt: skip
    ends(t, e, stock or (paint if steel or e.dumb else CAST))


def ends(t: Train, e: Era, stock: Paint = BLACK) -> None:
    """The buffers and couplings at both ends."""
    for w in (-1, 1):
        with t.both_sides():
            buffer(t, w * e.half, w, e, stock, ribbed=e.n < 5)
        coupling(t, w * e.half, w, e)


def cast_bogie(t: Train, x: float, e: Era, paint: Paint = BLACK) -> None:
    """A bogie of the 1950s about x: cast side frames with two windows over a nest of coil springs."""
    r, base = e.r, 0.86
    with t.moved(x=x):
        for u in (-base, base):
            disc_wheels(t, u, r, sides=26)
        with t.both_sides():
            y = (0.93, 1.02)
            low, high = r - 0.2, r + 0.31
            outline = [(-1.14, r + 0.16), (-1.14, r - 0.06), (-0.78, r - 0.1), (-0.42, low), (0.42, low), (0.78, r - 0.1), (1.14, r - 0.06), (1.14, r + 0.16), (0.7, r + 0.2), (0.42, high), (-0.42, high), (-0.7, r + 0.2)]  # fmt: skip
            window = lambda w: [(w * 0.3, r - 0.09), (w * 0.62, r - 0.02), (w * 0.62, r + 0.08), (w * 0.3, r + 0.2)]  # fmt: skip
            hole = [(-0.22, r - 0.1), (0.22, r - 0.1), (0.22, r + 0.18), (-0.22, r + 0.18)]
            t.sheet("side", outline, y, paint, [window(-1), window(1), hole], bevel=0.012)
            for u in (-base, base):
                t.box((u - 0.12, u + 0.12), (0.94, 1.06), (r - 0.12, r + 0.13), paint.shaded(1.15), 0.02)  # fmt: skip
                t.turned((u, 1.05, r), (u, 2, r), [(0, 0.1), (0.05, 0.095), (0.06, 0.05), (0.062, 0)], CAST, 14, caps=False)  # fmt: skip
            for u in (-0.13, 0.0, 0.13):
                t.turned((u, 0.975, r - 0.09), (u, 0.975, 3), [(0, 0.055), (0.18, 0.055)], IRONWORK, 10, caps=False)  # fmt: skip
                with t.fine():
                    t.turned((u, 0.975, r - 0.09), (u, 0.975, 3), [(0.03 * (k // 2) + (0.012 if k % 2 else 0), 0.062 if k % 2 else 0.056) for k in range(12)], IRONWORK.shaded(1.2), 10, caps=False)  # fmt: skip
            t.box((-0.2, 0.2), (0.5, 1.0), (r + 0.18, r + 0.27), paint)
        t.box((-0.2, 0.2), (-0.6, 0.6), (r + 0.16, r + 0.36), SOOTY)


def y25(t: Train, x: float, e: Era, paint: Paint = BLACK) -> None:
    """A bogie of the kind most European wagons have had since the 1960s, about x: a welded frame dipping between its axles, each box
    between two pairs of coil springs."""
    r, base = e.r, 0.9
    with t.moved(x=x):
        for u in (-base, base):
            disc_wheels(t, u, r, sides=26)
        with t.both_sides():
            y = (0.92, 1.03)
            outline = [(-1.27, r + 0.2), (-1.27, r + 0.12), (-0.55, r + 0.12), (-0.36, r - 0.06), (0.36, r - 0.06), (0.55, r + 0.12), (1.27, r + 0.12), (1.27, r + 0.2), (0.62, r + 0.27), (0.34, r + 0.27), (0.22, r + 0.2), (-0.22, r + 0.2), (-0.34, r + 0.27), (-0.62, r + 0.27)]  # fmt: skip
            t.sheet("side", outline, y, paint, bevel=0.01)
            for u in (-base, base):
                t.box((u - 0.13, u + 0.13), (0.93, 1.07), (r - 0.13, r + 0.1), paint.shaded(1.12), 0.02)  # fmt: skip
                t.turned((u, 1.06, r), (u, 2, r), [(0, 0.105), (0.04, 0.1), (0.05, 0.05), (0.052, 0)], CAST, 14, caps=False)  # fmt: skip
                t.box((u - 0.34, u + 0.34), (0.93, 1.05), (r - 0.13, r - 0.09), paint, 0.006)
                for w in (-1, 1):
                    at = (u + w * 0.235, 0.985, r - 0.09)
                    t.turned(at, (at[0], at[1], 3), [(0, 0.075), (0.22, 0.075)], IRONWORK, 12, caps=False)  # fmt: skip
                    with t.fine():
                        t.turned(at, (at[0], at[1], 3), [(0.035 * (k // 2) + (0.014 if k % 2 else 0), 0.084 if k % 2 else 0.076) for k in range(12)], IRONWORK.shaded(1.25), 12, caps=False)  # fmt: skip
            t.box((-0.13, 0.13), (0.72, 1.0), (r + 0.2, r + 0.34), paint, 0.01)
            for u in (-1, 1):
                t.sheet("side", ribbon([(u * (base - r - 0.05), r - 0.12), (u * (base - r - 0.03), r + 0.16)], [0.09, 0.09]), (0.71, 0.8), RUSTY)  # fmt: skip
        t.box((-0.2, 0.2), (-0.72, 0.72), (r + 0.1, r + 0.34), SOOTY)


def on_bogies(
    t: Train, e: Era, paint: Paint, belly: float = 0.0, sill: float | None = None, stock: Paint | None = None
) -> None:  # fmt: skip
    """The whole frame of a wagon on two bogies: a side sill along the edge of the body, deeper by `belly` in its middle,
    cross bearers, brake gear under them and steps at the corners."""
    low, high = e.sill
    out = sill or e.wide - 0.05
    for x in e.axles:
        (y25 if e.n >= 7 else cast_bogie)(t, x, e)
    a, b = e.axles[1] - 1.35, 0.5 * e.axles[1]
    with t.both_sides():
        outline = [(-e.half + 0.05, low + 0.06), (-a, low + 0.06), (-b, low - belly), (b, low - belly), (a, low + 0.06), (e.half - 0.05, low + 0.06), (e.half - 0.05, high), (-e.half + 0.05, high)]  # fmt: skip
        t.sheet("side", outline, (out - 0.014, out), paint)
        t.box((-e.half + 0.05, e.half - 0.05), (out - 0.08, out + 0.012), (high - 0.016, high), paint)  # fmt: skip
        if belly:
            t.box((-b, b), (out - 0.08, out + 0.012), (low - belly, low - belly + 0.016), paint)
        with t.fine():
            for k in range(-3, 4):
                x = k * a / 3.2
                t.box((x - 0.006, x + 0.006), (out, out + 0.05), (low - belly * (abs(x) < b) + 0.02 + 0.04 * (abs(x) >= b), high - 0.016), paint)  # fmt: skip
        for w in (-1, 1):
            x = w * (e.half - 0.28)
            for z in (0.42, 0.72):
                t.box((x - 0.17, x + 0.17), (out - 0.2, out + 0.01), (z, z + 0.025), paint)
            for u in (-0.17, 0.155):
                t.box((x + u, x + u + 0.015), (out - 0.02, out), (0.42, low + 0.1), paint)
    for w in (-1, 1):
        t.box(tuple(sorted((w * (e.half - 0.09), w * e.half))), (-e.wide + 0.04, e.wide - 0.04), (low, high + 0.01), paint, 0.008)  # fmt: skip
        with t.fine():
            t.rivets([(w * e.half, y, z) for y in (-1.1, -0.5, 0.5, 1.1) for z in (low + 0.05, high - 0.05)], (w, 0, 0), paint, 0.015)  # fmt: skip
    t.box((-e.half + 0.1, e.half - 0.1), (-0.3, 0.3), (0.86, high - 0.01), SOOTY)
    for x in (-0.6 * a, -0.2 * a, 0.2 * a, 0.6 * a):
        t.box((x - 0.05, x + 0.05), (-out + 0.02, out - 0.02), (low + 0.02, high - 0.02), SOOTY)
    t.turned((-0.9, 0.55, 0.72), (1, 0.55, 0.72), [(0, 0.0), (0, 0.17), (0.03, 0.19), (0.36, 0.19), (0.4, 0.16), (0.4, 0.0)], SOOTY, 16, caps=False)  # fmt: skip
    t.turned((0.35, -0.5, 0.7), (1.35, -0.5, 0.7), [(0, 0.0), (0, 0.15), (0.05, 0.19), (0.95, 0.19), (1.0, 0.15), (1.0, 0.0)], SOOTY, 16, caps=False)  # fmt: skip
    with t.fine():
        t.tube((-a, 0.12, 0.6), (a, 0.12, 0.6), 0.02, IRONWORK, 6)
        t.tube((-e.half + 0.2, 0.75, 0.84), (e.half - 0.2, 0.75, 0.84), 0.02, IRONWORK, 6)
    ends(t, e, stock or paint)


def frame(t: Train, e: Era, paint: Paint, seed: float = 1.0, **more: object) -> None:
    """What a wagon of a generation stands on."""
    if e.bogies:
        on_bogies(t, e, more.get("steel") or BLACK, more.get("belly", 0.0), more.get("sill"))
    else:
        two_axled(t, e, paint.shaded(0.8) if e.timber else more.get("steel") or BLACK, seed, more.get("lever", True))  # fmt: skip


def wheel_of_brake(t: Train, x: float, y: float, z: float, way: int, r: float = 0.24) -> None:
    """The handwheel of a parking brake on an end at x."""
    with t.fine():
        t.handwheel((x + way * 0.12, y, z), (way, 0, 0), r, IRONWORK, 5)
        t.tube((x, y, z), (x + way * 0.12, y, z), 0.018, IRONWORK, 6)


def bent_roof(wide: float, eaves: float, rise: float, n: int = 12) -> list[tuple[float, float]]:
    """The line (y, z) of an arched roof from its left eave to its right one."""
    r = (wide**2 + rise**2) / (2 * rise)
    turn = math.degrees(math.asin(min(1.0, wide / r)))
    return [(-y, z) for y, z in arc(0, eaves + rise - r, r, 90 + turn, 90 - turn, n)]
