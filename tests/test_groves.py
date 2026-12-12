import math
from dataclasses import replace

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import CELL_SPACE, Building, BuildingKind, Constructions
from railroads.sim.grids import HexGrid
from railroads.sim.tilemap import Temperature, Terrain, TileMap, Vegetation
from railroads.ui.building_spots import FARMSTEAD_HEADLAND, FARMSTEAD_OUT
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.fences import FENCE_INSET
from railroads.ui.pixel.ground_palette import FARMSTEAD_WIDE, GROVES
from railroads.ui.pixel.groves import GROVE_REACH, grove_looks, groves_in, plant_spots
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.scenery import BUILDING_SPRITES, farmstead_feet
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.stand_shader import standing
from railroads.ui.pixel.world import PixelWorld

# A minor river running through a cell from its east edge to its west one (TileMap.stream).
EAST_AND_WEST = 1 << 0 | 1 << 3


@pytest.fixture(scope="module")
def sheet() -> SpriteSheet:
    return SpriteSheet.load()


def across_flats(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """How far points lie from the middle of a hex towards the nearest of its edges."""
    ways = [(math.cos(turn), math.sin(turn)) for turn in (0, math.pi / 3, 2 * math.pi / 3)]
    return np.max([np.abs(x * dx + y * dy) for dx, dy in ways], axis=0)


def world_with(
    sheet: SpriteSheet, kind: BuildingKind, cell: tuple[int, int], tile_map: TileMap | None = None
) -> PixelWorld:
    tile_map = flat_map(12, 12) if tile_map is None else tile_map
    constructions = Constructions(tile_map)
    constructions.build(Building(cell, kind))
    return PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])


@pytest.mark.parametrize("kind", GROVES)
def test_the_plants_of_a_grove_stand_evenly_inside_its_fence(kind: BuildingKind) -> None:
    x, y = plant_spots(kind, 0)

    apart = np.hypot(x[:, None] - x[None, :], y[:, None] - y[None, :])
    nearest = np.where(np.eye(len(x), dtype=bool), np.inf, apart).min(axis=1)
    assert nearest == pytest.approx(GROVES[kind].gap / PIXEL_CELL_WIDTH)
    assert across_flats(x, y).max() < 0.5 - FENCE_INSET


@pytest.mark.parametrize("kind", GROVES)
def test_no_plant_stands_where_it_would_hide_the_farmstead_behind_it(kind: BuildingKind) -> None:
    x, y = plant_spots(kind, 0)

    before_it = np.abs(x) < FARMSTEAD_WIDE
    tops = y[before_it] * TILT - GROVES[kind].tall / PIXEL_CELL_WIDTH
    assert (tops >= -(FARMSTEAD_OUT - FARMSTEAD_HEADLAND) * TILT - 1e-9).all()


def test_a_grove_leaves_a_minor_river_through_it_clear(sheet: SpriteSheet) -> None:
    stream = np.zeros((12, 12), dtype=np.uint8)
    stream[5, 3:9] = EAST_AND_WEST
    dry = world_with(sheet, BuildingKind.ORCHARD, (5, 5))
    crossed = replace(flat_map(12, 12), stream=stream)
    wet = world_with(sheet, BuildingKind.ORCHARD, (5, 5), crossed)
    looks, feet = grove_looks(sheet), farmstead_feet(sheet)

    on_dry, by_river = (groves_in(w.ground, looks, feet, 0, 0, CHUNK, CHUNK) for w in (dry, wet))

    assert 0 < len(by_river.x) < len(on_dry.x)


def test_a_groves_plants_stand_before_its_farmstead_and_among_its_fence(sheet: SpriteSheet) -> None:
    world = world_with(sheet, BuildingKind.ORCHARD, (5, 3))

    scenery = world.scenery_in(0, 0)

    plants = np.flatnonzero(np.isin(scenery.sprite, sheet.variants("apple_tree")))
    farmstead = np.flatnonzero(
        scenery.sprite == sheet.index(BUILDING_SPRITES[BuildingKind.ORCHARD])
    )
    assert len(plants) == len(plant_spots(BuildingKind.ORCHARD, 0)[0])
    assert plants.min() > farmstead.max()
    assert not scenery.wild[plants].any()
    assert (np.diff(scenery.y[plants]) >= 0).all()


