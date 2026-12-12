"""The furniture maker, small, big and mega, built like models on a layout and measured in metres
by the house (parts.METRE).

The small one is a cabinet-maker's workshop of the 1850s: red brick below and walnut-stained
weatherboards above under red tiles, a long light of small panes along its bench floor and lights
in its roof, its wide doors open on the bench, a seasoning shed of planks stacked on stickers
beside it, and in its yard a dresser, a table and chairs set out and a wardrobe loaded on a cart.

The big one is a steam furniture works: three storeys of brick, an engine house with a slender
stack under a spark arrester, a Victorian shopfront along its foot lit on the pieces in its
windows, a timber yard, and a furniture van at its loading door.

The mega one is a great furniture factory: a long four-storey block with a stair tower carrying a
water tank, a tall round stack, a row of drying kilns with their timber trucks, a timber yard of
stacked planks, a stone showroom palazzo under a glass lantern and a van loading at its dock.

The tell at every level is the finished furniture at its true size: set out in the yard, on the
cart or the dock, and lit in the showroom windows."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _arched,
    _block,
    _cylinder,
    _face,
    _flat,
    _flat_on,
    _rod3,
    _straight,
    _turned3,
)
from railroads.ui.pixel.art.homes import (
    SHADED,
    Face,
    Frame,
    Slope,
    Wall,
    _band,
    _boarding,
    _brickwork,
    _caps,
    _casement,
    _downpipe,
    _gutter,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
    _strip,
    _verge_shadow,
)
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type Vec = tuple[float, float, float]
type Local = Callable[[float, float, float], Vec]

M = METRE

FUR_BRICK: RGB = (164, 80, 56)
FUR_DRESSING: RGB = (222, 204, 164)
FUR_SLATE: RGB = (70, 76, 90)
FUR_TILE: RGB = (150, 80, 58)
FUR_WEATHERBOARD: RGB = (104, 70, 46)
FUR_TRIM: RGB = (234, 226, 204)
FUR_DOOR: RGB = (54, 76, 58)
FUR_GLASS: RGB = (50, 60, 76)
FUR_GLOW: RGB = (246, 204, 132)
FUR_DARK: RGB = (34, 28, 26)
FUR_IRON: RGB = (40, 40, 44)
FUR_SHED_ROOF: RGB = (128, 122, 112)
FUR_POST: RGB = (110, 86, 62)
FUR_OAK: RGB = (198, 160, 106)
FUR_PINE: RGB = (226, 196, 144)
FUR_ASH: RGB = (214, 190, 150)
FUR_WALNUT: RGB = (98, 64, 42)
FUR_MAHOGANY: RGB = (138, 58, 38)
FUR_ROSEWOOD: RGB = (88, 42, 32)
FUR_LEATHER: RGB = (128, 40, 34)
FUR_TAN: RGB = (172, 108, 60)
FUR_BRASS: RGB = (226, 186, 88)
FUR_SAWDUST: RGB = (222, 196, 146)
FUR_APRON: RGB = (238, 232, 216)
FUR_SKIN: RGB = (230, 188, 156)
FUR_STICKER: RGB = (70, 56, 44)
FUR_SMOKE: RGB = (232, 230, 230)
FUR_CART: RGB = (66, 84, 62)
FUR_WHEEL: RGB = (156, 62, 42)
FUR_BAY: RGB = (124, 76, 46)
FUR_GREY: RGB = (156, 148, 140)


def _fur_canvas(cu: float, cv: float, width: float, height: float, below: float):
    """A canvas `width` by `height` units with the ground point (cu, cv) of the site at its anchor,
    `below` units above its bottom edge, and the frame laid out in metres round it."""
    p = Painter(width, height, (width / 2, height - below))
    return p, Frame(-(cu + cv) * M, -(cu - cv) * M / 2)


def _fur_shade(
    p: Painter, f: Frame, ground: list[tuple[float, float]], alpha: float = 0.28
) -> None:
    """A soft shadow on the ground over the polygon `ground` (u, v), melting at its rim."""
    k = p._k
    mask = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(mask).polygon(p._at([f.at(u, v) for u, v in ground]), fill=round(255 * alpha))
    overlay = Image.new("RGBA", p.image.size, (22, 20, 30, 0))
    overlay.putalpha(mask.filter(ImageFilter.GaussianBlur(0.5 * M * k)))
    p.image.alpha_composite(overlay)


def _fur_cast(p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float, h: float) -> None:
    """The shadow a block on (u0, u1, v0, v1) `h` high casts back and right over the ground."""
    d = h * 0.45
    _fur_shade(
        p, f, [(u0, v1), (u1, v0), (u1 + d, v0 + d * 0.2), (u1 + d, v1 + d), (u0 + d, v1 + d)]
    )


def _fur_on(
    p: Painter, f: Frame, at: Local, s: float, outline: list[tuple[float, float]], colour: RGB
) -> None:
    """A flat patch on the face of a piece standing `s` out in local metres, (a, h) points."""
    _flat(p, f, [at(a, s, h) for a, h in outline], colour)


def _fur_rect(
    p: Painter,
    f: Frame,
    at: Local,
    s: float,
    a0: float,
    a1: float,
    h0: float,
    h1: float,
    colour: RGB,
) -> None:
    _fur_on(p, f, at, s, [(a0, h0), (a1, h0), (a1, h1), (a0, h1)], colour)


# Finished pieces, at their true size, in local metres `at` (arms_and_rails._straight): `a` along
# the piece, `s` towards the viewer and `h` up. Their fronts face the viewer.


def _fur_wardrobe(p: Painter, f: Frame, at: Local, wood: RGB) -> None:
    """A wardrobe 1.3 m wide and 2.1 m tall on a plinth: two panelled doors with brass knobs, a
    moulded cornice and the gloss of its varnish."""
    _block(p, f, at, (0.0, 1.3), (0.0, 0.6), (0.0, 0.14), shade(wood, 0.8), None, 0.7)
    _block(p, f, at, (0.04, 1.26), (0.04, 0.56), (0.14, 1.98), wood, None, 0.72)
    _block(
        p,
        f,
        at,
        (-0.04, 1.34),
        (-0.04, 0.64),
        (1.98, 2.12),
        shade(wood, 1.08),
        shade(wood, 1.2),
        0.7,
    )
    s = 0.565
    for a0, a1 in ((0.12, 0.6), (0.7, 1.18)):
        _fur_rect(p, f, at, s, a0, a1, 0.3, 1.0, shade(wood, 0.86))
        _fur_rect(p, f, at, s, a0, a1, 1.12, 1.86, shade(wood, 0.86))
    _rod3(p, f, at(0.65, s, 0.16), at(0.65, s, 1.96), 0.03, shade(wood, 0.55))
    for a in (0.58, 0.72):
        _rod3(p, f, at(a, s, 1.05), at(a, s, 1.12), 0.06, FUR_BRASS)
    p.glaze(
        [f.at(*at(a, s, h)) for a, h in ((0.1, 1.9), (0.24, 1.9), (0.5, 0.3), (0.36, 0.3))],
        (255, 255, 255),
        0.16,
    )


def _fur_dresser(p: Painter, f: Frame, at: Local, wood: RGB) -> None:
    """A dresser 1.4 m wide and 2 m tall: a cupboard of drawers and doors under a rack of open
    shelves set with blue and white plates, a cornice over it."""
    _block(p, f, at, (0.0, 1.4), (0.0, 0.5), (0.0, 0.86), wood, None, 0.72)
    _block(
        p,
        f,
        at,
        (-0.03, 1.43),
        (-0.03, 0.53),
        (0.86, 0.92),
        shade(wood, 1.1),
        shade(wood, 1.24),
        0.7,
    )
    s = 0.505
    for a0, a1 in ((0.08, 0.66), (0.74, 1.32)):
        _fur_rect(p, f, at, s, a0, a1, 0.08, 0.56, shade(wood, 0.88))
        _fur_rect(p, f, at, s, a0, a1, 0.62, 0.8, shade(wood, 0.92))
        _rod3(
            p,
            f,
            at((a0 + a1) / 2 - 0.05, s, 0.71),
            at((a0 + a1) / 2 + 0.05, s, 0.71),
            0.04,
            FUR_BRASS,
        )
    _block(p, f, at, (0.04, 1.36), (0.0, 0.28), (0.92, 1.98), shade(wood, 0.62), None, 0.72)
    for a in (0.04, 1.3):
        _block(p, f, at, (a, a + 0.06), (0.0, 0.3), (0.92, 1.98), wood, None, 0.72)
    for h in (1.28, 1.64):
        _block(p, f, at, (0.04, 1.36), (0.0, 0.3), (h - 0.04, h), wood, shade(wood, 1.15), None)
    for h in (0.94, 1.3, 1.66):
        for n in range(4):
            x, y = f.at(*at(0.22 + n * 0.32, 0.22, h + 0.16))
            q = 0.13 * M
            p.ellipse(x - q, y - q, x + q, y + q, (236, 238, 240))
            p.blob(x - q * 0.5, y - q * 0.5, x + q * 0.5, y + q * 0.5, (64, 94, 160))
    _block(
        p,
        f,
        at,
        (-0.06, 1.46),
        (-0.04, 0.34),
        (1.98, 2.1),
        shade(wood, 1.08),
        shade(wood, 1.2),
        0.7,
    )


def _fur_chest(p: Painter, f: Frame, at: Local, wood: RGB) -> None:
    """A chest of drawers 1 m wide and 1 m high: four drawers with brass handles on bun feet."""
    for a in (0.08, 0.92):
        _rod3(p, f, at(a, 0.4, 0.0), at(a, 0.4, 0.1), 0.1, shade(wood, 0.7))
    _block(p, f, at, (0.0, 1.0), (0.0, 0.5), (0.1, 0.96), wood, None, 0.72)
    _block(
        p,
        f,
        at,
        (-0.03, 1.03),
        (-0.03, 0.53),
        (0.96, 1.02),
        shade(wood, 1.1),
        shade(wood, 1.22),
        0.7,
    )
    s = 0.505
    for k, (h0, h1) in enumerate(((0.16, 0.34), (0.38, 0.56), (0.6, 0.76), (0.8, 0.92))):
        _fur_rect(p, f, at, s, 0.06, 0.94, h0, h1, shade(wood, 0.9 if k % 2 else 0.95))
        for a in (0.28, 0.72):
            _rod3(
                p,
                f,
                at(a - 0.05, s, (h0 + h1) / 2),
                at(a + 0.05, s, (h0 + h1) / 2),
                0.04,
                FUR_BRASS,
            )


def _fur_chair(p: Painter, f: Frame, at: Local, wood: RGB, seat: RGB) -> None:
    """A dining chair 0.95 m tall facing the viewer: turned legs, a seat of buttoned leather and a
    back of two uprights and a carved rail."""
    for a, s in ((0.04, 0.04), (0.42, 0.04)):
        _rod3(p, f, at(a, s, 0.0), at(a, s, 0.95), 0.05, shade(wood, 0.85))
    _rod3(p, f, at(0.04, 0.05, 0.86), at(0.42, 0.05, 0.86), 0.09, wood)
    _rod3(p, f, at(0.04, 0.05, 0.66), at(0.42, 0.05, 0.66), 0.04, wood)
    _rod3(p, f, at(0.23, 0.05, 0.47), at(0.23, 0.05, 0.86), 0.06, shade(wood, 0.9))
    _block(p, f, at, (0.0, 0.46), (0.0, 0.44), (0.42, 0.48), seat, shade(seat, 1.18), None)
    for a, s in ((0.04, 0.4), (0.42, 0.4)):
        _rod3(p, f, at(a, s, 0.0), at(a, s, 0.44), 0.05, wood)


def _fur_table(p: Painter, f: Frame, at: Local, wood: RGB, long: float = 1.4) -> None:
    """A table `long` m long and 0.75 m high: four turned legs under a varnished top."""
    for a, s in ((0.06, 0.74), (long - 0.06, 0.74)):
        _rod3(p, f, at(a, s, 0.0), at(a, s, 0.7), 0.07, shade(wood, 0.75))
    _block(p, f, at, (0.0, long), (0.0, 0.8), (0.62, 0.7), shade(wood, 0.9), None, None)
    _block(
        p, f, at, (-0.05, long + 0.05), (-0.05, 0.85), (0.7, 0.76), wood, shade(wood, 1.18), 0.72
    )
    for a, s in ((0.06, 0.06), (long - 0.06, 0.06)):
        _rod3(p, f, at(a, s, 0.0), at(a, s, 0.7), 0.07, wood)
    p.glaze(
        [f.at(*at(a, s, 0.765)) for a, s in ((0.2, 0.15), (0.7, 0.15), (0.5, 0.6), (0.1, 0.6))],
        (255, 255, 255),
        0.18,
    )


def _fur_settee(p: Painter, f: Frame, at: Local, wood: RGB, cover: RGB) -> None:
    """A settee 1.8 m long buttoned in leather, its back and scrolled arms in polished wood."""
    _block(p, f, at, (0.0, 1.8), (0.0, 0.25), (0.2, 0.95), cover, None, 0.72)
    _block(p, f, at, (0.0, 1.8), (0.0, 0.75), (0.2, 0.46), cover, shade(cover, 1.15), 0.72)
    for a in (0.0, 1.62):
        _block(
            p,
            f,
            at,
            (a, a + 0.18),
            (0.0, 0.78),
            (0.2, 0.68),
            shade(cover, 0.92),
            shade(cover, 1.1),
            0.72,
        )
    _rod3(p, f, at(0.0, 0.12, 0.98), at(1.8, 0.12, 0.98), 0.08, wood)
    for a in (0.06, 1.74):
        _rod3(p, f, at(a, 0.72, 0.0), at(a, 0.72, 0.22), 0.07, wood)


def _fur_bentwood(p: Painter, f: Frame, u: float, v: float, z: float = 0.0) -> None:
    """A bentwood café chair 0.9 m tall: a round cane seat on four splayed legs and its back a hoop
    of steamed beech."""
    beech = (124, 70, 42)
    for du, dv in ((-0.18, 0.16), (0.18, 0.16)):
        _rod3(
            p,
            f,
            (u + du * 0.7, v + dv * 0.7, z + 0.44),
            (u + du, v + dv, z),
            0.04,
            shade(beech, 0.8),
        )
    hoop = [
        (u + 0.2 * math.cos(t) * 0.7, v + 0.2, z + 0.62 + 0.3 * math.sin(t))
        for t in np.linspace(0, math.pi, 9)
    ]
    for a, b in pairwise(hoop):
        _rod3(p, f, a, b, 0.04, beech)
    for du in (-0.14, 0.14):
        _rod3(p, f, (u + du, v + 0.18, z + 0.44), (u + du, v + 0.2, z + 0.62), 0.04, beech)
    rim = [
        (u + 0.22 * math.cos(t), v + 0.22 * math.sin(t), z + 0.44)
        for t in np.linspace(0, 2 * math.pi, 15)[:-1]
    ]
    _flat(p, f, rim, (210, 182, 120))
    for a, b in pairwise([*rim, rim[0]]):
        _rod3(p, f, a, b, 0.035, beech)
    for du, dv in ((-0.18, -0.16), (0.18, -0.16)):
        _rod3(p, f, (u + du * 0.7, v + dv * 0.7, z + 0.44), (u + du, v + dv, z), 0.04, beech)


def _fur_man(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    shirt: RGB = (230, 228, 220),
    apron: RGB | None = FUR_APRON,
    cap: RGB | None = (240, 238, 230),
    legs: RGB = (60, 58, 66),
    arms: str = "down",
) -> None:
    """A cabinet maker 1.75 m tall standing at (u, v): dark trousers, shirt sleeves under a dark
    waistcoat, a long apron, and on his head the square paper cap of his trade; his arms down,
    or raised to hold something on his head."""
    x, y = f.at(u, v)
    p.blob(x - 0.35 * M, y - 0.12 * M, x + 0.45 * M, y + 0.14 * M, (40, 36, 34), 90)
    for dx, k in ((-0.1, 0.85), (0.1, 0.7)):
        _bar(p, (x + dx * M, y), (x + dx * M, y - 0.85 * M), 0.17 * M, shade(legs, k))
    torso = [(-0.22, 0.82), (0.22, 0.82), (0.2, 1.46), (-0.2, 1.46)]
    p.polygon([(x + a * M, y - b * M) for a, b in torso], shirt)
    vest = [(-0.14, 0.86), (0.18, 0.86), (0.16, 1.42), (-0.12, 1.42)]
    p.polygon([(x + a * M, y - b * M) for a, b in vest], (58, 52, 56))
    if apron is not None:
        bib = [(-0.17, 0.4), (0.19, 0.4), (0.2, 1.08), (0.1, 1.38), (-0.08, 1.38), (-0.16, 1.08)]
        p.polygon([(x + a * M, y - b * M) for a, b in bib], apron)
        p.polygon(
            [
                (x + a * M, y - b * M)
                for a, b in ((0.05, 0.4), (0.19, 0.4), (0.2, 1.08), (0.06, 1.08))
            ],
            shade(apron, 0.84),
        )
    if arms == "up":
        for dx in (-0.24, 0.24):
            _bar(p, (x + dx * M, y - 1.4 * M), (x + dx * 1.1 * M, y - 1.95 * M), 0.12 * M, shirt)
    else:
        _bar(p, (x - 0.24 * M, y - 1.42 * M), (x - 0.27 * M, y - 0.88 * M), 0.12 * M, shirt)
        _bar(
            p,
            (x + 0.24 * M, y - 1.42 * M),
            (x + 0.27 * M, y - 0.88 * M),
            0.12 * M,
            shade(shirt, 0.8),
        )
    p.blob(x - 0.12 * M, y - 1.74 * M, x + 0.12 * M, y - 1.46 * M, FUR_SKIN)
    if cap is not None:
        p.polygon(
            [
                (x - 0.14 * M, y - 1.66 * M),
                (x + 0.14 * M, y - 1.66 * M),
                (x + 0.11 * M, y - 1.84 * M),
                (x - 0.11 * M, y - 1.84 * M),
            ],
            cap,
        )
        p.polygon(
            [
                (x + 0.02 * M, y - 1.66 * M),
                (x + 0.14 * M, y - 1.66 * M),
                (x + 0.11 * M, y - 1.84 * M),
                (x + 0.02 * M, y - 1.84 * M),
            ],
            shade(cap, 0.85),
        )
    else:
        p.blob(x - 0.12 * M, y - 1.78 * M, x + 0.12 * M, y - 1.62 * M, (70, 50, 38))


# Timber.


def _fur_planks(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    long: float,
    wide: float,
    layers: int,
    wood: RGB,
    rng: random.Random,
    bearers: bool = True,
    along_v: bool = False,
    z0: float = 0.0,
) -> float:
    """A stack of sawn planks seasoning on bearers from (u, v), `long` along u (or back along v if
    `along_v`) and `wide` across: each course laid on stickers so the air goes through, the dark
    gaps between them and the ends of the boards showing, each course its own shade. Returns the
    height of its top."""
    du, dv = (wide, long) if along_v else (long, wide)
    lit = Face(f, u, v, True)
    side = Face(f, u + du, v, False)
    ends, length = (lit, du) if along_v else (side, dv)
    flank, run = (side, dv) if along_v else (lit, du)
    z = z0
    if bearers:
        for t in (0.25, long / 2, long - 0.25):
            g = (
                (u + t - 0.12, u + t + 0.12, v, v + dv)
                if not along_v
                else (u, u + du, v + t - 0.12, v + t + 0.12)
            )
            _hall(p, f, g, z, z + 0.28, FUR_STICKER, shade(FUR_STICKER, 1.1))
        z += 0.28
    course, gap = 0.1, 0.06
    for k in range(layers):
        tone = shade(wood, rng.uniform(0.9, 1.06))
        _hall(p, f, (u, u + du, v, v + dv), z, z + course, tone, shade(tone, 1.1))
        boards = max(2, round(length / 0.28))
        for n in range(1, boards):
            s = length * n / boards
            _rod(p, ends, (s, z + 0.01), (s, z + course - 0.01), 0.025, shade(tone, 0.6))
        if rng.random() < 0.5 and run > 1.6:
            a = rng.uniform(0.2, run - 1.2)
            _pane(
                p,
                flank,
                a,
                a + rng.uniform(0.5, 1.0),
                z + 0.01,
                z + course - 0.01,
                shade(tone, 0.92),
            )
        z += course
        if k < layers - 1:
            _pane(p, flank, 0.0, run, z, z + gap, FUR_STICKER)
            _pane(p, ends, 0.0, length, z, z + gap, shade(FUR_STICKER, 0.9))
            for t in (0.25, long / 2, long - 0.25):
                _pane(p, flank, t - 0.05, t + 0.05, z, z + gap, shade(tone, 0.8))
            z += gap
    return z


def _fur_sawdust(p: Painter, f: Frame, u: float, v: float, r: float, seed: int) -> None:
    """A low drift of sawdust and shavings on the ground round (u, v)."""
    rng = random.Random(seed)
    x, y = f.at(u, v)
    blobs = []
    for _ in range(5):
        du, dv = rng.uniform(-r, r) * 0.6, rng.uniform(-r, r) * 0.6
        q = rng.uniform(0.4, 0.7) * r
        cx, cy = f.at(u + du, v + dv)
        blobs.append((cx - q * M * 1.2, cy - q * M * 0.6, cx + q * M * 1.2, cy + q * M * 0.6))
    p.soft(blobs, FUR_SAWDUST, 0.85, 0.12)
    for _ in range(6):
        cx, cy = x + rng.uniform(-r, r) * M, y + rng.uniform(-r, r) * M * 0.4
        p.blob(cx - 0.08 * M, cy - 0.05 * M, cx + 0.08 * M, cy + 0.05 * M, shade(FUR_SAWDUST, 1.08))


def _fur_sawhorse(p: Painter, f: Frame, u: float, v: float, wood: RGB) -> None:
    """A pair of trestles with a plank laid over them, half sawn through."""
    for a in (0.3, 1.9):
        for dv in (-0.25, 0.25):
            _rod3(p, f, (u + a, v, 0.6), (u + a, v + dv, 0.0), 0.06, FUR_POST)
        _rod3(p, f, (u + a, v - 0.05, 0.6), (u + a, v + 0.05, 0.6), 0.1, FUR_POST)
    _block(
        p,
        f,
        _straight(u - 0.2, v + 0.15),
        (0.0, 2.6),
        (0.0, 0.3),
        (0.6, 0.66),
        wood,
        shade(wood, 1.12),
        0.7,
    )


# Walls and roofs.


def _fur_gable(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    eave: float,
    rise: float,
    roof: RGB,
    wall: RGB,
    rng: random.Random,
    *,
    facing: Callable[[Wall], None] | None = None,
    gable: Callable[[Face], None] | None = None,
    cover: str = "slate",
    e: float = 0.4,
    g: float = 0.3,
    fascia: RGB = FUR_TRIM,
    g0: float | None = None,
) -> Slope:
    """A gable roof over a block on `ground` whose ridge runs along its lit wall, its gable on the
    shaded end faced by `facing` and dressed by `gable`, with overhanging eaves and verges, a fascia
    and gutter and bargeboards. Its far end overhangs `g0`, nothing where it stands against another
    building's wall. Returns its front plane."""
    u0, u1, v0, v1 = ground
    deep = v1 - v0
    k = rise / (deep / 2)
    ze = eave - e * k
    g0 = g if g0 is None else g0
    run = (u1 - u0) + g0 + g
    top = ((0.0, deep / 2 + e), (run, deep / 2 + e))
    back = Slope((u1 + g, v1 + e, ze), (-1, 0), (0, -1), k, run, top)
    front = Slope((u0 - g0, v0 - e, ze), (1, 0), (0, 1), k, run, top)
    _roof_plane(p, f, back, shade(roof, 0.62), cover, rng)
    end = Face(f, u1, v0, False)
    p.polygon(
        [end.at(0, eave - 0.05), end.at(deep, eave - 0.05), end.at(deep / 2, eave + rise)],
        end.tone(wall),
    )
    wall_of = Wall(end, deep, eave, eave + rise)
    if facing is not None:
        facing(wall_of)
    if gable is not None:
        gable(end)
    _verge_shadow(p, wall_of)
    _strip(p, f, back, 0, g, shade(roof, 0.62))
    _roof_plane(p, f, front, roof, cover, rng)
    _caps(p, f, front, roof)
    verge = [(u1 + g, v0 - e, ze), (u1 + g, (v0 + v1) / 2, eave + rise), (u1 + g, v1 + e, ze)]
    _band(p, f, verge, 0.22, shade(fascia, SHADED * 0.9))
    _gutter(p, f, front, fascia, 1)
    return front


