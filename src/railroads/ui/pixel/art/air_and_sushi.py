"""An airport and a sushi hut, measured in metres by the house (parts.METRE) and drawn as solid
models. The airport is the gate of a modern terminal in true size: a glass terminal under a
curving roof of glass, an airliner in its airline's colours nosed in at a jet bridge, a second
bridge folded back by the next stand, the control tower rising behind, the apron with its tug,
fuel truck, belt loader and baggage train, a taxi lane lit in blue and a car park before the
terminal's end. The sushi hut is a small Japanese eating house of dark timber under a tiled roof
with upturned eaves, a white noren over its door, red paper lanterns and a carp streamer on a
pole."""

import itertools
import math
import random
from collections.abc import Sequence
from dataclasses import dataclass

from railroads.ui.pixel.art.aircraft import (
    AIR_SITE,
    EYE,
    JET,
    AirPose,
    Facet,
    Livery,
    _air_aircraft,
    _air_block,
    _air_cast,
    _air_clipped,
    _air_dot,
    _air_flat,
    _air_parts,
    _air_prism,
    _air_radius,
    _air_segment_in,
    _air_show,
    _air_solid,
    _air_steps,
    _air_tanker,
    _air_thrown,
    _air_tower,
    _air_tube,
    _air_tug,
    _air_wheel,
)
from railroads.ui.pixel.art.homes import Face, _pane, _rod
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

type P3 = tuple[float, float, float]

# The airport -----------------------------------------------------------------------------

# Where the airliner stands (u, v), nosed in to the terminal's airside wall, and how far the
# ground of the airport reaches either way across the screen, in metres of u + v, so it is no
# wider than a building on a sixth of a cell may be (registry.MOST_WIDTH).
AP_PLANE = (29.5, 25.5)
AP_REACH = (AP_PLANE[0] + AP_PLANE[1] - 41.4, AP_PLANE[0] + AP_PLANE[1] + 21.6)

AP_CONCRETE: RGB = (200, 198, 190)
AP_ASPHALT: RGB = (88, 90, 94)
AP_KERB: RGB = (214, 212, 204)
AP_YELLOW: RGB = (236, 194, 52)
AP_RED: RGB = (200, 52, 48)
AP_WHITE: RGB = (240, 240, 236)
AP_BLUE_LIGHT: RGB = (70, 120, 255)
AP_GLASS: RGB = (58, 98, 126)
AP_SKY_GLASS: RGB = (150, 192, 214)
AP_ROOF_GLASS: RGB = (164, 204, 224)
AP_STEEL_WHITE: RGB = (238, 240, 243)
AP_FRAME: RGB = (224, 228, 234)
AP_BRIDGE: RGB = (184, 190, 198)
AP_BRIDGE_GLASS: RGB = (62, 84, 108)
AP_PLINTH: RGB = (176, 174, 168)

# An airline's colours: a white crown over a deep red cheatline, a pale grey belly and a red
# fin and engines.
AP_LIVERY = Livery(
    crown=(244, 245, 247),
    cheat=(186, 30, 44),
    belly=(206, 210, 218),
    fin=(196, 34, 48),
    wing=(196, 202, 210),
    engine=(200, 40, 52),
    gloss=0.6,
)

AP_CAR_COLOURS: tuple[RGB, ...] = (
    (222, 64, 92),
    (60, 110, 200),
    (236, 236, 230),
    (40, 42, 48),
    (176, 180, 186),
    (60, 140, 96),
    (236, 196, 60),
    (150, 40, 44),
)


@dataclass(frozen=True)
class Terminal:
    """A terminal standing on u0..u1, v0..v1: its airside wall glazed along u1, its landside end
    glazed along v0, `wall` high, under a roof of glass curving from `eave` over its landside
    eave up over it and out over the airside, `reach` past the wall, where it ends `brim` high."""

    u0: float
    u1: float
    v0: float
    v1: float
    wall: float = 8.6
    eave: float = 9.0
    brim: float = 10.2
    bulge: float = 3.8
    reach: float = 3.2
    overhang: float = 0.8

    @property
    def ua(self) -> float:
        return self.u0 - self.overhang

    @property
    def ub(self) -> float:
        return self.u1 + self.reach

    def roof(self, u: float) -> float:
        """How high the top of the roof stands over `u`."""
        t = (u - self.ua) / (self.ub - self.ua)
        return self.eave + (self.brim - self.eave) * t + self.bulge * math.sin(math.pi * t**0.85)


def _ap_at(u: float, v: float, z: float = 0) -> Point:
    return AIR_SITE.at(u, v, z)


def _ap_kept(points: Sequence[tuple[float, float]], trim: float = 0.0) -> list[tuple[float, float]]:
    """The part of the flat outline `points` (u, v) inside the airport's reach across the
    screen (AP_REACH), `trim` metres short of it."""
    lo, hi = AP_REACH[0] + trim, AP_REACH[1] - trim
    shape = [(u, v, 0.0) for u, v in points]
    shape = _air_clipped(shape, lambda q: q[0] + q[1] - lo)
    if len(shape) >= 3:
        shape = _air_clipped(shape, lambda q: hi - q[0] - q[1])
    return [(q[0], q[1]) for q in shape] if len(shape) >= 3 else []


def _ap_flat(p: Painter, points: Sequence[tuple[float, float]], colour: RGB) -> list:
    shape = _ap_kept(points)
    if shape:
        _air_flat(p, shape, colour)
    return shape


def _ap_line(
    p: Painter, a: tuple[float, float], b: tuple[float, float], wide: float, colour: RGB
) -> None:
    """A painted line `wide` metres across on the ground from `a` to `b` (u, v)."""
    _bar(p, _ap_at(*a), _ap_at(*b), wide * M, colour)


def _ap_dashes(
    p: Painter,
    a: tuple[float, float],
    b: tuple[float, float],
    dash: float,
    gap: float,
    wide: float,
    colour: RGB,
) -> None:
    """A dashed line on the ground from `a` to `b`, `dash` metres on and `gap` off."""
    long = math.dist(a, b)
    du, dv = (b[0] - a[0]) / long, (b[1] - a[1]) / long
    s = 0.0
    while s < long:
        e = min(long, s + dash)
        _ap_line(p, (a[0] + du * s, a[1] + dv * s), (a[0] + du * e, a[1] + dv * e), wide, colour)
        s += dash + gap


def _ap_light(p: Painter, u: float, v: float, colour: RGB = AP_BLUE_LIGHT) -> None:
    """A taxiway edge light on a short stalk: a glowing lens with a soft halo round it."""
    x, y = _ap_at(u, v)
    p.soft([(x - 0.5 * M, y - 0.75 * M, x + 0.5 * M, y - 0.25 * M)], colour, 0.45, 0.25)
    _bar(p, (x, y), (x, y - 0.35 * M), 0.08 * M, (60, 62, 68))
    r = 0.2 * M
    p.blob(x - r, y - 0.55 * M - r, x + r, y - 0.55 * M + r, colour)
    p.blob(
        x - r * 0.45,
        y - 0.62 * M - r * 0.45,
        x + r * 0.45,
        y - 0.62 * M + r * 0.45,
        shade(colour, 1.6),
    )


def _ap_slab_joints(
    p: Painter, shape: Sequence[tuple[float, float]], step: float, colour: RGB
) -> None:
    """The joints between the concrete slabs over the convex `shape` (u, v)."""
    if not shape:
        return
    us, vs = [u for u, _ in shape], [v for _, v in shape]
    joint = shade(colour, 0.92)
    u = math.floor(min(us) / step) * step
    while u <= max(us):
        seg = _air_segment_in(shape, (u, min(vs) - 1), (u, max(vs) + 1), 0.2)
        if seg:
            _bar(p, _ap_at(*seg[0]), _ap_at(*seg[1]), 0.1 * M, joint)
        u += step
    v = math.floor(min(vs) / step) * step
    while v <= max(vs):
        seg = _air_segment_in(shape, (min(us) - 1, v), (max(us) + 1, v), 0.2)
        if seg:
            _bar(p, _ap_at(*seg[0]), _ap_at(*seg[1]), 0.1 * M, joint)
        v += step


