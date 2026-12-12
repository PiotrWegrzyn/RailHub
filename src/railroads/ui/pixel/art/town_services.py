"""The hospital, the hotel and the tavern of a town, built like models on a layout and measured in
metres by the house (parts.METRE): `u` along the lit walls, `v` back along the shaded ones.

The hospital is a Victorian pavilion hospital of red brick dressed in cream stone: two long ward
pavilions of two storeys with tall sash windows under slate roofs, louvred ventilators along
their ridges and a sanitary turret at each outer corner, glazed corridors joining them to the
administration block in the middle, three storeys under a hipped roof crowned by a clock turret
and a lead cupola; before it a stone porch with a small red cross over its arch, a horse
ambulance at the door, and a garden behind iron railings with lawns, flower beds, benches,
nurses in white aprons and patients taking the air.

The hotel is a grand railway hotel of the Second Empire: five storeys of cream stucco over a
rusticated ground floor, end pavilions under tall slated pavilion roofs with iron cresting, a
mansard with dormers between them, a row of iron balconies on its first floor and boxes of
geraniums at its windows; over its door an iron and glass canopy hung with lit lanterns, a
doorman in livery under it, a porter with trunks, guests, bay trees in tubs and a carriage and
pair waiting at the kerb.

The tavern is a coaching inn: a long two-storey house whose upper floor of close-set dark oak
and amber plaster juts over a ground floor of warm brick, under an old tiled roof with dormers
and a great chimney breast up its gable; a carriage arch through it to the stable yard, a
weatherboarded stable range behind with a horse looking over its door, a painted sign of a
foaming tankard swinging from an iron bracket, a lit bow window, barrels by the door, benches
and tables of drinkers out front, and a brewer's dray loaded with casks."""

import itertools
import math
import random
from collections.abc import Callable

import numpy as np

from railroads.ui.pixel.art.arms_and_rails import _block, _cylinder, _rod3, _straight, _turned3
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import (
    SHADED,
    SOIL,
    Face,
    Frame,
    Roof,
    Slope,
    Wall,
    _blooms,
    _brickwork,
    _caps,
    _casement,
    _door,
    _gutter,
    _hall,
    _hedge,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
    _stack,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

type Ground = tuple[float, float, float, float]
type Local = Callable[[float, float, float], tuple[float, float, float]]

TS_SKIN: RGB = (228, 186, 154)
TS_HAIR: RGB = (84, 60, 42)
TS_IRON: RGB = (40, 42, 46)
TS_LIT: RGB = (255, 222, 140)
TS_GLOW: RGB = (255, 200, 110)


# Shared pieces ------------------------------------------------------------------------------
def _ts_frame(u: float, v: float) -> Frame:
    """The frame whose ground point (u, v) falls on the sprite's anchor."""
    return Frame(-(u + v) * M, -(u - v) * M / 2)


def _ts_flat(
    p: Painter, f: Frame, corners: list[tuple[float, float]], colour: RGB, z: float = 0.0
) -> None:
    """A flat patch through `corners` (u, v), `z` up."""
    p.polygon([f.at(u, v, z) for u, v in corners], colour)


def _ts_rect(p: Painter, f: Frame, ground: Ground, colour: RGB, z: float = 0.0) -> None:
    u0, u1, v0, v1 = ground
    _ts_flat(p, f, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], colour, z)


def _ts_oval_ground(
    p: Painter, f: Frame, u: float, v: float, ru: float, rv: float, colour: RGB, z: float = 0.0
) -> None:
    """A flat oval on the ground round (u, v), `ru` along u and `rv` along v."""
    p.polygon(
        [
            f.at(u + ru * math.cos(t), v + rv * math.sin(t), z)
            for t in np.linspace(0, 2 * math.pi, 25)
        ],
        colour,
    )


def _ts_worn(
    p: Painter, f: Frame, corners: list[tuple[float, float]], surface: str, seed: int
) -> None:
    """`surface` laid over `corners` (u, v), its edge worn away into the grass, whole in the
    middle where wheels and feet keep the grass off."""
    lay_ground(p, f, corners, surface, fray=0.5, seed=seed)
    cu = sum(u for u, _ in corners) / len(corners)
    cv = sum(v for _, v in corners) / len(corners)
    core = [(cu + (u - cu) * 0.75, cv + (v - cv) * 0.75) for u, v in corners]
    lay_ground(p, f, core, surface, fray=1.5, seed=seed + 1)


def _ts_cast(p: Painter, f: Frame, ground: Ground, reach: float, k: float = 0.28) -> None:
    """The shadow a block on `ground` casts `reach` metres over the ground beyond its shaded
    wall, the light coming from the top left."""
    u0, u1, v0, v1 = ground
    corners = [
        (u0, v0),
        (u1, v0),
        (u1 + reach, v0 + reach * 0.5),
        (u1 + reach, v1 + reach * 0.5),
        (u0 + reach, v1 + reach * 0.5),
        (u0, v1),
    ]
    p.glaze([f.at(u, v) for u, v in corners], (20, 18, 30), k)


def _ts_mottle(
    p: Painter, f: Frame, ground: Ground, colour: RGB, rng: random.Random, count: int, size: float
) -> None:
    """Soft specks of `colour` scattered over `ground`, as wear and weathering leave them."""
    u0, u1, v0, v1 = ground
    blobs = []
    for _ in range(count):
        x, y = f.at(rng.uniform(u0, u1), rng.uniform(v0, v1))
        r = rng.uniform(0.5, 1.0) * size * M
        blobs.append((x - r, y - r * 0.5, x + r, y + r * 0.5))
    p.soft(blobs, colour, 0.45, 0.1 * M)


def _ts_hip(
    p: Painter,
    f: Frame,
    ground: Ground,
    high: float,
    rise: float,
    colour: RGB,
    rng: random.Random,
    *,
    eave: float = 0.4,
    cover: str = "slate",
    fascia: RGB | None = None,
) -> tuple[Slope, Slope]:
    """A hipped roof over a block on `ground` whose walls stand `high`, its ridge `rise` over
    their tops: the back and left planes first, then the front and right ones with capping
    along the hips and ridge and a gutter along their eaves. Returns the front and right
    planes."""
    u0, u1, v0, v1 = ground
    a0, a1, b0, b1 = u0 - eave, u1 + eave, v0 - eave, v1 + eave
    long, deep = a1 - a0, b1 - b0
    h = min(long, deep) / 2
    k = (rise - 0.12) / (h - eave)
    ze = high + 0.12 - eave * k
    long_top = ((0.0, 0.0), (h, h), (long - h, h), (long, 0.0))
    deep_top = ((0.0, 0.0), (h, h), (deep - h, h), (deep, 0.0))
    front = Slope((a0, b0, ze), (1, 0), (0, 1), k, long, long_top)
    back = Slope((a1, b1, ze), (-1, 0), (0, -1), k, long, long_top)
    right = Slope((a1, b0, ze), (0, 1), (-1, 0), k, deep, deep_top)
    left = Slope((a0, b1, ze), (0, -1), (1, 0), k, deep, deep_top)
    _roof_plane(p, f, back, shade(colour, 0.6), cover, rng)
    _roof_plane(p, f, left, shade(colour, 0.9), cover, rng)
    _roof_plane(p, f, front, colour, cover, rng)
    _roof_plane(p, f, right, shade(colour, SHADED), cover, rng)
    _caps(p, f, front, shade(colour, 0.95))
    _caps(p, f, right, shade(colour, 0.85))
    board = fascia or shade(colour, 0.8)
    _gutter(p, f, front, board, 1)
    _gutter(p, f, right, board, SHADED)
    return front, right


def _ts_oval(
    p: Painter,
    f: Frame,
    at: Local,
    a: float,
    h: float,
    ra: float,
    rh: float,
    colour: RGB,
    s: float = 0.0,
    tilt: float = 0.0,
) -> None:
    """An oval upright in a local frame's plane, round (a, h), `ra` along and `rh` up it,
    turned `tilt` radians."""
    points = []
    for t in np.linspace(0, 2 * math.pi, 19)[:-1]:
        da, dh = ra * math.cos(t), rh * math.sin(t)
        ca, sa = math.cos(tilt), math.sin(tilt)
        points.append(f.at(*at(a + da * ca - dh * sa, s, h + da * sa + dh * ca)))
    p.polygon(points, colour)


def _ts_wheel(
    p: Painter, f: Frame, at: Local, a: float, s: float, r: float, rim: RGB, spokes: int = 10
) -> None:
    """A spoked cart wheel `r` round upright at `a` along a local frame, `s` out of it."""
    outer = [
        at(a + r * math.cos(t), s, r + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)
    ]
    inner = [
        at(a + r * 0.8 * math.cos(t), s, r + r * 0.8 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 21)
    ]
    p.polygon([f.at(*q) for q in outer] + [f.at(*q) for q in inner[::-1]], shade(rim, 0.75))
    for n in range(spokes):
        t = 2 * math.pi * n / spokes
        _rod3(
            p,
            f,
            at(a, s, r),
            at(a + r * 0.82 * math.cos(t), s, r + r * 0.82 * math.sin(t)),
            0.045,
            rim,
        )
    hub = [
        at(a + 0.1 * math.cos(t), s + 0.03, r + 0.1 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 9)
    ]
    p.polygon([f.at(*q) for q in hub], shade(rim, 0.6))


def _ts_horse(
    p: Painter,
    f: Frame,
    at: Local,
    coat: RGB,
    mane: RGB,
    *,
    socks: bool = False,
    head_down: bool = False,
) -> None:
    """A horse in harness standing in a local frame, its head towards +a, 2.4 m from nose to
    tail and 1.6 m at the withers: legs with dark hooves, a deep barrel, an arched neck under its
    mane, a long head with pricked ears, a full tail, a black collar and breeching."""
    far, near = shade(coat, 0.7), coat
    hoof = (38, 34, 32)
    for a, s in ((-0.55, -0.2), (0.55, -0.2)):
        _rod3(p, f, at(a, s, 0.05), at(a, s, 1.0), 0.15, far)
        _rod3(p, f, at(a, s, 0.0), at(a, s, 0.12), 0.18, hoof)
    _rod3(p, f, at(-0.92, 0, 1.35), at(-1.08, 0, 0.62), 0.2, mane)
    _ts_oval(p, f, at, -0.02, 1.2, 0.8, 0.34, near)
    _ts_oval(p, f, at, -0.52, 1.24, 0.38, 0.36, shade(near, 1.04))
    _ts_oval(p, f, at, 0.5, 1.22, 0.36, 0.38, near)
    _ts_oval(p, f, at, -0.1, 1.42, 0.62, 0.1, shade(near, 1.18))
    neck_top = 1.75 if head_down else 2.05
    neck = [at(0.42, 0, 1.4), at(0.8, 0, neck_top), at(1.06, 0, neck_top - 0.05), at(0.92, 0, 1.18)]
    p.polygon([f.at(*q) for q in neck], near)
    _rod3(p, f, at(0.48, 0.02, 1.58), at(0.88, 0.02, neck_top + 0.06), 0.13, mane)
    hy = neck_top - 0.2
    _ts_oval(p, f, at, 1.2, hy, 0.33, 0.12, near, tilt=-0.8)
    _ts_oval(p, f, at, 1.38, hy - 0.22, 0.08, 0.08, shade(near, 0.72))
    _rod3(p, f, at(0.98, 0, neck_top), at(0.95, 0, neck_top + 0.22), 0.07, near)
    for a, s in ((-0.62, 0.2), (0.48, 0.2)):
        _rod3(p, f, at(a, s, 0.05), at(a, s, 1.02), 0.16, near)
        _rod3(p, f, at(a, s, 0.0), at(a, s, 0.12), 0.19, hoof)
        if socks:
            _rod3(p, f, at(a, s, 0.12), at(a, s, 0.34), 0.19, (236, 230, 218))
    strap = (44, 34, 28)
    _rod3(p, f, at(0.62, 0.05, 1.02), at(0.8, 0.05, neck_top - 0.1), 0.22, strap)
    _rod3(p, f, at(0.7, 0.06, 1.42), at(-0.55, 0.06, 1.42), 0.07, strap)
    _rod3(p, f, at(-0.1, 0.06, 1.58), at(-0.1, 0.06, 0.9), 0.12, strap)
    _rod3(p, f, at(0.72, 0.07, 1.22), at(0.86, 0.07, neck_top - 0.14), 0.06, (214, 176, 84))


def _ts_person(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB,
    *,
    legs: RGB = (50, 50, 58),
    hat: str = "",
    hat_colour: RGB = (34, 32, 36),
    skirt: bool = False,
    apron: RGB | None = None,
    z: float = 0.0,
    seated: bool = False,
    carry: RGB | None = None,
    tall: float = 1.75,
) -> None:
    """Someone `tall` metres standing at (u, v, z), or sitting there on a seat with `seated`:
    legs or a long skirt, a coat lit on the left, an apron if given, a head with a top hat,
    a bowler, a cap, a bonnet or bare, and something held out in `carry`, such as a tankard."""
    x, y = f.at(u, v, z)
    k = tall / 1.75
    m = M * k

    def pt(a: float, b: float) -> Point:
        return x + a * m, y - b * m

    if seated:
        knee = pt(0.32, 0.02)
        _bar(p, pt(-0.04, 0.05), knee, 0.2 * m, shade(legs, 0.9))
        _bar(p, knee, (knee[0] + 0.02 * m, knee[1] + 0.45 * m), 0.15 * m, shade(legs, 0.75))
        waist = 0.12
    elif skirt:
        p.polygon([pt(-0.3, 0.0), pt(0.3, 0.0), pt(0.18, 0.95), pt(-0.18, 0.95)], coat)
        p.polygon([pt(0.06, 0.0), pt(0.3, 0.0), pt(0.18, 0.95), pt(0.06, 0.95)], shade(coat, 0.78))
        if apron is not None:
            p.polygon([pt(-0.2, 0.08), pt(0.14, 0.08), pt(0.1, 0.95), pt(-0.14, 0.95)], apron)
        waist = 0.92
    else:
        _bar(p, pt(-0.09, 0.0), pt(-0.09, 0.86), 0.16 * m, shade(legs, 0.9))
        _bar(p, pt(0.09, 0.0), pt(0.09, 0.86), 0.16 * m, shade(legs, 0.7))
        waist = 0.8
    top = waist + 0.62
    p.polygon([pt(-0.24, waist), pt(0.24, waist), pt(0.21, top), pt(-0.21, top)], coat)
    p.polygon([pt(0.05, waist), pt(0.24, waist), pt(0.21, top), pt(0.05, top)], shade(coat, 0.76))
    if apron is not None:
        p.polygon(
            [pt(-0.13, waist), pt(0.1, waist), pt(0.08, top - 0.12), pt(-0.11, top - 0.12)], apron
        )
    if not skirt and not seated and apron is None:
        p.polygon(
            [pt(-0.24, waist), pt(0.24, waist), pt(0.25, waist - 0.18), pt(-0.25, waist - 0.18)],
            shade(coat, 0.9),
        )
    if carry is not None:
        hand = pt(-0.34, waist + 0.25)
        _bar(p, pt(-0.18, top - 0.08), hand, 0.12 * m, shade(coat, 0.9))
        p.polygon(
            [
                (hand[0] - 0.11 * m, hand[1] - 0.2 * m),
                (hand[0] + 0.05 * m, hand[1] - 0.2 * m),
                (hand[0] + 0.05 * m, hand[1] + 0.02 * m),
                (hand[0] - 0.11 * m, hand[1] + 0.02 * m),
            ],
            carry,
        )
    head = top + 0.02
    p.blob(*pt(-0.12, head + 0.27), *pt(0.12, head), TS_SKIN)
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
                pt(0.13, head + 0.55),
                pt(-0.11, head + 0.55),
            ],
            hat_colour,
        )
    elif hat == "bowler":
        p.blob(*pt(-0.19, head + 0.3), *pt(0.19, head + 0.2), hat_colour)
        p.blob(*pt(-0.12, head + 0.42), *pt(0.12, head + 0.22), hat_colour)
    elif hat == "cap":
        p.blob(*pt(-0.14, head + 0.36), *pt(0.14, head + 0.2), hat_colour)
    elif hat == "bonnet":
        p.blob(*pt(-0.17, head + 0.36), *pt(0.15, head + 0.12), hat_colour)
    else:
        p.blob(*pt(-0.13, head + 0.3), *pt(0.13, head + 0.17), hat_colour)


