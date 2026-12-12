"""The space centre and the Pear campus, two novelties filling their whole cell, modelled in metres
by the house (parts.METRE) as solids on a layout, on the hexagonal ground of the aircraft works
(aircraft.AIR_SITE): `u` along the lit walls, `v` back along the shaded ones, the middle of the
cell at (22.5, 22.5)."""

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

from railroads.ui.pixel.art.aircraft import _air_eye, _air_lit, _air_segment_in
from railroads.ui.pixel.art.painter import RGB, TRUNK, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.art.studio_and_giga import (
    M,
    _sg_at,
    _sg_box,
    _sg_box_uv,
    _sg_car_frame,
    _sg_cube,
    _sg_cut,
    _sg_disc,
    _sg_face,
    _sg_lay,
    _sg_loft,
    _sg_person,
    _sg_rod,
    _sg_shadows,
    _sg_site,
    _sg_solid,
    _sg_turned,
    _sg_wheels,
)

type P3 = tuple[float, float, float]
type UV = tuple[float, float]

# How far in from the cell's hexagon (the aircraft works' ground) the sites keep their foot, in
# metres, so they stand inside the railing the scenery lays round the cell.
SAP_INSET = 2.8


def _sap_site(extra: float = 0.0) -> list[UV]:
    """The ground of a site (u, v): the cell's hexagon set in SAP_INSET and `extra` metres more,
    its edges along the roads round the cell."""
    return _sg_site(*[SAP_INSET + extra] * 6)


def _sap_inside(u: float, v: float, margin: float = 0.0) -> bool:
    """Whether (u, v) lies on the ground of the site, `margin` metres in from its edge."""
    site = _sap_site(margin)
    sides = [
        (b[0] - a[0]) * (v - a[1]) - (b[1] - a[1]) * (u - a[0])
        for a, b in zip(site, [*site[1:], site[0]], strict=True)
    ]
    return all(s >= 0 for s in sides) or all(s <= 0 for s in sides)


def _sap_outline() -> list[Point]:
    """The site's ground on the sprite, the outline the shadows fall in."""
    return [_sg_at(u, v) for u, v in _sap_site(-1.0)]


def _sap_wall(
    p: Painter, a: UV, b: UV, z0: float, z1: float, colour: RGB, edge: float | None = None
) -> None:
    """A flat upright patch of `colour` standing on the ground line from `a` to `b`, from `z0` up
    to `z1`, toned by the way it faces."""
    _sg_face(p, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], colour, edge=edge)


def _sap_turned(
    p: Painter,
    u: float,
    v: float,
    profile: Sequence[tuple[float, float]],
    paint: Callable[[float, float], RGB],
    steps: int = 32,
    gloss: float = 0.2,
) -> None:
    """An upright round body on (u, v), `profile` its radius at each height from the foot up,
    each facet turned to the eye coloured by `paint` at its height and its turn round the body
    (0 along u, a quarter turn along v), and closed on top."""
    for (h0, r0), (h1, r1) in pairwise(profile):
        if h1 - h0 <= 1e-9:
            continue
        slope = (r0 - r1) / (h1 - h0)
        for k in range(steps):
            t0, t1 = 2 * math.pi * k / steps, 2 * math.pi * (k + 1) / steps
            t = (t0 + t1) / 2
            n = (math.cos(t), math.sin(t), slope)
            size = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
            n = (n[0] / size, n[1] / size, n[2] / size)
            if n[0] * _air_eye()[0] + n[1] * _air_eye()[1] + n[2] * _air_eye()[2] <= 0:
                continue
            tone = _air_lit(paint((h0 + h1) / 2, t), n, gloss)
            quad = [
                (u + r0 * math.cos(t0), v + r0 * math.sin(t0), h0),
                (u + r0 * math.cos(t1), v + r0 * math.sin(t1), h0),
                (u + r1 * math.cos(t1), v + r1 * math.sin(t1), h1),
                (u + r1 * math.cos(t0), v + r1 * math.sin(t0), h1),
            ]
            p.polygon([_sg_at(*q) for q in quad], tone, tone)
    h, r = profile[-1]
    if r > 1e-6:
        ring = [
            _sg_at(u + r * math.cos(t), v + r * math.sin(t), h)
            for t in (2 * math.pi * k / steps for k in range(steps))
        ]
        p.polygon(ring, _air_lit(paint(h, 0.0), (0.0, 0.0, 1.0), gloss))


def _sap_ball(
    p: Painter, u: float, v: float, z: float, r: float, colour: RGB, gloss: float = 0.3
) -> None:
    """A ball `r` metres round with its middle `z` up over (u, v)."""
    profile = [
        (z - r * math.cos(a), r * math.sin(a)) for a in (math.pi * k / 14 for k in range(1, 14))
    ]
    _sap_turned(p, u, v, profile, lambda _h, _t: colour, steps=28, gloss=gloss)


def _sap_truss(
    p: Painter,
    a: UV,
    b: UV,
    levels: Sequence[float],
    colour: RGB,
    wide: float = 0.18,
    diagonals: bool = True,
) -> None:
    """A face of steel lattice standing on the line from `a` to `b`: girders at each of `levels`
    and, between them, a cross of bracing."""
    for z in levels:
        _sg_rod(p, (*a, z), (*b, z), wide, colour)
    if not diagonals:
        return
    thin = shade(colour, 0.92)
    for z0, z1 in pairwise(levels):
        _sg_rod(p, (*a, z0), (*b, z1), wide * 0.6, thin)
        _sg_rod(p, (*b, z0), (*a, z1), wide * 0.6, thin)


def _sap_grime(
    p: Painter, a: UV, b: UV, top: float, rng: random.Random, colour: RGB = (74, 70, 62)
) -> None:
    """The weathering of a wall standing on the line from `a` to `b` up to `top`: a wash of dirt
    splashed up from its foot and faint streaks run down from its top."""
    for high, alpha in ((0.4, 0.16), (1.0, 0.1), (1.8, 0.06)):
        quad = [(*a, 0.0), (*b, 0.0), (*b, high), (*a, high)]
        p.glaze([_sg_at(*q) for q in quad], colour, alpha)
    long = math.hypot(b[0] - a[0], b[1] - a[1])
    for _ in range(int(long / 1.6)):
        s = rng.uniform(0.04, 0.96)
        w = rng.uniform(0.2, 0.5) / long
        z0 = top - rng.uniform(0.2, 0.6)
        z1 = z0 - rng.uniform(2.0, top * 0.35)
        q0 = (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s)
        q1 = (a[0] + (b[0] - a[0]) * (s + w), a[1] + (b[1] - a[1]) * (s + w))
        quad = [(*q0, z1), (*q1, z1), (*q1, z0), (*q0, z0)]
        p.glaze([_sg_at(*q) for q in quad], colour, rng.uniform(0.05, 0.1))


# The space centre -------------------------------------------------------------------------
SPACE_WALL: RGB = (214, 214, 206)
SPACE_PANEL: RGB = (192, 194, 190)
SPACE_DOOR: RGB = (168, 172, 172)
SPACE_DOOR_LINE: RGB = (122, 126, 128)
SPACE_INK: RGB = (34, 36, 40)
SPACE_WHITE: RGB = (238, 238, 232)
SPACE_RED: RGB = (178, 60, 40)
SPACE_STEEL: RGB = (124, 126, 128)
SPACE_CONCRETE: RGB = (192, 188, 178)
SPACE_GLASS: RGB = (58, 78, 96)
SPACE_CAR_PAINTS: tuple[RGB, ...] = (
    (196, 64, 56),
    (232, 226, 206),
    (84, 132, 164),
    (226, 196, 120),
    (64, 96, 80),
    (150, 160, 168),
    (40, 44, 56),
    (214, 150, 150),
)

# The vehicle assembly building: its ground u0, u1, v0, v1 and its height.
SPACE_VAB = (-3.0, 13.0, 16.0, 32.0)
SPACE_VAB_TOP = 34.0
# The middle line of the crawlerway along u, out of the hall's doors to the pad.
SPACE_CRAWL_V = 24.0
# The launch pad: the middle of its mound, how far its foot and its top reach, and its height.
SPACE_PAD = (38.5, 24.0)
SPACE_PAD_FOOT = 10.6
SPACE_PAD_TOP = 8.6
SPACE_PAD_HIGH = 2.0
# The launcher the rocket and its tower stand on: its ground and the height of its deck.
SPACE_DECK = (33.1, 43.5, 19.1, 29.9)
SPACE_DECK_Z = SPACE_PAD_HIGH + 5.0
# Where the rocket stands, the foot of its first stage, and its tower behind it.
SPACE_ROCKET = (40.5, 22.5)
SPACE_BASE = SPACE_DECK_Z + 1.4
SPACE_TOWER = (33.7, 38.3, 24.7, 29.3)
SPACE_TOWER_TOP = SPACE_DECK_Z + 48.0
# The launch control centre's ground and height.
SPACE_LCC = (4.0, 19.0, 3.0, 10.0)
SPACE_LCC_TOP = 10.5


def _space_ground(p: Painter) -> list[Point]:
    """The ground: a kerbed concrete apron round the hall out to the hexagon's edges, the
    crawlerway's two gravel lanes from its doors to the pad, the asphalt road in and the car park
    by the control centre with its bays marked, and cinders scorched black where the flame
    trench comes out; the outline the shadows fall in."""
    site = _sap_site()
    apron = [(-20.0, 11.0), (17.0, 11.0), (17.0, 70.0), (-20.0, 70.0)]
    _sg_lay(p, _sg_cut(apron, site), "concrete", kerb=True, seed=1)
    for v0, v1 in (
        (SPACE_CRAWL_V - 5.0, SPACE_CRAWL_V - 1.5),
        (SPACE_CRAWL_V + 1.5, SPACE_CRAWL_V + 5.0),
    ):
        _sg_lay(p, _sg_box_uv(13.0, 27.0, v0, v1), "gravel", kerb=True, seed=3)
    _sg_lay(p, _sg_cut(_sg_box_uv(27.0, 31.0, -20.0, 1.0), site), "asphalt", kerb=True, seed=2)
    park = _sg_cut(_sg_box_uv(19.6, 38.0, -2.6, 9.6), _sap_site(0.4))
    _sg_lay(p, park, "asphalt", kerb=True, seed=4)
    for va, vb, skip in ((-2.3, 2.0, (23.8, 31.4)), (5.2, 9.3, (26.6, 26.6))):
        u = 20.4
        while u < 38.0:
            if not skip[0] < u < skip[1]:
                seg = _air_segment_in(park, (u, va), (u, vb), 0.0)
                if seg:
                    _sg_rod(p, (*seg[0], 0.0), (*seg[1], 0.0), 0.1, (226, 224, 214))
            u += 2.6
    for u in (22.0, 26.0, 30.0, 34.0):
        _sg_rod(p, (u, 3.6, 0.0), (u + 1.6, 3.6, 0.0), 0.12, (226, 224, 214))
    _sg_lay(p, _sg_cut(_sg_box_uv(37.0, 44.0, 9.6, 13.4), site), "asphalt", kerb=True, seed=5)
    _sg_lay(p, _sg_cut(_sg_box_uv(11.0, 20.5, 0.2, 3.0), site), "concrete", kerb=True, seed=7)
    _, rv = SPACE_ROCKET
    fan = [(47.0, rv - 2.0), (47.0, rv + 2.0), (55.0, rv + 7.0), (55.0, rv - 7.0)]
    _sg_lay(p, _sg_cut(fan, _sap_site(0.6)), "cinders", fray=1.2, seed=6)
    return _sap_outline()


