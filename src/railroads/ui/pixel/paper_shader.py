"""The schedule's map drawn by the graphics card as a railway map printed on paper: pale woods of
little trees, hills and mountains shaded from the upper left, seas and rivers with a thin line
along their shores, towns as the blocks of their houses, and the railway over it all, a ticked
line where track lies and a broad bronze one where the schedule runs. Land not bought yet is
fainter, and past the map's edge the paper is blank.

The graphics card gets a few bytes for every cell and works out every pixel from the cells round
it, so the map is as sharp at every zoom and nothing is painted beforehand. It is drawn into a
texture the size of the map whenever the view, the land or the railway changed, as the far map is
(railroads.ui.pixel.far_shader). PaperShader.make returns None where that can't run, for the map
to draw the railway on plain paper with imgui instead (railroads.ui.paper_land)."""

import ctypes
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from railroads.sim.tilemap import Relief, TileMap
from railroads.ui import palette
from railroads.ui.biomes import Biome, biome_grid
from railroads.ui.pixel.gl_util import (
    GL,
    HEADER,
    RenderTarget,
    gl_program,
    gl_state_kept,
    let_go,
    new_texture,
    use,
)
from railroads.ui.pixel.ground_glsl import HEX, fill_names, glsl_number
from railroads.ui.pixel.ground_glsl import VERTEX as WHOLE_TARGET
from railroads.ui.pixel.streams import STEPS, stream_links

# The inks of the map: the paper, what is drawn on the woods' green, the water with the line along
# its shore, the shade on the slopes away from the light and the light on those facing it, and the
# houses.
PAPER = (244, 236, 219)
WATER = (190, 211, 214)
SHORE = (112, 143, 154)
ROCK = (146, 127, 106)
LIT = (255, 252, 244)
HOUSES = (126, 92, 70)
# The paper's tint on every kind of land: woods are printed on over it.
TINTS = {
    Biome.SEA: PAPER,
    Biome.LAKE: PAPER,
    Biome.RIVER: PAPER,
    Biome.SNOW: (247, 245, 238),
    Biome.TUNDRA: (231, 230, 211),
    Biome.TAIGA: PAPER,
    Biome.BADLANDS: (237, 221, 192),
    Biome.GRASSLAND: PAPER,
    Biome.FOREST: PAPER,
    Biome.DESERT: (243, 223, 178),
    Biome.SAVANNA: (240, 227, 184),
    Biome.JUNGLE: PAPER,
    Biome.MOUNTAIN: (231, 220, 201),
}
# The green of each kind of wood and of its trees.
WOODS = {
    Biome.FOREST: ((216, 220, 182), (164, 177, 128)),
    Biome.TAIGA: ((205, 215, 192), (132, 155, 130)),
    Biome.JUNGLE: ((201, 215, 168), (134, 163, 106)),
}
# The grains of sand on deserts and the tufts on savannas.
SAND = (205, 176, 118)
TUFTS = (182, 170, 106)
# How far from a cell's middle it still tells on the land, in cells, which rounds the edges of what
# cells hold; how far the land wanders off the cells, and over how many of them.
REACH = 1.15
WANDER = 0.62
WANDER_OVER = 2.4
# How much of a pixel's land has to be wood or water for it to be drawn there.
WOOD_FROM, WATER_FROM = 0.5, 0.5
# How far apart trees stand, and the grains of sand and the tufts of grass, in points on the screen:
# from this to twice as far, whatever the zoom.
TREES_APART, SAND_APART, TUFTS_APART = 4.0, 2.6, 4.5
# How far apart mountain ridges stand, in cells and at least in points on the screen, how much of
# them is fine detail, and how bright and how dark their slopes are: calm enough to read names on.
RIDGES_APART = (2.4, 24.0)
SLOPES = (0.2, 0.3)
# How many pixels wide a cell is from which slopes show in full, and how much of them shows at the
# least, further out, where most of what rises is too small to tell.
SLOPES_FROM, SLOPES_LEAST = 6.0, 0.35
# How wide minor rivers are, in cells and at least in points on the screen.
BROOK_WIDE = (0.2, 1.1)
# How faint land not bought yet is.
NOT_OWNED = 0.42
# The railway, in points: how wide single and double track are, how far apart the ticks across them
# stand, how far they reach to a side and how wide they are.
TRACK_INK = (92, 72, 56)
TRACK_WIDE = (1.7, 2.6)
# And how wide track is on a small map, where it has no ticks.
PLAIN_WIDE = 1.5
TICKS_APART, TICK_REACH, TICK_WIDE = 7.0, 3.2, 1.3
# Where the schedule runs, from the bottom up: a light edge, the line and its bright middle, with
# their colours, how opaque they are and how wide.
ROUTE = (
    ((250, 244, 232), 0.88, 9.5),
    (tuple(round(255 * part) for part in palette.WALNUT[:3]), 1.0, 6.2),
    (tuple(round(255 * part) for part in palette.BRONZE_LIGHT[:3]), 1.0, 3.0),
)
# What a line on the map is (Way).
SINGLE, DOUBLE, RUN, PLAIN = range(4)
# What a cell's third byte tells the shader (paper_cells): the links of the minor river through it
# (railroads.ui.pixel.streams), and land not bought yet.
LINKS, LOCKED = 0x3F, 0x40

