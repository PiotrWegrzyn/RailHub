"""The shoe factory's name on its gable."""

from __future__ import annotations

import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import craft_works


@o.mends("shoe_factory")
def _shoe_factory(name, parts):
    where = kit.box_of((-5.5, -2.3), (-0.3, 0.1), (12.0, 13.1))
    return kit.reworded(parts, craft_works.GILT, "SHOES", taller=1.05, where=where)
