"""The sculptor's yard, the crystal glassworks and the perfumery, built like models on a layout and
measured in metres by the house (parts.METRE).

The sculptor works in a stonemason's yard walled in rough limestone: a workshop of pale ashlar
under grey slates, its great north-light window running from the wall up into the roof, an open
timber shed beside it, blocks of white marble and cream limestone resting on timber skids,
sheerlegs lifting a block on a chain, figures and busts in hand under sacking on the bankers,
white chips and dust everywhere, and at the gate a finished white statue on its plinth.

The crystal glassworks is an elegant cutting works: a long hall in white stucco with tall arched
windows on the cutters at their wheels, a glass lantern of cut facets glinting along its ridge, a
crystal chandelier lit in its end window, a little octagonal furnace house glowing blue-white,
and crates of glass packed in straw by its loading door.

The perfumery is a perfume maker's house in cream and rose under a lilac-grey roof, a gilt
perfume bottle on its ridge and a balcony of flower boxes, its glasshouse still room bright with
copper alembics, and before it a little walled garden of lavender, roses and jasmine in rows,
with barrels and amphorae of oils by the wall."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np
from PIL import ImageDraw

from railroads.ui.pixel.art.arms_and_rails import (
    _block,
    _cylinder,
    _dot,
    _face,
    _normal,
    _straight,
    _towards,
    _turned3,
)
from railroads.ui.pixel.art.commerce import _glint
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import (
    SOIL,
    Face,
    Frame,
    Slope,
    Wall,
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
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

type Ground = tuple[float, float, float, float]


def _lux_frame(u: float, v: float) -> Frame:
    """The frame whose ground point (u, v) falls on the sprite's anchor."""
    return Frame(-(u + v) * M, -(u - v) * M / 2)


def _lux_ground(p: Painter, f: Frame, corners: list[tuple[float, float]], colour: RGB) -> None:
    """A flat patch of ground through `corners` (u, v)."""
    p.polygon([f.at(u, v) for u, v in corners], colour)


def _lux_bare(p: Painter, f: Frame, corners: list[tuple[float, float]]) -> None:
    """Clears the sprite through `corners` (u, v) down to nothing, so the map's own grass shows
    there: a lawn inside a paved court."""
    k = fineness()
    ax, ay = p.anchor
    outline = [(ax + x * k, ay + y * k) for x, y in (f.at(u, v) for u, v in corners)]
    ImageDraw.Draw(p.image).polygon(outline, fill=(0, 0, 0, 0))


def _lux_dust(
    p: Painter, f: Frame, spots: list[tuple[float, float, float]], colour: RGB, alpha: float
) -> None:
    """Soft patches of `colour` over the ground, one round each (u, v, reach)."""
    blobs = []
    for u, v, r in spots:
        x, y = f.at(u, v)
        blobs.append((x - r * M, y - r * M / 2, x + r * M, y + r * M / 2))
    p.soft(blobs, colour, alpha, 0.5 * M)


def _lux_shadow(p: Painter, f: Frame, ground: Ground, reach: float, k: float = 0.3) -> None:
    """The shadow a block on `ground` (u0, u1, v0, v1) casts `reach` metres over the ground
    beyond its shaded wall, the light coming from the top left."""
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


def _lux_ashlar(
    p: Painter, wall: Wall, z0: float, z1: float, stone: RGB, rng: random.Random, course: float
) -> None:
    """Dressed stone laid in courses `course` high over a wall from `z0` up to `z1`: each block a
    touch lighter or darker than the next, a fine joint between them and under every course."""
    face = wall.face
    z, row = z0, 0
    while z + course <= z1 + 1e-6:
        lo, hi = wall.extent(z + course)
        s = lo - (0.45 if row % 2 else 0.0)
        while s < hi:
            long = rng.uniform(0.75, 1.25)
            a, b = max(s, lo) + 0.03, min(s + long, hi) - 0.03
            if b - a > 0.12 and rng.random() < 0.55:
                tint = rng.choice((0.94, 0.97, 1.03, 1.05))
                _pane(p, face, a, b, z + 0.03, z + course - 0.03, stone, k=tint)
            if lo < s + long < hi:
                _rod(
                    p,
                    face,
                    (s + long, z + 0.04),
                    (s + long, z + course - 0.04),
                    0.03,
                    shade(stone, 0.86),
                )
            s += long
        if hi - lo > 0.1:
            _rod(p, face, (lo, z + course), (hi, z + course), 0.035, shade(stone, 0.84))
        z += course
        row += 1


def _lux_gable_u(
    p: Painter,
    f: Frame,
    ground: Ground,
    high: float,
    rise: float,
    roof: RGB,
    wall: RGB,
    rng: random.Random,
    cover: str = "slate",
    eave: float = 0.4,
    verge: float = 0.3,
    course: float | None = 0.42,
) -> tuple[Slope, Slope]:
    """A roof over `ground` (u0, u1, v0, v1) whose ridge runs along u, `rise` over its eaves
    `high` up, closing a gable over the shaded end wall, laid in ashlar `course` high if given;
    returns its front and back planes."""
    u0, u1, v0, v1 = ground
    half = (v1 - v0) / 2
    k = rise / half
    ze = high - eave * k
    run = (u1 - u0) + 2 * verge
    top = ((0.0, half + eave), (run, half + eave))
    front = Slope((u0 - verge, v0 - eave, ze), (1, 0), (0, 1), k, run, top)
    back = Slope((u1 + verge, v1 + eave, ze), (-1, 0), (0, -1), k, run, top)
    _roof_plane(p, f, back, shade(roof, 0.62), cover, rng)
    side = Face(f, u1, v0, False)
    gable = Wall(side, v1 - v0, high, high + rise)
    p.polygon(
        [side.at(0, high - 0.05), side.at(v1 - v0, high - 0.05), side.at(half, high + rise)],
        side.tone(wall),
    )
    if course is not None:
        _lux_ashlar(p, gable, high, high + rise, wall, rng, course)
    a = side.at
    p.glaze(
        [
            a(-0.1, high),
            a(half, high + rise),
            a(v1 - v0 + 0.1, high),
            a(v1 - v0 - 0.5, high),
            a(half, high + rise - 0.55),
            a(0.5, high),
        ],
        (20, 18, 30),
        0.22,
    )
    _roof_plane(p, f, front, roof, cover, rng)
    _caps(p, f, front, roof)
    for b0, b1 in (
        ((-eave, ze), (half, high + rise + 0.1)),
        ((half, high + rise + 0.1), (v1 - v0 + eave, ze)),
    ):
        _bar(
            p,
            side.at(b0[0], b0[1], verge),
            side.at(b1[0], b1[1], verge),
            0.16 * M,
            shade(roof, 0.66),
        )
    _gutter(p, f, front, shade(roof, 0.8), 1)
    return front, back


def _lux_glass_grid(
    p: Painter,
    corner: Callable[[float, float], Point],
    a: tuple[float, float],
    b: tuple[float, float],
    glass: RGB,
    frame: RGB,
    cols: int,
    rows: int,
    bar: float = 0.07,
) -> None:
    """A glazed panel through `corner(a, b)` from `a[0]` to `a[1]` across and `b[0]` to `b[1]`
    up: a frame round it, glass with the sky shining in its upper corner, and glazing bars,
    `cols` panes across and `rows` up."""
    (a0, a1), (b0, b1) = a, b
    p.polygon([corner(a0, b0), corner(a1, b0), corner(a1, b1), corner(a0, b1)], frame)
    i0, i1, j0, j1 = a0 + bar, a1 - bar, b0 + bar, b1 - bar
    p.polygon([corner(i0, j0), corner(i1, j0), corner(i1, j1), corner(i0, j1)], glass)
    sky = shade(glass, 1.32)
    w, h = i1 - i0, j1 - j0
    p.polygon([corner(i0, j1), corner(i0 + w * 0.55, j1), corner(i0, j1 - h * 0.6)], sky)
    p.polygon(
        [
            corner(i0 + w * 0.62, j1),
            corner(i0 + w * 0.78, j1),
            corner(i0 + w * 0.2, j0 + h * 0.08),
            corner(i0 + w * 0.06, j0 + h * 0.08),
        ],
        shade(glass, 1.18),
    )
    for c in range(1, cols):
        x = a0 + (a1 - a0) * c / cols
        _bar(p, corner(x, b0), corner(x, b1), bar * M, frame)
    for r in range(1, rows):
        y = b0 + (b1 - b0) * r / rows
        _bar(p, corner(a0, y), corner(a1, y), bar * 0.8 * M, frame)


# The sculptor's yard.

SCULPT_LIMESTONE: RGB = (230, 222, 200)
SCULPT_DRESSED: RGB = (244, 240, 228)
SCULPT_MARBLE: RGB = (248, 247, 242)
SCULPT_VEIN: RGB = (160, 166, 174)
SCULPT_DUST: RGB = (240, 236, 226)
SCULPT_RUBBLE: RGB = (192, 184, 164)
SCULPT_PLINTH: RGB = (196, 194, 186)
SCULPT_SLATE: RGB = (92, 98, 110)
SCULPT_TIMBER: RGB = (150, 112, 74)
SCULPT_SKID: RGB = (104, 78, 54)
SCULPT_SACKING: RGB = (178, 150, 106)
SCULPT_ROPE: RGB = (120, 96, 66)
SCULPT_CHAIN: RGB = (58, 58, 62)
SCULPT_GLASS: RGB = (120, 150, 170)
SCULPT_FRAME: RGB = (64, 68, 74)


def _sculpt_block(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    size: tuple[float, float, float],
    stone: RGB,
    rng: random.Random,
    z: float = 0.0,
    veined: bool = False,
    skids: bool = True,
) -> float:
    """A sawn block of stone `size` (along u, along v, high) centred on (u, v), resting on two
    timber skids if `skids`: its faces scored with the marks of the saw and the pitching tool,
    and grey veins wandering over it if it is marble; returns the height of its top."""
    lu, lv, h = size
    if skids:
        for du in (-0.3, 0.3):
            uu = u + du * lu
            _block(
                p,
                f,
                _straight(uu, v, z),
                (-0.12, 0.12),
                (-lv / 2 - 0.25, lv / 2 + 0.25),
                (0, 0.2),
                SCULPT_SKID,
                shade(SCULPT_SKID, 1.15),
            )
        z += 0.2
    ground = (u - lu / 2, u + lu / 2, v - lv / 2, v + lv / 2)
    lit, side = _hall(p, f, ground, z, z + h, stone, shade(stone, 1.04))
    for face, long in ((lit, lu), (side, lv)):
        for _ in range(int(long * 3)):
            s = rng.uniform(0.1, long - 0.1)
            zz = z + rng.uniform(0.15, h - 0.15)
            _rod(
                p,
                face,
                (s, zz),
                (s + rng.uniform(0.15, 0.4), zz + rng.uniform(-0.05, 0.05)),
                0.03,
                shade(stone, rng.choice((0.9, 1.04))),
            )
        if veined:
            s, zz = rng.uniform(0.1, long * 0.4), z + h * rng.uniform(0.6, 0.9)
            for _ in range(4):
                ns, nz = s + rng.uniform(0.25, 0.5), zz - rng.uniform(0.05, 0.3)
                if ns > long - 0.05 or nz < z + 0.05:
                    break
                _rod(p, face, (s, zz), (ns, nz), 0.035, SCULPT_VEIN)
                s, zz = ns, nz
    if veined:
        x0, y0 = f.at(u - lu * 0.3, v - lv * 0.1, z + h)
        _bar(p, (x0, y0), (x0 + lu * 0.4 * M, y0 + lv * 0.1 * M), 0.035 * M, SCULPT_VEIN)
    return z + h


def _sculpt_wall(p: Painter, f: Frame, ground: Ground, high: float, rng: random.Random) -> None:
    """A low yard wall of rough limestone with flat coping stones along its top."""
    lit, side = _hall(p, f, ground, 0, high, SCULPT_RUBBLE, None)
    u0, u1, v0, v1 = ground
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        z = 0.0
        while z < high - 0.12:
            tall = min(rng.uniform(0.22, 0.32), high - z)
            s = -rng.uniform(0, 0.3)
            while s < long:
                piece = rng.uniform(0.35, 0.7)
                a, b = max(s, 0) + 0.03, min(s + piece, long) - 0.03
                if b - a > 0.08:
                    _pane(
                        p,
                        face,
                        a,
                        b,
                        z + 0.03,
                        z + tall - 0.03,
                        SCULPT_RUBBLE,
                        k=rng.uniform(0.86, 1.08),
                    )
                s += piece
            z += tall
    cap = (u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06)
    _hall(p, f, cap, high, high + 0.14, shade(SCULPT_DRESSED, 0.96), SCULPT_DRESSED)


def _sculpt_pier(p: Painter, f: Frame, u: float, v: float) -> None:
    """A gate pier of dressed limestone 2 m high with a moulded cap and a ball finial."""
    _hall(p, f, (u - 0.38, u + 0.38, v - 0.38, v + 0.38), 0, 1.75, SCULPT_DRESSED, None)
    lit, side = Face(f, u - 0.38, v - 0.38, True), Face(f, u + 0.38, v - 0.38, False)
    for face in (lit, side):
        for z in (0.5, 1.0, 1.45):
            _rod(p, face, (0, z), (0.76, z), 0.03, shade(SCULPT_DRESSED, 0.82))
    _hall(
        p,
        f,
        (u - 0.48, u + 0.48, v - 0.48, v + 0.48),
        1.75,
        1.95,
        shade(SCULPT_DRESSED, 0.96),
        SCULPT_DRESSED,
    )
    x, y = f.at(u, v, 1.95)
    p.ellipse(x - 0.36 * M, y - 0.66 * M, x + 0.36 * M, y + 0.04 * M, SCULPT_DRESSED)
    p.blob(x - 0.24 * M, y - 0.56 * M, x - 0.02 * M, y - 0.36 * M, shade(SCULPT_DRESSED, 1.06))


def _sculpt_plinth(p: Painter, f: Frame, u: float, v: float) -> float:
    """A square pedestal of grey limestone for a statue on (u, v): a stepped base, a plain die
    with a sunk panel and a moulded cornice; returns the height of its top."""
    _hall(
        p,
        f,
        (u - 0.75, u + 0.75, v - 0.75, v + 0.75),
        0,
        0.28,
        shade(SCULPT_PLINTH, 0.94),
        SCULPT_PLINTH,
    )
    _hall(
        p,
        f,
        (u - 0.62, u + 0.62, v - 0.62, v + 0.62),
        0.28,
        0.42,
        SCULPT_PLINTH,
        shade(SCULPT_PLINTH, 1.05),
    )
    lit, side = _hall(p, f, (u - 0.5, u + 0.5, v - 0.5, v + 0.5), 0.42, 1.55, SCULPT_PLINTH, None)
    for face in (lit, side):
        _pane(p, face, 0.16, 0.84, 0.6, 1.38, SCULPT_PLINTH, k=0.9)
        _pane(p, face, 0.2, 0.8, 0.64, 1.34, SCULPT_PLINTH, k=0.97)
    _hall(
        p,
        f,
        (u - 0.6, u + 0.6, v - 0.6, v + 0.6),
        1.55,
        1.72,
        shade(SCULPT_PLINTH, 0.96),
        shade(SCULPT_PLINTH, 1.06),
    )
    return 1.72


