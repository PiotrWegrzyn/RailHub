"""What the goods wagons of the 1850s are built of: a timber frame on spoked wheels, and on it a planked open body, a deck
with stakes, a cage of bars or a pen for animals.

Shapes, sizes and colours are the old game's drawings' (`early_wagons.py`, `wagon_bodies.py`). What those left out is after
wagons of the time that stand at Shildon and Beamish: corner plates with two rows of bolts, slanting stays, a rail along
the foot of the sides, posts on the ends, springs in shoes and a long lever that lets a wooden block down on one wheel.

x is forward from a wagon's middle, y to its left and z up from the rails, in metres. What a wagon carries stands in the
`Bed` its body gives back (`wagon_loads`).
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import pairwise

from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from train_kit import (
    STEEL,
    Paint,
    Train,
    curved,
    flaking,
    grain,
    normal,
    ribbon,
    spaced,
)

BARE = Paint((158, 144, 124), "matte")
"""Old boards where their paint has gone."""
FLOOR_WOOD = Paint((132, 106, 80), "matte")
IRONWORK = Paint((92, 87, 84), "iron")
DARK_IRON = Paint((58, 56, 57), "iron")
CAST = Paint((112, 101, 92), "iron")
RUST = Paint((124, 78, 54), "iron")
SPOKE = Paint((130, 122, 113), "iron")
TYRE = Paint((146, 140, 132), "iron")
BRAKE_WOOD = Paint((112, 78, 50), "matte")
CHALK = Paint((222, 216, 200), "matte")
TAR = Paint((66, 58, 50), "matte")
DARK = Paint((30, 26, 23), "matte")

HALF = 2.725
"""From a wagon's middle to the face of its headstocks."""
BODY, WIDE, THICK = 2.69, 1.109, 0.075
"""How far a body reaches along and across, and how thick its boards are."""
FLOOR, DECK = 1.123, 1.158
"""The top of the frame, and of the boards laid on it."""
AXLES, WHEEL = (-1.581, 1.581), 0.49
SOLE = (0.875, 0.972)
LOW = 0.835
DOOR = 0.908
"""Half as wide as the door in the middle of each side."""
MINERAL, GOODS = 1.843, 1.656
"""How high the sides stand: three planks for coal and stone, two for goods."""


@dataclass(frozen=True)
class Bed:
    """Where a load stands: how far it reaches each way from `x` along the wagon and either side of its middle, how high the
    edge is it shows over, and the floor under that."""

    half: float
    wide: float
    z: float
    floor: float = DECK
    x: float = 0.0

    @property
    def span(self) -> tuple[float, float]:
        return self.x - self.half, self.x + self.half

    def part(self, start: float, end: float) -> Bed:
        """The part of it from `start` to `end` of its length, 0 its back end and 1 its front."""
        low, long = self.x - self.half, 2 * self.half
        return Bed(
            long * (end - start) / 2, self.wide, self.z, self.floor, low + long * (start + end) / 2
        )

    def up(self, rise: float) -> Bed:
        return Bed(self.half, self.wide, self.z + rise, self.floor, self.x)

    def spots(
        self, along: float, across: float, rows: int | None = None, count: int | None = None
    ) -> list[tuple[int, int, float, float]]:
        """The middles of as many things as fit, each `along` by `across`, spread evenly: which one along and which row, and
        where."""
        count = count or max(1, int(2 * self.half / along + 0.25))
        rows = rows or max(1, int(2 * self.wide / across + 0.25))
        step, deep = 2 * self.half / count, 2 * self.wide / rows
        return [
            (i, j, self.x - self.half + step * (i + 0.5), -self.wide + deep * (j + 0.5))
            for i in range(count)
            for j in range(rows)
        ]


def studs(
    t: Train, points: Sequence[Sequence[float]], way: Sequence[float], paint: Paint, r: float
) -> None:
    """The square heads bolts had then, each turned as its nut left it, always fine."""
    out = Vector(way).normalized()
    with t.fine():
        for k, p in enumerate(points):
            t.turned(
                p, Vector(p) + out, [(0, r), (r, 0.92 * r)], paint, 4, start=37 * k + 40 * p[0]
            )


def marks(
    t: Train,
    at: Sequence[float],
    u: Sequence[float],
    v: Sequence[float],
    n: int,
    long: tuple[float, float],
    thin: tuple[float, float],
    paint: Paint,
    rng: random.Random,
    lift: float = 0.0013,
) -> None:
    """Scratches, chips and spots of rust on a flat face that runs from the corner `at` along u and v, facing u x v: slivers
    `long` along u and `thin` along v, always fine."""
    corner, first, second = Vector(at), Vector(u), Vector(v)
    lu, lv = first.length, second.length
    a, b = first / lu, second / lv
    out = a.cross(b)
    with t.fine():
        for _ in range(n):
            w, h = min(rng.uniform(*long), 0.9 * lu), min(rng.uniform(*thin), 0.9 * lv)
            p = corner + out * lift
            p += a * rng.uniform(w / 2, lu - w / 2) + b * rng.uniform(h / 2, lv - h / 2)
            shape = [
                (-0.5, rng.uniform(-0.2, 0.2)),
                (rng.uniform(-0.3, 0.3), -rng.uniform(0.35, 0.6)),
            ]
            shape += [
                (0.5, rng.uniform(-0.2, 0.2)),
                (rng.uniform(-0.3, 0.3), rng.uniform(0.35, 0.6)),
            ]
            t.face([p + a * w * x + b * h * y for x, y in shape], paint.varied(rng, 0.12), out)


