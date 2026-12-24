"""The hedges round the farms animals are kept on: mounds of leaves, instead of the hundreds of dots the old drawings speckle them
with, and tufts of rank grass."""

import math
from itertools import pairwise

import numpy as np
import old_art as o

from railroads.ui.pixel.art import herds

GREENS = ((58, 84, 38), (70, 100, 44), (82, 112, 50))


def _mound(middle, r: float, high: float, colour, finish="leaves") -> list[o.Part]:
    """A round clump of leaves, flat below."""
    rings = [(0.0, 0.8), (0.45, 1.0), (0.8, 0.72), (1.0, 0.0)]
    turns = np.linspace(0, 2 * math.pi, 9)[:-1]
    found = []
    for (z0, r0), (z1, r1) in pairwise(rings):
        for a, b in zip(turns, np.roll(turns, -1), strict=True):
            spots = [(r0, a, z0), (r0, b, z0), (r1, b, z1), (r1, a, z1)]
            at = [
                middle + (r * q * math.cos(t), r * q * math.sin(t), high * z) for q, t, z in spots
            ]
            at = at if r1 > 0 else at[:3]
            face = o.Part(np.array(at), colour, finish, soft=True, out=at[0] - middle + (0, 0, 0.1))
            uv = np.array([(p[0] + p[1], p[2] * 1.4 + p[0] - p[1]) for p in face.at]) / 4.0
            face.uv = uv
            found.append(face)
    return found


def _made(parts) -> None:
    o.note("made", parts=parts, rgb=[0, 0, 0], still=True)


@o.catches(herds._bush)
def _bush(p, x, y, r, rng, blossom=None) -> None:
    u, v, _ = o.place(x, y, upright=False)[0]
    drawn = np.random.default_rng(int(abs(u * 911 + v * 353)))
    parts = _mound(np.array([u, v, 0.0]), r * 0.95, r * 1.35, GREENS[drawn.integers(3)])
    for _ in range(2):
        way, off = drawn.uniform(0, 2 * math.pi), r * drawn.uniform(0.5, 0.8)
        spot = np.array([u + off * math.cos(way), v + off * math.sin(way), 0.0])
        parts += _mound(spot, r * 0.62, r * drawn.uniform(0.75, 1.1), GREENS[drawn.integers(3)])
    if blossom is not None:
        for _ in range(int(7 * r)):
            way, up = drawn.uniform(-0.75 * math.pi, 0.25 * math.pi), drawn.uniform(0.35, 1.0)
            out = r * 0.98 * math.cos(up * 1.1)
            spot = np.array([u + out * math.cos(way), v + out * math.sin(way), r * 1.3 * up])
            parts += o.ball(spot, 0.09, 0.09, blossom, False)
    _made(parts)


@o.catches(herds._tussock)
def _tussock(p, x, y, r, rng, flower=None) -> None:
    u, v, _ = o.place(x, y, upright=False)[0]
    drawn = np.random.default_rng(int(abs(u * 577 + v * 131)))
    parts = []
    for _ in range(7):
        spot = np.array([u, v, 0.0]) + (*(drawn.uniform(-0.6, 0.6, 2) * r), 0.0)
        tip = spot + (*(drawn.uniform(-0.25, 0.25, 2)), drawn.uniform(0.35, 0.6))
        side = np.array([0.07, 0.07, 0.0])
        at = np.array([spot - side, spot + side, tip])
        parts.append(
            o.Part(at, herds.RANK[int(drawn.integers(1, len(herds.RANK)))], out=(1, -1, 0.6))
        )
    _made(parts)
