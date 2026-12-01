"""How a building taking half its cell is drawn for the way it lies on its half
(railroads.sim.constructions.HALVES). Lying on the upper or lower half it shows its front, as its
model is drawn; standing on the right or left half, which it does only where track leaves it no
half to lie on (railroads.ui.building_spots.laid_out), its model in metres is turned on the
ground so its long lit wall runs up and down the line its half is split by. Homes face their
street and never turn, and art drawn in painter units, which cannot turn, stands the same way on
either half (railroads.ui.pixel.art.registry). A building taking one sixth, a home too, always
stands turned by SIXTH_TURN, its front along edges of its hex."""

# How far each way of lying turns a model on the ground, in degrees the way the hands of a clock
# go.
LAYOUT_TURNS = {"lying": 0.0, "standing": 45.0}

# How far a building taking one sixth of its cell, homes too, turns its model on the ground, in
# degrees the way the hands of a clock go: its front, still towards the viewer, runs along the
# lower left and upper right edges of its hex.
SIXTH_TURN = -15.0


def laid_name(name: str, layout: str | None) -> str:
    """The sprite a building drawn as `name` shows on its half lying `layout` way: its own where
    the way does not turn it, else one of its own for the way."""
    if layout is None or not LAYOUT_TURNS[layout]:
        return name
    return f"{name}_{layout}"