def _ap_ground(p: Painter, t: Terminal) -> None:
    """The apron of slabbed concrete before the terminal's airside wall, its stand marked out
    with a yellow lead-in line and stop bars, a red box where the jet bridge works and red
    wingtip lines; a service road under the roof's brim; and a short taxi lane of asphalt
    behind the stand, its centre line yellow and its edge lit in blue."""
    up, vp = AP_PLANE
    main = _ap_flat(
        p,
        [(t.u1, t.v0 - 0.6), (up + 15.5, t.v0 - 0.6), (up + 15.5, vp + 16.5), (t.u1, vp + 16.5)],
        AP_CONCRETE,
    )
    front = _ap_flat(
        p,
        [
            (t.u1 + 11.8, vp - 16.5),
            (up + 8.0, vp - 16.5),
            (up + 15.5, vp - 9.0),
            (up + 15.5, t.v0 - 0.6),
            (t.u1 + 11.8, t.v0 - 0.6),
        ],
        AP_CONCRETE,
    )
    _ap_slab_joints(p, main, 5.0, AP_CONCRETE)
    _ap_slab_joints(p, front, 5.0, AP_CONCRETE)
    lane_in, lane_out = up + 15.5, up + 20.5
    lane = _ap_flat(
        p,
        [(lane_in, vp - 9.0), (lane_out, vp - 4.0), (lane_out, vp + 12), (lane_in, vp + 12)],
        AP_ASPHALT,
    )
    for u, colour, wide in (
        ((lane_in + lane_out) / 2, AP_YELLOW, 0.25),
        (lane_in + 0.25, AP_WHITE, 0.15),
        (lane_out - 0.25, AP_WHITE, 0.15),
    ):
        seg = _air_segment_in(lane, (u, vp - 20), (u, vp + 20), 0.2)
        if seg:
            _ap_line(p, seg[0], seg[1], wide, colour)
    _ap_flat(
        p,
        [
            (t.u1, t.v0 - 0.6),
            (t.u1 + 2.6, t.v0 - 0.6),
            (t.u1 + 2.6, t.v1 + 1.5),
            (t.u1, t.v1 + 1.5),
        ],
        shade(AP_CONCRETE, 0.92),
    )
    _ap_dashes(p, (t.u1 + 2.6, t.v0 + 0.4), (t.u1 + 2.6, t.v1 + 1.0), 1.2, 0.8, 0.14, AP_WHITE)
    _ap_line(p, (up - 13.4, vp), ((lane_in + lane_out) / 2, vp), 0.25, AP_YELLOW)
    for k in range(3):
        u = up - 13.6 + 0.9 * k
        _ap_line(p, (u, vp - 0.9), (u, vp + 0.9), 0.3, AP_YELLOW)
    box = [
        (t.u1 + 3.0, t.v0 + 0.2),
        (up - 14.0, t.v0 + 0.2),
        (up - 14.0, vp - 4.6),
        (t.u1 + 3.0, vp - 4.6),
    ]
    for a, b in itertools.pairwise([*box, box[0]]):
        _ap_line(p, a, b, 0.2, AP_RED)
    for k in range(5):
        v = t.v0 + 0.8 + k * 1.4
        _ap_line(p, (t.u1 + 3.3, v), (t.u1 + 4.3, v + 0.9), 0.16, AP_RED)
    for a, b in (
        ((t.u1 + 3.0, vp + 15.8), (up + 2.0, vp + 15.8)),
        ((t.u1 + 12.0, vp - 16.0), (up + 7.0, vp - 16.0)),
    ):
        _ap_dashes(p, a, b, 1.0, 1.0, 0.15, AP_RED)
    for v in _air_steps(vp - 4.0, vp + 12, 6):
        if AP_REACH[0] + 1 < lane_out + 0.2 + v < AP_REACH[1] - 0.6:
            _ap_light(p, lane_out + 0.25, v)
    for k in range(3):
        f = (k + 0.5) / 3
        _ap_light(p, lane_in + (lane_out - lane_in) * f + 0.2, vp - 9.0 + 5.0 * f - 0.2)


def _ap_car(pose: AirPose, colour: RGB) -> list[list[Facet]]:
    """A motor car 4.4 m long at `pose`: a body on four tyres, its glasshouse dark with a roof
    in its colour."""
    wheels: list[Facet] = []
    for x in (-1.35, 1.35):
        for y in (-0.8, 0.8):
            wheels += _air_wheel(pose, x, y, 0.32)
    body = _air_solid(pose, -2.2, 2.2, -0.86, 0.86, 0.28, 0.95, colour, 0.6)
    glass = _ap_frustum(
        pose, (-1.35, 0.95), (-1.05, 1.42), (0.55, 1.42), (1.05, 0.95), 0.8, 0.7, (40, 48, 60), 0.9
    )
    roof = _air_solid(pose, -1.05, 0.55, -0.71, 0.71, 1.42, 1.46, colour, 0.6)
    return [wheels, body, glass, roof]


def _ap_frustum(
    pose: AirPose,
    a: tuple[float, float],
    b: tuple[float, float],
    c: tuple[float, float],
    d: tuple[float, float],
    low: float,
    high: float,
    colour: RGB,
    gloss: float,
) -> list[Facet]:
    """A solid whose side outline is the four points (x, z) `a` to `d` in `pose`'s own way, `low`
    to each side at its foot and `high` at its top, as a car's glasshouse."""
    pts = [a, b, c, d]

    def w(z: float) -> float:
        return low if abs(z - a[1]) < 1e-6 else high

    left = [pose.at(x, w(z), z) for x, z in pts]
    right = [pose.at(x, -w(z), z) for x, z in pts]
    inside = pose.at((a[0] + d[0]) / 2, 0, (a[1] + b[1]) / 2)
    faces = [tuple(left), tuple(right)]
    for k in range(4):
        j = (k + 1) % 4
        faces.append((left[k], left[j], right[j], right[k]))
    return [Facet(f, colour, inside, gloss) for f in faces]


def _ap_show_groups(p: Painter, groups: Sequence[Sequence[Facet]]) -> None:
    for group in groups:
        _air_show(p, group)


def _ap_terminal_walls(p: Painter, t: Terminal) -> None:
    """The terminal's glazed walls: the airside wall a curtain of glass on slim white mullions
    over a stone plinth, the departures floor's edge across it, and the landside end a wall of
    glass rising to the curve of the roof with its doors under a canopy."""
    long = t.v1 - t.v0
    side = Face(AIR_SITE, t.u1, t.v0, False)
    top = t.roof(t.u1) - 0.35
    _pane(p, side, 0, long, 0, top, AP_GLASS)
    _pane(p, side, 0, long, top * 0.55, top, shade(AP_SKY_GLASS, 0.92), k=1.0)
    _pane(p, side, 0, long, top * 0.8, top, AP_SKY_GLASS)
    for z0, z1, tone in ((0.6, 3.6, (236, 220, 170)), (5.0, 7.6, (226, 230, 226))):
        _pane(p, side, 0.3, long - 0.3, z0, z1, shade(tone, 0.55))
    _pane(p, side, 0, long, 0, 0.6, AP_PLINTH)
    _pane(p, side, 0, long, 4.1, 4.7, AP_STEEL_WHITE)
    for s in _air_steps(0, long, round(long / 1.6)):
        _rod(p, side, (s, 0.6), (s, top), 0.1, AP_FRAME)
    for z in (2.6, 7.2, 9.8):
        if z < top:
            _rod(p, side, (0, z), (long, z), 0.06, AP_FRAME)
    end = Face(AIR_SITE, t.u0, t.v0, True)
    deep = t.u1 - t.u0
    us = _air_steps(0, deep, 18)
    outline = [end.at(0, 0), end.at(deep, 0)] + [
        end.at(s, t.roof(t.u0 + s) - 0.35) for s in reversed(us)
    ]
    p.polygon(outline, AP_GLASS)
    sky = [end.at(s, max(4.7, t.roof(t.u0 + s) - 0.35) * 0.62 + 2.4) for s in us]
    sky += [end.at(s, t.roof(t.u0 + s) - 0.35) for s in reversed(us)]
    p.polygon(sky, shade(AP_SKY_GLASS, 1.04))
    for s in _air_steps(0, deep, 7):
        _rod(p, end, (s, 0.4), (s, t.roof(t.u0 + s) - 0.35), 0.1, AP_FRAME)
    for z in (2.8, 7.0, 10.0):
        pts = [s for s in us if t.roof(t.u0 + s) - 0.35 > z]
        if pts:
            _rod(p, end, (pts[0], z), (pts[-1], z), 0.07, AP_FRAME)
    _pane(p, end, 0, deep, 4.1, 4.7, AP_STEEL_WHITE)
    _pane(p, end, 0, deep, 0, 0.4, AP_PLINTH)
    for s0 in (deep / 2 - 2.2, deep / 2 + 0.2):
        _pane(p, end, s0, s0 + 2.0, 0.4, 2.5, (40, 52, 66))
        _rod(p, end, (s0 + 1.0, 0.4), (s0 + 1.0, 2.5), 0.08, AP_FRAME)
    a, b = deep / 2 - 3.2, deep / 2 + 3.2
    canopy = [end.at(a, 3.2), end.at(b, 3.2), end.at(b, 3.2, 2.6), end.at(a, 3.2, 2.6)]
    p.polygon(canopy, shade(AP_STEEL_WHITE, 1.02))
    p.polygon(
        [end.at(a, 3.2, 2.6), end.at(b, 3.2, 2.6), end.at(b, 2.9, 2.6), end.at(a, 2.9, 2.6)],
        shade(AP_STEEL_WHITE, 0.9),
    )
    for s in (a + 0.3, b - 0.3):
        _bar(p, end.at(s, 0, 2.3), end.at(s, 2.9, 2.3), 0.12 * M, (90, 94, 100))
    _pane(p, end, deep / 2 - 2.4, deep / 2 + 2.4, 3.4, 4.0, (36, 72, 150))
    x, y = end.at(deep / 2 - 1.6, 3.7)
    _ap_plane_sign(p, x, y, 0.5 * M)


def _ap_plane_sign(p: Painter, x: float, y: float, r: float) -> None:
    """A little white aeroplane pictogram centred on (x, y), `r` across its wings."""
    white = (250, 250, 250)
    _bar(p, (x - r, y + r * 0.5), (x + r, y - r * 0.5), r * 0.28, white)
    _bar(p, (x - r * 0.45, y - r * 0.4), (x + r * 0.15, y + r * 0.45), r * 0.3, white)


