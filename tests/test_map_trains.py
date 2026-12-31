import math
import threading
from collections.abc import Iterator
from types import SimpleNamespace

import numpy as np
import pytest
from imgui_bundle import hello_imgui, imgui  # noqa: TID251
from screens import FakeTexture, gui_context

from builders import flat_map
from railroads.sim.constructions import Constructions, TrackWidth
from railroads.sim.game import Game
from railroads.sim.goods import Good
from railroads.sim.grids import HexGrid
from railroads.sim.trains import ENGINES, Car, Stop, Train
from railroads.ui import map_view
from railroads.ui.iso_camera import ZOOM_CELL_WIDTHS
from railroads.ui.map_overlays import NAME_LIFT
from railroads.ui.map_view import MapView
from railroads.ui.pixel import train_layer
from railroads.ui.pixel.lanes import BOGIES
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.relief import Elevation
from railroads.ui.pixel.track_art import BRIDGE_RISE, BridgeCover
from railroads.ui.pixel.train_layer import (
    BETWEEN,
    StoodOn,
    TrainLayer,
    _hidden_below,
    _in_order,
    _nearest,
    _Shown,
    _tilts,
    _turns,
)
from railroads.ui.pixel.trains import DETAIL, HEADINGS


@pytest.fixture
def context(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with gui_context():
        monkeypatch.setattr(
            hello_imgui, "create_texture_gpu_from_rgba_data", lambda _: FakeTexture()
        )
        yield


def railway_seen_in_pixel_art(width: TrackWidth = TrackWidth.SINGLE) -> MapView:
    game = Game(Constructions(flat_map(grid=HexGrid(rows=20, cols=24, km_per_cell=2.0))))
    game.finances.cash = 1_000_000.0
    for cell in ((10, 6), (10, 16)):
        game.build_station(cell)
    game.lay_track((10, 6), (10, 16), width)
    view = MapView(game)
    view.camera.zoom_level = 4
    view.look_at((10, 10))
    return view


def frame(view: MapView) -> None:
    imgui.get_io().delta_time = 1 / 60
    imgui.new_frame()
    imgui.set_next_window_pos((0, 0))
    imgui.set_next_window_size((1280, 800))
    imgui.begin("Railroads")
    view.gui()
    imgui.end()
    imgui.render()


def test_without_trains_the_pixel_map_makes_no_train_sheet_and_draws_no_flat_track(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = railway_seen_in_pixel_art()
    layers: list[object] = []
    flat_track: list[object] = []
    monkeypatch.setattr(
        map_view, "TrainLayer", lambda world: layers.append(world) or TrainLayer(world)
    )
    monkeypatch.setattr(map_view, "draw_track", lambda *args: flat_track.append(args))

    frame(view)

    assert layers == []
    assert flat_track == []


def test_the_pixel_map_draws_its_trains_from_the_train_sheet(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = railway_seen_in_pixel_art()
    train = view.railway.buy()
    assert train is not None
    train.stops = [Stop((10, 6)), Stop((10, 16))]
    drawn: list[object] = []
    monkeypatch.setattr(TrainLayer, "draw", lambda layer, _, railway, *__: drawn.append(railway))

    frame(view)

    assert drawn == [view.railway]


def test_the_ground_under_every_part_of_every_train_is_looked_up_in_one_go(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = railway_seen_in_pixel_art(TrackWidth.DOUBLE)
    for stops in ([Stop((10, 6)), Stop((10, 16))], [Stop((10, 16)), Stop((10, 6))]):
        train = view.railway.buy()
        assert train is not None
        train.stops = stops
    view.time_passed(0.1)
    view.time_passed(0.1)
    layer = TrainLayer(view.pixel_layer().world)
    looked: list[int] = []
    plain = Elevation.lift
    drawing = threading.get_ident()

    def counted(elevation: Elevation, x: object, y: object) -> object:
        if threading.get_ident() == drawing:  # map painters look heights up on their own threads
            looked.append(np.size(x))
        return plain(elevation, x, y)

    monkeypatch.setattr(Elevation, "lift", counted)
    imgui.new_frame()

    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))

    imgui.end_frame()
    parts = sum(len(layer._parts(train)) for train in view.railway.trains)
    assert looked == [2 * parts]


def test_a_layer_draws_up_front_only_the_looks_of_the_trains_it_is_given(context: None) -> None:
    view = railway_seen_in_pixel_art()
    train = view.railway.buy()
    assert train is not None

    layer = TrainLayer(view.pixel_layer().world, view.railway.trains)

    assert {look for look, _ in layer.sprites.places} == {look for look, _ in layer._parts(train)}


def test_the_sheet_goes_to_the_graphics_card_again_only_for_a_look_not_on_it(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = railway_seen_in_pixel_art()
    train = view.railway.buy()
    assert train is not None
    train.stops = [Stop((10, 6)), Stop((10, 16))]
    view.time_passed(0.1)
    layer = TrainLayer(view.pixel_layer().world, view.railway.trains)
    monkeypatch.setattr(train_layer, "PAGES_TIME", -1.0)
    uploads: list[int] = []
    monkeypatch.setattr(
        hello_imgui,
        "create_texture_gpu_from_rgba_data",
        lambda pixels: uploads.append(len(pixels)) or FakeTexture(),
    )

    def drawn() -> None:
        imgui.new_frame()
        layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))
        imgui.end_frame()

    drawn()
    drawn()
    train.cars = [Car(Good.COAL)]
    drawn()

    assert len(uploads) == 2
    generation = train.cars[0].built_as(ENGINES[train.engine])
    assert (Good.COAL, False, generation) in layer._sheet_looks


def test_no_zoom_on_any_screen_makes_a_train_texture_bigger_than_every_graphics_card_takes(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = railway_seen_in_pixel_art()
    train = view.railway.buy()
    assert train is not None
    train.stops = [Stop((10, 6)), Stop((10, 16))]
    view.time_passed(0.1)
    layer = TrainLayer(view.pixel_layer().world)
    sizes: list[int] = []
    monkeypatch.setattr(
        hello_imgui,
        "create_texture_gpu_from_rgba_data",
        lambda pixels: sizes.append(max(pixels.shape[:2])) or FakeTexture(),
    )
    io = imgui.get_io()

    for density in (1, 2):
        io.display_framebuffer_scale = imgui.ImVec2(density, density)
        for zoom in range(len(ZOOM_CELL_WIDTHS)):
            view.camera.zoom_level = zoom
            imgui.new_frame()
            layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))
            imgui.end_frame()

    assert sizes
    assert max(sizes) <= 4096


