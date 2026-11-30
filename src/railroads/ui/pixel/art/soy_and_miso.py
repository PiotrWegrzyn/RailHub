"""Soy sauce breweries and miso makers, small, big and mega, measured in metres by the house
(parts.METRE) and drawn as solid models.

A soy sauce brewery is a Japanese brewhouse: a kura storehouse over a base of namako tiles, hung
with black charred-cedar boards and plastered white, and a long vat hall of boards stained the
deep red-brown of soy whose roof runs on out over a row of huge cedar kioke vats bound in bamboo
hoops, a noren the colour of soy and a cedar ball, a sugidama, hung over its door. A big one has
a row of kura along its yard, a longer vat hall and a stack of great bamboo vat hoops; a mega one
is a famous old brewery round a courtyard of kura, with a shop of red-brown bengara lattice on
the street, a tall brick chimney of its own and casks loaded on a handcart.

A miso maker is a smaller workshop of warm ochre clay and dark timber under miso-brown tiles, its
yard set with wooden tubs of ripening miso weighted down with heaps of river stones on their
lids, straw bales of soybeans and white sacks of rice koji by the door and the beans steaming
over a clay stove. A big one adds an ochre storehouse, a koji room, a shed of bales and rows of
tubs; a mega one is a great miso works whose yard is a field of giant cedar barrels, each crowned
with a tall cone of river stones, beside a water tower of a great cedar tub."""

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

from railroads.ui.pixel.art.aircraft import (
    AIR_SITE,
    Facet,
    _air_block,
    _air_cast,
    _air_facing,
    _air_lit,
    _air_prism,
    _air_show,
    _air_thrown,
)
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import SHADED, Face, _ledge, _pane, _rod
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

type P3 = tuple[float, float, float]

SOY_CHAR: RGB = (44, 40, 40)
SOY_PLASTER: RGB = (236, 232, 220)
SOY_NAMAKO: RGB = (82, 86, 94)
SOY_KAWARA: RGB = (80, 84, 94)
SOY_GRANITE: RGB = (168, 164, 154)
SOY_CEDAR: RGB = (168, 116, 74)
SOY_AGED: RGB = (112, 66, 42)
SOY_DEEP: RGB = (98, 40, 28)
SOY_HALL: RGB = (88, 40, 30)
SOY_BENGARA: RGB = (132, 54, 38)
SOY_BAMBOO: RGB = (190, 170, 110)
HOOP: RGB = (104, 82, 52)
SOY_SUGI: RGB = (118, 112, 58)
SOY_TIMBER: RGB = (72, 52, 40)
SOY_DOORWAY: RGB = (34, 28, 26)
SOY_LABEL: RGB = (238, 226, 196)
SOY_BRICK: RGB = (150, 74, 54)

MISO_OCHRE: RGB = (206, 162, 100)
MISO_CLAY: RGB = (176, 128, 76)
MISO_BROWN: RGB = (142, 88, 46)
MISO_ROOF: RGB = (134, 88, 54)
MISO_TIMBER: RGB = (84, 58, 40)
MISO_TUB: RGB = (166, 118, 72)
MISO_LID: RGB = (200, 162, 112)
MISO_STRAW: RGB = (206, 178, 112)
MISO_KOJI: RGB = (240, 236, 222)
MISO_KAWARA: RGB = (56, 58, 66)
MISO_SKIRT: RGB = (58, 46, 38)
MISO_BOARDS: RGB = (122, 106, 90)
MISO_STONES: tuple[RGB, ...] = (
    (150, 148, 140),
    (172, 168, 158),
    (128, 126, 120),
    (188, 184, 174),
    (140, 134, 124),
)

INDIGO: RGB = (40, 54, 92)
SKIN: RGB = (226, 186, 150)
PINE: tuple[RGB, RGB, RGB] = ((38, 64, 42), (56, 88, 54), (84, 118, 70))
STEAM: RGB = (240, 240, 238)


def _sm_at(u: float, v: float, z: float = 0.0) -> Point:
    return AIR_SITE.at(u, v, z)


def _sm_steps(a: float, b: float, n: int) -> list[float]:
    return [a + (b - a) * k / n for k in range(n + 1)]


# Ground -----------------------------------------------------------------------------------


def _sm_rounded(
    points: Sequence[tuple[float, float]], r: float = 2.4, steps: int = 5
) -> list[tuple[float, float]]:
    """The outline `points` (u, v) with each corner worn round, `r` metres back along its sides."""
    out = []
    n = len(points)
    for i, (bu, bv) in enumerate(points):
        ends = []
        for au, av in (points[i - 1], points[(i + 1) % n]):
            length = math.hypot(au - bu, av - bv)
            d = min(r, length / 2.2) / length
            ends.append((bu + (au - bu) * d, bv + (av - bv) * d))
        (pu, pv), (qu, qv) = ends
        for k in range(steps + 1):
            t = k / steps
            out.append(
                (
                    (1 - t) ** 2 * pu + 2 * t * (1 - t) * bu + t * t * qu,
                    (1 - t) ** 2 * pv + 2 * t * (1 - t) * bv + t * t * qv,
                )
            )
    return out


def _sm_yard(
    p: Painter, points: Sequence[tuple[float, float]], seed: int, surface: str = "earth"
) -> None:
    """A yard of trodden `surface` over `points` (u, v), its corners worn round and its edge
    frayed into the grass, trodden bare in the middle where the grass grows back only here and
    there."""
    outline = _sm_rounded(points)
    lay_ground(p, AIR_SITE, outline, surface, seed=seed)
    cu = sum(u for u, _ in outline) / len(outline)
    cv = sum(v for _, v in outline) / len(outline)
    core = [(cu + (u - cu) * 0.8, cv + (v - cv) * 0.8) for u, v in outline]
    lay_ground(p, AIR_SITE, core, surface, fray=2.0, seed=seed + 1)


def _miso_patch(p: Painter, points: Sequence[tuple[float, float]], surface: str, seed: int) -> None:
    """A working patch of `surface` over `points` (u, v), only where the work is done, its edge
    frayed into the grass."""
    lay_ground(p, AIR_SITE, points, surface, seed=seed)


def _sm_site(points: Sequence[tuple[float, float]]) -> list[Point]:
    """The outline of the ground `points` (u, v) on the screen, which the shadows fall over."""
    return [_sm_at(u, v) for u, v in points]


def _sm_cast(
    p: Painter, ground: Sequence[Point], solids: Sequence[Sequence[P3]], deep: float
) -> None:
    """The shadows the blocks `solids` (their corners) throw over `ground`."""
    _air_cast(p, ground, [_air_thrown(s) for s in solids], deep)


def _sm_box(u0: float, u1: float, v0: float, v1: float, z: float) -> list[P3]:
    return [(u, v, h) for u in (u0, u1) for v in (v0, v1) for h in (0.0, z)]


# Walls ------------------------------------------------------------------------------------


def _sm_walls(
    p: Painter, u0: float, u1: float, v0: float, v1: float, z0: float, z1: float, colour: RGB
) -> tuple[Face, Face]:
    """A block of walls on u0..u1, v0..v1 from `z0` up to `z1`: its lit and shaded walls."""
    _air_show(p, _air_block(u0, u1, v0, v1, z0, z1, colour))
    return Face(AIR_SITE, u0, v0, True), Face(AIR_SITE, u1, v0, False)


def _sm_boards(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    colour: RGB = SOY_CHAR,
    batten: float = 0.9,
) -> None:
    """Weatherboards of charred cedar on a wall from `s0` to `s1` and `z0` to `z1`: dark lines
    under each board and battens pinning them every `batten` metres."""
    _pane(p, face, s0, s1, z0, z1, colour)
    z = z0 + 0.28
    while z < z1 - 0.05:
        _rod(p, face, (s0, z), (s1, z), 0.035, shade(colour, 0.66))
        z += 0.28
    s = s0 + batten / 2
    while s < s1 - 0.1:
        _rod(p, face, (s, z0), (s, z1), 0.1, shade(colour, 1.45))
        s += batten


def _sm_namako(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float) -> None:
    """A namako wall: square grey tiles set on their corners from `s0` to `s1` and `z0` to `z1`,
    their joints raised in white plaster in a lattice of diamonds."""
    _pane(p, face, s0, s1, z0, z1, SOY_NAMAKO)
    cell = 0.62
    c = s0 - z1 + cell / 2
    while c < s1 - z0:
        za, zb = max(z0, s0 - c), min(z1, s1 - c)
        if zb > za:
            _rod(p, face, (c + za, za), (c + zb, zb), 0.07, SOY_PLASTER)
        c += cell
    c = s0 + z0 + cell / 2
    while c < s1 + z1:
        za, zb = max(z0, c - s1), min(z1, c - s0)
        if zb > za:
            _rod(p, face, (c - za, za), (c - zb, zb), 0.07, SOY_PLASTER)
        c += cell
    _rod(p, face, (s0, z1), (s1, z1), 0.1, SOY_PLASTER)


def _sm_window(
    p: Painter, face: Face, s: float, z: float, wide: float, high: float, wall: RGB
) -> None:
    """A small storehouse window centred `s` along a wall with its foot `z` up: iron bars over
    the dark inside in a deep frame of plaster, a thick plaster shutter pushed aside and a tiny
    roof of tiles over it."""
    a, b = s - wide / 2, s + wide / 2
    _pane(p, face, a - 0.15, b + 0.15, z - 0.15, z + high + 0.15, shade(wall, 0.93), o=0.08)
    _pane(p, face, a, b, z, z + high, SOY_DOORWAY, o=0.08)
    for t in _sm_steps(a, b, 4)[1:-1]:
        _rod(p, face, (t, z), (t, z + high), 0.05, (70, 70, 74), o=0.1)
    _pane(p, face, b + 0.18, b + 0.18 + wide, z - 0.1, z + high + 0.1, wall, o=0.14)
    _ledge(p, face, a - 0.35, b + 0.25 + wide, z + high + 0.55, 0.35, 0.16, SOY_KAWARA)


def _sm_noren(
    p: Painter, face: Face, s0: float, s1: float, z: float, drop: float, colour: RGB, mark: RGB
) -> None:
    """A noren hung from a rod over a doorway from `s0` to `s1` along a wall, its top `z` up and
    `drop` long: three panels of `colour` with a round `mark` on the middle one."""
    _rod(p, face, (s0 - 0.12, z + 0.04), (s1 + 0.12, z + 0.04), 0.07, (150, 120, 80), 0.18)
    for k in range(3):
        a = s0 + (s1 - s0) * k / 3 + 0.03
        b = s0 + (s1 - s0) * (k + 1) / 3 - 0.03
        _pane(p, face, a, b, z - drop, z, colour, o=0.16)
        _pane(p, face, a, b, z - 0.12, z, shade(colour, 1.2), o=0.16)
    x, y = face.at((s0 + s1) / 2, z - drop * 0.45, 0.17)
    r = min(0.2, (s1 - s0) / 10) * M
    p.blob(x - r, y - r, x + r, y + r, mark)
    p.blob(x - r * 0.5, y - r * 0.5, x + r * 0.5, y + r * 0.5, colour)


def _sm_sugidama(p: Painter, x: float, y: float, r: float, colour: RGB) -> None:
    """A sugidama, a ball of cedar sprigs `r` metres round, hung by a cord from (x, y)."""
    m = M
    _bar(p, (x, y), (x, y + 0.25 * m), 0.05 * m, (54, 44, 36))
    cx, cy, rr = x, y + 0.25 * m + r * m, r * m
    for k in range(18):
        a = 2 * math.pi * k / 18
        tx, ty = cx + rr * math.cos(a), cy + rr * math.sin(a)
        s = 0.13 * m
        p.blob(
            tx - s,
            ty - s,
            tx + s,
            ty + s,
            shade(colour, 0.78 if math.sin(a) + math.cos(a) > 0 else 0.95),
        )
    p.blob(cx - rr, cy - rr, cx + rr, cy + rr, colour)
    p.blob(cx - 0.05 * m, cy - 0.05 * m, cx + rr * 0.96, cy + rr * 0.96, shade(colour, 0.8))
    p.blob(cx - rr * 0.78, cy - rr * 0.8, cx + 0.04 * m, cy, shade(colour, 1.24))
    p.blob(cx - rr * 0.55, cy - rr * 0.6, cx - rr * 0.2, cy - rr * 0.3, shade(colour, 1.42))


# Roofs ------------------------------------------------------------------------------------


