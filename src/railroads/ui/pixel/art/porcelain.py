"""Porcelain works, small, big and mega, built like models on a layout and measured in metres by
the house (parts.METRE): Staffordshire potbanks of smoky red-brown brick round cobbled yards, a
Georgian front with an arched gateway for the carts, workshop ranges with rows of small-paned
windows, a slip house and a mill house with its own chimney, and in the yard the bottle ovens at
their true size, a little taller than the roofs, their sooty necks peeping over them. The tell is
the china itself, at its true size: white and cobalt-blue ware on the boards the workers carry and
in the straw of the crates going out, and the ovens' silhouette.

The small works is a compact potbank of one oven behind a modest pedimented front; the big one a
full potbank of two ovens behind a grand front under a clock cupola; the mega one a royal
porcelain manufactory filling its cell, a palatial front of three storeys under a clock tower, a
showroom of tall arched windows, long workshop ranges round a great yard and three ovens, with
drays of crated china at its gate."""

import math
import random
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    TOWARDS,
    _arched,
    _block,
    _cylinder,
    _dot,
    _face,
    _flat_on,
    _rod3,
    _straight,
    _tone,
)
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _brickwork,
    _caps,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
)
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type Ground = tuple[float, float, float, float]

M = METRE

PORCELAIN_BRICK: RGB = (142, 76, 58)
PORCELAIN_OVEN: RGB = (164, 98, 70)
PORCELAIN_BLUE_BRICK: RGB = (62, 60, 72)
PORCELAIN_SOOT: RGB = (38, 30, 28)
PORCELAIN_STONE: RGB = (216, 200, 166)
PORCELAIN_SLATE: RGB = (80, 86, 100)
PORCELAIN_LEAD: RGB = (118, 124, 130)
PORCELAIN_GLASS: RGB = (46, 56, 72)
PORCELAIN_FRAME: RGB = (236, 232, 222)
PORCELAIN_DOOR: RGB = (46, 70, 56)
PORCELAIN_IRON: RGB = (40, 40, 44)
PORCELAIN_GILT: RGB = (218, 178, 82)
PORCELAIN_CHINA: RGB = (248, 248, 252)
PORCELAIN_COBALT: RGB = (34, 60, 158)
PORCELAIN_GREENWARE: RGB = (214, 206, 190)
PORCELAIN_SAGGAR: RGB = (182, 148, 108)
PORCELAIN_STRAW: RGB = (224, 196, 116)
PORCELAIN_PINE: RGB = (208, 174, 120)
PORCELAIN_PLANK: RGB = (150, 116, 80)
PORCELAIN_COAL: RGB = (42, 40, 46)
PORCELAIN_CLAY: RGB = (232, 228, 216)
PORCELAIN_SMOKE: RGB = (176, 172, 172)
PORCELAIN_GLOW: RGB = (250, 148, 56)
PORCELAIN_PAINT: RGB = (238, 236, 228)
PORCELAIN_SKIN: RGB = (232, 190, 160)
PORCELAIN_HORSE: RGB = (112, 78, 54)

# What the hands wear: a coat or a long skirt, and an apron or shawl.
PORCELAIN_CLOTHES: tuple[tuple[RGB, RGB], ...] = (
    ((64, 60, 70), (226, 222, 210)),
    ((74, 58, 52), (210, 204, 190)),
    ((52, 60, 76), (232, 228, 218)),
    ((70, 70, 60), (150, 128, 104)),
)

# A bottle oven's hovel from its foot to its mouth: (height, radius), each a share of its full
# height and of its radius at the foot: a straight-sided drum, a shoulder swelling out of it and
# curving in, a narrow neck and the corbelled lip of its mouth.
PORCELAIN_BOTTLE: tuple[tuple[float, float], ...] = (
    (0.0, 1.0),
    (0.15, 0.99),
    (0.3, 0.98),
    (0.35, 0.96),
    (0.4, 0.915),
    (0.45, 0.85),
    (0.5, 0.76),
    (0.55, 0.65),
    (0.59, 0.555),
    (0.63, 0.475),
    (0.67, 0.425),
    (0.72, 0.39),
    (0.8, 0.36),
    (0.88, 0.342),
    (0.95, 0.33),
    (0.955, 0.39),
    (1.0, 0.39),
)


def _porcelain_frame(
    width: float, height: float, anchor: tuple[float, float], centre: tuple[float, float]
) -> tuple[Painter, Frame]:
    """A painter `width` by `height` units and a frame of metres whose ground point `centre`
    (u, v) stands on the painter's anchor."""
    u, v = centre
    return Painter(width, height, anchor), Frame(-(u + v) * M, -(u - v) * M / 2)


def _porcelain_mix(a: RGB, b: RGB, t: float) -> RGB:
    t = min(1.0, max(0.0, t))
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )


# Solids of revolution.


def _porcelain_lathe(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    rows: list[tuple[float, float]],
    colour: RGB,
    steps: int = 20,
    soot: tuple[float, float, float] | None = None,
) -> None:
    """A round body standing on an upright axis at (u, v), `rows` its radius at each height from
    the foot up: every facet facing the eye toned by the light, the soot of `soot` (from, to,
    deepest) darkening it towards its top."""
    turns = np.linspace(0, 2 * math.pi, steps + 1) + math.pi / steps
    for (z0, r0), (z1, r1) in pairwise(rows):
        dz = z1 - z0
        if dz <= 0:
            continue
        body = colour
        if soot is not None:
            lo, hi, deep = soot
            body = _porcelain_mix(colour, PORCELAIN_SOOT, deep * ((z0 + z1) / 2 - lo) / (hi - lo))
        for t0, t1 in pairwise(turns):
            t = (t0 + t1) / 2
            n = (math.cos(t) * dz, math.sin(t) * dz, r0 - r1)
            if _dot(n, TOWARDS) <= 0:
                continue
            quad = [
                (u + r0 * math.cos(t0), v + r0 * math.sin(t0), z0),
                (u + r0 * math.cos(t1), v + r0 * math.sin(t1), z0),
                (u + r1 * math.cos(t1), v + r1 * math.sin(t1), z1),
                (u + r1 * math.cos(t0), v + r1 * math.sin(t0), z1),
            ]
            p.polygon([f.at(*q) for q in quad], shade(body, _tone(n)))


def _porcelain_radius(rows: list[tuple[float, float]], z: float) -> float:
    for (z0, r0), (z1, r1) in pairwise(rows):
        if z0 <= z <= z1 and z1 > z0:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return rows[-1][1]


def _porcelain_seen(t: float, slope: float = 0.0) -> bool:
    """Whether the side of a round body facing `t` round its axis faces the eye."""
    return math.cos(t) - math.sin(t) - slope > 0.05


