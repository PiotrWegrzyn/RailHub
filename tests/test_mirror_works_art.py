import math

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions, Track
from railroads.sim.grids import Cell, HexGrid
from railroads.ui.building_spots import cell_spots, laid_out
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.layouts import LAYOUT_TURNS, laid_name
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Paint, Part, Scene, Stuff, drawn, lit
from railroads.ui.pixel.art.mirror_works import works
from railroads.ui.pixel.art.painter import drawn_at
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet

# Cells where a works taking half of its hex first tries the lower half and the upper one, or
# beside track the left and the right one.
CELLS = ((6, 5), (6, 6))
UP_AND_DOWN = (3, 9)


def with_works(cell: Cell, track: bool) -> Constructions:
    constructions = Constructions(flat_map())
    if track:
        constructions.build(Track(cell, UP_AND_DOWN))
    constructions.build(Building(cell, BuildingKind.BIG_MIRROR_MAKER))
    return constructions


@pytest.mark.parametrize("track", [False, True])
@pytest.mark.parametrize("cell", CELLS)
def test_the_big_mirror_works_keeps_to_its_half_of_the_hex_and_inside_the_fence(
    cell: Cell, track: bool
) -> None:
    constructions = with_works(cell, track)
    sides, layout = laid_out(constructions, cell)[-1]
    assert layout is not None
    [x], [y], *_ = cell_spots(constructions, cell)
    middle = constructions.tile_map.grid.center(*cell)
    turn = math.radians(45 + LAYOUT_TURNS[layout])
    along, across = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))
    edges = np.radians(np.arange(0, 360, 60))
    scene = Scene()

    works(scene)

    corners = np.array(scene.corners)
    on_ground = corners[corners[:, 2] < 0.5, :2] @ np.array([along, across])
    on_ground += (np.array([x, y]) - middle) * CELL_METRES
    out = on_ground @ np.array([np.cos(edges), np.sin(edges)])
    assert out.max() <= FOOT_REACH / 2 * CELL_METRES
    assert set(out.argmax(axis=1).tolist()) <= set(sides)


@pytest.mark.parametrize("track", [False, True])
@pytest.mark.parametrize("cell", CELLS)
def test_the_big_mirror_works_is_drawn_right_where_its_half_of_the_hex_has_it_stand(
    cell: Cell, track: bool
) -> None:
    sheet = SpriteSheet.load()
    constructions = with_works(cell, track)
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])
    [x], [y], _, _, [layout] = cell_spots(constructions, cell)

    scenery = Scenery.of(constructions.tile_map, constructions, projection, sheet)

    name = laid_name("big_mirror_maker", layout)
    [at] = np.flatnonzero(scenery.sprite == sheet.index(name))
    wanted = projection.to_pixels(x, y)
    assert math.dist((scenery.x[at], scenery.y[at]), wanted) < 1


def test_a_mirror_turned_away_from_the_sun_still_gives_back_the_sky() -> None:
    def brightness(stuff: Stuff) -> float:
        scene = Scene()
        corners = [(0.0, 2.0, 0.0), (0.0, -2.0, 0.0), (0.0, -2.0, 4.0), (0.0, 2.0, 4.0)]
        scene.face(corners, Paint((180, 200, 220), stuff), (1, 0, 0))
        with drawn_at(24):
            pixels = np.asarray(drawn(lit(scene, 30), Part.SHORT).image)
        return float(pixels[pixels[..., 3] == 255][:, :3].mean())

    mirror, wall = brightness(Stuff.MIRROR), brightness(Stuff.PLAIN)

    assert mirror > 1.2 * wall