def _sm_roof(
    p: Painter,
    ground: tuple[float, float, float, float],
    wall: float,
    rise: float,
    tile: RGB,
    gable: RGB | None,
    along_u: bool = True,
    eave: float = 0.7,
    verge: float = 0.45,
    heavy: bool = False,
    gable_drawn: Callable[[Face, float, float, float], None] | None = None,
) -> None:
    """A gabled roof of kawara tiles over the walls on `ground` (u0, u1, v0, v1), `wall` high,
    its ridge `rise` over the eaves' wall line and running along u or along v: the gable ends
    filled with `gable` (and whatever `gable_drawn` adds on the one in view), the slopes ribbed
    with rows of round tiles ending in a dark line along the eaves, a thick ridge, heavier on a
    storehouse, ending in raised ridge tiles."""
    u0, u1, v0, v1 = ground
    if along_u:
        a0, a1, b0, b1 = u0, u1, v0, v1

        def at(a: float, b: float, z: float) -> P3:
            return a, b, z
    else:
        a0, a1, b0, b1 = v0, v1, u0, u1

        def at(a: float, b: float, z: float) -> P3:
            return b, a, z

    bm = (b0 + b1) / 2
    half = (b1 - b0) / 2
    pitch = rise / half
    ze = wall - eave * pitch
    zr = wall + rise
    lo, hi = a0 - verge, a1 + verge
    inside = at((a0 + a1) / 2, bm, wall - 1)
    if gable is not None:
        ends = [
            Facet((at(a, b0, wall), at(a, b1, wall), at(a, bm, zr - 0.05)), gable, inside)
            for a in (a0, a1)
        ]
        _air_show(p, ends)
        if gable_drawn is not None:
            if along_u:
                gable_drawn(Face(AIR_SITE, u1, v0, False), v1 - v0, wall, zr)
            else:
                gable_drawn(Face(AIR_SITE, u0, v0, True), u1 - u0, wall, zr)
    slopes = []
    for b in (b0 - eave, b1 + eave):
        slopes.append(
            Facet((at(lo, b, ze), at(hi, b, ze), at(hi, bm, zr), at(lo, bm, zr)), tile, inside)
        )
    thick = 0.26 if heavy else 0.2
    edges = []
    for b in (b0 - eave, b1 + eave):
        edges.append(
            Facet(
                (at(lo, b, ze), at(hi, b, ze), at(hi, b, ze - thick), at(lo, b, ze - thick)),
                shade(tile, 0.62),
                inside,
            )
        )
        for a in (lo, hi):
            edges.append(
                Facet(
                    (at(a, b, ze), at(a, bm, zr), at(a, bm, zr - thick), at(a, b, ze - thick)),
                    shade(tile, 0.62),
                    inside,
                )
            )
    _air_show(p, edges)
    _air_show(p, slopes)
    rows = max(2, round((hi - lo) / 0.34))
    for b in (b0 - eave, b1 + eave):
        n = slopes[0 if b < bm else 1]
        if _air_facing(n) is None:
            continue
        for k in range(1, rows):
            a = lo + (hi - lo) * k / rows
            top = _sm_at(*at(a, bm + (b - bm) * 0.04, zr))
            foot = _sm_at(*at(a, b, ze))
            _bar(p, top, foot, 0.06 * M, shade(tile, 0.76))
            p.blob(
                foot[0] - 0.09 * M,
                foot[1] - 0.05 * M,
                foot[0] + 0.09 * M,
                foot[1] + 0.11 * M,
                shade(tile, 0.55),
            )
        _bar(p, _sm_at(*at(lo, b, ze)), _sm_at(*at(hi, b, ze)), 0.12 * M, shade(tile, 0.5))
    w = 0.34 if heavy else 0.24
    hz = 0.5 if heavy else 0.32
    if along_u:
        ridge = _air_block(
            lo + 0.05, hi - 0.05, bm - w, bm + w, zr - 0.15, zr + hz, shade(tile, 0.86)
        )
    else:
        ridge = _air_block(
            bm - w, bm + w, lo + 0.05, hi - 0.05, zr - 0.15, zr + hz, shade(tile, 0.86)
        )
    _air_show(p, ridge)
    if heavy:
        for z in (zr + 0.05, zr + 0.22):
            _bar(
                p,
                _sm_at(*at(lo + 0.1, bm - w - 0.01, z)),
                _sm_at(*at(hi - 0.1, bm - w - 0.01, z)),
                0.06 * M,
                (222, 220, 212),
            )
    else:
        _bar(
            p,
            _sm_at(*at(lo + 0.1, bm - w - 0.01, zr)),
            _sm_at(*at(hi - 0.1, bm - w - 0.01, zr)),
            0.05 * M,
            (214, 212, 204),
        )
    for a in (lo + 0.05, hi - 0.05):
        big = 0.42 if heavy else 0.3
        if along_u:
            block = _air_block(
                a - 0.22, a + 0.22, bm - big, bm + big, zr, zr + hz + 0.35, shade(tile, 0.72)
            )
        else:
            block = _air_block(
                bm - big, bm + big, a - 0.22, a + 0.22, zr, zr + hz + 0.35, shade(tile, 0.72)
            )
        _air_show(p, block)
        x, y = _sm_at(*at(a, bm, zr + hz + 0.35))
        p.polygon(
            [(x - 0.35 * M, y + 0.1 * M), (x + 0.1 * M, y - 0.32 * M), (x + 0.4 * M, y + 0.08 * M)],
            shade(tile, 0.62),
        )


def _sm_pent(
    p: Painter, face: Face, s0: float, s1: float, z: float, out: float, drop: float, tile: RGB
) -> None:
    """A pent roof of tiles jutting `out` from a wall from `s0` to `s1` along it, from `z` up the
    wall falling `drop` to its eave, with a dark line of tile ends along its eave."""
    a = face.at
    p.polygon([a(s0, z), a(s1, z), a(s1, z - drop, out), a(s0, z - drop, out)], shade(tile, 1.05))
    rows = max(2, round((s1 - s0) / 0.34))
    for k in range(1, rows):
        s = s0 + (s1 - s0) * k / rows
        _bar(p, a(s, z), a(s, z - drop, out), 0.06 * M, shade(tile, 0.8))
    p.polygon(
        [
            a(s0, z - drop, out),
            a(s1, z - drop, out),
            a(s1, z - drop - 0.2, out),
            a(s0, z - drop - 0.2, out),
        ],
        shade(tile, 0.55),
    )


# Vats, casks and tubs -----------------------------------------------------------------------


def _sm_ring(
    p: Painter,
    u: float,
    v: float,
    z: float,
    r: float,
    wide: float,
    colour: RGB,
    part: str = "front",
) -> None:
    """A hoop `r` round lying level at (u, v, z), `wide` thick: its half towards the eye, the
    half away from it, or all of it."""
    n = 28
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        am = (a0 + a1) / 2
        front = math.cos(am) - math.sin(am) > 0
        if part == "front" and not front or part == "back" and front:
            continue
        tone = _air_lit(colour, (math.cos(am), math.sin(am), 0.4))
        if not front:
            tone = shade(colour, 0.7)
        a = _sm_at(u + r * math.cos(a0), v + r * math.sin(a0), z)
        b = _sm_at(u + r * math.cos(a1), v + r * math.sin(a1), z)
        _bar(p, a, b, wide * M, tone)


def _sm_staves(
    p: Painter, u: float, v: float, z0: float, z1: float, r0: float, r1: float, n: int, colour: RGB
) -> None:
    """Dark joints between the staves of a tub on its side towards the eye."""
    for k in range(n):
        a = 2 * math.pi * k / n + math.pi / n
        if math.cos(a) - math.sin(a) < 0.25:
            continue
        _bar(
            p,
            _sm_at(u + r0 * math.cos(a), v + r0 * math.sin(a), z0 + 0.05),
            _sm_at(u + r1 * math.cos(a), v + r1 * math.sin(a), z1 - 0.03),
            0.035 * M,
            shade(colour, 0.7),
        )


def _sm_kioke(
    p: Painter, u: float, v: float, r: float, high: float, colour: RGB = SOY_CEDAR, lid: bool = True
) -> None:
    """A great kioke vat of cedar staves `r` round and `high` tall, bound with three plaited
    bamboo hoops, the soy soaked into its staves over the years darkening its foot, under a lid
    of planks or, if not `lid`, open."""
    sides = 22
    _air_show(p, _air_prism(u, v, 0, high, r, r * 0.96, sides, colour))
    _air_show(
        p,
        _air_prism(u, v, 0, high * 0.3, r * 1.002, r * 0.99, sides, SOY_AGED, cap=False),
    )
    _sm_staves(p, u, v, 0, high, r, r * 0.96, sides, colour)
    for f in (0.12, 0.5, 0.88):
        rr = r * (1 - 0.04 * f) + 0.03
        _sm_ring(p, u, v, high * f, rr, 0.13, HOOP)
        _sm_ring(p, u, v, high * f + 0.07, rr, 0.04, shade(HOOP, 1.3))
    top = r * 0.96
    if lid:
        for k in range(-3, 4):
            w = top * math.sqrt(max(0.0, 1 - (k / 3.6) ** 2))
            a = _sm_at(u - w, v + k * top / 3.6, high + 0.02)
            b = _sm_at(u + w, v + k * top / 3.6, high + 0.02)
            _bar(p, a, b, 0.05 * M, shade(colour, 1.2))
    else:
        pts = [
            _sm_at(u + top * 0.9 * math.cos(t), v + top * 0.9 * math.sin(t), high)
            for t in _sm_steps(0, 2 * math.pi, 24)
        ]
        p.polygon(pts, (58, 30, 22))
    _sm_ring(p, u, v, high, top, 0.1, shade(colour, 0.6), "all")


def _sm_taru(
    p: Painter,
    u: float,
    v: float,
    z: float = 0,
    r: float = 0.3,
    high: float = 0.62,
    label: bool = True,
) -> None:
    """A cask of soy sauce of pale cedar on its end, two bamboo hoops round it, a lid on top and a
    paper label on its side."""
    _air_show(p, _air_prism(u, v, z, z + high, r, r * 0.94, 12, (186, 140, 92)))
    for f in (0.18, 0.82):
        _sm_ring(p, u, v, z + high * f, r * (1 - 0.06 * f) + 0.02, 0.12, (160, 140, 88))
    if label:
        a = -math.pi / 4
        x, y = _sm_at(u + r * math.cos(a) * 1.02, v + r * math.sin(a) * 1.02, z + high * 0.5)
        p.rect(x - 0.13 * M, y - 0.17 * M, x + 0.13 * M, y + 0.17 * M, SOY_LABEL)
        p.blob(x - 0.07 * M, y - 0.07 * M, x + 0.07 * M, y + 0.07 * M, SOY_DEEP)


def _sm_taru_stack(p: Painter, u: float, v: float, cols: int, rows: int, tiers: int) -> None:
    """Casks of soy sauce stood in a block `cols` along u and `rows` along v, `tiers` high,
    each tier one fewer each way."""
    d = 0.64
    for t in range(tiers):
        spots = [
            (u + (i + 0.5 * t) * d, v + (j + 0.5 * t) * d)
            for i in range(cols - t)
            for j in range(rows - t)
        ]
        for su, sv in sorted(spots, key=lambda q: q[0] - q[1]):
            _sm_taru(p, su, sv, t * 0.62)


def _sm_hoops(p: Painter, u: float, v: float, r: float, count: int) -> None:
    """A loose stack of great plaited bamboo vat hoops `r` round lying on the ground at (u, v),
    each a little off the one under it."""
    rings = [
        (u + 0.14 * ((k * 5) % 3 - 1), v + 0.12 * ((k * 7) % 3 - 1), 0.07 + 0.17 * k)
        for k in range(count)
    ]
    for ru, rv, z in rings:
        _sm_ring(p, ru, rv, z, r, 0.12, shade(SOY_BAMBOO, 0.8), "back")
    for ru, rv, z in rings:
        _sm_ring(p, ru, rv, z - 0.05, r, 0.05, shade(SOY_BAMBOO, 0.5), "front")
        _sm_ring(p, ru, rv, z, r, 0.12, SOY_BAMBOO, "front")


def _sm_stone_heap(
    p: Painter, u: float, v: float, z: float, r: float, rng: random.Random, tall: float = 1.0
) -> None:
    """River stones heaped on a tub's lid at (u, v, z), `r` across at the foot, in layers
    narrowing to one on top, `tall` times as steep as a usual heap."""
    stones = []
    layer = 0
    rr = r * 0.8
    size = max(0.17, r * 0.3)
    while rr > size * 0.4:
        n = max(1, round(2 * math.pi * rr / (size * 1.6)))
        turn = rng.uniform(0, math.pi)
        for k in range(n):
            a = turn + 2 * math.pi * k / n
            stones.append(
                (u + rr * math.cos(a), v + rr * math.sin(a), z + layer * size * 1.0 * tall)
            )
        layer += 1
        rr -= size * 1.05
    stones.append((u, v, z + layer * size * 1.0 * tall))
    for su, sv, sz in sorted(stones, key=lambda q: q[0] - q[1] + q[2] * 2):
        x, y = _sm_at(su, sv, sz + size * 0.3)
        s = size * rng.uniform(0.8, 1.05) * M
        colour = rng.choice(MISO_STONES)
        p.blob(x - s, y - s * 0.62, x + s, y + s * 0.68, shade(colour, 0.78))
        p.blob(x - s * 0.95, y - s * 0.7, x + s * 0.8, y + s * 0.45, colour)
        p.blob(x - s * 0.6, y - s * 0.55, x - s * 0.05, y - s * 0.15, shade(colour, 1.16))


def _sm_tub(
    p: Painter,
    u: float,
    v: float,
    r: float,
    high: float,
    rng: random.Random,
    colour: RGB = MISO_TUB,
    heap: float = 1.0,
) -> None:
    """A wooden tub of ripening miso `r` round and `high` tall, bound with two hoops, a lid of
    planks dropped onto the miso inside and river stones heaped on it to press it down."""
    sides = 16
    _air_show(p, _air_prism(u, v, 0, high, r, r * 1.03, sides, colour, cap=False))
    _sm_staves(p, u, v, 0, high, r, r * 1.03, sides, colour)
    for f in (0.2, 0.78):
        _sm_ring(p, u, v, high * f, r * (1 + 0.03 * f) + 0.02, 0.16, shade(colour, 0.62))
    top = [
        _sm_at(u + r * 1.03 * math.cos(t), v + r * 1.03 * math.sin(t), high)
        for t in _sm_steps(0, 2 * math.pi, 24)
    ]
    p.polygon(top, shade(colour, 0.5))
    lid = [
        _sm_at(u + r * 0.9 * math.cos(t), v + r * 0.9 * math.sin(t), high - 0.06)
        for t in _sm_steps(0, 2 * math.pi, 24)
    ]
    p.polygon(lid, MISO_LID)
    for k in (-1, 0, 1):
        w = r * 0.9 * math.sqrt(1 - (k * 0.33) ** 2)
        _bar(
            p,
            _sm_at(u - w, v + k * r * 0.3, high - 0.06),
            _sm_at(u + w, v + k * r * 0.3, high - 0.06),
            0.04 * M,
            shade(MISO_LID, 0.8),
        )
    _sm_ring(p, u, v, high, r * 1.03, 0.08, shade(colour, 1.15), "front")
    _sm_stone_heap(p, u, v, high - 0.06, r * 0.86 * heap if heap < 1 else r * 0.86, rng, heap)


