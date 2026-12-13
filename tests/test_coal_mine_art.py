import math
from types import ModuleType

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions, Track
from railroads.sim.grids import Cell, HexGrid
from railroads.ui.building_spots import cell_spots, laid_out
from railroads.ui.pixel.art.coal_mines import COAL_MINES, COLLIERIES, colliery
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.layouts import LAYOUT_TURNS, laid_name
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet

# Cells where a mine, which takes half of its hex, first tries the lower half and the upper one, or
# beside track the left and the right one.
CELLS = ((6, 5), (6, 6))
UP_AND_DOWN = (3, 9)


def with_mines(cell: Cell, track: bool, count: int = 1) -> Constructions:
    constructions = Constructions(flat_map())
    if track:
        constructions.build(Track(cell, UP_AND_DOWN))
    for _ in range(count):
        constructions.build(Building(cell, BuildingKind.MINE))
    return constructions


def mines_in(constructions: Constructions) -> tuple[Scenery, list[str]]:
    sheet = SpriteSheet.load()
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])
    scenery = Scenery.of(constructions.tile_map, constructions, projection, sheet)
    return scenery, [sheet.names[i] for i in scenery.sprite.tolist()]


@pytest.mark.parametrize("track", [False, True])
@pytest.mark.parametrize("cell", CELLS)
@pytest.mark.parametrize("pit", COLLIERIES)
def test_a_coal_mine_keeps_to_its_half_of_the_hex_and_inside_the_fence(
    pit: ModuleType, cell: Cell, track: bool
) -> None:
    constructions = with_mines(cell, track)
    sides, layout = laid_out(constructions, cell)[-1]
    assert layout is not None
    [x], [y], *_ = cell_spots(constructions, cell)
    middle = constructions.tile_map.grid.center(*cell)
    turn = math.radians(45 + LAYOUT_TURNS[layout])
    along, across = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))
    edges = np.radians(np.arange(0, 360, 60))

    scene = colliery(pit, layout == "standing")

    corners = np.array(scene.corners)
    on_ground = corners[corners[:, 2] < 0.5, :2] @ np.array([along, across])
    on_ground += (np.array([x, y]) - middle) * CELL_METRES
    out = on_ground @ np.array([np.cos(edges), np.sin(edges)])
    assert out.max() <= FOOT_REACH / 2 * CELL_METRES
    assert set(out.argmax(axis=1).tolist()) <= set(sides)


@pytest.mark.parametrize("track", [False, True])
def test_a_coal_mine_is_drawn_right_where_its_half_of_the_hex_has_it_stand(track: bool) -> None:
    cell = CELLS[0]
    constructions = with_mines(cell, track)
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])
    [x], [y], _, _, [layout] = cell_spots(constructions, cell)

    scenery, names = mines_in(constructions)

    [at] = [i for i, name in enumerate(names) if name.startswith("mine_")]
    assert names[at] in {laid_name(mine, layout) for mine in COAL_MINES}
    wanted = projection.to_pixels(x, y)
    assert math.dist((scenery.x[at], scenery.y[at]), wanted) < 1


def test_two_coal_mines_in_one_hex_are_two_different_collieries() -> None:
    constructions = with_mines(CELLS[0], track=False, count=2)

    _, names = mines_in(constructions)

    mines = [name for name in names if name.startswith("mine_")]
    assert len(mines) == 2
    assert len(set(mines)) == 2
