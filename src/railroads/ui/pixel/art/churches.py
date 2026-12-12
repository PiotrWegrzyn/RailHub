"""The four churches of a town's ladder, built like models on a layout and measured in metres by
the house (parts.METRE): `u` along the lit walls, `v` back along the shaded ones.

The parish church is an English village church of the 1850s: a nave and a lower chancel of grey
rubble stone dressed in pale ashlar under steep roofs of old red tiles, a west tower with diagonal
buttresses, a black clock dial and louvred belfry lights under a stone broach spire with lucarnes
and a gilt cross, a gabled south porch, two-light windows and a traceried east window; round it a
churchyard of leaning headstones, a chest tomb and an old dark yew, a gravel path in through an
oak lychgate, the vicar at the porch and the village coming to church.

The basilica is a Lombard Romanesque town basilica: a tall nave lit by round-arched clerestory
windows over lower aisles, walls of cream stone banded in rose-red brick, a front stepping down over
its aisles with blind arcades and a dwarf gallery climbing its gable, a wheel window over a porch on
columns standing on marble lions up a flight of steps, a round apse, an octagonal lantern over the
crossing and a striped free-standing campanile with a brick cone, under roofs of terracotta
pantiles; cypresses and a flagstone forecourt.

The cathedral is High Gothic in pale weathered stone: two tall west towers with openwork belfries
and spires ringed by pinnacles, three deep pointed portals under gablets, a great rose window and
a gallery of kings between them, a long nave of tall traceried windows under a lead roof held up
by flying buttresses with pinnacles, transepts with a rose in their gable and a lead flèche over
the crossing: the tallest thing in town.

St Peter's is the Baroque basilica of Rome, pressed into one sixth of a cell: a giant order of
columns on a travertine front under a balustrade of statues, a long nave behind it, and over the
crossing the great ribbed lead dome on its drum of paired columns with a lantern and a gilt ball
and cross; before it Bernini's piazza embraced by two curved colonnades, with the obelisk and two
fountains."""

import math
import random
from collections.abc import Callable
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _cylinder,
    _dot,
    _face,
    _minus,
    _normal,
    _rod3,
    _seen_through,
    _tone,
    _towards,
)
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _caps,
    _hall,
    _lancet_head,
    _ledge,
    _outward,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar, _on_wall
from railroads.ui.pixel.art.town_services import _ts_person

M = METRE

type Ground = tuple[float, float, float, float]
type Vec = tuple[float, float, float]

CH_GILT: RGB = (232, 190, 82)
CH_IRON: RGB = (40, 40, 44)
CH_OAK: RGB = (104, 70, 44)
CH_GLOOM: RGB = (34, 30, 32)
CH_GLASS: RGB = (58, 66, 82)
CH_JEWELS: tuple[RGB, ...] = ((168, 40, 46), (44, 70, 150), (214, 168, 58), (52, 112, 76))
CH_BLACK: RGB = (38, 36, 40)
CH_SKY: RGB = (150, 170, 190)


def _forecourt(
    p: Painter, a: Point, b: Point, span: tuple[float, float], height: float, reach: float
) -> None:
    """Flagstones laid on the ground before a door in the wall under the edge from `a` to `b`,
    from `span[0]` to `span[1]` of the way along it and widening as they spread `reach` out over
    the ground, ending at a stone kerb."""
    near, far = _on_wall(a, b, span[0], height), _on_wall(a, b, span[1], height)
    spread = (far[0] - near[0]) * 0.25, (far[1] - near[1]) * 0.25
    dx, dy = _outward(a, b, reach)
    out = [
        (far[0] + spread[0] + dx, far[1] + spread[1] + dy),
        (near[0] - spread[0] + dx, near[1] - spread[1] + dy),
    ]
    grounds.lay(p, [near, far, *out], "flagstones", kerb=True)


def _ribs(
    p: Painter,
    x: float,
    y: float,
    profile: list[tuple[float, float]],
    angles: tuple[float, ...],
    colour: RGB,
) -> None:
    """Ribs up the front of a dome drawn with _turned at (x, y) with `profile`, at each of
    `angles` round it, a quarter turn being straight to the front."""
    for a in angles:
        p.line([(x + w * math.cos(a), y - h + w / 2 * math.sin(a)) for h, w in profile], colour)


# Shared pieces ------------------------------------------------------------------------------
@dataclass(frozen=True)
class _Squeezed(Frame):
    """A frame laying its ground out `squeeze` times as long both ways about its corner, heights
    kept: a great church planned on its full plot stands on the two sixths of a cell, its walls,
    bays and spans narrower and shorter and as tall as they were, its doors and people as big."""

    squeeze: float = 1.0

    def at(self, u: float, v: float, z: float = 0) -> Point:
        return super().at(u * self.squeeze, v * self.squeeze, z)


def _ch_frame(u: float, v: float, squeeze: float = 1.0) -> Frame:
    """The frame whose ground point (u, v) falls on the sprite's anchor, its ground laid out
    `squeeze` times as long (_Squeezed)."""
    return _Squeezed(-(u + v) * M * squeeze, -(u - v) * M / 2 * squeeze, 0.0, squeeze)


def _ch_about(f: Frame, centre: tuple[float, float], squeeze: float) -> Frame:
    """A frame laying its ground out `squeeze` times as long about the point `centre`, which it
    puts where `f` does: a part of a church less squeezed than the rest round its own middle."""
    u, v = centre
    x, y = f.at(u, v)
    return _Squeezed(x - (u + v) * M * squeeze, y - (u - v) * M / 2 * squeeze, 0.0, squeeze)


def _ch_centre(points: list[Vec]) -> Vec:
    """The middle of `points`."""
    n = len(points)
    return (
        sum(q[0] for q in points) / n,
        sum(q[1] for q in points) / n,
        sum(q[2] for q in points) / n,
    )


def _ch_solid(
    p: Painter,
    f: Frame,
    faces: list[list[Vec]],
    colour: RGB,
    edge: float | None = None,
    k: float = 1.0,
) -> None:
    """A convex solid bounded by `faces` (corners in metres): the faces turned to the viewer,
    each toned by the way it faces under the light from the top left."""
    centre = _ch_centre([q for face in faces for q in face])
    for face in faces:
        n = _normal(face)
        if _dot(n, _minus(_ch_centre(face), centre)) < 0:
            n = (-n[0], -n[1], -n[2])
        if _dot(n, _towards()) <= 1e-9:
            continue
        tone = shade(colour, _tone(n) * k)
        p.polygon([f.at(*q) for q in face], tone, None if edge is None else shade(tone, edge))


def _ch_box(
    p: Painter,
    f: Frame,
    ground: Ground,
    z0: float,
    z1: float,
    colour: RGB,
    edge: float | None = None,
) -> None:
    """A box on `ground` from `z0` up to `z1`, toned face by face."""
    u0, u1, v0, v1 = ground
    c = [(u, v, z) for z in (z0, z1) for v in (v0, v1) for u in (u0, u1)]
    quads = ((4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5), (0, 1, 3, 2))
    _ch_solid(p, f, [[c[i] for i in q] for q in quads], colour, edge)


def _ch_pyramid(
    p: Painter,
    f: Frame,
    base: list[Vec],
    apex: Vec,
    colour: RGB,
    edge: float | None = None,
) -> None:
    """A pyramid from the polygon `base` up to `apex`."""
    faces = [[a, b, apex] for a, b in zip(base, base[1:] + base[:1], strict=True)]
    _ch_solid(p, f, [*faces, list(reversed(base))], colour, edge)


def _ch_plane_tone(slope: Slope) -> float:
    """How bright a plane of roof shows under the light from the top left."""
    a = (slope.along[0], slope.along[1], 0.0)
    b = (slope.inward[0], slope.inward[1], slope.pitch)
    n = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    if n[2] < 0:
        n = (-n[0], -n[1], -n[2])
    return _tone(n)


def _ch_plane(
    p: Painter, f: Frame, slope: Slope, colour: RGB, cover: str, rng: random.Random
) -> None:
    """A plane of roof toned by the way it faces, with its covering."""
    _roof_plane(p, f, slope, shade(colour, _ch_plane_tone(slope)), cover, rng)


def _ch_roof_u(
    p: Painter,
    f: Frame,
    ground: Ground,
    ze: float,
    rise: float,
    colour: RGB,
    cover: str,
    rng: random.Random,
    eave: float = 0.3,
) -> Slope:
    """A pitched roof whose ridge runs along the lit wall of a block on `ground` with walls `ze`
    high, its ridge `rise` over them: the back plane, the front plane with its covering and
    capping along the ridge. Returns the front plane."""
    u0, u1, v0, v1 = ground
    half = (v1 - v0) / 2
    k = rise / half
    zl = ze - eave * k
    run, deep = u1 - u0, half + eave
    top = ((0.0, deep), (run, deep))
    back = Slope((u1, v1 + eave, zl), (-1, 0), (0, -1), k, run, top)
    front = Slope((u0, v0 - eave, zl), (1, 0), (0, 1), k, run, top)
    _ch_plane(p, f, back, colour, cover, rng)
    _ch_plane(p, f, front, colour, cover, rng)
    _caps(p, f, front, shade(colour, 0.95))
    _bar(p, f.at(u0, v0 - eave, zl), f.at(u1, v0 - eave, zl), 0.1 * M, shade(colour, 0.55))
    return front


def _ch_roof_v(
    p: Painter,
    f: Frame,
    ground: Ground,
    ze: float,
    rise: float,
    colour: RGB,
    cover: str,
    rng: random.Random,
    eave: float = 0.3,
) -> Slope:
    """A pitched roof whose ridge runs back from the lit wall of a block on `ground`, so that wall
    ends in a gable: the left plane where it shows, the right plane with its covering and capping
    along the ridge. Returns the right plane."""
    u0, u1, v0, v1 = ground
    half = (u1 - u0) / 2
    k = rise / half
    zl = ze - eave * k
    run, deep = v1 - v0, half + eave
    top = ((0.0, deep), (run, deep))
    left = Slope((u0 - eave, v1, zl), (0, -1), (1, 0), k, run, top)
    right = Slope((u1 + eave, v0, zl), (0, 1), (-1, 0), k, run, top)
    if k < 1:
        _ch_plane(p, f, left, colour, cover, rng)
        _caps(p, f, left, shade(colour, 1.05))
    _ch_plane(p, f, right, colour, cover, rng)
    _caps(p, f, right, shade(colour, 0.9))
    _bar(p, f.at(u1 + eave, v0, zl), f.at(u1 + eave, v1, zl), 0.1 * M, shade(colour, 0.5))
    return right


def _ch_lean_to(
    p: Painter,
    f: Frame,
    ground: Ground,
    low: float,
    high: float,
    colour: RGB,
    cover: str,
    rng: random.Random,
    rising: int,
    eave: float = 0.3,
) -> None:
    """A roof of one plane over a block on `ground` running back along v, from its outer wall
    `low` up to `high` against the wall beside it: rising towards +u if `rising` is 1, towards
    -u if -1."""
    u0, u1, v0, v1 = ground
    k = (high - low) / (u1 - u0)
    zl = low - eave * k
    run, deep = v1 - v0, u1 - u0 + eave
    top = ((0.0, deep), (run, deep))
    if rising > 0:
        plane = Slope((u0 - eave, v1, zl), (0, -1), (1, 0), k, run, top)
    else:
        plane = Slope((u1 + eave, v0, zl), (0, 1), (-1, 0), k, run, top)
        _bar(p, f.at(u1 + eave, v0, zl), f.at(u1 + eave, v1, zl), 0.1 * M, shade(colour, 0.5))
    _ch_plane(p, f, plane, colour, cover, rng)


def _ch_gable(
    p: Painter, face: Face, s0: float, s1: float, z: float, apex: float, colour: RGB, k: float = 1
) -> None:
    """The triangle of a gable on a wall from `s0` to `s1` along it, from `z` up to `apex`."""
    p.polygon([face.at(s0, z), face.at(s1, z), face.at((s0 + s1) / 2, apex)], face.tone(colour, k))


def _ch_coping(
    p: Painter, face: Face, s0: float, s1: float, z: float, apex: float, colour: RGB
) -> None:
    """Stone coping along the two raking edges of a gable, standing a little over its roof."""
    mid = (s0 + s1) / 2
    for a in (s0, s1):
        _bar(
            p,
            face.at(a - (0.12 if a == s0 else -0.12), z - 0.1, 0.05),
            face.at(mid, apex + 0.3, 0.05),
            0.32 * M,
            face.tone(colour, 1.1),
        )
    for a, d in ((s0, -0.25), (s1, 0.25)):
        _pane(p, face, a + min(d, 0), a + max(d, 0), z - 0.35, z + 0.05, colour, 0.06, 1.12)


def _ch_cross(p: Painter, f: Frame, u: float, v: float, z: float, tall: float, colour: RGB) -> None:
    """A cross `tall` metres high standing at (u, v, z), its arms across the view."""
    wide = tall * 0.11
    _rod3(p, f, (u, v, z), (u, v, z + tall), wide, colour)
    arm = tall * 0.22
    zc = z + tall * 0.64
    _rod3(p, f, (u - arm, v - arm, zc), (u + arm, v + arm, zc), wide, colour)
    x, y = f.at(u, v, z + tall)
    _bar(
        p,
        (x - 0.02 * M, y),
        (x - 0.02 * M, y + tall * 0.55 * M),
        wide * 0.4 * M,
        shade(colour, 1.2),
    )


def _ch_ball_cross(
    p: Painter, f: Frame, u: float, v: float, z: float, tall: float, colour: RGB = CH_GILT
) -> None:
    """A gilt ball on a short rod with a gilt cross over it, `tall` metres in all."""
    r = tall * 0.12
    _rod3(p, f, (u, v, z), (u, v, z + tall * 0.2), r * 0.5, shade(colour, 0.8))
    x, y = f.at(u, v, z + tall * 0.2 + r)
    p.ellipse(x - r * M, y - r * M, x + r * M, y + r * M, colour)
    p.blob(x - r * 0.6 * M, y - r * 0.7 * M, x - r * 0.05 * M, y - r * 0.15 * M, shade(colour, 1.2))
    _ch_cross(p, f, u, v, z + tall * 0.2 + 2 * r, tall * 0.8 - 2 * r, colour)


def _ch_texture(
    p: Painter,
    wall: Wall,
    z0: float,
    z1: float,
    stone: RGB,
    rng: random.Random,
    course: float = 0.5,
    long: tuple[float, float] = (0.7, 1.3),
    share: float = 0.4,
    spread: float = 0.07,
) -> None:
    """Dressed stone in courses `course` high over a wall from `z0` up to `z1`: some blocks a
    shade lighter or darker than the rest, as weather leaves them, and a fine joint under each
    course."""
    z = z0
    while z < z1 - 0.08:
        top = min(z + course, z1)
        lo, hi = wall.extent(top)
        s = lo - rng.uniform(0, long[1])
        while s < hi:
            step = rng.uniform(*long)
            a, b = max(s, lo), min(s + step, hi)
            if b - a > 0.12 and rng.random() < share:
                k = 1 + rng.uniform(-spread, spread)
                _pane(p, wall.face, a + 0.03, b - 0.03, z + 0.03, top - 0.03, stone, k=k)
            s += step
        if hi - lo > 0.2 and top < z1:
            _rod(p, wall.face, (lo, top), (hi, top), 0.03, shade(stone, 0.86))
        z = top


def _ch_grime(p: Painter, face: Face, long: float, high: float, k: float = 0.16) -> None:
    """Weathering on a wall: a damp darker band along its foot and a faint darkening under its
    eaves."""
    _shadow(p, face, 0, long, 0, 0.7, k)
    _shadow(p, face, 0, long, 0, 0.25, k * 0.8)
    _shadow(p, face, 0, long, high - 0.5, high, k * 0.6)


def _ch_arch(
    face: Face, s0: float, s1: float, z0: float, spring: float, apex: float, o: float = 0.0
) -> list[Point]:
    """The outline of a pointed arch on a wall from the foot of its jamb at `s0` round its point to
    the foot of its jamb at `s1`, `o` out of the wall."""
    head = _lancet_head(s0, s1, spring, apex)
    return [face.at(s0, z0, o), *[face.at(s, z, o) for s, z in head], face.at(s1, z0, o)]


def _ch_round(
    face: Face, s0: float, s1: float, z0: float, spring: float, o: float = 0.0, steps: int = 12
) -> list[Point]:
    """The outline of a round arch on a wall from `s0` to `s1`, its jambs from `z0` up to
    `spring`."""
    h = (s1 - s0) / 2
    head = [
        face.at(s0 + h - h * math.cos(t), spring + h * math.sin(t), o)
        for t in np.linspace(0, math.pi, steps + 1)
    ]
    return [face.at(s0, z0, o), *head, face.at(s1, z0, o)]


def _ch_glass(
    p: Painter,
    face: Face,
    outline: list[Point],
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    rng: random.Random,
    jewels: float = 0.25,
) -> None:
    """Leaded glass inside `outline`, which spans `s0` to `s1` and `z0` to `z1` on a wall: dark
    from outside, with flecks of coloured glass and the sky caught in its upper panes."""
    p.polygon(outline, face.tone(CH_GLASS))
    w, h = s1 - s0, z1 - z0
    for _ in range(int(w * h * 6 * jewels) + 1):
        s, z = rng.uniform(s0 + 0.08, s1 - 0.16), rng.uniform(z0 + 0.1, z1 - 0.35)
        _pane(p, face, s, s + 0.1, z, z + 0.14, rng.choice(CH_JEWELS), k=0.75)
    sky = [face.at(s0 + 0.05, z1 - h * 0.05), face.at(s0 + w * 0.6, z1 - h * 0.05)]
    sky.append(face.at(s0 + 0.05, z1 - h * 0.45))
    p.glaze(sky, face.tone(CH_SKY), 0.35)


def _ch_lancet(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    z0: float,
    spring: float,
    apex: float,
    stone: RGB,
    rng: random.Random,
    lights: int = 1,
    hood: bool = True,
) -> None:
    """A pointed window `wide` across centred `s` along a wall, its sill `z0` up, its jambs rising
    to `spring` and its point at `apex`: a pale stone surround and hood mould, the reveal, leaded
    glass, and with `lights` over one stone mullions and tracery in its head."""
    h = wide / 2
    s0, s1 = s - h, s + h
    p.polygon(
        _ch_arch(face, s0 - 0.14, s1 + 0.14, z0 - 0.05, spring, apex + 0.16), face.tone(stone, 1.08)
    )
    p.polygon(_ch_arch(face, s0, s1, z0, spring, apex), face.tone(stone, 0.52))
    g0, g1 = (s0 + 0.09, s1) if face.lit else (s0, s1 - 0.09)
    glass = _ch_arch(face, g0, g1, z0 + 0.03, spring, apex - 0.08)
    _ch_glass(p, face, glass, g0, g1, z0, apex - 0.1, rng)
    mull = face.tone(stone, 1.04)
    if lights > 1:
        step = (g1 - g0) / lights
        for k in range(1, lights):
            m = g0 + step * k
            _rod(p, face, (m, z0), (m, spring + (apex - spring) * 0.15), 0.08, stone)
        for k in range(lights):
            a, b = g0 + step * k, g0 + step * (k + 1)
            head = _lancet_head(a, b, spring, spring + (apex - spring) * 0.55)
            for (sa, za), (sb, zb) in pairwise(head):
                _bar(p, face.at(sa, za), face.at(sb, zb), 0.07 * M, mull)
        r = (g1 - g0) * 0.2
        zc = spring + (apex - spring) * 0.68
        ring = [
            face.at(s + r * math.cos(t), zc + r * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 13)
        ]
        for a, b in pairwise(ring):
            _bar(p, a, b, 0.06 * M, mull)
    if hood:
        head = _lancet_head(s0 - 0.24, s1 + 0.24, spring, apex + 0.28)
        for (sa, za), (sb, zb) in pairwise(head):
            _bar(p, face.at(sa, za, 0.06), face.at(sb, zb, 0.06), 0.09 * M, face.tone(stone, 1.15))
        for a in (s0 - 0.24, s1 + 0.24):
            _pane(p, face, a - 0.08, a + 0.08, spring - 0.22, spring, stone, 0.06, 1.12)
    _ledge(p, face, s0 - 0.16, s1 + 0.16, z0 - 0.02, 0.12, 0.12, stone)
    _shadow(p, face, g0, g1, z0, z0 + 0.25, 0.18)


def _ch_mix(a: RGB, b: RGB, t: float) -> RGB:
    """`a` turned `t` of the way to `b`."""
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )


class _ChPanel:
    """A wall in metres standing on the ground from (u, v) `a` to `b`, which may run any way, its
    outside to the right of that line: `s` along it, `z` up and `o` out of it, like homes.Face."""

    def __init__(self, f: Frame, a: tuple[float, float], b: tuple[float, float]) -> None:
        self.frame = f
        self.a = a
        self.long = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        self.d = ((b[0] - a[0]) / self.long, (b[1] - a[1]) / self.long)
        self.n = (self.d[1], -self.d[0])
        self.k = _tone((self.n[0], self.n[1], 0.0))
        self.lit = self.n[1] < -abs(self.n[0]) * 0.4
        self.seen = _dot((self.n[0], self.n[1], 0.0), _towards()) > 1e-6

    def p3(self, s: float, z: float, o: float = 0.0) -> Vec:
        return (
            self.a[0] + self.d[0] * s + self.n[0] * o,
            self.a[1] + self.d[1] * s + self.n[1] * o,
            z,
        )

    def at(self, s: float, z: float, o: float = 0.0) -> Point:
        return self.frame.at(*self.p3(s, z, o))

    def tone(self, colour: RGB, k: float = 1.0) -> RGB:
        return shade(colour, self.k * k)


