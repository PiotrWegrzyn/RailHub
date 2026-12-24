"""Turns the renders of the game's icons of goods into the pictures painted on the wagons' sides, each a signwriter's, in few
flat tones with a dark line round it, on a ground that parts it from its wagon.

    blender -b --factory-startup -P tools/good_icons/render.py -- build/good_icons
    uv run python godot/blender/goods_pictures.py build/good_icons

They go to `godot/textures/goods/NAME.webp`, named as the wagons are, and `Train.picture` lays them on.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from railroads.sim.goods import Good

OUT = Path(__file__).resolve().parents[1] / "textures" / "goods"
SIZE = 256
INK = (40, 32, 28)
CREAM = (236, 226, 200)
DEEP = (52, 78, 116)
PALE = {
    Good.SALT, Good.REFINED_SUGAR, Good.TOFU, Good.PORCELAIN, Good.MILK, Good.COTTON, Good.WOOL, Good.EGGS, Good.SILVER,
    Good.DIAMONDS, Good.RICE, Good.PAPER, Good.NEWSPAPERS, Good.VODKA, Good.SHEEP, Good.SILK, Good.GLASS, Good.CEMENT,
    Good.APPLIANCES, Good.LIMESTONE, Good.WAX, Good.SAKE,
}  # fmt: skip
"""Goods too pale to stand out on cream."""
FLIP = {Good.FISH}
UNSEEN = {Good.ELECTRICITY, Good.FAITH, Good.ENTERTAINMENT, Good.PASSENGERS}
"""What no wagon has a picture of: three that go only by wire, and passengers, who look out of the windows themselves."""
TONES = 7


def painted(good: Good, folder: Path) -> Image.Image:
    render = Image.open(folder / f"{good.value}.png").convert("RGBA")
    mask = Image.open(folder / f"{good.value}.mask.png").getchannel("A")
    ys, xs = np.nonzero(np.asarray(mask) > 60)
    middle = ((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2)
    reach = np.hypot(xs - middle[0], ys - middle[1]).max()
    big = 4 * SIZE
    k = 0.43 * big / reach
    turn = (1 / k, 0, middle[0] - big / 2 / k, 0, 1 / k, middle[1] - big / 2 / k)
    seen, cut = (
        im.transform((big, big), Image.AFFINE, turn, Image.BICUBIC).resize(
            (2 * SIZE,) * 2, Image.LANCZOS
        )
        for im in (render.convert("RGB"), mask)
    )
    flat = (
        np.asarray(
            seen.filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.MedianFilter(5)), np.float32
        )
        / 255
    )
    light = flat @ np.array([0.3, 0.59, 0.11], np.float32)
    step = np.clip(light * TONES, 0, TONES)
    whole = np.floor(step)
    share = np.clip((step - whole - 0.5) * 3.2 + 0.5, 0, 1)
    toned = (whole + share) / TONES
    flat = flat * (0.3 + 0.7 * (toned / np.maximum(light, 0.02)))[..., None]
    grey = (flat @ np.array([0.3, 0.59, 0.11], np.float32))[..., None]
    flat = np.clip(grey + (flat - grey) * 1.3, 0, 1)
    line = cut.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1.0))
    ground = np.array(DEEP if good in PALE else CREAM, np.float32) / 255
    a, b = (np.asarray(im, np.float32)[..., None] / 255 for im in (cut, line))
    out = ground * (1 - b) + np.array(INK, np.float32) / 255 * b
    out = out * (1 - a) + flat * a
    done = Image.fromarray((out * 255).clip(0, 255).astype(np.uint8)).resize(
        (SIZE,) * 2, Image.LANCZOS
    )
    return done.transpose(Image.FLIP_LEFT_RIGHT) if good in FLIP else done


def main() -> None:
    folder = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    for good in Good:
        if good not in UNSEEN and (folder / f"{good.value}.mask.png").exists():
            painted(good, folder).save(OUT / f"{good.name.lower()}.webp", quality=92, method=6)


if __name__ == "__main__":
    main()
