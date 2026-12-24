"""The paper mills: dark halls behind their open doors, the posts of their lofts kept under the eaves and a mill pond that lies flat."""

from __future__ import annotations

import math
import random

import numpy as np
import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import paper

BANK, INSIDE = (104, 86, 62), (44, 40, 40)
REEDS = ((88, 118, 56), (120, 140, 70), (140, 128, 76))
LILY, BLOOM = (70, 112, 58), (240, 226, 232)


def _under_the_eaves(kind: str, what: dict) -> None:
    if kind == "poly" and kit.like(what["rgb"], paper.PAPER_TAR, 30):
        at = np.asarray(what["at"], dtype=float)
        top = at[:, 2].max()
        if top - at[:, 2].min() > 0.8:
            at[at[:, 2] > top - 0.02, 2] -= 0.3
            what["at"] = at.tolist()


kit.changed(paper._paper_louvres, turn=_under_the_eaves)


def _hall_inside(p, f, block, eaves, rise, rng, steam, door=True) -> None:
    """The dark hall behind the great door, one leaf of which stands shut."""
    if not door:
        return
    u0, u1, v0, _ = block
    mid = (u0 + u1) / 2
    kit.made(
        kit.room(
            f.at, (mid - 1.5, mid + 1.5), (v0 + 0.05, v0 + 3.2), (0.02, 3.8), INSIDE, (92, 86, 78)
        ),
        still=True,
    )
    low, high = (
        kit.spot(*f.at(mid - 1.46, v0 + 0.02, 0.12)),
        kit.spot(*f.at(mid - 0.2, v0 + 0.1, 3.66)),
    )
    kit.made(kit.block(np.minimum(low, high), np.maximum(low, high), paper.PAPER_DOOR), still=True)
    for k in range(1, 6):
        s = mid - 1.46 + 1.26 * k / 6
        o.note(
            "bar",
            a=kit.spot(*f.at(s, v0, 0.2)),
            b=kit.spot(*f.at(s, v0, 3.6)),
            wide=0.03,
            rgb=kit.shade(paper.PAPER_DOOR, 0.72),
        )


kit.changed(paper._paper_machine_hall, add=_hall_inside)


@o.catches(paper._paper_pond)
def _pond(p, f, centre, radius, _) -> None:
    """The mill pond: a rim of trodden earth and stones round still water, lilies on it, reeds round it and ducks swimming."""
    (cu, cv), (ru, rv) = centre, radius
    rng = random.Random(7)
    middle = kit.spot(*f.at(cu, cv, 0.0)) * (1, 1, 0)
    turns = np.linspace(0, 2 * math.pi, 41)[:-1]
    ways = [
        np.array([ru * math.cos(t), rv * math.sin(t), 0.0])
        * (1 + 0.08 * math.sin(3 * t + 1.1) + 0.05 * math.sin(5 * t + 0.4))
        for t in turns
    ]

    def flat(share: float, high: float, colour, finish: str = "matte") -> o.Part:
        return o.Part([middle + q * share + kit.Z * high for q in ways], colour, finish, out=kit.Z)

    found = [flat(1.06, 0.03, BANK), flat(0.94, 0.05, kit.shade(paper.PAPER_WATER, 1.05), "glass")]
    for k in range(1, len(ways), 2):
        if ways[k][1] > -0.3 * rv:
            size = rng.uniform(0.14, 0.26)
            found += kit.lump(
                middle + ways[k], size, kit.shade(paper.PAPER_STONE, rng.uniform(0.7, 0.9)), 0.6
            )
    for _ in range(12):
        t, share = rng.uniform(0, math.tau), rng.uniform(0.45, 0.8)
        at = middle + np.array([ru * math.cos(t), rv * math.sin(t), 0.0]) * share + kit.Z * 0.07
        found += kit.disc(at, rng.uniform(0.25, 0.4), LILY, kit.Z, 0.0, 8)
        if rng.random() < 0.4:
            found += kit.lump(at, 0.1, BLOOM)
    kit.made(found, still=True)
    for k, way in enumerate(ways):
        if k % 2 or rng.random() < 0.3:
            continue
        for _ in range(rng.randint(3, 5)):
            foot = middle + way * rng.uniform(0.94, 1.04) + kit.X * rng.uniform(-0.3, 0.3)
            tip = foot + (rng.uniform(-0.15, 0.15), 0.0, rng.uniform(0.8, 1.6))
            o.note("bar", a=foot, b=tip, wide=0.08, rgb=rng.choice(REEDS), still=True)
    for du, dv, facing in ((-0.2, 0.1, 1), (0.25, -0.3, -1), (0.05, -0.05, 1)):
        paper._paper_duck(p, f, cu + ru * du, cv + rv * dv, 0.06, facing)
