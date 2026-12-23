"""What goods travel in, and the shapes they lie in: sacks, casks, cases, baskets, bales, bottles, heaps and sheets.

Sizes and colours follow the old game's loads (`wagon_loads.py`), each thing drawn as a real one is made: a cask of staves
in iron hoops, a basket woven, a case of boards with its battens and nails. Whatever is random comes from the `rng` a load
is given, so a wagon always comes out the same.

What shows from afar goes into a model's body and what only a close look finds into its fine layer, laid just over it.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

from mathutils import Vector, noise
from train_kit import Paint, Train, grain, patches
from wagon_kit import DARK, DARK_IRON, Bed, marks

PALE_JUTE = Paint((214, 188, 140), "matte")
STRAW = Paint((222, 190, 104), "matte")
WICKER = Paint((176, 128, 70), "matte")
CRATE = Paint((196, 154, 98), "matte")
DARK_WOOD = Paint((110, 74, 46), "matte")
OAK = Paint((164, 112, 62), "matte")
PALE_OAK = Paint((204, 160, 100), "matte")
HOOP = Paint((84, 78, 76), "iron")
ROPE = Paint((206, 178, 126), "matte")
TIN = Paint((206, 210, 212), "metal")
BRASS = Paint((214, 168, 70), "metal")
LEAF = Paint((84, 138, 52), "matte")
DARK_LEAF = Paint((56, 104, 44), "matte")
ICE = Paint((226, 238, 244), "gloss")
LINEN = Paint((226, 216, 194), "matte")
INK = Paint((58, 46, 38), "matte")

Of = Callable[[int, int], Paint]
"""The paint of each face of a skin, by its band and its side."""


def frame(axis: Sequence[float]) -> tuple[Vector, Vector, Vector]:
    """A way, and two across it: the first upwards or, for an upright one, forwards."""
    way = Vector(axis).normalized()
    up = Vector((1, 0, 0)) if abs(way.z) > 0.99 else Vector((0, 0, 1))
    first = (up - way * up.dot(way)).normalized()
    return way, first, way.cross(first)


def skin(
    t: Train,
    rings: Sequence[Sequence[Sequence[float]]],
    paint: Paint | Sequence[Paint] | Of,
    foot: Paint | None = None,
    top: Paint | None = None,
    closed: bool = True,
) -> None:
    """A skin over rings of as many points each, anticlockwise as one looks back along them, every band or face in a paint
    of its own. `foot` and `top` close its ends."""
    rows = [[Vector(p) for p in ring] for ring in rings]
    of = paint
    if isinstance(paint, Paint):
        of = lambda k, i: paint
    elif not callable(paint):
        of = lambda k, i: paint[k]
    n = len(rows[0])
    for k, (here, there) in enumerate(pairwise(rows)):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            corners = []
            for p in (here[i], here[j], there[j], there[i]):
                if not corners or (p - corners[-1]).length > 1e-5:
                    corners.append(p)
            if len(corners) > 2 and (corners[0] - corners[-1]).length < 1e-5:
                corners.pop()
            if len(corners) > 2:
                t.face(corners, of(k, i))
    if foot:
        t.face(rows[0][::-1], foot)
    if top:
        t.face(rows[-1], top)


def lathe(
    t: Train,
    at: Sequence[float],
    profile: Sequence[tuple[float, float]],
    paint: Paint | Sequence[Paint] | Of,
    sides: int = 14,
    top: Paint | None = None,
    turn: float = 0.0,
    lean: tuple[float, float] = (0.0, 0.0),
    shape: Callable[[float, float], float] | None = None,
) -> None:
    """A round thing standing at a spot, its profile (height, radius) from its foot up. `shape` makes it less than round: it
    gives by how much the radius grows at an angle and a height."""
    foot = Vector(at)
    rings = []
    for h, r in profile:
        middle = foot + Vector((lean[0] * h, lean[1] * h, h))
        ring = []
        for i in range(sides):
            a = turn + math.tau * i / sides
            by = r * (shape(a, h) if shape else 1.0)
            ring.append(middle + Vector((math.cos(a) * by, math.sin(a) * by, 0)))
        rings.append(ring)
    skin(t, rings, paint, top=top)


def squarish(power: float = 3.0) -> Callable[[float, float], float]:
    """A plan between a circle and a square, for `lathe`."""
    return lambda a, h: (abs(math.cos(a)) ** power + abs(math.sin(a)) ** power) ** (-1 / power)


def ball(
    t: Train, at: Sequence[float], r: float, paint: Paint, sides: int = 8, rows: int = 3, squash: float = 1.0,
    shape: Callable[[float, float], float] | None = None,
) -> None:  # fmt: skip
    """The upper half of a round thing and a little below it: an apple, a potato, an egg, as it shows in a heap."""
    turns = [math.radians(-28 + 118 * k / rows) for k in range(rows)]
    profile = [(r * squash * math.sin(a), r * math.cos(a)) for a in turns] + [(r * squash, 0.0)]
    with t.soft():
        lathe(t, at, profile, paint, sides, turn=at[0] * 40, shape=shape)


def bead(
    t: Train,
    at: Vector,
    out: Vector,
    r: float,
    paint: Paint,
    turn: float,
    long: float = 1.5,
    high: float = 0.8,
) -> None:
    """A grain, a bean or a chip on a surface: a low pyramid."""
    _, first, second = frame(out)
    ring = []
    for k in range(4):
        a = turn + math.tau * k / 4
        u, v = math.cos(a - turn) * r * long, math.sin(a - turn) * r
        ring.append(
            at
            + first * (u * math.cos(turn) - v * math.sin(turn))
            + second * (u * math.sin(turn) + v * math.cos(turn))
        )
    tip = at + out * r * high
    for k in range(4):
        t.face(
            [ring[k], ring[(k + 1) % 4], tip],
            paint,
            (ring[k] + ring[(k + 1) % 4]) / 2 - at + out * 0.3 * r,
        )


def spike(t: Train, foot: Vector, tip: Vector, r: float, paint: Paint) -> None:
    """A stalk, a wick or a thorn: three thin faces that meet at its tip."""
    _, first, second = frame(tip - foot)
    ring = [foot + (first * math.cos(a) + second * math.sin(a)) * r for a in spun(3)]
    for k in range(3):
        t.face([ring[k], ring[(k + 1) % 3], tip], paint, (ring[k] + ring[(k + 1) % 3]) / 2 - foot)


def cord(
    t: Train,
    line: Sequence[Sequence[float]],
    r: float,
    paint: Paint = ROPE,
    sides: int = 5,
    closed: bool = False,
) -> None:
    """A rope or a string, lighter and darker by turns like its twist."""
    spots = [Vector(p) for p in line]
    with t.tinted(lambda p: 1.0 + 0.2 * math.sin(47.0 * p.x + 61.0 * p.y + 53.0 * p.z)):
        t.pipe(spots, r, paint, sides, 0.0, closed)


def twisted(
    t: Train, line: Sequence[Sequence[float]], r: float, paint: Paint = ROPE, turns: float | None = None, strands: int = 3
) -> None:  # fmt: skip
    """A thick rope of a few strands."""
    spots = [Vector(p) for p in line]
    pitch = turns or 7 * r
    for k in range(strands):
        strand, passed = [], 0.0
        for i, p in enumerate(spots):
            _, first, second = frame(spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)])
            a = math.tau * (passed / pitch + k / strands)
            strand.append(p + (first * math.cos(a) + second * math.sin(a)) * 0.52 * r)
            if i + 1 < len(spots):
                passed += (spots[i + 1] - p).length
        with t.soft():
            t.pipe(strand, 0.6 * r, paint.shaded((1.0, 0.86, 1.1)[k]), 3, 0.0)


def drape(points: Sequence[Sequence[float]], sag: float, n: int = 8) -> list[Vector]:
    """A line hanging between two spots."""
    a, b = Vector(points[0]), Vector(points[-1])
    return [
        a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)
    ]


# Heaps


def top_of(
    bed: Bed,
    rise: float,
    edge: float = 0.0,
    power: float = 2.2,
    seed: float = 0.0,
    rough: float = 0.05,
) -> Callable[[float, float], float]:
    """How high a heap stands at (x, y): `rise` over the edge of its bed in the middle, coming down to it all round."""

    def top(x: float, y: float) -> float:
        u, v = abs(x - bed.x) / bed.half, abs(y) / bed.wide
        crown = max(0.0, 1 - min(1.0, u) ** (power * 1.6)) * max(0.0, 1 - min(1.0, v) ** power)
        wave = (
            noise.noise(Vector((x * 1.7 + seed, y * 1.9, seed)))
            * rough
            * 2.4
            * min(1.0, 2.5 * crown)
        )
        return bed.z + edge + rise * crown**0.8 + wave

    return top


def ridge(
    bed: Bed, rise: float, edge: float = 0.0, seed: float = 0.0, rough: float = 0.05
) -> Callable[[float, float], float]:
    """How high a heap of something loose stands at (x, y): it slopes up from all its edges to a crest along the wagon."""

    def top(x: float, y: float) -> float:
        side = max(0.001, bed.wide - math.sqrt(y * y + 0.025))
        end = max(0.001, bed.half - abs(x - bed.x))
        far = (side**-4 + end**-4) ** -0.25
        crest = noise.noise(Vector((x * 1.1 + seed, y * 0.8, seed)))
        lumps = noise.noise(Vector((x * 2.6, y * 2.6 + seed, seed)))
        return (
            bed.z
            + edge
            + rise * far / bed.wide * (1 + 0.4 * crest)
            + rough * lumps * min(1.0, 4 * far)
        )

    return top


def mound(
    t: Train,
    bed: Bed,
    top: Callable[[float, float], float],
    paint: Paint,
    step: float = 0.14,
    rough: float = 0.0,
    seed: float = 0.0,
    tones: float = 0.18,
    grains: float = 0.22,
    near: Paint | None = None,
) -> None:
    """The skin of a heap, down to under the edge of its bed. What it is made of lies over it only up close, and the shade
    between the pieces is then `near`; from afar the skin alone has the colour of them all."""
    nx, ny = max(3, round(2 * bed.half / step)), max(3, round(2 * bed.wide / step))

    def at(i: int, j: int) -> Vector:
        x = bed.x + bed.half * (2 * i / nx - 1)
        y = bed.wide * (2 * j / ny - 1)
        lift = (
            rough * noise.noise(Vector((x * 9 + seed, y * 9, seed)))
            if 0 < i < nx and 0 < j < ny
            else 0
        )
        return Vector((x, y, top(x, y) + lift))

    with t.tinted(patches(grains, tones, seed)):
        for i in range(nx):
            for j in range(ny):
                piece = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
                t.face(piece, paint, (0, 0, 1))
                if near:
                    with t.fine():
                        t.face([p + Vector((0, 0, 0.005)) for p in piece], near, (0, 0, 1))


def slope(top: Callable[[float, float], float], x: float, y: float) -> Vector:
    """Which way a heap faces at a spot."""
    d = 0.03
    dx = (top(x + d, y) - top(x - d, y)) / (2 * d)
    dy = (top(x, y + d) - top(x, y - d)) / (2 * d)
    return Vector((-dx, -dy, 1)).normalized()


def scattered(
    bed: Bed, step: float, rng: random.Random, loose: float = 0.9
) -> list[tuple[float, float]]:
    """Spots strewn over a bed about a `step` apart, none two on top of each other."""
    nx, ny = max(1, round(2 * bed.half / step)), max(1, round(2 * bed.wide / step))
    spots = []
    for i in range(nx):
        for j in range(ny):
            u = (i + 0.5 + loose * (rng.random() - 0.5)) / nx
            v = (j + 0.5 + loose * (rng.random() - 0.5)) / ny
            spots.append((bed.x + bed.half * (2 * u - 1), bed.wide * (2 * v - 1)))
    rng.shuffle(spots)
    return spots


def rocks(
    t: Train,
    bed: Bed,
    top: Callable[[float, float], float],
    paints: Sequence[Paint],
    lump: tuple[float, float],
    rng: random.Random,
    spread: float = 0.8,
    small: float = 0.8,
) -> None:
    """A heap of broken stone: lumps over ground of the same, and between them, seen only close to, the small ones."""
    step = sum(lump) / 2 * spread
    low = lambda x, y: top(x, y) - lump[0] * 0.45
    mound(t, bed, low, paints[0].shaded(0.52), max(0.16, step), 0.03, rng.uniform(0, 50))

    def lay(x: float, y: float, r: float, paint: Paint) -> None:
        start = len(t.faces)
        t.lump((x, y, top(x, y) - r * 0.15), r, paint, rng)
        t.faces[start:] = [
            face for face in t.faces[start:] if any(p.z > low(p.x, p.y) - 0.004 for p in face[0])
        ]

    for x, y in scattered(bed, step, rng):
        r = rng.uniform(*lump) / 2
        lay(min(bed.x + bed.half - r * 0.8, max(bed.x - bed.half + r * 0.8, x)), max(-bed.wide + r * 0.8, min(bed.wide - r * 0.8, y)),
            r, rng.choice(paints).varied(rng, 0.14))  # fmt: skip
    if small:
        with t.fine():
            for x, y in scattered(bed, step * 0.62, rng):
                if rng.random() < small:
                    lay(
                        x, y, rng.uniform(0.2, 0.42) * lump[0], rng.choice(paints).varied(rng, 0.16)
                    )


# Bags and baskets


def woolly(scale: float, seed: float) -> Callable[[Vector], float]:
    """How far wool stands out at a spot: from 0 in the creases between its locks to 1 on top of them."""

    def by(p: Vector) -> float:
        q = p * scale + Vector((seed, 2.3 * seed, 0))
        return (
            0.7 * min(1.0, abs(noise.noise(q)) / 0.3) ** 0.6
            + 0.3 * min(1.0, abs(noise.noise(q * 2.3)) / 0.3) ** 0.6
        )

    return by


def dome(
    t: Train,
    at: Sequence[float],
    r: float,
    rise: float,
    paints: Sequence[Paint],
    rng: random.Random,
    size: float = 0.018,
    sides: int = 14,
    share: float = 0.7,
    long: float = 1.5,
    high: float = 0.8,
    ground: float = 0.66,
) -> None:
    """A small heap in the mouth of a sack or a basket, strewn close to with grains of a `size`."""
    x, y, z = at
    level = lambda far: rise * max(0.0, 1 - (far / r) ** 2)
    profile = [(level(r * s) - 0.2 * size, r * s) for s in (1.0, 0.8, 0.55, 0.28)] + [
        (rise - 0.2 * size, 0.0)
    ]
    tones = [
        [rng.choice(paints).varied(rng, 0.12).shaded(0.86) for _ in range(sides)] for _ in profile
    ]
    with t.soft():
        turn = rng.uniform(0, 6)
        lathe(t, at, profile, lambda k, i: tones[k][i], sides, turn=turn)
        with t.fine():
            lathe(
                t,
                at,
                [(h + 0.004, far) for h, far in profile],
                paints[0].shaded(ground).as_("matte"),
                sides,
                turn=turn,
            )
    with t.fine(), t.soft():
        for far, a in strewn(int(share * (r / size) ** 2), r * 0.97, rng):
            p = Vector((x + far * math.cos(a), y + far * math.sin(a), z + level(far)))
            out = Vector(
                (2 * rise * far * math.cos(a) / r**2, 2 * rise * far * math.sin(a) / r**2, 1)
            ).normalized()
            bead(
                t,
                p,
                out,
                size * rng.uniform(0.8, 1.2),
                rng.choice(paints).varied(rng, 0.12),
                rng.uniform(0, 6),
                long,
                high,
            )


def strewn(n: int, r: float, rng: random.Random) -> list[tuple[float, float]]:
    """Spots all over a round place, as far from its middle and at an angle: evenly, with no bare patches."""
    return [
        (
            r * math.sqrt((k + rng.uniform(0.2, 0.8)) / n),
            2.39996 * k + rng.uniform(-0.9, 0.9) / math.sqrt(k + 1),
        )
        for k in range(n)
    ]


def sack(
    t: Train,
    at: Sequence[float],
    r: float,
    high: float,
    paint: Paint,
    rng: random.Random,
    inside: Sequence[Paint] = (),
    size: float = 0.018,
    rise: float = 0.14,
    words: str = "",
    ink: Paint = INK,
    face: float | None = None,
    stripes: Paint | None = None,
    share: float = 0.7,
    long: float = 1.5,
) -> None:
    """A sack: standing open with its mouth rolled down round a heap of what is `inside`, or tied up with string."""
    a, b, turn = rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(0, 6)
    square = squarish(2.5)

    def shape(angle: float, h: float) -> float:
        up = h / high
        return (
            (square(angle - turn, h) - 1) * max(0.15, 1 - 1.1 * up) * 0.8
            + 1.0
            + 0.035 * up * math.sin(3 * angle + a)
            + 0.03 * up * up * math.sin(8 * angle + b)
        )

    if inside:
        body = [
            (0, 0.8),
            (0.05, 0.95),
            (0.2, 1.03),
            (0.42, 1.02),
            (0.63, 0.95),
            (0.8, 0.89),
            (0.89, 0.9),
        ]
        rim = [(0.92, 0.99), (0.965, 1.015), (1.0, 0.97), (0.985, 0.87), (0.93, 0.83)]
    else:
        body = [
            (0, 0.8),
            (0.05, 0.95),
            (0.2, 1.04),
            (0.42, 1.03),
            (0.6, 0.94),
            (0.72, 0.75),
            (0.8, 0.45),
            (0.83, 0.27),
        ]
        rim = [(0.86, 0.25), (0.93, 0.42), (1.0, 0.56), (0.98, 0.3), (0.9, 0.1)]
    profile = [(h * high, s * r) for h, s in body + rim]
    paints = [paint] * (len(body) - 1) + [paint.shaded(1.06)] * len(rim)
    if stripes:
        for k in (2, 3):
            paints[k] = stripes
    with t.tinted(patches(0.16, 0.17, rng.uniform(0, 50))):
        lathe(t, at, profile, paints, 16, shape=shape, top=None if inside else paint.shaded(0.7))
    x, y, z = at
    if inside:
        dome(t, (x, y, z + 0.945 * high), 0.85 * r, rise, inside, rng, size, share=share, long=long)
    with t.fine():
        if not inside:
            for k in range(3):
                h = (0.822 + 0.016 * k) * high
                ring = [
                    (x + 0.29 * r * math.cos(c), y + 0.29 * r * math.sin(c), z + h) for c in spun(9)
                ]
                cord(t, ring, 0.009, ROPE.shaded(0.8), 4, True)
        side = face if face is not None else rng.uniform(0, 6)
        seam = side + math.pi * 0.62
        for k in range(9):
            h = (0.1 + 0.075 * k) * high
            c, s = math.cos(seam), math.sin(seam)
            far = profile_at(profile, h) * shape(seam, h) + 0.002
            p = Vector((x + far * c, y + far * s, z + h))
            along = Vector((-s, c, 0.25)) * 0.016
            t.face([p - along - Vector((0, 0, 0.004)), p + along - Vector((0, 0, 0.004)), p + along + Vector((0, 0, 0.004)),
                    p - along + Vector((0, 0, 0.004))], paint.shaded(0.62), (c, s, 0))  # fmt: skip
        if words:
            stencil(t, words, (x, y, z), lambda angle, h: profile_at(profile, h) * shape(angle, h), side, 0.42 * high,
                    0.13 * high, ink, 1.2 * r)  # fmt: skip


def spun(n: int, start: float = 0.0) -> list[float]:
    return [start + math.tau * i / n for i in range(n)]


def profile_at(profile: Sequence[tuple[float, float]], h: float) -> float:
    """How wide a profile is at a height."""
    for (h0, r0), (h1, r1) in pairwise(profile):
        if h0 <= h <= h1:
            return r0 + (r1 - r0) * (h - h0) / max(1e-6, h1 - h0)
    return profile[-1][1]


def stencil(
    t: Train,
    words: str,
    at: Sequence[float],
    radius: Callable[[float, float], float],
    side: float,
    z: float,
    tall: float,
    ink: Paint,
    length: float | None = None,
    font: str = "slab",
) -> None:
    """Words round a sack, a jar or a barrel standing at a spot, about an angle `side` round it."""
    x, y, foot = at

    def by(p: Vector) -> Vector:
        near = radius(side, p.z)
        a = side - p.x / near
        far = radius(a, p.z) + p.y + 0.003
        return Vector((x + far * math.cos(a), y + far * math.sin(a), foot + p.z))

    with t.fine(), t.bent(by):
        t.lettering(words, "left", 0.0, (0, z), tall, ink, font, min(length, 0.75 * tall * len(words)) if length else None,
                    depth=0.001, curves=2)  # fmt: skip


def basket(
    t: Train,
    at: Sequence[float],
    r: float,
    high: float,
    paint: Paint,
    rng: random.Random,
    handles: bool = True,
    rows: int = 5,
) -> None:
    """A round wicker basket: osiers woven in and out of its stakes, a plaited rim and two handles."""
    wide = lambda h: r * (0.8 + 0.2 * (h / high) ** 0.8)
    x, y, z = at
    with t.tinted(patches(0.15, 0.12, rng.uniform(0, 50))):
        lathe(t, at, [(h * high, wide(h * high) - 0.006) for h in (0.0, 0.4, 0.92)] + [(high, r), (high, r - 0.03), (0.8 * high, r - 0.035)],
              [paint.shaded(0.9)] * 2 + [paint.shaded(1.1)] * 3, 14)  # fmt: skip
    sides, start = 22, rng.uniform(0, 6)
    with t.fine():
        rings = []
        for k in range(2 * rows + 1):
            h = 0.9 * high * k / (2 * rows)
            ring = []
            for i, a in enumerate(spun(sides, start)):
                weave = 0.007 * (1 if (i + k // 2) % 2 else -0.55) if k % 2 else -0.003
                far = wide(h) + weave + 0.004
                ring.append((x + far * math.cos(a), y + far * math.sin(a), z + h))
            rings.append(ring)
        tones = [paint.varied(rng, 0.16) for _ in range(sides * 2)]
        skin(
            t,
            rings,
            lambda k, i: tones[(i * 5 + k * 3) % len(tones)].shaded(
                1.12 if (i + k // 2) % 2 else 0.8
            ),
        )
        rim = [
            (x + (r + 0.002) * math.cos(a), y + (r + 0.002) * math.sin(a), z + high + 0.004)
            for a in spun(20, start)
        ]
        twisted(t, [*rim, rim[0]], 0.024, paint.shaded(1.08), 0.16, 2)
        for a in (start, start + math.pi) if handles else ():
            c, s = math.cos(a), math.sin(a)
            loop = []
            for k in range(7):
                b = math.pi * k / 6
                along, up = 0.085 * math.cos(b), 0.075 * math.sin(b)
                loop.append(
                    (
                        x + (r + 0.012 * math.sin(b)) * c - along * s,
                        y + (r + 0.012 * math.sin(b)) * s + along * c,
                        z + high + up,
                    )
                )
            cord(t, loop, 0.012, paint.shaded(0.94), 4)


def fruit(
    t: Train,
    at: Sequence[float],
    reach: float,
    rise: float,
    r: float,
    paints: Sequence[Paint],
    rng: random.Random,
    leaf: Paint | None = None,
    stalk: Paint | None = None,
    squash: float = 0.92,
) -> None:
    """Round fruit heaped in a round mouth, laid as they lie: in rings, close together."""
    x, y, z = at
    level = lambda far: rise * max(0.0, 1 - (far / reach) ** 2)
    sides = 14
    profile = [(level(reach * s) - 0.57 * r, reach * s) for s in (1.0, 0.72, 0.4)] + [
        (rise - 0.57 * r, 0.0)
    ]
    tones = [
        [rng.choice(paints).varied(rng, 0.14).shaded(0.88) for _ in range(sides)] for _ in profile
    ]
    lathe(t, at, profile, lambda k, i: tones[k][i], sides)
    with t.fine():
        gaps = [(h + 0.004, far) for h, far in profile]
        lathe(t, at, gaps, paints[0].shaded(0.5).as_("matte"), sides)
        for x0, y0 in packed(reach - 0.75 * r, 1.86 * r, rng):
            far = math.hypot(x0, y0)
            p = (x + x0, y + y0, z + level(far) - 0.12 * r + rng.uniform(-0.12, 0.12) * r)
            size = r * rng.uniform(0.9, 1.08)
            paint = rng.choice(paints).varied(rng, 0.1)
            ball(t, p, size, paint, 6, 2, squash)
            if stalk and rng.random() < 0.7:
                tip = Vector(p) + Vector(
                    (rng.uniform(-0.3, 0.3) * r, rng.uniform(-0.3, 0.3) * r, squash * size)
                )
                spike(t, tip - Vector((0, 0, 0.004)), tip + Vector((0, 0, 0.02)), 0.0045, stalk)
            if leaf and rng.random() < 0.16:
                blade(
                    t,
                    Vector(p) + Vector((0, 0, squash * size)),
                    rng.uniform(0, 6),
                    1.5 * r,
                    0.7 * r,
                    leaf.varied(rng, 0.2),
                    0.3,
                )


def packed(reach: float, step: float, rng: random.Random) -> list[tuple[float, float]]:
    """Middles of round things lying close in a circle: one in the middle and rings round it."""
    spots = [(rng.uniform(-0.1, 0.1) * step, rng.uniform(-0.1, 0.1) * step)]
    rings = max(1, round(reach / step))
    for k in range(1, rings + 1):
        far = reach * k / rings
        n = max(4, int(math.tau * far / step))
        start = rng.uniform(0, 6)
        spots += [(far * math.cos(a), far * math.sin(a)) for a in spun(n, start)]
    return spots


def blade(
    t: Train,
    at: Vector,
    turn: float,
    long: float,
    wide: float,
    paint: Paint,
    rise: float = 0.3,
    droop: float = 0.4,
) -> None:
    """A leaf: two halves folded along its middle, rising from its stalk and drooping at its tip."""
    way, aside = (
        Vector((math.cos(turn), math.sin(turn), 0)),
        Vector((-math.sin(turn), math.cos(turn), 0)),
    )
    line = [
        at + way * long * s + Vector((0, 0, long * (rise * s - droop * s * s)))
        for s in (0.0, 0.35, 0.7, 1.0)
    ]
    for side in (-1, 1):
        edge = [
            line[k] + aside * side * wide / 2 * w + Vector((0, 0, 0.12 * wide * w))
            for k, w in ((1, 1.0), (2, 0.75))
        ]
        tone = paint.shaded(1.0 if side > 0 else 0.86)
        t.face([line[0], line[1], edge[0]], tone, (0, 0, 1))
        t.face([line[1], line[2], edge[1], edge[0]], tone, (0, 0, 1))
        t.face([line[2], line[3], edge[1]], tone, (0, 0, 1))


# Casks


def round_boards(
    t: Train,
    at: Vector,
    u: Vector,
    v: Vector,
    r: float,
    n: int,
    paint: Paint,
    rng: random.Random,
    gap: float = 0.0022,
) -> None:
    """A round lid or head of `n` boards side by side along u, facing u x v, over the dark of the gaps between them."""
    out = u.cross(v)
    disc = [at + u * r * math.cos(a) + v * r * math.sin(a) for a in spun(20)]
    t.face(disc, DARK, out)
    for k in range(n):
        low, high = -r + 2 * r * k / n + gap, -r + 2 * r * (k + 1) / n - gap
        cuts = [low + (high - low) * i / 3 for i in range(4)]
        near = [at + u * c - v * math.sqrt(max(1e-8, r * r - c * c)) * 0.997 for c in cuts]
        far = [at + u * c + v * math.sqrt(max(1e-8, r * r - c * c)) * 0.997 for c in cuts]
        with t.tinted(grain(v, 0.16, rng.uniform(0, 50))):
            t.face([p + out * 0.002 for p in near + far[::-1]], paint.varied(rng, 0.09), out)


def cask(
    t: Train,
    a: Sequence[float],
    b: Sequence[float],
    r: float,
    wood: Paint,
    head: Paint,
    rng: random.Random,
    hoop: Paint = HOOP,
    staves: int = 16,
    fat: float = 0.16,
    hoops: Sequence[tuple[float, float]] = ((0.0, 0.05), (0.13, 0.04), (0.29, 0.042)),
    bung: bool = True,
    proud: float = 0.005,
    boards: int = 5,
) -> None:
    """A barrel from its one head to the other: staves each of its own shade, iron hoops, and heads of boards set in from the
    ends of the staves. `hoops` gives how far each lies from an end, and how wide it is, the last pair wide enough to see
    from afar."""
    foot, far = Vector(a), Vector(b)
    long = (far - foot).length
    way, first, second = frame(far - foot)
    start = rng.uniform(0, 1)
    wide = lambda s: r * (1 - fat * (2 * s - 1) ** 2)

    def at(s: float, i: float, out: float = 0.0) -> Vector:
        turn = math.tau * (i + start) / staves
        return (
            foot
            + way * long * s
            + (first * math.cos(turn) + second * math.sin(turn)) * (wide(s) + out)
        )

    cuts = [0.0, 0.14, 0.31, 0.5, 0.69, 0.86, 1.0]
    tones = [wood.varied(rng, 0.09) for _ in range(staves)]
    with t.tinted(grain(way, 0.16, rng.uniform(0, 50))):
        skin(t, [[at(s, i) for i in range(staves)] for s in cuts], lambda k, i: tones[i])
    deep = min(0.03, 0.08 * long)
    for s, turned_in in ((0.0, 1), (1.0, -1)):
        lip = [at(s, i) for i in range(staves)]
        inner = [at(s, i, -0.022) for i in range(staves)]
        sunk = [p + way * turned_in * deep for p in inner]
        loops = [lip, inner, sunk]
        if s == 0.0:
            loops = [loop[::-1] for loop in loops]
        skin(t, loops, [wood.shaded(1.14), wood.shaded(0.62)])
        t.face(sunk, head, way * -turned_in)
        with t.fine():
            u, v = (first, second) if s == 1.0 else (second, first)
            middle = foot + way * (long * s + turned_in * (deep - 0.001))
            round_boards(t, middle, u, v, wide(s) - 0.023, boards, head, rng)

    def band(s0: float, s1: float, out: float, edged: bool) -> None:
        across = (
            ((s0, 0.0), (s0, out), (s1, out), (s1, 0.0))
            if edged
            else ((s0, 0.8 * out), (s1, 0.8 * out))
        )
        skin(t, [[at(s, i, o) for i in range(staves)] for s, o in across], hoop)

    for k, (inset, w) in enumerate(hoops):
        for s0 in (inset, 1 - inset - w / long):
            if k == len(hoops) - 1:
                with t.faint(wood.towards(hoop, 0.6), 0.4):
                    band(s0, s0 + w / long, proud, True)
            else:
                with t.faint(wood, 0.55):
                    band(s0, s0 + w / long, proud, False)
            with t.fine():
                turn = 0.4 + k
                for d in (-0.02, 0.02):
                    p = (
                        at(s0 + w / long / 2, turn, proud)
                        + (at(s0, turn + 1) - at(s0, turn)).normalized() * d
                    )
                    out = (p - foot - way * (p - foot).dot(way)).normalized()
                    t.turned(p, p + out, [(0, 0.008), (0.004, 0.005)], hoop.shaded(0.8), 5)
    if bung:
        with t.fine():
            top = at(0.5, -start)
            out = (top - foot - way * (top - foot).dot(way)).normalized()
            t.turned(top - out * 0.004, top + out, [(0, 0.03), (0.014, 0.027)], wood.shaded(0.7), 9)


def pyramid(
    bed: Bed, r: float, rows: int, step: float = 1.0
) -> list[tuple[int, int, float, float]]:
    """Where round things lying across a wagon go, in rows each in the dips of the one under it: the row, which one, x and
    z of its middle."""
    count = max(2, int(bed.half / r + 1e-6))
    apart = 2 * bed.half / count * step
    spots = []
    for row in range(min(rows, count)):
        for k in range(count - row):
            x = bed.x + apart * (k + 0.5 + row * 0.5 - count / 2)
            lift = math.sqrt(max(0.1 * r * r, 4 * r * r - (apart / 2) ** 2))
            spots.append((row, k, x, bed.z + r + row * lift))
    return spots


# Boxes


def case(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    rng: random.Random,
    batten: Paint | None = None,
    rim: float = 0.07,
    brace: bool = True,
    boards: float = 0.16,
    lid: bool = True,
    words: str = "",
    ink: Paint = INK,
    proud: float = 0.016,
    nails: bool = True,
) -> None:
    """A packing case of boards, framed in battens, with a slanting one across each side, nails and its mark."""
    batten = batten or paint.shaded(1.2)
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    p = proud
    with t.tinted(patches(0.3, 0.1, rng.uniform(0, 50))):
        t.box((x0 + p, x1 - p), (y0 + p, y1 - p), (z0, z1 - (p if lid else 0)), paint)
    dark = paint.shaded(0.42)
    ends = (("side", x0, x1, y0 + p, y1 - p, 1), ("front", y0, y1, x0 + p, x1 - p, 0))
    for plane, a, b, near, far, _ in ends:
        for at, way in ((near, -1), (far, 1)):
            across = (at - way * 0.002, at + way * p)
            w = min(rim, 0.3 * (b - a), 0.34 * (z1 - z0))
            for u0, u1, v0, v1 in (
                (a, b, z0, z0 + w),
                (a, b, z1 - w, z1),
                (a, a + w, z0 + w, z1 - w),
                (b - w, b, z0 + w, z1 - w),
            ):
                slab(t, plane, (u0, u1), (v0, v1), across, batten.varied(rng, 0.07))
            if brace and b - a > 0.3 and not (words and plane == "side"):
                line = [(a + w, z0 + w), (b - w, z1 - w)]
                flip = rng.random() < 0.5
                if flip:
                    line = [(a + w, z1 - w), (b - w, z0 + w)]
                (u0, v0), (u1, v1) = line
                d = 0.7 * w * (1 if v1 > v0 else -1)
                outline = [
                    (u0, v0 + d),
                    (u0, v0),
                    (u0 + abs(d), v0),
                    (u1, v1 - d),
                    (u1, v1),
                    (u1 - abs(d), v1),
                ]
                t.sheet(plane, outline, (at - way * 0.002, at + way * p * 0.8), batten.shaded(0.92))
            with t.fine():
                n = max(1, round((z1 - z0) / boards))
                for k in range(1, n):
                    v = z0 + (z1 - z0) * k / n
                    line_on(t, plane, (a, b), (v - 0.004, v + 0.004), at + way * 0.0012, way, dark)
                spots = [
                    (u, v)
                    for u in (a + w / 2, b - w / 2)
                    for v in even_run(z0 + 0.03, z1 - 0.03, 0.1)
                ]
                spots += [
                    (u, v) for v in (z0 + w / 2, z1 - w / 2) for u in even_run(a + w, b - w, 0.16)
                ]
                if nails:
                    for u, v in spots:
                        nail(t, plane, u, v, at + way * p, way)
    if lid:
        w = min(rim, 0.3 * (x1 - x0), 0.3 * (y1 - y0))
        for a0, a1, b0, b1 in (
            (x0, x1, y0, y0 + w),
            (x0, x1, y1 - w, y1),
            (x0, x0 + w, y0 + w, y1 - w),
            (x1 - w, x1, y0 + w, y1 - w),
        ):
            slab(t, "top", (a0, a1), (b0, b1), (z1 - p - 0.002, z1), batten.varied(rng, 0.07))
        with t.fine():
            n = max(1, round((y1 - y0) / boards))
            for k in range(1, n):
                v = y0 + (y1 - y0) * k / n
                line_on(
                    t, "top", (x0 + w, x1 - w), (v - 0.004, v + 0.004), z1 - p + 0.0012, 1, dark
                )
            for u in (x0 + w / 2, x1 - w / 2):
                for v in even_run(y0 + 0.03, y1 - 0.03, 0.12):
                    nail(t, "top", u, v, z1, 1)
            marks(t, (x0 + w, y0 + w, z1 - p), (x1 - x0 - 2 * w, 0, 0), (0, y1 - y0 - 2 * w, 0), int(14 * (x1 - x0) * (y1 - y0)) + 1,
                  (0.05, 0.25), (0.004, 0.012), paint.shaded(1.16), rng)  # fmt: skip
    if words:
        with t.fine():
            long = 0.62 * (x1 - x0)
            tall = min(0.34 * (z1 - z0), 0.16, 1.25 * long / len(words))
            for side, at in (("right", y0 + p), ("left", y1 - p)):
                t.lettering(
                    words,
                    side,
                    at,
                    ((x0 + x1) / 2, z0 + 0.5 * (z1 - z0)),
                    tall,
                    ink,
                    "slab",
                    None,
                    depth=0.0018,
                    curves=2,
                )


def even_run(a: float, b: float, step: float) -> list[float]:
    n = max(1, round((b - a) / step))
    return [a + (b - a) * i / n for i in range(n + 1)]


def slab(
    t: Train,
    plane: str,
    u: tuple[float, float],
    v: tuple[float, float],
    w: tuple[float, float],
    paint: Paint,
    chamfer: float = 0.003,
) -> None:
    """A board lying on a face: its outline on the "side", the "front" or the "top", and how deep it goes."""
    if plane == "side":
        t.box(u, w, v, paint, chamfer)
    elif plane == "front":
        t.box(w, u, v, paint, chamfer)
    else:
        t.box(u, v, w, paint, chamfer)


def line_on(
    t: Train,
    plane: str,
    u: tuple[float, float],
    v: tuple[float, float],
    w: float,
    way: int,
    paint: Paint,
) -> None:
    """A flat strip on a face: a gap between boards, a painted line."""
    corners = [(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])]
    if plane == "side":
        t.face([(a, w, b) for a, b in corners], paint, (0, way, 0))
    elif plane == "front":
        t.face([(w, a, b) for a, b in corners], paint, (way, 0, 0))
    else:
        t.face([(a, b, w) for a, b in corners], paint, (0, 0, way))


def nail(
    t: Train,
    plane: str,
    u: float,
    v: float,
    w: float,
    way: int,
    r: float = 0.005,
    paint: Paint = DARK_IRON,
) -> None:
    line_on(t, plane, (u - r, u + r), (v - r, v + r), w + way * 0.0012, way, paint)


def crate(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    rng: random.Random,
    slats: int = 3,
    gap: float = 0.16,
    post: float = 0.04,
    thick: float = 0.013,
    inside: Paint | None = None,
    floor: float = 0.02,
    words: str = "",
    ink: Paint = INK,
) -> None:
    """An open crate: slats nailed to a post in each corner, and its dark inside down to a floor."""
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    high = (z1 - z0) / slats
    dark = inside or paint.shaded(0.5)
    d = thick
    base = z0 + floor
    for plane, a, b, near, far in (("side", x0, x1, y0, y1), ("front", y0 + d, y1 - d, x0, x1)):
        for at, way in ((near, 1), (far, -1)):
            line_on(
                t,
                plane,
                (a, b),
                (z0, z1 - 0.3 * gap * high),
                at + way * 0.004,
                -way,
                paint.shaded(0.94),
            )
            line_on(t, plane, (a, b), (base, z1 - 0.3 * gap * high), at + way * d, way, dark)
            with t.fine():
                line_on(
                    t,
                    plane,
                    (a, b),
                    (z0, z1 - 0.3 * gap * high),
                    at + way * 0.003,
                    -way,
                    dark.shaded(0.7),
                )
                for k in range(slats):
                    tone = paint.varied(rng, 0.1)
                    v = (z0 + high * k + 0.5 * gap * high, z0 + high * (k + 1) - 0.5 * gap * high)
                    with t.tinted(
                        grain((1, 0, 0) if plane == "side" else (0, 1, 0), 0.16, rng.uniform(0, 50))
                    ):
                        slab(t, plane, (a, b), v, (at, at + way * d), tone, 0.002)
                    for u in (a + 0.02, b - 0.02):
                        nail(t, plane, u, (v[0] + v[1]) / 2, at, -way, 0.004)
        top = z1 - 0.5 * gap * high
        line_on(t, "top", (x0, x1), (y0, y0 + d), top, 1, paint.shaded(1.12))
        line_on(t, "top", (x0, x1), (y1 - d, y1), top, 1, paint.shaded(1.12))
        line_on(t, "top", (x0, x0 + d), (y0, y1), top, 1, paint.shaded(1.12))
        line_on(t, "top", (x1 - d, x1), (y0, y1), top, 1, paint.shaded(1.12))
    for u in ((x0 + d, x0 + d + post), (x1 - d - post, x1 - d)):
        for v in ((y0 + d, y0 + d + post), (y1 - d - post, y1 - d)):
            with t.fine():
                t.box(u, v, (base, z1 + 0.004), paint.shaded(0.86))
    line_on(t, "top", (x0 + d, x1 - d), (y0 + d, y1 - d), base, 1, dark)
    if words:
        with t.fine():
            tall = min(0.5 * high, 0.1)
            for side, at in (("right", y0), ("left", y1)):
                t.lettering(
                    words,
                    side,
                    at,
                    ((x0 + x1) / 2, z0 + high * (slats // 2 + 0.5)),
                    tall,
                    ink,
                    "slab",
                    None,
                    depth=0.0016,
                    curves=2,
                )


# Bales, bottles and sheets


def bale(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    rng: random.Random,
    bands: int = 3,
    band: Paint = ROPE,
    puff: float = 0.03,
    along: str = "x",
    iron: bool = False,
    ends: Paint | None = None,
    power: float = 5.0,
) -> None:
    """A pressed bale, soft between the bands that tie it, its length along x or y."""
    spans = (x, y) if along == "x" else (y, x)
    (a, b), (c, d) = spans
    middle, half_w, half_h, mid_z = (c + d) / 2, (d - c) / 2, (z[1] - z[0]) / 2, (z[0] + z[1]) / 2
    n = 20
    ties = [a + (b - a) * (k + 1) / (bands + 1) for k in range(bands)]
    cuts = [(a, 0.8), (a + 0.012, 0.93), (a + 0.05, 1.0)]
    marks_at = [a + 0.05, *ties, b - 0.05]
    for p, q in pairwise(marks_at):
        cuts += [(p + (q - p) * s, 1.0) for s in ((0.5, 1.0) if q != b - 0.05 else (0.5,))]
    cuts += [(b - 0.05, 1.0), (b - 0.012, 0.93), (b, 0.8)]

    def ring(at: float, full: float) -> list[Vector]:
        near = min((abs(at - tie) for tie in ties), default=1.0)
        soft = puff * min(1.0, near / 0.08)
        out = []
        for i in range(n):
            turn = math.tau * i / n
            c_, s_ = math.cos(turn), math.sin(turn)
            k = (abs(c_) ** power + abs(s_) ** power) ** (-1 / power)
            u, v = c_ * k * (half_w * full - puff + soft), s_ * k * (half_h * full - puff + soft)
            u *= 1 + 0.05 * noise.noise(Vector((at * 4, turn, mid_z * 3)))
            across, up = middle + u, mid_z + v
            out.append(Vector((at, across, up)) if along == "x" else Vector((across, at, up)))
        return out if along == "x" else out[::-1]

    def cloth(k: int, i: int) -> Paint:
        """What covers a bale's ends comes round their edges."""
        return ends if ends and (k < 2 or k > len(cuts) - 4) else paint

    with t.tinted(patches(0.12, 0.13, rng.uniform(0, 50))):
        skin(
            t,
            [ring(at, full) for at, full in cuts],
            cloth,
            ends or paint.shaded(0.94),
            ends or paint.shaded(0.94),
        )
    for tie in ties:
        loop = [p + (p - Vector((p.x if along == "x" else middle, middle if along == "x" else p.y, mid_z))).normalized() * 0.004
                for p in ring(tie, 1.0)]  # fmt: skip
        if iron:
            with t.faint(paint, 0.4):
                strap_round(
                    t, loop, 0.035, band, Vector((1, 0, 0)) if along == "x" else Vector((0, 1, 0))
                )
        else:
            with t.fine():
                cord(t, loop, 0.011, band, 5, True)