LAND = """uniform highp usampler2D cells;
uniform ivec2 cells_size;
uniform vec2 origin;
uniform float ppc;
uniform float density;
out vec4 colour;
@HEX@
const ivec2 ROUND[12] = ivec2[12](
    ivec2(1, 0), ivec2(0, -1), ivec2(-1, -1), ivec2(-1, 0), ivec2(-1, 1), ivec2(0, 1),
    ivec2(1, 0), ivec2(1, -1), ivec2(0, -1), ivec2(-1, 0), ivec2(0, 1), ivec2(1, 1));
const vec2 LINKED[6] = vec2[6](@LINKED@);
const vec3 TINTS[@BIOMES@] = vec3[@BIOMES@](@TINTS@);
const float TAU = 6.28318530718;

// A number from 0 to 1 for a point of a grid, always the same.
float hash(ivec2 at, int seed) {
    uvec2 q = uvec2(at + 65536) * uvec2(1597334673u, 3812015801u);
    uint n = (q.x ^ q.y ^ (uint(seed) * 2246822519u)) * 1597334673u;
    n = (n ^ (n >> 15)) * 2246822519u;
    return float((n ^ (n >> 13)) & 0xffffffu) / 16777215.0;
}

// Soft noise from 0 to 1, its lumps about a unit wide.
float lumps(vec2 p, int seed) {
    vec2 low = floor(p), f = p - low;
    f = f * f * (3.0 - 2.0 * f);
    ivec2 at = ivec2(low);
    float top = mix(hash(at, seed), hash(at + ivec2(1, 0), seed), f.x);
    float foot = mix(hash(at + ivec2(0, 1), seed), hash(at + ivec2(1, 1), seed), f.x);
    return mix(top, foot, f.y);
}

// Noise of lumps `over` cells wide and of ones half as wide each time, as far as the picture is
// fine enough to show them.
float drift(vec2 p, float over, int times, int seed) {
    float sum = 0.0, weight = 1.0, total = 0.0;
    for (int i = 0; i < times; i++) {
        float shows = weight * (i == 0 ? 1.0 : smoothstep(2.5, 6.0, over * ppc));
        sum += shows * lumps(p / over, seed + i);
        total += shows;
        weight *= 0.5;
        over *= 0.5;
    }
    return sum / total;
}

// What the land at a point holds, each from 0 to 1 by how near the cells holding it are.
struct Land {
    vec3 tint;
    vec3 wood;
    float water;
    float open;
    float stream;
    float hills;
    float rocks;
    float sand;
    float tufts;
    float owned;
};

Land land_at(vec2 p) {
    Land land = Land(vec3(0.0), vec3(0.0), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    ivec2 here = cell_at(p);
    float total = 0.0;
    for (int i = 0; i < 7; i++) {
        ivec2 cell = i == 0 ? here : here + ROUND[(here.y & 1) * 6 + i - 1];
        vec2 middle = vec2(float(cell.x) + 0.5 + 0.5 * float(cell.y & 1),
                           HEX_RADIUS + float(cell.y) * 1.5 * HEX_RADIUS);
        vec2 v = p - middle;
        float w = max(0.0, 1.0 - dot(v, v) / (@REACH@ * @REACH@));
        w *= w * w;
        total += w;
        if (cell.x < 0 || cell.y < 0 || cell.x >= cells_size.x || cell.y >= cells_size.y) {
            land.tint += w * @PAPER@;
            continue;
        }
        uvec4 kind = texelFetch(cells, cell, 0);
        int biome = int(kind.r);
        bool wet = biome <= @RIVER@;
        land.tint += w * TINTS[biome];
        if (biome == @FOREST@) land.wood.x += w;
        if (biome == @TAIGA@) land.wood.y += w;
        if (biome == @JUNGLE@) land.wood.z += w;
        if (wet) land.water += w;
        if (wet && biome != @RIVER@) land.open += w;
        if ((kind.b & @LINKS@u) != 0u) land.stream += w;
        if (kind.g == @HILLS@u) land.hills += w;
        if (kind.g == @MOUNTAINS@u) land.rocks += w;
        if (biome == @DESERT@) land.sand += w;
        if (biome == @SAVANNA@) land.tufts += w;
        if ((kind.b & @LOCKED@u) == 0u) land.owned += w;
    }
    land.tint /= total;
    land.wood /= total;
    land.water /= total;
    land.open /= total;
    land.stream /= total;
    land.hills /= total;
    land.rocks /= total;
    land.sand /= total;
    land.tufts /= total;
    land.owned /= total;
    return land;
}

// Ridges from 0 in the valleys to 1 on the crests, `over` cells apart.
float ridges(vec2 p, float over) {
    float ridge = 1.0 - abs(2.0 * drift(p, over, 3, 11) - 1.0);
    return ridge * ridge;
}

// How high the land stands at a point: hills rolling, mountains in ridges, further apart from
// afar, so that they never turn into a grain.
float height_at(vec2 p) {
    Land land = land_at(p);
    float coarse = max(0.0, log2(@RIDGES_POINTS@ * density / (@RIDGES_CELLS@ * ppc)));
    float over = exp2(floor(coarse)), height = 0.0;
    if (land.hills > 0.0) {
        height += land.hills * (0.35 + 0.65 * drift(p, 2.4 * over, 2, 5)) * 0.62 * over;
    }
    if (land.rocks > 0.0) {
        float near = @RIDGES_CELLS@ * over;
        float ridge = mix(ridges(p, near), ridges(p, 2.0 * near), fract(coarse));
        height += land.rocks * (0.7 + 1.5 * ridge) * mix(over, 2.0 * over, fract(coarse));
    }
    return height;
}

vec2 middle_of(ivec2 cell) {
    return vec2(float(cell.x) + 0.5 + 0.5 * float(cell.y & 1),
                HEX_RADIUS + float(cell.y) * 1.5 * HEX_RADIUS);
}

float from_line(vec2 p, vec2 a, vec2 b) {
    vec2 ab = b - a;
    return length(p - a - ab * clamp(dot(p - a, ab) / max(dot(ab, ab), 1e-6), 0.0, 1.0));
}

// How far a point is from the minor river through its cell, in cells: it runs in from the middle
// of one side, bends by the cell's own and runs out through another, by the cell's links to its
// neighbours (railroads.ui.pixel.streams).
float from_brook(vec2 p) {
    ivec2 cell = cell_at(p);
    if (cell.x < 0 || cell.y < 0 || cell.x >= cells_size.x || cell.y >= cells_size.y) return 9.0;
    uint links = texelFetch(cells, cell, 0).b & @LINKS@u;
    vec2 middle = middle_of(cell), sides[6];
    int count = 0;
    for (int i = 0; i < 6; i++) {
        if (((links >> i) & 1u) == 0u) continue;
        sides[count] = middle + 0.5 * LINKED[i];
        count++;
    }
    if (count < 2) return count < 1 ? 9.0 : from_line(p, middle, sides[0]);
    float off = 9.0;
    for (int i = 1; i < count; i++) {
        vec2 a = sides[i - 1], b = sides[i], last = a;
        for (int k = 1; k <= 5; k++) {
            float t = float(k) / 5.0;
            vec2 on = mix(mix(a, middle, t), mix(middle, b, t), t);
            off = min(off, from_line(p, last, on));
            last = on;
        }
    }
    return off;
}

// How much of a pixel lies where something from 0 to 1 is over `from`.
float covered(float value, float from) {
    return clamp((value - from) / max(fwidth(value), 1e-5) + 0.5, 0.0, 1.0);
}

// How much of a pixel the shaded side of little trees takes, standing about `apart` cells apart:
// round ones, or firs.
float trees(vec2 p, float apart, float firs) {
    vec2 q = p / apart;
    ivec2 at = ivec2(floor(q));
    float unit = apart * ppc;
    float dark = 0.0;
    for (int dy = -1; dy <= 1; dy++) {
        for (int dx = -1; dx <= 1; dx++) {
            ivec2 one = at + ivec2(dx, dy);
            float size = 0.25 + 0.12 * hash(one, 23);
            vec2 spot = vec2(one) + vec2(0.15 + 0.7 * hash(one, 21) + 0.5 * float(one.y & 1) - 0.25,
                                         0.2 + 0.6 * hash(one, 22));
            vec2 v = (q - spot) / size;
            float past = length(v) - 1.0, lit = length(v + 0.45) - 0.95;
            if (firs > 0.5) {
                past = max(v.y - 0.85, 0.9 * abs(v.x) - 0.43 * (v.y + 1.25));
                lit = v.x + 0.12;
            }
            float crown = clamp(0.5 - past * size * unit, 0.0, 1.0);
            float light = clamp(0.5 - lit * size * unit, 0.0, 1.0);
            dark = max(dark, crown * (1.0 - 0.72 * light));
        }
    }
    return dark;
}

// Small dots strewn `apart` points apart or up to twice as far, `size` of that to a side, on a
// `share` of the spots.
float dots(vec2 p, float apart, float size, float share) {
    float unit = exp2(ceil(log2(apart * density / ppc)));
    vec2 q = p / unit;
    q.x += 0.5 * float(int(floor(q.y)) & 1);
    ivec2 at = ivec2(floor(q));
    if (hash(at, 33) > share) return 0.0;
    vec2 spot = vec2(at) + 0.22 + 0.56 * vec2(hash(at, 31), hash(at, 32));
    return clamp((size - length(q - spot)) * unit * ppc + 0.5, 0.0, 1.0);
}

// How much of a pixel the houses of its cell take: the more people, the more blocks in a ring.
vec2 houses(vec2 p) {
    ivec2 cell = cell_at(p);
    if (cell.x < 0 || cell.y < 0 || cell.x >= cells_size.x || cell.y >= cells_size.y) {
        return vec2(0.0);
    }
    float people = float(texelFetch(cells, cell, 0).a);
    if (people < 1.0) return vec2(0.0);
    vec2 v = p - vec2(float(cell.x) + 0.5 + 0.5 * float(cell.y & 1),
                      HEX_RADIUS + float(cell.y) * 1.5 * HEX_RADIUS);
    int count = min(7, 1 + int(people / 2.2 + 0.5));
    float cover = 0.0;
    for (int i = 0; i < count; i++) {
        ivec2 key = cell * 8 + ivec2(i, 0);
        float angle = (float(i) + 0.4 * hash(key, 41)) / float(count) * TAU;
        vec2 spot = count > 1 ? 0.3 * vec2(cos(angle), sin(angle)) : vec2(0.0);
        float turn = i % 2 == 0 ? -0.52 : 0.52;
        vec2 q = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * (v - spot);
        vec2 size = vec2(0.065 + 0.05 * hash(key, 42), 0.045 + 0.03 * hash(key, 43));
        size = max(size, vec2(0.55, 0.45) * density / ppc);
        vec2 past = abs(q) - size;
        cover = max(cover, clamp(0.5 - max(past.x, past.y) * ppc, 0.0, 1.0));
    }
    return vec2(cover, people < 4.0 ? 0.5 : 0.82);
}

void main() {
    vec2 at = origin + gl_FragCoord.xy / ppc;
    vec2 p = at + (vec2(drift(at, @WANDER_OVER@, 2, 1), drift(at, @WANDER_OVER@, 2, 3)) - 0.5)
                  * 2.0 * @WANDER@;
    Land land = land_at(p);
    vec3 rgb = land.tint;

    if (land.sand > 0.0) {
        float heaped = smoothstep(0.3, 0.75, drift(p, 3.0, 2, 51));
        float grains = dots(at, @SAND_APART@, 0.16, 0.2 + 0.7 * heaped);
        rgb = mix(rgb, @SAND@, land.sand * (0.75 * grains + 0.1 * heaped));
    }
    if (land.tufts > 0.0) {
        rgb = mix(rgb, @TUFTS@, 0.8 * land.tufts * dots(at, @TUFTS_APART@, 0.15, 0.6));
    }
    float wooded = land.wood.x + land.wood.y + land.wood.z;
    if (wooded > 0.0) {
        vec3 kinds = land.wood / wooded;
        vec3 floor_green = mat3(@WOOD_FLOORS@) * kinds;
        vec3 tree_green = mat3(@WOOD_TREES@) * kinds;
        wooded += 0.14 * (drift(p, 0.8, 2, 61) - 0.5);
        float wood = covered(wooded, @WOOD_FROM@);
        rgb = mix(rgb, floor_green, 0.9 * wood);
        float apart = log2(@TREES_APART@ * density / ppc);
        float near = exp2(ceil(apart));
        float crowns = mix(trees(at, near, kinds.y), trees(at, 2.0 * near, kinds.y),
                           smoothstep(0.55, 0.95, 1.0 - (ceil(apart) - apart)));
        rgb = mix(rgb, tree_green, 0.9 * crowns * smoothstep(0.5, 0.6, wooded));
    }
    if (land.hills + land.rocks > 0.0) {
        float step_wide = max(0.05, 1.0 / ppc);
        float here = height_at(p);
        float slope = (height_at(p + vec2(step_wide, 0.0)) - here
                       + height_at(p + vec2(0.0, step_wide)) - here) / step_wide;
        slope *= clamp(ppc / @SLOPES_FROM@, @SLOPES_LEAST@, 1.0);
        rgb = mix(rgb, @LIT@, clamp(@LIT_SLOPE@ * slope, 0.0, 0.55));
        rgb = mix(rgb, @ROCK@, clamp(-@DARK_SLOPE@ * slope, 0.0, 0.75));
    }
    if (land.stream > 0.0) {
        float half_wide = 0.5 * max(@BROOK_CELLS@ * ppc, @BROOK_POINTS@ * density);
        float brook = clamp(half_wide + 0.5 - from_brook(p) * ppc, 0.0, 1.0);
        rgb = mix(rgb, mix(@WATER@, @SHORE@, 0.25), brook);
    }
    float wet = covered(land.water, @WATER_FROM@);
    float out_in = (land.water - @WATER_FROM@) / max(fwidth(land.water), 1e-5);
    float shore = clamp(0.5 * density + 0.5 - abs(out_in), 0.0, 1.0) * step(0.01, land.water);
    rgb = mix(rgb, @WATER@, wet);
    if (land.open > 0.0) {
        // Lines along the coast, the further out the fainter.
        for (int i = 1; i < 4; i++) {
            float off = abs(out_in - float(i) * 3.6 * density);
            rgb = mix(rgb, @SHORE@, wet * land.open * 0.16 * float(4 - i)
                                        * clamp(0.5 * density - off + 0.5, 0.0, 1.0));
        }
    }
    rgb = mix(rgb, @SHORE@, 0.75 * shore);
    rgb = mix(@PAPER@, rgb, mix(@NOT_OWNED@, 1.0, smoothstep(0.25, 0.75, land.owned)));

    vec2 blocks = houses(at);
    rgb = mix(rgb, @HOUSES@, blocks.x * blocks.y);
    vec2 sheet = gl_FragCoord.xy + origin * ppc;
    rgb += (drift(sheet / ppc, 8.0, 2, 71) - 0.5) * 0.03;
    rgb += (lumps(sheet / (1.6 * density), 81) + lumps(sheet / (4.1 * density), 82) - 1.0) * 0.01;
    colour = vec4(rgb, 1.0);
}
"""

