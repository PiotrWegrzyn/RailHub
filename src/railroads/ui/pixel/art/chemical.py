"""The chemical works, small, big and mega, modelled in metres like the homes (parts.METRE): a
Victorian alkali works, where salt is turned into soda, acids and bleach over coal fires with
limestone. Soot-stained brick furnace houses under slate, a lead-chamber house of tarred boards
standing on brick piers, tall slender absorption towers of lead bound with iron bands, a ladder up
each and a lead cistern in a timber hut on its gallery, riveted iron tanks in red oxide on brick
saddles, lead and stoneware pipes on trestles, white heaps of salt and grey heaps of limestone, and
a very tall chimney of its own: an octagonal shaft of dark brick on a panelled pedestal, hooped
with iron and banded in buff under a sooty corbelled crown. A faint yellow-green stain lies round
the acid plant.

What tells them apart from every other works is the acid going out: green glass carboys in their
wicker baskets and straw-packed crates, stacked at true size at the loading bay; and the row of
square towers against the sky.

The small one is a modest alkali works: a furnace house and a chamber house in one range, a single
tower, its chimney, heaps of salt and limestone, and a dray being loaded with carboys. The big one
adds a row of three towers, a bank of lime kilns, two tanks with pipes on trestles and a railway
wagon of carboys. The mega one is a great chemical works of the 1900s: a long office front with a
clock in its pediment, a row of five towers linked by a gallery of pipes, two chamber houses, big
riveted tanks, lime kilns, a forest of pipes and a great stack over it all."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from railroads.ui.pixel.art.arms_and_rails import (
    _block,
    _cylinder,
    _dot,
    _face,
    _flat,
    _line3,
    _normal,
    _rod3,
    _straight,
    _towards,
    _turned3,
)
from railroads.ui.pixel.art.grounds import lay_ground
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
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type Vec = tuple[float, float, float]
type Local = Callable[[float, float, float], Vec]

M = METRE

CHEM_BRICK: RGB = (128, 72, 56)
CHEM_BRICK_DARK: RGB = (92, 56, 48)
CHEM_BRICK_BUFF: RGB = (200, 174, 124)
CHEM_SOOT: RGB = (44, 40, 40)
CHEM_DRESSING: RGB = (190, 180, 158)
CHEM_LEAD: RGB = (134, 138, 144)
CHEM_LEAD_DARK: RGB = (92, 96, 104)
CHEM_IRON: RGB = (50, 48, 50)
CHEM_OXIDE: RGB = (116, 64, 52)
CHEM_RUST: RGB = (148, 86, 56)
CHEM_SLATE: RGB = (74, 80, 92)
CHEM_TAR: RGB = (64, 56, 52)
CHEM_TIMBER: RGB = (124, 96, 68)
CHEM_SALT: RGB = (240, 240, 236)
CHEM_LIME: RGB = (204, 200, 184)
CHEM_STONE: RGB = (172, 166, 150)
CHEM_COAL: RGB = (46, 44, 46)
CHEM_PYRITES: RGB = (128, 66, 60)
CHEM_WASTE: RGB = (118, 126, 128)
CHEM_STONEWARE: RGB = (154, 108, 66)
CHEM_GLASS: RGB = (52, 122, 72)
CHEM_GLINT: RGB = (176, 222, 168)
CHEM_WICKER: RGB = (176, 138, 82)
CHEM_CRATE: RGB = (198, 172, 122)
CHEM_STRAW: RGB = (226, 200, 126)
CHEM_CLAY: RGB = (204, 186, 150)
CHEM_STAIN: RGB = (178, 186, 82)
CHEM_WINDOW: RGB = (48, 56, 68)
CHEM_GLAZING: RGB = (136, 144, 150)
CHEM_DOOR: RGB = (62, 80, 66)
CHEM_DARK: RGB = (28, 26, 28)
CHEM_GLOW: RGB = (244, 150, 62)
CHEM_SMOKE: RGB = (146, 142, 136)
CHEM_VAPOUR: RGB = (228, 230, 214)
CHEM_SHADE: RGB = (20, 18, 30)
CHEM_DRAY: RGB = (84, 64, 52)
CHEM_WAGON: RGB = (120, 84, 60)
CHEM_SKIN: RGB = (226, 184, 152)
CHEM_MOLESKIN: RGB = (130, 112, 88)
CHEM_CORDUROY: RGB = (86, 72, 58)
CHEM_SHIRT: RGB = (216, 210, 196)
CHEM_CAP: RGB = (56, 54, 58)
CHEM_CLOCK: RGB = (238, 234, 220)
CHEM_GILT: RGB = (214, 172, 76)


# The canvas, the ground and the air.


def _chem_canvas(size: tuple[float, float], up: float) -> tuple[Painter, Frame]:
    """A painter for a site `size` (u, v) metres with its middle on the anchor and room for
    `up` metres over it, and the frame of metres on it."""
    su, sv = size
    cu, cv = su / 2, sv / 2
    half = (cu + cv) * M
    top = half / 2 + up * M + 6
    p = Painter(2 * half + 16, top + half / 2 + 6, (half + 4, top))
    return p, Frame(-(cu + cv) * M, -(cu - cv) * M / 2)


# The cell's hexagon a little in from its edge, where the works' fences run (tank_works), in
# painter units from the middle of the cell: its half width and the height of its top corner.
CHEM_HEX_HALF = 32.6
CHEM_HEX_TOP = 19.57 * CHEM_HEX_HALF / 33.9


def _chem_hex(centre: tuple[float, float], inset: float = 0.0) -> list[tuple[float, float]]:
    """The corners (u, v) of the cell's hexagon round a site whose middle is `centre`, `inset`
    metres in from where its fences run: back, right top, right bottom, front, left bottom and
    left top."""
    half, top = CHEM_HEX_HALF - inset * M * 1.15, CHEM_HEX_TOP - inset * M * 0.66
    cu, cv = centre
    corners = [(0, -top), (half, -top / 2), (half, top / 2), (0, top), (-half, top / 2)]
    corners.append((-half, -top / 2))
    return [(cu + (x / M + 2 * y / M) / 2, cv + (x / M - 2 * y / M) / 2) for x, y in corners]


def _chem_sprite(p: Painter) -> Sprite:
    """The painted part of the canvas, its anchor kept on the same spot."""
    box = p.image.getchannel("A").getbbox()
    if box is None:
        return p.sprite()
    return Sprite(p.image.crop(box), (p.anchor[0] - box[0], p.anchor[1] - box[1]))


def _chem_box(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    colour: RGB,
    top: RGB | None = None,
    edge: float | None = 0.72,
) -> None:
    """A box on the ground from `u` to `v`, `z` up, its sides toned by the light."""
    (u0, u1), (v0, v1) = u, v
    _block(p, f, _straight(0, 0), (u0, u1), (-v1, -v0), z, colour, top, edge)


def _chem_shade(p: Painter, f: Frame, corners: list[tuple[float, float]], alpha: float) -> None:
    """A soft shadow cast on the ground inside `corners` (u, v), `alpha` deep."""
    mask = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(mask).polygon(p._at([f.at(u, v) for u, v in corners]), fill=round(255 * alpha))
    overlay = Image.new("RGBA", p.image.size, CHEM_SHADE)
    overlay.putalpha(mask.filter(ImageFilter.GaussianBlur(0.7 * M * p._k)))
    p.image.alpha_composite(overlay)


def _chem_stain(
    p: Painter, f: Frame, spots: list[tuple[float, float, float]], alpha: float
) -> None:
    """The faint yellow-green stain acid fumes leave on the yards laid round (u, v), `r` metres:
    only on the ground already laid, never on the grass."""
    mask = Image.new("L", p.image.size, 0)
    draw = ImageDraw.Draw(mask)
    for u, v, r in spots:
        x, y = f.at(u, v)
        (x0, y0), (x1, y1) = p._at([(x - r * M, y - r * M / 2), (x + r * M, y + r * M / 2)])
        draw.ellipse((x0, y0, x1, y1), fill=round(255 * alpha))
    soft = mask.filter(ImageFilter.GaussianBlur(0.8 * M * p._k))
    laid = p.image.getchannel("A")
    overlay = Image.new("RGBA", p.image.size, CHEM_STAIN)
    overlay.putalpha(ImageChops.multiply(soft, laid))
    p.image.alpha_composite(overlay)


def _chem_smoke(
    p: Painter,
    f: Frame,
    top: Vec,
    size: float,
    colour: RGB = CHEM_SMOKE,
    alpha: float = 0.78,
    reach: float = 1.0,
) -> None:
    """Smoke curling up and away to the right from a mouth at `top`, drifting `reach` as far as
    usual."""
    x, y = f.at(*top)
    blobs = [
        (
            x + (dx * reach - r) * M,
            y + (dy - r) * M,
            x + (dx * reach + r) * M,
            y + (dy + r) * M,
        )
        for dx, dy, r in (
            (0.1, -0.5, 0.55 * size),
            (0.7, -1.5, 0.8 * size),
            (1.7, -2.6, 1.0 * size),
            (3.0, -3.5, 1.15 * size),
            (4.6, -4.1, 1.2 * size),
        )
    ]
    p.soft(blobs, colour, alpha, 0.3)
    p.soft(blobs[1:4], shade(colour, 1.28), alpha * 0.4, 0.35)


# Solids narrowing upward: heaps, kilns.


def _chem_rings(
    centre: tuple[float, float],
    radii: tuple[float, float],
    profile: tuple[tuple[float, float], ...],
    tall: float,
    rng: random.Random,
    steps: int = 18,
    power: float = 4.0,
    jitter: float = 0.06,
) -> list[list[Vec]]:
    """Rings round a heap from its foot up: a rounded oblong `radii` round at the foot, each ring
    `profile` (share of the narrow radius, share of the height) in, so a long heap keeps a
    ridge."""
    cu, cv = centre
    ru, rv = radii
    narrow = min(ru, rv)
    turns = np.linspace(0, 2 * math.pi, steps + 1)[:-1]
    wobble = [rng.uniform(1 - jitter, 1 + jitter) for _ in turns]
    rings = []
    for level, (share, high) in enumerate(profile):
        inset = narrow * (1 - share)
        au, av = max(ru - inset, 0.05), max(rv - inset, 0.05)
        ring = []
        for k, t in enumerate(turns):
            c, s = math.cos(t), math.sin(t)
            w = wobble[k] if 0 < level < len(profile) - 1 else 1.0
            ring.append(
                (
                    cu + au * w * math.copysign(abs(c) ** (2 / power), c),
                    cv + av * w * math.copysign(abs(s) ** (2 / power), s),
                    high * tall,
                )
            )
        rings.append(ring)
    return rings


def _chem_mound(
    p: Painter,
    f: Frame,
    centre: tuple[float, float],
    radii: tuple[float, float],
    tall: float,
    colour: RGB,
    rng: random.Random,
    lumps: int = 0,
    lump: float = 0.32,
    grain: RGB | None = None,
) -> None:
    """A heap of loose stuff on the ground: salt, limestone, coal or cinders, its faces toned by
    the light, strewn with `lumps` lumps `lump` metres across, or a fine `grain` of glints."""
    rings = _chem_rings(
        centre,
        radii,
        ((1.0, 0.0), (0.84, 0.34), (0.62, 0.66), (0.34, 0.9), (0.08, 1.0)),
        tall,
        rng,
    )
    faces = []
    for lo, hi in pairwise(rings):
        for k in range(len(lo)):
            quad = [lo[k], lo[(k + 1) % len(lo)], hi[(k + 1) % len(lo)], hi[k]]
            n = _normal(quad)
            if _dot(n, _towards()) < 0:
                n = (-n[0], -n[1], -n[2])
            if n[2] < 0:
                continue
            faces.append(quad)
    for quad in faces:
        _face(p, f, quad, colour)
    top = rings[-1]
    _face(p, f, top, colour)
    if not lumps and grain is None:
        return
    spots = []
    for _ in range(lumps if lumps else 60):
        level = rng.randrange(len(rings) - 1)
        k = rng.randrange(len(rings[0]))
        w, t = rng.random(), rng.random()
        lo, hi = rings[level], rings[level + 1]
        a = [lo[k][i] + (lo[(k + 1) % len(lo)][i] - lo[k][i]) * t for i in range(3)]
        b = [hi[k][i] + (hi[(k + 1) % len(hi)][i] - hi[k][i]) * t for i in range(3)]
        q = (a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w, a[2] + (b[2] - a[2]) * w)
        quad = [lo[k], lo[(k + 1) % len(lo)], hi[(k + 1) % len(lo)], hi[k]]
        n = _normal(quad)
        if n[2] < 0:
            n = (-n[0], -n[1], -n[2])
        if _dot(n, _towards()) <= 0.05:
            continue
        lit = 0.86 + 0.14 * n[2] - 0.12 * n[0] - (0.14 * n[1] if n[1] < 0 else 0.4 * n[1])
        spots.append((q[0] - q[1] + q[2], q, lit))
    for _, (u, v, z), lit in sorted(spots):
        x, y = f.at(u, v, z)
        if grain is not None:
            p.point(x, y, shade(grain, lit))
            continue
        r = lump * M * rng.uniform(0.6, 1.25)
        tone = shade(colour, lit * rng.choice((0.78, 0.88, 0.96, 1.06, 1.14)))
        p.blob(x - r, y - r * 0.75, x + r, y + r * 0.45, shade(tone, 0.72))
        p.blob(x - r * 0.9, y - r * 0.85, x + r * 0.8, y + r * 0.25, tone)
        p.blob(x - r * 0.6, y - r * 0.8, x + r * 0.05, y - r * 0.3, shade(tone, 1.12))


def _chem_frustum(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    rings: list[tuple[float, float]],
    colour: RGB,
    edge: float | None = 0.8,
) -> None:
    """A solid on the ground from `u` to `v` whose walls lean in: `rings` (inset, z) from its
    foot up, its walls toned by the light."""
    (u0, u1), (v0, v1) = u, v

    def ring(d: float, z: float) -> list[Vec]:
        return [(u0 + d, v0 + d, z), (u1 - d, v0 + d, z), (u1 - d, v1 - d, z), (u0 + d, v1 - d, z)]

    levels = [ring(d, z) for d, z in rings]
    for lo, hi in pairwise(levels):
        for side in (0, 1):
            a, b = side, side + 1
            _face(p, f, [lo[a], lo[b], hi[b], hi[a]], colour, edge)
    _face(p, f, levels[-1], colour, edge)


# Brick buildings.


def _chem_window(
    p: Painter, face: Face, s: float, z: float, wide: float, tall: float, head: RGB = CHEM_BRICK
) -> None:
    """A works window of small iron panes under a segmental arch of rubbed brick, on a stone sill."""
    _pane(p, face, s - 0.06, s + wide + 0.06, z - 0.04, z + tall, CHEM_DARK)
    _pane(p, face, s, s + wide, z, z + tall, CHEM_WINDOW)
    _pane(p, face, s, s + wide * 0.45, z + tall * 0.55, z + tall, CHEM_WINDOW, k=1.25)
    for t in (1 / 3, 2 / 3):
        _rod(p, face, (s + wide * t, z), (s + wide * t, z + tall), 0.05, CHEM_GLAZING)
    for zz in np.arange(z + 0.42, z + tall - 0.1, 0.42):
        _rod(p, face, (s, zz), (s + wide, zz), 0.04, CHEM_GLAZING)
    arch = [
        face.at(s - 0.1 + (wide + 0.2) * t, z + tall + 0.05 + 0.16 * math.sin(math.pi * t))
        for t in np.linspace(0, 1, 9)
    ]
    crown = [
        face.at(s - 0.18 + (wide + 0.36) * t, z + tall + 0.32 + 0.18 * math.sin(math.pi * t))
        for t in np.linspace(1, 0, 9)
    ]
    p.polygon(arch + crown, face.tone(shade(head, 1.18)))
    _ledge(p, face, s - 0.12, s + wide + 0.12, z - 0.02, 0.1, 0.12, CHEM_DRESSING)


def _chem_door(
    p: Painter, face: Face, s: float, wide: float, tall: float, colour: RGB = CHEM_DOOR
) -> None:
    """A pair of ledged and braced doors under a timber lintel."""
    _pane(p, face, s - 0.1, s + wide + 0.1, 0, tall + 0.12, CHEM_DARK)
    for k in (0, 1):
        a, b = s + wide * k / 2 + 0.03, s + wide * (k + 1) / 2 - 0.03
        _pane(p, face, a, b, 0.02, tall, colour)
        for zz in (0.45, tall / 2, tall - 0.4):
            _rod(p, face, (a, zz), (b, zz), 0.1, shade(colour, 0.75))
        _rod(p, face, (a + 0.05, 0.5), (b - 0.05, tall / 2 - 0.05), 0.08, shade(colour, 0.8))
        for ss in np.arange(a + 0.2, b, 0.2):
            _rod(p, face, (ss, 0.05), (ss, tall - 0.05), 0.02, shade(colour, 0.86))
    _pane(p, face, s - 0.2, s + wide + 0.2, tall + 0.12, tall + 0.36, CHEM_TIMBER)


def _chem_furnace_door(p: Painter, face: Face, s: float, z: float, glow: bool) -> None:
    """A small arched cast-iron furnace door in a brick jamb, glowing round its edge if `glow`."""
    wide, tall = 0.7, 0.8
    _pane(p, face, s - 0.1, s + wide + 0.1, z - 0.1, z + tall + 0.15, shade(CHEM_BRICK_DARK, 0.8))
    _pane(p, face, s, s + wide, z, z + tall, CHEM_IRON)
    if glow:
        _pane(p, face, s + 0.04, s + wide - 0.04, z, z + 0.12, CHEM_GLOW)
    for t in (0.3, 0.7):
        _rod(p, face, (s, z + tall * t), (s + wide, z + tall * t), 0.06, shade(CHEM_IRON, 1.6))
    _rod(p, face, (s + wide - 0.1, z + 0.35), (s + wide + 0.05, z + 0.35), 0.06, (120, 118, 116))


def _chem_shed(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    rise: float,
    rng: random.Random,
    decorate: Callable[[Face, Face], None],
    wall: RGB = CHEM_BRICK,
    roof: RGB = CHEM_SLATE,
    butt: bool = False,
) -> None:
    """A brick shed from `u` to `v`, its ridge along u, its gable end on the shaded side, under a
    slate roof `rise` over its eaves `high` up. `decorate` dresses its lit wall and gable. With
    `butt` its far gable is a party wall against a taller building, its roof ending flush there."""
    (u0, u1), (v0, v1) = u, v
    long, deep = u1 - u0, v1 - v0
    eave, over = 0.4, 0.3
    far = 0.0 if butt else over
    k = rise / (deep / 2)
    span = deep / 2 + eave
    ze = high - eave * k
    run = long + over + far
    top = ((0.0, span), (run, span))
    back = Slope((u1 + far, v1 + eave, ze), (-1, 0), (0, -1), k, run, top)
    _roof_plane(p, f, back, shade(roof, 0.74), "slate", rng)
    lit, end = Face(f, u0, v0, True), Face(f, u1, v0, False)
    p.polygon([lit.at(0, 0), lit.at(long, 0), lit.at(long, high), lit.at(0, high)], wall)
    gable = [(0, 0), (deep, 0), (deep, high), (deep / 2, high + rise), (0, high)]
    p.polygon([end.at(s, z) for s, z in gable], end.tone(wall))
    _brickwork(p, Wall(lit, long, high), 0.0, high, wall, rng)
    _brickwork(p, Wall(end, deep, high, high + rise), 0.0, high + rise, wall, rng)
    for face, length in ((lit, long), (end, deep)):
        _pane(p, face, 0, length, 0, 0.6, CHEM_BRICK_DARK)
        _ledge(p, face, 0, length, 0.62, 0.06, 0.08, CHEM_DRESSING)
    decorate(lit, end)
    _chem_soot(p, lit, long, high, rng)
    _shadow(p, lit, 0, long, high - 0.5, high, 0.35)
    front = Slope((u0 - over, v0 - eave, ze), (1, 0), (0, 1), k, run, top)
    _roof_plane(p, f, front, shade(roof, 1.04), "slate", rng)
    _caps(p, f, front, shade(roof, 0.86))
    if not butt:
        verge = [(u1 + over, v0 - eave, ze), (u1 + over, (v0 + v1) / 2, high + rise)]
        verge.append((u1 + over, v1 + eave, ze))
        _line3(p, f, verge, 0.14, shade(roof, 0.6))


def _chem_soot(p: Painter, face: Face, long: float, high: float, rng: random.Random) -> None:
    """Soot run down a wall from its eaves in streaks."""
    for _ in range(int(long / 1.6)):
        s = rng.uniform(0.2, long - 0.4)
        reach = rng.uniform(0.8, 2.2)
        _shadow(p, face, s, s + rng.uniform(0.2, 0.6), high - reach, high, rng.uniform(0.08, 0.18))


def _chem_flue(p: Painter, f: Frame, u: float, v: float, z: float, tall: float) -> Vec:
    """A riveted iron flue pipe standing out of a roof at (u, v, z), with a conical hat."""
    _cylinder(p, f, (u, v, z), (u, v, z + tall), 0.28, CHEM_IRON, cap=CHEM_DARK, steps=12)
    for zz in np.arange(z + 0.8, z + tall, 0.9):
        _turned3(p, f, (u, v, zz), [(0.0, 0.3), (0.08, 0.3)], shade(CHEM_IRON, 0.8))
    _turned3(p, f, (u, v, z + tall + 0.3), [(0.0, 0.5), (0.35, 0.05)], shade(CHEM_IRON, 1.15))
    for t in (0.5, 2.6, 4.6):
        _rod3(
            p,
            f,
            (u + 0.3 * math.cos(t), v + 0.3 * math.sin(t), z + tall),
            (u + 0.3 * math.cos(t), v + 0.3 * math.sin(t), z + tall + 0.3),
            0.05,
            CHEM_IRON,
        )
    return u, v, z + tall + 0.6


def _chem_furnace_house(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    rise: float,
    rng: random.Random,
    butt: bool = False,
) -> list[Vec]:
    """The salt-cake furnace house: a long brick shed under slate, a row of small iron furnace
    doors low along its lit wall under its windows, one glowing, cart doors in its gable and
    two iron flues smoking through its roof; with `butt` its far gable a party wall against the
    chamber house. Returns the mouths of the flues."""
    (u0, u1), (v0, v1) = u, v
    long, deep = u1 - u0, v1 - v0
    bays = max(2, round(long / 2.6))
    step = long / bays

    def dress(lit: Face, end: Face) -> None:
        for k in range(bays):
            s = step * k + step / 2
            _chem_window(p, lit, s - 0.55, high - 2.6, 1.1, 1.7)
            if k < bays - 1:
                _chem_furnace_door(p, lit, s - 0.35, 0.7, k % 3 == 1)
            else:
                _chem_door(p, lit, s - 0.85, 1.7, 2.7)
        _chem_door(p, end, deep / 2 - 1.2, 2.4, 3.0)
        _chem_window(p, end, deep / 2 - 0.5, high + 0.2, 1.0, 1.0)

    _chem_shed(p, f, u, v, high, rise, rng, dress, butt=butt)
    mid = (v0 + v1) / 2
    ridge = high + rise
    return [
        _chem_flue(p, f, u0 + long * t, mid + 0.6, ridge - 0.6 * rise / (deep / 2), 2.4)
        for t in (0.3, 0.72)
    ]


# The lead-chamber house: tarred boards on brick piers.


def _chem_boards(
    p: Painter, wall: Wall, z0: float, colour: RGB, rng: random.Random, every: float = 0.3
) -> None:
    """Upright tarred boards over a wall from `z0` to its top, each a touch lighter or darker,
    weathered grey in places."""
    s = 0.0
    while s < wall.width - 0.05:
        top = wall.top(s + every / 2) - 0.02
        if top > z0 + 0.1:
            tone = rng.choice((0.9, 0.96, 1.0, 1.06, 1.14))
            if rng.random() < 0.12:
                tone = 1.35
            _pane(
                p, wall.face, s + 0.02, min(s + every, wall.width) - 0.02, z0, top, colour, k=tone
            )
        s += every
    for t in np.arange(every, wall.width - 0.02, every):
        top = wall.top(t)
        if top > z0 + 0.1:
            _rod(p, wall.face, (t, z0), (t, top), 0.04, shade(colour, 0.62))


def _chem_louvre(p: Painter, face: Face, s: float, z: float, wide: float, tall: float) -> None:
    """A louvred opening of slanted boards that lets the fumes out."""
    _pane(p, face, s - 0.08, s + wide + 0.08, z - 0.08, z + tall + 0.08, CHEM_TIMBER, k=0.7)
    _pane(p, face, s, s + wide, z, z + tall, CHEM_DARK)
    for zz in np.arange(z + 0.12, z + tall, 0.2):
        _rod(p, face, (s, zz), (s + wide, zz), 0.08, shade(CHEM_TIMBER, 0.95))


def _chem_chamber_house(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    pier: float,
    high: float,
    rise: float,
    rng: random.Random,
) -> None:
    """The lead-chamber house, where sulphuric acid is made: a tall shed of tarred boards with
    louvres under its eaves, standing on brick piers over a dark undercroft where the lead
    chambers' floors show, under a low slate roof; a timber stair up its gable to a door."""
    (u0, u1), (v0, v1) = u, v
    long, deep = u1 - u0, v1 - v0
    eave, over = 0.45, 0.35
    k = rise / (deep / 2)
    span = deep / 2 + eave
    ze = high - eave * k
    top = ((0.0, span), (long + 2 * over, span))
    back = Slope((u1 + over, v1 + eave, ze), (-1, 0), (0, -1), k, long + 2 * over, top)
    _roof_plane(p, f, back, shade(CHEM_SLATE, 0.7), "slate", rng)
    lit, end = Face(f, u0, v0, True), Face(f, u1, v0, False)
    for face, length in ((lit, long), (end, deep)):
        _pane(p, face, 0, length, 0, pier, CHEM_DARK)
        _pane(p, face, 0, length, pier - 0.55, pier - 0.05, CHEM_LEAD_DARK, o=-0.8)
        _pane(p, face, 0, length, 0, 0.25, shade(CHEM_DARK, 1.6), o=-0.3)
    gable = [(0, pier), (deep, pier), (deep, high), (deep / 2, high + rise), (0, high)]
    p.polygon([lit.at(0, pier), lit.at(long, pier), lit.at(long, high), lit.at(0, high)], CHEM_TAR)
    p.polygon([end.at(s, z) for s, z in gable], end.tone(CHEM_TAR))
    _chem_boards(p, Wall(lit, long, high), pier + 0.35, CHEM_TAR, rng)
    _chem_boards(p, Wall(end, deep, high, high + rise), pier + 0.35, CHEM_TAR, rng)
    for face, length in ((lit, long), (end, deep)):
        _pane(p, face, 0, length, pier, pier + 0.35, CHEM_IRON, k=1.3)
        _rod(p, face, (0, pier + 0.35), (length, pier + 0.35), 0.06, shade(CHEM_IRON, 1.8))
    piers = max(2, round(long / 2.9))
    for n in range(piers + 1):
        s = long * n / piers
        _chem_box(
            p,
            f,
            (max(u0, u0 + s - 0.35), u0 + s + 0.35),
            (v0 - 0.15, v0 + 0.55),
            (0, pier),
            CHEM_BRICK,
            shade(CHEM_BRICK, 1.1),
        )
    for n in range(1, max(2, round(deep / 2.9))):
        s = deep * n / max(2, round(deep / 2.9))
        _chem_box(
            p,
            f,
            (u1 - 0.55, u1 + 0.15),
            (v0 + s - 0.35, v0 + s + 0.35),
            (0, pier),
            CHEM_BRICK,
            shade(CHEM_BRICK, 1.1),
        )
    bays = max(2, round(long / 2.9))
    for n in range(bays):
        s = long * (n + 0.5) / bays
        _chem_louvre(p, lit, s - 0.55, high - 1.5, 1.1, 0.9)
        _rod(p, lit, (long * n / bays, pier + 0.4), (long * n / bays, high), 0.12, CHEM_TAR, 0.04)
    _chem_louvre(p, end, deep / 2 - 0.6, high + 0.1, 1.2, min(1.0, rise - 0.4))
    _chem_louvre(p, end, deep * 0.25 - 0.5, high - 1.5, 1.0, 0.9)
    _chem_louvre(p, end, deep * 0.75 - 0.5, high - 1.5, 1.0, 0.9)
    _pane(p, end, deep * 0.32, deep * 0.32 + 1.0, pier + 0.4, pier + 2.3, CHEM_DOOR, k=0.8)
    _chem_stair(p, f, u1, v0 + deep * 0.32 - 0.2, pier + 0.35)
    _shadow(p, lit, 0, long, high - 0.6, high, 0.4)
    front = Slope((u0 - over, v0 - eave, ze), (1, 0), (0, 1), k, long + 2 * over, top)
    _roof_plane(p, f, front, shade(CHEM_SLATE, 0.98), "slate", rng)
    _caps(p, f, front, shade(CHEM_LEAD, 0.95))
    for end in (u0 - over, u1 + over):
        verge = [(end, v0 - eave, ze), (end, (v0 + v1) / 2, high + rise), (end, v1 + eave, ze)]
        _line3(p, f, verge, 0.14, shade(CHEM_SLATE, 0.6))