def _fur_long_light(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, wall: RGB
) -> None:
    """The long light of a bench floor: a band of small-paned windows from `s0` to `s1` along a
    wall, mullions between the lights, the sky in the upper panes, a sill under it and a lintel
    over it."""
    _pane(p, face, s0 - 0.05, s1 + 0.05, z0 - 0.05, z1 + 0.05, shade(wall, 0.5))
    _pane(p, face, s0, s1, z0, z1, FUR_TRIM)
    _pane(p, face, s0 + 0.08, s1 - 0.08, z0 + 0.08, z1 - 0.08, FUR_GLASS)
    lights = max(2, round((s1 - s0) / 0.9))
    width = (s1 - s0) / lights
    for n in range(lights):
        a = s0 + n * width
        sky = [
            face.at(a + 0.1, z1 - 0.1),
            face.at(a + width * 0.6, z1 - 0.1),
            face.at(a + 0.1, z0 + (z1 - z0) * 0.35),
        ]
        p.polygon(sky, face.tone(shade(FUR_GLASS, 1.6)))
        if n:
            _rod(p, face, (a, z0), (a, z1), 0.1, FUR_TRIM)
        _rod(p, face, (a + width / 2, z0 + 0.05), (a + width / 2, z1 - 0.05), 0.035, FUR_TRIM)
        for t in (0.36, 0.68):
            _rod(
                p,
                face,
                (a + 0.05, z0 + (z1 - z0) * t),
                (a + width - 0.05, z0 + (z1 - z0) * t),
                0.035,
                FUR_TRIM,
            )
    _ledge(p, face, s0 - 0.1, s1 + 0.1, z0, 0.12, 0.1, FUR_DRESSING)
    _pane(p, face, s0 - 0.1, s1 + 0.1, z1 + 0.05, z1 + 0.25, shade(FUR_DRESSING, 0.94))


def _fur_open_doors(
    p: Painter,
    f: Frame,
    face: Face,
    s: float,
    wide: float,
    tall: float,
    leaf: RGB,
    inside: Callable[[], None],
) -> None:
    """A pair of wide boarded doors centred `s` along a wall, swung open against it: the gloom of
    the shop within, warm with the lamplight on the benches, and `inside` drawn in it."""
    s0, s1 = s - wide / 2, s + wide / 2
    _pane(p, face, s0 - 0.12, s1 + 0.12, 0, tall + 0.14, shade(FUR_DRESSING, 0.9))
    _pane(p, face, s0, s1, 0, tall, FUR_DARK)
    _pane(p, face, s0, s1, 0, tall * 0.75, (60, 44, 34))
    _pane(p, face, s0 + wide * 0.2, s1, 0, tall * 0.5, (86, 62, 42))
    inside()
    _pane(p, face, s0, s1, tall - 0.3, tall, shade(FUR_DARK, 1.4))
    for a, b in ((s0 - wide / 2 - 0.02, s0 - 0.04), (s1 + 0.04, s1 + wide / 2 + 0.02)):
        _pane(p, face, a, b, 0.02, tall - 0.02, leaf, 0.06)
        for n in range(1, 5):
            x = a + (b - a) * n / 5
            _rod(p, face, (x, 0.05), (x, tall - 0.05), 0.03, shade(leaf, 0.7), 0.07)
        _rod(p, face, (a + 0.08, 0.5), (b - 0.08, tall - 0.6), 0.08, shade(leaf, 0.85), 0.07)
        for z in (0.5, tall - 0.6):
            _rod(p, face, (a + 0.05, z), (b - 0.05, z), 0.1, shade(leaf, 0.88), 0.07)


