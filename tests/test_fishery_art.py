import math

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import HexGrid
from railroads.ui.building_spots import SLOT_RADIUS
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.fishery import PLACES, Place
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Scene
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet

# How far the middle of two sixths of a hex lies from its fence, in metres.
ROOM = (FOOT_REACH / 2 - SLOT_RADIUS * math.cos(math.pi / 6) ** 2) * CELL_METRES


def test_three_fisheries_in_one_hex_are_three_different_places() -> None:
    sheet = SpriteSheet.load()
    constructions = Constructions(flat_map())
    for _ in PLACES:
        constructions.build(Building((5, 5), BuildingKind.FISHERY))
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])

    scenery = Scenery.of(constructions.tile_map, constructions, projection, sheet)

    names = [sheet.names[i] for i in scenery.sprite.tolist()]
    assert sorted(name for name in names if name.startswith("fishery")) == [
        f"fishery_{look}" for look in range(len(PLACES))
    ]


@pytest.mark.parametrize("place", PLACES)
def test_a_fishery_keeps_inside_the_fence_whichever_two_sixths_of_its_hex_it_takes(
    place: Place,
) -> None:
    scene = Scene()
    place.build(scene)
    edges = [(math.cos(turn), math.sin(turn)) for turn in np.radians(np.arange(30, 390, 60))]

    corners = np.array(scene.corners)

    on_ground = corners[corners[:, 2] < 0.5, :2]
    assert (on_ground @ np.array(edges).T).max() <= ROOM
