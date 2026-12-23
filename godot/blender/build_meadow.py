"""Grows the meadow blade by blade and photographs it from the game's angle, in the game's sun.

Run from the repository's root: uv run python godot/blender/build_meadow.py [--new] [nap] [tufts] [flowers]

The camera never turns, so a picture of real blades is as good as the blades. Three pictures come out:

`meadow_nap.png`, a mat of grass that repeats every `NAP` metres: how much of the sun and of the sky each spot sees,
red and green for short grass, blue and alpha for long.
`meadow_tufts.png`, tufts one to a square of `CARD` metres: red and green the same, blue how dry the blade is there, alpha
what covers the ground, the tuft's shade on it too.
`meadow_flowers.png`, clumps of flowers in their colours, a row each of daisies, buttercups, poppies and clover.

The photographs are kept under `shots/meadow/`, so developing them again takes a few seconds; `--new` takes them anew.
"""

import math
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from photo_kit import KEPT, PITCH, SUNNY, Studio, linear, save, shown

NAP = 16.0
NAP_PX = (2048, 1280)
CARD = 1.6
CARD_PX = 256
SHEET = (8, 6)
"""Tufts in a row and rows of them: three rows of short ones, two of long ones in seed, one of single ones for edges."""
BLOOMS = (8, 4)
FOLIAGE = 0.30
"""How much of the light a blade gives back, and `THROUGH`, how much it lets through."""
THROUGH = 0.16
DEEPER = 1.25
"""How much deeper than the sun leaves it the shade under a tuft is painted, for it to read from afar."""
MOST = 2.6
"""The light white stands for in the pictures, the mat of short grass having one on average."""
TIPS = 0.95
"""How much paler the grass of a tuft is at its tips than at its roots, which is what shows it from afar."""
DEPTH = 1.2
"""How much light and shade among the blades are drawn apart, for the game's soft tones to keep them."""


