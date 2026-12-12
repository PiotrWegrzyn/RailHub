"""Cement works, small, big and mega, modelled in metres like the homes (parts.METRE).

A Portland cement works of yellow stock brick under slate roofs, everything on it dusted pale
grey by its own cement: the roofs, the yard, the men and the grass growing in the yard. The small
works burns its cement in a pair of round brick shaft kilns standing on a kiln bank under a
timber charging stage, fed by a hoist from the limestone heap; a mill house grinds the clinker,
a square stack draws the boilers and a pair of rendered silos under conical caps fill the sacks
stacked in the packing shed at their foot. The big works burns it in a long rotary kiln of
rusted steel sloping down on its piers to a firing hood glowing at its foot, fed from a raw-mill
house under a tall stack, with a row of tall concrete silos, a packing house with a platform of
sacks, a tramway of tip wagons from the limestone heap and a clinker heap. The mega works is a
great cement works with two rotary kilns side by side, a battery of tall silos under a head
house, the tallest stack, conveyors on trestles from the limestone heap, a tramway of tip wagons
and a siding of wagons being loaded with sacks."""

import math
import random
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from itertools import pairwise

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _arched,
    _block,
    _cross,
    _cylinder,
    _dot,
    _face,
    _flat_on,
    _normal,
    _plus,
    _rod3,
    _straight,
    _tone,
    _towards,
    _unit,
)
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    _caps,
    _hall,
    _pane,
    _rod,
    _roof_plane,
)
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, along_hex, fineness, shade
from railroads.ui.pixel.art.parts import METRE, _bar
from railroads.ui.pixel.noise import noise

M = METRE

type Vec = tuple[float, float, float]
type Local = Callable[[float, float, float], Vec]

CEMENT_DUST: RGB = (222, 220, 212)
CEMENT_HAZE: RGB = (230, 228, 222)
CEMENT_STOCK: RGB = (206, 186, 140)
CEMENT_DRESSING: RGB = (156, 80, 58)
CEMENT_FIREBRICK: RGB = (150, 86, 62)
CEMENT_SOOT: RGB = (64, 56, 54)
CEMENT_SLATE: RGB = (112, 118, 128)
CEMENT_RENDER: RGB = (206, 204, 194)
CEMENT_CONCRETE: RGB = (200, 196, 186)
CEMENT_SHELL: RGB = (138, 92, 68)
CEMENT_TYRE: RGB = (108, 106, 106)
CEMENT_IRON: RGB = (58, 60, 64)
CEMENT_TIMBER: RGB = (124, 98, 72)
CEMENT_GLASS: RGB = (58, 68, 82)
CEMENT_DOOR: RGB = (70, 84, 76)
CEMENT_LIMESTONE: RGB = (220, 206, 170)
CEMENT_CLINKER: RGB = (78, 78, 82)
CEMENT_COAL: RGB = (40, 38, 42)
CEMENT_JUTE: RGB = (178, 150, 104)
CEMENT_PAPER: RGB = (226, 214, 182)
CEMENT_GLOW: RGB = (248, 146, 52)
CEMENT_HOT: RGB = (255, 222, 140)
CEMENT_SKIN: RGB = (230, 188, 156)
CEMENT_SMOKE: RGB = (218, 216, 210)
CEMENT_WAGON: RGB = (96, 104, 96)

LIMESTONE_LUMPS = ((CEMENT_LIMESTONE, 0.55), ((238, 230, 206), 0.25), ((184, 168, 134), 0.2))
COAL_LUMPS = ((CEMENT_COAL, 0.75), ((78, 78, 86), 0.25))
CLINKER_LUMPS = ((CEMENT_CLINKER, 0.6), ((106, 104, 102), 0.25), ((52, 52, 56), 0.15))


# Canvas, ground and dust.


def _cement_canvas(
    width: float, height: float, anchor: tuple[float, float], centre: tuple[float, float]
) -> tuple[Painter, Frame]:
    """A painter `width` by `height` units with the ground point `centre` (u, v) on its anchor."""
    p = Painter(width, height, anchor)
    u, v = centre
    return p, Frame(-(u + v) * M, -(u - v) * M / 2)


@contextmanager
def _cement_aside(p: Painter) -> Iterator[Image.Image]:
    """Whatever is drawn inside goes onto a layer of its own, handed out to be worked on before it
    is laid over the sprite."""
    image, draw = p.image, p._draw
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    p.image, p._draw = layer, ImageDraw.Draw(layer)
    try:
        yield layer
    finally:
        p.image, p._draw = image, draw


def _cement_ground(
    p: Painter,
    f: Frame,
    corners: list[tuple[float, float]],
    surface: str,
    dust: float,
    seed: int,
    fray: float = grounds.FRAY,
) -> None:
    """`surface` laid over the ground inside `corners` (u, v) and dusted pale with cement, `dust`
    of the way on average, in drifts; the tufts of grass growing in it greyed with dust too."""
    with _cement_aside(p) as layer:
        grounds.lay_ground(p, f, corners, surface, fray=fray, seed=seed)
    k = fineness()
    pixels = np.asarray(layer, dtype=np.float32).copy()
    h, w = pixels.shape[:2]
    py, px = np.mgrid[0:h, 0:w].astype(np.float32)
    metres = k * M
    drift = noise(px / metres, py / metres * 2, 3.0, seed + 70) * 0.7
    drift += noise(px / metres, py / metres * 2, 0.8, seed + 71) * 0.3
    share = np.clip(dust * (0.35 + 1.3 * drift), 0, 0.92)
    rgb = pixels[..., :3]
    rgb += (np.asarray(CEMENT_DUST, np.float32) - rgb) * share[..., None]
    mask = Image.new("L", layer.size, 0)
    ax, ay = p.anchor
    outline = [f.at(u, v) for u, v in corners]
    ImageDraw.Draw(mask).polygon([(ax + x * k, ay + y * k) for x, y in outline], fill=255)
    core = mask.filter(ImageFilter.MinFilter(max(3, int(metres * 1.2) | 1)))
    tips = (np.asarray(core) > 128) & (pixels[..., 3] < 160)
    rgb[tips] = CEMENT_DUST
    pixels[..., 3][tips] = np.maximum(pixels[..., 3][tips], 96)
    out = Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8), "RGBA")
    p.image.alpha_composite(out)


def _cement_dusting(
    p: Painter, blobs: list[tuple[float, float, float, float]], amount: float, blur: float
) -> None:
    """Cement dust settled over what is drawn inside the ellipses `blobs` (left, top, right,
    bottom, in painter units), `amount` of the way pale at their middles, softened `blur` units at
    their rims; never over the bare ground round the sprite."""
    k = fineness()
    mask = Image.new("L", p.image.size, 0)
    draw = ImageDraw.Draw(mask)
    for left, top, right, bottom in blobs:
        (x0, y0), (x1, y1) = p._at([(left, top), (right, bottom)])
        draw.ellipse((x0, y0, x1, y1), fill=255)
    share = np.asarray(mask.filter(ImageFilter.GaussianBlur(blur * k)), np.float32) / 255
    _cement_whiten(p, share * amount)


def _cement_whiten(p: Painter, share: np.ndarray) -> None:
    pixels = np.asarray(p.image, dtype=np.float32).copy()
    solid = np.clip((pixels[..., 3] - 150) / 105, 0, 1)
    rgb = pixels[..., :3]
    rgb += (np.asarray(CEMENT_HAZE, np.float32) - rgb) * (share * solid)[..., None]
    p.image.paste(Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8), "RGBA"))


def _cement_dust_over(
    p: Painter, f: Frame, spots: list[tuple[float, float, float, float]], amount: float
) -> None:
    """Cement dust settled thick over what stands round each of `spots` (u, v, z, reach in
    metres), as round the kilns where it blows about most."""
    blobs = []
    for u, v, z, reach in spots:
        x, y = f.at(u, v, z)
        blobs.append((x - reach * M, y - reach * M * 0.7, x + reach * M, y + reach * M * 0.7))
    _cement_dusting(p, blobs, amount, 1.5)


def _cement_haze(p: Painter, amount: float) -> None:
    """The pale haze of cement dust over everything the works is built of."""
    _cement_whiten(p, np.full(p.image.size[::-1], amount, np.float32))


def _cement_shadow(p: Painter, f: Frame, corners: list[tuple[float, float]], k: float) -> None:
    """A soft shadow over the ground inside `corners` (u, v)."""
    p.glaze([f.at(u, v) for u, v in corners], (24, 30, 20), k)


def _cement_plume(p: Painter, start: Point, size: float, colour: RGB = CEMENT_SMOKE) -> None:
    """A plume of pale dusty smoke drifting off to the right from `start`, `size` metres round at
    first."""
    x, y = start
    puffs = ((0.0, -0.3, 1.0), (0.9, -1.4, 1.3), (2.2, -2.5, 1.6), (3.8, -3.3, 1.85))
    blobs = [
        (x + (dx - r * size) * M, y + (dy - r * size) * M, x + (dx + r * size) * M, y + dy * M)
        for dx, dy, r in puffs
    ]
    blobs = [(a, b, c, d + (c - a) * 0.4) for a, b, c, d in blobs]
    p.soft(blobs, colour, 0.82, 0.3)
    p.soft(
        [(a + (c - a) * 0.15, b, c - (c - a) * 0.35, b + (d - b) * 0.5) for a, b, c, d in blobs],
        shade(colour, 1.06),
        0.6,
        0.2,
    )


# Walls and roofs.


def _cement_box(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    z: tuple[float, float],
    colour: RGB,
    top: RGB | None = None,
    edge: float | None = 0.72,
) -> None:
    """A box on `ground` (u0, u1, v0, v1) from `z[0]` up to `z[1]`, toned by the way it faces."""
    u0, u1, v0, v1 = ground
    _block(p, f, _straight(0, 0), (u0, u1), (-v1, -v0), z, colour, top, edge)


def _cement_brickwork(
    p: Painter,
    face: Face,
    span: tuple[float, float],
    z: tuple[float, float],
    colour: RGB,
    rng: random.Random,
) -> None:
    """Stock brick on a wall from `span[0]` to `span[1]` along it and `z[0]` to `z[1]` up it:
    courses of pale mortar and bricks a touch lighter or darker here and there."""
    (s0, s1), (z0, z1) = span, z
    level = z0 + 0.45
    while level < z1 - 0.15:
        _rod(p, face, (s0, level), (s1, level), 0.035, shade(colour, 1.08))
        level += 0.45
    for _ in range(int((s1 - s0) * (z1 - z0) * 0.7)):
        s = rng.uniform(s0, s1 - 0.5)
        h = z0 + 0.45 * rng.randrange(int((z1 - z0) / 0.45) or 1)
        _pane(p, face, s, s + 0.5, h + 0.06, h + 0.4, colour, k=rng.uniform(0.86, 1.1))


def _cement_window(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    sill: float,
    tall: float,
    dressing: RGB = CEMENT_DRESSING,
) -> None:
    """A round-headed iron-framed window `wide` across at `s` along a wall, its sill `sill` up,
    under an arch of red brick, with a stone sill and glazing bars."""
    rise = wide / 2
    spring = sill + tall - rise
    _flat_on(
        p,
        face,
        _arched(s - wide / 2 - 0.16, s + wide / 2 + 0.16, sill, spring, rise + 0.2),
        dressing,
    )
    _flat_on(p, face, _arched(s - wide / 2, s + wide / 2, sill, spring, rise), CEMENT_GLASS)
    bar = shade(CEMENT_DUST, 0.9)
    for k in (1, 2):
        x = s - wide / 2 + wide * k / 3
        _rod(p, face, (x, sill), (x, spring + rise * 0.8), 0.05, bar)
    level = sill + (spring - sill) / 2
    _rod(p, face, (s - wide / 2, level), (s + wide / 2, level), 0.05, bar)
    _rod(p, face, (s - wide / 2, spring), (s + wide / 2, spring), 0.05, bar)
    _pane(p, face, s - wide / 2 - 0.2, s + wide / 2 + 0.2, sill - 0.18, sill, (214, 208, 192))


def _cement_door(
    p: Painter, face: Face, s: float, wide: float, tall: float, colour: RGB = CEMENT_DOOR
) -> None:
    """A pair of boarded doors `wide` across at `s` along a wall under a red brick arch, one
    standing ajar onto the dark inside."""
    rise = wide / 2.6
    _flat_on(
        p,
        face,
        _arched(s - wide / 2 - 0.2, s + wide / 2 + 0.2, 0, tall - rise, rise + 0.22),
        CEMENT_DRESSING,
    )
    _flat_on(p, face, _arched(s - wide / 2, s + wide / 2, 0, tall - rise, rise), (40, 36, 36))
    _pane(p, face, s - wide / 2, s - 0.05, 0, tall - rise, colour)
    for k in range(1, 4):
        x = s - wide / 2 + (wide / 2 - 0.05) * k / 4
        _rod(p, face, (x, 0.1), (x, tall - rise - 0.1), 0.03, shade(colour, 0.8))
    _rod(p, face, (s - wide / 2, 0.6), (s - 0.05, tall - rise - 0.4), 0.06, shade(colour, 0.85))


