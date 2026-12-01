"""The film studio and the battery gigafactory, two legendary works filling their whole cell,
modelled in metres by the house (parts.METRE) as solids on a layout, on the hexagonal ground of
the aircraft works (aircraft.AIR_SITE): `u` along the lit walls, `v` back along the shaded ones,
the middle of the cell at (22.5, 22.5)."""

import math
import random
from collections.abc import Sequence
from itertools import pairwise

from PIL import Image, ImageChops, ImageDraw

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.aircraft import (
    AIR_SITE,
    _air_cast,
    _air_clipped,
    _air_eye,
    _air_hexagon,
    _air_lit,
    _air_normal,
    _air_segment_in,
    _air_thrown,
    _air_within,
)
from railroads.ui.pixel.art.arms_and_rails import _cylinder, _round, _straight
from railroads.ui.pixel.art.luxury_houses import _lux_horse
from railroads.ui.pixel.art.painter import (
    LEAVES,
    RGB,
    TRUNK,
    Painter,
    Point,
    Sprite,
    fineness,
    shade,
)
from railroads.ui.pixel.art.parts import METRE, _bar

type P3 = tuple[float, float, float]

M = METRE
# The share of the cell's hexagon (aircraft._air_hexagon) that anything on the ground of these
# works keeps to: the game's foot line inside its fence (railroads.ui.pixel.scenery.FOOT_REACH),
# less a little room; and how far in from the hexagon's rim that leaves, in painter units.
SG_FOOT_K = 0.925
SG_ROOM = 33.0 * (1 - SG_FOOT_K)


# Solids -----------------------------------------------------------------------------------
def _sg_at(u: float, v: float, z: float = 0.0) -> Point:
    return AIR_SITE.at(u, v, z)


def _sg_facing(points: Sequence[P3], middle: P3 | None = None) -> P3 | None:
    """Which way a facet faces, outwards from `middle` if given, or None if away from the eye."""
    n = _air_normal(points)
    if middle is not None:
        c = tuple(sum(q[i] for q in points) / len(points) for i in range(3))
        if n[0] * (c[0] - middle[0]) + n[1] * (c[1] - middle[1]) + n[2] * (c[2] - middle[2]) < 0:
            n = (-n[0], -n[1], -n[2])
        return (
            n if n[0] * _air_eye()[0] + n[1] * _air_eye()[1] + n[2] * _air_eye()[2] > 1e-6 else None
        )
    if n[0] * _air_eye()[0] + n[1] * _air_eye()[1] + n[2] * _air_eye()[2] < 0:
        n = (-n[0], -n[1], -n[2])
    return n


def _sg_face(
    p: Painter, points: Sequence[P3], colour: RGB, gloss: float = 0.0, edge: float | None = None
) -> None:
    """A flat facet with its corners in metres, lit by the way it faces the eye."""
    n = _sg_facing(points)
    tone = _air_lit(colour, n, gloss)
    p.polygon([_sg_at(*q) for q in points], tone, None if edge is None else shade(tone, edge))


def _sg_flat(p: Painter, points: Sequence[tuple[float, float]], colour: RGB, z: float = 0) -> None:
    """A patch of exactly `colour` lying flat `z` up over `points` (u, v)."""
    if len(points) >= 3:
        p.polygon([_sg_at(u, v, z) for u, v in points], colour)


def _sg_loft(
    p: Painter,
    sections: Sequence[Sequence[P3]],
    colour: RGB,
    gloss: float = 0.0,
    edge: float | None = 0.82,
    ends: RGB | None = None,
) -> None:
    """A convex solid lofted through `sections`, outlines with as many corners each, one after
    another: each face turned to the eye lit by the way it faces, its two ends in `ends`."""
    every = [q for s in sections for q in s]
    middle = tuple(sum(q[i] for q in every) / len(every) for i in range(3))
    faces = []
    for a, b in pairwise(sections):
        k = len(a)
        faces += [([a[i], a[(i + 1) % k], b[(i + 1) % k], b[i]], colour) for i in range(k)]
    faces += [(list(sections[0]), ends or colour), (list(sections[-1]), ends or colour)]
    for points, fill in faces:
        n = _sg_facing(points, middle)
        if n is None:
            continue
        tone = _air_lit(fill, n, gloss)
        p.polygon([_sg_at(*q) for q in points], tone, None if edge is None else shade(tone, edge))


def _sg_solid(
    p: Painter,
    low: Sequence[P3],
    high: Sequence[P3],
    colour: RGB,
    top: RGB | None = None,
    gloss: float = 0.0,
    edge: float | None = 0.82,
) -> None:
    """A convex solid between the outline `low` and the outline `high` above it, its top in
    `top` if given."""
    every = [*low, *high]
    middle = tuple(sum(q[i] for q in every) / len(every) for i in range(3))
    k = len(low)
    faces = [([low[i], low[(i + 1) % k], high[(i + 1) % k], high[i]], colour) for i in range(k)]
    faces += [(list(high), top or colour), (list(low), colour)]
    for points, fill in faces:
        n = _sg_facing(points, middle)
        if n is None:
            continue
        tone = _air_lit(fill, n, gloss)
        p.polygon([_sg_at(*q) for q in points], tone, None if edge is None else shade(tone, edge))


def _sg_box(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    z0: float,
    z1: float,
    colour: RGB,
    top: RGB | None = None,
    gloss: float = 0.0,
    edge: float | None = 0.82,
) -> None:
    """A block on u0..u1, v0..v1 from `z0` up to `z1`."""
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    _sg_solid(
        p, [(u, v, z0) for u, v in ring], [(u, v, z1) for u, v in ring], colour, top, gloss, edge
    )


def _sg_turned(
    p: Painter,
    u: float,
    v: float,
    profile: Sequence[tuple[float, float]],
    colour: RGB,
    cap: RGB | None = None,
    gloss: float = 0.25,
    steps: int = 18,
) -> None:
    """An upright round thing on (u, v), `profile` its radius at each height from the foot up."""
    for (h0, r0), (h1, r1) in pairwise(profile):
        if h1 - h0 <= 1e-9:
            continue
        last = h1 == profile[-1][0]
        _cylinder(
            p,
            AIR_SITE,
            (u, v, h0),
            (u, v, h1),
            r0,
            colour,
            r1=r1,
            cap=(cap or colour) if last else colour,
            steps=steps,
            gloss=gloss,
        )


def _sg_pipe(p: Painter, a: P3, b: P3, r: float, colour: RGB, gloss: float = 0.3) -> None:
    _cylinder(p, AIR_SITE, a, b, r, colour, steps=12, gloss=gloss)


def _sg_rod(p: Painter, a: P3, b: P3, wide: float, colour: RGB) -> None:
    _bar(p, _sg_at(*a), _sg_at(*b), wide * M, colour)


def _sg_disc(
    p: Painter, centre: P3, e1: P3, e2: P3, r: float, colour: RGB, steps: int = 14
) -> None:
    p.polygon([_sg_at(*q) for q in _round(centre, e1, e2, r, steps)], colour)


def _sg_band(
    p: Painter, u: float, v: float, r: float, z0: float, z1: float, colour: RGB, gloss: float = 0.2
) -> None:
    """A band of `colour` round an upright round body `r` round on (u, v), from `z0` up to `z1`,
    such as a seam or a painted stripe: only its side turned to the eye."""
    steps = 24
    turns = [2 * math.pi * k / steps for k in range(steps + 1)]
    lit = []
    for t0, t1 in pairwise(turns):
        t = (t0 + t1) / 2
        n = (math.cos(t), math.sin(t), 0.0)
        if n[0] * _air_eye()[0] + n[1] * _air_eye()[1] <= 0:
            continue
        quad = [
            (u + r * math.cos(t0), v + r * math.sin(t0), z0),
            (u + r * math.cos(t1), v + r * math.sin(t1), z0),
            (u + r * math.cos(t1), v + r * math.sin(t1), z1),
            (u + r * math.cos(t0), v + r * math.sin(t0), z1),
        ]
        lit.append((quad, n))
    for quad, n in lit:
        tone = _air_lit(colour, n, gloss)
        p.polygon([_sg_at(*q) for q in quad], tone, tone)


def _sg_shadows(p: Painter, outline: Sequence[Point], solids: Sequence[Sequence[P3]]) -> None:
    """The shadows the solids with corners `solids` throw over the ground."""
    _air_cast(p, outline, [_air_thrown(s) for s in solids], 0.32)


