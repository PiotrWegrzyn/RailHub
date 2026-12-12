"""The lines between a building and the places it trades with (railroads.ui.supply_lines) drawn by
the graphics card: smooth bands, glints running along each the way its goods go.

The CPU lays out where every line runs over the map once, when the lines change; the shaders put
them on screen wherever the view is, each band a strip a little wider than it looks, whose every
pixel works out how much of it the band covers. They are drawn into a texture the size of the map
area, as the building dots are (railroads.ui.pixel.dots_shader), which the map lays over itself see-through
as a whole, so lines crossing or running together are no darker than one. SupplyLineShader.make
returns None where that can't run, for the map to draw plain lines instead."""

import ctypes

import numpy as np
import numpy.typing as npt

from railroads.ui.pixel.gl_util import (
    GL,
    HEADER,
    RenderTarget,
    gl_program,
    restore_gl_state,
    saved_gl_state,
    uniform,
)
from railroads.ui.pixel.ground_glsl import glsl_number
from railroads.ui.pixel.track_ends import RISE
from railroads.ui.supply_lines import BRINGS, PIECES, TAKES, SupplyLine

# How far a line keeps to the right of the way its goods go in its middle, so that two lines between
# the same places run side by side; how far apart its glints run, how long each is and how far it goes
# in a second, all in widths of the line; and the glints' colour.
ASIDE = 0.7
GLINTS_APART = 43.0
GLINT_LONG = 15.0
GLINT_SPEED = 23.0
GLINT = (255, 250, 244)

VERTEX = """layout(location = 0) in vec3 place;
layout(location = 1) in vec3 way;
layout(location = 2) in vec3 laid;
layout(location = 3) in vec2 line;
uniform mat2 to_screen;
uniform vec2 origin;
uniform float unit;
uniform float density;
uniform vec2 size;
uniform float wide;
out float off;
out float run;
out float left;
flat out float brings;
flat out float ahead;
void main() {
    vec2 at = to_screen * place.xy + origin - vec2(0.0, place.z * unit * @RISE@);
    vec2 goes = to_screen * way.xy - vec2(0.0, way.z * unit * @RISE@);
    vec2 right = normalize(vec2(-goes.y, goes.x));
    off = laid.z * (0.5 * wide + 1.0);
    run = laid.x * unit;
    left = laid.y * unit;
    brings = line.x;
    ahead = line.y;
    float middle = 4.0 * run * left / ((run + left) * (run + left));
    vec2 pixel = (at + right * (off + @ASIDE@ * wide * middle)) * density;
    gl_Position = vec4(pixel / size * 2.0 - 1.0, 0.0, 1.0);
}
"""

FRAGMENT = """in float off;
in float run;
in float left;
flat in float brings;
flat in float ahead;
uniform float density;
uniform float wide;
uniform float moved;
out vec4 colour;
void main() {
    float end = max(0.5 * wide - min(run, left), 0.0);
    float cover = clamp((0.5 * wide - length(vec2(off, end))) * density + 0.5, 0.0, 1.0);
    if (cover <= 0.0) discard;
    float along = (run / wide - moved) / @GLINTS_APART@ - ahead;
    float apart = abs(fract(along) - 0.5) * @GLINTS_APART@;
    float glint = smoothstep(0.5 * @GLINT_LONG@, 0.0, apart);
    vec3 own = brings > 0.5 ? @BRINGS@ : @TAKES@;
    colour = vec4(mix(own, @GLINT@, 0.85 * glint), cover);
}
"""

GL_COLOR_BUFFER_BIT = 0x4000
GL_DYNAMIC_DRAW = 0x88E8
GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ONE = 0x0302, 0x0303, 1
# What a corner of a band knows: where the middle of the line is there and which way it runs; how far
# it has come and has still to go, in cells, and on which side of it the corner is; and whether the
# line brings goods and how far ahead its glints are, as a share of how far apart they run, each
# line's its own so they don't all run in step.
CORNER = 11


def _named(source: str) -> str:
    names = {
        "RISE": RISE,
        "ASIDE": ASIDE,
        "GLINTS_APART": GLINTS_APART,
        "GLINT_LONG": GLINT_LONG,
    }
    colours = {"BRINGS": BRINGS, "TAKES": TAKES, "GLINT": GLINT}
    for name, value in names.items():
        source = source.replace(f"@{name}@", glsl_number(value))
    for name, rgb in colours.items():
        channels = ", ".join(glsl_number(channel / 255) for channel in rgb)
        source = source.replace(f"@{name}@", f"vec3({channels})")
    assert "@" not in source
    return source