# The figures painted on the hall, five rows of three.
SPACE_FIGURES = {
    "3": ("111", "001", "011", "001", "111"),
    "9": ("111", "101", "111", "001", "111"),
}


def _space_number(p: Painter, a: UV, b: UV, z: float, high: float, figures: str) -> None:
    """Figures painted in black on the wall along the line from `a` to `b`, `high` metres tall
    with their foot `z` up."""
    step = high / 5
    count = len(figures) * 4 - 1
    for f, figure in enumerate(figures):
        for r, row in enumerate(SPACE_FIGURES[figure]):
            for c, mark in enumerate(row):
                if mark != "1":
                    continue
                s0, s1 = (f * 4 + c) / count, (f * 4 + c + 1) / count
                pa = (a[0] + (b[0] - a[0]) * s0, a[1] + (b[1] - a[1]) * s0)
                pb = (a[0] + (b[0] - a[0]) * s1, a[1] + (b[1] - a[1]) * s1)
                z1 = z + high - r * step
                _sap_wall(p, pa, pb, z1 - step, z1, SPACE_INK)


def _space_vab(p: Painter) -> None:
    """The vehicle assembly building: a great box of pale grey panels taller than it is wide,
    striped with darker louvres and belted every few storeys, giant doors of stacked steel
    leaves the height of a rocket in its side to the crawlerway with the bay's number over them,
    a low bay wing with windows along its lit side, and plant on its flat roof."""
    u0, u1, v0, v1 = SPACE_VAB
    top = SPACE_VAB_TOP
    _sg_box(p, u0, u1, v0, v1, 0.0, top, SPACE_WALL, shade(SPACE_WALL, 0.94), edge=0.9)
    louvre = shade(SPACE_PANEL, 0.96)
    a = u0 + 1.0
    while a < u1 - 0.6:
        _sap_wall(p, (a, v0), (a + 0.8, v0), 12.0, top - 2.8, louvre)
        a += 1.9
    b = v0 + 0.9
    mid = (v0 + v1) / 2
    while b < v1 - 0.6:
        if abs(b + 0.4 - mid) > 4.6:
            _sap_wall(p, (u1, b), (u1, b + 0.8), 2.0, top - 2.8, louvre)
        b += 1.9
    for z in (12.0, 20.4, 28.0, top - 2.8):
        _sg_rod(p, (u0, v0, z), (u1, v0, z), 0.16, shade(SPACE_WALL, 0.84))
        _sg_rod(p, (u1, v0, z), (u1, v1, z), 0.16, shade(SPACE_WALL, 0.84))
    low, high = 3.8, 2.0
    _sap_wall(p, (u1, mid - low), (u1, mid + low), 0.0, 14.0, SPACE_DOOR)
    _sap_wall(p, (u1, mid - high), (u1, mid + high), 14.0, top - 4.0, SPACE_DOOR)
    z = 1.4
    while z < top - 4.0:
        w = low if z < 14.0 else high
        _sg_rod(p, (u1, mid - w, z), (u1, mid + w, z), 0.07, SPACE_DOOR_LINE)
        z += 1.4
    _sg_rod(p, (u1, mid, 0.0), (u1, mid, 14.0), 0.07, SPACE_DOOR_LINE)
    frame = shade(SPACE_WALL, 0.74)
    for w, z0, z1 in ((low, 0.0, 14.0), (high, 14.0, top - 4.0)):
        _sg_rod(p, (u1, mid - w, z0), (u1, mid - w, z1), 0.26, frame)
        _sg_rod(p, (u1, mid + w, z0), (u1, mid + w, z1), 0.26, frame)
    _sg_rod(p, (u1, mid - low, 14.0), (u1, mid - high, 14.0), 0.26, frame)
    _sg_rod(p, (u1, mid + high, 14.0), (u1, mid + low, 14.0), 0.26, frame)
    _sg_rod(p, (u1, mid - high, top - 4.0), (u1, mid + high, top - 4.0), 0.26, frame)
    _space_number(p, (u1, mid - 1.5), (u1, mid + 1.5), top - 3.6, 1.9, "39")
    rng = random.Random(39)
    _sap_grime(p, (u0, v0), (u1, v0), top, rng)
    _sap_grime(p, (u1, v0), (u1, v1), top, rng)
    for uu, vv, w, d, h in (
        (u0 + 2.0, v0 + 3.0, 2.4, 1.6, 1.0),
        (u0 + 9.0, v0 + 9.0, 1.6, 2.4, 0.8),
        (u0 + 4.0, v0 + 10.0, 1.8, 1.8, 1.4),
    ):
        _sg_box(
            p, uu, uu + w, vv, vv + d, top, top + h, (178, 180, 180), (198, 200, 200), edge=0.85
        )
    _sg_rod(p, (u0, v0, top + 0.4), (u1, v0, top + 0.4), 0.18, shade(SPACE_WALL, 1.02))
    _sg_rod(p, (u1, v0, top + 0.4), (u1, v1, top + 0.4), 0.18, shade(SPACE_WALL, 0.84))
    lu0, lu1, lv0 = u0 + 1.0, u0 + 11.0, v0 - 5.0
    _sg_box(p, lu0, lu1, lv0, v0, 0.0, 11.0, SPACE_WALL, shade(SPACE_WALL, 0.9), edge=0.88)
    for z in (3.0, 6.6):
        _sap_wall(p, (lu0 + 0.6, lv0), (lu1 - 0.6, lv0), z, z + 1.3, SPACE_GLASS)
        for s in range(1, 9):
            uu = lu0 + 0.6 + (lu1 - lu0 - 1.2) * s / 9
            _sg_rod(p, (uu, lv0, z), (uu, lv0, z + 1.3), 0.06, SPACE_WALL)
        _sap_wall(p, (lu1, lv0 + 0.6), (lu1, v0 - 0.6), z, z + 1.3, SPACE_GLASS)
    _sap_wall(p, (lu0 + 3.5, lv0), (lu0 + 6.5, lv0), 0.0, 2.4, (70, 70, 70))
    _sg_box(
        p, lu0 + 1.0, lu0 + 3.0, lv0 + 1.0, lv0 + 3.0, 11.0, 12.0, (178, 180, 180), (198, 200, 200)
    )


def _space_pad(p: Painter) -> None:
    """The launch pad: a low mound of concrete with sloping sides and a ramp up from the
    crawlerway, the flame trench cut through it under the rocket and out of its side, lined in
    dark concrete with the soot of launches round its mouth."""
    pu, pv = SPACE_PAD
    ru, rv = SPACE_ROCKET
    turns = [math.pi / 8 + k * math.pi / 4 for k in range(8)]
    foot = [
        (pu + SPACE_PAD_FOOT * math.cos(a), pv + SPACE_PAD_FOOT * math.sin(a), 0.0) for a in turns
    ]
    top = [
        (pu + SPACE_PAD_TOP * math.cos(a), pv + SPACE_PAD_TOP * math.sin(a), SPACE_PAD_HIGH)
        for a in turns
    ]
    _sg_solid(p, foot, top, SPACE_CONCRETE, shade(SPACE_CONCRETE, 1.04), edge=0.92)
    w0, w1 = rv - 2.0, rv + 2.0
    edge_u = pu + SPACE_PAD_TOP * math.cos(math.pi / 8)
    foot_u = pu + SPACE_PAD_FOOT * math.cos(math.pi / 8)
    soot = (44, 42, 40)
    _sg_face(
        p,
        [
            (ru, w0, SPACE_PAD_HIGH),
            (edge_u, w0, SPACE_PAD_HIGH),
            (edge_u, w1, SPACE_PAD_HIGH),
            (ru, w1, SPACE_PAD_HIGH),
        ],
        soot,
    )
    _sg_face(
        p,
        [
            (edge_u, w0, SPACE_PAD_HIGH),
            (foot_u + 0.2, w0, 0.0),
            (foot_u + 0.2, w1, 0.0),
            (edge_u, w1, SPACE_PAD_HIGH),
        ],
        shade(soot, 0.8),
    )
    _sg_face(
        p,
        [
            (edge_u, w0, SPACE_PAD_HIGH),
            (foot_u + 0.2, w0, 0.0),
            (foot_u + 0.2, w0, -1.6),
            (edge_u, w0, -1.6),
        ],
        (96, 92, 86),
    )
    lining = (128, 124, 116)
    for w in (w0 - 0.5, w1):
        _sg_box(p, foot_u, foot_u + 2.8, w, w + 0.5, 0.0, 0.5, lining, shade(lining, 1.1))
    _sg_face(
        p,
        [
            (foot_u, w0, 0.02),
            (foot_u + 2.8, w0, 0.02),
            (foot_u + 2.8, w1, 0.02),
            (foot_u, w1, 0.02),
        ],
        shade(soot, 0.7),
    )
    r0, r1 = SPACE_CRAWL_V - 5.0, SPACE_CRAWL_V + 5.0
    low, high = pu - SPACE_PAD_FOOT - 2.0, pu - SPACE_PAD_TOP + 0.6
    ramp = (174, 170, 160)
    _sg_face(
        p,
        [(low, r0, 0.0), (high, r0, SPACE_PAD_HIGH), (high, r1, SPACE_PAD_HIGH), (low, r1, 0.0)],
        ramp,
    )
    _sg_face(p, [(low, r0, 0.0), (high, r0, SPACE_PAD_HIGH), (high, r0, 0.0)], shade(ramp, 0.95))
    stones = (150, 144, 132)
    for a, b in ((r0 + 0.3, r0 + 3.5), (r1 - 3.5, r1 - 0.3)):
        _sg_face(
            p,
            [
                (low, a, 0.01),
                (high, a, SPACE_PAD_HIGH + 0.01),
                (high, b, SPACE_PAD_HIGH + 0.01),
                (low, b, 0.01),
            ],
            stones,
        )
        for w in (a + 0.8, b - 0.8):
            _sg_rod(p, (low, w, 0.02), (high, w, SPACE_PAD_HIGH + 0.02), 0.1, shade(stones, 0.88))


