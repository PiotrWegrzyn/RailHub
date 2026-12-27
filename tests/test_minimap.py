from collections.abc import Iterator, Sequence

import numpy as np
import pytest
from imgui_bundle import hello_imgui, imgui
from screens import FakeTexture, gui_context

from builders import flat_map
from railroads.mapgen.world import WorldLand
from railroads.sim.geo import Bounds
from railroads.sim.tilemap import TileMap
from railroads.ui.iso_camera import IsoCamera
from railroads.ui.minimap import (
    MIN_BOX,
    OVERVIEW_LONGEST,
    OVERVIEW_SIDE,
    SHADE,
    WORLD_NORTH,
    WORLD_SOUTH,
    MapFrame,
    Minimap,
    MinimapLayout,
    Network,
    paper_world,
    view_corners,
    world_rgba,
)
from railroads.ui.pixel.paper_shader import PAPER, PLAIN, WATER, Way
from railroads.ui.theme import rgba_u32

SCREEN = (1280.0, 800.0)
SQUARE_VIEW = [(5.0, 5.0), (20.0, 5.0), (20.0, 15.0), (5.0, 15.0)]
TURNED_VIEW = [(12.0, 3.0), (20.0, 10.0), (12.0, 17.0), (5.0, 10.0)]


class Land:
    """Land noting what of it is asked for and drawing nothing."""

    def __init__(self) -> None:
        self.asked: list[tuple[MapFrame, Sequence[Way]]] = []

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        frame: MapFrame,
        ways: Sequence[Way],
        rounding: float,
        fine: float,
    ) -> None:
        self.asked.append((frame, ways))


def make_tile_map() -> TileMap:
    return flat_map(20, 30)


def make_minimap() -> Minimap:
    return Minimap(make_tile_map(), WorldLand(np.zeros((4, 8), dtype=np.uint8)))


def network_of(*stations: tuple[float, float]) -> Network:
    return Network([Way(np.array([[(3.0, 4.0), (4.0, 4.0), (5.0, 4.0)]]), PLAIN)], stations)


def vertices_added(draw_list: imgui.ImDrawList, minimap: Minimap, *drawn: object) -> int:
    before = draw_list.vtx_buffer.size()
    minimap.draw(draw_list, *drawn)
    return draw_list.vtx_buffer.size() - before


def shaded(draw_list: imgui.ImDrawList) -> float:
    """How much of the screen lies in the shade, in pixels, by the corners of its boxes."""
    shade = rgba_u32(SHADE)
    corners = [(point.pos.x, point.pos.y) for point in draw_list.vtx_buffer if point.col == shade]
    boxes = np.array(corners).reshape(-1, 4, 2)
    return float(np.ptp(boxes, axis=1).prod(axis=1).sum())


@pytest.fixture
def draw_list(monkeypatch: pytest.MonkeyPatch) -> Iterator[imgui.ImDrawList]:
    monkeypatch.setattr(hello_imgui, "create_texture_gpu_from_rgba_data", lambda _: FakeTexture())
    with gui_context(SCREEN):
        imgui.new_frame()
        yield imgui.get_background_draw_list()
        imgui.render()


def test_both_maps_sit_side_by_side_in_the_corner() -> None:
    layout = MinimapLayout.of((30.0, 20.0), SCREEN)

    world, overview = layout.world, layout.overview

    assert overview.right < SCREEN[0] and overview.bottom < SCREEN[1]
    assert world.right < overview.left
    assert world.bottom == pytest.approx(overview.bottom)
    assert overview.width / overview.height == pytest.approx(30.0 / 20.0)


@pytest.mark.parametrize(
    ("bar_right", "lifted"),
    [(100.0, (False, False)), (700.0, (True, False)), (1100.0, (True, True))],
)
def test_a_map_with_no_room_beside_the_build_bar_stands_over_it(
    bar_right: float, lifted: tuple[bool, bool]
) -> None:
    bar = (0.0, SCREEN[1] - 80.0), (bar_right, SCREEN[1] - 16.0)

    layout = MinimapLayout.of((30.0, 20.0), SCREEN, bar=bar)

    panels = layout.world, layout.overview
    assert tuple(panel.bottom < SCREEN[1] - 80.0 for panel in panels) == lifted