def _ts_tree(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    rng: random.Random,
    high: float = 9.0,
    leaves: RGB = (58, 98, 48),
) -> None:
    """A broad-leaved tree `high` metres tall on (u, v): a trunk and a round crown of clumps lit
    from the top left."""
    x, y = f.at(u, v)
    p.blob(x - 1.6 * M, y - 0.5 * M, x + 2.6 * M, y + 0.9 * M, (36, 52, 30), 90)
    _bar(p, (x, y), (x, y - high * 0.42 * M), 0.34 * M, (92, 70, 50))
    _bar(p, (x - 0.06 * M, y), (x - 0.06 * M, y - high * 0.42 * M), 0.12 * M, (118, 92, 66))
    cx, cy = x, y - high * 0.64 * M
    r = high * 0.3 * M
    p.blob(cx - r, cy - r * 1.05, cx + r, cy + r * 0.95, shade(leaves, 0.82))
    for _ in range(16):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.1, 0.72)
        bx, by = cx + r * d * math.cos(a), cy + r * d * math.sin(a) * 0.95
        rr = r * rng.uniform(0.28, 0.42)
        lit = -(bx - cx) - (by - cy)
        tone = 1.32 if lit > 0.3 * r else 1.1 if lit > -0.2 * r else 0.88
        p.blob(bx - rr, by - rr, bx + rr, by + rr, shade(leaves, tone))
    for _ in range(7):
        a, d = rng.uniform(2.2, 4.2), rng.uniform(0.4, 0.8)
        bx, by = cx + r * d * math.cos(a), cy + r * d * math.sin(a)
        rr = r * 0.12
        p.blob(bx - rr, by - rr, bx + rr, by + rr, shade(leaves, 1.5))


# The hospital -------------------------------------------------------------------------------
HOSP_BRICK: RGB = (172, 80, 58)
HOSP_STONE: RGB = (228, 214, 184)
HOSP_SLATE: RGB = (86, 92, 106)
HOSP_LEAD: RGB = (118, 126, 132)
HOSP_COPPER: RGB = (112, 160, 138)
HOSP_WHITE: RGB = (244, 242, 236)
HOSP_GLASS: RGB = (62, 78, 102)
HOSP_RED: RGB = (206, 34, 40)
HOSP_GILT: RGB = (226, 186, 84)
HOSP_NURSE: RGB = (92, 116, 160)
HOSP_GOWN: tuple[RGB, ...] = ((150, 58, 52), (82, 96, 132), (120, 104, 82))


def _hosp_window(p: Painter, face: Face, s: float, z0: float, z1: float, wide: float) -> None:
    """A tall sash window in a brick wall under a segmental head of cream stone with a keystone,
    on a stone sill."""
    _casement(
        p,
        face,
        s,
        z0,
        z1,
        wide,
        HOSP_BRICK,
        HOSP_WHITE,
        glass=HOSP_GLASS,
        bars="sash",
        sill=HOSP_STONE,
    )
    half = wide / 2
    outer = [
        face.at(s + (half + 0.16) * math.cos(t), z1 + 0.02 + 0.36 * math.sin(t))
        for t in np.linspace(0, math.pi, 9)
    ]
    inner = [
        face.at(s + half * math.cos(t), z1 + 0.02 + 0.18 * math.sin(t))
        for t in np.linspace(math.pi, 0, 9)
    ]
    p.polygon(outer + inner, face.tone(HOSP_STONE))
    _pane(p, face, s - 0.1, s + 0.1, z1 + 0.12, z1 + 0.44, HOSP_STONE, o=0.03, k=1.06)


def _hosp_walls(
    p: Painter,
    f: Frame,
    ground: Ground,
    high: float,
    floors: tuple[float, ...],
    rng: random.Random,
) -> tuple[Face, Face]:
    """A block of red brick on `ground` `high` tall: a stone plinth, a stone band at each of
    `floors`, stone quoins at its corners, and a stone cornice under its eaves."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, 0, high, HOSP_BRICK, None)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _brickwork(p, Wall(face, long, high), 0.7, high, HOSP_BRICK, rng)
        _pane(p, face, 0, long, 0, 0.7, HOSP_STONE, k=0.86)
        _ledge(p, face, -0.03, long + 0.03, 0.72, 0.08, 0.1, HOSP_STONE)
        for z in floors:
            _ledge(p, face, -0.03, long + 0.03, z, 0.1, 0.22, HOSP_STONE)
        z, k = 0.75, 0
        while z + 0.45 <= high - 0.3:
            wide = 0.5 if k % 2 == 0 else 0.3
            for a, b in ((0.0, wide), (long - wide, long)):
                _pane(p, face, a, b, z, z + 0.45, HOSP_STONE)
                _rod(p, face, (a, z + 0.45), (b, z + 0.45), 0.03, shade(HOSP_STONE, 0.8))
            z, k = z + 0.45, k + 1
        _ledge(p, face, -0.1, long + 0.1, high, 0.24, 0.3, HOSP_STONE)
        _shadow(p, face, 0, long, high - 0.75, high - 0.3, 0.16)
    return lit, side


def _hosp_vent(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A louvred ventilator on a ward's ridge: a little timber box with slats under a lead
    pyramid cap."""
    g = (u - 0.6, u + 0.6, v - 0.45, v + 0.45)
    lit, side = _hall(p, f, g, z - 0.4, z + 0.9, HOSP_WHITE, None)
    for face, long in ((lit, 1.2), (side, 0.9)):
        for k in range(4):
            zz = z - 0.1 + k * 0.24
            _rod(p, face, (0.08, zz), (long - 0.08, zz + 0.1), 0.06, shade(HOSP_WHITE, 0.55))
    cap = Slope(
        (u - 0.75, v - 0.6, z + 0.9),
        (1, 0),
        (0, 1),
        0.9,
        1.5,
        ((0, 0), (0.6, 0.6), (0.9, 0.6), (1.5, 0)),
    )
    _roof_plane(p, f, cap, HOSP_LEAD, "seam", random.Random(1))
    capr = Slope(
        (u + 0.75, v - 0.6, z + 0.9), (0, 1), (-1, 0), 0.9, 1.2, ((0, 0), (0.6, 0.6), (1.2, 0))
    )
    _roof_plane(p, f, capr, shade(HOSP_LEAD, SHADED), "seam", random.Random(2))


def _hosp_stack(p: Painter, f: Frame, u: float, v: float, z0: float, z1: float) -> None:
    """A tall chimney stack of red brick banded in stone, with a corbelled stone cap and two
    buff pots."""
    g = (u - 0.45, u + 0.45, v - 0.7, v + 0.7)
    lit, side = _hall(p, f, g, z0, z1, HOSP_BRICK, None)
    for face, long in ((lit, 0.9), (side, 1.4)):
        _pane(p, face, 0, long, z1 - 1.3, z1 - 1.1, HOSP_STONE)
    _hall(
        p,
        f,
        (u - 0.58, u + 0.58, v - 0.83, v + 0.83),
        z1,
        z1 + 0.28,
        HOSP_STONE,
        shade(HOSP_STONE, 1.05),
    )
    for dv in (-0.35, 0.35):
        _turned3(
            p,
            f,
            (u, v + dv, z1 + 0.28),
            [(0.0, 0.16), (0.45, 0.12), (0.5, 0.15)],
            (206, 176, 128),
            (46, 38, 34),
        )


def _hosp_ward(p: Painter, f: Frame, ground: Ground, rng: random.Random, tower: str) -> None:
    """A ward pavilion of two storeys, each a long ward lit by tall sash windows down its lit
    wall, under a hipped slate roof with ventilators on its ridge and a stack in its middle."""
    u0, u1, v0, v1 = ground
    high = 8.8
    _ts_cast(p, f, ground, 3.5)
    lit, side = _hosp_walls(p, f, ground, high, (4.6,), rng)
    long, deep = u1 - u0, v1 - v0
    start = 4.0 if tower == "left" else 0.9
    end = long - 0.9 if tower == "left" else long - 4.0
    count = 6
    for k in range(count):
        s = start + (end - start) * (k + 0.5) / count
        _hosp_window(p, lit, s, 1.5, 3.85, 1.05)
        _hosp_window(p, lit, s, 5.4, 7.85, 1.05)
    for s in (deep * 0.25, deep * 0.5, deep * 0.75):
        _hosp_window(p, side, s, 1.5, 3.85, 1.05)
        _hosp_window(p, side, s, 5.4, 7.85, 1.05)
    _front, _ = _ts_hip(p, f, ground, high, 3.6, HOSP_SLATE, rng, eave=0.45, fascia=HOSP_WHITE)
    ridge_z = high + 3.6
    vm = (v0 + v1) / 2
    _hosp_stack(p, f, (u0 + u1) / 2, vm, ridge_z - 0.6, ridge_z + 2.2)
    for du in (-4.2, 4.2):
        _hosp_vent(p, f, (u0 + u1) / 2 + du, vm, ridge_z - 0.05)