def _porcelain_hoop(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    rows: list[tuple[float, float]],
    z: float,
    wide: float,
    colour: RGB,
) -> None:
    """An iron hoop round a round body at `z`, along the side facing the eye, lit along its top."""
    r = _porcelain_radius(rows, z) + 0.04
    arc = [t for t in np.linspace(-math.pi, math.pi, 49) if _porcelain_seen(t)]
    points = [f.at(u + r * math.cos(t), v + r * math.sin(t), z) for t in arc]
    for a, b in pairwise(points):
        _bar(p, a, b, wide * M, colour)
    lit = [f.at(u + r * math.cos(t), v + r * math.sin(t), z + wide * 0.35) for t in arc]
    for a, b in pairwise(lit[: len(lit) * 2 // 3]):
        _bar(p, a, b, wide * 0.3 * M, shade(colour, 1.7))


def _porcelain_on_round(
    f: Frame,
    u: float,
    v: float,
    rows: list[tuple[float, float]],
    facing: float,
    outline: list[tuple[float, float]],
    out: float = 0.02,
) -> list[tuple[float, float]]:
    """The points of `outline`, (s, z) with `s` round the body's skin from the side facing
    `facing`, on the screen."""
    points = []
    for s, z in outline:
        r = _porcelain_radius(rows, z) + out
        t = facing + s / r
        points.append(f.at(u + r * math.cos(t), v + r * math.sin(t), z))
    return points


def _porcelain_oven(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    tall: float,
    rng: random.Random,
    firing: bool = False,
    smoke: int = 0,
    facing: float = -0.8,
) -> None:
    """A bottle oven at its true size: the brick hovel round the kiln, a straight-sided drum bound
    with iron hoops, its shoulder swelling and curving in to a narrow neck and a corbelled lip,
    laid in courses of brick each a shade of its own and blackened by its smoke towards the top;
    its arched doorway facing `facing`, the firemouths glowing in it while it is `firing`, and its
    mouth smoking."""
    rows = [(z * tall, k * r) for z, k in PORCELAIN_BOTTLE]
    x, y = f.at(u, v)
    p.soft(
        [(x - r * 1.1 * M, y - r * 0.45 * M, x + r * 2.0 * M, y + r * 0.85 * M)],
        (20, 18, 24),
        0.28,
        r * 0.35 * M,
    )
    soot = (tall * 0.4, tall, 0.72)
    _porcelain_lathe(p, f, u, v, rows, PORCELAIN_OVEN, 28, soot)
    _porcelain_oven_bricks(p, f, u, v, rows, tall, rng)
    for z in (0.06, 0.13, 0.2, 0.27, 0.36):
        _porcelain_hoop(p, f, u, v, rows, z * tall, 0.09, PORCELAIN_IRON)
    wide, high = 1.15, 2.0
    door = [(-wide / 2 - 0.22, 0.0), (-wide / 2 - 0.22, high - 0.1)]
    door += [
        (s, high + 0.32 * math.cos(s / (wide / 2 + 0.22) * math.pi / 2))
        for s in np.linspace(-wide / 2 - 0.22, wide / 2 + 0.22, 9)
    ]
    door += [(wide / 2 + 0.22, high - 0.1), (wide / 2 + 0.22, 0.0)]
    p.polygon(_porcelain_on_round(f, u, v, rows, facing, door), shade(PORCELAIN_OVEN, 1.15))
    hole = [(-wide / 2, 0.0), (-wide / 2, high - 0.22)]
    hole += [
        (s, high - 0.22 + 0.3 * math.cos(s / (wide / 2) * math.pi / 2))
        for s in np.linspace(-wide / 2, wide / 2, 9)
    ]
    hole += [(wide / 2, high - 0.22), (wide / 2, 0.0)]
    p.polygon(_porcelain_on_round(f, u, v, rows, facing, hole, 0.03), (30, 24, 22))
    if firing:
        glow = [(-wide * 0.4, 0.0), (-wide * 0.32, 0.75), (wide * 0.3, 0.68), (wide * 0.4, 0.0)]
        p.polygon(_porcelain_on_round(f, u, v, rows, facing, glow, 0.04), PORCELAIN_GLOW)
        ember = [(-wide * 0.22, 0.0), (-wide * 0.16, 0.36), (wide * 0.16, 0.32), (wide * 0.22, 0.0)]
        p.polygon(_porcelain_on_round(f, u, v, rows, facing, ember, 0.05), (255, 214, 120))
    top = rows[-1][1]
    _porcelain_hoop(p, f, u, v, rows, tall * 0.965, 0.08, PORCELAIN_IRON)
    mx, my = f.at(u, v, tall)
    q = (top - 0.14) * M
    p.ellipse(mx - q, my - q / 2, mx + q, my + q / 2, (26, 20, 20))
    rim = [
        f.at(u + top * math.cos(t), v + top * math.sin(t), tall) for t in np.linspace(-2.4, 0.8, 9)
    ]
    for a, b in pairwise(rim):
        _bar(p, a, b, 0.08 * M, shade(PORCELAIN_SOOT, 1.7))
    if smoke:
        _porcelain_smoke(p, mx + 0.15 * M, my - 0.2 * M, smoke, 0.8, firing)


def _porcelain_oven_bricks(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    rows: list[tuple[float, float]],
    tall: float,
    rng: random.Random,
) -> None:
    """The coursing of a hovel on the side facing the eye: courses of bricks laid in bond, a
    scatter of them a shade lighter or darker than the rest, and a mortar line every third
    course."""
    course, z, row = 0.1, 0.05, 0
    while z < tall * 0.95:
        r = _porcelain_radius(rows, z)
        slope = (_porcelain_radius(rows, z - 0.2) - _porcelain_radius(rows, z + 0.2)) / 0.4
        step = 0.27 / r
        lo = -math.pi + (row % 2) * step / 2
        soot = 0.72 * (z - tall * 0.4) / (tall * 0.6)
        brick = _porcelain_mix(PORCELAIN_OVEN, PORCELAIN_SOOT, soot)
        t = lo
        while t < math.pi:
            if _porcelain_seen(t + step / 2) and rng.random() < 0.32:
                n = (math.cos(t + step / 2), math.sin(t + step / 2), slope)
                tint = shade(brick, _tone(n) * rng.choice((0.84, 0.9, 1.1, 1.16)))
                t1 = t + step * 0.9
                quad = [
                    (u + r * math.cos(t), v + r * math.sin(t), z + 0.012),
                    (u + r * math.cos(t1), v + r * math.sin(t1), z + 0.012),
                    (u + r * math.cos(t1), v + r * math.sin(t1), z + course - 0.012),
                    (u + r * math.cos(t), v + r * math.sin(t), z + course - 0.012),
                ]
                p.polygon([f.at(*q) for q in quad], tint)
            t += step
        if row % 3 == 2:
            arc = [s for s in np.linspace(-math.pi, math.pi, 49) if _porcelain_seen(s)]
            line = [f.at(u + r * math.cos(s), v + r * math.sin(s), z + course) for s in arc]
            n = (0.7, -0.7, slope)
            for a, b in pairwise(line):
                _bar(p, a, b, 0.022 * M, shade(brick, _tone(n) * 0.8))
        z += course
        row += 1


def _porcelain_smoke(
    p: Painter, x: float, y: float, puffs: int, size: float = 1.0, thick: bool = False
) -> None:
    """Coal smoke rising from (x, y) and drifting off to the right, thick and dark from an oven
    being fired."""
    colour = shade(PORCELAIN_SMOKE, 0.8) if thick else PORCELAIN_SMOKE
    for i in range(puffs):
        r = (0.9 + 0.45 * i) * M * size
        cx = x + (0.5 * i + 0.16 * i * i) * M * size
        cy = y - (1.1 + 1.6 * i) * M * size
        p.soft(
            [(cx - r, cy - r, cx + r, cy + r)], shade(colour, 1 + 0.05 * i), 0.85 - 0.15 * i, 0.6
        )


# Walls, windows and doors.


def _porcelain_brick_wall(
    p: Painter,
    face: Face,
    long: float,
    high: float,
    rng: random.Random,
    apex: float | None = None,
    soot: float = 1.0,
) -> None:
    """A wall `long` across of smoky red-brown brick up to `high`, or a gable up to `apex`: its
    bricks each a shade of their own, a plinth of blue Staffordshire brick, and the soot of the
    ovens settled on it, darker towards its top."""
    wall = Wall(face, long, high, apex)
    top = apex if apex is not None else high
    _brickwork(p, wall, 0.0 if apex is None else high, top, PORCELAIN_BRICK, rng)
    a = face.at
    if apex is None:
        _pane(p, face, 0, long, 0, 0.5, PORCELAIN_BLUE_BRICK)
        _rod(p, face, (0, 0.5), (long, 0.5), 0.06, shade(PORCELAIN_BLUE_BRICK, 1.35))
        for frac, alpha in ((0.5, 0.06), (0.25, 0.08), (0.1, 0.1)):
            z = high - high * frac
            p.glaze([a(0, z), a(long, z), a(long, high), a(0, high)], PORCELAIN_SOOT, alpha * soot)
    else:
        tri = [a(0, high), a(long, high), a(long / 2, apex)]
        p.glaze(tri, PORCELAIN_SOOT, 0.14 * soot)


def _porcelain_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    cols: int = 3,
    rows: int = 3,
    head: str = "segment",
    sill: bool = True,
) -> None:
    """A small-paned window `wide` across about `s` along a wall from its sill `z0` up to `z1`:
    a dark reveal, a white frame and glazing bars, the sky in its top panes, under an arch of
    rubbed brick (`segment`), a stone lintel with a keystone (`stone`) or a round head
    (`round`), on a stone sill."""
    r = wide / 2
    s0, s1 = s - r, s + r
    rise = {"segment": wide * 0.16, "stone": 0.0, "round": r, "flat": 0.0}[head]
    spring = z1 - rise
    if head == "segment":
        arch = _arched(s0 - 0.14, s1 + 0.14, spring, spring, rise + 0.26)
        _flat_on(p, face, arch, shade(PORCELAIN_BRICK, 1.16))
    elif head == "round":
        arch = _arched(s0 - 0.2, s1 + 0.2, spring, spring, rise + 0.2)
        _flat_on(p, face, arch, PORCELAIN_STONE)
        _pane(p, face, s - 0.12, s + 0.12, z1 - 0.05, z1 + 0.22, shade(PORCELAIN_STONE, 1.06))
    elif head == "stone":
        _pane(p, face, s0 - 0.16, s1 + 0.16, z1, z1 + 0.3, PORCELAIN_STONE)
        _pane(p, face, s - 0.13, s + 0.13, z1 - 0.02, z1 + 0.36, shade(PORCELAIN_STONE, 1.07))
    _flat_on(p, face, _arched(s0, s1, z0, spring, rise), shade(PORCELAIN_BRICK, 0.36))
    f0, f1 = (s0 + 0.08, s1) if face.lit else (s0, s1 - 0.08)
    frame_rise = rise * (f1 - f0) / wide
    _flat_on(p, face, _arched(f0, f1, z0, spring - 0.02, frame_rise), PORCELAIN_FRAME)
    g0, g1 = f0 + 0.07, f1 - 0.07
    top = spring - 0.06
    grise = max(0.0, rise * (g1 - g0) / wide - 0.05)
    _flat_on(p, face, _arched(g0, g1, z0 + 0.07, top, grise), PORCELAIN_GLASS)
    sky = shade(PORCELAIN_GLASS, 1.75)
    glint = [face.at(g0, top), face.at(g0 + (g1 - g0) * 0.65, top), face.at(g0, top - 0.45)]
    p.polygon(glint, face.tone(sky))
    for k in range(1, cols):
        x = g0 + (g1 - g0) * k / cols
        _rod(p, face, (x, z0 + 0.07), (x, top + grise * 0.9), 0.045, PORCELAIN_FRAME)
    for k in range(1, rows):
        z = z0 + 0.07 + (top - z0 - 0.07) * k / rows
        _rod(p, face, (g0, z), (g1, z), 0.045, PORCELAIN_FRAME)
    if sill:
        _ledge(p, face, s0 - 0.1, s1 + 0.1, z0, 0.1, 0.1, PORCELAIN_STONE)


def _porcelain_door(
    p: Painter, face: Face, s: float, wide: float, tall: float, fanlight: bool = True
) -> None:
    """A panelled door painted dark green `wide` across about `s` along a wall, under a fanlight
    in a stone surround, on a stone step."""
    r = wide / 2
    s0, s1 = s - r, s + r
    _flat_on(
        p,
        face,
        _arched(s0 - 0.22, s1 + 0.22, 0, tall, r + 0.22 if fanlight else 0.2),
        PORCELAIN_STONE,
    )
    _flat_on(p, face, _arched(s0, s1, 0, tall, r if fanlight else 0), shade(PORCELAIN_BRICK, 0.3))
    l0, l1 = (s0 + 0.08, s1) if face.lit else (s0, s1 - 0.08)
    _pane(p, face, l0, l1, 0.05, tall - 0.06, PORCELAIN_DOOR)
    for z0, z1 in ((0.25, tall * 0.42), (tall * 0.5, tall - 0.25)):
        for a0, a1 in ((l0 + 0.1, (l0 + l1) / 2 - 0.05), ((l0 + l1) / 2 + 0.05, l1 - 0.1)):
            _pane(p, face, a0, a1, z0, z1, shade(PORCELAIN_DOOR, 0.82))
    if fanlight:
        _flat_on(
            p,
            face,
            _arched(l0 + 0.05, l1 - 0.05, tall + 0.04, tall + 0.04, r - 0.12),
            shade(PORCELAIN_GLASS, 1.4),
        )
        for k in range(1, 4):
            t = math.pi * k / 4
            mid = ((l0 + l1) / 2, tall + 0.04)
            end = (mid[0] - (r - 0.12) * math.cos(t), mid[1] + (r - 0.12) * math.sin(t))
            _rod(p, face, mid, end, 0.04, PORCELAIN_FRAME)
    _ledge(p, face, s0 - 0.3, s1 + 0.3, 0.18, 0.4, 0.18, PORCELAIN_STONE)


def _porcelain_gateway(
    p: Painter, face: Face, s: float, wide: float, tall: float, rng: random.Random
) -> None:
    """A round-arched cart way through a range: voussoirs of stone each a shade of their own
    with a keystone, impost bands, the dark passage under it with the setts of the yard lit at
    its far end, and the leaves of its gates folded back against its sides."""
    r = wide / 2
    s0, s1 = s - r, s + r
    spring = tall - r
    ring = 0.5
    for k in range(9):
        t0, t1 = math.pi * k / 9, math.pi * (k + 1) / 9
        a = [
            (s - (r + ring) * math.cos(t0), spring + (r + ring) * math.sin(t0)),
            (s - (r + ring) * math.cos(t1), spring + (r + ring) * math.sin(t1)),
            (s - r * math.cos(t1), spring + r * math.sin(t1)),
            (s - r * math.cos(t0), spring + r * math.sin(t0)),
        ]
        tint = shade(PORCELAIN_STONE, 1.08 if k == 4 else rng.uniform(0.9, 1.02))
        _flat_on(p, face, a, tint)
    _pane(p, face, s - 0.22, s + 0.22, tall - 0.05, tall + ring + 0.12, shade(PORCELAIN_STONE, 1.1))
    for a0 in (s0 - 0.35, s1):
        _pane(p, face, a0, a0 + 0.35, spring - 0.28, spring, PORCELAIN_STONE)
        _pane(p, face, a0, a0 + 0.35, 0, 0.6, PORCELAIN_STONE)
    _flat_on(p, face, _arched(s0, s1, 0, spring, r), (30, 26, 26))
    back = [
        (s0 + 0.55, 0.0),
        (s0 + 0.55, spring - 0.4),
        (s1 - 0.55, spring - 0.4),
        (s1 - 0.55, 0.0),
    ]
    _flat_on(p, face, back, shade(PORCELAIN_STONE, 0.62))
    _flat_on(
        p,
        face,
        [(s0 + 0.55, 0.0), (s1 - 0.55, 0.0), (s1 - 0.7, 0.8), (s0 + 0.7, 0.8)],
        (126, 120, 110),
    )
    for a0, a1 in ((s0 + 0.04, s0 + 0.5), (s1 - 0.5, s1 - 0.04)):
        _pane(p, face, a0, a1, 0.08, spring - 0.1, PORCELAIN_DOOR, k=0.8)
        for z in (0.5, spring * 0.5, spring - 0.5):
            _rod(p, face, (a0, z), (a1, z), 0.06, shade(PORCELAIN_DOOR, 0.6))


def _porcelain_shade(p: Painter, f: Frame, ground: Ground, reach: float) -> None:
    """The shadow a block throws on the ground beyond its shaded wall."""
    _, u1, v0, v1 = ground
    shadow = [f.at(u1, v0), f.at(u1 + reach, v0 + reach * 0.5)]
    shadow += [f.at(u1 + reach, v1 + reach * 0.5), f.at(u1, v1)]
    p.glaze(shadow, PORCELAIN_SOOT, 0.2)


# Roofs.


def _porcelain_roof(
    p: Painter,
    f: Frame,
    ground: Ground,
    eaves: float,
    rise: float,
    part: str,
    rng: random.Random,
    ridge: str = "u",
    ends: tuple[float, float] = (0.35, 0.35),
) -> Slope:
    """The slate roof of a block with its ridge along u or along v: its back plane, or its front
    plane with lead on the ridge, its verges jutting `ends` past the block's two ends along the
    ridge, none where an end stands against another building's wall. Returns the front plane."""
    u0, u1, v0, v1 = ground
    e = 0.35
    e0, e1 = ends
    if ridge == "u":
        deep, long = v1 - v0, u1 - u0
        k = rise / (deep / 2)
        ze = eaves - e * k
        length = long + e0 + e1
        top = ((0.0, deep / 2 + e), (length, deep / 2 + e))
        front = Slope((u0 - e0, v0 - e, ze), (1, 0), (0, 1), k, length, top)
        back = Slope((u1 + e1, v1 + e, ze), (-1, 0), (0, -1), k, length, top)
        back_tone = 0.7
    else:
        deep, long = u1 - u0, v1 - v0
        k = rise / (deep / 2)
        ze = eaves - e * k
        length = long + e0 + e1
        top = ((0.0, deep / 2 + e), (length, deep / 2 + e))
        front = Slope((u1 + e, v0 - e0, ze), (0, 1), (-1, 0), k, length, top)
        back = Slope((u0 - e, v1 + e1, ze), (0, -1), (1, 0), k, length, top)
        back_tone = 0.9
    if part == "back":
        _roof_plane(p, f, back, shade(PORCELAIN_SLATE, back_tone), "slate", rng)
        return front
    _roof_plane(
        p, f, front, PORCELAIN_SLATE if ridge == "u" else shade(PORCELAIN_SLATE, 0.84), "slate", rng
    )
    _caps(p, f, front, PORCELAIN_LEAD)
    a, b = front.spot(0, deep / 2 + e), front.spot(length, deep / 2 + e)
    _rod3(p, f, a, b, 0.16, shade(PORCELAIN_LEAD, 1.15))
    return front


def _porcelain_gable(
    p: Painter, face: Face, wide: float, eaves: float, rise: float, rng: random.Random
) -> None:
    """A brick gable over the end of a block from its eaves up to its ridge."""
    tri = [face.at(0, eaves), face.at(wide, eaves), face.at(wide / 2, eaves + rise)]
    p.polygon(tri, face.tone(PORCELAIN_BRICK))
    _porcelain_brick_wall(p, face, wide, eaves, rng, eaves + rise)


def _porcelain_stack(
    p: Painter, f: Frame, u: float, v: float, z0: float, z1: float, pots: int = 2
) -> None:
    """A brick chimney stack on a roof from `z0` up to `z1`, a corbelled cap and its clay pots."""
    _block(
        p,
        f,
        _straight(u, v),
        (-0.45, 0.45),
        (-0.3, 0.3),
        (z0, z1),
        PORCELAIN_BRICK,
        shade(PORCELAIN_BRICK, 0.6),
        0.7,
    )
    _block(
        p,
        f,
        _straight(u, v),
        (-0.55, 0.55),
        (-0.38, 0.38),
        (z1 - 0.25, z1),
        shade(PORCELAIN_BRICK, 0.9),
        shade(PORCELAIN_SOOT, 1.4),
        0.7,
    )
    for k in range(pots):
        a = (k - (pots - 1) / 2) * 0.42
        _cylinder(
            p,
            f,
            (u + a, v, z1),
            (u + a, v, z1 + 0.45),
            0.14,
            (178, 96, 66),
            0.12,
            PORCELAIN_SOOT,
            8,
        )


# Ranges.


def _porcelain_range(
    p: Painter,
    f: Frame,
    ground: Ground,
    floors: tuple[float, ...],
    eaves: float,
    rise: float,
    rng: random.Random,
    lit_bays: list[float],
    side_bays: list[float],
    skip: tuple[float, ...] = (),
    side_skip: tuple[float, ...] = (),
    ridge: str = "u",
    cols: int = 3,
    head: str = "segment",
    band: bool = False,
    stacks: tuple[float, ...] = (),
    ends: tuple[float, float] = (0.35, 0.35),
) -> tuple[Face, Face, Slope]:
    """A potbank's range of workshops of brick under a slate roof: a window in every bay on every
    floor but those in `skip`, the shadow of its eaves on its walls, a stone band at every floor
    if `band`, a brick gable at its end and chimney stacks along its ridge at `stacks`, its verges
    jutting `ends` past its two ends. Returns its lit and shaded walls and its front roof
    plane."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    _porcelain_roof(p, f, ground, eaves, rise, "back", rng, ridge, ends)
    lit, side = _hall(p, f, ground, 0, eaves, PORCELAIN_BRICK)
    for face, wide, bays, gone in ((lit, long, lit_bays, skip), (side, deep, side_bays, side_skip)):
        _porcelain_brick_wall(p, face, wide, eaves, rng)
        for z in floors[1:]:
            if band:
                _ledge(p, face, 0, wide, z - 0.1, 0.08, 0.2, PORCELAIN_STONE)
            else:
                _rod(p, face, (0, z - 0.1), (wide, z - 0.1), 0.1, shade(PORCELAIN_BRICK, 0.82))
        for lo, hi in pairwise((*floors, eaves)):
            storey = hi - lo
            for s in bays:
                if s not in gone:
                    _porcelain_window(
                        p, face, s, lo + storey * 0.24, hi - storey * 0.2, 1.05, cols, 3, head
                    )
        _ledge(p, face, -0.05, wide + 0.05, eaves, 0.18, 0.22, shade(PORCELAIN_BRICK, 0.9))
        _shadow(p, face, 0, wide, eaves - 0.7, eaves - 0.2, 0.2)
    if ridge == "u":
        _porcelain_gable(p, side, deep, eaves, rise, rng)
    else:
        _porcelain_gable(p, lit, long, eaves, rise, rng)
    front = _porcelain_roof(p, f, ground, eaves, rise, "front", rng, ridge, ends)
    for a in stacks:
        if ridge == "u":
            _porcelain_stack(p, f, u0 + a, (v0 + v1) / 2, eaves + rise - 0.6, eaves + rise + 1.2)
        else:
            _porcelain_stack(p, f, (u0 + u1) / 2, v0 + a, eaves + rise - 0.6, eaves + rise + 1.2)
    return lit, side, front


def _porcelain_pediment(
    p: Painter,
    f: Frame,
    face: Face,
    s0: float,
    s1: float,
    z: float,
    rise: float,
    rng: random.Random,
    oculus: bool = True,
) -> None:
    """A pediment of brick standing proud of the roof over a front's middle bays from `s0` to
    `s1` along it at `z`, under a raking cornice of stone, a round window in its tympanum and a
    stone urn on its apex."""
    mid = (s0 + s1) / 2
    o = 0.3
    tri = [face.at(s0, z, o), face.at(s1, z, o), face.at(mid, z + rise, o)]
    p.polygon(tri, face.tone(PORCELAIN_BRICK))
    shifted = Face(face.frame, *face.ground(s0, o), face.lit)
    _brickwork(p, Wall(shifted, s1 - s0, z, z + rise), z, z + rise, PORCELAIN_BRICK, rng)
    p.glaze(tri, PORCELAIN_SOOT, 0.1)
    _ledge(p, face, s0 - 0.25, s1 + 0.25, z + 0.05, o + 0.25, 0.3, PORCELAIN_STONE)
    for a, b in (((s0 - 0.3, z), (mid, z + rise + 0.12)), ((mid, z + rise + 0.12), (s1 + 0.3, z))):
        _rod(p, face, a, b, 0.34, PORCELAIN_STONE, o + 0.18)
        _rod(
            p,
            face,
            (a[0], a[1] + 0.14),
            (b[0], b[1] + 0.14),
            0.1,
            shade(PORCELAIN_STONE, 1.1),
            o + 0.25,
        )
    if oculus:
        cz = z + rise * 0.38
        q = min(0.55, rise * 0.22)
        ring = [
            face.at(mid + (q + 0.16) * math.cos(t), cz + (q + 0.16) * math.sin(t), o)
            for t in np.linspace(0, 2 * math.pi, 17)
        ]
        p.polygon(ring, face.tone(PORCELAIN_STONE))
        disc = [
            face.at(mid + q * math.cos(t), cz + q * math.sin(t), o)
            for t in np.linspace(0, 2 * math.pi, 17)
        ]
        p.polygon(disc, face.tone(PORCELAIN_GLASS))
        _rod(p, face, (mid - q, cz), (mid + q, cz), 0.04, PORCELAIN_FRAME, o)
        _rod(p, face, (mid, cz - q), (mid, cz + q), 0.04, PORCELAIN_FRAME, o)
    u, v = face.ground(mid, o)
    _porcelain_urn(p, f, u, v, z + rise + 0.2, 0.9)


def _porcelain_urn(p: Painter, f: Frame, u: float, v: float, z: float, tall: float) -> None:
    """A stone urn `tall` standing at (u, v, z), on a square plinth."""
    _block(
        p,
        f,
        _straight(u, v),
        (-0.22, 0.22),
        (-0.22, 0.22),
        (z, z + tall * 0.25),
        PORCELAIN_STONE,
        shade(PORCELAIN_STONE, 1.08),
        0.75,
    )
    rows = [
        (0.25, 0.1),
        (0.35, 0.22),
        (0.55, 0.3),
        (0.75, 0.22),
        (0.82, 0.12),
        (0.9, 0.16),
        (1.0, 0.04),
    ]
    _porcelain_lathe(p, f, u, v, [(z + a * tall, b * tall) for a, b in rows], PORCELAIN_STONE, 12)


def _porcelain_clock(p: Painter, face: Face, s: float, z: float, r: float, o: float = 0.02) -> None:
    """A clock face `r` round on a wall about `s` along it at `z`: a gilt rim, a white dial with
    the hours marked and its two black hands."""

    def ring(q: float) -> list[tuple[float, float]]:
        return [
            face.at(s + q * math.cos(t), z + q * math.sin(t), o)
            for t in np.linspace(0, 2 * math.pi, 21)
        ]

    p.polygon(ring(r + 0.12), face.tone(PORCELAIN_GILT))
    p.polygon(ring(r), face.tone(PORCELAIN_CHINA, 1.0))
    for k in range(12):
        t = math.pi * k / 6
        a = (s + r * 0.78 * math.cos(t), z + r * 0.78 * math.sin(t))
        b = (s + r * 0.92 * math.cos(t), z + r * 0.92 * math.sin(t))
        _rod(p, face, a, b, 0.05, (30, 30, 34), o)
    _rod(p, face, (s, z), (s + r * 0.15, z + r * 0.62), 0.07, (20, 20, 24), o)
    _rod(p, face, (s, z), (s + r * 0.5, z - r * 0.2), 0.08, (20, 20, 24), o)


def _porcelain_cupola(
    p: Painter, f: Frame, u: float, v: float, z: float, size: float, clock: bool = True
) -> tuple[float, float, float]:
    """A cupola on a ridge at (u, v, z): a square base of white-painted boards with a clock on
    its two faces to the eye, an open octagonal lantern of arches on it and a lead dome with a
    gilt ball and weathervane. Returns the top of its vane."""
    h = size / 2
    base = (u - h, u + h, v - h, v + h)
    lit, side = _hall(p, f, base, z, z + size * 0.95, PORCELAIN_PAINT)
    for face in (lit, side):
        _rod(
            p, face, (0, z + size * 0.95), (size, z + size * 0.95), 0.1, shade(PORCELAIN_PAINT, 0.7)
        )
        if clock:
            _porcelain_clock(p, face, h, z + size * 0.5, size * 0.33)
    _block(
        p,
        f,
        _straight(u, v),
        (-h - 0.1, h + 0.1),
        (-h - 0.1, h + 0.1),
        (z + size * 0.95, z + size * 1.05),
        PORCELAIN_PAINT,
        shade(PORCELAIN_PAINT, 1.0),
        0.75,
    )
    r = size * 0.36
    zl = z + size * 1.05
    _cylinder(
        p, f, (u, v, zl), (u, v, zl + size * 0.7), r, PORCELAIN_PAINT, cap=PORCELAIN_LEAD, steps=8
    )
    for t in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8:
        if not _porcelain_seen(t):
            continue
        cu, cv = u + r * 1.02 * math.cos(t), v + r * 1.02 * math.sin(t)
        side_t = (-math.sin(t) * r * 0.28, math.cos(t) * r * 0.28)
        opening = [
            (cu - side_t[0], cv - side_t[1], zl + size * 0.12),
            (cu + side_t[0], cv + side_t[1], zl + size * 0.12),
            (cu + side_t[0], cv + side_t[1], zl + size * 0.5),
            (cu, cv, zl + size * 0.6),
            (cu - side_t[0], cv - side_t[1], zl + size * 0.5),
        ]
        p.polygon([f.at(*q) for q in opening], (34, 32, 36))
    zd = zl + size * 0.7
    dome = [
        (zd, r * 1.2),
        (zd + size * 0.12, r * 1.15),
        (zd + size * 0.3, r * 0.9),
        (zd + size * 0.45, r * 0.5),
        (zd + size * 0.58, r * 0.16),
        (zd + size * 0.72, 0.04),
    ]
    _porcelain_lathe(p, f, u, v, dome, PORCELAIN_LEAD, 12)
    top = zd + size * 0.72
    x, y = f.at(u, v, top + 0.12)
    q = 0.14 * M * size
    p.ellipse(x - q, y - q, x + q, y + q, PORCELAIN_GILT)
    _rod3(p, f, (u, v, top), (u, v, top + size * 0.6), 0.05, PORCELAIN_IRON)
    _rod3(
        p,
        f,
        (u - 0.3 * size, v, top + size * 0.5),
        (u + 0.3 * size, v, top + size * 0.5),
        0.05,
        PORCELAIN_IRON,
    )
    return u, v, top + size * 0.6


def _porcelain_quoins(p: Painter, face: Face, long: float, z0: float, z1: float) -> None:
    """Dressed stones up both corners of a wall `long` across, long and short in turn."""
    z, n = z0, 0
    while z + 0.42 <= z1:
        w = 0.6 if n % 2 == 0 else 0.36
        tint = shade(PORCELAIN_STONE, 1.0 if n % 2 else 0.96)
        _pane(p, face, 0, w, z + 0.03, z + 0.4, tint)
        _pane(p, face, long - w, long, z + 0.03, z + 0.4, tint)
        z, n = z + 0.44, n + 1


def _porcelain_pavilion(
    p: Painter,
    f: Frame,
    ground: Ground,
    floors: tuple[float, ...],
    eaves: float,
    rise: float,
    rng: random.Random,
    lit_bays: list[float],
    side_bays: list[float],
    gate: tuple[float, float, float] | None = None,
) -> tuple[Face, Face]:
    """The middle of a potbank's front, a storey taller than its wings, its ridge running back
    from the front so its gable over the front is a pediment: brick with quoins of stone at its
    corners, a band of stone at every floor, tall windows under stone heads on every floor, an
    arched cart way through its foot (`gate`: along, wide, tall) and the pediment's raking
    cornices of stone round a round window. Returns its lit and shaded walls."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    _porcelain_roof(p, f, ground, eaves, rise, "back", rng, "v")
    lit, side = _hall(p, f, ground, 0, eaves, PORCELAIN_BRICK)
    for face, wide, bays in ((lit, long, lit_bays), (side, deep, side_bays)):
        _porcelain_brick_wall(p, face, wide, eaves, rng)
        _porcelain_quoins(p, face, wide, 0.5, eaves - 0.2)
        for z in floors[1:]:
            _ledge(p, face, 0, wide, z - 0.1, 0.1, 0.22, PORCELAIN_STONE)
        for k, (lo, hi) in enumerate(pairwise((*floors, eaves))):
            storey = hi - lo
            for s in bays:
                if k == 0 and face is lit and gate is not None and abs(s - gate[0]) < gate[1]:
                    continue
                head = "round" if k == len(floors) - 2 and face is lit else "stone"
                _porcelain_window(
                    p, face, s, lo + storey * 0.22, hi - storey * 0.2, 1.1, 3, 4, head
                )
    _porcelain_gable(p, lit, long, eaves, rise, rng)
    _ledge(p, side, -0.05, deep + 0.05, eaves, 0.25, 0.3, PORCELAIN_STONE)
    _shadow(p, side, 0, deep, eaves - 0.8, eaves - 0.3, 0.2)
    _porcelain_roof(p, f, ground, eaves, rise, "front", rng, "v")
    o = 0.45
    mid = long / 2
    _ledge(p, lit, -0.15, long + 0.15, eaves + 0.05, o, 0.32, PORCELAIN_STONE)
    _shadow(p, lit, 0, long, eaves - 0.75, eaves - 0.27, 0.2)
    apex = (mid, eaves + rise + 0.15)
    for a, b in (((-0.35, eaves), apex), (apex, (long + 0.35, eaves))):
        _rod(p, lit, a, b, 0.36, PORCELAIN_STONE, o)
        _rod(
            p,
            lit,
            (a[0], a[1] + 0.15),
            (b[0], b[1] + 0.15),
            0.1,
            shade(PORCELAIN_STONE, 1.1),
            o + 0.05,
        )
    cz, q = eaves + rise * 0.4, min(0.6, rise * 0.24)
    ring = [
        lit.at(mid + (q + 0.18) * math.cos(t), cz + (q + 0.18) * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 19)
    ]
    p.polygon(ring, lit.tone(PORCELAIN_STONE))
    disc = [
        lit.at(mid + q * math.cos(t), cz + q * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 19)
    ]
    p.polygon(disc, lit.tone(PORCELAIN_GLASS))
    _rod(p, lit, (mid - q, cz), (mid + q, cz), 0.05, PORCELAIN_FRAME)
    _rod(p, lit, (mid, cz - q), (mid, cz + q), 0.05, PORCELAIN_FRAME)
    if gate is not None:
        _porcelain_gateway(p, lit, *gate, rng)
    return lit, side


def _porcelain_tower(
    p: Painter,
    f: Frame,
    ground: Ground,
    high: float,
    rng: random.Random,
    stages: tuple[float, ...],
    gate: tuple[float, float] | None = None,
) -> None:
    """A clock tower of brick over a manufactory's gateway: stone quoins and a band of stone at
    each of `stages`, a tall round-headed window on each stage over the arched gateway (`gate`:
    wide, tall), a clock face in a stone surround on both its faces to the eye under a bold
    cornice, a belfry of stone with louvred arches on it, and a lead cupola crowned with a gilt
    ball and a weathervane."""
    u0, u1, v0, v1 = ground
    side_len = u1 - u0
    lit, side = _hall(p, f, ground, 0, high, PORCELAIN_BRICK)
    for face in (lit, side):
        _porcelain_brick_wall(p, face, side_len, high, rng)
        _porcelain_quoins(p, face, side_len, 0.5, high - 0.3)
        for z in stages:
            _ledge(p, face, -0.05, side_len + 0.05, z, 0.14, 0.28, PORCELAIN_STONE)
        for lo, hi in pairwise(stages[:-1]):
            if face is lit and gate is not None and lo < gate[1] + 0.8:
                continue
            _porcelain_window(p, face, side_len / 2, lo + 0.7, hi - 0.7, 1.2, 3, 5, "round")
        cz = (stages[-1] + high) / 2
        r = min(1.35, (high - stages[-1]) * 0.36)
        frame = [(side_len / 2 - r - 0.35, cz - r - 0.35), (side_len / 2 + r + 0.35, cz - r - 0.35)]
        frame += [
            (side_len / 2 + r + 0.35, cz + r + 0.35),
            (side_len / 2 - r - 0.35, cz + r + 0.35),
        ]
        _flat_on(p, face, frame, PORCELAIN_STONE)
        _porcelain_clock(p, face, side_len / 2, cz, r)
        _ledge(p, face, -0.3, side_len + 0.3, high, 0.45, 0.5, PORCELAIN_STONE)
        _shadow(p, face, 0, side_len, high - 1.1, high - 0.5, 0.22)
    if gate is not None:
        _porcelain_gateway(p, lit, side_len / 2, gate[0], gate[1], rng)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    _block(
        p,
        f,
        _straight(cu, cv),
        (-side_len / 2 - 0.3, side_len / 2 + 0.3),
        (-side_len / 2 - 0.3, side_len / 2 + 0.3),
        (high - 0.05, high + 0.05),
        PORCELAIN_STONE,
        shade(PORCELAIN_LEAD, 0.95),
        None,
    )
    b = side_len * 0.36
    bell = (cu - b, cu + b, cv - b, cv + b)
    zb = high + 0.1
    belfry = side_len * 0.62
    bl, bs = _hall(p, f, bell, zb, zb + belfry, PORCELAIN_STONE)
    for face in (bl, bs):
        _pane(p, face, 0, 2 * b, zb + belfry - 0.35, zb + belfry, shade(PORCELAIN_STONE, 0.9))
        for s in (b * 0.5, b * 1.5):
            arch = _arched(
                s - b * 0.32, s + b * 0.32, zb + 0.4, zb + belfry - b * 0.32 - 0.5, b * 0.32
            )
            _flat_on(p, face, arch, (40, 36, 38))
            for k in range(1, 5):
                z = zb + 0.4 + (belfry - b * 0.32 - 0.9) * k / 5
                _rod(
                    p,
                    face,
                    (s - b * 0.3, z),
                    (s + b * 0.3, z - 0.12),
                    0.07,
                    shade(PORCELAIN_STONE, 0.55),
                )
    _ledge(p, bl, -0.12, 2 * b + 0.12, zb + belfry, 0.2, 0.3, PORCELAIN_STONE)
    _ledge(p, bs, -0.12, 2 * b + 0.12, zb + belfry, 0.2, 0.3, PORCELAIN_STONE)
    zd = zb + belfry
    dome = [
        (zd, b * 1.12),
        (zd + 0.35, b * 1.08),
        (zd + 0.9, b * 0.98),
        (zd + 1.5, b * 0.76),
        (zd + 2.0, b * 0.45),
        (zd + 2.35, b * 0.2),
        (zd + 2.6, b * 0.12),
        (zd + 3.0, b * 0.1),
        (zd + 3.2, 0.0),
    ]
    _porcelain_lathe(p, f, cu, cv, dome, PORCELAIN_LEAD, 16)
    for t in np.linspace(-math.pi, math.pi, 13)[:-1]:
        if _porcelain_seen(t):
            rib = [f.at(cu + rr * math.cos(t), cv + rr * math.sin(t), zz) for zz, rr in dome[:-2]]
            for q0, q1 in pairwise(rib):
                _bar(p, q0, q1, 0.06 * M, shade(PORCELAIN_LEAD, 1.25))
    top = zd + 3.2
    x, y = f.at(cu, cv, top + 0.25)
    q = 0.28 * M
    p.ellipse(x - q, y - q, x + q, y + q, PORCELAIN_GILT)
    _rod3(p, f, (cu, cv, top), (cu, cv, top + 1.8), 0.06, PORCELAIN_IRON)
    _rod3(p, f, (cu - 0.6, cv, top + 1.5), (cu + 0.6, cv, top + 1.5), 0.06, PORCELAIN_IRON)
    vane = [
        f.at(cu + 0.1, cv, top + 1.75),
        f.at(cu + 0.9, cv, top + 1.85),
        f.at(cu + 0.7, cv, top + 1.6),
    ]
    p.polygon(vane, PORCELAIN_GILT)


def _porcelain_display_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, rng: random.Random
) -> None:
    """A tall round-headed window of the showroom `wide` across about `s` along a wall from `z0`
    up to `z1`, in a stone surround with a keystone: plate glass with the warm light of the room
    in it and shelves of china behind it, white and cobalt, a vase on each shelf."""
    r = wide / 2
    s0, s1 = s - r, s + r
    spring = z1 - r
    _flat_on(p, face, _arched(s0 - 0.24, s1 + 0.24, z0 - 0.1, spring, r + 0.24), PORCELAIN_STONE)
    _pane(p, face, s - 0.15, s + 0.15, z1 - 0.1, z1 + 0.3, shade(PORCELAIN_STONE, 1.07))
    _flat_on(p, face, _arched(s0, s1, z0, spring, r), (66, 54, 46))
    inner = _arched(s0 + 0.1, s1 - 0.1, z0 + 0.1, spring, r - 0.1)
    _flat_on(p, face, inner, (112, 92, 72))
    shelf = z0 + 0.5
    while shelf < spring - 0.2:
        _rod(p, face, (s0 + 0.1, shelf), (s1 - 0.1, shelf), 0.06, (70, 52, 40))
        a = s0 + 0.2
        while a < s1 - 0.2:
            tall = rng.choice((0.14, 0.2, 0.28))
            colour = rng.choice((PORCELAIN_CHINA, PORCELAIN_CHINA, PORCELAIN_COBALT))
            _rod(p, face, (a, shelf + 0.03), (a, shelf + tall), 0.12, colour)
            a += rng.uniform(0.16, 0.24)
        shelf += 0.62
    glint = [
        face.at(s0 + 0.1, spring),
        face.at(s0 + 0.1 + wide * 0.35, spring + r * 0.6),
        face.at(s0 + 0.1, spring + r * 0.75),
    ]
    p.glaze(glint, (236, 240, 248), 0.4)
    _rod(p, face, (s, z0 + 0.1), (s, spring + r - 0.1), 0.06, PORCELAIN_FRAME)
    _rod(p, face, (s0 + 0.1, spring), (s1 - 0.1, spring), 0.06, PORCELAIN_FRAME)
    _ledge(p, face, s0 - 0.25, s1 + 0.25, z0, 0.14, 0.14, PORCELAIN_STONE)


