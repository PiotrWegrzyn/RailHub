"""The salt mine cathedral and the world's fair, two novelties filling their whole cell, modelled
in metres by the house (parts.METRE) as solids on a layout, on the hexagonal ground of the aircraft
works (aircraft.AIR_SITE): `u` along the lit walls, `v` back along the shaded ones, the middle of
the cell at (22.5, 22.5)."""

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art.aircraft import AIR_MIDDLE, AIR_SITE, _air_lit
from railroads.ui.pixel.art.arms_and_rails import _cylinder
from railroads.ui.pixel.art.homes import Face, _ledge, _pane, _rod
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, along_hex, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, _bar
from railroads.ui.pixel.art.studio_and_giga import (
    _sg_at,
    _sg_box,
    _sg_cube,
    _sg_cut,
    _sg_face,
    _sg_facing,
    _sg_lay,
    _sg_rod,
    _sg_shadows,
    _sg_solid,
)

type P3 = tuple[float, float, float]
type Local = Callable[[float, float, float], P3]

M = METRE
F = AIR_SITE

# How far the ground of a site reaches from the middle of its cell to its left and right sides, in
# painter units: inside the railing the map lays round it.
SF_HALF = 30.0

SF_SKIN: RGB = (226, 186, 154)


# The site ------------------------------------------------------------------------------------
def _sf_hexagon(half: float = SF_HALF) -> list[tuple[float, float]]:
    """The corners (u, v) of the hexagonal ground of a site reaching `half` painter units either
    side of the middle of its cell, its edges running along the roads round the cell."""
    top = half / math.sqrt(3)
    corners = (
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    )
    site = [(22.5 + (x + 2 * y) / (2 * M), 22.5 + (x - 2 * y) / (2 * M)) for x, y in corners]
    return along_hex(site, AIR_MIDDLE)


def _sf_inside(u: float, v: float, half: float = SF_HALF) -> bool:
    """Whether (u, v) lies on the ground of a site `half` painter units either side."""
    x, y = _sg_at(u, v)
    top = half / math.sqrt(3)
    return abs(x) <= half and abs(y) <= top - abs(x) * top / (2 * half)


def _sf_clip(
    shape: Sequence[tuple[float, float]], half: float = SF_HALF
) -> list[tuple[float, float]]:
    """The part of the flat outline `shape` (u, v) on the ground of a site `half` either side."""
    return _sg_cut(shape, _sf_hexagon(half))


def _sf_outline(half: float = SF_HALF) -> list[Point]:
    """The site's hexagon on the screen, where shadows fall."""
    return [_sg_at(u, v) for u, v in _sf_hexagon(half)]


def _sf_lerp(a: P3, b: P3, t: float) -> P3:
    """The point `t` of the way from `a` to `b`."""
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t


def _sf_rod(p: Painter, a: P3, b: P3, wide: float, colour: RGB) -> None:
    """A bar `wide` metres thick from `a` to `b` in metres on the site."""
    _bar(p, _sg_at(*a), _sg_at(*b), wide * M, colour)


def _sf_ellipse(
    p: Painter,
    at: Local,
    a: float,
    h: float,
    la: float,
    lh: float,
    colour: RGB,
    s: float = 0.0,
    tilt: float = 0.0,
) -> None:
    """An oval `la` by `lh` metres standing upright in a local frame's plane at `s`, its middle at
    (a, h), turned `tilt` radians."""
    ct, st = math.cos(tilt), math.sin(tilt)
    ring = []
    for t in np.linspace(0, 2 * math.pi, 18, endpoint=False):
        x, z = la * math.cos(t), lh * math.sin(t)
        ring.append(_sg_at(*at(a + x * ct - z * st, s, h + x * st + z * ct)))
    p.polygon(ring, colour)


def _sf_dot(p: Painter, x: float, y: float, r: float, colour: RGB) -> None:
    """A round dot `r` metres across its middle at (x, y) on the screen."""
    p.blob(x - r * M, y - r * M, x + r * M, y + r * M, colour)


def _sf_haze(
    p: Painter, x: float, y: float, rx: float, ry: float, colour: RGB, alpha: float
) -> None:
    """An oval of `colour` laid `alpha` opaque over what is drawn, `rx` by `ry` units about
    (x, y) on the screen, such as a shadow at someone's feet or a glow."""
    ring = [
        (x + rx * math.cos(t), y + ry * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)
    ]
    p.glaze(ring, colour, alpha)


def _sf_lit(colour: RGB, points: Sequence[P3]) -> RGB:
    """`colour` as it shows on a flat facet through `points` turned to the eye."""
    n = _sg_facing(points)
    return _air_lit(colour, n if n is not None else (0.0, 0.0, 1.0))


def _sf_courses(
    p: Painter,
    quad: Sequence[P3],
    colour: RGB,
    course: float,
    rng: random.Random,
    *,
    piece: float = 0.45,
    spread: float = 0.08,
    joint: float = 0.68,
    edge: float | None = 0.6,
    moss: int = 0,
) -> None:
    """A plane of roof from its eave (`quad`[0] to [1]) up to its top edge ([2] back to [3]),
    covered in courses `course` metres deep of pieces about `piece` wide, each a touch lighter or
    darker, as shingles or slates weather, with `moss` patches of moss and lichen: lit by the
    way it faces."""
    e0, e1, t1, t0 = quad
    tone = _sf_lit(colour, quad)
    p.polygon([_sg_at(*q) for q in quad], tone, None if edge is None else shade(tone, edge))
    deep = math.dist(e0, t0)
    rows = max(1, int(deep / course))
    for r in range(rows):
        s0, s1 = r / rows, (r + 1) / rows
        a0, a1 = _sf_lerp(e0, t0, s0), _sf_lerp(e1, t1, s0)
        b0, b1 = _sf_lerp(e0, t0, s1), _sf_lerp(e1, t1, s1)
        long = math.dist(a0, a1)
        count = max(1, int(long / piece))
        shift = (r % 2) * 0.5
        for k in range(count):
            if rng.random() < 0.5:
                f0 = max(0.0, (k + shift) / count)
                f1 = min(1.0, (k + shift + 1) / count)
                tint = shade(tone, 1 + rng.uniform(-spread, spread))
                p.polygon(
                    [
                        _sg_at(*_sf_lerp(a0, a1, f0)),
                        _sg_at(*_sf_lerp(a0, a1, f1)),
                        _sg_at(*_sf_lerp(b0, b1, f1)),
                        _sg_at(*_sf_lerp(b0, b1, f0)),
                    ],
                    tint,
                )
        _sf_rod(p, a0, a1, 0.05, shade(tone, joint))
    for _ in range(moss):
        a, b = rng.uniform(0.05, 0.95), rng.uniform(0.0, 0.5)
        centre = _sf_lerp(_sf_lerp(e0, e1, a), _sf_lerp(t0, t1, a), b)
        x, y = _sg_at(*centre)
        w, h = rng.uniform(0.5, 1.4) * M, rng.uniform(0.3, 0.7) * M
        p.glaze([(x - w, y), (x, y - h), (x + w, y), (x, y + h)], (92, 104, 72), 0.22)


# People and beasts -----------------------------------------------------------------------------
def _sf_figure(
    p: Painter,
    u: float,
    v: float,
    coat: RGB,
    *,
    legs: RGB = (48, 46, 52),
    skirt: RGB | None = None,
    wide: float = 0.32,
    hat: str = "",
    hat_colour: RGB = (34, 32, 36),
    shawl: RGB | None = None,
    staff: bool = False,
    lamp: bool = False,
    parasol: RGB | None = None,
    child: bool = False,
    z: float = 0.0,
) -> None:
    """Someone standing at (u, v): legs or a skirt `wide` metres out at its hem, a coat lit on the
    left, a shawl over the shoulders, a head bare or under a top hat, a bowler, a straw boater, a
    cap, a bonnet, a headscarf or a miner's peaked cap, and a pilgrim's staff, a lamp or an open
    parasol in hand."""
    x, y = _sg_at(u, v, z)
    m = M * (0.62 if child else 1.0)

    def pt(a: float, b: float) -> Point:
        return x + a * m, y - b * m

    sx, sy = pt(0.12, -0.01)
    _sf_haze(p, sx, sy, 0.42 * m, 0.12 * m, (30, 28, 26), 0.28)
    if skirt is not None:
        p.polygon([pt(-wide, 0.0), pt(wide, 0.0), pt(0.16, 0.95), pt(-0.16, 0.95)], skirt)
        p.polygon(
            [pt(0.04, 0.0), pt(wide, 0.0), pt(0.16, 0.95), pt(0.04, 0.95)], shade(skirt, 0.76)
        )
        p.polygon(
            [pt(-wide, 0.0), pt(wide, 0.0), pt(wide - 0.02, 0.07), pt(-wide + 0.02, 0.07)],
            shade(skirt, 0.62),
        )
        waist = 0.92
    else:
        _bar(p, pt(-0.09, 0.0), pt(-0.09, 0.86), 0.16 * m, shade(legs, 0.92))
        _bar(p, pt(0.09, 0.0), pt(0.09, 0.86), 0.16 * m, shade(legs, 0.72))
        waist = 0.8
    top = waist + 0.6
    p.polygon([pt(-0.23, waist), pt(0.23, waist), pt(0.2, top), pt(-0.2, top)], coat)
    p.polygon([pt(0.04, waist), pt(0.23, waist), pt(0.2, top), pt(0.04, top)], shade(coat, 0.76))
    if skirt is None:
        p.polygon(
            [pt(-0.24, waist), pt(0.24, waist), pt(0.26, waist - 0.22), pt(-0.26, waist - 0.22)],
            shade(coat, 0.9),
        )
    if shawl is not None:
        p.polygon(
            [
                pt(-0.26, top - 0.02),
                pt(0.26, top - 0.02),
                pt(0.18, top - 0.36),
                pt(-0.2, top - 0.4),
            ],
            shawl,
        )
    head = top + 0.02
    if staff:
        _bar(p, pt(-0.36, -0.02), pt(-0.4, head + 0.5), 0.07 * m, (120, 92, 60))
    if lamp:
        _bar(p, pt(-0.2, top - 0.1), pt(-0.36, waist + 0.15), 0.12 * m, shade(coat, 0.9))
        p.blob(*pt(-0.46, waist + 0.18), *pt(-0.26, waist - 0.08), (250, 214, 120))
        _sf_dot(p, *pt(-0.36, waist + 0.05), 0.05, (255, 244, 200))
    p.blob(*pt(-0.12, head + 0.27), *pt(0.12, head), SF_SKIN)
    if hat == "top":
        p.polygon(
            [
                pt(-0.2, head + 0.2),
                pt(0.2, head + 0.2),
                pt(0.2, head + 0.25),
                pt(-0.2, head + 0.25),
            ],
            hat_colour,
        )
        p.polygon(
            [
                pt(-0.12, head + 0.24),
                pt(0.12, head + 0.24),
                pt(0.13, head + 0.56),
                pt(-0.11, head + 0.56),
            ],
            hat_colour,
        )
    elif hat == "bowler":
        p.blob(*pt(-0.19, head + 0.3), *pt(0.19, head + 0.2), hat_colour)
        p.blob(*pt(-0.12, head + 0.42), *pt(0.12, head + 0.22), hat_colour)
    elif hat == "boater":
        p.polygon(
            [
                pt(-0.24, head + 0.22),
                pt(0.24, head + 0.22),
                pt(0.24, head + 0.27),
                pt(-0.24, head + 0.27),
            ],
            hat_colour,
        )
        p.polygon(
            [
                pt(-0.13, head + 0.26),
                pt(0.13, head + 0.26),
                pt(0.13, head + 0.38),
                pt(-0.13, head + 0.38),
            ],
            hat_colour,
        )
        _bar(p, pt(-0.13, head + 0.29), pt(0.13, head + 0.29), 0.05 * m, (40, 40, 60))
    elif hat == "cap":
        p.blob(*pt(-0.14, head + 0.36), *pt(0.14, head + 0.2), hat_colour)
    elif hat == "miner":
        p.polygon(
            [
                pt(-0.15, head + 0.22),
                pt(0.15, head + 0.22),
                pt(0.11, head + 0.48),
                pt(-0.11, head + 0.48),
            ],
            hat_colour,
        )
        _bar(p, pt(-0.2, head + 0.22), pt(0.06, head + 0.22), 0.06 * m, shade(hat_colour, 0.7))
    elif hat == "bonnet":
        p.blob(*pt(-0.17, head + 0.36), *pt(0.15, head + 0.1), hat_colour)
        p.blob(*pt(-0.17, head + 0.33), *pt(-0.02, head + 0.08), shade(hat_colour, 1.1))
    elif hat == "scarf":
        p.polygon(
            [
                pt(-0.16, head + 0.32),
                pt(0.15, head + 0.32),
                pt(0.18, head - 0.04),
                pt(-0.15, head - 0.06),
            ],
            hat_colour,
        )
        p.blob(*pt(-0.15, head + 0.36), *pt(0.15, head + 0.2), hat_colour)
        p.blob(*pt(-0.05, head + 0.22), *pt(0.11, head + 0.04), SF_SKIN)
    else:
        p.blob(*pt(-0.13, head + 0.3), *pt(0.13, head + 0.17), hat_colour)
    if parasol is not None:
        _bar(p, pt(0.2, top - 0.1), pt(0.42, head + 0.62), 0.04 * m, (60, 50, 40))
        cx, cy = pt(0.42, head + 0.62)
        r = 0.48 * m
        p.polygon(
            [
                (cx - r, cy + 0.12 * m),
                (cx, cy - 0.3 * m),
                (cx + r, cy + 0.12 * m),
                (cx, cy + 0.2 * m),
            ],
            parasol,
        )
        p.polygon(
            [(cx, cy - 0.3 * m), (cx + r, cy + 0.12 * m), (cx, cy + 0.2 * m)], shade(parasol, 0.8)
        )


def _sf_horse(
    p: Painter, at: Local, coat: RGB, mane: RGB, k: float = 2.0, stride: float = 0.0
) -> None:
    """A heavy draught horse in a local frame `at`, its head towards +a, drawn `k` times its size
    so it shows among the buildings like every beast (parts.BEAST): legs with dark hooves and
    pale feathered feet, a deep barrel, an arched neck under its mane, a long head with pricked
    ears, a full tail and its black collar; `stride` swings its legs as it walks."""

    def q(a: float, s: float, h: float) -> P3:
        return at(a * k, s * k, h * k)

    def rod(a0, s0, h0, a1, s1, h1, wide, colour):
        _sg_rod(p, q(a0, s0, h0), q(a1, s1, h1), wide * k, colour)

    far, near = shade(coat, 0.68), coat
    hoof, feather = (40, 36, 34), (222, 214, 196)
    for a, s, swing in ((-0.55, -0.2, -stride), (0.55, -0.2, stride)):
        rod(a, s, 1.0, a + swing, s, 0.1, 0.17, far)
        rod(a + swing, s, 0.0, a + swing, s, 0.22, 0.2, shade(feather, 0.7))
    rod(-0.92, 0.0, 1.38, -1.1, 0.0, 0.55, 0.2, mane)
    _sf_ellipse(p, lambda a, s, h: q(a, s, h), -0.02, 1.2, 0.82, 0.36, near)
    _sf_ellipse(p, lambda a, s, h: q(a, s, h), -0.52, 1.25, 0.38, 0.37, shade(near, 1.04))
    _sf_ellipse(p, lambda a, s, h: q(a, s, h), 0.5, 1.22, 0.37, 0.39, near)
    _sf_ellipse(p, lambda a, s, h: q(a, s, h), -0.12, 1.44, 0.6, 0.1, shade(near, 1.16))
    _sf_ellipse(p, lambda a, s, h: q(a, s, h), 0.0, 0.98, 0.6, 0.12, shade(near, 0.82))
    neck = [q(0.42, 0, 1.4), q(0.8, 0, 2.02), q(1.06, 0, 1.98), q(0.94, 0, 1.18)]
    p.polygon([_sg_at(*c) for c in neck], near)
    rod(0.46, 0.02, 1.6, 0.86, 0.02, 2.08, 0.14, mane)
    _sf_ellipse(p, lambda a, s, h: q(a, s, h), 1.2, 1.8, 0.34, 0.12, near, tilt=-0.85)
    _sf_ellipse(p, lambda a, s, h: q(a, s, h), 1.38, 1.58, 0.08, 0.08, shade(near, 0.7))
    rod(0.98, 0.0, 2.0, 0.95, 0.0, 2.22, 0.07, near)
    for a, s, swing in ((-0.62, 0.2, stride), (0.48, 0.2, -stride)):
        rod(a, s, 1.02, a + swing, s, 0.1, 0.18, near)
        rod(a + swing, s, 0.0, a + swing, s, 0.24, 0.21, feather)
        rod(a + swing, s, 0.0, a + swing, s, 0.08, 0.21, hoof)
    strap = (40, 32, 28)
    rod(0.62, 0.05, 1.0, 0.8, 0.05, 1.88, 0.24, strap)
    rod(0.7, 0.06, 1.42, -0.56, 0.06, 1.42, 0.07, strap)
    rod(-0.1, 0.06, 1.58, -0.1, 0.06, 0.92, 0.12, strap)
    rod(0.72, 0.07, 1.22, 0.86, 0.07, 1.8, 0.06, (214, 176, 84))


def _sf_along(u: float, v: float, heading: float, z: float = 0.0) -> Local:
    """Local metres from (u, v, z) facing `heading` (0 along u, a quarter turn along -v): `a`
    forward, `s` to its right towards the viewer when it faces u, `h` up."""
    ca, sa = math.cos(heading), math.sin(heading)
    return lambda a, s, h: (u + a * ca - s * sa, v - a * sa - s * ca, z + h)


def _sf_wheel(
    p: Painter, at: Local, a: float, s: float, r: float, colour: RGB, spokes: int = 10
) -> None:
    """A spoked wheel `r` round standing at `a` along a local frame, `s` across it."""
    rim = [at(a + r * math.cos(t), s, r + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)]
    for q0, q1 in pairwise(rim):
        _sf_rod(p, q0, q1, 0.1, shade(colour, 0.7))
    for n in range(spokes):
        t = 2 * math.pi * n / spokes
        _sf_rod(
            p,
            at(a, s, r),
            at(a + r * 0.92 * math.cos(t), s, r + r * 0.92 * math.sin(t)),
            0.05,
            colour,
        )
    hub = [
        _sg_at(*at(a + 0.12 * math.cos(t), s, r + 0.12 * math.sin(t)))
        for t in np.linspace(0, 2 * math.pi, 9)[:-1]
    ]
    p.polygon(hub, shade(colour, 0.6))


# The salt mine cathedral --------------------------------------------------------------------
SALT_TIMBER: RGB = (118, 88, 62)
SALT_BATTEN: RGB = (82, 60, 44)
SALT_BEAM: RGB = (70, 52, 40)
SALT_SHINGLE: RGB = (146, 138, 126)
SALT_FIELDSTONE: RGB = (142, 136, 124)
SALT_WHITE: RGB = (238, 238, 230)
SALT_JOINT: RGB = (204, 204, 194)
SALT_ROCK: RGB = (204, 208, 200)
SALT_ROCK_VEIN: RGB = (150, 160, 150)
SALT_SLATE: RGB = (88, 92, 104)
SALT_CASK: RGB = (178, 140, 94)
SALT_HOOP: RGB = (72, 64, 58)
SALT_DARK: RGB = (30, 26, 26)
SALT_GLOW: RGB = (255, 206, 120)
SALT_IRON: RGB = (52, 52, 56)
SALT_RAIL: RGB = (150, 150, 156)
SALT_SLEEPER: RGB = (100, 80, 62)
SALT_GREY_HORSE: RGB = (196, 192, 184)
SALT_BAY_HORSE: RGB = (128, 80, 50)

