"""The arms works and the railway works, modelled in metres like the homes (parts.METRE): the gun
factory a stone gun shop under a clerestory with its forge, barrel racks and an earth proof butt,
grown into a walled arsenal with a gatehouse and a gun park and at last into a great arsenal with
a towering gun shop and a heavy railway gun on its proof mount; the railway works a red-brick
erecting shop of arched bays with roads running in through its great doors, a traverser, a
turntable and an engine fresh in green paint outside."""

import math
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from itertools import pairwise

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.homes import Face, Frame, _ledge
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, ground_turn, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type Vec = tuple[float, float, float]
type Local = Callable[[float, float, float], Vec]
type Outline = list[tuple[float, float]]

M = METRE

# Which way in metres (u, v, z) looks straight at the viewer: a face whose outward normal leans
# this way shows, one leaning away is hidden behind the solid it bounds.
TOWARDS: Vec = (1.0, -1.0, 1.0)


def _towards() -> Vec:
    """Which way in metres looks straight at the viewer as the models drawn now stand turned on
    the ground (turned_on_ground): TOWARDS turned back by as much, so the faces in view of a
    turned model are the ones drawn."""
    turn = math.radians(ground_turn())
    if not turn:
        return TOWARDS
    return (math.sin(turn) + math.cos(turn), math.sin(turn) - math.cos(turn), 1.0)


def _dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _plus(a: Vec, b: Vec, k: float = 1.0) -> Vec:
    return a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k


def _minus(a: Vec, b: Vec) -> Vec:
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def _cross(a: Vec, b: Vec) -> Vec:
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _unit(a: Vec) -> Vec:
    length = math.sqrt(_dot(a, a)) or 1.0
    return a[0] / length, a[1] / length, a[2] / length


def _normal(points: list[Vec]) -> Vec:
    """The normal of a flat polygon by Newell's rule, on the side its corners turn round."""
    nx = ny = nz = 0.0
    for a, b in zip(points, points[1:] + points[:1], strict=True):
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    return _unit((nx, ny, nz))


def _tone(n: Vec) -> float:
    """How bright a face leaning `n` shows under the light from the top left: a lit wall and a
    flat top as their colour, a shaded wall darker, a slope turned away darker still."""
    nu, nv, nz = _unit(n)
    k = 0.86 + 0.14 * nz - 0.12 * nu
    return k - 0.14 * nv if nv < 0 else k - 0.4 * nv


def _face(
    p: Painter, f: Frame, points: list[Vec], colour: RGB, edge: float | None = None, k: float = 1
) -> None:
    """A flat polygon with its corners in metres, toned by the way it faces, its edge drawn
    `edge` times as dark if given."""
    n = _normal(points)
    if _dot(n, _towards()) < 0:
        n = (-n[0], -n[1], -n[2])
    tone = shade(colour, _tone(n) * k)
    p.polygon([f.at(*q) for q in points], tone, None if edge is None else shade(tone, edge))


def _flat(p: Painter, f: Frame, points: list[Vec], colour: RGB, edge: float | None = None) -> None:
    """A polygon with its corners in metres in exactly `colour`."""
    p.polygon([f.at(*q) for q in points], colour, None if edge is None else shade(colour, edge))


def _rod3(p: Painter, f: Frame, a: Vec, b: Vec, wide: float, colour: RGB) -> None:
    """A bar `wide` metres thick from `a` to `b`."""
    _bar(p, f.at(*a), f.at(*b), wide * M, colour)


def _line3(p: Painter, f: Frame, points: list[Vec], wide: float, colour: RGB) -> None:
    for a, b in pairwise(points):
        _rod3(p, f, a, b, wide, colour)


def _straight(u: float, v: float, z: float = 0.0) -> Local:
    """Local metres along the lit walls from (u, v, z): `a` along u, `s` towards the viewer (-v)."""
    return lambda a, s, h: (u + a, v - s, z + h)


def _across(u: float, v: float, z: float = 0.0) -> Local:
    """Local metres running out towards the lit side from (u, v, z): `a` along -v, `s` towards the
    viewer (+u)."""
    return lambda a, s, h: (u + s, v - a, z + h)


def _block(
    p: Painter,
    f: Frame,
    at: Local,
    a: tuple[float, float],
    s: tuple[float, float],
    z: tuple[float, float],
    colour: RGB,
    top: RGB | None = None,
    edge: float | None = 0.72,
) -> None:
    """A box in local metres (`at`), its sides facing the viewer toned by the way they face and
    its top in `top` if given."""
    (a0, a1), (s0, s1), (z0, z1) = a, s, z
    c = [at(x, y, h) for h in (z0, z1) for y in (s0, s1) for x in (a0, a1)]
    middle = at((a0 + a1) / 2, (s0 + s1) / 2, (z0 + z1) / 2)
    for quad, is_top in (
        ((4, 5, 7, 6), True),
        ((0, 1, 5, 4), False),
        ((2, 3, 7, 6), False),
        ((0, 2, 6, 4), False),
        ((1, 3, 7, 5), False),
        ((0, 1, 3, 2), False),
    ):
        points = [c[i] for i in quad]
        n = _normal(points)
        centre = tuple(sum(q[i] for q in points) / 4 for i in range(3))
        if _dot(n, _minus(centre, middle)) < 0:
            n = (-n[0], -n[1], -n[2])
        if _dot(n, _towards()) <= 1e-9:
            continue
        fill = top if is_top and top is not None else colour
        tone = shade(fill, _tone(n))
        p.polygon([f.at(*q) for q in points], tone, None if edge is None else shade(tone, edge))


def _cylinder(
    p: Painter,
    f: Frame,
    a: Vec,
    b: Vec,
    r: float,
    colour: RGB,
    r1: float | None = None,
    cap: RGB | None = None,
    steps: int = 16,
    gloss: float = 0.0,
) -> None:
    """A round body from `a` to `b`, `r` metres round at `a` and `r1` at `b`: its facets toward the
    viewer toned by the light, `gloss` brightening the one the light catches, and the end facing
    the viewer closed in `cap`."""
    r1 = r if r1 is None else r1
    w = _unit(_minus(b, a))
    ref = (0.0, 0.0, 1.0) if abs(w[2]) < 0.9 else (1.0, 0.0, 0.0)
    e1 = _unit(_cross(w, ref))
    e2 = _cross(w, e1)

    def rim(centre: Vec, radius: float, t: float) -> Vec:
        return _plus(_plus(centre, e1, radius * math.cos(t)), e2, radius * math.sin(t))

    turns = np.linspace(0, 2 * math.pi, steps + 1)
    best = max(range(steps), key=lambda k: _tone(_ring_normal(e1, e2, turns, k)))
    for k in range(steps):
        n = _ring_normal(e1, e2, turns, k)
        if _dot(n, _towards()) <= 0:
            continue
        t0, t1 = turns[k], turns[k + 1]
        tone = _tone(n) + (gloss if k == best else 0.0)
        p.polygon(
            [f.at(*q) for q in (rim(a, r, t0), rim(b, r1, t0), rim(b, r1, t1), rim(a, r, t1))],
            shade(colour, tone),
        )
    end, radius, n = (b, r1, w) if _dot(w, _towards()) > 0 else (a, r, (-w[0], -w[1], -w[2]))
    p.polygon(
        [f.at(*rim(end, radius, t)) for t in turns[:-1]],
        shade(cap or colour, _tone(n)),
        shade(cap or colour, _tone(n) * 0.7),
    )


def _ring_normal(e1: Vec, e2: Vec, turns: np.ndarray, k: float) -> Vec:
    t = (turns[k] + turns[k + 1]) / 2
    return _plus(_plus((0.0, 0.0, 0.0), e1, math.cos(t)), e2, math.sin(t))


def _round(centre: Vec, e1: Vec, e2: Vec, r: float, steps: int = 20) -> list[Vec]:
    """The rim of a circle `r` round `centre` in the plane of `e1` and `e2`."""
    return [
        _plus(_plus(centre, e1, r * math.cos(t)), e2, r * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, steps + 1)[:-1]
    ]


def _arc(
    centre: Vec, e1: Vec, e2: Vec, r: float, t0: float, t1: float, steps: int = 10
) -> list[Vec]:
    return [
        _plus(_plus(centre, e1, r * math.cos(t)), e2, r * math.sin(t))
        for t in np.linspace(t0, t1, steps + 1)
    ]


def _clip(subject: list[Point], window: list[Point]) -> list[Point]:
    """The part of polygon `subject` inside the convex polygon `window`, both on the screen."""
    area = sum(
        a[0] * b[1] - b[0] * a[1] for a, b in zip(window, window[1:] + window[:1], strict=True)
    )
    turn = 1 if area > 0 else -1

    def inside(q: Point, a: Point, b: Point) -> bool:
        return turn * ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) >= 0

    def meet(p1: Point, p2: Point, a: Point, b: Point) -> Point:
        x1, y1 = p1
        x2, y2 = p2
        x3, y3 = a
        x4, y4 = b
        d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4) or 1e-9
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / d
        return x1 + t * (x2 - x1), y1 + t * (y2 - y1)

    out = subject
    for a, b in zip(window, window[1:] + window[:1], strict=True):
        if not out:
            break
        points, out = out, []
        for k, q in enumerate(points):
            prev = points[k - 1]
            if inside(q, a, b):
                if not inside(prev, a, b):
                    out.append(meet(prev, q, a, b))
                out.append(q)
            elif inside(prev, a, b):
                out.append(meet(prev, q, a, b))
    return out


@contextmanager
def _seen_through(p: Painter, window: list[Point]) -> Iterator[None]:
    """Whatever is drawn inside shows only through `window`, a polygon on the screen, such as the
    open front of a shed."""
    image, draw = p.image, p._draw
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    p.image, p._draw = layer, ImageDraw.Draw(layer)
    try:
        yield
    finally:
        p.image, p._draw = image, draw
        mask = Image.new("L", image.size, 0)
        ImageDraw.Draw(mask).polygon(p._at(window), fill=255)
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
        image.alpha_composite(layer)


def _in_pit(p: Painter, window: list[Point], points: list[Point], colour: RGB) -> None:
    """A polygon on the screen drawn only where it shows through the mouth of a pit."""
    shown = _clip(points, window)
    if len(shown) >= 3:
        p.polygon(shown, colour)


def _extrude_u(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    profile: list[tuple[float, float]],
    wall: RGB,
    roof: RGB,
    edge: float | None = 0.75,
    roof_edge: float | None = 0.75,
) -> None:
    """A building running along the lit walls from `u[0]` to `u[1]` whose cross-section is
    `profile`, (v, z) from the foot of its lit wall over its roofs to the foot of its back wall;
    its walls in `wall`, its roofs in `roof` and its end facing the viewer closed in `wall`."""
    u0, u1 = u
    faces = []
    for (va, za), (vb, zb) in pairwise(profile):
        if (zb - za) + (vb - va) <= 1e-9:
            continue
        upright = abs(vb - va) < 1e-9
        quad = [(u0, va, za), (u1, va, za), (u1, vb, zb), (u0, vb, zb)]
        faces.append((-(va + vb) / 2, quad, upright))
    for _, quad, upright in sorted(faces, key=lambda face: face[0]):
        _face(p, f, quad, wall if upright else roof, edge if upright else roof_edge)
    _face(p, f, [(u1, v, z) for v, z in profile], wall, edge)


def _extrude_v(
    p: Painter,
    f: Frame,
    v: tuple[float, float],
    profile: list[tuple[float, float]],
    wall: RGB,
    roof: RGB,
    edge: float | None = 0.75,
    roof_edge: float | None = 0.75,
) -> None:
    """A building running back from `v[0]` to `v[1]` whose cross-section is `profile`, (u, z)
    from the foot of its left wall over its roofs to the foot of its shaded wall; its end facing
    the viewer is its lit gable."""
    v0, v1 = v
    faces = []
    for (ua, za), (ub, zb) in pairwise(profile):
        if (ub - ua) - (zb - za) <= 1e-9:
            continue
        upright = abs(ub - ua) < 1e-9
        quad = [(ua, v0, za), (ua, v1, za), (ub, v1, zb), (ub, v0, zb)]
        faces.append(((ua + ub) / 2, quad, upright))
    for _, quad, upright in sorted(faces, key=lambda face: face[0]):
        _face(p, f, quad, wall if upright else roof, edge if upright else roof_edge)
    _face(p, f, [(u, v0, z) for u, z in profile], wall, edge)


def _arched(
    s0: float, s1: float, z0: float, spring: float, rise: float, steps: int = 10
) -> Outline:
    """An opening's outline, (s, z) along a wall: from its sill `z0` up its sides to `spring`, then
    an arch `rise` high over it."""
    half = (s1 - s0) / 2
    head = [
        (s0 + half - half * math.cos(t), spring + rise * math.sin(t))
        for t in np.linspace(0, math.pi, steps + 1)
    ]
    return [(s0, z0), *head, (s1, z0)]


def _on_face(face: Face, outline: Outline, o: float = 0.0) -> list[Point]:
    """The points of `outline`, (s, z) on a wall, on the screen, `o` out of the wall."""
    return [face.at(s, z, o) for s, z in outline]


def _flat_on(
    p: Painter, face: Face, outline: Outline, colour: RGB, o: float = 0.0, k: float = 1
) -> None:
    """A flat patch with its outline (s, z) on a wall, toned as the wall."""
    p.polygon(_on_face(face, outline, o), face.tone(colour, k))


# The railway works.

RW_BRICK: RGB = (160, 76, 54)
RW_DRESSING: RGB = (228, 206, 160)
RW_SLATE: RGB = (82, 88, 102)
RW_GLASS: RGB = (170, 204, 222)
RW_WINDOW: RGB = (62, 80, 102)
RW_DARK: RGB = (38, 34, 36)
RW_IRON: RGB = (58, 62, 66)
RW_DOOR: RGB = (40, 82, 58)
BALLAST: RGB = (140, 134, 124)
SLEEPER: RGB = (88, 68, 52)
RAIL: RGB = (168, 170, 176)
ENGINE_GREEN: RGB = (30, 98, 58)
ENGINE_BLACK: RGB = (36, 36, 40)
LINING: RGB = (236, 160, 52)
BRASS: RGB = (232, 192, 88)
COPPER: RGB = (206, 120, 64)
BUFFER_RED: RGB = (192, 42, 38)
PRIMER: RGB = (150, 64, 48)
STEEL: RGB = (196, 200, 206)
STEAM: RGB = (240, 240, 242)
WATER: RGB = (70, 96, 112)
TIMBER: RGB = (128, 96, 66)


def _rails(p: Painter, f: Frame, at: Local, a0: float, a1: float, bed: bool = True) -> None:
    """A standard-gauge road from `a0` to `a1` along local metres `at`: a bed of ballast, sleepers
    every 0.7 m and two steel rails."""
    if bed:
        _face(p, f, [at(a0, -1.6, 0), at(a1, -1.6, 0), at(a1, 1.6, 0), at(a0, 1.6, 0)], BALLAST)
    for a in np.arange(a0 + 0.35, a1 - 0.1, 0.7):
        _flat(
            p,
            f,
            [
                at(a - 0.13, -1.3, 0.04),
                at(a + 0.13, -1.3, 0.04),
                at(a + 0.13, 1.3, 0.04),
                at(a - 0.13, 1.3, 0.04),
            ],
            SLEEPER,
        )
    for s in (0.72, -0.72):
        _rod3(p, f, at(a0, s, 0.06), at(a1, s, 0.06), 0.12, shade(RAIL, 0.55))
        _rod3(p, f, at(a0, s, 0.14), at(a1, s, 0.14), 0.07, RAIL)


