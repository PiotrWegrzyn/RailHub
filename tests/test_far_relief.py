from dataclasses import replace

import numpy as np

from builders import flat_map, layer
from railroads.sim.tilemap import Relief, Terrain, TileMap
from railroads.ui.map_view import LOOKS
from railroads.ui.pixel.far_relief import far_relief
from railroads.ui.pixel.noise import Floats
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.relief import Elevation

SIZE = 24


def risen(tile_map: TileMap) -> dict[int, Floats]:
    """What rises at each zoom, by how many points across a cell is there, a row each: where it
    stands, how far it reaches to either side and how high it is, below nothing for a mountain."""
    found = {}
    for one in far_relief(tile_map):
        rows = one.standing.reshape(-1, 4)
        found[one.cell_width] = rows[rows[:, 3] != 0]
    return found


def test_nothing_rises_on_a_plain() -> None:
    plain = flat_map(SIZE, SIZE)

    found = risen(plain)

    assert found
    assert not any(len(standing) for standing in found.values())


def test_hills_stand_on_hilly_land_only_and_off_minor_rivers() -> None:
    relief = layer(SIZE, SIZE, Relief.FLAT)
    relief[:, 10:] = Relief.HILLS
    terrain = layer(SIZE, SIZE, Terrain.LAND)
    terrain[14:18, 13:18] = Terrain.LAKE
    stream = np.zeros((SIZE, SIZE), dtype=np.uint8)
    stream[8] = 1
    tile_map = replace(flat_map(SIZE, SIZE, relief=relief, terrain=terrain), stream=stream)

    found = risen(tile_map)

    for hills in found.values():
        cells = tile_map.grid.cell_at(hills[:, 0], hills[:, 1])
        assert len(hills) > 5
        assert (hills[:, 3] > 0).all()
        assert (relief[cells] == Relief.HILLS).all()
        assert (terrain[cells] == Terrain.LAND).all()
        assert (stream[cells] == 0).all()


def test_hills_stand_where_the_closer_map_raises_them() -> None:
    tile_map = flat_map(SIZE, SIZE, relief=layer(SIZE, SIZE, Relief.HILLS))
    look = LOOKS[tile_map.grid.kind]
    projection = PixelProjection.of(tile_map.grid, look.angle_deg, look.cell_units)
    elevation = Elevation(tile_map, projection)
    inside = np.linspace(3, 17, 120)
    everywhere = elevation.lift(*np.meshgrid(inside, inside)).mean()

    found = risen(tile_map)

    for hills in found.values():
        x, y = hills[(hills[:, :2] > 3).all(axis=1) & (hills[:, :2] < 17).all(axis=1), :2].T
        assert elevation.lift(x, y).mean() > 1.5 * everywhere


def test_the_highest_cell_holds_a_mountain_taller_than_those_beside_it() -> None:
    height_m = np.full((SIZE, SIZE), 800, dtype=np.int16)
    height_m[11, 13] = 2500
    mountains = layer(SIZE, SIZE, Relief.MOUNTAINS)
    tile_map = flat_map(SIZE, SIZE, relief=mountains, height_m=height_m)
    x, y = tile_map.grid.center(11, 13)

    found = risen(tile_map)

    for standing in found.values():
        away = np.hypot(standing[:, 0] - x, standing[:, 1] - y)
        highest, beside = away < 0.01, (away >= 0.01) & (away < 1.4)
        assert highest.sum() == 1
        assert (standing[beside, 3] > standing[highest, 3]).all()


def test_a_mountain_takes_the_place_of_the_hills_in_its_square() -> None:
    relief = layer(SIZE, SIZE, Relief.HILLS)
    relief[12, 12] = Relief.MOUNTAINS
    tile_map = flat_map(SIZE, SIZE, relief=relief)

    found = risen(tile_map)

    for standing in found.values():
        mountains = standing[standing[:, 3] < 0]
        assert len(mountains) == 1
        np.testing.assert_allclose(mountains[0, :2], tile_map.grid.center(12, 12), rtol=1e-6)


def test_what_rises_is_smaller_on_screen_the_further_out_the_map_shows() -> None:
    relief = layer(SIZE, SIZE, Relief.HILLS)
    relief[:, 12:] = Relief.MOUNTAINS
    tile_map = flat_map(SIZE, SIZE, relief=relief)

    found = risen(tile_map)

    widths = sorted(found)
    hills = [found[width][:, 3].max() * width for width in widths]
    mountains = [-found[width][:, 3].min() * width for width in widths]
    assert hills == sorted(hills)
    assert mountains == sorted(mountains)