def _chem_stair(p: Painter, f: Frame, u: float, v: float, high: float) -> None:
    """A steep timber stair against a gable at `u`, climbing back from `v` - its run to a
    landing `high` up, with a handrail."""
    run = high * 1.1
    out = 0.9
    _chem_box(p, f, (u, u + out), (v - 0.1, v + 1.2), (high - 0.2, high), CHEM_TIMBER)
    for k in range(int(high / 0.25)):
        z = high - 0.25 * (k + 1)
        vv = v - run * (k + 1) / (high / 0.25)
        _chem_box(p, f, (u + 0.05, u + out - 0.05), (vv, vv + 0.28), (z, z + 0.06), CHEM_TIMBER)
    for o in (0.08, out - 0.08):
        _rod3(p, f, (u + o, v - run, 0), (u + o, v, high), 0.1, shade(CHEM_TIMBER, 0.75))
    _rod3(p, f, (u + out, v - run, 1.0), (u + out, v, high + 1.0), 0.06, CHEM_TIMBER)
    _rod3(p, f, (u + out, v, high + 1.0), (u + out, v + 1.2, high + 1.0), 0.06, CHEM_TIMBER)
    for vv in (v - run, v - run / 2, v, v + 1.2):
        z = max(0.0, high * (1 - (v - vv) / run)) if vv <= v else high
        _rod3(p, f, (u + out, vv, z), (u + out, vv, z + 1.0), 0.06, CHEM_TIMBER)