def _space_deck(p: Painter) -> None:
    """The mobile launcher: a grey steel deck two storeys deep on six short pedestals, its sides
    lined with hatches, the black exhaust hole under the rocket and a hold-down post at each side
    of its foot."""
    u0, u1, v0, v1 = SPACE_DECK
    low = SPACE_PAD_HIGH + 1.4
    for uu in (u0 + 1.0, (u0 + u1) / 2, u1 - 1.0):
        for vv in (v0 + 1.0, v1 - 1.0):
            _sg_box(p, uu - 0.6, uu + 0.6, vv - 0.6, vv + 0.6, SPACE_PAD_HIGH, low, (104, 104, 104))
    _sg_box(p, u0, u1, v0, v1, low, SPACE_DECK_Z, SPACE_STEEL, shade(SPACE_STEEL, 1.14), edge=0.8)
    for z in (low + 1.2, low + 2.4):
        _sg_rod(p, (u0, v0, z), (u1, v0, z), 0.07, shade(SPACE_STEEL, 0.8))
        _sg_rod(p, (u1, v0, z), (u1, v1, z), 0.07, shade(SPACE_STEEL, 0.8))
    for s in (0.2, 0.45, 0.7):
        a = u0 + (u1 - u0) * s
        _sap_wall(p, (a, v0), (a + 1.2, v0), low + 0.3, low + 1.0, (76, 80, 84))
        b = v0 + (v1 - v0) * s
        _sap_wall(p, (u1, b), (u1, b + 1.2), low + 0.3, low + 1.0, (76, 80, 84))
    ru, rv = SPACE_ROCKET
    _sg_face(
        p,
        [
            (ru - 2.4, rv - 2.4, SPACE_DECK_Z),
            (ru + 2.4, rv - 2.4, SPACE_DECK_Z),
            (ru + 2.4, rv + 2.4, SPACE_DECK_Z),
            (ru - 2.4, rv + 2.4, SPACE_DECK_Z),
        ],
        (28, 28, 30),
    )
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2
        cu, cv = ru + 2.7 * math.cos(t), rv + 2.7 * math.sin(t)
        _sg_box(
            p,
            cu - 0.35,
            cu + 0.35,
            cv - 0.35,
            cv + 0.35,
            SPACE_DECK_Z,
            SPACE_BASE + 0.3,
            (92, 94, 98),
        )


def _space_tower(p: Painter, front: bool) -> None:
    """The red steel umbilical tower beside the rocket, four legs of lattice braced crosswise on
    every face with a floor every storey and a lift shaft inside, a hammerhead crane on top: its
    far side and insides, or when `front` the faces turned to the eye."""
    u0, u1, v0, v1 = SPACE_TOWER
    z0, z1 = SPACE_DECK_Z, SPACE_TOWER_TOP
    levels = [z0 + 0.2 + k * (z1 - z0 - 0.2) / 13 for k in range(14)]
    red = SPACE_RED
    if not front:
        far = shade(red, 0.6)
        _sap_truss(p, (u0, v0), (u0, v1), levels, far, 0.2)
        _sap_truss(p, (u0, v1), (u1, v1), levels, far, 0.2)
        _sg_rod(p, (u0, v1, z0), (u0, v1, z1), 0.5, far)
        for z in levels:
            _sg_face(p, [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)], shade(red, 0.46))
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        _sg_box(p, cu - 1.0, cu + 1.0, cv - 1.0, cv + 1.0, z0, z1, (92, 50, 42), edge=0.8)
        return
    _sap_truss(p, (u0, v0), (u1, v0), levels, red, 0.24)
    _sap_truss(p, (u1, v0), (u1, v1), levels, red, 0.24)
    for uu, vv in ((u0, v0), (u1, v1), (u1, v0)):
        _sg_box(p, uu - 0.28, uu + 0.28, vv - 0.28, vv + 0.28, z0, z1, red, edge=0.75)
    _sg_box(
        p, u0 - 0.3, u1 + 0.3, v0 - 0.3, v1 + 0.3, z1, z1 + 0.7, red, shade(red, 1.08), edge=0.75
    )
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    _sg_box(p, cu - 0.6, cu + 0.6, cv - 0.6, cv + 0.6, z1 + 0.7, z1 + 3.4, red, edge=0.75)
    _sg_box(
        p, cu - 1.0, cu + 1.0, cv - 1.2, cv + 1.2, z1 + 3.4, z1 + 4.4, shade(red, 0.96), edge=0.75
    )
    _sg_box(p, cu - 0.7, cu + 0.7, cv + 1.4, cv + 3.0, z1 + 4.4, z1 + 5.6, (96, 98, 100), edge=0.8)
    low, high = z1 + 4.6, z1 + 5.5
    ends = [cv + 1.6 - k * 1.1 for k in range(8)]
    for side, tone in ((0.45, shade(red, 0.8)), (-0.45, red)):
        _sg_rod(p, (cu + side, ends[0], low), (cu + side, ends[-1], low), 0.16, tone)
        for a, b in pairwise(ends):
            _sg_rod(p, (cu + side, a, low), (cu + side, b, high), 0.08, tone)
    _sg_rod(p, (cu, ends[0], high), (cu, ends[-1], high), 0.18, red)
    _sg_rod(p, (cu, ends[-1] + 0.3, low), (cu, ends[-1] + 0.3, z1 + 1.8), 0.04, (40, 40, 40))
    _sg_box(
        p,
        cu - 0.25,
        cu + 0.25,
        ends[-1] + 0.05,
        ends[-1] + 0.55,
        z1 + 1.3,
        z1 + 1.8,
        (200, 160, 40),
    )


def _space_arms(p: Painter) -> None:
    """The swing arms reaching from the tower to the rocket's stages, red trusses with a walk
    along each."""
    _, u1, v0, _ = SPACE_TOWER
    ru, rv = SPACE_ROCKET
    for z in (SPACE_BASE + 13.0, SPACE_BASE + 24.0, SPACE_BASE + 33.0):
        for a, b in (
            ((u1 - 1.8, v0), (ru - 1.3, rv + 1.3)),
            ((u1, v0 + 1.8), (ru - 0.6, rv + 1.6)),
        ):
            _sg_rod(p, (*a, z), (*b, z), 0.34, SPACE_RED)
            _sg_rod(p, (*a, z + 1.0), (*b, z + 1.0), 0.14, shade(SPACE_RED, 0.86))
            _sg_rod(p, (*a, z), (*b, z + 1.0), 0.09, shade(SPACE_RED, 0.86))


def _space_skin(h: float, t: float) -> RGB:
    """The rocket's paint `h` metres up its side at the turn `t`: white, with the black roll
    pattern of stripes and checks that lets the cameras see it turn."""
    eighth = int(((t + math.pi / 4) % (2 * math.pi)) // (math.pi / 4))
    quarter = eighth // 2
    if h < 7.0:
        return SPACE_INK if eighth % 2 else SPACE_WHITE
    if 15.4 < h < 17.0:
        return SPACE_INK
    if 27.6 < h < 29.6:
        return SPACE_INK if quarter % 2 else SPACE_WHITE
    if 31.6 < h < 33.2:
        return SPACE_INK if quarter % 2 == 0 else SPACE_WHITE
    if 38.0 < h < 38.6:
        return (176, 178, 180)
    if 41.6 < h < 43.0:
        return (200, 204, 208)
    return SPACE_WHITE


def _space_rocket(p: Painter) -> None:
    """The moon rocket: three white stages, the widest at the foot on four black fins round its
    engine bells, a narrower third stage over a tapered skirt, the capsule under its cone and the
    escape tower on top, all painted with the black roll pattern."""
    ru, rv = SPACE_ROCKET
    base = SPACE_BASE
    for du, dv in ((0, 0), (0.9, 0.9), (0.9, -0.9), (-0.9, 0.9), (-0.9, -0.9)):
        _sg_turned(
            p,
            ru + du,
            rv + dv,
            [(base - 1.3, 0.62), (base, 0.36)],
            (56, 56, 60),
            gloss=0.4,
            steps=12,
        )

    def fin(t: float) -> None:
        def at(r: float, h: float) -> P3:
            return (ru + r * math.cos(t), rv + r * math.sin(t), base + h)

        _sg_face(p, [at(1.9, 0.0), at(3.2, -0.7), at(3.2, 1.0), at(1.9, 3.8)], SPACE_INK, edge=0.7)

    turns = [math.pi / 4 + k * math.pi / 2 for k in range(4)]
    behind = [t for t in turns if math.cos(t) - math.sin(t) < -0.1]
    for t in behind:
        fin(t)
    profile = [
        (base, 2.0),
        (base + 7.0, 2.0),
        (base + 15.4, 2.0),
        (base + 17.0, 2.0),
        (base + 27.6, 2.0),
        (base + 29.6, 2.0),
        (base + 31.6, 1.45),
        (base + 33.2, 1.45),
        (base + 38.0, 1.45),
        (base + 38.6, 1.45),
        (base + 41.6, 0.95),
        (base + 43.0, 0.95),
        (base + 45.2, 0.3),
    ]
    _sap_turned(p, ru, rv, profile, lambda h, t: _space_skin(h - base, t), steps=40, gloss=0.25)
    for t in turns:
        _sg_turned(
            p,
            ru + 2.0 * math.cos(t),
            rv + 2.0 * math.sin(t),
            [(base - 0.7, 0.52), (base + 1.8, 0.52), (base + 3.2, 0.0)],
            SPACE_WHITE,
            gloss=0.2,
            steps=10,
        )
    for t in turns:
        if t not in behind:
            fin(t)
    top = base + 45.2
    for d in (-0.3, 0.3):
        _sg_rod(
            p,
            (ru + d, rv - d, top - 0.3),
            (ru + d * 0.4, rv - d * 0.4, top + 2.6),
            0.09,
            (60, 58, 56),
        )
    for z in (top + 0.6, top + 1.5, top + 2.3):
        _sg_rod(p, (ru - 0.3, rv + 0.3, z), (ru + 0.3, rv - 0.3, z + 0.3), 0.06, (60, 58, 56))
    _sg_turned(
        p,
        ru,
        rv,
        [(top + 2.6, 0.26), (top + 4.2, 0.26), (top + 5.0, 0.12), (top + 5.4, 0.0)],
        SPACE_WHITE,
        gloss=0.3,
        steps=12,
    )
    _sg_turned(p, ru, rv, [(top + 5.0, 0.13), (top + 5.6, 0.0)], SPACE_INK, steps=10)


def _space_white_room(p: Painter) -> None:
    """The crew's access arm from the tower to the capsule, a red truss ending in the white room
    round its hatch."""
    _, u1, v0, _ = SPACE_TOWER
    ru, rv = SPACE_ROCKET
    z = SPACE_BASE + 42.0
    a, b = (u1 - 2.2, v0), (ru - 1.9, rv + 0.4)
    for dz, wide in ((0.0, 0.3), (1.6, 0.16)):
        _sg_rod(p, (a[0], a[1] - 0.5, z + dz), (b[0], b[1] - 0.5, z + dz), wide, SPACE_RED)
        _sg_rod(
            p, (a[0], a[1] + 0.5, z + dz), (b[0], b[1] + 0.5, z + dz), wide, shade(SPACE_RED, 0.8)
        )
    for t in (0.2, 0.45, 0.7):
        q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 0.5)
        _sg_rod(p, (*q, z), (*q, z + 1.6), 0.08, SPACE_RED)
    _sg_box(
        p,
        ru - 2.6,
        ru - 0.7,
        rv - 0.5,
        rv + 1.4,
        z - 0.3,
        z + 2.1,
        SPACE_WHITE,
        shade(SPACE_WHITE, 0.96),
        edge=0.82,
    )
    _sap_wall(p, (ru - 2.2, rv - 0.5), (ru - 1.6, rv - 0.5), z + 0.8, z + 1.5, SPACE_GLASS)