def _ap_columns(p: Painter, t: Terminal) -> None:
    """White steel columns standing in pairs like a V under the roof's brim along the airside."""
    u = t.u1 + t.reach - 0.8
    z = t.roof(u) - 0.4
    for v in _air_steps(t.v0 + 1.2, t.v1 - 1.2, 4):
        foot = _ap_at(u, v)
        for dv in (-1.1, 1.1):
            _bar(p, foot, _ap_at(u, v + dv, z), 0.22 * M, AP_STEEL_WHITE)
        _bar(
            p,
            (foot[0] + 0.05 * M, foot[1]),
            _ap_at(u, v - 0.3, 2.0),
            0.1 * M,
            shade(AP_STEEL_WHITE, 0.8),
        )


def _ap_roof(p: Painter, t: Terminal) -> None:
    """The terminal's curving roof: panes of glass between white steel ribs from eave to brim,
    solid white bands along its eaves and crest, purlins along it, and a white fascia round its
    edge."""
    v0, v1 = t.v0 - 0.8, t.v1 + 0.5
    us = _air_steps(t.ua, t.ub, 26)
    inside = ((t.u0 + t.u1) / 2, (t.v0 + t.v1) / 2, t.wall - 3)
    crest = max(us, key=t.roof)
    strips = []
    for ua, ub in itertools.pairwise(us):
        mid = (ua + ub) / 2
        solid = mid < t.ua + 1.2 or mid > t.ub - 1.0 or abs(mid - crest) < 0.6
        colour, gloss = (AP_STEEL_WHITE, 0.3) if solid else (AP_ROOF_GLASS, 0.9)
        strips.append(
            Facet(
                (
                    (ua, v0, t.roof(ua)),
                    (ub, v0, t.roof(ub)),
                    (ub, v1, t.roof(ub)),
                    (ua, v1, t.roof(ua)),
                ),
                colour,
                inside,
                gloss,
            )
        )
    _air_show(p, strips, ordered=False)
    for v in _air_steps(v0 + 0.15, v1 - 0.15, round((v1 - v0) / 2.2)):
        pts = [_ap_at(u, v, t.roof(u) + 0.03) for u in us]
        for a, b in itertools.pairwise(pts):
            _bar(p, a, b, 0.16 * M, AP_STEEL_WHITE)
    for f in (0.22, 0.38, 0.62, 0.78):
        u = t.ua + (t.ub - t.ua) * f
        _bar(
            p,
            _ap_at(u, v0, t.roof(u) + 0.03),
            _ap_at(u, v1, t.roof(u) + 0.03),
            0.07 * M,
            shade(AP_ROOF_GLASS, 0.86),
        )
    edge = [_ap_at(u, v0, t.roof(u)) for u in us] + [
        _ap_at(u, v0, t.roof(u) - 0.5) for u in reversed(us)
    ]
    p.polygon(edge, AP_STEEL_WHITE)
    lip = Face(AIR_SITE, t.ub, v0, False)
    _pane(p, lip, 0, v1 - v0, t.roof(t.ub) - 0.5, t.roof(t.ub), AP_STEEL_WHITE)


def _ap_link(p: Painter, u0: float, u1: float, v: float) -> None:
    """The fixed glass corridor carrying passengers from the terminal's departures floor out to
    a jet bridge's rotunda, on slim legs."""
    lit = Face(AIR_SITE, u0, v - 1.2, True)
    leg = u0 + 0.8 * (u1 - u0)
    _bar(p, _ap_at(leg, v), _ap_at(leg, v, 4.4), 0.35 * M, (150, 154, 160))
    _air_show(p, _air_block(u0, u1, v - 1.2, v + 1.2, 4.4, 7.2, AP_BRIDGE_GLASS, 0.8))
    _pane(p, lit, 0, u1 - u0, 4.4, 5.0, AP_BRIDGE)
    _pane(p, lit, 0, u1 - u0, 6.8, 7.2, AP_BRIDGE)
    for s in _air_steps(0, u1 - u0, max(1, round((u1 - u0) / 1.2))):
        _rod(p, lit, (s, 5.0), (s, 6.8), 0.07, AP_FRAME)
    _air_show(p, _air_block(u0, u1, v - 1.25, v + 1.25, 7.2, 7.45, shade(AP_BRIDGE, 1.05), 0.3))


def _ap_rotunda(p: Painter, u: float, v: float) -> None:
    """A jet bridge's rotunda: a drum on a stout column, on which the bridge swings."""
    _air_show(p, _air_prism(u, v, 0, 4.2, 0.45, 0.45, 10, (150, 154, 160), 0.2))
    _air_show(p, _air_prism(u, v, 4.0, 7.3, 1.9, 1.9, 14, AP_BRIDGE, 0.3))
    _air_show(p, _air_prism(u, v, 7.3, 7.6, 2.0, 1.8, 14, shade(AP_BRIDGE, 1.08), 0.3))


def _ap_quad(
    pose: AirPose, x0: float, x1: float, y: float, z0: float, z1: float, colour: RGB, gloss: float
) -> Facet:
    """A flat panel on the side `y` of a body in `pose`'s own way, from `x0` to `x1` along it and
    `z0` to `z1` up it, seen only from outside."""
    points = (pose.at(x0, y, z0), pose.at(x1, y, z0), pose.at(x1, y, z1), pose.at(x0, y, z1))
    return Facet(points, colour, pose.at((x0 + x1) / 2, 0, (z0 + z1) / 2), gloss)


def _ap_near(pose: AirPose) -> int:
    """Which side of a body in `pose`, left 1 or right -1, faces the eye."""
    return 1 if pose.side(1) > 0 else -1


def _ap_section(
    p: Painter, pose: AirPose, x0: float, x1: float, half: float, high: float, tone: RGB
) -> None:
    """One boxed steel section of a jet bridge from `x0` to `x1` along `pose`: a band of windows
    along its side and the ribs where its panels meet across its side and roof."""
    _air_show(p, _air_solid(pose, x0, x1, -half, half, 0, high, tone, 0.35))
    y = _ap_near(pose) * (half + 0.01)
    _air_show(
        p, [_ap_quad(pose, x0 + 0.3, x1 - 0.3, y, high * 0.42, high * 0.78, AP_BRIDGE_GLASS, 0.8)]
    )
    rib = shade(tone, 0.8)
    for x in _air_steps(x0 + 0.05, x1 - 0.05, max(2, round((x1 - x0) / 1.6))):
        _bar(
            p,
            AIR_SITE.at(*pose.at(x, y * 1.01, 0)),
            AIR_SITE.at(*pose.at(x, y * 1.01, high)),
            0.09 * M,
            rib,
        )
        _bar(
            p,
            AIR_SITE.at(*pose.at(x, -half, high + 0.01)),
            AIR_SITE.at(*pose.at(x, half, high + 0.01)),
            0.09 * M,
            shade(tone, 0.92),
        )


def _ap_tunnel(p: Painter, start: P3, cab: AirPose, sign: bool, wheels_at: float = 0.78) -> None:
    """A telescopic jet bridge from `start` (u, v, floor height) at its rotunda to its `cab`: two
    boxed steel sections, the outer sliding over the inner, with a band of windows along their
    sides, a drive leg on a wheeled bogie near the cab, and the cab with its glazed sides and the
    dark bellows hood it closes round an aircraft's door, the gate's sign on its side if
    `sign`."""
    end = cab.at(-1.6, 0, 0)
    du, dv, dz = end[0] - start[0], end[1] - start[1], end[2] - start[2]
    flat = math.hypot(du, dv)
    heading = math.degrees(math.atan2(dv, du))
    pitch = math.degrees(math.atan2(dz, flat))
    pose = AirPose(start[0], start[1], heading, start[2], pitch)
    long = math.hypot(flat, dz)
    leg_top = pose.at(long * wheels_at, 0, -0.1)
    bogie = AirPose(leg_top[0], leg_top[1], heading + 90, 0)
    wheels: list[Facet] = []
    for y in (-0.7, 0.7):
        wheels += _air_wheel(bogie, 0, y, 0.45)
    groups = [wheels, _air_solid(bogie, -0.45, 0.45, -1.2, 1.2, 0.45, 0.85, (70, 72, 78))]
    for y in (-0.8, 0.8):
        a = bogie.at(0, y, 0.85)
        groups.append(
            _air_solid(
                AirPose(a[0], a[1], heading, 0),
                -0.13,
                0.13,
                -0.13,
                0.13,
                0.85,
                leg_top[2],
                (120, 124, 130),
            )
        )
    toward = _air_dot(pose.at(1, 0, 0), EYE) > _air_dot(pose.at(0, 0, 0), EYE)

    def sections() -> None:
        parts = [
            (0.6, long * 0.62, 1.4, 2.9, AP_BRIDGE),
            (long * 0.55, long + 0.15, 1.25, 2.7, shade(AP_BRIDGE, 0.95)),
        ]
        for x0, x1, half, high, tone in parts if toward else parts[::-1]:
            _ap_section(p, pose, x0, x1, half, high, tone)
        if sign:
            y = _ap_near(pose) * 1.42
            _air_show(
                p, [_ap_quad(pose, long * 0.12, long * 0.4, y, 2.05, 2.65, (28, 60, 140), 0.3)]
            )
            x, yy = AIR_SITE.at(*pose.at(long * 0.2, y * 1.01, 2.35))
            p.blob(x - 0.22 * M, yy - 0.22 * M, x + 0.22 * M, yy + 0.22 * M, (244, 200, 40))

    def head() -> None:
        near = _ap_near(cab)
        bellows = (70, 70, 74)
        _air_show(p, _air_solid(cab, 1.0, 1.7, -1.25, 1.25, 0.15, 2.55, bellows, 0.15))
        for x in (1.18, 1.36, 1.54):
            _bar(
                p,
                AIR_SITE.at(*cab.at(x, near * 1.26, 0.15)),
                AIR_SITE.at(*cab.at(x, near * 1.26, 2.55)),
                0.06 * M,
                shade(bellows, 1.35),
            )
        _air_show(p, _air_solid(cab, -1.6, 1.0, -1.6, 1.6, -0.1, 2.8, shade(AP_BRIDGE, 1.02), 0.35))
        _air_show(p, [_ap_quad(cab, -1.3, 0.8, near * 1.61, 1.2, 2.35, AP_BRIDGE_GLASS, 0.8)])
        _air_show(p, _air_solid(cab, -1.7, 1.05, -1.7, 1.7, 2.8, 2.95, shade(AP_BRIDGE, 1.1), 0.3))

    _ap_show_groups(p, groups)
    if toward:
        sections()
        head()
    else:
        head()
        sections()


