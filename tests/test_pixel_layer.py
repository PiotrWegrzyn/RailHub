import math
import time
from types import SimpleNamespace

import numpy as np
import pytest
from imgui_bundle import hello_imgui, imgui
from screens import FakeTexture, world_over_mountains
from test_pixel_world import chunk_of, track_chunk

from railroads.sim.constructions import Track
from railroads.sim.grids import SquareGrid
from railroads.ui.pixel import layer as layer_module
from railroads.ui.pixel.gl_util import NearSides
from railroads.ui.pixel.layer import (
    SETTLE_S,
    Parts,
    PixelLayer,
    blown_up,
    middle_out,
    part_boxes,
    taken,
    within,
)
from railroads.ui.pixel.projection import CHUNK, ChunkPlacement, PixelProjection
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.track_art import no_track


@pytest.fixture(autouse=True)
def no_graphics_card(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hello_imgui, "create_texture_gpu_from_rgba_data", lambda _: FakeTexture())


def drawn_now(layer: PixelLayer, drawn: tuple[int, int, int]) -> None:
    layer._ask(drawn, 0.0)
    layer._painter.work_once(0.0)
    layer.take_drawn()


def test_a_chunk_asked_for_is_drawn_and_kept_once_taken() -> None:
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    layer._ask((*mountains, 2), 0.0)
    layer._painter.work_once(0.0)

    taken = layer.take_drawn()

    assert taken == {mountains}
    assert np.array_equal(layer._chunks[(*mountains, 2)], world.render(*mountains, 2))


def taken_within(layer: PixelLayer, seconds: float = 30) -> set:
    deadline = time.perf_counter() + seconds
    taken: set = set()
    while not taken and time.perf_counter() < deadline:
        time.sleep(0.01)
        taken = layer.take_drawn()
    return taken


def test_raised_chunks_are_drawn_again_finely() -> None:
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=True)
    layer._ask((*mountains, 2), time.perf_counter())
    taken_within(layer)
    layer._refine((*mountains, 2), time.perf_counter())

    taken = taken_within(layer)

    assert taken == {mountains}
    assert np.array_equal(layer._chunks[(*mountains, 2)], world.render(*mountains, 2, True))


def test_a_chunk_drawn_finely_and_let_go_is_drawn_finely_again_when_it_comes_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    world, mountains, plains = world_over_mountains()
    layer = PixelLayer(world, threads=True)
    drawn = (*mountains, 2)
    layer._ask(drawn, time.perf_counter())
    taken_within(layer)
    layer._refine(drawn, time.perf_counter())
    taken_within(layer)
    monkeypatch.setattr(layer_module, "CHUNK_BUDGET", layer._chunks[drawn].nbytes)
    layer._ask((*plains, 2), time.perf_counter())
    taken_within(layer)
    layer._ask(drawn, time.perf_counter())
    taken_within(layer)

    layer._refine(drawn, time.perf_counter())
    taken = taken_within(layer)

    assert taken == {mountains}
    assert np.array_equal(layer._chunks[drawn], world.render(*drawn, True))


def test_without_threads_raised_chunks_are_not_drawn_again_finely() -> None:
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    drawn_now(layer, (*mountains, 2))

    layer._refine((*mountains, 2), 0.0)

    assert layer._painter.waiting() == 0


def test_without_threads_chunks_wait_while_the_mouse_moves() -> None:
    world, _, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    camera = SimpleNamespace(center_x=4.0, center_y=6.0, pixel_scale=2)
    layer._moved(camera, 10.0, (100.0, 200.0))

    settled = layer._moved(camera, 10.0 + SETTLE_S * 2, (100.0, 200.0))
    pointed = layer._moved(camera, 10.0 + SETTLE_S * 2, (101.0, 200.0))

    assert not settled
    assert pointed


def test_a_drawing_asked_for_before_a_change_is_thrown_away() -> None:
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    layer._ask((*mountains, 2), 0.0)

    layer.refresh({mountains})
    layer._painter.work_once(0.0)
    taken = layer.take_drawn()

    assert taken == set()
    assert (*mountains, 2) not in layer._chunks


def test_with_threads_a_chunk_asked_for_is_drawn_in_the_background() -> None:
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=True)
    layer._ask((*mountains, 2), time.perf_counter())

    taken = taken_within(layer)

    assert taken == {mountains}


