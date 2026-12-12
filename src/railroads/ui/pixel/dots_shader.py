"""The zoomed-out map's buildings drawn by the graphics card, each as a round badge like a map's
key: its face in the colour of its kind of building, its rim in the colour of its rarity, and a
glyph for its kind once it is big enough to read (icon_looks). Every building's badge is two
triangles in one buffer, handed over once each time the buildings change, and the badges on
screen are drawn into a texture the size of the map area in a single call whenever the view
moves. imgui would take a call for each, and with thousands of buildings on screen those calls
took most of a zoomed-out frame.

It reaches OpenGL as the ground shader does (railroads.ui.pixel.ground_shader), and DotShader.make
returns None where that can't run, for the map to draw the buildings as dots one by one
(railroads.ui.buildings.draw_building_dots)."""

import ctypes
import sys

import numpy as np
import numpy.typing as npt

from railroads.sim import goods
from railroads.sim.constructions import BuildingKind
from railroads.sim.ports import TIER_COLOURS
from railroads.sim.rarity import RARITY
from railroads.ui.pixel.gl_util import (
    GL,
    HEADER,
    RenderTarget,
    gl_program,
    restore_gl_state,
    saved_gl_state,
    uniform,
)
from railroads.ui.pixel.ground_glsl import VERTEX as WHOLE_TARGET
from railroads.ui.pixel.ground_glsl import glsl_number

VERTEX = """layout(location = 0) in vec2 place;
layout(location = 1) in vec2 corner;
layout(location = 2) in float radius;
layout(location = 3) in vec4 tint;
uniform mat2 to_screen;
uniform vec2 origin;
uniform float unit;
uniform float density;
uniform vec2 size;
uniform float fringe;
out vec4 shade;
flat out vec4 box;
flat out int shape;
void main() {
    shape = int(round((1.0 - tint.a) * 255.0));
    float half_size = max(1.0, unit * radius);
    vec2 middle = to_screen * place + origin;
    box = vec4(middle - half_size, middle + half_size) * density;
    vec2 pixel = (middle + corner * half_size) * density + corner * max(fringe, 1.0);
    gl_Position = vec4(pixel / size * 2.0 - 1.0, 0.0, 1.0);
    shade = vec4(tint.rgb, 1.0);
}
"""

