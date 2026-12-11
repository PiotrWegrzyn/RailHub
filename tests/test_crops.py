import math
from dataclasses import replace

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map, layer
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import Cell, HexGrid
from railroads.sim.tilemap import Temperature, TileMap
from railroads.ui.building_spots import FARMSTEAD_HEADLAND, FARMSTEAD_OUT
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.crops import CROPS, MILD_CROPS, crop_of
from railroads.ui.pixel.art.fences import FENCE_INSET, FENCE_SIDES, edge_ends, fence_name
from railroads.ui.pixel.art.stands import LOW, Crop
from railroads.ui.pixel.crops import FIELD_REACH
from railroads.ui.pixel.farmsteads import is_mild
from railroads.ui.pixel.ground_palette import CROP_KINDS, FIELD_KINDS
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.scenery import UNFENCED, Scenery, building_sprite, fence_style
from railroads.ui.pixel.sheet import FINE, SpriteSheet
from railroads.ui.pixel.streams import BANK_WIDTH, stream_distance
from railroads.ui.pixel.world import PixelWorld

# A minor river running through a cell from its east edge to its west one (TileMap.stream).
EAST_AND_WEST = 1 << 0 | 1 << 3
CELL = (5, 3)
EVERY_CROP = (*CROPS.values(), *MILD_CROPS.values())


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


def crop_in(
    world: PixelWorld, sheet: SpriteSheet, crop: Crop, chunk: Cell = (0, 0)
) -> tuple[Scenery, list]:
    """What stands in a chunk, and the places among it of fields of a crop and tufts of it."""
    scenery = world.scenery_in(*chunk)
    sown = sheet.variants(crop.fields) + sheet.variants(crop.tufts)
    return scenery, np.flatnonzero(np.isin(scenery.sprite, sown)).tolist()


def crop_grown_by(world: PixelWorld, kind: BuildingKind) -> Crop:
    return crop_of(kind, is_mild(world.tile_map, CELL))