def test_without_threads_new_chunks_wait_until_the_view_has_stood_still() -> None:
    world, _, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    camera = SimpleNamespace(center_x=4.0, center_y=6.0, pixel_scale=2)
    layer._moved(camera, 10.0)

    moving = layer._moved(camera, 10.0 + SETTLE_S / 2)
    settled = layer._moved(camera, 10.0 + SETTLE_S * 2)
    camera.center_x += 1
    moved_again = layer._moved(camera, 10.0 + SETTLE_S * 2)

    assert moving
    assert not settled
    assert moved_again


def test_with_threads_new_chunks_never_wait_for_the_view_to_stand_still() -> None:
    world, _, _ = world_over_mountains()
    layer = PixelLayer(world, threads=True)
    camera = SimpleNamespace(center_x=4.0, center_y=6.0, pixel_scale=2)

    moving = layer._moved(camera, 10.0)

    assert not moving


def test_chunks_nearest_the_middle_of_the_view_come_first() -> None:
    projection = PixelProjection.of(SquareGrid(rows=200, cols=200, km_per_cell=2.0), 0.0, 1.0)
    clip = ((0.0, 0.0), (1280.0, 800.0))
    placement = ChunkPlacement.of(projection, (3000.0, 2000.0), 1, (640.0, 400.0), clip)

    order = middle_out(placement, (640.0, 400.0))

    rects = [placement.screen_rect(chunk) for chunk in order]
    off = [
        ((left + right) / 2 - 640) ** 2 + ((top + bottom) / 2 - 400) ** 2
        for (left, top), (right, bottom) in rects
    ]
    assert sorted(order) == sorted(placement.chunks)
    assert order[0] == (3000 // CHUNK, 2000 // CHUNK)
    assert off == sorted(off)


def test_textures_repeat_pixels_into_squares_and_skip_the_copy_at_screen_scale() -> None:
    pixels = np.arange(2 * 3 * 4, dtype=np.uint8).reshape(2, 3, 4)

    doubled, same = blown_up(pixels, 2), blown_up(pixels, 1)

    assert doubled.shape == (4, 6, 4)
    assert np.array_equal(doubled[::2, ::2], pixels)
    assert np.array_equal(doubled[1::2, 1::2], pixels)
    assert same is pixels


class Standing:
    def __init__(self) -> None:
        self.asked: list[tuple] = []
        self.parts: list[tuple] = []

    def __call__(self, chunk, scale, k, scenery, track, ground=None, parts=()) -> list:
        self.asked.append((chunk, scale, k, scenery, track, ground))
        self.parts.append(parts)
        return [FakeTexture() for _ in parts or [None]]


def test_where_the_graphics_card_stands_chunks_one_without_track_near_is_made_at_once() -> None:
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    layer.stand = stand = Standing()

    layer._ask((*mountains, 8), 0.0)
    layer._upload(mountains, 8, 4)

    [(chunk, scale, k, scenery, track, ground)] = stand.asked
    assert (chunk, scale, k, ground) == (mountains, 8, 4, None)
    assert scenery is world.scenery_in(*mountains)
    np.testing.assert_array_equal(track, no_track())
    assert not layer._painter.waiting()


def test_where_the_graphics_card_stands_chunks_their_track_is_laid_out_away_from_the_frames() -> (
    None
):
    world, _ = track_chunk(SpriteSheet.load(), [Track((10, 3), (0, 6))])
    chunk = chunk_of(world, (10, 3))
    layer = PixelLayer(world, threads=False)
    layer.stand = stand = Standing()

    drawn_now(layer, (*chunk, 6))
    layer._upload(chunk, 6, 2)

    [(_, _, _, _, track, _)] = stand.asked
    np.testing.assert_array_equal(track, world.track_shapes(*chunk, 6))


def test_where_the_graphics_card_stands_chunks_raised_ground_drawn_finely_goes_under_them() -> None:
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=True)
    layer.stand = stand = Standing()
    layer._ask((*mountains, 4), time.perf_counter())
    layer._refine((*mountains, 2), time.perf_counter(), (*mountains, 4))

    taken_within(layer)
    layer._upload(mountains, 4, 2)

    ground = stand.asked[-1][5]
    np.testing.assert_array_equal(
        ground, world.render(*mountains, 2, fine_relief=True, standing=False)
    )