def _wheel(
    p: Painter,
    f: Frame,
    at: Local,
    a: float,
    s: float,
    r: float,
    paint: RGB,
    spokes: int = 12,
    weight: bool = False,
) -> None:
    """A spoked wheel `r` round on its axle at `a` along local metres `at`, its face on the side
    `s` across: a dark steel tyre, spokes in `paint` between dark gaps, a hub and a crescent
    counterweight if `weight`."""
    ea = _unit(_minus(at(1, s, 0), at(0, s, 0)))
    ez = (0.0, 0.0, 1.0)
    c = at(a, s, r)
    side = _unit(_minus(at(0, s + 1, 0), at(0, s, 0)))
    k = _tone(side)
    tyre = shade((70, 70, 76), k)
    _flat(p, f, _round(c, ea, ez, r, 24), tyre, 0.6)
    _flat(p, f, _round(c, ea, ez, r * 0.86, 24), shade(paint, k * 0.42))
    turns = np.linspace(0, 2 * math.pi, spokes + 1)[:-1]
    for t in turns:
        rim = _plus(_plus(c, ea, r * 0.86 * math.cos(t)), ez, r * 0.86 * math.sin(t))
        _rod3(p, f, c, rim, max(0.06, r * 0.07), shade(paint, k))
    _line3(
        p,
        f,
        [*_round(c, ea, ez, r * 0.84, 24), _round(c, ea, ez, r * 0.84, 24)[0]],
        r * 0.06,
        shade(paint, k),
    )
    if weight:
        crescent = _arc(c, ea, ez, r * 0.84, math.radians(200), math.radians(340), 8)
        _flat(p, f, crescent, shade(paint, k))
    _flat(p, f, _round(c, ea, ez, r * 0.2, 12), shade(paint, k * 1.1))
    _flat(p, f, _round(c, ea, ez, r * 0.08, 8), shade(STEEL, k))
    _line3(
        p,
        f,
        _arc(c, ea, ez, r * 0.98, math.radians(100), math.radians(170), 5),
        0.04,
        shade(STEEL, k),
    )


def _engine(p: Painter, f: Frame, at: Local, steam: bool = False) -> None:
    """A six-coupled tender engine fresh in green paint, 19 m from buffer to buffer, standing on
    local metres `at` with its chimney towards `a` growing and the tender behind: a green boiler,
    firebox, cab and tender lined out in orange and black, a black smokebox and frames, a
    copper-capped chimney, a brass dome and safety-valve bonnet, red buffer beams, green spoked
    wheels with counterweights under brass-beaded splashers, bright rods, coal heaped in the
    tender and, if `steam`, a wisp of steam from its safety valve."""
    green, black = ENGINE_GREEN, ENGINE_BLACK
    drivers = (1.2, 3.1, 5.0)
    carried = (-7.6, -5.0, -2.6)
    for a in drivers:
        _flat(p, f, _round(at(a, -0.72, 0.86), _along(at), (0, 0, 1), 0.86, 16), (30, 30, 34))
    _block(p, f, at, (-8.5, 9.6), (-0.55, 0.55), (0.42, 1.2), black, None, 0.8)
    for a in carried:
        _wheel(p, f, at, a, 0.72, 0.6, green, 10)
    for a in drivers:
        _wheel(p, f, at, a, 0.72, 0.86, green, 14, weight=True)
    _wheel(p, f, at, 8.3, 0.72, 0.46, green, 8)
    for a in carried:
        _block(p, f, at, (a - 0.28, a + 0.28), (0.85, 1.05), (0.4, 1.22), black, None, 0.8)
    cranks = [at(a + 0.34, 0.98, 0.94) for a in drivers]
    _line3(p, f, cranks, 0.13, STEEL)
    _rod3(p, f, cranks[1], at(7.4, 1.05, 0.98), 0.12, shade(STEEL, 0.9))
    _block(p, f, at, (7.2, 7.5), (0.95, 1.12), (0.8, 1.18), STEEL, None, 0.7)
    _block(p, f, at, (-1.3, 9.6), (-1.38, 1.38), (1.14, 1.3), black, black, 0.8)
    _rod3(p, f, at(-1.3, 1.39, 1.16), at(9.6, 1.39, 1.16), 0.04, LINING)
    rise = math.asin((1.3 - 0.86) / 0.98)
    for a in drivers:
        arc = _arc(at(a, 1.38, 0.86), _along(at), (0, 0, 1), 0.98, rise, math.pi - rise, 10)
        top = _arc(at(a, 1.0, 0.86), _along(at), (0, 0, 1), 0.98, rise, math.pi - rise, 10)
        for q0, q1, r0, r1 in zip(arc, arc[1:], top, top[1:], strict=False):
            _face(p, f, [q0, q1, r1, r0], green)
        _face(p, f, arc, green, 0.7)
        _line3(p, f, arc, 0.07, BRASS)
    _cylinder(p, f, at(7.3, 1.05, 0.98), at(8.95, 1.05, 0.98), 0.38, black, cap=(74, 74, 80))
    _block(p, f, at, (-8.45, -1.55), (-1.32, 1.32), (1.2, 3.0), green, green, 0.7)
    _tender_panel(p, f, at, (-8.45, -1.55), 1.32, (1.2, 3.0))
    _block(p, f, at, (-8.45, -1.55), (-1.4, 1.4), (3.0, 3.18), green, shade(green, 1.15), 0.7)
    for k in range(6):
        a = -7.9 + k * 1.15
        h = 3.18 + 0.5 + 0.18 * math.sin(k * 2.1)
        _face(
            p,
            f,
            [
                at(a - 0.75, 1.15, 3.18),
                at(a + 0.75, 1.15, 3.18),
                at(a + 0.35, 0.1, h),
                at(a - 0.35, 0.1, h),
            ],
            (46, 46, 52),
        )
        _face(
            p,
            f,
            [
                at(a - 0.35, 0.1, h),
                at(a + 0.35, 0.1, h),
                at(a + 0.75, -1.15, 3.18),
                at(a - 0.75, -1.15, 3.18),
            ],
            (34, 34, 38),
        )
    _block(p, f, at, (-8.75, -8.45), (-1.38, 1.38), (0.72, 1.22), BUFFER_RED, None, 0.7)
    _block(p, f, at, (-1.45, 1.25), (-1.38, 1.38), (1.3, 3.6), green, green, 0.7)
    _flat(
        p,
        f,
        [
            at(a, 1.39, z)
            for a, z in ((-1.3, 1.62), (0.05, 1.62), (0.05, 3.05), (-0.15, 3.3), (-1.3, 3.3))
        ],
        RW_DARK,
    )
    _lining(p, f, at, 1.39, (0.2, 1.1), (1.45, 3.4))
    _brass_plate(p, f, at, 1.4, 0.65, 2.35)
    _flat(p, f, _round(at(1.26, 0.7, 3.05), _side(at), (0, 0, 1), 0.2, 10), (140, 170, 190))
    _roof_arc(p, f, at, (-1.65, 1.35), 1.5, 3.6, 0.3, black)
    _block(p, f, at, (1.25, 3.1), (-1.02, 1.02), (1.3, 3.15), green, green, 0.7)
    _lining(p, f, at, 1.03, (1.4, 2.95), (1.45, 3.0))
    _cylinder(p, f, at(3.0, 0, 2.45), at(7.4, 0, 2.45), 0.8, green, gloss=0.24, steps=20)
    for a in (3.2, 5.0, 7.2):
        _band_round(p, f, at, a, 2.45, 0.815, BRASS if a == 7.2 else (24, 24, 26))
    _cylinder(p, f, at(7.4, 0, 2.45), at(8.95, 0, 2.45), 0.86, black, cap=(50, 50, 56), steps=20)
    door = at(8.96, 0, 2.45)
    es = _side(at)
    ring = _round(door, es, (0, 0, 1), 0.6, 16)
    _line3(p, f, [*ring, ring[0]], 0.05, (96, 96, 102))
    _rod3(p, f, _plus(door, es, -0.42), _plus(door, es, 0.42), 0.06, STEEL)
    _turned3(
        p,
        f,
        at(8.2, 0, 3.15),
        [(0.0, 0.3), (0.72, 0.25), (0.78, 0.36), (1.02, 0.34)],
        black,
        COPPER,
    )
    _turned3(p, f, at(5.0, 0, 3.05), [(0.0, 0.44), (0.3, 0.42), (0.52, 0.3), (0.64, 0.05)], BRASS)
    _turned3(p, f, at(2.2, 0, 3.0), [(0.0, 0.32), (0.42, 0.25), (0.55, 0.16)], BRASS)
    _block(p, f, at, (9.55, 9.75), (-1.38, 1.38), (0.72, 1.3), BUFFER_RED, None, 0.7)
    for s in (-0.85, 0.85):
        _cylinder(p, f, at(9.75, s, 1.0), at(10.2, s, 1.0), 0.19, (64, 64, 70), cap=STEEL, steps=10)
        _cylinder(
            p, f, at(-8.75, s, 1.0), at(-9.2, s, 1.0), 0.19, (64, 64, 70), cap=STEEL, steps=10
        )
    _turned3(p, f, at(9.3, 0.6, 1.32), [(0.0, 0.13), (0.3, 0.13)], (236, 236, 228))
    if steam:
        _puffs(p, f.at(*at(2.2, 0, 3.6)), 0.5)


def _puffs(p: Painter, start: Point, size: float) -> None:
    """A wisp of white steam rising to the right from `start`, `size` metres round at first."""
    x, y = start
    blobs = [
        (x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r) * M)
        for dx, dy, r in ((0.1, -0.4, size), (0.8, -1.3, size * 1.5), (1.9, -2.5, size * 2))
    ]
    p.soft(blobs, STEAM, 0.85, 0.15)


def _along(at: Local) -> Vec:
    return _unit(_minus(at(1, 0, 0), at(0, 0, 0)))


def _side(at: Local) -> Vec:
    return _unit(_minus(at(0, 1, 0), at(0, 0, 0)))


def _lining(
    p: Painter, f: Frame, at: Local, s: float, a: tuple[float, float], z: tuple[float, float]
) -> None:
    """An orange line round a panel on the side `s` across, with a black one inside it."""
    (a0, a1), (z0, z1) = a, z
    box = [at(a0, s, z0), at(a1, s, z0), at(a1, s, z1), at(a0, s, z1), at(a0, s, z0)]
    _line3(p, f, box, 0.06, LINING)
    inner = [
        at(a0 + 0.1, s, z0 + 0.1),
        at(a1 - 0.1, s, z0 + 0.1),
        at(a1 - 0.1, s, z1 - 0.1),
        at(a0 + 0.1, s, z1 - 0.1),
        at(a0 + 0.1, s, z0 + 0.1),
    ]
    _line3(p, f, inner, 0.05, (20, 20, 22))


def _tender_panel(
    p: Painter, f: Frame, at: Local, a: tuple[float, float], s: float, z: tuple[float, float]
) -> None:
    (a0, a1), (z0, z1) = a, z
    _lining(p, f, at, s + 0.01, (a0 + 0.3, a1 - 0.3), (z0 + 0.25, z1 - 0.25))
    _brass_plate(p, f, at, s + 0.02, (a0 + a1) / 2, (z0 + z1) / 2)


def _brass_plate(p: Painter, f: Frame, at: Local, s: float, a: float, z: float) -> None:
    ea = _unit(_minus(at(1, s, 0), at(0, s, 0)))
    c = at(a, s, z)
    oval = [
        _plus(_plus(c, ea, 0.42 * math.cos(t)), (0, 0, 1), 0.2 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 13)[:-1]
    ]
    _flat(p, f, oval, BRASS)
    _rod3(p, f, _plus(c, ea, -0.22), _plus(c, ea, 0.22), 0.06, (120, 40, 34))


def _band_round(p: Painter, f: Frame, at: Local, a: float, z: float, r: float, colour: RGB) -> None:
    """A thin band round a boiler `r` round at `a` along it, on the side facing the viewer."""
    es = _unit(_minus(at(0, 1, 0), at(0, 0, 0)))
    points = [
        _plus(_plus(at(a, 0, z), es, r * math.cos(t)), (0, 0, 1), r * math.sin(t))
        for t in np.linspace(math.radians(-40), math.radians(200), 12)
    ]
    shown = [q for q in points if _dot(_minus(q, at(a, 0, z)), _towards()) > -0.2]
    _line3(p, f, shown, 0.09, colour)


def _turned3(
    p: Painter,
    f: Frame,
    foot: Vec,
    profile: list[tuple[float, float]],
    colour: RGB,
    cap: RGB | None = None,
) -> None:
    """An upright round thing standing on `foot`, `profile` giving its radius at each height."""
    for (h0, r0), (h1, r1) in pairwise(profile):
        if h1 - h0 <= 1e-9:
            continue
        _cylinder(
            p,
            f,
            _plus(foot, (0, 0, 1), h0),
            _plus(foot, (0, 0, 1), h1),
            r0,
            colour,
            r1=r1,
            cap=cap if h1 == profile[-1][0] else colour,
            steps=14,
            gloss=0.15,
        )


def _roof_arc(
    p: Painter,
    f: Frame,
    at: Local,
    a: tuple[float, float],
    half: float,
    z: float,
    rise: float,
    colour: RGB,
) -> None:
    """A cab roof curved across from side to side, `half` wide each way, its eaves `z` up."""
    a0, a1 = a
    ss = np.linspace(-half, half, 9)
    arc = [(s, z + rise * (1 - (s / half) ** 2)) for s in ss]
    for (sa, za), (sb, zb) in pairwise(arc):
        _face(p, f, [at(a0, sa, za), at(a1, sa, za), at(a1, sb, zb), at(a0, sb, zb)], colour, 0.7)
    _face(
        p,
        f,
        [at(a1, s, h) for s, h in arc] + [at(a1, half, z - 0.08), at(a1, -half, z - 0.08)],
        colour,
        0.7,
    )


# The erecting shop: four arched bays side by side, each its own road in through a great door.
SHOP_U, SHOP_V = (0.0, 34.0), (24.5, 44.0)
SHOP_WALL, SHOP_RISE, SHOP_BAYS = 8.5, 3.8, 4
PIT_V = (15.5, 22.5)
TURNTABLE, TURNTABLE_R = (36.6, 8.0), 7.0
SIDING_V = 8.0


def _bay_arch(u0: float, u1: float, z: float, rise: float, steps: int = 14) -> Outline:
    """The top of an arched bay from `u0` to `u1`, its springing `z` up and its crown `rise` above."""
    return [
        (u0 + (u1 - u0) * t, z + rise * math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2)) ** 0.85)
        for t in np.linspace(0, 1, steps + 1)
    ]


# The cell's hexagon in units of the sprite: half its width, as far out as a whole-cell works
# may reach, and the share of it the cinders of the yard fill, their frayed edge reaching out to
# the game's foot line inside its fence (railroads.ui.pixel.scenery.FOOT_REACH).
RW_HALF = 32.6
RW_YARD = 0.905


def _rw_hexagon(k: float = RW_YARD) -> list[Point]:
    """The cell's hexagon round the middle of the works, `k` times its full size."""
    half = RW_HALF * k
    top = half / math.sqrt(3)
    return [
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    ]


def _rw_ground(p: Painter, f: Frame) -> None:
    """The works' yard of trodden cinders filling the cell's hexagon, its edges along the roads
    round the cell, inside the game's fence."""
    grounds.lay(p, _rw_hexagon(), "cinders", seed=7)


def _rw_reach(f: Frame, at: Local, a: float, step: float, half: float = 1.6) -> float:
    """How far a road along local metres `at` from `a` runs out, `step` at a time, with its bed
    `half` metres either side still on the yard."""
    yard = _rw_hexagon()
    while all(len(_clip([f.at(*at(a + step, s, 0))] * 3, yard)) for s in (-half, half)):
        a += step
    return a