def _porcelain_balustrade(
    p: Painter,
    f: Frame,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    high: float = 0.9,
) -> None:
    """A stone balustrade from `a` to `b`: a plinth, a row of balusters and a coping rail."""
    (u0, v0, z), (u1, v1, _) = a, b
    length = math.hypot(u1 - u0, v1 - v0)
    n = max(2, int(length / 0.32))
    _rod3(p, f, (u0, v0, z + 0.08), (u1, v1, z + 0.08), 0.18, shade(PORCELAIN_STONE, 0.92))
    for k in range(n + 1):
        t = k / n
        u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
        _rod3(p, f, (u, v, z + 0.15), (u, v, z + high - 0.12), 0.13, shade(PORCELAIN_STONE, 0.98))
    _rod3(p, f, (u0, v0, z + high - 0.06), (u1, v1, z + high - 0.06), 0.2, PORCELAIN_STONE)
    _rod3(
        p, f, (u0, v0, z + high + 0.02), (u1, v1, z + high + 0.02), 0.1, shade(PORCELAIN_STONE, 1.1)
    )


def _porcelain_showroom(
    p: Painter,
    f: Frame,
    ground: Ground,
    high: float,
    rng: random.Random,
    lit_bays: list[float],
    side_bays: list[float],
    door: float,
) -> None:
    """The showroom where the works shows its china: one lofty storey of ashlar under a bold
    cornice, tall round-headed windows with shelves of white and cobalt china lit inside, a door
    under a portico of two columns and a pediment, a balustrade with urns round its low roof and a
    glazed lantern on top."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, ground, 0, high, PORCELAIN_STONE, shade(PORCELAIN_LEAD, 0.9))
    for face, wide, bays in ((lit, long, lit_bays), (side, deep, side_bays)):
        z = 0.0
        row = 0
        while z < high - 0.6:
            s = -(row % 2) * 0.6
            while s < wide:
                if rng.random() < 0.35:
                    tint = shade(PORCELAIN_STONE, rng.uniform(0.92, 1.06))
                    _pane(
                        p,
                        face,
                        max(s, 0) + 0.04,
                        min(s + 1.2, wide) - 0.04,
                        z + 0.04,
                        z + 0.5,
                        tint,
                    )
                s += 1.2
            _rod(p, face, (0, z + 0.55), (wide, z + 0.55), 0.03, shade(PORCELAIN_STONE, 0.82))
            z, row = z + 0.55, row + 1
        _pane(p, face, 0, wide, 0, 0.6, shade(PORCELAIN_STONE, 0.84))
        for s in bays:
            _porcelain_display_window(p, face, s, 1.2, high - 1.6, 1.5, rng)
        _ledge(p, face, -0.2, wide + 0.2, high, 0.45, 0.55, PORCELAIN_STONE)
        _shadow(p, face, 0, wide, high - 1.2, high - 0.55, 0.22)
    lu0, lu1, lv0, lv1 = u0 + long * 0.3, u1 - long * 0.3, v0 + deep * 0.3, v1 - deep * 0.3
    _block(
        p,
        f,
        _straight(lu0, lv1),
        (0, lu1 - lu0),
        (0, lv1 - lv0),
        (high, high + 0.7),
        PORCELAIN_PAINT,
        PORCELAIN_PAINT,
        0.7,
    )
    apex = ((lu0 + lu1) / 2, (lv0 + lv1) / 2, high + 2.0)
    glass = (170, 196, 212)
    for a, b in (((lu0, lv0), (lu1, lv0)), ((lu1, lv0), (lu1, lv1))):
        _face(p, f, [(*a, high + 0.7), (*b, high + 0.7), apex], glass, 0.6)
        for t in np.linspace(0, 1, 7)[1:-1]:
            foot = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, high + 0.7)
            _rod3(p, f, foot, apex, 0.05, shade(PORCELAIN_IRON, 1.6))
    _rod3(p, f, (lu1, lv0, high + 0.7), apex, 0.09, PORCELAIN_PAINT)
    _rod3(p, f, apex, (apex[0], apex[1], apex[2] + 0.6), 0.07, PORCELAIN_IRON)
    x, y = f.at(apex[0], apex[1], apex[2] + 0.65)
    q = 0.16 * M
    p.ellipse(x - q, y - q, x + q, y + q, PORCELAIN_GILT)
    _porcelain_balustrade(p, f, (u0, v0 - 0.1, high + 0.2), (u1, v0 - 0.1, high + 0.2))
    _porcelain_balustrade(p, f, (u1 + 0.1, v0, high + 0.2), (u1 + 0.1, v1, high + 0.2))
    for u, v in ((u0, v0), (u1, v0), (u1, v1)):
        _porcelain_urn(p, f, u, v, high + 0.2, 1.1)
    _porcelain_door(p, lit, door, 1.4, 2.8)
    for s in (door - 1.3, door + 1.3):
        cu, cv = lit.ground(s, 1.5)
        _cylinder(
            p, f, (cu, cv, 0.4), (cu, cv, 3.6), 0.2, PORCELAIN_STONE, cap=PORCELAIN_STONE, steps=10
        )
    _block(
        p,
        f,
        _straight(u0 + door - 1.7, v0),
        (0, 3.4),
        (0, 1.8),
        (3.6, 4.0),
        PORCELAIN_STONE,
        PORCELAIN_STONE,
        0.75,
    )
    gab = [lit.at(door - 1.75, 4.0, 1.8), lit.at(door + 1.75, 4.0, 1.8), lit.at(door, 5.0, 1.8)]
    p.polygon(gab, lit.tone(PORCELAIN_STONE, 0.96), shade(PORCELAIN_STONE, 0.7))
    _block(
        p,
        f,
        _straight(u0 + door - 2.0, v0),
        (0, 4.0),
        (0, 2.1),
        (0, 0.35),
        PORCELAIN_STONE,
        shade(PORCELAIN_STONE, 1.05),
        0.75,
    )


def _porcelain_hip_roof(
    p: Painter, f: Frame, ground: Ground, z: float, pitch: float, rng: random.Random
) -> float:
    """A hipped roof of slate over `ground`, its eaves jutting a little out at `z`, every plane
    climbing `pitch`: its two planes facing the eye with lead on the hips and ridge. Returns the
    height of its ridge."""
    e = 0.4
    u0, u1, v0, v1 = ground[0] - e, ground[1] + e, ground[2] - e, ground[3] + e
    lu, lv = u1 - u0, v1 - v0
    run = min(lu, lv) / 2
    ze = z - e * pitch
    along = ((0.0, 0.0), (run, run), (lu - run, run), (lu, 0.0))
    across = ((0.0, 0.0), (run, run), (lv - run, run), (lv, 0.0))
    front = Slope((u0, v0, ze), (1, 0), (0, 1), pitch, lu, along)
    right = Slope((u1, v0, ze), (0, 1), (-1, 0), pitch, lv, across)
    _roof_plane(p, f, front, PORCELAIN_SLATE, "slate", rng)
    _roof_plane(p, f, right, shade(PORCELAIN_SLATE, 0.84), "slate", rng)
    ridge = ze + run * pitch
    lead = shade(PORCELAIN_LEAD, 1.1)
    a, b = (u0 + run, v0 + run, ridge + 0.05), (u1 - run, v1 - run, ridge + 0.05)
    if (b[0] - a[0]) + (b[1] - a[1]) > 0.1:
        _rod3(p, f, a, b, 0.16, lead)
    _rod3(p, f, (u1, v0, ze + 0.05), (u1 - run, v0 + run, ridge + 0.05), 0.14, lead)
    _rod3(p, f, (u0, v0, ze + 0.05), a, 0.12, lead)
    _rod3(p, f, (u1, v1, ze + 0.05), b, 0.12, lead)
    return ridge


def _porcelain_chimney(
    p: Painter, f: Frame, u: float, v: float, tall: float, base: float, rng: random.Random
) -> None:
    """The mill house's chimney, modest beside a mill's: a square shaft of brick tapering from a
    plinth `base` across, iron bands round it, sooted towards its top, a cap of oversailing
    courses with a stone band, and a little coal smoke."""

    def shaft(z0: float, z1: float, h0: float, h1: float, colour: RGB, top: RGB | None) -> None:
        a = [(u - h0, v - h0, z0), (u + h0, v - h0, z0), (u + h1, v - h1, z1), (u - h1, v - h1, z1)]
        b = [(u + h0, v - h0, z0), (u + h0, v + h0, z0), (u + h1, v + h1, z1), (u + h1, v - h1, z1)]
        _face(p, f, a, colour, 0.7)
        _face(p, f, b, colour, 0.7)
        if top is not None:
            _face(
                p,
                f,
                [
                    (u - h1, v - h1, z1),
                    (u + h1, v - h1, z1),
                    (u + h1, v + h1, z1),
                    (u - h1, v + h1, z1),
                ],
                top,
            )

    h = base / 2
    shaft(0, 2.4, h + 0.35, h + 0.35, PORCELAIN_BRICK, PORCELAIN_STONE)
    shaft(2.4, 2.6, h + 0.45, h + 0.45, PORCELAIN_STONE, PORCELAIN_STONE)
    cap = tall - 1.0
    steps = 6
    for k in range(steps):
        z0, z1 = 2.6 + (cap - 2.6) * k / steps, 2.6 + (cap - 2.6) * (k + 1) / steps
        h0, h1 = h - 0.25 * k / steps, h - 0.25 * (k + 1) / steps
        tone = _porcelain_mix(PORCELAIN_BRICK, PORCELAIN_SOOT, 0.12 * k)
        shaft(z0, z1, h0, h1, tone, None)
    z = 3.0
    while z < cap - 0.2:
        hz = h - 0.25 * (z - 2.6) / (cap - 2.6)
        for side in ((u - hz, v - hz, u + hz, v - hz), (u + hz, v - hz, u + hz, v + hz)):
            if rng.random() < 0.9:
                k = rng.uniform(0.15, 0.85)
                a = (side[0] + (side[2] - side[0]) * k, side[1] + (side[3] - side[1]) * k)
                b = (a[0] + (side[2] - side[0]) * 0.2, a[1] + (side[3] - side[1]) * 0.2)
                _rod3(
                    p, f, (*a, z), (*b, z), 0.08, shade(PORCELAIN_BRICK, rng.choice((0.85, 1.12)))
                )
        z += 0.3
    for t in (0.3, 0.62):
        zb = 2.6 + (cap - 2.6) * t
        hz = h - 0.25 * t + 0.03
        _rod3(p, f, (u - hz, v - hz, zb), (u + hz, v - hz, zb), 0.1, PORCELAIN_IRON)
        _rod3(p, f, (u + hz, v - hz, zb), (u + hz, v + hz, zb), 0.1, PORCELAIN_IRON)
    ht = h - 0.25
    soot = _porcelain_mix(PORCELAIN_BRICK, PORCELAIN_SOOT, 0.7)
    shaft(cap, cap + 0.3, ht + 0.12, ht + 0.22, PORCELAIN_STONE, None)
    shaft(cap + 0.3, tall, ht + 0.22, ht + 0.28, soot, shade(PORCELAIN_SOOT, 1.2))
    mx, my = f.at(u, v, tall)
    q = (ht + 0.05) * M
    p.polygon([(mx - q, my), (mx, my - q / 2), (mx + q, my), (mx, my + q / 2)], (24, 20, 20))
    _porcelain_smoke(p, mx + 0.1 * M, my - 0.2 * M, 3, 0.7)


def _porcelain_louvre(
    p: Painter, f: Frame, at, a0: float, a1: float, z: float, wide: float
) -> None:
    """A louvred ventilator riding a ridge from `a0` to `a1` along a local frame `at` (a along the
    ridge, s towards the eye) at `z`: slatted sides under a little slate roof of its own."""
    w = wide / 2
    _block(p, f, at, (a0, a1), (-w, w), (z, z + 0.7), (44, 40, 40), None, 0.7)
    for k in range(4):
        zz = z + 0.12 + 0.15 * k
        _rod3(p, f, at(a0, w + 0.01, zz), at(a1, w + 0.01, zz - 0.05), 0.05, (120, 112, 100))
    roof = [at(a0 - 0.2, w + 0.25, z + 0.62), at(a1 + 0.2, w + 0.25, z + 0.62)]
    roof += [at(a1 + 0.2, 0, z + 1.05), at(a0 - 0.2, 0, z + 1.05)]
    _face(p, f, roof, PORCELAIN_SLATE, 0.6)
    end = [at(a1 + 0.2, w + 0.25, z + 0.62), at(a1 + 0.2, -w - 0.25, z + 0.62)]
    end += [at(a1 + 0.2, 0, z + 1.05)]
    _face(p, f, end, shade(PORCELAIN_SLATE, 0.8), 0.6)


def _porcelain_slip_house(
    p: Painter,
    f: Frame,
    ground: Ground,
    eaves: float,
    rise: float,
    rng: random.Random,
    lit_bays: list[float],
    side_bays: list[float],
    doors: tuple[tuple[str, float], ...],
    ridge: str = "v",
) -> tuple[Face, Face]:
    """The slip house where the clay is blunged into slip: one low storey of brick under slate
    with a louvred ventilator along its ridge to let the steam of the drying kilns out, small
    windows and wide boarded doors (`doors`: on the lit or the shaded wall, how far along it).
    Returns its lit and shaded walls."""
    u0, u1, v0, v1 = ground
    lit, side, _ = _porcelain_range(
        p, f, ground, (0.35,), eaves, rise, rng, lit_bays, side_bays, ridge=ridge, cols=2
    )
    for which, s in doors:
        _porcelain_barn_door(p, lit if which == "lit" else side, s, 1.8, 2.5)
    if ridge == "v":

        def at(a: float, s: float, h: float) -> tuple[float, float, float]:
            return (u0 + u1) / 2 + s, v1 - a, h

        span = (v1 - v0) * 0.22, (v1 - v0) * 0.78
    else:
        at = _straight(u0, (v0 + v1) / 2)
        span = (u1 - u0) * 0.22, (u1 - u0) * 0.78
    _porcelain_louvre(p, f, at, *span, eaves + rise - 0.1, 0.9)
    return lit, side


def _porcelain_barn_door(p: Painter, face: Face, s: float, wide: float, tall: float) -> None:
    """Wide double doors of boards painted dark green under a brick arch, one leaf ajar."""
    s0, s1 = s - wide / 2, s + wide / 2
    _flat_on(p, face, _arched(s0 - 0.16, s1 + 0.16, 0, tall, 0.32), shade(PORCELAIN_BRICK, 1.15))
    _flat_on(p, face, _arched(s0, s1, 0, tall, 0.18), (30, 26, 24))
    _pane(p, face, s0 + 0.04, s - 0.03, 0.02, tall - 0.04, PORCELAIN_DOOR)
    _pane(p, face, s + 0.25, s1 - 0.04, 0.02, tall - 0.04, shade(PORCELAIN_DOOR, 0.85))
    x = s0 + 0.18
    while x < s1 - 0.1:
        if not s - 0.03 < x < s + 0.25:
            _rod(p, face, (x, 0.05), (x, tall - 0.1), 0.03, shade(PORCELAIN_DOOR, 0.7))
        x += 0.2
    _rod(p, face, (s0 + 0.05, tall * 0.3), (s - 0.05, tall * 0.7), 0.06, shade(PORCELAIN_DOOR, 1.2))


def _porcelain_mill_house(
    p: Painter,
    f: Frame,
    ground: Ground,
    eaves: float,
    rng: random.Random,
    lit_bays: list[float],
    side_bays: list[float],
) -> None:
    """The mill house where the engine grinds the flint and the bone: one tall storey of brick
    with quoins, tall round-headed windows under arches of rubbed brick and a hipped roof of
    slate."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, 0, eaves, PORCELAIN_BRICK)
    for face, wide, bays in ((lit, u1 - u0, lit_bays), (side, v1 - v0, side_bays)):
        _porcelain_brick_wall(p, face, wide, eaves, rng)
        _porcelain_quoins(p, face, wide, 0.5, eaves - 0.3)
        for s in bays:
            _porcelain_window(p, face, s, 1.0, eaves - 1.0, 1.2, 3, 5, "round")
        _ledge(p, face, -0.05, wide + 0.05, eaves, 0.2, 0.25, PORCELAIN_STONE)
        _shadow(p, face, 0, wide, eaves - 0.8, eaves - 0.25, 0.2)
    _porcelain_hip_roof(p, f, ground, eaves, 0.7, rng)


