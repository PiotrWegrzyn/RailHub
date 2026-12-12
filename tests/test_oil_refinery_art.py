import math
from collections.abc import Callable, Sequence

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import HexGrid
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art import oil_crackers, oil_stills, oil_towers
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Scene
from railroads.ui.pixel.art.oil_parts import Worn, hex_room, worn_ground
from railroads.ui.pixel.art.oil_refinery import EDGE
from railroads.ui.pixel.art.painter import drawn_at
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet

CELL = (6, 6)
EDGES = [(math.cos(turn), math.sin(turn)) for turn in np.radians(np.arange(30, 390, 60))]


@pytest.mark.parametrize("build", [oil_stills.stills, oil_towers.towers, oil_crackers.crackers])
def test_a_refinery_keeps_inside_the_railing_of_its_hex(build: Callable[[Scene], None]) -> None:
    scene = Scene()

    build(scene)

    corners = np.array(scene.corners)
    on_ground = corners[corners[:, 2] < 0.5, :2]
    assert (on_ground @ np.array(EDGES).T).max() <= EDGE


@pytest.mark.parametrize("ground", [oil_stills.GROUND, oil_towers.GROUND, oil_crackers.GROUND])
def test_the_ground_worn_round_a_refinery_ends_inside_its_railing(ground: Sequence[Worn]) -> None:
    with drawn_at(4):
        sprite = worn_ground(ground, hex_room(EDGE))

    rows, cols = np.nonzero(np.asarray(sprite.image)[..., 3])
    k = 4 * PIXEL_CELL_WIDTH / CELL_METRES
    x = (cols + 0.5 - sprite.anchor[0]) / k
    y = (rows + 0.5 - sprite.anchor[1]) / k / TILT
    turn = math.radians(45)
    u, v = x * math.cos(turn) + y * math.sin(turn), y * math.cos(turn) - x * math.sin(turn)
    assert len(rows) > 0
    assert (np.stack([u, v], axis=1) @ np.array(EDGES).T).max() <= EDGE


@pytest.mark.parametrize(
    "kind", [BuildingKind.REFINERY, BuildingKind.BIG_REFINERY, BuildingKind.MEGA_REFINERY]
)
def test_a_refinery_is_drawn_right_on_the_middle_of_its_hex(kind: BuildingKind) -> None:
    sheet = SpriteSheet.load()
    constructions = Constructions(flat_map())
    constructions.build(Building(CELL, kind))
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])

    scenery = Scenery.of(constructions.tile_map, constructions, projection, sheet)

    [at] = np.flatnonzero(scenery.sprite == sheet.index(kind.name.lower()))
    middle = projection.to_pixels(*constructions.tile_map.grid.center(*CELL))
    assert math.dist((scenery.x[at], scenery.y[at]), middle) < 1