# Sacks, bales, people and trees -------------------------------------------------------------


def _sm_bale(
    p: Painter, u: float, v: float, z: float, long: float, r: float, colour: RGB = MISO_STRAW
) -> None:
    """A straw bale of beans `long` metres long and `r` round lying along u at (u, v, z),
    bulging between its two straw ropes, its plaited end lid towards the eye."""
    n = 20

    def ring(uu: float, rr: float) -> list[P3]:
        return [
            (uu, v + rr * math.cos(t), z + r + rr * math.sin(t))
            for t in _sm_steps(0, 2 * math.pi, n)
        ]

    slices = 8
    for k in range(slices + 1):
        f = k / slices
        rr = r * (0.82 + 0.18 * math.sin(math.pi * f))
        pts = ring(u + long * f, rr)
        for a, b in pairwise(pts):
            t = math.atan2(a[2] - z - r, a[1] - v)
            tone = 0.8 + 0.22 * math.sin(t) - 0.1 * math.cos(t)
            p.polygon([_sm_at(u + long * f, v, z + r), _sm_at(*a), _sm_at(*b)], shade(colour, tone))
    for f in (0.24, 0.76):
        rr = r * (0.82 + 0.18 * math.sin(math.pi * f)) + 0.01
        pts = [q for q in ring(u + long * f, rr) if math.atan2(q[2] - z - r, q[1] - v) > -0.6]
        for a, b in pairwise(pts):
            _bar(p, _sm_at(*a), _sm_at(*b), 0.07 * M, shade(colour, 0.62))
    end = [_sm_at(*q) for q in ring(u + long, r * 0.8)]
    p.polygon(end, shade(colour, 0.92))
    x, y = _sm_at(u + long, v, z + r)
    for k in range(6):
        t = math.pi * k / 3
        _bar(
            p,
            (x, y),
            _sm_at(u + long, v + r * 0.7 * math.cos(t), z + r + r * 0.7 * math.sin(t)),
            0.03 * M,
            shade(colour, 0.7),
        )
    p.blob(x - 0.07 * M, y - 0.07 * M, x + 0.07 * M, y + 0.07 * M, shade(colour, 0.6))


def _sm_sack(p: Painter, u: float, v: float, colour: RGB, high: float = 0.75) -> None:
    """A full cloth sack standing on the ground at (u, v), tied at its neck."""
    x, y = _sm_at(u, v)
    w = 0.3 * M
    p.blob(x - w, y - high * 0.8 * M, x + w, y + 0.1 * M, shade(colour, 0.86))
    p.blob(x - w * 0.92, y - high * 0.85 * M, x + w * 0.6, y - 0.05 * M, colour)
    p.blob(x - w * 0.6, y - high * 0.72 * M, x - w * 0.1, y - high * 0.35 * M, shade(colour, 1.06))
    p.blob(x - 0.12 * M, y - high * 1.06 * M, x + 0.12 * M, y - high * 0.82 * M, shade(colour, 0.9))
    _bar(
        p,
        (x - 0.12 * M, y - high * 0.86 * M),
        (x + 0.12 * M, y - high * 0.84 * M),
        0.05 * M,
        (150, 120, 80),
    )


def _sm_person(
    p: Painter,
    u: float,
    v: float,
    coat: RGB,
    head: str = "band",
    bend: float = 0.0,
    z: float = 0.0,
) -> None:
    """A worker 1.7 m tall standing at (u, v), `z` up, in a short coat and dark breeches, a white
    cloth tied round the head (`head` "band"), a straw hat ("hat") or a dark topknot ("hair"),
    stooping `bend`."""
    x, y = _sm_at(u, v, z)
    legs = (54, 48, 46)
    _bar(p, (x - 0.1 * M, y), (x - 0.08 * M, y - 0.8 * M), 0.16 * M, shade(legs, 0.85))
    _bar(p, (x + 0.1 * M, y), (x + 0.08 * M, y - 0.8 * M), 0.16 * M, shade(legs, 0.7))
    lean = bend * 0.35 * M
    body = [(-0.24, 0.75, 0), (0.24, 0.75, 0), (0.21, 1.42, 1), (-0.23, 1.42, 1)]
    p.polygon([(x + a * M + lean * t, y - b * M) for a, b, t in body], coat)
    p.polygon(
        [
            (x + 0.05 * M, y - 0.75 * M),
            (x + 0.24 * M, y - 0.75 * M),
            (x + 0.21 * M + lean, y - 1.42 * M),
            (x + 0.05 * M + lean, y - 1.42 * M),
        ],
        shade(coat, 0.75),
    )
    _bar(p, (x - 0.24 * M, y - 0.82 * M), (x + 0.24 * M, y - 0.82 * M), 0.08 * M, (226, 222, 210))
    hx, hy = x + lean, y - 1.58 * M
    p.blob(hx - 0.13 * M, hy - 0.15 * M, hx + 0.13 * M, hy + 0.14 * M, SKIN)
    if head == "band":
        p.blob(hx - 0.13 * M, hy - 0.17 * M, hx + 0.13 * M, hy - 0.04 * M, (40, 34, 30))
        _bar(
            p,
            (hx - 0.14 * M, hy - 0.06 * M),
            (hx + 0.14 * M, hy - 0.06 * M),
            0.07 * M,
            (244, 242, 236),
        )
    elif head == "hat":
        p.polygon(
            [(hx - 0.36 * M, hy - 0.04 * M), (hx, hy - 0.32 * M), (hx + 0.36 * M, hy - 0.04 * M)],
            (204, 178, 112),
        )
        _bar(
            p,
            (hx - 0.36 * M, hy - 0.04 * M),
            (hx + 0.36 * M, hy - 0.04 * M),
            0.05 * M,
            (150, 126, 76),
        )
    else:
        p.blob(hx - 0.13 * M, hy - 0.18 * M, hx + 0.13 * M, hy - 0.02 * M, (40, 34, 30))


def _sm_pine(p: Painter, u: float, v: float, high: float, rng: random.Random) -> None:
    """A Japanese black pine `high` tall: a crooked dark trunk leaning out and flat clouds of
    needles pruned in tiers along its boughs."""
    x, y = _sm_at(u, v)
    m = M
    trunk = [(x, y)]
    for k in range(1, 5):
        trunk.append((x + rng.uniform(-0.35, 0.35) * m + k * 0.25 * m, y - high * k / 5 * m))
    for a, b in pairwise(trunk):
        _bar(p, a, b, 0.3 * m, (78, 66, 56))
        _bar(p, (a[0] - 0.07 * m, a[1]), (b[0] - 0.07 * m, b[1]), 0.08 * m, (112, 98, 84))
    pads = []
    for k, (tx, ty) in enumerate(trunk[2:], start=2):
        for side in (-1, 1):
            if rng.random() < 0.25:
                continue
            reach = rng.uniform(0.8, 1.6) * m
            px, py = tx + side * reach, ty + rng.uniform(-0.3, 0.2) * m
            _bar(p, (tx, ty), (px, py), 0.12 * m, (78, 66, 56))
            pads.append((px, py, rng.uniform(0.8, 1.2) * m * (1.2 - 0.12 * k)))
    tx, ty = trunk[-1]
    pads.append((tx, ty - 0.3 * m, 1.0 * m))
    for px, py, s in pads:
        p.blob(px - s, py - s * 0.42, px + s, py + s * 0.38, PINE[0])
        p.blob(px - s * 0.9, py - s * 0.52, px + s * 0.7, py + s * 0.16, PINE[1])
        p.blob(px - s * 0.7, py - s * 0.52, px + s * 0.1, py - s * 0.12, PINE[2])


def _sm_persimmon(p: Painter, u: float, v: float, high: float, rng: random.Random) -> None:
    """A persimmon tree `high` tall in autumn: a short grey trunk forking into crooked boughs, a
    round crown of yellowing leaves and orange fruit hanging all over it."""
    x, y = _sm_at(u, v)
    m = M
    bark = (92, 80, 70)
    fork = (x + 0.1 * m, y - high * 0.35 * m)
    _bar(p, (x, y), fork, 0.26 * m, bark)
    for dx in (-1.0, 0.2, 1.1):
        _bar(p, fork, (fork[0] + dx * m, fork[1] - high * 0.3 * m), 0.14 * m, bark)
    cx, cy = x + 0.1 * m, y - high * 0.68 * m
    w, h = high * 0.36 * m, high * 0.3 * m
    leaves = ((96, 104, 46), (134, 132, 56), (176, 156, 70))
    for k, tone in enumerate(leaves):
        for _ in range(9 - 2 * k):
            dx, dy = rng.uniform(-0.8, 0.8 - 0.3 * k) * w, rng.uniform(-0.7, 0.6 - 0.3 * k) * h
            r = rng.uniform(0.35, 0.5) * w
            p.blob(cx + dx - r, cy + dy - r * 0.8, cx + dx + r, cy + dy + r * 0.8, tone)
    for _ in range(14):
        dx, dy = rng.uniform(-0.85, 0.85) * w, rng.uniform(-0.6, 0.8) * h
        r = 0.13 * m
        p.blob(cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r, (232, 118, 34))
        p.blob(cx + dx - r * 0.6, cy + dy - r * 0.7, cx + dx, cy + dy - r * 0.1, (250, 170, 70))


def _sm_steam(p: Painter, x: float, y: float, high: float, rng: random.Random) -> None:
    """A plume of steam rising `high` metres from (x, y), thinning as it drifts right."""
    blobs = []
    for k in range(7):
        f = k / 6
        r = (0.35 + 0.5 * f) * M
        cx = x + f * 1.4 * M + rng.uniform(-0.15, 0.15) * M
        cy = y - f * high * M
        blobs.append((cx - r, cy - r, cx + r, cy + r))
    p.soft(blobs, STEAM, 0.75, 0.35)


def _sm_wheel(p: Painter, u: float, v: float, zc: float, r: float, along_u: bool) -> None:
    """A spoked wooden cart wheel `r` round on its axle at (u, v, zc), turning along u or v."""

    def at(t: float, rr: float) -> Point:
        if along_u:
            return _sm_at(u + rr * math.cos(t), v, zc + rr * math.sin(t))
        return _sm_at(u, v + rr * math.cos(t), zc + rr * math.sin(t))

    wood = (120, 86, 56)
    rim = [at(t, r) for t in _sm_steps(0, 2 * math.pi, 24)]
    for a, b in pairwise(rim):
        _bar(p, a, b, 0.14 * M, shade(wood, 0.8))
    for k in range(8):
        t = math.pi * k / 4
        _bar(p, at(t, 0.1), at(t, r * 0.95), 0.06 * M, wood)
    x, y = at(0, 0)
    p.blob(x - 0.12 * M, y - 0.12 * M, x + 0.12 * M, y + 0.12 * M, shade(wood, 0.7))


def _sm_handcart(
    p: Painter, u: float, v: float, load: Callable[[float], None] | None = None
) -> None:
    """A big two-wheeled handcart, a daihachi-guruma, its bed 2.6 m long along u with its
    shafts reaching out towards the eye and resting on the ground, `load` drawn on its bed."""
    wood = (156, 118, 76)
    zb = 0.62
    _sm_wheel(p, u + 1.2, v + 1.2, 0.55, 0.55, True)
    _air_show(p, _air_block(u, u + 2.6, v, v + 1.15, zb, zb + 0.1, wood))
    for vv in (v + 0.05, v + 1.1):
        _bar(
            p, _sm_at(u + 2.6, vv, zb + 0.1), _sm_at(u + 4.2, vv, 0.05), 0.12 * M, shade(wood, 0.9)
        )
    _bar(p, _sm_at(u + 4.1, v, 0.12), _sm_at(u + 4.1, v + 1.15, 0.12), 0.1 * M, shade(wood, 0.8))
    if load is not None:
        load(zb + 0.1)
    _sm_wheel(p, u + 1.2, v - 0.05, 0.55, 0.55, True)


# The soy sauce brewery ---------------------------------------------------------------------