# Wares, stacks and goods.


def _porcelain_saggars(
    p: Painter, f: Frame, u: float, v: float, count: int, rng: random.Random
) -> None:
    """A bung of round fireclay saggars stacked `count` high at (u, v), each a touch askew and
    scorched a shade of its own, the wad of clay sealing each to the next showing as a pale
    line and its rim as a dark one."""
    z = 0.0
    for _ in range(count):
        du, dv = rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)
        tint = shade(PORCELAIN_SAGGAR, rng.uniform(0.84, 1.04))
        cu, cv = u + du, v + dv
        _cylinder(p, f, (cu, cv, z), (cu, cv, z + 0.23), 0.3, tint, cap=shade(tint, 0.92), steps=12)
        rows = [(z, 0.3), (z + 0.24, 0.3)]
        _porcelain_hoop(p, f, cu, cv, rows, z + 0.2, 0.05, shade(tint, 0.6))
        _porcelain_hoop(p, f, cu, cv, rows, z + 0.02, 0.025, shade(PORCELAIN_SAGGAR, 1.18))
        z += 0.25


def _porcelain_bungs(
    p: Painter, f: Frame, u: float, v: float, high: tuple[int, ...], rng: random.Random
) -> None:
    """A cluster of bungs of saggars set down by an oven at (u, v), the farthest first, each of
    `high` saggars."""
    spots = ((0.0, 0.62), (-0.62, 0.0), (0.0, 0.0), (0.62, 0.0), (0.0, -0.62), (0.62, -0.62))
    for (du, dv), n in sorted(zip(spots, high, strict=False), key=lambda e: e[0][0] - e[0][1]):
        _porcelain_saggars(p, f, u + du, v + dv, n, rng)


