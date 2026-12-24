"""The potter, the pork butcher, the carpet weaver, the saddler and the manor: carpets that hang in the plane of their line,
the potter's door swung open, and names on the shops."""

from __future__ import annotations

import numpy as np
import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import crafts

X, Y, Z = np.eye(3)

kit.sloping(crafts._weave_hanging)


@o.catches(crafts._craft_mound)
def _craft_mound(p, x, y, half, tall, colour) -> None:
    lumps = [kit.shade(colour, k) for k in (0.86, 1.06, 0.94)]
    r = half / kit.M / o.ROUND * 1.1
    kit.made(kit.heap(kit.ground(x, y), r, tall / kit.M, colour, lumps, 0.13, 16, 3))


@o.mends("potter")
def _potter(name, parts):
    """The left leaf of its blue door, swung out from the wall."""
    x, y = -2.4, -1.6
    near = kit.box_of((x - 0.7, x + 0.35), (y - 1.4, y + 0.4), (-1.0, 3.7))
    blue = crafts.COBALT
    kept = [
        part
        for part in parts
        if not (
            near(part.at.mean(axis=0))
            and (kit.like(part.rgb, blue) or kit.like(part.rgb, kit.shade(blue, 0.6)))
        )
    ]
    kept += kit.block((x - 0.06, y - 1.04, 0.05), (x, y, 3.6), blue)
    for k in (0.33, 0.66):
        at = y - 1.04 * k
        kept += kit.block((x, at - 0.03, 0.05), (x + 0.02, at + 0.03, 3.6), kit.shade(blue, 0.6))
    return kept


@o.mends("sausage_maker")
def _sausage_maker(name, parts):
    where = kit.box_of((-8.2, 1.2), (-2.4, -1.2), (2.5, 3.05))
    return kit.reworded(parts, crafts.GILT, "SAUSAGES", taller=2.1, where=where)


@o.mends("saddler")
def _saddler(name, parts):
    where = kit.box_of((-10.6, -0.2), (-3.6, -2.6), (3.35, 3.8))
    return kit.reworded(parts, crafts.BUCKLE, "SADDLER", taller=1.25, where=where)
