"""Gasworks, small, big and mega, built like models on a layout and measured in metres by the
house (parts.METRE): coal gasworks of the nineteenth and twentieth centuries. The tell is the
gasholder, a great bell of iron plates telescoping out of its water tank inside a lattice frame of
iron guide columns ringed with girders, painted a muted green; beside it a long retort house of
sooty brick under slates with a louvred ventilator along its ridge and the retorts glowing through
its door, the purifier boxes and condenser pipes the gas is cleaned in, heaps of black coal and
grey coke, and a little blue gas flame burning on a flare stand."""

import math
import random
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art import grounds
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
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

GAS_GUIDE_GREEN: RGB = (74, 106, 92)
GAS_GUIDE_BLUE: RGB = (84, 100, 116)
GAS_BELL_GREY: RGB = (128, 140, 132)
GAS_BELL_BLUE: RGB = (118, 132, 142)
GAS_TANK_BRICK: RGB = (118, 66, 52)
GAS_COPING: RGB = (168, 162, 148)
GAS_WATER: RGB = (34, 44, 50)
GAS_BRICK: RGB = (136, 70, 54)
GAS_RUBBED_BRICK: RGB = (172, 100, 74)
GAS_BLUE_BRICK: RGB = (64, 66, 80)
GAS_SLATE: RGB = (74, 76, 88)
GAS_GLASS: RGB = (42, 50, 60)
GAS_LOUVRE: RGB = (58, 54, 54)
GAS_COAL: RGB = (42, 40, 44)
GAS_COKE: RGB = (104, 102, 100)
GAS_COAL_DUST: RGB = (64, 60, 60)
GAS_PIPE: RGB = (56, 60, 64)
GAS_CONDENSER_IRON: RGB = (90, 94, 98)
GAS_PURIFIER: RGB = (82, 92, 90)
GAS_RETORT_DARK: RGB = (30, 24, 24)
GAS_RETORT_GLOW: RGB = (252, 150, 56)
GAS_WHITE_HEAT: RGB = (255, 222, 140)
GAS_FLAME: RGB = (64, 126, 246)
GAS_FLAME_CORE: RGB = (200, 230, 255)
GAS_LAMP_GREEN: RGB = (44, 70, 56)
GAS_LAMP_LIGHT: RGB = (255, 232, 160)
GAS_SOOT: RGB = (26, 22, 24)
GAS_STONE_KEY: RGB = (184, 176, 158)
GAS_DOOR_TIMBER: RGB = (92, 72, 58)
GAS_WAGON_BODY: RGB = (116, 62, 46)
GAS_BALLAST: RGB = (130, 122, 112)
GAS_SLEEPER: RGB = (76, 60, 48)
GAS_RAIL: RGB = (150, 150, 156)

# The ground angles of the wall of a round thing the eye sees: from its left edge round its front
# to its right edge.
GAS_FRONT_ARC = (-3 * math.pi / 4, math.pi / 4)


def _gas_ring(f: Frame, u: float, v: float, r: float, t: float, z: float) -> Point:
    """The point `r` out from (u, v) at ground angle `t` and `z` up."""
    return f.at(u + r * math.cos(t), v + r * math.sin(t), z)


def _gas_light(t: float, sheen: float = 0.0) -> float:
    """How bright a round wall shows facing ground angle `t`: as bright as a lit wall facing
    straight out of the lit side, as dark as a shaded wall facing the shaded side, darker still
    turning away, with a glint of `sheen` on painted iron."""
    return 0.8 - 0.22 * math.sin(t) + sheen * math.exp(-(((t + 1.95) / 0.34) ** 2))


def _gas_depth(t: float) -> float:
    """How near the eye the point of a ring at ground angle `t` stands, from -1 behind to 1 in
    front."""
    return (math.cos(t) - math.sin(t)) / math.sqrt(2)


def _gas_drum(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    z0: float,
    z1: float,
    colour: RGB,
    sheen: float = 0.0,
    steps: int = 30,
) -> None:
    """The wall of a round thing `r` across from its axis at (u, v), from `z0` up to `z1`, shaded
    round from its lit side to its dark one."""
    ts = np.linspace(*GAS_FRONT_ARC, steps + 1)
    for a, b in pairwise(ts):
        tone = shade(colour, _gas_light((a + b) / 2, sheen))
        p.polygon(
            [
                _gas_ring(f, u, v, r, a, z0),
                _gas_ring(f, u, v, r, b, z0),
                _gas_ring(f, u, v, r, b, z1),
                _gas_ring(f, u, v, r, a, z1),
            ],
            tone,
        )


def _gas_disc(
    p: Painter, f: Frame, u: float, v: float, r: float, z: float, colour: RGB, steps: int = 48
) -> None:
    """A flat round top `r` across from (u, v), `z` up."""
    p.polygon(
        [_gas_ring(f, u, v, r, t, z) for t in np.linspace(0, 2 * math.pi, steps, endpoint=False)],
        colour,
    )


def _gas_hoop(
    p: Painter, f: Frame, u: float, v: float, r: float, z: float, wide: float, colour: RGB
) -> None:
    """A band `wide` high round the front of a round wall `r` across at `z`, such as a seam."""
    _gas_drum(p, f, u, v, r + 0.02, z - wide / 2, z + wide / 2, colour, steps=20)


def _gas_dome(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    z: float,
    rise: float,
    colour: RGB,
    rings: int = 9,
    sectors: int = 36,
) -> None:
    """A shallow dome `r` across on a round wall's top at `z`, rising `rise` to its crown, lit on
    the side it leans towards the light: the crown of a gasholder."""

    def at(rho: float, t: float) -> Point:
        return _gas_ring(f, u, v, r * rho, t, z + rise * (1 - rho * rho))

    for i in range(rings):
        r0, r1 = 1 - i / rings, 1 - (i + 1) / rings
        tilt = 2 * rise * (r0 + r1) / 2 / r
        for j in range(sectors):
            t0, t1 = 2 * math.pi * j / sectors, 2 * math.pi * (j + 1) / sectors
            tm = (t0 + t1) / 2
            tone = 1.0 + tilt * (-1.1 * math.sin(tm) - 0.6 * math.cos(tm))
            p.polygon([at(r0, t0), at(r0, t1), at(r1, t1), at(r1, t0)], shade(colour, tone))
    for rho in (0.45, 0.78):
        pts = [at(rho, t) for t in np.linspace(-0.9 * math.pi, 0.3 * math.pi, 18)]
        for a, b in pairwise(pts):
            _bar(p, a, b, 0.06 * METRE, shade(colour, 0.84))


def _gas_column(
    p: Painter, f: Frame, u: float, v: float, high: float, colour: RGB, wide: float = 1.0
) -> None:
    """A guide column of a gasholder's frame standing on (u, v), `high` tall: a stone pier, two
    iron flanges laced together in a zigzag, a cap plate and a finial."""
    m = METRE
    _hall(
        p, f, (u - 0.75, u + 0.75, v - 0.75, v + 0.75), 0, 0.9, GAS_COPING, shade(GAS_COPING, 1.12)
    )
    x, y0 = f.at(u, v, 0.9)
    y1 = f.at(u, v, high)[1]
    half = wide * m / 2
    step = wide * m * 1.2
    y, k = y0, 0
    while y - step > y1 - 0.01:
        left, right = (x - half, y), (x + half, y - step)
        if k % 2:
            left, right = (x - half, y - step), (x + half, y)
        _bar(p, left, right, 0.1 * m, shade(colour, 0.9))
        y, k = y - step, k + 1
    _bar(p, (x - half, y0), (x - half, y1), 0.26 * m, shade(colour, 1.14))
    _bar(p, (x + half, y0), (x + half, y1), 0.26 * m, shade(colour, 0.8))
    p.polygon(
        [
            (x - half - 0.25 * m, y1),
            (x + half + 0.25 * m, y1),
            (x + half + 0.25 * m, y1 - 0.3 * m),
            (x - half - 0.25 * m, y1 - 0.3 * m),
        ],
        shade(colour, 1.05),
    )
    _bar(p, (x, y1 - 0.3 * m), (x, y1 - 1.0 * m), 0.2 * m, colour)
    p.blob(x - 0.2 * m, y1 - 1.3 * m, x + 0.2 * m, y1 - 0.9 * m, shade(colour, 1.2))