def _sg_cube(u0: float, u1: float, v0: float, v1: float, z0: float, z1: float) -> list[P3]:
    return [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


def _sg_inside(u: float, v: float, margin: float = 0.0) -> bool:
    """Whether (u, v) lies on the hexagonal ground, `margin` painter units in from its rim."""
    x, y = (u + v - 45) * M, (u - v) * M / 2
    top = 33 / math.sqrt(3)
    return abs(x) <= 33 - margin and abs(y) <= top - abs(x) * top / 66 - margin


def _sg_site(*insets: float) -> list[tuple[float, float]]:
    """The cell's hexagonal ground (u, v) with each of its edges set in by its `insets` metres:
    back right, right, front right, front left, left and back left. Its edges run along the
    roads round the cell."""
    hexagon = _air_hexagon()
    shape = [(u, v, 0.0) for u, v in hexagon]
    for (u0, v0), (u1, v1), inset in zip(hexagon, [*hexagon[1:], hexagon[0]], insets, strict=True):
        long = math.hypot(u1 - u0, v1 - v0)
        nu, nv = (v1 - v0) / long, (u0 - u1) / long

        def keep(
            q: P3, nu: float = nu, nv: float = nv, d: float = nu * u0 + nv * v0 + inset
        ) -> float:
            return nu * q[0] + nv * q[1] - d

        shape = _air_clipped(shape, keep)
    return [(q[0], q[1]) for q in shape]


def _sg_cut(
    shape: Sequence[tuple[float, float]], site: Sequence[tuple[float, float]]
) -> list[tuple[float, float]]:
    """The part of the flat outline `shape` (u, v) inside the convex outline `site`."""
    out = [(u, v, 0.0) for u, v in shape]
    for (u0, v0), (u1, v1) in zip(site, [*site[1:], site[0]], strict=True):

        def keep(q: P3, u0: float = u0, v0: float = v0, u1: float = u1, v1: float = v1) -> float:
            return (v1 - v0) * (q[0] - u0) - (u1 - u0) * (q[1] - v0)

        out = _air_clipped(out, keep)
        if len(out) < 3:
            return []
    return [(q[0], q[1]) for q in out]


def _sg_lay(
    p: Painter,
    shape: Sequence[tuple[float, float]],
    surface: str,
    *,
    kerb: bool = False,
    fray: float = grounds.FRAY,
    seed: int = 0,
) -> None:
    """`surface` laid over the flat outline `shape` (u, v), if anything is left of it."""
    if len(shape) >= 3:
        grounds.lay_ground(p, AIR_SITE, shape, surface, kerb=kerb, fray=fray, seed=seed)


def _sg_bed(p: Painter, shape: Sequence[tuple[float, float]]) -> None:
    """A bed of the map's own grass kept in a paved yard over the flat outline `shape` (u, v):
    the paving cleared from it and a kerb laid round it."""
    if len(shape) < 3:
        return
    k = fineness()
    ax, ay = p.anchor
    hole = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(hole).polygon(
        [(ax + x * k, ay + y * k) for x, y in (_sg_at(u, v) for u, v in shape)], fill=255
    )
    p.image.putalpha(ImageChops.subtract(p.image.getchannel("A"), hole))
    for a, b in zip(shape, [*shape[1:], shape[0]], strict=True):
        _bar(p, _sg_at(*a), _sg_at(*b), grounds.KERB * M, grounds.KERB_STONE)


def _sg_box_uv(u0: float, u1: float, v0: float, v1: float) -> list[tuple[float, float]]:
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def _sg_strip(
    p: Painter, a: tuple[float, float], b: tuple[float, float], wide: float, surface: str
) -> None:
    """A strip of `surface` `wide` metres across from `a` to `b`, kept to the cell, its edges
    frayed a little."""
    (ua, va), (ub, vb) = a, b
    length = math.hypot(ub - ua, vb - va) or 1.0
    nu, nv = -(vb - va) / length * wide / 2, (ub - ua) / length * wide / 2
    shape = [(ua + nu, va + nv), (ub + nu, vb + nv), (ub - nu, vb - nv), (ua - nu, va - nv)]
    _sg_lay(p, _air_within(shape, SG_FOOT_K - 0.015), surface, fray=0.3, seed=7)


def _sg_line(
    p: Painter, a: tuple[float, float], b: tuple[float, float], z: float, wide: float, colour: RGB
) -> None:
    """A line `z` up from `a` to `b` over the ground, kept to the cell."""
    seg = _air_segment_in(_air_hexagon(SG_FOOT_K), a, b, 0.3)
    if seg:
        _sg_rod(p, (*seg[0], z), (*seg[1], z), wide, colour)


def _sg_rails(p: Painter, a: tuple[float, float], b: tuple[float, float]) -> None:
    """A siding on the ground from `a` to `b`: a bed of ballast, sleepers every 0.7 m and two
    steel rails, kept to the cell."""
    (ua, va), (ub, vb) = a, b
    length = math.hypot(ub - ua, vb - va)
    du, dv = (ub - ua) / length, (vb - va) / length
    _sg_strip(p, a, b, 3.4, "gravel")
    t = 0.35
    while t < length:
        cu, cv = ua + du * t, va + dv * t
        ends = [(cu - dv * 1.3, cv + du * 1.3), (cu + dv * 1.3, cv - du * 1.3)]
        if all(_sg_inside(*q, SG_ROOM + 0.3) for q in ends):
            _sg_rod(p, (*ends[0], 0.03), (*ends[1], 0.03), 0.24, (96, 76, 58))
        t += 0.7
    for s in (-0.72, 0.72):
        a1, b1 = (ua - dv * s, va + du * s), (ub - dv * s, vb + du * s)
        _sg_line(p, a1, b1, 0.08, 0.13, (86, 84, 82))
        _sg_line(p, a1, b1, 0.16, 0.07, (196, 198, 204))


def _sg_tree(p: Painter, u: float, v: float, high: float, rng: random.Random, k: int = 0) -> None:
    """A leafy tree `high` metres tall at (u, v): a trunk and a crown of clumps of leaves, lit
    from the left and dark in its shade, like a model tree of tufted foam."""
    dark, mid, light = LEAVES[k % len(LEAVES)]
    x, y = _sg_at(u, v)
    r = high * 0.3 * M
    _bar(p, (x, y), (x, y - high * 0.45 * M), 0.22 * M, TRUNK)
    cy = y - high * 0.62 * M
    p.blob(x - r, cy - r * 1.05, x + r, cy + r * 0.95, dark)
    for _ in range(5):
        dx, dy = rng.uniform(-0.55, 0.35) * r, rng.uniform(-0.7, 0.2) * r
        s = rng.uniform(0.45, 0.62) * r
        p.blob(x + dx - s, cy + dy - s, x + dx + s, cy + dy + s * 0.9, mid)
    for _ in range(3):
        dx, dy = rng.uniform(-0.6, 0.0) * r, rng.uniform(-0.85, -0.3) * r
        s = rng.uniform(0.25, 0.38) * r
        p.blob(x + dx - s, cy + dy - s, x + dx + s, cy + dy + s * 0.8, light)


def _sg_person(
    p: Painter, u: float, v: float, coat: RGB, legs: RGB = (52, 56, 70), hat: RGB | None = None
) -> None:
    """Someone 1.8 m tall standing at (u, v)."""
    x, y = _sg_at(u, v)
    _bar(p, (x - 0.1 * M, y), (x - 0.1 * M, y - 0.85 * M), 0.17 * M, shade(legs, 0.85))
    _bar(p, (x + 0.1 * M, y), (x + 0.1 * M, y - 0.85 * M), 0.17 * M, shade(legs, 0.7))
    body = [(-0.25, 0.8), (0.25, 0.8), (0.22, 1.48), (-0.22, 1.48)]
    p.polygon([(x + a * M, y - b * M) for a, b in body], coat)
    dark = [(0.06, 0.8), (0.25, 0.8), (0.22, 1.48), (0.06, 1.48)]
    p.polygon([(x + a * M, y - b * M) for a, b in dark], shade(coat, 0.78))
    p.blob(x - 0.13 * M, y - 1.76 * M, x + 0.13 * M, y - 1.46 * M, (226, 184, 152))
    if hat is not None:
        p.blob(x - 0.22 * M, y - 1.8 * M, x + 0.22 * M, y - 1.68 * M, hat)
        p.blob(x - 0.13 * M, y - 1.92 * M, x + 0.13 * M, y - 1.72 * M, hat)
    else:
        p.blob(x - 0.13 * M, y - 1.8 * M, x + 0.13 * M, y - 1.64 * M, (70, 52, 40))


def _sg_car_frame(u: float, v: float, z: float, heading: float):
    """Local metres of a car at (u, v, z) facing `heading` (0 along u, a quarter turn along -v):
    `a` forward, `w` to its left, `h` up."""
    ca, sa = math.cos(heading), math.sin(heading)

    def at(a: float, w: float, h: float) -> P3:
        return (u + a * ca - w * sa, v - a * sa - w * ca, z + h)

    return at


def _sg_wheels(
    p: Painter, at, base: float, track: float, r: float, heading: float, near: bool
) -> None:
    """The wheels of a car on its side turned to the eye if `near`, else on its far side: dark
    tyres round silver hubs."""
    shown = 1.0 if math.cos(heading) - math.sin(heading) > 0 else -1.0
    w = track * (shown if near else -shown)
    e1 = (math.cos(heading), -math.sin(heading), 0.0)
    for a in (-base / 2, base / 2):
        _sg_disc(p, at(a, w, r), e1, (0.0, 0.0, 1.0), r, (26, 26, 30))
        if near:
            _sg_disc(p, at(a, w * 1.03, r), e1, (0.0, 0.0, 1.0), r * 0.58, (172, 176, 184), 10)
            _sg_disc(p, at(a, w * 1.04, r), e1, (0.0, 0.0, 1.0), r * 0.2, (90, 94, 100), 8)


# The gigafactory --------------------------------------------------------------------------
GIGA_WHITE: RGB = (242, 243, 245)
GIGA_TRIM: RGB = (206, 210, 216)
GIGA_ROOF: RGB = (226, 228, 230)
GIGA_SOLAR: RGB = (36, 54, 98)
GIGA_CELL_LINE: RGB = (82, 106, 152)
GIGA_SILVER: RGB = (204, 210, 218)
GIGA_STEEL: RGB = (112, 118, 128)
GIGA_GLASS: RGB = (52, 70, 92)
GIGA_CONCRETE: RGB = (198, 196, 190)
GIGA_LINE: RGB = (232, 232, 228)
GIGA_RED: RGB = (206, 26, 34)
GIGA_FRAME: RGB = (72, 76, 84)
GIGA_CAR_PAINTS: tuple[RGB, ...] = (
    (188, 18, 28),
    (242, 242, 244),
    (188, 18, 28),
    (28, 30, 34),
    (242, 242, 244),
    (150, 154, 162),
    (188, 18, 28),
    (242, 242, 244),
    (84, 88, 96),
)

# The great hall: its ground, its eave in front and the top of its roof at the back.
GIGA_HALL = (-2.0, 36.0, 18.5, 46.0)
GIGA_EAVE, GIGA_TOP = 10.0, 13.0
GIGA_SIDING_U = 47.2


def _giga_roof_z(v: float) -> float:
    _, _, v0, v1 = GIGA_HALL
    return GIGA_EAVE + (GIGA_TOP - GIGA_EAVE) * (v - v0) / (v1 - v0)


def _giga_ev(
    p: Painter, u: float, v: float, colour: RGB, heading: float = math.pi / 2, z: float = 0.0
) -> None:
    """A new electric car 4.7 m long at (u, v), facing `heading`: a smooth low body with a
    short sloping bonnet, a glass cabin sweeping back into a fastback tail, black tyres round
    silver wheels."""
    at = _sg_car_frame(u, v, z, heading)

    def section(a: float, hw: float, low: float, high: float, round_off: float = 0.16) -> list[P3]:
        return [
            at(a, -hw, low),
            at(a, hw, low),
            at(a, hw, high - round_off),
            at(a, hw - round_off, high),
            at(a, -hw + round_off, high),
            at(a, -hw, high - round_off),
        ]

    _sg_wheels(p, at, 2.9, 0.86, 0.34, heading, False)
    body = [
        section(-2.35, 0.84, 0.3, 0.86, 0.12),
        section(-2.12, 0.93, 0.24, 0.96),
        section(1.5, 0.95, 0.22, 0.9),
        section(2.12, 0.9, 0.26, 0.74),
        section(2.35, 0.8, 0.32, 0.6, 0.12),
    ]
    _sg_loft(p, body, colour, gloss=0.5, edge=0.9)
    _sg_wheels(p, at, 2.9, 0.9, 0.34, heading, True)
    glass = (34, 42, 54)
    cabin = [
        section(-1.95, 0.84, 0.9, 1.0, 0.05),
        section(-0.95, 0.74, 0.92, 1.44, 0.2),
        section(0.3, 0.74, 0.92, 1.45, 0.2),
        section(1.25, 0.86, 0.86, 0.96, 0.05),
    ]
    _sg_loft(p, cabin, glass, gloss=0.7, edge=None)
    roof = [at(-0.9, -0.5, 1.45), at(-0.9, 0.5, 1.45), at(0.25, 0.5, 1.46), at(0.25, -0.5, 1.46)]
    _sg_face(p, roof, colour, gloss=0.5)


def _giga_ground(p: Painter) -> list[Point]:
    """The ground: an apron of concrete round the hall inside a kerb, a bed of grass kept
    under the trees by its end, the car park in asphalt with its bays marked, and the road down
    its side; the outline the shadows fall in."""
    site = _sg_site(2.3, 2.3, 2.3, 3.1, 2.3, 2.3)
    apron = [(-20, 16), (31, 16), (31, -20), (70, -20), (70, 70), (-20, 70)]
    _sg_lay(p, _sg_cut(apron, site), "concrete", kerb=True, seed=1)
    _sg_bed(p, _sg_cut(_sg_box_uv(-20, -2.6, 16, 70), site))
    park = _sg_cut(_sg_box_uv(-1, 31, -8.4, 17.2), _sg_site(3.1, 3.1, 3.1, 3.1, 3.1, 3.1))
    _sg_lay(p, park, "asphalt", kerb=True, seed=2)
    for va, vb in ((-7.8, -3.0), (-2.6, 2.2), (6.8, 11.6), (12.0, 16.8)):
        u = 0.0
        while u <= 31:
            seg = _air_segment_in(park, (u, va), (u, vb), 0.2)
            if seg:
                _sg_rod(p, (*seg[0], 0), (*seg[1], 0), 0.1, GIGA_LINE)
            u += 2.6
    for v in (-2.8, 11.8):
        seg = _air_segment_in(park, (-1, v), (31, v), 0.2)
        if seg:
            _sg_rod(p, (*seg[0], 0), (*seg[1], 0), 0.08, shade(GIGA_LINE, 0.9))
    for u in (4.0, 12.0, 20.0, 28.0):
        _sg_line(p, (u - 1.2, 4.5), (u + 1.2, 4.5), 0, 0.16, GIGA_LINE)
    _sg_lay(p, _sg_cut(_sg_box_uv(31.5, 36.5, -4, 46), site), "asphalt", kerb=True, seed=2)
    for v in (-2, 4, 10, 16, 22, 28, 34, 40):
        _sg_line(p, (34, v), (34, v + 3), 0, 0.12, GIGA_LINE)
    return [_sg_at(u, v) for u, v in _air_hexagon(SG_FOOT_K)]


def _giga_wall(p: Painter) -> None:
    """The hall's walls: white cladding ruled by its panel joints, a band of dark glass high
    under the eave, loading doors along it, and a glazed entrance at its lit corner."""
    u0, u1, v0, v1 = GIGA_HALL
    _sg_face(
        p, [(u0, v0, 0.0), (u1, v0, 0.0), (u1, v0, GIGA_EAVE), (u0, v0, GIGA_EAVE)], GIGA_WHITE
    )
    _sg_face(p, [(u1, v0, 0.0), (u1, v1, 0.0), (u1, v1, GIGA_TOP), (u1, v0, GIGA_EAVE)], GIGA_WHITE)
    lit_joint = shade(GIGA_WHITE, 0.9)
    dark_joint = shade(_air_lit(GIGA_WHITE, (1, 0, 0)), 0.92)
    u = u0 + 2.0
    while u < u1 - 0.5:
        _sg_rod(p, (u, v0, 0.6), (u, v0, GIGA_EAVE - 0.2), 0.05, lit_joint)
        u += 2.0
    for z in (3.4, 6.8):
        _sg_rod(p, (u0, v0, z), (u1, v0, z), 0.05, lit_joint)
    v = v0 + 2.0
    while v < v1 - 0.5:
        _sg_rod(p, (u1, v, 0.6), (u1, v, _giga_roof_z(v) - 0.2), 0.05, dark_joint)
        v += 2.0
    for z in (3.4, 6.8):
        _sg_rod(p, (u1, v0, z), (u1, v1, z), 0.05, dark_joint)
    rise = GIGA_TOP - GIGA_EAVE
    _sg_face(
        p,
        [(u0 + 0.6, v0, 8.0), (u1 - 0.6, v0, 8.0), (u1 - 0.6, v0, 9.2), (u0 + 0.6, v0, 9.2)],
        GIGA_GLASS,
        gloss=0.4,
    )
    _sg_face(
        p,
        [
            (u1, v0 + 0.6, 8.0),
            (u1, v1 - 0.6, 8.0 + rise),
            (u1, v1 - 0.6, 9.2 + rise),
            (u1, v0 + 0.6, 9.2),
        ],
        GIGA_GLASS,
        gloss=0.4,
    )
    _sg_face(
        p,
        [(u0, v0, 6.5), (u1, v0, 6.5), (u1, v0, 7.6), (u0, v0, 7.6)],
        GIGA_RED,
        gloss=0.2,
    )
    _sg_face(
        p,
        [(u1, v0, 6.5), (u1, v1, 6.5), (u1, v1, 7.6), (u1, v0, 7.6)],
        GIGA_RED,
        gloss=0.2,
    )
    for va in (23.0, 29.0, 35.0):
        _sg_face(
            p,
            [(u1, va, 0.0), (u1, va + 4.0, 0.0), (u1, va + 4.0, 4.6), (u1, va, 4.6)],
            (150, 156, 164),
        )
        for z in (0.9, 1.8, 2.7, 3.6):
            _sg_rod(p, (u1, va + 0.1, z), (u1, va + 3.9, z), 0.05, (122, 128, 136))
        _sg_box(p, u1, u1 + 0.9, va - 0.3, va + 4.3, 4.6, 4.95, GIGA_RED, edge=0.8)
    _sg_rod(p, (u0, v0, 0.35), (u1, v0, 0.35), 0.4, (176, 178, 182))
    _sg_rod(p, (u1, v0, 0.35), (u1, v1, 0.35), 0.4, (150, 152, 156))
    _sg_face(
        p,
        [(u0, v0, 0.0), (u0 + 10.0, v0, 0.0), (u0 + 10.0, v0, 5.2), (u0, v0, 5.2)],
        GIGA_GLASS,
        gloss=0.55,
    )
    for k in range(1, 10):
        _sg_rod(p, (u0 + k, v0, 0.0), (u0 + k, v0, 5.2), 0.05, (150, 162, 176))
    _sg_rod(p, (u0, v0, 2.6), (u0 + 10.0, v0, 2.6), 0.05, (150, 162, 176))
    for s in (u0 + 0.12, u0 + 9.88):
        _sg_box(p, s - 0.22, s + 0.22, v0 - 0.3, v0, 0.0, 5.2, GIGA_RED, edge=0.8)
    _sg_box(p, u0 + 3.6, u0 + 6.4, v0 - 0.25, v0, 0.0, 3.0, GIGA_RED, edge=0.8)
    _sg_face(
        p,
        [
            (u0 + 3.9, v0 - 0.26, 0.0),
            (u0 + 6.1, v0 - 0.26, 0.0),
            (u0 + 6.1, v0 - 0.26, 2.75),
            (u0 + 3.9, v0 - 0.26, 2.75),
        ],
        GIGA_GLASS,
        gloss=0.55,
    )
    _sg_rod(p, (u0 + 5.0, v0 - 0.27, 0.0), (u0 + 5.0, v0 - 0.27, 2.75), 0.06, (150, 162, 176))
    _sg_box(p, u0 - 0.4, u0 + 10.4, v0 - 2.6, v0, 5.2, 5.7, GIGA_RED, GIGA_WHITE, edge=0.8)
    for ua in (16.0, 23.0, 30.0):
        _sg_face(
            p,
            [(ua, v0, 0.0), (ua + 4.2, v0, 0.0), (ua + 4.2, v0, 4.8), (ua, v0, 4.8)],
            (158, 164, 172),
        )
        for z in (0.95, 1.9, 2.85, 3.8):
            _sg_rod(p, (ua + 0.1, v0, z), (ua + 4.1, v0, z), 0.05, (130, 136, 144))
        _sg_box(p, ua - 0.3, ua + 4.5, v0 - 0.9, v0, 4.8, 5.15, GIGA_RED, edge=0.8)
    _sg_rod(p, (u0, v0, GIGA_EAVE), (u1, v0, GIGA_EAVE), 0.24, GIGA_TRIM)
    _sg_rod(p, (u1, v0, GIGA_EAVE), (u1, v1, GIGA_TOP), 0.24, shade(GIGA_TRIM, 0.85))


def _giga_roof(p: Painter) -> None:
    """The long roof sloping gently to the front, covered in solar panels row on row, each row
    a dark blue band ruled into its modules and catching the sky, with walkways between them
    and the plant on the back of the roof."""
    u0, u1, v0, v1 = GIGA_HALL
    z = _giga_roof_z
    _sg_face(p, [(u0, v0, z(v0)), (u1, v0, z(v0)), (u1, v1, z(v1)), (u0, v1, z(v1))], GIGA_ROOF)
    lift = 0.12
    va, row = v0 + 0.9, 0
    while va + 2.0 < v1 - 2.8:
        vb = va + 2.0
        ua, ub = u0 + 0.9, u1 - 0.9
        rect = [
            (ua, va, z(va) + lift),
            (ub, va, z(va) + lift),
            (ub, vb, z(vb) + lift),
            (ua, vb, z(vb) + lift),
        ]
        _sg_face(p, rect, GIGA_SOLAR, gloss=0.3)
        for k in range(6):
            t0, t1 = k / 6, (k + 1) / 6
            glow = 1.0 + 0.16 * max(0.0, 1 - abs((t0 + t1) / 2 - 0.25 - 0.06 * row) * 3)
            if glow > 1.01:
                part = [
                    (ua + (ub - ua) * t0, va, z(va) + lift),
                    (ua + (ub - ua) * t1, va, z(va) + lift),
                    (ua + (ub - ua) * t1, vb, z(vb) + lift),
                    (ua + (ub - ua) * t0, vb, z(vb) + lift),
                ]
                _sg_face(p, part, shade(GIGA_SOLAR, glow), gloss=0.3)
        mid = (va + vb) / 2
        _sg_rod(p, (ua, mid, z(mid) + lift), (ub, mid, z(mid) + lift), 0.04, GIGA_CELL_LINE)
        uu = ua + 1.05
        while uu < ub - 0.1:
            _sg_rod(p, (uu, va, z(va) + lift), (uu, vb, z(vb) + lift), 0.045, GIGA_CELL_LINE)
            uu += 1.05
        _sg_rod(p, (ua, va, z(va) + lift), (ub, va, z(va) + lift), 0.07, (150, 170, 206))
        _sg_rod(p, (ua, vb, z(vb) + lift), (ub, vb, z(vb) + lift), 0.09, (176, 182, 192))
        va, row = vb + 0.6, row + 1
    for ua in (2.0, 12.5, 23.0):
        _sg_box(
            p,
            ua,
            ua + 3.4,
            v1 - 2.3,
            v1 - 0.6,
            z(v1 - 2.3),
            z(v1) + 1.3,
            GIGA_SILVER,
            (228, 232, 238),
        )
        for k in range(1, 4):
            _sg_rod(
                p,
                (ua + k * 0.85, v1 - 2.3, z(v1 - 2.3) + 0.2),
                (ua + k * 0.85, v1 - 2.3, z(v1) + 1.1),
                0.05,
                (160, 166, 176),
            )
        _sg_rod(p, (ua, v1 - 2.3, z(v1) + 1.05), (ua + 3.4, v1 - 2.3, z(v1) + 1.05), 0.22, GIGA_RED)
        _sg_rod(
            p,
            (ua + 3.4, v1 - 2.3, z(v1) + 1.05),
            (ua + 3.4, v1 - 0.6, z(v1) + 1.05),
            0.22,
            shade(GIGA_RED, 0.8),
        )
        x, y = _sg_at(ua + 1.7, v1 - 1.45, z(v1) + 1.35)
        p.blob(x - 0.7 * M, y - 0.35 * M, x + 0.7 * M, y + 0.35 * M, (78, 82, 90))
    _sg_rod(p, (u0, v0, z(v0) + 0.18), (u1, v0, z(v0) + 0.18), 0.22, GIGA_WHITE)
    _sg_rod(p, (u1, v0, z(v0) + 0.18), (u1, v1, z(v1) + 0.18), 0.22, shade(GIGA_WHITE, 0.85))


def _giga_column(p: Painter, u: float, v: float, r: float, high: float) -> None:
    """A slim column of polished stainless steel on a concrete plinth, banded at its seams and
    rounded over at its head, with a grated platform and handrail round the top and a ladder
    up the side turned to the eye."""
    _sg_box(p, u - r - 0.5, u + r + 0.5, v - r - 0.5, v + r + 0.5, 0, 0.5, GIGA_CONCRETE)
    dome = [
        (high + r * (1 - math.cos(t)) * 0.0 + r * math.sin(t) * 0.55, r * math.cos(t))
        for t in (0.0, 0.5, 0.9, 1.25, 1.5)
    ]
    _sg_turned(p, u, v, [(0.5, r), (high, r), *dome[1:]], GIGA_SILVER, gloss=0.55, steps=22)
    for h in (high * 0.36, high * 0.68):
        _sg_band(p, u, v, r + 0.04, h, h + 0.4, GIGA_RED, 0.25)
    rail = (150, 156, 166)
    ring = [
        (u + (r + 0.7) * math.cos(t), v + (r + 0.7) * math.sin(t))
        for t in (k * math.pi / 10 for k in range(21))
    ]
    front = [q for q in ring if (q[0] - u) - (q[1] - v) > -0.4 * r]
    for (ua, va), (ub, vb) in pairwise(front):
        _sg_rod(p, (ua, va, high - 0.6), (ub, vb, high - 0.6), 0.1, shade(rail, 0.8))
        _sg_rod(p, (ua, va, high + 0.45), (ub, vb, high + 0.45), 0.06, GIGA_RED)
    for ua, va in front[::3]:
        _sg_rod(p, (ua, va, high - 0.6), (ua, va, high + 0.45), 0.05, rail)
    lu, lv = u + r + 0.05, v - r * 0.3
    for dv in (-0.22, 0.22):
        _sg_rod(p, (lu, lv + dv, 0.5), (lu, lv + dv, high - 0.6), 0.05, GIGA_STEEL)
    h = 0.9
    while h < high - 0.7:
        _sg_rod(p, (lu, lv - 0.22, h), (lu, lv + 0.22, h), 0.035, GIGA_STEEL)
        h += 0.4


def _giga_process(p: Painter) -> None:
    """The process plant beside the hall's shaded end: three slim stainless columns of
    different heights and a domed tank, a great square duct carried over from the hall's roof
    to them, and a rack of pipes in red, yellow and silver along the road."""
    _sg_lay(
        p,
        _sg_cut(_sg_box_uv(37, 45.5, 24, 46), _air_hexagon(SG_FOOT_K)),
        "concrete",
        kerb=True,
        seed=3,
    )
    _sg_turned(
        p,
        41.6,
        28.4,
        [(0.0, 2.5), (6.8, 2.5), (7.8, 2.0), (8.4, 1.2), (8.6, 0.5)],
        GIGA_SILVER,
        gloss=0.5,
        steps=24,
    )
    for h in (2.3, 4.6):
        _sg_band(p, 41.6, 28.4, 2.54, h, h + 0.16, shade(GIGA_SILVER, 0.9), 0.2)
    _sg_band(p, 41.6, 28.4, 2.54, 6.0, 6.5, GIGA_RED, 0.2)
    _giga_column(p, 39.4, 42.6, 1.35, 21.0)
    _sg_box(p, 36.0, 40.4, 38.6, 40.2, 15.0, 16.6, GIGA_SILVER, (228, 232, 238))
    _sg_rod(p, (36.0, 38.6, 16.4), (40.4, 38.6, 16.4), 0.18, GIGA_RED)
    for k in range(1, 6):
        _sg_rod(
            p, (36.0 + k * 0.75, 38.6, 15.05), (36.0 + k * 0.75, 38.6, 16.55), 0.05, (176, 182, 190)
        )
    _giga_column(p, 41.8, 38.4, 1.15, 17.0)
    _sg_rod(p, (40.6, 39.3, 14.2), (40.6, 39.3, 0.4), 0.26, GIGA_STEEL)
    _giga_column(p, 42.6, 33.8, 1.3, 13.5)
    rack = (44.8, 25.0, 39.6)
    for vv in (rack[1], (rack[1] + rack[2]) / 2, rack[2]):
        _sg_rod(p, (rack[0] - 0.6, vv, 0.0), (rack[0] - 0.6, vv, 4.6), 0.2, GIGA_STEEL)
        _sg_rod(p, (rack[0] + 0.6, vv, 0.0), (rack[0] + 0.6, vv, 4.6), 0.2, GIGA_STEEL)
        _sg_rod(p, (rack[0] - 0.6, vv, 4.5), (rack[0] + 0.6, vv, 4.5), 0.16, GIGA_STEEL)
    for du, h, r, colour in (
        (-0.3, 4.95, 0.3, GIGA_RED),
        (0.3, 4.95, 0.3, GIGA_SILVER),
        (0.0, 5.6, 0.22, GIGA_WHITE),
    ):
        _sg_pipe(p, (rack[0] + du, rack[1], h), (rack[0] + du, rack[2], h), r, colour, 0.35)


def _giga_packs(p: Painter) -> None:
    """Rows of white battery cabinets, the works' own storage, on a gravel pad by the road."""
    _sg_lay(
        p,
        _sg_cut(_sg_box_uv(37.5, 45.5, 9, 22.5), _air_hexagon(SG_FOOT_K)),
        "gravel",
        kerb=True,
        seed=4,
    )
    for va in (19.5, 15.0, 10.5):
        for ua in (38.2, 42.0):
            _sg_box(p, ua, ua + 3.1, va, va + 1.7, 0.0, 2.5, GIGA_WHITE, (232, 234, 238), edge=0.84)
            for k in range(1, 4):
                _sg_rod(
                    p, (ua + k * 0.78, va, 0.2), (ua + k * 0.78, va, 2.3), 0.04, (198, 202, 208)
                )
            _sg_rod(p, (ua, va, 2.05), (ua + 3.1, va, 2.05), 0.16, GIGA_RED)
            _sg_rod(p, (ua + 3.1, va, 2.05), (ua + 3.1, va + 1.7, 2.05), 0.16, shade(GIGA_RED, 0.8))


def _giga_carport(p: Painter) -> None:
    """A charging bay at the front of the lot: cars nosed up to white posts with red rings of
    light, under a light canopy roofed in solar panels on slim steel legs."""
    u0, u1, v0, v1 = 32.6, 46.0, -1.4, 4.4
    bays = [u0 + 1.4 + k * 2.65 for k in range(5)]
    bays = [cu for cu in bays if _sg_inside(cu + 1.0, v0 - 0.6, 0.6)]
    z0, tilt = 3.4, 0.08
    for cu in (u0, u1):
        cv = v1 - 0.3
        if _sg_inside(cu, cv, 0.3):
            _sg_rod(p, (cu, cv, 0.0), (cu, cv, z0 + tilt * (cv - v0)), 0.22, GIGA_RED)
    for k, cu in sorted(enumerate(bays), key=lambda c: c[1]):
        _giga_ev(p, cu, v0 + 2.95, GIGA_CAR_PAINTS[(k * 4 + 1) % len(GIGA_CAR_PAINTS)])
        _sg_box(p, cu - 0.2, cu + 0.2, v0 - 0.15, v0 + 0.25, 0, 1.6, GIGA_RED, edge=0.8)
        _sg_box(p, cu - 0.21, cu + 0.21, v0 - 0.16, v0 + 0.26, 1.2, 1.36, GIGA_WHITE, edge=None)
        _sg_rod(p, (cu + 0.2, v0, 1.0), (cu + 0.5, v0 + 0.7, 0.55), 0.06, (30, 30, 34))
    corners = [
        _sg_clamp(c)
        for c in (
            (u0 - 0.2, v0 + 0.6),
            (u1 + 0.2, v0 + 0.6),
            (u1 + 0.2, v1 + 0.6),
            (u0 - 0.2, v1 + 0.6),
        )
    ]
    _sg_solid(
        p,
        [(cu, cv, z0 + tilt * (cv - v0)) for cu, cv in corners],
        [(cu, cv, z0 + 0.18 + tilt * (cv - v0)) for cu, cv in corners],
        GIGA_RED,
        GIGA_SOLAR,
        gloss=0.3,
    )
    (ua, va), (ub, _), (_, vb), _ = corners
    lift = 0.2
    uu = ua + 1.05
    while uu < ub - 0.1:
        _sg_rod(
            p,
            (uu, va, z0 + tilt * (va - v0) + lift),
            (uu, vb, z0 + tilt * (vb - v0) + lift),
            0.045,
            GIGA_CELL_LINE,
        )
        uu += 1.05
    mid = (va + vb) / 2
    _sg_rod(
        p,
        (ua, mid, z0 + tilt * (mid - v0) + lift),
        (ub, mid, z0 + tilt * (mid - v0) + lift),
        0.05,
        GIGA_CELL_LINE,
    )
    _sg_rod(
        p,
        (ua, va, z0 + tilt * (va - v0) + lift),
        (ub, va, z0 + tilt * (va - v0) + lift),
        0.07,
        (150, 170, 206),
    )


def _sg_clamp(c: tuple[float, float]) -> tuple[float, float]:
    """`c` drawn in towards the middle of the cell until it lies on the ground."""
    u, v = c
    for _ in range(40):
        if _sg_inside(u, v, 0.6):
            return u, v
        u, v = u + (22.5 - u) * 0.03, v + (22.5 - v) * 0.03
    return u, v


def _giga_turbine(
    p: Painter, u: float, v: float, hub: float, blade: float, turn: float, spin: float
) -> None:
    """A wind turbine: a white tapering tower on its foundation, the nacelle turned `turn` from
    facing along -v, and three slender blades `blade` metres long, set `spin` round."""
    white = (238, 240, 242)
    _sg_box(p, u - 1.6, u + 1.6, v - 1.6, v + 1.6, 0, 0.35, GIGA_CONCRETE)
    _sg_turned(p, u, v, [(0.35, 1.05), (hub - 0.8, 0.5)], white, gloss=0.2, steps=16)
    face = (math.sin(turn), -math.cos(turn), 0.0)
    across = (math.cos(turn), math.sin(turn), 0.0)
    back = (u - face[0] * 2.6, v - face[1] * 2.6, hub)
    front = (u + face[0] * 1.0, v + face[1] * 1.0, hub)
    nose = (u + face[0] * 1.9, v + face[1] * 1.9, hub)
    _sg_pipe(p, back, front, 0.72, white, 0.25)
    root = (u + face[0] * 1.5, v + face[1] * 1.5, hub)
    for k in range(3):
        a = spin + k * 2 * math.pi / 3
        ca, sa = math.cos(a), math.sin(a)

        def at(r: float, w: float, ca: float = ca, sa: float = sa) -> P3:
            s = r * ca - w * sa
            return (root[0] + across[0] * s, root[1] + across[1] * s, root[2] + r * sa + w * ca)

        shape = [
            at(0.5, -0.32),
            at(2.2, -0.5),
            at(blade, -0.05),
            at(blade, 0.05),
            at(2.2, 0.22),
            at(0.5, 0.32),
        ]
        p.polygon([_sg_at(*q) for q in shape], (244, 245, 247), (172, 176, 184))
    _sg_pipe(p, front, nose, 0.55, (246, 246, 248), 0.3)


def _giga_carrier(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A double-deck car carrier 15 m long on the siding running along v, its open decks loaded
    with new cars behind their railings."""
    half = 7.5
    frame = GIGA_FRAME
    for b in (-5.2, 5.2):
        _sg_box(p, u - 0.9, u + 0.9, v + b - 1.2, v + b + 1.2, 0.15, 0.95, (52, 52, 56))
        for c in (-0.85, 0.85):
            _sg_disc(p, (u + 0.95, v + b + c, 0.48), (0, 1, 0), (0, 0, 1), 0.44, (64, 64, 68), 12)
            _sg_disc(p, (u + 0.97, v + b + c, 0.48), (0, 1, 0), (0, 0, 1), 0.16, (150, 150, 154), 8)
    _sg_box(p, u - 1.45, u + 1.45, v - half, v + half, 0.95, 1.3, frame, (118, 120, 124))
    paints = [GIGA_CAR_PAINTS[rng.randrange(len(GIGA_CAR_PAINTS))] for _ in range(6)]
    for k in range(3):
        _giga_ev(p, u, v + 4.8 - k * 4.8, paints[k], heading=math.pi / 2, z=1.3)
    for b in range(-7, 8, 2):
        _sg_rod(p, (u + 1.45, v + b + 0.5, 1.3), (u + 1.45, v + b + 0.5, 3.2), 0.12, frame)
    _sg_box(p, u - 1.45, u + 1.45, v - half, v + half, 3.0, 3.25, frame, (118, 120, 124))
    for k in range(3):
        _giga_ev(p, u, v + 4.8 - k * 4.8, paints[3 + k], heading=math.pi / 2, z=3.25)
    for b in range(-7, 8, 2):
        _sg_rod(p, (u + 1.45, v + b + 0.5, 3.25), (u + 1.45, v + b + 0.5, 4.3), 0.1, frame)
    _sg_rod(p, (u + 1.45, v - half, 4.3), (u + 1.45, v + half, 4.3), 0.1, frame)
    _sg_rod(p, (u + 1.45, v - half, 2.0), (u + 1.45, v + half, 2.0), 0.08, shade(frame, 0.9))


def _giga_car_park(p: Painter, rng: random.Random) -> None:
    """The lot of new cars waiting to go out, row on row in their bays, of every paint, a few
    bays empty."""
    spots = []
    for va, vb in ((-7.8, -3.0), (-2.6, 2.2), (6.8, 11.6), (12.0, 16.8)):
        u = 1.3
        while u < 31:
            corners = [
                (u - 1.0, va + 0.1),
                (u + 1.0, va + 0.1),
                (u + 1.0, vb - 0.1),
                (u - 1.0, vb - 0.1),
            ]
            filled = all(_sg_inside(cu, cv, 0.5) for cu, cv in corners) and rng.random() > 0.08
            if filled and all(_sg_inside(cu, cv, SG_ROOM + 0.5) for cu, cv in corners):
                spots.append((u, (va + vb) / 2))
            u += 2.6
    spots.sort(key=lambda s: s[0] - s[1])
    for u, v in spots:
        _giga_ev(p, u, v, GIGA_CAR_PAINTS[rng.randrange(len(GIGA_CAR_PAINTS))])


def gigafactory() -> Sprite:
    """A battery gigafactory filling its cell: one vast low white hall under a long roof sloping
    gently to the front and covered in solar panels, silver process towers beside it with a
    duct over to its roof, rows of new electric cars on the lot before it, a charging bay under
    a solar canopy, white battery cabinets by the road, a siding where car carriers stand loaded
    on both decks, and wind turbines turning at the edge of the site."""
    rng = random.Random(2030)
    p = Painter(72, 96, (36, 66))
    outline = _giga_ground(p)
    u0, u1, v0, v1 = GIGA_HALL
    hall = [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (0.0, GIGA_TOP)]
    _sg_shadows(
        p,
        outline,
        [
            hall,
            _sg_cube(38.2, 40.6, 41.4, 43.8, 0, 22),
            _sg_cube(40.8, 42.8, 37.4, 39.4, 0, 18),
            _sg_cube(41.4, 43.8, 32.6, 35.0, 0, 14.5),
            _sg_cube(39.4, 43.8, 26.2, 30.6, 0, 8.6),
            _sg_cube(38, 46, 10, 21, 0, 2.5),
            _sg_cube(-5.6, -4.4, 17.0, 18.2, 0, 20),
            _sg_cube(GIGA_SIDING_U - 1.4, GIGA_SIDING_U + 1.4, 5.5, 37.1, 0, 5),
        ],
    )
    _sg_rails(p, (GIGA_SIDING_U, -6.0), (GIGA_SIDING_U, 44.0))
    _sg_box(p, GIGA_SIDING_U - 1.0, GIGA_SIDING_U + 1.0, 37.3, 37.9, 0.0, 1.2, (196, 50, 44))
    _giga_turbine(p, -3.0, 45.0, 24.0, 9.0, 0.5, 0.5)
    _giga_turbine(p, 18.0, 52.0, 24.0, 9.0, 0.5, 1.4)
    trees = [
        (u, v)
        for u, v in ((-6, 30), (-4, 36), (6, 50), (12, 52), (20, 54), (-8, 24))
        if _sg_inside(u, v, 1.0)
    ]
    for k, (u, v) in enumerate(trees):
        if u - v < -30:
            _sg_tree(p, u, v, 6.0, rng, k)
    _giga_wall(p)
    _giga_roof(p)
    _giga_process(p)
    _giga_packs(p)
    _giga_carrier(p, GIGA_SIDING_U, 29.6, rng)
    _giga_carrier(p, GIGA_SIDING_U, 13.0, rng)
    _giga_car_park(p, rng)
    _giga_carport(p)
    for k, (u, v) in enumerate(trees):
        if u - v >= -30:
            _sg_tree(p, u, v, 6.0, rng, k)
    _giga_turbine(p, -5.0, 17.6, 20.0, 8.0, 0.35, 2.4)
    return p.sprite()


# The film studio ---------------------------------------------------------------------------
STUDIO_STUCCO: RGB = (234, 222, 196)
STUDIO_TRIM: RGB = (204, 186, 152)
STUDIO_ROOF: RGB = (150, 156, 158)
STUDIO_DOOR: RGB = (104, 116, 104)
STUDIO_RUT: RGB = (112, 90, 62)
STUDIO_TILE: RGB = (184, 92, 60)
STUDIO_PLYWOOD: RGB = (206, 180, 136)
STUDIO_BATTEN: RGB = (160, 122, 82)
STUDIO_GLOW: RGB = (255, 240, 184)
STUDIO_GOLD: RGB = (232, 190, 70)
STUDIO_IRON: RGB = (44, 44, 48)
STUDIO_CAR_PAINTS: tuple[RGB, ...] = (
    (34, 34, 38),
    (120, 30, 36),
    (232, 222, 196),
    (40, 70, 56),
    (36, 46, 84),
)

# The sound stages in a row at the back of the lot: ground (u0, u1, v0, v1) of each.
STUDIO_STAGES = ((-2.0, 9.0, 26.0, 44.0), (11.5, 22.5, 27.0, 45.0), (25.0, 36.0, 26.0, 44.0))
STUDIO_WALL, STUDIO_RISE = 9.0, 3.6
# The western street: the line of its fronts, and the backs of the New York flats across it.
STUDIO_FRONTS_V = 16.0
STUDIO_FLATS_V = 1.0


def _studio_arch(u0: float, u1: float, steps: int = 14) -> list[tuple[float, float]]:
    """The outline (u, z) of a stage's arched roof from eave to eave."""
    return [
        (
            u0 + (u1 - u0) * t,
            STUDIO_WALL + STUDIO_RISE * math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2)) ** 0.8,
        )
        for t in (k / steps for k in range(steps + 1))
    ]