FRAGMENT = """in vec4 shade;
flat in vec4 box;
flat in int shape;
uniform float fringe;
out vec4 colour;
const vec3 KINDS[@KIND_COUNT@] = vec3[@KIND_COUNT@](@KIND_COLOURS@);

const float PI = 3.14159265;

bool in_box(vec2 p, vec2 middle, vec2 half_size) {
    return all(lessThan(abs(p - middle), half_size));
}
bool in_segment(vec2 p, vec2 a, vec2 b, float half_width) {
    vec2 ab = b - a;
    float t = clamp(dot(p - a, ab) / dot(ab, ab), 0.0, 1.0);
    return length(p - a - ab * t) < half_width;
}
bool in_ellipse(vec2 p, vec2 middle, vec2 radii, float turn) {
    vec2 q = p - middle;
    q = vec2(cos(turn) * q.x + sin(turn) * q.y, -sin(turn) * q.x + cos(turn) * q.y) / radii;
    return dot(q, q) < 1.0;
}

// Whether the point `p` of a badge (its middle at 0, its edge half a unit away) lies on the
// glyph of its kind of building: a house for homes, a sprouting plant for farms, a pick for
// mines, a works under its sawtooth roof with its chimney for works and a star for the rest.
bool on_glyph(vec2 p) {
    if (shape == @HOME@) {
        bool roof = p.y > -0.27 && p.y < -0.01 && abs(p.x) < 0.27 * (p.y + 0.27) / 0.26;
        return roof || in_box(p, vec2(0.0, 0.1), vec2(0.17, 0.12));
    }
    if (shape == @FARM@) {
        return in_segment(p, vec2(0.0, 0.27), vec2(0.0, -0.2), 0.045)
            || in_ellipse(p, vec2(-0.12, -0.02), vec2(0.13, 0.065), 0.6)
            || in_ellipse(p, vec2(0.12, -0.12), vec2(0.13, 0.065), -0.6);
    }
    if (shape == @MINE@) {
        vec2 top = vec2(0.08, -0.1);
        vec2 along = normalize(vec2(0.33, -0.36));
        vec2 across = vec2(-along.y, along.x);
        vec2 q = p - top;
        float a = dot(q, across);
        float b = dot(q, along);
        bool head = abs(b + 1.1 * a * a - 0.02) < 0.05 && abs(a) < 0.3;
        return head || in_segment(p, vec2(-0.22, 0.26), top, 0.045);
    }
    if (shape == @WORKS@) {
        if (in_box(p, vec2(0.17, -0.12), vec2(0.045, 0.15))) return true;
        if (abs(p.x) > 0.27 || p.y > 0.24) return false;
        float roof = 0.02 - 0.14 * fract((p.x + 0.27) / 0.18);
        return p.y > roof;
    }
    float a = atan(p.x, -p.y);
    float sector = 2.0 * PI / 5.0;
    float f = abs(mod(a + sector / 2.0, sector) - sector / 2.0);
    vec2 q = length(p) * vec2(cos(f), sin(f));
    vec2 tip = vec2(0.3, 0.0);
    vec2 notch = 0.13 * vec2(cos(sector / 2.0), sin(sector / 2.0));
    vec2 edge = notch - tip;
    return edge.x * (q.y - tip.y) - edge.y * (q.x - tip.x) >= 0.0 || length(p) < 0.12;
}

void main() {
    vec2 size = box.zw - box.xy;
    vec3 rarity = shade.rgb;
    vec2 middle = (box.xy + box.zw) * 0.5;
    float radius = size.x * 0.5;
    vec2 at = gl_FragCoord.xy - middle;
    float cover = clamp(radius + 0.5 - length(at), 0.0, 1.0);
    float shadow = clamp(radius + 0.5 - length(at - vec2(1.0)), 0.0, 1.0) * @SHADOW@;
    vec3 face = KINDS[shape];
    vec3 rgb = face;
    if (size.x >= @RINGED_FROM@) {
        float rim = max(@THINNEST_RIM@, size.x * @RIM@);
        float ring = clamp(length(at) - (radius - rim) + 0.5, 0.0, 1.0);
        float edge = clamp(length(at) - (radius - 0.8) + 0.5, 0.0, 1.0);
        rgb = mix(mix(face, rarity, ring), rarity * 0.45, edge);
    }
    if (size.x >= @GLYPHS_FROM@) {
        float on = 0.0;
        for (int i = 0; i < 4; i++) {
            vec2 offset = vec2(i % 2 == 0 ? -0.25 : 0.25, i < 2 ? -0.25 : 0.25);
            if (on_glyph((at + offset) / size.x)) on += 0.25;
        }
        float light = dot(face, vec3(0.3, 0.59, 0.11));
        rgb = mix(rgb, light > 0.6 ? face * @GLYPH@ : vec3(0.98, 0.96, 0.9), on);
    }
    colour = vec4(rgb * cover, cover + shadow * (1.0 - cover));
}
"""

# The dots are laid with their colours multiplied by how much of each pixel they cover, for
# their edges to blend; imgui multiplies a texture's colours by that itself, so they are divided
# back out for it.
UNMULTIPLY = """uniform highp sampler2D dots;
out vec4 colour;
void main() {
    vec4 laid = texelFetch(dots, ivec2(gl_FragCoord.xy), 0);
    colour = laid.a > 0.0 ? vec4(laid.rgb / laid.a, laid.a) : vec4(0.0);
}
"""

# Each vertex: where the dot's building stands on the map, which corner of the dot it is, the
# dot's size in cells and its colour.
VERTEX_KIND = np.dtype(
    [("place", np.float32, 2), ("corner", np.float32, 2), ("radius", np.float32),
     ("tint", np.uint8, 4)]
)  # fmt: skip
# What each building is drawn as when zoomed out: a badge ICON cells either way of it, its face in
# the colour of its kind (KIND_COLOURS), rimmed in the colour of its rarity (railroads.sim.rarity)
# RIM of its width and at least THINNEST_RIM pixels, with a glyph for its kind, white on a dark
# face and GLYPH as dark as a light one. Its kind is kept in its colour's alpha (255 less it):
# homes under a house, farms (what grows on the land) under a plant, mines (what is dug from it)
# under a pick, works under a works and the rest, the buildings that only take, under a star. A
# badge less than RINGED_FROM device pixels across is a dot in its kind's colour, and shows its
# glyph from GLYPHS_FROM; each casts a shadow SHADOW dark a pixel down and to the right.
HOME, FARM, MINE, WORKS, OTHER = range(5)
KIND_COLOURS = (
    (196, 72, 56),
    (232, 206, 132),
    (84, 82, 92),
    (232, 128, 46),
    (244, 240, 230),
)
ICON = 0.23
RIM = 0.17
THINNEST_RIM = 1.5
GLYPH = 0.3
RINGED_FROM = 4.0
GLYPHS_FROM = 8.0
SHADOW = 0.35
# Homes, by the tier of their roofs, and what is dug from the ground rather than grown on it.
HOMES = frozenset((*goods.HOMES, BuildingKind.SKYSCRAPER))
DUG = frozenset(
    (
        BuildingKind.MINE,
        BuildingKind.IRON_MINE,
        BuildingKind.COPPER_MINE,
        BuildingKind.GOLD_MINE,
        BuildingKind.SILVER_MINE,
        BuildingKind.DIAMOND_MINE,
        BuildingKind.OIL_WELL,
        BuildingKind.SALT_WORKS,
        BuildingKind.SALT_CATHEDRAL,
        BuildingKind.CLAY_PIT,
        BuildingKind.SAND_PIT,
        BuildingKind.LIMESTONE_QUARRY,
    )
)
# The corners of a dot's two triangles.
CORNERS = np.array([(-1, -1), (1, -1), (1, 1), (-1, -1), (1, 1), (-1, 1)], dtype=np.float32)
GL_TRIANGLES = 0x0004
GL_TRUE = 1
GL_ONE = 1
GL_ONE_MINUS_SRC_ALPHA = 0x0303
GL_COLOR_BUFFER_BIT = 0x4000
GL_SAMPLES = 0x80A9
GL_DYNAMIC_DRAW = 0x88E8