# The shaft house: its ground, the height of its walls and of its ridge.
SALT_HOUSE = (4.0, 23.0, 31.0, 44.0)
SALT_WALL = 7.0
SALT_RIDGE = 19.6
# The horse gin: its middle, the reach of its roof and the ring its horses walk.
SALT_GIN = (33.0, 40.5)
SALT_GIN_ROOF = 3.6
SALT_GIN_WALK = 7.0
# The stone hall over the stair down to the chapel, run out from the shaft house, and the
# portal on its front.
SALT_WING = (6.0, 17.0, 18.0, 31.0)
SALT_WING_WALL = 5.4
SALT_PORTAL = (7.9, 15.1, 17.0, 18.0)
SALT_PORTAL_TOP = 7.0
SALT_RUBBLE: RGB = (150, 138, 118)
# The open shed where the casks are stored, and the gin horses' stable.
SALT_SHED = (31.0, 41.0, 20.0, 25.4)
SALT_STABLE = (42.0, 50.0, 23.5, 29.5)


def _salt_ground(p: Painter) -> None:
    """The mine's yard: trodden gravel over the site but for the wooded bank behind the stone
    hall, a ring of earth trodden by the gin's horses, and setts with a kerb before the hall
    where the visitors queue and along the road in from the gate."""
    yard = _sf_clip(
        [(4, 34), (16, 15), (10, 4), (14, -12), (60, -12), (60, 60), (10, 60)], SF_HALF - 1.5
    )
    _sg_lay(p, yard, "gravel", fray=0.9, seed=31)
    gu, gv = SALT_GIN
    ring = [
        (gu + 8.6 * math.cos(t), gv + 8.6 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 28)[:-1]
    ]
    _sg_lay(p, _sf_clip(ring, SF_HALF - 1.6), "earth", fray=0.7, seed=32)
    fore = [(-2.0, 3.0), (20.0, 3.0), (20.0, 16.8), (6.0, 16.8), (-2.0, 9.0)]
    _sg_lay(p, _sf_clip(fore, SF_HALF - 1.5), "setts", kerb=True, seed=33)
    road = [(20.0, 4.6), (52.0, 4.6), (52.0, 10.4), (20.0, 10.4)]
    _sg_lay(p, _sf_clip(road, SF_HALF - 0.6), "setts", kerb=True, seed=34)


def _salt_track(p: Painter, points: Sequence[tuple[float, float]]) -> None:
    """A narrow-gauge track on the ground along the line through `points`: sleepers every 0.6 m
    and two rails."""
    dense: list[tuple[float, float, float, float]] = []
    for (ua, va), (ub, vb) in pairwise(points):
        length = math.hypot(ub - ua, vb - va)
        du, dv = (ub - ua) / length, (vb - va) / length
        t = 0.0
        while t < length:
            dense.append((ua + du * t, va + dv * t, du, dv))
            t += 0.3
    for k, (u, v, du, dv) in enumerate(dense):
        if k % 2 == 0:
            _sf_rod(
                p,
                (u - dv * 0.62, v + du * 0.62, 0.03),
                (u + dv * 0.62, v - du * 0.62, 0.03),
                0.22,
                SALT_SLEEPER,
            )
    for s in (-0.34, 0.34):
        line = [(u - dv * s, v + du * s, 0.1) for u, v, du, dv in dense]
        for a, b in pairwise(line):
            _sf_rod(p, a, b, 0.1, SALT_RAIL)


def _salt_boards(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, rng: random.Random
) -> None:
    """Upright tarred boards with battens over their joints on a wall from `s0` to `s1` along it,
    each board weathered its own shade."""
    s = s0
    while s < s1 - 0.05:
        _pane(p, face, s, min(s + 0.36, s1), z0, z1, shade(SALT_TIMBER, rng.uniform(0.88, 1.1)))
        s += 0.36
    s = s0 + 0.36
    while s < s1 - 0.1:
        _rod(p, face, (s, z0), (s, z1), 0.07, SALT_BATTEN)
        s += 0.36


def _salt_window(
    p: Painter, face: Face, s: float, z0: float, wide: float, high: float, lit: bool = False
) -> None:
    """A small window of four panes in a plank frame, its glass dark or glowing."""
    frame = (200, 188, 164)
    _pane(p, face, s - wide / 2 - 0.12, s + wide / 2 + 0.12, z0 - 0.12, z0 + high + 0.12, frame)
    _pane(
        p, face, s - wide / 2, s + wide / 2, z0, z0 + high, (232, 190, 110) if lit else (48, 56, 70)
    )
    _rod(p, face, (s, z0), (s, z0 + high), 0.06, frame)
    _rod(p, face, (s - wide / 2, z0 + high / 2), (s + wide / 2, z0 + high / 2), 0.06, frame)


def _salt_hipped(
    p: Painter,
    ground: tuple[float, float, float, float],
    eave: float,
    ridge: float,
    colour: RGB,
    course: float,
    piece: float,
    rng: random.Random,
    moss: int = 0,
) -> tuple[P3, P3]:
    """A hipped roof over `ground` (u0, u1, v0, v1 of its eaves) from `eave` up to `ridge`, its
    planes the same pitch, its front and right planes shown with their courses; the ends of its
    ridge."""
    u0, u1, v0, v1 = ground
    half = (v1 - v0) / 2
    mid = (v0 + v1) / 2
    r0, r1 = (u0 + half, mid, ridge), (u1 - half, mid, ridge)
    _sf_courses(
        p, [(u0, v0, eave), (u1, v0, eave), r1, r0], colour, course, rng, piece=piece, moss=moss
    )
    _sf_courses(
        p,
        [(u1, v0, eave), (u1, v1, eave), r1, r1],
        colour,
        course,
        rng,
        piece=piece,
        moss=moss // 2,
    )
    _sf_rod(p, (u1, v0, eave), r1, 0.2, shade(colour, 0.78))
    _sf_rod(p, r0, r1, 0.22, shade(colour, 0.82))
    return r0, r1


def _salt_shaft_house(p: Painter, rng: random.Random) -> None:
    """The shaft house over the shaft: a tall block of tarred upright boards on a fieldstone
    plinth under a steep hipped roof of grey shingles, a great double door on the lit side where
    the tubs run out on their rails, small windows, a pair of dormers, and astride its ridge the
    open headgear with the rope sheaves, the gin's ropes running up to them."""
    u0, u1, v0, v1 = SALT_HOUSE
    _sg_box(p, u0, u1, v0, v1, 0.0, 0.8, SALT_FIELDSTONE, edge=0.75)
    _sg_box(p, u0 + 0.1, u1 - 0.1, v0 + 0.1, v1 - 0.1, 0.8, SALT_WALL, SALT_TIMBER, edge=0.7)
    lit = Face(F, u0 + 0.1, v0 + 0.1, True)
    side = Face(F, u1 - 0.1, v0 + 0.1, False)
    length, depth = u1 - u0 - 0.2, v1 - v0 - 0.2
    _salt_boards(p, lit, 0.0, length, 0.8, SALT_WALL, rng)
    _salt_boards(p, side, 0.0, depth, 0.8, SALT_WALL, rng)
    for face, end, posts in ((lit, length, 6), (side, depth, 4)):
        for s in np.linspace(0, end, posts):
            _rod(p, face, (s, 0.8), (s, SALT_WALL), 0.26, SALT_BEAM)
        _rod(p, face, (0, 3.6), (end, 3.6), 0.18, SALT_BEAM)
        _rod(p, face, (0, SALT_WALL - 0.14), (end, SALT_WALL - 0.14), 0.26, SALT_BEAM)
    door = (14.0, 17.6)
    _pane(p, lit, door[0] - 0.26, door[1] + 0.26, 0.8, 4.6, SALT_BEAM)
    _pane(p, lit, door[0], door[1], 0.8, 4.4, (36, 30, 28))
    _pane(p, lit, door[0] + 0.3, door[1] - 0.3, 0.8, 1.8, (58, 48, 40))
    for s, sign in ((door[0], -1), (door[1], 1)):
        leaf = [
            lit.at(s, 0.85, 0.0),
            lit.at(s + sign * 1.6, 0.85, 1.2),
            lit.at(s + sign * 1.6, 4.35, 1.2),
            lit.at(s, 4.35, 0.0),
        ]
        p.polygon(leaf, shade(SALT_TIMBER, 1.02 if sign < 0 else 0.84))
        for z0 in (1.1, 2.6, 4.0):
            _bar(p, lit.at(s, z0, 0.0), lit.at(s + sign * 1.6, z0, 1.2), 0.14 * M, SALT_BATTEN)
        _bar(p, lit.at(s, 1.1, 0.0), lit.at(s + sign * 1.6, 4.0, 1.2), 0.12 * M, SALT_BATTEN)
    _pane(p, lit, door[0] - 0.4, door[1] + 0.4, 4.9, 5.5, shade(SALT_TIMBER, 0.8))
    _rod(p, lit, (door[0] - 0.4, 5.5), (door[1] + 0.4, 5.5), 0.12, SALT_BEAM)
    for s, glow in ((1.4, False), (11.2, True), (20.0, False)):
        _salt_window(p, lit, s, 4.4 if s < 12 else 3.9, 0.9, 1.1, glow)
    for s in (4.0, 6.6, 9.2):
        _salt_window(p, lit, s, 5.6, 0.8, 0.8)
    for s in (2.6, 9.8):
        _salt_window(p, side, s, 3.9, 0.9, 1.1)
    for s in (2.6, 6.2, 9.8):
        _salt_window(p, side, s, 5.5, 0.8, 0.8)
    _pane(p, side, 5.6, 7.0, 0.8, 3.1, SALT_BEAM)
    _pane(p, side, 5.75, 6.85, 0.8, 2.95, shade(SALT_TIMBER, 0.86))
    over = 0.8
    r0, r1 = _salt_hipped(
        p,
        (u0 - over, u1 + over, v0 - over, v1 + over),
        SALT_WALL - 0.3,
        SALT_RIDGE,
        SALT_SHINGLE,
        0.38,
        0.34,
        rng,
        14,
    )
    eave = SALT_WALL - 0.3
    pitch = (SALT_RIDGE - eave) / ((v1 - v0) / 2 + over)
    for dv in (-3.4, 3.0):
        du = u1 + over - 2.4
        _salt_dormer(p, du, (v0 + v1) / 2 + dv, eave + (u1 + over - du - 0.9) * pitch, rng)
    _salt_lantern(p, (r0[0] + r1[0]) / 2, r0[1], SALT_RIDGE - 1.6, rng)
    su, sv = (r0[0] + r1[0]) / 2 + 1.9, r0[1]
    gu, gv = SALT_GIN
    for dv in (-0.55, 0.55):
        _sf_rod(
            p,
            (gu - 1.6, gv - 1.0 + dv * 0.4, 4.2),
            (su, sv + dv, SALT_RIDGE - 1.6 + 3.3),
            0.08,
            (58, 50, 44),
        )


def _salt_dormer(p: Painter, u: float, v: float, base: float, rng: random.Random) -> None:
    """A little boarded dormer with a shingled hood on the shaft house's hip, its front `base`
    up, its hatch open."""
    z = base + 1.0
    _sg_box(p, u - 0.6, u + 0.9, v - 0.7, v + 0.7, z - 1.2, z + 0.6, SALT_TIMBER, edge=0.7)
    _sg_face(
        p,
        [
            (u + 0.91, v - 0.45, z - 0.9),
            (u + 0.91, v + 0.45, z - 0.9),
            (u + 0.91, v + 0.45, z + 0.3),
            (u + 0.91, v - 0.45, z + 0.3),
        ],
        SALT_DARK,
    )
    _sg_solid(
        p,
        [
            (u - 0.7, v - 0.95, z + 0.5),
            (u + 1.15, v - 0.95, z + 0.5),
            (u + 1.15, v + 0.95, z + 0.5),
            (u - 0.7, v + 0.95, z + 0.5),
        ],
        [
            (u - 0.7, v, z + 1.3),
            (u + 1.15, v, z + 1.3),
            (u + 1.15, v, z + 1.3),
            (u - 0.7, v, z + 1.3),
        ],
        SALT_SHINGLE,
        edge=0.7,
    )


def _salt_lantern(p: Painter, u: float, v: float, z0: float, rng: random.Random) -> None:
    """The headgear astride the shaft house's ridge: an open timber frame on four corner posts,
    braced, holding the two great rope sheaves over the shaft, under a little hipped cap of
    shingles with an iron vane."""
    hu, hv = 2.3, 1.4
    z1 = z0 + 5.6
    posts = [(u - hu, v - hv), (u + hu, v - hv), (u + hu, v + hv), (u - hu, v + hv)]
    back = [posts[0], posts[3]]
    front = [posts[1], posts[2]]
    for a, b in back:
        _sf_rod(p, (a, b, z0), (a, b, z1), 0.26, shade(SALT_BEAM, 0.85))
    _sf_rod(p, (u - hu, v - hv, z0 + 2.2), (u - hu, v + hv, z0 + 2.2), 0.18, shade(SALT_BEAM, 0.85))
    for k, dv in enumerate((-0.55, 0.55)):
        wheel_v = v + dv
        hub = z0 + 3.3
        centre = (u, wheel_v, hub)
        rim = [
            (u + 1.9 * math.cos(t), wheel_v, hub + 1.9 * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 29)
        ]
        tone = shade((104, 104, 110), 1.0 if k else 0.78)
        for q0, q1 in pairwise(rim):
            _sf_rod(p, q0, q1, 0.24, tone)
        for q0, q1 in pairwise(rim[2:12]):
            _sf_rod(p, q0, q1, 0.08, shade(tone, 1.4))
        for n in range(8):
            t = math.pi * n / 4
            _sf_rod(
                p, centre, (u + 1.8 * math.cos(t), wheel_v, hub + 1.8 * math.sin(t)), 0.08, tone
            )
        _sf_rod(p, (u - 0.2, wheel_v, hub), (u + 0.2, wheel_v, hub), 0.36, SALT_IRON)
    _sf_rod(p, (u, v - hv, z0 + 3.3), (u, v + hv, z0 + 3.3), 0.14, SALT_IRON)
    for a, b in front:
        _sf_rod(p, (a, b, z0), (a, b, z1), 0.28, SALT_BEAM)
    _sf_rod(p, (u + hu, v - hv, z0 + 2.2), (u + hu, v + hv, z0 + 2.2), 0.18, SALT_BEAM)
    _sf_rod(p, (u - hu, v - hv, z0 + 0.4), (u + hu, v - hv, z0 + 0.4), 0.2, SALT_BEAM)
    _sf_rod(p, (u - hu, v - hv, z0 + 0.4), (u + hu, v - hv, z1 - 0.3), 0.14, SALT_BEAM)
    _sf_rod(p, (u + hu, v - hv, z0 + 0.4), (u + hu, v + hv, z1 - 0.3), 0.14, SALT_BEAM)
    for a, b in ((posts[0], posts[1]), (posts[1], posts[2])):
        _sf_rod(p, (*a, z1), (*b, z1), 0.24, SALT_BEAM)
    o = 0.5
    _salt_hipped(
        p,
        (u - hu - o, u + hu + o, v - hv - o, v + hv + o),
        z1 - 0.1,
        z1 + 2.0,
        SALT_SHINGLE,
        0.3,
        0.28,
        rng,
    )
    tip = z1 + 2.0
    _sf_rod(p, (u, v, tip - 0.1), (u, v, tip + 1.6), 0.09, SALT_IRON)
    p.polygon(
        [_sg_at(u, v, tip + 1.55), _sg_at(u + 1.0, v, tip + 1.35), _sg_at(u, v, tip + 1.15)],
        SALT_IRON,
    )


