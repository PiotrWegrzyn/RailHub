"""Lays a heap of broken stone, stone by stone, and draws it from above for the track's ballast.

Run from the repository's root: uv run python godot/blender/build_ballast.py [--new]

Two pictures come out, `ballast.png` with the stones' colours and how high they lie, `ballast_relief.png` with their slopes,
how much of the sky each spot sees and a number of its own for every stone. Both repeat every `SPAN` metres. The heap is kept
under `shots/`, so painting it again takes a few seconds; `--new` lays it anew.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "textures"
KEPT = HERE / "shots" / "ballast_heap.npz"
SPAN = 4.0
FINE = 2048
PX = SPAN / FINE
LOW, HIGH = -0.045, 0.060
"""What black and white mean in the picture of heights, in metres about the ballast's level."""
STONES = [
    ((103, 95, 82), 0.42),
    ((121, 109, 88), 0.18),
    ((95, 94, 90), 0.15),
    ((74, 68, 61), 0.13),
    ((138, 130, 114), 0.07),
    ((104, 82, 64), 0.05),
]
"""The colours of the stones and how much of the heap is each: the game's grey-brown, sandy, grey, dark, pale and rusty."""
GRIT = np.array([70.0, 61.0, 49.0])


def blur(a: np.ndarray, r: float) -> np.ndarray:
    """A picture that wraps round, blurred `r` pixels wide."""
    f = np.fft.rfftfreq(a.shape[1])[None, :]
    g = np.fft.fftfreq(a.shape[0])[:, None]
    k = np.exp(-2 * (np.pi * r) ** 2 * (f * f + g * g))
    return np.fft.irfft2(np.fft.rfft2(a) * k, a.shape).astype(np.float32)


def halve(a: np.ndarray) -> np.ndarray:
    n = a.shape[0] // 2
    return a.reshape(n, 2, n, 2, *a.shape[2:]).mean((1, 3))


def turned(rng: np.random.Generator) -> np.ndarray:
    """A stone's turn: any way round, but lying more or less on its broad side."""
    yaw, lean, way = rng.uniform(0, 2 * np.pi), rng.normal(0, 0.35), rng.uniform(0, 2 * np.pi)
    c, s = np.cos(yaw), np.sin(yaw)
    x, y = np.cos(way), np.sin(way)
    k = np.array([[0, 0, y], [0, 0, -x], [-y, x, 0]])
    tilt = np.eye(3) + np.sin(lean) * k + (1 - np.cos(lean)) * k @ k
    return tilt @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def stone(rng: np.random.Generator, size: float) -> tuple[np.ndarray, np.ndarray]:
    """The planes of a broken stone `size` metres long: their normals and how far off its middle each lies."""
    box = np.concatenate([np.eye(3), -np.eye(3)])
    n = np.concatenate(
        [box + rng.normal(0, 0.22, (6, 3)), rng.normal(size=(rng.integers(6, 11), 3))]
    )
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    d = rng.uniform(0.7, 1.0, len(n))
    axes = np.array([1.0, rng.uniform(0.66, 0.95), rng.uniform(0.5, 0.8)]) * size / 2
    m = (n / axes) @ turned(rng).T
    long = np.linalg.norm(m, axis=1)
    return m / long[:, None], d / long


class Heap:
    """Stones dropped one on another: how high the heap stands, which stone is on top and which of its faces."""

    def __init__(self) -> None:
        self.high = np.zeros((FINE, FINE), np.float32)
        self.who = np.full((FINE, FINE), -1, np.int32)
        self.face = np.zeros((FINE, FINE), np.int16)
        self.stones = 0

    def drop(self, rng: np.random.Generator, size: float, spots: np.ndarray, sunk: float) -> float:
        """One stone laid at the lowest of `spots`, a little sunk between the others; the ground it covers."""
        n, d = stone(rng, size)
        half = int(size * 0.62 / PX) + 1
        a = np.arange(-half, half + 1) * PX
        x, y = np.meshgrid(a, a)
        up, down = np.flatnonzero(n[:, 2] > 1e-3), np.flatnonzero(n[:, 2] < -1e-3)

        def rises(k: np.ndarray) -> np.ndarray:
            return (d[k, None, None] - n[k, 0, None, None] * x - n[k, 1, None, None] * y) / n[
                k, 2, None, None
            ]

        tops = rises(up)
        on = tops.argmin(0)
        top = np.take_along_axis(tops, on[None], 0)[0]
        under = rises(down).max(0)
        inside = top > under
        if inside.sum() < 9:
            return 0.0
        some = (slice(None, None, 3), slice(None, None, 3))
        lowest = np.inf
        for cx, cy in spots:
            ix = np.arange(cx - half, cx + half + 1) % FINE
            iy = np.arange(cy - half, cy + half + 1) % FINE
            lift = (self.high[np.ix_(iy[some[0]], ix[some[0]])] - under[some])[inside[some]].max()
            if lift < lowest:
                lowest, box = lift, np.ix_(iy, ix)
        z = (top + lowest - size * sunk).astype(np.float32)
        wins = inside & (z > self.high[box])
        self.high[box] = np.where(wins, z, self.high[box])
        self.who[box] = np.where(wins, self.stones, self.who[box])
        self.face[box] = np.where(wins, up[on], self.face[box])
        self.stones += 1
        return float(inside.sum()) * PX * PX


