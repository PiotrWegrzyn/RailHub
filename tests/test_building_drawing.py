import math
from collections.abc import Iterator

import numpy as np
import pytest
from imgui_bundle import imgui
from screens import gui_context

from railroads.sim.constructions import Building, BuildingKind, Constructions, Track, TrackWidth
from railroads.sim.geo import Bounds
from railroads.sim.grids import Grid, HexGrid, SquareGrid
from railroads.sim.ports import TIER_COLOURS
from railroads.sim.rarity import RARITY
from railroads.sim.tilemap import Relief, Temperature, Terrain, TileMap, Vegetation
from railroads.ui import building_spots
from railroads.ui.build_menu import _parallel_lines, draw_track
from railroads.ui.building_spots import BuildingSpots, Plot, plots_of
from railroads.ui.buildings import DOTS, dot_looks, draw_building_dots
from railroads.ui.iso_camera import IsoCamera
from railroads.ui.pixel import dots_shader
from railroads.ui.pixel.dots_shader import dot_vertices, icon_looks


def make_constructions(grid_type: type[Grid] = HexGrid) -> Constructions:
    grid = grid_type(rows=16, cols=16, km_per_cell=2.0)
    terrain = np.full(grid.shape, Terrain.LAND, dtype=np.uint8)
    terrain[:, 0] = Terrain.SEA
    tile_map = TileMap(
        name="Test",
        grid=grid,
        bounds=Bounds(west=14.0, east=15.0, south=50.0, north=51.0),
        terrain=terrain,
        vegetation=np.full(grid.shape, Vegetation.GRASS, dtype=np.uint8),
        temperature=np.full(grid.shape, Temperature.NORMAL, dtype=np.uint8),
        height_m=np.zeros(grid.shape, dtype=np.int16),
        relief=np.full(grid.shape, Relief.FLAT, dtype=np.uint8),
    )
    constructions = Constructions(tile_map)
    for _ in range(6):
        constructions.build(Building((2, 2), BuildingKind.HOUSE))
    constructions.build(Track((2, 3), (0, len(grid.track_points()) // 2)))
    constructions.build(Building((5, 5), BuildingKind.FARM))
    for kind in (BuildingKind.FACTORY, BuildingKind.MINE):
        constructions.build(Building((3, 2), kind))
    constructions.build(Building((2, 1), BuildingKind.PORT))
    constructions.build(Building((1, 3), BuildingKind.FLATS))
    constructions.build(Building((1, 3), BuildingKind.TENEMENT))
    constructions.build(Building((1, 2), BuildingKind.BIG_FACTORY))
    constructions.build(Building((1, 2), BuildingKind.SKYSCRAPER))
    constructions.build(Building((3, 4), BuildingKind.MEGA_FACTORY))
    constructions.build(Building((6, 6), BuildingKind.ORCHARD))
    constructions.build(Building((4, 3), BuildingKind.FOOD_PLANT))
    constructions.build(Building((4, 1), BuildingKind.SHIPYARD))
    placed = {built.kind for built in constructions if isinstance(built, Building)}
    missing = [kind for kind in BuildingKind if kind not in placed]
    room = [(r, c) for r in range(16) for c in range(1, 16) if not (6 <= r <= 8 and 4 <= c <= 9)]
    for kind in missing:
        constructions.build(
            next(
                Building(cell, kind)
                for cell in room
                if constructions.why_not(Building(cell, kind)) is None
            )
        )
    return constructions


@pytest.fixture
def draw_list() -> Iterator[imgui.ImDrawList]:
    with gui_context():
        imgui.new_frame()
        yield imgui.get_background_draw_list()
        imgui.render()


@pytest.mark.parametrize("grid_type", [HexGrid, SquareGrid], ids=["hex", "square"])
def test_buildings_stand_inside_their_cells(grid_type: type[Grid]) -> None:
    constructions = make_constructions(grid_type)

    spots = BuildingSpots.of(constructions)

    grid = constructions.tile_map.grid
    rows, cols = grid.cell_at(spots.x, spots.y)
    standing = list(zip(rows.tolist(), cols.tolist(), strict=True))
    built = [b.cell for b in constructions if isinstance(b, Building)]
    assert standing == built


def test_houses_sharing_a_cell_stand_apart() -> None:
    constructions = make_constructions()

    spots = BuildingSpots.of(constructions)

    houses = [
        (x, y)
        for x, y, kind in zip(spots.x, spots.y, spots.kinds, strict=True)
        if kind == BuildingKind.HOUSE
    ]
    gaps = [math.dist(a, b) for i, a in enumerate(houses) for b in houses[i + 1 :]]
    assert len(houses) == 6
    assert min(gaps) > 0.2


@pytest.mark.parametrize("zoom_level", [0, 1, 2])
def test_every_kind_of_building_shows_as_a_dot_when_zoomed_out(
    draw_list: imgui.ImDrawList, zoom_level: int
) -> None:
    spots = BuildingSpots.of(make_constructions())
    camera = IsoCamera(center_x=2.5, center_y=2.0, angle_deg=0.0, cell_units=1.0)
    camera.zoom_level = zoom_level
    before = draw_list.vtx_buffer.size()

    draw_building_dots(draw_list, camera, (640.0, 400.0), ((0.0, 0.0), (1280.0, 800.0)), spots)

    assert set(spots.kinds) == set(BuildingKind)
    assert draw_list.vtx_buffer.size() > before


def test_buildings_off_screen_are_not_drawn(draw_list: imgui.ImDrawList) -> None:
    spots = BuildingSpots.of(make_constructions())
    camera = IsoCamera(center_x=500.0, center_y=500.0, angle_deg=0.0, cell_units=1.0)
    before = draw_list.vtx_buffer.size()

    draw_building_dots(draw_list, camera, (640.0, 400.0), ((0.0, 0.0), (1280.0, 800.0)), spots)

    assert draw_list.vtx_buffer.size() == before


def test_each_building_dot_is_two_triangles_at_its_spot_in_its_kinds_colour() -> None:
    spots = BuildingSpots.of(make_constructions())
    radii, colours = dot_looks(spots)

    vertices = dot_vertices(spots.x, spots.y, radii, colours).reshape(len(spots.kinds), 6)

    first = vertices[0]
    rgb, radius = DOTS[spots.kinds[0]]
    assert len(vertices) == len(spots.kinds)
    assert np.allclose(first["place"], (spots.x[0], spots.y[0]))
    assert {tuple(corner) for corner in first["corner"]} == {(-1, -1), (1, -1), (1, 1), (-1, 1)}
    assert np.allclose(first["radius"], radius)
    assert (first["tint"] == (*rgb, 255)).all()


@pytest.mark.parametrize(
    ("kind", "glyph"),
    [
        (BuildingKind.TENEMENT, dots_shader.HOME),
        (BuildingKind.FARM, dots_shader.FARM),
        (BuildingKind.IRON_MINE, dots_shader.MINE),
        (BuildingKind.BAKERY, dots_shader.WORKS),
        (BuildingKind.HOSPITAL, dots_shader.OTHER),
    ],
)
def test_a_badge_shows_its_buildings_rarity_and_kind(kind: BuildingKind, glyph: int) -> None:
    radii, colours = icon_looks([kind])

    assert tuple(colours[0, :3]) == TIER_COLOURS[RARITY[kind]]
    assert 255 - colours[0, 3] == glyph
    assert radii[0] == dots_shader.ICON


def test_a_field_covers_its_whole_cell() -> None:
    constructions = make_constructions()
    sides = np.linspace(0.0, 2 * math.pi, 3600, endpoint=False)

    (plot,) = plots_of(constructions, (BuildingKind.ORCHARD,))[BuildingKind.ORCHARD]

    assert plot.cell == (6, 6)
    assert plot.covers(np.cos(sides), np.sin(sides)).all()


def test_a_plot_of_a_third_of_the_space_covers_a_third_of_the_cell() -> None:
    plot = Plot((0, 0), (1.0, 0.0), math.cos(math.pi / 3))
    sides = np.linspace(0.0, 2 * math.pi, 3600, endpoint=False)

    covered = plot.covers(np.cos(sides), np.sin(sides))

    assert covered.mean() == pytest.approx(1 / 3, abs=0.001)


def drawn_track_vertices(draw_list: imgui.ImDrawList, piece: Track) -> int:
    constructions = Constructions(make_constructions().tile_map)
    constructions.build(piece)
    camera = IsoCamera(center_x=6.0, center_y=5.0, angle_deg=0.0, cell_units=1.0)
    camera.zoom_level = 2
    before = draw_list.vtx_buffer.size()
    draw_track(draw_list, constructions, camera, (640.0, 400.0))
    return draw_list.vtx_buffer.size() - before


@pytest.mark.parametrize(
    "piece",
    [Track((6, 5), (0, 6), TrackWidth.DOUBLE), Track((6, 5), (0, 6), electric=True)],
    ids=["double", "electric"],
)
def test_zoomed_out_double_and_electric_track_draw_more_than_single(
    draw_list: imgui.ImDrawList, piece: Track
) -> None:
    single = drawn_track_vertices(draw_list, Track((6, 5), (0, 6)))

    more = drawn_track_vertices(draw_list, piece)

    assert more > single


def test_houses_stand_beside_track_through_their_cell_not_on_it() -> None:
    constructions = make_constructions()
    constructions.build(Track((8, 8), (0, 6)))
    while constructions.why_not(Building((8, 8), BuildingKind.HOUSE)) is None:
        constructions.build(Building((8, 8), BuildingKind.HOUSE))
    _, centre_y = constructions.tile_map.grid.center(8, 8)

    spots = BuildingSpots.of(constructions)

    grid = constructions.tile_map.grid
    rows, cols = grid.cell_at(spots.x, spots.y)
    here = (rows == 8) & (cols == 8)
    assert here.sum() == 5
    assert (np.abs(spots.y[here] - centre_y) >= 0.25 - 1e-6).all()


def test_spots_are_worked_out_again_only_in_cells_that_changed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    constructions = make_constructions()
    BuildingSpots.of(constructions)
    worked_out = []
    original = building_spots._cell_spots
    monkeypatch.setattr(
        building_spots,
        "_cell_spots",
        lambda c, cell, *rest: worked_out.append(cell) or original(c, cell, *rest),
    )

    BuildingSpots.of(constructions)
    unchanged = list(worked_out)
    constructions.build(Building((7, 7), BuildingKind.HOUSE))
    spots = BuildingSpots.of(constructions)

    assert unchanged == []
    assert worked_out == [(7, 7)]
    assert spots.kinds[-1] == BuildingKind.HOUSE


def test_zoomed_out_only_track_on_the_screen_is_drawn(draw_list: imgui.ImDrawList) -> None:
    near = drawn_track_vertices(draw_list, Track((6, 5), (0, 6)))
    constructions = Constructions(make_constructions().tile_map)
    constructions.build(Track((6, 5), (0, 6)))
    constructions.build(Track((1, 2), (0, 6)))
    camera = IsoCamera(center_x=6.0, center_y=5.0, angle_deg=0.0, cell_units=1.0)
    camera.zoom_level = 4
    imgui.get_io().display_size = imgui.ImVec2(200, 120)
    before = draw_list.vtx_buffer.size()

    draw_track(draw_list, constructions, camera, (100.0, 60.0))

    assert draw_list.vtx_buffer.size() - before == near


def test_zoomed_out_track_is_drawn_anew_once_more_is_laid(draw_list: imgui.ImDrawList) -> None:
    constructions = Constructions(make_constructions().tile_map)
    constructions.build(Track((6, 5), (0, 6)))
    camera = IsoCamera(center_x=6.0, center_y=5.0, angle_deg=0.0, cell_units=1.0)
    camera.zoom_level = 2
    draw_track(draw_list, constructions, camera, (640.0, 400.0))
    once = draw_list.vtx_buffer.size()
    constructions.build(Track((7, 5), (0, 6)))

    draw_track(draw_list, constructions, camera, (640.0, 400.0))

    assert draw_list.vtx_buffer.size() - once == 2 * once


def test_a_straight_line_of_track_moved_aside_runs_alongside_it(
    draw_list: imgui.ImDrawList,
) -> None:
    xs, ys = np.array([[0.0, 10.0, 20.0]]), np.array([[5.0, 5.0, 5.0]])

    moved = _parallel_lines(xs, ys, 2.0)

    assert [(point.x, point.y) for point in moved[0]] == [(0.0, 7.0), (10.0, 7.0), (20.0, 7.0)]


def test_track_drawn_again_from_the_same_view_draws_the_same_and_moves_with_the_view(
    draw_list: imgui.ImDrawList,
) -> None:
    constructions = make_constructions()
    camera = IsoCamera(center_x=2.5, center_y=2.0, angle_deg=0.0, cell_units=1.0)
    camera.zoom_level = 2
    draw_track(draw_list, constructions, camera, (640.0, 400.0))
    first = draw_list.vtx_buffer.size()
    draw_track(draw_list, constructions, camera, (640.0, 400.0))
    again = draw_list.vtx_buffer.size() - first
    camera.pan(5000.0, 0.0)

    draw_track(draw_list, constructions, camera, (640.0, 400.0))

    assert again == first
    assert draw_list.vtx_buffer.size() == 2 * first