def _hosp_turret_corner(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """A sanitary turret at the outer corner of a ward: a square tower of brick a storey over
    the ward, narrow windows, a stone band and a steep pyramid roof of slate with a finial."""
    u0, u1, v0, v1 = ground
    high = 10.6
    _ts_cast(p, f, ground, 3.0)
    lit, side = _hosp_walls(p, f, ground, high, (4.6, 8.8), rng)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        for z0, z1 in ((1.6, 3.7), (5.4, 7.6), (9.25, 10.05)):
            _hosp_window(p, face, long / 2, z0, z1, 0.62 if z1 < 10 else 0.5)
    _ts_hip(p, f, ground, high, 3.4, shade(HOSP_SLATE, 0.95), rng, eave=0.3, fascia=HOSP_WHITE)
    x, y = f.at((u0 + u1) / 2, (v0 + v1) / 2, high + 3.4)
    _bar(p, (x, y + 0.1 * M), (x, y - 1.0 * M), 0.1 * M, TS_IRON)
    p.blob(x - 0.14 * M, y - 1.2 * M, x + 0.14 * M, y - 0.92 * M, HOSP_GILT)


def _hosp_link(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """A corridor of one storey joining a ward to the middle block: brick, a row of windows and
    a lead flat roof behind a stone parapet."""
    u0, u1, _v0, _v1 = ground
    high = 4.4
    lit, _side = _hosp_walls(p, f, ground, high, (), rng)
    for s in (0.55, 1.45):
        _hosp_window(p, lit, s * (u1 - u0) / 2, 1.3, 3.2, 0.62)
    _ts_rect(p, f, ground, shade(HOSP_LEAD, 0.95), high + 0.32)


def _hosp_clock(p: Painter, face: Face, s: float, z: float, r: float) -> None:
    """A clock face on a wall: a white dial in a gilt rim, hour marks and black hands at ten
    past two."""
    a = face.at

    def ring(radius: float) -> list[Point]:
        return [
            a(s + radius * math.cos(t), z + radius * math.sin(t), 0.04)
            for t in np.linspace(0, 2 * math.pi, 25)
        ]

    p.polygon(ring(r * 1.14), face.tone(HOSP_GILT))
    p.polygon(ring(r), face.tone(HOSP_WHITE, 1.05))
    for n in range(12):
        t = 2 * math.pi * n / 12
        _rod(
            p,
            face,
            (s + r * 0.78 * math.cos(t), z + r * 0.78 * math.sin(t)),
            (s + r * 0.92 * math.cos(t), z + r * 0.92 * math.sin(t)),
            0.04,
            (40, 40, 44),
            0.05,
        )
    _rod(
        p,
        face,
        (s, z),
        (s + r * 0.45 * math.cos(math.radians(30)), z + r * 0.45 * math.sin(math.radians(30))),
        0.07,
        (30, 30, 34),
        0.06,
    )
    _rod(
        p,
        face,
        (s, z),
        (
            s + r * 0.78 * math.cos(math.radians(30 - 0)),
            z + r * 0.0 + r * 0.78 * math.sin(math.radians(60)),
        ),
        0.05,
        (30, 30, 34),
        0.06,
    )


def _hosp_cupola(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """The clock turret over the middle block: a square stage of stone with a clock on its two
    faces to the eye, a cornice, an open octagonal lantern of white columns round a bell, a
    copper dome gone green and a gilt ball and weathervane."""
    g = (u - 1.15, u + 1.15, v - 1.15, v + 1.15)
    top = z + 2.9
    lit, side = _hall(p, f, g, z, top, HOSP_STONE, None)
    for face in (lit, side):
        _pane(p, face, 0, 2.3, z, z + 0.35, HOSP_STONE, k=0.85)
        _hosp_clock(p, face, 1.15, z + 1.6, 0.72)
        _ledge(p, face, -0.12, 2.42, top, 0.16, 0.24, HOSP_WHITE)
    _ts_rect(p, f, (u - 1.27, u + 1.27, v - 1.27, v + 1.27), shade(HOSP_LEAD, 1.1), top + 0.02)
    lz0, lz1 = top + 0.15, top + 1.9
    _cylinder(p, f, (u, v, lz0), (u, v, lz1), 0.82, (60, 54, 50), steps=12)
    x, y = f.at(u, v, lz0 + 0.85)
    p.polygon(
        [
            (x - 0.3 * M, y + 0.35 * M),
            (x + 0.3 * M, y + 0.35 * M),
            (x + 0.2 * M, y - 0.2 * M),
            (x - 0.2 * M, y - 0.2 * M),
        ],
        (196, 150, 70),
    )
    for n in range(8):
        t = 2 * math.pi * n / 8 + math.pi / 8
        cu, cv = u + 0.9 * math.cos(t), v + 0.9 * math.sin(t)
        if (cu - u) - (cv - v) > -0.3:
            _rod3(p, f, (cu, cv, lz0), (cu, cv, lz1), 0.16, HOSP_WHITE)
    _turned3(p, f, (u, v, lz0 - 0.05), [(0.0, 1.05), (0.15, 1.05)], HOSP_WHITE)
    _turned3(p, f, (u, v, lz1), [(0.0, 1.05), (0.22, 1.08)], HOSP_WHITE)
    dome = [
        (0.0, 1.0),
        (0.3, 0.98),
        (0.65, 0.84),
        (0.95, 0.6),
        (1.2, 0.36),
        (1.4, 0.2),
        (1.6, 0.1),
        (1.75, 0.07),
    ]
    _turned3(p, f, (u, v, lz1 + 0.22), dome, HOSP_COPPER, shade(HOSP_COPPER, 1.2))
    tip = lz1 + 0.22 + 1.75
    x, y = f.at(u, v, tip)
    p.blob(x - 0.18 * M, y - 0.36 * M, x + 0.18 * M, y, HOSP_GILT)
    _bar(p, (x, y - 0.3 * M), (x, y - 1.3 * M), 0.07 * M, TS_IRON)
    _bar(p, (x - 0.35 * M, y - 0.9 * M), (x + 0.35 * M, y - 0.9 * M), 0.05 * M, TS_IRON)
    p.polygon(
        [
            (x, y - 1.25 * M),
            (x + 0.6 * M, y - 1.12 * M),
            (x + 0.45 * M, y - 1.0 * M),
            (x - 0.1 * M, y - 1.05 * M),
        ],
        HOSP_GILT,
    )


def _hosp_admin(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The administration block in the middle: three storeys of brick and stone, a frontispiece
    of three bays under a stone pediment, tall windows, a hipped slate roof and the clock turret
    on it."""
    u0, u1, v0, v1 = ground
    high = 12.4
    _ts_cast(p, f, ground, 4.5)
    lit, side = _hosp_walls(p, f, ground, high, (4.6, 8.6), rng)
    long, deep = u1 - u0, v1 - v0
    for s in (1.4, long - 1.4):
        for z0, z1 in ((1.5, 3.85), (5.3, 7.75), (9.2, 11.3)):
            _hosp_window(p, lit, s, z0, z1, 1.0)
    for s in (deep * 0.2, deep * 0.5, deep * 0.8):
        for z0, z1 in ((1.5, 3.85), (5.3, 7.75), (9.2, 11.3)):
            _hosp_window(p, side, s, z0, z1, 1.0)
    fu0, fu1 = u0 + 2.7, u1 - 2.7
    fl, _fs = _hosp_walls(p, f, (fu0, fu1, v0 - 0.4, v0 + 1.0), high + 0.3, (4.6, 8.6), rng)
    for s in (0.85, (fu1 - fu0) / 2, fu1 - fu0 - 0.85):
        _hosp_window(p, fl, s, 5.3, 7.75, 0.82)
        _hosp_window(p, fl, s, 9.2, 11.3, 0.82)
    _door(
        p, fl, (fu1 - fu0) / 2, 1.5, 0.75, 2.9, HOSP_BRICK, (70, 48, 36), HOSP_WHITE, fanlight=True
    )
    _ts_hip(p, f, ground, high, 3.4, HOSP_SLATE, rng, eave=0.45, fascia=HOSP_WHITE)
    w = fu1 - fu0 + 0.3
    a = fl.at
    zp = high + 0.3
    p.polygon([a(-0.15, zp), a(w - 0.15, zp), a(w / 2 - 0.15, zp + 1.5)], fl.tone(HOSP_STONE))
    p.polygon(
        [a(0.35, zp + 0.18), a(w - 0.65, zp + 0.18), a(w / 2 - 0.15, zp + 1.15)],
        fl.tone(HOSP_STONE, 0.9),
    )
    _bar(p, a(-0.3, zp, 0.12), a(w / 2 - 0.15, zp + 1.62, 0.12), 0.2 * M, shade(HOSP_STONE, 1.08))
    _bar(p, a(w / 2 - 0.15, zp + 1.62, 0.12), a(w, zp, 0.12), 0.2 * M, shade(HOSP_STONE, 0.95))
    x, y = a(w / 2 - 0.15, zp + 0.6)
    p.ellipse(x - 0.38 * M, y - 0.38 * M, x + 0.38 * M, y + 0.38 * M, HOSP_WHITE)
    _hosp_cupola(p, f, (u0 + u1) / 2, (v0 + v1) / 2 - 0.8, high + 2.2)


def _hosp_porch(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The stone porch before the door: an arch to the front for carriages and one to the side,
    rusticated piers, a balustrade along its flat roof, and over its front arch a small red
    cross on a white roundel."""
    u0, u1, v0, v1 = ground
    high = 4.2
    _ts_cast(p, f, ground, 2.6, 0.24)
    lit, side = _hall(p, f, ground, 0, high, HOSP_STONE, None)
    long, deep = u1 - u0, v1 - v0
    dark = (54, 46, 44)
    for face, width, wide in ((lit, long, 3.0), (side, deep, 2.0)):
        z = 0.42
        while z < high - 0.5:
            _rod(p, face, (0, z), (width, z), 0.04, shade(HOSP_STONE, 0.8))
            z += 0.42
        mid = width / 2
        spring = 2.6
        arch = [
            face.at(mid + wide / 2 * math.cos(t), spring + wide / 2 * 0.75 * math.sin(t))
            for t in np.linspace(0, math.pi, 13)
        ]
        p.polygon([face.at(mid + wide / 2, 0), *arch, face.at(mid - wide / 2, 0)], dark)
        if face.lit:
            p.polygon(
                [
                    face.at(mid - 0.55, 0.0),
                    face.at(mid + 0.55, 0.0),
                    face.at(mid + 0.55, 2.2),
                    face.at(mid - 0.55, 2.2),
                ],
                (130, 104, 70),
            )
            p.polygon(
                [
                    face.at(mid - 0.42, 0.0),
                    face.at(mid + 0.42, 0.0),
                    face.at(mid + 0.42, 2.05),
                    face.at(mid - 0.42, 2.05),
                ],
                (226, 196, 130),
            )
        outer = [
            face.at(
                mid + (wide / 2 + 0.3) * math.cos(t), spring + (wide / 2 * 0.75 + 0.3) * math.sin(t)
            )
            for t in np.linspace(0, math.pi, 13)
        ]
        p.polygon(outer + arch[::-1], face.tone(HOSP_STONE, 1.06))
        _pane(
            p,
            face,
            mid - 0.16,
            mid + 0.16,
            spring + wide * 0.375 - 0.05,
            spring + wide * 0.375 + 0.35,
            HOSP_STONE,
            o=0.03,
            k=1.1,
        )
        _ledge(p, face, -0.1, width + 0.1, high, 0.18, 0.26, HOSP_STONE)
    _ts_rect(p, f, ground, shade(HOSP_LEAD, 1.05), high)
    bal = 0.75
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0.0, width, high, high + 0.12, HOSP_STONE, k=1.04)
        s = 0.25
        while s < width - 0.1:
            _rod(p, face, (s, high + 0.12), (s, high + bal - 0.1), 0.12, HOSP_STONE)
            s += 0.32
        _ledge(p, face, -0.05, width + 0.05, high + bal, 0.06, 0.12, HOSP_STONE)
    for face, width in ((lit, long),):
        mid = width / 2
        _pane(p, face, mid - 0.85, mid + 0.85, high + 0.1, high + 1.85, HOSP_STONE, o=0.02, k=1.05)
        _ledge(p, face, mid - 0.95, mid + 0.95, high + 1.85, 0.12, 0.14, HOSP_STONE)
        x, y = face.at(mid, high + 1.0, 0.05)
        p.ellipse(x - 0.66 * M, y - 0.66 * M, x + 0.66 * M, y + 0.66 * M, HOSP_WHITE)
        _rod(p, face, (mid - 0.44, high + 1.0), (mid + 0.44, high + 1.0), 0.24, HOSP_RED, 0.07)
        _rod(p, face, (mid, high + 0.56), (mid, high + 1.44), 0.24, HOSP_RED, 0.07)


def _hosp_ambulance(p: Painter, f: Frame, u: float, v: float) -> None:
    """A horse ambulance waiting at the door, heading along the drive: a closed body of cream
    panels lined in maroon on leaf springs, a dark roof, lamps, a driver up on his box and a
    bay horse in the shafts."""
    at = _straight(u, v)
    body, trim = (236, 230, 212), (110, 40, 40)
    gear = (52, 40, 34)
    for a, r in ((0.55, 0.48), (2.55, 0.42)):
        _ts_wheel(p, f, at, a, -0.72, r, gear)
    _block(p, f, at, (0.0, 3.2), (-0.72, 0.72), (0.78, 2.55), body, shade(body, 1.02), 0.7)
    _block(p, f, at, (-0.08, 3.28), (-0.8, 0.8), (2.55, 2.72), (70, 54, 46), (92, 72, 60), 0.7)
    for a0, a1 in ((0.15, 1.5), (1.7, 3.05)):
        q = [at(a0, 0.73, 1.0), at(a1, 0.73, 1.0), at(a1, 0.73, 2.35), at(a0, 0.73, 2.35)]
        p.polygon([f.at(*c) for c in q], shade(body, 0.95), trim)
    q = [at(2.1, 0.74, 1.75), at(2.85, 0.74, 1.75), at(2.85, 0.74, 2.25), at(2.1, 0.74, 2.25)]
    p.polygon([f.at(*c) for c in q], (58, 66, 80))
    _rod3(p, f, at(0.0, 0.74, 1.55), at(3.2, 0.74, 1.55), 0.08, trim)
    _block(p, f, at, (3.2, 3.9), (-0.6, 0.6), (1.3, 1.75), (70, 54, 46), (92, 72, 60), 0.7)
    _ts_person(
        p,
        f,
        *at(3.55, 0.0, 0.0)[:2],
        (44, 48, 60),
        legs=(44, 48, 60),
        hat="bowler",
        z=1.75,
        seated=True,
    )
    for side in (-0.5, 0.5):
        _rod3(p, f, at(3.6, side, 1.1), at(6.0, side * 0.7, 1.25), 0.07, gear)
    x, y = f.at(*at(3.3, 0.75, 2.3))
    p.rect(x - 0.12 * M, y - 0.3 * M, x + 0.12 * M, y, TS_LIT)
    _ts_horse(p, f, _straight(u + 5.0, v), (122, 74, 46), (36, 28, 26))
    for a, r in ((0.55, 0.48), (2.55, 0.42)):
        _ts_wheel(p, f, at, a, 0.74, r, gear)


def _hosp_bench(p: Painter, f: Frame, u: float, v: float, long: float = 1.8) -> None:
    """A garden bench of green slats on iron ends, standing along u at (u, v)."""
    at = _straight(u, v)
    green = (52, 92, 62)
    for a in (0.1, long - 0.1):
        _rod3(p, f, at(a, -0.2, 0.0), at(a, -0.25, 0.9), 0.07, TS_IRON)
        _rod3(p, f, at(a, 0.2, 0.0), at(a, 0.15, 0.45), 0.07, TS_IRON)
    for z in (0.62, 0.82):
        _rod3(p, f, at(0, -0.22, z), at(long, -0.22, z), 0.1, green)
    for s in (-0.1, 0.05, 0.2):
        _rod3(p, f, at(0, s, 0.45), at(long, s, 0.45), 0.1, shade(green, 1.15))


def _hosp_bath_chair(p: Painter, f: Frame, u: float, v: float, gown: RGB) -> None:
    """A wicker bath chair on three wheels with a patient in it under a rug, heading along u."""
    at = _straight(u, v)
    wicker = (196, 160, 100)
    _ts_wheel(p, f, at, 0.0, -0.35, 0.35, (60, 52, 46), 8)
    _block(p, f, at, (-0.4, 0.5), (-0.33, 0.33), (0.35, 0.75), wicker, shade(wicker, 1.05), 0.7)
    _block(p, f, at, (-0.45, -0.25), (-0.35, 0.35), (0.75, 1.5), wicker, shade(wicker, 1.05), 0.7)
    _block(p, f, at, (-0.25, 0.55), (-0.3, 0.3), (0.75, 0.9), (134, 50, 46), (150, 60, 52), 0.7)
    _ts_person(
        p,
        f,
        *at(-0.2, 0.0, 0.0)[:2],
        gown,
        hat="cap",
        hat_colour=(206, 200, 186),
        z=0.75,
        seated=True,
    )
    _ts_wheel(p, f, at, 0.0, 0.35, 0.35, (60, 52, 46), 8)
    _ts_wheel(p, f, at, 0.75, 0.0, 0.16, (60, 52, 46), 6)


def _hosp_railings(p: Painter, f: Frame, u0: float, u1: float, v: float) -> None:
    """A dwarf wall of stone with iron railings along u at v, from `u0` to `u1`: spear-headed
    bars between two rails."""
    _hall(p, f, (u0, u1, v - 0.15, v + 0.15), 0, 0.4, shade(HOSP_STONE, 0.92), HOSP_STONE)
    u = u0 + 0.1
    while u < u1:
        _rod3(p, f, (u, v, 0.4), (u, v, 1.3), 0.045, TS_IRON)
        x, y = f.at(u, v, 1.3)
        p.polygon([(x - 0.06 * M, y), (x + 0.06 * M, y), (x, y - 0.14 * M)], (70, 72, 76))
        u += 0.2
    for z in (0.55, 1.18):
        _rod3(p, f, (u0, v, z), (u1, v, z), 0.06, TS_IRON)


def _hosp_pier(p: Painter, f: Frame, u: float, v: float) -> None:
    """A gate pier of stone with a ball on its cap."""
    _hall(p, f, (u - 0.35, u + 0.35, v - 0.35, v + 0.35), 0, 2.0, HOSP_STONE, None)
    _hall(
        p,
        f,
        (u - 0.45, u + 0.45, v - 0.45, v + 0.45),
        2.0,
        2.2,
        HOSP_STONE,
        shade(HOSP_STONE, 1.08),
    )
    _turned3(
        p,
        f,
        (u, v, 2.2),
        [(0.0, 0.1), (0.1, 0.22), (0.3, 0.3), (0.5, 0.22), (0.6, 0.0)],
        HOSP_STONE,
    )


def _hosp_bed(
    p: Painter, f: Frame, u: float, v: float, ru: float, rv: float, rng: random.Random
) -> None:
    """An oval flower bed cut in the lawn: red and white flowers round a clump of taller ones."""
    _ts_oval_ground(p, f, u, v, ru + 0.15, rv + 0.15, shade(SOIL, 1.3))
    _ts_oval_ground(p, f, u, v, ru, rv, (84, 66, 48))
    spots = []
    for _ in range(int(ru * rv * 9)):
        t, d = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0, 1))
        spots.append((u + ru * 0.85 * d * math.cos(t), v + rv * 0.85 * d * math.sin(t)))
    spots.sort(key=lambda q: q[1] - q[0], reverse=True)
    for k, (a, b) in enumerate(spots):
        colour = (214, 40, 48) if k % 3 else (244, 240, 230)
        _blooms(p, [f.at(a, b, 0.15)], colour, rng)


def hospital() -> Sprite:
    """A Victorian pavilion hospital on a site 44 by 21 m: two ward pavilions of red brick
    dressed in cream stone, 14.5 m long and two storeys high, their tall sash windows under
    segmental stone heads, under hipped slate roofs with louvred ventilators along their ridges
    and sanitary turrets at their outer corners; glazed corridors joining them to the
    administration block, three storeys under a stone pediment and a hipped roof crowned by a
    clock turret and a green copper cupola; a stone porch before its door with a small red cross
    over its arch and a horse ambulance waiting by it; in front a garden behind iron railings,
    with lawns, flower beds, benches, nurses in white aprons and patients in a bath chair."""
    rng = random.Random(1851)
    p = Painter(60, 64, (30, 40))
    f = _ts_frame(22.0, 10.5)
    U = 44.0
    for (a, b), (c, d) in (((6.0, 7.4), (16.4, 2.6)), ((37.5, 7.4), (32.6, 2.6))):
        lay_ground(
            p, f, [(a - 0.8, b), (a + 0.8, b), (c, d + 0.8), (c, d - 0.8)], "gravel", kerb=True
        )
    lay_ground(p, f, [(0.8, 6.8), (U - 0.8, 6.8), (U - 0.8, 8.6), (0.8, 8.6)], "gravel", kerb=True)
    lay_ground(
        p,
        f,
        [(16.0, 0.6), (20.2, 0.6), (20.2, 0.0), (23.8, 0.0), (23.8, 0.6), (33.0, 0.6), (33.0, 7.6)]
        + [(16.0, 7.6)],
        "flagstones",
        kerb=True,
        seed=3,
    )
    _ts_tree(p, f, 0.2, 19.0, rng, 11.0)
    _ts_tree(p, f, 43.6, 19.5, rng, 10.0, (66, 104, 50))
    _hosp_ward(p, f, (1.0, 15.5, 9.6, 18.6), rng, "left")
    _hosp_turret_corner(p, f, (1.0, 4.2, 7.4, 9.6), rng)
    _hosp_link(p, f, (15.5, 17.6, 11.0, 15.0), rng)
    _hosp_admin(p, f, (17.6, 26.4, 7.8, 17.8), rng)
    _hosp_link(p, f, (26.4, 28.5, 11.0, 15.0), rng)
    _hosp_ward(p, f, (28.5, 43.0, 9.6, 18.6), rng, "right")
    _hosp_turret_corner(p, f, (39.8, 43.0, 7.4, 9.6), rng)
    _hedge(p, f, (0.6, 1.1, 0.6, 7.2), 0.9, rng)
    _hosp_porch(p, f, (19.8, 24.2, 4.2, 7.4), rng)
    _hosp_ambulance(p, f, 24.9, 5.8)
    _hosp_bed(p, f, 9.0, 4.4, 2.2, 1.3, rng)
    _hosp_bed(p, f, 37.8, 4.2, 2.0, 1.2, rng)
    _hosp_bench(p, f, 3.0, 6.2)
    _ts_person(p, f, 3.6, 6.2, HOSP_GOWN[0], z=0.45, seated=True, hat_colour=(150, 150, 150))
    _ts_person(
        p, f, 4.4, 5.5, HOSP_NURSE, skirt=True, apron=HOSP_WHITE, hat="cap", hat_colour=HOSP_WHITE
    )
    _hosp_bench(p, f, 40.0, 6.3)
    _ts_person(p, f, 40.6, 6.3, HOSP_GOWN[1], z=0.45, seated=True, hat_colour=(120, 90, 60))
    _ts_person(p, f, 41.3, 6.3, HOSP_GOWN[2], z=0.45, seated=True, hat_colour=(200, 196, 190))
    _ts_person(p, f, 18.4, 5.0, (36, 36, 42), hat="top")
    _ts_person(
        p, f, 19.0, 4.6, HOSP_NURSE, skirt=True, apron=HOSP_WHITE, hat="cap", hat_colour=HOSP_WHITE
    )
    _hosp_bath_chair(p, f, 13.4, 2.4, HOSP_GOWN[1])
    _ts_person(
        p, f, 12.65, 2.4, HOSP_NURSE, skirt=True, apron=HOSP_WHITE, hat="cap", hat_colour=HOSP_WHITE
    )
    _ts_person(
        p, f, 33.8, 4.6, HOSP_NURSE, skirt=True, apron=HOSP_WHITE, hat="cap", hat_colour=HOSP_WHITE
    )
    _ts_person(p, f, 26.5, 2.0, (58, 52, 70), skirt=True, hat="bonnet", hat_colour=(96, 74, 90))
    _hosp_railings(p, f, 0.6, 19.8, 0.4)
    _hosp_railings(p, f, 24.2, U - 0.6, 0.4)
    _hosp_pier(p, f, 19.9, 0.4)
    _hosp_pier(p, f, 24.1, 0.4)
    _hedge(p, f, (U - 1.1, U - 0.6, 0.6, 7.2), 0.9, rng)
    _ts_tree(p, f, 1.8, 2.2, rng, 8.0, (62, 100, 48))
    _ts_tree(p, f, 42.2, 2.4, rng, 8.5)
    return p.sprite()


# The hotel ----------------------------------------------------------------------------------
HOTEL_STUCCO: RGB = (240, 228, 202)
HOTEL_DRESS: RGB = (250, 245, 230)
HOTEL_RUSTIC: RGB = (228, 214, 186)
HOTEL_SLATE: RGB = (84, 82, 96)
HOTEL_SCALE: RGB = (112, 110, 126)
HOTEL_LEAD: RGB = (126, 132, 138)
HOTEL_IRON: RGB = (34, 50, 44)
HOTEL_GILT: RGB = (230, 188, 80)
HOTEL_GLASS: RGB = (60, 74, 98)
HOTEL_CURTAIN: RGB = (222, 190, 132)
HOTEL_ROOM: RGB = (250, 214, 136)
HOTEL_GERANIUM: RGB = (222, 44, 50)
HOTEL_LIVERY: RGB = (122, 30, 40)


def _hotel_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    kind: str,
    lit: bool = False,
) -> None:
    """A window of the hotel: a tall round-arched one lit from the dining room on the ground
    floor (`arch`), a tall one under a triangular pediment on the first floor (`pediment`), one
    under a cornice hood with a box of geraniums (`hood`), or a plain one with geraniums
    (`plain`); curtains of red drawn back in each."""
    glass = HOTEL_ROOM if lit else HOTEL_GLASS
    flowers = HOTEL_GERANIUM if kind in ("hood", "plain") else None
    _casement(
        p,
        face,
        s,
        z0,
        z1,
        wide,
        HOTEL_STUCCO,
        HOTEL_DRESS,
        glass=glass,
        bars="sash",
        sill=HOTEL_DRESS,
        surround=HOTEL_DRESS if kind != "arch" else None,
        curtain=HOTEL_CURTAIN,
        flowers=flowers,
        rng=random.Random(round(s * 31 + z0 * 7)),
    )
    half = wide / 2
    a = face.at
    if kind == "arch":
        outer = [
            a(s + (half + 0.22) * math.cos(t), z1 + (half + 0.22) * math.sin(t))
            for t in np.linspace(0, math.pi, 13)
        ]
        inner = [
            a(s + half * math.cos(t), z1 + half * math.sin(t)) for t in np.linspace(math.pi, 0, 13)
        ]
        p.polygon(outer + inner, face.tone(HOTEL_DRESS))
        p.polygon(
            [
                a(s + (half - 0.08) * math.cos(t), z1 + (half - 0.08) * math.sin(t))
                for t in np.linspace(0, math.pi, 13)
            ],
            face.tone(shade(glass, 1.15)),
        )
        for t in (math.pi / 3, 2 * math.pi / 3):
            _rod(
                p,
                face,
                (s, z1),
                (s + half * math.cos(t), z1 + half * math.sin(t)),
                0.04,
                HOTEL_DRESS,
            )
        _pane(
            p,
            face,
            s - 0.12,
            s + 0.12,
            z1 + half - 0.05,
            z1 + half + 0.3,
            HOTEL_DRESS,
            o=0.03,
            k=1.05,
        )
    elif kind == "pediment":
        _ledge(p, face, s - half - 0.25, s + half + 0.25, z1 + 0.3, 0.14, 0.12, HOTEL_DRESS)
        p.polygon(
            [
                a(s - half - 0.28, z1 + 0.3, 0.12),
                a(s + half + 0.28, z1 + 0.3, 0.12),
                a(s, z1 + 0.95, 0.12),
            ],
            face.tone(HOTEL_DRESS, 1.04),
        )
        p.polygon(
            [
                a(s - half + 0.05, z1 + 0.4, 0.12),
                a(s + half - 0.05, z1 + 0.4, 0.12),
                a(s, z1 + 0.78, 0.12),
            ],
            face.tone(HOTEL_DRESS, 0.92),
        )
    elif kind == "hood":
        for edge in (s - half - 0.2, s + half + 0.2):
            _pane(
                p, face, edge - 0.07, edge + 0.07, z1 - 0.1, z1 + 0.28, HOTEL_DRESS, o=0.05, k=0.92
            )
        _ledge(p, face, s - half - 0.32, s + half + 0.32, z1 + 0.42, 0.18, 0.16, HOTEL_DRESS)


