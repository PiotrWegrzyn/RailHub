"""Two landmarks filling their whole cell, modelled in metres by the house (parts.METRE): `u`
along the lit walls, `v` back along the shaded ones, the middle of the cell at (22.5, 22.5)."""

import math
import random
from collections.abc import Sequence
from itertools import pairwise

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.aircraft import AIR_MIDDLE, _air_clipped, _air_lit, _air_unit
from railroads.ui.pixel.art.homes import (
    SHADED,
    Face,
    Frame,
    Slope,
    _casement,
    _hall,
    _ledge,
    _pane,
    _rod,
    _shadow,
    _tiles_on,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, along_hex, fineness, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, _bar
from railroads.ui.pixel.art.studio_and_giga import (
    _sg_box,
    _sg_cube,
    _sg_face,
    _sg_shadows,
    _sg_solid,
    _sg_turned,
)

type P3 = tuple[float, float, float]
type UV = tuple[float, float]
type Ground = tuple[float, float, float, float]

M = METRE
PS_SITE = Frame(-45 * M, 0)
# How far the foot of a landmark reaches from the middle of its cell, in painter units: inside
# the railing the game lays round the cell.
PS_HALF = 29.5


# Shared geometry --------------------------------------------------------------------------
def _ps_at(u: float, v: float, z: float = 0.0) -> Point:
    """Where the point (u, v) of the cell's ground, `z` metres up, falls on the sprite."""
    return PS_SITE.at(u, v, z)


def _ps_hex(half: float = PS_HALF) -> list[UV]:
    """The corners (u, v) of a hexagon round the middle of the cell, `half` painter units either
    side of it, its edges along the roads round the cell, from its back corner on clockwise."""
    top = half / math.sqrt(3)
    corners = ((0, -top), (half, -top / 2), (half, top / 2), (0, top), (-half, top / 2))
    corners += ((-half, -top / 2),)
    site = [(22.5 + (x + 2 * y) / (2 * M), 22.5 + (x - 2 * y) / (2 * M)) for x, y in corners]
    return along_hex(site, AIR_MIDDLE)


def _ps_cut(shape: Sequence[UV], half: float = PS_HALF) -> list[UV]:
    """The part of the flat outline `shape` (u, v) inside the hexagon `half` units round the
    middle of the cell."""
    hexagon = _ps_hex(half)
    out: list[P3] = [(u, v, 0.0) for u, v in shape]
    for (u0, v0), (u1, v1) in zip(hexagon, [*hexagon[1:], hexagon[0]], strict=True):

        def keep(q: P3, u0: float = u0, v0: float = v0, u1: float = u1, v1: float = v1) -> float:
            return (v1 - v0) * (q[0] - u0) - (u1 - u0) * (q[1] - v0)

        out = _air_clipped(out, keep)
        if len(out) < 3:
            return []
    return [(q[0], q[1]) for q in out]


def _ps_lay(
    p: Painter,
    shape: Sequence[UV],
    surface: str,
    *,
    kerb: bool = False,
    fray: float = grounds.FRAY,
    seed: int = 0,
    half: float = PS_HALF,
) -> None:
    """`surface` laid over the flat outline `shape` (u, v), kept inside the cell."""
    cut = _ps_cut(shape, half)
    if len(cut) >= 3:
        grounds.lay_ground(p, PS_SITE, cut, surface, kerb=kerb, fray=fray, seed=seed)


def _ps_outline(half: float = PS_HALF + 1.5) -> list[Point]:
    """The hexagon `half` units round the middle of the cell on the sprite, which shadows keep
    to."""
    return [_ps_at(u, v) for u, v in _ps_hex(half)]


def _ps_plane(p: Painter, slope: Slope, colour: RGB, cover: str, rng: random.Random) -> None:
    """A plane of roof lit by the way it faces, with its covering on it, if it faces the eye."""
    au, av = slope.along
    iu, iv = slope.inward
    n = _air_unit((av * slope.pitch, -au * slope.pitch, au * iv - av * iu))
    if n[0] - n[1] + n[2] <= 0:
        return
    tone = _air_lit(colour, n)
    outline = [slope.spot(0, 0), slope.spot(slope.length, 0)]
    outline += [slope.spot(a, b) for a, b in reversed(slope.top)]
    p.polygon([PS_SITE.spot(s) for s in outline], tone, shade(tone, 0.62))
    _tiles_on(p, PS_SITE, slope, tone, cover, rng)


def _ps_normal_up(points: Sequence[P3]) -> P3:
    """The way a flat facet through `points` faces, turned up towards the sky."""
    a, b, c = points[0], points[1], points[2]
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (
        e1[1] * e2[2] - e1[2] * e2[1],
        e1[2] * e2[0] - e1[0] * e2[2],
        e1[0] * e2[1] - e1[1] * e2[0],
    )
    if n[2] < 0:
        n = (-n[0], -n[1], -n[2])
    return _air_unit(n)


def _ps_hip_slopes(
    ground: Ground, base: float, steep: float, inset: float, upper: float
) -> tuple[list[Slope], list[Slope], float]:
    """The planes of a mansard over `ground` from `base` up: its steep lower slopes (front,
    right, back, left) climbing `steep` metres a metre for `inset` metres, a hipped top of pitch
    `upper` over them, and the height of the break between them."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    brk = base + steep * inset
    lower_long = ((0.0, 0.0), (inset, inset), (long - inset, inset), (long, 0.0))
    lower_deep = ((0.0, 0.0), (inset, inset), (deep - inset, inset), (deep, 0.0))
    lower = [
        Slope((u0, v0, base), (1, 0), (0, 1), steep, long, lower_long),
        Slope((u1, v0, base), (0, 1), (-1, 0), steep, deep, lower_deep),
        Slope((u1, v1, base), (-1, 0), (0, -1), steep, long, lower_long),
        Slope((u0, v1, base), (0, -1), (1, 0), steep, deep, lower_deep),
    ]
    il, idp = long - 2 * inset, deep - 2 * inset
    h = min(il, idp) / 2
    top_long = ((0.0, 0.0), (h, h), (il - h, h), (il, 0.0))
    top_deep = ((0.0, 0.0), (h, h), (idp - h, h), (idp, 0.0))
    a0, a1, b0, b1 = u0 + inset, u1 - inset, v0 + inset, v1 - inset
    tops = [
        Slope((a0, b0, brk), (1, 0), (0, 1), upper, il, top_long),
        Slope((a1, b0, brk), (0, 1), (-1, 0), upper, idp, top_deep),
        Slope((a1, b1, brk), (-1, 0), (0, -1), upper, il, top_long),
        Slope((a0, b1, brk), (0, -1), (1, 0), upper, idp, top_deep),
    ]
    return lower, tops, brk


# The royal palace -------------------------------------------------------------------------
PALACE_STUCCO: RGB = (236, 202, 124)
PALACE_TRIM: RGB = (246, 240, 224)
PALACE_PLINTH: RGB = (168, 158, 144)
PALACE_SLATE: RGB = (80, 86, 102)
PALACE_LEAD: RGB = (128, 136, 144)
PALACE_COPPER: RGB = (100, 158, 136)
PALACE_GILT: RGB = (236, 190, 72)
PALACE_GLASS: RGB = (56, 70, 92)
PALACE_STATUE: RGB = (228, 224, 212)
PALACE_IRON: RGB = (34, 36, 40)
PALACE_STANDARD: RGB = (172, 28, 40)

PALACE_CORPS: Ground = (0.0, 32.0, 34.0, 43.0)
PALACE_PAVILION: Ground = (12.1, 19.9, 31.6, 34.6)
PALACE_WINGS: tuple[Ground, Ground] = ((0.0, 6.5, 17.0, 34.0), (25.5, 32.0, 17.0, 34.0))
PALACE_HIGH = 15.0
PALACE_PAVILION_HIGH = 16.4
PALACE_WING_HIGH = 10.0
PALACE_DOME = (16.0, 38.6)


def _palace_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, head: str
) -> None:
    """A tall sash window of the palace in a white stucco frame, under its head: a round arch
    (`arch`), a triangular pediment (`triangle`), a curved one (`segment`), a keystone
    (`key`) or nothing (`plain`)."""
    half = wide / 2
    a = face.at
    if head == "arch":
        ring = [
            a(s + (half + 0.2) * math.cos(t), z1 + (half + 0.2) * math.sin(t))
            for t in np.linspace(0, math.pi, 11)
        ]
        p.polygon(ring, face.tone(PALACE_TRIM))
        glass = [
            a(s + (half - 0.06) * math.cos(t), z1 + (half - 0.06) * math.sin(t))
            for t in np.linspace(0, math.pi, 11)
        ]
        p.polygon(glass, face.tone(shade(PALACE_GLASS, 1.35)))
        _pane(p, face, s - 0.14, s + 0.14, z1 + half - 0.1, z1 + half + 0.25, PALACE_TRIM, 0.04)
    else:
        _pane(p, face, s - half - 0.17, s + half + 0.17, z0 - 0.12, z1 + 0.14, PALACE_TRIM)
    _casement(
        p,
        face,
        s,
        z0,
        z1,
        wide,
        PALACE_STUCCO,
        PALACE_TRIM,
        glass=PALACE_GLASS,
        bars="sash",
        sill=PALACE_TRIM,
    )
    if head == "triangle":
        _ledge(p, face, s - half - 0.3, s + half + 0.3, z1 + 0.42, 0.16, 0.14, PALACE_TRIM)
        p.polygon(
            [
                a(s - half - 0.34, z1 + 0.42, 0.14),
                a(s + half + 0.34, z1 + 0.42, 0.14),
                a(s, z1 + 1.05, 0.14),
            ],
            face.tone(PALACE_TRIM, 1.04),
        )
        p.polygon(
            [
                a(s - half + 0.02, z1 + 0.52, 0.14),
                a(s + half - 0.02, z1 + 0.52, 0.14),
                a(s, z1 + 0.86, 0.14),
            ],
            face.tone(PALACE_TRIM, 0.9),
        )
    elif head == "segment":
        _ledge(p, face, s - half - 0.3, s + half + 0.3, z1 + 0.42, 0.16, 0.14, PALACE_TRIM)
        arc = [
            a(s + (half + 0.34) * math.cos(t), z1 + 0.42 + 0.55 * math.sin(t), 0.14)
            for t in np.linspace(0, math.pi, 9)
        ]
        p.polygon(arc, face.tone(PALACE_TRIM, 1.04))
        inner = [
            a(s + (half + 0.02) * math.cos(t), z1 + 0.52 + 0.32 * math.sin(t), 0.14)
            for t in np.linspace(0, math.pi, 9)
        ]
        p.polygon(inner, face.tone(PALACE_TRIM, 0.9))
    elif head == "key":
        p.polygon(
            [
                a(s - 0.18, z1 + 0.14, 0.05),
                a(s + 0.18, z1 + 0.14, 0.05),
                a(s + 0.12, z1 - 0.3, 0.05),
                a(s - 0.12, z1 - 0.3, 0.05),
            ],
            face.tone(PALACE_TRIM, 1.05),
        )


def _palace_pilaster(p: Painter, face: Face, s: float, z0: float, z1: float, wide: float) -> None:
    """A flat white pilaster up a wall from `z0` to `z1`, with a base and a capital."""
    _pane(p, face, s - wide / 2, s + wide / 2, z0, z1, PALACE_TRIM, 0.08, 0.97)
    edge = s + wide / 2 if face.lit else s - wide / 2
    _rod(p, face, (edge, z0), (edge, z1), 0.06, shade(PALACE_TRIM, 0.8), 0.08)
    _ledge(p, face, s - wide / 2 - 0.1, s + wide / 2 + 0.1, z0 + 0.25, 0.16, 0.25, PALACE_TRIM)
    _ledge(p, face, s - wide / 2 - 0.12, s + wide / 2 + 0.12, z1, 0.18, 0.35, PALACE_TRIM)


def _palace_quoins(p: Painter, face: Face, s: float, z0: float, z1: float) -> None:
    """Rusticated white quoins up a corner of a wall at `s` along it, long and short by turns."""
    z, k = z0, 0
    while z + 0.55 <= z1:
        wide = 0.8 if k % 2 == 0 else 0.5
        lo, hi = (s, s + wide) if s < 0.5 else (s - wide, s)
        _pane(p, face, lo, hi, z + 0.05, z + 0.5, PALACE_TRIM, 0.03)
        z, k = z + 0.55, k + 1


def _palace_walls(
    p: Painter,
    ground: Ground,
    high: float,
    floors: tuple[float, ...],
    faces: Sequence[tuple[bool, Sequence[float]]],
) -> tuple[Face, Face]:
    """A block of the palace in ochre stucco: a stone plinth, a ground floor of banded
    rustication, white string courses between its floors, pilasters between its bays, quoins
    at its corners and a frieze under a deep cornice; its windows in bays at `faces`, for the
    lit wall and then the shaded one: the ground floor's arched, the piano nobile's under
    pediments turn about, any floor above plain."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, PS_SITE, ground, 0, high, PALACE_STUCCO, None)
    rustic = floors[0]
    for face, bays in ((lit, faces[0][1]), (side, faces[1][1])):
        long = u1 - u0 if face.lit else v1 - v0
        _pane(p, face, 0, long, 0, 0.7, PALACE_PLINTH)
        _ledge(p, face, -0.02, long + 0.02, 0.7, 0.1, 0.1, PALACE_PLINTH)
        z = 0.7 + 0.46
        while z < rustic - 0.1:
            _rod(p, face, (0, z), (long, z), 0.06, shade(PALACE_STUCCO, 0.8))
            z += 0.46
        for zf in floors:
            _ledge(p, face, -0.04, long + 0.04, zf, 0.16, 0.24, PALACE_TRIM)
        _pane(p, face, 0, long, high - 1.1, high - 0.45, PALACE_TRIM, k=0.95)
        for s in (0.0, long):
            _palace_quoins(p, face, s, rustic, high - 1.1)
        gaps = [(a + b) / 2 for a, b in pairwise(bays)]
        for s in gaps:
            _palace_pilaster(p, face, s, rustic, high - 1.1, 0.42)
        for k, s in enumerate(bays):
            _palace_window(p, face, s, 1.3, rustic - 1.6, 1.15, "arch")
            nobile = floors[1] if len(floors) > 1 else high - 1.1
            head = "triangle" if k % 2 == 0 else "segment"
            _palace_window(p, face, s, rustic + 0.75, nobile - 1.2, 1.25, head)
            if len(floors) > 1:
                _palace_window(p, face, s, floors[1] + 0.6, high - 1.9, 1.05, "key")
        _ledge(
            p,
            face,
            -0.5 if not face.lit else 0,
            long + (0.5 if face.lit else 0),
            high,
            0.5,
            0.4,
            PALACE_TRIM,
        )
        _shadow(p, face, 0, long, high - 1.2, high - 0.4, 0.16)
    return lit, side


def _palace_statue(p: Painter, u: float, v: float, z: float, pose: int) -> None:
    """A statue of white stone 1.9 m tall on a little pedestal at (u, v, z): a draped figure, an
    arm raised or holding a staff by turns."""
    _sg_box(p, u - 0.3, u + 0.3, v - 0.3, v + 0.3, z, z + 0.55, PALACE_STATUE, edge=0.8)
    x, y = _ps_at(u, v, z + 0.55)
    m = M

    def pt(a: float, b: float) -> Point:
        return x + a * m, y - b * m

    stone, dark = PALACE_STATUE, shade(PALACE_STATUE, 0.74)
    p.polygon([pt(-0.28, 0), pt(0.28, 0), pt(0.2, 1.3), pt(-0.22, 1.3)], stone)
    p.polygon([pt(0.04, 0), pt(0.28, 0), pt(0.2, 1.3), pt(0.04, 1.3)], dark)
    p.blob(*pt(-0.13, 1.62), *pt(0.13, 1.3), shade(stone, 1.04))
    if pose % 2 == 0:
        _bar(p, pt(-0.18, 1.2), pt(-0.42, 1.85), 0.12 * m, stone)
    else:
        _bar(p, pt(0.2, 1.15), pt(0.38, 0.6), 0.12 * m, dark)
        _bar(p, pt(0.4, 0.0), pt(0.4, 1.9), 0.06 * m, dark)


def _palace_balustrade(
    p: Painter, a: P3, b: P3, statues: Sequence[float], rng: random.Random
) -> None:
    """A stone balustrade from `a` to `b` along a cornice: a plinth, a row of balusters and a
    rail, with a statue on a pier at each of `statues` of the way along."""
    (ua, va, z), (ub, vb, _) = a, b
    long = math.hypot(ub - ua, vb - va)
    du, dv = (ub - ua) / long, (vb - va) / long
    lit = abs(du) > abs(dv)
    tone = PALACE_TRIM if lit else shade(PALACE_TRIM, SHADED)
    _bar(p, _ps_at(ua, va, z + 0.1), _ps_at(ub, vb, z + 0.1), 0.2 * M, shade(tone, 0.92))
    t = 0.25
    while t < long:
        q = (ua + du * t, va + dv * t)
        _bar(p, _ps_at(*q, z + 0.15), _ps_at(*q, z + 0.75), 0.13 * M, tone)
        t += 0.32
    _bar(p, _ps_at(ua, va, z + 0.85), _ps_at(ub, vb, z + 0.85), 0.2 * M, shade(tone, 1.04))
    for k, f in enumerate(statues):
        q = (ua + (ub - ua) * f, va + (vb - va) * f)
        _palace_statue(p, q[0], q[1], z + 0.4, k + rng.randrange(2))


def _palace_dormer(p: Painter, face: Face, s: float, base: float, wide: float) -> None:
    """A dormer standing out of a mansard's steep slope: a white stucco front round an arched
    window, a little curved hood over it and lead cheeks back to the slope."""
    a = face.at
    top = base + 1.6
    depth = 0.7
    cheek = s + wide / 2 if face.lit else s - wide / 2
    p.polygon(
        [a(cheek, base), a(cheek, top), a(cheek, top + 0.2, -depth), a(cheek, base + 0.3, -depth)],
        shade(PALACE_LEAD, SHADED if face.lit else 0.96),
    )
    _pane(p, face, s - wide / 2, s + wide / 2, base, top, PALACE_TRIM)
    _pane(p, face, s - wide / 2 + 0.2, s + wide / 2 - 0.2, base + 0.2, top - 0.35, PALACE_GLASS)
    _rod(p, face, (s, base + 0.2), (s, top - 0.35), 0.05, PALACE_TRIM)
    arc = [
        a(s + (wide / 2 + 0.12) * math.cos(t), top + 0.45 * math.sin(t))
        for t in np.linspace(0, math.pi, 9)
    ]
    p.polygon(arc, face.tone(PALACE_TRIM, 1.05))
    p.polygon(
        [*arc[4:], a(s - wide / 2 - 0.12, top, -depth), a(s, top + 0.45, -depth)],
        shade(PALACE_LEAD, 1.08),
    )


def _palace_mansard(
    p: Painter,
    ground: Ground,
    base: float,
    rng: random.Random,
    dormers: Sequence[tuple[bool, Sequence[float]]],
) -> float:
    """A mansard of slate over `ground` from `base` up: steep lower slopes with arched dormers
    at `dormers` along the lit and shaded slopes, a low hipped top of lead-grey slate and a lead
    roll along the break; the height of the break."""
    lower, tops, brk = _ps_hip_slopes(ground, base, 3.0, 1.3, 0.32)
    for slope in (tops[2], tops[3], tops[0], tops[1]):
        _ps_plane(p, slope, shade(PALACE_SLATE, 1.08), "slate", rng)
    for slope in lower[:2]:
        _ps_plane(p, slope, PALACE_SLATE, "slate", rng)
    u0, u1, v0, _ = ground
    for lit, spots in dormers:
        if lit:
            face = Face(PS_SITE, u0, v0 + 0.55, True)
        else:
            face = Face(PS_SITE, u1 - 0.55, v0, False)
        for s in spots:
            _palace_dormer(p, face, s, base + 0.5, 1.2)
    a0, a1 = u0 + 1.3, u1 - 1.3
    b0 = v0 + 1.3
    _bar(p, _ps_at(a0, b0, brk), _ps_at(a1, b0, brk), 0.16 * M, PALACE_LEAD)
    _bar(
        p,
        _ps_at(a1, b0, brk),
        _ps_at(a1, ground[3] - 1.3, brk),
        0.16 * M,
        shade(PALACE_LEAD, SHADED),
    )
    return brk


def _palace_stack(p: Painter, u: float, v: float, z0: float, z1: float) -> None:
    """A chimney stack of ochre stucco with a white moulded cap and three dark flues."""
    _sg_box(p, u - 0.38, u + 0.38, v - 0.7, v + 0.7, z0, z1, PALACE_STUCCO, edge=0.8)
    _sg_box(p, u - 0.5, u + 0.5, v - 0.82, v + 0.82, z1, z1 + 0.25, PALACE_TRIM, edge=0.8)
    for dv in (-0.45, 0.0, 0.45):
        x, y = _ps_at(u, v + dv, z1 + 0.26)
        p.blob(x - 0.13 * M, y - 0.08 * M, x + 0.13 * M, y + 0.08 * M, (52, 46, 44))


def _palace_corps(p: Painter, rng: random.Random) -> None:
    """The corps de logis across the back of the court: three storeys, eleven bays to the court
    and three down its end, a balustrade of statues along its cornice and a slate mansard with
    dormers and chimneys."""
    u0, u1, v0, v1 = PALACE_CORPS
    bays = [16 + 2.6 * k - u0 for k in range(-5, 6)]
    _palace_walls(
        p, PALACE_CORPS, PALACE_HIGH, (5.2, 10.6), ((True, bays), (False, (1.5, 4.5, 7.5)))
    )
    brk = _palace_mansard(
        p,
        (u0 - 0.2, u1 + 0.2, v0 - 0.2, v1 + 0.2),
        PALACE_HIGH + 0.05,
        rng,
        ((True, [b + 0.2 for b in bays if abs(b - 16) > 5]), (False, (1.7, 4.7, 7.7))),
    )
    for u, v in ((4.0, 40.0), (28.0, 40.0), (9.0, 41.0), (23.0, 41.0)):
        _palace_stack(p, u, v, brk - 1.0, brk + 1.9)
    statues = [(16 + 2.6 * k + 1.3 - u0) / (u1 - u0) for k in range(-5, 5) if abs(k + 0.5) > 2]
    _palace_balustrade(p, (u0, v0 - 0.3, PALACE_HIGH), (u1, v0 - 0.3, PALACE_HIGH), statues, rng)
    _palace_balustrade(
        p, (u1 + 0.3, v0, PALACE_HIGH), (u1 + 0.3, v1, PALACE_HIGH), (0.0, 0.5, 1.0), rng
    )


def _palace_pavilion(p: Painter) -> None:
    """The central pavilion jutting into the court: a rusticated base with three arched doors
    up steps, four giant white columns over it carrying an entablature and a pediment with a
    gilt crowned cartouche, statues on its corners and a balcony on its piano nobile."""
    u0, u1, v0, v1 = PALACE_PAVILION
    high = PALACE_PAVILION_HIGH
    long = u1 - u0
    lit, side = _hall(p, PS_SITE, PALACE_PAVILION, 0, high, PALACE_STUCCO, None)
    for face, length in ((lit, long), (side, v1 - v0)):
        _pane(p, face, 0, length, 0, 0.7, PALACE_PLINTH)
        z = 0.7 + 0.46
        while z < 5.1:
            _rod(p, face, (0, z), (length, z), 0.06, shade(PALACE_STUCCO, 0.8))
            z += 0.46
        _ledge(p, face, -0.04, length + 0.04, 5.2, 0.2, 0.3, PALACE_TRIM)
        _pane(p, face, 0, length, high - 1.3, high - 0.5, PALACE_TRIM, k=0.95)
    depth = v1 - v0
    for z0, z1 in ((5.2, high - 1.3),):
        for s in (0.0, depth):
            _palace_quoins(p, side, s, z0, z1)
    _palace_window(p, side, depth / 2, 1.3, 3.6, 1.1, "arch")
    _palace_window(p, side, depth / 2, 6.0, 9.6, 1.15, "segment")
    _palace_window(p, side, depth / 2, 11.6, 13.4, 1.0, "key")
    bays = (long / 2 - 2.6, long / 2, long / 2 + 2.6)
    for s in bays:
        _pane(p, lit, s - 0.85, s + 0.85, 0.7, 3.4, PALACE_TRIM)
        arch = [
            lit.at(s + 0.85 * math.cos(t), 3.4 + 0.85 * math.sin(t))
            for t in np.linspace(0, math.pi, 11)
        ]
        p.polygon(arch, lit.tone(PALACE_TRIM))
        _pane(p, lit, s - 0.65, s + 0.65, 0.7, 3.4, (92, 58, 40))
        inner = [
            lit.at(s + 0.65 * math.cos(t), 3.4 + 0.65 * math.sin(t))
            for t in np.linspace(0, math.pi, 11)
        ]
        p.polygon(inner, lit.tone(shade(PALACE_GLASS, 1.3)))
        _rod(p, lit, (s, 0.8), (s, 3.4), 0.05, (60, 38, 28))
        _palace_window(p, lit, s, 6.3, 10.2, 1.35, "arch" if s == long / 2 else "triangle")
        _palace_window(p, lit, s, 11.6, 13.4, 1.1, "key")
    for s in (0.35, long / 2 - 1.3, long / 2 + 1.3, long - 0.35):
        u = u0 + s
        _sg_turned(
            p,
            u,
            v0 - 0.45,
            [(5.2, 0.42), (5.6, 0.36), (14.3, 0.32), (14.6, 0.48), (15.0, 0.5)],
            PALACE_TRIM,
            gloss=0.05,
            steps=12,
        )
    _ledge(p, lit, -0.2, long + 0.2, 15.1, 0.8, 0.3, PALACE_TRIM)
    _sg_box(p, u0 + 2.0, u1 - 2.0, v0 - 1.0, v0, 5.5, 5.75, PALACE_TRIM, edge=0.8)
    for t in np.linspace(u0 + 2.1, u1 - 2.1, 18):
        _bar(p, _ps_at(t, v0 - 0.95, 5.75), _ps_at(t, v0 - 0.95, 6.5), 0.1 * M, PALACE_TRIM)
    _bar(
        p, _ps_at(u0 + 2.0, v0 - 0.95, 6.6), _ps_at(u1 - 2.0, v0 - 0.95, 6.6), 0.16 * M, PALACE_TRIM
    )
    _ledge(p, lit, -0.3, long + 0.3, high, 0.9, 0.45, PALACE_TRIM)
    apex = high + 2.7
    mid = (u0 + u1) / 2
    for side_u, other in ((u0 - 0.3, u0 - 0.3), (u1 + 0.3, u1 + 0.3)):
        _sg_face(
            p,
            [
                (side_u, v0 - 0.8, high),
                (other, v1 + 1.2, high),
                (mid, v1 + 1.2, apex),
                (mid, v0 - 0.8, apex),
            ],
            PALACE_SLATE,
            edge=0.7,
        )
    front = [(u0 - 0.3, v0 - 0.8, high), (u1 + 0.3, v0 - 0.8, high), (mid, v0 - 0.8, apex)]
    _sg_face(p, front, PALACE_TRIM, edge=0.85)
    inner = [
        (u0 + 0.9, v0 - 0.81, high + 0.35),
        (u1 - 0.9, v0 - 0.81, high + 0.35),
        (mid, v0 - 0.81, apex - 0.55),
    ]
    _sg_face(p, inner, shade(PALACE_STUCCO, 1.02))
    for a, b in ((front[0], front[2]), (front[2], front[1])):
        _bar(p, _ps_at(*a), _ps_at(*b), 0.3 * M, shade(PALACE_TRIM, 1.04))
    cx, cy = _ps_at(mid, v0 - 0.85, high + 1.0)
    p.ellipse(cx - 0.75 * M, cy - 0.6 * M, cx + 0.75 * M, cy + 0.45 * M, PALACE_GILT)
    p.polygon(
        [
            (cx - 0.55 * M, cy - 0.65 * M),
            (cx - 0.55 * M, cy - 1.15 * M),
            (cx - 0.25 * M, cy - 0.9 * M),
            (cx, cy - 1.25 * M),
            (cx + 0.25 * M, cy - 0.9 * M),
            (cx + 0.55 * M, cy - 1.15 * M),
            (cx + 0.55 * M, cy - 0.65 * M),
        ],
        PALACE_GILT,
        shade(PALACE_GILT, 0.7),
    )
    for u, z, pose in ((u0 - 0.1, high, 0), (mid, apex, 1), (u1 + 0.1, high, 2)):
        _palace_statue(p, u, v0 - 0.75, z, pose)
    _sg_box(p, mid - 2.2, mid + 2.2, v0 - 2.6, v0, 0, 0.35, PALACE_PLINTH, edge=0.85)
    _sg_box(p, mid - 2.0, mid + 2.0, v0 - 1.8, v0, 0.35, 0.7, PALACE_PLINTH, edge=0.85)


def _palace_dome(p: Painter) -> None:
    """The dome over the middle of the corps: a drum of white columns round tall windows, a
    copper dome gone green with gilt ribs, a lantern with a gilt ball, and the royal standard
    flying from its pole, crimson with a gold crown."""
    u, v = PALACE_DOME
    z0 = 19.4
    _sg_turned(p, u, v, [(z0, 3.4), (z0 + 3.6, 3.4)], PALACE_STUCCO, gloss=0.05, steps=24)
    for k in range(24):
        a = 2 * math.pi * k / 24
        n = (math.cos(a), math.sin(a), 0.0)
        if n[0] - n[1] <= 0.2:
            continue
        r = 3.43
        if k % 2 == 0:
            quad = [
                (u + r * math.cos(a - 0.07), v + r * math.sin(a - 0.07), z0 + 0.6),
                (u + r * math.cos(a + 0.07), v + r * math.sin(a + 0.07), z0 + 0.6),
                (u + r * math.cos(a + 0.07), v + r * math.sin(a + 0.07), z0 + 2.8),
                (u + r * math.cos(a - 0.07), v + r * math.sin(a - 0.07), z0 + 2.8),
            ]
            p.polygon([_ps_at(*q) for q in quad], _air_lit(PALACE_GLASS, n))
        else:
            q0 = (u + 3.5 * math.cos(a), v + 3.5 * math.sin(a))
            _bar(p, _ps_at(*q0, z0), _ps_at(*q0, z0 + 3.5), 0.24 * M, _air_lit(PALACE_TRIM, n))
    _sg_turned(p, u, v, [(z0 + 3.5, 3.75), (z0 + 3.9, 3.75)], PALACE_TRIM, gloss=0.05, steps=24)
    profile = [(z0 + 3.9 + 4.6 * math.sin(t), 3.55 * math.cos(t)) for t in np.linspace(0, 1.45, 8)]
    _sg_turned(p, u, v, profile, PALACE_COPPER, gloss=0.25, steps=24)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        if math.cos(a) - math.sin(a) <= 0.1:
            continue
        rib = [
            _ps_at(
                u + 3.58 * math.cos(t) * math.cos(a),
                v + 3.58 * math.cos(t) * math.sin(a),
                z0 + 3.9 + 4.62 * math.sin(t),
            )
            for t in np.linspace(0.02, 1.4, 8)
        ]
        for q0, q1 in pairwise(rib):
            _bar(p, q0, q1, 0.12 * M, shade(PALACE_GILT, 0.92))
    top = z0 + 3.9 + 4.6
    _sg_turned(p, u, v, [(top - 0.2, 0.75), (top + 1.4, 0.75)], PALACE_TRIM, gloss=0.05, steps=12)
    _sg_turned(
        p,
        u,
        v,
        [(top + 1.4, 0.95), (top + 1.6, 0.95), (top + 2.3, 0.0)],
        PALACE_COPPER,
        gloss=0.2,
        steps=12,
    )
    x, y = _ps_at(u, v, top + 2.5)
    p.ellipse(x - 0.3 * M, y - 0.3 * M, x + 0.3 * M, y + 0.3 * M, PALACE_GILT)
    pole_top = top + 6.4
    _bar(p, (x, y), _ps_at(u, v, pole_top), 0.1 * M, (230, 226, 216))
    fx, fy = _ps_at(u, v, pole_top - 0.1)
    flag = [
        (fx, fy),
        (fx + 2.6 * M, fy + 0.15 * M),
        (fx + 2.7 * M, fy + 1.75 * M),
        (fx, fy + 1.6 * M),
    ]
    p.polygon(flag, PALACE_STANDARD, shade(PALACE_STANDARD, 0.7))
    p.polygon(
        [flag[0], (fx + 1.3 * M, fy + 0.08 * M), (fx + 1.3 * M, fy + 1.68 * M), flag[3]],
        shade(PALACE_STANDARD, 1.12),
    )
    cx, cy = fx + 1.35 * M, fy + 0.85 * M
    p.polygon(
        [
            (cx - 0.45 * M, cy + 0.3 * M),
            (cx - 0.5 * M, cy - 0.3 * M),
            (cx - 0.2 * M, cy - 0.05 * M),
            (cx, cy - 0.4 * M),
            (cx + 0.2 * M, cy - 0.05 * M),
            (cx + 0.5 * M, cy - 0.3 * M),
            (cx + 0.45 * M, cy + 0.3 * M),
        ],
        PALACE_GILT,
    )


def _palace_wing(p: Painter, ground: Ground, rng: random.Random) -> None:
    """A wing of the palace running forward along the court: two storeys, two bays across its
    end and six down its side, a slate mansard with dormers, and over its end a pediment with a
    round window, statues on its corners and its peak."""
    u0, u1, v0, v1 = ground
    side_bays = [1.5 + 2.8 * k for k in range(6)]
    end_bays = (1.9, 4.6)
    high = PALACE_WING_HIGH
    _palace_walls(p, ground, high, (4.8,), ((True, end_bays), (False, side_bays)))
    _palace_mansard(
        p,
        (u0 - 0.2, u1 + 0.2, v0 - 0.2, v1 + 0.2),
        high + 0.05,
        rng,
        ((False, [b + 0.2 for b in side_bays]),),
    )
    mid = (u0 + u1) / 2
    apex = high + 2.3
    o = v0 - 0.45
    for side_u in (u0 - 0.2, u1 + 0.2):
        _sg_face(
            p,
            [
                (side_u, o, high),
                (side_u, v0 + 1.6, high + 0.2),
                (mid, v0 + 1.6, apex),
                (mid, o, apex),
            ],
            PALACE_SLATE,
            edge=0.7,
        )
    front = [(u0 - 0.2, o, high), (u1 + 0.2, o, high), (mid, o, apex)]
    _sg_face(p, front, PALACE_TRIM, edge=0.85)
    _sg_face(
        p,
        [
            (u0 + 0.7, o - 0.01, high + 0.3),
            (u1 - 0.7, o - 0.01, high + 0.3),
            (mid, o - 0.01, apex - 0.45),
        ],
        shade(PALACE_STUCCO, 1.02),
    )
    for a, b in ((front[0], front[2]), (front[2], front[1])):
        _bar(p, _ps_at(*a), _ps_at(*b), 0.26 * M, shade(PALACE_TRIM, 1.04))
    x, y = _ps_at(mid, o - 0.02, high + 0.95)
    p.ellipse(x - 0.5 * M, y - 0.45 * M, x + 0.5 * M, y + 0.45 * M, PALACE_TRIM)
    p.ellipse(x - 0.32 * M, y - 0.3 * M, x + 0.32 * M, y + 0.3 * M, PALACE_GLASS)
    for u, z, pose in ((u0 - 0.05, high, 0), (mid, apex, 1), (u1 + 0.05, high, 2)):
        _palace_statue(p, u, o + 0.1, z, pose + rng.randrange(2))


PALACE_GATE_V = 15.4
PALACE_GATE = (14.4, 17.6)
PALACE_GILT_LIGHT: RGB = (255, 232, 150)
PALACE_GILT_DARK: RGB = (176, 124, 40)


def _palace_urn(p: Painter, u: float, v: float, z: float, flames: bool) -> None:
    """A gilt urn on a pier top at (u, v, z), with gilt flames rising out of it if `flames`."""
    _sg_turned(
        p,
        u,
        v,
        [(z, 0.22), (z + 0.2, 0.16), (z + 0.45, 0.36), (z + 0.75, 0.3), (z + 0.85, 0.22)],
        PALACE_GILT,
        gloss=0.55,
        steps=12,
    )
    x, y = _ps_at(u, v, z + 0.85)
    if flames:
        p.polygon(
            [
                (x - 0.2 * M, y),
                (x - 0.05 * M, y - 0.7 * M),
                (x + 0.04 * M, y - 0.3 * M),
                (x + 0.14 * M, y - 0.9 * M),
                (x + 0.22 * M, y),
            ],
            PALACE_GILT_LIGHT,
            PALACE_GILT_DARK,
        )
    else:
        p.blob(x - 0.12 * M, y - 0.3 * M, x + 0.12 * M, y - 0.02 * M, PALACE_GILT_LIGHT)


def _palace_pier(p: Painter, u: float, v: float, half: float, high: float, flames: bool) -> None:
    """A pier of white stone `half` metres either way of (u, v) and `high` tall: a plinth,
    banded rustication, a moulded cap, and a gilt urn on it."""
    _sg_box(
        p,
        u - half - 0.08,
        u + half + 0.08,
        v - half - 0.08,
        v + half + 0.08,
        0,
        0.45,
        PALACE_PLINTH,
        edge=0.8,
    )
    _sg_box(p, u - half, u + half, v - half, v + half, 0.45, high - 0.35, PALACE_TRIM, edge=0.82)
    face = Face(PS_SITE, u - half, v - half, True)
    side = Face(PS_SITE, u + half, v - half, False)
    for f in (face, side):
        z = 0.95
        while z < high - 0.6:
            _rod(p, f, (0, z), (2 * half, z), 0.05, shade(PALACE_TRIM, 0.78))
            z += 0.5
    _sg_box(
        p,
        u - half - 0.15,
        u + half + 0.15,
        v - half - 0.15,
        v + half + 0.15,
        high - 0.35,
        high,
        PALACE_TRIM,
        edge=0.78,
    )
    _palace_urn(p, u, v, high, flames)


def _palace_railing(p: Painter, u0: float, u1: float) -> None:
    """A run of wrought-iron railing along the front of the court from `u0` to `u1`: a low stone
    wall, black bars with gilt spear heads, a gilt band of rings along its top and a pier
    midway."""
    v = PALACE_GATE_V
    _sg_box(p, u0, u1, v - 0.25, v + 0.25, 0, 0.55, PALACE_PLINTH, PALACE_TRIM, edge=0.8)
    u = u0 + 0.12
    while u < u1:
        _bar(p, _ps_at(u, v, 0.55), _ps_at(u, v, 2.5), 0.07 * M, PALACE_IRON)
        x, y = _ps_at(u, v, 2.5)
        p.polygon([(x - 0.09 * M, y), (x, y - 0.3 * M), (x + 0.09 * M, y)], PALACE_GILT)
        u += 0.24
    for z in (0.75, 2.2):
        _bar(p, _ps_at(u0, v, z), _ps_at(u1, v, z), 0.07 * M, PALACE_IRON)
    u = u0 + 0.24
    while u < u1 - 0.1:
        x, y = _ps_at(u, v, 1.95)
        p.ellipse(x - 0.11 * M, y - 0.11 * M, x + 0.11 * M, y + 0.11 * M, PALACE_GILT)
        u += 0.48
    _palace_pier(p, (u0 + u1) / 2, v, 0.3, 2.9, False)


def _palace_scroll(p: Painter, x: float, y: float, r: float, turn: float, colour: RGB) -> None:
    """A C-scroll of gilt iron `r` units round (x, y) on the screen, curling from `turn`."""
    points = [
        (
            x + r * (1 - t * 0.5) * math.cos(turn + t * 4.4),
            y + r * (1 - t * 0.5) * math.sin(turn + t * 4.4),
        )
        for t in np.linspace(0, 1, 9)
    ]
    for a, b in pairwise(points):
        _bar(p, a, b, 0.08 * M, colour)


def _palace_gates(p: Painter) -> None:
    """The gilded gates closing the court: two tall piers of white stone crowned with gilt urns
    of flames, two leaves of black wrought iron worked in gilt scrolls with a gilt crowned
    cartouche where they meet, and over them an overthrow of gilt scrollwork rising to a gilt
    crown."""
    v = PALACE_GATE_V
    g0, g1 = PALACE_GATE
    mid = (g0 + g1) / 2
    _palace_pier(p, g0 - 0.45, v, 0.45, 4.4, True)
    for side in (-1, 1):
        a, b = (g0, mid) if side < 0 else (mid, g1)
        _bar(p, _ps_at(a, v, 0.1), _ps_at(b, v, 0.1), 0.12 * M, PALACE_IRON)

        def top(u: float) -> float:
            return 3.1 + 0.55 * math.sin(math.pi * (u - g0) / (g1 - g0))

        u = a + 0.1
        while u < b - 0.05:
            _bar(p, _ps_at(u, v, 0.1), _ps_at(u, v, top(u)), 0.07 * M, PALACE_IRON)
            x, y = _ps_at(u, v, top(u))
            p.polygon([(x - 0.08 * M, y), (x, y - 0.32 * M), (x + 0.08 * M, y)], PALACE_GILT)
            u += 0.2
        rail = [_ps_at(t, v, top(t) - 0.15) for t in np.linspace(a, b, 7)]
        for q0, q1 in pairwise(rail):
            _bar(p, q0, q1, 0.12 * M, PALACE_GILT)
        _bar(p, _ps_at(a, v, 1.0), _ps_at(b, v, 1.0), 0.1 * M, PALACE_GILT)
        for k in range(2):
            cu = a + (b - a) * (0.3 + 0.4 * k)
            x, y = _ps_at(cu, v, 0.55)
            _palace_scroll(p, x, y, 0.32 * M, 0.0 if k else math.pi, PALACE_GILT)
            x, y = _ps_at(cu, v, 2.0)
            _palace_scroll(p, x - 0.15 * M, y, 0.42 * M, math.pi * 0.5, PALACE_GILT)
            _palace_scroll(p, x + 0.15 * M, y, 0.42 * M, -math.pi * 0.5, PALACE_GILT_DARK)
        _bar(
            p,
            _ps_at(b if side < 0 else a, v, 0.1),
            _ps_at(b if side < 0 else a, v, top(mid)),
            0.1 * M,
            PALACE_IRON,
        )
    cx, cy = _ps_at(mid, v, 1.9)
    p.ellipse(cx - 0.45 * M, cy - 0.6 * M, cx + 0.45 * M, cy + 0.6 * M, PALACE_GILT)
    p.ellipse(cx - 0.25 * M, cy - 0.38 * M, cx + 0.25 * M, cy + 0.38 * M, PALACE_GILT_LIGHT)
    arch = [
        _ps_at(u, v, 4.4 + 1.6 * math.sin(math.pi * (u - g0) / (g1 - g0)))
        for u in np.linspace(g0, g1, 11)
    ]
    low = [
        _ps_at(u, v, 3.9 + 0.5 * math.sin(math.pi * (u - g0) / (g1 - g0)))
        for u in np.linspace(g0, g1, 11)
    ]
    for q0, q1 in pairwise(arch):
        _bar(p, q0, q1, 0.12 * M, PALACE_GILT)
    for q0, q1 in pairwise(low):
        _bar(p, q0, q1, 0.1 * M, PALACE_IRON)
    for k, u in enumerate(np.linspace(g0 + 0.5, g1 - 0.5, 4)):
        x, y = _ps_at(u, v, 4.55 + 0.6 * math.sin(math.pi * (u - g0) / (g1 - g0)))
        _palace_scroll(p, x, y, 0.36 * M, math.pi * (0.5 + k), PALACE_GILT)
    x, y = _ps_at(mid, v, 6.1)
    crown = [
        (x - 0.6 * M, y),
        (x - 0.7 * M, y - 0.75 * M),
        (x - 0.35 * M, y - 0.4 * M),
        (x, y - 0.95 * M),
        (x + 0.35 * M, y - 0.4 * M),
        (x + 0.7 * M, y - 0.75 * M),
        (x + 0.6 * M, y),
    ]
    p.polygon(crown, PALACE_GILT, PALACE_GILT_DARK)
    p.polygon([crown[0], crown[1], crown[2], (x, y - 0.2 * M)], PALACE_GILT_LIGHT)
    p.ellipse(x - 0.12 * M, y - 1.2 * M, x + 0.12 * M, y - 0.95 * M, PALACE_GILT_LIGHT)
    _palace_pier(p, g1 + 0.45, v, 0.45, 4.4, True)


def _palace_sentry_box(p: Painter, u: float, v: float) -> None:
    """A sentry box of painted timber 1.3 m square, white panelled in ochre, open to the front,
    under a little bell-shaped roof of copper with a gilt knob."""
    h = 2.6
    _sg_box(p, u - 0.65, u + 0.65, v - 0.65, v + 0.65, 0, h, PALACE_TRIM, edge=0.75)
    lit = Face(PS_SITE, u - 0.65, v - 0.65, True)
    side = Face(PS_SITE, u + 0.65, v - 0.65, False)
    _pane(p, lit, 0.3, 1.0, 0.1, 2.1, (58, 50, 50))
    arc = [
        lit.at(0.65 + 0.35 * math.cos(t), 2.1 + 0.3 * math.sin(t))
        for t in np.linspace(0, math.pi, 7)
    ]
    p.polygon(arc, (58, 50, 50))
    _pane(p, side, 0.2, 1.1, 0.3, 2.2, PALACE_STUCCO)
    _pane(p, side, 0.35, 0.95, 0.45, 2.05, PALACE_TRIM, 0.02, 0.95)
    _sg_box(p, u - 0.78, u + 0.78, v - 0.78, v + 0.78, h, h + 0.18, PALACE_TRIM, edge=0.75)
    _sg_turned(
        p,
        u,
        v,
        [(h + 0.18, 0.8), (h + 0.45, 0.62), (h + 0.85, 0.25), (h + 1.0, 0.0)],
        PALACE_COPPER,
        gloss=0.2,
        steps=12,
    )
    x, y = _ps_at(u, v, h + 1.05)
    p.ellipse(x - 0.1 * M, y - 0.12 * M, x + 0.1 * M, y + 0.06 * M, PALACE_GILT)


def _palace_guard(p: Painter, u: float, v: float) -> None:
    """A palace guard standing at attention at (u, v): a dark blue coat with white cross belts,
    white trousers, a tall black shako with a red plume and a musket with its bayonet fixed."""
    x, y = _ps_at(u, v)
    m = M

    def pt(a: float, b: float) -> Point:
        return x + a * m, y - b * m

    coat, trousers = (40, 52, 112), (232, 230, 222)
    _bar(p, pt(-0.09, 0.0), pt(-0.09, 0.86), 0.17 * m, trousers)
    _bar(p, pt(0.09, 0.0), pt(0.09, 0.86), 0.17 * m, shade(trousers, 0.8))
    p.polygon([pt(-0.18, 0.0), pt(0.0, 0.0), pt(0.0, 0.08), pt(-0.18, 0.08)], (20, 20, 22))
    p.polygon([pt(-0.25, 0.78), pt(0.25, 0.78), pt(0.22, 1.44), pt(-0.22, 1.44)], coat)
    p.polygon([pt(0.05, 0.78), pt(0.25, 0.78), pt(0.22, 1.44), pt(0.05, 1.44)], shade(coat, 0.75))
    _bar(p, pt(-0.2, 1.4), pt(0.2, 0.86), 0.06 * m, (246, 246, 240))
    _bar(p, pt(0.2, 1.4), pt(-0.2, 0.86), 0.06 * m, (246, 246, 240))
    p.polygon([pt(-0.25, 0.9), pt(0.25, 0.9), pt(0.25, 0.8), pt(-0.25, 0.8)], (246, 246, 240))
    p.blob(*pt(-0.12, 1.72), *pt(0.12, 1.44), (226, 186, 152))
    p.polygon([pt(-0.14, 1.64), pt(0.14, 1.64), pt(0.16, 2.12), pt(-0.12, 2.12)], (24, 24, 28))
    p.polygon([pt(-0.17, 2.12), pt(0.19, 2.12), pt(0.19, 2.18), pt(-0.17, 2.18)], PALACE_GILT)
    p.blob(*pt(-0.07, 2.5), *pt(0.07, 2.12), (200, 30, 40))
    _bar(p, pt(0.33, 0.1), pt(0.33, 1.6), 0.07 * m, (96, 66, 44))
    _bar(p, pt(0.33, 1.6), pt(0.33, 2.15), 0.03 * m, (210, 214, 220))


PALACE_BOX: RGB = (50, 94, 44)
PALACE_YEW: RGB = (40, 80, 42)
PALACE_SOIL: RGB = (92, 70, 52)
PALACE_WATER: RGB = (78, 132, 168)
# The parterre: its middle walk along v, the compartments either side of it (u0, u1, v0, v1)
# and the fountain where its walks cross.
PALACE_MID_WALK = (41.3, 43.3)
PALACE_BEDS: tuple[Ground, ...] = (
    (34.8, 41.3, 0.5, 8.0),
    (34.8, 41.3, 10.0, 15.6),
    (43.3, 60.0, 10.0, 15.6),
    (34.8, 41.3, 24.8, 30.4),
    (43.3, 60.0, 24.8, 30.4),
    (34.8, 41.3, 32.4, 38.6),
    (43.3, 60.0, 32.4, 36.4),
)
PALACE_FOUNTAIN = (42.3, 20.2)


def _palace_inset(shape: Sequence[UV], d: float) -> list[UV]:
    """The convex outline `shape` (u, v) with every edge moved `d` metres in."""
    ring = list(zip(shape, [*shape[1:], shape[0]], strict=True))
    turn = 1.0 if sum(a[0] * b[1] - b[0] * a[1] for a, b in ring) > 0 else -1.0
    lines = []
    for (u0, v0), (u1, v1) in ring:
        long = math.hypot(u1 - u0, v1 - v0)
        if long < 1e-6:
            continue
        nu, nv = -turn * (v1 - v0) / long, turn * (u1 - u0) / long
        lines.append(((u0 + nu * d, v0 + nv * d), (u1 - u0, v1 - v0)))
    out = []
    for (pa, da), (pb, db) in zip([lines[-1], *lines[:-1]], lines, strict=True):
        cross = da[0] * db[1] - da[1] * db[0]
        if abs(cross) < 1e-9:
            out.append(pb)
            continue
        t = ((pb[0] - pa[0]) * db[1] - (pb[1] - pa[1]) * db[0]) / cross
        out.append((pa[0] + da[0] * t, pa[1] + da[1] * t))
    return out


def _palace_beds() -> list[list[UV]]:
    """The compartments of the parterre (u, v): the map's grass inside box hedges, between the
    gravel walks, kept off the walk round the garden's rim."""
    beds = []
    for u0, u1, v0, v1 in PALACE_BEDS:
        bed = _ps_cut([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], PS_HALF - 1.7)
        if len(bed) >= 3:
            beds.append(bed)
    return beds


def _palace_clear(p: Painter, shape: Sequence[UV]) -> None:
    """Clears what is drawn over the flat outline `shape` (u, v), so the map's grass shows."""
    k = fineness()
    ax, ay = p.anchor
    hole = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(hole).polygon(
        [(ax + x * k, ay + y * k) for x, y in (_ps_at(u, v) for u, v in shape)], fill=255
    )
    p.image.putalpha(ImageChops.subtract(p.image.getchannel("A"), hole))


def _palace_hedge(p: Painter, a: UV, b: UV, high: float = 0.45, wide: float = 0.34) -> None:
    """A clipped box hedge from `a` to `b`, `high` tall and `wide` across, its top lit and
    flecked with the light on its leaves."""
    (ua, va), (ub, vb) = a, b
    long = math.hypot(ub - ua, vb - va)
    if long < 0.05:
        return
    nu, nv = -(vb - va) / long * wide / 2, (ub - ua) / long * wide / 2
    foot = [(ua + nu, va + nv), (ub + nu, vb + nv), (ub - nu, vb - nv), (ua - nu, va - nv)]
    low = [(u, v, 0.0) for u, v in foot]
    top = [(u, v, high) for u, v in foot]
    _sg_solid(p, low, top, PALACE_BOX, shade(PALACE_BOX, 1.25), edge=0.8)
    steps = max(1, int(long / 0.6))
    for k in range(steps):
        t = (k + 0.5) / steps
        x, y = _ps_at(ua + (ub - ua) * t, va + (vb - va) * t, high)
        p.blob(x - 0.1 * M, y - 0.08 * M, x + 0.06 * M, y + 0.02 * M, shade(PALACE_BOX, 1.5))


def _palace_ring(p: Painter, shape: Sequence[UV]) -> None:
    """Box hedges round the outline `shape`, the far sides first."""
    sides = list(zip(shape, [*shape[1:], shape[0]], strict=True))
    sides.sort(key=lambda s: (s[0][0] + s[1][0]) - (s[0][1] + s[1][1]))
    for a, b in sides:
        _palace_hedge(p, a, b)


def _palace_inside(q: UV, shape: Sequence[UV]) -> bool:
    """Whether the point `q` (u, v) lies inside the convex outline `shape`."""
    sides = [
        (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        for a, b in zip(shape, [*shape[1:], shape[0]], strict=True)
    ]
    return all(s >= 0 for s in sides) or all(s <= 0 for s in sides)


def _palace_broderie(p: Painter, bed: Sequence[UV], rng: random.Random) -> None:
    """A compartment of the parterre worked inside its hedge: a border of flowers in red,
    white, yellow and mauve on dark earth, and within it box clipped low into an oval and a
    C-scroll curling towards each corner."""
    border = _palace_inset(bed, 0.75)
    flowers = ((214, 52, 60), (246, 244, 236), (236, 196, 64), (198, 96, 170))
    for (ua, va), (ub, vb) in zip(border, [*border[1:], border[0]], strict=True):
        long = math.hypot(ub - ua, vb - va)
        if long < 0.3:
            continue
        _bar(p, _ps_at(ua, va), _ps_at(ub, vb), 0.6 * M, PALACE_SOIL)
        count = max(1, int(long / 0.42))
        for k in range(count):
            t = (k + 0.5) / count
            x, y = _ps_at(ua + (ub - ua) * t, va + (vb - va) * t, 0.12)
            colour = flowers[rng.randrange(len(flowers))]
            p.blob(x - 0.17 * M, y - 0.15 * M, x + 0.17 * M, y + 0.1 * M, colour)
    inner = _palace_inset(bed, 1.6)
    us = [u for u, _ in inner]
    vs = [v for _, v in inner]
    if max(us) - min(us) < 2.0 or max(vs) - min(vs) < 2.0:
        return
    cu, cv = sum(us) / len(us), sum(vs) / len(vs)
    ru = min(cu - min(us), max(us) - cu) * 0.5
    rv = min(cv - min(vs), max(vs) - cv) * 0.5
    oval = [(cu + ru * math.cos(t), cv + rv * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)]
    box = shade(PALACE_BOX, 0.92)
    for a, b in pairwise(oval):
        _bar(p, _ps_at(*a, 0.2), _ps_at(*b, 0.2), 0.34 * M, box)
    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        hub = (cu + su * ru * 1.55, cv + sv * rv * 1.55)
        if not _palace_inside(hub, inner):
            continue
        start = math.atan2(-sv, -su)
        curl = [
            (
                hub[0] + ru * 0.6 * (1 - t * 0.55) * math.cos(start + t * 4.2 * su * sv),
                hub[1] + rv * 0.6 * (1 - t * 0.55) * math.sin(start + t * 4.2 * su * sv),
            )
            for t in np.linspace(0, 1, 10)
        ]
        for a, b in pairwise(curl):
            _bar(p, _ps_at(*a, 0.2), _ps_at(*b, 0.2), 0.3 * M, box)
    x, y = _ps_at(cu, cv, 0.2)
    p.blob(x - 0.3 * M, y - 0.22 * M, x + 0.3 * M, y + 0.16 * M, (214, 52, 60))


def _palace_yew(p: Painter, u: float, v: float, high: float) -> None:
    """A yew clipped into a tall cone `high` metres tall at (u, v), its lit side catching the
    light in flecks."""
    r = high * 0.24
    _sg_turned(
        p,
        u,
        v,
        [(0.0, r * 0.55), (0.25, r), (high * 0.5, r * 0.62), (high, 0.0)],
        PALACE_YEW,
        gloss=0.0,
        steps=14,
    )
    x, y = _ps_at(u, v)
    for k in range(7):
        h = high * (0.16 + 0.1 * k)
        w = r * (1 - h / high) * (0.75 - 0.3 * (k % 2))
        p.blob(
            x - w * M - 0.09 * M,
            y - h * M - 0.07 * M,
            x - w * M + 0.09 * M,
            y - h * M + 0.07 * M,
            shade(PALACE_YEW, 1.4),
        )


def _palace_fountain(p: Painter, u: float, v: float) -> None:
    """The garden's fountain: a round basin of white stone 3.4 m round full of water, a
    pedestal in its middle carrying two shallow bowls one over the other, and a jet rising out of
    the top one, falling back in a white veil."""
    rim = 3.4
    _sg_turned(p, u, v, [(0.0, rim), (0.55, rim)], PALACE_TRIM, gloss=0.05, steps=28)
    water = [
        _ps_at(u + (rim - 0.3) * math.cos(t), v + (rim - 0.3) * math.sin(t), 0.45)
        for t in np.linspace(0, 2 * math.pi, 29)
    ]
    p.polygon(water, PALACE_WATER)
    for k, r in enumerate((2.3, 1.5)):
        ring = [
            _ps_at(u + r * math.cos(t), v + r * math.sin(t), 0.46)
            for t in np.linspace(0, 2 * math.pi, 25)
        ]
        for a, b in pairwise(ring[2 + k * 3 : 12 + k * 2]):
            _bar(p, a, b, 0.07 * M, shade(PALACE_WATER, 1.3))
    _sg_turned(
        p,
        u,
        v,
        [(0.4, 0.45), (1.6, 0.32), (1.7, 1.25), (1.9, 1.35)],
        PALACE_TRIM,
        gloss=0.05,
        steps=16,
    )
    _sg_turned(
        p,
        u,
        v,
        [(1.9, 0.25), (2.7, 0.2), (2.75, 0.7), (2.9, 0.75)],
        PALACE_TRIM,
        gloss=0.05,
        steps=14,
    )
    x, y = _ps_at(u, v, 2.9)
    jet = (226, 240, 250)
    p.glaze(
        [
            (x - 0.1 * M, y),
            (x - 0.05 * M, y - 2.2 * M),
            (x + 0.05 * M, y - 2.2 * M),
            (x + 0.1 * M, y),
        ],
        jet,
        0.85,
    )
    for side in (-1, 1):
        veil = [
            (x, y - 2.1 * M),
            (x + side * 0.55 * M, y - 1.4 * M),
            (x + side * 0.8 * M, y - 0.2 * M),
            (x + side * 0.55 * M, y - 0.3 * M),
            (x + side * 0.35 * M, y - 1.2 * M),
        ]
        p.glaze(veil, jet, 0.5)
    bx, by = _ps_at(u, v, 1.9)
    p.glaze(
        [
            (bx - 1.35 * 1.41 * M, by),
            (bx - 1.2 * 1.41 * M, by + 0.8 * M),
            (bx + 1.2 * 1.41 * M, by + 0.8 * M),
            (bx + 1.35 * 1.41 * M, by),
        ],
        jet,
        0.35,
    )


def _palace_plinth_statue(p: Painter, u: float, v: float, pose: int) -> None:
    """A statue of white stone on a tall pedestal at (u, v), as along a garden walk."""
    _sg_box(p, u - 0.5, u + 0.5, v - 0.5, v + 0.5, 0, 0.25, PALACE_PLINTH, edge=0.8)
    _sg_box(p, u - 0.4, u + 0.4, v - 0.4, v + 0.4, 0.25, 1.3, PALACE_TRIM, edge=0.8)
    _sg_box(p, u - 0.48, u + 0.48, v - 0.48, v + 0.48, 1.3, 1.45, PALACE_TRIM, edge=0.8)
    _palace_statue(p, u, v, 1.45, pose)


def _palace_garden(rng: random.Random) -> list[tuple[float, str, tuple]]:
    """What stands in the parterre beside the palace, each with how near the eye it stands:
    compartments of the map's grass in low box hedges, each bordered with flowers and worked with
    box scrolls, a fountain where the walks cross, clipped yew cones along the middle walk and
    round the fountain, and statues on pedestals."""
    things: list[tuple[float, str, tuple]] = []
    for bed in _palace_beds():
        us = [u for u, _ in bed]
        vs = [v for _, v in bed]
        things.append(((min(us) + max(us)) / 2 - (min(vs) + max(vs)) / 2 - 3, "bed", (bed, rng)))
    w0, w1 = PALACE_MID_WALK
    for v in (0.9, 7.6, 10.4, 15.2, 25.2, 30.0, 32.8, 38.2):
        things.append((w0 - 0.3 - v, "yew", (w0 - 0.4, v)))
        if v > 9:
            things.append((w1 + 0.4 - v, "yew", (w1 + 0.4, v)))
    fu, fv = PALACE_FOUNTAIN
    things.append((fu - fv, "fountain", (fu, fv)))
    for k, (du, dv) in enumerate(((-5.2, -2.6), (5.2, -2.6), (-5.2, 2.6), (5.2, 2.6))):
        things.append((fu + du - fv - dv, "statue", (fu + du, fv + dv, k)))
    for u, v in ((36.4, 20.2), (48.2, 20.2), (35.6, 40.6), (40.4, 40.6)):
        things.append((u - v, "yew", (u, v)))
    return things


PALACE_LIME: RGB = (66, 112, 50)
PALACE_BARK: RGB = (84, 66, 52)


def _palace_lime(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A lime tree 9 m tall at (u, v), as they stand in rows along a palace avenue: a straight
    trunk under a tall oval crown of dense tufts, lit on the left and dark on the right."""
    x, y = _ps_at(u, v)
    p.blob(x - 1.4 * M, y - 0.5 * M, x + 2.4 * M, y + 0.8 * M, (30, 46, 28), 80)
    _bar(p, (x, y), (x, y - 4.2 * M), 0.32 * M, PALACE_BARK)
    _bar(p, (x - 0.06 * M, y), (x - 0.06 * M, y - 4.2 * M), 0.1 * M, shade(PALACE_BARK, 1.3))
    cx, cy = x, y - 6.2 * M
    rx, ry = 1.9 * M, 2.9 * M
    p.blob(cx - rx, cy - ry, cx + rx, cy + ry, shade(PALACE_LIME, 0.7))
    for _ in range(22):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.15, 0.78)
        bx, by = cx + rx * d * math.cos(a), cy + ry * d * math.sin(a)
        q = rx * rng.uniform(0.26, 0.38)
        lit = -(bx - cx) / rx - (by - cy) / ry
        tone = 1.3 if lit > 0.45 else 1.06 if lit > -0.25 else 0.84
        p.blob(bx - q, by - q * 0.9, bx + q, by + q * 0.9, shade(PALACE_LIME, tone))
    for _ in range(6):
        a, d = rng.uniform(3.4, 4.6), rng.uniform(0.45, 0.8)
        bx, by = cx + rx * d * math.cos(a), cy + ry * d * math.sin(a)
        q = rx * 0.13
        p.blob(bx - q, by - q, bx + q, by + q, shade(PALACE_LIME, 1.5))


def _palace_orange(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """An orange tree in a Versailles box: a square planter of white panels in a dark green
    frame with ball finials, a short trunk and a round clipped crown hung with oranges."""
    green = (44, 74, 58)
    r = 0.5
    _sg_box(p, u - r, u + r, v - r, v + r, 0.0, 0.95, green, edge=0.8)
    lit = Face(PS_SITE, u - r, v - r, True)
    side = Face(PS_SITE, u + r, v - r, False)
    for face in (lit, side):
        _pane(p, face, 0.12, 2 * r - 0.12, 0.15, 0.82, PALACE_TRIM)
    for du, dv in ((-r, -r), (r, -r), (r, r)):
        x, y = _ps_at(u + du, v + dv, 1.0)
        p.blob(x - 0.09 * M, y - 0.12 * M, x + 0.09 * M, y + 0.04 * M, green)
    x, y = _ps_at(u, v, 0.95)
    _bar(p, (x, y), (x, y - 0.75 * M), 0.12 * M, PALACE_BARK)
    cy = y - 1.45 * M
    leaf = (52, 96, 46)
    p.blob(x - 0.78 * M, cy - 0.75 * M, x + 0.78 * M, cy + 0.7 * M, shade(leaf, 0.85))
    p.blob(x - 0.7 * M, cy - 0.72 * M, x + 0.35 * M, cy + 0.35 * M, leaf)
    p.blob(x - 0.55 * M, cy - 0.65 * M, x - 0.05 * M, cy - 0.15 * M, shade(leaf, 1.3))
    for _ in range(5):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.2, 0.6)
        ox, oy = x + d * 0.75 * M * math.cos(a), cy + d * 0.7 * M * math.sin(a)
        p.blob(ox - 0.11 * M, oy - 0.11 * M, ox + 0.11 * M, oy + 0.11 * M, (240, 146, 36))


def _palace_lamp(p: Painter, u: float, v: float) -> None:
    """A cast-iron candelabrum 4.6 m tall at (u, v): a stone base, a fluted black post, and three
    lanterns on scrolled arms."""
    _sg_box(p, u - 0.35, u + 0.35, v - 0.35, v + 0.35, 0.0, 0.6, PALACE_PLINTH, edge=0.8)
    _sg_turned(
        p,
        u,
        v,
        [(0.6, 0.18), (1.2, 0.1), (3.9, 0.08), (4.0, 0.14)],
        PALACE_IRON,
        gloss=0.3,
        steps=10,
    )
    lamp = (252, 236, 170)
    for du, dv, z in ((-0.55, 0.0, 4.0), (0.55, 0.0, 4.0), (0.0, 0.0, 4.35)):
        x, y = _ps_at(u + du, v + dv, z)
        if du:
            cx, cy = _ps_at(u, v, z - 0.15)
            _bar(p, (cx, cy), (x, y + 0.15 * M), 0.06 * M, PALACE_IRON)
        p.polygon(
            [
                (x - 0.17 * M, y),
                (x + 0.17 * M, y),
                (x + 0.12 * M, y + 0.42 * M),
                (x - 0.12 * M, y + 0.42 * M),
            ],
            lamp,
            PALACE_IRON,
        )
        p.polygon([(x - 0.2 * M, y), (x + 0.2 * M, y), (x, y - 0.22 * M)], PALACE_IRON)


def _palace_person(
    p: Painter, u: float, v: float, coat: RGB, kind: str, hat: RGB = (30, 28, 32)
) -> None:
    """Someone of the 1850s at (u, v): a gentleman in a tail coat and a top hat, or a lady in a
    wide crinoline skirt, a shawl and a bonnet."""
    x, y = _ps_at(u, v)
    m = M

    def pt(a: float, b: float) -> Point:
        return x + a * m, y - b * m

    if kind == "lady":
        p.polygon([pt(-0.5, 0.0), pt(0.5, 0.0), pt(0.18, 1.0), pt(-0.18, 1.0)], coat)
        p.polygon([pt(0.12, 0.0), pt(0.5, 0.0), pt(0.18, 1.0), pt(0.06, 1.0)], shade(coat, 0.78))
        p.polygon(
            [pt(-0.2, 0.95), pt(0.2, 0.95), pt(0.17, 1.45), pt(-0.17, 1.45)], shade(coat, 1.12)
        )
        p.blob(*pt(-0.12, 1.73), *pt(0.12, 1.45), (230, 192, 160))
        p.blob(*pt(-0.17, 1.82), *pt(0.15, 1.52), hat)
        return
    _bar(p, pt(-0.09, 0.0), pt(-0.09, 0.85), 0.16 * m, (60, 58, 62))
    _bar(p, pt(0.09, 0.0), pt(0.09, 0.85), 0.16 * m, (44, 42, 46))
    p.polygon([pt(-0.24, 0.55), pt(0.24, 0.55), pt(0.22, 1.45), pt(-0.22, 1.45)], coat)
    p.polygon([pt(0.05, 0.55), pt(0.24, 0.55), pt(0.22, 1.45), pt(0.05, 1.45)], shade(coat, 0.75))
    p.blob(*pt(-0.12, 1.72), *pt(0.12, 1.44), (230, 192, 160))
    p.polygon([pt(-0.2, 1.66), pt(0.2, 1.66), pt(0.2, 1.71), pt(-0.2, 1.71)], hat)
    p.polygon([pt(-0.12, 1.7), pt(0.12, 1.7), pt(0.13, 2.05), pt(-0.11, 2.05)], hat)


def _palace_ground(p: Painter) -> None:
    """The ground of the palace: flagstones in the court inside a kerb, setts over the place
    before the gates and a gravel avenue out to the road, and the gravel of the garden with its
    beds cleared to the grass."""
    _ps_lay(p, [(6.5, 15.4), (25.5, 15.4), (25.5, 34), (6.5, 34)], "flagstones", kerb=True, seed=1)
    place = [(3, 15.4), (29, 15.4), (29, 10), (22, 5), (10, 5), (3, 10)]
    _ps_lay(p, place, "setts", kerb=True, seed=2)
    _ps_lay(p, [(13, -12), (19, -12), (19, 5.2), (13, 5.2)], "gravel", kerb=True, seed=3)
    _ps_lay(p, [(32.3, -10), (70, -10), (70, 70), (32.3, 70)], "gravel", kerb=True, seed=4)
    for bed in _palace_beds():
        _palace_clear(p, bed)


def _palace_front(rng: random.Random) -> list[tuple[float, str, tuple]]:
    """What stands before the palace, each with how near the eye it stands: sentry boxes and
    guards at the gates, candelabra and orange trees in their boxes round the place, people of
    the court and of the town, the avenue of clipped limes out to the road and a grove of them in
    the corner beside the left wing."""
    things: list[tuple[float, str, tuple]] = []
    for u in (11.6, 20.4):
        things.append((u - PALACE_GATE_V + 1.4, "sentry", (u, PALACE_GATE_V - 1.4)))
        things.append((u + 1.0 - PALACE_GATE_V + 2.3, "guard", (u + 1.0, PALACE_GATE_V - 2.3)))
    for u, v in ((4.2, 14.4), (27.8, 14.4), (12.2, 5.9), (19.8, 5.9)):
        things.append((u - v, "lamp", (u, v)))
    for u, v in ((4.0, 11.4), (6.2, 8.9), (8.4, 6.8), (28.0, 11.4), (25.8, 8.9), (23.6, 6.8)):
        things.append((u - v, "orange", (u, v, rng)))
    for v in (2.2, -0.9, -4.0):
        for u in (11.2, 20.8):
            things.append((u - v, "lime", (u, v, rng)))
    for u, v in ((-4.2, 12.6), (-1.0, 9.4), (2.2, 6.2), (-5.8, 17.0), (-2.6, 13.8)):
        things.append((u - v, "lime", (u, v, rng)))
    people = (
        (8.2, 11.4, (120, 64, 90), "lady", (236, 226, 206)),
        (8.9, 11.0, (36, 36, 44), "gentleman", (30, 28, 32)),
        (22.6, 9.6, (70, 60, 52), "gentleman", (30, 28, 32)),
        (24.2, 12.6, (88, 126, 160), "lady", (240, 232, 214)),
        (15.4, 0.6, (150, 120, 70), "lady", (230, 214, 180)),
        (16.4, 0.2, (48, 50, 64), "gentleman", (30, 28, 32)),
        (14.8, 8.4, (52, 66, 60), "gentleman", (30, 28, 32)),
    )
    for u, v, coat, kind, hat in people:
        things.append((u - v, "person", (u, v, coat, kind, hat)))
    return things


def royal_palace() -> Sprite:
    """A Baroque royal palace of the 1850s filling its cell: a long symmetrical palace of ochre
    stucco with white dressings round a cour d'honneur, a corps de logis of three storeys with a
    pedimented central pavilion of giant columns under a copper dome flying the royal standard,
    two wings of two storeys forward along the court, slate mansards with dormers, rows of tall
    windows under pediments and statues along the balustrades; the court of flagstones closed by
    gilded wrought-iron gates with sentry boxes and guards, a place of setts before them with
    candelabra and orange trees in boxes, an avenue of clipped limes out to the road, and beside
    the palace a parterre of box hedges, scrolls and flowers round a fountain, with yew cones and
    statues along its gravel walks."""
    rng = random.Random(1715)
    p = Painter(70, 100, (35, 70))
    _palace_ground(p)
    solids = [_sg_cube(*PALACE_CORPS, 0, 20), *(_sg_cube(*w, 0, 13.5) for w in PALACE_WINGS)]
    _sg_shadows(p, _ps_outline(), solids)
    _palace_corps(p, rng)
    _palace_pavilion(p)
    _palace_dome(p)
    _palace_wing(p, PALACE_WINGS[0], rng)
    _palace_plinth_statue(p, 16.0, 24.2, 1)
    for u, v, coat, kind in (
        (9.6, 24.0, (40, 52, 112), "gentleman"),
        (10.4, 23.4, (176, 150, 196), "lady"),
        (12.6, 19.4, (60, 44, 40), "gentleman"),
    ):
        _palace_person(p, u, v, coat, kind, (236, 226, 206) if kind == "lady" else (30, 28, 32))
    _palace_wing(p, PALACE_WINGS[1], rng)
    _palace_railing(p, PALACE_WINGS[0][1], PALACE_GATE[0] - 0.9)
    _palace_railing(p, PALACE_GATE[1] + 0.9, PALACE_WINGS[1][0])
    _palace_gates(p)
    draw = {
        "sentry": _palace_sentry_box,
        "guard": _palace_guard,
        "lamp": _palace_lamp,
        "orange": _palace_orange,
        "lime": _palace_lime,
        "person": _palace_person,
        "bed": lambda p, bed, rng: (_palace_ring(p, bed), _palace_broderie(p, bed, rng)),
        "yew": lambda p, u, v: _palace_yew(p, u, v, 3.0),
        "fountain": _palace_fountain,
        "statue": _palace_plinth_statue,
    }
    things = _palace_front(rng) + _palace_garden(rng)
    things.sort(key=lambda t: t[0])
    for _, kind, args in things:
        draw[kind](p, *args)
    return p.sprite()


# The spa resort ---------------------------------------------------------------------------
SPA_WHITE: RGB = (244, 240, 228)
SPA_TRIM: RGB = (252, 250, 242)
SPA_PLINTH: RGB = (176, 170, 158)
SPA_SLATE: RGB = (100, 108, 120)
SPA_ZINC: RGB = (150, 160, 164)
SPA_COPPER: RGB = (112, 166, 146)
SPA_IRON: RGB = (238, 236, 226)
SPA_GLASS: RGB = (60, 76, 96)
SPA_GILT: RGB = (230, 192, 92)
SPA_SPRING: RGB = (120, 186, 190)
SPA_STEAM: RGB = (246, 248, 250)

SPA_KURHAUS: Ground = (3.0, 31.0, 37.0, 45.0)
SPA_KURHAUS_HIGH = 11.5
SPA_PORTICO: Ground = (10.4, 23.6, 33.4, 37.0)
SPA_COLONNADE: Ground = (6.0, 32.0, 3.6, 9.6)
SPA_EAVE = 5.0
SPA_SPRING_AT = (19.0, 6.6)
SPA_LANTERN = (15.4, 22.6)
SPA_ROTUNDA = (43.6, 21.5)
SPA_BANDSTAND = (37.6, 9.4)
SPA_BAND_ROOF: RGB = (58, 100, 78)


def _spa_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, arched: bool
) -> None:
    """A tall window of the Kurhaus in a white frame, round-headed under a keystone on the
    ballroom floor, square under a cornice hood above it."""
    half = wide / 2
    a = face.at
    if arched:
        ring = [
            a(s + (half + 0.18) * math.cos(t), z1 + (half + 0.18) * math.sin(t))
            for t in np.linspace(0, math.pi, 11)
        ]
        p.polygon(ring, face.tone(SPA_TRIM))
        glass = [
            a(s + (half - 0.06) * math.cos(t), z1 + (half - 0.06) * math.sin(t))
            for t in np.linspace(0, math.pi, 11)
        ]
        p.polygon(glass, face.tone(shade(SPA_GLASS, 1.3)))
        for t in (math.pi / 3, 2 * math.pi / 3):
            _rod(
                p, face, (s, z1), (s + half * math.cos(t), z1 + half * math.sin(t)), 0.04, SPA_TRIM
            )
        _pane(p, face, s - 0.13, s + 0.13, z1 + half - 0.08, z1 + half + 0.22, SPA_TRIM, 0.04)
    else:
        _pane(p, face, s - half - 0.15, s + half + 0.15, z0 - 0.1, z1 + 0.12, SPA_TRIM)
    _casement(
        p, face, s, z0, z1, wide, SPA_WHITE, SPA_TRIM, glass=SPA_GLASS, bars="sash", sill=SPA_TRIM
    )
    if not arched:
        _ledge(p, face, s - half - 0.25, s + half + 0.25, z1 + 0.4, 0.14, 0.16, SPA_TRIM)


def _spa_column(p: Painter, u: float, v: float, z0: float, z1: float, r: float) -> None:
    """A white Corinthian column on (u, v) from `z0` to `z1`: a moulded base, a tapering shaft
    with its flutes picked out, and a leafy capital."""
    _sg_box(
        p, u - r * 1.3, u + r * 1.3, v - r * 1.3, v + r * 1.3, z0, z0 + 0.3, SPA_TRIM, edge=0.85
    )
    _sg_turned(
        p,
        u,
        v,
        [(z0 + 0.3, r * 1.12), (z0 + 0.5, r), (z1 - 0.7, r * 0.88)],
        SPA_TRIM,
        gloss=0.05,
        steps=14,
    )
    _sg_turned(
        p,
        u,
        v,
        [(z1 - 0.7, r * 0.9), (z1 - 0.15, r * 1.25), (z1, r * 1.3)],
        shade(SPA_TRIM, 0.97),
        gloss=0.05,
        steps=14,
    )
    x0, y0 = _ps_at(u + r * 0.6, v - r * 0.6, z0 + 0.5)
    x1, y1 = _ps_at(u + r * 0.6, v - r * 0.6, z1 - 0.7)
    _bar(p, (x0, y0), (x1, y1), 0.05 * M, shade(SPA_TRIM, 0.8))


def _spa_kurhaus(p: Painter, rng: random.Random) -> None:
    """The Kurhaus at the back of the park: two tall storeys of white stucco, the ballroom's
    round-headed windows along its ground floor between pilasters, end pavilions with an attic,
    a balustrade with urns along its cornice over a low slate roof, and in its middle a portico
    of six Corinthian columns up a flight of steps under a pediment."""
    u0, u1, v0, v1 = SPA_KURHAUS
    high = SPA_KURHAUS_HIGH
    lit, side = _hall(p, PS_SITE, SPA_KURHAUS, 0, high, SPA_WHITE, None)
    rise = (u0 - 0.3, u1 + 0.3, v0 - 0.3, v1 + 0.3)
    lower, tops, _ = _ps_hip_slopes(rise, high + 0.1, 0.36, 4.0, 0.36)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, long, 0, 0.8, SPA_PLINTH)
        _ledge(p, face, -0.03, long + 0.03, 0.8, 0.1, 0.1, SPA_PLINTH)
        _ledge(p, face, -0.04, long + 0.04, 6.6, 0.16, 0.26, SPA_TRIM)
        _pane(p, face, 0, long, high - 1.0, high - 0.4, SPA_TRIM, k=0.96)
        _ledge(
            p,
            face,
            -0.4 if not face.lit else 0,
            long + (0.4 if face.lit else 0),
            high,
            0.4,
            0.35,
            SPA_TRIM,
        )
        _shadow(p, face, 0, long, high - 1.1, high - 0.35, 0.14)
    spots = [1.6 + 2.6 * k for k in range(11)]
    for s in spots:
        if abs(u0 + s - 17.0) < 6.0:
            continue
        _spa_window(p, lit, s, 1.4, 4.6, 1.4, True)
        _spa_window(p, lit, s, 7.4, 9.6, 1.15, False)
        for edge in (s - 1.3, s + 1.3):
            _pane(p, lit, edge - 0.22, edge + 0.22, 0.8, high - 1.0, SPA_TRIM, 0.06, 0.97)
            _rod(
                p,
                lit,
                (edge + 0.22, 0.8),
                (edge + 0.22, high - 1.0),
                0.05,
                shade(SPA_TRIM, 0.82),
                0.06,
            )
    for s in (1.4, 4.0, 6.6):
        _spa_window(p, side, s, 1.4, 4.6, 1.3, True)
        _spa_window(p, side, s, 7.4, 9.6, 1.1, False)
    for slope in (tops[2], tops[3], tops[0], tops[1]):
        _ps_plane(p, slope, SPA_SLATE, "slate", rng)
    for slope in lower[:2]:
        _ps_plane(p, slope, SPA_SLATE, "slate", rng)
    for a, b in (((u0, v0 - 0.25), (u1, v0 - 0.25)), ((u1 + 0.25, v0), (u1 + 0.25, v1))):
        _spa_balustrade(p, a, b, high)
    pu0, pu1, pv0, pv1 = SPA_PORTICO
    _sg_box(p, pu0 - 0.8, pu1 + 0.8, pv0 - 2.4, pv1, 0, 0.3, SPA_PLINTH, edge=0.85)
    for k in range(4):
        _sg_box(
            p,
            pu0 - 0.6,
            pu1 + 0.6,
            pv0 - 2.2 + k * 0.55,
            pv1,
            0.3 + k * 0.22,
            0.52 + k * 0.22,
            shade(SPA_TRIM, 0.95),
            edge=0.85,
        )
    z0 = 1.18
    lit_p = Face(PS_SITE, pu0, pv1 - 0.02, True)
    for k, s in enumerate((pu1 - pu0) / 2 + d for d in (-3.9, -1.3, 1.3, 3.9)):
        if k in (1, 2):
            _pane(p, lit_p, s - 0.8, s + 0.8, z0, z0 + 3.6, (110, 76, 54))
            _pane(p, lit_p, s - 0.62, s + 0.62, z0 + 2.4, z0 + 3.5, shade(SPA_GLASS, 1.3))
        _spa_window(p, lit_p, s, 7.4, 9.6, 1.1, False)
    for k in range(6):
        u = pu0 + 0.5 + k * (pu1 - pu0 - 1.0) / 5
        _spa_column(p, u, pv0 + 0.5, z0, high - 1.0, 0.36)
    _sg_box(p, pu0, pu1, pv0, pv1, high - 1.0, high, SPA_TRIM, SPA_TRIM, edge=0.86)
    mid = (pu0 + pu1) / 2
    apex = high + 2.4
    for side_u in (pu0 - 0.2, pu1 + 0.2):
        quad = [
            (side_u, pv0 - 0.2, high),
            (side_u, pv1 + 1.8, high),
            (mid, pv1 + 1.8, apex),
            (mid, pv0 - 0.2, apex),
        ]
        _sg_face(p, quad, SPA_SLATE, edge=0.7)
        tone = _air_lit(SPA_SLATE, _ps_normal_up(quad))
        for k in range(1, 8):
            t = k / 8
            a = (side_u + (mid - side_u) * t, pv0 - 0.2, high + (apex - high) * t)
            b = (side_u + (mid - side_u) * t, pv1 + 1.8, high + (apex - high) * t)
            _bar(p, _ps_at(*a), _ps_at(*b), 0.05 * M, shade(tone, 0.8))
    front = [(pu0 - 0.2, pv0 - 0.2, high), (pu1 + 0.2, pv0 - 0.2, high), (mid, pv0 - 0.2, apex)]
    _sg_face(p, front, SPA_TRIM, edge=0.85)
    _sg_face(
        p,
        [
            (pu0 + 0.8, pv0 - 0.21, high + 0.3),
            (pu1 - 0.8, pv0 - 0.21, high + 0.3),
            (mid, pv0 - 0.21, apex - 0.5),
        ],
        shade(SPA_WHITE, 0.94),
    )
    for a, b in ((front[0], front[2]), (front[2], front[1])):
        _bar(p, _ps_at(*a), _ps_at(*b), 0.26 * M, SPA_TRIM)
    x, y = _ps_at(mid, pv0 - 0.25, high + 0.9)
    p.polygon(
        [
            (x - 2.2 * M, y + 0.3 * M),
            (x - 1.0 * M, y - 0.3 * M),
            (x, y - 0.5 * M),
            (x + 1.0 * M, y - 0.3 * M),
            (x + 2.2 * M, y + 0.3 * M),
        ],
        shade(SPA_WHITE, 0.86),
    )
    for u in (pu0 - 0.1, pu1 + 0.1):
        _spa_urn(p, u, pv0 - 0.2, high)


def _spa_urn(p: Painter, u: float, v: float, z: float) -> None:
    """A white stone urn on a pier top at (u, v, z)."""
    _sg_turned(
        p,
        u,
        v,
        [
            (z, 0.2),
            (z + 0.15, 0.14),
            (z + 0.45, 0.32),
            (z + 0.7, 0.24),
            (z + 0.8, 0.1),
            (z + 0.95, 0.0),
        ],
        SPA_TRIM,
        gloss=0.05,
        steps=12,
    )


def _spa_balustrade(p: Painter, a: UV, b: UV, z: float) -> None:
    """A white balustrade along a cornice from `a` to `b` `z` up, with urns on its piers."""
    (ua, va), (ub, vb) = a, b
    long = math.hypot(ub - ua, vb - va)
    du, dv = (ub - ua) / long, (vb - va) / long
    tone = SPA_TRIM if abs(du) > abs(dv) else shade(SPA_TRIM, SHADED)
    t = 0.2
    while t < long:
        q = (ua + du * t, va + dv * t)
        _bar(p, _ps_at(*q, z + 0.1), _ps_at(*q, z + 0.7), 0.13 * M, tone)
        t += 0.3
    _bar(p, _ps_at(ua, va, z + 0.8), _ps_at(ub, vb, z + 0.8), 0.2 * M, tone)
    t = 0.0
    while t <= long + 0.01:
        _spa_urn(p, ua + du * t, va + dv * t, z + 0.85)
        t += long / round(long / 4.6)


def _spa_bays() -> list[float]:
    """Where the colonnade's columns stand along it: the wings either side of the spring hall."""
    u0, u1, _, _ = SPA_COLONNADE
    l0, l1 = SPA_LANTERN
    left = [u0 + 0.3 + (l0 - u0 - 0.3) * k / 4 for k in range(5)]
    right = [l1 + (u1 - 0.3 - l1) * k / 4 for k in range(5)]
    return left + right


def _spa_iron_column(p: Painter, u: float, v: float, high: float = SPA_EAVE) -> None:
    """A slender cast-iron column painted white `high` tall: a square foot, a thin shaft with a
    band at its middle and a flared capital."""
    _sg_box(p, u - 0.18, u + 0.18, v - 0.18, v + 0.18, 0.35, 0.75, SPA_IRON, edge=0.8)
    _sg_turned(
        p,
        u,
        v,
        [(0.75, 0.1), (high - 0.5, 0.09), (high - 0.2, 0.22)],
        SPA_IRON,
        gloss=0.15,
        steps=10,
    )
    _sg_turned(
        p, u, v, [(high * 0.5, 0.14), (high * 0.5 + 0.15, 0.14)], SPA_IRON, gloss=0.15, steps=10
    )


def _spa_spandrels(p: Painter, v: float, bays: Sequence[float], eave: float = SPA_EAVE) -> None:
    """The lace of cast iron between columns along `v` at `bays`: a shallow arch from each
    column to the next under a beam, its spandrels pierced in rings."""
    for a, b in pairwise(bays):
        if b - a > 4.0:
            continue
        arc = [
            _ps_at(a + (b - a) * t, v, eave - 0.25 - 0.7 * math.sin(math.pi * t))
            for t in np.linspace(0, 1, 9)
        ]
        for q0, q1 in pairwise(arc):
            _bar(p, q0, q1, 0.09 * M, SPA_IRON)
        for t in (0.17, 0.83):
            x, y = _ps_at(a + (b - a) * t, v, eave - 0.36)
            p.ellipse(x - 0.13 * M, y - 0.13 * M, x + 0.13 * M, y + 0.13 * M, SPA_IRON)
    _bar(p, _ps_at(bays[0], v, eave - 0.1), _ps_at(bays[-1], v, eave - 0.1), 0.2 * M, SPA_IRON)


def _spa_colonnade_back(p: Painter, rng: random.Random) -> None:
    """The back half of the colonnade over the hot spring: its floor of flagstones, the white
    cast-iron columns along its back, and under the spring hall in its middle the basin of
    stone, its hot water a milky turquoise round a spouting pillar, low steam hanging over it."""
    u0, u1, v0, v1 = SPA_COLONNADE
    _sg_box(p, u0, u1, v0, v1, 0, 0.35, SPA_PLINTH, edge=0.85)
    grounds.lay(
        p,
        [_ps_at(u, v, 0.35) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))],
        "flagstones",
        kerb=True,
        seed=21,
    )
    bays = _spa_bays()
    for u in bays:
        _spa_iron_column(p, u, v1 - 0.3)
    _spa_spandrels(p, v1 - 0.3, bays)
    l0, l1 = SPA_LANTERN
    for u in (l0 + 0.2, (l0 + l1) / 2, l1 - 0.2):
        _spa_iron_column(p, u, v1 + 0.3, SPA_HALL_EAVE)
    _spa_spandrels(p, v1 + 0.3, (l0 + 0.2, (l0 + l1) / 2, l1 - 0.2), SPA_HALL_EAVE)
    su, sv = SPA_SPRING_AT
    ring8 = [
        (
            su + 2.0 * math.cos(math.pi / 8 + k * math.pi / 4),
            sv + 2.0 * math.sin(math.pi / 8 + k * math.pi / 4),
        )
        for k in range(8)
    ]
    _sg_solid(
        p,
        [(u, v, 0.35) for u, v in ring8],
        [(u, v, 1.05) for u, v in ring8],
        SPA_PLINTH,
        shade(SPA_TRIM, 0.95),
        edge=0.8,
    )
    water = [
        _ps_at(su + 1.7 * math.cos(t), sv + 1.7 * math.sin(t), 1.05)
        for t in np.linspace(0, 2 * math.pi, 25)
    ]
    p.polygon(water, SPA_SPRING)
    for r in (1.25, 0.8):
        ring = [
            _ps_at(su + r * math.cos(t), sv + r * math.sin(t), 1.06)
            for t in np.linspace(0.3, 2.6, 8)
        ]
        for q0, q1 in pairwise(ring):
            _bar(p, q0, q1, 0.06 * M, shade(SPA_SPRING, 1.22))
    _sg_turned(p, su, sv, [(1.0, 0.32), (1.7, 0.24), (1.85, 0.38)], SPA_TRIM, gloss=0.1, steps=12)
    x, y = _ps_at(su, sv, 1.85)
    p.glaze([(x - 0.08 * M, y), (x, y - 0.5 * M), (x + 0.08 * M, y)], (236, 246, 250), 0.8)
    _spa_steam(p, rng, True)


SPA_HALL_EAVE = 7.0


def _spa_steam(p: Painter, rng: random.Random, low: bool) -> None:
    """Steam rising softly from the hot spring: low wisps billowing over its basin under the
    spring hall, or the plume drifting up out of the hall's lantern and away on the air."""
    su, sv = SPA_SPRING_AT
    x, y = _ps_at(su, sv, 1.1)
    blobs = []
    if low:
        for k in range(8):
            h = 0.2 + 0.6 * k
            dx = rng.uniform(-0.6, 0.6) * M
            r = (0.9 + 0.1 * k) * M
            blobs.append((x + dx - r, y - h * M - r * 0.7, x + dx + r, y - h * M + r * 0.7))
        p.soft(blobs, SPA_STEAM, 0.55, 0.35)
        return
    x, y = _ps_at(su, sv, SPA_HALL_EAVE + 3.6)
    for k in range(12):
        h = 1.0 * k
        dx = (0.1 * k + 0.04 * k * k) * M + rng.uniform(-0.3, 0.3) * M
        r = (0.7 + 0.2 * k) * M
        blobs.append((x + dx - r, y - h * M - r * 0.8, x + dx + r, y - h * M + r * 0.8))
    p.soft(blobs, SPA_STEAM, 0.7, 0.35)
    p.soft(blobs[:7], (255, 255, 255), 0.55, 0.25)
    side = []
    for k in range(6):
        xs, ys = _ps_at(su - 1.6 + 0.35 * k, SPA_COLONNADE[2] - 0.8, 1.8 + 0.9 * k)
        r = (0.7 + 0.15 * k) * M
        side.append((xs - r, ys - r * 0.7, xs + r, ys + r * 0.7))
    p.soft(side, SPA_STEAM, 0.5, 0.3)


def _spa_hip(p: Painter, ground: Ground, z0: float, rise: float, colour: RGB, ribs: bool) -> None:
    """A low hipped roof of painted zinc over `ground` from `z0`, `rise` high, with its standing
    seams picked out lighter and a white fretted valance along its eaves."""
    u0, u1, v0, v1 = ground
    inset = min(u1 - u0, v1 - v0) / 2
    low = [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)]
    ridge_u = (u0 + inset, u1 - inset) if u1 - u0 >= v1 - v0 else ((u0 + u1) / 2, (u0 + u1) / 2)
    ridge_v = ((v0 + v1) / 2, (v0 + v1) / 2) if u1 - u0 >= v1 - v0 else (v0 + inset, v1 - inset)
    top = [
        (ridge_u[0], ridge_v[0], z0 + rise),
        (ridge_u[1], ridge_v[0], z0 + rise),
        (ridge_u[1], ridge_v[1], z0 + rise),
        (ridge_u[0], ridge_v[1], z0 + rise),
    ]
    for k in range(4):
        quad = [low[k], low[(k + 1) % 4], top[(k + 1) % 4], top[k]]
        n = _ps_normal_up(quad)
        if n[0] - n[1] + n[2] <= 0:
            continue
        tone = _air_lit(colour, n)
        p.polygon([_ps_at(*q) for q in quad], tone, shade(tone, 0.75))
        if ribs and k in (0, 1):
            a, b = low[k], low[(k + 1) % 4]
            long = math.hypot(b[0] - a[0], b[1] - a[1])
            du, dv = (b[0] - a[0]) / long, (b[1] - a[1]) / long
            iu, iv = (0.0, 1.0) if k == 0 else (-1.0, 0.0)
            steps = int(long / 0.55)
            for j in range(1, steps):
                d = long * j / steps
                reach = min(d, long - d, inset) - 0.05
                if reach <= 0.1:
                    continue
                foot = (a[0] + du * d, a[1] + dv * d, z0)
                head = (foot[0] + iu * reach, foot[1] + iv * reach, z0 + rise * reach / inset)
                _bar(p, _ps_at(*foot), _ps_at(*head), 0.05 * M, shade(tone, 1.16))
    for a, b in ((low[0], low[1]), (low[1], low[2])):
        x0, y0 = _ps_at(*a)
        x1, y1 = _ps_at(*b)
        long = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(2, int(long / 0.5))
        for j in range(n):
            t0, t1 = j / n, (j + 1) / n
            xa, ya = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
            xb, yb = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
            p.polygon([(xa, ya), (xb, yb), ((xa + xb) / 2, (ya + yb) / 2 + 0.35 * M)], SPA_IRON)


