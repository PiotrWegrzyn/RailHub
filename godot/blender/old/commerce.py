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


@o.mends("jeweller")
def _jeweller(name, parts):
    where = kit.box_of((-5, 5), (-5, 5), (4.6, 5.3))
    return kit.reworded(parts, commerce.GOLD, "JEWELLER", taller=1.7, where=where)