def _cement_gable_roof(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    eave: float,
    rise: float,
    colour: RGB,
    rng: random.Random,
    wall: RGB,
    along_u: bool = True,
    cover: str = "slate",
) -> tuple[Slope, Slope]:
    """A pitched roof on the walls of `block` (u0, u1, v0, v1), its eaves `eave` up and its ridge
    `rise` over them, the ridge along u or along v; with the gable wall in `wall` at its end
    facing the viewer. Returns the slope seen from the front and the one behind it."""
    u0, u1, v0, v1 = block
    e, verge = 0.4, 0.35
    if along_u:
        deep = v1 - v0
        k = rise / (deep / 2)
        ze = eave - e * k
        long = u1 - u0 + 2 * verge
        top = ((0.0, deep / 2 + e), (long, deep / 2 + e))
        back = Slope((u1 + verge, v1 + e, ze), (-1, 0), (0, -1), k, long, top)
        front = Slope((u0 - verge, v0 - e, ze), (1, 0), (0, 1), k, long, top)
        gable = [(u1, v0, eave), (u1, (v0 + v1) / 2, eave + rise), (u1, v1, eave)]
    else:
        deep = u1 - u0
        k = rise / (deep / 2)
        ze = eave - e * k
        long = v1 - v0 + 2 * verge
        top = ((0.0, deep / 2 + e), (long, deep / 2 + e))
        back = Slope((u0 - e, v1 + verge, ze), (0, -1), (1, 0), k, long, top)
        front = Slope((u1 + e, v0 - verge, ze), (0, 1), (-1, 0), k, long, top)
        gable = [(u0, v0, eave), ((u0 + u1) / 2, v0, eave + rise), (u1, v0, eave)]
    _roof_plane(p, f, back, shade(colour, 0.7), cover, rng)
    _face(p, f, gable, wall)
    _roof_plane(p, f, front, colour, cover, rng)
    _caps(p, f, front, shade(colour, 0.95))
    return front, back


def _cement_roof_dust(p: Painter, f: Frame, slope: Slope, amount: float) -> None:
    """Cement dust lying thick along the foot of a plane of roof and thinning up it."""
    a0, a1 = 0.3, slope.length - 0.3
    reach = slope.reach(slope.length / 2)
    corners = [slope.spot(a0, 0.1), slope.spot(a1, 0.1), slope.spot(a1, reach * 0.45)]
    corners.append(slope.spot(a0, reach * 0.45))
    p.glaze([f.at(*q) for q in corners], CEMENT_DUST, amount)


# Round things.


def _cement_ring(p: Painter, f: Frame, centre: Vec, r: float, wide: float, colour: RGB) -> None:
    """A band round an upright round body `r` metres round at `centre`, on its side facing the
    viewer."""
    u, v, z = centre
    turns = np.linspace(-2.36, 0.79, 14)
    points = [(u + r * math.cos(t), v + r * math.sin(t), z) for t in turns]
    for q0, q1 in pairwise(points):
        _rod3(p, f, q0, q1, wide, colour)


def _cement_streaks(
    p: Painter,
    f: Frame,
    centre: Vec,
    r: float,
    tall: float,
    colour: RGB,
    rng: random.Random,
    count: int = 7,
) -> None:
    """Weathering streaks run down an upright round body from its top `tall` up, soaked into it
    so it shows through."""
    u, v, z = centre
    for _ in range(count):
        t = rng.uniform(-2.0, 0.55)
        wide = rng.uniform(0.12, 0.3)
        reach = rng.uniform(0.15, 0.6) * tall
        top = z + tall - 0.2
        corners = []
        for tt, h in (
            (t - wide / r, top),
            (t + wide / r, top),
            (t + wide / r * 0.3, top - reach),
            (t - wide / r * 0.3, top - reach),
        ):
            corners.append(f.at(u + r * 1.005 * math.cos(tt), v + r * 1.005 * math.sin(tt), h))
        p.glaze(corners, colour, rng.uniform(0.12, 0.26))


def _cement_heap(
    p: Painter,
    f: Frame,
    centre: tuple[float, float],
    radius: tuple[float, float],
    high: float,
    colours: tuple[tuple[RGB, float], ...],
    rng: random.Random,
    lump: float = 0.16,
    density: float = 3.0,
) -> None:
    """A tipped heap of lumps at `centre`, `radius` metres round along u and v and `high` tall at
    its rounded crest: lumpy facets toned by the light, lumps of `colours` (colour, share) on it
    `density` to the square metre, and lumps rolled off round its foot."""
    cu, cv = centre
    ru, rv = radius
    rings, turns = 7, 28
    phase = rng.uniform(0, 2 * math.pi)
    bumps = {(i, j): rng.uniform(-0.1, 0.1) for i in range(rings + 1) for j in range(turns)}
    base = colours[0][0]

    def lift(t: float, a: float) -> float:
        cone = (1 - t) ** 1.25 if t > 0.12 else 0.85 + 0.15 * (1 - (t / 0.12) ** 2) * 0.88
        return high * min(cone, (1 - t) ** 1.25 + 0.03) * (1 + 0.12 * math.sin(2 * a + phase) * t)

    def at(i: int, j: int) -> Vec:
        t = i / rings
        a = 2 * math.pi * j / turns
        wobble = 1 + 0.07 * math.sin(3 * a + phase)
        h = lift(t, a) * (1 + bumps[(i, j % turns)] * t * (1 - t) * 3)
        return cu + ru * t * wobble * math.cos(a), cv + rv * t * wobble * math.sin(a), h

    for _ in range(int(ru * rv * density * 0.6)):
        a = rng.uniform(0, 2 * math.pi)
        t = rng.uniform(0.98, 1.25)
        x, y = f.at(cu + ru * t * math.cos(a), cv + rv * t * math.sin(a))
        r = rng.uniform(0.5, 1.0) * lump * M
        p.blob(
            x - r * 1.3, y - r * 0.9, x + r * 1.3, y + r * 0.7, shade(base, rng.uniform(0.66, 0.95))
        )
    facets = []
    for i in range(rings):
        for j in range(turns):
            quad = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
            if i == 0:
                quad = [at(0, 0), at(1, j), at(1, j + 1)]
            n = _normal(quad)
            if n[2] < 0:
                n = (-n[0], -n[1], -n[2])
            if _dot(n, _towards()) <= 0:
                continue
            facets.append((sum(_dot(q, _towards()) for q in quad) / len(quad), quad, n))
    shown = []
    for _, quad, n in sorted(facets, key=lambda item: item[0]):
        tone = 1.0 + (_tone(n) - 0.93) * 2.0
        p.polygon([f.at(*q) for q in quad], shade(base, tone))
        shown.append((quad, tone))
    for quad, tone in shown:
        corners = [f.at(*q) for q in quad]
        area = (
            abs(
                sum(
                    a[0] * b[1] - b[0] * a[1]
                    for a, b in zip(corners, corners[1:] + corners[:1], strict=True)
                )
            )
            / 2
            / (M * M)
        )
        for _ in range(max(1, round(area * density * rng.uniform(0.7, 1.3)))):
            w = [rng.random() ** 2 for _ in corners]
            total = sum(w)
            x = sum(c[0] * k for c, k in zip(corners, w, strict=True)) / total
            y = sum(c[1] * k for c, k in zip(corners, w, strict=True)) / total
            pick, acc, tint = rng.random(), 0.0, base
            for colour, share in colours:
                acc += share
                if pick <= acc:
                    tint = colour
                    break
            r = rng.uniform(0.6, 1.1) * lump * M
            p.blob(x - r * 1.1, y - r * 0.4, x + r * 1.2, y + r * 0.9, shade(tint, tone * 0.8))
            p.blob(
                x - r * 1.2,
                y - r * 0.9,
                x + r * 0.9,
                y + r * 0.5,
                shade(tint, tone * rng.uniform(0.94, 1.08)),
            )


# Goods, wagons and people.


def _cement_sack(
    p: Painter, f: Frame, u: float, v: float, z: float, along_u: bool, colour: RGB
) -> None:
    """A filled sack of cement lying at (u, v, z), 0.8 m long and plump: its sides, a pillowed top
    lit along its crown, and its sewn end darker."""
    long, wide, high = 0.8, 0.48, 0.25
    hl, hw = (long / 2, wide / 2) if along_u else (wide / 2, long / 2)
    _cement_box(p, f, (u - hl, u + hl, v - hw, v + hw), (z, z + high * 0.75), colour, None, None)
    r = 0.06
    top = [
        (u - hl + r, v - hw),
        (u + hl - r, v - hw),
        (u + hl, v - hw + r),
        (u + hl, v + hw - r),
        (u + hl - r, v + hw),
        (u - hl + r, v + hw),
        (u - hl, v + hw - r),
        (u - hl, v - hw + r),
    ]
    p.polygon(
        [f.at(a, b, z + high * 0.75) for a, b in top], shade(colour, 1.06), shade(colour, 0.7)
    )
    crown = [(u - hl * 0.6, v - hw * 0.45), (u + hl * 0.6, v - hw * 0.45)]
    if not along_u:
        crown = [(u - hl * 0.45, v - hw * 0.6), (u - hl * 0.45, v + hw * 0.6)]
    _rod3(p, f, (*crown[0], z + high), (*crown[1], z + high), 0.16, shade(colour, 1.15))
    if along_u:
        _rod3(
            p,
            f,
            (u + hl - 0.07, v - hw, z + 0.03),
            (u + hl - 0.07, v - hw, z + high * 0.72),
            0.07,
            shade(colour, 0.66),
        )
    else:
        _rod3(
            p,
            f,
            (u + hl, v - hw + 0.07, z + 0.03),
            (u + hl, v - hw + 0.07, z + high * 0.72),
            0.07,
            shade(colour, 0.6),
        )


def _cement_sacks(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z: float,
    size: tuple[int, int, int],
    along_u: bool,
    rng: random.Random,
) -> None:
    """A stack of sacks of cement laid in bonded courses from (u, v, z): `size` sacks along u,
    along v and courses high, paper and jute sacks mixed, the top course a sack or two short."""
    nu, nv, layers = size
    du, dv = (0.82, 0.5) if along_u else (0.5, 0.82)
    for layer in range(layers):
        cells = [(i, j) for j in reversed(range(nv)) for i in range(nu)]
        for i, j in cells:
            if layer == layers - 1 and layers > 1 and rng.random() < 0.3:
                continue
            colour = CEMENT_PAPER if rng.random() < 0.6 else CEMENT_JUTE
            colour = shade(colour, rng.uniform(0.94, 1.04))
            _cement_sack(
                p, f, u + i * du + du / 2, v + j * dv + dv / 2, z + layer * 0.24, along_u, colour
            )


def _cement_worker(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB = (196, 194, 186),
    z: float = 0.0,
    sack: bool = False,
    shovel: bool = False,
    cap: RGB = (90, 86, 82),
) -> None:
    """A works hand 1.75 m tall standing at (u, v, z), his clothes white with cement dust: a sack
    of cement on his shoulder if `sack`, a shovel in his hands if `shovel`."""
    x, y = f.at(u, v, z)
    legs = (150, 148, 142)
    if shovel:
        _bar(p, (x - 0.8 * M, y + 0.05 * M), (x + 0.15 * M, y - 1.15 * M), 0.07 * M, (150, 116, 78))
        p.polygon(
            [
                (x - 0.98 * M, y + 0.1 * M),
                (x - 0.64 * M, y + 0.12 * M),
                (x - 0.72 * M, y - 0.18 * M),
                (x - 1.0 * M, y - 0.18 * M),
            ],
            (112, 114, 118),
        )
    _bar(p, (x - 0.1 * M, y), (x - 0.1 * M, y - 0.82 * M), 0.16 * M, shade(legs, 0.9))
    _bar(p, (x + 0.1 * M, y), (x + 0.1 * M, y - 0.82 * M), 0.16 * M, shade(legs, 0.72))
    body = [(-0.24, 0.78), (0.24, 0.78), (0.22, 1.46), (-0.22, 1.46)]
    p.polygon([(x + a * M, y - b * M) for a, b in body], coat)
    dark = [(0.05, 0.78), (0.24, 0.78), (0.22, 1.46), (0.05, 1.46)]
    p.polygon([(x + a * M, y - b * M) for a, b in dark], shade(coat, 0.78))
    _bar(p, (x - 0.27 * M, y - 1.42 * M), (x - 0.3 * M, y - 0.86 * M), 0.11 * M, coat)
    _bar(p, (x + 0.27 * M, y - 1.42 * M), (x + 0.3 * M, y - 0.86 * M), 0.11 * M, shade(coat, 0.78))
    p.blob(x - 0.12 * M, y - 1.72 * M, x + 0.12 * M, y - 1.45 * M, CEMENT_SKIN)
    p.blob(x - 0.15 * M, y - 1.8 * M, x + 0.17 * M, y - 1.64 * M, cap)
    if sack:
        p.polygon(
            [
                (x - 0.5 * M, y - 1.5 * M),
                (x + 0.1 * M, y - 1.78 * M),
                (x + 0.32 * M, y - 1.58 * M),
                (x - 0.3 * M, y - 1.3 * M),
            ],
            CEMENT_PAPER,
        )
        p.polygon(
            [
                (x - 0.3 * M, y - 1.3 * M),
                (x + 0.32 * M, y - 1.58 * M),
                (x + 0.3 * M, y - 1.48 * M),
                (x - 0.3 * M, y - 1.2 * M),
            ],
            shade(CEMENT_PAPER, 0.8),
        )


