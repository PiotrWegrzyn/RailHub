"""The three power plants, each filling its whole cell, modelled in metres by the house
(parts.METRE) as solids on a layout, on the hexagonal ground of the aircraft works
(aircraft.AIR_SITE): `u` along the lit walls, `v` back along the shaded ones, the middle of the
cell at (22.5, 22.5).

The coal plant is a monumental red-brick turbine hall of tall arched windows before a towering
boiler house, three brick chimneys of different heights behind it, two weathered concrete cooling
towers letting off steam, a coal heap worked by a travelling grab crane beside a siding of loaded
wagons, a conveyor gallery climbing to the bunkers, and a switchyard of lattice gantries and
transformers. The diesel plant is a long mid-century engine house with a row of tall exhaust
stacks over its roof, fuel tanks in a bund wall, banks of radiator fans and a transformer yard.
The gas plant is a modern combined-cycle plant of long white turbine halls, heat recovery boilers
with tall slim stacks, gas spheres and their pipework, and a big transformer and switchyard."""

import math
import random
from collections.abc import Sequence
from itertools import pairwise

from PIL import Image, ImageChops, ImageDraw

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.aircraft import (
    AIR_SITE,
    EYE,
    _air_cast,
    _air_clipped,
    _air_hexagon,
    _air_lit,
    _air_normal,
    _air_segment_in,
    _air_thrown,
    _air_within,
)
from railroads.ui.pixel.art.arms_and_rails import _arched, _clip, _cylinder, _round, _tone
from railroads.ui.pixel.art.homes import Face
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


# Solids -----------------------------------------------------------------------------------
def _pw_at(u: float, v: float, z: float = 0.0) -> Point:
    return AIR_SITE.at(u, v, z)


def _pw_toward(n: P3) -> bool:
    return n[0] * EYE[0] + n[1] * EYE[1] + n[2] * EYE[2] > 1e-6


def _pw_face(
    p: Painter, points: Sequence[P3], colour: RGB, gloss: float = 0.0, edge: float | None = None
) -> None:
    """A flat facet with its corners in metres, lit by the way it faces the eye."""
    n = _air_normal(points)
    if not _pw_toward(n):
        n = (-n[0], -n[1], -n[2])
    tone = _air_lit(colour, n, gloss)
    p.polygon([_pw_at(*q) for q in points], tone, None if edge is None else shade(tone, edge))


def _pw_flat(p: Painter, points: Sequence[tuple[float, float]], colour: RGB, z: float = 0) -> None:
    """A patch of exactly `colour` lying flat `z` up over `points` (u, v)."""
    if len(points) >= 3:
        p.polygon([_pw_at(u, v, z) for u, v in points], colour)


def _pw_site(*insets: float) -> list[tuple[float, float]]:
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


