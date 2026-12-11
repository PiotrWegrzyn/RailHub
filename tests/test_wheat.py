import math
from dataclasses import replace

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import Cell, HexGrid
from railroads.sim.tilemap import TileMap
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.art.fences import FENCE_INSET, FENCE_SIDES, edge_ends, fence_name
from railroads.ui.pixel.ground_palette import CROP_ROWS, FIELD_KINDS
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.scenery import BUILDING_SPRITES, Scenery, fence_style
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.streams import BANK_WIDTH, stream_distance
from railroads.ui.pixel.wheat import FIELD_REACH
from railroads.ui.pixel.world import PixelWorld

# A minor river running through a cell from its east edge to its west one (TileMap.stream).
EAST_AND_WEST = 1 << 0 | 1 << 3
CELL = (5, 3)


@pytest.fixture(scope="module")
def sheet() -> SpriteSheet:
    return SpriteSheet.load()


def world_with(
    sheet: SpriteSheet, kind: BuildingKind, *cells: Cell, tile_map: TileMap | None = None
) -> PixelWorld:
    tile_map = flat_map(12, 12) if tile_map is None else tile_map
    constructions = Constructions(tile_map)
    for cell in cells:
        constructions.build(Building(cell, kind))
    return PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])


def wheat_in(world: PixelWorld, sheet: SpriteSheet, chunk: Cell = (0, 0)) -> tuple[Scenery, list]:
    """What stands in a chunk, and the places among it of fields of wheat and tufts of it."""
    scenery = world.scenery_in(*chunk)
    wheat = [i for i, name in enumerate(sheet.names) if name.startswith("wheat_")]
    return scenery, np.flatnonzero(np.isin(scenery.sprite, wheat)).tolist()


def test_a_farm_stands_before_one_field_of_wheat_in_the_middle_of_its_cell(
    sheet: SpriteSheet,
) -> None:
    world = world_with(sheet, BuildingKind.FARM, CELL)

    scenery, wheat = wheat_in(world, sheet)

    x, y = world.projection.to_pixels(*world.tile_map.grid.center(*CELL))
    assert [(scenery.x[i], scenery.y[i]) for i in wheat] == [(round(x), round(y))]
    assert not scenery.wild[wheat].any()


@pytest.mark.parametrize("look", SpriteSheet.load().variants("wheat_field"))
def test_a_field_of_wheat_lies_inside_the_fence_round_it(sheet: SpriteSheet, look: int) -> None:
    solid = sheet.pixels[look][..., 3] > 0.5

    across = np.flatnonzero(solid.any(axis=0)) - sheet.anchors[look][0]

    fence = (0.5 - FENCE_INSET) * PIXEL_CELL_WIDTH
    assert -fence <= across.min() < across.max() + 1 <= math.ceil(fence)


def test_farms_show_different_looks_of_a_field_each_always_the_same(sheet: SpriteSheet) -> None:
    cells = [(row, col) for row in range(1, 9) for col in range(1, 9)]

    first, again = (
        (scenery.sprite[wheat].tolist(), scenery.x[wheat].tolist(), scenery.y[wheat].tolist())
        for scenery, wheat in (
            wheat_in(world_with(sheet, BuildingKind.FARM, *cells), sheet) for _ in range(2)
        )
    )

    assert len(set(first[0])) > 3
    assert first == again


def test_the_wheat_of_a_farm_stands_on_both_banks_of_a_river_through_it_and_none_in_it(
    sheet: SpriteSheet,
) -> None:
    stream = np.zeros((12, 12), dtype=np.uint8)
    stream[CELL[0], :] = EAST_AND_WEST
    tile_map = replace(flat_map(12, 12), stream=stream)
    world = world_with(sheet, BuildingKind.FARM, CELL, tile_map=tile_map)

    scenery, wheat = wheat_in(world, sheet)

    x, y = world.projection.to_plane(scenery.x[wheat], scenery.y[wheat])
    rows, cols = (np.full(len(wheat), at) for at in CELL)
    gap = stream_distance(stream, tile_map.grid, x, y, rows, cols)
    middle = tile_map.grid.center(*CELL)[1]
    assert set(scenery.sprite[wheat].tolist()) <= set(sheet.variants("wheat_tuft"))
    assert gap.min() > BANK_WIDTH
    assert (y < middle - BANK_WIDTH).sum() > 10
    assert (y > middle + BANK_WIDTH).sum() > 10


def test_chunks_beside_each_other_stand_the_same_wheat_where_they_meet(sheet: SpriteSheet) -> None:
    world = world_with(sheet, BuildingKind.FARM, (5, 7))

    def by_the_edge(chunk: int) -> set[tuple[float, float, int]]:
        scenery, wheat = wheat_in(world, sheet, (chunk, 0))
        mine = [i for i in wheat if abs(scenery.x[i] - CHUNK) < FIELD_REACH]
        places = (scenery.x[mine], scenery.y[mine], scenery.sprite[mine])
        return set(zip(*(values.tolist() for values in places), strict=True))

    left, right = by_the_edge(0), by_the_edge(1)

    assert left
    assert left == right


def test_track_along_the_edge_of_a_farm_is_drawn_over_its_wheat(sheet: SpriteSheet) -> None:
    world = world_with(sheet, BuildingKind.FARM, CELL)

    scenery, wheat = wheat_in(world, sheet)

    assert wheat
    assert scenery.under_track[wheat].all()


@pytest.mark.parametrize("crop", CROP_ROWS)
def test_crops_in_rows_keep_inside_the_fence_round_them(
    sheet: SpriteSheet, crop: BuildingKind
) -> None:
    world = world_with(sheet, crop, CELL)
    cx, cy = world.tile_map.grid.center(*CELL)
    left, top = (int(v) - 32 for v in world.projection.to_pixels(cx, cy))
    canvas = np.zeros((64 * 4, 64 * 4, 4))

    world.ground.fields(canvas, left, top, 4, shown=np.ones(canvas.shape[:2], dtype=bool))

    rows, cols = np.nonzero(canvas[..., 3] > 0)
    x, y = world.projection.to_plane(left + (cols + 0.5) / 4, top + (rows + 0.5) / 4)
    ways = [(math.cos(turn), math.sin(turn)) for turn in (0, math.pi / 3, 2 * math.pi / 3)]
    out = np.max([np.abs((x - cx) * dx + (y - cy) * dy) for dx, dy in ways], axis=0)
    assert len(rows)
    assert out.max() < 0.5 - FENCE_INSET + 1e-6


@pytest.mark.parametrize("kind", FIELD_KINDS)
def test_a_farmstead_stands_in_front_of_the_fence_at_the_back_of_its_field(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    world = world_with(sheet, kind, CELL)

    order = [sheet.names[i] for i in world.scenery.sprite.tolist()]

    back = [side for side in FENCE_SIDES if max(y for _, y in edge_ends(side)[:2]) < 0]
    fences = [order.index(fence_name(fence_style(kind), side)) for side in back]
    assert len(back) == 2
    assert max(fences) < order.index(BUILDING_SPRITES[kind])
