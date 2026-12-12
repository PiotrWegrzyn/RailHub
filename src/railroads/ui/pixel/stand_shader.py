"""What stands on the pixel map, drawn by the graphics card over the ground it draws
(railroads.ui.pixel.ground_shader): the buildings, stations, trees and rocks, and the track.

Each chunk's texture is made here, as big as the chunk shows on screen, and every pixel of it is
drawn at that size, so up close nothing is a smaller picture blown up into squares. The ground,
woods, fields and yards are laid first (GroundShader.dress_onto), or the ground the CPU worked out
finely where hills and mountains rise; then the sprites drawn under the track, the track, the rest
of the sprites, back to front, and over them the maglev guideways, cut out where something stands
before them (Scenery.before_guideways), as the CPU stands it all (PixelWorld.render). Only the near
sides of bridges come on a texture of their own, cut out under all that stands or runs over them,
for the trains on the bridges to be drawn behind them (NearSides).

Sprites come from the sheet drawn at exactly as many pixels to an art pixel as the screen shows
(railroads.ui.pixel.sheet.DENSITIES), so a sprite pixel is a screen pixel at every zoom: the same
model drawn at the size it is seen, never a coarser picture blown up nor a finer one shrunk, but
for the moments a browser is still bringing the sheet a zoom needs (sheet.drawn_densities). Only
the sprites a chunk shows are unpacked and put on the graphics card, on pages of the sheet's own,
the first time a chunk stands them.

The track is laid out by the CPU, away from the frames, as triangles (TrackArt.shapes), which
the graphics card draws a few times finer than shown and averages down, as the CPU averages its
picture of the track, blown up smoothly where the chunk shows more pixels to an art pixel than
it is laid out at (railroads.ui.pixel.world.TRACK_FINEST), and hides behind raised ground in
front of it as the CPU does
(PixelWorld._lay_lifted_track): where the ground showing lies further down the map than the
track is lifted, by more than HIDDEN_BEYOND. Sprites behind peaks (Scenery.behind_peaks) show
through raised ground in front of them as through mist (MIST), where the CPU finds it in front
the same way (PixelWorld._through_mist): what lies flat by how far it is lifted, and what stands
by where its foot is."""

import ctypes
import math
import time
from collections import OrderedDict
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from railroads.ui.iso_camera import TILT
from railroads.ui.pixel import relief, track_ribbons
from railroads.ui.pixel.gl_util import (
    GL,
    HEADER,
    ChunkTexture,
    FrameBuffer,
    NearSides,
    Region,
    RenderTarget,
    cut_to,
    free_textures,
    gl_program,
    let_go,
    new_texture,
    restore_gl_state,
    saved_gl_state,
    use,
)
from railroads.ui.pixel.ground_glsl import VERTEX, glsl_number
from railroads.ui.pixel.ground_shader import ChunkInputs, GroundShader
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import ByteSheet, drawn_densities
from railroads.ui.pixel.track_art import (
    BALLAST,
    LOOK,
    MASONRY,
    PAINT,
    RUST,
    SHOULDER,
    STEEL,
    TIMBER,
    TRACK_SIZE,
    TrackShapes,
    widened,
)
from railroads.ui.pixel.track_glsl import track_source as ribbon_source
from railroads.ui.pixel.world import HIDDEN_BEYOND, MIST, MIST_SHARE, MIST_SHOWS

# Part of a chunk's texture, in its pixels: left, top, width and height.
type Box = tuple[int, int, int, int]

# How big a page of sprites on the graphics card is each way, and the picture the track is drawn
# into finely before it is averaged down: several of the biggest sprites fit on a page, and both
# stay well inside the biggest texture any graphics card takes.
PAGE = 2048
# How many sheets, and their pages on the graphics card, are kept: those of the closest zooms
# a screen shows, so zooming among them needn't load a sheet again.
SHEETS_KEPT = 3

GL_TRIANGLES = 0x0004
GL_ZERO = 0
GL_ONE = 1
GL_SRC_ALPHA = 0x0302
GL_ONE_MINUS_SRC_ALPHA = 0x0303
GL_FUNC_ADD = 0x8006
GL_MAX = 0x8008
GL_COLOR_BUFFER_BIT = 0x4000
GL_DYNAMIC_DRAW = 0x88E8

# What a sprite's vertices tell SPRITE of one behind peaks: that it lies flat, stands, or is a tree
# or rocks (Scenery.wild), hidden there rather than misted.
BEHIND_FLAT = 1.0
BEHIND_STANDING = 2.0
BEHIND_WILD = 3.0

SPRITE_VERTEX = """layout(location = 0) in vec2 corner;
layout(location = 1) in vec2 texel;
layout(location = 2) in vec3 ground;
uniform vec2 origin;
uniform vec2 size;
out vec2 at;
out vec2 spot;
flat out vec3 behind;
void main() {
    at = texel;
    spot = corner;
    behind = ground;
    gl_Position = vec4((corner - origin) / size * 2.0 - 1.0, 0.0, 1.0);
}
"""

