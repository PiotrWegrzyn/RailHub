"""Leaves, and the people in the fields: crowns of trees and bushes heaped from clumps of leaves
(_fill_foliage, _fill_dome), as those of the woods, the orchards, the parks and the meadows are, weeping
willows, and the little figures at work among the crops (railroads.ui.pixel.art.stands).

Everything is measured in metres on the ground (parts.METRE), at the scale of the buildings, and
drawn once at the finest resolution (registry.MASTER_RESOLUTION)."""

import math
import random
from collections.abc import Callable

import numpy as np
from PIL import Image

from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import METRE, _bar
from railroads.ui.pixel.noise import noise, table_hash

type Draw = Callable[[Painter, Callable[..., Point]], None]

# Painter units to a metre, as in every building.
M = METRE

# The light falling on leaves: from the upper left and from above.
LIGHT = np.array((-0.62, -0.58, 0.53)) / np.linalg.norm((-0.62, -0.58, 0.53))


def _fill_ppm() -> float:
    """How many pixels a metre across takes in the sprites drawn now; a metre down the plane
    takes half that."""
    return M * fineness()


def _fill_at(X: float, Y: float, z: float = 0.0) -> Point:
    """Painter units of a point `z` metres up over (X, Y) on the plane, from the point (0, 0)."""
    return (X * M, Y * M / 2 - z * M)


class _FillThing:
    """Something standing at (X, Y) of its cell's plane, drawn as `sprite` with its foot at its
    anchor, laid over what is behind it by `sort` (its Y unless given)."""

    def __init__(self, X: float, Y: float, sprite: Sprite, sort: float | None = None) -> None:
        self.X, self.Y, self.sprite = X, Y, sprite
        self.sort = Y if sort is None else sort


def _fill_paste(dst: Image.Image, sprite: Sprite, x: float, y: float) -> None:
    """`sprite` laid over `dst` with its anchor at (x, y), cut to what fits."""
    im = sprite.image
    x0 = round(x - sprite.anchor[0])
    y0 = round(y - sprite.anchor[1])
    left, top = max(0, -x0), max(0, -y0)
    right = min(im.width, dst.width - x0)
    bottom = min(im.height, dst.height - y0)
    if right <= left or bottom <= top:
        return
    dst.alpha_composite(im, (x0 + left, y0 + top), (left, top, right, bottom))


def _fill_hash(a, b, seed: int):
    """A repeatable random number from 0 to 1 for each pair of whole parts of `a` and `b`."""
    return table_hash(np.floor(a).astype(np.int64), np.floor(b).astype(np.int64), seed)


# Leafy things: crowns of overlapping round clumps of leaves, lit from the upper left, their
# leaves in clusters with dark hollows between, worked out pixel by pixel like the woods: their
# greens, from shaded to lit, by kind.
GREENS: dict[str, tuple[RGB, RGB, RGB]] = {
    "leafy": ((40, 62, 30), (78, 108, 50), (132, 160, 78)),
    "lime": ((44, 70, 32), (86, 120, 54), (146, 176, 84)),
    "fruit": ((46, 72, 34), (88, 118, 56), (140, 168, 82)),
    "dark": ((26, 46, 30), (50, 80, 50), (92, 124, 78)),
    "yew": ((22, 40, 28), (42, 70, 44), (80, 112, 70)),
    "box": ((32, 58, 30), (64, 98, 46), (112, 146, 70)),
    "poplar": ((40, 64, 32), (80, 112, 52), (138, 166, 80)),
    "copper": ((58, 30, 30), (108, 54, 50), (160, 96, 80)),
    "birch": ((52, 78, 34), (102, 132, 58), (170, 190, 96)),
    "willow": ((44, 66, 32), (94, 122, 52), (166, 186, 92)),
}