def _gas_girder(
    p: Painter,
    f: Frame,
    a: tuple[float, float],
    b: tuple[float, float],
    z: float,
    deep: float,
    colour: RGB,
) -> None:
    """A lattice girder from the column on `a` to the one on `b`, its top `z` up and `deep` deep:
    two chords and a zigzag of struts between them."""
    m = METRE
    top = f.at(*a, z), f.at(*b, z)
    low = f.at(*a, z - deep), f.at(*b, z - deep)

    def on(edge: tuple[Point, Point], s: float) -> Point:
        return edge[0][0] + (edge[1][0] - edge[0][0]) * s, edge[0][1] + (
            edge[1][1] - edge[0][1]
        ) * s

    n = max(2, round(math.dist(a, b) / deep))
    for k in range(n):
        s0, s1 = k / n, (k + 1) / n
        start, end = (on(low, s0), on(top, s1)) if k % 2 else (on(top, s0), on(low, s1))
        _bar(p, start, end, 0.09 * m, shade(colour, 0.92))
    _bar(p, *low, 0.15 * m, shade(colour, 0.88))
    _bar(p, *top, 0.2 * m, shade(colour, 1.1))


def _gas_frame(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    ring: float,
    angles: list[float],
    tiers: list[float],
    colour: RGB,
    front: bool,
) -> None:
    """The half of a gasholder's guide frame behind its bell, or in front of it if `front`: the
    columns standing `ring` out from (u, v) at `angles`, tied at each of `tiers` by lattice
    girders and braced between them by crossed rods."""
    m = METRE
    feet = [(u + ring * math.cos(t), v + ring * math.sin(t)) for t in angles]
    high = tiers[-1]
    levels = [1.2, *tiers]
    n = len(angles)
    bays = []
    for k in range(n):
        a, b = angles[k], angles[(k + 1) % n]
        mid = math.atan2(math.sin(a) + math.sin(b), math.cos(a) + math.cos(b))
        if (_gas_depth(mid) >= 0) == front:
            bays.append((_gas_depth(mid), feet[k], feet[(k + 1) % n], mid))
    for _, fa, fb, mid in sorted(bays):
        tone = shade(colour, _gas_light(mid) if front else 0.72)
        for lo, hi in pairwise(levels):
            _bar(p, f.at(*fa, lo), f.at(*fb, hi - 0.9), 0.08 * m, shade(tone, 0.9))
            _bar(p, f.at(*fa, hi - 0.9), f.at(*fb, lo), 0.08 * m, shade(tone, 0.9))
        for z in tiers:
            _gas_girder(p, f, fa, fb, z, 0.9, tone)
    posts = [
        (_gas_depth(t), foot, t)
        for foot, t in zip(feet, angles, strict=True)
        if (_gas_depth(t) >= 0) == front
    ]
    for _, (cu, cv), t in sorted(posts):
        tone = shade(colour, _gas_light(t) if front else 0.76)
        _gas_column(p, f, cu, cv, high, tone)


def _gas_bell(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    tank: float,
    lifts: tuple[float, ...],
    bell: RGB,
    tank_wall: RGB,
    spiral: int = 0,
    guide: RGB = GAS_GUIDE_GREEN,
) -> list[tuple[float, float]]:
    """A gasholder's water tank `tank` high and `r` + 0.7 across round (u, v), and its bell of
    telescoping `lifts` of riveted iron plates riding out of it, each lift's grip a cup of water
    round its top that the next lift rises out of, under a domed crown with a handrail. A tank of
    brick is banded in courses; one of steel (`spiral` rails) is stiffened by upright standards and
    ringed by a railed walk at its top, and each lift climbs `spiral` helical rails, turning
    alternately left and right, on rollers mounted on the rim below it. Returns each lift's radius
    and the height of its top."""
    m = METRE
    tank_r = r + 0.7
    near = np.linspace(*GAS_FRONT_ARC, 24)
    p.glaze(
        [_gas_ring(f, u, v, tank_r + 0.7, t, 0) for t in near]
        + [_gas_ring(f, u, v, tank_r, t, 0) for t in near[::-1]],
        (20, 18, 24),
        0.3,
    )
    _gas_drum(p, f, u, v, tank_r, 0, tank, tank_wall, sheen=0.06 if spiral else 0.0)
    if spiral:
        for z in np.arange(1.4, tank - 0.3, 1.4):
            _gas_hoop(p, f, u, v, tank_r, z, 0.07, shade(tank_wall, 0.8))
        for t in np.linspace(*GAS_FRONT_ARC, 26)[1:-1]:
            _bar(
                p,
                _gas_ring(f, u, v, tank_r + 0.15, t, 0.1),
                _gas_ring(f, u, v, tank_r + 0.15, t, tank - 0.2),
                0.16 * m,
                shade(tank_wall, _gas_light(t, 0.06) * 0.86),
            )
    else:
        for z in np.arange(0.5, tank - 0.3, 0.45):
            _gas_hoop(p, f, u, v, tank_r, z, 0.04, shade(tank_wall, 0.82))
    _gas_drum(p, f, u, v, tank_r + 0.18, tank - 0.3, tank, GAS_COPING)
    _gas_disc(p, f, u, v, tank_r + 0.18, tank, shade(GAS_COPING, 1.08))
    _gas_disc(p, f, u, v, tank_r - 0.15, tank, GAS_WATER)
    tops = []
    z = tank - 0.1
    for i, high in enumerate(lifts):
        ri = r - 0.6 * i
        top = z + high
        _gas_drum(p, f, u, v, ri, z, top, bell, sheen=0.07)
        for seam in np.arange(z + 1.3, top - 0.9, 1.3):
            _gas_hoop(p, f, u, v, ri, seam, 0.07, shade(bell, 0.84))
        if spiral:
            _gas_helices(
                p,
                f,
                u,
                v,
                ri,
                z,
                top - (0.9 if i < len(lifts) - 1 else 0.3),
                spiral,
                1 if i % 2 == 0 else -1,
                guide,
            )
        if i < len(lifts) - 1:
            _gas_drum(p, f, u, v, ri + 0.3, top - 0.9, top, shade(bell, 0.9), sheen=0.06)
            _gas_hoop(p, f, u, v, ri + 0.3, top - 0.9, 0.08, shade(bell, 0.62))
            _gas_disc(p, f, u, v, ri + 0.3, top, shade(bell, 1.12))
            _gas_disc(p, f, u, v, ri + 0.12, top, GAS_WATER)
            z = top - 0.1
        tops.append((ri, top))
    if spiral:
        walk = [
            _gas_ring(f, u, v, tank_r + 0.55, t, tank + 1.0)
            for t in np.linspace(*GAS_FRONT_ARC, 30)
        ]
        for a, b in pairwise(walk):
            _bar(p, a, b, 0.07 * m, shade(guide, 0.8))
        for t in np.linspace(*GAS_FRONT_ARC, 20)[1:-1]:
            _bar(
                p,
                _gas_ring(f, u, v, tank_r + 0.55, t, tank),
                _gas_ring(f, u, v, tank_r + 0.55, t, tank + 1.0),
                0.06 * m,
                shade(guide, 0.8),
            )
        _gas_drum(p, f, u, v, tank_r + 0.6, tank - 0.15, tank, shade(guide, 0.9), steps=24)
    ri, top = tops[-1]
    _gas_hoop(p, f, u, v, ri, top - 0.2, 0.25, shade(bell, 0.74))
    rise = 0.09 * ri
    _gas_dome(p, f, u, v, ri, top, rise, shade(bell, 1.08))
    _hall(
        p,
        f,
        (u - 0.6, u + 0.6, v - 0.6, v + 0.6),
        top + rise - 0.1,
        top + rise + 0.45,
        shade(bell, 0.9),
        shade(bell, 1.2),
    )
    rail = [_gas_ring(f, u, v, ri - 0.25, t, top + 1.0) for t in np.linspace(*GAS_FRONT_ARC, 22)]
    for a, b in pairwise(rail):
        _bar(p, a, b, 0.07 * m, shade(bell, 0.6))
    for t in np.linspace(*GAS_FRONT_ARC, 12)[1:-1]:
        _bar(
            p,
            _gas_ring(f, u, v, ri - 0.25, t, top + 0.05),
            _gas_ring(f, u, v, ri - 0.25, t, top + 1.0),
            0.06 * m,
            shade(bell, 0.6),
        )
    return tops