# A sprite's pixel under each screen pixel, premultiplied by its alpha, to lay over the chunk; of
# a sprite behind peaks, misted where raised ground stands in front of it (MIST), found as TRACK
# finds the track hidden (PixelWorld._through_mist), or hidden itself if it is a tree or rocks.
# `behind` holds whether it is behind peaks (BEHIND_FLAT lying flat, BEHIND_STANDING standing,
# BEHIND_WILD a tree or rocks, 0 not), how many art pixels it is lifted and the row of art pixels
# its foot shows at: a pixel is behind the ground where the ground showing (`sources`,
# GroundShader's SHOWN), blended between the art pixels round it so a ridge cuts what stands
# behind it without steps, lies further down the map than the sprite is lifted, plus how far above
# its foot the pixel lies for what stands, by more than HIDDEN_BEYOND.
SPRITE = """in vec2 at;
in vec2 spot;
flat in vec3 behind;
out vec4 colour;
uniform int scale;
uniform ivec2 chunk_origin;
uniform highp sampler2D page;
uniform highp sampler2D sources;

float rows_down(vec2 art) {
    vec2 c = art - 0.5;
    ivec2 c0 = ivec2(floor(c));
    vec2 t = c - vec2(c0);
    ivec2 last = textureSize(sources, 0) - 1;
    float rows[4];
    for (int n = 0; n < 4; n++) {
        ivec2 there = clamp(c0 + ivec2(n % 2, n / 2) + 1, ivec2(0), last);
        rows[n] = texelFetch(sources, there, 0).x;
    }
    return mix(mix(rows[0], rows[1], t.x), mix(rows[2], rows[3], t.x), t.y);
}

void main() {
    vec4 pixel = texelFetch(page, ivec2(floor(at)), 0);
    if (behind.x > 0.5 && pixel.a > 0.0) {
        vec2 art = spot / float(scale);
        float reach = behind.y + @HIDDEN_BEYOND@;
        if (behind.x > 1.5) reach += max(behind.z - float(chunk_origin.y) - floor(art.y), 0.0);
        if (rows_down(art) > reach) {
            if (behind.x > 2.5) discard;
            pixel.rgb = mix(pixel.rgb, @MIST@, @MIST_SHARE@);
            pixel.a *= @MIST_SHOWS@;
        }
    }
    colour = vec4(pixel.rgb * pixel.a, pixel.a);
}
"""

SHAPE_VERTEX = """layout(location = 0) in vec2 corner;
layout(location = 1) in vec4 paint;
layout(location = 2) in vec3 made;
uniform vec2 origin;
uniform vec2 size;
out vec4 painted;
out vec2 at;
out float across;
out float seed;
flat out float material;
void main() {
    painted = paint;
    at = corner;
    across = made.x;
    seed = made.y;
    material = made.z;
    gl_Position = vec4((corner - origin) / size * 2.0 - 1.0, 0.0, 1.0);
}
"""

# The track as a model railway's: its colour premultiplied by its alpha (shadows are see-through),
# with the look of what it is made of (railroads.ui.pixel.track_art.materials), worked out from
# where each pixel lies on the map, so it is the same at every zoom, and from how far across its
# strip or line it lies, which gives each its edges lit on the side facing the light from the top
# left of the screen and shaded on the other (`toward`). The track itself, its banks, ballast,
# sleepers and rails, is worked out from how far along and across it each pixel lies, in metres
# (`track`, railroads.ui.pixel.track_glsl), over the ground already drawn under it (`under`).
# Ballast elsewhere, as on islands between tracks, is the same stones, darker and browner between
# the sleepers. Bridges are built of stone blocks laid in courses, each block its own shade, with
# darker mortar between them, of timber, or of steel and concrete painted matte and weathered in
# streaks running down them.
SHAPE = """in vec4 painted;
in vec2 at;
in float across;
in float seed;
flat in float material;
uniform vec2 chunk_art;
uniform float fine_per_art;
uniform highp sampler2D under;
uniform float to_under;
out vec4 colour;

float hash(ivec2 p, uint salt) {
    uvec2 q = uvec2(p) * uvec2(1597334673u, 3812015801u);
    uint n = (q.x ^ q.y ^ salt) * 1597334673u;
    n ^= n >> 16;
    n *= 2246822519u;
    n ^= n >> 13;
    return float(n) / 4294967295.0;
}

float noise(vec2 p, uint salt) {
    ivec2 corner = ivec2(floor(p));
    vec2 f = p - vec2(corner);
    f = f * f * (3.0 - 2.0 * f);
    return mix(
        mix(hash(corner, salt), hash(corner + ivec2(1, 0), salt), f.x),
        mix(hash(corner + ivec2(0, 1), salt), hash(corner + ivec2(1, 1), salt), f.x),
        f.y);
}

@TRACK@
void main() {
    vec3 rgb = painted.rgb;
    float alpha = painted.a;
    int made = int(material + 0.5);
    vec2 art = chunk_art + at / fine_per_art;
    if (made >= @BED@) {
        ivec2 last = textureSize(under, 0) - 1;
        vec3 below = texelFetch(under, clamp(ivec2(at * to_under), ivec2(0), last), 0).rgb;
        colour = track(made, painted.xy, painted.z > 0.5, art, seed, at / shown, below);
        return;
    }
    float side = abs(across);
    vec2 slope = vec2(dFdx(across), dFdy(across));
    float facing = 0.0;
    if (dot(slope, slope) > 0.0) facing = dot(normalize(slope), @LIGHT@);
    float toward = across * facing;
    if (made == @BALLAST@ || made == @SHOULDER@) {
        rgb = stones(art, rgb);
        if (made == @BALLAST@) {
            float inner = 1.0 - smoothstep(0.5, 0.85, side);
            rgb *= (1.0 - @CRIB@ * inner) * mix(vec3(1.0), vec3(1.03, 0.96, 0.89), inner);
        }
    } else if (made == @TIMBER@) {
        float bevel = toward * smoothstep(0.45, 1.0, side);
        float stripe = hash(ivec2(int(floor((across + 1.0) * 2.5)), int(seed * 997.0)), 10u);
        float speck = hash(ivec2(floor(art * 40.0)), 5u);
        rgb *= (0.8 + 0.4 * seed) * (0.9 + 0.18 * stripe) * (0.94 + 0.1 * speck);
        rgb *= 1.0 + 0.3 * bevel;
    } else if (made == @MASONRY@) {
        vec2 grain = art * @BLOCKS@;
        float course = floor(grain.y);
        float x = grain.x + 0.5 * mod(course, 2.0);
        ivec2 block = ivec2(int(floor(x)), int(course));
        vec2 inside = vec2(fract(x), fract(grain.y));
        float joint = max(
            1.0 - smoothstep(0.0, 0.1, min(inside.x, 1.0 - inside.x)),
            1.0 - smoothstep(0.0, 0.16, min(inside.y, 1.0 - inside.y)));
        float speck = hash(ivec2(floor(art * 20.0)), 12u);
        rgb *= (0.86 + 0.24 * hash(block, 11u)) * (1.0 - 0.3 * joint) * (0.95 + 0.1 * speck);
    } else if (made == @PAINT@) {
        float speck = hash(ivec2(floor(art * 14.0)), 15u);
        float streak = hash(ivec2(floor(art * vec2(4.0, 0.7))), 16u);
        rgb *= (0.95 + 0.08 * speck) * (0.93 + 0.09 * streak);
    } else if (made == @RUST@) {
        rgb *= (0.85 + 0.3 * hash(ivec2(floor(art * 16.0)), 6u)) * (1.0 + 0.25 * toward);
    } else if (made == @STEEL@) {
        rgb *= 0.78 + 0.32 * smoothstep(-0.6, 0.8, toward);
    }
    colour = vec4(rgb * alpha, alpha);
}
"""
# How many stone blocks of a bridge lie along an art pixel and how many courses of them up it.
BLOCKS = (1.6, 2.8)
# Where the light comes from, as a way across the screen.
LIGHT = (-0.7071, -0.7071)