def _rw_traverser_pit(p: Painter, f: Frame) -> None:
    """A pit 0.9 m deep across the front of the shop, its floor laid with the traverser's rails,
    and the traverser on it at the second road: a steel deck carrying a road and a tender in red
    primer, with its little engine cab and chimney at the back."""
    v0, v1 = PIT_V
    u0, u1 = 0.4, 43.6
    deep = -0.9
    mouth = [f.at(u0, v0), f.at(u1, v0), f.at(u1, v1), f.at(u0, v1)]
    _in_pit(
        p,
        mouth,
        [f.at(u0, v1, deep), f.at(u1, v1, deep), f.at(u1, v1), f.at(u0, v1)],
        shade(RW_BRICK, 0.8),
    )
    _in_pit(
        p,
        mouth,
        [f.at(u0, v0, deep), f.at(u0, v1, deep), f.at(u0, v1), f.at(u0, v0)],
        shade(RW_BRICK, 0.6),
    )
    _in_pit(
        p,
        mouth,
        [f.at(u0, v0, deep), f.at(u1, v0, deep), f.at(u1, v1, deep), f.at(u0, v1, deep)],
        (82, 76, 68),
    )
    for v in (16.4, 18.2, 19.8, 21.6):
        _in_pit(
            p,
            mouth,
            [
                f.at(u0, v - 0.06, deep + 0.12),
                f.at(u1, v - 0.06, deep + 0.12),
                f.at(u1, v + 0.06, deep + 0.12),
                f.at(u0, v + 0.06, deep + 0.12),
            ],
            RAIL,
        )
    for v in (v0, v1):
        _flat(
            p,
            f,
            [(u0, v - 0.25, 0), (u1, v - 0.25, 0), (u1, v + 0.25, 0), (u0, v + 0.25, 0)],
            (186, 180, 168),
        )
    t0, t1 = 10.0, 16.6
    deck = (96, 94, 92)
    _in_pit(
        p,
        mouth,
        [
            f.at(t1, v0 + 0.1, -0.7),
            f.at(t1, v1 - 0.1, -0.7),
            f.at(t1, v1 - 0.1),
            f.at(t1, v0 + 0.1),
        ],
        shade(deck, 0.62),
    )
    _in_pit(
        p,
        mouth,
        [
            f.at(t0, v0 + 0.1, -0.7),
            f.at(t1, v0 + 0.1, -0.7),
            f.at(t1, v0 + 0.1),
            f.at(t0, v0 + 0.1),
        ],
        shade(deck, 0.8),
    )
    _face(
        p,
        f,
        [(t0, v0 + 0.1, 0.05), (t1, v0 + 0.1, 0.05), (t1, v1 - 0.1, 0.05), (t0, v1 - 0.1, 0.05)],
        deck,
        0.7,
    )
    for k in range(1, 6):
        u = t0 + (t1 - t0) * k / 6
        _rod3(p, f, (u, v0 + 0.1, 0.06), (u, v1 - 0.1, 0.06), 0.04, shade(deck, 0.8))
    _rails(p, f, _across(12.75, v1 + 2.0), 0, 9.0, bed=False)


def _rw_turntable(p: Painter, f: Frame) -> None:
    """A turntable at the front corner: a round pit 1 m deep with a stone coping, a ring rail
    round its floor and a girder bridge across it carrying a road, lined up with the siding."""
    (cu, cv), r = TURNTABLE, TURNTABLE_R
    ex, ey = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    _flat(p, f, _round((cu, cv, 0), ex, ey, r + 0.5, 40), (176, 170, 158), 0.8)
    mouth = [f.at(*q) for q in _round((cu, cv, 0), ex, ey, r, 40)]
    p.polygon(mouth, shade(RW_BRICK, 0.7))
    _in_pit(p, mouth, [f.at(*q) for q in _round((cu, cv, -1.0), ex, ey, r, 40)], (84, 78, 70))
    ring = _round((cu, cv, -0.95), ex, ey, r - 0.45, 48)
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        if all(len(_clip([f.at(*q)] * 3, mouth)) for q in (a, b)):
            _rod3(p, f, a, b, 0.1, RAIL)
    at = _straight(cu, cv)
    deck = (70, 72, 76)
    girder = [at(a, 1.25, -0.25 - 0.55 * (1 - (a / r) ** 2)) for a in np.linspace(-r, r, 13)]
    side = [at(-r + 0.1, 1.25, 0.05), at(r - 0.1, 1.25, 0.05), *girder[::-1]]
    _in_pit(p, mouth, [f.at(*q) for q in side], shade(deck, 0.95))
    _face(
        p,
        f,
        [
            at(-r + 0.1, -1.25, 0.06),
            at(r - 0.1, -1.25, 0.06),
            at(r - 0.1, 1.25, 0.06),
            at(-r + 0.1, 1.25, 0.06),
        ],
        (104, 96, 86),
        0.7,
    )
    _rails(p, f, at, -r + 0.1, r - 0.1, bed=False)
    _flat(p, f, _round(at(0, 0, 0.08), ex, ey, 0.35, 10), (60, 60, 64))
    for a in (-r + 0.6, r - 0.6):
        _rod3(p, f, at(a, 1.3, 0.1), at(a + (0.9 if a < 0 else -0.9), 2.2, 1.0), 0.1, RW_IRON)


def _rw_roads(p: Painter, f: Frame) -> None:
    """The roads of the yard: the siding the new engine stands on, the line out past the
    turntable, and a short road from the traverser into each bay of the shop."""
    cu, cv = TURNTABLE
    siding = _straight(0.0, SIDING_V)
    _rails(p, f, siding, _rw_reach(f, siding, 0.5, -0.5), cu - TURNTABLE_R - 0.1)
    out = _across(cu, cv - TURNTABLE_R - 0.1)
    _rails(p, f, out, 0, _rw_reach(f, out, cv - TURNTABLE_R - 0.6, 0.5))
    _rails(p, f, _across(cu, PIT_V[0] - 0.1), 0, PIT_V[0] - 0.4 - (cv + TURNTABLE_R) + 0.4)
    width = (SHOP_U[1] - SHOP_U[0]) / SHOP_BAYS
    for k in range(SHOP_BAYS):
        u = SHOP_U[0] + width * (k + 0.5)
        _rails(p, f, _across(u, SHOP_V[0]), 0, SHOP_V[0] - PIT_V[1] - 0.25)


def _engine_front(p: Painter, f: Frame, u: float, v: float, window: list[Point]) -> None:
    """The front of an engine standing in the gloom just inside a doorway, seen through
    `window`: a dull red buffer beam with its buffers, the round smokebox door and the chimney."""

    def show(points: list[Vec], colour: RGB) -> None:
        _in_pit(p, window, [f.at(*q) for q in points], colour)

    ex, ez = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
    show(
        [
            (u - 1.4, v + 0.8, 0.0),
            (u + 1.4, v + 0.8, 0.0),
            (u + 1.4, v + 0.8, 1.3),
            (u - 1.4, v + 0.8, 1.3),
        ],
        (26, 24, 26),
    )
    show(_round((u, v + 0.6, 2.5), ex, ez, 0.9, 20), (34, 34, 38))
    show(_round((u, v + 0.5, 2.5), ex, ez, 0.66, 20), (48, 48, 52))
    show(
        [
            (u - 0.22, v + 0.7, 3.2),
            (u + 0.22, v + 0.7, 3.2),
            (u + 0.22, v + 0.7, 4.1),
            (u - 0.22, v + 0.7, 4.1),
        ],
        (30, 30, 34),
    )
    show(
        [(u - 1.4, v, 0.75), (u + 1.4, v, 0.75), (u + 1.4, v, 1.3), (u - 1.4, v, 1.3)],
        (110, 36, 32),
    )
    for s in (-0.85, 0.85):
        show(_round((u + s, v - 0.3, 1.0), ex, ez, 0.2, 10), (92, 92, 98))
    show(
        [(u - 0.15, v, 2.2), (u + 0.15, v, 2.2), (u + 0.15, v, 2.6), (u - 0.15, v, 2.6)],
        (120, 120, 124),
    )


def _rw_shop(p: Painter, f: Frame) -> None:
    """The erecting shop: four bays of red brick side by side under arched slate roofs with long
    roof lights and a louvred smoke vent along each crown; each bay's lit gable a great
    round-headed door under a cream arch with a fan-shaped window over it, cream string courses
    and copings and brick pilasters between the bays; engines stand in the gloom of three open
    doors and the fourth is shut with green doors; tall round-headed windows down its side."""
    u0, u1 = SHOP_U
    v0, v1 = SHOP_V
    wall, rise = SHOP_WALL, SHOP_RISE
    width = (u1 - u0) / SHOP_BAYS
    front = Face(f, u0, v0, True)
    side = Face(f, u1, v0, False)
    for k in range(SHOP_BAYS):
        b0, b1 = u0 + k * width, u0 + (k + 1) * width
        arch = _bay_arch(b0, b1, wall, rise)
        _extrude_v(p, f, (v0, v1), [(b0, 0.0), *arch, (b1, 0.0)], RW_BRICK, RW_SLATE, 0.75, None)
        glass = [(q, r) for q, r in pairwise(arch) if 0.2 < (q[0] - b0) / width < 0.8]
        for (ua, za), (ub, zb) in glass:
            if (ub - ua) - (zb - za) <= 0:
                continue
            _face(
                p,
                f,
                [
                    (ua, v0 + 1.4, za + 0.02),
                    (ua, v1 - 1.2, za + 0.02),
                    (ub, v1 - 1.2, zb + 0.02),
                    (ub, v0 + 1.4, zb + 0.02),
                ],
                RW_GLASS,
            )
        bars = [(ua, za) for (ua, za), _ in glass] + [glass[-1][1]]
        for v in np.arange(v0 + 1.4, v1 - 1.1, 1.55):
            _line3(p, f, [(ua, v, za + 0.05) for ua, za in bars], 0.09, shade(RW_GLASS, 0.62))
        for edge_v in (v0 + 1.4, v1 - 1.2):
            _line3(p, f, [(ua, edge_v, za + 0.05) for ua, za in bars], 0.12, shade(RW_SLATE, 0.8))
        crown = wall + rise
        mid = (b0 + b1) / 2
        lantern = [
            (mid - 0.8, crown - 0.15),
            (mid - 0.8, crown + 0.75),
            (mid, crown + 1.15),
            (mid + 0.8, crown + 0.75),
            (mid + 0.8, crown - 0.15),
        ]
        _extrude_v(p, f, (v0 + 3.0, v1 - 3.0), lantern, (70, 72, 78), RW_SLATE, 0.7, 0.7)
        for z in (crown + 0.05, crown + 0.3, crown + 0.55):
            _rod3(p, f, (mid + 0.81, v0 + 3.1, z), (mid + 0.81, v1 - 3.1, z), 0.08, (128, 130, 136))
        _bay_front(p, f, front, b0, b1, k)
    for k in range(SHOP_BAYS + 1):
        u = u0 + k * width
        _block(
            p,
            f,
            _straight(0, 0),
            (u - 0.45, u + 0.45),
            (-v0, -v0 + 0.35),
            (0, wall + 1.1),
            shade(RW_BRICK, 1.04),
            None,
            0.75,
        )
        _block(
            p,
            f,
            _straight(0, 0),
            (u - 0.6, u + 0.6),
            (-v0 - 0.1, -v0 + 0.5),
            (wall + 1.1, wall + 1.45),
            RW_DRESSING,
            RW_DRESSING,
            0.75,
        )
    depth = v1 - v0
    _pane(p, side, 0.35, depth, 0, 0.7, shade(RW_BRICK, 0.74))
    for k in range(4):
        s = depth * (k + 0.5) / 4
        _flat_on(p, side, _arched(s - 1.25, s + 1.25, 1.2, 5.6, 1.25), RW_DRESSING)
        _flat_on(p, side, _arched(s - 1.0, s + 1.0, 1.4, 5.6, 1.0), shade(RW_WINDOW, 0.9))
        for z in np.arange(2.2, 6.4, 0.9):
            _rod(p, side, (s - 1.0, z), (s + 1.0, z), 0.06, shade(RW_WINDOW, 1.6))
        _rod(p, side, (s, 1.4), (s, 6.6), 0.06, shade(RW_WINDOW, 1.6))
        if k:
            sp = depth * k / 4
            _block(
                p,
                f,
                _across(u1, v0),
                (-sp - 0.4, -sp + 0.4),
                (0, 0.3),
                (0, wall),
                shade(RW_BRICK, 1.04),
                None,
                0.75,
            )
    _ledge_band(p, side, 0, depth, wall + 0.15, RW_DRESSING)


def _pane(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, colour: RGB) -> None:
    """A flat patch of `colour` on a wall from `s0` to `s1` along it and `z0` to `z1` up it."""
    a = face.at
    p.polygon([a(s0, z0), a(s1, z0), a(s1, z1), a(s0, z1)], face.tone(colour))


def _rod(
    p: Painter,
    face: Face,
    start: tuple[float, float],
    end: tuple[float, float],
    wide: float,
    colour: RGB,
    o: float = 0.0,
) -> None:
    """A bar `wide` metres thick on a wall from (s, z) `start` to `end`, `o` out of it."""
    _bar(p, face.at(*start, o), face.at(*end, o), wide * M, face.tone(colour))


def _ledge_band(p: Painter, face: Face, s0: float, s1: float, z: float, colour: RGB) -> None:
    a = face.at
    p.polygon([a(s0, z), a(s1, z), a(s1, z, 0.15), a(s0, z, 0.15)], shade(colour, 1.05))
    p.polygon(
        [a(s0, z, 0.15), a(s1, z, 0.15), a(s1, z - 0.4, 0.15), a(s0, z - 0.4, 0.15)],
        face.tone(colour, 0.95),
    )


def _bay_front(p: Painter, f: Frame, front: Face, b0: float, b1: float, k: int) -> None:
    """The lit gable of one bay of the shop from `b0` to `b1` along it."""
    wall, rise = SHOP_WALL, SHOP_RISE
    _flat_on(p, front, [(b0, 0), (b1, 0), (b1, 0.7), (b0, 0.7)], shade(RW_BRICK, 0.74))
    arch = _bay_arch(b0 + 0.3, b1 - 0.3, wall, rise - 0.3)
    _line3(p, f, [(s, front.v, z) for s, z in arch], 0.38, RW_DRESSING)
    _ledge_band(p, front, b0, b1, wall + 0.2, RW_DRESSING)
    d0, d1 = b0 + 1.35, b1 - 1.35
    _flat_on(p, front, _arched(d0 - 0.45, d1 + 0.45, 0, 6.0, 1.15), RW_DRESSING)
    door = _arched(d0, d1, 0, 6.0, 0.95)
    _flat_on(p, front, door, RW_DARK)
    window = _on_face(front, door)
    mid = (b0 + b1) / 2
    if k == 2:
        for s0, s1 in ((d0, mid - 0.05), (mid + 0.05, d1)):
            leaf = [(s, z) for s, z in door if s0 - 0.01 <= s <= s1 + 0.01]
            outline = [
                (s0, 0),
                (s0, 6.0 if s0 == d0 else 6.9),
                *[q for q in leaf if q[1] > 6.0],
                (s1, 6.0 if s1 == d1 else 6.9),
                (s1, 0),
            ]
            _flat_on(p, front, outline, RW_DOOR)
            for s in np.linspace(s0 + 0.3, s1 - 0.3, 5):
                _rod3(
                    p,
                    f,
                    (s, front.v - 0.02, 0.1),
                    (s, front.v - 0.02, 6.0),
                    0.05,
                    shade(RW_DOOR, 0.8),
                )
            for z0, z1 in ((0.4, 3.0), (3.2, 5.8)):
                _rod3(
                    p,
                    f,
                    (s0 + 0.15, front.v - 0.03, z0),
                    (s1 - 0.15, front.v - 0.03, z1),
                    0.12,
                    shade(RW_DOOR, 1.3),
                )
                _rod3(
                    p,
                    f,
                    (s0 + 0.15, front.v - 0.03, z0),
                    (s1 - 0.15, front.v - 0.03, z0),
                    0.12,
                    shade(RW_DOOR, 1.3),
                )
    else:
        _in_pit(
            p,
            window,
            [
                f.at(d0, front.v + 6, 0),
                f.at(d1, front.v + 6, 0),
                f.at(d1, front.v),
                f.at(d0, front.v),
            ],
            (58, 52, 50),
        )
        for s in (-0.72, 0.72):
            _in_pit(
                p,
                window,
                [
                    f.at(mid + s - 0.05, front.v, 0.05),
                    f.at(mid + s + 0.05, front.v, 0.05),
                    f.at(mid + s + 0.05, front.v + 6, 0.05),
                    f.at(mid + s - 0.05, front.v + 6, 0.05),
                ],
                (112, 110, 112),
            )
        _engine_front(p, f, mid, front.v + 2.2 + k * 0.6, window)
    lunette = _bay_arch(b0 + 1.2, b1 - 1.2, wall + 0.55, rise - 1.05, 12)
    rim = _bay_arch(b0 + 0.9, b1 - 0.9, wall + 0.4, rise - 0.75, 12)
    _flat_on(p, front, rim, RW_DRESSING)
    _flat_on(p, front, lunette, shade(RW_WINDOW, 1.05))
    base = (mid, wall + 0.55)
    for s, z in lunette[2:-2:2]:
        _rod3(
            p,
            f,
            (base[0], front.v - 0.02, base[1]),
            (s, front.v - 0.02, z),
            0.07,
            shade(RW_DRESSING, 0.95),
        )
    _rod3(
        p,
        f,
        (b0 + 1.2, front.v - 0.02, wall + 0.6),
        (b1 - 1.2, front.v - 0.02, wall + 0.6),
        0.1,
        RW_DRESSING,
    )