def _spa_colonnade_front(p: Painter, rng: random.Random) -> None:
    """The front half of the colonnade: its columns and their lace of brackets, the low zinc
    roofs of its two wings with white valances, and the spring hall in the middle, higher, its
    hipped roof of copper crowned by a louvred lantern and a little cupola, out of which the
    steam of the spring rises."""
    u0, u1, v0, v1 = SPA_COLONNADE
    l0, l1 = SPA_LANTERN
    bays = _spa_bays()
    for u in bays:
        _spa_iron_column(p, u, v0 + 0.3)
    _spa_spandrels(p, v0 + 0.3, bays)
    _spa_hip(p, (u0 - 0.4, l0, v0 - 0.4, v1 + 0.4), SPA_EAVE, 1.4, SPA_ZINC, True)
    hall = (l0 - 0.2, l1 + 0.2, v0 - 0.9, v1 + 0.9)
    for u in (l0 + 0.2, (l0 + l1) / 2, l1 - 0.2):
        _spa_iron_column(p, u, v0 - 0.5, SPA_HALL_EAVE)
    _spa_spandrels(p, v0 - 0.5, (l0 + 0.2, (l0 + l1) / 2, l1 - 0.2), SPA_HALL_EAVE)
    _spa_iron_column(p, l1 - 0.2, (v0 + v1) / 2 + 0.4, SPA_HALL_EAVE)
    _sg_box(
        p,
        hall[0],
        hall[1],
        hall[2],
        hall[3],
        SPA_HALL_EAVE,
        SPA_HALL_EAVE + 0.45,
        SPA_TRIM,
        edge=0.85,
    )
    _spa_hip(
        p,
        (hall[0] - 0.3, hall[1] + 0.3, hall[2] - 0.3, hall[3] + 0.3),
        SPA_HALL_EAVE + 0.45,
        2.2,
        SPA_COPPER,
        True,
    )
    _spa_hip(p, (l1, u1 + 0.4, v0 - 0.4, v1 + 0.4), SPA_EAVE, 1.4, SPA_ZINC, True)
    lu, lv = (l0 + l1) / 2, (v0 + v1) / 2
    top = SPA_HALL_EAVE + 2.65
    _sg_turned(p, lu, lv, [(top - 0.3, 0.85), (top + 0.9, 0.85)], SPA_IRON, gloss=0.1, steps=12)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        if math.cos(a) - math.sin(a) <= 0.2:
            continue
        for z in (top, top + 0.3, top + 0.6):
            q = (lu + 0.87 * math.cos(a), lv + 0.87 * math.sin(a))
            _bar(p, _ps_at(*q, z), _ps_at(*q, z + 0.15), 0.18 * M, (70, 76, 80))
    _sg_turned(
        p,
        lu,
        lv,
        [(top + 0.9, 1.05), (top + 1.1, 0.95), (top + 1.9, 0.0)],
        SPA_COPPER,
        gloss=0.25,
        steps=14,
    )
    x, y = _ps_at(lu, lv, top + 2.0)
    p.ellipse(x - 0.15 * M, y - 0.15 * M, x + 0.15 * M, y + 0.15 * M, SPA_GILT)
    _spa_steam(p, rng, False)