def _gas_helices(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    z0: float,
    z1: float,
    rails: int,
    turn: int,
    colour: RGB,
) -> None:
    """The helical guide rails of a spiral-guided lift `r` across from `z0` up to `z1`: `rails`
    of them climbing at 45 degrees, to the left or right by `turn`, each with a roller carriage
    at its foot on the rim below."""
    m = METRE
    lo, hi = GAS_FRONT_ARC
    for k in range(rails):
        start = 2 * math.pi * k / rails
        heights = np.linspace(z0, z1, 40)
        turns = [start + turn * (z - z0) / r for z in heights]
        for (ta, za), (tb, zb) in pairwise(zip(turns, heights, strict=True)):
            a = (ta + math.pi) % (2 * math.pi) - math.pi
            b = a + (tb - ta)
            if lo + 0.06 < min(a, b) and max(a, b) < hi - 0.06:
                tone = shade(colour, _gas_light((a + b) / 2, 0.1))
                _bar(
                    p,
                    _gas_ring(f, u, v, r + 0.12, a, za),
                    _gas_ring(f, u, v, r + 0.12, b, zb),
                    0.24 * m,
                    tone,
                )
        foot = (start + math.pi) % (2 * math.pi) - math.pi
        if lo + 0.1 < foot < hi - 0.1:
            x, y = _gas_ring(f, u, v, r + 0.45, foot, z0 + 0.2)
            q = 0.3 * m
            p.polygon(
                [(x - q, y - q), (x + q, y - q), (x + q, y + q * 0.6), (x - q, y + q * 0.6)],
                shade(colour, 0.55),
            )


def _gas_spiral_holder(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    tank: float,
    lifts: tuple[float, ...],
    rails: int,
    guide: RGB = GAS_GUIDE_BLUE,
    bell: RGB = GAS_BELL_BLUE,
) -> None:
    """A spiral-guided gasholder on (u, v), of the kind built from the 1890s on: no frame round
    it, its tall steel tank stiffened by standards and ringed by a railed walk, and its lifts
    climbing out of it on helical rails."""
    _gas_bell(p, f, u, v, r, tank, lifts, bell, shade(bell, 0.86), rails, guide)


def _gas_rollers(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    tops: list[tuple[float, float]],
    ring: float,
    angles: list[float],
    colour: RGB,
) -> None:
    """The carriages on the top of each lift that run on the guide columns in front: a bracket
    out from the lift's rim to a roller against its column."""
    m = METRE
    for t in angles:
        if _gas_depth(t) < 0:
            continue
        for ri, top in tops:
            near = _gas_ring(f, u, v, ri + 0.2, t, top - 0.2)
            far = _gas_ring(f, u, v, ring - 0.55, t, top + 0.1)
            _bar(p, near, far, 0.18 * m, shade(colour, 0.7))
            p.blob(
                far[0] - 0.22 * m,
                far[1] - 0.22 * m,
                far[0] + 0.22 * m,
                far[1] + 0.22 * m,
                shade(colour, 0.5),
            )


def _gas_holder(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    lifts: tuple[float, ...],
    tiers: list[float],
    columns: int,
    guide: RGB = GAS_GUIDE_GREEN,
    bell: RGB = GAS_BELL_GREY,
    tank: float = 1.6,
) -> None:
    """A column-guided gasholder on (u, v): its bell `r` across of telescoping `lifts` riding out
    of its tank, inside a frame of `columns` lattice guide columns tied by girders at each of
    `tiers`, painted `guide`."""
    ring = r + 1.9
    angles = [2 * math.pi * k / columns - math.pi / 4 + math.pi / columns for k in range(columns)]
    _gas_frame(p, f, u, v, ring, angles, tiers, guide, front=False)
    tops = _gas_bell(p, f, u, v, r, tank, lifts, bell, GAS_TANK_BRICK)
    _gas_rollers(p, f, u, v, tops, ring, angles, guide)
    _gas_frame(p, f, u, v, ring, angles, tiers, guide, front=True)


def _gas_arch_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    glass: RGB = GAS_GLASS,
    warm: bool = True,
) -> None:
    """A tall iron-framed window `wide` across about `s` along a wall, from its sill `z0` up to the
    crown of its round head `z1`, under an arch of rubbed brick with a keystone, its panes dark
    and the lowest of them warmed by the fires inside if `warm`."""
    r = wide / 2
    spring = z1 - r

    def arc(rr: float) -> list[Point]:
        return [
            face.at(s + rr * math.cos(a), spring + rr * math.sin(a))
            for a in np.linspace(0, math.pi, 12)
        ]

    p.polygon(arc(r + 0.34) + arc(r)[::-1], face.tone(GAS_RUBBED_BRICK))
    _pane(p, face, s - 0.16, s + 0.16, z1 - 0.05, z1 + 0.4, GAS_STONE_KEY)
    p.polygon([face.at(s + r, z0), *arc(r), face.at(s - r, z0)], face.tone(glass))
    if warm:
        _pane(p, face, s - r, s + r, z0, z0 + 0.9, (96, 62, 46))
        _pane(p, face, s - r, s + r, z0, z0 + 0.35, (132, 78, 48))
    _pane(p, face, s - r, s - r + 0.16, z0, spring, glass, k=0.55)
    bar = shade(glass, 1.9)
    for k in (-1, 0, 1):
        x = s + k * r / 1.6
        top = spring + math.sqrt(max(0.0, r * r - (x - s) ** 2))
        _rod(p, face, (x, z0), (x, top - 0.05), 0.06, bar)
    z = z0 + 0.6
    while z < spring + r * 0.7:
        half = r if z <= spring else math.sqrt(max(0.0, r * r - (z - spring) ** 2))
        _rod(p, face, (s - half, z), (s + half, z), 0.05, bar)
        z += 0.6
    _ledge(p, face, s - r - 0.18, s + r + 0.18, z0, 0.18, 0.18, GAS_STONE_KEY)


def _gas_retort_door(p: Painter, face: Face, s: float, wide: float, tall: float) -> None:
    """A great arched doorway `wide` and `tall` about `s` along a wall, open on the dark retort
    house within: the iron doors of its retort bench glowing in rows at the back, the hot coke
    drawn out of them glowing on the floor, and its own iron doors slid aside."""
    r = wide / 2
    spring = tall - r

    def arc(rr: float) -> list[Point]:
        return [
            face.at(s + rr * math.cos(a), spring + rr * math.sin(a))
            for a in np.linspace(0, math.pi, 12)
        ]

    p.polygon(arc(r + 0.4) + arc(r)[::-1], face.tone(GAS_RUBBED_BRICK))
    _pane(p, face, s - 0.2, s + 0.2, tall - 0.05, tall + 0.45, GAS_STONE_KEY)
    p.polygon([face.at(s + r, 0), *arc(r), face.at(s - r, 0)], GAS_RETORT_DARK)
    for row, z in enumerate((0.9, 1.7, 2.5)):
        count = 4
        for k in range(count):
            x = s - r * 0.75 + r * 1.5 * (k + 0.5 * (row % 2)) / count
            if abs(x - s) > r * 0.8:
                continue
            _pane(p, face, x - 0.16, x + 0.16, z, z + 0.28, GAS_RETORT_GLOW)
            _pane(p, face, x - 0.08, x + 0.08, z + 0.06, z + 0.2, GAS_WHITE_HEAT)
    _pane(p, face, s - r * 0.8, s + r * 0.5, 0, 0.3, GAS_RETORT_GLOW)
    _pane(p, face, s - r * 0.5, s + r * 0.1, 0.02, 0.18, GAS_WHITE_HEAT)
    door = shade(GAS_RETORT_DARK, 2.4)
    _pane(p, face, s - r - 1.3, s - r - 0.05, 0, spring, door, o=0.12)
    _rod(p, face, (s - r - 1.3, spring), (s - r - 0.05, 0.2), 0.1, shade(door, 1.4), 0.13)
    _rod(
        p,
        face,
        (s - r - 1.3, spring + 0.12),
        (s - r - 0.05, spring + 0.12),
        0.12,
        shade(door, 1.5),
        0.13,
    )