def _hotel_balcony(
    p: Painter, f: Frame, face: Face, s0: float, s1: float, z: float, out: float = 0.65
) -> None:
    """A balcony of stone on two scrolled consoles with a railing of dark green iron, its bars
    gathered in loops along a band and picked out in gilt along its handrail."""
    a = face.at
    for x in (s0 + 0.22, s1 - 0.22):
        p.polygon(
            [
                a(x - 0.08, z - 0.16, out - 0.08),
                a(x + 0.08, z - 0.16, out - 0.08),
                a(x + 0.08, z - 0.7),
                a(x - 0.08, z - 0.7),
            ],
            face.tone(HOTEL_DRESS, 0.88),
        )
    _hall(
        p, f, face.jut(s0, s1, out), z - 0.18, z, face.tone(HOTEL_DRESS), shade(HOTEL_DRESS, 1.04)
    )
    rail = z + 1.0
    x = s0 + 0.06
    while x < s1:
        _rod(p, face, (x, z), (x, rail), 0.035, HOTEL_IRON, out - 0.05)
        x += 0.2
    for zz in (z + 0.12, z + 0.5, rail):
        _rod(p, face, (s0, zz), (s1, zz), 0.05, HOTEL_IRON, out - 0.05)
    _rod(p, face, (s0, rail + 0.04), (s1, rail + 0.04), 0.025, HOTEL_GILT, out - 0.05)
    x = s0 + 0.16
    while x < s1 - 0.15:
        c = a(x, z + 0.5, out - 0.04)
        p.ellipse(
            c[0] - 0.09 * M,
            c[1] - 0.12 * M,
            c[0] + 0.09 * M,
            c[1] + 0.12 * M,
            face.tone(HOTEL_IRON),
        )
        x += 0.3
    if face.lit:
        end = Face(f, face.u + s1, face.v - out, False)
    else:
        end = Face(f, face.u, face.v + s0, True)
    for zz in (z + 0.12, z + 0.5, rail):
        _rod(p, end, (0, zz), (out, zz), 0.05, HOTEL_IRON)
    x = 0.06
    while x < out:
        _rod(p, end, (x, z), (x, rail), 0.035, HOTEL_IRON)
        x += 0.2


def _hotel_cornice(p: Painter, f: Frame, faces: list[tuple[Face, float]], z: float) -> None:
    """The deep cornice round the top of the walls: a frieze, a row of modillions and the
    crowning cornice over them, its shadow on the wall."""
    for face, long in faces:
        _pane(p, face, 0, long, z - 1.0, z - 0.6, HOTEL_DRESS, k=0.97)
        _ledge(p, face, -0.04, long + 0.04, z - 0.6, 0.08, 0.08, HOTEL_DRESS)
        _shadow(p, face, 0, long, z - 1.4, z - 0.6, 0.12)
    for face, long in faces:
        s = 0.25
        while s < long - 0.1:
            _hall(
                p,
                f,
                face.jut(s - 0.07, s + 0.07, 0.36),
                z - 0.5,
                z - 0.3,
                HOTEL_DRESS,
                shade(HOTEL_DRESS, 1.04),
            )
            s += 0.45
    for face, long in faces:
        lo, hi = (0.0, long + 0.55) if face.lit else (-0.55, long)
        _ledge(p, face, lo, hi, z, 0.55, 0.32, HOTEL_DRESS)


def _hotel_slopes(
    ground: Ground, base: float, steep: float, inset: float, upper: float
) -> tuple[list[Slope], list[Slope], float]:
    """The planes of a mansard over `ground` from its cornice `base` up: its steep lower slopes
    (front, right, back, left), rising `steep` metres per metre for `inset` metres, and over
    them a low hipped roof of pitch `upper`, or a flat top if that is 0; and how high the break
    between them stands."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    brk = base + steep * inset
    lower_long = ((0.0, 0.0), (inset, inset), (long - inset, inset), (long, 0.0))
    lower_deep = ((0.0, 0.0), (inset, inset), (deep - inset, inset), (deep, 0.0))
    lower = [
        Slope((u0, v0, base), (1, 0), (0, 1), steep, long, lower_long),
        Slope((u1, v0, base), (0, 1), (-1, 0), steep, deep, lower_deep),
        Slope((u1, v1, base), (-1, 0), (0, -1), steep, long, lower_long),
        Slope((u0, v1, base), (0, -1), (1, 0), steep, deep, lower_deep),
    ]
    il, id_ = long - 2 * inset, deep - 2 * inset
    h = min(il, id_) / 2
    top_long = ((0.0, 0.0), (h, h), (il - h, h), (il, 0.0))
    top_deep = ((0.0, 0.0), (h, h), (id_ - h, h), (id_, 0.0))
    a0, a1, b0, b1 = u0 + inset, u1 - inset, v0 + inset, v1 - inset
    tops = [
        Slope((a0, b0, brk), (1, 0), (0, 1), upper, il, top_long),
        Slope((a1, b0, brk), (0, 1), (-1, 0), upper, id_, top_deep),
        Slope((a1, b1, brk), (-1, 0), (0, -1), upper, il, top_long),
        Slope((a0, b1, brk), (0, -1), (1, 0), upper, id_, top_deep),
    ]
    return lower, tops, brk


def _hotel_scales(p: Painter, f: Frame, slope: Slope, colour: RGB, rows: tuple[float, ...]) -> None:
    """Bands of fish-scale slates across a steep plane, `rows` of the way up it: a row of
    rounded slates in a paler grey."""
    deep = max(b for _, b in slope.top)
    for r in rows:
        b0, b1 = deep * r, deep * r + 0.32
        lo, hi = slope.span(b1)
        a = lo + 0.05
        while a + 0.3 <= hi:
            pts = [
                f.spot(
                    slope.spot(
                        a + 0.15 + 0.15 * math.cos(t), b0 + 0.08 + 0.24 * (0.5 + 0.5 * math.sin(t))
                    )
                )
                for t in np.linspace(math.pi, 2 * math.pi, 6)
            ]
            pts += [f.spot(slope.spot(a + 0.3, b1)), f.spot(slope.spot(a, b1))]
            p.polygon(pts, colour, shade(colour, 0.75))
            a += 0.3


def _hotel_cresting(
    p: Painter, f: Frame, corners: list[tuple[float, float]], z: float, finials: bool = True
) -> None:
    """Iron cresting along the edges through `corners` (u, v) `z` up: a rail with a row of
    little spikes and gilt finials at the corners."""
    for (u0, v0), (u1, v1) in itertools.pairwise(corners):
        _rod3(p, f, (u0, v0, z + 0.25), (u1, v1, z + 0.25), 0.05, TS_IRON)
        n = max(1, int(math.hypot(u1 - u0, v1 - v0) / 0.25))
        for k in range(n + 1):
            u, v = u0 + (u1 - u0) * k / n, v0 + (v1 - v0) * k / n
            _rod3(p, f, (u, v, z), (u, v, z + 0.4 + 0.12 * (k % 2)), 0.035, TS_IRON)
    if finials:
        for u, v in corners:
            _rod3(p, f, (u, v, z), (u, v, z + 1.1), 0.07, TS_IRON)
            x, y = f.at(u, v, z + 1.15)
            p.blob(x - 0.13 * M, y - 0.2 * M, x + 0.13 * M, y + 0.06 * M, HOTEL_GILT)


def _hotel_dormer(
    p: Painter, face: Face, s: float, base: float, wide: float, round_: bool = False
) -> None:
    """A dormer standing out of a mansard's steep slope: a stucco front with a window under a
    little pediment, or a round bull's-eye window in a carved frame, and lead cheeks back to
    the slope."""
    a = face.at
    top = base + (1.9 if not round_ else 1.3)
    depth = 0.75
    cheek = s + wide / 2 if face.lit else s - wide / 2
    p.polygon(
        [a(cheek, base), a(cheek, top), a(cheek, top + 0.2, -depth), a(cheek, base + 0.2, -depth)],
        shade(HOTEL_LEAD, SHADED if face.lit else 0.96),
    )
    if round_:
        c = (s, base + 0.7)
        ring = [
            a(c[0] + 0.72 * math.cos(t), c[1] + 0.72 * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 21)
        ]
        p.polygon(ring, face.tone(HOTEL_DRESS))
        p.polygon(
            [
                a(c[0] + 0.48 * math.cos(t), c[1] + 0.48 * math.sin(t))
                for t in np.linspace(0, 2 * math.pi, 17)
            ],
            face.tone(HOTEL_GLASS, 1.1),
        )
        _rod(p, face, (s - 0.48, c[1]), (s + 0.48, c[1]), 0.05, HOTEL_DRESS)
        _rod(p, face, (s, c[1] - 0.48), (s, c[1] + 0.48), 0.05, HOTEL_DRESS)
        p.polygon(
            [a(s - 0.2, c[1] + 0.62), a(s + 0.2, c[1] + 0.62), a(s, c[1] + 1.0)],
            face.tone(HOTEL_DRESS, 1.04),
        )
        return
    _pane(p, face, s - wide / 2, s + wide / 2, base, top, HOTEL_DRESS)
    _casement(
        p,
        face,
        s,
        base + 0.2,
        top - 0.3,
        wide - 0.4,
        HOTEL_DRESS,
        HOTEL_DRESS,
        glass=HOTEL_GLASS,
        bars="cross",
        sill=None,
    )
    p.polygon(
        [a(s - wide / 2 - 0.12, top), a(s + wide / 2 + 0.12, top), a(s, top + 0.6)],
        face.tone(HOTEL_DRESS, 1.05),
    )
    p.polygon(
        [
            a(s - wide / 2 - 0.12, top),
            a(s, top + 0.6),
            a(s, top + 0.6, -depth),
            a(s - wide / 2 - 0.12, top, -depth),
        ],
        shade(HOTEL_LEAD, 1.1),
    )


def _hotel_stack(p: Painter, f: Frame, roof: Roof, u: float, v: float, z1: float) -> None:
    """A tall chimney stack of stucco up through a roof to `z1`, with a moulded cap and a row of
    four pots."""
    g = (u - 0.45, u + 0.45, v - 1.1, v + 1.1)
    _stack(p, f, roof, g, z1, HOTEL_STUCCO, cap=HOTEL_DRESS, courses=False)
    for face, long in ((Face(f, g[0], g[2], True), 0.9), (Face(f, g[1], g[2], False), 2.2)):
        _pane(p, face, 0, long, z1 - 0.9, z1 - 0.75, HOTEL_DRESS, k=0.9)
    _hall(
        p,
        f,
        (u - 0.6, u + 0.6, v - 1.25, v + 1.25),
        z1,
        z1 + 0.3,
        HOTEL_DRESS,
        shade(HOTEL_DRESS, 1.04),
    )
    for k in range(4):
        _turned3(
            p,
            f,
            (u, v - 0.8 + 0.53 * k, z1 + 0.3),
            [(0.0, 0.14), (0.5, 0.1), (0.55, 0.13)],
            (200, 128, 88),
            (46, 38, 34),
        )


def _hotel_walls(
    p: Painter, f: Frame, ground: Ground, high: float, quoins: bool
) -> tuple[Face, Face]:
    """A block of cream stucco: a granite plinth, a rusticated ground floor under a band, a
    band at the first floor's sills, and rusticated quoins up its corners if `quoins`."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, 0, high, HOTEL_STUCCO, None)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, long, 0.5, 5.0, HOTEL_RUSTIC)
        z = 0.95
        while z < 4.9:
            _rod(p, face, (0, z), (long, z), 0.05, shade(HOTEL_RUSTIC, 0.78))
            z += 0.45
        _pane(p, face, 0, long, 0, 0.5, (150, 146, 140))
        _ledge(p, face, -0.05, long + 0.05, 5.15, 0.2, 0.3, HOTEL_DRESS)
        _ledge(p, face, -0.03, long + 0.03, 5.6, 0.08, 0.12, HOTEL_DRESS)
        if quoins:
            z, k = 5.2, 0
            while z + 0.5 <= high - 1.0:
                wide = 0.7 if k % 2 == 0 else 0.45
                for a, b in ((0.0, wide), (long - wide, long)):
                    _pane(p, face, a, b, z + 0.04, z + 0.46, HOTEL_DRESS, o=0.02)
                z, k = z + 0.5, k + 1
    return lit, side


