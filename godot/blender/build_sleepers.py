"""Draws the tops of eight hewn sleepers for the track, each with its own grain, splits and old spike holes.

Run from the repository's root: uv run python godot/blender/build_sleepers.py

`sleepers.png` has their colours and how high the wood stands, `sleepers_relief.png` its slopes. A sleeper lies along the
picture, 2.6 metres in all, and they lie one under another, a quarter of a metre each.
"""

from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "textures"
MANY = 8
LONG, WIDE = 2.6, 0.25
ACROSS, DOWN = 1024, 64
FINER = 3
W, H = ACROSS * FINER, DOWN * FINER
SEAT = 0.7535
"""How far from its middle each rail lies."""


def noise(rng: np.random.Generator, along: float, across: float) -> np.ndarray:
    """Noise from -1 to 1 or so, `along` by `across` metres a blotch."""
    a = rng.normal(size=(H * 2, W))
    f = np.fft.rfftfreq(W, LONG / W)[None, :]
    g = np.fft.fftfreq(H * 2, WIDE / H)[:, None]
    k = np.exp(-2 * (np.pi * 0.42) ** 2 * ((f * along) ** 2 + (g * across) ** 2))
    b = np.fft.irfft2(np.fft.rfft2(a) * k, a.shape)[:H]
    return b / b.std()


def sleeper(which: int) -> tuple[np.ndarray, np.ndarray]:
    """One sleeper's colours, linear, and how high its wood stands, in metres."""
    rng = np.random.default_rng(1850 + which)
    x, y = np.meshgrid((np.arange(W) + 0.5) * LONG / W, (np.arange(H) + 0.5) * WIDE / H)
    wander = 0.006 * noise(rng, 0.9, 0.4)
    old = which in (2, 6)
    base = np.array([78.0, 68.0, 56.0] if old else [60.0, 47.0, 36.0])
    base = base * rng.uniform(0.9, 1.1)
    fibre = (
        0.45 * noise(rng, 0.5, 0.011)
        + 0.35 * noise(rng, 0.25, 0.007)
        + 0.4 * noise(rng, 0.9, 0.022)
    )
    rows = np.clip((y + wander) / WIDE * H, 0, H - 1).astype(int)
    fibre = np.take_along_axis(fibre, rows, 0)
    high = 0.0011 * fibre
    tone = 1 + 0.13 * fibre + 0.07 * noise(rng, 0.35, 0.09)
    # the broad axe's strokes, a hand long, one beside another
    strokes = np.sin(
        (x + 0.15 * y + 0.03 * noise(rng, 0.5, 0.3)) * 2 * np.pi / rng.uniform(0.13, 0.19)
    )
    high += 0.0011 * strokes
    tone += 0.035 * strokes
    dark = np.zeros_like(x)

    def split(at: float, start: float, run: float, broad: float) -> None:
        """A crack from `start` along the grain, widest where it starts and closing over `run` metres."""
        nonlocal high, dark
        t = (x - start) / run
        lane = at + 0.012 * np.interp(x[0], np.linspace(0, LONG, 9), rng.normal(0, 0.5, 9))[None, :]
        half = broad / 2 * np.clip(1 - t, 0, 1) ** 0.6 * ((t >= 0) & (t <= 1))
        depth = np.clip((half - np.abs(y - lane)) / 0.0012 + 0.5, 0, 1) * (half > 0.0002)
        high = high - 0.009 * depth
        dark = np.maximum(dark, depth)

    for end in (0, 1):
        for _ in range(rng.integers(2, 5)):
            run = rng.uniform(0.18, 0.75)
            at, broad = rng.uniform(0.03, WIDE - 0.03), rng.uniform(0.005, 0.011)
            if end:
                x = LONG - x
            split(at, 0.0, run, broad)
            if end:
                x = LONG - x
    for _ in range(rng.integers(9, 16)):
        split(
            rng.uniform(0.015, WIDE - 0.015),
            rng.uniform(0, LONG),
            rng.uniform(0.07, 0.4),
            rng.uniform(0.0025, 0.0045),
        )
    for _ in range(rng.integers(0, 3)):
        kx, ky, size = rng.uniform(0.3, 2.3), rng.uniform(0.05, 0.2), rng.uniform(0.012, 0.024)
        r = np.hypot((x - kx) / 1.5, y - ky) / size
        tone *= 1 - 0.32 * np.exp(-(r**4)) - 0.1 * np.exp(-((r - 1.3) ** 2) / 0.05)
    for rail in (-SEAT, SEAT):
        for _ in range(rng.integers(1, 4)):
            hx = LONG / 2 + rail + rng.choice([-1, 1]) * rng.uniform(0.1, 0.17)
            hy = rng.uniform(0.04, 0.21)
            hole = np.clip((0.011 - np.maximum(np.abs(x - hx), np.abs(y - hy))) / 0.002, 0, 1)
            high -= 0.012 * hole
            dark = np.maximum(dark, hole)
    colour = base * np.clip(tone, 0.4, 1.7)[..., None]
    # weather has bleached the ridges of the grain and the worn edges, and rust has run off the plates
    grey = np.clip(0.34 * fibre + 0.1, 0, 1) * (0.55 if old else 0.3)
    rim = np.clip(1 - np.minimum(y, WIDE - y) / 0.012, 0, 1) * 0.35
    ends = np.clip(1 - np.minimum(x, LONG - x) / 0.10, 0, 1) * 0.3
    grey = np.clip(grey + rim + ends, 0, 0.8)[..., None]
    colour = colour * (1 - grey) + np.array([112.0, 102.0, 88.0]) * grey
    near = np.minimum(np.abs(x - LONG / 2 + SEAT), np.abs(x - LONG / 2 - SEAT))
    rust = np.clip(1 - near / (0.27 + 0.05 * noise(rng, 0.2, 0.05)), 0, 1)[..., None] * 0.4
    colour = (
        colour * (1 - rust)
        + np.array([74.0, 49.0, 33.0]) * rust * np.clip(tone, 0.6, 1.4)[..., None]
    )
    colour = colour * (1 - 0.8 * dark[..., None])
    return (np.clip(colour, 0, 255) / 255) ** 2.2, high


def small(a: np.ndarray) -> np.ndarray:
    return a.reshape(DOWN, FINER, ACROSS, FINER, *a.shape[2:]).mean((1, 3))


def main() -> None:
    colours, slopes = [], []
    for which in range(MANY):
        light, high = sleeper(which)
        dx = np.gradient(high, LONG / W, axis=1)
        dy = np.gradient(high, WIDE / H, axis=0)
        n = np.stack([-dx, -dy, np.ones_like(dx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        n = small(n)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        colours.append(np.clip(small(light), 0, 1) ** (1 / 2.2) * 255)
        slopes.append(np.clip(n * 0.5 + 0.5, 0, 1) * 255)
    for name, rows in (("sleepers", colours), ("sleepers_relief", slopes)):
        picture = Image.fromarray(np.uint8(np.round(np.concatenate(rows))))
        picture.save(OUT / f"{name}.png", optimize=True)
        print(
            name,
            picture.size,
            (OUT / f"{name}.png").stat().st_size,
            np.concatenate(rows).mean((0, 1)).round(),
        )


if __name__ == "__main__":
    main()