def _pw_cut(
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


def _pw_in(shape: Sequence[tuple[float, float]], u: float, v: float, margin: float = 0.0) -> bool:
    """Whether (u, v) lies inside the convex outline `shape`, `margin` metres in from its edges,
    whichever way round its corners run."""
    if len(shape) < 3:
        return False
    edges = list(zip(shape, [*shape[1:], shape[0]], strict=True))
    turn = -1.0 if sum(u0 * v1 - u1 * v0 for (u0, v0), (u1, v1) in edges) > 0 else 1.0
    for (u0, v0), (u1, v1) in edges:
        long = math.hypot(u1 - u0, v1 - v0) or 1.0
        if turn * ((v1 - v0) * (u - u0) - (u1 - u0) * (v - v0)) / long < margin:
            return False
    return True


def _pw_lay(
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


def _pw_bed(p: Painter, shape: Sequence[tuple[float, float]]) -> None:
    """A bed of the map's own grass kept in a paved yard over the flat outline `shape` (u, v):
    the paving cleared from it and a kerb laid round it."""
    if len(shape) < 3:
        return
    k = fineness()
    ax, ay = p.anchor
    hole = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(hole).polygon(
        [(ax + x * k, ay + y * k) for x, y in (_pw_at(u, v) for u, v in shape)], fill=255
    )
    p.image.putalpha(ImageChops.subtract(p.image.getchannel("A"), hole))
    for a, b in zip(shape, [*shape[1:], shape[0]], strict=True):
        _bar(p, _pw_at(*a), _pw_at(*b), grounds.KERB * M, grounds.KERB_STONE)


def _pw_box_uv(u0: float, u1: float, v0: float, v1: float) -> list[tuple[float, float]]:
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def _pw_box(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    z0: float,
    z1: float,
    colour: RGB,
    top: RGB | None = None,
    edge: float | None = 0.82,
    gloss: float = 0.0,
) -> None:
    """A block on u0..u1, v0..v1 from `z0` up to `z1`: its lit wall, its shaded wall and its top
    in `top` if given."""
    _pw_face(p, [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], colour, gloss, edge)
    _pw_face(p, [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], colour, gloss, edge)
    _pw_face(
        p, [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], top or colour, gloss, edge
    )


def _pw_cube(u0: float, u1: float, v0: float, v1: float, z0: float, z1: float) -> list[P3]:
    return [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


def _pw_rod(p: Painter, a: P3, b: P3, wide: float, colour: RGB) -> None:
    """A bar `wide` metres thick from `a` to `b`."""
    _bar(p, _pw_at(*a), _pw_at(*b), wide * M, colour)


def _pw_path(p: Painter, points: Sequence[P3], wide: float, colour: RGB) -> None:
    for a, b in pairwise(points):
        _pw_rod(p, a, b, wide, colour)


def _pw_pipe(
    p: Painter, a: P3, b: P3, r: float, colour: RGB, gloss: float = 0.2, steps: int = 12
) -> None:
    """A round pipe `r` metres round from `a` to `b`, lit as it turns."""
    _cylinder(p, AIR_SITE, a, b, r, colour, steps=steps, gloss=gloss)


def _pw_turned(
    p: Painter,
    u: float,
    v: float,
    profile: Sequence[tuple[float, float]],
    colour: RGB,
    cap: RGB | None = None,
    gloss: float = 0.15,
    steps: int = 20,
) -> None:
    """An upright round thing on (u, v), `profile` its radius at each height from the foot up,
    closed on top in `cap`."""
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


def _pw_round_turns(steps: int = 28) -> list[tuple[float, float]]:
    """The turns, start and end, of the facets of a round body that face the eye."""
    out = []
    for k in range(steps):
        t0, t1 = 2 * math.pi * k / steps, 2 * math.pi * (k + 1) / steps
        t = (t0 + t1) / 2
        if math.cos(t) - math.sin(t) > 0:
            out.append((t0, t1))
    return out


def _pw_ring(
    p: Painter,
    u: float,
    v: float,
    r: float,
    z: float,
    colour: RGB,
    wide: float = 0.14,
    steps: int = 28,
) -> None:
    """A line round an upright round body `r` round on (u, v), `z` up, on its side turned to the
    eye and toned as that side faces, such as a band, a seam or a course of bricks."""
    for t0, t1 in _pw_round_turns(steps):
        t = (t0 + t1) / 2
        tone = shade(colour, _tone((math.cos(t), math.sin(t), 0.0)))
        _pw_rod(
            p,
            (u + r * math.cos(t0), v + r * math.sin(t0), z),
            (u + r * math.cos(t1), v + r * math.sin(t1), z),
            wide,
            tone,
        )


def _pw_disc(
    p: Painter, centre: P3, e1: P3, e2: P3, r: float, colour: RGB, steps: int = 14
) -> None:
    p.polygon([_pw_at(*q) for q in _round(centre, e1, e2, r, steps)], colour)


def _pw_sphere(
    p: Painter, centre: P3, r: float, colour: RGB, gloss: float = 0.35, rings: int = 12
) -> None:
    """A ball `r` metres round on `centre`, its facets turned to the eye lit as they face, with
    a glint where the light catches it."""
    cu, cv, cz = centre
    steps = 2 * rings
    for i in range(rings):
        a0 = -math.pi / 2 + math.pi * i / rings
        a1 = -math.pi / 2 + math.pi * (i + 1) / rings
        for j in range(steps):
            t0, t1 = 2 * math.pi * j / steps, 2 * math.pi * (j + 1) / steps
            am, tm = (a0 + a1) / 2, (t0 + t1) / 2
            n = (math.cos(am) * math.cos(tm), math.cos(am) * math.sin(tm), math.sin(am))
            if not _pw_toward(n):
                continue
            quad = [
                (
                    cu + r * math.cos(a) * math.cos(t),
                    cv + r * math.cos(a) * math.sin(t),
                    cz + r * math.sin(a),
                )
                for a, t in ((a0, t0), (a0, t1), (a1, t1), (a1, t0))
            ]
            tone = _air_lit(colour, n, gloss)
            p.polygon([_pw_at(*q) for q in quad], tone, tone)


def _pw_heap(p: Painter, u: float, v: float, r: float, high: float, colour: RGB) -> None:
    """A heap of loose stuff, a cone `r` round and `high` tall with a blunt top."""
    _cylinder(
        p,
        AIR_SITE,
        (u, v, 0.0),
        (u, v, high),
        r,
        colour,
        r1=r * 0.12,
        cap=colour,
        steps=14,
        gloss=0.08,
    )


def _pw_inside(u: float, v: float, margin: float = 0.0) -> bool:
    """Whether (u, v) lies on the hexagonal ground, `margin` painter units in from its rim."""
    x, y = (u + v - 45) * M, (u - v) * M / 2
    top = 33 / math.sqrt(3)
    return abs(x) <= 33 - margin and abs(y) <= top - abs(x) * top / 66 - margin


def _pw_shadows(p: Painter, outline: Sequence[Point], solids: Sequence[Sequence[P3]]) -> None:
    """The shadows the solids with corners `solids` throw over the ground."""
    _air_cast(p, outline, [_air_thrown(s) for s in solids], 0.3)


def _pw_strip(
    p: Painter, a: tuple[float, float], b: tuple[float, float], wide: float, surface: str
) -> None:
    """A strip of `surface` `wide` metres across from `a` to `b`, kept to the cell, its edges
    frayed a little."""
    (ua, va), (ub, vb) = a, b
    length = math.hypot(ub - ua, vb - va) or 1.0
    nu, nv = -(vb - va) / length * wide / 2, (ub - ua) / length * wide / 2
    shape = [(ua + nu, va + nv), (ub + nu, vb + nv), (ub - nu, vb - nv), (ua - nu, va - nv)]
    _pw_lay(p, _air_within(shape, 0.97), surface, fray=0.3, seed=7)


def _pw_line(
    p: Painter, a: tuple[float, float], b: tuple[float, float], z: float, wide: float, colour: RGB
) -> None:
    """A line `z` up from `a` to `b` over the ground, kept to the cell."""
    seg = _air_segment_in(_air_hexagon(0.97), a, b, 0.2)
    if seg:
        _pw_rod(p, (*seg[0], z), (*seg[1], z), wide, colour)


def _pw_rails(p: Painter, a: tuple[float, float], b: tuple[float, float]) -> None:
    """A siding from `a` to `b`: a bed of ballast, timber sleepers every 0.7 m and two steel
    rails, kept to the cell."""
    (ua, va), (ub, vb) = a, b
    length = math.hypot(ub - ua, vb - va)
    du, dv = (ub - ua) / length, (vb - va) / length
    _pw_strip(p, a, b, 3.4, "gravel")
    t = 0.35
    while t < length:
        cu, cv = ua + du * t, va + dv * t
        ends = [(cu - dv * 1.3, cv + du * 1.3), (cu + dv * 1.3, cv - du * 1.3)]
        if all(_pw_inside(*q, 0.8) for q in ends):
            _pw_rod(p, (*ends[0], 0.03), (*ends[1], 0.03), 0.26, (84, 66, 52))
        t += 0.7
    for s in (-0.72, 0.72):
        a1, b1 = (ua - dv * s, va + du * s), (ub - dv * s, vb + du * s)
        _pw_line(p, a1, b1, 0.08, 0.15, (92, 74, 62))
        _pw_line(p, a1, b1, 0.17, 0.08, (190, 192, 196))


def _pw_plume(
    p: Painter,
    x: float,
    y: float,
    size: float,
    colour: RGB,
    alpha: float,
    rise: float,
    drift: float,
    puffs: int = 7,
    seed: int = 0,
) -> None:
    """Steam or smoke rising from (x, y) on the screen in `puffs` soft clouds, `size` metres
    round at first and growing and thinning as they rise `rise` and drift `drift` metres, each
    lit on its upper left and greyer underneath, kept to the cell."""
    rng = random.Random(seed)
    for k in range(puffs):
        t = k / max(1, puffs - 1)
        r = size * (0.75 + 1.5 * t) * M
        cx = x + drift * t**1.4 * M + rng.uniform(-0.25, 0.25) * r
        cy = y - rise * t * M + rng.uniform(-0.15, 0.15) * r
        cx = min(cx, 32.4 - r)
        a = alpha * (1 - 0.6 * t)
        blur = (0.25 + 0.45 * t) * size
        p.soft(
            [(cx - r, cy - r * 0.78, cx + r, cy + r * 0.78)], shade(colour, 0.84), a * 0.75, blur
        )
        q = r * 0.78
        p.soft(
            [
                (
                    cx - q - 0.18 * r,
                    cy - q * 0.8 - 0.2 * r,
                    cx + q - 0.18 * r,
                    cy + q * 0.8 - 0.2 * r,
                )
            ],
            colour,
            a,
            blur,
        )


def _pw_speck(p: Painter, u: float, v: float, z: float, r: float, colour: RGB) -> None:
    """A speck `r` metres round at (u, v, z), such as a lump of coal or a stone of gravel."""
    x, y = _pw_at(u, v, z)
    p.blob(x - r * M, y - r * M * 0.7, x + r * M, y + r * M * 0.7, colour)


def _pw_tree(
    p: Painter, u: float, v: float, high: float, rng: random.Random, k: int = 0, slim: bool = False
) -> None:
    """A model tree `high` metres tall at (u, v): a broad crown of tufts, or a slim poplar of the
    kind planted round works, lit from the left and dark in its own shade."""
    dark, mid, light = LEAVES[k % len(LEAVES)]
    x, y = _pw_at(u, v)
    p.blob(x - 0.9 * high * 0.18 * M, y - 0.2 * M, x + high * 0.25 * M, y + 0.45 * M, (48, 70, 36))
    _bar(p, (x, y), (x, y - high * 0.4 * M), 0.24 * M, TRUNK)
    if slim:
        rx, ry, cy = high * 0.13 * M, high * 0.42 * M, y - high * 0.58 * M
    else:
        rx, ry, cy = high * 0.3 * M, high * 0.3 * M, y - high * 0.62 * M
    p.blob(x - rx, cy - ry, x + rx, cy + ry, dark)
    for _ in range(6):
        dx, dy = rng.uniform(-0.6, 0.3) * rx, rng.uniform(-0.75, 0.25) * ry
        s = rng.uniform(0.42, 0.6)
        p.blob(x + dx - s * rx, cy + dy - s * ry, x + dx + s * rx, cy + dy + s * ry * 0.9, mid)
    for _ in range(4):
        dx, dy = rng.uniform(-0.65, 0.0) * rx, rng.uniform(-0.85, -0.25) * ry
        s = rng.uniform(0.2, 0.34)
        p.blob(x + dx - s * rx, cy + dy - s * ry, x + dx + s * rx, cy + dy + s * ry * 0.8, light)


def _pw_worker(
    p: Painter,
    u: float,
    v: float,
    coat: RGB,
    hat: RGB = (236, 196, 52),
    legs: RGB = (46, 50, 62),
    arm: float = 0.0,
) -> None:
    """A worker 1.8 m tall standing at (u, v) in overalls and a hard hat, one arm raised `arm`
    of the way to pointing."""
    x, y = _pw_at(u, v)
    p.blob(x - 0.3 * M, y - 0.1 * M, x + 0.5 * M, y + 0.14 * M, (40, 40, 44))
    _bar(p, (x - 0.1 * M, y), (x - 0.1 * M, y - 0.86 * M), 0.18 * M, shade(legs, 0.9))
    _bar(p, (x + 0.1 * M, y), (x + 0.1 * M, y - 0.86 * M), 0.18 * M, shade(legs, 0.72))
    body = [(-0.26, 0.82), (0.26, 0.82), (0.23, 1.5), (-0.23, 1.5)]
    p.polygon([(x + a * M, y - b * M) for a, b in body], coat)
    dark = [(0.06, 0.82), (0.26, 0.82), (0.23, 1.5), (0.06, 1.5)]
    p.polygon([(x + a * M, y - b * M) for a, b in dark], shade(coat, 0.76))
    _bar(
        p,
        (x - 0.24 * M, y - 1.42 * M),
        (x - (0.3 + 0.3 * arm) * M, y - (0.9 + 0.7 * arm) * M),
        0.13 * M,
        shade(coat, 0.9),
    )
    p.blob(x - 0.13 * M, y - 1.78 * M, x + 0.13 * M, y - 1.48 * M, (224, 182, 150))
    p.blob(x - 0.2 * M, y - 1.83 * M, x + 0.2 * M, y - 1.7 * M, shade(hat, 0.85))
    p.blob(x - 0.14 * M, y - 1.95 * M, x + 0.14 * M, y - 1.72 * M, hat)


def _pw_wheels(p: Painter, along_u: bool, spots: Sequence[float], other: float, r: float) -> None:
    """Dark tyres round grey hubs `r` round on the side of a vehicle turned to the eye: at each of
    `spots` along it, `other` the place of that side across it."""
    for s in spots:
        if along_u:
            c, e1 = (s, other - 0.02, r), (1.0, 0.0, 0.0)
        else:
            c, e1 = (other + 0.02, s, r), (0.0, 1.0, 0.0)
        _pw_disc(p, c, e1, (0.0, 0.0, 1.0), r, (30, 30, 34), 12)
        _pw_disc(p, c, e1, (0.0, 0.0, 1.0), r * 0.5, (150, 152, 156), 10)


def _pw_lorry(
    p: Painter,
    u: float,
    v: float,
    along_u: bool,
    cab: RGB,
    body: RGB,
    load: RGB | None = None,
    tank: bool = False,
) -> None:
    """A lorry 7 m long standing at (u, v): along u it faces +u with its near side to the lit
    wall, along v it faces -v with its near side to the shaded one. Its body is an open box with
    `load` heaped in it, or a round tank."""
    glass = (60, 76, 92)
    if along_u:
        _pw_box(p, u - 3.5, u + 3.5, v - 1.1, v + 1.1, 0.5, 0.9, (40, 40, 44))
        _pw_box(p, u + 1.6, u + 3.6, v - 1.2, v + 1.2, 0.9, 2.9, cab)
        _pw_face(
            p,
            [
                (u + 3.61, v - 1.0, 1.9),
                (u + 3.61, v + 1.0, 1.9),
                (u + 3.61, v + 1.0, 2.7),
                (u + 3.61, v - 1.0, 2.7),
            ],
            glass,
            0.4,
        )
        _pw_face(
            p,
            [
                (u + 2.3, v - 1.21, 1.9),
                (u + 3.3, v - 1.21, 1.9),
                (u + 3.3, v - 1.21, 2.7),
                (u + 2.3, v - 1.21, 2.7),
            ],
            glass,
            0.4,
        )
        if tank:
            _pw_pipe(p, (u - 3.4, v, 1.95), (u + 1.3, v, 1.95), 1.05, body, 0.35, 16)
        else:
            _pw_box(p, u - 3.5, u + 1.4, v - 1.2, v + 1.2, 0.9, 2.3, body)
            if load is not None:
                _pw_face(
                    p,
                    [
                        (u - 3.3, v - 1.0, 2.3),
                        (u + 1.2, v - 1.0, 2.3),
                        (u + 1.2, v + 1.0, 2.3),
                        (u - 3.3, v + 1.0, 2.3),
                    ],
                    shade(load, 0.8),
                )
                _pw_heap_ridge(p, (u - 3.0, v), (u + 0.9, v), 0.9, 0.5, 2.3, load)
        _pw_wheels(p, True, (u - 2.4, u - 1.0, u + 2.5), v - 1.1, 0.5)
    else:
        _pw_box(p, u - 1.1, u + 1.1, v - 3.5, v + 3.5, 0.5, 0.9, (40, 40, 44))
        if tank:
            _pw_pipe(p, (u, v + 3.4, 1.95), (u, v - 1.3, 1.95), 1.05, body, 0.35, 16)
        else:
            _pw_box(p, u - 1.2, u + 1.2, v - 1.4, v + 3.5, 0.9, 2.3, body)
            if load is not None:
                _pw_heap_ridge(p, (u, v + 3.0), (u, v - 0.9), 0.9, 0.5, 2.3, load)
        _pw_box(p, u - 1.2, u + 1.2, v - 3.6, v - 1.6, 0.9, 2.9, cab)
        _pw_face(
            p,
            [
                (u - 1.0, v - 3.61, 1.9),
                (u + 1.0, v - 3.61, 1.9),
                (u + 1.0, v - 3.61, 2.7),
                (u - 1.0, v - 3.61, 2.7),
            ],
            glass,
            0.4,
        )
        _pw_face(
            p,
            [
                (u + 1.21, v - 3.3, 1.9),
                (u + 1.21, v - 2.3, 1.9),
                (u + 1.21, v - 2.3, 2.7),
                (u + 1.21, v - 3.3, 2.7),
            ],
            glass,
            0.4,
        )
        _pw_wheels(p, False, (v - 2.5, v + 1.0, v + 2.4), u + 1.1, 0.5)


def _pw_heap_ridge(
    p: Painter,
    a: tuple[float, float],
    b: tuple[float, float],
    half: float,
    high: float,
    z: float,
    colour: RGB,
) -> None:
    """A long heap of loose stuff from `a` to `b`, `half` metres either side of its ridge and
    `high` over `z`, such as coal heaped in a wagon."""
    (ua, va), (ub, vb) = a, b
    length = math.hypot(ub - ua, vb - va) or 1.0
    nu, nv = -(vb - va) / length * half, (ub - ua) / length * half
    ridge = [(ua, va, z + high), (ub, vb, z + high)]
    sides = [
        [(ua + nu, va + nv, z), (ub + nu, vb + nv, z), ridge[1], ridge[0]],
        [(ua - nu, va - nv, z), (ub - nu, vb - nv, z), ridge[1], ridge[0]],
        [(ua + nu, va + nv, z), (ua - nu, va - nv, z), ridge[0]],
        [(ub + nu, vb + nv, z), (ub - nu, vb - nv, z), ridge[1]],
    ]
    middle = ((ua + ub) / 2, (va + vb) / 2, z + high / 3)
    for face in sides:
        n = _air_normal(face)
        c = [sum(q[i] for q in face) / len(face) for i in range(3)]
        if n[0] * (c[0] - middle[0]) + n[1] * (c[1] - middle[1]) + n[2] * (c[2] - middle[2]) < 0:
            n = (-n[0], -n[1], -n[2])
        if _pw_toward(n):
            tone = _air_lit(colour, n, 0.1)
            p.polygon([_pw_at(*q) for q in face], tone, shade(tone, 0.9))


def _pw_lattice(
    p: Painter, a0: P3, a1: P3, b0: P3, b1: P3, panels: int, wide: float, colour: RGB
) -> None:
    """A lattice of steel between the chord from `a0` to `a1` and the one from `b0` to `b1`:
    both chords, a strut across at every panel and a brace crossing each."""

    def at(a: P3, b: P3, t: float) -> P3:
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)

    for k in range(panels):
        t0, t1 = k / panels, (k + 1) / panels
        _pw_rod(p, at(a0, a1, t0), at(b0, b1, t1), wide * 0.7, colour)
        _pw_rod(p, at(b0, b1, t0), at(a0, a1, t1), wide * 0.7, colour)
        _pw_rod(p, at(a0, a1, t1), at(b0, b1, t1), wide * 0.8, colour)
    _pw_rod(p, a0, b0, wide * 0.8, colour)
    _pw_rod(p, a0, a1, wide, colour)
    _pw_rod(p, b0, b1, wide, colour)


def _pw_insulator(p: Painter, top: P3, long: float, colour: RGB = (176, 120, 82)) -> P3:
    """A string of porcelain discs hanging `long` metres from `top`; where it ends."""
    end = (top[0], top[1], top[2] - long)
    _pw_rod(p, top, end, 0.1, shade(colour, 0.7))
    k = max(2, round(long / 0.32))
    for i in range(k):
        z = top[2] - long * (i + 0.5) / k
        x, y = _pw_at(top[0], top[1], z)
        p.blob(x - 0.2 * M, y - 0.07 * M, x + 0.2 * M, y + 0.07 * M, colour)
    return end


def _pw_post_insulator(p: Painter, foot: P3, high: float, colour: RGB = (176, 120, 82)) -> P3:
    """A stack of porcelain sheds standing `high` metres on `foot`; its top."""
    top = (foot[0], foot[1], foot[2] + high)
    _pw_rod(p, foot, top, 0.12, shade(colour, 0.72))
    k = max(2, round(high / 0.3))
    for i in range(k):
        z = foot[2] + high * (i + 0.6) / k
        x, y = _pw_at(foot[0], foot[1], z)
        p.blob(x - 0.2 * M, y - 0.07 * M, x + 0.2 * M, y + 0.07 * M, colour)
    return top


def _pw_wire(p: Painter, a: P3, b: P3, sag: float, colour: RGB, wide: float = 0.07) -> None:
    """A conductor strung from `a` to `b`, sagging `sag` metres in the middle."""
    points = []
    for k in range(9):
        t = k / 8
        points.append(
            (
                a[0] + (b[0] - a[0]) * t,
                a[1] + (b[1] - a[1]) * t,
                a[2] + (b[2] - a[2]) * t - 4 * sag * t * (1 - t),
            )
        )
    _pw_path(p, points, wide, colour)


def _pw_pylon(
    p: Painter, u: float, v: float, high: float, colour: RGB, arms: Sequence[tuple[float, float]]
) -> list[P3]:
    """A lattice steel pylon `high` metres tall on (u, v): four legs splayed at the foot, braced
    in crossed lattice, and cross-arms reaching along u at each of `arms` (height, reach), strings
    of insulators hanging from their tips. Returns where the conductors hang, back arms first."""
    base, waist = 1.7, 0.55
    dark = shade(colour, 0.72)

    def leg(su: float, sv: float, z: float) -> P3:
        w = base + (waist - base) * min(1.0, z / (high * 0.85))
        return (u + su * w, v + sv * w, z)

    zs = [0.0, high * 0.22, high * 0.42, high * 0.6, high * 0.78, high * 0.9]
    for su, sv in ((-1, 1), (1, 1)):
        _pw_path(p, [leg(su, sv, z) for z in zs], 0.16, dark)
    for z0, z1 in pairwise(zs):
        _pw_lattice(p, leg(-1, 1, z0), leg(-1, 1, z1), leg(1, 1, z0), leg(1, 1, z1), 1, 0.08, dark)
    hangs = []
    for z, reach in arms:
        for s in (-1, 1):
            tip = (u + s * (waist + reach), v, z)
            _pw_rod(p, (u + s * waist, v + waist, z), tip, 0.1, dark)
    for su, sv in ((-1, -1), (1, -1)):
        _pw_path(p, [leg(su, sv, z) for z in zs], 0.18, colour)
    for z0, z1 in pairwise(zs):
        _pw_lattice(
            p, leg(-1, -1, z0), leg(-1, -1, z1), leg(1, -1, z0), leg(1, -1, z1), 1, 0.09, colour
        )
        _pw_lattice(
            p,
            leg(1, -1, z0),
            leg(1, -1, z1),
            leg(1, 1, z0),
            leg(1, 1, z1),
            1,
            0.09,
            shade(colour, 0.86),
        )
    peak = (u, v, high)
    for su, sv in ((-1, -1), (1, -1), (1, 1)):
        _pw_rod(p, leg(su, sv, zs[-1]), peak, 0.12, colour)
    for z, reach in arms:
        for s in (-1, 1):
            tip = (u + s * (waist + reach), v, z)
            _pw_rod(p, (u + s * waist, v - waist, z), tip, 0.12, colour)
            _pw_rod(p, (u + s * waist, v - waist, z + 1.2), tip, 0.08, colour)
            hangs.append(_pw_insulator(p, tip, 1.6, (200, 196, 186)))
    return hangs


def _pw_palisade(
    p: Painter, a: tuple[float, float], b: tuple[float, float], high: float, colour: RGB
) -> None:
    """A steel palisade fence `high` metres tall from `a` to `b`, kept to the cell: close pales
    with pointed tops on two rails, and posts every 2.5 m."""
    seg = _air_segment_in(_air_hexagon(0.96), a, b, 0.1)
    if not seg:
        return
    (ua, va), (ub, vb) = seg
    length = math.hypot(ub - ua, vb - va)
    k = max(2, round(length / 0.45))
    for i in range(k + 1):
        t = i / k
        u, v = ua + (ub - ua) * t, va + (vb - va) * t
        _pw_rod(p, (u, v, 0.0), (u, v, high), 0.1, colour)
    for z in (0.35, high - 0.35):
        _pw_rod(p, (ua, va, z), (ub, vb, z), 0.1, shade(colour, 0.8))
    posts = max(1, round(length / 2.5))
    for i in range(posts + 1):
        t = i / posts
        u, v = ua + (ub - ua) * t, va + (vb - va) * t
        _pw_rod(p, (u, v, 0.0), (u, v, high + 0.1), 0.16, shade(colour, 0.75))


def _pw_mesh_fence(
    p: Painter, a: tuple[float, float], b: tuple[float, float], high: float, colour: RGB
) -> None:
    """A chain-link fence `high` metres tall from `a` to `b`, kept to the cell: a see-through
    mesh on posts every 3 m with a wire along its top."""
    seg = _air_segment_in(_air_hexagon(0.96), a, b, 0.1)
    if not seg:
        return
    (ua, va), (ub, vb) = seg
    p.glaze(
        [_pw_at(ua, va, 0), _pw_at(ub, vb, 0), _pw_at(ub, vb, high), _pw_at(ua, va, high)],
        colour,
        0.28,
    )
    length = math.hypot(ub - ua, vb - va)
    posts = max(1, round(length / 3))
    for i in range(posts + 1):
        t = i / posts
        u, v = ua + (ub - ua) * t, va + (vb - va) * t
        _pw_rod(p, (u, v, 0.0), (u, v, high + 0.2), 0.12, shade(colour, 0.7))
    _pw_rod(p, (ua, va, high), (ub, vb, high), 0.08, shade(colour, 0.8))
    _pw_rod(p, (ua, va, high + 0.2), (ub, vb, high + 0.2), 0.05, shade(colour, 0.9))


def _pw_lamp(p: Painter, u: float, v: float, high: float, colour: RGB = (56, 60, 62)) -> None:
    """A lamp post `high` metres tall with its lamp hanging from a short arm."""
    _pw_rod(p, (u, v, 0), (u, v, high), 0.14, colour)
    _pw_rod(p, (u, v, high), (u + 0.8, v, high), 0.1, colour)
    x, y = _pw_at(u + 0.8, v, high - 0.15)
    p.blob(x - 0.25 * M, y - 0.12 * M, x + 0.25 * M, y + 0.14 * M, (236, 226, 190))


def _pw_drums(p: Painter, spots: Sequence[tuple[float, float]], colour: RGB) -> None:
    """Steel drums standing at each of `spots`."""
    for u, v in sorted(spots, key=lambda s: s[0] - s[1]):
        _pw_turned(p, u, v, [(0, 0.3), (0.9, 0.3)], colour, shade(colour, 1.1), 0.2, 10)
        _pw_ring(p, u, v, 0.31, 0.3, shade(colour, 0.7), 0.06, 10)
        _pw_ring(p, u, v, 0.31, 0.6, shade(colour, 0.7), 0.06, 10)


def _pw_transformer(
    p: Painter, u: float, v: float, du: float, dv: float, high: float, colour: RGB
) -> list[P3]:
    """A transformer on a plinth: its tank `du` by `dv` metres and `high` tall on (u, v), banks of
    radiator fins on its sides, a conservator lying on top and three tall bushings; their tops."""
    u0, u1, v0, v1 = u - du / 2, u + du / 2, v - dv / 2, v + dv / 2
    _pw_box(p, u0 - 0.5, u1 + 0.5, v0 - 0.5, v1 + 0.5, 0, 0.4, (176, 172, 164))
    fin = shade(colour, 0.92)
    for k in range(6):
        s = v0 + 0.3 + (dv - 0.6) * k / 5
        _pw_box(p, u1, u1 + 0.9, s - 0.06, s + 0.06, 0.8, high - 0.4, fin, edge=0.7)
    _pw_box(p, u0, u1, v0, v1, 0.4, high, colour)
    for k in range(5):
        s = u0 + 0.4 + (du - 0.8) * k / 4
        _pw_box(p, s - 0.06, s + 0.06, v0 - 0.8, v0, 0.8, high - 0.4, fin, edge=0.7)
    _pw_rod(p, (u0, v0, high), (u1, v0, high), 0.12, shade(colour, 1.15))
    tops = []
    for k in range(3):
        s = u0 + du * (k + 1) / 4
        foot = (s, v0 + dv * 0.35, high)
        tops.append(_pw_post_insulator(p, foot, 1.9, (178, 112, 74)))
    _pw_pipe(
        p, (u0 + 0.3, v1 - 0.6, high + 1.3), (u1 - 0.3, v1 - 0.6, high + 1.3), 0.45, colour, 0.25
    )
    _pw_rod(
        p, (u0 + 0.6, v1 - 0.6, high), (u0 + 0.6, v1 - 0.6, high + 0.9), 0.12, shade(colour, 0.7)
    )
    return tops


def _pw_round_solid(u: float, v: float, rings: Sequence[tuple[float, float]]) -> list[P3]:
    """The corners of a round solid on (u, v) with radius r at each height z of `rings`, for
    the shadow it throws."""
    return [
        (u + r * math.cos(t), v + r * math.sin(t), z)
        for z, r in rings
        for t in (2 * math.pi * k / 12 for k in range(12))
    ]


def _pw_on(face: Face, outline: Sequence[tuple[float, float]], o: float = 0.0) -> list[Point]:
    return [face.at(s, z, o) for s, z in outline]


def _pw_patch(
    p: Painter, face: Face, outline: Sequence[tuple[float, float]], colour: RGB, o: float = 0.0
) -> None:
    """A flat patch with its outline (s, z) on a wall, toned as the wall."""
    p.polygon(_pw_on(face, outline, o), face.tone(colour))


def _pw_wall_rod(
    p: Painter,
    face: Face,
    a: tuple[float, float],
    b: tuple[float, float],
    wide: float,
    colour: RGB,
    o: float = 0.0,
) -> None:
    """A bar `wide` metres thick on a wall from (s, z) `a` to `b`, toned as the wall."""
    _bar(p, face.at(*a, o), face.at(*b, o), wide * M, face.tone(colour))


def _pw_courses(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    colour: RGB,
    step: float = 0.55,
) -> None:
    """Faint courses of brick across a wall from `s0` to `s1` along it, `z0` to `z1` up it."""
    z = z0 + step
    while z < z1 - 0.1:
        _pw_wall_rod(p, face, (s0, z), (s1, z), 0.12, shade(colour, 0.93))
        z += step


def _pw_soot(
    p: Painter, face: Face, s: float, z: float, wide: float, long: float, k: float = 0.16
) -> None:
    """A streak of soot and rain run down a wall from (s, z), `wide` across and `long` down,
    fading as it goes."""
    for i in range(3):
        t0, t1 = i / 3, (i + 1) / 3
        w = wide * (1 - 0.3 * t0)
        p.glaze(
            [
                face.at(s - w / 2, z - long * t0),
                face.at(s + w / 2, z - long * t0),
                face.at(s + w / 2 * 0.8, z - long * t1),
                face.at(s - w / 2 * 0.8, z - long * t1),
            ],
            (28, 24, 26),
            k * (1 - 0.3 * i),
        )


def _pw_arched_window(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    sill: float,
    spring: float,
    rise: float,
    glass: RGB,
    sky: RGB,
    frame: RGB,
    dressing: RGB,
    wall: RGB,
    lights: int = 3,
) -> None:
    """A tall arched window of small iron panes on a wall: a stone surround with a keystone and
    a sill, a deep reveal in shadow on its left and over its head, and glass that catches the sky
    more the higher it goes."""
    sc, half = (s0 + s1) / 2, (s1 - s0) / 2
    _pw_patch(p, face, _arched(s0 - 0.3, s1 + 0.3, sill - 0.15, spring, rise + 0.3, 12), dressing)
    _pw_patch(p, face, _arched(s0, s1, sill, spring, rise, 12), shade(wall, 0.45))
    rows = max(3, round((spring - sill) / 0.85))
    inset = 0.16
    for i in range(rows):
        za = sill + (spring - sill) * i / rows
        zb = sill + (spring - sill) * (i + 1) / rows
        t = (i + 0.5) / (rows + 1)
        tone = tuple(round(glass[c] + (sky[c] - glass[c]) * t**1.6) for c in range(3))
        _pw_patch(p, face, [(s0 + inset, za), (s1, za), (s1, zb), (s0 + inset, zb)], tone)
    head = [
        (
            s0 + inset + (s1 - s0 - inset) / 2 - (half - inset / 2) * math.cos(t),
            spring + (rise - inset) * math.sin(t),
        )
        for t in (math.pi * k / 12 for k in range(13))
    ]
    _pw_patch(p, face, head, tuple(round(glass[c] + (sky[c] - glass[c]) * 0.85) for c in range(3)))
    for k in range(1, lights):
        s = s0 + (s1 - s0) * k / lights
        crown = spring + rise * math.sqrt(max(0.0, 1 - ((s - sc) / half) ** 2)) - inset
        _pw_wall_rod(p, face, (s, sill), (s, crown), 0.09, frame)
    for i in range(1, rows + 1):
        z = sill + (spring - sill) * i / rows
        _pw_wall_rod(p, face, (s0 + inset, z), (s1, z), 0.08, frame)
    _pw_wall_rod(
        p, face, (sc, spring + rise - 0.1), (sc, spring + rise + 0.35), 0.5, shade(dressing, 1.05)
    )
    face_sill = [
        (s0 - 0.25, sill - 0.05),
        (s1 + 0.25, sill - 0.05),
        (s1 + 0.25, sill - 0.3),
        (s0 - 0.25, sill - 0.3),
    ]
    _pw_patch(p, face, face_sill, shade(dressing, 1.08), 0.12)


# The coal power plant ----------------------------------------------------------------------
PW_COAL_BRICK: RGB = (152, 66, 48)
PW_COAL_BLUE_BRICK: RGB = (84, 62, 62)
PW_COAL_STONE: RGB = (214, 202, 176)
PW_COAL_SLATE: RGB = (76, 80, 92)
PW_COAL: RGB = (36, 36, 40)
PW_COAL_CINDER: RGB = (112, 106, 100)
PW_COAL_TOWER: RGB = (184, 180, 168)
PW_COAL_IRON: RGB = (54, 56, 60)
PW_COAL_RUST: RGB = (128, 70, 46)
PW_COAL_GLASS: RGB = (58, 72, 86)
PW_COAL_SKY: RGB = (156, 180, 194)
PW_COAL_FRAME: RGB = (204, 198, 180)
PW_COAL_STEAM: RGB = (244, 244, 242)
PW_COAL_SMOKE: RGB = (120, 118, 120)
PW_COAL_GRAVEL: RGB = (152, 148, 138)
PW_COAL_CLADDING: RGB = (104, 106, 108)
PW_COAL_STEEL: RGB = (126, 132, 130)

# The turbine hall, the boiler house behind it (u0, u1, v0, v1) and their heights.
PW_COAL_HALL = (18.5, 42.5, 6.0, 17.0)
PW_COAL_EAVE, PW_COAL_RIDGE = 13.0, 17.0
PW_COAL_BOILER = (19.5, 37.0, 17.0, 27.0)
PW_COAL_BOILER_TOP = 22.0
# The two cooling towers (u, v, radius at the foot, height) and the three chimneys (u, v,
# radius at the foot, height).
PW_COAL_TOWERS = ((2.5, 37.5, 6.6, 26.0), (-1.0, 22.5, 6.2, 24.0))
PW_COAL_CHIMNEYS = ((22.0, 30.5, 1.7, 33.0), (29.0, 31.5, 1.9, 38.0), (35.5, 29.5, 1.5, 28.0))
PW_COAL_SIDING_V = -4.4
PW_COAL_CRANE_V = 10.0
# The coal conveyor gallery from the hopper house up to the bunker bay, foot to head.
PW_COAL_GALLERY = ((15.2, -0.8, 6.2), (20.4, 18.5, 23.2))


def _pw_coal_ground(p: Painter, rng: random.Random) -> list[Point]:
    """The ground: the works yard of cinders black with coal dust round the stockpile, frayed
    into the grass at its rim, setts along the halls and for the road by the siding, and the
    gravel of the switchyard; the outline the shadows fall in."""
    yard = _pw_site(9.0, 3.0, 2.6, 2.0, 1.2, 3.4)
    _pw_lay(p, yard, "cinders", seed=1)
    for _ in range(40):
        u, v = rng.uniform(0, 46), rng.uniform(-6, 48)
        if _pw_inside(u, v, 3):
            x, y = _pw_at(u, v)
            r = rng.uniform(0.6, 1.8) * M
            ash = shade(PW_COAL_CINDER, rng.uniform(0.82, 1.1))
            if _pw_in(yard, u, v, 2.5):
                p.soft([(x - r, y - r / 2, x + r, y + r / 2)], ash, 0.35, 0.3)
    x, y = _pw_at(6.5, 10)
    p.soft([(x - 9 * M, y - 6 * M, x + 11 * M, y + 7 * M)], (44, 42, 44), 0.6, 0.8)
    x, y = _pw_at(15, -3)
    p.soft([(x - 6 * M, y - 2.5 * M, x + 9 * M, y + 3 * M)], (52, 50, 52), 0.5, 0.8)
    _pw_lay(p, _pw_cut(_pw_box_uv(14.5, 43.0, 3.0, 28.5), yard), "setts", fray=0.5, seed=2)
    _pw_lay(p, _pw_cut(_pw_box_uv(11.0, 47.0, -0.8, 3.4), yard), "setts", fray=0.5, seed=2)
    switchyard = _pw_cut(_pw_box_uv(43.5, 56.0, 3.0, 41.0), yard)
    _pw_lay(p, switchyard, "gravel", fray=0.4, seed=3)
    for _ in range(140):
        u, v = rng.uniform(43.5, 56), rng.uniform(3, 41)
        if _pw_inside(u, v, 2):
            size, tone = rng.uniform(0.1, 0.2), rng.choice((0.85, 1.12))
            if _pw_in(switchyard, u, v, 0.5):
                _pw_speck(p, u, v, 0.0, size, shade(PW_COAL_GRAVEL, tone))
    return [_pw_at(u, v) for u, v in _air_hexagon(0.97)]


def _pw_coal_cooling_tower(
    p: Painter, u: float, v: float, r: float, high: float, rng: random.Random
) -> None:
    """A cooling tower of weathered concrete: a hyperbolic shell standing on a ring of raking
    columns over its pond, the lines of its shuttering showing, rain-streaked and darkened round
    its lip, open at the top where the inner wall shows, a light plume of steam rising from it."""
    legs = 2.0
    zt, a = 0.76 * high, 0.6 * r
    c = zt / math.sqrt((r / a) ** 2 - 1)

    def radius(z: float) -> float:
        return a * math.sqrt(1 + ((z - zt) / c) ** 2)

    pond = [
        (u + (r + 1.4) * math.cos(t), v + (r + 1.4) * math.sin(t))
        for t in (2 * math.pi * k / 36 for k in range(36))
    ]
    _pw_flat(p, pond, shade(PW_COAL_TOWER, 0.78))
    water = [
        (u + (r + 0.9) * math.cos(t), v + (r + 0.9) * math.sin(t))
        for t in (2 * math.pi * k / 36 for k in range(36))
    ]
    _pw_flat(p, water, (58, 72, 76), 0.25)
    _pw_turned(
        p, u, v, [(0.0, r - 0.25), (legs, radius(legs) - 0.25)], (30, 32, 34), gloss=0.0, steps=32
    )
    n = 40
    for k in range(n):
        t = 2 * math.pi * k / n
        if math.cos(t) - math.sin(t) <= -0.2:
            continue
        tone = shade(PW_COAL_TOWER, _tone((math.cos(t), math.sin(t), 0.0)) * 0.92)
        d = 2 * math.pi / n * 1.1
        top = (u + radius(legs) * math.cos(t), v + radius(legs) * math.sin(t), legs)
        for e in (-d, d):
            foot = (u + (r - 0.1) * math.cos(t + e), v + (r - 0.1) * math.sin(t + e), 0.25)
            _pw_rod(p, foot, top, 0.32, tone)
    zs = [legs + (high - legs) * i / 18 for i in range(19)]
    _pw_turned(
        p, u, v, [(z, radius(z)) for z in zs], PW_COAL_TOWER, cap=(40, 42, 44), gloss=0.0, steps=36
    )
    z = legs + 1.3
    while z < high - 0.4:
        _pw_ring(p, u, v, radius(z) + 0.02, z, shade(PW_COAL_TOWER, 0.93), 0.1, 36)
        z += 1.3
    _pw_ring(p, u, v, radius(legs + 0.25) + 0.03, legs + 0.25, shade(PW_COAL_TOWER, 0.7), 0.4, 36)
    for _ in range(26):
        t = rng.uniform(-math.pi * 0.72, math.pi * 0.2)
        n_t = (math.cos(t), math.sin(t), 0.0)
        top_z = high - rng.uniform(0.0, 1.5)
        long = rng.uniform(2.5, high * 0.55)
        tone = shade(PW_COAL_TOWER, _tone(n_t) * rng.uniform(0.78, 0.88))
        steps = 6
        points = [
            (u + (radius(zz) + 0.03) * math.cos(t), v + (radius(zz) + 0.03) * math.sin(t), zz)
            for zz in (top_z - long * i / steps for i in range(steps + 1))
        ]
        _pw_path(p, points, rng.uniform(0.12, 0.3), tone)
    for band, k in ((0.6, 0.62), (1.4, 0.78)):
        zz = high - band / 2
        _pw_ring(p, u, v, radius(zz) + 0.04, zz, shade(PW_COAL_TOWER, k), band, 36)
    rt = radius(high)
    rim = [
        _pw_at(u + rt * math.cos(t), v + rt * math.sin(t), high)
        for t in (2 * math.pi * k / 40 for k in range(40))
    ]
    far = [
        t for t in (2 * math.pi * k / 40 for k in range(41)) if math.cos(t) - math.sin(t) <= 0.05
    ]
    drop = 3.2
    inner = [_pw_at(u + rt * math.cos(t), v + rt * math.sin(t), high) for t in far]
    inner += [
        _pw_at(
            u + radius(high - drop) * math.cos(t),
            v + radius(high - drop) * math.sin(t),
            high - drop,
        )
        for t in reversed(far)
    ]
    shown = _clip(inner, rim)
    if len(shown) >= 3:
        p.polygon(shown, shade(PW_COAL_TOWER, 0.66))
    _pw_ring(p, u, v, rt, high, shade(PW_COAL_TOWER, 1.08), 0.22, 40)
    x, y = _pw_at(u, v, high)
    _pw_plume(
        p, x - 0.3 * M, y + 0.6 * M, rt * 0.62, PW_COAL_STEAM, 0.9, 11.0, 7.0, 8, round(u * 7 + v)
    )


def _pw_coal_chimney(p: Painter, u: float, v: float, r: float, high: float) -> None:
    """A tall round chimney of red brick on a square plinth: its courses showing, stone bands
    up it, step irons and a lightning conductor up its side, an oversailing cap blackened with
    soot and a thin wisp of smoke."""
    base = 4.0
    _pw_box(
        p,
        u - r - 0.5,
        u + r + 0.5,
        v - r - 0.5,
        v + r + 0.5,
        0,
        base,
        PW_COAL_BRICK,
        shade(PW_COAL_BRICK, 0.8),
    )
    _pw_box(
        p, u - r - 0.65, u + r + 0.65, v - r - 0.65, v + r + 0.65, base - 0.4, base, PW_COAL_STONE
    )
    top_r = r * 0.66

    def radius(z: float) -> float:
        return r + (top_r - r) * (z - base) / (high - base)

    _pw_turned(
        p, u, v, [(base, r), (high - 3.5, radius(high - 3.5))], PW_COAL_BRICK, gloss=0.0, steps=20
    )
    _pw_turned(
        p,
        u,
        v,
        [(high - 3.5, radius(high - 3.5)), (high - 1.0, radius(high - 1.0))],
        shade(PW_COAL_BRICK, 0.55),
        gloss=0.0,
        steps=20,
    )
    z = base + 0.8
    while z < high - 3.6:
        _pw_ring(p, u, v, radius(z) + 0.01, z, shade(PW_COAL_BRICK, 0.94), 0.08, 20)
        z += 0.8
    for f in (0.42, 0.7):
        zz = base + (high - base) * f
        for dz in (0.0, 0.35, 0.7):
            _pw_ring(p, u, v, radius(zz + dz) + 0.03, zz + dz, shade(PW_COAL_BRICK, 1.18), 0.3, 20)
    _pw_turned(
        p,
        u,
        v,
        [(high - 1.0, top_r + 0.2), (high - 0.5, top_r + 0.35), (high, top_r + 0.35)],
        (52, 46, 46),
        cap=(22, 22, 24),
        gloss=0.0,
        steps=20,
    )
    t = -math.pi * 0.62
    for zz in [base + 0.5 + 0.6 * i for i in range(int((high - base - 1.5) / 0.6))]:
        rr = radius(zz) + 0.06
        _pw_rod(
            p,
            (u + rr * math.cos(t - 0.08), v + rr * math.sin(t - 0.08), zz),
            (u + rr * math.cos(t + 0.08), v + rr * math.sin(t + 0.08), zz),
            0.08,
            (70, 66, 64),
        )
    tc = -math.pi * 0.2
    _pw_path(
        p,
        [
            (u + (radius(zz) + 0.05) * math.cos(tc), v + (radius(zz) + 0.05) * math.sin(tc), zz)
            for zz in (base, high * 0.5, high - 0.2)
        ],
        0.05,
        (92, 70, 56),
    )
    x, y = _pw_at(u, v, high + 0.3)
    _pw_plume(p, x + 0.3 * M, y, top_r * 0.9, PW_COAL_SMOKE, 0.5, 5.0, 6.0, 4)


def _pw_coal_turbine_hall(p: Painter, rng: random.Random) -> None:
    """The turbine hall: a monumental red-brick hall on a plinth of blue brick, seven bays of
    tall arched windows between pilasters along its lit wall, a stone cornice, a great arched
    window and a pair of doors in its gable end under an oculus, a slate roof with a glazed
    lantern along its ridge, soot run down its walls."""
    u0, u1, v0, v1 = PW_COAL_HALL
    eave, ridge = PW_COAL_EAVE, PW_COAL_RIDGE
    vm = (v0 + v1) / 2
    long, deep = u1 - u0, v1 - v0
    brick, stone = PW_COAL_BRICK, PW_COAL_STONE
    front = Face(AIR_SITE, u0, v0, True)
    end = Face(AIR_SITE, u1, v0, False)
    _pw_face(
        p,
        [
            (u0 - 0.4, vm, ridge),
            (u1 + 0.4, vm, ridge),
            (u1 + 0.4, v1 + 0.5, eave - 0.2),
            (u0 - 0.4, v1 + 0.5, eave - 0.2),
        ],
        PW_COAL_SLATE,
    )
    _pw_face(p, [(u0, v0, 0), (u1, v0, 0), (u1, v0, eave), (u0, v0, eave)], brick)
    _pw_face(p, [(u1, v0, 0), (u1, v1, 0), (u1, v1, eave), (u1, vm, ridge), (u1, v0, eave)], brick)
    _pw_courses(p, front, 0, long, 1.2, eave, brick)
    _pw_courses(p, end, 0, deep, 1.2, eave, brick)
    z = eave + 0.55
    while z < ridge - 0.3:
        half = deep / 2 * (ridge - z) / (ridge - eave)
        _pw_wall_rod(
            p, end, (vm - v0 - half + 0.1, z), (vm - v0 + half - 0.1, z), 0.12, shade(brick, 0.93)
        )
        z += 0.55
    for face, span in ((front, long), (end, deep)):
        _pw_patch(p, face, [(0, 0), (span, 0), (span, 1.2), (0, 1.2)], PW_COAL_BLUE_BRICK)
        _pw_patch(p, face, [(0, 1.1), (span, 1.1), (span, 1.35), (0, 1.35)], stone)
        _pw_patch(p, face, [(0, 10.9), (span, 10.9), (span, 11.25), (0, 11.25)], stone)
    bays = 7
    bay = long / bays
    for k in range(bays):
        sc = (k + 0.5) * bay
        _pw_arched_window(
            p,
            front,
            sc - 1.05,
            sc + 1.05,
            2.3,
            9.2,
            1.0,
            PW_COAL_GLASS,
            PW_COAL_SKY,
            PW_COAL_FRAME,
            stone,
            brick,
        )
        _pw_patch(
            p,
            front,
            [(sc - 0.9, 11.6), (sc + 0.9, 11.6), (sc + 0.9, 12.4), (sc - 0.9, 12.4)],
            shade(brick, 0.82),
        )
    for k in range(bays + 1):
        s = k * bay
        _pw_box(p, u0 + s - 0.42, u0 + s + 0.42, v0 - 0.38, v0, 0.0, eave - 0.3, brick, edge=0.86)
        _pw_box(
            p, u0 + s - 0.46, u0 + s + 0.46, v0 - 0.42, v0, 0.0, 1.3, PW_COAL_BLUE_BRICK, edge=0.86
        )
        _pw_box(p, u0 + s - 0.5, u0 + s + 0.5, v0 - 0.46, v0, 1.15, 1.45, stone, edge=0.9)
        _pw_box(p, u0 + s - 0.5, u0 + s + 0.5, v0 - 0.46, v0, 10.85, 11.3, stone, edge=0.9)
    _pw_box(p, u1 - 0.42, u1 + 0.38, v1 - 0.42, v1 + 0.0, 0.0, eave - 0.3, brick, edge=0.86)
    for s in [0.3 + 0.5 * i for i in range(int(long / 0.5))]:
        _pw_wall_rod(p, front, (s, eave - 0.55), (s, eave - 0.3), 0.18, shade(stone, 0.9), 0.12)
    for s in [0.3 + 0.5 * i for i in range(int(deep / 0.5))]:
        _pw_wall_rod(p, end, (s, eave - 0.55), (s, eave - 0.3), 0.18, shade(stone, 0.9), 0.12)
    sc = deep / 2
    _pw_arched_window(
        p,
        end,
        sc - 2.6,
        sc + 2.6,
        4.8,
        9.6,
        2.2,
        PW_COAL_GLASS,
        PW_COAL_SKY,
        PW_COAL_FRAME,
        stone,
        brick,
        lights=5,
    )
    door = _arched(sc - 1.9, sc + 1.9, 0.0, 2.9, 0.9, 10)
    _pw_patch(p, end, _arched(sc - 2.2, sc + 2.2, 0.0, 2.9, 1.2, 10), stone)
    _pw_patch(p, end, door, (46, 70, 56))
    for s in (sc - 0.95, sc, sc + 0.95):
        _pw_wall_rod(p, end, (s, 0.1), (s, 3.4 if s == sc else 3.1), 0.08, (34, 52, 42))
    _pw_wall_rod(p, end, (sc - 1.9, 1.5), (sc + 1.9, 1.5), 0.08, (34, 52, 42))
    oculus = [
        (sc + 0.8 * math.cos(t), 14.6 + 0.8 * math.sin(t))
        for t in (2 * math.pi * k / 16 for k in range(16))
    ]
    _pw_patch(
        p,
        end,
        [
            (sc + 1.1 * math.cos(t), 14.6 + 1.1 * math.sin(t))
            for t in (2 * math.pi * k / 16 for k in range(16))
        ],
        stone,
    )
    _pw_patch(p, end, oculus, shade(PW_COAL_GLASS, 1.2))
    _pw_wall_rod(p, end, (sc - 0.8, 14.6), (sc + 0.8, 14.6), 0.08, PW_COAL_FRAME)
    _pw_wall_rod(p, end, (sc, 13.8), (sc, 15.4), 0.08, PW_COAL_FRAME)
    for k in range(bays):
        s = (k + 0.5) * bay + rng.uniform(-0.6, 0.6)
        _pw_soot(p, front, s, eave - 0.6, rng.uniform(0.5, 1.0), rng.uniform(2.0, 4.5))
        _pw_soot(p, front, (k + 0.5) * bay, 2.0, 1.6, 0.8, 0.1)
    _pw_soot(p, end, deep * 0.3, eave - 0.6, 0.8, 3.5)
    _pw_soot(p, end, deep * 0.75, eave - 0.6, 0.6, 2.5)
    _pw_face(
        p,
        [
            (u0 - 0.4, v0 - 0.45, eave + 0.05),
            (u1 + 0.4, v0 - 0.45, eave + 0.05),
            (u1 + 0.4, vm, ridge),
            (u0 - 0.4, vm, ridge),
        ],
        PW_COAL_SLATE,
    )
    slope = [(u0 - 0.4, v0 - 0.45, eave + 0.05), (u0 - 0.4, vm, ridge)]
    for f in [0.08 * i for i in range(1, 13)]:
        vv = slope[0][1] + (slope[1][1] - slope[0][1]) * f
        zz = slope[0][2] + (slope[1][2] - slope[0][2]) * f
        _pw_rod(p, (u0 - 0.4, vv, zz), (u1 + 0.4, vv, zz), 0.08, shade(PW_COAL_SLATE, 0.86))
    _pw_rod(
        p,
        (u0 - 0.4, v0 - 0.45, eave + 0.05),
        (u1 + 0.4, v0 - 0.45, eave + 0.05),
        0.24,
        (58, 56, 56),
    )
    for vv, zz in ((v0 - 0.45, eave + 0.05), (v1 + 0.5, eave - 0.2)):
        _pw_rod(p, (u1 + 0.42, vv, zz), (u1 + 0.42, vm, ridge + 0.05), 0.32, shade(stone, 0.86))
    _pw_box(p, u0 + 0.6, u0 + 1.4, v0 - 0.4, v0, 0.0, eave, (70, 72, 74), edge=0.8)
    lu0, lu1 = u0 + 2.0, u1 - 2.0
    lv0, lv1 = vm - 1.5, vm + 1.5
    low = ridge - 1.5 * (ridge - eave) / (vm - v0)
    top = ridge + 1.3
    _pw_face(
        p,
        [(lu0, lv0, low), (lu1, lv0, low), (lu1, lv0, top), (lu0, lv0, top)],
        (152, 172, 184),
        0.3,
    )
    _pw_face(
        p,
        [(lu1, lv0, low), (lu1, vm, ridge), (lu1, lv1, low), (lu1, lv1, top), (lu1, lv0, top)],
        (124, 140, 150),
    )
    s = lu0 + 0.7
    while s < lu1:
        _pw_rod(p, (s, lv0 - 0.01, low), (s, lv0 - 0.01, top), 0.09, (70, 76, 80))
        s += 0.75
    _pw_rod(
        p,
        (lu0, lv0 - 0.01, (low + top) / 2),
        (lu1, lv0 - 0.01, (low + top) / 2),
        0.07,
        (70, 76, 80),
    )
    _pw_face(
        p,
        [
            (lu0 - 0.3, lv0 - 0.35, top),
            (lu1 + 0.3, lv0 - 0.35, top),
            (lu1 + 0.3, vm, top + 0.9),
            (lu0 - 0.3, vm, top + 0.9),
        ],
        shade(PW_COAL_SLATE, 1.1),
    )
    _pw_face(
        p,
        [(lu1 + 0.3, lv0 - 0.35, top), (lu1 + 0.3, vm, top + 0.9), (lu1 + 0.3, lv1 + 0.35, top)],
        shade(PW_COAL_SLATE, 0.95),
    )
    for uu in (u0 + 4.0, u0 + 13.0, u0 + 22.0):
        _pw_turned(
            p,
            uu,
            v1 - 1.4,
            [(eave + 0.6, 0.45), (eave + 1.6, 0.45), (eave + 1.9, 0.65), (eave + 2.1, 0.2)],
            (96, 98, 100),
            gloss=0.1,
            steps=10,
        )


def _pw_coal_boiler_house(p: Painter) -> None:
    """The boiler house behind the turbine hall, taller still: red brick ruled by stone bands,
    tall windows in pairs, a parapet, the corrugated bunker bay on its roof where the conveyor
    comes in, safety valves letting off steam and rainwater pipes down its end."""
    u0, u1, v0, v1 = PW_COAL_BOILER
    top = PW_COAL_BOILER_TOP
    brick, stone = PW_COAL_BRICK, PW_COAL_STONE
    front = Face(AIR_SITE, u0, v0, True)
    end = Face(AIR_SITE, u1, v0, False)
    _pw_box(p, u0, u1, v0, v1, 0, top, shade(brick, 0.96), (70, 68, 70))
    _pw_courses(p, front, 0, u1 - u0, 1.0, top, brick)
    _pw_courses(p, end, 0, v1 - v0, 1.0, top, brick)
    for face, span in ((front, u1 - u0), (end, v1 - v0)):
        for zz in (8.0, 15.0, 20.2):
            _pw_patch(p, face, [(0, zz), (span, zz), (span, zz + 0.35), (0, zz + 0.35)], stone)
    for k in range(6):
        s = 1.5 + k * 3.0
        for zz0, zz1 in ((15.8, 19.4), (20.9, 22.2)):
            for ds in (0.0, 0.85):
                _pw_patch(
                    p,
                    front,
                    [(s + ds, zz0), (s + ds + 0.6, zz0), (s + ds + 0.6, zz1), (s + ds, zz1)],
                    shade(PW_COAL_GLASS, 1.1),
                )
        _pw_soot(p, front, s + 0.7, top - 0.4, 0.9, 3.2)
    for s in (1.6, 4.4, 7.2):
        _pw_patch(p, end, [(s - 0.4, 0.5), (s + 1.4, 0.5), (s + 1.4, 22.5), (s - 0.4, 22.5)], stone)
        _pw_patch(
            p,
            end,
            [(s - 0.2, 0.9), (s + 1.2, 0.9), (s + 1.2, 22.2), (s - 0.2, 22.2)],
            PW_COAL_GLASS,
        )
        for zz in [1.5 + 0.9 * i for i in range(24)]:
            _pw_wall_rod(p, end, (s - 0.2, zz), (s + 1.2, zz), 0.07, shade(PW_COAL_FRAME, 0.85))
        _pw_wall_rod(p, end, (s + 0.5, 0.9), (s + 0.5, 22.2), 0.07, shade(PW_COAL_FRAME, 0.85))
        _pw_soot(p, end, s + 0.5, top - 0.3, 1.0, 4.0, 0.12)
    _pw_box(
        p,
        u0 - 0.2,
        u1 + 0.2,
        v0 - 0.2,
        v1 + 0.2,
        top - 0.1,
        top + 0.9,
        brick,
        (78, 74, 74),
        edge=0.84,
    )
    _pw_box(p, u0 - 0.3, u1 + 0.3, v0 - 0.3, v1 + 0.3, top + 0.9, top + 1.15, stone, edge=0.86)
    _pw_box(
        p,
        u0 + 0.2,
        u0 + 12.0,
        v0 + 1.5,
        v1 - 1.2,
        top + 1.15,
        top + 5.0,
        PW_COAL_CLADDING,
        (88, 90, 94),
        edge=0.8,
    )
    bay_front = Face(AIR_SITE, u0 + 0.2, v0 + 1.5, True)
    bay_end = Face(AIR_SITE, u0 + 12.0, v0 + 1.5, False)
    for s in [0.4 * i for i in range(1, 30)]:
        _pw_wall_rod(
            p, bay_front, (s, top + 1.2), (s, top + 4.95), 0.08, shade(PW_COAL_CLADDING, 0.85)
        )
    for s in [0.4 * i for i in range(1, 18)]:
        _pw_wall_rod(
            p, bay_end, (s, top + 1.2), (s, top + 4.95), 0.08, shade(PW_COAL_CLADDING, 0.85)
        )
    for s in (2.0, 5.0, 8.0):
        _pw_patch(
            p,
            bay_front,
            [(s, top + 3.0), (s + 1.4, top + 3.0), (s + 1.4, top + 4.0), (s, top + 4.0)],
            shade(PW_COAL_GLASS, 1.2),
        )
    for zz in (top + 2.2,):
        _pw_patch(
            p, bay_front, [(0, zz), (11.8, zz), (11.8, zz + 0.3), (0, zz + 0.3)], PW_COAL_RUST
        )
    for uu, vv in ((u0 + 15.0, v0 + 3.0), (u0 + 16.2, v0 + 3.0)):
        _pw_pipe(p, (uu, vv, top + 1.1), (uu, vv, top + 4.0), 0.22, (88, 90, 92), 0.2, 8)
    x, y = _pw_at(u0 + 15.6, v0 + 3.0, top + 4.2)
    _pw_plume(p, x, y, 0.5, PW_COAL_STEAM, 0.8, 3.0, 2.5, 3)
    _pw_box(
        p,
        u1 - 4.0,
        u1 - 1.0,
        v1 - 4.0,
        v1 - 1.0,
        top + 1.15,
        top + 3.2,
        shade(brick, 0.9),
        (70, 68, 70),
    )
    for s in (0.25, 9.75):
        _pw_wall_rod(p, end, (s, 0.0), (s, top), 0.16, (58, 58, 60), 0.15)


def _pw_coal_conveyor(p: Painter) -> None:
    """The coal conveyor: a gallery clad in corrugated iron with a strip of windows, climbing
    from the hopper house over the siding on lattice trestles, over the corner of the turbine
    hall and into the bunker bay on the boiler house roof."""
    start, end = PW_COAL_GALLERY
    (ua, va, za), (ub, vb, zb) = start, end
    flat = math.hypot(ub - ua, vb - va)
    wu, wv = (vb - va) / flat * 1.2, -(ub - ua) / flat * 1.2
    h = 2.4

    def on(t: float, s: float, z: float) -> P3:
        return (ua + (ub - ua) * t + wu * s, va + (vb - va) * t + wv * s, za + (zb - za) * t + z)

    iron = PW_COAL_IRON
    for t in (0.18, 0.4):
        for s in (-0.9, 0.9):
            top = on(t, s, 0.0)
            spread = 0.05
            _pw_rod(p, (top[0], top[1] - top[2] * spread, 0.0), top, 0.2, iron)
            _pw_rod(p, (top[0], top[1] + top[2] * spread, 0.0), top, 0.2, shade(iron, 0.85))
            for f in (0.25, 0.5, 0.75):
                _pw_rod(
                    p,
                    (top[0], top[1] - top[2] * spread * (1 - f), top[2] * f),
                    (top[0], top[1] + top[2] * spread * (1 - f + 0.25), top[2] * (f + 0.25)),
                    0.07,
                    iron,
                )
        _pw_rod(p, on(t, -1.0, 0.0), on(t, 1.0, 0.0), 0.18, iron)
        _pw_rod(p, on(t, -0.9, -on(t, 0, 0)[2] * 0.5), on(t, 0.9, -on(t, 0, 0)[2] * 0.5), 0.1, iron)
    side = [on(0, 1, 0), on(1, 1, 0), on(1, 1, h), on(0, 1, h)]
    _pw_face(p, side, PW_COAL_CLADDING, edge=0.8)
    _pw_face(p, [on(0, -1, h), on(1, -1, h), on(1, 1, h), on(0, 1, h)], (92, 94, 98), edge=0.8)
    tone = _air_lit(PW_COAL_CLADDING, (wu / 1.2, wv / 1.2, 0.0))
    k = 0
    while k * 0.45 < flat:
        t = k * 0.45 / flat
        _pw_rod(p, on(t, 1.01, 0.05), on(t, 1.01, h - 0.05), 0.07, shade(tone, 0.85))
        k += 1
    for t0 in [0.06 + 0.1 * i for i in range(9)]:
        t1 = t0 + 0.05
        _pw_face(
            p,
            [on(t0, 1.02, 1.2), on(t1, 1.02, 1.2), on(t1, 1.02, 1.9), on(t0, 1.02, 1.9)],
            shade(PW_COAL_GLASS, 1.2),
            0.3,
        )
    _pw_rod(p, on(0, 1.02, 0.1), on(1, 1.02, 0.1), 0.14, PW_COAL_RUST)
    _pw_rod(p, on(0, 1.02, h - 0.1), on(1, 1.02, h - 0.1), 0.1, shade(tone, 0.7))
    for t in (0.3, 0.6, 0.85):
        p.glaze(
            [
                _pw_at(*on(t, 1.02, h)),
                _pw_at(*on(t + 0.06, 1.02, h)),
                _pw_at(*on(t + 0.05, 1.02, h - 1.6)),
                _pw_at(*on(t + 0.01, 1.02, h - 1.6)),
            ],
            (96, 56, 36),
            0.25,
        )


def _pw_coal_hopper_house(p: Painter) -> None:
    """The hopper house straddling the siding where wagons drop their coal: brick under a slate
    roof, an arched way through its end for the wagons and the conveyor rising from its back."""
    u0, u1, v0, v1 = 11.0, 18.5, -7.0, -0.8
    zt, rid = 5.0, 7.2
    vm = (v0 + v1) / 2
    brick = shade(PW_COAL_BRICK, 1.02)
    _pw_face(p, [(u0, v0, 0), (u1, v0, 0), (u1, v0, zt), (u0, v0, zt)], brick)
    _pw_face(p, [(u1, v0, 0), (u1, v1, 0), (u1, v1, zt), (u1, vm, rid), (u1, v0, zt)], brick)
    front = Face(AIR_SITE, u0, v0, True)
    end = Face(AIR_SITE, u1, v0, False)
    _pw_courses(p, front, 0, u1 - u0, 0.6, zt, brick)
    _pw_courses(p, end, 0, v1 - v0, 0.6, zt, brick)
    sc = vm - v0 + 0.2
    _pw_patch(p, end, _arched(sc - 2.0, sc + 2.0, 0.0, 3.2, 1.1, 10), PW_COAL_STONE)
    _pw_patch(p, end, _arched(sc - 1.7, sc + 1.7, 0.0, 3.2, 0.9, 10), (30, 28, 30))
    for s in (1.4, 4.4):
        _pw_patch(p, front, _arched(s, s + 1.4, 1.6, 3.6, 0.7, 8), PW_COAL_STONE)
        _pw_patch(p, front, _arched(s + 0.15, s + 1.25, 1.75, 3.6, 0.55, 8), PW_COAL_GLASS)
    _pw_face(
        p,
        [
            (u0 - 0.3, v0 - 0.35, zt),
            (u1 + 0.3, v0 - 0.35, zt),
            (u1 + 0.3, vm, rid),
            (u0 - 0.3, vm, rid),
        ],
        PW_COAL_SLATE,
    )
    _pw_rod(p, (u1 + 0.32, v0 - 0.35, zt), (u1 + 0.32, vm, rid), 0.24, PW_COAL_STONE)
    _pw_rod(p, (u1 + 0.32, vm, rid), (u1 + 0.32, v1 + 0.35, zt), 0.24, PW_COAL_STONE)
    _pw_soot(p, end, sc, 4.6, 2.0, 2.0, 0.14)


def _pw_coal_wagon(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """An open coal wagon 7 m long standing on the siding at (u, v), its planks weathered black,
    heaped with coal."""
    body = (66, 62, 58)
    _pw_box(p, u - 3.3, u + 3.3, v - 1.0, v + 1.0, 0.55, 0.95, (34, 34, 36))
    _pw_wheels(p, True, (u - 2.0, u + 2.0), v - 0.75, 0.46)
    _pw_box(p, u - 3.5, u + 3.5, v - 1.3, v + 1.3, 0.95, 2.5, body, edge=0.78)
    side = Face(AIR_SITE, u - 3.5, v - 1.3, True)
    for s in (0.1, 2.3, 4.7, 6.9):
        _pw_wall_rod(p, side, (s, 1.0), (s, 2.45), 0.16, shade(body, 0.72))
    for zz in (1.45, 1.95):
        _pw_wall_rod(p, side, (0.1, zz), (6.9, zz), 0.05, shade(body, 0.82))
    _pw_wall_rod(p, side, (2.3, 1.0), (4.7, 2.45), 0.1, shade(body, 0.72))
    _pw_patch(p, side, [(3.2, 1.6), (3.8, 1.6), (3.8, 2.1), (3.2, 2.1)], (220, 214, 200))
    _pw_heap_ridge(p, (u - 3.0, v), (u + 3.0, v), 1.15, 0.9 + rng.uniform(0, 0.3), 2.5, PW_COAL)
    for _ in range(14):
        _pw_speck(
            p, u + rng.uniform(-2.8, 2.8), v + rng.uniform(-0.6, 0.6), 2.95, 0.09, (110, 112, 122)
        )
    _pw_box(p, u + 3.5, u + 3.8, v - 0.9, v - 0.5, 0.75, 1.1, (40, 40, 42))
    _pw_box(p, u + 3.5, u + 3.8, v + 0.5, v + 0.9, 0.75, 1.1, (40, 40, 42))


def _pw_coal_yard(p: Painter, rng: random.Random) -> None:
    """The coal stockpile: heaps of coal run together into a long ridge, glinting, beside the
    rails of the grab crane."""
    for uu in (0.6, 12.4):
        _pw_line(p, (uu - 0.5, -1.5), (uu - 0.5, 21.0), 0.1, 0.14, (150, 152, 156))
        _pw_line(p, (uu + 0.5, -1.5), (uu + 0.5, 21.0), 0.1, 0.14, (150, 152, 156))
    heaps = [
        (5.5, 1.5, 4.0, 3.6),
        (8.5, 4.0, 3.8, 3.2),
        (4.6, 5.5, 4.6, 4.8),
        (8.0, 9.0, 4.2, 4.2),
        (4.2, 11.5, 4.4, 5.4),
        (7.8, 14.5, 4.4, 4.6),
        (4.0, 17.0, 4.0, 4.4),
        (7.6, 19.0, 3.4, 3.2),
    ]
    for u, v, r, h in sorted(heaps, key=lambda q: q[0] - q[1]):
        if _pw_inside(u - r * 0.8, v, 0.5):
            _pw_heap(p, u, v, r, h, PW_COAL)
    for _ in range(200):
        u, v = rng.uniform(1.5, 10.5), rng.uniform(-1, 20)
        if _pw_inside(u, v, 1.0):
            _pw_speck(
                p,
                u,
                v,
                rng.uniform(0.3, 3.6),
                rng.uniform(0.06, 0.12),
                rng.choice(((78, 80, 88), (58, 60, 66), (100, 102, 112))),
            )


def _pw_coal_crane(p: Painter, rng: random.Random) -> None:
    """The travelling grab crane spanning the stockpile: two legs braced in lattice running on
    bogies along their rails, a bridge of two lattice girders with its trolley on top, the
    driver's cab hung under it, and the grab hanging open over the heap, dropping coal."""
    vc = PW_COAL_CRANE_V
    iron, rust = PW_COAL_IRON, PW_COAL_RUST
    zb = 10.5
    ua, ub = -0.2, 15.0
    legs = (0.6, 12.4)
    for uu in legs:
        _pw_box(p, uu - 0.5, uu + 0.5, vc - 2.9, vc - 1.9, 0.0, 0.9, (40, 40, 42))
        _pw_box(p, uu - 0.5, uu + 0.5, vc + 1.9, vc + 2.9, 0.0, 0.9, (40, 40, 42))
        _pw_box(p, uu - 0.3, uu + 0.3, vc - 2.9, vc + 2.9, 0.9, 1.4, rust)
    for uu in legs:
        _pw_rod(p, (uu, vc + 2.4, 1.4), (uu, vc + 0.5, zb), 0.42, shade(iron, 0.85))
    _pw_lattice(
        p,
        (ua, vc + 0.8, zb),
        (ub, vc + 0.8, zb),
        (ua, vc + 0.8, zb + 1.5),
        (ub, vc + 0.8, zb + 1.5),
        10,
        0.18,
        shade(iron, 0.8),
    )
    for k in range(11):
        uu = ua + (ub - ua) * k / 10
        _pw_rod(p, (uu, vc - 0.8, zb + 1.5), (uu, vc + 0.8, zb + 1.5), 0.12, iron)
    tu = 5.8
    _pw_box(p, tu - 1.2, tu + 1.2, vc - 1.1, vc + 1.1, zb + 1.5, zb + 2.9, (76, 78, 80), edge=0.78)
    _pw_box(p, tu - 0.9, tu + 0.2, vc - 0.7, vc + 0.7, zb + 2.9, zb + 3.6, rust, edge=0.8)
    _pw_turned(
        p, tu + 0.6, vc, [(zb + 2.9, 0.5), (zb + 3.4, 0.5)], (70, 72, 74), gloss=0.1, steps=10
    )
    for uu in legs:
        _pw_rod(p, (uu, vc - 2.4, 1.4), (uu, vc - 0.5, zb), 0.46, iron)
        for f in (0.3, 0.55, 0.78):
            za = 1.4 + (zb - 1.4) * f
            vv = 2.4 - 1.9 * f
            _pw_rod(p, (uu, vc - vv, za), (uu, vc + vv, za), 0.14, iron)
        _pw_rod(p, (uu, vc - 2.0, 2.6), (uu, vc + 1.6, 5.6), 0.1, iron)
        _pw_rod(p, (uu, vc + 1.6, 5.6), (uu, vc - 1.2, 8.4), 0.1, iron)
        _pw_rod(p, (uu, vc - 1.5, 4.0), (uu, vc - 1.5, 6.0), 0.36, rust)
    _pw_lattice(
        p,
        (ua, vc - 0.8, zb),
        (ub, vc - 0.8, zb),
        (ua, vc - 0.8, zb + 1.5),
        (ub, vc - 0.8, zb + 1.5),
        10,
        0.2,
        iron,
    )
    _pw_rod(p, (ua, vc - 0.85, zb + 0.75), (ub, vc - 0.85, zb + 0.75), 0.06, rust)
    _pw_face(
        p,
        [
            (ub, vc - 0.8, zb),
            (ub, vc + 0.8, zb),
            (ub, vc + 0.8, zb + 1.5),
            (ub, vc - 0.8, zb + 1.5),
        ],
        iron,
        edge=0.8,
    )
    cu0, cu1 = 12.8, 15.0
    _pw_box(
        p, cu0, cu1, vc - 1.1, vc + 1.1, zb - 2.6, zb, (196, 186, 160), (120, 112, 100), edge=0.8
    )
    _pw_face(
        p,
        [
            (cu0 + 0.2, vc - 1.11, zb - 1.6),
            (cu1 - 0.2, vc - 1.11, zb - 1.6),
            (cu1 - 0.2, vc - 1.11, zb - 0.35),
            (cu0 + 0.2, vc - 1.11, zb - 0.35),
        ],
        (62, 78, 92),
        0.4,
    )
    _pw_face(
        p,
        [
            (cu1 + 0.01, vc - 0.9, zb - 1.6),
            (cu1 + 0.01, vc + 0.9, zb - 1.6),
            (cu1 + 0.01, vc + 0.9, zb - 0.35),
            (cu1 + 0.01, vc - 0.9, zb - 0.35),
        ],
        (62, 78, 92),
        0.4,
    )
    gz = 6.6
    for dv in (-0.35, 0.35):
        _pw_rod(
            p, (tu - 0.25, vc + dv, zb + 1.5), (tu - 0.25, vc + dv, gz + 1.2), 0.05, (40, 40, 40)
        )
    _pw_box(p, tu - 0.7, tu + 0.2, vc - 0.5, vc + 0.5, gz + 0.9, gz + 1.4, (72, 74, 76), edge=0.8)
    for side in (-1, 1):
        shell = [
            (tu - 0.25 + side * 0.3, vc - 0.7, gz + 0.9),
            (tu - 0.25 + side * 1.5, vc - 0.7, gz - 0.2),
            (tu - 0.25 + side * 1.1, vc - 0.7, gz - 1.0),
            (tu - 0.25 + side * 0.35, vc - 0.7, gz - 0.5),
        ]
        _pw_face(p, shell, (84, 82, 78), edge=0.75)
        _pw_rod(p, shell[1], shell[2], 0.1, rust)
    for _ in range(18):
        zz = rng.uniform(4.3, gz - 0.6)
        x, y = _pw_at(tu - 0.25 + rng.uniform(-0.6, 0.6), vc - 0.6 + rng.uniform(-0.5, 0.5), zz)
        r = rng.uniform(0.08, 0.16) * M
        p.blob(x - r, y - r, x + r, y + r, PW_COAL)


def _pw_gantry(
    p: Painter, v: float, ua: float, ub: float, high: float, steel: RGB, porcelain: RGB
) -> list[P3]:
    """A switchyard gantry across u at `v`: two square lattice columns from `ua` to `ub` and a
    lattice beam between their tops, three insulator strings hanging from it; their ends."""
    back = shade(steel, 0.75)
    for uu in (ua, ub):
        _pw_lattice(
            p,
            (uu - 0.5, v + 0.5, 0),
            (uu - 0.5, v + 0.5, high),
            (uu + 0.5, v + 0.5, 0),
            (uu + 0.5, v + 0.5, high),
            8,
            0.12,
            back,
        )
    _pw_lattice(
        p,
        (ua, v + 0.5, high - 1.0),
        (ub, v + 0.5, high - 1.0),
        (ua, v + 0.5, high),
        (ub, v + 0.5, high),
        7,
        0.1,
        back,
    )
    for uu in (ua, ub):
        _pw_lattice(
            p,
            (uu - 0.5, v - 0.5, 0),
            (uu - 0.5, v - 0.5, high),
            (uu + 0.5, v - 0.5, 0),
            (uu + 0.5, v - 0.5, high),
            8,
            0.14,
            steel,
        )
        _pw_lattice(
            p,
            (uu + 0.5, v - 0.5, 0),
            (uu + 0.5, v - 0.5, high),
            (uu + 0.5, v + 0.5, 0),
            (uu + 0.5, v + 0.5, high),
            8,
            0.12,
            shade(steel, 0.85),
        )
        _pw_box(p, uu - 0.7, uu + 0.7, v - 0.7, v + 0.7, 0.0, 0.4, (170, 166, 158))
    _pw_lattice(
        p,
        (ua, v - 0.5, high - 1.0),
        (ub, v - 0.5, high - 1.0),
        (ua, v - 0.5, high),
        (ub, v - 0.5, high),
        7,
        0.12,
        steel,
    )
    hangs = []
    for k in range(3):
        uu = ua + (ub - ua) * (k + 1) / 4
        hangs.append(_pw_insulator(p, (uu, v, high - 1.0), 1.6, porcelain))
    return hangs


def _pw_breaker(p: Painter, u: float, v: float, porcelain: RGB) -> P3:
    """An oil circuit breaker: a grey tank on a frame with a porcelain bushing; its top."""
    _pw_box(p, u - 0.3, u + 0.3, v - 0.3, v + 0.3, 0.0, 1.4, (150, 150, 146))
    _pw_turned(p, u, v, [(1.4, 0.5), (3.2, 0.5), (3.5, 0.32)], (124, 130, 126), gloss=0.2, steps=12)
    return _pw_post_insulator(p, (u, v, 3.5), 1.2, porcelain)


def _pw_coal_workshop(p: Painter) -> None:
    """The works' fitting shop and stores in the yard behind: two storeys of brick under a slate
    roof with its gable to the yard, arched windows, a door, and an iron water tank on a brick
    stand beside it."""
    u0, u1, v0, v1 = 37.5, 43.0, 30.5, 37.0
    eave, ridge = 6.4, 9.0
    um = (u0 + u1) / 2
    brick = shade(PW_COAL_BRICK, 1.04)
    _pw_face(
        p,
        [
            (um, v0 - 0.3, ridge),
            (um, v1 + 0.3, ridge),
            (u1 + 0.35, v1 + 0.3, eave - 0.1),
            (u1 + 0.35, v0 - 0.3, eave - 0.1),
        ],
        PW_COAL_SLATE,
    )
    _pw_face(p, [(u0, v0, 0), (u1, v0, 0), (u1, v0, eave), (um, v0, ridge), (u0, v0, eave)], brick)
    _pw_face(p, [(u1, v0, 0), (u1, v1, 0), (u1, v1, eave), (u1, v0, eave)], brick)
    gable = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    _pw_courses(p, gable, 0, u1 - u0, 0.5, eave, brick)
    _pw_courses(p, side, 0, v1 - v0, 0.5, eave, brick)
    for s in (1.0, 3.4):
        for z0 in (1.2, 4.0):
            _pw_patch(p, gable, _arched(s, s + 1.1, z0, z0 + 1.3, 0.4, 8), PW_COAL_STONE)
            _pw_patch(
                p, gable, _arched(s + 0.12, s + 0.98, z0 + 0.1, z0 + 1.3, 0.3, 8), PW_COAL_GLASS
            )
    for s in (1.0, 3.2, 5.4):
        _pw_patch(p, side, [(s, 4.0), (s + 1.0, 4.0), (s + 1.0, 5.4), (s, 5.4)], PW_COAL_GLASS)
    _pw_patch(p, side, [(1.2, 0), (2.6, 0), (2.6, 2.6), (1.2, 2.6)], (46, 70, 56))
    _pw_patch(p, side, [(4.0, 1.4), (5.2, 1.4), (5.2, 2.7), (4.0, 2.7)], PW_COAL_GLASS)
    _pw_face(
        p,
        [
            (u0 - 0.35, v0 - 0.3, eave - 0.1),
            (um, v0 - 0.3, ridge),
            (um, v1 + 0.3, ridge),
            (u0 - 0.35, v1 + 0.3, eave - 0.1),
        ],
        shade(PW_COAL_SLATE, 1.08),
    )
    _pw_rod(
        p, (u0 - 0.35, v0 - 0.32, eave - 0.1), (um, v0 - 0.32, ridge + 0.05), 0.22, PW_COAL_STONE
    )
    _pw_rod(
        p, (um, v0 - 0.32, ridge + 0.05), (u1 + 0.35, v0 - 0.32, eave - 0.1), 0.22, PW_COAL_STONE
    )
    _pw_box(
        p,
        um + 0.6,
        um + 1.4,
        v1 - 2.0,
        v1 - 1.2,
        ridge - 1.0,
        ridge + 1.4,
        brick,
        shade(brick, 0.6),
    )
    tu0, tu1, tv0, tv1 = 31.5, 35.0, 37.5, 41.0
    _pw_box(p, tu0 + 0.3, tu1 - 0.3, tv0 + 0.3, tv1 - 0.3, 0.0, 5.0, brick, edge=0.84)
    _pw_box(p, tu0, tu1, tv0, tv1, 5.0, 8.0, (88, 60, 50), (40, 50, 56), edge=0.8)
    tank = Face(AIR_SITE, tu0, tv0, True)
    for s in (0.9, 1.75, 2.6):
        _pw_wall_rod(p, tank, (s, 5.05), (s, 7.95), 0.1, (66, 44, 38))
    _pw_wall_rod(p, tank, (0.05, 6.5), (3.45, 6.5), 0.1, (66, 44, 38))
    _pw_rod(p, (tu1 - 0.2, tv0 - 0.05, 0.0), (tu1 - 0.2, tv0 - 0.05, 8.6), 0.08, (60, 60, 60))
    for zz in [0.5 + 0.45 * i for i in range(18)]:
        _pw_rod(p, (tu1 - 0.45, tv0 - 0.05, zz), (tu1 + 0.05, tv0 - 0.05, zz), 0.05, (60, 60, 60))


def _pw_coal_switchyard(p: Painter) -> list[P3]:
    """The switchyard on its gravel: two transformers beside the turbine hall fed by cables from
    its end, a gantry hung with insulator strings, circuit breakers and isolators on porcelain
    posts, tubular busbars, and a second, taller gantry where the outgoing lines leave; their
    ends on it."""
    steel = PW_COAL_STEEL
    grey = (112, 118, 112)
    porcelain = (178, 112, 74)
    wire = (58, 58, 60)
    end = PW_COAL_HALL[1]
    tops = []
    for vv in (8.0, 13.0):
        for k in range(3):
            _pw_rod(
                p,
                (end, vv - 1.2 + 0.8 * k, 6.4),
                (end + 0.6, vv - 1.2 + 0.8 * k, 6.4),
                0.2,
                (60, 58, 56),
            )
        tops += _pw_transformer(p, 46.3, vv, 3.0, 3.4, 3.8, grey)
        for k in range(3):
            _pw_wire(p, (end + 0.6, vv - 1.2 + 0.8 * k, 6.4), tops[-3 + k], 0.25, wire)
    g1 = _pw_gantry(p, 17.5, 44.8, 51.2, 10.0, steel, porcelain)
    for k in range(3):
        _pw_wire(p, tops[k], g1[k], 0.3, wire)
        _pw_wire(p, tops[3 + k], g1[k], 0.2, wire)
    bus = []
    for k in range(3):
        uu = 46.4 + 1.6 * k
        bus.append(_pw_breaker(p, uu, 20.8, porcelain))
        for vv in (24.0, 27.0):
            _pw_box(p, uu - 0.3, uu + 0.3, vv - 0.3, vv + 0.3, 0.0, 0.8, (150, 150, 146))
            _pw_post_insulator(p, (uu, vv, 0.8), 2.6, porcelain)
        _pw_rod(p, (uu, 24.0, 3.4), (uu, 27.0, 3.4), 0.16, (204, 204, 200))
        _pw_wire(p, g1[k], bus[-1], 0.3, wire)
        _pw_wire(p, bus[-1], (uu, 24.0, 3.4), 0.2, wire)
    for vv in (24.0, 27.0):
        _pw_rod(p, (46.4, vv, 3.4), (49.6, vv, 3.4), 0.12, (204, 204, 200))
    g2 = _pw_gantry(p, 31.0, 44.6, 50.6, 11.5, steel, porcelain)
    for k in range(3):
        _pw_wire(p, (46.4 + 1.6 * k, 27.0, 3.4), g2[k], 0.4, wire)
    return g2


def _pw_coal_fences(p: Painter) -> None:
    """The palisade between the switchyard and the works, and the wire fence round its far
    sides along the rim of the cell."""
    green = (78, 96, 86)
    _pw_palisade(p, (44.0, 16.0), (44.0, 40.5), 2.0, green)
    _pw_palisade(p, (44.0, 40.5), (46.0, 40.5), 2.0, green)
    k = 0.92
    corners = [(22.5 + (u - 22.5) * k, 22.5 + (v - 22.5) * k) for u, v in _air_hexagon()]
    front, right = corners[3], corners[2]
    _pw_mesh_fence(
        p,
        (front[0] + (right[0] - front[0]) * 0.13, front[1] + (right[1] - front[1]) * 0.13),
        right,
        2.0,
        (150, 156, 156),
    )
    back = corners[1]
    _pw_mesh_fence(
        p,
        right,
        (right[0] + (back[0] - right[0]) * 0.4, right[1] + (back[1] - right[1]) * 0.4),
        2.0,
        (150, 156, 156),
    )


def power_plant() -> Sprite:
    """A coal power station filling its cell: a monumental red-brick turbine hall with tall
    arched windows between pilasters, a towering boiler house behind it with the coal bunkers on
    its roof, three brick chimneys of different heights smoking behind, two weathered concrete
    cooling towers letting off a light plume of steam, a stockpile of coal worked by a
    travelling grab crane, open wagons of coal on a siding through the hopper house, a conveyor
    gallery climbing on trestles to the bunkers, and a switchyard of transformers, insulators and
    lattice gantries behind a palisade, its lines going off on a pylon."""
    rng = random.Random(1882)
    p = Painter(72, 112, (36, 82))
    outline = _pw_coal_ground(p, rng)
    u0, u1, v0, v1 = PW_COAL_HALL
    b0, b1, c0, c1 = PW_COAL_BOILER
    solids = [
        _pw_cube(u0, u1, v0, v1, 0, PW_COAL_RIDGE),
        _pw_cube(b0, b1, c0, c1, 0, PW_COAL_BOILER_TOP + 5),
        _pw_cube(0.2, 15.0, PW_COAL_CRANE_V - 1, PW_COAL_CRANE_V + 1, 9, 12),
        _pw_cube(11.0, 18.5, -7.0, -0.8, 0, 7),
        _pw_cube(44.5, 47.5, 6, 14, 0, 5),
    ]
    for u, v, r, h in PW_COAL_TOWERS:
        solids.append(_pw_round_solid(u, v, [(0, r), (h * 0.76, r * 0.6), (h, r * 0.66)]))
    for u, v, r, h in PW_COAL_CHIMNEYS:
        solids.append(_pw_round_solid(u, v, [(0, r + 0.5), (h, r * 0.7)]))
    _pw_shadows(p, outline, solids)
    _pw_rails(p, (2.0, PW_COAL_SIDING_V), (46.0, PW_COAL_SIDING_V))
    for k, (u, v, h, slim) in enumerate(
        (
            (30.0, 48.5, 9.0, True),
            (34.0, 47.0, 10.0, True),
            (38.0, 45.5, 9.5, True),
            (25.0, 51.0, 7.0, False),
            (-9.0, 22.0, 7.5, False),
            (-6.0, 33.0, 8.0, True),
        )
    ):
        if _pw_inside(u, v, 2.0):
            _pw_tree(p, u, v, h, rng, k, slim)
    t2, t1 = PW_COAL_TOWERS
    _pw_coal_cooling_tower(p, *t2, rng)
    _pw_coal_cooling_tower(p, *t1, rng)
    hangs = []
    for k, (u, v, r, h) in enumerate(PW_COAL_CHIMNEYS):
        _pw_coal_chimney(p, u, v, r, h)
        if k == 1:
            hangs = _pw_pylon(p, 42.5, 41.5, 20.0, PW_COAL_STEEL, ((14.0, 3.0), (17.5, 2.4)))
    _pw_coal_workshop(p)
    _pw_coal_boiler_house(p)
    _pw_coal_turbine_hall(p, rng)
    _pw_coal_yard(p, rng)
    _pw_coal_crane(p, rng)
    _pw_coal_conveyor(p)
    _pw_coal_hopper_house(p)
    g2 = _pw_coal_switchyard(p)
    for k in range(3):
        _pw_wire(
            p, g2[k], hangs[2 * k + 1] if 2 * k + 1 < len(hangs) else hangs[-1], 0.6, (60, 60, 60)
        )
    for u, v in ((24.0, PW_COAL_SIDING_V), (31.8, PW_COAL_SIDING_V)):
        _pw_coal_wagon(p, u, v, rng)
    _pw_coal_fences(p)
    _pw_lorry(p, 35.0, 1.4, True, (52, 76, 62), (58, 56, 54), PW_COAL)
    for u, v, coat, arm in (
        (20.6, 1.6, (62, 74, 104), 0.0),
        (22.0, 2.8, (62, 74, 104), 0.6),
        (29.0, 1.0, (84, 68, 52), 0.0),
        (43.0, 4.6, (62, 74, 104), 0.0),
        (40.4, 2.2, (176, 160, 120), 0.8),
        (48.5, 18.0, (62, 74, 104), 0.0),
    ):
        _pw_worker(p, u, v, coat, arm=arm)
    for u, v in ((20.0, 2.8), (30.0, 2.8)):
        _pw_lamp(p, u, v, 5.0)
    _pw_drums(p, [(41.0, 4.3), (41.7, 4.6), (41.2, 5.2)], (98, 62, 44))
    return p.sprite()


# The diesel power plant --------------------------------------------------------------------
PW_DIESEL_RENDER: RGB = (212, 198, 160)
PW_DIESEL_CONCRETE: RGB = (184, 180, 168)
PW_DIESEL_OLIVE: RGB = (100, 108, 62)
PW_DIESEL_AMBER: RGB = (216, 150, 46)
PW_DIESEL_TANK: RGB = (202, 170, 108)
PW_DIESEL_BLACK: RGB = (40, 38, 36)
PW_DIESEL_GLASS: RGB = (62, 80, 92)
PW_DIESEL_SKY: RGB = (150, 174, 186)
PW_DIESEL_HAZE: RGB = (110, 104, 98)
PW_DIESEL_ROOFING: RGB = (104, 108, 98)

# The engine house (u0, u1, v0, v1), its roof and the place of its row of exhaust stacks.
PW_DIESEL_HOUSE = (10.0, 38.0, 13.0, 25.0)
PW_DIESEL_ROOF = 13.5
PW_DIESEL_STACK_V = 22.0
PW_DIESEL_ENGINES = 8
# The low bay of switchgear along the front of the engine house: how deep and how tall.
PW_DIESEL_BAY, PW_DIESEL_BAY_TOP = 4.0, 6.5
# The fuel tanks in their bund (u, v, radius, height).
PW_DIESEL_TANKS = ((24.5, 46.5, 3.0, 7.5), (27.5, 37.5, 4.4, 11.0), (35.0, 44.5, 4.4, 11.0))
PW_DIESEL_BUND = (20.5, 42.0, 31.5, 52.0)
PW_DIESEL_SIDING_U = -4.2


def _pw_diesel_ground(p: Painter, rng: random.Random) -> list[Point]:
    """The ground: a yard of gravel stained with oil inside a kerb, a concrete floor in the bund
    under the tanks, asphalt for the road and the car park, and the transformer yard kerbed off;
    the outline the shadows fall in."""
    yard = _pw_site(2.4, 2.8, 2.8, 2.8, 1.6, 3.0)
    _pw_lay(p, yard, "gravel", kerb=True, seed=4)
    b0, b1, c0, c1 = PW_DIESEL_BUND
    _pw_lay(p, _pw_cut(_pw_box_uv(b0, b1, c0, c1), yard), "concrete", kerb=True, seed=5)
    road = [(1.0, 1.0), (46.0, 1.0), (46.0, 3.6), (10.0, 3.6), (10.0, 12.0), (1.0, 12.0)]
    _pw_lay(p, _pw_cut(road, yard), "asphalt", kerb=True, seed=6)
    for u in (3.4, 5.8, 8.2):
        _pw_line(p, (u, 4.4), (u, 11.0), 0.0, 0.1, (220, 216, 200))
    for u in range(4, 45, 4):
        _pw_line(p, (u, 2.3), (u + 1.8, 2.3), 0.0, 0.12, (222, 214, 170))
    _pw_lay(p, _pw_cut(_pw_box_uv(40.5, 58.0, 4.0, 31.0), yard), "gravel", kerb=True, seed=7)
    for _ in range(46):
        u, v = rng.uniform(-2, 48), rng.uniform(-4, 50)
        if _pw_inside(u, v, 3):
            x, y = _pw_at(u, v)
            r = rng.uniform(0.5, 1.6) * M
            stain = rng.choice(((92, 88, 82), (128, 122, 112), (176, 170, 156)))
            if _pw_in(yard, u, v, 1.5):
                p.soft([(x - r, y - r / 2, x + r, y + r / 2)], stain, 0.3, 0.3)
    for u, v, r in (
        (3.0, 23.5, 2.0),
        (11.0, 11.0, 1.2),
        (37.0, 10.0, 1.0),
        (-1.5, 18.0, 1.6),
        (30.0, 34.0, 1.8),
    ):
        x, y = _pw_at(u, v)
        p.soft([(x - r * M, y - r * M / 2, x + r * M, y + r * M / 2)], (58, 54, 50), 0.45, 0.4)
    return [_pw_at(u, v) for u, v in _air_hexagon(0.97)]


def _pw_diesel_tank(
    p: Painter, u: float, v: float, r: float, high: float, rng: random.Random
) -> None:
    """A fuel tank in amber paint: riveted courses, a black band at its foot, a low black cone
    roof with a rail round it, a stair climbing round its lit side, and oil run down from the
    filling points."""
    _pw_turned(p, u, v, [(0, r + 0.35), (0.35, r + 0.35)], (176, 172, 162), gloss=0.0, steps=28)
    _pw_turned(p, u, v, [(0.35, r), (1.1, r)], PW_DIESEL_BLACK, gloss=0.05, steps=32)
    _pw_turned(p, u, v, [(1.1, r), (high, r)], PW_DIESEL_TANK, gloss=0.12, steps=32)
    z = 2.2
    while z < high - 0.3:
        _pw_ring(p, u, v, r + 0.02, z, shade(PW_DIESEL_TANK, 0.86), 0.08, 32)
        z += 1.8
    for _ in range(7):
        t = rng.uniform(-math.pi * 0.7, math.pi * 0.2)
        tone = shade(
            PW_DIESEL_TANK, _tone((math.cos(t), math.sin(t), 0.0)) * rng.uniform(0.74, 0.86)
        )
        long = rng.uniform(1.0, high * 0.45)
        _pw_rod(
            p,
            (u + (r + 0.03) * math.cos(t), v + (r + 0.03) * math.sin(t), high - 0.1),
            (u + (r + 0.03) * math.cos(t), v + (r + 0.03) * math.sin(t), high - long),
            rng.uniform(0.1, 0.18),
            tone,
        )
    _pw_turned(
        p,
        u,
        v,
        [(high, r + 0.1), (high + 0.25, r + 0.1), (high + 1.2, r * 0.18), (high + 1.35, 0.4)],
        PW_DIESEL_ROOFING,
        cap=shade(PW_DIESEL_ROOFING, 1.1),
        gloss=0.15,
        steps=32,
    )
    for t in [2 * math.pi * k / 16 for k in range(16)]:
        if math.cos(t) - math.sin(t) > 0.2:
            _pw_rod(
                p,
                (u + (r - 0.1) * math.cos(t), v + (r - 0.1) * math.sin(t), high + 0.25),
                (u + (r - 0.1) * math.cos(t), v + (r - 0.1) * math.sin(t), high + 1.15),
                0.06,
                (196, 192, 182),
            )
    for t0, t1 in _pw_round_turns(28):
        if math.cos((t0 + t1) / 2) - math.sin((t0 + t1) / 2) > 0.2:
            _pw_rod(
                p,
                (u + (r - 0.1) * math.cos(t0), v + (r - 0.1) * math.sin(t0), high + 1.15),
                (u + (r - 0.1) * math.cos(t1), v + (r - 0.1) * math.sin(t1), high + 1.15),
                0.07,
                (210, 206, 196),
            )
    stair = shade(PW_DIESEL_OLIVE, 1.2)
    a0, a1 = -math.pi * 0.95, -math.pi * 0.25
    points, rails = [], []
    for k in range(13):
        f = k / 12
        t = a0 + (a1 - a0) * f
        points.append(
            (u + (r + 0.45) * math.cos(t), v + (r + 0.45) * math.sin(t), 0.3 + (high - 0.3) * f)
        )
        rails.append(
            (u + (r + 0.75) * math.cos(t), v + (r + 0.75) * math.sin(t), 1.3 + (high - 0.3) * f)
        )
    _pw_path(p, points, 0.22, (70, 68, 64))
    _pw_path(p, rails, 0.07, stair)
    for pa, ra in list(zip(points, rails, strict=True))[::2]:
        _pw_rod(p, pa, ra, 0.06, stair)
    _pw_pipe(
        p,
        (u + r * 0.7, v - r * 0.7, 0.8),
        (u + r * 0.7 + 1.2, v - r * 0.7 - 1.2, 0.8),
        0.25,
        PW_DIESEL_BLACK,
        0.2,
        8,
    )


def _pw_diesel_bund(p: Painter, back: bool) -> None:
    """The low concrete wall round the tank farm, kept to the cell: its far sides when `back`,
    else its near ones with steps over them."""
    b0, b1, c0, c1 = PW_DIESEL_BUND
    ring = _air_within([(b0, c0), (b1, c0), (b1, c1), (b0, c1)], 0.92)
    c = PW_DIESEL_CONCRETE
    mu, mv = sum(q[0] for q in ring) / len(ring), sum(q[1] for q in ring) / len(ring)
    for (ua, va), (ub, vb) in zip(ring, [*ring[1:], ring[0]], strict=True):
        nu, nv = vb - va, -(ub - ua)
        if nu * ((ua + ub) / 2 - mu) + nv * ((va + vb) / 2 - mv) < 0:
            nu, nv = -nu, -nv
        if (nu - nv > 0) == back:
            continue
        _pw_face(p, [(ua, va, 0.0), (ub, vb, 0.0), (ub, vb, 1.2), (ua, va, 1.2)], c, edge=0.85)
        _pw_rod(p, (ua, va, 1.2), (ub, vb, 1.2), 0.3, shade(c, 1.08))
    if not back:
        for k in range(4):
            _pw_rod(
                p,
                (24.0 + 0.3 * k, c0 - 0.6 + 0.3 * k, 0.3 * k),
                (25.2 + 0.3 * k, c0 - 0.6 + 0.3 * k, 0.3 * k),
                0.12,
                shade(c, 0.8),
            )


def _pw_diesel_siding(p: Painter, rng: random.Random) -> None:
    """The fuel siding along the far edge: two black tank wagons standing at the unloading
    gantry, its walkway on posts and swinging arms down to their domes, and the pipe on to the
    tank farm."""
    u = PW_DIESEL_SIDING_U
    for vc in (24.0, 14.6):
        _pw_box(p, u - 1.0, u + 1.0, vc - 4.0, vc + 4.0, 0.5, 0.95, (32, 32, 34))
        _pw_wheels(p, False, (vc - 2.6, vc - 1.6, vc + 1.6, vc + 2.6), u + 0.75, 0.42)
        _pw_box(p, u - 1.35, u + 1.35, vc - 4.2, vc + 4.2, 0.95, 1.2, (44, 42, 40))
        _pw_pipe(p, (u, vc + 3.9, 2.45), (u, vc - 3.9, 2.45), 1.25, PW_DIESEL_BLACK, 0.3, 18)
        _pw_turned(p, u, vc, [(3.5, 0.55), (4.0, 0.55)], (50, 48, 46), gloss=0.2, steps=12)
        _pw_rod(p, (u + 1.2, vc - 3.9, 2.0), (u + 1.2, vc + 3.9, 2.0), 0.05, (90, 86, 80))
        for k in range(3):
            vv = vc - 2.0 + 2.0 * k
            _pw_rod(
                p,
                (u + 1.15, vv, 3.0),
                (u + 1.15, vv - 0.1, 1.7),
                0.18,
                shade(PW_DIESEL_AMBER, 0.75) if rng.random() < 0.3 else (30, 30, 30),
            )
        side = Face(AIR_SITE, u + 1.26, vc - 1.0, False)
        _pw_patch(p, side, [(0.2, 1.9), (1.8, 1.9), (1.8, 2.5), (0.2, 2.5)], PW_DIESEL_AMBER)
    gu = u + 2.6
    for vv in (12.0, 18.0, 24.0, 28.0):
        _pw_rod(p, (gu, vv, 0), (gu, vv, 4.2), 0.2, PW_DIESEL_OLIVE)
    _pw_box(p, gu - 0.6, gu + 0.6, 11.5, 28.5, 4.2, 4.45, shade(PW_DIESEL_OLIVE, 1.1), edge=0.8)
    _pw_rod(p, (gu + 0.6, 11.5, 5.4), (gu + 0.6, 28.5, 5.4), 0.06, PW_DIESEL_AMBER)
    for vv in (12.0, 15.0, 18.0, 21.0, 24.0, 28.0):
        _pw_rod(p, (gu + 0.6, vv, 4.45), (gu + 0.6, vv, 5.4), 0.05, PW_DIESEL_AMBER)
    for vv in (14.6, 24.0):
        _pw_rod(p, (gu, vv + 0.6, 4.6), (u + 0.2, vv + 0.4, 4.3), 0.16, (64, 66, 60))
        _pw_rod(p, (u + 0.2, vv + 0.4, 4.3), (u + 0.1, vv + 0.4, 3.8), 0.14, PW_DIESEL_BLACK)
    for k in range(6):
        zz = 0.6 + 0.6 * k
        _pw_rod(
            p,
            (gu + 0.7, 28.6 + 0.35 * k, zz),
            (gu + 0.7, 28.6 + 0.35 * (k + 1), zz + 0.6),
            0.1,
            PW_DIESEL_OLIVE,
        )
    _pw_pipe(p, (gu, 26.0, 0.6), (gu, 26.4, 0.6), 0.22, PW_DIESEL_BLACK, 0.2, 8)
    _pw_pipe(
        p,
        (gu - 0.01, 26.4, 0.6),
        (PW_DIESEL_BUND[0] + 1.0, 26.4, 0.6),
        0.22,
        PW_DIESEL_BLACK,
        0.2,
        8,
    )


def _pw_diesel_engine_house(p: Painter, rng: random.Random) -> None:
    """The engine house: a tall hall of buff render on an exposed concrete frame with a ribbon
    of olive steel windows along each bay, and before it a low bay of switchgear with its
    louvres, small windows and doors; a big olive door in the end under the amber beam of the
    lifting gear."""
    u0, u1, v0, v1 = PW_DIESEL_HOUSE
    top = PW_DIESEL_ROOF
    w0 = v0 + PW_DIESEL_BAY
    low = PW_DIESEL_BAY_TOP
    render, concrete, olive = PW_DIESEL_RENDER, PW_DIESEL_CONCRETE, PW_DIESEL_OLIVE
    hall = Face(AIR_SITE, u0, w0, True)
    end = Face(AIR_SITE, u1, w0, False)
    _pw_box(p, u0, u1, w0, v1, 0, top, render, (84, 82, 80))
    long, deep = u1 - u0, v1 - w0
    bays = 8
    bay = long / bays
    for k in range(bays):
        s0, s1 = k * bay + 0.45, (k + 1) * bay - 0.45
        _pw_patch(p, hall, [(s0, 7.6), (s1, 7.6), (s1, 12.0), (s0, 12.0)], shade(olive, 0.7))
        for i in range(3):
            za, zb = 7.7 + 1.43 * i, 7.7 + 1.43 * (i + 1) - 0.08
            t = (i + 0.5) / 3
            tone = tuple(
                round(PW_DIESEL_GLASS[c] + (PW_DIESEL_SKY[c] - PW_DIESEL_GLASS[c]) * t * 0.8)
                for c in range(3)
            )
            _pw_patch(
                p, hall, [(s0 + 0.08, za), (s1 - 0.08, za), (s1 - 0.08, zb), (s0 + 0.08, zb)], tone
            )
        for j in range(1, 4):
            s = s0 + (s1 - s0) * j / 4
            _pw_wall_rod(p, hall, (s, 7.6), (s, 12.0), 0.09, olive)
        _pw_patch(p, hall, [(s0, 7.4), (s1, 7.4), (s1, 7.6), (s0, 7.6)], (226, 222, 210), 0.12)
        _pw_soot(
            p,
            hall,
            (s0 + s1) / 2 + rng.uniform(-0.6, 0.6),
            top - 0.3,
            0.9,
            rng.uniform(1.5, 3.0),
            0.1,
        )
    _pw_patch(p, end, [(0, 0), (deep, 0), (deep, 0.9), (0, 0.9)], PW_DIESEL_BLACK)
    for k in range(3):
        s = deep * (k + 0.5) / 3
        _pw_patch(
            p,
            end,
            [(s - 0.9, 7.6), (s + 0.9, 7.6), (s + 0.9, 12.0), (s - 0.9, 12.0)],
            shade(PW_DIESEL_GLASS, 1.1),
        )
        _pw_wall_rod(p, end, (s, 7.6), (s, 12.0), 0.08, olive)
        for zz in (9.0, 10.5):
            _pw_wall_rod(p, end, (s - 0.9, zz), (s + 0.9, zz), 0.08, olive)
    _pw_patch(p, end, [(1.6, 0.0), (6.4, 0.0), (6.4, 5.0), (1.6, 5.0)], shade(olive, 0.9))
    for zz in [0.3 + 0.32 * i for i in range(15)]:
        _pw_wall_rod(p, end, (1.65, zz), (6.35, zz), 0.07, shade(olive, 0.65))
    _pw_soot(p, end, 4.0, top - 0.3, 1.2, 2.6, 0.1)
    _pw_rod(p, (u1, w0 + 4.0, 6.0), (u1 + 3.0, w0 + 4.0, 6.0), 0.5, PW_DIESEL_AMBER)
    _pw_box(p, u1 + 1.8, u1 + 2.6, w0 + 3.7, w0 + 4.3, 5.3, 5.8, shade(PW_DIESEL_AMBER, 0.8))
    _pw_rod(p, (u1 + 2.2, w0 + 4.0, 5.3), (u1 + 2.2, w0 + 4.0, 3.2), 0.05, (40, 40, 40))
    _pw_rod(p, (u1 + 2.0, w0 + 4.0, 3.2), (u1 + 2.4, w0 + 4.0, 2.9), 0.12, (40, 40, 40))
    _pw_box(
        p,
        u0 - 0.3,
        u1 + 0.3,
        w0 - 0.3,
        v1 + 0.3,
        top,
        top + 0.55,
        concrete,
        (88, 86, 84),
        edge=0.84,
    )
    for k in range(bays + 1):
        s = k * bay
        _pw_box(p, u0 + s - 0.35, u0 + s + 0.35, w0 - 0.3, w0, low, top, concrete, edge=0.86)
    front = Face(AIR_SITE, u0, v0, True)
    bay_end = Face(AIR_SITE, u1, v0, False)
    _pw_box(p, u0, u1, v0, w0, 0, low, shade(render, 1.02), (98, 96, 92))
    for face, span in ((front, long), (bay_end, w0 - v0)):
        _pw_patch(p, face, [(0, 0), (span, 0), (span, 0.9), (0, 0.9)], PW_DIESEL_BLACK)
        _pw_patch(p, face, [(0, 3.4), (span, 3.4), (span, 3.8), (0, 3.8)], concrete)
    for k in range(bays):
        s0, s1 = k * bay + 0.45, (k + 1) * bay - 0.45
        if k in (2, 5):
            _pw_patch(
                p,
                front,
                [(s0 + 0.6, 0.0), (s0 + 2.0, 0.0), (s0 + 2.0, 2.6), (s0 + 0.6, 2.6)],
                olive,
            )
        else:
            _pw_patch(
                p,
                front,
                [(s0 + 0.2, 1.3), (s1 - 0.2, 1.3), (s1 - 0.2, 2.9), (s0 + 0.2, 2.9)],
                shade(olive, 0.9),
            )
            for zz in [1.5 + 0.28 * i for i in range(5)]:
                _pw_wall_rod(p, front, (s0 + 0.3, zz), (s1 - 0.3, zz), 0.09, shade(olive, 0.62))
        for j in range(3):
            sa = s0 + 0.2 + (s1 - s0 - 0.4) * j / 3
            _pw_patch(
                p,
                front,
                [
                    (sa + 0.1, 4.4),
                    (sa + (s1 - s0 - 0.4) / 3 - 0.1, 4.4),
                    (sa + (s1 - s0 - 0.4) / 3 - 0.1, 5.7),
                    (sa + 0.1, 5.7),
                ],
                PW_DIESEL_GLASS,
            )
    _pw_patch(p, bay_end, [(1.0, 0.0), (2.2, 0.0), (2.2, 2.6), (1.0, 2.6)], olive)
    for k in range(bays + 1):
        s = k * bay
        _pw_box(p, u0 + s - 0.35, u0 + s + 0.35, v0 - 0.3, v0, 0.0, low, concrete, edge=0.86)
    _pw_box(p, u0 - 0.3, u1 + 0.3, v0 - 0.3, w0, low, low + 0.45, concrete, (96, 94, 90), edge=0.84)
    for k in range(bays):
        uu = u0 + bay * (k + 0.5)
        _pw_box(
            p,
            uu - 0.8,
            uu + 0.8,
            v0 + 1.2,
            v0 + 2.6,
            low + 0.45,
            low + 1.2,
            olive,
            shade(olive, 0.85),
            edge=0.8,
        )
        f = Face(AIR_SITE, uu - 0.8, v0 + 1.2, True)
        for zz in (0.2, 0.45):
            _pw_wall_rod(
                p, f, (0.1, low + 0.45 + zz), (1.5, low + 0.45 + zz), 0.07, shade(olive, 0.6)
            )


def _pw_diesel_control_block(p: Painter) -> None:
    """The control block at the near end of the engine house: two storeys of render with a long
    window over the control room, a flat roof on a thin slab, and a canopy over its door."""
    u0, u1, v0, v1 = 3.6, 10.0, 13.6, 22.4
    top = 7.6
    render, olive = shade(PW_DIESEL_RENDER, 1.04), PW_DIESEL_OLIVE
    _pw_box(p, u0, u1, v0, v1, 0, top, render, (90, 88, 86))
    front = Face(AIR_SITE, u0, v0, True)
    _pw_patch(p, front, [(0, 0), (u1 - u0, 0), (u1 - u0, 0.8), (0, 0.8)], PW_DIESEL_BLACK)
    _pw_patch(
        p,
        front,
        [(0.5, 4.2), (u1 - u0 - 0.5, 4.2), (u1 - u0 - 0.5, 6.6), (0.5, 6.6)],
        shade(PW_DIESEL_GLASS, 1.15),
    )
    for k in range(1, 6):
        s = 0.5 + (u1 - u0 - 1.0) * k / 6
        _pw_wall_rod(p, front, (s, 4.2), (s, 6.6), 0.08, olive)
    for s in (0.6, 2.4):
        _pw_patch(p, front, [(s, 1.4), (s + 1.2, 1.4), (s + 1.2, 2.8), (s, 2.8)], PW_DIESEL_GLASS)
    _pw_patch(p, front, [(4.2, 0.0), (5.4, 0.0), (5.4, 2.4), (4.2, 2.4)], olive)
    _pw_box(p, u0 + 3.6, u0 + 6.2, v0 - 1.6, v0, 2.7, 2.95, (226, 222, 210), edge=0.8)
    _pw_rod(p, (u0 + 3.8, v0 - 1.5, 0), (u0 + 3.8, v0 - 1.5, 2.7), 0.1, (70, 70, 70))
    _pw_rod(p, (u0 + 6.0, v0 - 1.5, 0), (u0 + 6.0, v0 - 1.5, 2.7), 0.1, (70, 70, 70))
    _pw_box(
        p,
        u0 - 0.35,
        u1,
        v0 - 0.35,
        v1 + 0.35,
        top,
        top + 0.35,
        (226, 222, 210),
        (96, 94, 90),
        edge=0.84,
    )
    _pw_rod(
        p, (u0 + 1.0, v1 - 1.0, top + 0.35), (u0 + 1.0, v1 - 1.0, top + 4.0), 0.06, (60, 60, 60)
    )
    _pw_rod(p, (u0 + 0.4, v1 - 1.0, top + 3.6), (u0 + 1.6, v1 - 1.0, top + 3.6), 0.05, (60, 60, 60))


def _pw_diesel_stacks(p: Painter) -> None:
    """The engines' exhausts over the roof: for each engine a fat silencer lying across the roof
    on its saddles and a tall black stack rising from it, heat-rusted at its lip under a rain
    cap, a ladder up the first, an amber rail along the walkway and a haze from those
    running."""
    u0, u1, _, _ = PW_DIESEL_HOUSE
    top = PW_DIESEL_ROOF + 0.55
    vs = PW_DIESEL_STACK_V
    step = (u1 - u0) / PW_DIESEL_ENGINES
    for k in range(PW_DIESEL_ENGINES):
        uu = u0 + step * (k + 0.5)
        high = 13.0 if k % 2 == 0 else 12.0
        for vv in (vs - 3.2, vs - 1.2):
            _pw_box(
                p, uu - 0.5, uu + 0.5, vv - 0.2, vv + 0.2, top, top + 0.7, (70, 70, 68), edge=0.8
            )
        _pw_pipe(
            p, (uu, vs + 0.4, top + 1.45), (uu, vs - 4.0, top + 1.45), 0.95, (58, 56, 54), 0.25, 16
        )
        _pw_pipe(
            p, (uu, vs - 4.0, top + 1.45), (uu, vs - 4.0, top + 0.1), 0.35, (50, 48, 46), 0.2, 10
        )
        z0, z1 = top + 2.2, top + high
        _pw_pipe(p, (uu, vs, top + 1.45), (uu, vs, z0), 0.68, PW_DIESEL_BLACK, 0.2, 12)
        _pw_turned(p, uu, vs, [(z0, 0.68), (z1 - 1.4, 0.68)], PW_DIESEL_BLACK, gloss=0.25, steps=14)
        _pw_turned(
            p, uu, vs, [(z1 - 1.4, 0.68), (z1 - 0.4, 0.68)], (132, 76, 40), gloss=0.2, steps=14
        )
        _pw_turned(
            p,
            uu,
            vs,
            [(z1 - 0.4, 0.68), (z1, 0.82)],
            (30, 28, 28),
            cap=(14, 14, 14),
            gloss=0.1,
            steps=14,
        )
        _pw_ring(p, uu, vs, 0.7, z0 + 2.5, (24, 24, 24), 0.12, 14)
        _pw_ring(p, uu, vs, 0.7, z0 + 6.5, (24, 24, 24), 0.12, 14)
        _pw_rod(
            p, (uu - 0.6, vs - 0.6, z1 + 0.3), (uu + 0.6, vs + 0.25, z1 + 0.05), 0.36, (60, 58, 56)
        )
        for zz in (z0 + 1.0, z0 + 4.5):
            _pw_rod(p, (uu + 0.5, vs, zz), (uu + 0.5 + 0.3, vs - 0.6, zz - 0.4), 0.08, (60, 60, 60))
        if k == 0:
            for zz in [top + 0.6 + 0.45 * i for i in range(int((high - 1.0) / 0.45))]:
                _pw_rod(
                    p, (uu - 0.35, vs - 0.8, zz), (uu + 0.35, vs - 0.8, zz), 0.05, (226, 222, 210)
                )
            _pw_rod(
                p,
                (uu - 0.35, vs - 0.8, top),
                (uu - 0.35, vs - 0.8, z1 - 0.4),
                0.06,
                (226, 222, 210),
            )
            _pw_rod(
                p,
                (uu + 0.35, vs - 0.8, top),
                (uu + 0.35, vs - 0.8, z1 - 0.4),
                0.06,
                (226, 222, 210),
            )
        if k in (1, 2, 5, 6):
            x, y = _pw_at(uu, vs, z1 + 0.3)
            _pw_plume(p, x, y, 0.5, PW_DIESEL_HAZE, 0.42, 4.5, 3.5, 4, k)
    _pw_rod(
        p, (u0 + 0.8, vs - 0.6, top + 2.8), (u1 - 0.8, vs - 0.6, top + 2.8), 0.12, PW_DIESEL_AMBER
    )
    for k in range(PW_DIESEL_ENGINES + 1):
        uu = u0 + 0.8 + (u1 - u0 - 1.6) * k / PW_DIESEL_ENGINES
        _pw_rod(p, (uu, vs - 0.6, top), (uu, vs - 0.6, top + 2.8), 0.08, PW_DIESEL_AMBER)


def _pw_diesel_radiator(p: Painter, u0: float, u1: float, v0: float, v1: float) -> None:
    """A bank of radiators on legs before the engine house: an olive casing of fins with two big
    fans turning in rings on its top, and the water pipes running back to the wall."""
    olive = PW_DIESEL_OLIVE
    zt = 2.8
    for uu, vv in ((u0 + 0.2, v0 + 0.2), (u1 - 0.2, v0 + 0.2), (u1 - 0.2, v1 - 0.2)):
        _pw_rod(p, (uu, vv, 0), (uu, vv, 0.8), 0.18, (60, 60, 58))
    _pw_box(p, u0, u1, v0, v1, 0.8, zt, olive, shade(olive, 0.85), edge=0.75)
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    s = 0.2
    while s < u1 - u0 - 0.1:
        _pw_wall_rod(p, front, (s, 0.95), (s, zt - 0.15), 0.07, shade(olive, 0.62))
        s += 0.25
    s = 0.2
    while s < v1 - v0 - 0.1:
        _pw_wall_rod(p, side, (s, 0.95), (s, zt - 0.15), 0.07, shade(olive, 0.62))
        s += 0.25
    _pw_rod(p, (u0, v0, zt), (u1, v0, zt), 0.14, shade(olive, 1.2))
    uc = (u0 + u1) / 2
    for vc in (v0 + (v1 - v0) * 0.27, v0 + (v1 - v0) * 0.73):
        r = min(u1 - u0, (v1 - v0) / 2) * 0.42
        _pw_turned(
            p,
            uc,
            vc,
            [(zt, r + 0.12), (zt + 0.45, r + 0.12)],
            shade(olive, 1.1),
            cap=(26, 26, 28),
            gloss=0.1,
            steps=20,
        )
        for k in range(5):
            t = 2 * math.pi * k / 5 + 0.3
            tip = (uc + r * 0.9 * math.cos(t), vc + r * 0.9 * math.sin(t), zt + 0.3)
            side_pt = (
                uc + r * 0.9 * math.cos(t + 0.35),
                vc + r * 0.9 * math.sin(t + 0.35),
                zt + 0.3,
            )
            p.polygon([_pw_at(uc, vc, zt + 0.3), _pw_at(*tip), _pw_at(*side_pt)], (150, 152, 150))
        _pw_disc(
            p, (uc, vc, zt + 0.32), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), r * 0.18, (80, 82, 80), 10
        )
        for t in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
            _pw_rod(
                p,
                (uc, vc, zt + 0.46),
                (uc + (r + 0.1) * math.cos(t), vc + (r + 0.1) * math.sin(t), zt + 0.46),
                0.06,
                (60, 62, 60),
            )
    for du, colour in ((-0.6, (64, 66, 64)), (0.6, shade(PW_DIESEL_AMBER, 0.8))):
        _pw_pipe(p, (uc + du, v1, 1.6), (uc + du, PW_DIESEL_HOUSE[2], 1.6), 0.2, colour, 0.25, 8)


def _pw_diesel_transformer_yard(p: Painter) -> list[P3]:
    """The transformer yard behind its wire fence: three olive transformers fed from the end of
    the engine house, and a portal of concrete poles carrying the outgoing lines on insulators;
    where those lines leave it."""
    olive = shade(PW_DIESEL_OLIVE, 1.05)
    wire = (58, 58, 60)
    tops = []
    for vv in (8.0, 13.5, 19.0):
        tops.append(_pw_transformer(p, 44.6, vv, 2.6, 3.0, 3.2, olive))
        _pw_box(
            p, PW_DIESEL_HOUSE[1], 42.8, vv - 0.25, vv + 0.25, 3.6, 4.0, (120, 120, 116), edge=0.8
        )
        _pw_box(p, 42.6, 43.0, vv - 0.25, vv + 0.25, 0.0, 4.0, (120, 120, 116), edge=0.8)
    pv = 24.0
    pole = (196, 192, 182)
    for uu in (42.5, 49.0):
        _pw_box(p, uu - 0.3, uu + 0.3, pv - 0.3, pv + 0.3, 0.0, 9.0, pole, edge=0.82)
    _pw_box(p, 42.2, 49.3, pv - 0.35, pv + 0.35, 8.2, 8.9, pole, edge=0.82)
    ends = []
    for k in range(3):
        uu = 43.8 + 2.0 * k
        ends.append(_pw_post_insulator(p, (uu, pv, 8.9), 1.0, (176, 112, 74)))
    for k in range(3):
        for t in tops:
            _pw_wire(p, t[k], ends[k], 0.5, wire)
    return ends


def _pw_diesel_workshop(p: Painter) -> None:
    """The engine shop in the back yard under a saw-tooth roof of north lights, an olive sliding
    door, a spare engine block on skids before it under a tarpaulin, crates and a hand cart."""
    u0, u1, v0, v1 = 0.5, 12.5, 27.5, 35.5
    eave = 5.0
    wall = shade(PW_DIESEL_RENDER, 0.97)
    _pw_box(p, u0, u1, v0, v1, 0, eave, wall, (120, 118, 112))
    front = Face(AIR_SITE, u0, v0, True)
    end = Face(AIR_SITE, u1, v0, False)
    _pw_patch(p, front, [(0, 0), (u1 - u0, 0), (u1 - u0, 0.7), (0, 0.7)], PW_DIESEL_BLACK)
    _pw_patch(p, front, [(1.5, 0.0), (5.5, 0.0), (5.5, 4.0), (1.5, 4.0)], PW_DIESEL_OLIVE)
    for s in (2.5, 3.5, 4.5):
        _pw_wall_rod(p, front, (s, 0.05), (s, 3.95), 0.07, shade(PW_DIESEL_OLIVE, 0.7))
    for s in (7.0, 9.4):
        _pw_patch(p, front, [(s, 2.0), (s + 1.8, 2.0), (s + 1.8, 3.8), (s, 3.8)], PW_DIESEL_GLASS)
        _pw_wall_rod(p, front, (s + 0.9, 2.0), (s + 0.9, 3.8), 0.07, PW_DIESEL_OLIVE)
    for s in (1.5, 4.5):
        _pw_patch(p, end, [(s, 2.0), (s + 1.8, 2.0), (s + 1.8, 3.8), (s, 3.8)], PW_DIESEL_GLASS)
    teeth = 4
    depth = (v1 - v0) / teeth
    for k in reversed(range(teeth)):
        va, vb = v0 + depth * k, v0 + depth * (k + 1)
        _pw_face(
            p,
            [(u0, va, eave), (u1, va, eave), (u1, va, eave + 2.0), (u0, va, eave + 2.0)],
            (150, 174, 186),
            0.3,
        )
        _pw_face(
            p,
            [(u0, va, eave + 2.0), (u1, va, eave + 2.0), (u1, vb, eave), (u0, vb, eave)],
            (118, 116, 110),
        )
        _pw_face(p, [(u1, va, eave), (u1, va, eave + 2.0), (u1, vb, eave)], wall)
        for s in [u0 + 0.8 * i for i in range(1, 15)]:
            _pw_rod(p, (s, va - 0.01, eave), (s, va - 0.01, eave + 2.0), 0.06, (80, 86, 82))
    eu, ev = u0 + 3.0, v0 - 2.6
    _pw_box(p, eu, eu + 3.4, ev - 1.1, ev + 1.1, 0.0, 0.25, (120, 96, 66))
    _pw_box(p, eu + 0.3, eu + 3.1, ev - 0.9, ev + 0.9, 0.25, 1.9, (56, 70, 60), edge=0.8)
    _pw_face(
        p,
        [
            (eu + 0.2, ev - 1.0, 1.9),
            (eu + 3.2, ev - 1.0, 1.9),
            (eu + 3.2, ev + 1.0, 1.9),
            (eu + 0.2, ev + 1.0, 1.9),
        ],
        (94, 108, 70),
    )
    _pw_face(
        p,
        [
            (eu + 0.1, ev - 1.05, 1.95),
            (eu + 3.3, ev - 1.05, 1.95),
            (eu + 3.3, ev - 1.05, 1.2),
            (eu + 0.1, ev - 1.05, 1.0),
        ],
        (94, 108, 70),
    )
    for u, v in ((eu + 5.0, ev + 0.4), (eu + 6.3, ev + 0.1)):
        _pw_box(p, u - 0.55, u + 0.55, v - 0.55, v + 0.55, 0, 1.0, (166, 130, 86), edge=0.75)
    _pw_box(p, eu + 4.6, eu + 5.6, ev + 1.5, ev + 2.5, 1.0, 1.8, (166, 130, 86), edge=0.75)


def _pw_diesel_cars(p: Painter) -> None:
    """Staff cars of the fifties parked by the control block: rounded bodies in cream, sea
    green, maroon and black, with chrome and white-walled tyres."""
    for u, v, paint in (
        (4.6, 8.0, (226, 216, 186)),
        (7.0, 8.0, (110, 168, 150)),
        (9.4, 8.2, (120, 36, 40)),
    ):
        _pw_box(p, u - 0.85, u + 0.85, v - 2.2, v + 2.2, 0.35, 1.05, paint, edge=0.8)
        _pw_face(
            p,
            [
                (u - 0.7, v - 0.8, 1.05),
                (u + 0.7, v - 0.8, 1.05),
                (u + 0.6, v - 0.4, 1.6),
                (u - 0.6, v - 0.4, 1.6),
            ],
            (70, 86, 98),
            0.4,
        )
        _pw_box(
            p, u - 0.62, u + 0.62, v - 0.4, v + 1.0, 1.05, 1.6, paint, shade(paint, 1.08), edge=0.8
        )
        _pw_face(
            p,
            [
                (u + 0.63, v - 0.3, 1.12),
                (u + 0.63, v + 0.9, 1.12),
                (u + 0.63, v + 0.9, 1.5),
                (u + 0.63, v - 0.3, 1.5),
            ],
            (70, 86, 98),
            0.4,
        )
        _pw_rod(p, (u - 0.85, v - 2.25, 0.55), (u + 0.85, v - 2.25, 0.55), 0.12, (214, 216, 220))
        _pw_wheels(p, False, (v - 1.4, v + 1.4), u + 0.8, 0.36)


def diesel_power_plant() -> Sprite:
    """A diesel power station of the fifties filling its cell: a long engine house of buff
    render on a concrete frame with ribbons of olive steel windows over a low bay of switchgear,
    eight fat silencers across its roof and a row of tall black exhaust stacks rising from them,
    hazy and heat-rusted at their lips; amber fuel tanks with stairs up their sides in a concrete
    bund, black tank wagons at the unloading gantry, banks of radiators with big fans before the
    hall, a control block with the staff's cars, an engine shop under north lights, and a
    transformer yard of olive transformers and concrete poles, its lines going off on a pylon."""
    rng = random.Random(1952)
    p = Painter(72, 100, (36, 70))
    outline = _pw_diesel_ground(p, rng)
    u0, u1, v0, v1 = PW_DIESEL_HOUSE
    solids = [
        _pw_cube(u0, u1, v0 + PW_DIESEL_BAY, v1, 0, PW_DIESEL_ROOF + 2),
        _pw_cube(u0, u1, v0, v0 + PW_DIESEL_BAY, 0, PW_DIESEL_BAY_TOP),
        _pw_cube(u0, u1, PW_DIESEL_STACK_V - 0.4, PW_DIESEL_STACK_V + 0.4, 0, PW_DIESEL_ROOF + 12),
        _pw_cube(3.6, 10.0, 13.6, 22.4, 0, 7.6),
        _pw_cube(0.5, 12.5, 27.5, 35.5, 0, 7.0),
        _pw_cube(12.0, 36.0, 4.0, 10.0, 0, 3.2),
        _pw_cube(43.0, 47.0, 6.0, 21.0, 0, 4.5),
        _pw_cube(PW_DIESEL_SIDING_U - 1.3, PW_DIESEL_SIDING_U + 1.3, 10.0, 28.0, 0, 3.7),
    ]
    for u, v, r, h in PW_DIESEL_TANKS:
        solids.append(_pw_round_solid(u, v, [(0, r), (h + 1.3, r * 0.3)]))
    _pw_shadows(p, outline, solids)
    _pw_rails(p, (PW_DIESEL_SIDING_U, 4.0), (PW_DIESEL_SIDING_U, 40.0))
    for k, (u, v, h, slim) in enumerate(
        (
            (16.0, 50.0, 8.0, False),
            (12.0, 47.0, 9.0, True),
            (6.0, 43.0, 8.5, True),
            (2.0, 41.0, 7.5, False),
            (-2.0, 37.5, 7.0, True),
        )
    ):
        if _pw_inside(u, v, 2.0):
            _pw_tree(p, u, v, h, rng, k + 1, slim)
    _pw_diesel_bund(p, True)
    for u, v, r, h in PW_DIESEL_TANKS:
        _pw_diesel_tank(p, u, v, r, h, rng)
    _pw_diesel_bund(p, False)
    for k in range(2):
        _pw_pipe(
            p,
            (21.0 + k, PW_DIESEL_BUND[2] + 0.8, 0.6),
            (21.0 + k, PW_DIESEL_HOUSE[3], 0.6),
            0.2,
            PW_DIESEL_BLACK,
            0.2,
            8,
        )
    ends = _pw_pylon(p, 46.0, 31.0, 18.0, (128, 134, 128), ((12.5, 2.6), (15.5, 2.0)))
    _pw_diesel_siding(p, rng)
    _pw_diesel_workshop(p)
    _pw_diesel_control_block(p)
    _pw_diesel_engine_house(p, rng)
    _pw_diesel_stacks(p)
    yard = _pw_diesel_transformer_yard(p)
    for k in range(3):
        _pw_wire(
            p, yard[k], ends[2 * k + 1] if 2 * k + 1 < len(ends) else ends[-1], 0.6, (58, 58, 60)
        )
    for k in range(6):
        ua = 12.2 + 4.0 * k
        _pw_diesel_radiator(p, ua, ua + 3.4, 4.6, 10.0)
    k = 0.92
    corners = [(22.5 + (u - 22.5) * k, 22.5 + (v - 22.5) * k) for u, v in _air_hexagon()]
    _pw_mesh_fence(p, (40.5, 4.0), (40.5, 27.5), 2.0, (150, 156, 156))
    _pw_mesh_fence(p, (40.5, 27.5), (52.0, 27.5), 2.0, (150, 156, 156))
    _pw_mesh_fence(
        p,
        (40.5, 4.0),
        (corners[3][0] + (corners[2][0] - corners[3][0]) * 0.18, 4.0),
        2.0,
        (150, 156, 156),
    )
    _pw_mesh_fence(
        p,
        (
            corners[3][0] + (corners[2][0] - corners[3][0]) * 0.18,
            corners[3][1] + (corners[2][1] - corners[3][1]) * 0.18,
        ),
        corners[2],
        2.0,
        (150, 156, 156),
    )
    _pw_diesel_cars(p)
    _pw_lorry(p, 26.0, 2.3, True, (120, 40, 36), PW_DIESEL_AMBER, tank=True)
    for u, v, coat, arm in (
        (14.0, 3.2, (96, 104, 60), 0.0),
        (19.5, 11.4, (62, 74, 104), 0.7),
        (34.0, 11.2, (62, 74, 104), 0.0),
        (-1.6, 16.0, (96, 104, 60), 0.5),
        (40.0, 6.0, (226, 220, 206), 0.0),
        (11.5, 12.4, (62, 74, 104), 0.0),
    ):
        _pw_worker(p, u, v, coat, arm=arm)
    _pw_drums(p, [(37.6, 5.2), (38.3, 5.6), (37.9, 6.3), (38.7, 6.6)], PW_DIESEL_AMBER)
    _pw_drums(p, [(1.0, 23.5), (1.7, 23.9)], PW_DIESEL_BLACK)
    for u, v in ((16.0, 0.6), (30.0, 0.6)):
        _pw_lamp(p, u, v, 5.0)
    return p.sprite()


# The gas power plant -----------------------------------------------------------------------
PW_GAS_WHITE: RGB = (234, 237, 239)
PW_GAS_GREY: RGB = (196, 202, 208)
PW_GAS_BLUE: RGB = (118, 168, 210)
PW_GAS_PALE: RGB = (188, 212, 230)
PW_GAS_STEEL: RGB = (150, 158, 166)
PW_GAS_DARK: RGB = (84, 90, 98)
PW_GAS_GLASS: RGB = (58, 92, 124)
PW_GAS_SKY: RGB = (150, 186, 212)
PW_GAS_CONCRETE: RGB = (200, 198, 192)
PW_GAS_YELLOW: RGB = (230, 186, 48)
PW_GAS_VAPOUR: RGB = (246, 248, 250)

# The turbine hall (u0, u1, v0, v1) and its height, the two heat recovery boilers behind it,
# their stacks (u, v, radius, height) and the two gas spheres (u, v, radius).
PW_GAS_HALL = (17.0, 41.0, 9.0, 21.0)
PW_GAS_HALL_TOP = 15.0
PW_GAS_BOILERS = ((18.0, 26.0, 23.0, 36.5), (31.0, 39.0, 23.0, 36.5))
PW_GAS_BOILER_TOP = 25.0
PW_GAS_STACKS = ((22.0, 40.0, 1.7, 40.0), (35.0, 40.0, 1.7, 40.0))
PW_GAS_SPHERES = ((3.0, 7.0, 3.8), (9.6, 13.6, 3.8))


def _pw_gas_ground(p: Painter, rng: random.Random) -> list[Point]:
    """The ground: light concrete round the plant inside a kerb with beds of grass left in it,
    an asphalt road with its markings and a car park, gravel under the switchyard and the
    spheres; the outline the shadows fall in."""
    yard = _pw_site(2.8, 2.8, 2.8, 2.8, 2.4, 2.8)
    _pw_lay(p, yard, "concrete", kerb=True, seed=8)
    for _ in range(30):
        u, v = rng.uniform(-2, 50), rng.uniform(-6, 50)
        if _pw_inside(u, v, 3):
            x, y = _pw_at(u, v)
            r = rng.uniform(0.6, 1.6) * M
            stain = shade(PW_GAS_CONCRETE, rng.uniform(0.9, 1.04))
            if _pw_in(yard, u, v, 1.5):
                p.soft([(x - r, y - r / 2, x + r, y + r / 2)], stain, 0.3, 0.3)
    _pw_lay(p, _pw_cut(_pw_box_uv(-4.0, 16.0, 1.0, 19.0), yard), "gravel", kerb=True, seed=9)
    _pw_lay(p, _pw_cut(_pw_box_uv(15.0, 48.0, 2.0, 6.5), yard), "asphalt", kerb=True, seed=10)
    for u in range(16, 47, 3):
        _pw_line(p, (u, 4.25), (u + 1.6, 4.25), 0.0, 0.12, (236, 236, 230))
    _pw_line(p, (15.5, 2.3), (47.5, 2.3), 0.0, 0.1, (236, 236, 230))
    _pw_lay(p, _pw_cut(_pw_box_uv(-3.0, 14.0, 21.5, 34.5), yard), "asphalt", kerb=True, seed=10)
    for v in (24.5, 27.0, 29.5):
        _pw_line(p, (8.0, v), (12.0, v), 0.0, 0.1, (236, 236, 230))
    switchyard = _pw_cut(_pw_box_uv(43.0, 58.0, 7.0, 36.0), yard)
    _pw_lay(p, switchyard, "gravel", kerb=True, seed=11)
    for _ in range(160):
        u, v = rng.uniform(43, 58), rng.uniform(7, 36)
        if _pw_inside(u, v, 2):
            size, tone = rng.uniform(0.1, 0.18), rng.choice((0.86, 1.1))
            if _pw_in(switchyard, u, v, 0.4):
                _pw_speck(p, u, v, 0.0, size, shade((170, 168, 160), tone))
    for u0, u1, v0, v1 in ((15.0, 41.5, 6.6, 8.6), (-4.0, 4.0, 35.5, 40.0)):
        _pw_bed(p, _pw_cut(_pw_box_uv(u0, u1, v0, v1), yard))
    return [_pw_at(u, v) for u, v in _air_hexagon(0.97)]


def _pw_gas_hall(p: Painter) -> None:
    """The turbine hall: a long box clad in white panels ruled by their joints, a band of pale
    blue under the eave, high glazing, louvres and roller doors, a gently pitched roof with a
    ridge vent, a glazed stair tower at its near end and the gas turbines' air intakes standing
    on its roof, their weather hoods in rows."""
    u0, u1, v0, v1 = PW_GAS_HALL
    top = PW_GAS_HALL_TOP
    white, blue = PW_GAS_WHITE, PW_GAS_BLUE
    front = Face(AIR_SITE, u0, v0, True)
    end = Face(AIR_SITE, u1, v0, False)
    vm = (v0 + v1) / 2
    _pw_face(p, [(u0, v0, 0), (u1, v0, 0), (u1, v0, top), (u0, v0, top)], white)
    _pw_face(
        p, [(u1, v0, 0), (u1, v1, 0), (u1, v1, top), (u1, vm, top + 1.2), (u1, v0, top)], white
    )
    for face, span in ((front, u1 - u0), (end, v1 - v0)):
        s = 1.0
        while s < span - 0.2:
            _pw_wall_rod(p, face, (s, 0.6), (s, top - 0.1), 0.06, shade(white, 0.9))
            s += 1.0
        _pw_patch(p, face, [(0, 0), (span, 0), (span, 0.6), (0, 0.6)], (150, 152, 152))
        _pw_patch(
            p, face, [(0, top - 1.6), (span, top - 1.6), (span, top - 0.2), (0, top - 0.2)], blue
        )
        _pw_patch(
            p,
            face,
            [(0, top - 1.75), (span, top - 1.75), (span, top - 1.6), (0, top - 1.6)],
            shade(PW_GAS_STEEL, 1.1),
        )
    _pw_patch(
        p,
        front,
        [(3.0, 10.4), (u1 - u0 - 1.0, 10.4), (u1 - u0 - 1.0, 12.2), (3.0, 12.2)],
        PW_GAS_GLASS,
    )
    _pw_patch(
        p,
        front,
        [(3.0, 11.6), (u1 - u0 - 1.0, 11.6), (u1 - u0 - 1.0, 12.2), (3.0, 12.2)],
        PW_GAS_SKY,
    )
    for s in [3.0 + 1.5 * i for i in range(15)]:
        _pw_wall_rod(p, front, (s, 10.4), (s, 12.2), 0.08, PW_GAS_STEEL)
    for s0 in (5.0, 16.0):
        _pw_patch(p, front, [(s0, 0.0), (s0 + 4.5, 0.0), (s0 + 4.5, 6.0), (s0, 6.0)], PW_GAS_GREY)
        for zz in [0.4 + 0.4 * i for i in range(14)]:
            _pw_wall_rod(p, front, (s0 + 0.05, zz), (s0 + 4.45, zz), 0.05, shade(PW_GAS_GREY, 0.84))
        _pw_patch(
            p,
            front,
            [(s0 - 0.2, 6.0), (s0 + 4.7, 6.0), (s0 + 4.7, 6.7), (s0 - 0.2, 6.7)],
            PW_GAS_STEEL,
        )
        for zz in (2.5, 3.8):
            _pw_patch(
                p,
                front,
                [(s0 + 5.4, zz), (s0 + 8.4, zz), (s0 + 8.4, zz + 0.9), (s0 + 5.4, zz + 0.9)],
                shade(PW_GAS_STEEL, 0.9),
            )
            for k in range(1, 4):
                _pw_wall_rod(
                    p,
                    front,
                    (s0 + 5.4, zz + 0.22 * k),
                    (s0 + 8.4, zz + 0.22 * k),
                    0.05,
                    shade(PW_GAS_STEEL, 0.65),
                )
    _pw_patch(p, front, [(11.6, 0.0), (12.6, 0.0), (12.6, 2.2), (11.6, 2.2)], PW_GAS_BLUE)
    _pw_patch(p, end, [(3.0, 0.0), (9.0, 0.0), (9.0, 7.0), (3.0, 7.0)], PW_GAS_GREY)
    for zz in [0.45 + 0.45 * i for i in range(15)]:
        _pw_wall_rod(p, end, (3.05, zz), (8.95, zz), 0.05, shade(PW_GAS_GREY, 0.84))
    _pw_patch(
        p, end, [(1.0, 9.0), (11.0, 9.0), (11.0, 11.5), (1.0, 11.5)], shade(PW_GAS_STEEL, 0.9)
    )
    for zz in (9.4, 9.9, 10.4, 10.9):
        _pw_wall_rod(p, end, (1.05, zz), (10.95, zz), 0.06, shade(PW_GAS_STEEL, 0.6))
    roof = (204, 208, 212)
    _pw_face(
        p,
        [
            (u0 - 0.2, vm, top + 1.2),
            (u1 + 0.2, vm, top + 1.2),
            (u1 + 0.2, v1 + 0.2, top),
            (u0 - 0.2, v1 + 0.2, top),
        ],
        roof,
    )
    _pw_face(
        p,
        [
            (u0 - 0.2, v0 - 0.2, top),
            (u1 + 0.2, v0 - 0.2, top),
            (u1 + 0.2, vm, top + 1.2),
            (u0 - 0.2, vm, top + 1.2),
        ],
        roof,
    )
    for k in range(1, 24):
        uu = u0 + (u1 - u0) * k / 24
        _pw_rod(p, (uu, v0 - 0.2, top), (uu, vm, top + 1.2), 0.05, shade(roof, 0.92))
    _pw_box(
        p,
        u0 + 2.0,
        u1 - 2.0,
        vm - 0.6,
        vm + 0.6,
        top + 1.0,
        top + 1.9,
        shade(PW_GAS_STEEL, 1.1),
        (170, 176, 182),
        edge=0.8,
    )
    for ua in (u0 + 3.0, u0 + 15.0):
        _pw_box(
            p,
            ua,
            ua + 6.0,
            v0 + 0.6,
            v0 + 5.4,
            top + 0.3,
            top + 6.5,
            PW_GAS_PALE,
            shade(PW_GAS_PALE, 1.08),
            edge=0.8,
        )
        hood = Face(AIR_SITE, ua, v0 + 0.6, True)
        for zz in [top + 1.2 + 0.9 * i for i in range(6)]:
            _pw_patch(
                p,
                hood,
                [(0.2, zz), (5.8, zz), (5.8, zz + 0.4), (0.2, zz + 0.4)],
                shade(PW_GAS_PALE, 0.72),
                0.25,
            )
            _pw_wall_rod(
                p, hood, (0.2, zz + 0.42), (5.8, zz + 0.42), 0.08, shade(PW_GAS_PALE, 1.12), 0.3
            )
        _pw_box(
            p,
            ua + 1.6,
            ua + 4.4,
            v0 + 5.4,
            v0 + 8.4,
            top + 0.6,
            top + 4.6,
            PW_GAS_GREY,
            shade(PW_GAS_GREY, 1.06),
            edge=0.8,
        )
        _pw_box(
            p,
            ua + 1.9,
            ua + 4.1,
            v0 + 8.4,
            v0 + 9.6,
            top + 0.6,
            top + 2.6,
            PW_GAS_GREY,
            shade(PW_GAS_GREY, 1.06),
            edge=0.8,
        )
        for uu in (ua + 0.4, ua + 5.6):
            _pw_rod(p, (uu, v0 + 0.5, top + 6.5), (uu, v0 + 0.5, top + 7.5), 0.06, PW_GAS_YELLOW)
        _pw_rod(
            p, (ua + 0.4, v0 + 0.5, top + 7.5), (ua + 5.6, v0 + 0.5, top + 7.5), 0.06, PW_GAS_YELLOW
        )
    su0, su1, sv0, sv1 = u0 - 3.0, u0, v0, v0 + 3.5
    _pw_box(p, su0, su1, sv0, sv1, 0, top + 3.0, PW_GAS_GLASS, (92, 98, 104), edge=0.75, gloss=0.4)
    tower = Face(AIR_SITE, su0, sv0, True)
    for zz in [1.0 + 3.0 * i for i in range(6)]:
        _pw_wall_rod(p, tower, (0, zz), (su1 - su0, zz), 0.16, PW_GAS_WHITE)
    for s in (1.0, 2.0):
        _pw_wall_rod(p, tower, (s, 0), (s, top + 3.0), 0.06, PW_GAS_STEEL)
    _pw_patch(
        p,
        tower,
        [(0, top + 0.8), (su1 - su0, top + 0.8), (su1 - su0, top + 3.0), (0, top + 3.0)],
        PW_GAS_SKY,
    )


def _pw_gas_boiler(p: Painter, u0: float, u1: float, v0: float, v1: float) -> None:
    """A heat recovery boiler: a tall box of grey steel casing stiffened by ribs and girders,
    galleries round it on brackets, a stair zigzagging up its side, its steam drums lying on the
    roof with their safety valves, and the duct over to its stack."""
    top = PW_GAS_BOILER_TOP
    steel, grey = PW_GAS_STEEL, PW_GAS_GREY
    _pw_box(p, u0, u1, v0, v1, 0, top, grey, (178, 184, 190))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    for face, span in ((front, u1 - u0), (side, v1 - v0)):
        s = 0.9
        while s < span - 0.2:
            _pw_wall_rod(p, face, (s, 0.3), (s, top - 0.1), 0.1, shade(grey, 0.9))
            s += 0.9
        for zz in (6.0, 12.0, 18.0, top - 0.3):
            _pw_wall_rod(p, face, (0, zz), (span, zz), 0.3, shade(grey, 0.82))
    for face, span in ((front, u1 - u0), (side, v1 - v0)):
        for s in [span * (k + 0.5) / 5 for k in range(5)]:
            _pw_soot(p, face, s, top - 0.4, 0.5, 4.0, 0.06)
        for zz in (8.0, 14.0, 20.0):
            _pw_soot(p, face, span * 0.5, zz - 0.2, span * 0.9, 1.2, 0.05)
    _pw_patch(
        p,
        front,
        [(0, top - 2.2), (u1 - u0, top - 2.2), (u1 - u0, top - 1.2), (0, top - 1.2)],
        PW_GAS_BLUE,
    )
    _pw_patch(
        p,
        side,
        [(0, top - 2.2), (v1 - v0, top - 2.2), (v1 - v0, top - 1.2), (0, top - 1.2)],
        PW_GAS_BLUE,
    )
    rail = (226, 230, 232)
    for zz in (8.0, 14.0, 20.0):
        _pw_box(p, u1, u1 + 1.2, v0, v1, zz - 0.2, zz, (110, 116, 122), edge=0.8)
        _pw_rod(p, (u1 + 1.2, v0, zz + 1.05), (u1 + 1.2, v1, zz + 1.05), 0.06, rail)
        _pw_rod(p, (u1 + 1.2, v0, zz + 0.55), (u1 + 1.2, v1, zz + 0.55), 0.04, rail)
        for vv in [v0 + 1.5 * i for i in range(int((v1 - v0) / 1.5) + 1)]:
            _pw_rod(p, (u1 + 1.2, vv, zz), (u1 + 1.2, vv, zz + 1.05), 0.05, rail)
        _pw_rod(p, (u0, v0 - 1.2, zz + 1.05), (u1, v0 - 1.2, zz + 1.05), 0.06, rail)
        _pw_box(p, u0, u1, v0 - 1.2, v0, zz - 0.2, zz, (110, 116, 122), edge=0.8)
    for k in range(4):
        za = 2.0 + 6.0 * k if k else 0.0
        zb = 8.0 + 6.0 * k
        if k % 2 == 0:
            a, b = (u1 + 0.6, v0 + 1.0, za), (u1 + 0.6, v0 + 7.0, zb)
        else:
            a, b = (u1 + 0.6, v0 + 7.0, za), (u1 + 0.6, v0 + 1.0, zb)
        _pw_rod(p, a, b, 0.22, (96, 102, 108))
        _pw_rod(p, (a[0] + 0.4, a[1], a[2] + 1.0), (b[0] + 0.4, b[1], b[2] + 1.0), 0.05, rail)
    for vv in (v0 + 3.0, v0 + 8.0):
        _pw_box(
            p, u0 + 0.8, u0 + 1.4, vv - 0.4, vv + 0.4, top, top + 0.8, (120, 124, 128), edge=0.8
        )
        _pw_box(
            p, u1 - 1.4, u1 - 0.8, vv - 0.4, vv + 0.4, top, top + 0.8, (120, 124, 128), edge=0.8
        )
        _pw_pipe(
            p, (u0 + 0.6, vv, top + 1.7), (u1 - 0.6, vv, top + 1.7), 1.0, PW_GAS_WHITE, 0.35, 16
        )
    for uu in (u0 + 2.5, u0 + 4.0, u0 + 5.5):
        _pw_pipe(p, (uu, v0 + 8.0, top + 2.6), (uu, v0 + 8.0, top + 4.8), 0.16, steel, 0.3, 8)
        _pw_turned(
            p,
            uu,
            v0 + 8.0,
            [(top + 4.8, 0.32), (top + 5.8, 0.32)],
            PW_GAS_STEEL,
            gloss=0.3,
            steps=10,
        )
    _pw_rod(p, (u0, v0, top + 1.1), (u1, v0, top + 1.1), 0.06, rail)
    _pw_rod(p, (u1, v0, top + 1.1), (u1, v1, top + 1.1), 0.06, rail)
    for k in range(9):
        _pw_rod(
            p,
            (u0 + (u1 - u0) * k / 8, v0, top),
            (u0 + (u1 - u0) * k / 8, v0, top + 1.1),
            0.05,
            rail,
        )


def _pw_gas_stack(p: Painter, u: float, v: float, r: float, high: float, seed: int) -> None:
    """A tall slim steel stack: welded courses up it, a pale blue band near its top, a
    sampling platform and a ring gallery with a caged ladder between them, warning lights and a
    faint shimmer of vapour over its lip."""
    _pw_box(p, u - r - 0.6, u + r + 0.6, v - r - 0.6, v + r + 0.6, 0, 0.6, PW_GAS_CONCRETE)
    galleries = (round(high * 0.55, 1), high - 6.0)
    rail = (226, 230, 232)
    bands = [
        (0.6, r + 0.15, PW_GAS_WHITE),
        (2.0, r, PW_GAS_WHITE),
        (galleries[0], r, PW_GAS_WHITE),
        (galleries[1], r, PW_GAS_WHITE),
        (high - 4.0, r, PW_GAS_BLUE),
        (high - 2.4, r, PW_GAS_WHITE),
        (high - 0.4, r + 0.08, (176, 182, 188)),
    ]
    for (z0, r0, colour), (z1, r1, _) in pairwise([*bands, (high, r + 0.08, None)]):
        _pw_turned(
            p,
            u,
            v,
            [(z0, r0), (z1, r1)],
            colour,
            cap=(52, 54, 58) if z1 == high else None,
            gloss=0.3,
            steps=22,
        )
        z = z0 + 2.5
        while z < z1 - 0.3 and colour == PW_GAS_WHITE:
            _pw_ring(p, u, v, r + 0.01, z, shade(PW_GAS_WHITE, 0.9), 0.06, 22)
            z += 2.5
        if z1 in galleries:
            ring = r + 0.75
            floor = [
                _pw_at(u + ring * math.cos(t), v + ring * math.sin(t), z1)
                for t in (2 * math.pi * k / 28 for k in range(28))
            ]
            p.polygon(floor, (128, 134, 140), (100, 106, 112))
            for t0, t1 in _pw_round_turns(22):
                _pw_rod(
                    p,
                    (u + ring * math.cos(t0), v + ring * math.sin(t0), z1),
                    (u + ring * math.cos(t1), v + ring * math.sin(t1), z1),
                    0.16,
                    (104, 110, 116),
                )
    for zz in galleries:
        for t0, t1 in _pw_round_turns(22):
            _pw_rod(
                p,
                (u + (r + 0.75) * math.cos(t0), v + (r + 0.75) * math.sin(t0), zz + 1.0),
                (u + (r + 0.75) * math.cos(t1), v + (r + 0.75) * math.sin(t1), zz + 1.0),
                0.06,
                rail,
            )
            _pw_rod(
                p,
                (u + (r + 0.75) * math.cos(t0), v + (r + 0.75) * math.sin(t0), zz),
                (u + (r + 0.75) * math.cos(t0), v + (r + 0.75) * math.sin(t0), zz + 1.0),
                0.04,
                rail,
            )
    rim = r - 0.15
    p.polygon(
        [
            _pw_at(u + rim * math.cos(t) - 0.12, v + rim * math.sin(t) + 0.12, high - 0.02)
            for t in (2 * math.pi * k / 22 for k in range(22))
        ],
        (30, 32, 36),
    )
    t = -math.pi * 0.25
    lu, lv = u + (r + 0.4) * math.cos(t), v + (r + 0.4) * math.sin(t)
    _pw_rod(p, (lu, lv, 0.6), (lu, lv, high - 6.0), 0.14, (118, 124, 130))
    for zz in [3.0 + 1.2 * i for i in range(int((high - 9.0) / 1.2))]:
        _pw_ring(p, lu, lv, 0.45, zz, (196, 200, 204), 0.04, 8)
    for zz in (high * 0.55 + 1.5, high - 0.4):
        x, y = _pw_at(u + r * 0.7, v - r * 0.7, zz)
        p.blob(x - 0.2 * M, y - 0.2 * M, x + 0.2 * M, y + 0.2 * M, (226, 40, 36))
    x, y = _pw_at(u, v, high + 0.5)
    _pw_plume(p, x, y, r * 0.9, PW_GAS_VAPOUR, 0.4, 6.0, 4.0, 5, seed)


def _pw_gas_duct(
    p: Painter, u0: float, u1: float, v_boiler: float, v_stack: float, z0: float, z1: float
) -> None:
    """The exhaust duct from the back of a boiler over to its stack."""
    _pw_box(p, u0, u1, v_boiler, v_stack, z0, z1, PW_GAS_GREY, (182, 188, 194), edge=0.8)
    f = Face(AIR_SITE, u1, v_boiler, False)
    s = 0.8
    while s < v_stack - v_boiler:
        _pw_wall_rod(p, f, (s, z0 + 0.1), (s, z1 - 0.1), 0.1, shade(PW_GAS_GREY, 0.88))
        s += 0.8


def _pw_gas_sphere(p: Painter, u: float, v: float, r: float) -> None:
    """A gas sphere in pale blue on a ring of steel legs braced in crosses, a stair climbing
    to the rail round its crown, and the pipes from its foot."""
    cz = r + 2.4
    legs = 6
    feet = []
    for k in range(legs):
        t = 2 * math.pi * k / legs + 0.3
        foot = (u + r * math.cos(t), v + r * math.sin(t))
        feet.append((t, foot))
    back = [f for f in feet if math.cos(f[0]) - math.sin(f[0]) <= 0]
    near = [f for f in feet if math.cos(f[0]) - math.sin(f[0]) > 0]
    for _, (fu, fv) in back:
        _pw_rod(p, (fu, fv, 0), (fu, fv, cz), 0.36, shade(PW_GAS_STEEL, 0.72))
    _pw_turned(p, u, v, [(0.0, 0.7), (1.0, 0.7)], PW_GAS_STEEL, gloss=0.2, steps=10)
    _pw_pipe(p, (u, v, 0.6), (u + r + 2.5, v - 0.5, 0.6), 0.3, PW_GAS_YELLOW, 0.3, 10)
    _pw_sphere(p, (u, v, cz), r, PW_GAS_PALE, 0.4, 14)
    _pw_ring(p, u, v, r + 0.02, cz, shade(PW_GAS_PALE, 0.86), 0.12, 32)
    round_from_left = sorted(near, key=lambda f: (f[0] + 0.75 * math.pi) % (2 * math.pi))
    for (_, (ua, va)), (_, (ub, vb)) in pairwise(round_from_left):
        _pw_rod(p, (ua, va, 0.3), (ub, vb, cz * 0.7), 0.08, shade(PW_GAS_STEEL, 0.9))
        _pw_rod(p, (ub, vb, 0.3), (ua, va, cz * 0.7), 0.08, shade(PW_GAS_STEEL, 0.9))
    for _, (fu, fv) in near:
        _pw_rod(p, (fu, fv, 0), (fu, fv, cz), 0.4, PW_GAS_STEEL)
        _pw_box(p, fu - 0.4, fu + 0.4, fv - 0.4, fv + 0.4, 0, 0.3, PW_GAS_CONCRETE)
    rail = (236, 238, 240)
    crown = r * 0.42
    _pw_ring(p, u, v, crown, cz + r * 0.91 + 0.9, rail, 0.06, 20)
    for t0, _ in _pw_round_turns(20):
        _pw_rod(
            p,
            (u + crown * math.cos(t0), v + crown * math.sin(t0), cz + r * 0.91),
            (u + crown * math.cos(t0), v + crown * math.sin(t0), cz + r * 0.91 + 0.9),
            0.04,
            rail,
        )
    t = -math.pi * 0.62
    ct, st = math.cos(t), math.sin(t)
    stair = [
        (u + (r + 2.6) * ct, v + (r + 2.6) * st, 0.0),
        (u + (r + 0.45) * ct, v + (r + 0.45) * st, cz),
    ]
    for k in range(1, 7):
        lat = math.radians(66) * k / 6
        rr = (r + 0.45) * math.cos(lat)
        stair.append((u + rr * ct, v + rr * st, cz + (r + 0.45) * math.sin(lat)))
    _pw_path(p, stair, 0.26, (110, 116, 122))
    _pw_path(p, [(q[0], q[1], q[2] + 0.9) for q in stair[1:]], 0.05, rail)
    _pw_rod(p, (stair[0][0], stair[0][1], 0.9), (stair[1][0], stair[1][1], cz + 0.9), 0.05, rail)
    for q in stair[1:]:
        _pw_rod(p, q, (q[0], q[1], q[2] + 0.9), 0.04, rail)


def _pw_gas_receiving(p: Painter) -> None:
    """The gas receiving station: the pipeline rising out of the ground in yellow, through a
    row of valves and filter vessels to the meters, a kiosk, and the pipe on to the spheres and
    the hall on low sleepers."""
    yellow = PW_GAS_YELLOW
    _pw_pipe(p, (5.0, -3.0, 0.0), (5.0, -3.0, 1.2), 0.35, yellow, 0.3, 10)
    _pw_pipe(p, (5.0, -3.0, 1.2), (14.5, -3.0, 1.2), 0.35, yellow, 0.3, 10)
    for uu in (7.0, 9.5, 12.0):
        _pw_box(p, uu - 0.3, uu + 0.3, -3.6, -2.4, 0.0, 0.8, (140, 140, 140), edge=0.8)
        _pw_rod(p, (uu, -3.0, 1.55), (uu, -3.0, 2.4), 0.08, (60, 60, 60))
        x, y = _pw_at(uu, -3.0, 2.5)
        p.blob(x - 0.45 * M, y - 0.15 * M, x + 0.45 * M, y + 0.15 * M, (190, 40, 36))
    for uu in (8.2, 10.8):
        _pw_turned(
            p,
            uu,
            -0.6,
            [(0.0, 0.7), (2.6, 0.7), (3.0, 0.4)],
            PW_GAS_GREY,
            cap=PW_GAS_WHITE,
            gloss=0.35,
            steps=12,
        )
        _pw_pipe(p, (uu, -2.6, 1.2), (uu, -1.2, 1.2), 0.2, yellow, 0.3, 8)
    _pw_box(p, 13.0, 15.8, -1.2, 1.2, 0.0, 2.6, PW_GAS_WHITE, (150, 156, 162), edge=0.8)
    kiosk = Face(AIR_SITE, 13.0, -1.2, True)
    _pw_patch(p, kiosk, [(0.9, 0.0), (1.9, 0.0), (1.9, 2.1), (0.9, 2.1)], PW_GAS_BLUE)
    _pw_patch(p, kiosk, [(0.2, 1.6), (0.7, 1.6), (0.7, 2.2), (0.2, 2.2)], PW_GAS_YELLOW)
    for vv in (-2.0, 0.0, 2.0, 4.0, 6.0):
        _pw_box(p, 15.9, 16.6, vv - 0.15, vv + 0.15, 0.0, 0.4, PW_GAS_CONCRETE, edge=0.85)
    _pw_pipe(p, (14.5, -3.0, 1.2), (16.2, -3.0, 0.6), 0.3, yellow, 0.3, 10)
    _pw_pipe(p, (16.2, -3.0, 0.6), (16.2, PW_GAS_HALL[2], 0.6), 0.3, yellow, 0.3, 10)


def _pw_gas_office(p: Painter) -> None:
    """The control and office block: a crisp two-storey box with a curtain wall of blue glass
    framed in white, a deep white canopy on slim columns over its entrance, and plant on its
    roof behind a screen."""
    u0, u1, v0, v1 = -2.0, 8.5, 24.0, 33.0
    top = 7.6
    _pw_box(p, u0, u1, v0, v1, 0, top, PW_GAS_WHITE, (176, 180, 184))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    for face, span in ((front, u1 - u0), (side, v1 - v0)):
        for z0, z1 in ((0.9, 3.4), (4.4, 6.9)):
            _pw_patch(
                p, face, [(0.6, z0), (span - 0.6, z0), (span - 0.6, z1), (0.6, z1)], PW_GAS_GLASS
            )
            _pw_patch(
                p,
                face,
                [(0.6, z1 - 0.8), (span - 0.6, z1 - 0.8), (span - 0.6, z1), (0.6, z1)],
                PW_GAS_SKY,
            )
            s = 0.6
            while s < span - 0.5:
                _pw_wall_rod(p, face, (s, z0), (s, z1), 0.08, PW_GAS_WHITE)
                s += 1.3
    _pw_box(p, u0 + 2.5, u0 + 7.0, v0 - 2.4, v0, 3.6, 3.95, PW_GAS_WHITE, edge=0.85)
    for uu in (u0 + 2.7, u0 + 6.8):
        _pw_rod(p, (uu, v0 - 2.2, 0), (uu, v0 - 2.2, 3.6), 0.12, PW_GAS_STEEL)
    _pw_box(
        p,
        u0 + 2.0,
        u1 - 2.0,
        v0 + 2.0,
        v1 - 2.0,
        top,
        top + 1.6,
        (160, 166, 172),
        (180, 186, 190),
        edge=0.8,
    )
    f = Face(AIR_SITE, u0 + 2.0, v0 + 2.0, True)
    for zz in (0.4, 0.8, 1.2):
        _pw_wall_rod(p, f, (0.1, top + zz), (u1 - u0 - 4.1, top + zz), 0.06, (130, 136, 142))


def _pw_gas_tank(p: Painter, u: float, v: float, r: float, high: float, colour: RGB) -> None:
    """A water tank of the plant, plain steel in `colour` with a ladder up its side."""
    _pw_turned(p, u, v, [(0.0, r + 0.3), (0.3, r + 0.3)], PW_GAS_CONCRETE, gloss=0.0, steps=24)
    _pw_turned(
        p,
        u,
        v,
        [(0.3, r), (high, r), (high + 0.7, r * 0.2)],
        colour,
        cap=shade(colour, 1.05),
        gloss=0.3,
        steps=26,
    )
    z = 1.6
    while z < high - 0.2:
        _pw_ring(p, u, v, r + 0.01, z, shade(colour, 0.9), 0.06, 26)
        z += 1.6
    t = -math.pi * 0.3
    lu, lv = u + (r + 0.3) * math.cos(t), v + (r + 0.3) * math.sin(t)
    _pw_rod(p, (lu, lv, 0.3), (lu, lv, high + 0.4), 0.1, PW_GAS_STEEL)
    for zz in [1.0 + 1.1 * i for i in range(int(high / 1.1))]:
        _pw_ring(p, lu, lv, 0.4, zz, (200, 204, 208), 0.04, 8)


def _pw_gas_switchyard(p: Painter) -> list[P3]:
    """The two big step-up transformers beside the end of the hall between concrete fire walls,
    their bushings tall and grey, and the switchyard of slim tubular gantries beyond; where the
    outgoing lines leave its gantry."""
    grey = (128, 134, 138)
    wire = (70, 72, 76)
    end = PW_GAS_HALL[1]
    walls = (9.5, 15.0, 20.5)
    for vv in walls[:1]:
        _pw_box(p, 43.0, 50.0, vv - 0.25, vv + 0.25, 0, 7.0, PW_GAS_CONCRETE, edge=0.85)
    tops = []
    for vv in (12.25, 17.75):
        _pw_box(p, 43.0, 50.0, vv - 2.5, vv + 2.5, 0, 0.3, (186, 184, 178))
        tops.append(_pw_transformer(p, 46.0, vv, 3.6, 3.4, 4.6, grey))
        for k in range(3):
            _pw_rod(
                p, (end, vv - 1.0 + k, 9.5), (end + 1.6, vv - 1.0 + k, 9.5), 0.3, (110, 116, 120)
            )
            _pw_wire(p, (end + 1.6, vv - 1.0 + k, 9.5), (44.9 + 0.9 * k, vv - 0.5, 7.3), 0.2, wire)
        _pw_box(p, 43.0, 50.0, vv + 2.5, vv + 3.0, 0, 7.0, PW_GAS_CONCRETE, edge=0.85)
    steel = (172, 178, 184)

    def portal(v: float, ua: float, ub: float, high: float) -> list[P3]:
        for uu in (ua, ub):
            _pw_pipe(p, (uu, v, 0.0), (uu, v, high), 0.3, steel, 0.3, 10)
            _pw_rod(p, (uu, v - 1.4, 0.0), (uu, v - 0.1, high * 0.7), 0.16, steel)
        _pw_pipe(p, (ua - 0.3, v, high - 0.3), (ub + 0.3, v, high - 0.3), 0.3, steel, 0.3, 10)
        hangs = []
        for k in range(3):
            uu = ua + (ub - ua) * (k + 1) / 4
            hangs.append(_pw_insulator(p, (uu, v, high - 0.6), 1.8, (146, 150, 154)))
        return hangs

    g1 = portal(24.5, 44.8, 51.0, 11.0)
    for k in range(3):
        for t in tops:
            _pw_wire(p, t[k], g1[k], 0.3, wire)
    for k in range(3):
        uu = 46.3 + 1.55 * k
        for vv in (27.0, 30.0):
            _pw_box(p, uu - 0.25, uu + 0.25, vv - 0.25, vv + 0.25, 0.0, 1.0, PW_GAS_GREY)
            _pw_post_insulator(p, (uu, vv, 1.0), 2.4, (146, 150, 154))
        _pw_rod(p, (uu, 27.0, 3.4), (uu, 30.0, 3.4), 0.16, (210, 212, 214))
        _pw_wire(p, g1[k], (uu, 27.0, 3.4), 0.3, wire)
    g2 = portal(33.0, 44.4, 50.0, 12.0)
    for k in range(3):
        _pw_wire(p, (46.3 + 1.55 * k, 30.0, 3.4), g2[k], 0.4, wire)
    return g2


def _pw_gas_pipe_rack(p: Painter) -> None:
    """The pipe rack between the boilers and the hall: steel bents carrying insulated steam
    pipes clad in aluminium and the blue feed lines."""
    for uu in (27.0, 29.0):
        for vv in (21.5, 26.0, 30.5, 35.0):
            _pw_rod(p, (uu, vv, 0), (uu, vv, 9.0), 0.24, (120, 126, 132))
    for vv in (21.5, 26.0, 30.5, 35.0):
        _pw_rod(p, (26.6, vv, 9.0), (29.4, vv, 9.0), 0.22, (120, 126, 132))
        _pw_rod(p, (26.6, vv, 6.5), (29.4, vv, 6.5), 0.18, (120, 126, 132))
    for du, z, r, colour in (
        (-0.8, 9.6, 0.55, (214, 218, 222)),
        (0.6, 9.5, 0.4, (214, 218, 222)),
        (-0.6, 7.0, 0.3, PW_GAS_BLUE),
        (0.6, 7.0, 0.3, (214, 218, 222)),
    ):
        _pw_pipe(p, (28.0 + du, 36.0, z), (28.0 + du, 21.0, z), r, colour, 0.4, 12)


def gas_power_plant() -> Sprite:
    """A combined-cycle gas power station filling its cell: a long turbine hall clad in white
    with a pale blue band, the gas turbines' air intakes on its roof, two tall heat recovery
    boilers of grey steel behind it with galleries and stairs, each feeding a tall slim white
    stack banded in blue; two pale blue gas spheres on their legs with the yellow pipe from the
    receiving station, a pipe rack, water tanks, a glass control block with its car park, and
    the big step-up transformers between fire walls with a switchyard of slim tubular gantries,
    its lines going off on a pylon."""
    rng = random.Random(2004)
    p = Painter(72, 110, (36, 80))
    outline = _pw_gas_ground(p, rng)
    u0, u1, v0, v1 = PW_GAS_HALL
    solids = [
        _pw_cube(u0 - 3, u1, v0, v1, 0, PW_GAS_HALL_TOP + 4),
        _pw_cube(-2.0, 8.5, 24.0, 33.0, 0, 8.0),
        _pw_cube(43.0, 50.0, 9.5, 20.5, 0, 7.0),
    ]
    for b0, b1, c0, c1 in PW_GAS_BOILERS:
        solids.append(_pw_cube(b0, b1, c0, c1, 0, PW_GAS_BOILER_TOP + 3))
    for u, v, r, h in PW_GAS_STACKS:
        solids.append(_pw_round_solid(u, v, [(0, r), (h, r)]))
    for u, v, r in PW_GAS_SPHERES:
        solids.append(_pw_round_solid(u, v, [(0, r * 0.7), (r + 2.4, r), (2 * r + 2.4, r * 0.3)]))
    _pw_shadows(p, outline, solids)
    for k, (u, v, h, slim) in enumerate(
        (
            (22.0, 52.0, 7.0, False),
            (40.0, 46.0, 8.0, True),
            (-6.0, 26.0, 7.0, False),
            (-3.0, 38.0, 6.5, False),
            (0.0, 42.0, 7.5, True),
        )
    ):
        if _pw_inside(u, v, 2.0):
            _pw_tree(p, u, v, h, rng, k, slim)
    ends = _pw_pylon(p, 34.0, 50.0, 20.0, (150, 156, 160), ((14.0, 3.0), (17.5, 2.4)))
    _pw_gas_tank(p, 27.5, 47.0, 2.4, 6.5, PW_GAS_PALE)
    _pw_gas_tank(p, 40.0, 40.5, 2.8, 8.0, PW_GAS_WHITE)
    for k, ((_, _, _, c1), (su, sv, sr, sh)) in enumerate(
        zip(PW_GAS_BOILERS, PW_GAS_STACKS, strict=True)
    ):
        _pw_gas_stack(p, su, sv, sr, sh, k)
        _pw_gas_duct(
            p,
            su - 2.0,
            su + 2.0,
            c1,
            sv - sr + 0.2,
            PW_GAS_BOILER_TOP - 6.0,
            PW_GAS_BOILER_TOP - 1.0,
        )
    _pw_gas_office(p)
    b = PW_GAS_BOILERS
    _pw_gas_boiler(p, *b[0])
    _pw_gas_pipe_rack(p)
    _pw_gas_boiler(p, *b[1])
    _pw_gas_sphere(p, *PW_GAS_SPHERES[1])
    _pw_gas_hall(p)
    _pw_gas_receiving(p)
    _pw_gas_sphere(p, *PW_GAS_SPHERES[0])
    g2 = _pw_gas_switchyard(p)
    for k in range(3):
        _pw_wire(
            p, g2[k], ends[2 * k + 1] if 2 * k + 1 < len(ends) else ends[-1], 0.6, (70, 72, 76)
        )
    _pw_mesh_fence(p, (43.0, 22.5), (43.0, 36.0), 2.2, (96, 128, 104))
    _pw_mesh_fence(p, (43.0, 36.0), (52.0, 36.0), 2.2, (96, 128, 104))
    _pw_mesh_fence(p, (4.0, -5.0), (16.0, -5.0), 2.0, (96, 128, 104))
    _pw_mesh_fence(p, (4.0, -5.0), (4.0, 1.5), 2.0, (96, 128, 104))
    for u, v, paint in (
        (20.5, 4.2, (236, 236, 238)),
        (23.2, 4.2, (40, 44, 52)),
        (34.0, 4.2, (150, 156, 164)),
        (36.7, 4.2, (176, 40, 40)),
    ):
        _pw_box(p, u - 0.85, u + 0.85, v - 2.1, v + 2.1, 0.3, 1.0, paint, edge=0.8)
        _pw_box(
            p,
            u - 0.7,
            u + 0.7,
            v - 0.9,
            v + 1.0,
            1.0,
            1.5,
            (60, 76, 92),
            paint,
            edge=0.8,
            gloss=0.3,
        )
        _pw_wheels(p, False, (v - 1.3, v + 1.3), u + 0.8, 0.34)
    _pw_box(p, 28.0, 30.2, 2.6, 7.4, 0.35, 2.6, PW_GAS_WHITE, edge=0.8)
    _pw_face(
        p,
        [(28.2, 2.59, 1.6), (30.0, 2.59, 1.6), (30.0, 2.59, 2.4), (28.2, 2.59, 2.4)],
        (60, 76, 92),
        0.4,
    )
    _pw_patch(
        p,
        Face(AIR_SITE, 30.2, 2.6, False),
        [(1.6, 1.2), (4.6, 1.2), (4.6, 1.5), (1.6, 1.5)],
        PW_GAS_BLUE,
    )
    _pw_wheels(p, False, (3.6, 6.4), 30.15, 0.38)
    for u, v, coat, arm in (
        (14.0, -1.6, (232, 120, 40), 0.0),
        (12.0, 0.4, (232, 120, 40), 0.6),
        (31.0, 7.6, (60, 80, 130), 0.0),
        (42.4, 23.0, (232, 120, 40), 0.0),
        (17.6, 7.2, (60, 80, 130), 0.0),
        (39.0, 7.4, (232, 120, 40), 0.7),
    ):
        _pw_worker(p, u, v, coat, (240, 240, 240), arm=arm)
    for u, v in ((19.0, 1.0), (31.0, 1.0), (43.0, 1.0)):
        _pw_lamp(p, u, v, 6.0, (150, 156, 162))
    return p.sprite()
