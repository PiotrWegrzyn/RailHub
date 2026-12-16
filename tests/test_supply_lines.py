from collections.abc import Iterator
from dataclasses import replace

import numpy as np
import pytest
from imgui_bundle import hello_imgui, imgui
from screens import FakeTexture, gui_context

from builders import flat_map, joined_stations
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.goods import Good, Need
from railroads.sim.grids import Cell
from railroads.sim.growth import Growth, GrowthRule
from railroads.ui.iso_camera import ZOOM_CELL_WIDTHS, IsoCamera
from railroads.ui.map_overlays import (
    LINE_GOODS_FROM,
    draw_glints,
    draw_supply_goods,
    draw_supply_lines,
)
from railroads.ui.pixel import supply_line_shader
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.supply_line_shader import SupplyLineShader, corners_of
from railroads.ui.supply_lines import (
    GLINT_SPEED,
    MIDDLE,
    End,
    Ends,
    Runs,
    SupplyLine,
    glints,
    line_width,
    supply_lines,
)

FARM, HOUSE = (10, 6), (10, 4)
STATION = (6, 20)


def grown(*buildings: tuple[Cell, BuildingKind]) -> Growth:
    constructions = Constructions(flat_map(30, 30))
    for cell, kind in buildings:
        constructions.build(Building(cell, kind))
    return Growth(constructions, GrowthRule(trades=True, ladders=()))


def ends_in(growth: Growth) -> Ends:
    """Each building of a cell a tenth of a cell beside the one before it."""

    def ends(cell: Cell) -> list[tuple[BuildingKind | None, End]]:
        x, y = middle(growth, cell)
        built = growth.constructions.buildings_at(cell)
        return [(one.kind, (x + at / 10, y, 0.0)) for at, one in enumerate(built)] or [
            (None, (x, y, 0.0))
        ]

    return ends


def middle(growth: Growth, cell: Cell) -> tuple[float, float]:
    x, y = growth.grid.center(*cell)
    return float(x), float(y)


def lines_of(growth: Growth, cell: Cell) -> list[SupplyLine]:
    return supply_lines(growth, cell, ends_in(growth))


@pytest.mark.parametrize(("looked_at", "brings"), [(HOUSE, True), (FARM, False)])
def test_a_line_runs_from_the_farm_to_the_home_it_fed_whichever_of_them_is_looked_at(
    looked_at: Cell, brings: bool
) -> None:
    growth = grown((FARM, BuildingKind.FARM), (HOUSE, BuildingKind.HOUSE))

    [line] = lines_of(growth, looked_at)

    assert line.start[:2] == middle(growth, FARM)
    assert line.end[:2] == middle(growth, HOUSE)
    assert (line.goods, line.brings) == ((Good.WHEAT, Need.WORK), brings)


def test_what_a_train_brought_comes_from_the_station_that_handed_it_out() -> None:
    growth, railway = joined_stations()
    home = (6, 21)
    growth.build(Building(home, BuildingKind.HOUSE))
    railway.station_goods(STATION).bring(Good.BREAD, {(6, 3): 50.0})
    growth.station_trade.hand_out_now(STATION, Good.BREAD)
    growth.trade_goods()

    [line] = lines_of(growth, home)

    assert line.start[:2] == middle(growth, STATION)
    assert (line.goods, line.brings) == ((Good.BREAD,), True)


def living_off_its_stock(bakery: Cell) -> Growth:
    """A bakery that bakes from wheat a train brought the month before."""
    growth, railway = joined_stations()
    growth.build(Building(bakery, BuildingKind.BAKERY))
    railway.station_goods(STATION).bring(Good.WHEAT, {(6, 3): 50.0})
    growth.station_trade.hand_out_now(STATION, Good.WHEAT)
    for _ in range(2):
        growth.trade_goods()
    return growth


def brought_to(growth: Growth, cell: Cell) -> list[SupplyLine]:
    return [line for line in lines_of(growth, cell) if line.brings]


def test_a_works_living_off_its_stock_has_a_line_from_where_the_stock_came() -> None:
    bakery = (6, 21)
    growth = living_off_its_stock(bakery)

    [line] = brought_to(growth, bakery)

    assert line.start[:2] == middle(growth, STATION)
    assert line.goods == (Good.WHEAT,)