def _spa_rotunda(p: Painter) -> None:
    """The pump room where the waters are drunk: a round hall of white stucco with tall arched
    windows inside a ring of ten slender Ionic columns carrying a cornice, a drum over it, and a
    ribbed copper cupola with a little lantern and a gilt ball."""
    u, v = SPA_ROTUNDA
    _sg_turned(p, u, v, [(0.0, 4.4), (0.45, 4.4)], SPA_PLINTH, gloss=0.05, steps=32)
    _sg_turned(p, u, v, [(0.45, 4.2), (0.7, 4.2)], shade(SPA_TRIM, 0.95), gloss=0.05, steps=32)
    _sg_turned(p, u, v, [(0.7, 2.7), (6.6, 2.7)], SPA_WHITE, gloss=0.05, steps=28)
    for k in range(14):
        a = 2 * math.pi * (k + 0.5) / 14
        n = (math.cos(a), math.sin(a), 0.0)
        if n[0] - n[1] <= 0.25:
            continue
        r = 2.73
        da = 0.11
        quad = [
            (u + r * math.cos(a - da), v + r * math.sin(a - da), 1.4),
            (u + r * math.cos(a + da), v + r * math.sin(a + da), 1.4),
            (u + r * math.cos(a + da), v + r * math.sin(a + da), 4.4),
            (u + r * math.cos(a - da), v + r * math.sin(a - da), 4.4),
        ]
        p.polygon([_ps_at(*q) for q in quad], _air_lit(SPA_GLASS if k != 1 else (110, 76, 54), n))
        x, y = _ps_at(u + r * math.cos(a), v + r * math.sin(a), 4.4)
        w = abs(_ps_at(*quad[1][:2])[0] - _ps_at(*quad[0][:2])[0]) / 2
        p.ellipse(x - w, y - w * 0.9, x + w, y + w * 0.9, _air_lit(SPA_GLASS, n))
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.3
        cu, cv = u + 3.75 * math.cos(a), v + 3.75 * math.sin(a)
        if math.cos(a) - math.sin(a) < -0.9:
            continue
        _sg_turned(
            p, cu, cv, [(0.7, 0.2), (5.2, 0.17), (5.45, 0.28)], SPA_TRIM, gloss=0.08, steps=10
        )
    _sg_turned(p, u, v, [(5.45, 4.25), (6.2, 4.25)], SPA_TRIM, gloss=0.05, steps=32)
    _sg_turned(p, u, v, [(6.2, 4.45), (6.45, 4.45)], shade(SPA_TRIM, 0.96), gloss=0.05, steps=32)
    _sg_turned(p, u, v, [(6.45, 3.2), (7.6, 3.2)], SPA_WHITE, gloss=0.05, steps=28)
    _sg_turned(p, u, v, [(7.6, 3.4), (7.8, 3.4)], SPA_TRIM, gloss=0.05, steps=28)
    profile = [(7.8 + 3.1 * math.sin(t), 3.25 * math.cos(t)) for t in np.linspace(0, 1.42, 8)]
    _sg_turned(p, u, v, profile, SPA_COPPER, gloss=0.3, steps=28)
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        if math.cos(a) - math.sin(a) <= 0.15:
            continue
        rib = [
            _ps_at(
                u + 3.28 * math.cos(t) * math.cos(a),
                v + 3.28 * math.cos(t) * math.sin(a),
                7.8 + 3.12 * math.sin(t),
            )
            for t in np.linspace(0.02, 1.38, 7)
        ]
        for q0, q1 in pairwise(rib):
            _bar(p, q0, q1, 0.1 * M, shade(SPA_COPPER, 1.25))
    top = 7.8 + 3.1
    _sg_turned(p, u, v, [(top - 0.2, 0.55), (top + 0.9, 0.55)], SPA_TRIM, gloss=0.05, steps=12)
    _sg_turned(p, u, v, [(top + 0.9, 0.7), (top + 1.5, 0.0)], SPA_COPPER, gloss=0.25, steps=12)
    x, y = _ps_at(u, v, top + 1.65)
    p.ellipse(x - 0.2 * M, y - 0.2 * M, x + 0.2 * M, y + 0.2 * M, SPA_GILT)


