"""Oil refineries, small, big and mega, each a lit model in metres
(railroads.ui.pixel.art.lit_scene) of its own time and place: a lamp oil works of the 1860s
(railroads.ui.pixel.art.oil_stills), a refinery of the 1930s (railroads.ui.pixel.art.oil_towers)
and one of today (railroads.ui.pixel.art.oil_crackers). All three keep their crude in a squat black
tank under a pale roof, and what they make shows amber."""

import math
from collections.abc import Callable, Sequence

from railroads.ui.pixel.art import oil_crackers, oil_stills, oil_towers
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.lit_farmsteads import _over
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Part, Scene, drawn, lit
from railroads.ui.pixel.art.mirror_works import heading, kept_in
from railroads.ui.pixel.art.oil_parts import (
    Flame,
    Plume,
    Worn,
    burning,
    haze,
    hex_room,
    worn_ground,
)
from railroads.ui.pixel.art.painter import Sprite

# How far from the middle of the hex to each of its edges the works' ground may reach, in metres,
# inside the railing along the road, and how far the corners of that ground lie.
EDGE = FOOT_REACH / 2 * CELL_METRES
CORNER = EDGE / math.cos(math.pi / 6)


def _works(
    build: Callable[[Scene], None],
    ground: Sequence[Worn],
    plumes: Sequence[Plume],
    flames: Sequence[Flame] = (),
) -> Sprite:
    """A refinery's picture: its model lit, with its shadow kept inside the railing, over the
    ground worn round it and under its smoke and its flares."""
    s = Scene()
    build(s)
    model = kept_in(drawn(lit(s, heading()), Part.WHOLE), (EDGE, CORNER))
    above = [haze(plumes), *(burning(flame) for flame in flames)]
    return _over([worn_ground(ground, hex_room(EDGE)), model, *above])


def refinery() -> Sprite:
    """The small refinery: a lamp oil works of the 1860s."""
    return _works(oil_stills.stills, oil_stills.GROUND, oil_stills.PLUMES)


def big_refinery() -> Sprite:
    """The big refinery: one of the 1930s."""
    return _works(oil_towers.towers, oil_towers.GROUND, oil_towers.PLUMES)


def mega_refinery() -> Sprite:
    """The mega refinery: one of today."""
    return _works(
        oil_crackers.crackers, oil_crackers.GROUND, oil_crackers.PLUMES, oil_crackers.FLAMES
    )