def _ch_weathered(
    p: Painter,
    f: Frame,
    slope: Slope,
    colour: RGB,
    rng: random.Random,
    count: int,
    size: float = 0.4,
) -> None:
    """Soft patches of `colour`, such as lichen or the streaks of rain, scattered over a plane of
    roof, kept clear of its edges."""
    deep = min(b for _, b in slope.top)
    blobs = []
    for _ in range(count):
        a, b = rng.uniform(0.5, slope.length - 0.5), rng.uniform(0.2, deep - 0.4)
        x, y = f.spot(slope.spot(a, b))
        r = rng.uniform(0.4, 1.0) * size * M
        blobs.append((x - r, y - r * 0.6, x + r, y + r * 0.6))
    p.soft(blobs, colour, 0.3, 0.1 * M)


def _ch_round_window(
    p: Painter,
    face: Face | _ChPanel,
    s: float,
    wide: float,
    z0: float,
    spring: float,
    stone: RGB,
    rng: random.Random,
    trim: RGB | None = None,
) -> None:
    """A round-headed window `wide` across centred `s` along a wall, deeply splayed into it: an
    arch of voussoirs in `trim` round it, the splay and leaded glass."""
    h = wide / 2
    band = trim or shade(stone, 1.08)
    p.polygon(_ch_round(face, s - h - 0.3, s + h + 0.3, z0 - 0.04, spring), face.tone(band))
    for t in np.linspace(0.12, math.pi - 0.12, 7):
        _rod(
            p,
            face,
            (s + (h + 0.04) * math.cos(t), spring + (h + 0.04) * math.sin(t)),
            (s + (h + 0.3) * math.cos(t), spring + (h + 0.3) * math.sin(t)),
            0.03,
            shade(band, 0.72),
        )
    p.polygon(_ch_round(face, s - h, s + h, z0, spring), face.tone(stone, 0.6))
    g0, g1 = s - h * 0.55, s + h * 0.55
    glass = _ch_round(face, g0, g1, z0 + 0.12, spring + 0.05)
    _ch_glass(p, face, glass, g0, g1, z0 + 0.12, spring + (g1 - g0) / 2, rng, 0.3)
    _ledge(p, face, s - h - 0.1, s + h + 0.1, z0, 0.1, 0.12, band)


def _ch_rose(
    p: Painter,
    face: Face | _ChPanel,
    s: float,
    z: float,
    r: float,
    stone: RGB,
    rng: random.Random,
    spokes: int = 12,
    tracery: RGB | None = None,
) -> None:
    """A wheel window `r` round centred (s, z) on a wall: moulded rings round it, coloured glass
    and `spokes` colonnettes running out from a stone hub to little arches round its rim."""
    tr = tracery or shade(stone, 1.12)

    def ring(radius: float, o: float = 0.04) -> list[Point]:
        return [
            face.at(s + radius * math.cos(t), z + radius * math.sin(t), o)
            for t in np.linspace(0, 2 * math.pi, 37)
        ]

    p.polygon(ring(r * 1.22), face.tone(stone, 1.1))
    p.polygon(ring(r * 1.12), face.tone(stone, 0.8))
    p.polygon(ring(r * 1.04), face.tone(tr))
    p.polygon(ring(r * 0.96), face.tone(CH_GLASS, 0.9))
    for k in range(spokes):
        t0 = 2 * math.pi * k / spokes
        t1 = 2 * math.pi * (k + 1) / spokes
        jewel = CH_JEWELS[k % len(CH_JEWELS)]
        for rr, kk in ((0.62, 0.6), (0.86, 0.5)):
            tm = (t0 + t1) / 2
            x, y = face.at(s + r * rr * math.cos(tm), z + r * rr * math.sin(tm), 0.05)
            q = r * 0.09 * M
            p.blob(
                x - q,
                y - q,
                x + q,
                y + q,
                face.tone(_ch_mix(jewel, CH_GLASS, 0.3), kk + rng.uniform(0, 0.25)),
            )
        _rod(
            p,
            face,
            (s + r * 0.26 * math.cos(t0), z + r * 0.26 * math.sin(t0)),
            (s + r * 0.94 * math.cos(t0), z + r * 0.94 * math.sin(t0)),
            r * 0.05,
            tr,
            0.06,
        )
        arc = [
            (
                s + r * (0.94 - 0.16 * math.sin(math.pi * q)) * math.cos(t0 + (t1 - t0) * q),
                z + r * (0.94 - 0.16 * math.sin(math.pi * q)) * math.sin(t0 + (t1 - t0) * q),
            )
            for q in np.linspace(0, 1, 6)
        ]
        for a, b in pairwise(arc):
            _rod(p, face, a, b, r * 0.035, tr, 0.06)
    p.polygon(ring(r * 0.28, 0.07), face.tone(tr))
    p.polygon(ring(r * 0.14, 0.08), face.tone(stone, 0.85))
    sky = [face.at(s - r * 0.9, z + r * 0.1, 0.05), face.at(s - r * 0.1, z + r * 0.9, 0.05)]
    sky.append(face.at(s - r * 0.6, z + r * 0.6, 0.05))
    p.glaze(sky, face.tone(CH_SKY), 0.25)


def _ch_corbels(
    p: Painter,
    face: Face | _ChPanel,
    points: list[tuple[float, float]],
    step: float,
    colour: RGB,
) -> None:
    """A Lombard band: a row of little blind arches `step` wide hanging from a cornice along the
    line through `points` (s, z) on a wall."""
    for (s0, z0), (s1, z1) in pairwise(points):
        long = abs(s1 - s0)
        count = max(1, round(long / step))
        for k in range(count):
            a = s0 + (s1 - s0) * k / count
            b = s0 + (s1 - s0) * (k + 1) / count
            za = z0 + (z1 - z0) * k / count
            zb = z0 + (z1 - z0) * (k + 1) / count
            mid, half = (a + b) / 2, abs(b - a) / 2
            top = (za + zb) / 2 - 0.12
            arc = [
                (mid + half * math.cos(t), top - half * 0.9 + half * 0.9 * math.sin(t))
                for t in np.linspace(0, math.pi, 7)
            ]
            for q0, q1 in pairwise(arc):
                _rod(p, face, q0, q1, 0.06, shade(colour, 0.66), 0.03)
            _pane(
                p, face, a - 0.04, a + 0.04, top - half * 1.4, top - half * 0.9, colour, 0.04, 0.8
            )
        _rod(p, face, (s0, z0 - 0.06), (s1, z1 - 0.06), 0.12, shade(colour, 1.08), 0.06)


def _ch_buttress(
    p: Painter,
    f: Frame,
    foot: tuple[float, float],
    out_dir: tuple[float, float],
    wide: float,
    out: float,
    top: float,
    stone: RGB,
    stages: int = 2,
    z0: float = 0.0,
) -> None:
    """A buttress standing out of a wall at `foot` (u, v) along `out_dir`, `wide` across and
    `out` deep at its foot, climbing to `top` in `stages` that each step back under a sloping
    weathering of stone."""
    du, dv = out_dir
    nu, nv = -dv, du
    z = z0
    for k in range(stages):
        o = out * (1 - 0.38 * k)
        zt = z0 + (top - z0) * (k + 1) / stages
        drop = min(o * 1.1, (zt - z) * 0.4)

        def at(oo: float, w: float, h: float) -> Vec:
            return (foot[0] + du * oo + nu * w, foot[1] + dv * oo + nv * w, h)

        w = wide / 2 * (1 - 0.12 * k)
        back = -0.3
        faces = [
            [at(back, -w, z), at(o, -w, z), at(o, w, z), at(back, w, z)],
            [at(o, -w, z), at(o, w, z), at(o, w, zt - drop), at(o, -w, zt - drop)],
            [at(back, -w, z), at(o, -w, z), at(o, -w, zt - drop), at(0, -w, zt), at(back, -w, zt)],
            [at(back, w, z), at(o, w, z), at(o, w, zt - drop), at(0, w, zt), at(back, w, zt)],
            [at(o, -w, zt - drop), at(o, w, zt - drop), at(0, w, zt), at(0, -w, zt)],
            [at(back, -w, z), at(back, w, z), at(back, w, zt), at(back, -w, zt)],
            [at(0, -w, zt), at(0, w, zt), at(back, w, zt), at(back, -w, zt)],
        ]
        _ch_solid(p, f, faces, stone, 0.82)
        z = zt - drop


def _ch_doorway(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    spring: float,
    apex: float,
    stone: RGB,
    leaf: RGB,
    orders: int = 2,
    z0: float = 0.0,
) -> None:
    """A pointed doorway `wide` across centred `s` along a wall: `orders` of moulded arches
    stepping in, a dark reveal and a door of oak planks with iron straps."""
    h = wide / 2
    for k in range(orders, 0, -1):
        grow = 0.22 * k
        tone = 1.1 if k % 2 else 0.9
        p.polygon(
            _ch_arch(face, s - h - grow, s + h + grow, z0, spring, apex + grow * 1.2),
            face.tone(stone, tone),
        )
    p.polygon(_ch_arch(face, s - h, s + h, z0, spring, apex), face.tone(CH_GLOOM))
    l0, l1 = (s - h + 0.14, s + h) if face.lit else (s - h, s + h - 0.14)
    p.polygon(_ch_arch(face, l0, l1, z0, spring - 0.05, apex - 0.12), face.tone(leaf))
    for k in range(1, 5):
        sx = l0 + (l1 - l0) * k / 5
        _rod(
            p, face, (sx, z0 + 0.05), (sx, spring + (apex - spring) * 0.5), 0.025, shade(leaf, 0.7)
        )
    for z in (z0 + 0.5, spring - 0.4):
        _rod(p, face, (l0 + 0.05, z), (l1 - 0.25, z), 0.06, CH_IRON)
    ring = face.at(l1 - 0.3 if face.lit else l0 + 0.3, z0 + 1.05)
    p.blob(ring[0] - 0.07 * M, ring[1] - 0.07 * M, ring[0] + 0.07 * M, ring[1] + 0.07 * M, CH_IRON)


# The parish church --------------------------------------------------------------------------
PARISH_MORTAR: RGB = (186, 180, 164)
PARISH_RUBBLE: RGB = (160, 152, 134)
PARISH_DRESS: RGB = (212, 204, 182)
PARISH_TILE: RGB = (146, 80, 58)
PARISH_SPIRE: RGB = (196, 188, 168)
PARISH_LOUVRE: RGB = (112, 104, 92)
PARISH_HEADSTONE: RGB = (170, 168, 158)
PARISH_LICHEN: RGB = (176, 170, 104)
PARISH_YEW: RGB = (40, 66, 44)

PARISH_TOWER: Ground = (0.0, 4.8, 1.4, 6.2)
PARISH_NAVE: Ground = (4.8, 17.2, 0.0, 7.6)
PARISH_CHANCEL: Ground = (17.2, 22.4, 0.9, 6.7)
PARISH_PORCH: Ground = (7.0, 10.2, -3.0, 0.0)
PARISH_NAVE_WALL, PARISH_NAVE_RISE = 6.4, 5.2
PARISH_CHANCEL_WALL, PARISH_CHANCEL_RISE = 5.6, 4.0
PARISH_TOWER_TOP = 16.2


def _parish_rubble(
    p: Painter, wall: Wall, z0: float, z1: float, stone: RGB, rng: random.Random
) -> None:
    """Coursed rubble over a wall from `z0` up to `z1`: rough stones of uneven length in rows,
    each its own shade, the pale mortar showing between them."""
    z = z0
    while z < z1 - 0.08:
        high = min(rng.uniform(0.24, 0.34), z1 - z)
        lo, hi = wall.extent(z + high)
        s = lo - rng.uniform(0, 0.4)
        while s < hi:
            long = rng.uniform(0.3, 0.62)
            a, b = max(s, lo) + 0.03, min(s + long, hi) - 0.03
            if b - a > 0.08:
                _pane(
                    p, wall.face, a, b, z + 0.03, z + high - 0.03, stone, k=rng.uniform(0.86, 1.12)
                )
            s += long
        z += high


def _parish_quoins(
    p: Painter, face: Face, ends: tuple[float, ...], z0: float, z1: float, colour: RGB
) -> None:
    """Dressed stones long and short in turn up a wall at each of `ends` along it."""
    z, k = z0, 0
    while z + 0.36 <= z1:
        wide = 0.5 if k % 2 == 0 else 0.3
        for s in ends:
            a, b = (s, s + wide) if s < 0.1 else (s - wide, s)
            _pane(p, face, a, b, z + 0.03, z + 0.34, colour)
        z, k = z + 0.37, k + 1


def _parish_walls(
    p: Painter,
    f: Frame,
    ground: Ground,
    high: float,
    rng: random.Random,
    gable: str = "",
    apex: float = 0.0,
) -> tuple[Face, Face]:
    """A block of rubble walls on `ground` `high` tall with an ashlar plinth, quoins at its corners
    and a corbel course under its eaves; with `gable` "side" its shaded wall rises into a gable to
    `apex`."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, 0, high, PARISH_MORTAR, None)
    long, deep = u1 - u0, v1 - v0
    walls = [(lit, Wall(lit, long, high)), (side, Wall(side, deep, high))]
    if gable == "side":
        _ch_gable(p, side, 0, deep, high - 0.02, apex, PARISH_MORTAR)
        walls[1] = (side, Wall(side, deep, high, apex))
    for face, wall in walls:
        _parish_rubble(p, wall, 0.62, wall.apex or high, PARISH_RUBBLE, rng)
        _pane(p, face, 0, wall.width, 0, 0.6, PARISH_DRESS, k=0.92)
        _ledge(p, face, -0.02, wall.width + 0.02, 0.62, 0.1, 0.14, PARISH_DRESS)
        _parish_quoins(p, face, (0.0, wall.width), 0.62, high, PARISH_DRESS)
        _ledge(p, face, -0.05, wall.width + 0.05, high, 0.16, 0.24, PARISH_DRESS)
        _ch_grime(p, face, wall.width, high)
    return lit, side


def _parish_clock(p: Painter, face: Face, s: float, z: float, r: float) -> None:
    """A church clock dial on a tower: black, ringed in gilt, with gilt hour marks and hands at a
    quarter to eleven."""

    def ring(radius: float) -> list[Point]:
        return [
            face.at(s + radius * math.cos(t), z + radius * math.sin(t), 0.05)
            for t in np.linspace(0, 2 * math.pi, 25)
        ]

    p.polygon(ring(r * 1.18), face.tone(PARISH_DRESS, 1.05))
    p.polygon(ring(r), face.tone(CH_GILT, 0.9))
    p.polygon(ring(r * 0.9), face.tone(CH_BLACK))
    for n in range(12):
        t = 2 * math.pi * n / 12
        _rod(
            p,
            face,
            (s + r * 0.66 * math.cos(t), z + r * 0.66 * math.sin(t)),
            (s + r * 0.84 * math.cos(t), z + r * 0.84 * math.sin(t)),
            0.06,
            CH_GILT,
            0.06,
        )
    for angle, reach, wide in ((math.radians(120), 0.45, 0.09), (math.radians(180), 0.72, 0.06)):
        tip = (s + r * reach * math.cos(angle), z + r * reach * math.sin(angle))
        _rod(p, face, (s, z), tip, wide, CH_GILT, 0.07)


def _parish_belfry(
    p: Painter, face: Face, s: float, wide: float, z0: float, spring: float, apex: float
) -> None:
    """A belfry light of two pointed openings under one arch, filled with slanting louvre boards
    against the gloom of the bell chamber."""
    h = wide / 2
    p.polygon(
        _ch_arch(face, s - h - 0.16, s + h + 0.16, z0 - 0.05, spring, apex + 0.18),
        face.tone(PARISH_DRESS, 1.06),
    )
    p.polygon(_ch_arch(face, s - h, s + h, z0, spring, apex), face.tone(CH_GLOOM))
    for k in range(9):
        z = z0 + 0.2 + k * 0.28
        if z > spring + (apex - spring) * 0.4:
            break
        _rod(p, face, (s - h + 0.08, z), (s + h - 0.08, z + 0.12), 0.11, PARISH_LOUVRE)
    _rod(p, face, (s, z0), (s, spring + 0.2), 0.12, PARISH_DRESS)
    for a, b in ((s - h, s), (s, s + h)):
        head = _lancet_head(a, b, spring, spring + (apex - spring) * 0.6)
        for (sa, za), (sb, zb) in pairwise(head):
            _bar(p, face.at(sa, za), face.at(sb, zb), 0.08 * M, face.tone(PARISH_DRESS))
    _ledge(p, face, s - h - 0.2, s + h + 0.2, z0, 0.14, 0.16, PARISH_DRESS)


def _parish_lucarne(
    p: Painter, f: Frame, at: tuple[float, float], out_dir: tuple[float, float], z: float
) -> None:
    """A little gabled lucarne standing out of a spire's face, a louvred opening in its front."""
    du, dv = out_dir
    nu, nv = -dv, du
    w, d, high, peak = 0.5, 1.1, 1.3, 0.75

    def q(o: float, s: float, h: float) -> Vec:
        return (at[0] + du * o + nu * s, at[1] + dv * o + nv * s, z + h)

    front = [q(0, -w, 0), q(0, w, 0), q(0, w, high), q(0, 0, high + peak), q(0, -w, high)]
    _ch_solid(
        p,
        f,
        [
            front,
            [q(0, -w, 0), q(0, -w, high), q(-d, -w, high), q(-d, -w, 0)],
            [q(0, w, 0), q(0, w, high), q(-d, w, high), q(-d, w, 0)],
        ],
        PARISH_SPIRE,
        0.75,
    )
    opening = [q(0.02, -w * 0.55, 0.15), q(0.02, w * 0.55, 0.15), q(0.02, w * 0.55, high - 0.05)]
    opening += [q(0.02, 0, high + peak * 0.5), q(0.02, -w * 0.55, high - 0.05)]
    p.polygon([f.at(*c) for c in opening], CH_GLOOM)
    for k in range(3):
        h = 0.35 + 0.32 * k
        _rod3(p, f, q(0.03, -w * 0.5, h), q(0.03, w * 0.5, h + 0.08), 0.08, PARISH_LOUVRE)
    for side in (-1, 1):
        _ch_solid(
            p,
            f,
            [
                [
                    q(0.1, side * (w + 0.1), high - 0.05),
                    q(0.1, 0, high + peak + 0.08),
                    q(-d, 0, high + peak + 0.08),
                    q(-d, side * (w + 0.1), high - 0.05),
                ]
            ],
            PARISH_SPIRE,
            0.7,
            0.9,
        )


def _parish_spire(
    p: Painter, f: Frame, cu: float, cv: float, h: float, z0: float, tall: float, rng: random.Random
) -> None:
    """A stone broach spire on a square tower `h` either side of (cu, cv): an octagonal pyramid
    rising from `z0` to a point `tall` over it, sloping broaches over the tower's four corners,
    fine courses of stone, lucarnes on its faces to the eye and a gilt cross at its point."""
    t = math.tan(math.pi / 8)
    octagon = [
        (h, -h * t),
        (h, h * t),
        (h * t, h),
        (-h * t, h),
        (-h, h * t),
        (-h, -h * t),
        (-h * t, -h),
        (h * t, -h),
    ]
    base = [(cu + a, cv + b, z0) for a, b in octagon]
    apex = (cu, cv, z0 + tall)
    corners = {(1, 1): (1, 2), (-1, 1): (3, 4), (-1, -1): (5, 6), (1, -1): (7, 0)}

    def broach(sign: tuple[int, int]) -> None:
        i, j = corners[sign]
        a, b = base[i], base[j]
        c = (cu + sign[0] * h, cv + sign[1] * h, z0)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z0)
        k = 0.22
        top = (mid[0] + (apex[0] - mid[0]) * k, mid[1] + (apex[1] - mid[1]) * k, z0 + tall * k)
        _ch_solid(p, f, [[c, a, top], [c, b, top], [a, b, c]], PARISH_SPIRE, 0.8)

    broach((-1, 1))
    _ch_pyramid(p, f, base, apex, PARISH_SPIRE, 0.8)
    for n in range(1, 26):
        k = n / 26
        z = z0 + tall * k
        ring = [(cu + (q[0] - cu) * (1 - k), cv + (q[1] - cv) * (1 - k), z) for q in base]
        for a, b in pairwise([*ring, ring[0]]):
            mid = ((a[0] + b[0]) / 2 - cu, (a[1] + b[1]) / 2 - cv)
            if mid[0] - mid[1] > -0.05 * h:
                tone = 0.82 if mid[0] > abs(mid[1]) else 0.9
                _rod3(p, f, a, b, 0.035, shade(PARISH_SPIRE, tone))
    for sign in ((-1, -1), (1, 1), (1, -1)):
        broach(sign)
    _rod3(p, f, base[7], apex, 0.06, shade(PARISH_SPIRE, 1.12))
    _rod3(p, f, base[0], apex, 0.05, shade(PARISH_SPIRE, 0.95))
    zl = z0 + tall * 0.2
    shrink = 1 - 0.2
    _parish_lucarne(p, f, (cu, cv - h * shrink), (0, -1), zl)
    _parish_lucarne(p, f, (cu + h * shrink, cv), (1, 0), zl)
    zl2 = z0 + tall * 0.5
    _parish_lucarne_small(p, f, (cu, cv - h * 0.5), (0, -1), zl2)
    _ch_ball_cross(p, f, cu, cv, z0 + tall - 0.1, 2.2)