def _hotel_floors(
    p: Painter, f: Frame, face: Face, spots: list[float], main: bool, rng: random.Random
) -> None:
    """The windows up a stretch of the hotel's wall at each of `spots` along it: arched and lit on
    the ground floor, pedimented over balconies on the first, hooded on the second and plain on
    the third, all with geraniums above the first."""
    for s in spots:
        if main:
            _hotel_window(p, face, s, 1.4, 3.8, 1.2, "arch", lit=True)
        _hotel_window(p, face, s, 6.3, 8.6, 1.15, "pediment", lit=rng.random() < 0.15)
        _hotel_window(p, face, s, 10.0, 11.9, 1.05, "hood", lit=rng.random() < 0.12)
        _hotel_window(p, face, s, 13.1, 14.7, 1.0, "plain", lit=rng.random() < 0.1)


def _hotel_pavilion(p: Painter, f: Frame, ground: Ground, rng: random.Random, right: bool) -> None:
    """An end pavilion of the hotel: the full depth of the block, jutting forward at its front,
    with quoins up its corners and two bays of windows to the front; over its front a tall
    pavilion roof of slate banded in fish-scales over its whole length, bull's-eye dormers to
    the eye and iron cresting with gilt finials round its flat top."""
    u0, u1, v0, v1 = ground
    high = 16.6
    lit, side = _hotel_walls(p, f, ground, high, True)
    long, deep = u1 - u0, v1 - v0
    spots = [long * 0.32, long * 0.68]
    _hotel_floors(p, f, lit, spots, True, rng)
    for s in spots:
        _hotel_balcony(p, f, lit, s - 0.85, s + 0.85, 5.6)
    if right:
        side_spots = [1.9, 4.1, 7.2, 9.3, 11.4]
        _hotel_floors(p, f, side, side_spots, True, rng)
        for s in side_spots[:2]:
            _hotel_balcony(p, f, side, s - 0.85, s + 0.85, 5.6)
    faces = [(lit, long), (side, deep)]
    _hotel_cornice(p, f, faces, high)
    pg = (u0 - 0.25, u1 + 0.25, v0 - 0.25, v1 + 0.25)
    inset = 1.55
    plower, _, ptop = _hotel_slopes(pg, high + 0.05, 3.6, inset, 0.0)
    _roof_plane(p, f, plower[3], shade(HOTEL_SLATE, 0.9), "slate", rng)
    _roof_plane(p, f, plower[0], HOTEL_SLATE, "slate", rng)
    _roof_plane(p, f, plower[1], shade(HOTEL_SLATE, SHADED), "slate", rng)
    _hotel_scales(p, f, plower[0], HOTEL_SCALE, (0.28, 0.62))
    _hotel_scales(p, f, plower[1], shade(HOTEL_SCALE, SHADED), (0.28, 0.62))
    for slope in plower[:2]:
        _caps(p, f, slope, HOTEL_LEAD)
    a0, a1, b0, b1 = pg[0] + inset, pg[1] - inset, pg[2] + inset, pg[3] - inset
    _ts_rect(p, f, (a0, a1, b0, b1), shade(HOTEL_LEAD, 1.08), ptop)
    _hotel_dormer(
        p,
        Face(f, pg[0] + 0.55, pg[2] + 0.55, True),
        (pg[1] - pg[0]) / 2 - 0.55,
        high + 1.0,
        1.4,
        round_=True,
    )
    if right:
        side_face = Face(f, pg[1] - 0.55, pg[2] + 0.55, False)
        for s in (2.6, 6.1, 9.6):
            _hotel_dormer(p, side_face, s, high + 1.0, 1.4, round_=True)
    _hotel_cresting(p, f, [(a0, b1), (a0, b0), (a1, b0), (a1, b1)], ptop)
    _bar(p, f.at(pg[0], pg[2], high + 0.1), f.at(pg[1], pg[2], high + 0.1), 0.16 * M, HOTEL_LEAD)
    _bar(
        p,
        f.at(pg[1], pg[2], high + 0.1),
        f.at(pg[1], pg[3], high + 0.1),
        0.16 * M,
        shade(HOTEL_LEAD, SHADED),
    )