def _soy_kura(
    p: Painter,
    ground: tuple[float, float, float, float],
    wall: float,
    rise: float,
    along_u: bool,
    door: str | None,
    windows: int = 1,
    crest: bool = False,
    boards: float = 0.0,
) -> None:
    """A kura storehouse on `ground` (u0, u1, v0, v1) `wall` high: a granite plinth, namako
    tiles up to a white ledge, hung with boards of black charred cedar up to `boards` if it is
    given, white plaster above with small barred windows under tiny tile roofs, a deep stepped doorway of plaster on the `door` wall ("lit" or "shaded") under its
    own little roof, and a heavy tiled roof with a thick white-striped ridge."""
    u0, u1, v0, v1 = ground
    _air_show(p, _air_block(u0 - 0.15, u1 + 0.15, v0 - 0.15, v1 + 0.15, 0, 0.45, SOY_GRANITE))
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0.45, wall, SOY_PLASTER)
    band = 1.5
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _sm_namako(p, face, 0, long, 0.45, band)
        if boards:
            _sm_boards(p, face, 0, long, band + 0.15, boards, SOY_CHAR, 0.95)
            _rod(p, face, (0, boards), (long, boards), 0.14, SOY_TIMBER, 0.05)
        _ledge(p, face, 0, long, band + 0.18, 0.16, 0.18, SOY_PLASTER)
        _ledge(p, face, 0, long, wall, 0.28, 0.4, SOY_PLASTER)
        _ledge(p, face, 0, long, wall - 0.4, 0.16, 0.2, SOY_PLASTER)
    for face, long, name in ((lit, u1 - u0, "lit"), (side, v1 - v0, "shaded")):
        gabled = (name == "shaded") == along_u
        if name == door:
            mid = long / 2
            _pane(p, face, mid - 1.05, mid + 1.05, 0.45, 2.75, shade(SOY_PLASTER, 0.9), o=0.12)
            _pane(p, face, mid - 0.85, mid + 0.85, 0.45, 2.55, shade(SOY_PLASTER, 0.8), o=0.2)
            _pane(p, face, mid - 0.65, mid + 0.65, 0.45, 2.35, SOY_DOORWAY, o=0.2)
            _pane(p, face, mid - 0.55, mid + 0.55, 0.45, 2.2, (66, 50, 40), o=0.1)
            for s in _sm_steps(mid - 0.5, mid + 0.5, 5):
                _rod(p, face, (s, 0.5), (s, 2.15), 0.04, (40, 32, 28), 0.11)
            for s0 in (mid - 1.85, mid + 1.1):
                _pane(p, face, s0, s0 + 0.75, 0.5, 2.6, SOY_PLASTER, o=0.3)
                _pane(p, face, s0 + 0.1, s0 + 0.65, 0.6, 2.5, shade(SOY_PLASTER, 0.94), o=0.32)
            _sm_pent(p, face, mid - 1.5, mid + 1.5, 3.3, 0.8, 0.35, SOY_KAWARA)
            if windows and wall > 5.5:
                _sm_window(p, face, mid - 0.4, wall - 2.0, 0.8, 0.8, SOY_PLASTER)
        elif not gabled or wall > 5.5:
            for k in range(windows):
                s = long * (k + 1) / (windows + 1)
                _sm_window(p, face, s - 0.4, wall - 2.0, 0.8, 0.8, SOY_PLASTER)

    def gable(face: Face, long: float, z0: float, zr: float) -> None:
        _rod(p, face, (0.2, z0 + 0.25), (long - 0.2, z0 + 0.25), 0.12, shade(SOY_PLASTER, 0.9))
        if crest:
            x, y = face.at(long / 2, z0 + (zr - z0) * 0.42, 0.05)
            r = 0.45 * M
            p.blob(x - r, y - r, x + r, y + r, shade(SOY_PLASTER, 0.75))
            p.blob(x - r * 0.75, y - r * 0.75, x + r * 0.75, y + r * 0.75, SOY_DEEP)
            p.blob(x - r * 0.35, y - r * 0.35, x + r * 0.35, y + r * 0.35, shade(SOY_PLASTER, 0.75))

    _sm_roof(p, ground, wall, rise, SOY_KAWARA, SOY_PLASTER, along_u, 0.65, 0.4, True, gable)


def _soy_vat_hall(
    p: Painter,
    ground: tuple[float, float, float, float],
    wall: float,
    rise: float,
    vats: Sequence[float],
    lean: float = 2.6,
    door: tuple[float, float] | None = None,
    vent: bool = False,
) -> None:
    """A long vat hall on `ground` (u0, u1, v0, v1), its ridge along u, walled in black
    charred-cedar boards under a strip of white plaster, its roof carried on out over a lean-to
    `lean` deep on posts along its lit side, where great kioke vats stand at `vats` (u), and if
    `vent` a raised ventilator of slats along its ridge under a little roof of its own."""
    u0, u1, v0, v1 = ground
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0, wall, SOY_HALL)
    _air_show(p, _air_block(u0, u1, v0 - 0.02, v1, 0, 0.35, SOY_GRANITE))
    _sm_boards(p, lit, 0, u1 - u0, 0.35, wall - 1.0, SOY_HALL)
    _sm_boards(p, side, 0, v1 - v0, 0.35, wall - 1.0, SOY_HALL)
    _pane(p, lit, 0, u1 - u0, wall - 1.0, wall, SOY_PLASTER)
    _pane(p, side, 0, v1 - v0, wall - 1.0, wall, SOY_PLASTER)
    for s in _sm_steps(0, u1 - u0, max(2, round((u1 - u0) / 3))):
        _rod(p, lit, (s, 0.35), (s, wall), 0.2, SOY_TIMBER)
    for s in _sm_steps(0, v1 - v0, max(2, round((v1 - v0) / 3))):
        _rod(p, side, (s, 0.35), (s, wall), 0.2, SOY_TIMBER)
    _rod(p, lit, (0, wall - 1.0), (u1 - u0, wall - 1.0), 0.16, SOY_TIMBER)
    _rod(p, side, (0, wall - 1.0), (v1 - v0, wall - 1.0), 0.16, SOY_TIMBER)
    if door is not None:
        s0, s1 = door
        _pane(p, lit, s0, s1, 0.35, wall - 1.3, SOY_DOORWAY)
        _pane(p, lit, s0 + 0.1, s1 - 0.1, 0.35, 0.9, (58, 40, 30))
    for u in vats:
        _sm_kioke(p, u, v0 - lean * 0.5, min(1.05, lean * 0.42), 2.3)
    lean_wall = wall - 1.2
    for u in _sm_steps(u0 + 0.2, u1 - 0.2, max(2, round((u1 - u0) / 3.2))):
        _air_show(
            p,
            _air_block(
                u - 0.11, u + 0.11, v0 - lean - 0.1, v0 - lean + 0.12, 0, lean_wall, SOY_TIMBER
            ),
        )
    pent = Face(AIR_SITE, u0, v0, True)
    _sm_pent(p, pent, -0.3, u1 - u0 + 0.3, wall - 0.4, lean + 0.4, 1.0, SOY_KAWARA)
    _rod(p, pent, (-0.3, lean_wall), (u1 - u0 + 0.3, lean_wall), 0.18, SOY_TIMBER, lean)
    _sm_roof(p, ground, wall, rise, SOY_KAWARA, SOY_HALL, True, 0.6, 0.4)
    if vent:
        zr = wall + rise
        vm = (v0 + v1) / 2
        box = (u0 + 2.2, u1 - 2.2, vm - 0.75, vm + 0.75)
        lit, side = _sm_walls(p, *box, zr - 0.3, zr + 1.0, SOY_CHAR)
        for face, long in ((lit, box[1] - box[0]), (side, 1.5)):
            for s in _sm_steps(0.1, long - 0.1, max(2, round(long / 0.3))):
                _rod(p, face, (s, zr + 0.1), (s, zr + 0.9), 0.06, (92, 84, 78))
        _sm_roof(
            p,
            (box[0], box[1], vm - 0.75, vm + 0.75),
            zr + 1.0,
            0.7,
            SOY_KAWARA,
            SOY_CHAR,
            True,
            0.5,
            0.35,
        )


def soy_sauce_brewery() -> Sprite:
    """A soy sauce brewery: a kura storehouse over a base of namako tiles, hung with black
    charred-cedar boards and plastered white above, under a heavy tiled roof, beside a long vat
    hall of black boards whose roof runs on out over three great cedar kioke vats bound in
    bamboo; at the hall's door a noren the deep red-brown of soy and a sugidama of cedar hung
    from the eaves, casks of soy stacked by the door, a handcart loaded with casks, a worker and
    a black pine by the storehouse."""
    rng = random.Random(11)
    p = Painter(56, 52, (26, 36))
    yard_pts = [(11.0, 17.2), (33.5, 17.2), (33.5, 31.5), (11.0, 31.5)]
    ground = _sm_site(yard_pts)
    _sm_yard(
        p,
        [
            (11.2, 23.0),
            (13.0, 19.6),
            (17.5, 17.8),
            (24.0, 17.6),
            (30.5, 18.4),
            (33.4, 21.0),
            (33.4, 31.2),
            (11.2, 31.2),
        ],
        150,
        "gravel",
    )
    kura = (11.8, 17.8, 23.8, 30.8)
    hall = (19.0, 32.0, 25.6, 30.6)
    _sm_cast(
        p,
        ground,
        [_sm_box(*kura, 10.5), _sm_box(hall[0], hall[1], hall[2] - 2.6, hall[3], 6.0)],
        0.32,
    )
    _soy_kura(p, kura, 6.8, 2.7, False, "lit", 1, boards=3.6)
    _soy_vat_hall(p, hall, 4.6, 1.9, (21.0, 23.6, 26.2), 2.6, (9.0, 12.0))
    face = Face(AIR_SITE, hall[0], hall[2], True)
    _sm_noren(p, face, 9.1, 11.9, 3.25, 1.0, SOY_DEEP, SOY_PLASTER)
    x, y = face.at(10.5, 3.4, 2.7)
    _sm_sugidama(p, x, y, 0.5, SOY_SUGI)
    _sm_taru_stack(p, 30.6, 21.4, 3, 2, 2)
    _sm_pine(p, 9.8, 23.2, 4.6, rng)
    _sm_person(p, 25.0, 21.2, INDIGO, "band")

    def casks(z: float) -> None:
        for du, dv in ((0.4, 0.3), (0.4, 0.85), (1.05, 0.3), (1.05, 0.85), (1.7, 0.55)):
            _sm_taru(p, 19.6 + du, 18.4 + dv, z, 0.28, 0.56)

    _sm_handcart(p, 19.6, 18.4, casks)
    return p.sprite()


# The miso maker ----------------------------------------------------------------------------


def _miso_workshop(
    p: Painter,
    ground: tuple[float, float, float, float],
    wall: float,
    rise: float,
    door: tuple[float, float],
    roof: RGB = MISO_ROOF,
) -> Face:
    """A miso workshop on `ground` (u0, u1, v0, v1): walls of warm ochre clay between dark
    posts and rails on a skirt of dark boards, a doorway from `door` along its lit wall under a
    noren the brown of miso, lattice windows and a roof of red-brown tiles along u. Returns its
    lit wall."""
    u0, u1, v0, v1 = ground
    _air_show(p, _air_block(u0 - 0.1, u1 + 0.1, v0 - 0.1, v1 + 0.1, 0, 0.3, (150, 140, 124)))
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0.3, wall, MISO_OCHRE)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _sm_boards(p, face, 0, long, 0.3, 1.1, MISO_TIMBER, 0.6)
        for s in _sm_steps(0, long, max(2, round(long / 1.8))):
            _rod(p, face, (s, 0.3), (s, wall), 0.16, MISO_TIMBER)
        for z in (1.1, wall - 0.2):
            _rod(p, face, (0, z), (long, z), 0.14, MISO_TIMBER)
    s0, s1 = door
    _pane(p, lit, s0, s1, 0.3, 2.3, SOY_DOORWAY)
    _pane(p, lit, s0 + 0.1, s1 - 0.1, 0.3, 0.8, (70, 52, 38))
    _sm_noren(p, lit, s0 - 0.05, s1 + 0.05, 2.3, 0.85, MISO_BROWN, MISO_KOJI)
    long = u1 - u0
    for a, b in ((0.5, s0 - 0.4), (s1 + 0.4, long - 0.5)):
        if b - a < 0.8:
            continue
        _pane(p, lit, a, b, 1.3, 2.3, (60, 44, 34))
        for s in _sm_steps(a, b, max(2, round((b - a) / 0.16))):
            _rod(p, lit, (s, 1.3), (s, 2.3), 0.05, MISO_BROWN)
    deep = v1 - v0
    _pane(p, side, deep * 0.3, deep * 0.7, 1.4, 2.2, (60, 44, 34))
    for s in _sm_steps(deep * 0.3, deep * 0.7, 8):
        _rod(p, side, (s, 1.4), (s, 2.2), 0.05, MISO_BROWN)
    _sm_pent(p, lit, 0.0, long, 2.85, 0.9, 0.35, roof)
    _sm_roof(p, ground, wall, rise, roof, MISO_OCHRE, True, 0.6, 0.4)
    return lit


