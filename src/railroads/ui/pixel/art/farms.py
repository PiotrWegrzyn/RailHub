"""Farms, orchards, plantations, pastures and the other fields."""

import itertools
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.painter import (
    BRICK,
    RGB,
    STONE,
    WINDOW,
    Painter,
    Point,
    Sprite,
    Top,
    fineness,
    shade,
)
from railroads.ui.pixel.art.parts import (
    DOOR,
    METRE,
    SILL,
    _band,
    _bands,
    _on_wall,
    _patch,
    _ridge,
    _tiles,
    _window,
)
from railroads.ui.pixel.noise import noise

CRATE: RGB = (156, 108, 62)
WICKER: RGB = (176, 132, 76)
WATER: RGB = (92, 148, 196)
SHADE: RGB = (24, 22, 30)

_SCATTER: tuple[Point, ...] = (
    (-0.9, 0.2),
    (0.7, -0.4),
    (-0.2, 0.7),
    (1.0, 0.5),
    (-0.6, -0.6),
    (0.3, 0.1),
    (-1.1, -0.2),
)


def _ground_texture(
    p: Painter,
    mask: Image.Image,
    at: tuple[int, int],
    surface: str,
    strength: float,
    soft: bool,
    seed: int,
) -> None:
    """`surface` (railroads.ui.pixel.art.grounds) painted `strength` opaque over the pixels of
    `mask`, which covers the sprite from the pixel `at`: hard to its edges, or, if `soft`,
    feathered raggedly into the land at its rim with tufts of the land's grass left standing
    in it."""
    box = mask.getbbox()
    if box is None:
        return
    k = fineness()
    ax, ay = p.anchor
    left, top = at[0] + box[0], at[1] + box[1]
    py, px = np.mgrid[top : at[1] + box[3], left : at[0] + box[2]].astype(np.float32)
    x, y = (px + 0.5 - ax) / (k * METRE), (py + 0.5 - ay) / (k * METRE)
    u, v = (x + 2 * y) / 2, (x - 2 * y) / 2
    rgb, tufts = grounds.SURFACES[surface](u, v, seed)
    cover = np.asarray(mask.crop(box), dtype=np.float32) / 255
    if soft:
        wobble = noise(u, v, 0.8, seed + 41) * 0.6 + noise(u, v, 0.3, seed + 42) * 0.4 - 0.5
        cover = np.clip((cover - 0.2 + wobble * 0.5) * 2.4, 0, 1) * (1 - tufts)
    pixels = np.dstack([np.clip(rgb, 0, 255), cover * strength * 255]).astype(np.uint8)
    p.image.alpha_composite(Image.fromarray(pixels, "RGBA"), (left, top))


def _ground_mask(
    p: Painter,
    blobs: list[tuple[float, float, float, float]],
    outlines: tuple[list[Point], ...],
    pad: float,
) -> tuple[Image.Image, tuple[int, int]] | None:
    """A mask of the ellipses `blobs` (left, top, right, bottom) and polygons `outlines` over
    the part of the sprite they cover, `pad` pixels round it, and the pixel it starts at."""
    k = fineness()
    ax, ay = p.anchor
    xs = [x for left, _, right, _ in blobs for x in (left, right)]
    xs += [x for outline in outlines for x, _ in outline]
    ys = [y for _, top, _, bottom in blobs for y in (top, bottom)]
    ys += [y for outline in outlines for _, y in outline]
    if not xs:
        return None
    x0, y0 = max(0, int(ax + min(xs) * k - pad)), max(0, int(ay + min(ys) * k - pad))
    x1 = min(p.image.width, int(ax + max(xs) * k + pad) + 1)
    y1 = min(p.image.height, int(ay + max(ys) * k + pad) + 1)
    if x1 <= x0 or y1 <= y0:
        return None
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    draw = ImageDraw.Draw(mask)
    ox, oy = ax - x0, ay - y0
    for left, top, right, bottom in blobs:
        draw.ellipse((ox + left * k, oy + top * k, ox + right * k, oy + bottom * k), fill=255)
    for outline in outlines:
        draw.polygon([(ox + x * k, oy + y * k) for x, y in outline], fill=255)
    return mask, (x0, y0)


