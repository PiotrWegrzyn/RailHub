"""The cola bottler, built like a model on a layout and measured in metres by the house
(parts.METRE).

A cola bottler makes cola from refined sugar, chemicals and coffee, with glass for its bottles. It
is a bottling works of the 1920s to the 1950s: a two-storey hall of red brick dressed in cream
render, its front corner rounded into a rendered stair tower lined with speed bands and a flat
canopy curving over the door. A great plate-glass window on the street shows the bottling line at
work inside: the soaker washing returned bottles, the rotary filler, the crowner, the inspection
lamp with the dark bottles going by against it, and the packers filling red crates. Behind it a
timber water tank stands on a steel trestle on the roof and the boiler stack of the bottle washer
rises banded in cream; a low syrup room at its end takes in sugar from a dray, and at the loading
bay under a canopy a lorry is loaded with crates.

The tell is the bottles: crates of dark bottles stacked on the dock and on the lorry, and the
bottling line through the window."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _block,
    _cylinder,
    _dot,
    _minus,
    _normal,
    _rod3,
    _seen_through,
    _tone,
    _towards,
)
from railroads.ui.pixel.art.homes import (
    SHADED,
    Face,
    Frame,
    Wall,
    _brickwork,
    _ledge,
    _pane,
    _rod,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type Vec = tuple[float, float, float]
type Local = Callable[[float, float, float], Vec]

M = METRE

COLA_BRICK: RGB = (166, 72, 54)
COLA_RENDER: RGB = (238, 228, 202)
COLA_TILE: RGB = (74, 44, 34)
COLA_COPING: RGB = (246, 240, 222)
COLA_FELT: RGB = (92, 88, 86)
COLA_FRAME: RGB = (52, 70, 60)
COLA_GLASS: RGB = (58, 72, 86)
COLA_SKY: RGB = (196, 220, 232)
COLA_DRINK: RGB = (52, 28, 20)
COLA_CROWN: RGB = (214, 196, 140)
COLA_CRATE: RGB = (200, 54, 42)
COLA_DEAL: RGB = (186, 146, 96)
COLA_EMPTY: RGB = (150, 198, 182)
COLA_STEEL: RGB = (196, 200, 206)
COLA_ENAMEL: RGB = (88, 116, 102)
COLA_WHITE_TILE: RGB = (230, 228, 216)
COLA_DADO: RGB = (60, 112, 92)
COLA_LAMP: RGB = (252, 246, 222)
COLA_CONCRETE: RGB = (184, 180, 170)
COLA_LORRY: RGB = (44, 80, 62)
COLA_WING: RGB = (30, 32, 34)
COLA_CHROME: RGB = (214, 218, 222)
COLA_SUGAR: RGB = (222, 204, 162)
COLA_DRAY: RGB = (48, 62, 94)
COLA_TANK: RGB = (142, 104, 70)
COLA_IRON: RGB = (52, 54, 58)
COLA_SKIN: RGB = (226, 184, 152)
COLA_WHITE: RGB = (240, 240, 234)
COLA_STEAM: RGB = (236, 236, 238)

# The bottling hall: u along its street front, v back from it, its front corner rounded.
COLA_HALL = (0.0, 24.0, 0.0, 14.0)
COLA_ROOF = 8.8
COLA_PARAPET = 9.4
COLA_CURVE = 3.6
COLA_TOWER = 16.0, 8.0
COLA_TOWER_TOP = 11.6
COLA_SYRUP = (-7.5, 0.0, 2.6, 11.0)
COLA_SYRUP_EAVES = 4.4
COLA_SYRUP_RISE = 2.0

CRATE_A, CRATE_S, CRATE_H = 0.46, 0.32, 0.3


def _cola_canvas(
    u: tuple[float, float], v: tuple[float, float], top: float, centre: tuple[float, float]
) -> tuple[Painter, Frame]:
    """A canvas holding everything over the ground from `u` and `v` (metres) up to `top`, with
    (u, v) `centre` at its anchor."""
    cu, cv = centre
    f = Frame(-(cu + cv) * M, -(cu - cv) * M / 2)
    corners = [f.at(a, b, z) for a in u for b in v for z in (0.0, top)]
    xs, ys = [x for x, _ in corners], [y for _, y in corners]
    left, right, up, down = min(xs) - 2, max(xs) + 2, min(ys) - 2, max(ys) + 2
    return Painter(right - left, down - up, (-left, -up)), f


def _cola_heading(u: float, v: float, way: str, z: float = 0.0) -> Local:
    """Local metres of something at (u, v, z) facing `way` (u, -u or -v): `a` forward, `s`
    towards the viewer's side of it, `h` up."""
    if way == "u":
        return lambda a, s, h: (u + a, v - s, z + h)
    if way == "-u":
        return lambda a, s, h: (u - a, v - s, z + h)
    return lambda a, s, h: (u + s, v - a, z + h)


# Walls -----------------------------------------------------------------------------------------


def _cola_wall(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, colour: RGB
) -> None:
    """A stretch of wall in `colour`, toned as the face, with a dark edge round it."""
    a = face.at
    tone = face.tone(colour)
    p.polygon([a(s0, z0), a(s1, z0), a(s1, z1), a(s0, z1)], tone, shade(tone, 0.62))


def _cola_curve_at(f: Frame, t: float, z: float, o: float = 0.0) -> Point:
    """A point on the rounded corner of the hall, `t` radians round it from its lit wall (-pi/2)
    to its shaded wall (0), `z` up and `o` out of it."""
    _, u1, v0, _ = COLA_HALL
    r = COLA_CURVE + o
    cu, cv = u1 - COLA_CURVE, v0 + COLA_CURVE
    return f.at(cu + r * math.cos(t), cv + r * math.sin(t), z)


def _cola_curve_tone(colour: RGB, t: float, k: float = 1.0) -> RGB:
    """`colour` as it shows on the rounded corner `t` radians round: as the lit wall facing it,
    darkening to the shaded wall."""
    w = (t + math.pi / 2) / (math.pi / 2)
    return shade(colour, k * (1.0 - (1.0 - SHADED) * w))


def _cola_curve_band(
    p: Painter,
    f: Frame,
    t0: float,
    t1: float,
    z0: float,
    z1: float,
    colour: RGB,
    o: float = 0.0,
    k: float = 1.0,
    steps: int = 10,
) -> None:
    """A band on the rounded corner from `t0` to `t1` round it and `z0` to `z1` up, in facets toned
    by the way each faces."""
    turns = np.linspace(t0, t1, steps + 1)
    for a, b in pairwise(turns):
        quad = [
            _cola_curve_at(f, a, z0, o),
            _cola_curve_at(f, b, z0, o),
            _cola_curve_at(f, b, z1, o),
            _cola_curve_at(f, a, z1, o),
        ]
        p.polygon(quad, _cola_curve_tone(colour, (a + b) / 2, k))


def _cola_curve_line(
    p: Painter, f: Frame, t0: float, t1: float, z: float, wide: float, colour: RGB, o: float = 0.0
) -> None:
    """A thin line round the rounded corner `z` up, such as a speed band or a glazing bar."""
    turns = np.linspace(t0, t1, 11)
    for a, b in pairwise(turns):
        _bar(
            p,
            _cola_curve_at(f, a, z, o),
            _cola_curve_at(f, b, z, o),
            wide * M,
            _cola_curve_tone(colour, (a + b) / 2),
        )


def _cola_steel_window(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    across: float = 0.55,
    up: float = 0.5,
) -> None:
    """A steel-framed window of many small panes: dark glass with the sky in its upper panes, its
    thin glazing bars and a stouter frame, in the dark green of the works' ironwork."""
    _pane(p, face, s0, s1, z0, z1, COLA_GLASS)
    _pane(p, face, s0, s1, z0 + (z1 - z0) * 0.55, z1, shade(COLA_GLASS, 1.35))
    n = max(1, round((s1 - s0) / across))
    for i in range(1, n):
        s = s0 + (s1 - s0) * i / n
        _rod(p, face, (s, z0), (s, z1), 0.05, (176, 182, 176))
    m = max(1, round((z1 - z0) / up))
    for j in range(1, m):
        z = z0 + (z1 - z0) * j / m
        _rod(p, face, (s0, z), (s1, z), 0.05, (176, 182, 176))
    for s in (s0, s1):
        _rod(p, face, (s, z0), (s, z1), 0.1, COLA_FRAME)
    for z in (z0, z1):
        _rod(p, face, (s0, z), (s1, z), 0.1, COLA_FRAME)


def _cola_curve_window(p: Painter, f: Frame, t0: float, t1: float, z0: float, z1: float) -> None:
    """The steel window bent round the rounded corner, its panes in facets."""
    _cola_curve_band(p, f, t0, t1, z0, z1, COLA_GLASS, steps=8)
    _cola_curve_band(p, f, t0, t1, z0 + (z1 - z0) * 0.55, z1, shade(COLA_GLASS, 1.35), steps=8)
    for k in range(1, 6):
        t = t0 + (t1 - t0) * k / 6
        _bar(
            p,
            _cola_curve_at(f, t, z0),
            _cola_curve_at(f, t, z1),
            0.06 * M,
            _cola_curve_tone((176, 182, 176), t),
        )
    for j in range(1, 5):
        _cola_curve_line(p, f, t0, t1, z0 + (z1 - z0) * j / 5, 0.05, (176, 182, 176))
    for z in (z0, z1):
        _cola_curve_line(p, f, t0, t1, z, 0.1, COLA_FRAME)