def _miso_stove(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A clay kamado stove with a fire glowing in its mouth and a stack of round wooden
    steamers on it, steam rising from the beans."""
    _air_show(p, _air_block(u - 0.6, u + 0.6, v - 0.5, v + 0.5, 0, 0.8, (164, 120, 84)))
    x, y = _sm_at(u - 0.2, v - 0.5, 0.35)
    p.blob(x - 0.22 * M, y - 0.2 * M, x + 0.22 * M, y + 0.15 * M, (40, 26, 22))
    p.blob(x - 0.12 * M, y - 0.05 * M, x + 0.12 * M, y + 0.12 * M, (246, 140, 50))
    for k in range(3):
        _air_show(
            p, _air_prism(u, v, 0.8 + 0.3 * k, 1.08 + 0.3 * k, 0.45, 0.45, 14, (196, 160, 110))
        )
        _sm_ring(p, u, v, 0.8 + 0.3 * k + 0.04, 0.46, 0.06, (150, 112, 70))
    x, y = _sm_at(u, v, 1.75)
    _sm_steam(p, x, y, 2.4, rng)


def _miso_trays(p: Painter, u: float, v: float, count: int) -> None:
    """Shallow wooden koji trays stacked `count` high at (u, v), each a little askew."""
    for k in range(count):
        du = 0.06 * ((k * 7) % 3 - 1)
        z = 0.14 * k
        _air_show(p, _air_block(u + du, u + du + 0.9, v, v + 0.6, z, z + 0.11, (204, 172, 124)))
        _bar(
            p,
            _sm_at(u + du, v, z + 0.11),
            _sm_at(u + du + 0.9, v, z + 0.11),
            0.03 * M,
            (150, 118, 80),
        )


def _miso_kura(
    p: Painter, ground: tuple[float, float, float, float], wall: float, rise: float, door: float
) -> tuple[Face, Face]:
    """The miso maker's kura on `ground` (u0, u1, v0, v1), `wall` high, its ridge along u: a
    granite plinth, a skirt of dark timber boards, thick white plaster above with a heavy band
    under the eaves, a deep doorway `door` metres along its lit wall with plaster doors swung
    open and a noren the brown of miso hung in it under a little roof, barred windows with
    plaster shutters, and a heavy roof of black tiles with a white-striped ridge. Returns its lit
    and shaded walls."""
    u0, u1, v0, v1 = ground
    _air_show(p, _air_block(u0 - 0.15, u1 + 0.15, v0 - 0.15, v1 + 0.15, 0, 0.5, SOY_GRANITE))
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0.5, wall, SOY_PLASTER)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _sm_boards(p, face, 0, long, 0.5, 2.3, MISO_SKIRT, 0.75)
        _ledge(p, face, 0, long, 2.4, 0.18, 0.22, SOY_PLASTER)
        _ledge(p, face, 0, long, wall, 0.34, 0.5, SOY_PLASTER)
        _ledge(p, face, 0, long, wall - 0.55, 0.18, 0.22, SOY_PLASTER)
    _pane(p, lit, door - 1.1, door + 1.1, 0.5, 2.9, shade(SOY_PLASTER, 0.9), o=0.14)
    _pane(p, lit, door - 0.9, door + 0.9, 0.5, 2.7, shade(SOY_PLASTER, 0.8), o=0.22)
    _pane(p, lit, door - 0.7, door + 0.7, 0.5, 2.5, SOY_DOORWAY, o=0.22)
    for s0 in (door - 1.95, door + 1.15):
        _pane(p, lit, s0, s0 + 0.8, 0.55, 2.8, SOY_PLASTER, o=0.34)
        _pane(p, lit, s0 + 0.1, s0 + 0.7, 0.65, 2.7, shade(SOY_PLASTER, 0.94), o=0.36)
    _sm_noren(p, lit, door - 0.72, door + 0.72, 2.45, 1.05, MISO_BROWN, SOY_PLASTER)
    _sm_pent(p, lit, door - 1.6, door + 1.6, 3.5, 0.85, 0.35, MISO_KAWARA)
    long = u1 - u0
    for s in (door, (door + long) / 2 + 0.9):
        _sm_window(p, lit, s - 0.4, wall - 1.75, 0.8, 0.8, SOY_PLASTER)

    def gable(face: Face, deep: float, z0: float, zr: float) -> None:
        _rod(p, face, (0.25, z0 + 0.3), (deep - 0.25, z0 + 0.3), 0.16, MISO_SKIRT)
        _pane(p, face, deep / 2 - 0.35, deep / 2 + 0.35, z0 + 0.9, z0 + 1.4, SOY_DOORWAY)
        for t in _sm_steps(deep / 2 - 0.35, deep / 2 + 0.35, 3)[1:-1]:
            _rod(p, face, (t, z0 + 0.9), (t, z0 + 1.4), 0.05, (70, 70, 74))

    _sm_roof(p, ground, wall, rise, MISO_KAWARA, SOY_PLASTER, True, 0.7, 0.45, True, gable)
    return lit, side


def _miso_vat_shed(
    p: Painter,
    u: float,
    span: tuple[float, float],
    deep: float,
    vats: Sequence[float],
    rng: random.Random,
) -> None:
    """A lean-to of dark timber posts under a roof of weathered cedar boards against the shaded
    end of the kura standing at `u`, from `span` (v0, v1) along it and `deep` metres out,
    sheltering great squat cedar vats of ripening miso at `vats` (v) along its eave, each
    pressed down with a heap of river stones on its lid."""
    v0, v1 = span
    eave = u + deep
    top, low = 4.3, 3.3
    face = Face(AIR_SITE, u, v0, False)
    _sm_pent(p, face, 0, v1 - v0, top, deep + 0.3, top - low, MISO_BOARDS)
    _rod(p, face, (0, low - 0.1), (v1 - v0, low - 0.1), 0.2, MISO_SKIRT, deep)
    things: list[tuple[float, Callable[[], None]]] = []
    for v in _sm_steps(v0 + 0.15, v1 - 0.15, 3):

        def post(v: float = v) -> None:
            _air_show(
                p, _air_block(eave - 0.12, eave + 0.12, v - 0.12, v + 0.12, 0, low, MISO_SKIRT)
            )

        things.append((eave - v, post))
    for v in vats:

        def vat(v: float = v) -> None:
            _sm_tub(p, eave - 0.1, v, 1.12, 1.5, rng, SOY_CEDAR, 1.5)

        things.append((eave - 0.1 - v, vat))
    for _, draw in sorted(things, key=lambda t: t[0]):
        draw()


def _miso_open_vat(p: Painter, u: float, v: float, r: float, high: float) -> None:
    """A squat cedar vat standing open while it is packed, the miso in it showing brown and a
    paddle leant in it."""
    sides = 18
    _air_show(p, _air_prism(u, v, 0, high, r, r * 1.03, sides, SOY_CEDAR, cap=False))
    _sm_staves(p, u, v, 0, high, r, r * 1.03, sides, SOY_CEDAR)
    for f in (0.2, 0.78):
        _sm_ring(p, u, v, high * f, r * (1 + 0.03 * f) + 0.02, 0.16, shade(SOY_CEDAR, 0.62))
    rim = [
        _sm_at(u + r * 1.03 * math.cos(t), v + r * 1.03 * math.sin(t), high)
        for t in _sm_steps(0, 2 * math.pi, 24)
    ]
    p.polygon(rim, shade(SOY_CEDAR, 0.5))
    paste = [
        _sm_at(u + r * 0.92 * math.cos(t), v + r * 0.92 * math.sin(t), high - 0.12)
        for t in _sm_steps(0, 2 * math.pi, 24)
    ]
    p.polygon(paste, MISO_BROWN)
    x, y = _sm_at(u - 0.2, v + 0.2, high - 0.1)
    p.blob(x - 0.35 * M, y - 0.12 * M, x + 0.25 * M, y + 0.1 * M, shade(MISO_BROWN, 1.18))
    _sm_ring(p, u, v, high, r * 1.03, 0.08, shade(SOY_CEDAR, 1.15), "front")
    _bar(
        p,
        _sm_at(u + 0.1, v, high - 0.1),
        _sm_at(u + 0.6, v - 0.4, high + 1.2),
        0.12 * M,
        (196, 160, 112),
    )


def _miso_cauldron(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A clay kamado stove with a fire glowing in its mouth and a great black iron cauldron set
    in it, its heavy wooden lid leant against the stove and the soybeans in it steaming."""
    clay = (178, 150, 120)
    lid = (150, 112, 74)
    lu, lv = u + 1.2, v + 0.2
    pts = [
        _sm_at(lu + 0.1 * math.cos(t), lv + 0.8 * math.cos(t), 0.8 + 0.8 * math.sin(t))
        for t in _sm_steps(0, 2 * math.pi, 20)
    ]
    p.polygon(pts, shade(lid, 0.85))
    _air_show(p, _air_block(u - 1.0, u + 1.0, v - 0.9, v + 0.9, 0, 0.95, clay))
    _air_show(p, _air_block(u - 1.0, u + 1.0, v - 0.9, v + 0.9, 0.95, 1.05, shade(clay, 1.08)))
    x, y = _sm_at(u - 0.1, v - 0.9, 0.42)
    p.blob(x - 0.34 * M, y - 0.3 * M, x + 0.34 * M, y + 0.22 * M, (36, 24, 20))
    p.blob(x - 0.24 * M, y - 0.1 * M, x + 0.24 * M, y + 0.18 * M, (240, 120, 40))
    p.blob(x - 0.12 * M, y - 0.02 * M, x + 0.12 * M, y + 0.14 * M, (255, 206, 110))
    rim = [
        _sm_at(u + 0.8 * math.cos(t), v + 0.8 * math.sin(t), 1.14)
        for t in _sm_steps(0, 2 * math.pi, 24)
    ]
    p.polygon(rim, (46, 44, 46))
    beans = [
        _sm_at(u + 0.66 * math.cos(t), v + 0.66 * math.sin(t), 1.1)
        for t in _sm_steps(0, 2 * math.pi, 24)
    ]
    p.polygon(beans, (206, 170, 112))
    for _ in range(16):
        bu, bv = u + rng.uniform(-0.45, 0.45), v + rng.uniform(-0.45, 0.45)
        bx, by = _sm_at(bu, bv, 1.11)
        p.blob(bx - 0.07 * M, by - 0.05 * M, bx + 0.07 * M, by + 0.05 * M, (230, 200, 140))
    _sm_ring(p, u, v, 1.14, 0.8, 0.12, (78, 76, 78), "front")
    x, y = _sm_at(u, v, 1.2)
    _miso_billow(p, x, y, 4.4, rng)


def _miso_billow(p: Painter, x: float, y: float, high: float, rng: random.Random) -> None:
    """A thick billow of steam rising `high` metres from a cauldron at (x, y), swelling and
    thinning as it drifts up and right."""
    blobs = []
    for k in range(9):
        f = k / 8
        r = (0.75 + 0.95 * f) * M
        cx = x + (f * 2.0 + rng.uniform(-0.25, 0.25)) * M
        cy = y - f * high * M
        blobs.append((cx - r, cy - r * 0.85, cx + r, cy + r * 0.85))
    p.soft(blobs[:5], STEAM, 0.85, 0.3)
    p.soft(blobs[4:], STEAM, 0.55, 0.5)


def _miso_firewood(p: Painter, u: float, v: float, long: float) -> None:
    """Split firewood stacked `long` metres along v at (u, v) under a little roof of boards, the
    cut ends of the logs towards the eye."""
    wood = (132, 96, 64)
    _air_show(p, _air_block(u, u + 0.8, v, v + long, 0, 1.1, wood))
    face = Face(AIR_SITE, u + 0.8, v, False)
    for row in range(4):
        z = 0.16 + row * 0.26
        n = round(long / 0.26)
        for k in range(n):
            s = (k + 0.5 + 0.5 * (row % 2)) * long / (n + 0.5)
            x, y = face.at(s, z, 0.02)
            r = 0.12 * M
            p.blob(x - r, y - r, x + r, y + r, (200, 162, 112))
            p.blob(x - r * 0.45, y - r * 0.45, x + r * 0.45, y + r * 0.45, (170, 130, 86))
    _air_show(p, _air_block(u - 0.1, u + 0.95, v - 0.1, v + long + 0.1, 1.1, 1.2, MISO_BOARDS))


def _miso_carrier(p: Painter, u: float, v: float, coat: RGB) -> None:
    """A miso maker carrying a wooden tub of mashed soybeans before him in both arms."""
    _sm_person(p, u, v, coat, "band", 0.1)
    tu, tv = u + 0.32, v - 0.32
    _air_show(p, _air_prism(tu, tv, 0.75, 1.2, 0.38, 0.42, 12, SOY_CEDAR, cap=False))
    for f in (0.25, 0.8):
        _sm_ring(p, tu, tv, 0.75 + 0.45 * f, 0.41, 0.07, shade(SOY_CEDAR, 0.62), "front")
    top = [
        _sm_at(tu + 0.4 * math.cos(t), tv + 0.4 * math.sin(t), 1.2)
        for t in _sm_steps(0, 2 * math.pi, 16)
    ]
    p.polygon(top, (190, 150, 96))
    x, y = _sm_at(u, v, 1.35)
    for dx in (-0.22, 0.24):
        _bar(p, (x + dx * M, y), _sm_at(tu + dx * 0.7, tv, 1.15), 0.11 * M, shade(coat, 0.85))


def miso_maker() -> Sprite:
    """A traditional miso brewery: a kura storehouse of thick white plaster over a skirt of dark
    timber under a heavy roof of black tiles, a noren the brown of miso in its doorway; against
    its end a lean-to of cedar boards sheltering great squat cedar vats of ripening miso, each
    pressed down with a heap of river stones; a koji room of warm clay breathing steam from the
    ventilator on its ridge, soybeans steaming in a great iron cauldron over a clay stove,
    firewood, straw bales of soybeans and white sacks of salt by the door, a vat being packed
    with miso and a miso maker carrying a tub of beans to it."""
    rng = random.Random(23)
    p = Painter(56, 52, (28, 36))
    kura = (16.5, 25.5, 23.7, 30.1)
    muro = (13.9, 18.1, 17.7, 21.9)
    shed = (22.1, 30.1)
    deep = 3.0
    _miso_patch(
        p,
        [
            (15.1, 16.7),
            (17.9, 14.9),
            (21.5, 13.9),
            (25.1, 14.7),
            (28.1, 16.3),
            (30.1, 18.5),
            (30.7, 21.5),
            (30.5, 25.1),
            (29.9, 28.5),
            (28.1, 30.3),
            (27.5, 26.5),
            (26.7, 23.3),
            (23.5, 23.1),
            (18.5, 23.1),
            (14.5, 22.1),
            (13.9, 19.3),
        ],
        "gravel",
        110,
    )
    _miso_patch(
        p,
        [
            (18.9, 16.5),
            (21.3, 15.7),
            (23.3, 16.3),
            (23.7, 18.5),
            (22.7, 19.7),
            (20.1, 19.9),
            (18.7, 18.7),
        ],
        "earth",
        111,
    )
    site = _sm_site(
        [
            (22.5 + 10.5 * math.cos(t), 22.5 + 10.5 * math.sin(t))
            for t in _sm_steps(0, 2 * math.pi, 24)
        ]
    )
    _sm_cast(
        p,
        site,
        [
            _sm_box(*kura, 9.0),
            _sm_box(kura[1], kura[1] + deep, *shed, 4.3),
            _sm_box(*muro, 4.6),
        ],
        0.3,
    )
    _sm_persimmon(p, 27.5, 30.9, 4.6, rng)
    _miso_kura(p, kura, 6.6, 2.4, 3.4)
    _miso_vat_shed(p, kura[1], shed, deep, (23.5, 25.9, 28.3), rng)
    _miso_muro(p, muro, 3.0, rng, MISO_KAWARA, 0.8)
    _miso_firewood(p, 18.2, 17.9, 2.2)
    for k in range(3):
        _sm_bale(p, 22.0, 23.4 - 0.56 * k, 0, 0.8, 0.27)
    for k in range(2):
        _sm_bale(p, 22.1, 23.1 - 0.56 * k, 0.46, 0.8, 0.27)
    for u, v in ((23.4, 23.2), (24.1, 23.3), (23.8, 22.6)):
        _sm_sack(p, u, v, MISO_KOJI, 0.7)
    _sm_stone_heap(p, 29.7, 20.9, 0, 0.9, rng, 0.8)
    _miso_open_vat(p, 26.5, 19.5, 0.95, 1.3)
    _miso_cauldron(p, 20.9, 18.1, rng)
    _miso_carrier(p, 24.3, 19.3, INDIGO)
    return p.sprite()


def _sm_well(p: Painter, u: float, v: float) -> None:
    """A well: a round curb of granite, two timber posts with a beam and a pulley over it, and a
    wooden bucket hanging on its rope."""
    _air_show(p, _air_prism(u, v, 0, 0.75, 0.62, 0.62, 16, SOY_GRANITE))
    pts = [
        _sm_at(u + 0.48 * math.cos(t), v + 0.48 * math.sin(t), 0.75)
        for t in _sm_steps(0, 2 * math.pi, 20)
    ]
    p.polygon(pts, (40, 44, 50))
    for dv in (-0.75, 0.75):
        _air_show(
            p, _air_block(u - 0.07, u + 0.07, v + dv - 0.07, v + dv + 0.07, 0, 2.3, SOY_TIMBER)
        )
    _bar(p, _sm_at(u, v - 0.85, 2.3), _sm_at(u, v + 0.85, 2.3), 0.14 * M, SOY_TIMBER)
    x, y = _sm_at(u, v, 2.15)
    p.blob(x - 0.12 * M, y - 0.12 * M, x + 0.12 * M, y + 0.12 * M, (60, 60, 64))
    _bar(p, (x, y), _sm_at(u, v - 0.2, 1.15), 0.03 * M, (150, 130, 96))
    _air_show(p, _air_prism(u, v - 0.2, 0.8, 1.15, 0.18, 0.2, 10, (176, 132, 86)))


def _sm_open_vat(p: Painter, u: float, v: float, r: float, high: float) -> None:
    """A great kioke vat standing empty in the yard, its staves pale where they have been planed,
    the dark inside showing."""
    _sm_kioke(p, u, v, r, high, (180, 132, 88), lid=False)
    pts = [
        _sm_at(u + r * 0.8 * math.cos(t), v + r * 0.8 * math.sin(t), high - 0.4)
        for t in _sm_steps(0, math.pi * 2, 24)
    ]
    p.polygon(pts, (96, 64, 44))


def big_soy_sauce_brewery() -> Sprite:
    """A soy sauce brewery grown into a works: a row of three kura storehouses along its yard,
    their gables to it, over bases of namako tiles, hung with black charred-cedar boards and
    plastered white; across the yard a long vat hall of black boards whose roof runs on out over
    a row of five great cedar kioke vats, a noren the red-brown of soy and a sugidama over its
    door; in the yard a stack of great bamboo vat hoops, an empty vat being hooped, a well,
    casks of soy stacked high and a handcart loaded with them, and the brewers at work."""
    rng = random.Random(31)
    p = Painter(80, 66, (40, 44))
    yard_pts = [(6.0, 8.0), (21.0, 8.0), (39.5, 20.0), (39.5, 36.0), (6.0, 36.0)]
    ground = _sm_site(yard_pts)
    _sm_yard(
        p,
        [
            (7.0, 9.0),
            (21.0, 8.6),
            (29.0, 12.6),
            (37.0, 18.6),
            (39.4, 22.0),
            (39.4, 35.8),
            (7.0, 35.8),
        ],
        420,
        "gravel",
    )
    kuras = [
        ((8.0, 14.0, 27.4, 34.4), 6.6, 3.4),
        ((8.0, 14.0, 18.6, 25.6), 7.4, 0.0),
        ((8.0, 14.0, 9.8, 16.8), 6.4, 3.4),
    ]
    hall = (17.0, 38.0, 29.6, 35.4)
    solids = [_sm_box(*g, w + 3.4) for g, w, _ in kuras]
    solids.append(_sm_box(hall[0], hall[1], hall[2] - 2.8, hall[3], 6.6))
    _sm_cast(p, ground, solids, 0.3)
    _soy_kura(p, kuras[0][0], kuras[0][1], 2.6, True, "shaded", 1, boards=kuras[0][2])
    _soy_vat_hall(p, hall, 5.0, 2.1, (19.2, 21.8, 24.4, 27.0, 29.6), 2.8, (15.2, 18.6))
    face = Face(AIR_SITE, hall[0], hall[2], True)
    _sm_noren(p, face, 15.3, 18.5, 3.6, 1.1, SOY_DEEP, SOY_PLASTER)
    x, y = face.at(16.9, 3.8, 2.9)
    _sm_sugidama(p, x, y, 0.55, SOY_SUGI)
    _sm_taru_stack(p, 33.0, 23.6, 4, 2, 2)
    _soy_kura(p, kuras[1][0], kuras[1][1], 2.8, True, "shaded", 2, crest=True)
    _sm_well(p, 17.4, 23.4)
    for k in range(3):
        _sm_bale(p, 14.6, 20.0 - 0.6 * k, 0, 0.8, 0.27)
    for k in range(2):
        _sm_bale(p, 14.6, 19.7 - 0.6 * k, 0.48, 0.8, 0.27)
    _sm_open_vat(p, 30.6, 20.4, 1.0, 2.2)
    _sm_person(p, 32.1, 19.5, INDIGO, "band", 0.4)
    _sm_hoops(p, 26.0, 15.4, 1.25, 7)
    _soy_kura(p, kuras[2][0], kuras[2][1], 2.6, True, "shaded", 1, boards=kuras[2][2])
    _sm_taru_stack(p, 15.4, 10.2, 2, 3, 2)
    _sm_person(p, 20.0, 16.4, INDIGO, "band")
    _sm_pine(p, 6.0, 9.6, 5.0, rng)

    def casks(z: float) -> None:
        for du, dv in ((0.4, 0.3), (0.4, 0.85), (1.05, 0.3), (1.05, 0.85), (1.7, 0.3), (1.7, 0.85)):
            _sm_taru(p, 22.0 + du, 10.6 + dv, z, 0.28, 0.56)
        for du, dv in ((0.72, 0.58), (1.38, 0.58)):
            _sm_taru(p, 22.0 + du, 10.6 + dv, z + 0.56, 0.28, 0.56)

    _sm_handcart(p, 22.0, 10.6, casks)
    _sm_person(p, 26.9, 11.2, (88, 56, 40), "hat")
    return p.sprite()


def _soy_shop(p: Painter, ground: tuple[float, float, float, float], wall: float) -> Face:
    """The brewery's shop and house on `ground` (u0, u1, v0, v1), two storeys along the street:
    a shop front of fine red-brown bengara lattice under a deep pent roof of tiles, the doorway
    hung with a noren the deep red-brown of soy, white plaster above pierced by slatted windows,
    a gable end of black boards and plaster and a heavy tiled roof. Returns its front."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    _air_show(p, _air_block(u0 - 0.1, u1 + 0.1, v0 - 0.1, v1 + 0.1, 0, 0.35, SOY_GRANITE))
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0.35, wall, SOY_PLASTER)
    low = 3.1
    _pane(p, lit, 0, long, 0.35, low, SOY_DOORWAY)
    door = (long * 0.42, long * 0.42 + 2.6)
    for a, b in ((0.2, door[0] - 0.2), (door[1] + 0.2, long - 0.2)):
        _pane(p, lit, a, b, 0.35, low - 0.2, (44, 26, 22))
        for t in _sm_steps(a, b, max(2, round((b - a) / 0.22))):
            _rod(p, lit, (t, 0.4), (t, low - 0.25), 0.1, SOY_BENGARA)
        for z in (0.9, low - 0.3):
            _rod(p, lit, (a, z), (b, z), 0.1, shade(SOY_BENGARA, 0.8))
    _pane(p, lit, door[0], door[1], 0.35, 1.5, (150, 122, 92))
    _pane(p, lit, door[0], door[1], 0.35, 0.55, (110, 88, 66))
    for t in (0.0, door[0] - 0.1, door[1] + 0.1, long):
        _rod(p, lit, (t, 0.35), (t, low), 0.24, SOY_TIMBER)
    _rod(p, lit, (0, low), (long, low), 0.22, SOY_TIMBER)
    _sm_noren(p, lit, door[0] + 0.1, door[1] - 0.1, low - 0.85, 1.05, SOY_DEEP, SOY_PLASTER)
    for k in range(4):
        a = long * (0.08 + 0.24 * k)
        _pane(p, lit, a, a + 1.8, low + 1.0, low + 2.0, shade(SOY_PLASTER, 0.86), o=0.05)
        for t in _sm_steps(a + 0.15, a + 1.65, 7):
            _pane(p, lit, t - 0.06, t + 0.06, low + 1.1, low + 1.9, SOY_DOORWAY, o=0.06)
    _sm_boards(p, side, 0, deep, 0.35, low)
    _rod(p, side, (0, low), (deep, low), 0.22, SOY_TIMBER)
    _sm_window(p, side, deep / 2 - 0.4, low + 1.0, 0.8, 0.8, SOY_PLASTER)
    _sm_pent(p, lit, -0.2, long + 0.2, low + 0.6, 1.0, 0.45, SOY_KAWARA)
    _sm_roof(p, ground, wall, 2.4, SOY_KAWARA, SOY_PLASTER, True, 0.7, 0.45, True)
    return lit


def _soy_chimney(p: Painter, u: float, v: float, high: float) -> None:
    """The brewery's own chimney `high` tall: a square shaft of red brick tapering from a plinth
    of dressed granite, bound with iron bands, a white plastered band near its head bearing the
    brewery's round mark in red-brown, and a corbelled crown of brick, a thin smoke over it."""
    _air_show(p, _air_block(u - 1.4, u + 1.4, v - 1.4, v + 1.4, 0, 1.6, SOY_GRANITE))
    _air_show(
        p, _air_block(u - 1.55, u + 1.55, v - 1.55, v + 1.55, 1.6, 1.8, shade(SOY_GRANITE, 1.08))
    )
    r0, r1 = 1.2 * math.sqrt(2), 0.72 * math.sqrt(2)
    _air_show(p, _air_prism(u, v, 1.8, high, r0, r1, 4, SOY_BRICK, cap=False))

    def half(z: float) -> float:
        return (r0 + (r1 - r0) * (z - 1.8) / (high - 1.8)) / math.sqrt(2)

    def corner(du: int, dv: int, z: float) -> Point:
        return _sm_at(u + du * half(z), v + dv * half(z), z)

    faces = (((-1, -1), (1, -1), 1.0), ((1, -1), (1, 1), SHADED))
    z = 2.2
    while z < high - 0.2:
        for a, b, tone in faces:
            _bar(p, corner(*a, z), corner(*b, z), 0.03 * M, shade(SOY_BRICK, tone * 0.8))
        z += 0.45
    for zb in (high * 0.3, high * 0.55, high * 0.78):
        for a, b, tone in faces:
            _bar(p, corner(*a, zb), corner(*b, zb), 0.14 * M, shade((60, 58, 60), tone))
    zw = high - 3.2
    for a, b, tone in faces:
        p.polygon(
            [corner(*a, zw), corner(*b, zw), corner(*b, zw + 1.6), corner(*a, zw + 1.6)],
            shade(SOY_PLASTER, tone),
        )
    x, y = _sm_at(u, v - half(zw) - 0.02, zw + 0.8)
    r = 0.55 * M
    p.blob(x - r, y - r * 0.9, x + r, y + r * 0.9, SOY_DEEP)
    p.blob(x - r * 0.55, y - r * 0.5, x + r * 0.55, y + r * 0.5, SOY_PLASTER)
    for k, grow in enumerate((0.12, 0.24, 0.36)):
        zz = high + 0.25 * k
        hh = half(high) + grow
        _air_show(
            p, _air_block(u - hh, u + hh, v - hh, v + hh, zz, zz + 0.25, shade(SOY_BRICK, 0.92))
        )
    hh = half(high) + 0.2
    _air_show(p, _air_block(u - hh, u + hh, v - hh, v + hh, high + 0.75, high + 1.0, (60, 58, 60)))
    x, y = _sm_at(u, v, high + 1.0)
    p.soft(
        [
            (
                x - 0.6 * M + k * 0.7 * M,
                y - (1.2 + k * 1.3) * M,
                x + (0.6 + 0.4 * k) * M + k * 0.7 * M,
                y - (0.2 + k * 1.1) * M,
            )
            for k in range(4)
        ],
        (226, 224, 220),
        0.55,
        0.4,
    )


def _soy_boiler_house(p: Painter, ground: tuple[float, float, float, float]) -> None:
    """A low boiler house of red brick under a tiled roof, its iron door open on the glow of the
    fire that steams the beans."""
    u0, u1, v0, v1 = ground
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0, 3.4, SOY_BRICK)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        for z in _sm_steps(0.3, 3.2, 9):
            _rod(p, face, (0, z), (long, z), 0.03, shade(SOY_BRICK, 0.78))
    _pane(p, side, 1.2, 2.6, 0, 2.2, (40, 34, 32))
    _pane(p, side, 1.5, 2.3, 0.2, 0.8, (240, 130, 50))
    _sm_roof(p, ground, 3.4, 1.4, SOY_KAWARA, SOY_BRICK, True, 0.5, 0.35)


