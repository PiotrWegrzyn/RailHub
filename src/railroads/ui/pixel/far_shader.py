"""The ground of the zoomed-out map drawn by the graphics card, a hexagon of the board for every
cell: each cell its own shade of its land, lit like a tile standing a little proud of its
neighbours, with what grows or rises on it drawn small (trees, peaks, hills, waves) once the
cells are big enough on screen to show it. Water runs on from cell to cell, darker along its
banks. It is drawn into a texture the size of the map area whenever the view moves, as the
building dots are (railroads.ui.pixel.dots_shader), and FarShader.make returns None where that
can't run, for the map to lay the ground picture instead (railroads.ui.ground_picture)."""

import ctypes

import numpy as np
import numpy.typing as npt

from railroads.sim.tilemap import Relief, TileMap
from railroads.ui.biomes import Biome, biome_grid
from railroads.ui.pixel.gl_util import (
    GL,
    HEADER,
    RenderTarget,
    gl_program,
    new_texture,
    restore_gl_state,
    saved_gl_state,
    use,
)
from railroads.ui.pixel.ground_glsl import HEX, glsl_number
from railroads.ui.pixel.ground_glsl import VERTEX as WHOLE_TARGET

# Cells this many points across or fewer sit in deep seams, from SHALLOW_FROM in shallow ones,
# eased between: how strongly a cell's edges are lit or shaded, in shallow seams and in deep ones,
# how many pixels either side of an edge a shallow seam runs, and how dark seams are.
DEEP_UP_TO = 4.0
SHALLOW_FROM = 8.0
BEVEL = (0.3, 0.45)
SEAM = 0.45
SEAM_DARK = (0.5, 0.75)