def test_overview_turns_map_points_into_spots_and_back() -> None:
    layout = MinimapLayout.of((30.0, 20.0), SCREEN)

    spot = layout.overview_point(12.0, 5.0)
    back = layout.overview_to_map(*spot)

    assert layout.overview.contains(*spot)
    assert back == pytest.approx((12.0, 5.0))


def test_clicks_beyond_the_overview_land_on_the_map_edge() -> None:
    layout = MinimapLayout.of((30.0, 20.0), SCREEN)

    point = layout.overview_to_map(layout.overview.right + 50, layout.overview.top - 50)

    assert point == pytest.approx((30.0, 0.0))


def test_world_map_spans_the_shown_latitudes() -> None:
    layout = MinimapLayout.of((30.0, 20.0), SCREEN)

    top_left = layout.world_point(-180.0, WORLD_NORTH)
    bottom_right = layout.world_point(180.0, WORLD_SOUTH)
    poland = layout.world_point(19.0, 52.0)

    assert top_left == pytest.approx((layout.world.left, layout.world.top))
    assert bottom_right == pytest.approx((layout.world.right, layout.world.bottom))
    assert layout.world.contains(*poland)
    assert poland[0] > layout.world.left + layout.world.width / 2


def test_view_corners_go_round_the_screen() -> None:
    camera = IsoCamera(center_x=15.0, center_y=10.0, angle_deg=0.0, cell_units=1.0)

    corners = view_corners(camera, (640.0, 400.0), (0.0, 0.0), SCREEN)

    xs, ys = zip(*corners, strict=True)
    assert np.mean(xs) == pytest.approx(15.0)
    assert np.mean(ys) == pytest.approx(10.0)
    assert xs[0] < xs[1] and ys[1] < ys[2]


def test_world_picture_is_sea_blue_and_land_green() -> None:
    world = WorldLand(np.array([[0, 255]], dtype=np.uint8))

    rgba = world_rgba(world)

    sea, land = rgba[0, 0], rgba[0, 1]
    assert rgba.shape == (1, 2, 4)
    assert sea[2] > sea[1] and land[1] > land[2]
    assert (rgba[..., 3] == 255).all()


def test_the_world_on_paper_is_pale_with_a_darker_shore_between_land_and_water() -> None:
    world = WorldLand(np.array([[0, 128, 255]], dtype=np.uint8))

    water, shore, land = paper_world(world)[0, :, :3].astype(int).tolist()

    assert (water, land) == (list(WATER), list(PAPER))
    assert sum(shore) < sum(water) < sum(land)


def test_the_overview_shows_its_part_of_the_land_and_the_railway_on_it(
    draw_list: imgui.ImDrawList,
) -> None:
    minimap, land, network = make_minimap(), Land(), network_of()
    layout = MinimapLayout.of((30.0, 18.0), SCREEN, world=False, zoom=2, focus=(10.0, 8.0))

    minimap.draw(draw_list, layout, land, network, SQUARE_VIEW)

    [(shown, ways)] = land.asked
    middle = layout.overview_point(12.0, 9.0)
    assert shown.panel == layout.overview
    assert shown.to_screen(12.0, 9.0) == pytest.approx(middle)
    assert ways is network.ways


def test_a_station_has_a_ring_on_the_overview_unless_it_lies_past_the_part_shown(
    draw_list: imgui.ImDrawList,
) -> None:
    minimap, land = make_minimap(), Land()
    layout = MinimapLayout.of((30.0, 18.0), SCREEN, world=False, zoom=2, focus=(8.0, 5.0))
    networks = (network_of(), network_of((7.0, 4.0)), network_of((7.0, 4.0), (28.0, 16.0)))

    bare, one, with_one_past = (
        vertices_added(draw_list, minimap, layout, land, network, SQUARE_VIEW)
        for network in networks
    )

    assert one > bare
    assert with_one_past == one


def test_what_a_view_standing_square_leaves_out_is_shaded_and_round_a_turned_one_nothing(
    draw_list: imgui.ImDrawList,
) -> None:
    minimap, land = make_minimap(), Land()
    layout = MinimapLayout.of((30.0, 18.0), SCREEN, world=False)
    (left, top), _, (right, bottom), _ = (layout.overview_point(*spot) for spot in SQUARE_VIEW)

    minimap.draw(draw_list, layout, land, network_of(), TURNED_VIEW)
    turned = shaded(draw_list)
    minimap.draw(draw_list, layout, land, network_of(), SQUARE_VIEW)
    square = shaded(draw_list)

    left_out = layout.overview.width * layout.overview.height - (right - left) * (bottom - top)
    assert turned == 0
    assert square == pytest.approx(left_out, rel=0.03)