def mega_soy_sauce_brewery() -> Sprite:
    """A famous old soy sauce brewery round a courtyard: a row of kura storehouses along one
    side, their gables to it, a long vat hall across the back with a ventilator along its ridge
    and a row of great kioke vats under its lean-to, a boiler house and the brewery's own tall
    brick chimney behind, and on the street the brewer's shop and house with a red-brown bengara
    lattice front, a noren the deep red-brown of soy and a great sugidama under its eaves; in the
    courtyard a stack of vat hoops, empty vats, a well and casks stacked high, and on the street
    a handcart loaded with casks being hauled away."""
    rng = random.Random(47)
    p = Painter(96, 100, (48, 72))
    yard_pts = [(4.0, 9.6), (13.6, 9.6), (13.6, 4.5), (45.5, 4.5), (45.5, 38.5), (4.0, 38.5)]
    ground = _sm_site(yard_pts)
    _sm_yard(
        p,
        [
            (4.6, 11.4),
            (13.0, 10.2),
            (14.0, 5.0),
            (44.0, 5.0),
            (45.0, 16.0),
            (45.0, 38.0),
            (4.6, 38.0),
        ],
        600,
        "gravel",
    )
    kuras = [
        ((6.0, 12.5, 30.4, 37.6), 6.8, 3.6, 1, False),
        ((6.0, 12.5, 20.8, 28.2), 8.6, 0.0, 2, True),
        ((6.0, 12.5, 11.4, 18.6), 6.6, 3.4, 1, False),
    ]
    hall = (15.0, 38.0, 31.4, 37.8)
    shop = (26.0, 43.0, 7.8, 15.4)
    solids = [_sm_box(*g, w + 3.2) for g, w, *_ in kuras]
    solids += [_sm_box(hall[0], hall[1], hall[2] - 3.0, hall[3], 7.6), _sm_box(*shop, 8.8)]
    _sm_cast(p, ground, solids, 0.3)
    g, w, boards, windows, crest = kuras[0]
    _soy_kura(p, g, w, 2.7, True, "shaded", windows, crest, boards)
    _soy_chimney(p, 42.6, 34.6, 22.0)
    _soy_vat_hall(p, hall, 5.4, 2.3, (17.2, 19.8, 22.4, 25.0, 27.6, 30.2), 3.0, (19.6, 22.6), True)
    _soy_boiler_house(p, (39.0, 44.6, 27.6, 32.0))
    face = Face(AIR_SITE, hall[0], hall[2], True)
    _sm_noren(p, face, 19.7, 22.5, 3.9, 1.1, SOY_DEEP, SOY_PLASTER)
    _sm_taru_stack(p, 34.4, 25.4, 4, 2, 3)
    g, w, boards, windows, crest = kuras[1]
    _soy_kura(p, g, w, 2.9, True, "shaded", windows, crest, boards)
    _sm_well(p, 15.6, 25.2)
    for k in range(3):
        _sm_bale(p, 13.4, 22.0 - 0.6 * k, 0, 0.8, 0.27)
    _sm_bale(p, 13.4, 21.7, 0.48, 0.8, 0.27)
    _sm_hoops(p, 20.4, 21.6, 1.25, 7)
    _sm_open_vat(p, 26.2, 24.0, 1.0, 2.2)
    _sm_open_vat(p, 29.0, 22.6, 1.0, 2.2)
    _sm_person(p, 27.8, 21.6, INDIGO, "band", 0.4)
    _sm_person(p, 23.0, 19.4, INDIGO, "band")
    _sm_taru_stack(p, 22.4, 26.6, 3, 1, 1)
    _sm_person(p, 32.6, 27.2, (88, 56, 40), "band", 0.3)
    g, w, boards, windows, crest = kuras[2]
    _soy_kura(p, g, w, 2.6, True, "shaded", windows, crest, boards)
    _sm_taru_stack(p, 14.0, 12.0, 2, 4, 2)
    _sm_pine(p, 4.8, 10.4, 5.4, rng)
    front = _soy_shop(p, shop, 6.4)
    x, y = front.at(17.0 * 0.42 - 0.55, 3.25, 1.05)
    _sm_sugidama(p, x, y, 0.72, SOY_SUGI)
    _sm_taru_stack(p, 38.6, 5.6, 3, 2, 2)
    _sm_pine(p, 44.6, 18.0, 5.8, rng)

    def casks(z: float) -> None:
        for du, dv in (
            (0.4, 0.3),
            (0.4, 0.85),
            (1.05, 0.3),
            (1.05, 0.85),
            (1.7, 0.3),
            (1.7, 0.85),
            (2.3, 0.58),
        ):
            _sm_taru(p, 16.0 + du, 6.0 + dv, z, 0.28, 0.56)
        for du, dv in ((0.72, 0.58), (1.38, 0.58)):
            _sm_taru(p, 16.0 + du, 6.0 + dv, z + 0.56, 0.28, 0.56)

    _sm_person(p, 15.4, 6.9, INDIGO, "band", 0.5)
    _sm_handcart(p, 16.0, 6.0, casks)
    _sm_person(p, 20.6, 6.6, (88, 56, 40), "hat", 0.4)
    _sm_person(p, 33.0, 6.0, (122, 110, 150), "hair")
    return p.sprite()