def test_up_close_only_the_looks_on_screen_are_blown_up(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = railway_seen_in_pixel_art()
    train = view.railway.buy()
    assert train is not None
    train.stops = [Stop((10, 6)), Stop((10, 16))]
    view.time_passed(0.1)
    view.camera.zoom_level = len(ZOOM_CELL_WIDTHS) - 1
    imgui.get_io().display_framebuffer_scale = imgui.ImVec2(2, 2)
    layer = TrainLayer(view.pixel_layer().world)
    monkeypatch.setattr(train_layer, "PAGES_TIME", 10.0)
    made: list[int] = []
    monkeypatch.setattr(
        hello_imgui,
        "create_texture_gpu_from_rgba_data",
        lambda pixels: made.append(pixels.nbytes) or FakeTexture(),
    )
    imgui.new_frame()

    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))

    imgui.end_frame()
    looks = {look for look, _ in layer._parts(train)}
    assert {look for look, _, _ in layer._pages} == looks
    assert len(made) == len(layer._pages)
    assert sum(made) < 64 * 1024 * 1024


def test_up_close_a_train_far_off_the_screen_is_not_drawn(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    game = Game(Constructions(flat_map(grid=HexGrid(rows=20, cols=44, km_per_cell=2.0))))
    game.finances.cash = 1_000_000.0
    for cell in ((10, 4), (10, 38)):
        game.build_station(cell)
    game.lay_track((10, 4), (10, 38))
    view = MapView(game)
    near, far = view.railway.buy(), view.railway.buy()
    assert near is not None
    assert far is not None
    near.engine = far.engine = "f7"
    near.stops = [Stop((10, 4)), Stop((10, 38))]
    far.stops = [Stop((10, 38)), Stop((10, 4))]
    view.time_passed(0.06)
    view.camera.zoom_level = len(ZOOM_CELL_WIDTHS) - 1
    view.look_at((10, 5))
    layer = TrainLayer(view.pixel_layer().world)
    parted: list[str] = []
    parts = TrainLayer._parts
    monkeypatch.setattr(
        TrainLayer, "_parts", staticmethod(lambda train: parted.append(train.name) or parts(train))
    )
    imgui.new_frame()

    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))

    imgui.end_frame()
    assert parted == [near.name]