def test_chunks_beside_each_other_stand_the_same_plants_of_a_grove_where_they_meet(
    sheet: SpriteSheet,
) -> None:
    world = world_with(sheet, BuildingKind.VINEYARD, (5, 7))
    vines = sheet.variants("vine_row")

    def by_the_edge(chunk: int) -> set[tuple[float, float, int]]:
        scenery = world.scenery_in(chunk, 0)
        mine = np.isin(scenery.sprite, vines) & (np.abs(scenery.x - CHUNK) < GROVE_REACH)
        places = (scenery.x[mine], scenery.y[mine], scenery.sprite[mine])
        return set(zip(*(values.tolist() for values in places), strict=True))

    left, right = by_the_edge(0), by_the_edge(1)

    assert left
    assert left == right


def test_a_groves_ground_lies_inside_its_fence(sheet: SpriteSheet) -> None:
    cell = (5, 3)
    world = world_with(sheet, BuildingKind.ORCHARD, cell)
    cx, cy = world.tile_map.grid.center(*cell)
    left, top = (int(v) - 32 for v in world.projection.to_pixels(cx, cy))
    canvas = np.zeros((64 * 4, 64 * 4, 4))

    world.ground.grove_floors(canvas, left, top, 4, shown=np.ones(canvas.shape[:2], dtype=bool))

    rows, cols = np.indices(canvas.shape[:2])
    x, y = world.projection.to_plane(left + (cols + 0.5) / 4, top + (rows + 0.5) / 4)
    out = across_flats(x - cx, y - cy)
    laid = canvas[..., 3] > 0
    assert laid.any()
    assert out[laid].max() < 0.5 - FENCE_INSET


def test_a_plant_standing_between_art_pixels_is_laid_on_the_finer_pixel_it_stands_on(
    sheet: SpriteSheet,
) -> None:
    world = world_with(sheet, BuildingKind.ORCHARD, (5, 3))
    scenery = world.scenery_in(0, 0)
    ones = np.ones((len(sheet.names), 2), dtype=np.int64)
    scale = 24

    laid = standing(scenery, ones, np.zeros_like(ones), (0, 0), scale, 1)

    plants = np.isin(laid.sprite, sheet.variants("apple_tree"))
    off = laid.corner[plants] / scale
    assert (off != np.rint(off)).any()
    assert set(map(tuple, laid.corner[plants].tolist())) == {
        (round(x * scale), round((y - lift) * scale))
        for x, y, lift, sprite in zip(
            scenery.x.tolist(),
            scenery.y.tolist(),
            scenery.lift.tolist(),
            scenery.sprite.tolist(),
            strict=True,
        )
        if sprite in sheet.variants("apple_tree")
    }


def desert(lake: bool = False) -> TileMap:
    """A map half grass and half desert, with a lake in its desert if asked for."""
    vegetation = np.full((24, 12), Vegetation.BARREN, dtype=np.uint8)
    vegetation[:, :4] = Vegetation.GRASS
    terrain = np.full(vegetation.shape, Terrain.LAND, dtype=np.uint8)
    if lake:
        terrain[6:9, 7:9] = Terrain.LAKE
    temperature = np.full(vegetation.shape, Temperature.HOT, dtype=np.uint8)
    return flat_map(24, 12, terrain=terrain, vegetation=vegetation, temperature=temperature)


