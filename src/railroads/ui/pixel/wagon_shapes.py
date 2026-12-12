"""Small shapes the early wagons and what they carry (railroads.ui.pixel.early_wagons and
railroads.ui.pixel.wagon_loads) are built of, all of them fine details: things turned on a lathe,
rolled along or across the wagon, boxes, skins over cross sections, and patches painted on their
sides. Everything is matte, as painted models are, unless told otherwise.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import itertools
import math
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from functools import cache

from railroads.ui.pixel.models import RGB, Face, Model, Vec3, shade

MATTE = -1.0
SATIN = -0.5

# The steepest a face may lean over and still be seen from above, where the map is looked at.
HIDDEN = -0.87
# How much darker a round thing lying down gets where it turns under, out of the light.
UNDER = 0.42
# Half how much of its turn, in degrees, the flat side of a drum takes.
FLAT = 26


@dataclass(frozen=True)
class Bed:
    """Where a load stands: how far it reaches each way from `u` along the wagon and either side
    of its middle, and how high the floor it stands on lies."""

    half: float
    wide: float
    z: float
    u: float = 0.0

    @property
    def span(self) -> tuple[float, float]:
        return self.u - self.half, self.u + self.half

    def part(self, start: float, end: float) -> Bed:
        """The part of it from `start` to `end` of its length, 0 its back end and 1 its front."""
        low, long = self.u - self.half, 2 * self.half
        return Bed(long * (end - start) / 2, self.wide, self.z, low + long * (start + end) / 2)

    def up(self, rise: float) -> Bed:
        return Bed(self.half, self.wide, self.z + rise, self.u)

    def spots(
        self, along: float, across: float, rows: int | None = None
    ) -> Iterator[tuple[int, int, float, float]]:
        """The middles of as many things as fit, each `along` by `across`, spread evenly: which
        one along and which row, and where."""
        count = max(1, int(2 * self.half / along + 0.25))
        rows = rows or max(1, int(2 * self.wide / across + 0.25))
        step, deep = 2 * self.half / count, 2 * self.wide / rows
        for i in range(count):
            for j in range(rows):
                yield i, j, self.u - self.half + step * (i + 0.5), -self.wide + deep * (j + 0.5)


def roll(*key: int) -> float:
    """A number from 0 to 1 that `key` always picks."""
    n = 0x9E3779B1
    for k in key:
        n = ((n ^ (k + 0x7F4A7C15)) * 0x85EBCA6B) & 0xFFFFFFFF
        n ^= n >> 13
    return n / 2**32


def pick[T](options: Sequence[T], *key: int) -> T:
    return options[int(roll(*key) * len(options))]


# Shapes ----------------------------------------------------------------------------------------


@cache
def circle(sides: int) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """The corners of a circle of `sides` sides, the first again at the end, and the ways its
    sides face."""
    corners = [
        (math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides))
        for k in range(sides + 1)
    ]
    ways = [
        (math.cos(2 * math.pi * (k + 0.5) / sides), math.sin(2 * math.pi * (k + 0.5) / sides))
        for k in range(sides)
    ]
    return corners, ways


def add(m: Model, corners: list[Vec3], color: RGB, normal: Vec3, polish: float = MATTE) -> None:
    m.faces.append(Face(corners, color, normal, fine=True, polish=polish))


def both_sides(m: Model, start: int, middle: bool = False) -> None:
    """Makes the right side of the fine details built since `start` their left one turned round, so
    whoever looks from either side sees the same name, door and goods in the same places; with
    `middle`, what stands right across the middle is turned round too."""
    left = [face for face in m.faces[start:] if not face.fine or _across(face) > -1e-6]
    right = [
        replace(
            face,
            corners=[(-u, -v, z) for u, v, z in face.corners],
            normal=(-face.normal[0], -face.normal[1], face.normal[2]),
        )
        for face in left
        if face.fine and (middle or _across(face) > 1e-6)
    ]
    m.faces[start:] = left + right


def _across(face: Face) -> float:
    """How far to the left of the middle a face lies."""
    return sum(v for _, v, _ in face.corners) / len(face.corners)


def turned(
    m: Model,
    at: Vec3,
    profile: Sequence[tuple[float, float]],
    colors: Sequence[RGB],
    sides: int = 8,
    top: RGB | None = None,
    tints: Sequence[float] = (1.0,),
    polish: float = MATTE,
    label: tuple[RGB, Sequence[int]] | None = None,
) -> None:
    """A thing turned on a lathe and stood on `at`: its `profile` as (how wide, how high) from
    the bottom up, a colour for each band between, every side shaded by `tints` in turn, and a
    flat `top`. A `label` is a colour and the bands it covers on the sides that face across the
    wagon."""
    u, v, z = at
    ring, ways = circle(sides)
    labelled = {sides // 4, sides // 4 + sides // 2} if label is not None else set()
    for band, (((r0, z0), (r1, z1)), color) in enumerate(
        zip(itertools.pairwise(profile), colors, strict=True)
    ):
        size = math.hypot(z1 - z0, r0 - r1) or 1.0
        out, up = (z1 - z0) / size, (r0 - r1) / size
        if up < HIDDEN:
            continue
        shades = [color if t == 1.0 else shade(color, t) for t in tints]
        for k in range(sides):
            (c0, s0), (c1, s1), (cm, sm) = ring[k], ring[k + 1], ways[k]
            corners = [(u + r0 * c0, v + r0 * s0, z + z0), (u + r0 * c1, v + r0 * s1, z + z0)]
            if r1 > 1e-6:
                corners.append((u + r1 * c1, v + r1 * s1, z + z1))
            corners.append((u + r1 * c0, v + r1 * s0, z + z1))
            tint = shades[k % len(shades)]
            if label is not None and k in labelled and band in label[1]:
                tint = label[0]
            add(m, corners, tint, (cm * out, sm * out, up), polish)
    if top is not None:
        r, high = profile[-1]
        add(m, [(u + r * c, v + r * s, z + high) for c, s in ring[:-1]], top, (0, 0, 1), polish)


def rolled(
    m: Model,
    at: Vec3,
    profile: Sequence[tuple[float, float]],
    colors: Sequence[RGB],
    sides: int = 8,
    ends: RGB | None = None,
    across: bool = True,
    tints: Sequence[float] = (1.0,),
    polish: float = MATTE,
) -> None:
    """A round thing lying `across` the wagon, or along it, its axis through `at`: its `profile`
    as (how wide, how far along its axis), a colour for each band between, darker where it turns
    under, and flat `ends`."""
    u, v, z = at
    ring, ways = circle(sides)

    def placed(c: float, s: float, r: float, far: float) -> Vec3:
        if across:
            return (u + r * c, v + far, z + r * s)
        return (u + far, v + r * c, z + r * s)

    for ((r0, a0), (r1, a1)), color in zip(itertools.pairwise(profile), colors, strict=True):
        size = math.hypot(a1 - a0, r0 - r1) or 1.0
        out, lean = (a1 - a0) / size, (r0 - r1) / size
        for k in range(sides):
            (c0, s0), (c1, s1), (cm, sm) = ring[k], ring[k + 1], ways[k]
            if sm * out < HIDDEN:
                continue
            under = 1.0 + UNDER * min(0.0, sm)
            corners = [
                placed(c0, s0, r0, a0),
                placed(c1, s1, r0, a0),
                placed(c1, s1, r1, a1),
                placed(c0, s0, r1, a1),
            ]
            way = (cm * out, lean, sm * out) if across else (lean, cm * out, sm * out)
            add(m, corners, shade(color, tints[k % len(tints)] * under), way, polish)
    if ends is None:
        return
    for (r, far), out in ((profile[0], -1.0), (profile[-1], 1.0)):
        disc = [placed(c, s, r, far) for c, s in ring[:-1]]
        add(m, disc, ends, (0, out, 0) if across else (out, 0, 0), polish)


def drum(
    m: Model,
    at: Vec3,
    profile: Sequence[tuple[float, float]],
    colors: Sequence[RGB],
    ends: RGB | None = None,
    tints: Sequence[float] = (1.0,),
    polish: float = MATTE,
) -> float:
    """A big round thing lying along the wagon, a tank or a cask, as `rolled`, but with both its
    sides flat, so a name can be painted there; how far out of its middle they are, as a share of
    how wide it is."""
    turns = [-FLAT, FLAT, 46, 68, 90, 112, 134, 180 - FLAT, 180 + FLAT, 208, 332, 360 - FLAT]
    ring = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in turns]
    u, v, z = at
    for ((r0, a0), (r1, a1)), color in zip(itertools.pairwise(profile), colors, strict=True):
        size = math.hypot(a1 - a0, r0 - r1) or 1.0
        out, lean = (a1 - a0) / size, (r0 - r1) / size
        for k, (a, b) in enumerate(itertools.pairwise(turns)):
            middle = math.radians((a + b) / 2)
            cm, sm = math.cos(middle), math.sin(middle)
            if sm * out < HIDDEN:
                continue
            (c0, s0), (c1, s1) = ring[k], ring[k + 1]
            corners = [
                (u + a0, v + r0 * c0, z + r0 * s0),
                (u + a0, v + r0 * c1, z + r0 * s1),
                (u + a1, v + r1 * c1, z + r1 * s1),
                (u + a1, v + r1 * c0, z + r1 * s0),
            ]
            tint = shade(color, tints[k % len(tints)] * (1.0 + UNDER * min(0.0, sm)))
            side = k in (0, 7) and abs(lean) < 1e-9
            way = (0.0, 1.0 if k == 0 else -1.0, 0.0) if side else (lean, cm * out, sm * out)
            add(m, corners, tint, way, polish)
    if ends is not None:
        for (r, far), out in ((profile[0], -1.0), (profile[-1], 1.0)):
            disc = [(u + far, v + r * c, z + r * s) for c, s in ring[:-1]]
            add(m, disc, ends, (out, 0.0, 0.0), polish)
    return math.cos(math.radians(FLAT))


def block(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    color: RGB,
    top: RGB | None = None,
    polish: float = MATTE,
    tile: float | None = None,
) -> None:
    """A box of one colour, or with its top in another, laid in tiles no bigger than `tile` each
    way where small things stand on it, so they are painted after the tile under them."""
    (u0, u1), (v0, v1), (z0, z1) = u, v, z
    for (a, b), (c, d) in itertools.product(pieces(u, tile), pieces(v, tile)):
        add(m, [(a, c, z1), (b, c, z1), (b, d, z1), (a, d, z1)], top or color, (0, 0, 1), polish)
    add(m, [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], color, (1, 0, 0), polish)
    add(m, [(u0, v0, z0), (u0, v0, z1), (u0, v1, z1), (u0, v1, z0)], color, (-1, 0, 0), polish)
    add(m, [(u0, v1, z0), (u0, v1, z1), (u1, v1, z1), (u1, v1, z0)], color, (0, 1, 0), polish)
    add(m, [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], color, (0, -1, 0), polish)


def pieces(span: tuple[float, float], longest: float | None) -> list[tuple[float, float]]:
    """`span` cut into equal pieces no longer than `longest`: what is as long as a wagon is laid in
    short ones, each painted in its place among the small things beside it."""
    if longest is None:
        return [span]
    low, high = span
    count = max(1, math.ceil((high - low) / longest - 1e-6))
    return [
        (low + (high - low) * k / count, low + (high - low) * (k + 1) / count) for k in range(count)
    ]


def ledge(
    m: Model,
    u: tuple[float, float],
    v: float,
    reach: float,
    z: tuple[float, float],
    out: float,
    color: RGB,
    top: RGB | None = None,
    ends: bool = False,
) -> None:
    """What stands `reach` out of an upright side at `v` that looks the way `out` says: its face
    and its top, and its `ends` unless something stands against them."""
    (u0, u1), (z0, z1), far = u, z, v + out * reach
    add(m, [(u0, far, z0), (u1, far, z0), (u1, far, z1), (u0, far, z1)], color, (0, out, 0))
    add(m, [(u0, v, z1), (u1, v, z1), (u1, far, z1), (u0, far, z1)], top or color, (0, 0, 1))
    if ends:
        for at, way in ((u0, -1.0), (u1, 1.0)):
            add(m, [(at, v, z0), (at, far, z0), (at, far, z1), (at, v, z1)], color, (way, 0, 0))


def flat(m: Model, u: tuple[float, float], v: tuple[float, float], z: float, color: RGB) -> None:
    """A patch lying flat, such as the lid of a chest or the paint on it."""
    (u0, u1), (v0, v1) = u, v
    add(m, [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)], color, (0, 0, 1))


def on_side(
    m: Model, u: tuple[float, float], z: tuple[float, float], v: float, out: float, color: RGB
) -> None:
    """A patch painted on an upright side at `v` that looks across the track, the way `out`
    says: 1 to the left and -1 to the right."""
    (u0, u1), (z0, z1) = u, z
    add(m, [(u0, v, z0), (u1, v, z0), (u1, v, z1), (u0, v, z1)], color, (0, out, 0))


def on_end(
    m: Model, u: float, v: tuple[float, float], z: tuple[float, float], out: float, color: RGB
) -> None:
    """A patch painted on an upright end at `u` that looks along the track, the way `out` says."""
    (v0, v1), (z0, z1) = v, z
    add(m, [(u, v0, z0), (u, v1, z0), (u, v1, z1), (u, v0, z1)], color, (out, 0, 0))


def brace(
    m: Model,
    a: tuple[float, float],
    b: tuple[float, float],
    thick: float,
    v: float,
    out: float,
    color: RGB,
) -> None:
    """A bar `thick` wide from `a` to `b`, each a (u, z) point, painted on a side as on_side."""
    (au, az), (bu, bz) = a, b
    long = math.hypot(bu - au, bz - az) or 1.0
    nu, nz = -(bz - az) / long * thick / 2, (bu - au) / long * thick / 2
    corners: list[Vec3] = [
        (au - nu, v, az - nz), (bu - nu, v, bz - nz), (bu + nu, v, bz + nz), (au + nu, v, az + nz)
    ]  # fmt: skip
    add(m, corners, color, (0, out, 0))


def way_out(corners: Sequence[Vec3], inside: Vec3) -> Vec3:
    """The way a flat face looks, away from a point inside the shape it is a side of."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = corners[0], corners[1], corners[-1]
    px, py, pz, qx, qy, qz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
    x, y, z = py * qz - pz * qy, pz * qx - px * qz, px * qy - py * qx
    size = math.sqrt(x * x + y * y + z * z)
    if size < 1e-12:
        return (0.0, 0.0, 1.0)
    count = len(corners)
    far = sum(n * (sum(c[k] for c in corners) / count - inside[k]) for k, n in enumerate((x, y, z)))
    if far < 0:
        size = -size
    return (x / size, y / size, z / size)


