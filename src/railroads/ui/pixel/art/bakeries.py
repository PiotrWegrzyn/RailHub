"""The bakeries, built like models on a layout and measured in metres by the house (parts.METRE).

The bakery is a village baker's house: a ground floor of warm brick under an upper storey of oak
timber framing and honey plaster, a steep roof of red plain tiles, a bow-fronted shop window
heaped with loaves and pretzels under a red and white striped awning, and a gilt pretzel hung
on an iron bracket by the door. Against its gable a domed brick bread oven glows at its mouth,
its wood stacked beside it, and the baker in white stands at it with his peel; a hand cart of
flour sacks waits by the shop."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art.arms_and_rails import _clip, _cylinder, _face, _rod3
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import (
    OAK,
    SHADED,
    Face,
    Frame,
    Roof,
    Slope,
    Wall,
    _band,
    _brickwork,
    _caps,
    _casement,
    _door,
    _gutter,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
    _stack,
    _steps,
    _strip,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, along_hex, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

type Ground = tuple[float, float, float, float]

BAKE_BRICK: RGB = (172, 84, 58)
BAKE_PLASTER: RGB = (236, 204, 142)
BAKE_TILES: RGB = (184, 78, 50)
BAKE_SHOPFRONT: RGB = (92, 56, 36)
BAKE_CREAM: RGB = (242, 232, 206)
BAKE_GILT: RGB = (232, 184, 70)
BAKE_IRON: RGB = (44, 42, 44)
BAKE_CRUST: RGB = (196, 124, 54)
BAKE_DARK_CRUST: RGB = (150, 84, 38)
BAKE_PALE_CRUST: RGB = (226, 176, 102)
BAKE_DISPLAY: RGB = (122, 94, 72)
BAKE_AWNING: tuple[RGB, RGB] = ((196, 44, 40), (246, 240, 226))
BAKE_SACK: RGB = (230, 222, 200)
BAKE_FLOUR: RGB = (240, 236, 226)
BAKE_SMOKE: RGB = (222, 220, 222)
BAKE_FIRE: RGB = (255, 156, 46)
BAKE_EMBER: RGB = (255, 222, 120)
BAKE_SOOT: RGB = (62, 54, 52)
BAKE_SKIN: RGB = (230, 188, 156)
BAKE_WHITE: RGB = (246, 246, 242)
BAKE_LOG: RGB = (178, 138, 92)
BAKE_BARK: RGB = (96, 72, 52)
BAKE_WOOD: RGB = (150, 108, 70)
BAKE_GERANIUM: RGB = (214, 44, 50)


def _frame(u: float, v: float) -> Frame:
    """The frame whose ground point (u, v) falls on the sprite's anchor."""
    return Frame(-(u + v) * M, -(u - v) * M / 2)


def _cast(p: Painter, f: Frame, ground: Ground, reach: float, k: float = 0.28) -> None:
    """The shadow a block on `ground` casts `reach` metres over the ground beyond its shaded
    wall, the light coming from the top left."""
    u0, u1, v0, v1 = ground
    corners = [
        (u0, v0),
        (u1, v0),
        (u1 + reach, v0 + reach * 0.5),
        (u1 + reach, v1 + reach * 0.5),
        (u0 + reach, v1 + reach * 0.5),
        (u0, v1),
    ]
    p.glaze([f.at(u, v) for u, v in corners], (20, 18, 30), k)


