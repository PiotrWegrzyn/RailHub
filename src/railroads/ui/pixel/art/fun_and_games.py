"""The amusement park and the Olympic stadium, two landmarks filling their whole cell, modelled
in metres by the house (parts.METRE) as solids on a layout. Their ground is measured in metres
from the middle of the cell: `x` to the right on the screen, `y` towards the viewer and `z` up,
so the cell's hexagon has its flat sides to the left and right."""

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.aircraft import AIR_SITE, _air_cast, _air_lit, _air_thrown
from railroads.ui.pixel.art.arms_and_rails import _cylinder
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import METRE, _bar
from railroads.ui.pixel.noise import noise, table_hash

type P3 = tuple[float, float, float]
type XY = tuple[float, float]

M = METRE
ROOT2 = math.sqrt(2)
# The way to the eye in (x, y, z).
FG_EYE: P3 = (0.0, ROOT2, 1.0)
# How far in from the middle of the cell its hexagon's flat sides lie, in metres: 30 painter
# units, inside the railing the scenery sets round the cell.
FG_HEX = 30 / (ROOT2 * M)


# Solids in metres ---------------------------------------------------------------------------
def _fg_at(x: float, y: float, z: float = 0.0) -> Point:
    """Where the point (x, y, z) in metres shows on the sprite."""
    return x * ROOT2 * M, y * ROOT2 * M / 2 - z * M


def _fg_uv(q: P3) -> P3:
    """A point in the ground of the aircraft works (aircraft.AIR_SITE): u, v and z."""
    x, y, z = q
    return 22.5 + (x + y) / ROOT2, 22.5 + (x - y) / ROOT2, z


def _fg_normal(points: Sequence[P3]) -> P3:
    """Which way a flat facet through `points` faces (Newell's way)."""
    nx = ny = nz = 0.0
    for (x0, y0, z0), (x1, y1, z1) in zip(points, [*points[1:], points[0]], strict=True):
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    n = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / n, ny / n, nz / n


def _fg_tone(colour: RGB, n: P3, gloss: float = 0.0) -> RGB:
    """`colour` on a surface facing `n`, lit from the top left."""
    nx, ny, nz = n
    return _air_lit(colour, ((nx + ny) / ROOT2, (nx - ny) / ROOT2, nz), gloss)


def _fg_seen(n: P3) -> float:
    """How much a facet facing `n` turns to the eye: above nought when it can be seen."""
    return n[0] * FG_EYE[0] + n[1] * FG_EYE[1] + n[2] * FG_EYE[2]


def _fg_face(
    p: Painter,
    points: Sequence[P3],
    colour: RGB,
    gloss: float = 0.0,
    edge: float | None = None,
    inside: P3 | None = None,
) -> None:
    """A flat facet lit by the way it faces; seen from both sides, or only from the side away
    from `inside` when that is given."""
    n = _fg_normal(points)
    if inside is not None:
        c = [sum(q[i] for q in points) / len(points) for i in range(3)]
        if sum(n[i] * (c[i] - inside[i]) for i in range(3)) < 0:
            n = (-n[0], -n[1], -n[2])
        if _fg_seen(n) <= 1e-6:
            return
    elif _fg_seen(n) < 0:
        n = (-n[0], -n[1], -n[2])
    tone = _fg_tone(colour, n, gloss)
    p.polygon([_fg_at(*q) for q in points], tone, None if edge is None else shade(tone, edge))


def _fg_flat(p: Painter, points: Sequence[XY], colour: RGB, z: float = 0.0) -> None:
    """A patch of exactly `colour` lying flat `z` up over `points`."""
    if len(points) >= 3:
        p.polygon([_fg_at(x, y, z) for x, y in points], colour)


def _fg_solid(
    p: Painter,
    low: Sequence[P3],
    high: Sequence[P3],
    colour: RGB,
    top: RGB | None = None,
    edge: float | None = 0.84,
    gloss: float = 0.0,
) -> None:
    """A convex solid between the outline `low` and the outline `high` over it."""
    every = [*low, *high]
    middle = tuple(sum(q[i] for q in every) / len(every) for i in range(3))
    k = len(low)
    faces = [([low[i], low[(i + 1) % k], high[(i + 1) % k], high[i]], colour) for i in range(k)]
    faces += [(list(high), top or colour)]
    for points, fill in faces:
        _fg_face(p, points, fill, gloss, edge, middle)


def _fg_box(
    p: Painter,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    colour: RGB,
    top: RGB | None = None,
    edge: float | None = 0.84,
) -> None:
    """A block on x0..x1, y0..y1 from `z0` up to `z1`."""
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    _fg_solid(p, [(x, y, z0) for x, y in ring], [(x, y, z1) for x, y in ring], colour, top, edge)


def _fg_block(
    p: Painter,
    centre: XY,
    heading: float,
    long: float,
    deep: float,
    z0: float,
    z1: float,
    colour: RGB,
    top: RGB | None = None,
    edge: float | None = 0.84,
) -> None:
    """A block `long` along the way `heading` (radians from x towards y) and `deep` across it,
    centred on `centre`."""
    ring = _fg_rect(centre, heading, long, deep)
    _fg_solid(p, [(x, y, z0) for x, y in ring], [(x, y, z1) for x, y in ring], colour, top, edge)


def _fg_rect(centre: XY, heading: float, long: float, deep: float) -> list[XY]:
    """The corners of an oblong `long` along the way `heading` and `deep` across it round
    `centre`."""
    cx, cy = centre
    ax, ay = math.cos(heading) * long / 2, math.sin(heading) * long / 2
    bx, by = -math.sin(heading) * deep / 2, math.cos(heading) * deep / 2
    return [
        (cx - ax - bx, cy - ay - by),
        (cx + ax - bx, cy + ay - by),
        (cx + ax + bx, cy + ay + by),
        (cx - ax + bx, cy - ay + by),
    ]


def _fg_cyl(
    p: Painter,
    a: P3,
    b: P3,
    r: float,
    colour: RGB,
    r1: float | None = None,
    cap: RGB | None = None,
    steps: int = 14,
    gloss: float = 0.0,
) -> None:
    """A round body from `a` to `b`, `r` metres round at `a` and `r1` at `b`."""
    _cylinder(
        p, AIR_SITE, _fg_uv(a), _fg_uv(b), r, colour, r1=r1, cap=cap, steps=steps, gloss=gloss
    )


def _fg_turned(
    p: Painter,
    x: float,
    y: float,
    profile: Sequence[tuple[float, float]],
    colour: RGB,
    cap: RGB | None = None,
    steps: int = 18,
    gloss: float = 0.0,
) -> None:
    """An upright round thing on (x, y), `profile` its radius at each height from the foot up."""
    for (h0, r0), (h1, r1) in pairwise(profile):
        if h1 - h0 > 1e-9:
            last = h1 == profile[-1][0]
            _fg_cyl(
                p, (x, y, h0), (x, y, h1), r0, colour, r1, cap if last else colour, steps, gloss
            )


def _fg_rod(p: Painter, a: P3, b: P3, wide: float, colour: RGB) -> None:
    """A straight rod `wide` metres thick from `a` to `b`."""
    _bar(p, _fg_at(*a), _fg_at(*b), wide * M, colour)


def _fg_dot(p: Painter, q: P3, r: float, colour: RGB) -> None:
    """A round blob `r` metres across its middle at `q`, such as a head or a bulb."""
    x, y = _fg_at(*q)
    p.blob(x - r * M, y - r * M, x + r * M, y + r * M, colour)


def _fg_hex(inset: float = 0.0) -> list[XY]:
    """The corners of the cell's hexagon `inset` metres inside FG_HEX, from its back corner on
    round to the right."""
    r = FG_HEX - inset
    c = r * 2 / math.sqrt(3)
    return [(0, -c), (r, -c / 2), (r, c / 2), (0, c), (-r, c / 2), (-r, -c / 2)]


def _fg_inside(x: float, y: float, inset: float = 0.0) -> bool:
    """Whether (x, y) lies on the cell's hexagon `inset` metres inside FG_HEX."""
    r = FG_HEX - inset
    return abs(x) <= r and abs(x) * 0.5 + abs(y) * math.sqrt(3) / 2 <= r


def _fg_clip(shape: Sequence[XY], convex: Sequence[XY]) -> list[XY]:
    """The part of the outline `shape` inside the convex outline `convex` (clockwise on the
    screen)."""
    out = list(shape)
    for (x0, y0), (x1, y1) in zip(convex, [*convex[1:], convex[0]], strict=True):
        points, out = out, []
        for a, b in zip(points, [*points[1:], points[0]], strict=True):
            ka = (x1 - x0) * (a[1] - y0) - (y1 - y0) * (a[0] - x0)
            kb = (x1 - x0) * (b[1] - y0) - (y1 - y0) * (b[0] - x0)
            if ka >= 0:
                out.append(a)
            if (ka >= 0) != (kb >= 0):
                t = ka / (ka - kb)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        if len(out) < 3:
            return []
    return out


def _fg_lay(
    p: Painter, shape: Sequence[XY], surface: str, *, kerb: bool = False, seed: int = 0
) -> None:
    """`surface` laid over the flat outline `shape` (grounds.lay)."""
    if len(shape) >= 3:
        grounds.lay(p, [_fg_at(x, y) for x, y in shape], surface, kerb=kerb, seed=seed)


def _fg_shadows(p: Painter, ground: Sequence[XY], solids: Sequence[Sequence[P3]]) -> None:
    """The shadows the solids with corners `solids` throw over the outline `ground`."""
    _air_cast(
        p,
        [_fg_at(x, y) for x, y in ground],
        [_air_thrown([_fg_uv(q) for q in s]) for s in solids],
        0.3,
    )


def _fg_painted(
    p: Painter,
    shape: Sequence[XY],
    paint: Callable[[np.ndarray, np.ndarray], np.ndarray],
    z: float = 0.0,
) -> None:
    """A flat surface `z` up over `shape`, each pixel coloured by `paint` from where it lies on
    the ground (x and y in metres)."""
    k = fineness()
    ax, ay = p.anchor
    mask = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(mask).polygon(
        [(ax + sx * k, ay + sy * k) for sx, sy in (_fg_at(x, y, z) for x, y in shape)], fill=255
    )
    box = mask.getbbox()
    if box is None:
        return
    x0, y0, x1, y1 = box
    py, px = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    gx = (px + 0.5 - ax) / (k * ROOT2 * M)
    gy = ((py + 0.5 - ay) / k + z * M) / (ROOT2 * M / 2)
    rgb = paint(gx, gy)
    alpha = np.asarray(mask.crop(box), dtype=np.float32)
    pixels = np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8)
    layer = Image.new("RGBA", p.image.size, (0, 0, 0, 0))
    layer.paste(Image.fromarray(pixels, "RGBA"), (x0, y0))
    p.image.alpha_composite(layer)


# The Olympic stadium ------------------------------------------------------------------------
# The bowl: the half length of the straights, the edge of the pitch, the track's outer edge,
# the barrier the stands rise from, how many rows they have and how deep each is, and the
# outer wall.
OLYMP_S = 8.2
OLYMP_PITCH = 8.6
OLYMP_TRACK = 11.6
OLYMP_STAND = 12.0
OLYMP_ROWS = 10
OLYMP_ROW = 0.62
OLYMP_WALK = OLYMP_STAND + OLYMP_ROWS * OLYMP_ROW
OLYMP_OUT = 19.4
OLYMP_FOOT = 0.8

OLYMP_BRICK: RGB = (164, 82, 58)
OLYMP_STONE: RGB = (220, 208, 184)
OLYMP_GRANITE: RGB = (176, 168, 156)
OLYMP_TREAD: RGB = (196, 190, 176)
OLYMP_RISER: RGB = (160, 152, 140)
OLYMP_COPPER: RGB = (104, 156, 134)
OLYMP_BRONZE: RGB = (150, 104, 56)
OLYMP_CINDER: RGB = (160, 88, 62)
OLYMP_TURF: RGB = (104, 160, 70)
OLYMP_LINE: RGB = (244, 244, 236)
OLYMP_DOOR: RGB = (46, 38, 38)
OLYMP_STEEL: RGB = (92, 98, 108)

OLYMP_CROWD: tuple[RGB, ...] = (
    (240, 236, 224),
    (38, 44, 64),
    (204, 58, 50),
    (236, 196, 72),
    (66, 112, 182),
    (232, 150, 160),
    (82, 140, 86),
    (64, 54, 48),
    (226, 214, 180),
    (150, 152, 160),
    (234, 128, 60),
    (240, 236, 224),
    (120, 72, 140),
    (90, 170, 196),
)
OLYMP_SKIN: tuple[RGB, ...] = ((230, 188, 156), (206, 156, 120), (164, 112, 80))
OLYMP_HATS: tuple[RGB, ...] = ((226, 204, 140), (52, 48, 46), (244, 242, 234), (236, 214, 150))
OLYMP_PENNANTS: tuple[tuple[RGB, RGB], ...] = (
    ((206, 52, 46), (246, 240, 226)),
    ((46, 96, 176), (240, 206, 80)),
    ((240, 200, 64), (40, 120, 90)),
    ((40, 128, 84), (246, 240, 226)),
    ((236, 120, 46), (40, 56, 110)),
    ((126, 70, 150), (240, 206, 80)),
    ((246, 240, 226), (206, 52, 46)),
    ((70, 170, 200), (246, 240, 226)),
)


def _olymp_stations() -> list[tuple[float, float]]:
    """Places round the bowl, each a middle on the long axis and a way out from it (radians),
    from the right end round the front, the left end and the back."""
    s = OLYMP_S
    out = [(s, -math.pi / 2 + math.pi * k / 14) for k in range(14)]
    out += [(s - 2 * s * k / 5, math.pi / 2) for k in range(5)]
    out += [(-s, math.pi / 2 + math.pi * k / 14) for k in range(14)]
    out += [(-s + 2 * s * k / 5, 3 * math.pi / 2) for k in range(5)]
    return out


def _olymp_pt(station: tuple[float, float], r: float, z: float = 0.0) -> P3:
    """The point `r` metres out from the bowl's long axis at the place `station`, `z` up."""
    cx, a = station
    return cx + r * math.cos(a), r * math.sin(a), z


def _olymp_ring(r: float, steps: int = 12) -> list[XY]:
    """The outline of the bowl's shape `r` out from its long axis."""
    s = OLYMP_S
    right = [
        (s + r * math.cos(a), r * math.sin(a))
        for a in np.linspace(-math.pi / 2, math.pi / 2, steps)
    ]
    left = [
        (-s + r * math.cos(a), r * math.sin(a))
        for a in np.linspace(math.pi / 2, 1.5 * math.pi, steps)
    ]
    return right + left


def _olymp_out(a: tuple[float, float], b: tuple[float, float]) -> XY:
    """The way out of the bowl between the places `a` and `b`."""
    x, y = math.cos(a[1]) + math.cos(b[1]), math.sin(a[1]) + math.sin(b[1])
    n = math.hypot(x, y) or 1.0
    return x / n, y / n


def _olymp_rise(station: tuple[float, float]) -> float:
    """How much each row of the stands rises: least at the front, so the arena shows over them,
    most at the back under the grandstand."""
    return 0.3 + 0.15 * (1 - math.sin(station[1]))


def _olymp_z(station: tuple[float, float], row: float) -> float:
    """The height of the tread of the stands' `row` at the place `station`."""
    return OLYMP_FOOT + row * _olymp_rise(station)


def _olymp_top(station: tuple[float, float]) -> float:
    """The height of the parapet round the top of the bowl."""
    return _olymp_z(station, OLYMP_ROWS) + 1.1


