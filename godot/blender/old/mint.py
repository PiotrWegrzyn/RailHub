"""The mint: its copper domes as one round shell each, with raised ribs, rather than as panels laid over one another."""

from __future__ import annotations

import math
from itertools import pairwise

import numpy as np
import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import silver_and_mint


@o.catches(silver_and_mint._mint_shell)
def _shell(p, f, u, v, r, z, rise, colour, ribs=12) -> None:
    foot = kit.spot(*f.at(u, v, z))
    turns = np.linspace(0, math.pi / 2, 9 if r > 2 else 6)
    profile = [(rise * math.sin(t), r * math.cos(t)) for t in turns]
    kit.made(kit.lathe(foot, profile, colour, sides=36 if r > 2 else 16))
    for k in range(ribs):
        way = -math.pi / 4 + 2 * math.pi * (k + 0.5) / ribs
        out = np.array([math.cos(way), math.sin(way), 0.0])
        if out @ o.TOWARDS < -0.45:
            continue
        spots = [
            foot + (out * r * math.cos(t) + kit.Z * rise * math.sin(t)) * 1.005
            for t in np.linspace(0, 0.43 * math.pi, 8)
        ]
        for a, b in pairwise(spots):
            o.note("bar", a=a, b=b, wide=0.14, rgb=kit.shade(colour, 1.2), still=0.3)
