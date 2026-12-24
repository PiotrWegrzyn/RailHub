"""What the bigger butchers, distilleries and breweries are built of: their name boards in real words, the brick wall of a
butcher's yard and round heaps of fruit."""

from __future__ import annotations

import numpy as np
import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import grand_food
from railroads.ui.pixel.art.parts import METRE as M

X, Y, Z = np.eye(3)


def _barn_letters(p, x, y, length, depth, high) -> None:
    at = kit.ground(x, y)
    count = max(3, round(length / 2.4))
    t0, t1 = (count - 2) / count + 0.044, 1.0 - 0.008 - 0.7 / count
    left = at + X * (t0 - 0.5) * length - Y * (depth / 2 + 0.05)
    right = at + X * (t1 - 0.5) * length - Y * (depth / 2 + 0.05)
    z = high - 3.6
    kit.made(kit.word(left + Z * z, right + Z * z, Z * 0.5, "WHISKY", grand_food.GILT, 0.19))


kit.changed(
    grand_food._drink_malt_barn,
    leave=lambda kind, what: kind == "bar" and kit.like(what["rgb"], grand_food.GILT),
    add=_barn_letters,
)


def _butcher_letters(p, x, y, long, deep, floors) -> None:
    long, deep = long / M, deep / M
    at = kit.ground(x, y)
    half = 0.17 * long
    front = at - Y * (deep / 2 + 0.05) + Z * (3.2 - 0.4)
    text, gilt = "SAUSAGES", grand_food.CRAFT_GILT
    kit.made(kit.word(front - X * half, front + X * half, Z * 0.34, text, gilt, 0.2))


kit.changed(
    grand_food._craft_butcher_house,
    leave=lambda kind, what: (
        kind == "bar" and kit.like(what["rgb"], grand_food.CRAFT_GILT) and what["wide"] > 0.1
    ),
    add=_butcher_letters,
)


@o.catches(grand_food._craft_street_wall)
def _craft_street_wall(p, a, b) -> None:
    """A low yard wall of brick under a stone coping."""
    a, b = kit.ground(*a), kit.ground(*b)
    way = (b - a) / np.linalg.norm(b - a)
    side = np.cross(way, Z)
    side = side if side @ o.TOWARDS > 0 else -side
    thick = side * 0.12

    def slab(low: float, high: float, out: float, colour, finish: str) -> list:
        foot = np.array([a - thick * out, b - thick * out, b + thick * out, a + thick * out])
        found = o.hexahedron(foot + Z * low, foot + Z * high, colour, None)
        for part in found:
            part.finish = finish
        return found

    wall = slab(0.0, 1.6, 1.0, grand_food.GATE_BRICK, "brick")
    kit.made(wall + slab(1.55, 1.75, 1.7, grand_food.COPING, "matte"))


@o.catches(grand_food._food_heap)
def _food_heap(p, x, y, r, colours) -> None:
    lumps = [kit.shade(c, k) for k in (1.0, 1.15) for c in colours]
    body = kit.shade(colours[0], 0.62)
    kit.made(kit.heap(kit.ground(x, y), r, 0.8 * r, body, lumps, 0.19, round(46 * r * r), 4))