def _ap_fin_badge(pose: AirPose) -> list[Facet]:
    """The airline's badge on the fin's left face: a white disc with a red swallow in it."""
    a = JET
    x = -a.length / 2 + a.fin_root + 0.2
    s = (x / a.length) + 0.5
    r, zc = _air_radius(a, s)
    base = zc + r * 0.9
    cx = x - a.fin_root * 0.55 - a.fin_sweep * 0.45
    cz = base + a.fin_high * 0.5
    y = 0.16
    disc = tuple(
        pose.at(
            cx + 1.25 * math.cos(2 * math.pi * k / 16),
            y,
            cz + 1.25 * math.sin(2 * math.pi * k / 16),
        )
        for k in range(16)
    )
    inside = pose.at(cx, -1, cz)
    bird = (
        pose.at(cx + 0.9, y + 0.01, cz + 0.15),
        pose.at(cx - 0.2, y + 0.01, cz + 0.55),
        pose.at(cx - 0.85, y + 0.01, cz + 0.05),
        pose.at(cx - 0.15, y + 0.01, cz + 0.2),
        pose.at(cx - 0.55, y + 0.01, cz - 0.6),
        pose.at(cx + 0.2, y + 0.01, cz - 0.05),
    )
    return [Facet(disc, (246, 246, 246), inside, 0.3), Facet(bird, AP_LIVERY.fin, inside, 0.3)]


def _ap_belt_loader(pose: AirPose, rise: float) -> list[list[Facet]]:
    """A belt loader: a low white chassis on four tyres carrying a black conveyor belt sloping
    up to `rise` at its front, railed along its sides."""
    wheels: list[Facet] = []
    for x in (-1.6, 1.6):
        for y in (-0.8, 0.8):
            wheels += _air_wheel(pose, x, y, 0.32)
    chassis = _air_solid(pose, -2.6, 2.4, -0.85, 0.85, 0.3, 0.75, (236, 236, 232), 0.3)
    seat = _air_solid(pose, -1.0, 0.0, 0.2, 0.85, 0.75, 1.6, (60, 64, 72), 0.4)
    belt_pose = AirPose(
        *pose.at(-2.4, 0, 0)[:2], pose.heading, 0.8, math.degrees(math.atan2(rise - 0.8, 5.6))
    )
    belt = _air_solid(
        belt_pose, 0, math.hypot(5.6, rise - 0.8), -0.4, 0.4, 0, 0.22, (36, 36, 40), 0.2
    )
    rails = [
        Facet(
            tuple(belt_pose.at(x, y, z) for x, z in ((0, 0.2), (5.9, 0.2), (5.9, 0.6), (0, 0.6))),
            (232, 190, 50),
            belt_pose.at(3, 0, 0.4),
        )
        for y in (-0.42, 0.42)
    ]
    return [wheels, chassis, seat, belt, rails]


def _ap_baggage_train(pose: AirPose, carts: int) -> list[list[Facet]]:
    """A baggage tractor towing `carts` dollies along its way, each carrying an aluminium
    container with its canvas door and its sloped foot."""
    groups: list[list[Facet]] = []
    wheels: list[Facet] = []
    for x in (-0.7, 0.7):
        for y in (-0.6, 0.6):
            wheels += _air_wheel(pose, x, y, 0.3)
    groups.append(wheels)
    groups.append(_air_solid(pose, -1.1, 1.2, -0.65, 0.65, 0.3, 0.95, (236, 196, 50), 0.3))
    groups.append(_air_solid(pose, -1.1, -0.2, -0.65, 0.65, 0.95, 1.9, (52, 60, 74), 0.6))
    groups.append(_air_solid(pose, -1.15, -0.15, -0.7, 0.7, 1.9, 1.98, (236, 196, 50), 0.3))
    for k in range(carts):
        x = -2.0 - 2.9 * k
        dolly: list[Facet] = []
        for dx in (-0.9, 0.9):
            for y in (-0.6, 0.6):
                dolly += _air_wheel(pose, x - 1.1 + dx, y, 0.2)
        groups.append(dolly)
        groups.append(_air_solid(pose, x - 2.2, x, -0.8, 0.8, 0.35, 0.5, (70, 74, 80), 0.2))
        groups.append(_air_solid(pose, x - 0.05, x + 0.5, -0.05, 0.05, 0.35, 0.42, (70, 74, 80)))
        c = _ap_frustum(
            pose,
            (x - 2.05, 0.5),
            (x - 2.05, 2.1),
            (x - 0.15, 2.1),
            (x - 0.15, 0.5),
            0.74,
            0.74,
            (196, 202, 210),
            0.6,
        )
        groups.append(c)
        door = (52, 96, 170) if k % 2 == 0 else (204, 210, 216)
        groups.append(_air_solid(pose, x - 1.95, x - 0.25, -0.76, -0.74, 0.65, 1.95, door, 0.2))
    return groups


def _ap_floodlight(p: Painter, u: float, v: float, high: float) -> None:
    """An apron floodlight mast: a slim grey pole with a frame of lamps at its head."""
    _air_show(p, _air_prism(u, v, 0, high, 0.32, 0.2, 8, (176, 180, 186), 0.3))
    x, y = _ap_at(u, v, high)
    w = 1.3 * M
    p.polygon(
        [(x - w, y - 0.3 * M), (x + w, y - 0.3 * M), (x + w, y + 0.5 * M), (x - w, y + 0.5 * M)],
        (90, 94, 102),
    )
    for k in range(4):
        lx = x - w + (k + 0.5) * 2 * w / 4
        p.blob(lx - 0.22 * M, y - 0.12 * M, lx + 0.22 * M, y + 0.32 * M, (250, 246, 220))


def _ap_tree(p: Painter, u: float, v: float, rng: random.Random, high: float = 6.0) -> None:
    """A small round-headed tree planted in the car park."""
    x, y = _ap_at(u, v)
    _bar(p, (x, y), (x, y - high * 0.45 * M), 0.25 * M, (96, 74, 54))
    cx, cy = x, y - high * 0.62 * M
    r = high * 0.3 * M
    p.blob(cx - r, cy - r * 1.1, cx + r, cy + r * 0.9, (46, 84, 40))
    for _ in range(9):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0, 0.6)
        bx, by = cx + r * d * math.cos(a), cy + r * d * math.sin(a) - 0.2 * r
        rr = r * rng.uniform(0.3, 0.45)
        lit = -(bx - cx) - (by - cy)
        tone = (96, 140, 62) if lit > 0.2 * r else (70, 116, 52) if lit > -0.3 * r else (52, 94, 44)
        p.blob(bx - rr, by - rr, bx + rr, by + rr, tone)


def _ap_car_park(p: Painter, t: Terminal, rng: random.Random) -> None:
    """The car park before the terminal's landside end: a paved footway along the end wall, a
    drop-off lane with a bus waiting at the kerb, and a row of cars parked in white bays, a tree
    at its far corner."""
    u0, u1 = t.u1 + 0.5, t.u1 + 11.4
    v0 = AP_REACH[0] + 0.5 - u0
    _ap_flat(
        p, [(t.u0 + 1.5, t.v0 - 1.8), (u1, t.v0 - 1.8), (u1, t.v0), (t.u0 + 1.5, t.v0)], AP_KERB
    )
    _ap_flat(p, [(u0, v0), (u1, v0), (u1, t.v0 - 1.8), (u0, t.v0 - 1.8)], AP_ASPHALT)
    _ap_line(p, (u0, t.v0 - 1.85), (u1, t.v0 - 1.85), 0.12, shade(AP_KERB, 0.7))
    row = v0 + 5.0
    _ap_dashes(p, (u0 + 0.5, row + 1.7), (u1 - 0.5, row + 1.7), 1.0, 0.8, 0.12, AP_WHITE)
    bays = 4
    width = (u1 - u0 - 0.4) / bays
    for k in range(bays + 1):
        u = u0 + 0.2 + k * width
        _ap_line(p, (u, v0 + 0.2), (u, row - 0.1), 0.12, AP_WHITE)
    _ap_tree(p, u1 - 0.6, v0 - 0.6, rng, 6.5)


