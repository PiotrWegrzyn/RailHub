import numpy as np
import pytest

from builders import flat_map
from railroads.ui.map_view import LOOKS
from railroads.ui.pixel import gl_util, ground_glsl, ground_shader
from railroads.ui.pixel.gl_util import ChunkTexture, RenderTarget
from railroads.ui.pixel.ground_shader import (
    LEAST_STRIP,
    MARGIN,
    GroundShader,
    Screen,
    coming_into_view,
    screen_of,
    view_of,
    view_under,
)
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.relief import Elevation


def test_the_view_holds_every_art_pixel_showing_in_the_map_area() -> None:
    origin, top_left, size = (130, 70), (10.0, 40.0), (800.0, 600.0)

    view = view_of(origin, 4, top_left, size)

    assert (view.left, view.top, view.width, view.height) == (-30, -8, 200, 151)


def test_the_screen_measures_the_map_in_device_pixels_from_its_corner() -> None:
    origin, top_left, size = (130, 70), (10.0, 40.0), (800.0, 600.0)

    screen = screen_of(origin, 4, top_left, size, 2)

    assert (screen.width, screen.height) == (1600, 1200)
    assert screen.origin == (240.0, 60.0)
    assert screen.scale == 8


def moved_to(x: float, y: float, scale: float = 8.0) -> Screen:
    return Screen(1000, 600, (x, y), scale)


def test_only_the_strips_beside_and_below_a_moved_picture_are_drawn() -> None:
    before = moved_to(50.0, 40.0)

    strips = coming_into_view(before, moved_to(80.0, 28.0))

    assert strips == ((0, 0, 30, 600), (30, 588, 970, 12))


def test_a_picture_moved_straight_along_draws_one_strip() -> None:
    strips = coming_into_view(moved_to(0.0, 0.0), moved_to(-25.0, 0.0))

    assert strips == ((975, 0, 25, 600), None)


@pytest.mark.parametrize(
    "screen",
    [
        moved_to(900.0, 0.0),
        moved_to(0.0, 5.0, scale=4.0),
        moved_to(0.5, 0.0),
        moved_to(-2000.0, -2000.0),
    ],
)
def test_a_picture_that_cannot_be_moved_along_is_drawn_whole(screen: Screen) -> None:
    assert coming_into_view(moved_to(0.0, 0.0), screen) is None


def test_a_strip_is_worked_out_with_the_ground_round_it() -> None:
    screen = moved_to(16.0, 0.0)

    view = view_under((0, 0, 30, 600), screen)

    assert (view.left, view.top) == (-2 - MARGIN, -MARGIN)
    assert view.width == LEAST_STRIP
    assert view.height == 75 + 2 * MARGIN