def test_goods_that_came_both_last_month_and_before_lie_on_their_line_once() -> None:
    bakery = (6, 21)
    growth = living_off_its_stock(bakery)
    railway = growth.railway
    assert railway is not None
    railway.station_goods(STATION).bring(Good.WHEAT, {(6, 3): 10.0})
    growth.trade_goods()

    [line] = brought_to(growth, bakery)

    assert line.goods == (Good.WHEAT,)


def test_the_stock_of_a_works_pulled_down_has_no_line_to_what_stands_there_now() -> None:
    bakery = (6, 21)
    growth = living_off_its_stock(bakery)
    growth.constructions.remove(growth.constructions.buildings_at(bakery)[0])
    growth.build(Building(bakery, BuildingKind.CHURCH))

    lines = brought_to(growth, bakery)

    assert lines == []


def test_two_places_trading_both_ways_have_a_line_each_way_with_its_goods_nearer_its_start() -> (
    None
):
    growth, railway = joined_stations()
    sawmill = (6, 21)
    growth.build(Building(sawmill, BuildingKind.SAWMILL))
    railway.station_goods(STATION).bring(Good.LOGS, {(6, 3): 50.0})
    growth.trade_goods()

    came, went = lines_of(growth, sawmill)

    assert (came.brings, went.brings) == (True, False)
    assert (came.start, came.end) == (went.end, went.start)
    assert came.goods_at < MIDDLE and went.goods_at < MIDDLE


def test_what_went_between_two_buildings_of_one_cell_has_one_line_between_them() -> None:
    growth = grown((HOUSE, BuildingKind.BEEKEEPER), (HOUSE, BuildingKind.HOUSE))

    [line] = lines_of(growth, HOUSE)

    assert line.start != line.end


def test_a_line_ends_at_the_building_that_takes_the_goods_not_at_its_neighbour() -> None:
    growth = grown(
        (FARM, BuildingKind.FARM), (HOUSE, BuildingKind.TRAPPER), (HOUSE, BuildingKind.HOUSE)
    )

    [line] = lines_of(growth, FARM)

    x, y = middle(growth, HOUSE)
    assert line.end[:2] == (x + 1 / 10, y)


def test_a_building_that_traded_nothing_has_no_lines() -> None:
    growth = grown((HOUSE, BuildingKind.HOUSE))

    lines = lines_of(growth, HOUSE)

    assert lines == []


def test_nothing_shows_where_it_is_not_known_what_went() -> None:
    growth = grown((FARM, BuildingKind.FARM), (HOUSE, BuildingKind.HOUSE))
    assert growth.last_trade is not None
    growth.last_trade = replace(growth.last_trade, hand_outs=None)

    lines = lines_of(growth, HOUSE)

    assert lines == []


def line_to(x: float, *goods: Good) -> SupplyLine:
    return SupplyLine((0.0, 0.0, 0.1), (x, 0.0, 0.3), goods or (Good.WHEAT,), brings=True)


def test_a_line_arches_from_its_start_to_its_end_higher_the_further_it_goes() -> None:
    near, far = line_to(1.0), line_to(6.0)

    places, _ = far.at(np.array([0.0, 1.0]))

    assert places.tolist() == [pytest.approx(far.start), pytest.approx(far.end)]
    assert far.start[2] < near.goods_spot[2] < far.goods_spot[2]


def straight(seconds: float) -> np.ndarray:
    """The glints' strokes on one line 600 points long across the screen, 3 points wide."""
    along = np.linspace(0.0, 600.0, 25)[None]
    on_screen = np.stack([along, np.full_like(along, 50.0)], axis=-1)
    return glints(on_screen, along, np.array([0.25]), 3.0, seconds)


def test_glints_run_along_a_line_the_way_its_goods_went_and_never_past_its_ends() -> None:
    before, after = straight(1.0), straight(1.1)

    whole = [(each[:, 0, 0] > 0) & (each[:, 1, 0] < 600) for each in (before, after)]
    moved = after[whole[1]][0] - before[whole[0]][0]
    assert moved[:, 0] == pytest.approx(0.1 * GLINT_SPEED * 3.0)
    for strokes in (before, after):
        assert strokes[..., 0].min() >= 0.0 and strokes[..., 0].max() <= 600.0
        assert (strokes[:, 1, 0] > strokes[:, 0, 0]).all()
        assert (strokes[..., 1] == 50.0).all()