def _fur_stovepipe(p: Painter, f: Frame, u: float, v: float, z: float, tall: float) -> None:
    """The iron flue of the glue stove standing out of a roof at (u, v, z): a pipe with a stay and
    a conical hat, a wisp of smoke over it."""
    _cylinder(p, f, (u, v, z - 0.5), (u, v, z + tall), 0.14, FUR_IRON, steps=10, gloss=0.2)
    _rod3(p, f, (u, v, z + tall * 0.6), (u - 1.2, v, z - 0.2), 0.03, FUR_IRON)
    _cylinder(p, f, (u, v, z + tall), (u, v, z + tall + 0.3), 0.36, FUR_IRON, r1=0.04, steps=10)
    x, y = f.at(u + 0.2, v, z + tall + 0.6)
    blobs = [
        (x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r) * M)
        for dx, dy, r in ((0.2, -0.2, 0.35), (0.8, -0.9, 0.5), (1.7, -1.6, 0.7))
    ]
    p.soft(blobs, FUR_SMOKE, 0.55, 0.2)


def _fur_rooflights(
    p: Painter, f: Frame, slope: Slope, spots: list[float], b0: float, b1: float, wide: float = 1.2
) -> None:
    """Glazed lights let into a plane of roof at each of `spots` along its eave, from `b0` to `b1`
    in from it: an iron frame, the sky in the glass and a glazing bar down it."""
    for a in spots:
        frame = [(a, b0), (a + wide, b0), (a + wide, b1), (a, b1)]
        p.polygon([f.spot(slope.spot(*c)) for c in frame], shade(FUR_IRON, 1.5))
        glass = [
            (a + 0.1, b0 + 0.1),
            (a + wide - 0.1, b0 + 0.1),
            (a + wide - 0.1, b1 - 0.1),
            (a + 0.1, b1 - 0.1),
        ]
        p.polygon([f.spot(slope.spot(*c)) for c in glass], (124, 152, 174))
        sky = [(a + 0.1, b1 - 0.1), (a + wide * 0.55, b1 - 0.1), (a + 0.1, b0 + (b1 - b0) * 0.45)]
        p.polygon([f.spot(slope.spot(*c)) for c in sky], (188, 210, 224))
        _bar(
            p,
            f.spot(slope.spot(a + wide / 2, b0 + 0.1)),
            f.spot(slope.spot(a + wide / 2, b1 - 0.1)),
            0.06 * M,
            FUR_IRON,
        )
        _bar(
            p,
            f.spot(slope.spot(a, b0 - 0.05)),
            f.spot(slope.spot(a + wide, b0 - 0.05)),
            0.1 * M,
            shade(FUR_IRON, 0.8),
        )


def _fur_hoist(p: Painter, f: Frame, end: Face, deep: float, z: float) -> None:
    """A taking-in door high in a gable and the timber hoist beam over it, a pulley and a rope
    hanging down from it."""
    s = deep / 2
    _pane(p, end, s - 0.6, s + 0.6, z, z + 1.8, FUR_DOOR)
    for n in range(1, 4):
        a = s - 0.6 + 1.2 * n / 4
        _rod(p, end, (a, z + 0.04), (a, z + 1.76), 0.025, shade(FUR_DOOR, 0.7))
    _pane(p, end, s - 0.7, s + 0.7, z + 1.8, z + 1.95, FUR_TRIM)
    _rod3(
        p, f, (end.u - 0.1, end.v + s, z + 2.3), (end.u + 1.3, end.v + s, z + 2.3), 0.18, FUR_POST
    )
    hx, hy = end.frame.at(end.u + 1.15, end.v + s, z + 2.15)
    p.ellipse(hx - 0.13 * M, hy - 0.13 * M, hx + 0.13 * M, hy + 0.13 * M, FUR_IRON)
    _rod3(
        p,
        f,
        (end.u + 1.15, end.v + s, z + 2.1),
        (end.u + 1.15, end.v + s, 0.9),
        0.04,
        (170, 150, 110),
    )
    _rod3(p, f, (end.u + 1.15, end.v + s, 0.95), (end.u + 1.15, end.v + s, 0.75), 0.07, FUR_IRON)


# The small furniture maker.

SMALL_SHOP = (0.0, 14.0, 6.0, 14.0)
SMALL_EAVE = 6.0
SMALL_FLOOR = 3.0
SMALL_SHED = (15.6, 25.6, 7.8, 13.2)


def _small_shop(p: Painter, f: Frame, rng: random.Random) -> None:
    """The workshop: red brick below, walnut-stained weatherboards above under slate, the bench
    floor lit by a long light, wide doors open on the shop and a hoist in its gable."""
    u0, u1, v0, v1 = SMALL_SHOP
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, SMALL_SHOP, 0, SMALL_EAVE, FUR_BRICK)
    for face, width in ((lit, long), (side, deep)):
        _brickwork(p, Wall(face, width, SMALL_FLOOR), 0.35, SMALL_FLOOR, FUR_BRICK, rng)
        _pane(p, face, 0, width, SMALL_FLOOR, SMALL_EAVE, FUR_WEATHERBOARD)
        _boarding(p, Wall(face, width, SMALL_EAVE), SMALL_FLOOR, SMALL_EAVE, FUR_WEATHERBOARD, rng)
        _pane(p, face, 0, width, 0, 0.35, shade(FUR_BRICK, 0.7))
        _ledge(p, face, 0, width, SMALL_FLOOR + 0.05, 0.14, 0.16, FUR_POST)
        for s in (0.0, width - 0.18):
            _pane(p, face, s, s + 0.18, SMALL_FLOOR, SMALL_EAVE, FUR_TRIM, k=0.92)

    def inside() -> None:
        at = _straight(3.6 - 1.4, v0 + 2.2)
        _block(p, f, at, (0.0, 2.6), (0.0, 0.8), (0.0, 0.85), (122, 92, 60), (180, 146, 100), 0.7)
        _fur_chest(p, f, _straight(3.4, v0 + 1.4), shade(FUR_MAHOGANY, 0.8))

    _fur_open_doors(p, f, lit, 3.6, 2.6, 2.7, FUR_DOOR, inside)
    for s in (7.6, 10.2):
        _casement(p, lit, s, 0.9, 2.4, 1.3, FUR_BRICK, FUR_TRIM, bars="sash", glass=FUR_GLASS)
    _fur_long_light(p, lit, 0.8, long - 0.8, SMALL_FLOOR + 0.6, SMALL_EAVE - 0.55, FUR_WEATHERBOARD)
    _casement(p, side, deep / 2, 0.9, 2.4, 1.3, FUR_BRICK, FUR_TRIM, bars="sash", glass=FUR_GLASS)
    _shadow(p, lit, 0, long, SMALL_EAVE - 0.5, SMALL_EAVE, 0.3)

    def gable(end: Face) -> None:
        _fur_hoist(p, f, end, deep, SMALL_FLOOR + 0.6)

    def facing(wall: Wall) -> None:
        _boarding(p, wall, SMALL_EAVE, SMALL_EAVE + 3.4, FUR_WEATHERBOARD, rng)

    front = _fur_gable(
        p,
        f,
        SMALL_SHOP,
        SMALL_EAVE,
        3.4,
        FUR_TILE,
        FUR_WEATHERBOARD,
        rng,
        facing=facing,
        gable=gable,
        cover="plain",
    )
    _fur_rooflights(p, f, front, [5.2, 7.6, 10.0], 1.4, 2.9)
    _downpipe(p, lit, long - 0.3, SMALL_EAVE, 0.45)
    _fur_stovepipe(p, f, 3.0, (v0 + v1) / 2 - 1.2, front.height(3.0, (v0 + v1) / 2 - 1.2), 1.6)


