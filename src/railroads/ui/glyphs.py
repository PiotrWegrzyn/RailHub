"""Icons the icon font lacks, drawn in its manner: plain shapes filled in one colour, with holes
where the background shows through, smooth at any size. Each is drawn large once and shrunk into
a texture, white where the shape is, which a draw list tints to the colour it is drawn in."""

from enum import Enum
from functools import cache

import numpy as np
from imgui_bundle import hello_imgui, imgui
from PIL import Image, ImageDraw

# How big a glyph is drawn, and how big its texture is.
DRAWN = 512
TEXTURE = 64


class Glyph(Enum):
    COW = "cow"
    WAREHOUSE = "warehouse"


def cow() -> Image.Image:
    """A cow's head from the front: curved horns, ears out to the sides, eyes and a broad muzzle
    with its nostrils and mouth, as the shape's mask."""
    mask = Image.new("L", (DRAWN, DRAWN), 0)
    draw = ImageDraw.Draw(mask)
    middle = DRAWN / 2
    for sign in (-1, 1):

        def across(x: float, sign: int = sign) -> float:
            return middle + sign * (x - middle)

        root, bend, tip = (186, 170), (110, 160), (84, 64)
        steps = 40
        for step in range(steps + 1):
            t = step / steps
            x = (1 - t) ** 2 * root[0] + 2 * (1 - t) * t * bend[0] + t**2 * tip[0]
            y = (1 - t) ** 2 * root[1] + 2 * (1 - t) * t * bend[1] + t**2 * tip[1]
            radius = 26 * (1 - t) + 9
            draw.ellipse((across(x) - radius, y - radius, across(x) + radius, y + radius), fill=255)
        left, right = sorted((across(40), across(180)))
        draw.ellipse((left, 196, right, 262), fill=255)
    draw.rounded_rectangle((146, 128, 366, 392), radius=96, fill=255)
    draw.ellipse((140, 300, 372, 462), fill=255)
    for x in (204, 308):
        draw.ellipse((x - 17, 209, x + 17, 243), fill=0)
    for x in (214, 298):
        draw.ellipse((x - 20, 370, x + 20, 402), fill=0)
    draw.line((180, 330, 332, 330), fill=0, width=10)
    return mask


def warehouse() -> Image.Image:
    """A warehouse from the front: a broad low gable over a wide open door with crates stacked in
    it, as the shape's mask."""
    mask = Image.new("L", (DRAWN, DRAWN), 0)
    draw = ImageDraw.Draw(mask)
    draw.polygon(((256, 40), (506, 168), (506, 478), (6, 478), (6, 168)), fill=255)
    draw.rectangle((92, 222, 420, 478), fill=0)
    for crate in ((118, 370, 244, 478), (268, 370, 394, 478), (193, 244, 319, 346)):
        draw.rectangle(crate, fill=255)
    return mask


SHAPES = {Glyph.COW: cow, Glyph.WAREHOUSE: warehouse}


def glyph_pixels(glyph: Glyph, across: int = TEXTURE) -> np.ndarray:
    """The pixels of a glyph's texture, so many `across`: white, as opaque as the shape covers
    each."""
    alpha = SHAPES[glyph]().resize((across, across), Image.LANCZOS)
    pixels = np.full((across, across, 4), 255, dtype=np.uint8)
    pixels[..., 3] = np.asarray(alpha, dtype=np.uint8)
    return pixels


@cache
def _texture(glyph: Glyph, across: int) -> hello_imgui.TextureGpu:
    pixels = np.ascontiguousarray(glyph_pixels(glyph, across))
    return hello_imgui.create_texture_gpu_from_rgba_data(pixels)


def draw_glyph(
    draw_list: imgui.ImDrawList,
    glyph: Glyph,
    top_left: tuple[float, float],
    size: float,
    colour: int,
) -> None:
    """A glyph `size` across at a place on the screen, in a colour packed for a draw list, its
    texture as fine as the screen there so that it stays sharp however small."""
    density = imgui.get_io().display_framebuffer_scale.x
    across = min(TEXTURE, round(size * density))
    texture = imgui.ImTextureRef(_texture(glyph, across).texture_id())
    left, top = (round(at * density) / density for at in top_left)
    draw_list.add_image(texture, (left, top), (left + size, top + size), (0, 0), (1, 1), colour)