def plank(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    seed: float = 0.0,
    share: float = 0.3,
    chamfer: float = 0.006,
    step: float = 0.4,
    strength: float = 0.2,
    bare: Paint = BARE,
    scars: float = 28.0,
) -> None:
    """A painted board or beam: its paint has come off in streaks along its grain, `scars` of them to a square metre, and
    rubbed off its edges."""
    ends = [tuple(sorted(e)) for e in (x, y, z)]
    along = max(range(3), key=lambda i: ends[i][1] - ends[i][0])
    a, b = (along + 1) % 3, (along + 2) % 3
    (start, end), (a0, a1), (b0, b1), c = ends[along], ends[a], ends[b], chamfer
    corners = [(a0 + c, b0), (a1 - c, b0), (a1, b0 + c), (a1, b1 - c)]
    corners += [(a1 - c, b1), (a0 + c, b1), (a0, b1 - c), (a0, b0 + c)]
    ring, edges = [], []
    for k, (p, q) in enumerate(pairwise([*corners, corners[0]])):
        n = max(1, round(math.dist(p, q) / 0.19))
        ring += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]
        edges += [k % 2 == 1] * n
    worn = paint.towards(bare, 0.45)
    way = Vector((0, 0, 0))
    way[along] = 1.0
    middle = ((a0 + a1) / 2, (b0 + b1) / 2)

    def at(run: float, p: tuple[float, float], by: float = 0.0) -> Vector:
        out = Vector((0, 0, 0))
        out[along] = run
        out[a], out[b] = (
            v + math.copysign(min(by, abs(m - v)), m - v) for v, m in zip(p, middle, strict=True)
        )
        return out

    n = max(1, round((end - start) / step))
    runs = [(start, c), (start + c, 0.0)]
    runs += [(start + (end - start) * i / n, 0.0) for i in range(1, n)]
    runs += [(end - c, 0.0), (end, c)]
    soft = flaking(way, share, seed)
    with t.tinted(grain(way, strength, seed)), t.worn(bare, lambda p: 0.3 * soft(p)):
        for (u, by), (v, on) in pairwise(runs):
            for k, p in enumerate(ring):
                q = ring[(k + 1) % len(ring)]
                face = [at(u, p, by), at(v, p, on), at(v, q, on), at(u, q, by)]
                out = sum(face, Vector()) / 4 - at((u + v) / 2, middle)
                t.face(face, worn if edges[k] else paint, out)
        for run, facing in ((start, -way), (end, way)):
            t.face([at(run, p, c) for p in ring], paint.towards(bare, 0.3).shaded(0.85), facing)
    rng = random.Random(f"{seed:.3f}")
    ea, eb = Vector((0, 0, 0)), Vector((0, 0, 0))
    ea[a], eb[b] = 1.0, 1.0
    run = way * (end - start)
    for corner, aside, wide in (
        ((a0, b1), ea, a1 - a0),
        ((a1, b0), -ea, a1 - a0),
        ((a1, b1), -eb, b1 - b0),
        ((a0, b0), eb, b1 - b0),
    ):
        if run.cross(aside).z < -0.5 * run.length or wide < 0.03:
            continue
        n = scars * share * wide * run.length * 4
        n = int(n) + (rng.random() < n % 1)
        marks(
            t,
            at(start, corner),
            run,
            aside * wide,
            n,
            (0.05, 0.34),
            (0.004, 0.015),
            paint.towards(bare, 0.75),
            rng,
        )


def shaped(
    t: Train,
    ys: Sequence[float],
    low: Callable[[float], float],
    high: Callable[[float], float],
    x: tuple[float, float],
    paint: Paint,
    seed: float,
    share: float = 0.3,
) -> None:
    """An upright board across the wagon whose foot and top follow lines: the arch of an end."""
    x0, x1 = sorted(x)
    top = paint.towards(BARE, 0.35)
    soft = flaking((0, 1, 0), share, seed)
    with t.tinted(grain((0, 1, 0), 0.2, seed)), t.worn(BARE, lambda p: 0.3 * soft(p)):
        for a, b in pairwise(ys):
            a0, a1, b0, b1 = low(a), high(a), low(b), high(b)
            if max(a1 - a0, b1 - b0) < 1e-4:
                continue
            for at, way in ((x0, -1), (x1, 1)):
                corners = [(at, a, a0), (at, b, b0), (at, b, b1), (at, a, a1)]
                kept = [p for i, p in enumerate(corners) if math.dist(p, corners[i - 1]) > 1e-5]
                t.face(kept, paint, (way, 0, 0))
            t.face([(x0, a, a1), (x1, a, a1), (x1, b, b1), (x0, b, b1)], top, (0, 0, 1))


def rust(
    t: Train, at: Sequence[float], u: Sequence[float], v: Sequence[float], share: float = 1.0, ground: Paint = IRONWORK, strength: float = 0.65
) -> None:  # fmt: skip
    """Spots of rust on a flat iron that runs from a corner along u and v."""
    first, second = Vector(u), Vector(v)
    if first.length < second.length:
        at, first, second = Vector(at) + first, second, -first
    rng = random.Random(f"{tuple(round(c, 3) for c in at)}")
    n = share * 6 * first.length + 0.5
    size = min(0.07, 0.9 * second.length)
    marks(
        t,
        at,
        first,
        second,
        int(n),
        (0.03, 0.14),
        (0.3 * size, size),
        ground.towards(RUST, strength),
        rng,
        0.0009,
    )


def strap(
    t: Train,
    x: tuple[float, float],
    z: tuple[float, float],
    at: float = WIDE,
    proud: float = 0.011,
    bolts: Sequence[tuple[float, float]] = (),
    paint: Paint = IRONWORK,
    r: float = 0.014,
) -> None:
    """A flat iron on the left side with its bolts; `both_sides` puts it on the right one too."""
    a, b = sorted(x)
    t.box((a, b), (at - 0.004, at + proud), z, paint, 0.003)
    rust(t, (b, at + proud, z[0]), (a - b, 0, 0), (0, 0, z[1] - z[0]))
    studs(t, [(u, at + proud, v) for u, v in bolts], (0, 1, 0), DARK_IRON, r)


def stay(
    t: Train, a: tuple[float, float], b: tuple[float, float], wide: float, at: float = WIDE
) -> None:
    """A slanting flat iron on the left side from a to b, bolted through every board."""
    way = Vector((b[0] - a[0], b[1] - a[1])).normalized()
    aside = Vector((-way.y, way.x)) * wide / 2
    p, q = Vector(a), Vector(b)
    line = [tuple(p + aside), tuple(q + aside), tuple(q - aside), tuple(p - aside)]
    t.sheet("side", line, (at - 0.004, at + 0.009), IRONWORK, bevel=0.002)
    aside *= 0.8
    rust(
        t,
        (*(q - aside)[:1], at + 0.009, (q - aside).y),
        (p.x - q.x, 0, p.y - q.y),
        (2 * aside.x, 0, 2 * aside.y),
        0.8,
    )
    spots = spaced((*(p + way * 0.05), 0), (*(q - way * 0.05), 0), 0.24)
    studs(t, [(s.x, at + 0.009, s.y) for s in spots], (0, 1, 0), DARK_IRON, 0.014)


# What carries it


def buffer(t: Train, y: float, way: int) -> None:
    """A cast guide with four ribs on a square plate, a steel ram and a flat head a little domed."""
    foot, ahead, z = (way * HALF, y, 0.99), (way * 9, y, 0.99), 0.99
    t.box(
        (way * HALF, way * (HALF + 0.02)),
        (y - 0.145, y + 0.145),
        (z - 0.125, z + 0.125),
        CAST,
        0.006,
    )
    guide = [
        (0.018, 0.118),
        (0.034, 0.1),
        (0.13, 0.074),
        (0.136, 0.088),
        (0.168, 0.088),
        (0.17, 0.045),
    ]
    t.turned(foot, ahead, guide, CAST, 16, caps=False)
    t.turned(foot, ahead, [(0.16, 0.043), (0.25, 0.043)], STEEL, 10, caps=False)
    head = [(0.24, 0.044), (0.252, 0.166), (0.258, 0.172), (0.268, 0.172), (0.28, 0.12), (0.288, 0)]
    t.turned(foot, ahead, head, TYRE, 24, caps=False)
    with t.fine():
        for turn in (45, 135, 225, 315):
            with t.moved(0, y, z, turn, "X"):
                rib = [
                    (HALF + 0.018, 0.07),
                    (HALF + 0.018, 0.16),
                    (HALF + 0.05, 0.135),
                    (HALF + 0.138, 0.086),
                ]
                t.sheet(
                    "side",
                    [(way * a, b) for a, b in [*rib, (HALF + 0.138, 0.06)]],
                    (-0.006, 0.006),
                    CAST,
                )
    studs(t, [(way * (HALF + 0.02), y + a, z + b) for a in (-0.115, 0.115) for b in (-0.095, 0.095)],
            (way, 0, 0), DARK_IRON, 0.016)  # fmt: skip


