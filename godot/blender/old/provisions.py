"""The dairy: its milk churns, its sign of a drop of milk and its boarded door and window."""

from __future__ import annotations

import numpy as np
import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import provisions
from railroads.ui.pixel.art.parts import _on_wall

X, Y, Z = np.eye(3)
CHURN = ((0, 0.42), (0.1, 0.46), (1.25, 0.46), (1.55, 0.3), (1.75, 0.27), (1.8, 0.36), (2.0, 0.34))


@o.catches(provisions._churns)
def _churns(p, x, y, count) -> None:
    for k in range(count):
        at = kit.ground(x + 2.2 * k, y + 0.6 * (k % 2))
        tin = provisions.CHURN
        found = kit.lathe(at, CHURN, tin, kit.shade(tin, 1.12), sides=14)
        for h in (0.3, 1.1):
            found += kit.lathe(at, [(h, 0.485), (h + 0.08, 0.485)], kit.shade(tin, 0.72), sides=14)
        kit.made(found)


@o.catches(provisions._milk_sign)
def _milk_sign(p, a, b, t, drop, half=0.1) -> None:
    """A blue board with a drop of milk on it, flat on the wall."""
    corners = [
        kit.spot(*_on_wall(a, b, t + s * half, drop + d)) for s, d in ((-1, 2.6), (1, 2.6), (1, 0), (-1, 0))
    ]  # fmt: skip
    left, right, _, top = corners
    out = -Y
    kit.made([o.Part([q + out * 0.05 for q in corners], provisions.DAIRY_BLUE, "paint", out=out)])
    middle = (left + right) / 2 + (top - left) * 0.36
    wide, high = np.linalg.norm(right - left), np.linalg.norm(top - left)
    r = 0.3 * wide
    turns = np.linspace(-0.25 * np.pi, 1.25 * np.pi, 17)
    rim = [middle + X * r * np.cos(q) - Z * r * np.sin(q) for q in turns]
    rim.append(middle + Z * 0.5 * high)
    kit.made([o.Part([q + out * 0.08 for q in rim], provisions.MILK, out=out)])