def _ap_cars(p: Painter, t: Terminal, rng: random.Random) -> None:
    """The cars parked in the car park's bays and the airport bus at the kerb."""
    u0, u1 = t.u1 + 0.5, t.u1 + 11.4
    v0 = AP_REACH[0] + 0.5 - u0
    bays = 4
    width = (u1 - u0 - 0.4) / bays
    picks = list(AP_CAR_COLOURS)
    rng.shuffle(picks)
    cars = []
    for k in range(bays):
        if k == 2:
            continue
        u = u0 + 0.2 + (k + 0.5) * width + rng.uniform(-0.12, 0.12)
        v = v0 + 2.6 + rng.uniform(-0.15, 0.15)
        cars.append(AirPose(u, v, 90 + rng.uniform(-3, 3), 0))
    for k, pose in enumerate(sorted(cars, key=lambda c: c.v - c.u, reverse=True)):
        _ap_show_groups(p, _ap_car(pose, picks[k]))
    _ap_show_groups(p, _ap_bus(AirPose(u0 + 5.6, t.v0 - 3.7, 0, 0)))


def _ap_bus(pose: AirPose) -> list[list[Facet]]:
    """An airport bus 9 m long: a white body with a long band of dark windows, a blue skirt and
    a pale roof with its air conditioning box."""
    wheels: list[Facet] = []
    for x in (-2.9, 2.9):
        for y in (-1.15, 1.15):
            wheels += _air_wheel(pose, x, y, 0.48)
    skirt = _air_solid(pose, -4.5, 4.5, -1.25, 1.25, 0.35, 1.1, (40, 88, 168), 0.5)
    body = _air_solid(pose, -4.5, 4.5, -1.25, 1.25, 1.1, 3.0, (240, 242, 244), 0.5)
    near = _ap_near(pose)
    glass = [_ap_quad(pose, -4.2, 3.6, near * 1.26, 1.55, 2.6, (40, 52, 66), 0.9)]
    end = 4.51 if _air_dot(pose.at(1, 0, 0), EYE) > _air_dot(pose.at(0, 0, 0), EYE) else -4.51
    front = AirPose(*pose.at(end, 0, 0)[:2], pose.heading + 90, 0)
    glass.append(_ap_quad(front, -1.1, 1.1, 0, 1.3 if end > 0 else 1.6, 2.7, (40, 52, 66), 0.9))
    roof = _air_solid(pose, -1.5, 1.2, -0.8, 0.8, 3.0, 3.35, (214, 218, 222), 0.3)
    return [wheels, skirt, body, glass, roof]


def _ap_fence(p: Painter, a: tuple[float, float], b: tuple[float, float]) -> None:
    """The airside fence 2.4 m high from `a` to `b`: galvanised posts every 2.5 m with chain-link
    mesh between them and strands of wire along their cranked tops."""
    long = math.dist(a, b)
    n = max(1, round(long / 2.5))
    ends = [_ap_at(*a), _ap_at(*b)]
    p.glaze(
        [ends[0], ends[1], (ends[1][0], ends[1][1] - 2.3 * M), (ends[0][0], ends[0][1] - 2.3 * M)],
        (150, 156, 160),
        0.2,
    )
    for k in range(n + 1):
        x, y = (
            ends[0][0] + (ends[1][0] - ends[0][0]) * k / n,
            ends[0][1] + (ends[1][1] - ends[0][1]) * k / n,
        )
        _bar(p, (x, y), (x, y - 2.4 * M), 0.1 * M, (150, 154, 158))
    for z in (0.1, 2.3, 2.45):
        _bar(
            p,
            (ends[0][0], ends[0][1] - z * M),
            (ends[1][0], ends[1][1] - z * M),
            0.05 * M,
            (130, 134, 138),
        )


def airport() -> Sprite:
    """A modern airport's gate in true size: a terminal walled in glass on slim white mullions
    under a roof of glass curving up from its landside eave and out over the airside on V-shaped
    white columns; an airliner in its airline's white, red and grey nosed in to the terminal on
    its yellow lead-in line, a jet bridge swung out from its rotunda to its front door and a
    second folded back by the next stand; the control tower with its wide glass cab rising
    behind; on the apron a pushback tug, a fuel truck, a belt loader at the hold and a baggage
    train of containers; a taxi lane behind the stand lit along its edge in blue; a floodlight
    mast; and before the terminal's end a bus at the kerb and the car park behind the airside
    fence."""
    rng = random.Random(11)
    p = Painter(64, 96, (32, 64))
    up, vp = AP_PLANE
    t = Terminal(up - 27.0, up - 18.75, vp - 12.6, vp + 9.4, overhang=0.5)
    pose = AirPose(up, vp, 180, 2.9)
    tower = (t.u0 - 4.5, t.v0 + 15.0, 27.0)
    rot1 = (t.u1 + 3.4, t.v0 + 1.2)
    rot2 = (t.u1 + 3.4, vp + 6.0)
    cab1 = AirPose(up - 11.2, vp - 3.65, 90, 2.4)
    cab2 = AirPose(rot2[0] + 4.6, rot2[1] + 4.4, 15, 3.4)
    tug = _air_tug(AirPose(up - 12.0, vp - 6.6, 0, 0))
    tanker = _air_tanker(AirPose(up - 5.4, vp - 11.8, 180, 0))
    belt = _ap_belt_loader(AirPose(up + 7.0, vp - 4.9, 90, 0), 1.7)
    train = _ap_baggage_train(AirPose(up + 12.6, vp - 8.6, 0, 0), 2)
    _ap_ground(p, t)
    _ap_car_park(p, t, rng)
    outline_uv = [
        (t.u1 - 1, t.v0 - 14),
        (up + 21, t.v0 - 14),
        (up + 21, t.v1 + 4),
        (t.u1 - 1, t.v1 + 4),
    ]
    outline = [_ap_at(u, v) for u, v in _ap_kept(outline_uv)]
    roof_pts = [
        (u, v, t.roof(u)) for u in _air_steps(t.ua, t.ub, 8) for v in (t.v0 - 0.8, t.v1 + 0.5)
    ]
    roof_pts += [(t.ua, v, 0.0) for v in (t.v0, t.v1)] + [(t.ub, v, 0.0) for v in (t.v0, t.v1)]
    shapes = [_air_thrown(roof_pts)]
    things = (
        [_air_parts(JET, pose, AP_LIVERY)] + list(tug) + list(tanker) + list(belt) + list(train)
    )
    for group in things:
        shapes += [panel.points for panel in group]
    _air_cast(p, outline, shapes, 0.3)
    _air_tower(p, *tower)
    _ap_terminal_walls(p, t)
    _ap_columns(p, t)
    _ap_link(p, t.u1, rot1[0] - 1.6, rot1[1])
    _ap_link(p, t.u1, rot2[0] - 1.6, rot2[1])
    _ap_roof(p, t)
    _ap_rotunda(p, *rot2)
    _ap_tunnel(p, (rot2[0], rot2[1], 4.4), cab2, False, 0.7)
    _ap_floodlight(p, up - 3.0, vp + 13.0, 16.0)
    _air_aircraft(p, JET, pose, AP_LIVERY)
    _air_show(p, _ap_fin_badge(pose))
    _ap_tunnel(p, (rot1[0], rot1[1], 4.4), cab1, True)
    _ap_rotunda(p, *rot1)
    _ap_cars(p, t, rng)
    _ap_fence(p, (t.u1 + 11.8, AP_REACH[0] + 0.5 - t.u1 - 0.5), (t.u1 + 11.8, t.v0 - 0.4))
    for group in sorted([tug, tanker, belt, train], key=lambda g: -_ap_depth(g)):
        _ap_show_groups(p, group)
    return p.sprite()


def _ap_depth(groups: Sequence[Sequence[Facet]]) -> float:
    """How far back a vehicle stands, for drawing the furthest first."""
    points = [q for g in groups for f in g for q in f.points]
    return -sum(_air_dot(q, EYE) for q in points) / max(1, len(points))


# The sushi hut ---------------------------------------------------------------------------

SU_TIMBER: RGB = (70, 48, 36)
SU_POST: RGB = (52, 36, 28)
SU_BOARD: RGB = (92, 66, 48)
SU_PLASTER: RGB = (236, 230, 214)
SU_GLOW: RGB = (252, 226, 168)
SU_KAWARA: RGB = (74, 78, 90)
SU_GRANITE: RGB = (170, 168, 160)
SU_GRAVEL: RGB = (206, 200, 186)
SU_NOREN: RGB = (246, 244, 238)
SU_LANTERN: RGB = (228, 54, 42)
SU_SALMON: RGB = (244, 138, 108)
SU_RICE: RGB = (250, 248, 240)
SU_TUNA: RGB = (196, 46, 58)
SU_EGG: RGB = (240, 200, 84)
SU_BAMBOO: RGB = (150, 168, 84)
SU_LEAVES: tuple[RGB, RGB, RGB] = ((46, 86, 40), (74, 124, 52), (118, 162, 70))
SU_CEDAR: RGB = (176, 132, 88)

# Where the door stands along the eating house's front, in metres from its lit end.
SU_DOOR = (3.7, 5.2)