def _fill_foliage(lumps, greens, seed: int, grain=0.32, ragged=0.22, trunk=None, extra=None):
    """A crown of `lumps` (X, Y, z, r in metres from the foot), each a clump of leaves, in
    `greens` (dark, middle, light), over a trunk (half-width, top, bark colour, whitewashed up
    to) if given. Returns a sprite with its anchor at the foot."""
    ppm = _fill_ppm()
    sx = [X * ppm for X, Y, z, r in lumps]
    sy = [(Y / 2 - z) * ppm for X, Y, z, r in lumps]
    rr = [r * ppm for X, Y, z, r in lumps]
    left = math.floor(min(x - r for x, r in zip(sx, rr, strict=True))) - 4
    right = math.ceil(max(x + r for x, r in zip(sx, rr, strict=True))) + 4
    top = math.floor(min(y - r for y, r in zip(sy, rr, strict=True))) - 4
    bottom = max(math.ceil(max(y + r for y, r in zip(sy, rr, strict=True))) + 4, 4)
    if trunk is not None:
        left = min(left, -int(trunk[0] * ppm) - 4)
        right = max(right, int(trunk[0] * ppm) + 4)
    w, h = right - left, bottom - top
    jj, ii = np.meshgrid(
        np.arange(w, dtype=np.float32) + left + 0.5, np.arange(h, dtype=np.float32) + top + 0.5
    )
    mx, my = jj / ppm, ii / ppm
    best = np.full((h, w), -np.inf, np.float32)
    nx = np.zeros((h, w), np.float32)
    ny = np.zeros((h, w), np.float32)
    nz = np.zeros((h, w), np.float32)
    hz = np.zeros((h, w), np.float32)
    solid = np.zeros((h, w), bool)
    rag = noise(mx + seed * 3.1, my, 0.55, seed) - 0.5
    rag2 = noise(mx + 7.7, my + seed, 0.22, seed + 1) - 0.5
    edge = 1 + ragged * (rag * 1.4 + rag2 * 0.9)
    zs = [z for X, Y, z, r in lumps]
    ztop, zbot = max(zs) + 1e-6, min(zs)
    for (_, Y, z, r), cx, cy, R in zip(lumps, sx, sy, rr, strict=True):
        x0, x1 = max(0, int(cx - R * 1.4 - left)), min(w, int(cx + R * 1.4 - left) + 1)
        y0, y1 = max(0, int(cy - R * 1.4 - top)), min(h, int(cy + R * 1.4 - top) + 1)
        sl = (slice(y0, y1), slice(x0, x1))
        dx, dy = (jj[sl] - cx) / R, (ii[sl] - cy) / R
        d2 = dx * dx + dy * dy
        e = edge[sl]
        inside = d2 < e * e
        hh = np.sqrt(np.clip(e * e - d2, 0, None)) / np.maximum(e, 0.3)
        key = Y * 0.45 + z * 0.15 + hh * r
        take = inside & (key > best[sl])
        best[sl] = np.where(take, key, best[sl])
        nx[sl] = np.where(take, dx, nx[sl])
        ny[sl] = np.where(take, dy, ny[sl])
        nz[sl] = np.where(take, hh, nz[sl])
        hz[sl] = np.where(take, (z - zbot) / (ztop - zbot + 0.5), hz[sl])
        solid[sl] |= take
    nrm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    cl = noise(mx * 2.0 + 13, my * 2.0 + seed, grain * 2, seed + 2) - 0.5
    cl2 = noise(mx + 3, my + 5 + seed, grain * 0.7, seed + 3) - 0.5
    lam = np.clip(
        (nx / nrm + cl * 0.9) * LIGHT[0] + (ny / nrm + cl2 * 0.9) * LIGHT[1] + nz / nrm * LIGHT[2],
        0,
        1,
    )
    t = np.clip(0.08 + 0.95 * lam + 0.35 * cl + 0.25 * cl2, 0, 1)
    t = t * (0.72 + 0.28 * np.sqrt(np.clip(nz, 0, 1))) * (0.78 + 0.3 * hz)
    dark, mid, light = (np.asarray(c, np.float32) for c in greens)
    lo = dark + (mid - dark) * np.clip(t * 2, 0, 1)[..., None]
    hi = mid + (light - mid) * np.clip(t * 2 - 1, 0, 1)[..., None]
    col = np.where((t > 0.5)[..., None], hi, lo)
    hollow = solid & (cl + cl2 * 0.6 < -0.32) & (nz < 0.85)
    col[hollow] *= 0.55
    col *= (0.93 + 0.12 * _fill_hash(jj * 0.9, ii * 0.9, seed + 4))[..., None]
    rgba = np.zeros((h, w, 4), np.float32)
    if trunk is not None:
        half, ztop_t, bark, whitewash = trunk
        tx = jj / ppm
        tz = -ii / ppm
        stem = (np.abs(tx) < half * (1 - 0.25 * np.clip(tz / ztop_t, 0, 1))) & (tz > -0.05)
        stem &= tz < ztop_t
        lit = np.where(tx < -half * 0.2, 1.12, np.where(tx > half * 0.35, 0.72, 0.92))
        bark_col = np.asarray(bark, np.float32) * lit[..., None]
        bark_col *= (0.9 + 0.2 * _fill_hash(ii / 2, jj / 3, seed + 5))[..., None]
        if whitewash:
            lime = np.asarray((236, 234, 224), np.float32) * lit[..., None]
            bark_col = np.where((tz < whitewash)[..., None], lime, bark_col)
        rgba[stem, :3] = bark_col[stem]
        rgba[stem, 3] = 1
    rgba[solid, :3] = col[solid]
    rgba[solid, 3] = 1
    rim = solid & ~np.roll(solid, 1, 0) | solid & ~np.roll(solid, -1, 1)
    rgba[rim, 3] = 0.85
    if extra is not None:
        extra(rgba, jj, ii, solid, lam)
    img = Image.fromarray(np.clip(rgba * [1, 1, 1, 255], 0, 255).astype(np.uint8), "RGBA")
    return Sprite(img, (-left, -top))