# Crates and bottles ----------------------------------------------------------------------------


def _cola_crates(
    p: Painter,
    f: Frame,
    at: Local,
    a0: float,
    s0: float,
    na: int,
    ns: int,
    layers: int,
    paint: RGB = COLA_CRATE,
    glass: RGB = COLA_DRINK,
) -> None:
    """A stack of bottle crates `na` along by `ns` across and `layers` high from (a0, s0) in the
    local frame `at`: wooden crates in `paint`, the bottles in them showing between their low
    side boards and their end posts, and on top the crowns of the bottles in the topmost crates."""
    a1, s1 = a0 + na * CRATE_A, s0 + ns * CRATE_S
    high = layers * CRATE_H
    middle = at((a0 + a1) / 2, (s0 + s1) / 2, high / 2)
    sides = (
        ((a0, s1), (a1, s1), na),
        ((a1, s1), (a1, s0), ns),
        ((a1, s0), (a0, s0), na),
        ((a0, s0), (a0, s1), ns),
    )
    for (pa, ps), (qa, qs), count in sides:
        quad = [at(pa, ps, 0), at(qa, qs, 0), at(qa, qs, high), at(pa, ps, high)]
        n = _normal(quad)
        centre = at((pa + qa) / 2, (ps + qs) / 2, high / 2)
        if _dot(n, _minus(centre, middle)) < 0:
            n = (-n[0], -n[1], -n[2])
        if _dot(n, _towards()) <= 1e-9:
            continue
        k = _tone(n)
        p.polygon([f.at(*q) for q in quad], shade(paint, k), shade(paint, k * 0.6))

        def on(t: float, h: float, pa: float = pa, ps: float = ps, qa: float = qa, qs: float = qs):
            return f.at(*at(pa + (qa - pa) * t, ps + (qs - ps) * t, h))

        post = 0.05 / (CRATE_A if count == na else CRATE_S)
        for layer in range(layers):
            z = layer * CRATE_H
            for i in range(count):
                t0, t1 = (i + post) / count, (i + 1 - post) / count
                band = [on(t0, z + 0.12), on(t1, z + 0.12), on(t1, z + 0.26), on(t0, z + 0.26)]
                p.polygon(band, shade(glass, k))
                for g in (0.3, 0.7):
                    tg = t0 + (t1 - t0) * g
                    _bar(p, on(tg, z + 0.17), on(tg, z + 0.23), 0.035 * M, shade(glass, k * 1.9))
            _bar(p, on(0, z + 0.005), on(1, z + 0.005), 0.03 * M, shade(paint, k * 0.55))
    top = [at(a0, s0, high), at(a1, s0, high), at(a1, s1, high), at(a0, s1, high)]
    p.polygon([f.at(*q) for q in top], shade(glass, 1.1))
    rng = random.Random(int(a0 * 100 + s0 * 37 + layers))
    for i in range(na):
        for j in range(ns):
            for _ in range(2):
                ga = a0 + (i + 0.18 + 0.64 * rng.random()) * CRATE_A
                gs = s0 + (j + 0.2 + 0.6 * rng.random()) * CRATE_S
                x, y = f.at(*at(ga, gs, high))
                q = 0.035 * M
                p.polygon(
                    [(x - q, y), (x, y - q / 2), (x + q, y), (x, y + q / 2)],
                    shade(COLA_CROWN, 0.8) if glass == COLA_DRINK else shade(glass, 1.25),
                )
    rim = shade(paint, 0.72)
    for i in range(na + 1):
        a = a0 + i * CRATE_A
        _bar(p, f.at(*at(a, s0, high)), f.at(*at(a, s1, high)), 0.04 * M, rim)
    for j in range(ns + 1):
        s = s0 + j * CRATE_S
        _bar(p, f.at(*at(a0, s, high)), f.at(*at(a1, s, high)), 0.04 * M, rim)


def _cola_bottles(
    p: Painter, f: Frame, a: Vec, b: Vec, step: float, colour: RGB, tall: float = 0.24
) -> None:
    """Bottles standing in a row from `a` to `b` `step` metres apart, `tall` high: a dark body
    narrowing to a neck, a glint of light on its shoulder."""
    n = max(1, int(math.dist(a, b) / step))
    for i in range(n + 1):
        t = i / n
        q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
        x, y = f.at(*q)
        w, h = 0.035 * M, tall * M
        p.polygon([(x - w, y), (x + w, y), (x + w, y - h * 0.6), (x - w, y - h * 0.6)], colour)
        p.polygon(
            [(x - w * 0.45, y - h * 0.6), (x + w * 0.45, y - h * 0.6), (x, y - h)],
            shade(colour, 1.1),
        )
        p.polygon(
            [(x - w, y - h * 0.5), (x - w * 0.2, y - h * 0.5), (x - w * 0.2, y - h * 0.2)],
            shade(colour, 2.2) if colour == COLA_DRINK else shade(colour, 1.25),
        )


# People, horse, dray and lorry -----------------------------------------------------------------


def _cola_person(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB,
    *,
    legs: RGB = (52, 52, 60),
    cap: RGB | None = (64, 60, 56),
    tall: float = 1.75,
    z: float = 0.0,
    load: str = "",
    back: bool = False,
) -> None:
    """Someone standing at (u, v, z), `tall` metres: legs, a coat lit on the left, a face, and a
    cap if given; with a `load`, a sugar sack on the shoulder ("sack") or a crate of bottles held
    in front ("crate"); `back` turned away, the face hidden under the hair."""
    x, y = f.at(u, v, z)
    k = tall / 1.75 * M
    _bar(p, (x - 0.1 * k, y), (x - 0.1 * k, y - 0.85 * k), 0.17 * k, shade(legs, 0.9))
    _bar(p, (x + 0.1 * k, y), (x + 0.1 * k, y - 0.85 * k), 0.17 * k, shade(legs, 0.72))
    body = [(-0.25, 0.8), (0.25, 0.8), (0.22, 1.48), (-0.22, 1.48)]
    p.polygon([(x + a * k, y - b * k) for a, b in body], coat)
    p.polygon(
        [(x + a * k, y - b * k) for a, b in [(0.06, 0.8), (0.25, 0.8), (0.22, 1.48), (0.06, 1.48)]],
        shade(coat, 0.78),
    )
    head = (92, 70, 52) if back else COLA_SKIN
    p.blob(x - 0.13 * k, y - 1.76 * k, x + 0.13 * k, y - 1.46 * k, head)
    if cap is not None:
        p.blob(x - 0.16 * k, y - 1.84 * k, x + 0.16 * k, y - 1.66 * k, cap)
    if load == "sack":
        sack = [(-0.35, 1.5), (0.1, 1.98), (0.55, 1.9), (0.42, 1.42), (0.1, 1.36)]
        p.polygon([(x + a * k, y - b * k) for a, b in sack], COLA_SUGAR)
        p.polygon(
            [(x + a * k, y - b * k) for a, b in [(0.1, 1.36), (0.42, 1.42), (0.55, 1.9)]],
            shade(COLA_SUGAR, 0.8),
        )
        _bar(p, (x - 0.2 * k, y - 1.4 * k), (x - 0.02 * k, y - 1.75 * k), 0.1 * k, coat)
    elif load == "crate":
        _bar(p, (x - 0.22 * k, y - 1.4 * k), (x - 0.3 * k, y - 1.05 * k), 0.1 * k, coat)
        box = [(-0.38, 0.92), (0.3, 0.92), (0.3, 1.2), (-0.38, 1.2)]
        p.polygon([(x + a * k, y - b * k) for a, b in box], COLA_CRATE)
        band = [(-0.34, 1.02), (0.26, 1.02), (0.26, 1.14), (-0.34, 1.14)]
        p.polygon([(x + a * k, y - b * k) for a, b in band], COLA_DRINK)
        _bar(p, (x + 0.22 * k, y - 1.4 * k), (x + 0.26 * k, y - 1.08 * k), 0.1 * k, coat)


def _cola_wheel(p: Painter, f: Frame, at: Local, a: float, s: float, r: float, hub: RGB) -> None:
    """A wheel `r` round standing at `a` along a local frame, `s` out towards the viewer: a black
    tyre, a painted disc and a bright hub."""
    for scale, colour in ((1.0, (28, 28, 30)), (0.66, hub), (0.22, COLA_CHROME)):
        rim = [
            f.at(*at(a + r * scale * math.cos(t), s, r + r * scale * math.sin(t)))
            for t in np.linspace(0, 2 * math.pi, 20)[:-1]
        ]
        p.polygon(rim, colour)


def _cola_spoked(p: Painter, f: Frame, at: Local, a: float, s: float, r: float, paint: RGB) -> None:
    """A dray's wheel `r` round: an iron-shod rim, twelve spokes and a hub."""
    rim = [at(a + r * math.cos(t), s, r + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)]
    for q0, q1 in pairwise(rim):
        _rod3(p, f, q0, q1, 0.1, shade(paint, 0.7))
    for n in range(12):
        t = math.pi * n / 6
        _rod3(
            p,
            f,
            at(a, s, r),
            at(a + r * 0.9 * math.cos(t), s, r + r * 0.9 * math.sin(t)),
            0.04,
            paint,
        )
    hub = [at(a + 0.1 * math.cos(t), s, r + 0.1 * math.sin(t)) for t in np.linspace(0, 6.28, 9)]
    p.polygon([f.at(*q) for q in hub[:-1]], shade(paint, 0.6))