@pytest.mark.parametrize("kind", CROPS)
def test_a_farm_stands_before_one_field_of_its_crop_in_the_middle_of_its_cell(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    world = world_with(sheet, kind, CELL)

    scenery, crop = crop_in(world, sheet, crop_grown_by(world, kind))

    x, y = world.projection.to_pixels(*world.tile_map.grid.center(*CELL))
    assert [(scenery.x[i], scenery.y[i]) for i in crop] == [(round(x), round(y))]
    assert not scenery.wild[crop].any()


@pytest.mark.parametrize("crop", EVERY_CROP, ids=lambda crop: crop.name)
def test_every_look_of_a_field_lies_inside_the_fence_round_it(
    sheet: SpriteSheet, crop: Crop
) -> None:
    fence = (0.5 - FENCE_INSET) * PIXEL_CELL_WIDTH

    for look in sheet.variants(crop.fields):
        solid = sheet.pixels[look][..., 3] > 0.5
        across = np.flatnonzero(solid.any(axis=0)) - sheet.anchors[look][0]
        assert -math.ceil(fence) <= across.min() < across.max() + 1 <= math.ceil(fence)


@pytest.mark.parametrize("crop", EVERY_CROP, ids=lambda crop: crop.name)
def test_no_crop_stands_tall_enough_to_hide_the_farmstead_behind_it(crop: Crop) -> None:
    fine = SpriteSheet.load_fine()
    headland = (FARMSTEAD_OUT - FARMSTEAD_HEADLAND) * PIXEL_CELL_WIDTH * TILT

    tops = []
    for look in fine.variants(crop.fields):
        solid = fine.pixels[look][..., 3] > 0.5
        tops.append((fine.anchors[look][1] - np.flatnonzero(solid.any(axis=1))[0]) / FINE)

    assert max(tops) <= headland + LOW


def test_farms_show_different_looks_of_a_field_each_always_the_same(sheet: SpriteSheet) -> None:
    cells = [(row, col) for row in range(1, 9) for col in range(1, 9)]
    wheat = CROPS[BuildingKind.FARM]

    first, again = (
        (scenery.sprite[fields].tolist(), scenery.x[fields].tolist(), scenery.y[fields].tolist())
        for scenery, fields in (
            crop_in(world_with(sheet, BuildingKind.FARM, *cells), sheet, wheat) for _ in range(2)
        )
    )

    assert len(set(first[0])) > 3
    assert first == again


@pytest.mark.parametrize("kind", CROPS)
def test_the_crop_of_a_farm_stands_on_both_banks_of_a_river_through_it_and_none_in_it(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    stream = np.zeros((12, 12), dtype=np.uint8)
    stream[CELL[0], :] = EAST_AND_WEST
    tile_map = replace(flat_map(12, 12), stream=stream)
    world = world_with(sheet, kind, CELL, tile_map=tile_map)
    grown = crop_grown_by(world, kind)

    scenery, crop = crop_in(world, sheet, grown)

    x, y = world.projection.to_plane(scenery.x[crop], scenery.y[crop])
    rows, cols = (np.full(len(crop), at) for at in CELL)
    gap = stream_distance(stream, tile_map.grid, x, y, rows, cols)
    middle = tile_map.grid.center(*CELL)[1]
    assert set(scenery.sprite[crop].tolist()) <= set(sheet.variants(grown.tufts))
    assert gap.min() > BANK_WIDTH
    assert (y < middle - BANK_WIDTH).sum() > 5
    assert (y > middle + BANK_WIDTH).sum() > 5


def test_chunks_beside_each_other_stand_the_same_wheat_where_they_meet(sheet: SpriteSheet) -> None:
    world = world_with(sheet, BuildingKind.FARM, (5, 7))

    def by_the_edge(chunk: int) -> set[tuple[float, float, int]]:
        scenery, wheat = crop_in(world, sheet, CROPS[BuildingKind.FARM], (chunk, 0))
        mine = [i for i in wheat if abs(scenery.x[i] - CHUNK) < FIELD_REACH]
        places = (scenery.x[mine], scenery.y[mine], scenery.sprite[mine])
        return set(zip(*(values.tolist() for values in places), strict=True))

    left, right = by_the_edge(0), by_the_edge(1)

    assert left
    assert left == right


def test_track_along_the_edge_of_a_farm_is_drawn_over_its_crop(sheet: SpriteSheet) -> None:
    world = world_with(sheet, BuildingKind.FARM, CELL)

    scenery, wheat = crop_in(world, sheet, CROPS[BuildingKind.FARM])

    assert wheat
    assert scenery.under_track[wheat].all()


@pytest.mark.parametrize(
    ("temperature", "farmstead", "field"),
    [
        (Temperature.HOT, "sugar", "cane_field"),
        (Temperature.NORMAL, "sugar_beet", "beet_field"),
    ],
    ids=["hot", "mild"],
)
def test_sugar_comes_from_cane_in_hot_lands_and_from_beet_in_mild_ones(
    sheet: SpriteSheet, temperature: Temperature, farmstead: str, field: str
) -> None:
    tile_map = flat_map(12, 12, temperature=layer(12, 12, temperature))
    world = world_with(sheet, BuildingKind.SUGAR, CELL, tile_map=tile_map)

    standing = [sheet.names[i] for i in world.scenery_in(0, 0).sprite.tolist()]

    assert farmstead in standing
    assert [name.rsplit("_", 1)[0] for name in standing if "_field_" in name] == [field]


@pytest.mark.parametrize("kind", [kind for kind in FIELD_KINDS if kind not in UNFENCED])
def test_a_farmstead_stands_in_front_of_the_fence_at_the_back_of_its_field(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    world = world_with(sheet, kind, CELL)

    order = [sheet.names[i] for i in world.scenery.sprite.tolist()]

    back = [side for side in FENCE_SIDES if max(y for _, y in edge_ends(side)[:2]) < 0]
    fences = [order.index(fence_name(fence_style(kind), side)) for side in back]
    assert len(back) == 2
    assert max(fences) < order.index(building_sprite(kind, is_mild(world.tile_map, CELL)))


@pytest.mark.parametrize("kind", CROP_KINDS)
def test_a_farm_of_a_crop_stands_in_no_fence_with_two_bushes_by_its_farmstead(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    world = world_with(sheet, kind, CELL)

    names = [sheet.names[i] for i in world.scenery.sprite.tolist()]

    assert not [name for name in names if name.startswith("fence_")]
    assert len([name for name in names if name.startswith(("hawthorn", "hazel"))]) == 2