def _gas_retort_house(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    rise: float,
    bays: int,
    rng: random.Random,
    doors: tuple[int, ...] = (),
    end_door: float | None = None,
) -> None:
    """A long retort house of sooty red brick on `ground` (u0, u1, v0, v1), `high` to its eaves,
    divided into `bays` by pilasters on a plinth of blue brick: a tall arched window in each bay
    warmed by the fires inside, or a great open door glowing in each of `doors`, a corbel table under
    its eaves, soot streaking down from them, parapet gables with a round window and a cart door
    at the end, and a slate roof rising `rise` with a louvred ventilator along its ridge."""
    m = METRE
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    k = rise / (deep / 2)
    ridge = high + rise
    vm = (v0 + v1) / 2
    far = Face(f, u0, v0, False)
    p.polygon(
        [far.at(-0.1, high), far.at(deep / 2, ridge + 0.4), far.at(deep + 0.1, high)],
        shade(GAS_BRICK, 0.7),
    )
    _gas_foot(p, f, ground)
    lit, side = _hall(p, f, ground, 0, high, GAS_BRICK)
    _brickwork(p, Wall(lit, long, high), 0.9, high, GAS_BRICK, rng)
    _brickwork(p, Wall(side, deep, high), 0.9, high, shade(GAS_BRICK, 1.0), rng)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.9, GAS_BLUE_BRICK)
        _ledge(p, face, 0, width, 0.95, 0.1, 0.12, GAS_BLUE_BRICK)
    bay = long / bays
    for b in range(bays):
        s = (b + 0.5) * bay
        if b in doors:
            _gas_retort_door(p, lit, s, min(3.4, bay * 0.7), min(5.2, high - 1.8))
        else:
            _gas_arch_window(p, lit, s, 2.1, high - 1.5, min(2.0, bay * 0.48))
    for b in range(bays + 1):
        s = min(max(b * bay, 0.35), long - 0.35)
        _pane(p, lit, s - 0.35, s + 0.35, 0.95, high - 0.2, shade(GAS_BRICK, 1.06), o=0.18)
        p.polygon(
            [
                lit.at(s + 0.35, 0.95),
                lit.at(s + 0.35, 0.95, 0.18),
                lit.at(s + 0.35, high - 0.2, 0.18),
                lit.at(s + 0.35, high - 0.2),
            ],
            shade(GAS_BRICK, 0.74),
        )
        if b < bays:
            _shadow(p, lit, s + 0.35, s + 0.6, 0.95, high - 0.2, 0.12)
    for face, width in ((lit, long), (side, deep)):
        s = 0.25
        while s < width - 0.4:
            _pane(p, face, s, s + 0.28, high - 0.62, high - 0.3, GAS_BRICK, o=0.1, k=1.12)
            s += 0.55
        _ledge(p, face, 0, width, high - 0.2, 0.2, 0.12, shade(GAS_BRICK, 0.9))
        _shadow(p, face, 0, width, high - 1.0, high - 0.2, 0.22)
    for s in np.arange(1.0, long, 2.3):
        reach = rng.uniform(1.2, 3.6)
        p.glaze(
            [
                lit.at(s, high - 0.3),
                lit.at(s + rng.uniform(0.5, 1.2), high - 0.3),
                lit.at(s + 0.3, high - reach),
            ],
            GAS_SOOT,
            0.26,
        )
    for s in (deep * 0.2, deep * 0.8):
        if end_door is None or abs(s - end_door) > 2.6:
            _gas_arch_window(p, side, s, 2.1, high - 1.5, 1.5)
    if end_door is not None:
        _gas_cart_door(p, side, end_door, 3.0, 4.4)
    e = 0.45
    ze = high - e * k
    top = ((0.0, deep / 2 + e), (long, deep / 2 + e))
    back = Slope((u1, v1 + e, ze), (-1, 0), (0, -1), k, long, top)
    front = Slope((u0, v0 - e, ze), (1, 0), (0, 1), k, long, top)
    _roof_plane(p, f, back, shade(GAS_SLATE, 0.62), "slate", rng)
    _roof_plane(p, f, front, GAS_SLATE, "slate", rng)
    _caps(p, f, front, GAS_SLATE)
    _gas_louvres(p, f, u0 + long * 0.12, u1 - long * 0.12, vm, ridge, k, rng)
    gable = [
        side.at(-0.1, high - 0.05),
        side.at(deep + 0.1, high - 0.05),
        side.at(deep / 2, ridge + 0.45),
    ]
    p.polygon(gable, side.tone(GAS_BRICK))
    _brickwork(p, Wall(side, deep, high, ridge + 0.3), high, ridge + 0.3, GAS_BRICK, rng)
    for a, b in (
        (side.at(-0.15, high + 0.05), side.at(deep / 2, ridge + 0.55)),
        (side.at(deep / 2, ridge + 0.55), side.at(deep + 0.15, high + 0.05)),
    ):
        _bar(p, a, b, 0.32 * m, shade(GAS_STONE_KEY, 0.8))
    _bar(
        p,
        side.at(deep / 2, ridge + 0.55),
        side.at(deep / 2, ridge + 1.1),
        0.3 * m,
        shade(GAS_STONE_KEY, 0.8),
    )
    ox, oy = side.at(deep / 2, high + rise * 0.42)
    q = 0.75 * m
    p.ellipse(ox - q * 1.3, oy - q * 1.3, ox + q * 1.3, oy + q * 1.3, side.tone(GAS_RUBBED_BRICK))
    p.ellipse(ox - q, oy - q, ox + q, oy + q, side.tone(GAS_GLASS))
    _bar(p, (ox - q, oy), (ox + q, oy), 0.06 * m, shade(GAS_GLASS, 1.8))
    _bar(p, (ox, oy - q), (ox, oy + q), 0.06 * m, shade(GAS_GLASS, 1.8))


def _gas_cart_door(p: Painter, face: Face, s: float, wide: float, tall: float) -> None:
    """A cart door `wide` and `tall` about `s` along a wall under a segmental arch of rubbed
    brick, its two leaves of boarded timber shut, blackened with coal dust at their foot."""
    r = wide / 2
    arc = [
        face.at(s + (r + 0.35) * math.cos(a), tall - 0.3 + 0.7 * math.sin(a))
        for a in np.linspace(0, math.pi, 9)
    ]
    inner = [
        face.at(s + r * math.cos(a), tall - 0.3 + 0.45 * math.sin(a))
        for a in np.linspace(0, math.pi, 9)
    ]
    p.polygon(arc + inner[::-1], face.tone(GAS_RUBBED_BRICK))
    p.polygon([face.at(s + r, 0), *inner, face.at(s - r, 0)], face.tone(GAS_DOOR_TIMBER))
    for k in range(1, 8):
        x = s - r + wide * k / 8
        _rod(p, face, (x, 0.05), (x, tall - 0.35), 0.05, shade(GAS_DOOR_TIMBER, 0.72))
    _rod(p, face, (s, 0), (s, tall), 0.1, shade(GAS_DOOR_TIMBER, 0.55))
    for z in (0.8, tall - 1.0):
        _rod(p, face, (s - r, z), (s + r, z), 0.14, shade(GAS_DOOR_TIMBER, 0.8))
    _pane(p, face, s - r, s + r, 0, 0.7, shade(GAS_COAL, 1.4))


