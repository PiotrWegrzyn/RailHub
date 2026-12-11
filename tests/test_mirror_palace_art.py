import math

import numpy as np
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import HexGrid
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.layouts import HEX_TURN
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Paint, Part, Scene, Stuff, drawn, lit
from railroads.ui.pixel.art.mirror_palace import palace
from railroads.ui.pixel.art.painter import drawn_at
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet

CELL = (6, 6)


def test_the_mega_mirror_works_keeps_inside_the_railing_of_its_hex() -> None:
    scene = Scene()
    turn = math.radians(45 + HEX_TURN)
    along, across = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))
    edges = np.radians(np.arange(0, 360, 60))

    palace(scene)

    corners = np.array(scene.corners)
    on_ground = corners[corners[:, 2] < 0.5, :2] @ np.array([along, across])
    out = on_ground @ np.array([np.cos(edges), np.sin(edges)])
    assert out.max() <= FOOT_REACH / 2 * CELL_METRES


def test_the_mega_mirror_works_is_drawn_right_on_the_middle_of_its_hex() -> None:
    sheet = SpriteSheet.load()
    constructions = Constructions(flat_map())
    constructions.build(Building(CELL, BuildingKind.MEGA_MIRROR_MAKER))
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])

    scenery = Scenery.of(constructions.tile_map, constructions, projection, sheet)

    [at] = np.flatnonzero(scenery.sprite == sheet.index("mega_mirror_maker"))
    middle = projection.to_pixels(*constructions.tile_map.grid.center(*CELL))
    assert math.dist((scenery.x[at], scenery.y[at]), middle) < 1


def test_still_water_gives_back_a_wall_standing_beyond_it() -> None:
    def middle_of_the_water(wall: bool) -> np.ndarray:
        scene = Scene()
        water = [(-3.0, 0.0, 0.2), (3.0, 0.0, 0.2), (3.0, 3.0, 0.2), (-3.0, 3.0, 0.2)]
        scene.face(water, Paint((116, 172, 214), Stuff.POOL), (0, 0, 1))
        if wall:
            red = [(-3.0, -0.5, 0.0), (3.0, -0.5, 0.0), (3.0, -0.5, 8.0), (-3.0, -0.5, 8.0)]
            scene.face(red, Paint((200, 40, 40)), (0, 1, 0))
        with drawn_at(24):
            sprite = drawn(lit(scene, 30), Part.WHOLE)
        k = 24 * PIXEL_CELL_WIDTH / CELL_METRES
        x, y = -1.5 * math.sin(math.radians(30)), 1.5 * math.cos(math.radians(30))
        across = sprite.anchor[0] + round(x * k)
        down = sprite.anchor[1] + round((y * TILT - 0.2 * math.sqrt(1 - TILT**2)) * k)
        return np.asarray(sprite.image)[down, across, :3].astype(float)

    open_sky, given_back = middle_of_the_water(False), middle_of_the_water(True)

    assert given_back[0] - given_back[2] > open_sky[0] - open_sky[2] + 80