FRAGMENT = """out vec4 colour;
uniform mat2 screen_to_plane;
uniform vec2 plane_origin;
uniform ivec2 cells_size;
uniform float ppc;
uniform vec2 light;
uniform float points_per_cell;
uniform highp sampler2D colours;
uniform highp usampler2D kinds;
@HEX@
const vec2 NORMALS[6] = vec2[6](
    vec2(1.0, 0.0), vec2(0.5, 0.8660254), vec2(-0.5, 0.8660254),
    vec2(-1.0, 0.0), vec2(-0.5, -0.8660254), vec2(0.5, -0.8660254));
const vec2 SLOTS[7] = vec2[7](
    vec2(-0.13, -0.24), vec2(0.13, -0.24), vec2(-0.26, -0.01), vec2(0.0, 0.0),
    vec2(0.26, -0.01), vec2(-0.13, 0.22), vec2(0.13, 0.22));

vec2 centre_of(ivec2 cell) {
    return vec2(float(cell.x) + 0.5 + 0.5 * float(cell.y & 1), HEX_RADIUS + float(cell.y) * 0.8660254);
}
bool on_map(ivec2 cell) {
    return cell.x >= 0 && cell.y >= 0 && cell.x < cells_size.x && cell.y < cells_size.y;
}
float rnd(ivec2 c, int seed) {
    uint h = (uint(c.x) * 73856093u) ^ (uint(c.y) * 19349663u) ^ (uint(seed) * 83492791u);
    h ^= h >> 16u;
    h *= 0x7FEB352Du;
    h ^= h >> 15u;
    h *= 0x846CA68Bu;
    h ^= h >> 16u;
    return float(h & 0xFFFFFFu) / 16777216.0;
}
bool water_biome(int biome) {
    return biome == @SEA@ || biome == @LAKE@ || biome == @RIVER@;
}
float lit_ball(vec2 q, float r) {
    vec2 n = q / r;
    return 0.92 + 0.42 * dot(-n, light) - 0.12 * dot(n, n);
}

vec3 trees(vec3 rgb, vec2 d, int biome, ivec2 cell) {
    vec3 floor_colour = rgb * 0.72;
    vec3 out_rgb = floor_colour;
    for (int i = 0; i < 7; i++) {
        if (rnd(cell, 30 + i) < 0.1) continue;
        vec2 at = SLOTS[i] + (vec2(rnd(cell, 10 + i), rnd(cell, 20 + i)) - 0.5) * 0.08;
        vec2 q = d - at;
        if (biome == @TAIGA@) {
            float t = (q.y + 0.17) / 0.24;
            vec2 s = q - vec2(0.05, 0.03);
            float ts = (s.y + 0.15) / 0.22;
            if (ts >= 0.0 && ts <= 1.0 && abs(s.x) < 0.085 * ts) out_rgb = floor_colour * 0.7;
            if (t >= 0.0 && t <= 1.0 && abs(q.x) < 0.09 * t) {
                float side = q.x < 0.0 ? 1.18 : 0.8;
                out_rgb = rgb * side * (0.95 + 0.15 * (1.0 - t));
            }
        } else {
            float r = biome == @JUNGLE@ ? 0.145 : 0.125;
            vec2 s = q - vec2(0.035, 0.045);
            if (dot(s, s) < r * r) out_rgb = floor_colour * 0.7;
            if (dot(q, q) < r * r) out_rgb = rgb * 1.08 * lit_ball(q, r);
        }
    }
    return out_rgb;
}

vec3 peaks(vec3 rgb, vec2 d, bool snowy, ivec2 cell) {
    vec3 out_rgb = rgb * (0.9 + 0.14 * clamp(-d.y * 2.0, -1.0, 1.0));
    vec3 snow = vec3(0.94, 0.95, 0.97);
    for (int i = 0; i < 2; i++) {
        vec2 apex = i == 0 ? vec2(0.2, -0.16) : vec2(-0.08, -0.4);
        float base = i == 0 ? 0.26 : 0.3;
        float half_width = i == 0 ? 0.22 : 0.36;
        apex.x += (rnd(cell, 40 + i) - 0.5) * 0.1;
        vec2 q = d - apex;
        float t = q.y / (base - apex.y);
        float slope = half_width * t;
        if (t < 0.0 || t > 1.0 || abs(q.x) > slope) continue;
        float face = q.x < -0.06 * slope ? 1.16 : 0.72;
        vec3 rock = rgb * vec3(1.04, 0.98, 0.92);
        bool capped = t < (snowy ? 0.8 : 0.4) + 0.08 * sin(q.x * 70.0 + rnd(cell, 45) * 6.0);
        out_rgb = (capped ? snow : rock) * face * (1.0 - 0.18 * t);
    }
    return out_rgb;
}

vec3 hills(vec3 rgb, vec2 d) {
    vec3 out_rgb = rgb;
    for (int i = 0; i < 2; i++) {
        vec2 foot = i == 0 ? vec2(0.12, -0.06) : vec2(-0.12, 0.13);
        vec2 size = i == 0 ? vec2(0.19, 0.1) : vec2(0.23, 0.12);
        vec2 q = (d - foot) / size;
        if (q.y > 0.0 && q.y < 0.18 && abs(q.x) < 1.0) out_rgb = rgb * 0.84;
        if (q.y <= 0.0 && q.x * q.x + q.y * q.y < 1.0) {
            out_rgb = rgb * (1.0 + 0.2 * clamp(-q.x * 0.8 - q.y * 0.3, -1.0, 1.0));
        }
    }
    return out_rgb;
}

vec3 waves(vec3 rgb, vec2 d, ivec2 cell) {
    vec3 out_rgb = rgb;
    for (int i = 0; i < 3; i++) {
        vec2 at = vec2(rnd(cell, 50 + i) - 0.5, rnd(cell, 60 + i) - 0.5) * vec2(0.6, 0.6);
        vec2 q = d - at;
        float crest = q.y + 3.0 * q.x * q.x;
        if (abs(q.x) < 0.09 && abs(crest) < 0.7 / ppc + 0.006) out_rgb = rgb * 1.3;
    }
    return out_rgb;
}

vec3 tufts(vec3 rgb, vec2 d, int biome, ivec2 cell) {
    vec3 out_rgb = rgb;
    for (int i = 0; i < 5; i++) {
        vec2 at = vec2(rnd(cell, 70 + i) - 0.5, rnd(cell, 80 + i) - 0.5) * vec2(0.7, 0.6);
        vec2 q = d - at;
        if (biome == @SAVANNA@ && i < 2) {
            if (rnd(cell, 90 + i) > 0.55) continue;
            vec2 e = q / vec2(0.1, 0.045);
            vec2 s = (q - vec2(0.03, 0.05)) / vec2(0.1, 0.04);
            if (dot(s, s) < 1.0) out_rgb = rgb * 0.75;
            if (dot(e, e) < 1.0) out_rgb = vec3(0.36, 0.4, 0.2) * (1.0 + 0.25 * -e.x);
        } else if (biome == @DESERT@) {
            float ridge = q.y + 1.6 * q.x * q.x;
            if (abs(q.x) < 0.16 && ridge > 0.0 && ridge < 1.2 / ppc + 0.01) out_rgb = rgb * 0.86;
        } else if (biome == @BADLANDS@) {
            out_rgb = rgb * (1.0 + 0.07 * sin(d.y * 38.0 + rnd(cell, 99) * 6.0));
        } else {
            if (dot(q, q) < 0.026 * 0.026 + 0.5 / (ppc * ppc)) out_rgb = rgb * 0.84;
        }
    }
    return out_rgb;
}

void main() {
    vec2 p = screen_to_plane * gl_FragCoord.xy + plane_origin;
    ivec2 cell = cell_at(p);
    if (!on_map(cell)) {
        colour = vec4(0.0);
        return;
    }
    vec2 d = p - centre_of(cell);
    uvec4 kind = texelFetch(kinds, cell, 0);
    int biome = int(kind.r);
    int relief = int(kind.g);
    bool water = water_biome(biome);
    vec3 rgb = texelFetch(colours, cell, 0).rgb;
    float reach = -1.0;
    int edge = 0;
    for (int k = 0; k < 6; k++) {
        float r = dot(d, NORMALS[k]);
        if (r > reach) {
            reach = r;
            edge = k;
        }
    }
    float to_edge = (0.5 - reach) * ppc;
    ivec2 other = cell_at(centre_of(cell) + NORMALS[edge]);
    bool other_on = on_map(other);
    bool other_water = other_on && water_biome(int(texelFetch(kinds, other, 0).r));
    float tone = rnd(cell, 1) - 0.5;
    rgb *= water ? 1.0 + 0.03 * tone : 1.0 + 0.1 * tone;
    if (!water) {
        rgb *= vec3(1.0 + 0.03 * (rnd(cell, 2) - 0.5), 1.0, 1.0 + 0.03 * (rnd(cell, 3) - 0.5));
        rgb *= 1.0 + 0.08 * dot(d * 2.0, light);
    }
    float detail = smoothstep(6.0, 18.0, ppc);
    if (detail > 0.0) {
        vec3 drawn = rgb;
        if (biome == @FOREST@ || biome == @TAIGA@ || biome == @JUNGLE@) {
            drawn = trees(rgb, d, biome, cell);
        } else if (biome == @MOUNTAIN@ || biome == @SNOW@) {
            drawn = peaks(rgb, d, biome == @SNOW@, cell);
        } else if (water) {
            drawn = waves(rgb, d, cell);
        } else if (relief == @HILLS@) {
            drawn = hills(rgb, d);
        } else {
            drawn = tufts(rgb, d, biome, cell);
        }
        rgb = mix(rgb, drawn, detail);
    }
    float edges = smoothstep(6.0, 18.0, ppc);
    float deep = 1.0 - smoothstep(@DEEP_UP_TO@, @SHALLOW_FROM@, points_per_cell);
    if (!water) {
        float width = max(1.2, 0.09 * ppc);
        float fade = clamp(1.0 - to_edge / width, 0.0, 1.0);
        float strength = mix(@BEVEL@, @DEEP_BEVEL@, deep) * (0.3 + 0.7 * edges);
        rgb *= 1.0 + strength * dot(NORMALS[edge], light) * fade;
    } else if (other_on && !other_water) {
        float width = max(1.0, 0.07 * ppc);
        rgb *= 1.0 - 0.38 * clamp(1.0 - to_edge / width, 0.0, 1.0);
    }
    if (!(water && other_water)) {
        float half_width = mix(@SEAM@, max(0.8, 0.04 * ppc), deep);
        float seam = clamp(half_width + 0.5 - to_edge, 0.0, 1.0);
        float strength = mix(@SEAM_DARK@, @DEEP_SEAM_DARK@, deep) * edges;
        rgb = mix(rgb, rgb * 0.3, seam * strength);
    }
    colour = vec4(clamp(rgb, 0.0, 1.0), 1.0);
}
"""