def _rw_water_tower(p: Painter, f: Frame, u: float, v: float) -> None:
    """A water tower behind the turntable road: a red-brick base 5 m square with blind arches
    and a cream band, carrying a cast-iron tank 6.4 m square and 3 m deep, its flanged panels
    bolted in a grid, the water showing at its brim and a ladder up its side."""
    base, high = 5.0, 6.5
    at = _straight(0, 0)
    _block(
        p,
        f,
        at,
        (u - base / 2, u + base / 2),
        (-v - base / 2, -v + base / 2),
        (0, high),
        RW_BRICK,
        RW_BRICK,
        0.75,
    )
    lit, shaded = (
        Face(f, u - base / 2, v - base / 2, True),
        Face(f, u + base / 2, v - base / 2, False),
    )
    for face in (lit, shaded):
        _flat_on(p, face, _arched(0.8, base - 0.8, 0.0, 3.4, 0.85), shade(RW_BRICK, 0.82))
        _flat_on(p, face, [(0, 0), (base, 0), (base, 0.6), (0, 0.6)], shade(RW_BRICK, 0.74))
        _flat_on(
            p,
            face,
            [(0, high - 0.6), (base, high - 0.6), (base, high - 0.2), (0, high - 0.2)],
            RW_DRESSING,
        )
    tank, deep = 6.4, 3.0
    iron = (74, 80, 86)
    t = (u - tank / 2, u + tank / 2), (-v - tank / 2, -v + tank / 2)
    _block(p, f, at, *t, (high, high + deep), iron, shade(iron, 0.8), 0.7)
    lit = Face(f, u - tank / 2, v - tank / 2, True)
    shaded = Face(f, u + tank / 2, v - tank / 2, False)
    flange = shade(iron, 1.45)
    for face in (lit, shaded):
        for s in np.linspace(0, tank, 6)[1:-1]:
            _rod3(p, f, _fa(face, s, high), _fa(face, s, high + deep), 0.13, face.tone(flange))
        for z in (high + 1.0, high + 2.0):
            _rod3(p, f, _fa(face, 0, z), _fa(face, tank, z), 0.13, face.tone(flange))
        _rod3(
            p,
            f,
            _fa(face, 0, high + deep - 0.1),
            _fa(face, tank, high + deep - 0.1),
            0.24,
            face.tone(shade(iron, 1.6)),
        )
        _rod3(
            p,
            f,
            _fa(face, 0, high + 0.1),
            _fa(face, tank, high + 0.1),
            0.2,
            face.tone(shade(iron, 0.7)),
        )
    _flat(
        p,
        f,
        [
            (u - tank / 2 + 0.25, v - tank / 2 + 0.25, high + deep - 0.3),
            (u + tank / 2 - 0.25, v - tank / 2 + 0.25, high + deep - 0.3),
            (u + tank / 2 - 0.25, v + tank / 2 - 0.25, high + deep - 0.3),
            (u - tank / 2 + 0.25, v + tank / 2 - 0.25, high + deep - 0.3),
        ],
        WATER,
    )
    lx = u - 1.6
    for s in (lx, lx + 0.5):
        _rod3(
            p,
            f,
            (s, v - base / 2 - 0.1, 0),
            (s, v - tank / 2 - 0.1, high + deep + 0.6),
            0.07,
            (40, 40, 44),
        )
    for z in np.arange(0.4, high + deep + 0.5, 0.45):
        frac = z / (high + deep + 0.6)
        vv = v - base / 2 - 0.1 + (base / 2 - tank / 2) * frac
        _rod3(p, f, (lx, vv, z), (lx + 0.5, vv, z), 0.05, (40, 40, 44))


def _fa(face: Face, s: float, z: float) -> Vec:
    u, v = face.ground(s)
    return (u, v, z)


def _water_crane(p: Painter, f: Frame, u: float, v: float) -> None:
    """A water crane beside the siding: a fluted cast-iron column with its arm swung over the
    road, a leather bag hanging from it and a fire devil at its foot."""
    _turned3(
        p,
        f,
        (u, v, 0),
        [(0, 0.42), (0.5, 0.42), (0.55, 0.22), (3.0, 0.18), (3.2, 0.3)],
        RW_IRON,
        RW_IRON,
    )
    arm = [(u, v, 3.1), (u, v - 2.6, 3.1)]
    _rod3(p, f, *arm, 0.24, RW_IRON)
    _rod3(p, f, (u, v - 0.4, 3.2), (u, v - 2.0, 3.5), 0.05, RW_IRON)
    _rod3(p, f, (u, v - 2.6, 3.0), (u + 0.1, v - 2.5, 1.6), 0.26, (60, 44, 34))
    _turned3(p, f, (u + 0.9, v + 0.5, 0), [(0, 0.2), (0.7, 0.25)], (40, 38, 38))
    x, y = f.at(u + 0.9, v + 0.5, 0.75)
    p.blob(x - 0.2 * M, y - 0.12 * M, x + 0.2 * M, y + 0.1 * M, (240, 120, 40))


def _wheelset(p: Painter, f: Frame, u: float, v: float, r: float, paint: RGB) -> None:
    """A pair of wheels on their axle standing on a rail: the far one, the axle and the near one
    with its bright tyre."""
    at = _straight(u, v)
    _flat(p, f, _round(at(0, -0.72, r), _along(at), (0, 0, 1), r, 20), shade(paint, 0.55))
    _cylinder(p, f, at(0, -0.72, r), at(0, 0.72, r), 0.11, STEEL, steps=8)
    _wheel(p, f, at, 0, 0.72, r, paint, 12, weight=True)
    _line3(
        p, f, _arc(at(0, 0.72, r), _along(at), (0, 0, 1), r * 0.97, 0, 2 * math.pi, 20), 0.07, STEEL
    )


