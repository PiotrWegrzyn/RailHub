from dataclasses import replace

import numpy as np
import pytest

from builders import flat_map
from railroads.sim.tilemap import Relief, Terrain, Vegetation
from railroads.ui.biomes import Biome
from railroads.ui.pixel import paper_shader
from railroads.ui.pixel.paper_shader import (
    LINKS,
    LOCKED,
    PLAIN,
    RUN,
    TINTS,
    PaperShader,
    Way,
    paper_cells,
    way_corners,
)


def test_without_opengl_there_is_no_paper_map_and_the_railway_is_drawn_with_imgui(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(paper_shader, "GL", None)

    shader = PaperShader.make()

    assert shader is None


def test_the_maps_shaders_have_every_number_filled_in_and_a_tint_for_every_land() -> None:
    sources = (paper_shader.land_source(), *paper_shader.lines_sources())

    assert not any("@" in source for source in sources)
    assert set(TINTS) == set(Biome)


def test_the_map_knows_each_cells_land_its_river_its_people_and_whether_it_is_bought() -> None:
    relief = np.zeros((4, 6), dtype=np.uint8)
    relief[1, 2] = Relief.MOUNTAINS
    vegetation = np.full((4, 6), Vegetation.GRASS, dtype=np.uint8)
    vegetation[2, 3] = Vegetation.FOREST
    terrain = np.full((4, 6), Terrain.LAND, dtype=np.uint8)
    terrain[3, 0] = Terrain.SEA
    stream = np.zeros((4, 6), dtype=np.uint8)
    stream[2, 1] = 0b001001
    locked = np.zeros((4, 6), dtype=np.bool_)
    locked[0, 5] = locked[2, 1] = True
    people = np.zeros((4, 6), dtype=np.int64)
    people[1, 1], people[0, 0] = 12, 9_000
    flat = flat_map(4, 6, relief=relief, vegetation=vegetation, terrain=terrain)

    cells = paper_cells(replace(flat, stream=stream, locked=locked), people)

    assert cells[2, 3, 0] == Biome.FOREST and cells[3, 0, 0] == Biome.SEA
    assert np.argwhere(cells[..., 1] == Relief.MOUNTAINS).tolist() == [[1, 2]]
    assert np.argwhere(cells[..., 2] & LINKS).tolist() == [[2, 1]]
    assert cells[2, 1, 2] & LINKS == 0b001001
    assert np.argwhere(cells[..., 2] & LOCKED).tolist() == [[0, 5], [2, 1]]
    assert (cells[1, 1, 3], cells[0, 0, 3]) == (12, 255)


def test_a_line_is_as_wide_round_a_bend_as_along_the_straight() -> None:
    bend = Way(np.array([(0.0, 0.0), (4.0, 0.0), (4.0, 4.0)]), RUN)

    corners = way_corners([bend])[1:-1]

    sides = corners[:, :2] + corners[:, 2:4] * corners[:, 4:5]
    assert sides[2:4].tolist() == pytest.approx(np.array([(5.0, -1.0), (3.0, 1.0)]))
    assert corners[:, 5].tolist() == [0.0, 0.0, 4.0, 4.0, 8.0, 8.0]
    assert (corners[:, 6] == RUN).all()


def test_lines_are_joined_by_triangles_of_no_size_and_one_of_no_length_draws_nothing() -> None:
    first = Way(np.array([(0.0, 0.0), (1.0, 0.0)]))
    dot = Way(np.array([(3.0, 3.0), (3.0, 3.0)]))
    second = Way(np.array([(5.0, 5.0), (5.0, 6.0)]))

    corners = way_corners([first, dot, second])

    assert len(corners) == 2 * (4 + 2)
    assert (corners[5] == corners[4]).all()
    assert (corners[6] == corners[7]).all()
    assert len(way_corners([])) == 0


def test_a_table_of_lines_makes_the_strips_they_would_make_one_by_one() -> None:
    table = np.array(
        [
            [(0.0, 0.0), (1.0, 0.0), (1.5, 1.0)],
            [(4.0, 4.0), (4.0, 5.0), (4.0, 6.5)],
            [(7.0, 2.0), (6.0, 2.0), (5.5, 3.0)],
        ]
    )

    together = way_corners([Way(table, PLAIN)])

    assert np.array_equal(together, way_corners([Way(line, PLAIN) for line in table]))
    assert len(way_corners([Way(table[:0], PLAIN)])) == 0
