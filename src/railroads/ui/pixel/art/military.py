"""Outposts, bases and headquarters, modelled in metres like the homes (parts.METRE), each grown
from the one before: the outpost a stone blockhouse with a loopholed log storey behind a palisade
and a sandbagged earth bank, a field gun laid over it between gabions; the base a garrison of
barrack blocks round a parade ground of drilling soldiers behind walls with corner bastions; the
headquarters a great stone building with a clock tower and a portico behind iron railings, staff
cars and guards before it. All three keep the army's tell: a red and white striped sentry box with
a sentry in it, a striped barrier and the red flag."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art.arms_and_rails import (
    BRASS,
    TOWARDS,
    Local,
    Vec,
    _across,
    _arched,
    _beam,
    _block,
    _clip,
    _clock,
    _crates,
    _cylinder,
    _depth,
    _dot,
    _facing,
    _field_gun,
    _flag,
    _flat,
    _flat_on,
    _minus,
    _normal,
    _plus,
    _rod3,
    _straight,
    _tone,
    _turned3,
    _wheel,
)
from railroads.ui.pixel.art.homes import Face, Frame, _ledge, _pane, _rod, _shadow
from railroads.ui.pixel.art.painter import MILITARY_FLAG, RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

DRAB: RGB = (102, 108, 64)
HELMET: RGB = (78, 86, 50)
SKIN: RGB = (226, 180, 146)
BOOT: RGB = (40, 34, 30)
STOCK: RGB = (92, 62, 40)
WEBBING: RGB = (176, 160, 112)
STRIPE_RED: RGB = MILITARY_FLAG
STRIPE_WHITE: RGB = (240, 238, 230)
ARMY_ROOF: RGB = (80, 92, 58)
SHUTTER: RGB = (74, 90, 52)
SANDBAG: RGB = (178, 160, 114)
GABION: RGB = (168, 138, 90)
SPOIL: RGB = (112, 88, 60)
PALISADE: RGB = (130, 98, 66)
FIELDSTONE: RGB = (152, 144, 130)
LOGS: RGB = (148, 110, 72)
YARD: RGB = (152, 136, 100)
TURF: RGB = (98, 130, 62)
CANVAS: RGB = (164, 152, 108)
GLASS: RGB = (58, 68, 86)
DARK: RGB = (34, 32, 34)
POLE: RGB = (236, 234, 228)
IRON: RGB = (44, 46, 50)


def _box(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    colour: RGB,
    top: RGB | None = None,
    edge: float | None = 0.72,
) -> None:
    """A box standing on the ground from `u` to `v`, `z` up, toned by the way its sides face."""
    _block(p, f, _straight(0, 0), u, (-v[1], -v[0]), z, colour, top, edge)


def _solid(
    p: Painter, f: Frame, faces: list[tuple[list[Vec], RGB]], edge: float | None = 0.72
) -> None:
    """A convex solid from its faces, each in its own colour: those turned to the viewer drawn
    toned by the way they face, the others left out."""
    corners = [q for face, _ in faces for q in face]
    centre = tuple(sum(q[i] for q in corners) / len(corners) for i in range(3))
    for face, colour in faces:
        n = _normal(face)
        middle = tuple(sum(q[i] for q in face) / len(face) for i in range(3))
        if _dot(n, _minus(middle, centre)) < 0:
            n = (-n[0], -n[1], -n[2])
        if _dot(n, TOWARDS) <= 1e-9:
            continue
        tone = shade(colour, _tone(n))
        p.polygon([f.at(*q) for q in face], tone, None if edge is None else shade(tone, edge))


def _prism(
    p: Painter,
    f: Frame,
    at: Local,
    a: tuple[float, float],
    profile: list[tuple[float, float]],
    colour: RGB,
    ends: RGB | None = None,
    edge: float | None = 0.72,
) -> None:
    """A convex body running from `a[0]` to `a[1]` along local metres `at`, its cross-section
    `profile` (s, z) going round it, its ends closed in `ends`."""
    a0, a1 = a
    ring = list(zip(profile, profile[1:] + profile[:1], strict=True))
    faces = [
        ([at(a0, s0, z0), at(a1, s0, z0), at(a1, s1, z1), at(a0, s1, z1)], colour)
        for (s0, z0), (s1, z1) in ring
    ]
    for end in (a0, a1):
        faces.append(([at(end, s, z) for s, z in profile], ends or colour))
    _solid(p, f, faces, edge)


def _hip_roof(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    z: float,
    rise: float,
    colour: RGB,
    eave: float = 0.4,
    seams: float = 0.0,
) -> None:
    """A hipped roof `rise` high over the walls from `u` to `v` whose tops stand `z` up, its eaves
    `eave` out over them, a ridge along its longer side; standing seams `seams` apart on the
    slopes facing the viewer, as on a roof of sheet iron."""
    u0, u1, v0, v1 = u[0] - eave, u[1] + eave, v[0] - eave, v[1] + eave
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    half = abs((u1 - u0) - (v1 - v0)) / 2
    top = z + rise
    if u1 - u0 >= v1 - v0:
        a, b = (uc - half, vc, top), (uc + half, vc, top)
    else:
        a, b = (uc, vc - half, top), (uc, vc + half, top)
    left, front, right, back = (u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)
    if u1 - u0 >= v1 - v0:
        faces = [[left, front, b, a], [right, back, a, b], [back, left, a], [front, right, b]]
    else:
        faces = [[left, front, a], [right, back, b], [back, left, a, b], [front, right, b, a]]
    _solid(p, f, [(face, colour) for face in faces], 0.75)
    if seams > 0:
        seam = shade(colour, 0.82)
        for s in np.arange(u0 + seams, u1, seams):
            end_v = min(vc, v0 + min(s - u0, u1 - s))
            k = (end_v - v0) / max(vc - v0, 1e-9)
            _rod3(p, f, (s, v0, z), (s, end_v, z + rise * k), 0.05, shade(seam, 1.0))
        for s in np.arange(v0 + seams, v1, seams):
            end_u = max(uc, u1 - min(s - v0, v1 - s))
            k = (u1 - end_u) / max(u1 - uc, 1e-9)
            _rod3(p, f, (u1, s, z), (end_u, s, z + rise * k), 0.05, shade(seam, 0.78))
    _rod3(p, f, left, front, 0.1, shade(colour, 0.5))
    _rod3(p, f, front, right, 0.1, shade(colour, 0.42))


def _stripes(
    p: Painter, face: Face, s: tuple[float, float], z: tuple[float, float], band: float
) -> None:
    """Red and white bands slanting across a wall from `s[0]` to `s[1]` along it and `z[0]` to
    `z[1]` up it, as on a sentry box."""
    s0, s1 = s
    z0, z1 = z
    window = [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]
    _flat_on(p, face, window, STRIPE_WHITE, 0.005)
    w = s1 - s0
    c = z0 - w
    while c < z1:
        strip = [(s0, c), (s1, c + w), (s1, c + w + band), (s0, c + band)]
        shown = _clip(strip, window)
        if len(shown) >= 3:
            _flat_on(p, face, shown, STRIPE_RED, 0.01)
        c += 2 * band


def _soldier(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB = DRAB,
    stride: float = 0.0,
    rifle: str = "shoulder",
    hat: str = "helmet",
    belt: RGB = WEBBING,
    z: float = 0.0,
) -> None:
    """A soldier 1.8 m tall standing at (u, v), `z` up: boots, trousers and tunic in `coat`, a
    belt, a face under a steel helmet or a peaked cap, and a rifle at the shoulder, grounded at
    his side or none; `stride` swings his legs apart as he marches."""
    x, y = f.at(u, v, z)
    m = M
    trousers = shade(coat, 0.8)
    p.glaze(
        [
            (x + 0.45 * m * math.cos(t) + 0.06 * m, y + 0.14 * m * math.sin(t) + 0.03 * m)
            for t in np.linspace(0, 2 * math.pi, 13)[:-1]
        ],
        (30, 26, 20),
        0.35,
    )
    for side in (-1, 1):
        foot = x + side * (0.1 + stride) * m
        _bar(
            p,
            (foot, y),
            (x + side * 0.1 * m, y - 0.86 * m),
            0.18 * m,
            shade(trousers, 1.0 if side < 0 else 0.84),
        )
        _bar(p, (foot, y + 0.02 * m), (foot, y - 0.16 * m), 0.2 * m, BOOT)
    torso = [
        (x - 0.25 * m, y - 0.84 * m),
        (x + 0.25 * m, y - 0.84 * m),
        (x + 0.27 * m, y - 1.46 * m),
        (x - 0.27 * m, y - 1.46 * m),
    ]
    p.polygon(torso, coat)
    p.polygon(
        [
            (x + 0.06 * m, y - 0.84 * m),
            (x + 0.25 * m, y - 0.84 * m),
            (x + 0.27 * m, y - 1.46 * m),
            (x + 0.08 * m, y - 1.46 * m),
        ],
        shade(coat, 0.82),
    )
    _bar(p, (x - 0.25 * m, y - 0.95 * m), (x + 0.25 * m, y - 0.95 * m), 0.08 * m, belt)
    _bar(
        p,
        (x - 0.28 * m, y - 1.42 * m),
        (x - 0.3 * m - stride * 0.6 * m, y - 0.9 * m),
        0.13 * m,
        shade(coat, 0.95),
    )
    _bar(p, (x + 0.28 * m, y - 1.42 * m), (x + 0.3 * m, y - 0.95 * m), 0.13 * m, shade(coat, 0.78))
    p.blob(x - 0.12 * m, y - 1.74 * m, x + 0.12 * m, y - 1.46 * m, SKIN)
    if hat == "helmet":
        p.blob(x - 0.19 * m, y - 1.84 * m, x + 0.19 * m, y - 1.6 * m, HELMET)
        _bar(
            p,
            (x - 0.21 * m, y - 1.64 * m),
            (x + 0.21 * m, y - 1.64 * m),
            0.05 * m,
            shade(HELMET, 0.7),
        )
    else:
        p.polygon(
            [
                (x - 0.16 * m, y - 1.68 * m),
                (x + 0.16 * m, y - 1.68 * m),
                (x + 0.2 * m, y - 1.86 * m),
                (x - 0.2 * m, y - 1.86 * m),
            ],
            shade(coat, 0.7),
        )
        _bar(p, (x - 0.16 * m, y - 1.68 * m), (x + 0.2 * m, y - 1.66 * m), 0.06 * m, (24, 24, 26))
        _bar(p, (x - 0.18 * m, y - 1.72 * m), (x + 0.18 * m, y - 1.72 * m), 0.04 * m, STRIPE_RED)
    if rifle == "shoulder":
        _bar(p, (x + 0.3 * m, y - 0.98 * m), (x + 0.4 * m, y - 2.1 * m), 0.08 * m, STOCK)
        _bar(p, (x + 0.37 * m, y - 1.75 * m), (x + 0.4 * m, y - 2.1 * m), 0.05 * m, (60, 62, 66))
    elif rifle == "grounded":
        _bar(p, (x + 0.36 * m, y), (x + 0.37 * m, y - 1.3 * m), 0.08 * m, STOCK)
        _bar(
            p, (x + 0.37 * m, y - 1.0 * m), (x + 0.37 * m, y - 1.55 * m), 0.04 * m, (180, 184, 190)
        )


def _sentry_box(
    p: Painter, f: Frame, u: float, v: float, way: str = "-v", sentry: bool = True
) -> None:
    """A sentry box 1.1 m square and 2.3 m to its eaves at (u, v), painted in slanting red and
    white bands under a little hipped roof, open on the side facing `way` (-v or +u), a sentry
    standing in its doorway with his rifle grounded."""
    h = 0.55
    u0, u1, v0, v1 = u - h, u + h, v - h, v + h
    _box(
        p,
        f,
        (u0 - 0.08, u1 + 0.08),
        (v0 - 0.08, v1 + 0.08),
        (0, 0.15),
        (170, 166, 156),
        (190, 186, 176),
    )
    _box(p, f, (u0, u1), (v0, v1), (0.15, 2.3), STRIPE_WHITE, None, 0.6)
    lit, side = Face(f, u0, v0, True), Face(f, u1, v0, False)
    for face in (lit, side):
        _stripes(p, face, (0.0, 2 * h), (0.15, 2.3), 0.3)
    door = lit if way == "-v" else side
    _flat_on(
        p,
        door,
        [(0.2, 0.15), (0.9, 0.15), (0.9, 1.95), (0.55, 2.1), (0.2, 1.95)],
        (40, 36, 36),
        0.02,
    )
    _hip_roof(p, f, (u0, u1), (v0, v1), 2.3, 0.55, (64, 74, 46), 0.14)
    if sentry:
        if way == "-v":
            _soldier(p, f, u, v0 - 0.25, rifle="grounded")
        else:
            _soldier(p, f, u1 + 0.25, v, rifle="grounded")


def _barrier(p: Painter, f: Frame, at: Local, length: float) -> None:
    """A barrier across a gateway along local metres `at`: a post with a counterweight and a
    boom `length` long banded red and white, resting in a fork at its far end."""
    _block(p, f, at, (length - 0.1, length + 0.1), (-0.1, 0.1), (0, 0.92), STRIPE_WHITE, None, 0.6)
    _rod3(p, f, at(length - 0.12, 0, 0.92), at(length - 0.2, 0, 1.12), 0.05, IRON)
    _rod3(p, f, at(length + 0.12, 0, 0.92), at(length + 0.2, 0, 1.12), 0.05, IRON)
    _block(p, f, at, (-0.9, -0.25), (-0.16, 0.16), (0.82, 1.2), (70, 72, 76), (90, 92, 96), 0.6)
    _block(p, f, at, (-0.18, 0.18), (-0.18, 0.18), (0, 1.15), (90, 92, 96), (120, 122, 126), 0.6)
    pieces = max(2, round(length / 0.5))
    for k in range(pieces):
        a0 = -0.25 + (length + 0.25) * k / pieces
        a1 = -0.25 + (length + 0.25) * (k + 1) / pieces
        _rod3(p, f, at(a0, 0, 1.02), at(a1, 0, 1.02), 0.13, STRIPE_RED if k % 2 else STRIPE_WHITE)


def _flagpole(
    p: Painter,
    f: Frame,
    foot: Vec,
    high: float,
    long: float,
    tall: float,
    colour: RGB = MILITARY_FLAG,
) -> None:
    """A white flagpole `high` metres tall standing on `foot`, a gilt ball on top and a flag
    `long` by `tall` metres flying from it."""
    top = _plus(foot, (0, 0, 1), high)
    _cylinder(p, f, foot, top, 0.07, POLE, r1=0.045, steps=8)
    _turned3(p, f, top, [(0.0, 0.1), (0.2, 0.1)], BRASS)
    _flag(p, f, _plus(top, (0, 0, 1), -0.1), long, tall, colour)


def _gabion(p: Painter, f: Frame, u: float, v: float, z: float = 0.0, high: float = 1.0) -> None:
    """A gabion standing at (u, v): a basket of woven withies 0.9 m round heaped with earth."""
    _cylinder(p, f, (u, v, z), (u, v, z + high), 0.45, GABION, cap=SPOIL, steps=12)
    for k in np.arange(0.12, 0.95, 0.16):
        arc = [
            (u + 0.46 * math.cos(t), v + 0.46 * math.sin(t), z + high * k)
            for t in np.linspace(math.radians(100), math.radians(350), 9)
        ]
        for q0, q1 in pairwise(arc):
            _rod3(p, f, q0, q1, 0.04, shade(GABION, 0.72))
    top = (u, v, z + high)
    x, y = f.at(*top)
    p.blob(x - 0.36 * M, y - 0.32 * M, x + 0.36 * M, y + 0.05 * M, shade(SPOIL, 1.1))


def _sandbags(
    p: Painter, f: Frame, at: Local, a: tuple[float, float], z: float, layers: int = 2
) -> None:
    """Sandbags laid along local metres `at` from `a[0]` to `a[1]`, `layers` deep and staggered,
    their tops `z` up the first."""
    for layer in range(layers):
        start = a[0] + (0.31 if layer % 2 else 0.0)
        for b in np.arange(start, a[1] - 0.5, 0.62):
            zz = z + layer * 0.2
            _block(
                p,
                f,
                at,
                (b, b + 0.6),
                (-0.18, 0.18),
                (zz, zz + 0.21),
                SANDBAG,
                shade(SANDBAG, 1.1),
                0.62,
            )


def _palisade(
    p: Painter, f: Frame, a: tuple[float, float], b: tuple[float, float], high: float
) -> None:
    """A palisade of pointed logs `high` metres tall from `a` to `b` on the ground, with a rail
    pinning them half way up."""
    length = math.dist(a, b)
    logs = max(2, round(length / 0.36))
    du, dv = (b[0] - a[0]) / length, (b[1] - a[1]) / length

    def at(t: float, z: float) -> Vec:
        return a[0] + du * t, a[1] + dv * t, z

    rng = random.Random(round(a[0] * 7 + a[1] * 13))
    for k in range(logs):
        t0, t1 = length * k / logs, length * (k + 1) / logs
        top = high + rng.uniform(-0.15, 0.15)
        tone = 0.88 + 0.16 * rng.random()
        log = [at(t0, 0), at(t1, 0), at(t1, top), at((t0 + t1) / 2, top + 0.42), at(t0, top)]
        n = _normal(log)
        if _dot(n, TOWARDS) < 0:
            n = (-n[0], -n[1], -n[2])
        colour = shade(PALISADE, _tone(n) * tone)
        p.polygon([f.at(*q) for q in log], colour, shade(colour, 0.7))
    for z in (0.7, high - 0.6):
        _rod3(p, f, at(0, z), at(length, z), 0.16, shade(PALISADE, 0.7))


def _stones(p: Painter, face: Face, length: float, z0: float, z1: float, seed: int) -> None:
    """Rough fieldstones showing in a wall from `z0` to `z1` up it along its `length`."""
    rng = random.Random(seed)
    z = z0 + 0.1
    while z < z1 - 0.2:
        s = rng.uniform(0.0, 0.3)
        high = rng.uniform(0.28, 0.42)
        while s < length - 0.2:
            wide = rng.uniform(0.4, 0.8)
            tone = rng.choice((0.86, 0.92, 1.06, 1.12))
            e = min(s + wide, length) - 0.06
            _pane(p, face, s, e, z, min(z + high - 0.06, z1), shade(FIELDSTONE, tone), 0.01)
            s += wide
        z += high


def _blockhouse(p: Painter, f: Frame, u: float, v: float, side: float) -> None:
    """A blockhouse `side` metres square with its left corner at (u, v): a fieldstone storey
    with slit loopholes and a studded door, a storey of squared logs jutting out over it on
    struts with square loopholes, and a hipped roof of olive sheet iron with a stove pipe."""
    u0, u1, v0, v1 = u, u + side, v, v + side
    low = 3.0
    _box(p, f, (u0, u1), (v0, v1), (0, low), FIELDSTONE, None, 0.7)
    lit, flank = Face(f, u0, v0, True), Face(f, u1, v0, False)
    _stones(p, lit, side, 0, low, 1)
    _stones(p, flank, side, 0, low, 2)
    for face in (lit, flank):
        _pane(p, face, 0, side, 0, 0.35, shade(FIELDSTONE, 0.72))
    door = side * 0.5
    _pane(p, lit, door - 0.6, door + 0.6, 0, 2.2, (92, 64, 42))
    for zz in (0.5, 1.6):
        _rod(p, lit, (door - 0.6, zz), (door + 0.6, zz), 0.08, IRON)
    _pane(p, lit, door - 0.75, door + 0.75, 2.2, 2.4, shade(FIELDSTONE, 1.15))
    _box(
        p,
        f,
        (u0 + door - 0.9, u0 + door + 0.9),
        (v0 - 0.7, v0),
        (0, 0.18),
        (168, 162, 150),
        (186, 180, 168),
    )
    for face, spots in ((lit, (1.0, side - 1.2)), (flank, (1.2, side * 0.5, side - 1.2))):
        for s in spots:
            _pane(p, face, s - 0.08, s + 0.08, 1.2, 2.1, DARK)
            _pane(p, face, s - 0.2, s + 0.2, 1.05, 1.2, shade(FIELDSTONE, 1.18))
    for face in (lit, flank):
        _shadow(p, face, 0, side, low - 0.7, low, 0.3)
    jut = 0.5
    for face in (lit, flank):
        for s in np.linspace(0.6, side - 0.6, 4):
            _bar(
                p,
                face.at(s, low - 1.0),
                face.at(s, low, jut),
                0.14 * M,
                face.tone(shade(LOGS, 0.72)),
            )
    up = (low, low + 2.7)
    _box(p, f, (u0 - jut, u1 + jut), (v0 - jut, v1 + jut), up, LOGS, None, 0.7)
    top_lit, top_flank = Face(f, u0 - jut, v0 - jut, True), Face(f, u1 + jut, v0 - jut, False)
    wide = side + 2 * jut
    for face in (top_lit, top_flank):
        for zz in np.arange(up[0] + 0.3, up[1], 0.3):
            _rod(p, face, (0, zz), (wide, zz), 0.05, shade(LOGS, 0.68))
        for s in np.linspace(1.1, wide - 1.1, 4):
            _pane(p, face, s - 0.18, s + 0.18, up[0] + 1.1, up[0] + 1.5, DARK)
            _pane(p, face, s - 0.3, s - 0.18, up[0] + 1.0, up[0] + 1.6, SHUTTER)
    for zz in np.arange(up[0] + 0.15, up[1], 0.3):
        x, y = f.at(u1 + jut + 0.12, v0 - jut - 0.12, zz)
        p.blob(x - 0.13 * M, y - 0.11 * M, x + 0.13 * M, y + 0.11 * M, shade(LOGS, 1.12))
    _hip_roof(p, f, (u0 - jut, u1 + jut), (v0 - jut, v1 + jut), up[1], 2.3, ARMY_ROOF, 0.35, 0.55)
    pipe = (u0 + side * 0.7, v0 + side * 0.65, up[1] + 1.4)
    _cylinder(
        p, f, pipe, _plus(pipe, (0, 0, 1), 1.3), 0.13, (60, 60, 64), cap=(30, 30, 32), steps=8
    )


def _signal_mast(p: Painter, f: Frame, u: float, v: float, high: float) -> None:
    """A signal mast `high` metres tall at (u, v), stayed with wires, a yard across it with two
    signal flags hoisted to its ends and the red flag at its head."""
    foot = (u, v, 0.0)
    _box(p, f, (u - 0.4, u + 0.4), (v - 0.4, v + 0.4), (0, 0.3), (164, 158, 146), (182, 176, 164))
    top = (u, v, high)
    for du, dv in ((-2.6, -2.6), (2.6, -2.6), (2.6, 2.6), (-2.6, 2.6)):
        _rod3(p, f, (u + du, v + dv, 0), (u, v, high * 0.72), 0.035, (90, 90, 94))
    _cylinder(p, f, foot, top, 0.1, POLE, r1=0.05, steps=8)
    yard = high * 0.72
    _rod3(p, f, (u - 1.6, v + 1.0, yard), (u + 1.6, v - 1.0, yard), 0.07, (60, 56, 52))
    for end, colour in (
        ((u - 1.55, v + 0.97), (236, 196, 52)),
        ((u + 1.55, v - 0.97), (40, 70, 150)),
    ):
        hoist = (*end, yard - 0.15)
        _flat(
            p,
            f,
            [hoist, _plus(hoist, (0, 0, -0.75)), _plus(hoist, (0.45, 0.45, -0.38))],
            colour,
            0.7,
        )
    _turned3(p, f, top, [(0.0, 0.09), (0.18, 0.09)], BRASS)
    _flag(p, f, _plus(top, (0, 0, 1), -0.1), 1.5, 1.0)


def _tent(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], high: float
) -> None:
    """A ridge tent of khaki canvas from `u` to `v` on the ground, `high` to its ridge, with low
    walls, its door flap open at the end facing the viewer and guy ropes pegged out."""
    u0, u1 = u
    v0, v1 = v
    vc = (v0 + v1) / 2
    _prism(
        p,
        f,
        _straight(0, 0),
        (u0, u1),
        [(-v0, 0), (-v0, 0.55), (-vc, high), (-v1, 0.55), (-v1, 0)],
        CANVAS,
        shade(CANVAS, 1.04),
        0.7,
    )
    door = Face(f, u1, v0, False)
    mid = vc - v0
    _flat_on(p, door, [(mid - 0.55, 0), (mid + 0.55, 0), (mid, high - 0.25)], (52, 46, 40), 0.01)
    _flat_on(
        p,
        door,
        [(mid + 0.55, 0), (mid + 1.1, 0), (mid + 0.1, high - 0.3)],
        shade(CANVAS, 1.1),
        0.02,
    )
    _rod3(p, f, (u1, vc, high), (u1 + 0.25, vc, high + 0.25), 0.06, (90, 70, 50))
    for s in np.linspace(u0 + 1.0, u1 - 1.0, 3):
        _rod3(p, f, (s, v0, 0.55), (s, vc, high), 0.03, shade(CANVAS, 0.86))
    for s in np.linspace(u0 + 0.4, u1 - 0.4, 3):
        _rod3(p, f, (s, v0 - 0.9, 0), (s, v0, 0.55), 0.03, (130, 122, 96))


def _tufts(p: Painter, f: Frame, quad: list[Vec], colour: RGB, seed: int, count: int) -> None:
    """Tufts of grass or clods scattered over the flat patch `quad`, toned by the way it faces,
    a little lighter or darker each."""
    n = _normal(quad)
    if _dot(n, TOWARDS) < 0:
        n = (-n[0], -n[1], -n[2])
    tone = _tone(n)
    rng = random.Random(seed)
    a, b, c, d = quad
    for _ in range(count):
        s, t = rng.random(), rng.random()
        q = tuple(
            (a[i] * (1 - s) + b[i] * s) * (1 - t) + (d[i] * (1 - s) + c[i] * s) * t
            for i in range(3)
        )
        x, y = f.at(*q)
        wide, high = rng.uniform(0.18, 0.4) * M, rng.uniform(0.08, 0.18) * M
        p.blob(
            x - wide,
            y - high,
            x + wide,
            y + high,
            shade(colour, tone * rng.choice((0.88, 0.93, 1.06, 1.1))),
        )


def _trodden(
    p: Painter, f: Frame, path: list[tuple[float, float]], wide: float, colour: RGB
) -> None:
    """A trodden way `wide` metres across along the ground through the points of `path`, its edges
    worn soft."""
    blobs = []
    for (u0, v0), (u1, v1) in pairwise(path):
        steps = max(1, round(math.dist((u0, v0), (u1, v1)) / 0.5))
        for k in range(steps + 1):
            x, y = f.at(u0 + (u1 - u0) * k / steps, v0 + (v1 - v0) * k / steps)
            blobs.append((x - wide * M, y - wide * M / 2, x + wide * M, y + wide * M / 2))
    p.soft(blobs, colour, 0.55, 0.25)


def _campfire(p: Painter, f: Frame, u: float, v: float) -> None:
    """A cooking fire at (u, v): a ring of stones round glowing embers and burning logs, a black
    pot hung from an iron tripod over it and smoke curling up."""
    for t in np.linspace(0, 2 * math.pi, 11)[:-1]:
        x, y = f.at(u + 0.55 * math.cos(t), v + 0.55 * math.sin(t))
        p.blob(
            x - 0.13 * M,
            y - 0.1 * M,
            x + 0.13 * M,
            y + 0.06 * M,
            (130, 126, 118) if math.sin(t) > 0 else (156, 152, 142),
        )
    x, y = f.at(u, v)
    p.blob(x - 0.35 * M, y - 0.16 * M, x + 0.35 * M, y + 0.16 * M, (60, 44, 34))
    p.soft([(x - 0.3 * M, y - 0.3 * M, x + 0.3 * M, y + 0.1 * M)], (250, 150, 50), 1.0, 0.08)
    _rod3(p, f, (u - 0.4, v - 0.1, 0.1), (u + 0.35, v + 0.1, 0.12), 0.1, (84, 58, 40))
    _rod3(p, f, (u - 0.1, v - 0.4, 0.12), (u + 0.1, v + 0.35, 0.1), 0.1, (98, 68, 46))
    p.soft([(x - 0.12 * M, y - 0.5 * M, x + 0.12 * M, y - 0.05 * M)], (255, 220, 120), 1.0, 0.05)
    apex = (u, v, 1.5)
    for t in (0.6, 2.7, 4.8):
        _rod3(p, f, (u + 0.75 * math.cos(t), v + 0.75 * math.sin(t), 0), apex, 0.05, IRON)
    _rod3(p, f, apex, (u, v, 0.95), 0.03, IRON)
    _cylinder(
        p, f, (u, v, 0.55), (u, v, 0.95), 0.24, (40, 40, 42), r1=0.27, cap=(70, 68, 66), steps=10
    )
    x, y = f.at(u, v, 1.0)
    puffs = [
        (x + (dx - r) * M, y - (dy + r) * M, x + (dx + r) * M, y - (dy - r) * M)
        for dx, dy, r in ((0.1, 0.5, 0.3), (0.4, 1.2, 0.42), (0.9, 2.1, 0.55))
    ]
    p.soft(puffs, (214, 212, 210), 0.7, 0.2)


def _woodpile(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], high: float
) -> None:
    """Split logs stacked from `u` to `v`, `high` metres high, running back along v with their
    pale cut ends to the viewer."""
    (u0, u1), (v0, v1) = u, v
    _box(p, f, (u0, u1), (v0, v1), (0, high), (110, 80, 54), (128, 94, 62), 0.7)
    end = Face(f, u0, v0, True)
    rng = random.Random(5)
    for z in np.arange(0.18, high - 0.05, 0.26):
        for s in np.arange(0.16 + (0.1 if round(z * 10) % 2 else 0), u1 - u0 - 0.1, 0.27):
            x, y = end.at(s + rng.uniform(-0.03, 0.03), z)
            r = 0.12 * M
            p.ellipse(
                x - r,
                y - r,
                x + r,
                y + r,
                rng.choice(((196, 160, 112), (210, 176, 128), (184, 146, 100))),
            )
    side = Face(f, u1, v0, False)
    for z in np.arange(0.26, high, 0.26):
        _rod(p, side, (0, z), (v1 - v0, z), 0.04, (78, 56, 38))


def _water_butt(p: Painter, f: Frame, u: float, v: float) -> None:
    """A wooden water butt bound with iron hoops standing at (u, v)."""
    _cylinder(p, f, (u, v, 0), (u, v, 0.95), 0.36, (126, 88, 56), cap=(52, 64, 72), steps=12)
    for z in (0.2, 0.75):
        _rod3(p, f, (u - 0.26, v - 0.26, z), (u + 0.26, v - 0.26, z), 0.05, (60, 56, 54))


def outpost() -> Sprite:
    """A fortified post: a stone blockhouse with a jutting log storey full of loopholes under an
    olive iron roof, inside a palisade of pointed logs at its back and a turfed earth bank topped
    with sandbags at its front; a field gun in a sandbagged pit laid over the bank between
    gabions, a pile of ammunition boxes, a ridge tent, a woodpile, a water butt, a cooking fire
    with a pot on a tripod, a signal mast flying the red flag and two signal flags, soldiers about
    the yard and a striped sentry box and barrier at the gate."""
    p = Painter(38, 40, (19, 26))
    cu, cv = 12.0, 10.0
    f = Frame(-(cu + cv) * M, -(cu - cv) * M / 2)
    _flat(p, f, [(0.4, 0.4, 0), (23.6, 0.4, 0), (23.6, 19.6, 0), (0.4, 19.6, 0)], YARD)
    _tufts(p, f, [(0.6, 0.6, 0), (23.4, 0.6, 0), (23.4, 19.4, 0), (0.6, 19.4, 0)], YARD, 3, 45)
    _trodden(p, f, [(9.2, 0.0), (9.2, 5.0), (8.6, 10.6)], 0.9, shade(YARD, 0.8))
    _trodden(p, f, [(9.2, 5.0), (17.5, 7.0)], 0.6, shade(YARD, 0.85))
    for strip in (
        [(0.6, 15.6, 0), (4.4, 15.6, 0), (4.4, 19.4, 0), (0.6, 19.4, 0)],
        [(12.6, 17.2, 0), (23.4, 17.2, 0), (23.4, 19.4, 0), (12.6, 19.4, 0)],
    ):
        _tufts(p, f, strip, TURF, 11, 40)
    _palisade(p, f, (0.4, 19.6), (23.6, 19.6), 2.9)
    _palisade(p, f, (0.4, 0.6), (0.4, 19.6), 2.9)
    p.glaze([f.at(0.4, 0.6), f.at(1.5, 0.6), f.at(1.5, 19.6), f.at(0.4, 19.6)], (30, 26, 20), 0.25)
    parts: list[tuple[float, Callable[[], None]]] = [
        (_depth((1.4, 9.0, 0)), lambda: _woodpile(p, f, (0.6, 1.8), (6.0, 10.5), 1.3)),
        (_depth((20.5, 16.5, 0)), lambda: _signal_mast(p, f, 20.5, 16.5, 10.0)),
        (_depth((17.0, 14.5, 0)), lambda: _tent(p, f, (15.0, 19.2), (12.8, 16.0), 2.3)),
        (_depth((8.5, 14.5, 0)), lambda: _blockhouse(p, f, 5.0, 11.0, 7.0)),
        (_depth((11.9, 10.4, 0)), lambda: _water_butt(p, f, 11.9, 10.4)),
        (_depth((4.2, 6.2, 0)), lambda: _campfire(p, f, 4.2, 6.2)),
        (_depth((3.4, 5.0, 0)), lambda: _soldier(p, f, 3.3, 5.1, rifle="none")),
        (_depth((5.4, 6.8, 0)), lambda: _soldier(p, f, 5.5, 6.9, rifle="none", hat="cap")),
        (_depth((18.0, 6.8, 0)), lambda: _field_gun(p, f, _facing(18.0, 4.4, "-v"))),
        (_depth((14.5, 4.0, 0)), lambda: _crates(p, f, 12.9, 3.7, (2, 1))),
        (_depth((10.0, 6.5, 0)), lambda: _soldier(p, f, 10.6, 6.6, stride=0.12)),
        (_depth((13.0, 8.8, 0)), lambda: _soldier(p, f, 13.0, 8.8, hat="cap", rifle="none")),
        (_depth((19.6, 7.4, 0)), lambda: _soldier(p, f, 19.6, 7.4, rifle="none")),
        (_depth((15.2, 17.0, 0)), lambda: _soldier(p, f, 15.0, 16.9, rifle="none")),
    ]
    for u in (15.9, 20.1):
        parts.append(
            (
                _depth((u, 4.5, 0)),
                lambda u=u: _sandbags(p, f, _across(u, 0.0), (-6.2, -3.0), 0.0, 3),
            )
        )
    for _, draw in sorted(parts, key=lambda part: part[0]):
        draw()
    bank = [(0.0, 0.0), (1.4, 1.1), (2.0, 1.1), (2.5, 0.0)]
    profile = [(-s, z) for s, z in bank]
    _prism(p, f, _across(23.6, 0.0), (-19.6, -2.5), profile, TURF, SPOIL, 0.75)
    _tufts(
        p, f, [(23.6, 19.4, 0), (23.6, 2.6, 0), (22.2, 2.6, 1.1), (22.2, 19.4, 1.1)], TURF, 7, 90
    )
    _rod3(p, f, (23.65, 19.6, 0), (23.65, 2.5, 0), 0.2, (56, 74, 36))
    _sandbags(p, f, _across(21.95, 0.0), (-19.4, -2.6), 1.1)
    for k, (a0, a1) in enumerate(((0.4, 6.6), (11.0, 23.6))):
        _prism(p, f, _straight(0, 0.4), (a0, a1), profile, TURF, SPOIL, 0.75)
        _tufts(p, f, [(a0, 0.4, 0), (a1, 0.4, 0), (a1, 1.8, 1.1), (a0, 1.8, 1.1)], TURF, 20 + k, 50)
        _rod3(p, f, (a0, 0.35, 0), (a1, 0.35, 0), 0.2, (60, 80, 40))
    for a in ((0.6, 6.4), (11.2, 16.6), (19.4, 23.4)):
        _sandbags(p, f, _straight(0, 2.1), a, 1.1)
    for u in (16.9, 19.1):
        _gabion(p, f, u, 2.1, 1.1, 0.9)
    _sentry_box(p, f, 7.4, 2.3, "+u")
    _barrier(p, f, _straight(7.8, 0.9), 2.8)
    return p.sprite()


ARMY_WALL: RGB = (204, 186, 138)
ARMY_TRIM: RGB = (234, 226, 204)
WALL_STONE: RGB = (176, 162, 126)
COPING: RGB = (214, 206, 186)
PARADE: RGB = (176, 172, 160)
LORRY: RGB = (92, 100, 60)
TYRE: RGB = (36, 36, 38)
CONCRETE: RGB = (178, 176, 168)


def _window(
    p: Painter, face: Face, s: float, z: float, wide: float, high: float, shutters: bool = True
) -> None:
    """A sash window `wide` by `high` metres with its sill `z` up and its middle `s` along a wall:
    a pale surround, glazing bars, a stone sill and olive shutters folded back either side."""
    h = wide / 2
    _pane(p, face, s - h - 0.14, s + h + 0.14, z - 0.05, z + high + 0.2, ARMY_TRIM)
    _pane(p, face, s - h, s + h, z, z + high, GLASS)
    _rod(p, face, (s, z), (s, z + high), 0.07, ARMY_TRIM)
    _rod(p, face, (s - h, z + high * 0.55), (s + h, z + high * 0.55), 0.07, ARMY_TRIM)
    _pane(p, face, s - h + 0.08, s - 0.06, z + high * 0.6, z + high - 0.1, shade(GLASS, 1.35))
    if shutters:
        for side in (-1, 1):
            edge = s + side * (h + 0.16)
            _pane(
                p,
                face,
                min(edge, edge + side * wide * 0.48),
                max(edge, edge + side * wide * 0.48),
                z,
                z + high,
                SHUTTER,
                0.02,
            )
            for zz in np.arange(z + 0.2, z + high, 0.22):
                _rod(
                    p,
                    face,
                    (min(edge, edge + side * wide * 0.48), zz),
                    (max(edge, edge + side * wide * 0.48), zz),
                    0.03,
                    shade(SHUTTER, 0.75),
                    0.03,
                )
    _ledge(p, face, s - h - 0.22, s + h + 0.22, z, 0.14, 0.12, ARMY_TRIM)


def _door(
    p: Painter, face: Face, s: float, wide: float, high: float, colour: RGB = SHUTTER
) -> None:
    """A panelled double door `wide` metres across in a pale surround under a little cornice, a
    lamp on a bracket beside it."""
    h = wide / 2
    _pane(p, face, s - h - 0.25, s + h + 0.25, 0, high + 0.35, ARMY_TRIM)
    _pane(p, face, s - h, s + h, 0, high, colour)
    _rod(p, face, (s, 0), (s, high), 0.05, shade(colour, 0.6))
    for side in (-1, 1):
        a = s + side * h * 0.5
        _pane(p, face, a - h * 0.3, a + h * 0.3, high * 0.55, high * 0.88, shade(colour, 1.15))
        _pane(p, face, a - h * 0.3, a + h * 0.3, high * 0.12, high * 0.45, shade(colour, 1.15))
    _ledge(p, face, s - h - 0.4, s + h + 0.4, high + 0.6, 0.3, 0.25, ARMY_TRIM)
    lamp = face.at(s + h + 0.55, high + 0.1, 0.25)
    _bar(p, face.at(s + h + 0.3, high + 0.25), lamp, 0.05 * M, IRON)
    p.polygon(
        [
            (lamp[0] - 0.12 * M, lamp[1]),
            (lamp[0] + 0.12 * M, lamp[1]),
            (lamp[0] + 0.09 * M, lamp[1] + 0.32 * M),
            (lamp[0] - 0.09 * M, lamp[1] + 0.32 * M),
        ],
        (240, 214, 140),
    )


def _steps(p: Painter, f: Frame, face: Face, s: float, wide: float, count: int) -> None:
    """Stone steps `count` high climbing to a door in a wall, `wide` metres across at `s`."""
    for k in range(count):
        out = 0.35 * (count - k)
        g = face.jut(s - wide / 2, s + wide / 2, out)
        _box(
            p,
            f,
            (g[0], g[1]),
            (g[2], g[3]),
            (0.17 * k, 0.17 * (k + 1)),
            (180, 176, 166),
            (204, 200, 190),
            0.7,
        )


def _chimney(p: Painter, f: Frame, u: float, v: float, foot: float, top: float, wall: RGB) -> None:
    """A rendered chimney stack on a roof at (u, v) from `foot` up to `top`, under a stone cap with
    two pots."""
    _box(p, f, (u - 0.45, u + 0.45), (v - 0.3, v + 0.3), (foot, top), wall, None, 0.7)
    _box(
        p, f, (u - 0.55, u + 0.55), (v - 0.4, v + 0.4), (top, top + 0.2), ARMY_TRIM, ARMY_TRIM, 0.7
    )
    for du in (-0.2, 0.2):
        _cylinder(
            p,
            f,
            (u + du, v, top + 0.2),
            (u + du, v, top + 0.55),
            0.11,
            (150, 90, 66),
            cap=(40, 32, 30),
            steps=8,
        )


def _barracks(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    entrance: str,
    floors: int = 2,
) -> None:
    """A barrack block of `floors` storeys in khaki render on `ground` (u0, u1, v0, v1): a pale
    plinth and string courses, rows of sash windows with olive shutters, a stone-framed double
    door up steps in the middle of its `entrance` side (lit or flank), a cornice and a hipped
    roof of olive sheet iron with chimneys."""
    u0, u1, v0, v1 = ground
    storey = 3.5
    high = 0.7 + storey * floors
    _box(p, f, (u0, u1), (v0, v1), (0, high), ARMY_WALL, None, 0.7)
    faces = ((Face(f, u0, v0, True), u1 - u0), (Face(f, u1, v0, False), v1 - v0))
    for k, (face, length) in enumerate(faces):
        _pane(p, face, 0, length, 0, 0.7, shade(ARMY_TRIM, 0.78))
        _ledge(p, face, 0, length, 0.7, 0.08, 0.1, ARMY_TRIM)
        for fl in range(1, floors):
            _ledge(p, face, 0, length, 0.7 + storey * fl, 0.1, 0.22, ARMY_TRIM)
        for corner in (0.0, length - 0.6):
            _pane(p, face, corner, corner + 0.6, 0.7, high, shade(ARMY_TRIM, 0.95))
        bays = max(1, round((length - 1.2) / 2.3))
        door = (k == 0) == (entrance == "lit")
        middle = bays // 2 if bays % 2 else None
        for b in range(bays):
            s = 0.6 + (length - 1.2) * (b + 0.5) / bays
            for fl in range(floors):
                if (
                    door
                    and fl == 0
                    and (b == middle or (middle is None and abs(s - length / 2) < 1.3))
                ):
                    continue
                _window(p, face, s, 1.0 + storey * fl + 0.45, 0.95, 1.75)
        if door:
            _door(p, face, length / 2, 1.5, 2.6)
            _steps(p, f, face, length / 2, 2.6, 3)
            _pane(p, face, length / 2 - 0.9, length / 2 + 0.9, high - 1.4, high - 0.6, ARMY_TRIM)
            _pane(p, face, length / 2 - 0.7, length / 2 + 0.7, high - 1.3, high - 0.7, STRIPE_RED)
            _pane(p, face, length / 2 - 0.7, length / 2 + 0.7, high - 1.0, high - 0.7, STRIPE_WHITE)
        _ledge(p, face, -0.1, length + 0.1, high, 0.3, 0.35, ARMY_TRIM)
    _hip_roof(p, f, (u0, u1), (v0, v1), high, 3.0, ARMY_ROOF, 0.45, 0.6)
    long_u = u1 - u0 >= v1 - v0
    for t in (0.2, 0.5, 0.8):
        if long_u:
            _chimney(p, f, u0 + (u1 - u0) * t, (v0 + v1) / 2, high + 2.6, high + 4.0, ARMY_WALL)
        else:
            _chimney(p, f, (u0 + u1) / 2, v0 + (v1 - v0) * t, high + 2.6, high + 4.0, ARMY_WALL)


def _wall(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], high: float
) -> None:
    """A stretch of garrison wall of dressed stone on the ground from `u` to `v`, a dark plinth
    at its foot, coursing lines and a pale coping."""
    (u0, u1), (v0, v1) = u, v
    _box(p, f, (u0, u1), (v0, v1), (0, high), WALL_STONE, None, 0.72)
    long_u = u1 - u0 >= v1 - v0
    face = Face(f, u0, v0, True) if long_u else Face(f, u1, v0, False)
    length = (u1 - u0) if long_u else (v1 - v0)
    _pane(p, face, 0, length, 0, 0.45, shade(WALL_STONE, 0.78))
    for z in np.arange(0.95, high - 0.2, 0.5):
        _rod(p, face, (0, z), (length, z), 0.03, shade(WALL_STONE, 0.86))
    _box(
        p,
        f,
        (u0 - 0.1, u1 + 0.1),
        (v0 - 0.1, v1 + 0.1),
        (high, high + 0.22),
        COPING,
        shade(COPING, 1.05),
        0.72,
    )


def _bastion(
    p: Painter, f: Frame, corner: tuple[float, float], out: tuple[int, int], high: float
) -> None:
    """An arrow-headed bastion at the `corner` of the walls, pointing `out` (each of u and v -1 or
    1): flanks of dressed stone standing out from the walls, faces meeting in a salient, a pale
    coping and a turfed rampart walk."""
    cu, cv = corner
    su, sv = out
    plan = [(-1.2, 0.0), (-1.2, 1.6), (2.4, 2.4), (1.6, -1.2), (0.0, -1.2)]
    ring = [(cu + su * a, cv + sv * b) for a, b in plan]
    if su * sv < 0:
        ring = ring[::-1]
    sides = list(zip(ring, ring[1:] + ring[:1], strict=True))
    faces = [
        ([(a[0], a[1], 0.0), (b[0], b[1], 0.0), (b[0], b[1], high), (a[0], a[1], high)], WALL_STONE)
        for a, b in sides
    ]
    faces.append(([(q[0], q[1], high) for q in ring], TURF))
    _solid(p, f, faces, 0.72)
    for a, b in sides:
        wall = [(a[0], a[1], 0.0), (b[0], b[1], 0.0), (b[0], b[1], 0.5), (a[0], a[1], 0.5)]
        n = _normal(wall)
        mid = ((a[0] + b[0]) / 2 - cu, (a[1] + b[1]) / 2 - cv, 0)
        if _dot(n, mid) < 0:
            n = (-n[0], -n[1], -n[2])
        if _dot(n, TOWARDS) > 0:
            _flat(p, f, wall, shade(WALL_STONE, _tone(n) * 0.78))
            for z in np.arange(0.95, high - 0.2, 0.5):
                _rod3(
                    p, f, (a[0], a[1], z), (b[0], b[1], z), 0.03, shade(WALL_STONE, _tone(n) * 0.86)
                )
            _rod3(
                p,
                f,
                (a[0], a[1], high + 0.1),
                (b[0], b[1], high + 0.1),
                0.24,
                shade(COPING, _tone(n)),
            )


def _magazine(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], high: float
) -> None:
    """An earth-covered magazine running back from `v[0]`: a vault heaped with turf, its concrete
    headwall facing the viewer with wing walls, a steel door painted olive, a red danger board and
    a lightning rod."""
    (u0, u1), (v0, v1) = u, v
    mid = (u0 + u1) / 2
    half = (u1 - u0) / 2
    arch = [(mid + half * math.cos(t), high * math.sin(t)) for t in np.linspace(math.pi, 0, 13)]
    _prism(
        p,
        f,
        _across(0, 0),
        (-v1, -v0 - 0.4),
        [(s, z) for s, z in arch] + [(u1, 0.0)],
        TURF,
        TURF,
        0.8,
    )
    _tufts(
        p,
        f,
        [
            (u0 + 0.3, v0 + 0.5, high * 0.5),
            (u1, v0 + 0.5, high * 0.5),
            (u1, v1, high * 0.5),
            (u0 + 0.3, v1, high * 0.5),
        ],
        TURF,
        31,
        40,
    )
    head = Face(f, u0 - 0.6, v0, True)
    wide = u1 - u0 + 1.2
    _box(
        p,
        f,
        (u0 - 0.6, u1 + 0.6),
        (v0, v0 + 0.5),
        (0, high + 0.5),
        CONCRETE,
        shade(CONCRETE, 1.05),
        0.7,
    )
    for side in (u0 - 0.6, u1 + 0.1):
        _box(
            p, f, (side, side + 0.5), (v0 - 1.6, v0), (0, 1.4), CONCRETE, shade(CONCRETE, 1.05), 0.7
        )
    _pane(p, head, wide / 2 - 0.9, wide / 2 + 0.9, 0, 2.3, (82, 94, 58))
    _rod(p, head, (wide / 2, 0), (wide / 2, 2.3), 0.05, (50, 58, 36))
    for z in (0.5, 1.2, 1.9):
        _rod(p, head, (wide / 2 - 0.9, z), (wide / 2 + 0.9, z), 0.05, (66, 76, 46))
    _pane(p, head, wide / 2 - 0.45, wide / 2 + 0.45, 2.6, 3.2, STRIPE_RED)
    _pane(p, head, wide / 2 - 0.25, wide / 2 + 0.25, 2.75, 3.05, STRIPE_WHITE)
    rod = (mid, v0 + 0.25, high + 0.5)
    _rod3(p, f, rod, _plus(rod, (0, 0, 1), 2.2), 0.05, (120, 90, 60))


def _water_tower(p: Painter, f: Frame, u: float, v: float, high: float) -> None:
    """A steel water tank on four braced legs `high` metres up at (u, v), painted olive, under a
    low conical roof, a ladder climbing to its rim."""
    leg = (70, 74, 64)
    spread, top = 2.0, 1.3
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for k, (a, b) in enumerate(corners):
        foot = (u + a * spread, v + b * spread, 0)
        head = (u + a * top, v + b * top, high)
        if (a, b) == (1, -1):
            continue
        _rod3(p, f, foot, head, 0.16, shade(leg, 0.8 if k == 2 else 1.0))
    for z0, z1 in ((0.4, high * 0.5), (high * 0.5, high)):
        for (a0, b0), (a1, b1) in ((corners[0], corners[1]), (corners[1], corners[2])):
            k0, k1 = spread + (top - spread) * z0 / high, spread + (top - spread) * z1 / high
            _rod3(p, f, (u + a0 * k0, v + b0 * k0, z0), (u + a1 * k1, v + b1 * k1, z1), 0.05, leg)
            _rod3(p, f, (u + a1 * k0, v + b1 * k0, z0), (u + a0 * k1, v + b0 * k1, z1), 0.05, leg)
    _rod3(p, f, (u + spread, v - spread, 0), (u + top, v - top, high), 0.16, leg)
    _box(
        p,
        f,
        (u - 1.9, u + 1.9),
        (v - 1.9, v + 1.9),
        (high - 0.25, high),
        (90, 94, 84),
        (110, 114, 104),
        0.7,
    )
    _cylinder(
        p,
        f,
        (u, v, high),
        (u, v, high + 2.8),
        1.75,
        (112, 120, 80),
        cap=(112, 120, 80),
        steps=20,
        gloss=0.1,
    )
    for z in (high + 0.9, high + 1.85):
        _rod3(p, f, (u - 1.24, v - 1.24, z), (u + 1.24, v - 1.24, z + 0.01), 0.05, (84, 90, 60))
    _turned3(p, f, (u, v, high + 2.8), [(0.0, 1.9), (0.9, 0.15), (1.1, 0.0)], ARMY_ROOF)
    for s in (-0.25, 0.25):
        _rod3(
            p,
            f,
            (u + 1.7 + s * 0.2, v - 0.6 + s, high),
            (u + 1.7 + s * 0.2, v - 0.6 + s, high + 2.8),
            0.04,
            IRON,
        )


def _lorry(p: Painter, f: Frame, at: Local) -> None:
    """An army lorry pointing `a` along local metres `at`: a cab with a windscreen behind a long
    bonnet and grille, a timber bed under a canvas tilt on hoops, and four wheels with heavy
    tyres."""
    parts: list[tuple[float, Callable[[], None]]] = []

    def add(centre: Vec, draw: Callable[[], None]) -> None:
        parts.append((_depth(centre), draw))

    for a in (-2.0, 2.1):
        for s in (-0.95, 0.95):
            add(
                at(a, s * 1.3, 0.5),
                lambda a=a, s=s: _cylinder(
                    p,
                    f,
                    at(a, s, 0.5),
                    at(a, s + (0.32 if s > 0 else -0.32), 0.5),
                    0.5,
                    TYRE,
                    cap=(70, 74, 60),
                    steps=14,
                ),
            )
    add(
        at(0, 0, 0.8),
        lambda: _block(p, f, at, (-3.3, 3.2), (-0.9, 0.9), (0.55, 0.95), (40, 42, 40), None, 0.7),
    )
    add(at(-1.1, 0, 2.0), lambda: _tilt(p, f, at))
    add(at(2.6, 0, 1.4), lambda: _cab(p, f, at))
    for _, draw in sorted(parts, key=lambda part: part[0]):
        draw()


def _tilt(p: Painter, f: Frame, at: Local) -> None:
    _block(
        p,
        f,
        at,
        (-3.35, 1.05),
        (-1.15, 1.15),
        (0.95, 1.6),
        shade(LORRY, 0.9),
        shade(LORRY, 0.8),
        0.7,
    )
    hoop = [
        (-1.15, 1.6),
        (-1.15, 2.5),
        (-0.85, 2.85),
        (0.0, 3.0),
        (0.85, 2.85),
        (1.15, 2.5),
        (1.15, 1.6),
    ]
    _prism(p, f, at, (-3.35, 1.0), [(s, z) for s, z in hoop], CANVAS, shade(CANVAS, 0.95), 0.72)
    for a in (-2.3, -1.2, -0.1):
        _rod3(p, f, at(a, 1.17, 1.6), at(a, 1.17, 2.5), 0.05, shade(CANVAS, 0.8))
    for a0, a1 in ((-3.3, -2.4),):
        _rod3(p, f, at(a0, 1.17, 1.8), at(a1, 1.17, 1.8), 0.04, shade(CANVAS, 0.8))


def _cab(p: Painter, f: Frame, at: Local) -> None:
    _block(p, f, at, (1.05, 2.4), (-1.1, 1.1), (0.95, 2.55), LORRY, shade(LORRY, 1.1), 0.7)
    _block(p, f, at, (2.4, 3.4), (-0.75, 0.75), (0.95, 1.85), LORRY, shade(LORRY, 1.12), 0.7)
    _block(p, f, at, (3.38, 3.45), (-0.7, 0.7), (1.0, 1.75), (60, 62, 56), None, 0.7)
    for s in (-0.55, 0.55):
        _block(
            p,
            f,
            at,
            (2.2, 3.4),
            (s - 0.32, s + 0.32),
            (0.85, 1.05),
            shade(LORRY, 0.85),
            shade(LORRY, 0.95),
            0.7,
        )
    _flat(
        p,
        f,
        [at(2.41, -0.95, 1.95), at(2.41, 0.95, 1.95), at(2.41, 0.95, 2.4), at(2.41, -0.95, 2.4)],
        (84, 104, 118),
    )
    _flat(
        p,
        f,
        [at(1.3, 1.11, 1.85), at(2.2, 1.11, 1.85), at(2.2, 1.11, 2.35), at(1.3, 1.11, 2.35)],
        (84, 104, 118),
    )
    for s in (-0.5, 0.5):
        x, y = f.at(*at(3.46, s, 1.55))
        p.blob(x - 0.12 * M, y - 0.1 * M, x + 0.12 * M, y + 0.1 * M, (236, 230, 200))
    for k in range(4):
        _rod3(
            p, f, at(3.46, -0.6 + 0.4 * k, 1.05), at(3.46, -0.6 + 0.4 * k, 1.7), 0.04, (40, 42, 38)
        )


def _parade(p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float]) -> None:
    """A parade ground of rolled gravel from `u` to `v`, edged in stone, with white lines marking
    where the ranks fall in."""
    (u0, u1), (v0, v1) = u, v
    _flat(
        p,
        f,
        [
            (u0 - 0.3, v0 - 0.3, 0),
            (u1 + 0.3, v0 - 0.3, 0),
            (u1 + 0.3, v1 + 0.3, 0),
            (u0 - 0.3, v1 + 0.3, 0),
        ],
        shade(PARADE, 0.82),
    )
    _flat(p, f, [(u0, v0, 0), (u1, v0, 0), (u1, v1, 0), (u0, v1, 0)], PARADE)
    _tufts(p, f, [(u0, v0, 0), (u1, v0, 0), (u1, v1, 0), (u0, v1, 0)], PARADE, 41, 30)
    for vv in np.arange(v0 + 1.5, v1 - 0.5, 1.2):
        _rod3(p, f, (u0 + 1.0, vv, 0), (u0 + 1.6, vv, 0), 0.08, (236, 234, 226))


def _squad(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    ranks: int,
    files: int,
    stride: float,
    rifle: str = "shoulder",
) -> None:
    """A squad of soldiers in `ranks` ranks of `files` from (u, v), marching in step along u with
    rifles at the shoulder, or standing still with them as `rifle` says."""
    spots = [(u + 1.1 * k, v + 1.15 * r) for r in range(ranks) for k in range(files)]
    for su, sv in sorted(spots, key=lambda q: q[0] - q[1]):
        _soldier(p, f, su, sv, stride=stride, rifle=rifle)


def base() -> Sprite:
    """A garrison: walls of dressed stone with arrow-headed bastions at their corners round a
    parade ground where a squad drills under the eye of its sergeant and the red flag; a long
    two-storey barrack block and a second one at right angles to it in khaki render under olive
    iron roofs, an earth-covered magazine, a steel water tower, army lorries under canvas and a
    field gun in the park, a sentry on a bastion, and at the gate stone piers, a guardroom, a
    striped sentry box and a barrier."""
    p = Painter(52, 56, (26, 36))
    cu, cv = 16.0, 13.5
    f = Frame(-(cu + cv) * M, -(cu - cv) * M / 2)
    lo_u, hi_u, lo_v, hi_v = 2.5, 29.5, 2.5, 24.5
    wall = 2.3
    _flat(p, f, [(lo_u, lo_v, 0), (hi_u, lo_v, 0), (hi_u, hi_v, 0), (lo_u, hi_v, 0)], YARD)
    _tufts(p, f, [(lo_u, lo_v, 0), (hi_u, lo_v, 0), (hi_u, hi_v, 0), (lo_u, hi_v, 0)], YARD, 51, 60)
    _trodden(p, f, [(17.5, 0.0), (17.5, 6.0)], 1.4, shade(YARD, 0.86))
    _parade(p, f, (11.0, 21.4), (6.8, 16.0))
    _bastion(p, f, (lo_u, hi_v), (-1, 1), wall + 0.4)
    _wall(p, f, (lo_u, hi_u), (hi_v - 0.3, hi_v + 0.3), wall)
    _wall(p, f, (lo_u - 0.3, lo_u + 0.3), (lo_v, hi_v), wall)
    _bastion(p, f, (hi_u, hi_v), (1, 1), wall + 0.4)
    parts: list[tuple[float, Callable[[], None]]] = [
        (_depth((3.4, 22.4, 0)), lambda: _water_tower(p, f, 4.6, 22.0, 10.0)),
        (_depth((13.5, 21.3, 0)), lambda: _barracks(p, f, (7.5, 22.0, 18.6, 24.0), "lit")),
        (_depth((6.0, 11.0, 0)), lambda: _barracks(p, f, (3.0, 8.4, 5.6, 16.4), "flank")),
        (_depth((26.0, 21.5, 0)), lambda: _magazine(p, f, (24.0, 28.6), (19.6, 24.0), 2.8)),
        (_depth((11.0, 17.0, 0)), lambda: _flagpole(p, f, (10.4, 17.2, 0.0), 9.0, 1.6, 1.05)),
        (_depth((25.7, 12.6, 0)), lambda: _lorry(p, f, _facing(25.7, 12.6, "+u"))),
        (_depth((25.7, 9.0, 0)), lambda: _lorry(p, f, _facing(25.7, 9.0, "+u"))),
        (_depth((25.6, 16.2, 0)), lambda: _field_gun(p, f, _facing(25.2, 16.2, "+u"))),
        (_depth((13.0, 10.0, 0)), lambda: _squad(p, f, 13.0, 9.0, 3, 6, 0.14)),
        (_depth((20.6, 12.8, 0)), lambda: _soldier(p, f, 20.6, 12.8, hat="cap", rifle="none")),
        (_depth((9.8, 8.0, 0)), lambda: _soldier(p, f, 9.6, 8.0, rifle="none", stride=0.1)),
        (_depth((15.0, 17.6, 0)), lambda: _soldier(p, f, 15.0, 17.4, hat="cap", rifle="none")),
    ]
    for _, draw in sorted(parts, key=lambda part: part[0]):
        draw()
    _bastion(p, f, (lo_u, lo_v), (-1, -1), wall + 0.4)
    _wall(p, f, (lo_u, 15.2), (lo_v - 0.3, lo_v + 0.3), wall)
    _guardroom(p, f, (20.4, 25.6), (1.9, 6.0))
    _wall(p, f, (25.6, hi_u), (lo_v - 0.3, lo_v + 0.3), wall)
    _wall(p, f, (hi_u - 0.3, hi_u + 0.3), (lo_v, hi_v), wall)
    _bastion(p, f, (hi_u, lo_v), (1, -1), wall + 0.4)
    _soldier(p, f, hi_u + 1.0, lo_v - 1.0, z=wall + 0.4)
    for pu in (14.9, 19.7):
        _gate_pier(p, f, pu, lo_v, wall + 1.0)
    _sentry_box(p, f, 13.6, 1.3, "+u")
    _barrier(p, f, _straight(15.8, 1.1), 3.6)
    return p.sprite()


def _gate_pier(p: Painter, f: Frame, u: float, v: float, high: float) -> None:
    """A square stone gate pier 0.9 m a side standing at (u, v), with a moulded cap and a ball."""
    _box(
        p,
        f,
        (u - 0.45, u + 0.45),
        (v - 0.45, v + 0.45),
        (0, high),
        shade(WALL_STONE, 1.04),
        None,
        0.72,
    )
    _box(
        p,
        f,
        (u - 0.58, u + 0.58),
        (v - 0.58, v + 0.58),
        (high, high + 0.25),
        COPING,
        shade(COPING, 1.05),
        0.72,
    )
    _turned3(
        p,
        f,
        (u, v, high + 0.25),
        [(0.0, 0.12), (0.12, 0.12), (0.2, 0.3), (0.45, 0.34), (0.68, 0.24), (0.8, 0.0)],
        COPING,
    )


def _guardroom(p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The guardroom beside the gate: a one-storey lodge in khaki render under an olive hipped
    roof, a door and windows facing the road, a lamp and a notice board."""
    (u0, u1), (v0, v1) = u, v
    high = 3.6
    _box(p, f, (u0, u1), (v0, v1), (0, high), ARMY_WALL, None, 0.7)
    lit, flank = Face(f, u0, v0, True), Face(f, u1, v0, False)
    for face, length in ((lit, u1 - u0), (flank, v1 - v0)):
        _pane(p, face, 0, length, 0, 0.5, shade(ARMY_TRIM, 0.78))
        _ledge(p, face, -0.1, length + 0.1, high, 0.25, 0.3, ARMY_TRIM)
    _window(p, lit, 1.1, 1.0, 0.9, 1.5, False)
    _door(p, lit, 2.8, 1.0, 2.3)
    _window(p, lit, 4.3, 1.0, 0.9, 1.5, False)
    _window(p, flank, 2.0, 1.0, 0.9, 1.5)
    _hip_roof(p, f, (u0, u1), (v0, v1), high, 2.0, ARMY_ROOF, 0.35, 0.6)
    _chimney(p, f, u0 + 3.6, v0 + 2.4, high + 1.0, high + 2.6, ARMY_WALL)