def test_zooming_in_shows_a_chunks_last_picture_until_it_is_drawn_for_the_new_zoom() -> None:
    gui = imgui.create_context()
    io = imgui.get_io()
    io.display_size = imgui.ImVec2(1280, 800)
    io.backend_flags |= imgui.BackendFlags_.renderer_has_textures.value
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    center = world.projection.to_plane(*((np.array(mountains) + 0.5) * CHUNK))
    camera = SimpleNamespace(center_x=float(center[0]), center_y=float(center[1]), pixel_scale=1)
    clip = ((0.0, 0.0), (1280.0, 800.0))
    drawn_now(layer, (*mountains, 1))
    imgui.new_frame()
    layer.draw(imgui.get_foreground_draw_list(), camera, (640.0, 400.0), clip)
    imgui.end_frame()
    camera.pixel_scale = 4

    imgui.new_frame()
    complete = layer.draw(imgui.get_foreground_draw_list(), camera, (640.0, 400.0), clip)
    imgui.end_frame()

    imgui.destroy_context(gui)
    assert not complete
    assert layer._shown_before(mountains) is not None


def test_textures_shown_on_this_frame_are_kept_even_beyond_the_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    world, mountains, plains = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    shown, old = FakeTexture(), FakeTexture()
    layer._textures[(*plains, 2)] = old
    layer._textures[(*mountains, 2)] = shown
    monkeypatch.setattr(layer_module, "TEXTURE_BUDGET", 1)

    layer._let_go({id(shown)})

    assert list(layer._textures) == [(*mountains, 2)]


def test_a_chunk_texture_cut_into_parts_covers_each_of_its_pixels_once() -> None:
    span = 10
    covered = np.zeros((span, span), int)

    for left, top, width, height in part_boxes(span):
        covered[top : top + height, left : left + width] += 1

    assert len(part_boxes(span)) == 9
    assert (covered == 1).all()