def _parish_lucarne_small(
    p: Painter, f: Frame, at: tuple[float, float], out_dir: tuple[float, float], z: float
) -> None:
    """A slit of a lucarne higher up a spire's face, under a little gable."""
    du, dv = out_dir
    nu, nv = -dv, du

    def q(o: float, s: float, h: float) -> Vec:
        return (at[0] + du * o + nu * s, at[1] + dv * o + nv * s, z + h)

    _ch_solid(
        p,
        f,
        [[q(0, -0.3, 0), q(0, 0.3, 0), q(0, 0.3, 0.8), q(0, 0, 1.2), q(0, -0.3, 0.8)]],
        PARISH_SPIRE,
        0.75,
    )
    p.polygon(
        [
            f.at(*c)
            for c in (
                q(0.02, -0.14, 0.12),
                q(0.02, 0.14, 0.12),
                q(0.02, 0.14, 0.75),
                q(0.02, 0, 0.95),
                q(0.02, -0.14, 0.75),
            )
        ],
        CH_GLOOM,
    )


def _parish_tower(p: Painter, f: Frame, rng: random.Random) -> None:
    """The west tower: rubble walls with quoins, diagonal buttresses at its corners, string
    courses, a lancet, a black clock dial, louvred belfry lights, a corbelled cornice and the
    broach spire."""
    u0, u1, v0, v1 = PARISH_TOWER
    top = PARISH_TOWER_TOP
    _ch_buttress(p, f, (u0, v1), (-0.7071, 0.7071), 1.1, 1.2, 9.0, PARISH_DRESS, 3)
    lit, side = _parish_walls(p, f, PARISH_TOWER, top, rng)
    wide, deep = u1 - u0, v1 - v0
    for face, long in ((lit, wide), (side, deep)):
        for z in (5.6, 11.0):
            _ledge(p, face, -0.05, long + 0.05, z, 0.14, 0.2, PARISH_DRESS)
        _parish_belfry(p, face, long / 2, 1.6, 12.4, 14.4, 15.4)
    _ch_lancet(p, lit, wide / 2, 0.6, 3.2, 4.6, 5.2, PARISH_DRESS, rng)
    _ch_lancet(p, lit, wide / 2, 0.5, 7.6, 8.8, 9.3, PARISH_DRESS, rng, hood=False)
    _parish_clock(p, lit, wide / 2, 10.0 + 0.2, 0.78)
    _parish_clock(p, side, deep / 2, 10.0 + 0.2, 0.78)
    _ch_buttress(p, f, (u0, v0), (-0.7071, -0.7071), 1.1, 1.3, 9.0, PARISH_DRESS, 3)
    for face, long in ((lit, wide), (side, deep)):
        _ledge(p, face, -0.15, long + 0.15, top + 0.25, 0.26, 0.3, PARISH_DRESS)
        for k in range(int(long / 0.5)):
            s = 0.25 + k * 0.5
            _pane(p, face, s - 0.1, s + 0.1, top - 0.25, top - 0.02, PARISH_DRESS, 0.12, 0.8)
    _parish_spire(p, f, (u0 + u1) / 2, (v0 + v1) / 2, wide / 2 + 0.05, top + 0.25, 16.5, rng)


def _parish_nave(p: Painter, f: Frame, rng: random.Random) -> None:
    """The nave: rubble walls, buttresses between its bays, two-light windows, its east gable
    standing over the chancel roof, and a steep roof of old red tiles."""
    u0, u1, v0, v1 = PARISH_NAVE
    high, rise = PARISH_NAVE_WALL, PARISH_NAVE_RISE
    apex = high + rise
    lit, side = _parish_walls(p, f, PARISH_NAVE, high, rng, "side", apex)
    _ch_lancet(p, lit, 1.15, 0.6, 2.0, 4.0, 4.7, PARISH_DRESS, rng)
    for s in (7.2, 10.2):
        _ch_lancet(p, lit, s, 1.35, 1.7, 3.95, 5.15, PARISH_DRESS, rng, lights=2)
    _ch_lancet(p, side, (v1 - v0) / 2, 1.0, 6.9, 8.4, 9.4, PARISH_DRESS, rng, hood=False)
    for s in (5.7, 8.7, 11.4):
        _ch_buttress(p, f, (u0 + s, v0), (0, -1), 0.7, 0.9, 4.6, PARISH_DRESS)
    front = _ch_roof_u(p, f, PARISH_NAVE, high, rise, PARISH_TILE, "plain", rng)
    _ch_weathered(p, f, front, (156, 150, 98), rng, 22, 0.45)
    _ch_weathered(p, f, front, (96, 66, 54), rng, 10, 0.7)
    _ch_coping(p, side, 0, v1 - v0, high, apex, PARISH_DRESS)
    _ch_cross(p, f, u1 - 0.1, (v0 + v1) / 2, apex + 0.35, 1.1, PARISH_DRESS)
    _ch_buttress(p, f, (u1, v0), (0.7071, -0.7071), 0.9, 1.0, 4.8, PARISH_DRESS)


def _parish_chancel(p: Painter, f: Frame, rng: random.Random) -> None:
    """The chancel: lower and narrower than the nave, lancets and a priest's door along it, a
    three-light east window with tracery under its gable and a stone cross on its apex."""
    _u0, u1, v0, v1 = PARISH_CHANCEL
    high, rise = PARISH_CHANCEL_WALL, PARISH_CHANCEL_RISE
    apex = high + rise
    lit, side = _parish_walls(p, f, PARISH_CHANCEL, high, rng, "side", apex)
    deep = v1 - v0
    for s in (1.2, 4.1):
        _ch_lancet(p, lit, s, 0.62, 2.0, 4.0, 4.8, PARISH_DRESS, rng)
    _ch_doorway(p, lit, 2.65, 0.8, 1.7, 2.3, PARISH_DRESS, CH_OAK, 1)
    _ch_lancet(p, side, deep / 2, 2.1, 1.8, 4.6, 7.4, PARISH_DRESS, rng, lights=3)
    front = _ch_roof_u(p, f, PARISH_CHANCEL, high, rise, PARISH_TILE, "plain", rng)
    _ch_weathered(p, f, front, (156, 150, 98), rng, 10, 0.45)
    _ch_coping(p, side, 0, deep, high, apex, PARISH_DRESS)
    _ch_cross(p, f, u1 - 0.1, (v0 + v1) / 2, apex + 0.35, 1.2, PARISH_DRESS)
    _ch_buttress(p, f, (u1, v0), (0.7071, -0.7071), 0.9, 1.0, 4.4, PARISH_DRESS)


def _parish_porch(p: Painter, f: Frame, rng: random.Random) -> None:
    """The south porch: rubble walls, a pointed arch with its inner door in the gloom, a tiled
    roof, coping and a stone cross on its gable, and a notice board by its arch."""
    u0, u1, v0, _v1 = PARISH_PORCH
    high, rise = 3.0, 2.4
    lit, side = _parish_walls(p, f, PARISH_PORCH, high, rng)
    wide = u1 - u0
    _ch_roof_v(p, f, PARISH_PORCH, high, rise, PARISH_TILE, "plain", rng)
    _ch_gable(p, lit, 0, wide, high - 0.02, high + rise, PARISH_MORTAR)
    _parish_rubble(p, Wall(lit, wide, high, high + rise), high, high + rise, PARISH_RUBBLE, rng)
    _ch_doorway(p, lit, wide / 2, 1.5, 1.8, 2.6, PARISH_DRESS, CH_GLOOM, 2)
    inner = _ch_arch(lit, wide / 2 - 0.45, wide / 2 + 0.45, 0, 1.4, 1.95)
    p.polygon([(x + 0.9 * M, y - 1.5 * M) for x, y in inner], shade(CH_OAK, 0.55))
    _ch_coping(p, lit, 0, wide, high, high + rise, PARISH_DRESS)
    _ch_cross(p, f, u0 + wide / 2, v0 - 0.05, high + rise + 0.3, 0.9, PARISH_DRESS)
    _pane(p, side, 0.6, 1.8, 1.0, 1.9, (40, 52, 46), 0.04)
    for k in range(4):
        _pane(p, side, 0.75 + 0.27 * k, 0.9 + 0.27 * k, 1.3, 1.7, (236, 232, 220), 0.05)


def _parish_headstone(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, kind: str = "round"
) -> None:
    """A weathered headstone facing the viewer at (u, v), leaning a little, spotted with lichen:
    a round-topped slab, a shouldered one or a small stone cross."""
    lean = rng.uniform(-0.12, 0.12)
    high = rng.uniform(0.75, 1.05)
    w = rng.uniform(0.28, 0.36)
    stone = shade(PARISH_HEADSTONE, rng.uniform(0.86, 1.08))
    face = Face(f, u - w, v, True)
    if kind == "cross":
        _rod3(p, f, (u, v, 0), (u + lean, v, high + 0.3), 0.16, stone)
        _rod3(
            p,
            f,
            (u - 0.3 + lean * 0.7, v, high * 0.75 + 0.2),
            (u + 0.3 + lean * 0.7, v, high * 0.75 + 0.2),
            0.14,
            stone,
        )
        return
    outline = [(0, 0), (2 * w, 0), (2 * w, high - w)]
    if kind == "round":
        outline += [
            (w + w * math.cos(t), high - w + w * math.sin(t)) for t in np.linspace(0, math.pi, 9)
        ]
    else:
        outline += [
            (2 * w - 0.08, high - w + 0.08),
            (w + 0.12, high),
            (w - 0.12, high),
            (0.08, high - w + 0.08),
        ]
    outline += [(0, high - w)]
    side = [
        f.at(u + w, v, 0),
        f.at(u + w, v + 0.12, 0),
        f.at(u + w + lean, v + 0.12, high - w),
        f.at(u + w + lean, v, high - w),
    ]
    p.polygon(side, shade(stone, 0.72))
    p.polygon([face.at(s + lean * z / high, z) for s, z in outline], stone)
    for _ in range(2):
        s, z = rng.uniform(0.05, 2 * w - 0.15), rng.uniform(0.1, high - 0.3)
        _pane(p, face, s + lean * z / high, s + 0.12 + lean * z / high, z, z + 0.1, PARISH_LICHEN)
    _rod(
        p,
        face,
        (w * 0.5 + lean * 0.6, high * 0.62),
        (w * 1.5 + lean * 0.6, high * 0.62),
        0.03,
        shade(stone, 0.7),
    )
    _rod(
        p,
        face,
        (w * 0.6 + lean * 0.5, high * 0.5),
        (w * 1.4 + lean * 0.5, high * 0.5),
        0.03,
        shade(stone, 0.7),
    )


def _parish_tomb(p: Painter, f: Frame, u: float, v: float) -> None:
    """A chest tomb of grey stone: a panelled box under a thick lid slab."""
    _ch_box(p, f, (u, u + 1.8, v, v + 0.9), 0, 0.75, PARISH_HEADSTONE, 0.8)
    face = Face(f, u, v, True)
    for s in (0.2, 0.75, 1.3):
        _pane(p, face, s, s + 0.3, 0.15, 0.6, PARISH_HEADSTONE, 0.01, 0.86)
    _ch_box(
        p,
        f,
        (u - 0.08, u + 1.88, v - 0.08, v + 0.98),
        0.75,
        0.92,
        shade(PARISH_HEADSTONE, 1.05),
        0.8,
    )
    _pane(p, face, 1.2, 1.4, 0.4, 0.55, PARISH_LICHEN, 0.02)


def _parish_yew(p: Painter, f: Frame, u: float, v: float, high: float, rng: random.Random) -> None:
    """An old churchyard yew: a stout ruddy trunk under a broad, low, dense mound of very dark
    green, ragged at its edge, clumped and lit on its upper left."""
    x, y = f.at(u, v)
    r = high * 0.5 * M
    p.blob(x - r * 0.9, y - r * 0.25, x + r * 1.3, y + r * 0.32, (24, 34, 22), 110)
    _bar(p, (x, y), (x + 0.1 * M, y - high * 0.25 * M), 1.0 * M, (112, 64, 46))
    _bar(p, (x - 0.25 * M, y), (x - 0.15 * M, y - high * 0.25 * M), 0.35 * M, (150, 96, 70))
    cx, cy = x, y - high * 0.55 * M
    rx, ry = r, high * 0.42 * M
    p.blob(cx - rx, cy - ry, cx + rx, cy + ry * 0.95, shade(PARISH_YEW, 0.72))
    for _ in range(26):
        a = rng.uniform(0, 2 * math.pi)
        bx, by = cx + rx * 0.95 * math.cos(a), cy + ry * 0.95 * math.sin(a)
        rr = r * rng.uniform(0.12, 0.2)
        p.blob(
            bx - rr,
            by - rr,
            bx + rr,
            by + rr,
            shade(PARISH_YEW, 0.72 if math.sin(a) > 0.2 else 0.95),
        )
    for _ in range(60):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.1, 0.85)
        bx, by = cx + rx * d * math.cos(a), cy + ry * d * math.sin(a)
        rr = r * rng.uniform(0.12, 0.22)
        lit = -(bx - cx) / rx * 0.7 - (by - cy) / ry
        tone = 1.4 if lit > 0.45 else 1.12 if lit > -0.1 else 0.84
        p.blob(
            bx - rr,
            by - rr * 0.85,
            bx + rr,
            by + rr * 0.85,
            shade(PARISH_YEW, tone * rng.uniform(0.92, 1.06)),
        )
    for _ in range(18):
        a, d = rng.uniform(3.3, 4.8), rng.uniform(0.45, 0.9)
        bx, by = cx + rx * d * math.cos(a), cy + ry * d * math.sin(a)
        rr = r * 0.06
        p.blob(bx - rr, by - rr, bx + rr, by + rr, shade(PARISH_YEW, 1.8))