HQ_STONE: RGB = (222, 212, 188)
HQ_DRESS: RGB = (240, 234, 218)
HQ_ROOF: RGB = (76, 86, 70)
LEADS: RGB = (106, 112, 110)
VERDIGRIS: RGB = (96, 152, 132)
GILT: RGB = (228, 188, 82)
BRONZE: RGB = (86, 102, 84)
LAWN: RGB = (100, 142, 64)
FORECOURT: RGB = (196, 186, 160)
STAFF_CAR: RGB = (30, 32, 36)
CHROME: RGB = (204, 208, 214)
YEW: RGB = (44, 84, 46)


def _rusticated(p: Painter, face: Face, length: float, z0: float, z1: float) -> None:
    """Deep horizontal joints across the rusticated foot of a wall from `z0` to `z1`."""
    for z in np.arange(z0 + 0.55, z1, 0.55):
        _rod(p, face, (0, z), (length, z), 0.07, shade(HQ_STONE, 0.78))


def _hq_window(
    p: Painter, face: Face, s: float, z: float, wide: float, high: float, head: str
) -> None:
    """A tall window of the headquarters `wide` by `high` metres at `s` along a wall with its
    sill `z` up: a stone architrave, glazing bars and a sill, under a round arch with a keystone,
    a pediment or a plain cornice by `head`."""
    h = wide / 2
    if head == "arch":
        _flat_on(
            p,
            face,
            _arched(s - h - 0.2, s + h + 0.2, z - 0.05, z + high - h, h + 0.2),
            HQ_DRESS,
            0.01,
        )
        _flat_on(p, face, _arched(s - h, s + h, z, z + high - h, h), GLASS, 0.02)
        _pane(p, face, s - 0.12, s + 0.12, z + high - 0.05, z + high + 0.3, HQ_DRESS, 0.03)
    else:
        _pane(p, face, s - h - 0.18, s + h + 0.18, z - 0.05, z + high + 0.18, HQ_DRESS, 0.01)
        _pane(p, face, s - h, s + h, z, z + high, GLASS, 0.02)
    _rod(p, face, (s, z), (s, z + high - (h if head == "arch" else 0)), 0.06, HQ_DRESS, 0.03)
    _rod(p, face, (s - h, z + high * 0.55), (s + h, z + high * 0.55), 0.06, HQ_DRESS, 0.03)
    _pane(p, face, s - h + 0.07, s - 0.07, z + high * 0.6, z + high * 0.85, shade(GLASS, 1.4), 0.03)
    _ledge(p, face, s - h - 0.25, s + h + 0.25, z, 0.15, 0.14, HQ_DRESS)
    if head == "pediment":
        top = z + high + 0.25
        _ledge(p, face, s - h - 0.3, s + h + 0.3, top, 0.2, 0.15, HQ_DRESS)
        _flat_on(p, face, [(s - h - 0.3, top), (s + h + 0.3, top), (s, top + 0.55)], HQ_DRESS, 0.2)
    elif head == "cornice":
        _ledge(p, face, s - h - 0.25, s + h + 0.25, z + high + 0.35, 0.18, 0.15, HQ_DRESS)