def _cement_rails(
    p: Painter, f: Frame, a: tuple[float, float], b: tuple[float, float], gauge: float = 0.6
) -> None:
    """A narrow-gauge tramway from `a` to `b` (u, v) on the ground: light sleepers every 0.7 m and
    two rails `gauge` apart."""
    (u0, v0), (u1, v1) = a, b
    length = math.hypot(u1 - u0, v1 - v0)
    du, dv = (u1 - u0) / length, (v1 - v0) / length
    nu, nv = -dv, du
    half = gauge / 2 + 0.35
    for s in np.arange(0.3, length, 0.7):
        cu, cv = u0 + du * s, v0 + dv * s
        _bar(
            p,
            f.at(cu - nu * half, cv - nv * half, 0.03),
            f.at(cu + nu * half, cv + nv * half, 0.03),
            0.18 * M,
            (96, 80, 62),
        )
    for side in (-gauge / 2, gauge / 2):
        q0 = (u0 + nu * side, v0 + nv * side, 0.08)
        q1 = (u1 + nu * side, v1 + nv * side, 0.08)
        _rod3(p, f, q0, q1, 0.07, (92, 88, 86))
        _rod3(p, f, (q0[0], q0[1], 0.11), (q1[0], q1[1], 0.11), 0.04, (170, 168, 166))


def _cement_tip_wagon(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    along_u: bool,
    load: RGB | None,
    rng: random.Random,
    z: float = 0.0,
) -> None:
    """A narrow-gauge tip wagon standing at (u, v, z): a V-shaped iron skip on its rocker over a
    little four-wheeled frame, heaped with lumps of `load` if given."""
    at = _straight(u, v, z) if along_u else (lambda a, s, h: (u + s, v + a, z + h))
    skip = (104, 96, 88)
    for a in (-0.45, 0.45):
        for s in (-0.42, 0.42):
            _cylinder(p, f, at(a, s - 0.05, 0.2), at(a, s + 0.05, 0.2), 0.2, (50, 48, 48), steps=8)
    _block(p, f, at, (-0.7, 0.7), (-0.4, 0.4), (0.25, 0.4), CEMENT_IRON, None, 0.7)
    sides = [
        [at(-0.75, -0.62, 1.2), at(0.75, -0.62, 1.2), at(0.75, 0.0, 0.45), at(-0.75, 0.0, 0.45)],
        [at(-0.75, 0.0, 0.45), at(0.75, 0.0, 0.45), at(0.75, 0.62, 1.2), at(-0.75, 0.62, 1.2)],
    ]
    for quad in sides:
        _face(p, f, quad, skip, 0.7)
    end = [at(0.75, -0.62, 1.2), at(0.75, 0.62, 1.2), at(0.75, 0.0, 0.45)]
    _face(p, f, end, shade(skip, 0.92), 0.7)
    if along_u:
        _face(p, f, [at(-0.75, -0.62, 1.2), at(-0.75, 0.62, 1.2), at(-0.75, 0.0, 0.45)], skip, 0.7)
    _rod3(p, f, at(-0.75, -0.62, 1.2), at(0.75, -0.62, 1.2), 0.08, shade(skip, 0.7))
    if load is not None:
        x, y = f.at(*at(0, 0, 1.25))
        p.blob(x - 0.75 * M, y - 0.35 * M, x + 0.75 * M, y + 0.3 * M, shade(load, 0.9))
        for _ in range(14):
            dx, dy = rng.uniform(-0.55, 0.55), rng.uniform(-0.3, 0.12)
            r = rng.uniform(0.1, 0.18) * M
            q = (x + dx * M, y + dy * M)
            p.blob(
                q[0] - r,
                q[1] - r * 0.8,
                q[0] + r,
                q[1] + r * 0.8,
                shade(load, rng.uniform(0.86, 1.08)),
            )