def _space_platforms(p: Painter) -> None:
    """A work platform wrapped round the front of the rocket half way up, with its railing."""
    ru, rv = SPACE_ROCKET
    zp = SPACE_BASE + 20.0
    ring = [
        (ru + 2.9 * math.cos(t), rv + 2.9 * math.sin(t))
        for t in (math.pi / 4 - k * math.pi / 8 for k in range(9))
    ]
    _sg_face(
        p,
        [(*q, zp) for q in ring]
        + [
            (ru + 2.05 * math.cos(t), rv + 2.05 * math.sin(t), zp)
            for t in (-3 * math.pi / 4 + k * math.pi / 8 for k in range(9))
        ],
        shade(SPACE_RED, 0.9),
    )
    for (ua, va), (ub, vb) in pairwise(ring):
        _sg_rod(p, (ua, va, zp), (ub, vb, zp), 0.3, SPACE_RED)
        _sg_rod(p, (ua, va, zp + 1.1), (ub, vb, zp + 1.1), 0.09, shade(SPACE_RED, 0.9))
    for ua, va in ring[::2]:
        _sg_rod(p, (ua, va, zp), (ua, va, zp + 1.1), 0.07, shade(SPACE_RED, 0.9))


def _space_lcc(p: Painter) -> None:
    """The launch control centre: a long low block of white concrete, three storeys of window
    bands, its top storey's firing room looking out to the pad through a row of tilted windows,
    a bridge over to the hall, a dish on its roof and a canopy over its door."""
    u0, u1, v0, v1 = SPACE_LCC
    top = SPACE_LCC_TOP
    wall = (228, 226, 218)
    _sg_box(p, 6.0, 8.0, v1 - 0.2, SPACE_VAB[2] - 5.0, 7.2, 9.4, wall, shade(wall, 0.95), edge=0.85)
    _sap_wall(p, (6.0, v1 + 0.3), (8.0, v1 + 0.3), 7.6, 8.8, SPACE_GLASS)
    _sg_box(p, u0, u1, v0, v1, 0.0, top, wall, shade(wall, 0.94), edge=0.88)
    for z in (1.3, 4.4):
        _sap_wall(p, (u0 + 0.6, v0), (u1 - 0.6, v0), z, z + 1.6, SPACE_GLASS)
        _sap_wall(p, (u1, v0 + 0.6), (u1, v1 - 0.6), z, z + 1.6, SPACE_GLASS)
        for s in range(1, 15):
            a = u0 + 0.6 + (u1 - u0 - 1.2) * s / 15
            _sg_rod(p, (a, v0, z), (a, v0, z + 1.6), 0.06, wall)
        for s in range(1, 6):
            b = v0 + 0.6 + (v1 - v0 - 1.2) * s / 6
            _sg_rod(p, (u1, b, z), (u1, b, z + 1.6), 0.06, wall)
    _sap_wall(p, (u0 + 0.6, v0), (u1 - 0.6, v0), 7.5, 9.2, SPACE_GLASS)
    for s in range(1, 15):
        a = u0 + 0.6 + (u1 - u0 - 1.2) * s / 15
        _sg_rod(p, (a, v0, 7.5), (a, v0, 9.2), 0.06, wall)
    tilt = shade(SPACE_GLASS, 1.25)
    _sg_face(
        p,
        [
            (u1, v0 + 0.4, 7.2),
            (u1, v1 - 0.4, 7.2),
            (u1 + 1.0, v1 - 0.4, 9.8),
            (u1 + 1.0, v0 + 0.4, 9.8),
        ],
        tilt,
    )
    _sg_face(
        p, [(u1, v0 + 0.4, 7.2), (u1 + 1.0, v0 + 0.4, 9.8), (u1, v0 + 0.4, 9.8)], shade(wall, 0.9)
    )
    for s in range(1, 6):
        b = v0 + 0.4 + (v1 - v0 - 0.8) * s / 6
        _sg_rod(p, (u1, b, 7.2), (u1 + 1.0, b, 9.8), 0.07, (200, 200, 196))
    _sg_rod(p, (u1 + 1.0, v0 + 0.4, 9.9), (u1 + 1.0, v1 - 0.4, 9.9), 0.2, wall)
    _sap_wall(p, (u0 + 9.0, v0), (u0 + 11.0, v0), 0.0, 2.4, (60, 58, 56))
    _sg_box(p, u0 + 8.4, u0 + 11.6, v0 - 2.2, v0, 2.6, 2.9, (200, 198, 192))
    for uu in (u0 + 8.6, u0 + 11.4):
        _sg_rod(p, (uu, v0 - 2.0, 0.0), (uu, v0 - 2.0, 2.6), 0.12, (120, 120, 120))
    du, dv = u0 + 3.0, v0 + 4.0
    _sg_box(p, du - 0.4, du + 0.4, dv - 0.4, dv + 0.4, top, top + 1.6, (150, 150, 150))
    centre = (du + 0.6, dv - 0.6, top + 3.0)
    e1, e2 = (0.5, 0.5, 0.707), (0.707, -0.707, 0.0)
    _sg_disc(p, centre, e1, e2, 1.9, (232, 232, 228), 20)
    _sg_rod(p, centre, (centre[0] + 1.3, centre[1] - 1.3, centre[2] + 0.4), 0.06, (90, 90, 90))
    _sg_box(
        p, u0 + 9.0, u0 + 12.0, v0 + 2.0, v0 + 4.5, top, top + 1.1, (178, 178, 174), (196, 196, 192)
    )


def _space_sphere(p: Painter, u: float, v: float, r: float) -> None:
    """A spherical fuel tank of white-painted steel `r` metres round, held up round its waist by
    a ring of legs braced crosswise, a stair climbing to the walk round its top."""
    z = r + 1.6
    legs = [
        (u + r * 0.92 * math.cos(t), v + r * 0.92 * math.sin(t))
        for t in (math.pi / 8 + k * math.pi / 4 for k in range(8))
    ]
    steel = (150, 152, 150)
    near = sorted(legs, key=lambda q: q[0] - q[1])
    for k in range(8):
        _sg_box(
            p,
            legs[k][0] - 0.4,
            legs[k][0] + 0.4,
            legs[k][1] - 0.4,
            legs[k][1] + 0.4,
            0.0,
            0.3,
            SPACE_CONCRETE,
        )
    for a in near[:4]:
        _sg_rod(p, (*a, 0.0), (*a, z), 0.26, shade(steel, 0.8))
    _sap_ball(p, u, v, z, r, (236, 236, 230), 0.3)
    front = sorted(near[4:], key=lambda q: q[0] + q[1])
    for (ua, va), (ub, vb) in pairwise(front):
        _sg_rod(p, (ua, va, 0.3), (ub, vb, z - 1.2), 0.08, steel)
        _sg_rod(p, (ub, vb, 0.3), (ua, va, z - 1.2), 0.08, steel)
    for a in front:
        _sg_rod(p, (*a, 0.0), (*a, z - 0.4), 0.28, steel)
    _sg_rod(
        p,
        (u + r * 1.05, v - r * 0.3, 0.0),
        (u + r * 0.3, v - r * 0.3, z + r * 0.95),
        0.2,
        (92, 94, 98),
    )
    _sap_turned(
        p,
        u,
        v,
        [(z + r * 0.95, 1.2), (z + r * 0.95 + 0.4, 1.2)],
        lambda _h, _t: (130, 132, 134),
        steps=16,
    )


def _space_water_tower(p: Painter, u: float, v: float) -> None:
    """The water tower that floods the pad at launch: a white spheroid tank on a tall fluted
    column, a ladder up its side and a vent on top."""
    steel = (206, 208, 206)
    _sg_turned(p, u, v, [(0.0, 2.0), (1.6, 1.1), (21.0, 0.9)], steel, gloss=0.2, steps=20)
    _sap_turned(
        p,
        u,
        v,
        [(20.4, 0.9), (21.6, 2.2), (22.8, 3.1), (24.2, 3.4), (25.6, 3.1), (26.6, 2.1), (27.1, 0.7)],
        lambda h, _t: (226, 228, 226) if h < 23.4 or h > 24.0 else (88, 120, 150),
        steps=28,
        gloss=0.25,
    )
    _sg_rod(p, (u + 0.9, v - 0.9, 0.0), (u + 0.9, v - 0.9, 21.0), 0.1, (90, 94, 98))
    _sg_turned(p, u, v, [(27.0, 0.4), (27.7, 0.4), (28.0, 0.1)], (180, 182, 184), steps=10)


