"""What farms, mines and fisheries share: ground trodden bare or laid in a pen or a drying floor,
and the chimneys, doors and boards of the simplest of their buildings."""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.painter import (
    BRICK,
    RGB,
    Painter,
    Point,
    Top,
    fineness,
    shade,
    turned_back,
)
from railroads.ui.pixel.art.parts import (
    DOOR,
    METRE,
    SILL,
    _bands,
    _on_wall,
    _patch,
    _ridge,
)
from railroads.ui.pixel.noise import noise

WICKER: RGB = (176, 132, 76)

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
    u, v = turned_back((x + 2 * y) / 2, (x - 2 * y) / 2)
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
) -> None:
    """`surface` (railroads.ui.pixel.art.grounds) laid soft over the ellipses `blobs` (left,
    top, right, bottom), as Painter.soft lays a colour: ground trodden bare or churned to mud,
    its rim feathered `blur` metres raggedly into the land with tufts of the land's grass left
    standing in it, `strength` opaque so the land shows through a thin one."""
    radius = blur * METRE * fineness()
    shape = _ground_mask(p, blobs, (), radius * 3 + 2)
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


def _basket(p: Painter, x: float, y: float, load: RGB) -> None:
    """A wicker basket a metre across standing on (x, y), heaped with `load`."""
    h = 0.5 * METRE
    p.blob(x - h, y - 1.75 * h, x + h, y - 0.75 * h, load)
    p.polygon(
        [(x - h, y - 1.25 * h), (x + h, y - 1.25 * h), (x + 0.75 * h, y), (x - 0.75 * h, y)], WICKER
    )
    p.line([(x - 0.9 * h, y - 0.6 * h), (x + 0.9 * h, y - 0.6 * h)], shade(WICKER, 0.7))
    p.point(x - 0.5 * h, y - 1.75 * h, shade(load, 1.3))
