import math

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions, Track
from railroads.sim.grids import Cell, HexGrid
from railroads.ui.building_spots import SLOT_RADIUS, cell_spots, laid_out
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.art.breweries import (
    BAYS,
    TERRACE,
    five_kettles,
    mega_brewery,
    one_kettle,
    three_on_half,
)
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.layouts import HEX_TURN, LAYOUT_TURNS, laid_name
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Scene
from railroads.ui.pixel.art.oil_parts import on_picture
from railroads.ui.pixel.art.oil_refinery import EDGE
from railroads.ui.pixel.art.painter import drawn_at, turned_on_ground
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet

# Cells where a works taking half of its hex first tries the lower half and the upper one, or beside
# track the left and the right one.
CELLS = ((6, 5), (6, 6))
UP_AND_DOWN = (3, 9)


def with_brewery(cell: Cell, kind: BuildingKind, track: bool = False) -> Constructions:
    constructions = Constructions(flat_map())
    if track:
        constructions.build(Track(cell, UP_AND_DOWN))
    constructions.build(Building(cell, kind))
    return constructions


def on_ground(scene: Scene) -> np.ndarray:
    corners = np.array(scene.corners)
    return corners[corners[:, 2] < 0.5, :2]


def test_a_small_brewery_keeps_to_its_sixth_of_the_hex() -> None:
    scene = Scene()

    one_kettle(scene)

    reach = np.hypot(*on_ground(scene).T).max()
    assert reach <= SLOT_RADIUS * CELL_METRES * math.sin(math.pi / 6)


@pytest.mark.parametrize("track", [False, True])
@pytest.mark.parametrize("cell", CELLS)
def test_a_big_brewery_keeps_to_its_half_of_the_hex_and_inside_the_fence(
    cell: Cell, track: bool
) -> None:
    constructions = with_brewery(cell, BuildingKind.BIG_BREWERY, track)
    sides, layout = laid_out(constructions, cell)[-1]
    assert layout is not None
    [x], [y], *_ = cell_spots(constructions, cell)
    middle = constructions.tile_map.grid.center(*cell)
    turn = math.radians(45 + LAYOUT_TURNS[layout])
    along, across = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))
    edges = np.radians(np.arange(0, 360, 60))

    scene, _ = three_on_half(layout == "standing")

    spots = on_ground(scene) @ np.array([along, across])
    spots += (np.array([x, y]) - middle) * CELL_METRES
    out = spots @ np.array([np.cos(edges), np.sin(edges)])
    assert out.max() <= FOOT_REACH / 2 * CELL_METRES
    assert set(out.argmax(axis=1).tolist()) <= set(sides)


def test_a_mega_brewery_keeps_inside_the_railing_of_its_hex() -> None:
    scene = Scene()
    edges = np.radians(np.arange(30, 390, 60))

    five_kettles(scene)

    out = on_ground(scene) @ np.array([np.cos(edges), np.sin(edges)])
    assert out.max() <= EDGE


def test_every_kettle_of_the_mega_brewery_shows_through_its_window() -> None:
    scale = 12
    k = scale * PIXEL_CELL_WIDTH / CELL_METRES
    with turned_on_ground(HEX_TURN):
        spots = [
            on_picture((bay.kettle.u, bay.kettle.v, TERRACE + 0.3 + 0.6 * bay.kettle.radius))
            for bay in BAYS
        ]

        with drawn_at(scale):
            sprite = mega_brewery()

    pixels = np.asarray(sprite.image)[..., :3].astype(float)
    for across, down in spots:
        col, row = round(sprite.anchor[0] + across * k), round(sprite.anchor[1] + down * k)
        patch = pixels[row - 6 : row + 7, col - 6 : col + 7].reshape(-1, 3)
        red, green, blue = np.median(patch, axis=0)
        assert red > 1.5 * green > 1.5 * blue


@pytest.mark.parametrize("track", [False, True])
def test_a_big_brewery_is_drawn_right_where_its_half_of_the_hex_has_it_stand(track: bool) -> None:
    cell = CELLS[0]
    constructions = with_brewery(cell, BuildingKind.BIG_BREWERY, track)
    sheet = SpriteSheet.load()
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])
    [x], [y], _, _, [layout] = cell_spots(constructions, cell)

    scenery = Scenery.of(constructions.tile_map, constructions, projection, sheet)

    [at] = np.flatnonzero(scenery.sprite == sheet.index(laid_name("big_brewery", layout)))
    wanted = projection.to_pixels(x, y)
    assert math.dist((scenery.x[at], scenery.y[at]), wanted) < 1


def test_a_mega_brewery_is_drawn_right_on_the_middle_of_its_hex() -> None:
    cell = CELLS[0]
    constructions = with_brewery(cell, BuildingKind.MEGA_BREWERY)
    sheet = SpriteSheet.load()
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])

    scenery = Scenery.of(constructions.tile_map, constructions, projection, sheet)

    [at] = np.flatnonzero(scenery.sprite == sheet.index("mega_brewery"))
    middle = projection.to_pixels(*constructions.tile_map.grid.center(*cell))
    assert math.dist((scenery.x[at], scenery.y[at]), middle) < 1