def train_up_close() -> tuple[MapView, Train]:
    view = railway_seen_in_pixel_art()
    train = view.railway.buy()
    assert train is not None
    train.stops = [Stop((10, 6)), Stop((10, 16))]
    view.time_passed(0.2)
    view.camera.zoom_level = len(ZOOM_CELL_WIDTHS) - 1
    imgui.get_io().display_framebuffer_scale = imgui.ImVec2(2, 2)
    return view, train


def test_up_close_the_pictures_are_drawn_as_many_times_as_fine_as_the_sheet(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view, train = train_up_close()
    layer = TrainLayer(view.pixel_layer().world)
    monkeypatch.setattr(train_layer, "PAGES_TIME", 10.0)
    imgui.new_frame()

    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))

    imgui.end_frame()
    look, _ = layer._parts(train)[0]
    times = view.camera.pixel_scale * 2 // DETAIL
    _, _, width, _, _, _ = layer.sprites.places[(look, 0)]
    _, _, fine_width, _, _, _ = layer._pages[(look, times, 0)].spots[0]
    assert 0.6 * times * width < fine_width < times * width


def test_up_close_a_car_in_a_new_look_waits_out_of_sight_until_it_has_a_fine_picture(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view, train = train_up_close()
    layer = TrainLayer(view.pixel_layer().world)
    drawn: list[int] = []
    pictures = TrainLayer._pictures

    def counted(self: TrainLayer, *args: object) -> object:
        found = pictures(self, *args)  # type: ignore[arg-type]
        drawn.append(len(found))
        return found

    monkeypatch.setattr(TrainLayer, "_pictures", counted)

    def draw(pages_time: float) -> None:
        monkeypatch.setattr(train_layer, "PAGES_TIME", pages_time)
        imgui.new_frame()
        layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))
        imgui.end_frame()

    draw(600.0)
    first = layer._parts(train)[0][0]
    for key in [key for key in layer._pages if key[0] == first]:
        del layer._pages[key]

    draw(-1.0)
    draw(600.0)

    assert drawn[1] == drawn[0] - 1
    assert drawn[2] == drawn[0]


def test_up_close_a_train_waits_out_of_sight_until_all_its_fine_pictures_are_drawn(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view, train = train_up_close()
    layer = TrainLayer(view.pixel_layer().world)
    monkeypatch.setattr(train_layer, "PAGES_TIME", -1.0)
    imgui.new_frame()
    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))
    imgui.end_frame()
    appeared_in_no_time = train.name in layer._appeared
    monkeypatch.setattr(train_layer, "PAGES_TIME", 600.0)
    imgui.new_frame()

    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))

    imgui.end_frame()
    assert not appeared_in_no_time
    assert layer._sheet is None
    assert train.name in layer._appeared
    firsts = {look for look, _, between in layer._pages if not between}
    assert firsts == {look for look, _ in layer._parts(train)}