def _olymp_arena(p: Painter) -> None:
    """The arena: a turf pitch mown in stripes inside a cinder track of four lanes, with the
    white lines of a football pitch, goals, a jumping pit and a throwing circle."""

    def turf(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        stripe = np.where(np.floor((x + 40) / 2.6) % 2 == 0, 1.05, 0.95)
        grain = table_hash(np.floor(x / 0.12), np.floor(y / 0.12), 3) - 0.5
        tone = stripe + grain * 0.06 + (noise(x, y, 3.0, 4) - 0.5) * 0.08
        return np.asarray(OLYMP_TURF, np.float32) * tone[..., None]

    def cinder(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        grain = table_hash(np.floor(x / 0.09), np.floor(y / 0.09), 7) - 0.5
        tone = 1 + grain * 0.16 + (noise(x, y, 2.0, 8) - 0.5) * 0.12
        rgb = np.asarray(OLYMP_CINDER, np.float32) * tone[..., None]
        fleck = table_hash(np.floor(x / 0.11), np.floor(y / 0.11), 9)
        rgb[fleck > 0.93] = (186, 132, 104)
        return rgb

    _fg_painted(p, _olymp_ring(OLYMP_STAND, 24), cinder)
    _fg_painted(p, _olymp_ring(OLYMP_PITCH, 24), turf)
    for r in (OLYMP_PITCH, 9.35, 10.1, 10.85, OLYMP_TRACK):
        ring = _olymp_ring(r, 24)
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            _fg_rod(p, (*a, 0), (*b, 0), 0.16 if r == OLYMP_PITCH else 0.1, OLYMP_LINE)
    _fg_rod(p, (5.0, -OLYMP_PITCH, 0), (5.0, -OLYMP_TRACK, 0), 0.22, OLYMP_LINE)
    for k, y in enumerate((-9.0, -9.75, -10.5, -11.25)):
        _fg_rod(p, (-6.0 - 0.4 * k, y + 0.3, 0), (-6.0 - 0.4 * k, y - 0.3, 0), 0.12, OLYMP_LINE)
    a, b = 13.0, 6.6
    line = 0.16
    box = [(-a, -b), (a, -b), (a, b), (-a, b)]
    for q0, q1 in zip(box, [*box[1:], box[0]], strict=True):
        _fg_rod(p, (*q0, 0), (*q1, 0), line, OLYMP_LINE)
    _fg_rod(p, (0, -b, 0), (0, b, 0), line, OLYMP_LINE)
    circle = [(2.4 * math.cos(t), 2.4 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)]
    for q0, q1 in pairwise(circle):
        _fg_rod(p, (*q0, 0), (*q1, 0), line, OLYMP_LINE)
    for side in (-1, 1):
        area = [
            (side * a, -4.0),
            (side * (a - 4.2), -4.0),
            (side * (a - 4.2), 4.0),
            (side * a, 4.0),
        ]
        for q0, q1 in pairwise(area):
            _fg_rod(p, (*q0, 0), (*q1, 0), line, OLYMP_LINE)
        small = [
            (side * a, -1.8),
            (side * (a - 1.5), -1.8),
            (side * (a - 1.5), 1.8),
            (side * a, 1.8),
        ]
        for q0, q1 in pairwise(small):
            _fg_rod(p, (*q0, 0), (*q1, 0), line, OLYMP_LINE)
        _fg_dot(p, (side * (a - 3.0), 0, 0), 0.14, OLYMP_LINE)
    _fg_flat(p, [(-16.2, -1.3), (-14.9, -1.3), (-14.9, 1.3), (-16.2, 1.3)], (226, 208, 150))
    _fg_flat(
        p,
        [(15.6 + 0.8 * math.cos(t), 0.8 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16)],
        (204, 200, 190),
    )
    _fg_flat(
        p,
        [(15.6 + 0.65 * math.cos(t), 0.65 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16)],
        (176, 170, 160),
    )


def _olymp_goal(p: Painter, x: float, side: int) -> None:
    """A goal of white posts and a crossbar with its net running back from them."""
    net = (226, 226, 222)
    half, high, back = 1.9, 1.8, 1.2
    for y in (-half, half):
        _fg_rod(p, (x + side * back, y, 0), (x + side * back * 0.4, y, high), 0.06, net)
        _fg_rod(p, (x + side * back * 0.4, y, high), (x, y, high), 0.06, net)
    for k in range(9):
        y = -half + 2 * half * k / 8
        _fg_rod(p, (x, y, high), (x + side * back * 0.4, y, high), 0.04, net)
        _fg_rod(p, (x + side * back * 0.4, y, high), (x + side * back, y, 0), 0.04, net)
    for k in range(4):
        z = high * k / 4
        _fg_rod(
            p,
            (x + side * back * (1 - 0.6 * z / high), -half, z),
            (x + side * back * (1 - 0.6 * z / high), half, z),
            0.04,
            net,
        )
    for y in (-half, half):
        _fg_rod(p, (x, y, 0), (x, y, high), 0.14, (250, 250, 248))
    _fg_rod(p, (x, -half, high), (x, half, high), 0.14, (250, 250, 248))


def _olymp_runner(
    p: Painter, x: float, y: float, vest: RGB, stride: float, rng: random.Random
) -> None:
    """An athlete running to the left in a white vest and coloured shorts, mid stride."""
    skin = rng.choice(OLYMP_SKIN)
    hip = (x, y, 0.95)
    for k, (dx, dz) in enumerate(((stride, 0.0), (-stride * 0.9, 0.25))):
        knee = (x + dx * 0.5 - 0.12 * k, y + 0.05 * (1 - 2 * k), 0.5 + dz * 0.4)
        foot = (x + dx, y + 0.05 * (1 - 2 * k), dz)
        tone = skin if k == 0 else shade(skin, 0.8)
        _fg_rod(p, hip, knee, 0.15, tone)
        _fg_rod(p, knee, foot, 0.13, tone)
    _fg_rod(p, (x + 0.05, y, 0.85), (x - 0.05, y, 1.05), 0.36, vest)
    _fg_rod(p, (x - 0.02, y, 1.05), (x - 0.12, y, 1.5), 0.4, (246, 244, 238))
    _fg_rod(p, (x - 0.1, y, 1.42), (x + 0.25, y, 1.15), 0.12, skin)
    _fg_rod(p, (x - 0.12, y, 1.42), (x - 0.45, y, 1.2), 0.12, shade(skin, 0.85))
    _fg_dot(p, (x - 0.16, y, 1.68), 0.15, skin)
    _fg_dot(p, (x - 0.14, y, 1.77), 0.11, (60, 44, 34))


def _olymp_official(p: Painter, x: float, y: float, rng: random.Random) -> None:
    """A judge in a dark coat and a white cap."""
    coat = rng.choice(((40, 44, 60), (60, 54, 50), (236, 232, 220)))
    _fg_rod(p, (x, y, 0), (x, y, 0.85), 0.32, (50, 50, 56))
    _fg_rod(p, (x, y, 0.8), (x, y, 1.48), 0.46, coat)
    _fg_dot(p, (x, y, 1.62), 0.15, rng.choice(OLYMP_SKIN))
    _fg_dot(p, (x, y, 1.76), 0.14, (244, 242, 234))


def _olymp_seated(p: Painter, q: P3, rng: random.Random, dim: float) -> None:
    """A spectator sitting at `q`, or standing to cheer: a coat of some colour, a face and now
    and then a hat."""
    x, y, z = q
    coat = shade(rng.choice(OLYMP_CROWD), dim * rng.uniform(0.9, 1.06))
    up = 0.25 if rng.random() < 0.12 else 0.0
    w = rng.uniform(0.21, 0.26)
    p.polygon(
        [
            _fg_at(x - w, y, z + 0.3 + up),
            _fg_at(x + w, y, z + 0.3 + up),
            _fg_at(x + w * 0.85, y, z + 0.9 + up),
            _fg_at(x - w * 0.85, y, z + 0.9 + up),
        ],
        coat,
    )
    _fg_dot(p, (x, y, z + 1.08 + up), 0.15, shade(rng.choice(OLYMP_SKIN), dim))
    if rng.random() < 0.35:
        hat = shade(rng.choice(OLYMP_HATS), dim)
        hx, hy = _fg_at(x, y, z + 1.2 + up)
        p.blob(hx - 0.2 * M, hy - 0.06 * M, hx + 0.2 * M, hy + 0.06 * M, hat)
        p.blob(hx - 0.12 * M, hy - 0.14 * M, hx + 0.12 * M, hy + 0.02 * M, hat)
    if up and rng.random() < 0.5:
        _fg_rod(p, (x + w * 0.8, y, z + 0.85 + up), (x + w + 0.15, y, z + 1.5 + up), 0.09, coat)


def _olymp_row(
    p: Painter,
    a: tuple[float, float],
    b: tuple[float, float],
    row: int,
    far: bool,
    rng: random.Random,
    roofed: bool,
) -> None:
    """One row of the stands between the places `a` and `b`: its stone tread, the riser before
    it and the spectators packed along it."""
    r0, r1 = OLYMP_STAND + row * OLYMP_ROW, OLYMP_STAND + (row + 1) * OLYMP_ROW
    za, zb = _olymp_z(a, row), _olymp_z(b, row)
    dim = 0.66 if roofed else 1.0
    tread = [_olymp_pt(a, r0, za), _olymp_pt(b, r0, zb), _olymp_pt(b, r1, zb), _olymp_pt(a, r1, za)]
    _fg_face(p, tread, shade(OLYMP_TREAD, dim))
    if far:
        low_a = _olymp_z(a, row - 1) if row else 0.0
        low_b = _olymp_z(b, row - 1) if row else 0.0
        riser = [
            _olymp_pt(a, r0, low_a),
            _olymp_pt(b, r0, low_b),
            _olymp_pt(b, r0, zb),
            _olymp_pt(a, r0, za),
        ]
        _fg_face(p, riser, shade(OLYMP_RISER if row else OLYMP_STONE, dim))
        if row == 0:
            _fg_rod(
                p,
                _olymp_pt(a, r0 - 0.02, za),
                _olymp_pt(b, r0 - 0.02, zb),
                0.1,
                shade(OLYMP_STONE, 1.06),
            )
    mid = (r0 + r1) / 2 - 0.05
    pa, pb = _olymp_pt(a, mid, za), _olymp_pt(b, mid, zb)
    count = max(1, round(math.dist(pa[:2], pb[:2]) / 0.52))
    for k in range(count):
        if rng.random() < 0.07:
            continue
        t = (k + rng.uniform(0.3, 0.7)) / count
        q = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t, za + (zb - za) * t)
        _olymp_seated(p, q, rng, dim)


def _olymp_parapet(
    p: Painter, a: tuple[float, float], b: tuple[float, float], rng: random.Random, far: bool
) -> None:
    """The walk round the top of the bowl behind the last row, with people standing along it,
    and the stone parapet closing it."""
    za, zb = _olymp_z(a, OLYMP_ROWS), _olymp_z(b, OLYMP_ROWS)
    r0, r1 = OLYMP_WALK, OLYMP_OUT - 0.45
    if far:
        low_a, low_b = _olymp_z(a, OLYMP_ROWS - 1), _olymp_z(b, OLYMP_ROWS - 1)
        _fg_face(
            p,
            [
                _olymp_pt(a, r0, low_a),
                _olymp_pt(b, r0, low_b),
                _olymp_pt(b, r0, zb),
                _olymp_pt(a, r0, za),
            ],
            OLYMP_RISER,
        )
    _fg_face(
        p,
        [_olymp_pt(a, r0, za), _olymp_pt(b, r0, zb), _olymp_pt(b, r1, zb), _olymp_pt(a, r1, za)],
        OLYMP_TREAD,
    )
    ta, tb = _olymp_top(a), _olymp_top(b)
    inner = [_olymp_pt(a, r1, za), _olymp_pt(b, r1, zb), _olymp_pt(b, r1, tb), _olymp_pt(a, r1, ta)]
    if far:
        _fg_face(p, inner, OLYMP_STONE)
    pa, pb = _olymp_pt(a, (r0 + r1) / 2, za), _olymp_pt(b, (r0 + r1) / 2, zb)
    count = max(1, round(math.dist(pa[:2], pb[:2]) / 0.9))
    for k in range(count):
        if rng.random() < 0.4:
            continue
        t = (k + rng.uniform(0.2, 0.8)) / count
        q = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t, za + (zb - za) * t - 0.3)
        _olymp_seated(p, (q[0], q[1], q[2] + 0.35), rng, 1.0)
    top = [
        _olymp_pt(a, r1, ta),
        _olymp_pt(b, r1, tb),
        _olymp_pt(b, OLYMP_OUT + 0.15, tb),
        _olymp_pt(a, OLYMP_OUT + 0.15, ta),
    ]
    _fg_face(p, top, shade(OLYMP_STONE, 1.04))


def _olymp_facade(p: Painter, a: tuple[float, float], b: tuple[float, float], k: int) -> None:
    """A bay of the outer wall of brick between the places `a` and `b`: a granite plinth, an
    arched way in under a stone string course, a pair of windows over it where the wall is tall,
    stone pilasters at its ends and a cornice under the parapet."""
    r = OLYMP_OUT
    ta, tb = _olymp_top(a), _olymp_top(b)
    wall = [_olymp_pt(a, r, 0), _olymp_pt(b, r, 0), _olymp_pt(b, r, tb), _olymp_pt(a, r, ta)]
    out = (*_olymp_out(a, b), 0.0)
    if out[1] * FG_EYE[1] <= 0.02:
        return
    _fg_face(p, wall, OLYMP_BRICK, inside=(0, 0, 3))

    def on(t: float, z: float, o: float = 0.0) -> P3:
        pa, pb = _olymp_pt(a, r + o, 0), _olymp_pt(b, r + o, 0)
        return pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t, z

    def band(z0: float, z1: float, colour: RGB, o: float = 0.04) -> None:
        _fg_face(
            p, [on(0, z0, o), on(1, z0, o), on(1, z1, o), on(0, z1, o)], colour, inside=(0, 0, 3)
        )

    top = min(ta, tb)
    band(0.0, 0.8, OLYMP_GRANITE)
    arch_top = min(3.6, top - 1.6)
    spring = arch_top - 0.9
    arch = [on(0.28, 0.0, 0.05), on(0.72, 0.0, 0.05)]
    for s in np.linspace(0, math.pi, 9):
        arch.append(on(0.5 + 0.22 * math.cos(s), spring + 0.9 * math.sin(s), 0.05))
    _fg_face(p, arch, OLYMP_DOOR)
    ring = [
        on(0.5 + 0.26 * math.cos(s), spring + 1.15 * math.sin(s), 0.06)
        for s in np.linspace(0, math.pi, 9)
    ]
    for q0, q1 in pairwise(ring):
        _fg_rod(p, q0, q1, 0.28, shade(OLYMP_STONE, _fg_tone((255, 255, 255), out)[0] / 255))
    _fg_rod(p, on(0.5, spring + 0.95, 0.07), on(0.5, spring + 1.3, 0.07), 0.3, OLYMP_STONE)
    band(arch_top + 0.4, arch_top + 0.7, OLYMP_STONE)
    if top - arch_top > 2.6:
        for t in (0.36, 0.64):
            w0, w1 = arch_top + 1.2, min(top - 1.3, arch_top + 2.8)
            _fg_face(
                p,
                [
                    on(t - 0.06, w0, 0.05),
                    on(t + 0.06, w0, 0.05),
                    on(t + 0.06, w1, 0.05),
                    on(t - 0.06, w1, 0.05),
                ],
                (70, 74, 86),
            )
            _fg_rod(
                p, on(t - 0.08, w0 - 0.08, 0.07), on(t + 0.08, w0 - 0.08, 0.07), 0.14, OLYMP_STONE
            )
    for t in (0.0, 1.0):
        za = ta if t == 0 else tb
        _fg_rod(p, on(t, 0.8, 0.12), on(t, za - 1.1, 0.12), 0.5, OLYMP_STONE)
    _fg_face(
        p,
        [on(0, ta - 1.2, 0.1), on(1, tb - 1.2, 0.1), on(1, tb - 0.75, 0.1), on(0, ta - 0.75, 0.1)],
        OLYMP_STONE,
        inside=(0, 0, 3),
    )
    if k % 2 == 0:
        _fg_face(
            p,
            [
                on(0.3, ta - 0.65, 0.05),
                on(0.7, tb - 0.65, 0.05),
                on(0.7, tb - 0.2, 0.05),
                on(0.3, ta - 0.2, 0.05),
            ],
            shade(OLYMP_BRICK, 0.8),
        )


def _olymp_pennant(
    p: Painter, foot: P3, high: float, colours: tuple[RGB, RGB], long: float = 1.7
) -> None:
    """A white flagpole `high` metres tall with a swallow-tailed pennant streaming to the right
    in the wind, its band at the hoist in a second colour."""
    x, y, z = foot
    _fg_rod(p, (x, y, z), (x, y, z + high), 0.11, (238, 236, 230))
    _fg_dot(p, (x, y, z + high + 0.08), 0.1, (226, 190, 90))
    top, drop = z + high - 0.1, 0.9
    body, band = colours
    tail = [
        _fg_at(x + 0.05, y, top),
        _fg_at(x + long, y, top - 0.15),
        _fg_at(x + long * 0.8, y, top - drop * 0.5),
        _fg_at(x + long, y, top - drop - 0.1),
        _fg_at(x + 0.05, y, top - drop),
    ]
    p.polygon(tail, body)
    p.polygon(
        [tail[0], _fg_at(x + 0.4, y, top - 0.03), _fg_at(x + 0.4, y, top - drop + 0.03), tail[4]],
        band,
    )
    p.line([tail[0], tail[1]], shade(body, 1.12))