def _laid(
    p: Painter,
    blobs: list[tuple[float, float, float, float]],
    surface: str,
    strength: float = 1.0,
    blur: float = 0.5,
    seed: int = 3,
    outlines: tuple[list[Point], ...] = (),
) -> None:
    """`surface` (railroads.ui.pixel.art.grounds) laid soft over the ellipses `blobs` (left,
    top, right, bottom) and the polygons `outlines`, as Painter.soft lays a colour: ground
    trodden bare or churned to mud, its rim feathered `blur` metres raggedly into the land with
    tufts of the land's grass left standing in it, `strength` opaque so the land shows through a
    thin one."""
    radius = blur * METRE * fineness()
    shape = _ground_mask(p, blobs, outlines, radius * 3 + 2)
    if shape is not None:
        mask, at = shape
        _ground_texture(
            p, mask.filter(ImageFilter.GaussianBlur(radius)), at, surface, strength, True, seed
        )


def _floored(p: Painter, outline: list[Point], surface: str, seed: int = 3) -> None:
    """`surface` (railroads.ui.pixel.art.grounds) laid hard to the edges of `outline`, such as
    the floor of a pen between its walls or a drying floor."""
    shape = _ground_mask(p, [], (outline,), 1)
    if shape is not None:
        _ground_texture(p, *shape, surface, 1.0, False, seed)


def _bare(p: Painter, x: float, y: float, half: float, strength: float = 0.55) -> None:
    """Earth trodden bare on the ground round (x, y), `half` across, feathered into the land."""
    _laid(p, [(x - half, y - half / 2, x + half, y + half / 2)], "earth", strength)


def _path(p: Painter, points: list[Point], wide: float = 1, strength: float = 0.5) -> None:
    """A path of trodden earth `wide` across along the ground through `points`, feathered into
    the land."""
    blobs = []
    for (x0, y0), (x1, y1) in itertools.pairwise(points):
        steps = max(1, round(math.hypot(x1 - x0, y1 - y0) / 0.5))
        for i in range(steps + 1):
            x, y = x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps
            blobs.append((x - wide * 0.7, y - wide * 0.35, x + wide * 0.7, y + wide * 0.35))
    _laid(p, blobs, "earth", strength, 0.3)


def _settled(p: Painter, top: Top, height: float, reach: float = 1) -> None:
    """The shade on the ground along the foot of both walls of a block `height` high, where it
    stands in the land, `reach` times as wide as round a big block; the land shows through it."""
    left, front, right, _ = top
    (lx, ly), (fx, fy), (rx, ry) = ((x, y + height) for x, y in (left, front, right))
    out, low, deep = 0.8 * reach, 0.6 * reach, 1.1 * reach
    p.glaze(
        [
            (lx - out, ly),
            (fx, fy),
            (rx + out, ry),
            (rx + out, ry + low),
            (fx, fy + deep),
            (lx - out, ly + low),
        ],
        SHADE,
        0.3,
    )


def _strewn(p: Painter, x: float, y: float, half: float, colour: RGB, count: int = 5) -> None:
    """`count` bits of `colour` dropped on the ground round (x, y), up to `half` away."""
    for k, (u, v) in enumerate(_SCATTER[:count]):
        p.point(x + u * half, y + v * half / 2, shade(colour, 0.85 if k % 2 else 1))


def _chimney(
    p: Painter, top: Top, rise: float, along: float, tall: float = 2, colour: RGB = BRICK
) -> Point:
    """A chimney with a dark cap standing on the ridge, `along` of the way to its front. Returns
    the top of it."""
    ridge_back, ridge_front = _ridge(top, rise)
    x = ridge_back[0] + (ridge_front[0] - ridge_back[0]) * along
    y = ridge_back[1] + (ridge_front[1] - ridge_back[1]) * along
    p.rect(x - 1, y - tall, x, y + 1, colour)
    p.line([(x - 1, y - tall - 1), (x, y - tall - 1)], shade(colour, 0.55))
    return x, y - tall - 1


def _door(
    p: Painter,
    a: Point,
    b: Point,
    span: tuple[float, float],
    drop: float,
    foot: float,
    fill: RGB = DOOR,
) -> None:
    """A door from `drop` down to `foot` on the wall under the edge from `a` to `b`, under a
    light lintel."""
    _patch(p, a, b, span, (drop, foot), fill)
    p.line([_on_wall(a, b, span[0], drop - 0.4), _on_wall(a, b, span[1], drop - 0.4)], SILL)


def _plinth(p: Painter, top: Top, wall: RGB, height: float, band: float = 0.9) -> None:
    """A darker band `band` high along the foot of both walls of a block `height` high."""
    left, front, right, _ = top
    _patch(p, left, front, (0, 1), (height - band, height), shade(wall, 0.7))
    _patch(p, front, right, (0, 1), (height - band, height), shade(wall, 0.5))