def _cement_cart(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A two-horse dray of the works standing along u at (u, v), its horses towards -u, loaded with
    sacks of cement."""
    at = _straight(u, v)
    body = (92, 84, 70)
    _lux_horse(p, f, lambda a, s, h: at(-a - 3.0, s - 0.9 * 0, h), (118, 80, 52), (40, 32, 28))
    for a in (0.6, 3.0):
        _lux_wheel(p, f, at, a, 0.78, 0.5 if a < 1 else 0.44, body)
    _block(p, f, at, (0.0, 3.6), (-0.74, 0.74), (0.88, 1.06), body, shade(body, 1.2), 0.7)
    for k in range(4):
        for j in range(2):
            colour = shade(CEMENT_PAPER if (k + j) % 3 else CEMENT_JUTE, rng.uniform(0.95, 1.04))
            _cement_sack(p, f, u + 0.5 + 0.84 * k, v + 0.26 - 0.5 * j, 1.06, True, colour)
    for k in range(3):
        _cement_sack(p, f, u + 0.9 + 0.84 * k, v + 0.0, 1.3, True, shade(CEMENT_PAPER, 1.02))
    for side in (-0.42, 0.42):
        _rod3(p, f, at(0.1, side, 1.0), at(-2.2, side * 0.8, 1.25), 0.07, (70, 56, 44))
    for a in (0.6, 3.0):
        _lux_wheel(p, f, at, a, -0.78, 0.5 if a < 1 else 0.44, body)


# The small works: shaft kilns.

SMALL_BANK = (8.0, 18.0, 14.0, 19.0)
SMALL_BANK_HIGH = 3.4
SMALL_STAGE = 12.4
SMALL_KILNS = ((10.6, 16.5), (15.4, 16.5))
SMALL_MILL = (18.5, 24.5, 12.0, 17.5)
SMALL_MILL_EAVE = 6.6
SMALL_SILOS = ((24.0, 9.0),)


def _cement_shaft_kiln(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z: tuple[float, float],
    r: tuple[float, float],
    rng: random.Random,
) -> None:
    """A round shaft kiln of brick rising from `z[0]` to `z[1]`, tapering from `r[0]` to `r[1]`:
    red brick blackened by its fire towards the top, iron hoops binding it, pale with dust."""
    z0, z1 = z
    r0, r1 = r
    _cylinder(p, f, (u, v, z0), (u, v, z1), r0, CEMENT_FIREBRICK, r1=r1, steps=18, gloss=0.08)
    _cylinder(
        p,
        f,
        (u, v, z1 - (z1 - z0) * 0.3),
        (u, v, z1),
        r0 + (r1 - r0) * 0.7 + 0.01,
        shade(CEMENT_FIREBRICK, 0.72),
        r1=r1 + 0.01,
        steps=18,
    )
    for k in range(1, 6):
        h = z0 + (z1 - z0) * k / 6
        rr = r0 + (r1 - r0) * (h - z0) / (z1 - z0) + 0.04
        _cement_ring(p, f, (u, v, h), rr, 0.12, CEMENT_IRON)


def _cement_crown(p: Painter, f: Frame, u: float, v: float, z: float, r: float) -> None:
    """The crown of a shaft kiln standing up through its charging stage at `z`: a ring of brick
    and an iron cowl over the charging hole."""
    _cylinder(
        p, f, (u, v, z), (u, v, z + 1.1), r, shade(CEMENT_FIREBRICK, 0.8), cap=CEMENT_SOOT, steps=18
    )
    _cylinder(
        p, f, (u, v, z + 1.1), (u, v, z + 1.35), r + 0.12, CEMENT_STOCK, cap=CEMENT_SOOT, steps=18
    )
    _cylinder(
        p,
        f,
        (u, v, z + 1.35),
        (u, v, z + 2.6),
        r * 0.55,
        CEMENT_IRON,
        r1=r * 0.3,
        cap=(30, 28, 30),
        steps=14,
    )


def _cement_rail_fence(p: Painter, f: Frame, a: Vec, b: Vec, colour: RGB = (210, 206, 196)) -> None:
    """A light handrail on posts from `a` to `b`."""
    length = math.dist(a[:2], b[:2])
    posts = max(2, round(length / 1.6) + 1)
    for k in range(posts):
        t = k / (posts - 1)
        q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2])
        _rod3(p, f, q, (q[0], q[1], q[2] + 1.0), 0.07, shade(colour, 0.8))
    for h in (0.55, 1.0):
        _rod3(p, f, (a[0], a[1], a[2] + h), (b[0], b[1], b[2] + h), 0.06, colour)


def _cement_hoist(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], top: float, rng: random.Random
) -> None:
    """A timber hoist tower lifting tip wagons of stone and coal to a charging stage: four braced
    posts, a cage with a wagon in it halfway up, and a pulley wheel at its head."""
    u0, u1, v0, v1 = ground
    post = CEMENT_TIMBER
    corners = [(u0, v1), (u0, v0), (u1, v1), (u1, v0)]
    for cu, cv in corners[:1]:
        _rod3(p, f, (cu, cv, 0), (cu, cv, top), 0.26, shade(post, 0.8))
    for z0 in np.arange(0.0, top - 1.0, 2.6):
        z1 = min(top, z0 + 2.6)
        _rod3(p, f, (u0, v1, z0), (u1, v1, z1), 0.1, shade(post, 0.75))
        _rod3(p, f, (u1, v1, z0), (u1, v0, z1), 0.1, shade(post, 0.7))
    cage = top * 0.48
    _cement_box(
        p,
        f,
        (u0 + 0.15, u1 - 0.15, v0 + 0.15, v1 - 0.15),
        (cage - 0.15, cage),
        CEMENT_TIMBER,
        shade(CEMENT_TIMBER, 1.1),
    )
    _cement_tip_wagon(p, f, (u0 + u1) / 2, (v0 + v1) / 2, False, CEMENT_LIMESTONE, rng, cage)
    for cu, cv in corners[1:]:
        _rod3(p, f, (cu, cv, 0), (cu, cv, top), 0.26, post)
    for z0 in np.arange(0.0, top - 1.0, 2.6):
        z1 = min(top, z0 + 2.6)
        _rod3(p, f, (u0, v0, z0), (u1, v0, z1), 0.1, shade(post, 1.05))
        _rod3(p, f, (u0, v0, z1), (u1, v0, z0), 0.08, shade(post, 0.95))
    _cement_box(
        p, f, (u0 - 0.2, u1 + 0.2, v0 - 0.2, v1 + 0.2), (top, top + 0.35), post, shade(post, 1.15)
    )
    hub = ((u0 + u1) / 2, (v0 + v1) / 2, top + 1.3)
    turns = np.linspace(0, 2 * math.pi, 19)
    rim = [(hub[0], hub[1] - 0.95 * math.cos(t), hub[2] + 0.95 * math.sin(t)) for t in turns]
    for q0, q1 in pairwise(rim):
        _rod3(p, f, q0, q1, 0.12, CEMENT_IRON)
    for t in turns[:-1:3]:
        _rod3(
            p,
            f,
            hub,
            (hub[0], hub[1] - 0.9 * math.cos(t), hub[2] + 0.9 * math.sin(t)),
            0.05,
            CEMENT_IRON,
        )
    for side in (v0 + 0.1, v1 - 0.1):
        _rod3(p, f, (hub[0], side, top + 0.3), hub, 0.14, shade(post, 0.9))
    _rod3(
        p,
        f,
        (hub[0], hub[1] - 0.95, hub[2]),
        (hub[0], hub[1] - 0.95, cage + 1.3),
        0.04,
        (40, 40, 42),
    )


def _cement_kiln_bank(p: Painter, f: Frame, rng: random.Random) -> None:
    """The brick bank the shaft kilns stand on, buttressed, with an arched draw hole under each
    kiln where the clinker is raked out still glowing."""
    u0, u1, v0, v1 = SMALL_BANK
    h = SMALL_BANK_HIGH
    lit, side = _hall(p, f, SMALL_BANK, 0, h, CEMENT_FIREBRICK, shade(CEMENT_FIREBRICK, 1.06))
    _cement_brickwork(p, lit, (0, u1 - u0), (0, h), CEMENT_FIREBRICK, rng)
    _cement_brickwork(p, side, (0, v1 - v0), (0, h), CEMENT_FIREBRICK, rng)
    for ku, _ in SMALL_KILNS:
        s = ku - u0
        _flat_on(p, lit, _arched(s - 1.15, s + 1.15, 0, 1.2, 0.95), CEMENT_STOCK)
        _flat_on(p, lit, _arched(s - 0.9, s + 0.9, 0, 1.2, 0.8), (36, 30, 30))
        x, y = lit.at(s, 0.45)
        p.blob(x - 0.7 * M, y - 0.35 * M, x + 0.7 * M, y + 0.25 * M, (190, 70, 30))
        p.blob(x - 0.4 * M, y - 0.2 * M, x + 0.4 * M, y + 0.15 * M, CEMENT_GLOW)
    for s in (0.0, 5.5, 11.0):
        _cement_box(
            p,
            f,
            (u0 + s - 0.35, u0 + s + 0.35, v0 - 0.5, v0),
            (0, h - 0.2),
            shade(CEMENT_FIREBRICK, 0.95),
        )


def _cement_stage(p: Painter, f: Frame, part: str) -> None:
    """The timber charging stage over the kilns' tops, its deck and its back handrail, or its
    front handrails."""
    u0, u1, v0, v1 = SMALL_BANK
    z = SMALL_STAGE
    if part == "deck":
        for cu in (u0 + 0.4, u1 - 0.4):
            _rod3(p, f, (cu, v0 + 0.4, SMALL_BANK_HIGH), (cu, v0 + 0.4, z), 0.3, CEMENT_TIMBER)
        _cement_box(
            p,
            f,
            (u0 - 0.15, u1 + 0.6, v0 - 0.3, v1 + 0.3),
            (z - 0.4, z),
            CEMENT_TIMBER,
            (172, 150, 118),
        )
        for s in np.arange(u0 + 0.1, u1 + 0.6, 0.55):
            _rod3(p, f, (s, v0 - 0.2, z + 0.01), (s, v1 + 0.2, z + 0.01), 0.03, (140, 120, 92))
        _cement_rail_fence(p, f, (u0 + 0.1, v1 + 0.2, z), (u1 + 0.5, v1 + 0.2, z))
    else:
        _cement_rail_fence(p, f, (u1 + 0.5, v0 - 0.2, z), (u1 + 0.5, v1 + 0.2, z))
        _cement_rail_fence(p, f, (u0 + 0.1, v0 - 0.2, z), (u1 + 0.5, v0 - 0.2, z))


def _cement_square_stack(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    w: tuple[float, float],
    tall: float,
    rng: random.Random,
) -> None:
    """A square stack of stock brick tapering from `w[0]` to `w[1]` across up to `tall`, on a
    stone plinth, with bands of red brick, a corbelled cap blackened by soot, and a plume of pale
    smoke."""
    w0, w1 = w
    plinth = 2.6
    _cement_box(
        p,
        f,
        (u - w0 / 2 - 0.3, u + w0 / 2 + 0.3, v - w0 / 2 - 0.3, v + w0 / 2 + 0.3),
        (0, plinth),
        (196, 190, 176),
        (210, 206, 196),
    )
    crown = tall - 1.6

    def half(z: float) -> float:
        return (w0 + (w1 - w0) * (z - plinth) / (crown - plinth)) / 2

    lit = [
        (u - half(plinth), v - half(plinth), plinth),
        (u + half(plinth), v - half(plinth), plinth),
    ]
    lit += [(u + half(crown), v - half(crown), crown), (u - half(crown), v - half(crown), crown)]
    side = [
        (u + half(plinth), v - half(plinth), plinth),
        (u + half(plinth), v + half(plinth), plinth),
    ]
    side += [(u + half(crown), v + half(crown), crown), (u + half(crown), v - half(crown), crown)]
    _face(p, f, lit, CEMENT_STOCK, 0.8)
    _face(p, f, side, CEMENT_STOCK, 0.8)
    z = plinth + 0.5
    while z < crown - 0.2:
        hw = half(z)
        _rod3(p, f, (u - hw, v - hw, z), (u + hw, v - hw, z), 0.03, shade(CEMENT_STOCK, 1.08))
        _rod3(p, f, (u + hw, v - hw, z), (u + hw, v + hw, z), 0.03, shade(CEMENT_STOCK, 0.84))
        z += 0.5
    for zb in (plinth + 0.8, plinth + (crown - plinth) * 0.45, crown - 1.4):
        hw = half(zb) + 0.02
        band = [
            (u - hw, v - hw, zb),
            (u + hw, v - hw, zb),
            (u + hw, v - hw, zb + 0.6),
            (u - hw, v - hw, zb + 0.6),
        ]
        _face(p, f, band, CEMENT_DRESSING)
        band = [
            (u + hw, v - hw, zb),
            (u + hw, v + hw, zb),
            (u + hw, v + hw, zb + 0.6),
            (u + hw, v - hw, zb + 0.6),
        ]
        _face(p, f, band, CEMENT_DRESSING)
    for zs, grow, colour in (
        (crown, 0.25, CEMENT_STOCK),
        (crown + 0.5, 0.4, CEMENT_DRESSING),
        (crown + 1.0, 0.3, CEMENT_SOOT),
    ):
        hw = w1 / 2 + grow
        _cement_box(
            p, f, (u - hw, u + hw, v - hw, v + hw), (zs, zs + 0.5), colour, shade(colour, 0.8)
        )
    hw = w1 / 2 + 0.05
    _cement_box(
        p, f, (u - hw, u + hw, v - hw, v + hw), (tall - 0.1, tall), (36, 32, 32), (24, 22, 22)
    )
    _cement_plume(p, f.at(u + 0.3, v, tall + 0.5), 1.0)


def _cement_bin(
    p: Painter, f: Frame, u: float, v: float, r: float, tall: float, rng: random.Random
) -> None:
    """A round cement bin rendered in its own cement, banded in iron, under a conical slate cap."""
    _cylinder(p, f, (u, v, 0), (u, v, 0.8), r + 0.15, (176, 172, 162), steps=20)
    _cylinder(p, f, (u, v, 0.8), (u, v, tall), r, CEMENT_RENDER, steps=20, gloss=0.06)
    _cement_streaks(p, f, (u, v, 0.8), r, tall - 0.8, (110, 108, 100), rng, 6)
    for k in range(1, 5):
        _cement_ring(p, f, (u, v, 0.8 + (tall - 0.8) * k / 5), r + 0.03, 0.1, (112, 108, 104))
    _cylinder(p, f, (u, v, tall), (u, v, tall + 0.3), r + 0.2, (190, 186, 176), steps=20)
    _cylinder(
        p, f, (u, v, tall + 0.3), (u, v, tall + 2.6), r + 0.25, CEMENT_SLATE, r1=0.05, steps=20
    )
    _rod3(p, f, (u, v, tall + 2.5), (u, v, tall + 3.3), 0.08, CEMENT_IRON)


def _cement_mill_house(p: Painter, f: Frame, rng: random.Random) -> None:
    """The mill house of stock brick under a slate roof, two storeys of round-headed windows on
    its long wall, a door at its end, a loading door in its gable and a louvred vent on its
    ridge."""
    u0, u1, v0, v1 = SMALL_MILL
    eave = SMALL_MILL_EAVE
    lit, side = _hall(p, f, SMALL_MILL, 0, eave, CEMENT_STOCK, None)
    _cement_brickwork(p, lit, (0, u1 - u0), (0, eave), CEMENT_STOCK, rng)
    _cement_brickwork(p, side, (0, v1 - v0), (0, eave), CEMENT_STOCK, rng)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, length, 0, 0.5, (150, 140, 120))
        _pane(p, face, 0, length, eave - 0.35, eave - 0.1, CEMENT_DRESSING)
        _pane(p, face, 0, length, 3.2, 3.42, CEMENT_DRESSING)
    for s in (2.9, 4.9):
        _cement_window(p, lit, s, 1.1, 0.9, 1.9)
    for s in (1.1, 2.9, 4.9):
        _cement_window(p, lit, s, 1.1, 4.0, 1.6)
    _cement_door(p, lit, 1.1, 1.6, 2.6)
    _cement_window(p, side, 1.4, 1.0, 1.0, 1.7)
    _cement_door(p, side, 3.9, 1.6, 2.8)
    _cement_window(p, side, 2.9, 0.9, 4.2, 1.4)
    front, _ = _cement_gable_roof(p, f, SMALL_MILL, eave, 2.8, CEMENT_SLATE, rng, CEMENT_STOCK)
    _cement_roof_dust(p, f, front, 0.35)
    mid = (v0 + v1) / 2
    _cement_vent(
        p,
        f,
        (u0 + 1.5, u0 + 4.5, mid - 0.6, mid + 0.6),
        eave + 2.8,
        2.8 / ((v1 - v0) / 2),
        eave + 3.5,
        True,
        rng,
    )


def _cement_packing_shed(p: Painter, f: Frame, rng: random.Random) -> None:
    """An open-fronted packing shed at the bins' foot on a raised platform, its lean-to roof of
    corrugated iron on iron posts: a spout from the bins filling a sack on the scale, sacks of
    cement stacked high under its roof and out along the front of the platform."""
    u0, u1, v0, v1 = 16.0, 22.7, 5.6, 8.9
    deck = 0.8
    _cement_box(
        p, f, (u0 - 0.3, u1 + 0.3, v0 - 1.8, v1), (0, deck), (170, 164, 150), (196, 192, 182)
    )
    _rod3(p, f, (u0 - 0.3, v0 - 1.8, deck), (u1 + 0.3, v0 - 1.8, deck), 0.1, (120, 100, 80))
    _cement_box(p, f, (u1 - 0.4, u1, v0, v1), (deck, 4.6), CEMENT_STOCK)
    _cement_sacks(p, f, u0 + 0.2, v1 - 1.5, deck, (4, 2, 5), True, rng)
    _rod3(p, f, (u0 + 5.4, v1 - 0.3, 5.0), (u0 + 5.4, v1 - 0.8, 2.1), 0.3, CEMENT_IRON)
    _cement_box(p, f, (u0 + 4.9, u0 + 5.9, v1 - 1.7, v1 - 0.6), (deck, deck + 0.4), CEMENT_IRON)
    _cement_sack(p, f, u0 + 5.4, v1 - 1.15, deck + 0.4, False, CEMENT_PAPER)
    _cement_worker(p, f, u0 + 4.6, v0 + 0.4, z=deck)
    for s in (u0 + 0.2, u0 + 3.8, u1 - 0.2):
        _rod3(p, f, (s, v0 + 0.1, deck), (s, v0 + 0.1, 4.3), 0.14, CEMENT_IRON)
    roof = [
        (u0 - 0.5, v0 - 0.3, 4.25),
        (u1 + 0.5, v0 - 0.3, 4.25),
        (u1 + 0.5, v1 + 0.2, 5.3),
        (u0 - 0.5, v1 + 0.2, 5.3),
    ]
    _face(p, f, roof, (150, 150, 148), 0.75)
    for k in range(1, 14):
        s = u0 - 0.5 + (u1 - u0 + 1) * k / 14
        _rod3(p, f, (s, v0 - 0.3, 4.27), (s, v1 + 0.2, 5.32), 0.05, (176, 176, 172))
    _rod3(p, f, (u0 - 0.5, v0 - 0.3, 4.2), (u1 + 0.5, v0 - 0.3, 4.2), 0.12, (110, 110, 110))
    p.glaze([f.at(*q) for q in roof], CEMENT_DUST, 0.4)
    _cement_sacks(p, f, u0 + 0.1, v0 - 1.7, deck, (3, 2, 4), True, rng)
    _cement_sacks(p, f, u0 + 2.8, v0 - 1.7, deck, (3, 1, 3), True, rng)
    _cement_sacks(p, f, u0 + 5.2, v0 - 1.7, deck, (2, 2, 2), True, rng)


def cement_works() -> Sprite:
    """A Victorian Portland cement works dusted pale with its cement: a pair of round brick shaft
    kilns bound in iron on a kiln bank, the clinker glowing in their draw holes, a timber charging
    stage over their smoking crowns fed by a hoist tower lifting tip wagons from the limestone
    heap; a mill house of stock brick under a dusty slate roof, a square stack smoking, a rendered
    cement bin under a conical cap, and an open packing shed at its foot with sacks of cement
    stacked high and a dray being loaded."""
    rng = random.Random(1851)
    p, f = _cement_canvas(64, 64, (32, 44), (14.0, 11.0))
    _cement_ground(
        p,
        f,
        [
            (3.0, 5.5),
            (10.0, 4.0),
            (16.0, 8.0),
            (17.0, 11.5),
            (14.0, 13.6),
            (4.0, 14.5),
            (2.0, 11.0),
        ],
        "earth",
        0.35,
        3,
    )
    _cement_ground(
        p,
        f,
        [
            (14.0, 8.0),
            (17.0, 2.5),
            (21.0, 0.5),
            (25.0, 4.0),
            (25.5, 8.5),
            (22.0, 10.0),
            (16.0, 11.0),
        ],
        "setts",
        0.3,
        5,
    )
    _cement_shadow(p, f, [(18.0, 13.0), (19.5, 13.5), (19.5, 19.5), (18.0, 19.0)], 0.2)
    _cement_square_stack(p, f, 15.0, 21.0, (1.7, 1.15), 20.0, rng)
    _cement_hoist(p, f, (5.0, 8.0, 14.6, 18.4), SMALL_STAGE + 1.0, rng)
    _cement_kiln_bank(p, f, rng)
    for ku, kv in SMALL_KILNS:
        _cement_shaft_kiln(p, f, ku, kv, (SMALL_BANK_HIGH, SMALL_STAGE - 0.4), (2.3, 1.85), rng)
    _cement_stage(p, f, "deck")
    for ku, kv in SMALL_KILNS:
        _cement_crown(p, f, ku, kv, SMALL_STAGE, 1.75)
    _cement_stage(p, f, "front")
    for ku, kv in SMALL_KILNS:
        _cement_plume(p, f.at(ku + 0.3, kv, SMALL_STAGE + 3.0), 0.7)
    _cement_mill_house(p, f, rng)
    for su, sv in sorted(SMALL_SILOS, key=lambda s: s[0] - s[1]):
        _cement_bin(p, f, su, sv, 2.35, 11.0, rng)
    _cement_packing_shed(p, f, rng)
    _cement_rails(p, f, (6.5, 7.0), (6.5, 14.6))
    _cement_heap(p, f, (4.5, 6.5), (2.4, 2.4), 2.2, LIMESTONE_LUMPS, rng, 0.2, 2.5)
    _cement_tip_wagon(p, f, 6.5, 10.6, False, CEMENT_LIMESTONE, rng)
    _cement_heap(p, f, (9.6, 10.0), (1.5, 1.3), 1.1, COAL_LUMPS, rng, 0.1, 6)
    _cement_heap(p, f, (12.6, 11.6), (1.2, 1.0), 0.9, CLINKER_LUMPS, rng, 0.09, 6)
    _cement_cart(p, f, 17.0, 1.5, rng)
    _cement_worker(p, f, 8.2, 8.6, shovel=True)
    _cement_worker(p, f, 5.6, 9.2)
    _cement_worker(p, f, 16.2, 3.6, sack=True)
    _cement_worker(p, f, 14.0, 9.0, coat=(170, 168, 160))
    _cement_dust_over(p, f, [(13.0, 16.5, 8.0, 7.0), (21.0, 12.0, 6.0, 5.0)], 0.3)
    _cement_haze(p, 0.12)
    return p.sprite()


# The big works: a rotary kiln.

CEMENT_PIER: RGB = (184, 180, 170)


def _cement_tube_ring(
    p: Painter, f: Frame, centre: Vec, axis: Vec, r: float, wide: float, colour: RGB
) -> None:
    """A band `r` round a tube running along `axis` at `centre`, on the side facing the viewer."""
    e1 = _unit(_cross(axis, (0.0, 0.0, 1.0)))
    e2 = _cross(axis, e1)
    points = []
    for t in np.linspace(0, 2 * math.pi, 37):
        n = _plus(_plus((0.0, 0.0, 0.0), e1, math.cos(t)), e2, math.sin(t))
        points.append((_plus(centre, n, r), _dot(n, _towards()) > 0.02))
    for (q0, s0), (q1, s1) in pairwise(points):
        if s0 and s1:
            _rod3(p, f, q0, q1, wide, colour)


def _cement_rotary_kiln(
    p: Painter,
    f: Frame,
    at: float,
    ends: tuple[float, float],
    z: tuple[float, float],
    r: float,
    piers: tuple[float, ...],
    gear: float,
    rng: random.Random,
    along_u: bool = False,
) -> None:
    """A rotary kiln: a long tube of rusted steel plate `r` round lying along v at u = `at`, or
    along u at v = `at` if `along_u`, sloping from its feed end at `ends[1]`, `z[1]` up, down to
    its firing end at `ends[0]`, `z[0]` up; riding on steel tyres over the rollers of concrete
    piers at `piers` along it, turned by a girth gear at `gear`, with pale cement dust lying along
    it."""
    v0, v1 = ends
    z0, z1 = z

    def ground(across: float, along: float) -> tuple[float, float]:
        return (along, across) if along_u else (across, along)

    def box(
        across: tuple[float, float], along: tuple[float, float]
    ) -> tuple[float, float, float, float]:
        return (*along, *across) if along_u else (*across, *along)

    def axis(s: float) -> Vec:
        return (*ground(at, s), z0 + (z1 - z0) * (s - v0) / (v1 - v0))

    w = _unit((*ground(0.0, v1 - v0), z1 - z0))
    for pv in sorted(piers, reverse=not along_u):
        top = axis(pv)[2] - r - 0.62
        _cement_box(
            p,
            f,
            box((at - 1.5, at + 1.5), (pv - 0.8, pv + 0.8)),
            (0, top - 0.3),
            CEMENT_PIER,
            shade(CEMENT_PIER, 1.08),
        )
        _cement_box(
            p,
            f,
            box((at - 1.75, at + 1.75), (pv - 0.95, pv + 0.95)),
            (top - 0.3, top),
            shade(CEMENT_PIER, 1.02),
            shade(CEMENT_PIER, 1.1),
        )
        for side in (0.95, -0.95) if along_u else (-0.95, 0.95):
            _cement_box(
                p,
                f,
                box((at + side - 0.3, at + side + 0.3), (pv - 0.75, pv + 0.75)),
                (top, top + 0.3),
                CEMENT_IRON,
            )
            _cylinder(
                p,
                f,
                (*ground(at + side, pv - 0.5), top + 0.45),
                (*ground(at + side, pv + 0.5), top + 0.45),
                0.3,
                (110, 108, 106),
                steps=10,
            )
    stops = sorted(
        [
            v0,
            v1,
            *[pv - 0.34 for pv in piers],
            *[pv + 0.34 for pv in piers],
            gear - 0.2,
            gear + 0.2,
        ],
        reverse=not along_u,
    )
    rings = {pv: "tyre" for pv in piers} | {gear: "gear"}
    for s0, s1 in pairwise(stops):
        lo, hi = min(s0, s1), max(s0, s1)
        mid = (hi + lo) / 2
        kind = next((rings[c] for c in rings if abs(c - mid) < 0.5), None)
        if kind == "tyre":
            _cylinder(p, f, axis(lo), axis(hi), r + 0.2, CEMENT_TYRE, steps=24, gloss=0.35)
            _cement_tube_ring(p, f, axis(lo), w, r + 0.2, 0.06, shade(CEMENT_TYRE, 0.6))
            continue
        if kind == "gear":
            _cylinder(p, f, axis(lo), axis(hi), r + 0.5, (66, 64, 64), steps=40, gloss=0.2)
            _cement_tube_ring(p, f, axis(lo), w, r + 0.5, 0.08, (40, 38, 38))
            continue
        _cylinder(p, f, axis(lo), axis(hi), r, CEMENT_SHELL, steps=24, gloss=0.08)
        a = lo + 1.2
        while a < hi - 0.4:
            _cement_tube_ring(p, f, axis(a), w, r + 0.01, 0.05, shade(CEMENT_SHELL, 0.72))
            a += 2.4
        e1 = _unit(_cross(w, (0.0, 0.0, 1.0)))
        if _dot(e1, _towards()) < 0:
            e1 = (-e1[0], -e1[1], -e1[2])
        e2 = _cross(w, e1)
        for _ in range(int((hi - lo) / 1.5)):
            spot = rng.uniform(lo + 0.2, hi - 0.4)
            t = rng.uniform(-0.9, 0.5)
            n = _plus(_plus((0.0, 0.0, 0.0), e1, math.cos(t)), e2, math.sin(t))
            q = _plus(axis(spot), n, r * 1.01)
            _rod3(
                p,
                f,
                q,
                _plus(q, w, rng.uniform(0.4, 1.2)),
                rng.uniform(0.15, 0.35),
                shade((168, 96, 60), rng.uniform(0.8, 1.05)),
            )
        if v1 in (lo, hi):
            end = axis(v1 - math.copysign(0.04, v1 - v0))
            _cement_tube_ring(p, f, end, w, r + 0.22, 0.32, (70, 68, 66))
            _cement_tube_ring(p, f, end, w, r + 0.4, 0.1, (46, 44, 44))
        for t, wide, tone in ((1.75, 0.5, 0.96), (1.45, 0.35, 1.0)):
            n = _plus(_plus((0.0, 0.0, 0.0), e1, math.cos(t)), e2, math.sin(t))
            _rod3(
                p,
                f,
                _plus(axis(lo + 0.05), n, r * 0.98),
                _plus(axis(hi - 0.05), n, r * 0.98),
                wide,
                shade(CEMENT_DUST, tone * 0.92),
            )


def _cement_firing_hood(
    p: Painter, f: Frame, u: float, v: float, z: float, r: float, rng: random.Random
) -> None:
    """The firing hood of brick closing the lower end at (u, v) of a rotary kiln lying along u,
    its axis `z` up: on its end wall an arched door, a sight hole glowing white-hot and the
    clinker falling glowing out of the cooler chute; behind it a hopper of powdered coal on iron
    legs with the coal burner pipe going in."""
    ground = (u - 0.4, u + 3.4, v - 2.6, v + 2.6)
    high = z + r + 1.5
    hop = (u + 0.6, u + 2.2, v + 3.2, v + 4.6)
    for cu, cv in (
        (hop[0] + 0.1, hop[3] - 0.1),
        (hop[0] + 0.1, hop[2] + 0.1),
        (hop[1] - 0.1, hop[3] - 0.1),
        (hop[1] - 0.1, hop[2] + 0.1),
    ):
        _rod3(p, f, (cu, cv, 0), (cu, cv, z + 0.4), 0.14, CEMENT_IRON)
    _cement_box(p, f, hop, (z + 0.4, z + 2.0), (92, 94, 98), (70, 70, 74))
    _rod3(p, f, (u + 1.4, v + 3.6, z + 0.6), (u + 1.4, v + 2.6, z), 0.32, (80, 80, 84))
    _rod3(p, f, (u + 1.4, v + 3.6, z + 0.6), (u + 1.4, v + 2.6, z), 0.12, (120, 120, 124))
    lit, side = _hall(p, f, ground, 0, high, CEMENT_FIREBRICK, shade(CEMENT_FIREBRICK, 0.9))
    _cement_brickwork(p, lit, (0, 3.8), (0, high), CEMENT_FIREBRICK, rng)
    _cement_brickwork(p, side, (0, 5.2), (0, high), CEMENT_FIREBRICK, rng)
    _pane(p, lit, 0, 3.8, high - 1.6, high, CEMENT_SOOT, k=1.3)
    _pane(p, side, 0, 5.2, high - 1.6, high, CEMENT_SOOT, k=1.3)
    _cement_box(
        p,
        f,
        (ground[0] - 0.15, ground[1] + 0.15, ground[2] - 0.15, ground[3] + 0.15),
        (high, high + 0.3),
        (150, 146, 140),
        (170, 166, 160),
    )
    _cement_door(p, side, 1.0, 1.3, 2.4, CEMENT_IRON)
    x, y = side.at(2.6, z)
    p.blob(x - 0.5 * M, y - 0.5 * M, x + 0.5 * M, y + 0.5 * M, (40, 34, 32))
    p.blob(x - 0.34 * M, y - 0.34 * M, x + 0.34 * M, y + 0.34 * M, CEMENT_GLOW)
    p.blob(x - 0.17 * M, y - 0.17 * M, x + 0.17 * M, y + 0.17 * M, CEMENT_HOT)
    s = 4.1
    _flat_on(p, side, _arched(s - 0.8, s + 0.8, 0, 1.2, 0.5), (34, 28, 28))
    x, y = side.at(s, 0.3)
    p.blob(x - 0.55 * M, y - 0.4 * M, x + 0.55 * M, y + 0.25 * M, (200, 70, 30))
    p.blob(x - 0.3 * M, y - 0.25 * M, x + 0.3 * M, y + 0.12 * M, CEMENT_GLOW)
    _cement_rail_fence(
        p, f, (ground[0], ground[2], high + 0.3), (ground[1], ground[2], high + 0.3), (90, 90, 92)
    )
    _cylinder(
        p,
        f,
        (u + 0.8, v + 1.2, high + 0.3),
        (u + 0.8, v + 1.2, high + 2.0),
        0.35,
        CEMENT_IRON,
        cap=(30, 30, 30),
        steps=10,
    )


def _cement_silo(
    p: Painter, f: Frame, u: float, v: float, r: float, tall: float, rng: random.Random
) -> None:
    """A tall silo of concrete cast in rings, `r` round and `tall` high: the joints of its
    slipform every metre or so, rain streaks running from its rim, and a coping at its top."""
    plinth = (176, 172, 162)
    _cylinder(p, f, (u, v, 0), (u, v, 1.0), r + 0.18, plinth, steps=24)
    _cylinder(p, f, (u, v, 1.0), (u, v, tall), r, CEMENT_CONCRETE, steps=24, gloss=0.07)
    level = 2.1
    while level < tall - 0.4:
        _cement_ring(p, f, (u, v, level), r + 0.01, 0.035, shade(CEMENT_CONCRETE, 0.9))
        level += 1.1
    _cement_streaks(p, f, (u, v, 1.0), r, tall - 1.0, (96, 94, 88), rng, 8)
    _cement_streaks(p, f, (u, v, 0.0), r, 3.0, (150, 140, 120), rng, 4)
    _cylinder(
        p,
        f,
        (u, v, tall),
        (u, v, tall + 0.45),
        r + 0.12,
        shade(CEMENT_CONCRETE, 1.04),
        cap=(170, 168, 162),
        steps=24,
    )


def _cement_ladder(
    p: Painter, f: Frame, u: float, v: float, r: float, t: float, z: tuple[float, float]
) -> None:
    """An iron ladder up the side of a round silo `r` round at (u, v), `t` radians round from u,
    from `z[0]` to `z[1]` up, caged in hoops above head height."""
    z0, z1 = z
    iron = (70, 72, 76)
    out = r + 0.12
    for dt in (-0.22 / r, 0.22 / r):
        a = (u + out * math.cos(t + dt), v + out * math.sin(t + dt))
        _rod3(p, f, (*a, z0), (*a, z1), 0.06, iron)
    level = z0 + 0.3
    while level < z1:
        a = (u + out * math.cos(t - 0.22 / r), v + out * math.sin(t - 0.22 / r), level)
        b = (u + out * math.cos(t + 0.22 / r), v + out * math.sin(t + 0.22 / r), level)
        _rod3(p, f, a, b, 0.04, shade(iron, 1.3))
        level += 0.4
    cage = r + 0.85
    level = z0 + 2.6
    while level < z1:
        hoop = [
            (u + cage * math.cos(t + d), v + cage * math.sin(t + d), level)
            for d in np.linspace(-0.3, 0.3, 7)
        ]
        for q0, q1 in pairwise(hoop):
            _rod3(p, f, q0, q1, 0.05, iron)
        level += 1.2
    for d in (-0.3, 0.0, 0.3):
        a = (u + cage * math.cos(t + d), v + cage * math.sin(t + d))
        _rod3(p, f, (*a, z0 + 2.6), (*a, z1), 0.04, iron)


def _cement_silo_row(
    p: Painter,
    f: Frame,
    spots: list[tuple[float, float]],
    r: float,
    tall: float,
    rng: random.Random,
) -> None:
    for su, sv in sorted(spots, key=lambda s: s[0] - s[1]):
        _cement_silo(p, f, su, sv, r, tall, rng)


def _cement_head_house(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    z: float,
    high: float,
    rng: random.Random,
) -> None:
    """The head house over a row of silos where the conveyors fill them: a long shed of
    corrugated iron with a row of windows and a pitched roof."""
    u0, u1, v0, v1 = ground
    sheet = (176, 174, 168)
    lit, side = _hall(p, f, ground, z, z + high, sheet, None)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        s = 0.25
        while s < length:
            _rod(p, face, (s, z + 0.05), (s, z + high - 0.05), 0.04, shade(sheet, 0.86))
            s += 0.45
        s = 1.0
        while s < length - 0.8:
            _pane(p, face, s, s + 0.8, z + high * 0.4, z + high * 0.78, CEMENT_GLASS)
            s += 2.0
    along_u = (u1 - u0) >= (v1 - v0)
    front, _ = _cement_gable_roof(
        p, f, ground, z + high, 0.7, (132, 134, 136), rng, sheet, along_u, "seam"
    )
    _cement_roof_dust(p, f, front, 0.4)


def _cement_hall(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    eave: float,
    rise: float,
    rng: random.Random,
    *,
    lit_windows: tuple[float, ...] = (),
    side_windows: tuple[float, ...] = (),
    lit_doors: tuple[float, ...] = (),
    side_doors: tuple[float, ...] = (),
    floors: tuple[float, ...] = (1.0,),
    tall: float = 2.0,
    along_u: bool = True,
    vent: bool = True,
) -> tuple[Face, Face]:
    """A works hall of yellow stock brick with red brick dressings under a dusty slate roof:
    round-headed windows at `lit_windows` and `side_windows` along its walls on every floor,
    arched doors, a string course at every floor and a louvred ventilator on its ridge."""
    u0, u1, v0, v1 = block
    lit, side = _hall(p, f, block, 0, eave, CEMENT_STOCK, None)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        _cement_brickwork(p, face, (0, length), (0, eave), CEMENT_STOCK, rng)
        _pane(p, face, 0, length, 0, 0.55, (150, 140, 120))
        _pane(p, face, 0, length, eave - 0.4, eave - 0.12, CEMENT_DRESSING)
        for sill in floors[1:]:
            _pane(p, face, 0, length, sill - 0.55, sill - 0.32, CEMENT_DRESSING)
    for face, spots, doors in ((lit, lit_windows, lit_doors), (side, side_windows, side_doors)):
        for s in spots:
            for k, sill in enumerate(floors):
                _cement_window(p, face, s, 1.1, sill, tall if k == 0 else tall * 0.85)
        for s in doors:
            _cement_door(p, face, s, 2.0, 3.0)
    front, _ = _cement_gable_roof(p, f, block, eave, rise, CEMENT_SLATE, rng, CEMENT_STOCK, along_u)
    _cement_roof_dust(p, f, front, 0.35)
    if vent:
        ridge = eave + rise
        if along_u:
            mid = (v0 + v1) / 2
            span = (u1 - u0) * 0.3
            vb = (
                u0 + (u1 - u0) / 2 - span / 2,
                u0 + (u1 - u0) / 2 + span / 2,
                mid - 0.6,
                mid + 0.6,
            )
        else:
            mid = (u0 + u1) / 2
            span = (v1 - v0) * 0.3
            vb = (
                mid - 0.6,
                mid + 0.6,
                v0 + (v1 - v0) / 2 - span / 2,
                v0 + (v1 - v0) / 2 + span / 2,
            )
        deep = (v1 - v0) if along_u else (u1 - u0)
        _cement_vent(p, f, vb, ridge, rise / (deep / 2), ridge + 0.7, along_u, rng)
    return lit, side


def _cement_vent(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    ridge: float,
    pitch: float,
    top: float,
    along_u: bool,
    rng: random.Random,
) -> None:
    """A louvred ventilator astride a roof's ridge `ridge` up over `ground`, its walls standing on
    the roof's two slopes of `pitch` and rising to `top`, under a little slate roof of its own."""
    u0, u1, v0, v1 = ground
    board = (200, 196, 186)
    half = ((v1 - v0) if along_u else (u1 - u0)) / 2
    foot = ridge - half * pitch
    if along_u:
        mid = (v0 + v1) / 2
        flank = [(u0, v0, foot), (u1, v0, foot), (u1, v0, top), (u0, v0, top)]
        end = [(u1, v0, foot), (u1, mid, ridge), (u1, v1, foot), (u1, v1, top), (u1, v0, top)]
    else:
        mid = (u0 + u1) / 2
        end = [(u0, v0, foot), (mid, v0, ridge), (u1, v0, foot), (u1, v0, top), (u0, v0, top)]
        flank = [(u1, v0, foot), (u1, v1, foot), (u1, v1, top), (u1, v0, top)]
    for face in (flank, end):
        _face(p, f, face, board, 0.75)
    louvre = (90, 88, 86)
    for k in range(3):
        z = top - 0.15 - 0.22 * k
        if along_u:
            _rod3(p, f, (u0 + 0.1, v0, z), (u1 - 0.1, v0, z), 0.07, louvre)
            _rod3(p, f, (u1, v0 + 0.1, z), (u1, v1 - 0.1, z), 0.07, shade(louvre, 0.85))
        else:
            _rod3(p, f, (u0 + 0.1, v0, z), (u1 - 0.1, v0, z), 0.07, louvre)
            _rod3(p, f, (u1, v0 + 0.1, z), (u1, v1 - 0.1, z), 0.07, shade(louvre, 0.85))
    _cement_gable_roof(p, f, ground, top, 0.45, CEMENT_SLATE, rng, board, along_u)


def _cement_packing_house(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    eave: float,
    rng: random.Random,
    doors: tuple[float, ...],
    stacks: tuple[tuple[float, tuple[int, int, int]], ...],
) -> None:
    """The packing house where the cement is filled into sacks: a stock brick house under a
    slate roof with loading doors onto a raised platform along its front under an iron canopy,
    and sacks of cement stacked high on the platform at `stacks` (along, size)."""
    u0, u1, v0, _ = block
    lit, _ = _cement_hall(
        p,
        f,
        block,
        eave,
        2.8,
        rng,
        lit_windows=(),
        side_windows=(2.0, 5.0),
        floors=(3.0,),
        tall=1.6,
        vent=False,
    )
    for s in doors:
        _pane(p, lit, s - 1.0, s + 1.0, 1.1, 3.6, (38, 34, 34))
        _pane(p, lit, s - 1.15, s - 1.0, 1.1, 3.75, CEMENT_DRESSING)
        _pane(p, lit, s + 1.0, s + 1.15, 1.1, 3.75, CEMENT_DRESSING)
        _pane(p, lit, s - 1.15, s + 1.15, 3.6, 3.8, CEMENT_DRESSING)
        _pane(p, lit, s + 0.2, s + 1.0, 1.1, 3.6, CEMENT_DOOR)
        for sill in (4.6,):
            _cement_window(p, lit, s, 1.0, sill, 1.4)
    deck = 1.1
    _cement_box(
        p, f, (u0 + 0.2, u1 - 0.2, v0 - 2.6, v0), (0, deck), (168, 162, 150), (196, 192, 182)
    )
    _rod3(p, f, (u0 + 0.2, v0 - 2.6, deck), (u1 - 0.2, v0 - 2.6, deck), 0.12, (120, 100, 80))
    for along, size in stacks:
        _cement_sacks(p, f, u0 + along, v0 - 2.4, deck, size, True, rng)
    for s in np.arange(u0 + 0.6, u1, 3.4):
        _rod3(p, f, (s, v0 - 2.3, deck), (s, v0 - 2.3, 4.0), 0.12, CEMENT_IRON)
    canopy = [(u0, v0 - 2.6, 3.95), (u1, v0 - 2.6, 3.95), (u1, v0, 4.6), (u0, v0, 4.6)]
    _face(p, f, canopy, (146, 148, 150), 0.75)
    for k in range(1, int((u1 - u0) / 0.5)):
        s = u0 + 0.5 * k
        _rod3(p, f, (s, v0 - 2.6, 3.97), (s, v0, 4.62), 0.04, (172, 174, 174))
    _rod3(p, f, (u0, v0 - 2.6, 3.9), (u1, v0 - 2.6, 3.9), 0.12, (100, 100, 102))
    p.glaze([f.at(*q) for q in canopy], CEMENT_DUST, 0.4)


def _cement_flue(p: Painter, f: Frame, a: Vec, b: Vec) -> None:
    """A riveted iron flue from `a` to `b`."""
    _cylinder(p, f, a, b, 0.6, (96, 90, 86), steps=12, gloss=0.1)


BIG_KILN_V = -4.7
BIG_KILN_U = (7.0, -10.6)
BIG_KILN_Z = (3.6, 6.2)
BIG_MILL = (-18.6, -10.6, -8.7, -0.7)
BIG_SILOS = [(-6.4 + 4.8 * k, 5.0) for k in range(4)]
BIG_PACKING = (10.8, 18.8, 4.0, 9.4)


def big_cement_works() -> Sprite:
    """A grown Portland cement works dusted pale with its cement: a rotary kiln of rusted steel
    18 m long on concrete piers sloping down from the mill house to a brick firing hood glowing at
    its foot, turned by a girth gear; a tall mill house of stock brick with a square stack behind
    it, a tramway of tip wagons bringing limestone from the heap beside it, a row of four tall
    concrete silos under a head house behind the kiln, a packing house at their end with sacks of
    cement stacked high on its platform and a dray loading, and heaps of clinker and coal by the
    hood."""
    rng = random.Random(1891)
    p, f = _cement_canvas(70, 62, (35, 44), (0.0, 0.0))
    _cement_ground(
        p,
        f,
        [(5.0, -8.4), (16.2, -8.6), (16.8, -2.8), (12.4, -1.2), (5.2, -1.8)],
        "cinders",
        0.3,
        3,
    )
    _cement_ground(
        p,
        f,
        [
            (-18.8, -0.2),
            (-7.6, -0.3),
            (-7.8, 2.2),
            (-8.8, 8.4),
            (-14.8, 8.4),
            (-15.0, 2.2),
            (-18.6, 2.0),
        ],
        "earth",
        0.35,
        4,
    )
    _cement_ground(p, f, [(9.6, -1.0), (19.0, -1.2), (19.0, 3.8), (10.2, 3.9)], "setts", 0.3, 5)
    _cement_ground(
        p,
        f,
        [(-10.4, -7.2), (5.6, -7.4), (5.8, -2.0), (-10.4, -2.0)],
        "earth",
        0.35,
        6,
        fray=0.6,
    )
    _cement_square_stack(p, f, -16.6, 5.0, (2.2, 1.45), 27.0, rng)
    _cement_flue(p, f, (-16.6, -0.7, 7.2), (-16.6, 3.9, 6.0))
    _cement_heap(p, f, (-11.8, 5.0), (2.6, 3.0), 3.2, LIMESTONE_LUMPS, rng, 0.22, 2.2)
    _cement_rails(p, f, (-18.4, 0.5), (-8.0, 0.5))
    _cement_tip_wagon(p, f, -15.6, 0.5, True, None, rng)
    for tu in (-11.4, -9.5):
        _cement_tip_wagon(p, f, tu, 0.5, True, CEMENT_LIMESTONE, rng)
    _cement_worker(p, f, -13.4, 1.9, shovel=True)
    _cement_worker(p, f, -8.3, 1.4)
    _cement_hall(
        p,
        f,
        BIG_MILL,
        9.5,
        4.0,
        rng,
        lit_windows=(2.0, 6.0),
        side_windows=(1.6, 6.4),
        lit_doors=(4.0,),
        floors=(1.0, 5.4),
        tall=2.4,
    )
    _cement_silo_row(p, f, BIG_SILOS, 2.4, 20.0, rng)
    _cement_ladder(p, f, *BIG_SILOS[-1], 2.4, -0.35, (0.4, 20.4))
    _cement_head_house(p, f, (-9.0, 10.6, 3.1, 6.9), 20.4, 2.6, rng)
    _cement_rotary_kiln(
        p, f, BIG_KILN_V, BIG_KILN_U, BIG_KILN_Z, 1.35, (-7.0, -1.2, 4.4), -4.1, rng, along_u=True
    )
    _cement_firing_hood(p, f, BIG_KILN_U[0], BIG_KILN_V, BIG_KILN_Z[0], 1.35, rng)
    _cement_packing_house(
        p,
        f,
        BIG_PACKING,
        6.4,
        rng,
        (2.3, 5.7),
        ((0.25, (1, 2, 4)), (3.6, (1, 2, 3)), (6.95, (1, 2, 4))),
    )
    _cement_cart(p, f, 15.2, 0.0, rng)
    _cement_worker(p, f, 14.4, 1.1, sack=True)
    _cement_heap(p, f, (12.0, -3.0), (1.6, 1.5), 1.4, CLINKER_LUMPS, rng, 0.1, 6)
    _cement_heap(p, f, (13.4, -7.0), (1.6, 1.4), 1.3, COAL_LUMPS, rng, 0.1, 6)
    _cement_worker(p, f, 10.9, -5.6, shovel=True)
    _cement_worker(p, f, 4.6, -7.4)
    _cement_worker(p, f, 18.2, -1.8, coat=(170, 168, 160))
    _cement_dust_over(
        p, f, [(-2.0, -4.7, 4.0, 7.0), (8.5, -4.7, 5.0, 6.0), (1.0, 5.0, 22.0, 9.0)], 0.3
    )
    _cement_haze(p, 0.12)
    return p.sprite()


# The mega works: a great cement works filling its cell.

type Ground = list[tuple[float, float]]

# How far out from its middle the works' ground may reach, in units of the sprite: a little inside
# the line the scenery keeps a whole-cell works' foot within (scenery.FOOT_REACH, 31 units out),
# so its frayed edge stays off the road.
CEMENT_HEX_HALF = 29.0


def _cement_hexagon(half: float = CEMENT_HEX_HALF) -> Ground:
    """The cell's hexagon `half` units out from its middle, as corners (u, v) in metres."""
    top = half / math.sqrt(3)
    corners = (
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    )
    out = []
    for x, y in corners:
        a, b = x / M, 2 * y / M
        out.append(((a + b) / 2, (a - b) / 2))
    return along_hex(out)


def _cement_clip(shape: Ground, edge: Ground) -> Ground:
    """`shape` cut to the convex outline `edge`."""
    ring = list(zip(edge, edge[1:] + edge[:1], strict=True))
    turn = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in ring) > 0 else -1

    def side(q: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return turn * ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]))

    out = list(shape)
    for a, b in ring:
        given, out = out, []
        for q0, q1 in zip(given, given[1:] + given[:1], strict=True):
            s0, s1 = side(q0, a, b), side(q1, a, b)
            if (s0 >= 0) != (s1 >= 0):
                t = s0 / (s0 - s1)
                out.append((q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t))
            if s1 >= 0:
                out.append(q1)
    return out