def _balustrade(p: Painter, f: Frame, a: Vec, b: Vec, high: float = 0.9) -> None:
    """A stone balustrade from `a` to `b`: a plinth, a row of turned balusters and a handrail."""
    length = math.dist(a[:2], b[:2])
    w = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)

    def at(t: float, z: float) -> Vec:
        return a[0] + w[0] * t, a[1] + w[1] * t, a[2] + z

    for t in np.arange(0.15, length, 0.32):
        _rod3(p, f, at(t, 0.15), at(t, high - 0.12), 0.13, shade(HQ_DRESS, 0.92))
    _rod3(p, f, at(0, 0.06), at(length, 0.06), 0.14, shade(HQ_DRESS, 0.85))
    _rod3(p, f, at(0, high - 0.05), at(length, high - 0.05), 0.16, HQ_DRESS)


def _mansard(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    z: float,
    rise: float,
    inset: float,
    dormers: tuple[float, ...],
) -> None:
    """A mansard roof of olive slate over the walls from `u` to `v`, `z` up: steep slopes `rise`
    high stepping `inset` in to a flat top of lead, with dormer windows at each of `dormers`
    along its front slope."""
    (u0, u1), (v0, v1) = u, v
    i = inset
    lo = [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)]
    hi = [
        (u0 + i, v0 + i, z + rise),
        (u1 - i, v0 + i, z + rise),
        (u1 - i, v1 - i, z + rise),
        (u0 + i, v1 - i, z + rise),
    ]
    faces = [([lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]], HQ_ROOF) for k in range(4)]
    faces.append((hi, LEADS))
    _solid(p, f, faces, 0.75)
    for s in np.arange(u0 + i + 0.9, u1 - i, 0.9):
        _rod3(
            p,
            f,
            (s, v0 + i, z + rise + 0.02),
            (s, v1 - i, z + rise + 0.02),
            0.06,
            shade(LEADS, 1.12),
        )
    for k in range(1, 3):
        t = k / 3
        _rod3(
            p,
            f,
            (u0 + i * t, v0 + i * t, z + rise * t),
            (u1 - i * t, v0 + i * t, z + rise * t),
            0.04,
            shade(HQ_ROOF, 0.8),
        )
    for s in dormers:
        _box(
            p,
            f,
            (s - 0.55, s + 0.55),
            (v0 + 0.25, v0 + 0.9),
            (z + 0.3, z + 1.9),
            HQ_DRESS,
            None,
            0.7,
        )
        face = Face(f, s - 0.55, v0 + 0.25, True)
        _flat_on(p, face, _arched(0.25, 0.85, 0.5, 1.25, 0.3), GLASS, 0.01)
        _solid(
            p,
            f,
            [
                (
                    [
                        (s - 0.65, v0 + 0.15, z + 1.9),
                        (s + 0.65, v0 + 0.15, z + 1.9),
                        (s, v0 + 0.15, z + 2.45),
                    ],
                    HQ_DRESS,
                ),
                (
                    [
                        (s + 0.65, v0 + 0.15, z + 1.9),
                        (s + 0.65, v0 + 0.95, z + 1.9),
                        (s, v0 + 0.95, z + 2.45),
                        (s, v0 + 0.15, z + 2.45),
                    ],
                    HQ_ROOF,
                ),
                (
                    [
                        (s - 0.65, v0 + 0.15, z + 1.9),
                        (s - 0.65, v0 + 0.95, z + 1.9),
                        (s, v0 + 0.95, z + 2.45),
                        (s, v0 + 0.15, z + 2.45),
                    ],
                    HQ_ROOF,
                ),
            ],
            0.75,
        )