def _fur_shed(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    low: float,
    rng: random.Random,
    woods: tuple[RGB, ...],
) -> None:
    """A seasoning shed open on three sides: a pent roof of weathered boards on timber posts, high
    over its open front and falling to a boarded back, and under it planks of each of `woods`
    stacked to dry on stickers, the air going through them."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    boards = (166, 152, 130)
    _hall(p, f, (u0, u1, v1 - 0.2, v1), 0, low, boards, None)
    back = Face(f, u0, v1 - 0.2, True)
    _pane(p, back, 0, long, 0, low, shade(boards, 0.62))
    for n in range(1, round(long / 0.3)):
        _rod(p, back, (n * 0.3, 0.05), (n * 0.3, low - 0.05), 0.04, shade(boards, 0.5))
    bays = max(2, round(long / 3))
    for n in range(bays + 1):
        u = u0 + long * n / bays
        _rod3(p, f, (u, v1 - 0.3, 0), (u, v1 - 0.3, low), 0.2, shade(FUR_POST, 0.75))
    stacks = len(woods)
    for k, wood in enumerate(woods):
        a0 = u0 + 0.35 + k * (long - 0.7) / stacks
        a1 = u0 + 0.35 + (k + 1) * (long - 0.7) / stacks - 0.35
        layers = int((low - 0.6) / 0.16) - rng.randint(0, 2)
        _fur_planks(p, f, a0, v0 + 0.6, a1 - a0, deep - 1.1, layers, wood, rng)
    k = (high - low) / deep
    e, g = 0.5, 0.35
    for n in range(bays + 1):
        u = u0 + long * n / bays
        _rod3(p, f, (u, v0 + 0.15, 0), (u, v0 + 0.15, high), 0.22, FUR_POST)
        _rod3(p, f, (u, v0 + 0.15, 0), (u, v0 + 0.15, 0.3), 0.3, shade(FUR_GREY, 0.9))
    for n in range(bays):
        a = u0 + long * n / bays
        b = u0 + long * (n + 1) / bays
        _rod3(
            p, f, (a + 0.1, v0 + 0.15, high - 0.7), (a + 0.8, v0 + 0.15, high - 0.1), 0.1, FUR_POST
        )
        _rod3(
            p, f, (b - 0.1, v0 + 0.15, high - 0.7), (b - 0.8, v0 + 0.15, high - 0.1), 0.1, FUR_POST
        )
    _rod3(p, f, (u0, v0 + 0.15, high - 0.1), (u1, v0 + 0.15, high - 0.1), 0.24, FUR_POST)
    side = Face(f, u1, v0, False)
    _rod(p, side, (deep - 0.3, 0), (deep - 0.3, low), 0.2, FUR_POST)
    _rod3(p, f, (u1, v0 + 0.15, high - 0.1), (u1, v1 - 0.3, low - 0.1), 0.18, shade(FUR_POST, 0.85))
    run = long + 2 * g
    top = ((0.0, deep + 2 * e), (run, deep + 2 * e))
    roof = Slope((u0 - g, v1 + e, low - e * k), (1, 0), (0, -1), k, run, top)
    _roof_plane(p, f, roof, shade(boards, 0.86), "seam", rng)
    edge = [roof.spot(0, deep + 2 * e), roof.spot(run, deep + 2 * e)]
    _band(p, f, edge, 0.24, shade(boards, 0.95))
    side_edge = [roof.spot(run, 0), roof.spot(run, deep + 2 * e)]
    _band(p, f, side_edge, 0.2, shade(boards, 0.7))


def _fur_cart(p: Painter, f: Frame, u: float, v: float, load: Callable[[Local], None]) -> None:
    """A flat trade cart standing along u at (u, v) on two tall wheels, its shafts on a bay horse
    facing on, and `load` drawn on its bed."""
    at = _straight(u, v)
    _lux_wheel(p, f, at, 1.5, 0.85, 0.62, FUR_WHEEL)
    _block(p, f, at, (0.0, 3.0), (-0.75, 0.75), (0.9, 1.05), FUR_CART, shade(FUR_CART, 1.25), 0.7)
    for s in (-0.75, 0.75):
        _rod3(p, f, at(0.0, s, 1.2), at(3.0, s, 1.2), 0.07, FUR_CART)
        for a in (0.1, 1.0, 2.0, 2.9):
            _rod3(p, f, at(a, s, 1.05), at(a, s, 1.2), 0.06, FUR_CART)
    load(at)
    for s in (-0.5, 0.5):
        _rod3(p, f, at(3.0, s, 1.0), at(5.0, s * 0.8, 1.15), 0.08, shade(FUR_CART, 0.9))
    _lux_horse(p, f, _straight(u + 5.0, v), FUR_BAY, (44, 34, 30))
    _lux_wheel(p, f, at, 1.5, -0.85, 0.62, FUR_WHEEL)


def furniture_maker() -> Sprite:
    """A cabinet-maker's workshop of the 1850s: red brick below and walnut-stained weatherboards
    above under a tiled roof with lights in it, the long light of its bench floor along it, its
    wide doors open on a bench and a chest being made, a hoist in its gable and the glue stove's
    flue smoking; a seasoning shed beside it of oak, walnut and pine stacked on stickers and a
    stack of pine in the open; and in its yard of trodden earth a dresser set with plates, a table
    and chairs and a chest set out to go, a wardrobe roped on a cart, a cabinet maker in his apron
    and paper cap carrying a chair to it and another sawing a plank on trestles."""
    rng = random.Random(1851)
    p, f = _fur_canvas(13.0, 6.5, 62, 48, 12)
    yard = [
        (-0.6, 5.7),
        (0.6, 2.4),
        (3.0, 0.0),
        (8.0, -0.8),
        (15.5, -0.4),
        (21.5, 1.6),
        (26.4, 4.6),
        (26.2, 7.4),
        (15.6, 7.4),
        (14.4, 5.7),
    ]
    grounds.lay_ground(p, f, yard, "earth", seed=3)
    _fur_shade(p, f, [(14.0, 6.0), (16.5, 6.6), (18.0, 9.0), (18.0, 16.0), (4.0, 16.0)], 0.3)
    _fur_shade(p, f, [(25.6, 7.8), (27.6, 8.6), (27.6, 14.2), (25.6, 13.2)], 0.25)
    _small_shop(p, f, rng)
    _fur_shed(p, f, SMALL_SHED, 4.6, 3.6, rng, (FUR_OAK, FUR_WALNUT, FUR_PINE))
    _fur_shade(p, f, [(19.0, 7.0), (25.0, 7.0), (26.2, 7.6), (26.2, 5.6), (20.2, 5.0)], 0.3)
    top = _fur_planks(p, f, 19.0, 5.0, 6.0, 1.8, 11, FUR_PINE, random.Random(7))
    for u in (19.6, 22.0, 24.4):
        _block(
            p, f, _straight(u, 6.2, top), (0.0, 0.3), (0.0, 0.25), (0.0, 0.2), FUR_GREY, None, 0.7
        )
    _fur_sawdust(p, f, 16.6, 3.4, 1.5, 5)
    _fur_sawhorse(p, f, 15.2, 4.0, FUR_PINE)
    _fur_man(p, f, 18.3, 3.2, (226, 224, 214))
    _fur_dresser(p, f, _straight(0.6, 4.3), FUR_OAK)
    _fur_chest(p, f, _straight(5.4, 5.0), FUR_WALNUT)
    _fur_table(p, f, _straight(2.6, 3.6), FUR_MAHOGANY, 1.4)
    _fur_chair(p, f, _straight(2.5, 2.6), FUR_MAHOGANY, FUR_LEATHER)
    _fur_chair(p, f, _straight(3.4, 2.5), FUR_MAHOGANY, FUR_LEATHER)
    _fur_man(p, f, 6.3, 3.4)
    _fur_chair(p, f, _straight(6.05, 3.05, 0.35), FUR_MAHOGANY, FUR_LEATHER)

    def load(at: Local) -> None:
        _fur_wardrobe(p, f, lambda a, s, h: at(a + 0.3, s - 0.3, h + 1.05), FUR_WALNUT)
        _fur_chest(p, f, lambda a, s, h: at(a + 1.8, s - 0.3, h + 1.05), FUR_MAHOGANY)
        _rod3(p, f, at(0.2, 0.32, 2.4), at(1.7, 0.32, 1.06), 0.04, (206, 190, 150))

    _fur_cart(p, f, 7.4, 1.9, load)
    _fur_man(p, f, 7.0, 0.9, (190, 200, 214))
    return p.sprite()


# The big furniture maker.

FUR_STUCCO: RGB = (234, 224, 198)
FUR_SETTS_LIGHT: RGB = (250, 220, 160)
FUR_VAN: RGB = (96, 34, 36)
FUR_LINING: RGB = (226, 186, 96)
FUR_GREY_HORSE: RGB = (196, 192, 184)

BIG_WORKS = (0.0, 30.0, 8.0, 18.6)
BIG_EAVE = 10.5
BIG_FLOORS = (0.6, 4.0, 7.3)
BIG_ENGINE = (30.0, 35.5, 11.0, 18.0)
BIG_SHOWROOM = (0.0, 15.0, 4.2, 8.0)
BIG_SHED = (31.0, 42.5, 4.0, 10.0)


def _fur_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    wall: RGB,
    glow: float = 0.0,
    arch: RGB = FUR_DRESSING,
) -> None:
    """A tall window under a segmental arch of `arch` brick: the reveal, a cream sash frame and
    bars, the sky in its upper panes and the lamps of the shop warming its lower ones `glow` of
    the way up."""
    r = wide / 2
    rise = wide * 0.22
    spring = z1 - rise
    _flat_on(
        p,
        face,
        _arched(s - r - 0.18, s + r + 0.18, spring - 0.05, spring, rise + 0.22),
        arch,
    )
    _flat_on(p, face, _arched(s - r, s + r, z0, spring, rise), shade(wall, 0.45))
    g0, g1 = s - r + 0.1, s + r - 0.1
    _flat_on(p, face, _arched(g0, g1, z0 + 0.06, spring, rise - 0.06), FUR_TRIM)
    _flat_on(p, face, _arched(g0 + 0.07, g1 - 0.07, z0 + 0.12, spring, rise - 0.12), FUR_GLASS)
    if glow > 0:
        top = z0 + (spring - z0) * glow
        _pane(p, face, g0 + 0.07, g1 - 0.07, z0 + 0.12, top, (150, 100, 58))
        _pane(
            p, face, g0 + 0.07, g1 - 0.07, z0 + 0.12, z0 + 0.12 + (top - z0) * 0.5, (196, 136, 72)
        )
    p.polygon(
        [
            face.at(g0 + 0.07, spring),
            face.at(g0 + (g1 - g0) * 0.6, spring),
            face.at(g0 + 0.07, spring - (spring - z0) * 0.5),
        ],
        face.tone(shade(FUR_GLASS, 1.6)),
    )
    _rod(p, face, (s, z0 + 0.1), (s, spring + rise * 0.7), 0.05, FUR_TRIM)
    meet = (z0 + spring) / 2
    _rod(p, face, (g0, meet), (g1, meet), 0.08, FUR_TRIM)
    for z in (z0 + (meet - z0) * 0.5, meet + (spring - meet) * 0.5):
        _rod(p, face, (g0, z), (g1, z), 0.035, FUR_TRIM)
    _ledge(p, face, s - r - 0.12, s + r + 0.12, z0, 0.12, 0.12, FUR_DRESSING)


def _fur_brick_front(
    p: Painter,
    face: Face,
    length: float,
    eave: float,
    floors: tuple[float, ...],
    bays: list[float],
    wide: float,
    rng: random.Random,
    skip: tuple[float, float] | None = None,
    brick: RGB = FUR_BRICK,
    dressing: RGB = FUR_DRESSING,
) -> None:
    """A brick wall of a works `length` long up to `eave`: a dark plinth, a band of `dressing`
    at every floor, a window on every floor at each of `bays` along it, but where `skip` keeps
    the wall clear, and a corbelled course under its eaves."""
    _brickwork(p, Wall(face, length, eave), floors[0], eave, brick, rng)
    _pane(p, face, 0, length, 0, floors[0], shade(brick, 0.62))
    _ledge(p, face, 0, length, floors[0], 0.1, 0.12, shade(brick, 0.7))
    for z in floors[1:]:
        _pane(p, face, 0, length, z - 0.18, z + 0.05, dressing, k=0.95)
    tops = [*floors[1:], eave - 0.6]
    for k, s in enumerate(bays):
        if skip is not None and skip[0] <= s <= skip[1]:
            continue
        for n, (z0, z1) in enumerate(zip(floors, tops, strict=True)):
            lamp = 0.45 if (k * 3 + n) % 4 == 1 else 0.0
            _fur_window(p, face, s, z0 + 0.6, z1 - 0.55, wide, brick, lamp, dressing)
    _pane(p, face, 0, length, eave - 0.45, eave, dressing, k=0.9)
    s = 0.15
    while s < length - 0.2:
        _pane(p, face, s, s + 0.2, eave - 0.62, eave - 0.45, shade(brick, 0.85), o=0.04)
        s += 0.45


def _fur_taking_in(
    p: Painter, f: Frame, face: Face, s: float, floors: tuple[float, ...], eave: float
) -> None:
    """A loading bay of taking-in doors one over another up a wall at `s`, each with a rail
    across it, and an iron jib crane over the top one with its chain and hook."""
    for z in floors[1:]:
        _pane(p, face, s - 0.8, s + 0.8, z, z + 2.3, FUR_DRESSING)
        _pane(p, face, s - 0.7, s + 0.7, z + 0.02, z + 2.2, FUR_DOOR)
        for n in range(1, 5):
            a = s - 0.7 + 1.4 * n / 5
            _rod(p, face, (a, z + 0.05), (a, z + 2.15), 0.025, shade(FUR_DOOR, 0.7))
        _rod(p, face, (s - 0.7, z + 1.0), (s + 0.7, z + 1.0), 0.07, FUR_IRON, 0.15)
    top = floors[-1] + 2.6
    u, v = face.ground(s, 0)
    _rod3(p, f, (u, v - 0.1, top - 0.2), (u, v - 2.0, top + 0.3), 0.14, FUR_IRON)
    _rod3(p, f, (u, v - 0.1, top - 1.6), (u, v - 2.0, top + 0.3), 0.08, FUR_IRON)
    _rod3(p, f, (u, v - 1.9, top + 0.2), (u, v - 1.9, 3.4), 0.05, (120, 120, 126))
    _rod3(p, f, (u, v - 1.9, 3.5), (u, v - 1.9, 3.1), 0.12, FUR_IRON)


def _fur_round_stack(
    p: Painter, f: Frame, u: float, v: float, tall: float, foot: float = 0.0
) -> None:
    """The slender round stack of the boilers, which burn the works' shavings: a square brick
    base, a tapering shaft with a buff band, and on top a black iron spark arrester, its mesh hood
    catching the sparks, a little smoke rising."""
    _block(
        p,
        f,
        _straight(u - 0.95, v + 0.95, foot),
        (0.0, 1.9),
        (0.0, 1.9),
        (0.0, 2.6),
        FUR_BRICK,
        None,
        0.7,
    )
    _block(
        p,
        f,
        _straight(u - 1.05, v + 1.05, foot),
        (0.0, 2.1),
        (0.0, 2.1),
        (2.6, 2.9),
        FUR_DRESSING,
        None,
        0.7,
    )
    _cylinder(
        p, f, (u, v, foot + 2.9), (u, v, foot + tall), 0.82, FUR_BRICK, r1=0.55, steps=16, gloss=0.1
    )
    for z in (tall * 0.55, tall - 1.3):
        r = 0.82 - (0.27 * (z - 2.9) / (tall - 2.9))
        _cylinder(p, f, (u, v, foot + z), (u, v, foot + z + 0.35), r + 0.06, FUR_DRESSING, steps=16)
    top = foot + tall
    _cylinder(p, f, (u, v, top), (u, v, top + 0.3), 0.66, FUR_IRON, steps=16)
    cage = [(0.0, 0.6), (0.5, 0.7), (1.1, 0.62), (1.4, 0.3), (1.5, 0.0)]
    for (h0, r0), (h1, r1) in pairwise(cage):
        for t in np.linspace(0, 2 * math.pi, 13)[:-1]:
            a = (u + r0 * math.cos(t), v + r0 * math.sin(t), top + 0.3 + h0)
            b = (u + r1 * math.cos(t), v + r1 * math.sin(t), top + 0.3 + h1)
            if math.cos(t) - math.sin(t) > -0.6:
                _rod3(p, f, a, b, 0.05, FUR_IRON)
    for h, r in cage[1:3]:
        ring = [
            (u + r * math.cos(t), v + r * math.sin(t), top + 0.3 + h)
            for t in np.linspace(0, 2 * math.pi, 17)
        ]
        for a, b in pairwise(ring):
            _rod3(p, f, a, b, 0.05, FUR_IRON)
    x, y = f.at(u + 0.3, v, top + 2.2)
    blobs = [
        (x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r) * M)
        for dx, dy, r in ((0.2, -0.3, 0.7), (1.2, -1.4, 1.0), (2.6, -2.6, 1.3))
    ]
    p.soft(blobs, FUR_SMOKE, 0.6, 0.25)


def _fur_display(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, piece: str
) -> None:
    """What a showroom window shows behind its glass, from `s0` to `s1` along the wall: the warm
    lamplit room and in it a piece of furniture, a settee, a wardrobe, a sideboard or a dining
    set, set out on the carpet."""
    _pane(p, face, s0, s1, z0, z1, (122, 84, 52))
    _pane(p, face, s0, s1, z0, z0 + (z1 - z0) * 0.55, (176, 120, 70))
    _pane(p, face, s0, s1, z0, z0 + 0.35, (130, 40, 38))
    w = s1 - s0
    wood = FUR_MAHOGANY
    if piece == "settee":
        _pane(p, face, s0 + w * 0.12, s1 - w * 0.12, z0 + 0.3, z0 + 0.95, FUR_LEATHER)
        _pane(p, face, s0 + w * 0.12, s1 - w * 0.12, z0 + 0.95, z0 + 1.15, wood)
        for a in (s0 + w * 0.08, s1 - w * 0.2):
            _pane(p, face, a, a + w * 0.12, z0 + 0.3, z0 + 0.8, shade(FUR_LEATHER, 0.8))
    elif piece == "wardrobe":
        _pane(p, face, s0 + w * 0.25, s1 - w * 0.25, z0 + 0.3, z0 + 2.2, wood)
        _rod(p, face, ((s0 + s1) / 2, z0 + 0.4), ((s0 + s1) / 2, z0 + 2.1), 0.03, shade(wood, 0.6))
        _pane(p, face, s0 + w * 0.22, s1 - w * 0.22, z0 + 2.2, z0 + 2.35, shade(wood, 1.2))
    elif piece == "sideboard":
        _pane(p, face, s0 + w * 0.12, s1 - w * 0.12, z0 + 0.3, z0 + 1.2, FUR_WALNUT)
        _pane(p, face, s0 + w * 0.15, s1 - w * 0.15, z0 + 1.2, z0 + 2.0, shade(FUR_WALNUT, 0.9))
        _pane(p, face, s0 + w * 0.22, s1 - w * 0.22, z0 + 1.3, z0 + 1.9, (200, 210, 214))
    else:
        _pane(p, face, s0 + w * 0.2, s1 - w * 0.2, z0 + 0.95, z0 + 1.05, wood)
        for a in (s0 + w * 0.08, s1 - w * 0.16):
            _pane(p, face, a, a + w * 0.08, z0 + 0.3, z0 + 1.3, shade(wood, 0.85))
            _pane(p, face, a, a + w * 0.08, z0 + 0.7, z0 + 0.78, FUR_LEATHER)
    p.polygon(
        [
            face.at(s0 + w * 0.1, z1),
            face.at(s0 + w * 0.35, z1),
            face.at(s0 + w * 0.05, z0 + 0.4),
            face.at(s0, z0 + 0.4),
            face.at(s0, z1 - 0.2),
        ],
        face.tone((255, 250, 236)),
    )


def _fur_showroom(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    eave: float,
    rng: random.Random,
    door: bool = True,
) -> None:
    """The showroom before the works: two storeys of cream stucco, its ground floor an arcade of
    plate glass between rusticated piers where the lamps light the pieces set out within, tall
    windows over it, a cornice and a balustraded parapet with urns, and a hipped slate roof."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, ground, 0, eave, FUR_STUCCO)
    floor = 4.2
    pieces = ("settee", "wardrobe", "dining", "sideboard", "settee")
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.5, shade(FUR_STUCCO, 0.8))
        for z in np.arange(0.9, floor - 0.3, 0.55):
            _rod(p, face, (0, z), (width, z), 0.05, shade(FUR_STUCCO, 0.8))
        bays = max(1, round(width / 2.6))
        bay = width / bays
        for n in range(bays):
            s = (n + 0.5) * bay
            half = bay / 2 - 0.4
            outline = _arched(s - half, s + half, 0.5, floor - 1.0 - half * 0.6, half * 0.6)
            _flat_on(p, face, outline, shade(FUR_STUCCO, 0.62))
            if face.lit:
                _fur_display(
                    p,
                    face,
                    s - half + 0.1,
                    s + half - 0.1,
                    0.55,
                    floor - 1.05,
                    pieces[n % len(pieces)],
                )
            else:
                _fur_display(
                    p, face, s - half + 0.1, s + half - 0.1, 0.55, floor - 1.05, "sideboard"
                )
            _rod(
                p,
                face,
                (s - half, floor - 1.0 - half * 0.6),
                (s + half, floor - 1.0 - half * 0.6),
                0.08,
                FUR_IRON,
            )
            for a in (s - half / 2, s + half / 2):
                _rod(p, face, (a, 0.55), (a, floor - 1.05 - half * 0.6), 0.04, FUR_IRON)
            _pane(p, face, s - 0.14, s + 0.14, floor - 1.0, floor - 0.6, FUR_STUCCO, k=1.06)
            _casement(
                p,
                face,
                s,
                floor + 0.9,
                eave - 1.2,
                1.1,
                FUR_STUCCO,
                FUR_TRIM,
                bars="sash",
                glass=FUR_GLASS,
                sill=FUR_STUCCO,
                surround=shade(FUR_STUCCO, 1.04),
            )
            _ledge(p, face, s - 0.75, s + 0.75, eave - 0.95, 0.15, 0.15, FUR_STUCCO)
        _ledge(p, face, 0, width, floor, 0.2, 0.3, FUR_STUCCO)
        _pane(p, face, 0, width, floor - 0.5, floor - 0.3, shade(FUR_LEATHER, 0.9))
        _ledge(p, face, -0.2, width + 0.2, eave, 0.4, 0.35, FUR_STUCCO)
        _shadow(p, face, 0, width, eave - 0.8, eave - 0.35, 0.25)
    para = 1.0
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, eave, eave + para + 0.1, shade(FUR_SLATE, 0.6))
        _pane(p, face, -0.1, width + 0.1, eave, eave + 0.2, shade(FUR_STUCCO, 0.9), o=0.15)
        s = 0.3
        while s < width - 0.2:
            _pane(p, face, s, s + 0.14, eave + 0.2, eave + para - 0.15, FUR_STUCCO, o=0.1)
            s += 0.32
        _pane(
            p,
            face,
            -0.1,
            width + 0.1,
            eave + para - 0.15,
            eave + para,
            shade(FUR_STUCCO, 1.05),
            o=0.15,
        )
    rise = 2.2
    ridge = [
        (u0 + deep / 2, (v0 + v1) / 2, eave + para + rise),
        (u1 - deep / 2, (v0 + v1) / 2, eave + para + rise),
    ]
    z = eave + para - 0.2
    a, b, c = (u0 + 0.4, v0 + 0.4, z), (u1 - 0.4, v0 + 0.4, z), (u1 - 0.4, v1 - 0.4, z)
    _face(p, f, [a, b, ridge[1], ridge[0]], FUR_SLATE, 0.7)
    _face(p, f, [b, c, ridge[1]], FUR_SLATE, 0.7)
    _rod3(p, f, ridge[0], ridge[1], 0.12, shade(FUR_SLATE, 1.3))
    for x, y in (lit.at(0, eave + para, 0.15), lit.at(long, eave + para, 0.15)):
        p.ellipse(x - 0.22 * M, y - 0.6 * M, x + 0.22 * M, y - 0.1 * M, FUR_STUCCO)
    if not door:
        return
    at = long - 1.4
    _pane(p, lit, at - 0.75, at + 0.75, 0.0, 3.0, shade(FUR_STUCCO, 0.6))
    _pane(p, lit, at - 0.65, at + 0.65, 0.0, 2.9, FUR_WALNUT)
    _pane(p, lit, at - 0.55, at + 0.55, 1.5, 2.8, FUR_GLOW)
    _rod(p, lit, (at, 0.05), (at, 2.85), 0.05, shade(FUR_WALNUT, 0.6))