def _parish_lychgate(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """An oak lychgate over the path into the churchyard: four posts on stone footings, a tie
    beam and braces under a little gabled roof of tiles, a coffin bench at each side."""
    w, d = 1.5, 0.9
    oak = shade(CH_OAK, 1.15)
    posts = [(u - w, v + d), (u + w, v + d), (u - w, v - d), (u + w, v - d)]
    for pu, pv in posts[:2]:
        _rod3(p, f, (pu, pv, 0), (pu, pv, 2.1), 0.2, shade(oak, 0.8))
    ground = (u - w - 0.4, u + w + 0.4, v - d - 0.35, v + d + 0.35)
    for pu, pv in posts[2:]:
        _ch_box(p, f, (pu - 0.16, pu + 0.16, pv - 0.16, pv + 0.16), 0, 0.3, PARISH_DRESS, 0.8)
        _rod3(p, f, (pu, pv, 0.3), (pu, pv, 2.1), 0.2, oak)
        _rod3(p, f, (pu + (0.6 if pu < u else -0.6), pv, 2.05), (pu, pv, 1.45), 0.12, oak)
    _rod3(p, f, (u - w - 0.1, v - d, 2.15), (u + w + 0.1, v - d, 2.15), 0.22, oak)
    _rod3(p, f, (u + w, v - d, 2.15), (u + w, v + d, 2.15), 0.2, shade(oak, 0.8))
    _ch_roof_u(p, f, ground, 2.25, 1.5, PARISH_TILE, "plain", rng, eave=0.15)
    end = Face(f, ground[1], ground[2], False)
    _ch_gable(p, end, 0.35, ground[3] - ground[2] - 0.35, 2.25, 2.25 + 1.5 - 0.3, shade(oak, 0.9))
    _rod(
        p,
        end,
        ((ground[3] - ground[2]) / 2, 2.25),
        ((ground[3] - ground[2]) / 2, 3.4),
        0.1,
        shade(oak, 0.7),
    )
    _ch_cross(p, f, ground[1] - 0.05, (v - d + v + d) / 2, 3.75, 0.7, PARISH_DRESS)


def church() -> Sprite:
    """An English village parish church of the 1850s on a churchyard 26 by 18 m: a nave 12 m
    long of grey rubble stone dressed in pale ashlar, buttressed between two-light windows under a
    steep roof of old red tiles, a lower chancel with a three-light east window, a gabled south
    porch, and a west tower with diagonal buttresses, a black clock dial and louvred belfry lights
    under a stone broach spire with lucarnes, 35 m to its gilt cross; in the churchyard leaning
    headstones, a chest tomb and an old dark yew, a gravel path in under an oak lychgate, the
    vicar in his cassock at the porch and the village walking up to church."""
    rng = random.Random(1851)
    p = Painter(44, 56, (20, 30))
    f = _ch_frame(11.0, 1.4)
    grounds.lay_ground(
        p,
        f,
        [(7.4, -2.8), (9.8, -2.8), (10.0, -6.0), (10.4, -10.6), (7.2, -10.6), (7.3, -6.0)],
        "gravel",
        fray=0.3,
        seed=5,
    )
    grounds.lay_ground(
        p, f, [(4.4, 0.6), (6.8, 0.2), (7.4, -1.6), (5.0, -1.0)], "gravel", fray=0.7, seed=6
    )
    p.glaze(
        [f.at(*q) for q in ((22.4, 0.9, 0), (23.6, 1.4, 0), (23.6, 7.2, 0), (22.4, 6.7, 0))],
        (20, 18, 30),
        0.22,
    )
    _parish_tower(p, f, rng)
    _parish_nave(p, f, rng)
    _parish_chancel(p, f, rng)
    _parish_porch(p, f, rng)
    _parish_yew(p, f, 19.6, -8.2, 7.0, rng)
    stones = [
        (0.6, -1.8, "round"),
        (2.4, -1.6, "shoulder"),
        (4.2, -2.4, "round"),
        (1.6, -4.0, "cross"),
        (3.4, -4.2, "round"),
        (5.4, -4.6, "round"),
        (13.0, -1.8, "round"),
        (14.8, -1.6, "shoulder"),
        (16.8, -1.9, "round"),
        (19.0, -1.6, "round"),
        (12.4, -4.2, "shoulder"),
        (14.6, -4.4, "round"),
        (21.6, -1.2, "cross"),
        (2.4, -6.6, "round"),
        (4.6, -6.8, "shoulder"),
        (13.4, -6.8, "round"),
        (15.6, -6.6, "round"),
        (21.8, -3.8, "round"),
    ]
    _parish_tomb(p, f, 17.2, -4.9)
    for u, v, kind in sorted(stones, key=lambda s: -s[1] + 0.01 * s[0]):
        _parish_headstone(p, f, u, v, rng, kind)
    _ts_person(p, f, 8.6, -2.7, CH_BLACK, legs=CH_BLACK, hat_colour=(150, 140, 130))
    _ts_person(p, f, 8.2, -4.6, (96, 60, 92), skirt=True, hat="bonnet", hat_colour=(70, 52, 70))
    _ts_person(p, f, 9.1, -5.0, (52, 56, 66), hat="top")
    _ts_person(p, f, 8.5, -6.6, (130, 90, 60), skirt=True, hat="bonnet", hat_colour=(222, 214, 196))
    _ts_person(p, f, 9.4, -7.0, (70, 80, 60), hat="cap", hat_colour=(60, 52, 44), tall=1.2)
    _parish_lychgate(p, f, 8.8, -10.2, rng)
    return p.sprite()


# The basilica -------------------------------------------------------------------------------
BAS_STONE: RGB = (226, 212, 180)
BAS_BRICK: RGB = (178, 98, 70)
BAS_MARBLE: RGB = (238, 232, 218)
BAS_ROSSO: RGB = (176, 92, 74)
BAS_TILE: RGB = (184, 98, 64)
BAS_CYPRESS: RGB = (38, 62, 40)

BAS_LEFT: Ground = (0.0, 5.0, 0.0, 25.0)
BAS_NAVE: Ground = (5.0, 15.0, 0.0, 28.0)
BAS_RIGHT: Ground = (15.0, 20.0, 0.0, 25.0)
BAS_CAMPANILE: Ground = (-7.6, -2.6, 6.0, 11.0)
BAS_APSE = (10.0, 28.0, 4.6)
BAS_CROSSING = (10.0, 21.0)
BAS_AISLE, BAS_AISLE_TOP = 8.0, 10.6
BAS_NAVE_WALL, BAS_NAVE_RISE = 15.6, 3.6
BAS_FRONT_APEX = 20.2
BAS_FLOOR = 0.9


def _bas_courses(
    p: Painter,
    face: Face | _ChPanel,
    wall: Wall,
    z0: float,
    z1: float,
    rng: random.Random,
) -> None:
    """Cream stone laid in courses over a wall, banded every few courses with three courses of
    rose-red brick, as Verona builds."""
    _ch_texture(p, wall, z0, z1, BAS_STONE, rng, 0.42, (0.6, 1.1), 0.35, 0.06)
    z = z0 + 1.3
    while z < z1 - 0.2:
        lo, hi = wall.extent(z + 0.36)
        if hi - lo > 0.1:
            _pane(p, face, lo, hi, z, z + 0.36, BAS_BRICK)
            for dz in (0.12, 0.24):
                _rod(p, face, (lo, z + dz), (hi, z + dz), 0.025, shade(BAS_BRICK, 1.18))
        z += 1.7


def _bas_lesenes(
    p: Painter, face: Face | _ChPanel, spots: tuple[float, ...], z0: float, z1: float
) -> None:
    """Flat pilaster strips of pale stone standing a little out of a wall at each of `spots`."""
    for s in spots:
        _pane(p, face, s - 0.28, s + 0.28, z0, z1, BAS_STONE, 0.1, 1.06)
        _pane(p, face, s + 0.18, s + 0.28, z0, z1, BAS_STONE, 0.1, 0.86)


def _bas_wall(
    p: Painter,
    f: Frame,
    ground: Ground,
    z1: float,
    rng: random.Random,
    z0: float = 0.0,
    lit_wall: bool = True,
) -> tuple[Face, Face]:
    """A block of banded walls on `ground` from `z0` up to `z1`, a plinth at its foot."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, z0, z1, BAS_STONE, None)
    faces = [(side, v1 - v0)] + ([(lit, u1 - u0)] if lit_wall else [])
    for face, long in faces:
        _bas_courses(p, face, Wall(face, long, z1), max(z0, 0.6), z1, rng)
        if z0 == 0:
            _pane(p, face, 0, long, 0, 0.6, BAS_STONE, k=0.82)
            _ledge(p, face, 0, long, 0.6, 0.08, 0.1, BAS_STONE)
        _ch_grime(p, face, long, z1, 0.12)
    return lit, side


def _bas_trifora(
    p: Painter, face: Face | _ChPanel, s: float, wide: float, z0: float, spring: float
) -> None:
    """A belfry opening of three round arches on two slender marble colonnettes, under one arch,
    the bells dark in the gloom behind."""
    h = wide / 2
    p.polygon(
        _ch_round(face, s - h - 0.22, s + h + 0.22, z0 - 0.05, spring), face.tone(BAS_BRICK, 1.05)
    )
    p.polygon(_ch_round(face, s - h, s + h, z0, spring), face.tone(CH_GLOOM))
    third = wide / 3
    for k in range(3):
        a = s - h + third * k
        head = [
            (a + third / 2 - third / 2 * math.cos(t), spring - 0.3 + third / 2 * math.sin(t))
            for t in np.linspace(0, math.pi, 7)
        ]
        for q0, q1 in pairwise(head):
            _rod(p, face, q0, q1, 0.08, BAS_MARBLE, 0.03)
    for k in (1, 2):
        c = s - h + third * k
        _rod(p, face, (c, z0), (c, spring - 0.3), 0.12, BAS_MARBLE, 0.05)
        _pane(p, face, c - 0.12, c + 0.12, spring - 0.42, spring - 0.3, BAS_MARBLE, 0.06)
    bell = face.at(s, spring - 0.1, -0.3)
    q = 0.45 * M
    p.polygon(
        [
            (bell[0] - q * 0.4, bell[1]),
            (bell[0] + q * 0.4, bell[1]),
            (bell[0] + q * 0.8, bell[1] + q * 1.4),
            (bell[0] - q * 0.8, bell[1] + q * 1.4),
        ],
        face.tone((150, 112, 60)),
    )
    _ledge(p, face, s - h - 0.25, s + h + 0.25, z0, 0.14, 0.16, BAS_MARBLE)


def _bas_campanile(p: Painter, f: Frame, rng: random.Random) -> None:
    """The free-standing campanile: a square shaft of banded stone and brick with pilaster
    strips, Lombard bands at each storey and slit windows widening upwards, a belfry of
    three-arched openings, a cornice, and a brick cone ringed by four little pinnacles with a gilt
    cross on its point."""
    u0, u1, v0, v1 = BAS_CAMPANILE
    top = 27.0
    lit, side = _bas_wall(p, f, BAS_CAMPANILE, top, rng)
    wide, deep = u1 - u0, v1 - v0
    for face, long in ((lit, wide), (side, deep)):
        _bas_lesenes(p, face, (0.28, long / 2, long - 0.28), 0.6, top - 0.3)
        for z in (7.0, 13.0, 19.0):
            _ch_corbels(p, face, [(0.6, z), (long / 2 - 0.3, z)], 0.55, BAS_STONE)
            _ch_corbels(p, face, [(long / 2 + 0.3, z), (long - 0.6, z)], 0.55, BAS_STONE)
        for z0, w in ((9.0, 0.3), (15.0, 0.45)):
            for s in (long / 4, long * 3 / 4):
                p.polygon(_ch_round(face, s - w / 2, s + w / 2, z0, z0 + 1.6), face.tone(CH_GLOOM))
        _bas_trifora(p, face, long / 4 + 0.05, 1.7, 20.4, 24.6)
        _bas_trifora(p, face, long * 3 / 4 - 0.05, 1.7, 20.4, 24.6)
        _ch_corbels(p, face, [(0.4, top - 0.2), (long - 0.4, top - 0.2)], 0.5, BAS_STONE)
        _ledge(p, face, -0.2, long + 0.2, top + 0.3, 0.24, 0.32, BAS_MARBLE)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    zr = top + 0.3
    flat = ((u0, v0 - 0.1), (u1 + 0.1, v0 - 0.1), (u1 + 0.1, v1), (u0, v1))
    p.polygon([f.at(u, v, zr) for u, v in flat], shade(BAS_STONE, 0.78))
    for du, dv in ((-1, 1),):
        _cylinder(
            p,
            f,
            (cu + du * 2.0, cv + dv * 2.0, zr),
            (cu + du * 2.0, cv + dv * 2.0, zr + 2.6),
            0.45,
            BAS_BRICK,
            r1=0.0,
            steps=10,
        )
    _cylinder(p, f, (cu, cv, zr), (cu, cv, zr + 9.0), 2.2, BAS_BRICK, r1=0.0, steps=20)
    for n in range(1, 12):
        k = n / 12
        r = 2.2 * (1 - k)
        ring = [
            (cu + r * math.cos(t), cv + r * math.sin(t), zr + 9.0 * k)
            for t in np.linspace(-1.2, 2.0, 9)
        ]
        for a, b in pairwise(ring):
            _rod3(p, f, a, b, 0.03, shade(BAS_BRICK, 0.72))
    for du, dv in ((-1, -1), (1, 1), (1, -1)):
        _cylinder(
            p,
            f,
            (cu + du * 2.0, cv + dv * 2.0, zr),
            (cu + du * 2.0, cv + dv * 2.0, zr + 2.6),
            0.45,
            BAS_BRICK,
            r1=0.0,
            steps=10,
        )
    _ch_ball_cross(p, f, cu, cv, zr + 8.9, 1.9)


def _bas_cypress(p: Painter, f: Frame, u: float, v: float, high: float, rng: random.Random) -> None:
    """An Italian cypress: a tall slim dark green flame of foliage, lit down its left side."""
    x, y = f.at(u, v)
    w = high * 0.11 * M
    p.blob(x - w * 1.2, y - w * 0.3, x + w * 2.2, y + w * 0.5, (24, 34, 22), 100)
    outline = [
        (
            x
            + w
            * math.sin(math.pi * t)
            * (1.0 if t < 0.5 else 1 - (t - 0.5) * 0.4)
            * (1 - t) ** 0.35
            * 1.3,
            y - high * M * t,
        )
        for t in np.linspace(0, 1, 14)
    ]
    left = [(2 * x - px, py) for px, py in outline]
    p.polygon(outline + left[::-1], shade(BAS_CYPRESS, 0.85))
    for _ in range(int(high * 4)):
        t = rng.uniform(0.04, 0.95)
        half = w * math.sin(math.pi * min(t, 0.5) + 0.3) * (1 - t) ** 0.35 * 1.1
        bx = x + rng.uniform(-half, half) * 0.85
        by = y - high * M * t
        rr = rng.uniform(0.18, 0.32) * M
        tone = 1.3 if bx < x - half * 0.2 else 1.05 if bx < x + half * 0.3 else 0.78
        p.blob(bx - rr * 0.8, by - rr, bx + rr * 0.8, by + rr, shade(BAS_CYPRESS, tone))


def _bas_apse(p: Painter, f: Frame, rng: random.Random) -> None:
    """The round apse at the east end: a half drum of banded stone with tall pilaster strips, a
    Lombard band under its eaves and a half cone of pantiles over it."""
    cu, cv, r = BAS_APSE
    high = 12.6
    turns = np.linspace(0, math.pi, 13)
    for t0, t1 in pairwise(turns):
        panel = _ChPanel(
            f,
            (cu + r * math.cos(t0), cv + r * math.sin(t0)),
            (cu + r * math.cos(t1), cv + r * math.sin(t1)),
        )
        if not panel.seen:
            continue
        p.polygon(
            [
                panel.at(0, 0),
                panel.at(panel.long, 0),
                panel.at(panel.long, high),
                panel.at(0, high),
            ],
            panel.tone(BAS_STONE),
        )
        for z in (1.7, 3.4, 5.1, 6.8, 8.5, 10.2):
            _pane(p, panel, 0, panel.long, z, z + 0.36, BAS_BRICK)
        _pane(p, panel, 0, 0.3, 0.6, high, BAS_STONE, 0.1, 1.08)
        _ch_round_window(p, panel, panel.long / 2, 0.7, 5.6, 7.6, BAS_STONE, rng)
        _ch_corbels(p, panel, [(0, high - 0.2), (panel.long, high - 0.2)], 0.5, BAS_STONE)
    cone = [(cu + (r + 0.3) * math.cos(t), cv + (r + 0.3) * math.sin(t), high) for t in turns]
    for q0, q1 in pairwise(cone):
        _ch_solid(p, f, [[q0, q1, (cu, cv, high + 3.2)]], BAS_TILE, 0.8)


def _bas_tiburio(p: Painter, f: Frame, rng: random.Random) -> None:
    """The lantern over the crossing: an octagon of banded stone with round windows and a dwarf
    gallery of little arches round its top, under a low roof of pantiles, a small open lantern
    and a gilt cross."""
    cu, cv = BAS_CROSSING
    radius = 4.7
    z0, z1 = BAS_NAVE_WALL - 0.5, 24.6
    corners = [
        (
            cu + radius * math.cos(math.radians(22.5 + 45 * k)),
            cv + radius * math.sin(math.radians(22.5 + 45 * k)),
        )
        for k in range(8)
    ]
    panels = [_ChPanel(f, corners[(k + 1) % 8], corners[k]) for k in range(8)]
    for panel in panels:
        if not panel.seen:
            continue
        long = panel.long
        p.polygon(
            [panel.at(0, z0), panel.at(long, z0), panel.at(long, z1), panel.at(0, z1)],
            panel.tone(BAS_STONE),
        )
        for z in (17.2, 20.6):
            _pane(p, panel, 0, long, z, z + 0.36, BAS_BRICK)
        _pane(p, panel, 0, 0.28, z0, z1, BAS_STONE, 0.08, 1.08)
        _ch_round_window(p, panel, long / 2, 0.8, 18.0, 19.9, BAS_STONE, rng)
        gz0, gz1 = 21.6, 23.6
        _pane(p, panel, 0.3, long - 0.3, gz0, gz1, CH_GLOOM, 0.0, 1.0)
        for k in range(5):
            a = 0.3 + (long - 0.6) * k / 5
            b = 0.3 + (long - 0.6) * (k + 1) / 5
            mid, half = (a + b) / 2, (b - a) / 2
            arc = [
                (mid + half * math.cos(t), gz1 - half + half * math.sin(t))
                for t in np.linspace(0, math.pi, 7)
            ]
            for q0, q1 in pairwise(arc):
                _rod(p, panel, q0, q1, 0.12, BAS_STONE, 0.02)
            _rod(p, panel, (a, gz0), (a, gz1 - half), 0.1, BAS_MARBLE, 0.05)
        _ledge(p, panel, 0.2, long - 0.2, gz0, 0.12, 0.14, BAS_MARBLE)
        _ledge(p, panel, -0.15, long + 0.15, z1 + 0.2, 0.22, 0.3, BAS_MARBLE)
    apex = (cu, cv, z1 + 3.2)
    eave = [
        (
            cu + (radius + 0.45) * math.cos(math.radians(22.5 + 45 * k)),
            cv + (radius + 0.45) * math.sin(math.radians(22.5 + 45 * k)),
            z1 + 0.2,
        )
        for k in range(8)
    ]
    _ch_pyramid(p, f, eave, apex, BAS_TILE, 0.8)
    for k in range(8):
        a, b = eave[k], eave[(k + 1) % 8]
        mid = ((a[0] + b[0]) / 2 - cu, (a[1] + b[1]) / 2 - cv)
        if mid[0] - mid[1] < -1.0:
            continue
        for q in np.linspace(0.1, 0.9, 7):
            foot = (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q, a[2])
            head = (
                foot[0] + (cu - foot[0]) * 0.78,
                foot[1] + (cv - foot[1]) * 0.78,
                a[2] + (apex[2] - a[2]) * 0.78,
            )
            _rod3(
                p,
                f,
                foot,
                head,
                0.07,
                shade(BAS_TILE, 1.18 if mid[0] < 0.5 * abs(mid[1]) else 0.95),
            )
    lz = z1 + 2.4
    _cylinder(p, f, (cu, cv, lz), (cu, cv, lz + 1.6), 0.95, BAS_STONE, steps=12)
    for k in range(6):
        t = -0.6 + k * 0.55
        x0, y0 = f.at(cu + 0.96 * math.cos(t), cv + 0.96 * math.sin(t), lz + 0.3)
        if math.cos(t) - math.sin(t) > 0:
            _bar(p, (x0, y0), (x0, y0 - 1.0 * M), 0.22 * M, CH_GLOOM)
    _cylinder(p, f, (cu, cv, lz + 1.6), (cu, cv, lz + 2.8), 1.15, BAS_TILE, r1=0.0, steps=12)
    _ch_ball_cross(p, f, cu, cv, lz + 2.7, 1.7)


def _bas_body(p: Painter, f: Frame, rng: random.Random) -> None:
    """The nave and its aisles: the left aisle's lean-to, the tall nave lit by round-headed
    clerestory windows over the right aisle, both under pantiles."""
    nv0, nv1 = BAS_NAVE[2], BAS_NAVE[3]
    _lit, side = _bas_wall(p, f, BAS_NAVE, BAS_NAVE_WALL, rng, lit_wall=False)
    deep = nv1 - nv0
    bays = [2.5 + 5 * k for k in range(5)] + [26.5]
    _bas_lesenes(p, side, tuple(5.0 * k for k in range(1, 6)), BAS_AISLE_TOP, BAS_NAVE_WALL - 0.4)
    for s in bays:
        _ch_round_window(p, side, s, 0.9, 11.6, 13.8, BAS_STONE, rng)
    _ch_round_window(p, side, 26.5, 0.9, 4.2, 6.6, BAS_STONE, rng)
    _ch_corbels(
        p, side, [(0.3, BAS_NAVE_WALL - 0.15), (deep - 0.3, BAS_NAVE_WALL - 0.15)], 0.55, BAS_STONE
    )
    left = BAS_LEFT
    _ch_lean_to(p, f, left, BAS_AISLE, BAS_AISLE_TOP, BAS_TILE, "pantile", rng, 1)
    right = _ch_roof_v(p, f, BAS_NAVE, BAS_NAVE_WALL, BAS_NAVE_RISE, BAS_TILE, "pantile", rng)
    _ch_weathered(p, f, right, (120, 110, 84), rng, 18, 0.7)
    rv0, rv1 = BAS_RIGHT[2], BAS_RIGHT[3]
    _rlit, rside = _bas_wall(p, f, BAS_RIGHT, BAS_AISLE, rng, lit_wall=False)
    _bas_lesenes(p, rside, (0.3, 5.0, 10.0, 15.0, 20.0, 24.7), 0.6, BAS_AISLE - 0.4)
    for s in bays[:5]:
        _ch_round_window(p, rside, s, 0.8, 3.8, 5.8, BAS_STONE, rng)
    _ch_corbels(
        p, rside, [(0.3, BAS_AISLE - 0.15), (rv1 - rv0 - 0.3, BAS_AISLE - 0.15)], 0.55, BAS_STONE
    )
    _ch_lean_to(p, f, BAS_RIGHT, BAS_AISLE, BAS_AISLE_TOP, BAS_TILE, "pantile", rng, -1)


def _bas_front_outline() -> list[tuple[float, float]]:
    """The outline (s, z) of the front: the aisles' half gables either side of the nave's tall
    gable."""
    return [
        (0.0, 0.0),
        (20.0, 0.0),
        (20.0, BAS_AISLE + 0.3),
        (15.0, BAS_AISLE_TOP + 0.4),
        (15.0, BAS_NAVE_WALL + 0.3),
        (10.0, BAS_FRONT_APEX),
        (5.0, BAS_NAVE_WALL + 0.3),
        (5.0, BAS_AISLE_TOP + 0.4),
        (0.0, BAS_AISLE + 0.3),
    ]


def _bas_front(p: Painter, f: Frame, rng: random.Random) -> None:
    """The front: banded stone stepping down over the aisles, pilaster strips, blind arches either
    side of a deep portal of receding orders, a wheel window, a dwarf gallery climbing the gable
    under a marble coping, Lombard bands under the half gables and a cross on the apex."""
    face = Face(f, 0.0, 0.0, True)
    outline = _bas_front_outline()
    window = [face.at(s, z) for s, z in outline]
    p.polygon(window, face.tone(BAS_STONE))
    with _seen_through(p, window):
        _bas_courses(p, face, Wall(face, 20.0, BAS_FRONT_APEX), 0.6, BAS_FRONT_APEX, rng)
        _pane(p, face, 0, 20, 0, 0.6, BAS_STONE, k=0.82)
        _ch_grime(p, face, 20.0, BAS_FRONT_APEX, 0.1)
    _bas_lesenes(p, face, (0.3, 5.0, 15.0, 19.7), 0.6, BAS_AISLE)
    _bas_lesenes(p, face, (5.0, 15.0), BAS_AISLE, BAS_NAVE_WALL)
    for s0, s1, spring in ((1.0, 4.0, 4.6), (5.7, 7.8, 5.0), (12.2, 14.3, 5.0), (16.0, 19.0, 4.6)):
        p.polygon(
            _ch_round(face, s0 - 0.2, s1 + 0.2, BAS_FLOOR, spring), face.tone(BAS_STONE, 1.06)
        )
        p.polygon(_ch_round(face, s0, s1, BAS_FLOOR, spring), face.tone(BAS_STONE, 0.84))
        _shadow(p, face, s0, s1, spring, spring + (s1 - s0) / 2, 0.12)
    for s in (2.5, 17.5):
        _ch_round_window(p, face, s, 0.6, 7.0, 8.2, BAS_STONE, rng)
    for k in range(3, 0, -1):
        grow = 0.34 * k
        p.polygon(
            _ch_round(face, 8.4 - grow, 11.6 + grow, BAS_FLOOR, 4.9),
            face.tone(BAS_MARBLE if k % 2 else BAS_ROSSO, 1.0 if k % 2 else 0.95),
        )
    p.polygon(_ch_round(face, 8.4, 11.6, BAS_FLOOR, 4.9), face.tone(CH_GLOOM))
    p.polygon(_ch_round(face, 8.6, 11.4, BAS_FLOOR, 4.6), face.tone((88, 64, 46)))
    for s in (9.2, 10.0, 10.8):
        _rod(p, face, (s, BAS_FLOOR + 0.1), (s, 4.4), 0.04, (60, 44, 34))
    for k in range(4):
        for col in range(3):
            s = 8.8 + col * 0.8 + 0.2
            z = 1.4 + k * 0.85
            _pane(p, face, s - 0.22, s + 0.22, z, z + 0.6, (126, 96, 62), 0.01)
    _ledge(p, face, 0.0, 20.0, 7.0, 0.16, 0.22, BAS_MARBLE)
    _ch_rose(p, face, 10.0, 11.9, 2.15, BAS_MARBLE, rng, 12, BAS_MARBLE)
    n = 9
    for k in range(n):
        a = 5.6 + (8.8 / n) * k
        b = 5.6 + (8.8 / n) * (k + 1)
        mid = (a + b) / 2
        rake = BAS_FRONT_APEX - abs(mid - 10.0) / 5.0 * (BAS_FRONT_APEX - BAS_NAVE_WALL)
        top, foot = rake - 0.55, rake - 2.0
        p.polygon(_ch_round(face, a + 0.1, b - 0.1, foot, top - (b - a) / 2), face.tone(CH_GLOOM))
        _rod(p, face, (b - 0.02, foot), (b - 0.02, top - (b - a) / 2 + 0.1), 0.09, BAS_MARBLE, 0.05)
        _ledge(p, face, a - 0.05, b + 0.05, foot, 0.12, 0.12, BAS_MARBLE)
    for (s0, z0), (s1, z1) in (
        ((0.3, BAS_AISLE + 0.0), (4.8, BAS_AISLE_TOP + 0.1)),
        ((15.2, BAS_AISLE_TOP + 0.1), (19.7, BAS_AISLE + 0.0)),
    ):
        _ch_corbels(p, face, [(s0, z0 - 0.15), (s1, z1 - 0.15)], 0.55, BAS_STONE)
    for (s0, z0), (s1, z1) in pairwise(outline[2:] + [outline[-1]]):
        if s0 == s1:
            continue
        _bar(
            p,
            face.at(s0, z0 + 0.05, 0.08),
            face.at(s1, z1 + 0.05, 0.08),
            0.36 * M,
            face.tone(BAS_MARBLE, 1.02),
        )
    _bar(
        p,
        face.at(0.0, BAS_AISLE + 0.35, 0.08),
        face.at(5.0, BAS_AISLE_TOP + 0.45, 0.08),
        0.36 * M,
        face.tone(BAS_MARBLE, 1.02),
    )
    _ch_cross(p, f, 10.0, -0.05, BAS_FRONT_APEX + 0.15, 1.6, BAS_MARBLE)


def _bas_lion(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A couchant lion of red Verona marble on a plinth, facing out of the porch, a column
    standing on its back."""
    _ch_box(p, f, (u - 0.45, u + 0.45, v - 0.8, v + 0.6), z, z + 0.3, BAS_MARBLE, 0.8)
    body = BAS_ROSSO
    _cylinder(p, f, (u, v + 0.5, z + 0.75), (u, v - 0.5, z + 0.75), 0.42, body, steps=10)
    x, y = f.at(u, v - 0.75, z + 0.95)
    q = 0.42 * M
    p.ellipse(x - q, y - q, x + q, y + q, shade(body, 0.9))
    p.blob(x - q * 0.5, y - q * 0.2, x + q * 0.3, y + q * 0.6, shade(body, 1.15))
    p.blob(x - q * 0.2, y + q * 0.1, x + q * 0.1, y + q * 0.35, (50, 30, 28))
    _rod3(
        p, f, (u - 0.25, v - 0.6, z + 0.35), (u - 0.25, v - 1.0, z + 0.35), 0.16, shade(body, 1.05)
    )


def _bas_porch(p: Painter, f: Frame, rng: random.Random) -> None:
    """The porch over the portal: two marble columns standing on couchant lions, a round arch
    of alternating red and white voussoirs, a little gabled roof of pantiles."""
    u0, u1, v0, v1 = 7.6, 12.4, -2.8, 0.0
    zc = 5.0
    for u in (8.3, 11.7):
        _bas_lion(p, f, u, -2.1, BAS_FLOOR)
    for u in (8.3, 11.7):
        _cylinder(p, f, (u, -2.1, BAS_FLOOR + 1.15), (u, -2.1, zc - 0.3), 0.2, BAS_MARBLE, steps=10)
        _ch_box(p, f, (u - 0.32, u + 0.32, -2.42, -1.78), zc - 0.3, zc, BAS_MARBLE, 0.8)
    side = Face(f, u1, v0, False)
    front = Face(f, u0, v0, True)
    width, depth = u1 - u0, v1 - v0
    span = [side.at(0, 7.2), side.at(depth, 7.2), side.at(depth, zc)]
    span += [
        side.at(
            depth / 2 + (depth / 2 - 0.3) * math.cos(t), zc + (depth / 2 - 0.3) * 0.8 * math.sin(t)
        )
        for t in np.linspace(0, math.pi, 9)
    ]
    span += [side.at(0, zc)]
    p.polygon(span, side.tone(BAS_STONE))
    _ch_roof_v(p, f, (u0, u1, v0, v1), 7.2, 1.5, BAS_TILE, "pantile", rng, eave=0.25)
    outer = [front.at(0, 7.2), front.at(width, 7.2), front.at(width, zc)]
    outer += [
        front.at(width / 2 + (width / 2 - 0.4) * math.cos(t), zc + (width / 2 - 0.4) * math.sin(t))
        for t in np.linspace(0, math.pi, 13)
    ]
    outer += [front.at(0, zc)]
    p.polygon(outer, front.tone(BAS_STONE))
    for k, t in enumerate(np.linspace(0, math.pi, 10)[:-1]):
        t1 = t + math.pi / 9
        r0, r1 = width / 2 - 0.4, width / 2 + 0.15
        c = width / 2
        quad = [
            front.at(c + r0 * math.cos(t), zc + r0 * math.sin(t), 0.03),
            front.at(c + r1 * math.cos(t), zc + r1 * math.sin(t), 0.03),
            front.at(c + r1 * math.cos(t1), zc + r1 * math.sin(t1), 0.03),
            front.at(c + r0 * math.cos(t1), zc + r0 * math.sin(t1), 0.03),
        ]
        p.polygon(quad, front.tone(BAS_ROSSO if k % 2 else BAS_MARBLE))
    _ch_gable(p, front, -0.05, width + 0.05, 7.2, 8.7, BAS_STONE)
    _bar(
        p,
        front.at(-0.1, 7.15, 0.05),
        front.at(width / 2, 8.8, 0.05),
        0.24 * M,
        front.tone(BAS_MARBLE),
    )
    _bar(
        p,
        front.at(width / 2, 8.8, 0.05),
        front.at(width + 0.1, 7.15, 0.05),
        0.24 * M,
        front.tone(BAS_MARBLE),
    )
    _ledge(p, front, -0.1, width + 0.1, 7.2, 0.14, 0.2, BAS_MARBLE)
    x, y = front.at(width / 2, 7.95)
    q = 0.35 * M
    p.ellipse(x - q, y - q, x + q, y + q, front.tone(CH_GILT, 0.9))


def _bas_steps(p: Painter, f: Frame) -> None:
    """The podium the basilica stands on before its front and a flight of five steps up to it."""
    _ch_box(p, f, (0.3, 19.7, -2.8, 0.0), 0, BAS_FLOOR, BAS_STONE, 0.8)
    top = Face(f, 0.3, -2.8, True)
    _rod(p, top, (0, BAS_FLOOR - 0.08), (19.4, BAS_FLOOR - 0.08), 0.06, shade(BAS_STONE, 1.12))
    for k in range(5):
        v0 = -2.8 - 0.38 * (k + 1)
        high = BAS_FLOOR - 0.18 * (k + 1)
        if high <= 0:
            break
        _ch_box(p, f, (2.4 - 0.2 * k, 17.6 + 0.2 * k, v0, v0 + 0.38), 0, high, BAS_STONE, 0.84)


def basilica() -> Sprite:
    """A Lombard Romanesque town basilica, 12 m across and 20 m long: a nave 15.6 m high lit by
    round-headed clerestory windows over lower aisles, walls of cream stone banded with rose-red
    brick, a front stepping down over the aisles with pilaster strips, blind arches, a wheel
    window and a dwarf gallery climbing its gable, a porch on columns standing on red marble
    lions up a flight of steps, a round apse, an octagonal lantern over the crossing with a
    gallery round its top, and a free-standing striped campanile 38 m to the gilt cross on its
    brick cone, all under terracotta pantiles; cypresses, a flagstone forecourt and people going
    in."""
    rng = random.Random(1123)
    p = Painter(56, 60, (28, 44))
    f = _ch_frame(7.0, 11.5, 0.62)
    grounds.lay_ground(
        p,
        f,
        [
            (1.4, -4.0),
            (18.6, -4.0),
            (19.0, -5.6),
            (15.0, -7.4),
            (10.0, -8.2),
            (5.0, -7.6),
            (0.6, -6.0),
        ],
        "flagstones",
        kerb=True,
        seed=11,
    )
    grounds.lay_ground(
        p,
        f,
        [(-8.4, 5.4), (-1.8, 5.4), (-0.6, 2.0), (1.0, -3.6), (-1.0, -3.0), (-8.0, 2.6)],
        "gravel",
        fray=0.6,
        seed=12,
    )
    _bas_cypress(p, f, -9.6, 13.4, 12.0, rng)
    _bas_campanile(p, f, rng)
    _bas_apse(p, f, rng)
    _bas_body(p, f, rng)
    _bas_tiburio(p, f, rng)
    _bas_front(p, f, rng)
    _bas_steps(p, f)
    _bas_porch(p, f, rng)
    _ts_person(p, f, 9.6, -1.4, CH_BLACK, legs=CH_BLACK, z=BAS_FLOOR, hat_colour=(40, 36, 34))
    _ts_person(p, f, 6.0, -5.6, (70, 84, 120), skirt=True, hat="bonnet", hat_colour=(230, 222, 200))
    _ts_person(p, f, 6.8, -5.9, (48, 48, 56), hat="top")
    _ts_person(p, f, 13.4, -6.6, (150, 70, 60), skirt=True, hat="bonnet", hat_colour=(60, 50, 44))
    _ts_person(p, f, 3.0, -7.2, (110, 96, 70), hat="cap", hat_colour=(70, 60, 50))
    _bas_cypress(p, f, -1.8, -5.2, 11.0, rng)
    _bas_cypress(p, f, 21.6, -4.4, 11.5, rng)
    return p.sprite()


# The cathedral ------------------------------------------------------------------------------
CATH_STONE: RGB = (214, 206, 188)
CATH_DEEP: RGB = (186, 178, 162)
CATH_LEAD: RGB = (128, 140, 150)
CATH_FLECHE: RGB = (104, 116, 128)
CATH_SOOT: RGB = (96, 92, 88)

CATH_LEFT_TOWER: Ground = (0.0, 7.0, 0.0, 7.0)
CATH_RIGHT_TOWER: Ground = (13.0, 20.0, 0.0, 7.0)
CATH_NAVE: Ground = (6.5, 13.5, 7.0, 36.0)
CATH_LEFT_AISLE: Ground = (1.5, 6.5, 7.0, 36.0)
CATH_RIGHT_AISLE: Ground = (13.5, 18.5, 7.0, 36.0)
CATH_TRANSEPT: Ground = (-1.0, 21.0, 25.0, 31.0)
CATH_AISLE, CATH_AISLE_TOP = 10.0, 13.0
CATH_WALL, CATH_RISE = 24.0, 7.5
CATH_TOWER_TOP = 36.0
CATH_PIERS = (11.5, 16.0, 20.5, 33.5)
CATH_BAYS = (2.25, 6.75, 11.25, 15.75, 24.3, 27.9)


def _cath_pinnacle(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z: float,
    wide: float,
    tall: float,
    stone: RGB = CATH_STONE,
) -> None:
    """A Gothic pinnacle standing on (u, v, z): a square shaft with little gablets, a tall
    pyramid set with crockets up its edges and a knob of a finial."""
    h = wide / 2
    shaft = tall * 0.38
    _ch_box(p, f, (u - h, u + h, v - h, v + h), z, z + shaft, stone, 0.78)
    for face in (Face(f, u - h, v - h, True), Face(f, u + h, v - h, False)):
        _pane(
            p,
            face,
            wide * 0.38,
            wide * 0.62,
            z + shaft * 0.3,
            z + shaft * 0.75,
            CATH_DEEP,
            0.02,
            0.7,
        )
        p.polygon(
            [
                face.at(-0.05, z + shaft),
                face.at(wide + 0.05, z + shaft),
                face.at(wide / 2, z + shaft + wide * 0.9),
            ],
            face.tone(stone, 1.04),
        )
    base = [
        (u - h, v - h, z + shaft),
        (u + h, v - h, z + shaft),
        (u + h, v + h, z + shaft),
        (u - h, v + h, z + shaft),
    ]
    apex = (u, v, z + tall)
    _ch_pyramid(p, f, base, apex, stone, 0.8)
    for corner in (base[0], base[1], base[2]):
        for k in range(1, 4):
            t = k / 4.2
            q = (
                corner[0] + (apex[0] - corner[0]) * t,
                corner[1] + (apex[1] - corner[1]) * t,
                corner[2] + (apex[2] - corner[2]) * t,
            )
            x, y = f.at(*q)
            r = wide * 0.13 * M
            p.blob(x - r, y - r, x + r, y + r, shade(stone, 1.12))
    x, y = f.at(*apex)
    r = wide * 0.16 * M
    p.blob(x - r, y - r * 1.6, x + r, y + r * 0.4, shade(stone, 1.1))


def _cath_texture(
    p: Painter, face: Face | _ChPanel, wall: Wall, z0: float, z1: float, rng: random.Random
) -> None:
    """Pale ashlar over a wall, the soot of a century settled in its upper courses."""
    _ch_texture(p, wall, z0, z1, CATH_STONE, rng, 0.55, (0.8, 1.5), 0.35, 0.06)
    _shadow(p, face, 0, wall.width, 0, 0.8, 0.14)


def _cath_window(
    p: Painter,
    face: Face | _ChPanel,
    s: float,
    wide: float,
    z0: float,
    spring: float,
    apex: float,
    rng: random.Random,
) -> None:
    """A tall traceried window: two lights under a rose in its pointed head, in a deep moulded
    surround with a hood mould."""
    _ch_lancet(p, face, s, wide, z0, spring, apex, CATH_STONE, rng, lights=2)


def _cath_parapet(
    p: Painter, face: Face | _ChPanel, s0: float, s1: float, z: float, high: float = 0.9
) -> None:
    """A pierced parapet of quatrefoils along a wall's top from `s0` to `s1`, standing at `z`."""
    _pane(p, face, s0, s1, z, z + high, CATH_STONE, 0.15, 1.06)
    n = max(1, round((s1 - s0) / 0.9))
    for k in range(n):
        c = s0 + (s1 - s0) * (k + 0.5) / n
        x, y = face.at(c, z + high / 2, 0.16)
        r = high * 0.2 * M
        p.blob(x - r, y - r, x + r, y + r, face.tone(CATH_DEEP, 0.62))
    _rod(p, face, (s0, z + high), (s1, z + high), 0.14, shade(CATH_STONE, 1.1), 0.2)


def _cath_gablet(
    p: Painter, face: Face | _ChPanel, s: float, wide: float, z: float, apex: float, o: float = 0.25
) -> None:
    """A wimperg: a steep gablet over an arch, standing out of the wall, crockets up its edges,
    a trefoil in its field and a finial on its point."""
    h = wide / 2
    p.polygon(
        [face.at(s - h, z, o), face.at(s + h, z, o), face.at(s, apex, o)],
        face.tone(CATH_STONE, 1.08),
    )
    x, y = face.at(s, z + (apex - z) * 0.38, o + 0.02)
    r = wide * 0.16 * M
    p.ellipse(x - r, y - r, x + r, y + r, face.tone(CATH_DEEP, 0.85))
    p.blob(x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55, face.tone(CATH_STONE, 1.04))
    for side in (-1, 1):
        for k in range(1, 5):
            t = k / 5
            cx, cy = face.at(s + side * h * (1 - t), z + (apex - z) * t, o + 0.05)
            q = 0.16 * M
            p.blob(cx - q, cy - q, cx + q, cy + q, face.tone(CATH_STONE, 1.16))
        _bar(
            p,
            face.at(s + side * h, z, o + 0.04),
            face.at(s, apex, o + 0.04),
            0.16 * M,
            face.tone(CATH_STONE, 1.14),
        )
    x, y = face.at(s, apex, o)
    q = 0.22 * M
    p.polygon([(x, y - 3 * q), (x + q, y - q), (x, y), (x - q, y - q)], face.tone(CATH_STONE, 1.15))


def _cath_portal(
    p: Painter,
    f: Frame,
    u0: float,
    u1: float,
    depth: float,
    spring: float,
    apex: float,
    gable: float,
    rng: random.Random,
) -> None:
    """A deep pointed portal standing out of the front: a porch of stone whose arch steps in by
    orders lined with saints, a carved tympanum, a door of oak parted by a trumeau, a wimperg
    over it and a pinnacle on each side."""
    v0 = -depth
    wide = u1 - u0
    _ch_box(p, f, (u0, u1, v0, 0.0), 0, spring + (apex - spring) + 0.6, CATH_STONE, 0.82)
    front = Face(f, u0, v0, True)
    side = Face(f, u1, v0, False)
    _cath_texture(p, side, Wall(side, depth, apex + 0.6), 0.5, apex + 0.6, rng)
    c = wide / 2
    half = wide / 2 - 0.45
    orders = 4
    for k in range(orders):
        t = k / orders
        hk = half * (1 - 0.42 * t)
        tone = 1.06 if k % 2 == 0 else 0.84
        p.polygon(
            _ch_arch(front, c - hk, c + hk, 0, spring, apex - (apex - spring) * 0.12 * k, 0.0),
            front.tone(CATH_DEEP, tone - 0.05 * k),
        )
        if k < orders - 1:
            for z in np.linspace(1.4, spring - 1.0, 3):
                for sgn in (-1, 1):
                    sx = c + sgn * (hk - 0.12)
                    x, y = front.at(sx, z)
                    q = 0.16 * M
                    p.blob(x - q, y - q * 4.6, x + q, y, front.tone(CATH_STONE, 1.08))
                    p.blob(
                        x - q * 0.7,
                        y - q * 5.6,
                        x + q * 0.7,
                        y - q * 4.3,
                        front.tone(CATH_STONE, 1.12),
                    )
    hd = half * 0.58
    zt = spring + 0.4
    p.polygon(
        _ch_arch(front, c - hd, c + hd, zt, spring + 0.3, apex - (apex - spring) * 0.45),
        front.tone(CATH_STONE, 1.0),
    )
    for row in (zt + 0.5, zt + 1.3):
        for k in range(5):
            x, y = front.at(c - hd + 0.4 + (2 * hd - 0.8) * k / 4, row)
            q = 0.13 * M
            p.blob(x - q, y - q * 3, x + q, y, front.tone(CATH_DEEP, 0.9))
    _pane(p, front, c - hd, c + hd, 0, zt, (74, 52, 38))
    for s in np.linspace(c - hd + 0.2, c + hd - 0.2, 6):
        _rod(p, front, (s, 0.05), (s, zt - 0.1), 0.03, (54, 38, 30))
    _pane(p, front, c - 0.2, c + 0.2, 0, zt, CATH_STONE, 0.05, 0.95)
    x, y = front.at(c, zt - 0.3, 0.1)
    q = 0.2 * M
    p.blob(x - q, y - q * 5, x + q, y, front.tone(CATH_STONE, 1.12))
    _ch_grime(p, front, wide, apex + 0.6, 0.1)
    _cath_gablet(p, front, c, wide + 0.2, apex - 0.2, gable)
    for s in (0.0, wide):
        _cath_pinnacle(p, f, u0 + s, v0 + 0.3, apex + 0.6, 0.7, gable - apex + 1.0)


def _cath_kings(
    p: Painter, face: Face | _ChPanel, s0: float, s1: float, z: float, rng: random.Random
) -> None:
    """The gallery of kings: a band of pointed niches across the front, a crowned king standing
    in each, under a cornice."""
    n = max(1, round((s1 - s0) / 1.15))
    _pane(p, face, s0, s1, z - 0.2, z + 2.5, CATH_STONE, 0.12, 1.04)
    for k in range(n):
        a = s0 + (s1 - s0) * k / n + 0.14
        b = s0 + (s1 - s0) * (k + 1) / n - 0.14
        p.polygon(_ch_arch(face, a, b, z, z + 1.6, z + 2.2, 0.12), face.tone(CATH_DEEP, 0.55))
        x, y = face.at((a + b) / 2, z, 0.2)
        q = 0.2 * M
        robe = shade(CATH_STONE, rng.uniform(0.95, 1.08))
        p.polygon(
            [
                (x - q * 1.2, y),
                (x + q * 1.2, y),
                (x + q * 0.8, y - q * 6),
                (x - q * 0.8, y - q * 6),
            ],
            face.tone(robe),
        )
        p.blob(x - q * 0.75, y - q * 7.4, x + q * 0.75, y - q * 5.9, face.tone(robe, 1.05))
        _pane(
            p,
            face,
            (a + b) / 2 - 0.13,
            (a + b) / 2 + 0.13,
            z + 1.55,
            z + 1.68,
            (188, 160, 96),
            0.25,
        )
    _ledge(p, face, s0 - 0.1, s1 + 0.1, z - 0.1, 0.18, 0.2, CATH_STONE)
    _ledge(p, face, s0 - 0.15, s1 + 0.15, z + 2.55, 0.25, 0.3, CATH_STONE)


def _cath_tower_buttress(
    p: Painter, f: Frame, foot: tuple[float, float], out_dir: tuple[float, float], top: float
) -> None:
    """A buttress up a corner of a west tower, stepping back in four stages, a pinnacle on its
    top."""
    _ch_buttress(p, f, foot, out_dir, 1.3, 1.5, top, CATH_STONE, 4)
    pu = foot[0] + out_dir[0] * 0.35
    pv = foot[1] + out_dir[1] * 0.35
    _cath_pinnacle(p, f, pu, pv, top - 0.2, 0.9, 5.6)


def _cath_spire(
    p: Painter, f: Frame, cu: float, cv: float, h: float, z0: float, tall: float
) -> None:
    """An openwork stone spire: an octagon of stone ribs crocketed up its edges, its faces pierced
    with rows of trefoils showing the sky dark through them, and a finial and gilt cross."""
    octagon = [
        (h * math.cos(math.radians(22.5 + 45 * k)), h * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)
    ]
    base = [(cu + a, cv + b, z0) for a, b in octagon]
    apex = (cu, cv, z0 + tall)
    _ch_pyramid(p, f, base, apex, CATH_STONE, 0.8)
    for k in range(8):
        a, b = base[k], base[(k + 1) % 8]
        n = (((a[0] + b[0]) / 2 - cu), ((a[1] + b[1]) / 2 - cv))
        if n[0] - n[1] < 0.2:
            continue
        for row in range(1, 12):
            t = row / 13
            za = z0 + tall * t
            pa = (a[0] + (apex[0] - a[0]) * t, a[1] + (apex[1] - a[1]) * t, za)
            pb = (b[0] + (apex[0] - b[0]) * t, b[1] + (apex[1] - b[1]) * t, za)
            slots = (0.25, 0.5, 0.75) if row < 5 else (0.35, 0.65) if row < 9 else (0.5,)
            for q in slots:
                mid = (pa[0] + (pb[0] - pa[0]) * q, pa[1] + (pb[1] - pa[1]) * q, za + tall * 0.012)
                x, y = f.at(*mid)
                r = (1 - t) * 0.16 * M + 0.04 * M
                p.polygon(
                    [
                        (x, y - r * 4.2),
                        (x + r, y - r * 2.6),
                        (x + r, y),
                        (x - r, y),
                        (x - r, y - r * 2.6),
                    ],
                    shade(CH_GLOOM, 1.9),
                )
            _rod3(p, f, pa, pb, 0.08, shade(CATH_STONE, 1.05 if n[0] < abs(n[1]) else 0.85))
    for k in range(8):
        a = base[k]
        if (a[0] - cu) - (a[1] - cv) < -0.3 * h:
            continue
        _rod3(p, f, a, apex, 0.14, shade(CATH_STONE, 1.12))
        for row in range(1, 10):
            t = row / 10.5
            q = (
                a[0] + (apex[0] - a[0]) * t,
                a[1] + (apex[1] - a[1]) * t,
                a[2] + (apex[2] - a[2]) * t,
            )
            x, y = f.at(*q)
            r = 0.2 * M * (1 - t * 0.6)
            p.blob(x - r, y - r * 1.4, x + r, y + r * 0.4, shade(CATH_STONE, 1.16))
    x, y = f.at(*apex)
    q = 0.32 * M
    p.blob(x - q, y - q * 1.2, x + q, y + q * 0.4, shade(CATH_STONE, 1.12))
    _ch_cross(p, f, cu, cv, z0 + tall + 0.1, 2.4, CH_GILT)


def _cath_tower(p: Painter, f: Frame, ground: Ground, right: bool, rng: random.Random) -> None:
    """A west tower: four stages of pale ashlar up corner buttresses, a portal at its foot, tall
    blind arcading, a belfry of two tall louvred lancets under wimpergs, a pierced parapet with
    pinnacles at its corners and the openwork spire."""
    u0, u1, v0, v1 = ground
    top = CATH_TOWER_TOP
    wide, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, ground, 0, top, CATH_STONE, None)
    faces = [(lit, wide)] + ([(side, deep)] if right else [])
    for face, long in faces:
        _cath_texture(p, face, Wall(face, long, top), 0.5, top, rng)
        for z in (13.6, 24.0):
            _ledge(p, face, -0.05, long + 0.05, z, 0.2, 0.3, CATH_STONE)
        for s in (long * 0.3, long * 0.7):
            _ch_lancet(p, face, s, 1.4, 14.6, 20.2, 22.8, CATH_STONE, rng)
        for s in (long * 0.3, long * 0.7):
            h = 0.85
            p.polygon(
                _ch_arch(face, s - h - 0.18, s + h + 0.18, 25.0, 31.6, 33.6),
                face.tone(CATH_STONE, 1.08),
            )
            p.polygon(_ch_arch(face, s - h, s + h, 25.2, 31.6, 33.3), face.tone(CH_GLOOM))
            for z in np.arange(25.6, 31.4, 0.42):
                _rod(p, face, (s - h + 0.08, z), (s + h - 0.08, z + 0.16), 0.12, (116, 112, 104))
            _rod(p, face, (s, 25.2), (s, 31.8), 0.12, CATH_STONE)
            _cath_gablet(p, face, s, 2.2, 32.6, 35.6, 0.15)
        _cath_parapet(p, face, -0.2, long + 0.2, top)
        _ch_grime(p, face, long, top, 0.1)
    if not right:
        _cath_texture(p, side, Wall(side, deep, top), CATH_WALL, top, rng)
        for s in (deep * 0.3, deep * 0.7):
            p.polygon(_ch_arch(side, s - 0.85, s + 0.85, 25.2, 31.6, 33.3), side.tone(CH_GLOOM))
        _cath_parapet(p, side, -0.2, deep + 0.2, top)
    for foot, out in (
        ((u0, v0 + 0.8), (-1.0, 0.0)),
        ((u0 + 0.8, v0), (0.0, -1.0)),
        ((u1 - 0.8, v0), (0.0, -1.0)),
    ):
        if foot[0] < u0 + 0.1 and out[0] < 0:
            continue
        _cath_tower_buttress(p, f, foot, out, top - 1.0)
    if right:
        for foot in ((u1, v0 + 0.8), (u1, v1 - 0.8)):
            _cath_tower_buttress(p, f, foot, (1.0, 0.0), top - 1.0)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    for du, dv in ((-1, 1), (-1, -1), (1, 1), (1, -1)):
        if (du, dv) == (-1, 1):
            continue
        _cath_pinnacle(
            p, f, cu + du * (wide / 2 - 0.5), cv + dv * (deep / 2 - 0.5), top + 0.9, 1.0, 7.0
        )
    _cath_spire(p, f, cu, cv, 2.9, top + 0.5, 21.5)