def drawgear(t: Train, wood: Paint, seed: float) -> None:
    """The headstocks, bound in iron at their ends, with their buffers, hooks, couplings and safety chains."""
    for way in (-1, 1):
        t.box(
            (way * 2.61, way * (HALF - 0.007)), (-1.058, 1.058), (0.828, 1.114), wood.shaded(0.94)
        )
        with t.fine():
            plank(
                t,
                (way * 2.6, way * HALF),
                (-1.065, 1.065),
                (0.821, 1.121),
                wood.shaded(0.96),
                seed + 7 * way,
                0.34,
            )
        for y in (-0.86, 0.86):
            buffer(t, y, way)
        for s in (-1, 1):
            end = (way * (HALF - 0.09), way * (HALF + 0.007))
            t.box(end, (s * 1.0, s * 1.072), (0.815, 1.127), IRONWORK, 0.004)
            studs(
                t,
                [(way * (HALF + 0.007), s * 1.036, z) for z in (0.86, 0.97, 1.08)],
                (way, 0, 0),
                DARK_IRON,
                0.014,
            )
        t.hook(way * HALF, 0.985, way, DARK_IRON)
        at = way * (HALF + 0.222)
        t.links([(at, 0, 1.0), (at, 0, 0.46)], DARK_IRON, 0.215, 0.0145, plain=True)
        with t.fine(), t.both_sides():
            x = way * (HALF + 0.004)
            t.turned((x, 0.4, 0.95), (way * 9, 0.4, 0.95), [(0, 0.036), (0.012, 0.03)], IRONWORK, 8)
            eye = [
                (x, 0.4, 0.965),
                (x + way * 0.045, 0.4, 0.96),
                (x + way * 0.045, 0.4, 0.915),
                (x, 0.4, 0.91),
            ]
            t.pipe(eye, 0.008, IRONWORK, 5, 0)
            t.links(
                [(x + way * 0.04, 0.4, 0.93), (x + way * 0.05, 0.405, 0.6)],
                DARK_IRON,
                0.13,
                0.0065,
                plain=True,
            )
            hook = [(0, 0.61), (0.004, 0.56), (0.024, 0.536), (0.046, 0.552), (0.048, 0.585)]
            t.pipe([(x + way * (0.05 + a), 0.405, z) for a, z in hook], 0.008, DARK_IRON, 5, 0)


def running_gear(t: Train) -> None:
    """The wheels, and at each of them its guard of flat iron, a grease box with a lid and a spring in its shoes."""
    for x in AXLES:
        t.wheels(x, WHEEL, SPOKE, 8, TYRE, spoke=(0.085, 0.06), boss=0.12, sides=26, skew=11.0)
        with t.both_sides():
            for s in (-1, 1):
                t.box((x + s * 0.092, x + s * 0.13), (0.852, 0.87), (0.3, 0.9), DARK_IRON)
                wing = [
                    (0.13, 0.31),
                    (0.36, 0.83),
                    (0.36, 0.95),
                    (0.3, 0.95),
                    (0.3, 0.85),
                    (0.13, 0.43),
                ]
                t.sheet("side", [(x + s * a, z) for a, z in wing], (0.854, 0.868), DARK_IRON)
            t.box((x - 0.15, x + 0.15), (0.85, 0.872), (0.283, 0.312), DARK_IRON)
            t.box((x - 0.12, x + 0.12), (0.86, 1.0), (0.376, 0.55), CAST, 0.012)
            t.box((x - 0.128, x + 0.128), (0.885, 1.012), (0.55, 0.572), CAST.shaded(1.12), 0.004)
            t.spring(x, 0.935, 0.775, 1.06, IRONWORK, 6, 0.085, 0.076, 0.0145)
            for s in (-1, 1):
                end = x + s * 0.545
                t.box((end - 0.06, end + 0.05), (0.888, 0.982), (0.792, 0.838), CAST, 0.008)
                studs(
                    t,
                    [(end - 0.03 * s, 0.982, 0.815), (end + 0.028 * s, 0.982, 0.815)],
                    (0, 1, 0),
                    DARK_IRON,
                    0.012,
                )
            with t.fine():
                t.box(
                    (x - 0.085, x + 0.085), (0.998, 1.008), (0.396, 0.5), CAST.shaded(0.86), 0.004
                )
                t.turned(
                    (x, 1.007, 0.448), (x, 9, 0.448), [(0, 0.028), (0.006, 0.026)], IRONWORK, 10
                )
                t.box((x - 0.03, x + 0.03), (1.0, 1.022), (0.556, 0.566), IRONWORK)
                for s in (-1, 1):
                    t.tube((x + s * 0.04, 0.9, 0.57), (x + s * 0.04, 0.9, 0.735), 0.01, IRONWORK, 6)
                    t.tube(
                        (x + s * 0.04, 0.975, 0.57), (x + s * 0.04, 0.975, 0.735), 0.01, IRONWORK, 6
                    )
                    t.box((x + s * 0.4, x + s * 0.44), (0.886, 0.984), (0.722, 0.768), DARK_IRON)
            for s in (-1, 1):
                studs(t, [(x + s * 0.1, 1.0, z) for z in (0.4, 0.525)], (0, 1, 0), DARK_IRON, 0.01)


def brakes(t: Train) -> None:
    """A wooden block behind the front wheel on each side, let down by hand with a long lever, and the rack that holds it."""
    front, r = AXLES[1], WHEEL + 0.013
    turns = [math.radians(d) for d in (27, 18, 9, 0, -8, -15, -22)]
    tread = [(front - r * math.cos(a), WHEEL + r * math.sin(a)) for a in turns]
    back = front - 0.615
    with t.both_sides():
        with t.tinted(grain((0, 0, 1), 0.3, 3)):
            t.sheet(
                "side",
                [(back, 0.302), (back, 0.718), *tread],
                (0.688, 0.806),
                BRAKE_WOOD,
                bevel=0.005,
            )
        t.box((back - 0.013, back + 0.003), (0.715, 0.78), (0.3, 0.72), DARK_IRON)
        t.bar(
            [(back - 0.005, 0.747, 0.69), (back - 0.035, 0.747, 0.86)],
            0.05,
            0.014,
            DARK_IRON,
            (1, 0, 0),
        )
        pivot = front - 0.79
        lever = curved([(pivot + 0.26, 0.505), (pivot, 0.532), (0.0, 0.592), (-1.55, 0.705), (-2.02, 0.742),
                        (-2.28, 0.745)], 3)  # fmt: skip
        widths = [0.056] * 8 + [0.046] * (len(lever) - 12) + [0.036, 0.03, 0.032, 0.04]
        t.sheet("side", ribbon(lever, widths), (1.04, 1.055), IRONWORK)
        t.box((pivot - 0.038, pivot + 0.038), (0.972, 0.99), (0.5, 0.92), IRONWORK, 0.004)
        t.tube((pivot, 0.98, 0.532), (pivot, 1.072, 0.532), 0.022, IRONWORK, 10)
        t.tube((pivot + 0.2, 0.74, 0.511), (pivot + 0.2, 1.066, 0.511), 0.016, IRONWORK, 8)
        rack = (-2.07, -2.03)
        for y in (1.028, 1.062):
            t.box(rack, (y, y + 0.008), (0.5, 0.94), DARK_IRON)
        t.box(rack, (0.965, 1.07), (0.9, 0.94), DARK_IRON)
        t.box(rack, (1.028, 1.07), (0.49, 0.504), DARK_IRON)
        studs(t, [(pivot, 1.072, 0.532), (pivot + 0.2, 1.066, 0.511)], (0, 1, 0), DARK_IRON, 0.022)
        studs(t, [(pivot, 0.99, z) for z in (0.862, 0.9)], (0, 1, 0), DARK_IRON, 0.013)
        with t.fine():
            for z in (0.54, 0.58, 0.62, 0.66, 0.79, 0.83):
                t.box((-2.057, -2.043), (1.062, 1.0705), (z - 0.006, z + 0.006), DARK)
            t.tube((-2.05, 1.02, 0.7), (-2.05, 1.088, 0.7), 0.007, STEEL, 5)
            t.pipe(
                [(-2.05, 1.08, 0.7), (-2.0, 1.078, 0.62), (-2.03, 1.074, 0.9)],
                0.0035,
                IRONWORK,
                4,
                0,
            )