def _fur_shopfront(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    meet: float,
    rng: random.Random,
) -> None:
    """The showroom front built out along the foot of the works: a Victorian shopfront in deep
    green joinery, its plate glass lit on a settee, a wardrobe and a dining set, panelled stall
    risers under them, slender pilasters with cream consoles, a deep fascia lined in gold, a
    recessed glazed door, and a lean-to slate roof with lights in it ending against the works'
    wall at `meet`, under the sills of the windows over it."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    joinery = (40, 70, 56)
    lit, side = _hall(p, f, ground, 0, high, joinery)
    fascia = high - 0.8
    pieces = ("settee", "wardrobe", "dining", "sideboard", "settee", "wardrobe")
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.2, shade(FUR_GREY, 0.8))
        bays = max(1, round(width / 2.8))
        bay = width / bays
        for n in range(bays):
            a, b = n * bay + 0.25, (n + 1) * bay - 0.25
            door = face.lit and n == bays - 1
            if door:
                _pane(p, face, a + 0.4, b - 0.4, 0.2, fascia - 0.1, shade(joinery, 0.5))
                _pane(p, face, a + 0.55, b - 0.55, 0.25, fascia - 0.6, joinery, k=0.9)
                _pane(p, face, a + 0.7, b - 0.7, 1.3, fascia - 0.75, FUR_GLOW)
                _pane(p, face, a + 0.55, b - 0.55, fascia - 0.55, fascia - 0.15, FUR_GLOW)
                continue
            _pane(p, face, a, b, 0.25, 0.85, joinery, k=0.85)
            _pane(p, face, a + 0.12, b - 0.12, 0.35, 0.75, joinery, k=1.1)
            _fur_display(p, face, a, b, 0.9, fascia - 0.55, pieces[n % len(pieces)])
            _rod(p, face, (a, 0.88), (b, 0.88), 0.07, joinery)
            _pane(p, face, a, b, fascia - 0.5, fascia - 0.1, (170, 196, 206))
            for t in (1 / 3, 2 / 3):
                _rod(
                    p,
                    face,
                    (a + (b - a) * t, fascia - 0.5),
                    (a + (b - a) * t, fascia - 0.1),
                    0.04,
                    joinery,
                )
            _rod(p, face, (a, fascia - 0.52), (b, fascia - 0.52), 0.07, joinery)
        for n in range(bays + 1):
            s = n * bay
            _pane(
                p, face, max(0, s - 0.22), min(width, s + 0.22), 0.2, fascia, joinery, o=0.08, k=1.1
            )
            _pane(
                p,
                face,
                max(0, s - 0.25),
                min(width, s + 0.25),
                fascia - 0.05,
                fascia + 0.55,
                FUR_TRIM,
                o=0.12,
            )
        _pane(p, face, 0, width, fascia, high - 0.15, joinery, o=0.05)
        _rod(p, face, (0.3, fascia + 0.3), (width - 0.3, fascia + 0.3), 0.05, FUR_LINING, 0.06)
        _ledge(p, face, -0.15, width + 0.15, high, 0.35, 0.18, joinery)
    e = 0.3
    k = (meet - (high - 0.1)) / (deep + e)
    run = long + 0.3
    roof = Slope(
        (u0 - 0.15, v0 - e, high - 0.1), (1, 0), (0, 1), k, run, ((0.0, deep + e), (run, deep + e))
    )
    _roof_plane(p, f, roof, FUR_SLATE, "slate", rng)
    _fur_rooflights(
        p, f, roof, [1.0 + 3.2 * n for n in range(round(long / 3.2))], 0.8, deep - 0.6, 1.8
    )
    end = Face(f, u1, v0, False)
    p.polygon([end.at(0, high), end.at(deep, high), end.at(deep, meet)], end.tone(joinery))


def _fur_engine_house(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], eave: float, rng: random.Random
) -> None:
    """The engine and boiler house: brick under slate, tall round-headed windows, its roof
    ending against the gable of the works it stands at."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, ground, 0, eave, FUR_BRICK)
    for face, width in ((lit, long), (side, deep)):
        _brickwork(p, Wall(face, width, eave), 0.5, eave, FUR_BRICK, rng)
        _pane(p, face, 0, width, 0, 0.5, shade(FUR_BRICK, 0.62))
        bays = max(1, round(width / 2.6))
        for n in range(bays):
            s = (n + 0.5) * width / bays
            _fur_window(p, face, s, 1.2, eave - 0.9, 1.2, FUR_BRICK, 0.3 if n == 1 else 0.0)
        _pane(p, face, 0, width, eave - 0.4, eave, FUR_DRESSING, k=0.9)
    _fur_gable(
        p,
        f,
        ground,
        eave,
        2.6,
        FUR_SLATE,
        FUR_BRICK,
        rng,
        facing=lambda w: _brickwork(p, w, eave, eave + 2.6, FUR_BRICK, rng),
        g0=0.0,
    )


def _fur_van(p: Painter, f: Frame, u: float, v: float) -> None:
    """A pantechnicon, the furniture van of the day, standing along u at (u, v): a tall box of
    varnished maroon panelled and lined out in gold on tall wheels behind and small ones before,
    the driver's seat at its front, and a grey and a bay horse in its shafts."""
    at = _straight(u, v)
    body = FUR_VAN
    for a, r in ((0.9, 0.62), (4.6, 0.45)):
        _lux_wheel(p, f, at, a, 0.95, r, FUR_IRON)
    _block(p, f, at, (0.0, 5.4), (-0.95, 0.95), (0.5, 3.2), body, shade(body, 1.2), 0.7)
    _block(
        p, f, at, (-0.1, 5.5), (-1.05, 1.05), (3.2, 3.42), shade(body, 0.85), shade(body, 1.3), 0.7
    )
    s = 0.955
    for a0, a1 in ((0.2, 2.6), (2.8, 5.2)):
        _fur_rect(p, f, at, s, a0, a1, 1.1, 3.0, shade(body, 0.9))
        for a, b, h0, h1 in (
            (a0, a1, 1.1, 1.1),
            (a0, a1, 3.0, 3.0),
            (a0, a0, 1.1, 3.0),
            (a1, a1, 1.1, 3.0),
        ):
            _rod3(p, f, at(a, s, h0), at(b, s, h1), 0.04, FUR_LINING)
    _rod3(p, f, at(0.0, s, 0.75), at(5.4, s, 0.75), 0.06, FUR_LINING)
    _block(p, f, at, (5.4, 6.3), (-0.8, 0.8), (1.4, 1.6), shade(body, 0.8), shade(body, 1.1), 0.7)
    _block(p, f, at, (5.5, 6.0), (-0.7, 0.7), (1.6, 2.1), shade(body, 0.8), FUR_LEATHER, 0.7)
    for side in (-0.55, 0.55):
        _rod3(p, f, at(6.2, side, 1.0), at(8.6, side * 0.9, 1.15), 0.07, shade(body, 0.7))
    _lux_horse(p, f, _straight(u + 8.4, v + 0.6), FUR_GREY_HORSE, (120, 116, 110))
    _lux_horse(p, f, _straight(u + 8.4, v - 0.6), FUR_BAY, (44, 34, 30))
    for a, r in ((0.9, 0.62), (4.6, 0.45)):
        _lux_wheel(p, f, at, a, -0.95, r, FUR_IRON)
    _rod3(p, f, at(0.0, -1.0, 0.5), at(-0.9, -1.4, 0.5), 0.08, FUR_IRON)