def _boards(p: Painter, top: Top, wall: RGB, drops: tuple[float, ...]) -> None:
    """The seams between the boards of a timber wall, `drops` down both walls."""
    left, front, right, _ = top
    for drop in drops:
        _bands(p, left, front, right, drop, shade(wall, 0.84), shade(wall, 0.66))


def _crate(p: Painter, x: float, y: float, load: RGB, half: float = 0.6 * METRE) -> None:
    """A slatted wooden crate standing on (x, y), filled to its brim with `load`."""
    left, front, _, _ = p.box(x, y, half, half, CRATE, load)
    _band(p, left, front, half / 2, shade(CRATE, 0.7))
    p.point(x - half / 2, y - half - 0.2, shade(load, 1.3))


def _basket(p: Painter, x: float, y: float, load: RGB) -> None:
    """A wicker basket a metre across standing on (x, y), heaped with `load`."""
    h = 0.5 * METRE
    p.blob(x - h, y - 1.75 * h, x + h, y - 0.75 * h, load)
    p.polygon(
        [(x - h, y - 1.25 * h), (x + h, y - 1.25 * h), (x + 0.75 * h, y), (x - 0.75 * h, y)], WICKER
    )
    p.line([(x - 0.9 * h, y - 0.6 * h), (x + 0.9 * h, y - 0.6 * h)], shade(WICKER, 0.7))
    p.point(x - 0.5 * h, y - 1.75 * h, shade(load, 1.3))


def _frond(p: Painter, x: float, y: float, reach: Point, arch: float, tone: float) -> None:
    """A feather-shaped palm frond springing from a crown at (x, y) to its tip `reach` away,
    bowed up `arch` in its middle, with a lit midrib and a fringe of leaflets hanging under it."""
    lit, leaf = shade((136, 186, 82), tone), shade((56, 112, 48), tone)
    dx, dy = reach

    def at(t: float) -> Point:
        return x + dx * t, y + dy * t - arch * math.sin(math.pi * t**0.6)

    steps = 7
    rib = [at(i / steps) for i in range(steps + 1)]
    hang = [
        (px - 0.25 * dx / abs(dx or 1), py + 1.5 * math.sin(math.pi * (0.15 + 0.85 * i / steps)))
        for i, (px, py) in enumerate(rib)
    ]
    p.polygon(rib + hang[::-1], shade(leaf, 0.85))
    for i in range(1, steps, 2):
        p.line([rib[i], (hang[i + 1][0], hang[i + 1][1] + 0.4)], leaf)
    p.line(rib, lit)


def _palm(p: Painter, x: float, y: float, tall: float, lean: float, date: RGB) -> None:
    """A date palm rooted at (x, y): a curving ringed trunk `tall` high leaning `lean` across at
    its crown, a crown of arching fronds and bunches of dates hung under it."""
    trunk = (128, 96, 62)

    def spine(t: float) -> Point:
        return x + lean * t**2, y - tall * t

    steps = 8
    core = [spine(i / steps) for i in range(steps + 1)]
    width = [1.1 - 0.35 * i / steps for i in range(steps + 1)]
    lit = [(cx - w, cy) for (cx, cy), w in zip(core, width, strict=True)]
    mid = [(cx + 0.2, cy) for cx, cy in core]
    dark = [(cx + w, cy) for (cx, cy), w in zip(core, width, strict=True)]
    p.polygon(lit + mid[::-1], trunk)
    p.polygon(mid + dark[::-1], shade(trunk, 0.72))
    for i in range(1, steps * 2):
        cx, cy = spine(i / (steps * 2))
        w = 1.1 - 0.35 * i / (steps * 2)
        p.line([(cx - w, cy + 0.4), (cx + w, cy - 0.3)], shade(trunk, 0.58 if i % 2 else 1.22))
    tx, ty = spine(1)
    for reach, arch in (((-4.5, -3), 1.8), ((4.5, -3.5), 1.8), ((0.5, -5.5), 0.6)):
        _frond(p, tx, ty, reach, arch, 0.78)
    stalk = (206, 164, 82)
    for side in (-1, 1):
        p.line([(tx, ty), (tx + 1.4 * side, ty + 1.6)], stalk)
        bx, by = tx + 1.6 * side, ty + 2
        p.blob(bx - 1.1, by, bx + 1.1, by + 3, shade(date, 0.8 if side > 0 else 1))
        p.point(bx - 0.6, by + 0.6, shade(date, 1.25))
        p.point(bx, by + 2.4, shade(date, 0.62))
    p.blob(tx - 1.1, ty - 0.8, tx + 1.1, ty + 0.8, shade(trunk, 0.8))
    for reach, arch in (
        ((-6.5, 3), 2.8),
        ((6.5, 2.5), 2.8),
        ((-6, -1), 2.6),
        ((6, -1.5), 2.6),
        ((-2.5, 4.5), 1.8),
        ((3, 4.5), 1.8),
    ):
        _frond(p, tx, ty, reach, arch, 1.0)