def underframe(t: Train, wood: Paint, seed: float) -> None:
    """The timber solebars with the plates, washers and bolts of all that hangs on them, and what is under the floor."""
    with t.both_sides():
        t.box((-2.61, 2.61), (SOLE[0] + 0.007, SOLE[1] - 0.007), (LOW + 0.007, FLOOR), wood)
        with t.fine():
            plank(t, (-2.605, 2.605), SOLE, (LOW, FLOOR), wood, seed + 2, 0.34)
            for x in (-2.35, -0.55, 0.55, 2.35):
                t.box((x - 0.028, x + 0.028), (0.97, 0.98), (0.87, 1.09), IRONWORK, 0.002)
                studs(t, [(x, 0.98, z) for z in (0.905, 1.055)], (0, 1, 0), DARK_IRON, 0.015)
            for x in AXLES:
                for a in (-0.33, 0.33):
                    t.box((x + a - 0.024, x + a + 0.024), (0.97, 0.978), (0.9, 0.948), IRONWORK)
                    studs(t, [(x + a, 0.978, 0.924)], (0, 1, 0), DARK_IRON, 0.014)
            t.turned(
                (1.02, 0.972, 0.985), (1.02, 9, 0.985), [(0, 0.04), (0.012, 0.036)], IRONWORK, 10
            )
            t.pipe([(0.99, 0.992, 0.985), (0.975, 1.0, 0.93), (1.02, 1.004, 0.895), (1.065, 1.0, 0.93),
                    (1.05, 0.992, 0.985)], 0.0075, DARK_IRON, 5, 0.02)  # fmt: skip
    t.box((-2.64, 2.64), (-1.045, 1.045), (FLOOR - 0.004, DECK - 0.004), wood.shaded(0.6))
    for x in (-0.8, 0.0, 0.8):
        t.box((x - 0.05, x + 0.05), (-0.88, 0.88), (0.85, 1.12), wood.shaded(0.7))
    t.tube((-2.62, 0, 0.985), (2.62, 0, 0.985), 0.024, DARK_IRON, 6)


def maker(t: Train, x: float, at: float, z: float) -> None:
    """The maker's plate, on a face `at` a distance from the wagon's middle on both its sides."""
    for side, way in (("right", -1), ("left", 1)):
        t.box(
            (way * x - 0.15, way * x + 0.15),
            (way * (at - 0.004), way * (at + 0.011)),
            (z - 0.075, z + 0.075),
            DARK_IRON,
            0.004,
        )
        with t.fine():
            for words, up, tall, long in (("ASHBURY", 0.033, 0.034, 0.2), ("MANCHESTER", -0.012, 0.026, 0.21),
                                          ("1856", -0.049, 0.022, 0.07)):  # fmt: skip
                t.lettering(words, side, way * (at + 0.011), (way * x, z + up), tall, CHALK.shaded(0.9), "gill", long,
                            depth=0.0015, bold=0.02, curves=1)  # fmt: skip


def chassis(t: Train, paint: Paint, seed: float = 1.0, plate: bool = True) -> None:
    """All that carries a wagon's body, its timber in the wagon's own colour, only darker, and the maker's `plate` where no
    deck hides it."""
    wood = paint.shaded(0.84)
    if plate:
        maker(t, -0.02, SOLE[1], 0.975)
    underframe(t, wood, seed)
    drawgear(t, wood, seed)
    running_gear(t)
    brakes(t)


# What stands on it


def flatten(t: Train) -> None:
    """Cuts every face whose corners do not lie on one plane into triangles, as the scene has them. `drop_hidden` looks from
    the middle of a face, which in a bent one lies under it, and would leave that out. Call it right before that."""
    faces = []
    for corners, paint, fine in t.faces:
        way, middle = normal(corners), sum(corners, Vector()) / len(corners)
        if len(corners) == 3 or max(abs((p - middle).dot(way)) for p in corners) < 0.0001:
            faces.append((corners, paint, fine))
            continue
        if len(corners) == 4:
            short = (corners[0] - corners[2]).length < (corners[1] - corners[3]).length
            cuts = ((0, 1, 2), (0, 2, 3)) if short else ((0, 1, 3), (1, 2, 3))
        else:
            cuts = tessellate_polygon([corners])
        for cut in cuts:
            three = [corners[i] for i in cut]
            if normal(three).dot(way) < 0:
                cut, three = cut[::-1], three[::-1]
            told = {
                k: tuple(getattr(paint, k)[i] for i in cut)
                for k in ("tints", "bare", "spots")
                if getattr(paint, k)
            }
            faces.append((three, paint._replace(**told), fine))
    t.faces = faces


def deepen(t: Train, more: float = 1.7, shade: float = 1.0, since: int = 0) -> int:
    """Makes the paint of every face from the `since`-th on deeper and, but for white, darker, and tells how many faces there
    are. The scene's film tones wash colours out, and this has them come out about as the old drawings showed them: measured
    on tiles of 26 of their colours. Metal and glass stay as they are."""

    def deep(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
        grey = 0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]
        light = max(0.72, (grey / 255) ** 0.3) * shade
        return tuple(max(0.0, min(255.0, (grey + (c - grey) * more) * light)) for c in rgb)

    t.faces[since:] = [
        (
            corners,
            paint._replace(rgb=deep(paint.rgb), under=paint.under and deep(paint.under))
            if paint.finish in ("matte", "paint", "gloss")
            else paint,
            fine,
        )
        for corners, paint, fine in t.faces[since:]
    ]
    return len(t.faces)


def number(
    t: Train,
    words: str,
    x: float,
    z: float,
    tall: float,
    paint: Paint,
    long: float | None = None,
    at: float = WIDE,
) -> None:
    """A wagon's number on both its sides, near the end that is on the left as one looks at it."""
    with t.fine():
        for side, way in (("right", -1), ("left", 1)):
            t.lettering(
                words,
                side,
                way * at,
                (way * x, z),
                tall,
                paint,
                "clarendon",
                long,
                depth=0.002,
                curves=3,
            )