def _space_palm(p: Painter, u: float, v: float, high: float, rng: random.Random) -> None:
    """A cabbage palm of the Florida coast `high` metres tall: a rough grey-brown trunk criss-
    crossed with old leaf boots and a round head of stiff fan leaves on long stalks, the lowest
    hanging dead and brown."""
    lean = (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4))
    top = (u + lean[0], v + lean[1], high)
    foot = _sg_at(u, v)
    head = _sg_at(*top)
    _bar(p, foot, head, 0.42 * M, (118, 106, 90))
    _bar(p, (foot[0] + 0.1 * M, foot[1]), (head[0] + 0.1 * M, head[1]), 0.14 * M, (146, 132, 110))
    for k in range(int(high * 1.4)):
        t = 0.25 + 0.7 * k / (high * 1.4)
        x, y = foot[0] + (head[0] - foot[0]) * t, foot[1] + (head[1] - foot[1]) * t
        side = 0.16 * M if k % 2 else -0.16 * M
        _bar(p, (x - side, y + 0.1 * M), (x + side, y - 0.1 * M), 0.07 * M, (92, 80, 66))
    fronds = []
    for k in range(16):
        a = 2 * math.pi * k / 16 + rng.uniform(-0.15, 0.15)
        rise = rng.uniform(-0.35, 0.75) if k % 4 else rng.uniform(-0.9, -0.6)
        fronds.append((a, rise, rng.uniform(1.6, 2.1)))
    fronds.sort(key=lambda f: math.cos(f[0]) - math.sin(f[0]))
    for a, rise, long in fronds:
        d = (math.cos(rise) * math.cos(a), math.cos(rise) * math.sin(a), math.sin(rise))
        tip = _sg_at(top[0] + d[0] * long, top[1] + d[1] * long, top[2] + d[2] * long)
        mid = _sg_at(
            top[0] + d[0] * long * 0.45, top[1] + d[1] * long * 0.45, top[2] + d[2] * long * 0.45
        )
        if rise < -0.5:
            colour = (150, 120, 76)
        else:
            facing = 0.5 + 0.25 * (-math.cos(a) - math.sin(a)) / 1.414 + 0.35 * math.sin(rise)
            colour = (round(52 + 60 * facing), round(92 + 64 * facing), round(46 + 34 * facing))
        _bar(p, head, mid, 0.08 * M, shade(colour, 0.8))
        dx, dy = tip[0] - mid[0], tip[1] - mid[1]
        size = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / size * 0.42 * M, dx / size * 0.42 * M
        p.polygon(
            [
                mid,
                (tip[0] + nx, tip[1] + ny),
                (tip[0] + dx * 0.12, tip[1] + dy * 0.12),
                (tip[0] - nx, tip[1] - ny),
            ],
            colour,
        )
        _bar(p, mid, tip, 0.05 * M, shade(colour, 1.18))


def _space_car(p: Painter, u: float, v: float, colour: RGB, heading: float) -> None:
    """A car of the sixties 5 m long at (u, v) facing `heading`: a long low body with a wide
    bonnet and boot ending in small fins, a glasshouse under a white roof, chrome bumpers."""
    at = _sg_car_frame(u, v, 0.0, heading)

    def section(a: float, hw: float, low: float, high: float) -> list[P3]:
        return [at(a, -hw, low), at(a, hw, low), at(a, hw, high), at(a, -hw, high)]

    _sg_wheels(p, at, 3.0, 0.82, 0.34, heading, False)
    body = [
        section(-2.5, 0.88, 0.3, 0.9),
        section(-2.2, 0.95, 0.24, 0.92),
        section(2.2, 0.95, 0.24, 0.86),
        section(2.5, 0.9, 0.3, 0.8),
    ]
    _sg_loft(p, body, colour, gloss=0.4, edge=0.88)
    _sg_wheels(p, at, 3.0, 0.9, 0.34, heading, True)
    cabin = [
        section(-1.3, 0.82, 0.9, 0.98),
        section(-0.85, 0.74, 0.9, 1.42),
        section(0.6, 0.74, 0.9, 1.42),
        section(1.15, 0.82, 0.88, 0.96),
    ]
    _sg_loft(p, cabin, (40, 52, 64), gloss=0.6, edge=None)
    roof = [
        at(-0.8, -0.72, 1.43),
        at(-0.8, 0.72, 1.43),
        at(0.55, 0.72, 1.43),
        at(0.55, -0.72, 1.43),
    ]
    _sg_face(p, roof, (236, 234, 226), gloss=0.3)
    for a in (-2.55, 2.55):
        _sg_rod(p, at(a, -0.9, 0.38), at(a, 0.9, 0.38), 0.14, (214, 218, 222))


def _space_gate(p: Painter) -> None:
    """The guard post where the road comes in: a small white hut with a flat roof reaching out
    over its windows, and a barrier striped red and white lowered across the road."""
    u0, u1, v0, v1 = 24.4, 26.4, -2.3, 0.3
    hut = (232, 230, 222)
    _sg_box(p, u0, u1, v0, v1, 0.0, 2.7, hut, edge=0.85)
    _sap_wall(p, (u0 + 0.3, v0), (u1 - 0.3, v0), 1.1, 2.1, SPACE_GLASS)
    _sap_wall(p, (u1, v0 + 0.3), (u1, v1 - 0.3), 1.1, 2.1, SPACE_GLASS)
    _sap_wall(p, (u1, v1 - 1.0), (u1, v1 - 0.3), 0.0, 2.0, (90, 96, 104))
    _sg_box(p, u0 - 0.4, u1 + 0.4, v0 - 0.4, v1 + 0.4, 2.7, 3.0, (200, 198, 192), (214, 212, 206))
    _sg_box(p, 26.8, 27.3, -2.0, -1.5, 0.0, 1.0, (60, 62, 66))
    for k in range(8):
        a, b = 27.05 + k * 0.48, 27.05 + (k + 1) * 0.48
        _sg_rod(
            p, (a, -1.75, 0.95), (b, -1.75, 0.95), 0.12, (206, 50, 40) if k % 2 else (240, 240, 236)
        )


def space_center() -> Sprite:
    """A space centre filling its cell, as at the moon landings: the vehicle assembly building, a
    tall pale box with giant doors of stacked steel leaves, the wide gravel crawlerway out to the
    launch pad, where the tall white moon rocket with the black roll pattern stands on its
    launcher inside the red steel umbilical tower with its swing arms and hammerhead crane, over
    a flame trench black with soot; the low launch control centre with its tilted windows to the
    pad and a dish on the roof, two spherical fuel tanks, the water tower, cabbage palms, and the
    staff's cars of the sixties in the car park by the guard post at the gate."""
    rng = random.Random(1969)
    p = Painter(72, 72, (36, 50))
    outline = _space_ground(p)
    u0, u1, v0, v1 = SPACE_VAB
    t0, t1, s0, s1 = SPACE_TOWER
    ru, rv = SPACE_ROCKET
    pu, pv = SPACE_PAD
    _sg_shadows(
        p,
        outline,
        [
            _sg_cube(u0, u1, v0, v1, 0, SPACE_VAB_TOP),
            _sg_cube(u0 + 1, u0 + 11, v0 - 5, v0, 0, 11),
            _sg_cube(t0, t1, s0, s1, 0, SPACE_TOWER_TOP + 4),
            _sg_cube(ru - 1.4, ru + 1.4, rv - 1.4, rv + 1.4, 0, SPACE_BASE + 46),
            _sg_cube(*SPACE_LCC, 0, SPACE_LCC_TOP),
            _sg_cube(*SPACE_DECK, 0, SPACE_DECK_Z),
            _sg_cube(pu - 9, pu + 9, pv - 9, pv + 9, 0, SPACE_PAD_HIGH),
            _sg_cube(30.0, 32.0, 43.0, 45.0, 0, 7.0),
            _sg_cube(43.0, 45.0, 7.5, 9.5, 0, 7.0),
            _sg_cube(43.5, 44.5, 37.5, 38.5, 0, 27.0),
        ],
    )
    for u, v, h in ((15.0, 40.0, 7.0), (19.0, 42.5, 8.5), (22.5, 39.0, 6.5)):
        _space_palm(p, u, v, h, rng)
    _space_vab(p)
    _space_sphere(p, 31.0, 44.0, 3.0)
    _space_water_tower(p, 44.0, 38.0)
    _space_pad(p)
    _space_tower(p, False)
    _space_deck(p)
    _space_tower(p, True)
    _space_arms(p)
    _space_white_room(p)
    _space_rocket(p)
    _space_platforms(p)
    for u, v, h in ((2.0, 11.5, 6.5), (20.5, 13.5, 7.5), (9.5, -0.6, 6.0), (6.0, 1.2, 7.2)):
        _space_palm(p, u, v, h, rng)
    _space_lcc(p)
    for k, u in enumerate((21.7, 24.3, 29.5, 32.1, 37.3)):
        _space_car(p, u, 7.3, SPACE_CAR_PAINTS[k], -math.pi / 2)
    _space_car(p, 24.0, 3.7, SPACE_CAR_PAINTS[5], 0.0)
    _space_gate(p)
    for k, u in enumerate((32.1, 34.7)):
        _space_car(p, u, -0.2, SPACE_CAR_PAINTS[(6 + k) % len(SPACE_CAR_PAINTS)], math.pi / 2)
    _space_car(p, 29.9, -4.4, SPACE_CAR_PAINTS[1], -math.pi / 2)
    _space_sphere(p, 44.0, 8.5, 3.0)
    for u, v, coat, hat in (
        (19.6, 1.6, (236, 236, 232), None),
        (20.2, 2.4, (60, 70, 110), None),
        (38.0, 12.6, (236, 236, 232), (232, 232, 228)),
        (39.0, 11.6, (226, 150, 60), (232, 232, 228)),
        (13.0, 1.6, (130, 70, 60), None),
        (24.6, 19.0, (236, 236, 232), (232, 232, 228)),
        (15.0, 1.4, (60, 70, 110), None),
        (16.0, 1.0, (226, 196, 150), None),
        (14.6, 27.8, (236, 236, 232), (232, 232, 228)),
        (25.0, -3.0, (70, 80, 70), (70, 80, 70)),
    ):
        _sg_person(p, u, v, coat, hat=hat)
    return p.sprite()