def _hq_front(
    p: Painter,
    f: Frame,
    face: Face,
    length: float,
    high: float,
    heads: tuple[str, str, str],
    bays: list[float],
) -> None:
    """The dressing of one front of the headquarters `length` long and `high` to its cornice: a
    dark plinth, rusticated ground floor, a string course, three floors of windows at each of
    `bays`, quoins and a deep cornice."""
    _pane(p, face, 0, length, 0, 0.8, shade(HQ_STONE, 0.74))
    _rusticated(p, face, length, 0.8, 4.4)
    _ledge(p, face, 0, length, 4.4, 0.2, 0.3, HQ_DRESS)
    _ledge(p, face, 0, length, 8.4, 0.1, 0.16, HQ_DRESS)
    for s in bays:
        _hq_window(p, face, s, 1.5, 1.1, 2.3, heads[0])
        _hq_window(p, face, s, 5.1, 1.2, 2.4, heads[1])
        _hq_window(p, face, s, 9.1, 1.1, 1.5, heads[2])
    for corner in (0.0, length - 0.7):
        for k, z in enumerate(np.arange(4.4, high - 0.4, 0.55)):
            wide = 0.7 if k % 2 else 0.5
            s0 = corner if corner == 0 else length - wide
            _pane(p, face, s0, s0 + wide, z, z + 0.5, HQ_DRESS, 0.01)
    _ledge(p, face, -0.2, length + 0.2, high, 0.5, 0.6, HQ_DRESS)


