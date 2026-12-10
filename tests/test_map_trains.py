from collections.abc import Iterator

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
from railroads.ui.map_view import MapView
from railroads.ui.pixel import signal_layer, train_layer
from railroads.ui.pixel.relief import Elevation
from railroads.ui.pixel.signal_layer import SignalLayer
from railroads.ui.pixel.train_layer import (
    TrainLayer,
    _hidden_below,
    _on_track,
    _tilted,
    _tilts,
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


def test_the_ground_under_every_trains_smoke_is_looked_up_in_one_go(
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

    def counted(elevation: Elevation, x: object, y: object) -> object:
        looked.append(np.size(x))
        return plain(elevation, x, y)

    monkeypatch.setattr(Elevation, "lift", counted)
    imgui.new_frame()

    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))

    imgui.end_frame()
    assert len(looked) == 2
    assert looked[1] == 2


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
    assert len(made) == len(looks)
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
    near.engine = far.engine = "mixed_diesel"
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
    view.time_passed(0.1)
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
    _, _, fine_width, _, _, _ = layer._pages[(look, times)].spots[0]
    assert (times - 1.5) * width < fine_width < (times + 0.5) * width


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
    assert len(layer._pages) == len({look for look, _ in layer._parts(train)})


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
    after_one = len(layer._pages), sum(len(done) for _, done in layer._painting.values())
    for _ in range(HEADINGS * len(looks)):
        frame()
    times = view.camera.pixel_scale * 2 // DETAIL

    assert after_one[0] == 0
    assert 0 < after_one[1] < HEADINGS
    assert set(layer._pages) == {(look, times) for look in looks}
    assert not layer._painting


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
    assert (look, first) in layer._pages


def test_zoomed_out_past_the_pixel_art_trains_still_show_their_pictures(context: None) -> None:
    view, _ = train_up_close()
    layer = TrainLayer(view.pixel_layer().world)
    while view.camera.pixel_scale:
        view.camera.zoom_level -= 1
    imgui.new_frame()

    layer.draw(imgui.get_foreground_draw_list(), view.railway, view.camera, (640.0, 400.0))

    imgui.end_frame()
    assert layer._sheet is not None


def test_signals_show_clear_on_free_track_and_danger_behind_a_train(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = railway_seen_in_pixel_art()
    view.camera.zoom_level = len(ZOOM_CELL_WIDTHS) - 1
    view.look_at((10, 7))
    layer = SignalLayer(view.pixel_layer().world)
    lamps: list[tuple[float, float, float]] = []
    monkeypatch.setattr(signal_layer, "_glow", lambda _, __, ___, color: lamps.append(color))

    def drawn() -> list[tuple[float, float, float]]:
        lamps.clear()
        imgui.get_io().delta_time = 1.0
        imgui.new_frame()
        for near in (False, True):
            layer.draw(
                imgui.get_foreground_draw_list(), view.railway, view.camera, (640, 400), near
            )
        imgui.end_frame()
        return list(lamps)

    before = drawn()
    train = view.railway.buy()
    assert train is not None
    train.stops = [Stop((10, 6)), Stop((10, 16))]
    while train.along < 1.5:
        view.railway.run(1e-3)

    after = drawn()

    assert before and all(color == pytest.approx(signal_layer.GREEN) for color in before)
    assert any(color == pytest.approx(signal_layer.RED) for color in after)


def test_a_part_on_track_climbing_ahead_of_it_leans_up_towards_its_front() -> None:
    ends = [((0.05, 0.0), (-0.05, 0.0), 2.0)]

    (tilt,) = _tilts(ends, np.array([10.0, -10.0]), np.array([0.0, 0.0]), np.zeros(2))

    assert tilt is not None
    front, back = _tilted(tilt, 0.0, 0.0, 10.0, 0.0), _tilted(tilt, 0.0, 0.0, -10.0, 0.0)
    assert front[1] < 0.0 < back[1]


def test_a_part_on_level_track_is_drawn_as_it_is() -> None:
    ends = [((0.05, 0.0), (-0.05, 0.0), 0.0)]

    tilts = _tilts(ends, np.array([10.0, -10.0]), np.array([0.0, 0.0]), np.zeros(2))

    assert tilts == [None]


def test_a_part_on_a_hillside_leans_with_the_ground() -> None:
    ends = [((0.05, 0.0), (-0.05, 0.0), 0.0)]

    (tilt,) = _tilts(ends, np.array([10.0, -10.0]), np.array([0.0, 0.0]), np.array([3.0, 0.0]))

    assert tilt is not None
    assert _tilted(tilt, 0.0, 0.0, 10.0, 0.0)[1] < 0.0


def test_a_part_on_a_slope_slanting_across_the_screen_keeps_its_width() -> None:
    ends = [((0.05, 0.05), (-0.05, -0.05), 4.0)]

    (tilt,) = _tilts(ends, np.array([10.0, -10.0]), np.array([10.0, -10.0]), np.zeros(2))

    assert tilt is not None
    left, right = _tilted(tilt, 0.0, 0.0, -10.0, 10.0), _tilted(tilt, 0.0, 0.0, 10.0, -10.0)
    assert (left[0], right[0]) == pytest.approx((-10.0, 10.0))


def test_a_part_climbing_up_the_screen_is_drawn_longer_along_it_not_turned() -> None:
    ends = [((0.0, 0.05), (0.0, -0.05), 2.0)]

    (tilt,) = _tilts(ends, np.array([0.0, 0.0]), np.array([-10.0, 10.0]), np.zeros(2))

    assert tilt is not None
    a, b, c, d = tilt
    assert (a, b, c) == pytest.approx((1.0, 0.0, 0.0))
    assert d > 1.0


CAME_IN = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]