def _gas_louvres(
    p: Painter,
    f: Frame,
    u0: float,
    u1: float,
    vm: float,
    ridge: float,
    k: float,
    rng: random.Random,
) -> None:
    """A louvred ventilator running along a roof's ridge from `u0` to `u1`: a long box of dark
    timber slats tilted to let the heat and fumes of the retorts out and keep the rain off,
    between posts, under a slate roof of its own."""
    w = 1.15
    zb = ridge - w * k
    top = ridge + 1.6
    lit, side = _hall(p, f, (u0, u1, vm - w, vm + w), zb, top, GAS_LOUVRE)
    long = u1 - u0
    for face, width in ((lit, long), (side, 2 * w)):
        z = zb + 0.2
        while z < top - 0.2:
            _rod(p, face, (0.05, z), (width - 0.05, z), 0.09, shade(GAS_LOUVRE, 1.6))
            _rod(p, face, (0.05, z - 0.08), (width - 0.05, z - 0.08), 0.05, shade(GAS_LOUVRE, 0.6))
            z += 0.26
    for s in np.arange(0, long + 0.01, long / max(2, round(long / 2.2))):
        _rod(p, lit, (s, zb), (s, top), 0.16, shade(GAS_LOUVRE, 1.25))
    kk = 0.7 / w
    e = 0.3
    ze = top - e * kk
    roof_top = ((0.0, w + e), (long + 0.6, w + e))
    back = Slope((u1 + 0.3, vm + w + e, ze), (-1, 0), (0, -1), kk, long + 0.6, roof_top)
    front = Slope((u0 - 0.3, vm - w - e, ze), (1, 0), (0, 1), kk, long + 0.6, roof_top)
    _roof_plane(p, f, back, shade(GAS_SLATE, 0.62), "slate", rng)
    p.polygon(
        [side.at(-e, ze), side.at(2 * w + e, ze), side.at(w, top + 0.7)], side.tone(GAS_LOUVRE)
    )
    _roof_plane(p, f, front, shade(GAS_SLATE, 1.05), "slate", rng)
    _caps(p, f, front, GAS_SLATE)


def _gas_pipe(
    p: Painter,
    f: Frame,
    spots: list[tuple[float, float, float]],
    wide: float,
    colour: RGB = GAS_PIPE,
) -> None:
    """An iron gas main `wide` across along the points `spots` (u, v, z), lit along its upper
    side, with flanged joints at its bends."""
    m = METRE
    points = [f.at(*s) for s in spots]
    for a, b in pairwise(points):
        _bar(p, a, b, wide * m, colour)
    for a, b in pairwise(points):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length, dx / length
        if nx + ny > 0:
            nx, ny = -nx, -ny
        off = wide * m * 0.22
        _bar(
            p,
            (a[0] + nx * off, a[1] + ny * off),
            (b[0] + nx * off, b[1] + ny * off),
            wide * m * 0.24,
            shade(colour, 1.5),
        )
    for x, y in points[1:-1]:
        q = wide * m * 0.62
        p.blob(x - q, y - q, x + q, y + q, shade(colour, 0.85))


def _gas_heap(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    ru: float,
    rv: float,
    high: float,
    colour: RGB,
    rng: random.Random,
    glints: RGB,
    base: float = 0.0,
) -> None:
    """A heap of loose lumps on (u, v) `base` up, `ru` and `rv` out along the ground and `high` at its top,
    lit on the side it faces the light, its surface broken by lumps catching the light in
    `glints` and lumps in shadow."""
    m = METRE
    rings, sectors = 5, 24

    def lump(rho: float, t: float) -> tuple[float, float, float]:
        return (
            u + ru * rho * math.cos(t),
            v + rv * rho * math.sin(t),
            base + high * (1 - rho**1.4),
        )

    facets = []
    for i in range(rings):
        r0, r1 = 1 - i / rings, 1 - (i + 1) / rings
        for j in range(sectors):
            t0, t1 = 2 * math.pi * j / sectors, 2 * math.pi * (j + 1) / sectors
            tm = (t0 + t1) / 2
            spots = [lump(r0, t0), lump(r0, t1), lump(r1, t1), lump(r1, t0)]
            cu = sum(s[0] for s in spots) / 4
            cv = sum(s[1] for s in spots) / 4
            slope = high * 1.4 * ((r0 + r1) / 2) ** 0.4 / max(ru, rv)
            tone = 0.94 + min(0.6, slope) * (-0.55 * math.sin(tm) - 0.35 * math.cos(tm))
            facets.append((cu - cv, spots, tone))
    for _, spots, tone in sorted(facets, key=lambda facet: facet[0]):
        p.polygon([f.at(*s) for s in spots], shade(colour, tone))
    lumps = []
    for _ in range(int(ru * rv * 7)):
        rho, t = math.sqrt(rng.random()) * 0.95, rng.uniform(0, 2 * math.pi)
        if _gas_depth(t) < -0.3 and rho > 0.5:
            continue
        lumps.append((_gas_depth(t) * rho, rho, t, rng.uniform(0.14, 0.26) * m, rng.random()))
    for _, rho, t, q, k in sorted(lumps):
        x, y = f.at(*lump(rho, t))
        top = shade(colour, 1.15) if k < 0.6 else glints
        p.polygon(
            [(x - q, y), (x - 0.2 * q, y - 0.6 * q), (x + q, y - 0.25 * q), (x + 0.2 * q, y)], top
        )
        p.polygon(
            [(x - q, y), (x + 0.2 * q, y), (x + q, y - 0.25 * q), (x + 0.3 * q, y + 0.45 * q)],
            shade(colour, 0.62),
        )


def _gas_coal(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    ru: float,
    rv: float,
    high: float,
    rng: random.Random,
    base: float = 0.0,
) -> None:
    """A heap of black coal on (u, v) (_gas_heap), its lumps glinting dully."""
    _gas_heap(p, f, u, v, ru, rv, high, GAS_COAL, rng, (86, 86, 96), base)


def _gas_coke(
    p: Painter, f: Frame, u: float, v: float, ru: float, rv: float, high: float, rng: random.Random
) -> None:
    """A heap of grey coke on (u, v) (_gas_heap), its porous lumps silvery where they catch the
    light."""
    _gas_heap(p, f, u, v, ru, rv, high, GAS_COKE, rng, (138, 136, 132))


def _gas_barrow(p: Painter, f: Frame, u: float, v: float) -> None:
    """An iron coke barrow standing on (u, v), its handles towards the lit side: a deep tray on
    a single wheel at the front, two legs and two long handles, heaped with coke."""
    m = METRE
    iron = (74, 76, 80)
    wx, wy = f.at(u + 0.9, v, 0.3)
    q = 0.3 * m
    p.ellipse(wx - q * 0.5, wy - q, wx + q * 0.5, wy + q, (40, 38, 38))
    for side in (-0.28, 0.28):
        _bar(
            p, f.at(u - 1.0, v + side, 0.75), f.at(u + 0.8, v + side, 0.45), 0.08 * m, (110, 84, 58)
        )
        _bar(p, f.at(u - 0.3, v + side, 0.0), f.at(u - 0.3, v + side, 0.5), 0.07 * m, iron)
    _hall(p, f, (u - 0.5, u + 0.6, v - 0.32, v + 0.32), 0.4, 0.85, iron)
    x, y = f.at(u + 0.05, v, 0.85)
    p.blob(x - 0.45 * m, y - 0.32 * m, x + 0.45 * m, y + 0.12 * m, GAS_COKE)
    p.blob(x - 0.2 * m, y - 0.3 * m, x + 0.05 * m, y - 0.15 * m, (138, 136, 132))


def _gas_foot(p: Painter, f: Frame, ground: tuple[float, float, float, float]) -> None:
    """The dark ground where a block's two near walls on `ground` (u0, u1, v0, v1) meet the yard,
    out of the light."""
    u0, u1, v0, v1 = ground
    p.glaze(
        [
            f.at(u0 - 0.2, v0),
            f.at(u1, v0),
            f.at(u1, v1),
            f.at(u1 + 0.6, v1),
            f.at(u1 + 0.6, v0 - 0.6),
            f.at(u0 - 0.2, v0 - 0.6),
        ],
        (20, 18, 24),
        0.28,
    )