def test_up_close_only_the_parts_of_a_chunk_around_the_view_are_made(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(layer_module, "UPLOAD_BUDGET_S", math.inf)
    monkeypatch.setattr(layer_module, "JUMP_BUDGET_S", math.inf)
    gui = imgui.create_context()
    io = imgui.get_io()
    io.display_size = imgui.ImVec2(1280, 800)
    io.backend_flags |= imgui.BackendFlags_.renderer_has_textures.value
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    layer.stand = stand = Standing()
    corner_part = world.projection.to_plane(*((np.array(mountains) + 1 / 6) * CHUNK))
    camera = SimpleNamespace(
        center_x=float(corner_part[0]), center_y=float(corner_part[1]), pixel_scale=24
    )
    clip = ((0.0, 0.0), (1280.0, 800.0))

    imgui.new_frame()
    layer.draw(imgui.get_foreground_draw_list(), camera, (640.0, 400.0), clip)
    imgui.end_frame()

    imgui.destroy_context(gui)
    asked = dict(zip([chunk for chunk, *_ in stand.asked], stand.parts, strict=True))
    assert asked[mountains] == tuple(part_boxes(CHUNK * 24)[part] for part in (0, 1, 3, 4))


def test_a_part_coming_into_view_is_made_alone_and_those_made_before_are_kept() -> None:
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    layer.stand = stand = Standing()
    layer._tracks[(*mountains, 24)] = no_track()
    first = layer._upload(mountains, 24, 2, {0})
    made_before = first.textures[0]

    texture = layer._upload(mountains, 24, 2, {0, 1})

    assert stand.parts[-1] == (part_boxes(CHUNK * 24)[1],)
    assert texture.textures[0] is made_before


def test_parts_of_a_chunk_off_screen_are_let_go_beyond_the_budget_and_those_shown_kept(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    parts = Parts(CHUNK * 24)
    shown, off_screen = FakeTexture(), FakeTexture()
    parts.textures = {0: off_screen, 4: shown}
    layer._textures[(*mountains, 24)] = parts
    monkeypatch.setattr(layer_module, "TEXTURE_BUDGET", 1)

    layer._let_go({id(shown)})

    assert layer._textures[(*mountains, 24)].textures == {4: shown}


def test_chunks_whose_finer_sheet_came_are_stood_again_and_the_rest_kept() -> None:
    world, mountains, plains = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    layer.stand = Standing()
    layer._densities = (1, 2, 4)
    layer._textures[(*mountains, 12)] = FakeTexture()
    layer._textures[(*plains, 4)] = FakeTexture()

    layer.restand((1, 2, 4, 12))

    assert layer._stale == {(*mountains, 12)}


def test_a_chunk_waits_for_its_sprites_to_be_unpacked_before_its_texture_is_made() -> None:
    world, _, plains = world_over_mountains()
    world.scenery_in(*plains)
    layer = PixelLayer(world, threads=False)
    layer.stand = Standing()
    answers = iter([False, True])
    asked: list[tuple] = []

    def unpack(chunk: tuple[int, int], scale: int, scenery: object, until: float) -> bool:
        asked.append((chunk, scale, until))
        return next(answers)

    layer.unpack = unpack

    ready = [layer._worked_out(plains, 8, 1.0), layer._worked_out(plains, 8, 2.0)]

    assert ready == [False, True]
    assert asked == [(plains, 8, 1.0), (plains, 8, 2.0)]


def test_a_chunk_waits_for_what_stands_in_it_to_be_worked_out_before_its_texture_is_made() -> None:
    world, _, plains = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    layer.stand = Standing()

    tries = 1
    while not layer._worked_out(plains, 8, 0.0):
        tries += 1

    assert tries > 1
    assert world.scenery_ready(plains, 0.0)


def test_as_the_map_moves_what_stands_in_the_chunks_round_the_view_is_worked_out() -> None:
    world, _, plains = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    layer.stand = Standing()
    x, y = world.projection.to_plane(*((np.array(plains) + 0.5) * CHUNK))
    camera = SimpleNamespace(center_x=float(x), center_y=float(y), pixel_scale=1)
    beside = (plains[0] + 1, plains[1])

    layer._look_ahead(camera, (640.0, 400.0), ((600.0, 360.0), (680.0, 440.0)), math.inf)

    assert all(chunk in world._stood for chunk in (plains, beside))


class Drawn:
    """A draw list that keeps where each texture goes."""

    def __init__(self) -> None:
        self.images: list[tuple] = []
        self.quads: list[tuple] = []

    def add_image_quad(self, _: object, *corners: list[float]) -> None:
        self.quads.append(corners)

    def push_clip_rect(self, *_: object) -> None:
        pass

    def pop_clip_rect(self) -> None:
        pass

    def add_image(self, _: object, low: tuple, high: tuple) -> None:
        self.images.append((low, high))


def test_the_near_sides_of_bridges_are_drawn_after_the_map_where_their_chunk_shows() -> None:
    gui = imgui.create_context()
    imgui.get_io().display_size = imgui.ImVec2(1280, 800)
    world, mountains, _ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    texture = FakeTexture()
    texture.near = NearSides(FakeTexture(), (0.25, 0.5, 0.75, 1.0))  # type: ignore[attr-defined]
    layer._textures[(*mountains, 1)] = texture
    center = world.projection.to_plane(*((np.array(mountains) + 0.5) * CHUNK))
    camera = SimpleNamespace(center_x=float(center[0]), center_y=float(center[1]), pixel_scale=1)
    chunks, over = Drawn(), Drawn()

    layer.draw(chunks, camera, (640.0, 400.0), ((0.0, 0.0), (1280.0, 800.0)))
    layer.draw_near_sides(over)

    imgui.destroy_context(gui)
    assert over.images == [within(chunks.images[0], (0.25, 0.5, 0.75, 1.0))]


def test_a_texture_takes_as_much_more_room_as_its_near_sides_cover() -> None:
    plain, bridged = FakeTexture(), FakeTexture()
    bridged.near = NearSides(FakeTexture(), (0.0, 0.0, 0.5, 0.5))  # type: ignore[attr-defined]

    sizes = [taken(texture, 8, 8) for texture in (plain, bridged)]  # type: ignore[arg-type]

    assert sizes == [256, 320]


def test_what_the_map_shows_is_drawn_again_from_the_chunk_lying_under_it() -> None:
    world, *_ = world_over_mountains()
    layer = PixelLayer(world, threads=False)
    layer._shown = [
        (FakeTexture(), ((100.0, 200.0), (300.0, 400.0))),
        (FakeTexture(), ((300.0, 200.0), (500.0, 400.0))),
    ]
    shape = [[150.0, 250.0], [200.0, 250.0], [200.0, 300.0], [150.0, 300.0]]
    again = Drawn()

    layer.draw_again(again, np.array([shape]))  # type: ignore[arg-type]

    shares = [[0.25, 0.25], [0.5, 0.25], [0.5, 0.5], [0.25, 0.5]]
    assert again.quads == [(*shape, *shares)]
