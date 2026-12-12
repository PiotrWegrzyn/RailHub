"""How buildings stand turned on the ground. Every building's front, still towards the viewer, runs
along the lower left and upper right edges of its hex (HEX_TURN), so all the buildings of a cell
stand square to each other and to the road round it, whichever of its sixths they take. Farms
filling their cell have their walls laid along its edges as they are drawn.

A building taking half its cell (railroads.sim.constructions.HALVES) lies that way on the upper or
lower half, along the line its half is split by. Only where track leaves it no half to lie on
(railroads.ui.building_spots.laid_out) does it stand on the right or left half, its model in
metres turned so its long lit wall runs up and down that line. Homes face their street and never
stand so."""

# How far every building turns its model on the ground, in degrees the way the hands of a clock
# go: its front runs along the lower left and upper right edges of its hex.
HEX_TURN = -15.0

# How far a building taking half its cell turns its model for each way it lies on its half.
LAYOUT_TURNS = {"lying": HEX_TURN, "standing": 45.0}


def laid_name(name: str, layout: str | None) -> str:
    """The sprite a building drawn as `name` shows on its half lying `layout` way: its own where
    the way turns it no further than every building, else one of its own for the way."""
    if layout is None or LAYOUT_TURNS[layout] == HEX_TURN:
        return name
    return f"{name}_{layout}"