def _gas_purifiers(p: Painter, f: Frame, u: float, v: float, boxes: int) -> None:
    """A row of `boxes` square iron purifier boxes along the ground from (u, v), in which the gas
    is cleaned through trays of oxide: each on a plinth of blue brick, riveted along its seams,
    under a heavy lid with lifting eyes, fed from a main in front of them through a valve with a
    handwheel."""
    m = METRE
    side, high = 3.6, 1.8
    gap = 0.7
    total = boxes * side + (boxes - 1) * gap
    _hall(
        p,
        f,
        (u - 0.4, u + total + 0.4, v - 0.4, v + side + 0.4),
        0,
        0.45,
        GAS_BLUE_BRICK,
        shade(GAS_BLUE_BRICK, 1.3),
    )
    for b in range(boxes):
        a = u + b * (side + gap)
        lit, right = _hall(
            p,
            f,
            (a, a + side, v, v + side),
            0.45,
            0.45 + high,
            GAS_PURIFIER,
            shade(GAS_PURIFIER, 1.15),
        )
        for face in (lit, right):
            for s in (0.1, side / 2, side - 0.1):
                _rod(p, face, (s, 0.5), (s, 0.4 + high), 0.1, shade(GAS_PURIFIER, 0.8))
            _rod(
                p,
                face,
                (0, 0.45 + high * 0.5),
                (side, 0.45 + high * 0.5),
                0.08,
                shade(GAS_PURIFIER, 0.78),
            )
        _hall(
            p,
            f,
            (a + 0.15, a + side - 0.15, v + 0.15, v + side - 0.15),
            0.45 + high,
            0.75 + high,
            shade(GAS_PURIFIER, 0.92),
            shade(GAS_PURIFIER, 1.3),
        )
        for du, dv in ((0.6, 0.6), (side - 0.6, side - 0.6), (0.6, side - 0.6), (side - 0.6, 0.6)):
            x, y = f.at(a + du, v + dv, 0.75 + high)
            p.blob(x - 0.16 * m, y - 0.3 * m, x + 0.16 * m, y + 0.02 * m, shade(GAS_PURIFIER, 0.6))
        vx = a + side / 2
        _gas_pipe(p, f, [(vx, v - 1.2, 0.9), (vx, v - 1.2, 1.6), (vx, v, 1.6)], 0.4)
        hx, hy = f.at(vx, v - 1.2, 2.3)
        p.ellipse(hx - 0.35 * m, hy - 0.18 * m, hx + 0.35 * m, hy + 0.18 * m, (150, 52, 40))
        _bar(p, (hx, hy), (hx, hy + 0.5 * m), 0.08 * m, GAS_PIPE)


def _gas_condenser(p: Painter, f: Frame, u: float, v: float, pairs: int, high: float) -> None:
    """An atmospheric condenser on (u, v): two rows of tall iron pipes the hot gas cools in,
    joined in pairs at their tops by bends, standing on a cast-iron tar box."""
    iron = GAS_CONDENSER_IRON
    _hall(
        p,
        f,
        (u - 0.5, u + pairs * 1.9 + 0.1, v - 0.5, v + 1.7),
        0,
        0.8,
        shade(iron, 0.8),
        shade(iron, 1.05),
    )
    for row in (1.2, 0.0):
        for k in range(pairs):
            for half in (0.0, 0.95):
                pu = u + k * 1.9 + half
                _gas_drum(p, f, pu, v + row, 0.24, 0.8, high, iron, sheen=0.2, steps=8)
                _gas_hoop(p, f, pu, v + row, 0.24, 0.95, 0.1, shade(iron, 0.7))
            arc = [
                (u + k * 1.9 + 0.475 - 0.475 * math.cos(a), v + row, high + 0.475 * math.sin(a))
                for a in np.linspace(0, math.pi, 7)
            ]
            _gas_pipe(p, f, arc, 0.48, iron)


def _gas_flare(p: Painter, f: Frame, u: float, v: float, high: float) -> None:
    """A flare stand on (u, v): a thin iron pipe `high` tall on a stone block, burning the gas off
    at its top in a small blue flame with a pale heart, glowing round it."""
    m = METRE
    _hall(
        p, f, (u - 0.45, u + 0.45, v - 0.45, v + 0.45), 0, 0.5, GAS_COPING, shade(GAS_COPING, 1.1)
    )
    _gas_drum(p, f, u, v, 0.12, 0.5, high, GAS_PIPE, sheen=0.3, steps=6)
    _gas_drum(p, f, u, v, 0.26, high, high + 0.35, shade(GAS_PIPE, 1.2), steps=8)
    x, y = f.at(u, v, high + 0.35)
    q = 1.4 * m
    p.soft([(x - q, y - 2.4 * q, x + q, y + 0.2 * q)], GAS_FLAME, 0.4, 0.5 * m)

    def flame(wide: float, tall: float) -> list[Point]:
        return [
            (x + wide * math.sin(a) * (1 - a / math.pi) ** 0.6 * m, y - tall * a / math.pi * m)
            for a in np.linspace(0, math.pi, 10)
        ] + [
            (x - wide * math.sin(a) * (1 - a / math.pi) ** 0.6 * m, y - tall * a / math.pi * m)
            for a in np.linspace(math.pi, 0, 10)
        ]

    p.polygon(flame(0.7, 2.6), GAS_FLAME)
    p.polygon(flame(0.38, 1.3), GAS_FLAME_CORE)


def _gas_lamp(p: Painter, f: Frame, u: float, v: float) -> None:
    """A gas street lamp on (u, v): a fluted green iron post with a crossbar for the lamplighter's
    ladder and a glazed lantern burning warm at its top."""
    m = METRE
    x, y = f.at(u, v)
    p.blob(x - 0.3 * m, y - 0.15 * m, x + 0.3 * m, y + 0.15 * m, shade(GAS_LAMP_GREEN, 0.7))
    _bar(p, (x, y), (x, y - 3.6 * m), 0.16 * m, GAS_LAMP_GREEN)
    _bar(p, (x - 0.1 * m, y), (x - 0.1 * m, y - 0.8 * m), 0.2 * m, GAS_LAMP_GREEN)
    _bar(p, (x - 0.35 * m, y - 3.1 * m), (x + 0.35 * m, y - 3.1 * m), 0.08 * m, GAS_LAMP_GREEN)
    q = 0.6 * m
    p.soft([(x - q, y - 4.5 * m, x + q, y - 3.3 * m)], GAS_LAMP_LIGHT, 0.5, 0.25 * m)
    p.polygon(
        [
            (x - 0.26 * m, y - 3.6 * m),
            (x + 0.26 * m, y - 3.6 * m),
            (x + 0.34 * m, y - 4.2 * m),
            (x - 0.34 * m, y - 4.2 * m),
        ],
        GAS_LAMP_LIGHT,
    )
    p.polygon(
        [(x - 0.42 * m, y - 4.2 * m), (x + 0.42 * m, y - 4.2 * m), (x, y - 4.55 * m)],
        GAS_LAMP_GREEN,
    )


def _gas_shadow(p: Painter, f: Frame, spots: list[tuple[float, float, float]]) -> None:
    """The soft shadows things cast over the ground behind them, away from the light: one for
    each of `spots` (u, v, reach), a round thing reaching `reach` from its axis at (u, v)."""
    m = METRE
    blobs = []
    for u, v, reach in spots:
        x, y = f.at(u, v + 0.5 * reach)
        q = reach * math.sqrt(2) * m * 0.92
        blobs.append((x - q, y - q / 2, x + q, y + q / 2))
    p.soft(blobs, (22, 24, 28), 0.4, 1.0 * m)