LINES = """layout(location = 0) in vec4 place;
layout(location = 1) in vec3 laid;
uniform vec2 origin;
uniform vec2 size;
uniform float ppc;
uniform float density;
out float off;
out float run;
flat out float kind;
void main() {
    kind = laid.z;
    off = laid.x * @WIDEST@;
    run = laid.y * ppc / density;
    vec2 pixel = (place.xy - origin) * ppc + place.zw * off * density;
    gl_Position = vec4(pixel / size * 2.0 - 1.0, 0.0, 1.0);
}
"""

INK = """in float off;
in float run;
flat in float kind;
uniform float density;
uniform int layer;
out vec4 colour;
const vec4 ROUTE[3] = vec4[3](@ROUTE@);
const float ROUTE_WIDE[3] = float[3](@ROUTE_WIDE@);

// How much of a pixel a line `wide` points wide covers, `away` points from its middle.
float drawn(float wide, float away) {
    return clamp((0.5 * wide - away) * density + 0.5, 0.0, 1.0);
}

void main() {
    bool route = kind > 1.5 && kind < 2.5;
    if (route != (layer > 0)) discard;
    if (route) {
        colour = ROUTE[layer - 1];
        colour.a *= drawn(ROUTE_WIDE[layer - 1], abs(off));
    } else if (kind > 2.5) {
        colour = vec4(@TRACK_INK@, drawn(@PLAIN_WIDE@, abs(off)));
    } else {
        float tick = abs(fract(run / @TICKS_APART@) - 0.5) * @TICKS_APART@;
        float across = drawn(@TICK_WIDE@, tick) * drawn(2.0 * @TICK_REACH@, abs(off));
        float along = drawn(kind > 0.5 ? @DOUBLE_WIDE@ : @SINGLE_WIDE@, abs(off));
        colour = vec4(@TRACK_INK@, max(across, along) * 0.95);
    }
    if (colour.a <= 0.0) discard;
}
"""

