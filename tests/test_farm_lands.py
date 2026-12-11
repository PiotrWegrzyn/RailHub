import math
from dataclasses import replace

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import HexGrid
from railroads.sim.tilemap import TileMap
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.farm_lands import LANDS
from railroads.ui.pixel.art.fences import FENCE_INSET
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.scenery import BUILDING_SPRITES, Scenery
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.streams import HALF_WIDTH, stream_distance
from railroads.ui.pixel.world import PixelWorld

# A minor river running through a cell from its east edge to its west one (TileMap.stream).
EAST_AND_WEST = 1 << 0 | 1 << 3
CELL = (5, 3)


@pytest.fixture(scope="module")
def sheet() -> SpriteSheet:
    return SpriteSheet.load()


def scenery_of(
    sheet: SpriteSheet, kind: BuildingKind, tile_map: TileMap | None = None
) -> tuple[PixelWorld, Scenery]:
    tile_map = flat_map(12, 12) if tile_map is None else tile_map
    constructions = Constructions(tile_map)
    constructions.build(Building(CELL, kind))
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])
    return world, world.scenery_in(0, 0)


@pytest.mark.parametrize("kind", LANDS)
def test_a_farm_of_animals_stands_on_ground_of_its_own_round_the_middle_of_its_cell(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    world, scenery = scenery_of(sheet, kind)

    names = [sheet.names[i] for i in scenery.sprite.tolist()]

    ground, farm = names.index(LANDS[kind].name), names.index(BUILDING_SPRITES[kind])
    x, y = world.projection.to_pixels(*world.tile_map.grid.center(*CELL))
    assert ground < farm
    assert (scenery.x[ground], scenery.y[ground]) == (round(x), round(y))
    assert scenery.under_track[ground]


@pytest.mark.parametrize("kind", LANDS)
def test_the_ground_of_a_farm_fills_the_fence_round_it_and_no_more(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    look = sheet.index(LANDS[kind].name)
    fence = (0.5 - FENCE_INSET) * PIXEL_CELL_WIDTH

    solid = sheet.pixels[look][..., 3] > 0.5

    across = np.flatnonzero(solid.any(axis=0)) - sheet.anchors[look][0]
    assert -math.ceil(fence) <= across.min() < across.max() + 1 <= math.ceil(fence)
    assert across.max() - across.min() > 1.8 * fence


@pytest.mark.parametrize("kind", LANDS)
def test_the_ground_of_a_farm_lies_on_both_banks_of_a_river_and_over_it_only_under_its_buildings(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    stream = np.zeros((12, 12), dtype=np.uint8)
    stream[CELL[0], :] = EAST_AND_WEST
    tile_map = replace(flat_map(12, 12), stream=stream)
    world, scenery = scenery_of(sheet, kind, tile_map)

    clumps = np.isin(scenery.sprite, sheet.variants(LANDS[kind].clumps))

    x, y = world.projection.to_plane(scenery.x[clumps], scenery.y[clumps])
    rows, cols = (np.full(len(x), at) for at in CELL)
    gap = stream_distance(stream, tile_map.grid, x, y, rows, cols)
    px, py = world.projection.to_pixels(*tile_map.grid.center(*CELL))
    over = (scenery.x[clumps] - round(px), (scenery.y[clumps] - round(py)) / TILT)
    built = np.any(
        [np.hypot(over[0] - bx, over[1] - by) < reach for bx, by, reach in LANDS[kind].built],
        axis=0,
    )
    middle = tile_map.grid.center(*CELL)[1]
    assert LANDS[kind].name not in {sheet.names[i] for i in scenery.sprite.tolist()}
    assert gap[~built].min() > HALF_WIDTH
    assert (y < middle - HALF_WIDTH).sum() > 5
    assert (y > middle + HALF_WIDTH).sum() > 5


def test_the_ground_of_a_farm_lies_the_same_in_chunks_beside_each_other(
    sheet: SpriteSheet,
) -> None:
    tile_map = flat_map(12, 12)
    constructions = Constructions(tile_map)
    constructions.build(Building((5, 7), BuildingKind.CATTLE_RANCH))
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])
    look = sheet.index(LANDS[BuildingKind.CATTLE_RANCH].name)

    def lying(chunk: int) -> list[tuple[float, float]]:
        scenery = world.scenery_in(chunk, 0)
        mine = scenery.sprite == look
        return list(zip(scenery.x[mine].tolist(), scenery.y[mine].tolist(), strict=True))

    left, right = lying(0), lying(1)

    assert abs(left[0][0] - CHUNK) < PIXEL_CELL_WIDTH / 2
    assert left == right
