"""The miso makers: the plaster band under a storehouse's eaves lies under its roof, and the big one's workshop goes behind the
storehouse that stands before it."""

from __future__ import annotations

from old import crafts_kit as kit

from railroads.ui.pixel.art import homes, mega_soy_factory, soy_and_miso

kit.near(1.5, soy_and_miso._miso_workshop)
kit.brought(0.15, soy_and_miso._sm_roof, most=1.6)


def _ledge(p, face, s0, s1, z, out, thick, colour) -> None:
    if kit.like(colour, soy_and_miso.SOY_PLASTER) and z > 4.0:
        z, out = (z - 0.3, 0.16) if out > 0.3 else (z - 0.15, 0.1)
    homes._ledge(p, face, s0, s1, z, out, thick, colour)


soy_and_miso._ledge = mega_soy_factory._ledge = _ledge