LIFT_VERTEX = """layout(location = 0) in vec2 corner;
layout(location = 1) in float lift;
uniform vec2 origin;
uniform vec2 size;
out float lifted;
void main() {
    lifted = lift;
    gl_Position = vec4((corner - origin) / size * 2.0 - 1.0, 0.0, 1.0);
}
"""

# How far the track is lifted, as a share of MOST_LIFT, kept the highest where several stretches
# cover a pixel (blended by GL_MAX), as TrackArt's picture of the heights keeps it.
LIFT = """in float lifted;
out vec4 colour;
void main() {
    colour = vec4(lifted / @MOST_LIFT@, 0.0, 0.0, 1.0);
}
"""

# The track drawn finely averaged down to the pixels it was laid out at, the pixel of the chunk
# taking those round it blended by how near each is, as a picture blown up smoothly is (`blown`
# pixels of the chunk to one laid out, one where they are as many); shown only where the art pixel
# under it lies on the map and the raised ground showing there lies no further down the map than
# the track is lifted, by more than HIDDEN_BEYOND (PixelWorld._lay_lifted_track).
TRACK = """out vec4 colour;
uniform ivec2 drawn_origin;
uniform float blown;
uniform int quality;
uniform int scale;
uniform ivec2 chunk_origin;
uniform ivec2 relief_origin;
uniform ivec2 woods_origin;
uniform float metres_per_pixel;
uniform highp sampler2D fine;
uniform highp sampler2D heights;
uniform highp sampler2D relief;
uniform highp sampler2D wooded;

float lift_at(ivec2 art) {
    float rise = texelFetch(relief, art - relief_origin, 0).x;
    return clamp(rise / metres_per_pixel * @EXAGGERATION@ * @TILT@, 0.0, @MOST_LIFT@);
}

void main() {
    ivec2 pixel = ivec2(floor(gl_FragCoord.xy));
    vec2 drawn = (vec2(pixel) + 0.5) / blown - 0.5;
    ivec2 nearest = ivec2(floor(drawn));
    vec2 between = drawn - vec2(nearest);
    vec4 sum = vec4(0.0);
    float lift = 0.0;
    for (int j = 0; j < 2; j++) {
        for (int i = 0; i < 2; i++) {
            float near = (i == 0 ? 1.0 - between.x : between.x)
                * (j == 0 ? 1.0 - between.y : between.y);
            if (near <= 0.0) continue;
            ivec2 at = (nearest + ivec2(i, j) - drawn_origin) * quality;
            for (int dy = 0; dy < quality; dy++) {
                for (int dx = 0; dx < quality; dx++) {
                    sum += near * texelFetch(fine, at + ivec2(dx, dy), 0);
                    lift = max(lift, texelFetch(heights, at + ivec2(dx, dy), 0).r);
                }
            }
        }
    }
    if (sum.a == 0.0) discard;
    ivec2 art = chunk_origin + pixel / scale;
    int offset = 0;
    for (int d = 1; d <= @MOST_LIFT_ROWS@; d++) {
        if (floor(lift_at(art + ivec2(0, d))) >= float(d)) offset = d;
    }
    bool inside = texelFetch(wooded, art + ivec2(0, offset) - woods_origin, 0).b > 0.5;
    bool seen = float(offset) <= lift * @MOST_LIFT@ + @HIDDEN_BEYOND@;
    colour = inside && seen ? sum / float(quality * quality) : vec4(0.0);
}
"""

# The chunk made premultiplied by its alpha turned into the texture shown, which is not: the
# whole of it, or the part of it from `offset` on.
FINISH = """out vec4 colour;
uniform highp sampler2D made;
uniform ivec2 offset;
void main() {
    vec4 pixel = texelFetch(made, ivec2(floor(gl_FragCoord.xy)) + offset, 0);
    colour = pixel.a > 0.0 ? vec4(clamp(pixel.rgb / pixel.a, 0.0, 1.0), pixel.a) : vec4(0.0);
}
"""


