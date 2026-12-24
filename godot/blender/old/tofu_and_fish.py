"""The tofu makers and fish dryers: hollow tiled roofs as one skin each with its courses standing on it, and grass that is only
trodden thin under the racks."""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import tofu_and_fish

COURSE, THICK = 0.07, 0.03
"""How wide a course of round tiles is on the picture, and how far it stands off the roof, in metres."""
OVER_BEAMS = o.TOWARDS * 0.2
"""How much nearer to the viewer a roof lies than it was drawn, for the beams it rests on to stay under it."""


@o.catches(tofu_and_fish._tf_slope)
def _slope(p, r, side, colour, rows, ns=10) -> None:
    middle = kit.spot(*tofu_and_fish._tf_at((r.u0 + r.u1) / 2, (r.v0 + r.v1) / 2, r.wall - 1.0))

    def at(s: float, t: float) -> np.ndarray:
        return kit.spot(*tofu_and_fish._tf_at(*r.at(s, t, side))) + OVER_BEAMS

    def face(corners: list, tone, off: float = 0.0) -> o.Part:
        found = o.Part(corners, tone, out=np.mean(corners, axis=0) - middle)
        found.at = found.at + found.n * off
        return found

    ts = np.linspace(0.0, 1.0, 7)
    grid = [[at(i / ns, t) for t in ts] for i in range(ns + 1)]
    found = [
        face([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]], colour)
        for i in range(ns)
        for j in range(6)
    ]
    if rows is None:
        kit.made(found)
        return
    a0, a1, _, _ = r._spans()
    long = a1 - a0 + 2 * r.verge
    many = max(2, round(long / rows))
    dark = kit.shade(colour, 0.78 if side < 0 or not r.along_u else 0.72)
    half = COURSE / 2 / long
    for k in range(1, many):
        s = k / many
        for t0, t1 in pairwise(ts):
            t0 = max(t0, 0.03)
            strip = [at(s - half, t0), at(s + half, t0), at(s + half, t1), at(s - half, t1)]
            found.append(face(strip, dark, THICK))
    drop, edge = kit.Z * 0.14, kit.shade(colour, 0.55)
    for i in range(ns):
        a, b = grid[i][6], grid[i + 1][6]
        out = (a - grid[i][5]) * (1, 1, 0)
        out = out / np.linalg.norm(out) * 0.03
        found.append(o.Part([a + out, b + out, b + out - drop, a + out - drop], edge, out=out))
    kit.made(found)


@o.catches(tofu_and_fish._tf_worn)
def _worn(p, outline, surface, share, seed) -> None:
    at = [tuple(kit.spot(*tofu_and_fish._tf_at(u, v, 0.0)) * (1, 1, 0)) for u, v in outline]
    o.note("ground", at=at, surface=surface, kerb=False, bare=share)