def _studio_stage(p: Painter, u0: float, u1: float, v0: float, v1: float) -> None:
    """A sound stage: a great windowless box of cream stucco under an arched roof of ribbed grey
    sheet, pilasters down its long wall, an elephant door in its gable big enough for scenery
    with a small door beside it under the red light, a vent high in the gable, and a fire stair
    and a silver duct climbing its side."""
    arch = _studio_arch(u0, u1)
    middle = ((u0 + u1) / 2, (v0 + v1) / 2, STUDIO_WALL - 2)
    strips = []
    for (ua, za), (ub, zb) in pairwise(arch):
        quad = [(ua, v0, za), (ub, v0, zb), (ub, v1 + 0.3, zb), (ua, v1 + 0.3, za)]
        n = _sg_facing(quad, middle)
        if n is not None:
            strips.append((quad, n))
    for quad, n in strips:
        tone = _air_lit(STUDIO_ROOF, n, 0.25)
        p.polygon([_sg_at(*q) for q in quad], tone, tone)
    for quad, n in strips:
        rib = shade(_air_lit(STUDIO_ROOF, n, 0.25), 0.86)
        (ua, _, za), (ub, _, zb) = quad[0], quad[1]
        v = v0 + 1.2
        while v < v1:
            _sg_rod(p, (ua, v, za + 0.02), (ub, v, zb + 0.02), 0.07, rib)
            v += 1.2
    lit_crest = max(strips, key=lambda s: _air_lit(STUDIO_ROOF, s[1], 0.25))[0]
    _sg_rod(
        p,
        (lit_crest[0][0], v0 + 0.3, lit_crest[0][2]),
        (lit_crest[0][0], v1, lit_crest[0][2]),
        0.12,
        shade(STUDIO_ROOF, 1.28),
    )
    side = [(u1, v0, 0.0), (u1, v1, 0.0), (u1, v1, STUDIO_WALL), (u1, v0, STUDIO_WALL)]
    _sg_face(p, side, STUDIO_STUCCO)
    _sg_face(p, [(u1, v0, 0.0), (u1, v1, 0.0), (u1, v1, 0.7), (u1, v0, 0.7)], STUDIO_TRIM)
    v = v0 + 3.0
    while v < v1 - 1.0:
        _sg_box(p, u1, u1 + 0.35, v - 0.4, v + 0.4, 0.0, STUDIO_WALL - 0.2, STUDIO_STUCCO, edge=0.9)
        v += 4.5
    _sg_rod(
        p, (u1, v0, STUDIO_WALL - 0.1), (u1, v1, STUDIO_WALL - 0.1), 0.25, shade(STUDIO_TRIM, 0.85)
    )
    gable = [(u0, v0, 0.0), (u1, v0, 0.0), *[(u, v0, z) for u, z in reversed(arch)]]
    _sg_face(p, gable, STUDIO_STUCCO)
    _sg_face(p, [(u0, v0, 0.0), (u1, v0, 0.0), (u1, v0, 0.7), (u0, v0, 0.7)], STUDIO_TRIM)
    w = u1 - u0
    d0, d1 = u0 + w * 0.36, u0 + w * 0.86
    _sg_box(p, d0 - 0.25, d1 + 0.25, v0 - 0.3, v0, 0.0, 7.4, STUDIO_TRIM, edge=0.85)
    _sg_face(
        p,
        [(d0, v0 - 0.31, 0.0), (d1, v0 - 0.31, 0.0), (d1, v0 - 0.31, 7.0), (d0, v0 - 0.31, 7.0)],
        STUDIO_DOOR,
    )
    mid = (d0 + d1) / 2
    _sg_rod(p, (mid, v0 - 0.33, 0.0), (mid, v0 - 0.33, 7.0), 0.07, shade(STUDIO_DOOR, 0.7))
    for z in (1.6, 3.4, 5.2):
        _sg_rod(p, (d0, v0 - 0.33, z), (d1, v0 - 0.33, z), 0.05, shade(STUDIO_DOOR, 0.8))
    _sg_rod(p, (d0 - 0.4, v0 - 0.4, 7.45), (d1 + 0.4, v0 - 0.4, 7.45), 0.14, (90, 92, 96))
    s0 = u0 + w * 0.1
    _sg_face(
        p, [(s0, v0, 0.0), (s0 + 1.1, v0, 0.0), (s0 + 1.1, v0, 2.2), (s0, v0, 2.2)], (126, 74, 56)
    )
    _sg_box(p, s0 + 0.35, s0 + 0.75, v0 - 0.3, v0, 2.6, 3.0, (230, 40, 34), edge=0.7)
    x, y = _sg_at(s0 + 0.55, v0 - 0.32, 2.8)
    p.soft([(x - 0.6 * M, y - 0.5 * M, x + 0.6 * M, y + 0.5 * M)], (255, 90, 70), 0.35, 0.3)
    _sg_box(p, s0 - 0.3, s0 + 1.4, v0 - 0.9, v0, 2.3, 2.5, STUDIO_TRIM, edge=0.85)
    top_z = STUDIO_WALL + STUDIO_RISE
    vu = (u0 + u1) / 2
    _sg_face(
        p,
        [
            (vu - 1.2, v0, top_z - 3.4),
            (vu + 1.2, v0, top_z - 3.4),
            (vu + 1.2, v0, top_z - 1.6),
            (vu - 1.2, v0, top_z - 1.6),
        ],
        (92, 96, 96),
    )
    for z in (top_z - 3.1, top_z - 2.7, top_z - 2.3, top_z - 1.9):
        _sg_rod(p, (vu - 1.15, v0 - 0.02, z), (vu + 1.15, v0 - 0.02, z), 0.07, (150, 154, 156))
    for (ua, za), (ub, zb) in pairwise(arch):
        _sg_rod(
            p, (ua, v0 - 0.12, za + 0.05), (ub, v0 - 0.12, zb + 0.05), 0.3, shade(STUDIO_ROOF, 0.8)
        )
    crown = STUDIO_WALL + STUDIO_RISE
    for t in (0.3, 0.55, 0.8):
        cv = v0 + (v1 - v0) * t
        _sg_turned(
            p,
            (u0 + u1) / 2,
            cv,
            [(crown - 0.1, 0.45), (crown + 0.7, 0.45)],
            (176, 180, 182),
            gloss=0.3,
            steps=12,
        )
        _sg_turned(
            p,
            (u0 + u1) / 2,
            cv,
            [(crown + 0.7, 0.7), (crown + 0.85, 0.7), (crown + 1.15, 0.2)],
            (150, 154, 156),
            gloss=0.3,
            steps=12,
        )
    _studio_fire_stair(p, u1, v0 + (v1 - v0) * 0.62)
    duct = (198, 204, 210)
    dv = v0 + (v1 - v0) * 0.28
    _sg_box(
        p,
        u1 + 0.1,
        u1 + 1.1,
        dv - 0.6,
        dv + 0.6,
        0.0,
        STUDIO_WALL + 0.8,
        duct,
        (220, 224, 228),
        gloss=0.2,
    )
    _sg_box(
        p,
        u1 - 2.4,
        u1 + 1.1,
        dv - 0.6,
        dv + 0.6,
        STUDIO_WALL + 0.8,
        STUDIO_WALL + 1.6,
        duct,
        (220, 224, 228),
        gloss=0.2,
    )