def _fill_dome(rng: random.Random, radius: float, height: float, lumps: int = 11, squash=1.0):
    """Clumps of leaves heaped into a rounded crown `radius` metres wide whose middle stands
    `height` up."""
    out = [(0.0, 0.0, height, radius * 0.72)]
    for _ in range(lumps):
        a = rng.uniform(0, math.tau)
        el = rng.uniform(-0.35, 1.0)
        rad = radius * rng.uniform(0.42, 0.62)
        reach = radius - rad * 0.8
        X = math.cos(a) * math.cos(el * 1.2) * reach
        Y = math.sin(a) * math.cos(el * 1.2) * reach
        out.append((X, Y, height + math.sin(el * 1.1) * reach * squash, rad))
    return out


def _fill_willow(rng: random.Random, size: float = 1.0) -> Sprite:
    """A weeping willow: boughs spreading from a short trunk, each with long thin branches hanging
    down from it, the outer ones nearly to the ground, lit from the upper left."""
    boughs = [(0.0, 0.0, 9.0 * size, 2.6 * size)]
    for way in range(7):
        a, out = math.tau * (way + rng.uniform(-0.25, 0.25)) / 7, rng.uniform(2.6, 3.7) * size
        up = rng.uniform(5.6, 7.8) * size
        boughs.append((out * math.cos(a), out * math.sin(a), up, rng.uniform(1.7, 2.3) * size))
    dark, mid, light = GREENS["willow"]
    strands = []
    for x, y, up, wide in boughs:
        for _ in range(int(230 * size)):
            a, share = rng.uniform(0, math.tau), math.sqrt(rng.random())
            X, Y = x + wide * share * math.cos(a), y + wide * share * math.sin(a)
            top = up + wide * 0.55 * math.sqrt(1 - share * share)
            low = top - (0.3 + 0.7 * share**2) * (top - rng.uniform(0.4, 3.0) * size)
            lit = 0.46 - 0.22 * (X - x) / wide - 0.05 * X / size + 0.06 * (up / size - 7)
            strands.append((Y, X, top, low, lit + rng.uniform(-0.2, 0.2)))

    def toned(lit: float) -> RGB:
        lo, hi, t = (dark, mid, lit * 2) if lit < 0.5 else (mid, light, lit * 2 - 1)
        t = min(1.0, max(0.0, t))
        r, g, b = (round(x + (y - x) * t) for x, y in zip(lo, hi, strict=True))
        return r, g, b

    def draw(p: Painter, at_) -> None:
        _bar(p, at_(0, 0, 0), at_(0.3, 0, 6 * size), 0.8 * size * M, (92, 76, 54))
        _bar(p, at_(-0.2, 0, 0), at_(0.1, 0, 6 * size), 0.24 * size * M, (128, 108, 80))
        for x, y, up, wide in boughs:
            cx, cy = at_(x, y, up - wide * 0.4)
            across, high = wide * 0.85 * M, wide * 0.9 * M
            p.blob(cx - across, cy - high, cx + across, cy + high, shade(dark, 0.8))
        for Y, X, top, low, lit in sorted(strands):
            ends = [
                at_(X * (1 + 0.1 * t), Y * (1 + 0.1 * t), top + (low - top) * t)
                for t in (0, 0.35, 1)
            ]
            _bar(p, ends[0], ends[1], 0.2 * M, toned(lit + 0.22))
            _bar(p, ends[1], ends[2], 0.14 * M, toned(lit - 0.1))

    return _fill_painted(0.0, 0.0, draw, 8, 13, 5).sprite