def _gas_scrubber(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    high: float,
    colour: RGB = GAS_CONDENSER_IRON,
) -> None:
    """A tower scrubber on (u, v), the gas washed in it through coke wetted from the top: a tall
    riveted iron cylinder `r` across on a stone plinth, banded at its seams, under a domed top
    with a pipe arching from it and a ladder up its lit side to a railed platform."""
    m = METRE
    _hall(
        p,
        f,
        (u - r - 0.4, u + r + 0.4, v - r - 0.4, v + r + 0.4),
        0,
        0.6,
        GAS_COPING,
        shade(GAS_COPING, 1.1),
    )
    _gas_drum(p, f, u, v, r, 0.6, high, colour, sheen=0.16, steps=18)
    for z in np.arange(2.0, high - 0.3, 1.6):
        _gas_hoop(p, f, u, v, r, z, 0.08, shade(colour, 0.72))
    _gas_dome(p, f, u, v, r, high, 0.45 * r, shade(colour, 1.05), rings=5, sectors=20)
    t = -1.75
    for side in (-0.3, 0.3):
        _bar(
            p,
            _gas_ring(f, u, v, r + 0.25, t + side / r, 0.6),
            _gas_ring(f, u, v, r + 0.25, t + side / r, high + 1.0),
            0.07 * m,
            shade(colour, 0.5),
        )
    for z in np.arange(0.9, high + 0.9, 0.4):
        _bar(
            p,
            _gas_ring(f, u, v, r + 0.25, t - 0.3 / r, z),
            _gas_ring(f, u, v, r + 0.25, t + 0.3 / r, z),
            0.05 * m,
            shade(colour, 0.6),
        )
    rail = [_gas_ring(f, u, v, r + 0.1, a, high + 1.0) for a in np.linspace(*GAS_FRONT_ARC, 14)]
    for a, b in pairwise(rail):
        _bar(p, a, b, 0.06 * m, shade(colour, 0.55))
    top = (u + 0.3, v - 0.3, high + 0.45 * r)
    _gas_pipe(
        p,
        f,
        [
            top,
            (u + 0.3, v - 0.3, high + 0.45 * r + 1.0),
            (u + r + 1.4, v - 0.3, high + 0.45 * r + 1.0),
            (u + r + 1.4, v - 0.3, 0.6),
        ],
        0.42,
    )


def _gas_siding(p: Painter, f: Frame, u0: float, u1: float, v: float) -> None:
    """A railway siding along the ground from `u0` to `u1` at `v`: a bed of ballast, timber
    sleepers across it, two rails along it and a buffer stop with a red beam at its end."""
    m = METRE
    p.polygon(
        [f.at(u0 - 0.6, v - 1.8), f.at(u1, v - 1.8), f.at(u1, v + 1.8), f.at(u0 - 0.6, v + 1.8)],
        GAS_BALLAST,
    )
    for u in np.arange(u0 + 0.3, u1 - 0.2, 0.7):
        _bar(p, f.at(u, v - 1.3, 0.08), f.at(u, v + 1.3, 0.08), 0.28 * m, GAS_SLEEPER)
    for side in (0.72, -0.72):
        _bar(p, f.at(u0, v + side, 0.2), f.at(u1, v + side, 0.2), 0.13 * m, shade(GAS_RAIL, 0.7))
        _bar(p, f.at(u0, v + side, 0.24), f.at(u1, v + side, 0.24), 0.06 * m, shade(GAS_RAIL, 1.3))
    _hall(p, f, (u0 - 0.5, u0, v - 1.1, v + 1.1), 0, 1.1, GAS_SLEEPER, shade(GAS_SLEEPER, 1.25))
    _hall(p, f, (u0, u0 + 0.25, v - 1.2, v + 1.2), 0.6, 1.0, (178, 46, 38), (204, 64, 52))