def arch(y: float) -> float:
    """How far over the sides' top an end of a goods wagon rises, to carry a sheet clear of the load."""
    return 0.317 * (1.0 - min(1.0, abs(y) / 1.05) ** 2.7)


def corner_irons(t: Train, top: float) -> None:
    """A plate bent round each corner of a body, bolted through every board in two rows."""
    zs = [FLOOR + 0.06 + (top - FLOOR - 0.12) * k / 4 for k in range(5)]
    with t.both_sides():
        for way in (-1, 1):
            side = (way * (BODY - 0.15), way * (BODY + 0.009))
            t.box(side, (WIDE - 0.004, WIDE + 0.01), (FLOOR - 0.01, top), IRONWORK, 0.003)
            t.box((way * (BODY - 0.004), way * (BODY + 0.0095)), (WIDE - 0.13, WIDE + 0.0095), (FLOOR - 0.01, top),
                  IRONWORK, 0.003)  # fmt: skip
            rust(t, (max(side), WIDE + 0.01, FLOOR), (-0.155, 0, 0), (0, 0, top - FLOOR), 2.0)
            y = (WIDE - 0.13, 0.135) if way > 0 else (WIDE, -0.135)
            rust(t, (way * (BODY + 0.0095), y[0], FLOOR), (0, y[1], 0), (0, 0, top - FLOOR), 1.6)
            studs(
                t,
                [(way * (BODY - a), WIDE + 0.01, z) for a in (0.04, 0.118) for z in zs],
                (0, 1, 0),
                DARK_IRON,
                0.013,
            )
            studs(
                t,
                [(way * (BODY + 0.0095), WIDE - 0.075, z) for z in zs],
                (way, 0, 0),
                DARK_IRON,
                0.013,
            )


def side_irons(t: Train, top: float, planks: int) -> None:
    """The rail along the foot of a side, the straps beside the door, the slanting stays, and the door's hinges and pins."""
    rows = [FLOOR + (top - FLOOR) * (k + 0.5) / planks for k in range(planks)]
    with t.both_sides():
        for a, b in ((-BODY + 0.15, -DOOR - 0.004), (DOOR + 0.004, BODY - 0.15)):
            strap(t, (a, b), (FLOOR - 0.012, FLOOR + 0.066), proud=0.014,
                  bolts=[(p.x, FLOOR + 0.028) for p in spaced((a + 0.08, 0), (b - 0.12, 0), 0.4)])  # fmt: skip
        for s in (-1, 1):
            strap(t, (s * (DOOR + 0.006), s * (DOOR + 0.068)), (FLOOR + 0.05, top - 0.004),
                  bolts=[(s * (DOOR + 0.037), z + d) for z in rows for d in (-0.06, 0.06)])  # fmt: skip
            strap(t, (s * (DOOR - 0.066), s * (DOOR - 0.006)), (FLOOR + 0.012, top - 0.004),
                  bolts=[(s * (DOOR - 0.036), z + d) for z in rows for d in (-0.06, 0.06)])  # fmt: skip
            with t.faint(IRONWORK, 0.0):
                stay(t, (s * (DOOR + 0.12), FLOOR + 0.07), (s * (BODY - 0.17), top - 0.05), 0.062)
            x = s * 0.5
            strap(t, (x - 0.034, x + 0.034), (FLOOR - 0.02, top - 0.03), proud=0.013,
                  bolts=[(x, z + d) for z in rows for d in (-0.05, 0.05)])  # fmt: skip
            t.tube(
                (x - 0.07, WIDE + 0.016, FLOOR - 0.016),
                (x + 0.07, WIDE + 0.016, FLOOR - 0.016),
                0.02,
                DARK_IRON,
                8,
            )
            t.box(
                (x - 0.05, x + 0.05), (0.96, WIDE + 0.01), (FLOOR - 0.03, FLOOR - 0.006), DARK_IRON
            )
            with t.fine():
                pin = (s * (DOOR + 0.0), WIDE + 0.02, top - 0.1)
                t.tube(
                    (pin[0] - 0.055, pin[1] + 0.006, pin[2]),
                    (pin[0] + 0.055, pin[1] + 0.006, pin[2]),
                    0.012,
                    STEEL,
                    6,
                )
                for a in (-0.034, 0.034):
                    t.box((pin[0] + a - 0.014, pin[0] + a + 0.014), (WIDE, WIDE + 0.044), (pin[2] - 0.022, pin[2] + 0.022),
                          DARK_IRON, 0.003)  # fmt: skip
                hang = [(pin[0] + s * 0.05, WIDE + 0.03, pin[2]), (pin[0] + s * 0.085, WIDE + 0.022, pin[2] - 0.12),
                        (pin[0] + s * 0.037, WIDE + 0.018, pin[2] - 0.05)]  # fmt: skip
                t.pipe(hang, 0.006, DARK_IRON, 4, 0)


def end_posts(t: Train, top: Callable[[float], float], paint: Paint, seed: float) -> None:
    """Two posts up each end from the headstock, bolted through the boards."""
    for way in (-1, 1):
        for y in (-0.46, 0.46):
            z = (0.9, top(y) - 0.03)
            x = (way * BODY, way * (BODY + 0.075))
            t.box(
                (x[0], way * (BODY + 0.069)),
                (y - 0.039, y + 0.039),
                (z[0], z[1] - 0.006),
                paint.shaded(0.9),
            )
            with t.fine():
                plank(t, x, (y - 0.045, y + 0.045), z, paint.shaded(0.94), seed + y * 9 + way, 0.34)
            spots = spaced(
                (way * (BODY + 0.075), y, z[0] + 0.08), (way * (BODY + 0.075), y, z[1] - 0.06), 0.16
            )
            studs(t, spots, (way, 0, 0), DARK_IRON, 0.015)