def _hq_block(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    step: float,
    heads: tuple[str, str, str],
) -> None:
    """A block of the headquarters from `u` to `v` with its windows `step` metres apart."""
    (u0, u1), (v0, v1) = u, v
    _box(p, f, (u0, u1), (v0, v1), (0, high), HQ_STONE, LEADS, 0.72)
    for face, length in ((Face(f, u0, v0, True), u1 - u0), (Face(f, u1, v0, False), v1 - v0)):
        count = max(1, round((length - 1.4) / step))
        bays = [0.7 + (length - 1.4) * (k + 0.5) / count for k in range(count)]
        _hq_front(p, f, face, length, high, heads, bays)


def _column(p: Painter, f: Frame, u: float, v: float, z0: float, z1: float, r: float) -> None:
    """A stone column `r` round at (u, v) from `z0` to `z1`: a square plinth, a moulded base, a
    fluted shaft swelling a little and a capital under a square abacus."""
    _box(
        p,
        f,
        (u - r - 0.12, u + r + 0.12),
        (v - r - 0.12, v + r + 0.12),
        (z0, z0 + 0.3),
        HQ_DRESS,
        HQ_DRESS,
        0.7,
    )
    _cylinder(p, f, (u, v, z0 + 0.3), (u, v, z0 + 0.5), r + 0.08, HQ_DRESS, steps=14)
    _cylinder(
        p, f, (u, v, z0 + 0.5), (u, v, z1 - 0.6), r, HQ_DRESS, r1=r * 0.86, steps=14, gloss=0.1
    )
    for t in (-0.5, 0.0, 0.5):
        _rod3(
            p,
            f,
            (
                u + r * 0.7 * math.cos(-math.pi / 4 + t),
                v + r * 0.7 * math.sin(-math.pi / 4 + t) - 0.05,
                z0 + 0.6,
            ),
            (
                u + r * 0.62 * math.cos(-math.pi / 4 + t),
                v + r * 0.62 * math.sin(-math.pi / 4 + t) - 0.05,
                z1 - 0.7,
            ),
            0.04,
            shade(HQ_DRESS, 0.86),
        )
    _cylinder(p, f, (u, v, z1 - 0.6), (u, v, z1 - 0.25), r * 0.86, HQ_DRESS, r1=r * 1.15, steps=14)
    _box(
        p,
        f,
        (u - r - 0.15, u + r + 0.15),
        (v - r - 0.15, v + r + 0.15),
        (z1 - 0.25, z1),
        HQ_DRESS,
        HQ_DRESS,
        0.7,
    )


