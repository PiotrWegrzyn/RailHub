"""The slender skyscrapers: rooms with their lights on, lit halls and crowns glow of themselves."""

import old_art as o

from railroads.ui.pixel.art import deco_towers, slim_towers, tower_parts


@o.catches(tower_parts.glow)
def _glow(colour, k=tower_parts.GLOWING) -> None:
    o.SHINING.add(tuple(round(c * k) for c in colour))


for paint in (slim_towers.LOBBY, slim_towers.PARK_BRACE, deco_towers.EMBER):
    o.SHINING.add(paint.colour)