GL_DYNAMIC_DRAW = 0x88E8
GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ONE = 0x0302, 0x0303, 1
# What a corner of a line's strip knows: where the line is there, which way its side is, which side
# the corner is on, how far along the line it is in cells, and what the line is.
CORNER = 7


@dataclass(frozen=True, eq=False)
class Way:
    """A line on the map through these points, in cells, or many lines of as many points each, a
    table of points for every one: SINGLE or DOUBLE track, where a schedule may RUN, or PLAIN track
    on a small map."""

    points: npt.NDArray[np.float64]
    kind: int = SINGLE


def paper_cells(tile_map: TileMap, people: npt.NDArray[np.integer]) -> npt.NDArray[np.uint8]:
    """What the map needs to know of every cell: its biome, its relief, which way a minor river runs
    through it and whether it is not bought yet, and how many `people` it counts."""
    cells = np.zeros((*tile_map.terrain.shape, 4), dtype=np.uint8)
    cells[..., 0] = biome_grid(tile_map)
    cells[..., 1] = tile_map.relief
    cells[..., 2] = stream_links(tile_map) & LINKS
    if tile_map.locked is not None:
        cells[..., 2] |= np.where(tile_map.locked, LOCKED, 0).astype(np.uint8)
    cells[..., 3] = np.clip(people, 0, 255)
    return cells