def strap_round(t: Train, loop: Sequence[Vector], wide: float, paint: Paint, way: Vector) -> None:
    """A flat iron band round a closed line."""
    middle = sum(loop, Vector()) / len(loop)
    for i, p in enumerate(loop):
        q = loop[(i + 1) % len(loop)]
        out = ((p + q) / 2 - middle).normalized()
        lift = out * 0.003
        t.face(
            [
                p - way * wide / 2 + lift,
                p + way * wide / 2 + lift,
                q + way * wide / 2 + lift,
                q - way * wide / 2 + lift,
            ],
            paint,
            out,
        )


def between(
    t: Train, x: tuple[float, float], y: tuple[float, float], z: float, near: Paint, far: Paint
) -> None:
    """What lies between things standing close in a crate: up close the dark, and from afar the colour of the things."""
    line_on(t, "top", x, y, z, 1, far)
    with t.fine():
        line_on(t, "top", x, y, z + 0.004, 1, near)


def bottle(
    t: Train,
    at: Sequence[float],
    r: float,
    high: float,
    glass: Paint,
    cap: Paint,
    far: Paint,
    label: Paint | None = None,
    sides: int = 6,
    neck: float = 0.36,
    shoulder: float = 0.6,
) -> None:
    """What shows of a bottle over the others in its crate. From afar a duller and thinner one, all of the colour `far`, stands
    in for it: hundreds of bright ones in rows dance as the picture moves."""
    s, h = shoulder, high
    profile = [
        (0.4 * h, r),
        (s * h, r),
        ((s + 0.18) * h, neck * r),
        (0.92 * h, neck * r),
        (h, (neck + 0.1) * r),
    ]
    with t.fine():
        lathe(t, at, profile, [label or glass, glass, glass, cap], sides, top=cap.shaded(1.06))
    thin = 0.75 * neck * r
    lathe(t, at, [(0.5 * h, 0.78 * r), ((s + 0.17) * h, thin), (0.985 * h, thin)], far, 4)