def test_without_opengl_there_is_no_shader_and_the_map_keeps_its_ground_picture(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tile_map = flat_map()
    look = LOOKS[tile_map.grid.kind]
    projection = PixelProjection.of(tile_map.grid, look.angle_deg, look.cell_units)
    heights = Elevation(tile_map, projection).heights
    monkeypatch.setattr(ground_shader, "GL", None)

    shader = GroundShader.make(projection, tile_map.grid.shape, np.zeros((4, 4)), heights)

    assert shader is None


def test_the_shader_has_every_table_and_number_of_the_cpu_ground_written_in() -> None:
    source = ground_glsl.fragment_source()

    assert "@" not in source
    assert source.count("vec3(") > 52


def test_each_cell_hands_the_shader_its_biome_deposit_and_hills() -> None:
    biomes = np.array([[7, 0]])
    deposits = np.array([[8, 0]])
    hills = np.array([[True, False]])

    info = ground_shader.cell_info(biomes, deposits, hills)

    assert info.tolist() == [[[7, 8, 1, 0], [0, 0, 0, 0]]]


class DeletingGL:
    GL_RGBA8 = GL_UNSIGNED_BYTE = 0

    def __init__(self) -> None:
        self.framebuffers = 0
        self.deleted: list[int] = []
        self.deleted_framebuffers: list[int] = []

    def glGenFramebuffers(self, count: int) -> int:
        self.framebuffers += count
        return self.framebuffers

    def glDeleteTextures(self, count: int, textures: list[int]) -> None:
        self.deleted += textures[:count]

    def glDeleteFramebuffers(self, count: int, framebuffers: list[int]) -> None:
        self.deleted_framebuffers += framebuffers[:count]


@pytest.fixture
def gl(monkeypatch: pytest.MonkeyPatch) -> DeletingGL:
    gl = DeletingGL()
    monkeypatch.setattr(gl_util, "GL", gl)
    monkeypatch.setattr(gl_util, "_UNWANTED", [])
    monkeypatch.setattr(gl_util, "_UNWANTED_FRAMEBUFFERS", [])
    return gl


def test_a_blown_up_chunk_texture_is_deleted_on_a_frame_after_nothing_holds_it(
    gl: DeletingGL,
) -> None:
    kept, dropped = ChunkTexture(7), ChunkTexture(8)
    del dropped

    gl_util.free_textures()
    gl_util.free_textures()

    assert gl.deleted == [8]
    assert kept.texture_id() == 7


def test_a_render_target_is_deleted_on_a_frame_after_nothing_holds_it(gl: DeletingGL) -> None:
    kept, dropped = RenderTarget(), RenderTarget()
    dropped.texture = 5
    del dropped

    gl_util.free_textures()
    gl_util.free_textures()

    assert gl.deleted == [5]
    assert gl.deleted_framebuffers == [2]
    assert kept.framebuffer == 1


def test_the_raised_ground_shaders_have_every_number_of_the_cpu_relief_written_in() -> None:
    sources = [
        ground_glsl.relief_source(),
        ground_glsl.raise_source(),
        ground_glsl.tint_source(),
        ground_glsl.woods_source(),
        ground_glsl.edges_source(),
        ground_glsl.surfaces_source(),
        ground_glsl.dress_source(),
    ]

    assert all("@" not in source for source in sources)
    assert "1700.0" in sources[0]


def test_mountain_cells_are_marked_beside_hills_for_the_shader() -> None:
    biomes = np.array([[7, 0, 0]])
    hills = np.array([[True, False, False]])
    mountains = np.array([[False, True, False]])

    info = ground_shader.cell_info(biomes, None, hills, mountains)

    assert info[0, :, 2].tolist() == [1, 2, 0]


class StateGL:
    GL_FRAMEBUFFER_BINDING, GL_VIEWPORT, GL_CURRENT_PROGRAM = 1, 2, 3
    GL_VERTEX_ARRAY_BINDING, GL_ACTIVE_TEXTURE, GL_BLEND, GL_SCISSOR_TEST = 4, 5, 6, 7
    GL_FRAMEBUFFER = GL_TEXTURE_2D = GL_TEXTURE0 = 0

    def __init__(self) -> None:
        self.asked = 0
        self.told: list[tuple] = []

    def glGetIntegerv(self, name: int) -> list[int] | int:
        self.asked += 1
        return [0, 0, 8, 8] if name == self.GL_VIEWPORT else 0

    def glIsEnabled(self, name: int) -> bool:
        return False

    def glGetUniformLocation(self, program: int, name: str) -> int:
        return 0

    def glUniform1i(self, at: int, value: int) -> None:
        self.told.append((at, value))

    def __getattr__(self, name: str) -> object:
        return lambda *args: None


@pytest.fixture
def state_gl(monkeypatch: pytest.MonkeyPatch) -> StateGL:
    gl = StateGL()
    monkeypatch.setattr(gl_util, "GL", gl)
    monkeypatch.setattr(gl_util, "_TOLD", {})
    monkeypatch.setattr(gl_util, "_UNIFORMS", {})
    return gl


def test_passes_inside_one_kept_state_ask_for_it_once(state_gl: StateGL) -> None:
    with gl_util.gl_state_kept():
        once = state_gl.asked
        for _ in range(3):
            with gl_util.gl_state_kept():
                pass

    assert state_gl.asked == once > 0


def test_a_program_is_told_a_uniform_again_only_once_it_changes(state_gl: StateGL) -> None:
    with gl_util.gl_state_kept():
        for value in (4, 4, 5):
            gl_util.use(1, {"scale": ("1i", (value,))}, (9,))

    assert state_gl.told == [(0, 4), (0, 5)]