def _cath_front(p: Painter, f: Frame, rng: random.Random) -> None:
    """The middle of the west front between the towers: the great rose in a square of tracery,
    the gallery of kings and the gable of the nave over them with a pierced parapet."""
    face = Face(f, 7.0, 0.0, True)
    wide = 6.0
    top = CATH_WALL
    p.polygon(
        [face.at(0, 0), face.at(wide, 0), face.at(wide, top), face.at(0, top)],
        face.tone(CATH_STONE),
    )
    _cath_texture(p, face, Wall(face, wide, top), 0.5, top, rng)
    _ledge(p, face, -0.05, wide + 0.05, 13.6, 0.2, 0.3, CATH_STONE)
    _pane(p, face, 0.2, wide - 0.2, 14.0, 20.8, CATH_DEEP, 0.0, 0.9)
    _ch_rose(p, face, wide / 2, 17.4, 2.55, CATH_STONE, rng, 16, shade(CATH_STONE, 1.08))
    _ch_gable(p, face, 0.0, wide, top - 0.02, top + CATH_RISE + 0.4, CATH_STONE)
    gw = Wall(face, wide, top, top + CATH_RISE + 0.4)
    _cath_texture(p, face, gw, top, top + CATH_RISE + 0.4, rng)
    for s in (2.0, 3.0, 4.0):
        _ch_lancet(
            p,
            face,
            s,
            0.55,
            top + 1.0,
            top + 2.6 + (1.2 if s == 3.0 else 0),
            top + 3.2 + (1.2 if s == 3.0 else 0),
            CATH_STONE,
            rng,
            hood=False,
        )
    _ch_coping(p, face, 0.0, wide, top, top + CATH_RISE + 0.4, CATH_STONE)
    x, y = face.at(wide / 2, top + CATH_RISE + 0.9)
    q = 0.22 * M
    p.blob(x - q, y - q * 5, x + q, y, face.tone(CATH_STONE, 1.1))