def _boiler(
    p: Painter, f: Frame, u0: float, u1: float, v: float, r: float, paint: RGB, firebox: bool
) -> None:
    """A locomotive boiler lying along the lit walls on two timber cradles, in `paint`, its tube
    plate showing at the near end, with its square firebox at the back if `firebox`."""
    for u in (u0 + 1.0, u1 - 1.0):
        _block(
            p,
            f,
            _straight(0, 0),
            (u - 0.25, u + 0.25),
            (-v - r, -v + r),
            (0, 0.5),
            TIMBER,
            shade(TIMBER, 1.1),
            0.7,
        )
    z = r + 0.35
    if firebox:
        _block(
            p,
            f,
            _straight(0, 0),
            (u0 - 1.8, u0),
            (-v - r * 0.95, -v + r * 0.95),
            (0.35, z + r * 1.05),
            paint,
            shade(paint, 1.05),
            0.7,
        )
    _cylinder(p, f, (u0, v, z), (u1, v, z), r, paint, cap=shade(paint, 0.9), steps=18, gloss=0.12)
    plate = (u1 + 0.01, v, z)
    ev, ez = (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
    for rr in (0.25, 0.5):
        for t in np.linspace(0, 2 * math.pi, int(rr * 22) + 1)[:-1]:
            q = _plus(_plus(plate, ev, rr * r * math.cos(t)), ez, rr * r * math.sin(t))
            x, y = f.at(*q)
            p.blob(x - 0.07 * M, y - 0.07 * M, x + 0.07 * M, y + 0.07 * M, (40, 36, 34))


def railway_works() -> Sprite:
    """A railway works filling its cell, 44 m a side: a red-brick erecting shop of four arched
    bays with roof lights and smoke vents, roads running in through its great round-headed doors
    where engines stand in the gloom; a traverser in its pit across the front carrying a tender
    in red primer; a water tower with a cast-iron tank; a turntable at the corner; a six-coupled
    engine just out of the paint shop in lined green with a copper-capped chimney and brass dome
    on the siding beside a water crane; and new boilers on cradles and wheelsets on a rail in the
    yard."""
    p = Painter(72, 60, (36, 38))
    f = Frame(-44 * M, 0.0)
    _rw_ground(p, f)
    _rw_traverser_pit(p, f)
    _rw_turntable(p, f)
    _rw_roads(p, f)
    _rw_shop(p, f)
    _rw_water_tower(p, f, 39.6, 34.0)
    _rw_stores(p, f)
    _tender_body(p, f, _across(12.75, PIT_V[1] - 0.3, 0.1), PRIMER)
    _traverser_cab(p, f, 14.7, 16.5, 19.4, 22.3)
    _water_crane(p, f, 27.6, 10.6)
    _engine(p, f, _straight(12.0, SIDING_V), steam=True)
    _boiler(p, f, 2.5, 8.5, 3.0, 0.82, PRIMER, False)
    _boiler(p, f, 13.0, 18.0, 3.0, 0.8, ENGINE_BLACK, True)
    _rails(p, f, _straight(0, 3.2), 19.5, 29.0)
    for k in range(4):
        _wheelset(p, f, 20.7 + 2.2 * k, 3.2, 0.86, PRIMER)
    return p.sprite()


def _traverser_cab(p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float) -> None:
    """The traverser's little iron engine house standing on its deck: a window and a door on its
    lit side, a low roof and a stove pipe smoking."""
    iron = (88, 92, 98)
    _block(p, f, _straight(0, 0), (u0, u1), (-v1, -v0), (0.1, 2.5), iron, None, 0.7)
    _face(
        p,
        f,
        [
            (u0 - 0.15, v0 - 0.15, 2.5),
            (u1 + 0.15, v0 - 0.15, 2.5),
            (u1 + 0.15, v1 + 0.15, 2.75),
            (u0 - 0.15, v1 + 0.15, 2.75),
        ],
        (52, 52, 56),
        0.7,
    )
    lit = Face(f, u0, v0, True)
    _pane(p, lit, 0.3, 0.9, 0.1, 2.0, (40, 40, 44))
    side = Face(f, u1, v0, False)
    _pane(p, side, 0.5, 2.2, 1.3, 2.0, (150, 180, 196))
    _turned3(
        p, f, ((u0 + u1) / 2, v1 - 0.5, 2.7), [(0, 0.12), (1.0, 0.12), (1.1, 0.2)], (40, 40, 44)
    )
    _puffs(p, f.at((u0 + u1) / 2, v1 - 0.5, 3.9), 0.35)


def _rw_stores(p: Painter, f: Frame) -> None:
    """Stores between the shop and the water tower: boiler plates stacked on bearers and a heap
    of coal for the stationary engines."""
    at = _straight(0, 0)
    for k in range(5):
        _block(
            p,
            f,
            at,
            (35.0 + 0.05 * k, 36.6 - 0.05 * k),
            (-30.0, -25.5),
            (0.25 + 0.14 * k, 0.39 + 0.14 * k),
            (112, 116, 122),
            (128, 132, 138),
            0.6,
        )
    _cylinder(p, f, (41.4, 27.2, 0), (41.4, 27.2, 1.5), 2.0, (44, 44, 48), r1=0.15, steps=14)
    for du, dv in ((-1.9, -1.2), (0.6, -2.1), (2.0, 0.3)):
        x, y = f.at(41.4 + du, 27.2 + dv, 0.1)
        p.blob(x - 0.25 * M, y - 0.15 * M, x + 0.25 * M, y + 0.12 * M, (40, 40, 44))


def _tender_body(p: Painter, f: Frame, at: Local, paint: RGB) -> None:
    """A tender in `paint` with its tank empty, standing on local metres `at` from `a` 0 to 6.6:
    frames and wheels under a body with a flared top and a red buffer beam at its near end."""
    _block(p, f, at, (0.2, 6.4), (-0.55, 0.55), (0.42, 1.2), ENGINE_BLACK, None, 0.8)
    for a in (1.2, 3.3, 5.4):
        _wheel(p, f, at, a, 0.72, 0.6, shade(paint, 0.8), 10)
        _block(p, f, at, (a - 0.28, a + 0.28), (0.85, 1.05), (0.4, 1.22), ENGINE_BLACK, None, 0.8)
    _block(p, f, at, (0.3, 6.3), (-1.32, 1.32), (1.2, 3.0), paint, shade(paint, 0.6), 0.7)
    _block(
        p, f, at, (0.3, 6.3), (-1.42, 1.42), (3.0, 3.2), shade(paint, 1.08), shade(paint, 0.7), 0.7
    )
    _block(p, f, at, (6.3, 6.5), (-1.38, 1.38), (0.72, 1.22), BUFFER_RED, None, 0.7)
    for s in (-0.85, 0.85):
        _cylinder(p, f, at(6.5, s, 0.98), at(6.9, s, 0.98), 0.18, (64, 64, 70), cap=STEEL, steps=10)


# The arms works.

ARS_WALL: RGB = (146, 148, 148)
ARS_DRESSING: RGB = (208, 204, 192)
ARS_ROOF: RGB = (60, 72, 98)
ARS_GLASS: RGB = (50, 60, 78)
OLIVE: RGB = (98, 106, 60)
GUN_BLUE: RGB = (56, 66, 90)
GUNMETAL: RGB = (96, 100, 106)
GRAVEL: RGB = (166, 156, 128)
EARTH: RGB = (128, 102, 70)
TURF: RGB = (100, 130, 62)
REVETMENT: RGB = (118, 90, 62)
TARGET_RED: RGB = (196, 46, 40)
FLAG_RED: RGB = (204, 40, 36)
GLOW: RGB = (250, 150, 50)
CRATE: RGB = (106, 112, 66)
STENCIL: RGB = (232, 214, 120)
SMOKE: RGB = (176, 174, 176)


def _facing(u: float, v: float, way: str, z: float = 0.0) -> Local:
    """Local metres from (u, v, z) for something pointing `way` (+u, -u, +v or -v): `a` the way
    it points and `s` across it towards the viewer."""
    if way == "+u":
        return lambda a, s, h: (u + a, v - s, z + h)
    if way == "-u":
        return lambda a, s, h: (u - a, v - s, z + h)
    if way == "+v":
        return lambda a, s, h: (u + s, v + a, z + h)
    return lambda a, s, h: (u + s, v - a, z + h)


def _depth(q: Vec) -> float:
    return _dot(q, _towards())


def _beam(p: Painter, f: Frame, a: Vec, b: Vec, wide: float, high: float, colour: RGB) -> None:
    """A straight beam of square section `wide` by `high` from `a` to `b`, at any slope."""
    w = _unit(_minus(b, a))
    e = _unit(_cross(w, (0.0, 0.0, 1.0)))
    up = _cross(e, w)
    c = [
        _plus(_plus(q, e, x * wide / 2), up, y * high / 2)
        for q in (a, b)
        for x in (-1, 1)
        for y in (-1, 1)
    ]
    middle = _plus(a, _minus(b, a), 0.5)
    for quad in (
        (0, 1, 5, 4),
        (2, 3, 7, 6),
        (0, 2, 6, 4),
        (1, 3, 7, 5),
        (0, 1, 3, 2),
        (4, 5, 7, 6),
    ):
        points = [c[i] for i in quad]
        n = _normal(points)
        centre = tuple(sum(q[i] for q in points) / 4 for i in range(3))
        if _dot(n, _minus(centre, middle)) < 0:
            n = (-n[0], -n[1], -n[2])
        if _dot(n, _towards()) > 1e-9:
            p.polygon([f.at(*q) for q in points], shade(colour, _tone(n)), shade(colour, 0.55))


def _field_gun(p: Painter, f: Frame, at: Local, firing: bool = False) -> None:
    """A field gun in olive drab on local metres `at`, pointing along `a`: two spoked wheels on
    their axle, a shield, a cradle carrying a blued barrel with its breech block, and a box trail
    resting on its spade behind; a flash at the muzzle if `firing`."""
    parts: list[tuple[float, Callable[[], None]]] = []

    def add(centre: Vec, draw: Callable[[], None]) -> None:
        parts.append((_depth(centre), draw))

    r = 0.68
    for s in (-0.82, 0.82):
        add(at(0, s * 1.2, r), lambda s=s: _wheel(p, f, at, 0, s, r, OLIVE, 12))
    add(
        at(0, 0, r),
        lambda: _cylinder(p, f, at(0, -0.82, r), at(0, 0.82, r), 0.06, GUNMETAL, steps=8),
    )
    add(
        at(-1.6, 0, 0.5),
        lambda: _beam(p, f, at(-0.2, 0, 0.62), at(-3.2, 0, 0.16), 0.3, 0.26, OLIVE),
    )
    add(
        at(-3.25, 0, 0.2),
        lambda: _beam(
            p, f, at(-3.2, -0.3, 0.12), at(-3.2, 0.3, 0.12), 0.1, 0.32, shade(OLIVE, 0.8)
        ),
    )
    add(
        at(0.35, 0, 0.92),
        lambda: _beam(p, f, at(-0.7, 0, 0.92), at(1.4, 0, 0.92), 0.26, 0.2, OLIVE),
    )
    add(
        at(1.4, 0, 1.12),
        lambda: _cylinder(
            p,
            f,
            at(0.25, 0, 1.12),
            at(2.35, 0, 1.12),
            0.09,
            GUN_BLUE,
            r1=0.075,
            cap=(20, 20, 24),
            steps=10,
            gloss=0.25,
        ),
    )
    add(
        at(-0.4, 0, 1.12),
        lambda: _cylinder(
            p, f, at(-0.75, 0, 1.12), at(0.25, 0, 1.12), 0.11, GUN_BLUE, steps=10, gloss=0.25
        ),
    )
    add(
        at(-0.82, 0, 1.12),
        lambda: _beam(p, f, at(-0.95, 0, 1.12), at(-0.72, 0, 1.12), 0.26, 0.26, GUNMETAL),
    )

    def shield() -> None:
        outline = [(-0.95, 0.5), (0.95, 0.5), (0.95, 1.45), (0.7, 1.7), (-0.7, 1.7), (-0.95, 1.45)]
        _face(p, f, [at(0.18, s, z) for s, z in outline], OLIVE, 0.6)
        _rod3(p, f, at(0.17, -0.95, 1.45), at(0.17, 0.95, 1.45), 0.04, shade(OLIVE, 1.25))

    add(at(0.18, 0, 1.1), shield)
    for _, draw in sorted(parts, key=lambda part: part[0]):
        draw()
    if firing:
        x, y = f.at(*at(2.6, 0, 1.15))
        p.soft([(x - 0.9 * M, y - 0.7 * M, x + 0.9 * M, y + 0.7 * M)], GLOW, 0.95, 0.2)
        p.soft([(x - 0.4 * M, y - 0.3 * M, x + 0.4 * M, y + 0.3 * M)], (255, 236, 170), 1.0, 0.1)


def _barrel_rack(
    p: Painter, f: Frame, u0: float, u1: float, v: float, count: int, r: float, layers: int = 2
) -> None:
    """Gun barrels `r` round at the breech lying along the lit walls on timber trestles from `u0`
    to `u1`, `count` side by side from `v` back and a layer fewer on top of them, their dark bores
    towards the viewer."""
    at = _straight(0, 0)
    for u in (u0 + 0.9, u1 - 1.2):
        _block(
            p,
            f,
            at,
            (u - 0.2, u + 0.2),
            (-v - count * 2.3 * r, -v + 0.4),
            (0, 0.55),
            TIMBER,
            shade(TIMBER, 1.12),
            0.7,
        )
    barrels = []
    for layer in range(layers):
        for k in range(count - layer):
            bv = v + (k + 0.5 * layer) * 2.3 * r + r
            bz = 0.55 + r + layer * 1.85 * r
            barrels.append((-bv + bz, bv, bz))
    for _, bv, bz in sorted(barrels):
        _cylinder(
            p,
            f,
            (u0, bv, bz),
            (u1 - 0.6, bv, bz),
            r,
            GUN_BLUE,
            r1=r * 0.72,
            cap=GUN_BLUE,
            steps=12,
            gloss=0.3,
        )
        _cylinder(
            p,
            f,
            (u1 - 0.6, bv, bz),
            (u1, bv, bz),
            r * 0.84,
            GUN_BLUE,
            cap=GUNMETAL,
            steps=12,
            gloss=0.3,
        )
        _flat(p, f, _round((u1 + 0.01, bv, bz), (0, 1, 0), (0, 0, 1), r * 0.42, 10), (16, 16, 20))


def _shells(p: Painter, f: Frame, u: float, v: float, rows: int, cols: int) -> None:
    """Heavy shells standing on a pallet at (u, v): brass cases under grey steel noses with a
    copper driving band, `rows` deep and `cols` across."""
    gap = 0.4
    _block(
        p,
        f,
        _straight(0, 0),
        (u - 0.25, u + cols * gap + 0.05),
        (-v - rows * gap - 0.05, -v + 0.25),
        (0, 0.18),
        TIMBER,
        shade(TIMBER, 1.1),
        0.7,
    )
    for i in reversed(range(rows)):
        for j in range(cols):
            foot = (u + j * gap, v + i * gap, 0.18)
            _cylinder(
                p,
                f,
                foot,
                _plus(foot, (0, 0, 1), 0.62),
                0.15,
                BRASS,
                cap=BRASS,
                steps=10,
                gloss=0.35,
            )
            _turned3(
                p,
                f,
                _plus(foot, (0, 0, 1), 0.62),
                [(0.0, 0.15), (0.06, 0.15), (0.24, 0.14), (0.4, 0.09), (0.48, 0.02)],
                (124, 128, 120),
            )
            _band_ring(p, f, _plus(foot, (0, 0, 1), 0.66), 0.152, COPPER)


def _band_ring(p: Painter, f: Frame, centre: Vec, r: float, colour: RGB) -> None:
    """A band round the front of an upright round thing at `centre`."""
    points = _arc(centre, (1, 0, 0), (0, 1, 0), r, math.radians(135), math.radians(315), 8)
    _line3(p, f, points, 0.05, colour)


def _crates(p: Painter, f: Frame, u: float, v: float, rows: tuple[int, ...]) -> None:
    """Olive ammunition boxes 1.2 by 0.6 m stacked on (u, v): `rows[0]` side by side along the lit
    walls, `rows[1]` on top and so on, each with a stencilled yellow band and rope handles."""
    at = _straight(0, 0)
    for level, count in enumerate(rows):
        for k in range(count):
            a0 = u + (k + level * 0.5) * 1.25
            z0 = level * 0.5
            _block(
                p,
                f,
                at,
                (a0, a0 + 1.2),
                (-v - 0.6, -v),
                (z0, z0 + 0.5),
                CRATE,
                shade(CRATE, 1.12),
                0.7,
            )
            _rod3(
                p,
                f,
                (a0 + 0.15, v - 0.01, z0 + 0.28),
                (a0 + 0.55, v - 0.01, z0 + 0.28),
                0.08,
                STENCIL,
            )
            _rod3(
                p,
                f,
                (a0 + 1.21, v + 0.2, z0 + 0.3),
                (a0 + 1.21, v + 0.4, z0 + 0.3),
                0.06,
                (190, 170, 120),
            )


def _crossed_guns(p: Painter, f: Frame, face: Face, s: float, z: float, size: float) -> None:
    """The arsenal's sign on a wall: two brass cannon crossed over a dark blue roundel with three
    brass balls piled under them, `size` metres across, centred `s` along and `z` up."""
    rim = [
        (s + size * 0.55 * math.cos(t), z + size * 0.55 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 21)[:-1]
    ]
    _flat_on(p, face, rim, BRASS, 0.04)
    rim = [
        (s + size * 0.48 * math.cos(t), z + size * 0.48 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 21)[:-1]
    ]
    _flat_on(p, face, rim, GUN_BLUE, 0.05)
    for way in (-1, 1):
        breech = (s - way * size * 0.42, z - size * 0.3)
        muzzle = (s + way * size * 0.42, z + size * 0.3)
        dx, dz = muzzle[0] - breech[0], muzzle[1] - breech[1]
        length = math.hypot(dx, dz)
        nx, nz = -dz / length, dx / length
        tube = [
            (breech[0] + nx * 0.11 * size, breech[1] + nz * 0.11 * size),
            (muzzle[0] + nx * 0.06 * size, muzzle[1] + nz * 0.06 * size),
            (muzzle[0] - nx * 0.06 * size, muzzle[1] - nz * 0.06 * size),
            (breech[0] - nx * 0.11 * size, breech[1] - nz * 0.11 * size),
        ]
        _flat_on(p, face, tube, BRASS, 0.07)
        _rod(p, face, breech, muzzle, 0.03 * size, shade(BRASS, 1.2), 0.08)
    for ds, dz in ((-0.1, -0.33), (0.1, -0.33), (0.0, -0.17)):
        ball = [
            (s + ds * size + 0.075 * size * math.cos(t), z + dz * size + 0.075 * size * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 9)[:-1]
        ]
        _flat_on(p, face, ball, BRASS, 0.08)


def _gun_shop(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    heights: tuple[float, float, float],
    bays: int,
    clerestory_lights: int,
) -> None:
    """A stone gun shop running along the lit walls under a clerestory: aisles under lean-to
    roofs of blue slate either side of a taller nave lit by a row of windows high up, tall
    round-headed windows with olive glazing bars between pilasters along its lit side, a louvred
    vent along its ridge, and at its gable end a great arched door, a round window high up, pale
    copings stepping with its roofs and the crossed brass cannon of the arsenal."""
    u0, u1 = u
    v0, v1 = v
    aisle_h, clere_h, ridge_h = heights
    aisle = (v1 - v0) * 0.25
    lean = aisle_h + aisle * 0.4
    mid = (v0 + v1) / 2
    profile = [
        (v0, 0.0),
        (v0, aisle_h),
        (v0 + aisle, lean),
        (v0 + aisle, clere_h),
        (mid, ridge_h),
        (v1 - aisle, clere_h),
        (v1 - aisle, lean),
        (v1, aisle_h),
        (v1, 0.0),
    ]
    _extrude_u(p, f, (u0, u1), profile, ARS_WALL, ARS_ROOF, 0.75, None)
    lit = Face(f, u0, v0, True)
    length = u1 - u0
    _pane(p, lit, 0, length, 0, 0.7, shade(ARS_WALL, 0.76))
    bay = length / bays
    for k in range(bays):
        s = (k + 0.5) * bay
        wide = min(1.7, bay * 0.42)
        _flat_on(
            p,
            lit,
            _arched(s - wide / 2 - 0.22, s + wide / 2 + 0.22, 1.05, aisle_h - 1.7, wide / 2 + 0.22),
            ARS_DRESSING,
        )
        _flat_on(
            p, lit, _arched(s - wide / 2, s + wide / 2, 1.25, aisle_h - 1.7, wide / 2), ARS_GLASS
        )
        for zz in np.arange(1.25 + 0.8, aisle_h - 1.7, 0.8):
            _rod(p, lit, (s - wide / 2, zz), (s + wide / 2, zz), 0.07, OLIVE)
        _rod(p, lit, (s, 1.25), (s, aisle_h - 1.7 + wide / 2), 0.07, OLIVE)
        _ledge(p, lit, s - wide / 2 - 0.3, s + wide / 2 + 0.3, 1.2, 0.15, 0.2, ARS_DRESSING)
    for k in range(bays + 1):
        s = k * bay
        _block(
            p,
            f,
            _straight(0, 0),
            (u0 + s - 0.3, u0 + s + 0.3),
            (-v0, -v0 + 0.25),
            (0, aisle_h),
            shade(ARS_WALL, 1.04),
            None,
            0.8,
        )
    _ledge(p, lit, 0, length, aisle_h, 0.3, 0.35, ARS_DRESSING)
    for t in (0.35, 0.7):
        _rod3(
            p,
            f,
            (u0, v0 + aisle * t, aisle_h + (lean - aisle_h) * t + 0.03),
            (u1, v0 + aisle * t, aisle_h + (lean - aisle_h) * t + 0.03),
            0.05,
            shade(ARS_ROOF, 0.8),
        )
    clere = Face(f, u0, v0 + aisle, True)
    span = length / clerestory_lights
    for k in range(clerestory_lights):
        s = (k + 0.5) * span
        wide = span * 0.5
        _flat_on(
            p,
            clere,
            _arched(s - wide / 2, s + wide / 2, lean + 0.4, clere_h - 0.9, wide * 0.3),
            ARS_GLASS,
        )
        _rod(p, clere, (s, lean + 0.4), (s, clere_h - 0.6), 0.06, OLIVE)
    _ledge(p, clere, 0, length, clere_h, 0.25, 0.3, ARS_DRESSING)
    for t in (0.3, 0.6):
        _rod3(
            p,
            f,
            (u0, v0 + aisle + (mid - v0 - aisle) * t, clere_h + (ridge_h - clere_h) * t + 0.03),
            (u1, v0 + aisle + (mid - v0 - aisle) * t, clere_h + (ridge_h - clere_h) * t + 0.03),
            0.05,
            shade(ARS_ROOF, 0.8),
        )
    vent = [
        (mid - 0.7, ridge_h - 0.4),
        (mid - 0.7, ridge_h + 0.55),
        (mid, ridge_h + 0.95),
        (mid + 0.7, ridge_h + 0.55),
        (mid + 0.7, ridge_h - 0.4),
    ]
    _extrude_u(
        p,
        f,
        (u0 + length * 0.15, u1 - length * 0.15),
        [(v, z) for v, z in vent],
        (78, 82, 90),
        ARS_ROOF,
        0.7,
        0.7,
    )
    end = Face(f, u1, v0, False)
    edge = [(v - v0, z) for v, z in profile[1:-1]]
    _line3(p, f, [(u1 + 0.02, v0 + s, z + 0.1) for s, z in edge], 0.3, ARS_DRESSING)
    d0, d1 = mid - v0 - (v1 - v0) * 0.13, mid - v0 + (v1 - v0) * 0.13
    door_h = aisle_h * 0.72
    _flat_on(p, end, _arched(d0 - 0.3, d1 + 0.3, 0, door_h, (d1 - d0) / 2 + 0.3), ARS_DRESSING)
    door = _arched(d0, d1, 0, door_h, (d1 - d0) / 2)
    _flat_on(p, end, door, (34, 32, 34))
    leaf = [
        (d0, 0),
        (d0 + (d1 - d0) * 0.45, 0),
        (d0 + (d1 - d0) * 0.45, door_h + 0.4),
        (d0, door_h),
    ]
    _flat_on(p, end, leaf, OLIVE)
    for k in range(1, 4):
        ss = d0 + (d1 - d0) * 0.45 * k / 4
        _rod(p, end, (ss, 0.1), (ss, door_h), 0.05, shade(OLIVE, 0.8))
    for side in (aisle * 0.5, (v1 - v0) - aisle * 0.5):
        _flat_on(p, end, _arched(side - 0.6, side + 0.6, 1.3, aisle_h - 1.6, 0.6), ARS_GLASS)
    oculus_z = (clere_h + ridge_h) / 2 + 0.1
    _flat_on(
        p,
        end,
        [
            (mid - v0 + 0.85 * math.cos(t), oculus_z + 0.85 * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 17)[:-1]
        ],
        ARS_DRESSING,
    )
    _flat_on(
        p,
        end,
        [
            (mid - v0 + 0.6 * math.cos(t), oculus_z + 0.6 * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 17)[:-1]
        ],
        ARS_GLASS,
    )
    room = oculus_z - 0.85 - (door_h + (d1 - d0) / 2 + 0.3)
    _crossed_guns(
        p, f, end, mid - v0, door_h + (d1 - d0) / 2 + 0.25 + room * 0.45, min(3.2, room * 0.86)
    )


def _square_stack(
    p: Painter, f: Frame, u: float, v: float, side: float, tall: float, foot: float = 0.0
) -> None:
    """A square stone stack `side` metres a side and `tall` high on (u, v): a plinth, pale bands,
    an iron cap and smoke rising from it."""
    at = _straight(0, 0)
    h = side / 2
    _block(
        p,
        f,
        at,
        (u - h - 0.15, u + h + 0.15),
        (-v - h - 0.15, -v + h + 0.15),
        (foot, foot + 1.0),
        shade(ARS_WALL, 0.9),
        None,
        0.75,
    )
    _block(
        p, f, at, (u - h, u + h), (-v - h, -v + h), (foot + 1.0, tall - 0.7), ARS_WALL, None, 0.75
    )
    for z in (tall * 0.55, tall - 1.6):
        _block(
            p,
            f,
            at,
            (u - h - 0.08, u + h + 0.08),
            (-v - h - 0.08, -v + h + 0.08),
            (z, z + 0.3),
            ARS_DRESSING,
            None,
            0.75,
        )
    _block(
        p,
        f,
        at,
        (u - h - 0.15, u + h + 0.15),
        (-v - h - 0.15, -v + h + 0.15),
        (tall - 0.7, tall),
        (52, 54, 58),
        (30, 30, 34),
        0.75,
    )
    x, y = f.at(u + 0.3, v, tall + 0.6)
    blobs = [
        (x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r) * M)
        for dx, dy, r in ((0.0, -0.4, 0.8), (1.0, -1.8, 1.15), (2.4, -3.4, 1.5))
    ]
    p.soft(blobs, SMOKE, 0.8, 0.2)


