"""The mega saddler: its trade in letters on the pediment of its shop."""

from __future__ import annotations

import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art.crafts import GILT


@o.mends("mega_saddler")
def _saddler(name, parts):
    where = kit.box_of((0.9, 3.3), (11.5, 12.2), (13.8, 14.4))
    return kit.reworded(parts, GILT, "SADDLER", taller=1.2, wider=1.12, where=where)