def open_body(t: Train, paint: Paint, mineral: bool, full: bool, seed: float = 1.0) -> Bed:
    """A planked open body with a door in each side: three planks high for coal and stone, two for goods, those with ends that
    rise in an arch to carry a sheet. Gives back where its load stands."""
    top, planks = (MINERAL, 3) if mineral else (GOODS, 2)
    high = (top - FLOOR) / planks
    rng = random.Random(int(seed * 97))
    edge = BODY - 0.002
    inner = WIDE - THICK
    for k in range(planks):
        z = (FLOOR + high * k, FLOOR + high * (k + 1))
        plain = paint.towards(BARE, 0.16).varied(rng, 0.05)
        flush = (z[0] + (0.008 if k == 0 else 0.0), z[1] - (0.008 if k == planks - 1 else 0.0))
        for s in (-1, 1):
            t.box(
                (-edge + 0.008, edge - 0.008),
                (s * (inner + 0.008), s * (WIDE - 0.008)),
                flush,
                plain,
            )
            t.box((s * (BODY - THICK + 0.008), s * (edge - 0.008)), (-inner, inner), flush, plain)
        with t.fine():
            boards = (z[0] + 0.001, z[1] - 0.005)
            for s in (-1, 1):
                for a, b in (
                    (-edge, -DOOR - 0.004),
                    (-DOOR + 0.004, DOOR - 0.004),
                    (DOOR + 0.004, edge),
                ):
                    plank(
                        t,
                        (a, b),
                        (s * inner, s * WIDE),
                        boards,
                        paint.varied(rng, 0.09),
                        rng.uniform(0, 90),
                    )
                plank(t, (s * (BODY - THICK), s * edge), (-inner, inner), boards, paint.varied(rng, 0.09),
                      rng.uniform(0, 90))  # fmt: skip
    if not mineral:
        reach = 1.05
        middle = top + 0.165
        ys = [reach * (k / 9 - 1) for k in range(19)]
        for way in (-1, 1):
            x = (way * (BODY - THICK), way * edge)
            thin = (x[0] + way * 0.008, x[1] - way * 0.008)
            plain = paint.towards(BARE, 0.16)
            shaped(
                t,
                ys[::2],
                lambda y: top - 0.01,
                lambda y: top + arch(y) - 0.008,
                thin,
                plain,
                seed,
                0.0,
            )
            with t.fine():
                shaped(t, ys, lambda y: top + 0.001, lambda y: min(middle - 0.004, top + arch(y)), x,
                       paint.varied(rng, 0.09), rng.uniform(0, 90))  # fmt: skip
                shaped(t, ys, lambda y: min(middle + 0.001, top + arch(y)), lambda y: top + arch(y), x,
                       paint.varied(rng, 0.09), rng.uniform(0, 90))  # fmt: skip
    corner_irons(t, top)
    side_irons(t, top, planks)
    end_posts(t, (lambda y: top) if mineral else (lambda y: top + arch(y)), paint, seed)
    if not full:
        floor(t, BODY - THICK, inner, rng)
        with t.fine():
            for s in (-1, 1):
                for x in (-DOOR - 0.05, DOOR + 0.05):
                    knee = [
                        (inner - 0.012, top - 0.05),
                        (inner - 0.012, DECK + 0.012),
                        (inner - 0.3, DECK + 0.012),
                    ]
                    t.bar([(x, s * y, z) for y, z in knee], 0.055, 0.014, IRONWORK, (0, s, -1))
                    studs(
                        t,
                        [(x, s * (inner - 0.019), z) for z in (top - 0.1, DECK + 0.15)],
                        (0, -s, 0),
                        DARK_IRON,
                        0.013,
                    )
    return Bed(BODY - THICK - 0.03, inner - 0.02, top - 0.03)


def floor(t: Train, half: float, wide: float, rng: random.Random, z: float = DECK) -> None:
    """Floor boards laid across a wagon, worn and split, dark in the gaps between them."""
    t.box((-half, half), (-wide, wide), (z - 0.03, z - 0.008), FLOOR_WOOD)
    n = round(2 * half / 0.2)
    with t.fine():
        t.box((-half, half), (-wide, wide), (z - 0.03, z - 0.007), DARK)
        for k in range(n):
            a = -half + 2 * half * k / n
            tone = FLOOR_WOOD.varied(rng, 0.16)
            plank(t, (a + 0.003, a + 2 * half / n - 0.003), (-wide, wide), (z - 0.03, z), tone, rng.uniform(0, 90), 0.4,
                  0.004, 0.4, 0.26)  # fmt: skip


def flat_deck(
    t: Train, paint: Paint, full: bool, seed: float = 1.0, bare_floor: bool = True
) -> Bed:
    """A deck of boards inside a low painted rail, tied down with iron straps."""
    rng = random.Random(int(seed * 97))
    low, high = 1.051, 1.267
    plain = paint.towards(BARE, 0.16)
    inner = WIDE - THICK
    for s in (-1, 1):
        t.box(
            (-HALF + 0.008, HALF - 0.008),
            (s * (inner + 0.008), s * (WIDE - 0.008)),
            (low + 0.008, high - 0.008),
            plain,
        )
        t.box(
            (s * (HALF - 0.085), s * (HALF - 0.008)),
            (-inner, inner),
            (low + 0.008, high - 0.008),
            plain,
        )
        with t.fine():
            plank(
                t,
                (-HALF, HALF),
                (s * inner, s * WIDE),
                (low, high),
                paint.varied(rng, 0.06),
                rng.uniform(0, 90),
            )
            plank(t, (s * (HALF - 0.09), s * HALF), (-inner, inner), (low, high), paint.varied(rng, 0.06),
                  rng.uniform(0, 90))  # fmt: skip
    with t.both_sides():
        for way in (-1, 1):
            t.box((way * (HALF - 0.15), way * (HALF + 0.009)), (WIDE - 0.004, WIDE + 0.01), (low - 0.006, high),
                  IRONWORK, 0.003)  # fmt: skip
            t.box((way * (HALF - 0.004), way * (HALF + 0.0095)), (WIDE - 0.13, WIDE + 0.0095), (low - 0.006, high),
                  IRONWORK, 0.003)  # fmt: skip
            rust(
                t,
                (max(way * HALF, way * (HALF - 0.15)), WIDE + 0.01, low),
                (-0.15, 0, 0),
                (0, 0, high - low),
                3.0,
            )
            studs(t, [(way * (HALF - a), WIDE + 0.01, z) for a in (0.04, 0.115) for z in (1.09, 1.225)], (0, 1, 0),
                    DARK_IRON, 0.013)  # fmt: skip
            studs(
                t,
                [(way * (HALF + 0.0095), WIDE - 0.08, z) for z in (1.09, 1.225)],
                (way, 0, 0),
                DARK_IRON,
                0.013,
            )
        for x in (-1.35, 0.0, 1.35):
            strap(
                t, (x - 0.045, x + 0.045), (low - 0.008, high - 0.01), bolts=[(x, 1.09), (x, 1.215)]
            )
        with t.fine():
            for x in (-1.9, -0.7, 0.7, 1.9):
                cleat = [(x - 0.07, WIDE + 0.03, 1.155), (x - 0.045, WIDE + 0.016, 1.14), (x + 0.045, WIDE + 0.016, 1.14),
                         (x + 0.07, WIDE + 0.03, 1.155)]  # fmt: skip
                t.pipe(cleat, 0.011, DARK_IRON, 6, 0.01)
    maker(t, 0.36, WIDE, 1.157)
    if bare_floor:
        floor(t, HALF - 0.09, inner, rng)
    return Bed(HALF - 0.12, inner - 0.02, high, DECK)


STAKES = (-2.125, -0.708, 0.708, 2.125)