def fill_names(source: str) -> str:
    names = {
        "EXAGGERATION": glsl_number(relief.EXAGGERATION),
        "TILT": glsl_number(TILT),
        "MOST_LIFT": glsl_number(relief.MOST_LIFT),
        "MOST_LIFT_ROWS": str(relief.MOST_LIFT),
        "HIDDEN_BEYOND": glsl_number(HIDDEN_BEYOND),
        "MIST": "vec3({}, {}, {})".format(*(glsl_number(c / 255) for c in MIST)),
        "MIST_SHARE": glsl_number(MIST_SHARE),
        "MIST_SHOWS": glsl_number(MIST_SHOWS),
    }
    for name, value in names.items():
        source = source.replace(f"@{name}@", value)
    assert "@" not in source
    return source


def shape_source() -> str:
    """The shader drawing the track's triangles with the look of what they are made of
    (SHAPE), as the track's LOOK has them."""
    look = LOOK
    names = {
        "BALLAST": str(BALLAST),
        "SHOULDER": str(SHOULDER),
        "TIMBER": str(TIMBER),
        "MASONRY": str(MASONRY),
        "PAINT": str(PAINT),
        "BLOCKS": "vec2({}, {})".format(*map(glsl_number, BLOCKS)),
        "RUST": str(RUST),
        "STEEL": str(STEEL),
        "CRIB": glsl_number(look.crib),
        "LIGHT": "vec2({}, {})".format(*map(glsl_number, LIGHT)),
    }
    source = SHAPE
    names = {"TRACK": ribbon_source(), "BED": str(track_ribbons.BED), **names}
    for name, value in names.items():
        source = source.replace(f"@{name}@", value)
    assert "@" not in source
    return source


def track_source() -> str:
    """The shader averaging the track down and hiding it behind raised ground (TRACK)."""
    return fill_names(TRACK)


def sprite_source() -> str:
    """The shader laying sprites, hiding those behind peaks behind raised ground (SPRITE)."""
    return fill_names(SPRITE)


def lift_source() -> str:
    return fill_names(LIFT)


def sheet_for(scale: int, densities: tuple[int, ...] | None = None) -> int:
    """The sheet a chunk shown `scale` pixels to an art pixel stands its sprites from: of the
    `densities` here (drawn_densities by default), the one drawn at that scale, or the finest
    whose pixels blow up evenly to it."""
    here = drawn_densities() if densities is None else densities
    return max(density for density in here if scale % density == 0)


@dataclass(frozen=True)
class Standing:
    """The sprites standing in a chunk, back to front, with those drawn under the track first:
    each one's sprite, the corner of its box in the chunk's pixels, and its width and height
    there, how many of them stand under the track, and for each what `behind` tells SPRITE of it
    (Scenery.behind_peaks, Scenery.flat and Scenery.wild), how many art pixels it is lifted
    (Scenery.lift), the row of art pixels its foot shows at and whether it stands before the
    maglev guideways there (Scenery.before_guideways)."""

    sprite: npt.NDArray[np.int64]
    corner: npt.NDArray[np.int64]
    size: npt.NDArray[np.int64]
    under: int
    behind: npt.NDArray[np.float64]
    lift: npt.NDArray[np.int64]
    foot: npt.NDArray[np.int64]
    before: npt.NDArray[np.bool_]


def standing(
    scenery: Scenery,
    sizes: npt.NDArray[np.int64],
    anchors: npt.NDArray[np.int64],
    chunk: tuple[int, int],
    scale: int,
    times: int,
) -> Standing:
    """What stands in a chunk shown `scale` pixels to an art pixel, from sprites of `sizes` and
    `anchors` each blown up `times` times, as PixelWorld._stand_scenery finds it."""
    left, top = chunk[0] * CHUNK, chunk[1] * CHUNK
    sprite = scenery.sprite
    x0 = np.rint((scenery.x - left) * scale) - anchors[sprite, 0] * times
    y0 = np.rint((scenery.y - scenery.lift - top) * scale) - anchors[sprite, 1] * times
    w, h = sizes[sprite, 0] * times, sizes[sprite, 1] * times
    span = CHUNK * scale
    over = (x0 < span) & (x0 + w > 0) & (y0 < span) & (y0 + h > 0)
    under = np.flatnonzero(over & scenery.under_track)
    order = np.concatenate([under, np.flatnonzero(over & ~scenery.under_track)])
    corner = np.stack([x0[order], y0[order]], axis=-1).astype(np.int64)
    size = np.stack([w[order], h[order]], axis=-1).astype(np.int64)
    lift = scenery.lift[order].astype(np.int64)
    foot = scenery.y[order].astype(np.int64) - lift
    standing_as = np.where(scenery.wild, BEHIND_WILD, BEHIND_STANDING)
    standing_as = np.where(scenery.flat, BEHIND_FLAT, standing_as)
    return Standing(
        sprite[order].astype(np.int64),
        corner,
        size,
        len(under),
        (standing_as * scenery.behind_peaks)[order],
        lift,
        foot,
        scenery.before_guideways[order],
    )


def around(parts: tuple[Box, ...], span: int) -> Region | None:
    """The smallest region of a chunk's texture `span` pixels each way holding all these parts
    of it; None for the whole of it, or for no parts, which stand for the whole."""
    if not parts:
        return None
    left = min(part[0] for part in parts)
    top = min(part[1] for part in parts)
    right = max(part[0] + part[2] for part in parts)
    bottom = max(part[1] + part[3] for part in parts)
    if (left, top, right, bottom) == (0, 0, span, span):
        return None
    return left, top, right - left, bottom - top


