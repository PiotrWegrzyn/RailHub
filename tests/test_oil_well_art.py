import math

import numpy as np
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import HexGrid
from railroads.ui.building_spots import SLOT_RADIUS, cell_spots
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Paint, Part, Scene, Stuff, drawn, lit
from railroads.ui.pixel.art.oil_field import CRUDE, rig
from railroads.ui.pixel.art.painter import drawn_at
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet

# How far the middle of two sixths of a hex lies from its fence, in metres.
ROOM = (FOOT_REACH / 2 - SLOT_RADIUS * math.cos(math.pi / 6) ** 2) * CELL_METRES
CELL = (6, 6)


def test_the_oil_well_keeps_inside_the_fence_whichever_two_sixths_of_its_hex_it_takes() -> None:
    scene = Scene()
    edges = [(math.cos(turn), math.sin(turn)) for turn in np.radians(np.arange(30, 390, 60))]

    rig(scene)

    corners = np.array(scene.corners)
    on_ground = corners[corners[:, 2] < 0.5, :2]
    assert (on_ground @ np.array(edges).T).max() <= ROOM


def test_the_oil_well_is_drawn_right_where_its_two_sixths_have_it_stand() -> None:
    sheet = SpriteSheet.load()
    constructions = Constructions(flat_map())
    for kind in (BuildingKind.OIL_WELL, BuildingKind.HOUSE, BuildingKind.TENEMENT):
        constructions.build(Building(CELL, kind))
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])
    [x, *_], [y, *_], *_ = cell_spots(constructions, CELL)

    scenery = Scenery.of(constructions.tile_map, constructions, projection, sheet)

    [at] = np.flatnonzero(scenery.sprite == sheet.index("oil_well"))
    assert math.dist((scenery.x[at], scenery.y[at]), projection.to_pixels(x, y)) < 1


def test_crude_oil_stays_black_where_water_as_dark_gives_back_the_wall_beyond_it() -> None:
    def red_in_a_basin_of(paint: Paint) -> float:
        scene = Scene()
        surface = [(-3.0, 0.0, 0.2), (3.0, 0.0, 0.2), (3.0, 3.0, 0.2), (-3.0, 3.0, 0.2)]
        wall = [(-3.0, -0.5, 0.0), (3.0, -0.5, 0.0), (3.0, -0.5, 8.0), (-3.0, -0.5, 8.0)]
        scene.face(surface, paint, (0, 0, 1))
        scene.face(wall, Paint((200, 40, 40)), (0, 1, 0))
        with drawn_at(24):
            sprite = drawn(lit(scene, 30), Part.WHOLE)
        k = 24 * PIXEL_CELL_WIDTH / CELL_METRES
        x, y = -1.5 * math.sin(math.radians(30)), 1.5 * math.cos(math.radians(30))
        across = sprite.anchor[0] + round(x * k)
        down = sprite.anchor[1] + round((y * TILT - 0.2 * math.sqrt(1 - TILT**2)) * k)
        return float(np.asarray(sprite.image)[down, across, 0])

    water, crude = red_in_a_basin_of(Paint(CRUDE.colour, Stuff.POOL)), red_in_a_basin_of(CRUDE)

    assert crude < water / 2