def stakes(t: Train, high: float, paint: Paint, seed: float) -> None:
    """Iron stakes along both sides in cast sockets, and a bolster of oak across the deck between each two, for logs, planks,
    girders and cane."""
    for k, x in enumerate(STAKES):
        z = (DECK, DECK + 0.13)
        t.box((x - 0.095, x + 0.095), (-1.0, 1.0), (z[0], z[1] - 0.006), BRAKE_WOOD)
        with t.fine():
            plank(t, (x - 0.1, x + 0.1), (-1.006, 1.006), z, BRAKE_WOOD, seed + 11 * k, 0.45, 0.01)
        with t.both_sides():
            t.box((x - 0.075, x + 0.075), (WIDE - 0.02, WIDE + 0.052), (1.075, 1.25), CAST, 0.01)
            foot, tip = 0.036, 0.027
            rings = []
            for h, w in ((1.03, foot), (1.25, foot), (high - 0.03, tip), (high, 0.7 * tip)):
                y = WIDE + 0.016
                rings.append(
                    [(x - w, y - w, h), (x + w, y - w, h), (x + w, y + w, h), (x - w, y + w, h)]
                )
            t.loft(rings, IRONWORK)
            rust(t, (x + 0.026, WIDE + 0.048, 1.26), (-0.052, 0, 0), (0, 0, high - 1.3), 1.4)
            studs(
                t,
                [(x + a, WIDE + 0.052, z) for a in (-0.055, 0.055) for z in (1.1, 1.225)],
                (0, 1, 0),
                DARK_IRON,
                0.013,
            )
            with t.fine():
                t.pipe([(x + 0.03, WIDE + 0.03, high - 0.09), (x + 0.075, WIDE + 0.045, high - 0.13),
                        (x + 0.02, WIDE + 0.05, high - 0.17)], 0.006, DARK_IRON, 5, 0.01)  # fmt: skip


CAGE, BARS = 2.437, 14
"""How far a strong wagon's cage reaches along it, and how many bars it has between its corners on each side."""


def cage(t: Train, paint: Paint, trim: Paint, words: str, full: bool, seed: float) -> Bed:
    """A deck with a cage of iron bars bolted to it: corner posts and top rails in the metal the wagon carries, a gate with
    a lock in the middle of each side, and bars across its top."""
    bed = flat_deck(t, paint, full, seed)
    iron = Paint(paint.shaded(1.2).rgb, "iron")
    bar, low, top = iron.shaded(1.12), bed.z, bed.z + 1.04
    y, half = WIDE - 0.05, CAGE
    spots = [-half + 2 * half * k / BARS for k in range(BARS + 1)]
    ends = [-y + 2 * y * k / 6 for k in range(1, 6)]
    with t.faint(trim, 0.5):
        for x in spots[1:-1]:
            for s in (-1, 1):
                t.tube((x, s * y, low), (x, s * y, top), 0.021, bar, 8)
        for x in (-half, half):
            for v in ends:
                t.tube((x, v, low), (x, v, top), 0.021, bar, 8)
    middle = (low + top) / 2
    for z0, z1, paint_, deep in (
        (low - 0.01, low + 0.13, iron, 0.042),
        (middle - 0.035, middle + 0.035, iron, 0.03),
        (top - 0.055, top + 0.055, trim, 0.05),
    ):
        for s in (-1, 1):
            t.box((-half, half), (s * y - deep, s * y + deep), (z0, z1), paint_, 0.006)
            t.box((s * half - deep, s * half + deep), (-y, y), (z0, z1), paint_, 0.006)
    for x in (-half, half):
        for v in (-y, y):
            t.box(
                (x - 0.075, x + 0.075), (v - 0.058, v + 0.058), (low - 0.02, top + 0.1), trim, 0.01
            )
            t.box(
                (x - 0.095, x + 0.095),
                (v - 0.07, v + 0.07),
                (top + 0.1, top + 0.13),
                trim.shaded(1.1),
                0.008,
            )
            t.ball((x, v, top + 0.175), 0.055, trim.shaded(1.06), 12)
    for k in range(1, 5):
        x = -half + 2 * half * k / 5
        t.box((x - 0.03, x + 0.03), (-y, y), (top + 0.005, top + 0.045), iron, 0.004)
    with t.both_sides():
        gate = spots[6], spots[8]
        for x in gate:
            t.box(
                (x - 0.035, x + 0.035),
                (y - 0.036, y + 0.056),
                (low + 0.12, top - 0.05),
                iron.shaded(0.94),
                0.005,
            )
        t.box(
            (spots[7] - 0.13, spots[7] + 0.13),
            (y + 0.02, y + 0.052),
            (middle - 0.14, middle + 0.14),
            trim.shaded(0.92),
            0.006,
        )
        with t.fine():
            for z in (low + 0.25, top - 0.2):
                t.box(
                    (gate[0] - 0.02, gate[1] + 0.02),
                    (y + 0.034, y + 0.05),
                    (z - 0.026, z + 0.026),
                    iron,
                    0.004,
                )
                t.turned(
                    (gate[0], y + 0.062, z - 0.05),
                    (gate[0], y + 0.062, z + 0.05),
                    [(0, 0.017), (0.1, 0.017)],
                    DARK_IRON,
                    8,
                )
            t.turned(
                (spots[7], y + 0.052, middle + 0.02),
                (spots[7], y + 0.06, middle + 0.02),
                [(0, 0.026), (0.004, 0.024)],
                DARK_IRON,
                10,
            )
            t.box(
                (spots[7] - 0.007, spots[7] + 0.007),
                (y + 0.05, y + 0.0575),
                (middle - 0.05, middle + 0.01),
                DARK,
                0,
            )
            hasp = [
                (spots[7] - 0.05, middle - 0.14),
                (spots[7] + 0.05, middle - 0.14),
                (spots[7] + 0.05, middle - 0.24),
                (spots[7] - 0.05, middle - 0.24),
            ]
            t.sheet("side", hasp, (y + 0.03, y + 0.075), trim.shaded(1.05), bevel=0.006)
            t.pipe([(spots[7] - 0.032, y + 0.052, middle - 0.14), (spots[7] - 0.03, y + 0.052, middle - 0.075), (spots[7] + 0.03, y + 0.052, middle - 0.075),
                    (spots[7] + 0.032, y + 0.052, middle - 0.14)], 0.01, STEEL, 7, 0.025)  # fmt: skip
            t.bar(
                [(-half + 0.08, y + 0.034, low + 0.14), (spots[6] - 0.05, y + 0.034, top - 0.07)],
                0.01,
                0.045,
                iron.shaded(0.92),
            )
            t.bar(
                [(spots[8] + 0.05, y + 0.034, top - 0.07), (half - 0.08, y + 0.034, low + 0.14)],
                0.01,
                0.045,
                iron.shaded(0.92),
            )
        for z in (low + 0.06, middle, top):
            deep = 0.042 if z < middle else 0.03 if z == middle else 0.05
            studs(
                t,
                [(x, y + deep, z) for x in spots[1:-1]],
                (0, 1, 0),
                (DARK_IRON if z < top else trim.shaded(0.7)),
                0.013,
            )
        studs(
            t,
            [
                (x + a, y + 0.058, z)
                for x in (-half, half)
                for a in (-0.045, 0.045)
                for z in (low + 0.05, middle, top)
            ],
            (0, 1, 0),
            trim.shaded(0.7),
            0.013,
        )
        for x in (spots[2], spots[12]):
            rust(t, (x, y + 0.043, low), (0.6, 0, 0), (0, 0, 0.12), 2.0)
    with t.fine():
        for s, side in ((-1, "right"), (1, "left")):
            plate = (y + 0.05) * s
            t.box(
                (-0.36, 0.36),
                tuple(sorted((plate, plate + s * 0.014))),
                (top - 0.055, top + 0.05),
                DARK_IRON,
                0.004,
            )
            t.lettering(
                words,
                side,
                plate + s * 0.014,
                (0, top - 0.002),
                0.062,
                trim.shaded(1.1),
                "slab",
                0.56,
                depth=0.004,
                curves=2,
            )
        for x in (-half, half):
            for v in ends:
                studs(
                    t,
                    [
                        (x + math.copysign(d, x), v, z)
                        for z, d in ((low + 0.06, 0.042), (top, 0.05))
                    ],
                    (math.copysign(1, x), 0, 0),
                    DARK_IRON,
                    0.012,
                )
    return Bed(2.265, 0.878, bed.z, bed.floor)