def common(one: Box, other: Box) -> Box | None:
    """The pixels two boxes share, if any."""
    left, top = max(one[0], other[0]), max(one[1], other[1])
    right = min(one[0] + one[2], other[0] + other[2])
    bottom = min(one[1] + one[3], other[1] + other[3])
    return (left, top, right - left, bottom - top) if left < right and top < bottom else None


def _overlap(one: Box, other: Box) -> bool:
    return (
        one[0] < other[0] + other[2]
        and other[0] < one[0] + one[2]
        and one[1] < other[1] + other[3]
        and other[1] < one[1] + one[3]
    )


def tiles(span: int, step: int, box: tuple[float, float, float, float]) -> list[tuple]:
    """The parts of a chunk `span` pixels each way the track is drawn finely in, one at a time,
    each `step` pixels each way at the most: as left, top, width and height in the chunk's
    pixels, those overlapping `box` (left, top, right, bottom) only."""
    found = []
    for top in range(0, span, step):
        for left in range(0, span, step):
            width, height = min(step, span - left), min(step, span - top)
            if box[0] < left + width and box[2] > left and box[1] < top + height and box[3] > top:
                found.append((left, top, width, height))
    return found


class _Pages:
    """One sheet's sprites put on pages on the graphics card as they are first stood, in rows
    across each page."""

    def __init__(self, sheet: ByteSheet) -> None:
        self.sheet = sheet
        self.textures: list[int] = []
        self._places: dict[int, tuple[int, int, int]] = {}
        self._x = self._y = self._row = 0

    def has(self, sprite: int) -> bool:
        return sprite in self._places

    def place(self, sprite: int) -> tuple[int, int, int]:
        """The page a sprite is on and where it starts there, putting it on one first."""
        found = self._places.get(sprite)
        if found is not None:
            return found
        pixels = np.ascontiguousarray(self.sheet.pixels[sprite])
        h, w = pixels.shape[:2]
        if self._x + w > PAGE:
            self._x, self._y, self._row = 0, self._y + self._row, 0
        if not self.textures or self._y + h > PAGE:
            self.textures.append(new_texture())
            GL.glTexImage2D(
                GL.GL_TEXTURE_2D,
                0,
                GL.GL_RGBA8,
                PAGE,
                PAGE,
                0,
                GL.GL_RGBA,
                GL.GL_UNSIGNED_BYTE,
                None,
            )
            self._x = self._y = self._row = 0
        page = len(self.textures) - 1
        GL.glBindTexture(GL.GL_TEXTURE_2D, self.textures[page])
        GL.glTexSubImage2D(
            GL.GL_TEXTURE_2D, 0, self._x, self._y, w, h, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, pixels
        )
        found = self._places[sprite] = (page, self._x, self._y)
        self._x += w
        self._row = max(self._row, h)
        return found

    def free(self) -> None:
        if self.textures:
            GL.glDeleteTextures(len(self.textures), self.textures)
        self.textures = []

    def __del__(self) -> None:
        let_go(*self.textures)


class _Geometry:
    """A buffer of vertices with how its program reads them, refilled for each chunk."""

    def __init__(self, layout: tuple[int, ...]) -> None:
        self.vao = GL.glGenVertexArrays(1)
        self.buffer = GL.glGenBuffers(1)
        self.count = 0
        GL.glBindVertexArray(self.vao)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.buffer)
        stride = sum(layout) * 4
        offset = 0
        for index, floats in enumerate(layout):
            GL.glEnableVertexAttribArray(index)
            GL.glVertexAttribPointer(
                index, floats, GL.GL_FLOAT, GL.GL_FALSE, stride, ctypes.c_void_p(offset)
            )
            offset += floats * 4
        GL.glBindVertexArray(0)

    def fill(self, vertices: npt.NDArray[np.float32]) -> None:
        data = np.ascontiguousarray(vertices, dtype=np.float32)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.buffer)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, data.nbytes, data, GL_DYNAMIC_DRAW)
        self.count = len(data)


@dataclass(frozen=True)
class _Programs:
    sprite: int
    shape: int
    lift: int
    track: int
    finish: int