def _olymp_rim_flags(p: Painter, stations: Sequence[tuple[float, float]], far: bool) -> None:
    """Flagpoles standing round the parapet, each with a pennant of its own colours."""
    for k, st in enumerate(stations):
        if (math.sin(st[1]) < 0) != far or k % 2:
            continue
        if far and abs(st[0]) < OLYMP_S - 0.1 and math.sin(st[1]) < -0.99:
            continue
        foot = _olymp_pt(st, OLYMP_OUT - 0.2, _olymp_top(st))
        _olymp_pennant(p, foot, 3.4, OLYMP_PENNANTS[(k // 2) % len(OLYMP_PENNANTS)], 1.4)


def _olymp_grandstand(p: Painter) -> None:
    """The main grandstand along the far straight: a roof of green copper on slender iron
    columns, its stone fascia lined with dentils, the royal tribune in the middle under a
    pediment with a gilt wreath, and flags along the back of the roof."""
    x0, x1 = -11.6, 11.6
    front, back = -14.3, -20.4
    low, high = 11.6, 13.4
    back_wall = [(x0, -19.5, 7.0), (x1, -19.5, 7.0), (x1, -19.5, high), (x0, -19.5, high)]
    _fg_face(p, back_wall, shade(OLYMP_BRICK, 0.62))
    for x in np.arange(x0 + 1.2, x1, 2.2):
        _fg_face(
            p,
            [
                (x - 0.5, -19.45, 9.8),
                (x + 0.5, -19.45, 9.8),
                (x + 0.5, -19.45, 11.0),
                (x - 0.5, -19.45, 11.0),
            ],
            (54, 58, 70),
        )
    for x in np.arange(x0 + 0.6, x1, 3.8):
        z = _olymp_z((x, -math.pi / 2), (abs(front) + 0.3 - OLYMP_STAND) / OLYMP_ROW)
        _fg_rod(p, (x, front + 0.3, z), (x, front + 0.3, low), 0.22, (64, 70, 74))
        _fg_rod(
            p, (x, front + 0.3, low - 0.5), (x + 0.9, front + 0.3, low - 0.05), 0.09, (64, 70, 74)
        )
        _fg_rod(
            p, (x, front + 0.3, low - 0.5), (x - 0.9, front + 0.3, low - 0.05), 0.09, (64, 70, 74)
        )
    roof = [(x0, front, low), (x1, front, low), (x1, back, high), (x0, back, high)]
    _fg_face(p, roof, OLYMP_COPPER)
    for x in np.arange(x0 + 0.8, x1, 0.8):
        _fg_rod(p, (x, front, low + 0.02), (x, back, high + 0.02), 0.06, shade(OLYMP_COPPER, 0.86))
    fascia = [
        (x0, front, low - 0.8),
        (x1, front, low - 0.8),
        (x1, front, low + 0.15),
        (x0, front, low + 0.15),
    ]
    _fg_face(p, fascia, OLYMP_STONE)
    for x in np.arange(x0 + 0.25, x1, 0.5):
        _fg_rod(
            p,
            (x, front + 0.02, low - 0.62),
            (x, front + 0.02, low - 0.38),
            0.18,
            shade(OLYMP_STONE, 0.78),
        )
    _fg_rod(
        p,
        (x0, front + 0.03, low + 0.15),
        (x1, front + 0.03, low + 0.15),
        0.16,
        shade(OLYMP_STONE, 1.08),
    )
    _fg_face(
        p, [(-3.2, front, low + 0.15), (3.2, front, low + 0.15), (0, front, low + 2.4)], OLYMP_STONE
    )
    _fg_face(
        p,
        [
            (-3.2, front, low + 0.15),
            (0, front, low + 2.4),
            (0, front - 2.6, low + 2.8),
            (-3.2, front - 2.6, low + 0.6),
        ],
        shade(OLYMP_COPPER, 1.05),
    )
    _fg_face(
        p,
        [
            (3.2, front, low + 0.15),
            (0, front, low + 2.4),
            (0, front - 2.6, low + 2.8),
            (3.2, front - 2.6, low + 0.6),
        ],
        OLYMP_COPPER,
    )
    for q0, q1 in (
        ((-3.3, front + 0.04, low + 0.1), (0, front + 0.04, low + 2.45)),
        ((0, front + 0.04, low + 2.45), (3.3, front + 0.04, low + 0.1)),
    ):
        _fg_rod(p, q0, q1, 0.2, shade(OLYMP_STONE, 1.08))
    wreath = [
        (0.55 * math.cos(t), front + 0.06, low + 0.95 + 0.42 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 13)
    ]
    for q0, q1 in pairwise(wreath):
        _fg_rod(p, q0, q1, 0.16, (222, 182, 84))
    for x in np.arange(x0 + 1.0, x1, 3.2):
        k = int((x - x0) / 3.2)
        _olymp_pennant(
            p, (x, back + 0.4, high), 4.4, OLYMP_PENNANTS[(k + 3) % len(OLYMP_PENNANTS)], 1.9
        )


def _olymp_floodlight(p: Painter, x: float, y: float, aim: float) -> None:
    """A floodlight tower: four steel legs braced in a lattice tapering up to a gallery with a
    frame of lamps turned to the arena."""
    high = 24.0
    legs = []
    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        legs.append(((x + dx * 1.2, y + dy * 1.2, 0.0), (x + dx * 0.4, y + dy * 0.4, high)))
    order = sorted(range(4), key=lambda i: legs[i][0][1])

    def at(i: int, t: float) -> P3:
        (ax, ay, az), (bx, by, bz) = legs[i]
        return ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t

    steel = OLYMP_STEEL
    levels = [k / 9 for k in range(10)]
    for i in order:
        j = (i + 1) % 4
        for t0, t1 in pairwise(levels):
            _fg_rod(p, at(i, t0), at(j, t1), 0.07, shade(steel, 0.9))
            _fg_rod(p, at(i, t1), at(i, t1) if i == j else at(j, t1), 0.07, steel)
    for i in order:
        _fg_rod(p, *legs[i], 0.2, shade(steel, 1.1 if legs[i][0][0] < x else 0.85))
    ca, sa = math.cos(aim), math.sin(aim)
    _fg_box(p, x - 1.0, x + 1.0, y - 1.0, y + 1.0, high, high + 0.4, (110, 116, 124))
    w, h = 3.4, 2.6
    base = high + 0.8
    frame = [
        (x - sa * w / 2 + ca * 0.4, y + ca * w / 2 + sa * 0.4, base),
        (x + sa * w / 2 + ca * 0.4, y - ca * w / 2 + sa * 0.4, base),
        (x + sa * w / 2 + ca * 0.9, y - ca * w / 2 + sa * 0.9, base + h),
        (x - sa * w / 2 + ca * 0.9, y + ca * w / 2 + sa * 0.9, base + h),
    ]
    _fg_face(p, frame, (70, 74, 82))
    for r in range(3):
        for c in range(4):
            u, v = (c + 0.5) / 4, (r + 0.5) / 3
            lo = [frame[0][i] + (frame[1][i] - frame[0][i]) * u for i in range(3)]
            hi = [frame[3][i] + (frame[2][i] - frame[3][i]) * u for i in range(3)]
            q = tuple(lo[i] + (hi[i] - lo[i]) * v for i in range(3))
            _fg_dot(p, (q[0] - ca * 0.05, q[1] - sa * 0.05, q[2]), 0.3, (250, 244, 214))
    _fg_rod(p, (x, y, high), (x + ca * 0.6, y + sa * 0.6, base), 0.12, steel)


def _olymp_scoreboard(p: Painter, st: tuple[float, float]) -> None:
    """The great results board on the rim: a dark board in a stone frame on steel legs, lines of
    lit lamps for the results and a clock on top."""
    cx, cy, z = _olymp_pt(st, OLYMP_OUT - 1.4, _olymp_top(st) - 1.1)
    turn = st[1] + math.pi / 2
    ca, sa = math.cos(turn), math.sin(turn)
    w, z0, z1 = 9.0, z + 3.0, z + 8.2

    def at(s: float, h: float, o: float = 0.0) -> P3:
        return cx + ca * s - math.cos(st[1]) * o, cy + sa * s - math.sin(st[1]) * o, h

    for s in (-w * 0.35, w * 0.35):
        _fg_rod(p, at(s, z), at(s, z0), 0.35, OLYMP_STEEL)
        _fg_rod(p, at(s - 0.8, z), at(s, z0 - 0.4), 0.14, OLYMP_STEEL)
        _fg_rod(p, at(s + 0.8, z), at(s, z0 - 0.4), 0.14, OLYMP_STEEL)
    _fg_solid(
        p,
        [at(-w / 2, z0, 0.0), at(w / 2, z0, 0.0), at(w / 2, z0, 0.7), at(-w / 2, z0, 0.7)],
        [at(-w / 2, z1, 0.0), at(w / 2, z1, 0.0), at(w / 2, z1, 0.7), at(-w / 2, z1, 0.7)],
        OLYMP_STONE,
    )
    _fg_face(
        p,
        [
            at(-w / 2 + 0.35, z0 + 0.35, 0.72),
            at(w / 2 - 0.35, z0 + 0.35, 0.72),
            at(w / 2 - 0.35, z1 - 0.35, 0.72),
            at(-w / 2 + 0.35, z1 - 0.35, 0.72),
        ],
        (34, 40, 38),
    )
    rng = random.Random(36)
    for line in range(6):
        h = z1 - 0.8 - line * 0.65
        s = -w / 2 + 0.8
        while s < w / 2 - 0.9:
            long = rng.choice((0.3, 0.5, 0.8, 1.2))
            if rng.random() < 0.8:
                colour = (250, 236, 160) if line == 0 else (236, 236, 226)
                _fg_rod(p, at(s, h, 0.74), at(min(s + long, w / 2 - 0.9), h, 0.74), 0.22, colour)
            s += long + 0.3
    _fg_cyl(p, at(0, z1, 0.35), at(0, z1 + 0.5, 0.35), 0.5, OLYMP_STONE, steps=10)
    clock = at(0, z1 + 1.5, 0.75)
    _fg_dot(p, clock, 1.05, OLYMP_STONE)
    _fg_dot(p, clock, 0.85, (244, 240, 228))
    _fg_rod(p, clock, (clock[0], clock[1], clock[2] + 0.6), 0.09, (30, 30, 34))
    _fg_rod(
        p, clock, (clock[0] + ca * 0.4, clock[1] + sa * 0.4, clock[2] + 0.1), 0.09, (30, 30, 34)
    )


def _olymp_tower(p: Painter, st: tuple[float, float]) -> None:
    """The marathon gate: a tall square tower of brick on a granite base, its great arched gate
    for the runners coming in from the road, stone quoins, an open belvedere of arches under a
    cornice, and on its roof a stepped stone pedestal carrying the bronze cauldron with the
    Olympic flame burning in it."""
    cx, cy, _ = _olymp_pt(st, OLYMP_OUT + 0.4)
    h = 3.2
    high = 21.0
    heading = st[1] + math.pi / 2
    ca, sa = math.cos(heading), math.sin(heading)
    oa, ob = math.cos(st[1]), math.sin(st[1])

    def at(s: float, o: float, z: float) -> P3:
        return cx + ca * s + oa * o, cy + sa * s + ob * o, z

    def block(half: float, z0: float, z1: float, colour: RGB, top: RGB | None = None) -> None:
        ring = [(-half, -half), (half, -half), (half, half), (-half, half)]
        _fg_solid(p, [at(s, o, z0) for s, o in ring], [at(s, o, z1) for s, o in ring], colour, top)

    def front(t: float, z: float, d: float = 0.05) -> P3:
        return at(h - 2 * h * t, h + d, z)

    def side(t: float, z: float, d: float = 0.05) -> P3:
        return at(-h - d, h - 2 * h * t, z)

    def patch(
        on: Callable[..., P3],
        t0: float,
        t1: float,
        z0: float,
        z1: float,
        colour: RGB,
        d: float = 0.05,
    ) -> None:
        _fg_face(p, [on(t0, z0, d), on(t1, z0, d), on(t1, z1, d), on(t0, z1, d)], colour)

    def arch(
        on: Callable[..., P3],
        t: float,
        half: float,
        z0: float,
        spring: float,
        rise: float,
        colour: RGB,
        d: float = 0.05,
    ) -> None:
        points = [on(t - half, z0, d), on(t + half, z0, d)]
        points += [
            on(t + half * math.cos(s), spring + rise * math.sin(s), d)
            for s in np.linspace(0, math.pi, 11)
        ]
        _fg_face(p, points, colour)

    block(h + 0.3, 0.0, 1.6, OLYMP_GRANITE)
    block(h, 1.6, high, OLYMP_BRICK)
    for on in (front, side):
        for k, z in enumerate(np.arange(1.6, high - 1.2, 0.9)):
            wide = 0.12 if k % 2 else 0.08
            patch(on, 0.0, wide, z, z + 0.9, OLYMP_STONE, 0.06)
            patch(on, 1.0 - wide, 1.0, z, z + 0.9, OLYMP_STONE, 0.06)
        patch(on, 0.0, 1.0, 15.4, 16.0, OLYMP_STONE, 0.07)
        for k in range(3):
            t0 = 0.2 + k * 0.3
            arch(on, t0, 0.1, 16.5, 18.4, 0.55, (40, 34, 36))
            patch(on, t0 - 0.13, t0 + 0.13, 16.3, 16.55, OLYMP_STONE, 0.08)
    arch(front, 0.5, 0.3, 1.6, 6.0, 1.9, OLYMP_DOOR)
    ring = [
        front(0.5 + 0.36 * math.cos(s), 6.0 + 2.35 * math.sin(s), 0.08)
        for s in np.linspace(0, math.pi, 11)
    ]
    for q0, q1 in pairwise(ring):
        _fg_rod(p, q0, q1, 0.5, OLYMP_STONE)
    _fg_rod(p, front(0.5, 7.9, 0.1), front(0.5, 8.7, 0.1), 0.7, (236, 226, 204))
    patch(front, 0.15, 0.85, 10.4, 12.8, OLYMP_STONE, 0.06)
    wreath = [
        front(0.5 + 0.11 * math.cos(t), 11.6 + 0.66 * math.sin(t), 0.09)
        for t in np.linspace(0, 2 * math.pi, 15)
    ]
    for q0, q1 in pairwise(wreath):
        _fg_rod(p, q0, q1, 0.16, (214, 176, 80))
    for t in (0.3, 0.7):
        patch(side, t - 0.06, t + 0.06, 3.6, 6.2, (64, 66, 78))
        patch(side, t - 0.06, t + 0.06, 9.0, 13.4, (64, 66, 78))
    block(h + 0.4, high - 1.2, high - 0.5, OLYMP_STONE)
    block(h + 0.2, high - 0.5, high, OLYMP_STONE, shade(OLYMP_STONE, 1.05))
    block(2.0, high, high + 0.8, OLYMP_GRANITE)
    block(1.5, high + 0.8, high + 1.6, OLYMP_GRANITE)
    block(1.0, high + 1.6, high + 3.4, OLYMP_STONE)
    block(1.25, high + 3.4, high + 3.8, OLYMP_GRANITE)
    top = high + 3.8
    _fg_turned(
        p,
        cx,
        cy,
        [
            (top, 0.6),
            (top + 0.4, 0.6),
            (top + 1.0, 1.5),
            (top + 1.8, 2.4),
            (top + 2.3, 2.75),
            (top + 2.5, 2.6),
        ],
        OLYMP_BRONZE,
        cap=(64, 34, 22),
        steps=20,
        gloss=0.35,
    )
    for k, a in enumerate(np.linspace(0, 2 * math.pi, 15)[:-1]):
        if math.sin(a) > -0.2:
            q = (cx + 2.7 * math.cos(a), cy + 2.7 * math.sin(a), top + 2.4)
            _fg_dot(p, q, 0.13, (204, 160, 90) if k % 2 else (118, 80, 42))
    _olymp_flame(p, cx, cy, top + 2.3)


def _olymp_flame(p: Painter, x: float, y: float, z: float) -> None:
    """The Olympic flame: tongues of fire rising from the cauldron, deep orange outside, yellow
    and white hot at the heart, with a wisp of smoke."""
    sx, sy = _fg_at(x, y, z)
    m = M * 1.3
    p.soft([(sx - 3.4 * m, sy - 6.0 * m, sx + 3.4 * m, sy + 0.8 * m)], (255, 170, 60), 0.35, 1.2)
    smoke = [
        (sx + 0.8 * m, sy - 7.0 * m, 1.4),
        (sx + 2.0 * m, sy - 9.0 * m, 1.8),
        (sx + 3.6 * m, sy - 10.6 * m, 2.0),
    ]
    for cx, cy, r in smoke:
        p.blob(cx - r * m, cy - r * 0.7 * m, cx + r * m, cy + r * 0.7 * m, (120, 116, 112), 70)
    layers = (
        ((226, 96, 30), 2.0, 5.6, (-1.4, -0.5, 0.4, 1.3)),
        ((246, 150, 40), 1.55, 4.4, (-0.9, 0.0, 0.8)),
        ((252, 206, 80), 1.05, 3.2, (-0.4, 0.4)),
        ((255, 244, 190), 0.55, 1.9, (0.0,)),
    )
    for colour, half, high, tips in layers:
        outline = [(sx - half * m, sy + 0.2 * m)]
        for k, t in enumerate(tips):
            peak = high * (1 - 0.25 * abs(t) / max(half, 0.1)) * (1.0 if k % 2 == 0 else 0.85)
            lean = 0.25 * peak
            outline.append((sx + (t - 0.22) * m, sy - peak * 0.55 * m))
            outline.append((sx + (t + lean * 0.3) * m, sy - peak * m))
            outline.append((sx + (t + 0.25) * m, sy - peak * 0.55 * m))
        outline.append((sx + half * m, sy + 0.2 * m))
        p.polygon(outline, colour)


def _olymp_entrance(p: Painter) -> None:
    """The grand entrance in the middle of the front: a pavilion of brick and stone standing out
    of the arcade, three tall arched gates between four great stone columns, an entablature and
    an attic with a gilt wreath, bronze horsemen on plinths either side and flags over it."""
    y = OLYMP_OUT + 2.4
    x0, x1 = -6.4, 6.4
    high = 9.2
    _fg_box(p, x0, x1, OLYMP_OUT - 1.5, y, 0.0, high, OLYMP_BRICK, shade(OLYMP_STONE, 1.02))
    mid = (OLYMP_OUT - 1.5 + y) / 2
    eave = [
        (x0 - 0.2, OLYMP_OUT - 1.7, high),
        (x1 + 0.2, OLYMP_OUT - 1.7, high),
        (x1 + 0.2, y + 0.2, high),
        (x0 - 0.2, y + 0.2, high),
    ]
    ridge = [
        (x0 + 1.8, mid, high + 1.5),
        (x1 - 1.8, mid, high + 1.5),
        (x1 - 1.8, mid, high + 1.5),
        (x0 + 1.8, mid, high + 1.5),
    ]
    _fg_solid(p, eave, ridge, OLYMP_COPPER, edge=0.8)
    _fg_box(p, x0 - 0.2, x1 + 0.2, y - 0.2, y + 0.3, 0.0, 0.9, OLYMP_GRANITE)
    for steps in range(3):
        _fg_box(
            p,
            -4.6,
            4.6,
            y + 0.3 + steps * 0.5,
            y + 0.8 + steps * 0.5,
            0.0,
            0.6 - steps * 0.2,
            OLYMP_GRANITE,
        )
    for cx, half, top in ((-3.6, 1.1, 5.6), (0.0, 1.5, 6.6), (3.6, 1.1, 5.6)):
        arch = [(cx - half, y + 0.02, 0.9), (cx + half, y + 0.02, 0.9)]
        arch += [
            (cx + half * math.cos(s), y + 0.02, top - half + half * math.sin(s))
            for s in np.linspace(0, math.pi, 11)
        ]
        _fg_face(p, arch, OLYMP_DOOR)
        ring = [
            (cx + (half + 0.25) * math.cos(s), y + 0.04, top - half + (half + 0.25) * math.sin(s))
            for s in np.linspace(0, math.pi, 11)
        ]
        for q0, q1 in pairwise(ring):
            _fg_rod(p, q0, q1, 0.3, OLYMP_STONE)
    for cx in (-5.5, -1.85, 1.85, 5.5):
        _fg_cyl(p, (cx, y + 0.45, 0.9), (cx, y + 0.45, 7.2), 0.42, OLYMP_STONE, steps=12)
        _fg_box(p, cx - 0.55, cx + 0.55, y - 0.1, y + 1.0, 7.1, 7.5, OLYMP_STONE)
    _fg_box(
        p, x0 - 0.15, x1 + 0.15, y - 0.2, y + 1.1, 7.5, 8.3, OLYMP_STONE, shade(OLYMP_STONE, 1.05)
    )
    for x in np.arange(x0, x1, 0.55):
        _fg_rod(p, (x, y + 1.12, 7.6), (x, y + 1.12, 7.8), 0.16, shade(OLYMP_STONE, 0.78))
    _fg_box(p, -3.8, 3.8, y - 0.6, y + 0.4, 8.3, 10.6, OLYMP_STONE, shade(OLYMP_STONE, 1.05))
    wreath = [
        (0.8 * math.cos(t), y + 0.42, 9.45 + 0.7 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 15)
    ]
    for q0, q1 in pairwise(wreath):
        _fg_rod(p, q0, q1, 0.2, (224, 184, 86))
    for cx in (-3.0, 3.0):
        _fg_rod(
            p, (cx - 1.4, y + 0.42, 9.45), (cx + 1.4, y + 0.42, 9.45), 0.12, shade(OLYMP_STONE, 0.8)
        )
    for k, cx in enumerate((-2.6, 0.0, 2.6)):
        _olymp_pennant(
            p,
            (cx, y - 0.1, 10.6),
            5.2 if cx == 0 else 4.2,
            OLYMP_PENNANTS[(k * 3 + 1) % len(OLYMP_PENNANTS)],
            2.2,
        )
    for cx in (-8.6, 8.6):
        _olymp_rider(p, cx, y + 0.6)


def _olymp_rider(p: Painter, x: float, y: float) -> None:
    """A bronze horseman on a granite plinth: the sculptures guarding the entrance."""
    _fg_box(
        p, x - 1.3, x + 1.3, y - 1.0, y + 1.0, 0.0, 2.4, OLYMP_GRANITE, shade(OLYMP_GRANITE, 1.08)
    )
    _fg_box(p, x - 1.45, x + 1.45, y - 1.15, y + 1.15, 2.2, 2.5, OLYMP_STONE)
    bronze = (76, 84, 70)
    z = 2.5
    _fg_rod(p, (x - 0.8, y, z), (x - 0.7, y, z + 1.1), 0.22, bronze)
    _fg_rod(p, (x + 0.7, y, z), (x + 0.9, y, z + 1.3), 0.22, shade(bronze, 0.85))
    _fg_rod(p, (x + 0.9, y, z + 1.3), (x + 1.3, y, z + 0.8), 0.2, bronze)
    _fg_rod(p, (x - 0.8, y, z + 1.4), (x + 0.8, y, z + 1.6), 0.8, bronze)
    _fg_rod(p, (x + 0.7, y, z + 1.6), (x + 1.2, y, z + 2.5), 0.4, bronze)
    _fg_rod(p, (x + 1.2, y, z + 2.5), (x + 1.65, y, z + 2.35), 0.32, shade(bronze, 1.1))
    _fg_rod(p, (x - 0.85, y, z + 1.6), (x - 1.2, y, z + 1.0), 0.14, shade(bronze, 0.8))
    _fg_rod(p, (x, y, z + 1.8), (x - 0.05, y, z + 2.7), 0.36, shade(bronze, 1.1))
    _fg_dot(p, (x - 0.05, y, z + 2.95), 0.2, shade(bronze, 1.15))
    _fg_rod(p, (x + 0.05, y, z + 2.5), (x + 0.5, y, z + 3.4), 0.1, shade(bronze, 1.15))
    _fg_rod(p, (x + 0.12, y, z + 2.0), (x - 0.15, y, z + 1.4), 0.14, bronze)


def _olymp_visitor(p: Painter, x: float, y: float, rng: random.Random) -> None:
    """Someone come to the Games: a man in a dark or pale suit and a boater or a bowler, or a
    woman in a long summer dress and a wide hat, now and then under a parasol."""
    skin = rng.choice(OLYMP_SKIN)
    if rng.random() < 0.5:
        coat = rng.choice(
            ((40, 44, 60), (64, 58, 52), (232, 228, 214), (96, 98, 104), (122, 92, 64))
        )
        _fg_rod(p, (x - 0.1, y, 0), (x - 0.1, y, 0.86), 0.17, shade(coat, 0.8))
        _fg_rod(p, (x + 0.1, y, 0), (x + 0.1, y, 0.86), 0.17, shade(coat, 0.7))
        _fg_rod(p, (x, y, 0.8), (x, y, 1.5), 0.5, coat)
        _fg_dot(p, (x, y, 1.64), 0.14, skin)
        hat = rng.choice(((226, 204, 140), (40, 38, 38), (236, 214, 150)))
        hx, hy = _fg_at(x, y, 1.78)
        p.blob(hx - 0.24 * M, hy - 0.06 * M, hx + 0.24 * M, hy + 0.06 * M, hat)
        p.blob(hx - 0.14 * M, hy - 0.16 * M, hx + 0.14 * M, hy + 0.02 * M, hat)
        return
    dress = rng.choice(
        (
            (244, 240, 228),
            (226, 160, 170),
            (150, 180, 214),
            (236, 214, 150),
            (176, 200, 160),
            (200, 80, 72),
        )
    )
    p.polygon(
        [
            _fg_at(x - 0.34, y, 0),
            _fg_at(x + 0.34, y, 0),
            _fg_at(x + 0.18, y, 1.0),
            _fg_at(x - 0.18, y, 1.0),
        ],
        dress,
    )
    p.polygon(
        [
            _fg_at(x + 0.06, y, 0),
            _fg_at(x + 0.34, y, 0),
            _fg_at(x + 0.18, y, 1.0),
            _fg_at(x + 0.04, y, 1.0),
        ],
        shade(dress, 0.84),
    )
    _fg_rod(p, (x, y, 0.95), (x, y, 1.42), 0.36, dress)
    _fg_dot(p, (x, y, 1.56), 0.13, skin)
    hat = rng.choice(((244, 240, 228), (226, 204, 140), (190, 90, 90), (90, 110, 150)))
    hx, hy = _fg_at(x, y, 1.7)
    p.blob(hx - 0.32 * M, hy - 0.07 * M, hx + 0.32 * M, hy + 0.07 * M, hat)
    if rng.random() < 0.3:
        _fg_rod(p, (x + 0.2, y, 1.1), (x + 0.3, y, 2.2), 0.05, (90, 70, 50))
        px, py = _fg_at(x + 0.3, y, 2.25)
        shade_ = rng.choice(((246, 240, 230), (240, 200, 200), (200, 220, 240)))
        p.polygon(
            [(px - 0.75 * M, py + 0.3 * M), (px, py - 0.3 * M), (px + 0.75 * M, py + 0.3 * M)],
            shade_,
        )


def _olymp_plaza(p: Painter) -> list[XY]:
    """The flagstone plaza round the front of the bowl, kerbed along the cell's edges set in,
    with gravel walks round the back; its outline, for the shadows."""
    site = _fg_hex(0.6)
    front = _fg_clip([(-40, 2.0), (40, 2.0), (40, 40), (-40, 40)], site)
    _fg_lay(p, front, "flagstones", kerb=True, seed=12)
    for sign in (-1, 1):
        walk = _fg_clip(
            [(sign * 15, -40), (sign * 40, -40), (sign * 40, 4), (sign * 15, 4)], _fg_hex(1.0)
        )
        _fg_lay(p, walk, "gravel", seed=13 + sign)
    return _fg_hex(0.0)


def _olymp_plaza_life(p: Painter, rng: random.Random, behind: bool) -> None:
    """Flagpoles along the plaza's front edges and the crowd coming to the Games."""
    site = _fg_hex(2.0)
    poles = []
    for a, b in ((site[2], site[3]), (site[3], site[4])):
        for k in range(1, 6):
            t = k / 6
            poles.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    people = []
    spots = [(rng.uniform(-24, 24), rng.uniform(16, 31)) for _ in range(90)]
    for cx, cy, spread, count in (
        (0.0, 25.6, 3.4, 40),
        (-21.5, 19.0, 2.2, 14),
        (-11.0, 24.0, 2.6, 16),
        (12.0, 23.5, 3.0, 16),
    ):
        spots += [(rng.gauss(cx, spread), rng.gauss(cy, spread * 0.5)) for _ in range(count)]
    for x, y in spots:
        if not _fg_inside(x, y, 1.6):
            continue
        r = math.hypot(max(abs(x) - OLYMP_S, 0), y)
        tower = math.hypot(x + 22.2, y - 14.0) < 5.4
        if (
            r < OLYMP_OUT + 1.2
            or tower
            or (abs(x) < 6.8 and y < OLYMP_OUT + 4.4)
            or (abs(abs(x) - 8.6) < 1.7 and y < OLYMP_OUT + 2.8)
        ):
            continue
        people.append((x, y))
    things = [(y, 0, x) for x, y in poles] + [(y, 1, x) for x, y in people]
    for y, kind, x in sorted(things):
        if (y < 23.0) != behind:
            continue
        if kind == 0:
            k = int((x + 30) * 7) % len(OLYMP_PENNANTS)
            _olymp_pennant(p, (x, y, 0.0), 7.5, OLYMP_PENNANTS[k], 2.0)
        else:
            _olymp_visitor(p, x, y, rng)


def olympic_stadium() -> Sprite:
    """An Olympic stadium of the early Games filling its cell: an oval bowl of terraced stands
    packed with a colourful crowd round a cinder running track of four lanes and a striped turf
    pitch with goals, athletes racing for the finish below the main grandstand with its green
    copper roof and royal tribune; an arcaded outer wall of brick and stone with a grand
    entrance between columns and bronze horsemen; the towered marathon gate carrying the bronze
    cauldron with the Olympic flame; pennants round the rim, steel floodlight towers and a great
    results board; and a flagstone plaza with flags and the crowd coming to the Games."""
    rng = random.Random(1912)
    p = Painter(72, 84, (36, 52))
    ground = _olymp_plaza(p)
    stations = _olymp_stations()
    bowl = [(x, y, z) for x, y in _olymp_ring(OLYMP_OUT, 10) for z in (0.0, 6.0)]
    _fg_shadows(p, ground, [bowl])
    _olymp_arena(p)
    n = len(stations)
    segments = [(stations[i], stations[(i + 1) % n], i) for i in range(n)]
    far = [s for s in segments if _olymp_out(s[0], s[1])[1] < 0]
    near = [s for s in segments if _olymp_out(s[0], s[1])[1] >= 0]
    _olymp_floodlight(p, -17.5, -20.5, math.atan2(20.5, 17.5))
    _olymp_floodlight(p, 17.5, -20.5, math.atan2(20.5, -17.5))
    _olymp_rim_flags(p, stations, True)
    for a, b, _ in far:
        _olymp_parapet(p, a, b, rng, True)
    for row in reversed(range(OLYMP_ROWS)):
        for a, b, _ in far:
            mx = (_olymp_pt(a, 15)[0] + _olymp_pt(b, 15)[0]) / 2
            roofed = abs(mx) < 11.4 and row >= 4 and math.sin(a[1]) < -0.9
            _olymp_row(p, a, b, row, True, rng, roofed)
    _olymp_grandstand(p)
    _olymp_scoreboard(p, (OLYMP_S, -math.pi / 4))
    for side in (-1, 1):
        _olymp_goal(p, side * 13.0, side)
    for k, (x, vest) in enumerate(
        (
            (1.0, (206, 52, 46)),
            (1.9, (46, 96, 176)),
            (2.6, (40, 128, 84)),
            (3.8, (236, 196, 72)),
            (4.3, (120, 70, 150)),
        )
    ):
        _olymp_runner(
            p, x, -9.0 - 0.75 * k + (0.2 if k % 2 else 0), vest, 0.55 if k % 2 else 0.45, rng
        )
    for x, y in ((5.6, -8.0), (6.3, -7.6), (-13.0, -1.0)):
        _olymp_official(p, x, y, rng)
    for k, (x, vest) in enumerate(
        ((-9.6, (240, 236, 224)), (-8.7, (236, 128, 60)), (-7.4, (70, 170, 200)))
    ):
        _olymp_runner(p, x, 9.3 + 0.75 * k, vest, 0.5, rng)
    for row in range(OLYMP_ROWS):
        for a, b, _ in near:
            _olymp_row(p, a, b, row, False, rng, False)
    for a, b, _ in near:
        _olymp_parapet(p, a, b, rng, False)
    _olymp_rim_flags(p, stations, False)
    for a, b, k in sorted(near, key=lambda s: _olymp_out(s[0], s[1])[1]):
        _olymp_facade(p, a, b, k)
    _olymp_plaza_life(p, rng, True)
    _olymp_tower(p, (-OLYMP_S, math.pi * 0.75))
    _olymp_entrance(p)
    _olymp_plaza_life(p, rng, False)
    return p.sprite()


# The amusement park --------------------------------------------------------------------------
PARK_WHITE: RGB = (238, 234, 222)
PARK_TIMBER: RGB = (214, 206, 190)
PARK_RED: RGB = (198, 52, 44)
PARK_CREAM: RGB = (244, 236, 214)
PARK_BLUE: RGB = (54, 104, 178)
PARK_YELLOW: RGB = (240, 196, 64)
PARK_GREEN: RGB = (70, 140, 96)
PARK_ORANGE: RGB = (232, 122, 48)
PARK_GILT: RGB = (222, 180, 80)
PARK_STEEL: RGB = (74, 94, 120)
PARK_RAIL: RGB = (104, 106, 112)
PARK_BULB: RGB = (255, 240, 180)

PARK_GONDOLAS: tuple[RGB, ...] = (
    (206, 56, 46),
    (240, 196, 64),
    (54, 110, 186),
    (70, 150, 100),
    (236, 128, 52),
    (236, 230, 214),
    (150, 80, 160),
    (90, 176, 200),
)
PARK_SKIN: tuple[RGB, ...] = ((232, 190, 158), (210, 160, 124), (168, 116, 84))
PARK_SHIRTS: tuple[RGB, ...] = (
    (246, 244, 236),
    (176, 210, 232),
    (238, 216, 120),
    (210, 90, 80),
    (150, 196, 160),
    (246, 244, 236),
    (90, 110, 150),
)
PARK_SKIRTS: tuple[RGB, ...] = (
    (232, 150, 170),
    (150, 206, 190),
    (240, 214, 110),
    (200, 70, 70),
    (130, 170, 220),
    (246, 240, 228),
    (190, 150, 210),
)
PARK_BALLOONS: tuple[RGB, ...] = ((226, 52, 60), (246, 206, 60), (70, 130, 220), (90, 190, 110))

# The coaster's circuit: points it runs through in metres, with the height of its track.
PARK_COASTER: tuple[P3, ...] = (
    (-24.2, 9.0, 1.7),
    (-24.2, 3.0, 1.7),
    (-24.4, -3.5, 2.2),
    (-23.9, -10.5, 3.6),
    (-20.0, -16.6, 6.5),
    (-13.6, -20.6, 11.2),
    (-7.0, -24.4, 15.6),
    (-3.2, -26.6, 17.0),
    (0.4, -26.0, 16.0),
    (1.2, -22.4, 13.0),
    (-2.4, -18.8, 8.0),
    (-7.4, -16.2, 3.4),
    (-12.2, -13.8, 2.6),
    (-16.4, -11.2, 8.6),
    (-19.0, -6.8, 6.6),
    (-19.4, -1.4, 3.0),
    (-19.2, 4.0, 4.8),
    (-19.4, 9.0, 6.0),
    (-20.4, 13.8, 3.8),
    (-22.6, 14.8, 2.2),
    (-24.0, 12.8, 1.8),
)


def _fg_paved(p: Painter, shapes: Sequence[Sequence[XY]], surface: str, seed: int = 0) -> None:
    """`surface` laid over all the outlines `shapes` together, ending at a stone kerb round the
    whole of them, so walks run into each other without a kerb across where they meet."""
    k = fineness()
    ax, ay = p.anchor
    mask = Image.new("L", p.image.size, 0)
    draw = ImageDraw.Draw(mask)
    for shape in shapes:
        if len(shape) >= 3:
            draw.polygon(
                [(ax + sx * k, ay + sy * k) for sx, sy in (_fg_at(x, y) for x, y in shape)],
                fill=255,
            )
    box = mask.getbbox()
    if box is None:
        return
    x0, y0 = max(box[0] - 2, 0), max(box[1] - 2, 0)
    x1, y1 = min(box[2] + 2, p.image.width), min(box[3] + 2, p.image.height)
    part = mask.crop((x0, y0, x1, y1))
    py, px = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    sx = (px + 0.5 - ax) / (k * METRE)
    sy = (py + 0.5 - ay) / (k * METRE)
    u, v = (sx + 2 * sy) / 2, (sx - 2 * sy) / 2
    rgb, _ = grounds.SURFACES[surface](u, v, seed)
    inside = np.asarray(part, dtype=np.float32) / 255
    size = max(3, int(grounds.KERB * METRE * k * 2) | 1)
    core = np.asarray(part.filter(ImageFilter.MinFilter(size)), dtype=np.float32)
    band = (inside > 0.5) & (core < 128)
    grain = table_hash(np.floor(u / 0.3), np.floor(v / 0.3), seed + 40) - 0.5
    stone = np.asarray(grounds.KERB_STONE, np.float32) * (1 + grain * 0.1)[..., None]
    rgb[band] = stone[band]
    pixels = np.dstack([np.clip(rgb, 0, 255), inside * 255]).astype(np.uint8)
    layer = Image.new("RGBA", p.image.size, (0, 0, 0, 0))
    layer.paste(Image.fromarray(pixels, "RGBA"), (x0, y0))
    p.image.alpha_composite(layer)


def _park_strip(a: XY, b: XY, wide: float) -> list[XY]:
    """The outline of a walk `wide` metres across from `a` to `b`."""
    (xa, ya), (xb, yb) = a, b
    long = math.hypot(xb - xa, yb - ya) or 1.0
    nx, ny = -(yb - ya) / long * wide / 2, (xb - xa) / long * wide / 2
    return [(xa + nx, ya + ny), (xb + nx, yb + ny), (xb - nx, yb - ny), (xa - nx, ya - ny)]


def _park_disc(x: float, y: float, r: float, steps: int = 20) -> list[XY]:
    """The outline of a round patch `r` metres round (x, y)."""
    return [
        (x + r * math.cos(t), y + r * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, steps + 1)[:-1]
    ]


def _park_walks(p: Painter) -> None:
    """The asphalt walks: a forecourt at the gate, the midway up the middle to a round plaza,
    walks off it to the coaster's station, the wheel and the swings, and aprons round the
    carousel and the big top, all kerbed."""
    site = _fg_hex(1.0)
    shapes = [
        _fg_clip([(-40, 25.5), (40, 25.5), (40, 40), (-40, 40)], site),
        _park_strip((0, 27), (0, 6), 5.4),
        _park_disc(0, 6.5, 5.6),
        _park_strip((0, 6.5), (-22.0, 5.2), 3.8),
        _park_strip((0, 6.5), (8.4, -4.2), 3.8),
        _park_strip((0, 6.5), (-5.6, -2.0), 3.4),
        _park_disc(-10.0, 15.6, 7.6),
        _park_strip((0, 18.5), (12.0, 18.5), 3.4),
        _park_strip((6.0, -0.6), (19.6, 6.4), 3.2),
        _park_strip((14.0, 3.4), (22.4, -4.6), 2.6),
        _park_disc(12.0, -9.0, 5.0, 16),
        _park_disc(-6.5, -6.0, 2.6, 12),
    ]
    _fg_paved(p, [_fg_clip(s, site) for s in shapes], "asphalt", seed=21)


def _park_spline(points: Sequence[P3], step: float = 0.45) -> list[P3]:
    """Points every `step` metres or so along the closed smooth curve through `points`."""
    out = []
    n = len(points)
    for i in range(n):
        p0, p1, p2, p3 = points[i - 1], points[i], points[(i + 1) % n], points[(i + 2) % n]
        steps = max(2, int(math.dist(p1[:2], p2[:2]) / step))
        for k in range(steps):
            t = k / steps
            t2, t3 = t * t, t * t * t
            out.append(
                tuple(
                    0.5
                    * (
                        2 * p1[j]
                        + (-p0[j] + p2[j]) * t
                        + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                        + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3
                    )
                    for j in range(3)
                )
            )
    return out


def _park_across(path: Sequence[P3], i: int) -> XY:
    """The way across the coaster's track at its `i`th point, to its left."""
    a, b = path[i - 1], path[(i + 1) % len(path)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    long = math.hypot(dx, dy) or 1.0
    return -dy / long, dx / long


def _park_bent(p: Painter, path: Sequence[P3], i: int, nxt: int) -> None:
    """A trestle bent of white-painted timber under the coaster's track: two battered posts on
    concrete footings, ledgers every few metres with cross braces between them, and stringers
    running on to the next bent."""
    x, y, z = path[i]
    nx, ny = _park_across(path, i)
    x2, y2, z2 = path[nxt]
    mx, my = _park_across(path, nxt)
    top = z - 0.55
    if top < 0.6:
        return
    spread = 1.0 + 0.05 * top

    def post(side: int, h: float, at: tuple[float, float, float, float, float]) -> P3:
        bx, by, nx_, ny_, t = at
        w = 0.9 + (spread - 0.9) * (1 - h / max(t, 0.1))
        return bx + side * nx_ * w, by + side * ny_ * w, h

    here = (x, y, nx, ny, top)
    there = (x2, y2, mx, my, z2 - 0.55)
    levels = [0.0, *np.arange(1.6, top - 0.6, 2.2), top]
    white, shaded = PARK_WHITE, shade(PARK_WHITE, 0.74)
    for side in (-1, 1):
        f = post(side, 0, here)
        _fg_box(
            p,
            f[0] - 0.25,
            f[0] + 0.25,
            f[1] - 0.25,
            f[1] + 0.25,
            0.0,
            0.3,
            (180, 176, 168),
            edge=0.8,
        )
    if there[4] > 0.6:
        for h in levels[1:]:
            if h <= there[4]:
                for side in (-1, 1):
                    _fg_rod(p, post(side, h, here), post(side, h, there), 0.08, shaded)
        for side in (-1, 1):
            _fg_rod(
                p,
                post(side, 0.4, here),
                post(side, min(levels[1] if len(levels) > 2 else top, there[4]), there),
                0.06,
                shaded,
            )
    for h0, h1 in pairwise(levels):
        _fg_rod(p, post(-1, h0, here), post(1, h1, here), 0.07, shaded)
        _fg_rod(p, post(1, h0, here), post(-1, h1, here), 0.07, shaded)
    for h in levels[1:]:
        _fg_rod(p, post(-1, h, here), post(1, h, here), 0.1, white)
    for side in (-1, 1):
        lit = side * nx * 0.7 + side * ny * 0.3 < 0
        _fg_rod(
            p,
            post(side, 0.3, here),
            post(side, top, here),
            0.2,
            white if lit else shade(white, 0.84),
        )


def _park_track(p: Painter, path: Sequence[P3], i0: int, i1: int, lift: bool) -> None:
    """The coaster's track from its point `i0` to `i1`: a deck of timber with white fascias, two
    steel rails, and up the lift hill a chain and a catwalk with a handrail."""
    n = len(path)
    for i in range(i0, i1):
        a, b = path[i % n], path[(i + 1) % n]
        na, nb = _park_across(path, i % n), _park_across(path, (i + 1) % n)

        def at(q: P3, m: XY, s: float, dz: float) -> P3:
            return q[0] + m[0] * s, q[1] + m[1] * s, q[2] + dz

        for s in (-0.8, 0.8):
            _fg_face(
                p,
                [at(a, na, s, -0.55), at(b, nb, s, -0.55), at(b, nb, s, 0.0), at(a, na, s, 0.0)],
                PARK_WHITE,
                inside=(*((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (a[2] + b[2]) / 2 - 0.3),
            )
        _fg_face(
            p,
            [at(a, na, -0.8, 0.0), at(b, nb, -0.8, 0.0), at(b, nb, 0.8, 0.0), at(a, na, 0.8, 0.0)],
            PARK_TIMBER,
        )
        for s in (-0.45, 0.45):
            _fg_rod(p, at(a, na, s, 0.1), at(b, nb, s, 0.1), 0.1, PARK_RAIL)
        if lift:
            _fg_rod(p, at(a, na, 0.0, 0.08), at(b, nb, 0.0, 0.08), 0.07, (60, 58, 56))
            _fg_rod(p, at(a, na, 1.35, 1.0), at(b, nb, 1.35, 1.0), 0.06, PARK_WHITE)
            if i % 3 == 0:
                _fg_rod(p, at(a, na, 1.35, 0.0), at(a, na, 1.35, 1.0), 0.06, PARK_WHITE)


def _park_car(p: Painter, path: Sequence[P3], i: int, first: bool, rng: random.Random) -> None:
    """A coaster car on the track at its point `i`: a red body with a cream stripe and riders,
    the first one with its arms up."""
    n = len(path)
    a, b = path[(i - 2) % n], path[(i + 2) % n]
    c = path[i % n]
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    long = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    t = (dx / long, dy / long, dz / long)
    m = _park_across(path, i % n)

    def at(s: float, w: float, h: float) -> P3:
        return c[0] + t[0] * s + m[0] * w, c[1] + t[1] * s + m[1] * w, c[2] + t[2] * s + 0.25 + h

    low = [at(-1.0, -0.7, 0), at(1.0, -0.7, 0), at(1.0, 0.7, 0), at(-1.0, 0.7, 0)]
    high = [at(-1.0, -0.7, 0.75), at(1.0, -0.7, 0.75), at(1.0, 0.7, 0.75), at(-1.0, 0.7, 0.75)]
    _fg_solid(p, low, high, PARK_RED, shade(PARK_RED, 0.6))
    for w in (-0.71, 0.71):
        _fg_rod(p, at(-1.0, w, 0.5), at(1.0, w, 0.5), 0.12, PARK_CREAM)
    for s in (-0.4, 0.45):
        for w in (-0.32, 0.32):
            q = at(s, w, 0.75)
            _fg_rod(p, q, (q[0], q[1], q[2] + 0.5), 0.36, rng.choice(PARK_SHIRTS))
            _fg_dot(p, (q[0], q[1], q[2] + 0.72), 0.17, rng.choice(PARK_SKIN))
            if first and s > 0:
                _fg_rod(
                    p,
                    (q[0], q[1], q[2] + 0.45),
                    (q[0] + m[0] * w, q[1] + m[1] * w, q[2] + 1.3),
                    0.08,
                    rng.choice(PARK_SKIN),
                )


def _park_station(p: Painter) -> None:
    """The coaster's station: a light shed over the track on slim green posts, its low roof of
    green boards hung with a scalloped valance in red and cream, and a platform alongside with
    steps down to the walk and riders waiting."""
    x0, x1, y0, y1 = -26.0, -20.8, 1.6, 9.4
    rng = random.Random(7)
    _fg_box(p, -23.0, -21.0, 2.2, 8.8, 0.0, 1.3, PARK_TIMBER, shade(PARK_TIMBER, 1.06))
    for k in range(4):
        _fg_box(p, -21.0 + k * 0.3, -20.7 + k * 0.3, 5.0, 6.6, 0.0, 1.3 - k * 0.32, (190, 182, 166))
    for y in np.linspace(2.6, 8.4, 7):
        _park_visitor_at(p, -22.0 + rng.uniform(-0.3, 0.3), y, 1.3, rng)
    eave, ridge = 4.0, 4.9
    mid = (x0 + x1) / 2
    for x in (x0 + 0.2, x1 - 0.2):
        for y in np.linspace(y0 + 0.3, y1 - 0.3, 4):
            _fg_rod(p, (x, y, 0.0), (x, y, eave), 0.18, PARK_GREEN)
    left = [(x0 - 0.4, y0, eave), (mid, y0, ridge), (mid, y1, ridge), (x0 - 0.4, y1, eave)]
    right = [(mid, y0, ridge), (x1 + 0.4, y0, eave), (x1 + 0.4, y1, eave), (mid, y1, ridge)]
    _fg_face(p, right, (64, 112, 82))
    _fg_face(p, [(x0 - 0.4, y1, eave), (mid, y1, ridge), (x1 + 0.4, y1, eave)], PARK_CREAM)
    _fg_face(p, left, (78, 134, 98))
    for k in range(1, 10):
        y = y0 + (y1 - y0) * k / 10
        _fg_rod(p, (x0 - 0.4, y, eave), (mid, y, ridge), 0.05, (60, 104, 74))
        _fg_rod(p, (mid, y, ridge), (x1 + 0.4, y, eave), 0.05, (52, 92, 66))
    for x in (x0 - 0.4, x1 + 0.4):
        for k in range(10):
            ya, yb = y0 + (y1 - y0) * k / 10, y0 + (y1 - y0) * (k + 1) / 10
            colour = PARK_RED if k % 2 else PARK_CREAM
            _fg_face(p, [(x, ya, eave), (x, yb, eave), (x, (ya + yb) / 2, eave - 0.5)], colour)
    for k in range(8):
        xa, xb = x0 - 0.4 + (x1 - x0 + 0.8) * k / 8, x0 - 0.4 + (x1 - x0 + 0.8) * (k + 1) / 8
        colour = PARK_RED if k % 2 else PARK_CREAM
        _fg_face(p, [(xa, y1, eave), (xb, y1, eave), ((xa + xb) / 2, y1, eave - 0.5)], colour)
    _fg_rod(p, (mid, y1, ridge), (mid, y1, ridge + 1.4), 0.06, (90, 80, 70))
    p.polygon(
        [
            _fg_at(mid, y1, ridge + 1.4),
            _fg_at(mid + 1.2, y1, ridge + 1.15),
            _fg_at(mid, y1, ridge + 0.9),
        ],
        PARK_RED,
    )


def _park_nearest(path: Sequence[P3], q: P3) -> int:
    """Which point of `path` lies nearest to `q`."""
    return min(range(len(path)), key=lambda i: math.dist(path[i], q))


def _park_coaster(
    path: Sequence[P3], rng: random.Random
) -> list[tuple[float, Callable[[Painter], None]]]:
    """The roller coaster in pieces, each a bent with the track over it up to the next, to be
    drawn in turn with everything else from the back to the front."""
    n = len(path)
    marks = [0]
    run = 0.0
    for i in range(1, n):
        run += math.dist(path[i - 1][:2], path[i][:2])
        if run >= 2.0:
            marks.append(i)
            run = 0.0
    pieces = []
    lift = range(_park_nearest(path, PARK_COASTER[3]), _park_nearest(path, PARK_COASTER[7]))
    train = _park_nearest(path, PARK_COASTER[11]) - 6
    for j, i in enumerate(marks):
        nxt = marks[(j + 1) % len(marks)]
        end = nxt if nxt > i else n
        ys = [path[k % n][1] for k in range(i, end + 1)]
        key = sum(ys) / len(ys)

        def draw(p: Painter, i: int = i, nxt: int = nxt, end: int = end) -> None:
            if not (1.4 < path[i][1] < 9.6 and path[i][0] < -22.6):
                _park_bent(p, path, i, nxt)
            _park_track(p, path, i, end, i in lift)
            for k, car in enumerate(range(train, train + 4 * 5, 5)):
                if i <= car < end:
                    _park_car(p, path, car, k == 3, rng)

        pieces.append((key, draw))
    return pieces


def _park_wheel(p: Painter, cx: float, cy: float, rng: random.Random) -> None:
    """The big wheel: two white rims laced with spokes to the hub on an axle carried by two
    A-frames of steel lattice, sixteen gondolas of many colours hanging between the rims, bulbs
    along the spokes, and a loading deck with steps at its foot."""
    r, hub = 14.0, 17.0
    ax, ay = -1 / ROOT2, 1 / ROOT2
    ex, ey = 1 / ROOT2, 1 / ROOT2

    def at(s: float, a: float, h: float) -> P3:
        return cx + ex * s + ax * a, cy + ey * s + ay * a, h

    def rim(a: float, radius: float, turn: float) -> P3:
        return at(radius * math.cos(turn), a, hub + radius * math.sin(turn))

    def frame(a: float) -> None:
        for s in (-1, 1):
            foot, top = at(s * 7.2, a * 2.2, 0.0), at(0, a * 1.6, hub)
            _fg_box(
                p,
                foot[0] - 0.5,
                foot[0] + 0.5,
                foot[1] - 0.5,
                foot[1] + 0.5,
                0.0,
                0.5,
                (176, 172, 164),
            )
            inner = at(s * 6.0, a * 2.2, 0.0)
            _fg_rod(p, foot, top, 0.42, shade(PARK_STEEL, 1.08 if s < 0 else 0.86))
            _fg_rod(p, inner, top, 0.3, shade(PARK_STEEL, 1.0 if s < 0 else 0.8))
            for t0 in np.linspace(0.05, 0.85, 8):
                t1 = t0 + 0.1
                q0 = tuple(foot[i] + (top[i] - foot[i]) * t0 for i in range(3))
                q1 = tuple(inner[i] + (top[i] - inner[i]) * t1 for i in range(3))
                _fg_rod(p, q0, q1, 0.08, PARK_STEEL)
        _fg_rod(p, at(-4.6, a * 2.0, hub * 0.38), at(4.6, a * 2.0, hub * 0.38), 0.22, PARK_STEEL)

    def wheel_side(a: float) -> None:
        tone = PARK_WHITE if a > 0 else shade(PARK_WHITE, 0.84)
        for k in range(32):
            t0, t1 = 2 * math.pi * k / 32, 2 * math.pi * (k + 1) / 32
            _fg_rod(p, rim(a, r, t0), rim(a, r, t1), 0.34, tone)
            _fg_rod(p, rim(a, r - 1.2, t0), rim(a, r - 1.2, t1), 0.14, tone)
        for k in range(16):
            t = 2 * math.pi * (k + 0.5) / 16
            _fg_rod(p, rim(a, 1.2, t - 0.6), rim(a, r, t), 0.1, tone)
            _fg_rod(p, rim(a, 1.2, t + 0.6), rim(a, r, t), 0.1, tone)
            _fg_rod(p, rim(a, r - 1.2, t - 0.1), rim(a, r, t + 0.1), 0.06, tone)
            if a > 0:
                for f in (0.35, 0.55, 0.75, 0.95):
                    _fg_dot(p, rim(a + 0.05, r * f, t), 0.13, PARK_BULB)
        _fg_dot(p, at(0, a, hub), 1.0, tone)

    frame(-1)
    wheel_side(-1)
    _fg_cyl(p, at(0, -2.0, hub), at(0, 2.0, hub), 0.45, (150, 156, 166), steps=10)
    cars = []
    for k in range(16):
        t = 2 * math.pi * k / 16 + 0.1
        pivot = rim(0, r - 0.6, t)
        cars.append((pivot[1] + pivot[2] * 0.01, pivot, PARK_GONDOLAS[k % len(PARK_GONDOLAS)]))
    for _, pivot, colour in sorted(cars):
        _fg_rod(
            p,
            (pivot[0] - ax * 1.1, pivot[1] - ay * 1.1, pivot[2]),
            (pivot[0] + ax * 1.1, pivot[1] + ay * 1.1, pivot[2]),
            0.12,
            (140, 140, 146),
        )
        _park_gondola(p, pivot, colour, rng)
    wheel_side(1)
    frame(1)
    for k in range(3):
        q = at(0.0, 2.2 + k * 0.4, 0.0)
        _fg_block(p, (q[0], q[1]), math.atan2(ey, ex), 2.0, 0.4, 0.0, 0.6 - k * 0.2, (150, 120, 90))
    deck = [at(-1.6, -1.8, 0.0), at(1.6, -1.8, 0.0), at(1.6, 2.0, 0.0), at(-1.6, 2.0, 0.0)]
    _fg_solid(p, deck, [(q[0], q[1], 0.6) for q in deck], (150, 120, 90), (176, 146, 110))
    for s in (-1.6, 1.6):
        _fg_rod(p, at(s, -1.8, 1.5), at(s, 2.0, 1.5), 0.07, PARK_WHITE)
        for a in np.linspace(-1.8, 2.0, 4):
            _fg_rod(p, at(s, a, 0.6), at(s, a, 1.5), 0.06, PARK_WHITE)


def _park_gondola(p: Painter, pivot: P3, colour: RGB, rng: random.Random) -> None:
    """A gondola hanging from its pivot: a cabin with windows all round, riders looking out and a
    little domed roof in white."""
    x, y, z = pivot
    _fg_rod(p, (x, y, z), (x, y, z - 0.9), 0.1, (90, 90, 96))
    low, high = z - 2.9, z - 1.1
    ring = _fg_rect((x, y), math.pi / 4, 1.6, 1.4)
    _fg_solid(p, [(a, b, low) for a, b in ring], [(a, b, high) for a, b in ring], colour, edge=0.75)
    corners = [(a, b, 0.0) for a, b in ring]
    for a0, a1 in ((corners[3], corners[2]), (corners[2], corners[1])):
        mid = (a0[0] + a1[0]) / 2, (a0[1] + a1[1]) / 2
        out = (mid[0] - x, mid[1] - y)

        def on(q: P3, t: float, z: float, out: XY = out) -> P3:
            return q[0] + out[0] * 0.03, q[1] + out[1] * 0.03, z

        a2 = tuple(a0[i] + (a1[i] - a0[i]) * 0.12 for i in range(3))
        b2 = tuple(a0[i] + (a1[i] - a0[i]) * 0.88 for i in range(3))
        face = [
            on(a2, 0, low + 0.95),
            on(b2, 0, low + 0.95),
            on(b2, 0, high - 0.25),
            on(a2, 0, high - 0.25),
        ]
        _fg_face(p, face, (58, 68, 84), inside=(x, y, (low + high) / 2))
        if rng.random() < 0.6:
            head = tuple(a2[i] + (b2[i] - a2[i]) * rng.uniform(0.3, 0.7) for i in range(2))
            _fg_dot(
                p,
                (head[0] + out[0] * 0.04, head[1] + out[1] * 0.04, low + 1.2),
                0.17,
                rng.choice(PARK_SKIN),
            )
    _fg_solid(
        p,
        [(a + (a - x) * 0.15, b + (b - y) * 0.15, high) for a, b in ring],
        [(x, y, high + 0.55)] * 4,
        PARK_CREAM,
        edge=0.8,
    )


def _park_cone(
    p: Painter,
    x: float,
    y: float,
    z0: float,
    r0: float,
    z1: float,
    r1: float,
    colours: Sequence[RGB],
    steps: int = 24,
    front: bool | None = None,
) -> None:
    """A ring of facets from radius `r0` at `z0` to `r1` at `z1` round (x, y), each in the next
    of `colours`: the stripes of a canopy; only its front or back half when `front` says so."""
    for k in range(steps):
        t0, t1 = 2 * math.pi * k / steps, 2 * math.pi * (k + 1) / steps
        if front is not None and (math.sin((t0 + t1) / 2) > 0) != front:
            continue
        quad = [
            (x + r0 * math.cos(t0), y + r0 * math.sin(t0), z0),
            (x + r0 * math.cos(t1), y + r0 * math.sin(t1), z0),
            (x + r1 * math.cos(t1), y + r1 * math.sin(t1), z1),
            (x + r1 * math.cos(t0), y + r1 * math.sin(t0), z1),
        ]
        if r1 < 1e-6:
            quad = quad[:3]
        _fg_face(
            p,
            quad,
            colours[k % len(colours)],
            inside=(x, y, min(z0, z1) - 50 if r1 < r0 else (z0 + z1) / 2),
        )


def _park_valance(
    p: Painter,
    x: float,
    y: float,
    z: float,
    r: float,
    colours: Sequence[RGB],
    steps: int = 24,
    drop: float = 0.6,
) -> None:
    """A scalloped valance hanging round a canopy's edge, its front half."""
    for k in range(steps):
        t0, t1 = 2 * math.pi * k / steps, 2 * math.pi * (k + 1) / steps
        tm = (t0 + t1) / 2
        if math.sin(tm) < -0.15:
            continue
        pts = [
            (x + r * math.cos(t0), y + r * math.sin(t0), z),
            (x + r * math.cos(t1), y + r * math.sin(t1), z),
        ]
        pts += [
            (
                x + r * math.cos(t1 - 0.1 * (t1 - t0)),
                y + r * math.sin(t1 - 0.1 * (t1 - t0)),
                z - drop * 0.6,
            )
        ]
        pts += [(x + r * math.cos(tm), y + r * math.sin(tm), z - drop)]
        pts += [
            (
                x + r * math.cos(t0 + 0.1 * (t1 - t0)),
                y + r * math.sin(t0 + 0.1 * (t1 - t0)),
                z - drop * 0.6,
            )
        ]
        _fg_face(p, pts, colours[k % len(colours)])


def _park_horse(p: Painter, x: float, y: float, z: float, turn: float, coat: RGB) -> None:
    """A carved carousel horse at (x, y) leaping round on its brass pole: body, arched neck and
    head, legs tucked and flung, a red saddle and a gilt bridle."""
    ca, sa = math.cos(turn), math.sin(turn)

    def at(s: float, h: float) -> P3:
        return x + ca * s, y + sa * s, z + h

    dark = shade(coat, 0.75)
    _fg_rod(p, at(-0.45, 0.6), at(-0.75, 0.05), 0.12, dark)
    _fg_rod(p, at(0.45, 0.6), at(0.85, 0.35), 0.12, dark)
    _fg_rod(p, at(-0.55, 0.75), at(0.55, 0.85), 0.5, coat)
    _fg_rod(p, at(0.45, 0.9), at(0.75, 1.4), 0.26, coat)
    _fg_rod(p, at(0.72, 1.4), at(1.0, 1.25), 0.2, coat)
    _fg_rod(p, at(-0.6, 0.85), at(-0.9, 0.5), 0.1, (90, 70, 56))
    _fg_rod(p, at(-0.1, 1.02), at(0.15, 1.04), 0.16, (190, 40, 40))
    _fg_rod(p, at(0.7, 1.32), at(0.55, 0.98), 0.05, PARK_GILT)


def _park_carousel(p: Painter, cx: float, cy: float, rng: random.Random) -> None:
    """A galloping carousel: a round platform with a painted skirt, two rings of carved horses
    on twisted brass poles round a mirrored centre drum, a rounding board of cream and gilt with
    bulbs, a scalloped valance and a canopy striped red and cream up to a gilt finial with a
    pennant."""
    r = 6.0
    _fg_turned(
        p, cx, cy, [(0.0, r + 0.1), (0.75, r + 0.1)], (124, 40, 42), cap=PARK_TIMBER, steps=28
    )
    for k in range(28):
        t = 2 * math.pi * k / 28
        if math.sin(t) > -0.2:
            _fg_dot(
                p,
                (cx + (r + 0.12) * math.cos(t), cy + (r + 0.12) * math.sin(t), 0.38),
                0.12,
                PARK_GILT,
            )
    horses = []
    coats = ((246, 242, 232), (232, 226, 210), (210, 206, 200), (80, 70, 66), (226, 214, 190))
    for ring, count, rise in ((4.8, 14, 0.0), (3.3, 10, 0.4)):
        for k in range(count):
            t = 2 * math.pi * (k + 0.25 * ring) / count
            hx, hy = cx + ring * math.cos(t), cy + ring * math.sin(t)
            lift = 0.95 + 0.45 * math.sin(k * 1.7 + rise)
            horses.append((hy, hx, t, lift, coats[k % len(coats)]))
    back = [h for h in horses if h[0] < cy]
    front = [h for h in horses if h[0] >= cy]

    def draw(group: Sequence[tuple[float, float, float, float, RGB]]) -> None:
        for hy, hx, t, lift, coat in sorted(group):
            _fg_rod(p, (hx, hy, 0.75), (hx, hy, 4.3), 0.12, PARK_GILT)
            _park_horse(p, hx, hy, 0.75 + lift - 0.6, t + math.pi / 2, coat)

    draw(back)
    _fg_turned(p, cx, cy, [(0.75, 1.7), (4.3, 1.7)], (236, 226, 200), steps=20)
    for k in range(12):
        t = 2 * math.pi * k / 12
        if math.sin(t) > 0:
            q = (cx + 1.72 * math.cos(t), cy + 1.72 * math.sin(t), 2.4)
            _fg_rod(
                p,
                (q[0], q[1], 1.3),
                (q[0], q[1], 3.6),
                0.38,
                (176, 196, 206) if k % 2 else PARK_GILT,
            )
    draw(front)
    _fg_turned(p, cx, cy, [(4.3, r + 0.2), (5.2, r + 0.2)], PARK_CREAM, steps=28)
    for k in range(28):
        t = 2 * math.pi * (k + 0.5) / 28
        if math.sin(t) > -0.2:
            q = (cx + (r + 0.24) * math.cos(t), cy + (r + 0.24) * math.sin(t), 4.75)
            _fg_dot(p, q, 0.2, (140, 186, 206) if k % 2 else PARK_RED)
            _fg_dot(p, (q[0], q[1], 5.08), 0.1, PARK_BULB)
            _fg_dot(p, (q[0], q[1], 4.42), 0.1, PARK_BULB)
    _park_valance(p, cx, cy, 4.3, r + 0.22, (PARK_RED, PARK_CREAM), 28, 0.55)
    _park_cone(p, cx, cy, 5.2, r + 0.6, 7.4, 1.4, (PARK_RED, PARK_CREAM), 20)
    _park_cone(p, cx, cy, 7.4, 1.4, 8.2, 0.0, (PARK_RED, PARK_CREAM), 20)
    _fg_rod(p, (cx, cy, 8.1), (cx, cy, 9.0), 0.1, PARK_GILT)
    _fg_dot(p, (cx, cy, 9.0), 0.3, PARK_GILT)
    _fg_rod(p, (cx, cy, 9.0), (cx, cy, 10.4), 0.07, (90, 80, 70))
    p.polygon([_fg_at(cx, cy, 10.4), _fg_at(cx + 1.6, cy, 10.1), _fg_at(cx, cy, 9.8)], PARK_RED)


def _park_swings(p: Painter, cx: float, cy: float, rng: random.Random) -> None:
    """The chair swing ride whirling round: a tapered tower striped up its height, a canopy
    of blue and white with a valance and bulbs, and sixteen chairs flung out on long chains
    with riders in them, inside a white fence."""
    top, rim_r, out_r, seat_z = 10.6, 3.2, 6.6, 6.4
    seats = []
    for k in range(16):
        t = 2 * math.pi * k / 16 + 0.2
        seats.append((math.sin(t), t))
    for k in range(40):
        t0, t1 = 2 * math.pi * k / 40, 2 * math.pi * (k + 1) / 40
        if math.sin(t0) < 0:
            _park_picket(
                p,
                (cx + 7.2 * math.cos(t0), cy + 7.2 * math.sin(t0)),
                (cx + 7.2 * math.cos(t1), cy + 7.2 * math.sin(t1)),
            )

    def chair(t: float) -> None:
        hang = (cx + rim_r * math.cos(t), cy + rim_r * math.sin(t), top - 0.2)
        seat = (cx + out_r * math.cos(t), cy + out_r * math.sin(t), seat_z)
        side = (-math.sin(t) * 0.25, math.cos(t) * 0.25)
        for s in (-1, 1):
            _fg_rod(
                p,
                (hang[0] + side[0] * s, hang[1] + side[1] * s, hang[2]),
                (seat[0] + side[0] * s, seat[1] + side[1] * s, seat[2] + 0.4),
                0.04,
                (70, 70, 76),
            )
        _fg_block(
            p,
            (seat[0], seat[1]),
            t + math.pi / 2,
            0.7,
            0.6,
            seat[2] - 0.1,
            seat[2] + 0.12,
            PARK_YELLOW,
        )
        _fg_rod(
            p,
            (seat[0], seat[1], seat[2] + 0.1),
            (seat[0], seat[1], seat[2] + 0.7),
            0.4,
            rng.choice(PARK_SHIRTS + PARK_SKIRTS),
        )
        _fg_dot(p, (seat[0], seat[1], seat[2] + 0.92), 0.17, rng.choice(PARK_SKIN))
        _fg_rod(
            p,
            (seat[0], seat[1], seat[2]),
            (seat[0] + math.cos(t) * 0.45, seat[1] + math.sin(t) * 0.45, seat[2] - 0.55),
            0.12,
            (60, 64, 84),
        )

    for _, t in sorted(seats):
        if math.sin(t) < 0:
            chair(t)
    _fg_turned(p, cx, cy, [(0.0, 2.2), (0.5, 2.2)], (176, 172, 164), cap=(196, 190, 180), steps=20)
    _fg_turned(p, cx, cy, [(0.5, 0.75), (top, 0.42)], PARK_CREAM, steps=14)
    for k in range(6):
        z = 1.2 + k * 1.55
        _fg_band(p, cx, cy, 0.75 - 0.33 * z / top, z, z + 0.5, PARK_ORANGE)
    _park_cone(p, cx, cy, top, rim_r + 0.6, top + 1.9, 0.25, (PARK_ORANGE, PARK_CREAM), 20)
    _park_valance(p, cx, cy, top, rim_r + 0.62, (PARK_CREAM, PARK_ORANGE), 20, 0.5)
    for k in range(20):
        t = 2 * math.pi * k / 20
        if math.sin(t) > -0.2:
            _fg_dot(
                p,
                (cx + (rim_r + 0.6) * math.cos(t), cy + (rim_r + 0.6) * math.sin(t), top - 0.05),
                0.11,
                PARK_BULB,
            )
    _fg_rod(p, (cx, cy, top + 1.8), (cx, cy, top + 3.0), 0.07, (90, 80, 70))
    p.polygon(
        [_fg_at(cx, cy, top + 3.0), _fg_at(cx + 1.4, cy, top + 2.7), _fg_at(cx, cy, top + 2.4)],
        PARK_YELLOW,
    )
    for _, t in sorted(seats):
        if math.sin(t) >= 0:
            chair(t)
    for k in range(40):
        t0, t1 = 2 * math.pi * k / 40, 2 * math.pi * (k + 1) / 40
        if math.sin(t0) >= 0:
            _park_picket(
                p,
                (cx + 7.2 * math.cos(t0), cy + 7.2 * math.sin(t0)),
                (cx + 7.2 * math.cos(t1), cy + 7.2 * math.sin(t1)),
            )


def _fg_band(p: Painter, x: float, y: float, r: float, z0: float, z1: float, colour: RGB) -> None:
    """A painted band round an upright round body `r` round, its side turned to the eye."""
    for k in range(16):
        t0, t1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        if math.sin((t0 + t1) / 2) < -0.1:
            continue
        quad = [
            (x + r * math.cos(t0), y + r * math.sin(t0), z0),
            (x + r * math.cos(t1), y + r * math.sin(t1), z0),
            (x + r * math.cos(t1), y + r * math.sin(t1), z1),
            (x + r * math.cos(t0), y + r * math.sin(t0), z1),
        ]
        _fg_face(p, quad, colour, inside=(x, y, (z0 + z1) / 2))


def _park_picket(p: Painter, a: XY, b: XY) -> None:
    """A stretch of low white picket fence from `a` to `b`."""
    _fg_rod(p, (*a, 0.7), (*b, 0.7), 0.07, PARK_WHITE)
    _fg_rod(p, (*a, 0.3), (*b, 0.3), 0.06, shade(PARK_WHITE, 0.9))
    _fg_rod(p, (*a, 0.0), (*a, 0.95), 0.09, PARK_WHITE)


def _park_bigtop(p: Painter, cx: float, cy: float) -> None:
    """A circus big top: a round tent of canvas striped red and cream, its sidewall laced to
    poles and its roof swept up to a king pole flying a pennant, guy ropes pegged out round it,
    strings of bunting from the top and a porch at the door with its flaps tied back."""
    r, wall = 6.4, 2.6
    stripes = (PARK_BLUE, PARK_YELLOW)
    for k in range(24):
        t = 2 * math.pi * (k + 0.5) / 24
        if math.sin(t) < -0.3:
            continue
        top = (cx + (r + 0.3) * math.cos(t), cy + (r + 0.3) * math.sin(t), wall)
        peg = (cx + (r + 2.0) * math.cos(t), cy + (r + 2.0) * math.sin(t), 0.0)
        _fg_rod(p, top, peg, 0.04, (196, 188, 170))
    for k in range(24):
        t0, t1 = 2 * math.pi * k / 24, 2 * math.pi * (k + 1) / 24
        quad = [
            (cx + r * math.cos(t0), cy + r * math.sin(t0), 0.0),
            (cx + r * math.cos(t1), cy + r * math.sin(t1), 0.0),
            (cx + r * math.cos(t1), cy + r * math.sin(t1), wall),
            (cx + r * math.cos(t0), cy + r * math.sin(t0), wall),
        ]
        _fg_face(p, quad, stripes[k % 2], inside=(cx, cy, 1.0))
    for k in range(24):
        t = 2 * math.pi * k / 24
        if math.sin(t) > 0:
            _fg_rod(
                p,
                (cx + (r + 0.04) * math.cos(t), cy + (r + 0.04) * math.sin(t), 0.0),
                (cx + (r + 0.04) * math.cos(t), cy + (r + 0.04) * math.sin(t), wall + 0.3),
                0.1,
                (120, 96, 70),
            )
    door = 2 * math.pi * 7.5 / 24
    dx, dy = math.cos(door), math.sin(door)
    sx, sy = -dy, dx
    for s in (-1.2, 1.2):
        _fg_rod(
            p,
            (cx + dx * (r + 1.6) + sx * s, cy + dy * (r + 1.6) + sy * s, 0),
            (cx + dx * (r + 1.6) + sx * s, cy + dy * (r + 1.6) + sy * s, 2.9),
            0.12,
            (120, 96, 70),
        )
    porch_low = [(cx + dx * r + sx * s, cy + dy * r + sy * s, 0.0) for s in (-1.2, 1.2)]
    _fg_face(
        p,
        [
            porch_low[0],
            porch_low[1],
            (porch_low[1][0], porch_low[1][1], 2.2),
            (porch_low[0][0], porch_low[0][1], 2.2),
        ],
        (40, 30, 30),
    )
    roof = [
        (cx + dx * (r - 0.4) + sx * 1.6, cy + dy * (r - 0.4) + sy * 1.6, 3.2),
        (cx + dx * (r - 0.4) - sx * 1.6, cy + dy * (r - 0.4) - sy * 1.6, 3.2),
        (cx + dx * (r + 1.8) - sx * 1.5, cy + dy * (r + 1.8) - sy * 1.5, 2.8),
        (cx + dx * (r + 1.8) + sx * 1.5, cy + dy * (r + 1.8) + sy * 1.5, 2.8),
    ]
    _fg_face(p, roof, PARK_YELLOW)
    for k in range(4):
        a, b = roof[3], roof[2]
        q0 = tuple(a[i] + (b[i] - a[i]) * (k + 0.5) / 4 for i in range(3))
        _fg_rod(p, (q0[0] - dx * 2.1, q0[1] - dy * 2.1, 3.15), q0, 0.32, PARK_BLUE)
    for s in (-1, 1):
        flap = [
            (cx + dx * r + sx * s * 1.2, cy + dy * r + sy * s * 1.2, 0.0),
            (cx + dx * (r + 0.6) + sx * s * 1.9, cy + dy * (r + 0.6) + sy * s * 1.9, 0.0),
            (cx + dx * r + sx * s * 1.2, cy + dy * r + sy * s * 1.2, 2.2),
        ]
        _fg_face(p, flap, shade(PARK_YELLOW, 0.94))
    profile = [
        (wall, r + 0.35),
        (wall + 1.6, r - 1.6),
        (wall + 3.6, 2.8),
        (wall + 5.0, 1.0),
        (wall + 5.6, 0.25),
    ]
    for (z0, r0), (z1, r1) in pairwise(profile):
        _park_cone(p, cx, cy, z0, r0, z1, r1, stripes, 24)
    _fg_rod(p, (cx, cy, wall + 5.5), (cx, cy, wall + 7.6), 0.12, (120, 96, 70))
    p.polygon(
        [_fg_at(cx, cy, wall + 7.6), _fg_at(cx + 1.8, cy, wall + 7.2), _fg_at(cx, cy, wall + 6.8)],
        PARK_RED,
    )
    flags = (PARK_RED, PARK_YELLOW, PARK_BLUE, PARK_GREEN, PARK_CREAM)
    for k, t in enumerate((0.9, 2.1, 3.0)):
        end = (cx + (r + 1.9) * math.cos(t), cy + (r + 1.9) * math.sin(t), 0.0)
        start = (cx, cy, wall + 6.8)
        for j in range(1, 9):
            f = j / 9
            q = tuple(start[i] + (end[i] - start[i]) * f for i in range(3))
            q = (q[0], q[1], q[2] + 0.4 * math.sin(math.pi * f))
            if q[2] < wall + 0.3:
                continue
            fx, fy = _fg_at(*q)
            p.polygon(
                [(fx - 0.25 * M, fy), (fx + 0.25 * M, fy), (fx, fy + 0.5 * M)],
                flags[(j + k) % len(flags)],
            )
        _fg_rod(p, start, end, 0.03, (90, 84, 76))


def _park_stall(
    p: Painter,
    x: float,
    y: float,
    turn: float,
    awning: tuple[RGB, RGB],
    body: RGB,
    goods: RGB,
    long: float = 3.0,
) -> None:
    """A food stall facing the walk: a little hut with a counter and its wares, under a sloping
    striped awning, a sign board on the roof and a pennant."""
    deep = 2.0
    _fg_block(p, (x, y), turn, long, deep, 0.0, 2.5, body, shade(body, 1.08))
    ca, sa = math.cos(turn), math.sin(turn)
    fx, fy = -sa, ca

    def at(s: float, o: float, z: float) -> P3:
        return x + ca * s + fx * o, y + sa * s + fy * o, z

    _fg_face(
        p,
        [
            at(-long / 2 + 0.25, deep / 2 + 0.02, 1.0),
            at(long / 2 - 0.25, deep / 2 + 0.02, 1.0),
            at(long / 2 - 0.25, deep / 2 + 0.02, 2.1),
            at(-long / 2 + 0.25, deep / 2 + 0.02, 2.1),
        ],
        (60, 52, 50),
    )
    _fg_block(
        p,
        (x + fx * (deep / 2 + 0.15), y + fy * (deep / 2 + 0.15)),
        turn,
        long - 0.2,
        0.35,
        0.95,
        1.08,
        PARK_CREAM,
    )
    for s in np.linspace(-long / 2 + 0.5, long / 2 - 0.5, 4):
        _fg_dot(p, at(s, deep / 2 + 0.15, 1.25), 0.18, goods)
    n = 6
    for k in range(n):
        s0, s1 = (
            -long / 2 - 0.1 + (long + 0.2) * k / n,
            -long / 2 - 0.1 + (long + 0.2) * (k + 1) / n,
        )
        quad = [
            at(s0, deep / 2 - 0.1, 2.75),
            at(s1, deep / 2 - 0.1, 2.75),
            at(s1, deep / 2 + 1.0, 2.2),
            at(s0, deep / 2 + 1.0, 2.2),
        ]
        _fg_face(p, quad, awning[k % 2])
        sm = (s0 + s1) / 2
        _fg_face(
            p,
            [
                at(s0, deep / 2 + 1.0, 2.2),
                at(s1, deep / 2 + 1.0, 2.2),
                at(sm, deep / 2 + 1.0, 1.85),
            ],
            awning[k % 2],
        )
    _fg_face(
        p,
        [
            at(-long / 2 + 0.3, 0.2, 2.5),
            at(long / 2 - 0.3, 0.2, 2.5),
            at(long / 2 - 0.3, 0.2, 3.3),
            at(-long / 2 + 0.3, 0.2, 3.3),
        ],
        PARK_CREAM,
        edge=0.7,
    )
    _fg_rod(
        p, at(-long / 2 + 0.6, 0.22, 2.9), at(long / 2 - 0.6, 0.22, 2.9), 0.2, shade(awning[0], 0.9)
    )
    _fg_rod(p, at(long / 2 - 0.3, 0.0, 2.5), at(long / 2 - 0.3, 0.0, 4.0), 0.05, (90, 80, 70))
    q = at(long / 2 - 0.3, 0.0, 4.0)
    p.polygon(
        [_fg_at(*q), _fg_at(q[0] + 0.9, q[1], q[2] - 0.2), _fg_at(q[0], q[1], q[2] - 0.4)],
        awning[0],
    )


def _park_booth(p: Painter, x: float, y: float, colour: RGB) -> None:
    """A ticket booth by the gate: a little six-sided kiosk with a window all round, a pointed
    roof with a bulb at its tip and a cashier inside."""
    _fg_turned(p, x, y, [(0.0, 1.0), (1.1, 1.0)], colour, steps=6)
    _fg_turned(p, x, y, [(1.1, 1.0), (2.1, 1.0)], (200, 222, 228), steps=6)
    _fg_dot(p, (x + 0.1, y + 0.4, 1.75), 0.2, PARK_SKIN[0])
    _fg_turned(p, x, y, [(2.1, 1.0), (2.4, 1.0)], colour, steps=6)
    _fg_turned(p, x, y, [(2.4, 1.3), (3.6, 0.0)], PARK_RED, steps=6)
    _fg_dot(p, (x, y, 3.7), 0.2, PARK_BULB)


def _park_gate(p: Painter, x: float, y: float) -> None:
    """The gate of the 1950s: two tapering pylons of cream striped in red, joined high up by a
    curved sign board edged in bulbs, and crowned with a gilt starburst."""
    for s in (-1, 1):
        px = x + s * 3.4
        _fg_box(p, px - 0.6, px + 0.6, y - 0.6, y + 0.6, 0.0, 0.5, (176, 172, 164))
        low = [
            (px - 0.5, y - 0.5, 0.5),
            (px + 0.5, y - 0.5, 0.5),
            (px + 0.5, y + 0.5, 0.5),
            (px - 0.5, y + 0.5, 0.5),
        ]
        high = [
            (px - 0.3, y - 0.3, 7.4),
            (px + 0.3, y - 0.3, 7.4),
            (px + 0.3, y + 0.3, 7.4),
            (px - 0.3, y + 0.3, 7.4),
        ]
        _fg_solid(p, low, high, PARK_CREAM, PARK_RED)
        for k in range(5):
            z = 1.4 + k * 1.2
            w = 0.5 - 0.2 * z / 7.4 + 0.02
            _fg_face(
                p,
                [
                    (px - w, y + w, z),
                    (px + w, y + w, z),
                    (px + w, y + w, z + 0.45),
                    (px - w, y + w, z + 0.45),
                ],
                PARK_RED,
            )
        _fg_dot(p, (px, y, 7.7), 0.35, PARK_BULB)
    arc = [
        (x + 3.1 * math.cos(t), y + 0.05, 5.2 + 1.2 * math.sin(t))
        for t in np.linspace(0, math.pi, 13)
    ]
    low = [
        (x + 3.1 * math.cos(t), y + 0.05, 4.4 + 1.2 * math.sin(t))
        for t in np.linspace(0, math.pi, 13)
    ]
    for (a0, a1), (b0, b1) in zip(pairwise(arc), pairwise(low), strict=True):
        _fg_face(p, [b0, b1, a1, a0], PARK_BLUE)
    for q in arc[1:-1]:
        _fg_dot(p, (q[0], q[1] + 0.05, q[2] - 0.05), 0.12, PARK_BULB)
    for q in low[1:-1]:
        _fg_dot(p, (q[0], q[1] + 0.05, q[2] + 0.05), 0.1, PARK_BULB)
    for k in range(5):
        _fg_rod(
            p,
            (x - 1.6 + k * 0.8, y + 0.1, 5.15 + 0.9 * math.sin(math.pi * (0.24 + 0.13 * k))),
            (x - 1.3 + k * 0.8, y + 0.1, 5.15 + 0.9 * math.sin(math.pi * (0.24 + 0.13 * k))),
            0.3,
            PARK_CREAM,
        )
    cx, cz = x, 6.9
    for k in range(12):
        t = 2 * math.pi * k / 12
        long = 1.3 if k % 2 else 0.8
        _fg_rod(
            p, (cx, y, cz), (cx + long * math.cos(t), y, cz + long * math.sin(t)), 0.12, PARK_GILT
        )
    _fg_dot(p, (cx, y + 0.1, cz), 0.35, PARK_GILT)


def _park_tree(p: Painter, x: float, y: float, high: float, rng: random.Random, k: int = 0) -> None:
    """A young park tree: a slim trunk staked in a tree guard and a round crown of fresh leaves
    in clumps, lit from the left."""
    greens = ((52, 96, 46), (76, 128, 58), (112, 160, 76))
    if k % 3 == 2:
        greens = ((44, 86, 50), (64, 116, 64), (98, 150, 86))
    dark, mid, light = greens
    sx, sy = _fg_at(x, y)
    r = high * 0.26 * M
    p.blob(sx - r * 0.9, sy - 0.25 * M, sx + r * 1.4, sy + 0.4 * M, (40, 56, 30), 90)
    _bar(p, (sx, sy), (sx, sy - high * 0.5 * M), 0.18 * M, (96, 72, 52))
    for dx in (-0.35, 0.35):
        _bar(p, (sx + dx * M, sy), (sx + dx * 0.6 * M, sy - 1.2 * M), 0.06 * M, (150, 120, 84))
    cy = sy - high * 0.68 * M
    p.blob(sx - r, cy - r * 1.05, sx + r, cy + r * 0.95, dark)
    for _ in range(6):
        dx, dy = rng.uniform(-0.6, 0.35) * r, rng.uniform(-0.75, 0.25) * r
        s = rng.uniform(0.4, 0.58) * r
        p.blob(sx + dx - s, cy + dy - s, sx + dx + s, cy + dy + s * 0.9, mid)
    for _ in range(4):
        dx, dy = rng.uniform(-0.65, -0.05) * r, rng.uniform(-0.9, -0.3) * r
        s = rng.uniform(0.2, 0.32) * r
        p.blob(sx + dx - s, cy + dy - s, sx + dx + s, cy + dy + s * 0.8, light)


def _park_tub(p: Painter, x: float, y: float, flowers: RGB) -> None:
    """A round concrete flower tub brimming with geraniums or marigolds."""
    _fg_turned(p, x, y, [(0.0, 0.5), (0.55, 0.62)], (196, 192, 182), cap=(96, 72, 52), steps=12)
    sx, sy = _fg_at(x, y, 0.55)
    p.blob(sx - 0.7 * M, sy - 0.75 * M, sx + 0.7 * M, sy + 0.2 * M, (66, 120, 56))
    for dx, dy in ((-0.35, -0.35), (0.1, -0.55), (0.35, -0.2), (-0.1, -0.1)):
        p.blob(
            sx + (dx - 0.14) * M,
            sy + (dy - 0.14) * M,
            sx + (dx + 0.14) * M,
            sy + (dy + 0.14) * M,
            flowers,
        )


def _park_lamp(p: Painter, x: float, y: float) -> None:
    """A lamp standard of the walks: a slim green post with twin globes."""
    _fg_rod(p, (x, y, 0.0), (x, y, 3.6), 0.12, (60, 92, 74))
    _fg_rod(p, (x - 0.5, y, 3.5), (x + 0.5, y, 3.5), 0.07, (60, 92, 74))
    for dx in (-0.5, 0.5):
        _fg_dot(p, (x + dx, y, 3.75), 0.24, (250, 246, 226))


def _park_bench(p: Painter, x: float, y: float, turn: float) -> None:
    """A slatted park bench painted green."""
    _fg_block(p, (x, y), turn, 1.8, 0.5, 0.42, 0.5, (70, 120, 80))
    ca, sa = math.cos(turn), math.sin(turn)
    back = (x - math.sin(turn) * -0.25, y + math.cos(turn) * -0.25)
    _fg_block(p, back, turn, 1.8, 0.08, 0.6, 0.95, (70, 120, 80))
    for s in (-0.75, 0.75):
        _fg_rod(
            p, (x + ca * s, y + sa * s, 0.0), (x + ca * s, y + sa * s, 0.42), 0.08, (50, 50, 54)
        )


def _park_visitor(p: Painter, x: float, y: float, rng: random.Random) -> None:
    """A day-tripper standing on the walks (_park_visitor_at)."""
    _park_visitor_at(p, x, y, 0.0, rng)


def _park_visitor_at(p: Painter, x: float, y: float, z: float, rng: random.Random) -> None:
    """A day-tripper of the fifties standing `z` up at (x, y): a man in shirt sleeves and a hat,
    a woman in a full skirt, or a child, now and then with a balloon on a string or candy
    floss."""
    skin = rng.choice(PARK_SKIN)
    kind = rng.random()
    h = 0.72 if kind < 0.25 else 1.0

    def at(dx: float, up: float) -> P3:
        return x + dx, y, z + up

    if kind < 0.25 or kind > 0.62:
        legs = rng.choice(((52, 56, 72), (96, 90, 80), (60, 60, 64), (150, 140, 120)))
        _fg_rod(p, at(-0.09, 0.0), at(-0.09, 0.84 * h), 0.16 * h, legs)
        _fg_rod(p, at(0.09, 0.0), at(0.09, 0.84 * h), 0.16 * h, shade(legs, 0.8))
        _fg_rod(p, at(0, 0.8 * h), at(0, 1.46 * h), 0.46 * h, rng.choice(PARK_SHIRTS))
        _fg_dot(p, at(0, 1.62 * h), 0.14 * h, skin)
        if kind > 0.62 and rng.random() < 0.6:
            hat = rng.choice(((60, 56, 52), (210, 196, 150), (120, 100, 80)))
            hx, hy = _fg_at(*at(0, 1.75))
            p.blob(hx - 0.22 * M, hy - 0.05 * M, hx + 0.22 * M, hy + 0.05 * M, hat)
            p.blob(hx - 0.13 * M, hy - 0.14 * M, hx + 0.13 * M, hy + 0.02 * M, hat)
        else:
            hair = rng.choice(((70, 50, 36), (200, 170, 110), (40, 34, 30)))
            _fg_dot(p, at(0, 1.7 * h), 0.12 * h, hair)
    else:
        skirt = rng.choice(PARK_SKIRTS)
        p.polygon(
            [
                _fg_at(*at(-0.42, 0.35)),
                _fg_at(*at(0.42, 0.35)),
                _fg_at(*at(0.16, 0.95)),
                _fg_at(*at(-0.16, 0.95)),
            ],
            skirt,
        )
        _fg_rod(p, at(-0.08, 0.0), at(-0.08, 0.35), 0.1, skin)
        _fg_rod(p, at(0.08, 0.0), at(0.08, 0.35), 0.1, shade(skin, 0.85))
        _fg_rod(p, at(0, 0.92), at(0, 1.4), 0.34, rng.choice(((246, 244, 236), skirt)))
        _fg_dot(p, at(0, 1.55), 0.13, skin)
        _fg_dot(
            p,
            at(-0.03, 1.62),
            0.13,
            rng.choice(((90, 60, 40), (210, 170, 100), (50, 40, 34), (150, 70, 40))),
        )
    if rng.random() < 0.18:
        colour = rng.choice(PARK_BALLOONS)
        top = at(0.4, 2.7 * h + 0.4)
        _fg_rod(p, at(0.22, 1.2 * h), top, 0.025, (220, 220, 216))
        _fg_dot(p, (top[0], top[1], top[2] + 0.3), 0.32, colour)
        _fg_dot(p, (top[0] - 0.1, top[1], top[2] + 0.42), 0.09, shade(colour, 1.35))
    elif rng.random() < 0.12:
        _fg_rod(p, at(0.22, 1.1 * h), at(0.3, 1.5 * h), 0.04, (230, 220, 200))
        _fg_dot(p, at(0.3, 1.62 * h), 0.22, (246, 186, 206))


def _park_hip(p: Painter, eave: Sequence[P3], ridge: tuple[P3, P3], colours: Sequence[RGB]) -> None:
    """A low hipped roof of canvas striped in `colours` from the four corners `eave` up to the
    two ends of its `ridge`, its stripes running from the eaves up to the ridge."""
    a, b, c, d = eave
    r0, r1 = ridge
    middle = tuple((a[i] + b[i] + c[i] + d[i]) / 4 for i in range(3))
    faces = ((a, b, r1, r0), (b, c, r1, r1), (c, d, r0, r1), (d, a, r0, r0))
    for e0, e1, t1, t0 in faces:
        long = math.dist(e0, e1)
        steps = max(2, round(long / 1.0))
        for k in range(steps):
            f0, f1 = k / steps, (k + 1) / steps
            low0 = tuple(e0[i] + (e1[i] - e0[i]) * f0 for i in range(3))
            low1 = tuple(e0[i] + (e1[i] - e0[i]) * f1 for i in range(3))
            high0 = tuple(t0[i] + (t1[i] - t0[i]) * f0 for i in range(3))
            high1 = tuple(t0[i] + (t1[i] - t0[i]) * f1 for i in range(3))
            quad = [low0, low1, high1, high0]
            if math.dist(high0, high1) < 1e-6:
                quad = [low0, low1, high0]
            _fg_face(
                p, quad, colours[k % len(colours)], inside=(middle[0], middle[1], middle[2] - 5)
            )


def _park_helter(p: Painter, cx: float, cy: float) -> None:
    """A helter-skelter: a tall round tower of white boards banded in red under a striped
    cone roof with a pennant, and a polished wooden slide spiralling three times round it down
    to a coconut mat at its foot."""
    top, r_in, r_out = 10.6, 1.5, 2.9
    turns = 3.0
    steps = 72
    start = -math.pi / 2

    def at(f: float, r: float, dz: float = 0.0) -> P3:
        a = start - 2 * math.pi * turns * f
        return cx + r * math.cos(a), cy + r * math.sin(a), top - 1.2 - (top - 1.9) * f + dz

    pieces = []
    for k in range(steps):
        f0, f1 = k / steps, (k + 1) / steps
        mid = start - 2 * math.pi * turns * (f0 + f1) / 2
        pieces.append((math.sin(mid), f0, f1))
    slide, side = (196, 138, 76), (232, 196, 70)

    def piece(f0: float, f1: float) -> None:
        _fg_face(p, [at(f0, r_in, 0), at(f1, r_in, 0), at(f1, r_out, 0), at(f0, r_out, 0)], slide)
        _fg_face(
            p,
            [at(f0, r_out, 0), at(f1, r_out, 0), at(f1, r_out, 0.55), at(f0, r_out, 0.55)],
            side if int(f0 * 24) % 2 else PARK_RED,
        )
        _fg_face(
            p,
            [at(f0, r_out, -0.35), at(f1, r_out, -0.35), at(f1, r_out, 0.0), at(f0, r_out, 0.0)],
            shade(slide, 0.7),
        )

    for s, f0, f1 in sorted(pieces):
        if s < 0:
            piece(f0, f1)
    _fg_turned(p, cx, cy, [(0.0, 1.55), (top, 1.3)], PARK_CREAM, steps=16)
    for z in np.arange(0.9, top, 1.4):
        _fg_band(p, cx, cy, 1.55 - 0.25 * z / top + 0.02, z, z + 0.45, PARK_RED)
    _fg_face(
        p,
        [
            (cx - 0.5, cy + 1.6, 0.0),
            (cx + 0.5, cy + 1.6, 0.0),
            (cx + 0.5, cy + 1.6, 2.0),
            (cx - 0.5, cy + 1.6, 2.0),
        ],
        (60, 46, 40),
    )
    for s, f0, f1 in sorted(pieces):
        if s >= 0:
            piece(f0, f1)
    _fg_turned(p, cx, cy, [(top, 1.45), (top + 0.4, 1.45)], PARK_RED, steps=16)
    _park_cone(p, cx, cy, top + 0.4, 2.1, top + 2.6, 0.0, (PARK_YELLOW, PARK_RED), 16)
    _fg_rod(p, (cx, cy, top + 2.5), (cx, cy, top + 3.6), 0.06, (90, 80, 70))
    p.polygon(
        [_fg_at(cx, cy, top + 3.6), _fg_at(cx + 1.2, cy, top + 3.35), _fg_at(cx, cy, top + 3.1)],
        PARK_BLUE,
    )
    end = at(1.0, (r_in + r_out) / 2)
    _fg_flat(p, _park_disc(end[0] + 0.6, end[1] + 0.6, 0.9, 8), (150, 112, 70), 0.02)


def _park_dodgems(p: Painter, cx: float, cy: float, rng: random.Random) -> None:
    """The dodgems: an open pavilion on red and white posts over a steel floor ringed by a
    rubber bumper, its flat roof edged with a frieze of coloured panels and bulbs, little cars
    in bright colours bumping about under the trolley poles, and a pay box at its corner."""
    heading = math.pi / 4
    ca, sa = math.cos(heading), math.sin(heading)
    fx, fy = sa, -ca
    long, deep, roof = 8.4, 5.6, 4.0

    def at(s: float, o: float, z: float) -> P3:
        return cx + ca * s - fx * o, cy + sa * s - fy * o, z

    floor = [
        at(-long / 2, -deep / 2, 0),
        at(long / 2, -deep / 2, 0),
        at(long / 2, deep / 2, 0),
        at(-long / 2, deep / 2, 0),
    ]
    _fg_solid(p, floor, [(q[0], q[1], 0.35) for q in floor], (120, 116, 110), (104, 108, 116))
    for k in range(7):
        o = -deep / 2 + deep * (k + 0.5) / 7
        _fg_rod(p, at(-long / 2 + 0.3, o, 0.36), at(long / 2 - 0.3, o, 0.36), 0.03, (124, 128, 136))
    cars = []
    for k in range(9):
        s, o = (
            rng.uniform(-long / 2 + 1.2, long / 2 - 1.2),
            rng.uniform(-deep / 2 + 1.0, deep / 2 - 1.0),
        )
        q = at(s, o, 0.35)
        cars.append((q[1], q, rng.uniform(0, 2 * math.pi), PARK_GONDOLAS[k % len(PARK_GONDOLAS)]))
    posts = [(s, o) for s in (-long / 2, 0.0, long / 2) for o in (-deep / 2, deep / 2)]
    for s, o in posts:
        if o < 0:
            _fg_rod(p, at(s, o, 0.35), at(s, o, roof), 0.24, PARK_RED)
    for _, q, turn, colour in sorted(cars):
        _fg_block(
            p, (q[0], q[1]), turn, 1.7, 1.1, q[2] + 0.15, q[2] + 0.6, colour, shade(colour, 1.1)
        )
        _fg_block(p, (q[0], q[1]), turn, 1.9, 1.3, q[2], q[2] + 0.18, (40, 40, 44))
        _fg_dot(
            p,
            (q[0] - math.cos(turn) * 0.2, q[1] - math.sin(turn) * 0.2, q[2] + 1.15),
            0.17,
            rng.choice(PARK_SKIN),
        )
        _fg_rod(
            p,
            (q[0] - math.cos(turn) * 0.2, q[1] - math.sin(turn) * 0.2, q[2] + 0.6),
            (q[0] - math.cos(turn) * 0.2, q[1] - math.sin(turn) * 0.2, q[2] + 1.05),
            0.3,
            rng.choice(PARK_SHIRTS),
        )
        back = (q[0] - math.cos(turn) * 0.7, q[1] - math.sin(turn) * 0.7)
        _fg_rod(p, (*back, q[2] + 0.6), (*back, roof - 0.1), 0.05, (60, 60, 64))
        _fg_dot(p, (*back, roof - 0.12), 0.08, (255, 236, 150))
    for side in (-1, 1):
        _fg_rod(
            p,
            at(-long / 2, side * deep / 2, 0.5),
            at(long / 2, side * deep / 2, 0.5),
            0.2,
            (40, 40, 44),
        )
    for s in (-long / 2, long / 2):
        _fg_rod(p, at(s, -deep / 2, 0.5), at(s, deep / 2, 0.5), 0.2, (40, 40, 44))
    for s, o in posts:
        if o > 0:
            _fg_rod(p, at(s, o, 0.35), at(s, o, roof), 0.24, PARK_RED)
            for z in np.arange(0.8, roof, 0.8):
                _fg_rod(p, at(s, o, z), at(s, o, z + 0.4), 0.26, PARK_CREAM)
    top = [
        at(-long / 2 - 0.3, -deep / 2 - 0.3, roof),
        at(long / 2 + 0.3, -deep / 2 - 0.3, roof),
        at(long / 2 + 0.3, deep / 2 + 0.3, roof),
        at(-long / 2 - 0.3, deep / 2 + 0.3, roof),
    ]
    _fg_solid(p, top, [(q[0], q[1], roof + 0.9) for q in top], PARK_CREAM, PARK_CREAM)
    eave = [(q[0], q[1], roof + 0.9) for q in top]
    ridge = (at(-long / 2 + 2.4, 0.0, roof + 2.4), at(long / 2 - 2.4, 0.0, roof + 2.4))
    _park_hip(p, eave, ridge, ((56, 166, 168), PARK_CREAM))
    for k in range(10):
        s0 = -long / 2 - 0.3 + (long + 0.6) * k / 10
        s1 = s0 + (long + 0.6) / 10
        colour = (PARK_RED, PARK_YELLOW, PARK_BLUE, PARK_GREEN, PARK_ORANGE)[k % 5]
        _fg_face(
            p,
            [
                at(s0 + 0.08, deep / 2 + 0.33, roof + 0.15),
                at(s1 - 0.08, deep / 2 + 0.33, roof + 0.15),
                at(s1 - 0.08, deep / 2 + 0.33, roof + 0.75),
                at(s0 + 0.08, deep / 2 + 0.33, roof + 0.75),
            ],
            colour,
        )
        _fg_dot(p, at(s0, deep / 2 + 0.36, roof + 0.45), 0.1, PARK_BULB)
    for k in range(7):
        o0 = -deep / 2 - 0.3 + (deep + 0.6) * k / 7
        o1 = o0 + (deep + 0.6) / 7
        colour = (PARK_YELLOW, PARK_BLUE, PARK_GREEN, PARK_ORANGE, PARK_RED)[k % 5]
        _fg_face(
            p,
            [
                at(long / 2 + 0.33, o0 + 0.08, roof + 0.15),
                at(long / 2 + 0.33, o1 - 0.08, roof + 0.15),
                at(long / 2 + 0.33, o1 - 0.08, roof + 0.75),
                at(long / 2 + 0.33, o0 + 0.08, roof + 0.75),
            ],
            colour,
        )
    for k, s in enumerate((-long / 2 + 2.4, long / 2 - 2.4)):
        _fg_rod(p, at(s, 0.0, roof + 2.4), at(s, 0.0, roof + 3.6), 0.06, (90, 80, 70))
        q = at(s, 0.0, roof + 3.6)
        p.polygon(
            [_fg_at(*q), _fg_at(q[0] + 1.0, q[1], q[2] - 0.25), _fg_at(q[0], q[1], q[2] - 0.5)],
            (PARK_YELLOW, PARK_BLUE)[k],
        )
    booth = at(-long / 2 - 1.2, deep / 2 + 0.6, 0.0)
    _park_booth(p, booth[0], booth[1], PARK_RED)


def _park_crowd(rng: random.Random, places: Sequence[tuple[float, float, float, int]]) -> list[XY]:
    """Where the visitors stand: `count` of them round each (x, y) of each place, `spread`
    metres about it."""
    out = []
    for x, y, spread, count in places:
        for _ in range(count):
            out.append((rng.gauss(x, spread), rng.gauss(y, spread * 0.6)))
    return out


def amusement_park() -> Sprite:
    """A mid-century amusement park filling its cell: a big Ferris wheel of white steel on two
    lattice A-frames with gondolas of every colour, a white wooden roller coaster winding round
    the back and the left of the site from its station up a long lift hill, round the corner and
    down its drop over camelback hills, a carousel of carved horses under a canopy striped red
    and cream, a chair swing ride whirling under a blue and white canopy, a circus big top, food
    stalls and ticket booths under striped awnings at a gate crowned by a starburst, asphalt
    walks with lamps, benches, young trees and flower tubs, and crowds everywhere."""
    rng = random.Random(1955)
    p = Painter(72, 92, (36, 62))
    site = _fg_hex(0.0)
    _park_walks(p)
    path = _park_spline(PARK_COASTER)
    solids = [
        [(x, y, z) for x, y in _park_disc(12.0, -9.0, 1.0, 6) for z in (0.0, 16.0)],
        [(x, y, z) for x, y in _park_disc(-10.0, 15.6, 6.0, 8) for z in (0.0, 7.0)],
        [(x, y, z) for x, y in _park_disc(12.0, 13.0, 6.4, 8) for z in (0.0, 6.0)],
        [(x, y, z) for x, y in _park_disc(-6.5, -6.0, 1.0, 6) for z in (0.0, 11.0)],
    ]
    _fg_shadows(p, site, solids)
    scene: list[tuple[float, Callable[[Painter], None]]] = []
    scene += _park_coaster(path, rng)
    scene.append((5.0, _park_station))
    scene.append((-9.0, lambda p: _park_wheel(p, 12.0, -9.0, rng)))
    scene.append((-6.0, lambda p: _park_swings(p, -6.5, -6.0, rng)))
    scene.append((15.6, lambda p: _park_carousel(p, -10.0, 15.6, rng)))
    scene.append((13.0, lambda p: _park_bigtop(p, 12.0, 13.0)))
    scene.append((3.0, lambda p: _park_dodgems(p, 21.4, 3.4, rng)))
    scene.append((-7.5, lambda p: _park_helter(p, 23.6, -7.6)))
    scene.append((26.6, lambda p: _park_gate(p, 0.0, 26.6)))
    for bx, colour in ((-4.6, PARK_BLUE), (4.6, PARK_GREEN)):
        scene.append((27.0, lambda p, bx=bx, colour=colour: _park_booth(p, bx, 27.0, colour)))
    stalls = (
        (-4.4, 21.0, -math.pi / 2, (PARK_RED, PARK_CREAM), (236, 226, 204), (196, 90, 60)),
        (4.4, 22.5, math.pi / 2, (PARK_BLUE, PARK_CREAM), (226, 232, 236), (246, 236, 220)),
        (
            -4.0,
            9.8,
            -math.pi / 2 - 0.4,
            ((232, 140, 170), PARK_CREAM),
            (246, 238, 236),
            (246, 186, 206),
        ),
        (6.0, 1.6, math.pi / 2 + 0.6, (PARK_YELLOW, PARK_CREAM), (230, 222, 196), (246, 226, 140)),
        (-12.2, 2.6, math.pi, (PARK_GREEN, PARK_CREAM), (236, 230, 214), (150, 96, 60)),
    )
    for sx, sy, turn, awning, body, goods in stalls:
        scene.append(
            (
                sy,
                lambda p, a=(sx, sy, turn, awning, body, goods): _park_stall(
                    p, a[0], a[1], a[2] + math.pi, a[3], a[4], a[5]
                ),
            )
        )
    trees = (
        (-15.5, 22.0),
        (-19.5, 19.0),
        (16.0, 21.0),
        (19.5, 17.0),
        (24.0, 10.0),
        (25.0, -6.0),
        (22.0, -11.0),
        (16.0, -19.5),
        (7.0, -22.5),
        (-4.5, 3.0),
        (-14.0, 8.8),
        (3.0, 13.6),
        (-13.0, -6.0),
    )
    for k, (tx, ty) in enumerate(trees):
        if _fg_inside(tx, ty, 1.5):
            scene.append(
                (
                    ty,
                    lambda p, tx=tx, ty=ty, k=k: _park_tree(
                        p, tx, ty, rng.uniform(5.5, 7.0), rng, k
                    ),
                )
            )
    for tx, ty, colour in (
        (-3.2, 25.2, (214, 50, 50)),
        (3.2, 25.2, (240, 190, 50)),
        (-5.6, 6.5, (214, 50, 50)),
        (5.6, 6.5, (246, 240, 230)),
        (-2.9, 15.0, (240, 190, 50)),
        (2.9, 11.0, (214, 50, 50)),
    ):
        scene.append((ty, lambda p, tx=tx, ty=ty, colour=colour: _park_tub(p, tx, ty, colour)))
    for lx, ly in ((-2.9, 19.0), (2.9, 17.0), (-2.9, 12.0), (5.2, 0.0), (-9.0, 5.8)):
        scene.append((ly, lambda p, lx=lx, ly=ly: _park_lamp(p, lx, ly)))
    for bx, by, turn in ((2.8, 21.5, math.pi / 2), (-6.0, 11.0, 0.3), (-15.0, 6.0, 0.0)):
        scene.append((by, lambda p, bx=bx, by=by, turn=turn: _park_bench(p, bx, by, turn)))
    places = (
        (0.0, 22.0, 1.6, 22),
        (0.0, 29.0, 2.6, 14),
        (0.0, 8.0, 3.2, 22),
        (-8.0, 5.2, 3.0, 14),
        (-20.2, 5.4, 1.2, 8),
        (-10.0, 22.6, 1.8, 7),
        (4.0, 2.0, 2.2, 10),
        (8.6, -4.0, 1.8, 7),
        (15.5, 4.8, 1.6, 9),
        (7.4, 18.5, 1.6, 8),
        (-2.0, -1.0, 2.0, 6),
    )
    for vx, vy in _park_crowd(rng, places):
        if _fg_inside(vx, vy, 1.6):
            scene.append((vy, lambda p, vx=vx, vy=vy: _park_visitor(p, vx, vy, rng)))
    for _, draw in sorted(scene, key=lambda item: item[0]):
        draw(p)
    return p.sprite()