def _studio_fire_stair(p: Painter, u: float, v: float) -> None:
    """An iron fire stair on a stage's long wall: two flights to a landing and a door."""
    _sg_face(
        p,
        [(u, v - 0.6, 5.0), (u, v + 0.6, 5.0), (u, v + 0.6, 7.2), (u, v - 0.6, 7.2)],
        (126, 74, 56),
    )
    for (va, za), (vb, zb) in (((v - 4.6, 0.0), (v - 1.0, 2.5)), ((v - 1.0, 2.5), (v - 4.6, 5.0))):
        _sg_rod(p, (u + 1.2, va, za), (u + 1.2, vb, zb), 0.16, STUDIO_IRON)
        _sg_rod(p, (u + 1.2, va, za + 1.0), (u + 1.2, vb, zb + 1.0), 0.06, STUDIO_IRON)
    for va, za in ((v - 1.0, 2.5), (v - 4.6, 5.0)):
        _sg_box(p, u, u + 1.3, va - 1.0, va + 0.2, za - 0.12, za, STUDIO_IRON, edge=None)
    _sg_box(p, u, u + 1.3, v - 4.6, v + 0.8, 4.88, 5.0, STUDIO_IRON, edge=None)
    _sg_rod(p, (u + 1.3, v - 4.6, 6.0), (u + 1.3, v + 0.8, 6.0), 0.06, STUDIO_IRON)
    for vv in (v - 4.6, v - 1.0, v + 0.8):
        _sg_rod(p, (u + 1.3, vv, 0.0), (u + 1.3, vv, 6.0), 0.07, STUDIO_IRON)