def icon_of(kind: BuildingKind) -> int:
    """The glyph on a building's badge: churches and venues, whose faith and entertainment go
    only to the homes around, and the miracles keep the plain one."""
    if kind in HOMES:
        return HOME
    if kind in goods.MIRACLES:
        return OTHER
    if kind in goods.RECIPES:
        return OTHER if goods.RECIPES[kind].makes in goods.UNTILED else WORKS
    if kind in goods.MAKES:
        return MINE if kind in DUG else FARM
    return OTHER


def icon_looks(kinds: list[BuildingKind]) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.uint8]]:
    """Each building's badge size in cells and its RGBA: the colour of its rarity, its glyph in
    the alpha."""
    colours = np.array(
        [(*TIER_COLOURS[RARITY[kind]], 255 - icon_of(kind)) for kind in kinds], dtype=np.uint8
    ).reshape(-1, 4)
    return np.full(len(kinds), ICON), colours


def dot_vertices(
    x: npt.NDArray[np.floating],
    y: npt.NDArray[np.floating],
    radii: npt.NDArray[np.floating],
    colours: npt.NDArray[np.uint8],
) -> npt.NDArray[np.void]:
    """The six vertices of each dot, standing at (x, y) on the map, `radii` cells across and
    of RGBA `colours`, in the order they are drawn."""
    count = len(x)
    vertices = np.zeros((count, len(CORNERS)), dtype=VERTEX_KIND)
    vertices["place"][..., 0] = np.asarray(x, dtype=np.float32)[:, None]
    vertices["place"][..., 1] = np.asarray(y, dtype=np.float32)[:, None]
    vertices["corner"] = CORNERS
    vertices["radius"] = np.asarray(radii, dtype=np.float32)[:, None]
    vertices["tint"] = np.asarray(colours, dtype=np.uint8)[:, None, :]
    return vertices.reshape(-1)


def _named(source: str) -> str:
    names = {
        "HOME": str(HOME),
        "FARM": str(FARM),
        "MINE": str(MINE),
        "WORKS": str(WORKS),
        "RINGED_FROM": glsl_number(RINGED_FROM),
        "GLYPHS_FROM": glsl_number(GLYPHS_FROM),
        "SHADOW": glsl_number(SHADOW),
        "RIM": glsl_number(RIM),
        "THINNEST_RIM": glsl_number(THINNEST_RIM),
        "KIND_COUNT": str(len(KIND_COLOURS)),
        "KIND_COLOURS": ", ".join(
            f"vec3({', '.join(glsl_number(v / 255) for v in rgb)})" for rgb in KIND_COLOURS
        ),
        "GLYPH": glsl_number(GLYPH),
    }
    for name, value in names.items():
        source = source.replace(f"@{name}@", value)
    assert "@" not in source
    return source