def skin(
    m: Model,
    sections: Sequence[tuple[float, Sequence[tuple[float, float]]]],
    paint: RGB | Callable[[int, int], RGB],
    ends: tuple[bool, bool] = (True, True),
    polish: float = MATTE,
) -> None:
    """A skin over cross sections along the track, each a `u` and the same number of (v, z)
    points round it: in one colour, or `paint` asked for each patch by which stretch along and
    which side of the sections it is; closed at its two `ends`."""
    for i, ((ua, pa), (ub, pb)) in enumerate(itertools.pairwise(sections)):
        middle = (
            (ua + ub) / 2,
            (min(v for v, _ in pa) + max(v for v, _ in pa)) / 2,
            min(z for _, z in pa) * 0.7 + max(z for _, z in pa) * 0.3,
        )
        for j in range(len(pa) - 1):
            corners = [(ua, *pa[j]), (ua, *pa[j + 1]), (ub, *pb[j + 1]), (ub, *pb[j])]
            normal = way_out(corners, middle)
            if normal[2] > HIDDEN:
                color = paint if isinstance(paint, tuple) else paint(i, j)
                add(m, corners, color, normal, polish)
    for closed, (u, points), out in (
        (ends[0], sections[0], -1.0),
        (ends[1], sections[-1], 1.0),
    ):
        if closed:
            color = (
                paint if isinstance(paint, tuple) else paint(0 if out < 0 else len(sections) - 2, 0)
            )
            add(m, [(u, v, z) for v, z in points], color, (out, 0.0, 0.0), polish)