def _spa_bandstand(p: Painter) -> None:
    """The bandstand in the park: an octagonal stage on a white plinth with a lattice skirt,
    eight cast-iron posts with a railing between them, a band in dark blue at their music,
    and a bell-shaped roof of green zinc with a white fretted valance and a gilt finial."""
    u, v = SPA_BANDSTAND
    r = 2.9

    def ring(radius: float, z: float, turn: float = 0.0) -> list[P3]:
        return [
            (
                u + radius * math.cos(math.pi / 8 + k * math.pi / 4 + turn),
                v + radius * math.sin(math.pi / 8 + k * math.pi / 4 + turn),
                z,
            )
            for k in range(8)
        ]

    _sg_solid(p, ring(r, 0.0), ring(r, 1.1), SPA_IRON, shade(SPA_TRIM, 0.96), edge=0.8)
    for a, b in pairwise([*ring(r + 0.01, 0.0), ring(r + 0.01, 0.0)[0]]):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if (mid[0] - u) - (mid[1] - v) <= 0.3:
            continue
        for t in np.linspace(0.15, 0.85, 4):
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            _bar(p, _ps_at(*q, 0.2), _ps_at(*q, 0.9), 0.08 * M, (150, 160, 150))
    posts = ring(r - 0.25, 1.1)
    back = [q for q in posts if (q[0] - u) - (q[1] - v) <= 0.0]
    front = [q for q in posts if (q[0] - u) - (q[1] - v) > 0.0]
    for q in back:
        _bar(p, _ps_at(*q), _ps_at(q[0], q[1], 4.0), 0.12 * M, SPA_IRON)
    band = ((40, 50, 96), (40, 50, 96), (40, 50, 96), (40, 50, 96))
    for k, (du, dv) in enumerate(((-0.9, 0.6), (0.5, 0.9), (-0.2, -0.6), (0.9, -0.4))):
        x, y = _ps_at(u + du, v + dv, 1.1)
        _spa_figure(p, x, y, band[k], "band")
        p.ellipse(x - 0.22 * M, y - 1.0 * M, x + 0.1 * M, y - 0.75 * M, SPA_GILT)
    for q in front:
        _bar(p, _ps_at(*q), _ps_at(q[0], q[1], 4.0), 0.12 * M, SPA_IRON)
    for a, b in pairwise([*front]):
        for z in (1.5, 2.0):
            _bar(p, _ps_at(a[0], a[1], z), _ps_at(b[0], b[1], z), 0.06 * M, SPA_IRON)
    eave = ring(r + 0.35, 4.0)
    apex = (u, v, 6.6)
    mids = [ring(r * 0.6, 5.1, 0.0)[k] for k in range(8)]
    facets = []
    for k in range(8):
        a, b = eave[k], eave[(k + 1) % 8]
        ma, mb = mids[k], mids[(k + 1) % 8]
        facets.append(([a, b, mb, ma], [ma, mb, apex]))
    facets.sort(key=lambda f: sum(q[0] - q[1] for q in f[0]))
    for lower, upper in facets:
        for quad in (lower, upper):
            n = _ps_normal_up(quad)
            if n[0] - n[1] + n[2] <= 0:
                continue
            tone = _air_lit(SPA_BAND_ROOF, n)
            p.polygon([_ps_at(*q) for q in quad], tone, shade(tone, 0.8))
    for a, b in pairwise([*eave, eave[0]]):
        if ((a[0] + b[0]) / 2 - u) - ((a[1] + b[1]) / 2 - v) <= 0.2:
            continue
        x0, y0 = _ps_at(*a)
        x1, y1 = _ps_at(*b)
        for t in np.linspace(0, 1, 6)[:-1]:
            xa, ya = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            xb, yb = x0 + (x1 - x0) * (t + 0.2), y0 + (y1 - y0) * (t + 0.2)
            p.polygon([(xa, ya), (xb, yb), ((xa + xb) / 2, (ya + yb) / 2 + 0.35 * M)], SPA_IRON)
    x, y = _ps_at(*apex)
    _bar(p, (x, y), (x, y - 0.6 * M), 0.08 * M, SPA_GILT)
    p.ellipse(x - 0.14 * M, y - 0.85 * M, x + 0.14 * M, y - 0.55 * M, SPA_GILT)