# The absorption towers.


def _chem_tower(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    side: float,
    tall: float,
    rng: random.Random,
    brick: bool = False,
) -> Vec:
    """An absorption tower, square and slender, `side` metres a side and `tall` high on (u, v):
    a brick foot with an arched acid outlet, a shaft of lead sheet (or of acid-proof brick)
    bound with iron bands at every course of plates and iron angles at its corners, stained
    yellow-green under its top, a timber gallery round its head with a railing and a lead cistern
    under a little pyramid roof on it, and an iron ladder up its lit side. Returns where its
    cistern's pipe leaves it."""
    h = side / 2
    foot = 3.2
    gallery = tall - 3.0
    _chem_box(
        p, f, (u - h - 0.35, u + h + 0.35), (v - h - 0.35, v + h + 0.35), (0, foot), CHEM_BRICK_DARK
    )
    _chem_box(
        p,
        f,
        (u - h - 0.45, u + h + 0.45),
        (v - h - 0.45, v + h + 0.45),
        (foot - 0.25, foot),
        CHEM_DRESSING,
        shade(CHEM_DRESSING, 1.06),
    )
    plinth = Face(f, u - h - 0.35, v - h - 0.35, True)
    _brickwork(p, Wall(plinth, side + 0.7, foot - 0.25), 0.0, foot - 0.25, CHEM_BRICK_DARK, rng)
    _pane(p, plinth, h - 0.15, h + 0.75, 0, 1.2, CHEM_DARK)
    _pane(p, plinth, h - 0.05, h + 0.65, 0.05, 0.3, CHEM_STAIN, k=0.8)
    shaft = CHEM_BRICK if brick else CHEM_LEAD
    lit, right = _hall(p, f, (u - h, u + h, v - h, v + h), foot, gallery, shaft, None)
    for face in (lit, right):
        if brick:
            _brickwork(p, Wall(face, side, gallery), foot, gallery, shaft, rng)
        else:
            for s in (side / 3, 2 * side / 3):
                _rod(p, face, (s, foot), (s, gallery), 0.07, shade(shaft, 1.1))
                _rod(p, face, (s + 0.06, foot), (s + 0.06, gallery), 0.03, shade(shaft, 0.86))
            for _ in range(4):
                s, z = rng.uniform(0.1, side - 0.8), rng.uniform(foot, gallery - 2.0)
                _pane(
                    p,
                    face,
                    s,
                    s + rng.uniform(0.4, 0.8),
                    z,
                    z + rng.uniform(0.8, 2.0),
                    shaft,
                    k=1.06,
                )
        for z in np.arange(foot + 1.8, gallery - 0.4, 2.3):
            _rod(p, face, (0, z), (side, z), 0.2, CHEM_IRON, 0.03)
            _rod(p, face, (0, z + 0.09), (side, z + 0.09), 0.04, shade(CHEM_IRON, 2.2), 0.04)
        for _ in range(2):
            s = rng.uniform(0.2, side - 0.4)
            reach = rng.uniform(2.0, 4.5)
            p.glaze(
                [
                    face.at(s, gallery),
                    face.at(s + 0.35, gallery),
                    face.at(s + 0.25, gallery - reach),
                    face.at(s + 0.1, gallery - reach),
                ],
                CHEM_STAIN,
                0.2,
            )
        _rod(p, face, (0.06, foot), (0.06, gallery), 0.16, CHEM_IRON, 0.05)
    _rod(p, right, (side - 0.06, foot), (side - 0.06, gallery), 0.16, CHEM_IRON, 0.05)
    _shadow(p, right, 0, side, foot, gallery, 0.12)
    _chem_ladder(p, f, u - h + side * 0.3, v - h - 0.3, 0.0, gallery + 1.0)
    g = h + 0.55
    _chem_box(p, f, (u - g, u + g), (v - g, v + g), (gallery, gallery + 0.25), CHEM_TIMBER)
    for a, b in (((u - g, v + g), (u + g, v + g)), ((u - g, v - g), (u - g, v + g))):
        _chem_rail(p, f, a, b, gallery + 0.25)
    c = h * 0.82
    hut = gallery + 0.25
    lit2, _ = _hall(p, f, (u - c, u + c, v - c, v + c), hut, hut + 1.5, CHEM_TAR, None)
    _chem_boards(p, Wall(lit2, 2 * c, hut + 1.5), hut, CHEM_TAR, rng, 0.26)
    _chem_boards(p, Wall(Face(f, u + c, v - c, False), 2 * c, hut + 1.5), hut, CHEM_TAR, rng, 0.26)
    _pane(p, lit2, c * 0.6, c * 1.3, hut + 0.1, hut + 1.15, CHEM_DARK)
    roof = [
        (u - c - 0.25, v - c - 0.25, hut + 1.5),
        (u + c + 0.25, v - c - 0.25, hut + 1.5),
        (u + c + 0.25, v + c + 0.25, hut + 1.5),
        (u - c - 0.25, v + c + 0.25, hut + 1.5),
    ]
    apex = (u, v, hut + 1.5 + c * 0.9)
    for a, b in ((3, 0), (0, 1), (1, 2)):
        _face(p, f, [roof[a], roof[b], apex], CHEM_LEAD, 0.7)
    _cylinder(p, f, apex, _plus3(apex, 0, 0, 0.7), 0.1, CHEM_LEAD_DARK, cap=CHEM_DARK, steps=8)
    for a, b in (((u - g, v - g), (u + g, v - g)), ((u + g, v - g), (u + g, v + g))):
        _chem_rail(p, f, a, b, gallery + 0.25)
    return u - h, v, gallery + 1.0