def _studio_water_tower(p: Painter, u: float, v: float) -> None:
    """The studio's water tower: a cream tank with a gold star on it and a red band, under a
    conical roof with a ball on top, on four splayed steel legs braced crosswise, a catwalk
    round its foot and a ladder up to it."""
    legs = []
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2
        legs.append(
            (
                (u + 3.0 * math.cos(t), v + 3.0 * math.sin(t), 0.0),
                (u + 2.3 * math.cos(t), v + 2.3 * math.sin(t), 14.0),
            )
        )
    steel = (98, 104, 112)

    def depth(q: P3) -> float:
        return q[0] - q[1]

    order = sorted(range(4), key=lambda k: depth(legs[k][0]))
    pairs = sorted(
        ((a, b) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))),
        key=lambda ab: depth(legs[ab[0]][0]) + depth(legs[ab[1]][0]),
    )
    for k in range(4):
        foot = legs[k][0]
        _sg_box(
            p, foot[0] - 0.5, foot[0] + 0.5, foot[1] - 0.5, foot[1] + 0.5, 0.0, 0.4, (190, 186, 178)
        )

    def brace(a: int, b: int) -> None:
        (fa, ta), (fb, tb) = legs[a], legs[b]
        for z0, z1 in ((0.4, 4.9), (4.9, 9.4), (9.4, 14.0)):
            pa0 = tuple(fa[i] + (ta[i] - fa[i]) * z0 / 14.0 for i in range(3))
            pa1 = tuple(fa[i] + (ta[i] - fa[i]) * z1 / 14.0 for i in range(3))
            pb0 = tuple(fb[i] + (tb[i] - fb[i]) * z0 / 14.0 for i in range(3))
            pb1 = tuple(fb[i] + (tb[i] - fb[i]) * z1 / 14.0 for i in range(3))
            _sg_rod(p, pa0, pb1, 0.1, shade(steel, 1.1))
            _sg_rod(p, pb0, pa1, 0.1, shade(steel, 1.1))
            _sg_rod(p, pa1, pb1, 0.14, steel)

    for a, b in pairs[:2]:
        brace(a, b)
    for k in order[:2]:
        _sg_rod(p, legs[k][0], legs[k][1], 0.42, shade(steel, 0.85))
    for a, b in pairs[2:]:
        brace(a, b)
    for k in order[2:]:
        _sg_rod(p, legs[k][0], legs[k][1], 0.42, steel)
    tank = (238, 232, 216)
    _sg_disc(p, (u, v, 14.4), (1, 0, 0), (0, 1, 0), 3.9, shade(steel, 0.8), 24)
    _sg_disc(p, (u, v, 14.55), (1, 0, 0), (0, 1, 0), 3.9, (124, 126, 132), 24)
    ring = [
        (u + 3.9 * math.cos(t), v + 3.9 * math.sin(t))
        for t in (k * math.pi / 12 for k in range(25))
    ]
    back = [q for q in ring if depth((*q, 0)) <= u - v + 0.5]
    for (ua, va), (ub, vb) in pairwise(back):
        _sg_rod(p, (ua, va, 15.6), (ub, vb, 15.6), 0.06, STUDIO_IRON)
    _sg_turned(p, u, v, [(14.6, 3.3), (19.8, 3.3)], tank, gloss=0.2, steps=24)
    for h in (15.6, 19.0):
        _sg_band(p, u, v, 3.33, h, h + 0.45, (176, 40, 40), 0.15)
    _sg_turned(
        p,
        u,
        v,
        [(19.8, 3.5), (20.1, 3.4), (22.6, 0.3)],
        (84, 96, 88),
        (84, 96, 88),
        gloss=0.15,
        steps=24,
    )
    x, y = _sg_at(u, v, 22.8)
    p.ellipse(x - 0.32 * M, y - 0.32 * M, x + 0.32 * M, y + 0.32 * M, STUDIO_GOLD)
    _studio_star(p, u, v, 3.33, 17.3, 1.15)
    front = [q for q in ring if depth((*q, 0)) > u - v - 0.5]
    for (ua, va), (ub, vb) in pairwise(front):
        _sg_rod(p, (ua, va, 15.6), (ub, vb, 15.6), 0.07, STUDIO_IRON)
    for ua, va in front[::2]:
        _sg_rod(p, (ua, va, 14.6), (ua, va, 15.6), 0.05, STUDIO_IRON)
    lu, lv = u + 2.6 * 0.71, v - 2.6 * 0.71
    for d in (-0.22, 0.22):
        _sg_rod(p, (lu + d, lv + d, 0.4), (lu + d, lv + d, 14.6), 0.05, STUDIO_IRON)


def _studio_star(p: Painter, u: float, v: float, r: float, z: float, size: float) -> None:
    """A five-pointed gold star painted on the round side of a tank, facing the viewer."""
    facing = -math.pi / 4
    points = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        reach = size if k % 2 == 0 else size * 0.42
        s, h = reach * math.cos(a), reach * math.sin(a)
        t = facing + s / r
        points.append((u + (r + 0.02) * math.cos(t), v + (r + 0.02) * math.sin(t), z + h))
    p.polygon([_sg_at(*q) for q in points], STUDIO_GOLD, shade(STUDIO_GOLD, 0.75))


def _studio_palm(
    p: Painter, u: float, v: float, high: float, lean: float, rng: random.Random
) -> None:
    """A Californian fan palm: a tall slim trunk ringed with old leaf bases, leaning a little, a
    skirt of dead brown fronds under its crown and a burst of green fan leaves on top."""
    x, y = _sg_at(u, v)

    def spine(t: float) -> Point:
        return x + lean * M * t * t, y - high * M * t

    bark = (168, 146, 116)
    steps = 10
    core = [spine(k / steps) for k in range(steps + 1)]
    half = [(0.3 - 0.1 * k / steps) * M for k in range(steps + 1)]
    lit = [(cx - w, cy) for (cx, cy), w in zip(core, half, strict=True)]
    mid = [(cx + w * 0.2, cy) for (cx, cy), w in zip(core, half, strict=True)]
    dark = [(cx + w, cy) for (cx, cy), w in zip(core, half, strict=True)]
    p.polygon(lit + mid[::-1], bark)
    p.polygon(mid + dark[::-1], shade(bark, 0.68))
    for k in range(2, 18):
        cx, cy = spine(k / 18)
        w = (0.3 - 0.1 * k / 18) * M
        _bar(p, (cx - w, cy + 0.05 * M), (cx + w, cy - 0.05 * M), 0.05 * M, shade(bark, 0.75))
    tx, ty = spine(1.0)
    skirt = (132, 104, 66)
    p.polygon(
        [
            (tx - 0.55 * M, ty),
            (tx + 0.55 * M, ty),
            (tx + 0.36 * M, ty + 1.7 * M),
            (tx - 0.3 * M, ty + 1.7 * M),
        ],
        skirt,
    )
    p.polygon(
        [
            (tx + 0.1 * M, ty),
            (tx + 0.55 * M, ty),
            (tx + 0.36 * M, ty + 1.7 * M),
            (tx + 0.05 * M, ty + 1.7 * M),
        ],
        shade(skirt, 0.75),
    )
    for k in range(5):
        sx = tx + (-0.4 + 0.2 * k) * M
        _bar(p, (sx, ty + 0.2 * M), (sx + 0.05 * M, ty + 1.6 * M), 0.05 * M, shade(skirt, 0.65))
    fronds = []
    for k in range(13):
        turn = 2 * math.pi * k / 13 + rng.uniform(-0.2, 0.2)
        fronds.append((math.sin(turn), turn, rng.uniform(1.7, 2.1), rng.uniform(-0.2, 0.5)))
    fronds.append((0.0, 0.0, 0.9, 1.6))
    for depth, turn, long, lift in sorted(fronds):
        ca, sb = math.cos(turn), math.sin(turn)
        green = (62, 102, 52) if depth < 0 else (86, 128, 62)
        if ca < -0.3:
            green = shade(green, 1.12)
        tip = (tx + ca * long * 1.1 * M, ty + (sb * long * 0.5 - lift * 0.8) * M + 0.5 * M)
        mid_pt = (tx + ca * long * 0.55 * M, ty + (sb * long * 0.25 - lift * 0.6) * M - 0.15 * M)
        nx, ny = -(tip[1] - ty), tip[0] - tx
        n = math.hypot(nx, ny) or 1.0
        spread = 0.55 * M
        fan = [
            (tx, ty),
            (mid_pt[0] + nx / n * spread * 0.6, mid_pt[1] + ny / n * spread * 0.6),
            (tip[0] + nx / n * spread, tip[1] + ny / n * spread),
            (tip[0] - nx / n * spread, tip[1] - ny / n * spread),
            (mid_pt[0] - nx / n * spread * 0.6, mid_pt[1] - ny / n * spread * 0.6),
        ]
        p.polygon(fan, green)
        _bar(p, (tx, ty), tip, 0.05 * M, shade(green, 1.25))
    p.blob(tx - 0.35 * M, ty - 0.3 * M, tx + 0.35 * M, ty + 0.25 * M, (70, 96, 50))


def _studio_front(
    p: Painter,
    u0: float,
    u1: float,
    v: float,
    body: float,
    front: float,
    wall: RGB,
    trim: RGB,
    storeys: int,
    porch: bool = True,
) -> None:
    """A false-fronted building of the western street, its front at `v` facing the street: a
    shell of a body under a shingled roof, its tall front squared off above the roof, windows
    and a door in it, a plain board for its name, and a porch roof on posts over the
    boardwalk."""
    _sg_box(p, u0, u1, v, v + 5.0, 0.0, body - 0.8, shade(wall, 0.92), edge=0.82)
    roof = [
        (u0, v + 0.2, body),
        (u1, v + 0.2, body),
        (u1, v + 5.2, body - 1.4),
        (u0, v + 5.2, body - 1.4),
    ]
    _sg_face(p, roof, (112, 96, 82), edge=0.8)
    for k in range(1, 5):
        vv = v + 0.2 + k * 1.0
        zz = body - 1.4 * k / 5
        _sg_rod(p, (u0, vv, zz), (u1, vv, zz), 0.05, (92, 78, 66))
    _sg_box(p, u0 - 0.1, u1 + 0.1, v - 0.25, v, 0.0, front, wall, edge=0.8)
    for s in [u0 + 0.5 + k * 0.6 for k in range(int((u1 - u0 - 0.6) / 0.6) + 1)]:
        _sg_rod(p, (s, v - 0.26, 0.4), (s, v - 0.26, front - 0.4), 0.03, shade(wall, 0.88))
    _sg_box(p, u0 - 0.3, u1 + 0.3, v - 0.55, v - 0.2, front - 0.5, front, trim, edge=0.8)
    w = u1 - u0
    _sg_face(
        p,
        [
            (u0 + w * 0.15, v - 0.27, front - 2.1),
            (u1 - w * 0.15, v - 0.27, front - 2.1),
            (u1 - w * 0.15, v - 0.27, front - 0.8),
            (u0 + w * 0.15, v - 0.27, front - 0.8),
        ],
        trim,
    )
    door = (u0 + w * 0.4, u0 + w * 0.6)
    _sg_face(
        p,
        [
            (door[0], v - 0.27, 0.3),
            (door[1], v - 0.27, 0.3),
            (door[1], v - 0.27, 2.5),
            (door[0], v - 0.27, 2.5),
        ],
        (52, 40, 34),
    )
    for wu in (u0 + w * 0.12, u1 - w * 0.12 - 1.0):
        _sg_face(
            p,
            [
                (wu, v - 0.27, 1.0),
                (wu + 1.0, v - 0.27, 1.0),
                (wu + 1.0, v - 0.27, 2.4),
                (wu, v - 0.27, 2.4),
            ],
            (54, 62, 74),
        )
        _sg_rod(p, (wu + 0.5, v - 0.28, 1.0), (wu + 0.5, v - 0.28, 2.4), 0.05, trim)
    if storeys > 1:
        for k in range(3):
            wu = u0 + w * (0.18 + 0.27 * k)
            _sg_face(
                p,
                [
                    (wu, v - 0.27, 4.4),
                    (wu + 0.9, v - 0.27, 4.4),
                    (wu + 0.9, v - 0.27, 5.8),
                    (wu, v - 0.27, 5.8),
                ],
                (54, 62, 74),
            )
            _sg_rod(p, (wu - 0.1, v - 0.3, 5.9), (wu + 1.0, v - 0.3, 5.9), 0.08, trim)
    if porch:
        posts = (u0 + 0.2, (u0 + u1) / 2, u1 - 0.2)
        _sg_box(p, u0, u1, v - 2.4, v - 0.25, 0.0, 0.35, (150, 116, 80), (176, 140, 98), edge=0.8)
        for s in [u0 + 0.3 * k for k in range(1, int(w / 0.3))]:
            _sg_rod(p, (s, v - 2.4, 0.36), (s, v - 0.25, 0.36), 0.03, (140, 106, 72))
        for s in posts:
            _sg_rod(p, (s, v - 2.2, 0.35), (s, v - 2.2, 3.1), 0.14, (110, 82, 56))
        z = 3.2 if storeys == 1 else 3.6
        if storeys > 1:
            _sg_box(
                p, u0, u1, v - 2.4, v - 0.25, z - 0.2, z, (120, 90, 62), (150, 116, 80), edge=0.8
            )
            _sg_rod(p, (u0, v - 2.4, z + 1.0), (u1, v - 2.4, z + 1.0), 0.08, (110, 82, 56))
            for s in [u0 + 0.4 * k for k in range(int(w / 0.4) + 1)]:
                _sg_rod(p, (s, v - 2.4, z), (s, v - 2.4, z + 1.0), 0.04, (120, 90, 62))
        else:
            awning = [
                (u0 - 0.1, v - 2.6, z - 0.3),
                (u1 + 0.1, v - 2.6, z - 0.3),
                (u1 + 0.1, v - 0.25, z + 0.3),
                (u0 - 0.1, v - 0.25, z + 0.3),
            ]
            _sg_face(p, awning, (132, 104, 80), edge=0.8)