def way_corners(ways: Sequence[Way]) -> npt.NDArray[np.float32]:
    """The corners of every line's strip (CORNER), one strip of triangles for them all, joined by
    triangles of no size."""
    strips = [np.zeros((0, CORNER))]
    for way in ways:
        lines = np.asarray(way.points, dtype=np.float64)
        if lines.ndim == 2:
            onward = np.hypot(*np.diff(lines, axis=0).T) > 0
            lines = lines[np.append(True, onward)][None]
        count, points = lines.shape[:2]
        if not count or points < 2:
            continue
        steps = np.diff(lines, axis=1)
        long = np.hypot(steps[..., 0], steps[..., 1])
        sides = np.stack([-steps[..., 1], steps[..., 0]], axis=-1) / long[..., None]
        # Halfway between the sides of the steps meeting at a point, and as much longer as it takes
        # to keep the strip as wide round the bend.
        middle = np.concatenate([sides[:, :1], sides], axis=1)
        middle = middle + np.concatenate([sides, sides[:, -1:]], axis=1)
        middle *= (2 / np.maximum((middle**2).sum(axis=-1), 0.5))[..., None]
        strip = np.zeros((count, points, 2, CORNER))
        strip[..., :2], strip[..., 2:4] = lines[:, :, None], middle[:, :, None]
        strip[..., 4] = (-1.0, 1.0)
        strip[:, 1:, :, 5] = np.cumsum(long, axis=1)[..., None]
        strip[..., 6] = way.kind
        strip = strip.reshape(count, 2 * points, CORNER)
        strips.append(
            np.concatenate([strip[:, :1], strip, strip[:, -1:]], axis=1).reshape(-1, CORNER)
        )
    return np.concatenate(strips).astype(np.float32)


