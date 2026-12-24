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
    where = kit.box_of((-2.8, 0.9), (-2.4, -1.2), (2.6, 3.0))
    return kit.reworded(parts, crafts.GILT, "SAUSAGES", taller=2.3, where=where)


@o.mends("saddler")
def _saddler(name, parts):
    where = kit.box_of((-10.6, -0.2), (-3.6, -2.6), (3.35, 3.8))
    return kit.reworded(parts, crafts.BUCKLE, "SADDLER", taller=1.25, where=where)


@o.mends("manor")
def _manor(name, parts):
    """The round lawn left open in the gravel drive, a kerb of stone round both and a bed of flowers in its middle."""
    lawn, near, far = np.array([0.0, -9.0, 0.0]), np.array([0.0, -10.8, 0.0]), 5.25
    r, sides = 3.25, 32
    turns = [2 * np.pi * k / sides for k in range(sides + 1)]
    way = [np.array([np.cos(t), np.sin(t), 0.0]) for t in turns]
    inner = [lawn + r * q for q in way]
    outer = [(near if q[1] < -1e-9 else lawn) + far * q for q in way]
    drive = [op for op in o.OPS if op["op"] == "ground" and op["kerb"] and len(op["at"]) > 40]
    for op in drive:
        o.OPS.remove(op)
        for a, b, c, d in zip(inner, inner[1:], outer[1:], outer, strict=False):
            o.OPS.append(op | {"at": [tuple(q) for q in (a, b, c, d)]})
    blooms = [part.rgb for part in parts if np.linalg.norm(part.at.mean(axis=0) - lawn) < 2.0]
    kept = [part for part in parts if np.linalg.norm(part.at.mean(axis=0) - lawn) > 2.0]
    stone = (196, 190, 176)
    for ring, wide in ((inner, -0.16), (outer, 0.16)):
        for k in range(sides):
            a, b = ring[k], ring[k + 1]
            quad = [a, b, b + way[k + 1] * wide, a + way[k] * wide]
            kept.append(o.Part([q + Z * 0.05 for q in quad], stone, out=Z))
    colours = list({tuple(c) for c in blooms}) or [(220, 60, 60)]
    bed = kit.heap(lawn, 1.35, 0.35, (70, 104, 52), colours, 0.13, 46, 3, finish="leaves")
    return kept + bed