def _plus3(q: Vec, du: float, dv: float, dz: float) -> Vec:
    return q[0] + du, q[1] + dv, q[2] + dz


def _chem_rail(
    p: Painter, f: Frame, a: tuple[float, float], b: tuple[float, float], z: float
) -> None:
    """A gallery railing of iron posts and two rails from `a` to `b` on the ground plan, `z` up."""
    (ua, va), (ub, vb) = a, b
    long = math.hypot(ub - ua, vb - va)
    posts = max(2, round(long / 1.2) + 1)
    for k in range(posts):
        t = k / (posts - 1)
        q = (ua + (ub - ua) * t, va + (vb - va) * t)
        _rod3(p, f, (*q, z), (*q, z + 1.0), 0.06, CHEM_IRON)
    for dz in (0.5, 1.0):
        _rod3(p, f, (ua, va, z + dz), (ub, vb, z + dz), 0.05, CHEM_IRON)


def _chem_ladder(p: Painter, f: Frame, u: float, v: float, z0: float, z1: float) -> None:
    """An iron ladder standing off a wall at (u, v) from `z0` up to `z1`, with hoops near its
    top."""
    for du in (0.0, 0.45):
        _rod3(p, f, (u + du, v, z0), (u + du, v, z1), 0.06, CHEM_IRON)
    for z in np.arange(z0 + 0.3, z1, 0.3):
        _rod3(p, f, (u, v, z), (u + 0.45, v, z), 0.035, shade(CHEM_IRON, 1.5))
    for z in np.arange(max(z0 + 2.4, z1 - 6.0), z1 - 0.8, 0.9):
        hoop = [
            (u + 0.225 + 0.4 * math.cos(t), v - 0.15 - 0.4 * math.sin(t), z)
            for t in np.linspace(0, math.pi, 7)
        ]
        _line3(p, f, hoop, 0.04, CHEM_IRON)


def _chem_gallery(
    p: Painter, f: Frame, u: tuple[float, float], v: float, z: float, pipes: int = 3
) -> None:
    """A gallery of pipes slung along u at `v`, `z` up, between the towers: a plank walk on iron
    brackets with a railing on its near side and lead and stoneware pipes laid along it."""
    u0, u1 = u
    _chem_box(
        p, f, (u0, u1), (v - 0.6, v + 0.6), (z - 0.18, z), CHEM_TIMBER, shade(CHEM_TIMBER, 1.1)
    )
    lit = Face(f, u0, v - 0.6, True)
    for a in np.arange(0.4, u1 - u0, 1.5):
        _rod(p, lit, (a, z - 0.9), (a + 0.6, z - 0.18), 0.07, CHEM_IRON)
    colours = (CHEM_LEAD, CHEM_STONEWARE, CHEM_LEAD_DARK)
    for k in range(pipes):
        off = 0.38 - 0.34 * k
        r = 0.16 if k != 1 else 0.13
        _chem_pipe(p, f, [(u0, v + off, z + r), (u1, v + off, z + r)], r, colours[k % 3])
    _chem_rail(p, f, (u0, v - 0.6), (u1, v - 0.6), z)


# The chimney.


def _chem_chimney(
    p: Painter, f: Frame, u: float, v: float, tall: float, base: float, rng: random.Random
) -> Vec:
    """The works' tall chimney on (u, v): a square pedestal of dark brick `base` a side with a
    sunk panel on each face, a stone plinth and cornice, and on it a tapering octagonal shaft of
    brick hooped with iron, banded in buff brick and blackened by soot under an oversailing
    crown. Returns its mouth."""
    h = base / 2
    ped = base * 1.7
    _chem_box(
        p, f, (u - h - 0.25, u + h + 0.25), (v - h - 0.25, v + h + 0.25), (0, 0.6), CHEM_DRESSING
    )
    lit, right = _hall(p, f, (u - h, u + h, v - h, v + h), 0.6, ped, CHEM_BRICK_DARK, None)
    for face in (lit, right):
        _brickwork(p, Wall(face, base, ped), 0.6, ped, CHEM_BRICK_DARK, rng)
        _pane(p, face, 0.4, base - 0.4, 1.2, ped - 0.7, shade(CHEM_BRICK_DARK, 0.82))
        _pane(p, face, 0.4, base - 0.4, ped - 0.78, ped - 0.7, shade(CHEM_BRICK_DARK, 0.6))
    _chem_box(
        p,
        f,
        (u - h - 0.3, u + h + 0.3),
        (v - h - 0.3, v + h + 0.3),
        (ped, ped + 0.5),
        CHEM_DRESSING,
        shade(CHEM_DRESSING, 1.05),
    )
    r0, r1 = h * 0.92, h * 0.58
    crown = tall - 1.8
    z0 = ped + 0.5

    def radius(z: float) -> float:
        return r0 + (r1 - r0) * (z - z0) / (crown - z0)

    bands = [z0 + (crown - z0) * t for t in (0.62, 0.86)]
    edges = sorted({z0, crown, *bands, *(b + 0.55 for b in bands), crown - 2.2})
    for za, zb in pairwise(edges):
        colour = CHEM_BRICK
        if any(b <= za < b + 0.55 for b in bands):
            colour = CHEM_BRICK_BUFF
        elif za >= crown - 2.2:
            colour = shade(CHEM_SOOT, 1.25)
        _cylinder(
            p, f, (u, v, za), (u, v, zb), radius(za), colour, r1=radius(zb), steps=8, gloss=0.08
        )
    front = np.linspace(-0.75 * math.pi, 0.25 * math.pi, 7)
    for z in np.arange(z0 + 2.0, crown - 0.4, 2.2):
        r = radius(z) + 0.03
        hoop = [(u + r * math.cos(t), v + r * math.sin(t), z) for t in front]
        _line3(p, f, hoop, 0.08, CHEM_IRON)
    _turned3(
        p,
        f,
        (u, v, crown),
        [(0.0, r1), (0.45, r1 * 1.28), (1.3, r1 * 1.34), (1.8, r1 * 1.18)],
        CHEM_SOOT,
        CHEM_DARK,
    )
    _rod3(
        p,
        f,
        (u - r0 * 0.7, v - r0 * 0.7, 0.6),
        (u - r1 * 0.7, v - r1 * 0.7, crown),
        0.05,
        (176, 104, 60),
    )
    return u, v, tall + 0.2


# Tanks and pipes.


def _chem_rivets(p: Painter, f: Frame, points: list[Vec], colour: RGB) -> None:
    """A riveted seam: a dark lap with a lit edge along `points`."""
    _line3(p, f, points, 0.08, shade(colour, 0.66))
    _line3(p, f, [(q[0], q[1], q[2] + 0.06) for q in points], 0.03, shade(colour, 1.25))


def _chem_htank(
    p: Painter, f: Frame, u: float, v: float, long: float, r: float, rng: random.Random
) -> Vec:
    """A riveted iron tank lying along u from (u, v) on brick saddles, painted red oxide and
    rusting, ringed with riveted seams, a manhole on its top and its ladder. Returns the top of
    its manhole."""
    zc = 0.9 + r
    for a in (0.7, long - 0.7):
        _chem_box(
            p,
            f,
            (u + a - 0.4, u + a + 0.4),
            (v - r * 0.75, v + r * 0.75),
            (0, zc - r * 0.4),
            CHEM_BRICK,
        )
    _cylinder(
        p,
        f,
        (u, v, zc),
        (u + long, v, zc),
        r,
        CHEM_OXIDE,
        cap=shade(CHEM_OXIDE, 0.95),
        steps=18,
        gloss=0.1,
    )
    front = np.linspace(math.radians(40), math.radians(230), 9)
    for a in np.arange(1.2, long, 1.25):
        ring = [(u + a, v + r * 1.01 * math.cos(t), zc + r * 1.01 * math.sin(t)) for t in front]
        _chem_rivets(p, f, ring, CHEM_OXIDE)
    _chem_rivets(
        p,
        f,
        [(u, v - r * 0.38, zc + r * 0.93), (u + long, v - r * 0.38, zc + r * 0.93)],
        CHEM_OXIDE,
    )
    for _ in range(4):
        a = rng.uniform(0.4, long - 0.6)
        p.glaze(
            [
                f.at(u + a, v - r * 0.7, zc + r * 0.7),
                f.at(u + a + 0.3, v - r * 0.7, zc + r * 0.7),
                f.at(u + a + 0.25, v - r, zc - r * 0.2),
                f.at(u + a + 0.05, v - r, zc - r * 0.2),
            ],
            CHEM_RUST,
            0.5,
        )
    top = (u + long * 0.6, v, zc + r)
    _turned3(p, f, top, [(0.0, 0.42), (0.25, 0.42), (0.3, 0.3)], shade(CHEM_OXIDE, 0.9), CHEM_IRON)
    end = u + long
    for k in range(int((zc + r) / 0.3)):
        z = 0.3 * (k + 1)
        _rod3(p, f, (end + 0.25, v - 0.45, z), (end + 0.25, v + 0.0, z), 0.035, CHEM_IRON)
    for dv in (-0.45, 0.0):
        _rod3(p, f, (end + 0.25, v + dv, 0), (end + 0.05, v + dv, zc + r + 0.2), 0.06, CHEM_IRON)
    return top[0], top[1], top[2] + 0.3


def _chem_vtank(
    p: Painter, f: Frame, u: float, v: float, r: float, tall: float, colour: RGB
) -> Vec:
    """An upright riveted iron tank `r` round and `tall` high on a brick ring, its plates lapped
    in courses, under a shallow cone of a roof with a vent. Returns the top of the vent."""
    _turned3(p, f, (u, v, 0), [(0.0, r + 0.3), (0.6, r + 0.3)], CHEM_BRICK, CHEM_DRESSING)
    _turned3(p, f, (u, v, 0.6), [(0.0, r), (tall, r)], colour, colour)
    front = np.linspace(-0.75 * math.pi, 0.25 * math.pi, 11)
    for z in np.arange(1.6, 0.6 + tall - 0.3, 1.3):
        _chem_rivets(
            p,
            f,
            [(u + r * 1.01 * math.cos(t), v + r * 1.01 * math.sin(t), z) for t in front],
            colour,
        )
    for t in (-0.55 * math.pi, -0.1 * math.pi):
        _chem_rivets(
            p,
            f,
            [
                (u + r * 1.01 * math.cos(t), v + r * 1.01 * math.sin(t), z)
                for z in (0.6, 0.6 + tall)
            ],
            colour,
        )
    roof = 0.6 + tall
    _turned3(
        p, f, (u, v, roof), [(0.0, r + 0.12), (r * 0.32, 0.35)], shade(colour, 0.82), CHEM_IRON
    )
    _cylinder(
        p, f, (u, v, roof + r * 0.32), (u, v, roof + r * 0.32 + 0.6), 0.18, CHEM_IRON, steps=10
    )
    t = -0.25 * math.pi
    for k in range(int(roof / 0.3)):
        z = 0.3 * (k + 1)
        a = (u + (r + 0.25) * math.cos(t - 0.12), v + (r + 0.25) * math.sin(t - 0.12), z)
        b = (u + (r + 0.25) * math.cos(t + 0.12), v + (r + 0.25) * math.sin(t + 0.12), z)
        _rod3(p, f, a, b, 0.035, CHEM_IRON)
    for dt in (-0.12, 0.12):
        x, y = u + (r + 0.25) * math.cos(t + dt), v + (r + 0.25) * math.sin(t + dt)
        _rod3(p, f, (x, y, 0), (x, y, roof + 0.3), 0.06, CHEM_IRON)
    return u, v, roof + r * 0.32 + 0.6