def fragment_source() -> str:
    names = {biome.name: str(int(biome)) for biome in Biome} | {
        "HILLS": str(int(Relief.HILLS)),
        "DEEP_UP_TO": glsl_number(DEEP_UP_TO),
        "SHALLOW_FROM": glsl_number(SHALLOW_FROM),
        "BEVEL": glsl_number(BEVEL[0]),
        "DEEP_BEVEL": glsl_number(BEVEL[1]),
        "SEAM": glsl_number(SEAM),
        "SEAM_DARK": glsl_number(SEAM_DARK[0]),
        "DEEP_SEAM_DARK": glsl_number(SEAM_DARK[1]),
    }
    source = FRAGMENT.replace("@HEX@", HEX)
    for name, value in names.items():
        source = source.replace(f"@{name}@", value)
    assert "@" not in source
    return source


def cell_kinds(tile_map: TileMap) -> npt.NDArray[np.uint8]:
    """What the board needs to know of every cell besides its colour: its biome and its relief."""
    kinds = np.zeros((*tile_map.terrain.shape, 4), dtype=np.uint8)
    kinds[..., 0] = biome_grid(tile_map)
    kinds[..., 1] = tile_map.relief
    return kinds


class FarShader:
    """The board's program, its cells' colours and kinds on the graphics card, and the texture
    last drawn."""

    def __init__(self, program: int) -> None:
        self._program = program
        self._colours = new_texture()
        self._kinds = new_texture()
        self._cells_size = (0, 0)
        self._target = RenderTarget()
        self.cells_version: object = None
        self._drawn: tuple | None = None
        self._whole = GL.glGenVertexArrays(1)
        corners = GL.glGenBuffers(1)
        GL.glBindVertexArray(self._whole)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, corners)
        data = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype=np.float32)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, data.nbytes, data, GL.GL_STATIC_DRAW)
        GL.glEnableVertexAttribArray(0)
        GL.glVertexAttribPointer(0, 2, GL.GL_FLOAT, GL.GL_FALSE, 0, ctypes.c_void_p(0))
        GL.glBindVertexArray(0)

    @classmethod
    def make(cls) -> FarShader | None:
        """The board's shader, or None where OpenGL can't run it."""
        if GL is None:
            return None
        try:
            return cls(gl_program(HEADER + WHOLE_TARGET, HEADER + fragment_source()))
        except Exception:  # noqa: BLE001 - any GL failure means laying the ground picture
            return None

    def set_cells(
        self, colours: npt.NDArray[np.uint8], kinds: npt.NDArray[np.uint8], version: object
    ) -> None:
        """Takes every cell's RGBA colour and its kinds (cell_kinds), as they are at `version`."""
        rows, cols = colours.shape[:2]
        GL.glBindTexture(GL.GL_TEXTURE_2D, self._colours)
        GL.glTexImage2D(
            GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, cols, rows, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE,
            np.ascontiguousarray(colours),
        )  # fmt: skip
        GL.glBindTexture(GL.GL_TEXTURE_2D, self._kinds)
        GL.glTexImage2D(
            GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8UI, cols, rows, 0, GL.GL_RGBA_INTEGER,
            GL.GL_UNSIGNED_BYTE, np.ascontiguousarray(kinds),
        )  # fmt: skip
        self._cells_size = (cols, rows)
        self.cells_version = version
        self._drawn = None

    def draw(
        self,
        size: tuple[int, int],
        to_screen: tuple[float, float, float, float, float, float],
        density: float,
        light: tuple[float, float],
    ) -> int:
        """The texture of a map area `size` device pixels big with the board on it: a point
        (x, y) of the map lies (a x + b y + e, c x + d y + f) points from the area's top left
        corner for `to_screen` (a, b, c, d, e, f), `density` device pixels to a point, lit from
        `light`, a direction on the map. Drawn again only if any of these or the cells
        changed."""
        key = (size, to_screen, density, light, self.cells_version)
        resized = self._target.fit(*size)
        if resized or self._drawn != key:
            a, b, c, d, e, f = (v * density for v in to_screen)
            inverse = np.linalg.inv(np.array([[a, b], [c, d]], dtype=np.float64))
            origin = -inverse @ np.array([e, f])
            ppc = float(np.hypot(a, c))
            lx, ly = np.array(light) / np.hypot(*light)
            saved = saved_gl_state()
            try:
                GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self._target.framebuffer)
                GL.glViewport(0, 0, *size)
                GL.glDisable(GL.GL_SCISSOR_TEST)
                GL.glDisable(GL.GL_BLEND)
                use(
                    self._program,
                    {
                        "screen_to_plane": ("m2", tuple(inverse.T.ravel())),
                        "plane_origin": ("2f", tuple(origin)),
                        "cells_size": ("2i", self._cells_size),
                        "ppc": ("1f", (ppc,)),
                        "light": ("2f", (float(lx), float(ly))),
                        "points_per_cell": ("1f", (ppc / density,)),
                        "colours": ("1i", (0,)),
                        "kinds": ("1i", (1,)),
                    },
                    (self._colours, self._kinds),
                )
                GL.glBindVertexArray(self._whole)
                GL.glDrawArrays(GL.GL_TRIANGLE_STRIP, 0, 4)
            finally:
                restore_gl_state(saved)
            self._drawn = key
        return self._target.texture