def _cement_yard(
    p: Painter,
    f: Frame,
    shape: Ground,
    surface: str,
    dust: float,
    seed: int,
    fray: float = grounds.FRAY,
) -> None:
    """Ground laid over `shape` and dusted, cut to the cell's hexagon a little inside its fence."""
    cut = _cement_clip(shape, _cement_hexagon())
    if len(cut) >= 3:
        _cement_ground(p, f, cut, surface, dust, seed, fray)


def _cement_firing_floor(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    kilns: tuple[float, ...],
    axis: float,
    rng: random.Random,
) -> None:
    """The firing floor closing the lower ends of the kilns at `kilns` along u: a long brick house
    under a slate roof, at each kiln an arched door and a sight hole glowing white-hot, the coal
    burner pipe going in under a hopper of powdered coal, and at its end the clinker falling
    glowing out of the cooler chutes."""
    u0, _, v0, _ = block
    eave = 7.0
    lit, side = _cement_hall(
        p, f, block, eave, 2.6, rng, side_windows=(1.4,), floors=(4.2,), tall=1.6, vent=False
    )
    for ku in kilns:
        s = ku - u0
        _pane(p, lit, s - 1.9, s + 1.9, eave - 1.6, eave - 0.4, CEMENT_SOOT, k=1.3)
        _cement_door(p, lit, s - 1.0, 1.3, 2.5, CEMENT_IRON)
        x, y = lit.at(s + 0.6, axis)
        p.blob(x - 0.55 * M, y - 0.55 * M, x + 0.55 * M, y + 0.55 * M, (40, 34, 32))
        p.blob(x - 0.38 * M, y - 0.38 * M, x + 0.38 * M, y + 0.38 * M, CEMENT_GLOW)
        p.blob(x - 0.18 * M, y - 0.18 * M, x + 0.18 * M, y + 0.18 * M, CEMENT_HOT)
        _cement_window(p, lit, s + 2.4, 0.9, 1.2, 1.8)
    for ku in kilns:
        hop = (ku + 0.9, ku + 2.5, v0 - 2.4, v0 - 1.0)
        for cu, cv in (
            (hop[0] + 0.1, hop[2] + 0.1),
            (hop[1] - 0.1, hop[2] + 0.1),
            (hop[1] - 0.1, hop[3] - 0.1),
        ):
            _rod3(p, f, (cu, cv, 0), (cu, cv, axis + 0.5), 0.14, CEMENT_IRON)
        _cement_box(p, f, hop, (axis + 0.5, axis + 2.1), (92, 94, 98), (70, 70, 74))
        _rod3(p, f, (ku + 1.7, v0 - 1.7, axis + 0.7), (ku + 1.0, v0, axis), 0.32, (80, 80, 84))
    for k, s in enumerate((1.2, 3.0)):
        _flat_on(p, side, _arched(s - 0.6, s + 0.6, 0, 1.1, 0.45), (34, 28, 28))
        x, y = side.at(s, 0.3)
        p.blob(x - 0.45 * M, y - 0.35 * M, x + 0.45 * M, y + 0.22 * M, (200, 70, 30))
        p.blob(
            x - 0.25 * M, y - 0.22 * M, x + 0.25 * M, y + 0.1 * M, CEMENT_GLOW if k else CEMENT_HOT
        )