def test_only_glints_on_the_screen_are_drawn(draw_list: imgui.ImDrawList) -> None:
    camera = IsoCamera(4.0, 4.0, 0.0, 1.0, zoom_level=5)
    lines = [line_to(1.0), line_to(6.0)]
    clip = ((0.0, 0.0), (1280.0, 800.0))

    draw_glints(draw_list, camera, (640.0, 400.0), clip, Runs.of(lines), 0.5)
    drawn = draw_list.vtx_buffer.size()
    draw_glints(draw_list, camera, (9640.0, 400.0), clip, Runs.of(lines), 0.5)

    assert drawn > 0
    assert draw_list.vtx_buffer.size() == drawn


def test_lines_are_thinner_the_further_out_the_map_is_zoomed() -> None:
    widths = [line_width(width) for width in ZOOM_CELL_WIDTHS]

    assert widths == sorted(widths)
    assert widths[0] < widths[-1]


@pytest.fixture
def draw_list(monkeypatch: pytest.MonkeyPatch) -> Iterator[imgui.ImDrawList]:
    monkeypatch.setattr(hello_imgui, "create_texture_gpu_from_rgba_data", lambda _: FakeTexture())
    with gui_context():
        imgui.new_frame()
        yield imgui.get_background_draw_list()
        imgui.render()


def test_without_the_graphics_card_every_line_is_drawn_plain(draw_list: imgui.ImDrawList) -> None:
    camera = IsoCamera(0.0, 0.0, 0.0, 1.0, zoom_level=5)
    draw_supply_lines(draw_list, camera, (640.0, 400.0), [line_to(1.0)], 0.7)
    one = draw_list.vtx_buffer.size()

    draw_supply_lines(draw_list, camera, (640.0, 400.0), [line_to(1.0)], 0.7)

    assert draw_list.vtx_buffer.size() == 2 * one > 0


@pytest.mark.parametrize("zoom", range(len(ZOOM_CELL_WIDTHS)))
def test_the_goods_of_a_line_show_once_its_cells_are_wide_enough(
    draw_list: imgui.ImDrawList, zoom: int
) -> None:
    camera = IsoCamera(0.0, 0.0, 0.0, 1.0, zoom_level=zoom)
    line = line_to(1.0, Good.PLANKS, Good.WOOD_CHIPS)
    before = draw_list.vtx_buffer.size()

    draw_supply_goods(draw_list, camera, (640.0, 400.0), ((0.0, 0.0), (1280.0, 800.0)), [line])

    icons = (draw_list.vtx_buffer.size() - before) // 4
    assert icons == (2 if ZOOM_CELL_WIDTHS[zoom] >= LINE_GOODS_FROM else 0)


def test_goods_off_the_screen_are_not_drawn(draw_list: imgui.ImDrawList) -> None:
    camera = IsoCamera(0.0, 0.0, 0.0, 1.0, zoom_level=8)
    before = draw_list.vtx_buffer.size()

    draw_supply_goods(
        draw_list, camera, (640.0, 400.0), ((0.0, 0.0), (1280.0, 800.0)), [line_to(60.0)]
    )

    assert draw_list.vtx_buffer.size() == before


def test_without_opengl_there_is_no_shader_for_the_lines(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(supply_line_shader, "GL", None)

    shader = SupplyLineShader.make()

    assert shader is None


def test_the_lines_of_a_building_are_one_strip_parted_by_triangles_of_no_size() -> None:
    lines = [line_to(1.0), line_to(6.0)]

    corners = corners_of(lines)

    first, second = np.split(corners, 2)
    assert first[-1].tolist() == first[-2].tolist()
    assert second[0].tolist() == second[1].tolist()
    assert corners_of([]).shape == (0, corners.shape[1])


def test_lines_end_on_what_a_building_shows_over_its_foot() -> None:
    pixels = np.zeros((10, 6, 4), dtype=np.float32)
    pixels[4:9, 2:5, 3] = 1.0
    pixels[0, 5, 3] = 1.0
    sheet = SpriteSheet(["works"], [pixels], np.array([[3, 9]]))

    tall = sheet.over_anchor(0)

    assert tall == 5
