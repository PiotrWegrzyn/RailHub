"""Makes the textures the windows in Godot are built of: fluted walnut and faintly veined cream
marble, both running on without a seam, two pixels to a point of the screen,
the icons the icon font lacks and the world printed on paper.

    uv run python tools/godot/window_textures.py"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from railroads.mapgen.world import WorldLand
from railroads.ui.glyphs import Glyph, glyph_pixels
from railroads.ui.minimap import WORLD_NORTH, WORLD_SOUTH, WORLD_WIDTH, paper_world

OUT = ROOT / "godot" / "game" / "windows" / "textures"
ICONS = OUT.parent / "icons"
WALNUT = np.array([0x4E, 0x33, 0x24]) / 255
MARBLE = np.array([0xF0, 0xE8, 0xDC]) / 255
VEIN = np.array([0xC9, 0xB9, 0xA2]) / 255
SIDE = 1152
# How many pixels a point of the world map on the screen takes, for the sharpest screens.
SHARP = 3
FLUTE = 12


def noise(rng: np.random.Generator, tall: float, wide: float, rough: float = 1.6) -> np.ndarray:
    """Noise that runs on without a seam, its grains stretched `tall` and `wide`, from -1 to 1."""
    up = np.fft.fftfreq(SIDE)[:, None] * tall
    across = np.fft.fftfreq(SIDE)[None, :] * wide
    far = np.hypot(up, across)
    far[0, 0] = np.inf
    waves = np.fft.fft2(rng.normal(size=(SIDE, SIDE))) / np.maximum(far, 1 / SIDE) ** rough
    grown = np.fft.ifft2(waves).real
    return grown / np.abs(grown).max()


def walnut() -> np.ndarray:
    """Upright flutes, each rounded and lit from the left, cut into walnut with its grain."""
    rng = np.random.default_rng(1850)
    across = (np.arange(SIDE) % FLUTE + 0.5) / FLUTE
    round_ = np.clip((across - 0.12) / 0.76, 0, 1)
    slope = np.where((across > 0.12) & (across < 0.88), np.cos(round_ * np.pi), 0.0)
    groove = np.exp(-(np.minimum(across, 1 - across) ** 2) / 0.006)
    light = 1.0 + 0.17 * slope - 0.42 * groove
    grain = noise(rng, 16.0, 1.0, 1.1)
    figure = noise(rng, 3.0, 1.0, 2.2)
    pores = np.clip(noise(rng, 30.0, 0.6, 0.6) - 0.42, 0, 1) * 1.2
    shade = light[None, :] * (1.03 + 0.24 * grain + 0.06 * figure - pores)
    warm = 1 + np.stack([0.02 * figure, 0.0 * figure, -0.03 * figure], axis=-1)
    return WALNUT * shade[..., None] * warm


def marble() -> np.ndarray:
    """Cream marble: soft clouds and a few thin veins."""
    rng = np.random.default_rng(1868)
    cloud = noise(rng, 1.0, 1.0, 2.4)
    bend = noise(rng, 1.0, 1.3, 2.1)
    fine = noise(rng, 1.0, 1.0, 1.7)
    where = np.clip(noise(rng, 1.0, 1.0, 2.2) * 2.4 + 0.45, 0, 1)
    vein = np.exp(-((bend + 0.12 * fine) ** 2) / 0.00006) * where * 0.22
    vein += np.exp(-((bend + 0.12 * fine) ** 2) / 0.004) * where * 0.07
    base = (
        MARBLE * (1 + 0.012 * cloud + 0.012 * fine + rng.normal(0, 0.004, cloud.shape))[..., None]
    )
    return base + (VEIN - base) * vein[..., None]


def world() -> Image.Image:
    """The world map, cut to the latitudes it shows."""
    pixels = Image.fromarray(
        paper_world(WorldLand.load(ROOT / "src" / "railroads" / "maps" / "world-land.npz"))
    )
    tall = pixels.height
    cut = pixels.crop(
        (
            0,
            round((90 - WORLD_NORTH) / 180 * tall),
            pixels.width,
            round((90 - WORLD_SOUTH) / 180 * tall),
        )
    )
    wide = round(WORLD_WIDTH * SHARP)
    size = (wide, round(wide * (WORLD_NORTH - WORLD_SOUTH) / 360))
    return cut.convert("RGB").resize(size, Image.Resampling.LANCZOS)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, made in (("walnut", walnut()), ("marble", marble())):
        pixels = np.uint8(np.clip(made, 0, 1) * 255 + 0.5)
        Image.fromarray(pixels).save(OUT / f"{name}.webp", quality=92, method=6)
    world().save(OUT / "world.webp", quality=90, method=6)
    for glyph in Glyph:
        pixels = glyph_pixels(glyph, 128)
        Image.fromarray(pixels).save(ICONS / f"{glyph.value}.png", optimize=True)


if __name__ == "__main__":
    main()