def _cement_trestle(p: Painter, f: Frame, u: float, v: float, z: float, wide: float) -> None:
    """A steel trestle at (u, v) carrying a conveyor `z` up: two splayed legs braced across."""
    steel = (96, 98, 102)
    half = wide / 2
    foot = half + z * 0.08
    _rod3(p, f, (u - foot, v, 0), (u - half, v, z), 0.2, shade(steel, 1.1))
    h = 0.0
    while h + 2.0 < z:
        q = h + 2.0
        a = half + (z - h) * 0.08
        b = half + (z - q) * 0.08
        _rod3(p, f, (u - a, v, h), (u + b, v, q), 0.07, steel)
        _rod3(p, f, (u + a, v, h), (u - b, v, q), 0.07, steel)
        _rod3(p, f, (u - b, v, q), (u + b, v, q), 0.08, steel)
        h = q
    _rod3(p, f, (u + foot, v, 0), (u + half, v, z), 0.2, shade(steel, 0.85))


def _cement_conveyor(
    p: Painter,
    f: Frame,
    u: float,
    v: tuple[float, float],
    z: tuple[float, float],
    trestles: tuple[float, ...],
    rng: random.Random,
) -> None:
    """An enclosed conveyor gallery of corrugated iron along v at `u`, rising from `z[0]` up at
    `v[0]` to `z[1]` up at `v[1]`, on steel trestles at `trestles` along it, with a row of little
    windows and a pale coat of dust on its roof."""
    v0, v1 = v
    z0, z1 = z
    wide, high = 1.8, 2.0
    sheet = (172, 170, 164)

    def lift(at: float) -> float:
        return z0 + (z1 - z0) * (at - v0) / (v1 - v0)

    for tv in sorted(trestles, reverse=True):
        _cement_trestle(p, f, u, tv, lift(tv) - 0.1, wide + 0.2)
    hu = wide / 2
    side = [(u + hu, v0, z0), (u + hu, v1, z1), (u + hu, v1, z1 + high), (u + hu, v0, z0 + high)]
    _face(p, f, side, sheet, 0.75)
    a = v0 + 0.3
    while a < v1 - 0.1:
        _rod3(
            p,
            f,
            (u + hu, a, lift(a) + 0.08),
            (u + hu, a, lift(a) + high - 0.08),
            0.04,
            shade(sheet, 0.72),
        )
        a += 0.42
    a = v0 + 1.2
    while a < v1 - 1.0:
        corners = [(u + hu, a, lift(a) + 0.8), (u + hu, a + 0.8, lift(a + 0.8) + 0.8)]
        corners += [(u + hu, a + 0.8, lift(a + 0.8) + 1.4), (u + hu, a, lift(a) + 1.4)]
        p.polygon([f.at(*q) for q in corners], CEMENT_GLASS)
        a += 2.6
    roof = [
        (u - hu - 0.15, v0, z0 + high),
        (u + hu + 0.15, v0, z0 + high),
        (u + hu + 0.15, v1, z1 + high),
        (u - hu - 0.15, v1, z1 + high),
    ]
    _face(p, f, roof, (150, 152, 154), 0.7)
    p.glaze([f.at(*q) for q in roof], CEMENT_DUST, 0.45)
    end = [(u - hu, v0, z0), (u + hu, v0, z0), (u + hu, v0, z0 + high), (u - hu, v0, z0 + high)]
    _face(p, f, end, sheet, 0.75)