@dataclass(frozen=True)
class Hut:
    """The eating house's body on u0..u1, v0..v1, its walls `wall` high on a stone plinth, under
    a tiled roof whose ridge runs along u `ridge` high, falling `rise` to eaves `eave` out from the
    walls, its gable ends `verge` out, its eaves curving up `lift` at their corners."""

    u0: float
    u1: float
    v0: float
    v1: float
    wall: float = 3.6
    ridge: float = 6.0
    rise: float = 2.5
    eave: float = 0.75
    verge: float = 0.55
    lift: float = 0.5

    def roof(self, s: float, t: float, side: int) -> P3:
        """A point of the roof `s` of the way along the ridge from its lit end and `t` of the way
        from the ridge down to the eave, on the front (-1) or back (1) slope: steep under the
        ridge and flattening to the eaves, which sweep up at the corners."""
        ua, ub = self.u0 - self.verge, self.u1 + self.verge
        half = (self.v1 - self.v0) / 2 + self.eave
        end = abs(2 * s - 1) ** 4
        u = ua + (ub - ua) * s + (2 * s - 1) * 0.25 * end * t
        v = (self.v0 + self.v1) / 2 + side * (half * t + 0.2 * end * t)
        z = self.ridge - self.rise * (1.55 * t - 0.55 * t * t) + self.lift * end * t * t
        return u, v, z


def _su_slope(p: Painter, h: Hut, side: int, colour: RGB) -> None:
    """One slope of the roof: tiles in rows of round tiles running down it, a dark line of tile
    ends along its eave and the white mortar of the ridge's foot."""
    ns, nt = 16, 7
    inside = ((h.u0 + h.u1) / 2, (h.v0 + h.v1) / 2, h.wall - 1.0)
    facets = []
    for i in range(ns):
        for j in range(nt):
            s0, s1, t0, t1 = i / ns, (i + 1) / ns, j / nt, (j + 1) / nt
            facets.append(
                Facet(
                    (
                        h.roof(s0, t0, side),
                        h.roof(s1, t0, side),
                        h.roof(s1, t1, side),
                        h.roof(s0, t1, side),
                    ),
                    colour,
                    inside,
                    0.25,
                )
            )
    _air_show(p, facets)
    if side > 0:
        return
    rows = round((h.u1 - h.u0 + 2 * h.verge) / 0.32)
    for k in range(1, rows):
        s = k / rows
        pts = [_ap_at(*h.roof(s, t, side)) for t in _air_steps(0.04, 1.0, 6)]
        for a, b in itertools.pairwise(pts):
            _bar(p, a, b, 0.07 * M, shade(colour, 0.74))
        x, y = pts[-1]
        p.blob(x - 0.1 * M, y - 0.06 * M, x + 0.1 * M, y + 0.12 * M, shade(colour, 0.6))
    eave = [_ap_at(*h.roof(s, 1.0, side)) for s in _air_steps(0, 1, 24)]
    for a, b in itertools.pairwise(eave):
        _bar(p, (a[0], a[1] + 0.06 * M), (b[0], b[1] + 0.06 * M), 0.14 * M, shade(colour, 0.55))


def _su_roof(p: Painter, h: Hut) -> None:
    """The tiled roof: the back slope, the plastered gable under the shaded verge with its timber
    frame and dark bargeboards, the front slope, and a thick ridge of tiles ending in raised
    onigawara."""
    _su_slope(p, h, 1, shade(SU_KAWARA, 0.92))
    gable = Face(AIR_SITE, h.u1, h.v0, False)
    deep = h.v1 - h.v0
    pts = [gable.at(0, h.wall - 0.05), gable.at(deep, h.wall - 0.05)]
    for k in range(13):
        t = k / 12
        side = 1 if t < 0.5 else -1
        tt = abs(1 - 2 * t)
        u, v, z = h.roof(
            1 - h.verge / (h.u1 - h.u0 + 2 * h.verge), tt * (deep / 2) / (deep / 2 + h.eave), side
        )
        pts.append(gable.at(v - h.v0, z - 0.15))
    p.polygon(pts, gable.tone(SU_PLASTER))
    mid = deep / 2
    z_top = h.ridge - 0.3
    for a, b in (
        ((0, h.wall + 0.05), (deep, h.wall + 0.05)),
        ((mid, h.wall), (mid, z_top)),
        ((mid - 1.0, h.wall + 0.9), (mid + 1.0, h.wall + 0.9)),
    ):
        _rod(p, gable, a, b, 0.16, SU_TIMBER)
    for s in (mid - 1.2, mid + 1.2):
        _rod(p, gable, (s, h.wall), (s, h.wall + 0.9), 0.1, SU_TIMBER)
    _pane(p, gable, mid - 0.35, mid + 0.35, h.wall + 1.1, h.wall + 1.5, (60, 44, 36))
    _su_slope(p, h, -1, SU_KAWARA)
    for side in (-1, 1):
        verge = [_ap_at(*h.roof(1.0, t, side)) for t in _air_steps(0, 1, 8)]
        for a, b in itertools.pairwise(verge):
            _bar(
                p,
                (a[0] + 0.04 * M, a[1] + 0.1 * M),
                (b[0] + 0.04 * M, b[1] + 0.1 * M),
                0.22 * M,
                SU_POST,
            )
    ua, ub = h.u0 - h.verge + 0.15, h.u1 + h.verge - 0.15
    vm = (h.v0 + h.v1) / 2
    _air_show(
        p,
        _air_block(
            ua, ub, vm - 0.22, vm + 0.22, h.ridge - 0.1, h.ridge + 0.3, shade(SU_KAWARA, 0.8), 0.3
        ),
    )
    _bar(
        p,
        _ap_at(ua, vm - 0.23, h.ridge - 0.05),
        _ap_at(ub, vm - 0.23, h.ridge - 0.05),
        0.07 * M,
        (214, 212, 206),
    )
    for u in (ua, ub):
        _air_show(
            p,
            _air_block(
                u - 0.25,
                u + 0.25,
                vm - 0.3,
                vm + 0.3,
                h.ridge + 0.2,
                h.ridge + 0.75,
                shade(SU_KAWARA, 0.7),
                0.3,
            ),
        )
        x, y = _ap_at(u, vm - 0.3, h.ridge + 0.75)
        p.polygon(
            [(x - 0.3 * M, y), (x + 0.45 * M, y - 0.3 * M), (x + 0.3 * M, y + 0.1 * M)],
            shade(SU_KAWARA, 0.62),
        )


def _su_lantern(p: Painter, x: float, y: float) -> None:
    """A red paper lantern 0.9 m tall hung by a cord from (x, y): red paper glowing on its ribs
    in a warm halo, black caps top and bottom and a black brushstroke down its front."""
    m = M
    p.soft([(x - 0.8 * m, y + 0.1 * m, x + 0.8 * m, y + 1.7 * m)], (255, 128, 72), 0.4, 0.4)
    _bar(p, (x, y), (x, y + 0.3 * m), 0.05 * m, (40, 34, 32))
    top, bottom = y + 0.3 * m, y + 1.2 * m
    p.blob(x - 0.36 * m, top, x + 0.36 * m, bottom, SU_LANTERN)
    p.blob(x - 0.27 * m, top + 0.1 * m, x + 0.08 * m, bottom - 0.3 * m, shade(SU_LANTERN, 1.22))
    p.blob(x - 0.15 * m, top + 0.18 * m, x - 0.02 * m, top + 0.45 * m, (255, 196, 150))
    for f in (0.28, 0.5, 0.72):
        yy = top + (bottom - top) * f
        w = 0.36 * m * math.sqrt(1 - (2 * f - 1) ** 2)
        _bar(p, (x - w, yy), (x + w, yy), 0.03 * m, shade(SU_LANTERN, 0.75))
    for yy in (top, bottom):
        p.rect(x - 0.2 * m, yy - 0.07 * m, x + 0.2 * m, yy + 0.07 * m, (36, 30, 30))
    _bar(
        p, (x + 0.05 * m, top + 0.28 * m), (x + 0.03 * m, bottom - 0.22 * m), 0.07 * m, (40, 24, 24)
    )


