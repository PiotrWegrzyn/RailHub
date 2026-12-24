"""The textile mills: rose brick as one wall covered with bricks rather than as thousands of them laid one by one, and coal in heaps."""

from __future__ import annotations

import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import textile

COAL, LUMPS = (46, 44, 48), ((78, 78, 86), (34, 34, 36), (92, 94, 102))


@o.catches(textile._textile_brickwork)
def _brickwork(p, wall, z0, z1, rng, brick=textile.TEXTILE_BRICK) -> None:
    o._brickwork(p, wall, z0, z1, brick, rng)


@o.catches(textile._textile_coal)
def _coal(p, f, u, v, r, rng) -> None:
    at = kit.spot(*f.at(u, v, 0.0))
    kit.made(kit.heap(at, 1.35 * r, 0.75 * r, COAL, LUMPS, 0.16, 26, 5, "coal"), still=True)