def _sculpt_statue(p: Painter, x: float, y: float, size: float = 1.0) -> None:
    """A white marble statue of a draped woman standing on (x, y), 2.9 m to her raised hand times
    `size`: a long chiton falling in folds to her feet, a mantle over her shoulder, her left arm
    lowered to her robe and her right raised high holding up a laurel wreath, her hair in a knot;
    lit from the left."""
    m = M * size
    lit, dark, edge = SCULPT_MARBLE, shade(SCULPT_MARBLE, 0.8), shade(SCULPT_MARBLE, 0.58)
    fold = shade(SCULPT_MARBLE, 0.88)

    def at(dx: float, dz: float) -> Point:
        return x + dx * m, y - dz * m

    p.blob(*at(-0.46, 0.1), *at(0.5, -0.12), shade(SCULPT_MARBLE, 0.9))
    robe = [
        at(-0.42, 0.02),
        at(0.44, 0.02),
        at(0.36, 0.8),
        at(0.3, 1.5),
        at(-0.28, 1.5),
        at(-0.36, 0.8),
    ]
    p.polygon(robe, lit, edge)
    p.polygon(
        [at(0.14, 0.02), at(0.44, 0.02), at(0.36, 0.8), at(0.3, 1.5), at(0.1, 1.5), at(0.16, 0.8)],
        dark,
    )
    for top, foot in ((-0.16, -0.26), (-0.02, -0.08), (0.2, 0.28)):
        _bar(p, at(top, 1.42), at(foot, 0.08), 0.05 * m, fold)
    p.blob(*at(-0.26, 0.14), *at(-0.04, 0.0), shade(SCULPT_MARBLE, 0.95))
    mantle = [at(-0.3, 1.1), at(0.34, 1.32), at(0.3, 1.98), at(0.12, 1.98), at(-0.3, 1.4)]
    p.polygon(mantle, shade(SCULPT_MARBLE, 0.96), edge)
    p.polygon(
        [at(0.1, 1.24), at(0.34, 1.32), at(0.3, 1.98), at(0.12, 1.98)], shade(SCULPT_MARBLE, 0.76)
    )
    _bar(p, at(-0.28, 1.36), at(0.3, 1.66), 0.05 * m, fold)
    p.polygon([at(-0.27, 1.5), at(0.28, 1.5), at(0.31, 2.02), at(-0.29, 2.02)], lit, edge)
    p.polygon([at(0.1, 1.5), at(0.28, 1.5), at(0.31, 2.02), at(0.12, 2.02)], dark)
    _bar(p, at(-0.27, 1.54), at(0.28, 1.54), 0.07 * m, fold)
    _bar(p, at(-0.3, 1.98), at(-0.38, 1.36), 0.17 * m, lit)
    _bar(p, at(-0.38, 1.36), at(-0.3, 1.08), 0.15 * m, lit)
    p.blob(*at(-0.38, 1.12), *at(-0.22, 0.96), lit)
    _bar(p, at(0.29, 1.98), at(0.5, 2.36), 0.17 * m, dark)
    _bar(p, at(0.5, 2.36), at(0.44, 2.74), 0.15 * m, dark)
    p.blob(*at(0.37, 2.86), *at(0.52, 2.7), dark)
    wreath = [
        at(0.45 + 0.2 * math.cos(t), 2.98 + 0.13 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 14)
    ]
    for a, b in pairwise(wreath):
        _bar(p, a, b, 0.08 * m, shade(SCULPT_MARBLE, 0.9))
    _bar(p, at(-0.04, 2.0), at(-0.04, 2.14), 0.13 * m, lit)
    p.blob(*at(-0.18, 2.42), *at(0.1, 2.08), lit)
    p.blob(*at(0.0, 2.38), *at(0.1, 2.12), dark)
    p.blob(*at(-0.24, 2.4), *at(-0.08, 2.24), shade(SCULPT_MARBLE, 0.92))
    p.blob(*at(-0.14, 2.46), *at(0.06, 2.34), shade(SCULPT_MARBLE, 0.95))


def _sculpt_sacked(p: Painter, x: float, y: float, tall: float) -> None:
    """A figure being carved, wrapped in sacking to keep the dust off and tied round with rope,
    standing on (x, y) `tall` metres high, its rough stone foot showing under the hem."""
    m = M

    def at(dx: float, dz: float) -> Point:
        return x + dx * m, y - dz * m

    p.polygon(
        [at(-0.42, 0), at(0.44, 0), at(0.4, 0.34), at(-0.4, 0.34)],
        SCULPT_RUBBLE,
        shade(SCULPT_RUBBLE, 0.6),
    )
    p.polygon([at(0.16, 0), at(0.44, 0), at(0.4, 0.34), at(0.14, 0.34)], shade(SCULPT_RUBBLE, 0.8))
    h = tall
    body = [
        at(-0.42, 0.3),
        at(0.44, 0.3),
        at(0.4, h * 0.55),
        at(0.33, h * 0.8),
        at(0.18, h * 0.84),
        at(0.17, h * 0.96),
        at(0.02, h * 1.01),
        at(-0.14, h * 0.96),
        at(-0.15, h * 0.84),
        at(-0.31, h * 0.8),
        at(-0.38, h * 0.55),
    ]
    p.polygon(body, SCULPT_SACKING, shade(SCULPT_SACKING, 0.6))
    p.polygon(
        [
            at(0.14, 0.3),
            at(0.44, 0.3),
            at(0.4, h * 0.55),
            at(0.33, h * 0.8),
            at(0.18, h * 0.84),
            at(0.17, h * 0.96),
            at(0.06, h * 1.0),
            at(0.08, h * 0.8),
        ],
        shade(SCULPT_SACKING, 0.78),
    )
    for k in range(5):
        t = -0.36 + 0.18 * k
        _bar(p, at(t + 0.04, 0.32), at(t * 0.6, h * 0.75), 0.04 * m, shade(SCULPT_SACKING, 0.86))
    for dz in (h * 0.82, h * 0.45):
        _bar(p, at(-0.34, dz - 0.02), at(0.36, dz + 0.04), 0.06 * m, SCULPT_ROPE)
    hem = [at(-0.42 + 0.86 * k / 6, 0.3 - (0.06 if k % 2 else 0)) for k in range(7)]
    for a, b in pairwise(hem):
        _bar(p, a, b, 0.05 * m, shade(SCULPT_SACKING, 0.66))


def _sculpt_bust(p: Painter, x: float, y: float, stone: RGB, sacked: bool = False) -> None:
    """A bust in hand standing on (x, y): shoulders, a neck and a head roughed out in white
    stone, or a lump of the same under sacking tied at its neck."""
    m = M

    def at(dx: float, dz: float) -> Point:
        return x + dx * m, y - dz * m

    colour = SCULPT_SACKING if sacked else stone
    p.polygon([at(-0.2, 0), at(0.22, 0), at(0.2, 0.16), at(-0.18, 0.16)], SCULPT_PLINTH)
    p.polygon(
        [at(-0.34, 0.16), at(0.36, 0.16), at(0.3, 0.46), at(-0.3, 0.46)], colour, shade(colour, 0.6)
    )
    p.polygon([at(0.1, 0.16), at(0.36, 0.16), at(0.3, 0.46), at(0.1, 0.46)], shade(colour, 0.8))
    _bar(p, at(0.0, 0.44), at(0.0, 0.56), 0.16 * m, colour)
    p.blob(*at(-0.15, 0.9), *at(0.15, 0.52), colour)
    p.blob(*at(0.02, 0.86), *at(0.15, 0.56), shade(colour, 0.8))
    if sacked:
        _bar(p, at(-0.12, 0.54), at(0.12, 0.56), 0.05 * m, SCULPT_ROPE)
    else:
        p.blob(*at(-0.13, 0.86), *at(0.08, 0.72), shade(stone, 0.92))


def _sculpt_banker(p: Painter, f: Frame, u: float, v: float, long: float = 1.4) -> float:
    """A mason's banker on (u, v): a thick slab of stone `long` along u laid at a working height
    on two stone piers; returns the height of its top."""
    for du in (-long / 2 + 0.25, long / 2 - 0.25):
        _hall(p, f, (u + du - 0.18, u + du + 0.18, v - 0.3, v + 0.3), 0, 0.75, SCULPT_RUBBLE, None)
    _hall(
        p,
        f,
        (u - long / 2, u + long / 2, v - 0.42, v + 0.42),
        0.75,
        0.92,
        shade(SCULPT_PLINTH, 0.98),
        shade(SCULPT_PLINTH, 1.08),
    )
    return 0.92