def lay(seed: int = 1850) -> Heap:
    """Two and a bit layers of stones where they fall lowest, then smaller ones into the deepest holes left."""
    rng = np.random.default_rng(seed)
    heap = Heap()
    covered = 0.0
    while covered < 2.2 * SPAN * SPAN:
        small = rng.random() < 0.18
        size = (
            rng.uniform(0.024, 0.036)
            if small
            else np.clip(rng.lognormal(np.log(0.058), 0.2), 0.036, 0.088)
        )
        covered += heap.drop(rng, size, rng.integers(0, FINE, (7, 2)), 0.16)
    for turn in range(9):
        deep = blur(heap.high, 0.012 / PX) - blur(heap.high, 0.16 / PX)
        cells = deep.reshape(FINE // 16, 16, FINE // 16, 16).min((1, 3))
        for spot in rng.permutation(np.argsort(cells.ravel())[:900]):
            at = np.array([spot % (FINE // 16), spot // (FINE // 16)]) * 16 + 8
            size = rng.uniform(0.026, 0.05) if turn < 6 else rng.uniform(0.02, 0.036)
            heap.drop(rng, size, at + rng.integers(-9, 10, (5, 2)), 0.2)
    print("stones", heap.stones)
    return heap


def sky_seen(high: np.ndarray, px: float) -> np.ndarray:
    """How much of the sky each spot sees, from the highest rise in each of twelve directions."""
    seen = np.zeros_like(high)
    for k in range(12):
        a = 2 * np.pi * (k + 0.5) / 12
        rise = np.zeros_like(high)
        for step in (1, 2, 3, 5, 8, 12, 18):
            dx, dy = round(np.cos(a) * step), round(np.sin(a) * step)
            rise = np.maximum(
                rise, (np.roll(high, (-dy, -dx), (0, 1)) - high) / (np.hypot(dx, dy) * px)
            )
        seen += 1 - rise / np.sqrt(1 + rise * rise)
    return seen / 12


def main() -> None:
    if "--new" in sys.argv or not KEPT.exists():
        heap = lay()
        KEPT.parent.mkdir(exist_ok=True)
        np.savez_compressed(KEPT, high=heap.high, who=heap.who, face=heap.face)
    kept = np.load(KEPT)
    who, face = kept["who"].astype(np.int64), kept["face"].astype(np.int64)
    high = kept["high"] - blur(kept["high"], 0.16 / PX)
    rng = np.random.default_rng(7)
    grain = blur(rng.normal(size=high.shape).astype(np.float32), 1.6)
    grain /= grain.std()
    grit = LOW + 0.006 + 0.003 * grain
    in_grit = high < grit
    high = np.maximum(high, grit)
    slope = np.stack(
        [
            -(np.roll(high, -1, 1) - np.roll(high, 1, 1)) / (2 * PX),
            -(np.roll(high, -1, 0) - np.roll(high, 1, 0)) / (2 * PX),
            np.ones_like(high),
        ],
        -1,
    )
    slope /= np.linalg.norm(slope, axis=-1, keepdims=True)
    slope = halve(slope)
    slope /= np.linalg.norm(slope, axis=-1, keepdims=True)
    low = halve(high)
    seen = sky_seen(low, 2 * PX)
    many = int(who.max()) + 1
    kind = rng.choice(len(STONES), many, p=[share for _, share in STONES])
    paint = np.array([colour for colour, _ in STONES], float)[kind]
    paint *= np.clip(rng.normal(1, 0.09, many), 0.74, 1.28)[:, None]
    paint *= 1 + rng.normal(0, 0.010, (many, 3))
    colour = paint[who]
    colour *= (1 + 0.10 * (((who * 7919 + face * 104729) % 97) / 96 - 0.5))[..., None]
    speck = blur(rng.normal(size=high.shape).astype(np.float32), 0.8)
    colour *= (1 + 0.045 * speck / speck.std())[..., None]
    colour = np.where(in_grit[..., None], GRIT * (1 + 0.12 * grain[..., None]), colour)
    light = halve((np.clip(colour, 0, 255) / 255) ** 2.2)
    # nothing bigger than a hand's breadth may be lighter or darker, or the repeat shows from afar
    for k in range(3):
        wide = blur(light[..., k], 0.15 / (2 * PX))
        light[..., k] *= wide.mean() / wide
    sharp = np.where(in_grit, 0.0, rng.uniform(0.04, 1.0, many)[who])[::2, ::2]
    rgb = np.clip(light, 0, 1) ** (1 / 2.2) * 255
    tall = np.clip((low - LOW) / (HIGH - LOW), 0, 1) * 255
    Image.fromarray(np.uint8(np.round(np.dstack([rgb, tall])))).save(
        OUT / "ballast.png", optimize=True
    )
    relief = np.dstack([slope[..., 0] * 0.5 + 0.5, slope[..., 1] * 0.5 + 0.5, seen, sharp])
    Image.fromarray(np.uint8(np.round(np.clip(relief, 0, 1) * 255))).save(
        OUT / "ballast_relief.png", optimize=True
    )
    mean = (light.mean((0, 1)) ** (1 / 2.2) * 255).round(0)
    print("mean colour", mean, "level", low.mean().round(4), "sky seen", seen.mean().round(2))
    for name in ("ballast.png", "ballast_relief.png"):
        print(name, (OUT / name).stat().st_size)


if __name__ == "__main__":
    main()