def _hotel_centre(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The middle range between the pavilions: five bays, the middle one the entrance, a row of
    balconies on its first floor, a deep cornice and a mansard over it with a pedimented dormer
    over every bay, iron cresting along its break and tall stacks over its roof."""
    u0, u1, v0, v1 = ground
    high = 16.0
    lit, _side = _hotel_walls(p, f, ground, high, False)
    long = u1 - u0
    bay = long / 5
    spots = [bay * (k + 0.5) for k in range(5)]
    _hotel_floors(p, f, lit, [s for k, s in enumerate(spots) if k != 2], True, rng)
    mid = spots[2]
    _hotel_floors(p, f, lit, [mid], False, rng)
    _pane(p, lit, mid - 1.05, mid + 1.05, 0.5, 4.6, HOTEL_DRESS)
    _door(
        p,
        lit,
        mid,
        1.5,
        0.5,
        3.0,
        HOTEL_STUCCO,
        (96, 58, 40),
        HOTEL_DRESS,
        glazed=True,
        fanlight=True,
    )
    _pane(p, lit, mid - 0.55, mid + 0.55, 1.95, 3.3, HOTEL_ROOM)
    for s in spots:
        _hotel_balcony(p, f, lit, s - 0.9, s + 0.9, 5.6)
    _hotel_cornice(p, f, [(lit, long)], high)
    lower, tops, brk = _hotel_slopes(
        (u0 - 0.1, u1 + 0.1, v0 - 0.1, v1 + 0.1), high + 0.05, 3.2, 1.1, 0.32
    )
    _roof_plane(p, f, tops[3], shade(HOTEL_SLATE, 0.95), "slate", rng)
    far = random.Random(1867)
    _roof_plane(p, f, lower[2], shade(HOTEL_SLATE, 0.7), "slate", far)
    _roof_plane(p, f, tops[2], shade(HOTEL_SLATE, 0.84), "slate", far)
    _roof_plane(p, f, lower[1], shade(HOTEL_SLATE, SHADED), "slate", far)
    _roof_plane(p, f, tops[1], shade(HOTEL_SLATE, 0.9), "slate", far)
    _caps(p, f, tops[1], HOTEL_LEAD)
    roof = Roof((*tops, *lower))
    for u, v in ((u0 + 2.8, v1 - 3.2), (u1 - 2.8, v1 - 3.2)):
        _hotel_stack(p, f, roof, u, v, brk + 3.4)
    _roof_plane(p, f, tops[0], shade(HOTEL_SLATE, 1.06), "slate", rng)
    _caps(p, f, tops[0], HOTEL_LEAD)
    _roof_plane(p, f, lower[0], HOTEL_SLATE, "slate", rng)
    _hotel_scales(p, f, lower[0], HOTEL_SCALE, (0.7,))
    face = Face(f, u0, v0 + 0.25, True)
    for s in spots:
        _hotel_dormer(p, face, s, high + 0.35, 1.25)
    _hotel_cresting(p, f, [(u0 + 1.0, v0 + 1.0), (u1 - 1.0, v0 + 1.0)], brk, finials=False)


def _hotel_canopy(p: Painter, f: Frame, u0: float, u1: float, v_wall: float, out: float) -> None:
    """The iron and glass canopy over the hotel's door: a glazed roof on a dark green iron
    frame falling a little to its front, a deep fretted valance edged in gilt round it, two slim
    columns at its front, and lanterns lit along its front edge, their glow on the pavement."""
    vf = v_wall - out
    z_wall, z_front = 4.6, 4.25
    for u in (u0 + 0.3, u1 - 0.3):
        x, y = f.at(u, vf + 0.3)
        p.soft([(x - 1.2 * M, y - 0.6 * M, x + 1.2 * M, y + 0.6 * M)], TS_GLOW, 0.35, 0.5 * M)
    x, y = f.at((u0 + u1) / 2, vf + 1.6)
    p.soft([(x - 2.4 * M, y - 1.0 * M, x + 2.4 * M, y + 1.0 * M)], TS_GLOW, 0.3, 0.7 * M)
    for u in (u0 + 0.3, u1 - 0.3):
        _rod3(p, f, (u, vf + 0.3, 0), (u, vf + 0.3, z_front), 0.12, HOTEL_IRON)
        _rod3(
            p, f, (u - 0.1, vf + 0.3, 0), (u - 0.1, vf + 0.3, z_front), 0.04, shade(HOTEL_IRON, 1.6)
        )
        _hall(
            p,
            f,
            (u - 0.16, u + 0.16, vf + 0.14, vf + 0.46),
            0,
            0.35,
            HOTEL_IRON,
            shade(HOTEL_IRON, 1.3),
        )
    roof = [(u0, v_wall, z_wall), (u1, v_wall, z_wall), (u1, vf, z_front), (u0, vf, z_front)]
    p.polygon([f.at(*q) for q in roof], (150, 176, 196))
    for k in range(1, 9):
        u = u0 + (u1 - u0) * k / 9
        _rod3(p, f, (u, v_wall, z_wall), (u, vf, z_front), 0.06, HOTEL_IRON)
    p.polygon(
        [
            f.at(u0 + 0.4, v_wall - 0.5, z_wall - 0.03),
            f.at(u0 + 1.6, v_wall - 0.5, z_wall - 0.03),
            f.at(u0 + 0.8, vf + 0.4, z_front - 0.03),
            f.at(u0 + 0.2, vf + 0.4, z_front - 0.03),
        ],
        (196, 216, 230),
    )
    fringe = 0.55
    front = Face(f, u0, vf, True)
    long = u1 - u0
    _pane(p, front, 0, long, z_front - fringe, z_front + 0.1, HOTEL_IRON)
    s = 0.12
    while s < long:
        p.polygon(
            [
                front.at(s - 0.1, z_front - fringe),
                front.at(s + 0.1, z_front - fringe),
                front.at(s, z_front - fringe - 0.18),
            ],
            HOTEL_IRON,
        )
        s += 0.24
    _rod(p, front, (0, z_front + 0.1), (long, z_front + 0.1), 0.06, HOTEL_GILT)
    _rod(p, front, (0, z_front - 0.2), (long, z_front - 0.2), 0.04, HOTEL_GILT)
    end = Face(f, u1, vf, False)
    _pane(p, end, 0, out, z_front - fringe, z_front + 0.1, HOTEL_IRON)
    _rod(p, end, (0, z_front + 0.1), (out, z_wall + 0.1), 0.06, HOTEL_GILT)
    for s in (0.3, long / 2, long - 0.3):
        top = front.at(s, z_front - fringe)
        _bar(p, top, (top[0], top[1] + 0.3 * M), 0.04 * M, TS_IRON)
        x, y = top[0], top[1] + 0.3 * M
        p.polygon([(x - 0.2 * M, y), (x + 0.2 * M, y), (x, y - 0.18 * M)], TS_IRON)
        p.polygon(
            [
                (x - 0.17 * M, y),
                (x + 0.17 * M, y),
                (x + 0.12 * M, y + 0.5 * M),
                (x - 0.12 * M, y + 0.5 * M),
            ],
            TS_LIT,
        )
        p.polygon(
            [(x - 0.15 * M, y + 0.5 * M), (x + 0.15 * M, y + 0.5 * M), (x, y + 0.66 * M)], TS_IRON
        )
        p.soft([(x - 0.5 * M, y - 0.2 * M, x + 0.5 * M, y + 0.8 * M)], TS_GLOW, 0.4, 0.25 * M)


def _hotel_bay_tree(p: Painter, f: Frame, u: float, v: float) -> None:
    """A bay tree clipped to a ball on a bare stem, in a white Versailles box on feet."""
    _hall(p, f, (u - 0.38, u + 0.38, v - 0.38, v + 0.38), 0, 0.7, (244, 242, 236), SOIL)
    for face in (Face(f, u - 0.38, v - 0.38, True), Face(f, u + 0.38, v - 0.38, False)):
        _rod(p, face, (0.08, 0.1), (0.08, 0.66), 0.06, (60, 96, 70))
        _rod(p, face, (0.68, 0.1), (0.68, 0.66), 0.06, (60, 96, 70))
    x, y = f.at(u, v, 0.7)
    _bar(p, (x, y), (x, y - 1.3 * M), 0.1 * M, (96, 72, 52))
    leaf = (52, 92, 50)
    p.blob(x - 0.62 * M, y - 2.5 * M, x + 0.62 * M, y - 1.2 * M, leaf)
    p.blob(x - 0.45 * M, y - 2.4 * M, x + 0.1 * M, y - 1.85 * M, shade(leaf, 1.35))
    p.blob(x + 0.05 * M, y - 1.85 * M, x + 0.55 * M, y - 1.3 * M, shade(leaf, 0.8))


def _hotel_lamp(p: Painter, f: Frame, u: float, v: float) -> None:
    """A cast-iron lamp standard 4 m tall at the kerb, its fluted shaft carrying two lanterns on
    a scrolled crossbar."""
    x, y = f.at(u, v)
    _bar(p, (x, y), (x, y - 0.5 * M), 0.3 * M, HOTEL_IRON)
    _bar(p, (x, y), (x, y - 3.6 * M), 0.14 * M, HOTEL_IRON)
    _bar(p, (x - 0.03 * M, y), (x - 0.03 * M, y - 3.6 * M), 0.04 * M, shade(HOTEL_IRON, 1.8))
    _bar(p, (x - 0.65 * M, y - 3.5 * M), (x + 0.65 * M, y - 3.5 * M), 0.07 * M, HOTEL_IRON)
    for dx in (-0.6, 0.6):
        lx, ly = x + dx * M, y - 3.5 * M
        p.polygon(
            [
                (lx - 0.18 * M, ly),
                (lx + 0.18 * M, ly),
                (lx + 0.24 * M, ly - 0.55 * M),
                (lx - 0.24 * M, ly - 0.55 * M),
            ],
            TS_LIT,
            HOTEL_IRON,
        )
        p.polygon(
            [(lx - 0.28 * M, ly - 0.55 * M), (lx + 0.28 * M, ly - 0.55 * M), (lx, ly - 0.8 * M)],
            HOTEL_IRON,
        )
    p.blob(x - 0.08 * M, y - 4.0 * M, x + 0.08 * M, y - 3.75 * M, HOTEL_GILT)


def _hotel_luggage(p: Painter, f: Frame, u: float, v: float) -> None:
    """A porter's barrow piled with a steamer trunk, a portmanteau and a hatbox, along u."""
    at = _straight(u, v)
    _ts_wheel(p, f, at, 0.2, -0.4, 0.28, (60, 52, 46), 8)
    _block(p, f, at, (0.0, 1.3), (-0.42, 0.42), (0.35, 0.45), (120, 92, 62), (140, 108, 74), 0.7)
    _block(p, f, at, (0.05, 1.15), (-0.36, 0.36), (0.45, 1.05), (110, 70, 44), (132, 86, 54), 0.7)
    for a in (0.25, 0.9):
        _rod3(p, f, at(a, 0.37, 0.45), at(a, 0.37, 1.05), 0.06, (204, 168, 90))
    _block(p, f, at, (0.15, 0.95), (-0.28, 0.28), (1.05, 1.4), (58, 70, 56), (70, 86, 66), 0.7)
    _cylinder(
        p,
        f,
        at(0.55, 0.0, 1.4),
        at(0.55, 0.0, 1.75),
        0.24,
        (214, 200, 170),
        cap=(226, 214, 186),
        steps=10,
    )
    _rod3(p, f, at(-0.05, 0.0, 0.45), at(-0.45, 0.0, 1.2), 0.06, (80, 64, 48))
    _ts_wheel(p, f, at, 0.2, 0.4, 0.28, (60, 52, 46), 8)


def _hotel_carriage(p: Painter, f: Frame, u: float, v: float) -> None:
    """A landau and pair at the kerb heading along u: a boat-shaped body of black lacquer picked
    out in a crimson line on yellow wheels and elliptic springs, its hood folded down behind
    the crimson seat where a lady sits, a coachman in a top hat up on the box and two grey
    horses in polished harness."""
    at = _straight(u, v)
    body, trim, wheel = (30, 28, 34), (176, 40, 46), (220, 176, 62)
    for a, r in ((0.45, 0.62), (2.75, 0.48)):
        _ts_wheel(p, f, at, a, -0.78, r, wheel, 12)
    _ts_horse(p, f, _straight(u + 5.1, v + 0.55), (196, 196, 196), (120, 118, 118))
    for side in (-0.55, 0.55):
        _rod3(p, f, at(3.3, side, 1.15), at(4.6, side * 0.9, 1.35), 0.07, body)
    shape = [
        (0.15, 0.95),
        (0.0, 1.55),
        (0.25, 1.62),
        (0.7, 1.35),
        (2.1, 1.35),
        (2.5, 1.6),
        (2.7, 1.62),
        (2.75, 1.1),
        (2.35, 0.82),
        (0.55, 0.8),
    ]
    p.polygon([f.at(*at(a, -0.7, h)) for a, h in shape], shade(body, 1.3))
    _block(p, f, at, (0.2, 2.6), (-0.66, 0.66), (0.85, 1.05), (60, 40, 40), shade(trim, 0.7), None)
    _block(p, f, at, (0.25, 0.95), (-0.62, 0.62), (1.05, 1.4), trim, shade(trim, 1.12), 0.75)
    _block(p, f, at, (0.05, 0.3), (-0.64, 0.64), (1.05, 1.85), trim, shade(trim, 0.9), 0.75)
    _cylinder(
        p, f, at(-0.1, -0.66, 1.78), at(-0.1, 0.66, 1.78), 0.3, (36, 34, 38), steps=10, gloss=0.2
    )
    _ts_person(
        p,
        f,
        *at(0.75, 0.0, 0.0)[:2],
        (70, 112, 160),
        skirt=True,
        hat="bonnet",
        hat_colour=(244, 226, 206),
        z=1.4,
        seated=True,
    )
    _block(p, f, at, (2.3, 2.75), (-0.62, 0.62), (1.05, 1.62), body, shade(body, 1.5), 0.75)
    p.polygon([f.at(*at(a, 0.7, h)) for a, h in shape], body, shade(body, 1.9))
    _rod3(p, f, at(0.35, 0.71, 1.2), at(2.45, 0.71, 1.2), 0.06, trim)
    _rod3(p, f, at(0.1, 0.71, 1.48), at(0.6, 0.71, 1.28), 0.05, trim)
    _block(p, f, at, (2.7, 3.35), (-0.5, 0.5), (1.55, 2.05), body, shade(body, 1.5), 0.75)
    _ts_person(
        p,
        f,
        *at(3.0, 0.0, 0.0)[:2],
        (48, 46, 62),
        legs=(48, 46, 62),
        hat="top",
        z=2.05,
        seated=True,
    )
    for a, r in ((0.45, 0.62), (2.75, 0.48)):
        _ts_wheel(p, f, at, a, 0.8, r, wheel, 12)
    for a in (0.45, 2.75):
        _rod3(p, f, at(a - 0.4, 0.62, 0.92), at(a + 0.4, 0.62, 0.92), 0.08, body)
    x, y = f.at(*at(2.85, 0.6, 2.05))
    p.polygon(
        [
            (x - 0.12 * M, y),
            (x + 0.12 * M, y),
            (x + 0.12 * M, y + 0.3 * M),
            (x - 0.12 * M, y + 0.3 * M),
        ],
        TS_LIT,
        TS_IRON,
    )
    _ts_horse(p, f, _straight(u + 5.1, v - 0.55), (224, 224, 220), (150, 148, 146))


def _hotel_setts(p: Painter, f: Frame, ground: Ground) -> None:
    """A street of granite setts over `ground`, its ends worn away into the grass, dark with
    wear along the wheel ruts."""
    u0, u1, v0, v1 = ground
    _ts_worn(p, f, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "setts", 4)
    for rut in (1.2, 2.6):
        x0, y0 = f.at(u0 + 1.5, rut)
        x1, y1 = f.at(u1 - 1.5, rut)
        p.glaze(
            [(x0, y0 - 0.15 * M), (x1, y1 - 0.15 * M), (x1, y1 + 0.15 * M), (x0, y0 + 0.15 * M)],
            (40, 36, 34),
            0.18,
        )


def hotel() -> Sprite:
    """A grand railway hotel of the 1860s on a site 26 by 22 m: five storeys of cream stucco 22 m
    long over a rusticated ground floor lit by the arched windows of its dining room; end
    pavilions jutting forward under tall pavilion roofs of slate banded in fish-scales, with
    bull's-eye dormers and iron cresting with gilt finials round their tops; between them a
    mansard with a pedimented dormer over every bay and tall stucco stacks; a row of iron
    balconies along its first floor, geraniums at its upper windows, and over its door an iron
    and glass canopy hung with lit lanterns, a doorman in crimson livery under it, a porter with
    a barrow of trunks, guests, bay trees in tubs, lamp standards and a landau and pair of greys
    waiting at the kerb."""
    rng = random.Random(1865)
    p = Painter(48, 58, (24, 42))
    f = _ts_frame(13.0, 11.0)
    U = 26.0
    _hotel_setts(p, f, (0, U, -0.4, 5.0))
    lay_ground(
        p,
        f,
        [(0.4, 3.5), (U - 0.4, 3.5), (U - 0.4, 15.0), (24.4, 16.4), (24.0, 9.0), (0.4, 9.0)],
        "flagstones",
        kerb=True,
        seed=5,
    )
    _ts_cast(p, f, (2.0, 24.0, 8.4, 20.5), 6.0, 0.25)
    _hotel_pavilion(p, f, (2.0, 7.4, 8.4, 20.5), rng, False)
    _hotel_centre(p, f, (7.4, 18.6, 9.0, 20.5), rng)
    _hotel_pavilion(p, f, (18.6, 24.0, 8.4, 20.5), rng, True)
    _hotel_bay_tree(p, f, 9.6, 8.0)
    _hotel_bay_tree(p, f, 16.4, 8.0)
    _ts_person(p, f, 11.9, 7.9, HOTEL_LIVERY, legs=(30, 28, 34), hat="top")
    _ts_person(
        p, f, 14.2, 6.8, (190, 150, 196), skirt=True, hat="bonnet", hat_colour=(250, 240, 226)
    )
    _ts_person(p, f, 14.9, 7.1, (82, 82, 92), hat="top", hat_colour=(40, 38, 44))
    _hotel_canopy(p, f, 10.8, 15.6, 9.0, 3.8)
    _hotel_luggage(p, f, 17.4, 6.4)
    _ts_person(p, f, 16.8, 6.2, (40, 56, 96), hat="cap", hat_colour=(40, 56, 96))
    _ts_person(p, f, 5.0, 6.0, (60, 64, 72), hat="bowler")
    _ts_person(
        p, f, 21.6, 5.4, (110, 140, 120), skirt=True, hat="bonnet", hat_colour=(236, 226, 200)
    )
    _ts_person(p, f, 22.3, 5.6, (48, 44, 50), hat="top")
    _hotel_carriage(p, f, 9.6, 2.0)
    _hotel_lamp(p, f, 3.0, 4.1)
    _hotel_lamp(p, f, 23.0, 4.1)
    return p.sprite()


# The tavern ---------------------------------------------------------------------------------
INN_BRICK: RGB = (178, 98, 62)
INN_OAK: RGB = (64, 42, 30)
INN_INFILL: RGB = (236, 192, 120)
INN_TILE: RGB = (128, 78, 54)
INN_BOARD: RGB = (72, 58, 48)
INN_GLOW: RGB = (255, 198, 98)
INN_SETT: RGB = (134, 124, 108)
INN_GREEN: RGB = (38, 72, 54)
INN_GILT: RGB = (228, 184, 78)
INN_ALE: RGB = (212, 138, 38)
INN_FOAM: RGB = (250, 246, 232)
INN_CASK: RGB = (178, 122, 66)
INN_HOOP: RGB = (58, 52, 50)


def _inn_leaded(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, glass: RGB
) -> None:
    """Leaded lights from `s0` to `s1` along a wall and `z0` to `z1` up it: small diamond panes
    in lead cames inside a frame of oak."""
    _pane(p, face, s0 - 0.08, s1 + 0.08, z0 - 0.08, z1 + 0.08, INN_OAK)
    _pane(p, face, s0, s1, z0, z1, glass)
    step = 0.22
    lead = shade(glass, 0.55)
    k = -math.ceil((z1 - z0) / step)
    while s0 + k * step < s1:
        a = s0 + k * step
        for sign in (1, -1):
            start, end = (a, z0), (a + (z1 - z0), z1)
            if sign < 0:
                start, end = (a + (z1 - z0), z0), (a, z1)
            (sa, za), (sb, zb) = start, end
            if sa < s0:
                za += (s0 - sa) * (zb - za) / (sb - sa)
                sa = s0
            if sb < s0:
                zb += (s0 - sb) * (za - zb) / (sa - sb)
                sb = s0
            if sa > s1:
                za += (s1 - sa) * (zb - za) / (sb - sa)
                sa = s1
            if sb > s1:
                zb += (s1 - sb) * (za - zb) / (sa - sb)
                sb = s1
            if abs(sb - sa) > 0.02:
                _rod(p, face, (sa, za), (sb, zb), 0.025, lead)
        k += 1
    mid = (s0 + s1) / 2
    _rod(p, face, (mid, z0), (mid, z1), 0.07, INN_OAK)


def _inn_walls(
    p: Painter, f: Frame, ground: Ground, low: float, high: float, jetty: float, rng: random.Random
) -> tuple[Face, Face, Face]:
    """The two storeys of the inn: a ground floor of warm brick on a plinth of dark engineering
    brick up to `low`, and over it an upper floor jutting `jetty` to the front, framed in close
    set studs of dark oak with amber plaster between them, on a moulded bressummer with the ends
    of its joists showing. Returns the lit and shaded walls below and the lit wall above."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, 0, low, INN_BRICK, None)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _brickwork(p, Wall(face, long, low), 0.35, low, INN_BRICK, rng)
        _pane(p, face, 0, long, 0, 0.35, (96, 60, 48))
    up, up_side = _hall(p, f, (u0, u1, v0 - jetty, v1), low, high, INN_INFILL, None)
    _shadow(p, lit, 0, u1 - u0, low - 0.55, low, 0.32)
    for face, long in ((up, u1 - u0), (up_side, v1 - v0 + jetty)):
        s = 0.12
        while s < long:
            _rod(p, face, (s, low), (s, high), 0.14, INN_OAK)
            s += 0.48
        _rod(p, face, (0, low + 0.55), (long, low + 0.55), 0.12, INN_OAK)
        _pane(p, face, 0, long, low, low + 0.26, INN_OAK, k=1.1)
        _pane(p, face, 0, long, high - 0.2, high, INN_OAK, k=1.05)
        for sx in (0.08, long - 0.08):
            _rod(p, face, (sx, low), (sx, high), 0.2, INN_OAK)
    s = 0.25
    while s < u1 - u0:
        _pane(p, up, s - 0.07, s + 0.07, low - 0.16, low, INN_OAK, o=0.0, k=0.8)
        s += 0.5
    return lit, side, up


def _inn_roof(
    p: Painter, f: Frame, ground: Ground, high: float, rise: float, jetty: float, rng: random.Random
) -> Slope:
    """The inn's roof of old clay tiles, its ridge along the lit wall: the back slope, the gable
    over the shaded end framed in oak with a little window, and the front slope with a gutter;
    returns the front slope."""
    u0, u1, v0, v1 = ground
    eave, verge = 0.4, 0.35
    v0 -= jetty
    half = (v1 - v0) / 2
    k = rise / half
    ze = high - eave * k
    run = (u1 - u0) + 2 * verge
    top = ((0.0, half + eave), (run, half + eave))
    front = Slope((u0 - verge, v0 - eave, ze), (1, 0), (0, 1), k, run, top)
    back = Slope((u1 + verge, v1 + eave, ze), (-1, 0), (0, -1), k, run, top)
    _roof_plane(p, f, back, shade(INN_TILE, 0.62), "plain", rng)
    side = Face(f, u1, v0, False)
    deep = v1 - v0
    p.polygon(
        [side.at(0, high - 0.05), side.at(deep, high - 0.05), side.at(half, high + rise)],
        side.tone(INN_INFILL),
    )
    _rod(p, side, (0.2, high + 0.1), (deep - 0.2, high + 0.1), 0.18, INN_OAK)
    collar = high + rise * 0.45
    lo = half * (collar - high) / rise
    _rod(p, side, (lo, collar), (deep - lo, collar), 0.15, INN_OAK)
    _rod(p, side, (half, high + 0.1), (half, high + rise - 0.2), 0.16, INN_OAK)
    for s in (half - 1.4, half + 1.4):
        top_z = high + rise * (1 - abs(s - half) / half)
        _rod(p, side, (s, high + 0.1), (s, top_z - 0.1), 0.14, INN_OAK)
    _inn_leaded(p, side, half - 0.45, half + 0.45, collar + 0.25, collar + 1.0, (70, 62, 66))
    a = side.at
    p.glaze(
        [
            a(-0.1, high),
            a(half, high + rise),
            a(deep + 0.1, high),
            a(deep - 0.5, high),
            a(half, high + rise - 0.55),
            a(0.5, high),
        ],
        (20, 18, 30),
        0.22,
    )
    _roof_plane(p, f, front, INN_TILE, "plain", rng)
    _ts_mottle(p, f, (u0, u1, v0, v0 + 0.01), (110, 128, 70), rng, 0, 0.3)
    for b0, b1 in (
        ((-eave, ze), (half, high + rise + 0.08)),
        ((half, high + rise + 0.08), (deep + eave, ze)),
    ):
        _bar(
            p,
            side.at(b0[0], b0[1], verge),
            side.at(b1[0], b1[1], verge),
            0.2 * M,
            shade(INN_OAK, 1.2),
        )
    _caps(p, f, front, shade(INN_TILE, 0.92))
    _gutter(p, f, front, INN_OAK, 1)
    return front


def _inn_lichen(p: Painter, f: Frame, slope: Slope, rng: random.Random, count: int) -> None:
    """Patches of yellow-green lichen and moss on an old tiled slope."""
    blobs = []
    deep = max(b for _, b in slope.top)
    for _ in range(count):
        a, b = rng.uniform(0.3, slope.length - 0.3), rng.uniform(0.1, deep - 0.3)
        x, y = f.spot(slope.spot(a, b))
        r = rng.uniform(0.15, 0.4) * M
        blobs.append((x - r, y - r * 0.6, x + r, y + r * 0.6))
    p.soft(blobs, (150, 150, 72), 0.35, 0.1 * M)


def _inn_dormer(p: Painter, f: Frame, slope: Slope, a: float, rng: random.Random) -> None:
    """A gabled dormer standing out of the front slope `a` along it: a little front framed in oak
    over amber plaster round a leaded casement, under a tiled gable."""
    u, v, _ = slope.spot(a, 0)
    vf = v + 0.55
    zb = slope.height(u, vf) + 0.05
    wide, tall, rise = 1.6, 1.25, 0.9
    face = Face(f, u - wide / 2, vf, True)
    cheek_back = vf + tall / slope.pitch + 0.3
    end = Face(f, u + wide / 2, vf, False)
    p.polygon(
        [end.at(0, zb), end.at(0, zb + tall), end.at(cheek_back - vf, zb + tall)],
        end.tone(INN_INFILL),
    )
    _pane(p, face, 0, wide, zb, zb + tall, INN_INFILL)
    for s in (0.06, wide - 0.06):
        _rod(p, face, (s, zb), (s, zb + tall), 0.14, INN_OAK)
    _inn_leaded(p, face, 0.35, wide - 0.35, zb + 0.2, zb + tall - 0.15, (66, 60, 66))
    a_ = face.at
    p.polygon(
        [a_(-0.15, zb + tall), a_(wide + 0.15, zb + tall), a_(wide / 2, zb + tall + rise)],
        face.tone(INN_INFILL),
    )
    _rod(p, face, (wide / 2, zb + tall), (wide / 2, zb + tall + rise - 0.1), 0.1, INN_OAK)
    right = Slope(
        (u + wide / 2 + 0.15, vf - 0.1, zb + tall),
        (0, 1),
        (-1, 0),
        rise / (wide / 2 + 0.15),
        cheek_back - vf + 0.1,
        ((0.0, wide / 2 + 0.15), (cheek_back - vf + 0.1, wide / 2 + 0.15)),
    )
    _roof_plane(p, f, right, shade(INN_TILE, SHADED), "plain", rng)
    for s0, s1 in (
        ((-0.2, zb + tall - 0.05), (wide / 2, zb + tall + rise + 0.05)),
        ((wide / 2, zb + tall + rise + 0.05), (wide + 0.2, zb + tall - 0.05)),
    ):
        _bar(p, a_(*s0, 0.12), a_(*s1, 0.12), 0.16 * M, shade(INN_OAK, 1.2))


def _inn_chimney_breast(
    p: Painter, f: Frame, u: float, v0: float, v1: float, low: float, high: float, ridge: float
) -> None:
    """A great chimney breast of brick up the outside of the gable from the ground: stepped in
    twice with tiled weatherings as it rises, a tall stack through the verge and two clay pots."""
    stages = (
        (0.0, low + 0.6, 0.75, 0.0),
        (low + 0.6, high + 1.2, 0.5, 0.2),
        (high + 1.2, ridge + 1.5, 0.5, 0.35),
    )
    for z0, z1, out, inset in stages:
        g = (u, u + out, v0 + inset, v1 - inset)
        lit, side = _hall(p, f, g, z0, z1, INN_BRICK, shade(INN_BRICK, 1.1))
        for face, long in ((lit, out), (side, v1 - v0 - 2 * inset)):
            z = z0 + 0.3
            while z < z1:
                _rod(p, face, (0, z), (long, z), 0.03, shade(INN_BRICK, 0.82))
                z += 0.3
    for z, out, inset in ((low + 0.6, 0.75, 0.0), (high + 1.2, 0.5, 0.2)):
        _hall(
            p,
            f,
            (u, u + out + 0.05, v0 + inset - 0.05, v1 - inset + 0.05),
            z - 0.12,
            z + 0.05,
            INN_TILE,
            shade(INN_TILE, 1.15),
        )
    top = ridge + 1.5
    _hall(
        p,
        f,
        (u - 0.05, u + 0.6, v0 + 0.1, v1 - 0.1),
        top,
        top + 0.22,
        shade(INN_BRICK, 0.9),
        shade(INN_BRICK, 1.05),
    )
    for dv in (0.35, 0.95):
        _turned3(
            p,
            f,
            (u + 0.27, v0 + 0.2 + dv, top + 0.22),
            [(0.0, 0.15), (0.5, 0.11), (0.56, 0.15)],
            (196, 116, 72),
            (40, 32, 28),
        )
    x, y = f.at(u + 0.3, v0 + 0.8, top + 1.0)
    p.soft(
        [
            (x - 0.4 * M, y - 0.6 * M, x + 0.6 * M, y + 0.3 * M),
            (x + 0.2 * M, y - 1.6 * M, x + 1.4 * M, y - 0.5 * M),
        ],
        (226, 226, 230),
        0.55,
        0.25 * M,
    )


def _inn_shafts(p: Painter, f: Frame, u: float, v: float, z0: float, z1: float) -> None:
    """A pair of tall brick chimney shafts set diagonally on a square base on the ridge, with
    corbelled tops."""
    _hall(
        p,
        f,
        (u - 0.75, u + 0.75, v - 0.45, v + 0.45),
        z0,
        z0 + 1.0,
        INN_BRICK,
        shade(INN_BRICK, 1.08),
    )
    for du in (-0.35, 0.35):
        cu = u + du
        pts = [(cu - 0.28, v), (cu, v - 0.28), (cu + 0.28, v), (cu, v + 0.28)]
        for z in (z0 + 1.0,):
            lit = [
                (pts[0][0], pts[0][1], z),
                (pts[1][0], pts[1][1], z),
                (pts[1][0], pts[1][1], z1),
                (pts[0][0], pts[0][1], z1),
            ]
            dark = [
                (pts[1][0], pts[1][1], z),
                (pts[2][0], pts[2][1], z),
                (pts[2][0], pts[2][1], z1),
                (pts[1][0], pts[1][1], z1),
            ]
            p.polygon([f.at(*q) for q in lit], INN_BRICK, shade(INN_BRICK, 0.6))
            p.polygon([f.at(*q) for q in dark], shade(INN_BRICK, SHADED), shade(INN_BRICK, 0.5))
            for zz in np.arange(z + 0.3, z1, 0.3):
                _rod3(
                    p,
                    f,
                    (pts[0][0], pts[0][1], zz),
                    (pts[1][0], pts[1][1], zz),
                    0.03,
                    shade(INN_BRICK, 0.8),
                )
        _hall(
            p,
            f,
            (cu - 0.3, cu + 0.3, v - 0.3, v + 0.3),
            z1,
            z1 + 0.25,
            shade(INN_BRICK, 0.92),
            (40, 32, 28),
        )


def _inn_bow(p: Painter, f: Frame, u0: float, u1: float, v: float, rng: random.Random) -> None:
    """A canted bow window jutting from the ground floor of the taproom, its leaded lights
    glowing amber from the fire and lamps inside, on a panelled base under a little lead roof."""
    out = 0.7
    z0, z1, z2 = 0.0, 0.75, 2.75
    a, b = u0 + out, u1 - out
    front = Face(f, a, v - out, True)

    def side_at(t: float, z: float) -> tuple[float, float, float]:
        return (b + t * (u1 - b), v - out + t * out, z)

    long = b - a
    _pane(p, front, 0, long, z0, z1, INN_OAK, k=1.2)
    q = [side_at(0, z0), side_at(1, z0), side_at(1, z1), side_at(0, z1)]
    p.polygon([f.at(*c) for c in q], shade(INN_OAK, 0.95))
    _inn_leaded(p, front, 0.12, long - 0.12, z1 + 0.12, z2 - 0.1, INN_GLOW)
    q = [side_at(0, z1), side_at(1, z1), side_at(1, z2), side_at(0, z2)]
    p.polygon([f.at(*c) for c in q], INN_OAK)
    q = [
        side_at(0.12, z1 + 0.12),
        side_at(0.9, z1 + 0.12),
        side_at(0.9, z2 - 0.1),
        side_at(0.12, z2 - 0.1),
    ]
    p.polygon([f.at(*c) for c in q], shade(INN_GLOW, 0.86))
    for t in (0.37, 0.64):
        _rod3(p, f, side_at(t, z1 + 0.12), side_at(t + 0.1, z2 - 0.1), 0.02, shade(INN_GLOW, 0.5))
        _rod3(p, f, side_at(t + 0.1, z1 + 0.12), side_at(t, z2 - 0.1), 0.02, shade(INN_GLOW, 0.5))
    lead = (92, 96, 104)
    _pane(p, front, -0.05, long + 0.05, z2, z2 + 0.18, INN_OAK, k=1.15)
    q = [side_at(0, z2), side_at(1, z2), side_at(1, z2 + 0.18), side_at(0, z2 + 0.18)]
    p.polygon([f.at(*c) for c in q], shade(INN_OAK, 0.95))
    roof = [
        (a - 0.05, v - out - 0.1, z2 + 0.18),
        (b + 0.05, v - out - 0.1, z2 + 0.18),
        (u1 + 0.1, v, z2 + 0.18),
        (u1, v, z2 + 0.42),
        (u0, v, z2 + 0.42),
        (u0 - 0.1, v, z2 + 0.18),
    ]
    p.polygon([f.at(*c) for c in roof], lead, shade(lead, 0.6))
    x, y = f.at((u0 + u1) / 2, v - out - 1.2)
    p.soft([(x - 1.6 * M, y - 0.6 * M, x + 1.6 * M, y + 0.6 * M)], INN_GLOW, 0.25, 0.6 * M)


def _inn_sign(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """The inn's sign on a scrolled iron bracket out from the wall: a big board in a gilt frame
    painted with a foaming tankard of amber ale on black, hung on two chains."""
    reach, wide, tall = 2.5, 1.85, 1.7
    _rod3(p, f, (u, v, z), (u, v - reach, z), 0.1, TS_IRON)
    _rod3(p, f, (u, v, z - 0.8), (u, v - 1.2, z), 0.07, TS_IRON)
    curl = [
        (u, v - 0.55 - 0.24 * math.cos(t), z - 0.28 + 0.22 * math.sin(t))
        for t in np.linspace(0, 1.8 * math.pi, 10)
    ]
    for q0, q1 in itertools.pairwise(curl):
        _rod3(p, f, q0, q1, 0.05, TS_IRON)
    x, y = f.at(u, v - reach, z)
    p.blob(x - 0.12 * M, y - 0.12 * M, x + 0.12 * M, y + 0.12 * M, INN_GILT)
    top, bottom = z - 0.3, z - 0.3 - tall
    b0, b1 = v - reach + 0.25, v - reach + 0.25 + wide
    for vv in (b0 + 0.12, b1 - 0.12):
        _rod3(p, f, (u, vv, z), (u, vv, top), 0.035, TS_IRON)
    board = Face(f, u, b0, False)
    _pane(p, board, 0, wide, bottom, top, INN_GILT, k=1.2)
    _pane(p, board, 0.16, wide - 0.16, bottom + 0.16, top - 0.16, (40, 34, 34), k=1.25)
    cs, cz = wide / 2 - 0.12, bottom + 0.32
    w, h = 0.42, 0.85
    _pane(p, board, cs - w, cs + w, cz, cz + h, INN_ALE, o=0.02, k=1.12)
    _pane(p, board, cs - w, cs - w + 0.22, cz, cz + h, INN_ALE, o=0.02, k=1.5)
    for dz in (0.06, h - 0.14):
        _pane(p, board, cs - w, cs + w, cz + dz, cz + dz + 0.08, (110, 66, 26), o=0.02, k=1.25)
    handle = [
        board.at(cs + w + 0.24 * math.cos(t), cz + h * 0.55 + 0.27 * math.sin(t), 0.03)
        for t in np.linspace(-math.pi / 2, math.pi / 2, 8)
    ]
    for q0, q1 in itertools.pairwise(handle):
        _bar(p, q0, q1, 0.1 * M, shade(INN_ALE, 0.75))
    foam = [
        board.at(cs + (w + 0.06) * math.cos(t), cz + h + 0.22 * math.sin(t), 0.03)
        for t in np.linspace(0, math.pi, 9)
    ]
    p.polygon(foam, INN_FOAM)
    for ds, dz in ((-0.24, 0.12), (0.02, 0.2), (0.26, 0.1)):
        x, y = board.at(cs + ds, cz + h + dz, 0.03)
        p.blob(x - 0.15 * M, y - 0.12 * M, x + 0.15 * M, y + 0.12 * M, INN_FOAM)
    x, y = board.at(cs + w + 0.12, cz + h - 0.05, 0.03)
    p.blob(x - 0.08 * M, y - 0.1 * M, x + 0.08 * M, y + 0.1 * M, INN_FOAM)


def _inn_lantern(p: Painter, face: Face, s: float, z: float) -> None:
    """A black coach lamp on a bracket over the door, lit."""
    _rod(p, face, (s, z - 0.1), (s, z + 0.15), 0.06, TS_IRON)
    a, b = face.at(s, z + 0.1), face.at(s, z + 0.1, 0.45)
    _bar(p, a, b, 0.05 * M, TS_IRON)
    x, y = b
    p.polygon(
        [
            (x - 0.18 * M, y),
            (x + 0.18 * M, y),
            (x + 0.14 * M, y + 0.5 * M),
            (x - 0.14 * M, y + 0.5 * M),
        ],
        INN_GLOW,
        TS_IRON,
    )
    p.polygon([(x - 0.24 * M, y), (x + 0.24 * M, y), (x, y - 0.2 * M)], TS_IRON)
    p.soft([(x - 0.6 * M, y - 0.4 * M, x + 0.6 * M, y + 0.9 * M)], INN_GLOW, 0.35, 0.3 * M)


def _inn_basket(p: Painter, face: Face, s: float, z: float, rng: random.Random) -> None:
    """A hanging basket of trailing flowers on a bracket."""
    _rod(
        p,
        face,
        (s, z),
        (
            s,
            z + 0.1,
        ),
        0.05,
        TS_IRON,
    )
    _bar(p, face.at(s, z + 0.05), face.at(s, z + 0.05, 0.4), 0.04 * M, face.tone(TS_IRON))
    x, y = face.at(s, z - 0.35, 0.4)
    p.blob(x - 0.36 * M, y - 0.3 * M, x + 0.36 * M, y + 0.36 * M, (58, 100, 48))
    for _ in range(9):
        dx, dy = rng.uniform(-0.32, 0.32) * M, rng.uniform(-0.26, 0.5) * M
        c = rng.choice(((226, 54, 70), (244, 236, 220), (236, 120, 170), (150, 90, 200)))
        p.blob(x + dx - 0.08 * M, y + dy - 0.08 * M, x + dx + 0.08 * M, y + dy + 0.08 * M, c)


def _inn_ring(
    p: Painter,
    f: Frame,
    c: tuple[float, float, float],
    e1: tuple[float, float, float],
    e2: tuple[float, float, float],
    r: float,
    colour: RGB,
) -> None:
    """The half of a hoop `r` round `c` in the plane of `e1` and `e2` that faces the eye."""
    pts = [
        tuple(c[i] + e1[i] * r * math.cos(t) + e2[i] * r * math.sin(t) for i in range(3))
        for t in np.linspace(0, 2 * math.pi, 25)
    ]
    for q0, q1 in itertools.pairwise(pts):
        n = [(q0[i] + q1[i]) / 2 - c[i] for i in range(3)]
        if n[0] - n[1] + n[2] > -0.02:
            _rod3(p, f, q0, q1, 0.06, colour)


def _inn_cask(
    p: Painter, f: Frame, u: float, v: float, z: float = 0.0, lying: bool = False, size: float = 1.0
) -> None:
    """A cask of oak bound with iron hoops, standing on end at (u, v, z) or lying along u on its
    side."""
    r0, r1, long = 0.3 * size, 0.38 * size, 0.85 * size
    hoops = (0.08, 0.26, long - 0.26, long - 0.08)
    if lying:
        y = z + r1
        _cylinder(p, f, (u - long / 2, v, y), (u, v, y), r0, INN_CASK, r1=r1, steps=14, gloss=0.18)
        _cylinder(
            p,
            f,
            (u, v, y),
            (u + long / 2, v, y),
            r1,
            INN_CASK,
            r1=r0,
            cap=shade(INN_CASK, 1.08),
            steps=14,
            gloss=0.18,
        )
        for h in hoops:
            rr = r1 - (r1 - r0) * ((h - long / 2) / (long / 2)) ** 2 + 0.012
            _inn_ring(p, f, (u - long / 2 + h, v, y), (0, 1, 0), (0, 0, 1), rr, INN_HOOP)
        x, yy = f.at(u + long / 2 + 0.01, v, y)
        p.blob(x - 0.06 * M, yy - 0.06 * M, x + 0.06 * M, yy + 0.06 * M, shade(INN_CASK, 0.6))
        return
    _turned3(
        p, f, (u, v, z), [(0.0, r0), (long / 2, r1), (long, r0)], INN_CASK, shade(INN_CASK, 1.12)
    )
    for h in hoops:
        rr = r1 - (r1 - r0) * ((h - long / 2) / (long / 2)) ** 2 + 0.012
        _inn_ring(p, f, (u, v, z + h), (1, 0, 0), (0, 1, 0), rr, INN_HOOP)


def _inn_table(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    rng: random.Random,
    drinkers: list[tuple[float, int, RGB]],
) -> None:
    """A trestle table along u with a bench on either side and drinkers on them, tankards of
    ale before them: each drinker `along` the table, on the far (1) or near (-1) bench."""
    at = _straight(u, v)
    wood = (150, 108, 66)
    long = 2.2
    for side in (1,):
        _block(
            p,
            f,
            at,
            (0.1, long - 0.1),
            (-0.85 * side - 0.15, -0.85 * side + 0.15),
            (0.38, 0.45),
            wood,
            shade(wood, 1.1),
            0.7,
        )
    for a, side, coat in drinkers:
        if side == 1:
            _ts_person(
                p,
                f,
                *at(a, -0.85, 0.0)[:2],
                coat,
                z=0.45,
                seated=True,
                hat=rng.choice(("cap", "", "bowler")),
                hat_colour=rng.choice(((70, 56, 44), (40, 36, 34), (110, 84, 60))),
            )
    for a in (0.3, long - 0.3):
        _rod3(p, f, at(a, 0.25, 0.0), at(a, -0.25, 0.72), 0.08, shade(wood, 0.7))
        _rod3(p, f, at(a, -0.25, 0.0), at(a, 0.25, 0.72), 0.08, shade(wood, 0.8))
    _block(p, f, at, (0.0, long), (-0.42, 0.42), (0.72, 0.8), wood, shade(wood, 1.12), 0.7)
    for k in range(int(long / 0.2)):
        _rod3(p, f, at(k * 0.2, -0.42, 0.8), at(k * 0.2, 0.42, 0.8), 0.02, shade(wood, 0.92))
    for a in [d[0] for d in drinkers]:
        x, y = f.at(*at(a, -0.05 if a % 2 else 0.1, 0.8))
        p.rect(x - 0.1 * M, y - 0.28 * M, x + 0.1 * M, y, INN_ALE)
        p.blob(x - 0.11 * M, y - 0.36 * M, x + 0.11 * M, y - 0.22 * M, INN_FOAM)
    _block(p, f, at, (0.1, long - 0.1), (0.7, 1.0), (0.38, 0.45), wood, shade(wood, 1.1), 0.7)
    for a, side, coat in drinkers:
        if side == -1:
            _ts_person(
                p,
                f,
                *at(a, 0.85, 0.0)[:2],
                coat,
                z=0.45,
                seated=True,
                hat=rng.choice(("cap", "")),
                hat_colour=rng.choice(((70, 56, 44), (60, 46, 40))),
            )


def _inn_stable(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The stable range behind the inn: tarred weatherboards on a brick plinth under a tiled
    roof, two stable doors with their upper halves open and a bay horse looking out over one,
    and a hay loft door under a hoist in a gablet over them."""
    u0, u1, v0, v1 = ground
    high = 3.4
    _ts_cast(p, f, ground, 3.0)
    lit, side = _hall(p, f, ground, 0, high, INN_BOARD, None)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        z = 0.75
        while z < high:
            _rod(p, face, (0, z), (long, z), 0.05, shade(INN_BOARD, 0.6))
            _rod(p, face, (0, z - 0.05), (long, z - 0.05), 0.03, shade(INN_BOARD, 1.25))
            z += 0.25
        _pane(p, face, 0, long, 0, 0.5, INN_BRICK, k=0.9)
    deep = v1 - v0
    for s in (1.3, deep - 1.1):
        _pane(p, side, s - 0.65, s + 0.65, 0.5, 2.4, (150, 104, 58))
        _pane(p, side, s - 0.55, s + 0.55, 1.4, 2.3, (34, 28, 26))
        for k in range(4):
            ss = s - 0.55 + 0.275 * (k + 0.5)
            _rod(p, side, (ss, 0.55), (ss, 1.35), 0.03, shade((150, 104, 58), 0.7))
        _rod(p, side, (s - 0.6, 1.38), (s + 0.6, 1.38), 0.08, shade((150, 104, 58), 0.85))
    hx, hv = u1, v0 + 1.3

    def horse(a: float, s: float, h: float) -> tuple[float, float, float]:
        return (hx + a, hv + s, h)

    coat = (214, 212, 206)
    neck = [
        horse(0.0, -0.25, 1.4),
        horse(0.0, 0.25, 1.4),
        horse(0.35, 0.18, 2.25),
        horse(0.45, -0.1, 2.3),
    ]
    p.polygon([f.at(*q) for q in neck], shade(coat, SHADED))
    _ts_oval(p, f, lambda a, s, h: horse(a, 0.0, h), 0.62, 2.0, 0.42, 0.15, coat, tilt=-0.9)
    p.blob(*f.at(*horse(0.8, 0.0, 1.8)), *f.at(*horse(1.0, 0.0, 1.62)), (120, 110, 110))
    _rod3(p, f, horse(0.25, 0.0, 2.4), horse(0.3, 0.0, 2.6), 0.07, shade(coat, 0.8))
    _rod3(p, f, horse(0.05, 0.0, 2.25), horse(0.1, 0.0, 1.5), 0.12, (150, 146, 140))
    eave, verge = 0.35, 0.3
    half = (u1 - u0) / 2
    rise = 3.2
    k = rise / half
    ze = high - eave * k
    run = deep + 2 * verge
    top = ((0.0, half + eave), (run, half + eave))
    right = Slope((u1 + eave, v0 - verge, ze), (0, 1), (-1, 0), k, run, top)
    left = Slope((u0 - eave, v1 + verge, ze), (0, -1), (1, 0), k, run, top)
    _roof_plane(p, f, left, shade(INN_TILE, 0.92), "plain", rng)
    p.polygon(
        [lit.at(0, high - 0.05), lit.at(u1 - u0, high - 0.05), lit.at(half, high + rise)],
        lit.tone(INN_BOARD),
    )
    _roof_plane(p, f, right, shade(INN_TILE, SHADED * 0.95), "plain", rng)
    _caps(p, f, right, shade(INN_TILE, 0.82))
    _inn_lichen(p, f, right, rng, 10)
    gs = deep / 2 + 0.6
    gv = v0 + gs
    face = Face(f, u1 - 0.15, gv - 0.9, False)
    gz = high - 0.1
    p.polygon(
        [
            face.at(0, gz),
            face.at(1.8, gz),
            face.at(1.8, gz + 1.4),
            face.at(0.9, gz + 2.2),
            face.at(0, gz + 1.4),
        ],
        face.tone(INN_BOARD, 1.1),
    )
    _pane(p, face, 0.4, 1.4, gz + 0.1, gz + 1.3, (176, 140, 72))
    _pane(p, face, 0.5, 1.3, gz + 0.2, gz + 0.9, (214, 186, 96))
    _bar(
        p, face.at(0.9, gz + 1.75, 0.0), face.at(0.9, gz + 1.75, 0.9), 0.14 * M, face.tone(INN_OAK)
    )
    _bar(p, face.at(0.9, gz + 1.7, 0.85), face.at(0.9, gz + 0.6, 0.85), 0.03 * M, (176, 150, 100))
    for s0, s1 in (((-0.15, gz + 1.3), (0.9, gz + 2.3)), ((0.9, gz + 2.3), (1.95, gz + 1.3))):
        _bar(p, face.at(*s0, 0.1), face.at(*s1, 0.1), 0.18 * M, shade(INN_TILE, 0.8))
    _bar(
        p,
        f.at(u1 + eave, v0 - verge, ze),
        f.at(u1 + eave, v1 + verge, ze),
        0.14 * M,
        shade(INN_OAK, 1.1),
    )


def _inn_dray(p: Painter, f: Frame, u: float, v: float) -> None:
    """A brewer's dray standing along the front, heading along u: a low flat bed of red-brown
    on four yellow wheels, a pyramid of casks lashed on it, the drayman in his leather apron on
    the box and a dark shire horse with white feathers in the shafts."""
    at = _straight(u, v)
    body, wheel = (138, 56, 40), (214, 168, 64)
    for a, r in ((0.5, 0.55), (3.0, 0.45)):
        _ts_wheel(p, f, at, a, -0.8, r, wheel, 12)
    _block(p, f, at, (-0.1, 3.6), (-0.82, 0.82), (0.85, 1.05), body, shade(body, 1.15), 0.7)
    for a in (0.35, 1.25, 2.15):
        _inn_cask(p, f, *at(a + 0.42, 0.42, 0.0)[:2], z=1.05, lying=True)
    for a in (0.8, 1.7):
        _inn_cask(p, f, *at(a + 0.42, 0.0, 0.0)[:2], z=1.6, lying=True)
    for a in (0.35, 1.25, 2.15):
        _inn_cask(p, f, *at(a + 0.42, -0.42, 0.0)[:2], z=1.05, lying=True)
    _block(p, f, at, (3.0, 3.6), (-0.6, 0.6), (1.05, 1.7), body, shade(body, 1.15), 0.7)
    _ts_person(
        p,
        f,
        *at(3.3, 0.0, 0.0)[:2],
        (98, 66, 44),
        legs=(60, 50, 44),
        hat="cap",
        hat_colour=(60, 50, 44),
        z=1.7,
        seated=True,
        apron=(150, 110, 70),
    )
    for side in (-0.55, 0.55):
        _rod3(p, f, at(3.6, side, 1.0), at(5.0, side * 0.8, 1.25), 0.08, shade(body, 0.7))
    _ts_horse(p, f, _straight(u + 5.6, v), (74, 46, 34), (30, 24, 22), socks=True, head_down=True)
    for a, r in ((0.5, 0.55), (3.0, 0.45)):
        _ts_wheel(p, f, at, a, 0.84, r, wheel, 12)


def _inn_trough(p: Painter, f: Frame, u: float, v: float) -> None:
    """A stone horse trough full of water."""
    stone = (170, 164, 150)
    _hall(p, f, (u, u + 1.8, v - 0.35, v + 0.35), 0, 0.7, stone, None)
    _ts_rect(p, f, (u + 0.1, u + 1.7, v - 0.25, v + 0.25), (92, 120, 130), 0.7)
    _ts_rect(p, f, (u + 0.1, u + 0.8, v - 0.25, v - 0.05), (150, 176, 186), 0.7)


def _inn_yard(p: Painter, f: Frame, ground: Ground) -> None:
    """The inn's forecourt: setts before its front, fraying at their edge into trodden earth
    that melts into the grass."""
    u0, u1, v0, v1 = ground
    lay_ground(
        p,
        f,
        [(u0 - 0.4, v0 - 0.6), (u1 + 0.4, v0 - 1.0), (u1 + 0.6, v1), (u0 - 0.6, v1)],
        "earth",
        fray=1.2,
        seed=6,
    )
    _ts_worn(p, f, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "setts", 7)


def tavern() -> Sprite:
    """A coaching inn on a site 24 by 21 m: a long house 18 m long whose upper floor of close-set
    dark oak studs and amber plaster juts over a ground floor of warm brick, under an old roof of
    clay tiles with lichen on it, two gabled dormers, a pair of diagonal shafts on its ridge and
    a great chimney breast up its gable; a carriage arch through it to the yard, a lit bow
    window to the taproom, a door under a coach lamp between hanging baskets, a painted sign of a
    foaming tankard swinging from an iron bracket, casks by the door, trestle tables of drinkers
    on the setts; behind it a weatherboarded stable with a horse looking over its door and a
    hay loft under a hoist; at the front a brewer's dray loaded with casks."""
    rng = random.Random(1784)
    p = Painter(48, 50, (24, 34))
    f = _ts_frame(11.7, 12.2)
    _inn_yard(p, f, (1.2, 22.4, 3.8, 10.4))
    _ts_worn(p, f, [(9.0, 17.0), (21.2, 17.0), (21.2, 20.6), (9.0, 20.6)], "setts", 8)
    _ts_tree(p, f, 4.0, 22.5, rng, 10.0, (64, 100, 44))
    _inn_stable(p, f, (15.4, 20.4, 17.0, 21.2), rng)
    ground = (1.0, 19.0, 10.0, 17.0)
    low, high, jetty = 3.3, 6.7, 0.55
    _ts_cast(p, f, ground, 4.0)
    lit, side, up = _inn_walls(p, f, ground, low, high, jetty, rng)
    a0, a1 = 10.5, 13.5
    arch = [
        lit.at((a0 + a1) / 2 + 1.5 * math.cos(t), 2.3 + 0.85 * math.sin(t))
        for t in np.linspace(0, math.pi, 13)
    ]
    p.polygon([lit.at(a1, 0), *arch, lit.at(a0, 0)], (40, 32, 28))
    p.polygon(
        [
            f.at(ground[0] + a0, ground[2], 0),
            f.at(ground[0] + a0, ground[2] + 1.4, 0),
            f.at(ground[0] + a0, ground[2] + 1.4, 2.6),
            f.at(ground[0] + a0, ground[2], 3.0),
        ],
        (96, 74, 58),
    )
    p.polygon(
        [
            f.at(ground[0] + a0, ground[2], 0),
            f.at(ground[0] + a1, ground[2], 0),
            f.at(ground[0] + a1 - 0.6, ground[2] + 1.2, 0),
            f.at(ground[0] + a0, ground[2] + 1.2, 0),
        ],
        shade(INN_SETT, 0.7),
    )
    outer = [
        lit.at((a0 + a1) / 2 + 1.75 * math.cos(t), 2.3 + 1.05 * math.sin(t))
        for t in np.linspace(0, math.pi, 13)
    ]
    p.polygon(outer + arch[::-1], lit.tone(shade(INN_BRICK, 1.12)))
    for t in np.linspace(0.15, math.pi - 0.15, 7):
        _rod(
            p,
            lit,
            ((a0 + a1) / 2 + 1.5 * math.cos(t), 2.3 + 0.85 * math.sin(t)),
            ((a0 + a1) / 2 + 1.75 * math.cos(t), 2.3 + 1.05 * math.sin(t)),
            0.03,
            shade(INN_BRICK, 0.7),
        )
    x, y = lit.at((a0 + a1) / 2, 2.9)
    _bar(p, (x, y), (x, y + 0.5 * M), 0.04 * M, TS_IRON)
    p.polygon(
        [
            (x - 0.15 * M, y + 0.5 * M),
            (x + 0.15 * M, y + 0.5 * M),
            (x + 0.11 * M, y + 0.9 * M),
            (x - 0.11 * M, y + 0.9 * M),
        ],
        INN_GLOW,
        TS_IRON,
    )
    p.soft([(x - 0.8 * M, y + 0.0 * M, x + 0.8 * M, y + 1.6 * M)], INN_GLOW, 0.35, 0.4 * M)
    _door(p, lit, 7.6, 1.1, 0.0, 2.3, INN_BRICK, (98, 62, 40), INN_OAK, planks=True)
    _pane(p, lit, 7.1, 7.55, 0.05, 2.2, INN_GLOW, o=0.01)
    _inn_lantern(p, lit, 7.6, 2.75)
    _inn_basket(p, lit, 6.6, 2.7, rng)
    _inn_basket(p, lit, 8.6, 2.7, rng)
    _inn_leaded(p, lit, 15.0, 16.4, 0.9, 2.4, (70, 62, 66))
    _inn_leaded(p, lit, 9.2, 10.0, 1.0, 2.3, shade(INN_GLOW, 0.9))
    for s in (1.6, 4.2, 6.8, 9.6, 12.4, 15.6):
        _inn_leaded(
            p,
            up,
            s - 0.6,
            s + 0.6,
            low + 0.7,
            low + 2.4,
            (70, 62, 70) if s not in (4.2, 12.4) else shade(INN_GLOW, 0.92),
        )
    for s in (3.0, 5.5):
        _inn_leaded(p, side, s - 0.5, s + 0.5, 1.0, 2.3, (60, 54, 60))
    up_side = Face(f, ground[1], ground[2] - jetty, False)
    _inn_leaded(p, up_side, 4.4, 5.6, low + 0.7, low + 2.4, (60, 54, 60))
    front = _inn_roof(p, f, ground, high, 4.0, jetty, rng)
    _inn_lichen(p, f, front, rng, 22)
    _inn_shafts(p, f, 6.0, (ground[2] + ground[3] - jetty) / 2, high + 3.2, high + 6.0)
    for a in (5.2, 12.2):
        _inn_dormer(p, f, front, a, rng)
    _inn_chimney_breast(p, f, ground[1], ground[2] + 2.6, ground[2] + 4.2, low, high, high + 4.0)
    _inn_bow(p, f, ground[0] + 2.0, ground[0] + 5.4, ground[2], rng)
    _inn_sign(p, f, ground[0] + 0.7, ground[2] - jetty, low + 1.6)
    _inn_cask(p, f, 10.6, 9.0, lying=True)
    _inn_cask(p, f, 10.6, 9.0, z=0.72, lying=True, size=0.9)
    _inn_cask(p, f, 9.6, 8.7)
    _inn_cask(p, f, 9.9, 7.9, size=0.85)
    _inn_trough(p, f, 16.4, 8.6)
    _ts_person(p, f, 13.6, 8.2, (120, 46, 40), hat="cap", hat_colour=(50, 44, 40))
    _inn_table(
        p,
        f,
        1.6,
        6.4,
        rng,
        [
            (0.5, 1, (90, 110, 70)),
            (1.5, 1, (150, 60, 50)),
            (0.9, -1, (70, 76, 110)),
            (1.8, -1, (170, 150, 110)),
        ],
    )
    _ts_person(p, f, 4.7, 8.1, (96, 70, 52), hat="cap", hat_colour=(70, 56, 44), carry=INN_ALE)
    _ts_person(p, f, 5.5, 7.5, (60, 70, 96), hat="bowler", hat_colour=(44, 38, 34), carry=INN_ALE)
    _ts_person(p, f, 6.6, 7.8, (176, 150, 110), carry=INN_ALE, hat_colour=(120, 80, 50))
    _ts_person(
        p,
        f,
        5.6,
        6.6,
        (150, 64, 60),
        skirt=True,
        apron=(244, 238, 222),
        hat="bonnet",
        hat_colour=(244, 238, 222),
        carry=INN_ALE,
    )
    _inn_table(
        p,
        f,
        6.4,
        4.0,
        rng,
        [(0.6, 1, (110, 96, 70)), (1.6, 1, (60, 80, 100)), (1.1, -1, (140, 110, 70))],
    )
    _ts_person(p, f, 3.4, 3.2, (80, 92, 70), hat="bowler", hat_colour=(52, 44, 38), carry=INN_ALE)
    _inn_dray(p, f, 12.2, 4.6)
    _ts_person(
        p,
        f,
        11.3,
        6.2,
        (98, 66, 44),
        legs=(60, 50, 44),
        hat="cap",
        hat_colour=(60, 50, 44),
        apron=(150, 110, 70),
    )
    _inn_cask(p, f, 11.9, 6.4, lying=True)
    return p.sprite()
