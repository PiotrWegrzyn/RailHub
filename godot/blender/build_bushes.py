"""Grows the meadow's hawthorns, hazels and blackthorns leaf by leaf and photographs them as `build_meadow.py` does grass.

Run from the repository's root: uv run python godot/blender/build_bushes.py [--new] [--quick] [--quiet]

`meadow_bushes.png` holds a bush to a square of `CARD` metres, its feet hidden in the grass, in its own colours and light;
alpha is what covers the ground, the dusk right under the bush too. `meadow_bushes.json` tells the shape of each as a few
eggs, middle and half sizes in metres, x to the right, y up and z towards the viewer, for the shade it throws.
"""

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_meadow import Blades, tuft
from photo_kit import KEPT, OUT, PITCH, Studio, linear, save, shown

CARD = 6.4
CARD_PX = 640
SHEET = (5, 2)
ROOT = 0.25
"""How far up its square a bush is rooted."""
LOOKS = (
    "hawthorn",
    "hawthorn",
    "hawthorn",
    "hawthorn",
    "hazel",
    "hazel",
    "hazel",
    "blackthorn",
    "blackthorn",
    "blackthorn",
)
LEAF = {"hawthorn": (0.050, 0.040), "hazel": (0.100, 0.082), "blackthorn": (0.050, 0.027)}
"""How long and wide a leaf is, in metres."""
GREEN = {"hawthorn": (108, 142, 60), "hazel": (124, 158, 68), "blackthorn": (96, 124, 66)}
BARK = {"hawthorn": (96, 84, 70), "hazel": (126, 104, 78), "blackthorn": (58, 50, 48)}
WARM = np.array([1.03, 1.0, 1.08])
COOL = np.array([0.92, 1.0, 1.36])
LEVEL = (0.68, 0.42, 0.10)
"""How much a leaf shows of the sun, of the sky and of itself whatever the light, so that a bush is soft from afar."""
CALM = 0.9
"""How much of what sets a leaf apart from those around it is left, as in the game's own smooth bushes."""