def _forge(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], wall: float
) -> None:
    """A low stone smithy under a blue slate roof with a square stack at its back: its wide
    doorway open on the glow of the hearth, an anvil and a quench tub before it."""
    u0, u1 = u
    v0, v1 = v
    mid = (v0 + v1) / 2
    _square_stack(p, f, u1 - 1.4, v1 - 1.4, 1.5, wall + 7.5)
    _extrude_u(
        p,
        f,
        (u0, u1),
        [(v0, 0.0), (v0, wall), (mid, wall + 2.2), (v1, wall), (v1, 0.0)],
        ARS_WALL,
        ARS_ROOF,
        0.75,
        None,
    )
    lit = Face(f, u0, v0, True)
    length = u1 - u0
    _pane(p, lit, 0, length, 0, 0.6, shade(ARS_WALL, 0.76))
    _ledge(p, lit, 0, length, wall, 0.2, 0.25, ARS_DRESSING)
    d0, d1 = length * 0.22, length * 0.62
    _flat_on(p, lit, _arched(d0 - 0.25, d1 + 0.25, 0, wall - 1.4, 0.8), ARS_DRESSING)
    door = _arched(d0, d1, 0, wall - 1.4, 0.55)
    _flat_on(p, lit, door, (40, 30, 28))
    window = _on_face(lit, door)
    gx, gy = lit.at((d0 + d1) / 2, 0.9, -1.5)
    _in_pit(
        p,
        window,
        [
            (gx + 1.6 * M * math.cos(t), gy + 0.9 * M * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 13)[:-1]
        ],
        shade(GLOW, 0.8),
    )
    _in_pit(
        p,
        window,
        [
            (gx + 0.8 * M * math.cos(t), gy + 0.45 * M * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 13)[:-1]
        ],
        (255, 214, 120),
    )
    _flat_on(p, lit, _arched(length * 0.75, length * 0.9, 1.3, wall - 1.3, 0.4), ARS_GLASS)
    end = Face(f, u1, v0, False)
    _pane(p, end, 0, v1 - v0, 0, 0.6, shade(ARS_WALL, 0.76))
    _flat_on(
        p, end, _arched(mid - v0 - 0.5, mid - v0 + 0.5, wall - 0.4, wall + 0.6, 0.5), (50, 50, 54)
    )
    ax, av = u0 + (d0 + d1) / 2 + 0.6, v0 - 1.6
    _block(
        p,
        f,
        _straight(0, 0),
        (ax - 0.25, ax + 0.25),
        (-av - 0.25, -av + 0.25),
        (0, 0.5),
        TIMBER,
        shade(TIMBER, 1.1),
        0.7,
    )
    _block(
        p,
        f,
        _straight(0, 0),
        (ax - 0.45, ax + 0.4),
        (-av - 0.14, -av + 0.14),
        (0.5, 0.78),
        (46, 46, 52),
        (70, 70, 78),
        0.7,
    )
    _cylinder(
        p,
        f,
        (u0 + d0 - 0.4, v0 - 1.0, 0),
        (u0 + d0 - 0.4, v0 - 1.0, 0.6),
        0.4,
        TIMBER,
        cap=WATER,
        steps=12,
    )


def _proof_butt(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], high: float
) -> None:
    """An earth bank where guns are proved, running back along the range's end: a grassed slope
    behind, a face of heavy timbers towards the guns with a painted target on it pocked with shot
    holes, spilt earth at its foot and a red flag flying over it while guns are proved."""
    u0, u1 = u
    v0, v1 = v
    top = u1 - 1.4
    _extrude_v(
        p, f, (v0, v1), [(u0, 0.0), (top, high), (u1, high), (u1, 0.0)], REVETMENT, TURF, 0.7, 0.8
    )
    _face(p, f, [(u0, v0, 0.0), (top, v0, high), (u1, v0, high), (u1, v0, 0.0)], EARTH, 0.75)
    _line3(
        p,
        f,
        [(u0, v0 - 0.01, 0.0), (top, v0 - 0.01, high), (u1, v0 - 0.01, high)],
        0.3,
        shade(TURF, 0.95),
    )
    face = Face(f, u1, v0, False)
    depth = v1 - v0
    for z in np.arange(0.5, high, 0.5):
        _rod(p, face, (0, z), (depth, z), 0.05, shade(REVETMENT, 0.7))
    for s in np.arange(1.5, depth, 2.0):
        _rod(p, face, (s, 0), (s, high), 0.14, shade(REVETMENT, 0.82))
    tc, tz = depth / 2, high * 0.52
    for r, colour in (
        (1.1, (236, 232, 220)),
        (0.8, TARGET_RED),
        (0.55, (236, 232, 220)),
        (0.28, TARGET_RED),
    ):
        _flat_on(
            p,
            face,
            [
                (tc + r * math.cos(t), tz + r * math.sin(t))
                for t in np.linspace(0, 2 * math.pi, 17)[:-1]
            ],
            colour,
            0.02,
        )
    for ds, dz in ((-0.7, 0.5), (0.3, -0.2), (1.6, 0.9), (-1.9, -0.6), (0.9, 0.35), (2.6, -0.4)):
        x, y = face.at(tc + ds, tz + dz, 0.03)
        p.blob(x - 0.1 * M, y - 0.1 * M, x + 0.1 * M, y + 0.1 * M, (30, 26, 24))
    for k in range(4):
        x, y = f.at(u1 + 0.7, v0 + depth * (k + 0.5) / 4)
        p.blob(x - 1.1 * M, y - 0.45 * M, x + 1.1 * M, y + 0.45 * M, shade(EARTH, 1.05))
    pole = (top + 0.4, v1 - 0.8, high)
    _rod3(p, f, pole, _plus(pole, (0, 0, 1), 4.0), 0.1, (230, 228, 222))
    fl = _plus(pole, (0, 0, 1), 4.0)
    _flag(p, f, fl, 1.5, 0.95)


def _flag(p: Painter, f: Frame, top: Vec, long: float, high: float, colour: RGB = FLAG_RED) -> None:
    """A flag flying to the right from the top of its pole at `top`, a little ruffled."""
    way = _unit((1.0, 0.6, 0.0))
    points = [
        top,
        _plus(_plus(top, way, long * 0.5), (0, 0, 1), 0.08),
        _plus(top, way, long),
        _plus(_plus(top, way, long), (0, 0, 1), -high),
        _plus(_plus(top, way, long * 0.5), (0, 0, 1), -high + 0.08),
        _plus(top, (0, 0, 1), -high),
    ]
    _flat(p, f, points, colour, 0.7)
    _line3(
        p,
        f,
        [_plus(top, way, long * 0.5), _plus(_plus(top, way, long * 0.5), (0, 0, 1), -high)],
        0.06,
        shade(colour, 0.8),
    )


def _ars_walled_yard(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], gate: float
) -> None:
    """The gravel yard inside an arsenal's walls from `u` to `v`, the grass of the map growing in
    along their feet, and a short gravel way in from the road to the gate at `gate` along its
    front wall."""
    (u0, u1), (v0, v1) = u, v
    inside = [
        (u0 + 1.2, v0 + 1.2),
        (u1 - 1.2, v0 + 1.2),
        (u1 - 1.2, v1 - 1.2),
        (u0 + 1.2, v1 - 1.2),
    ]
    grounds.lay_ground(p, f, inside, "gravel", seed=21)
    way = [(gate - 3.0, v0 - 1.8), (gate + 3.0, v0 - 1.8), (gate + 3.2, v0 + 3.0)]
    grounds.lay_ground(p, f, [*way, (gate - 3.2, v0 + 3.0)], "gravel", fray=0.5, seed=22)


def _narrow_gauge(p: Painter, f: Frame, u0: float, u1: float, v: float) -> None:
    """A narrow-gauge shop railway along the ground from `u0` to `u1` at `v`, for the trolleys
    that wheel guns and barrels between the shops."""
    for u in np.arange(u0 + 0.3, u1, 0.8):
        _flat(
            p,
            f,
            [
                (u - 0.1, v - 0.75, 0.02),
                (u + 0.1, v - 0.75, 0.02),
                (u + 0.1, v + 0.75, 0.02),
                (u - 0.1, v + 0.75, 0.02),
            ],
            SLEEPER,
        )
    for dv in (-0.45, 0.45):
        _rod3(p, f, (u0, v + dv, 0.06), (u1, v + dv, 0.06), 0.08, RAIL)


def _ars_range(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], seed: int = 0
) -> None:
    """The trodden earth of a proving range from `u` to `v` before its butt."""
    (u0, u1), (v0, v1) = u, v
    grounds.lay_ground(p, f, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "earth", fray=0.6, seed=seed)


def gun_factory() -> Sprite:
    """A gun factory: a stone gun shop 22 by 12 m under a clerestory and blue slates, the crossed
    brass cannon of the arsenal over the great door in its gable; a smithy with a square stack
    smoking at its side; blued gun barrels on timber trestles, a pallet of brass shells and
    stacked ammunition boxes in the yard; and on the short range before it a field gun laid on
    the target of an earth proof butt, a red flag flying over the bank."""
    p = Painter(48, 44, (24, 28))
    cu, cv = 16.5, 11.5
    f = Frame(-(cu + cv) * M, -(cu - cv) * M / 2)
    yard = [(17.0, 0.9), (29.5, 0.9), (32.6, 4.0), (32.6, 17.4), (30.0, 18.6), (23.5, 18.6)]
    yard += [(23.5, 11.0), (1.2, 11.0), (1.2, 9.6), (16.5, 9.2)]
    grounds.lay_ground(p, f, yard, "gravel", seed=3)
    _ars_range(p, f, (4.0, 15.6), (0.8, 8.6), 4)
    _gun_shop(p, f, (1.0, 23.0), (10.0, 22.0), (5.5, 8.6, 10.6), 6, 9)
    _proof_butt(p, f, (0.3, 5.0), (0.6, 8.6), 3.2)
    _narrow_gauge(p, f, 23.0, 33.0, 16.0)
    _forge(p, f, (25.5, 32.0), (18.0, 23.0), 4.2)
    _barrel_rack(p, f, 24.0, 31.0, 8.0, 4, 0.3)
    _crates(p, f, 17.0, 6.6, (3, 2))
    _shells(p, f, 18.4, 3.0, 3, 5)
    _field_gun(p, f, _facing(12.5, 4.6, "-u"))
    return p.sprite()


WALL_HIGH = 2.8


def _wall_run(p: Painter, f: Frame, a: Vec, b: Vec, high: float = WALL_HIGH) -> None:
    """A stretch of the arsenal's stone wall 0.6 m thick from `a` to `b` on the ground, under a
    pale coping, with a pier every 6 m."""
    length = math.dist(a[:2], b[:2])
    w = _unit(_minus(b, a))
    e = (w[1], -w[0], 0.0)
    if _dot(e, _towards()) < 0:
        e = (-e[0], -e[1], 0.0)

    def at(t: float, o: float, z: float) -> Vec:
        return _plus(_plus(_plus(a, w, t), e, o), (0, 0, 1), z)

    _face(
        p,
        f,
        [at(0, 0.3, 0), at(length, 0.3, 0), at(length, 0.3, high), at(0, 0.3, high)],
        ARS_WALL,
        0.7,
    )
    _face(
        p,
        f,
        [at(0, 0.3, 0), at(length, 0.3, 0), at(length, 0.3, 0.5), at(0, 0.3, 0.5)],
        shade(ARS_WALL, 0.8),
    )
    _face(
        p,
        f,
        [at(0, -0.3, high), at(length, -0.3, high), at(length, 0.3, high), at(0, 0.3, high)],
        ARS_WALL,
    )
    if _dot(w, _towards()) > 0:
        _face(
            p,
            f,
            [
                at(length, -0.3, 0),
                at(length, 0.3, 0),
                at(length, 0.3, high),
                at(length, -0.3, high),
            ],
            ARS_WALL,
            0.7,
        )
    else:
        _face(
            p,
            f,
            [at(0, -0.3, 0), at(0, 0.3, 0), at(0, 0.3, high), at(0, -0.3, high)],
            ARS_WALL,
            0.7,
        )
    _face(
        p,
        f,
        [
            at(0, 0.38, high),
            at(length, 0.38, high),
            at(length, 0.38, high + 0.22),
            at(0, 0.38, high + 0.22),
        ],
        ARS_DRESSING,
        0.8,
    )
    _face(
        p,
        f,
        [
            at(0, -0.38, high + 0.22),
            at(length, -0.38, high + 0.22),
            at(length, 0.38, high + 0.22),
            at(0, 0.38, high + 0.22),
        ],
        shade(ARS_DRESSING, 1.04),
    )
    piers = max(1, round(length / 6))
    for k in range(piers + 1):
        t = length * k / piers

        def local(x: float, y: float, z: float, t: float = t) -> Vec:
            return at(t + x, y, z)

        _block(
            p,
            f,
            local,
            (-0.4, 0.4),
            (-0.45, 0.45),
            (0, high + 0.5),
            shade(ARS_WALL, 1.03),
            None,
            0.75,
        )
        _block(
            p,
            f,
            local,
            (-0.5, 0.5),
            (-0.55, 0.55),
            (high + 0.5, high + 0.75),
            ARS_DRESSING,
            ARS_DRESSING,
            0.75,
        )


