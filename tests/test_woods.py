from dataclasses import replace

import numpy as np
import pytest
from screens import DrawnSheets

from builders import flat_map, layer
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.tilemap import Relief, TileMap, Vegetation
from railroads.ui.map_view import LOOKS
from railroads.ui.pixel.art.nature import GROWN, OLD, YOUNG
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.woods import Trees, tree_looks, trees_in
from railroads.ui.pixel.world import PixelWorld

ROWS, COLS = 24, 24


@pytest.fixture(scope="module")
def sheet(drawn_sheets: DrawnSheets) -> SpriteSheet:
    return SpriteSheet.from_image(*drawn_sheets[1])


def wooded(relief: np.ndarray) -> TileMap:
    return flat_map(ROWS, COLS, relief=relief, vegetation=layer(ROWS, COLS, Vegetation.FOREST))


def world_of(tile_map: TileMap, sheet: SpriteSheet, *buildings: Building) -> PixelWorld:
    constructions = Constructions(tile_map)
    for building in buildings:
        constructions.build(building)
    look = LOOKS[tile_map.grid.kind]
    return PixelWorld(tile_map, constructions, sheet, look.angle_deg, look.cell_units)


def trees_of(world: PixelWorld, left: int, top: int, width: int, rows: int) -> Trees:
    return trees_in(world.ground, tree_looks(world.sheet), left, top, width, rows)


def by_mountains() -> TileMap:
    relief = layer(ROWS, COLS, Relief.FLAT)
    relief[:, 12:] = Relief.MOUNTAINS
    heights = np.where(relief == Relief.MOUNTAINS, 1200, 200).astype(np.int16)
    return replace(wooded(relief), height_m=heights)


def test_trees_stand_once_whichever_part_of_the_picture_they_are_asked_for_with(
    sheet: SpriteSheet,
) -> None:
    world = world_of(wooded(layer(ROWS, COLS, Relief.HILLS)), sheet)

    whole = trees_of(world, 100, 60, 200, 120)
    parts = [trees_of(world, 100 + x, 60 + y, 100, 60) for x in (0, 100) for y in (0, 60)]

    spots = sorted(zip(whole.x, whole.y, whole.sprite, strict=True))
    apart = sorted(spot for part in parts for spot in zip(part.x, part.y, part.sprite, strict=True))
    assert len(spots) > 1000
    assert apart == spots


def test_no_tree_stands_on_the_road_of_a_town_in_the_woods(sheet: SpriteSheet) -> None:
    town = [Building(cell, BuildingKind.HOUSE) for cell in ((10, 10), (10, 11), (13, 8))]
    world = world_of(wooded(layer(ROWS, COLS, Relief.FLAT)), sheet, *town)
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(11, 10))
    left, top = int(px) - CHUNK // 2, int(py) - CHUNK // 2

    trees = trees_of(world, left, top, CHUNK, CHUNK)

    iy, ix = (axis.ravel() for axis in np.mgrid[top : top + CHUNK, left : left + CHUNK])
    assert not world.ground.off_roads(ix, iy, 0.0).all()
    assert len(trees.x) > 1000
    assert world.ground.off_roads(np.floor(trees.x), np.floor(trees.y), 0.0).all()


def test_woods_climb_mountains_as_spruces_only_up_to_the_treeline(sheet: SpriteSheet) -> None:
    world = world_of(by_mountains(), sheet)
    width, rows = world.projection.size

    trees = trees_of(world, 0, 0, width, rows)

    up = world.ground.trees_at(np.floor(trees.x), np.floor(trees.y))[3]
    spruces = np.isin(trees.sprite, sheet.variants("pine"))
    assert (up > 0.5).sum() > 20
    assert up.max() < 1
    assert spruces[up > 0.5].all()
    assert not spruces[up == 0].all()


def test_the_higher_up_a_mountain_trees_stand_the_smaller_they_are(sheet: SpriteSheet) -> None:
    world = world_of(by_mountains(), sheet)
    width, rows = world.projection.size

    trees = trees_of(world, 0, 0, width, rows)

    up = world.ground.trees_at(np.floor(trees.x), np.floor(trees.y))[3]
    spruces = np.isin(trees.sprite, sheet.variants("pine"))
    tall = sheet.sizes[trees.sprite, 1]
    assert tall[spruces & (up > 0.7)].mean() < tall[spruces & (up == 0)].mean()


def test_on_wooded_hills_the_sunny_sides_hold_more_golden_trees_than_the_far_ones(
    sheet: SpriteSheet,
) -> None:
    world = world_of(wooded(layer(ROWS, COLS, Relief.HILLS)), sheet)
    looks = tree_looks(sheet)
    width, rows = 400, 200

    trees = trees_of(world, 100, 60, width, rows)

    lie = world.elevation.lie(100, 60, width, rows)
    assert lie is not None
    shade = lie.shade[lie.nearest(trees.x, trees.y)]
    golden = np.isin(trees.sprite, looks[0, :, 3])
    sunny, far = shade > np.quantile(shade, 0.8), shade < np.quantile(shade, 0.2)
    assert golden[sunny].mean() > 2 * golden[far].mean()


def test_trees_are_no_wider_than_a_house_in_any_size(sheet: SpriteSheet) -> None:
    houses = sheet.sizes[sheet.variants("house")]

    widest = max(YOUNG, GROWN, OLD) * 2

    assert widest <= houses[:, 0].max()


def test_trees_whose_foot_a_bridge_hides_or_whose_crown_reaches_into_it_are_left_out() -> None:
    at_x, at_y = np.array([5.0, -2.0, -9.0, 5.0]), np.array([5.0, 5.0, 5.0, 12.0])
    same = np.zeros(4)
    trees = Trees(at_x, at_y, np.zeros(4, dtype=np.int64), same, same, same, same > 0)
    box = np.array([[0.0, 0.0, 10.0, 10.0]])

    clear = trees.clear_of(box, np.array([[6, 8]]), np.array([[3, 7]]))

    assert list(zip(clear.x.tolist(), clear.y.tolist(), strict=True)) == [(-9.0, 5.0), (5.0, 12.0)]