def crown(
    rng: np.random.Generator, kind: str
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """The balls of leaves a bush is made of, their middles and sizes, and the egg they all sit round."""
    many, middle, half, small, big, low = {
        "hawthorn": (34, (0, 0, 1.45), (1.62, 1.62, 1.18), 0.36, 0.72, -0.72),
        "hazel": (30, (0, 0, 2.25), (1.62, 1.62, 1.42), 0.42, 0.80, -0.62),
        "blackthorn": (36, (0, 0, 0.86), (1.95, 1.70, 0.80), 0.30, 0.56, -0.60),
    }[kind]
    grown = rng.uniform(0.86, 1.10)
    middle = np.array(middle) * grown
    half = (
        np.array(half)
        * grown
        * np.array([rng.uniform(0.9, 1.12), rng.uniform(0.9, 1.08), rng.uniform(0.92, 1.1)])
    )
    up = np.linspace(low, 0.98, many) + rng.normal(0, 0.05, many)
    up = np.clip(up, -0.95, 1.0)
    way = np.arange(many) * 2.399963 + rng.normal(0, 0.35, many)
    out = np.sqrt(1 - up**2)
    ways = np.stack([np.cos(way) * out, np.sin(way) * out, up], -1)
    r = rng.uniform(small, big, many) * grown * (1.0 - 0.18 * np.clip(up, 0, 1))
    at = middle + ways * half * rng.uniform(0.62, 1.0, many)[:, None]
    at[:, 2] = np.maximum(at[:, 2], r * 0.45)
    return at, r, middle, half


def unit(v: np.ndarray) -> np.ndarray:
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def leaves(
    rng: np.random.Generator, kind: str, at: np.ndarray, r: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Leaves, six points to each, along twigs all over the balls, and their colours."""
    long, wide = LEAF[kind]
    each, per, twig = {
        "hawthorn": (260, 9, 0.24),
        "hazel": (105, 7, 0.36),
        "blackthorn": (560, 10, 0.24),
    }[kind]
    many = np.maximum(12, (each * r**2 / 0.3).astype(int))
    ball = np.repeat(np.arange(len(r)), many)
    n = len(ball)
    ways = unit(rng.normal(0, 1, (n, 3)))
    root = at[ball] + ways * (r[ball] * rng.uniform(0.66, 0.98, n))[:, None]
    # twigs inside a neighbouring ball are never seen
    gap = np.linalg.norm(root[:, None] - at[None], axis=-1) / r[None]
    gap[np.arange(n), ball] = 9.0
    keep = (gap.min(1) > 0.62) & (root[:, 2] > 0.02)
    root, ways, ball = root[keep], ways[keep], ball[keep]
    n = len(root)
    grow = unit(ways + np.array([0, 0, 0.45]) + rng.normal(0, 0.38, (n, 3)))
    reach = twig * np.exp(rng.normal(0, 0.28, n))
    tone = np.exp(rng.normal(0, 0.10, len(r)))[ball] * np.exp(rng.normal(0, 0.10, n))
    k = np.arange(per)
    t = (k + 0.6) / per
    foot = root[:, None] + grow[:, None] * (reach[:, None] * t)[..., None]
    side = unit(np.cross(grow, rng.normal(0, 1, (n, 3))))
    other = np.cross(grow, side)
    turn = k * 2.399963 + rng.uniform(0, 2 * np.pi, (n, 1))
    away = np.cos(turn)[..., None] * side[:, None] + np.sin(turn)[..., None] * other[:, None]
    along = unit(
        away * rng.uniform(0.6, 1.0, (n, per, 1))
        + grow[:, None] * rng.uniform(0.35, 0.9, (n, per, 1))
        + rng.normal(0, 0.18, (n, per, 3))
    )
    face = unit(
        np.cross(
            along,
            np.cross(np.array([0, 0, 1.0]) + 0.5 * ways[:, None], along)
            + rng.normal(0, 0.45, (n, per, 3)),
        )
    )
    across = unit(np.cross(face, along))
    size = np.exp(rng.normal(0, 0.16, (n, per))) * (1.0 - 0.35 * t**3)
    shape = np.array([(0, 0), (0.28, 0.44), (0.68, 0.40), (1, 0), (0.68, -0.40), (0.28, -0.44)])
    verts = (
        foot[:, :, None]
        + (along[:, :, None] * (shape[:, 0:1] * long) + across[:, :, None] * (shape[:, 1:2] * wide))
        * size[..., None, None]
    )
    # leaves at the tips are the young ones, lighter and yellower
    young = np.clip(t[None] + rng.normal(0, 0.18, (n, per)), 0, 1) ** 2
    light = tone[:, None] * np.exp(rng.normal(0, 0.13, (n, per))) * (0.80 + 0.45 * young)
    tint = linear(GREEN[kind]) * np.stack([1 + 0.22 * young, 1 + 0.04 * young, 1 - 0.1 * young], -1)
    paint = np.repeat((tint * light[..., None]).reshape(-1, 3), 6, 0)
    return verts.reshape(-1, 3), paint


def balls(at: np.ndarray, r: np.ndarray, n: int = 12) -> tuple[np.ndarray, np.ndarray]:
    """Dark hearts of the balls of leaves, for no daylight to show through."""
    a, b = np.meshgrid(np.arange(n) * 2 * np.pi / n, np.linspace(0, np.pi, n // 2 + 1))
    one = np.stack([np.cos(a) * np.sin(b), np.sin(a) * np.sin(b), np.cos(b)], -1).reshape(-1, 3)
    j, i = np.mgrid[0 : n // 2, 0:n]
    quads = np.stack(
        [j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i], -1
    ).reshape(-1, 4)
    verts = at[:, None] + one[None] * r[:, None, None]
    return verts.reshape(-1, 3), (
        quads[None] + np.arange(len(r))[:, None, None] * len(one)
    ).reshape(-1, 4)


def stems(
    rng: np.random.Generator, kind: str, at: np.ndarray, r: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Stems from the root into every ball, bowing outwards, and bare twigs standing out of the leaves."""
    round_, steps = 6, 7
    base = {"hawthorn": 0.14, "hazel": 0.30, "blackthorn": 0.75}[kind]
    thick = {"hawthorn": 0.045, "hazel": 0.034, "blackthorn": 0.022}[kind]
    n = len(r)
    foot = np.c_[at[:, :2] * base + rng.normal(0, 0.06, (n, 2)), np.full(n, -0.1)]
    bend = np.c_[at[:, :2] * (base + 0.25), at[:, 2] * 0.62]
    t = np.linspace(0, 1, steps)[None, :, None]
    mid = (1 - t) ** 2 * foot[:, None] + 2 * t * (1 - t) * bend[:, None] + t**2 * at[:, None]
    wide = thick * np.exp(rng.normal(0, 0.25, n))[:, None] * (1 - 0.7 * t[..., 0])
    a = np.arange(round_) * 2 * np.pi / round_
    ring = np.stack([np.cos(a), np.sin(a), np.zeros(round_)], -1)
    verts = mid[:, :, None] + ring[None, None] * wide[..., None, None]
    j, i = np.mgrid[0 : steps - 1, 0:round_]
    quads = np.stack(
        [
            j * round_ + i,
            j * round_ + (i + 1) % round_,
            (j + 1) * round_ + (i + 1) % round_,
            (j + 1) * round_ + i,
        ],
        -1,
    ).reshape(-1, 4)
    return verts.reshape(-1, 3), (
        quads[None] + np.arange(n)[:, None, None] * steps * round_
    ).reshape(-1, 4)


def grow() -> None:
    quick = "--quick" in sys.argv
    much = 24 if quick else 160
    studio = Studio()
    leaf = studio.matte("leaf", 1.0, 0.45, "paint")
    wood = studio.matte("wood", 1.0, 0.0, "paint")
    turf = studio.matte("turf", 0.20)
    cols, rows = SHEET
    deep = CARD / math.sin(PITCH)
    plants, grass, shapes = [], Blades(), []
    for look, kind in enumerate(LOOKS):
        rng = np.random.default_rng(1860 + look)
        root = np.array([(look % cols + 0.5) * CARD, (look // cols + ROOT) * deep, 0.0])
        at, r, middle, half = crown(rng, kind)
        verts, paint = leaves(rng, kind, at, r)
        faces = np.arange(len(verts)).reshape(-1, 6)
        plants.append(
            studio.put(
                studio.mesh("leaves", verts, faces, {"paint": paint}, leaf, False), tuple(root)
            )
        )
        verts, faces = balls(at, r * 0.42)
        dark = np.tile(linear(GREEN[kind]) * 0.16, (len(verts), 1))
        plants.append(
            studio.put(studio.mesh("hearts", verts, faces, {"paint": dark}, wood), tuple(root))
        )
        verts, faces = stems(rng, kind, at, r)
        plants.append(
            studio.put(
                studio.mesh(
                    "stems",
                    verts,
                    faces,
                    {"paint": np.tile(linear(BARK[kind]), (len(verts), 1))},
                    wood,
                ),
                tuple(root),
            )
        )
        big = np.argsort(-r)[:7]
        eggs = [[*middle, *(half * 0.98)]] + [[*at[k], *([r[k] * 1.05] * 3)] for k in big]
        shapes.append(
            [[round(float(v), 3) for v in (e[0], e[2], -e[1], e[3], e[5], e[4])] for e in eggs]
        )
        # the grass it stands in
        for _ in range(230):
            way, far = rng.uniform(0, 2 * np.pi), math.sqrt(rng.uniform(0.25, 1.9))
            spot = root[:2] + np.array([math.cos(way) * half[0], math.sin(way) * half[1]]) * far
            tuft(rng, spot, grass, rng.uniform(0.22, 0.50))
        print(kind, len(plants), "leaves", len(paint) // 6)
    verts, quads, _, _ = grass.arrays()
    cut = studio.put(studio.mesh("grass", verts, quads, {}, turf))
    cut.is_holdout = True
    ground = studio.floor(turf, (-9, -9), (cols * CARD + 9, rows * deep + 9))
    size = CARD_PX // 2 if quick else CARD_PX
    studio.aim(cols * CARD, rows * deep, (cols * size, rows * size))
    ground.visible_camera = False
    sunny, cloudy = studio.in_sun_and_sky(much)
    plain = studio.painted(studio.glow("plain", "paint"), 32)
    ground.visible_camera = True
    for o in plants:
        o.visible_camera = False
    cut.hide_render = True
    studio.light(False, True)
    bed = studio.shoot(much, 1 / 0.20)
    np.savez_compressed(
        KEPT / "bushes.npz",
        sun=sunny.astype(np.float16),
        sky=cloudy.astype(np.float16),
        plain=plain.astype(np.float16),
        bed=bed[..., 0].astype(np.float16),
    )
    (OUT / "meadow_bushes.json").write_text(json.dumps({"looks": LOOKS, "eggs": shapes}) + "\n")


def calmed(rgb: np.ndarray, cover: np.ndarray, wide: float, keep: float) -> np.ndarray:
    """The leaves nearer to the tone of those `wide` metres around them, with `keep` of what sets each apart."""
    size = cover.shape[1] / SHEET[0] / CARD
    y = np.fft.fftfreq(cover.shape[0])[:, None]
    x = np.fft.rfftfreq(cover.shape[1])[None, :]
    round_ = np.exp(-2 * (np.pi * wide * size) ** 2 * (x**2 + y**2))

    def soft(a: np.ndarray) -> np.ndarray:
        return np.fft.irfft2(np.fft.rfft2(a) * round_, a.shape)

    around = np.maximum(soft(cover), 0.02)
    mean = np.dstack([soft(rgb[..., k]) / around for k in range(3)])
    full = np.maximum(cover, 0.02)[..., None]
    return np.maximum(mean + keep * (rgb / full - mean), 0) * cover[..., None]


def develop() -> None:
    kept = {k: v.astype(np.float32) for k, v in np.load(KEPT / "bushes.npz").items()}
    cover = kept["sun"][..., 3]
    rgb = (
        LEVEL[0] * kept["sun"][..., :3] * WARM
        + LEVEL[1] * kept["sky"][..., :3] * COOL
        + LEVEL[2] * kept["plain"][..., :3]
    )
    rgb = calmed(rgb, cover, 0.20, CALM)
    size = cover.shape[1] // SHEET[0]
    y, x = np.mgrid[0:size, 0:size] / size - np.array([1 - ROOT, 0.5])[:, None, None]
    near = np.tile(np.clip(1.6 - np.hypot(x / 0.42, y / 0.27), 0, 1), SHEET[::-1])
    dusk = 0.70 * np.clip(1.08 * (1.0 - kept["bed"]) - 0.12, 0, 1) * near
    solid = cover > 0.9
    print("bushes: mean", (shown(rgb[solid].mean(0)) * 255).round(), "dusk", dusk.max().round(2))
    save(np.dstack([shown(rgb), cover + (1 - cover) * dusk]), "meadow_bushes.png")


def main() -> None:
    if "bpy" in sys.modules:
        grow()
        return
    KEPT.mkdir(parents=True, exist_ok=True)
    if "--new" in sys.argv or not (KEPT / "bushes.npz").exists():
        flags = [a for a in sys.argv[1:] if a == "--quick"]
        subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "--python",
                __file__,
                "--",
                *flags,
            ],
            check=True,
            stdout=subprocess.DEVNULL if "--quiet" in sys.argv else None,
        )
    develop()


if __name__ == "__main__":
    main()