def _gatehouse(
    p: Painter, f: Frame, c: float, v: float, grand: bool = False, lodge: float = 4.0
) -> None:
    """The arsenal's gatehouse astride its front wall at `c` along it: a stone arch block under a
    pediment with the arsenal clock in it, open olive gates in its dark passage, lodges either
    side and a cupola with a gilt ball and vane on its ridge; if `grand`, a clock tower rising
    over the arch with a cupola on top."""
    half, deep, high = 3.6, 6.0, 7.6
    rise = 2.3
    for side in (-1, 1):
        w0, w1 = (c - half - lodge, c - half) if side < 0 else (c + half, c + half + lodge)
        _extrude_u(
            p,
            f,
            (w0, w1),
            [(v - 0.3, 0.0), (v - 0.3, 4.6), (v + 2.0, 6.0), (v + 4.3, 4.6), (v + 4.3, 0.0)],
            ARS_WALL,
            ARS_ROOF,
            0.75,
            None,
        )
        wing = Face(f, w0, v - 0.3, True)
        mid = lodge / 2
        _pane(p, wing, 0, lodge, 0, 0.6, shade(ARS_WALL, 0.76))
        _ledge(p, wing, 0, lodge, 4.6, 0.2, 0.3, ARS_DRESSING)
        _flat_on(p, wing, _arched(mid - 0.7, mid + 0.7, 1.4, 3.2, 0.7), ARS_DRESSING)
        _flat_on(p, wing, _arched(mid - 0.5, mid + 0.5, 1.6, 3.2, 0.5), ARS_GLASS)
        _rod(p, wing, (mid, 1.6), (mid, 3.7), 0.06, OLIVE)
        if side > 0:
            end = Face(f, w1, v - 0.3, False)
            _pane(p, end, 0, 4.6, 0, 0.6, shade(ARS_WALL, 0.76))
            _flat_on(p, end, _arched(1.6, 2.8, 1.4, 3.2, 0.6), ARS_GLASS)
    body = [(c - half, 0.0), (c - half, high), (c, high + rise), (c + half, high), (c + half, 0.0)]
    _extrude_v(p, f, (v - 0.8, v + deep), body, ARS_WALL, ARS_ROOF, 0.75, None)
    front = Face(f, c - half, v - 0.8, True)
    w = 2 * half
    _pane(p, front, 0, w, 0, 0.7, shade(ARS_WALL, 0.76))
    for z in np.arange(0.7, 5.2, 0.75):
        _rod(p, front, (0, z), (w, z), 0.05, shade(ARS_WALL, 0.82))
    for s0 in (0.0, w - 0.7):
        _pane(p, front, s0, s0 + 0.7, 0.7, high, shade(ARS_DRESSING, 0.95))
    _ledge(p, front, -0.1, w + 0.1, high, 0.35, 0.4, ARS_DRESSING)
    _line3(
        p,
        f,
        [(c - half + s, v - 0.82, z) for s, z in ((0, high), (half, high + rise), (w, high))],
        0.35,
        ARS_DRESSING,
    )
    if grand:
        _crossed_guns(p, f, front, half, high + rise * 0.4, 1.5)
    else:
        _clock(p, front, half, high + rise * 0.42, 0.62)
    _flat_on(p, front, _arched(half - 2.2, half + 2.2, 0, 3.6, 2.2), ARS_DRESSING)
    arch = _arched(half - 1.8, half + 1.8, 0, 3.6, 1.8)
    _flat_on(p, front, arch, (36, 34, 34))
    with _seen_through(p, _on_face(front, arch)):
        _flat(
            p,
            f,
            [
                (c - 1.8, v + deep, 0),
                (c + 1.8, v + deep, 0),
                (c + 1.8, v + deep + 8, 0),
                (c - 1.8, v + deep + 8, 0),
            ],
            shade(GRAVEL, 0.9),
        )
        _flat(
            p,
            f,
            [
                (c - 1.8, v + deep, 0),
                (c + 1.8, v + deep, 0),
                (c + 1.8, v + deep, 5.4),
                (c - 1.8, v + deep, 5.4),
            ],
            (60, 58, 56),
        )
        for s0 in (-1.8, 1.8):
            leaf = [
                (c + s0, v - 0.6, 0),
                (c + s0, v + 1.2, 0),
                (c + s0, v + 1.2, 3.4),
                (c + s0, v - 0.6, 3.4),
            ]
            _face(p, f, leaf, OLIVE, 0.7)
    _ledge(p, front, half - 0.3, half + 0.3, 5.45, 0.25, 0.6, ARS_DRESSING)
    flank = Face(f, c + half, v - 0.8, False)
    _ledge(p, flank, 0, deep + 0.8, high, 0.35, 0.4, ARS_DRESSING)
    oculus = [
        (deep - 1.2 + 0.55 * math.cos(t), high - 1.3 + 0.55 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 15)[:-1]
    ]
    _flat_on(
        p,
        flank,
        [(s0 + (s0 - deep + 1.2) * 0.35, z0 + (z0 - high + 1.3) * 0.35) for s0, z0 in oculus],
        ARS_DRESSING,
    )
    _flat_on(p, flank, oculus, ARS_GLASS)
    top_z = high + rise
    if grand:
        tower = 3.4
        _block(
            p,
            f,
            _straight(0, 0),
            (c - tower / 2, c + tower / 2),
            (-(v + 2.6) - tower / 2, -(v + 2.6) + tower / 2),
            (high, top_z + 5.5),
            ARS_WALL,
            None,
            0.75,
        )
        for face in (
            Face(f, c - tower / 2, v + 2.6 - tower / 2, True),
            Face(f, c + tower / 2, v + 2.6 - tower / 2, False),
        ):
            _clock(p, face, tower / 2, top_z + 3.4, 1.05)
            _ledge(p, face, -0.05, tower + 0.05, top_z + 5.5, 0.25, 0.4, ARS_DRESSING)
            _flat_on(
                p,
                face,
                _arched(tower / 2 - 0.4, tower / 2 + 0.4, top_z + 0.6, top_z + 1.6, 0.4),
                ARS_GLASS,
            )
        top_z += 5.5
    _cupola(p, f, c, v + 2.6, top_z - (0.0 if grand else rise * 0.5), 1.0 if not grand else 1.25)
    if not grand:
        pole = (c + half + 3.0, v + 2.2, 6.0)
        _rod3(p, f, pole, _plus(pole, (0, 0, 1), 5.0), 0.1, (230, 228, 222))
        _flag(p, f, _plus(pole, (0, 0, 1), 5.0), 1.8, 1.1)


def _clock(p: Painter, face: Face, s: float, z: float, r: float) -> None:
    """A white clock face `r` round with a brass rim and black hands at ten to two."""
    for rr, colour, o in ((r * 1.18, BRASS, 0.03), (r, (244, 240, 228), 0.04)):
        ring = [
            (s + rr * math.cos(t), z + rr * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 19)[:-1]
        ]
        _flat_on(p, face, ring, colour, o)
    _rod(p, face, (s, z), (s - r * 0.55, z + r * 0.35), 0.09 * r, (24, 24, 28), 0.06)
    _rod(p, face, (s, z), (s + r * 0.4, z + r * 0.72), 0.07 * r, (24, 24, 28), 0.06)


def _cupola(p: Painter, f: Frame, u: float, v: float, z: float, size: float) -> None:
    """A cupola on a roof at (u, v), its foot `z` up: a square stone base, a round drum of
    arched openings with a brass bell in it, a lead dome, a gilt ball and a weather vane."""
    k = size
    _block(
        p,
        f,
        _straight(0, 0),
        (u - 0.95 * k, u + 0.95 * k),
        (-v - 0.95 * k, -v + 0.95 * k),
        (z, z + 1.1 * k),
        ARS_WALL,
        ARS_DRESSING,
        0.75,
    )
    base = z + 1.1 * k
    _cylinder(
        p, f, (u, v, base), (u, v, base + 1.4 * k), 0.75 * k, ARS_DRESSING, cap=ARS_ROOF, steps=16
    )
    for t in (math.radians(190), math.radians(250), math.radians(310)):
        cx, cy = u + 0.76 * k * math.cos(t), v + 0.76 * k * math.sin(t)
        _flat(
            p,
            f,
            [
                (cx, cy, base + 0.2 * k),
                (cx + 0.25 * k * math.sin(t), cy - 0.25 * k * math.cos(t), base + 0.2 * k),
                (cx + 0.25 * k * math.sin(t), cy - 0.25 * k * math.cos(t), base + 1.05 * k),
                (cx, cy, base + 1.15 * k),
            ],
            (40, 38, 40),
        )
    _turned3(
        p,
        f,
        (u, v, base + 0.35 * k),
        [(0.0, 0.2 * k), (0.4 * k, 0.12 * k), (0.5 * k, 0.05 * k)],
        BRASS,
    )
    _turned3(
        p,
        f,
        (u, v, base + 1.4 * k),
        [
            (0.0, 0.85 * k),
            (0.15 * k, 0.85 * k),
            (0.55 * k, 0.65 * k),
            (0.85 * k, 0.35 * k),
            (1.0 * k, 0.08 * k),
        ],
        ARS_ROOF,
    )
    _turned3(p, f, (u, v, base + 2.4 * k), [(0.0, 0.16 * k), (0.25 * k, 0.16 * k)], BRASS)
    vane = (u, v, base + 2.65 * k)
    _rod3(p, f, vane, _plus(vane, (0, 0, 1), 0.9 * k), 0.06, (40, 40, 44))
    _rod3(p, f, _plus(vane, (-0.4, -0.4, 0.75 * k)), _plus(vane, (0.4, 0.4, 0.75 * k)), 0.08, BRASS)


def _boring_shed(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], high: float
) -> None:
    """The boring mill: a shed open along its lit side on cast-iron columns under a lean-to roof,
    in its gloom a long gun barrel turning on the bed of a boring mill, driven by a belt from the
    line shaft overhead, the boring bar run into its muzzle from the tailstock."""
    u0, u1 = u
    v0, v1 = v
    back = high + 1.6
    _extrude_u(
        p,
        f,
        (u0, u1),
        [(v0, 0.0), (v0, high), (v1, back), (v1, 0.0)],
        ARS_WALL,
        ARS_ROOF,
        0.75,
        None,
    )
    front = Face(f, u0, v0, True)
    length = u1 - u0
    opening = [(0.4, 0.0), (length - 0.4, 0.0), (length - 0.4, high - 0.5), (0.4, high - 0.5)]
    window = _on_face(front, opening)
    p.polygon(window, (44, 42, 42))
    with _seen_through(p, window):
        _flat(p, f, [(u0, v0, 0), (u1, v0, 0), (u1, v1, 0), (u0, v1, 0)], (88, 84, 78))
        _face(
            p, f, [(u0, v1, 0), (u1, v1, 0), (u1, v1, back), (u0, v1, back)], shade(ARS_WALL, 0.55)
        )
        for k in range(3):
            s = length * (k + 0.5) / 3
            _flat(
                p,
                f,
                [
                    (u0 + s - 0.6, v1 - 0.01, 1.6),
                    (u0 + s + 0.6, v1 - 0.01, 1.6),
                    (u0 + s + 0.6, v1 - 0.01, 3.4),
                    (u0 + s - 0.6, v1 - 0.01, 3.4),
                ],
                (120, 132, 140),
            )
        bv = (v0 + v1) / 2 + 0.3
        _block(
            p,
            f,
            _straight(0, 0),
            (u0 + 0.8, u1 - 0.8),
            (-bv - 0.6, -bv + 0.6),
            (0, 0.8),
            (60, 62, 66),
            (78, 80, 86),
            0.7,
        )
        _block(
            p,
            f,
            _straight(0, 0),
            (u0 + 0.8, u0 + 2.2),
            (-bv - 0.8, -bv + 0.8),
            (0.8, 2.4),
            (70, 72, 78),
            (84, 86, 92),
            0.7,
        )
        _flat(p, f, _round((u0 + 2.25, bv, 1.6), (0, 1, 0), (0, 0, 1), 0.75, 16), (90, 92, 98), 0.6)
        _cylinder(
            p,
            f,
            (u0 + 2.3, bv, 1.5),
            (u1 - 4.2, bv, 1.5),
            0.42,
            GUN_BLUE,
            r1=0.3,
            cap=(30, 30, 34),
            steps=14,
            gloss=0.3,
        )
        _block(
            p,
            f,
            _straight(0, 0),
            (u1 - 3.0, u1 - 1.6),
            (-bv - 0.6, -bv + 0.6),
            (0.8, 2.0),
            (70, 72, 78),
            (84, 86, 92),
            0.7,
        )
        _rod3(p, f, (u1 - 3.0, bv, 1.5), (u1 - 4.2, bv, 1.5), 0.12, STEEL)
        _rod3(
            p,
            f,
            (u0 + 0.3, bv + 0.5, high - 0.3),
            (u1 - 0.3, bv + 0.5, high - 0.3),
            0.12,
            (50, 50, 54),
        )
        _rod3(p, f, (u0 + 1.5, bv + 0.5, high - 0.3), (u0 + 1.5, bv, 2.3), 0.08, (70, 56, 44))
        _rod3(p, f, (u0 + 1.9, bv + 0.5, high - 0.3), (u0 + 1.9, bv, 2.3), 0.08, (70, 56, 44))
    for k in range(4):
        s = 0.25 + (length - 0.5) * k / 3
        _cylinder(
            p,
            f,
            (u0 + s, v0 + 0.15, 0),
            (u0 + s, v0 + 0.15, high - 0.4),
            0.13,
            (64, 70, 60),
            steps=8,
        )
    _block(
        p,
        f,
        _straight(0, 0),
        (u0, u1),
        (-v0 - 0.05, -v0 + 0.3),
        (high - 0.55, high),
        (70, 74, 64),
        (80, 84, 74),
        0.7,
    )


def _gun_park(p: Painter, f: Frame, spots: list[tuple[float, float]], way: str) -> None:
    """Field guns lined up at each of `spots`, all pointing `way`, back to front."""
    for u, v in sorted(spots, key=lambda q: q[0] - q[1]):
        _field_gun(p, f, _facing(u, v, way))


def big_gun_factory() -> Sprite:
    """A walled arsenal 36 by 18 m: a stone wall with pale copings and piers round the whole
    site, entered by a gatehouse with the arsenal clock in its pediment, a cupola and a flag;
    inside a clerestoried gun shop 21 by 8 m with the crossed brass cannon over its door, a
    boring mill open on its side with a barrel turning in it, a smithy with a square stack, a
    gun park of three field guns, barrels on trestles, brass shells and ammunition boxes, and
    the proof butt with a gun laid on its target under the red flag."""
    p = Painter(62, 56, (31, 36))
    cu, cv = 17.0, 8.1
    f = Frame(-(cu + cv) * M, -(cu - cv) * M / 2)
    u0, u1, v0, v1 = 0.0, 36.0, 0.0, 18.4
    gate, lodge = 18.0, 3.4
    a0, a1, b0, b1 = u0 + 1.2, u1 - 1.2, v0 + 1.2, v1 - 1.2
    grounds.lay_ground(p, f, [(a0, b0), (a1, b0), (a1, b1), (a0, b1)], "gravel", seed=21)
    way = [(gate - 3.0, v0 - 0.3), (gate + 3.0, v0 - 0.3), (gate + 3.2, v0 + 3.0)]
    grounds.lay_ground(p, f, [*way, (gate - 3.2, v0 + 3.0)], "gravel", fray=0.5, seed=22)
    _ars_range(p, f, (4.0, 10.8), (1.4, 8.4), 5)
    _wall_run(p, f, (u0 + 0.3, v1 - 0.3, 0), (u1 - 0.3, v1 - 0.3, 0))
    _wall_run(p, f, (u0 + 0.3, v0 + 0.3, 0), (u0 + 0.3, v1 - 0.3, 0))
    _square_stack(p, f, 31.6, 15.8, 1.6, 13.0)
    _extrude_u(
        p,
        f,
        (25.0, 33.2),
        [(15.0, 0.0), (15.0, 4.0), (16.3, 5.3), (17.6, 4.0), (17.6, 0.0)],
        ARS_WALL,
        ARS_ROOF,
        0.75,
        None,
    )
    _gun_shop(p, f, (0.8, 22.0), (9.4, 17.6), (5.8, 8.6, 10.2), 6, 8)
    _narrow_gauge(p, f, 22.0, 35.2, 13.5)
    _boring_shed(p, f, (23.0, 33.2), (9.2, 12.6), 4.6)
    _barrel_rack(p, f, 12.0, 18.0, 6.8, 4, 0.3)
    _shells(p, f, 22.2, 5.0, 3, 5)
    _crates(p, f, 22.6, 7.4, (3, 2))
    _gun_park(p, f, [(29.4, 1.9 + 2.7 * j) for j in range(3)], "-u")
    _proof_butt(p, f, (0.8, 4.0), (1.2, 7.8), 3.4)
    _field_gun(p, f, _facing(9.0, 5.2, "-u"))
    _wall_run(p, f, (u1 - 0.3, v0 + 0.3, 0), (u1 - 0.3, v1 - 0.3, 0))
    _wall_run(p, f, (u0 + 0.3, v0 + 0.3, 0), (gate - 3.6 - lodge, v0 + 0.3, 0))
    _wall_run(p, f, (gate + 3.6 + lodge, v0 + 0.3, 0), (u1 - 0.3, v0 + 0.3, 0))
    _gatehouse(p, f, gate, v0 + 0.3, lodge=lodge)
    return p.sprite()