def _miso_muro(
    p: Painter,
    ground: tuple[float, float, float, float],
    wall: float,
    rng: random.Random,
    roof: RGB = MISO_ROOF,
    haze: float = 0.35,
) -> None:
    """A koji room on `ground` (u0, u1, v0, v1): thick walls of brown clay where the rice is
    kept warm while the koji mould grows on it, a low door on its lit gable end curtained with
    a straw mat, and a raised ventilator of slats along the ridge of its `roof` of tiles breathing
    warm haze `haze` thick."""
    u0, u1, v0, v1 = ground
    _air_show(p, _air_block(u0 - 0.12, u1 + 0.12, v0 - 0.12, v1 + 0.12, 0, 0.4, (150, 140, 124)))
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0.4, wall, MISO_CLAY)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        for _ in range(round(long * 3)):
            s0 = rng.uniform(0.2, long - 0.6)
            z0 = rng.uniform(0.6, wall - 0.5)
            _pane(p, face, s0, s0 + rng.uniform(0.2, 0.5), z0, z0 + 0.06, shade(MISO_CLAY, 0.9))
        _rod(p, face, (0, wall - 0.15), (long, wall - 0.15), 0.18, MISO_TIMBER)
        _rod(p, face, (0, 0.4), (0, wall), 0.2, MISO_TIMBER)
    mid = (u1 - u0) / 2
    _pane(p, lit, mid - 0.6, mid + 0.6, 0.4, 2.0, SOY_DOORWAY)
    _pane(p, lit, mid - 0.55, mid + 0.55, 0.9, 2.0, MISO_STRAW, o=0.05)
    for z in _sm_steps(1.0, 1.9, 5):
        _rod(p, lit, (mid - 0.55, z), (mid + 0.55, z), 0.03, shade(MISO_STRAW, 0.7), 0.06)
    _rod(p, lit, (mid - 0.75, 2.1), (mid + 0.75, 2.1), 0.14, MISO_TIMBER)
    rise = 1.6
    _sm_roof(p, ground, wall, rise, roof, MISO_CLAY, False, 0.55, 0.4)
    zr = wall + rise
    um = (u0 + u1) / 2
    box = (um - 0.6, um + 0.6, v0 + 1.2, v1 - 1.2)
    vl, vs = _sm_walls(p, *box, zr - 0.3, zr + 0.8, MISO_TIMBER)
    for face, long in ((vl, 1.2), (vs, box[3] - box[2])):
        for t in _sm_steps(0.1, long - 0.1, max(2, round(long / 0.28))):
            _rod(p, face, (t, zr), (t, zr + 0.7), 0.06, (140, 104, 70))
    _sm_roof(p, box, zr + 0.8, 0.55, roof, MISO_TIMBER, False, 0.45, 0.3)
    x, y = _sm_at(um, (v0 + v1) / 2, zr + 1.6)
    p.soft(
        [(x - 1.2 * M, y - 1.6 * M, x + 0.8 * M, y), (x, y - 2.6 * M, x + 1.8 * M, y - 1.0 * M)],
        STEAM,
        haze,
        0.5,
    )


def _miso_rack(p: Painter, u: float, v: float, shelves: int) -> None:
    """A timber rack 2.2 m long standing along u at (u, v), its shelves of shallow koji trays
    set out to cool."""
    wood = (120, 90, 60)
    high = 0.35 + 0.32 * shelves
    for du, dv in ((0, 0.75), (2.2, 0.75)):
        _air_show(
            p, _air_block(u + du - 0.05, u + du + 0.05, v + dv - 0.05, v + dv + 0.05, 0, high, wood)
        )
    for k in range(shelves):
        z = 0.3 + 0.32 * k
        _air_show(
            p, _air_block(u + 0.05, u + 2.15, v + 0.05, v + 0.75, z, z + 0.1, (204, 172, 124))
        )
        _bar(
            p,
            _sm_at(u + 0.05, v + 0.05, z + 0.1),
            _sm_at(u + 2.15, v + 0.05, z + 0.1),
            0.03 * M,
            (240, 232, 210),
        )
    for du, dv in ((0, 0), (2.2, 0)):
        _air_show(
            p, _air_block(u + du - 0.05, u + du + 0.05, v + dv - 0.05, v + dv + 0.05, 0, high, wood)
        )


def _miso_tub_rows(
    p: Painter,
    spots: Sequence[tuple[float, float]],
    r: float,
    high: float,
    rng: random.Random,
    heap: float = 1.0,
) -> None:
    for u, v in sorted(spots, key=lambda q: q[0] - q[1]):
        _sm_tub(p, u, v, r, high, rng, heap=heap)


def _miso_storehouse(
    p: Painter,
    ground: tuple[float, float, float, float],
    wall: float,
    rise: float,
    along_u: bool,
    windows: int = 1,
    vent: bool = False,
    doors: Sequence[float] = (0.5,),
) -> tuple[Face, Face]:
    """A storehouse where the miso ripens on `ground` (u0, u1, v0, v1) `wall` high: thick walls
    of ochre clay plaster over a skirt of dark boards, ledges of plaster, small barred windows
    under tiny tile roofs, a heavy door of planks bound in iron on its lit wall under a little
    roof, and a heavy roof of red-brown tiles. Returns its lit and shaded walls."""
    u0, u1, v0, v1 = ground
    _air_show(p, _air_block(u0 - 0.15, u1 + 0.15, v0 - 0.15, v1 + 0.15, 0, 0.45, (150, 140, 124)))
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0.45, wall, MISO_OCHRE)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _sm_boards(p, face, 0, long, 0.45, 1.9, MISO_TIMBER, 0.9)
        for t in _sm_steps(0, long, max(2, round(long / 3.0))):
            _rod(p, face, (t, 1.9), (t, wall), 0.18, MISO_TIMBER)
        _rod(p, face, (0, wall * 0.62), (long, wall * 0.62), 0.14, MISO_TIMBER)
        _ledge(p, face, 0, long, 1.95, 0.14, 0.16, shade(MISO_OCHRE, 1.06))
        _ledge(p, face, 0, long, wall, 0.26, 0.36, shade(MISO_OCHRE, 1.04))
        gabled = (face is side) == along_u
        if not gabled or wall > 5.5:
            for k in range(windows):
                t = long * (k + 1) / (windows + 1)
                _sm_window(p, face, t - 0.4, wall - 1.9, 0.75, 0.75, MISO_OCHRE)
    for f in doors:
        mid = (u1 - u0) * f
        _pane(p, lit, mid - 0.9, mid + 0.9, 0.45, 2.5, shade(MISO_OCHRE, 0.86), o=0.1)
        _pane(p, lit, mid - 0.7, mid + 0.7, 0.45, 2.3, (96, 66, 44), o=0.14)
        for t in _sm_steps(mid - 0.7, mid + 0.7, 5):
            _rod(p, lit, (t, 0.5), (t, 2.25), 0.03, (70, 48, 34), 0.15)
        for z in (0.9, 1.9):
            _rod(p, lit, (mid - 0.7, z), (mid + 0.7, z), 0.08, (52, 50, 52), 0.16)
        _sm_pent(p, lit, mid - 1.3, mid + 1.3, 3.0, 0.7, 0.3, MISO_ROOF)
    _sm_roof(p, ground, wall, rise, MISO_ROOF, MISO_OCHRE, along_u, 0.6, 0.4, True)
    if vent and along_u:
        zr = wall + rise
        vm = (v0 + v1) / 2
        box = (u0 + 2.4, u1 - 2.4, vm - 0.8, vm + 0.8)
        vl, vs = _sm_walls(p, *box, zr - 0.3, zr + 1.1, MISO_TIMBER)
        for face, long in ((vl, box[1] - box[0]), (vs, 1.6)):
            for t in _sm_steps(0.1, long - 0.1, max(2, round(long / 0.3))):
                _rod(p, face, (t, zr + 0.1), (t, zr + 1.0), 0.06, (150, 112, 74))
        _sm_roof(p, box, zr + 1.1, 0.7, MISO_ROOF, MISO_TIMBER, True, 0.5, 0.35)
    return lit, side


