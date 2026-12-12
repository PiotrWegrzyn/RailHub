import math

import numpy as np
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import HexGrid
from railroads.ui.building_spots import SLOT_RADIUS, cell_spots
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Scene
from railroads.ui.pixel.art.mirror_shop import works
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet

# How far the middle of two sixths of a hex lies from its fence, in metres.
ROOM = (FOOT_REACH / 2 - SLOT_RADIUS * math.cos(math.pi / 6) ** 2) * CELL_METRES
CELL = (6, 6)


def test_the_mirror_maker_keeps_inside_the_fence_whichever_two_sixths_of_its_hex_it_takes() -> None:
    scene = Scene()
    edges = [(math.cos(turn), math.sin(turn)) for turn in np.radians(np.arange(30, 390, 60))]

    works(scene)

    corners = np.array(scene.corners)
    on_ground = corners[corners[:, 2] < 0.5, :2]
    assert (on_ground @ np.array(edges).T).max() <= ROOM


def test_the_mirror_maker_is_drawn_right_where_its_two_sixths_have_it_stand() -> None:
    sheet = SpriteSheet.load()
    constructions = Constructions(flat_map())
    for kind in (BuildingKind.MIRROR_MAKER, BuildingKind.HOUSE, BuildingKind.TENEMENT):
        constructions.build(Building(CELL, kind))
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])
    [x, *_], [y, *_], *_ = cell_spots(constructions, CELL)

    scenery = Scenery.of(constructions.tile_map, constructions, projection, sheet)

    [at] = np.flatnonzero(scenery.sprite == sheet.index("mirror_maker"))
    assert math.dist((scenery.x[at], scenery.y[at]), projection.to_pixels(x, y)) < 1