def coming_out(path: list[tuple[float, float]], cleared: float = 5.0) -> Train:
    train = Train("Leaving", path=path, along=0.3, came_by=(CAME_IN, 2.0))
    train.cleared = cleared
    return train


def test_a_train_coming_out_of_a_stop_the_way_it_came_has_its_cars_on_the_way_it_came_by() -> None:
    train = coming_out([(2.0, 0.0), (3.0, 0.0), (4.0, 0.0)])

    track = _on_track(train, 1.0)

    assert track == (CAME_IN, pytest.approx(1.3))


def test_a_train_turning_back_in_a_stop_keeps_its_cars_inside_it() -> None:
    train = coming_out([(2.0, 0.0), (1.0, 0.0), (0.0, 0.0)])

    track = _on_track(train, 1.0)

    assert track is None


def test_a_train_waiting_for_its_way_out_of_a_stop_keeps_its_cars_inside_it() -> None:
    train = coming_out([(2.0, 0.0), (3.0, 0.0), (4.0, 0.0)], cleared=0.0)

    track = _on_track(train, 1.0)

    assert track is None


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


def side_by_side(owner: int, middle: tuple[float, float]) -> train_layer._Picture:
    x, y = middle
    return train_layer._Picture(
        order=(False, False, y, 0.0),
        ref=None,
        box=(x - 100.0, y - 40.0, x + 100.0, y + 20.0),
        uv=(0.0, 0.0, 1.0, 1.0),
        color=0,
        middle=middle,
        tilt=None,
        clips=(),
        slant=0.5,
        owner=owner,
        point=(0.0, 0.0),
    )


def test_of_two_trains_side_by_side_the_one_on_the_nearer_track_is_drawn_over_the_other() -> None:
    near = side_by_side(1, (300.0, 300.0))
    far = side_by_side(2, (360.0, 320.0))

    strips = train_layer._strips([near, far], 40.0)

    drawn = [(picture.owner, (left + right) // 80.0) for picture, (left, right) in strips]
    both = {column for owner, column in drawn if owner == 1} & {
        column for owner, column in drawn if owner == 2
    }
    assert both
    assert all(drawn.index((1, column)) > drawn.index((2, column)) for column in both)