def corners_of(lines: list[SupplyLine]) -> npt.NDArray[np.float32]:
    """The corners of every line's band (CORNER), one strip of triangles for them all, joined by
    triangles of no size."""
    strips = [np.zeros((0, CORNER))]
    along = np.linspace(0.0, 1.0, PIECES + 1)
    for line in lines:
        places, ways = line.at(along)
        run = np.append(0.0, np.cumsum(np.linalg.norm(np.diff(places, axis=0), axis=1)))
        ahead = hash((line.start, line.end)) % 1000 / 1000
        strip = np.zeros((2 * run.size, CORNER))
        for side, corners in ((-1.0, strip[0::2]), (1.0, strip[1::2])):
            corners[:, :3], corners[:, 3:6] = places, ways
            corners[:, 6], corners[:, 7], corners[:, 8] = run, run[-1] - run, side
            corners[:, 9], corners[:, 10] = line.brings, ahead
        strips.append(np.concatenate([strip[:1], strip, strip[-1:]]))
    return np.concatenate(strips).astype(np.float32)


class SupplyLineShader:
    """The lines' program, their bands on the graphics card, and the texture last drawn."""

    def __init__(self, program: int) -> None:
        self._program = program
        self._vao = GL.glGenVertexArrays(1)
        self._buffer = GL.glGenBuffers(1)
        self._count = 0
        self._target = RenderTarget()
        self.version: object = None
        self._drawn: tuple | None = None
        GL.glBindVertexArray(self._vao)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self._buffer)
        for index, (first, count) in enumerate(((0, 3), (3, 3), (6, 3), (9, 2))):
            GL.glEnableVertexAttribArray(index)
            offset = ctypes.c_void_p(first * 4)
            GL.glVertexAttribPointer(index, count, GL.GL_FLOAT, GL.GL_FALSE, CORNER * 4, offset)
        GL.glBindVertexArray(0)

    @classmethod
    def make(cls) -> SupplyLineShader | None:
        """The lines' shader, or None where OpenGL can't run it."""
        if GL is None:
            return None
        try:
            return cls(gl_program(HEADER + _named(VERTEX), HEADER + _named(FRAGMENT)))
        except Exception:  # noqa: BLE001 - any GL failure means drawing plain lines with imgui
            return None

    def set_lines(self, lines: list[SupplyLine], version: object) -> None:
        """Takes the lines to draw, as they are at `version`."""
        corners = np.ascontiguousarray(corners_of(lines))
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self._buffer)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, corners.nbytes, corners, GL_DYNAMIC_DRAW)
        self._count = len(corners)
        self.version = version
        self._drawn = None

    def draw(
        self,
        size: tuple[int, int],
        density: float,
        to_screen: tuple[float, float, float, float, float, float],
        unit: float,
        wide: float,
        seconds: float,
    ) -> int:
        """The texture of a map area `size` device pixels big, `density` of them to a point, with
        the lines over it `wide` points wide, their glints running for `seconds`: a point (x, y) of
        the map stands at (a x + b y + e, c x + d y + f) points from the area's top left corner for
        `to_screen` (a, b, c, d, e, f), and a cell is `unit` points across. Drawn again only if any
        of these or the lines changed."""
        key = (size, density, to_screen, unit, wide, seconds, self.version)
        if self._target.fit(*size) or self._drawn != key:
            saved = saved_gl_state()
            try:
                self._lay(size, density, to_screen, unit, wide, seconds)
            finally:
                restore_gl_state(saved)
            self._drawn = key
        return self._target.texture

    def _lay(
        self,
        size: tuple[int, int],
        density: float,
        to_screen: tuple[float, float, float, float, float, float],
        unit: float,
        wide: float,
        seconds: float,
    ) -> None:
        a, b, c, d, e, f = to_screen
        program = self._program
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self._target.framebuffer)
        GL.glViewport(0, 0, *size)
        GL.glDisable(GL.GL_SCISSOR_TEST)
        GL.glClearColor(0.0, 0.0, 0.0, 0.0)
        GL.glClear(GL_COLOR_BUFFER_BIT)
        GL.glUseProgram(program)
        matrix = np.array((a, c, b, d), np.float32)
        GL.glUniformMatrix2fv(uniform(program, "to_screen"), 1, GL.GL_FALSE, matrix)
        GL.glUniform2f(uniform(program, "origin"), e, f)
        GL.glUniform1f(uniform(program, "unit"), unit)
        GL.glUniform1f(uniform(program, "density"), density)
        GL.glUniform2f(uniform(program, "size"), *size)
        GL.glUniform1f(uniform(program, "wide"), wide)
        GL.glUniform1f(uniform(program, "moved"), seconds * GLINT_SPEED % GLINTS_APART)
        GL.glEnable(GL.GL_BLEND)
        GL.glBlendFuncSeparate(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA)
        GL.glBindVertexArray(self._vao)
        GL.glDrawArrays(GL.GL_TRIANGLE_STRIP, 0, self._count)