class Clock:
    def __init__(self, step: float) -> None:
        self.now, self.step = 0.0, step

    def perf_counter(self) -> float:
        self.now += self.step
        return self.now


def test_up_close_a_page_is_drawn_a_few_pictures_a_frame(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view, train = train_up_close()
    layer = TrainLayer(view.pixel_layer().world)
    monkeypatch.setattr(train_layer, "time", Clock(train_layer.PAGES_TIME / 3))
    looks = {look for look, _ in layer._parts(train)}

    def frame() -> None:
        imgui.new_frame()
        layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))
        imgui.end_frame()

    frame()
    after_one = len(layer._pages), sum(len(done) for done in layer._painting.values())
    for _ in range(BETWEEN * HEADINGS * len(looks)):
        frame()
    times = view.camera.pixel_scale * 2 // DETAIL

    assert after_one[0] == 0
    assert 0 < after_one[1] < HEADINGS
    assert set(layer._pages) == {(look, times, k) for look in looks for k in range(BETWEEN)}
    assert not layer._painting


def test_up_close_the_headings_between_are_drawn_only_once_every_look_shown_has_its_first_page(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view, train = train_up_close()
    layer = TrainLayer(view.pixel_layer().world)
    monkeypatch.setattr(train_layer, "time", Clock(train_layer.PAGES_TIME / 3))
    looks = {look for look, _ in layer._parts(train)}
    drawn: list[tuple[object, int, int]] = []
    plain = TrainLayer._made_page
    monkeypatch.setattr(
        TrainLayer,
        "_made_page",
        lambda layer, key, *page: drawn.append(key) or plain(layer, key, *page),
    )

    for _ in range(BETWEEN * HEADINGS * len(looks)):
        imgui.new_frame()
        layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))
        imgui.end_frame()

    between = [bool(key[2]) for key in drawn]
    assert between == sorted(between)
    assert between.count(True) == (BETWEEN - 1) * len(looks)


def test_up_close_the_headings_between_are_not_drawn_past_the_pages_budget(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view, _ = train_up_close()
    layer = TrainLayer(view.pixel_layer().world)
    monkeypatch.setattr(train_layer, "PAGES_TIME", 10.0)
    monkeypatch.setattr(train_layer, "PAGES_BUDGET", 1)

    for _ in range(3):
        imgui.new_frame()
        layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))
        imgui.end_frame()

    assert layer._pages
    assert not any(between for _, _, between in layer._pages)


def test_up_close_the_pages_of_a_zoom_left_are_kept_for_coming_back_to_it(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view, train = train_up_close()
    layer = TrainLayer(view.pixel_layer().world)
    monkeypatch.setattr(train_layer, "PAGES_TIME", 10.0)
    first = view.camera.pixel_scale * 2 // DETAIL
    imgui.new_frame()
    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))
    imgui.end_frame()
    view.camera.zoom_level -= 1

    imgui.new_frame()
    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))
    imgui.end_frame()

    look, _ = layer._parts(train)[0]
    assert (look, first, 0) in layer._pages


def test_zoomed_out_past_the_pixel_art_trains_still_show_their_pictures(context: None) -> None:
    view, _ = train_up_close()
    layer = TrainLayer(view.pixel_layer().world)
    while view.camera.pixel_scale:
        view.camera.zoom_level -= 1
    imgui.new_frame()

    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))

    imgui.end_frame()
    assert layer._sheet is not None


def test_a_part_on_track_climbing_ahead_of_it_leans_up_towards_its_front() -> None:
    runs, climbs = np.array([[20.0], [0.0]]), np.array([2.0])

    (lean,), (stretch,) = _tilts(runs, climbs)

    assert lean * 10.0 == pytest.approx(-1.0)
    assert stretch == pytest.approx(1.0)


def test_a_part_on_level_track_is_drawn_as_it_is() -> None:
    lean, stretch = _tilts(np.array([[20.0], [0.0]]), np.array([0.0]))

    assert lean.tolist() == [0.0]
    assert stretch.tolist() == [1.0]