def _spa_figure(
    p: Painter, x: float, y: float, coat: RGB, kind: str, parasol: RGB | None = None
) -> None:
    """A guest of the spa standing at (x, y) on the screen: a lady in a long full skirt and a
    fitted jacket under a parasol of `parasol`, a gentleman in a frock coat and a straw boater
    with his cane, or a bandsman in a peaked cap."""
    m = M

    def pt(a: float, b: float) -> Point:
        return x + a * m, y - b * m

    skin = (232, 196, 164)
    if kind == "lady":
        p.polygon([pt(-0.42, 0.0), pt(0.42, 0.0), pt(0.16, 0.98), pt(-0.16, 0.98)], coat)
        p.polygon([pt(0.1, 0.0), pt(0.42, 0.0), pt(0.16, 0.98), pt(0.05, 0.98)], shade(coat, 0.8))
        p.polygon(
            [pt(-0.18, 0.95), pt(0.18, 0.95), pt(0.15, 1.42), pt(-0.15, 1.42)], shade(coat, 1.12)
        )
        p.blob(*pt(-0.11, 1.7), *pt(0.11, 1.42), skin)
        p.blob(*pt(-0.15, 1.78), *pt(0.14, 1.56), (120, 84, 52))
        if parasol is not None:
            _bar(p, pt(0.16, 1.15), pt(0.26, 2.3), 0.05 * m, (60, 50, 44))
            p.polygon(
                [pt(-0.42, 2.0), pt(0.26, 2.42), pt(0.94, 2.0), pt(0.26, 1.88)],
                parasol,
                shade(parasol, 0.8),
            )
            p.polygon([pt(-0.42, 2.0), pt(0.26, 2.42), pt(0.26, 1.88)], shade(parasol, 1.08))
        return
    legs = (56, 54, 60)
    _bar(p, pt(-0.08, 0.0), pt(-0.08, 0.84), 0.15 * m, shade(legs, 1.1))
    _bar(p, pt(0.08, 0.0), pt(0.08, 0.84), 0.15 * m, legs)
    p.polygon([pt(-0.22, 0.6), pt(0.22, 0.6), pt(0.2, 1.42), pt(-0.2, 1.42)], coat)
    p.polygon([pt(0.04, 0.6), pt(0.22, 0.6), pt(0.2, 1.42), pt(0.04, 1.42)], shade(coat, 0.76))
    p.blob(*pt(-0.11, 1.7), *pt(0.11, 1.42), skin)
    if kind == "band":
        p.blob(*pt(-0.14, 1.8), *pt(0.14, 1.6), coat)
        return
    p.polygon([pt(-0.22, 1.62), pt(0.22, 1.62), pt(0.2, 1.68), pt(-0.2, 1.68)], (226, 206, 150))
    p.polygon([pt(-0.13, 1.66), pt(0.13, 1.66), pt(0.12, 1.82), pt(-0.12, 1.82)], (226, 206, 150))
    _bar(p, pt(0.26, 0.0), pt(0.3, 0.95), 0.04 * m, (70, 56, 44))