def _studio_brownstone(
    p: Painter, u0: float, u1: float, v: float, high: float, wall: RGB, rng: random.Random
) -> None:
    """A New York street flat seen from its back: the front, a brownstone or brick face with its
    cornice showing over the top, held up from behind by a frame of battens and plywood, open
    where its windows are, propped on raking braces weighted at their feet with sandbags."""
    _sg_box(p, u0 - 0.2, u1 + 0.2, v + 0.3, v + 1.0, high - 0.7, high, shade(wall, 0.85), edge=0.8)
    _sg_box(p, u0, u1, v + 0.15, v + 0.3, 0.0, high, wall, edge=None)
    cols = max(2, round((u1 - u0) / 2.0))
    rows = max(2, round((high - 1.5) / 3.0))
    holes = set()
    for c in range(cols):
        for r in range(rows):
            if r > 0 and (c + r) % 3 != 1:
                holes.add((c, r))
    du, dz = (u1 - u0) / cols, (high - 1.0) / rows
    for c in range(cols):
        for r in range(rows):
            ua, ub = u0 + c * du, u0 + (c + 1) * du
            za, zb = 0.6 + r * dz, 0.6 + (r + 1) * dz
            if (c, r) in holes:
                pad_u, pad_z = du * 0.25, dz * 0.22
                parts = [
                    (ua, ub, za, za + pad_z),
                    (ua, ub, zb - pad_z, zb),
                    (ua, ua + pad_u, za + pad_z, zb - pad_z),
                    (ub - pad_u, ub, za + pad_z, zb - pad_z),
                ]
                for a0, a1, b0, b1 in parts:
                    _sg_face(
                        p, [(a0, v, b0), (a1, v, b0), (a1, v, b1), (a0, v, b1)], STUDIO_PLYWOOD
                    )
                _sg_face(
                    p,
                    [
                        (ua + pad_u, v + 0.15, za + pad_z),
                        (ub - pad_u, v + 0.15, za + pad_z),
                        (ub - pad_u, v + 0.15, za + pad_z + 0.25),
                        (ua + pad_u, v + 0.15, za + pad_z + 0.25),
                    ],
                    shade(wall, 1.1),
                )
            else:
                _sg_face(
                    p,
                    [(ua, v, za), (ub, v, za), (ub, v, zb), (ua, v, zb)],
                    shade(STUDIO_PLYWOOD, 0.97 + 0.06 * rng.random()),
                )
    _sg_face(p, [(u0, v, 0.0), (u1, v, 0.0), (u1, v, 0.6), (u0, v, 0.6)], STUDIO_PLYWOOD)
    _sg_face(
        p, [(u0, v, high - 0.4), (u1, v, high - 0.4), (u1, v, high), (u0, v, high)], STUDIO_PLYWOOD
    )
    for c in range(cols + 1):
        s = u0 + c * du
        _sg_rod(p, (s, v - 0.05, 0.0), (s, v - 0.05, high), 0.14, STUDIO_BATTEN)
    for r in range(rows + 1):
        z = 0.6 + r * dz
        _sg_rod(p, (u0, v - 0.05, z), (u1, v - 0.05, z), 0.11, STUDIO_BATTEN)
    for s in [u0 + du * (c + 0.5) for c in range(0, cols, 2)] or [(u0 + u1) / 2]:
        top = (s, v - 0.1, high * 0.72)
        foot = (s, v - high * 0.42, 0.0)
        _sg_rod(p, top, foot, 0.16, shade(STUDIO_BATTEN, 0.92))
        _sg_rod(
            p, (s, v - 0.1, 0.6), (s, v - high * 0.42 * 0.6, high * 0.72 * 0.4), 0.09, STUDIO_BATTEN
        )
        x, y = _sg_at(*foot)
        p.blob(x - 0.45 * M, y - 0.32 * M, x + 0.45 * M, y + 0.18 * M, (176, 160, 126))
        p.blob(x - 0.3 * M, y - 0.45 * M, x + 0.35 * M, y - 0.05 * M, (194, 178, 142))


def _studio_ny_front(
    p: Painter, u0: float, u1: float, v: float, high: float, wall: RGB, trim: RGB
) -> None:
    """A New York street front facing the street at `v`: brownstone or brick storeys of tall
    windows under a heavy cornice, a stoop up to its door and an iron fire escape zigzagging
    down its face."""
    _sg_box(p, u0, u1, v, v + 3.0, 0.0, high, shade(wall, 0.9), shade(wall, 0.7), edge=0.8)
    _sg_face(
        p,
        [(u0, v - 0.01, 0.0), (u1, v - 0.01, 0.0), (u1, v - 0.01, high), (u0, v - 0.01, high)],
        wall,
    )
    _sg_face(
        p,
        [(u0, v - 0.02, 0.0), (u1, v - 0.02, 0.0), (u1, v - 0.02, 1.4), (u0, v - 0.02, 1.4)],
        shade(wall, 0.85),
    )
    w = u1 - u0
    cols = max(2, round(w / 1.6))
    floors = [1.9 + k * 2.9 for k in range(int((high - 2.4) / 2.9))]
    for z in floors:
        for c in range(cols):
            s0 = u0 + w * (c + 0.25) / cols
            s1 = u0 + w * (c + 0.75) / cols
            _sg_face(
                p,
                [
                    (s0, v - 0.03, z),
                    (s1, v - 0.03, z),
                    (s1, v - 0.03, z + 1.7),
                    (s0, v - 0.03, z + 1.7),
                ],
                (48, 56, 70),
                gloss=0.3,
            )
            _sg_rod(p, (s0 - 0.1, v - 0.1, z + 1.85), (s1 + 0.1, v - 0.1, z + 1.85), 0.12, trim)
            _sg_rod(p, (s0 - 0.05, v - 0.08, z - 0.05), (s1 + 0.05, v - 0.08, z - 0.05), 0.08, trim)
    _sg_box(p, u0 - 0.2, u1 + 0.2, v - 0.7, v, high - 0.6, high, trim, edge=0.8)
    for s in [u0 + 0.3 + k * 0.5 for k in range(int((w - 0.2) / 0.5))]:
        _sg_rod(p, (s, v - 0.71, high - 0.55), (s, v - 0.71, high - 0.3), 0.08, shade(trim, 0.8))
    du = u0 + w * 0.2
    _sg_face(
        p,
        [
            (du, v - 0.03, 1.4),
            (du + 1.1, v - 0.03, 1.4),
            (du + 1.1, v - 0.03, 3.6),
            (du, v - 0.03, 3.6),
        ],
        (70, 44, 34),
    )
    for k in range(4):
        _sg_box(
            p,
            du - 0.2,
            du + 1.3,
            v - 2.2 + k * 0.5,
            v,
            0.0,
            1.4 - k * 0.35,
            shade(wall, 0.95),
            edge=0.82,
        )
    fe = (u0 + w * 0.55, u1 - 0.2)
    for z in floors[1:]:
        _sg_box(p, fe[0], fe[1], v - 1.1, v, z - 0.12, z, STUDIO_IRON, edge=None)
        _sg_rod(p, (fe[0], v - 1.1, z + 0.9), (fe[1], v - 1.1, z + 0.9), 0.06, STUDIO_IRON)
        for s in (fe[0], (fe[0] + fe[1]) / 2, fe[1]):
            _sg_rod(p, (s, v - 1.1, z), (s, v - 1.1, z + 0.9), 0.04, STUDIO_IRON)
    for za, zb in pairwise(floors[1:]):
        _sg_rod(p, (fe[0] + 0.2, v - 0.6, za), (fe[1] - 0.2, v - 0.6, zb), 0.1, STUDIO_IRON)


def _studio_lamp(p: Painter, u: float, v: float, high: float, aim: P3, big: float = 1.0) -> None:
    """A studio light on a tripod stand: its black lamp housing `high` up turned along `aim`,
    its lens blazing and a soft wash of light thrown before it."""
    for k in range(3):
        t = k * 2 * math.pi / 3 + 0.3
        _sg_rod(
            p, (u + 0.9 * math.cos(t), v + 0.9 * math.sin(t), 0.0), (u, v, 1.0), 0.07, STUDIO_IRON
        )
    _sg_rod(p, (u, v, 0.9), (u, v, high - 0.3), 0.09, (150, 150, 156))
    n = math.sqrt(sum(a * a for a in aim))
    d = (aim[0] / n, aim[1] / n, aim[2] / n)
    back = (u - d[0] * 0.5 * big, v - d[1] * 0.5 * big, high - d[2] * 0.5 * big)
    front = (u + d[0] * 0.45 * big, v + d[1] * 0.45 * big, high + d[2] * 0.45 * big)
    _sg_rod(p, (u - 0.5 * big, v, high - 0.6), (u - 0.5 * big, v, high), 0.06, STUDIO_IRON)
    _cylinder(p, AIR_SITE, back, front, 0.42 * big, (52, 52, 58), steps=12, gloss=0.25)
    side = (-d[1], d[0], 0.0)
    up = (
        d[1] * side[2] - d[2] * side[1],
        d[2] * side[0] - d[0] * side[2],
        d[0] * side[1] - d[1] * side[0],
    )
    lens = (front[0] + d[0] * 0.02, front[1] + d[1] * 0.02, front[2] + d[2] * 0.02)
    if d[0] - d[1] + d[2] > 0:
        _sg_disc(p, lens, side, up, 0.36 * big, STUDIO_GLOW, 12)
        _sg_disc(p, lens, side, up, 0.18 * big, (255, 255, 236), 8)
    for sgn in (-1, 1):
        a = (front[0] + side[0] * 0.42 * big * sgn, front[1] + side[1] * 0.42 * big * sgn, front[2])
        b = (
            a[0] + d[0] * 0.4 * big + side[0] * 0.25 * big * sgn,
            a[1] + d[1] * 0.4 * big + side[1] * 0.25 * big * sgn,
            a[2] + d[2] * 0.4 * big,
        )
        _sg_rod(p, a, b, 0.05, STUDIO_IRON)


def _studio_beam(p: Painter, u: float, v: float, high: float, target: tuple[float, float]) -> None:
    """A soft wash of warm light from a lamp `high` up at (u, v) spreading onto the ground round
    `target`."""
    tu, tv = target
    du, dv = tu - u, tv - v
    n = math.hypot(du, dv) or 1.0
    su, sv = -dv / n * 1.8, du / n * 1.8
    shape = [_sg_at(u, v, high), _sg_at(tu + su, tv + sv), _sg_at(tu - su, tv - sv)]
    p.glaze(shape, (255, 240, 190), 0.13)
    x, y = _sg_at(tu, tv)
    p.soft([(x - 2.4 * M, y - 1.2 * M, x + 2.4 * M, y + 1.2 * M)], (255, 236, 180), 0.3, 0.6)


def _studio_reflector(p: Painter, u: float, v: float, high: float, colour: RGB) -> None:
    """A reflector board on a stand, a square of silver or gold turned to throw light back onto
    the set."""
    _sg_rod(p, (u - 0.5, v, 0.0), (u, v, 1.0), 0.06, STUDIO_IRON)
    _sg_rod(p, (u + 0.4, v + 0.4, 0.0), (u, v, 1.0), 0.06, STUDIO_IRON)
    _sg_rod(p, (u, v, 0.0), (u, v, high), 0.07, (150, 150, 156))
    board = [
        (u - 0.7, v - 0.5, high - 0.7),
        (u + 0.7, v - 0.5, high - 0.7),
        (u + 0.7, v + 0.5, high + 0.7),
        (u - 0.7, v + 0.5, high + 0.7),
    ]
    _sg_face(p, board, colour, gloss=0.6, edge=0.7)
    _sg_rod(p, board[0], board[2], 0.03, shade(colour, 1.2))


def _studio_crane(p: Painter, u: float, v: float, heading: float, rise: float = 24.0) -> None:
    """A camera crane on its wheeled dolly: a long latticed boom raised `rise` degrees over the
    set on a post, weighted at its back end, carrying the camera with its two round film reels
    and the cameraman on his seat at its head."""
    at = _sg_car_frame(u, v, 0.0, heading)
    grey = (70, 74, 82)
    _sg_wheels(p, at, 2.2, 0.95, 0.32, heading, False)
    _sg_solid(
        p,
        [at(-1.4, -0.9, 0.3), at(1.4, -0.9, 0.3), at(1.4, 0.9, 0.3), at(-1.4, 0.9, 0.3)],
        [at(-1.4, -0.9, 0.8), at(1.4, -0.9, 0.8), at(1.4, 0.9, 0.8), at(-1.4, 0.9, 0.8)],
        grey,
        (100, 104, 112),
    )
    _sg_wheels(p, at, 2.2, 0.95, 0.32, heading, True)
    _sg_solid(
        p,
        [at(-0.32, -0.32, 0.8), at(0.32, -0.32, 0.8), at(0.32, 0.32, 0.8), at(-0.32, 0.32, 0.8)],
        [at(-0.24, -0.24, 3.2), at(0.24, -0.24, 3.2), at(0.24, 0.24, 3.2), at(-0.24, 0.24, 3.2)],
        grey,
    )
    r = math.radians(rise)
    back, reach, z0 = 3.0, 7.5, 3.3

    def boom(t: float, w: float = 0.0, h: float = 0.0) -> P3:
        return at(t * math.cos(r), w, z0 + t * math.sin(r) + h)

    weight = (44, 44, 48)
    _sg_solid(
        p,
        [
            boom(-back - 0.7, -0.5, -1.0),
            boom(-back + 0.3, -0.5, -1.0),
            boom(-back + 0.3, 0.5, -1.0),
            boom(-back - 0.7, 0.5, -1.0),
        ],
        [
            boom(-back - 0.7, -0.5, 0.1),
            boom(-back + 0.3, -0.5, 0.1),
            boom(-back + 0.3, 0.5, 0.1),
            boom(-back - 0.7, 0.5, 0.1),
        ],
        weight,
    )
    beam = (214, 138, 46)
    for w, h in ((-0.25, 0.25), (0.25, 0.25), (-0.25, -0.2), (0.25, -0.2)):
        taper = 0.55
        a0, a1 = boom(-back, w, h), boom(reach, w * taper, h * taper)
        _sg_rod(p, a0, a1, 0.13, shade(beam, 0.8 if w < 0 else 1.0))
    for k in range(14):
        t0 = -back + (back + reach) * k / 14
        t1 = -back + (back + reach) * (k + 1) / 14
        f0 = 1 - 0.45 * (t0 + back) / (back + reach)
        f1 = 1 - 0.45 * (t1 + back) / (back + reach)
        _sg_rod(
            p,
            boom(t0, 0.25 * f0, -0.2 * f0),
            boom(t1, 0.25 * f1, 0.25 * f1),
            0.05,
            shade(beam, 0.75),
        )
        _sg_rod(
            p,
            boom(t0, -0.25 * f0, 0.25 * f0),
            boom(t1, 0.25 * f1, 0.25 * f1),
            0.04,
            shade(beam, 0.9),
        )
    _sg_solid(
        p,
        [
            boom(-0.4, -0.35, -0.4),
            boom(0.4, -0.35, -0.4),
            boom(0.4, 0.35, -0.4),
            boom(-0.4, 0.35, -0.4),
        ],
        [
            boom(-0.4, -0.35, 0.35),
            boom(0.4, -0.35, 0.35),
            boom(0.4, 0.35, 0.35),
            boom(-0.4, 0.35, 0.35),
        ],
        grey,
    )
    hu, hv, hz = boom(reach)
    plat = _sg_car_frame(hu, hv, hz - 0.8, heading)
    _sg_rod(p, (hu, hv, hz), plat(0, 0, 0), 0.12, grey)
    _sg_solid(
        p,
        [plat(-0.6, -0.7, 0.0), plat(0.8, -0.7, 0.0), plat(0.8, 0.7, 0.0), plat(-0.6, 0.7, 0.0)],
        [
            plat(-0.6, -0.7, 0.12),
            plat(0.8, -0.7, 0.12),
            plat(0.8, 0.7, 0.12),
            plat(-0.6, 0.7, 0.12),
        ],
        grey,
    )
    _sg_person_sat(p, plat(-0.35, 0.3, 0.12), (204, 190, 156))
    cu, cv, cz = plat(0.35, -0.2, 0.5)
    cam = _sg_car_frame(cu, cv, cz, heading)
    _sg_rod(p, cam(0.0, 0.0, 0.0), cam(0.0, 0.0, -0.4), 0.12, (40, 40, 44))
    _sg_solid(
        p,
        [cam(-0.4, -0.22, 0.0), cam(0.4, -0.22, 0.0), cam(0.4, 0.22, 0.0), cam(-0.4, 0.22, 0.0)],
        [cam(-0.4, -0.22, 0.5), cam(0.4, -0.22, 0.5), cam(0.4, 0.22, 0.5), cam(-0.4, 0.22, 0.5)],
        (34, 34, 38),
        (58, 58, 64),
        gloss=0.3,
    )
    _cylinder(
        p,
        AIR_SITE,
        cam(0.4, 0.0, 0.25),
        cam(0.85, 0.0, 0.25),
        0.15,
        (28, 28, 32),
        steps=10,
        gloss=0.4,
    )
    e1 = (math.cos(heading), -math.sin(heading), 0.0)
    for a in (-0.24, 0.24):
        c = cam(a, 0.0, 0.82)
        _sg_disc(p, c, e1, (0.0, 0.0, 1.0), 0.32, (38, 38, 42), 14)
        _sg_disc(p, c, e1, (0.0, 0.0, 1.0), 0.12, (156, 156, 162), 8)


