"""The mega distillery: its people stand in their yard, not on the roofs the old picture painted them over, and its malting
range bears its name."""

from __future__ import annotations

import numpy as np
from old import crafts_kit as kit

from railroads.ui.pixel.art import mega_drinks
from railroads.ui.pixel.art.painter import shade

X, Y, Z = np.eye(3)
GILT = shade(mega_drinks.GILT, 0.85)

kit.near(0.0, mega_drinks._still_people)


def _name(p, u, v, wide, long, high) -> None:
    at = kit.spot(*mega_drinks._drinks_at(u, v)) + X * (wide / 2 + 0.05)
    count = max(3, round(long / 2.6))
    door = count // 2
    t0, t1 = door / count + 0.04, (door + 2) / count - 0.04
    left, right = at + Y * (t0 - 0.5) * long, at + Y * (t1 - 0.5) * long
    z = high - 3.6
    kit.made(kit.word(left + Z * z, right + Z * z, Z * 0.52, "DISTILLERY", mega_drinks.GILT, 0.19))


kit.changed(
    mega_drinks._still_malt_range,
    leave=lambda kind, what: kind == "bar" and kit.like(what["rgb"], GILT),
    add=_name,
)