def _salt_gin(p: Painter, rng: random.Random) -> None:
    """The horse gin that winds the shaft's ropes: a great rope drum on an upright axle under a
    steep octagonal roof of shingles on six timber posts, four long sweeps out from its foot,
    two of them drawn round by a grey and a bay draught horse walking their ring, drawn twice
    their size like every beast, with a lad walking behind."""
    gu, gv = SALT_GIN
    reach = SALT_GIN_ROOF
    posts = [
        (gu + (reach - 0.5) * math.cos(t), gv + (reach - 0.5) * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 7)[:-1] + 0.3
    ]
    back = [q for q in posts if (q[0] - gu) - (q[1] - gv) < -0.5]
    front = [q for q in posts if (q[0] - gu) - (q[1] - gv) >= -0.5]
    for u, v in back:
        _sf_rod(p, (u, v, 0.0), (u, v, 5.8), 0.28, shade(SALT_BEAM, 0.8))
    walkers = []
    for angle in (math.radians(-100), math.radians(10)):
        hu, hv = gu + SALT_GIN_WALK * math.cos(angle), gv + SALT_GIN_WALK * math.sin(angle)
        tu, tv = -math.sin(angle), math.cos(angle)
        walkers.append((angle, hu, hv, math.atan2(-tv, tu)))
    sweeps = [a for a, *_ in walkers] + [math.radians(80), math.radians(170)]
    for a in sweeps[2:]:
        end = (gu + 5.6 * math.cos(a), gv + 5.6 * math.sin(a), 2.3)
        _sf_rod(p, (gu, gv, 2.3), end, 0.26, SALT_BEAM)
    _sf_rod(p, (gu, gv, 0.0), (gu, gv, 8.0), 0.5, SALT_BEAM)
    _cylinder(
        p,
        F,
        (gu, gv, 2.7),
        (gu, gv, 4.5),
        2.0,
        shade(SALT_TIMBER, 1.08),
        cap=shade(SALT_TIMBER, 1.2),
        steps=20,
    )
    for z in np.linspace(2.95, 4.25, 8):
        ring = [
            (gu + 2.02 * math.cos(t), gv + 2.02 * math.sin(t), z)
            for t in np.linspace(-math.pi * 0.8, math.pi * 0.3, 11)
        ]
        for a, b in pairwise(ring):
            _sf_rod(p, a, b, 0.08, (172, 150, 110))
    for z in (2.7, 4.5):
        ring = [
            (gu + 2.06 * math.cos(t), gv + 2.06 * math.sin(t), z)
            for t in np.linspace(-math.pi * 0.8, math.pi * 0.3, 11)
        ]
        for a, b in pairwise(ring):
            _sf_rod(p, a, b, 0.14, SALT_BEAM)
    for angle, *_ in walkers:
        end = (
            gu + (SALT_GIN_WALK - 1.0) * math.cos(angle),
            gv + (SALT_GIN_WALK - 1.0) * math.sin(angle),
            2.3,
        )
        _sf_rod(p, (gu, gv, 2.3), end, 0.28, SALT_BEAM)
        _sf_rod(p, (gu, gv, 2.7), _sf_lerp((gu, gv, 2.3), end, 0.55), 0.16, SALT_BEAM)
    for u, v in front:
        _sf_rod(p, (u, v, 0.0), (u, v, 5.8), 0.28, SALT_BEAM)
    ring8 = [
        (gu + reach * math.cos(t), gv + reach * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8
    ]
    apex = (gu, gv, 11.6)
    for (a0, b0), (a1, b1) in pairwise([*ring8, ring8[0]]):
        quad = [(a0, b0, 5.6), (a1, b1, 5.6), apex, apex]
        if _sg_facing(quad[:3], (gu, gv, 6.5)) is not None:
            _sf_courses(p, quad, SALT_SHINGLE, 0.36, rng, piece=0.3, edge=0.62)
    _sf_rod(p, apex, (gu, gv, 12.8), 0.1, SALT_IRON)
    x, y = _sg_at(gu, gv, 12.8)
    p.ellipse(x - 0.18 * M, y - 0.18 * M, x + 0.18 * M, y + 0.18 * M, (204, 166, 84))
    for walker in sorted(walkers, key=lambda w: w[1] - w[2]):
        _salt_gin_horse(p, walker, rng)


def _salt_gin_horse(
    p: Painter, walker: tuple[float, float, float, float], rng: random.Random
) -> None:
    """One of the gin's horses walking its ring at the end of its sweep, a lad behind the near
    one."""
    angle, hu, hv, heading = walker
    coat = SALT_GREY_HORSE if angle < 0 else SALT_BAY_HORSE
    _sf_horse(p, _sf_along(hu, hv, heading), coat, shade(coat, 0.5), BEAST / M, 0.12)
    if angle < 0:
        bu, bv = hu - 3.4 * math.cos(heading), hv + 3.4 * math.sin(heading)
        _sf_figure(p, bu, bv, (96, 84, 70), hat="cap", hat_colour=(70, 60, 50))


def _salt_ashlar(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, rng: random.Random
) -> None:
    """Courses of salt-white ashlar on a wall from `s0` to `s1` along it: fine joints between
    blocks a touch lighter or greyer than the next."""
    course = 0.5
    z = z0
    row = 0
    while z < z1 - 0.05:
        top = min(z + course, z1)
        s = s0 - (row % 2) * 0.45
        while s < s1:
            a, b = max(s, s0), min(s + 0.9, s1)
            if b - a > 0.05:
                _pane(p, face, a, b, z, top, shade(SALT_WHITE, rng.uniform(0.94, 1.0)))
                _rod(p, face, (a, z), (a, top), 0.04, SALT_JOINT)
            s += 0.9
        _rod(p, face, (s0, top), (s1, top), 0.04, SALT_JOINT)
        z = top
        row += 1


def _salt_rubble(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, rng: random.Random
) -> None:
    """Rough grey-brown stones laid in courses over a wall from `s0` to `s1` along it, each its
    own shade, with the mortar showing between them."""
    _pane(p, face, s0, s1, z0, z1, shade(SALT_RUBBLE, 0.8))
    z = z0
    while z < z1 - 0.1:
        high = min(rng.uniform(0.28, 0.42), z1 - z)
        s = s0 - rng.uniform(0, 0.3)
        while s < s1:
            long = rng.uniform(0.35, 0.75)
            a, b = max(s, s0) + 0.04, min(s + long, s1) - 0.04
            if b - a > 0.08:
                _pane(
                    p,
                    face,
                    a,
                    b,
                    z + 0.04,
                    z + high - 0.035,
                    shade(SALT_RUBBLE, rng.uniform(0.86, 1.14)),
                )
            s += long
        z += high


def _salt_wing(p: Painter, rng: random.Random) -> None:
    """The stone hall over the stair down to the chapel, a wing run out from the shaft house:
    walls of rough grey stone on a plinth with quoins and a cornice of dressed salt-white stone,
    tall barred windows, a low hipped roof of dark slate and a glazed lantern along its ridge
    lighting the stair."""
    u0, u1, v0, v1 = SALT_WING
    wall = SALT_WING_WALL
    _sg_box(p, u0 - 0.15, u1 + 0.15, v0 - 0.15, v1, 0.0, 0.6, SALT_FIELDSTONE, edge=0.75)
    _sg_box(p, u0, u1, v0, v1, 0.6, wall, SALT_RUBBLE, edge=0.8)
    lit = Face(F, u0, v0, True)
    side = Face(F, u1, v0, False)
    _salt_rubble(p, lit, 0.0, u1 - u0, 0.6, wall, rng)
    _salt_rubble(p, side, 0.0, v1 - v0, 0.6, wall, rng)
    for face, end in ((lit, u1 - u0), (side, v1 - v0)):
        for z in np.arange(0.6, wall - 0.2, 0.5):
            k = round((z - 0.6) / 0.5) % 2
            for s, w in ((0.0, 0.7 if k else 0.4), (end, -(0.7 if k else 0.4))):
                if face is side and s == end:
                    continue
                _pane(
                    p,
                    face,
                    min(s, s + w),
                    max(s, s + w),
                    z,
                    z + 0.46,
                    shade(SALT_WHITE, 1.05),
                    o=0.02,
                )
        _ledge(p, face, 0.0, end, wall, 0.25, 0.35, shade(SALT_WHITE, 0.98))
        _ledge(p, face, 0.0, end, 0.95, 0.1, 0.35, shade(SALT_FIELDSTONE, 1.1))
    for face, spots in ((side, (2.4, 6.2, 10.0)),):
        for s in spots:
            _pane(p, face, s - 0.65, s + 0.65, 1.6, 4.3, shade(SALT_WHITE, 1.05))
            _pane(p, face, s - 0.46, s + 0.46, 1.8, 4.1, (52, 58, 70))
            for d in (-0.22, 0.0, 0.22):
                _rod(p, face, (s + d, 1.8), (s + d, 4.1), 0.05, SALT_IRON)
            _rod(p, face, (s - 0.46, 2.95), (s + 0.46, 2.95), 0.05, SALT_IRON)
            _ledge(p, face, s - 0.6, s + 0.6, 1.65, 0.12, 0.14, SALT_WHITE)
            _ledge(p, face, s - 0.7, s + 0.7, 4.55, 0.1, 0.22, SALT_WHITE)
    over = 0.4
    eave = wall + 0.1
    a0, a1, b0, b1 = u0 - over, u1 + over, v0 - over, v1
    mid = (a0 + a1) / 2
    ridge = eave + (mid - a0) * 0.45
    r0, r1 = (mid, b0 + (mid - a0), ridge), (mid, b1, ridge)
    _sf_courses(p, [(a0, b0, eave), (a0, b1, eave), r1, r0][::-1], SALT_SLATE, 0.3, rng, piece=0.42)
    _sf_courses(p, [(a0, b0, eave), (a1, b0, eave), r0, r0], SALT_SLATE, 0.3, rng, piece=0.42)
    _sf_courses(p, [(a1, b0, eave), (a1, b1, eave), r1, r0], SALT_SLATE, 0.3, rng, piece=0.42)
    _sf_rod(p, (a1, b0, eave), r0, 0.18, shade(SALT_SLATE, 0.8))
    lu0, lu1 = mid - 1.1, mid + 1.1
    lv0, lv1 = r0[1] + 1.0, b1 - 1.4
    low = ridge - 0.5
    glass = (150, 176, 190)
    _sg_box(p, lu0, lu1, lv0, lv1, low, low + 0.9, shade(SALT_WHITE, 0.9), edge=0.75)
    ends = [
        (lu0 - 0.15, lv0 - 0.15, low + 0.9),
        (lu1 + 0.15, lv0 - 0.15, low + 0.9),
        (lu1 + 0.15, lv1 + 0.15, low + 0.9),
        (lu0 - 0.15, lv1 + 0.15, low + 0.9),
    ]
    top = [
        (mid, lv0 + 0.9, low + 1.9),
        (mid, lv0 + 0.9, low + 1.9),
        (mid, lv1 - 0.9, low + 1.9),
        (mid, lv1 - 0.9, low + 1.9),
    ]
    _sg_solid(p, ends, top, glass, gloss=0.6, edge=0.7)
    for v in np.linspace(lv0 + 0.4, lv1 - 0.4, 6):
        _sf_rod(
            p,
            (lu1 + 0.15, v, low + 0.9),
            (mid, min(max(v, lv0 + 0.9), lv1 - 0.9), low + 1.9),
            0.05,
            SALT_IRON,
        )
    _sf_rod(p, (mid, lv0 + 0.9, low + 1.92), (mid, lv1 - 0.9, low + 1.92), 0.08, SALT_IRON)


def _salt_arch(s: float, z: float, half: float, steps: int = 12) -> list[tuple[float, float]]:
    """The semicircle (s, z) of an arch `half` metres wide either side of `s`, springing at `z`."""
    return [
        (s + half * math.cos(t), z + half * math.sin(t)) for t in np.linspace(0, math.pi, steps)
    ]


def _salt_portal(p: Painter, rng: random.Random) -> None:
    """The way down to the chapel, framed like a church portal in salt-white stone on the front
    of the hall: three stepped orders of round arches on slender columns round a door under a
    tympanum carved with the miners' crossed hammers, the stair inside falling away into the
    lamplight, an entablature and a pediment, and a small stone cross on its peak."""
    u0, u1, v0, v1 = SALT_PORTAL
    top = SALT_PORTAL_TOP
    _sg_box(p, u0 - 0.2, u1 + 0.2, v0 - 0.2, v1, 0.0, 0.35, SALT_FIELDSTONE, edge=0.75)
    _sg_box(p, u0, u1, v0, v1, 0.35, top, SALT_WHITE, edge=0.8)
    front = Face(F, u0, v0, True)
    side = Face(F, u1, v0, False)
    width = u1 - u0
    _salt_ashlar(p, side, 0.0, v1 - v0, 0.35, top, rng)
    _salt_ashlar(p, front, 0.0, width, 0.35, top, rng)
    c = width / 2
    spring = 3.4
    orders = ((2.7, 1.04), (2.2, 0.86), (1.75, 0.74))
    for half, k in orders:
        outline = [(c - half, 0.35), (c + half, 0.35), *reversed(_salt_arch(c, spring, half, 16))]
        p.polygon([front.at(s, z, 0.02) for s, z in outline], front.tone(SALT_WHITE, k))
    for inner, outer in ((2.2, 2.7), (1.75, 2.2)):
        for t in np.linspace(0, math.pi, 13):
            a = (c + inner * math.cos(t), spring + inner * math.sin(t))
            b = (c + outer * math.cos(t), spring + outer * math.sin(t))
            _rod(p, front, a, b, 0.04, SALT_JOINT, 0.03)
    tymp = _salt_arch(c, spring, 1.35, 16)
    p.polygon([front.at(s, z, 0.03) for s, z in tymp], front.tone(SALT_WHITE, 0.95))
    _rod(p, front, (c - 1.4, spring), (c + 1.4, spring), 0.24, shade(SALT_WHITE, 1.04), 0.04)
    for sign in (-1, 1):
        _rod(
            p,
            front,
            (c + sign * 0.62, spring + 0.25),
            (c - sign * 0.42, spring + 1.1),
            0.1,
            (126, 108, 88),
            0.05,
        )
        hx, hz = c - sign * 0.47, spring + 1.07
        _rod(
            p,
            front,
            (hx - 0.2, hz - 0.16 * sign),
            (hx + 0.2, hz + 0.16 * sign),
            0.18,
            (90, 86, 84),
            0.05,
        )
    door = [
        (c - 1.35, 0.35),
        (c + 1.35, 0.35),
        (c + 1.35, spring - 0.14),
        (c - 1.35, spring - 0.14),
    ]
    p.polygon([front.at(s, z, 0.03) for s, z in door], SALT_DARK)
    for k, z in enumerate((0.38, 0.6, 0.8, 0.98, 1.14, 1.28)):
        tone = shade((170, 146, 112), 1.0 - k * 0.15)
        w = 1.3 - k * 0.06
        _rod(p, front, (c - w, z), (c + w, z), 0.08, tone, 0.03)
    gx, gy = front.at(c + 0.2, 2.2, 0.03)
    _sf_haze(p, gx, gy, 0.6 * M, 0.55 * M, (150, 104, 50), 0.6)
    p.blob(gx - 0.2 * M, gy - 0.22 * M, gx + 0.2 * M, gy + 0.22 * M, SALT_GLOW)
    for sign in (-1, 1):
        for half in (1.98, 2.45):
            s = c + sign * half
            _rod(p, front, (s, 0.4), (s, spring - 0.25), 0.18, shade(SALT_WHITE, 1.06), 0.14)
            _rod(p, front, (s, 0.4), (s, 0.75), 0.28, shade(SALT_WHITE, 0.92), 0.15)
            _rod(p, front, (s, spring - 0.3), (s, spring), 0.3, shade(SALT_WHITE, 0.98), 0.16)
    for sign in (-1, 1):
        s = c + sign * (c - 0.3)
        _rod(p, front, (s, 0.35), (s, top - 0.4), 0.42, shade(SALT_WHITE, 1.04), 0.1)
    _ledge(p, front, -0.15, width + 0.15, top - 0.45, 0.2, 0.25, shade(SALT_WHITE, 0.96))
    _ledge(p, front, -0.25, width + 0.25, top, 0.35, 0.3, shade(SALT_WHITE, 1.0))
    peak = top + 2.3
    ped = [front.at(-0.25, top, 0.35), front.at(width + 0.25, top, 0.35), front.at(c, peak, 0.35)]
    p.polygon(ped, front.tone(SALT_WHITE, 0.98))
    inner = [
        front.at(0.5, top + 0.22, 0.36),
        front.at(width - 0.5, top + 0.22, 0.36),
        front.at(c, peak - 0.45, 0.36),
    ]
    p.polygon(inner, front.tone(SALT_WHITE, 0.9))
    _bar(
        p,
        front.at(-0.45, top - 0.05, 0.4),
        front.at(c, peak + 0.18, 0.4),
        0.3 * M,
        shade(SALT_WHITE, 1.06),
    )
    _bar(
        p,
        front.at(c, peak + 0.18, 0.4),
        front.at(width + 0.45, top - 0.05, 0.4),
        0.3 * M,
        shade(SALT_WHITE, 0.96),
    )
    _sf_courses(
        p,
        [
            (u1 + 0.45, v0 - 0.35, top),
            (u1 + 0.45, v1 + 0.6, top),
            (u0 + c, v1 + 0.6, peak),
            (u0 + c, v0 - 0.35, peak),
        ],
        SALT_SLATE,
        0.3,
        rng,
        piece=0.42,
    )
    cu, cv = u0 + c, v0 - 0.2
    _sf_rod(
        p,
        (cu + 0.1, cv + 0.03, peak),
        (cu + 0.1, cv + 0.03, peak + 2.2),
        0.3,
        shade(SALT_WHITE, 0.62),
    )
    _sf_rod(
        p,
        (cu - 0.62, cv + 0.03, peak + 1.47),
        (cu + 0.72, cv + 0.03, peak + 1.47),
        0.28,
        shade(SALT_WHITE, 0.62),
    )
    _sf_rod(p, (cu, cv, peak), (cu, cv, peak + 2.2), 0.3, SALT_WHITE)
    _sf_rod(p, (cu - 0.65, cv, peak + 1.5), (cu + 0.65, cv, peak + 1.5), 0.28, SALT_WHITE)
    for sign in (-1, 1):
        lu = u0 + c + sign * (c + 0.6)
        _sf_rod(p, (lu, v0 + 0.4, 3.6), (lu, v0 - 0.3, 3.6), 0.07, SALT_IRON)
        x, y = _sg_at(lu, v0 - 0.3, 3.3)
        p.rect(x - 0.2 * M, y - 0.34 * M, x + 0.2 * M, y + 0.1 * M, SALT_GLOW)
    step = [
        (u0 + c - 2.2, v0 - 1.2),
        (u0 + c + 2.2, v0 - 1.2),
        (u0 + c + 2.2, v0),
        (u0 + c - 2.2, v0),
    ]
    _sg_solid(
        p,
        [(u, v, 0.0) for u, v in step],
        [(u, v, 0.18) for u, v in step],
        shade(SALT_WHITE, 0.94),
        edge=0.7,
    )


def _salt_block(
    p: Painter, u: float, v: float, z: float, along: bool, long: float = 1.15, r: float = 0.42
) -> None:
    """A great round block of grey rock salt as it was hewn and shipped, lying along u or along
    v, its lit end showing its grain."""
    a = (u - long / 2, v, z + r) if along else (u, v + long / 2, z + r)
    b = (u + long / 2, v, z + r) if along else (u, v - long / 2, z + r)
    _cylinder(p, F, a, b, r, SALT_ROCK, cap=shade(SALT_ROCK, 1.06), steps=12)
    x, y = _sg_at(*b)
    p.blob(x - 0.12 * M, y - 0.1 * M, x + 0.12 * M, y + 0.12 * M, SALT_ROCK_VEIN)


def _salt_cask(p: Painter, u: float, v: float, z: float = 0.0, lying: bool = False) -> None:
    """A cask of salt of pale oak bound with dark iron hoops, standing or lying along u."""
    if lying:
        r, long = 0.34, 0.9
        a, b = (u - long / 2, v, z + r), (u + long / 2, v, z + r)
        _cylinder(p, F, a, b, r, SALT_CASK, cap=shade(SALT_CASK, 0.92), steps=12)
        for t in (0.12, 0.88):
            q = _sf_lerp(a, b, t)
            _sf_rod(
                p, (q[0], q[1] - 0.04, q[2] - r), (q[0], q[1] - 0.04, q[2] + r), 0.07, SALT_HOOP
            )
        return
    profile = [(0.0, 0.3), (0.45, 0.36), (0.9, 0.3)]
    for (h0, r0), (h1, r1) in pairwise(profile):
        _cylinder(
            p,
            F,
            (u, v, z + h0),
            (u, v, z + h1),
            r0,
            SALT_CASK,
            r1=r1,
            cap=shade(SALT_CASK, 1.1),
            steps=12,
        )
    x, y = _sg_at(u, v, z + 0.9)
    p.ellipse(
        x - 0.3 * M * 1.41,
        y - 0.3 * M * 0.7,
        x + 0.3 * M * 1.41,
        y + 0.3 * M * 0.7,
        (232, 232, 224),
    )
    for h, rr in ((0.1, 0.32), (0.8, 0.32)):
        ring = [
            (u + rr * math.cos(t), v + rr * math.sin(t), z + h)
            for t in np.linspace(-math.pi * 0.75, math.pi * 0.25, 7)
        ]
        for q0, q1 in pairwise(ring):
            _sf_rod(p, q0, q1, 0.06, SALT_HOOP)


def _salt_spill(p: Painter, rng: random.Random) -> None:
    """Crumbs of rock salt spilled over the yard where the blocks and casks are handled and along
    the track, and the ruts the carts have worn into the road."""
    for _ in range(90):
        u, v = rng.uniform(19.0, 33.0), rng.uniform(11.0, 24.0)
        x, y = _sg_at(u, v)
        s = rng.uniform(0.06, 0.13)
        _sf_dot(p, x, y, s, shade(SALT_ROCK, rng.uniform(0.9, 1.1)))
    for v in (6.6, 8.2):
        _sf_rod(p, (21.0, v, 0.01), (47.0, v, 0.01), 0.16, (96, 92, 86))


def _salt_stock(p: Painter, rng: random.Random) -> None:
    """The salt waiting in the yard by the end of the track: a long stack of great round blocks
    of grey rock salt as they were hewn below, square blocks standing on end, rows of casks
    filled with salt and others lying in a stack."""
    for row, (count, z) in enumerate(((6, 0.0), (5, 0.78), (4, 1.56), (3, 2.34), (2, 3.12))):
        for k in range(count):
            v = 15.6 + (k - (count - 1) / 2) * 0.84
            for u in (24.2, 25.45):
                _salt_block(p, u + row * 0.02, v, z, True, 1.2, 0.41)
    for u, v in (
        (27.6, 18.2),
        (28.5, 17.1),
        (27.5, 15.9),
        (28.6, 14.8),
        (27.6, 13.7),
        (28.7, 12.6),
    ):
        _sg_box(
            p,
            u - 0.42,
            u + 0.42,
            v - 0.42,
            v + 0.42,
            0.0,
            1.3,
            SALT_ROCK,
            shade(SALT_ROCK, 1.08),
            edge=0.8,
        )
    for k in range(7):
        for j in range(3):
            _salt_cask(p, 30.2 + k * 0.76, 13.4 - j * 0.78)
    for row, (count, z) in enumerate(((5, 0.0), (4, 0.62), (3, 1.24), (2, 1.86))):
        for k in range(count):
            _salt_cask(p, 31.8 + row * 0.02, 17.8 + (k - (count - 1) / 2) * 0.72, z, lying=True)


def _salt_tub(p: Painter, u: float, v: float, full: bool, rng: random.Random) -> None:
    """A mine tub on the track: a box of planks with iron corners on four small wheels, heaped
    with grey lumps of rock salt."""
    _sg_box(
        p,
        u - 0.5,
        u + 0.5,
        v - 0.75,
        v + 0.75,
        0.25,
        1.15,
        shade(SALT_TIMBER, 1.1),
        shade(SALT_TIMBER, 0.6),
        edge=0.65,
    )
    for du in (-0.5, 0.5):
        for dv in (-0.75, 0.75):
            _sf_rod(p, (u + du, v + dv, 0.25), (u + du, v + dv, 1.15), 0.07, SALT_IRON)
    for dv in (-0.45, 0.45):
        x, y = _sg_at(u + 0.52, v + dv, 0.18)
        p.ellipse(x - 0.17 * M, y - 0.17 * M, x + 0.17 * M, y + 0.17 * M, SALT_IRON)
    if full:
        for _ in range(7):
            du, dv = rng.uniform(-0.35, 0.35), rng.uniform(-0.6, 0.6)
            x, y = _sg_at(u + du, v + dv, 1.15 + rng.uniform(0.0, 0.25))
            s = rng.uniform(0.16, 0.26) * M
            p.blob(x - s, y - s, x + s, y + s * 0.8, shade(SALT_ROCK, rng.uniform(0.82, 1.04)))


def _salt_shed(p: Painter, rng: random.Random) -> None:
    """The salt store: an open-fronted shed of tarred boards under a shingled pent roof on posts,
    its dark inside stacked with casks."""
    u0, u1, v0, v1 = SALT_SHED
    low, high = 3.8, 5.2
    _sg_face(p, [(u0, v1, 0.0), (u1, v1, 0.0), (u1, v1, high), (u0, v1, high)], (44, 36, 32))
    _sg_face(p, [(u0, v0, 0.0), (u0, v1, 0.0), (u0, v1, high), (u0, v0, low)], (44, 36, 32))
    for k in range(8):
        _salt_cask(p, u0 + 1.0 + k * 1.15, v1 - 0.6)
        if k % 2 == 0:
            _salt_cask(p, u0 + 1.0 + k * 1.15, v1 - 0.6, 0.92)
    for k in range(5):
        _salt_cask(p, u0 + 1.6 + k * 1.6, v1 - 1.8)
    side = Face(F, u1, v0, False)
    _sg_face(p, [(u1, v0, 0.0), (u1, v1, 0.0), (u1, v1, high), (u1, v0, low)], SALT_TIMBER)
    s = 0.0
    while s < v1 - v0 - 0.1:
        z_top = low + (high - low) * (s + 0.18) / (v1 - v0)
        _pane(p, side, s, s + 0.36, 0.0, z_top, shade(SALT_TIMBER, rng.uniform(0.88, 1.08)))
        _rod(p, side, (s + 0.36, 0.0), (s + 0.36, z_top), 0.07, SALT_BATTEN)
        s += 0.36
    for u in np.linspace(u0 + 0.15, u1 - 0.15, 5):
        _sf_rod(p, (u, v0 + 0.15, 0.0), (u, v0 + 0.15, low), 0.24, SALT_BEAM)
    _sf_rod(p, (u0, v0 + 0.15, low - 0.1), (u1, v0 + 0.15, low - 0.1), 0.24, SALT_BEAM)
    roof = [
        (u0 - 0.4, v0 - 0.7, low - 0.15),
        (u1 + 0.4, v0 - 0.7, low - 0.15),
        (u1 + 0.4, v1 + 0.3, high + 0.15),
        (u0 - 0.4, v1 + 0.3, high + 0.15),
    ]
    _sf_courses(p, roof, SALT_SHINGLE, 0.36, rng, piece=0.32)


def _salt_cart(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A long cart loaded with casks of salt, a grey horse in its shafts, drawn as big as its
    horse like every beast's cart."""
    k = BEAST / M
    at = _sf_along(u, v, 0.0)

    def q(a: float, s: float, h: float) -> P3:
        return at(a * k, s * k, h * k)

    body = (112, 92, 70)
    for a in (-1.0, 0.6):
        _sf_wheel(p, lambda a_, s_, h_: q(a_, s_, h_), a, 0.62, 0.45, (96, 74, 54))
    _sg_solid(
        p,
        [q(-1.6, -0.6, 0.62), q(1.0, -0.6, 0.62), q(1.0, 0.6, 0.62), q(-1.6, 0.6, 0.62)],
        [q(-1.6, -0.6, 0.78), q(1.0, -0.6, 0.78), q(1.0, 0.6, 0.78), q(-1.6, 0.6, 0.78)],
        body,
        shade(body, 1.15),
        edge=0.7,
    )
    for a in (-1.2, -0.6, 0.0, 0.6):
        for s in (-0.28, 0.28):
            pu, pv, pz = q(a, s, 0.78)
            _salt_cask(p, pu, pv, pz, lying=False)
    _sf_rod(p, q(-1.6, 0.62, 0.95), q(1.0, 0.62, 0.95), 0.12 * k, shade(body, 0.8))
    for s in (-0.4, 0.4):
        _sf_rod(p, q(1.0, s, 0.7), q(2.3, s, 0.95), 0.07 * k, SALT_BEAM)
    for a in (-1.0, 0.6):
        _sf_wheel(p, lambda a_, s_, h_: q(a_, s_, h_), a, -0.62, 0.45, (96, 74, 54))
    _sf_horse(p, _sf_along(*q(2.9, 0.0, 0.0)[:2], 0.0), SALT_GREY_HORSE, (120, 116, 110), k)


def _salt_spruce(p: Painter, u: float, v: float, high: float, rng: random.Random) -> None:
    """A spruce `high` metres tall, as on the wooded hills over a salt town: a dark spire of
    drooping tiers lit on their left."""
    x, y = _sg_at(u, v)
    dark, mid, light = (30, 54, 40), (44, 76, 54), (66, 100, 70)
    _bar(p, (x, y), (x, y - high * 0.2 * M), 0.25 * M, (80, 58, 40))
    tiers = 7
    for k in range(tiers):
        f = k / tiers
        base = y - (0.12 + f * 0.78) * high * M
        wide = (1 - f) * high * 0.24 * M + 0.2 * M
        tip = base - high * 0.2 * M
        p.polygon([(x - wide, base), (x + wide, base), (x, tip)], dark)
        p.polygon([(x - wide, base), (x - wide * 0.1, base + 0.15 * M), (x, tip)], mid)
        p.polygon(
            [
                (x - wide * 0.7, base - 0.1 * M),
                (x - wide * 0.35, base),
                (x - wide * 0.05, tip + 0.3 * M),
            ],
            light,
        )


def _salt_stable(p: Painter, rng: random.Random) -> None:
    """The stable of the gin horses: a low barn of tarred boards under a shingled roof, half
    doors with a grey horse looking out over one, a loft door in its gable and a water trough."""
    u0, u1, v0, v1 = SALT_STABLE
    wall, ridge = 3.4, 6.6
    _sg_box(p, u0, u1, v0, v1, 0.0, 0.5, SALT_FIELDSTONE, edge=0.75)
    _sg_box(p, u0 + 0.05, u1 - 0.05, v0 + 0.05, v1 - 0.05, 0.5, wall, SALT_TIMBER, edge=0.7)
    lit = Face(F, u0 + 0.05, v0 + 0.05, True)
    side = Face(F, u1 - 0.05, v0 + 0.05, False)
    _salt_boards(p, lit, 0.0, u1 - u0 - 0.1, 0.5, wall, rng)
    _salt_boards(p, side, 0.0, v1 - v0 - 0.1, 0.5, wall, rng)
    for s0 in (1.2, 4.4):
        _pane(p, lit, s0 - 0.15, s0 + 1.35, 0.5, 2.6, SALT_BEAM)
        _pane(p, lit, s0, s0 + 1.2, 0.5, 2.45, (40, 32, 28))
        _pane(p, lit, s0, s0 + 1.2, 0.5, 1.5, shade(SALT_TIMBER, 1.08))
        _rod(p, lit, (s0, 0.5), (s0 + 1.2, 1.5), 0.08, SALT_BATTEN)
    x, y = lit.at(2.0, 1.9, 0.1)
    head = (196, 192, 184)
    p.polygon(
        [
            (x - 0.3 * M, y + 0.2 * M),
            (x + 0.1 * M, y - 0.5 * M),
            (x + 0.45 * M, y - 0.4 * M),
            (x + 0.15 * M, y + 0.3 * M),
        ],
        head,
    )
    p.polygon(
        [
            (x - 0.3 * M, y + 0.2 * M),
            (x - 0.55 * M, y + 0.5 * M),
            (x - 0.35 * M, y + 0.65 * M),
            (x - 0.1 * M, y + 0.3 * M),
        ],
        shade(head, 0.92),
    )
    _sf_dot(p, x - 0.05 * M, y - 0.15 * M, 0.07, (30, 26, 24))
    _salt_window(p, lit, 6.6, 1.6, 0.6, 0.6)
    over = 0.5
    mid = (v0 + v1) / 2
    gable = [(u1, v0, wall), (u1, v1, wall), (u1, mid, ridge - 0.2)]
    p.polygon([_sg_at(*q) for q in gable], shade(SALT_TIMBER, 0.78))
    gside = Face(F, u1, v0, False)
    _pane(p, gside, mid - v0 - 0.5, mid - v0 + 0.5, wall + 0.3, wall + 1.6, (40, 32, 28))
    _sf_courses(
        p,
        [
            (u0 - over, v0 - over, wall - 0.2),
            (u1 + over, v0 - over, wall - 0.2),
            (u1 + over, mid, ridge),
            (u0 - over, mid, ridge),
        ],
        SALT_SHINGLE,
        0.36,
        rng,
        piece=0.32,
    )
    _sf_rod(p, (u1 + over, v0 - over, wall - 0.2), (u1 + over, mid, ridge), 0.26, SALT_BEAM)
    _sf_rod(p, (u1 + over, mid, ridge), (u1 + over, v1 + over, wall - 0.2), 0.26, SALT_BEAM)
    _sf_rod(
        p,
        (u0 - over, mid, ridge + 0.06),
        (u1 + over, mid, ridge + 0.06),
        0.24,
        shade(SALT_SHINGLE, 0.8),
    )
    _sg_box(
        p, u0 + 3.6, u0 + 5.6, v0 - 1.6, v0 - 1.0, 0.0, 0.6, (110, 92, 72), (70, 96, 110), edge=0.7
    )


def _salt_lodge(p: Painter, rng: random.Random) -> None:
    """The gatekeeper's lodge where the road comes in: a little boarded hut under a shingled roof
    with a window on the road and a lamp on a post."""
    u0, u1, v0, v1 = 41.6, 44.6, 11.4, 14.0
    wall, ridge = 2.8, 4.6
    _sg_box(p, u0, u1, v0, v1, 0.0, 0.35, SALT_FIELDSTONE, edge=0.75)
    _sg_box(p, u0 + 0.05, u1 - 0.05, v0 + 0.05, v1 - 0.05, 0.35, wall, SALT_TIMBER, edge=0.7)
    lit = Face(F, u0 + 0.05, v0 + 0.05, True)
    side = Face(F, u1 - 0.05, v0 + 0.05, False)
    _salt_boards(p, lit, 0.0, u1 - u0 - 0.1, 0.35, wall, rng)
    _salt_boards(p, side, 0.0, v1 - v0 - 0.1, 0.35, wall, rng)
    _salt_window(p, lit, 1.4, 1.3, 0.8, 0.8, True)
    _pane(p, side, 0.7, 1.6, 0.35, 2.2, (96, 70, 52))
    mid = (u0 + u1) / 2
    for sign in (-1, 1):
        edge = u0 - 0.35 if sign < 0 else u1 + 0.35
        _sf_courses(
            p,
            [
                (edge, v0 - 0.35, wall - 0.1),
                (edge, v1 + 0.35, wall - 0.1),
                (mid, v1 + 0.35, ridge),
                (mid, v0 - 0.35, ridge),
            ],
            SALT_SHINGLE,
            0.32,
            rng,
            piece=0.3,
        )
    gable = [(u0, v0, wall), (u1, v0, wall), (mid, v0, ridge - 0.15)]
    p.polygon([_sg_at(*q) for q in gable], shade(SALT_TIMBER, 1.0))
    _sf_rod(p, (u0 - 0.35, v0 - 0.35, wall - 0.1), (mid, v0 - 0.35, ridge), 0.22, SALT_BEAM)
    _sf_rod(p, (mid, v0 - 0.35, ridge), (u1 + 0.35, v0 - 0.35, wall - 0.1), 0.22, SALT_BEAM)
    _sf_rod(p, (u0 - 0.8, v0 - 0.6, 0.0), (u0 - 0.8, v0 - 0.6, 3.4), 0.12, SALT_IRON)
    x, y = _sg_at(u0 - 0.8, v0 - 0.6, 3.4)
    p.rect(x - 0.22 * M, y - 0.5 * M, x + 0.22 * M, y, SALT_GLOW)


def _salt_booth(p: Painter, rng: random.Random) -> None:
    """A stall by the queue where pilgrims buy candles, holy pictures and little figures carved
    in rock salt: a counter of boards under a canvas awning on poles, its wares set out on top,
    and the woman who keeps it."""
    u0, u1, v0, v1 = 3.4, 6.6, 10.2, 12.2
    _sg_box(p, u0, u1, v0, v1, 0.0, 1.0, (150, 112, 76), (172, 136, 96), edge=0.7)
    for k in range(9):
        u = u0 + 0.3 + k * 0.33
        x, y = _sg_at(u, v0 + 0.5 + (k % 2) * 0.5, 1.0)
        tone = ((244, 240, 226), (236, 236, 228), (226, 196, 90), (180, 60, 60))[k % 4]
        p.rect(x - 0.08 * M, y - 0.4 * M, x + 0.08 * M, y, tone)
    for u in (u0, u1):
        _sf_rod(p, (u, v0 - 0.4, 0.0), (u, v0 - 0.4, 2.4), 0.09, (110, 84, 60))
        _sf_rod(p, (u, v1, 0.0), (u, v1, 2.8), 0.09, (110, 84, 60))
    canvas = (226, 214, 186)
    _sg_face(
        p,
        [
            (u0 - 0.2, v0 - 0.6, 2.3),
            (u1 + 0.2, v0 - 0.6, 2.3),
            (u1 + 0.2, v1 + 0.1, 2.8),
            (u0 - 0.2, v1 + 0.1, 2.8),
        ],
        canvas,
    )
    for k in range(7):
        u = u0 - 0.2 + k * (u1 - u0 + 0.4) / 6
        _sf_rod(p, (u, v0 - 0.6, 2.3), (u, v0 - 0.6, 2.05), 0.16, shade(canvas, 0.86))
    _sf_figure(
        p, 5.0, 12.8, (70, 52, 46), skirt=(40, 40, 60), hat="scarf", hat_colour=(150, 46, 46)
    )


def _salt_props(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A stack of pit props for the galleries: peeled logs lying along u in a pyramid, their cut
    ends pale."""
    for row, count in enumerate((6, 5, 4, 3)):
        for k in range(count):
            vv = v + (k - (count - 1) / 2) * 0.5 + rng.uniform(-0.03, 0.03)
            z = 0.22 + row * 0.42
            long = 4.2 + rng.uniform(-0.3, 0.3)
            a = (u - long / 2 + rng.uniform(-0.2, 0.2), vv, z)
            b = (u + long / 2 + rng.uniform(-0.2, 0.2), vv, z)
            _cylinder(
                p,
                F,
                a,
                b,
                0.22,
                shade((170, 132, 90), rng.uniform(0.88, 1.08)),
                cap=(214, 186, 140),
                steps=8,
            )


def _salt_rick(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A hayrick for the gin horses: a round stack of hay under a thatched cone."""
    hay = (196, 168, 96)
    _cylinder(p, F, (u, v, 0.0), (u, v, 2.6), 2.0, hay, r1=2.2, steps=18)
    _cylinder(p, F, (u, v, 2.6), (u, v, 4.6), 2.25, shade(hay, 0.9), r1=0.2, steps=18)
    for _ in range(10):
        t = rng.uniform(-2.4, 0.8)
        z = rng.uniform(0.3, 2.4)
        x, y = _sg_at(u + 2.05 * math.cos(t), v + 2.05 * math.sin(t), z)
        _bar(p, (x, y), (x + rng.uniform(-0.3, 0.3) * M, y + 0.5 * M), 0.06 * M, shade(hay, 1.12))
    _sf_rod(p, (u, v, 4.4), (u, v, 5.2), 0.1, (110, 84, 60))


def _salt_coach(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """The coach that brought visitors from town waiting by the road: a dark green body on four
    yellow wheels, its coachman on the box and a pair of bays in its pole, drawn as big as its
    horses like every beast's carriage."""
    k = BEAST / M
    at = _sf_along(u, v, 0.0)

    def q(a: float, s: float, h: float) -> P3:
        return at(a * k, s * k, h * k)

    def lq(a_: float, s_: float, h_: float) -> P3:
        return q(a_, s_, h_)

    body, wheel = (46, 74, 58), (196, 150, 64)
    for a, r in ((-1.0, 0.52), (0.75, 0.4)):
        _sf_wheel(p, lq, a, 0.7, r, wheel, 12)
    _sg_solid(
        p,
        [q(-1.55, -0.62, 0.62), q(0.55, -0.62, 0.62), q(0.55, 0.62, 0.62), q(-1.55, 0.62, 0.62)],
        [q(-1.55, -0.62, 1.7), q(0.55, -0.62, 1.7), q(0.55, 0.62, 1.7), q(-1.55, 0.62, 1.7)],
        body,
        shade(body, 0.7),
        edge=0.6,
    )
    _sg_face(
        p,
        [q(-1.3, -0.63, 1.05), q(-0.1, -0.63, 1.05), q(-0.1, -0.63, 1.55), q(-1.3, -0.63, 1.55)],
        (40, 50, 60),
    )
    _sg_face(
        p,
        [q(-1.35, -0.64, 0.66), q(-1.35, -0.64, 1.6), q(-1.3, -0.64, 1.6), q(-1.3, -0.64, 0.66)],
        (200, 160, 70),
    )
    _sg_solid(
        p,
        [q(-1.6, -0.66, 1.7), q(0.6, -0.66, 1.7), q(0.6, 0.66, 1.7), q(-1.6, 0.66, 1.7)],
        [q(-1.5, -0.56, 1.82), q(0.5, -0.56, 1.82), q(0.5, 0.56, 1.82), q(-1.5, 0.56, 1.82)],
        (40, 40, 44),
        edge=0.7,
    )
    _sg_solid(
        p,
        [q(0.55, -0.55, 0.9), q(1.05, -0.55, 0.9), q(1.05, 0.55, 0.9), q(0.55, 0.55, 0.9)],
        [q(0.55, -0.55, 1.25), q(1.05, -0.55, 1.25), q(1.05, 0.55, 1.25), q(0.55, 0.55, 1.25)],
        shade(body, 0.85),
        edge=0.7,
    )
    cu, cv, cz = q(0.8, 0.0, 1.25)
    _sf_figure(p, cu, cv, (60, 40, 36), legs=(60, 40, 36), hat="top", hat_colour=(30, 30, 30), z=cz)
    _sf_rod(p, q(1.0, 0.0, 0.8), q(2.4, 0.0, 0.95), 0.08 * k, (40, 34, 30))
    for a, r in ((-1.0, 0.52), (0.75, 0.4)):
        _sf_wheel(p, lq, a, -0.7, r, wheel, 12)
    for s_ in (0.45, -0.45):
        hu, hv, _ = q(3.0, s_, 0.0)
        _sf_horse(
            p, _sf_along(hu, hv, 0.0), (118, 70, 44) if s_ > 0 else (98, 58, 38), (40, 30, 26), k
        )


def _salt_banner(p: Painter, u: float, v: float) -> None:
    """The pilgrims' banner carried at the head of their band: a crimson cloth with a cream
    middle and a gilt fringe hung from a crossbar on a tall pole."""
    top = 3.6
    _sf_rod(p, (u, v, 0.9), (u, v, top + 0.4), 0.08, (110, 84, 56))
    _sf_rod(p, (u - 0.6, v, top), (u + 0.6, v, top), 0.06, (110, 84, 56))
    cloth = [
        (u - 0.55, v, top),
        (u + 0.55, v, top),
        (u + 0.55, v, top - 1.1),
        (u, v, top - 1.35),
        (u - 0.55, v, top - 1.1),
    ]
    p.polygon([_sg_at(*q) for q in cloth], (168, 36, 44))
    middle = [
        (u - 0.3, v, top - 0.2),
        (u + 0.3, v, top - 0.2),
        (u + 0.3, v, top - 0.9),
        (u - 0.3, v, top - 0.9),
    ]
    p.polygon([_sg_at(*q) for q in middle], (236, 226, 196))
    for a, b in pairwise(cloth[2:] + cloth[:1]):
        _sf_rod(p, a, b, 0.07, (220, 180, 80))
    x, y = _sg_at(u, v, top + 0.45)
    _sf_dot(p, x, y, 0.12, (220, 180, 80))


def _salt_people(p: Painter, rng: random.Random) -> None:
    """Visitors and pilgrims queueing from the road to the portal: pilgrims in white coats and
    bright headscarves with their staffs, ladies in crinolines and gentlemen in top hats, and a
    miner with his lamp at the door to lead them down."""
    queue = [
        (11.3, 15.6),
        (12.2, 15.0),
        (11.0, 14.4),
        (12.0, 13.7),
        (11.2, 12.9),
        (12.3, 12.3),
        (11.7, 11.4),
        (13.0, 10.6),
        (14.4, 10.0),
        (15.8, 9.4),
        (17.2, 8.9),
        (18.6, 8.6),
        (20.0, 8.3),
        (21.5, 8.0),
        (23.0, 7.7),
        (24.6, 7.4),
        (26.2, 7.2),
        (27.8, 6.8),
    ]
    looks = [
        {
            "coat": (236, 230, 214),
            "skirt": (186, 54, 48),
            "hat": "scarf",
            "hat_colour": (222, 172, 52),
            "staff": True,
        },
        {
            "coat": (226, 220, 204),
            "legs": (70, 60, 52),
            "hat": "",
            "hat_colour": (64, 48, 36),
            "staff": True,
        },
        {
            "coat": (70, 52, 74),
            "skirt": (98, 70, 112),
            "wide": 0.6,
            "hat": "bonnet",
            "hat_colour": (232, 224, 206),
        },
        {"coat": (40, 40, 46), "legs": (70, 70, 76), "hat": "top"},
        {
            "coat": (236, 230, 214),
            "skirt": (60, 110, 70),
            "hat": "scarf",
            "hat_colour": (196, 52, 60),
        },
        {
            "coat": (110, 84, 60),
            "legs": (80, 70, 60),
            "hat": "cap",
            "hat_colour": (60, 50, 44),
            "staff": True,
        },
        {
            "coat": (150, 60, 56),
            "skirt": (70, 80, 120),
            "wide": 0.6,
            "hat": "bonnet",
            "hat_colour": (240, 232, 214),
        },
        {"coat": (30, 34, 46), "legs": (120, 114, 100), "hat": "top"},
        {
            "coat": (236, 230, 214),
            "skirt": (40, 60, 120),
            "hat": "scarf",
            "hat_colour": (240, 236, 226),
        },
        {
            "coat": (226, 220, 204),
            "legs": (70, 60, 52),
            "hat": "",
            "hat_colour": (52, 40, 32),
            "staff": True,
        },
        {
            "coat": (236, 230, 214),
            "skirt": (190, 70, 50),
            "hat": "scarf",
            "hat_colour": (70, 120, 60),
            "child": True,
        },
        {
            "coat": (64, 84, 70),
            "skirt": (150, 120, 80),
            "wide": 0.6,
            "hat": "bonnet",
            "hat_colour": (220, 210, 190),
        },
        {"coat": (52, 44, 40), "legs": (60, 56, 54), "hat": "top"},
        {
            "coat": (236, 230, 214),
            "skirt": (170, 40, 50),
            "hat": "scarf",
            "hat_colour": (232, 196, 60),
            "staff": True,
        },
        {"coat": (110, 84, 60), "legs": (80, 70, 60), "hat": "cap", "hat_colour": (60, 50, 44)},
        {
            "coat": (236, 230, 214),
            "skirt": (52, 96, 140),
            "hat": "scarf",
            "hat_colour": (186, 54, 48),
        },
        {
            "coat": (226, 220, 204),
            "legs": (70, 60, 52),
            "hat": "",
            "hat_colour": (64, 48, 36),
            "staff": True,
        },
        {
            "coat": (120, 40, 48),
            "skirt": (60, 50, 70),
            "wide": 0.6,
            "hat": "bonnet",
            "hat_colour": (236, 228, 210),
        },
    ]
    for k, ((u, v), look) in enumerate(zip(queue, looks, strict=True)):
        _sf_figure(p, u + rng.uniform(-0.15, 0.15), v + rng.uniform(-0.15, 0.15), **look)
        if k == 8:
            _salt_banner(p, u - 0.35, v)
    _sf_figure(
        p,
        14.4,
        16.2,
        (34, 34, 40),
        legs=(34, 34, 40),
        hat="miner",
        hat_colour=(30, 30, 34),
        lamp=True,
    )
    for u, v, look in (
        (
            7.0,
            7.0,
            {
                "coat": (236, 230, 214),
                "skirt": (60, 90, 150),
                "hat": "scarf",
                "hat_colour": (220, 70, 60),
            },
        ),
        (
            7.8,
            6.2,
            {
                "coat": (226, 220, 204),
                "legs": (70, 60, 52),
                "hat": "",
                "hat_colour": (64, 48, 36),
                "staff": True,
            },
        ),
        (
            4.2,
            8.4,
            {
                "coat": (54, 60, 90),
                "skirt": (120, 100, 140),
                "wide": 0.6,
                "hat": "bonnet",
                "hat_colour": (238, 230, 214),
            },
        ),
    ):
        _sf_figure(p, u, v, **look)


def _salt_miners(p: Painter, rng: random.Random) -> None:
    """Miners in black with their lamps by the tubs on the track out of the shaft house."""
    _salt_tub(p, 19.9, 28.6, True, rng)
    _sf_figure(
        p,
        20.0,
        30.2,
        (36, 36, 42),
        legs=(36, 36, 42),
        hat="miner",
        hat_colour=(30, 30, 34),
        lamp=True,
    )
    _salt_tub(p, 22.6, 20.6, True, rng)
    _sf_figure(p, 23.4, 22.2, (36, 36, 42), legs=(36, 36, 42), hat="miner", hat_colour=(30, 30, 34))
    _sf_figure(p, 26.8, 18.6, (40, 40, 46), legs=(40, 40, 46), hat="miner", hat_colour=(30, 30, 34))
    _sf_figure(p, 29.6, 15.6, (40, 40, 46), legs=(40, 40, 46), hat="miner", hat_colour=(30, 30, 34))


def salt_cathedral() -> Sprite:
    """A salt mine's head become a place of pilgrimage: a tall shaft house of tarred boards under
    a steep hipped roof of shingles with a louvred lantern over the shaft, a horse gin turning
    its rope drum under a shingled roof, and a hall of salt-white stone run out from it whose
    front is framed like a church portal under a small cross, where visitors and pilgrims queue
    to go down to the chapel carved in the salt; rock salt in great blocks and casks in the
    yard, tubs on the track, a store of casks, the gin horses' stable, a pilgrims' stall, the
    gate lodge and a cart loading on the road."""
    rng = random.Random(1850)
    p = Painter(68, 96, (34, 64))
    _salt_ground(p)
    u0, u1, v0, v1 = SALT_HOUSE
    gu, gv = SALT_GIN
    wu0, wu1, wv0, wv1 = SALT_WING
    su0, su1, sv0, sv1 = SALT_SHED
    bu0, bu1, bv0, bv1 = SALT_STABLE
    solids = [
        _sg_cube(u0, u1, v0, v1, 0, SALT_WALL + 3),
        _sg_cube(wu0, wu1, wv0, wv1, 0, SALT_WING_WALL + 1),
        _sg_cube(gu - 3, gu + 3, gv - 3, gv + 3, 4, 7),
        _sg_cube(su0, su1, sv0, sv1, 0, 4.5),
        _sg_cube(bu0, bu1, bv0, bv1, 0, 4.5),
    ]
    _sg_shadows(p, _sf_outline(), solids)
    _salt_spill(p, rng)
    _salt_track(
        p, [(19.9, 31.0), (19.9, 25.0), (20.6, 22.6), (22.6, 20.4), (25.4, 19.4), (29.0, 19.2)]
    )
    for u, v, high in (
        (-1.5, 25.0, 12.0),
        (0.8, 29.5, 14.0),
        (-3.6, 20.5, 10.0),
        (3.0, 47.0, 11.0),
        (-0.5, 41.0, 13.0),
        (13.0, 48.5, 12.0),
        (20.0, 49.0, 13.0),
        (26.0, 49.5, 11.0),
        (-4.0, 16.5, 9.0),
    ):
        if _sf_inside(u, v, SF_HALF - 2.0):
            _salt_spruce(p, u, v, high, rng)
    _salt_shaft_house(p, rng)
    _salt_gin(p, rng)
    _salt_wing(p, rng)
    _salt_portal(p, rng)
    _salt_miners(p, rng)
    _salt_shed(p, rng)
    _salt_rick(p, 47.5, 34.0, rng)
    _salt_stable(p, rng)
    _salt_stock(p, rng)
    _salt_booth(p, rng)
    _salt_lodge(p, rng)
    _salt_cart(p, 35.5, 7.4, rng)
    _salt_people(p, rng)
    _salt_props(p, 40.0, 1.6, rng)
    _salt_coach(p, 23.0, 0.6, rng)
    return p.sprite()


# The world's fair -------------------------------------------------------------------------
FAIR_IRON: RGB = (236, 234, 226)
FAIR_GLASS: RGB = (182, 206, 218)
FAIR_INSIDE: RGB = (64, 80, 100)
FAIR_VAULT: RGB = (204, 222, 230)
FAIR_PLINTH: RGB = (186, 166, 136)
FAIR_BAND: RGB = (64, 96, 150)
FAIR_STUCCO: RGB = (236, 226, 204)
FAIR_DOME: RGB = (104, 156, 138)
FAIR_GILT: RGB = (226, 186, 84)
FAIR_WATER: RGB = (96, 150, 178)
FAIR_SPRAY: RGB = (230, 242, 248)
FAIR_BOX: RGB = (46, 88, 50)

# The exhibition palace: its nave, the tiers that step up it, the transept crossing it and the
# entrance before the transept's end.
FAIR_NAVE = (2.0, 42.0, 28.0, 41.0)
FAIR_NAVE_WALL = 7.0
FAIR_TIER = (3.6, 40.4, 30.6, 38.4)
FAIR_TIER_WALL = 12.4
FAIR_TRANSEPT = (17.0, 27.0, 22.0, 44.0)
FAIR_TRANSEPT_WALL = 16.6
FAIR_PORCH = (18.2, 25.8, 19.2, 22.0)
FAIR_BAY = 2.5
# The pavilions round the plaza.
FAIR_ARTS = (-2.4, 6.6, 18.2, 27.2)
FAIR_MOORISH = (41.6, 48.6, 16.0, 23.0)
FAIR_CHALET = (2.6, 9.0, 6.4, 12.8)

# Flags of nations that never were, each a few bands or fields of colour.
FAIR_FLAGS: tuple[tuple[str, tuple[RGB, ...]], ...] = (
    ("bands", ((40, 132, 140), (232, 140, 48))),
    ("halves", ((120, 60, 140), (236, 196, 70))),
    ("diagonal", ((96, 170, 220), (140, 40, 56))),
    ("bands", ((196, 120, 150), (230, 220, 190), (196, 120, 150))),
    ("quarters", ((232, 120, 40), (110, 70, 150))),
    ("disc", ((236, 200, 70), (40, 70, 140))),
    ("halves", ((176, 40, 60), (50, 140, 150))),
    ("bands", ((60, 60, 120), (220, 200, 160), (170, 70, 50))),
)


def _fair_flag(p: Painter, u: float, v: float, z: float, design: int, high: float = 3.2) -> None:
    """A small flag of a nation that never was flying on a white pole `high` metres tall from
    (u, v, z), its cloth streaming along u."""
    _sf_rod(p, (u, v, z), (u, v, z + high), 0.09, FAIR_IRON)
    x, y = _sg_at(u, v, z + high + 0.08)
    _sf_dot(p, x, y, 0.1, FAIR_GILT)
    kind, colours = FAIR_FLAGS[design % len(FAIR_FLAGS)]
    top, long, deep = z + high - 0.05, 1.5, 0.95

    def at(a: float, b: float) -> Point:
        return _sg_at(u + 0.05 + a * long, v, top - b * deep - 0.12 * a * a)

    def patch(corners: Sequence[tuple[float, float]], colour: RGB) -> None:
        p.polygon([at(a, b) for a, b in corners], colour)

    if kind == "bands":
        n = len(colours)
        for k, colour in enumerate(colours):
            patch([(0, k / n), (1, k / n), (1, (k + 1) / n), (0, (k + 1) / n)], colour)
    elif kind == "halves":
        patch([(0, 0), (0.5, 0), (0.5, 1), (0, 1)], colours[0])
        patch([(0.5, 0), (1, 0), (1, 1), (0.5, 1)], colours[1])
    elif kind == "diagonal":
        patch([(0, 0), (1, 0), (0, 1)], colours[0])
        patch([(1, 0), (1, 1), (0, 1)], colours[1])
    elif kind == "quarters":
        patch([(0, 0), (1, 0), (1, 1), (0, 1)], colours[0])
        patch([(0, 0), (0.5, 0), (0.5, 0.5), (0, 0.5)], colours[1])
        patch([(0.5, 0.5), (1, 0.5), (1, 1), (0.5, 1)], colours[1])
    else:
        patch([(0, 0), (1, 0), (1, 1), (0, 1)], colours[0])
        cx, cy = at(0.5, 0.5)
        r = 0.26 * M
        p.ellipse(cx - r, cy - r, cx + r, cy + r, colours[1])
    a, b = at(0, 1), at(1, 1)
    _bar(p, a, b, 0.04 * M, (60, 60, 60))


def _fair_glazing(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    rng: random.Random,
    bay: float = FAIR_BAY,
    row: float = 1.25,
) -> None:
    """A wall of glass on a slender white iron frame from `s0` to `s1` along a wall and `z0` to
    `z1` up it: the halls dim behind panes that catch the sky, three panes to a bay between iron
    columns, and the bars of the sashes."""
    _pane(p, face, s0, s1, z0, z1, FAIR_INSIDE)
    bays = max(1, round((s1 - s0) / bay))
    rows = max(1, round((z1 - z0) / row))
    for i in range(bays):
        a = s0 + (s1 - s0) * i / bays
        width = (s1 - s0) / bays
        for j in range(rows):
            c = z0 + (z1 - z0) * j / rows
            d = z0 + (z1 - z0) * (j + 1) / rows
            for k in range(3):
                sky = min(1.0, max(0.0, rng.uniform(0.15, 0.75) + 0.25 * (j / rows)))
                tone = (
                    round(FAIR_INSIDE[0] + (FAIR_GLASS[0] - FAIR_INSIDE[0]) * sky),
                    round(FAIR_INSIDE[1] + (FAIR_GLASS[1] - FAIR_INSIDE[1]) * sky),
                    round(FAIR_INSIDE[2] + (FAIR_GLASS[2] - FAIR_INSIDE[2]) * sky),
                )
                _pane(
                    p,
                    face,
                    a + width * k / 3 + 0.05,
                    a + width * (k + 1) / 3 - 0.05,
                    c + 0.05,
                    d - 0.05,
                    tone,
                )
            for k in (1, 2):
                _rod(p, face, (a + width * k / 3, c), (a + width * k / 3, d), 0.06, FAIR_IRON)
    for j in range(rows + 1):
        z = z0 + (z1 - z0) * j / rows
        _rod(p, face, (s0, z), (s1, z), 0.09, FAIR_IRON)
    for i in range(bays + 1):
        s = s0 + (s1 - s0) * i / bays
        _rod(p, face, (s, z0), (s, z1), 0.2, FAIR_IRON)


def _fair_frieze(p: Painter, face: Face, s0: float, s1: float, z: float, deep: float = 0.9) -> None:
    """A deep white frieze of iron along the top of a glass wall at `z`, with a blue band along
    it and a cornice over it."""
    _pane(p, face, s0, s1, z - deep, z, FAIR_IRON)
    _pane(p, face, s0, s1, z - deep * 0.62, z - deep * 0.4, FAIR_BAND)
    _ledge(p, face, s0, s1, z + 0.12, 0.22, 0.2, FAIR_IRON)


def _fair_furrows(
    p: Painter, u0: float, u1: float, v0: float, v1: float, z: float, along_u: bool
) -> None:
    """A flat roof of ridge-and-furrow glazing over u0..u1, v0..v1 at `z`: rows of little glass
    ridges, lit on one face and grey on the other."""
    _sg_face(p, [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)], (176, 190, 198))
    if along_u:
        n = max(1, int((v1 - v0) / 0.8))
        for k in range(n):
            v = v0 + (v1 - v0) * (k + 0.5) / n
            _sf_rod(p, (u0, v, z + 0.05), (u1, v, z + 0.05), 0.16, (222, 232, 238))
            _sf_rod(p, (u0, v + 0.22, z + 0.02), (u1, v + 0.22, z + 0.02), 0.08, (130, 146, 158))
    else:
        n = max(1, int((u1 - u0) / 0.8))
        for k in range(n):
            u = u0 + (u1 - u0) * (k + 0.5) / n
            _sf_rod(p, (u, v0, z + 0.05), (u, v1, z + 0.05), 0.16, (222, 232, 238))
            _sf_rod(p, (u + 0.22, v0, z + 0.02), (u + 0.22, v1, z + 0.02), 0.08, (130, 146, 158))
    for (a, b), (c, d) in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1))):
        _sf_rod(p, (a, b, z), (c, d, z), 0.22, FAIR_IRON)


