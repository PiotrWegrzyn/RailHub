"""The luxury works in houses of their own: a dark roasting room behind the chocolate works' arch, and the couture house's dome
standing whole on its corner, before the mansard."""

from __future__ import annotations

import math

import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import luxury_houses


def _roasting_room(p, f, rng) -> None:
    u0, _, v0, _ = luxury_houses.CHOC_ROASTER
    kit.made(
        kit.room(
            f.at,
            (u0 + 2.1, u0 + 4.9),
            (v0 + 0.05, v0 + 3.2),
            (0.02, 3.6),
            (62, 44, 36),
            (70, 46, 36),
        ),
        still=True,
    )


kit.changed(luxury_houses._choc_roaster, add=_roasting_room)


BEFORE = 1.9
"""How much nearer to the viewer the couture house's dome stands than its middle, for the mansard not to cut into its drum."""


def _round_window(kind: str, what: dict) -> bool:
    return kind == "ball" and what["r"] > 0.25


def _round_windows(p, f) -> None:
    """The round windows of the drum, each flat on it in its gilt ring."""
    cu, cv, r = luxury_houses.FASHION_DOME
    found = []
    for turn in (255, 315, 370):
        way = math.radians(turn)
        out = (math.cos(way), math.sin(way), 0.0)
        spot = f.at(cu + r * out[0], cv + r * out[1], luxury_houses.FASHION_CORNICE + 2.8)
        at = kit.spot(*spot) + o.TOWARDS * BEFORE
        found += kit.disc(at, 0.58, luxury_houses.FASHION_GOLD, out, 0.14, 18)
        found += kit.disc(at, 0.43, luxury_houses.FASHION_GLASS, out, 0.16, 18, "glass")
    kit.made(found)


kit.brought(BEFORE, luxury_houses._fashion_dome, leave=_round_window, add=_round_windows)