def _su_front(p: Painter, h: Hut) -> None:
    """The lit front of the eating house: posts of dark timber, a sliding shoji front of paper
    glowing between its lattice, the door under a white noren with a salmon-red mark, and a
    display window of sushi on white plates over a low board."""
    f = Face(AIR_SITE, h.u0, h.v0, True)
    long = h.u1 - h.u0
    z0 = 0.35
    door = SU_DOOR
    _pane(p, f, 0, long, z0, h.wall, SU_TIMBER)
    _pane(p, f, 0.25, door[0] - 0.1, z0 + 0.45, 2.75, SU_GLOW)
    for s in _air_steps(0.25, door[0] - 0.1, 8):
        _rod(p, f, (s, z0 + 0.45), (s, 2.75), 0.05, SU_TIMBER)
    for z in _air_steps(z0 + 0.45, 2.75, 6)[1:-1]:
        _rod(p, f, (0.25, z), (door[0] - 0.1, z), 0.04, SU_TIMBER)
    _pane(p, f, 0.25, door[0] - 0.1, z0, z0 + 0.45, SU_BOARD)
    _rod(p, f, ((door[0] + 0.15) / 2, z0 + 0.45), ((door[0] + 0.15) / 2, 2.75), 0.1, SU_POST)
    _pane(p, f, door[0], door[1], z0, 2.45, (92, 64, 44))
    _pane(p, f, door[0] + 0.1, door[1] - 0.55, z0 + 0.1, 2.35, (248, 220, 160))
    for s in _air_steps(door[1] - 0.55, door[1] - 0.05, 3):
        _rod(p, f, (s, z0 + 0.1), (s, 2.35), 0.05, SU_POST)
    _pane(p, f, door[0] + 0.1, door[1] - 0.55, z0 + 0.1, 0.9, (176, 140, 100))
    a, b = door[0] - 0.05, door[1] + 0.05
    _rod(p, f, (a - 0.1, 2.5), (b + 0.1, 2.5), 0.08, SU_CEDAR, 0.15)
    for k in range(3):
        s0 = a + (b - a) * k / 3 + 0.03
        s1 = a + (b - a) * (k + 1) / 3 - 0.03
        _pane(p, f, s0, s1, 1.55, 2.46, SU_NOREN, o=0.12)
        _pane(p, f, s0, s1, 1.55, 1.62, shade(SU_NOREN, 0.85), o=0.12)
    x, y = f.at((a + b) / 2, 2.02, 0.13)
    p.blob(x - 0.22 * M, y - 0.22 * M, x + 0.22 * M, y + 0.22 * M, SU_TUNA)
    p.blob(x - 0.1 * M, y - 0.12 * M, x + 0.12 * M, y + 0.1 * M, SU_SALMON)
    w = (door[1] + 0.2, long - 0.25)
    _pane(p, f, w[0], w[1], z0, z0 + 0.5, SU_BOARD)
    _pane(p, f, w[0], w[1], z0 + 0.5, 1.45, (238, 222, 190))
    rng = random.Random(3)
    for row, z in enumerate((0.95, 1.25)):
        n = 6
        for k in range(n):
            s = w[0] + (w[1] - w[0]) * (k + 0.5 + 0.25 * row) / (n + 0.3)
            x, y = f.at(s, z, 0.05)
            p.blob(x - 0.14 * M, y - 0.05 * M, x + 0.14 * M, y + 0.07 * M, SU_RICE)
            top = rng.choice((SU_SALMON, SU_SALMON, SU_TUNA, SU_EGG, (236, 236, 226)))
            p.blob(x - 0.12 * M, y - 0.1 * M, x + 0.1 * M, y - 0.01 * M, top)
    p.glaze(
        [
            f.at(w[0], z0 + 0.5, 0.06),
            f.at(w[1], z0 + 0.5, 0.06),
            f.at(w[1], 1.45, 0.06),
            f.at(w[0], 1.45, 0.06),
        ],
        (190, 220, 236),
        0.22,
    )
    _rod(p, f, (w[0], 1.45), (w[1], 1.45), 0.07, SU_CEDAR)
    _pane(p, f, w[0], w[1], 1.5, 2.75, SU_GLOW)
    for s in _air_steps(w[0], w[1], 6):
        _rod(p, f, (s, 1.5), (s, 2.75), 0.05, SU_TIMBER)
    for z in (1.9, 2.3):
        _rod(p, f, (w[0], z), (w[1], z), 0.04, SU_TIMBER)
    for s in (0.0, door[0] - 0.05, door[1] + 0.1, long):
        _rod(p, f, (s, z0), (s, h.wall), 0.2, SU_POST)
    _rod(p, f, (0, 2.8), (long, 2.8), 0.16, SU_POST)
    p.glaze(
        [f.at(0, 2.35), f.at(long, 2.35), f.at(long, h.wall), f.at(0, h.wall)], (20, 16, 24), 0.35
    )


def _su_side(p: Painter, h: Hut) -> None:
    """The shaded end of the eating house: boards of dark timber between posts, a small window
    of lattice glowing in it, under a rail."""
    f = Face(AIR_SITE, h.u1, h.v0, False)
    deep = h.v1 - h.v0
    _pane(p, f, 0, deep, 0.35, h.wall, SU_TIMBER)
    for s in _air_steps(0.1, deep - 0.1, round(deep / 0.3)):
        _rod(p, f, (s, 0.4), (s, h.wall - 0.1), 0.04, shade(SU_BOARD, 1.1))
    w0, w1 = deep * 0.3, deep * 0.3 + 1.6
    _pane(p, f, w0, w1, 1.2, 2.3, shade(SU_GLOW, 0.95))
    for s in _air_steps(w0, w1, 5):
        _rod(p, f, (s, 1.2), (s, 2.3), 0.05, SU_POST)
    _rod(p, f, (w0, 1.75), (w1, 1.75), 0.04, SU_POST)
    for s in (0.0, deep / 2, deep):
        _rod(p, f, (s, 0.35), (s, h.wall), 0.2, SU_POST)
    _rod(p, f, (0, 2.8), (deep, 2.8), 0.16, SU_POST)
    p.glaze(
        [f.at(0, 2.55), f.at(deep, 2.55), f.at(deep, h.wall), f.at(0, h.wall)], (20, 16, 24), 0.3
    )


def _su_stone_lantern(p: Painter, u: float, v: float) -> None:
    """A little stone lantern 1.5 m high: a square foot, a round shaft, a platform, a firebox
    with its window glowing, a wide cap with upturned corners and a jewel on top."""
    stone = (158, 156, 148)
    _air_show(p, _air_block(u - 0.3, u + 0.3, v - 0.3, v + 0.3, 0, 0.18, shade(stone, 0.95), 0.1))
    _air_show(p, _air_prism(u, v, 0.18, 0.75, 0.12, 0.1, 8, stone, 0.1))
    _air_show(p, _air_block(u - 0.26, u + 0.26, v - 0.26, v + 0.26, 0.75, 0.86, stone, 0.1))
    _air_show(p, _air_block(u - 0.18, u + 0.18, v - 0.18, v + 0.18, 0.86, 1.18, stone, 0.1))
    x, y = _ap_at(u - 0.05, v - 0.19, 1.02)
    p.rect(x - 0.08 * M, y - 0.1 * M, x + 0.08 * M, y + 0.1 * M, (250, 214, 130))
    cap = [
        (u - 0.42, v - 0.42, 1.2),
        (u + 0.42, v - 0.42, 1.2),
        (u + 0.42, v + 0.42, 1.2),
        (u - 0.42, v + 0.42, 1.2),
    ]
    top = (u, v, 1.45)
    inside = (u, v, 1.0)
    _air_show(
        p,
        [Facet((cap[k], cap[(k + 1) % 4], top), shade(stone, 0.95), inside, 0.1) for k in range(4)],
    )
    for cu, cv, _ in cap:
        x, y = _ap_at(cu, cv, 1.2)
        p.blob(x - 0.05 * M, y - 0.12 * M, x + 0.05 * M, y + 0.02 * M, shade(stone, 0.85))
    x, y = _ap_at(u, v, 1.45)
    p.blob(x - 0.08 * M, y - 0.18 * M, x + 0.08 * M, y, shade(stone, 1.08))


def _su_bench(p: Painter, u: float, v: float) -> None:
    """A wooden bench 1.8 m long along the wall, a red cloth laid over its seat."""
    wood = (136, 98, 66)
    for du in (0.1, 1.6):
        for dv in (0.05, 0.4):
            _air_show(
                p,
                _air_block(u + du, u + du + 0.08, v + dv, v + dv + 0.08, 0, 0.42, shade(wood, 0.8)),
            )
    _air_show(p, _air_block(u, u + 1.8, v, v + 0.5, 0.42, 0.48, wood, 0.2))
    _air_show(p, _air_block(u + 0.05, u + 1.75, v - 0.02, v + 0.52, 0.48, 0.5, (196, 40, 44), 0.1))
    f = Face(AIR_SITE, u + 0.05, v - 0.02, True)
    _pane(p, f, 0, 1.7, 0.3, 0.5, (178, 34, 40))


def _su_bamboo(p: Painter, u: float, v: float, rng: random.Random, stems: int) -> None:
    """A clump of bamboo: slim green culms ringed at their nodes, leaning a little, with sprays of
    narrow leaves at their heads."""
    culms = []
    for _ in range(stems):
        cu, cv = u + rng.uniform(-0.7, 0.7), v + rng.uniform(-0.7, 0.7)
        culms.append((cu, cv, rng.uniform(4.0, 6.2), rng.uniform(-0.25, 0.25)))
    culms.sort(key=lambda c: c[0] - c[1])
    for cu, cv, high, lean in culms:
        foot = _ap_at(cu, cv)
        tip = _ap_at(cu + lean, cv - lean, high)
        _bar(p, foot, tip, 0.09 * M, SU_BAMBOO)
        _bar(
            p,
            (foot[0] - 0.02 * M, foot[1]),
            (tip[0] - 0.02 * M, tip[1]),
            0.03 * M,
            shade(SU_BAMBOO, 1.25),
        )
        for k in range(1, int(high / 0.6)):
            f = k * 0.6 / high
            x, y = foot[0] + (tip[0] - foot[0]) * f, foot[1] + (tip[1] - foot[1]) * f
            _bar(p, (x - 0.07 * M, y), (x + 0.07 * M, y), 0.05 * M, shade(SU_BAMBOO, 0.7))
        for _ in range(16):
            f = rng.uniform(0.45, 1.0)
            x, y = foot[0] + (tip[0] - foot[0]) * f, foot[1] + (tip[1] - foot[1]) * f
            for _ in range(5):
                a = rng.uniform(-2.6, -0.5) if rng.random() < 0.5 else rng.uniform(0.5, 2.6)
                d = rng.uniform(0.35, 0.6) * M
                ex, ey = (
                    x + d * math.cos(a) * 1.3,
                    y + d * abs(math.sin(a)) * 0.6 + rng.uniform(-0.1, 0.25) * M,
                )
                tone = SU_LEAVES[rng.randrange(3)]
                nx, ny = -(ey - y), ex - x
                nl = math.hypot(nx, ny) or 1
                w = 0.05 * M
                p.polygon(
                    [
                        (x, y),
                        ((x + ex) / 2 + nx / nl * w, (y + ey) / 2 + ny / nl * w),
                        (ex, ey),
                        ((x + ex) / 2 - nx / nl * w, (y + ey) / 2 - ny / nl * w),
                    ],
                    tone,
                )