def _cola_oval(
    p: Painter,
    f: Frame,
    at: Local,
    a: float,
    h: float,
    ra: float,
    rh: float,
    colour: RGB,
    tilt: float = 0.0,
) -> None:
    """An oval `ra` by `rh` round (a, h) in the upright plane of a local frame, turned `tilt`."""
    c, d = math.cos(tilt), math.sin(tilt)
    points = []
    for t in np.linspace(0, 2 * math.pi, 19)[:-1]:
        x, y = ra * math.cos(t), rh * math.sin(t)
        points.append(f.at(*at(a + x * c - y * d, 0.0, h + x * d + y * c)))
    p.polygon(points, colour)


def _cola_horse(p: Painter, f: Frame, at: Local) -> None:
    """A black draught horse at its true size in a local frame, its head towards +a, a white blaze
    down its face and white feathers at its feet, in its collar and harness."""
    coat, mane = (52, 46, 44), (28, 24, 24)
    far, near = shade(coat, 0.72), coat
    for a, s in ((-0.5, -0.22), (0.62, -0.22)):
        _rod3(p, f, at(a, s, 0.0), at(a, s, 1.0), 0.16, far)
    _rod3(p, f, at(-0.85, 0, 1.45), at(-1.02, 0, 0.7), 0.2, mane)
    _cola_oval(p, f, at, 0.0, 1.25, 0.82, 0.36, near)
    _cola_oval(p, f, at, -0.55, 1.32, 0.38, 0.38, shade(near, 1.04))
    _cola_oval(p, f, at, 0.55, 1.3, 0.36, 0.36, near)
    _cola_oval(p, f, at, -0.05, 1.42, 0.62, 0.12, shade(near, 1.1))
    neck = [at(0.45, 0, 1.45), at(0.85, 0, 2.05), at(1.08, 0, 2.02), at(0.95, 0, 1.25)]
    p.polygon([f.at(*q) for q in neck], near)
    _rod3(p, f, at(0.5, 0, 1.62), at(0.9, 0, 2.12), 0.14, mane)
    _cola_oval(p, f, at, 1.22, 1.88, 0.34, 0.13, near, tilt=-0.75)
    _cola_oval(p, f, at, 1.3, 1.8, 0.2, 0.05, (232, 228, 220), tilt=-0.75)
    _cola_oval(p, f, at, 1.4, 1.68, 0.09, 0.09, shade(near, 1.6))
    _rod3(p, f, at(0.98, 0, 2.08), at(0.96, 0, 2.3), 0.07, near)
    for a, s in ((-0.62, 0.22), (0.5, 0.22)):
        _rod3(p, f, at(a, s, 0.0), at(a, s, 1.05), 0.17, near)
        _rod3(p, f, at(a, s, 0.0), at(a, s, 0.28), 0.24, (238, 236, 228))
    _rod3(p, f, at(0.62, 0.05, 1.05), at(0.78, 0.05, 1.9), 0.2, (120, 74, 42))
    _rod3(p, f, at(0.7, 0.05, 1.45), at(-0.4, 0.05, 1.45), 0.07, (120, 74, 42))
    _rod3(p, f, at(-0.1, 0.05, 1.62), at(-0.1, 0.05, 0.92), 0.12, (120, 74, 42))
    _rod3(p, f, at(0.72, 0.06, 1.25), at(0.86, 0.06, 1.95), 0.06, (226, 190, 96))


def _cola_sack(p: Painter, f: Frame, at: Local, a: float, s: float, h: float) -> None:
    """A plump sack of sugar lying at (a, s, h) in a local frame, 0.8 m long, its seam stitched."""
    _block(
        p,
        f,
        at,
        (a, a + 0.8),
        (s, s + 0.48),
        (h, h + 0.26),
        COLA_SUGAR,
        shade(COLA_SUGAR, 1.06),
        0.82,
    )
    _rod3(
        p,
        f,
        at(a + 0.08, s + 0.48, h + 0.13),
        at(a + 0.72, s + 0.48, h + 0.13),
        0.025,
        (170, 150, 120),
    )


def _cola_dray(p: Painter, f: Frame, u: float, v: float) -> None:
    """A sugar merchant's dray standing at (u, v) facing -u: a low flat bed painted blue on red
    wheels, sacks of sugar laid on it in two tiers, and a black horse in its shafts."""
    at = _cola_heading(u, v, "-u")
    wheel = (168, 52, 40)
    for a, r in ((0.6, 0.5), (2.7, 0.42)):
        _cola_spoked(p, f, at, a, -0.78, r, wheel)
    _block(p, f, at, (0.0, 3.3), (-0.75, 0.75), (0.82, 1.0), COLA_DRAY, shade(COLA_DRAY, 1.3), 0.7)
    for row in range(2):
        for col in range(4):
            _cola_sack(p, f, at, 0.1 + col * 0.78, -0.7 + row * 0.7, 1.0)
    for col in range(3):
        _cola_sack(p, f, at, 0.45 + col * 0.8, -0.35, 1.26)
    _rod3(p, f, at(0.0, 0.76, 0.98), at(3.3, 0.76, 0.98), 0.08, COLA_COPING)
    for side in (-0.42, 0.42):
        _rod3(p, f, at(3.2, side, 0.95), at(5.1, side * 0.9, 1.2), 0.07, (60, 48, 40))
    _cola_horse(p, f, _cola_heading(u - 4.45, v, "-u"))
    for a, r in ((0.6, 0.5), (2.7, 0.42)):
        _cola_spoked(p, f, at, a, 0.78, r, wheel)


def _cola_lorry(p: Painter, f: Frame, u: float, v: float) -> None:
    """A flatbed lorry of the 1930s backed up to the dock at (u, v), facing u: a green cab with a
    long bonnet and black wings, a slatted bed with low drop sides, and on it crates of dark
    bottles stacked four high and roped."""
    at = _cola_heading(u, v, "u")
    for a in (1.1, 5.0):
        _cola_wheel(p, f, at, a, -0.95, 0.46, COLA_WING)
    _block(p, f, at, (0.3, 6.2), (-0.5, 0.5), (0.5, 0.78), COLA_WING, COLA_WING, 0.8)
    _block(
        p, f, at, (0.0, 3.95), (-1.05, 1.05), (0.95, 1.12), COLA_DEAL, shade(COLA_DEAL, 1.1), 0.7
    )
    _cola_crates(p, f, at, 0.1, -0.96, 8, 6, 4)
    for side in (1.05,):
        _block(p, f, at, (0.0, 3.95), (side - 0.05, side), (1.12, 1.45), COLA_DEAL, None, 0.7)
        for a in (0.05, 1.3, 2.6, 3.9):
            _rod3(p, f, at(a, side, 1.12), at(a, side, 1.46), 0.06, COLA_WING)
    _block(p, f, at, (-0.05, 0.0), (-1.05, 1.05), (1.12, 1.45), COLA_DEAL, None, 0.7)
    _rod3(p, f, at(0.0, 1.06, 2.35), at(3.9, 1.06, 2.35), 0.03, (190, 170, 120))
    for a in (0.6, 1.9, 3.2):
        _rod3(p, f, at(a, 1.06, 2.35), at(a, 1.06, 1.45), 0.03, (190, 170, 120))
    _block(
        p, f, at, (4.0, 5.2), (-0.98, 0.98), (0.95, 2.55), COLA_LORRY, shade(COLA_LORRY, 1.15), 0.7
    )
    window = [at(4.15, 0.99, 1.75), at(4.95, 0.99, 1.75), at(4.95, 0.99, 2.4), at(4.15, 0.99, 2.4)]
    p.polygon([f.at(*q) for q in window], (110, 136, 150))
    screen = [at(5.21, 0.9, 1.75), at(5.21, -0.9, 1.75), at(5.21, -0.9, 2.4), at(5.21, 0.9, 2.4)]
    p.polygon([f.at(*q) for q in screen], (132, 160, 176))
    _rod3(p, f, at(5.21, 0.0, 1.75), at(5.21, 0.0, 2.4), 0.05, COLA_LORRY)
    _cola_person(p, f, *at(4.6, 0.3, 0.0)[:2], (70, 66, 60), z=0.55, tall=1.6, legs=(40, 40, 44))
    _block(
        p,
        f,
        at,
        (3.98, 5.25),
        (-1.02, 1.02),
        (2.55, 2.66),
        shade(COLA_LORRY, 0.8),
        shade(COLA_LORRY, 1.25),
        0.7,
    )
    _block(
        p, f, at, (5.2, 6.35), (-0.55, 0.55), (1.0, 1.75), COLA_LORRY, shade(COLA_LORRY, 1.2), 0.7
    )
    for k in range(5):
        a = 5.35 + k * 0.18
        _rod3(p, f, at(a, 0.56, 1.2), at(a, 0.56, 1.55), 0.05, shade(COLA_LORRY, 0.6))
    _block(p, f, at, (6.35, 6.45), (-0.5, 0.5), (1.0, 1.8), COLA_CHROME, COLA_CHROME, 0.6)
    _block(p, f, at, (6.4, 6.5), (-0.46, 0.46), (1.1, 1.7), (40, 40, 44), None, None)
    for sa in (-0.72, 0.72):
        _cylinder(
            p,
            f,
            at(6.2, sa, 1.45),
            at(6.45, sa, 1.45),
            0.14,
            COLA_CHROME,
            cap=(250, 246, 210),
            steps=10,
        )
    _block(p, f, at, (6.4, 6.6), (-1.0, 1.0), (0.62, 0.76), COLA_CHROME, COLA_CHROME, 0.7)
    for a, r in ((1.1, 0.46), (5.0, 0.46)):
        guard = [
            at(a + 0.66 * math.cos(t), 0.98, 0.46 + 0.66 * math.sin(t))
            for t in np.linspace(0.05, math.pi - 0.05, 9)
        ]
        for q0, q1 in pairwise(guard):
            _rod3(p, f, q0, q1, 0.16, COLA_WING)
        _cola_wheel(p, f, at, a, 0.95, r, COLA_WING)
    _block(p, f, at, (3.9, 4.4), (0.92, 1.06), (0.7, 0.78), COLA_WING, COLA_WING, 0.7)