def sheet_over(
    t: Train,
    x: tuple[float, float],
    top: Callable[[float, float], float],
    wide: float,
    drop: float,
    paint: Paint,
    rng: random.Random,
    ropes: int = 3,
    rope: Paint = ROPE,
    step: float = 0.12,
    folds: float = 0.022,
    out: float = 0.02,
    ends: tuple[bool, bool] = (True, True),
) -> None:
    """A tarpaulin over a load: it lies on `top(x, y)`, hangs over both sides by `drop` and is roped down across. `ends` says
    whether it hangs over its back and its front end too."""
    x0, x1 = x
    seed = rng.uniform(0, 50)
    n = max(4, round((x1 - x0) / step))
    m = max(6, round(2 * wide / step))
    across = [-wide + 2 * wide * j / m for j in range(m + 1)]
    ties = [x0 + (x1 - x0) * (k + 0.5) / ropes for k in range(ropes)]

    def spot(i: int, j: int) -> Vector:
        u = min(n, max(0, i))
        px = x0 + (x1 - x0) * u / n
        v = min(m, max(0, j))
        py = across[v]
        near = min((abs(px - tie) for tie in ties), default=1.0)
        tight = min(1.0, near / 0.16)
        ripple = folds * noise.noise(Vector((px * 5.5 + seed, py * 1.4, seed)))
        pz = top(px, py) + ripple * (0.35 + 0.65 * tight) + 0.012 * tight
        hang = (0 - j if j < 0 else j - m if j > m else 0) / 2
        fall = (0 - i if i < 0 else i - n if i > n else 0) / 2
        wave = math.sin(px * 17 + seed) * 0.012 + 0.012 * noise.noise(Vector((px * 6, seed, 1)))
        if hang:
            py += math.copysign(out + wave * hang * tight, py)
            pz -= drop * hang * (1 + 0.12 * math.sin(px * 5 + seed))
        if fall:
            swing = math.sin(py * 15 + seed) * 0.014
            px += (out + swing * fall) * (1 if i > n else -1)
            pz -= drop * fall
        return Vector((px, py, pz))

    first, last = (-2 if ends[0] else 0), (n + 2 if ends[1] else n)
    grid = {(i, j): spot(i, j) for i in range(first, last + 1) for j in range(-2, m + 3)}
    with t.tinted(patches(0.35, 0.16, seed)):
        for i in range(first, last):
            for j in range(-2, m + 2):
                corners = [grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]]
                corner = (i < 0 or i >= n) and (j < 0 or j >= m)
                away = Vector((0.0, 0.0, 1.0))
                if j < 0 or j >= m:
                    away = Vector((0, 1 if j >= m else -1, 0.2))
                if i < 0 or i >= n:
                    away = Vector((1 if i >= n else -1, 0, 0.2)) + (away if corner else Vector())
                t.face(corners, paint, away)
    with t.fine():
        for tie in ties:
            line = [Vector((tie, across[j], top(tie, across[j]) + 0.02)) for j in range(m + 1)]
            low = [
                Vector((tie, s * (wide + out + 0.012), top(tie, s * wide) - drop * f))
                for s, f in ((-1, 0.1), (-1, 1.25))
            ]
            high = [
                Vector((tie, s * (wide + out + 0.012), top(tie, s * wide) - drop * f))
                for s, f in ((1, 0.1), (1, 1.25))
            ]
            cord(t, [low[1], low[0], *line, *high], 0.0115, rope)
        for i in range(first, last + 1):
            if i % 2:
                continue
            for j, s in ((-2, -1), (m + 2, 1)):
                p = grid[i, j] + Vector((0, s * 0.002, 0.03))
                t.turned(
                    p, p + Vector((0, s, 0)), [(0, 0.014), (0.004, 0.012)], BRASS.shaded(0.8), 7
                )
                cord(t, [p, p + Vector((rng.uniform(-0.02, 0.02), s * 0.012, -0.1)), p + Vector((rng.uniform(-0.03, 0.03), s * 0.01, -0.19))],
                     0.0055, rope, 4)  # fmt: skip