def test_a_part_climbing_up_the_screen_is_drawn_longer_along_it_not_turned() -> None:
    (lean,), (stretch,) = _tilts(np.array([[0.0], [-20.0]]), np.array([2.0]))

    assert lean == pytest.approx(0.0)
    assert stretch > 1.0


PROJECTION = PixelProjection.of(HexGrid(rows=20, cols=24, km_per_cell=2.0), 0.0, 1.0)
HALF = 0.15


def standing(
    parts: list[tuple[Train, tuple[float, float], float, float]], lift: float = 0.0
) -> _Shown:
    """Parts of trains standing on the map, each of its train with its middle there, running a
    heading in degrees and so many art pixels over the ground, which rises `lift` art pixels for
    each cell east."""
    world = SimpleNamespace(projection=PROJECTION, rail_lifts=lambda x, _: np.asarray(x) * lift)
    ends = []
    for way in (BOGIES * HALF, -BOGIES * HALF):
        points = [
            (x + math.cos(math.radians(a)) * way, y + math.sin(math.radians(a)) * way, rise)
            for _, (x, y), a, rise in parts
        ]
        ends.append(np.array(points).T)
    trains = [train for train, *_ in parts]
    count = len(parts)
    return _Shown.of(
        world, trains, [None] * count, [False] * count, np.full(count, HALF), *ends, {}, {}
    )


def drawn_order(shown: _Shown) -> list[int]:
    """The order the parts are drawn in, the picture of each 14 art pixels wide and 8 high."""
    x, y = shown.middles[0], shown.middles[1] - shown.rises
    boxes = np.stack([x - 7.0, y - 5.0, x + 7.0, y + 3.0])
    return _in_order(shown, boxes, PROJECTION.matrix)


def test_a_part_on_a_hillside_climbs_with_the_ground() -> None:
    shown = standing([(Train("Climbing"), (5.0, 5.0), 0.0, 0.0)], lift=10.0)

    assert shown.climbs.tolist() == pytest.approx([10.0 * 2 * BOGIES * HALF])


def test_of_two_trains_side_by_side_the_one_on_the_nearer_track_is_drawn_over_the_other() -> None:
    near, far = Train("Near"), Train("Far")
    way = math.radians(30.0)
    right = (-math.sin(way) * 0.075, math.cos(way) * 0.075)
    along = [(5.0 + math.cos(way) * k * 0.3, 5.0 + math.sin(way) * k * 0.3) for k in range(4)]
    parts = [(far, (x, y), 30.0, 0.0) for x, y in along]
    parts += [(near, (x + right[0] - 0.1, y + right[1] - 0.06), 30.0, 0.0) for x, y in along]

    order = drawn_order(standing(parts))

    over = {index: order.index(index) for index in range(len(parts))}
    assert over[4] > over[0]
    assert all(over[4 + k] > over[k] and over[4 + k] > over[k - 1] for k in range(1, 4))


def test_the_cars_of_a_train_winding_down_the_screen_are_drawn_each_over_the_one_above_it() -> None:
    train, other = Train("Winding"), Train("Beside")
    parts = [
        (train, (5.0, 5.0), 60.0, 0.0),
        (train, (5.08, 5.28), 90.0, 0.0),
        (train, (5.0, 5.56), 120.0, 0.0),
        (train, (4.92, 5.84), 90.0, 0.0),
        (other, (5.1, 5.84), 90.0, 0.0),
    ]

    order = drawn_order(standing(parts))

    assert [index for index in order if index < 4] == [0, 1, 2, 3]


def test_a_train_on_a_bridge_is_drawn_over_the_one_passing_right_under_it() -> None:
    over, under = Train("Over"), Train("Under")
    parts = [(over, (5.0, 5.0), 90.0, BRIDGE_RISE), (under, (5.0, 5.04), 0.0, 0.0)]
    shown = standing(parts)
    boxes = np.array([[150.0] * 2, [60.0] * 2, [170.0] * 2, [90.0] * 2])

    order = _in_order(shown, boxes, PROJECTION.matrix)

    assert order == [1, 0]