def big_furniture_maker() -> Sprite:
    """A steam furniture works: three storeys of red brick with buff bands and segmental windows,
    lights in its slates and a stack of taking-in doors under an iron jib; its engine house with a
    slender round stack crowned by a spark arrester, for its boilers burn the shavings; a
    Victorian shopfront of deep green joinery along its foot, its plate glass lit on a settee, a
    wardrobe and a dining set; a seasoning shed and stacks of planks in its timber yard; and a
    furniture van at its loading door, a wardrobe, a dresser, a settee and chairs carried out to it
    by men in aprons."""
    rng = random.Random(1862)
    p, f = _fur_canvas(22.0, 9.0, 80, 70, 18)
    grounds.lay_ground(
        p, f, [(-0.5, 1.6), (15.2, 1.6), (15.2, 4.2), (-0.5, 4.2)], "flagstones", kerb=True, seed=11
    )
    yard = [(15.2, 0.6), (21.0, 0.4), (31.0, 0.4), (31.5, 4.0), (30.0, 8.0), (15.2, 8.0)]
    grounds.lay_ground(p, f, yard, "setts", seed=12)
    timber = [
        (30.0, 0.4),
        (36.0, 0.2),
        (43.0, 0.6),
        (43.5, 4.0),
        (43.0, 10.5),
        (42.6, 16.8),
        (35.5, 17.4),
        (31.0, 11.0),
        (30.5, 4.0),
    ]
    grounds.lay_ground(p, f, timber, "earth", seed=13)
    _fur_cast(p, f, *BIG_WORKS, 12)
    _fur_cast(p, f, *BIG_ENGINE, 7)
    u0, u1, v0, v1 = BIG_WORKS
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, BIG_WORKS, 0, BIG_EAVE, FUR_BRICK)
    bays = [1.6 + 2.85 * k for k in range(10)]
    _fur_brick_front(p, lit, long, BIG_EAVE, BIG_FLOORS, bays, 1.4, rng, skip=(18.0, 19.5))
    _fur_brick_front(p, side, deep, BIG_EAVE, BIG_FLOORS, [1.3, 4.0, 6.6, 9.3], 1.4, rng)
    _fur_taking_in(p, f, lit, 18.85, BIG_FLOORS, BIG_EAVE)
    _fur_open_doors(p, f, lit, 18.85, 2.6, 2.9, FUR_DOOR, lambda: None)
    front = _fur_gable(
        p,
        f,
        BIG_WORKS,
        BIG_EAVE,
        4.4,
        FUR_SLATE,
        FUR_BRICK,
        rng,
        facing=lambda w: _brickwork(p, w, BIG_EAVE, BIG_EAVE + 4.4, FUR_BRICK, rng),
    )
    _fur_rooflights(p, f, front, [2.0 + 3.6 * k for k in range(8)], 1.6, 3.6, 1.4)
    _fur_engine_house(p, f, BIG_ENGINE, 6.0, rng)
    _fur_round_stack(p, f, 40.0, 15.0, 20.0)
    _fur_shopfront(p, f, BIG_SHOWROOM, 3.9, BIG_FLOORS[1] + 0.45, rng)
    _fur_shed(p, f, BIG_SHED, 5.0, 3.8, rng, (FUR_OAK, FUR_PINE, FUR_MAHOGANY, FUR_WALNUT))
    _fur_sawdust(p, f, 36.6, 3.1, 1.0, 21)
    for u, v, n, wood in ((31.4, 0.9, 12, FUR_PINE), (37.2, 0.9, 9, FUR_OAK)):
        _fur_shade(
            p,
            f,
            [
                (u, v + 1.8),
                (u + 4.8, v + 1.8),
                (u + 5.8, v + 2.4),
                (u + 5.8, v + 0.4),
                (u + 1.0, v),
            ],
            0.3,
        )
        _fur_planks(p, f, u, v, 4.8, 1.8, n, wood, rng)
    _fur_wardrobe(p, f, _straight(20.6, 6.0), FUR_MAHOGANY)
    _fur_dresser(p, f, _straight(22.2, 7.0), FUR_OAK)
    _fur_settee(p, f, _straight(22.4, 5.0), FUR_WALNUT, FUR_LEATHER)
    _fur_chest(p, f, _straight(24.6, 6.2), FUR_WALNUT)
    _fur_man(p, f, 21.4, 4.2)
    _fur_man(p, f, 24.0, 4.0, (200, 210, 224))
    for k in range(4):
        _fur_chair(p, f, _straight(26.2 + 0.6 * k, 4.6 + 0.05 * k), FUR_MAHOGANY, FUR_LEATHER)
    _fur_man(p, f, 18.2, 3.6, arms="up")
    _fur_chair(
        p,
        f,
        lambda a, s, h: (17.97 + a, 3.6 - (0.44 - s), 2.05 + 0.48 - h),
        FUR_MAHOGANY,
        FUR_LEATHER,
    )
    _fur_van(p, f, 15.6, 1.2)
    _fur_man(p, f, 36.6, 0.6, (226, 224, 214))
    return p.sprite()


# The mega furniture maker, filling its whole cell.

FUR_STOCK: RGB = (214, 188, 138)
FUR_RED_DRESS: RGB = (166, 74, 52)
FUR_YEW: RGB = (44, 72, 44)

MEGA_BACK = (-24.0, 12.0, 13.0, 24.0)
MEGA_WING = (-26.0, -14.0, -10.0, 13.0)
MEGA_EAVE = 14.2
MEGA_WING_EAVE = 10.8
MEGA_WING_RIDGE = 13.4
MEGA_FLOORS = (0.6, 4.0, 7.4, 10.8)
MEGA_TOWER = (-14.0, -8.0, 10.4, 13.0)
MEGA_TOWER_TOP = 19.0
MEGA_ENGINE = (12.0, 18.0, 14.0, 20.0)
MEGA_KILNS = (16.0, 29.2, -1.0, 10.5)
MEGA_PALAZZO = (-15.0, 5.0, -23.0, -15.0)
MEGA_SHED = (3.0, 15.0, -12.0, -6.5)


def _fur_gable_v(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    eave: float,
    rise: float,
    roof: RGB,
    wall: RGB,
    rng: random.Random,
    *,
    facing: Callable[[Wall], None] | None = None,
    gable: Callable[[Face], None] | None = None,
    e: float = 0.4,
    g: float = 0.3,
    fascia: RGB = FUR_TRIM,
    g1: float | None = None,
) -> Slope:
    """A slate gable roof over a block on `ground` whose ridge runs back along v, so its lit end
    rises into a gable faced by `facing` and dressed by `gable`, with bargeboards up its verge and
    a gutter along its shaded eave. Its back end overhangs `g1`, nothing where it stands against
    another building's wall. Returns its shaded plane."""
    u0, u1, v0, v1 = ground
    wide = u1 - u0
    k = rise / (wide / 2)
    ze = eave - e * k
    g1 = g if g1 is None else g1
    run = (v1 - v0) + g + g1
    top = ((0.0, wide / 2 + e), (run, wide / 2 + e))
    right = Slope((u1 + e, v0 - g, ze), (0, 1), (-1, 0), k, run, top)
    left = Slope((u0 - e, v1 + g1, ze), (0, -1), (1, 0), k, run, top)
    _roof_plane(p, f, left, shade(roof, 0.84), "slate", rng)
    face = Face(f, u0, v0, True)
    p.polygon(
        [face.at(0, eave - 0.05), face.at(wide, eave - 0.05), face.at(wide / 2, eave + rise)],
        face.tone(wall),
    )
    end = Wall(face, wide, eave, eave + rise)
    if facing is not None:
        facing(end)
    if gable is not None:
        gable(face)
    _verge_shadow(p, end)
    _strip(p, f, left, run - g, run, shade(roof, 0.84))
    _roof_plane(p, f, right, shade(roof, SHADED), "slate", rng)
    _caps(p, f, right, shade(roof, SHADED))
    verge = [(u0 - e, v0 - g, ze), ((u0 + u1) / 2, v0 - g, eave + rise), (u1 + e, v0 - g, ze)]
    _band(p, f, verge, 0.24, fascia)
    _gutter(p, f, right, fascia, SHADED)
    return right


def _fur_oculus(p: Painter, face: Face, s: float, z: float, r: float, wall: RGB) -> None:
    """A round window `r` across in a gable: a ring of red brick, an iron frame and the sky."""
    for rr, colour in ((r * 1.3, FUR_RED_DRESS), (r, shade(wall, 0.45)), (r * 0.86, FUR_TRIM)):
        ring = [
            (s + rr * math.cos(t), z + rr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)
        ]
        _flat_on(p, face, ring, colour)
    glass = [
        (s + r * 0.74 * math.cos(t), z + r * 0.74 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 21)
    ]
    _flat_on(p, face, glass, FUR_GLASS)
    for t in (0.0, math.pi / 2):
        _rod(
            p,
            face,
            (s - r * 0.74 * math.cos(t), z - r * 0.74 * math.sin(t)),
            (s + r * 0.74 * math.cos(t), z + r * 0.74 * math.sin(t)),
            0.06,
            FUR_TRIM,
        )