def _emblem(p: Painter, face: Face, s: float, z: float, size: float) -> None:
    """The army's gilt emblem on a wall: a laurel wreath round two crossed swords, under a
    crown, `size` metres across, centred `s` along and `z` up."""
    for side in (-1, 1):
        for k in range(7):
            t = math.radians(-70 + 22 * k)
            cs, cz = s + side * size * 0.42 * math.cos(t), z + size * 0.42 * math.sin(t)
            leaf = [
                (cs + size * 0.07 * math.cos(a), cz + size * 0.05 * math.sin(a))
                for a in np.linspace(0, 2 * math.pi, 7)[:-1]
            ]
            _flat_on(p, face, leaf, GILT, 0.05)
    for side in (-1, 1):
        _rod(
            p,
            face,
            (s - side * size * 0.35, z - size * 0.3),
            (s + side * size * 0.35, z + size * 0.35),
            size * 0.06,
            shade(GILT, 1.1),
            0.06,
        )
        _rod(
            p,
            face,
            (s - side * size * 0.22, z - size * 0.2),
            (s - side * size * 0.12, z - size * 0.3),
            size * 0.06,
            shade(GILT, 0.8),
            0.07,
        )
    crown = [
        (s - size * 0.2, z + size * 0.48),
        (s + size * 0.2, z + size * 0.48),
        (s + size * 0.24, z + size * 0.68),
        (s + size * 0.1, z + size * 0.6),
        (s, z + size * 0.74),
        (s - size * 0.1, z + size * 0.6),
        (s - size * 0.24, z + size * 0.68),
    ]
    _flat_on(p, face, crown, GILT, 0.06)


def _portico(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], columns: int
) -> None:
    """A temple front before the main door from `u` to `v`: a podium up a flight of steps, a row
    of `columns` columns two storeys tall, an entablature and a pediment with the gilt emblem of
    the army in its tympanum."""
    (u0, u1), (v0, v1) = u, v
    podium = 1.4
    for k in range(5):
        out = 0.42 * (5 - k)
        _box(
            p,
            f,
            (u0 + 0.6, u1 - 0.6),
            (v0 - out, v0),
            (podium * k / 5, podium * (k + 1) / 5),
            (196, 190, 176),
            (214, 208, 194),
            0.7,
        )
    _box(p, f, (u0, u1), (v0, v1), (0, podium), HQ_STONE, (214, 208, 194), 0.72)
    top = 9.8
    span = (u1 - u0 - 1.0) / (columns - 1)
    for k in range(columns):
        _column(p, f, u0 + 0.5 + span * k, v0 + 0.55, podium, top, 0.36)
    _box(p, f, (u0 - 0.1, u1 + 0.1), (v0, v1), (top, top + 1.1), HQ_DRESS, HQ_DRESS, 0.72)
    front = Face(f, u0 - 0.1, v0, True)
    _rod(p, front, (0, top + 0.45), (u1 - u0 + 0.2, top + 0.45), 0.06, shade(HQ_DRESS, 0.85))
    for t in np.arange(0.2, u1 - u0, 0.45):
        _pane(p, front, t, t + 0.16, top + 0.62, top + 0.95, shade(HQ_DRESS, 0.85))
    rise = 2.3
    mid = (u0 + u1) / 2
    gable = [(u0 - 0.25, top + 1.1), (mid, top + 1.1 + rise), (u1 + 0.25, top + 1.1)]
    _solid(
        p,
        f,
        [
            ([(a, v0 - 0.15, z) for a, z in gable], HQ_DRESS),
            (
                [
                    (u0 - 0.25, v0 - 0.15, top + 1.1),
                    (mid, v0 - 0.15, top + 1.1 + rise),
                    (mid, v1, top + 1.1 + rise),
                    (u0 - 0.25, v1, top + 1.1),
                ],
                LEADS,
            ),
            (
                [
                    (u1 + 0.25, v0 - 0.15, top + 1.1),
                    (mid, v0 - 0.15, top + 1.1 + rise),
                    (mid, v1, top + 1.1 + rise),
                    (u1 + 0.25, v1, top + 1.1),
                ],
                LEADS,
            ),
            (
                [
                    (u0 - 0.25, v1, top + 1.1),
                    (mid, v1, top + 1.1 + rise),
                    (u1 + 0.25, v1, top + 1.1),
                ],
                HQ_DRESS,
            ),
            (
                [
                    (u0 - 0.25, v0 - 0.15, top + 1.1),
                    (u1 + 0.25, v0 - 0.15, top + 1.1),
                    (u1 + 0.25, v1, top + 1.1),
                    (u0 - 0.25, v1, top + 1.1),
                ],
                HQ_DRESS,
            ),
        ],
        0.72,
    )
    tympanum = Face(f, u0 - 0.25, v0 - 0.15, True)
    w = u1 - u0 + 0.5
    _flat_on(
        p,
        tympanum,
        [(0.45, top + 1.35), (w - 0.45, top + 1.35), (w / 2, top + 1.1 + rise - 0.3)],
        shade(HQ_STONE, 0.9),
        0.01,
    )
    _emblem(p, tympanum, w / 2, top + 1.95, 1.3)
    _line = [
        (u0 - 0.3, v0 - 0.2, top + 1.05),
        (mid, v0 - 0.2, top + 1.15 + rise),
        (u1 + 0.3, v0 - 0.2, top + 1.05),
    ]
    _rod3(p, f, _line[0], _line[1], 0.22, HQ_DRESS)
    _rod3(p, f, _line[1], _line[2], 0.22, shade(HQ_DRESS, 0.95))
    for end in (_line[0], _line[2]):
        _turned3(
            p, f, (end[0], end[1] + 0.2, top + 1.1), [(0.0, 0.18), (0.35, 0.22), (0.6, 0.0)], GILT
        )
    _turned3(p, f, (mid, v0 + 0.1, top + 1.1 + rise), [(0.0, 0.2), (0.45, 0.26), (0.75, 0.0)], GILT)


def _clock_tower(p: Painter, f: Frame, u: float, v: float, foot: float) -> None:
    """The clock tower over the middle of the headquarters at (u, v) from `foot` up: a stone
    shaft with quoins and a gilt-rimmed clock on each face, a cornice with urns at its corners, a
    round drum of arched openings between columns, a ribbed copper dome gone green, a lantern
    with a gilt ball and the flag flying over it all."""
    side = 3.8
    h = side / 2
    top = foot + 7.6
    _box(p, f, (u - h, u + h), (v - h, v + h), (foot, top), HQ_STONE, None, 0.72)
    for face in (Face(f, u - h, v - h, True), Face(f, u + h, v - h, False)):
        _ledge(p, face, -0.05, side + 0.05, foot + 1.6, 0.12, 0.2, HQ_DRESS)
        _flat_on(p, face, _arched(h - 0.45, h + 0.45, foot + 2.1, foot + 3.4, 0.45), GLASS, 0.01)
        _clock(p, face, h, top - 1.75, 1.05)
        for corner in (0.0, side - 0.45):
            _pane(p, face, corner, corner + 0.45, foot + 1.6, top, HQ_DRESS, 0.01)
        _ledge(p, face, -0.25, side + 0.25, top, 0.35, 0.45, HQ_DRESS)
    _box(
        p,
        f,
        (u - h - 0.25, u + h + 0.25),
        (v - h - 0.25, v + h + 0.25),
        (top, top + 0.35),
        HQ_DRESS,
        LEADS,
        0.72,
    )
    for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        _turned3(
            p,
            f,
            (u + du * (h - 0.1), v + dv * (h - 0.1), top + 0.35),
            [(0.0, 0.2), (0.25, 0.28), (0.55, 0.2), (0.8, 0.0)],
            HQ_DRESS,
        )
    base = top + 0.35
    r = 1.55
    _cylinder(p, f, (u, v, base), (u, v, base + 0.35), r + 0.15, HQ_DRESS, steps=20)
    _cylinder(p, f, (u, v, base + 0.35), (u, v, base + 2.5), r, HQ_DRESS, steps=20)
    for t in np.linspace(math.radians(150), math.radians(340), 6):
        cx, cy = u + (r + 0.01) * math.cos(t), v + (r + 0.01) * math.sin(t)
        tx, ty = -math.sin(t) * 0.28, math.cos(t) * 0.28
        _flat(
            p,
            f,
            [
                (cx - tx, cy - ty, base + 0.6),
                (cx + tx, cy + ty, base + 0.6),
                (cx + tx, cy + ty, base + 1.8),
                (cx, cy, base + 2.05),
                (cx - tx, cy - ty, base + 1.8),
            ],
            (44, 42, 46),
        )
    _cylinder(p, f, (u, v, base + 2.5), (u, v, base + 2.8), r + 0.18, HQ_DRESS, steps=20)
    dome = base + 2.8
    profile = [
        (0.0, r + 0.05),
        (0.5, r - 0.05),
        (1.1, r - 0.35),
        (1.7, r - 0.8),
        (2.2, r - 1.25),
        (2.5, 0.35),
    ]
    _turned3(p, f, (u, v, dome), profile, VERDIGRIS)
    for t in np.linspace(math.radians(160), math.radians(330), 5):
        rib = [(u + rr * math.cos(t), v + rr * math.sin(t), dome + hh) for hh, rr in profile]
        for q0, q1 in pairwise(rib):
            _rod3(p, f, q0, q1, 0.06, shade(VERDIGRIS, 1.25))
    lantern = dome + 2.5
    _cylinder(p, f, (u, v, lantern), (u, v, lantern + 0.8), 0.38, HQ_DRESS, steps=12)
    _turned3(p, f, (u, v, lantern + 0.8), [(0.0, 0.46), (0.4, 0.2), (0.55, 0.06)], VERDIGRIS)
    _turned3(
        p, f, (u, v, lantern + 1.35), [(0.0, 0.05), (0.06, 0.18), (0.3, 0.18), (0.36, 0.05)], GILT
    )
    _flagpole(p, f, (u, v, lantern + 1.7), 3.6, 2.4, 1.5)