def _vec3(rgb: Sequence[float]) -> str:
    return f"vec3({', '.join(glsl_number(part / 255) for part in rgb)})"


def land_source() -> str:
    """The shader drawing the land, with every number filled in."""
    kinds = (Biome.FOREST, Biome.TAIGA, Biome.JUNGLE)
    names = {
        "HEX": HEX,
        "BIOMES": str(len(Biome)),
        "TINTS": ", ".join(_vec3(TINTS[biome]) for biome in Biome),
        "WOOD_FLOORS": ", ".join(_vec3(WOODS[kind][0]) for kind in kinds),
        "WOOD_TREES": ", ".join(_vec3(WOODS[kind][1]) for kind in kinds),
        "PAPER": _vec3(PAPER),
        "WATER": _vec3(WATER),
        "SHORE": _vec3(SHORE),
        "ROCK": _vec3(ROCK),
        "LIT": _vec3(LIT),
        "HOUSES": _vec3(HOUSES),
        "SAND": _vec3(SAND),
        "TUFTS": _vec3(TUFTS),
        "REACH": glsl_number(REACH),
        "WANDER": glsl_number(WANDER),
        "WANDER_OVER": glsl_number(WANDER_OVER),
        "WOOD_FROM": glsl_number(WOOD_FROM),
        "WATER_FROM": glsl_number(WATER_FROM),
        "TREES_APART": glsl_number(TREES_APART),
        "SAND_APART": glsl_number(SAND_APART),
        "TUFTS_APART": glsl_number(TUFTS_APART),
        "RIDGES_CELLS": glsl_number(RIDGES_APART[0]),
        "RIDGES_POINTS": glsl_number(RIDGES_APART[1]),
        "LIT_SLOPE": glsl_number(SLOPES[0]),
        "DARK_SLOPE": glsl_number(SLOPES[1]),
        "SLOPES_FROM": glsl_number(SLOPES_FROM),
        "SLOPES_LEAST": glsl_number(SLOPES_LEAST),
        "BROOK_CELLS": glsl_number(BROOK_WIDE[0]),
        "BROOK_POINTS": glsl_number(BROOK_WIDE[1]),
        "NOT_OWNED": glsl_number(NOT_OWNED),
        "LINKS": str(LINKS),
        "LOCKED": str(LOCKED),
        "LINKED": ", ".join(f"vec2({glsl_number(x)}, {glsl_number(y)})" for x, y in STEPS),
        "HILLS": str(int(Relief.HILLS)),
        "MOUNTAINS": str(int(Relief.MOUNTAINS)),
        **{biome.name: str(int(biome)) for biome in (*kinds, Biome.RIVER)},
        **{biome.name: str(int(biome)) for biome in (Biome.DESERT, Biome.SAVANNA)},
    }
    return fill_names(LAND, names)