def _sg_person_sat(p: Painter, seat: P3, coat: RGB) -> None:
    """Someone sitting on a seat at `seat`, a little over a metre tall from it."""
    x, y = _sg_at(*seat)
    p.polygon(
        [
            (x - 0.22 * M, y),
            (x + 0.22 * M, y),
            (x + 0.2 * M, y - 0.7 * M),
            (x - 0.2 * M, y - 0.7 * M),
        ],
        coat,
    )
    p.blob(x - 0.13 * M, y - 0.98 * M, x + 0.13 * M, y - 0.68 * M, (226, 184, 152))
    p.blob(x - 0.2 * M, y - 1.02 * M, x + 0.2 * M, y - 0.88 * M, (60, 50, 44))


def _studio_vintage_car(p: Painter, u: float, v: float, colour: RGB, heading: float) -> None:
    """A car of the thirties at (u, v): a long bonnet with a chrome grille between flowing
    wings, running boards, a tall cabin with a rounded roof and a spare wheel at its tail."""
    at = _sg_car_frame(u, v, 0.0, heading)

    def section(a: float, hw: float, low: float, high: float, r: float = 0.12) -> list[P3]:
        return [
            at(a, -hw, low),
            at(a, hw, low),
            at(a, hw, high - r),
            at(a, hw - r, high),
            at(a, -hw + r, high),
            at(a, -hw, high - r),
        ]

    _sg_wheels(p, at, 3.0, 0.78, 0.38, heading, False)
    _sg_loft(
        p,
        [section(-2.2, 0.85, 0.3, 0.5, 0.05), section(2.2, 0.85, 0.3, 0.5, 0.05)],
        shade(colour, 0.6),
        edge=None,
    )
    for a0, a1 in ((-2.05, -0.75), (0.85, 2.15)):
        _sg_loft(
            p,
            [
                section(a0, 0.88, 0.32, 0.7, 0.2),
                section((a0 + a1) / 2, 0.9, 0.36, 0.92, 0.3),
                section(a1, 0.88, 0.32, 0.72, 0.2),
            ],
            colour,
            gloss=0.5,
            edge=0.88,
        )
    _sg_loft(
        p,
        [section(0.2, 0.42, 0.55, 1.0, 0.15), section(2.25, 0.4, 0.55, 0.92, 0.15)],
        colour,
        gloss=0.5,
        edge=0.88,
    )
    _sg_face(
        p,
        [at(2.26, -0.3, 0.55), at(2.26, 0.3, 0.55), at(2.26, 0.3, 0.95), at(2.26, -0.3, 0.95)],
        (200, 204, 210),
        gloss=0.6,
    )
    _sg_loft(
        p,
        [
            section(-1.9, 0.7, 0.55, 1.1, 0.25),
            section(-1.2, 0.72, 0.55, 1.75, 0.35),
            section(0.1, 0.72, 0.55, 1.75, 0.3),
            section(0.3, 0.7, 0.55, 1.2, 0.2),
        ],
        colour,
        gloss=0.45,
        edge=0.88,
    )
    shown = 1.0 if math.cos(heading) - math.sin(heading) > 0 else -1.0
    w = 0.73 * shown
    for a0, a1 in ((-1.1, -0.5), (-0.4, 0.05)):
        _sg_face(
            p,
            [at(a0, w, 1.15), at(a1, w, 1.15), at(a1, w, 1.6), at(a0, w, 1.6)],
            (52, 62, 76),
            gloss=0.5,
        )
    _sg_face(
        p,
        [at(0.22, -0.55, 1.2), at(0.22, 0.55, 1.2), at(0.12, 0.55, 1.65), at(0.12, -0.55, 1.65)],
        (60, 72, 88),
        gloss=0.6,
    )
    _sg_wheels(p, at, 3.0, 0.82, 0.38, heading, True)
    for side in (-0.6, 0.6):
        c = at(2.28, side, 0.85)
        x, y = _sg_at(*c)
        p.ellipse(x - 0.14 * M, y - 0.14 * M, x + 0.14 * M, y + 0.14 * M, (236, 232, 210))


def _studio_trailer(p: Painter, u: float, v: float, heading: float, skin: RGB, star: bool) -> None:
    """A star's dressing-room trailer: a long body with rounded ends in polished aluminium or
    cream paint, a row of windows and a door with steps, on two wheels."""
    at = _sg_car_frame(u, v, 0.0, heading)
    half = 3.4

    def section(a: float, hw: float, low: float, high: float) -> list[P3]:
        r = min(0.55, (high - low) * 0.3)
        return [
            at(a, -hw, low),
            at(a, hw, low),
            at(a, hw, high - r),
            at(a, hw - r * 0.6, high),
            at(a, -hw + r * 0.6, high),
            at(a, -hw, high - r),
        ]

    _sg_wheels(p, at, 0.01, 1.05, 0.36, heading, False)
    body = [
        section(-half, 0.9, 0.55, 2.3),
        section(-half + 0.5, 1.15, 0.4, 2.75),
        section(half - 0.6, 1.15, 0.4, 2.75),
        section(half, 0.9, 0.55, 2.3),
    ]
    _sg_loft(p, body, skin, gloss=0.55 if not star else 0.3, edge=0.86)
    shown = 1.0 if math.cos(heading) - math.sin(heading) > 0 else -1.0
    w = 1.16 * shown
    for a in (-2.2, -0.9, 1.6):
        _sg_face(
            p,
            [at(a, w, 1.4), at(a + 0.8, w, 1.4), at(a + 0.8, w, 2.0), at(a, w, 2.0)],
            (50, 60, 74),
            gloss=0.5,
        )
    _sg_face(
        p, [at(0.3, w, 0.5), at(1.0, w, 0.5), at(1.0, w, 2.3), at(0.3, w, 2.3)], shade(skin, 0.75)
    )
    if star:
        c = at(0.65, w * 1.01, 1.75)
        x, y = _sg_at(*c)
        pts = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            r = 0.26 if k % 2 == 0 else 0.11
            pts.append((x + r * M * math.cos(a), y + r * M * math.sin(a)))
        p.polygon(pts, STUDIO_GOLD)
    for k in range(2):
        out = w * (1.0 + 0.32 * (2 - k))
        _sg_solid(
            p,
            [at(0.35, w, 0.0), at(0.95, w, 0.0), at(0.95, out, 0.0), at(0.35, out, 0.0)],
            [
                at(0.35, w, 0.17 * (k + 1)),
                at(0.95, w, 0.17 * (k + 1)),
                at(0.95, out, 0.17 * (k + 1)),
                at(0.35, out, 0.17 * (k + 1)),
            ],
            (150, 150, 154),
            edge=0.8,
        )
    _sg_wheels(p, at, 0.01, 1.1, 0.36, heading, True)
    _sg_rod(p, at(half, 0.0, 0.5), at(half + 1.2, 0.0, 0.4), 0.12, STUDIO_IRON)


def _studio_ground(p: Painter) -> list[Point]:
    """The lot: concrete streets between the stages inside a kerb, the dusty backlot of sand
    with the wheel ruts of its street, frayed into the grass, and the asphalt drive in from the
    gate; the outline the shadows fall in."""
    site = _sg_site(2.3, 2.3, 2.3, 2.3, 2.3, 3.0)
    streets = [(-20, 19.5), (36, 19.5), (36, -2), (70, -2), (70, 70), (-20, 70)]
    _sg_lay(p, _sg_cut(streets, site), "concrete", kerb=True, seed=5)
    backlot = _sg_site(2.3, 2.3, 2.9, 2.9, 2.9, 3.0)
    _sg_lay(p, _sg_cut(_sg_box_uv(-20, 37, -20, 19.5), backlot), "sand", fray=0.6, seed=6)
    for v in (7.6, 8.8, 11.2, 12.4):
        _sg_line(p, (1, v), (36, v), 0, 0.18, STUDIO_RUT)
    _sg_lay(p, _sg_cut(_sg_box_uv(36, 70, 6.4, 10.6), site), "asphalt", kerb=True, seed=7)
    for u in (-2, 5, 12, 19, 26):
        _sg_line(p, (u, 22.2), (u + 3, 22.2), 0, 0.12, (220, 216, 204))
    return [_sg_at(u, v) for u, v in _air_hexagon(SG_FOOT_K)]


def _studio_gate(p: Painter) -> None:
    """The studio's grand gate on the drive: two tall pillars of cream stucco with tiled caps,
    gilt urns and lanterns, a wrought-iron arch between them crowned by a gold star, its iron
    gates swung open, and a low wall with a tiled coping running off either side."""
    u = 46.4
    for va, vb in ((2.2, 5.4), (11.6, 16.5)):
        _sg_box(p, u - 0.3, u + 0.3, va, vb, 0.0, 2.2, STUDIO_STUCCO, edge=0.84)
        _sg_box(p, u - 0.42, u + 0.42, va - 0.1, vb + 0.1, 2.2, 2.5, STUDIO_TILE, edge=0.8)
    for pv in (6.0, 11.0):
        _sg_box(p, u - 0.9, u + 0.9, pv - 0.9, pv + 0.9, 0.0, 6.4, STUDIO_STUCCO, edge=0.84)
        _sg_box(p, u - 1.05, u + 1.05, pv - 1.05, pv + 1.05, 0.0, 0.7, STUDIO_TRIM, edge=0.82)
        _sg_box(p, u - 1.15, u + 1.15, pv - 1.15, pv + 1.15, 6.4, 6.9, STUDIO_TRIM, edge=0.82)
        _sg_box(p, u - 0.9, u + 0.9, pv - 0.9, pv + 0.9, 6.9, 7.3, STUDIO_TILE, edge=0.8)
        _sg_turned(
            p,
            u,
            pv,
            [(7.3, 0.4), (7.6, 0.55), (8.2, 0.42), (8.5, 0.12)],
            STUDIO_GOLD,
            gloss=0.35,
            steps=12,
        )
        _sg_face(
            p,
            [
                (u + 0.91, pv - 0.4, 3.0),
                (u + 0.91, pv + 0.4, 3.0),
                (u + 0.91, pv + 0.4, 5.6),
                (u + 0.91, pv - 0.4, 5.6),
            ],
            shade(STUDIO_STUCCO, 0.94),
        )
        _sg_box(p, u + 0.9, u + 1.3, pv - 0.2, pv + 0.2, 4.0, 4.9, (250, 232, 160), edge=0.7)
    arch = [
        (u, 6.9 + 3.2 * t, 6.3 + 1.7 * math.sin(math.pi * t)) for t in (k / 14 for k in range(15))
    ]
    low = [(q[0], q[1], q[2] - 0.55) for q in arch]
    for a, b in pairwise(arch):
        _sg_rod(p, a, b, 0.11, STUDIO_IRON)
    for a, b in pairwise(low):
        _sg_rod(p, a, b, 0.08, STUDIO_IRON)
    for q, r in list(zip(arch, low, strict=True))[2:-2:3]:
        _sg_rod(p, r, q, 0.05, STUDIO_IRON)
    for q in arch[1:-1:3]:
        x, y = _sg_at(q[0], q[1], q[2] - 0.28)
        p.ellipse(x - 0.12 * M, y - 0.12 * M, x + 0.12 * M, y + 0.12 * M, STUDIO_GOLD)
    x, y = _sg_at(u, 8.5, 9.2)
    star = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = 0.8 if k % 2 == 0 else 0.34
        star.append((x + r * M * math.cos(a), y + r * M * math.sin(a)))
    p.polygon(star, STUDIO_GOLD, shade(STUDIO_GOLD, 0.7))
    for pv, sign in ((6.9, 1), (10.1, -1)):
        for k in range(7):
            t = k / 6
            foot = (u - 1.4 * t, pv + sign * 0.35 * t, 0.15)
            _sg_rod(
                p, foot, (foot[0], foot[1], 3.6 - 0.3 * math.sin(math.pi * t)), 0.05, STUDIO_IRON
            )
        for z in (0.4, 1.9, 3.3):
            _sg_rod(p, (u, pv, z), (u - 1.4, pv + sign * 0.35, z), 0.07, STUDIO_IRON)


def _studio_gatehouse(p: Painter) -> None:
    """The gatekeeper's lodge inside the gate: cream stucco under a red tiled hip roof, a window
    on the drive and a door."""
    u0, u1, v0, v1 = 41.8, 44.8, 12.2, 15.0
    _sg_box(p, u0, u1, v0, v1, 0.0, 2.8, STUDIO_STUCCO, edge=0.84)
    _sg_face(
        p,
        [(u0 + 0.6, v0, 1.1), (u1 - 0.6, v0, 1.1), (u1 - 0.6, v0, 2.2), (u0 + 0.6, v0, 2.2)],
        (54, 64, 78),
        gloss=0.4,
    )
    _sg_face(
        p,
        [(u1, v0 + 0.8, 0.0), (u1, v0 + 1.8, 0.0), (u1, v0 + 1.8, 2.2), (u1, v0 + 0.8, 2.2)],
        (118, 70, 52),
    )
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    eave = [
        (u0 - 0.5, v0 - 0.5, 2.8),
        (u1 + 0.5, v0 - 0.5, 2.8),
        (u1 + 0.5, v1 + 0.5, 2.8),
        (u0 - 0.5, v1 + 0.5, 2.8),
    ]
    ridge = [(cu - 0.35, cv, 4.1), (cu + 0.35, cv, 4.1), (cu + 0.35, cv, 4.1), (cu - 0.35, cv, 4.1)]
    _sg_solid(p, eave, ridge, STUDIO_TILE, edge=0.75)