def _porcelain_ware(
    p: Painter, f: Frame, u: float, v: float, z: float, kind: int, colour: RGB
) -> None:
    """A piece of china standing at (u, v, z): a cup, a plate on edge, a jug or a vase, white or
    the cream of unfired greenware, painted in cobalt if it is china."""
    rows = {
        0: [(0.0, 0.05), (0.02, 0.06), (0.1, 0.07)],
        1: [(0.0, 0.05), (0.06, 0.07), (0.16, 0.05), (0.2, 0.04)],
        2: [(0.0, 0.05), (0.08, 0.09), (0.2, 0.06), (0.28, 0.04), (0.32, 0.06)],
    }[kind % 3]
    _porcelain_lathe(p, f, u, v, [(z + a, b) for a, b in rows], colour, 8)
    if colour == PORCELAIN_CHINA and kind % 3 != 0:
        zb = z + rows[-1][0] * 0.55
        r = _porcelain_radius([(z + a, b) for a, b in rows], zb)
        _rod3(
            p,
            f,
            (u - r * 0.7, v - r * 0.7, zb),
            (u + r * 0.7, v - r * 0.7, zb),
            0.035,
            PORCELAIN_COBALT,
        )


def _porcelain_fleck(
    p: Painter, f: Frame, u: float, v: float, z: float, size: float, colour: RGB
) -> None:
    """A fleck `size` metres across lying at (u, v, z), such as a lump of coal or a shard."""
    h = size / 2
    p.polygon([f.at(u - h, v, z), f.at(u, v - h, z), f.at(u + h, v, z), f.at(u, v + h, z)], colour)