def _fill_painted(X: float, Y: float, draw: Draw, half=6.0, tall=12.0, below=3.0) -> _FillThing:
    """Something drawn by `draw(p, at_)` round its foot at (X, Y), in a painter reaching `half`
    metres either side, `tall` up and `below` down; `at_` gives painter units of points of the
    plane."""
    p = Painter(2 * half * M, (tall + below) * M, (half * M, tall * M))

    def at_(x: float, y: float, z: float = 0.0) -> Point:
        return _fill_at(x - X, y - Y, z)

    draw(p, at_)
    return _FillThing(X, Y, p.sprite())


SKIN: RGB = (226, 184, 150)

# The clothes of the townsfolk of the 1850s: coats and dresses, dark and in a few bright colours.
COATS: list[RGB] = [
    (52, 56, 74), (90, 52, 46), (60, 70, 58), (40, 40, 44), (110, 96, 74), (128, 46, 48),
    (70, 86, 120), (150, 128, 96), (176, 60, 48), (60, 96, 150),
]  # fmt: skip

DRESSES: list[RGB] = [
    (150, 54, 60), (60, 80, 130), (86, 110, 84), (184, 170, 140), (120, 70, 110), (200, 186, 150),
    (70, 60, 56), (170, 120, 60), (200, 50, 50), (230, 190, 70), (70, 120, 180), (220, 120, 150),
]  # fmt: skip