def strands(
    t: Train, bed: Bed, level: Callable[[float, float], float], n: int, rng: random.Random, paint: Paint = STRAW,
    long: tuple[float, float] = (0.1, 0.26), wide: float = 0.01,
) -> None:  # fmt: skip
    """Straw strewn over something, seen close to."""
    with t.fine():
        for _ in range(n):
            x = bed.x + bed.half * rng.uniform(-0.97, 0.97)
            y = bed.wide * rng.uniform(-0.97, 0.97)
            a, s = rng.uniform(0, math.tau), rng.uniform(*long)
            way = Vector((math.cos(a), math.sin(a), 0))
            aside = Vector((-way.y, way.x, 0)) * wide / 2
            line = []
            for k, lift in ((-0.5, 0.004), (0.0, 0.02), (0.5, 0.004)):
                p = Vector((x, y, 0)) + way * s * k
                p.x = min(bed.x + bed.half, max(bed.x - bed.half, p.x))
                p.y = min(bed.wide, max(-bed.wide, p.y))
                line.append(Vector((p.x, p.y, level(p.x, p.y) + lift + rng.uniform(0, 0.01))))
            tone = paint.varied(rng, 0.2)
            for p, q in pairwise(line):
                t.face([p - aside, q - aside, q + aside, p + aside], tone, (0, 0, 1))


def under(t: Train, bed: Bed, paint: Paint, below: float = 0.08) -> None:
    """What lies under the edge of a wagon's sides and shows between the things on top of it: more of the same, in shadow."""
    with t.tinted(patches(0.18, 0.3, bed.x)):
        z = bed.z - below
        n = max(2, round(2 * bed.half / 0.2))
        for k in range(n):
            a = bed.x - bed.half + 2 * bed.half * k / n
            for c, d in ((-bed.wide, 0.0), (0.0, bed.wide)):
                t.face(
                    [
                        (a, c, z),
                        (a + 2 * bed.half / n, c, z),
                        (a + 2 * bed.half / n, d, z),
                        (a, d, z),
                    ],
                    paint,
                    (0, 0, 1),
                )