def pillow(
    m: Model,
    at: Vec3,
    size: tuple[float, float, float],
    color: RGB,
    tints: Sequence[float] = (1.0, 0.94, 1.04),
) -> None:
    """A filled sack or fleece lying on `at`, `size` long, wide and high, bulging in its middle."""
    u, v, z = at
    long, wide, high = size

    def section(far: float, full: float) -> tuple[float, list[tuple[float, float]]]:
        w, h = wide / 2 * full, high * (0.35 + 0.65 * full)
        return (
            u + far * long,
            [
                (v - w * 0.9, z),
                (v - w, z + h * 0.5),
                (v - w * 0.55, z + h),
                (v + w * 0.55, z + h),
                (v + w, z + h * 0.5),
                (v + w * 0.9, z),
            ],
        )

    shades = [shade(color, t) for t in tints]
    skin(
        m,
        [section(-0.5, 0.55), section(-0.3, 1.0), section(0.3, 1.0), section(0.5, 0.55)],
        lambda i, j: shades[(i + j) % len(shades)],
    )


def dome(
    m: Model,
    at: Vec3,
    radius: float,
    rise: float,
    colors: Sequence[RGB],
    seed: int = 0,
    sides: int = 7,
    squash: float = 1.0,
) -> None:
    """A heap rounded up over a circle, or an oval `squash` as wide across, its patches in
    `colors` picked at random: fruit in a basket, beans in a sack's mouth."""
    u, v, z = at
    ring, ways = circle(sides)
    for band, (r0, z0, r1, z1, lean) in enumerate(
        ((1.0, 0.0, 0.72, 0.66, 0.5), (0.72, 0.66, 0.0, 1.0, 0.93))
    ):
        out = math.sqrt(1 - lean**2)
        for k in range(sides):
            (c0, s0), (c1, s1), (cm, sm) = ring[k], ring[k + 1], ways[k]
            corners = [
                (u + radius * r0 * c0, v + radius * squash * r0 * s0, z + rise * z0),
                (u + radius * r0 * c1, v + radius * squash * r0 * s1, z + rise * z0),
            ]
            if r1:
                corners.append((u + radius * r1 * c1, v + radius * squash * r1 * s1, z + rise * z1))
            corners.append((u + radius * r1 * c0, v + radius * squash * r1 * s0, z + rise * z1))
            add(m, corners, pick(colors, seed, band, k), (cm * out, sm * out, lean))


