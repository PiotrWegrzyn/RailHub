"""Grows a row of potatoes on its ridge leaf by leaf and photographs it as `build_bushes.py` does bushes, for the fields of the map.

Run from the repository's root: uv run python godot/blender/potato_row.py [--new] [--quick] [--quiet]

`potato_row.png`, beside this script, is `LONG` metres of the row as the camera of the game sees it, going on where it begins, for
`build_crops.py` to put among the other crops: the plants alone, as the ridge is the field's own business (`farm_ground.gdshader`). Its
foot is that of the ridge, and it stands `TALL` metres high on an upright strip."""

import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from photo_kit import KEPT, PITCH, Studio, linear, shown

LONG = 16.0
DEEP = 1.80
"""How many metres of the ground from front to back the picture takes in."""
TALL = DEEP * math.sin(PITCH) / math.cos(PITCH)
APART = 1.15
"""How far one ridge is from the next, in metres: more than the 75 cm of a real field, for the earth between the rows to show."""
PX = 1024
MIDDLE = 0.44
"""How far from the front of the picture the middle of the ridge lies."""
STANDS = {"ridged": MIDDLE, "bushy": True}
"""On a ridge of earth that the ground of the field draws, so far behind the strip, and in plants too big to thin out stalk by stalk
where a row ends: it ends in a round one."""
RIDGE = 0.20
PICTURE = HERE / "potato_row.png"
GREENS = np.array([(80, 118, 50), (70, 106, 46), (100, 138, 58), (88, 126, 60)])
SOIL = np.array([(118, 88, 62), (98, 72, 52), (134, 102, 74)])
PETAL = np.array([(244, 240, 232), (250, 248, 240), (226, 206, 232)])
WARM = np.array([1.03, 1.0, 1.05])
COOL = np.array([0.94, 1.0, 1.30])
LEVEL = (1.06, 0.56, 0.14)


def unit(v: np.ndarray) -> np.ndarray:
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


PLANTS = round(LONG / 0.34)


