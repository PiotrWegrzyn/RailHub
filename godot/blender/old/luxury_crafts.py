"""The luxury works: grass inside the crystal glassworks' hedges, and the perfumery's casks bound with whole hoops."""

from __future__ import annotations

from itertools import pairwise

import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import grounds, luxury_crafts
from railroads.ui.pixel.art.parts import shade

PAVED = (
    (1.0, 1.4, 1.5, 6.2),
    (1.4, 7.6, 5.0, 6.2),
    (7.6, 10.4, 1.5, 6.2),
    (8.2, 9.8, 0.0, 1.5),
    (10.4, 13.2, 4.0, 6.2),
    (13.2, 16.5, 1.5, 6.2),
)
"""The crystal glassworks' forecourt round its two lawns, in pieces: from u to u and from v to v."""


LAY = o.CAUGHT[grounds.lay_ground]


def _lay_ground(p, f, shape, surface, **how) -> None:
    if surface != "flagstones" or shape[0] != (1.0, 1.5):
        LAY(p, f, shape, surface, **how)
        return
    for u0, u1, v0, v1 in PAVED:
        LAY(p, f, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], surface, **how)


luxury_crafts.lay_ground = _lay_ground


@o.catches(luxury_crafts._perfume_casks)
def _casks(p, f, spots) -> None:
    oak, iron = luxury_crafts.PERFUME_OAK, (70, 62, 58)
    rings = (
        (0.0, 0.34),
        (0.08, 0.36),
        (0.14, 0.375),
        (0.28, 0.41),
        (0.34, 0.42),
        (0.66, 0.42),
        (0.72, 0.41),
        (0.86, 0.375),
        (0.92, 0.36),
        (1.0, 0.34),
    )
    for u, v in spots:
        at = kit.spot(*f.at(u, v, 0.0))
        found = []
        for k, (low, high) in enumerate(pairwise(rings)):
            body = kit.lathe(at, (low, high), iron if k % 2 else oak, sides=10)
            found += [part for part in body if abs(part.n[2]) < 0.9]
        kit.made([*found, *kit.disc(at + kit.Z, 0.33, shade(oak, 1.12), kit.Z, 0.0, 10)])