# The bottling hall -----------------------------------------------------------------------------


def _cola_ground(p: Painter, f: Frame) -> None:
    """The flagged pavement along the street front and round the corner, the asphalt yard of the
    loading bay, and setts before the syrup room's door where the sugar comes in."""
    _, u1, _, _ = COLA_HALL
    r = COLA_CURVE
    cu, cv = u1 - r, r
    arc = [
        (cu + (r + 2.4) * math.cos(t), cv + (r + 2.4) * math.sin(t))
        for t in np.linspace(-math.pi / 2, 0, 9)
    ]
    grounds.lay_ground(
        p,
        f,
        [(-0.8, 0.6), (-0.8, -2.4), *arc, (u1 + 2.4, 7.6), (u1 - 0.6, 7.6), (u1 - 0.6, 0.6)],
        "flagstones",
        kerb=True,
        seed=11,
    )
    grounds.lay_ground(
        p,
        f,
        [
            (u1 - 0.4, 7.4),
            (u1 + 2.6, 7.4),
            (u1 + 8.4, 7.8),
            (u1 + 9.2, 9.6),
            (u1 + 8.6, 12.0),
            (u1 + 5.4, 14.2),
            (u1 - 0.4, 14.6),
        ],
        "asphalt",
        kerb=True,
        seed=12,
    )
    grounds.lay_ground(
        p,
        f,
        [(-7.2, -3.0), (-3.6, -3.8), (-0.6, -3.0), (-0.4, 3.0), (-6.8, 3.0), (-9.6, 0.6)],
        "setts",
        fray=0.45,
        seed=13,
    )


def _cola_syrup_room(p: Painter, f: Frame, rng: random.Random) -> None:
    """The syrup room at the end of the hall, where the sugar is dissolved: a low block of cream
    render under a slate roof with a louvred vent on its ridge, double doors open on the sacks
    of sugar stacked inside, and a window on the copper dissolving pan."""
    u0, u1, v0, v1 = COLA_SYRUP
    eaves, rise = COLA_SYRUP_EAVES, COLA_SYRUP_RISE
    lit = Face(f, u0, v0, True)
    long = u1 - u0
    mid = (v0 + v1) / 2
    slate = (78, 84, 98)
    back = [
        f.at(u0 - 0.2, mid, eaves + rise),
        f.at(u1, mid, eaves + rise),
        f.at(u1, v1 + 0.3, eaves - 0.15),
        f.at(u0 - 0.2, v1 + 0.3, eaves - 0.15),
    ]
    p.polygon(back, shade(slate, 0.7))
    _cola_wall(p, lit, 0, long, 0, eaves, COLA_RENDER)
    _pane(p, lit, 0, long, 0, 0.6, COLA_TILE)
    _rod(p, lit, (0, 0.62), (long, 0.62), 0.06, shade(COLA_TILE, 1.6))
    win = (1.0, 3.0, 1.2, 3.2)
    s0, s1, z0, z1 = win
    window = [lit.at(s0, z0), lit.at(s1, z0), lit.at(s1, z1), lit.at(s0, z1)]
    with _seen_through(p, window):
        _pane(p, lit, s0 - 1, s1 + 1, 0, 4, (88, 80, 70), -0.1)
        pan_u, pan_v = u0 + 1.4, v0 + 1.6
        _cylinder(
            p,
            f,
            (pan_u, pan_v, 0.0),
            (pan_u, pan_v, 1.4),
            0.75,
            (198, 120, 70),
            cap=(70, 40, 26),
            gloss=0.2,
        )
        _rod3(p, f, (pan_u, pan_v, 1.4), (pan_u, pan_v, 3.0), 0.12, (198, 120, 70))
    _cola_steel_window(p, lit, s0, s1, z0, z1, 0.5, 0.5)
    _ledge(p, lit, s0 - 0.1, s1 + 0.1, z0, 0.12, 0.1, COLA_COPING)
    d0, d1 = 4.2, 6.2
    door = [lit.at(d0, 0), lit.at(d1, 0), lit.at(d1, 2.7), lit.at(d0, 2.7)]
    with _seen_through(p, door):
        _pane(p, lit, d0 - 1, d1 + 1, 0, 3, (52, 46, 42), -0.1)
        inside = _cola_heading(u0 + d0 + 0.2, v0 + 1.6, "u")
        for layer in range(4):
            for col in range(2):
                _cola_sack(p, f, inside, col * 0.82 + (0.2 if layer % 2 else 0), -0.5, layer * 0.26)
    for hinge, way in ((d0, -1), (d1, 1)):
        free = hinge + way * 0.25
        leaf = [
            lit.at(hinge, 0.02, 0.0),
            lit.at(free, 0.02, 0.9),
            lit.at(free, 2.66, 0.9),
            lit.at(hinge, 2.66, 0.0),
        ]
        p.polygon(leaf, shade(COLA_FRAME, 0.9))
        _bar(p, lit.at(hinge, 1.3, 0.0), lit.at(free, 1.3, 0.9), 0.06 * M, shade(COLA_FRAME, 1.4))
    _ledge(p, lit, d0 - 0.2, d1 + 0.2, 2.9, 0.15, 0.12, COLA_COPING)
    _rod(p, lit, (0, eaves - 0.25), (long, eaves - 0.25), 0.1, shade(COLA_RENDER, 0.84))
    k = rise / ((v1 - v0) / 2)
    front = [
        f.at(u0 - 0.3, v0 - 0.35, eaves - 0.35 * k),
        f.at(u1, v0 - 0.35, eaves - 0.35 * k),
        f.at(u1, mid, eaves + rise),
        f.at(u0 - 0.3, mid, eaves + rise),
    ]
    p.polygon(front, slate, shade(slate, 0.6))
    rows = 9
    for row in range(1, rows):
        t = row / rows
        a = f.at(
            u0 - 0.3, v0 - 0.35 + (mid - v0 + 0.35) * t, eaves - 0.35 * k + (rise + 0.35 * k) * t
        )
        b = f.at(u1, v0 - 0.35 + (mid - v0 + 0.35) * t, eaves - 0.35 * k + (rise + 0.35 * k) * t)
        p.polygon([a, b, (b[0], b[1] + 0.06), (a[0], a[1] + 0.06)], shade(slate, 0.78))
        for _ in range(6):
            uu = rng.uniform(u0, u1 - 0.5)
            q0 = f.at(
                uu, v0 - 0.35 + (mid - v0 + 0.35) * t, eaves - 0.35 * k + (rise + 0.35 * k) * t
            )
            q1 = f.at(
                uu + 0.45,
                v0 - 0.35 + (mid - v0 + 0.35) * t,
                eaves - 0.35 * k + (rise + 0.35 * k) * t,
            )
            p.polygon(
                [q0, q1, (q1[0], q1[1] - 0.18), (q0[0], q0[1] - 0.18)],
                shade(slate, rng.choice((0.9, 1.1))),
            )
    _bar(
        p,
        f.at(u0 - 0.3, mid, eaves + rise),
        f.at(u1, mid, eaves + rise),
        0.18 * M,
        shade(slate, 1.3),
    )
    at = _cola_heading(u0 + 2.2, mid + 0.45, "u", eaves + rise - 0.2)
    _block(p, f, at, (0, 2.0), (-0.45, 0.45), (0, 0.8), COLA_RENDER, shade(slate, 1.1), 0.7)
    for a in np.linspace(0.2, 1.8, 6):
        _rod3(p, f, at(a, 0.46, 0.15), at(a, 0.46, 0.65), 0.08, shade(COLA_RENDER, 0.6))
    _block(p, f, at, (-0.1, 2.1), (-0.55, 0.55), (0.8, 0.92), slate, shade(slate, 1.2), 0.7)


def _cola_stack(p: Painter, f: Frame, u: float, v: float, z0: float, z1: float) -> None:
    """The boiler stack of the bottle washer: a slim square shaft of red brick rising from behind
    the syrup room, three cream bands near its top as on the stair tower, a dark cap and a wisp of
    steam."""
    half = 0.55
    at = _cola_heading(u, v, "u")
    _block(p, f, at, (-half, half), (-half, half), (z0, z1), COLA_BRICK, (40, 34, 32), 0.6)
    for z in np.arange(z0 + 0.4, z1 - 1.6, 0.6):
        _rod3(p, f, at(-half, half, z), at(half, half, z), 0.03, shade(COLA_BRICK, 0.82))
        _rod3(p, f, at(half, half, z), at(half, -half, z), 0.03, shade(COLA_BRICK, 0.6))
    for z in (z1 - 1.4, z1 - 1.0, z1 - 0.6):
        _block(
            p,
            f,
            at,
            (-half - 0.04, half + 0.04),
            (-half - 0.04, half + 0.04),
            (z, z + 0.18),
            COLA_RENDER,
            COLA_RENDER,
            0.75,
        )
    _block(
        p,
        f,
        at,
        (-half - 0.1, half + 0.1),
        (-half - 0.1, half + 0.1),
        (z1, z1 + 0.2),
        COLA_COPING,
        (40, 34, 32),
        0.7,
    )
    x, y = f.at(u, v, z1 + 0.6)
    puffs = [(0.3, -0.3, 0.5), (1.0, -0.9, 0.65), (1.9, -1.3, 0.75)]
    p.soft(
        [
            (x + a * M - r * M, y + b * M - r * M * 0.8, x + a * M + r * M, y + b * M + r * M * 0.8)
            for a, b, r in puffs
        ],
        COLA_STEAM,
        0.55,
        0.25,
    )