# The Pear campus --------------------------------------------------------------------------
PEAR_GLASS: RGB = (132, 170, 192)
PEAR_GLASS_DEEP: RGB = (70, 98, 118)
PEAR_WHITE: RGB = (240, 240, 236)
PEAR_SOLAR: RGB = (50, 62, 94)
PEAR_SOLAR_LINE: RGB = (118, 136, 170)
PEAR_ROOF: RGB = (214, 216, 216)
PEAR_WATER: RGB = (72, 112, 122)
PEAR_FRUIT: RGB = (216, 206, 88)
# The middle of the pond in the courtyard (u, v) and how far it reaches along u and v.
PEAR_POND = (14.6, 31.4, 4.2, 3.0)
PEAR_CAR_PAINTS: tuple[RGB, ...] = (
    (236, 236, 234),
    (40, 42, 48),
    (168, 172, 178),
    (110, 30, 36),
    (236, 236, 234),
    (52, 74, 110),
    (196, 198, 202),
    (24, 26, 30),
    (150, 156, 150),
)

# The ring: its middle (u, v), its inner and outer radius, how far its floors and roof reach out
# past its glass, the height of each of its two storeys and of its roof.
PEAR_MIDDLE = (18.6, 26.4)
PEAR_INNER = 13.0
PEAR_OUTER = 19.5
PEAR_REACH = 1.0
PEAR_STOREY = 3.6
PEAR_ROOF_Z = 2 * PEAR_STOREY
PEAR_STEPS = 96
# The edge of the site the car park runs along: from its left corner to its bottom one (u, v).
PEAR_FRONT = ((14.0, -9.0), (45.6, -0.6))
# The visitor centre's ground and height.
PEAR_VISITORS = (39.0, 47.5, 11.0, 17.5)
PEAR_VISITORS_Z = 4.8


def _pear_at(r: float, t: float, z: float = 0.0) -> P3:
    """The point `r` metres out from the middle of the ring at the turn `t` (0 along u, a quarter
    turn along v), `z` up."""
    cu, cv = PEAR_MIDDLE
    return (cu + r * math.cos(t), cv + r * math.sin(t), z)


def _pear_front(t: float) -> bool:
    """Whether the ring's outer wall at the turn `t` faces the eye."""
    return math.cos(t) * _air_eye()[0] + math.sin(t) * _air_eye()[1] > 0


def _pear_turns(front: bool) -> list[tuple[float, float]]:
    """The turns each piece of the ring spans, those whose outer wall faces the eye if `front`,
    else those whose inner wall does."""
    out = []
    for k in range(PEAR_STEPS):
        t0, t1 = 2 * math.pi * k / PEAR_STEPS, 2 * math.pi * (k + 1) / PEAR_STEPS
        if _pear_front((t0 + t1) / 2) == front:
            out.append((t0, t1))
    return out


def _pear_band(
    p: Painter, r0: float, r1: float, t0: float, t1: float, z: float, colour: RGB
) -> None:
    """A flat piece of the ring `z` up, from `r0` to `r1` out and from the turn `t0` to `t1`."""
    _sg_face(
        p,
        [_pear_at(r0, t0, z), _pear_at(r1, t0, z), _pear_at(r1, t1, z), _pear_at(r0, t1, z)],
        colour,
    )


def _pear_upright(
    p: Painter,
    r: float,
    t0: float,
    t1: float,
    z0: float,
    z1: float,
    colour: RGB,
    gloss: float = 0.0,
) -> None:
    """An upright piece of the ring `r` out, from the turn `t0` to `t1`, from `z0` up to `z1`."""
    quad = [_pear_at(r, t0, z0), _pear_at(r, t1, z0), _pear_at(r, t1, z1), _pear_at(r, t0, z1)]
    _sg_face(p, quad, colour, gloss=gloss)


def _pear_glass(p: Painter, r: float, t0: float, t1: float, z0: float, z1: float, k: int) -> None:
    """A storey of curved glass `r` out between the turns `t0` and `t1`: the sky reflected in
    its top, the rooms dim behind it, a white mullion at its edge."""
    _pear_upright(p, r, t0, t1, z0, z1, PEAR_GLASS, gloss=0.5)
    _pear_upright(p, r, t0, t1, z0, z0 + (z1 - z0) * 0.45, PEAR_GLASS_DEEP, gloss=0.2)
    if k % 2 == 0:
        _sg_rod(p, _pear_at(r, t0, z0), _pear_at(r, t0, z1), 0.07, (214, 220, 224))


def _pear_slab(p: Painter, t0: float, t1: float, z: float, outward: bool, thick: float) -> None:
    """The white floor slab reaching out past the glass `z` up, out of the ring if `outward`
    else into the courtyard: its top and its edge."""
    if outward:
        r0, r1 = PEAR_OUTER, PEAR_OUTER + PEAR_REACH
    else:
        r0, r1 = PEAR_INNER, PEAR_INNER - PEAR_REACH
    _pear_upright(p, r1, t0, t1, z, z + thick, PEAR_WHITE)
    _pear_band(p, r0, r1, t0, t1, z + thick, PEAR_WHITE)


def _pear_roof(p: Painter, turns: Sequence[tuple[float, float]], outward: bool) -> None:
    """The roof over the ring's pieces at `turns`: its white edge turned to the eye, a white rim
    round it and rows of solar panels between."""
    z = PEAR_ROOF_Z + 0.4
    for t0, t1 in turns:
        if outward:
            _pear_upright(p, PEAR_OUTER + PEAR_REACH + 0.2, t0, t1, PEAR_ROOF_Z, z, PEAR_WHITE)
        else:
            _pear_upright(p, PEAR_INNER - PEAR_REACH - 0.2, t0, t1, PEAR_ROOF_Z, z, PEAR_WHITE)
    for t0, t1 in turns:
        _pear_band(
            p, PEAR_INNER - PEAR_REACH - 0.2, PEAR_OUTER + PEAR_REACH + 0.2, t0, t1, z, PEAR_ROOF
        )
    rows = [(PEAR_INNER + 0.1, PEAR_INNER + 2.5), (PEAR_INNER + 2.8, PEAR_INNER + 5.2)]
    rows.append((PEAR_INNER + 5.5, PEAR_OUTER + 0.2))
    for k, (t0, t1) in enumerate(turns):
        gap = (t1 - t0) * 0.08
        for j, (r0, r1) in enumerate(rows):
            glint = (k * 7 + j * 3) % 11 == 0
            colour = shade(PEAR_SOLAR, 1.35) if glint else PEAR_SOLAR
            _pear_band(p, r0, r1, t0 + gap, t1 - gap, z + 0.05, colour)
            mid = (r0 + r1) / 2
            _sg_rod(
                p,
                _pear_at(mid, t0 + gap, z + 0.06),
                _pear_at(mid, t1 - gap, z + 0.06),
                0.04,
                PEAR_SOLAR_LINE,
            )


def _pear_ring(p: Painter, front: bool) -> None:
    """The half of the great ring of offices on the far side of its courtyard, its inner glass
    turned to the eye, or when `front` the near half, its outer glass to the eye: two storeys
    of curved glass under white floor slabs reaching out as sunshades, the roof covered in solar
    panels, and doors under small canopies where the paths come in."""
    turns = _pear_turns(front)
    r = PEAR_OUTER if front else PEAR_INNER
    for k, (t0, t1) in enumerate(turns):
        _pear_glass(p, r, t0, t1, 0.0, PEAR_STOREY, k)
    if front:
        for door in (-math.pi / 4, -math.pi / 4 - 1.0, -math.pi / 4 + 0.9):
            _pear_upright(p, PEAR_OUTER + 0.02, door - 0.05, door + 0.05, 0.0, 2.6, (40, 52, 60))
            for t in (door - 0.07, door + 0.07):
                _sg_rod(
                    p,
                    _pear_at(PEAR_OUTER + 0.04, t, 0.0),
                    _pear_at(PEAR_OUTER + 0.04, t, 2.6),
                    0.08,
                    PEAR_WHITE,
                )
    for t0, t1 in turns:
        _pear_slab(p, t0, t1, PEAR_STOREY, front, 0.3)
    for k, (t0, t1) in enumerate(turns):
        _pear_glass(p, r, t0, t1, PEAR_STOREY + 0.3, PEAR_ROOF_Z, k)
    _pear_roof(p, turns, front)


def _pear_edge() -> Callable[[float, float], UV]:
    """Ground points along the front edge of the site: `t` of the way from its left corner to its
    bottom one and `inward` metres in from it."""
    (lu, lv), (bu, bv) = PEAR_FRONT
    du, dv = bu - lu, bv - lv
    long = math.hypot(du, dv)
    nu, nv = -dv / long, du / long

    def at(t: float, inward: float) -> UV:
        return (lu + du * t + nu * inward, lv + dv * t + nv * inward)

    return at


def _pear_pond_shape(grow: float = 0.0) -> list[UV]:
    """The outline of the courtyard's pond, `grow` metres wider all round."""
    pu, pv, ru, rv = PEAR_POND
    return [
        (
            pu + (ru + grow) * math.cos(a) + 0.5 * math.cos(3 * a),
            pv + (rv + grow) * math.sin(a) + 0.3 * math.sin(2 * a),
        )
        for a in (k * math.pi / 14 for k in range(28))
    ]


