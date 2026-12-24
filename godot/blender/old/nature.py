"""The trees that stand by farmsteads, which the old drawings paint leaf by leaf: here they are those of the lit models."""

import old_art as o

from railroads.ui.pixel.art import harbour, nature, sugar_estate
from railroads.ui.pixel.art.lit_scene import Scene

LEAFY, PALM = 8.6, 9.0
"""How high a broadleaved tree and a palm stand, in metres."""


@o.catches(nature.stand_tree)
def _stand_tree(p, x, y, draw) -> None:
    kind = draw.func.__name__
    seed = next((a for a in draw.args if isinstance(a, int)), 1)
    scene = Scene()
    if "palm" in kind:
        tall = PALM * (1.45 if kind == "_royal_palm" else 1.0)
        sugar_estate._palm(scene, tall, seed)
    else:
        harbour.tree(scene, LEAFY, seed, (82, 116, 52))
    u, v, _ = o.place(x, y, upright=False)[0]
    parts = o.shown_only(o.scene_parts(scene))
    for part in parts:
        part.at = part.at + (u, v, 0.0)
    o.note("made", parts=parts, rgb=[0, 0, 0])