def _cath_kings_band(p: Painter, f: Frame, rng: random.Random) -> None:
    """The gallery of kings right across the west front, over the rose and the towers' windows."""
    _cath_kings(p, Face(f, 0.0, 0.0, True), 0.4, 19.6, 21.0, rng)


def _cath_flyer(
    p: Painter, f: Frame, v: float, u_wall: float, u_pier: float, z_pier: float, z_wall: float
) -> None:
    """A flying buttress in the plane of `v`: a half arch springing deep from the top of a pier
    at `u_pier` and leaping over the aisle roof to the clerestory wall at `u_wall`, its back
    sloping up to the wall with crockets along it."""
    t = 0.6
    low = z_pier - 3.6
    arc = [
        (u_wall + (u_pier - u_wall) * math.cos(a), low + (z_wall - 0.9 - low) * math.sin(a))
        for a in np.linspace(0, math.pi / 2, 10)
    ]
    front = [(u_pier, v - t / 2, z_pier), (u_wall, v - t / 2, z_wall)] + [
        (a, v - t / 2, z) for a, z in arc[::-1]
    ]
    top = [
        (u_pier, v - t / 2, z_pier),
        (u_wall, v - t / 2, z_wall),
        (u_wall, v + t / 2, z_wall),
        (u_pier, v + t / 2, z_pier),
    ]
    _face(p, f, top, CATH_STONE, 0.8, 0.92)
    _face(p, f, front, CATH_STONE, 0.75, 0.9)
    for k in range(1, 6):
        q = k / 6
        a = (u_pier + (u_wall - u_pier) * q, v - t / 2, z_pier + (z_wall - z_pier) * q)
        x, y = f.at(*a)
        r = 0.12 * M
        p.blob(x - r, y - r * 1.6, x + r, y + r * 0.3, shade(CATH_STONE, 1.05))


def _cath_pier(p: Painter, f: Frame, u0: float, u1: float, v: float, top: float) -> None:
    """A buttress pier outside an aisle, stepping back up to the foot of its flyer, a tall
    pinnacle on its outer end."""
    out_dir = (1.0, 0.0) if u1 > u0 else (-1.0, 0.0)
    _ch_buttress(
        p,
        f,
        (min(u0, u1) if u1 > u0 else max(u0, u1), v),
        out_dir,
        1.2,
        abs(u1 - u0),
        top,
        CATH_STONE,
        3,
    )
    pu = u0 + (u1 - u0) * 0.62
    _cath_pinnacle(p, f, pu, v, top - 0.6, 0.8, 5.6)


def _cath_back(p: Painter, f: Frame, rng: random.Random) -> None:
    """What stands behind the west towers on the left and at the east: the left piers, aisle
    roof and flyers, the choir's apse and the transept with a rose in its gable."""
    nu0 = CATH_NAVE[0]
    for v in CATH_PIERS:
        _cath_pier(p, f, 1.5, -0.6, v, 18.6)
    _ch_lean_to(p, f, CATH_LEFT_AISLE, CATH_AISLE, CATH_AISLE_TOP, CATH_LEAD, "seam", rng, 1)
    for v in CATH_PIERS:
        _cath_flyer(p, f, v, nu0, -0.1, 17.8, 21.2)
    _cath_apse(p, f, rng)
    tu0, tu1, tv0, tv1 = CATH_TRANSEPT
    tlit, tside = _hall(p, f, CATH_TRANSEPT, 0, CATH_WALL, CATH_STONE, None)
    _cath_texture(p, tlit, Wall(tlit, tu1 - tu0, CATH_WALL), 0.5, CATH_WALL, rng)
    apex = CATH_WALL + CATH_RISE + 0.4
    _ch_gable(p, tside, 0, tv1 - tv0, CATH_WALL - 0.02, apex, CATH_STONE)
    deep_t = tv1 - tv0
    _cath_texture(p, tside, Wall(tside, deep_t, CATH_WALL, apex), 0.5, apex, rng)
    for s in (1.0, 20.5):
        _cath_window(p, tlit, s, 1.6, 14.4, 20.6, 22.6, rng)
    _ch_rose(p, tside, deep_t / 2, 17.6, 2.3, CATH_STONE, rng, 12)
    _ch_lancet(p, tside, deep_t / 2, 1.0, 24.6, 27.0, 28.4, CATH_STONE, rng, hood=False)
    for s in (deep_t / 2 - 1.3, deep_t / 2 + 1.3):
        _ch_lancet(p, tside, s, 0.9, 4.4, 9.6, 11.4, CATH_STONE, rng)
    _ch_doorway(p, tside, deep_t / 2, 1.2, 2.6, 3.6, CATH_STONE, (74, 52, 38), 3)
    _ch_grime(p, tside, deep_t, CATH_WALL, 0.1)
    for s in (0.2, deep_t - 0.2):
        _ch_buttress(p, f, (tu1, tv0 + s), (1.0, 0.0), 1.1, 1.4, 21.0, CATH_STONE, 4)
    _ch_roof_u(p, f, CATH_TRANSEPT, CATH_WALL, CATH_RISE, CATH_LEAD, "seam", rng)
    _ch_coping(p, tside, 0, deep_t, CATH_WALL, apex, CATH_STONE)
    _cath_parapet(p, tlit, 0, tu1 - tu0, CATH_WALL - 0.1, 0.8)


def _cath_nave(p: Painter, f: Frame, rng: random.Random) -> None:
    """The nave: a clerestory of tall traceried windows over the right aisle under a pierced
    parapet and a steep lead roof running from the front to the apse."""
    nu0, nu1, nv0, nv1 = CATH_NAVE
    _nlit, nside = _hall(p, f, CATH_NAVE, 0, CATH_WALL, CATH_STONE, None)
    deep = nv1 - nv0
    _cath_texture(p, nside, Wall(nside, deep, CATH_WALL), CATH_AISLE_TOP, CATH_WALL, rng)
    for s in CATH_BAYS:
        _cath_window(p, nside, s, 2.4, 14.2, 20.4, 22.8, rng)
    _cath_parapet(p, nside, 0, deep, CATH_WALL - 0.1, 0.8)
    roof = _ch_roof_v(p, f, (nu0, nu1, 0.0, nv1), CATH_WALL, CATH_RISE, CATH_LEAD, "seam", rng)
    _ch_weathered(p, f, roof, (92, 104, 110), rng, 14, 0.9)


def _cath_right(p: Painter, f: Frame, rng: random.Random) -> None:
    """The right aisle with its windows and parapet, its piers and flying buttresses, and the
    flèche over the crossing."""
    nu1 = CATH_NAVE[1]
    _au0, au1, av0, av1 = CATH_RIGHT_AISLE
    _alit, aside = _hall(p, f, CATH_RIGHT_AISLE, 0, CATH_AISLE, CATH_STONE, None)
    adeep = av1 - av0
    _cath_texture(p, aside, Wall(aside, adeep, CATH_AISLE), 0.5, CATH_AISLE, rng)
    for s in CATH_BAYS:
        _cath_window(p, aside, s, 2.0, 2.4, 6.9, 8.6, rng)
    _ch_grime(p, aside, adeep, CATH_AISLE, 0.12)
    _cath_parapet(p, aside, 0, adeep, CATH_AISLE - 0.1, 0.7)
    _ch_lean_to(p, f, CATH_RIGHT_AISLE, CATH_AISLE, CATH_AISLE_TOP, CATH_LEAD, "seam", rng, -1)
    for v in sorted(CATH_PIERS, reverse=True):
        _cath_pier(p, f, au1, au1 + 2.0, v, 18.6)
        _cath_flyer(p, f, v, nu1, au1 + 1.0, 17.8, 21.2)
    _cath_fleche(p, f, (CATH_NAVE[0] + nu1) / 2, (CATH_TRANSEPT[2] + CATH_TRANSEPT[3]) / 2)


def _cath_apse(p: Painter, f: Frame, rng: random.Random) -> None:
    """The east end: a five-sided apse of tall windows closing the choir, under a lead roof."""
    cu, cv, r = 10.0, 36.0, 3.6
    high = CATH_WALL
    angles = [math.radians(a) for a in (0, 45, 90, 135, 180)]
    pts = [(cu + r * math.cos(a), cv + r * math.sin(a)) for a in angles]
    for a, b in pairwise(pts):
        panel = _ChPanel(f, a, b)
        if not panel.seen:
            continue
        p.polygon(
            [
                panel.at(0, 0),
                panel.at(panel.long, 0),
                panel.at(panel.long, high),
                panel.at(0, high),
            ],
            panel.tone(CATH_STONE),
        )
        _cath_window(p, panel, panel.long / 2, 1.6, 12.0, 20.0, 22.4, rng)
    _ch_pyramid(p, f, [(x, y, high) for x, y in pts], (cu, cv, high + CATH_RISE), CATH_LEAD, 0.8)


def _cath_fleche(p: Painter, f: Frame, cu: float, cv: float) -> None:
    """The flèche over the crossing: a slender lead spire on an open octagonal lantern ringed by
    little pinnacles, with a gilt cockerel's cross on its point."""
    z0 = CATH_WALL + CATH_RISE - 0.6
    _cylinder(p, f, (cu, cv, z0), (cu, cv, z0 + 4.2), 1.6, CATH_FLECHE, steps=8)
    for k in range(8):
        t = math.radians(22.5 + 45 * k)
        if math.cos(t) - math.sin(t) < 0:
            continue
        x, y = f.at(cu + 1.62 * math.cos(t), cv + 1.62 * math.sin(t), z0 + 3.6)
        _bar(p, (x, y), (x, y + 2.6 * M), 0.28 * M, CH_GLOOM)
    for k in range(4):
        t = math.radians(45 + 90 * k)
        _cath_pinnacle(
            p, f, cu + 1.9 * math.cos(t), cv + 1.9 * math.sin(t), z0 + 2.4, 0.5, 4.0, CATH_FLECHE
        )
    _cylinder(p, f, (cu, cv, z0 + 4.2), (cu, cv, z0 + 19.0), 1.7, CATH_FLECHE, r1=0.0, steps=8)
    _ch_cross(p, f, cu, cv, z0 + 18.8, 2.0, CH_GILT)


def cathedral() -> Sprite:
    """A High Gothic cathedral of pale weathered stone, 12 m across its transepts and 22 m long:
    two west towers with corner buttresses, belfries of tall louvred lancets under wimpergs and
    openwork spires ringed by pinnacles, 60 m to their gilt crosses; between them a great rose
    over a gallery of kings and three deep pointed portals lined with saints under crocketed
    gablets; a long nave of tall traceried windows under a lead roof held up by flying buttresses
    on pinnacled piers, transepts with a rose in their gable, a crossing flèche of lead, and
    flagstones before the portals with people going in."""
    rng = random.Random(1248)
    p = Painter(62, 92, (31, 70))
    f = _ch_frame(10.0, 14.0, 0.55)
    grounds.lay_ground(
        p,
        f,
        [
            (-0.6, -2.0),
            (20.6, -2.0),
            (21.4, -4.4),
            (17.0, -7.2),
            (10.0, -8.0),
            (3.0, -7.2),
            (-1.2, -4.4),
        ],
        "flagstones",
        kerb=True,
        seed=21,
    )
    _cath_back(p, f, rng)
    _cath_tower(p, f, CATH_LEFT_TOWER, False, rng)
    _cath_nave(p, f, rng)
    _cath_front(p, f, rng)
    _cath_right(p, f, rng)
    _cath_tower(p, f, CATH_RIGHT_TOWER, True, rng)
    _cath_kings_band(p, f, rng)
    _cath_portal(p, f, 1.2, 5.8, 1.6, 5.6, 8.6, 11.4, rng)
    _cath_portal(p, f, 7.4, 12.6, 2.4, 6.8, 10.4, 13.6, rng)
    _cath_portal(p, f, 14.2, 18.8, 1.6, 5.6, 8.6, 11.4, rng)
    for k in range(4):
        _ch_box(
            p,
            f,
            (6.6 - 0.3 * k, 13.4 + 0.3 * k, -2.4 - 0.4 * (k + 1), -2.4 - 0.4 * k),
            0,
            0.72 - 0.18 * k,
            CATH_STONE,
            0.84,
        )
    _ts_person(p, f, 9.0, -4.6, (60, 64, 80), hat="top")
    _ts_person(p, f, 9.7, -5.0, (120, 60, 70), skirt=True, hat="bonnet", hat_colour=(220, 210, 190))
    _ts_person(p, f, 3.2, -3.6, CH_BLACK, legs=CH_BLACK, hat_colour=(40, 36, 34))
    _ts_person(p, f, 15.6, -5.4, (90, 96, 70), hat="bowler", hat_colour=(52, 44, 38))
    _ts_person(p, f, 12.4, -6.6, (70, 86, 120), skirt=True, hat="bonnet", hat_colour=(70, 60, 80))
    return p.sprite()


# St Peter's ---------------------------------------------------------------------------------
STP_TRAVERTINE: RGB = (232, 220, 192)
STP_LEAD: RGB = (112, 126, 140)
STP_RIB: RGB = (228, 218, 196)
STP_GRANITE: RGB = (184, 156, 140)
STP_WATER: RGB = (126, 158, 176)
STP_BRONZE: RGB = (92, 84, 64)
STP_WINDOW: RGB = (70, 66, 64)

STP_FRONT: Ground = (3.0, 23.0, 0.0, 3.0)
STP_NAVE: Ground = (6.0, 20.0, 3.0, 9.0)
STP_BODY: Ground = (3.0, 23.0, 9.0, 23.0)
STP_DOME = (13.0, 16.0)
STP_FLOOR = 0.9
STP_ORDER = 12.6
STP_ATTIC = 17.0
STP_BODY_WALL = 15.0
STP_PIAZZA = (13.0, -9.6, 11.2, 6.6)


def _stp_statue(
    p: Painter, f: Frame, u: float, v: float, z: float, tall: float, rng: random.Random
) -> None:
    """A statue of a saint in travertine standing at (u, v, z), robed, one arm raised."""
    x, y = f.at(u, v, z)
    q = tall * M
    stone = shade(STP_TRAVERTINE, rng.uniform(0.94, 1.06))
    p.polygon(
        [
            (x - q * 0.16, y),
            (x + q * 0.16, y),
            (x + q * 0.11, y - q * 0.72),
            (x - q * 0.11, y - q * 0.72),
        ],
        stone,
    )
    p.polygon(
        [
            (x + q * 0.02, y),
            (x + q * 0.16, y),
            (x + q * 0.11, y - q * 0.72),
            (x + q * 0.02, y - q * 0.72),
        ],
        shade(stone, 0.8),
    )
    p.blob(x - q * 0.08, y - q * 0.92, x + q * 0.08, y - q * 0.72, stone)
    side = rng.choice((-1, 1))
    _bar(
        p,
        (x + side * q * 0.1, y - q * 0.62),
        (x + side * q * 0.22, y - q * 0.86),
        q * 0.06,
        shade(stone, 0.92),
    )