def _fair_vault(
    p: Painter,
    along_u: bool,
    a0: float,
    a1: float,
    b0: float,
    b1: float,
    z0: float,
    ends: tuple[bool, bool],
    rng: random.Random,
    bay: float = FAIR_BAY,
) -> None:
    """A barrel vault of glass on white iron ribs running along u (or along v) from `a0` to
    `a1`, spanning `b0` to `b1` across from springing at `z0`: its glazing bars, a rib at every
    bay, a crest along its crown and, at the ends asked for, a lunette with its bars fanning out
    from the middle."""
    r = (b1 - b0) / 2
    mid = (b0 + b1) / 2
    steps = 16
    ts = np.linspace(0, math.pi, steps + 1)

    def at(a: float, t: float, out: float = 0.0) -> P3:
        b = mid - (r + out) * math.cos(t)
        z = z0 + (r + out) * math.sin(t)
        return (a, b, z) if along_u else (b, a, z)

    centre = at((a0 + a1) / 2, math.pi / 2, -r)
    shown = []
    for k in range(steps):
        quad = [at(a0, ts[k]), at(a1, ts[k]), at(a1, ts[k + 1]), at(a0, ts[k + 1])]
        n = _sg_facing(quad, centre)
        if n is None:
            continue
        shown.append(k)
        tone = _air_lit(FAIR_VAULT, n, 0.35)
        p.polygon([_sg_at(*q) for q in quad], tone, tone)
        if k % 2 == 0:
            _sf_rod(p, at(a0, ts[k]), at(a1, ts[k]), 0.06, shade(tone, 0.86))
    a = a0
    while a <= a1 + 0.01:
        for k in shown:
            _sf_rod(p, at(a, ts[k], 0.05), at(a, ts[k + 1], 0.05), 0.14, FAIR_IRON)
        a += bay
    _sf_rod(p, at(a0, math.pi / 2, 0.12), at(a1, math.pi / 2, 0.12), 0.2, FAIR_IRON)
    for end, show in ((a0, ends[0]), (a1, ends[1])):
        if not show:
            continue
        rim = [at(end, t) for t in ts]
        base = at(end, 0.0)
        hub = ((base[0] + rim[-1][0]) / 2, (base[1] + rim[-1][1]) / 2, z0)
        n = _sg_facing([rim[0], rim[steps // 2], rim[-1]], centre)
        if n is None:
            continue
        p.polygon([_sg_at(*q) for q in rim], _air_lit(FAIR_INSIDE, n))
        for t in np.linspace(0, math.pi, 13)[:-1]:
            t1 = t + math.pi / 12
            sky = rng.uniform(0.35, 0.8)
            fan = [hub, at(end, t, -r * 0.02), at(end, t1, -r * 0.02)]
            tone = _air_lit(FAIR_GLASS, n)
            dim = _air_lit(FAIR_INSIDE, n)
            p.polygon(
                [_sg_at(*q) for q in fan],
                tuple(round(dim[i] + (tone[i] - dim[i]) * sky) for i in range(3)),
            )
        for t in np.linspace(0, math.pi, 13):
            _sf_rod(p, hub, at(end, t), 0.08, FAIR_IRON)
        for frac in (0.35, 0.68):
            ring = [at(end, t, -r * (1 - frac)) for t in ts]
            for q0, q1 in pairwise(ring):
                _sf_rod(p, q0, q1, 0.1, FAIR_IRON)
        for q0, q1 in pairwise(rim):
            _sf_rod(p, q0, q1, 0.3, FAIR_IRON)


def _fair_block(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    z0: float,
    z1: float,
    rng: random.Random,
    frieze: bool = True,
) -> tuple[Face, Face]:
    """A block of the palace walled in glass on its lit and shaded sides from `z0` up to `z1`;
    its two walls."""
    _sg_box(p, u0, u1, v0, v1, z0, z1, FAIR_INSIDE, edge=None)
    lit, side = Face(F, u0, v0, True), Face(F, u1, v0, False)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        top = z1 - (0.9 if frieze else 0.0)
        _fair_glazing(p, face, 0.0, length, z0, top, rng)
        if frieze:
            _fair_frieze(p, face, 0.0, length, z1)
    return lit, side


def _fair_nave_part(
    p: Painter, u0: float, u1: float, left_end: bool, right_end: bool, rng: random.Random
) -> None:
    """One half of the nave beside the transept: its ground storey on a sandstone plinth, the
    galleried storey stepped back over it, both walled in glass, the ridge-and-furrow roofs of
    their aisles and the long glass vault over them, its lunette at the outer end."""
    _, _, v0, v1 = FAIR_NAVE
    t0, t1, tv0, tv1 = FAIR_TIER
    lo, hi = max(u0, FAIR_NAVE[0]), min(u1, FAIR_NAVE[1])
    _sg_box(
        p,
        lo - 0.2,
        hi + (0.2 if right_end else 0.0),
        v0 - 0.2,
        v1 + 0.2,
        0.0,
        0.8,
        FAIR_PLINTH,
        edge=0.75,
    )
    _fair_block(p, lo, hi, v0, v1, 0.8, FAIR_NAVE_WALL, rng)
    _fair_furrows(p, lo, hi, v0, tv0, FAIR_NAVE_WALL + 0.12, False)
    if right_end:
        _fair_furrows(p, t1, hi, tv0, v1, FAIR_NAVE_WALL + 0.12, True)
    tlo, thi = max(u0, t0), min(u1, t1)
    _fair_block(p, tlo, thi, tv0, tv1, FAIR_NAVE_WALL + 0.12, FAIR_TIER_WALL, rng)
    _fair_vault(p, True, tlo, thi, tv0, tv1, FAIR_TIER_WALL + 0.1, (False, right_end), rng)


def _fair_transept(p: Painter, rng: random.Random) -> None:
    """The great transept crossing the nave: glass walls rising in two storeys to a tall barrel
    vault of glass, its end over the entrance a great fan of glazing in a semicircle."""
    u0, u1, v0, v1 = FAIR_TRANSEPT
    _sg_box(p, u0 - 0.2, u1 + 0.2, v0 - 0.2, v1, 0.0, 0.8, FAIR_PLINTH, edge=0.75)
    lit, side = Face(F, u0, v0, True), Face(F, u1, v0, False)
    _sg_box(p, u0, u1, v0, v1, 0.8, FAIR_TRANSEPT_WALL, FAIR_INSIDE, edge=None)
    mid = FAIR_NAVE_WALL + 1.0
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        _fair_glazing(p, face, 0.0, length, 0.8, mid - 0.9, rng)
        _fair_frieze(p, face, 0.0, length, mid)
        _fair_glazing(p, face, 0.0, length, mid + 0.2, FAIR_TRANSEPT_WALL - 0.9, rng)
        _fair_frieze(p, face, 0.0, length, FAIR_TRANSEPT_WALL)
    _fair_vault(p, False, v0, v1, u0, u1, FAIR_TRANSEPT_WALL + 0.1, (True, False), rng)


def _fair_porch(p: Painter, rng: random.Random) -> None:
    """The grand entrance before the transept: a tall porch of white iron and glass on a broad
    flight of steps, its doorway a great arch filled with a fan of glass over the doors, an
    attic over it crowned with a gilt crest, and flags on its corners."""
    u0, u1, v0, v1 = FAIR_PORCH
    high = 9.6
    for k, (grow, z) in enumerate(((2.2, 0.3), (1.6, 0.6), (1.0, 0.9))):
        _sg_box(
            p,
            u0 - grow,
            u1 + grow,
            v0 - grow * 1.2,
            v1,
            z - 0.3,
            z,
            shade(FAIR_PLINTH, 1.06 - 0.03 * k),
            edge=0.7,
        )
    lit, _side = _fair_block(p, u0, u1, v0, v1, 0.9, high, rng)
    c = (u1 - u0) / 2
    spring = 5.4
    for grow, tone in ((2.4, FAIR_IRON), (2.0, shade(FAIR_IRON, 0.9))):
        arch = [(c - grow, 0.9), (c + grow, 0.9)] + [
            (c + grow * math.cos(t), spring + grow * math.sin(t))
            for t in np.linspace(0, math.pi, 17)
        ]
        p.polygon([lit.at(s, z, 0.05) for s, z in arch], lit.tone(tone))
    fan = [(c - 1.7, spring), (c + 1.7, spring)] + [
        (c + 1.7 * math.cos(t), spring + 1.7 * math.sin(t)) for t in np.linspace(0, math.pi, 17)
    ]
    p.polygon([lit.at(s, z, 0.06) for s, z in fan], lit.tone((150, 176, 190)))
    for t in np.linspace(0, math.pi, 9):
        _rod(
            p,
            lit,
            (c, spring),
            (c + 1.7 * math.cos(t), spring + 1.7 * math.sin(t)),
            0.06,
            FAIR_IRON,
            0.07,
        )
    _rod(p, lit, (c - 1.7, spring), (c + 1.7, spring), 0.14, FAIR_IRON, 0.07)
    _pane(p, lit, c - 1.7, c + 1.7, 0.9, spring - 0.08, (46, 40, 40), o=0.06)
    _pane(p, lit, c - 1.5, c - 0.05, 0.9, spring - 0.3, (130, 88, 56), o=0.07)
    _pane(p, lit, c + 0.05, c + 1.5, 0.9, spring - 0.3, (116, 78, 50), o=0.07)
    for s in (c - 0.75, c + 0.75):
        _pane(p, lit, s - 0.4, s + 0.4, 2.6, spring - 0.6, (90, 110, 130), o=0.08)
    _pane(p, lit, -0.05, u1 - u0 + 0.05, high - 1.6, high, FAIR_IRON, o=0.04)
    _pane(p, lit, 0.2, u1 - u0 - 0.2, high - 1.25, high - 0.95, FAIR_BAND, o=0.05)
    _ledge(p, lit, -0.3, u1 - u0 + 0.3, high + 0.2, 0.35, 0.35, FAIR_IRON)
    crest = [(c - 2.4, high + 0.2)] + [
        (c + 2.4 * math.cos(t), high + 0.2 + 1.5 * math.sin(t)) for t in np.linspace(math.pi, 0, 13)
    ]
    p.polygon([lit.at(s, z, 0.3) for s, z in crest], lit.tone(FAIR_IRON))
    p.polygon(
        [
            lit.at(s, z, 0.32)
            for s, z in [(c - 1.9, high + 0.35)]
            + [
                (c + 1.9 * math.cos(t), high + 0.35 + 1.1 * math.sin(t))
                for t in np.linspace(math.pi, 0, 13)
            ]
        ],
        lit.tone(FAIR_BAND),
    )
    x, y = lit.at(c, high + 0.9, 0.34)
    p.ellipse(x - 0.42 * M, y - 0.42 * M, x + 0.42 * M, y + 0.42 * M, FAIR_GILT)
    for t in np.linspace(0.3, math.pi - 0.3, 5):
        _bar(
            p,
            lit.at(c + 0.55 * math.cos(t), high + 0.9 + 0.55 * math.sin(t), 0.34),
            lit.at(c + 1.0 * math.cos(t), high + 0.9 + 1.0 * math.sin(t), 0.34),
            0.1 * M,
            FAIR_GILT,
        )
    _sg_face(
        p,
        [(u0, v0, high + 0.2), (u1, v0, high + 0.2), (u1, v1, high + 0.2), (u0, v1, high + 0.2)],
        (176, 190, 198),
    )
    for k, (u, v) in enumerate(((u0 + 0.25, v0 + 0.25), (u1 - 0.25, v0 + 0.25))):
        _fair_flag(p, u, v, high + 0.25, k + 2, 3.4)


def _fair_palace(p: Painter, rng: random.Random) -> None:
    """The exhibition palace of iron and glass, its flags along the crowns of its vaults."""
    split0, split1 = FAIR_TRANSEPT[0], FAIR_TRANSEPT[1]
    _fair_nave_part(p, FAIR_NAVE[0], split0, True, False, rng)
    for k, u in enumerate((5.0, 9.5, 14.0)):
        _fair_flag(p, u, (FAIR_TIER[2] + FAIR_TIER[3]) / 2, FAIR_TIER_WALL + 4.0, k)
    _fair_transept(p, rng)
    for k, v in enumerate((25.0, 31.0, 37.0, 43.0)):
        _fair_flag(p, (FAIR_TRANSEPT[0] + FAIR_TRANSEPT[1]) / 2, v, FAIR_TRANSEPT_WALL + 5.1, k + 3)
    _fair_nave_part(p, split1, FAIR_NAVE[1], False, True, rng)
    for k, u in enumerate((30.0, 34.5, 39.0)):
        _fair_flag(p, u, (FAIR_TIER[2] + FAIR_TIER[3]) / 2, FAIR_TIER_WALL + 4.0, k + 5)
    _fair_porch(p, rng)


def _fair_ground(p: Painter) -> None:
    """The fairground: a great plaza of flagstones with a kerb before the transept and along the
    front of the nave, gravel walks out to the pavilions, round the palace and along the front
    of the grounds, a gravel ring round the bandstand, and lawns of the map's own grass between
    them, all inside the site."""
    edge = SF_HALF + 1.2
    outer, inner = _sf_hexagon(edge), _sf_hexagon(SF_HALF - 4.6)
    for k in range(6):
        a, b = k, (k + 1) % 6
        _sg_lay(p, [outer[a], outer[b], inner[b], inner[a]], "gravel", fray=0.8, seed=40 + k)
    for strip in (
        [(-4.0, -1.5), (46.0, -1.5), (46.0, 3.4), (-4.0, 3.4)],
        [(31.0, 11.0), (52.0, 11.0), (52.0, 16.6), (31.0, 16.6)],
        [(41.0, 18.0), (47.5, 18.0), (47.5, 44.0), (41.0, 44.0)],
        [(-8.0, 18.0), (3.0, 18.0), (3.0, 48.0), (-8.0, 48.0)],
        [(0.0, 26.0), (44.0, 26.0), (44.0, 48.0), (0.0, 48.0)],
        [(-2.0, 3.0), (12.0, 3.0), (12.0, 17.0), (-2.0, 17.0)],
        [(-6.0, 14.0), (9.0, 14.0), (9.0, 30.0), (-6.0, 30.0)],
        [(33.0, -2.0), (46.0, -2.0), (46.0, 9.0), (33.0, 9.0)],
    ):
        _sg_lay(p, _sf_clip(strip, edge), "gravel", fray=0.8, seed=41)
    ring = [
        (13.0 + 5.6 * math.cos(t), -1.0 + 5.6 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 25)[:-1]
    ]
    _sg_lay(p, _sf_clip(ring, edge), "gravel", fray=0.6, seed=43)
    plaza = [
        (11.0, 1.5),
        (33.0, 1.5),
        (33.0, 21.0),
        (43.0, 21.0),
        (43.0, 28.2),
        (1.0, 28.2),
        (1.0, 21.0),
        (11.0, 21.0),
    ]
    _sg_lay(p, _sf_clip(plaza, SF_HALF - 0.5), "flagstones", kerb=True, seed=42)


def _fair_fountain(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """The fountain in the middle of the plaza: a round basin with a stone rim, a pedestal
    rising through two bowls, and fine jets of water falling from them into the basin."""
    stone = (220, 210, 190)
    r = 4.2
    _cylinder(p, F, (u, v, 0.0), (u, v, 0.6), r, stone, cap=stone, steps=32)
    inner = [
        (u + (r - 0.4) * math.cos(t), v + (r - 0.4) * math.sin(t), 0.6)
        for t in np.linspace(0, 2 * math.pi, 33)
    ]
    p.polygon([_sg_at(*q) for q in inner], FAIR_WATER)
    for _k in range(9):
        t = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(1.3, r - 1.0)
        a = (u + rr * math.cos(t), v + rr * math.sin(t), 0.61)
        _sf_rod(p, a, (a[0] + 0.8, a[1], 0.61), 0.06, shade(FAIR_WATER, 1.35))
    _cylinder(p, F, (u, v, 0.6), (u, v, 2.5), 0.42, stone, r1=0.28, steps=12)
    _cylinder(p, F, (u, v, 2.5), (u, v, 2.9), 1.5, stone, r1=1.75, cap=FAIR_WATER, steps=20)
    _cylinder(p, F, (u, v, 2.9), (u, v, 4.3), 0.22, stone, r1=0.16, steps=10)
    _cylinder(p, F, (u, v, 4.3), (u, v, 4.6), 0.8, stone, r1=0.9, cap=FAIR_WATER, steps=16)
    for _k, t in enumerate(np.linspace(0, 2 * math.pi, 9)[:-1] + 0.2):
        for rr, z, out, drop in ((0.9, 4.55, 1.55, 1.65), (1.75, 2.85, 3.1, 2.2)):
            pts = []
            for f in np.linspace(0, 1, 6):
                d = rr + (out - rr) * f
                pts.append(
                    (u + d * math.cos(t), v + d * math.sin(t), z + 0.35 * f - (0.35 + drop) * f * f)
                )
            for q0, q1 in pairwise(pts):
                _sf_rod(p, q0, q1, 0.05, FAIR_SPRAY)
    _sf_rod(p, (u, v, 4.6), (u, v, 6.8), 0.1, FAIR_SPRAY)
    x, y = _sg_at(u, v, 6.9)
    _sf_haze(p, x, y, 0.32 * M, 0.3 * M, FAIR_SPRAY, 0.75)


def _fair_bed(
    p: Painter, corners: Sequence[tuple[float, float]], flowers: Sequence[RGB], rng: random.Random
) -> None:
    """A parterre bed of mixed flowers in rows, edged with clipped box."""
    p.polygon([_sg_at(u, v, 0.05) for u, v in corners], (84, 70, 50))
    us = [c[0] for c in corners]
    vs = [c[1] for c in corners]
    u = min(us) + 0.45
    while u < max(us) - 0.3:
        v = min(vs) + 0.45
        while v < max(vs) - 0.3:
            x, y = _sg_at(u + rng.uniform(-0.08, 0.08), v + rng.uniform(-0.08, 0.08), 0.22)
            p.blob(
                x - 0.22 * M,
                y - 0.15 * M,
                x + 0.22 * M,
                y + 0.12 * M,
                shade((66, 108, 52), rng.uniform(0.85, 1.12)),
            )
            if rng.random() < 0.6:
                p.blob(
                    x - 0.1 * M,
                    y - 0.16 * M,
                    x + 0.1 * M,
                    y,
                    shade(rng.choice(flowers), rng.uniform(0.9, 1.08)),
                )
            v += 0.42
        u += 0.42
    for a, b in pairwise([*corners, corners[0]]):
        _sf_rod(p, (*a, 0.18), (*b, 0.18), 0.34, FAIR_BOX)
        _sf_rod(p, (*a, 0.32), (*b, 0.32), 0.12, shade(FAIR_BOX, 1.3))


def _fair_lamp(p: Painter, u: float, v: float) -> None:
    """A cast-iron gas lamp on a fluted post."""
    _sf_rod(p, (u, v, 0.0), (u, v, 3.6), 0.12, (44, 52, 50))
    _sf_rod(p, (u, v, 0.0), (u, v, 0.5), 0.22, (44, 52, 50))
    x, y = _sg_at(u, v, 3.9)
    p.polygon(
        [
            (x - 0.22 * M, y + 0.3 * M),
            (x + 0.22 * M, y + 0.3 * M),
            (x + 0.3 * M, y - 0.25 * M),
            (x - 0.3 * M, y - 0.25 * M),
        ],
        (250, 236, 180),
    )
    p.polygon(
        [(x - 0.34 * M, y - 0.25 * M), (x + 0.34 * M, y - 0.25 * M), (x, y - 0.55 * M)],
        (44, 52, 50),
    )


def _fair_people(p: Painter, rng: random.Random, spots: Sequence[tuple[float, float]]) -> None:
    """Visitors of the 1880s and 1890s at each of `spots`: ladies in long bustled skirts and
    hats, some under parasols, gentlemen in dark coats under top hats, bowlers and boaters, and
    children."""
    dresses = (
        (132, 52, 70),
        (60, 84, 130),
        (88, 112, 80),
        (156, 120, 86),
        (110, 70, 120),
        (196, 170, 150),
        (40, 46, 70),
    )
    coats = ((36, 36, 42), (54, 46, 40), (60, 64, 76), (120, 104, 84), (44, 52, 64))
    parasols = ((240, 236, 226), (226, 160, 170), (200, 214, 236), (236, 220, 150))
    for u, v in spots:
        kind = rng.random()
        if kind < 0.45:
            dress = rng.choice(dresses)
            _sf_figure(
                p,
                u,
                v,
                shade(dress, 1.08),
                skirt=dress,
                wide=0.42,
                hat="bonnet",
                hat_colour=rng.choice(((236, 228, 210), (60, 40, 50), (200, 180, 140))),
                parasol=rng.choice(parasols) if rng.random() < 0.45 else None,
            )
        elif kind < 0.9:
            _sf_figure(
                p,
                u,
                v,
                rng.choice(coats),
                legs=rng.choice(((50, 50, 58), (110, 100, 86), (70, 70, 76))),
                hat=rng.choice(("top", "bowler", "boater", "bowler")),
                hat_colour=(30, 30, 34) if rng.random() < 0.7 else (214, 196, 140),
            )
        else:
            _sf_figure(
                p,
                u,
                v,
                rng.choice(((200, 200, 210), (60, 80, 120))),
                skirt=(226, 222, 214),
                hat="boater",
                hat_colour=(226, 210, 150),
                child=True,
            )


def _fair_crowd(
    rng: random.Random,
    n: int,
    area: tuple[float, float, float, float],
    avoid: Sequence[tuple[float, float, float]],
) -> list[tuple[float, float]]:
    """`n` spots for visitors scattered over `area` (u0, u1, v0, v1), none within the circles
    `avoid` (u, v, radius)."""
    u0, u1, v0, v1 = area
    out: list[tuple[float, float]] = []
    tries = 0
    while len(out) < n and tries < n * 40:
        tries += 1
        u, v = rng.uniform(u0, u1), rng.uniform(v0, v1)
        if not _sf_inside(u, v, SF_HALF - 2.0):
            continue
        if any(math.hypot(u - a, v - b) < r for a, b, r in avoid):
            continue
        if any(math.hypot(u - a, v - b) < 0.9 for a, b in out):
            continue
        out.append((u, v))
    return out


def _fair_arched(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    wide: float,
    high: float,
    frame: RGB,
    glass: RGB = (58, 70, 92),
) -> None:
    """A tall round-headed window `wide` across at `s` along a wall from `z0` up `high`, in a
    frame of `frame`, with its glazing bars."""
    half = wide / 2
    top = z0 + high - half

    def outline(h: float, grow: float) -> list[tuple[float, float]]:
        return [(s - h - grow, z0 - grow), (s + h + grow, z0 - grow)] + [
            (s + (h + grow) * math.cos(t), top + (h + grow) * math.sin(t))
            for t in np.linspace(0, math.pi, 9)
        ]

    p.polygon([face.at(a, b, 0.02) for a, b in outline(half, 0.14)], face.tone(frame))
    p.polygon([face.at(a, b, 0.03) for a, b in outline(half, 0.0)], face.tone(glass))
    _rod(p, face, (s, z0), (s, top + half), 0.05, frame, 0.04)
    _rod(p, face, (s - half, top), (s + half, top), 0.05, frame, 0.04)


def _fair_columns(
    p: Painter, face: Face, spots: Sequence[float], z0: float, z1: float, out: float, colour: RGB
) -> None:
    """Round columns standing `out` before a wall at `spots` along it from `z0` to `z1`, with
    their bases and capitals."""
    for s in spots:
        foot = face.ground(s, out)
        _cylinder(p, F, (*foot, z0), (*foot, z0 + 0.3), 0.36, shade(colour, 0.95), steps=10)
        _cylinder(p, F, (*foot, z0 + 0.3), (*foot, z1 - 0.35), 0.26, colour, r1=0.22, steps=10)
        _cylinder(
            p, F, (*foot, z1 - 0.35), (*foot, z1), 0.24, shade(colour, 0.96), r1=0.36, steps=10
        )


def _fair_fine_arts(p: Painter, rng: random.Random) -> None:
    """The palace of fine arts, a classical pavilion: walls of cream stucco with rusticated
    corners, tall arched windows between pilasters, a cornice and balustrade, a portico of four
    columns under a pediment on its lit side, and over it a drum with windows under a ribbed
    dome of green copper with a lantern and a gilt finial."""
    u0, u1, v0, v1 = FAIR_ARTS
    wall = 7.0
    _sg_box(
        p, u0 - 0.3, u1 + 0.3, v0 - 0.3, v1 + 0.3, 0.0, 0.9, shade(FAIR_PLINTH, 1.04), edge=0.75
    )
    _sg_box(p, u0, u1, v0, v1, 0.9, wall, FAIR_STUCCO, edge=0.8)
    lit, side = Face(F, u0, v0, True), Face(F, u1, v0, False)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        for z in np.arange(1.3, 3.0, 0.42):
            _rod(p, face, (0, z), (length, z), 0.05, shade(FAIR_STUCCO, 0.84))
        for s in (0.35, length - 0.35, length / 3, 2 * length / 3):
            _rod(p, face, (s, 0.9), (s, wall - 0.4), 0.42, shade(FAIR_STUCCO, 1.05), 0.06)
        for s in (length / 6, length / 2, 5 * length / 6):
            if face is lit and abs(s - length / 2) < 0.1:
                continue
            _fair_arched(p, face, s, 3.4, 1.3, 3.0, shade(FAIR_STUCCO, 1.08))
        _ledge(p, face, -0.1, length + 0.1, wall, 0.4, 0.45, shade(FAIR_STUCCO, 1.02))
        for s in np.arange(0.3, length, 0.45):
            _rod(p, face, (s, wall), (s, wall + 0.7), 0.16, shade(FAIR_STUCCO, 1.06), 0.1)
        _rod(p, face, (0, wall + 0.75), (length, wall + 0.75), 0.18, shade(FAIR_STUCCO, 1.04), 0.1)
    _sg_face(
        p,
        [
            (u0, v0, wall + 0.02),
            (u1, v0, wall + 0.02),
            (u1, v1, wall + 0.02),
            (u0, v1, wall + 0.02),
        ],
        (150, 150, 150),
    )
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    _cylinder(
        p, F, (cu, cv, wall), (cu, cv, wall + 2.2), 3.0, FAIR_STUCCO, cap=FAIR_STUCCO, steps=24
    )
    for t in np.linspace(-math.pi * 0.95, math.pi * 0.45, 8):
        x0, y0 = cu + 3.02 * math.cos(t), cv + 3.02 * math.sin(t)
        _sf_rod(p, (x0, y0, wall + 0.6), (x0, y0, wall + 1.7), 0.42, (60, 72, 92))
    _cylinder(
        p, F, (cu, cv, wall + 2.2), (cu, cv, wall + 2.5), 3.3, shade(FAIR_STUCCO, 1.04), steps=24
    )
    profile = [(0.0, 3.2), (1.2, 3.0), (2.3, 2.45), (3.2, 1.6), (3.8, 0.75), (4.05, 0.4)]
    base = wall + 2.5
    for (h0, r0), (h1, r1) in pairwise(profile):
        _cylinder(
            p,
            F,
            (cu, cv, base + h0),
            (cu, cv, base + h1),
            r0,
            FAIR_DOME,
            r1=r1,
            steps=24,
            gloss=0.2,
        )
    for t in np.linspace(-math.pi * 0.95, math.pi * 0.45, 7):
        rib = [(cu + r * math.cos(t), cv + r * math.sin(t), base + h) for h, r in profile]
        for q0, q1 in pairwise(rib):
            _sf_rod(p, q0, q1, 0.12, shade(FAIR_DOME, 1.25))
    top = base + 4.05
    _cylinder(p, F, (cu, cv, top), (cu, cv, top + 1.3), 0.5, FAIR_STUCCO, cap=FAIR_DOME, steps=12)
    _cylinder(p, F, (cu, cv, top + 1.3), (cu, cv, top + 1.9), 0.6, FAIR_DOME, r1=0.05, steps=12)
    x, y = _sg_at(cu, cv, top + 2.1)
    p.ellipse(x - 0.24 * M, y - 0.24 * M, x + 0.24 * M, y + 0.24 * M, FAIR_GILT)
    c = (u1 - u0) / 2
    _sg_box(
        p, u0 + c - 3.0, u0 + c + 3.0, v0 - 2.4, v0, 0.0, 0.9, shade(FAIR_PLINTH, 1.06), edge=0.7
    )
    _sg_box(
        p,
        u0 + c - 2.4,
        u0 + c + 2.4,
        v0 - 3.2,
        v0 - 2.4,
        0.0,
        0.45,
        shade(FAIR_PLINTH, 1.06),
        edge=0.7,
    )
    door = Face(F, u0, v0, True)
    _pane(p, door, c - 0.8, c + 0.8, 0.9, 4.2, (70, 58, 50))
    porch = Face(F, u0, v0 - 2.0, True)
    _fair_columns(
        p, porch, (c - 2.4, c - 0.8, c + 0.8, c + 2.4), 0.9, 6.4, 0.0, shade(FAIR_STUCCO, 1.06)
    )
    _sg_box(
        p, u0 + c - 2.8, u0 + c + 2.8, v0 - 2.4, v0, 6.4, 7.2, shade(FAIR_STUCCO, 1.03), edge=0.75
    )
    ped = [porch.at(c - 2.9, 7.2, 0.4), porch.at(c + 2.9, 7.2, 0.4), porch.at(c, 8.7, 0.4)]
    p.polygon(ped, shade(FAIR_STUCCO, 1.06), shade(FAIR_STUCCO, 0.7))
    roof = [
        (u0 + c + 2.9, v0 - 2.8, 7.2),
        (u0 + c + 2.9, v0, 7.2),
        (u0 + c, v0, 8.7),
        (u0 + c, v0 - 2.8, 8.7),
    ]
    _sg_face(p, roof, (150, 152, 156), edge=0.7)
    x, y = porch.at(c, 7.7, 0.42)
    p.ellipse(x - 0.3 * M, y - 0.3 * M, x + 0.3 * M, y + 0.3 * M, FAIR_GILT)
    _fair_flag(p, cu, cv, top + 2.2, 1, 2.6)


def _fair_onion(
    p: Painter, u: float, v: float, z: float, r: float, colour: RGB, ribs: RGB
) -> float:
    """An onion dome `r` round at its widest standing at (u, v, z), striped with ribs; the
    height of its tip."""
    profile = [
        (0.0, r * 0.72),
        (r * 0.45, r * 0.98),
        (r * 0.8, r * 1.0),
        (r * 1.2, r * 0.78),
        (r * 1.55, r * 0.4),
        (r * 1.85, r * 0.12),
        (r * 2.15, 0.02),
    ]
    for (h0, r0), (h1, r1) in pairwise(profile):
        _cylinder(p, F, (u, v, z + h0), (u, v, z + h1), r0, colour, r1=r1, steps=20, gloss=0.3)
    for t in np.linspace(-math.pi * 0.9, math.pi * 0.4, 6):
        rib = [
            (u + rr * 1.01 * math.cos(t), v + rr * 1.01 * math.sin(t), z + h) for h, rr in profile
        ]
        for q0, q1 in pairwise(rib):
            _sf_rod(p, q0, q1, 0.07, ribs)
    tip = z + r * 2.15
    _sf_rod(p, (u, v, tip), (u, v, tip + 0.9), 0.07, FAIR_GILT)
    x, y = _sg_at(u, v, tip + 0.45)
    p.ellipse(x - 0.14 * M, y - 0.14 * M, x + 0.14 * M, y + 0.14 * M, FAIR_GILT)
    return tip


def _fair_banded(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, a: RGB, b: RGB
) -> None:
    """Courses of two colours of stone in turn up a wall, as in Moorish building."""
    z, k = z0, 0
    while z < z1 - 0.01:
        top = min(z + 0.45, z1)
        _pane(p, face, s0, s1, z, top, a if k % 2 == 0 else b)
        z, k = top, k + 1


def _fair_horseshoe(
    p: Painter, face: Face, s: float, z0: float, wide: float, spring: float, frame: RGB
) -> None:
    """A horseshoe arch `wide` across at `s` along a wall from `z0`, its curve springing at
    `spring` and closing in under itself, dark within and framed in `frame`."""
    half = wide / 2

    def outline(h: float) -> list[tuple[float, float]]:
        return [(s - h * 0.88, z0), (s + h * 0.88, z0)] + [
            (s + h * math.cos(t), spring + h * math.sin(t))
            for t in np.linspace(-0.5, math.pi + 0.5, 15)
        ]

    p.polygon([face.at(a, b, 0.02) for a, b in outline(half + 0.22)], face.tone(frame))
    p.polygon([face.at(a, b, 0.03) for a, b in outline(half)], (54, 40, 40))


def _fair_moorish(p: Painter, rng: random.Random) -> None:
    """A Moorish pavilion: walls banded in red and cream stone round horseshoe arches, a
    crenellated parapet, a turquoise onion dome with gilt ribs on a drum, and a slender tower at
    its back corner with a balcony and a small onion of its own."""
    u0, u1, v0, v1 = FAIR_MOORISH
    wall = 6.0
    red, cream = (182, 84, 62), (236, 222, 190)
    tu, tv = u1 - 1.0, v1 - 1.0
    shaft, gallery = 16.0, 13.6
    _sg_box(p, tu - 0.85, tu + 0.85, tv - 0.85, tv + 0.85, 0.0, shaft, cream, edge=0.8)
    for face in (Face(F, tu - 0.85, tv - 0.85, True), Face(F, tu + 0.85, tv - 0.85, False)):
        _fair_banded(p, face, 0.0, 1.7, 6.0, gallery, red, cream)
        _fair_horseshoe(p, face, 0.85, 9.0, 0.6, 9.8, cream)
        _fair_horseshoe(p, face, 0.85, gallery + 0.5, 0.7, gallery + 1.3, cream)
    _sg_box(
        p, tu - 1.25, tu + 1.25, tv - 1.25, tv + 1.25, gallery - 0.35, gallery, cream, edge=0.75
    )
    for k in range(9):
        t = k / 8
        _sf_rod(
            p,
            (tu - 1.2 + 2.4 * t, tv - 1.2, gallery),
            (tu - 1.2 + 2.4 * t, tv - 1.2, gallery + 0.6),
            0.08,
            cream,
        )
        _sf_rod(
            p,
            (tu + 1.2, tv - 1.2 + 2.4 * t, gallery),
            (tu + 1.2, tv - 1.2 + 2.4 * t, gallery + 0.6),
            0.08,
            cream,
        )
    _sf_rod(p, (tu - 1.2, tv - 1.2, gallery + 0.6), (tu + 1.2, tv - 1.2, gallery + 0.6), 0.1, cream)
    _sf_rod(p, (tu + 1.2, tv - 1.2, gallery + 0.6), (tu + 1.2, tv + 1.2, gallery + 0.6), 0.1, cream)
    _fair_onion(p, tu, tv, shaft, 0.8, (64, 166, 166), FAIR_GILT)
    _sg_box(p, u0 - 0.2, u1 + 0.2, v0 - 0.2, v1 + 0.2, 0.0, 0.5, shade(cream, 0.9), edge=0.75)
    _sg_box(p, u0, u1, v0, v1, 0.5, wall, cream, edge=0.8)
    lit, side = Face(F, u0, v0, True), Face(F, u1, v0, False)
    for face, length, arches in ((lit, u1 - u0, 3), (side, v1 - v0, 2)):
        _fair_banded(p, face, 0.0, length, 0.5, wall, red, cream)
        for k in range(arches):
            s = length * (k + 0.5) / arches
            _fair_horseshoe(p, face, s, 0.5, 1.5 if face is lit else 1.2, 2.9, cream)
        _pane(p, face, 0.0, length, wall - 0.6, wall, cream)
        for k in range(int(length / 0.6)):
            s = 0.3 + k * 0.6
            _pane(p, face, s - 0.18, s + 0.18, wall, wall + 0.45, cream, o=0.02)
    _sg_face(p, [(u0, v0, wall), (u1, v0, wall), (u1, v1, wall), (u0, v1, wall)], (196, 184, 160))
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    _cylinder(p, F, (cu, cv, wall), (cu, cv, wall + 1.4), 2.0, cream, cap=cream, steps=16)
    for t in np.linspace(-math.pi * 0.9, math.pi * 0.4, 6):
        x0, y0 = cu + 2.02 * math.cos(t), cv + 2.02 * math.sin(t)
        _sf_rod(p, (x0, y0, wall + 0.4), (x0, y0, wall + 1.1), 0.24, (54, 40, 40))
    _fair_onion(p, cu, cv, wall + 1.4, 2.2, (64, 166, 166), FAIR_GILT)


def _fair_chalet(p: Painter, rng: random.Random) -> None:
    """A mountain chalet pavilion: a stone ground storey, an upper storey of warm timber with a
    carved balcony full of red geraniums along its gable, green shutters and a broad low roof
    of shingles far overhanging."""
    u0, u1, v0, v1 = FAIR_CHALET
    timber, stone = (156, 98, 60), (176, 170, 158)
    _sg_box(p, u0, u1, v0, v1, 0.0, 3.0, stone, edge=0.8)
    _sg_box(p, u0, u1, v0, v1, 3.0, 6.0, timber, edge=0.7)
    lit, side = Face(F, u0, v0, True), Face(F, u1, v0, False)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        z = 3.0
        while z < 6.0:
            _rod(p, face, (0, z), (length, z), 0.05, shade(timber, 0.7))
            z += 0.32
        for s in np.arange(1.2, length - 0.6, 1.8):
            _pane(p, face, s - 0.4, s + 0.4, 1.0, 2.2, (58, 70, 92))
            _pane(p, face, s - 0.4, s + 0.4, 3.8, 5.0, (58, 70, 92))
            for d in (-0.62, 0.62):
                _pane(p, face, s + d - 0.2, s + d + 0.2, 3.8, 5.0, (60, 110, 70))
                _pane(p, face, s + d - 0.2, s + d + 0.2, 1.0, 2.2, (60, 110, 70))
    door = (u1 - u0) / 2
    _pane(p, lit, door - 0.6, door + 0.6, 0.0, 2.4, (110, 70, 44))
    mid = (u0 + u1) / 2
    ridge = 9.4
    gable = [lit.at(0, 6.0), lit.at(u1 - u0, 6.0), lit.at(door, ridge - 0.3)]
    p.polygon(gable, lit.tone(timber, 1.02))
    for s in np.arange(0.4, u1 - u0, 0.4):
        rise = (ridge - 0.3 - 6.0) * (1 - abs(s - door) / door)
        _rod(p, lit, (s, 6.0), (s, 6.0 + rise), 0.05, shade(timber, 0.72))
    _pane(p, lit, door - 0.5, door + 0.5, 6.4, 7.6, (58, 70, 92))
    bal = Face(F, u0 - 0.2, v0 - 1.2, True)
    _sg_box(p, u0 - 0.2, u1 + 0.2, v0 - 1.2, v0, 3.0, 3.2, shade(timber, 0.9), edge=0.7)
    _pane(p, bal, 0.0, u1 - u0 + 0.4, 3.2, 4.2, shade(timber, 1.1))
    for s in np.arange(0.2, u1 - u0 + 0.3, 0.3):
        _pane(p, bal, s - 0.06, s + 0.06, 3.35, 4.05, shade(timber, 0.55), o=0.01)
    for s in np.arange(0.4, u1 - u0, 0.7):
        x, y = bal.at(s, 4.25, 0.05)
        p.blob(x - 0.22 * M, y - 0.16 * M, x + 0.22 * M, y + 0.1 * M, (60, 104, 50))
        _sf_dot(p, x - 0.08 * M, y - 0.12 * M, 0.08, (214, 46, 52))
        _sf_dot(p, x + 0.07 * M, y - 0.06 * M, 0.08, (226, 70, 70))
    over, front = 0.9, 0.7
    left = [
        (u0 - over, v0 - front, 5.6),
        (u0 - over, v1 + over, 5.6),
        (mid, v1 + over, ridge),
        (mid, v0 - front, ridge),
    ]
    right = [
        (u1 + over, v0 - front, 5.6),
        (u1 + over, v1 + over, 5.6),
        (mid, v1 + over, ridge),
        (mid, v0 - front, ridge),
    ]
    _sf_courses(p, left, (120, 100, 84), 0.4, rng, piece=0.36)
    _sf_courses(p, right, (120, 100, 84), 0.4, rng, piece=0.36)
    for q0, q1 in ((left[0], left[3]), (left[3], right[0])):
        _sf_rod(p, q0, q1, 0.2, shade(timber, 1.12))
    _fair_flag(p, mid, v0 - front, ridge, 6, 2.4)


def _fair_bandstand(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A bandstand: an octagonal stone stage with an iron railing, eight slender iron columns
    and a curved roof of green-painted zinc with a gilt finial, a band in red coats playing on
    it."""
    r = 3.0
    ring = [
        (u + r * math.cos(t), v + r * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8
    ]
    _sg_solid(
        p,
        [(a, b, 0.0) for a, b in ring],
        [(a, b, 1.1) for a, b in ring],
        (196, 186, 166),
        (180, 150, 110),
        edge=0.75,
    )
    iron, roof = (52, 74, 64), (86, 132, 108)
    back = [q for q in ring if (q[0] - u) - (q[1] - v) < 0]
    front = [q for q in ring if (q[0] - u) - (q[1] - v) >= 0]
    for a, b in back:
        _sf_rod(p, (a, b, 1.1), (a, b, 4.6), 0.12, shade(iron, 0.8))
    for k in range(6):
        t = 2 * math.pi * k / 6 + 0.4
        bu, bv = u + 1.6 * math.cos(t), v + 1.6 * math.sin(t)
        _sf_figure(
            p, bu, bv, (176, 46, 44), legs=(30, 30, 40), hat="cap", hat_colour=(30, 30, 40), z=1.1
        )
        x, y = _sg_at(bu, bv, 2.2)
        _sf_dot(p, x - 0.3 * M, y, 0.09, FAIR_GILT)
    for a, b in front:
        _sf_rod(p, (a, b, 1.1), (a, b, 4.6), 0.12, iron)
    for (a0, b0), (a1, b1) in pairwise([*front]):
        _sf_rod(p, (a0, b0, 1.9), (a1, b1, 1.9), 0.07, iron)
    for (a0, b0), (a1, b1) in pairwise([*ring, ring[0]]):
        mid = ((a0 + a1) / 2, (b0 + b1) / 2)
        for t in (0.25, 0.5, 0.75):
            q = (a0 + (a1 - a0) * t, b0 + (b1 - b0) * t)
            if (q[0] - u) - (q[1] - v) >= 0:
                _sf_rod(p, (*q, 1.1), (*q, 1.9), 0.04, iron)
        del mid
    eave = [
        (u + (r + 0.4) * math.cos(t), v + (r + 0.4) * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8
    ]
    profile = [(4.6, 1.0), (5.2, 0.75), (5.9, 0.42), (6.5, 0.0)]
    for (z0, k0), (z1, k1) in pairwise(profile):
        for (a0, b0), (a1, b1) in pairwise([*eave, eave[0]]):
            quad = [
                (u + (a0 - u) * k0, v + (b0 - v) * k0, z0),
                (u + (a1 - u) * k0, v + (b1 - v) * k0, z0),
                (u + (a1 - u) * k1, v + (b1 - v) * k1, z1),
                (u + (a0 - u) * k1, v + (b0 - v) * k1, z1),
            ]
            n = _sg_facing(quad[:3] if k1 == 0 else quad, (u, v, 4.0))
            if n is not None:
                tone = _air_lit(roof, n, 0.2)
                p.polygon([_sg_at(*q) for q in quad], tone, shade(tone, 0.8))
    _sf_rod(p, (u, v, 6.5), (u, v, 7.4), 0.1, FAIR_GILT)
    x, y = _sg_at(u, v, 7.0)
    p.ellipse(x - 0.16 * M, y - 0.16 * M, x + 0.16 * M, y + 0.16 * M, FAIR_GILT)


def _fair_kiosk(p: Painter, u: float, v: float, stripe: RGB, rng: random.Random) -> None:
    """A little hexagonal refreshment kiosk of painted boards under a striped canopy with a
    scalloped edge and a pennant."""
    r = 1.3
    ring = [(u + r * math.cos(t), v + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]]
    _sg_solid(
        p, [(a, b, 0.0) for a, b in ring], [(a, b, 2.4) for a, b in ring], (226, 214, 186), edge=0.7
    )
    for (a0, b0), (a1, b1) in pairwise([*ring, ring[0]]):
        quad = [(a0, b0, 1.1), (a1, b1, 1.1), (a1, b1, 2.0), (a0, b0, 2.0)]
        n = _sg_facing(quad, (u, v, 1.5))
        if n is not None:
            p.polygon([_sg_at(*q) for q in quad], (70, 60, 56))
    eave = [
        (u + (r + 0.5) * math.cos(t), v + (r + 0.5) * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 13)[:-1]
    ]
    apex = (u, v, 3.8)
    for k, ((a0, b0), (a1, b1)) in enumerate(pairwise([*eave, eave[0]])):
        tri = [(a0, b0, 2.3), (a1, b1, 2.3), apex]
        n = _sg_facing(tri, (u, v, 2.6))
        if n is not None:
            tone = _air_lit(stripe if k % 2 else (240, 236, 226), n)
            p.polygon([_sg_at(*q) for q in tri], tone)
            mid = ((a0 + a1) / 2, (b0 + b1) / 2, 2.05)
            p.polygon([_sg_at(a0, b0, 2.3), _sg_at(a1, b1, 2.3), _sg_at(*mid)], tone)
    _fair_flag(p, u, v, 3.8, int(stripe[0]) % 7, 1.4)


def _fair_gate(p: Painter, u0: float, u1: float, v: float, rng: random.Random) -> None:
    """The gate of the fair over the walk in: two pillars of white cast iron with gilt caps and
    lamps, an openwork arch between them with a gilt crest, small flags on top, and a ticket
    booth with a striped awning beside each pillar."""
    iron = FAIR_IRON
    for u in (u0, u1):
        _sg_box(p, u - 0.45, u + 0.45, v - 0.45, v + 0.45, 0.0, 6.0, iron, edge=0.75)
        _sg_box(p, u - 0.6, u + 0.6, v - 0.6, v + 0.6, 0.0, 0.6, shade(iron, 0.92), edge=0.75)
        _sg_box(p, u - 0.6, u + 0.6, v - 0.6, v + 0.6, 6.0, 6.35, shade(iron, 0.96), edge=0.75)
        _cylinder(p, F, (u, v, 6.35), (u, v, 7.1), 0.42, FAIR_GILT, r1=0.1, steps=10, gloss=0.3)
        lit = Face(F, u - 0.45, v - 0.45, True)
        _pane(p, lit, 0.2, 0.7, 1.2, 5.4, FAIR_BAND, o=0.01)
    mid = (u0 + u1) / 2
    half = (u1 - u0) / 2 - 0.45
    arch = [
        (mid + half * math.cos(t), v, 5.2 + 2.0 * math.sin(t)) for t in np.linspace(0, math.pi, 17)
    ]
    low = [(q[0], q[1], q[2] - 0.6) for q in arch]
    for a, b in pairwise(arch):
        _sf_rod(p, a, b, 0.16, iron)
    for a, b in pairwise(low):
        _sf_rod(p, a, b, 0.1, iron)
    for q, r in list(zip(arch, low, strict=True))[1:-1:2]:
        _sf_rod(p, r, q, 0.06, iron)
    _sf_rod(p, (u0 + 0.45, v, 5.2), (u1 - 0.45, v, 5.2), 0.14, iron)
    x, y = _sg_at(mid, v, 7.5)
    p.ellipse(x - 0.5 * M, y - 0.5 * M, x + 0.5 * M, y + 0.5 * M, FAIR_GILT)
    p.ellipse(x - 0.3 * M, y - 0.3 * M, x + 0.3 * M, y + 0.3 * M, FAIR_BAND)
    for k, u in enumerate((u0, mid, u1)):
        _fair_flag(p, u, v, 7.1 if u != mid else 8.0, k + 1, 2.2)
    for u, sign in ((u0, -1), (u1, 1)):
        bu = u + sign * 1.6
        _sg_box(p, bu - 0.8, bu + 0.8, v - 0.8, v + 0.8, 0.0, 2.4, (226, 214, 186), edge=0.75)
        _pane(p, Face(F, bu - 0.8, v - 0.8, True), 0.3, 1.3, 1.0, 1.9, (60, 70, 86), o=0.01)
        for k in range(5):
            t0, t1 = k / 5, (k + 1) / 5
            quad = [
                (bu - 1.0 + 2.0 * t0, v - 1.3, 2.2),
                (bu - 1.0 + 2.0 * t1, v - 1.3, 2.2),
                (bu - 1.0 + 2.0 * t1, v - 0.8, 2.6),
                (bu - 1.0 + 2.0 * t0, v - 0.8, 2.6),
            ]
            _sg_face(p, quad, (196, 60, 60) if k % 2 else (240, 236, 226))
        _sg_box(
            p,
            bu - 0.9,
            bu + 0.9,
            v - 0.9,
            v + 0.9,
            2.4,
            2.7,
            shade((226, 214, 186), 0.9),
            edge=0.75,
        )


def _fair_poplar(p: Painter, u: float, v: float, high: float, rng: random.Random) -> None:
    """A Lombardy poplar `high` metres tall: a slim dark spire of foliage lit on its left."""
    x, y = _sg_at(u, v)
    _bar(p, (x, y), (x, y - high * 0.15 * M), 0.22 * M, (86, 66, 46))
    w = high * 0.12 * M
    base, top = y - high * 0.12 * M, y - high * M
    p.polygon(
        [
            (x - w * 0.7, base),
            (x - w, base - (base - top) * 0.35),
            (x - w * 0.6, base - (base - top) * 0.75),
            (x, top),
            (x + w * 0.6, base - (base - top) * 0.75),
            (x + w, base - (base - top) * 0.35),
            (x + w * 0.7, base),
        ],
        (52, 86, 46),
    )
    for _ in range(12):
        f = rng.uniform(0.05, 0.85)
        cy = base - (base - top) * f
        half = w * (1 - f * 0.6) * 0.8
        dx = rng.uniform(-half, half * 0.2)
        s = rng.uniform(0.25, 0.45) * w
        p.blob(x + dx - s, cy - s * 1.4, x + dx + s, cy + s, (78, 118, 60))
    for _ in range(5):
        f = rng.uniform(0.1, 0.8)
        cy = base - (base - top) * f
        s = rng.uniform(0.15, 0.3) * w
        p.blob(x - w * 0.5 - s, cy - s, x - w * 0.5 + s, cy + s, (110, 148, 76))


def worlds_fair() -> Sprite:
    """A world's fair: a vast exhibition palace of iron and glass, glazed walls stepping up in
    tiers to long glass vaults, crossed in its middle by a taller transept whose barrel vault
    ends in a great fan of glass over the grand entrance, with small flags of nations that never
    were along its crowns; a plaza of flagstones before it round a fountain, beds of flowers and
    gas lamps, gravel walks out to pavilions in other styles round it, and crowds of visitors in
    the dress of the 1880s."""
    rng = random.Random(1880)
    p = Painter(68, 104, (34, 72))
    _fair_ground(p)
    nu0, nu1, nv0, nv1 = FAIR_NAVE
    tu0, tu1, tv0, tv1 = FAIR_TRANSEPT
    solids = [
        _sg_cube(nu0, nu1, nv0, nv1, 0, FAIR_TIER_WALL),
        _sg_cube(tu0, tu1, tv0, tv1, 0, FAIR_TRANSEPT_WALL),
    ]
    for u0, u1, v0, v1, high in (
        (*FAIR_ARTS, 9.0),
        (*FAIR_MOORISH, 6.5),
        (*FAIR_CHALET, 7.0),
        (*FAIR_PORCH, 9.0),
    ):
        solids.append(_sg_cube(u0, u1, v0, v1, 0, high))
    _sg_shadows(p, _sf_outline(), solids)
    _fair_palace(p, rng)
    flowers = ((214, 52, 60), (236, 196, 60), (240, 236, 226), (200, 110, 170))
    for corners in (
        [(12.5, 13.5), (16.5, 13.5), (16.5, 19.5), (12.5, 19.5)],
        [(27.5, 13.5), (31.5, 13.5), (31.5, 19.5), (27.5, 19.5)],
        [(35.0, 22.0), (41.0, 22.0), (41.0, 25.5), (35.0, 25.5)],
    ):
        _fair_bed(p, corners, flowers, rng)
    for u, v in ((11.5, 3.0), (32.5, 3.0), (17.5, 17.6), (26.5, 17.6), (11.5, 21.5), (32.5, 21.5)):
        _fair_lamp(p, u, v)
    _fair_fountain(p, 22.0, 9.5, rng)
    spots = _fair_crowd(
        rng,
        40,
        (11.5, 32.5, 2.0, 18.5),
        [(22.0, 9.5, 4.8), (22.0, 17.5, 3.0), (14.5, 16.5, 2.6), (29.5, 16.5, 2.6)],
    )
    spots += _fair_crowd(
        rng,
        22,
        (-2.0, 46.0, -1.0, 3.0),
        [(13.0, -1.0, 3.4), (33.9, 1.0, 1.0), (43.1, 1.0, 1.0), (35.6, 1.0, 0.7), (41.4, 1.0, 0.7)],
    )
    spots += _fair_crowd(rng, 8, (33.0, 42.0, 11.5, 16.0), [(37.0, 15.0, 2.0)])
    spots += _fair_crowd(rng, 12, (7.5, 42.0, 21.5, 27.5), [(38.0, 23.75, 3.6), (22.0, 22.0, 4.5)])
    spots += _fair_crowd(rng, 8, (0.0, 12.0, 0.0, 17.0), [(5.8, 9.6, 5.2)])
    things = [(u - v, "person", (u, v)) for u, v in spots]
    things += [
        ((FAIR_ARTS[0] + FAIR_ARTS[1]) / 2 - (FAIR_ARTS[2] + FAIR_ARTS[3]) / 2, "arts", None)
    ]
    things += [
        (
            (FAIR_MOORISH[0] + FAIR_MOORISH[1]) / 2 - (FAIR_MOORISH[2] + FAIR_MOORISH[3]) / 2,
            "moorish",
            None,
        )
    ]
    things += [
        (
            (FAIR_CHALET[0] + FAIR_CHALET[1]) / 2 - (FAIR_CHALET[2] + FAIR_CHALET[3]) / 2,
            "chalet",
            None,
        )
    ]
    things += [
        (13.0 + 1.0, "bandstand", (13.0, -1.0)),
        (28.0 + 3.5, "kiosk", (28.0, -3.5)),
        (37.0 - 15.0, "kiosk", (37.0, 15.0)),
    ]
    things += [(38.5 - 1.0, "gate", (35.6, 41.4, 1.0))]
    for u, v, high in (
        (-1.0, 31.0, 12.0),
        (46.5, 30.5, 13.0),
        (49.5, 27.0, 12.0),
        (20.0, -6.0, 12.0),
        (24.5, -5.0, 13.0),
        (44.0, 3.0, 11.0),
        (47.0, 8.0, 12.0),
    ):
        if _sf_inside(u, v, SF_HALF - 2.0):
            things.append((u - v, "poplar", (u, v, high)))
    things.sort(key=lambda t: t[0])
    for _, kind, at in things:
        if kind == "person":
            _fair_people(p, rng, [at])
        elif kind == "arts":
            _fair_fine_arts(p, rng)
        elif kind == "moorish":
            _fair_moorish(p, rng)
        elif kind == "chalet":
            _fair_chalet(p, rng)
        elif kind == "bandstand":
            _fair_bandstand(p, *at, rng)
        elif kind == "gate":
            _fair_gate(p, *at, rng)
        elif kind == "kiosk":
            _fair_kiosk(p, *at, (196, 60, 60) if at[0] > 10 else (60, 100, 170), rng)
        else:
            _fair_poplar(p, *at, rng)
    return p.sprite()