def _ridge_roof(
    p: Painter,
    f: Frame,
    ground: Ground,
    eave: float,
    rise: float,
    colour: RGB,
    wall: RGB,
    rng: random.Random,
    *,
    cover: str = "plain",
    overhang: float = 0.4,
    verge: float = 0.35,
    board: RGB = BAKE_SHOPFRONT,
    gable: Callable[[Wall], None] | None = None,
) -> Roof:
    """A gable roof over a block on `ground` whose ridge runs along its lit wall `rise` over its
    eaves `eave` up, its gable on the shaded wall: overhanging eaves with a gutter, a verge with a
    bargeboard, ridge tiles, and `gable` called to dress the gable's triangle."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    half = deep / 2
    k = rise / half
    e, g = overhang, verge
    ze, zt = eave - e * k, eave + rise
    run, reach = long + 2 * g, half + e
    front = Slope((u0 - g, v0 - e, ze), (1, 0), (0, 1), k, run, ((0, reach), (run, reach)))
    back = Slope((u1 + g, v1 + e, ze), (-1, 0), (0, -1), k, run, ((0, reach), (run, reach)))
    end = Face(f, u1, v0, False)
    _roof_plane(p, f, back, shade(colour, 0.62), cover, rng)
    p.polygon([end.at(0, eave - 0.05), end.at(deep, eave - 0.05), end.at(half, zt)], end.tone(wall))
    if gable is not None:
        gable(Wall(end, deep, eave, zt))
    a = end.at
    p.glaze(
        [
            a(0, eave),
            a(half, zt),
            a(deep, eave),
            a(deep - 0.5, eave),
            a(half, zt - 0.6),
            a(0.5, eave),
        ],
        (20, 18, 30),
        0.24,
    )
    _strip(p, f, back, 0, g, shade(colour, 0.62))
    _roof_plane(p, f, front, colour, cover, rng)
    _caps(p, f, front, colour)
    _band(
        p,
        f,
        [(u1 + g, v0 - e, ze), (u1 + g, v0 + half, zt), (u1 + g, v1 + e, ze)],
        0.22,
        shade(board, SHADED),
    )
    _gutter(p, f, front, board, 1)
    return Roof((front, back))


def _timbers(p: Painter, wall: Wall, z0: float, z1: float, windows: tuple[float, ...]) -> None:
    """The oak frame of a half-timbered storey from `z0` to `z1` up a wall: a sill beam and a
    plate, posts at the corners and either side of each window centred at `windows`, rails under
    and over them, and braces running up into the corners."""
    face, long, beam = wall.face, wall.width, 0.16
    _rod(p, face, (0, z0 + 0.08), (long, z0 + 0.08), 0.2, OAK)
    _rod(p, face, (0, z1 - 0.08), (long, z1 - 0.08), 0.18, OAK)
    posts = [0.1, long - 0.1]
    for s in windows:
        posts += [s - 0.6, s + 0.6]
    for s in posts:
        _rod(p, face, (s, z0 + 0.1), (s, z1 - 0.1), beam, OAK)
    for s in windows:
        _rod(p, face, (s - 0.6, z0 + 0.62), (s + 0.6, z0 + 0.62), beam * 0.8, OAK)
    bays = sorted(posts)
    for a, b in pairwise(bays):
        if b - a < 0.5:
            continue
        mid = (a + b) / 2
        if (a, b) in ((bays[0], bays[1]), (bays[-2], bays[-1])) or b - a > 1.6:
            _rod(p, face, (a + 0.05, z0 + 0.15), (mid, z1 - 0.15), beam * 0.9, OAK)
            _rod(p, face, (b - 0.05, z0 + 0.15), (mid, z1 - 0.15), beam * 0.9, OAK)


def _gable_timbers(p: Painter, wall: Wall) -> None:
    """The timbers of a half-timbered gable: a collar, a king post to the ridge and braces."""
    face, half = wall.face, wall.width / 2
    apex = wall.apex or wall.base
    _rod(p, face, (0.2, wall.base + 0.08), (wall.width - 0.2, wall.base + 0.08), 0.18, OAK)
    collar = wall.base + (apex - wall.base) * 0.5
    lo, hi = wall.extent(collar)
    _rod(p, face, (lo, collar), (hi, collar), 0.15, OAK)
    _rod(p, face, (half, wall.base + 0.1), (half, apex - 0.25), 0.16, OAK)
    for s in (half - 1.5, half + 1.5):
        _rod(p, face, (s, wall.base + 0.1), (s, wall.top(s) - 0.12), 0.14, OAK)
    for s in (0.9, wall.width - 0.9):
        _rod(
            p, face, (s, wall.base + 0.12), (half + (0.6 if s < half else -0.6), collar), 0.12, OAK
        )


def _loaf(p: Painter, x: float, y: float, long: float, colour: RGB) -> None:
    """A loaf `long` metres seen from the side at (x, y) on the screen: a domed crust lit on top
    with slashes across it."""
    w, h = long * M / 2, long * 0.42 * M
    p.blob(x - w, y - h, x + w, y + h * 0.35, shade(colour, 0.8))
    p.blob(x - w * 0.94, y - h * 1.02, x + w * 0.9, y + h * 0.1, colour)
    p.blob(x - w * 0.6, y - h * 0.92, x + w * 0.4, y - h * 0.45, shade(colour, 1.18))
    for t in (-0.4, 0.05, 0.5):
        _bar(
            p,
            (x + t * w - 0.08 * M, y - h * 0.3),
            (x + t * w + 0.1 * M, y - h * 0.85),
            0.05 * M,
            shade(colour, 0.7),
        )


def _pretzel_line(size: float) -> list[tuple[float, float]]:
    """The middle line of a pretzel's rope, `size` metres across, x right and y up: from one end
    tied to the bottom of its loop, up through the twist, round the loop and back through the
    twist to the other end."""
    knots = [
        (-0.42, -0.62),
        (-0.16, -0.22),
        (0.0, 0.0),
        (0.24, 0.34),
        (0.5, 0.56),
        (0.84, 0.46),
        (0.98, 0.06),
        (0.82, -0.42),
        (0.42, -0.74),
        (0.0, -0.8),
        (-0.42, -0.74),
        (-0.82, -0.42),
        (-0.98, 0.06),
        (-0.84, 0.46),
        (-0.5, 0.56),
        (-0.24, 0.34),
        (0.0, 0.0),
        (0.16, -0.22),
        (0.42, -0.62),
    ]
    out = []
    for k in range(len(knots) - 1):
        p0 = knots[max(k - 1, 0)]
        p1, p2 = knots[k], knots[k + 1]
        p3 = knots[min(k + 2, len(knots) - 1)]
        for t in np.linspace(0, 1, 5, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(
                tuple(
                    0.5
                    * (
                        2 * p1[i]
                        + (-p0[i] + p2[i]) * t
                        + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2
                        + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3
                    )
                    * size
                    / 2
                    for i in range(2)
                )
            )
    out.append((knots[-1][0] * size / 2, knots[-1][1] * size / 2))
    return out


def _pretzel(p: Painter, x: float, y: float, size: float, colour: RGB, rope: float = 0.15) -> None:
    """A pretzel `size` metres across standing upright, centred at (x, y) on the screen, its rope
    `rope` of its size thick: a dark rim, its colour and a sheen along the top of the rope."""
    line = [(x + a * M, y - b * M) for a, b in _pretzel_line(size)]
    thick = rope * size * M
    for q0, q1 in pairwise(line):
        _bar(p, q0, q1, thick * 1.35, shade(colour, 0.52))
    for q0, q1 in pairwise(line):
        _bar(p, q0, q1, thick, colour)
    for q0, q1 in pairwise(line):
        _bar(
            p,
            (q0[0] - thick * 0.15, q0[1] - thick * 0.22),
            (q1[0] - thick * 0.15, q1[1] - thick * 0.22),
            thick * 0.35,
            shade(colour, 1.3),
        )


def _gilt_pretzel(p: Painter, face: Face, s: float, z: float, out: float, size: float) -> None:
    """The baker's sign: a gilt pretzel `size` metres across hung from a scrolled iron bracket
    `out` from a wall at `s` along it and `z` up."""
    root, tip = face.at(s, z), face.at(s, z, out)
    _bar(p, root, tip, 0.09 * M, BAKE_IRON)
    stay = face.at(s, z - 0.7)
    _bar(p, stay, face.at(s, z, out * 0.7), 0.06 * M, BAKE_IRON)
    curl = face.at(s, z + 0.18, out * 0.35)
    p.ellipse(
        curl[0] - 0.12 * M, curl[1] - 0.12 * M, curl[0] + 0.12 * M, curl[1] + 0.12 * M, BAKE_IRON
    )
    hang = face.at(s, z - 0.25, out * 0.82)
    _bar(p, (hang[0], hang[1] - 0.2 * M), hang, 0.04 * M, BAKE_IRON)
    _pretzel(p, hang[0], hang[1] + size * 0.4 * M, size, BAKE_GILT, 0.12)


def _bow_window(
    p: Painter, f: Frame, face: Face, s: float, wide: float, out: float, rng: random.Random
) -> None:
    """A shop window bowed out `out` from a lit wall, `wide` across centred `s` along it: a
    panelled stall riser, curved glazing in small panes showing shelves heaped with loaves, round
    loaves and pretzels, a fascia with a gilt line, and a lead top."""
    count = 7
    turns = np.linspace(0, math.pi, count + 1)
    arc = [(s - wide / 2 * math.cos(t), out * math.sin(t)) for t in turns]

    def at(a: float, o: float, z: float) -> tuple[float, float, float]:
        u, v = face.ground(a, o)
        return u, v, z

    z_riser, z_glass, z_top, z_lid = 0.75, 2.4, 2.78, 2.86
    for (a0, o0), (a1, o1) in pairwise(arc):
        _face(
            p,
            f,
            [at(a0, o0, 0.0), at(a1, o1, 0.0), at(a1, o1, z_riser), at(a0, o0, z_riser)],
            BAKE_SHOPFRONT,
        )
        _face(
            p,
            f,
            [
                at(a0, o0, 0.16),
                at(a1, o1, 0.16),
                at(a1, o1, z_riser - 0.14),
                at(a0, o0, z_riser - 0.14),
            ],
            shade(BAKE_SHOPFRONT, 1.25),
            0.7,
        )
        _face(
            p,
            f,
            [at(a0, o0, z_riser), at(a1, o1, z_riser), at(a1, o1, z_glass), at(a0, o0, z_glass)],
            BAKE_DISPLAY,
        )
    lit_side = 0
    goods = ("loaf", "round", "pretzel", "loaf", "rolls", "pretzel", "round")
    for row, z in enumerate((0.98, 1.5, 1.98)):
        for i, ((a0, o0), (a1, o1)) in enumerate(pairwise(arc)):
            depth = 0.18
            lo = at(a0 + (s - a0) * 0.0, max(o0 - depth, 0), z)
            hi = at(a1, max(o1 - depth, 0), z)
            _rod3(p, f, lo, hi, 0.05, shade(BAKE_WOOD, 0.7))
            kind = goods[(i + row * 3) % len(goods)]
            for t in (0.3, 0.72):
                q = (lo[0] + (hi[0] - lo[0]) * t, lo[1] + (hi[1] - lo[1]) * t, z + 0.02)
                x, y = f.at(*q)
                tint = rng.choice((BAKE_CRUST, BAKE_PALE_CRUST, BAKE_DARK_CRUST, BAKE_CRUST))
                if kind == "loaf":
                    _loaf(p, x, y, 0.42, tint)
                elif kind == "round":
                    p.blob(x - 0.17 * M, y - 0.3 * M, x + 0.17 * M, y + 0.02 * M, shade(tint, 0.85))
                    p.blob(
                        x - 0.13 * M, y - 0.28 * M, x + 0.09 * M, y - 0.12 * M, shade(tint, 1.15)
                    )
                elif kind == "pretzel":
                    _pretzel(p, x, y - 0.18 * M, 0.36, BAKE_DARK_CRUST, 0.2)
                else:
                    for dx in (-0.1, 0.0, 0.1):
                        r = 0.07 * M
                        p.blob(
                            x + dx * M - r,
                            y - 0.12 * M - r,
                            x + dx * M + r,
                            y - 0.12 * M + r,
                            BAKE_PALE_CRUST,
                        )
            lit_side += 1
    for i, (a, o) in enumerate(arc):
        if 0 < i < len(arc) - 1:
            _rod3(p, f, at(a, o, z_riser), at(a, o, z_glass), 0.07, BAKE_CREAM)
    for (a0, o0), (a1, o1) in pairwise(arc):
        for z in (1.25, 1.78):
            _rod3(p, f, at(a0, o0, z), at(a1, o1, z), 0.035, BAKE_CREAM)
        g0, g1 = (
            f.at(*at(a0, o0, z_glass - 0.1)),
            f.at(*at(a0 + (a1 - a0) * 0.5, o0 + (o1 - o0) * 0.5, z_riser + 0.5)),
        )
        _bar(p, g0, g1, 0.06 * M, shade(BAKE_DISPLAY, 1.12))
    for (a0, o0), (a1, o1) in pairwise(arc):
        _face(
            p,
            f,
            [at(a0, o0, z_glass), at(a1, o1, z_glass), at(a1, o1, z_top), at(a0, o0, z_top)],
            BAKE_SHOPFRONT,
        )
        _rod3(p, f, at(a0, o0, z_glass + 0.2), at(a1, o1, z_glass + 0.2), 0.04, BAKE_GILT)
        _ledge_point = at(a0, o0 + 0.05, z_riser)
        _rod3(p, f, _ledge_point, at(a1, o1 + 0.05, z_riser), 0.08, BAKE_CREAM)
    rim = [at(a, o + 0.06, z_top) for a, o in arc]
    lid = rim + [at(s + wide / 2 + 0.05, 0, z_lid + 0.1), at(s - wide / 2 - 0.05, 0, z_lid + 0.1)]
    p.polygon([f.at(*q) for q in lid], (118, 124, 134))
    for q0, q1 in pairwise(rim):
        _rod3(p, f, q0, q1, 0.06, (150, 156, 164))


def _shop_window(p: Painter, face: Face, s0: float, s1: float, rng: random.Random) -> None:
    """A flat shop window from `s0` to `s1` along a wall on a panelled stall riser: big panes
    showing shelves of loaves, a brown frame with a gilt line over it."""
    _pane(p, face, s0 - 0.15, s1 + 0.15, 0, 2.75, BAKE_SHOPFRONT)
    _pane(p, face, s0, s1, 0.15, 0.7, BAKE_SHOPFRONT, k=1.25)
    _pane(p, face, s0, s1, 0.8, 2.4, BAKE_DISPLAY)
    for z in (1.0, 1.55, 2.05):
        _rod(p, face, (s0, z), (s1, z), 0.05, shade(BAKE_WOOD, 0.7))
        s = s0 + 0.25
        while s < s1 - 0.2:
            x, y = face.at(s, z + 0.02)
            tint = rng.choice((BAKE_CRUST, BAKE_PALE_CRUST, BAKE_DARK_CRUST))
            if rng.random() < 0.3:
                _pretzel(p, x, y - 0.18 * M, 0.36, BAKE_DARK_CRUST, 0.2)
            else:
                _loaf(p, x, y, 0.42, tint)
            s += 0.45
    for s in (s0 + (s1 - s0) / 3, s0 + 2 * (s1 - s0) / 3):
        _rod(p, face, (s, 0.8), (s, 2.4), 0.07, BAKE_CREAM)
    _rod(p, face, (s0, 0.78), (s1, 0.78), 0.08, BAKE_CREAM)
    _rod(p, face, (s0, 2.42), (s1, 2.42), 0.08, BAKE_CREAM)
    _rod(p, face, (s0 - 0.1, 2.6), (s1 + 0.1, 2.6), 0.04, BAKE_GILT)
    a = face.at
    p.glaze([a(s0 + 0.2, 2.3), a(s0 + 0.6, 2.3), a(s0 + 0.2, 1.4)], (255, 255, 255), 0.18)


def _awning(
    p: Painter,
    f: Frame,
    face: Face,
    s0: float,
    s1: float,
    z: float,
    out: float,
    drop: float,
    canvas: tuple[RGB, RGB] = BAKE_AWNING,
) -> None:
    """A canvas awning striped in the two colours of `canvas` let down from a lit wall `z` up, from
    `s0` to `s1` along it, reaching `out` from it and falling `drop` to its scalloped valance, its
    end cheek showing."""
    stripes = max(4, round((s1 - s0) / 0.42))
    a = face.at
    for k in range(stripes):
        t0 = s0 + (s1 - s0) * k / stripes
        t1 = s0 + (s1 - s0) * (k + 1) / stripes
        colour = canvas[k % 2]
        p.polygon(
            [a(t0, z), a(t1, z), a(t1, z - drop, out), a(t0, z - drop, out)], shade(colour, 1.02)
        )
        bottom = z - drop - 0.32
        mid = (t0 + t1) / 2
        p.polygon(
            [
                a(t0, z - drop, out),
                a(t1, z - drop, out),
                a(t1, bottom + 0.08, out),
                a(mid, bottom, out),
                a(t0, bottom + 0.08, out),
            ],
            face.tone(colour, 0.9),
        )
    _bar(p, a(s0, z - drop, out), a(s1, z - drop, out), 0.05 * M, shade(canvas[0], 0.6))
    p.polygon(
        [a(s1, z), a(s1, z - drop, out), a(s1, z - drop - 0.3, out), a(s1, z - 0.2)],
        shade(canvas[0], 0.72),
    )
    for s in (s0 + 0.05, s1 - 0.05):
        _bar(p, a(s, z - 0.75), a(s, z - drop, out), 0.04 * M, BAKE_IRON)


def _flue_smoke(p: Painter, x: float, y: float, size: float, colour: RGB = BAKE_SMOKE) -> None:
    """Wood smoke rising from (x, y) on the screen and drifting to the right as it thins."""
    blobs = []
    for k in range(5):
        r = size * (0.55 + 0.32 * k)
        dx, dy = 0.45 * k * k * size, -1.15 * k * size
        blobs.append((x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r * 0.8) * M))
    p.soft(blobs[:2], colour, 0.92, 0.12)
    p.soft(blobs[2:], colour, 0.7, 0.3)


def _dome(
    p: Painter,
    f: Frame,
    centre: tuple[float, float, float],
    r: float,
    high: float,
    colour: RGB,
    rng: random.Random,
) -> None:
    """A dome `r` round and `high` tall on `centre`, laid in courses: each facet toned by the
    way it faces and a touch lighter or darker than the next, as old brick is."""
    u, v, z = centre
    lats = np.linspace(0, math.pi / 2, 13)
    lons = np.linspace(0, 2 * math.pi, 41)

    def at(lat: float, lon: float) -> tuple[float, float, float]:
        return (
            u + r * math.cos(lat) * math.cos(lon),
            v + r * math.cos(lat) * math.sin(lon),
            z + high * math.sin(lat),
        )

    for la0, la1 in pairwise(lats):
        for lo0, lo1 in pairwise(lons):
            lat, lon = (la0 + la1) / 2, (lo0 + lo1) / 2
            n = (
                math.cos(lat) * math.cos(lon) / r,
                math.cos(lat) * math.sin(lon) / r,
                math.sin(lat) / high,
            )
            if n[0] - n[1] + n[2] <= 0:
                continue
            quad = [at(la0, lo0), at(la0, lo1), at(la1, lo1), at(la1, lo0)]
            length = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
            light = (-0.35 * n[0] - 0.75 * n[1] + 0.95 * n[2]) / length / 1.26
            tint = (0.62 + 0.55 * max(light, 0.0)) * rng.uniform(0.95, 1.05)
            p.polygon([f.at(*q) for q in quad], shade(colour, tint))
    for lat in lats[2:-3:2]:
        ring = [at(lat, lon) for lon in np.linspace(math.radians(-150), math.radians(60), 16)]
        for q0, q1 in pairwise(ring):
            _rod3(p, f, q0, q1, 0.025, shade(colour, 0.78))


def _dome_oven(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random
) -> tuple[float, float, float]:
    """A domed brick bread oven on a brick plinth centred at (u, v), its arched mouth towards
    the viewer's right glowing with the fire and blackened with soot over it, a flue standing over
    the mouth; returns the top of the flue."""
    r, base, high = 1.65, 0.85, 1.7
    plinth = (u - r - 0.1, u + r + 0.1, v - r - 0.1, v + r + 0.1)
    plinth_brick = shade(BAKE_BRICK, 0.82)
    lit, side = _hall(p, f, plinth, 0, base, plinth_brick, shade(plinth_brick, 1.05))
    for face in (lit, side):
        _brickwork(p, Wall(face, 2 * r + 0.2, base), 0.05, base, plinth_brick, rng)
        _ledge(p, face, -0.04, 2 * r + 0.24, base + 0.04, 0.06, 0.1, shade(BAKE_BRICK, 1.12))
    _dome(p, f, (u, v, base + 0.05), r, high, (198, 112, 76), rng)
    x, y = f.at(u + 0.6, v, base + high * 0.75)
    p.soft([(x - 0.7 * M, y - 0.6 * M, x + 0.9 * M, y + 0.5 * M)], BAKE_SOOT, 0.55, 0.35)
    mu, half = u + r * 0.92, 0.5
    mouth = Face(f, mu, v - half - 0.25, False)
    arch_high = base + 0.85
    _hall(
        p,
        f,
        (mu - 0.5, mu, v - half - 0.25, v + half + 0.25),
        base,
        arch_high + 0.25,
        shade(BAKE_BRICK, 0.95),
        shade(BAKE_BRICK, 1.0),
    )

    def ring(t: float, reach: float, lift: float) -> Point:
        return mouth.at(0.25 + half - reach * math.cos(t), base + 0.12 + lift * math.sin(t))

    turns = np.linspace(0, math.pi, 11)
    p.polygon([ring(t, half + 0.22, 0.78) for t in turns], shade(BAKE_BRICK, 0.8))
    for k, (t0, t1) in enumerate(pairwise(turns)):
        p.polygon(
            [
                ring(t0, half + 0.2, 0.76),
                ring(t1, half + 0.2, 0.76),
                ring(t1, half, 0.6),
                ring(t0, half, 0.6),
            ],
            shade(BAKE_BRICK, 1.08 if k % 2 else 0.92),
        )
    p.polygon([ring(t, half, 0.6) for t in turns], (30, 20, 18))
    p.polygon([ring(t, half * 0.8, 0.42) for t in turns], BAKE_FIRE)
    cx, cy = mouth.at(0.25 + half, base + 0.24)
    p.blob(cx - 0.3 * M, cy - 0.2 * M, cx + 0.3 * M, cy + 0.08 * M, BAKE_EMBER)
    _ledge(p, mouth, 0.05, 2 * half + 0.45, base + 0.12, 0.3, 0.12, (170, 164, 152))
    gx, gy = f.at(mu + 1.4, v, 0)
    p.soft([(gx - 1.3 * M, gy - 0.5 * M, gx + 1.3 * M, gy + 0.6 * M)], BAKE_FIRE, 0.3, 0.5)
    flue = (mu - 0.45, mu - 0.05, v - 0.2, v + 0.2)
    _hall(p, f, flue, arch_high, base + high + 1.0, shade(BAKE_BRICK, 0.9), BAKE_SOOT)
    _hall(
        p,
        f,
        (flue[0] - 0.06, flue[1] + 0.06, flue[2] - 0.06, flue[3] + 0.06),
        base + high + 0.85,
        base + high + 1.0,
        shade(BAKE_BRICK, 0.8),
        BAKE_SOOT,
    )
    return f.at(mu - 0.25, v, base + high + 1.05)


def _logs(
    p: Painter, f: Frame, u: float, v0: float, v1: float, high: float, rng: random.Random
) -> None:
    """Split oven wood stacked against a wall from `v0` to `v1` at `u`, `high` metres high under
    a lean-to of boards, the sawn ends of the logs out towards the viewer's right, a few lying
    loose in front."""
    deep = 0.8
    _hall(p, f, (u, u + deep, v0, v1), 0, high, shade(BAKE_BARK, 0.62), shade(BAKE_BARK, 1.1))
    face = Face(f, u + deep, v0, False)
    z, row = 0.0, 0
    while z < high - 0.2:
        s = 0.22 + (0.22 if row % 2 else 0)
        while s < v1 - v0 - 0.15:
            x, y = face.at(s, z + 0.21)
            r = rng.uniform(0.16, 0.19) * M
            p.blob(x - r, y - r * 1.05, x + r, y + r, shade(BAKE_BARK, rng.uniform(0.85, 1.05)))
            q = r * 0.74
            p.blob(
                x - q, y - q * 1.05, x + q, y + q * 0.95, shade(BAKE_LOG, rng.uniform(0.95, 1.18))
            )
            s += 0.44
        z += 0.36
        row += 1
    boards = (112, 88, 64)
    a = f.at
    p.polygon(
        [
            a(u, v0 - 0.15, high + 0.5),
            a(u, v1 + 0.15, high + 0.5),
            a(u + deep + 0.3, v1 + 0.15, high + 0.1),
            a(u + deep + 0.3, v0 - 0.15, high + 0.1),
        ],
        boards,
        shade(boards, 0.6),
    )
    for k in range(1, 7):
        t = v0 - 0.15 + (v1 - v0 + 0.3) * k / 7
        _bar(
            p, a(u, t, high + 0.5), a(u + deep + 0.3, t, high + 0.1), 0.04 * M, shade(boards, 0.75)
        )
    p.polygon(
        [
            a(u + deep + 0.3, v0 - 0.15, high + 0.1),
            a(u + deep + 0.3, v1 + 0.15, high + 0.1),
            a(u + deep + 0.3, v1 + 0.15, high - 0.02),
            a(u + deep + 0.3, v0 - 0.15, high - 0.02),
        ],
        shade(boards, SHADED),
    )
    for k in range(3):
        lu, lv = u + deep + 0.5 + 0.3 * k, v0 + 0.4 + 0.45 * k
        _rod3(p, f, (lu, lv, 0.1), (lu + 0.6, lv - 0.35, 0.1), 0.2, BAKE_BARK)
        x, y = f.at(lu + 0.6, lv - 0.35, 0.1)
        p.blob(x - 0.1 * M, y - 0.12 * M, x + 0.1 * M, y + 0.1 * M, BAKE_LOG)


def _sack(p: Painter, f: Frame, u: float, v: float, z: float, colour: RGB = BAKE_SACK) -> None:
    """A full sack of flour 0.8 m long lying at (u, v, z), tied at its neck, a blue band round
    it."""
    x, y = f.at(u, v, z)
    w, h = 0.5 * M, 0.32 * M
    p.blob(x - w, y - h * 1.6, x + w, y + h * 0.3, shade(colour, 0.72))
    p.blob(x - w * 0.95, y - h * 1.7, x + w * 0.9, y + h * 0.1, colour)
    p.blob(x - w * 0.7, y - h * 1.6, x + w * 0.3, y - h * 0.9, shade(colour, 1.06))
    _bar(p, (x + w * 0.1, y - h * 1.55), (x + w * 0.2, y + h * 0.05), 0.07 * M, (84, 112, 168))
    p.blob(x + w * 0.82, y - h * 1.1, x + w * 1.12, y - h * 0.4, shade(colour, 0.85))


def _handcart(p: Painter, f: Frame, u: float, v: float, sacks: int, rng: random.Random) -> None:
    """A baker's two-wheeled hand cart standing at (u, v) on its legs, its handles towards the
    viewer's left, loaded with flour sacks."""
    wood = (128, 92, 60)
    wheel = (88, 66, 46)
    for side in (1,):
        x, y = f.at(u + 0.15, v + side * 0.62, 0.5)
        p.ellipse(x - 0.28 * M, y - 0.52 * M, x + 0.28 * M, y + 0.52 * M, wheel)
    _hall(p, f, (u - 0.8, u + 0.8, v - 0.55, v + 0.55), 0.48, 0.58, wood, shade(wood, 1.12))
    lit, side_face = _hall(p, f, (u - 0.8, u + 0.8, v - 0.55, v + 0.55), 0.58, 0.82, wood, None)
    for face, long in ((lit, 1.6), (side_face, 1.1)):
        _rod(p, face, (0, 0.7), (long, 0.7), 0.03, shade(wood, 0.7))
    for k in range(sacks):
        du, dv = (-0.35 + 0.7 * (k % 2), 0.22 - 0.44 * ((k // 2) % 2))
        _sack(
            p,
            f,
            u + du,
            v + dv,
            0.82 + 0.28 * (k // 4),
            BAKE_SACK if k % 3 else shade(BAKE_SACK, 0.94),
        )
    x, y = f.at(u + 0.15, v - 0.62, 0.5)
    p.ellipse(x - 0.3 * M, y - 0.54 * M, x + 0.3 * M, y + 0.54 * M, wheel)
    p.ellipse(x - 0.2 * M, y - 0.4 * M, x + 0.2 * M, y + 0.4 * M, shade(wheel, 1.5))
    for t in np.linspace(0, math.pi, 4, endpoint=False):
        _bar(
            p,
            (x - 0.2 * M * math.cos(t), y - 0.4 * M * math.sin(t)),
            (x + 0.2 * M * math.cos(t), y + 0.4 * M * math.sin(t)),
            0.05 * M,
            wheel,
        )
    for dv in (-0.42, 0.42):
        _rod3(p, f, (u - 0.8, v + dv, 0.55), (u - 2.0, v + dv, 0.75), 0.08, wood)
    _rod3(p, f, (u + 0.7, v - 0.45, 0.5), (u + 0.75, v - 0.45, 0.0), 0.07, wood)


def _oval(p: Painter, a: Point, b: Point, colour: RGB) -> None:
    """A filled oval in the box between the corners `a` and `b`, whichever way round."""
    p.blob(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), colour)


def _figure(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB,
    *,
    legs: RGB = (52, 50, 58),
    head: str = "bare",
    hat: RGB = (40, 36, 36),
    skirt: bool = False,
    apron: RGB | None = None,
    basket: bool = False,
    facing: int = 1,
    tall: float = 1.75,
    z: float = 0.0,
) -> None:
    """Someone `tall` metres standing at (u, v): legs or a long skirt, a coat lit on its left, an
    apron if given, a head bare, in a cap, a baker's tall white cap, a bonnet or a top hat, and a
    basket of bread on the arm if `basket`."""
    x, y = f.at(u, v, z)
    m = M * tall / 1.75

    def pt(a: float, b: float) -> Point:
        return x + a * m * facing, y - b * m

    if z == 0:
        p.blob(x - 0.35 * m, y - 0.1 * m, x + 0.45 * m, y + 0.14 * m, (40, 40, 40), 90)
    if skirt:
        p.polygon([pt(-0.3, 0.0), pt(0.3, 0.0), pt(0.17, 0.92), pt(-0.17, 0.92)], coat)
        p.polygon([pt(0.05, 0.0), pt(0.3, 0.0), pt(0.17, 0.92), pt(0.05, 0.92)], shade(coat, 0.78))
        waist = 0.9
    else:
        _bar(p, pt(-0.09, 0.0), pt(-0.09, 0.84), 0.16 * m, shade(legs, 0.92))
        _bar(p, pt(0.09, 0.0), pt(0.09, 0.84), 0.16 * m, shade(legs, 0.72))
        waist = 0.8
    top = waist + 0.6
    p.polygon([pt(-0.23, waist), pt(0.23, waist), pt(0.2, top), pt(-0.2, top)], coat)
    p.polygon([pt(0.04, waist), pt(0.23, waist), pt(0.2, top), pt(0.04, top)], shade(coat, 0.8))
    if apron is not None:
        p.polygon(
            [
                pt(-0.2, max(waist - 0.62, 0.1)),
                pt(0.14, max(waist - 0.62, 0.1)),
                pt(0.12, top - 0.14),
                pt(-0.18, top - 0.14),
            ],
            apron,
        )
    if basket:
        hand = pt(0.3, waist + 0.08)
        p.polygon(
            [
                (hand[0] - 0.16 * m, hand[1] - 0.12 * m),
                (hand[0] + 0.2 * m, hand[1] - 0.12 * m),
                (hand[0] + 0.15 * m, hand[1] + 0.12 * m),
                (hand[0] - 0.12 * m, hand[1] + 0.12 * m),
            ],
            (176, 136, 80),
        )
        p.blob(
            hand[0] - 0.14 * m,
            hand[1] - 0.26 * m,
            hand[0] + 0.16 * m,
            hand[1] - 0.06 * m,
            BAKE_CRUST,
        )
        _bar(p, pt(0.16, top - 0.1), hand, 0.11 * m, shade(coat, 0.85))
    h0 = top + 0.02
    _oval(p, pt(-0.12, h0 + 0.27), pt(0.12, h0), BAKE_SKIN)
    if head == "baker":
        p.polygon(
            [pt(-0.14, h0 + 0.2), pt(0.14, h0 + 0.2), pt(0.18, h0 + 0.5), pt(-0.18, h0 + 0.5)],
            BAKE_WHITE,
        )
        _oval(p, pt(-0.2, h0 + 0.6), pt(0.2, h0 + 0.42), BAKE_WHITE)
    elif head == "cap":
        _oval(p, pt(-0.15, h0 + 0.36), pt(0.15, h0 + 0.2), hat)
    elif head == "bonnet":
        _oval(p, pt(-0.17, h0 + 0.36), pt(0.15, h0 + 0.12), hat)
    elif head == "top":
        p.polygon(
            [pt(-0.19, h0 + 0.2), pt(0.19, h0 + 0.2), pt(0.19, h0 + 0.25), pt(-0.19, h0 + 0.25)],
            hat,
        )
        p.polygon(
            [pt(-0.12, h0 + 0.24), pt(0.12, h0 + 0.24), pt(0.13, h0 + 0.55), pt(-0.11, h0 + 0.55)],
            hat,
        )
    else:
        _oval(p, pt(-0.13, h0 + 0.3), pt(0.13, h0 + 0.17), (96, 66, 44))


def _baker_with_peel(
    p: Painter, f: Frame, u: float, v: float, into: tuple[float, float, float]
) -> None:
    """The baker all in white with a tall white cap, holding a long wooden peel out to `into`
    with a loaf on its blade."""
    _figure(
        p, f, u, v, BAKE_WHITE, legs=(214, 212, 206), head="baker", apron=(236, 234, 228), facing=1
    )
    hand = f.at(u + 0.15, v - 0.05, 1.15)
    blade = f.at(*into)
    _bar(p, (hand[0] - 0.4 * M, hand[1] + 0.12 * M), blade, 0.07 * M, (170, 128, 80))
    p.blob(
        blade[0] - 0.3 * M,
        blade[1] - 0.12 * M,
        blade[0] + 0.3 * M,
        blade[1] + 0.12 * M,
        (190, 150, 98),
    )
    _loaf(p, blade[0], blade[1] - 0.02 * M, 0.42, BAKE_CRUST)
    _bar(p, f.at(u, v - 0.1, 1.35), hand, 0.1 * M, shade(BAKE_WHITE, 0.82))


def _bread_basket(p: Painter, f: Frame, u: float, v: float) -> None:
    """A wicker basket of long loaves standing on end at (u, v)."""
    x, y = f.at(u, v)
    wicker = (186, 146, 88)
    for k, dx in enumerate((-0.16, 0.0, 0.14)):
        _bar(
            p,
            (x + dx * M, y - 0.4 * M),
            (x + (dx + 0.05) * M, y - 1.05 * M),
            0.16 * M,
            shade(BAKE_CRUST, 1.0 + 0.08 * k),
        )
    p.polygon(
        [
            (x - 0.3 * M, y - 0.5 * M),
            (x + 0.3 * M, y - 0.5 * M),
            (x + 0.24 * M, y),
            (x - 0.24 * M, y),
        ],
        wicker,
    )
    for dy in (0.15, 0.3, 0.42):
        _bar(
            p, (x - 0.27 * M, y - dy * M), (x + 0.27 * M, y - dy * M), 0.03 * M, shade(wicker, 0.7)
        )


def _dormer(
    p: Painter,
    f: Frame,
    roof: Slope,
    u0: float,
    u1: float,
    v: float,
    high: float,
    rise: float,
    wall: RGB,
    tiles: RGB,
    rng: random.Random,
) -> None:
    """A gabled dormer standing on a front plane of roof from `u0` to `u1`, its face at `v` with
    a window in it, its eaves `high` up and its little ridge `rise` over them running back into
    the roof, tiled cheeks and bargeboards."""
    _, ov, oz = roof.origin
    k = roof.pitch

    def meet(z: float) -> float:
        return ov + (z - oz) / k

    foot = oz + (v - ov) * k
    top, mid = high + rise, (u0 + u1) / 2
    back_eave, back_top = meet(high), meet(top)
    _face(p, f, [(u1, v, foot), (u1, v, high), (u1, back_eave, high)], wall)
    front = Face(f, u0, v, True)
    _face(p, f, [(u0, v, foot), (u1, v, foot), (u1, v, high), (mid, v, top), (u0, v, high)], wall)
    _casement(
        p,
        front,
        mid - u0,
        foot + 0.2,
        high - 0.1,
        (u1 - u0) * 0.55,
        wall,
        BAKE_CREAM,
        bars="cross",
        rng=rng,
    )
    _rod(p, front, (0.05, high - 0.05), (mid - u0, top - 0.1), 0.12, OAK)
    _rod(p, front, (u1 - u0 - 0.05, high - 0.05), (mid - u0, top - 0.1), 0.12, OAK)
    o = 0.3
    for edge in (u0 - o, u1 + o):
        plane = [
            (edge, v - 0.25, high - 0.12),
            (mid, v - 0.25, top),
            (mid, back_top, top),
            (edge, meet(high - 0.12), high - 0.12),
        ]
        _face(p, f, plane, tiles, 0.6)
        for t in np.linspace(0.2, 0.8, 4):
            q0 = (edge + (mid - edge) * t, v - 0.25, high - 0.12 + (top - high + 0.12) * t)
            q1 = (q0[0], meet(q0[2]), q0[2])
            _rod3(p, f, q0, q1, 0.04, shade(tiles, 0.62))
    _rod3(p, f, (mid, v - 0.25, top), (mid, back_top, top), 0.12, shade(tiles, 1.2))
    for edge in (u0 - o, u1 + o):
        _rod3(
            p,
            f,
            (edge, v - 0.27, high - 0.14),
            (mid, v - 0.27, top + 0.02),
            0.14,
            shade(BAKE_SHOPFRONT, 0.9),
        )


def _lichen(p: Painter, f: Frame, slope: Slope, rng: random.Random, count: int) -> None:
    """Soft yellow and grey patches of lichen and moss scattered over a plane of roof."""
    deep = max(b for _, b in slope.top)
    blobs = []
    for _ in range(count):
        x, y = f.spot(
            slope.spot(rng.uniform(0.5, slope.length - 0.5), rng.uniform(0.3, deep - 0.6))
        )
        r = rng.uniform(0.25, 0.6) * M
        blobs.append((x - r, y - r * 0.5, x + r, y + r * 0.5))
    p.soft(blobs[: count // 2], (150, 150, 96), 0.3, 0.2)
    p.soft(blobs[count // 2 :], (120, 92, 70), 0.25, 0.2)


def _hollyhocks(p: Painter, face: Face, spots: tuple[float, ...], rng: random.Random) -> None:
    """Tall hollyhocks against a wall, one at each of `spots` along it: broad leaves at their
    feet and pink, crimson and white flowers up their stems."""
    for s in spots:
        tall = rng.uniform(1.6, 2.2)
        flower = rng.choice(((236, 120, 160), (196, 40, 72), (246, 236, 230), (240, 150, 180)))
        foot, head = face.at(s, 0, 0.3), face.at(s, tall, 0.3)
        _bar(p, foot, head, 0.06 * M, (70, 112, 52))
        for k in range(3):
            x, y = face.at(s + rng.uniform(-0.2, 0.2), 0.15 + 0.15 * k, 0.35)
            p.blob(
                x - 0.22 * M,
                y - 0.14 * M,
                x + 0.22 * M,
                y + 0.12 * M,
                shade((66, 108, 50), rng.uniform(0.85, 1.15)),
            )
        z = tall * 0.45
        while z < tall:
            x, y = face.at(s, z, 0.32)
            r = (0.13 if z < tall - 0.3 else 0.09) * M
            p.blob(x - r, y - r, x + r, y + r, shade(flower, rng.uniform(0.85, 1.1)))
            z += 0.17


def bakery() -> Sprite:
    """A village bakery 15 by 10 m: the baker's house of warm brick below and oak framing and
    honey plaster above under a steep roof of red plain tiles with a dormer, its bow-fronted shop
    window heaped with loaves and pretzels, a striped awning over its door and second window and
    a gilt pretzel hung at its corner; against its gable a domed brick oven glowing at its mouth
    with the baker in white at it with his peel, oven wood stacked by the wall, and a hand cart
    of flour sacks by the shop."""
    rng = random.Random(1849)
    p = Painter(46, 46, (21, 29))
    f = _frame(6.8, 3.4)
    house = (0.0, 10.2, 0.0, 7.6)
    u0, u1, v0, v1 = house
    long, deep = u1 - u0, v1 - v0
    eave, rise = 5.8, 5.2
    lay_ground(
        p,
        f,
        [(-0.2, -0.2), (10.4, -0.2), (10.6, -1.1), (9.0, -1.9), (1.8, -1.9), (0.0, -1.1)],
        "setts",
        fray=0.5,
        seed=3,
    )
    lay_ground(
        p,
        f,
        [(10.2, 0.2), (14.6, 0.4), (15.0, 3.2), (13.6, 6.0), (10.2, 6.6)],
        "earth",
        fray=0.7,
        seed=5,
    )
    _cast(p, f, house, 3.2)
    lit, side = _hall(p, f, house, 0, eave, BAKE_PLASTER, None)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 3.0, BAKE_BRICK)
        _brickwork(p, Wall(face, width, 3.0), 0.0, 3.0, BAKE_BRICK, rng)
        _pane(p, face, 0, width, 0, 0.35, shade(BAKE_BRICK, 0.8))
        _timbers(p, Wall(face, width, eave), 3.0, eave, (2.2, 5.1, 8.2) if face.lit else (2.0, 5.6))
    for s, flower in ((2.2, BAKE_GERANIUM), (5.1, (240, 236, 228)), (8.2, BAKE_GERANIUM)):
        _casement(
            p,
            lit,
            s,
            3.75,
            5.15,
            0.95,
            BAKE_PLASTER,
            BAKE_CREAM,
            bars="cross",
            flowers=flower,
            rng=rng,
        )
    for s in (2.0, 5.6):
        _casement(
            p,
            side,
            s,
            3.75,
            5.15,
            0.95,
            BAKE_PLASTER,
            BAKE_CREAM,
            bars="cross",
            flowers=BAKE_GERANIUM if s < 3 else None,
            rng=rng,
        )
    _door(p, side, 5.9, 1.0, 0.0, 2.2, BAKE_BRICK, (70, 100, 72), BAKE_CREAM, planks=True)
    _shadow(p, lit, 0, long, eave - 0.5, eave, 0.25)
    _shadow(p, side, 0, deep, eave - 0.5, eave, 0.25)
    _bow_window(p, f, lit, 2.4, 3.2, 0.8, rng)
    _door(p, lit, 4.9, 1.1, 0.25, 2.25, BAKE_BRICK, BAKE_SHOPFRONT, BAKE_CREAM, glazed=True)
    _steps(p, f, lit, 4.2, 5.6, 0.25, 0.6)
    _shop_window(p, lit, 6.0, 8.4, rng)
    _awning(p, f, lit, 4.15, 8.7, 3.0, 1.25, 0.55)
    _hollyhocks(p, lit, (9.0, 9.4), rng)

    def gable(wall: Wall) -> None:
        _gable_timbers(p, wall)
        _casement(
            p,
            wall.face,
            wall.width / 2,
            eave + 0.7,
            eave + 1.9,
            0.8,
            BAKE_PLASTER,
            BAKE_CREAM,
            bars="cross",
            rng=rng,
        )

    roof = _ridge_roof(p, f, house, eave, rise, BAKE_TILES, BAKE_PLASTER, rng, gable=gable)
    _lichen(p, f, roof.planes[0], rng, 10)
    _dormer(p, f, roof.planes[0], 4.2, 6.0, 0.3, eave + 1.5, 0.9, BAKE_PLASTER, BAKE_TILES, rng)
    _stack(p, f, roof, (7.4, 8.2, 3.4, 4.2), eave + rise + 1.2, BAKE_BRICK, pots=1)
    sx, sy = f.at(7.8, 3.8, eave + rise + 1.7)
    _flue_smoke(p, sx, sy, 0.55)
    flue = _dome_oven(p, f, 11.85, 4.5, rng)
    _flue_smoke(p, flue[0], flue[1] - 0.2 * M, 0.5)
    _logs(p, f, u1, 0.5, 2.6, 1.5, rng)
    _gilt_pretzel(p, lit, 9.8, 4.5, 1.9, 2.5)
    _bread_basket(p, f, 3.8, -0.6)
    _baker_with_peel(p, f, 14.4, 3.7, (13.2, 4.3, 1.2))
    _figure(
        p,
        f,
        5.6,
        -1.4,
        (110, 64, 70),
        head="bonnet",
        hat=(232, 226, 210),
        skirt=True,
        apron=(232, 228, 216),
        basket=True,
        facing=-1,
    )
    _figure(p, f, 6.4, -1.7, (70, 96, 140), head="cap", hat=(60, 56, 52), tall=1.2)
    _handcart(p, f, 9.2, -1.3, 5, rng)
    return p.sprite()


BAKE_BUFF: RGB = (222, 186, 128)
BAKE_DRESSING: RGB = (170, 78, 54)
BAKE_SLATE: RGB = (92, 98, 112)
BAKE_VAN: RGB = (118, 40, 38)
BAKE_GREEN: RGB = (54, 86, 62)
BAKE_BAY: RGB = (122, 78, 46)
BAKE_GLOW: RGB = (255, 206, 120)

type Spot3 = tuple[float, float, float]


def _arch_head(p: Painter, face: Face, s: float, wide: float, z: float, colour: RGB) -> None:
    """A segmental arch of brick over an opening `wide` across centred `s` along a wall, its
    springing `z` up: a band of voussoirs, every other one a touch darker."""
    turns = np.linspace(0.25, math.pi - 0.25, 9)
    half = wide / 2 + 0.12

    def at(t: float, out: float) -> Point:
        return face.at(
            s - half * math.cos(t) / math.cos(0.25), z + out + 0.3 * (math.sin(t) - math.sin(0.25))
        )

    for k, (t0, t1) in enumerate(pairwise(turns)):
        p.polygon(
            [at(t0, 0), at(t1, 0), at(t1, 0.28), at(t0, 0.28)],
            face.tone(colour, 1.0 if k % 2 else 0.88),
        )


def _sash_row(
    p: Painter,
    face: Face,
    axes: tuple[float, ...],
    z0: float,
    z1: float,
    wide: float,
    wall: RGB,
    rng: random.Random,
) -> None:
    """A row of tall sash windows centred at `axes`, each under a brick arch."""
    for s in axes:
        _casement(p, face, s, z0, z1, wide, wall, BAKE_CREAM, bars="sash", rng=rng)
        _arch_head(p, face, s, wide, z1, BAKE_DRESSING)


def _bands(p: Painter, face: Face, width: float, levels: tuple[float, ...]) -> None:
    """String courses of red brick across a wall at each of `levels`."""
    for z in levels:
        _pane(p, face, 0, width, z - 0.15, z + 0.15, BAKE_DRESSING)
        _rod(p, face, (0, z + 0.15), (width, z + 0.15), 0.04, shade(BAKE_DRESSING, 1.25))


def _plate_front(
    p: Painter,
    f: Frame,
    face: Face,
    s0: float,
    s1: float,
    doors: tuple[float, ...],
    rng: random.Random,
) -> None:
    """A town shop front from `s0` to `s1` along a wall: brown pilasters and stall risers, plate
    glass windows full of loaves, pretzels and cakes on shelves, glazed doors at `doors`, and a
    deep fascia lined in gilt with a cornice over it."""
    _pane(p, face, s0 - 0.25, s1 + 0.25, 0, 3.6, BAKE_SHOPFRONT)
    bays = [s0]
    for d in doors:
        bays += [d - 0.65, d + 0.65]
    bays.append(s1)
    for a, b in zip(bays[::2], bays[1::2], strict=True):
        if b - a < 0.8:
            continue
        _pane(p, face, a + 0.15, b - 0.15, 0.2, 0.75, BAKE_SHOPFRONT, k=1.3)
        _pane(p, face, a + 0.1, b - 0.1, 0.85, 2.85, BAKE_DISPLAY)
        for z in (1.05, 1.62, 2.2):
            _rod(p, face, (a + 0.1, z), (b - 0.1, z), 0.05, shade(BAKE_WOOD, 0.7))
            s = a + 0.35
            while s < b - 0.3:
                x, y = face.at(s, z + 0.02)
                pick = rng.random()
                if pick < 0.25:
                    _pretzel(p, x, y - 0.18 * M, 0.36, BAKE_DARK_CRUST, 0.2)
                elif pick < 0.35 and z < 2:
                    p.blob(x - 0.2 * M, y - 0.32 * M, x + 0.2 * M, y, (244, 236, 222))
                    p.blob(x - 0.2 * M, y - 0.38 * M, x + 0.2 * M, y - 0.22 * M, (232, 150, 160))
                else:
                    _loaf(p, x, y, 0.42, rng.choice((BAKE_CRUST, BAKE_PALE_CRUST, BAKE_DARK_CRUST)))
                s += 0.46
        a_ = face.at
        p.glaze([a_(a + 0.3, 2.75), a_(a + 1.0, 2.75), a_(a + 0.3, 1.5)], (255, 255, 255), 0.16)
        _rod(p, face, (a + 0.1, 0.85), (b - 0.1, 0.85), 0.08, BAKE_CREAM)
    for d in doors:
        _door(
            p,
            face,
            d,
            1.1,
            0.0,
            2.7,
            BAKE_SHOPFRONT,
            shade(BAKE_SHOPFRONT, 1.2),
            BAKE_CREAM,
            glazed=True,
        )
    for s in bays:
        _pane(p, face, s - 0.12, s + 0.12, 0, 3.0, shade(BAKE_SHOPFRONT, 0.85))
    _pane(p, face, s0 - 0.25, s1 + 0.25, 2.95, 3.6, shade(BAKE_SHOPFRONT, 0.9))
    _rod(p, face, (s0 - 0.1, 3.05), (s1 + 0.1, 3.05), 0.05, BAKE_GILT)
    _rod(p, face, (s0 - 0.1, 3.5), (s1 + 0.1, 3.5), 0.05, BAKE_GILT)
    _ledge(p, face, s0 - 0.35, s1 + 0.35, 3.75, 0.25, 0.15, shade(BAKE_SHOPFRONT, 0.95))


def _jib(
    p: Painter,
    f: Frame,
    face: Face,
    s: float,
    z: float,
    reach: float,
    load: float,
    rng: random.Random,
) -> None:
    """A timber jib out of a loft door `reach` from a lit wall at `s` along it and `z` up, a
    pulley at its end, its rope running down to a sack of flour hoisted to `load` metres up."""
    root, tip = face.at(s, z, 0.0), face.at(s, z, reach)
    _bar(p, face.at(s, z - 1.1, 0.0), face.at(s, z - 0.05, reach * 0.75), 0.12 * M, OAK)
    _bar(p, root, tip, 0.2 * M, OAK)
    x, y = face.at(s, z - 0.25, reach - 0.1)
    p.ellipse(x - 0.2 * M, y - 0.2 * M, x + 0.2 * M, y + 0.2 * M, (60, 58, 60))
    _bar(p, (x, y), face.at(s, load + 0.75, reach - 0.1), 0.04 * M, (196, 176, 130))
    _bar(p, face.at(s, z - 0.05, 0.1), face.at(s, z - 3.5, 0.1), 0.04 * M, (196, 176, 130))
    sx, sy = face.at(s, load, reach - 0.1)
    p.blob(sx - 0.5 * M, sy - 1.0 * M, sx + 0.5 * M, sy + 0.05 * M, shade(BAKE_SACK, 0.78))
    p.blob(sx - 0.46 * M, sy - 1.04 * M, sx + 0.4 * M, sy - 0.06 * M, BAKE_SACK)
    p.blob(sx - 0.36 * M, sy - 0.96 * M, sx + 0.02 * M, sy - 0.5 * M, shade(BAKE_SACK, 1.06))
    _bar(p, (sx - 0.46 * M, sy - 0.52 * M), (sx + 0.4 * M, sy - 0.52 * M), 0.1 * M, (84, 112, 168))


def _lucam(
    p: Painter,
    f: Frame,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    out: float,
    rng: random.Random,
) -> tuple[float, float]:
    """A boarded hoist house jutting `out` from a lit wall from `s0` to `s1` along it and `z0` up
    to its eaves `z1`, under a little gable whose ridge runs out from the roof: its loft door
    open, a miller in it; returns where along the wall and how high its jib hangs."""
    u0, v_out = face.ground(s0, out)
    u1, _ = face.ground(s1, out)
    v_wall = face.v
    boards = (176, 150, 110)
    lit_, side_ = _hall(p, f, (u0, u1, v_out, v_wall), z0, z1, boards, None)
    long = u1 - u0
    for fc, width in ((lit_, long), (side_, v_wall - v_out)):
        s = 0.2
        while s < width:
            _rod(p, fc, (s, z0 + 0.05), (s, z1 - 0.05), 0.03, shade(boards, 0.75))
            s += 0.25
    _pane(p, lit_, -0.05, long + 0.05, z0 - 0.15, z0 + 0.05, shade(boards, 0.7))
    mid = long / 2
    _pane(p, lit_, mid - 0.55, mid + 0.55, z0 + 0.15, z1 - 0.2, (30, 26, 24))
    _pane(p, lit_, mid - 0.95, mid - 0.55, z0 + 0.15, z1 - 0.2, BAKE_GREEN)
    _figure(
        p,
        f,
        u0 + mid + 0.1,
        v_out + 0.45,
        BAKE_WHITE,
        legs=(200, 198, 190),
        head="cap",
        hat=(226, 222, 210),
        tall=1.6,
        z=z0 + 0.15,
    )
    rise = 1.0
    top = z1 + rise
    a = f.at
    p.polygon([a(u0, v_out, z1), a(u1, v_out, z1), a((u0 + u1) / 2, v_out, top)], lit_.tone(boards))
    for edge in (u0 - 0.2, u1 + 0.2):
        _face(
            p,
            f,
            [
                (edge, v_out - 0.25, z1 - 0.1),
                ((u0 + u1) / 2, v_out - 0.25, top),
                ((u0 + u1) / 2, v_wall + 0.6, top),
                (edge, v_wall + 0.6, z1 - 0.1),
            ],
            BAKE_TILES,
            0.6,
        )
    _rod3(
        p,
        f,
        ((u0 + u1) / 2, v_out - 0.25, top),
        ((u0 + u1) / 2, v_wall + 0.6, top),
        0.12,
        shade(BAKE_TILES, 1.2),
    )
    return s0 + mid, z1 - 0.35


def _oven_chimney(
    p: Painter, f: Frame, u: float, v: float, foot: float, top: float, rng: random.Random
) -> Point:
    """A tall square oven chimney of red brick from `foot` up to `top` at (u, v): courses, a band
    of buff brick near its head, a corbelled cap black with soot; returns its mouth."""
    half = 0.55
    lit, side = _hall(
        p, f, (u - half, u + half, v - half, v + half), foot, top - 0.6, BAKE_DRESSING, None
    )
    for face in (lit, side):
        z = foot + 0.3
        while z < top - 0.7:
            _rod(p, face, (0, z), (2 * half, z), 0.03, shade(BAKE_DRESSING, 0.82))
            z += 0.32
        _pane(p, face, 0, 2 * half, top - 1.9, top - 1.5, BAKE_BUFF)
    _hall(
        p,
        f,
        (u - half - 0.12, u + half + 0.12, v - half - 0.12, v + half + 0.12),
        top - 0.6,
        top - 0.3,
        shade(BAKE_DRESSING, 0.92),
        None,
    )
    _hall(
        p,
        f,
        (u - half - 0.05, u + half + 0.05, v - half - 0.05, v + half + 0.05),
        top - 0.3,
        top,
        BAKE_SOOT,
        (30, 26, 26),
    )
    return f.at(u, v, top + 0.1)


def _lantern_vent(
    p: Painter, f: Frame, u0: float, u1: float, v: float, z: float, rng: random.Random
) -> None:
    """A louvred vent along a ridge from `u0` to `u1` at `v`, `z` up, letting the ovens' heat out:
    slatted sides under a little gable roof of slates."""
    lit, _ = _hall(p, f, (u0, u1, v - 0.6, v + 0.6), z, z + 0.8, (196, 190, 176), None)
    s = 0.2
    while s < u1 - u0:
        _rod(p, lit, (s - 0.1, z + 0.1), (s + 0.1, z + 0.7), 0.05, (140, 134, 124))
        s += 0.22
    _face(
        p,
        f,
        [
            (u0 - 0.15, v - 0.8, z + 0.8),
            (u1 + 0.15, v - 0.8, z + 0.8),
            (u1 + 0.15, v, z + 1.25),
            (u0 - 0.15, v, z + 1.25),
        ],
        BAKE_SLATE,
        0.6,
    )
    _face(
        p,
        f,
        [(u1 + 0.15, v - 0.8, z + 0.8), (u1 + 0.15, v, z + 1.25), (u1 + 0.15, v + 0.8, z + 0.8)],
        BAKE_SLATE,
        0.6,
    )


def _horse(p: Painter, f: Frame, u: float, v: float, coat: RGB, *, socks: bool = False) -> None:
    """A draught horse in harness standing at (u, v) facing +u, drawn twice its size like the
    farm animals: four legs with dark hooves, a deep barrel, an arched neck under its mane, its
    head down a little, a tail, a black collar and breeching with a brass hame."""
    k = 1.25
    hoof, mane = (36, 32, 30), shade(coat, 0.55)

    def at(a: float, s: float, h: float) -> Spot3:
        return u + a * k, v - s * k, h * k

    far, near = shade(coat, 0.72), coat
    for a in (-0.55, 0.5):
        _rod3(p, f, at(a, -0.18, 0.08), at(a, -0.18, 1.0), 0.15 * k, far)
        _rod3(p, f, at(a, -0.18, 0.0), at(a, -0.18, 0.12), 0.18 * k, hoof)
    _rod3(p, f, at(-0.88, 0, 1.38), at(-1.02, 0, 0.6), 0.2 * k, mane)
    body = [
        at(0.85 * math.cos(t), 0, 1.22 + 0.36 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 20)
    ]
    p.polygon([f.at(*q) for q in body], near)
    back = [
        at(0.8 * math.cos(t), 0, 1.3 + 0.24 * math.sin(t))
        for t in np.linspace(0.3, math.pi - 0.3, 10)
    ]
    for q0, q1 in pairwise(back):
        _rod3(p, f, q0, q1, 0.1 * k, shade(near, 1.16))
    neck = [at(0.5, 0, 1.38), at(0.82, 0, 1.95), at(1.06, 0, 1.92), at(0.9, 0, 1.12)]
    p.polygon([f.at(*q) for q in neck], near)
    _rod3(p, f, at(0.52, 0.02, 1.6), at(0.86, 0.02, 2.0), 0.13 * k, mane)
    head = [
        at(0.92, 0, 1.98),
        at(1.2, 0, 1.92),
        at(1.42, 0, 1.45),
        at(1.3, 0, 1.38),
        at(1.02, 0, 1.6),
    ]
    p.polygon([f.at(*q) for q in head], near)
    _rod3(p, f, at(0.98, 0, 1.98), at(0.96, 0, 2.18), 0.07 * k, near)
    for a in (-0.6, 0.48):
        _rod3(p, f, at(a, 0.18, 0.08), at(a, 0.18, 1.02), 0.16 * k, near)
        _rod3(p, f, at(a, 0.18, 0.0), at(a, 0.18, 0.12), 0.19 * k, hoof)
        if socks:
            _rod3(p, f, at(a, 0.18, 0.12), at(a, 0.18, 0.34), 0.19 * k, (236, 230, 218))
    strap = (40, 32, 28)
    _rod3(p, f, at(0.6, 0.05, 1.05), at(0.8, 0.05, 1.82), 0.24 * k, strap)
    _rod3(p, f, at(0.66, 0.07, 1.15), at(0.84, 0.07, 1.8), 0.06 * k, BAKE_GILT)
    _rod3(p, f, at(0.7, 0.06, 1.4), at(-0.6, 0.06, 1.4), 0.07 * k, strap)
    _rod3(p, f, at(-0.1, 0.06, 1.6), at(-0.1, 0.06, 0.92), 0.12 * k, strap)


def _wheel(p: Painter, f: Frame, centre: Spot3, radius: float, paint: RGB) -> None:
    """A spoked wheel `radius` round standing in the plane along u at `centre`."""
    u, v, z = centre
    rim = [
        f.at(u + radius * math.cos(t), v, z + radius * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 17)
    ]
    p.polygon(rim, (40, 36, 34))
    inner = [
        f.at(u + radius * 0.8 * math.cos(t), v, z + radius * 0.8 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 17)
    ]
    p.polygon(inner, shade(paint, 0.55))
    for t in np.linspace(0, math.pi, 5, endpoint=False):
        _bar(
            p,
            f.at(u - radius * 0.8 * math.cos(t), v, z - radius * 0.8 * math.sin(t)),
            f.at(u + radius * 0.8 * math.cos(t), v, z + radius * 0.8 * math.sin(t)),
            0.06 * M,
            paint,
        )
    x, y = f.at(u, v, z)
    p.blob(x - 0.1 * M, y - 0.1 * M, x + 0.1 * M, y + 0.1 * M, (50, 46, 44))


def _bread_van(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    body: RGB,
    rng: random.Random,
    *,
    horse: RGB | None = BAKE_BAY,
) -> None:
    """A baker's covered van 3.4 m long standing at (u, v), its back at `u` and its front towards
    +u: a tall box body in `body` lined out in cream and gilt with a gilt loaf painted on its side,
    a curved roof with a rail, high wheels, the driver up on his box, and its horse in the shafts
    if `horse` is given."""
    long, half, floor, high = 3.4, 0.85, 0.85, 2.3
    _wheel(p, f, (u + 0.7, v + half, 0.62), 0.62, (150, 40, 34))
    _wheel(p, f, (u + long - 0.55, v + half, 0.45), 0.45, (150, 40, 34))
    lit, side = _hall(p, f, (u, u + long, v - half, v + half), floor, floor + high, body, None)
    for fc, width in ((lit, long), (side, 2 * half)):
        _pane(p, fc, 0.12, width - 0.12, floor + 0.15, floor + high - 0.15, BAKE_CREAM)
        _pane(p, fc, 0.2, width - 0.2, floor + 0.23, floor + high - 0.23, body)
        _rod(p, fc, (0.3, floor + high - 0.4), (width - 0.3, floor + high - 0.4), 0.04, BAKE_GILT)
    x, y = lit.at(long / 2, floor + high * 0.5)
    _loaf(p, x, y + 0.25 * M, 1.1, BAKE_GILT)
    arc = [(t, floor + high + 0.25 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 7)]
    for (t0, z0), (t1, z1) in pairwise(arc):
        _face(
            p,
            f,
            [
                (u - 0.05, v - half - 0.05 + 2 * (half + 0.05) * t0, z0),
                (u + long + 0.05, v - half - 0.05 + 2 * (half + 0.05) * t0, z0),
                (u + long + 0.05, v - half - 0.05 + 2 * (half + 0.05) * t1, z1),
                (u - 0.05, v - half - 0.05 + 2 * (half + 0.05) * t1, z1),
            ],
            (220, 214, 196),
            0.7,
        )
    _face(
        p,
        f,
        [(u + long + 0.05, v - half - 0.05 + 2 * (half + 0.05) * t, z) for t, z in arc]
        + [(u + long + 0.05, v + half, floor + high), (u + long + 0.05, v - half, floor + high)],
        (220, 214, 196),
        0.7,
    )
    _hall(
        p,
        f,
        (u + long, u + long + 0.6, v - half + 0.1, v + half - 0.1),
        floor + 1.0,
        floor + 1.15,
        BAKE_WOOD,
        shade(BAKE_WOOD, 1.1),
    )
    _figure(p, f, u + long + 0.25, v - 0.2, (52, 56, 70), head="top", tall=1.5)
    _wheel(p, f, (u + 0.7, v - half - 0.08, 0.62), 0.62, (150, 40, 34))
    _wheel(p, f, (u + long - 0.55, v - half - 0.08, 0.45), 0.45, (150, 40, 34))
    if horse is not None:
        for dv in (-0.45, 0.45):
            _rod3(p, f, (u + long, v + dv, 1.0), (u + long + 2.4, v + dv, 1.35), 0.07, BAKE_WOOD)
        _horse(p, f, u + long + 2.0, v, horse)


def _dray(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    sacks: int,
    rng: random.Random,
    horse: RGB = (64, 52, 44),
) -> None:
    """A miller's flat dray 3.6 m long at (u, v) facing +u, loaded with flour sacks, its horse
    in the shafts."""
    long, half, floor = 3.6, 0.9, 0.9
    for du, r in ((0.6, 0.55), (long - 0.6, 0.55)):
        _wheel(p, f, (u + du, v + half, r), r, (88, 66, 46))
    _hall(
        p,
        f,
        (u, u + long, v - half, v + half),
        floor - 0.15,
        floor,
        BAKE_WOOD,
        shade(BAKE_WOOD, 1.12),
    )
    for k in range(sacks):
        du = 0.55 + (k % 4) * 0.8
        dv = -0.4 + 0.8 * ((k // 4) % 2)
        _sack(p, f, u + du, v + dv, floor + 0.3 * (k // 8))
    for du, r in ((0.6, 0.55), (long - 0.6, 0.55)):
        _wheel(p, f, (u + du, v - half - 0.05, r), r, (88, 66, 46))
    for dv in (-0.45, 0.45):
        _rod3(p, f, (u + long, v + dv, 0.9), (u + long + 2.4, v + dv, 1.3), 0.07, BAKE_WOOD)
    _horse(p, f, u + long + 2.0, v, horse, socks=True)


def _tray_rack(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A tall rack of wooden trays of fresh loaves standing at (u, v)."""
    lit, side = _hall(
        p, f, (u - 0.35, u + 0.35, v - 0.5, v + 0.5), 0, 1.9, shade(BAKE_WOOD, 0.8), None
    )
    for z in np.linspace(0.25, 1.75, 6):
        _pane(p, lit, 0.05, 0.65, z, z + 0.08, BAKE_WOOD)
        for s in (0.2, 0.48):
            x, y = lit.at(s, z + 0.1)
            _loaf(p, x, y, 0.3, rng.choice((BAKE_CRUST, BAKE_PALE_CRUST)))
        _pane(p, side, 0.05, 0.95, z, z + 0.08, BAKE_WOOD)


def big_bakery() -> Sprite:
    """A town steam bakery 40 by 17 m: a house of three storeys in buff brick with red brick bands
    and arches under a red tiled roof, its shop front of plate glass heaped with bread under a
    long striped awning with a crowd before it and a gilt pretzel hung beside; over its gateway a
    boarded hoist house with a jib lifting a sack of flour off a miller's dray up to the loft;
    behind it the oven house under slates with a louvred vent and three tall oven chimneys
    smoking, and at its end a loading bay under a canopy where a bread van and its horse wait
    while trays of loaves are carried out."""
    rng = random.Random(1872)
    p = Painter(64, 64, (30, 42))
    f = _frame(15.0, 4.0)
    main = (0.0, 19.0, 0.0, 11.0)
    wing = (19.0, 31.0, 1.0, 10.0)
    eave, rise = 10.6, 5.0
    lay_ground(
        p,
        f,
        [
            (-0.8, -0.2),
            (19.0, -0.2),
            (31.0, 0.6),
            (36.0, 0.4),
            (40.4, 2.4),
            (40.0, 9.0),
            (34.0, 10.8),
            (31.5, 10.2),
            (31.0, 1.0),
            (24.0, -2.0),
            (22.6, -4.6),
            (8.0, -4.6),
            (-0.8, -3.0),
        ],
        "setts",
        fray=0.5,
        seed=11,
    )
    _cast(p, f, main, 5.0)
    _cast(p, f, wing, 3.0)
    lit, side = _hall(p, f, main, 0, eave, BAKE_BUFF, None)
    for face, width in ((lit, 19.0), (side, 11.0)):
        _brickwork(p, Wall(face, width, eave), 0.5, eave, BAKE_BUFF, rng)
        _bands(p, face, width, (4.0, 7.2, eave - 0.3))
        _pane(p, face, 0, width, 0, 0.5, shade(BAKE_DRESSING, 0.85))
    _plate_front(p, f, lit, 0.6, 10.6, (5.6,), rng)
    _sash_row(p, lit, (1.6, 3.6, 5.6, 7.6, 9.6, 12.2), 4.7, 6.6, 1.0, BAKE_BUFF, rng)
    _sash_row(p, lit, (1.6, 3.6, 5.6, 7.6, 9.6, 12.2), 7.9, 9.6, 1.0, BAKE_BUFF, rng)
    gate = 14.8
    _pane(p, lit, gate - 1.6, gate + 1.6, 0, 3.4, shade(BAKE_BUFF, 0.5))
    _pane(p, lit, gate - 1.4, gate + 1.4, 0, 3.2, (40, 34, 30))
    _pane(p, lit, gate - 1.4, gate + 1.4, 0, 1.2, (70, 64, 58))
    gx, gy = lit.at(gate, 0.2, 0.0)
    p.soft([(gx - 0.9 * M, gy - 1.6 * M, gx + 0.9 * M, gy - 0.2 * M)], BAKE_GLOW, 0.3, 0.4)
    for edge, swing in ((gate - 1.4, -1.0), (gate + 1.4, 1.0)):
        leaf = [
            lit.at(edge, 0.05),
            lit.at(edge, 3.0),
            lit.at(edge + swing * 0.5, 3.0, 1.1),
            lit.at(edge + swing * 0.5, 0.05, 1.1),
        ]
        p.polygon(leaf, lit.tone(BAKE_GREEN, 0.95 if swing < 0 else 0.8))
        for z in (0.6, 1.5, 2.4):
            _bar(
                p,
                lit.at(edge, z),
                lit.at(edge + swing * 0.5, z, 1.1),
                0.05 * M,
                shade(BAKE_GREEN, 0.7),
            )
    _arch_head(p, lit, gate, 2.8, 3.2, BAKE_DRESSING)
    for z0 in (4.6, 7.8):
        _door(p, lit, gate, 1.3, z0, 2.0, BAKE_BUFF, BAKE_GREEN, BAKE_CREAM, planks=True)
    _sash_row(p, lit, (17.6,), 4.7, 6.6, 1.0, BAKE_BUFF, rng)
    _sash_row(p, lit, (17.6,), 7.9, 9.6, 1.0, BAKE_BUFF, rng)
    _sash_row(p, side, (2.0, 5.5, 9.0), 7.9, 9.6, 1.0, BAKE_BUFF, rng)
    _shadow(p, lit, 0, 19.0, eave - 0.6, eave, 0.25)
    _shadow(p, side, 0, 11.0, eave - 0.6, eave, 0.25)

    def gable(wall: Wall) -> None:
        _brickwork(p, wall, eave, eave + rise, BAKE_BUFF, rng)
        x, y = wall.face.at(wall.width / 2, eave + 1.8)
        p.ellipse(x - 0.6 * M, y - 0.9 * M, x + 0.6 * M, y + 0.9 * M, BAKE_DRESSING)
        p.ellipse(x - 0.42 * M, y - 0.66 * M, x + 0.42 * M, y + 0.66 * M, WINDOW_DARK)

    roof = _ridge_roof(
        p,
        f,
        main,
        eave,
        rise,
        BAKE_TILES,
        BAKE_BUFF,
        rng,
        cover="plain",
        board=shade(BAKE_DRESSING, 0.7),
        gable=gable,
    )
    _lichen(p, f, roof.planes[0], rng, 14)
    jib_s, jib_z = _lucam(p, f, lit, gate - 1.1, gate + 1.1, eave - 1.6, eave + 0.8, 1.3, rng)
    _stack(p, f, roof, (4.0, 4.9, 5.0, 5.9), eave + rise + 1.0, BAKE_DRESSING, pots=2)
    _awning(p, f, lit, 0.4, 10.8, 3.75, 1.5, 0.6)
    _gilt_pretzel(p, lit, 11.6, 4.3, 2.0, 2.8)
    wl, ws = _hall(p, f, wing, 0, 5.0, BAKE_DRESSING, None)
    _brickwork(p, Wall(wl, 12.0, 5.0), 0.5, 5.0, BAKE_DRESSING, rng)
    _brickwork(p, Wall(ws, 9.0, 5.0), 0.5, 5.0, BAKE_DRESSING, rng)
    for s in (2.0, 5.5, 9.0):
        _pane(p, wl, s - 0.8, s + 0.8, 1.0, 3.6, shade(BAKE_DRESSING, 0.6))
        _pane(p, wl, s - 0.65, s + 0.65, 1.1, 3.5, BAKE_GLOW)
        _rod(p, wl, (s, 1.1), (s, 3.5), 0.06, (60, 52, 48))
        for z in (1.9, 2.7):
            _rod(p, wl, (s - 0.65, z), (s + 0.65, z), 0.05, (60, 52, 48))
        _arch_head(p, wl, s, 1.5, 3.55, BAKE_BUFF)
        gx, gy = wl.at(s, 0.0, 1.2)
        p.soft([(gx - 1.0 * M, gy - 0.4 * M, gx + 1.0 * M, gy + 0.4 * M)], BAKE_GLOW, 0.25, 0.4)
    _bands(p, wl, 12.0, (4.6,))
    _bands(p, ws, 9.0, (4.6,))
    dock = (31.0, 32.4, 2.0, 9.0)
    _hall(p, f, dock, 0, 1.0, shade(BAKE_DRESSING, 0.85), (150, 146, 138))
    _pane(p, ws, 2.5, 6.5, 1.0, 3.6, (40, 34, 30))
    _tray_rack(p, f, 30.7, 3.6, rng)
    _tray_rack(p, f, 30.7, 5.2, rng)

    def wing_gable(wall: Wall) -> None:
        _brickwork(p, wall, 5.0, 7.4, BAKE_DRESSING, rng)

    wing_roof = _ridge_roof(
        p,
        f,
        wing,
        5.0,
        2.4,
        BAKE_SLATE,
        BAKE_DRESSING,
        rng,
        cover="slate",
        board=(70, 66, 64),
        gable=wing_gable,
    )
    _lantern_vent(p, f, 20.5, 29.5, 5.5, 7.2, rng)
    mouths = [
        _oven_chimney(
            p,
            f,
            u,
            5.5 + (0.0 if k != 1 else 2.2),
            wing_roof.height(u, 5.5 + (0.0 if k != 1 else 2.2)) - 0.3,
            17.0 - 0.5 * k,
            rng,
        )
        for k, u in enumerate((21.0, 25.0, 29.0))
    ]
    for x, y in mouths:
        _flue_smoke(p, x, y, 0.75, (196, 194, 196))
    a = f.at
    canopy = [(31.0, 1.2, 4.4), (31.0, 9.8, 4.4), (34.2, 9.8, 3.8), (34.2, 1.2, 3.8)]
    for cu, cv in ((34.0, 1.4), (34.0, 9.6)):
        _rod3(p, f, (cu, cv, 0), (cu, cv, 3.8), 0.14, (60, 66, 62))
    _bread_van(p, f, 32.6, 6.4, BAKE_VAN, rng)
    _figure(p, f, 32.2, 3.0, BAKE_WHITE, legs=(200, 198, 190), head="baker", apron=(236, 234, 228))
    x, y = f.at(32.4, 2.6, 1.55)
    p.polygon(
        [
            (x - 0.4 * M, y - 0.1 * M),
            (x + 0.5 * M, y + 0.2 * M),
            (x + 0.5 * M, y + 0.3 * M),
            (x - 0.4 * M, y),
        ],
        BAKE_WOOD,
    )
    _loaf(p, x, y, 0.35, BAKE_CRUST)
    p.polygon([a(*q) for q in canopy], (120, 128, 120), (70, 76, 70))
    for k in range(1, 9):
        t = 1.2 + 8.6 * k / 9
        _bar(p, a(31.0, t, 4.4), a(34.2, t, 3.8), 0.05 * M, (96, 104, 96))
    _face(
        p,
        f,
        [(34.2, 1.2, 3.8), (34.2, 9.8, 3.8), (34.2, 9.8, 3.55), (34.2, 1.2, 3.55)],
        (150, 158, 150),
    )
    _dray(p, f, 12.6, -3.2, 7, rng)
    _jib(p, f, lit, jib_s, jib_z, 1.9, 5.4, rng)
    crowd = (
        ((1.6, -2.2), (126, 70, 82), "bonnet", True),
        ((2.6, -1.4), (52, 56, 70), "top", False),
        ((3.8, -2.6), (92, 110, 150), "bonnet", True),
        ((5.0, -1.7), (150, 120, 84), "cap", False),
        ((6.3, -2.4), (140, 60, 56), "bonnet", True),
        ((7.4, -1.5), (64, 84, 66), "bonnet", True),
        ((8.6, -2.3), (46, 44, 52), "top", False),
        ((9.8, -1.6), (196, 160, 110), "bonnet", True),
    )
    for (cu, cv), coat, head, skirt in sorted(crowd, key=lambda c: c[0][0] - c[0][1]):
        _figure(
            p,
            f,
            cu,
            cv,
            coat,
            head=head,
            hat=(236, 230, 214) if head == "bonnet" else (40, 36, 36),
            skirt=skirt,
            apron=(232, 228, 216) if skirt and rng.random() < 0.5 else None,
            basket=skirt and rng.random() < 0.6,
            facing=-1 if rng.random() < 0.5 else 1,
        )
    _figure(p, f, 4.4, -3.4, (120, 120, 160), head="cap", hat=(60, 56, 52), tall=1.15)
    return p.sprite()


WINDOW_DARK: RGB = (54, 62, 80)


BAKE_CONCRETE: RGB = (218, 212, 198)
BAKE_RAIL: RGB = (120, 118, 116)
BAKE_SLEEPER: RGB = (88, 68, 50)
BAKE_WAGON: RGB = (126, 64, 48)
BAKE_STEAM: RGB = (244, 244, 244)


def _steam(p: Painter, x: float, y: float, size: float) -> None:
    """A billow of white steam rising from (x, y) on the screen and leaning right as it spreads."""
    blobs = []
    for k in range(4):
        r = size * (0.7 + 0.45 * k)
        dx, dy = 0.5 * k * k * size, -1.3 * k * size
        blobs.append((x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r * 0.8) * M))
    p.soft(blobs[:2], BAKE_STEAM, 0.95, 0.15)
    p.soft(blobs[2:], BAKE_STEAM, 0.75, 0.35)


def _silos(
    p: Painter,
    f: Frame,
    spots: list[tuple[float, float]],
    r: float,
    tall: float,
    rng: random.Random,
) -> None:
    """Concrete flour silos `r` round and `tall` high, one on each of `spots`, under shallow
    cones, stained a little by the weather down their sides, drawn back to front."""
    for u, v in sorted(spots, key=lambda q: q[0] - q[1]):
        _cylinder(p, f, (u, v, 0.0), (u, v, tall), r, BAKE_CONCRETE, steps=24, gloss=0.06)
        for z in np.linspace(2.5, tall - 1.0, 6):
            ring = [
                (u + r * math.cos(t), v + r * math.sin(t), z)
                for t in np.linspace(math.radians(-150), math.radians(60), 14)
            ]
            for q0, q1 in pairwise(ring):
                _rod3(p, f, q0, q1, 0.05, shade(BAKE_CONCRETE, 0.84))
        x, y = f.at(u + r * 0.6, v - r * 0.6, tall * 0.5)
        p.soft(
            [(x - 0.4 * M, y - tall * 0.4 * M, x + 0.5 * M, y + tall * 0.45 * M)],
            (150, 140, 124),
            0.18,
            0.5,
        )
        _cylinder(
            p, f, (u, v, tall), (u, v, tall + 1.4), r, shade(BAKE_CONCRETE, 0.95), r1=0.5, steps=24
        )


def _headhouse(
    p: Painter, f: Frame, ground: Ground, z0: float, z1: float, rng: random.Random
) -> None:
    """The boarded elevator house on top of the silos, a row of small windows along it, under a
    pitched roof of slates."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, z0, z1, (196, 186, 164), None)
    for fc, width in ((lit, u1 - u0), (side, v1 - v0)):
        s = 0.25
        while s < width:
            _rod(p, fc, (s, z0 + 0.1), (s, z1 - 0.1), 0.03, (150, 140, 120))
            s += 0.3
        for k in range(int(width // 2.2)):
            c = 1.1 + 2.2 * k
            _casement(
                p,
                fc,
                c,
                z0 + 1.0,
                z0 + 2.0,
                0.8,
                (196, 186, 164),
                BAKE_CREAM,
                bars="cross",
                sill=None,
                rng=rng,
            )
    _ridge_roof(
        p,
        f,
        ground,
        z1,
        1.6,
        BAKE_SLATE,
        (196, 186, 164),
        rng,
        cover="slate",
        overhang=0.3,
        verge=0.25,
        board=(70, 66, 64),
    )


def _siding(p: Painter, f: Frame, u: float, v0: float, v1: float) -> None:
    """A short siding along v at `u` from `v0` to a buffer stop at `v1`: sleepers in cinders and
    two rails."""
    lay_ground(
        p,
        f,
        [(u - 1.6, v0), (u + 1.6, v0), (u + 1.6, v1 + 0.6), (u - 1.6, v1 + 0.6)],
        "cinders",
        fray=0.4,
        seed=21,
    )
    v = v0 + 0.3
    while v < v1:
        _rod3(p, f, (u - 1.25, v, 0.05), (u + 1.25, v, 0.05), 0.22, BAKE_SLEEPER)
        v += 0.65
    for du in (-0.72, 0.72):
        _rod3(p, f, (u + du, v0, 0.16), (u + du, v1, 0.16), 0.09, BAKE_RAIL)
        _rod3(p, f, (u + du - 0.03, v0, 0.19), (u + du - 0.03, v1, 0.19), 0.04, (200, 200, 198))
    _hall(p, f, (u - 1.2, u + 1.2, v1, v1 + 0.5), 0, 0.9, BAKE_SLEEPER, shade(BAKE_SLEEPER, 1.1))
    for du in (-0.72, 0.72):
        x, y = f.at(u + du, v1 - 0.05, 0.6)
        p.ellipse(x - 0.16 * M, y - 0.16 * M, x + 0.16 * M, y + 0.16 * M, (196, 60, 48))


def _flour_wagon(p: Painter, f: Frame, u: float, v0: float, v1: float, rng: random.Random) -> None:
    """A covered goods wagon for flour on the siding at `u` from `v0` to `v1`: planked sides in
    red oxide with white flour dust about its doors, an arched grey roof, two axles of spoked
    wheels, buffers and a sliding door rolled back on a stack of sacks."""
    half, floor, high = 1.35, 1.1, 2.5
    lit, side = _hall(p, f, (u - half, u + half, v0, v1), floor, floor + high, BAKE_WAGON, None)
    long = v1 - v0
    for fc, width in ((lit, 2 * half), (side, long)):
        s = 0.25
        while s < width:
            _rod(p, fc, (s, floor + 0.1), (s, floor + high - 0.1), 0.03, shade(BAKE_WAGON, 0.75))
            s += 0.3
        _rod(
            p,
            fc,
            (0.05, floor + 0.1),
            (width - 0.05, floor + high - 0.1),
            0.08,
            shade(BAKE_WAGON, 0.7),
        )
    mid = long / 2
    _pane(p, side, mid - 0.9, mid + 0.9, floor + 0.1, floor + high - 0.2, (40, 32, 28))
    _pane(p, side, mid + 0.9, mid + 2.6, floor + 0.05, floor + high - 0.1, shade(BAKE_WAGON, 1.08))
    for k in range(3):
        x, y = side.at(mid - 0.5 + 0.5 * k, floor + 0.35)
        _sack(p, f, u + half, v0 + mid - 0.45 + 0.45 * k, floor + 0.05)
    x, y = side.at(mid, floor + 1.0)
    p.soft([(x - 1.2 * M, y - 1.2 * M, x + 1.2 * M, y + 1.4 * M)], BAKE_FLOUR, 0.35, 0.4)
    arc = [(t, floor + high + 0.35 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 7)]
    for (t0, z0), (t1, z1) in pairwise(arc):
        _face(
            p,
            f,
            [
                (u - half - 0.08 + 2 * (half + 0.08) * t0, v0 - 0.08, z0),
                (u - half - 0.08 + 2 * (half + 0.08) * t0, v1 + 0.08, z0),
                (u - half - 0.08 + 2 * (half + 0.08) * t1, v1 + 0.08, z1),
                (u - half - 0.08 + 2 * (half + 0.08) * t1, v0 - 0.08, z1),
            ],
            (150, 150, 152),
            0.7,
        )
    _hall(
        p, f, (u - half + 0.2, u + half - 0.2, v0 + 0.2, v1 - 0.2), 0.75, floor, (40, 36, 34), None
    )
    for dv in (1.4, long - 1.4):
        for du in (half - 0.25,):
            cu, cv = u + du, v0 + dv
            rim = [
                f.at(cu, cv + 0.5 * math.cos(t), 0.5 + 0.5 * math.sin(t))
                for t in np.linspace(0, 2 * math.pi, 15)
            ]
            p.polygon(rim, (46, 42, 40))
            inner = [
                f.at(cu, cv + 0.38 * math.cos(t), 0.5 + 0.38 * math.sin(t))
                for t in np.linspace(0, 2 * math.pi, 15)
            ]
            p.polygon(inner, (84, 80, 78))
    for du in (-0.7, 0.7):
        _rod3(p, f, (u + du, v0, floor + 0.4), (u + du, v0 - 0.45, floor + 0.4), 0.16, (50, 48, 48))


def _gilt_loaf(p: Painter, f: Frame, centre: Spot3, long: float, wide: float, high: float) -> None:
    """A great gilt loaf `long` along u, `wide` across and `high` lying at `centre` (the middle of
    its flat bottom): a rounded crust lit from the top left, dark under its belly, with five
    slashes across its top opening pale."""
    u, v, z = centre
    ru, rv = long / 2, wide / 2
    lats = np.linspace(-math.pi / 2, math.pi / 2, 15)
    lons = np.linspace(0, 2 * math.pi, 37)

    def at(lat: float, lon: float) -> Spot3:
        h = high if lat > 0 else high * 0.18
        return (
            u + ru * math.cos(lat) * math.cos(lon),
            v + rv * math.cos(lat) * math.sin(lon),
            z + high * 0.18 + h * math.sin(lat),
        )

    for la0, la1 in pairwise(lats):
        for lo0, lo1 in pairwise(lons):
            lat, lon = (la0 + la1) / 2, (lo0 + lo1) / 2
            h = high if lat > 0 else high * 0.18
            n = (
                math.cos(lat) * math.cos(lon) / ru,
                math.cos(lat) * math.sin(lon) / rv,
                math.sin(lat) / h,
            )
            if n[0] - n[1] + n[2] <= 0:
                continue
            length = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
            light = (-0.35 * n[0] - 0.75 * n[1] + 0.95 * n[2]) / length / 1.26
            tone = 0.5 + 0.62 * max(light, 0.0) + (0.25 if light > 0.92 else 0.0)
            p.polygon(
                [
                    f.at(*at(la0, lo0)),
                    f.at(*at(la0, lo1)),
                    f.at(*at(la1, lo1)),
                    f.at(*at(la1, lo0)),
                ],
                shade(BAKE_GILT, tone),
            )
    for k in range(5):
        c = -0.62 + 0.31 * k
        cut = []
        for t in np.linspace(-0.55, 0.55, 7):
            cu, cv = c + t * 0.22, t
            q = 1 - (cu**2) - (cv**2)
            if q <= 0:
                continue
            cut.append((u + ru * cu, v + rv * cv, z + high * 0.18 + high * math.sqrt(q) + 0.02))
        for q0, q1 in pairwise(cut):
            _rod3(p, f, q0, q1, 0.32, shade(BAKE_GILT, 0.62))
        for q0, q1 in pairwise(cut):
            _rod3(
                p,
                f,
                (q0[0] - 0.08, q0[1] - 0.05, q0[2] + 0.05),
                (q1[0] - 0.08, q1[1] - 0.05, q1[2] + 0.05),
                0.12,
                (252, 236, 170),
            )


# How far out from its middle a whole-cell works may stand, in units of the sprite: half the width
# of the cell's hexagon at the line its feet must stay inside (scenery.FOOT_REACH).
BAKE_HEX_HALF = 31.0
# The great bread works' mill tower, bakehouse, silo house, stables and shop (u0, u1, v0, v1),
# in metres round the middle of the cell.
BAKE_MILL: Ground = (-21.5, -14.0, 9.4, 20.6)
BAKE_WORKS: Ground = (-14.0, 13.0, 10.0, 22.0)
BAKE_SILO_HOUSE: Ground = (15.0, 23.4, 9.0, 17.4)
BAKE_STABLES: Ground = (-23.0, -5.0, -14.5, -6.5)
BAKE_SHOP: Ground = (3.0, 15.0, -23.5, -16.5)
BAKE_SIDING_U = 25.2
BAKE_HAY: RGB = (210, 184, 106)


def _bake_hexagon(half: float = BAKE_HEX_HALF) -> list[tuple[float, float]]:
    """The cell's hexagon `half` units out from its middle, as corners (u, v) in metres."""
    top = half / math.sqrt(3)
    corners = (
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    )
    out = []
    for x, y in corners:
        a, b = x / M, 2 * y / M
        out.append(((a + b) / 2, (a - b) / 2))
    return along_hex(out)


def _bake_cast(p: Painter, f: Frame, ground: Ground, reach: float, k: float = 0.28) -> None:
    """The shadow a block on `ground` casts `reach` metres beyond its shaded wall (_cast), cut
    where the cell ends."""
    u0, u1, v0, v1 = ground
    corners = [
        (u0, v0),
        (u1, v0),
        (u1 + reach, v0 + reach * 0.5),
        (u1 + reach, v1 + reach * 0.5),
        (u0 + reach, v1 + reach * 0.5),
        (u0, v1),
    ]
    cut = _clip(corners, _bake_hexagon(30.4))
    if len(cut) > 2:
        p.glaze([f.at(u, v) for u, v in cut], (20, 18, 30), k)


def _bake_yard(
    p: Painter,
    f: Frame,
    corners: list[tuple[float, float]],
    surface: str,
    seed: int,
    *,
    kerb: bool = False,
    fray: float = 0.6,
    half: float = 28.6,
) -> None:
    """Lays `surface` over `corners` (u, v) cut to the cell's hexagon `half` units out, so the
    ground ends parallel to the roads round the cell."""
    cut = _clip(list(corners), _bake_hexagon(half))
    if len(cut) > 2:
        lay_ground(p, f, cut, surface, kerb=kerb, fray=fray, seed=seed)


def _bake_storeys(
    p: Painter,
    face: Face,
    width: float,
    eave: float,
    floors: tuple[float, ...],
    axes: tuple[float, ...],
    wide: float,
    rng: random.Random,
    *,
    skip: tuple[float, ...] = (),
) -> None:
    """Red brick walls up to `eave` with a band of buff brick at every floor of `floors`, a row of
    arched windows warm with light on each floor but the first at `axes` (none at `skip`), and a
    buff frieze under a cornice."""
    _brickwork(p, Wall(face, width, eave), 0.4, eave, BAKE_DRESSING, rng)
    _pane(p, face, 0, width, 0, 0.45, shade(BAKE_DRESSING, 0.78))
    for z in floors[1:]:
        _pane(p, face, 0, width, z - 0.18, z + 0.18, BAKE_BUFF)
    for z0, z1 in pairwise((*floors, eave - 0.6)):
        if z0 == floors[0]:
            continue
        for s in axes:
            if s in skip:
                continue
            top = z1 - 0.75
            _casement(
                p,
                face,
                s,
                z0 + 0.75,
                top,
                wide,
                BAKE_DRESSING,
                BAKE_CREAM,
                glass=(236, 178, 96),
                bars="cross",
                rng=rng,
            )
            _arch_head(p, face, s, wide, top, BAKE_BUFF)
    _pane(p, face, 0, width, eave - 0.6, eave, BAKE_BUFF)
    _ledge(p, face, -0.1, width + 0.1, eave, 0.3, 0.3, shade(BAKE_BUFF, 0.95))


def _bake_mill(p: Painter, f: Frame, rng: random.Random) -> tuple[Face, float, float]:
    """The mill tower at the works' end: six storeys of red brick banded in buff, rows of arched
    windows, loading doors one over another up its front to a boarded lucam under the eaves with
    a miller in its door, a cart arch at its foot, and a steep slate roof with a round window in
    its gable; returns its front and where along it and how high its jib hangs."""
    u0, u1, v0, v1 = BAKE_MILL
    long, deep = u1 - u0, v1 - v0
    eave, rise = 24.8, 3.8
    floors = (0.0, 3.8, 7.3, 10.8, 14.3, 17.8, 21.3)
    _bake_cast(p, f, BAKE_MILL, 8.0)
    lit, side = _hall(p, f, BAKE_MILL, 0, eave, BAKE_DRESSING, None)
    door = long / 2
    _bake_storeys(p, lit, long, eave, floors, (1.4, door, long - 1.4), 1.0, rng, skip=(door,))
    _bake_storeys(p, side, deep, eave, floors, (1.7, 4.2, 7.0, 9.5), 1.1, rng)
    for z0 in floors[1:-1]:
        _door(p, lit, door, 1.3, z0 + 0.3, 2.3, BAKE_DRESSING, BAKE_GREEN, BAKE_CREAM, planks=True)
        _arch_head(p, lit, door, 1.3, z0 + 2.6, BAKE_BUFF)
    _pane(p, lit, door - 1.5, door + 1.5, 0, 3.3, shade(BAKE_DRESSING, 0.5))
    _pane(p, lit, door - 1.3, door + 1.3, 0, 3.1, (40, 34, 30))
    gx, gy = lit.at(door, 0.2, 0.0)
    p.soft([(gx - 0.8 * M, gy - 1.5 * M, gx + 0.8 * M, gy - 0.2 * M)], BAKE_GLOW, 0.25, 0.4)
    _arch_head(p, lit, door, 2.6, 3.1, BAKE_BUFF)
    _shadow(p, lit, 0, long, eave - 0.8, eave, 0.25)
    _shadow(p, side, 0, deep, eave - 0.8, eave, 0.25)

    def gable(wall: Wall) -> None:
        _brickwork(p, wall, eave, eave + rise, BAKE_DRESSING, rng)
        x, y = wall.face.at(wall.width / 2, eave + 1.5)
        p.ellipse(x - 0.7 * M, y - 1.0 * M, x + 0.7 * M, y + 1.0 * M, BAKE_BUFF)
        p.ellipse(x - 0.5 * M, y - 0.75 * M, x + 0.5 * M, y + 0.75 * M, WINDOW_DARK)

    _ridge_roof(
        p,
        f,
        BAKE_MILL,
        eave,
        rise,
        BAKE_SLATE,
        BAKE_DRESSING,
        rng,
        cover="slate",
        overhang=0.5,
        board=(70, 66, 64),
        gable=gable,
    )
    jib_s, jib_z = _lucam(p, f, lit, door - 1.2, door + 1.2, eave - 3.2, eave + 0.6, 1.4, rng)
    return lit, jib_s, jib_z


def _bake_works(p: Painter, f: Frame, rng: random.Random) -> None:
    """The great bakehouse: four storeys of red brick 25 by 12 m with buff bands and rows of tall
    arched windows warm with light, the ovens glowing through the ground floor behind a loading
    dock, a slate roof with louvred vents breathing steam and a giant gilt loaf on an iron stand
    on its ridge."""
    u0, u1, v0, v1 = BAKE_WORKS
    long, deep = u1 - u0, v1 - v0
    eave, rise = 14.0, 3.4
    floors = (0.0, 4.2, 7.6, 11.0)
    bays = tuple(2.2 + 4.5 * k for k in range(6))
    _bake_cast(p, f, BAKE_WORKS, 6.0)
    lit, side = _hall(p, f, BAKE_WORKS, 0, eave, BAKE_DRESSING, None)
    _bake_storeys(p, lit, long, eave, floors, bays, 1.9, rng)
    _bake_storeys(p, side, deep, eave, floors, (2.0, 6.0, 10.0), 1.9, rng)
    for s in bays[1:]:
        _pane(p, lit, s - 1.3, s + 1.3, 0.9, 3.6, (60, 40, 30))
        _pane(p, lit, s - 1.1, s + 1.1, 0.9, 3.4, BAKE_GLOW, k=0.95)
        _arch_head(p, lit, s, 2.6, 3.6, BAKE_BUFF)
        gx, gy = lit.at(s, 0.0, 1.4)
        p.soft([(gx - 1.3 * M, gy - 0.5 * M, gx + 1.3 * M, gy + 0.5 * M)], BAKE_GLOW, 0.22, 0.4)
    _door(p, lit, bays[0], 1.3, 0.0, 2.8, BAKE_DRESSING, BAKE_GREEN, BAKE_CREAM, fanlight=True)
    _arch_head(p, lit, bays[0], 1.5, 3.55, BAKE_BUFF)
    _casement(
        p,
        side,
        6.0,
        1.0,
        3.0,
        1.9,
        BAKE_DRESSING,
        BAKE_CREAM,
        glass=(236, 178, 96),
        bars="cross",
        rng=rng,
    )
    _shadow(p, lit, 0, long, eave - 0.8, eave, 0.25)
    _shadow(p, side, 0, deep, eave - 0.8, eave, 0.25)

    def gable(wall: Wall) -> None:
        _brickwork(p, wall, eave, eave + rise, BAKE_DRESSING, rng)

    roof = _ridge_roof(
        p,
        f,
        BAKE_WORKS,
        eave + 0.3,
        rise,
        BAKE_SLATE,
        BAKE_DRESSING,
        rng,
        cover="slate",
        overhang=0.5,
        board=(70, 66, 64),
        gable=gable,
    )
    vm = (v0 + v1) / 2
    for a, b in ((13.0, 17.5), (19.0, 23.5)):
        _lantern_vent(p, f, u0 + a, u0 + b, vm, eave + 0.3 + rise - 0.2, rng)
        _steam(p, *f.at(u0 + (a + b) / 2, vm, eave + rise + 1.4), 1.1)
    stand = eave + 0.3 + rise
    for su in (u0 + 3.5, u0 + 6.5, u0 + 9.5):
        for sv in (vm - 0.9, vm + 0.9):
            _rod3(p, f, (su, sv, roof.height(su, sv) - 0.2), (su, sv, stand + 1.2), 0.14, BAKE_IRON)
    for sv in (vm - 0.9, vm + 0.9):
        _rod3(p, f, (u0 + 3.5, sv, stand + 1.2), (u0 + 9.5, sv, stand + 1.2), 0.1, BAKE_IRON)
        _rod3(p, f, (u0 + 3.5, sv, stand + 0.2), (u0 + 6.5, sv, stand + 1.2), 0.06, BAKE_IRON)
        _rod3(p, f, (u0 + 6.5, sv, stand + 1.2), (u0 + 9.5, sv, stand + 0.2), 0.06, BAKE_IRON)
    _gilt_loaf(p, f, (u0 + 6.5, vm, stand + 1.2), 9.5, 3.6, 2.7)


def _bake_dock(p: Painter, f: Frame, rng: random.Random) -> None:
    """The loading dock along the bakehouse's front under an iron canopy, racks of trays of
    loaves on it and bakers in white carrying them out to the bread vans drawn up before it."""
    u0, u1, v0, _ = BAKE_WORKS
    a0 = u0 + 5.0
    _hall(p, f, (a0, u1, v0 - 1.6, v0), 0, 1.0, shade(BAKE_DRESSING, 0.85), (150, 146, 138))
    for u in (a0 + 2.0, a0 + 6.6, a0 + 11.2, a0 + 15.8, a0 + 20.4):
        _tray_rack(p, f, u, v0 - 0.8, rng)
    for u in (a0 + 4.3, a0 + 13.5):
        _figure(
            p,
            f,
            u,
            v0 - 0.9,
            BAKE_WHITE,
            legs=(200, 198, 190),
            head="baker",
            apron=(236, 234, 228),
            z=1.0,
        )
    canopy = [(a0, v0, 4.6), (u1, v0, 4.6), (u1, v0 - 3.0, 4.1), (a0, v0 - 3.0, 4.1)]
    for u in np.linspace(a0 + 0.2, u1 - 0.2, 4):
        _rod3(p, f, (u, v0 - 2.85, 0), (u, v0 - 2.85, 4.1), 0.14, (54, 60, 58))
    p.polygon([f.at(*q) for q in canopy], (110, 120, 116), (64, 70, 66))
    for k in range(1, 18):
        t = a0 + (u1 - a0) * k / 18
        _bar(p, f.at(t, v0, 4.6), f.at(t, v0 - 3.0, 4.1), 0.05 * M, (90, 100, 96))
    _face(
        p,
        f,
        [(a0, v0 - 3.0, 4.1), (u1, v0 - 3.0, 4.1), (u1, v0 - 3.0, 3.8), (a0, v0 - 3.0, 3.8)],
        (150, 160, 154),
    )
    vans = (
        (a0 - 0.6, BAKE_VAN, BAKE_BAY),
        (a0 + 6.3, (46, 70, 54), (150, 110, 70)),
        (a0 + 13.2, BAKE_VAN, (60, 50, 44)),
    )
    for u, body, coat in vans:
        _bread_van(p, f, u, v0 - 4.6, body, rng, horse=coat)


def _bake_silos(p: Painter, f: Frame, rng: random.Random) -> None:
    """Four concrete flour silos on a plinth at the bakehouse's end under a boarded elevator
    house, a covered gallery bridging to the bakehouse, and spouts reaching out over the siding
    to fill them from the wagons."""
    u0, u1, v0, v1 = BAKE_SILO_HOUSE
    eave = 14.0
    gallery = (BAKE_WORKS[1], u0 + 0.6, v1 - 2.6, v1 - 0.6)
    lit_g, _ = _hall(p, f, gallery, eave + 1.4, eave + 3.4, (196, 186, 164), None)
    for s in np.linspace(0.3, gallery[1] - gallery[0] - 0.3, 5):
        _rod(p, lit_g, (s, eave + 1.5), (s, eave + 3.3), 0.06, (150, 140, 120))
    _face(
        p,
        f,
        [
            (gallery[0] - 0.2, gallery[2] - 0.2, eave + 3.4),
            (gallery[1], gallery[2] - 0.2, eave + 3.4),
            (gallery[1], (gallery[2] + gallery[3]) / 2, eave + 4.0),
            (gallery[0] - 0.2, (gallery[2] + gallery[3]) / 2, eave + 4.0),
        ],
        BAKE_SLATE,
    )
    _bake_cast(p, f, BAKE_SILO_HOUSE, 7.0)
    _hall(p, f, BAKE_SILO_HOUSE, 0, 2.2, BAKE_CONCRETE, shade(BAKE_CONCRETE, 1.04))
    spots = [(u0 + 2.2, v0 + 2.2), (u0 + 6.2, v0 + 2.2), (u0 + 2.2, v0 + 6.2), (u0 + 6.2, v0 + 6.2)]
    _silos(p, f, spots, 1.95, 21.0, rng)
    _headhouse(p, f, (u0 + 0.9, u1 - 0.9, v0 + 0.9, v1 - 0.9), 22.0, 25.2, rng)
    for v in (v0 + 2.2, v0 + 6.2):
        _rod3(p, f, (u1 - 0.6, v, 5.0), (u1 + 0.6, v - 0.4, 4.6), 0.34, (150, 146, 140))
        _rod3(
            p,
            f,
            (u1 + 0.6, v - 0.4, 4.6),
            (BAKE_SIDING_U - 0.3, v - 0.6, 4.1),
            0.26,
            (150, 146, 140),
        )


def _bake_stables(p: Painter, f: Frame, rng: random.Random) -> None:
    """The works' stables for the van horses: a long two-storey range of red brick, a row of
    green stable doors with their tops open and a horse looking out of every other one, small
    windows between, hay loft doors over them with hay showing, and a slate roof with two
    louvred ventilators on its ridge."""
    u0, u1, v0, v1 = BAKE_STABLES
    long, deep = u1 - u0, v1 - v0
    eave, rise = 6.4, 3.0
    _bake_cast(p, f, BAKE_STABLES, 4.0)
    lit, side = _hall(p, f, BAKE_STABLES, 0, eave, BAKE_DRESSING, None)
    for face, width in ((lit, long), (side, deep)):
        _brickwork(p, Wall(face, width, eave), 0.4, eave, BAKE_DRESSING, rng)
        _pane(p, face, 0, width, 0, 0.4, shade(BAKE_DRESSING, 0.78))
        _pane(p, face, 0, width, 3.2, 3.45, BAKE_BUFF)
        _pane(p, face, 0, width, eave - 0.4, eave, BAKE_BUFF)
    coats = ((122, 78, 46), (60, 50, 44), (150, 110, 70), (40, 34, 32))
    doors = [1.5 + 3.0 * k for k in range(6)]
    for k, s in enumerate(doors):
        _pane(p, lit, s - 0.7, s + 0.7, 0, 2.5, shade(BAKE_DRESSING, 0.5))
        _pane(p, lit, s - 0.6, s + 0.6, 0, 1.3, BAKE_GREEN)
        _rod(p, lit, (s - 0.55, 0.15), (s + 0.55, 1.2), 0.08, shade(BAKE_GREEN, 0.75))
        _pane(p, lit, s - 0.6, s + 0.6, 1.3, 2.4, (34, 28, 26))
        _arch_head(p, lit, s, 1.4, 2.5, BAKE_BUFF)
        if k % 2 == 0:
            coat = coats[(k // 2) % len(coats)]
            neck = [lit.at(s - 0.3, 1.35, 0.0), lit.at(s + 0.25, 1.35, 0.0)]
            neck += [lit.at(s + 0.2, 2.15, 0.35), lit.at(s - 0.15, 2.25, 0.2)]
            p.polygon(neck, lit.tone(coat))
            head = [lit.at(s - 0.2, 2.3, 0.2), lit.at(s + 0.22, 2.2, 0.4)]
            head += [lit.at(s + 0.15, 1.65, 0.85), lit.at(s - 0.05, 1.6, 0.8)]
            p.polygon(head, lit.tone(coat, 1.1))
            _rod(p, lit, (s - 0.12, 2.3), (s - 0.05, 2.5), 0.08, shade(coat, 0.8), 0.25)
            _rod(p, lit, (s - 0.3, 1.5), (s - 0.15, 2.2), 0.1, shade(coat, 0.55), 0.1)
        if k < len(doors) - 1:
            _casement(
                p, lit, s + 1.5, 1.4, 2.4, 0.6, BAKE_DRESSING, BAKE_CREAM, bars="cross", rng=rng
            )
    for s in (doors[1] + 1.5, doors[4] - 1.5):
        _pane(p, lit, s - 0.7, s + 0.7, 3.6, 5.7, shade(BAKE_DRESSING, 0.5))
        _pane(p, lit, s - 0.6, s + 0.6, 3.6, 5.6, (52, 42, 30))
        heap = [(-0.6, 3.6), (0.6, 3.6), (0.6, 4.3), (0.35, 4.62), (0.05, 4.42), (-0.25, 4.8)]
        p.polygon([lit.at(s + a, z, 0.03) for a, z in [*heap, (-0.6, 4.45)]], lit.tone(BAKE_HAY))
        for a, z in pairwise(heap[2:]):
            _rod(
                p,
                lit,
                (s + a[0], a[1] - 0.06),
                (s + z[0], z[1] - 0.06),
                0.1,
                shade(BAKE_HAY, 1.2),
                0.04,
            )
        for k in range(7):
            a = s - 0.5 + 0.16 * k
            tip = (a + rng.uniform(-0.15, 0.15), 3.6 - rng.uniform(0.25, 0.55))
            _rod(p, lit, (a, 3.7), tip, 0.05, shade(BAKE_HAY, rng.choice((0.85, 1.0, 1.15))), 0.08)
        leaf = [lit.at(s - 0.6, 3.65), lit.at(s - 0.6, 5.55), lit.at(s - 0.9, 5.55, 0.6)]
        leaf.append(lit.at(s - 0.9, 3.65, 0.6))
        p.polygon(leaf, lit.tone(BAKE_GREEN, 0.9))
    for s in (doors[0], doors[2] + 1.5, doors[5]):
        _casement(p, lit, s, 4.0, 5.3, 0.7, BAKE_DRESSING, BAKE_CREAM, bars="cross", rng=rng)
    _pane(p, side, deep / 2 - 1.3, deep / 2 + 1.3, 0, 3.0, shade(BAKE_DRESSING, 0.5))
    _pane(p, side, deep / 2 - 1.15, deep / 2 + 1.15, 0, 2.9, (40, 34, 30))
    _arch_head(p, side, deep / 2, 2.3, 2.9, BAKE_BUFF)
    _casement(p, side, deep / 2, 4.0, 5.4, 0.8, BAKE_DRESSING, BAKE_CREAM, bars="cross", rng=rng)
    _shadow(p, lit, 0, long, eave - 0.6, eave, 0.25)

    def gable(wall: Wall) -> None:
        _brickwork(p, wall, eave, eave + rise, BAKE_DRESSING, rng)

    _ridge_roof(
        p,
        f,
        BAKE_STABLES,
        eave,
        rise,
        BAKE_SLATE,
        BAKE_DRESSING,
        rng,
        cover="slate",
        board=(70, 66, 64),
        gable=gable,
    )
    vm = (v0 + v1) / 2
    for a in (4.0, 12.0):
        _lantern_vent(p, f, u0 + a, u0 + a + 2.2, vm, eave + rise - 0.2, rng)


def _bake_shop(p: Painter, f: Frame, rng: random.Random) -> None:
    """The works' shop and counting house by the gate: two storeys of buff brick banded in red
    under a red tiled roof, a plate glass shop front heaped with bread under a striped awning,
    the gilt pretzel hung beside it, and the counting house door at its end."""
    u0, u1, v0, v1 = BAKE_SHOP
    long, deep = u1 - u0, v1 - v0
    eave, rise = 7.6, 3.4
    _bake_cast(p, f, BAKE_SHOP, 4.0)
    lit, side = _hall(p, f, BAKE_SHOP, 0, eave, BAKE_BUFF, None)
    for face, width in ((lit, long), (side, deep)):
        _brickwork(p, Wall(face, width, eave), 0.5, eave, BAKE_BUFF, rng)
        _bands(p, face, width, (4.0, eave - 0.3))
        _pane(p, face, 0, width, 0, 0.5, shade(BAKE_DRESSING, 0.85))
    _plate_front(p, f, lit, 0.6, 8.0, (4.3,), rng)
    _sash_row(p, lit, (1.4, 3.3, 5.2, 7.1, 10.3), 4.6, 6.6, 1.0, BAKE_BUFF, rng)
    _door(p, lit, 10.3, 1.1, 0.0, 2.7, BAKE_BUFF, BAKE_GREEN, BAKE_CREAM, fanlight=True)
    _steps(p, f, lit, 9.6, 11.0, 0.36, 0.6)
    _sash_row(p, side, (1.5, 3.5, 5.5), 1.0, 3.0, 1.0, BAKE_BUFF, rng)
    _sash_row(p, side, (1.5, 3.5, 5.5), 4.6, 6.6, 1.0, BAKE_BUFF, rng)
    _shadow(p, lit, 0, long, eave - 0.6, eave, 0.25)
    _shadow(p, side, 0, deep, eave - 0.6, eave, 0.25)

    def gable(wall: Wall) -> None:
        _brickwork(p, wall, eave, eave + rise, BAKE_BUFF, rng)

    roof = _ridge_roof(
        p,
        f,
        BAKE_SHOP,
        eave,
        rise,
        BAKE_TILES,
        BAKE_BUFF,
        rng,
        cover="plain",
        board=shade(BAKE_DRESSING, 0.7),
        gable=gable,
    )
    _lichen(p, f, roof.planes[0], rng, 10)
    _stack(
        p,
        f,
        roof,
        (u0 + 2.0, u0 + 2.9, v0 + 3.0, v0 + 3.9),
        eave + rise + 1.0,
        BAKE_DRESSING,
        pots=2,
    )
    _stack(
        p,
        f,
        roof,
        (u1 - 2.6, u1 - 1.7, v0 + 3.0, v0 + 3.9),
        eave + rise + 1.0,
        BAKE_DRESSING,
        pots=2,
    )
    _awning(p, f, lit, 0.4, 8.2, 3.75, 1.5, 0.6)
    _gilt_pretzel(p, lit, 8.9, 4.3, 2.0, 2.8)


def _bake_trough(p: Painter, f: Frame, u: float, v: float) -> None:
    """A stone horse trough 2.4 m long at (u, v), full of water with the sky in it, and an iron
    pump at its end."""
    stone = (176, 170, 158)
    _hall(p, f, (u - 1.2, u + 1.2, v - 0.4, v + 0.4), 0, 0.7, stone, None)
    a = f.at
    p.polygon(
        [a(u - 1.05, v - 0.27, 0.62), a(u + 1.05, v - 0.27, 0.62)]
        + [a(u + 1.05, v + 0.27, 0.62), a(u - 1.05, v + 0.27, 0.62)],
        (96, 128, 146),
    )
    _bar(p, a(u - 0.9, v - 0.1, 0.63), a(u - 0.1, v + 0.2, 0.63), 0.06 * M, (176, 204, 220))
    _rod3(p, f, (u + 1.5, v, 0.0), (u + 1.5, v, 1.4), 0.2, BAKE_IRON)
    _rod3(p, f, (u + 1.5, v, 1.2), (u + 1.15, v, 1.0), 0.08, BAKE_IRON)
    _rod3(p, f, (u + 1.5, v, 1.4), (u + 1.9, v - 0.2, 1.7), 0.06, BAKE_IRON)


def _bake_rick(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A round rick of hay for the van horses at (u, v), its sides combed down in straw and its
    top thatched to a point, a ladder leant on it."""
    hay = BAKE_HAY
    _cylinder(p, f, (u, v, 0.0), (u, v, 2.6), 1.7, hay, r1=1.85, steps=20)
    for _ in range(40):
        t_ = rng.uniform(-2.4, 0.9)
        z = rng.uniform(0.2, 2.4)
        x, y = f.at(u + 1.75 * math.cos(t_), v + 1.75 * math.sin(t_), z)
        tone = shade(hay, rng.choice((0.8, 0.9, 1.1, 1.18)))
        _bar(p, (x, y), (x + rng.uniform(-0.1, 0.1) * M, y + 0.35 * M), 0.05 * M, tone)
    _cylinder(p, f, (u, v, 2.6), (u, v, 4.8), 2.0, (176, 150, 92), r1=0.15, steps=20)
    _rod3(p, f, (u, v, 4.6), (u, v, 5.2), 0.12, (120, 100, 70))
    _rod3(p, f, (u + 1.3, v - 1.6, 0.0), (u + 0.7, v - 1.0, 3.0), 0.08, BAKE_WOOD)
    _rod3(p, f, (u + 1.7, v - 1.2, 0.0), (u + 1.1, v - 0.6, 3.0), 0.08, BAKE_WOOD)
    for z in np.linspace(0.4, 2.7, 6):
        k = z / 3.0
        _rod3(
            p,
            f,
            (u + 1.3 - 0.6 * k, v - 1.6 + 0.6 * k, z),
            (u + 1.7 - 0.6 * k, v - 1.2 + 0.6 * k, z),
            0.06,
            BAKE_WOOD,
        )


def _bake_parked_van(
    p: Painter, f: Frame, u: float, v: float, body: RGB, rng: random.Random
) -> None:
    """A bread van standing in the van yard out of harness, its shafts down on the setts."""
    for dv in (-0.45, 0.45):
        _rod3(p, f, (u + 3.4, v + dv, 1.0), (u + 5.6, v + dv, 0.05), 0.07, BAKE_WOOD)
    _bread_van(p, f, u, v, body, rng, horse=None)


def mega_bakery() -> Sprite:
    """A great bread works filling its cell: at its back a bakehouse of four storeys in red brick
    banded in buff, its ovens glowing through the ground floor, rows of tall arched windows over
    them, louvred vents breathing steam and a giant gilt loaf on its roof; at its end a mill tower
    of seven storeys with loading doors climbing its front to a lucam whose jib hoists a sack
    off a dray; before its other end four concrete flour silos under a boarded elevator house fed
    by a leg from a siding where flour wagons wait along the cell's edge; a round boiler chimney
    smoking behind. Before the bakehouse a dock under an iron canopy where bread vans draw up for
    the trays, a van yard of setts with the fleet standing out of harness, the stables for the
    van horses with heads looking out of their doors and a horse at the trough, and by the gate
    the works' shop under its striped awning with a crowd before it and the gilt pretzel hung
    out."""
    rng = random.Random(1896)
    p = Painter(76, 76, (38, 56))
    f = _frame(0.0, 0.0)
    su = BAKE_SIDING_U
    _bake_yard(
        p,
        f,
        [
            (-24.5, -6.0),
            (-24.5, 10.4),
            (-14.2, 10.4),
            (-14.2, 10.0),
            (14.8, 10.0),
            (14.8, 8.8),
            (su - 1.6, 8.8),
            (su - 1.6, -10.0),
            (15.6, -16.3),
            (3.0, -16.3),
            (-4.6, -7.0),
            (-4.6, -6.0),
        ],
        "setts",
        31,
    )
    _bake_yard(p, f, [(-4.8, -7.4), (3.2, -16.6), (3.2, -32.0), (-4.8, -32.0)], "setts", 32)
    _bake_yard(
        p,
        f,
        [(2.4, -23.4), (15.8, -23.4), (15.8, -26.4), (2.4, -26.4)],
        "flagstones",
        33,
        kerb=True,
        fray=0.0,
    )
    _bake_yard(
        p, f, [(-23.6, -14.2), (-4.8, -14.2), (-4.8, -19.6), (-23.6, -19.6)], "earth", 34, fray=0.8
    )
    _bake_yard(p, f, [(-8.0, 22.4), (-1.0, 22.4), (-1.0, 28.0), (-8.0, 28.0)], "cinders", 35)
    _siding(p, f, su, -8.6, 12.0)
    chimney = (-4.5, 25.0)
    _cylinder(
        p, f, (*chimney, 0.0), (*chimney, 30.0), 1.5, BAKE_DRESSING, r1=1.05, steps=18, gloss=0.08
    )
    for z in (27.5, 29.4):
        _cylinder(
            p, f, (*chimney, z), (*chimney, z + 0.5), 1.25, shade(BAKE_DRESSING, 1.1), steps=18
        )
    _cylinder(p, f, (*chimney, 29.9), (*chimney, 30.4), 1.15, BAKE_SOOT, steps=18)
    _flue_smoke(p, *f.at(*chimney, 30.5), 1.0, (168, 164, 166))
    mill, jib_s, jib_z = _bake_mill(p, f, rng)
    _bake_works(p, f, rng)
    _bake_dock(p, f, rng)
    _bake_silos(p, f, rng)
    _flour_wagon(p, f, su, 5.6, 11.6, rng)
    _flour_wagon(p, f, su, -1.4, 4.6, rng)
    _flour_wagon(p, f, su, -8.4, -2.4, rng)
    _handcart(p, f, su - 2.7, 1.0, 6, rng)
    _figure(p, f, su - 2.5, -0.8, (110, 96, 80), head="cap", facing=-1)
    u0, _, v0, _ = BAKE_MILL
    _dray(p, f, u0 + 1.9, v0 - 2.0, 8, rng)
    _figure(p, f, u0 + 6.6, v0 - 3.3, (92, 84, 70), head="cap", facing=-1)
    _jib(p, f, mill, jib_s, jib_z, 2.0, jib_z - 2.6, rng)
    _bake_rick(p, f, -27.0, 6.0, rng)
    for k, body in enumerate((BAKE_VAN, (46, 70, 54), BAKE_VAN, BAKE_VAN)):
        _bake_parked_van(p, f, 14.4, 3.2 - 2.6 * k, body, rng)
    _bake_stables(p, f, rng)
    _bake_trough(p, f, -17.0, -17.2)
    _horse(p, f, -14.2, -16.6, (122, 78, 46), socks=True)
    _figure(p, f, -11.8, -17.1, (70, 64, 58), head="cap", facing=-1)
    _horse(p, f, -8.0, -0.6, (60, 50, 44))
    _figure(p, f, -5.6, -1.2, (52, 56, 70), head="cap", facing=-1)
    _handcart(p, f, 1.5, -5.0, 5, rng)
    _figure(p, f, 4.0, -2.4, BAKE_WHITE, legs=(200, 198, 190), head="baker", apron=(236, 234, 228))
    _bread_van(p, f, 4.5, -9.0, (46, 70, 54), rng, horse=BAKE_BAY)
    _bake_shop(p, f, rng)
    crowd = (
        ((4.0, -24.6), (126, 70, 82), "bonnet", True),
        ((5.1, -24.0), (52, 56, 70), "top", False),
        ((6.3, -25.0), (92, 110, 150), "bonnet", True),
        ((7.6, -24.2), (150, 120, 84), "cap", False),
        ((9.0, -24.8), (140, 60, 56), "bonnet", True),
        ((11.4, -24.3), (64, 84, 66), "bonnet", True),
        ((13.4, -24.9), (46, 44, 52), "top", False),
    )
    for (cu, cv), coat, head, skirt in sorted(crowd, key=lambda c: c[0][0] - c[0][1]):
        _figure(
            p,
            f,
            cu,
            cv,
            coat,
            head=head,
            hat=(236, 230, 214) if head == "bonnet" else (40, 36, 36),
            skirt=skirt,
            apron=(232, 228, 216) if skirt and rng.random() < 0.5 else None,
            basket=skirt and rng.random() < 0.6,
            facing=-1 if rng.random() < 0.5 else 1,
        )
    _bread_basket(p, f, 2.2, -24.2)
    return p.sprite()