def _stp_column(
    p: Painter, face: Face | _ChPanel, s: float, z0: float, z1: float, r: float, o: float = 0.0
) -> None:
    """A giant engaged column of travertine on a wall: its round shaft lit on the left and
    shaded on the right, fluted, on a base, under a Corinthian capital."""
    lit, mid, dark = (
        face.tone(STP_TRAVERTINE, 1.1),
        face.tone(STP_TRAVERTINE, 0.98),
        face.tone(STP_TRAVERTINE, 0.76),
    )
    _pane(p, face, s - r, s + r, z0 + 0.4, z1 - 0.7, STP_TRAVERTINE, o + r * 0.6, 0.98)
    _rod(p, face, (s - r * 0.55, z0 + 0.4), (s - r * 0.55, z1 - 0.7), r * 0.7, lit, o + r)
    _rod(p, face, (s + r * 0.6, z0 + 0.4), (s + r * 0.6, z1 - 0.7), r * 0.6, dark, o + r)
    for k in (-0.2, 0.2):
        _rod(
            p,
            face,
            (s + k * r, z0 + 0.5),
            (s + k * r, z1 - 0.8),
            0.04,
            shade(mid, 0.86),
            o + r * 1.1,
        )
    _pane(p, face, s - r * 1.3, s + r * 1.3, z0, z0 + 0.45, STP_TRAVERTINE, o + r * 0.8, 1.04)
    _pane(p, face, s - r * 1.35, s + r * 1.35, z1 - 0.75, z1, STP_TRAVERTINE, o + r * 0.9, 1.08)
    _rod(
        p,
        face,
        (s - r * 1.2, z1 - 0.4),
        (s + r * 1.2, z1 - 0.4),
        0.08,
        shade(STP_TRAVERTINE, 0.78),
        o + r * 1.0,
    )


def _stp_inscription(
    p: Painter, face: Face | _ChPanel, s0: float, s1: float, z: float, rng: random.Random
) -> None:
    """A line of dark capitals cut into a frieze, too small to read."""
    s = s0
    while s < s1 - 0.2:
        w = rng.uniform(0.16, 0.3)
        if rng.random() < 0.85:
            _pane(p, face, s, s + w, z, z + 0.32, (80, 70, 58), 0.02)
        s += w + rng.uniform(0.08, 0.2) + (0.3 if rng.random() < 0.12 else 0)


def _stp_front(p: Painter, f: Frame, rng: random.Random) -> None:
    """The front: a giant order of columns and pilasters on travertine, doors and arches under
    windows between them, the Loggia of the Blessings in the middle under a pediment, the
    inscription along the frieze, an attic with clocks at its ends, a balustrade crowned with
    statues of Christ and the apostles."""
    u0, u1, v0, v1 = STP_FRONT
    wide = u1 - u0
    lit, side = _hall(p, f, STP_FRONT, 0, STP_ATTIC, STP_TRAVERTINE, None)
    _ch_texture(
        p,
        Wall(lit, wide, STP_ATTIC),
        STP_FLOOR,
        STP_ATTIC,
        STP_TRAVERTINE,
        rng,
        0.6,
        (0.9, 1.6),
        0.3,
        0.05,
    )
    _ch_texture(
        p,
        Wall(side, v1 - v0, STP_ATTIC),
        STP_FLOOR,
        STP_ATTIC,
        STP_TRAVERTINE,
        rng,
        0.6,
        (0.9, 1.6),
        0.3,
        0.05,
    )
    cols = (2.2, 4.6, 15.4, 17.8)
    for s0, s1 in ((0.5, 1.9), (18.1, 19.5)):
        p.polygon(_ch_round(lit, s0, s1, STP_FLOOR, 6.6), lit.tone(CH_GLOOM))
        _shadow(p, lit, s0, s1, 4.0, 7.3, 0.2)
    for a, b in ((2.2, 4.6), (4.6, 6.8), (13.2, 15.4), (15.4, 17.8)):
        c = (a + b) / 2
        p.polygon(_ch_round(lit, c - 0.65, c + 0.65, STP_FLOOR, 4.6), lit.tone(CH_GLOOM))
        _pane(p, lit, c - 0.6, c + 0.6, 7.2, 9.6, STP_WINDOW)
        p.polygon(
            [lit.at(c - 0.85, 9.8), lit.at(c + 0.85, 9.8), lit.at(c, 10.5)],
            lit.tone(STP_TRAVERTINE, 1.1),
        )
        _ledge(p, lit, c - 0.8, c + 0.8, 7.2, 0.14, 0.14, STP_TRAVERTINE)
    for s in (0.25, 19.75):
        _pane(p, lit, s - 0.3, s + 0.3, STP_FLOOR, STP_ORDER, STP_TRAVERTINE, 0.1, 1.06)
    for s in cols:
        _stp_column(p, lit, s, STP_FLOOR + 0.6, STP_ORDER, 0.42)
    _pane(p, lit, 0, wide, STP_ORDER, STP_ORDER + 1.4, STP_TRAVERTINE, 0.25, 1.04)
    _stp_inscription(p, lit, 0.6, 19.4, STP_ORDER + 0.5, rng)
    _ledge(p, lit, -0.2, wide + 0.2, STP_ORDER + 1.6, 0.4, 0.3, STP_TRAVERTINE)
    for s in (1.6, 4.0, 6.0, 14.0, 16.0, 18.4):
        _pane(p, lit, s - 0.4, s + 0.4, 14.7, 15.9, STP_WINDOW)
    for s in (0.9, 19.1):
        _stp_clock(p, lit, s, 15.6, 0.62)
    _ledge(p, lit, -0.15, wide + 0.15, STP_ATTIC - 0.1, 0.3, 0.3, STP_TRAVERTINE)
    for s in np.linspace(0.2, wide - 0.2, 40):
        _rod(p, lit, (s, STP_ATTIC), (s, STP_ATTIC + 0.75), 0.12, shade(STP_TRAVERTINE, 1.06), 0.1)
    _rod(p, lit, (0, STP_ATTIC + 0.8), (wide, STP_ATTIC + 0.8), 0.2, STP_TRAVERTINE, 0.12)
    _ch_grime(p, lit, wide, STP_ATTIC, 0.08)


def _stp_clock(p: Painter, face: Face | _ChPanel, s: float, z: float, r: float) -> None:
    """A clock dial of white enamel in a travertine frame, with black hands."""
    ring = [
        face.at(s + r * 1.25 * math.cos(t), z + r * 1.25 * math.sin(t), 0.05)
        for t in np.linspace(0, 2 * math.pi, 21)
    ]
    p.polygon(ring, face.tone(STP_TRAVERTINE, 1.12))
    ring = [
        face.at(s + r * math.cos(t), z + r * math.sin(t), 0.06)
        for t in np.linspace(0, 2 * math.pi, 21)
    ]
    p.polygon(ring, face.tone((244, 242, 234)))
    _rod(p, face, (s, z), (s, z + r * 0.75), 0.06, CH_BLACK, 0.07)
    _rod(p, face, (s, z), (s + r * 0.45, z - r * 0.2), 0.08, CH_BLACK, 0.07)


def _stp_centre(p: Painter, f: Frame, rng: random.Random) -> None:
    """The middle of the front standing forward: four giant columns, the great door and the
    Loggia of the Blessings over it, and the pediment."""
    u0, u1, v0, v1 = 9.6, 16.4, -0.8, 0.0
    wide = u1 - u0
    lit, _side = _hall(p, f, (u0, u1, v0, v1), 0, STP_ATTIC, STP_TRAVERTINE, None)
    _ch_texture(
        p,
        Wall(lit, wide, STP_ATTIC),
        STP_FLOOR,
        STP_ATTIC,
        STP_TRAVERTINE,
        rng,
        0.6,
        (0.9, 1.6),
        0.3,
        0.05,
    )
    c = wide / 2
    p.polygon(_ch_round(lit, c - 0.9, c + 0.9, STP_FLOOR, 4.9), lit.tone(CH_GLOOM))
    _pane(p, lit, c - 0.75, c + 0.75, STP_FLOOR, 4.7, STP_BRONZE)
    for k in range(3):
        _pane(
            p,
            lit,
            c - 0.6,
            c + 0.6,
            STP_FLOOR + 0.3 + k * 1.2,
            STP_FLOOR + 1.2 + k * 1.2,
            STP_BRONZE,
            0.01,
            1.25,
        )
    p.polygon(_ch_round(lit, c - 0.95, c + 0.95, 7.2, 9.7), lit.tone(CH_GLOOM))
    for s in np.linspace(c - 1.0, c + 1.0, 9):
        _rod(p, lit, (s, 7.2), (s, 7.85), 0.09, STP_TRAVERTINE, 0.25)
    _pane(p, lit, c - 1.1, c + 1.1, 7.85, 8.0, STP_TRAVERTINE, 0.28, 1.1)
    _pane(p, lit, c - 1.2, c + 1.2, 6.8, 7.2, STP_TRAVERTINE, 0.3, 1.0)
    for s in (0.55, 2.0, 4.8, 6.25):
        _stp_column(p, lit, s, STP_FLOOR + 0.6, STP_ORDER, 0.44)
    _pane(p, lit, 0, wide, STP_ORDER, STP_ORDER + 1.4, STP_TRAVERTINE, 0.25, 1.04)
    _stp_inscription(p, lit, 0.3, wide - 0.3, STP_ORDER + 0.5, rng)
    _ledge(p, lit, -0.25, wide + 0.25, STP_ORDER + 1.6, 0.45, 0.3, STP_TRAVERTINE)
    z = STP_ORDER + 1.6
    p.polygon(
        [lit.at(-0.3, z, 0.3), lit.at(wide + 0.3, z, 0.3), lit.at(c, z + 2.3, 0.3)],
        lit.tone(STP_TRAVERTINE, 1.08),
    )
    p.polygon(
        [
            lit.at(0.5, z + 0.25, 0.32),
            lit.at(wide - 0.5, z + 0.25, 0.32),
            lit.at(c, z + 1.75, 0.32),
        ],
        lit.tone(STP_TRAVERTINE, 0.9),
    )
    _bar(p, lit.at(-0.4, z, 0.4), lit.at(c, z + 2.45, 0.4), 0.3 * M, lit.tone(STP_TRAVERTINE, 1.14))
    _bar(
        p,
        lit.at(c, z + 2.45, 0.4),
        lit.at(wide + 0.4, z, 0.4),
        0.3 * M,
        lit.tone(STP_TRAVERTINE, 1.02),
    )
    for s in np.linspace(0.2, wide - 0.2, 14):
        _rod(p, lit, (s, STP_ATTIC), (s, STP_ATTIC + 0.75), 0.12, shade(STP_TRAVERTINE, 1.06), 0.1)
    _rod(p, lit, (0, STP_ATTIC + 0.8), (wide, STP_ATTIC + 0.8), 0.2, STP_TRAVERTINE, 0.12)


def _stp_round(
    p: Painter,
    f: Frame,
    cu: float,
    cv: float,
    z0: float,
    profile: list[tuple[float, float]],
    colour: RGB,
    steps: int = 32,
) -> None:
    """A round body standing on (cu, cv, z0), `profile` giving its radius at each height."""
    for (h0, r0), (h1, r1) in pairwise(profile):
        if h1 - h0 <= 1e-9:
            continue
        _cylinder(
            p, f, (cu, cv, z0 + h0), (cu, cv, z0 + h1), r0, colour, r1=r1, steps=steps, gloss=0.1
        )


def _stp_seen(theta: float, phi: float = 0.0) -> float:
    """How squarely a point of a round body facing `theta` round and `phi` up faces the viewer."""
    return math.cos(phi) * (math.cos(theta) - math.sin(theta)) + math.sin(phi)


def _stp_dome_profile(radius: float, high: float) -> list[tuple[float, float]]:
    """Heights and radii up a raised dome, a little pointed like Michelangelo's, to the ring its
    lantern stands on."""
    pts = []
    for k in range(15):
        t = k / 14
        h = high * t
        r = radius * (1 - t**2.1) ** 0.62
        pts.append((h, max(r, radius * 0.27)))
    return pts


def _stp_dome(p: Painter, f: Frame, rng: random.Random) -> None:
    """The great dome: a drum of travertine ringed by sixteen buttresses of paired columns with
    pedimented windows between them, an attic, the ribbed lead dome raised high over it with
    three tiers of lucarnes between its ribs, and the lantern of paired columns with its little
    cupola, gilt ball and cross."""
    cu, cv = STP_DOME
    z0 = STP_BODY_WALL
    rd = 7.4
    _stp_round(p, f, cu, cv, z0 - 0.4, [(0, rd + 1.0), (1.4, rd + 1.0)], STP_TRAVERTINE)
    zd0, zd1 = z0 + 1.0, z0 + 11.4
    _stp_round(p, f, cu, cv, zd0, [(0, rd), (zd1 - zd0, rd)], STP_TRAVERTINE, 40)
    for k in range(16):
        th = math.radians(22.5 * k + 11.25)
        if _stp_seen(th) < 0.12:
            continue
        tone = _tone((math.cos(th), math.sin(th), 0.0))
        corners = []
        for dt, z in (
            (-0.055, zd0 + 2.2),
            (0.055, zd0 + 2.2),
            (0.055, zd0 + 6.8),
            (-0.055, zd0 + 6.8),
        ):
            corners.append(
                f.at(cu + (rd + 0.02) * math.cos(th + dt), cv + (rd + 0.02) * math.sin(th + dt), z)
            )
        p.polygon(corners, shade(CH_GLOOM, 1.25))
        zp = zd0 + 7.0
        peak = 0.9 if k % 2 else 0.55
        top = [
            f.at(
                cu + (rd + 0.1) * math.cos(th + dt),
                cv + (rd + 0.1) * math.sin(th + dt),
                zp + (peak if dt == 0 else 0),
            )
            for dt in (-0.08, 0.0, 0.08)
        ]
        p.polygon(
            top
            + [
                f.at(
                    cu + (rd + 0.1) * math.cos(th + 0.08),
                    cv + (rd + 0.1) * math.sin(th + 0.08),
                    zp - 0.15,
                ),
                f.at(
                    cu + (rd + 0.1) * math.cos(th - 0.08),
                    cv + (rd + 0.1) * math.sin(th - 0.08),
                    zp - 0.15,
                ),
            ],
            shade(STP_TRAVERTINE, tone * 1.1),
        )
        small = [
            f.at(cu + (rd + 0.02) * math.cos(th + dt), cv + (rd + 0.02) * math.sin(th + dt), z)
            for dt, z in (
                (-0.035, zd0 + 8.4),
                (0.035, zd0 + 8.4),
                (0.035, zd0 + 9.4),
                (-0.035, zd0 + 9.4),
            )
        ]
        p.polygon(small, shade(CH_GLOOM, 1.35))
    for k in range(16):
        th = math.radians(22.5 * k)
        if _stp_seen(th) < -0.05:
            continue
        tone = _tone((math.cos(th), math.sin(th), 0.0))
        for dt in (-0.05, 0.05):
            a = (cu + (rd + 0.8) * math.cos(th + dt), cv + (rd + 0.8) * math.sin(th + dt))
            _rod3(p, f, (*a, zd0), (*a, zd1 - 0.7), 0.6, shade(STP_TRAVERTINE, tone * 1.06))
            _rod3(
                p,
                f,
                (a[0] - 0.1, a[1] + 0.1, zd0 + 0.3),
                (a[0] - 0.1, a[1] + 0.1, zd1 - 0.9),
                0.16,
                shade(STP_TRAVERTINE, tone * 1.2),
            )
        b = (cu + (rd + 0.85) * math.cos(th), cv + (rd + 0.85) * math.sin(th))
        _ch_box(
            p, f, (b[0] - 0.8, b[0] + 0.8, b[1] - 0.8, b[1] + 0.8), zd1 - 0.7, zd1, STP_TRAVERTINE
        )
    _stp_round(p, f, cu, cv, zd1, [(0, rd + 1.3), (1.1, rd + 1.3)], STP_TRAVERTINE, 40)
    za = zd1 + 1.1
    _stp_round(
        p, f, cu, cv, za, [(0, rd + 0.45), (1.7, rd + 0.45)], shade(STP_TRAVERTINE, 0.96), 40
    )
    for k in range(16):
        th = math.radians(22.5 * k + 11.25)
        if _stp_seen(th) > 0.15:
            x, y = f.at(cu + (rd + 0.47) * math.cos(th), cv + (rd + 0.47) * math.sin(th), za + 0.85)
            q = 0.3 * M
            p.blob(x - q, y - q * 0.7, x + q, y + q * 0.7, shade(STP_TRAVERTINE, 0.7))
    zb = za + 1.7
    _stp_round(p, f, cu, cv, zb, [(0, rd + 0.75), (0.4, rd + 0.75)], STP_TRAVERTINE, 40)
    zdome = zb + 0.4
    high = 16.0
    profile = _stp_dome_profile(rd + 0.35, high)
    _stp_round(p, f, cu, cv, zdome, profile, STP_LEAD, 48)
    for (h0, r0), (h1, r1) in pairwise(profile):
        if h1 > high * 0.6:
            continue
        x0, y0 = f.at(cu - r0 * 0.75, cv - r0 * 0.4, zdome + h0)
        x1, y1 = f.at(cu - r1 * 0.75, cv - r1 * 0.4, zdome + h1)
        _bar(p, (x0, y0), (x1, y1), 1.1 * M, shade(STP_LEAD, 1.2))
    top_r = profile[-1][1]
    for k in range(16):
        th = math.radians(22.5 * k)
        for (h0, r0), (h1, r1) in pairwise(profile):
            phi = math.atan2(r0 - r1, h1 - h0)
            if _stp_seen(th, math.pi / 2 - phi) < 0.02:
                continue
            tone = _tone(
                (math.cos(th) * math.cos(phi), math.sin(th) * math.cos(phi), math.sin(phi) + 0.3)
            )
            a = (cu + (r0 + 0.1) * math.cos(th), cv + (r0 + 0.1) * math.sin(th), zdome + h0)
            b = (cu + (r1 + 0.1) * math.cos(th), cv + (r1 + 0.1) * math.sin(th), zdome + h1)
            _rod3(p, f, a, b, 0.5, shade(STP_RIB, min(1.15, tone * 1.08)))
        for h, size in ((2.9, 0.7), (6.9, 0.58), (10.5, 0.44)):
            tm = th + math.radians(11.25)
            r, phi = rd, 0.0
            for (h0, r0), (h1, r1) in pairwise(profile):
                if h0 <= h <= h1:
                    r = r0 + (r1 - r0) * (h - h0) / (h1 - h0)
                    phi = math.atan2(r0 - r1, h1 - h0)
            if _stp_seen(tm, math.pi / 2 - phi) < 0.2:
                continue
            x, y = f.at(cu + (r + 0.1) * math.cos(tm), cv + (r + 0.1) * math.sin(tm), zdome + h)
            q = size * M
            tone = _tone((math.cos(tm), math.sin(tm), 0.5))
            p.polygon(
                [
                    (x - q * 0.6, y + q * 0.5),
                    (x + q * 0.6, y + q * 0.5),
                    (x + q * 0.6, y - q * 0.5),
                    (x, y - q * 1.1),
                    (x - q * 0.6, y - q * 0.5),
                ],
                shade(STP_RIB, tone),
            )
            p.blob(x - q * 0.22, y - q * 0.5, x + q * 0.22, y + q * 0.25, shade(STP_LEAD, 0.55))
    zl = zdome + high
    _stp_round(p, f, cu, cv, zl - 0.2, [(0, top_r + 0.3), (0.6, top_r + 0.3)], STP_TRAVERTINE, 24)
    lr = 1.9
    _stp_round(p, f, cu, cv, zl + 0.4, [(0, lr), (4.4, lr)], STP_TRAVERTINE, 24)
    for k in range(8):
        th = math.radians(45 * k + 22.5)
        if _stp_seen(th) > 0.05:
            corners = [
                f.at(cu + (lr + 0.02) * math.cos(th + dt), cv + (lr + 0.02) * math.sin(th + dt), z)
                for dt, z in (
                    (-0.22, zl + 1.1),
                    (0.22, zl + 1.1),
                    (0.22, zl + 3.9),
                    (-0.22, zl + 3.9),
                )
            ]
            p.polygon(corners, shade(CH_GLOOM, 1.3))
        th2 = math.radians(45 * k)
        if _stp_seen(th2) > -0.1:
            for dt in (-0.12, 0.12):
                a = (cu + (lr + 0.35) * math.cos(th2 + dt), cv + (lr + 0.35) * math.sin(th2 + dt))
                _rod3(
                    p,
                    f,
                    (*a, zl + 0.4),
                    (*a, zl + 4.6),
                    0.26,
                    shade(STP_TRAVERTINE, _tone((math.cos(th2), math.sin(th2), 0.0)) * 1.12),
                )
    _stp_round(p, f, cu, cv, zl + 4.7, [(0, lr + 0.5), (0.5, lr + 0.5)], STP_TRAVERTINE, 24)
    cup = [(0.0, lr + 0.15), (0.6, lr), (1.2, lr * 0.8), (1.8, lr * 0.45), (2.2, 0.35)]
    _stp_round(p, f, cu, cv, zl + 5.2, cup, STP_LEAD, 24)
    for k in range(8):
        th = math.radians(45 * k)
        pts = [
            (cu + (rr + 0.04) * math.cos(th), cv + (rr + 0.04) * math.sin(th), zl + 5.2 + h)
            for h, rr in cup
        ]
        for a, b in pairwise(pts):
            if _stp_seen(th, 0.5) > 0:
                _rod3(p, f, a, b, 0.16, STP_RIB)
    _stp_round(p, f, cu, cv, zl + 7.3, [(0, 0.35), (1.2, 0.14)], STP_TRAVERTINE, 12)
    _ch_ball_cross(p, f, cu, cv, zl + 8.4, 3.6)