def _spa_guest(
    p: Painter, u: float, v: float, coat: RGB, kind: str, parasol: RGB | None = None
) -> None:
    """A guest of the spa standing at (u, v) on the ground (_spa_figure)."""
    _spa_figure(p, *_ps_at(u, v), coat, kind, parasol)


SPA_LEAF: RGB = (64, 104, 52)


def _spa_crown(
    p: Painter,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    leaf: RGB,
    rng: random.Random,
    count: int = 34,
) -> None:
    """A crown of leaf round (cx, cy) on the screen, `rx` by `ry` units, built of tufts like a
    model tree of teased foam: dark ones deep inside, lighter ones over them, the brightest on
    its lit upper left, so its outline is ragged, never a smooth ball."""
    tufts = []
    for _ in range(count):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.0, 1.0) ** 0.7
        bx, by = cx + rx * 0.8 * d * math.cos(a), cy + ry * 0.8 * d * math.sin(a)
        q = rx * rng.uniform(0.2, 0.32)
        tufts.append((bx, by, q))
    for bx, by, q in tufts:
        p.blob(bx - q * 1.15, by - q, bx + q * 1.15, by + q * 1.05, shade(leaf, 0.62))
    for bx, by, q in tufts:
        lit = -(bx - cx) / rx * 0.8 - (by - cy) / ry
        if lit < -0.6:
            continue
        tone = 1.3 if lit > 0.55 else 1.06 if lit > 0.0 else 0.86
        r = q * 0.8
        p.blob(
            bx - r - q * 0.15,
            by - r - q * 0.2,
            bx + r - q * 0.15,
            by + r * 0.8 - q * 0.2,
            shade(leaf, tone),
        )