def _boat(p: Painter, x: float, y: float, long: float, wide: float, hull: RGB, stripe: RGB) -> None:
    """A rowing boat `long` by `wide` metres drawn up at (x, y), its bow to the front right: a
    painted hull with a stripe under its gunwale, a dark planked inside, a thwart and two oars."""
    m = METRE
    h, w, d = long * m / 2, wide * m / 2, 0.7 * m

    def at(u: float, v: float) -> Point:
        return x + h * u + w * v, y + h * u / 2 - w * v / 2

    near = [at(-0.92, -0.55), at(-0.5, -0.95), at(0.2, -0.9), at(0.7, -0.5), at(1, 0)]
    far = [at(1, 0), at(0.7, 0.5), at(0.2, 0.9), at(-0.5, 0.95), at(-0.92, 0.55)]
    p.blob(x - h - 0.4, y - 0.2, x + h + 0.6, y + h / 2 + 0.6, (122, 110, 86))
    p.polygon(near + [(px, py + d) for px, py in reversed(near)], hull, shade(hull, 0.6))
    p.line(near, stripe)
    p.line([(px, py + 0.25 * m) for px, py in near], stripe)
    p.polygon(near + far, (110, 78, 52), shade(hull, 0.7))
    p.line([at(-0.1, -0.85), at(-0.1, 0.85)], (150, 112, 74))
    oar = (196, 170, 120)
    p.line([at(-0.6, -0.4), at(0.6, 0.3)], oar)
    p.line([at(-0.5, 0.4), at(0.7, -0.2)], oar)


def _fish(p: Painter, x: float, y: float, long: float) -> None:
    """A silver fish `long` units long hung by its tail from (x, y)."""
    silver = (204, 214, 220)
    p.ellipse(x - long * 0.18, y + long * 0.15, x + long * 0.18, y + long, silver)
    p.line([(x, y + long * 0.2), (x, y + long * 0.95)], shade(silver, 0.75))
    p.polygon([(x - long * 0.15, y), (x + long * 0.15, y), (x, y + long * 0.2)], shade(silver, 0.7))