def _porcelain_board(
    p: Painter,
    f: Frame,
    a: tuple[float, float, float],
    long: float,
    along: tuple[float, float],
    colour: RGB,
    rng: random.Random,
) -> None:
    """A long board of ware `long` metres from `a` along `along`: a plank set with a row of cups
    and jugs, of white china painted in cobalt or of cream greenware."""
    u, v, z = a
    du, dv = along
    end = (u + du * long, v + dv * long, z)
    _rod3(p, f, (u, v, z - 0.03), end, 0.2, PORCELAIN_PLANK)
    _rod3(p, f, (u, v, z), end, 0.12, shade(PORCELAIN_PLANK, 1.25))
    n = max(2, int(long / 0.2))
    for k in range(n):
        t = (k + 0.5) / n
        _porcelain_ware(p, f, u + du * long * t, v + dv * long * t, z, rng.randrange(3), colour)


def _porcelain_plate(p: Painter, f: Frame, u: float, v: float, z: float, r: float = 0.13) -> None:
    """A plate of white china lying at (u, v, z), its cobalt pattern round the rim."""
    x, y = f.at(u, v, z)
    q = r * M
    p.ellipse(x - q * 1.4, y - q * 0.7, x + q * 1.4, y + q * 0.7, PORCELAIN_COBALT)
    p.ellipse(x - q, y - q * 0.5, x + q, y + q * 0.5, PORCELAIN_CHINA)


def _porcelain_crate(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z: float,
    rng: random.Random,
    open_: bool = False,
    size: tuple[float, float, float] = (1.0, 0.75, 0.7),
) -> None:
    """A crate of pale pine with its near corner at (u, v, z), battens round it, and if `open_`
    its lid off: the straw it is packed with and the white and cobalt china nested in it."""
    lu, lv, h = size
    at = _straight(u, v + lv, z)
    top = PORCELAIN_STRAW if open_ else shade(PORCELAIN_PINE, 1.08)
    _block(p, f, at, (0, lu), (0, lv), (0, h), PORCELAIN_PINE, top, 0.75)
    bat = shade(PORCELAIN_PINE, 0.78)
    for x in (u + 0.05, u + lu - 0.05):
        _rod3(p, f, (x, v - 0.01, z), (x, v - 0.01, z + h), 0.08, bat)
    for zz in (z + 0.08, z + h - 0.08):
        _rod3(p, f, (u, v - 0.01, zz), (u + lu, v - 0.01, zz), 0.08, bat)
    _rod3(p, f, (u + lu + 0.01, v, z + h * 0.5), (u + lu + 0.01, v + lv, z + h * 0.5), 0.07, bat)
    if open_:
        for _ in range(7):
            su, sv = u + rng.uniform(0.1, lu - 0.1), v + rng.uniform(0.1, lv - 0.1)
            _rod3(
                p,
                f,
                (su, sv, z + h + 0.02),
                (su + 0.18, sv + rng.uniform(-0.1, 0.1), z + h + 0.06),
                0.04,
                shade(PORCELAIN_STRAW, 1.12),
            )
        for k, (a, b) in enumerate(((0.3, 0.3), (0.62, 0.45), (0.45, 0.6))):
            _porcelain_plate(p, f, u + a * lu, v + b * lv, z + h + 0.06 + 0.02 * k)
        _porcelain_ware(p, f, u + 0.8 * lu, v + 0.3 * lv, z + h, 2, PORCELAIN_CHINA)


def _porcelain_ware_stand(
    p: Painter, f: Frame, u: float, v: float, long: float, rng: random.Random, colour: RGB
) -> None:
    """A stand of oak trestles along u at (u, v) with three boards of ware on it, two shelves
    high."""
    post = shade(PORCELAIN_PLANK, 0.8)
    for a in (u, u + long):
        for dv in (0.0, 0.5):
            _rod3(p, f, (a, v + dv, 0), (a, v + dv, 1.45), 0.08, post)
    for zz in (0.7, 1.35):
        _rod3(p, f, (u, v + 0.5, zz), (u + long, v + 0.5, zz), 0.07, post)
        for dv in (0.12, 0.38):
            _porcelain_board(p, f, (u + 0.05, v + dv, zz), long - 0.1, (1, 0), colour, rng)


def _porcelain_heap(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    high: float,
    colour: RGB,
    bits: tuple[RGB, ...],
    count: int,
    size: float,
    rng: random.Random,
) -> None:
    """A heap of loose stuff `r` round and `high` at (u, v), its lumps showing on the side facing
    the eye, each of one of `bits`."""
    rows = [(0.0, r), (high * 0.35, r * 0.78), (high * 0.7, r * 0.46), (high * 0.92, r * 0.18)]
    rows.append((high, 0.0))
    _porcelain_lathe(p, f, u, v, rows, colour, 14)
    for _ in range(count):
        t = rng.uniform(-2.3, 0.75)
        q = math.sqrt(rng.uniform(0.02, 0.95)) * r
        hz = high * (1 - q / r) ** 1.2
        cu, cv = u + q * math.cos(t), v + q * math.sin(t)
        _porcelain_fleck(p, f, cu, cv, hz + 0.02, size * rng.uniform(0.7, 1.3), rng.choice(bits))


def _porcelain_coal(p: Painter, f: Frame, u: float, v: float, r: float, rng: random.Random) -> None:
    """A heap of coal for firing the ovens at (u, v), its lumps catching the light."""
    bits = (shade(PORCELAIN_COAL, 1.9), shade(PORCELAIN_COAL, 1.4), shade(PORCELAIN_COAL, 0.7))
    _porcelain_heap(p, f, u, v, r, r * 0.85, PORCELAIN_COAL, bits, int(r * 60), 0.18, rng)


def _porcelain_clay_heap(
    p: Painter, f: Frame, u: float, v: float, r: float, rng: random.Random
) -> None:
    """A heap of white china clay in lumps, tipped by the slip house door."""
    bits = (shade(PORCELAIN_CLAY, 0.84), shade(PORCELAIN_CLAY, 1.04), (214, 206, 186))
    _porcelain_heap(p, f, u, v, r, r * 0.6, PORCELAIN_CLAY, bits, int(r * 40), 0.2, rng)