def test_a_car_coming_down_off_a_bridge_is_drawn_over_the_one_still_up_on_it() -> None:
    train = Train("Coming down")
    parts = [(train, (5.0, 5.3), 90.0, 1.0), (train, (5.0, 5.0), 90.0, BRIDGE_RISE)]

    order = drawn_order(standing(parts))

    assert order == [1, 0]


def test_a_part_shows_the_picture_running_closest_to_its_way_of_those_its_look_is_drawn_at() -> (
    None
):
    step = 2 * math.pi / HEADINGS
    headings = np.array([4.3 * step, 4.3 * step])
    drawn = np.array([[True] * BETWEEN, [True] + [False] * (BETWEEN - 1)])

    index, between, turned_by = _nearest(headings, drawn)

    assert list(zip(index.tolist(), between.tolist(), strict=True)) == [(4, 1), (4, 0)]
    assert turned_by.tolist() == pytest.approx([(4.3 - 4 - 1 / BETWEEN) * step, 0.3 * step])


@pytest.mark.parametrize("degrees", [0.0, 35.0, 60.0, 90.0, 145.0, 270.0])
def test_a_picture_turned_the_rest_of_the_way_keeps_a_cars_ends_on_the_rails(
    degrees: float,
) -> None:
    by = math.pi / HEADINGS / BETWEEN
    heading = np.array([math.radians(degrees)])
    matrix = PROJECTION.matrix
    was = matrix @ (math.cos(heading[0] - by) * HALF, math.sin(heading[0] - by) * HALF)
    end = matrix @ (math.cos(heading[0]) * HALF, math.sin(heading[0]) * HALF)

    turn = _turns(matrix, heading, np.array([by]), np.array([HALF]))[..., 0]

    moved = turn[:2] @ was + turn[2]
    assert math.dist(moved, end) < min(0.12, math.dist(was, end))


def test_ground_rising_in_front_of_a_part_hides_it_below_the_ridge() -> None:
    rows = np.arange(1, 65, dtype=np.float64)
    reach = -rows.copy()
    reach[9] = 20.0

    hidden_below = _hidden_below((100.0, reach), 90.0, 95.0, 1.0)

    assert hidden_below == 80.0


def test_level_ground_in_front_of_a_part_hides_nothing() -> None:
    reach = -np.arange(1, 65, dtype=np.float64)

    hidden_below = _hidden_below((100.0, reach), 90.0, 95.0, 1.0)

    assert hidden_below is None