def _chem_pipe(p: Painter, f: Frame, points: list[Vec], r: float, colour: RGB) -> None:
    """A pipe `r` round along `points`, lit along its top, with a flange at every joint."""
    _line3(p, f, points, 2 * r, shade(colour, 0.78))
    _line3(p, f, [(q[0], q[1] - r * 0.25, q[2] + r * 0.45) for q in points], r * 0.9, colour)
    _line3(
        p,
        f,
        [(q[0], q[1] - r * 0.2, q[2] + r * 0.75) for q in points],
        r * 0.35,
        shade(colour, 1.3),
    )
    for a, b in pairwise(points):
        long = math.dist(a, b)
        for t in np.arange(1.8, long - 0.3, 1.8) / long if long > 2.1 else []:
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
            d = (
                (b[0] - a[0]) / long * 0.06,
                (b[1] - a[1]) / long * 0.06,
                (b[2] - a[2]) / long * 0.06,
            )
            _rod3(
                p,
                f,
                (q[0] - d[0], q[1] - d[1], q[2] - d[2]),
                (q[0] + d[0], q[1] + d[1], q[2] + d[2]),
                2.6 * r,
                shade(colour, 0.7),
            )


def _chem_trestles(
    p: Painter,
    f: Frame,
    a: tuple[float, float],
    b: tuple[float, float],
    z: float,
    pipes: list[tuple[float, float, RGB]],
    every: float = 3.2,
) -> None:
    """A run of pipes `z` up on timber trestles from `a` to `b` on the ground plan, straight
    along u or v: `pipes` (offset across, radius, colour), the far legs, the pipes and then the
    near legs."""
    (ua, va), (ub, vb) = a, b
    along_u = abs(ub - ua) >= abs(vb - va)
    long = abs(ub - ua) if along_u else abs(vb - va)
    count = max(2, round(long / every) + 1)
    wide = max(abs(o) for o, _, _ in pipes) + 0.4
    spots = [
        (ua + (ub - ua) * k / (count - 1), va + (vb - va) * k / (count - 1)) for k in range(count)
    ]

    def leg(q: tuple[float, float], side: float) -> None:
        u, v = q
        if along_u:
            foot, head = (u, v + side * (wide + 0.35), 0.0), (u, v + side * wide, z - 0.2)
        else:
            foot, head = (u - side * (wide + 0.35), v, 0.0), (u - side * wide, v, z - 0.2)
        _rod3(p, f, foot, head, 0.16, shade(CHEM_TIMBER, 0.8))

    for q in spots:
        leg(q, 1)
    for q in spots:
        u, v = q
        if along_u:
            _rod3(
                p,
                f,
                (u, v + wide + 0.1, z - 0.15),
                (u, v - wide - 0.1, z - 0.15),
                0.18,
                CHEM_TIMBER,
            )
        else:
            _rod3(
                p,
                f,
                (u - wide - 0.1, v, z - 0.15),
                (u + wide + 0.1, v, z - 0.15),
                0.18,
                CHEM_TIMBER,
            )
    order = sorted(pipes, key=lambda pipe: -pipe[0] if along_u else pipe[0])
    for offset, r, colour in order:
        if along_u:
            run = [(ua, va + offset, z + r - 0.05), (ub, vb + offset, z + r - 0.05)]
        else:
            run = [(ua - offset, va, z + r - 0.05), (ub - offset, vb, z + r - 0.05)]
        _chem_pipe(p, f, run, r, colour)
    for q in spots:
        leg(q, -1)


# The tell: carboys of acid.


def _chem_carboy(p: Painter, f: Frame, u: float, v: float, z: float, crate: bool) -> None:
    """A green glass carboy of acid, 0.55 m across, in a wicker basket or a slatted crate packed
    with straw, its shoulder, neck and clay stopper showing."""
    if crate:
        _chem_box(
            p, f, (u - 0.3, u + 0.3), (v - 0.3, v + 0.3), (z, z + 0.56), CHEM_CRATE, CHEM_STRAW, 0.7
        )
        lit, right = Face(f, u - 0.3, v - 0.3, True), Face(f, u + 0.3, v - 0.3, False)
        for face in (lit, right):
            for zz in (z + 0.2, z + 0.38):
                _rod(p, face, (0.02, zz), (0.58, zz), 0.035, shade(CHEM_CRATE, 0.6))
        foot = z + 0.56
        for t in (0.6, 2.2, 3.8, 5.2):
            x, y = f.at(u + 0.24 * math.cos(t), v + 0.24 * math.sin(t), foot + 0.03)
            p.blob(x - 0.1 * M, y - 0.06 * M, x + 0.1 * M, y + 0.04 * M, shade(CHEM_STRAW, 1.08))
    else:
        _cylinder(
            p, f, (u, v, z), (u, v, z + 0.48), 0.28, CHEM_WICKER, r1=0.3, cap=CHEM_STRAW, steps=10
        )
        front = np.linspace(-0.75 * math.pi, 0.25 * math.pi, 6)
        for zz in (z + 0.14, z + 0.32):
            r = 0.285 + (zz - z) * 0.04
            _line3(
                p,
                f,
                [(u + r * math.cos(t), v + r * math.sin(t), zz) for t in front],
                0.04,
                shade(CHEM_WICKER, 0.66),
            )
        foot = z + 0.48
    _turned3(
        p, f, (u, v, foot), [(0.0, 0.25), (0.08, 0.24), (0.16, 0.17), (0.22, 0.08)], CHEM_GLASS
    )
    _cylinder(p, f, (u, v, foot + 0.2), (u, v, foot + 0.33), 0.06, shade(CHEM_GLASS, 0.9), steps=8)
    _cylinder(
        p, f, (u, v, foot + 0.33), (u, v, foot + 0.38), 0.075, CHEM_CLAY, cap=CHEM_CLAY, steps=8
    )
    x, y = f.at(u - 0.1, v - 0.06, foot + 0.12)
    p.blob(x - 0.06 * M, y - 0.05 * M, x + 0.04 * M, y + 0.03 * M, CHEM_GLINT)


def _chem_carboys(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    cols: int,
    rows: int,
    layers: tuple[int, ...],
    rng: random.Random,
    crates: float = 0.5,
) -> None:
    """A stack of carboys at the loading bay from (u, v): `cols` along u, `rows` back along v,
    `layers[row]` high in each row from the back, crated or in baskets by chance."""
    spots = []
    for row in range(rows):
        high = layers[min(row, len(layers) - 1)]
        for col in range(cols):
            if rng.random() < 0.08 and row == rows - 1:
                continue
            for layer in range(high):
                crate = layer < high - 1 or rng.random() < crates
                q = (
                    u + col * 0.66 + rng.uniform(-0.04, 0.04),
                    v + (rows - 1 - row) * 0.66,
                    layer * 0.57,
                )
                spots.append((q[0] - q[1] + q[2] * 1.2, q, crate or layer > 0))
    for _, (cu, cv, cz), crate in sorted(spots):
        _chem_carboy(p, f, cu, cv, cz, crate)


# People, carts and wagons.


def _chem_man(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB = CHEM_SHIRT,
    legs: RGB = CHEM_MOLESKIN,
    pose: str = "stand",
) -> None:
    """A works hand 1.75 m tall at (u, v): moleskin trousers, shirt sleeves under a dark
    waistcoat and a flat cap; standing, leaning on a shovel, or carrying a carboy before him."""
    x, y = f.at(u, v)
    p.blob(x - 0.35 * M, y - 0.12 * M, x + 0.5 * M, y + 0.14 * M, (40, 36, 34), 90)
    for dx, k in ((-0.1, 0.85), (0.1, 0.7)):
        _bar(p, (x + dx * M, y), (x + dx * M, y - 0.85 * M), 0.17 * M, shade(legs, k))
    torso = [(-0.22, 0.82), (0.22, 0.82), (0.2, 1.46), (-0.2, 1.46)]
    p.polygon([(x + a * M, y - b * M) for a, b in torso], coat)
    vest = [(-0.14, 0.86), (0.18, 0.86), (0.16, 1.42), (-0.12, 1.42)]
    p.polygon([(x + a * M, y - b * M) for a, b in vest], (60, 54, 56))
    if pose == "shovel":
        _bar(p, (x - 0.5 * M, y + 0.1 * M), (x + 0.45 * M, y - 1.5 * M), 0.07 * M, CHEM_TIMBER)
        p.polygon(
            [
                (x - 0.62 * M, y + 0.02 * M),
                (x - 0.38 * M, y - 0.02 * M),
                (x - 0.42 * M, y + 0.26 * M),
                (x - 0.66 * M, y + 0.22 * M),
            ],
            (120, 120, 124),
        )
        _bar(p, (x - 0.24 * M, y - 1.4 * M), (x + 0.2 * M, y - 1.0 * M), 0.12 * M, coat)
        _bar(
            p, (x + 0.24 * M, y - 1.4 * M), (x + 0.36 * M, y - 1.3 * M), 0.12 * M, shade(coat, 0.8)
        )
    elif pose == "carry":
        _bar(p, (x - 0.24 * M, y - 1.42 * M), (x - 0.3 * M, y - 1.0 * M), 0.12 * M, coat)
        _bar(
            p, (x + 0.24 * M, y - 1.42 * M), (x + 0.3 * M, y - 1.0 * M), 0.12 * M, shade(coat, 0.8)
        )
        p.blob(x - 0.3 * M, y - 1.2 * M, x + 0.3 * M, y - 0.62 * M, CHEM_WICKER)
        p.blob(x - 0.24 * M, y - 1.42 * M, x + 0.24 * M, y - 1.08 * M, CHEM_GLASS)
        p.blob(x - 0.15 * M, y - 1.38 * M, x - 0.03 * M, y - 1.28 * M, CHEM_GLINT)
    else:
        _bar(p, (x - 0.24 * M, y - 1.42 * M), (x - 0.27 * M, y - 0.88 * M), 0.12 * M, coat)
        _bar(
            p,
            (x + 0.24 * M, y - 1.42 * M),
            (x + 0.27 * M, y - 0.88 * M),
            0.12 * M,
            shade(coat, 0.8),
        )
    p.blob(x - 0.12 * M, y - 1.74 * M, x + 0.12 * M, y - 1.46 * M, CHEM_SKIN)
    p.polygon(
        [
            (x - 0.15 * M, y - 1.66 * M),
            (x + 0.2 * M, y - 1.64 * M),
            (x + 0.14 * M, y - 1.78 * M),
            (x - 0.13 * M, y - 1.8 * M),
        ],
        CHEM_CAP,
    )