def heap(
    m: Model,
    bed: Bed,
    rise: float,
    colors: Sequence[RGB],
    grain: float = 0.017,
    rough: float = 0.16,
    seed: int = 0,
) -> None:
    """Loose goods heaped over the whole bed up to `rise` along its ridge, sloping down to its
    ends, broken into lumps about `grain` big that stand `rough` of the rise out of it, each in
    one of `colors`."""
    u0, u1 = bed.span
    along = max(5, round((u1 - u0) / grain))
    across = max(4, round(2 * bed.wide / grain))
    bend = min(0.075, (u1 - u0) * 0.3)
    sections = []
    for i in range(along + 1):
        u = u0 + (u1 - u0) * i / along
        end = min(u - u0, u1 - u) / bend
        height = rise * (1.0 if end >= 1 else math.sin(math.pi / 2 * max(end, 0.0)) * 0.92 + 0.08)
        points = []
        for j in range(across + 1):
            v = bed.wide * (2 * j / across - 1)
            bump = (1 - (v / bed.wide) ** 2) ** 0.62
            lump = (roll(seed, i, j) * 2 - 1) * rise * rough if 0 < j < across else 0.0
            points.append((v, bed.z + max(0.0, height * bump + lump)))
        sections.append((u, points))
    skin(m, sections, lambda i, j: pick(colors, seed, i, j, 5))
