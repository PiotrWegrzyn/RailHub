"""The luxury works in houses of their own: a dark roasting room behind the chocolate works' arch, and the couture house's dome
standing whole on its corner, before the mansard."""

from __future__ import annotations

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


def _edge_window(kind: str, what: dict) -> bool:
    """The round window of the drum that is only seen from its edge."""
    left = luxury_houses.FASHION_DOME[0] - luxury_houses.FASHION_U / 2 - 0.8 - 2.2
    return kind == "ball" and what["r"] > 0.3 and what["at"][0] < left


kit.brought(1.9, luxury_houses._fashion_dome, leave=_edge_window)