def _miso_bale_shed(p: Painter, ground: tuple[float, float, float, float], wall: float) -> None:
    """An open shed of timber posts under a roof of red-brown tiles along v on `ground` (u0, u1,
    v0, v1), straw bales of soybeans stacked high under it."""
    u0, u1, v0, v1 = ground
    posts = [(u, v) for u in (u0, u1) for v in _sm_steps(v0, v1, max(1, round((v1 - v0) / 3)))]
    back = [q for q in posts if q[0] == u0]
    front = [q for q in posts if q[0] == u1]
    for u, v in back:
        _air_show(p, _air_block(u - 0.1, u + 0.1, v - 0.1, v + 0.1, 0, wall, MISO_TIMBER))
    _air_show(p, _air_block(u0 + 0.2, u1 - 0.2, v0 + 0.2, v1 - 0.2, 0, 0.12, (150, 132, 100)))
    for tier in range(3):
        for k in range(round((v1 - v0 - 0.8) / 0.58)):
            for j in range(2):
                uu = u0 + 0.4 + j * 0.95 + 0.1 * tier
                _sm_bale(
                    p, uu, v1 - 0.6 - 0.58 * k - 0.29 * (tier % 2), 0.12 + 0.48 * tier, 0.85, 0.27
                )
    for u, v in sorted(front, key=lambda q: -q[1]):
        _air_show(p, _air_block(u - 0.1, u + 0.1, v - 0.1, v + 0.1, 0, wall, MISO_TIMBER))
    _rod(
        p, Face(AIR_SITE, u1, v0, False), (0, wall - 0.1), (v1 - v0, wall - 0.1), 0.16, MISO_TIMBER
    )
    _sm_roof(p, ground, wall, 1.4, MISO_ROOF, None, False, 0.55, 0.4)


def big_miso_maker() -> Sprite:
    """A miso maker grown into a works: a long workshop of warm ochre clay and dark timber under
    red-brown tiles with a noren the brown of miso, an ochre storehouse where the miso ripens, a
    koji room of thick clay walls with a ventilator along its ridge, and before them a yard set
    out with rows of tubs of ripening miso, each weighted down with a heap of river stones on its
    lid; a rack of koji trays, two clay stoves steaming the beans, a great pile of straw bales of
    soybeans, sacks of koji, a handcart of bales and the miso makers at work."""
    rng = random.Random(57)
    p = Painter(80, 62, (38, 42))
    yard_pts = [(1.6, 9.4), (39.4, 9.4), (39.4, 25.0), (33.0, 34.0), (1.6, 34.0)]
    ground = _sm_site(yard_pts)
    _sm_yard(
        p,
        [
            (2.4, 17.0),
            (6.0, 11.0),
            (12.0, 10.0),
            (38.6, 10.0),
            (39.2, 24.4),
            (33.4, 33.6),
            (2.4, 33.6),
        ],
        420,
    )
    shop = (8.4, 22.4, 25.6, 32.0)
    store = (24.6, 31.4, 25.4, 33.2)
    muro = (30.6, 36.4, 15.6, 22.6)
    _sm_cast(p, ground, [_sm_box(*shop, 6.2), _sm_box(*store, 8.6), _sm_box(*muro, 5.6)], 0.3)
    _miso_storehouse(p, store, 6.0, 2.4, False, 1)
    _miso_bale_shed(p, (2.6, 6.8, 18.4, 27.0), 2.8)
    _miso_workshop(p, shop, 4.1, 1.8, (5.6, 7.2))
    for k in range(4):
        _sm_bale(p, 9.2, 23.8 - 0.58 * k, 0, 0.8, 0.27)
    for k in range(3):
        _sm_bale(p, 9.2, 23.5 - 0.58 * k, 0.48, 0.8, 0.27)
    for k in range(2):
        _sm_bale(p, 9.2, 23.2 - 0.58 * k, 0.96, 0.8, 0.27)
    _miso_trays(p, 18.6, 24.0, 7)
    for u in (20.0, 20.6, 21.2):
        _sm_sack(p, u, 24.6, MISO_KOJI)
    _miso_rack(p, 26.0, 21.6, 4)
    _sm_person(p, 25.0, 22.6, (150, 96, 58), "band")
    _miso_muro(p, muro, 3.3, rng)
    _miso_stove(p, 38.0, 21.0, rng)
    _miso_stove(p, 38.0, 18.4, rng)
    spots = [(9.0 + 2.4 * i, 12.0 + 2.5 * j) for i in range(6) for j in range(3)]
    _miso_tub_rows(p, spots, 0.74, 1.05, rng)
    _sm_person(p, 24.6, 14.4, INDIGO, "band", 0.4)
    for k in range(2):
        _sm_sack(p, 25.8 + 0.6 * k, 13.4, (188, 182, 168), 0.6)
    _sm_persimmon(p, 4.2, 13.6, 5.4, rng)

    def bales(z: float) -> None:
        for k in range(3):
            _sm_bale(p, 30.0, 11.0 + 0.38 * k, z, 0.8, 0.22)
        _sm_bale(p, 30.9, 11.2, z, 0.8, 0.22)

    _sm_handcart(p, 29.8, 10.9, bales)
    _sm_person(p, 34.7, 11.4, (110, 82, 56), "hat", 0.3)
    return p.sprite()


def _miso_ladder(p: Painter, foot: tuple[float, float], top: P3) -> None:
    """A wooden ladder leaning from the ground at `foot` (u, v) up to `top` (u, v, z)."""
    wood = (150, 116, 76)
    du, dv = top[0] - foot[0], top[1] - foot[1]
    n = math.hypot(du, dv) or 1.0
    su, sv = -dv / n * 0.25, du / n * 0.25
    if n < 0.01:
        su, sv = 0.18, 0.18
    for k in (-1, 1):
        _bar(
            p,
            _sm_at(foot[0] + k * su, foot[1] + k * sv),
            _sm_at(top[0] + k * su, top[1] + k * sv, top[2]),
            0.08 * M,
            wood,
        )
    for j in range(1, int(top[2] / 0.32)):
        f = j * 0.32 / top[2]
        cu, cv = foot[0] + du * f, foot[1] + dv * f
        _bar(
            p,
            _sm_at(cu - su, cv - sv, top[2] * f),
            _sm_at(cu + su, cv + sv, top[2] * f),
            0.05 * M,
            shade(wood, 0.85),
        )


def _miso_water_tower(p: Painter, u: float, v: float, high: float) -> None:
    """The works' water tower: a great tub of cedar staves bound in iron hoops on a stage of
    timber `high` up, its four legs braced crosswise, a ladder up one of them."""
    wood = (112, 82, 58)
    legs = [(u - 1.3, v - 1.3), (u + 1.3, v - 1.3), (u + 1.3, v + 1.3), (u - 1.3, v + 1.3)]
    braces = []
    for (a0, b0), (a1, b1) in pairwise([*legs, legs[0]]):
        for z0, z1 in ((0.3, high * 0.5), (high * 0.5, high - 0.2)):
            braces.append(((a0, b0, z0), (a1, b1, z1)))
            braces.append(((a0, b0, z1), (a1, b1, z0)))
    back = [b for b in braces if (b[0][0] + b[1][0]) - (b[0][1] + b[1][1]) < 0]
    front = [b for b in braces if b not in back]
    for a, b in back:
        _bar(p, _sm_at(*a), _sm_at(*b), 0.12 * M, shade(wood, 0.7))
    for lu, lv in sorted(legs, key=lambda q: q[0] - q[1]):
        _air_show(p, _air_block(lu - 0.16, lu + 0.16, lv - 0.16, lv + 0.16, 0, high, wood))
    for a, b in front:
        _bar(p, _sm_at(*a), _sm_at(*b), 0.12 * M, wood)
    for z in (high * 0.5,):
        for (a0, b0), (a1, b1) in pairwise([*legs, legs[0]]):
            _bar(p, _sm_at(a0, b0, z), _sm_at(a1, b1, z), 0.14 * M, shade(wood, 0.9))
    _air_show(
        p, _air_block(u - 1.7, u + 1.7, v - 1.7, v + 1.7, high, high + 0.25, shade(wood, 1.1))
    )
    tub = 1.55
    _air_show(p, _air_prism(u, v, high + 0.25, high + 2.6, tub, tub, 24, SOY_CEDAR))
    _sm_staves(p, u, v, high + 0.25, high + 2.6, tub, tub, 24, SOY_CEDAR)
    for f in (0.15, 0.5, 0.85):
        _sm_ring(p, u, v, high + 0.25 + 2.35 * f, tub + 0.03, 0.12, (60, 58, 60))
    lid = [
        (u + tub * math.cos(t), v + tub * math.sin(t), high + 2.6)
        for t in _sm_steps(0, 2 * math.pi, 24)[:-1]
    ]
    _air_show(
        p,
        [
            Facet(
                tuple(lid[k : k + 2]) + ((u, v, high + 3.3),),
                shade(SOY_CEDAR, 0.9),
                (u, v, high + 2.0),
            )
            for k in range(len(lid) - 1)
        ]
        + [Facet((lid[-1], lid[0], (u, v, high + 3.3)), shade(SOY_CEDAR, 0.9), (u, v, high + 2.0))],
    )
    _miso_ladder(p, (u + 1.45, v - 1.45), (u + 1.45, v - 1.45, high))


def mega_miso_maker() -> Sprite:
    """A great miso works: a long ochre storehouse where the miso ripens, two storeys high with a
    ventilator of slats along its ridge, a koji room of clay and the workshop with its noren the
    brown of miso, a water tower of a great cedar tub on a timber stage, and before them its
    famous yard of giant cedar barrels, each crowned with a tall cone of river stones pressing
    the miso down, a worker up a ladder setting stones on one; clay stoves steaming the beans,
    piles of straw bales of soybeans, sacks of koji and a handcart of river stones."""
    rng = random.Random(71)
    p = Painter(96, 92, (48, 60))
    yard_pts = [(3.0, 7.0), (34.0, 7.0), (42.0, 13.0), (42.0, 39.0), (3.0, 39.0)]
    ground = _sm_site(yard_pts)
    _sm_yard(
        p,
        [
            (3.4, 8.4),
            (33.6, 7.4),
            (41.6, 13.4),
            (41.6, 38.6),
            (11.0, 38.6),
            (6.0, 30.0),
            (3.4, 29.0),
        ],
        640,
    )
    store = (12.0, 37.0, 30.6, 37.6)
    muro = (4.2, 10.6, 20.4, 28.6)
    shop = (3.6, 15.6, 9.4, 15.6)
    _sm_cast(
        p,
        ground,
        [
            _sm_box(*store, 11.0),
            _sm_box(*muro, 5.6),
            _sm_box(*shop, 6.2),
            _sm_box(37.2, 40.2, 16.2, 19.2, 10.0),
        ],
        0.3,
    )
    _miso_storehouse(p, store, 7.2, 2.7, True, 4, True, (0.3, 0.7))
    _sm_persimmon(p, 4.0, 31.0, 5.6, rng)
    _miso_muro(p, muro, 3.3, rng)
    _miso_stove(p, 12.4, 26.4, rng)
    _miso_stove(p, 12.4, 23.8, rng)
    for k in range(4):
        _sm_bale(p, 18.6, 28.4 - 0.58 * k, 0, 0.8, 0.27)
    for k in range(3):
        _sm_bale(p, 18.6, 28.1 - 0.58 * k, 0.48, 0.8, 0.27)
    for k in range(4):
        _sm_bale(p, 29.0, 28.4 - 0.58 * k, 0, 0.8, 0.27)
    for k in range(3):
        _sm_bale(p, 29.0, 28.1 - 0.58 * k, 0.48, 0.8, 0.27)
    for u in (22.0, 22.6, 23.2, 24.6):
        _sm_sack(p, u, 28.6, MISO_KOJI)
    _miso_water_tower(p, 38.7, 17.7, 7.4)
    spots = [(17.4 + 2.8 * i, 11.8 + 2.8 * j) for i in range(5) for j in range(4)]
    ladder_at = spots[8]
    _sm_stone_heap(p, 33.6, 28.2, 0, 1.1, rng, 0.7)
    for u, v in sorted(spots, key=lambda q: q[0] - q[1]):
        _sm_tub(p, u, v, 1.08, 2.1, rng, SOY_CEDAR, 1.45)
        if (u, v) == ladder_at:
            _miso_ladder(p, (u + 0.2, v - 2.0), (u + 0.2, v - 1.05, 2.1))
            _sm_person(p, u + 0.2, v - 1.55, INDIGO, "band", 0.3, 1.0)
    _sm_person(p, 15.0, 17.4, (150, 96, 58), "band", 0.5)
    _sm_person(p, 32.4, 11.0, INDIGO, "hat")
    _sm_person(p, 32.4, 26.8, (150, 96, 58), "band", 0.6)
    _miso_workshop(p, shop, 4.1, 1.8, (5.4, 7.0))
    _miso_trays(p, 6.0, 7.8, 6)
    _sm_pine(p, 41.0, 31.0, 5.6, rng)

    def stones(z: float) -> None:
        _sm_stone_heap(p, 24.6, 8.6, z, 0.75, rng, 0.8)

    _sm_handcart(p, 23.4, 8.0, stones)
    _sm_person(p, 28.6, 8.6, (110, 82, 56), "band", 0.5)
    return p.sprite()
