import numpy as np
import pytest

from railroads import maps
from railroads.mapgen import world_files
from railroads.mapgen.place_map import PIECE, PlaceMap
from railroads.sim.tilemap import Terrain

WORLD = world_files.world()
needs_world = pytest.mark.skipif(WORLD is None, reason="no world files")


@pytest.fixture(scope="module")
def germany() -> PlaceMap:
    return PlaceMap(maps.load("germany", "hex"), WORLD, seed=1)


@needs_world
def test_the_land_east_of_the_baked_map_of_germany_is_poland_not_sea(germany: PlaceMap) -> None:
    rows, cols = germany.grid.shape

    east = germany.window(rows // 2 // 2 * 2, cols, 60, 60)

    assert east.lonlat((30, 30))[0] > 15.1
    assert (east.terrain == Terrain.LAND).mean() > 0.9


@needs_world
def test_a_window_is_the_same_however_it_is_cut(germany: PlaceMap) -> None:
    _, cols = germany.grid.shape
    top, left = 2 * PIECE - 20, cols - 30

    whole = germany.window(top, left, 80, 120)
    part = germany.window(top + 40, left + 50, 40, 70)

    assert np.array_equal(whole.terrain[40:, 50:], part.terrain)
    assert np.array_equal(whole.vegetation[40:, 50:], part.vegetation)
    assert np.array_equal(whole.height_m[40:, 50:], part.height_m)


def test_without_the_world_past_the_middle_map_is_sea() -> None:
    place = PlaceMap(maps.load("germany", "hex"))
    _, cols = place.grid.shape

    east = place.window(0, cols, 10, 10)

    assert (east.terrain == Terrain.SEA).all()


@needs_world
def test_past_the_world_files_latitudes_is_sea(germany: PlaceMap) -> None:
    far_north = germany.window(-1400, 0, 10, 10)

    assert far_north.bounds.north > world_files.HIGHEST_LAT
    assert (far_north.terrain == Terrain.SEA).all()