def _fur_tower(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], high: float, rng: random.Random
) -> None:
    """The stair tower in the corner of the courtyard: buff brick with red quoins and bands, the
    door of the offices at its foot, a window on each landing, a corbelled parapet and the fire
    tank on its roof."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, 0, high, FUR_STOCK)
    wide, deep = u1 - u0, v1 - v0
    for face, long in ((lit, wide), (side, deep)):
        _brickwork(p, Wall(face, long, high), 0.6, high, FUR_STOCK, rng)
        _pane(p, face, 0, long, 0, 0.6, shade(FUR_STOCK, 0.62))
        z, n = 0.6, 0
        while z + 0.42 <= high - 1.2:
            w = 0.6 if n % 2 == 0 else 0.36
            _pane(p, face, 0, w, z + 0.03, z + 0.4, FUR_RED_DRESS)
            _pane(p, face, long - w, long, z + 0.03, z + 0.4, FUR_RED_DRESS)
            z, n = z + 0.44, n + 1
        for z in (*MEGA_FLOORS[1:], MEGA_EAVE):
            _pane(p, face, 0, long, z - 0.18, z + 0.05, FUR_RED_DRESS, k=0.95)
    for z0, z1 in ((4.6, 6.9), (8.0, 10.3), (11.4, 13.6), (14.9, 17.4)):
        _fur_window(p, lit, wide / 2, z0, z1, 1.5, FUR_STOCK, 0.0, FUR_RED_DRESS)
    _fur_window(p, side, deep / 2, 14.9, 17.4, 1.1, FUR_STOCK, 0.0, FUR_RED_DRESS)
    door = _arched(wide / 2 - 1.0, wide / 2 + 1.0, 0.0, 2.6, 1.0)
    _flat_on(p, lit, _arched(wide / 2 - 1.35, wide / 2 + 1.35, 0.0, 2.6, 1.35), FUR_RED_DRESS)
    _flat_on(p, lit, door, FUR_WALNUT)
    _flat_on(p, lit, _arched(wide / 2 - 0.85, wide / 2 + 0.85, 2.6, 2.6, 0.85), FUR_GLOW)
    _rod(p, lit, (wide / 2, 0.0), (wide / 2, 2.6), 0.06, shade(FUR_WALNUT, 0.6))
    for face, long in ((lit, wide), (side, deep)):
        _ledge(p, face, -0.15, long + 0.15, high - 0.6, 0.25, 0.25, FUR_DRESSING)
        s = 0.2
        while s < long - 0.2:
            _pane(p, face, s, s + 0.25, high - 0.35, high + 0.6, FUR_STOCK, o=0.12)
            s += 0.5
        _ledge(p, face, -0.15, long + 0.15, high + 0.8, 0.25, 0.2, FUR_DRESSING)
    roof = [(u0 + 0.2, v0 + 0.2), (u1 - 0.2, v0 + 0.2), (u1 - 0.2, v1 - 0.2), (u0 + 0.2, v1 - 0.2)]
    _flat(p, f, [(u, v, high + 0.5) for u, v in roof], (96, 98, 104))
    _fur_water_tank(p, f, (u0 + u1) / 2, (v0 + v1) / 2 + 0.3, high + 0.5)


def _fur_ranges(p: Painter, f: Frame, rng: random.Random) -> None:
    """The manufactory: a back range of four storeys and a wing of three running forward from it,
    the wing's roof ending against the back range's wall under its eaves, in buff stock brick
    banded and arched in red, windows lit on the benches, lights in the slates, a stack of
    taking-in doors over the dock and round windows in the gables."""
    u0, u1, v0, v1 = MEGA_BACK
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, MEGA_BACK, 0, MEGA_EAVE, FUR_STOCK)
    bays = [11.0 + 2.9 * k for k in range(9)]
    stock = {"brick": FUR_STOCK, "dressing": FUR_RED_DRESS}
    _fur_brick_front(p, lit, long, MEGA_EAVE, MEGA_FLOORS, bays, 1.45, rng, (9.6, 16.4), **stock)
    _fur_brick_front(
        p, side, deep, MEGA_EAVE, MEGA_FLOORS, [1.6, 4.3, 7.0, 9.6], 1.45, rng, **stock
    )
    _fur_taking_in(p, f, lit, 22.5, MEGA_FLOORS, MEGA_EAVE)
    _fur_open_doors(p, f, lit, 22.5, 2.6, 2.9, FUR_DOOR, lambda: None)
    front = _fur_gable(
        p,
        f,
        MEGA_BACK,
        MEGA_EAVE,
        5.0,
        FUR_SLATE,
        FUR_STOCK,
        rng,
        facing=lambda w: _brickwork(p, w, MEGA_EAVE, MEGA_EAVE + 5.0, FUR_STOCK, rng),
        gable=lambda end: _fur_oculus(p, end, deep / 2, MEGA_EAVE + 1.8, 1.0, FUR_STOCK),
    )
    _fur_rooflights(p, f, front, [17.5 + 3.4 * k for k in range(5)], 1.8, 4.2, 1.5)
    u0, u1, v0, v1 = MEGA_WING
    wide, long = u1 - u0, v1 - v0
    floors = MEGA_FLOORS[:3]
    end, side = _hall(p, f, MEGA_WING, 0, MEGA_WING_EAVE, FUR_STOCK)
    _fur_brick_front(
        p, side, long, MEGA_WING_EAVE, floors, [1.6 + 2.9 * k for k in range(8)], 1.45, rng, **stock
    )
    _fur_brick_front(
        p, end, wide, MEGA_WING_EAVE, floors, [1.8, 4.6, 7.4, 10.2], 1.45, rng, **stock
    )
    rise = MEGA_WING_RIDGE - MEGA_WING_EAVE
    roof = _fur_gable_v(
        p,
        f,
        MEGA_WING,
        MEGA_WING_EAVE,
        rise,
        FUR_SLATE,
        FUR_STOCK,
        rng,
        facing=lambda w: _brickwork(p, w, MEGA_WING_EAVE, MEGA_WING_RIDGE, FUR_STOCK, rng),
        gable=lambda face: _fur_oculus(p, face, wide / 2, MEGA_WING_EAVE + 0.95, 0.55, FUR_STOCK),
        g1=0.0,
    )
    _fur_rooflights(p, f, roof, [2.0 + 3.6 * k for k in range(6)], 1.4, 3.8, 1.5)


def _fur_portico(p: Painter, f: Frame, rng: random.Random) -> None:
    """The portico of the showrooms: steps of stone up to four Corinthian columns carrying an
    entablature and a pediment over the great doors, a carved roundel in the pediment."""
    u0, u1, v0, _ = MEGA_PALAZZO
    c = (u0 + u1) / 2
    front = Face(f, u0, v0, True)
    s = c - u0
    for k, (z, out) in enumerate(((0.3, 3.6), (0.6, 3.2), (0.9, 2.8))):
        half = 4.0 - 0.3 * k
        _hall(
            p,
            f,
            front.jut(s - half, s + half, out),
            z - 0.3,
            z,
            FUR_STUCCO,
            shade(FUR_STUCCO, 1.06),
        )
    _flat_on(p, front, _arched(s - 1.2, s + 1.2, 0.9, 3.6, 1.2), shade(FUR_STUCCO, 0.6))
    _flat_on(p, front, _arched(s - 1.0, s + 1.0, 0.9, 3.6, 1.0), FUR_WALNUT)
    _flat_on(p, front, _arched(s - 0.85, s + 0.85, 3.6, 3.6, 0.85), FUR_GLOW)
    _rod(p, front, (s, 0.9), (s, 3.6), 0.06, shade(FUR_WALNUT, 0.6))
    top = 7.6
    for a in (-2.7, -0.9, 0.9, 2.7):
        foot = (u0 + s + a, v0 - 2.2, 0.9)
        _cylinder(p, f, foot, (foot[0], foot[1], 1.2), 0.42, FUR_STUCCO, steps=12)
        _cylinder(
            p,
            f,
            (foot[0], foot[1], 1.2),
            (foot[0], foot[1], top - 0.5),
            0.32,
            FUR_STUCCO,
            r1=0.28,
            steps=12,
            gloss=0.12,
        )
        _cylinder(
            p,
            f,
            (foot[0], foot[1], top - 0.5),
            (foot[0], foot[1], top),
            0.3,
            shade(FUR_STUCCO, 0.96),
            r1=0.45,
            steps=12,
        )
    ent = front.jut(s - 3.4, s + 3.4, 2.8)
    _hall(p, f, ent, top, top + 0.9, FUR_STUCCO, shade(FUR_STUCCO, 1.06))
    a, b = (u0 + s - 3.5, v0 - 2.9), (u0 + s + 3.5, v0 - 2.9)
    apex = (u0 + s, v0 - 2.9, top + 2.6)
    back = (u0 + s, v0, top + 2.6)
    _face(p, f, [(a[0], a[1], top + 0.9), apex, back, (a[0], v0, top + 0.9)], FUR_SLATE, 0.7)
    _face(p, f, [(b[0], b[1], top + 0.9), apex, back, (b[0], v0, top + 0.9)], FUR_SLATE, 0.7)
    _face(p, f, [(a[0], a[1], top + 0.9), (b[0], b[1], top + 0.9), apex], FUR_STUCCO)
    inner = [
        (a[0] + 0.7, a[1], top + 1.15),
        (b[0] - 0.7, b[1], top + 1.15),
        (apex[0], apex[1], top + 2.15),
    ]
    _flat(p, f, inner, shade(FUR_STUCCO, 0.9))
    _rod3(p, f, (a[0] - 0.1, a[1], top + 0.95), apex, 0.2, shade(FUR_STUCCO, 1.08))
    _rod3(p, f, apex, (b[0] + 0.1, b[1], top + 0.95), 0.2, shade(FUR_STUCCO, 0.98))
    x, y = f.at(u0 + s, v0 - 2.92, top + 1.55)
    q = 0.36 * M
    p.ellipse(x - q, y - q * 0.9, x + q, y + q * 0.9, FUR_MAHOGANY)


def _fur_palazzo(p: Painter, f: Frame, rng: random.Random) -> None:
    """The showrooms at the way in: a palazzo of cream stone, its arcade of plate glass lit on the
    pieces set out within, tall windows over it, a balustraded parapet, the portico over its
    doors and a dome of glass and iron over its middle."""
    _fur_showroom(p, f, MEGA_PALAZZO, 10.0, rng, door=False)
    u0, u1, v0, v1 = MEGA_PALAZZO
    _fur_lantern(p, f, (u0 + u1) / 2, (v0 + v1) / 2, 11.2, 2.6)
    _fur_portico(p, f, rng)


def _fur_steam_chests(p: Painter, f: Frame, u: float, v: float) -> None:
    """The steam chests where beech rods are softened to be bent into chairs: two long timber
    boxes on brick piers along v, banded in iron, fed by a pipe from the works and leaking steam,
    and beside them a bending table with its iron forms."""
    for k in range(2):
        a = u + k * 1.4
        for t in (0.4, 3.6):
            _block(
                p,
                f,
                _straight(a, v + t + 0.3),
                (0.0, 0.9),
                (0.0, 0.6),
                (0.0, 0.7),
                FUR_BRICK,
                None,
                0.72,
            )
        _block(
            p,
            f,
            _straight(a - 0.05, v + 4.2),
            (0.0, 1.0),
            (0.0, 4.2),
            (0.7, 1.6),
            (120, 96, 70),
            (140, 114, 84),
            0.72,
        )
        for t in (0.6, 1.6, 2.6, 3.6):
            _rod3(p, f, (a - 0.05, v + t, 0.72), (a - 0.05, v + t, 1.62), 0.06, FUR_IRON)
            _rod3(p, f, (a - 0.05, v + t, 1.62), (a + 0.95, v + t, 1.62), 0.06, FUR_IRON)
        x, y = f.at(a + 0.5, v + 0.2, 1.6)
        blobs = [
            (x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r) * M)
            for dx, dy, r in ((0.1, -0.3, 0.4), (0.5, -1.0, 0.6), (1.1, -1.8, 0.8))
        ]
        p.soft(blobs, FUR_SMOKE, 0.7, 0.2)
    _rod3(p, f, (u + 0.45, v + 4.4, 1.8), (u + 0.45, v + 6.0, 4.0), 0.12, FUR_IRON)
    _block(
        p,
        f,
        _straight(u + 3.0, v + 3.0),
        (0.0, 2.6),
        (0.0, 1.2),
        (0.0, 0.85),
        (110, 84, 60),
        (150, 118, 82),
        0.72,
    )
    for t in (0.5, 1.3, 2.1):
        hoop = [
            (u + 3.0 + t + 0.3 * math.cos(r), v + 2.4, 0.86 + 0.45 * math.sin(r))
            for r in np.linspace(0, math.pi, 7)
        ]
        for q0, q1 in pairwise(hoop):
            _rod3(p, f, q0, q1, 0.07, (124, 70, 42))


def _fur_crates(p: Painter, f: Frame, u: float, v: float, rows: tuple[int, ...]) -> None:
    """Crates of pale deal packed with furniture to go by rail, 1.2 m long, battened round their
    edges, in rows stacked `rows` high from (u, v) forward."""
    deal = (214, 186, 134)
    for r, high in enumerate(rows):
        for k in range(high):
            at = _straight(u + r * 0.2, v - r * 0.95, k * 0.82)
            tone = shade(deal, 0.94 + 0.05 * ((r + k) % 3))
            _block(p, f, at, (0.0, 1.2), (0.0, 0.85), (0.0, 0.8), tone, shade(tone, 1.08), 0.7)
            for a in (0.06, 1.14):
                _rod3(p, f, at(a, 0.86, 0.02), at(a, 0.86, 0.78), 0.08, shade(tone, 0.82))
            _rod3(p, f, at(0.06, 0.86, 0.4), at(1.14, 0.86, 0.4), 0.06, shade(tone, 0.82))


def _fur_yew(p: Painter, f: Frame, u: float, v: float) -> None:
    """A clipped yew in a cone 2.4 m tall, dark and dense, by the showroom's path."""
    x, y = f.at(u, v)
    p.blob(x - 0.7 * M, y - 0.2 * M, x + 0.9 * M, y + 0.3 * M, (30, 34, 26), 110)
    p.polygon([(x - 0.75 * M, y), (x, y - 2.4 * M), (x + 0.75 * M, y)], FUR_YEW)
    p.polygon([(x + 0.1 * M, y), (x, y - 2.4 * M), (x + 0.75 * M, y)], shade(FUR_YEW, 0.78))
    p.polygon(
        [(x - 0.55 * M, y - 0.4 * M), (x - 0.1 * M, y - 2.0 * M), (x - 0.25 * M, y - 0.4 * M)],
        shade(FUR_YEW, 1.25),
    )


def mega_furniture_maker() -> Sprite:
    """A great furniture works filling its cell: an L of four-storey ranges in buff stock brick
    banded and arched in red round a courtyard, their windows lit on the benches, lights in their
    slates, round windows in their gables and in the corner a stair tower carrying the fire tank on
    its trestle; behind them a tall round stack under a spark arrester over the engine house; a row
    of red-brick drying kilns with cowls on their ridges, the timber trucks running in on rails; a
    timber yard of planks stacked to season, with an open seasoning shed; in the courtyard steam
    chests for bending beech into chairs, a cart of planks, crates of deal and a van loading
    wardrobes, a dresser, a settee and stacks of bentwood chairs at the dock; and at the way in
    the showrooms, a palazzo of cream stone with a portico of columns and a dome of glass, its
    arcade lit on the pieces within, a path of flags between clipped yews before it. The game
    draws the iron fence round the cell, so none is drawn here."""
    rng = random.Random(1859)
    p, f = _fur_canvas(0.0, 0.0, 80, 100, 34)
    court = [(-13.6, -15.4), (3.4, -15.4), (3.4, -5.0), (16.0, -4.0), (16.0, 12.8), (-13.6, 12.8)]
    grounds.lay_ground(p, f, court, "setts", seed=41)
    yard = [
        (5.6, -25.8),
        (21.0, -22.0),
        (27.0, -2.4),
        (16.0, -2.4),
        (16.0, -5.0),
        (3.4, -5.0),
        (3.4, -14.6),
        (5.6, -14.6),
    ]
    grounds.lay_ground(p, f, yard, "earth", seed=42)
    sweep = [
        (-14.4, -23.6),
        (5.0, -23.6),
        (4.6, -26.6),
        (-3.0, -28.8),
        (-8.0, -29.0),
        (-13.4, -25.6),
    ]
    grounds.lay_ground(p, f, sweep, "gravel", seed=43)
    path = [(-7.2, -26.2), (-2.8, -26.2), (-2.8, -29.0), (-7.2, -29.0)]
    grounds.lay_ground(p, f, path, "flagstones", kerb=True, seed=44)
    _fur_round_stack(p, f, 6.0, 27.6, 30.0)
    _fur_ranges(p, f, rng)
    _fur_engine_house(p, f, MEGA_ENGINE, 6.6, rng)
    _fur_tower(p, f, MEGA_TOWER, MEGA_TOWER_TOP, rng)
    middles = _fur_kilns(p, f, MEGA_KILNS, 3, 4.6, rng)
    for u, end in zip(middles, (-15.0, -15.0, -8.4), strict=True):
        _fur_rails(p, f, u, end, MEGA_KILNS[2])
    _fur_steam_chests(p, f, -12.4, -6.0)
    _fur_man(p, f, -10.2, -6.6)
    _fur_man(p, f, -9.0, -2.4, (200, 210, 224))
    _fur_wardrobe(p, f, _straight(4.0, 11.6), FUR_MAHOGANY)
    _fur_dresser(p, f, _straight(5.6, 11.8), FUR_OAK)
    _fur_settee(p, f, _straight(7.4, 11.0), FUR_MAHOGANY, FUR_LEATHER)
    for k, (u, v) in enumerate(
        ((9.8, 11.4), (10.5, 11.6), (11.2, 11.3), (10.1, 10.6), (10.9, 10.7))
    ):
        _fur_chair_stack(p, f, u, v, 6 + k % 3)
    _fur_man(p, f, 3.0, 9.6, arms="up")
    _fur_chair(
        p,
        f,
        lambda a, s, h: (2.77 + a, 9.6 - (0.44 - s), 2.05 + 0.48 - h),
        FUR_MAHOGANY,
        FUR_LEATHER,
    )
    _fur_man(p, f, 8.4, 9.4)
    _fur_crates(p, f, 12.6, 11.4, (3, 2, 1))
    _fur_van(p, f, -6.0, 7.6)

    def planks(at: Local) -> None:
        for k in range(4):
            _block(
                p,
                f,
                at,
                (-0.6, 3.6),
                (-0.6 + 0.02 * k, 0.6),
                (1.05 + 0.1 * k, 1.15 + 0.1 * k),
                shade(FUR_OAK, 0.95 + 0.04 * k),
                shade(FUR_OAK, 1.1),
                0.7,
            )

    _fur_cart(p, f, -3.6, -1.0, planks)
    _fur_man(p, f, 1.4, 5.0, (200, 210, 224))
    _fur_shed(p, f, MEGA_SHED, 4.8, 3.6, rng, (FUR_OAK, FUR_PINE, FUR_WALNUT, FUR_ASH))
    for k, u in enumerate(middles):
        if k != 1:
            _fur_truck(p, f, u, (-7.0, 0.0, -6.0)[k], (FUR_OAK, FUR_PINE, FUR_ASH)[k], 10, rng)
    _fur_man(p, f, 24.4, -7.8, (226, 224, 214))
    stacks = (
        (6.2, -17.4, 12, FUR_PINE, 5.6),
        (12.4, -17.4, 10, FUR_OAK, 5.6),
        (6.2, -21.6, 9, FUR_WALNUT, 5.6),
        (12.4, -21.6, 13, FUR_PINE, 5.6),
        (18.6, -21.6, 11, FUR_ASH, 3.8),
        (8.2, -25.2, 10, FUR_OAK, 5.4),
    )
    _fur_palazzo(p, f, rng)
    for u, v in ((-9.4, -27.0), (-0.6, -26.8)):
        _fur_yew(p, f, u, v)
    for u, v, n, wood, long in stacks:
        _fur_shade(
            p,
            f,
            [
                (u, v + 1.8),
                (u + long, v + 1.8),
                (u + long + 1.2, v + 2.4),
                (u + long + 1.2, v + 0.4),
                (u + 1.2, v),
            ],
            0.3,
        )
        _fur_planks(p, f, u, v, long, 1.8, n, wood, rng)
    _fur_man(p, f, 18.6, -17.0, (226, 224, 214))
    return p.sprite()