def _gas_wagon(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """An open coal wagon standing on the siding at (u, v), 6.4 m long: a black frame on two
    axles with spoked wheels, planked sides strapped with iron, heaped with coal."""
    m = METRE
    long, half = 6.4, 1.3
    u0 = u - long / 2
    side = Face(f, u0, v - half - 0.05, True)
    _hall(p, f, (u0 + 0.3, u0 + long - 0.3, v - 1.0, v + 1.0), 0.45, 1.0, (40, 38, 38))
    for s in (1.5, long - 1.5):
        cx, cy = side.at(s, 0.5)
        q = 0.48 * m
        p.ellipse(cx - q, cy - q, cx + q, cy + q, (44, 42, 42))
        p.ellipse(cx - q * 0.6, cy - q * 0.6, cx + q * 0.6, cy + q * 0.6, (70, 66, 64))
        p.blob(cx - q * 0.18, cy - q * 0.18, cx + q * 0.18, cy + q * 0.18, (130, 126, 120))
    lit, right = _hall(p, f, (u0, u0 + long, v - half, v + half), 1.0, 2.5, GAS_WAGON_BODY)
    for face, width in ((lit, long), (right, 2 * half)):
        for z in (1.35, 1.75, 2.15):
            _rod(p, face, (0, z), (width, z), 0.04, shade(GAS_WAGON_BODY, 0.7))
        for s in np.linspace(0.08, width - 0.08, 5 if width > 3 else 2):
            _rod(p, face, (s, 1.0), (s, 2.5), 0.1, (52, 48, 46))
        _ledge(p, face, 0, width, 2.55, 0.06, 0.1, shade(GAS_WAGON_BODY, 0.8))
    _pane(p, lit, long / 2 - 0.9, long / 2 + 0.9, 1.4, 2.2, shade(GAS_WAGON_BODY, 0.82))
    _gas_coal(p, f, u, v, long / 2 - 0.15, half - 0.1, 0.9, rng, 2.5)


def _gas_yard(p: Painter, f: Frame, outline: list[tuple[float, float]], rng: random.Random) -> None:
    """The ground of a gasworks: ash and cinders trodden hard over `outline`, frayed into the
    grass at its edge and darkened with coal dust in patches."""
    m = METRE
    grounds.lay_ground(p, f, outline, "cinders", seed=len(outline))
    cu = sum(u for u, _ in outline) / len(outline)
    cv = sum(v for _, v in outline) / len(outline)
    blobs = []
    for _ in range(10):
        eu, ev = rng.choice(outline)
        k = rng.uniform(0.15, 0.6)
        x, y = f.at(cu + (eu - cu) * k, cv + (ev - cv) * k)
        r = rng.uniform(1.5, 3.2) * m
        blobs.append((x - r, y - r / 2, x + r, y + r / 2))
    p.soft(blobs, GAS_COAL_DUST, 0.3, 0.6 * m)


def gasworks() -> Sprite:
    """A coal gasworks: a gasholder 14 m across, its grey-green bell of two lifts riding out of
    its tank inside a frame of eight green lattice columns 20 m tall tied by two rings of
    girders; behind it a retort house of sooty brick 23 by 10 m with tall arched windows between
    pilasters, a great door glowing with the retorts inside, a round window in its parapet gable
    and a louvred ventilator along its slate ridge; a heap of coal by its end door, purifier
    boxes and a condenser of tall pipes joined to the holder by mains, a heap of coke, a blue
    flame burning on a flare stand and a gas lamp at the gate."""
    rng = random.Random(41)
    p = Painter(72, 84, (36, 56))
    f = Frame(-36 * METRE, 0)
    _gas_yard(
        p,
        f,
        [(3, 5), (9, -1.5), (36, -2.5), (41, 12), (40.5, 21), (35.5, 28.5), (13, 29.5), (3, 18)],
        rng,
    )
    house = (13.0, 34.0, 17.5, 27.5)
    _gas_shadow(p, f, [(9.5, 8.0, 9.5), (28, 24, 6.0), (24.5, 4.5, 3.5), (25.5, 13.5, 3.0)])
    _gas_retort_house(p, f, house, 8.5, 3.4, 6, rng, doors=(4,), end_door=6.8)
    _gas_coal(p, f, 37.2, 19.8, 2.6, 3.2, 2.4, rng)
    _gas_condenser(p, f, 24.5, 13.0, 3, 6.5)
    _gas_pipe(p, f, [(24.9, 15.4, 7.0), (24.9, 17.2, 7.0)], 0.5)
    _gas_holder(p, f, 9.5, 8.0, 6.8, (5.6, 5.4), [9.8, 19.6], 8)
    _gas_pipe(p, f, [(23.5, 7.5, 0.6), (17.0, 7.5, 0.6), (17.0, 7.5, 1.6)], 0.5)
    _gas_purifiers(p, f, 24, 4.5, 3)
    _gas_flare(p, f, 38.0, 11.5, 4.8)
    _gas_coke(p, f, 31, 0.3, 3.0, 2.2, 2.0, rng)
    _gas_barrow(p, f, 27.2, -0.6)
    _gas_lamp(p, f, 20, -1.2)
    return p.sprite()


def big_gasworks() -> Sprite:
    """A gasworks grown big: a great gasholder 18 m across, its bell of three lifts riding out of
    its tank in a frame of twelve green lattice columns 29 m tall ringed by three tiers of
    girders, and before it a smaller holder in a blue-grey frame; behind them a retort house of
    sooty brick 23 by 12 m with two great doors glowing, a coal heap by its end door and coal
    wagons on a siding along its front; a tower scrubber and a condenser, four purifier boxes
    joined to the holders by mains, a heap of coke, a blue flame on a flare stand and a gas lamp
    at the gate."""
    rng = random.Random(43)
    p = Painter(96, 116, (48, 76))
    f = Frame(-37.5 * METRE, -10 * METRE / 2)
    _gas_yard(
        p,
        f,
        [
            (4, 4),
            (9, -7.5),
            (19, -15),
            (36, -8),
            (47.5, 3),
            (48, 21),
            (43.5, 31),
            (20, 33.5),
            (6, 24),
            (2, 14),
        ],
        rng,
    )
    _gas_shadow(
        p,
        f,
        [
            (11, 14, 12),
            (18.5, -6, 9.0),
            (31, 25, 7.0),
            (24, 11.5, 2.5),
            (35, 5.5, 4.0),
            (33, 18, 4.0),
        ],
    )
    _gas_retort_house(p, f, (21.0, 43.0, 20.5, 31.5), 10.0, 4.0, 7, rng, doors=(2, 5), end_door=7.8)
    _gas_coal(p, f, 45.6, 23.4, 2.5, 2.9, 2.6, rng)
    _gas_holder(p, f, 11, 14, 9.0, (6.4, 6.2, 6.0), [9.6, 19.2, 28.8], 12)
    _gas_siding(p, f, 24.5, 46.0, 17.0)
    for u in (30.5, 38.0):
        _gas_wagon(p, f, u, 17.0, rng)
    _gas_pipe(p, f, [(23.5, 13.0, 0.6), (21.0, 13.0, 0.6), (21.0, 13.0, 1.5)], 0.55)
    _gas_scrubber(p, f, 24.5, 11.0, 1.4, 11.0)
    _gas_condenser(p, f, 29.5, 10.0, 3, 7.0)
    _gas_holder(p, f, 18.5, -6, 6.3, (5.4, 5.2), [9.8, 19.6], 8, GAS_GUIDE_BLUE, GAS_BELL_BLUE)
    _gas_pipe(p, f, [(27.0, 1.8, 0.6), (26.2, 1.8, 0.6), (26.2, -3.0, 0.6), (26.2, -3.0, 1.4)], 0.5)
    _gas_purifiers(p, f, 28, 3.6, 4)
    _gas_flare(p, f, 47.5, 9.5, 5.0)
    _gas_coke(p, f, 37.5, -3.2, 3.4, 2.4, 2.2, rng)
    _gas_barrow(p, f, 33.4, -4.2)
    _gas_lamp(p, f, 30, -6.0)
    return p.sprite()


def _gas_gantry(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    colour: RGB,
) -> None:
    """A travelling crane on `ground` (u0, u1, v0, v1) to lift the purifiers' lids: lattice legs
    at its four corners, lattice girders along its two sides `high` up, and a bridge across them
    with a crab and its hook hanging on a chain."""
    m = METRE
    u0, u1, v0, v1 = ground
    for u in (u0, u1):
        _gas_column(p, f, u, v1, high, shade(colour, 0.8), 0.6)
    _gas_girder(p, f, (u0, v1), (u1, v1), high, 0.8, shade(colour, 0.85))
    um = u0 + (u1 - u0) * 0.62
    _gas_girder(p, f, (um, v0), (um, v1), high + 0.6, 0.6, shade(colour, 0.95))
    _hall(
        p,
        f,
        (um - 0.8, um + 0.8, (v0 + v1) / 2 - 0.8, (v0 + v1) / 2 + 0.8),
        high + 0.6,
        high + 1.6,
        shade(colour, 1.05),
        shade(colour, 1.25),
    )
    x, y = f.at(um, (v0 + v1) / 2 - 0.8, high + 0.6)
    _bar(p, (x, y), (x, y + 4.5 * m), 0.06 * m, (40, 40, 42))
    p.polygon(
        [(x - 0.2 * m, y + 4.5 * m), (x + 0.2 * m, y + 4.5 * m), (x, y + 5.0 * m)], (40, 40, 42)
    )
    _gas_girder(p, f, (u0, v0), (u1, v0), high, 0.8, colour)
    for u in (u0, u1):
        _gas_column(p, f, u, v0, high, colour, 0.6)


def mega_gasworks() -> Sprite:
    """A great gasworks: a gasholder 22 m across of four lifts in a frame of sixteen green
    lattice columns 38 m tall ringed by four tiers of girders, rising behind two tall spiral-
    guided holders whose lifts climb out of their steel tanks on helical rails; before them a
    huge retort house of sooty brick 30 by 13 m with three great doors glowing and coal wagons on
    a siding along its front; four purifier boxes under a travelling crane, a tower scrubber and
    a condenser at its end, heaps of coal and coke, a blue flame on a flare stand and gas lamps
    at the gate."""
    rng = random.Random(47)
    p = Painter(104, 140, (52, 96))
    # The works drawn a little up and left of the middle of its cell, so its front keeps inside
    # the game's fence round the cell (railroads.ui.pixel.scenery.FOOT_REACH).
    f = Frame(-38.5 * METRE - 2.0, -1.6)
    _gas_yard(
        p,
        f,
        [
            (-6, 8),
            (3, -1),
            (12, -10),
            (22, -10),
            (39, -5.5),
            (47, 3),
            (50, 13.5),
            (50, 24),
            (37, 37),
            (20.5, 46),
            (5.5, 42.5),
            (-1.5, 34),
            (-6, 18),
        ],
        rng,
    )
    _gas_shadow(
        p,
        f,
        [
            (5, 33, 13),
            (4, 10, 9),
            (28, 34, 8.5),
            (32, 10, 9),
            (14, -3, 5),
            (49.0, 18.5, 3),
            (50.0, 21.5, 3),
        ],
    )
    _gas_holder(p, f, 5, 33, 11.0, (6.6, 6.5, 6.3, 6.0), [9.6, 19.2, 28.8, 38.4], 16)
    _gas_spiral_holder(p, f, 28, 34, 7.8, 7.0, (6.0, 5.8, 3.4), 12)
    _gas_condenser(p, f, 47.0, 22.5, 3, 7.5)
    _gas_scrubber(p, f, 48.5, 20.5, 1.5, 12.5)
    _gas_spiral_holder(p, f, 4, 10, 7.8, 7.0, (6.2, 6.0, 5.8), 12, GAS_GUIDE_GREEN, GAS_BELL_GREY)
    _gas_retort_house(
        p, f, (16.5, 46.5, 2.0, 15.0), 13.0, 5.0, 10, rng, doors=(2, 5, 8), end_door=6.5
    )
    _gas_coal(p, f, 48.1, 12.0, 1.5, 2.4, 2.0, rng)
    _gas_flare(p, f, 47.6, 4.0, 5.5)
    _gas_siding(p, f, 20.0, 45.0, -2.6)
    for u in (25.5, 33.0, 40.5):
        _gas_wagon(p, f, u, -2.6, rng)
    _gas_pipe(p, f, [(14.0, 1.5, 0.6), (14.0, 3.5, 0.6), (11.5, 3.5, 0.6), (11.5, 3.5, 1.6)], 0.6)
    _gas_purifiers(p, f, 10.0, -2.2, 2)
    _gas_purifiers(p, f, 10.0, -6.8, 2)
    _gas_gantry(p, f, (9.2, 18.7, -7.8, 2.0), 6.0, GAS_GUIDE_GREEN)
    _gas_coke(p, f, 25.5, -7.4, 3.2, 2.4, 2.4, rng)
    _gas_barrow(p, f, 29.0, -8.4)
    _gas_coke(p, f, 19.5, -9.6, 2.0, 1.6, 1.6, rng)
    _gas_lamp(p, f, 14.5, -9.5)
    _gas_lamp(p, f, 34.0, -7.5)
    return p.sprite()
