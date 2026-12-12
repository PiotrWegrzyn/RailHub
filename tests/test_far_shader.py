from dataclasses import replace

import numpy as np
import pytest

from builders import flat_map
from railroads.sim.tilemap import Relief, Terrain, Vegetation
from railroads.ui.biomes import Biome
from railroads.ui.pixel import far_shader
from railroads.ui.pixel.far_shader import FarShader, cell_kinds


def test_without_opengl_there_is_no_board_and_the_map_keeps_its_ground_picture(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(far_shader, "GL", None)

    shader = FarShader.make([])

    assert shader is None


def test_the_boards_shader_has_every_number_filled_in() -> None:
    source = far_shader.fragment_source()

    assert "@" not in source


def test_the_board_knows_each_cells_biome_relief_and_minor_river() -> None:
    relief = np.zeros((4, 6), dtype=np.uint8)
    relief[1, 2] = Relief.HILLS
    vegetation = np.full((4, 6), Vegetation.GRASS, dtype=np.uint8)
    vegetation[2, 3] = Vegetation.FOREST
    terrain = np.full((4, 6), Terrain.LAND, dtype=np.uint8)
    terrain[3, 0] = Terrain.SEA
    stream = np.zeros((4, 6), dtype=np.uint8)
    stream[2, 1] = 1
    flat = flat_map(4, 6, relief=relief, vegetation=vegetation, terrain=terrain)
    tile_map = replace(flat, stream=stream)

    kinds = cell_kinds(tile_map)

    assert kinds[1, 2, 1] == Relief.HILLS
    assert kinds[0, 0, 1] == Relief.FLAT
    assert kinds[2, 3, 0] == Biome.FOREST
    assert kinds[3, 0, 0] == Biome.SEA
    assert kinds[0, 0, 0] == Biome.GRASSLAND
    assert np.argwhere(kinds[..., 2]).tolist() == [[2, 1]]