def _cola_roof(p: Painter, f: Frame) -> None:
    """The flat roof inside the parapet, laid in asphalt, and the parapet's inner faces at its
    back."""
    u0, u1, v0, v1 = COLA_HALL
    z0, z1 = COLA_ROOF, COLA_PARAPET
    i = 0.3
    outline = [f.at(u0 + i, v0 + i, z0), f.at(u1 - i, v0 + i, z0), f.at(u1 - i, v1 - i, z0)]
    outline.append(f.at(u0 + i, v1 - i, z0))
    p.polygon(outline, COLA_FELT)
    grounds.lay(p, outline, "asphalt", kerb=True, seed=21)
    p.glaze(outline, (150, 142, 130), 0.3)
    back = Face(f, u0 + i, v1 - i, True)
    _pane(p, back, 0, u1 - u0 - 2 * i, z0, z1, COLA_BRICK, k=0.92)
    left = Face(f, u0 + i, v0 + i, False)
    _pane(p, left, 0, v1 - v0 - 2 * i, z0, z1, COLA_BRICK, k=1.05)


def _cola_coping(p: Painter, f: Frame) -> None:
    """The cream coping along the top of the hall's parapet."""
    u0, u1, v0, v1 = COLA_HALL
    z, i = COLA_PARAPET, 0.3
    tu, tv = COLA_TOWER
    for (au, av), (bu, bv), du, dv in (
        ((u0, v1), (u1, v1), 0.0, -i),
        ((u0, v0), (u0, v1), i, 0.0),
        ((u0, v0), (tu, v0), 0.0, i),
        ((u1, tv), (u1, v1), -i, 0.0),
    ):
        p.polygon(
            [
                f.at(au, av, z),
                f.at(bu, bv, z),
                f.at(bu + du, bv + dv, z),
                f.at(au + du, av + dv, z),
            ],
            COLA_COPING,
        )
    lit = Face(f, u0, v0, True)
    side = Face(f, u1, v0, False)
    _ledge(p, lit, 0, tu - u0, z, 0.08, 0.22, COLA_COPING)
    _ledge(p, side, tv, v1 - v0, z, 0.08, 0.22, COLA_COPING)


def _cola_lantern(p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float]) -> None:
    """A long glazed roof light over the bottling floor from `u[0]` to `u[1]` and `v[0]` to
    `v[1]`: a low cream kerb under sloping panes barred in white."""
    u0, u1 = u
    v0, v1 = v
    z0, z1, z2 = COLA_ROOF, COLA_ROOF + 0.6, COLA_ROOF + 1.4
    vm = (v0 + v1) / 2
    lit = Face(f, u0, v0, True)
    _cola_wall(p, lit, 0, u1 - u0, z0, z1, COLA_RENDER)
    glass = (150, 178, 192)
    pane = [f.at(u0, v0, z1), f.at(u1, v0, z1), f.at(u1, vm, z2), f.at(u0, vm, z2)]
    p.polygon(pane, glass, shade(glass, 0.6))
    p.polygon(
        [f.at(u0, v0, z1), f.at(u1, v0, z1), f.at(u1, (v0 + vm) / 2, (z1 + z2) / 2)],
        shade(glass, 1.12),
    )
    for uu in np.arange(u0 + 0.6, u1, 0.6):
        _bar(p, f.at(uu, v0, z1), f.at(uu, vm, z2), 0.06 * M, COLA_COPING)
    _bar(p, f.at(u0, vm, z2), f.at(u1, vm, z2), 0.12 * M, COLA_COPING)
    end = [f.at(u1, v0, z0), f.at(u1, v1, z0), f.at(u1, v1, z1), f.at(u1, vm, z2), f.at(u1, v0, z1)]
    p.polygon(end, shade(COLA_RENDER, SHADED), shade(COLA_RENDER, 0.5))
    p.polygon(
        [f.at(u1, v0 + 0.3, z1), f.at(u1, v1 - 0.3, z1), f.at(u1, vm, z2 - 0.25)],
        shade(glass, 0.8),
    )


def _cola_vent(p: Painter, f: Frame, u: float, v: float) -> None:
    """A round ventilator on the roof under a mushroom cap."""
    z = COLA_ROOF
    _cylinder(p, f, (u, v, z), (u, v, z + 0.9), 0.28, COLA_STEEL, gloss=0.2)
    _cylinder(p, f, (u, v, z + 0.9), (u, v, z + 1.1), 0.45, shade(COLA_STEEL, 0.9), r1=0.2)


def _cola_water_tank(p: Painter, f: Frame, u: float, v: float) -> None:
    """A water tank of timber staves on a steel trestle on the roof, bound with iron hoops under a
    conical roof, with a ladder up its side: the works' own store of water for washing bottles."""
    z0 = COLA_ROOF
    legs_top = z0 + 2.4
    r = 1.45
    for du, dv in ((-1.0, 1.0), (1.0, 1.0), (-1.0, -1.0), (1.0, -1.0)):
        _rod3(p, f, (u + du, v + dv, z0), (u + du * 0.85, v + dv * 0.85, legs_top), 0.14, COLA_IRON)
    for (au, av), (bu, bv) in (((-1, -1), (1, -1)), ((1, -1), (1, 1))):
        _rod3(
            p,
            f,
            (u + au, v + av, z0 + 0.2),
            (u + bu * 0.85, v + bv * 0.85, legs_top - 0.1),
            0.05,
            COLA_IRON,
        )
        _rod3(
            p,
            f,
            (u + bu, v + bv, z0 + 0.2),
            (u + au * 0.85, v + av * 0.85, legs_top - 0.1),
            0.05,
            COLA_IRON,
        )
    _block(
        p,
        f,
        _cola_heading(u, v, "u"),
        (-1.1, 1.1),
        (-1.1, 1.1),
        (legs_top, legs_top + 0.15),
        COLA_IRON,
        shade(COLA_IRON, 1.3),
        0.7,
    )
    t0, t1 = legs_top + 0.15, legs_top + 2.5
    _cylinder(p, f, (u, v, t0), (u, v, t1), r, COLA_TANK, cap=COLA_TANK, steps=18, gloss=0.12)
    for z in (t0 + 0.35, t0 + 1.0, t0 + 1.65, t1 - 0.2):
        _cylinder(p, f, (u, v, z), (u, v, z + 0.07), r + 0.03, COLA_IRON, steps=18)
    for k in range(9):
        t = math.radians(-120 + k * 15)
        a = (u + r * math.cos(t) * 1.002, v + r * math.sin(t) * 1.002)
        _rod3(p, f, (a[0], a[1], t0 + 0.05), (a[0], a[1], t1 - 0.05), 0.02, shade(COLA_TANK, 0.8))
    _cylinder(
        p, f, (u, v, t1), (u, v, t1 + 0.9), r + 0.15, (96, 70, 52), r1=0.05, steps=18, gloss=0.15
    )
    _rod3(p, f, (u, v, t1 + 0.85), (u, v, t1 + 1.2), 0.06, COLA_IRON)
    lad = (u + r * math.cos(-0.6), v + r * math.sin(-0.6))
    for side in (-0.2, 0.2):
        _rod3(
            p,
            f,
            (lad[0] + side, lad[1] - 0.2, legs_top),
            (lad[0] + side, lad[1] - 0.2, t1 + 0.1),
            0.04,
            COLA_IRON,
        )
    for z in np.arange(legs_top + 0.3, t1, 0.3):
        _rod3(
            p, f, (lad[0] - 0.2, lad[1] - 0.2, z), (lad[0] + 0.2, lad[1] - 0.2, z), 0.03, COLA_IRON
        )