def _sculpt_sheerlegs(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """Sheerlegs of two timber poles standing astride behind (u, v), lashed together 6.2 m up
    over it and guyed back to a stake, a block of veined marble hung under them on a chain and
    slings, and a hand crab bolted to one leg with its chain running up to the pulley."""
    feet = ((u - 2.25, v - 0.55), (u + 0.55, v + 2.25))
    apex = (u, v, 6.2)
    stake = (u - 3.6, v + 2.4)
    top = f.at(*apex)
    _bar(p, top, f.at(stake[0], stake[1], 0.35), 0.05 * M, SCULPT_ROPE)
    _bar(p, f.at(*stake), f.at(stake[0], stake[1], 0.45), 0.12 * M, SCULPT_SKID)
    for foot, tone in ((feet[1], 0.84), (feet[0], 1.0)):
        _bar(
            p,
            f.at(foot[0] - 0.3, foot[1] + 0.3),
            f.at(foot[0] + 0.3, foot[1] - 0.3),
            0.2 * M,
            SCULPT_SKID,
        )
        _bar(p, f.at(*foot), top, 0.26 * M, shade(SCULPT_TIMBER, tone))
        _bar(p, f.at(*foot), top, 0.08 * M, shade(SCULPT_TIMBER, tone * 1.14))
    for k in range(4):
        y = top[1] + (0.15 + 0.12 * k) * M
        _bar(p, (top[0] - 0.3 * M, y), (top[0] + 0.3 * M, y + 0.05 * M), 0.07 * M, SCULPT_ROPE)
    pulley = (top[0], top[1] + 0.75 * M)
    p.rect(
        pulley[0] - 0.16 * M, pulley[1] - 0.45 * M, pulley[0] + 0.16 * M, pulley[1], SCULPT_CHAIN
    )
    lx, ly = f.at(feet[0][0] + 0.45, feet[0][1] + 0.11, 1.3)
    _bar(p, (lx, ly), pulley, 0.05 * M, SCULPT_CHAIN)
    p.rect(lx - 0.28 * M, ly - 0.28 * M, lx + 0.28 * M, ly + 0.22 * M, (74, 78, 84))
    p.blob(lx - 0.2 * M, ly - 0.2 * M, lx + 0.2 * M, ly + 0.2 * M, (110, 114, 120))
    _bar(p, (lx, ly), (lx - 0.55 * M, ly + 0.3 * M), 0.08 * M, (74, 78, 84))
    hang = 1.1
    block_top = _sculpt_block(
        p, f, u, v, (1.4, 1.0, 0.95), SCULPT_MARBLE, rng, z=hang, veined=True, skids=False
    )
    x, y = f.at(u, v, block_top)
    hook = (x, y - 0.7 * M)
    links = 12
    for k in range(links):
        a = (pulley[0], pulley[1] + (hook[1] - pulley[1]) * k / links)
        b = (pulley[0], pulley[1] + (hook[1] - pulley[1]) * (k + 0.7) / links)
        _bar(p, a, b, 0.09 * M, SCULPT_CHAIN)
    for du, dv in ((-0.5, -0.36), (0.5, -0.36), (0.5, 0.36)):
        _bar(p, f.at(u + du, v + dv, block_top), hook, 0.05 * M, SCULPT_CHAIN)
    p.blob(
        hook[0] - 0.13 * M, hook[1] - 0.13 * M, hook[0] + 0.13 * M, hook[1] + 0.13 * M, SCULPT_CHAIN
    )
    for du in (-0.35, 0.35):
        _block(
            p,
            f,
            _straight(u + du, v, 0),
            (-0.12, 0.12),
            (-0.75, 0.75),
            (0, 0.2),
            SCULPT_SKID,
            shade(SCULPT_SKID, 1.15),
        )


def _sculpt_drums(p: Painter, f: Frame, u: float, v: float) -> None:
    """Drums of a fluted column in white limestone: one lying on its side along u at (u, v) and
    one standing on end behind it with a moulded base, their flutes cut."""
    _cylinder(
        p,
        f,
        (u + 1.6, v + 2.4, 0),
        (u + 1.6, v + 2.4, 0.9),
        0.5,
        SCULPT_DRESSED,
        cap=SCULPT_DRESSED,
        steps=18,
        gloss=0.1,
    )
    _cylinder(
        p,
        f,
        (u + 1.6, v + 2.4, 0.9),
        (u + 1.6, v + 2.4, 1.05),
        0.6,
        SCULPT_DRESSED,
        cap=shade(SCULPT_DRESSED, 1.04),
        steps=18,
    )
    for k in range(7):
        t = -0.7 + k * 0.33
        x, y = f.at(u + 1.6 + 0.48 * math.cos(t), v + 2.4 - 0.48 * math.sin(t), 0.06)
        _bar(p, (x, y), (x, y - 0.8 * M), 0.04 * M, shade(SCULPT_DRESSED, 0.84))
    _cylinder(
        p,
        f,
        (u - 0.8, v, 0.46),
        (u + 0.8, v, 0.46),
        0.46,
        SCULPT_DRESSED,
        cap=SCULPT_DRESSED,
        steps=18,
        gloss=0.1,
    )
    for k in range(6):
        t = math.pi * (0.15 + 0.14 * k)
        a = f.at(u - 0.78, v - 0.46 * math.cos(t), 0.46 + 0.46 * math.sin(t))
        b = f.at(u + 0.78, v - 0.46 * math.cos(t), 0.46 + 0.46 * math.sin(t))
        _bar(p, a, b, 0.04 * M, shade(SCULPT_DRESSED, 0.84))
    x, y = f.at(u + 0.8, v, 0.46)
    p.ellipse(x - 0.32 * M, y - 0.42 * M, x + 0.36 * M, y + 0.42 * M, shade(SCULPT_DRESSED, 0.86))
    for k in range(10):
        t = 2 * math.pi * k / 10
        p.point(x + 0.26 * M * math.cos(t), y + 0.34 * M * math.sin(t), shade(SCULPT_DRESSED, 0.7))


def _sculpt_workshop(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The sculptor's workshop of pale limestone ashlar under grey slates, quoined in whiter
    stone, a great north-light window of iron and glass rising from its wall up into the roof
    over the studio, and a double door of planks beside it."""
    u0, u1, v0, v1 = ground
    long, deep, high, rise = u1 - u0, v1 - v0, 4.6, 3.2
    _lux_shadow(p, f, ground, 2.0)
    lit, side = _hall(p, f, ground, 0, high, SCULPT_LIMESTONE, None)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.45, shade(SCULPT_LIMESTONE, 0.84))
        _lux_ashlar(p, Wall(face, width, high), 0.45, high, SCULPT_LIMESTONE, rng, 0.42)
        _ledge(p, face, 0, width, 0.48, 0.06, 0.08, SCULPT_DRESSED)
        z, k = 0.48, 0
        while z + 0.42 <= high:
            wide = 0.6 if k % 2 == 0 else 0.36
            _pane(p, face, 0, wide, z + 0.03, z + 0.39, SCULPT_DRESSED)
            _pane(p, face, width - wide, width, z + 0.03, z + 0.39, SCULPT_DRESSED)
            z, k = z + 0.42, k + 1
    _shadow(p, lit, 0, long, high - 0.5, high, 0.26)
    s0, s1 = 1.2, 5.6
    _pane(p, lit, s0 - 0.25, s1 + 0.25, 0.9, high, SCULPT_DRESSED)
    _ledge(p, lit, s0 - 0.3, s1 + 0.3, 1.0, 0.14, 0.14, SCULPT_DRESSED)
    _lux_glass_grid(
        p, lambda a, b: lit.at(a, b), (s0, s1), (1.0, high), SCULPT_GLASS, SCULPT_FRAME, 6, 4
    )
    door = 7.4
    _pane(p, lit, door - 0.8, door + 0.8, 0.0, 2.75, SCULPT_DRESSED)
    _pane(p, lit, door - 0.65, door + 0.65, 0.0, 2.6, shade(SCULPT_TIMBER, 0.85))
    for k in range(1, 8):
        s = door - 0.65 + 1.3 * k / 8
        _rod(p, lit, (s, 0.05), (s, 2.55), 0.03, shade(SCULPT_TIMBER, 0.62))
    _rod(p, lit, (door, 0.0), (door, 2.6), 0.06, shade(SCULPT_TIMBER, 0.5))
    for z in (0.6, 2.0):
        _rod(p, lit, (door - 0.6, z), (door + 0.6, z), 0.08, shade(SCULPT_TIMBER, 0.6))
    front, _ = _lux_gable_u(p, f, ground, high, rise, SCULPT_SLATE, SCULPT_LIMESTONE, rng)
    gable = Face(f, u1, v0, False)
    x, y = gable.at(deep / 2, high + rise * 0.45)
    p.ellipse(x - 0.6 * M, y - 0.6 * M, x + 0.6 * M, y + 0.6 * M, gable.tone(SCULPT_DRESSED))
    p.ellipse(x - 0.42 * M, y - 0.42 * M, x + 0.42 * M, y + 0.42 * M, shade(SCULPT_GLASS, 0.85))
    _bar(p, (x - 0.42 * M, y), (x + 0.42 * M, y), 0.05 * M, SCULPT_FRAME)
    _bar(p, (x, y - 0.42 * M), (x, y + 0.42 * M), 0.05 * M, SCULPT_FRAME)
    verge = 0.3
    reach = front.top[0][1]
    _lux_glass_grid(
        p,
        lambda a, b: f.spot(front.spot(a, b)),
        (s0 + verge, s1 + verge),
        (0.42, reach - 0.9),
        SCULPT_GLASS,
        SCULPT_FRAME,
        6,
        3,
    )


def _sculpt_shed(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """An open shed of warm timber against the workshop's end, its boarded back wall hung with
    templates and its pent roof of slates on posts, sheltering sawn slabs stacked on edge and
    more leaning against the back."""
    u0, u1, v0, v1 = ground
    back_high, front_high = 4.0, 3.2
    _hall(p, f, (u0, u1, v1 - 0.12, v1), 0, back_high, SCULPT_TIMBER, None)
    back = Face(f, u0, v1 - 0.12, True)
    s = 0.25
    while s < u1 - u0:
        _rod(p, back, (s, 0.05), (s, back_high - 0.05), 0.04, shade(SCULPT_TIMBER, 0.66))
        s += 0.3
    _shadow(p, back, 0, u1 - u0, 0, back_high, 0.42)
    for k, (s0, s1, top) in enumerate(((0.6, 1.3, 1.6), (1.5, 2.0, 1.3), (3.9, 4.8, 1.8))):
        colour = shade(SCULPT_LIMESTONE, 0.86 if k % 2 else 0.95)
        _pane(p, back, s0, s1, 0.05, top, colour)
        _pane(p, back, s0 + 0.05, s1, 0.05, top - 0.05, colour, k=1.05)
    for s0 in (2.6, 3.2):
        _pane(p, back, s0, s0 + 0.35, 2.4, 3.0, (210, 196, 160))
    for k in range(3):
        s0 = 1.0 + 0.16 * k
        _hall(
            p,
            f,
            (u0 + s0, u0 + s0 + 0.1, v1 - 1.4, v1 - 0.3),
            0,
            1.5 - 0.15 * k,
            shade(SCULPT_LIMESTONE, 0.9 + 0.05 * k),
            shade(SCULPT_LIMESTONE, 1.06),
        )
    um = (u0 + u1) / 2
    for _ in range(6):
        cx, cy = f.at(um + rng.uniform(-1.6, 1.6), (v0 + v1) / 2 + rng.uniform(-0.6, 0.8))
        p.blob(cx - 0.12 * M, cy - 0.06 * M, cx + 0.12 * M, cy + 0.06 * M, SCULPT_DUST)
    slope_k = (back_high - front_high) / (v1 - v0)
    for u in (u0 + 0.15, u1 - 0.15):
        _block(
            p,
            f,
            _straight(u, v0 + 0.15, 0),
            (-0.12, 0.12),
            (-0.12, 0.12),
            (0, front_high),
            SCULPT_TIMBER,
            shade(SCULPT_TIMBER, 1.1),
        )
    _block(
        p,
        f,
        _straight(u1 - 0.15, (v0 + v1) / 2, 0),
        (-0.12, 0.12),
        (-0.12, 0.12),
        (0, front_high + slope_k * (v1 - v0) / 2),
        SCULPT_TIMBER,
        shade(SCULPT_TIMBER, 1.1),
    )
    side = Face(f, u1, v0, False)
    _bar(
        p,
        side.at(0, front_high - 0.1),
        side.at(v1 - v0, back_high - 0.1),
        0.18 * M,
        shade(SCULPT_TIMBER, 0.75),
    )
    _rod(
        p,
        Face(f, u0, v0, True),
        (0, front_high - 0.1),
        (u1 - u0, front_high - 0.1),
        0.2,
        SCULPT_TIMBER,
    )
    eave = 0.35
    roof = Slope(
        (u0 - 0.1, v0 - eave, front_high - eave * slope_k),
        (1, 0),
        (0, 1),
        slope_k,
        u1 - u0 + 0.4,
        ((0, v1 - v0 + eave), (u1 - u0 + 0.4, v1 - v0 + eave)),
    )
    _roof_plane(p, f, roof, shade(SCULPT_SLATE, 1.08), "slate", rng)
    a = roof.spot
    _bar(p, f.spot(a(0, 0)), f.spot(a(u1 - u0 + 0.4, 0)), 0.16 * M, shade(SCULPT_SLATE, 0.7))
    _bar(
        p,
        f.spot(a(u1 - u0 + 0.4, 0)),
        f.spot(a(u1 - u0 + 0.4, v1 - v0 + eave)),
        0.12 * M,
        shade(SCULPT_SLATE, 0.6),
    )


def _sculpt_roughout(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A figure being freed from its block on a banker at (u, v): the rough block still scored
    by the point below, the torso and head of a figure rising white out of it above."""
    top = _sculpt_banker(p, f, u, v, 1.5)
    stone_top = _sculpt_block(
        p, f, u, v, (0.9, 0.7, 0.6), shade(SCULPT_MARBLE, 0.96), rng, z=top, skids=False
    )
    x, y = f.at(u, v, stone_top)
    m = M
    p.polygon(
        [
            (x - 0.3 * m, y + 0.1 * m),
            (x + 0.32 * m, y + 0.1 * m),
            (x + 0.27 * m, y - 0.85 * m),
            (x + 0.12 * m, y - 0.98 * m),
            (x - 0.14 * m, y - 0.98 * m),
            (x - 0.26 * m, y - 0.85 * m),
        ],
        SCULPT_MARBLE,
        shade(SCULPT_MARBLE, 0.6),
    )
    p.polygon(
        [
            (x + 0.08 * m, y + 0.1 * m),
            (x + 0.32 * m, y + 0.1 * m),
            (x + 0.27 * m, y - 0.85 * m),
            (x + 0.12 * m, y - 0.98 * m),
            (x + 0.06 * m, y - 0.98 * m),
        ],
        shade(SCULPT_MARBLE, 0.8),
    )
    _bar(p, (x - 0.06 * m, y - 0.95 * m), (x - 0.06 * m, y - 1.08 * m), 0.14 * m, SCULPT_MARBLE)
    p.blob(x - 0.2 * m, y - 1.42 * m, x + 0.12 * m, y - 1.02 * m, SCULPT_MARBLE)
    p.blob(x - 0.02 * m, y - 1.38 * m, x + 0.12 * m, y - 1.06 * m, shade(SCULPT_MARBLE, 0.8))
    _bar(p, (x - 0.24 * m, y - 0.8 * m), (x - 0.3 * m, y - 0.35 * m), 0.12 * m, SCULPT_MARBLE)
    for _ in range(5):
        gx = x + rng.uniform(-0.25, 0.25) * m
        gy = y + rng.uniform(-0.4, 0.05) * m
        _bar(p, (gx, gy), (gx + 0.08 * m, gy - 0.05 * m), 0.03 * m, shade(SCULPT_MARBLE, 0.8))
    mx, my = f.at(u + 0.55, v - 0.3, top)
    _bar(p, (mx, my), (mx + 0.05 * m, my - 0.25 * m), 0.06 * m, (110, 84, 60))
    p.blob(mx - 0.1 * m, my - 0.45 * m, mx + 0.16 * m, my - 0.22 * m, (130, 98, 68))


def _sculpt_chips(p: Painter, f: Frame, area: Ground, count: int, rng: random.Random) -> None:
    """White chips of stone knocked off by the chisels, scattered over `area`."""
    u0, u1, v0, v1 = area
    for _ in range(count):
        x, y = f.at(rng.uniform(u0, u1), rng.uniform(v0, v1))
        r = rng.uniform(0.06, 0.14) * M
        tone = rng.choice((SCULPT_MARBLE, SCULPT_DRESSED, shade(SCULPT_LIMESTONE, 1.04)))
        p.polygon([(x - r, y), (x + r * 0.3, y - r * 0.8), (x + r, y + r * 0.3)], tone)


def sculptor() -> Sprite:
    """A sculptor's and stonemason's yard 21 by 13 m walled in rough limestone: at its back the
    workshop of pale ashlar under grey slates, its great north-light window rising from the wall
    into the roof, and an open timber shed beside it where a figure is being freed from its
    block; in the yard blocks of white marble and cream limestone on timber skids, sheerlegs
    lifting a veined block on a chain, a bust on a banker and figures in hand under sacking, white
    chips and dust all round; and inside the gate a finished white statue of a woman holding up
    a laurel wreath on a grey plinth."""
    rng = random.Random(4127)
    p = Painter(34, 34, (17, 22))
    f = _lux_frame(10.5, 6.5)
    U, V = 21.0, 13.0
    lay_ground(
        p, f, [(0.3, 0.4), (U - 0.3, 0.4), (U - 0.3, V - 0.2), (0.3, V - 0.2)], "gravel", fray=0.3
    )
    lay_ground(p, f, [(11.8, -1.6), (15.6, -1.4), (15.8, 0.6), (11.6, 0.6)], "gravel", seed=1)
    _lux_dust(
        p,
        f,
        [(3.5, 3.4, 2.4), (9.6, 3.6, 2.0), (13.2, 4.8, 2.4), (13, 9.8, 2.2), (16.6, 2.8, 1.6)],
        SCULPT_DUST,
        0.6,
    )
    _sculpt_wall(p, f, (0.0, 0.45, 0.65, 7.2), 0.95, rng)
    _sculpt_workshop(p, f, (0.8, 10.2, 7.2, 12.8), rng)
    _sculpt_shed(p, f, (10.2, 16.0, 9.4, 12.8), rng)
    _sculpt_block(p, f, 2.6, 4.6, (2.2, 1.4, 1.25), SCULPT_MARBLE, rng, veined=True)
    _sculpt_block(p, f, 2.2, 2.4, (1.5, 1.1, 0.55), SCULPT_LIMESTONE, rng)
    _sculpt_block(
        p, f, 2.2, 2.4, (1.2, 0.9, 0.45), shade(SCULPT_LIMESTONE, 1.04), rng, z=0.75, skids=False
    )
    _sculpt_block(p, f, 4.9, 2.1, (1.7, 1.2, 1.0), SCULPT_LIMESTONE, rng)
    _sculpt_chips(p, f, (6.0, 12.0, 1.5, 6.5), 40, rng)
    _sculpt_sacked(p, *f.at(12.0, 7.6), 2.4)
    _sculpt_sheerlegs(p, f, 9.6, 3.6, rng)
    _sculpt_roughout(p, f, 14.6, 8.0, rng)
    _sculpt_block(p, f, 18.8, 11.0, (1.6, 1.2, 1.1), shade(SCULPT_LIMESTONE, 0.98), rng)
    top = _sculpt_banker(p, f, 12.6, 4.0, 1.4)
    _sculpt_bust(p, *f.at(12.4, 4.0, top), SCULPT_MARBLE)
    top = _sculpt_banker(p, f, 16.3, 5.6, 1.3)
    _sculpt_bust(p, *f.at(16.1, 5.6, top), SCULPT_MARBLE, sacked=True)
    _sculpt_drums(p, f, 17.4, 5.6)
    _sculpt_chips(p, f, (11.0, 17.0, 2.8, 4.5), 24, rng)
    top = _sculpt_plinth(p, f, 16.9, 2.0)
    _sculpt_statue(p, *f.at(16.9, 2.0, top), 1.25)
    _sculpt_wall(p, f, (0.0, 11.6, 0.2, 0.65), 0.95, rng)
    _sculpt_pier(p, f, 12.0, 0.42)
    _sculpt_pier(p, f, 15.4, 0.42)
    _sculpt_wall(p, f, (15.8, 21.0, 0.2, 0.65), 0.95, rng)
    _sculpt_wall(p, f, (20.55, 21.0, 0.65, 12.8), 0.95, rng)
    return p.sprite()


# The crystal glassworks.

CRYSTAL_STUCCO: RGB = (226, 234, 240)
CRYSTAL_WHITE: RGB = (248, 249, 250)
CRYSTAL_ICE: RGB = (176, 214, 236)
CRYSTAL_DEEP: RGB = (104, 150, 186)
CRYSTAL_ZINC: RGB = (164, 174, 186)
CRYSTAL_SILVER: RGB = (204, 212, 222)
CRYSTAL_PLINTH: RGB = (150, 156, 164)
CRYSTAL_SKY: RGB = (132, 166, 194)
CRYSTAL_ROOM: RGB = (226, 218, 196)
CRYSTAL_DUSK: RGB = (120, 104, 86)
CRYSTAL_FLAME: RGB = (255, 244, 206)
CRYSTAL_HOT: RGB = (236, 248, 255)
CRYSTAL_GLOW: RGB = (150, 206, 246)
CRYSTAL_PINE: RGB = (206, 170, 112)
CRYSTAL_STRAW: RGB = (226, 198, 118)
CRYSTAL_CUTTER: RGB = (60, 62, 74)
LUX_SPARK: RGB = (255, 255, 255)


def _crystal_arch(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    surround: RGB,
    glass: RGB,
    lower: RGB | None = None,
) -> tuple[float, float]:
    """A tall round-headed window `wide` across about `s` along a wall, from its sill `z0` to the
    crown of its head `z1`, in a moulded `surround` with a keystone: iron glazing bars, the sky in
    its upper panes and its lower panes lit `lower` from inside if given; returns its spring and
    radius."""
    r = wide / 2
    spring = z1 - r

    def arc(rr: float, lift: float = 0.0) -> list[Point]:
        return [
            face.at(s + rr * math.cos(a), spring + lift + rr * math.sin(a))
            for a in np.linspace(0, math.pi, 14)
        ]

    band = 0.22
    p.polygon(
        [face.at(s + r + band, z0), *arc(r + band), face.at(s - r - band, z0)], face.tone(surround)
    )
    p.polygon([face.at(s + r, z0), *arc(r), face.at(s - r, z0)], face.tone(glass))
    if lower is not None:
        _pane(p, face, s - r, s + r, z0, z0 + (z1 - z0) * 0.42, lower)
    p.polygon(
        [
            face.at(s - r, spring + r * 0.4),
            face.at(s - r + wide * 0.6, z1 - 0.06),
            face.at(s - r, z0 + (z1 - z0) * 0.48),
        ],
        face.tone(shade(glass, 1.4)),
    )
    bar = shade(surround, 0.62)
    _rod(p, face, (s, z0), (s, z1 - 0.03), 0.05, bar)
    z = z0 + 0.6
    while z < spring + r * 0.7:
        half = r if z <= spring else math.sqrt(max(0.0, r * r - (z - spring) ** 2))
        _rod(p, face, (s - half, z), (s + half, z), 0.04, bar)
        z += 0.6
    for t in (math.pi / 3, 2 * math.pi / 3):
        _rod(p, face, (s, spring), (s + r * math.cos(t), spring + r * math.sin(t)), 0.04, bar)
    _pane(p, face, s - 0.16, s + 0.16, z1 + band - 0.12, z1 + band + 0.22, surround, k=1.04)
    _ledge(p, face, s - r - band - 0.1, s + r + band + 0.1, z0, 0.16, 0.16, surround)
    return spring, r


def _crystal_cutters(p: Painter, face: Face, s: float, z: float, wide: float) -> None:
    """A cutter bent over his wheel at a bench inside a window, seen through its lower panes: the
    silver wheel turning edge on and a glass catching the light in his hands."""
    m = M
    _bar(
        p,
        face.at(s - wide * 0.45, z + 0.55),
        face.at(s + wide * 0.45, z + 0.55),
        0.1 * m,
        face.tone(CRYSTAL_DUSK, 1.2),
    )
    x, y = face.at(s + wide * 0.16, z + 0.88)
    p.ellipse(x - 0.26 * m, y - 0.26 * m, x + 0.26 * m, y + 0.26 * m, CRYSTAL_SILVER)
    p.blob(x - 0.08 * m, y - 0.08 * m, x + 0.08 * m, y + 0.08 * m, shade(CRYSTAL_SILVER, 0.7))
    hx, hy = face.at(s - wide * 0.22, z + 1.12)
    tone = face.tone(CRYSTAL_CUTTER, 1.5)
    p.blob(hx - 0.22 * m, hy - 0.04 * m, hx + 0.2 * m, hy + 0.5 * m, tone)
    p.blob(hx - 0.1 * m, hy - 0.3 * m, hx + 0.12 * m, hy - 0.04 * m, tone)
    _glint(p, x - 0.26 * m, y - 0.02 * m, 0.12 * m, LUX_SPARK)


def _crystal_chandelier(p: Painter, x: float, y: float, size: float) -> None:
    """A lit crystal chandelier hung from (x, y), `size` metres across: a chain, a cut-glass
    stem, two tiers of curving arms with candles and hanging drops, and glints of light."""
    m = M * size
    _bar(p, (x, y), (x, y + 0.35 * m), 0.04 * M, CRYSTAL_SILVER)
    p.blob(x - 0.12 * m, y + 0.3 * m, x + 0.12 * m, y + 0.55 * m, CRYSTAL_WHITE)
    _bar(p, (x, y + 0.5 * m), (x, y + 1.25 * m), 0.08 * m, CRYSTAL_ICE)
    for tier, (dy, half) in enumerate(((0.62, 0.32), (1.0, 0.5))):
        cy = y + dy * m
        ring = [
            (x + half * m * math.cos(t), cy + 0.26 * half * m * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 17)
        ]
        for a, b in pairwise(ring):
            _bar(p, a, b, 0.05 * m, CRYSTAL_ICE)
        for k in range(6 + 2 * tier):
            t = 2 * math.pi * (k + 0.5) / (6 + 2 * tier)
            px, py = x + half * m * math.cos(t), cy + 0.26 * half * m * math.sin(t)
            _bar(p, (px, py), (px, py + 0.18 * m), 0.035 * m, CRYSTAL_WHITE)
            _bar(p, (px, py - 0.05 * m), (px, py - 0.2 * m), 0.04 * m, CRYSTAL_WHITE)
            p.blob(px - 0.04 * m, py - 0.3 * m, px + 0.04 * m, py - 0.19 * m, CRYSTAL_FLAME)
    for k in range(5):
        t = k / 4
        px = x + (t - 0.5) * 0.5 * m
        py = y + (1.15 + 0.12 * (1 - abs(t - 0.5) * 2)) * m
        p.blob(px - 0.05 * m, py - 0.06 * m, px + 0.05 * m, py + 0.06 * m, CRYSTAL_WHITE)
    p.blob(x - 0.07 * m, y + 1.22 * m, x + 0.07 * m, y + 1.42 * m, CRYSTAL_WHITE)
    _glint(p, x - 0.3 * m, y + 0.95 * m, 0.16 * m, LUX_SPARK)
    _glint(p, x + 0.22 * m, y + 0.62 * m, 0.12 * m, LUX_SPARK)


def _crystal_facets(
    p: Painter,
    corner: Callable[[float, float], Point],
    a: tuple[float, float],
    b: tuple[float, float],
    cols: int,
    rng: random.Random,
) -> list[Point]:
    """Panes of cut glass through `corner(a, b)`, `cols` across, each cut into four facets lit
    and shaded as the light catches them, framed in silver; returns where they glint."""
    (a0, a1), (b0, b1) = a, b
    p.polygon([corner(a0, b0), corner(a1, b0), corner(a1, b1), corner(a0, b1)], CRYSTAL_SILVER)
    tones = (1.22, 1.0, 0.82, 1.1, 0.9, 1.3)
    glints = []
    for c in range(cols):
        c0, c1 = a0 + (a1 - a0) * c / cols + 0.05, a0 + (a1 - a0) * (c + 1) / cols - 0.05
        cm, bm = (c0 + c1) / 2, (b0 + b1) / 2 + 0.04 * (c % 2)
        quads = (
            [corner(c0, b0 + 0.05), corner(c1, b0 + 0.05), corner(cm, bm)],
            [corner(c1, b0 + 0.05), corner(c1, b1 - 0.05), corner(cm, bm)],
            [corner(c1, b1 - 0.05), corner(c0, b1 - 0.05), corner(cm, bm)],
            [corner(c0, b1 - 0.05), corner(c0, b0 + 0.05), corner(cm, bm)],
        )
        for k, tri in enumerate(quads):
            tone = tones[(c + k * 2 + rng.randint(0, 1)) % len(tones)]
            p.polygon(tri, shade(CRYSTAL_ICE, tone))
        if rng.random() < 0.3:
            glints.append(corner(cm, bm))
    return glints


def _crystal_lantern(
    p: Painter, f: Frame, ridge: tuple[float, float], v: float, z: float, rng: random.Random
) -> None:
    """A long glass lantern standing on the ridge from `ridge[0]` to `ridge[1]` along u over `v`,
    `z` up: its upright sides glazed in panes of cut crystal catching the light, under a low
    pitched roof of glass on silver ribs and a silver cresting, glinting."""
    u0, u1 = ridge
    half, tall, rise = 0.85, 1.4, 0.55
    _hall(
        p,
        f,
        (u0 - 0.1, u1 + 0.1, v - half - 0.1, v + half + 0.1),
        z - 0.6,
        z + 0.15,
        CRYSTAL_SILVER,
        None,
    )
    lit = Face(f, u0, v - half, True)
    side = Face(f, u1, v - half, False)
    glints = _crystal_facets(
        p,
        lambda a, b: lit.at(a, b),
        (0.0, u1 - u0),
        (z + 0.15, z + tall),
        round((u1 - u0) / 0.8),
        rng,
    )
    sglints = _crystal_facets(
        p, lambda a, b: side.at(a, b), (0.0, 2 * half), (z + 0.15, z + tall), 2, rng
    )
    p.glaze(
        [
            side.at(0, z + 0.15),
            side.at(2 * half, z + 0.15),
            side.at(2 * half, z + tall),
            side.at(0, z + tall),
        ],
        (20, 30, 50),
        0.18,
    )
    top = z + tall
    k = rise / half
    front = Slope(
        (u0 - 0.15, v - half - 0.15, top - 0.15 * k),
        (1, 0),
        (0, 1),
        k,
        u1 - u0 + 0.3,
        ((0, half + 0.15), (u1 - u0 + 0.3, half + 0.15)),
    )
    p.polygon(
        [side.at(0, top), side.at(2 * half, top), side.at(half, top + rise)],
        shade(CRYSTAL_ICE, 0.84),
    )
    corners = [
        front.spot(0, 0),
        front.spot(front.length, 0),
        front.spot(front.length, half + 0.15),
        front.spot(0, half + 0.15),
    ]
    p.polygon([f.spot(c) for c in corners], shade(CRYSTAL_ICE, 1.12), CRYSTAL_SILVER)
    ribs = round((u1 - u0) / 0.8)
    for r in range(ribs + 1):
        a = 0.15 + (u1 - u0) * r / ribs
        _bar(
            p,
            f.spot(front.spot(a, 0)),
            f.spot(front.spot(a, half + 0.15)),
            0.06 * M,
            CRYSTAL_SILVER,
        )
    p.polygon(
        [
            f.spot(front.spot(0.6, 0.1)),
            f.spot(front.spot(2.4, 0.1)),
            f.spot(front.spot(1.8, half)),
            f.spot(front.spot(0.4, half)),
        ],
        shade(CRYSTAL_ICE, 1.3),
    )
    ridge_a, ridge_b = (
        f.spot(front.spot(0, half + 0.15)),
        f.spot(front.spot(front.length, half + 0.15)),
    )
    _bar(p, ridge_a, ridge_b, 0.12 * M, CRYSTAL_SILVER)
    for uu in (u0, u1):
        x, y = f.at(uu, v, top + rise)
        _bar(p, (x, y), (x, y - 0.5 * M), 0.07 * M, CRYSTAL_SILVER)
        p.blob(x - 0.1 * M, y - 0.66 * M, x + 0.1 * M, y - 0.44 * M, CRYSTAL_WHITE)
    for x, y in glints[:4] + sglints[:1]:
        _glint(p, x, y, 0.32 * M, LUX_SPARK)


def _crystal_hall(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The cutting hall: a long block of ice-white stucco on a grey plinth, its lit wall in five
    bays between white pilasters, each with a tall arched window on the cutters at their wheels,
    a glazed door under a fanlight in its middle and a loading door at its end; its gable end a
    pediment over a great arched window where a crystal chandelier hangs lit; a roof of silver
    zinc with the glass lantern along its ridge."""
    u0, u1, v0, v1 = ground
    long, deep, high, rise = u1 - u0, v1 - v0, 6.6, 2.4
    _lux_shadow(p, f, ground, 2.4)
    lit, side = _hall(p, f, ground, 0, high, CRYSTAL_STUCCO, None)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.7, CRYSTAL_PLINTH)
        _ledge(p, face, -0.04, width + 0.04, 0.72, 0.1, 0.12, shade(CRYSTAL_PLINTH, 1.2))
        for z in (1.3, 1.85, 2.4):
            _rod(p, face, (0, z), (width, z), 0.03, shade(CRYSTAL_STUCCO, 0.92))
    bays = 5
    bay = long / bays
    for k in range(bays + 1):
        s = k * bay
        s0, s1 = max(0.0, s - 0.28), min(long, s + 0.28)
        _pane(p, lit, s0, s1, 0.72, high - 0.5, CRYSTAL_WHITE, o=0.08)
        end = s1
        p.polygon(
            [
                lit.at(end, 0.72),
                lit.at(end, 0.72, 0.08),
                lit.at(end, high - 0.5, 0.08),
                lit.at(end, high - 0.5),
            ],
            shade(CRYSTAL_WHITE, 0.74),
        )
    for k in range(bays):
        s = (k + 0.5) * bay
        if k == 2:
            _pane(p, lit, s - 0.95, s + 0.95, 0.0, 3.55, CRYSTAL_WHITE)
            _pane(p, lit, s - 0.75, s + 0.75, 0.0, 3.0, CRYSTAL_ROOM, k=0.85)
            for ds in (-0.4, 0.4):
                _pane(p, lit, s + ds - 0.28, s + ds + 0.28, 0.25, 2.8, CRYSTAL_SKY, k=1.1)
            _rod(p, lit, (s, 0.0), (s, 3.0), 0.08, CRYSTAL_WHITE)
            arc = [
                lit.at(s + 0.75 * math.cos(a), 3.0 + 0.55 * math.sin(a))
                for a in np.linspace(0, math.pi, 10)
            ]
            p.polygon(arc, lit.tone(CRYSTAL_SKY, 1.2))
            for a in (math.pi / 4, math.pi / 2, 3 * math.pi / 4):
                _rod(
                    p,
                    lit,
                    (s, 3.0),
                    (s + 0.75 * math.cos(a), 3.0 + 0.55 * math.sin(a)),
                    0.04,
                    CRYSTAL_WHITE,
                )
            _ledge(p, lit, s - 1.15, s + 1.15, 3.85, 0.3, 0.2, CRYSTAL_WHITE)
            x, y = lit.at(s, 5.0)
            p.ellipse(x - 0.62 * M, y - 0.62 * M, x + 0.62 * M, y + 0.62 * M, CRYSTAL_WHITE)
            p.ellipse(x - 0.44 * M, y - 0.44 * M, x + 0.44 * M, y + 0.44 * M, CRYSTAL_SKY)
            _glint(p, x - 0.15 * M, y - 0.1 * M, 0.25 * M, LUX_SPARK)
        elif k == bays - 1:
            _pane(p, lit, s - 1.0, s + 1.0, 0.0, 3.0, CRYSTAL_WHITE)
            _pane(p, lit, s - 0.82, s + 0.82, 0.0, 2.85, (150, 120, 86))
            for j in range(1, 8):
                ss = s - 0.82 + 1.64 * j / 8
                _rod(p, lit, (ss, 0.05), (ss, 2.8), 0.03, (112, 88, 62))
            _rod(p, lit, (s, 0.0), (s, 2.85), 0.06, (96, 74, 52))
            _crystal_arch(
                p,
                lit,
                s,
                3.7,
                high - 0.75,
                1.2,
                CRYSTAL_WHITE,
                CRYSTAL_SKY,
                shade(CRYSTAL_ROOM, 0.9),
            )
        else:
            _crystal_arch(
                p, lit, s, 1.3, high - 0.75, 1.35, CRYSTAL_WHITE, CRYSTAL_SKY, CRYSTAL_ROOM
            )
            _crystal_cutters(p, lit, s, 1.3, 1.35)
    _shadow(p, lit, 0, long, high - 0.55, high, 0.2)
    sm = deep / 2
    spring, r = _crystal_arch(p, side, sm, 1.3, high - 0.4, 2.7, CRYSTAL_WHITE, (92, 82, 78))
    x, y = side.at(sm, spring + r - 0.15)
    cx, cy = side.at(sm, spring - 0.4)
    p.soft([(cx - 1.0 * M, cy - 0.9 * M, cx + 1.0 * M, cy + 1.0 * M)], CRYSTAL_FLAME, 0.5, 0.35 * M)
    _crystal_chandelier(p, x, y, 1.9)
    for face, width in ((lit, long), (side, deep)):
        _ledge(p, face, -0.1, width + 0.1, high, 0.3, 0.42, CRYSTAL_WHITE)
        _ledge(p, face, -0.05, width + 0.05, high - 0.42, 0.18, 0.12, CRYSTAL_WHITE)
    half = deep / 2
    k = rise / half
    eave, verge = 0.45, 0.25
    ze = high - eave * k
    run = long + 2 * verge
    top = ((0.0, half + eave), (run, half + eave))
    front = Slope((u0 - verge, v0 - eave, ze), (1, 0), (0, 1), k, run, top)
    a = side.at
    p.polygon([a(0, high), a(deep, high), a(half, high + rise)], side.tone(CRYSTAL_STUCCO))
    x, y = a(half, high + rise * 0.4)
    p.ellipse(x - 0.42 * M, y - 0.42 * M, x + 0.42 * M, y + 0.42 * M, CRYSTAL_WHITE)
    p.ellipse(x - 0.28 * M, y - 0.28 * M, x + 0.28 * M, y + 0.28 * M, shade(CRYSTAL_SKY, 0.8))
    for s0, s1 in (
        ((-0.25, high + 0.05), (half, high + rise + 0.2)),
        ((half, high + rise + 0.2), (deep + 0.25, high + 0.05)),
    ):
        _bar(p, a(*s0, 0.1), a(*s1, 0.1), 0.36 * M, side.tone(CRYSTAL_WHITE))
    _roof_plane(p, f, front, CRYSTAL_ZINC, "seam", rng)
    _caps(p, f, front, CRYSTAL_ZINC)
    _bar(p, f.spot(front.spot(0, 0)), f.spot(front.spot(run, 0)), 0.2 * M, CRYSTAL_WHITE)
    _crystal_lantern(p, f, (u0 + 1.6, u1 - 1.8), v0 + half, high + rise - 0.25, rng)


def _crystal_furnace(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The furnace house: a little octagon of white stone under a pointed roof of silver zinc
    crowned with a louvred vent, its arched mouth glowing blue-white from the pot furnace inside
    and the glow spilling over the ground before it."""
    r, high, rise = 2.1, 3.4, 2.4
    sides = 8
    turns = [math.pi / 8 + 2 * math.pi * k / sides for k in range(sides)]
    ring = [(u + r * math.cos(t), v + r * math.sin(t)) for t in turns]
    _lux_dust(p, f, [(u + 2.6, v - 2.6, 1.6)], CRYSTAL_GLOW, 0.55)
    for k in range(sides):
        (ua, va), (ub, vb) = ring[k], ring[(k + 1) % sides]
        n = (vb - va, -(ub - ua), 0.0)
        if _dot(n, _towards()) <= 0:
            continue
        quad = [(ua, va, 0), (ub, vb, 0), (ub, vb, high), (ua, va, high)]
        _face(p, f, quad, CRYSTAL_STUCCO, 0.7)
        _face(p, f, [(ua, va, 0), (ub, vb, 0), (ub, vb, 0.6), (ua, va, 0.6)], CRYSTAL_PLINTH)
        _face(
            p,
            f,
            [(ua, va, high - 0.35), (ub, vb, high - 0.35), (ub, vb, high), (ua, va, high)],
            CRYSTAL_WHITE,
        )
        mid = ((ua + ub) / 2, (va + vb) / 2)
        if k == 6:
            cx, cy = mid
            w = 0.55
            dx, dv = (ub - ua) / 2.0, (vb - va) / 2.0
            norm = math.hypot(dx, dv)
            ex, ev = dx / norm * w, dv / norm * w
            arch = [(cx - ex, cy - ev, 0.0), (cx + ex, cy + ev, 0.0)]
            arch += [
                (cx + ex * math.cos(t), cy + ev * math.cos(t), 1.55 + w * math.sin(t))
                for t in np.linspace(0, math.pi, 9)
            ]
            p.polygon([f.at(*q) for q in arch], CRYSTAL_WHITE)
            inner = [(cx - ex * 0.75, cy - ev * 0.75, 0.0), (cx + ex * 0.75, cy + ev * 0.75, 0.0)]
            inner += [
                (
                    cx + ex * 0.75 * math.cos(t),
                    cy + ev * 0.75 * math.cos(t),
                    1.5 + w * 0.75 * math.sin(t),
                )
                for t in np.linspace(0, math.pi, 9)
            ]
            p.polygon([f.at(*q) for q in inner], CRYSTAL_GLOW)
            x, y = f.at(cx, cy, 0.95)
            p.blob(x - 0.42 * M, y - 0.85 * M, x + 0.42 * M, y + 0.9 * M, CRYSTAL_HOT)
            p.blob(x - 0.22 * M, y - 0.2 * M, x + 0.22 * M, y + 0.5 * M, LUX_SPARK)
            halo = [(cx - ex * 1.9, cy - ev * 1.9, 0.0), (cx + ex * 1.9, cy + ev * 1.9, 0.0)]
            halo += [
                (cx + ex * 1.9 * math.cos(t), cy + ev * 1.9 * math.cos(t), 1.55 + 1.1 * math.sin(t))
                for t in np.linspace(0, math.pi, 9)
            ]
            p.glaze([f.at(*q) for q in halo], CRYSTAL_GLOW, 0.3)
        else:
            x, y = f.at(*mid, 2.2)
            p.ellipse(x - 0.2 * M, y - 0.2 * M, x + 0.2 * M, y + 0.2 * M, CRYSTAL_WHITE)
            p.ellipse(x - 0.12 * M, y - 0.12 * M, x + 0.12 * M, y + 0.12 * M, CRYSTAL_GLOW)
    eave = r + 0.35
    apex = (u, v, high + rise)
    for k in range(sides):
        ta, tb = turns[k], turns[(k + 1) % sides]
        a = (u + eave * math.cos(ta), v + eave * math.sin(ta), high - 0.1)
        b = (u + eave * math.cos(tb), v + eave * math.sin(tb), high - 0.1)
        tri = [a, b, apex]
        n = _normal(tri)
        if n[2] < 0:
            n = (-n[0], -n[1], -n[2])
        if _dot(n, _towards()) <= 0:
            continue
        _face(p, f, tri, CRYSTAL_ZINC, 0.75)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, high - 0.1)
        _bar(p, f.at(*mid), f.at(*apex), 0.05 * M, shade(CRYSTAL_ZINC, 1.2))
    vent = 0.45
    _hall(
        p,
        f,
        (u - vent, u + vent, v - vent, v + vent),
        high + rise - 0.6,
        high + rise + 0.5,
        CRYSTAL_SILVER,
        None,
    )
    vl, vs = Face(f, u - vent, v - vent, True), Face(f, u + vent, v - vent, False)
    for face in (vl, vs):
        for z in (0.15, 0.4, 0.65, 0.9):
            zz = high + rise - 0.5 + z
            _rod(p, face, (0.1, zz), (2 * vent - 0.1, zz), 0.07, (60, 70, 84))
            _rod(p, face, (0.1, zz - 0.08), (2 * vent - 0.1, zz - 0.08), 0.05, CRYSTAL_GLOW)
    x, y = f.at(u, v, high + rise + 0.5)
    p.polygon(
        [
            (x - 0.9 * vent * M * 1.6, y),
            (x, y - 0.5 * M),
            (x + 0.9 * vent * M * 1.6, y),
            (x, y + 0.35 * M),
        ],
        shade(CRYSTAL_ZINC, 1.1),
    )
    _bar(p, (x, y - 0.4 * M), (x, y - 0.9 * M), 0.06 * M, CRYSTAL_SILVER)
    p.blob(x - 0.1 * M, y - 1.05 * M, x + 0.1 * M, y - 0.85 * M, CRYSTAL_WHITE)


def _crystal_crate(
    p: Painter, f: Frame, u: float, v: float, z: float, rng: random.Random, lid: bool = False
) -> float:
    """A crate of pine boards 1.1 by 0.8 m on (u, v) `z` up, packed with straw round glasses
    glinting in it, or nailed shut under its lid; returns the height of its top."""
    high = 0.62
    ground = (u - 0.55, u + 0.55, v - 0.4, v + 0.4)
    lit, side = _hall(
        p,
        f,
        ground,
        z,
        z + high,
        CRYSTAL_PINE,
        shade(CRYSTAL_STRAW, 0.95) if not lid else shade(CRYSTAL_PINE, 1.1),
    )
    for face, long in ((lit, 1.1), (side, 0.8)):
        for zz in (z + 0.2, z + 0.42):
            _rod(p, face, (0, zz), (long, zz), 0.03, shade(CRYSTAL_PINE, 0.7))
        _rod(
            p,
            face,
            (0.05, z + 0.05),
            (long - 0.05, z + high - 0.05),
            0.07,
            shade(CRYSTAL_PINE, 0.86),
        )
    top = z + high
    if lid:
        for k in range(1, 4):
            uu = u - 0.55 + 1.1 * k / 4
            _bar(
                p,
                f.at(uu, v - 0.4, top),
                f.at(uu, v + 0.4, top),
                0.03 * M,
                shade(CRYSTAL_PINE, 0.78),
            )
        return top
    for _ in range(14):
        x, y = f.at(u + rng.uniform(-0.5, 0.5), v + rng.uniform(-0.35, 0.35), top)
        dx = rng.uniform(-0.18, 0.18) * M
        _bar(
            p,
            (x, y),
            (x + dx, y - rng.uniform(0.05, 0.2) * M),
            0.04 * M,
            shade(CRYSTAL_STRAW, rng.choice((0.8, 1.0, 1.12))),
        )
    for du, dv in ((-0.25, 0.1), (0.15, -0.12), (0.32, 0.15)):
        x, y = f.at(u + du, v + dv, top)
        p.blob(x - 0.12 * M, y - 0.28 * M, x + 0.12 * M, y + 0.02 * M, CRYSTAL_ICE)
        p.blob(x - 0.07 * M, y - 0.24 * M, x - 0.01 * M, y - 0.06 * M, CRYSTAL_WHITE)
    x, y = f.at(u + 0.15, v - 0.12, top)
    _glint(p, x - 0.05 * M, y - 0.2 * M, 0.2 * M, LUX_SPARK)
    return top


def _crystal_topiary(p: Painter, f: Frame, u: float, v: float) -> None:
    """A yew clipped to a cone 1.9 m tall in a white planter box on feet."""
    _hall(p, f, (u - 0.42, u + 0.42, v - 0.42, v + 0.42), 0, 0.62, CRYSTAL_WHITE, SOIL)
    lit, side = Face(f, u - 0.42, v - 0.42, True), Face(f, u + 0.42, v - 0.42, False)
    for face in (lit, side):
        _pane(p, face, 0.1, 0.74, 0.12, 0.5, CRYSTAL_WHITE, k=0.9)
    x, y = f.at(u, v, 0.62)
    yew = (46, 86, 52)
    p.polygon(
        [(x - 0.5 * M, y), (x - 0.02 * M, y - 1.9 * M), (x + 0.5 * M, y), (x, y + 0.22 * M)],
        yew,
        shade(yew, 0.7),
    )
    p.polygon([(x + 0.06 * M, y - 1.7 * M), (x + 0.5 * M, y), (x, y + 0.22 * M)], shade(yew, 0.78))
    for k in range(5):
        hy = y - (0.3 + 0.3 * k) * M
        half = 0.5 * (1 - (0.3 + 0.3 * k) / 1.9) * M
        _bar(p, (x - half * 0.8, hy), (x - half * 0.1, hy - 0.08 * M), 0.06 * M, shade(yew, 1.3))


def _crystal_lawn(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """A lawn of the map's own grass cut out of the paving, edged with a low clipped hedge of
    box."""
    u0, u1, v0, v1 = ground
    _lux_bare(
        p,
        f,
        [(u0 + 0.1, v0 + 0.1), (u1 - 0.1, v0 + 0.1), (u1 - 0.1, v1 - 0.1), (u0 + 0.1, v1 - 0.1)],
    )
    _hedge(p, f, (u0, u1, v1 - 0.3, v1), 0.4, rng)
    _hedge(p, f, (u0, u0 + 0.3, v0, v1 - 0.3), 0.4, rng)
    _hedge(p, f, (u1 - 0.3, u1, v0, v1 - 0.3), 0.4, rng)
    _hedge(p, f, (u0, u1, v0, v0 + 0.3), 0.4, rng)


def _crystal_lamp(p: Painter, f: Frame, u: float, v: float) -> None:
    """A silver lamp standard 3.2 m tall with a lantern of glass on top."""
    x, y = f.at(u, v)
    p.blob(x - 0.22 * M, y - 0.11 * M, x + 0.22 * M, y + 0.11 * M, (70, 76, 86))
    _bar(p, (x, y), (x, y - 3.0 * M), 0.12 * M, (70, 76, 86))
    _bar(p, (x - 0.02 * M, y), (x - 0.02 * M, y - 3.0 * M), 0.04 * M, CRYSTAL_SILVER)
    p.polygon(
        [
            (x - 0.24 * M, y - 3.0 * M),
            (x + 0.24 * M, y - 3.0 * M),
            (x + 0.3 * M, y - 3.55 * M),
            (x - 0.3 * M, y - 3.55 * M),
        ],
        CRYSTAL_HOT,
        (70, 76, 86),
    )
    p.polygon(
        [(x - 0.36 * M, y - 3.55 * M), (x + 0.36 * M, y - 3.55 * M), (x, y - 3.85 * M)],
        (70, 76, 86),
    )


def crystal_glassworks() -> Sprite:
    """A crystal glassworks 23 by 14 m, an elegant cutting works rather than a glass cone: a hall
    14 m long in ice-white stucco on a grey plinth, its five bays between white pilasters lit by
    tall arched windows on the cutters bent over their silver wheels, a glazed door under a
    fanlight and a bull's-eye window in its middle, a pediment over its end where a crystal
    chandelier hangs lit in a great arched window; along its ridge a glass lantern of cut facets
    glinting in the sun; behind it a little octagonal furnace house of white stone under a
    pointed zinc roof, its mouth glowing blue-white; on the forecourt crates of pine packed with
    straw round new glasses, silver lamps and a paved walk to the door."""
    rng = random.Random(9151)
    p = Painter(40, 40, (20, 26))
    f = _lux_frame(11.5, 7.0)
    lay_ground(
        p,
        f,
        [(16.4, 1.8), (21.4, 1.6), (22.4, 7.0), (22.0, 13.0), (16.6, 13.2), (16.0, 6.4)],
        "gravel",
    )
    lay_ground(
        p,
        f,
        [
            (1.0, 1.5),
            (8.2, 1.5),
            (8.2, 0.0),
            (9.8, 0.0),
            (9.8, 1.5),
            (16.5, 1.5),
            (16.5, 6.2),
            (1.0, 6.2),
        ],
        "flagstones",
        kerb=True,
    )
    _crystal_furnace(p, f, 19.5, 10.5, rng)
    _crystal_hall(p, f, (2.0, 16.0, 6.0, 13.0), rng)
    _crystal_lawn(p, f, (1.4, 7.6, 1.0, 5.0), rng)
    _crystal_lawn(p, f, (10.4, 13.2, 1.0, 4.0), rng)
    for u, v in ((7.0, 5.5), (11.0, 5.5)):
        _crystal_topiary(p, f, u, v)
    for u, v in ((8.0, 0.6), (10.0, 0.6)):
        _crystal_lamp(p, f, u, v)
    top = _crystal_crate(p, f, 14.2, 4.6, 0.0, rng, lid=True)
    _crystal_crate(p, f, 14.2, 4.6, top, rng)
    _crystal_crate(p, f, 15.5, 4.8, 0.0, rng, lid=True)
    top = _crystal_crate(p, f, 14.6, 3.4, 0.0, rng, lid=True)
    _crystal_crate(p, f, 14.6, 3.4, top, rng, lid=True)
    _crystal_crate(p, f, 16.2, 3.2, 0.0, rng)
    _crystal_crate(p, f, 19.0, 4.5, 0.0, rng)
    return p.sprite()


# The perfumery.

PERFUME_CREAM: RGB = (240, 228, 206)
PERFUME_ROSE: RGB = (214, 150, 158)
PERFUME_LILAC: RGB = (170, 146, 198)
PERFUME_SLATE: RGB = (120, 108, 136)
PERFUME_STONE: RGB = (190, 168, 160)
PERFUME_WHITE: RGB = (246, 242, 234)
PERFUME_GOLD: RGB = (232, 186, 70)
PERFUME_TILE: RGB = (196, 120, 84)
PERFUME_COPPER: RGB = (216, 116, 50)
PERFUME_FLAGS: RGB = (220, 212, 196)
PERFUME_BRICK: RGB = (164, 86, 62)
PERFUME_GLASS: RGB = (214, 232, 242)
PERFUME_FRAME: RGB = (246, 244, 238)
PERFUME_LAVENDER: RGB = (150, 112, 194)
PERFUME_LAVENDER_LEAF: RGB = (112, 132, 104)
PERFUME_ROSE_LEAF: RGB = (58, 98, 50)
PERFUME_ROSES: tuple[RGB, ...] = ((232, 118, 150), (198, 44, 74), (244, 170, 186))
PERFUME_JASMINE_LEAF: RGB = (46, 86, 44)
PERFUME_JASMINE: RGB = (252, 250, 240)
PERFUME_OAK: RGB = (172, 120, 72)
PERFUME_AMPHORA: RGB = (200, 112, 72)
PERFUME_VIALS: tuple[RGB, ...] = ((214, 150, 60), (200, 120, 160), (150, 120, 200), (120, 180, 170))


def _perfume_hip(
    p: Painter,
    f: Frame,
    ground: Ground,
    high: float,
    rise: float,
    inset: float,
    roof: RGB,
    rng: random.Random,
    eave: float = 0.45,
) -> tuple[Slope, Slope]:
    """A hipped roof of slates over `ground` (u0, u1, v0, v1), its eaves `high` up: a ridge
    along u `rise` over them ending `inset` in from either end and steeper hips down to the ends;
    returns its front and right planes."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    k = rise / (deep / 2)
    end_pitch = rise / inset
    g = eave * k / end_pitch
    ze = high - eave * k
    run, reach, wide = long + 2 * g, deep / 2 + eave, deep + 2 * eave
    hips = ((0.0, 0.0), (inset + g, reach), (run - inset - g, reach), (run, 0.0))
    ends = ((0.0, 0.0), (wide / 2, inset + g), (wide, 0.0))
    front = Slope((u0 - g, v0 - eave, ze), (1, 0), (0, 1), k, run, hips)
    right = Slope((u1 + g, v0 - eave, ze), (0, 1), (-1, 0), end_pitch, wide, ends)
    _roof_plane(p, f, right, shade(roof, 0.76), "slate", rng)
    _caps(p, f, right, shade(roof, 0.76))
    _gutter(p, f, right, PERFUME_WHITE, 0.78)
    _roof_plane(p, f, front, roof, "slate", rng)
    _caps(p, f, front, roof)
    _gutter(p, f, front, PERFUME_WHITE, 1)
    return front, right


def _perfume_bottle(p: Painter, x: float, y: float, size: float) -> None:
    """A gilt perfume flacon standing on (x, y) as a finial, `size` metres to the tip of its
    stopper: a moulded foot, a round flattened body fluted down its sides, a collar at its neck
    and a tall teardrop stopper cut in facets, lit from the left and glinting."""
    m = M * size

    def at(dx: float, dz: float) -> Point:
        return x + dx * m, y - dz * m

    gold, dark, deep = PERFUME_GOLD, shade(PERFUME_GOLD, 0.74), shade(PERFUME_GOLD, 0.5)
    shine = (255, 242, 196)
    p.polygon([at(-0.22, 0), at(0.22, 0), at(0.18, 0.08), at(-0.18, 0.08)], dark, deep)
    p.polygon([at(-0.22, 0), at(0.0, 0), at(0.0, 0.08), at(-0.18, 0.08)], gold)
    p.ellipse(*at(-0.33, 0.56), *at(0.33, 0.06), dark)
    p.blob(*at(-0.33, 0.55), *at(0.12, 0.08), gold)
    for dx in (-0.2, -0.06, 0.08, 0.2):
        _bar(p, at(dx * 0.7, 0.52), at(dx, 0.1), 0.018 * m, shade(PERFUME_GOLD, 0.84))
    p.blob(*at(-0.25, 0.45), *at(-0.12, 0.26), shine)
    p.polygon([at(-0.07, 0.54), at(0.07, 0.54), at(0.06, 0.66), at(-0.06, 0.66)], gold, deep)
    p.polygon([at(-0.11, 0.66), at(0.11, 0.66), at(0.11, 0.71), at(-0.11, 0.71)], dark, deep)
    drop = [
        at(0.0, 0.71),
        at(0.15, 0.8),
        at(0.17, 0.9),
        at(0.1, 1.0),
        at(0.0, 1.06),
        at(-0.1, 1.0),
        at(-0.17, 0.9),
        at(-0.15, 0.8),
    ]
    p.polygon(drop, gold, deep)
    p.polygon([at(0.0, 0.71), at(0.15, 0.8), at(0.17, 0.9), at(0.1, 1.0), at(0.0, 1.06)], dark)
    p.polygon([at(-0.15, 0.8), at(-0.04, 0.86), at(-0.1, 0.98)], shine)
    _bar(p, at(0.0, 0.71), at(0.0, 1.06), 0.02 * m, deep)
    _glint(p, *at(-0.08, 0.9), 0.12 * m, LUX_SPARK)


def _perfume_still(p: Painter, f: Frame, u: float, v: float) -> None:
    """A copper alembic on (u, v): a brick furnace with its fire glowing, an onion-bellied pot
    of beaten copper 1.2 m high with a domed helmet, its swan neck sweeping down to a copper
    condenser drum standing beside it, all polished and glinting."""
    _hall(
        p, f, (u - 0.7, u + 0.7, v - 0.7, v + 0.7), 0, 0.5, PERFUME_BRICK, shade(PERFUME_BRICK, 0.8)
    )
    x, y = f.at(u - 0.15, v - 0.7, 0.0)
    p.blob(x - 0.24 * M, y - 0.4 * M, x + 0.24 * M, y - 0.06 * M, (255, 168, 64))
    _turned3(
        p,
        f,
        (u, v, 0.5),
        [(0, 0.55), (0.3, 0.72), (0.7, 0.7), (1.05, 0.45), (1.22, 0.24)],
        PERFUME_COPPER,
    )
    _turned3(
        p,
        f,
        (u, v, 1.72),
        [(0, 0.26), (0.14, 0.38), (0.36, 0.36), (0.52, 0.16), (0.6, 0.07)],
        shade(PERFUME_COPPER, 1.06),
    )
    for zz in (0.62, 1.32):
        ring = [
            f.at(u + 0.72 * math.cos(t), v + 0.72 * math.sin(t), zz)
            for t in np.linspace(-math.pi * 0.25, math.pi * 0.75, 9)
        ]
        for pa, pb in pairwise(ring):
            _bar(p, pa, pb, 0.05 * M, shade(PERFUME_COPPER, 0.7))
    cu, cv = u + 1.35, v - 0.75
    _turned3(
        p,
        f,
        (cu, cv, 0),
        [(0, 0.38), (1.15, 0.38), (1.22, 0.3)],
        PERFUME_COPPER,
        shade(PERFUME_COPPER, 0.62),
    )
    for zz in (0.25, 0.65, 1.0):
        ring = [
            f.at(cu + 0.39 * math.cos(t), cv + 0.39 * math.sin(t), zz)
            for t in np.linspace(-math.pi * 0.25, math.pi * 0.75, 7)
        ]
        for pa, pb in pairwise(ring):
            _bar(p, pa, pb, 0.05 * M, shade(PERFUME_COPPER, 0.6))
    path = [(u, v, 2.3), (u + 0.45, v - 0.15, 2.4), (u + 0.95, v - 0.42, 2.12), (cu, cv, 1.22)]
    for (a, b), wide in zip(pairwise(path), (0.17, 0.14, 0.11), strict=True):
        _bar(p, f.at(*a), f.at(*b), wide * M, shade(PERFUME_COPPER, 0.86))
        _bar(
            p,
            f.at(a[0], a[1], a[2] + 0.05),
            f.at(b[0], b[1], b[2] + 0.05),
            wide * 0.4 * M,
            shade(PERFUME_COPPER, 1.35),
        )
    x, y = f.at(cu + 0.3, cv - 0.25, 0.15)
    _bar(p, (x, y), (x + 0.4 * M, y + 0.12 * M), 0.06 * M, shade(PERFUME_COPPER, 0.8))
    x, y = f.at(u - 0.3, v - 0.55, 1.35)
    _glint(p, x, y, 0.3 * M, LUX_SPARK)
    x, y = f.at(cu - 0.2, cv - 0.3, 0.9)
    _glint(p, x, y, 0.2 * M, LUX_SPARK)


def _perfume_glasshouse(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The still room: a glasshouse of white-painted iron and glass on a low cream wall against
    the house, its floor of red tiles, shelves of little bottles of essences in amber, rose and
    violet on its back wall, a glazed door in its end, and two copper alembics with their
    condensers shining through the glass."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    sill, eave, rise = 0.6, 3.0, 1.6
    half = deep / 2
    k = rise / half
    _lux_shadow(p, f, ground, 1.6, 0.2)
    _lux_ground(p, f, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], PERFUME_FLAGS)
    for j in range(1, int(long / 0.6) + 1):
        _bar(
            p, f.at(u0 + 0.6 * j, v0), f.at(u0 + 0.6 * j, v1), 0.03 * M, shade(PERFUME_FLAGS, 0.84)
        )
    _hall(p, f, (u0, u1, v1 - 0.25, v1), 0, eave, PERFUME_CREAM, None)
    back = Face(f, u0, v1 - 0.25, True)
    _shadow(p, back, 0, long, 0, eave, 0.12)
    for z in (0.9, 1.5):
        _ledge(p, back, 0.3, long - 0.3, z, 0.25, 0.06, (150, 110, 74))
        for j in range(int((long - 0.6) / 0.22)):
            s = 0.4 + 0.22 * j
            colour = PERFUME_VIALS[(j + round(z * 10)) % len(PERFUME_VIALS)]
            x, y = back.at(s, z, 0.12)
            p.blob(x - 0.07 * M, y - 0.24 * M, x + 0.07 * M, y, colour)
    rear = Slope((u1, v1, eave), (-1, 0), (0, -1), k, long, ((0, half), (long, half)))
    p.polygon(
        [
            f.spot(rear.spot(0, 0)),
            f.spot(rear.spot(long, 0)),
            f.spot(rear.spot(long, half)),
            f.spot(rear.spot(0, half)),
        ],
        shade(PERFUME_GLASS, 0.82),
    )
    bays = round(long / 1.0)
    for j in range(bays + 1):
        aa = long * j / bays
        _bar(
            p,
            f.spot(rear.spot(aa, 0)),
            f.spot(rear.spot(aa, half)),
            0.04 * M,
            shade(PERFUME_FRAME, 0.9),
        )
    _perfume_still(p, f, u0 + 1.4, v0 + 2.1)
    _perfume_still(p, f, u0 + 3.6, v0 + 2.6)
    lit = Face(f, u0, v0, True)
    end = Face(f, u1, v0, False)
    _hall(p, f, (u0, u1, v0, v0 + 0.22), 0, sill, PERFUME_CREAM, shade(PERFUME_CREAM, 1.06))
    _hall(p, f, (u1 - 0.22, u1, v0, v1), 0, sill, PERFUME_CREAM, shade(PERFUME_CREAM, 1.06))
    p.glaze(
        [lit.at(0, sill), lit.at(long, sill), lit.at(long, eave), lit.at(0, eave)],
        PERFUME_GLASS,
        0.16,
    )
    p.glaze(
        [
            lit.at(0.5, sill + 0.2),
            lit.at(1.7, eave - 0.2),
            lit.at(2.3, eave - 0.2),
            lit.at(1.1, sill + 0.2),
        ],
        (255, 255, 255),
        0.24,
    )
    p.glaze(
        [
            end.at(0, sill),
            end.at(deep, sill),
            end.at(deep, eave),
            end.at(half, eave + rise),
            end.at(0, eave),
        ],
        shade(PERFUME_GLASS, 0.86),
        0.24,
    )
    p.glaze(
        [
            end.at(0.4, sill + 0.2),
            end.at(1.2, eave + 0.4),
            end.at(1.7, eave + 0.4),
            end.at(0.9, sill + 0.2),
        ],
        (255, 255, 255),
        0.2,
    )
    for j in range(bays + 1):
        s = long * j / bays
        _rod(p, lit, (s, sill), (s, eave), 0.06, PERFUME_FRAME)
    for z in (sill + 0.05, 2.1, eave - 0.05):
        _rod(p, lit, (0, z), (long, z), 0.06, PERFUME_FRAME)
    door = half
    _pane(p, end, door - 0.5, door + 0.5, 0.0, 2.2, shade(PERFUME_GLASS, 0.75))
    for j in range(round(deep / 1.0) + 1):
        s = deep * j / round(deep / 1.0)
        _rod(p, end, (s, sill), (s, _perfume_end_top(s, deep, eave, rise)), 0.06, PERFUME_FRAME)
    for z in (sill + 0.05, 2.1, eave - 0.05):
        _rod(p, end, (0, z), (deep, z), 0.06, PERFUME_FRAME)
    _rod(p, end, (door - 0.5, 0.0), (door - 0.5, 2.25), 0.09, PERFUME_FRAME)
    _rod(p, end, (door + 0.5, 0.0), (door + 0.5, 2.25), 0.09, PERFUME_FRAME)
    _rod(p, end, (door - 0.5, 2.25), (door + 0.5, 2.25), 0.09, PERFUME_FRAME)
    _rod(p, end, (door, 0.0), (door, 2.25), 0.05, PERFUME_FRAME)
    x, y = end.at(door + 0.15, 1.0)
    p.blob(x - 0.05 * M, y - 0.05 * M, x + 0.05 * M, y + 0.05 * M, PERFUME_GOLD)
    front = Slope(
        (u0, v0 - 0.15, eave - 0.15 * k),
        (1, 0),
        (0, 1),
        k,
        long + 0.15,
        ((0, half + 0.15), (long + 0.15, half + 0.15)),
    )
    corners = [
        front.spot(0, 0),
        front.spot(long + 0.15, 0),
        front.spot(long + 0.15, half + 0.15),
        front.spot(0, half + 0.15),
    ]
    p.glaze([f.spot(c) for c in corners], PERFUME_GLASS, 0.24)
    p.glaze(
        [
            f.spot(front.spot(0.8, 0.2)),
            f.spot(front.spot(2.2, 0.2)),
            f.spot(front.spot(1.6, half)),
            f.spot(front.spot(0.6, half)),
        ],
        (255, 255, 255),
        0.26,
    )
    for j in range(bays + 1):
        aa = long * j / bays
        _bar(
            p,
            f.spot(front.spot(aa, 0)),
            f.spot(front.spot(aa, half + 0.15)),
            0.05 * M,
            PERFUME_FRAME,
        )
    _bar(p, f.spot(front.spot(0, 0)), f.spot(front.spot(long + 0.15, 0)), 0.12 * M, PERFUME_FRAME)
    for s0, s1 in (
        ((-0.15, eave - 0.1), (half, eave + rise + 0.05)),
        ((half, eave + rise + 0.05), (deep + 0.15, eave - 0.1)),
    ):
        _bar(p, end.at(*s0), end.at(*s1), 0.12 * M, end.tone(PERFUME_FRAME))
    ridge = (f.spot(front.spot(0, half + 0.15)), f.spot(front.spot(long + 0.15, half + 0.15)))
    _bar(p, *ridge, 0.14 * M, PERFUME_FRAME)
    for t in np.linspace(0.08, 0.92, 7):
        x = ridge[0][0] + (ridge[1][0] - ridge[0][0]) * t
        y = ridge[0][1] + (ridge[1][1] - ridge[0][1]) * t
        p.blob(x - 0.08 * M, y - 0.3 * M, x + 0.08 * M, y - 0.12 * M, PERFUME_FRAME)
    x, y = ridge[1]
    _bar(p, (x, y), (x, y - 0.6 * M), 0.07 * M, PERFUME_FRAME)
    p.blob(x - 0.12 * M, y - 0.8 * M, x + 0.12 * M, y - 0.56 * M, PERFUME_GOLD)


def _perfume_end_top(s: float, deep: float, eave: float, rise: float) -> float:
    """How high a gable end `deep` across, its eaves `eave` up and its ridge `rise` over them,
    stands `s` along it."""
    half = deep / 2
    return eave + rise * (1 - abs(s - half) / half)


def _perfume_house(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The perfumer's house: two storeys of cream stucco on a rose stone plinth, rose quoins and
    a white string course and cornice, tall windows with lilac shutters and boxes of flowers,
    a glazed door under a fanlight, a balcony of wrought iron hung with flower boxes, and a
    hipped roof of lilac-grey slates with a gilt perfume bottle on its ridge."""
    u0, u1, v0, v1 = ground
    long, deep, high, rise = u1 - u0, v1 - v0, 6.4, 3.0
    _lux_shadow(p, f, ground, 2.2)
    lit, side = _hall(p, f, ground, 0, high, PERFUME_CREAM, None)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.55, PERFUME_STONE)
        _ledge(p, face, -0.03, width + 0.03, 0.58, 0.08, 0.08, shade(PERFUME_STONE, 1.12))
        z, j = 0.58, 0
        while z + 0.45 <= high - 0.3:
            wide = 0.55 if j % 2 == 0 else 0.34
            _pane(p, face, 0, wide, z + 0.03, z + 0.42, PERFUME_ROSE)
            _pane(p, face, width - wide, width, z + 0.03, z + 0.42, PERFUME_ROSE)
            z, j = z + 0.45, j + 1
        _ledge(p, face, -0.05, width + 0.05, 3.3, 0.12, 0.16, PERFUME_WHITE)
    flowers = (PERFUME_ROSES[0], PERFUME_LAVENDER, PERFUME_ROSES[1], PERFUME_LAVENDER)
    axes = (1.25, 2.95, 6.05, 7.75)
    for k, s in enumerate(axes):
        _casement(
            p,
            lit,
            s,
            0.95,
            2.7,
            0.9,
            PERFUME_CREAM,
            PERFUME_WHITE,
            glass=(70, 84, 104),
            bars="sash",
            shutters=PERFUME_LILAC,
            surround=PERFUME_WHITE,
            rng=rng,
        )
        _casement(
            p,
            lit,
            s,
            3.9,
            5.6,
            0.9,
            PERFUME_CREAM,
            PERFUME_WHITE,
            glass=(70, 84, 104),
            bars="sash",
            shutters=PERFUME_LILAC,
            surround=PERFUME_WHITE,
            flowers=flowers[k],
            rng=rng,
        )
    for s in (1.7, deep - 1.7):
        _casement(
            p,
            side,
            s,
            0.95,
            2.7,
            0.9,
            PERFUME_CREAM,
            PERFUME_WHITE,
            glass=(70, 84, 104),
            bars="sash",
            shutters=PERFUME_LILAC,
            surround=PERFUME_WHITE,
            rng=rng,
        )
        _casement(
            p,
            side,
            s,
            3.9,
            5.6,
            0.9,
            PERFUME_CREAM,
            PERFUME_WHITE,
            glass=(70, 84, 104),
            bars="sash",
            shutters=PERFUME_LILAC,
            surround=PERFUME_WHITE,
            flowers=PERFUME_ROSES[0],
            rng=rng,
        )
    mid = long / 2
    _pane(p, lit, mid - 0.85, mid + 0.85, 0.55, 3.05, PERFUME_ROSE)
    _door(
        p,
        lit,
        mid,
        1.15,
        0.6,
        2.05,
        PERFUME_CREAM,
        PERFUME_LILAC,
        PERFUME_WHITE,
        glazed=True,
        fanlight=True,
    )
    _casement(
        p,
        lit,
        mid,
        3.45,
        5.75,
        1.1,
        PERFUME_CREAM,
        PERFUME_WHITE,
        glass=(70, 84, 104),
        bars="cross",
        sill=None,
        surround=PERFUME_WHITE,
        curtain=PERFUME_ROSE,
        rng=rng,
    )
    _perfume_balcony(p, f, lit, mid - 1.25, mid + 1.25, 3.45, 0.75, rng)
    for face, width in ((lit, long), (side, deep)):
        _shadow(p, face, 0, width, high - 0.5, high, 0.22)
        _ledge(p, face, -0.1, width + 0.1, high, 0.22, 0.3, PERFUME_WHITE)
    _perfume_hip(p, f, ground, high, rise, 2.6, PERFUME_SLATE, rng)
    x, y = f.at((u0 + u1) / 2, (v0 + v1) / 2, high + rise)
    _perfume_bottle(p, x, y + 0.1 * M, 2.6)


PERFUME_TERRACOTTA: RGB = (176, 96, 64)
PERFUME_IRON: RGB = (72, 58, 86)


def _perfume_balcony(
    p: Painter,
    f: Frame,
    face: Face,
    s0: float,
    s1: float,
    z: float,
    out: float,
    rng: random.Random,
) -> None:
    """A balcony of white stone on two scrolled consoles jutting `out` from a wall from `s0` to
    `s1` along it, `z` up, with a slender railing of dark violet iron and boxes of roses and
    lavender hung on it, their flowers and trailing leaves spilling over."""
    a = face.at
    for x in (s0 + 0.25, s1 - 0.25):
        p.polygon(
            [
                a(x - 0.08, z - 0.16, out - 0.12),
                a(x + 0.08, z - 0.16, out - 0.12),
                a(x + 0.08, z - 0.7),
                a(x - 0.08, z - 0.7),
            ],
            face.tone(PERFUME_WHITE, 0.86),
        )
    _hall(
        p,
        f,
        face.jut(s0, s1, out),
        z - 0.18,
        z,
        face.tone(PERFUME_WHITE, 0.96),
        shade(PERFUME_WHITE, 1.02),
    )
    rail = z + 0.95
    o = out - 0.05
    s = s0 + 0.05
    while s < s1:
        _rod(p, face, (s, z), (s, rail), 0.035, PERFUME_IRON, o)
        s += 0.3
    for zz in (z + 0.1, rail):
        _rod(p, face, (s0, zz), (s1, zz), 0.05, PERFUME_IRON, o)
    end = Face(f, face.u + s1, face.v - out, False)
    for zz in (z + 0.1, rail):
        _rod(p, end, (0, zz), (out, zz), 0.05, PERFUME_IRON)
    _rod(p, end, (0.05, z), (0.05, rail), 0.035, PERFUME_IRON)
    for b0, b1, colour in (
        (s0 + 0.1, (s0 + s1) / 2 - 0.08, PERFUME_ROSES[0]),
        ((s0 + s1) / 2 + 0.08, s1 - 0.1, PERFUME_LAVENDER),
    ):
        _pane(p, face, b0, b1, rail - 0.32, rail - 0.02, PERFUME_TERRACOTTA, out + 0.08)
        for j in range(int((b1 - b0) / 0.18)):
            x, y = a(b0 + 0.09 + 0.18 * j, rail - 0.3, out + 0.12)
            _bar(
                p,
                (x, y),
                (x + rng.uniform(-0.05, 0.05) * M, y + rng.uniform(0.25, 0.55) * M),
                0.08 * M,
                shade(PERFUME_ROSE_LEAF, rng.choice((0.9, 1.2))),
            )
        spots = [a(b0 + (b1 - b0) * (j + 0.5) / 4, rail, out + 0.1) for j in range(4)]
        _perfume_blooms(p, spots, colour, rng)


def _perfume_blooms(p: Painter, spots: list[Point], flower: RGB, rng: random.Random) -> None:
    """Leaves and flowers heaped over each of `spots`, as in a window box."""
    for x, y in spots:
        p.blob(x - 0.22 * M, y - 0.2 * M, x + 0.22 * M, y + 0.1 * M, PERFUME_ROSE_LEAF)
    for x, y in spots:
        for _ in range(3):
            dx, dy = rng.uniform(-0.18, 0.18) * M, rng.uniform(-0.22, 0.02) * M
            r = 0.07 * M
            p.blob(x + dx - r, y + dy - r, x + dx + r, y + dy + r, flower)


def _perfume_lavender(
    p: Painter, f: Frame, u0: float, u1: float, v: float, rng: random.Random
) -> None:
    """A row of lavender bushes along u from `u0` to `u1` at `v`: grey-green mounds crowned with
    purple spikes of flower."""
    n = max(2, round((u1 - u0) / 0.55))
    for k in range(n):
        u = u0 + (u1 - u0) * (k + 0.5) / n
        x, y = f.at(u, v)
        p.blob(x - 0.42 * M, y - 0.55 * M, x + 0.42 * M, y + 0.12 * M, PERFUME_LAVENDER_LEAF)
        p.blob(x - 0.36 * M, y - 0.74 * M, x + 0.34 * M, y - 0.3 * M, PERFUME_LAVENDER)
        p.blob(x - 0.3 * M, y - 0.74 * M, x + 0.06 * M, y - 0.46 * M, shade(PERFUME_LAVENDER, 1.18))
        p.blob(x + 0.05 * M, y - 0.6 * M, x + 0.36 * M, y - 0.34 * M, shade(PERFUME_LAVENDER, 0.8))
        for _ in range(3):
            dx = rng.uniform(-0.3, 0.3) * M
            _bar(
                p,
                (x + dx, y - 0.62 * M),
                (x + dx * 1.15, y - 0.84 * M),
                0.07 * M,
                shade(PERFUME_LAVENDER, rng.choice((1.0, 1.2))),
            )


def _perfume_roses(
    p: Painter, f: Frame, u0: float, u1: float, v: float, rng: random.Random
) -> None:
    """A row of rose bushes along u at `v`, dark green and covered in pink, crimson and blush
    blooms."""
    n = max(2, round((u1 - u0) / 0.8))
    for k in range(n):
        u = u0 + (u1 - u0) * (k + 0.5) / n
        x, y = f.at(u, v)
        p.blob(x - 0.42 * M, y - 0.95 * M, x + 0.42 * M, y + 0.1 * M, PERFUME_ROSE_LEAF)
        p.blob(
            x - 0.36 * M, y - 0.92 * M, x + 0.08 * M, y - 0.45 * M, shade(PERFUME_ROSE_LEAF, 1.2)
        )
        colour = PERFUME_ROSES[(k + round(v)) % len(PERFUME_ROSES)]
        for _ in range(5):
            dx, dy = rng.uniform(-0.3, 0.3) * M, rng.uniform(-0.85, -0.2) * M
            r = 0.1 * M
            p.blob(x + dx - r, y + dy - r, x + dx + r, y + dy + r, colour)
            p.blob(
                x + dx - r * 0.5,
                y + dy - r * 0.8,
                x + dx + r * 0.2,
                y + dy - r * 0.1,
                shade(colour, 1.18),
            )


def _perfume_jasmine(
    p: Painter, f: Frame, u0: float, u1: float, v: float, rng: random.Random
) -> None:
    """Jasmine trained on a white trellis along u at `v`, a wall of dark leaves starred with
    white flowers, 1.25 m high."""
    a, b = f.at(u0, v), f.at(u1, v)
    high = 1.25 * M
    for k in range(int((u1 - u0) / 0.5) + 1):
        x, y = f.at(u0 + 0.5 * k, v)
        _bar(p, (x, y), (x, y - high), 0.06 * M, PERFUME_FRAME)
    p.polygon([a, b, (b[0], b[1] - high), (a[0], a[1] - high)], PERFUME_JASMINE_LEAF)
    for _ in range(int((u1 - u0) * 14)):
        t = rng.random()
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t - rng.uniform(0.05, 1.0) * high
        r = rng.uniform(0.08, 0.16) * M
        p.blob(
            x - r, y - r, x + r, y + r, shade(PERFUME_JASMINE_LEAF, rng.choice((0.8, 1.15, 1.3)))
        )
    for _ in range(int((u1 - u0) * 4)):
        t = rng.random()
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t - rng.uniform(0.08, 0.95) * high
        r = 0.045 * M
        p.blob(x - r, y - r, x + r, y + r, PERFUME_JASMINE)
    for k in range(int((u1 - u0) / 0.5) + 1):
        x, y = f.at(u0 + 0.5 * k, v)
        p.blob(x - 0.06 * M, y - high - 0.1 * M, x + 0.06 * M, y - high + 0.02 * M, PERFUME_FRAME)


def _perfume_wall(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """A garden wall of cream stucco 1.1 m high capped with rose-red tiles."""
    lit, side = _hall(p, f, ground, 0, 1.0, PERFUME_CREAM, None)
    u0, u1, v0, v1 = ground
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, long, 0, 0.2, PERFUME_STONE)
        for _ in range(int(long)):
            s = rng.uniform(0.2, long - 0.4)
            _pane(p, face, s, s + rng.uniform(0.15, 0.3), 0.3, 0.42, PERFUME_CREAM, k=0.94)
    _hall(
        p,
        f,
        (u0 - 0.08, u1 + 0.08, v0 - 0.08, v1 + 0.08),
        1.0,
        1.14,
        shade(PERFUME_TILE, 0.9),
        PERFUME_TILE,
    )
    long = u1 - u0
    if long > v1 - v0:
        for k in range(int(long / 0.3)):
            x, y = f.at(u0 + 0.15 + 0.3 * k, v0 - 0.08, 1.14)
            _bar(p, (x, y), (x, y - 0.02 * M), 0.03 * M, shade(PERFUME_TILE, 0.7))


def _perfume_casks(p: Painter, f: Frame, spots: list[tuple[float, float]]) -> None:
    """Oak casks of oils 1 m high standing on end, one at each (u, v): bellied staves bound
    with iron hoops and a bung in each head."""
    for u, v in sorted(spots, key=lambda s: s[0] - s[1]):
        _turned3(
            p,
            f,
            (u, v, 0),
            [(0, 0.34), (0.22, 0.4), (0.5, 0.43), (0.78, 0.4), (1.0, 0.34)],
            PERFUME_OAK,
            shade(PERFUME_OAK, 1.12),
        )
        for zz, r in ((0.1, 0.36), (0.3, 0.42), (0.7, 0.42), (0.9, 0.36)):
            ring = [
                f.at(u + r * math.cos(t), v + r * math.sin(t), zz)
                for t in np.linspace(-math.pi * 0.25, math.pi * 0.75, 9)
            ]
            for pa, pb in pairwise(ring):
                _bar(p, pa, pb, 0.06 * M, (70, 62, 58))
        x, y = f.at(u + 0.1, v, 1.0)
        p.blob(x - 0.06 * M, y - 0.04 * M, x + 0.06 * M, y + 0.04 * M, shade(PERFUME_OAK, 0.5))


def _perfume_pier(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A garden pier of cream stucco 1.6 m high capped with tiles and an urn of roses on it."""
    _hall(p, f, (u - 0.3, u + 0.3, v - 0.3, v + 0.3), 0, 1.5, PERFUME_CREAM, None)
    _hall(
        p,
        f,
        (u - 0.38, u + 0.38, v - 0.38, v + 0.38),
        1.5,
        1.64,
        shade(PERFUME_TILE, 0.9),
        PERFUME_TILE,
    )
    _turned3(
        p,
        f,
        (u, v, 1.64),
        [(0, 0.12), (0.1, 0.1), (0.2, 0.24), (0.42, 0.26)],
        PERFUME_TERRACOTTA,
        (70, 50, 40),
    )
    x, y = f.at(u, v, 2.06)
    _perfume_blooms(p, [(x - 0.1 * M, y), (x + 0.12 * M, y + 0.04 * M)], PERFUME_ROSES[0], rng)


def _perfume_cart(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A hand cart of boards on two spoked wheels at (u, v), its shafts down on the ground,
    loaded with baskets heaped with rose petals and bunches of lavender for the stills."""
    wheel = (98, 72, 50)
    x, y = f.at(u + 0.2, v - 0.75, 0.55)
    p.ellipse(x - 0.3 * M, y - 0.55 * M, x + 0.3 * M, y + 0.55 * M, wheel)
    p.ellipse(x - 0.2 * M, y - 0.42 * M, x + 0.2 * M, y + 0.42 * M, (120, 108, 84))
    _hall(p, f, (u - 0.9, u + 0.9, v - 0.65, v + 0.65), 0.5, 0.62, (176, 136, 90), (196, 156, 104))
    lit, side = _hall(
        p, f, (u - 0.9, u + 0.9, v - 0.65, v + 0.65), 0.62, 0.95, (170, 130, 86), None
    )
    for face, long in ((lit, 1.8), (side, 1.3)):
        _rod(p, face, (0, 0.78), (long, 0.78), 0.03, shade((170, 130, 86), 0.7))
    for du, dv, colour in (
        (-0.4, 0.2, PERFUME_ROSES[0]),
        (0.45, 0.25, PERFUME_LAVENDER),
        (0.0, -0.25, PERFUME_ROSES[2]),
    ):
        bx, by = f.at(u + du, v + dv, 0.95)
        p.ellipse(bx - 0.4 * M, by - 0.42 * M, bx + 0.4 * M, by + 0.05 * M, (196, 160, 98))
        p.blob(bx - 0.36 * M, by - 0.62 * M, bx + 0.36 * M, by - 0.24 * M, colour)
        for _ in range(5):
            dx, dy = rng.uniform(-0.28, 0.28) * M, rng.uniform(-0.58, -0.3) * M
            r = 0.06 * M
            p.blob(bx + dx - r, by + dy - r, bx + dx + r, by + dy + r, shade(colour, 1.2))
    x, y = f.at(u + 0.2, v - 0.7, 0.55)
    p.ellipse(x - 0.32 * M, y - 0.58 * M, x + 0.32 * M, y + 0.58 * M, wheel)
    p.ellipse(x - 0.22 * M, y - 0.44 * M, x + 0.22 * M, y + 0.44 * M, (176, 160, 130))
    for t in np.linspace(0, math.pi, 4, endpoint=False):
        _bar(
            p,
            (x - 0.22 * M * math.cos(t), y - 0.44 * M * math.sin(t)),
            (x + 0.22 * M * math.cos(t), y + 0.44 * M * math.sin(t)),
            0.05 * M,
            wheel,
        )
    p.blob(x - 0.07 * M, y - 0.07 * M, x + 0.07 * M, y + 0.07 * M, (60, 50, 44))
    for dv in (-0.45, 0.45):
        _bar(p, f.at(u - 0.9, v + dv, 0.6), f.at(u - 2.1, v + dv, 0.0), 0.08 * M, (140, 104, 66))


def _perfume_amphorae(p: Painter, f: Frame, spots: list[tuple[float, float, float]]) -> None:
    """Terracotta amphorae of oil standing on their feet, one at each (u, v, tall)."""
    for u, v, tall in sorted(spots, key=lambda s: s[0] - s[1]):
        t = tall
        _turned3(
            p,
            f,
            (u, v, 0),
            [
                (0, 0.08 * t),
                (0.12 * t, 0.2 * t),
                (0.42 * t, 0.3 * t),
                (0.72 * t, 0.22 * t),
                (0.84 * t, 0.09 * t),
                (1.0 * t, 0.1 * t),
            ],
            PERFUME_AMPHORA,
            shade(PERFUME_AMPHORA, 0.45),
        )
        x, y = f.at(u, v, 0.86 * t)
        for side in (-1, 1):
            _bar(
                p,
                (x + side * 0.08 * t * M, y),
                (x + side * 0.2 * t * M, y + 0.14 * t * M),
                0.05 * M,
                shade(PERFUME_AMPHORA, 0.8),
            )


def perfumery() -> Sprite:
    """A perfumery 21.5 by 13.6 m: the perfume maker's house of two storeys in cream stucco with
    rose quoins, lilac shutters and boxes of flowers at its windows, a wrought-iron balcony over
    its door and a hipped roof of lilac-grey slates crowned with a gilt perfume bottle; against
    it the still room, a glasshouse of white iron where two copper alembics shine through the
    glass before shelves of bottled essences; before them a little walled garden of lavender in
    rows, roses and jasmine on a trellis, a gravel walk to the door; and by the wall oak casks
    and terracotta amphorae of oils."""
    rng = random.Random(2203)
    p = Painter(40, 40, (20, 26))
    f = _lux_frame(10.75, 6.8)
    U = 21.5
    lay_ground(
        p,
        f,
        [(16.4, 0.8), (21.0, 0.4), (U + 0.2, 6.0), (U - 0.2, 11.8), (17.4, 12.6), (16.4, 7.0)],
        "gravel",
    )
    lay_ground(p, f, [(2.5, 6.0), (16.4, 6.0), (16.4, 7.6), (2.5, 7.6)], "gravel", fray=0.3)
    lay_ground(p, f, [(2.5, 0.6), (16.0, 0.6), (16.0, 6.2), (2.5, 6.2)], "earth", fray=0.2, seed=2)
    lay_ground(p, f, [(6.4, -1.4), (7.6, -1.4), (7.6, 6.8), (6.4, 6.8)], "gravel", fray=0.4)
    _perfume_house(p, f, (2.5, 11.5, 6.8, 13.2), rng)
    _perfume_glasshouse(p, f, (11.5, 17.3, 7.4, 12.6), rng)
    _perfume_wall(p, f, (2.1, 2.5, 0.6, 6.2), rng)
    _perfume_jasmine(p, f, 2.8, 6.2, 5.8, rng)
    _perfume_jasmine(p, f, 7.8, 15.6, 5.8, rng)
    for v in (4.7, 3.8):
        _perfume_roses(p, f, 2.9, 6.2, v, rng)
        _perfume_roses(p, f, 7.8, 15.6, v, rng)
    for v in (2.8, 2.0, 1.2):
        _perfume_lavender(p, f, 2.8, 6.25, v, rng)
        _perfume_lavender(p, f, 7.75, 15.7, v, rng)
    _perfume_wall(p, f, (16.0, 16.4, 0.6, 6.2), rng)
    _perfume_wall(p, f, (2.1, 6.1, 0.2, 0.6), rng)
    _perfume_wall(p, f, (7.9, 16.4, 0.2, 0.6), rng)
    for u in (2.3, 6.15, 7.85, 16.2):
        _perfume_pier(p, f, u, 0.4, rng)
    _perfume_cart(p, f, 19.8, 9.6, rng)
    _perfume_casks(p, f, [(19.0, 6.8), (20.0, 6.4), (19.5, 5.6)])
    _perfume_amphorae(
        p,
        f,
        [
            (18.0, 3.4, 1.3),
            (18.9, 4.0, 1.2),
            (19.8, 3.2, 1.35),
            (18.8, 2.3, 1.25),
            (20.2, 1.6, 1.1),
        ],
    )
    return p.sprite()
