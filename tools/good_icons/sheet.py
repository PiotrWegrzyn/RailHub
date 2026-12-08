"""Shrinks the Blender renders of the goods (render.py) to icons with a thin dark outline round the
model, its shadow fading out beside it, and lays them out on the game's sheet of icons
(railroads.ui.pixel.good_icons) with the index saying where each one lies.

Run with: uv run python tools/good_icons/sheet.py build/good_icons
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from railroads.sim.goods import General, Good, Need
from railroads.ui.pixel.good_icons import COLUMNS, ICON_PIXELS, ICONS_INDEX, ICONS_PNG, NEED_ICONS

INK = (44, 34, 26)
# How far the outline reaches round the model on a render, and how dark it is.
OUTLINE = 7
OUTLINE_ALPHA = 0.85
# The room left round the model, and how far its shadow shows past it, as a share of its size.
MARGIN = 0.05
SHADOW_ALPHA = 0.8


def names() -> list[str]:
    """Every good, need and kind of general car with an icon of its own, in the order of the
    sheet."""
    generals = (kind for kind in General if kind not in NEED_ICONS)
    return list(dict.fromkeys(each.value for each in (*Good, *Need, *generals)))


def over(top: np.ndarray, bottom: np.ndarray) -> np.ndarray:
    """Straight-alpha `top` over `bottom`, both float RGBA arrays."""
    alpha = top[..., 3:4] + bottom[..., 3:4] * (1 - top[..., 3:4])
    rgb = top[..., :3] * top[..., 3:4] + bottom[..., :3] * bottom[..., 3:4] * (1 - top[..., 3:4])
    return np.concatenate([rgb / np.maximum(alpha, 1e-6), alpha], axis=-1)


def icon(render: Path) -> Image.Image:
    """A render shrunk to an icon: the model filling the square, standing on its bottom edge."""
    img = np.asarray(Image.open(render).convert("RGBA"), np.float32) / 255
    mask = Image.open(render.with_suffix(".mask.png")).getchannel("A")
    model = np.asarray(mask, np.float32) / 255
    x0, y0, x1, y1 = mask.point(lambda v: 255 if v > 40 else 0).getbbox()
    margin = MARGIN * max(x1 - x0, y1 - y0)
    ys, xs = np.mgrid[0 : img.shape[0], 0 : img.shape[1]].astype(np.float32)
    out_x = np.maximum(np.maximum(x0 - xs, xs - x1), 0)
    out_y = np.maximum(np.maximum(y0 - ys, ys - y1), 0)
    fade = np.clip(1 - np.hypot(out_x, out_y) / margin, 0, 1)
    shadow = np.zeros_like(img)
    shadow[..., 3] = img[..., 3] * (1 - model) * fade * SHADOW_ALPHA
    ring = mask.filter(ImageFilter.MaxFilter(OUTLINE)).filter(ImageFilter.GaussianBlur(1.2))
    ink = np.zeros_like(img)
    ink[..., :3] = np.array(INK, np.float32) / 255
    ink[..., 3] = np.asarray(ring, np.float32) / 255 * OUTLINE_ALPHA
    body = img.copy()
    body[..., 3] = model
    full = over(body, over(ink, shadow))
    full = Image.fromarray((full * 255).clip(0, 255).astype(np.uint8), "RGBA")
    m = round(margin)
    part = full.crop((x0 - m, y0 - m, x1 + m, y1 + m))
    k = full.width / max(part.size)
    part = part.resize((round(part.width * k), round(part.height * k)), Image.LANCZOS)
    square = Image.new("RGBA", full.size, (0, 0, 0, 0))
    square.alpha_composite(part, ((full.width - part.width) // 2, full.height - part.height))
    small = square.resize((ICON_PIXELS, ICON_PIXELS), Image.LANCZOS)
    return small.filter(ImageFilter.UnsharpMask(radius=0.7, percent=35, threshold=1))


def main() -> None:
    renders = Path(sys.argv[1])
    shown = names()
    rows = (len(shown) + COLUMNS - 1) // COLUMNS
    sheet = Image.new("RGBA", (COLUMNS * ICON_PIXELS, rows * ICON_PIXELS), (0, 0, 0, 0))
    places: dict[str, list[int]] = {}
    for index, name in enumerate(shown):
        row, col = divmod(index, COLUMNS)
        places[name] = [col * ICON_PIXELS, row * ICON_PIXELS]
        sheet.alpha_composite(icon(renders / f"{name}.png"), (col * ICON_PIXELS, row * ICON_PIXELS))
    sheet.save(ICONS_PNG, optimize=True)
    ICONS_INDEX.write_text(json.dumps(places, indent=1) + "\n")
    print(f"wrote {ICONS_PNG.name}: {len(places)} icons")


if __name__ == "__main__":
    main()