class StandShader:
    """Makes chunks' textures with what stands on them (`stand`), over the ground `ground`
    draws, from the sheets `sheets` loads at each of DENSITIES."""

    def __init__(
        self, programs: _Programs, ground: GroundShader, sheets: Callable[[int], ByteSheet]
    ) -> None:
        self._programs = programs
        self._ground = ground
        self._sheets = sheets
        self._pages: OrderedDict[int, _Pages] = OrderedDict()
        self._made = RenderTarget()
        self._fine = RenderTarget()
        self._heights = RenderTarget()
        self._out = GL.glGenFramebuffers(1)
        self._sprites = _Geometry((2, 2, 3))
        self._shapes = _Geometry((2, 4, 3))
        self._lifts = _Geometry((2, 1))

    @staticmethod
    def program_sources() -> list[tuple[str, str]]:
        """The vertex and fragment shader of each of its programs, in _Programs' order."""
        return [
            (HEADER + SPRITE_VERTEX, HEADER + sprite_source()),
            (HEADER + SHAPE_VERTEX, HEADER + shape_source()),
            (HEADER + LIFT_VERTEX, HEADER + lift_source()),
            (HEADER + VERTEX, HEADER + track_source()),
            (HEADER + VERTEX, HEADER + FINISH),
        ]

    @classmethod
    def make(
        cls, ground: GroundShader | None, sheets: Callable[[int], ByteSheet]
    ) -> StandShader | None:
        """The shaders standing what stands on the map over the ground `ground` draws, or None
        where there is no ground shader or the graphics card refuses these."""
        if ground is None or GL is None:
            return None
        try:
            programs = _Programs(*(gl_program(*sources) for sources in cls.program_sources()))
            shader = cls(programs, ground, sheets)
            shader._fine.fit(PAGE, PAGE)
            shader._heights.fit(PAGE, PAGE)
            return shader
        except Exception:  # noqa: BLE001 - any GL failure means the CPU draws what stands
            return None

    def stand(
        self,
        chunk: tuple[int, int],
        scale: int,
        k: int,
        scenery: Scenery,
        track: npt.NDArray[np.uint8],
        ground: npt.NDArray[np.uint8] | None = None,
        parts: tuple[Box, ...] = (),
    ) -> list[ChunkTexture]:
        """A chunk's texture, `scale` pixels to an art pixel: what lies on its ground drawn `k`
        pixels to an art pixel and blown up to `scale`, or `ground` if the CPU drew it, with
        everything in `scenery` standing in the chunk and the track (`track`, as
        TrackShapes.packed) over it. The whole of it, or each of its `parts` (boxes of its
        pixels: left, top, width and height) a texture of its own, the graphics card drawing
        only the pixels round them. The near sides of its bridges, cut out where something
        stands before them, come with each texture on one of their own (NearSides)."""
        free_textures()
        pages = self.pages(sheet_for(scale))
        span = CHUNK * scale
        times = scale // k
        region = around(parts, span)
        ground_shader = self._ground
        ground_shader.lay_surfaces(chunk, k)
        self._made.fit(span, span)
        if ground is None:
            ground_shader.dress_onto(self._made, chunk, k, times, region)
        else:
            ground_shader.blow_up_onto(self._made, ground, span // ground.shape[1], region)
            ground_shader.dress_onto(self._made, chunk, k, times, region, paving=True)
        inputs = ground_shader.chunk_inputs(chunk)
        laid = standing_in(pages, scenery, chunk, scale)
        self._stand_sprites(laid, span, scale, inputs, 0, laid.under, region)
        shapes = TrackShapes.unpacked(track)
        ground_track, guideways = np.split(shapes.triangles, [shapes.guideways])
        self._lay_track(shapes, ground_track, span, inputs, region)
        self._stand_sprites(laid, span, scale, inputs, laid.under, len(laid.sprite), region)
        self._lay_track(shapes, guideways, span, inputs, region, laid.only(laid.before))
        boxes = parts or ((0, 0, span, span),)
        made = [self._finished(box) for box in boxes]
        if len(shapes.near):
            # What stands before the track stands before the bridges it runs on too.
            before = laid.only(np.arange(len(laid.sprite)) >= laid.under)
            self._clear(self._made)
            lying = self._lay_track(shapes, shapes.near, span, inputs, region, before, guideways)
            for texture, box in zip(made, boxes, strict=True):
                texture.near = self._near_sides(box, lying)
        return made

    def _near_sides(self, part: Box, lying: Box) -> NearSides | None:
        """The near sides of bridges just laid, `lying` within a box of the chunk's pixels, as
        far as they show in this part of it."""
        box = common(part, lying)
        if box is None:
            return None
        (left, top, width, height), (x, y, across, down) = part, box
        shares = (x - left) / width, (y - top) / height
        shares += (x + across - left) / width, (y + down - top) / height
        return NearSides(self._finished(box), shares)

    def unpack(self, chunk: tuple[int, int], scale: int, scenery: Scenery, until: float) -> bool:
        """Puts the sprites standing in a chunk on the pages they are drawn from, one after
        another while time.perf_counter() is before `until`, one at least, so `stand` need not
        unpack them all at once; returns whether all of them are there."""
        pages = self.pages(sheet_for(scale))
        sheet = pages.sheet
        times = scale // sheet_for(scale)
        laid = standing(scenery, sheet.sizes, sheet.anchors, chunk, scale, times)
        missing = [one for one in np.unique(laid.sprite).tolist() if not pages.has(one)]
        for placed, sprite in enumerate(missing, start=1):
            pages.place(sprite)
            if time.perf_counter() >= until:
                return placed == len(missing)
        return True

    def pages(self, density: int) -> _Pages:
        """The pages of the sheet drawn at `density`, loading it the first time, and letting go
        of the sheets used longest ago beyond SHEETS_KEPT."""
        pages = self._pages.get(density)
        if pages is None:
            pages = self._pages[density] = _Pages(self._sheets(density))
            while len(self._pages) > SHEETS_KEPT:
                self._pages.popitem(last=False)[1].free()
        self._pages.move_to_end(density)
        return pages

    def _stand_sprites(
        self,
        laid: _Laid,
        span: int,
        scale: int,
        inputs: ChunkInputs,
        first: int,
        last: int,
        region: Region | None,
    ) -> None:
        if first == last:
            return
        vertices, runs = laid.vertices[first * 6 : last * 6], laid.runs(first, last)
        self._sprites.fill(vertices)
        uniforms = self._sprite_uniforms((0.0, 0.0), (float(span), float(span)), scale, inputs)
        start, count, texture = runs[0]
        self._draw(
            FrameBuffer(self._made.framebuffer, (span, span)),
            (0, 0, span, span),
            self._programs.sprite,
            uniforms,
            (texture, inputs.sources),
            self._sprites,
            (start, count),
            (GL_FUNC_ADD, GL_ONE, GL_ONE_MINUS_SRC_ALPHA),
            region,
            runs[1:],
        )

    @staticmethod
    def _sprite_uniforms(
        origin: tuple[float, float], size: tuple[float, float], scale: int, inputs: ChunkInputs
    ) -> dict[str, tuple[str, tuple]]:
        """What SPRITE is told to draw the part of a chunk `size` pixels big from `origin`."""
        return {
            "origin": ("2f", origin),
            "size": ("2f", size),
            "scale": ("1i", (scale,)),
            "chunk_origin": ("2i", inputs.chunk_origin),
            "page": ("1i", (0,)),
            "sources": ("1i", (1,)),
        }

    def _lay_track(
        self,
        shapes: TrackShapes,
        triangles: npt.NDArray[np.float32],
        span: int,
        inputs: ChunkInputs,
        region: Region | None,
        before: _Laid | None = None,
        over: npt.NDArray[np.float32] | None = None,
    ) -> Box:
        """Draws these triangles of the track's `shapes`, cut out where the sprites `before`
        them stand and where others lie `over` them; returns the box they lie in, in the
        chunk's pixels, which may reach out of it."""
        if not len(triangles):
            return 0, 0, 0, 0
        q = shapes.quality
        blown = span / (CHUNK * shapes.scale)
        corners = triangles[:, :2] / q * blown
        box = (*(corners.min(axis=0) - blown), *(corners.max(axis=0) + blown))
        laid = tiles(span, int((PAGE // q - 2) * blown), box)
        if region is not None:
            laid = [tile for tile in laid if _overlap(tile, region)]
        own = len(triangles)
        self._shapes.fill(triangles if over is None else np.concatenate([triangles, over]))
        self._lifts.fill(shapes.lifts)
        cut: list[tuple[int, int, int]] = []
        if before is not None and len(before.sprite):
            cut = before.runs(0, len(before.sprite))
            self._sprites.fill(before.vertices)
        add = (GL_FUNC_ADD, GL_ONE, GL_ONE_MINUS_SRC_ALPHA)
        for left, top, width, height in laid:
            first, last = (
                [math.floor((v + 0.5) / blown - 0.5) + extra for v in corner]
                for corner, extra in (((left, top), 0), ((left + width - 1, top + height - 1), 1))
            )
            across, down = ((last[k] - first[k] + 1) * q for k in (0, 1))
            fine = (0, 0, across, down)
            place = {
                "origin": ("2f", (float(first[0] * q), float(first[1] * q))),
                "size": ("2f", (float(across), float(down))),
            }
            looks = place | {
                "chunk_art": ("2f", tuple(float(v) for v in inputs.chunk_origin)),
                "fine_per_art": ("1f", (float(shapes.scale * q),)),
                "metre": (
                    "1f",
                    (
                        track_ribbons.cells_to_pixels(
                            shapes.scale * q, widened(shapes.scale) / TRACK_SIZE
                        ),
                    ),
                ),
                "shown": ("1f", (float(q),)),
                "under": ("1i", (0,)),
                "to_under": ("1f", (blown / q,)),
            }
            self._clear(self._fine)
            self._draw(
                self._fine,
                fine,
                self._programs.shape,
                looks,
                (self._made.texture,),
                self._shapes,
                (0, own),
                (GL_FUNC_ADD, GL_ONE, GL_ONE_MINUS_SRC_ALPHA),
            )
            if self._shapes.count > own:
                self._draw(
                    self._fine,
                    fine,
                    self._programs.shape,
                    looks,
                    (self._made.texture,),
                    self._shapes,
                    (own, self._shapes.count - own),
                    (GL_FUNC_ADD, GL_ZERO, GL_ONE_MINUS_SRC_ALPHA),
                )
            if cut:
                start, count, texture = cut[0]
                self._draw(
                    self._fine,
                    fine,
                    self._programs.sprite,
                    self._sprite_uniforms(
                        (first[0] * blown, first[1] * blown),
                        (across / q * blown, down / q * blown),
                        span // CHUNK,
                        inputs,
                    ),
                    (texture, inputs.sources),
                    self._sprites,
                    (start, count),
                    (GL_FUNC_ADD, GL_ZERO, GL_ONE_MINUS_SRC_ALPHA),
                    more=cut[1:],
                )
            self._clear(self._heights)
            if self._lifts.count:
                self._draw(
                    self._heights,
                    fine,
                    self._programs.lift,
                    place,
                    (),
                    self._lifts,
                    (0, self._lifts.count),
                    (GL_MAX, GL_ONE, GL_ONE),
                )
            uniforms = {
                "drawn_origin": ("2i", tuple(first)),
                "blown": ("1f", (blown,)),
                "quality": ("1i", (q,)),
                "scale": ("1i", (span // CHUNK,)),
                "chunk_origin": ("2i", inputs.chunk_origin),
                "relief_origin": ("2i", inputs.relief_origin),
                "woods_origin": ("2i", inputs.woods_origin),
                "metres_per_pixel": ("1f", (inputs.metres_per_pixel,)),
                "fine": ("1i", (0,)),
                "heights": ("1i", (1,)),
                "relief": ("1i", (2,)),
                "wooded": ("1i", (3,)),
            }
            textures = (self._fine.texture, self._heights.texture, inputs.relief, inputs.wooded)
            self._draw(
                FrameBuffer(self._made.framebuffer, (span, span)),
                (left, top, width, height),
                self._programs.track,
                uniforms,
                textures,
                None,
                (0, 4),
                add,
                region,
            )
        left, top, right, bottom = box
        x, y = math.floor(left), math.floor(top)
        return x, y, math.ceil(right) - x, math.ceil(bottom) - y

    def _finished(self, box: Box) -> ChunkTexture:
        left, top, width, height = box
        texture = new_texture()
        GL.glTexImage2D(
            GL.GL_TEXTURE_2D,
            0,
            GL.GL_RGBA8,
            width,
            height,
            0,
            GL.GL_RGBA,
            GL.GL_UNSIGNED_BYTE,
            None,
        )
        saved = GL.glGetIntegerv(GL.GL_FRAMEBUFFER_BINDING)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self._out)
        GL.glFramebufferTexture2D(
            GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, texture, 0
        )
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, int(saved))
        uniforms = {"made": ("1i", (0,)), "offset": ("2i", (left, top))}
        self._draw(
            FrameBuffer(self._out, (width, height)),
            (0, 0, width, height),
            self._programs.finish,
            uniforms,
            (self._made.texture,),
            None,
            (0, 4),
            None,
        )
        return ChunkTexture(texture)

    def _clear(self, target: RenderTarget) -> None:
        saved = saved_gl_state()
        try:
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, target.framebuffer)
            GL.glDisable(GL.GL_SCISSOR_TEST)
            GL.glClearColor(0.0, 0.0, 0.0, 0.0)
            GL.glClear(GL_COLOR_BUFFER_BIT)
        finally:
            restore_gl_state(saved)

    def _draw(
        self,
        target: RenderTarget | FrameBuffer,
        viewport: tuple[int, int, int, int],
        program: int,
        uniforms: dict[str, tuple[str, tuple]],
        inputs: tuple[int, ...],
        geometry: _Geometry | None,
        vertices: tuple[int, int],
        blend: tuple[int, int, int] | None,
        region: Region | None = None,
        more: Sequence[tuple[int, int, int]] = (),
    ) -> None:
        """Draws `vertices` (first and count) of `geometry` as triangles with `program` into
        `viewport` of `target`, or the whole viewport without geometry, blended by `blend`
        (equation, source and destination factors) or over what is there; with `region` only
        into those of its pixels. Then draws `more` of the geometry the same way, each run's
        first vertex and count with another texture in place of the first of `inputs`."""
        saved = saved_gl_state()
        try:
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, target.framebuffer)
            GL.glViewport(*viewport)
            cut_to(region)
            if blend is None:
                GL.glDisable(GL.GL_BLEND)
            else:
                GL.glEnable(GL.GL_BLEND)
                GL.glBlendEquation(blend[0])
                GL.glBlendFunc(blend[1], blend[2])
            use(program, uniforms, inputs)
            if geometry is None:
                GL.glBindVertexArray(self._ground._vao)
                GL.glDrawArrays(GL.GL_TRIANGLE_STRIP, *vertices)
            else:
                GL.glBindVertexArray(geometry.vao)
                GL.glDrawArrays(GL_TRIANGLES, *vertices)
                GL.glActiveTexture(GL.GL_TEXTURE0)
                for start, count, texture in more:
                    GL.glBindTexture(GL.GL_TEXTURE_2D, texture)
                    GL.glDrawArrays(GL_TRIANGLES, start, count)
        finally:
            GL.glBlendEquation(GL_FUNC_ADD)
            GL.glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            restore_gl_state(saved)


@dataclass(frozen=True)
class _Laid:
    """The sprites standing in a chunk (Standing) as the quads drawing them, six vertices each
    (SPRITE_VERTEX), with the page each is on."""

    vertices: npt.NDArray[np.float32]
    textures: npt.NDArray[np.int64]
    under: int
    sprite: npt.NDArray[np.int64]
    before: npt.NDArray[np.bool_]

    def only(self, these: npt.NDArray[np.bool_]) -> _Laid:
        """These of the sprites alone, none of them under the track."""
        vertices = self.vertices[np.repeat(these, 6)]
        return _Laid(vertices, self.textures[these], 0, self.sprite[these], self.before[these])

    def runs(self, first: int, last: int) -> list[tuple[int, int, int]]:
        """The sprites from `first` to `last` as runs on one page each: the first vertex of the
        run counted from `first`'s, how many vertices and the page's texture."""
        textures = self.textures[first:last]
        starts = np.flatnonzero(np.diff(textures, prepend=-1) != 0)
        ends = np.append(starts[1:], len(textures))
        return [
            (start * 6, (end - start) * 6, int(textures[start]))
            for start, end in zip(starts.tolist(), ends.tolist(), strict=True)
        ]


def standing_in(pages: _Pages, scenery: Scenery, chunk: tuple[int, int], scale: int) -> _Laid:
    """The sprites standing in a chunk shown `scale` pixels to an art pixel as quads from the
    pages of the sheet drawn for it, each sprite put on them first if it is not on them yet."""
    sheet = pages.sheet
    laid = standing(scenery, sheet.sizes, sheet.anchors, chunk, scale, scale // sheet_for(scale))
    vertices = np.zeros((len(laid.sprite) * 6, 7), dtype=np.float32)
    if not len(laid.sprite):
        none = np.zeros(0, dtype=np.int64)
        return _Laid(vertices, none, laid.under, laid.sprite, laid.before)
    looks, which = np.unique(laid.sprite, return_inverse=True)
    places = np.array([pages.place(sprite) for sprite in looks.tolist()], dtype=np.int64)[which]
    x0, y0 = laid.corner[:, 0], laid.corner[:, 1]
    x1, y1 = x0 + laid.size[:, 0], y0 + laid.size[:, 1]
    sizes = sheet.sizes[laid.sprite]
    u0, v0 = places[:, 1], places[:, 2]
    u1, v1 = u0 + sizes[:, 0], v0 + sizes[:, 1]
    corners = [(x0, y0, u0, v0), (x1, y0, u1, v0), (x1, y1, u1, v1)]
    corners += [(x0, y0, u0, v0), (x1, y1, u1, v1), (x0, y1, u0, v1)]
    for n, values in enumerate(corners):
        vertices[n::6] = np.stack([*values, laid.behind, laid.lift, laid.foot], axis=-1)
    textures = np.array(pages.textures, dtype=np.int64)[places[:, 0]]
    return _Laid(vertices, textures, laid.under, laid.sprite, laid.before)