def _porcelain_shraff(
    p: Painter, f: Frame, u: float, v: float, r: float, rng: random.Random
) -> None:
    """The shraff heap: broken china and spent saggars tipped in a corner of the yard, fireclay
    flecked white and cobalt."""
    bits = (PORCELAIN_CHINA, PORCELAIN_CHINA, PORCELAIN_COBALT, shade(PORCELAIN_SAGGAR, 0.78))
    _porcelain_heap(
        p, f, u, v, r, r * 0.7, shade(PORCELAIN_SAGGAR, 0.92), bits, int(r * 60), 0.14, rng
    )


# People and carts.


def _porcelain_hand(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    look: int,
    rng: random.Random,
    carry: str | None = None,
    woman: bool = False,
) -> None:
    """A potbank hand standing at (u, v) at true size: a man in shirtsleeves, waistcoat and cap,
    or a woman in a long skirt and white apron; carrying a long board of ware on his shoulder
    (`board` of greenware, `china` of glazed china) or a saggar on his head (`saggar`)."""
    coat, apron = PORCELAIN_CLOTHES[look % len(PORCELAIN_CLOTHES)]
    x, y = f.at(u, v)
    s = 1.1 * M

    def poly(points: list[tuple[float, float]], colour: RGB) -> None:
        p.polygon([(x + a * s, y - b * s) for a, b in points], colour)

    p.blob(x - 0.3 * s, y - 0.08 * s, x + 0.4 * s, y + 0.12 * s, (40, 34, 30), 120)
    if woman:
        poly([(-0.3, 0), (0.3, 0), (0.2, 0.95), (-0.2, 0.95)], coat)
        poly([(0.06, 0), (0.3, 0), (0.2, 0.95), (0.06, 0.95)], shade(coat, 0.75))
        poly([(-0.17, 0.08), (0.05, 0.08), (0.05, 0.95), (-0.15, 0.95)], apron)
        poly([(-0.2, 0.92), (0.2, 0.92), (0.18, 1.45), (-0.18, 1.45)], shade(apron, 0.95))
        poly([(0.05, 0.92), (0.2, 0.92), (0.18, 1.45), (0.05, 1.45)], shade(apron, 0.75))
        p.blob(x - 0.11 * s, y - 1.68 * s, x + 0.11 * s, y - 1.44 * s, PORCELAIN_SKIN)
        p.blob(x - 0.13 * s, y - 1.74 * s, x + 0.12 * s, y - 1.6 * s, (90, 66, 46))
    else:
        for d, k in ((-0.1, 1.0), (0.1, 0.8)):
            _bar(p, (x + d * s, y), (x + d * s, y - 0.85 * s), 0.16 * s, shade((56, 54, 58), k))
        poly([(-0.22, 0.82), (0.22, 0.82), (0.2, 1.46), (-0.2, 1.46)], apron)
        poly([(0.04, 0.82), (0.22, 0.82), (0.2, 1.46), (0.04, 1.46)], shade(apron, 0.78))
        poly([(-0.14, 0.86), (0.12, 0.86), (0.1, 1.42), (-0.12, 1.42)], coat)
        p.blob(x - 0.12 * s, y - 1.74 * s, x + 0.12 * s, y - 1.48 * s, PORCELAIN_SKIN)
        p.blob(x - 0.15 * s, y - 1.8 * s, x + 0.16 * s, y - 1.65 * s, (64, 60, 58))
    if carry in ("board", "china"):
        colour = PORCELAIN_GREENWARE if carry == "board" else PORCELAIN_CHINA
        _porcelain_board(p, f, (u - 0.9, v + 0.05, 1.62), 1.8, (1, 0), colour, rng)
        _bar(p, (x + 0.18 * s, y - 1.35 * s), (x + 0.3 * s, y - 1.62 * s), 0.12 * s, PORCELAIN_SKIN)
    elif carry == "saggar":
        top = 1.78 if not woman else 1.74
        _cylinder(
            p,
            f,
            (u, v, top),
            (u, v, top + 0.26),
            0.3,
            PORCELAIN_SAGGAR,
            cap=PORCELAIN_SAGGAR,
            steps=10,
        )
        for d in (-0.2, 0.2):
            _bar(
                p,
                (x + d * s, y - 1.3 * s),
                (x + d * 1.3 * s, y - 1.85 * s),
                0.1 * s,
                PORCELAIN_SKIN,
            )


def _porcelain_cart(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    rng: random.Random,
    crates: int = 4,
    along: str = "u",
) -> None:
    """A works dray standing at (u, v), its horse in the shafts towards +u, or towards -v if it
    stands `along` v: four spoked wheels under a flat bed loaded with crates of china packed in
    straw, one of them open."""
    if along == "u":
        at = _straight(u, v)
        horse = _straight(u + 4.7, v)
    else:

        def at(a: float, s: float, h: float) -> tuple[float, float, float]:
            return u + s, v - a, h

        def horse(a: float, s: float, h: float) -> tuple[float, float, float]:
            return u + s, v - 4.7 - a, h

    body = (70, 58, 50)
    for a, r in ((0.6, 0.42), (2.6, 0.5)):
        _lux_wheel(p, f, at, a, -0.7, r, body)
    _block(p, f, at, (0.0, 3.3), (-0.75, 0.75), (0.9, 1.05), body, shade(body, 1.25), 0.7)
    spots = [(0.1, -0.74), (1.15, -0.74), (2.2, -0.74), (0.1, 0.04), (1.15, 0.04), (2.2, 0.04)]
    for k, (a, s0) in enumerate(spots[:crates]):
        if along == "u":
            corner, size = (u + a, v - s0 - 0.72), (1.0, 0.72, 0.68)
        else:
            corner, size = (u + s0, v - a - 1.0), (0.72, 1.0, 0.68)
        _porcelain_crate(p, f, *corner, 1.05, rng, k == crates - 1, size)
    for side in (-0.55, 0.55):
        _rod3(p, f, at(3.3, side, 1.0), at(5.4, side * 0.8, 1.25), 0.08, shade(body, 0.8))
    _lux_horse(p, f, horse, PORCELAIN_HORSE, (40, 32, 28))
    for a, r in ((0.6, 0.42), (2.6, 0.5)):
        _lux_wheel(p, f, at, a, 0.7, r, body)


def _porcelain_clay_bins(
    p: Painter, f: Frame, u0: float, u1: float, v0: float, bins: int, rng: random.Random
) -> None:
    """Open bins of clay in a row back along v from `v0`, between `u0` and `u1`: low brick walls
    round three sides of each, the white china clay come from Cornwall heaped in some and the
    cream ball clay of Dorset in the others."""
    deep = 3.2
    for k in reversed(range(bins)):
        b0 = v0 + k * deep
        _block(
            p,
            f,
            _straight(u0, b0 + deep),
            (0, 0.3),
            (0, deep),
            (0, 1.1),
            PORCELAIN_BRICK,
            shade(PORCELAIN_STONE, 0.9),
            0.7,
        )
        _block(
            p,
            f,
            _straight(u0, b0 + deep),
            (0, u1 - u0),
            (-0.15, 0.15),
            (0, 1.1),
            PORCELAIN_BRICK,
            shade(PORCELAIN_STONE, 0.9),
            0.7,
        )
        clay = PORCELAIN_CLAY if k % 2 == 0 else (214, 200, 168)
        bits = (shade(clay, 0.84), shade(clay, 1.04), shade(clay, 0.92))
        _porcelain_heap(
            p,
            f,
            (u0 + u1) / 2 - 0.2,
            b0 + deep / 2,
            min(1.6, (u1 - u0) / 2),
            1.4,
            clay,
            bits,
            40,
            0.22,
            rng,
        )
    _block(
        p,
        f,
        _straight(u0, v0),
        (0, u1 - u0),
        (-0.15, 0.15),
        (0, 1.1),
        PORCELAIN_BRICK,
        shade(PORCELAIN_STONE, 0.9),
        0.7,
    )


def _porcelain_lamp(p: Painter, f: Frame, u: float, v: float) -> None:
    """A cast-iron gas lamp on a fluted post."""
    _rod3(p, f, (u, v, 0), (u, v, 3.0), 0.14, PORCELAIN_IRON)
    _rod3(p, f, (u, v, 0), (u, v, 0.5), 0.24, PORCELAIN_IRON)
    _block(
        p,
        f,
        _straight(u, v),
        (-0.18, 0.18),
        (-0.18, 0.18),
        (3.0, 3.5),
        (236, 226, 170),
        (236, 226, 170),
        0.6,
    )
    x, y = f.at(u, v, 3.62)
    q = 0.22 * M
    p.polygon([(x - q, y + q * 0.3), (x, y - q), (x + q, y + q * 0.3)], PORCELAIN_IRON)


# The works.


def porcelain_works() -> Sprite:
    """A compact potbank of about 1800 round a yard: a Georgian front of two storeys of smoky
    red-brown brick on a plinth of blue brick, its small-paned windows under arches of rubbed
    brick, a pediment with a round window and a stone urn over the arched cart way; a workshop
    range behind with a long row of small-paned windows; a low slip house with a louvred
    ventilator on its ridge; and in the yard between them one bottle oven, its sooty neck peeping
    over the roofs. In the yard crates packed in straw with white and cobalt china, boards of
    ware on a stand and hands carrying them; before the gate a dray loaded with crates."""
    rng = random.Random(1796)
    p, f = _porcelain_frame(58, 42, (28, 29), (11.0, 8.5))
    grounds.lay_ground(
        p,
        f,
        [(1.5, 0.0), (16.0, 0.0), (17.0, -3.0), (16.0, -6.2), (4.0, -6.8), (0.5, -3.5)],
        "flagstones",
        seed=2,
    )
    grounds.lay_ground(
        p, f, [(7.0, 0.0), (10.0, 0.0), (10.6, -5.0), (6.6, -5.2)], "setts", seed=3, fray=0.5
    )
    grounds.lay_ground(
        p,
        f,
        [(16.5, -0.6), (22.5, -1.4), (24.8, 2.0), (25.0, 10.5), (17.0, 11.0)],
        "setts",
        seed=4,
    )
    _porcelain_range(
        p,
        f,
        (0.0, 17.0, 14.5, 20.0),
        (0.4, 3.0),
        6.0,
        2.2,
        rng,
        [1.0 + 1.9 * k for k in range(9)],
        [1.4, 3.8],
        stacks=(4.0, 13.0),
    )
    _porcelain_oven(p, f, 8.5, 10.6, 3.1, 12.2, rng, True, 3, -0.2)
    _porcelain_slip_house(
        p,
        f,
        (17.5, 23.0, 11.0, 20.0),
        3.8,
        1.8,
        rng,
        [1.4, 4.2],
        [1.4, 5.8, 7.8],
        (("lit", 2.8), ("side", 3.6)),
    )
    _porcelain_shade(p, f, (0.0, 17.0, 0.0, 6.5), 3.0)
    lit, side, _ = _porcelain_range(
        p,
        f,
        (0.0, 17.0, 0.0, 6.5),
        (0.4, 3.3),
        6.6,
        2.4,
        rng,
        [1.4, 3.6, 5.8, 11.2, 13.4, 15.6],
        [1.6, 4.9],
        band=True,
        stacks=(2.0, 15.0),
    )
    _porcelain_window(p, lit, 8.5, 4.7, 5.9, 0.9, 3, 2, "stone")
    _porcelain_gateway(p, lit, 8.5, 2.8, 3.9, rng)
    _porcelain_pediment(p, f, lit, 6.1, 10.9, 6.6, 2.1, rng)
    _porcelain_door(p, side, 3.3, 1.0, 2.2, False)
    _porcelain_ware_stand(p, f, 18.2, 6.6, 2.6, rng, PORCELAIN_CHINA)
    _porcelain_ware_stand(p, f, 21.6, 7.2, 2.2, rng, PORCELAIN_GREENWARE)
    _porcelain_hand(p, f, 20.0, 4.4, 3, rng, "board")
    for u, v, o in ((21.6, 1.6, True), (22.8, 2.2, False), (22.2, 0.4, False)):
        _porcelain_crate(p, f, u, v, 0.0, rng, o)
    _porcelain_hand(p, f, 19.4, 1.4, 0, rng, woman=True)
    _porcelain_lamp(p, f, 5.9, -1.0)
    _porcelain_ware_stand(p, f, 1.4, -4.2, 2.6, rng, PORCELAIN_CHINA)
    _porcelain_hand(p, f, 4.6, -2.4, 2, rng, woman=True)
    _porcelain_crate(p, f, 10.4, -1.6, 0.0, rng, True)
    _porcelain_crate(p, f, 11.6, -1.0, 0.0, rng)
    _porcelain_hand(p, f, 13.0, -1.8, 1, rng, "china")
    _porcelain_cart(p, f, 8.4, -4.4, rng, 4)
    return p.sprite()