def _fill_person(X: float, Y: float, rng: random.Random, kind: str | None = None) -> _FillThing:
    """A figure of a townsman, woman or child of the 1850s, as on a layout: coat, hat or bonnet."""
    kind = kind or rng.choice(("man", "woman", "woman", "man", "child"))
    tall = 1.75 if kind == "man" else 1.62 if kind == "woman" else 1.15
    coat = rng.choice(COATS)
    dress = rng.choice(DRESSES)
    if kind == "man":
        hat = rng.choice(("top", "cap", "bowler", None))
    else:
        hat = rng.choice(("bonnet", "scarf", None, "bonnet"))
    turn = rng.choice((-1, 1))
    look = rng.random()
    hair = rng.choice(((70, 50, 34), (150, 110, 60), (40, 32, 28), (190, 160, 110)))
    cloth = rng.choice(((236, 230, 214), (200, 170, 120), (150, 60, 70), (190, 50, 50)))

    def draw(p: Painter, a) -> None:
        x, y = a(X, Y)
        m = M
        k = tall / 1.75
        p.blob(x - 0.15 * m, y - 0.08 * m, x + 0.55 * m, y + 0.14 * m, (20, 26, 16), 70)
        if kind == "woman":
            hem, waist = y, y - 0.9 * m * k
            p.polygon(
                [
                    (x - 0.32 * m, hem),
                    (x + 0.32 * m, hem),
                    (x + 0.17 * m, waist),
                    (x - 0.17 * m, waist),
                ],
                dress,
            )
            p.polygon(
                [
                    (x + 0.05 * m, hem),
                    (x + 0.32 * m, hem),
                    (x + 0.17 * m, waist),
                    (x + 0.05 * m, waist),
                ],
                shade(dress, 0.78),
            )
            body = dress if look < 0.5 else coat
        else:
            leg = (46, 44, 48) if look < 0.7 else (110, 100, 84)
            _bar(p, (x - 0.08 * m, y), (x - 0.07 * m, y - 0.85 * m * k), 0.13 * m, leg)
            _bar(p, (x + 0.08 * m, y), (x + 0.07 * m, y - 0.85 * m * k), 0.13 * m, shade(leg, 0.8))
            body = coat
        top_b = y - 1.42 * m * k
        mid_b = y - (0.9 if kind == "woman" else 0.82) * m * k
        p.polygon(
            [
                (x - 0.19 * m, mid_b),
                (x + 0.19 * m, mid_b),
                (x + 0.16 * m, top_b),
                (x - 0.16 * m, top_b),
            ],
            body,
        )
        p.polygon(
            [
                (x + 0.03 * m, mid_b),
                (x + 0.19 * m, mid_b),
                (x + 0.16 * m, top_b),
                (x + 0.03 * m, top_b),
            ],
            shade(body, 0.78),
        )
        _bar(
            p,
            (x - 0.2 * m, top_b + 0.05 * m),
            (x - 0.22 * m - turn * 0.04 * m, mid_b + 0.05 * m),
            0.09 * m,
            shade(body, 0.95),
        )
        _bar(
            p,
            (x + 0.2 * m, top_b + 0.05 * m),
            (x + 0.22 * m, mid_b + 0.05 * m),
            0.09 * m,
            shade(body, 0.75),
        )
        hr = 0.12 * m * (1 if kind != "child" else 0.9)
        hy = top_b - hr * 1.05
        p.blob(x - hr, hy - hr * 1.1, x + hr, hy + hr * 1.05, SKIN)
        p.blob(x + hr * 0.1, hy - hr * 0.9, x + hr, hy + hr * 0.9, shade(SKIN, 0.82))
        brim = hy - hr * 0.7
        if hat == "top":
            p.polygon(
                [
                    (x - 0.11 * m, brim),
                    (x + 0.11 * m, brim),
                    (x + 0.11 * m, brim - 0.24 * m),
                    (x - 0.11 * m, brim - 0.24 * m),
                ],
                (26, 26, 30),
            )
            _bar(p, (x - 0.17 * m, brim), (x + 0.17 * m, brim), 0.04 * m, (26, 26, 30))
        elif hat in ("cap", "bowler"):
            felt = (40, 40, 44) if hat == "bowler" else (80, 72, 60)
            p.blob(x - hr * 1.05, hy - hr * 1.35, x + hr * 1.05, hy - hr * 0.2, felt)
        elif hat in ("bonnet", "scarf"):
            big = 1.25 if hat == "bonnet" else 1.15
            p.blob(x - hr * big, hy - hr * 1.4, x + hr * 1.1, hy + hr * 0.45, cloth)
            p.blob(x - hr * 0.6, hy - hr * 0.6, x + hr * 0.6, hy + hr * 0.72, SKIN)
        else:
            p.blob(x - hr, hy - hr * 1.15, x + hr, hy - hr * 0.3, hair)

    return _fill_painted(X, Y, draw, 1, 2.4, 0.4)