def _spa_chestnut(
    p: Painter, u: float, v: float, rng: random.Random, high: float = 10.0, bloom: bool = True
) -> None:
    """A horse chestnut `high` metres tall at (u, v): a stout trunk under a broad dome of heavy
    leaf in tufts, lit on the left, dark beneath, and dotted with its white candles of flower."""
    x, y = _ps_at(u, v)
    p.blob(x - 1.6 * M, y - 0.6 * M, x + 3.0 * M, y + 1.0 * M, (30, 46, 28), 80)
    _bar(p, (x, y), (x, y - high * 0.42 * M), 0.42 * M, (96, 76, 58))
    _bar(p, (x - 0.08 * M, y), (x - 0.08 * M, y - high * 0.42 * M), 0.14 * M, (124, 100, 76))
    for side in (-1, 1):
        _bar(
            p,
            (x, y - high * 0.36 * M),
            (x + side * 1.2 * M, y - high * 0.52 * M),
            0.18 * M,
            (96, 76, 58),
        )
    cx, cy = x, y - high * 0.64 * M
    rx, ry = high * 0.36 * M, high * 0.29 * M
    _spa_crown(p, cx, cy, rx, ry, SPA_LEAF, rng)
    if bloom:
        for _ in range(12):
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.25, 0.8)
            bx, by = cx + rx * d * math.cos(a), cy + ry * d * math.sin(a) * 0.9
            lit = math.cos(a) < 0.3
            p.blob(
                bx - 0.07 * M,
                by - 0.32 * M,
                bx + 0.07 * M,
                by,
                (248, 242, 228) if lit else (214, 206, 196),
            )