class DotShader:
    """The dots' programs, their vertices on the graphics card, whether the window smooths
    edges, and the texture last drawn."""

    def __init__(self, dots: int, unmultiply: int, smooth: bool) -> None:
        self._dots = dots
        self._unmultiply = unmultiply
        self._smooth = smooth
        self._vao = GL.glGenVertexArrays(1)
        self._buffer = GL.glGenBuffers(1)
        self._count = 0
        self._laid = RenderTarget()
        self._target = RenderTarget()
        self.dots_version: object = None
        self._drawn: tuple | None = None
        GL.glBindVertexArray(self._vao)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self._buffer)
        stride = VERTEX_KIND.itemsize
        for index, name, size, kind, normalized in (
            (0, "place", 2, GL.GL_FLOAT, GL.GL_FALSE),
            (1, "corner", 2, GL.GL_FLOAT, GL.GL_FALSE),
            (2, "radius", 1, GL.GL_FLOAT, GL.GL_FALSE),
            (3, "tint", 4, GL.GL_UNSIGNED_BYTE, GL_TRUE),
        ):
            GL.glEnableVertexAttribArray(index)
            offset = ctypes.c_void_p(VERTEX_KIND.fields[name][1])
            GL.glVertexAttribPointer(index, size, kind, normalized, stride, offset)
        self._whole = GL.glGenVertexArrays(1)
        self._corners = GL.glGenBuffers(1)
        GL.glBindVertexArray(self._whole)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self._corners)
        corners = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype=np.float32)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, corners.nbytes, corners, GL.GL_STATIC_DRAW)
        GL.glEnableVertexAttribArray(0)
        GL.glVertexAttribPointer(0, 2, GL.GL_FLOAT, GL.GL_FALSE, 0, ctypes.c_void_p(0))
        GL.glBindVertexArray(0)

    @classmethod
    def make(cls) -> DotShader | None:
        """The dots' shader, or None where OpenGL can't run it. Called while the window's own
        framebuffer is bound, to learn whether it smooths edges."""
        if GL is None:
            return None
        try:
            # The browser's canvas smooths edges, though GL says its framebuffer has no samples.
            smooth = sys.platform == "emscripten" or int(GL.glGetIntegerv(GL_SAMPLES)) > 1
            dots = gl_program(HEADER + _named(VERTEX), HEADER + _named(FRAGMENT))
            unmultiply = gl_program(HEADER + WHOLE_TARGET, HEADER + UNMULTIPLY)
            return cls(dots, unmultiply, smooth)
        except Exception:  # noqa: BLE001 - any GL failure means drawing the dots with imgui
            return None

    def set_dots(self, vertices: npt.NDArray[np.void], version: object) -> None:
        """Takes every dot's vertices (dot_vertices), for the buildings as they are at
        `version`."""
        data = np.ascontiguousarray(vertices)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self._buffer)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, data.nbytes, data, GL_DYNAMIC_DRAW)
        self._count = len(data)
        self.dots_version = version
        self._drawn = None

    def draw(
        self,
        size: tuple[int, int],
        density: float,
        to_screen: tuple[float, float, float, float, float, float],
        unit: float,
    ) -> int:
        """The texture of a map area `size` device pixels big with every dot on it: a building at
        (x, y) on the map stands at (a x + b y + e, c x + d y + f) points from the area's top
        left corner for `to_screen` (a, b, c, d, e, f), and a dot `radius` cells across is
        max(1, `unit` radius) points either way of it. Drawn again only if any of these or the
        dots changed."""
        key = (size, density, to_screen, unit, self.dots_version)
        resized = self._laid.fit(*size) | self._target.fit(*size)
        if resized or self._drawn != key:
            saved = saved_gl_state()
            try:
                self._lay(size, density, to_screen, unit)
                GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self._target.framebuffer)
                GL.glDisable(GL.GL_BLEND)
                GL.glUseProgram(self._unmultiply)
                GL.glUniform1i(uniform(self._unmultiply, "dots"), 0)
                GL.glActiveTexture(GL.GL_TEXTURE0)
                GL.glBindTexture(GL.GL_TEXTURE_2D, self._laid.texture)
                GL.glBindVertexArray(self._whole)
                GL.glDrawArrays(GL.GL_TRIANGLE_STRIP, 0, 4)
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
    ) -> None:
        """Draws the dots over a clear texture, their colours multiplied by their cover."""
        a, b, c, d, e, f = to_screen
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self._laid.framebuffer)
        GL.glViewport(0, 0, *size)
        GL.glDisable(GL.GL_SCISSOR_TEST)
        GL.glClearColor(0.0, 0.0, 0.0, 0.0)
        GL.glClear(GL_COLOR_BUFFER_BIT)
        if not self._count:
            return
        program = self._dots
        GL.glUseProgram(program)
        matrix = np.array((a, c, b, d), np.float32)
        GL.glUniformMatrix2fv(uniform(program, "to_screen"), 1, GL.GL_FALSE, matrix)
        GL.glUniform2f(uniform(program, "origin"), e, f)
        GL.glUniform1f(uniform(program, "unit"), unit)
        GL.glUniform1f(uniform(program, "density"), density)
        GL.glUniform2f(uniform(program, "size"), *size)
        GL.glUniform1f(uniform(program, "fringe"), 1.0 if self._smooth else 0.0)
        GL.glEnable(GL.GL_BLEND)
        GL.glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA)
        GL.glBindVertexArray(self._vao)
        GL.glDrawArrays(GL_TRIANGLES, 0, self._count)
