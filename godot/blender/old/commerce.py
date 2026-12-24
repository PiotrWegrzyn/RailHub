"""The jeweller: his name over the shop and his street clock standing on the pavement."""

from __future__ import annotations

import numpy as np
import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import commerce

X, Y, Z = np.eye(3)


@o.catches(commerce._street_clock)
def _street_clock(p, x, y) -> None:
    """A gilt clock on a fluted post, its face turned to the viewer."""
    at = kit.ground(x, y)
    post, gold = commerce.POST, commerce.GOLD
    foot = [
        (0, 0.42),
        (0.18, 0.42),
        (0.2, 0.3),
        (1.0, 0.26),
        (1.05, 0.15),
        (3.5, 0.11),
        (3.55, 0.2),
    ]
    kit.made(kit.lathe(at, foot, post, post, sides=12))
    kit.made(kit.lathe(at, [(1.05, 0.2), (1.2, 0.2)], gold, gold, sides=12))
    way = np.array([1.0, -1.0, 0.0]) / np.sqrt(2)
    middle = at + Z * 4.4
    rim = [(middle - way * 0.2, 0.9), (middle + way * 0.2, 0.9)]
    found = o.round_body(rim, way, gold, gold, 24)
    found += kit.clock(
        middle + way * 0.18, 0.84, way, kit.shade(gold, 0.8), (250, 248, 240), (30, 30, 34)
    )
    found += kit.lathe(middle + Z * 0.85, [(0, 0.3), (0.2, 0.16), (0.75, 0.0)], gold, sides=10)
    kit.made(found)


@o.catches(commerce._diamond)
def _diamond(p, x, y, wide) -> None:
    """The great cut diamond on its gilt stand over the roof: a table, a crown of facets, a girdle and a pavilion to a point."""
    at = Z * (9.0 + 2.2)
    stone = commerce.DIAMOND
    r = wide / kit.M / 2 / o.ROUND * 1.12
    levels = ((1.4, 0.0), (4.13, r), (4.45, r), (5.36, 0.58 * r))
    turns = [np.pi * (2 * k + 1) / 8 for k in range(8)]
    rims = [
        [at + Z * h + q * np.array([np.cos(t), np.sin(t), 0.0]) for t in turns] for h, q in levels
    ]
    found = [o.Part(rims[-1], kit.shade(stone, 1.0), "paint", out=Z)]
    for low, top, tone in zip(rims, rims[1:], (0.86, 0.97, 0.93), strict=False):
        for k in range(8):
            j = (k + 1) % 8
            quad = [low[k], low[j], top[j], top[k]]
            quad = quad[1:] if np.allclose(low[k], low[j]) else quad
            middle = sum(quad) / len(quad) - at
            shade = tone * (1.0 if k % 2 else 0.9)
            found.append(o.Part(quad, kit.shade(stone, shade), "paint", out=middle * (1, 1, 0) - Z))
    for part in found:
        part.at = part.at.copy()
    kit.made([part for part in found if part.n @ o.TOWARDS > 0], still=True)
    for u, v in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0)):
        foot, head = at + (u, v, 0.0), at + (0.12 * u, 0.12 * v, 1.75)
        o.note("bar", a=tuple(foot), b=tuple(head), wide=0.24, rgb=list(commerce.GOLD), still=True)


STEP = ((209, 202, 187), (130, 125, 116))
"""The slab before the jeweller's door and its riser, which hung in the air over the pavement."""


@o.mends("jeweller")
def _jeweller(name, parts):
    parts = [
        part
        for part in parts
        if not (kit.like(part.rgb, commerce.SPARK) and part.at[:, 2].min() > 11.0)
        and part.at[:, 1].max() < 10.0
        and not any(kit.like(part.rgb, step) for step in STEP)
    ]
    parts += kit.block((-0.73, -5.2, 0.0), (0.87, -4.05, 0.16), STEP[0])
    roof = max(
        (part for part in parts if part.n[2] > 0.9 and part.at[:, 2].min() > 10.5),
        key=lambda part: o._area(part.at),
    ).at
    (x0, y0, z), (x1, y1, _) = roof.min(axis=0), roof.max(axis=0)
    for (a0, b0), (a1, b1) in (
        ((x0, y0), (x1, y0)),
        ((x1, y0), (x1, y1)),
        ((x0, y1), (x1, y1)),
        ((x0, y0), (x0, y1)),
    ):
        parts = parts + kit.block(
            (a0 - 0.09, b0 - 0.09, z - 0.12), (a1 + 0.09, b1 + 0.09, z + 0.16), commerce.GOLD
        )
    where = kit.box_of((-3.3, 3.3), (-4.4, -3.9), (4.6, 5.3))
    return kit.reworded(parts, commerce.GOLD, "JEWELLER", taller=1.3, where=where)