def _spa_beech(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A copper beech 11 m tall at (u, v): a smooth grey trunk under a tall rounded crown of
    dark purple leaf lit bronze on the left."""
    x, y = _ps_at(u, v)
    p.blob(x - 1.6 * M, y - 0.6 * M, x + 3.0 * M, y + 1.0 * M, (30, 46, 28), 80)
    _bar(p, (x, y), (x, y - 4.4 * M), 0.4 * M, (120, 116, 110))
    _bar(p, (x - 0.08 * M, y), (x - 0.08 * M, y - 4.4 * M), 0.12 * M, (150, 146, 140))
    _spa_crown(p, x, y - 7.0 * M, 3.1 * M, 3.9 * M, (110, 66, 62), rng, 38)


def _spa_flowerbed(p: Painter, u: float, v: float, r: float, rng: random.Random) -> None:
    """A round bed of carpet bedding `r` metres across at (u, v): a mound of dark earth planted in
    rings of red, white and yellow round a clump of tall cannas in its middle."""
    _sg_turned(
        p,
        u,
        v,
        [(0.0, r), (0.15, r * 0.96), (0.3, r * 0.6), (0.38, 0.0)],
        (96, 72, 54),
        gloss=0.0,
        steps=20,
    )
    rings = ((r * 0.88, (214, 40, 52)), (r * 0.62, (248, 246, 238)), (r * 0.38, (236, 190, 52)))
    for rr, colour in rings:
        count = max(6, int(rr * 9))
        for k in range(count):
            t = 2 * math.pi * (k + rng.uniform(0, 0.4)) / count
            z = 0.3 * (1 - (rr / r) ** 2) + 0.12
            x, y = _ps_at(u + rr * math.cos(t), v + rr * math.sin(t), z)
            p.blob(x - 0.15 * M, y - 0.12 * M, x + 0.15 * M, y + 0.08 * M, colour)
    x, y = _ps_at(u, v, 0.35)
    for dx in (-0.25, 0.0, 0.25):
        _bar(p, (x + dx * M, y), (x + dx * 1.6 * M, y - 1.3 * M), 0.16 * M, (58, 110, 56))
    p.blob(x - 0.2 * M, y - 1.5 * M, x + 0.2 * M, y - 1.1 * M, (226, 70, 40))


def _spa_bench(p: Painter, u: float, v: float, along_u: bool) -> None:
    """A park bench 1.8 m long at (u, v): slats of wood on cast-iron ends painted green."""
    iron, wood = (44, 70, 52), (150, 108, 70)
    du, dv = (0.9, 0.0) if along_u else (0.0, 0.9)
    bu, bv = (0.0, 0.35) if along_u else (-0.35, 0.0)
    a, b = (u - du, v - dv), (u + du, v + dv)
    for q in (a, b):
        _bar(p, _ps_at(*q, 0.0), _ps_at(*q, 0.45), 0.08 * M, iron)
        _bar(
            p, _ps_at(q[0] + bu, q[1] + bv, 0.0), _ps_at(q[0] + bu, q[1] + bv, 0.9), 0.08 * M, iron
        )
    _bar(p, _ps_at(*a, 0.45), _ps_at(*b, 0.45), 0.3 * M, wood)
    _bar(
        p,
        _ps_at(a[0] + bu, a[1] + bv, 0.75),
        _ps_at(b[0] + bu, b[1] + bv, 0.75),
        0.22 * M,
        shade(wood, 0.9),
    )


def _spa_lamp(p: Painter, u: float, v: float) -> None:
    """A gas lamp of the promenade 3.6 m tall at (u, v): a green-painted fluted post with a
    ladder bar and a glass lantern."""
    green = (40, 72, 56)
    _sg_turned(p, u, v, [(0.0, 0.16), (0.5, 0.11), (3.2, 0.07)], green, gloss=0.25, steps=8)
    x, y = _ps_at(u, v, 3.0)
    _bar(p, (x - 0.3 * M, y), (x + 0.3 * M, y), 0.05 * M, green)
    x, y = _ps_at(u, v, 3.2)
    p.polygon(
        [
            (x - 0.2 * M, y),
            (x + 0.2 * M, y),
            (x + 0.26 * M, y - 0.55 * M),
            (x - 0.26 * M, y - 0.55 * M),
        ],
        (252, 240, 184),
        green,
    )
    p.polygon([(x - 0.3 * M, y - 0.55 * M), (x + 0.3 * M, y - 0.55 * M), (x, y - 0.8 * M)], green)


def _spa_path(p: Painter, points: Sequence[UV], wide: float, seed: int) -> None:
    """A gravel walk `wide` metres across along the line through `points` (u, v), edged in
    stone."""
    left, right = [], []
    for k, (u, v) in enumerate(points):
        a = points[max(k - 1, 0)]
        b = points[min(k + 1, len(points) - 1)]
        long = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        nu, nv = -(b[1] - a[1]) / long * wide / 2, (b[0] - a[0]) / long * wide / 2
        left.append((u + nu, v + nv))
        right.append((u - nu, v - nv))
    _ps_lay(p, left + right[::-1], "gravel", kerb=True, seed=seed, half=PS_HALF - 0.4)


def _spa_round(u: float, v: float, r: float, steps: int = 24) -> list[UV]:
    """The outline (u, v) of a circle `r` metres round (u, v) on the ground."""
    return [
        (u + r * math.cos(t), v + r * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, steps + 1)[:-1]
    ]


def _spa_ground(p: Painter) -> None:
    """The walks of the spa park: the promenade along the colonnade, the broad walk up to the
    Kurhaus's terrace of flagstones, gravel rounds about the pump room and the bandstand, and
    winding paths through the lawns between them."""
    _ps_lay(p, [(2, -2.0), (41, -2.0), (41, 3.6), (2, 3.6)], "gravel", kerb=True, seed=12)
    _ps_lay(p, [(16.8, 9.6), (21.2, 9.6), (21.2, 31.0), (16.8, 31.0)], "gravel", kerb=True, seed=11)
    _ps_lay(
        p, [(8.6, 31.0), (25.4, 31.0), (25.4, 37.0), (8.6, 37.0)], "flagstones", kerb=True, seed=13
    )
    _ps_lay(p, _spa_round(*SPA_ROTUNDA, 6.2), "gravel", kerb=True, seed=14)
    _ps_lay(p, _spa_round(*SPA_BANDSTAND, 4.3), "gravel", kerb=True, seed=15)
    _spa_path(p, [(21.0, 19.0), (28.0, 20.4), (33.0, 21.2), (37.6, 21.5)], 2.2, 16)
    _spa_path(p, [(37.6, 3.4), (37.6, 5.4)], 2.2, 17)
    _spa_path(p, [(39.6, 13.2), (41.0, 15.8)], 2.0, 17)
    _spa_path(p, [(16.8, 16.4), (12.5, 18.8), (7.5, 19.8), (3.4, 21.2)], 2.0, 18)
    _spa_path(p, [(16.8, 25.6), (14.6, 28.0), (13.6, 31.2)], 2.0, 19)
    _spa_path(p, [(25.4, 34.0), (31.0, 33.0), (36.4, 29.4), (39.0, 26.4)], 2.0, 20)


SPA_POND = (8.6, 25.2, 4.2, 3.4)


def _spa_pond(p: Painter, rng: random.Random) -> None:
    """The ornamental pond in the park: still dark water mirroring the sky in a rim of stone
    flags, reeds at its far edge and lily pads afloat on it."""
    u, v, ru, rv = SPA_POND
    rim = [
        (u + (ru + 0.5) * math.cos(t), v + (rv + 0.5) * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 33)[:-1]
    ]
    grounds.lay_ground(p, PS_SITE, rim, "flagstones", kerb=True, seed=31)
    water = [
        _ps_at(u + ru * math.cos(t), v + rv * math.sin(t), 0.02)
        for t in np.linspace(0, 2 * math.pi, 33)
    ]
    p.polygon(water, (58, 96, 110))
    sky = [
        _ps_at(u + ru * 0.8 * math.cos(t) - 0.4, v + rv * 0.8 * math.sin(t) + 0.3, 0.02)
        for t in np.linspace(math.pi * 0.55, math.pi * 1.45, 9)
    ]
    sky += [
        _ps_at(u + ru * 0.3 * math.cos(t) - 0.4, v + rv * 0.3 * math.sin(t) + 0.3, 0.02)
        for t in np.linspace(math.pi * 1.45, math.pi * 0.55, 7)
    ]
    p.polygon(sky, (104, 150, 170))
    for _ in range(5):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.3, 0.75)
        x, y = _ps_at(u + ru * d * math.cos(a), v + rv * d * math.sin(a))
        p.blob(x - 0.35 * M, y - 0.17 * M, x + 0.35 * M, y + 0.17 * M, (70, 120, 60))
    for k in range(9):
        t = math.pi * (0.45 + 0.07 * k)
        x, y = _ps_at(u + ru * 0.95 * math.cos(t), v + rv * 0.95 * math.sin(t))
        for dx in (-0.12, 0.0, 0.14):
            _bar(
                p,
                (x + dx * M, y),
                (x + dx * 1.8 * M, y - rng.uniform(0.9, 1.4) * M),
                0.06 * M,
                (96, 120, 64),
            )


def _spa_swan(p: Painter, u: float, v: float, facing: float) -> None:
    """A white swan afloat at (u, v), at twice its size as animals are drawn, its neck curved up
    from its breast and its orange bill pointing `facing` (1 to the right, -1 to the left)."""
    x, y = _ps_at(u, v, 0.02)
    b = BEAST

    def pt(a: float, h: float) -> Point:
        return x + a * facing * b, y - h * b

    p.blob(x - 0.75 * b, y - 0.12 * b, x + 0.75 * b, y + 0.12 * b, (40, 70, 84))
    body = [
        pt(-0.6, 0.05),
        pt(0.35, 0.05),
        pt(0.5, 0.25),
        pt(0.2, 0.42),
        pt(-0.45, 0.4),
        pt(-0.7, 0.32),
    ]
    p.polygon(body, (246, 246, 242), (196, 196, 192))
    p.polygon([pt(-0.45, 0.4), pt(0.1, 0.42), pt(-0.2, 0.3), pt(-0.6, 0.3)], (226, 226, 222))
    neck = [pt(0.34, 0.3), pt(0.42, 0.62), pt(0.38, 0.85), pt(0.5, 0.95)]
    for a, c in pairwise(neck):
        _bar(p, a, c, 0.12 * b, (246, 246, 242))
    p.polygon([pt(0.5, 0.98), pt(0.66, 0.9), pt(0.5, 0.88)], (232, 120, 40))
    ex, ey = pt(0.46, 0.96)
    p.blob(ex - 0.04 * b, ey - 0.04 * b, ex + 0.04 * b, ey + 0.04 * b, (30, 30, 30))


def _spa_willow(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A weeping willow 9 m tall at (u, v) over the pond: a leaning trunk forking into a domed
    crown, and long curtains of slender leaf falling from it nearly to the ground, pale where
    the light catches them and darker within."""
    x, y = _ps_at(u, v)
    leaf = (112, 150, 70)
    p.blob(x - 2.0 * M, y - 0.6 * M, x + 3.4 * M, y + 1.1 * M, (30, 46, 28), 80)
    _bar(p, (x, y), (x - 0.3 * M, y - 4.0 * M), 0.45 * M, (88, 76, 60))
    for dx in (-1.4, 0.2, 1.3):
        _bar(p, (x - 0.3 * M, y - 3.8 * M), (x + dx * M, y - 6.6 * M), 0.2 * M, (88, 76, 60))
    cx, cy = x - 0.2 * M, y - 6.4 * M
    p.blob(cx - 2.8 * M, cy - 2.6 * M, cx + 2.8 * M, cy + 1.6 * M, shade(leaf, 0.55))
    strands = []
    for _ in range(70):
        sx = rng.uniform(-1.0, 1.0)
        top = cy - 2.5 * M * math.sqrt(max(0.0, 1 - sx * sx)) + rng.uniform(0, 0.6) * M
        length = rng.uniform(2.6, 4.8) * (1.15 - 0.35 * sx * sx)
        strands.append((sx, top, length))
    strands.sort(key=lambda t: -t[1])
    for sx, top, length in strands:
        lit = -sx - (cy - top) / (2.5 * M) * 0.2
        tone = (1.25 if lit > 0.3 else 1.0 if lit > -0.35 else 0.74) * rng.uniform(0.92, 1.08)
        bx = cx + sx * 2.8 * M
        _bar(p, (bx, top), (bx + sx * 0.25 * M, top + length * M), 0.11 * M, shade(leaf, tone))
    for _ in range(9):
        sx = rng.uniform(-0.9, 0.2)
        bx = cx + sx * 2.6 * M
        by = cy - 2.3 * M * math.sqrt(max(0.0, 1 - sx * sx))
        p.blob(bx - 0.35 * M, by - 0.15 * M, bx + 0.35 * M, by + 0.35 * M, shade(leaf, 1.3))


def spa_resort() -> Sprite:
    """A spa of the 19th century filling its cell: a white Kurhaus at the back of its park with
    a portico of six Corinthian columns up a flight of steps, a long colonnade of white cast
    iron over the hot spring with its spring hall under a copper roof in the middle, steam rising
    softly from the basin and out of the hall's lantern, a round pump room ringed with columns
    under a copper cupola, a bandstand with its band playing, a pond with swans under a weeping
    willow, horse chestnuts in flower and copper beeches, round beds of bright carpet bedding,
    benches and gas lamps along gravel promenades, and guests strolling with their parasols."""
    rng = random.Random(1858)
    p = Painter(70, 100, (35, 70))
    _spa_ground(p)
    solids = [_sg_cube(*SPA_KURHAUS, 0, 13.5), _sg_cube(*SPA_COLONNADE, 0, 6.5)]
    _sg_shadows(p, _ps_outline(), solids)
    things: list[tuple[float, float, str, tuple]] = []
    for u, v, kind in (
        (1.0, 15.0, "chestnut"),
        (11.5, 13.2, "chestnut"),
        (24.6, 28.2, "chestnut"),
        (35.4, 37.0, "chestnut"),
        (45.4, 32.0, "beech"),
        (29.6, 16.6, "beech"),
        (-1.2, 30.4, "chestnut"),
    ):
        things.append((u, v, kind, (u, v, rng)))
    for u, v, r in (
        (24.6, 13.6, 1.8),
        (27.4, 24.0, 2.3),
        (33.0, 16.0, 1.5),
        (13.0, 22.6, 1.4),
        (44.2, 10.8, 1.6),
    ):
        things.append((u, v, "bed", (u, v, r, rng)))
    things.append((*SPA_ROTUNDA, "rotunda", ()))
    things.append((*SPA_BANDSTAND, "bandstand", ()))
    pu, pv = SPA_POND[:2]
    things.append((pu - 4.0, pv + 4.0, "pond", (rng,)))
    things.append((pu + 1.0, pv - 1.0, "swan", (pu + 1.0, pv - 1.0, 1)))
    things.append((pu - 1.6, pv + 1.1, "swan", (pu - 1.6, pv + 1.1, -1)))
    things.append((3.4, 29.4, "willow", (3.4, 29.4, rng)))
    for u, v, along in (
        (15.6, 22.0, False),
        (22.4, 25.0, False),
        (34.4, 12.6, False),
        (9.0, 1.0, True),
        (27.0, 1.0, True),
        (11.0, 20.2, True),
    ):
        things.append((u, v, "bench", (u, v, along)))
    for u, v in ((16.4, 12.0), (21.6, 12.0), (16.4, 29.0), (21.6, 29.0), (4.0, 1.4), (34.0, 1.4)):
        things.append((u, v, "lamp", (u, v)))
    guests = (
        (12.0, 1.6, (236, 232, 222), "lady", (232, 120, 140)),
        (13.0, 1.2, (60, 62, 74), "gentleman", None),
        (22.5, 0.6, (150, 176, 210), "lady", (250, 250, 246)),
        (30.4, 1.8, (196, 120, 110), "lady", (246, 214, 120)),
        (38.6, 2.0, (70, 70, 60), "gentleman", None),
        (19.4, 15.0, (120, 140, 110), "lady", (240, 240, 236)),
        (18.6, 21.4, (70, 60, 56), "gentleman", None),
        (29.4, 20.6, (222, 196, 220), "lady", (170, 196, 236)),
        (40.4, 16.0, (60, 62, 74), "gentleman", None),
        (41.0, 15.4, (232, 220, 190), "lady", (214, 74, 80)),
        (33.6, 31.2, (176, 160, 196), "lady", (250, 246, 236)),
        (9.4, 19.6, (60, 76, 70), "gentleman", None),
        (8.4, 20.0, (240, 236, 226), "lady", (130, 176, 140)),
        (34.0, 8.0, (110, 80, 70), "gentleman", None),
    )
    for u, v, coat, kind, parasol in guests:
        things.append((u, v, "guest", (u, v, coat, kind, parasol)))
    draw = {
        "chestnut": _spa_chestnut,
        "beech": _spa_beech,
        "bed": _spa_flowerbed,
        "rotunda": lambda p: _spa_rotunda(p),
        "pond": _spa_pond,
        "swan": _spa_swan,
        "willow": _spa_willow,
        "bandstand": lambda p: _spa_bandstand(p),
        "bench": _spa_bench,
        "lamp": _spa_lamp,
        "guest": _spa_guest,
    }
    things.sort(key=lambda t: t[0] - t[1])
    _spa_kurhaus(p, rng)
    for u, v, kind, args in things:
        if _spa_behind(u, v):
            draw[kind](p, *args)
    _spa_colonnade_back(p, rng)
    _spa_colonnade_front(p, rng)
    for u, v, kind, args in things:
        if not _spa_behind(u, v):
            draw[kind](p, *args)
    return p.sprite()


def _spa_behind(u: float, v: float) -> bool:
    """Whether something standing at (u, v) is hidden behind the colonnade from the eye."""
    u0, u1, v0, v1 = SPA_COLONNADE
    lo = max(u0 - u, v - v1, 0.0)
    hi = min(u1 - u, v - v0)
    return lo <= hi