def plants(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Where each plant stands along the row, a hand's breadth out of line, and how big it grew."""
    many = PLANTS
    x = (np.arange(many) + 0.5 + rng.uniform(-0.22, 0.22, many)) * LONG / many
    size = np.clip(rng.normal(1.0, 0.13, many), 0.68, 1.25)
    size[rng.permutation(many)[:2]] = 0.42
    return np.c_[x, MIDDLE + rng.normal(0, 0.035, many)], size


def leaves(
    rng: np.random.Generator, at: np.ndarray, size: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Leaflets in sevens down their stalks, all over a low dome for every plant, six points to each, and their colours."""
    stalks = 62
    which = np.repeat(np.arange(len(size)), stalks)
    n = len(which)
    up = rng.uniform(0.02, 1.0, n) ** 0.7
    turn = rng.uniform(0, 2 * np.pi, n)
    out = np.sqrt(1 - up**2)
    way = np.stack([np.cos(turn) * out, np.sin(turn) * out, up], -1)
    half = np.array([0.27, 0.27, 0.50])
    root = (
        np.c_[at[which], np.full(n, RIDGE * 0.8)]
        + way * half * (size[which] * rng.uniform(0.66, 0.94, n))[:, None]
    )
    grow = unit(way * np.array([1, 1, 0.55]) + rng.normal(0, 0.28, (n, 3)) + np.array([0, 0, 0.12]))
    per = 7
    t = np.array([0.30, 0.34, 0.60, 0.64, 0.86, 0.90, 1.0])
    hand = np.array([-1, 1, -1, 1, -1, 1, 0])
    long = 0.17 * np.exp(rng.normal(0, 0.18, n)) * (0.75 + 0.35 * size[which])
    side = unit(np.cross(grow, np.array([0, 0, 1.0]) + rng.normal(0, 0.25, (n, 3))))
    droop = np.array([0, 0, -1.0]) * (t**2 * 0.055)[:, None]
    foot = root[:, None] + grow[:, None] * (long[:, None] * t)[..., None] + droop
    along = unit(
        grow[:, None] * 0.75
        + side[:, None] * hand[None, :, None] * 0.95
        + rng.normal(0, 0.16, (n, per, 3))
        + np.array([0, 0, -0.18])
    )
    face = unit(
        np.cross(
            along,
            np.cross(np.array([0, 0, 1.0]) + 0.55 * way[:, None], along)
            + rng.normal(0, 0.32, (n, per, 3)),
        )
    )
    across = unit(np.cross(face, along))
    big = np.array([0.72, 0.72, 0.95, 0.95, 1.05, 1.05, 1.25]) * np.exp(
        rng.normal(0, 0.15, (n, per))
    )
    shape = np.array(
        [(0, 0), (0.24, 0.42), (0.62, 0.40), (1, 0), (0.62, -0.40), (0.24, -0.42)]
    ) * np.array([0.072, 0.060])
    verts = (
        foot[:, :, None]
        + (along[:, :, None] * shape[:, 0:1] + across[:, :, None] * shape[:, 1:2])
        * big[..., None, None]
    )
    verts[..., 2] = np.maximum(verts[..., 2], 0.03)
    tone = (
        np.exp(rng.normal(0, 0.10, len(size)))[which][:, None]
        * np.exp(rng.normal(0, 0.15, (n, per)))
        * (0.72 + 0.42 * up[:, None])
    )
    green = linear(GREENS[rng.integers(0, len(GREENS), n)])[:, None] * tone[..., None]
    return verts.reshape(-1, 3), np.repeat(green.reshape(-1, 3), 6, 0)


def blossom(
    rng: np.random.Generator, at: np.ndarray, size: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Heads of white and here and there pale violet flowers, five petals in one round with a yellow middle, over the leaves."""
    verts, paint = [], []
    for (x, y), grown in zip(at, size, strict=True):
        if grown < 0.6:
            continue
        for _ in range(rng.choice([1, 1, 2, 2, 3, 3])):
            head = np.array(
                [
                    x + rng.normal(0, 0.13),
                    y + rng.normal(0, 0.12),
                    RIDGE * 0.8 + 0.50 * grown + rng.uniform(0.02, 0.10),
                ]
            )
            colour = linear(PETAL[rng.choice(3, p=[0.5, 0.34, 0.16])])
            for _ in range(rng.integers(4, 9)):
                spot = head + rng.normal(0, 1, 3) * np.array([0.045, 0.045, 0.022])
                facing = unit(np.array([rng.normal(0, 0.5), -0.6 + rng.normal(0, 0.4), 0.9]))
                first = unit(np.cross(facing, np.array([1.0, 0.2, 0.1])))
                second = np.cross(facing, first)
                r = rng.uniform(0.025, 0.033)
                for reach, off, shade in (
                    (r, 0.0, colour),
                    (0.32 * r, 0.004, linear(np.array([236, 190, 60]))),
                ):
                    ring = [
                        spot
                        + facing * off
                        + (first * math.cos(k * math.pi / 3) + second * math.sin(k * math.pi / 3))
                        * reach
                        for k in range(6)
                    ]
                    verts += ring
                    paint += [shade * rng.uniform(0.9, 1.05)] * 6
    return np.array(verts), np.array(paint)


def ridge(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The ridge the row stands on, earthed up with the hoe: crumbs and clods over an even slope."""
    nx, ny = round(LONG / 0.03), 34
    x, v = np.meshgrid(np.arange(nx + 1) / nx * LONG, np.linspace(-0.46, 0.46, ny + 1))

    def waves(size: float, seed: int) -> np.ndarray:
        own = np.random.default_rng(seed)
        many = max(4, round(LONG / size))
        grid = own.uniform(-1, 1, (64, many))
        a, b = x / LONG * many, (v + 0.5) / size
        i, j = np.floor(a).astype(int), np.floor(b).astype(int)
        f, g = a - i, b - j
        f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)

        def at(p: int, q: int) -> np.ndarray:
            return grid[(j + q) % 64, (i + p) % many]

        return (at(0, 0) * (1 - f) + at(1, 0) * f) * (1 - g) + (
            at(0, 1) * (1 - f) + at(1, 1) * f
        ) * g

    z = RIDGE * np.cos(np.clip(np.abs(v) / 0.46, 0, 1) * np.pi / 2) ** 1.4
    z = z + 0.022 * waves(0.10, 1) + 0.014 * waves(0.045, 2) + 0.02 * waves(0.4, 3)
    verts = np.stack([x, MIDDLE + v, z], -1).reshape(-1, 3)
    tone = np.clip(0.5 + 0.32 * waves(0.3, 4) + 0.3 * waves(0.07, 5), 0, 1).reshape(-1, 1)
    colours = linear(SOIL)
    paint = np.where(
        tone < 0.5,
        colours[1] + (colours[0] - colours[1]) * tone * 2,
        colours[0] + (colours[2] - colours[0]) * (tone * 2 - 1),
    )
    j, i = np.mgrid[0:ny, 0:nx]
    faces = np.stack(
        [
            j * (nx + 1) + i,
            j * (nx + 1) + i + 1,
            (j + 1) * (nx + 1) + i + 1,
            (j + 1) * (nx + 1) + i,
        ],
        -1,
    ).reshape(-1, 4)
    return verts, faces, paint


def grow() -> None:
    quick = "--quick" in sys.argv
    much = 24 if quick else 128
    studio = Studio()
    leaf = studio.matte("leaf", 1.0, 0.45, "paint")
    earth = studio.matte("earth", 1.0, 0.0, "paint")
    rng = np.random.default_rng(1600)
    at, size = plants(rng)
    for verts, paint, stuff in ((*leaves(rng, at, size), leaf), (*blossom(rng, at, size), leaf)):
        for shift in (-LONG, 0.0, LONG):
            moved = verts + np.array([shift, 0, 0])
            near = (moved[:, 0].reshape(-1, 6).max(1) > -0.6) & (
                moved[:, 0].reshape(-1, 6).min(1) < LONG + 0.6
            )
            some = moved.reshape(-1, 6, 3)[near].reshape(-1, 3)
            if len(some):
                own = paint.reshape(-1, 6, 3)[near].reshape(-1, 3)
                studio.put(
                    studio.mesh(
                        "leaves",
                        some,
                        np.arange(len(some)).reshape(-1, 6),
                        {"paint": own},
                        stuff,
                        False,
                    )
                )
    verts, faces, paint = ridge(rng)
    for shift in (-LONG, 0.0, LONG):
        # it hides what is behind it and throws its light, but is not in the picture
        studio.put(
            studio.mesh("ridge", verts, faces, {"paint": paint}, earth), (shift, 0, 0)
        ).is_holdout = True
        # its neighbours keep the light off its foot as they do in a field
        for side in (-1, 1):
            twin = studio.put(
                studio.mesh("beside", verts, faces, {"paint": paint}, earth),
                (shift, side * APART, 0),
            )
            twin.visible_camera = False
    bodies = [o for o in studio.scene.collection.objects if o.name.startswith("leaves")]
    for body in bodies:
        for side in (-1, 1):
            twin = studio.put(body.data, (0, side * APART, 0))
            twin.visible_camera = False
    high = round(PX * DEEP * math.sin(PITCH) / LONG)
    studio.aim(LONG, DEEP, (PX * 2, high * 2))
    sunny, cloudy = studio.in_sun_and_sky(much)
    plain = studio.painted(studio.glow("plain", "paint"), 32)
    np.savez_compressed(
        KEPT / "potatoes.npz",
        sun=sunny.astype(np.float16),
        sky=cloudy.astype(np.float16),
        plain=plain.astype(np.float16),
    )


def develop() -> None:
    from PIL import Image

    kept = {k: v.astype(np.float32) for k, v in np.load(KEPT / "potatoes.npz").items()}
    cover = kept["sun"][..., 3]
    rgb = (
        LEVEL[0] * kept["sun"][..., :3] * WARM
        + LEVEL[1] * kept["sky"][..., :3] * COOL
        + LEVEL[2] * kept["plain"][..., :3]
    )
    high, wide = cover.shape[0] // 2, cover.shape[1] // 2
    rgb = rgb.reshape(high, 2, wide, 2, 3).mean((1, 3))
    cover = cover.reshape(high, 2, wide, 2).mean((1, 3))
    solid = cover > 0.9
    print("potatoes: mean", (shown(rgb[solid].mean(0)) * 255).round(), "TALL", round(TALL, 3))
    plain = np.where(cover[..., None] > 1e-3, rgb / np.maximum(cover, 1e-3)[..., None], 0)
    out = np.dstack([shown(plain), cover])
    Image.fromarray(np.uint8(np.round(np.clip(out, 0, 1) * 255))).save(PICTURE, optimize=True)
    print(PICTURE.name, wide, "x", high, PICTURE.stat().st_size)


def main() -> None:
    if "bpy" in sys.modules:
        grow()
        return
    KEPT.mkdir(parents=True, exist_ok=True)
    if "--new" in sys.argv or not (KEPT / "potatoes.npz").exists():
        flags = [a for a in sys.argv[1:] if a == "--quick"]
        subprocess.run(
            ["blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python", __file__, "--", *flags],
            check=True, stdout=subprocess.DEVNULL if "--quiet" in sys.argv else None,
        )  # fmt: skip
    develop()


if __name__ == "__main__":
    main()