def fishery() -> Sprite:
    """A fisherman's place on the shore: a boarded hut 8 by 6 m in weathered sea blue with white
    trim under a slate roof, a silver fish turning on its ridge, nets hung to dry between poles, a
    rack of silver fish drying, baskets of the catch, and a red-and-white rowing boat with its oars
    drawn up on the shingle by a little jetty running out into the water."""
    p = Painter(34, 26, (16, 17))
    m = METRE
    shore = [(-1, 7.2), (6, 3.4), (12.8, -0.2), (12.9, 3.8), (6.6, 5.7), (0, 7.4)]
    _laid(p, [], "sand", 0.95, 0.4, outlines=(shore,))
    p.glaze([(4.4, 5.9), (12, 1.8), (12.9, 1.5), (12.9, 3.8), (6.6, 5.7)], (96, 84, 62), 0.3)
    p.polygon([(5.6, 5.8), (12.9, 2.2), (12.9, 3.8), (6.6, 5.7)], WATER)
    p.line([(6, 5.6), (12.9, 2.0)], (226, 236, 238))
    p.line([(8.6, 5.1), (12.4, 3.4)], shade(WATER, 1.25))
    plank = (150, 118, 80)
    for k in range(3):
        jx, jy = 7.4 + 1.1 * k, 3.0 + 0.55 * k
        p.polygon(
            [(jx, jy), (jx + 1.0, jy + 0.5), (jx + 2.2, jy - 0.1), (jx + 1.2, jy - 0.6)],
            plank,
            shade(plank, 0.7),
        )
    for jx, jy in ((8.0, 2.8), (10.6, 4.1)):
        p.line([(jx, jy), (jx, jy + 1.4)], shade(plank, 0.6))
    _path(p, [(-7, 3.0), (-4.5, 4.4), (-1, 5.0), (1.5, 4.6)], 0.9)
    _bare(p, -7, 3.2, 1.6)
    p.shadow(8, 2.5)
    pole, net = (92, 70, 48), (78, 70, 60)
    for x0, y0 in ((-12.6, 1.0),):
        a, b = (x0, y0), (x0 + 4.4, y0 - 2.2)
        for px, py in (a, b):
            p.line([(px, py), (px, py - 2.6 * m)], pole)
        top_a, top_b = (a[0], a[1] - 2.4 * m), (b[0], b[1] - 2.4 * m)
        p.line([top_a, top_b], shade(pole, 1.2))
        for k in range(9):
            t = (k + 0.5) / 9
            tx, ty = _along(top_a, top_b, t)
            sag = 1.3 * m * (1 - (2 * t - 1) ** 2) + 0.4 * m
            p.line([(tx, ty), (tx - 0.3, ty + sag)], net)
        for drop in (0.5 * m, 1.0 * m, 1.5 * m):
            pts = []
            for k in range(10):
                t = k / 9
                tx, ty = _along(top_a, top_b, t)
                sag = min(drop, 1.3 * m * (1 - (2 * t - 1) ** 2) + 0.4 * m)
                pts.append((tx - 0.3 * sag / (1.7 * m), ty + sag))
            p.line(pts, net)
        for k in range(5):
            cx, cy = _along(top_a, top_b, (k + 0.5) / 5)
            p.ellipse(cx - 0.2 * m, cy - 0.15 * m, cx + 0.2 * m, cy + 0.25 * m, (214, 170, 90))
    wall, trim, roof = (88, 126, 146), (236, 234, 226), (70, 76, 88)
    long, deep, high, rise = 8 * m, 6 * m, 3 * m, 2.6 * m
    top = p.hall(-2.5, -1.5, long, deep, high, wall, None)
    left, front, right, _ = top
    _settled(p, top, high, reach=0.6)
    _boards(p, top, wall, (high / 3, high * 2 / 3))
    _plinth(p, top, wall, high, 0.4 * m)
    _patch(p, left, front, (0, 1), (0, 0.25 * m), trim)
    _patch(p, front, right, (0, 1), (0, 0.25 * m), shade(trim, 0.8))
    _window(p, left, front, (0.14, 0.32), 0.7 * m)
    _door(p, left, front, (0.56, 0.74), high - 2 * m, high, trim)
    _window(p, front, right, (0.4, 0.64), 0.7 * m, shade(WINDOW, 0.8))
    p.gable(top, rise, roof, wall)
    _tiles(p, top, rise, roof, (0.5,))
    _chimney(p, top, rise, 0.25, 1.2, STONE)
    ridge_back, ridge_front = _ridge(top, rise)
    vx, vy = _along(ridge_back, ridge_front, 0.7)
    p.line([(vx, vy), (vx, vy - 1.2 * m)], (60, 58, 56))
    silver = (204, 214, 220)
    fx, fy = vx, vy - 1.3 * m
    p.ellipse(fx - 0.8 * m, fy - 0.25 * m, fx + 0.5 * m, fy + 0.25 * m, silver)
    p.polygon(
        [(fx + 0.4 * m, fy), (fx + 0.9 * m, fy - 0.35 * m), (fx + 0.9 * m, fy + 0.35 * m)], silver
    )
    rx, ry = 4.2, 0.6
    rack_end = (rx + 4.4, ry - 2.2)
    for px, py in ((rx, ry), rack_end):
        p.line([(px, py), (px, py - 2.4 * m)], pole)
    top_a, top_b = (rx, ry - 2.2 * m), (rack_end[0], rack_end[1] - 2.2 * m)
    p.line([top_a, top_b], shade(pole, 1.2))
    for k in range(7):
        hx, hy = _along(top_a, top_b, (k + 0.5) / 7)
        _fish(p, hx, hy, 1.6 * m)
    _boat(p, 3.6, 4.0, 6, 2.2, (240, 236, 226), (186, 52, 44))
    for bx, by in ((-9.6, 3.2), (-8.2, 4.0), (-8.8, 2.4)):
        _crate(p, bx, by, silver)
    return p.sprite()


def _along(a: Point, b: Point, t: float) -> Point:
    """The point `t` of the way from `a` to `b`."""
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