def big_porcelain_works() -> Sprite:
    """A full potbank of the 1850s round a yard of setts: a grand front of brick dressed in stone,
    two-storey wings either side of a three-storey middle with quoins and a pediment under a white
    cupola with a clock, an arched cart way through it; long workshop ranges with rows of
    small-paned windows round the yard; a tall mill house with round-headed windows and its own
    modest chimney, and a low slip house with a louvred ventilator; two bottle ovens in the yard,
    their sooty necks peeping over the roofs, one firing. In the yard a dray being loaded with
    crates of white and cobalt china packed in straw, boards of ware set out on stands and hands
    carrying them, and white clay heaped by the slip house."""
    rng = random.Random(1851)
    p, f = _porcelain_frame(72, 52, (34, 34), (17.0, 12.0))
    grounds.lay_ground(
        p,
        f,
        [(0.5, 0.0), (23.5, 0.0), (25.0, -3.5), (23.0, -8.0), (2.5, -8.5), (-0.8, -4.0)],
        "flagstones",
        seed=12,
    )
    grounds.lay_ground(
        p, f, [(10.6, -0.9), (13.4, -0.9), (14.0, -7.5), (10.0, -7.5)], "setts", seed=14, fray=0.5
    )
    grounds.lay_ground(
        p,
        f,
        [(24.0, -0.6), (31.0, -2.0), (35.5, 2.0), (36.0, 12.5), (24.0, 14.0)],
        "setts",
        seed=13,
    )
    _porcelain_range(
        p,
        f,
        (-5.5, 29.0, 21.0, 26.5),
        (0.4, 3.3),
        6.6,
        2.4,
        rng,
        [1.0 + 1.9 * k for k in range(18)],
        [1.4, 4.0],
        stacks=(5.0, 15.0, 25.0),
    )
    _porcelain_range(
        p, f, (-5.5, 0.0, 7.0, 21.0), (0.35,), 4.6, 1.6, rng, [], [], ridge="v", ends=(0.35, 0.0)
    )
    _porcelain_chimney(p, f, 30.6, 22.6, 15.0, 1.3, rng)
    _porcelain_oven(p, f, 7.0, 14.0, 3.1, 12.4, rng, False, 0)
    _porcelain_oven(p, f, 15.5, 12.8, 3.3, 13.0, rng, True, 3, -0.3)
    _porcelain_mill_house(
        p, f, (23.5, 29.5, 12.5, 19.0), 7.0, rng, [1.5, 3.0, 4.5], [1.6, 3.25, 4.9]
    )
    _porcelain_slip_house(
        p,
        f,
        (32.0, 37.0, 11.0, 24.0),
        3.8,
        1.8,
        rng,
        [],
        [1.4, 5.2, 7.2, 11.6],
        (("lit", 2.5), ("side", 9.4), ("side", 3.3)),
    )
    _porcelain_shade(p, f, (0.0, 24.0, 0.0, 7.0), 3.5)
    _porcelain_range(
        p,
        f,
        (0.0, 8.5, 0.0, 7.0),
        (0.4, 3.6),
        7.2,
        2.6,
        rng,
        [1.4, 3.6, 5.8, 7.6],
        [],
        band=True,
        stacks=(2.5,),
        ends=(0.35, 0.0),
    )
    _porcelain_pavilion(
        p,
        f,
        (8.5, 15.5, -0.9, 7.6),
        (0.4, 3.6, 6.9),
        10.4,
        2.8,
        rng,
        [1.4, 3.5, 5.6],
        [1.6, 4.3, 7.0],
        (3.5, 3.0, 4.2),
    )
    _porcelain_cupola(p, f, 12.0, 4.6, 12.5, 2.2)
    _, side, _ = _porcelain_range(
        p,
        f,
        (15.5, 24.0, 0.0, 7.0),
        (0.4, 3.6),
        7.2,
        2.6,
        rng,
        [0.9, 2.9, 5.1, 7.3],
        [1.6, 4.2],
        band=True,
        stacks=(6.0,),
        ends=(0.0, 0.35),
    )
    _porcelain_door(p, side, 5.0, 1.0, 2.2, False)
    _porcelain_clay_heap(p, f, 34.0, 8.6, 1.3, rng)
    _porcelain_ware_stand(p, f, 26.0, 9.4, 2.6, rng, PORCELAIN_GREENWARE)
    _porcelain_ware_stand(p, f, 29.6, 9.8, 2.4, rng, PORCELAIN_CHINA)
    _porcelain_hand(p, f, 28.8, 6.4, 0, rng, "board")
    _porcelain_hand(p, f, 32.4, 5.2, 3, rng, "china")
    for u, v, o in ((30.0, 3.2, True), (31.2, 3.8, False), (30.6, 2.0, False), (31.8, 2.6, True)):
        _porcelain_crate(p, f, u, v, 0.0, rng, o)
    _porcelain_cart(p, f, 24.6, 0.8, rng, 5)
    _porcelain_lamp(p, f, 8.0, -1.4)
    _porcelain_lamp(p, f, 16.0, -1.4)
    _porcelain_ware_stand(p, f, 1.2, -5.0, 2.8, rng, PORCELAIN_CHINA)
    _porcelain_hand(p, f, 4.8, -3.2, 3, rng, woman=True)
    for u, v, o in ((15.4, -2.2, True), (16.6, -1.6, False)):
        _porcelain_crate(p, f, u, v, 0.0, rng, o)
    _porcelain_hand(p, f, 18.4, -2.6, 2, rng, "china")
    _porcelain_cart(p, f, 4.0, -6.6, rng, 5)
    return p.sprite()


def mega_porcelain_works() -> Sprite:
    """A royal porcelain manufactory filling its cell: a palatial front of three storeys of brick
    dressed in stone with a clock tower over its arched gateway, a belfry and a lead cupola
    crowned with a gilt vane; beside it a showroom of ashlar under a balustrade with urns, its
    tall arched windows full of white and cobalt china and a portico at its door; long workshop
    ranges with rows of small-paned windows round a great yard of setts, a mill house with its
    chimney and a slip house with a louvred ventilator; three bottle ovens in the yard peeping over
    the roofs, one firing; and drays loaded with crates of china packed in straw at the gate and
    in the yard, boards of ware on stands, clay in its bins and hands at work."""
    rng = random.Random(1710)
    p, f = _porcelain_frame(70, 56, (35, 36), (0.0, 0.0))
    grounds.lay_ground(
        p,
        f,
        [(-16.4, -21.0), (18.5, -21.0), (19.5, -23.2), (8.0, -26.5), (-8.5, -29.5), (-13.6, -24.4)],
        "flagstones",
        seed=22,
    )
    grounds.lay_ground(
        p,
        f,
        [(-8.6, -21.5), (-5.8, -21.5), (-5.0, -28.0), (-9.2, -28.6)],
        "setts",
        seed=24,
        fray=0.5,
    )
    grounds.lay_ground(
        p,
        f,
        [
            (-6.0, -13.0),
            (18.0, -12.5),
            (22.5, -9.0),
            (26.0, 4.0),
            (24.5, 12.5),
            (19.0, 15.0),
            (-15.0, 15.0),
            (-15.0, -13.0),
        ],
        "setts",
        seed=23,
    )
    _porcelain_range(
        p,
        f,
        (-19.0, 19.0, 15.0, 21.0),
        (0.4, 3.4, 6.4),
        9.4,
        2.8,
        rng,
        [1.0 + 1.9 * k for k in range(20)],
        [1.5, 4.5],
        stacks=(7.0, 17.0, 27.0, 35.0),
        band=True,
    )
    _porcelain_range(
        p,
        f,
        (-19.0, -14.0, -13.0, 15.0),
        (0.4, 3.4),
        6.8,
        2.2,
        rng,
        [],
        [],
        ridge="v",
        stacks=(8.0, 20.0),
        ends=(0.0, 0.0),
    )
    _porcelain_oven(p, f, -10.4, -6.0, 3.2, 12.8, rng, False, 0)
    _porcelain_shraff(p, f, -11.8, 13.2, 1.4, rng)
    for k, u in enumerate((-12.6, -9.4, -6.2, -3.0)):
        colour = PORCELAIN_CHINA if k % 2 else PORCELAIN_GREENWARE
        _porcelain_ware_stand(p, f, u, 10.8, 2.6, rng, colour)
    _porcelain_hand(p, f, -1.6, 9.0, 0, rng, "board")
    _porcelain_hand(p, f, -6.4, 9.2, 2, rng, woman=True)
    _porcelain_cart(p, f, -13.2, 7.4, rng, 6)
    _porcelain_bungs(p, f, -8.8, 3.0, (6, 7, 5, 6, 7), rng)
    _porcelain_chimney(p, f, 18.6, 12.4, 16.0, 1.4, rng)
    _porcelain_oven(p, f, -3.5, 1.5, 3.4, 13.4, rng, True, 3, -0.3)
    _porcelain_coal(p, f, 2.4, 3.4, 1.3, rng)
    _porcelain_bungs(p, f, 1.0, -1.4, (6, 7, 6), rng)
    _porcelain_hand(p, f, 1.4, 1.2, 1, rng, "saggar")
    _porcelain_mill_house(
        p, f, (9.0, 16.5, 4.0, 11.5), 7.4, rng, [1.5, 3.75, 6.0], [1.6, 3.75, 5.9]
    )
    _porcelain_oven(p, f, 4.5, -6.5, 3.2, 12.6, rng, False, 0, -0.6)
    _porcelain_slip_house(
        p,
        f,
        (13.0, 19.0, -9.5, -1.5),
        3.9,
        1.8,
        rng,
        [1.5, 4.5],
        [1.4, 6.6],
        (("side", 4.0),),
    )
    _porcelain_clay_bins(p, f, 21.0, 24.6, -12.0, 3, rng)
    _porcelain_ware_stand(p, f, 17.0, 0.6, 2.6, rng, PORCELAIN_GREENWARE)
    _porcelain_ware_stand(p, f, 20.0, 1.2, 2.4, rng, PORCELAIN_CHINA)
    _porcelain_hand(p, f, 21.2, -1.6, 1, rng, "board")
    _porcelain_hand(p, f, 22.6, 4.0, 3, rng, "china")
    for u, v, o in ((19.6, 8.0, True), (20.8, 8.6, False), (20.2, 6.8, False)):
        _porcelain_crate(p, f, u, v, 0.0, rng, o)
    _porcelain_cart(p, f, 27.0, 6.5, rng, 6, "v")
    _porcelain_shade(p, f, (-19.0, 7.0, -21.0, -13.0), 3.5)
    _porcelain_range(
        p,
        f,
        (-19.0, -10.0, -21.0, -13.0),
        (0.5, 4.0, 7.5),
        11.0,
        3.0,
        rng,
        [1.3, 3.5, 5.7, 7.9],
        [],
        band=True,
        head="stone",
        stacks=(2.0,),
        ends=(0.35, 0.0),
    )
    _porcelain_tower(
        p, f, (-10.0, -4.4, -22.2, -16.6), 22.0, rng, (0.5, 5.4, 11.0, 16.2), (3.2, 4.6)
    )
    _porcelain_range(
        p,
        f,
        (-4.4, 7.0, -21.0, -13.0),
        (0.5, 4.0, 7.5),
        11.0,
        3.0,
        rng,
        [1.4, 3.6, 5.8, 8.0, 10.2],
        [1.6, 4.0, 6.4],
        band=True,
        head="stone",
        stacks=(9.0,),
        ends=(0.0, 0.35),
    )
    _porcelain_showroom(
        p, f, (7.0, 18.0, -20.5, -12.5), 8.0, rng, [1.8, 3.9, 7.1, 9.2], [1.6, 4.0, 6.4], 5.5
    )
    for u in (-12.0, -2.4):
        _porcelain_lamp(p, f, u, -23.0)
    for u, v, o in ((-2.0, -24.0, True), (-0.8, -23.4, False), (-1.4, -25.2, False)):
        _porcelain_crate(p, f, u, v, 0.0, rng, o)
    _porcelain_hand(p, f, 0.8, -24.4, 2, rng, "china")
    _porcelain_hand(p, f, -13.6, -23.8, 1, rng, woman=True)
    _porcelain_ware_stand(p, f, -16.2, -23.0, 2.8, rng, PORCELAIN_CHINA)
    _porcelain_cart(p, f, -13.0, -27.0, rng, 6)
    _porcelain_cart(p, f, 3.0, -25.0, rng, 5)
    _porcelain_hand(p, f, 9.6, -23.0, 3, rng, woman=True)
    return p.sprite()
