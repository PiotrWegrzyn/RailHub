"""The cola bottler: the flat roof of its hall stops short of the round stair tower on its corner."""

from __future__ import annotations

from old import crafts_kit as kit

from railroads.ui.pixel.art import cola, homes


@kit.instead(cola._cola_roof)
def _roof(p, f) -> None:
    u0, u1, v0, v1 = cola.COLA_HALL
    tu, tv = cola.COLA_TOWER
    z0, z1, i = cola.COLA_ROOF, cola.COLA_PARAPET, 0.3
    for a0, a1, b0 in ((u0 + i, tu, v0 + i), (tu, u1 - i, tv)):
        p.polygon(
            [f.at(*q, z0) for q in ((a0, b0), (a1, b0), (a1, v1 - i), (a0, v1 - i))], cola.COLA_FELT
        )
    back, left = homes.Face(f, u0 + i, v1 - i, True), homes.Face(f, u0 + i, v0 + i, False)
    homes._pane(p, back, 0, u1 - u0 - 2 * i, z0, z1, cola.COLA_BRICK, k=0.92)
    homes._pane(p, left, 0, v1 - v0 - 2 * i, z0, z1, cola.COLA_BRICK, k=1.05)