def test_the_world_map_is_drawn_with_the_games_map_marked_and_no_land_of_its_own(
    draw_list: imgui.ImDrawList,
) -> None:
    minimap, land = make_minimap(), Land()
    size = minimap.tile_map.grid.size()
    layouts = [
        MinimapLayout.of(size, SCREEN, overview=overview, world=world)
        for overview, world in ((True, False), (True, True), (False, True))
    ]

    overview, both, world = (
        vertices_added(draw_list, minimap, layout, land, network_of(), SQUARE_VIEW)
        for layout in layouts
    )

    assert 0 < world < both
    assert both == overview + world
    assert len(land.asked) == 2


def test_a_small_map_gets_a_box_big_enough_to_see() -> None:
    tile_map = make_tile_map()
    layout = MinimapLayout.of(tile_map.grid.size(), SCREEN)

    left, top, right, bottom = layout.map_box(tile_map.bounds)

    centre = layout.world_point(*tile_map.bounds.center)
    assert right - left == pytest.approx(MIN_BOX)
    assert bottom - top == pytest.approx(MIN_BOX)
    assert ((left + right) / 2, (top + bottom) / 2) == pytest.approx(centre)


def test_a_big_map_keeps_its_true_size_on_the_world() -> None:
    bounds = Bounds(west=0.0, east=60.0, south=0.0, north=30.0)
    layout = MinimapLayout.of((30.0, 20.0), SCREEN)

    left, top, right, bottom = layout.map_box(bounds)

    assert right - left == pytest.approx(layout.world.width / 6)
    assert bottom - top == pytest.approx(layout.world.height * 30 / (WORLD_NORTH - WORLD_SOUTH))


def test_the_world_map_alone_takes_the_corner() -> None:
    layout = MinimapLayout.of((30.0, 20.0), SCREEN, overview=False, world=True)

    world = layout.world

    assert layout.overview is None
    assert world is not None
    assert world.right < SCREEN[0] and world.bottom < SCREEN[1]
    assert layout.contains(world.left + 1, world.top + 1)


def test_a_zoomed_overview_shows_the_part_of_the_map_around_the_view() -> None:
    layout = MinimapLayout.of((40.0, 20.0), SCREEN, zoom=4, focus=(20.0, 10.0))

    middle = layout.overview_to_map(
        layout.overview.left + layout.overview.width / 2,
        layout.overview.top + layout.overview.height / 2,
    )

    assert layout.window == pytest.approx((15.0, 7.5, 25.0, 12.5))
    assert middle == pytest.approx((20.0, 10.0))
    assert layout.overview_to_map(*layout.overview_point(17.0, 9.0)) == pytest.approx((17.0, 9.0))


def test_a_zoomed_overview_stays_on_the_map_near_its_edge() -> None:
    layout = MinimapLayout.of((40.0, 20.0), SCREEN, zoom=2, focus=(1.0, 19.0))

    window = layout.window

    assert window == pytest.approx((0.0, 10.0, 20.0, 20.0))


def test_the_overview_zooms_in_and_out_within_its_steps() -> None:
    minimap = Minimap(make_tile_map(), WorldLand(np.zeros((4, 8), dtype=np.uint8)))

    minimap.zoom_by(2)
    closest = minimap.zoom
    minimap.zoom_by(10)
    minimap.zoom_by(-1)

    assert closest == 4
    assert minimap.zoom == 4


def test_the_overview_of_a_long_thin_map_keeps_its_shape_within_the_longest_side() -> None:
    layout = MinimapLayout.of((80.0, 250.0), SCREEN)

    overview = layout.overview

    assert overview is not None
    assert overview.height == pytest.approx(OVERVIEW_LONGEST)
    assert overview.width / overview.height == pytest.approx(80.0 / 250.0)


def test_the_overview_of_a_tall_map_takes_as_much_room_as_a_square_one() -> None:
    tall = MinimapLayout.of((200.0, 300.0), SCREEN).overview
    square = MinimapLayout.of((250.0, 250.0), SCREEN).overview

    assert tall is not None
    assert square is not None
    assert tall.width * tall.height == pytest.approx(square.width * square.height)
    assert square.width == pytest.approx(OVERVIEW_SIDE)
