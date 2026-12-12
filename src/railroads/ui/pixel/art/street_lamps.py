"""The lamps along the streets as lit models in metres (railroads.ui.pixel.art.street_parts): gas
lanterns on cast-iron posts, and the electric ones that came after them.

Each stands on its foot, its arm, if it has one, out over the road along u."""

import math

from railroads.ui.pixel.art.lit_scene import Paint, Scene
from railroads.ui.pixel.art.street_parts import limb, panel

IRON = Paint((44, 60, 52))
GLOW = Paint((252, 234, 172))


def gas_lamp(s: Scene) -> None:
    """A gas lamp: a fluted cast-iron post on a stepped foot, the bar the lamplighter rests his
    ladder on, and a four-sided lantern under a vented cap."""
    s.lathe([(0.0, 0.24), (0.10, 0.24), (0.12, 0.19), (0.62, 0.17)], IRON, sides=8)
    s.lathe([(0.62, 0.21), (0.72, 0.21), (0.78, 0.12), (0.92, 0.085)], IRON.toned(1.1), sides=8)
    s.lathe([(0.92, 0.085), (2.05, 0.066)], IRON, sides=8)
    s.lathe([(2.05, 0.10), (2.13, 0.10)], IRON.toned(1.15), IRON, sides=8)
    s.lathe([(2.13, 0.062), (2.95, 0.052)], IRON, sides=8)
    s.bar((0.0, -0.36, 2.80), (0.0, 0.36, 2.80), 0.045, IRON)
    for side in (-1.0, 1.0):
        s.lathe([(2.77, 0.045), (2.83, 0.045)], IRON, IRON, (0.0, side * 0.36), 6)
    s.lathe([(2.95, 0.05), (3.08, 0.13), (3.12, 0.15)], IRON, IRON, sides=8)
    foot, head, low, high = 0.135, 0.235, 3.12, 3.66
    corners = [(math.cos(a), math.sin(a)) for a in (math.pi * (k / 2 + 0.25) for k in range(4))]
    for (c0, n0), (c1, n1) in zip(corners, [*corners[1:], corners[0]], strict=True):
        f, h = foot * math.sqrt(2), head * math.sqrt(2)
        panel(
            s,
            [
                (c0 * f, n0 * f, low),
                (c1 * f, n1 * f, low),
                (c1 * h, n1 * h, high),
                (c0 * h, n0 * h, high),
            ],
            GLOW,
            (c0 + c1, n0 + n1, 0),
        )
        with s.thin():
            s.bar((c0 * f, n0 * f, low), (c0 * h, n0 * h, high), 0.032, IRON)
            s.bar((c0 * h, n0 * h, high), (c1 * h, n1 * h, high), 0.036, IRON)
            s.bar((c0 * f, n0 * f, low), (c1 * f, n1 * f, low), 0.036, IRON)
        peak = 0.075
        panel(
            s,
            [(c0 * h * 1.1, n0 * h * 1.1, high), (c1 * h * 1.1, n1 * h * 1.1, high)]
            + [(c1 * peak, n1 * peak, high + 0.24), (c0 * peak, n0 * peak, high + 0.24)],
            IRON.toned(1.2),
            (c0 + c1, n0 + n1, 1.0),
        )
    s.lathe([(high + 0.24, 0.085), (high + 0.32, 0.085)], IRON, IRON, sides=8)
    s.lathe(
        [(high + 0.32, 0.11), (high + 0.36, 0.11), (high + 0.44, 0.02)], IRON.toned(1.15), sides=8
    )


def arc_lamp(s: Scene) -> None:
    """A street light of the 1950s and 60s: a tapered concrete post with its arm out over the road
    and a long shade under it."""
    stone = Paint((190, 186, 174))
    s.lathe([(0.0, 0.17), (0.9, 0.16), (0.95, 0.12), (5.0, 0.075)], stone, sides=8)
    s.box((0.10, 0.18), (-0.07, 0.07), (0.45, 0.85), Paint((96, 100, 100)))
    limb(
        s,
        ((0.0, 0.0, 4.95), (0.10, 0.0, 5.45), (0.45, 0.0, 5.78), (1.05, 0.0, 5.88)),
        (0.075, 0.066, 0.055, 0.045),
        stone,
        8,
        ends=True,
    )
    shade = Paint((150, 158, 160))
    s.box((0.92, 1.72), (-0.13, 0.13), (5.86, 5.95), shade)
    s.box((0.97, 1.68), (-0.10, 0.10), (5.79, 5.86), GLOW)


def swan_neck(s: Scene) -> None:
    """An electric lamp of the 1900s to 50s: a cast post with a scroll that bends over like a
    swan's neck, a bowl of milky glass hanging from it under an enamelled shade."""
    s.lathe([(0.0, 0.26), (0.14, 0.26), (0.18, 0.18), (0.80, 0.15)], IRON, sides=8)
    s.lathe([(0.80, 0.19), (0.90, 0.19), (0.98, 0.10)], IRON.toned(1.15), sides=8)
    s.lathe([(0.98, 0.09), (4.10, 0.055)], IRON, sides=8)
    s.lathe([(2.30, 0.10), (2.40, 0.10)], IRON.toned(1.15), IRON, sides=8)
    s.lathe([(4.10, 0.09), (4.18, 0.09), (4.26, 0.03)], IRON.toned(1.15), sides=8)
    neck = [(0.02 + 0.46 * (1 - math.cos(a)), 4.16 + 0.46 * math.sin(a)) for a in _BOW]
    limb(s, [(u, 0.0, z) for u, z in neck], [0.048] * len(neck), IRON, 7, ends=True)
    curl = [(0.30 + 0.20 * math.cos(a), 3.92 - 0.20 * math.sin(a)) for a in _BOW]
    with s.thin():
        limb(s, [(u, 0.0, z) for u, z in curl], [0.026] * len(curl), IRON, 6, ends=True)
        s.bar((0.04, 0.0, 3.70), (0.14, 0.0, 3.86), 0.05, IRON)
    u, z = neck[-1]
    shade = Paint((58, 84, 74))
    s.lathe([(z - 0.12, 0.30), (z - 0.04, 0.16), (z + 0.06, 0.06)], shade, shade, (u, 0.0), 12)
    s.lathe(
        [(z - 0.40, 0.04), (z - 0.34, 0.14), (z - 0.22, 0.19), (z - 0.12, 0.19)],
        GLOW,
        None,
        (u, 0.0),
        12,
    )


_BOW = [math.pi * k / 8 for k in range(9)]


def slim_lamp(s: Scene) -> None:
    """A street light of today: a thin steel post and a flat head of small bright lamps."""
    steel = Paint((128, 134, 140))
    s.lathe([(0.0, 0.15), (0.06, 0.15), (0.08, 0.085), (5.6, 0.055)], steel, sides=8)
    s.box((0.06, 0.12), (-0.05, 0.05), (0.50, 0.86), steel.toned(0.8))
    limb(
        s,
        ((0.0, 0.0, 5.56), (0.10, 0.0, 5.70), (0.60, 0.0, 5.80)),
        (0.055, 0.05, 0.04),
        steel,
        7,
        ends=True,
    )
    s.box((0.50, 1.42), (-0.16, 0.16), (5.78, 5.85), steel.toned(0.9), steel.toned(1.1))
    s.box((0.58, 1.36), (-0.12, 0.12), (5.75, 5.78), Paint((246, 250, 255)))