def _cola_bottling_line(p: Painter, f: Frame) -> None:
    """The bottling floor seen through the great window, a shallow stage before a wall of white
    glazed tiles over a green dado: the soaker washing the returned bottles fed from crates of
    empties, the pale washed bottles going along the wall to the rotary filler under its shining
    syrup bowl, the crowner with its hopper of crowns, and the conveyor bringing the dark bottles
    along the window past the inspection lamp to the packers filling red crates."""
    wall_v, left_u = 2.9, 0.25
    p.polygon(
        [f.at(-4, 0, 0), f.at(18, 0, 0), f.at(18, wall_v, 0), f.at(-4, wall_v, 0)],
        (118, 112, 104),
    )
    for uu in np.arange(0, 18, 0.5):
        _bar(p, f.at(uu, 0, 0), f.at(uu, wall_v, 0), 0.02 * M, (104, 98, 92))
    back = Face(f, -4, wall_v, True)
    _pane(p, back, 0, 22, 0, 6, COLA_WHITE_TILE, k=0.95)
    for z in np.arange(1.0, 6, 0.3):
        _rod(p, back, (0, z), (22, z), 0.02, (204, 204, 194))
    for uu in np.arange(0.15, 22, 0.3):
        _rod(p, back, (uu, 1.0), (uu, 6), 0.02, (210, 210, 200))
    _pane(p, back, 0, 22, 0, 1.0, COLA_DADO)
    _rod(p, back, (0, 1.02), (22, 1.02), 0.07, (30, 64, 50))
    side = Face(f, left_u, 0, False)
    _pane(p, side, 0, wall_v, 0, 6, COLA_WHITE_TILE, k=0.92)
    _pane(p, side, 0, wall_v, 0, 1.0, COLA_DADO)
    for uu in (4.4, 11.6):
        _rod3(p, f, (uu, wall_v - 0.2, 0), (uu, wall_v - 0.2, 5.0), 0.18, (70, 96, 84))
    soak = _cola_heading(left_u, wall_v - 0.02, "u")
    _block(p, f, soak, (0, 2.7), (0, 1.25), (0, 1.9), COLA_ENAMEL, shade(COLA_ENAMEL, 1.2), 0.7)
    for a in (0.5, 1.3, 2.1):
        x, y = f.at(*soak(a, 1.26, 1.2))
        q = 0.2 * M
        p.ellipse(x - q, y - q, x + q, y + q, shade(COLA_STEEL, 0.95))
    _rod3(p, f, soak(0, 1.26, 0.5), soak(2.7, 1.26, 0.5), 0.06, shade(COLA_ENAMEL, 0.7))
    _cola_crates(p, f, _cola_heading(1.4, 1.25, "u"), 0, 0, 2, 1, 3, COLA_DEAL, COLA_EMPTY)
    _cola_person(p, f, 2.7, 1.0, COLA_WHITE, cap=COLA_WHITE, legs=(80, 80, 86), load="crate")
    belt_v = wall_v - 0.45
    _rod3(p, f, (2.95, belt_v, 0.92), (5.2, belt_v, 0.92), 0.14, COLA_STEEL)
    _cola_bottles(p, f, (3.0, belt_v, 0.96), (5.1, belt_v, 0.96), 0.08, COLA_EMPTY)
    fu, fv = 6.0, 1.75
    _cylinder(p, f, (fu, fv, 0), (fu, fv, 0.88), 0.6, COLA_ENAMEL, cap=COLA_ENAMEL, gloss=0.1)
    _cylinder(p, f, (fu, fv, 0.88), (fu, fv, 0.98), 0.85, COLA_STEEL, cap=COLA_STEEL, gloss=0.2)
    ring = []
    for k in range(18):
        t = math.radians(k * 20)
        ring.append((fu + 0.74 * math.cos(t), fv + 0.74 * math.sin(t), 0.98))
    ring.sort(key=lambda q: q[1] - q[0], reverse=True)
    for q in ring:
        _cola_bottles(p, f, q, q, 1.0, COLA_DRINK)
    _cylinder(p, f, (fu, fv, 0.98), (fu, fv, 1.6), 0.14, COLA_STEEL, gloss=0.2)
    for k in range(12):
        t = math.radians(150 + k * 20)
        q = (fu + 0.7 * math.cos(t), fv + 0.7 * math.sin(t))
        _rod3(p, f, (q[0], q[1], 1.25), (q[0], q[1], 1.62), 0.06, shade(COLA_STEEL, 0.9))
    _cylinder(p, f, (fu, fv, 1.58), (fu, fv, 1.92), 0.78, COLA_STEEL, cap=COLA_STEEL, gloss=0.3)
    _cylinder(p, f, (fu, fv, 1.92), (fu, fv, 2.2), 0.78, COLA_STEEL, r1=0.22, gloss=0.3)
    _rod3(p, f, (fu, fv, 2.15), (fu, wall_v, 2.6), 0.1, (198, 120, 70))
    cu, cv = 7.7, 1.3
    _cylinder(p, f, (cu, cv, 0), (cu, cv, 0.95), 0.28, COLA_ENAMEL, gloss=0.1)
    at = _cola_heading(cu, cv, "u")
    _block(
        p,
        f,
        at,
        (-0.32, 0.32),
        (-0.26, 0.26),
        (0.95, 1.45),
        COLA_ENAMEL,
        shade(COLA_ENAMEL, 1.25),
        0.7,
    )
    _cylinder(
        p,
        f,
        (cu, cv, 1.45),
        (cu, cv, 1.95),
        0.12,
        COLA_CROWN,
        r1=0.38,
        cap=shade(COLA_CROWN, 1.15),
        gloss=0.2,
    )
    _rod3(p, f, (fu + 0.75, fv - 0.25, 0.92), (cu - 0.28, cv + 0.05, 0.92), 0.12, COLA_STEEL)
    _cola_bottles(p, f, (fu + 0.8, fv - 0.27, 0.96), (cu - 0.3, cv + 0.05, 0.96), 0.09, COLA_DRINK)
    _cola_person(p, f, 7.2, 2.3, COLA_WHITE, cap=COLA_WHITE, legs=(80, 80, 86))
    line_v = 0.7
    lamp = Face(f, 9.4, line_v + 0.3, True)
    _pane(p, lamp, -0.1, 1.3, 0.55, 1.75, COLA_IRON)
    _pane(p, lamp, 0.0, 1.2, 0.6, 1.7, COLA_LAMP)
    _rod3(p, f, (cu + 0.3, cv - 0.1, 0.92), (8.4, line_v, 0.92), 0.12, COLA_STEEL)
    _cola_bottles(p, f, (cu + 0.32, cv - 0.12, 0.96), (8.35, line_v + 0.03, 0.96), 0.09, COLA_DRINK)
    for a in (8.6, 10.6, 12.6):
        for dv in (-0.12, 0.12):
            _rod3(p, f, (a, line_v + dv, 0), (a, line_v + dv, 0.85), 0.06, COLA_STEEL)
    _block(
        p,
        f,
        _cola_heading(8.3, line_v + 0.13, "u"),
        (0, 5.5),
        (0, 0.26),
        (0.82, 0.92),
        COLA_STEEL,
        shade(COLA_STEEL, 1.08),
        0.75,
    )
    _cola_bottles(p, f, (8.4, line_v, 0.92), (13.6, line_v, 0.92), 0.085, COLA_DRINK)
    _cola_person(p, f, 9.0, 1.6, COLA_WHITE, cap=COLA_WHITE, legs=(80, 80, 86))
    _cola_crates(p, f, _cola_heading(12.0, 2.5, "u"), 0, 0, 2, 2, 5)
    _cola_crates(p, f, _cola_heading(10.6, 2.4, "u"), 0, 0, 2, 1, 3)
    _cola_person(p, f, 12.1, 1.35, COLA_WHITE, cap=COLA_WHITE, legs=(80, 80, 86), load="crate")
    _cola_person(p, f, 13.2, 1.6, COLA_WHITE, cap=COLA_WHITE, legs=(80, 80, 86))


def _cola_plate_window(p: Painter, f: Frame, lit: Face) -> None:
    """The great plate-glass window on the street: four tall lights between slim cream mullions
    under a band of small panes, the bottling line behind it and the sky glancing off it."""
    s0, s1, z0, z1, transom = 3.0, 15.2, 0.9, 4.1, 3.55
    window = [lit.at(s0, z0), lit.at(s1, z0), lit.at(s1, z1), lit.at(s0, z1)]
    with _seen_through(p, window):
        _cola_bottling_line(p, f)
    p.glaze(window, COLA_SKY, 0.07)
    for a, b in ((0.08, 0.2), (0.33, 0.39), (0.58, 0.72), (0.84, 0.9)):
        streak = [
            lit.at(s0 + (s1 - s0) * a, z0),
            lit.at(s0 + (s1 - s0) * b, z0),
            lit.at(s0 + (s1 - s0) * b + 1.0, transom),
            lit.at(s0 + (s1 - s0) * a + 1.0, transom),
        ]
        p.glaze(streak, (255, 255, 255), 0.09)
    _pane(p, lit, s0, s1, transom, z1, shade(COLA_GLASS, 1.2))
    for k in range(1, 16):
        s = s0 + (s1 - s0) * k / 16
        _rod(p, lit, (s, transom), (s, z1), 0.05, COLA_COPING)
    _rod(p, lit, (s0, transom), (s1, transom), 0.14, COLA_COPING)
    for k in range(1, 4):
        s = s0 + (s1 - s0) * k / 4
        _rod(p, lit, (s, z0), (s, z1), 0.16, COLA_COPING)
    for s in (s0, s1):
        _rod(p, lit, (s, z0), (s, z1), 0.22, COLA_RENDER)
    _ledge(p, lit, s0 - 0.25, s1 + 0.25, z0, 0.14, 0.14, COLA_COPING)
    _pane(p, lit, s0 - 0.25, s1 + 0.25, z1, z1 + 0.5, COLA_RENDER)
    _ledge(p, lit, s0 - 0.25, s1 + 0.25, z1 + 0.5, 0.1, 0.08, COLA_COPING)