def _su_carp(
    p: Painter,
    pole: tuple[float, float],
    z: float,
    long: float,
    body: RGB,
    belly: RGB,
    heading: float,
) -> None:
    """A carp streamer `long` metres long tied to the pole at `z`, filled by the wind and flying
    out along `heading`, drooping a little: its open mouth ringed in white, a great eye, scales
    and a forked tail fin."""
    pose = AirPose(pole[0], pole[1], heading, z, -10)
    r = long * 0.16
    profile = (
        (0, r * 0.92),
        (0.12, r),
        (0.4, r * 0.95),
        (0.7, r * 0.62),
        (0.88, r * 0.34),
        (1, r * 0.3),
    )
    tube = _air_tube(pose, long, 0, 0, 0, profile, body, 0.4, 12)
    _air_show(p, tube)
    near = _ap_near(pose)
    for k in range(5):
        x = long * (0.22 + 0.13 * k)
        rr = r * (0.95 - 0.5 * (k / 5) ** 1.5)
        for j in (-1, 1):
            a, b = (
                pose.at(x - 0.12 * long / 5, near * rr * 0.6, j * rr * 0.6),
                pose.at(x, near * rr * 1.0, 0),
            )
            _bar(p, _ap_at(*a), _ap_at(*b), 0.05 * M, shade(body, 0.7))
    belly_pts = [
        pose.at(long * f, near * r * 0.85 * w, -r * 0.55 * w)
        for f, w in ((0.05, 1.0), (0.35, 0.95), (0.65, 0.65), (0.8, 0.4))
    ]
    for a, b in itertools.pairwise(belly_pts):
        _bar(p, _ap_at(*a), _ap_at(*b), 0.12 * M, belly)
    ex, ey = _ap_at(*pose.at(long * 0.1, near * r * 0.98, r * 0.3))
    p.blob(ex - 0.12 * M, ey - 0.12 * M, ex + 0.12 * M, ey + 0.12 * M, (250, 250, 250))
    p.blob(ex - 0.06 * M, ey - 0.06 * M, ex + 0.06 * M, ey + 0.06 * M, (24, 24, 28))
    mouth = [
        _ap_at(*pose.at(0, r * math.sin(2 * math.pi * k / 12), r * math.cos(2 * math.pi * k / 12)))
        for k in range(13)
    ]
    for a, b in itertools.pairwise(mouth):
        _bar(p, a, b, 0.07 * M, (246, 246, 240))
    tail = [
        pose.at(long * 0.98, 0, r * 0.2),
        pose.at(long * 1.3, 0, r * 0.9),
        pose.at(long * 1.18, 0, 0),
        pose.at(long * 1.3, 0, -r * 0.8),
        pose.at(long * 0.98, 0, -r * 0.2),
    ]
    _air_show(p, [Facet(tuple(tail), shade(body, 0.9), None, 0.2)])


def _su_koinobori(p: Painter, u: float, v: float, high: float) -> None:
    """A carp streamer pole: a slim pole with a gilt ball and a spoked wheel at its head, a
    streamer of five colours under it and two carp flying in the wind, salmon pink and red."""
    _air_show(p, _air_prism(u, v, 0, high, 0.08, 0.05, 6, (196, 176, 130), 0.3))
    x, y = _ap_at(u, v, high)
    for k in range(6):
        a = math.pi * k / 6
        _bar(
            p,
            (x - 0.35 * M * math.cos(a), y - 0.12 * M * math.sin(a) - 0.1 * M),
            (x + 0.35 * M * math.cos(a), y + 0.12 * M * math.sin(a) - 0.1 * M),
            0.04 * M,
            (220, 190, 90),
        )
    p.blob(x - 0.12 * M, y - 0.45 * M, x + 0.12 * M, y - 0.2 * M, (236, 196, 80))
    heading = 20
    pose = AirPose(u, v, heading, high - 0.5, -12)
    colours = ((40, 80, 170), (240, 240, 236), (200, 40, 44), (240, 200, 60), (50, 140, 80))
    for k, colour in enumerate(colours):
        z0, z1 = -0.08 * k, -0.08 * (k + 1)
        pts = [
            pose.at(0, 0, z0),
            pose.at(3.0, 0, z0 - 0.15 + 0.12 * k),
            pose.at(3.0, 0, z1 - 0.15 + 0.12 * k),
            pose.at(0, 0, z1),
        ]
        _air_show(p, [Facet(tuple(pts), colour, None, 0.1)])
    _su_carp(p, (u, v), high - 1.7, 3.2, SU_SALMON, SU_RICE, heading + 4)
    _su_carp(p, (u, v), high - 3.3, 2.7, (204, 44, 48), (246, 220, 200), heading - 6)


def sushi_hut() -> Sprite:
    """A small Japanese sushi house of dark timber on a granite plinth under a roof of grey
    kawara tiles, its eaves sweeping up at the corners and its ridge ending in raised tiles: a
    sliding shoji front glowing between its lattice, the door under a white noren with a salmon-
    red mark, a display window of sushi on white plates, red paper lanterns either side of the
    door; before it a raked gravel yard with stepping stones, a bench with a red cloth, a little
    stone lantern and a clump of bamboo, and a pole flying a salmon-pink and a red carp
    streamer."""
    rng = random.Random(5)
    p = Painter(44, 44, (22, 30))
    h = Hut(18.2, 27.2, 20.6, 27.0)
    yard = [
        (h.u0 - 1.4, h.v0 - 3.2),
        (h.u1 + 2.6, h.v0 - 3.2),
        (h.u1 + 2.6, h.v1 + 0.6),
        (h.u0 - 1.4, h.v1 + 0.6),
    ]
    _air_flat(p, yard, SU_GRAVEL)
    for k in range(1, 8):
        v = h.v0 - 3.2 + 0.4 * k
        _bar(p, _ap_at(h.u0 - 1.3, v), _ap_at(h.u1 + 2.5, v), 0.04 * M, shade(SU_GRAVEL, 0.9))
    for a, b in itertools.pairwise([yard[3], yard[0], yard[1], yard[2]]):
        _bar(p, _ap_at(*a), _ap_at(*b), 0.16 * M, (128, 124, 116))
    mid = h.u0 + (SU_DOOR[0] + SU_DOOR[1]) / 2
    for su, sv, r in (
        (mid, h.v0 - 0.6, 0.42),
        (mid - 0.3, h.v0 - 1.5, 0.36),
        (mid + 0.1, h.v0 - 2.4, 0.36),
    ):
        x, y = _ap_at(su, sv)
        p.blob(x - r * M, y - r * M * 0.45, x + r * M, y + r * M * 0.6, (112, 110, 106))
        p.blob(x - r * M, y - r * M * 0.55, x + r * M, y + r * M * 0.45, (142, 140, 134))
    body = [(u, v, z) for u in (h.u0, h.u1) for v in (h.v0, h.v1) for z in (0, h.ridge)]
    _air_cast(p, [_ap_at(u, v) for u, v in yard], [_air_thrown(body)], 0.3)
    _su_bamboo(p, h.u0 - 0.6, h.v1 - 0.6, rng, 7)
    _su_koinobori(p, h.u1 + 1.7, h.v1 - 0.4, 9.0)
    _air_show(
        p, _air_block(h.u0 - 0.2, h.u1 + 0.2, h.v0 - 0.2, h.v1 + 0.2, 0, 0.35, SU_GRANITE, 0.1)
    )
    _su_side(p, h)
    _su_front(p, h)
    x, y = Face(AIR_SITE, h.u0, h.v0, True).at((SU_DOOR[0] + SU_DOOR[1]) / 2, 0.18, 0.55)
    p.polygon(
        [(x - 0.7 * M, y), (x, y - 0.35 * M), (x + 0.7 * M, y), (x, y + 0.35 * M)], (190, 186, 176)
    )
    _su_roof(p, h)
    for s in (SU_DOOR[0] - 0.3, SU_DOOR[1] + 0.3):
        _su_lantern(p, *Face(AIR_SITE, h.u0, h.v0, True).at(s, 3.0, 0.6))
    _su_bench(p, h.u0 + SU_DOOR[1] + 0.8, h.v0 - 1.0)
    _su_stone_lantern(p, h.u0 - 0.6, h.v0 - 1.2)
    _su_bamboo(p, h.u0 - 0.9, h.v0 + 0.6, rng, 5)
    return p.sprite()