class Blades:
    """Ribbons of grass, each a strip of `ROWS` steps from its root to its tip."""

    ROWS = 5

    def __init__(self) -> None:
        self.verts: list[np.ndarray] = []
        self.dry: list[np.ndarray] = []
        self.pale: list[np.ndarray] = []
        self.count = 0

    def add(
        self,
        rng: np.random.Generator,
        root: np.ndarray,
        way: np.ndarray,
        high: np.ndarray,
        wide: np.ndarray | float,
        lean: np.ndarray,
        dry: np.ndarray | float = 0.3,
        pale: np.ndarray | float = 1.0,
        droop: float = 0.35,
        tips: float = 0.35,
    ) -> None:
        """Blades from `root`, `high` metres long, leaning `lean` of their length the way `way` and bowing at the tip,
        `dry` from green to straw, `tips` drier at the tip than at the root, and as light as `pale` says beside the
        usual one."""
        n = len(root)
        t = np.linspace(0, 1, self.ROWS)[None, :]
        out = lean[:, None] * t**1.7
        up = (
            t * np.sqrt(np.clip(1 - (lean[:, None] * t) ** 2, 0.05, 1))
            - droop * lean[:, None] ** 2 * t**3
        )
        foot = root if root.shape[1] == 3 else np.c_[root, np.zeros(n)]
        mid = np.stack(
            [
                foot[:, 0:1] + np.cos(way)[:, None] * out * high[:, None],
                foot[:, 1:2] + np.sin(way)[:, None] * out * high[:, None],
                foot[:, 2:3] + up * high[:, None],
            ],
            -1,
        )
        turn = way + np.pi / 2 + rng.normal(0, 0.7, n)
        half = (
            np.broadcast_to(wide, n)[:, None]
            / 2
            * np.clip(1.15 - t**2.2 * 1.15, 0.04, 1)
            * (0.7 + 0.6 * np.sqrt(t * (1.0001 - t * 0.6)))
        )
        side = (
            np.stack([np.cos(turn), np.sin(turn), rng.normal(0, 0.15, n)], -1)[:, None, :]
            * half[..., None]
        )
        self.verts.append(np.stack([mid - side, mid + side], 2).reshape(n, -1, 3))
        hue = np.clip(np.broadcast_to(dry, n)[:, None] + tips * (t - 0.5), 0, 1)
        self.dry.append(np.repeat(np.broadcast_to(hue, (n, self.ROWS)), 2, axis=1))
        self.pale.append(np.repeat(np.broadcast_to(pale, n), self.ROWS * 2))
        self.count += n

    def arrays(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        verts = np.concatenate(self.verts).reshape(-1, 3)
        per = self.ROWS * 2
        step = np.arange(self.ROWS - 1)[:, None] * 2 + np.array([0, 1, 3, 2])
        quads = (np.arange(self.count)[:, None, None] * per + step[None]).reshape(-1, 4)
        return verts, quads, np.concatenate(self.dry).reshape(-1), np.concatenate(self.pale)


def scatter(rng: np.random.Generator, size: float, apart: float) -> np.ndarray:
    """Spots about `apart` metres from each other, one to a square of that size, off its middle at random."""
    n = round(size / apart)
    y, x = np.mgrid[0:n, 0:n]
    return (np.stack([x, y], -1).reshape(-1, 2) + rng.uniform(0, 1, (n * n, 2))) * size / n


def waves(
    rng: np.random.Generator, p: np.ndarray, size: float, low: float, high: float
) -> np.ndarray:
    """A smooth wander over a patch of `size` metres that repeats with it, between about -1 and 1, its waves
    `low` to `high` metres long."""
    total = np.zeros(len(p))
    n = 24
    for _ in range(n):
        long = np.exp(rng.uniform(np.log(low), np.log(high)))
        a = rng.uniform(0, 2 * np.pi)
        k = np.round(np.array([np.cos(a), np.sin(a)]) * size / long)
        total += np.sin(2 * np.pi * (p @ k) / size + rng.uniform(0, 2 * np.pi))
    return total / math.sqrt(n / 2) / 1.6


def around(
    rng: np.random.Generator, at: np.ndarray, r: np.ndarray | float, n: int
) -> tuple[np.ndarray, np.ndarray]:
    """`n` spots round `at` and which way each lies from it."""
    way = rng.uniform(0, 2 * np.pi, n)
    return at + np.stack([np.cos(way), np.sin(way)], -1) * np.broadcast_to(r, n)[:, None], way


def mat(rng: np.random.Generator, long: bool) -> Blades:
    """A closed mat of grass: slim upright bunches standing close, no two as tall or as green, and single blades between."""
    grass = Blades()
    at = scatter(rng, NAP, 0.185 if long else 0.145)
    many = len(at)
    base = 0.62 if long else 0.38
    per = 18 if long else 14
    tall = (
        1
        + 0.17 * waves(rng, at, NAP, 0.35, 0.8)
        + 0.13 * waves(rng, at, NAP, 1.0, 2.4)
        + rng.normal(0, 0.24, many)
    )
    n = many * per
    root, way = around(
        rng, np.repeat(at, per, 0), rng.uniform(0, 1, n) ** 0.7 * (0.042 if long else 0.033), n
    )
    bent = np.repeat(
        rng.uniform(0, 2 * np.pi, many)
        if not long
        else 1.1 * waves(rng, at, NAP, 1.5, 5.0) + rng.normal(0, 0.5, many),
        per,
    )
    way = np.where(rng.uniform(0, 1, n) < 0.45, bent + rng.normal(0, 0.4, n), way)
    grass.add(
        rng,
        root,
        way,
        base * np.repeat(np.clip(tall, 0.35, 1.8), per) * rng.uniform(0.6, 1.08, n),
        rng.uniform(0.010, 0.018, n) * (1.2 if long else 1.0),
        np.clip(rng.gamma(2.0, 0.085, n) + np.repeat(rng.gamma(1.5, 0.05, many), per), 0.02, 0.75),
        pale=np.repeat(np.exp(rng.normal(0, 0.24, many)), per) * np.exp(rng.normal(0, 0.10, n)),
    )
    n = int(NAP * NAP * (110 if long else 190))
    grass.add(
        rng,
        rng.uniform(0, NAP, (n, 2)),
        rng.uniform(0, 2 * np.pi, n),
        base * rng.uniform(0.35, 0.8, n),
        rng.uniform(0.009, 0.017, n),
        np.clip(rng.gamma(2.0, 0.16, n), 0.03, 0.9),
        pale=np.exp(rng.normal(0, 0.2, n)),
    )
    return grass


def tuft(rng: np.random.Generator, at: np.ndarray, grass: Blades, tall: float) -> None:
    """A tuft of grass fanning out from one root, its longest blades about `tall` metres."""
    n = int(rng.uniform(62, 88) * (0.55 + 0.6 * tall))
    root, way = around(rng, at, rng.uniform(0, 1, n) ** 0.6 * (0.035 + 0.10 * tall), n)
    lean = np.clip(rng.beta(1.5, 3.8, n) * 0.95, 0.03, 0.92)
    pale = rng.uniform(0.62, 0.95) * np.exp(rng.normal(0, 0.16, n))
    grass.add(
        rng,
        root,
        way + rng.normal(0, 0.35, n),
        tall * rng.uniform(0.45, 1.12, n),
        rng.uniform(0.012, 0.024, n),
        lean,
        rng.beta(1.4, 2.6, n) * 0.7,
        pale,
        0.5,
        TIPS * (0.55 + 0.6 * tall),
    )


def seeding(rng: np.random.Generator, at: np.ndarray, grass: Blades) -> None:
    """Stalks in seed standing over a tuft, a few from each of its shoots."""
    for _ in range(rng.integers(6, 11)):
        foot, way = around(rng, at, rng.uniform(0, 0.12), 1)
        n = rng.integers(4, 8)
        root = foot + rng.normal(0, 0.012, (n, 2))
        way = way + rng.normal(0, 0.12, n)
        high = rng.uniform(0.85, 1.25) * rng.uniform(0.92, 1.04, n)
        lean = np.clip(rng.beta(1.5, 4.2) * 0.6 + rng.normal(0, 0.012, n), 0.01, 0.5)
        dry = rng.uniform(0.62, 0.9)
        grass.add(rng, root, way, high, 0.013, lean, dry, 0.8, 0.2)
        for k in range(n):
            ears = rng.integers(11, 17)
            t = 1 - np.linspace(0, rng.uniform(0.16, 0.26), ears)
            out = lean[k] * t**1.7 * high[k]
            up = (
                t * np.sqrt(np.clip(1 - (lean[k] * t) ** 2, 0.05, 1)) - 0.2 * lean[k] ** 2 * t**3
            ) * high[k]
            spot = np.c_[
                root[k, 0] + np.cos(way[k]) * out, root[k, 1] + np.sin(way[k]) * out, up - 0.012
            ]
            grass.add(
                rng,
                spot,
                rng.uniform(0, 2 * np.pi, ears),
                rng.uniform(0.032, 0.055, ears),
                rng.uniform(0.012, 0.018, ears),
                rng.uniform(0.25, 0.6, ears),
                min(dry + 0.15, 1.0),
                0.9,
                0.1,
            )


def group(rng: np.random.Generator, at: np.ndarray, grass: Blades, long: bool) -> None:
    """What stands on one card: a few tufts of all sizes together, or a big one in seed with small ones by it."""
    if long:
        tuft(rng, at, grass, rng.uniform(0.72, 0.95))
        seeding(rng, at, grass)
    for _ in range(rng.integers(2, 4) if long else rng.integers(3, 7)):
        off = np.clip(rng.normal(0, 0.24, 2), -0.42, 0.42)
        tuft(rng, at + off, grass, rng.uniform(0.45, 0.75) if long else rng.uniform(0.5, 0.95))


PETALS = {
    "daisy": (246, 239, 208),
    "buttercup": (248, 196, 22),
    "poppy": (222, 58, 38),
    "clover": (174, 104, 206),
}
"""The colours of the game's meadow flowers, deeper than they come out in the light of the scene."""
STALK = (128, 158, 82)


class Heads:
    """Flower heads and their stalks: faces of any number of corners, each point with its own colour."""

    def __init__(self) -> None:
        self.verts: list[np.ndarray] = []
        self.faces: list[tuple[int, ...]] = []
        self.paint: list[np.ndarray] = []
        self.count = 0

    def add(self, verts: np.ndarray, faces: list[tuple[int, ...]], paint: np.ndarray) -> None:
        self.faces += [tuple(i + self.count for i in f) for f in faces]
        self.verts.append(verts)
        self.paint.append(np.broadcast_to(paint, verts.shape))
        self.count += len(verts)

    def stalk(self, foot: np.ndarray, top: np.ndarray, wide: float) -> None:
        for side in (np.array([wide / 2, 0, 0]), np.array([0, wide / 2, 0])):
            self.add(
                np.array([foot - side, foot + side, top + side, top - side]),
                [(0, 1, 2, 3)],
                linear(STALK),
            )

    def disc(
        self,
        at: np.ndarray,
        up: np.ndarray,
        r: float,
        petals: int,
        notch: float,
        sink: float,
        paint: np.ndarray,
    ) -> None:
        """Petals round a middle, their tips `sink` below it (above, when negative)."""
        across = np.cross(up, [0.3, 0.9, 0.1])
        across /= np.linalg.norm(across)
        along = np.cross(up, across)
        n = petals * 4
        a = np.arange(n) / n * 2 * np.pi
        out = r * np.where(np.arange(n) % 4 == 0, notch, np.where(np.arange(n) % 4 == 2, 1.0, 0.96))
        ring = (
            at
            + (np.cos(a)[:, None] * across + np.sin(a)[:, None] * along) * out[:, None]
            - up * sink * r
        )
        inner = (
            at
            + (np.cos(a)[:, None] * across + np.sin(a)[:, None] * along) * r * 0.45
            - up * sink * r * 0.25
        )
        verts = np.concatenate([ring, inner, at[None]])
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        faces += [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
        self.add(verts, faces, paint)

    def ball(
        self,
        at: np.ndarray,
        up: np.ndarray,
        r: float,
        tall: float,
        paint: np.ndarray,
        rough: float,
        rng: np.random.Generator,
    ) -> None:
        rings, round_ = 5, 9
        verts = []
        for i in range(rings + 1):
            b = np.pi * i / rings
            for k in range(round_):
                a = 2 * np.pi * (k + 0.5 * (i % 2)) / round_
                verts.append([np.sin(b) * np.cos(a), np.sin(b) * np.sin(a), np.cos(b) * tall])
        v = np.array(verts) * r * (1 + rng.normal(0, rough, len(verts)))[:, None]
        faces = [
            (
                i * round_ + k,
                i * round_ + (k + 1) % round_,
                (i + 1) * round_ + (k + 1) % round_,
                (i + 1) * round_ + k,
            )
            for i in range(rings)
            for k in range(round_)
        ]
        shade = np.linspace(1.15, 0.7, rings + 1).repeat(round_)[:, None]
        self.add(v + at, faces, paint * shade)


def bunches(rng: np.random.Generator, at: np.ndarray, kind: str, heads: Heads) -> None:
    """A bunch or two of one flower within reach of `at`, close enough to show from afar, and some standing alone."""
    size, high, many, wide = {
        "daisy": (0.037, (0.42, 0.58), (15, 27), 0.080),
        "buttercup": (0.027, (0.40, 0.58), (24, 42), 0.085),
        "poppy": (0.046, (0.44, 0.62), (9, 16), 0.090),
        "clover": (0.027, (0.36, 0.48), (22, 38), 0.080),
    }[kind]
    petal = linear(PETALS[kind])
    spots = []
    for k in range(rng.integers(1, 4)):
        a, r = rng.uniform(0, 2 * np.pi), 0.48 * math.sqrt(rng.uniform(0.05, 1))
        less = 1.0 if k == 0 else rng.uniform(0.3, 0.7)
        mid = at + r * np.array([math.cos(a), math.sin(a)])
        n = max(3, round(rng.integers(*many) * less))
        spots.append(mid + rng.normal(0, wide * math.sqrt(less), (n, 2)))
    spots.append(at + rng.normal(0, 0.28, (rng.integers(3, 8), 2)))
    for spot in np.concatenate(spots):
        tall = rng.uniform(*high)
        lean = rng.normal(0, 0.05, 2)
        top = np.array([spot[0] + lean[0], spot[1] + lean[1], tall])
        # what stands lower is hidden in the grass
        heads.stalk(np.array([spot[0] + lean[0] * 0.4, spot[1] + lean[1] * 0.4, 0.27]), top, 0.007)
        up = np.array([rng.normal(-0.12, 0.28), rng.normal(-0.10, 0.28), 1.0])
        up /= np.linalg.norm(up)
        r = size * rng.uniform(0.82, 1.15)
        tint = petal * rng.uniform(0.88, 1.06)
        if kind == "daisy":
            heads.disc(top, up, r, 11, 0.72, rng.uniform(-0.05, 0.22), tint)
            heads.ball(top + up * 0.003, up, r * 0.30, 0.55, linear((222, 172, 40)), 0.02, rng)
        elif kind == "buttercup":
            heads.disc(top, up, r, 5, 0.86, rng.uniform(-0.5, -0.2), tint)
        elif kind == "poppy":
            heads.disc(top, up, r, 4, 0.86, rng.uniform(-0.45, -0.1), tint)
            heads.ball(top + up * 0.004, up, r * 0.24, 0.8, linear((44, 34, 38)), 0.02, rng)
        else:
            heads.ball(top, up, r, 0.95, tint, 0.10, rng)


def grow() -> None:
    """Inside Blender: grows what is asked for and keeps the photographs as arrays."""
    wanted = sys.argv[sys.argv.index("--") + 1 :]
    quick = "--quick" in wanted
    much = 24 if quick else 160
    studio = Studio()
    leaf = studio.matte("leaf", FOLIAGE, THROUGH, "pale")
    earth = studio.matte("earth", FOLIAGE * 0.75)
    hue = studio.glow("hue", "dry")

    def blades(name: str, grass: Blades) -> object:
        verts, quads, dry, pale = grass.arrays()
        return studio.mesh(name, verts, quads, {"dry": dry, "pale": pale}, leaf)

    if "nap" in wanted:
        ground = studio.floor(earth, (-NAP, -NAP), (2 * NAP, 2 * NAP))
        studio.aim(NAP, NAP, (NAP_PX[0] // 2, NAP_PX[1] // 2) if quick else NAP_PX)
        for kind, long in (("short", False), ("long", True)):
            me = blades(kind, mat(np.random.default_rng(1850 + long), long))
            laid = [studio.put(me, (i * NAP, j * NAP, 0)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
            sunny, cloudy = studio.in_sun_and_sky(much, 1 / FOLIAGE)
            np.savez_compressed(
                KEPT / f"nap_{kind}.npz",
                sun=sunny[..., 0].astype(np.float16),
                sky=cloudy[..., 0].astype(np.float16),
            )
            studio.drop(*laid)
        studio.drop(ground)
    deep = CARD / math.sin(PITCH)
    size = CARD_PX // 2 if quick else CARD_PX
    if "tufts" in wanted:
        cols, rows = SHEET
        rng = np.random.default_rng(1851)
        grass = Blades()
        for row in range(rows):
            for col in range(cols):
                at = np.array([(col + 0.47) * CARD, (row + 0.27) * deep])
                if row < 5:
                    group(rng, at, grass, row >= 3)
                    continue
                for _ in range(1 + col % 3):
                    tuft(rng, at + rng.normal(0, 0.09, 2), grass, rng.uniform(0.34, 0.68))
        o = studio.put(blades("tufts", grass))
        ground = studio.floor(earth, (-9, -9), (cols * CARD + 9, rows * deep + 9))
        studio.aim(cols * CARD, rows * deep, (cols * size, rows * size))
        bed = studio.in_sun_and_sky(much, 1 / FOLIAGE / 0.75)
        ground.visible_camera = False
        sunny, cloudy = studio.in_sun_and_sky(much, 1 / FOLIAGE)
        kept = {
            "bed_sun": bed[0],
            "bed_sky": bed[1],
            "sun": sunny,
            "sky": cloudy,
            "dry": studio.painted(hue, 32),
        }
        kept = {k: v[..., 0] for k, v in kept.items()} | {"cover": sunny[..., 3]}
        np.savez_compressed(
            KEPT / "tufts.npz", **{k: v.astype(np.float16) for k, v in kept.items()}
        )
        studio.drop(o, ground)
    if "flowers" in wanted:
        cols, rows = BLOOMS
        rng = np.random.default_rng(1852)
        heads = Heads()
        for row, kind in enumerate(PETALS):
            for col in range(cols):
                bunches(rng, np.array([(col + 0.5) * CARD, (row + 0.36) * deep]), kind, heads)
        me = studio.bpy.data.meshes.new("flowers")
        me.from_pydata(np.concatenate(heads.verts).tolist(), [], heads.faces)
        a = me.attributes.new("paint", "FLOAT_COLOR", "POINT")
        rgb = np.concatenate(heads.paint)
        a.data.foreach_set("color", np.c_[rgb, np.ones(len(rgb))].astype(np.float32).ravel())
        me.materials.append(studio.matte("bloom", 1.0, 0.35, "paint"))
        studio.put(me)
        studio.aim(cols * CARD, rows * deep, (cols * size, rows * size))
        sunny, cloudy = studio.in_sun_and_sky(much)
        np.savez_compressed(
            KEPT / "flowers.npz", sun=sunny.astype(np.float16), sky=cloudy.astype(np.float16)
        )


def drawn_apart(a: np.ndarray, mean: float) -> np.ndarray:
    return (np.maximum(a, 0) / mean) ** DEPTH


def develop(wanted: list[str]) -> None:
    mat = np.load(KEPT / "nap_short.npz")
    even = {
        light: float(drawn_apart(mat[light].astype(np.float32), 1.0).mean()) ** (1 / DEPTH)
        for light in ("sun", "sky")
    }

    if "nap" in wanted:
        parts = []
        for kind in ("short", "long"):
            kept = np.load(KEPT / f"nap_{kind}.npz")
            for light in ("sun", "sky"):
                a = kept[light].astype(np.float32)
                print(
                    kind,
                    light,
                    "mean",
                    a.mean().round(3),
                    "spread",
                    a.std().round(3),
                    "p1 p99",
                    np.percentile(a, [1, 99]).round(2),
                )
                b = drawn_apart(a, 1.0)
                parts.append(b / b.mean() / MOST)
        save(np.dstack(parts), "meadow_nap.png")
    if "tufts" in wanted:
        kept = {k: v.astype(np.float32) for k, v in np.load(KEPT / "tufts.npz").items()}
        size = kept["sun"].shape[1] // SHEET[0]
        # what light is left on the ground under and beside each tuft, away from the edges of its square
        bare = SUNNY * (kept["bed_sun"] - kept["sun"] / 0.75) + (1 - SUNNY) * (
            kept["bed_sky"] - kept["sky"] / 0.75
        )
        cover = np.clip(1 - bare, 0, 1)
        edge = np.minimum(np.arange(size) + 0.5, size - np.arange(size) - 0.5) / size
        edge = np.clip((edge - 0.02) / 0.10, 0, 1)
        fade = np.tile(np.minimum.outer(edge, edge), SHEET[::-1])
        cover = np.maximum(kept["cover"], np.clip(DEEPER * (cover - 0.03), 0, 0.85) * fade)
        dry = np.where(kept["cover"] > 0.02, kept["dry"] / np.maximum(kept["cover"], 0.02), 0.4)
        solid = kept["cover"] > 0.3
        full = np.maximum(kept["cover"], 0.02)
        lit = {
            k: drawn_apart(kept[k] / full, even[k]) * kept["cover"] / MOST for k in ("sun", "sky")
        }
        print(
            "tufts: sun",
            kept["sun"][solid].mean().round(2),
            "sky",
            kept["sky"][solid].mean().round(2),
            "dry",
            dry[solid].mean().round(2),
        )
        # a breath of shade nobody sees would only make the cards bigger
        cover = np.where(cover < 0.03, 0.0, cover)
        save(np.dstack([lit["sun"], lit["sky"], dry, cover]), "meadow_tufts.png")
    if "flowers" in wanted:
        kept = {k: v.astype(np.float32) for k, v in np.load(KEPT / "flowers.npz").items()}
        rgb = SUNNY * kept["sun"][..., :3] + (1 - SUNNY) * kept["sky"][..., :3]
        there = kept["sun"][..., 3]
        save(np.dstack([shown(rgb), np.where(there < 0.01, 0.0, there)]), "meadow_flowers.png")


def main() -> None:
    if "bpy" in sys.modules:
        grow()
        return
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or ["nap", "tufts", "flowers"]
    files = {"nap": "nap_long.npz", "tufts": "tufts.npz", "flowers": "flowers.npz"}
    KEPT.mkdir(parents=True, exist_ok=True)
    new = [n for n in names if "--new" in sys.argv or not (KEPT / files[n]).exists()]
    if new:
        quick = ["--quick"] if "--quick" in sys.argv else []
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
                *new,
                *quick,
            ],
            check=True,
            stdout=subprocess.DEVNULL if "--quiet" in sys.argv else None,
        )
    develop(names)


if __name__ == "__main__":
    main()