def lines_sources() -> tuple[str, str]:
    """The shaders drawing the railway, with every number filled in."""
    widest = max(max(wide for _, _, wide in ROUTE), 2 * TICK_REACH) / 2 + 1.0
    names = {
        "TICKS_APART": glsl_number(TICKS_APART),
        "TICK_REACH": glsl_number(TICK_REACH),
        "TICK_WIDE": glsl_number(TICK_WIDE),
        "SINGLE_WIDE": glsl_number(TRACK_WIDE[0]),
        "DOUBLE_WIDE": glsl_number(TRACK_WIDE[1]),
        "PLAIN_WIDE": glsl_number(PLAIN_WIDE),
        "TRACK_INK": _vec3(TRACK_INK),
        "ROUTE": ", ".join(f"vec4({_vec3(rgb)}, {glsl_number(a)})" for rgb, a, _ in ROUTE),
        "ROUTE_WIDE": ", ".join(glsl_number(wide) for _, _, wide in ROUTE),
    }
    return fill_names(LINES, {"WIDEST": glsl_number(widest)}), fill_names(INK, names)


class PaperShader:
    """The map's two programs, the cells and the railway on the graphics card, and the texture
    last drawn."""

    def __init__(self, land: int, lines: int) -> None:
        self._land, self._lines = land, lines
        self._cells = new_texture()
        self._cells_size = (0, 0)
        self._target = RenderTarget()
        self.land_version: object = None
        self.ways_version: object = None
        self._drawn: tuple | None = None
        self._whole = GL.glGenVertexArrays(1)
        corners = GL.glGenBuffers(1)
        GL.glBindVertexArray(self._whole)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, corners)
        data = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype=np.float32)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, data.nbytes, data, GL.GL_STATIC_DRAW)
        GL.glEnableVertexAttribArray(0)
        GL.glVertexAttribPointer(0, 2, GL.GL_FLOAT, GL.GL_FALSE, 0, ctypes.c_void_p(0))
        self._strips = GL.glGenVertexArrays(1)
        self._buffer = GL.glGenBuffers(1)
        self._count = 0
        GL.glBindVertexArray(self._strips)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self._buffer)
        for index, (first, count) in enumerate(((0, 4), (4, 3))):
            GL.glEnableVertexAttribArray(index)
            offset = ctypes.c_void_p(first * 4)
            GL.glVertexAttribPointer(index, count, GL.GL_FLOAT, GL.GL_FALSE, CORNER * 4, offset)
        GL.glBindVertexArray(0)

    @classmethod
    def make(cls) -> PaperShader | None:
        """The map's shader, or None where OpenGL can't run it."""
        if GL is None:
            return None
        try:
            vertex, fragment = lines_sources()
            return cls(
                gl_program(HEADER + WHOLE_TARGET, HEADER + land_source()),
                gl_program(HEADER + vertex, HEADER + fragment),
            )
        except Exception:  # noqa: BLE001 - any GL failure means plain paper drawn with imgui
            return None

    def __del__(self) -> None:
        let_go(self._cells)

    def another(self) -> PaperShader:
        """Another map by the same programs, told its land and railway anew."""
        return PaperShader(self._land, self._lines)

    def set_land(self, cells: npt.NDArray[np.uint8], version: object) -> None:
        """Takes what every cell holds (paper_cells), as it is at `version`."""
        rows, cols = cells.shape[:2]
        GL.glBindTexture(GL.GL_TEXTURE_2D, self._cells)
        GL.glTexImage2D(
            GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8UI, cols, rows, 0, GL.GL_RGBA_INTEGER,
            GL.GL_UNSIGNED_BYTE, np.ascontiguousarray(cells),
        )  # fmt: skip
        self._cells_size = (cols, rows)
        self.land_version = version
        self._drawn = None

    def set_ways(self, ways: Sequence[Way], version: object) -> None:
        """Takes the lines of the railway, as they are at `version`."""
        corners = np.ascontiguousarray(way_corners(ways))
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self._buffer)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, corners.nbytes, corners, GL_DYNAMIC_DRAW)
        self._count = len(corners)
        self.ways_version = version
        self._drawn = None

    def draw(
        self,
        size: tuple[int, int],
        origin: tuple[float, float],
        ppc: float,
        density: float,
        fine: float = 1.0,
    ) -> int:
        """The texture of the map `size` device pixels big, the map point `origin` at its top left
        corner, `ppc` of those pixels a cell wide and `density` of them to a point, the trees and
        all else on the land `fine` times their size. Drawn again only if any of these, the land or
        the railway changed."""
        key = (size, origin, ppc, density, fine)
        if self._target.fit(*size) or self._drawn != key:
            shared = {"origin": ("2f", origin), "ppc": ("1f", (ppc,))}
            with gl_state_kept():
                GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self._target.framebuffer)
                GL.glViewport(0, 0, *size)
                GL.glDisable(GL.GL_SCISSOR_TEST)
                GL.glDisable(GL.GL_BLEND)
                whole = {
                    "density": ("1f", (density * fine,)),
                    "cells": ("1i", (0,)),
                    "cells_size": ("2i", self._cells_size),
                }
                use(self._land, {**shared, **whole}, (self._cells,))
                GL.glBindVertexArray(self._whole)
                GL.glDrawArrays(GL.GL_TRIANGLE_STRIP, 0, 4)
                if self._count:
                    GL.glEnable(GL.GL_BLEND)
                    GL.glBlendFuncSeparate(
                        GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA
                    )
                    GL.glBindVertexArray(self._strips)
                    for layer in range(len(ROUTE) + 1):
                        own = {
                            "density": ("1f", (density,)),
                            "size": ("2f", size),
                            "layer": ("1i", (layer,)),
                        }
                        use(self._lines, {**shared, **own}, ())
                        GL.glDrawArrays(GL.GL_TRIANGLE_STRIP, 0, self._count)
            self._drawn = key
        return self._target.texture