def _studio_lake(p: Painter) -> None:
    """The backlot lagoon at the front of the lot: a shallow tank of water in a raised concrete
    rim, rippled where the light catches it, for shooting scenes at sea."""
    rim = _air_within([(2.0, -11.0), (23.0, -11.0), (23.0, 0.6), (2.0, 0.6)], 0.9)
    water = _air_within([(2.8, -11.0), (22.2, -11.0), (22.2, -0.2), (2.8, -0.2)], 0.87)
    concrete = (196, 192, 182)
    _sg_flat(p, rim, shade(concrete, 0.8))
    _sg_flat(p, [(u, v) for u, v in rim], concrete, 0.35)
    _sg_flat(p, water, (58, 104, 132), 0.15)
    back = [q for q in water if q[1] > -1.0]
    if len(back) >= 2:
        _sg_rod(p, (*back[0], 0.35), (*back[-1], 0.35), 0.2, shade(concrete, 0.62))
    for u, v, long in (
        (6.0, -2.5, 2.4),
        (9.5, -7.0, 3.0),
        (17.0, -2.4, 2.2),
        (19.5, -6.5, 1.6),
        (7.5, -5.0, 1.4),
    ):
        if _sg_inside(u, v, 2.0):
            _sg_rod(p, (u, v, 0.16), (u + long, v, 0.16), 0.1, (120, 166, 190))
            _sg_rod(
                p, (u + 0.6, v - 0.6, 0.16), (u + long * 0.7, v - 0.6, 0.16), 0.07, (98, 146, 172)
            )


def _studio_galleon(p: Painter, u: float, v: float, heading: float) -> None:
    """A galleon built for the films riding in the lagoon: a dark timber hull banded in red and
    gold with a high stern castle, three masts with their yards, and square sails set full."""
    model = _sg_car_frame(u, v, 0.0, heading)

    def at(a: float, w: float, h: float) -> P3:
        return model(a * 0.78, w * 0.78, h * 0.78)

    timber, band, gold = (96, 64, 42), (150, 40, 34), (220, 176, 70)

    def section(a: float, hw: float, deck: float) -> list[P3]:
        return [at(a, -hw * 0.72, 0.0), at(a, hw * 0.72, 0.0), at(a, hw, deck), at(a, -hw, deck)]

    hull = [
        section(-4.8, 1.15, 2.0),
        section(-3.4, 1.5, 1.75),
        section(1.4, 1.5, 1.6),
        section(3.6, 1.05, 1.75),
        section(5.0, 0.3, 2.1),
    ]
    _sg_loft(p, hull, timber, gloss=0.15, edge=0.8)
    shown = 1.0 if math.cos(heading) - math.sin(heading) > 0 else -1.0
    for z, colour, wide in ((0.75, band, 0.24), (1.25, gold, 0.08)):
        side = [
            at(a, shown * hw * (0.72 + 0.28 * z / deck), z)
            for a, hw, deck in (
                (-4.7, 1.15, 2.0),
                (-3.4, 1.5, 1.75),
                (1.4, 1.5, 1.6),
                (3.6, 1.05, 1.75),
                (4.9, 0.35, 2.1),
            )
        ]
        for q0, q1 in pairwise(side):
            _sg_rod(p, q0, q1, wide, colour)
    for a in (-2.6, -1.4, -0.2, 1.0, 2.2):
        q = at(a, shown * 1.42, 1.05)
        x, y = _sg_at(*q)
        p.rect(x - 0.18 * M, y - 0.15 * M, x + 0.18 * M, y + 0.15 * M, (30, 24, 20))
    castle = [
        [at(-4.9, -1.15, 1.9), at(-4.9, 1.15, 1.9), at(-4.9, 1.15, 3.3), at(-4.9, -1.15, 3.3)],
        [at(-2.6, -1.4, 1.75), at(-2.6, 1.4, 1.75), at(-2.6, 1.4, 3.1), at(-2.6, -1.4, 3.1)],
    ]
    _sg_loft(p, castle, shade(timber, 1.1), edge=0.8)
    _sg_rod(p, at(-4.9, -1.15, 3.3), at(-4.9, 1.15, 3.3), 0.1, gold)
    _sg_rod(p, at(-4.9, shown * 1.15, 3.3), at(-2.6, shown * 1.4, 3.1), 0.1, gold)
    fore = [
        [at(2.8, -1.25, 1.6), at(2.8, 1.25, 1.6), at(2.8, 1.25, 2.4), at(2.8, -1.25, 2.4)],
        [at(4.2, -0.8, 1.75), at(4.2, 0.8, 1.75), at(4.2, 0.8, 2.5), at(4.2, -0.8, 2.5)],
    ]
    _sg_loft(p, fore, shade(timber, 1.1), edge=0.8)
    _sg_rod(p, at(4.6, 0.0, 2.2), at(7.0, 0.0, 3.6), 0.12, timber)
    sail = (238, 230, 206)
    masts = ((-3.6, 7.0, 1.7), (0.2, 9.0, 2.5), (3.2, 7.6, 2.1))
    for a, top, _ in masts:
        _sg_rod(p, at(a, 0.0, 1.6), at(a, 0.0, top), 0.13, (110, 78, 52))
    _sg_rod(p, at(-3.6, 0.0, 6.6), at(7.0, 0.0, 3.6), 0.04, (70, 56, 44))
    _sg_rod(p, at(0.2, 0.0, 8.6), at(-4.8, 0.0, 3.3), 0.04, (70, 56, 44))
    for a, top, half in sorted(masts, key=lambda m: -m[0] * shown):
        for z0, z1, k in ((2.8, top * 0.6, 1.0), (top * 0.62, top * 0.92, 0.78)):
            w = half * k
            belly = 0.35 * k
            pts = [
                at(a, -w, z1),
                at(a + belly * 0.4, 0.0, z1 - 0.05),
                at(a, w, z1),
                at(a + belly, w * 0.94, (z0 + z1) / 2),
                at(a, w * 0.9, z0),
                at(a + belly * 0.6, 0.0, z0 + 0.1),
                at(a, -w * 0.9, z0),
                at(a + belly, -w * 0.94, (z0 + z1) / 2),
            ]
            n = (math.cos(heading), -math.sin(heading), 0.0)
            tone = _air_lit(sail, n if n[0] - n[1] > 0 else (-n[0], -n[1], 0.0))
            p.polygon([_sg_at(*q) for q in pts], tone, shade(tone, 0.82))
            _sg_rod(p, at(a, -w * 1.08, z1), at(a, w * 1.08, z1), 0.1, (110, 78, 52))
    x, y = _sg_at(*at(0.2, 0.0, 9.2))
    p.polygon([(x, y), (x + 1.2 * M, y + 0.3 * M), (x, y + 0.6 * M)], (176, 32, 36))
    x, y = _sg_at(*at(-4.6, 0.0, 3.4))
    _bar(p, (x, y), (x, y - 1.6 * M), 0.06 * M, (70, 56, 44))
    p.ellipse(x - 0.2 * M, y - 2.0 * M, x + 0.2 * M, y - 1.6 * M, (250, 220, 140))


def _studio_scene_dock(p: Painter) -> None:
    """The scene dock by the last stage: painted flats of skies, woods and walls stood in racks,
    a stack of crates and a grip truck of the day loaded with lamps."""
    for k, colour in enumerate(
        ((150, 186, 214), (96, 128, 80), (196, 170, 130), (160, 84, 64), (130, 170, 206))
    ):
        u = 39.0 + k * 0.45
        lean = 0.9
        quad = [
            (u, 30.0, 0.0),
            (u, 37.0, 0.0),
            (u - lean, 37.0, 4.8 + 0.3 * k),
            (u - lean, 30.0, 4.8 + 0.3 * k),
        ]
        _sg_face(p, quad, colour, edge=0.75)
        if k in (0, 4):
            for vv, hz in ((31.5, 2.6), (34.0, 3.4), (35.8, 2.2)):
                x, y = _sg_at(u - lean * hz / 5.0 + 0.02, vv, hz)
                p.blob(x - 0.6 * M, y - 0.3 * M, x + 0.6 * M, y + 0.3 * M, (236, 240, 244))
        if k == 1:
            for vv in (31.0, 32.6, 34.4, 36.0):
                x, y = _sg_at(u - 0.5, vv, 2.4)
                p.blob(x - 0.5 * M, y - 1.0 * M, x + 0.5 * M, y + 0.4 * M, (70, 104, 60))
    _sg_rod(p, (41.4, 29.6, 0.0), (40.4, 29.6, 5.4), 0.14, STUDIO_BATTEN)
    _sg_rod(p, (41.4, 37.4, 0.0), (40.4, 37.4, 5.4), 0.14, STUDIO_BATTEN)
    for u, v, z in ((43.0, 31.0, 0.0), (44.3, 31.2, 0.0), (43.6, 31.1, 1.0)):
        _sg_box(p, u, u + 1.1, v, v + 1.1, z, z + 1.0, (176, 140, 92), (196, 160, 108), edge=0.8)
    at = _sg_car_frame(45.0, 36.0, 0.0, math.pi / 2)
    _sg_wheels(p, at, 3.2, 0.95, 0.42, math.pi / 2, False)
    green = (54, 74, 60)
    _sg_solid(
        p,
        [at(-2.6, -1.1, 0.5), at(0.8, -1.1, 0.5), at(0.8, 1.1, 0.5), at(-2.6, 1.1, 0.5)],
        [at(-2.6, -1.1, 1.3), at(0.8, -1.1, 1.3), at(0.8, 1.1, 1.3), at(-2.6, 1.1, 1.3)],
        green,
    )
    _sg_solid(
        p,
        [at(0.9, -1.0, 0.5), at(2.6, -0.9, 0.5), at(2.6, 0.9, 0.5), at(0.9, 1.0, 0.5)],
        [at(0.9, -0.9, 2.2), at(1.8, -0.8, 2.2), at(1.8, 0.8, 2.2), at(0.9, 0.9, 2.2)],
        green,
        gloss=0.3,
    )
    _sg_face(
        p,
        [at(1.82, -0.7, 1.4), at(1.82, 0.7, 1.4), at(1.82, 0.7, 2.1), at(1.82, -0.7, 2.1)],
        (60, 72, 88),
        gloss=0.5,
    )
    _sg_wheels(p, at, 3.2, 1.0, 0.42, math.pi / 2, True)
    for a in (-1.9, -0.6):
        c = at(a, 0.0, 1.3)
        _cylinder(
            p, AIR_SITE, c, (c[0], c[1] - 0.6, c[2] + 0.5), 0.38, (52, 52, 58), steps=10, gloss=0.25
        )


def film_studio() -> Sprite:
    """A Hollywood film studio filling its cell: three great sound stages under arched roofs at
    the back of the lot, its water tower with a gold star on the tank, a backlot street where
    western false fronts and New York brownstones face the backs of flats propped on their
    braces, a film crew shooting a scene with a camera crane, lamps and reflectors round a
    cowboy at the saloon, stars' trailers and cars of the day by the stages, and the grand gate
    with its avenue of palms where the drive comes in."""
    rng = random.Random(1920)
    p = Painter(72, 96, (36, 66))
    outline = _studio_ground(p)
    solids = [
        _sg_cube(u0, u1, v0, v1, 0, STUDIO_WALL + STUDIO_RISE * 0.6)
        for u0, u1, v0, v1 in STUDIO_STAGES
    ]
    solids += [_sg_cube(-8.0, -3.0, 12.5, 17.5, 0, 21.0)]
    solids += [_sg_cube(1.5, 24.0, STUDIO_FRONTS_V, STUDIO_FRONTS_V + 5, 0, 6.0)]
    solids += [_sg_cube(25.0, 35.5, STUDIO_FRONTS_V, STUDIO_FRONTS_V + 3, 0, 10.0)]
    solids += [_sg_cube(26.0, 37.0, STUDIO_FLATS_V, STUDIO_FLATS_V + 0.4, 0, 8.0)]
    _sg_shadows(p, outline, solids)
    for k, (u, v) in enumerate(((-6, 30), (-5, 37), (4, 48), (38.5, 45), (45, 38.5))):
        if _sg_inside(u, v, 1.5):
            _sg_tree(p, u, v, 7.0, rng, k)
    for u0, u1, v0, v1 in STUDIO_STAGES:
        _studio_stage(p, u0, u1, v0, v1)
    _studio_water_tower(p, -5.5, 15.0)
    _studio_scene_dock(p)
    fronts = (
        (1.5, 8.5, 6.5, 8.0, (150, 86, 62), (226, 214, 186), 2),
        (9.0, 13.5, 4.6, 6.2, (190, 160, 112), (120, 90, 62), 1),
        (14.0, 19.0, 4.8, 6.8, (168, 96, 70), (228, 216, 190), 1),
        (19.5, 24.0, 4.2, 5.6, (226, 214, 186), (120, 90, 62), 1),
    )
    for u0, u1, body, front, wall, trim, storeys in fronts:
        _studio_front(p, u0, u1, STUDIO_FRONTS_V, body, front, wall, trim, storeys)
    _studio_ny_front(p, 25.0, 30.0, STUDIO_FRONTS_V, 10.6, (132, 84, 66), (222, 208, 182))
    _studio_ny_front(p, 30.5, 35.5, STUDIO_FRONTS_V, 9.0, (172, 92, 66), (232, 222, 200))
    _studio_trailer(p, 40.0, 21.5, math.pi / 2, (214, 218, 224), False)
    _studio_trailer(p, 44.5, 23.0, math.pi / 2, (236, 228, 206), True)
    _studio_vintage_car(p, 39.4, 15.0, STUDIO_CAR_PAINTS[0], math.pi / 2)
    _studio_beam(p, 9.0, 7.0, 4.0, (6.5, 12.6))
    _studio_beam(p, 3.0, 7.0, 4.2, (5.0, 12.8))
    _lux_horse(p, AIR_SITE, _straight(3.4, 12.2), (110, 70, 46), (40, 32, 28))
    _sg_person(p, 6.6, 12.8, (60, 48, 40), hat=(90, 70, 50))
    _sg_person(p, 7.7, 12.3, (180, 60, 50), hat=(200, 180, 140))
    _studio_reflector(p, 11.6, 13.2, 1.9, (226, 228, 232))
    _studio_lake(p)
    _studio_galleon(p, 16.0, -3.4, math.radians(15))
    _studio_crane(p, 16.5, 9.0, math.radians(200), 34.0)
    _studio_lamp(p, 3.0, 7.0, 4.2, (0.25, 1.0, -0.3), 1.3)
    _studio_lamp(p, 9.0, 7.0, 4.0, (-0.45, 1.0, -0.3), 1.3)
    _sg_person(p, 19.0, 6.4, (60, 70, 120))
    _sg_person(p, 20.2, 7.6, (200, 190, 160), hat=(60, 60, 64))
    _sg_person(p, 12.6, 5.8, (90, 90, 96))
    _studio_brownstone(p, 26.0, 30.0, STUDIO_FLATS_V, 7.4, (150, 92, 72), rng)
    _studio_brownstone(p, 30.0, 33.6, STUDIO_FLATS_V, 9.0, (168, 84, 60), rng)
    _studio_brownstone(p, 33.6, 37.4, STUDIO_FLATS_V, 7.0, (140, 110, 90), rng)
    _studio_gatehouse(p)
    _studio_vintage_car(p, 40.0, 8.5, STUDIO_CAR_PAINTS[1], math.pi)
    _studio_palm(p, 46.0, 17.6, 13.5, -0.4, rng)
    _studio_gate(p)
    _studio_palm(p, 45.0, 2.2, 12.5, 0.5, rng)
    return p.sprite()