def _radio_mast(p: Painter, f: Frame, u: float, v: float, foot: float, high: float) -> None:
    """A lattice radio mast `high` metres tall on a roof at (u, v), its three legs braced in a
    zigzag, a red lamp at its head."""
    legs = [
        (u + 0.35 * math.cos(t), v + 0.35 * math.sin(t))
        for t in (math.radians(90), math.radians(210), math.radians(330))
    ]
    steel = (120, 124, 128)
    for lu, lv in legs:
        _rod3(
            p,
            f,
            (lu, lv, foot),
            (u + (lu - u) * 0.25, v + (lv - v) * 0.25, foot + high),
            0.06,
            steel,
        )
    steps = int(high / 0.8)
    for k in range(steps):
        z0, z1 = foot + high * k / steps, foot + high * (k + 1) / steps
        a, b = legs[1], legs[2]
        k0, k1 = 1 - 0.75 * k / steps, 1 - 0.75 * (k + 1) / steps
        q0 = (u + (a[0] - u) * k0, v + (a[1] - v) * k0, z0)
        q1 = (u + (b[0] - u) * k1, v + (b[1] - v) * k1, z1)
        _rod3(
            p,
            f,
            q0 if k % 2 else (u + (b[0] - u) * k0, v + (b[1] - v) * k0, z0),
            q1 if k % 2 else (u + (a[0] - u) * k1, v + (a[1] - v) * k1, z1),
            0.035,
            steel,
        )
    x, y = f.at(u, v, foot + high + 0.1)
    p.blob(x - 0.13 * M, y - 0.13 * M, x + 0.13 * M, y + 0.13 * M, (230, 60, 50))


def _aerial(p: Painter, f: Frame, a: Vec, b: Vec, sag: float) -> None:
    """An aerial wire strung from `a` to `b`, sagging `sag` metres in the middle, with an insulator
    near each end."""
    points = [
        (
            a[0] + (b[0] - a[0]) * t,
            a[1] + (b[1] - a[1]) * t,
            a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t),
        )
        for t in np.linspace(0, 1, 13)
    ]
    for q0, q1 in pairwise(points):
        _rod3(p, f, q0, q1, 0.035, (60, 62, 66))
    for q in (points[1], points[-2]):
        x, y = f.at(*q)
        p.blob(x - 0.08 * M, y - 0.08 * M, x + 0.08 * M, y + 0.08 * M, (236, 232, 220))


def _railings(
    p: Painter,
    f: Frame,
    a: tuple[float, float],
    b: tuple[float, float],
    gap: tuple[float, float] | None = None,
) -> None:
    """Iron railings from `a` to `b` on the ground: a low stone wall, black bars with gilt spear
    heads between rails, and stone piers with caps every few metres; open from `gap[0]` to
    `gap[1]` metres along it if given."""
    length = math.dist(a, b)
    w = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)

    def at(t: float, z: float) -> Vec:
        return a[0] + w[0] * t, a[1] + w[1] * t, z

    spans = [(0.0, length)] if gap is None else [(0.0, gap[0]), (gap[1], length)]
    for t0, t1 in spans:
        if t1 - t0 < 0.3:
            continue
        piers = max(1, round((t1 - t0) / 4.5))
        for k in range(piers):
            s0, s1 = t0 + (t1 - t0) * k / piers, t0 + (t1 - t0) * (k + 1) / piers
            q0, q1 = at(s0, 0), at(s1, 0)
            _box(
                p,
                f,
                (min(q0[0], q1[0]) - 0.2, max(q0[0], q1[0]) + 0.2),
                (min(q0[1], q1[1]) - 0.2, max(q0[1], q1[1]) + 0.2),
                (0, 0.55),
                HQ_STONE,
                HQ_DRESS,
                0.72,
            )
            for t in np.arange(s0 + 0.35, s1 - 0.2, 0.24):
                _rod3(p, f, at(t, 0.55), at(t, 1.95), 0.06, IRON)
                x, y = f.at(*at(t, 2.0))
                p.polygon(
                    [(x - 0.06 * M, y + 0.05 * M), (x + 0.06 * M, y + 0.05 * M), (x, y - 0.14 * M)],
                    GILT,
                )
            for z in (0.75, 1.75):
                _rod3(p, f, at(s0, z), at(s1, z), 0.06, IRON)
        for t in [t0 + (t1 - t0) * k / piers for k in range(piers + 1)]:
            q = at(t, 0)
            _box(
                p,
                f,
                (q[0] - 0.32, q[0] + 0.32),
                (q[1] - 0.32, q[1] + 0.32),
                (0, 2.2),
                HQ_STONE,
                None,
                0.72,
            )
            _box(
                p,
                f,
                (q[0] - 0.42, q[0] + 0.42),
                (q[1] - 0.42, q[1] + 0.42),
                (2.2, 2.45),
                HQ_DRESS,
                HQ_DRESS,
                0.72,
            )


def _gate_piers(p: Painter, f: Frame, u: float, v: float) -> None:
    """A tall stone gate pier at (u, v) with a cornice and a gilt flaming urn on top."""
    _box(p, f, (u - 0.6, u + 0.6), (v - 0.6, v + 0.6), (0, 3.6), HQ_STONE, None, 0.72)
    for face in (Face(f, u - 0.6, v - 0.6, True), Face(f, u + 0.6, v - 0.6, False)):
        _rusticated(p, face, 1.2, 0.0, 3.3)
    _box(p, f, (u - 0.75, u + 0.75), (v - 0.75, v + 0.75), (3.6, 3.95), HQ_DRESS, HQ_DRESS, 0.72)
    _turned3(
        p,
        f,
        (u, v, 3.95),
        [(0.0, 0.25), (0.15, 0.15), (0.4, 0.32), (0.7, 0.28), (0.85, 0.1), (1.25, 0.0)],
        GILT,
    )


def _gate_leaf(p: Painter, f: Frame, hinge: Vec, swing: tuple[float, float], wide: float) -> None:
    """A wrought-iron gate leaf `wide` metres across hung at `hinge` and swung open along `swing`."""

    def at(t: float, z: float) -> Vec:
        return hinge[0] + swing[0] * t, hinge[1] + swing[1] * t, z

    for t in np.arange(0.1, wide, 0.2):
        _rod3(p, f, at(t, 0.1), at(t, 2.3 + 0.25 * math.sin(math.pi * t / wide)), 0.05, IRON)
    for z in (0.3, 1.2, 2.1):
        _rod3(p, f, at(0, z), at(wide, z), 0.07, IRON)
    _rod3(p, f, at(wide * 0.35, 1.5), at(wide * 0.65, 1.5), 0.12, GILT)


def _lodge(p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float]) -> None:
    """A guard lodge of the headquarters: a little stone pavilion with quoins, an arched window,
    a cornice and a pyramid roof of olive slate under a gilt finial."""
    (u0, u1), (v0, v1) = u, v
    high = 3.8
    _box(p, f, (u0, u1), (v0, v1), (0, high), HQ_STONE, None, 0.72)
    for face, length in ((Face(f, u0, v0, True), u1 - u0), (Face(f, u1, v0, False), v1 - v0)):
        _pane(p, face, 0, length, 0, 0.6, shade(HQ_STONE, 0.74))
        _rusticated(p, face, length, 0.6, high - 0.4)
        _flat_on(
            p, face, _arched(length / 2 - 0.65, length / 2 + 0.65, 0.9, 2.4, 0.65), HQ_DRESS, 0.01
        )
        _flat_on(
            p, face, _arched(length / 2 - 0.45, length / 2 + 0.45, 1.0, 2.4, 0.45), GLASS, 0.02
        )
        _ledge(p, face, -0.15, length + 0.15, high, 0.3, 0.4, HQ_DRESS)
    _hip_roof(p, f, (u0, u1), (v0, v1), high, 2.2, HQ_ROOF, 0.3)
    _turned3(
        p,
        f,
        ((u0 + u1) / 2, (v0 + v1) / 2, high + 2.2),
        [(0.0, 0.14), (0.3, 0.14), (0.5, 0.0)],
        GILT,
    )


