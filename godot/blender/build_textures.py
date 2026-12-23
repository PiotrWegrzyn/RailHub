"""Draws the textures that the trial's buildings share: only brick so far, for walls too big to lay brick by brick.

Run from the repository's root: uv run python godot/blender/build_textures.py

A texture is what a wall's paint is multiplied by, so one brick serves walls of any colour. It repeats every `building_kit.BRICKWORK`
metres both ways, and holds nothing bigger than a brick, or the repeat would show from afar.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "textures"
SIZE = 1024
FINER = 3
"""How many times finer than the texture it is drawn, for smooth edges."""
PAIRS, COURSES = 11, 48
"""How many times a stretcher and a header lie across it, and how many courses it is high: 25 by 8 cm for 4 m of wall."""
SPAN = 4.0
JOINT = 0.011


def scattered(rng: np.random.Generator, share: float, apart: float) -> np.ndarray:
    """Which bricks to pick out so that about a `share` of them are, no two nearer than `apart` metres: any that lay together
    would show as a stain, and again every few metres of wall."""
    picked = np.zeros((COURSES, 2 * PAIRS), bool)
    spots: list[tuple[float, float]] = []
    for one in rng.permutation(picked.size):
        row, which = divmod(int(one), 2 * PAIRS)
        spot = ((which / 2 + 0.5 * (row % 2)) * SPAN / PAIRS, row * SPAN / COURSES)
        across, up = np.abs(np.array(spots or [(SPAN, SPAN)]) - spot).T
        if (
            not spots
            or np.hypot(np.minimum(across, SPAN - across), np.minimum(up, SPAN - up)).min() > apart
        ):
            spots.append(spot)
            picked[row, which] = True
        if len(spots) >= share * picked.size:
            break
    return picked


def brick() -> Image.Image:
    """Flemish bond: a long brick and a short one in turn, the short over the middle of the long, every brick a shade of its
    own, a few burnt darker, its top edge catching the light and its foot in the shade, in joints of darker mortar."""
    n = SIZE * FINER
    rng = np.random.default_rng(1874)
    metres = (np.arange(n) + 0.5) * SPAN / n
    x = np.broadcast_to(metres, (n, n))
    up = np.broadcast_to(SPAN - metres[:, None], (n, n))
    high, pair = SPAN / COURSES, SPAN / PAIRS
    long = pair * 0.655
    row = np.floor(up / high).astype(int) % COURSES
    v = up - np.floor(up / high) * high
    along = (x + np.where(row % 2, pair / 2, 0.0) + long / 2) % SPAN
    one = np.floor(along / pair).astype(int) % PAIRS
    u = along - np.floor(along / pair) * pair
    header = u > long
    wide = np.where(header, pair - long, long)
    u = np.where(header, u - long, u)
    which = 2 * one + header

    def each(low: float, high_: float) -> np.ndarray:
        return rng.uniform(low, high_, (COURSES, 2 * PAIRS))[row, which]

    tone = each(0.9, 0.985) - 0.02 * header
    tone = np.where(scattered(rng, 0.07, 0.36)[row, which], tone * 0.86, tone)
    warm = each(-0.03, 0.03)
    colour = np.stack([tone * (1 + 0.3 * warm), tone * (1 + warm), tone * (1 - 0.5 * warm)], -1)
    rim = 0.009
    top = np.clip(1 - (high - JOINT / 2 - v) / rim, 0, 1)
    foot = np.clip(1 - (v - JOINT / 2) / rim, 0, 1)
    colour *= (1 + 0.05 * top - 0.13 * foot)[..., None]
    side = np.minimum(u, wide - u)
    lie = np.minimum(v, high - v)
    joint = (side < JOINT / 2) | (lie < JOINT / 2)
    colour = np.where(joint[..., None], np.array([0.66, 0.64, 0.62]), colour)
    colour = np.clip(colour, 0, 1) ** 2.2
    small = colour.reshape(SIZE, FINER, SIZE, FINER, 3).mean((1, 3))
    print("brick: a wall comes out", np.round((small.mean((0, 1))) ** (1 / 2.2), 3), "of its paint")
    return Image.fromarray(np.uint8(np.round(small ** (1 / 2.2) * 255)))


DRAWN = {"brick": brick}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name in sys.argv[1:] or DRAWN:
        image = DRAWN[name]().quantize(256, dither=Image.Dither.NONE)
        image.save(OUT / f"{name}.png", optimize=True)
        print(name, image.size, (OUT / f"{name}.png").stat().st_size)


if __name__ == "__main__":
    main()