GANTRY: RGB = (92, 100, 84)


def _gantry(
    p: Painter, f: Frame, u: float, v: tuple[float, float], high: float, load: Callable[[], None]
) -> None:
    """A travelling gantry crane astride its runway at `u`: an A-frame leg of riveted girders on
    each rail from `v[0]` to `v[1]`, braced across, a box girder bridge on top carrying the crab,
    and `load` hanging from its ropes, drawn between the far leg and the near one."""
    v0, v1 = v
    for rail in (v1, v0):
        _rod3(p, f, (u - 12.0, rail, 0.08), (u + 12.0, rail, 0.08), 0.14, RAIL)

    def leg(rail: float) -> None:
        _block(
            p,
            f,
            _straight(0, 0),
            (u - 2.9, u + 2.9),
            (-rail - 0.45, -rail + 0.45),
            (0.1, 0.9),
            GANTRY,
            shade(GANTRY, 1.1),
            0.6,
        )
        for side in (-1, 1):
            _beam(
                p, f, (u + side * 2.3, rail, 0.9), (u + side * 0.55, rail, high), 0.45, 0.45, GANTRY
            )
        _beam(p, f, (u - 1.55, rail, high * 0.45), (u + 1.55, rail, high * 0.45), 0.3, 0.3, GANTRY)
        _beam(p, f, (u - 1.55, rail, high * 0.45), (u + 0.9, rail, high * 0.82), 0.18, 0.18, GANTRY)

    leg(v1)
    bridge = [(u - 0.7, u + 0.7), (-v1 - 0.7, -v0 + 0.7), (high, high + 1.3)]
    _block(p, f, _straight(0, 0), *bridge, GANTRY, shade(GANTRY, 1.12), 0.6)
    for t in np.linspace(0.08, 0.92, 9):
        vv = v0 - 0.7 + (v1 - v0 + 1.4) * t
        _rod3(
            p, f, (u - 0.71, vv, high + 0.1), (u - 0.71, vv, high + 1.2), 0.05, shade(GANTRY, 0.8)
        )
    crab = (v0 + v1) / 2
    _block(
        p,
        f,
        _straight(0, 0),
        (u - 1.2, u + 1.2),
        (-crab - 1.0, -crab + 1.0),
        (high + 1.3, high + 2.8),
        (166, 142, 66),
        (196, 170, 76),
        0.6,
    )
    _pane(p, Face(f, u - 1.2, crab - 1.0, True), 0.4, 1.4, high + 1.8, high + 2.5, (150, 176, 190))
    load()
    leg(v0)


def _hung_barrel(
    p: Painter, f: Frame, u: float, v: float, z: float, long: float, r: float, rope_top: float
) -> None:
    """A great gun barrel `long` metres long hanging level along the lit walls from a spreader
    beam on two slings, its rope running up to `rope_top`."""
    _rod3(p, f, (u, v, rope_top), (u, v, z + r + 1.6), 0.09, (40, 40, 44))
    _block(
        p,
        f,
        _straight(0, 0),
        (u - 2.6, u + 2.6),
        (-v - 0.2, -v + 0.2),
        (z + r + 1.3, z + r + 1.7),
        (60, 62, 66),
        (80, 82, 86),
        0.6,
    )
    for side in (-2.3, 2.3):
        _rod3(
            p, f, (u + side, v, z + r + 1.3), (u + side * 0.95, v, z + r * 0.6), 0.07, (40, 40, 44)
        )
    _cylinder(
        p,
        f,
        (u - long / 2, v, z),
        (u + long / 2 - 1.2, v, z),
        r,
        GUN_BLUE,
        r1=r * 0.66,
        cap=GUN_BLUE,
        steps=16,
        gloss=0.3,
    )
    _cylinder(
        p,
        f,
        (u + long / 2 - 1.2, v, z),
        (u + long / 2, v, z),
        r * 0.8,
        GUN_BLUE,
        cap=GUNMETAL,
        steps=16,
        gloss=0.3,
    )
    _flat(
        p, f, _round((u + long / 2 + 0.01, v, z), (0, 1, 0), (0, 0, 1), r * 0.4, 12), (16, 16, 20)
    )
    for t in (0.18, 0.36):
        _band_round(
            p,
            f,
            _straight(u - long / 2, v),
            long * t,
            z,
            r * (1 - 0.34 * t) + 0.03,
            shade(GUN_BLUE, 1.4),
        )


def _railway_gun(p: Painter, f: Frame, u: float, v: float, firing: bool) -> None:
    """A heavy railway gun on its proof mount, pointing back along the lit walls at the butt: a
    long olive girder carriage on two four-axle bogies, outriggers braced down to the ground, a
    loading platform with railings at its rear, and a blued barrel 15 m long raised in its cradle
    between recoil cylinders; a great flash and a rolling cloud of smoke at its muzzle if
    `firing`."""
    at = _facing(u, v, "-u")
    lift = math.radians(8)
    trunnion = (1.2, 3.9)

    def along(a: float, s: float = 0.0, up: float = 0.0) -> Vec:
        return at(a, s, trunnion[1] + (a - trunnion[0]) * math.tan(lift) + up)

    _rails(p, f, _straight(0, v), u - 15.0, u + 9.8)
    _block(
        p,
        f,
        _straight(0, 0),
        (u + 9.8, u + 10.4),
        (-v - 1.2, -v + 1.2),
        (0, 1.1),
        TIMBER,
        shade(TIMBER, 1.1),
        0.7,
    )
    for a in (-7.2, 6.8):
        _beam(p, f, at(a, -1.5, 1.4), at(a, -3.6, 0.15), 0.25, 0.25, OLIVE)
    for centre in (6.2, -6.0):
        for k in (-2.1, -0.7, 0.7, 2.1):
            _flat(
                p,
                f,
                _round(at(centre + k, -0.72, 0.45), _along(at), (0, 0, 1), 0.45, 12),
                (30, 30, 34),
            )
    for centre in (6.2, -6.0):
        _block(
            p, f, at, (centre - 2.8, centre + 2.8), (-0.9, 0.9), (0.3, 1.1), (54, 56, 50), None, 0.7
        )
        for k in (-2.1, -0.7, 0.7, 2.1):
            _wheel(p, f, at, centre + k, 0.8, 0.45, (60, 62, 56), 8)
        _block(
            p,
            f,
            at,
            (centre - 2.8, centre + 2.8),
            (0.95, 1.1),
            (0.78, 1.0),
            (54, 56, 50),
            None,
            0.7,
        )
        for k in (-2.1, -0.7, 0.7, 2.1):
            _block(
                p,
                f,
                at,
                (centre + k - 0.2, centre + k + 0.2),
                (0.95, 1.15),
                (0.3, 0.6),
                (54, 56, 50),
                None,
                0.7,
            )
    _block(p, f, at, (-9.0, 9.0), (-1.5, 1.5), (1.2, 2.9), OLIVE, shade(OLIVE, 1.08), 0.65)
    _block(p, f, at, (-3.4, 3.4), (-1.4, 1.4), (0.55, 1.2), shade(OLIVE, 0.92), None, 0.65)
    for a in np.arange(-8.4, 9.0, 1.2):
        _rod3(p, f, at(a, 1.51, 1.25), at(a, 1.51, 2.85), 0.06, shade(OLIVE, 0.82))
    _rod3(p, f, at(-9.0, 1.52, 2.6), at(9.0, 1.52, 2.6), 0.07, shade(OLIVE, 1.25))
    _block(p, f, at, (-9.0, -6.2), (-1.8, 1.8), (2.9, 3.05), (110, 100, 80), (128, 118, 96), 0.6)
    for a in (-8.9, -7.6, -6.3):
        _rod3(p, f, at(a, 1.75, 3.05), at(a, 1.75, 4.1), 0.06, (60, 60, 56))
    _rod3(p, f, at(-8.9, 1.75, 4.1), at(-6.3, 1.75, 4.1), 0.06, (60, 60, 56))
    _block(
        p, f, at, (-1.4, 3.2), (-1.2, 1.2), (2.9, 3.6), shade(OLIVE, 0.95), shade(OLIVE, 1.05), 0.65
    )
    for s in (-1.25, 1.25):
        _face(
            p,
            f,
            [at(-1.0, s, 2.9), at(2.8, s, 2.9), at(2.2, s, 4.8), at(-0.4, s, 4.8)],
            OLIVE,
            0.65,
        )
    _cylinder(p, f, along(-1.8, 0, -0.75), along(4.6, 0, -0.75), 0.2, shade(OLIVE, 0.9), steps=10)
    _cylinder(p, f, along(-5.8), along(-5.4), 0.62, GUNMETAL, steps=16)
    _cylinder(
        p, f, along(-5.4), along(8.0), 0.56, GUN_BLUE, r1=0.36, cap=GUN_BLUE, steps=18, gloss=0.3
    )
    _cylinder(p, f, along(8.0), along(9.6), 0.42, GUN_BLUE, cap=GUNMETAL, steps=18, gloss=0.3)
    _cylinder(p, f, along(-0.8, 0, 0.78), along(4.2, 0, 0.78), 0.2, shade(OLIVE, 0.9), steps=10)
    _block(p, f, at, (-0.2, 2.6), (-0.75, 0.75), (3.3, 4.6), OLIVE, shade(OLIVE, 1.1), 0.65)
    for s in (1.25,):
        _face(
            p,
            f,
            [at(-1.0, s, 2.9), at(2.8, s, 2.9), at(2.2, s, 4.8), at(-0.4, s, 4.8)],
            OLIVE,
            0.65,
        )
        _flat(
            p,
            f,
            _round(at(1.2, s + 0.02, 3.9), _along(at), (0, 0, 1), 0.38, 12),
            shade(OLIVE, 1.2),
            0.6,
        )
    for a in (-7.2, 6.8):
        _beam(p, f, at(a, 1.5, 1.4), at(a, 3.6, 0.15), 0.25, 0.25, OLIVE)
        _block(
            p, f, at, (a - 0.4, a + 0.4), (3.3, 3.9), (0.0, 0.2), TIMBER, shade(TIMBER, 1.1), 0.6
        )
    if firing:
        mx, my = f.at(*along(10.2))
        cloud = [
            (mx + (dx - r) * M, my + (dy - r) * M, mx + (dx + r) * M, my + (dy + r) * M)
            for dx, dy, r in (
                (-1.6, -0.2, 1.6),
                (-3.2, -1.4, 2.0),
                (-0.6, -2.4, 1.8),
                (0.9, -1.0, 1.3),
                (-2.2, -3.6, 1.7),
            )
        ]
        p.soft(cloud, (214, 210, 204), 0.88, 0.35)
        p.soft([(mx - 3.0 * M, my - 1.7 * M, mx + 0.8 * M, my + 1.3 * M)], GLOW, 0.95, 0.3)
        p.soft(
            [(mx - 1.8 * M, my - 0.9 * M, mx + 0.3 * M, my + 0.7 * M)], (255, 240, 190), 1.0, 0.15
        )


def _burst(p: Painter, f: Frame, at: Vec) -> None:
    """Earth and splinters thrown up where a shell strikes the face of the butt at `at`."""
    x, y = f.at(*at)
    p.soft(
        [
            (x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r) * M)
            for dx, dy, r in (
                (0.2, -0.3, 1.0),
                (0.9, -1.4, 0.9),
                (-0.4, -1.9, 0.8),
                (1.4, -0.4, 0.7),
            )
        ],
        shade(EARTH, 1.25),
        0.85,
        0.3,
    )
    for dx, dy in ((1.8, -1.0), (2.2, -2.2), (0.6, -2.8), (-1.0, -2.4), (2.6, 0.1)):
        p.blob(
            x + dx * M - 0.12 * M,
            y + dy * M - 0.12 * M,
            x + dx * M + 0.12 * M,
            y + dy * M + 0.12 * M,
            shade(EARTH, 0.7),
        )


def mega_gun_factory() -> Sprite:
    """A great arsenal: inside its stone walls a towering clerestoried gun shop 27 by 15 m and 19 m
    to its ridge with the crossed brass cannon over its door, a travelling gantry crane before it
    lifting a great blued barrel, a heavy railway gun on its proof mount firing into a tall earth
    butt in a burst of flame and smoke under the red flag, a boring mill and a smithy with two
    square stacks, brass shells and ammunition boxes, and a gatehouse with the arsenal clock on a
    tower over its arch."""
    p = Painter(66, 70, (33, 48))
    cu, cv = 22.5, 18.0
    f = Frame(-(cu + cv) * M, -(cu - cv) * M / 2)
    u0, u1, v0, v1 = 0.0, 45.0, 0.0, 36.0
    _ars_walled_yard(p, f, (u0, u1), (v0, v1), 37.6)
    _ars_range(p, f, (6.5, 30.0), (3.2, 10.0), 6)
    _wall_run(p, f, (u0 + 0.3, v1 - 0.3, 0), (u1 - 0.3, v1 - 0.3, 0))
    _wall_run(p, f, (u0 + 0.3, v0 + 0.3, 0), (u0 + 0.3, v1 - 0.3, 0))
    for su in (36.0, 40.5):
        _square_stack(p, f, su, 34.0, 1.7, 15.0)
    _extrude_u(
        p,
        f,
        (31.5, 43.5),
        [(29.5, 0.0), (29.5, 5.0), (32.2, 7.2), (35.0, 5.0), (35.0, 0.0)],
        ARS_WALL,
        ARS_ROOF,
        0.75,
        None,
    )
    _gun_shop(p, f, (2.0, 29.0), (20.5, 35.5), (9.0, 14.5, 18.6), 7, 11)
    _narrow_gauge(p, f, 29.0, 44.5, 28.0)
    _boring_shed(p, f, (31.0, 44.0), (20.0, 26.0), 5.0)
    _shells(p, f, 33.0, 15.0, 3, 6)
    _crates(p, f, 36.5, 16.0, (3, 2, 1))
    _barrel_rack(p, f, 32.5, 41.5, 10.0, 4, 0.34)
    _gantry(
        p,
        f,
        14.0,
        (13.6, 19.4),
        12.5,
        lambda: _hung_barrel(p, f, 14.0, 16.5, 6.2, 14.0, 0.62, 12.5),
    )
    _proof_butt(p, f, (0.9, 7.2), (1.4, 13.2), 5.0)
    _railway_gun(p, f, 22.0, 6.6, True)
    _burst(p, f, (7.4, 7.2, 2.6))
    _wall_run(p, f, (u1 - 0.3, v0 + 0.3, 0), (u1 - 0.3, v1 - 0.3, 0))
    _wall_run(p, f, (u0 + 0.3, v0 + 0.3, 0), (30.2, v0 + 0.3, 0))
    _gatehouse(p, f, 37.6, v0 + 0.3, grand=True, lodge=3.2)
    return p.sprite()