def _cement_bridge(
    p: Painter, f: Frame, u: tuple[float, float], v: float, z: float, rng: random.Random
) -> None:
    """A level conveyor gallery of corrugated iron along u at `v`, its floor `z` up, with little
    windows along it."""
    u0, u1 = u
    sheet = (172, 170, 164)
    lit, _ = _hall(p, f, (u0, u1, v - 0.9, v + 0.9), z, z + 2.0, sheet, (150, 152, 154))
    s = 0.2
    while s < u1 - u0:
        _rod(p, lit, (s, z + 0.08), (s, z + 1.92), 0.04, shade(sheet, 0.72))
        s += 0.42
    s = 1.0
    while s < u1 - u0 - 0.8:
        _pane(p, lit, s, s + 0.8, z + 0.8, z + 1.4, CEMENT_GLASS)
        s += 2.4
    p.glaze(
        [
            f.at(u0, v - 0.9, z + 2.0),
            f.at(u1, v - 0.9, z + 2.0),
            f.at(u1, v + 0.9, z + 2.0),
            f.at(u0, v + 0.9, z + 2.0),
        ],
        CEMENT_DUST,
        0.45,
    )


def _cement_tower(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], top: float, rng: random.Random
) -> None:
    """A tall elevator tower of corrugated iron on a brick foot, a window on each floor, under a
    pitched roof."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, 0, 3.0, CEMENT_STOCK, None)
    _cement_brickwork(p, lit, (0, u1 - u0), (0, 3.0), CEMENT_STOCK, rng)
    _cement_door(p, lit, (u1 - u0) / 2, 1.4, 2.6)
    sheet = (176, 174, 168)
    lit, side = _hall(p, f, ground, 3.0, top, sheet, None)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        s = 0.2
        while s < length:
            _rod(p, face, (s, 3.05), (s, top - 0.05), 0.04, shade(sheet, 0.84))
            s += 0.42
        level = 5.0
        while level < top - 1.5:
            _pane(p, face, length / 2 - 0.45, length / 2 + 0.45, level, level + 1.0, CEMENT_GLASS)
            level += 3.6
    front, _ = _cement_gable_roof(
        p, f, ground, top, 1.2, (132, 134, 136), rng, sheet, False, "seam"
    )
    _cement_roof_dust(p, f, front, 0.4)


def _cement_wagon(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, sheeted: bool = False
) -> None:
    """An open goods wagon of the railway standing along u from (u, v) on standard gauge, 5.5 m
    long: a planked body with iron strapping on an iron frame, spoked wheels and buffers, loaded
    with sacks of cement, part of them under a tarpaulin if `sheeted`."""
    at = _straight(u, v)
    body = (118, 104, 88)
    for a in (1.3, 4.2):
        for s in (-0.75, 0.75):
            _cylinder(
                p, f, at(a, s - 0.06, 0.48), at(a, s + 0.06, 0.48), 0.46, (44, 42, 42), steps=12
            )
    _block(p, f, at, (0.2, 5.3), (-0.9, 0.9), (0.6, 0.95), (50, 48, 48), None, 0.7)
    for s in (-0.6, 0.6):
        _rod3(p, f, at(5.3, s, 0.8), at(5.6, s, 0.8), 0.18, (60, 58, 58))
        _cylinder(p, f, at(5.6, s, 0.8), at(5.7, s, 0.8), 0.18, (70, 68, 68), steps=8)
    _block(p, f, at, (0.0, 5.5), (-1.1, 1.1), (0.95, 2.05), body, None, 0.7)
    for k in range(1, 4):
        _rod3(
            p,
            f,
            at(0.0, -1.1, 0.95 + 0.27 * k),
            at(5.5, -1.1, 0.95 + 0.27 * k),
            0.03,
            shade(body, 0.78),
        )
    for a in (0.08, 1.9, 3.6, 5.42):
        _rod3(p, f, at(a, -1.11, 0.97), at(a, -1.11, 2.03), 0.1, (58, 56, 56))
    for i in range(6):
        for j in range(3):
            colour = shade(
                CEMENT_PAPER if rng.random() < 0.65 else CEMENT_JUTE, rng.uniform(0.94, 1.04)
            )
            _cement_sack(p, f, u + 0.55 + 0.84 * i * 1.04, v + 0.65 - 0.62 * j, 1.85, True, colour)
    if sheeted:
        sheet = (58, 62, 58)
        cover = [at(2.9, -1.15, 2.1), at(5.55, -1.15, 2.1), at(5.55, 0.0, 2.55), at(2.9, 0.0, 2.55)]
        _face(p, f, cover, sheet, 0.7)
        _face(
            p,
            f,
            [at(2.9, 0.0, 2.55), at(5.55, 0.0, 2.55), at(5.55, 1.15, 2.1), at(2.9, 1.15, 2.1)],
            sheet,
            0.7,
        )
        _face(
            p,
            f,
            [at(5.55, -1.15, 2.1), at(5.55, 1.15, 2.1), at(5.55, 0.0, 2.55)],
            shade(sheet, 0.9),
            0.7,
        )
        _rod3(p, f, at(2.9, -1.16, 1.7), at(5.55, -1.16, 1.7), 0.06, shade(sheet, 0.8))


def _cement_siding(p: Painter, f: Frame, u: tuple[float, float], v: float) -> None:
    """A standard-gauge siding along u at `v` on its ballast, ending at a buffer stop."""
    u0, u1 = u
    at = _straight(0, v)
    for a in np.arange(u0 + 0.35, u1 - 0.1, 0.7):
        p.polygon(
            [
                f.at(*at(a + d, s, 0.04))
                for d, s in ((-0.13, -1.3), (0.13, -1.3), (0.13, 1.3), (-0.13, 1.3))
            ],
            (88, 70, 54),
        )
    for s in (0.72, -0.72):
        _rod3(p, f, at(u0, s, 0.06), at(u1, s, 0.06), 0.12, (90, 88, 86))
        _rod3(p, f, at(u0, s, 0.14), at(u1, s, 0.14), 0.07, (176, 176, 180))
    for s in (-0.72, 0.72):
        _rod3(p, f, at(u1 - 0.2, s, 0.1), at(u1 - 0.2, s, 1.05), 0.25, (52, 50, 52))
    _rod3(p, f, at(u1 - 0.2, -1.0, 0.95), at(u1 - 0.2, 1.0, 0.95), 0.45, (196, 60, 48))


MEGA_KILNS = (-12.5, -6.0)
MEGA_KILN_V = (-19.9, 15.0)
MEGA_KILN_Z = (3.8, 8.4)
MEGA_MILL = (-22.0, -2.0, 15.0, 23.0)
MEGA_FIRING = (-16.5, -2.0, -23.5, -19.6)
MEGA_SILOS = [(uu, vv) for uu in (11.5, 16.4) for vv in (6.0, 10.9, 15.8)]
MEGA_PACKING = (5.0, 22.0, -7.0, -1.2)


def mega_cement_works() -> Sprite:
    """A great Portland cement works filling its cell, dusted pale with its cement: two long
    rotary kilns of rusted steel side by side on their piers, sloping down from a great mill house
    of stock brick to a firing floor glowing at their sight holes; a battery of eight tall concrete
    silos under a head house fed by a gallery from a tall elevator tower; the tallest square stack
    smoking; a conveyor on steel trestles and a tramway of tip wagons bringing limestone from a
    great heap; a packing house with sacks of cement stacked high on its platform and a siding of
    wagons being loaded with sacks."""
    rng = random.Random(1911)
    p, f = _cement_canvas(72, 68, (36, 48), (0.0, 0.0))
    _cement_yard(
        p,
        f,
        [(-31.0, -12.0), (-16.0, -13.5), (-15.2, 15.0), (-24.0, 15.0), (-31.0, 4.0)],
        "earth",
        0.35,
        3,
    )
    _cement_yard(
        p,
        f,
        [(-23.0, -28.0), (5.5, -28.0), (5.0, -17.5), (-1.0, -15.5), (-22.5, -16.0)],
        "cinders",
        0.3,
        4,
    )
    _cement_yard(
        p,
        f,
        [(-10.6, -16.5), (-8.0, -16.5), (-7.8, 14.5), (-10.4, 14.5)],
        "earth",
        0.35,
        7,
        fray=0.5,
    )
    _cement_yard(
        p,
        f,
        [(-1.0, -22.0), (27.0, -22.0), (27.0, -8.5), (4.0, -7.5), (1.5, -14.0)],
        "setts",
        0.3,
        5,
    )
    _cement_yard(
        p,
        f,
        [(4.0, -7.5), (21.5, -8.0), (21.5, 2.5), (8.0, 3.0), (4.5, 0.0)],
        "gravel",
        0.3,
        6,
        fray=0.6,
    )
    _cement_yard(
        p, f, [(-2.5, 11.5), (4.5, 11.5), (5.0, 15.0), (-2.0, 15.2)], "gravel", 0.3, 8, fray=0.6
    )
    _cement_square_stack(p, f, -14.0, 25.0, (2.8, 1.8), 34.0, rng)
    _cement_hall(
        p,
        f,
        MEGA_MILL,
        11.0,
        4.5,
        rng,
        lit_windows=(1.8, 7.0, 12.8, 18.8),
        side_windows=(2.0, 4.0, 6.0),
        lit_doors=(4.5,),
        floors=(1.0, 6.0),
        tall=2.6,
    )
    _cement_tower(p, f, (-1.5, 2.0, 15.5, 19.0), 27.0, rng)
    _cement_bridge(p, f, (2.0, 8.6), 17.2, 24.5, rng)
    _cement_trestle(p, f, 5.3, 17.2, 24.4, 1.8)
    _cement_heap(p, f, (-25.0, -3.0), (5.0, 6.0), 5.0, LIMESTONE_LUMPS, rng, 0.24, 2.0)
    _cement_rails(p, f, (-17.5, -12.0), (-17.5, 15.0))
    _cement_rails(p, f, (-22.0, -10.0), (-17.5, -10.0))
    _cement_conveyor(p, f, -21.0, (3.2, 15.0), (0.6, 8.2), (6.0, 10.0, 13.6), rng)
    _cement_box(p, f, (-22.6, -19.4, 0.2, 3.2), (0, 2.6), (120, 112, 104), (96, 92, 88))
    for tv in (-4.0, 1.5, 7.0):
        _cement_tip_wagon(p, f, -17.5, tv, False, CEMENT_LIMESTONE, rng)
    _cement_tip_wagon(p, f, -20.0, -10.0, True, None, rng)
    _cement_worker(p, f, -16.6, 3.2)
    _cement_worker(p, f, -21.2, -8.5, shovel=True)
    _cement_worker(p, f, -21.0, -11.2, shovel=True)
    for ku, gear in zip(MEGA_KILNS, (-0.5, 6.0), strict=True):
        _cement_rotary_kiln(
            p, f, ku, MEGA_KILN_V, MEGA_KILN_Z, 1.5, (-14.5, -7.0, 0.5, 8.0), gear, rng
        )
    _cement_silo_row(p, f, MEGA_SILOS, 2.45, 24.0, rng)
    _cement_ladder(p, f, 16.4, 6.0, 2.45, -0.4, (0.4, 24.4))
    _cement_head_house(p, f, (8.6, 19.3, 3.2, 18.7), 24.4, 2.8, rng)
    _cement_firing_floor(p, f, MEGA_FIRING, MEGA_KILNS, MEGA_KILN_Z[0], rng)
    _cement_heap(p, f, (2.2, -19.0), (2.6, 2.4), 2.0, CLINKER_LUMPS, rng, 0.1, 6)
    _cement_heap(p, f, (-19.6, -18.0), (2.0, 1.9), 1.5, COAL_LUMPS, rng, 0.1, 6)
    _cement_worker(p, f, -17.6, -20.0, shovel=True)
    _cement_worker(p, f, 0.4, -21.4, shovel=True)
    _cement_packing_house(
        p,
        f,
        MEGA_PACKING,
        7.0,
        rng,
        (3.0, 8.5, 14.0),
        ((0.4, (3, 2, 4)), (5.4, (2, 2, 4)), (10.8, (4, 2, 3))),
    )
    _cement_siding(p, f, (-1.0, 25.0), -12.5)
    for k, wu in enumerate((3.0, 9.2, 15.4)):
        _cement_wagon(p, f, wu, -12.5, rng, sheeted=k == 0)
    _cement_worker(p, f, 8.4, -10.4, sack=True)
    _cement_worker(p, f, 14.6, -10.4, sack=True)
    _cement_worker(p, f, 21.5, -10.0)
    _cement_cart(p, f, 7.0, -18.2, rng)
    _cement_dust_over(
        p,
        f,
        [
            (-9.0, -20.0, 5.0, 10.0),
            (-9.0, -2.0, 6.0, 11.0),
            (14.0, 11.0, 24.0, 10.0),
            (-12.0, 19.0, 14.0, 10.0),
        ],
        0.3,
    )
    _cement_haze(p, 0.12)
    return p.sprite()
