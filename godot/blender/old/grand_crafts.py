"""The bigger tanneries and shoe factories: a front stays behind the store that stands before it."""

from __future__ import annotations

import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import grand_crafts

kit.near(1.0, grand_crafts._leather_front)
o.in_plane("side", grand_crafts._leather_wheel)