def stood(world: PixelWorld, sheet: SpriteSheet, *names: str) -> tuple[np.ndarray, np.ndarray]:
    """The cells in which things named so stand in a world's first chunk."""
    scenery = world.scenery_in(0, 0)
    mine = np.isin(scenery.sprite, [i for name in names for i in sheet.variants(name)])
    x, y = world.projection.to_plane(scenery.x[mine] + 0.5, scenery.y[mine] + 0.5)
    rows, cols = world.tile_map.grid.cell_at(x, y)
    return np.asarray(rows), np.asarray(cols)


def test_bushes_dry_grass_and_boulders_stand_about_the_desert_but_not_the_grass(
    sheet: SpriteSheet,
) -> None:
    tile_map = desert()
    world = PixelWorld(tile_map, Constructions(tile_map), sheet, *PLAIN_LOOKS[HexGrid])

    rows, cols = stood(world, sheet, "saltbush", "thorn_bush", "tussocks", "boulders")

    assert len(rows) > 5
    assert (tile_map.vegetation[rows, cols] == Vegetation.BARREN).all()


def test_palms_stand_in_the_desert_only_by_the_water(sheet: SpriteSheet) -> None:
    by_lake, dry = desert(lake=True), desert()
    looks = PLAIN_LOOKS[HexGrid]
    with_lake = PixelWorld(by_lake, Constructions(by_lake), sheet, *looks)
    without = PixelWorld(dry, Constructions(dry), sheet, *looks)

    rows, cols = stood(with_lake, sheet, "date_palm")

    lake_rows, lake_cols = np.nonzero(by_lake.terrain == Terrain.LAKE)
    apart = np.hypot(rows[:, None] - lake_rows, cols[:, None] - lake_cols).min(axis=1)
    assert len(rows)
    assert (by_lake.terrain[rows, cols] == Terrain.LAND).all()
    assert apart.max() <= 3
    assert not len(stood(without, sheet, "date_palm")[0])


def test_nothing_of_the_desert_stands_where_something_is_built(sheet: SpriteSheet) -> None:
    tile_map = desert()
    constructions = Constructions(tile_map)
    names = ("saltbush", "thorn_bush", "tussocks", "boulders")
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])
    rows, cols = stood(world, sheet, *names)
    cells = sorted(set(zip(rows.tolist(), cols.tolist(), strict=True)))[:3]

    for cell in cells:
        constructions.build(Building(cell, BuildingKind.HOUSE))
    world.buildings_changed(cells)

    after = set(zip(*(values.tolist() for values in stood(world, sheet, *names)), strict=True))
    assert cells
    assert after.isdisjoint(cells)


def meadow() -> TileMap:
    """A map half grassland and half bare badlands."""
    vegetation = np.full((24, 12), Vegetation.BARREN, dtype=np.uint8)
    vegetation[:, :6] = Vegetation.GRASS
    temperature = np.full(vegetation.shape, Temperature.NORMAL, dtype=np.uint8)
    return flat_map(24, 12, vegetation=vegetation, temperature=temperature)


BUSHES = ("hawthorn", "hazel", "blackthorn")


def test_bushes_stand_about_the_meadows_but_not_the_bare_land(sheet: SpriteSheet) -> None:
    tile_map = meadow()
    world = PixelWorld(tile_map, Constructions(tile_map), sheet, *PLAIN_LOOKS[HexGrid])

    rows, cols = stood(world, sheet, *BUSHES)

    assert len(rows) > 5
    assert (tile_map.vegetation[rows, cols] == Vegetation.GRASS).all()


def test_no_bush_of_the_meadows_stands_where_something_is_built(sheet: SpriteSheet) -> None:
    tile_map = meadow()
    constructions = Constructions(tile_map)
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])
    rows, cols = stood(world, sheet, *BUSHES)
    cells = sorted(set(zip(rows.tolist(), cols.tolist(), strict=True)))[:3]

    for cell in cells:
        for _ in range(CELL_SPACE):
            constructions.build(Building(cell, BuildingKind.HOUSE))
    world.buildings_changed(cells)

    after = set(zip(*(values.tolist() for values in stood(world, sheet, *BUSHES)), strict=True))
    assert cells
    assert after.isdisjoint(cells)