def _fur_rails(p: Painter, f: Frame, u: float, v0: float, v1: float) -> None:
    """A light railway for the kiln trucks back along v from `v0` to `v1` at `u`: sleepers and
    two rails a metre apart."""
    for v in np.arange(v0 + 0.3, v1, 0.75):
        _flat(
            p,
            f,
            [
                (u - 0.8, v - 0.1, 0.02),
                (u + 0.8, v - 0.1, 0.02),
                (u + 0.8, v + 0.1, 0.02),
                (u - 0.8, v + 0.1, 0.02),
            ],
            FUR_STICKER,
        )
    for du in (-0.5, 0.5):
        _rod3(p, f, (u + du, v0, 0.06), (u + du, v1, 0.06), 0.09, (150, 150, 156))


def _fur_truck(
    p: Painter, f: Frame, u: float, v: float, wood: RGB, layers: int, rng: random.Random
) -> None:
    """A kiln truck on the rails at (u, v): a low iron frame on four small wheels, a stack of
    green planks on it 4 m long laid on stickers to go into the kiln."""
    for dv in (0.6, 3.4):
        for du in (-0.55, 0.55):
            x, y = f.at(u + du, v + dv, 0.25)
            q = 0.25 * M
            p.ellipse(x - q, y - q, x + q, y + q, FUR_IRON)
    _block(
        p,
        f,
        _straight(u - 0.8, v + 4.0),
        (0.0, 1.6),
        (0.0, 4.0),
        (0.25, 0.45),
        FUR_IRON,
        shade(FUR_IRON, 1.3),
        0.7,
    )
    _fur_planks(
        p, f, u - 0.75, v, 4.0, 1.5, layers, wood, rng, bearers=False, along_v=True, z0=0.45
    )


def _fur_kilns(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    count: int,
    eave: float,
    rng: random.Random,
) -> list[float]:
    """A row of `count` drying kilns side by side, each a long brick chamber under a low slate
    gable, the gables meeting in valleys over their shared walls, its iron doors at the front
    where the rails run in, one rolled open on the stacked timber inside, and louvred cowls along
    its ridge drawing off the damp. Returns the middle of each, along u."""
    u0, u1, v0, v1 = ground
    wide = (u1 - u0) / count
    rise = 1.4
    middles = []
    for k in range(count):
        a, b = u0 + k * wide, u0 + (k + 1) * wide
        c = (a + b) / 2
        middles.append(c)
        _block(
            p, f, _straight(a, v1), (0.0, b - a), (0.0, v1 - v0), (0.0, eave), FUR_BRICK, None, 0.72
        )
        side = Face(f, b, v0, False)
        _brickwork(p, Wall(side, v1 - v0, eave), 0.4, eave, FUR_BRICK, rng)
        for n in range(1, 4):
            _pane(
                p,
                side,
                n * (v1 - v0) / 4 - 0.35,
                n * (v1 - v0) / 4 + 0.35,
                0.0,
                eave,
                shade(FUR_BRICK, 0.9),
                o=0.15,
            )
        gable = Face(f, a, v0, True)
        _brickwork(p, Wall(gable, b - a, eave, eave + rise), 0.4, eave + rise, FUR_BRICK, rng)
        drop = 0.12 / 0.25
        la, rb = (0.25 if k == 0 else 0.0), (0.25 if k == count - 1 else 0.0)
        za, zb = eave - la * drop, eave - rb * drop
        _pane(p, gable, 0, b - a, 0, 0.4, shade(FUR_BRICK, 0.62))
        _face(
            p,
            f,
            [
                (a - la, v0 - 0.3, za),
                (c, v0 - 0.3, eave + rise + 0.05),
                (c, v1 + 0.3, eave + rise + 0.05),
                (a - la, v1 + 0.3, za),
            ],
            shade(FUR_SLATE, 1.08),
            0.7,
        )
        _face(
            p,
            f,
            [
                (c, v0 - 0.3, eave + rise + 0.05),
                (b + rb, v0 - 0.3, zb),
                (b + rb, v1 + 0.3, zb),
                (c, v1 + 0.3, eave + rise + 0.05),
            ],
            FUR_SLATE,
            0.7,
        )
        _rod3(
            p,
            f,
            (c, v0 - 0.3, eave + rise + 0.08),
            (c, v1 + 0.3, eave + rise + 0.08),
            0.14,
            shade(FUR_SLATE, 1.35),
        )
        _rod3(
            p,
            f,
            (a - la, v0 - 0.3, za),
            (c, v0 - 0.3, eave + rise + 0.05),
            0.2,
            FUR_DRESSING,
        )
        _rod3(
            p,
            f,
            (c, v0 - 0.3, eave + rise + 0.05),
            (b + rb, v0 - 0.3, zb),
            0.2,
            FUR_DRESSING,
        )
        w = b - a
        door = _arched(w / 2 - 1.1, w / 2 + 1.1, 0.0, 2.4, 0.5)
        _flat_on(p, gable, _arched(w / 2 - 1.3, w / 2 + 1.3, 0.0, 2.4, 0.65), FUR_DRESSING)
        if k == 1:
            _flat_on(p, gable, door, FUR_DARK)
            _fur_planks(
                p,
                f,
                a + w / 2 - 0.75,
                v0 + 0.4,
                3.0,
                1.5,
                12,
                FUR_OAK,
                rng,
                bearers=False,
                along_v=True,
                z0=0.45,
            )
            _pane(p, gable, w / 2 + 1.1, w / 2 + 2.3, 0.0, 2.5, (70, 72, 78), 0.1)
        else:
            _flat_on(p, gable, door, (70, 72, 78))
            for n in range(1, 6):
                s = w / 2 - 1.1 + 2.2 * n / 6
                _rod(
                    p,
                    gable,
                    (s, 0.05),
                    (s, 2.4 + 0.5 * math.sin(math.pi * n / 6)),
                    0.04,
                    (52, 54, 60),
                )
            _rod(p, gable, (w / 2 - 1.1, 1.3), (w / 2 + 1.1, 1.3), 0.08, (52, 54, 60))
        _rod(p, gable, (w / 2 - 1.4, 2.95), (w / 2 + 1.4, 2.95), 0.1, FUR_IRON, 0.1)
        for t in (0.3, 0.7):
            cv = v0 + (v1 - v0) * t
            _block(
                p,
                f,
                _straight(c - 0.5, cv + 0.5, eave + rise - 0.3),
                (0.0, 1.0),
                (0.0, 1.0),
                (0.0, 1.2),
                shade(FUR_SHED_ROOF, 1.05),
                None,
                0.7,
            )
            for h in (0.3, 0.6, 0.9):
                _rod3(
                    p,
                    f,
                    (c - 0.5, cv - 0.52, eave + rise - 0.3 + h),
                    (c + 0.5, cv - 0.52, eave + rise - 0.3 + h),
                    0.06,
                    shade(FUR_SHED_ROOF, 0.55),
                )
            _face(
                p,
                f,
                [
                    (c - 0.7, cv - 0.7, eave + rise + 0.9),
                    (c + 0.7, cv - 0.7, eave + rise + 0.9),
                    (c, cv, eave + rise + 1.5),
                ],
                FUR_SLATE,
                0.7,
            )
            _face(
                p,
                f,
                [
                    (c + 0.7, cv - 0.7, eave + rise + 0.9),
                    (c + 0.7, cv + 0.7, eave + rise + 0.9),
                    (c, cv, eave + rise + 1.5),
                ],
                FUR_SLATE,
                0.7,
            )
    return middles


def _fur_water_tank(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """The works' fire tank on its roof: a round tank of staves bound with iron hoops on a trestle
    of timber posts, under a conical roof of boards."""
    post = shade(FUR_POST, 0.9)
    legs = [(-1.4, -1.4), (1.4, -1.4), (1.4, 1.4), (-1.4, 1.4)]
    for du, dv in legs[2:] + legs[:1]:
        _rod3(p, f, (u + du, v + dv, z), (u + du * 0.9, v + dv * 0.9, z + 2.6), 0.2, post)
    _rod3(p, f, (u - 1.4, v - 1.4, z + 0.2), (u + 1.3, v - 1.3, z + 2.4), 0.08, post)
    _rod3(p, f, (u + 1.4, v - 1.4, z + 0.2), (u - 1.3, v - 1.3, z + 2.4), 0.08, post)
    _rod3(p, f, (u + 1.4, v - 1.4, z + 0.2), (u + 1.3, v + 1.3, z + 2.4), 0.08, shade(post, 0.8))
    _rod3(p, f, (u + 1.4, v - 1.4, z), (u + 1.26, v - 1.26, z + 2.6), 0.2, FUR_POST)
    _block(
        p,
        f,
        _straight(u - 1.7, v + 1.7, z + 2.6),
        (0.0, 3.4),
        (0.0, 3.4),
        (0.0, 0.25),
        FUR_POST,
        shade(FUR_POST, 1.1),
        0.7,
    )
    stave = (148, 108, 72)
    _cylinder(p, f, (u, v, z + 2.85), (u, v, z + 5.9), 1.75, stave, steps=20, gloss=0.12)
    for t in np.linspace(0, 2 * math.pi, 25)[:-1]:
        if math.cos(t) - math.sin(t) > -0.2:
            _rod3(
                p,
                f,
                (u + 1.76 * math.cos(t), v + 1.76 * math.sin(t), z + 2.9),
                (u + 1.76 * math.cos(t), v + 1.76 * math.sin(t), z + 5.85),
                0.025,
                shade(stave, 0.72),
            )
    for h in (3.3, 4.2, 5.1, 5.7):
        ring = [
            (u + 1.78 * math.cos(t), v + 1.78 * math.sin(t), z + h)
            for t in np.linspace(-0.9, 2.5, 12)
        ]
        for a, b in pairwise(ring):
            _rod3(p, f, a, b, 0.07, FUR_IRON)
    _cylinder(
        p, f, (u, v, z + 5.9), (u, v, z + 7.2), 1.95, FUR_SHED_ROOF, r1=0.05, steps=20, gloss=0.1
    )
    _rod3(p, f, (u, v, z + 7.1), (u, v, z + 7.8), 0.07, FUR_IRON)


def _fur_chair_stack(p: Painter, f: Frame, u: float, v: float, count: int) -> None:
    """Bentwood chairs stacked seat on seat as they leave the works by the dozen."""
    for k in range(count):
        _fur_bentwood(p, f, u + 0.02 * k, v, k * 0.42)


def _fur_lantern(p: Painter, f: Frame, u: float, v: float, z: float, r: float) -> None:
    """A lantern of glass and iron over the middle of the showroom: an octagonal drum of tall
    lights under a ribbed glass dome and an iron finial, the sky shining in its panes."""
    sides = 8
    turns = [math.pi * (2 * k + 1) / sides for k in range(sides)]
    drum = 2.0
    for t0, t1 in pairwise(turns + [turns[0] + 2 * math.pi]):
        a0 = (u + r * math.cos(t0), v + r * math.sin(t0))
        a1 = (u + r * math.cos(t1), v + r * math.sin(t1))
        if math.cos((t0 + t1) / 2) - math.sin((t0 + t1) / 2) <= 0:
            continue
        _face(p, f, [(*a0, z), (*a1, z), (*a1, z + drum), (*a0, z + drum)], (150, 182, 200))
        mid = ((a0[0] + a1[0]) / 2, (a0[1] + a1[1]) / 2)
        _rod3(p, f, (*mid, z), (*mid, z + drum), 0.05, FUR_IRON)
        _rod3(p, f, (*a0, z), (*a0, z + drum), 0.1, FUR_IRON)
    ring = [
        (u + r * math.cos(t), v + r * math.sin(t), z + drum) for t in np.linspace(-1.2, 2.4, 10)
    ]
    for a, b in pairwise(ring):
        _rod3(p, f, a, b, 0.14, FUR_IRON)
    _turned3(
        p,
        f,
        (u, v, z + drum),
        [(0.0, r + 0.1), (0.6, r * 0.85), (1.2, r * 0.55), (1.6, 0.0)],
        (156, 186, 202),
    )
    for t in np.linspace(-1.0, 2.2, 6):
        pts = [
            (u + (r + 0.1) * math.cos(t) * c, v + (r + 0.1) * math.sin(t) * c, z + drum + h)
            for c, h in ((1.0, 0.0), (0.85, 0.6), (0.55, 1.2), (0.0, 1.6))
        ]
        for a, b in pairwise(pts):
            _rod3(p, f, a, b, 0.06, FUR_IRON)
    _rod3(p, f, (u, v, z + drum + 1.5), (u, v, z + drum + 2.5), 0.09, FUR_IRON)
    x, y = f.at(u, v, z + drum + 2.5)
    p.ellipse(x - 0.14 * M, y - 0.14 * M, x + 0.14 * M, y + 0.14 * M, FUR_IRON)