def _horse_and_rider(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A bronze general on horseback standing on a plinth top at (u, v, z), the horse walking
    along u with a foreleg raised, the rider's sword held up."""

    def at(a: float, h: float, o: float = 0.0) -> tuple[float, float]:
        return f.at(u + a, v - o, z + h)

    lit, dark = shade(BRONZE, 1.15), shade(BRONZE, 0.8)
    for a, o, bend in (
        (-0.55, 0.12, 0.0),
        (0.55, 0.12, 0.0),
        (-0.5, -0.12, 0.0),
        (0.6, -0.12, 0.35),
    ):
        colour = dark if o < 0 else BRONZE
        knee = at(a + bend * 0.5, 0.45 + bend * 0.25, o)
        _bar(p, at(a, 1.05, o), knee, 0.13 * M, colour)
        _bar(p, knee, at(a + bend, 0.0 + bend * 0.5, o), 0.1 * M, colour)
    body = [
        at(0.95 * math.cos(t), 1.3 + 0.32 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 17)[:-1]
    ]
    p.polygon(body, BRONZE)
    p.polygon([at(0.6, 1.45), at(0.95, 1.55), at(1.3, 2.1), at(1.05, 2.25), at(0.65, 1.7)], BRONZE)
    p.polygon([at(1.05, 2.25), at(1.3, 2.1), at(1.62, 1.82), at(1.55, 1.7), at(1.15, 1.92)], lit)
    _bar(p, at(-0.9, 1.45), at(-1.15, 0.85), 0.12 * M, dark)
    _bar(p, at(-0.6, 1.55), at(0.5, 1.6), 0.06 * M, lit)
    p.polygon([at(-0.25, 1.6), at(0.25, 1.6), at(0.2, 2.35), at(-0.2, 2.35)], BRONZE)
    _bar(p, at(-0.05, 1.6), at(0.15, 1.05, 0.15), 0.12 * M, BRONZE)
    x, y = at(0.0, 2.5)
    p.blob(x - 0.13 * M, y - 0.14 * M, x + 0.13 * M, y + 0.14 * M, lit)
    p.polygon([at(-0.25, 2.6), at(0.25, 2.6), at(0.05, 2.78)], dark)
    _bar(p, at(0.15, 2.25), at(0.45, 2.75), 0.09 * M, BRONZE)
    _bar(p, at(0.45, 2.75), at(0.75, 3.55), 0.05 * M, lit)
    _bar(p, at(-0.55, 1.75), at(0.35, 1.95), 0.04 * M, lit)


def _statue(p: Painter, f: Frame, u: float, v: float) -> None:
    """An equestrian statue at (u, v): a moulded granite plinth with a bronze plaque and wreath,
    and the general on horseback on top."""
    stone = (170, 166, 160)
    _box(
        p,
        f,
        (u - 1.5, u + 1.5),
        (v - 0.9, v + 0.9),
        (0, 0.35),
        shade(stone, 0.95),
        shade(stone, 1.05),
        0.7,
    )
    _box(p, f, (u - 1.25, u + 1.25), (v - 0.7, v + 0.7), (0.35, 2.6), stone, None, 0.7)
    _box(
        p,
        f,
        (u - 1.4, u + 1.4),
        (v - 0.85, v + 0.85),
        (2.6, 2.85),
        shade(stone, 1.08),
        shade(stone, 1.1),
        0.7,
    )
    face = Face(f, u - 1.25, v - 0.7, True)
    _pane(p, face, 0.6, 1.9, 1.1, 1.9, BRONZE, 0.01)
    _pane(p, face, 0.7, 1.8, 1.2, 1.8, shade(BRONZE, 1.2), 0.02)
    _horse_and_rider(p, f, u, v, 2.85)


def _cannon(p: Painter, f: Frame, at: Local) -> None:
    """An old bronze cannon kept for show, pointing along `a` of local metres `at`: a tapering
    barrel with a swelling muzzle and a knob at its breech on a timber carriage with two spoked
    wheels and its trail on the ground."""
    wood = (104, 74, 48)
    _wheel(p, f, at, 0.0, -0.6, 0.62, wood, 12)
    _beam(p, f, at(0.4, 0, 0.62), at(-2.0, 0, 0.12), 0.5, 0.3, wood)
    _cylinder(p, f, at(-0.0, -0.6, 0.62), at(0.0, 0.6, 0.62), 0.06, IRON, steps=8)
    _cylinder(
        p,
        f,
        at(-0.75, 0, 0.98),
        at(1.7, 0, 1.05),
        0.2,
        (74, 84, 66),
        r1=0.14,
        cap=(20, 20, 22),
        steps=12,
        gloss=0.3,
    )
    _cylinder(
        p,
        f,
        at(1.55, 0, 1.05),
        at(1.75, 0, 1.05),
        0.19,
        (74, 84, 66),
        cap=(20, 20, 22),
        steps=12,
        gloss=0.3,
    )
    x, y = f.at(*at(-0.9, 0, 0.97))
    p.blob(x - 0.12 * M, y - 0.12 * M, x + 0.12 * M, y + 0.12 * M, (90, 100, 80))
    _wheel(p, f, at, 0.0, 0.6, 0.62, wood, 12)


def _shot(p: Painter, f: Frame, u: float, v: float) -> None:
    """A pyramid of iron cannon balls piled at (u, v)."""
    r = 0.13
    for layer, n in enumerate((3, 2, 1)):
        for i in range(n):
            for j in range(n):
                q = (
                    u + (i - (n - 1) / 2) * 2 * r,
                    v + (j - (n - 1) / 2) * 2 * r,
                    r + layer * r * 1.4,
                )
                x, y = f.at(*q)
                p.blob(x - r * M, y - r * M, x + r * M, y + r * M, (40, 40, 44))
                p.blob(
                    x - r * 0.6 * M,
                    y - r * 0.7 * M,
                    x - r * 0.1 * M,
                    y - r * 0.2 * M,
                    (96, 98, 104),
                )


def _staff_car(p: Painter, f: Frame, at: Local) -> None:
    """A black staff car pointing `a` along local metres `at`: a long bonnet and boot round a
    cabin with its windows, chrome bumpers and lamps, four wheels and a small red pennant on
    its wing."""
    parts: list[tuple[float, Callable[[], None]]] = []
    for a in (-1.45, 1.45):
        for s in (-0.8, 0.8):
            parts.append(
                (
                    _depth(at(a, s * 1.2, 0.36)),
                    lambda a=a, s=s: _cylinder(
                        p,
                        f,
                        at(a, s, 0.36),
                        at(a, s + (0.24 if s > 0 else -0.24), 0.36),
                        0.36,
                        TYRE,
                        cap=CHROME,
                        steps=12,
                    ),
                )
            )

    def body() -> None:
        _block(
            p,
            f,
            at,
            (-2.35, 2.35),
            (-0.85, 0.85),
            (0.32, 0.92),
            STAFF_CAR,
            shade(STAFF_CAR, 1.5),
            0.6,
        )

        def across(a: float, s: float, h: float) -> Vec:
            return at(s, a, h)

        cabin = [(-1.55, 0.92), (-1.15, 1.5), (0.35, 1.5), (0.85, 0.92)]
        _prism(p, f, across, (-0.75, 0.75), cabin, shade(STAFF_CAR, 1.15), STAFF_CAR, 0.6)
        _flat(
            p,
            f,
            [at(-1.4, 0.76, 0.98), at(-1.05, 0.76, 1.42), at(0.3, 0.76, 1.42), at(0.7, 0.76, 0.98)],
            (110, 134, 150),
        )
        _rod3(p, f, at(-0.4, 0.77, 0.98), at(-0.4, 0.77, 1.42), 0.07, STAFF_CAR)
        _rod3(p, f, at(-2.35, 0.86, 0.62), at(2.35, 0.86, 0.62), 0.04, CHROME)
        for a in (-2.4, 2.4):
            _block(p, f, at, (a - 0.06, a + 0.06), (-0.85, 0.85), (0.35, 0.5), CHROME, CHROME, 0.6)
        for s in (-0.55, 0.55):
            x, y = f.at(*at(2.37, s, 0.78))
            p.blob(x - 0.1 * M, y - 0.09 * M, x + 0.1 * M, y + 0.09 * M, (250, 244, 214))
        staff = at(2.0, 0.7, 0.92)
        _rod3(p, f, staff, at(2.0, 0.7, 1.45), 0.03, CHROME)
        _flat(p, f, [at(2.0, 0.7, 1.45), at(1.55, 0.7, 1.33), at(2.0, 0.7, 1.2)], STRIPE_RED, 0.7)

    parts.append((_depth(at(0, 0, 0.8)), body))
    for _, draw in sorted(parts, key=lambda part: part[0]):
        draw()


def _yew(p: Painter, f: Frame, u: float, v: float, high: float) -> None:
    """A clipped yew standing at (u, v), a dark green cone `high` metres tall."""
    _turned3(
        p,
        f,
        (u, v, 0),
        [(0.0, high * 0.3), (high * 0.3, high * 0.28), (high * 0.75, high * 0.14), (high, 0.0)],
        YEW,
    )


def _flowers(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], colour: RGB, seed: int
) -> None:
    """A bed of flowers massed in `colour` from `u` to `v`, edged with clipped box."""
    (u0, u1), (v0, v1) = u, v
    _flat(p, f, [(u0, v0, 0), (u1, v0, 0), (u1, v1, 0), (u0, v1, 0)], (64, 104, 50))
    _flat(
        p,
        f,
        [
            (u0 + 0.3, v0 + 0.3, 0.1),
            (u1 - 0.3, v0 + 0.3, 0.1),
            (u1 - 0.3, v1 - 0.3, 0.1),
            (u0 + 0.3, v1 - 0.3, 0.1),
        ],
        shade(colour, 0.8),
    )
    rng = random.Random(seed)
    for _ in range(int((u1 - u0) * (v1 - v0) * 10)):
        x, y = f.at(rng.uniform(u0 + 0.35, u1 - 0.35), rng.uniform(v0 + 0.35, v1 - 0.35), 0.15)
        r = 0.08 * M
        p.blob(
            x - r,
            y - r * 0.8,
            x + r,
            y + r * 0.8,
            rng.choice((colour, shade(colour, 1.15), (70, 112, 52))),
        )
    _box(p, f, (u0, u1), (v0 - 0.3, v0), (0, 0.35), HEDGE, shade(HEDGE, 1.15), 0.7)
    _box(p, f, (u1, u1 + 0.3), (v0 - 0.3, v1), (0, 0.35), HEDGE, shade(HEDGE, 1.15), 0.7)


HEDGE: RGB = (54, 98, 46)


def headquarters() -> Sprite:
    """The headquarters of the army: a great building of pale stone three storeys tall with a
    rusticated ground floor and rows of arched and pedimented windows, a mansard roof of olive
    slate with dormers and tall pavilion roofs at its ends, a temple front of six columns and a
    pediment with the gilt emblem of the army before its door, and over it all a clock tower
    under a green copper dome with the flag flying from its lantern; radio masts with an aerial
    strung between them on the roof; before it a forecourt with an equestrian statue, a pair of
    old cannon with their shot, black staff cars and guards, and round it all iron railings with
    gilt spear heads, a gate between tall piers with gilt urns, two guard lodges and striped
    sentry boxes."""
    p = Painter(52, 66, (26, 52))
    cu, cv = 17.0, 14.5
    f = Frame(-(cu + cv) * M, -(cu - cv) * M / 2)
    front = 1.9
    _flat(
        p, f, [(10.6, 0.3, 0), (23.4, 0.3, 0), (23.4, front, 0), (10.6, front, 0)], (172, 168, 158)
    )
    _flat(p, f, [(0.6, front, 0), (33.4, front, 0), (33.4, 28.4, 0), (0.6, 28.4, 0)], LAWN)
    _tufts(
        p,
        f,
        [(0.8, front + 0.2, 0), (33.2, front + 0.2, 0), (33.2, 28.2, 0), (0.8, 28.2, 0)],
        LAWN,
        61,
        80,
    )
    _flat(
        p,
        f,
        [(5.0, 3.0, 0), (30.2, 3.0, 0), (30.2, 12.0, 0), (5.0, 12.0, 0)],
        shade(FORECOURT, 0.85),
    )
    _flat(p, f, [(5.3, 3.3, 0), (29.9, 3.3, 0), (29.9, 11.7, 0), (5.3, 11.7, 0)], FORECOURT)
    _flat(p, f, [(14.8, front, 0), (19.2, front, 0), (19.2, 3.3, 0), (14.8, 3.3, 0)], FORECOURT)
    _tufts(
        p, f, [(5.3, 3.3, 0), (29.9, 3.3, 0), (29.9, 11.7, 0), (5.3, 11.7, 0)], FORECOURT, 62, 50
    )
    rim = [
        (17.0 + 4.05 * math.cos(t), 7.0 + 2.55 * math.sin(t), 0.0)
        for t in np.linspace(0, 2 * math.pi, 29)[:-1]
    ]
    _flat(p, f, rim, (180, 176, 166))
    _flat(
        p,
        f,
        [
            (17.0 + 3.8 * math.cos(t), 7.0 + 2.3 * math.sin(t), 0.0)
            for t in np.linspace(0, 2 * math.pi, 29)[:-1]
        ],
        LAWN,
    )
    _railings(p, f, (0.6, front), (0.6, 28.4))
    _railings(p, f, (0.6, 28.4), (33.4, 28.4))
    for u, v in ((2.6, 26.4), (31.4, 26.6), (2.4, 20.0)):
        _yew(p, f, u, v, 3.4)
    wings = (4.0, 30.0)
    _hq_block(p, f, (wings[0], wings[1]), (17.0, 27.4), 11.6, 2.6, ("arch", "pediment", "cornice"))
    _mansard(p, f, (wings[0], wings[1]), (17.0, 27.4), 11.6, 2.8, 1.3, (10.3, 11.7, 22.3, 23.7))
    for u in (12.2, 21.8):
        _chimney(p, f, u, 25.9, 13.6, 15.6, HQ_STONE)
    _radio_mast(p, f, 9.2, 24.6, 14.4, 8.4)
    _radio_mast(p, f, 24.8, 24.6, 14.4, 8.4)
    _aerial(p, f, (9.2, 24.6, 22.6), (24.8, 24.6, 22.6), 0.9)
    for u0 in (wings[0] - 0.2, wings[1] - 5.2):
        _hq_block(p, f, (u0, u0 + 5.4), (16.2, 23.0), 12.0, 2.6, ("arch", "pediment", "cornice"))
        _hip_roof(p, f, (u0, u0 + 5.4), (16.2, 23.0), 12.0, 4.4, HQ_ROOF, 0.25)
        _rod3(p, f, (u0 + 2.7, 18.0, 16.4), (u0 + 2.7, 21.2, 16.4), 0.12, GILT)
        for v in (18.0, 21.2):
            _turned3(p, f, (u0 + 2.7, v, 16.4), [(0.0, 0.1), (0.35, 0.1), (0.5, 0.0)], GILT)
    _hq_block(p, f, (12.4, 21.6), (15.2, 19.0), 12.6, 2.4, ("arch", "arch", "cornice"))
    _balustrade(p, f, (12.4, 15.45, 12.6), (21.6, 15.45, 12.6))
    _clock_tower(p, f, 17.0, 19.6, 12.6)
    _portico(p, f, (12.9, 21.1), (12.4, 15.2), 6)
    _flowers(p, f, (6.0, 10.6), (13.0, 14.6), (214, 52, 56), 71)
    _flowers(p, f, (23.4, 28.0), (13.0, 14.6), (214, 52, 56), 72)
    parts: list[tuple[float, Callable[[], None]]] = [
        (_depth((17.0, 7.0, 0)), lambda: _statue(p, f, 17.0, 7.0)),
        (_depth((13.9, 7.6, 0)), lambda: _cannon(p, f, _facing(13.9, 7.4, "-v"))),
        (_depth((20.1, 7.6, 0)), lambda: _cannon(p, f, _facing(20.1, 7.4, "-v"))),
        (_depth((15.0, 5.0, 0)), lambda: _shot(p, f, 15.0, 5.1)),
        (_depth((19.0, 5.0, 0)), lambda: _shot(p, f, 19.0, 5.1)),
        (_depth((25.6, 5.4, 0)), lambda: _staff_car(p, f, _facing(26.6, 5.4, "+u"))),
        (_depth((25.6, 8.4, 0)), lambda: _staff_car(p, f, _facing(26.6, 8.6, "+u"))),
        (_depth((15.8, 12.8, 0)), lambda: _soldier(p, f, 15.85, 12.7, rifle="grounded", z=1.4)),
        (_depth((18.2, 12.8, 0)), lambda: _soldier(p, f, 18.15, 12.7, rifle="grounded", z=1.4)),
        (_depth((23.4, 6.4, 0)), lambda: _soldier(p, f, 23.4, 6.4, hat="cap", rifle="none")),
        (_depth((7.5, 8.4, 0)), lambda: _squad(p, f, 6.6, 7.6, 2, 4, 0.0, "grounded")),
        (_depth((11.6, 6.8, 0)), lambda: _soldier(p, f, 11.6, 6.6, hat="cap", rifle="none")),
    ]
    for _, draw in sorted(parts, key=lambda part: part[0]):
        draw()
    for u, v in ((31.6, 14.0), (31.6, 4.6), (2.6, 4.8), (2.6, 12.0)):
        _yew(p, f, u, v, 3.2)
    _lodge(p, f, (8.8, 12.0), (2.6, 5.6))
    _lodge(p, f, (22.0, 25.2), (2.6, 5.6))
    _gate_leaf(p, f, (14.7, front, 0), (-0.25, 0.97), 2.0)
    _gate_leaf(p, f, (19.3, front, 0), (0.25, 0.97), 2.0)
    _railings(p, f, (33.4, front), (33.4, 28.4))
    _railings(p, f, (0.6, front), (33.4, front), (13.6, 19.2))
    for u in (14.0, 20.0):
        _gate_piers(p, f, u, front)
    _sentry_box(p, f, 12.5, 0.95, "-v")
    _sentry_box(p, f, 21.5, 0.95, "-v")
    return p.sprite()