def _chem_dray(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A works dray standing along u at (u, v) loaded with carboys in crates and baskets, a
    heavy horse in its shafts."""
    at = _straight(u, v)
    for a in (0.7, 2.6):
        _lux_wheel(p, f, at, a, -0.72, 0.5, CHEM_DRAY)
    _block(p, f, at, (0.0, 3.3), (-0.72, 0.72), (0.85, 1.0), CHEM_DRAY, shade(CHEM_DRAY, 1.25), 0.7)
    _block(p, f, at, (0.0, 3.3), (0.62, 0.72), (1.0, 1.3), CHEM_DRAY, None, 0.7)
    spots = [(0.45 + 0.68 * k, s) for s in (0.33, -0.33) for k in range(4)]
    for k, (a, s) in enumerate(spots):
        if k == 7:
            continue
        cu, cv, cz = at(a, s, 1.0)
        _chem_carboy(p, f, cu, cv, cz, rng.random() < 0.5)
    _block(p, f, at, (0.0, 3.3), (-0.72, -0.62), (1.0, 1.3), CHEM_DRAY, None, 0.7)
    for side in (-0.45, 0.45):
        _rod3(p, f, at(3.3, side, 1.0), at(5.5, side * 0.8, 1.25), 0.08, (70, 56, 44))
    _lux_horse(p, f, _straight(u + 4.8, v), (96, 66, 44), (36, 30, 26))
    for a in (0.7, 2.6):
        _lux_wheel(p, f, at, a, 0.72, 0.5, CHEM_DRAY)


def _chem_wagon(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A low-sided railway wagon along u at (u, v), 5.6 m long, loaded with crated carboys."""
    long = 5.6
    at = _straight(u, v)
    _block(p, f, at, (0.4, long - 0.4), (-0.9, 0.9), (0.45, 0.95), CHEM_IRON, None, 0.7)
    side = Face(f, u, v - 1.25, True)
    for a in (1.3, long - 1.3):
        cx, cy = side.at(a, 0.5)
        q = 0.46 * M
        p.ellipse(cx - q, cy - q, cx + q, cy + q, (44, 42, 42))
        p.ellipse(cx - q * 0.55, cy - q * 0.55, cx + q * 0.55, cy + q * 0.55, (78, 74, 70))
    _block(
        p, f, at, (0.0, long), (-1.25, 1.25), (0.95, 1.15), CHEM_WAGON, shade(CHEM_WAGON, 1.2), 0.7
    )
    _block(p, f, at, (0.0, long), (1.12, 1.25), (1.15, 1.7), CHEM_WAGON, None, 0.7)
    _block(p, f, at, (0.0, 0.13), (-1.25, 1.25), (1.15, 1.7), CHEM_WAGON, None, 0.7)
    for k in range(7):
        for s in (0.75, 0.0, -0.75):
            a = 0.5 + k * 0.68
            cu, cv, cz = at(a, s, 1.15)
            _chem_carboy(p, f, cu, cv, cz, True)
    _block(p, f, at, (0.0, long), (-1.25, -1.12), (1.15, 1.7), CHEM_WAGON, None, 0.7)
    _block(p, f, at, (long - 0.13, long), (-1.25, 1.25), (1.15, 1.7), CHEM_WAGON, None, 0.7)
    lit = Face(f, u, v - 1.25, True)
    for a in (0.1, long / 2, long - 0.1):
        _rod(p, lit, (a, 0.95), (a, 1.7), 0.1, CHEM_IRON)
    _pane(p, lit, 0.4, 1.4, 1.3, 1.5, CHEM_SALT)


def _chem_siding(p: Painter, f: Frame, u0: float, u1: float, v: float) -> None:
    """A short siding along u at `v` from `u0` to `u1`: sleepers and two rails on cinders."""
    lay_ground(
        p,
        f,
        [(u0, v - 1.7), (u1, v - 1.7), (u1, v + 1.7), (u0, v + 1.7)],
        "cinders",
        fray=0.5,
        seed=8,
    )
    for a in np.arange(u0 + 0.35, u1 - 0.1, 0.7):
        _flat(
            p,
            f,
            [
                (a - 0.13, v - 1.3, 0.04),
                (a + 0.13, v - 1.3, 0.04),
                (a + 0.13, v + 1.3, 0.04),
                (a - 0.13, v + 1.3, 0.04),
            ],
            (88, 68, 52),
        )
    for s in (0.72, -0.72):
        _rod3(p, f, (u0, v + s, 0.06), (u1, v + s, 0.06), 0.12, (92, 92, 96))
        _rod3(p, f, (u0, v + s, 0.14), (u1, v + s, 0.14), 0.07, (168, 170, 176))
    _chem_box(p, f, (u1 - 0.3, u1), (v - 1.1, v + 1.1), (0, 1.1), CHEM_TIMBER)
    for s in (-0.72, 0.72):
        _chem_box(p, f, (u1 - 0.5, u1 - 0.3), (v + s - 0.18, v + s + 0.18), (0.7, 0.95), CHEM_IRON)


# Lime kilns.


def _chem_lime_kilns(
    p: Painter, f: Frame, u: float, v: float, count: int, rng: random.Random
) -> list[Vec]:
    """A bank of `count` lime kilns of grey rubble stone from (u, v), its walls battered, an arched
    draw eye at the foot of each kiln with lime spilt white before it, the kiln pots open on its
    top smoking pale and a timber tramway climbing to them from the back. Returns the mouths of
    the pots."""
    long, deep, high = 4.6 * count, 5.4, 6.2
    _chem_frustum(p, f, (u, u + long), (v, v + deep), [(0.0, 0.0), (0.55, high)], CHEM_STONE)
    lit = Face(f, u + 0.3, v + 0.28, True)
    right = Face(f, u + long - 0.28, v + 0.3, False)
    for face, length in ((lit, long - 0.6), (right, deep - 0.6)):
        for z in np.arange(0.5, high - 0.3, 0.5):
            _rod(p, face, (0.05, z), (length - 0.05, z), 0.04, shade(CHEM_STONE, 0.72))
        for _ in range(int(length * high / 1.6)):
            s, z = rng.uniform(0.1, length - 0.7), rng.uniform(0.1, high - 0.6)
            _pane(
                p,
                face,
                s,
                s + rng.uniform(0.3, 0.6),
                z,
                z + 0.4,
                CHEM_STONE,
                k=rng.choice((0.86, 0.92, 1.08)),
            )
    mouths = []
    for k in range(count):
        s = 4.6 * k + 2.3 - 0.3
        outline = [lit.at(s - 0.85, 0)]
        outline += [
            lit.at(s + 0.85 * math.cos(t), 1.9 + 0.85 * math.sin(t))
            for t in np.linspace(math.pi, 0, 9)
        ]
        outline.append(lit.at(s + 0.85, 0))
        p.polygon(outline, CHEM_DARK)
        arch = [
            lit.at(s + 1.1 * math.cos(t), 1.9 + 1.1 * math.sin(t))
            for t in np.linspace(math.pi, 0, 9)
        ]
        arch += [
            lit.at(s + 0.85 * math.cos(t), 1.9 + 0.85 * math.sin(t))
            for t in np.linspace(0, math.pi, 9)
        ]
        p.polygon(arch, shade(CHEM_STONE, 1.12))
        p.polygon(
            [
                lit.at(s - 0.6, 0.0),
                lit.at(s + 0.6, 0.0),
                lit.at(s + 0.5, 0.5),
                lit.at(s - 0.5, 0.5),
            ],
            CHEM_GLOW,
        )
        x, y = f.at(u + 0.3 + s, v - 0.6)
        p.soft([(x - 1.6 * M, y - 0.6 * M, x + 1.6 * M, y + 0.8 * M)], CHEM_LIME, 0.8, 0.25)
        mouth = (u + 4.6 * k + 2.3, v + deep / 2, high)
        x, y = f.at(*mouth)
        p.ellipse(x - 1.1 * M, y - 0.55 * M, x + 1.1 * M, y + 0.55 * M, shade(CHEM_STONE, 0.72))
        p.blob(x - 0.85 * M, y - 0.4 * M, x + 0.85 * M, y + 0.42 * M, (66, 56, 50))
        p.blob(x - 0.45 * M, y - 0.16 * M, x + 0.45 * M, y + 0.3 * M, (170, 104, 64))
        mouths.append(mouth)
    back = v + deep - 0.55
    _chem_box(p, f, (u + 0.55, u + long - 0.55), (back - 0.4, back), (high, high + 0.8), CHEM_STONE)
    _chem_box(
        p,
        f,
        (u + long - 2.4, u + long - 0.9),
        (back - 1.6, back - 0.5),
        (high, high + 0.4),
        CHEM_IRON,
    )
    _chem_box(
        p,
        f,
        (u + long - 2.3, u + long - 1.0),
        (back - 1.5, back - 0.6),
        (high + 0.4, high + 1.0),
        CHEM_WAGON,
        CHEM_LIME,
    )
    return mouths


# The office front.


def _chem_office(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    rng: random.Random,
    turret: bool = False,
) -> None:
    """The works' office: a long two-storey front of red brick dressed in stone, rows of tall
    sash windows under stone heads, a string course and a cornice under a balustraded parapet,
    and a centre bay breaking forward under a pediment over the door, the slate roof showing
    behind; the clock in the pediment, or with a `turret` in a clock turret on the ridge and a
    round window in the pediment."""
    (u0, u1), (v0, v1) = u, v
    long, deep = u1 - u0, v1 - v0
    high, wall = 8.4, (150, 78, 58)
    roof_top = high + 2.2
    rows = [
        (u0 + 0.3, v0 + 0.3, high),
        (u1 - 0.3, v0 + 0.3, high),
        (u1 - 0.3, v1 - 0.3, high),
        (u0 + 0.3, v1 - 0.3, high),
    ]
    ridge = [(u0 + deep / 2, (v0 + v1) / 2, roof_top), (u1 - deep / 2, (v0 + v1) / 2, roof_top)]
    _face(p, f, [rows[2], rows[3], ridge[0], ridge[1]], CHEM_SLATE, 0.7)
    _face(p, f, [rows[3], rows[0], ridge[0]], CHEM_SLATE, 0.7)
    _face(p, f, [rows[0], rows[1], ridge[1], ridge[0]], CHEM_SLATE, 0.7)
    _face(p, f, [rows[1], rows[2], ridge[1]], CHEM_SLATE, 0.7)
    for k in (0.25, 0.75):
        su = u0 + long * k
        _chem_box(
            p,
            f,
            (su - 0.5, su + 0.5),
            ((v0 + v1) / 2 - 0.4, (v0 + v1) / 2 + 0.4),
            (high, roof_top + 1.2),
            wall,
            CHEM_DRESSING,
        )
    if turret:
        _chem_turret(p, f, (u0 + u1) / 2, (v0 + v1) / 2, roof_top - 0.6, wall)
    lit, end = _hall(p, f, (u0, u1, v0, v1), 0, high, wall, None)
    _brickwork(p, Wall(lit, long, high), 0.0, high, wall, rng)
    _brickwork(p, Wall(end, deep, high), 0.0, high, wall, rng)
    for face, length in ((lit, long), (end, deep)):
        _pane(p, face, 0, length, 0, 0.7, CHEM_DRESSING, k=0.82)
        _ledge(p, face, 0, length, 4.2, 0.1, 0.22, CHEM_DRESSING)
        _pane(p, face, 0, 0.5, 0.7, high, CHEM_DRESSING, k=0.95)
        _pane(p, face, length - 0.5, length, 0.7, high, CHEM_DRESSING, k=0.95)
    mid = long / 2
    bays = int((long - 2) / 2.0)
    for k in range(bays):
        s = 1.0 + (long - 2) * (k + 0.5) / bays
        if abs(s - mid) < 2.4:
            continue
        for z, tall in ((1.3, 2.1), (5.0, 2.1)):
            _chem_sash(p, lit, s - 0.45, z, 0.9, tall)
    for s in (deep * 0.3, deep * 0.7):
        for z, tall in ((1.3, 2.1), (5.0, 2.1)):
            _chem_sash(p, end, s - 0.45, z, 0.9, tall)
    centre = Face(f, u0 + mid - 2.2, v0 - 0.5, True)
    _chem_box(p, f, (u0 + mid - 2.2, u0 + mid + 2.2), (v0 - 0.5, v0 + 0.2), (0, high), wall)
    _brickwork(p, Wall(centre, 4.4, high), 0.0, high, wall, rng)
    _pane(p, centre, 0, 4.4, 0, 0.7, CHEM_DRESSING, k=0.82)
    _ledge(p, centre, 0, 4.4, 4.2, 0.1, 0.22, CHEM_DRESSING)
    for s in (0.0, 4.0):
        _pane(p, centre, s, s + 0.4, 0.7, high, CHEM_DRESSING, k=1.0)
    arch = [
        centre.at(2.2 + 0.75 * math.cos(t), 2.6 + 0.75 * math.sin(t))
        for t in np.linspace(math.pi, 0, 9)
    ]
    p.polygon([centre.at(1.45, 0.7), *arch, centre.at(2.95, 0.7)], (92, 60, 46))
    p.polygon(
        [
            centre.at(2.2 + 0.95 * math.cos(t), 2.6 + 0.95 * math.sin(t))
            for t in np.linspace(math.pi, 0, 9)
        ]
        + [
            centre.at(2.2 + 0.75 * math.cos(t), 2.6 + 0.75 * math.sin(t))
            for t in np.linspace(0, math.pi, 9)
        ],
        CHEM_DRESSING,
    )
    _rod(p, centre, (2.2, 0.75), (2.2, 2.5), 0.05, shade((92, 60, 46), 0.7))
    _chem_sash(p, centre, 1.75, 5.0, 0.9, 2.1)
    for k in range(3):
        _chem_box(
            p,
            f,
            (u0 + mid - 1.5 - 0.3 * k, u0 + mid + 1.5 + 0.3 * k),
            (v0 - 0.9 - 0.35 * k, v0 - 0.5),
            (0, 0.6 - 0.2 * k),
            CHEM_DRESSING,
        )
    for face, length in ((lit, long), (end, deep)):
        _ledge(p, face, 0, length, high + 0.3, 0.25, 0.4, CHEM_DRESSING)
        _pane(p, face, 0, length, high + 0.3, high + 1.1, CHEM_DRESSING, o=0.1)
        for s in np.arange(0.3, length - 0.2, 0.36):
            _rod(p, face, (s, high + 0.4), (s, high + 0.95), 0.12, shade(CHEM_DRESSING, 0.72), 0.12)
        _ledge(p, face, 0, length, high + 1.2, 0.18, 0.14, CHEM_DRESSING)
    _ledge(p, centre, 0, 4.4, high + 0.3, 0.25, 0.4, CHEM_DRESSING)
    ped = [
        centre.at(-0.1, high + 0.3, 0.1),
        centre.at(4.5, high + 0.3, 0.1),
        centre.at(2.2, high + 2.4, 0.1),
    ]
    p.polygon(ped, CHEM_DRESSING)
    inner = [
        centre.at(0.5, high + 0.55, 0.12),
        centre.at(3.9, high + 0.55, 0.12),
        centre.at(2.2, high + 1.95, 0.12),
    ]
    p.polygon(inner, shade(CHEM_DRESSING, 0.9))
    _bar(
        p,
        centre.at(-0.2, high + 0.3, 0.2),
        centre.at(2.2, high + 2.5, 0.2),
        0.2 * M,
        shade(CHEM_DRESSING, 1.08),
    )
    _bar(
        p,
        centre.at(2.2, high + 2.5, 0.2),
        centre.at(4.6, high + 0.3, 0.2),
        0.2 * M,
        shade(CHEM_DRESSING, 0.88),
    )
    x, y = centre.at(2.2, high + 1.05, 0.15)
    if turret:
        p.ellipse(x - 0.42 * M, y - 0.42 * M, x + 0.42 * M, y + 0.42 * M, CHEM_DRESSING)
        p.blob(x - 0.3 * M, y - 0.3 * M, x + 0.3 * M, y + 0.3 * M, CHEM_WINDOW)
        return
    _chem_clock(p, x, y, 0.55)


def _chem_clock(p: Painter, x: float, y: float, r: float) -> None:
    """A white clock face `r` metres round at (x, y) on the screen in a gilt ring, at ten to
    two."""
    p.ellipse(x - r * M, y - r * M, x + r * M, y + r * M, CHEM_GILT)
    q = r * 0.8
    p.blob(x - q * M, y - q * M, x + q * M, y + q * M, CHEM_CLOCK)
    _bar(p, (x, y), (x - q * 0.45 * M, y - q * 0.5 * M), 0.11 * r * M, CHEM_DARK)
    _bar(p, (x, y), (x + q * 0.7 * M, y - q * 0.3 * M), 0.08 * r * M, CHEM_DARK)


def _chem_turret(p: Painter, f: Frame, u: float, v: float, z: float, wall: RGB) -> None:
    """A clock turret on an office ridge at (u, v, z): a brick stage, a stone stage with a clock
    on each face showing, a cornice, a lead ogee dome and a gilt weathervane."""
    h = 1.2
    lit, right = _hall(p, f, (u - h, u + h, v - h, v + h), z, z + 2.0, wall, None)
    for face in (lit, right):
        _pane(p, face, 0, 0.3, z, z + 2.0, CHEM_DRESSING)
        _pane(p, face, 2 * h - 0.3, 2 * h, z, z + 2.0, CHEM_DRESSING)
        _pane(p, face, 0.8, 1.6, z + 0.5, z + 1.7, CHEM_WINDOW)
        _ledge(p, face, 0, 2 * h, z + 2.15, 0.12, 0.15, CHEM_DRESSING)
    g = 1.05
    lit, right = _hall(p, f, (u - g, u + g, v - g, v + g), z + 2.15, z + 4.0, CHEM_DRESSING, None)
    for face in (lit, right):
        x, y = face.at(g, z + 3.05, 0.02)
        _chem_clock(p, x, y, 0.72)
        _ledge(p, face, 0, 2 * g, z + 4.15, 0.18, 0.2, CHEM_DRESSING)
    _turned3(
        p,
        f,
        (u, v, z + 4.15),
        [(0.0, 1.15), (0.25, 1.15), (0.8, 0.95), (1.4, 0.5), (1.85, 0.14), (2.1, 0.08)],
        shade(CHEM_LEAD, 1.05),
        CHEM_LEAD,
    )
    top = z + 6.25
    _rod3(p, f, (u, v, top), (u, v, top + 1.6), 0.07, CHEM_IRON)
    _rod3(p, f, (u - 0.5, v, top + 1.1), (u + 0.5, v, top + 1.1), 0.05, CHEM_IRON)
    _rod3(p, f, (u, v - 0.5, top + 1.1), (u, v + 0.5, top + 1.1), 0.05, CHEM_IRON)
    _rod3(p, f, (u - 0.6, v + 0.3, top + 1.45), (u + 0.6, v - 0.3, top + 1.45), 0.08, CHEM_GILT)


def _chem_sash(p: Painter, face: Face, s: float, z: float, wide: float, tall: float) -> None:
    """A tall sash window under a stone head on a stone sill."""
    _pane(p, face, s, s + wide, z, z + tall, CHEM_WINDOW)
    _pane(p, face, s, s + wide * 0.5, z + tall * 0.55, z + tall, CHEM_WINDOW, k=1.3)
    _rod(p, face, (s, z + tall / 2), (s + wide, z + tall / 2), 0.08, CHEM_SHIRT)
    _rod(p, face, (s + wide / 2, z), (s + wide / 2, z + tall), 0.05, CHEM_SHIRT)
    for zz in (z, z + tall):
        _rod(p, face, (s, zz), (s + wide, zz), 0.06, CHEM_SHIRT)
    _pane(p, face, s - 0.12, s + wide + 0.12, z + tall, z + tall + 0.3, CHEM_DRESSING)
    _pane(
        p,
        face,
        s + wide / 2 - 0.1,
        s + wide / 2 + 0.1,
        z + tall,
        z + tall + 0.36,
        CHEM_DRESSING,
        k=1.1,
    )
    _ledge(p, face, s - 0.12, s + wide + 0.12, z, 0.1, 0.1, CHEM_DRESSING)


# The works.


def chemical_works() -> Sprite:
    """A modest Victorian alkali works: a soot-stained brick furnace house under slate, its iron
    furnace doors along its front and two flues smoking through its roof, joined to a tall lead
    chamber house of tarred boards on brick piers with louvres under its eaves and a stair up its
    gable; one absorption tower of lead bound with iron bands at its end, its ladder, gallery and
    cistern hut, a lead pipe from its head into the chamber house; the tall octagonal chimney
    behind; a red-oxide tank on brick saddles; white salt and grey limestone heaps; and at the
    loading bay green glass carboys stacked in crates and baskets, a dray being loaded with them,
    a hand carrying one and another shovelling salt."""
    rng = random.Random(1863)
    p, f = _chem_canvas((30.0, 22.0), 30.0)
    lay_ground(
        p, f, [(1.0, 1.8), (13.5, 1.5), (15.0, 9.5), (13.0, 11.3), (1.2, 11.0)], "earth", seed=11
    )
    lay_ground(
        p,
        f,
        [
            (14.5, 1.0),
            (24.0, 0.4),
            (29.8, 1.2),
            (30.0, 8.8),
            (25.0, 10.6),
            (17.0, 10.6),
            (14.8, 7.0),
        ],
        "setts",
        seed=4,
    )
    lay_ground(
        p, f, [(1.5, 8.8), (12.5, 9.0), (12.8, 11.5), (1.5, 11.5)], "cinders", fray=0.6, seed=7
    )
    _chem_stain(p, f, [(26.5, 12.0, 3.2), (23.0, 10.5, 2.5), (28.5, 16.5, 2.4)], 0.32)
    stack = _chem_chimney(p, f, 5.0, 20.0, 25.0, 2.6, rng)
    _chem_shade(p, f, [(13.0, 11.0), (15.5, 12.0), (15.5, 19.5), (13.0, 18.5)], 0.25)
    flues = _chem_furnace_house(p, f, (1.5, 13.0), (11.5, 18.0), 5.0, 2.6, rng, butt=True)
    _chem_shade(p, f, [(24.5, 10.5), (28.0, 12.0), (28.0, 19.0), (24.5, 19.0)], 0.3)
    _chem_chamber_house(p, f, (13.0, 24.0), (11.0, 18.5), 2.4, 8.4, 1.7, rng)
    pipe = _chem_tower(p, f, 27.0, 15.0, 2.5, 17.5, rng)
    _chem_pipe(
        p,
        f,
        [(pipe[0] - 0.4, pipe[1], pipe[2]), (22.5, pipe[1], pipe[2]), (22.5, pipe[1], 9.8)],
        0.17,
        CHEM_LEAD,
    )
    _chem_pipe(
        p, f, [(28.4, 13.4, 2.0), (28.4, 11.2, 2.0), (28.4, 11.2, 0.4)], 0.15, CHEM_STONEWARE
    )
    _chem_box(p, f, (27.6, 29.4), (10.0, 11.4), (0, 0.7), CHEM_LEAD_DARK, (92, 100, 72))
    top = _chem_htank(p, f, 21.0, 8.6, 5.4, 1.0, rng)
    _chem_pipe(p, f, [top, (top[0], top[1], 4.0), (top[0], 11.0, 4.0)], 0.13, CHEM_LEAD)
    _chem_mound(p, f, (7.0, 5.4), (3.6, 2.4), 2.6, CHEM_SALT, rng, grain=shade(CHEM_SALT, 0.82))
    _chem_mound(p, f, (2.8, 10.0), (1.4, 1.0), 0.9, CHEM_COAL, rng, lumps=24, lump=0.2)
    _chem_mound(p, f, (12.6, 4.8), (1.7, 1.5), 1.6, CHEM_LIME, rng, lumps=40, lump=0.3)
    _chem_man(p, f, 5.2, 2.6, pose="shovel")
    _chem_carboys(p, f, 15.6, 6.6, 6, 3, (2, 2, 1), rng)
    _chem_dray(p, f, 18.0, 3.0, rng)
    _chem_man(p, f, 17.2, 5.2, CHEM_SHIRT, CHEM_CORDUROY, "carry")
    _chem_man(p, f, 24.6, 1.6, (150, 140, 120), CHEM_CORDUROY)
    for mouth in flues:
        _chem_smoke(p, f, mouth, 0.55, CHEM_SMOKE, 0.5)
    _chem_smoke(p, f, (27.0, 15.0, 18.6), 0.5, CHEM_VAPOUR, 0.4)
    _chem_smoke(p, f, stack, 1.2)
    return _chem_sprite(p)


def big_chemical_works() -> Sprite:
    """An alkali works: a long furnace house and a tall lead chamber house on brick piers in one
    range, a row of three absorption towers along the back linked by a gallery of pipes, the
    brick Glover tower first, a bank of two lime kilns glowing at their draw eyes, two red-oxide
    tanks with their pipes on trestles, salt, coal and limestone heaps, the tall octagonal
    chimney, and at the loading bay carboys stacked high, a railway wagon loaded with them on a
    siding and a dray at the door."""
    rng = random.Random(1874)
    p, f = _chem_canvas((44.0, 28.0), 34.0)
    lay_ground(
        p, f, [(1.0, 1.0), (17.0, 1.0), (19.5, 12.0), (16.0, 13.5), (1.0, 13.0)], "earth", seed=21
    )
    lay_ground(
        p, f, [(25.5, 6.0), (43.0, 5.5), (43.5, 13.5), (35.0, 14.5), (26.0, 14.0)], "setts", seed=22
    )
    lay_ground(
        p, f, [(27.0, 14.0), (43.0, 14.0), (43.0, 23.0), (27.0, 23.0)], "earth", fray=0.7, seed=24
    )
    _chem_stain(p, f, [(31.0, 21.5, 4.0), (38.0, 21.5, 4.0), (34.0, 17.0, 3.0)], 0.3)
    stack = _chem_chimney(p, f, 4.5, 25.0, 31.0, 3.0, rng)
    towers = []
    for k, (tall, brick) in enumerate(((16.0, True), (20.5, False), (19.0, False))):
        towers.append(_chem_tower(p, f, 27.0 + 5.8 * k, 24.6, 2.5, tall, rng, brick))
    _chem_gallery(p, f, (25.2, 40.6), 22.4, 11.6)
    _chem_shade(p, f, [(13.0, 13.5), (15.5, 14.5), (15.5, 22.5), (13.0, 21.5)], 0.25)
    flues = _chem_furnace_house(p, f, (1.0, 13.0), (13.5, 21.5), 5.4, 2.8, rng, butt=True)
    _chem_shade(p, f, [(26.5, 13.0), (29.5, 14.5), (29.5, 21.5), (26.5, 21.5)], 0.3)
    _chem_chamber_house(p, f, (13.0, 26.5), (13.0, 21.0), 2.6, 9.0, 1.8, rng)
    _chem_pipe(p, f, [(24.0, 22.4, 11.9), (24.0, 17.0, 11.9), (24.0, 17.0, 10.6)], 0.17, CHEM_LEAD)
    for u in (30.5, 37.0):
        _chem_pipe(p, f, [(u, 21.8, 0.4), (u, 21.8, 4.8), (u, 23.2, 4.8)], 0.14, CHEM_LEAD)
    t1 = _chem_htank(p, f, 28.0, 17.0, 5.6, 1.1, rng)
    t2 = _chem_htank(p, f, 34.6, 17.0, 5.6, 1.1, rng)
    for t in (t1, t2):
        _chem_pipe(p, f, [t, (t[0], t[1], 4.8), (t[0], 21.8, 4.8)], 0.13, CHEM_LEAD)
    _chem_trestles(
        p, f, (42.4, 14.0), (42.4, 23.0), 4.0, [(0.0, 0.18, CHEM_LEAD), (0.5, 0.14, CHEM_STONEWARE)]
    )
    _chem_pipe(p, f, [(40.2, 17.0, 3.0), (42.4, 17.0, 3.0), (42.4, 17.0, 4.2)], 0.13, CHEM_LEAD)
    kilns = _chem_lime_kilns(p, f, 2.0, 6.2, 2, rng)
    _chem_mound(p, f, (5.5, 2.8), (3.4, 1.6), 1.7, CHEM_LIME, rng, lumps=60, lump=0.3)
    _chem_mound(p, f, (16.4, 9.2), (2.6, 2.3), 2.6, CHEM_SALT, rng, grain=shade(CHEM_SALT, 0.82))
    _chem_mound(p, f, (16.0, 4.2), (2.0, 1.5), 1.3, CHEM_COAL, rng, lumps=40, lump=0.22)
    _chem_man(p, f, 13.6, 6.8, pose="shovel")
    _chem_man(p, f, 9.6, 2.2, (150, 140, 120), CHEM_CORDUROY)
    _chem_siding(p, f, 24.5, 43.5, 3.0)
    _chem_carboys(p, f, 27.4, 8.8, 8, 3, (2, 2, 1), rng)
    _chem_wagon(p, f, 34.5, 3.0, rng)
    _chem_man(p, f, 33.0, 6.0, CHEM_SHIRT, CHEM_CORDUROY, "carry")
    _chem_dray(p, f, 17.5, 1.8, rng)
    _chem_man(p, f, 26.2, 5.6, (150, 140, 120), CHEM_MOLESKIN)
    for mouth in kilns:
        _chem_smoke(p, f, mouth, 0.7, CHEM_VAPOUR, 0.45)
    for mouth in flues:
        _chem_smoke(p, f, mouth, 0.55, CHEM_SMOKE, 0.5)
    for k, t in enumerate(towers):
        _chem_smoke(p, f, (27.0 + 5.8 * k, 24.6, t[2] + 2.6), 0.45, CHEM_VAPOUR, 0.35)
    _chem_smoke(p, f, stack, 1.4)
    return _chem_sprite(p)


def mega_chemical_works() -> Sprite:
    """A great chemical works of the 1900s filling its whole cell: a long office front of red
    brick and stone with a clock turret on its ridge, over a forecourt of flags; behind it a
    bleach house, a furnace house and two lead chamber houses on brick piers; a row of five tall
    absorption towers along the back linked by a gallery of pipes that bridges down into the
    chamber roofs; a great octagonal stack over it all; big riveted tanks upright and lying, and
    a forest of lead and stoneware pipes on trestles; a bank of lime kilns; long heaps of salt
    and limestone and a grey heap of alkali waste; and at the loading bay carboys stacked high, a siding with two railway wagons
    loaded with them and a dray at the door."""
    rng = random.Random(1901)
    p, f = _chem_canvas((40.0, 40.0), 56.0)
    lay_ground(
        p,
        f,
        [
            (5.0, -3.2),
            (27.5, -3.2),
            (27.5, -5.0),
            (20.5, -5.0),
            (20.5, -8.5),
            (12.0, -8.5),
            (12.0, -5.0),
            (5.0, -5.0),
        ],
        "flagstones",
        kerb=True,
        seed=32,
    )
    lay_ground(
        p,
        f,
        [
            (28.5, -4.0),
            (42.5, -2.4),
            (44.0, 3.0),
            (43.5, 8.0),
            (36.0, 8.6),
            (25.0, 8.2),
            (25.0, 5.0),
            (28.5, 4.5),
        ],
        "setts",
        seed=31,
    )
    lay_ground(
        p, f, [(31.0, 8.0), (47.0, 9.5), (48.5, 18.0), (46.0, 36.0), (34.0, 34.0)], "earth", seed=34
    )
    lay_ground(
        p, f, [(-8.0, 6.0), (2.5, 2.0), (6.5, 6.0), (6.0, 19.0), (-4.0, 19.5)], "earth", seed=33
    )
    lay_ground(p, f, [(-2.0, 33.5), (8.0, 34.0), (8.0, 44.5), (-1.0, 44.5)], "cinders", seed=35)
    _chem_stain(p, f, [(38.0, 28.0, 5.0), (40.0, 18.0, 4.0), (4.0, 40.0, 3.0)], 0.32)
    stack = _chem_chimney(p, f, 2.5, 41.0, 46.0, 4.2, rng)
    _chem_mound(p, f, (5.6, 36.8), (1.6, 1.2), 1.3, CHEM_COAL, rng, lumps=34, lump=0.24)
    row = (
        (9.5, 24.5, True),
        (15.6, 28.5, False),
        (21.7, 26.5, False),
        (27.8, 29.5, False),
        (33.9, 25.0, True),
    )
    towers = [_chem_tower(p, f, u, 41.0, 2.7, tall, rng, brick) for u, tall, brick in row]
    _chem_gallery(p, f, (7.6, 35.8), 38.6, 16.5)
    _chem_shade(p, f, [(34.0, 29.0), (37.0, 30.5), (37.0, 37.5), (34.0, 37.5)], 0.3)
    _chem_chamber_house(p, f, (8.0, 34.0), (30.0, 37.0), 2.8, 10.5, 1.7, rng)
    for u in (12.0, 23.5):
        _chem_pipe(p, f, [(u, 38.6, 16.8), (u, 33.5, 16.8), (u, 33.5, 12.2)], 0.18, CHEM_LEAD)
    flues = _chem_furnace_house(p, f, (-3.5, 7.2), (20.5, 33.0), 6.0, 3.0, rng)
    _chem_shade(p, f, [(34.0, 21.0), (37.0, 22.5), (37.0, 29.5), (34.0, 29.5)], 0.3)
    _chem_chamber_house(p, f, (8.0, 34.0), (21.5, 28.5), 2.8, 10.5, 1.7, rng)
    for u in (17.5, 29.0):
        _chem_pipe(p, f, [(u, 38.6, 16.8), (u, 25.0, 16.8), (u, 25.0, 12.2)], 0.18, CHEM_STONEWARE)
    vt1 = _chem_vtank(p, f, 40.8, 31.0, 3.0, 7.5, CHEM_OXIDE)
    _chem_mound(p, f, (46.0, 26.6), (1.8, 2.8), 2.6, CHEM_WASTE, rng, lumps=36, lump=0.32)
    vt3 = _chem_vtank(p, f, 46.6, 17.4, 1.6, 4.4, CHEM_OXIDE)
    vt2 = _chem_vtank(p, f, 41.4, 22.0, 2.6, 6.0, (98, 100, 106))
    _chem_trestles(
        p,
        f,
        (36.0, 13.5),
        (36.0, 36.0),
        6.0,
        [(0.0, 0.22, CHEM_LEAD), (0.6, 0.17, CHEM_STONEWARE), (-0.6, 0.17, CHEM_LEAD_DARK)],
    )
    for t, r in ((vt1, 3.0), (vt2, 2.6)):
        _chem_pipe(p, f, [(t[0] - r, t[1], 6.4), (36.5, t[1], 6.4)], 0.16, CHEM_LEAD)
    _chem_pipe(p, f, [(vt3[0] - 1.6, 18.4, 4.2), (43.2, 18.4, 4.2)], 0.13, CHEM_LEAD)
    _chem_pipe(p, f, [(34.0, 25.0, 6.4), (35.6, 25.0, 6.4)], 0.2, CHEM_LEAD)
    _chem_pipe(p, f, [(34.0, 32.5, 7.0), (35.6, 32.5, 7.0)], 0.2, CHEM_STONEWARE)
    _chem_shade(p, f, [(30.0, 11.0), (33.0, 12.5), (33.0, 19.5), (30.0, 19.5)], 0.25)
    bleach = _chem_furnace_house(p, f, (9.0, 30.0), (11.5, 19.0), 5.6, 2.6, rng)
    t1 = _chem_htank(p, f, 38.2, 17.5, 6.0, 1.45, rng)
    _chem_pipe(p, f, [t1, (t1[0], t1[1], 6.4), (36.5, t1[1], 6.4)], 0.15, CHEM_LEAD)
    _chem_trestles(
        p, f, (38.0, 14.6), (44.5, 14.6), 4.6, [(0.0, 0.18, CHEM_LEAD), (0.5, 0.14, CHEM_STONEWARE)]
    )
    kilns = _chem_lime_kilns(p, f, 37.0, 7.6, 2, rng)
    _chem_mound(p, f, (33.5, 10.6), (2.4, 1.6), 1.5, CHEM_LIME, rng, lumps=50, lump=0.3)
    _chem_mound(p, f, (-2.0, 12.5), (3.0, 5.6), 3.0, CHEM_SALT, rng, grain=shade(CHEM_SALT, 0.82))
    _chem_mound(p, f, (3.0, 5.6), (1.8, 1.4), 1.6, CHEM_SALT, rng, grain=shade(CHEM_SALT, 0.82))
    _chem_man(p, f, 2.0, 8.6, pose="shovel")
    _chem_man(p, f, 4.0, 1.8, (150, 140, 120), CHEM_CORDUROY)
    _chem_office(p, f, (5.0, 27.5), (-3.0, 3.5), rng, turret=True)
    _chem_siding(p, f, 28.5, 43.4, 0.8)
    _chem_wagon(p, f, 30.0, 0.8, rng)
    _chem_wagon(p, f, 36.2, 0.8, rng)
    _chem_carboys(p, f, 33.0, 4.4, 8, 3, (3, 2, 1), rng)
    _chem_dray(p, f, 25.8, 6.8, rng)
    _chem_man(p, f, 38.6, 3.4, CHEM_SHIRT, CHEM_CORDUROY, "carry")
    _chem_man(p, f, 42.6, 4.0, (150, 140, 120), CHEM_MOLESKIN)
    _chem_man(p, f, 29.0, 3.2, CHEM_SHIRT, CHEM_MOLESKIN, "carry")
    _chem_man(p, f, 15.0, -6.2, (52, 52, 60), (52, 52, 60))
    _chem_man(p, f, 16.2, -5.6, (70, 60, 56), (52, 52, 60))
    _chem_man(p, f, 21.0, -7.0, (60, 64, 80), (52, 52, 60))
    for mouth in kilns:
        _chem_smoke(p, f, mouth, 0.7, CHEM_VAPOUR, 0.45)
    for mouth in (*flues, *bleach):
        _chem_smoke(p, f, mouth, 0.55, CHEM_SMOKE, 0.5)
    for t, (u, _, _) in zip(towers, row, strict=True):
        _chem_smoke(p, f, (u, 41.0, t[2] + 2.6), 0.45, CHEM_VAPOUR, 0.35, 0.5)
    _chem_smoke(p, f, stack, 1.8)
    return _chem_sprite(p)