@dataclass(frozen=True)
class Fence:
    """What stands round animals: how high it is over the deck, where its rails lie, and how high a second deck, if any."""

    high: float
    rails: tuple[float, ...]
    above: float = 0.0


def pen(t: Train, paint: Paint, fence: Fence, full: bool, seed: float) -> Bed:
    """A deck with rails round it on posts in iron sockets, a gate in the middle of each side, and for small animals a
    second deck and pickets between the posts. Straw lies on the floor."""
    bed = flat_deck(t, paint, full, seed)
    rng = random.Random(int(seed * 53))
    half, low, top = 2.668, bed.z, bed.z + fence.high
    y0, y1 = WIDE - 0.07, WIDE - 0.032
    posts = [-half + 0.05, -1.62, -0.6, 0.6, 1.62, half - 0.05]

    def board(
        x: tuple[float, float], y: tuple[float, float], z: tuple[float, float], tone: Paint
    ) -> None:
        t.box(
            (x[0] + 0.007, x[1] - 0.007),
            (y[0] + 0.007, y[1] - 0.007),
            (z[0] + 0.007, z[1] - 0.007),
            tone.towards(BARE, 0.16),
        )
        with t.fine():
            plank(t, x, y, z, tone, rng.uniform(0, 90))

    wide = 0.115
    for s in (-1, 1):
        inner = tuple(sorted((s * y0, s * y1)))
        outer = tuple(sorted((s * (WIDE - 0.066), s * (WIDE + 0.006))))
        for x in posts:
            board(
                (x - 0.05, x + 0.05),
                outer,
                (low - 0.2, top + 0.045),
                paint.shaded(0.86).varied(rng, 0.06),
            )
        for z in fence.rails:
            for a, b in (
                (-half, posts[2] + 0.05),
                (posts[2] + 0.055, posts[3] - 0.055),
                (posts[3] - 0.05, half),
            ):
                board((a, b), inner, (low + z, low + z + wide), paint.varied(rng, 0.1).shaded(1.04))
        if fence.above:
            for a, b in pairwise(posts):
                n = 5
                for k in range(1, n):
                    x = a + (b - a) * k / n
                    with t.faint(BARE, 0.7):
                        t.box(
                            (x - 0.022, x + 0.022),
                            tuple(sorted((s * (WIDE - 0.064), s * (WIDE - 0.036)))),
                            (low, top - 0.02),
                            paint.varied(rng, 0.1).shaded(1.1),
                            0.004,
                        )
    for way in (-1, 1):
        x = tuple(sorted((way * half, way * (half - 0.04))))
        for z in fence.rails:
            board(x, (-WIDE + 0.03, WIDE - 0.03), (low + z, low + z + wide), paint.varied(rng, 0.1))
        for v in (-0.38, 0.38):
            board(
                tuple(sorted((way * (half + 0.004), way * (half + 0.045)))),
                (v - 0.05, v + 0.05),
                (low - 0.06, top + 0.02),
                paint.shaded(0.9),
            )
        with t.fine():
            a, b = low + fence.rails[0] + 0.06, top - 0.05
            for flip in (-1, 1):
                t.bar(
                    [
                        (way * (half + 0.012), flip * 0.98, a),
                        (way * (half + 0.012), flip * 0.44, b),
                    ],
                    0.02,
                    0.07,
                    paint.shaded(0.84),
                )
    with t.both_sides():
        for x in posts:
            t.box(
                (x - 0.065, x + 0.065),
                (WIDE - 0.02, WIDE + 0.02),
                (low - 0.19, low - 0.03),
                CAST,
                0.006,
            )
            t.box(
                (x - 0.054, x + 0.054),
                (WIDE - 0.07, WIDE + 0.011),
                (top + 0.042, top + 0.056),
                IRONWORK,
                0.003,
            )
        studs(
            t,
            [(x + a, WIDE + 0.02, low - 0.11) for x in posts for a in (-0.045, 0.045)],
            (0, 1, 0),
            DARK_IRON,
            0.013,
        )
        studs(
            t,
            [
                (x, WIDE + 0.007, low + z + wide / 2 + d)
                for x in posts
                for z in fence.rails
                for d in (-0.025, 0.025)
            ],
            (0, 1, 0),
            DARK_IRON,
            0.01,
        )
        with t.fine():
            for z in (fence.rails[0], fence.rails[-1]):
                h = low + z + wide / 2
                t.box(
                    (posts[2] - 0.045, posts[2] + 0.4),
                    (WIDE + 0.005, WIDE + 0.013),
                    (h - 0.024, h + 0.024),
                    IRONWORK,
                    0.003,
                )
                t.turned(
                    (posts[2] + 0.062, WIDE + 0.018, h - 0.04),
                    (posts[2] + 0.062, WIDE + 0.018, h + 0.04),
                    [(0, 0.014), (0.08, 0.014)],
                    DARK_IRON,
                    8,
                )
                for k in range(3):
                    studs(
                        t,
                        [(posts[2] + 0.14 + 0.1 * k, WIDE + 0.013, h)],
                        (0, 1, 0),
                        DARK_IRON,
                        0.01,
                    )
            h = low + fence.rails[-1] + wide / 2
            t.box(
                (posts[3] - 0.2, posts[3] + 0.06),
                (WIDE + 0.006, WIDE + 0.016),
                (h - 0.02, h + 0.02),
                IRONWORK,
                0.003,
            )
            t.links(
                [
                    (posts[3] + 0.02 - 0.012 * (k % 2), WIDE + 0.03, h - 0.01 - 0.035 * k)
                    for k in range(7)
                ],
                DARK_IRON,
                0.05,
                0.005,
                plain=True,
            )
    if fence.above:
        z, floor = low + fence.above, Paint((150, 122, 90), "matte")
        t.box(
            (-half + 0.04, half - 0.04),
            (-y0, y0),
            (z - 0.045, z - 0.004),
            floor.shaded(1.04),
        )
        with t.fine():
            n = 9
            for k in range(n):
                v = -y0 + 2 * y0 * k / n
                plank(
                    t,
                    (-half + 0.04, half - 0.04),
                    (v + 0.004, v + 2 * y0 / n - 0.004),
                    (z - 0.05, z),
                    floor.varied(rng, 0.12),
                    rng.uniform(0, 90),
                    0.2,
                )
        for x in posts[1:-1]:
            t.box(
                (x - 0.045, x + 0.045), (-y1, y1), (z - 0.13, z - 0.046), paint.shaded(0.74), 0.004
            )
    return Bed(half - 0.09, y0 - 0.02, bed.z, bed.floor)