def test_the_near_sides_of_bridges_are_drawn_over_trains_on_the_rails_and_under_maglevs(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = railway_seen_in_pixel_art()
    layer = TrainLayer(view.pixel_layer().world)
    order: list[str] = []

    def part(name: str, guided: bool) -> SimpleNamespace:
        place = SimpleNamespace(rise=BRIDGE_RISE, cell=(10, 8))
        return SimpleNamespace(
            guided=guided,
            box=(0, 0, 1, 1),
            place=place,
            portal=None,
            draw=lambda _: order.append(name),
        )

    parts = [part("train", False), part("maglev", True)]
    monkeypatch.setattr(layer, "_pictures", lambda *_: parts)
    monkeypatch.setattr(layer._before, "draw_over", lambda *_: None)
    imgui.new_frame()

    layer.draw(
        imgui.get_foreground_draw_list(),
        view.railway,
        view.camera,
        (640.0, 400.0),
        lambda _: order.append("near sides"),
    )

    imgui.end_frame()
    assert order == ["train", "near sides", "maglev"]


@pytest.mark.parametrize(
    ("left", "rise", "order"),
    [
        (12.0, 0.0, ["over", "under", "deck", "over"]),
        (30.0, 0.0, ["over", "under"]),
        (12.0, 2.0, ["over", "under"]),
    ],
    ids=["half out from under it", "past it", "climbing to it"],
)
def test_a_flyover_hides_trains_on_the_ground_under_any_of_its_deck_but_not_those_on_it(
    context: None, monkeypatch: pytest.MonkeyPatch, left: float, rise: float, order: list[str]
) -> None:
    view = railway_seen_in_pixel_art()
    layer = TrainLayer(view.pixel_layer().world)
    drawn: list[str] = []

    def part(name: str, box: tuple[float, ...], rise: float) -> SimpleNamespace:
        place = SimpleNamespace(rise=rise, cell=(10, 8))
        level = SimpleNamespace(seen_from=lambda *_: StoodOn(50.0, 0.0, 0.0, 100.0))
        return SimpleNamespace(
            guided=False,
            box=box,
            place=place,
            stood_on=level,
            portal=None,
            draw=lambda _: drawn.append(name),
        )

    deck = np.array([[[-15.0, 0.0], [15.0, 0.0], [15.0, 100.0], [-15.0, 100.0]]])
    cover = BridgeCover(deck, [(0.0, 0.0), (0.0, 100.0)], 15.0)
    parts = [
        part("over", (-5.0, 30.0, 14.0, 60.0), BRIDGE_RISE),
        part("under", (left, 40.0, left + 20.0, 55.0), rise),
    ]
    monkeypatch.setattr(layer, "_pictures", lambda *_: parts)
    monkeypatch.setattr(layer, "_flyovers", lambda _: {(10, 8): [object()]})
    monkeypatch.setattr(layer, "_decked", lambda *_: cover)
    monkeypatch.setattr(layer._before, "draw_over", lambda *_: None)
    middle = layer.world.projection.to_pixels(view.camera.center_x, view.camera.center_y)
    scale = view.camera.pixel_scale
    center = tuple(float(v) * scale for v in middle)
    imgui.new_frame()

    layer.draw(
        imgui.get_foreground_draw_list(),
        view.railway,
        view.camera,
        center,
        again=lambda *_: drawn.append("deck"),
    )

    imgui.end_frame()
    assert drawn == order


def right_click(view: MapView, x: float, y: float) -> None:
    io = imgui.get_io()
    for pressed in (None, True, False):
        io.add_mouse_pos_event(x, y)
        if pressed is not None:
            io.add_mouse_button_event(imgui.MouseButton_.right.value, pressed)
        frame(view)


def on_screen(view: MapView, cell: tuple[int, int]) -> tuple[float, float]:
    (left, top), (right, bottom) = view._map_rect
    middle = (left + right) / 2, (top + bottom) / 2
    x, y = view._marks_camera().to_screen(*view.tile_map.grid.center(*cell), middle)
    return float(x), float(y)


def test_a_right_click_on_a_stations_name_or_the_top_of_its_roof_opens_it(context: None) -> None:
    view = railway_seen_in_pixel_art()
    station = (10, 6)
    view.railway.levels[station] = 5
    for _ in range(3):
        frame(view)
    x, y = on_screen(view, station)
    world = view.pixel_layer().world
    px, py = world.projection.to_pixels(*view.tile_map.grid.center(*station))
    roof = next(up for up in range(60, 0, -1) if world.station_at(float(px), float(py) - up))
    scale = view.camera.pixel_scale
    tag = view.camera.cell_width * NAME_LIFT + 8
    opened = []

    for up in (tag, roof * scale - 1):
        right_click(view, x, y - up)
        opened.append(view.station_window.station)
        view.close_windows()
        frame(view)

    assert opened == [station, station]


def test_a_click_beside_a_station_takes_the_cell_beside_it(context: None) -> None:
    view = railway_seen_in_pixel_art()
    beside = (14, 6)
    for _ in range(2):
        frame(view)

    right_click(view, *on_screen(view, beside))

    assert view.selected == beside
    assert view.station_window.station is None