def _pear_ground(p: Painter) -> list[Point]:
    """The ground: the asphalt car park along the front edge of the site inside its kerb, a row
    of bays marked along the edge and the aisle before them, the drive in, a plaza of pale
    flagstones from it to the ring and the visitor centre, a concrete walk round the front of
    the ring and a gravel walk round the pond in its courtyard; the outline the shadows fall
    in."""
    at = _pear_edge()
    (lu, lv), (bu, bv) = PEAR_FRONT
    long = math.hypot(bu - lu, bv - lv)
    site = _sap_site()
    walk = [
        _pear_at(PEAR_OUTER + 3.0, t)[:2]
        for t in [-math.pi / 4 + (k - 14) * 0.07 for k in range(29)]
    ]
    walk += [
        _pear_at(PEAR_OUTER - 0.2, t)[:2]
        for t in [-math.pi / 4 + (14 - k) * 0.07 for k in range(29)]
    ]
    _sg_lay(p, walk, "concrete", kerb=True, seed=11)
    plaza = [
        at(0.55, 9.0),
        at(0.97, 9.0),
        (47.5, 20.0),
        _pear_at(PEAR_OUTER + 2.0, -0.4)[:2],
        _pear_at(PEAR_OUTER + 2.0, -math.pi / 4)[:2],
        _pear_at(PEAR_OUTER + 2.0, -1.1)[:2],
    ]
    _sg_lay(p, _sg_cut(plaza, _sap_site(0.4)), "flagstones", kerb=True, seed=12)
    park = [at(0.08, 0.6), at(0.74, 0.6), at(0.74, 10.4), at(0.08, 10.4)]
    _sg_lay(p, _sg_cut(park, site), "asphalt", kerb=True, seed=13)
    t = 0.09
    while t < 0.735:
        _sg_rod(p, (*at(t, 0.9), 0.0), (*at(t, 5.6), 0.0), 0.1, (232, 230, 222))
        t += 2.5 / long
    _sg_rod(p, (*at(0.09, 5.6), 0.0), (*at(0.73, 5.6), 0.0), 0.08, (214, 212, 204))
    for t in (0.2, 0.32, 0.44, 0.56):
        _sg_rod(p, (*at(t, 8.0), 0.0), (*at(t + 0.04, 8.0), 0.0), 0.12, (232, 230, 222))
    _sg_lay(
        p,
        _sg_cut([at(0.02, 5.8), at(0.09, 5.8), at(0.09, 10.4), at(0.02, 10.4)], site),
        "asphalt",
        kerb=True,
        seed=14,
    )
    _sg_lay(p, _pear_pond_shape(1.3), "gravel", fray=0.3, seed=15)
    _pear_pond(p, _pear_pond_shape())
    return _sap_outline()


def _pear_pond(p: Painter, shape: Sequence[UV]) -> None:
    """The pond in the courtyard: still dark water with the sky's light in it, a rim of stones
    and reeds at its edge."""
    _sg_face(p, [(u, v, 0.0) for u, v in shape], PEAR_WATER)
    cu = sum(q[0] for q in shape) / len(shape)
    cv = sum(q[1] for q in shape) / len(shape)
    inner = [(cu + (u - cu) * 0.6 - 0.4, cv + (v - cv) * 0.5 + 0.6) for u, v in shape]
    _sg_face(p, [(u, v, 0.0) for u, v in inner], shade(PEAR_WATER, 1.25))
    for (ua, va), (ub, vb) in pairwise([*shape, shape[0]]):
        _sg_rod(p, (ua, va, 0.02), (ub, vb, 0.02), 0.2, (170, 164, 150))
    for k, (u, v) in enumerate(shape):
        if k % 3 == 0:
            x, y = _sg_at(u, v)
            for dx in (-0.2, 0.0, 0.2):
                _bar(p, (x + dx * M, y), (x + dx * 1.6 * M, y - 0.9 * M), 0.06 * M, (96, 124, 60))