def _cola_loading_bay(p: Painter, f: Frame, side: Face) -> None:
    """The loading bay in the hall's side: a wide door with its shutter rolled up on crates
    stacked inside, the concrete dock before it with crates waiting, and a flat canopy over it
    hung on steel ties."""
    _, u1, v0, _ = COLA_HALL
    d0, d1, sill, head = 9.0, 12.8, 1.1, 4.0
    door = [side.at(d0, sill), side.at(d1, sill), side.at(d1, head), side.at(d0, head)]
    with _seen_through(p, door):
        _pane(p, side, d0 - 2, d1 + 2, 0, 5, (46, 40, 38), -0.05)
        inside = Face(f, u1 - 3.0, v0, False)
        _pane(p, inside, d0 - 2, d1 + 3, 1.1, 5, (70, 62, 56))
        for k, vv in enumerate((9.3, 10.4, 11.6)):
            _cola_crates(
                p, f, _cola_heading(u1 - 2.4 + 0.3 * (k % 2), vv, "-v", 1.1), 0, 0, 2, 2, 5 - k % 2
            )
        _cola_person(p, f, u1 - 0.9, 10.9, COLA_WHITE, cap=COLA_WHITE, z=1.1, legs=(80, 80, 86))
    _rod(p, side, (d0, head), (d1, head), 0.3, (120, 120, 116))
    for s in (d0, d1):
        _rod(p, side, (s, sill), (s, head), 0.18, COLA_RENDER)
    dock = _cola_heading(u1, 8.4, "u")
    _block(
        p, f, dock, (0, 1.5), (-5.6, 0), (0, sill), COLA_CONCRETE, shade(COLA_CONCRETE, 1.08), 0.7
    )
    _rod3(p, f, (u1 + 1.5, 8.4, sill), (u1 + 1.5, 14.0, sill), 0.08, (60, 58, 56))
    _cola_crates(p, f, _cola_heading(u1 + 0.15, 13.9, "-v", sill), 0, 0, 3, 3, 6)
    _cola_crates(
        p, f, _cola_heading(u1 + 0.1, 12.3, "-v", sill), 0, 0, 2, 2, 4, COLA_DEAL, COLA_EMPTY
    )
    _cola_crates(p, f, _cola_heading(u1 + 0.2, 9.4, "-v", sill), 0, 0, 2, 3, 5)
    truck = _cola_heading(u1 + 0.7, 11.0, "-v", sill)
    _rod3(p, f, truck(0, 0.32, 0), truck(0, 0.32, 1.3), 0.05, COLA_IRON)
    _cola_crates(p, f, truck, -0.2, 0.05, 1, 1, 4)
    _cola_person(p, f, u1 + 0.9, 11.6, (110, 102, 88), z=sill, cap=(70, 64, 56))
    _cola_canopy(
        p, f, 4.5, [((u1, 8.2), (1.0, 0.0)), ((u1, 14.0), (1.0, 0.0))], 2.1, (150, 146, 140)
    )
    for vv in (8.6, 11.1, 13.6):
        _rod3(p, f, (u1, vv, 6.7), (u1 + 2.0, vv, 4.5), 0.07, COLA_IRON)


def _cola_canopy(
    p: Painter, f: Frame, z: float, ends: list, out: float, top: RGB = COLA_COPING
) -> None:
    """A flat slab canopy `out` metres deep at `z` along the hall's walls through `ends`, (u, v)
    points along the wall's foot, its top lit and its edge in cream."""

    def push(u: float, v: float, n: tuple[float, float]) -> tuple[float, float]:
        return u + n[0] * out, v + n[1] * out

    outer = []
    for (u, v), n in ends:
        outer.append(push(u, v, n))
    inner = [q for q, _ in ends]
    p.polygon([f.at(u, v, z) for u, v in inner + outer[::-1]], shade(top, 0.92))
    for a, b in pairwise(outer):
        quad = [f.at(*a, z), f.at(*b, z), f.at(*b, z - 0.22), f.at(*a, z - 0.22)]
        nu, nv = b[1] - a[1], -(b[0] - a[0])
        length = math.hypot(nu, nv) or 1
        t = math.atan2(nv / length, nu / length)
        k = 1.0 - (1.0 - SHADED) * min(1.0, max(0.0, (t + math.pi / 2) / (math.pi / 2)))
        p.polygon(quad, shade(COLA_COPING, k))


def _cola_hall(p: Painter, f: Frame, rng: random.Random) -> None:
    """The bottling hall: red brick dressed in cream, a glazed tile plinth the dark brown of cola,
    the great window on the street, a ribbon of steel windows above, the loading bay in its side,
    and its front corner rounded into a cream stair tower with the door under a curving canopy."""
    u0, u1, v0, v1 = COLA_HALL
    tu, tv = COLA_TOWER
    r = COLA_CURVE
    top, tower = COLA_PARAPET, COLA_TOWER_TOP
    lit = Face(f, u0, v0, True)
    side = Face(f, u1, v0, False)
    _cola_wall(p, lit, 0, tu, 0, top, COLA_BRICK)
    _brickwork(p, Wall(lit, tu, top), 0.7, top, COLA_BRICK, rng)
    _cola_wall(p, side, tv, v1 - v0, 0, top, COLA_BRICK)
    _brickwork(p, Wall(Face(f, u1, tv, False), v1 - tv, top), 0.7, top, COLA_BRICK, rng)
    _cola_wall(p, lit, tu, u1 - u0 - r, 0, tower, COLA_RENDER)
    _cola_wall(p, side, r, tv, 0, tower, COLA_RENDER)
    _cola_curve_band(p, f, -math.pi / 2, 0, 0, tower, COLA_RENDER, steps=14)
    for face, s0, s1 in ((lit, 0, u1 - u0 - r), (side, r, v1 - v0)):
        _pane(p, face, s0, s1, 0, 0.7, COLA_TILE)
        _rod(p, face, (s0, 0.72), (s1, 0.72), 0.06, shade(COLA_TILE, 1.7))
    _cola_curve_band(p, f, -math.pi / 2, 0, 0, 0.7, COLA_TILE)
    _cola_curve_line(p, f, -math.pi / 2, 0, 0.72, 0.06, shade(COLA_TILE, 1.7))
    for z in (4.75, 7.8):
        _ledge(p, lit, 0.4, tu, z, 0.1, 0.18, COLA_COPING)
        _ledge(p, side, tv, v1 - v0 - 0.4, z, 0.1, 0.18, COLA_COPING)
    _cola_plate_window(p, f, lit)
    _cola_steel_window(p, lit, 1.0, tu - 0.8, 5.0, 7.55, 0.55, 0.64)
    _cola_steel_window(p, side, tv + 0.8, v1 - v0 - 1.0, 5.0, 7.55, 0.55, 0.64)
    _cola_steel_window(p, lit, tu + 0.5, u1 - u0 - r, 5.0, 7.55, 0.55, 0.64)
    _cola_steel_window(p, side, r, tv - 0.5, 5.0, 7.55, 0.55, 0.64)
    _cola_curve_window(p, f, -math.pi / 2, 0, 5.0, 7.55)
    for z in (4.9, 7.65):
        _rod(p, lit, (tu, z), (u1 - u0 - r, z), 0.08, shade(COLA_RENDER, 0.86))
        _rod(p, side, (r, z), (tv, z), 0.08, shade(COLA_RENDER, 0.86))
        _cola_curve_line(p, f, -math.pi / 2, 0, z, 0.08, shade(COLA_RENDER, 0.86))
    _cola_loading_bay(p, f, side)
    for z in (top + 0.5, top + 0.85, top + 1.2):
        _rod(p, lit, (tu, z), (u1 - u0 - r, z), 0.1, COLA_BRICK)
        _rod(p, side, (r, z), (tv, z), 0.1, COLA_BRICK)
        _cola_curve_line(p, f, -math.pi / 2, 0, z, 0.1, COLA_BRICK)
    t0, t1 = -math.pi / 2 + 0.35, -0.35
    _cola_curve_band(p, f, t0, t1, 0.7, 3.0, (50, 44, 42), steps=8)
    tm = (t0 + t1) / 2
    for tt in (t0 + 0.08, tm - 0.02, tm + 0.02, t1 - 0.08):
        _bar(
            p,
            _cola_curve_at(f, tt, 0.7),
            _cola_curve_at(f, tt, 3.0),
            0.08 * M,
            _cola_curve_tone(COLA_FRAME, tt),
        )
    _cola_curve_band(p, f, t0 + 0.1, tm - 0.05, 1.0, 2.8, (120, 110, 96), steps=4)
    _cola_curve_band(p, f, tm + 0.05, t1 - 0.1, 1.0, 2.8, (120, 110, 96), steps=4)
    _cola_curve_line(p, f, t0, t1, 3.0, 0.14, COLA_FRAME)
    for step, out in ((0.15, 0.5), (0.3, 0.25)):
        _cola_curve_band(p, f, t0 - 0.1, t1 + 0.1, step - 0.15, step, COLA_CONCRETE, o=out, steps=8)
        steps_top = [
            _cola_curve_at(f, t, step, o)
            for t in np.linspace(t0 - 0.1, t1 + 0.1, 9)
            for o in (0.0,)
        ]
        steps_top += [_cola_curve_at(f, t, step, out) for t in np.linspace(t1 + 0.1, t0 - 0.1, 9)]
        p.polygon(steps_top, shade(COLA_CONCRETE, 1.08))
    cu, cv = u1 - r, v0 + r
    arc = [
        ((cu + r * math.cos(t), cv + r * math.sin(t)), (math.cos(t), math.sin(t)))
        for t in np.linspace(-math.pi / 2, 0, 9)
    ]
    ends = [((tu + 0.6, v0), (0.0, -1.0)), *arc, ((u1, tv - 0.8), (1.0, 0.0))]
    turns = np.linspace(-math.pi / 2, 0, 13)
    shade_band = [_cola_curve_at(f, t, 3.3) for t in turns]
    shade_band += [_cola_curve_at(f, t, 2.75) for t in turns[::-1]]
    p.glaze(shade_band, (20, 18, 30), 0.22)
    _cola_canopy(p, f, 3.5, ends, 1.3)
    for t in (t0 - 0.32, t1 + 0.32):
        x, y = _cola_curve_at(f, t, 0.0, 0.7)
        _cola_bay_tree(p, f, x, y)
    _cola_lamp_post(p, f, u0 + 0.3, v0 - 1.9)
    _cola_side_door(p, lit)