def _stp_small_dome(p: Painter, f: Frame, cu: float, cv: float) -> None:
    """One of the two little domes flanking the great one: a drum of windows between pilasters,
    a ribbed lead dome, a lantern and a gilt ball and cross."""
    z0 = STP_BODY_WALL
    r = 2.1
    _stp_round(p, f, cu, cv, z0, [(0, r), (2.6, r)], STP_TRAVERTINE, 20)
    for k in range(8):
        th = math.radians(45 * k + 22.5)
        if _stp_seen(th) > 0.1:
            corners = [
                f.at(cu + (r + 0.02) * math.cos(th + dt), cv + (r + 0.02) * math.sin(th + dt), z)
                for dt, z in (
                    (-0.18, z0 + 0.6),
                    (0.18, z0 + 0.6),
                    (0.18, z0 + 2.0),
                    (-0.18, z0 + 2.0),
                )
            ]
            p.polygon(corners, shade(CH_GLOOM, 1.3))
    _stp_round(p, f, cu, cv, z0 + 2.6, [(0, r + 0.25), (0.35, r + 0.25)], STP_TRAVERTINE, 20)
    prof = _stp_dome_profile(r + 0.1, 3.0)
    _stp_round(p, f, cu, cv, z0 + 2.95, prof, STP_LEAD, 24)
    for k in range(8):
        th = math.radians(45 * k)
        pts = [
            (cu + (rr + 0.04) * math.cos(th), cv + (rr + 0.04) * math.sin(th), z0 + 2.95 + h)
            for h, rr in prof
        ]
        for a, b in pairwise(pts):
            if _stp_seen(th, 0.6 * (a[2] - z0 - 2.95)) > 0:
                _rod3(p, f, a, b, 0.2, STP_RIB)
    zt = z0 + 2.95 + 3.0
    _stp_round(p, f, cu, cv, zt, [(0, 0.55), (1.2, 0.55)], STP_TRAVERTINE, 12)
    _stp_round(p, f, cu, cv, zt + 1.2, [(0, 0.65), (0.5, 0.3), (0.8, 0.1)], STP_LEAD, 12)
    _ch_ball_cross(p, f, cu, cv, zt + 1.9, 1.5)


def _stp_body(p: Painter, f: Frame, rng: random.Random) -> None:
    """Michelangelo's body round the crossing: a great block of travertine under a giant order of
    pilasters and an attic, its arm ending in a round apse on the right, chamfered at its corner."""
    u0, u1, v0, v1 = STP_BODY
    high = STP_BODY_WALL
    cu, cv = u1, (v0 + v1) / 2 + 0.5
    ra = 3.0
    for t0, t1 in pairwise(np.linspace(-math.pi / 2, math.pi / 2, 13)):
        panel = _ChPanel(
            f,
            (cu + ra * math.cos(t0), cv + ra * math.sin(t0)),
            (cu + ra * math.cos(t1), cv + ra * math.sin(t1)),
        )
        if not panel.seen:
            continue
        p.polygon(
            [
                panel.at(0, 0),
                panel.at(panel.long, 0),
                panel.at(panel.long, high),
                panel.at(0, high),
            ],
            panel.tone(STP_TRAVERTINE),
        )
        _pane(p, panel, 0, 0.35, 0.6, high - 4.2, STP_TRAVERTINE, 0.12, 1.08)
        _pane(p, panel, panel.long * 0.3, panel.long * 0.7, 3.6, 6.8, STP_WINDOW)
        _pane(p, panel, panel.long * 0.32, panel.long * 0.68, 8.0, 9.8, STP_WINDOW)
        _pane(p, panel, 0, panel.long, high - 4.2, high - 3.4, STP_TRAVERTINE, 0.15, 1.06)
        _pane(p, panel, panel.long * 0.35, panel.long * 0.65, high - 2.6, high - 1.2, STP_WINDOW)
    cut = 4.0
    corners = [(u0, v0), (u1, v0), (u1, v1 - cut), (u1 - cut, v1), (u0, v1)]
    panels = [_ChPanel(f, a, b) for a, b in pairwise(corners)]
    for panel in panels:
        if not panel.seen:
            continue
        long = panel.long
        p.polygon(
            [panel.at(0, 0), panel.at(long, 0), panel.at(long, high), panel.at(0, high)],
            panel.tone(STP_TRAVERTINE),
        )
        _ch_texture(
            p, Wall(panel, long, high), 0.5, high, STP_TRAVERTINE, rng, 0.6, (0.9, 1.6), 0.3, 0.05
        )
        n = max(1, round(long / 3.0))
        for k in range(n + 1):
            s = long * k / n
            _pane(
                p,
                panel,
                max(0.0, s - 0.45),
                min(long, s + 0.45),
                0.6,
                high - 4.2,
                STP_TRAVERTINE,
                0.18,
                1.07,
            )
        for k in range(n):
            s = long * (k + 0.5) / n
            _pane(p, panel, s - 0.5, s + 0.5, 3.4, 6.6, STP_WINDOW)
            p.polygon(
                [panel.at(s - 0.75, 6.8), panel.at(s + 0.75, 6.8), panel.at(s, 7.6)],
                panel.tone(STP_TRAVERTINE, 1.1),
            )
            _pane(p, panel, s - 0.45, s + 0.45, 8.4, 10.2, STP_WINDOW)
            _pane(p, panel, s - 0.4, s + 0.4, high - 2.8, high - 1.3, STP_WINDOW)
        _pane(p, panel, 0, long, high - 4.2, high - 3.4, STP_TRAVERTINE, 0.2, 1.06)
        _ledge(p, panel, -0.1, long + 0.1, high, 0.3, 0.35, STP_TRAVERTINE)
        _ch_grime(p, panel, long, high, 0.1)
    p.polygon([f.at(u, v, high) for u, v in corners], shade(STP_TRAVERTINE, 0.94))
    roof = [
        (u0 + 0.3, v0 + 0.3, high + 0.05),
        (u1 - 0.3, v0 + 0.3, high + 0.05),
        (u1 - 0.3, v1 - cut, high + 0.05),
        (u1 - cut, v1 - 0.3, high + 0.05),
        (u0 + 0.3, v1 - 0.3, high + 0.05),
    ]
    p.polygon([f.at(*q) for q in roof], shade(STP_LEAD, 1.08))
    _ch_pyramid(
        p,
        f,
        [(cu - 0.2, cv - ra - 0.2, high), (cu - 0.2, cv + ra + 0.2, high)]
        + [
            (cu + (ra + 0.2) * math.cos(t), cv + (ra + 0.2) * math.sin(t), high)
            for t in np.linspace(math.pi / 2, -math.pi / 2, 9)
        ],
        (cu, cv, high + 2.2),
        STP_LEAD,
        0.8,
    )


def _stp_nave(p: Painter, f: Frame, rng: random.Random) -> None:
    """Maderno's nave between the front and the crossing: travertine walls with windows over
    the side chapels and a lead roof over its vault."""
    u0, u1, v0, v1 = STP_NAVE
    lit, side = _hall(p, f, STP_NAVE, 0, 13.6, STP_TRAVERTINE, None)
    _ch_texture(
        p, Wall(side, v1 - v0, 13.6), 11.0, 13.6, STP_TRAVERTINE, rng, 0.6, (0.9, 1.6), 0.3, 0.05
    )
    for s in (1.6, 4.4):
        _pane(p, side, s - 0.5, s + 0.5, 11.0, 13.0, STP_WINDOW)
    _ch_roof_v(p, f, (u0, u1, v0, v1 + 0.5), 13.6, 2.6, STP_LEAD, "seam", rng)
    _ch_gable(p, lit, 0, u1 - u0, 13.6, 16.2, STP_TRAVERTINE)
    for g in ((3.0, 6.0, 3.0, 9.0), (20.0, 23.0, 3.0, 9.0)):
        _gl, gs = _hall(p, f, g, 0, 10.5, STP_TRAVERTINE, None)
        if g[0] > 10:
            _ch_texture(
                p, Wall(gs, 6.0, 10.5), 0.5, 10.5, STP_TRAVERTINE, rng, 0.6, (0.9, 1.6), 0.3, 0.05
            )
            for s in (1.6, 4.4):
                _pane(p, gs, s - 0.5, s + 0.5, 6.0, 8.6, CH_GLOOM)
        _ch_lean_to(p, f, g, 10.5, 12.0, STP_LEAD, "seam", rng, 1 if g[0] < 10 else -1)


def _stp_facing(
    f: Frame,
    a: tuple[float, float],
    b: tuple[float, float],
    point: tuple[float, float],
    towards: bool,
) -> _ChPanel:
    """The wall from `a` to `b` turned so that its outside faces `point`, or away from it."""
    panel = _ChPanel(f, a, b)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    facing = (point[0] - mid[0]) * panel.n[0] + (point[1] - mid[1]) * panel.n[1] > 0
    return panel if facing == towards else _ChPanel(f, b, a)


def _stp_colonnade(
    p: Painter, f: Frame, t0: float, t1: float, rng: random.Random
) -> list[tuple[float, Callable[[], None]]]:
    """The pieces of one arm of Bernini's colonnade, round the piazza from `t0` to `t1` radians:
    each a stretch of columns before the gloom of the covered walk, under an entablature and a
    balustrade with a statue on it, with how far back it stands, to be drawn back to front."""
    cu, cv, ru, rv = STP_PIAZZA
    deep, high = 2.6, 6.0
    pieces = []
    steps = 14
    for k in range(steps):
        a, b = t0 + (t1 - t0) * k / steps, t0 + (t1 - t0) * (k + 1) / steps
        inner = [(cu + ru * math.cos(t), cv + rv * math.sin(t)) for t in (a, b)]
        outer = [(cu + (ru + deep) * math.cos(t), cv + (rv + deep) * math.sin(t)) for t in (a, b)]
        mid = ((inner[0][0] + outer[1][0]) / 2, (inner[0][1] + outer[1][1]) / 2)

        def draw(
            inner: list[tuple[float, float]] = inner, outer: list[tuple[float, float]] = outer
        ) -> None:
            faces = [
                _stp_facing(f, inner[0], inner[1], (cu, cv), True),
                _stp_facing(f, outer[0], outer[1], (cu, cv), False),
            ]
            for panel in faces:
                if not panel.seen:
                    continue
                long = panel.long
                p.polygon(
                    [panel.at(0, 0), panel.at(long, 0), panel.at(long, high), panel.at(0, high)],
                    panel.tone(CH_GLOOM, 1.4),
                )
                for q in (0.25, 0.75):
                    _rod(
                        p,
                        panel,
                        (long * q, 0.1),
                        (long * q, high - 1.0),
                        0.5,
                        shade(STP_TRAVERTINE, 1.04),
                        0.1,
                    )
                    _rod(
                        p,
                        panel,
                        (long * q + 0.12, 0.1),
                        (long * q + 0.12, high - 1.0),
                        0.18,
                        shade(STP_TRAVERTINE, 0.84),
                        0.12,
                    )
                _pane(p, panel, 0, long, high - 1.0, high, STP_TRAVERTINE, 0.15, 1.04)
                _pane(p, panel, 0, long, high, high + 0.7, STP_TRAVERTINE, 0.1, 0.96)
                for q in np.linspace(0.1, 0.9, 4):
                    _rod(
                        p,
                        panel,
                        (long * q, high + 0.1),
                        (long * q, high + 0.6),
                        0.1,
                        shade(STP_TRAVERTINE, 0.7),
                        0.12,
                    )
            roof = [
                (*inner[0], high + 0.05),
                (*inner[1], high + 0.05),
                (*outer[1], high + 0.05),
                (*outer[0], high + 0.05),
            ]
            p.polygon([f.at(*q) for q in roof], shade(STP_TRAVERTINE, 0.86))
            ridge = [
                (*((inner[0][0] + outer[0][0]) / 2, (inner[0][1] + outer[0][1]) / 2), high + 0.5),
                (*((inner[1][0] + outer[1][0]) / 2, (inner[1][1] + outer[1][1]) / 2), high + 0.5),
            ]
            _rod3(p, f, ridge[0], ridge[1], 0.5, shade(STP_TRAVERTINE, 0.74))
            su, sv = (inner[0][0] + inner[1][0]) / 2, (inner[0][1] + inner[1][1]) / 2
            _stp_statue(p, f, su, sv, high + 0.7, 1.6, rng)

        pieces.append((mid[0] - mid[1], draw))
    return pieces


def _stp_obelisk(p: Painter, f: Frame, u: float, v: float) -> None:
    """The obelisk in the middle of the piazza: a red granite needle on a pedestal, tapering to its
    pyramidion and a little cross."""
    _ch_box(p, f, (u - 1.0, u + 1.0, v - 1.0, v + 1.0), 0, 0.5, STP_TRAVERTINE, 0.8)
    _ch_box(p, f, (u - 0.75, u + 0.75, v - 0.75, v + 0.75), 0.5, 2.4, STP_TRAVERTINE, 0.8)
    _ch_box(p, f, (u - 0.85, u + 0.85, v - 0.85, v + 0.85), 2.4, 2.7, STP_TRAVERTINE, 0.8)
    h0, h1 = 0.55, 0.36
    z0, z1 = 2.7, 12.2
    faces = [
        [(u - h0, v - h0, z0), (u + h0, v - h0, z0), (u + h1, v - h1, z1), (u - h1, v - h1, z1)],
        [(u + h0, v - h0, z0), (u + h0, v + h0, z0), (u + h1, v + h1, z1), (u + h1, v - h1, z1)],
    ]
    for face in faces:
        _face(p, f, face, STP_GRANITE, 0.8)
    _ch_pyramid(
        p,
        f,
        [(u - h1, v - h1, z1), (u + h1, v - h1, z1), (u + h1, v + h1, z1), (u - h1, v + h1, z1)],
        (u, v, z1 + 0.6),
        STP_GRANITE,
        0.8,
    )
    _ch_cross(p, f, u, v, z1 + 0.55, 1.2, STP_BRONZE)


def _stp_fountain(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A fountain of the piazza: a round granite basin full of water, a pedestal holding up a
    saucer that the water spills over, and its jet thrown up in white spray."""
    r = 1.6
    ring = [
        f.at(u + r * math.cos(t), v + r * math.sin(t), 0.6) for t in np.linspace(0, 2 * math.pi, 25)
    ]
    _stp_round(p, f, u, v, 0, [(0, r + 0.15), (0.6, r + 0.15)], STP_TRAVERTINE, 20)
    p.polygon(ring, STP_WATER)
    p.polygon(
        [
            f.at(u + (r - 0.25) * math.cos(t), v + (r - 0.25) * math.sin(t), 0.6)
            for t in np.linspace(0, 2 * math.pi, 25)
        ],
        shade(STP_WATER, 0.9),
    )
    _stp_round(p, f, u, v, 0.6, [(0, 0.3), (1.6, 0.25)], STP_TRAVERTINE, 10)
    _stp_round(p, f, u, v, 2.0, [(0, 0.3), (0.3, 1.0), (0.45, 1.05)], STP_TRAVERTINE, 16)
    x, y = f.at(u, v, 2.5)
    p.soft([(x - 1.0 * M, y - 0.4 * M, x + 1.0 * M, y + 0.5 * M)], (236, 244, 248), 0.6, 0.15 * M)
    p.soft(
        [(x - 0.25 * M, y - 2.6 * M, x + 0.25 * M, y + 0.1 * M)], (244, 248, 252), 0.85, 0.12 * M
    )
    for _ in range(6):
        a = rng.uniform(0, 2 * math.pi)
        x0, y0 = f.at(u + 1.0 * math.cos(a), v + 1.0 * math.sin(a), 2.4)
        x1, y1 = f.at(u + 1.3 * math.cos(a), v + 1.3 * math.sin(a), 0.7)
        _bar(p, (x0, y0), (x1, y1), 0.07 * M, (226, 236, 242))


def _stp_piazza(p: Painter, f: Frame) -> None:
    """The piazza laid in setts: the oval between the colonnades and the wedge up to the steps,
    travertine rays running out from the obelisk across it, and flagstones before the steps."""
    cu, cv, ru, rv = STP_PIAZZA
    oval = [
        (cu + (ru + 0.2) * math.cos(t), cv + (rv + 0.2) * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 49)[:-1]
    ]
    grounds.lay_ground(p, f, oval, "setts", kerb=True, seed=31)
    wedge = [
        (cu + ru * math.cos(2.2), cv + rv * math.sin(2.2)),
        (cu + ru * math.cos(0.94), cv + rv * math.sin(0.94)),
        (24.0, -3.6),
        (2.0, -3.6),
    ]
    grounds.lay_ground(p, f, wedge, "setts", kerb=True, seed=32)
    grounds.lay_ground(
        p, f, [(1.4, -3.8), (24.6, -3.8), (24.6, 0.2), (1.4, 0.2)], "flagstones", kerb=True, seed=33
    )
    for k in range(16):
        t = 2 * math.pi * k / 16
        a = (cu + 1.4 * math.cos(t), cv + 1.4 * math.sin(t) * rv / ru)
        b = (cu + ru * 0.92 * math.cos(t), cv + rv * 0.92 * math.sin(t))
        _bar(p, f.at(*a), f.at(*b), 0.22 * M, (222, 212, 188))
    ring = [
        f.at(cu + 4.0 * math.cos(t), cv + 4.0 * rv / ru * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 33)
    ]
    for a, b in pairwise(ring):
        _bar(p, a, b, 0.18 * M, (222, 212, 188))


def _stp_steps(p: Painter, f: Frame) -> None:
    """The broad flight of steps across the whole front up to its portico."""
    for k in range(5):
        v0 = -0.8 - 0.55 * (k + 1)
        _ch_box(
            p,
            f,
            (3.4 - 0.3 * k, 22.6 + 0.3 * k, v0, v0 + 0.55),
            0,
            STP_FLOOR - 0.18 * k,
            STP_TRAVERTINE,
            0.85,
        )
    _ch_box(p, f, (3.0, 23.0, -0.8, 0.0), 0, STP_FLOOR, STP_TRAVERTINE, 0.85)


def _stp_saint(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A statue of Saint Peter or Saint Paul on its tall pedestal at the foot of the steps."""
    _ch_box(p, f, (u - 0.6, u + 0.6, v - 0.6, v + 0.6), 0, 1.6, STP_TRAVERTINE, 0.8)
    _ch_box(p, f, (u - 0.7, u + 0.7, v - 0.7, v + 0.7), 1.6, 1.8, STP_TRAVERTINE, 0.8)
    _stp_statue(p, f, u, v, 1.8, 2.6, rng)


def st_peters() -> Sprite:
    """St Peter's Basilica pressed into two sixths of a cell: Maderno's front of travertine, 12 m
    across, a giant order of columns and the Loggia of the Blessings under a pediment, the
    inscription on its frieze, clocks at the ends of its attic and a balustrade of statues; the
    nave behind it; Michelangelo's body round the crossing, two little domes flanking the great
    ribbed lead dome on its drum of paired columns, three tiers of lucarnes between its ribs,
    the lantern and the gilt ball and cross 57 m up; before it Bernini's piazza in setts with the
    obelisk, two fountains and the colonnades embracing it, statues along their balustrades, and
    pilgrims crossing to the steps."""
    rng = random.Random(1626)
    p = Painter(62, 84, (31, 58))
    f = _ch_frame(13.0, 2.4, 0.6)
    _stp_piazza(p, f)
    _stp_body(p, f, rng)
    _stp_small_dome(p, f, 6.0, 11.4)
    _stp_dome(p, _ch_about(f, STP_DOME, 0.75), rng)
    _stp_small_dome(p, f, 20.0, 11.4)
    _stp_nave(p, f, rng)
    _stp_front(p, f, rng)
    _stp_centre(p, f, rng)
    _stp_steps(p, f)
    for k in range(13):
        u = 3.6 + 18.8 * k / 12
        v = -0.6 if 9.6 < u < 16.4 else 0.2
        _stp_statue(p, f, u, v, STP_ATTIC + 0.9, 2.4 if k == 6 else 2.1, rng)
    pieces = _stp_colonnade(p, f, math.radians(128), math.radians(240), rng)
    pieces += _stp_colonnade(p, f, math.radians(-60), math.radians(40), rng)
    cu, cv, _ru, _rv = STP_PIAZZA
    pieces.append((cu - cv, lambda: _stp_obelisk(p, f, cu, cv)))
    for du in (-6.2, 6.2):
        pieces.append((cu + du - cv, lambda du=du: _stp_fountain(p, f, cu + du, cv, rng)))
    for u, v in ((5.2, -4.4), (20.8, -4.4)):
        pieces.append((u - v, lambda u=u, v=v: _stp_saint(p, f, u, v, rng)))
    walkers = [
        (9.0, -5.2, (60, 60, 72), "top", False),
        (9.6, -5.6, (120, 54, 60), "bonnet", True),
        (16.6, -6.4, CH_BLACK, "", False),
        (6.4, -12.0, (90, 100, 70), "bowler", False),
        (18.4, -12.6, (110, 80, 120), "bonnet", True),
        (12.0, -14.2, (140, 110, 80), "cap", False),
    ]
    for u, v, coat, hat, skirt in walkers:
        pieces.append(
            (
                u - v,
                lambda u=u, v=v, coat=coat, hat=hat, skirt=skirt: _ts_person(
                    p, f, u, v, coat, hat=hat, skirt=skirt, hat_colour=(50, 44, 40)
                ),
            )
        )
    for _, draw in sorted(pieces, key=lambda piece: piece[0]):
        draw()
    return p.sprite()