def _pear_tree(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A pear tree of the orchard: a short trunk and an upright crown of glossy leaves, narrow
    at its foot and full above, hung with ripe yellow-green pears."""
    x, y = _sg_at(u, v)
    high = rng.uniform(4.6, 5.4)
    _bar(p, (x, y), (x, y - 1.7 * M), 0.22 * M, TRUNK)
    _bar(p, (x, y - 1.4 * M), (x - 0.4 * M, y - 2.2 * M), 0.1 * M, TRUNK)
    _bar(p, (x, y - 1.4 * M), (x + 0.4 * M, y - 2.3 * M), 0.1 * M, TRUNK)
    dark, mid, light = (56, 104, 46), (84, 136, 58), (126, 170, 78)
    w, cy = 1.15 * M, y - (high * 0.6) * M
    top, low = y - high * M, y - 1.8 * M
    p.polygon(
        [
            (x - w * 0.5, low),
            (x + w * 0.5, low),
            (x + w, cy),
            (x + w * 0.7, top + w * 0.5),
            (x, top),
            (x - w * 0.7, top + w * 0.5),
            (x - w, cy),
        ],
        dark,
    )
    for _ in range(6):
        dx, dy = rng.uniform(-0.65, 0.35) * w, rng.uniform(-1.4, 0.6) * w
        s = rng.uniform(0.35, 0.5) * w
        p.blob(x + dx - s, cy + dy - s, x + dx + s, cy + dy + s, mid)
    for _ in range(3):
        dx, dy = rng.uniform(-0.7, -0.1) * w, rng.uniform(-1.5, -0.3) * w
        s = rng.uniform(0.2, 0.3) * w
        p.blob(x + dx - s, cy + dy - s, x + dx + s, cy + dy + s, light)
    for k in range(7):
        dx, dy = rng.uniform(-0.85, 0.75) * w, rng.uniform(-1.2, 0.9) * w
        px, py = x + dx, cy + dy
        fruit = shade(PEAR_FRUIT, 1.06) if dx < 0 else shade(PEAR_FRUIT, 0.88)
        p.blob(px - 0.14 * M, py - 0.08 * M, px + 0.14 * M, py + 0.22 * M, fruit)
        p.blob(px - 0.08 * M, py - 0.24 * M, px + 0.08 * M, py, fruit)
        if k % 3 == 0:
            p.blob(px - 0.09 * M, py - 0.06 * M, px - 0.01 * M, py + 0.04 * M, (244, 236, 160))


def _pear_oak(p: Painter, u: float, v: float, high: float, rng: random.Random) -> None:
    """A broad oak of the hills round the campus `high` metres tall: a stout forked trunk and a
    wide spreading crown of dusky green, lit on its left."""
    x, y = _sg_at(u, v)
    r = high * 0.42 * M
    _bar(p, (x, y), (x, y - high * 0.4 * M), 0.4 * M, (98, 80, 62))
    _bar(p, (x, y - high * 0.3 * M), (x - r * 0.5, y - high * 0.55 * M), 0.2 * M, (98, 80, 62))
    _bar(p, (x, y - high * 0.3 * M), (x + r * 0.5, y - high * 0.58 * M), 0.2 * M, (98, 80, 62))
    cy = y - high * 0.66 * M
    dark, mid, light = (52, 82, 50), (78, 108, 62), (116, 142, 82)
    p.blob(x - r * 1.15, cy - r * 0.75, x + r * 1.15, cy + r * 0.65, dark)
    for _ in range(7):
        dx, dy = rng.uniform(-0.9, 0.6) * r, rng.uniform(-0.6, 0.2) * r
        s = rng.uniform(0.35, 0.5) * r
        p.blob(x + dx - s, cy + dy - s * 0.8, x + dx + s, cy + dy + s * 0.7, mid)
    for _ in range(4):
        dx, dy = rng.uniform(-0.9, 0.0) * r, rng.uniform(-0.7, -0.2) * r
        s = rng.uniform(0.2, 0.32) * r
        p.blob(x + dx - s, cy + dy - s * 0.8, x + dx + s, cy + dy + s * 0.7, light)


def _pear_visitors(p: Painter) -> None:
    """The visitor centre: a low box of glass under a thin pale roof reaching out over a terrace,
    stone cores and a shop's tables seen through the glass, an olive tree in a planter at its
    door."""
    u0, u1, v0, v1 = PEAR_VISITORS
    top = PEAR_VISITORS_Z
    _sg_face(p, [(u0, v0, 0.05), (u1, v0, 0.05), (u1, v1, 0.05), (u0, v1, 0.05)], (206, 202, 192))
    stone = (214, 200, 172)
    _sg_box(p, u0 + 1.5, u0 + 3.5, v0 + 2.0, v1 - 1.5, 0.0, top, stone, edge=0.85)
    _sg_box(p, u1 - 3.0, u1 - 1.2, v0 + 2.5, v1 - 2.0, 0.0, top, stone, edge=0.85)
    for k in range(3):
        tu = u0 + 4.6 + k * 1.3
        _sg_box(p, tu, tu + 0.9, v0 + 1.6, v0 + 3.6, 0.0, 0.9, (196, 176, 140), (220, 204, 172))
    for tu, tv in ((u0 + 5.0, v0 + 1.0), (u0 + 7.2, v0 + 1.3), (u0 + 4.2, v1 - 2.6)):
        _sg_person(p, tu, tv, (70, 80, 110))
    glass = (150, 186, 204)
    for a, b in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1))):
        quad = [(*a, 0.0), (*b, 0.0), (*b, top), (*a, top)]
        p.glaze([_sg_at(*q) for q in quad], glass, 0.42)
        long = math.hypot(b[0] - a[0], b[1] - a[1])
        n = int(long / 1.8)
        for k in range(n + 1):
            q = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
            _sg_rod(p, (*q, 0.0), (*q, top), 0.05, (226, 230, 232))
    roof = (226, 224, 218)
    _sg_box(
        p,
        u0 - 1.4,
        u1 + 1.4,
        v0 - 1.6,
        v1 + 1.0,
        top,
        top + 0.35,
        roof,
        shade(roof, 1.04),
        edge=0.9,
    )
    for k in range(4):
        q = (u0 + 1.0 + k * 2.4, v1 - 1.2)
        _sg_box(
            p,
            q[0],
            q[0] + 1.4,
            q[1] - 0.6,
            q[1] + 0.6,
            top + 0.35,
            top + 0.5,
            (120, 130, 150),
            (130, 142, 166),
        )


def _pear_car(p: Painter, u: float, v: float, colour: RGB, heading: float, tall: bool) -> None:
    """A car of today 4.6 m long at (u, v) facing `heading`: a rounded hatchback, or a taller
    estate if `tall`, dark glass all round under its roof, black tyres round alloy wheels."""
    at = _sg_car_frame(u, v, 0.0, heading)
    lift = 0.12 if tall else 0.0

    def section(a: float, hw: float, low: float, high: float, round_off: float = 0.14) -> list[P3]:
        return [
            at(a, -hw, low),
            at(a, hw, low),
            at(a, hw, high - round_off),
            at(a, hw - round_off, high),
            at(a, -hw + round_off, high),
            at(a, -hw, high - round_off),
        ]

    _sg_wheels(p, at, 2.75, 0.84, 0.36 + lift / 2, heading, False)
    body = [
        section(-2.3, 0.86, 0.32 + lift, 0.94 + lift, 0.12),
        section(-2.0, 0.92, 0.26 + lift, 1.0 + lift),
        section(1.6, 0.92, 0.26 + lift, 0.94 + lift),
        section(2.3, 0.84, 0.32 + lift, 0.74 + lift, 0.12),
    ]
    _sg_loft(p, body, colour, gloss=0.45, edge=0.9)
    _sg_wheels(p, at, 2.75, 0.9, 0.36 + lift / 2, heading, True)
    roof = 1.5 + lift * 2
    cabin = [
        section(-2.15, 0.84, 0.94 + lift, 1.0 + lift, 0.05),
        section(-1.9, 0.76, 0.96 + lift, roof - 0.04, 0.18),
        section(0.5, 0.76, 0.96 + lift, roof, 0.18),
        section(1.35, 0.86, 0.9 + lift, 1.0 + lift, 0.05),
    ]
    _sg_loft(p, cabin, (32, 40, 50), gloss=0.7, edge=None)
    top = [
        at(-1.8, -0.55, roof + 0.01),
        at(-1.8, 0.55, roof + 0.01),
        at(0.4, 0.55, roof + 0.01),
        at(0.4, -0.55, roof + 0.01),
    ]
    _sg_face(p, top, colour, gloss=0.4)


def _pear_cyclist(p: Painter, u: float, v: float, heading: float, coat: RGB) -> None:
    """Someone riding a white bicycle at (u, v) towards `heading`: two thin wheels, the frame
    between them, a rider bent over the bars."""
    at = _sg_car_frame(u, v, 0.0, heading)
    e1 = (math.cos(heading), -math.sin(heading), 0.0)
    for a in (-0.55, 0.55):
        _sg_disc(p, at(a, 0.0, 0.34), e1, (0.0, 0.0, 1.0), 0.34, (40, 40, 44), 14)
        _sg_disc(p, at(a, 0.0, 0.34), e1, (0.0, 0.0, 1.0), 0.27, (150, 160, 150), 14)
    frame = (236, 236, 232)
    for a, b in (
        ((-0.55, 0.34), (-0.05, 0.9)),
        ((-0.05, 0.9), (0.5, 0.92)),
        ((0.5, 0.92), (0.55, 0.34)),
        ((-0.05, 0.9), (0.05, 0.34)),
        ((0.05, 0.34), (-0.55, 0.34)),
    ):
        _sg_rod(p, at(a[0], 0.0, a[1]), at(b[0], 0.0, b[1]), 0.07, frame)
    _sg_rod(p, at(-0.1, 0.0, 0.95), at(0.2, 0.0, 1.55), 0.34, coat)
    _sg_rod(p, at(0.2, 0.0, 1.5), at(0.5, 0.0, 1.0), 0.12, shade(coat, 0.85))
    _sg_rod(p, at(-0.05, 0.0, 0.95), at(0.15, 0.0, 0.5), 0.14, (52, 56, 70))
    x, y = _sg_at(*at(0.28, 0.0, 1.72))
    p.blob(x - 0.13 * M, y - 0.15 * M, x + 0.13 * M, y + 0.12 * M, (226, 184, 152))
    p.blob(x - 0.15 * M, y - 0.2 * M, x + 0.15 * M, y - 0.04 * M, (60, 62, 70))


def _pear_ring_shadow(p: Painter, outline: Sequence[Point]) -> None:
    """The shadow the ring throws, onto the ground outside it and into its courtyard."""
    solids = []
    for k in range(PEAR_STEPS):
        t0, t1 = 2 * math.pi * k / PEAR_STEPS, 2 * math.pi * (k + 1) / PEAR_STEPS
        pts = [
            _pear_at(r, t, z)
            for r in (PEAR_INNER - PEAR_REACH, PEAR_OUTER + PEAR_REACH)
            for t in (t0, t1)
            for z in (0.0, PEAR_ROOF_Z)
        ]
        solids.append(pts)
    _sg_shadows(p, outline, solids)


def _pear_olive(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """An old olive tree in a square stone planter on the plaza: a gnarled twisting trunk and a
    loose crown of silvery grey-green leaves."""
    _sg_box(p, u - 0.8, u + 0.8, v - 0.8, v + 0.8, 0.0, 0.5, (206, 196, 172), (120, 96, 70))
    x, y = _sg_at(u, v, 0.5)
    _bar(p, (x, y), (x - 0.3 * M, y - 1.2 * M), 0.26 * M, (110, 100, 86))
    _bar(p, (x - 0.3 * M, y - 1.2 * M), (x + 0.2 * M, y - 2.0 * M), 0.2 * M, (110, 100, 86))
    dark, mid, light = (96, 112, 86), (132, 148, 116), (176, 188, 160)
    cy, r = y - 2.6 * M, 1.4 * M
    p.blob(x - r, cy - r * 0.7, x + r, cy + r * 0.6, dark)
    for _ in range(6):
        dx, dy = rng.uniform(-0.8, 0.6) * r, rng.uniform(-0.6, 0.3) * r
        sz = rng.uniform(0.25, 0.4) * r
        p.blob(x + dx - sz, cy + dy - sz * 0.8, x + dx + sz, cy + dy + sz * 0.7, mid)
    for _ in range(3):
        dx, dy = rng.uniform(-0.8, -0.1) * r, rng.uniform(-0.6, -0.2) * r
        sz = rng.uniform(0.15, 0.25) * r
        p.blob(x + dx - sz, cy + dy - sz, x + dx + sz, cy + dy + sz, light)


def _pear_woods(rng: random.Random) -> list[UV]:
    """Where the oaks stand round the ring: scattered over the ground between it and the edges
    of the site, clear of the car park, the plaza and the visitor centre."""
    at = _pear_edge()
    out: list[UV] = []
    for k in range(160):
        t = 2 * math.pi * k / 160 + rng.uniform(-0.02, 0.02)
        if -math.pi / 4 - 1.25 < (t + math.pi) % (2 * math.pi) - math.pi < -math.pi / 4 + 1.0:
            continue
        r = PEAR_OUTER + rng.uniform(3.6, 12.0)
        u, v, _ = _pear_at(r, t)
        if not _sap_inside(u, v, 2.0):
            continue
        if any(math.hypot(u - a, v - b) < 3.3 for a, b in out):
            continue
        out.append((u, v))
    for t, inward in ((0.03, 14.0), (0.9, 4.5)):
        q = at(t, inward)
        if _sap_inside(*q, 2.0):
            out.append(q)
    return out


def pear_hq() -> Sprite:
    """The campus of the Pear computer company: a great ring of offices of curved glass two
    storeys high under white floor slabs and a roof of solar panels, round a courtyard planted
    as an orchard of pear trees heavy with fruit about a pond; a low glass visitor centre under a
    thin pale roof, an asphalt car park along the front with the staff's cars in their bays,
    a plaza with olive trees in planters, walks with people on foot and on white bicycles, and
    old oaks round about."""
    rng = random.Random(1980)
    p = Painter(72, 50, (36, 27))
    outline = _pear_ground(p)
    _pear_ring_shadow(p, outline)
    u0, u1, v0, v1 = PEAR_VISITORS
    _sg_shadows(p, outline, [_sg_cube(u0 - 1.4, u1 + 1.4, v0 - 1.6, v1 + 1.0, 0, PEAR_VISITORS_Z)])
    oaks = _pear_woods(rng)
    oaks.sort(key=lambda q: q[0] - q[1])
    cu, cv = PEAR_MIDDLE
    back = [q for q in oaks if (q[0] - cu) - (q[1] - cv) < 0]
    for u, v in back:
        _pear_oak(p, u, v, rng.uniform(6.0, 8.0), rng)
    _pear_ring(p, False)
    trees = []
    pu, pv, ru, rv = PEAR_POND
    for i in range(-5, 6):
        for j in range(-5, 6):
            u, v = cu + i * 3.4, cv + j * 3.4
            if math.hypot(u - cu, v - cv) > PEAR_INNER - 2.0:
                continue
            if math.hypot((u - pu) / (ru + 2.2), (v - pv) / (rv + 2.2)) < 1.0:
                continue
            trees.append((u, v))
    trees.sort(key=lambda q: q[0] - q[1])
    for u, v in trees:
        _pear_tree(p, u, v, rng)
    for u, v, coat in (
        (pu + 1.5, pv + 3.6, (200, 70, 60)),
        (pu - 4.2, pv - 1.0, (60, 80, 120)),
        (pu + 4.6, pv + 0.5, (230, 226, 214)),
    ):
        _sg_person(p, u, v, coat)
    _pear_ring(p, True)
    at = _pear_edge()
    (lu, lv), (bu, bv) = PEAR_FRONT
    long = math.hypot(bu - lu, bv - lv)
    nu, nv = -(bv - lv) / long, (bu - lu) / long
    heading = math.atan2(-nv, nu)
    spots = []
    t, k = 0.09 + 1.25 / long, 0
    while t < 0.73:
        if k % 6 not in (2,) and k != 9:
            spots.append((at(t, 3.2), heading + math.pi, k))
        t += 2.5 / long
        k += 1
    spots.append((at(0.4, 8.0), heading + math.pi / 2, 3))
    for u, v in [q for q in oaks if q not in back]:
        _pear_oak(p, u, v, rng.uniform(6.0, 8.0), rng)
    for u, v in ((40.0, 20.6), (35.4, 14.6), (33.0, 9.4)):
        _pear_olive(p, u, v, rng)
    _pear_visitors(p)
    spots.sort(key=lambda s: s[0][0] - s[0][1])
    for (u, v), turn, k in spots:
        _pear_car(p, u, v, PEAR_CAR_PAINTS[k % len(PEAR_CAR_PAINTS)], turn, k % 3 == 1)
    for u, v, h, coat in (
        (36.6, 11.2, 0.4, (220, 90, 60)),
        (24.0, 9.6, 2.5, (60, 120, 160)),
        (48.6, 21.0, 1.9, (90, 150, 90)),
        (7.0, 12.0, 3.4, (230, 200, 70)),
    ):
        _pear_cyclist(p, u, v, h, coat)
    for u, v, coat in (
        (37.0, 9.0, (40, 40, 44)),
        (37.6, 9.7, (230, 228, 220)),
        (31.6, 13.4, (120, 60, 80)),
        (44.4, 9.4, (60, 70, 120)),
        (28.0, 9.4, (90, 90, 96)),
    ):
        _sg_person(p, u, v, coat)
    return p.sprite()