def _cola_side_door(p: Painter, lit: Face) -> None:
    """The workers' door at the end of the street front: a panelled door painted the green of
    the ironwork under a fanlight and a small cream hood, a step before it."""
    s0, s1 = 0.9, 2.1
    _pane(p, lit, s0 - 0.2, s1 + 0.2, 0.0, 2.9, COLA_RENDER)
    _pane(p, lit, s0, s1, 0.15, 2.2, COLA_FRAME)
    _pane(p, lit, s0, s1, 2.25, 2.7, COLA_GLASS)
    for s in (s0 + 0.3, s1 - 0.3):
        _pane(p, lit, s - 0.18, s + 0.18, 0.5, 1.9, shade(COLA_FRAME, 1.25))
    _rod(p, lit, ((s0 + s1) / 2, 0.15), ((s0 + s1) / 2, 2.2), 0.04, shade(COLA_FRAME, 0.7))
    _ledge(p, lit, s0 - 0.4, s1 + 0.4, 3.2, 0.5, 0.14, COLA_COPING)
    _ledge(p, lit, s0 - 0.25, s1 + 0.25, 0.15, 0.4, 0.15, COLA_CONCRETE)


def _cola_bay_tree(p: Painter, f: Frame, x: float, y: float) -> None:
    """A clipped bay tree in a square white tub standing on the pavement with its foot at the
    screen point (x, y)."""
    m = M
    tub = [
        (x - 0.3 * m, y),
        (x + 0.3 * m, y),
        (x + 0.34 * m, y - 0.55 * m),
        (x - 0.34 * m, y - 0.55 * m),
    ]
    p.polygon(tub, COLA_COPING, shade(COLA_COPING, 0.6))
    p.polygon(
        [
            (x + 0.02 * m, y),
            (x + 0.3 * m, y),
            (x + 0.34 * m, y - 0.55 * m),
            (x + 0.02 * m, y - 0.55 * m),
        ],
        shade(COLA_COPING, SHADED),
    )
    _bar(p, (x, y - 0.55 * m), (x, y - 1.1 * m), 0.06 * m, (92, 70, 50))
    leaf = (54, 96, 50)
    p.ellipse(x - 0.38 * m, y - 1.75 * m, x + 0.38 * m, y - 1.0 * m, leaf)
    p.blob(x - 0.26 * m, y - 1.66 * m, x + 0.06 * m, y - 1.34 * m, shade(leaf, 1.3))


def _cola_lamp_post(p: Painter, f: Frame, u: float, v: float) -> None:
    """A cast-iron street lamp on the corner of the pavement."""
    _rod3(p, f, (u, v, 0), (u, v, 4.2), 0.14, COLA_IRON)
    _rod3(p, f, (u, v, 0), (u, v, 0.6), 0.26, COLA_IRON)
    _cylinder(p, f, (u, v, 4.2), (u, v, 4.7), 0.22, (250, 238, 190), r1=0.28, steps=8)
    _cylinder(p, f, (u, v, 4.7), (u, v, 4.95), 0.32, COLA_IRON, r1=0.05, steps=8)


def _cola_round_top(p: Painter, f: Frame, inset: float, back: float, z: float, colour: RGB) -> None:
    """The flat top `z` up of the stair tower set `inset` in from its walls, its back edges
    `back` in from those of the tower."""
    _, u1, v0, _ = COLA_HALL
    tu, tv = COLA_TOWER
    r = COLA_CURVE
    cu, cv = u1 - r, v0 + r
    outline = [(tu + back, tv - back), (tu + back, v0 + inset)]
    outline += [
        (cu + (r - inset) * math.cos(t), cv + (r - inset) * math.sin(t))
        for t in np.linspace(-math.pi / 2, 0, 11)
    ]
    outline += [(u1 - inset, tv - back)]
    p.polygon([f.at(u, v, z) for u, v in outline], colour)


def _cola_tower_top(p: Painter, f: Frame) -> None:
    """The top of the stair tower: its coping, and a stage set back on it with the same rounded
    front, ringed with a brick band under its own coping."""
    _, u1, v0, _ = COLA_HALL
    tu, tv = COLA_TOWER
    r = COLA_CURVE
    z = COLA_TOWER_TOP
    _cola_round_top(p, f, 0.0, 0.0, z, COLA_COPING)
    _cola_round_top(p, f, 0.3, 0.3, z - 0.02, COLA_FELT)
    i, back, high = 0.9, 1.3, 1.5
    lit = Face(f, tu + back, v0 + i, True)
    side = Face(f, u1 - i, v0 + r, False)
    long, deep = u1 - r - tu - back, tv - back - v0 - r
    _cola_wall(p, lit, 0, long, z, z + high, COLA_RENDER)
    _cola_wall(p, side, 0, deep, z, z + high, COLA_RENDER)
    _cola_curve_band(p, f, -math.pi / 2, 0, z, z + high, COLA_RENDER, o=-i, steps=12)
    mid = z + high * 0.5
    _rod(p, lit, (0, mid), (long, mid), 0.12, COLA_BRICK)
    _rod(p, side, (0, mid), (deep, mid), 0.12, COLA_BRICK)
    _cola_curve_line(p, f, -math.pi / 2, 0, mid, 0.12, COLA_BRICK, o=-i)
    _cola_round_top(p, f, i - 0.12, back - 0.12, z + high, COLA_COPING)
    _cola_round_top(p, f, i + 0.2, back + 0.2, z + high - 0.02, COLA_FELT)


def cola_bottler() -> Sprite:
    """A cola bottling works of the 1920s to the 1950s: a two-storey hall of red brick dressed in
    cream render over a plinth of glazed tiles the brown of cola, its front corner rounded into a
    cream stair tower ringed with brick speed bands and the door under a curving canopy; a great
    plate-glass window on the street showing the bottling line at work: the soaker, the rotary
    filler and the crowner, the conveyor of dark bottles going past the inspection lamp to the
    packers filling red crates. Above it a ribbon of steel windows wraps the corner, a timber water
    tank stands on a steel trestle on the roof and the washer's boiler stack rises banded in
    cream; a low syrup room at the hall's end takes in sacks of sugar from a dray drawn by a black
    horse, and at the loading bay under a canopy crates of dark bottles stand stacked on the dock
    and roped on a green lorry."""
    rng = random.Random(1929)
    p, f = _cola_canvas((-11.0, 34.0), (-4.0, 16.0), 16.0, (11.0, 6.0))
    _cola_ground(p, f)
    _cola_stack(p, f, -3.2, 11.8, 0.0, 13.2)
    _cola_syrup_room(p, f, rng)
    _cola_roof(p, f)
    _cola_lantern(p, f, (1.6, 14.0), (2.6, 5.4))
    _cola_lantern(p, f, (1.6, 14.0), (6.8, 9.6))
    _cola_water_tank(p, f, 7.2, 12.0)
    for u, v in ((18.6, 11.2), (21.4, 12.2), (16.0, 11.8)):
        _cola_vent(p, f, u, v)
    _cola_hall(p, f, rng)
    _cola_coping(p, f)
    _cola_tower_top(p, f)
    _cola_crates(p, f, _cola_heading(24.3, 8.0, "u"), 0, 0, 3, 2, 7)
    _cola_crates(p, f, _cola_heading(25.8, 7.9, "u"), 0, 0, 2, 2, 4)
    _cola_crates(p, f, _cola_heading(27.6, 13.6, "u"), 0, 0, 3, 2, 5, COLA_DEAL, COLA_EMPTY)
    _cola_crates(p, f, _cola_heading(29.2, 13.2, "u"), 0, 0, 2, 2, 3, COLA_DEAL, COLA_EMPTY)
    _cola_lorry(p, f, COLA_HALL[1] + 1.55, 10.2)
    for k in range(3):
        _cola_sack(p, f, _cola_heading(-2.6, 1.6, "u"), 0, -0.3, k * 0.26)
    _cola_sack(p, f, _cola_heading(-1.8, 1.2, "u"), 0, -0.3, 0)
    _cola_person(p, f, -4.2, 0.6, (120, 96, 70), cap=(70, 60, 50), load="sack")
    _cola_dray(p, f, -1.8, -1.2)
    _cola_person(p, f, -6.4, -2.4, (78, 70, 92), cap=(50, 46, 50))
    _cola_person(p, f, 8.4, -1.4, (150, 60, 50), cap=None, tall=1.65, legs=(70, 60, 60))
    _cola_person(p, f, 9.0, -1.2, (60, 80, 120), cap=(40, 40, 50), tall=1.15)
    _cola_person(p, f, 20.5, -1.9, (64, 64, 76), cap=(40, 40, 44))
    return p.sprite()
