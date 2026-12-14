"""The GLSL the ground shader is built from, and the sources of its programs with the numbers of
railroads.ui.pixel.ground written into them (fragment_source and the rest), so the graphics card
draws the ground as the CPU does."""

import math
from collections.abc import Sequence

import numpy as np

from railroads.sim.constructions import CELL_SPACE
from railroads.sim.tilemap import Deposit
from railroads.ui import building_spots
from railroads.ui.biomes import Biome
from railroads.ui.building_spots import farmstead_turn
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel import ground as cpu
from railroads.ui.pixel import ground_palette as palette
from railroads.ui.pixel import ground_texture as texture
from railroads.ui.pixel import relief, road_paint, road_surfaces, streams
from railroads.ui.pixel.noise import TABLE_SIZE
from railroads.ui.pixel.relief import LIGHT
from railroads.ui.pixel.sheet import FINE

# The woods are worked out this many art pixels round a chunk, as far as anything in it looks for
# them: how much of the ground round a pixel they cover.
WOODS_MARGIN = 2


# How far from a chunk the middles of the cells whose fields can reach into it lie, in art pixels.
PLOT_REACH = 32

# The ground FRAGMENT lays itself, as BLOW_UP details it, by the kind it writes into its params'
# red as kind / KINDS: 0 anything else, 1 desert, 2 jungle, 3 meadow, 4 savanna, 5 tundra,
# 6 taiga and 7 badlands. On laid ground it marks a deposit's sign by writing that red SIGN_MARK 255ths lower, for
# BLOW_UP to lay the sign there as a model.
KINDS = 8
SIGN_MARK = 10

# From how mountainous ground on the slope of a mountain hides the water and shores under it.
BURIED = 0.4


VERTEX = """layout(location = 0) in vec2 corner;
void main() {
    gl_Position = vec4(corner, 0.0, 1.0);
}
"""


NOISE = """uniform highp sampler2D table;
const int MASK = @MASK@;

float tbl(int i, int j) {
    return texelFetch(table, ivec2(i & MASK, j & MASK), 0).r;
}

float noise(vec2 p, float inv, float off_u, float off_v) {
    float u = p.x * inv + off_u;
    float v = p.y * inv + off_v;
    float fi = floor(u), fj = floor(v);
    int i0 = int(fi) & MASK, j0 = int(fj) & MASK;
    int i1 = (i0 + 1) & MASK, j1 = (j0 + 1) & MASK;
    float fu = u - fi, fv = v - fj;
    fu = fu * fu * (3.0 - 2.0 * fu);
    fv = fv * fv * (3.0 - 2.0 * fv);
    float top = tbl(i0, j0) * (1.0 - fu) + tbl(i1, j0) * fu;
    float bottom = tbl(i0, j1) * (1.0 - fu) + tbl(i1, j1) * fu;
    return top * (1.0 - fv) + bottom * fv;
}

float crest(float n) {
    float r = 1.0 - abs(2.0 * n - 1.0);
    return r * r;
}
"""


# How far a plane point in a cell lies from the minor river through it, along the links the cell
# keeps in its flags (railroads.ui.pixel.streams.stream_distance); for shaders that read `cells`.
STREAM = """const vec2 STREAM_STEPS[6] = vec2[6](@STREAM_STEPS@);

float stream_gap(vec2 p, ivec2 cell, uint links) {
    if (links == 0u) return @STREAM_NONE@;
    vec2 centre = vec2(float(cell.x) + 0.5 + 0.5 * float(cell.y & 1),
                       HEX_RADIUS + float(cell.y) * 1.5 * HEX_RADIUS);
    vec2 q = vec2(p.x + @MEANDER@ * sin(p.y * 7.3 + p.x * 2.1),
                  p.y + @MEANDER@ * sin(p.x * 6.1 - p.y * 1.7));
    float nearest = @STREAM_NONE@;
    for (int i = 0; i < 6; i++) {
        if (((links >> uint(i)) & 1u) == 0u) continue;
        vec2 d = STREAM_STEPS[i];
        float along = clamp(dot(q - centre, d) / dot(d, d), 0.0, 1.0);
        nearest = min(nearest, length(q - centre - along * d));
    }
    return nearest;
}

// Whether plane point `p` lies on a minor river or its banks, which fields leave showing.
bool on_stream(vec2 p) {
    ivec2 cell = clamp(cell_at(p), ivec2(0), cells_size - 1);
    return stream_gap(p, cell, texelFetch(cells, cell, 0).b >> 2u) < @STREAM_BANK_WIDTH@;
}
"""


HEX = """const float HEX_RADIUS = 0.5773502691896258;
const float SQRT3 = 1.7320508075688772;

ivec2 cell_at(vec2 p) {
    float px = p.x - 0.5;
    float py = p.y - HEX_RADIUS;
    float q = px - py / SQRT3;
    float r = py * 2.0 / SQRT3;
    float s = -q - r;
    float rq = roundEven(q), rr = roundEven(r), rs = roundEven(s);
    float eq = abs(rq - q), er = abs(rr - r), es = abs(rs - s);
    bool fix_q = eq > er && eq > es;
    bool fix_r = !fix_q && er > es;
    if (fix_q) rq = -rr - rs;
    if (fix_r) rr = -rq - rs;
    int row = int(rr);
    int col = int(rq) + (row - (row & 1)) / 2;
    return ivec2(col, row);
}
"""


# How fully a plane point is levelled into the terrace of the building standing in its cell, and
# how high that terrace rises above the valley (railroads.ui.pixel.relief.Elevation.terraced).
TERRACE = """const ivec2 HEX_STEPS[12] = ivec2[12](
    ivec2(1, 0), ivec2(0, -1), ivec2(-1, -1), ivec2(-1, 0), ivec2(-1, 1), ivec2(0, 1),
    ivec2(1, 0), ivec2(1, -1), ivec2(0, -1), ivec2(-1, 0), ivec2(0, 1), ivec2(1, 1));

vec2 terraced(vec2 p) {
    ivec2 here = cell_at(p);
    float most = 0.0, weight = 0.0, sum = 0.0;
    for (int i = 0; i < 7; i++) {
        ivec2 cell = i == 0 ? here : here + HEX_STEPS[(here.y & 1) * 6 + i - 1];
        if (cell.x < 0 || cell.y < 0 || cell.x >= cells_size.x || cell.y >= cells_size.y) {
            continue;
        }
        float level = texelFetch(terraces, cell, 0).r;
        if (level < 0.0) continue;
        vec2 middle = vec2(float(cell.x) + 0.5 + 0.5 * float(cell.y & 1),
                           HEX_RADIUS + float(cell.y) * 1.5 * HEX_RADIUS);
        vec2 v = p - middle;
        float reach = max(abs(v.x), max(abs(0.5 * v.x + 0.8660254 * v.y),
                                        abs(-0.5 * v.x + 0.8660254 * v.y))) * 2.0;
        float t = clamp((@TERRACE_EDGE@ - reach) / (@TERRACE_EDGE@ - @TERRACE_FLAT@), 0.0, 1.0);
        float w = t * t * (3.0 - 2.0 * t);
        if (w <= 0.0) continue;
        most = max(most, w);
        weight += w;
        sum += w * level;
    }
    return weight > 0.0 ? vec2(most, sum / weight) : vec2(0.0);
}
"""


# How strongly cells are tinted (TINT), as shares of their tint's own strength: all over, more from
# afar, where cells are fewer device pixels across than these; and at most by their edges, over
# this much of a cell in from them. The line along the edge is this opaque and this much paler
# than the tint, or in the cell's own colour for its edge and this many times as wide, and a few
# device pixels wide, but no narrower or wider than these shares of a cell.
TINT_WASH = 0.42
TINT_FAR_WASH = 0.75
TINT_FAR_CELLS = (40.0, 220.0)
TINT_GLOW = 1.1
TINT_GLOW_REACH = 0.3
TINT_LINE = 0.9
TINT_LINE_PALER = 0.3
TINT_LINE_PIXELS = 2.5
TINT_LINE_WIDTHS = (0.008, 0.06)
TINT_EDGED = 1.6
# Each screen pixel of the map tinted by the cell it shows (cells' colours in `tints`, and below
# them those of their edges): the map point under it where the map is flat (`flat`), or in pixel
# art the ground raised up to it, as RAISE finds it. A cell is washed thinly in its tint, so that
# what stands in it still shows, and only where the cell beside it is tinted otherwise does the
# tint grow stronger towards their edge, into a line along it: cells tinted alike run together.
TINT = """out vec4 colour;
uniform int lifted;
uniform mat2 screen_to_plane;
uniform vec2 plane_origin;
uniform vec2 origin;
uniform float scale;
uniform mat2 to_plane;
uniform vec2 projection_origin;
uniform ivec2 relief_origin;
uniform float metres_per_pixel;
uniform ivec2 cells_size;
uniform highp sampler2D tints;
uniform highp sampler2D relief;
@HEX@
const vec2 EDGES[6] = vec2[6](
    vec2(1.0, 0.0), vec2(0.5, 0.8660254), vec2(-0.5, 0.8660254),
    vec2(-1.0, 0.0), vec2(-0.5, -0.8660254), vec2(0.5, -0.8660254));

// The cell across each of EDGES, from a cell in an even row and from one in an odd row.
const ivec2 ACROSS[12] = ivec2[12](
    ivec2(1, 0), ivec2(0, 1), ivec2(-1, 1), ivec2(-1, 0), ivec2(-1, -1), ivec2(0, -1),
    ivec2(1, 0), ivec2(1, 1), ivec2(0, 1), ivec2(-1, 0), ivec2(0, -1), ivec2(1, -1));

bool on_map(ivec2 cell) {
    return cell.x >= 0 && cell.y >= 0 && cell.x < cells_size.x && cell.y < cells_size.y;
}

vec4 tint_of(ivec2 cell) {
    return on_map(cell) ? texelFetch(tints, cell, 0) : vec4(0.0);
}

vec4 edge_of(ivec2 cell) {
    return on_map(cell) ? texelFetch(tints, cell + ivec2(0, cells_size.y), 0) : vec4(0.0);
}

float lift_at(ivec2 art) {
    float rise = texelFetch(relief, art - relief_origin, 0).x;
    return clamp(rise / metres_per_pixel * @EXAGGERATION@ * @TILT@, 0.0, @MOST_LIFT@);
}

void main() {
    vec2 p;
    if (lifted == 1) {
        vec2 at = (gl_FragCoord.xy - origin) / scale;
        ivec2 art = ivec2(floor(at));
        int offset = 0;
        for (int d = 1; d <= @MOST_LIFT_ROWS@; d++) {
            if (floor(lift_at(art + ivec2(0, d))) >= float(d)) offset = d;
        }
        p = to_plane * (at + vec2(0.0, float(offset)) + projection_origin);
    } else {
        p = screen_to_plane * gl_FragCoord.xy + plane_origin;
    }
    ivec2 cell = cell_at(p);
    vec4 tint = tint_of(cell);
    vec4 edge = edge_of(cell);
    if (tint.a == 0.0) {
        colour = vec4(0.0);
        return;
    }
    float pixel = lifted == 1 ? length(to_plane[0]) / scale : length(screen_to_plane[0]);
    vec2 middle = vec2(float(cell.x) + 0.5 + 0.5 * float(cell.y & 1),
                       HEX_RADIUS + float(cell.y) * 1.5 * HEX_RADIUS);
    float wide = (edge.a > 0.0 ? @EDGED@ : 1.0) * clamp(@LINE_PIXELS@ * pixel, @LEAST_LINE@, @MOST_LINE@);
    float glow = 0.0, line = 0.0;
    for (int i = 0; i < 6; i++) {
        float gap = 0.5 - dot(p - middle, EDGES[i]);
        if (gap > @GLOW_REACH@) continue;
        ivec2 other = cell + ACROSS[(cell.y & 1) * 6 + i];
        vec4 beside = tint_of(other);
        float apart = edge != edge_of(other) ? 1.0
            : clamp(distance(tint.rgb * sign(tint.a), beside.rgb * sign(beside.a)) * 4.0, 0.0, 1.0);
        float near = 1.0 - max(gap, 0.0) / @GLOW_REACH@;
        glow = max(glow, apart * near * near);
        line = max(line, apart * (1.0 - smoothstep(wide - 0.5 * pixel, wide + 0.5 * pixel, gap)));
    }
    vec3 bound = edge.a > 0.0 ? edge.rgb : mix(tint.rgb, vec3(1.0), @LINE_PALER@);
    vec3 shade = mix(tint.rgb, edge.rgb, glow * edge.a);
    float all_over = mix(@FAR_WASH@, @WASH@, smoothstep(@FAR_CELL@, @NEAR_CELL@, 1.0 / pixel));
    float wash = tint.a * max(all_over, glow * @GLOW@);
    float drawn = line * @LINE@;
    colour = vec4(mix(shade, bound, drawn), mix(wash, 1.0, drawn));
}
"""


# How high the hills stand at plane point `p`, as railroads.ui.pixel.relief._downs finds it.
DOWNS = """float down_hash(ivec2 at, int seed) {
    return tbl(at.x * 13 + seed * 71, at.y * 7 + seed * 131);
}
float downs(vec2 p) {
    vec2 w = p;
@WANDERING@
    ivec2 square = ivec2(floor(w / @GAP@));
    float total = 0.0;
    for (int dy = -1; dy <= 1; dy++) {
        for (int dx = -1; dx <= 1; dx++) {
            ivec2 at = square + ivec2(dx, dy);
            float broad = mix(@BROAD@, down_hash(at, 23));
            vec2 stray = vec2(down_hash(at, 25), down_hash(at, 26)) - 0.5;
            vec2 off = w - (vec2(at) + 0.5 + @STRAY@ * stray) * @GAP@;
            if (dot(off, off) >= broad * broad) continue;
            float turn = down_hash(at, 24) * 3.14159265;
            float along = off.x * cos(turn) + off.y * sin(turn);
            float long_ = mix(@LONG@, down_hash(at, 29));
            float across = (off.y * cos(turn) - off.x * sin(turn)) * long_;
            float near = max(1.0 - (along * along + across * across) / (broad * broad), 0.0);
            float full = min(broad / long_ / @FULL@, 1.0);
            float one = mix(@HIGH@, down_hash(at, 27)) * full * near * near;
            total += one * one * one;
        }
    }
    float run = clamp((@RUNS@ - 0.3) * 2.5, 0.0, 1.0);
    float high = pow(total, 1.0 / 3.0) * mix(@LOWEST@, 1.0, run);
    float spurs = @SPURS@ * 2.0 - 1.0;
    float flank = clamp(high * 3.0, 0.0, 1.0) * clamp((1.0 - high) * 2.0, 0.0, 1.0);
    return high * (1.0 + @SPUR@ * flank * (0.25 - spurs * spurs));
}"""


# How many metres higher than the land's own the rock raised over the mouth of a tunnel is to be all
# bare, and how many over the track the land's own rock, snow and grass show again, from where to
# where.
CUT_RAISED = 150.0
CUT_OVER = (400.0, 650.0)
# The raised ground of each art pixel from the rasters of railroads.ui.pixel.relief.Elevation, as
# Elevation._rise works it out: how many metres it rises above its valley, how mountainous and
# how hilly it is, less than 0 down to -0.5 where it is bare rock over the mouth of a tunnel, and
# the valley floor's height.
RELIEF = """out vec4 colour;
uniform ivec2 art_origin;
uniform mat2 to_plane;
uniform vec2 projection_origin;
uniform ivec2 raster_size;
uniform highp sampler2D heights;
uniform highp sampler2D beds;
uniform ivec2 cells_size;
uniform highp sampler2D terraces;
@NOISE@
@HEX@
@TERRACE@
float ridges(vec2 p) {
    vec2 w = vec2(p.x + 0.9 * (@W_25_11@ - 0.5), p.y + 0.9 * (@W_25_12@ - 0.5));
    float big = crest(@R_26_1@);
    return 0.55 * big + 0.28 * big * crest(@R_1_2@) + 0.12 * crest(@R_42_3@)
        + 0.05 * crest(@R_16_6@);
}
@DOWNS@
void main() {
    ivec2 art = ivec2(floor(gl_FragCoord.xy)) + art_origin;
    vec2 p = to_plane * (vec2(art) + 0.5 + projection_origin);
    vec2 at = clamp(p * @STEPS@ - 0.5, vec2(0.0), vec2(raster_size - 1));
    ivec2 corner = min(ivec2(at), raster_size - 2);
    vec2 t = at - vec2(corner);
    vec4 a = texelFetch(heights, corner, 0) * (1.0 - t.x)
        + texelFetch(heights, corner + ivec2(1, 0), 0) * t.x;
    vec4 b = texelFetch(heights, corner + ivec2(0, 1), 0) * (1.0 - t.x)
        + texelFetch(heights, corner + ivec2(1, 1), 0) * t.x;
    vec4 here = a * (1.0 - t.y) + b * t.y;
    a = texelFetch(beds, corner, 0) * (1.0 - t.x) + texelFetch(beds, corner + ivec2(1, 0), 0) * t.x;
    b = texelFetch(beds, corner + ivec2(0, 1), 0) * (1.0 - t.x)
        + texelFetch(beds, corner + ivec2(1, 1), 0) * t.x;
    vec4 bed = a * (1.0 - t.y) + b * t.y;
    float m = max(clamp(here.z * @MOUNTAIN_GAIN@ - @MOUNTAIN_FROM@, 0.0, 1.0),
                  clamp(here.w * @PEAK_GAIN@ - @PEAK_FROM@, 0.0, 1.0));
    float h = bed.x;
    float rise = 0.0;
    vec2 terrace = terraced(p);
    if (m > 0.0 || h > 0.0 || terrace.x > 0.0 || bed.w > 0.0) {
        rise = clamp(m + h, 0.0, 1.0) * max(here.x - here.y, 0.0) * 0.5;
        if (m > 0.0) {
            rise += pow(m, 1.6) * (@MOUNTAIN_FLOOR@ + @MOUNTAIN_RIDGES@ * ridges(p));
        }
        float rolls = h * (1.0 - m) * @HILL_ROLL@;
        if (rolls != 0.0) rise += rolls * downs(p);
        rise = mix(rise, terrace.y, terrace.x);
        float level = rise * (1.0 - bed.y) + bed.z;
        if (bed.y > 0.0) {
            float even = smoothstep(-@MOUTH_NEAR@, 0.0, bed.w) * smoothstep(@MOUTH_LEVEL@, bed.y);
            level = mix(level, bed.z / bed.y, even);
        }
        if (bed.w > 0.0) {
            float crag = min(max(rise, level + @CRAG@ * bed.y), level + @CLIFF@ * bed.w);
            if (bed.y > 0.0) {
                float cut = max(clamp((crag - rise) / @CUT_RAISED@, 0.0, 1.0),
                                1.0 - smoothstep(@CUT_OVER@, crag - bed.z / bed.y));
                h = mix(h, -0.5, cut);
                m = 1.0;
            }
            level = crag;
        }
        rise = level;
    }
    colour = vec4(rise, m, h, here.y);
}
"""


# The ground raised as railroads.ui.pixel.relief.raycast and raise_picture raise it: each art
# pixel shows the furthest ground below it whose lift reaches up to it, blended towards the row
# after by where the slope passes through it (crossings). Where that ground lies off the map, the
# ground under the pixel itself shows through, as it does under a chunk raised on the CPU.
RAISE = """out vec4 colour;
uniform ivec2 art_origin;
uniform ivec2 ground_origin;
uniform ivec2 relief_origin;
uniform highp sampler2D ground;
uniform float metres_per_pixel;
uniform highp sampler2D relief;

float lift_at(ivec2 art) {
    float rise = texelFetch(relief, art - relief_origin, 0).x;
    return clamp(rise / metres_per_pixel * @EXAGGERATION@ * @TILT@, 0.0, @MOST_LIFT@);
}

void main() {
    ivec2 art = ivec2(floor(gl_FragCoord.xy)) + art_origin;
    int offset = 0;
    for (int d = 1; d <= @MOST_LIFT_ROWS@; d++) {
        if (floor(lift_at(art + ivec2(0, d))) >= float(d)) offset = d;
    }
    float here = lift_at(art + ivec2(0, offset)) - float(offset);
    float drop = here - (lift_at(art + ivec2(0, offset + 1)) - float(offset) - 1.0);
    float share = drop > 0.0 ? clamp(here / drop, 0.0, 1.0) : 0.0;
    vec4 near = texelFetch(ground, art + ivec2(0, offset) - ground_origin, 0);
    vec4 far = texelFetch(ground, art + ivec2(0, offset + 1) - ground_origin, 0);
    vec4 shown = near + (far - near) * share;
    vec4 under = texelFetch(ground, art - ground_origin, 0);
    shown += under * (1.0 - shown.a);
    colour = shown.a > 0.0 ? vec4(clamp(shown.rgb / shown.a, 0.0, 1.0), shown.a) : vec4(0.0);
}
"""


# Which ground each art pixel from `art_origin` shows, as RAISE finds it: how many rows further
# down the map it lies, and how far on towards the row after that.
SHOWN = """out vec4 colour;
uniform ivec2 art_origin;
uniform ivec2 relief_origin;
uniform float metres_per_pixel;
uniform highp sampler2D relief;

float lift_at(ivec2 art) {
    float rise = texelFetch(relief, art - relief_origin, 0).x;
    return clamp(rise / metres_per_pixel * @EXAGGERATION@ * @TILT@, 0.0, @MOST_LIFT@);
}

void main() {
    ivec2 art = ivec2(floor(gl_FragCoord.xy)) + art_origin;
    int offset = 0;
    for (int d = 1; d <= @MOST_LIFT_ROWS@; d++) {
        if (floor(lift_at(art + ivec2(0, d))) >= float(d)) offset = d;
    }
    float here = lift_at(art + ivec2(0, offset)) - float(offset);
    float drop = here - (lift_at(art + ivec2(0, offset + 1)) - float(offset) - 1.0);
    colour = vec4(float(offset), drop > 0.0 ? clamp(here / drop, 0.0, 1.0) : 0.0, 0.0, 0.0);
}
"""


# The light on raised ground (railroads.ui.pixel.relief.lighting): how much the slope at an art
# pixel faces the light and how steep it is, from the heights of the relief round it, and how much
# brighter or darker that makes it.
SUN = """float height_at(ivec2 art) {
    vec4 raised = texelFetch(relief, art - relief_origin, 0);
    return raised.w + raised.x;
}

vec2 sun(ivec2 art) {
    float per_col = (height_at(art + ivec2(1, 0)) - height_at(art - ivec2(1, 0))) * 0.5;
    float per_row = (height_at(art + ivec2(0, 1)) - height_at(art - ivec2(0, 1))) * 0.5;
    float gx = (per_col * slope.x + per_row * slope.y) / metres_per_unit;
    float gy = (per_col * slope.z + per_row * slope.w) / metres_per_unit;
    float nz = 1.0 / sqrt(1.0 + gx * gx + gy * gy);
    float s = clamp((-gx * @LIGHT_X@ - gy * @LIGHT_Y@ + @LIGHT_Z@) * nz, 0.0, 1.0);
    return vec2(s, 1.0 - nz);
}

float lit_by(float s, float m, float h) {
    float hills = clamp(h * 2.0, 0.0, 1.0) * clamp(1.0 - m * 4.0, 0.0, 1.0);
    float gain = mix(@SLOPE_GAIN@, @HILL_GAIN@, hills);
    float lit = clamp(1.0 + gain * (s - @LIGHT_Z@), 0.55, 1.3);
    return 1.0 + (lit - 1.0) * clamp((m + h) * 4.0, 0.0, 1.0);
}
"""


# How the colours of plain land are multiplied for the light on its swells, the water and the
# mountains near it (Ground._natural); `around` is the raster of `_surroundings` there.
NATURAL = """float rolling(vec2 q) {
    return @R_16_301@ + 0.45 * @R_55_302@ + 0.12 * @R_18_303@;
}

vec3 natural(vec2 p, vec4 around) {
    float here = rolling(p);
    float e = @ROLL_STEP@;
    float gx = (rolling(vec2(p.x + e, p.y)) - here) / e;
    float gy = (rolling(vec2(p.x, p.y + e)) - here) / e;
    float facing = -(gx * @LIGHT_X@ + gy * @LIGHT_Y@);
    float deep = @ROLL_LEAST@ + (@ROLL_MOST@ - @ROLL_LEAST@) * @N_25_306@;
    float roll = clamp(1.0 + @ROLL_LIGHT@ * deep * facing, @ROLL_LOW@, @ROLL_HIGH@);
    float region = @N_3_305@ * 2.0 - 1.0;
    vec3 plains = region < 0.0 ? @GREENER_PLAINS@ : @DRIER_PLAINS@;
    float lush = clamp(around.g * @WET_GAIN@, 0.0, 1.0) * @LUSH@;
    float foot = clamp(around.b * @FOOT_GAIN@, 0.0, 1.0) * @FOOT_SHADE@;
    vec3 tint = 1.0 + (plains - 1.0) * (abs(region) * @PLAINS_TINT@);
    tint *= 1.0 + (@LUSH_TINT@ - 1.0) * lush;
    tint *= 1.0 + (@FOOT_TINT@ - 1.0) * foot;
    return tint * roll;
}
"""


# The meadows of plain land, hills and mountains, as the art pixels show them (MEADOWS): short and
# long grass in soft patches of lusher and drier green, lit by low rolling ground, and where
# mountains rise, bare rock above the trees, loose stones at its foot and snow up high. What the
# art pixels cannot hold, the blades, tufts, flowers and stones and the faces of the rock, the
# ground gets as it is blown up (MEADOW_DETAIL), from how lush the grass is and how bare and snowy
# the ground, which a second run of FRAGMENT writes instead of the colour (`params_out`).
MEADOW = """float n2(vec2 q, float size, int seed) {
    return noise(q, 1.0 / size, float(seed) * 37.1 + 500.0, float(seed) * 11.3 + 500.0);
}
float fbm(vec2 q, float size, int seed) {
    return 0.55 * n2(q, size, seed) + 0.28 * n2(q, size * 0.47, seed + 1)
        + 0.17 * n2(q, size * 0.21, seed + 2);
}
vec3 tone(vec3 c, float k) {
    return k < 0.0 ? mix(c, c * @MEADOW_SHADE@, min(-k, 1.0))
        : mix(c, min(c * @MEADOW_LIGHT@ + 0.015, 1.0), min(k, 1.0));
}
float rolls(vec2 p) {
    vec2 w = p + 0.35 * vec2(n2(p, 1.3, 701) - 0.5, n2(p, 1.3, 702) - 0.5);
    float fold = 1.0 - abs(2.0 * n2(w, 0.95, 704) - 1.0);
    float folded = smoothstep(0.34, 0.66, n2(w, 1.7, 707));
    return 0.9 * n2(w, 2.1, 703) + 0.34 * folded * fold * fold + 0.17 * n2(w, 0.42, 705)
        + 0.06 * n2(w, 0.17, 706);
}
// How hilly the ground is: the plain's own low rolls fade out where real hills rise. And which land
// it is (KINDS): sand has a light and shade of its own.
float hilly = 0.0;
int land_kind = 0;
vec3 slope_tone(vec3 c, float k) {
    if (land_kind != 1) return tone(c, k);
    return k < 0.0 ? mix(c, c * @SAND_SHADE@, min(-k, 1.0))
        : mix(c, min(c * @SAND_LIGHT@ + 0.01, 1.0), min(k * 1.2, 1.0));
}
float rolls_light(vec2 p) {
    if (hilly >= 1.0) return 0.0;
    float e = 0.02, here = rolls(p);
    float gx = (rolls(p + vec2(e, 0.0)) - here) / e, gy = (rolls(p + vec2(0.0, e)) - here) / e;
    return -(gx * @LIGHT_X@ + gy * @LIGHT_Y@) * (1.0 - hilly);
}
float meadow_lush = 0.0;
float meadow_bare = -1.0;
float meadow_snow = -1.0;
vec3 meadow_colour(vec2 p, vec4 around) {
    float l = smoothstep(0.42, 0.62, fbm(p, 0.55, 611));
    float d = smoothstep(0.52, 0.72, fbm(p, 0.45, 621));
    meadow_lush = l;
    vec3 c = mix(@MEADOW_GRASS@, @MEADOW_LUSH@, l);
    c = mix(c, @MEADOW_DRY@, 0.8 * d);
    c *= mix(vec3(1.0), @LUSH_TINT@, clamp(around.g * @WET_GAIN@, 0.0, 1.0) * @LUSH@);
    return tone(c, clamp(0.28 * rolls_light(p), -0.4, 0.4));
}
vec2 sun_wide(ivec2 art) {
    float per_col = (height_at(art + ivec2(2, 0)) - height_at(art - ivec2(2, 0))) * 0.25;
    float per_row = (height_at(art + ivec2(0, 2)) - height_at(art - ivec2(0, 2))) * 0.25;
    float gx = (per_col * slope.x + per_row * slope.y) / metres_per_unit;
    float gy = (per_col * slope.z + per_row * slope.w) / metres_per_unit;
    float nz = 1.0 / sqrt(1.0 + gx * gx + gy * gy);
    return vec2((-gx * @LIGHT_X@ - gy * @LIGHT_Y@ + @LIGHT_Z@) * nz, 1.0 - nz);
}
@DOWNS@
// How much the hillside at an art pixel faces the light, by how steep it is.
float hill_light(ivec2 art) {
    float per_col = (height_at(art + ivec2(1, 0)) - height_at(art - ivec2(1, 0))) * 0.5;
    float per_row = (height_at(art + ivec2(0, 1)) - height_at(art - ivec2(0, 1))) * 0.5;
    float gx = (per_col * slope.x + per_row * slope.y) / metres_per_unit;
    float gy = (per_col * slope.z + per_row * slope.w) / metres_per_unit;
    return -(gx * @LIGHT_X@ + gy * @LIGHT_Y@);
}
// How deep an art pixel lies in the shade of the hills towards the light.
float hill_shade(ivec2 art) {
    const float FAR[@SHADES@] = float[@SHADES@](@HILL_SHADE@);
    vec2 sun = vec2(@LIGHT_X@, @LIGHT_Y@) / length(vec2(@LIGHT_X@, @LIGHT_Y@));
    vec2 step_ = vec2(slope.x * sun.x + slope.z * sun.y, slope.y * sun.x + slope.w * sun.y);
    float here = height_at(art), over = 0.0;
    for (int i = 0; i < @SHADES@; i++) {
        float ray = here + FAR[i] * metres_per_unit * @HILL_SUN@;
        over = max(over, height_at(art + ivec2(round(step_ * FAR[i]))) - ray);
    }
    return clamp(over / @HILL_SHADE_SOFT@, 0.0, 1.0);
}
vec3 rock_colour(vec2 p) {
    vec3 c = mix(@MEADOW_ROCK@, @MEADOW_ROCK_WARM@, smoothstep(0.42, 0.6, fbm(p, 0.5, 841)));
    return mix(c, @MEADOW_ROCK_COLD@, 0.8 * smoothstep(0.5, 0.66, fbm(p, 0.35, 845)));
}
// The sand of the desert at plane point `p`: paler and lighter in broad patches, with gravel where
// the dunes lie low.
vec3 sand_colour(vec2 p) {
    vec3 c = mix(@DESERT_SAND@, @DESERT_SAND_LIGHT@, smoothstep(0.35, 0.65, fbm(p, 1.1, 911)));
    float open = smoothstep(0.42, 0.6, n2(p, 2.6, 912) + 0.25 * (n2(p, 0.9, 913) - 0.5));
    float gravel = smoothstep(0.56, 0.64, fbm(p, 0.7, 941)) * (1.0 - smoothstep(0.05, 0.3, open));
    return mix(c, @DESERT_GRAVEL@, 0.75 * gravel);
}
// The floor of the jungle at plane point `p`: grass, darker where it is lusher, and red earth.
vec3 jungle_colour(vec2 p) {
    float lush = fbm(p, 0.55, 971), earth = fbm(p, 0.42, 981);
    vec3 c = mix(@JUNGLE_GRASS@, @JUNGLE_DEEP@, smoothstep(0.4, 0.6, lush));
    return mix(c, @JUNGLE_EARTH@, 0.85 * smoothstep(0.66, 0.74, earth));
}
// The savanna's grass at plane point `p`: golden, greener where it is damper, paler where it is
// driest, with patches of red earth, lit by the low rolling ground.
vec3 savanna_colour(vec2 p) {
    vec3 c = mix(@SAVANNA_GRASS@, @SAVANNA_DAMP@, smoothstep(0.45, 0.65, fbm(p, 0.6, 1001)));
    c = mix(c, @SAVANNA_DRY@, 0.8 * smoothstep(0.55, 0.72, fbm(p, 0.45, 1005)));
    c = mix(c, @SAVANNA_EARTH@, 0.85 * smoothstep(0.68, 0.76, fbm(p, 0.4, 1011)));
    return tone(c, clamp(0.24 * rolls_light(p), -0.35, 0.35));
}
// The tundra at plane point `p`: moss, reddish heath and pale lichen in patches over hummocky
// ground.
vec3 tundra_colour(vec2 p) {
    vec3 c = mix(@TUNDRA_MOSS@, @TUNDRA_HEATH@, 0.45 * smoothstep(0.4, 0.7, fbm(p, 0.3, 1031)));
    c = mix(c, @TUNDRA_LICHEN@, 0.5 * smoothstep(0.58, 0.75, fbm(p, 0.25, 1037)));
    return tone(c, clamp(0.24 * rolls_light(p), -0.35, 0.35));
}
// The taiga's floor at plane point `p`: moss, brown needles where the litter lies thick, dark
// bilberry and pale reindeer lichen.
vec3 taiga_colour(vec2 p) {
    vec3 c = mix(@TAIGA_MOSS@, @TAIGA_NEEDLES@, 0.8 * smoothstep(0.5, 0.66, fbm(p, 0.45, 1061)));
    c = mix(c, @TAIGA_BERRY@, 0.7 * smoothstep(0.5, 0.64, fbm(p, 0.35, 1067)));
    c = mix(c, @TAIGA_LICHEN@, 0.6 * smoothstep(0.6, 0.72, fbm(p, 0.35, 1071)));
    return tone(c, clamp(0.2 * rolls_light(p), -0.3, 0.3));
}
// The badlands at plane point `p`: gravelly earth, paler in patches, under dry grass, with grey sage
// and small pans of clay, lit by the low rolling ground.
vec3 badlands_colour(vec2 p) {
    vec3 c = mix(@BADLANDS_EARTH@, @BADLANDS_PALE@, smoothstep(0.4, 0.65, fbm(p, 0.9, 1101)));
    c = mix(c, @BADLANDS_GRASS@, 0.8 * smoothstep(0.36, 0.6, fbm(p, 0.5, 1105)));
    c = mix(c, @BADLANDS_SAGE@, 0.45 * smoothstep(0.54, 0.72, fbm(p, 0.32, 1107)));
    c = mix(c, @BADLANDS_CLAY@, 0.8 * smoothstep(0.73, 0.8, fbm(p, 0.42, 1109)));
    return tone(c, clamp(0.11 * rolls_light(p), -0.2, 0.2));
}
// The colour of the ground FRAGMENT lays itself, by its kind (KINDS), at plane point `p`.
vec3 laid_colour(int kind, vec2 p, vec4 around) {
    return kind == 3 ? meadow_colour(p, around) : kind == 1 ? sand_colour(p)
        : kind == 2 ? jungle_colour(p) : kind == 4 ? savanna_colour(p)
        : kind == 5 ? tundra_colour(p) : kind == 6 ? taiga_colour(p) : badlands_colour(p);
}
vec3 meadow_raised(vec3 c, vec4 raised, ivec2 art, vec2 p, bool alpine) {
    float above = raised.x, m = raised.y, h = raised.z;
    vec2 facing = sun(art);
    float s = facing.x, steep = facing.y;
    if (alpine) c = mix(c, @MEADOW_ALPINE@, 0.8 * m);
    float k = smoothstep(0.0, 0.5, m + h) * 1.5 * (s - 0.54);
    if (hilly > 0.0) {
        float up = downs(p);
        if (alpine) c = mix(c, @HILL_TOP@, @HILL_TURF@ * hilly * smoothstep(@HILL_TOPS@, up));
        if (land_kind != 1 && land_kind != 7) {
            c *= mix(vec3(1.0), @HILL_HOLLOW@, hilly * (1.0 - smoothstep(0.3, 0.5, up)));
        }
        k = mix(k, @HILL_LIGHT@ * hill_light(art), hilly);
        k = mix(k, min(k, -@HILL_SHADE_DEEP@), hill_shade(art) * hilly);
    }
    c = slope_tone(c, clamp(k, -0.85, 0.75));
    if (m <= 0.0) return c;
    vec2 wide = sun_wide(art);
    vec2 a = vec2(art);
    float edge = (n2(a, 1.7, 861) - 0.5) * 0.5 + (n2(a, 0.55, 862) - 0.5) * 0.35;
    float treeline = @TREELINE@ + @TREELINE_SPREAD@ * n2(p, 0.7, 8);
    float cut = clamp(-2.0 * h, 0.0, 1.0);
    float bare = ((above - treeline) / 260.0 + (0.6 * steep + 0.4 * wide.y) * 1.5 - 0.5) * m
        + 0.5 * edge - 0.6 * (1.0 - smoothstep(0.0, 0.35, m));
    bare = mix(bare, max(bare, 0.5 + 0.5 * edge), cut);
    meadow_bare = bare;
    float rocks = smoothstep(0.1, 0.14, bare);
    c = tone(c, -0.35 * smoothstep(-0.2, 0.1, bare));
    if (rocks > 0.0) {
        float k = 1.8 * (s - 0.46);
        k = k < 0.0 ? k / (1.0 - 0.55 * k) : k / (1.0 + 0.35 * k);
        vec3 r = tone(rock_colour(p), clamp(1.15 * k, -1.0, 1.0));
        c = mix(c, r * mix(0.75, 1.0, smoothstep(0.1, 0.35, bare)), rocks);
    }
    float snowline = @SNOWLINE@ + @SNOWLINE_SPREAD@ * n2(p, 0.6, 9) - 140.0 * (1.0 - s);
    float lying = 1.75 - (0.5 * steep + 0.5 * wide.y) * 2.4;
    float snow = min((above - snowline) / 200.0, lying) + 0.8 * edge - cut;
    meadow_snow = snow;
    float white = smoothstep(0.3, 0.34, snow);
    c = mix(c, c * @MEADOW_SNOW_SHADOW@, (1.0 - white) * smoothstep(0.1, 0.3, snow) * 0.5);
    if (white > 0.0) {
        float t = 0.6 * s + 0.4 * wide.x
            + 0.16 * (n2(a + vec2(-0.5), 2.2, 851) - n2(a + vec2(0.5), 2.2, 851));
        float k = clamp((t + 0.12) / 0.95, 0.0, 1.0);
        vec3 w = k < 0.55 ? mix(@MEADOW_SNOW_SHADE@, @MEADOW_SNOW@, k / 0.55)
            : mix(@MEADOW_SNOW@, @MEADOW_SNOW_LIT@, (k - 0.55) / 0.45);
        c = mix(c, w, white);
    }
    return c;
}
"""


# The ground of the meadows up close, as BLOW_UP lays it over the art pixels by what FRAGMENT's
# second run wrote of them (MEADOW): fine short blades, tufts of grass and of longer grass with
# their shade, drifts of flowers, loose stones at the foot of the rock, the faces of the rock in
# blocks of four sizes with fissures between the biggest, and the snow's soft relief; each is
# left out where it would take less than a pixel or two.
MEADOW_DETAIL = """float mhash(int a, int b, int seed) {
    uint h = uint(a + 1048576) * 73856093u ^ uint(b + 1048576) * 19349663u
        ^ uint(seed) * 83492791u;
    h ^= h >> 16u;
    h *= 0x7FEB352Du;
    h ^= h >> 15u;
    h *= 0x846CA68Bu;
    h ^= h >> 16u;
    return float(h & 0xFFFFFFu) / 16777216.0;
}
float n2(vec2 q, float size, int seed) {
    return noise(q, 1.0 / size, float(seed) * 37.1 + 500.0, float(seed) * 11.3 + 500.0);
}
float fbm(vec2 q, float size, int seed) {
    return 0.55 * n2(q, size, seed) + 0.28 * n2(q, size * 0.47, seed + 1)
        + 0.17 * n2(q, size * 0.21, seed + 2);
}
vec3 tone(vec3 c, float k) {
    return k < 0.0 ? mix(c, c * @MEADOW_SHADE@, min(-k, 1.0))
        : mix(c, min(c * @MEADOW_LIGHT@ + 0.015, 1.0), min(k, 1.0));
}
float seen(float size) {
    return smoothstep(0.0, 1.0, clamp((size * scale - 1.0) / 2.0, 0.0, 1.0));
}
float nap(vec2 a, float wide, int seed) {
    float lean = (n2(a, wide * 9.0, seed) - 0.5) * 0.5;
    vec2 b = vec2(a.x + lean * fract(a.y / (wide * 9.0)) * wide, a.y);
    float i = floor(b.x / wide);
    float v = b.y / (wide * 4.2) + mhash(int(i), 7, seed + 1) * 7.0;
    float j = floor(v);
    float own = mhash(int(i), int(j), seed + 2);
    float round_ = 1.0 - abs(b.x / wide - i - 0.5) * 1.1;
    return ((own - 0.5) * 0.9 + ((1.0 - (v - j)) - 0.5) * 0.7) * round_;
}
vec3 tufts(vec2 a, float size, float share, int seed) {
    vec2 box = size * vec2(1.0, 0.6);
    ivec2 c = ivec2(floor(a / box));
    float front = -1e9, shade = 0.0;
    vec2 found = vec2(0.0);
    for (int dj = -1; dj <= 2; dj++) {
        for (int di = -1; di <= 1; di++) {
            ivec2 g = c + ivec2(di, dj);
            if (mhash(g.x, g.y, seed) >= share) continue;
            vec2 root = (vec2(g) + vec2(mhash(g.x, g.y, seed + 1), mhash(g.x, g.y, seed + 2)))
                * box;
            float tall = size * (0.62 + 0.6 * mhash(g.x, g.y, seed + 3));
            vec2 d = a - root;
            vec2 s = (d - vec2(0.42, 0.02) * tall) / (vec2(0.62, 0.24) * tall);
            shade = max(shade, smoothstep(1.0, 0.3, dot(s, s)));
            if (root.y <= front) continue;
            float v = -d.y / tall;
            if (v < 0.0 || v > 1.0) continue;
            float l = d.x / (tall * 0.6 * (0.3 + 0.7 * v));
            if (abs(l) >= 1.0) continue;
            float k = (l * 0.5 + 0.5) * 7.0;
            int blade = int(floor(k));
            float own = mhash(g.x * 7 + blade, g.y * 3 + blade, seed + 4);
            float most = (0.55 + 0.45 * own) * (1.0 - 0.35 * l * l);
            if (v > most) continue;
            float t = v / most;
            if (abs(fract(k) - 0.5) > 0.5 * (1.15 - t)) continue;
            found = vec2(-0.75 + 1.35 * t - 0.3 * l + 0.5 * (own - 0.5), 1.0);
            front = root.y;
        }
    }
    return vec3(found, shade);
}
vec4 blooms(vec2 a, vec2 p, float share) {
    float gap = 0.3, size = 0.13;
    vec4 found = vec4(0.0);
    for (int layer = 0; layer < 2; layer++) {
        int sd = 671 + layer * 20;
        vec2 b = layer == 0 ? a : vec2(a.x * 0.83 + a.y * 0.71, a.y * 0.83 - a.x * 0.35);
        vec2 box = vec2(gap, gap * 0.75) * (layer == 0 ? 1.0 : 1.23);
        ivec2 g = ivec2(floor(b / box));
        if (mhash(g.x, g.y, sd + 5) > share) continue;
        vec2 root = (vec2(g) + 0.12 + 0.76 * vec2(mhash(g.x, g.y, sd), mhash(g.x, g.y, sd + 1)))
            * box;
        float kind = n2(p, 0.8, 673) + 0.1 * (mhash(g.x, g.y, sd + 3) - 0.5);
        float radius = 0.5 * size * (0.6 + 0.8 * mhash(g.x, g.y, sd + 6)) * scale;
        float reach = max(radius, 0.7);
        float d = length((b - root) * vec2(1.0, 1.3)) * scale;
        float cover = clamp(reach + 0.5 - d, 0.0, 1.0)
            * min((radius / reach) * (radius / reach) * 1.2, 1.0);
        vec3 c = kind < 0.42 ? @DAISY@ : kind < 0.58 ? @BUTTERCUP@ : kind < 0.68 ? @POPPY@ : @CLOVER@;
        if (cover > found.a) found = vec4(c, cover);
    }
    return found;
}
float facet(vec2 q, int seed, out ivec2 id, out vec2 from) {
    ivec2 c = ivec2(floor(q));
    float f1 = 99.0, f2 = 99.0;
    id = c;
    from = vec2(0.0);
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            ivec2 g = c + ivec2(i, j);
            vec2 o = vec2(g) + vec2(mhash(g.x, g.y, seed), mhash(g.x, g.y, seed + 1));
            float m = length(o - q);
            if (m < f1) {
                f2 = f1;
                f1 = m;
                id = g;
                from = q - o;
            } else if (m < f2) {
                f2 = m;
            }
        }
    }
    return f2 - f1;
}
vec2 blocks(vec2 a, int seed) {
    vec2 w = a + vec2(1.5 * (n2(a, 2.9, seed) - 0.5), 1.2 * (n2(a, 3.7, seed + 1) - 0.5))
        + 0.34 * vec2(n2(a, 0.75, seed + 2) - 0.5, n2(a, 0.75, seed + 3) - 0.5);
    float k = 0.0, dark = 0.0;
    float sizes[4] = float[4](6.2, 2.7, 1.2, 0.46);
    float deep[4] = float[4](0.55, 0.62, 0.5, 0.36);
    for (int i = 0; i < 4; i++) {
        float shown = seen(sizes[i] * 0.34);
        if (shown <= 0.0) continue;
        ivec2 id;
        vec2 from;
        float lean = (mhash(i, seed, 5) - 0.5) * 0.5;
        float squash = i == 0 ? 2.6 : i == 1 ? 2.1 : 1.5;
        float gap = facet(vec2(w.x + lean * w.y, w.y / squash) / sizes[i], seed + 10 + i * 10,
                          id, from);
        vec2 tilt = vec2(mhash(id.x, id.y, seed + 13 + i * 10),
                         mhash(id.x, id.y, seed + 14 + i * 10)) - 0.5;
        k += shown * deep[i] * (-tilt.x * 1.5 - tilt.y * 0.8 - 0.45 * from.y - 0.35 * from.x);
        if (i < 2) {
            float fissure = step(0.62, mhash(id.x, id.y, seed + 15 + i * 10))
                * (0.4 - 0.14 * float(i)) * (1.0 - smoothstep(0.0, 0.3 / sizes[i], gap));
            dark = max(dark, shown * fissure);
        }
    }
    return vec2(k, dark);
}
vec3 stones(vec2 a, float size, float share, int seed) {
    vec2 box = size * vec2(1.0, 0.7);
    ivec2 c = ivec2(floor(a / box));
    vec3 found = vec3(0.0);
    for (int dj = -1; dj <= 1; dj++) {
        for (int di = -1; di <= 1; di++) {
            ivec2 g = c + ivec2(di, dj);
            if (mhash(g.x, g.y, seed) >= share) continue;
            vec2 at = (vec2(g) + vec2(mhash(g.x, g.y, seed + 1), mhash(g.x, g.y, seed + 2)))
                * box;
            float r = size * (0.2 + 0.28 * mhash(g.x, g.y, seed + 3));
            vec2 d = (a - at) / vec2(r, r * 0.72);
            float turn = atan(d.y, d.x);
            float edge = 1.0 + 0.2 * sin(turn * 3.0 + 6.0 * mhash(g.x, g.y, seed + 4))
                + 0.12 * sin(turn * 5.0 + 9.0 * mhash(g.x, g.y, seed + 5));
            vec2 under = d - vec2(0.55, 0.4);
            found.z = max(found.z, smoothstep(1.15, 0.6, length(under)));
            if (length(d) / edge < 1.0) {
                found = vec3(0.55 * (-d.x * 0.6 - d.y * 0.9)
                             + 0.4 * (mhash(g.x, g.y, seed + 6) - 0.4), 1.0, found.z);
            }
        }
    }
    return found;
}
vec3 stone_colour(vec2 p) {
    return mix(@MEADOW_ROCK@, @MEADOW_ROCK_WARM@, smoothstep(0.42, 0.6, fbm(p, 0.5, 841)));
}
// How the edges of patches fray up close, about -0.5 to 0.5: noise over half an art pixel and finer.
float frayed(vec2 a) {
    return (n2(a, 0.5, 601) - 0.5) * 0.6 * seen(0.5) + (n2(a, 0.16, 602) - 0.5) * 0.5 * seen(0.16);
}
// Dunes the wind from the west heaped, `size` cells apart and up to `most` high: how the sand at a
// point is lit (below 0 on the steep lee side in the shade) and how far up its dune it lies.
vec2 dune(vec2 p, float size, int seed, float most) {
    vec2 w = p + size * vec2(0.62 * (n2(p, size * 1.9, seed) - 0.5)
                             + 0.2 * (n2(p, size * 0.6, seed + 1) - 0.5), 0.0);
    float u = (w.x * 0.86 + w.y * 0.5) / size + 1.6 * n2(p, size * 3.4, seed + 2);
    float part = fract(u);
    float row = floor(u);
    float along = (w.y * 0.86 - w.x * 0.5) / size;
    float high = most * smoothstep(0.28, 0.62, n2(vec2(along + row * 7.3, row * 3.1), 1.15, seed + 3));
    float crest = 0.68 + 0.1 * (n2(vec2(along, row * 2.7), 0.7, seed + 4) - 0.5);
    if (part < crest) {
        float t = part / crest;
        return vec2(high * (0.1 + 0.34 * t * t), high * t);
    }
    float t = (part - crest) / (1.0 - crest);
    return vec2(-high * (0.8 - 0.62 * smoothstep(0.35, 1.0, t)), high * (1.0 - t));
}
// Ripples of sand running across the wind, `size` art pixels apart: about -1 to 1.
float ripple(vec2 a, float size, int seed) {
    vec2 w = vec2(a.x + 2.2 * size * (n2(a, size * 5.0, seed) - 0.5) + 0.6 * a.y, a.y * 1.7);
    float part = fract(w.x / size + 0.8 * n2(a, size * 11.0, seed + 1));
    return part < 0.66 ? part / 0.66 - 0.35 : (part - 0.66) / 0.34 * 1.2 - 1.0;
}
// Sand lit warmer and shaded redder than grass, `k` from -1 to 1 as in tone.
vec3 sand_tone(vec3 c, float k) {
    return k < 0.0 ? mix(c, c * @SAND_SHADE@, min(-k, 1.0))
        : mix(c, min(c * @SAND_LIGHT@ + 0.01, 1.0), min(k * 1.4, 1.0));
}
// The sand of the desert up close: its dunes, big and small, lit with crisp crests, ripples across
// the wind, a fine grain, and stones lying thicker on the gravel.
vec3 sand_detail(vec3 rgb, vec2 a, vec2 p) {
    float edge = frayed(a);
    float open = smoothstep(0.42, 0.6, n2(p, 2.6, 912) + 0.25 * (n2(p, 0.9, 913) - 0.5));
    vec2 d = dune(p, 1.05, 921, open);
    vec2 small = dune(p + 3.0, 0.4, 931, 0.5 * (1.0 - 0.6 * open));
    float gravel = smoothstep(0.56, 0.64, fbm(p, 0.7, 941) + 0.12 * edge)
        * (1.0 - smoothstep(0.05, 0.3, open));
    float k = d.x + small.x * (1.0 - gravel) * (d.x < 0.0 ? 0.3 : 1.0);
    k += 0.2 * seen(0.9) * ripple(a, 1.5, 951) * (1.0 - gravel) * (d.x < -0.1 ? 0.35 : 1.0);
    k += 0.18 * seen(0.2) * ripple(a, 0.42, 955) * (1.0 - gravel);
    k += 0.5 * seen(0.07) * (n2(a, 0.06, 958) - 0.5);
    rgb = sand_tone(rgb, clamp(k * 0.95, -0.95, 0.8));
    if (seen(0.3) > 0.0) {
        vec3 st = stones(a, 0.6, 0.5 * gravel + 0.015, 961);
        vec3 pebble = mix(@PEBBLE_WARM@, @PEBBLE_COLD@,
                          mhash(int(floor(a.x / 0.6)), int(floor(a.y / 0.42)), 967));
        rgb = tone(rgb, -0.4 * st.z * seen(0.3));
        rgb = mix(rgb, tone(pebble, st.x), st.y * seen(0.3));
    }
    return rgb;
}
// Rosettes of ferns and broad leaves, one from a share of the squares `size` art pixels across:
// rgb and cover, with the shade they cast in `cast_`.
vec4 ferns(vec2 a, float size, float share, int seed, inout float cast_) {
    vec2 box = size * vec2(1.0, 0.62);
    ivec2 c = ivec2(floor(a / box));
    vec4 found = vec4(0.0);
    float front = -1e9;
    for (int dj = -1; dj <= 1; dj++) {
        for (int di = -1; di <= 1; di++) {
            ivec2 g = c + ivec2(di, dj);
            if (mhash(g.x, g.y, seed) >= share) continue;
            vec2 root = (vec2(g) + vec2(mhash(g.x, g.y, seed + 1), mhash(g.x, g.y, seed + 2)))
                * box;
            float r = size * (0.42 + 0.22 * mhash(g.x, g.y, seed + 3));
            vec2 s = (a - root - vec2(0.3, 0.16) * r) / (vec2(1.0, 0.6) * r);
            cast_ = max(cast_, smoothstep(1.05, 0.4, length(s)));
            vec2 d = (a - root) / vec2(r, 0.66 * r);
            float m = length(d);
            if (m > 1.0 || root.y < front) continue;
            bool broad = mhash(g.x, g.y, seed + 4) < 0.4;
            float leaves = broad ? 6.0 : 9.0;
            float turn = (atan(d.y, d.x) / 6.2831853 + mhash(g.x, g.y, seed + 5)) * leaves;
            float leaf = floor(turn), off = (fract(turn) - 0.5) * 2.0;
            float own = mhash(int(leaf) + g.x * 11, g.y, seed + 6);
            float most = 0.72 + 0.28 * own;
            float wide = broad ? 0.95 * sqrt(max(sin(3.14159 * min(m / most, 1.0)), 0.0))
                : 0.8 * (1.0 - 0.75 * m / most);
            if (m > most || abs(off) > wide) continue;
            float axis = (leaf + 0.5) / leaves - mhash(g.x, g.y, seed + 5);
            vec2 way = vec2(cos(axis * 6.2831853), sin(axis * 6.2831853));
            float k = -0.42 * way.x - 0.5 * way.y + 0.25 * sign(off) * (way.y * 0.5 - way.x * 0.6)
                + 0.5 * (m - 0.45) + 0.3 * (own - 0.5);
            if (!broad) k += 0.25 * seen(0.12 * size) * (fract(m * 9.0 + abs(off) * 1.5) - 0.5);
            if (abs(off) < 0.12) k += 0.2 * seen(0.06 * size);
            vec3 green = mix(broad ? @BROAD_LEAF@ : @FERN@, @FERN_TIP@, 0.5 * mhash(g.x, g.y, seed + 7));
            found = vec4(tone(green, clamp(k, -0.9, 1.0)), 1.0);
            front = root.y;
        }
    }
    return found;
}
// The floor of the jungle up close: fine blades, tufts, ferns and broad leaves where it is lush,
// and patches of red earth among them.
vec3 jungle_detail(vec3 rgb, vec2 a, vec2 p) {
    float edge = frayed(a);
    float lush = fbm(p, 0.55, 971) + 0.1 * edge, earth = fbm(p, 0.42, 981) + 0.16 * edge;
    float bare = smoothstep(0.66, 0.74, earth);
    rgb = tone(rgb, 0.8 * seen(0.12) * nap(a, 0.085, 641) * (1.0 - 0.6 * bare)
                    + 0.25 * bare * (n2(a, 0.4, 987) - 0.5));
    if (seen(0.5) > 0.0) {
        vec3 t = tufts(a, 0.85, 0.4 * (1.0 - 0.8 * bare), 651);
        rgb = tone(rgb, -0.4 * t.z * seen(0.5));
        rgb = mix(rgb, tone(@JUNGLE_BLADE@, t.x), t.y * seen(0.5));
    }
    if (seen(0.8) > 0.0) {
        float cast_ = 0.0;
        float grow = smoothstep(0.45, 0.65, lush) * (1.0 - bare);
        vec4 f = ferns(a, 1.7, 0.1 + 0.6 * grow, 991, cast_);
        rgb = tone(rgb, -0.55 * cast_ * seen(0.8));
        rgb = mix(rgb, f.rgb, f.a * seen(0.8));
    }
    return rgb;
}
// A deposit's sign as a model lying on the ground: a boulder of rock with a vein of the deposit's
// ore across it and two stones beside it, in the middle of the block of 12 art pixels where
// FRAGMENT marked one (its params a little under their kind, the deposit in their green). `g` is
// the art pixel point, `rgb` the ground there from 0 to 1.
vec3 deposit_sign(vec3 rgb, vec2 g) {
    ivec2 block = ivec2(floor(g / 12.0));
    vec2 l = g - vec2(block) * 12.0;
    if (l.x < 2.4 || l.x > 10.4 || l.y < 5.0 || l.y > 10.6) return rgb;
    ivec2 at = block * 12 + ivec2(5, 7) - art_origin;
    ivec2 size = textureSize(params, 0);
    if (at.x < 0 || at.y < 0 || at.x >= size.x || at.y >= size.y) return rgb;
    vec4 mark = texelFetch(params, at, 0);
    float kind = round(mark.r * float(@KINDS@));
    if (mark.r * 255.0 - kind * 255.0 / float(@KINDS@) > -0.5 * @SIGN_MARK_BYTES@) return rgb;
    vec3 vein = VEINS[clamp(int(round(mark.g * 255.0)), 0, @SPECK_COUNT@ - 1)];
    vec2 jiggle = vec2(mhash(block.x, block.y, 1301), mhash(block.x, block.y, 1302)) - 0.5;
    vec2 middles[3] = vec2[3](vec2(6.1, 7.5) + 0.4 * jiggle, vec2(3.7, 8.6) - 0.3 * jiggle,
                              vec2(8.7, 8.7) + vec2(0.3, -0.2) * jiggle.yx);
    vec2 radii[3] = vec2[3](vec2(2.0, 1.4), vec2(0.8, 0.58), vec2(0.62, 0.46));
    float shadow = 0.0;
    for (int i = 0; i < 3; i++) {
        vec2 under = (l - middles[i]) / radii[i] - vec2(0.5, 0.42);
        shadow = max(shadow, smoothstep(1.2, 0.55, length(under)));
    }
    rgb = tone(rgb, -0.5 * shadow);
    vec3 rock = mix(mix(@ORE_ROCK@, @MEADOW_ROCK@, 0.45), @MEADOW_ROCK_WARM@,
                    0.4 * mhash(block.x, block.y, 1303));
    float edge = 0.7 / max(scale, 1.0);
    vec2 w = l + vec2(block) * 12.0;
    for (int i = 2; i >= 0; i--) {
        vec2 d = (l - middles[i]) / radii[i];
        float turn = atan(d.y, d.x);
        float rim = 1.0 + 0.13 * sin(turn * 3.0 + 6.2832 * mhash(block.x, block.y, 1310 + i))
            + 0.07 * sin(turn * 5.0 + 6.2832 * mhash(block.x, block.y, 1320 + i));
        float out_ = length(d) / rim;
        float cover = 1.0 - smoothstep(1.0 - edge / radii[i].y, 1.0, out_);
        if (cover <= 0.0) continue;
        vec2 top = d + vec2(0.2, 0.32);
        float facets = i == 0 ? 6.0 : 4.0;
        float spin = mhash(block.x, block.y, 1330 + i);
        float turned = (atan(top.y, top.x) / 6.2832 + spin) * facets;
        float part = floor(turned);
        float mid = (part + 0.5) / facets - spin;
        vec2 way = vec2(cos(mid * 6.2832), sin(mid * 6.2832));
        float crown = smoothstep(0.38, 0.5, length(top));
        vec2 slope = mix(vec2(0.0), way * (0.55 + 0.35 * mhash(int(part) + block.x * 7, block.y + i, 1341)),
                         crown) + 0.45 * d * smoothstep(0.55, 1.0, out_);
        float k = 0.1 - 1.1 * (0.6 * slope.x + 0.8 * slope.y)
            + 0.18 * (mhash(int(part) + block.x * 7, block.y + i, 1340) - 0.5);
        k -= 0.55 * smoothstep(0.78, 1.0, out_) * smoothstep(-0.2, 0.6, d.y);
        k += seen(0.3) * 0.3 * (n2(w, 0.3, 1342 + i) - 0.5) + seen(0.1) * 0.25 * (n2(w, 0.09, 1345) - 0.5);
        float crack = min(abs(fract(turned) - 0.0), abs(fract(turned) - 1.0)) * length(top) * 6.2832
            / facets * radii[i].y;
        k -= seen(0.15) * 0.5 * crown * (1.0 - smoothstep(0.0, max(0.07, 0.6 / max(scale, 1.0)), crack));
        vec3 here = tone(rock, clamp(k, -0.95, 0.5));
        float lump = n2(w, 0.35, 1352);
        if (i == 0) {
            float a = 0.6 * (mhash(block.x, block.y, 1350) - 0.5);
            float across = dot(l - middles[0], vec2(-sin(a), cos(a))) + 0.25 * (n2(w, 0.8, 1353) - 0.5);
            float wide = max(0.09 + 0.07 * lump, 0.75 / max(scale, 1.0));
            float seam = 1.0 - smoothstep(wide, wide + edge, abs(across));
            seam *= 1.0 - smoothstep(0.82, 0.97, out_);
            float glint = smoothstep(0.55, 0.8, n2(w, 0.08, 1354)) * seen(0.1);
            here = mix(here, tone(vein, clamp(k * 1.1 + 0.1 + 0.6 * glint, -0.85, 1.0)), 0.85 * seam);
        }
        rgb = mix(rgb, here, cover);
    }
    return rgb;
}
// Small round heads, such as cotton grass, one in a share of the boxes 0.3 art pixels across: how
// much of the pixel they cover.
float heads(vec2 a, float share, float size, int seed) {
    vec2 box = vec2(0.3, 0.225);
    ivec2 g = ivec2(floor(a / box));
    if (mhash(g.x, g.y, seed) > share) return 0.0;
    vec2 root = (vec2(g) + 0.12 + 0.76 * vec2(mhash(g.x, g.y, seed + 1), mhash(g.x, g.y, seed + 2)))
        * box;
    float radius = 0.5 * size * (0.6 + 0.8 * mhash(g.x, g.y, seed + 3)) * scale;
    float reach = max(radius, 0.7);
    float d = length((a - root) * vec2(1.0, 1.3)) * scale;
    return clamp(reach + 0.5 - d, 0.0, 1.0) * min((radius / reach) * (radius / reach) * 1.2, 1.0);
}
// Hummocks of moss about `size` art pixels across: how much a point faces the light on them, about
// -1 to 1.
float hummocks(vec2 a, float size, int seed) {
    float e = 0.15 * size;
    vec2 q = vec2(a.x, a.y * 1.5);
    float h = n2(q, size, seed) + 0.5 * n2(q, size * 0.45, seed + 1);
    float hx = n2(q + vec2(e, 0.0), size, seed) + 0.5 * n2(q + vec2(e, 0.0), size * 0.45, seed + 1);
    float hy = n2(q + vec2(0.0, e), size, seed) + 0.5 * n2(q + vec2(0.0, e), size * 0.45, seed + 1);
    return -((hx - h) * 0.6 + (hy - h) * 0.8) / e * size;
}
// Termite mounds, one in a share of the boxes `size` art pixels across: tapering cones of earth lit
// from the left, their tone and cover, and the shade they cast in z.
vec3 mounds(vec2 a, float size, float share, int seed) {
    vec2 box = size * vec2(1.0, 0.62);
    ivec2 c = ivec2(floor(a / box));
    vec3 found = vec3(0.0);
    float front = -1e9;
    float soft = 0.7 / max(scale, 1.0);
    for (int dj = -1; dj <= 2; dj++) {
        for (int di = -1; di <= 1; di++) {
            ivec2 g = c + ivec2(di, dj);
            if (mhash(g.x, g.y, seed) >= share) continue;
            vec2 root = (vec2(g) + vec2(mhash(g.x, g.y, seed + 1), mhash(g.x, g.y, seed + 2)))
                * box;
            float tall = size * (0.3 + 0.22 * mhash(g.x, g.y, seed + 3));
            float wide = tall * (0.42 + 0.16 * mhash(g.x, g.y, seed + 4));
            vec2 d = a - root;
            vec2 s = (d - vec2(0.9, 0.12) * wide) / vec2(1.4 * wide, 0.42 * wide);
            found.z = max(found.z, smoothstep(1.0, 0.35, dot(s, s)));
            if (root.y <= front) continue;
            float v = clamp(-d.y / tall, 0.0, 1.0);
            float lump = 1.0 + 0.14 * sin(v * 11.0 + 6.2832 * mhash(g.x, g.y, seed + 5))
                + 0.12 * (n2(vec2(d.x * 2.0, d.y), 0.25 * wide, seed + 7) - 0.5);
            float half_ = wide * pow(1.0 - v, 0.8) * lump + 0.05 * wide;
            float body = d.y <= 0.0 && -d.y <= tall ? abs(d.x) - half_ : 1e3;
            float foot = (length(d / vec2(wide, 0.38 * wide)) - 1.0) * 0.38 * wide;
            float cover = 1.0 - smoothstep(-soft, soft, min(body, foot));
            if (cover <= 0.0) continue;
            float across = clamp(d.x / max(half_, 0.05), -1.0, 1.0);
            found.xy = vec2(-0.7 * across + 0.25 * v - 0.15 + 0.35 * (n2(a, 0.12, seed + 6) - 0.5)
                            + 0.25 * seen(0.1) * (n2(vec2(a.x * 3.0, a.y), 0.15, seed + 8) - 0.5),
                            cover);
            front = root.y;
        }
    }
    return found;
}
// The savanna up close: fine blades, tall tussocks with pale heads where it is dry, red earth with a
// few stones, and the termites' mounds.
vec3 savanna_detail(vec3 rgb, vec2 a, vec2 p) {
    float edge = frayed(a);
    float bare = smoothstep(0.68, 0.76, fbm(p, 0.4, 1011) + 0.16 * edge);
    float dry = smoothstep(0.55, 0.72, fbm(p, 0.45, 1005));
    rgb = tone(rgb, 0.85 * seen(0.12) * nap(a, 0.08, 1021) * (1.0 - 0.7 * bare)
                    + 0.35 * bare * seen(0.08) * (n2(a, 0.07, 1022) - 0.5));
    if (seen(0.45) > 0.0) {
        vec3 t = tufts(a, 0.8, 0.5 * (1.0 - bare), 1023);
        rgb = tone(rgb, -0.35 * t.z * seen(0.45));
        rgb = mix(rgb, tone(rgb * 1.04, t.x), t.y * seen(0.45));
    }
    if (seen(0.7) > 0.0) {
        vec3 u = tufts(a, 1.45, (0.3 + 0.25 * dry) * (1.0 - bare), 1025);
        vec3 blade = mix(rgb * 1.05, @SAVANNA_TIPS@, 0.45);
        rgb = tone(rgb, -0.4 * u.z * seen(0.7));
        rgb = mix(rgb, tone(blade, u.x), u.y * seen(0.7));
    }
    if (seen(0.35) > 0.0) {
        vec3 st = stones(a, 0.7, 0.3 * bare, 1027);
        rgb = tone(rgb, -0.45 * st.z * seen(0.35));
        rgb = mix(rgb, tone(stone_colour(p) * vec3(1.04, 0.96, 0.9), st.x), st.y * seen(0.35));
    }
    vec3 m = mounds(a, 6.0, 0.015 + 0.035 * dry, 1029);
    rgb = tone(rgb, -0.45 * m.z);
    return mix(rgb, tone(@TERMITE_EARTH@, m.x), m.y);
}
// The tundra up close: hummocks of moss, low shrubs of heath, crusts of pale lichen, stones, and the
// white heads of cotton grass in the damp moss.
vec3 tundra_detail(vec3 rgb, vec2 a, vec2 p) {
    float edge = frayed(a);
    float heath = smoothstep(0.4, 0.7, fbm(p, 0.3, 1031) + 0.1 * edge);
    float lichen = smoothstep(0.58, 0.75, fbm(p, 0.25, 1037) + 0.14 * edge);
    rgb = tone(rgb, 0.3 * seen(0.3) * hummocks(a, 0.9, 1041));
    rgb = tone(rgb, 0.6 * seen(0.1) * nap(a, 0.06, 1043));
    if (seen(0.4) > 0.0) {
        vec3 t = tufts(a, 0.5, 0.12 + 0.45 * heath * (1.0 - lichen), 1044);
        rgb = tone(rgb, -0.3 * t.z * seen(0.4));
        rgb = mix(rgb, tone(@TUNDRA_HEATH@ * 0.95, t.x), t.y * seen(0.4));
    }
    float crust = smoothstep(0.5, 0.58, n2(a, 0.22, 1045)) * lichen * seen(0.15);
    rgb = mix(rgb, tone(@TUNDRA_LICHEN@, 0.3 * (n2(a, 0.05, 1046) - 0.5)), 0.7 * crust);
    if (seen(0.35) > 0.0) {
        vec3 st = stones(a, 0.85, 0.05 + 0.2 * lichen, 1047);
        rgb = tone(rgb, -0.45 * st.z * seen(0.35));
        rgb = mix(rgb, tone(stone_colour(p), st.x), st.y * seen(0.35));
    }
    float damp = (1.0 - heath) * (1.0 - lichen) * smoothstep(0.5, 0.65, fbm(p, 0.3, 1049));
    if (damp > 0.0) rgb = mix(rgb, @COTTON_GRASS@, heads(a, 0.3 * damp, 0.11, 1051));
    return rgb;
}
// The taiga's floor up close: hummocks of moss, needles where the litter lies thick, clumps of
// bilberry and crusts of pale reindeer lichen.
vec3 taiga_detail(vec3 rgb, vec2 a, vec2 p) {
    float edge = frayed(a);
    float needles = smoothstep(0.5, 0.66, fbm(p, 0.45, 1061) + 0.1 * edge);
    float berry = smoothstep(0.5, 0.64, fbm(p, 0.35, 1067) + 0.12 * edge);
    float lichen = smoothstep(0.6, 0.72, fbm(p, 0.35, 1071) + 0.14 * edge);
    rgb = tone(rgb, 0.3 * seen(0.25) * hummocks(a, 0.6, 1081) * (1.0 - needles));
    rgb = tone(rgb, seen(0.07) * (0.25 + 0.45 * needles) * (n2(a, 0.05, 1083) - 0.5));
    float clumps = smoothstep(0.5, 0.56, n2(a, 0.35, 1085) + 0.35 * (berry - 0.5)) * seen(0.2)
        * (1.0 - lichen);
    rgb = tone(rgb, -0.3 * clumps);
    rgb = mix(rgb, tone(@TAIGA_BERRY@, 0.45 * hummocks(a, 0.16, 1086)), clumps);
    float crust = smoothstep(0.56, 0.62, n2(a, 0.18, 1087) + 0.4 * (lichen - 0.5)) * seen(0.15);
    return mix(rgb, tone(@TAIGA_LICHEN@, 0.35 * (n2(a, 0.05, 1088) - 0.5)), 0.7 * crust);
}
// The badlands up close, a dry steppe: gravel where the earth lies bare, tussocks of dry grass, low
// grey sage, and cracks in the small pans of clay.
vec3 badlands_detail(vec3 rgb, vec2 a, vec2 p) {
    float edge = frayed(a);
    float pan = smoothstep(0.73, 0.8, fbm(p, 0.42, 1109) + 0.12 * edge);
    float grass = smoothstep(0.36, 0.6, fbm(p, 0.5, 1105) + 0.1 * edge) * (1.0 - pan);
    float sage = smoothstep(0.54, 0.72, fbm(p, 0.32, 1107) + 0.1 * edge) * (1.0 - pan);
    rgb = tone(rgb, 0.7 * grass * seen(0.12) * nap(a, 0.08, 1131)
                    + 0.3 * (1.0 - grass) * seen(0.07) * (n2(a, 0.06, 1125) - 0.5));
    if (pan > 0.0 && seen(0.3) > 0.0) {
        ivec2 id;
        vec2 from;
        vec2 q = vec2(a.x, a.y * 1.5) / 0.8 + 0.4 * (n2(a, 0.5, 1121) - 0.5);
        float gap = facet(q, 1122, id, from);
        rgb = sand_tone(rgb, pan * seen(0.3) * (0.1 * (mhash(id.x, id.y, 1124) - 0.5)
            - 0.35 * (1.0 - smoothstep(0.02, max(0.1, 0.8 / scale), gap))));
    }
    if (seen(0.25) > 0.0) {
        float gravel = smoothstep(0.45, 0.65, fbm(p, 0.22, 1129)) * (1.0 - grass) * (1.0 - pan);
        vec3 st = stones(a, 0.5, 0.04 + 0.4 * gravel, 1127);
        vec3 pebble = mix(@PEBBLE_WARM@, @PEBBLE_COLD@,
                          mhash(int(floor(a.x / 0.5)), int(floor(a.y / 0.35)), 1128));
        rgb = sand_tone(rgb, -0.35 * st.z * seen(0.25));
        rgb = mix(rgb, sand_tone(pebble, st.x), st.y * seen(0.25));
    }
    if (seen(0.4) > 0.0) {
        vec3 s = tufts(a, 0.6, 0.04 + 0.5 * sage, 1135);
        rgb = tone(rgb, -0.35 * s.z * seen(0.4));
        rgb = mix(rgb, tone(@BADLANDS_SAGE@, s.x), s.y * seen(0.4));
    }
    if (seen(0.5) > 0.0) {
        vec3 u = tufts(a, 0.95, (0.08 + 0.36 * grass) * (1.0 - pan), 1133);
        vec3 blade = mix(@BADLANDS_GRASS@, @BADLANDS_TIPS@, 0.5);
        rgb = tone(rgb, -0.35 * u.z * seen(0.5));
        rgb = mix(rgb, tone(blade, u.x), u.y * seen(0.5));
    }
    return rgb;
}
// Which the ground at a point is by what FRAGMENT's second run wrote there: 0 grass, 1 bare rock,
// 2 snow.
int meadow_kind(vec4 written) {
    if (written.a * 0.8 - 0.2 >= 0.32) return 2;
    if (written.b * 0.8 - 0.4 >= 0.12) return 1;
    return 0;
}
// The grass of plane point `p` up close, at art point `a` of the screen, as lush as `l`, with
// flowers fading out and stones lying thicker towards bare rock as `bare` rises.
vec3 grass_detail(vec3 rgb, vec2 a, vec2 p, float l, float bare) {
    rgb = tone(rgb, 0.75 * seen(0.12) * nap(a, 0.075, 641));
    if (seen(0.45) > 0.0) {
        vec3 t = tufts(a, 0.62, 0.3 + 0.5 * l, 651);
        rgb = tone(rgb, -0.3 * t.z * seen(0.4));
        rgb = mix(rgb, tone(rgb * 1.02, t.x), t.y * seen(0.45));
    }
    if (seen(0.6) > 0.0) {
        vec3 u = tufts(a, 1.0, 0.55 * l + 0.1, 661);
        vec3 blade = mix(rgb * 1.02, @SEED_HEADS@, 0.35);
        rgb = tone(rgb, -0.35 * u.z * seen(0.6));
        rgb = mix(rgb, tone(blade, u.x), u.y * seen(0.6));
    }
    float drift = smoothstep(0.5, 0.7, fbm(p, 0.3, 675)) * (1.0 - smoothstep(-0.3, 0.05, bare));
    if (drift > 0.0) {
        vec4 f = blooms(a, p, 0.5 * drift);
        rgb = mix(rgb, f.rgb, f.a);
    }
    float loose = smoothstep(-0.3, 0.05, bare) * smoothstep(0.35, 0.6, n2(a, 3.0, 887));
    if (loose > 0.0 && seen(0.35) > 0.0) {
        vec3 st = stones(a, 0.75, 0.6 * loose, 881);
        rgb = tone(rgb, -0.5 * st.z * seen(0.35));
        rgb = mix(rgb, tone(stone_colour(p), st.x), st.y * seen(0.35));
    }
    return rgb;
}
"""


FRAGMENT = """out vec4 colour;
uniform ivec2 art_origin;
uniform mat2 to_plane;
uniform vec2 projection_origin;
uniform ivec2 cells_size;
uniform ivec2 light_size;
uniform ivec2 relief_origin;
uniform highp usampler2D cells;
uniform vec4 slope;
uniform float metres_per_unit;
uniform highp sampler2D light;
uniform highp sampler2D relief;
uniform highp sampler2D terraces;
uniform int params_out;
@NOISE@
@HEX@
@TERRACE@
const vec3 RAMPS[@RAMP_COUNT@] = vec3[@RAMP_COUNT@](@RAMPS@);
const float BAYER[16] = float[16](@BAYER@);
const vec3 SPECKS[@SPECK_COUNT@] = vec3[@SPECK_COUNT@](@SPECKS@);

int fdiv(int a, int b) {
    return a >= 0 ? a / b : -((-a + b - 1) / b);
}

int fmod(int a, int b) {
    return a - b * fdiv(a, b);
}

vec2 plane(ivec2 art) {
    return to_plane * (vec2(art) + 0.5 + projection_origin);
}

uvec4 cell_info(ivec2 cell) {
    return texelFetch(cells, clamp(cell, ivec2(0), cells_size - 1), 0);
}

@STREAM@

bool is_water(uint biome) {
    return biome <= @LAST_WATER@u;
}

bool in_set(uint biome, uint set) {
    return ((set >> biome) & 1u) != 0u;
}

float hash(int a, int b, int seed) {
    return tbl(a * 13 + seed * 71, b * 7 + seed * 131);
}

@SUN@
// The terrace a building stands on in the mountains over the ground's colour `col`: a gravel
// floor where it is level and walls of stone in courses where it is cut into the slope.
vec3 terraced_colour(vec3 col, vec4 raised, ivec2 art, vec2 p) {
    float above = raised.x;
    vec2 facing = sun(art);
    float s = facing.x, st = facing.y;
    vec2 terrace = terraced(p);
    if (terrace.x > 0.0) {
        float t = terrace.x;
        float wall = min(t * 4.0, 1.0) * smoothstep(0.04, 0.2, st);
        float floor_ = clamp((t - 0.6) / 0.4, 0.0, 1.0) * (1.0 - wall);
        vec3 gravel = @GRAVEL_DARK@ + (@GRAVEL_LIT@ - @GRAVEL_DARK@)
            * clamp(s * 1.3 - 0.2, 0.0, 1.0);
        gravel *= 0.9 + 0.2 * @F_05_7@;
        col = mix(col, gravel, floor_);
        float lift = above * @EXAGGERATION@ * @TILT@ * length(slope.xy) / metres_per_unit;
        float course = floor(lift / @COURSE@);
        bool joint = fract(lift / @COURSE@) < 0.22
            || fmod(art.x + (int(course) & 1) * 2, int(@STONE@)) == 0;
        vec3 stone = @WALL_DARK@ + (@WALL_LIT@ - @WALL_DARK@) * clamp(s * 1.4 - 0.2, 0.0, 1.0);
        stone *= 0.88 + 0.24 * hash(int(course), fdiv(art.x + (int(course) & 1) * 2,
                                                      int(@STONE@)), 77);
        col = mix(col, joint ? @MORTAR@ : stone, wall);
    }
    return col;
}

// Raised ground lit and coloured as railroads.ui.pixel.relief.Elevation.colour does: by the
// light on its slope, and with foothills, bare rock and snow where it is mountainous.
vec3 raised_colour(vec3 rgb, vec4 raised, ivec2 art, vec2 p, bool rocky) {
    float above = raised.x, m = raised.y, h = raised.z;
    vec2 facing = sun(art);
    float s = facing.x, st = facing.y;
    float lit = lit_by(s, m, h);
    rgb *= lit;
    float under = max(m, rocky ? clamp(m * 3.0, 0.0, 1.0) : 0.0);
    if (under <= 0.0) return rgb;
    vec3 col = rgb * (1.0 - under) + @FOOTHILL@ * (0.9 + 0.2 * @F_3_13@) * under * lit;
    if ((above - @TREELINE@) / 200.0 + st * 1.4 - 0.3 > 0.0) {
        float treeline = @TREELINE@ + @TREELINE_SPREAD@ * @F_7_8@;
        float cover = clamp((above - treeline) / 200.0 + st * 1.4 - 0.3, 0.0, 1.0) * m;
        vec3 rock = @ROCK_DARK@ + (@ROCK_LIT@ - @ROCK_DARK@) * clamp(s * 1.3 - 0.2, 0.0, 1.0);
        rock *= 0.9 + 0.2 * @F_05_7@;
        if (st > 0.55) rock *= 0.85;
        col = col * (1.0 - cover) + rock * cover;
    }
    float lying = clamp(1.8 - st * 2.0, 0.0, 1.0);
    if ((above - (@SNOWLINE@ - 140.0 * (1.0 - s))) / 140.0 > 0.0 && lying > 0.0) {
        float snowline = @SNOWLINE@ + @SNOWLINE_SPREAD@ * @F_6_9@ - 140.0 * (1.0 - s);
        float snow = clamp((above - snowline) / 140.0, 0.0, 1.0) * lying * m;
        if (st > 0.3 && crest(@RIBS@) > 0.55) snow *= 0.25;
        vec3 white = @SNOW_DARK@ + (@SNOW_LIT@ - @SNOW_DARK@) * clamp(s * 1.5 - 0.35, 0.0, 1.0);
        col = col * (1.0 - snow) + white * snow;
    }
    col = terraced_colour(col, raised, art, p);
    float dark = clamp((0.45 - s) * 2.0, 0.0, 1.0) * (m + 0.3 * h);
    return col * (1.0 - dark * (1.0 - @SHADOW_TINT@) * 0.6);
}

vec4 surroundings(vec2 p) {
    vec2 at = clamp(p * @STEPS@ - 0.5, vec2(0.0), vec2(light_size - 1));
    ivec2 corner = min(ivec2(at), light_size - 2);
    vec2 t = at - vec2(corner);
    vec4 a = texelFetch(light, corner, 0);
    vec4 b = texelFetch(light, corner + ivec2(1, 0), 0);
    vec4 c = texelFetch(light, corner + ivec2(0, 1), 0);
    vec4 d = texelFetch(light, corner + ivec2(1, 1), 0);
    return mix(a, b, t.x) * (1.0 - t.y) + mix(c, d, t.x) * t.y;
}

@NATURAL@
@MEADOW@
vec2 wound(vec2 q) {
    float wx = q.x + @WARP@ * 2.0 * (@W_7_211@ - 0.5) + @WARP_FINE@ * 2.0 * (@W_2_213@ - 0.5);
    float wy = q.y + @WARP@ * 2.0 * (@W_7_212@ - 0.5) + @WARP_FINE@ * 2.0 * (@W_2_214@ - 0.5);
    wx += @WARP_BROAD@ * 2.0 * (@W_18_215@ - 0.5);
    wy += @WARP_BROAD@ * 2.0 * (@W_18_216@ - 0.5);
    return vec2(wx, wy);
}

bool water_at(ivec2 art) {
    return is_water(cell_info(cell_at(plane(art))).r);
}

bool land_at(ivec2 art) {
    return !water_at(art);
}

float waves(vec2 q) {
    return @V_1_401@ + 0.5 * @V_045_402@;
}

vec3 water_colour(vec2 p, int ix, int iy, float share) {
    float depth = clamp((share - @DEPTH_FROM@) / @DEPTH_SPAN@, 0.0, 1.0);
    vec3 rgb = depth < 0.5
        ? @SHALLOW@ + (@OPEN_WATER@ - @SHALLOW@) * (depth * 2.0)
        : @OPEN_WATER@ + (@DEEP_WATER@ - @OPEN_WATER@) * (depth * 2.0 - 1.0);
    float e = @WAVE_STEP@;
    float here = waves(p);
    float gx = (waves(vec2(p.x + e, p.y)) - here) / e;
    float gy = (waves(vec2(p.x, p.y + e)) - here) / e;
    float facing = -(gx * @LIGHT_X@ + gy * @LIGHT_Y@) * @WAVE_LIGHT@;
    rgb *= clamp(1.0 + facing, @WAVE_LOW@, @WAVE_HIGH@);
    if (facing > @SPARKLE_FACING@ && hash(ix, iy, 403) > @SPARKLE_ABOVE@) {
        rgb = rgb * (1.0 - @SPARKLE_MIX@) + @SPARKLE@ * @SPARKLE_MIX@;
    }
    return rgb;
}

bool beside_land(ivec2 art) {
    return land_at(art + ivec2(1, 0)) || land_at(art - ivec2(1, 0))
        || land_at(art + ivec2(0, 1)) || land_at(art - ivec2(0, 1));
}

bool beside_water(ivec2 art) {
    return water_at(art + ivec2(1, 0)) || water_at(art - ivec2(1, 0))
        || water_at(art + ivec2(0, 1)) || water_at(art - ivec2(0, 1));
}

vec3 shore(vec3 rgb, ivec2 art, bool water) {
    if (water) {
        if (beside_land(art)) {
            return rgb * (1.0 - @SHORE_NEAR@) + @SHORE_WATER@ * @SHORE_NEAR@;
        }
        if (land_at(art + ivec2(2, 0)) || land_at(art - ivec2(2, 0))
                || land_at(art + ivec2(0, 2)) || land_at(art - ivec2(0, 2))) {
            rgb = rgb * (1.0 - @SHORE_FAR@) + @SHORE_WATER@ * @SHORE_FAR@;
        }
        if (land_at(art - ivec2(1, 1)) || land_at(art - ivec2(1, 2))
                || land_at(art - ivec2(2, 2))) {
            rgb *= @BANK_SHADE@;
        }
        return rgb;
    }
    if (beside_water(art)) {
        return rgb * (1.0 - @BEACH_NEAR@) + @SAND@ * @BEACH_NEAR@;
    }
    if (water_at(art + ivec2(2, 0)) || water_at(art - ivec2(2, 0))
            || water_at(art + ivec2(0, 2)) || water_at(art - ivec2(0, 2))
            || water_at(art + ivec2(1, 1)) || water_at(art - ivec2(1, 1))
            || water_at(art + ivec2(1, -1)) || water_at(art - ivec2(1, -1))) {
        return rgb * (1.0 - @BEACH_FAR@) + @SAND@ * @BEACH_FAR@;
    }
    return rgb;
}

void main() {
    // The texture's first row is the picture's top row, as imgui shows it.
    ivec2 art = ivec2(floor(gl_FragCoord.xy)) + art_origin;
    int ix = art.x, iy = art.y;
    vec2 p = plane(art);
    ivec2 cell = cell_at(p);
    if (cell.x < 0 || cell.y < 0 || cell.x >= cells_size.x || cell.y >= cells_size.y) {
        colour = vec4(0.0);
        return;
    }
    uvec4 info = cell_info(cell);
    uint biome = info.r;
    vec4 raised = texelFetch(relief, art - relief_origin, 0);
    // Water and streams a mountain's slope rises over show as the mountain's own ground.
    bool buried = raised.y > @BURIED@;
    if (buried && is_water(biome)) biome = @MOUNTAIN@u;
    bool water = is_water(biome);
    // Water lies level whatever hills stand round it.
    if (water) raised.z = 0.0;
    bool rocky = (info.b & 2u) != 0u;
    if (!water) {
        uvec4 warped = cell_info(cell_at(wound(p)));
        if (!is_water(warped.r)) {
            biome = warped.r;
            rocky = (warped.b & 2u) != 0u;
        }
    }
    vec4 around = surroundings(p);
    float lit = around.r;
    hilly = smoothstep(0.0, 0.5, raised.z) * (1.0 - smoothstep(0.0, 0.3, raised.y));
    int laid_kind = water ? 0 : in_set(biome, @MEADOWS@u) ? 3 : biome == @DESERT@u ? 1
        : biome == @JUNGLE@u ? 2 : biome == @SAVANNA@u ? 4 : in_set(biome, @TUNDRAS@u) ? 5
        : biome == @TAIGA@u ? 6 : biome == @BADLANDS@u ? 7 : 0;
    bool meadow = laid_kind == 3, laid = laid_kind > 0;
    land_kind = laid_kind;
    float grassy = float(laid_kind) / float(@KINDS@);
    float value = 1.45 + 1.6 * (@N_24_41@ - 0.5) + 0.8 * (@N_75_42@ - 0.5);
    value += 0.45 * (@N_22_43@ - 0.5) + 0.45 * BAYER[fmod(iy, 4) * 4 + fmod(ix, 4)];
    value += lit + @HILL_LIFT@ * float(info.b & 1u);
    int shade = int(clamp(roundEven(value), 0.0, 3.0));
    vec3 rgb = RAMPS[int(biome) * 4 + shade];
    if (water) {
        rgb = water_colour(p, ix, iy, around.g);
    } else if (laid) {
        rgb = laid_colour(laid_kind, p, around) * 255.0;
    }
    if (!water) {
        if (!laid) rgb *= natural(p, around);
        float gap = buried ? @STREAM_NONE@ : stream_gap(p, cell, info.b >> 2u);
        if (gap < @STREAM_BANK_WIDTH@) {
            rgb *= @STREAM_BANK@;
            grassy = 0.0;
        }
        if (gap < @STREAM_HALF_WIDTH@) {
            rgb = (water_colour(p, ix, iy, around.g) + @STREAM_WATER@) * 0.5;
        }
    }
    vec3 dry = rgb;
    if (!buried) rgb = shore(rgb, art, water);
    if (rgb != dry) grassy = 0.0;
    uint deposit = info.g;
    uint sign = 0u;
    if (!water && deposit > 0u && deposit != @GARRISON@u
            && hash(fdiv(ix, 12), fdiv(iy, 12), 71) > @SIGNS_ABOVE@) {
        int lx = fmod(ix, 12), ly = fmod(iy, 12);
        if (laid && grassy > 0.0 && deposit != @WOOL@u) {
            if (lx == 5 && ly == 7) sign = deposit;
        } else if (lx >= 3 && lx <= 8 && ly >= 5 && ly <= 9) {
            grassy = 0.0;
        }
    }
    if (sign == 0u && !water && deposit > 0u && deposit != @GARRISON@u && !(laid && grassy > 0.0)
            && hash(fdiv(ix, 12), fdiv(iy, 12), 71) > @SIGNS_ABOVE@) {
        int lx = fmod(ix, 12), ly = fmod(iy, 12);
        if (deposit == @WOOL@u) {
            if (lx >= 4 && lx <= 7 && ly >= 5 && ly <= 7) rgb = @SHEEP@;
            if (lx == 3 && ly == 5) rgb = @SHEEP_DARK@;
            if ((lx == 4 || lx == 7) && ly == 8) rgb = @SHEEP_DARK@;
            if (lx >= 4 && lx <= 7 && ly == 9) rgb *= 0.7;
        } else {
            if (lx >= 4 && lx <= 7 && ly >= 6 && ly <= 8 && !(lx == 7 && ly == 6)) {
                rgb = @ORE_ROCK@;
            }
            if (lx == 5 && ly == 7) rgb = SPECKS[deposit];
            if (lx >= 4 && lx <= 8 && ly == 9) rgb *= 0.72;
        }
    }
    if (raised.y > 0.0 || raised.z > 0.0) {
        rgb = laid && grassy > 0.0
            ? terraced_colour(meadow_raised(rgb / 255.0, raised, art, p, meadow) * 255.0, raised, art, p)
            : raised_colour(rgb, raised, art, p, rocky);
    }
    if (params_out == 1) {
        colour = vec4(sign > 0u ? grassy - @SIGN_MARK@ : grassy,
                      sign > 0u ? float(sign) / 255.0 : meadow_lush,
                      clamp((meadow_bare + 0.4) / 0.8, 0.0, 1.0),
                      clamp((meadow_snow + 0.2) / 0.8, 0.0, 1.0));
        return;
    }
    colour = vec4(clamp(rgb, 0.0, 255.0) / 255.0, 1.0);
}
"""


# The texture of the ground up close, as railroads.ui.pixel.ground_texture lays it: `textured`
# under fields, yards and woods, `detailed` on the bare ground, with its blades and flowers,
# pebbles and ripples, `pixels` screen pixels to an art pixel.
TEXTURE = """float hash(vec2 q) {
    return fract(sin(q.x * 127.1 + q.y * 311.7) * 43758.5453);
}
float layer(vec2 p, vec3 wave) {
    vec2 q = p * wave.xy + wave.z;
    vec2 period = 64.0 * wave.xy;
    vec2 i = floor(q);
    vec2 t = q - i;
    t = t * t * (3.0 - 2.0 * t);
    vec2 i0 = mod(i, period);
    vec2 i1 = mod(i + 1.0, period);
    float top = mix(hash(i0), hash(vec2(i1.x, i0.y)), t.x);
    float bottom = mix(hash(vec2(i0.x, i1.y)), hash(i1), t.x);
    return mix(top, bottom, t.y);
}
float visible(float size, float pixels) {
    return smoothstep(0.0, 1.0, clamp((size * pixels - 1.0) / 2.0, 0.0, 1.0));
}
float square_hash(ivec2 g, vec2 size, int seed) {
    ivec2 n = ivec2(round(@PERIOD@ / size));
    ivec2 w = g - n * ivec2(floor(vec2(g) / vec2(n)));
    uint h = (uint(w.x) * 73856093u) ^ (uint(w.y) * 19349663u) ^ (uint(seed) * 83492791u);
    h ^= h >> 16u;
    h *= 0x7FEB352Du;
    h ^= h >> 15u;
    h *= 0x846CA68Bu;
    h ^= h >> 16u;
    return float(h & 0xFFFFFFu) / 16777216.0;
}
float blades(vec2 p, float width, float height, int seed) {
    vec2 size = vec2(width, height);
    ivec2 c = ivec2(floor(p / size));
    float value = @BLADE_GAP@;
    float front = -1e30;
    for (int dj = 0; dj <= 2; dj++) {
        for (int di = -1; di <= 1; di++) {
            ivec2 g = c + ivec2(di, dj);
            float root_x = (float(g.x) + square_hash(g, size, seed)) * width;
            float root_y = (float(g.y) + square_hash(g, size, seed + 1)) * height;
            float tall = height * (1.0 + 0.5 * square_hash(g, size, seed + 2));
            float t = (root_y - p.y) / tall;
            float lean = (square_hash(g, size, seed + 3) - 0.5) * 1.6 * width;
            float half_width = width * 0.34 * (1.0 - 0.8 * t);
            float off = (p.x - root_x - lean * t * t) / max(half_width, 1e-6);
            if (t >= 0.0 && t <= 1.0 && abs(off) < 1.0 && root_y > front) {
                float tone = square_hash(g, size, seed + 4) - 0.5;
                value = 0.5 + 0.55 * t + 0.25 * tone - 0.12 * off;
                front = root_y;
            }
        }
    }
    return value;
}
const vec3 FLOWER_COLOURS[@FLOWER_COUNT@] = vec3[@FLOWER_COUNT@](@FLOWER_COLOURS@);
vec4 flower(vec2 p, float pixels) {
    vec2 size = vec2(@FLOWER_GAP@);
    ivec2 g = ivec2(floor(p / size));
    vec2 c = (vec2(g) + 0.25 + 0.5 * vec2(square_hash(g, size, 62), square_hash(g, size, 63)))
        * size;
    float clovered = smoothstep(@CLOVER_FROM@, @CLOVER_FROM@ + 0.1, layer(c, @CLOVER@));
    float drift = smoothstep(0.45, 0.8, layer(c, @FLOWER_DRIFTS@));
    if (square_hash(g, size, 61) >= @FLOWER_SHARE@ * drift + @CLOVER_BLOOM@ * clovered) {
        return vec4(0.0);
    }
    float radius = @FLOWER_SIZE@ / 2.0 * (0.7 + 0.3 * square_hash(g, size, 64)) * pixels;
    float reach = max(radius, @FLOWER_SPECK@ / 2.0);
    float d = length(vec2(p.x - c.x, (p.y - c.y) * 1.4)) * pixels;
    float faint = (radius / reach) * (radius / reach)
        * smoothstep(@FLOWER_SPECK@ / 6.0, @FLOWER_SPECK@ / 3.0, radius);
    float cover = clamp(reach + 0.5 - d, 0.0, 1.0) * faint;
    vec2 beds = vec2(@FLOWER_BEDS@);
    float kind = square_hash(g, size, 66) < 0.75
        ? square_hash(ivec2(floor(c / beds)), beds, 67) : square_hash(g, size, 65);
    int pick = min(int(kind * float(@FLOWER_COUNT@)), @FLOWER_COUNT@ - 1);
    if (clovered > 0.5) pick = square_hash(g, size, 65) < 0.6 ? 0 : 2;
    return vec4(FLOWER_COLOURS[pick] * (0.9 + 0.2 * square_hash(g, size, 68)), cover);
}
float clover(vec2 p, float pixels) {
    float cover = smoothstep(@CLOVER_FROM@, @CLOVER_FROM@ + 0.1, layer(p, @CLOVER@));
    return @CLOVER_MEAN@ + visible(1.0 / @CLOVER@.x, pixels) * (cover - @CLOVER_MEAN@);
}
float pebbles(vec2 p) {
    vec2 size = vec2(@PEBBLE_GAP@);
    ivec2 g = ivec2(floor(p / size));
    if (square_hash(g, size, 71) >= @PEBBLE_SHARE@) return 0.0;
    vec2 c = (vec2(g) + 0.3 + 0.4 * vec2(square_hash(g, size, 72), square_hash(g, size, 73)))
        * size;
    float radius = 0.06 + 0.08 * square_hash(g, size, 74);
    float tone = square_hash(g, size, 75) > 0.5 ? 0.7 : -0.5;
    vec2 d = (p - c) / radius;
    if (dot(d, d) < 1.0) return tone - 0.35 * clamp(d.x + d.y, -1.5, 1.5);
    vec2 s = d - 0.45;
    return dot(s, s) < 1.0 ? -0.6 : 0.0;
}
float ripples(vec2 p) {
    vec2 size = @RIPPLE_BOX@;
    ivec2 c = ivec2(floor(p / size));
    float value = 0.0;
    for (int dj = -1; dj <= 0; dj++) {
        for (int di = -1; di <= 1; di++) {
            ivec2 g = c + ivec2(di, dj);
            if (square_hash(g, size, 84) >= @RIPPLE_SHARE@) continue;
            float cx = (float(g.x) + square_hash(g, size, 81)) * size.x;
            float cy = (float(g.y) + 0.2 + 0.6 * square_hash(g, size, 82)) * size.y;
            float along = (p.x - cx) / (0.5 + 1.2 * square_hash(g, size, 83));
            float taper = max(1.0 - along * along, 0.0);
            float dy = p.y - cy;
            float crest = @RIPPLE_CREST@;
            value += taper * (abs(dy) < crest ? 1.0 : (dy >= crest && dy < 3.0 * crest ? -0.6 : 0.0));
        }
    }
    return value;
}
vec3 laid(vec3 rgb, vec2 p, float pixels, bool bare, bool crops) {
    float green = rgb.g - max(rgb.r, rgb.b);
    float wet = rgb.b - max(rgb.r, rgb.g);
    vec3 tufts = vec3(1.5, 1.5, 0.0);
    float grain = layer(p, vec3(4.0, 4.0, 0.0));
    float shade_by = (0.76 + 0.1 * grain + 0.14 * layer(p, tufts) + 0.1 * layer(p, vec3(0.625, 0.625, 0.0)))
        * (1.0 + 0.12 * smoothstep(0.75, 0.9, layer(p, vec3(3.5, 3.5, 41.0))));
    shade_by *= 1.0 + 0.12 * visible(1.0 / @CRUMBS@.x, pixels) * (layer(p, @CRUMBS@) - 0.5);
    float bump = layer(p + vec2(0.3, 0.0), tufts) - layer(p - vec2(0.3, 0.0), tufts);
    float factor;
    if (green > 0.0) {
        vec2 lean = vec2(@TUSSOCK_LEAN@);
        float hump = layer(p + lean, @TUSSOCKS@) - layer(p - lean, @TUSSOCKS@);
        hump *= visible(1.0 / @TUSSOCKS@.x, pixels);
        float lit = clamp(1.0 - (bump * @GRASS_RELIEF@ + hump) * 0.5, 0.78, 1.22);
        float streaks = @STROKE_MEAN@ + visible(1.0 / @STROKES@.x, pixels)
            * (smoothstep(0.62, 0.8, layer(p, @STROKES@)) - @STROKE_MEAN@);
        factor = shade_by * (1.0 - 0.2 * streaks) * lit;
    } else {
        factor = shade_by * clamp(1.0 - bump * 0.5, 0.78, 1.22);
        if (bare) {
            factor *= 1.0 + 0.22 * visible(0.2, pixels) * (pebbles(p) - (@PEBBLE_MEAN@));
        }
        factor = 1.0 + (factor - 1.0) * 0.7;
    }
    bool lush = bare && green > @FLOWER_GREEN@;
    float clovered = lush ? clover(p, pixels) : 0.0;
    bool grows = green > 0.0 || (crops && min(rgb.r, rgb.g) - rgb.b > @RIPE@);
    if ((bare || crops) && grows) {
        float more = 1.0;
        if (crops) {
@CROP_BLADE_LAYERS@
        } else {
@GRASS_BLADE_LAYERS@
        }
        factor *= 1.0 + (more - 1.0) * (1.0 - @CLOVER_HUSH@ * clovered);
    }
    if (wet > 0.02) {
        factor = 1.0 + (factor - 1.0) * 0.25;
        if (bare) {
            float water = 1.0 + 0.1 * visible(1.0 / @SWELLS@.y, pixels) * (layer(p, @SWELLS@) - 0.5);
            float shown = visible(2.0 * @RIPPLE_CREST@, pixels);
            if (shown > 0.0) water += 0.3 * shown * (ripples(p) - (@RIPPLE_MEAN@));
            factor *= water;
        }
    }
    rgb *= factor;
    if (lush) {
        rgb *= mix(vec3(1.0), @CLOVER_TINT@, clovered - @CLOVER_MEAN@);
        vec4 bloom = flower(p, pixels);
        rgb = mix(rgb, bloom.rgb, bloom.a);
    }
    return clamp(rgb, 0.0, 1.0);
}
vec3 textured(vec3 rgb, vec2 p, float pixels, bool crops) {
    return laid(rgb, p, pixels, false, crops);
}
vec3 detailed(vec3 rgb, vec2 p, float pixels) {
    return laid(rgb, p, pixels, true, false);
}
"""


BLOW_UP = """out vec4 colour;
uniform vec2 origin;
uniform float scale;
uniform ivec2 art_origin;
uniform int blend;
uniform int premultiply;
uniform highp sampler2D art;
uniform highp sampler2D params;
uniform highp sampler2D relief;
uniform highp sampler2D view_shown;
uniform highp sampler2D lit;
uniform ivec2 relief_origin;
uniform float metres_per_pixel;
uniform vec4 slope;
uniform float metres_per_unit;
uniform int with_params;
uniform mat2 to_plane;
uniform vec2 projection_origin;
const vec3 VEINS[@SPECK_COUNT@] = vec3[@SPECK_COUNT@](@VEINS@);
@NOISE@
@TEXTURE@
@MEADOW_DETAIL@
vec4 relief_at(vec2 at) {
    vec2 c = at - vec2(relief_origin) - 0.5;
    ivec2 i = ivec2(floor(c));
    vec2 t = c - vec2(i);
    ivec2 last = textureSize(relief, 0) - 1;
    vec4 a = texelFetch(relief, clamp(i, ivec2(0), last), 0);
    vec4 b = texelFetch(relief, clamp(i + ivec2(1, 0), ivec2(0), last), 0);
    vec4 c0 = texelFetch(relief, clamp(i + ivec2(0, 1), ivec2(0), last), 0);
    vec4 d = texelFetch(relief, clamp(i + ivec2(1, 1), ivec2(0), last), 0);
    return mix(mix(a, b, t.x), mix(c0, d, t.x), t.y);
}
float lift_at(vec2 at) {
    float rise = relief_at(at).x;
    return clamp(rise / metres_per_pixel * @EXAGGERATION@ * @TILT@, 0.0, @MOST_LIFT@);
}
const vec3 LIGHT = vec3(@LIGHT_X@, @LIGHT_Y@, @LIGHT_Z@);
// Which way the ground at art point `at` faces, from its heights `e` art pixels either side.
vec3 normal_at(vec2 at, float e) {
    vec4 l = relief_at(at - vec2(e, 0.0)), r = relief_at(at + vec2(e, 0.0));
    vec4 u = relief_at(at - vec2(0.0, e)), d = relief_at(at + vec2(0.0, e));
    float per_col = ((r.x + r.w) - (l.x + l.w)) / (2.0 * e);
    float per_row = ((d.x + d.w) - (u.x + u.w)) / (2.0 * e);
    float gx = (per_col * slope.x + per_row * slope.y) / metres_per_unit;
    float gy = (per_col * slope.z + per_row * slope.w) / metres_per_unit;
    return vec3(-gx, -gy, 1.0) / sqrt(1.0 + gx * gx + gy * gy);
}
vec3 rock_colour(vec2 p) {
    vec3 c = mix(@MEADOW_ROCK@, @MEADOW_ROCK_WARM@, smoothstep(0.42, 0.6, fbm(p, 0.5, 841)));
    return mix(c, @MEADOW_ROCK_COLD@, 0.8 * smoothstep(0.5, 0.66, fbm(p, 0.35, 845)));
}
// How bare the mountain ground at art point `g` of plane point `p` is and how much snow lies on
// it, with the light on it and on the slope round it, as MEADOW works them out for art pixels.
vec4 mountain_at(vec2 g, vec2 a, vec2 p, vec4 up, out vec3 n, out vec3 wide) {
    n = normal_at(g, 0.6);
    wide = normal_at(g, 2.2);
    float above = up.x, m = up.y;
    float steep = 1.0 - n.z, s = dot(n, LIGHT);
    float edge = (n2(a, 1.7, 861) - 0.5) * 0.5 + (n2(a, 0.55, 862) - 0.5) * 0.35 * seen(0.5)
        + (n2(a, 0.16, 863) - 0.5) * 0.2 * seen(0.16);
    float treeline = @TREELINE@ + @TREELINE_SPREAD@ * n2(p, 0.7, 8);
    float bare = ((above - treeline) / 260.0 + (0.6 * steep + 0.4 * (1.0 - wide.z)) * 1.5 - 0.5)
        * m + 0.5 * edge - 0.6 * (1.0 - smoothstep(0.0, 0.35, m));
    float cut = clamp(-2.0 * up.z, 0.0, 1.0);
    bare = mix(bare, max(bare, 0.5 + 0.5 * edge), cut);
    float snowline = @SNOWLINE@ + @SNOWLINE_SPREAD@ * n2(p, 0.6, 9) - 140.0 * (1.0 - s);
    float lying = 1.75 - (0.5 * steep + 0.5 * (1.0 - wide.z)) * 2.4;
    float snow = min((above - snowline) / 200.0, lying) + 0.8 * edge - cut;
    return vec4(bare, snow, s, dot(wide, LIGHT));
}
vec3 rock_face(vec2 a, vec2 p, float s, float bare) {
    vec2 b = blocks(a, 821);
    float k = b.x + 1.8 * (s - 0.46) + 0.3 * seen(0.13) * (n2(a, 0.13, 871) - 0.5);
    k = k < 0.0 ? k / (1.0 - 0.55 * k) : k / (1.0 + 0.35 * k);
    return tone(rock_colour(p), clamp(1.15 * k, -1.0, 1.0)) * (1.0 - b.y)
        * mix(0.75, 1.0, smoothstep(0.1, 0.35, bare));
}
vec3 snowed(vec2 a, float s, float wide) {
    float t = 0.6 * s + 0.4 * wide;
    t += 0.16 * (n2(a + vec2(-0.5), 2.2, 851) - n2(a + vec2(0.5), 2.2, 851))
        + 0.1 * seen(0.5) * (n2(a + vec2(-0.14), 0.6, 852) - n2(a + vec2(0.14), 0.6, 852));
    float k = clamp((t + 0.12) / 0.95, 0.0, 1.0);
    return k < 0.55 ? mix(@MEADOW_SNOW_SHADE@, @MEADOW_SNOW@, k / 0.55)
        : mix(@MEADOW_SNOW@, @MEADOW_SNOW_LIT@, (k - 0.55) / 0.45);
}
// How many art pixels further down the map the ground showing at art point `p` lies: the
// furthest down that is lifted into it, looked for round what SHOWN found for its art pixel and
// the ones above and below it, the furthest first, and found to a sixteenth of a pixel.
float shown_rise(vec2 p) {
    ivec2 size = textureSize(view_shown, 0);
    ivec2 here = clamp(ivec2(floor(p)) - art_origin, ivec2(0), size - 1);
    vec2 sa = texelFetch(view_shown, max(here - ivec2(0, 1), ivec2(0)), 0).xy;
    vec2 sh = texelFetch(view_shown, here, 0).xy;
    vec2 sb = texelFetch(view_shown, min(here + ivec2(0, 1), size - 1), 0).xy;
    vec3 seeds = vec3(sa.x + sa.y, sh.x + sh.y, sb.x + sb.y);
    if (max(seeds.x, max(seeds.y, seeds.z)) <= 0.0 && lift_at(p) <= 0.0
            && lift_at(p + vec2(0.0, 1.0)) <= 0.0) {
        return 0.0;
    }
    float first = max(seeds.x, max(seeds.y, seeds.z)), last = min(seeds.x, min(seeds.y, seeds.z));
    float middle = seeds.x + seeds.y + seeds.z - first - last;
    float tried = 1e9;
    for (int n = 0; n < 3; n++) {
        float seed = n == 0 ? first : n == 1 ? middle : last;
        for (float d = min(seed + 2.5, tried - 0.5); d >= max(seed - 3.0, 0.0); d -= 0.5) {
            if (lift_at(p + vec2(0.0, d)) >= d) {
                float a = d, b = d + 0.5;
                for (int k = 0; k < 4; k++) {
                    float m = 0.5 * (a + b);
                    if (lift_at(p + vec2(0.0, m)) >= m) a = m; else b = m;
                }
                return a;
            }
        }
        tried = max(seed - 3.0, 0.0);
    }
    return last;
}
vec4 raised_ground(vec2 p) {
    float rise = shown_rise(p);
    vec2 g = vec2(p.x, p.y + rise);
    vec2 q = g - 0.5;
    vec2 f = fract(q);
    ivec2 last = textureSize(lit, 0) - 1;
    ivec2 at = ivec2(floor(q)) - art_origin;
    ivec2 i00 = clamp(at, ivec2(0), last), i10 = clamp(at + ivec2(1, 0), ivec2(0), last);
    ivec2 i01 = clamp(at + ivec2(0, 1), ivec2(0), last);
    ivec2 i11 = clamp(at + ivec2(1, 1), ivec2(0), last);
    vec4 a = texelFetch(lit, i00, 0), b = texelFetch(lit, i10, 0);
    vec4 c = texelFetch(lit, i01, 0), d = texelFetch(lit, i11, 0);
    vec4 pa = texelFetch(params, i00, 0), pb = texelFetch(params, i10, 0);
    vec4 pc = texelFetch(params, i01, 0), pd = texelFetch(params, i11, 0);
    vec4 colour = mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
    vec4 written = mix(mix(pa, pb, f.x), mix(pc, pd, f.x), f.y);
    vec4 near = vec4((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y);
    ivec4 kinds = clamp(ivec4(round(vec4(pa.r, pb.r, pc.r, pd.r) * float(@KINDS@))), 0, @KINDS@ - 1);
    float most[@KINDS@];
    for (int k = 0; k < @KINDS@; k++) most[k] = 0.0;
    for (int k = 0; k < 4; k++) most[kinds[k]] += near[k];
    int kind = 0;
    for (int k = 1; k < @KINDS@; k++) if (most[k] > most[kind]) kind = k;
    if (kind == 0) {
        colour.rgb = deposit_sign(detailed(colour.rgb, p, scale), g);
        return colour;
    }
    vec4 same = vec4(equal(kinds, ivec4(kind)));
    vec4 own = near * same;
    float owned = own.x + own.y + own.z + own.w;
    if (owned > 0.0001) colour = (a * own.x + b * own.y + c * own.z + d * own.w) / owned;
    vec2 plane_at = to_plane * (g + projection_origin);
    vec4 up = relief_at(g);
    float bare = -1.0, rocks = 0.0, white = 0.0;
    vec4 hill = vec4(0.0);
    vec3 n, wide;
    if (up.y > 0.0) {
        vec4 w = own * vec4(meadow_kind(pa) == 0, meadow_kind(pb) == 0, meadow_kind(pc) == 0,
                            meadow_kind(pd) == 0);
        float total = w.x + w.y + w.z + w.w;
        hill = mountain_at(g, p, plane_at, up, n, wide);
        bare = hill.x;
        rocks = smoothstep(0.1, 0.14, bare);
        white = smoothstep(0.3, 0.34, hill.y);
        if (total > 0.0001) {
            colour = (a * w.x + b * w.y + c * w.z + d * w.w) / total;
        } else {
            colour.rgb = rock_face(p, plane_at, hill.z, bare);
        }
    }
    if (rocks < 1.0 && white < 1.0) {
        colour.rgb = kind == 3 ? grass_detail(colour.rgb, p, plane_at, written.g, bare)
            : kind == 2 ? jungle_detail(colour.rgb, p, plane_at)
            : kind == 1 ? sand_detail(colour.rgb, p, plane_at)
            : kind == 4 ? savanna_detail(colour.rgb, p, plane_at)
            : kind == 5 ? tundra_detail(colour.rgb, p, plane_at)
            : kind == 6 ? taiga_detail(colour.rgb, p, plane_at)
            : badlands_detail(colour.rgb, p, plane_at);
    }
    if (rocks > 0.0) colour.rgb = mix(colour.rgb, rock_face(p, plane_at, hill.z, bare), rocks);
    if (white > 0.0) colour.rgb = mix(colour.rgb, snowed(p, hill.z, hill.w), white);
    colour.rgb = deposit_sign(colour.rgb, g);
    return colour;
}
void main() {
    vec2 p = (gl_FragCoord.xy - origin) / scale;
    if (blend == 0) {
        colour = texelFetch(art, ivec2(floor(p)) - art_origin, 0);
        if (premultiply == 1) colour.rgb *= colour.a;
        return;
    }
    if (with_params == 1) {
        colour = raised_ground(p);
        return;
    }
    vec2 q = p - 0.5;
    vec2 f = fract(q);
    ivec2 last = textureSize(art, 0) - 1;
    ivec2 at = ivec2(floor(q)) - art_origin;
    vec4 a = texelFetch(art, clamp(at, ivec2(0), last), 0);
    vec4 b = texelFetch(art, clamp(at + ivec2(1, 0), ivec2(0), last), 0);
    vec4 c = texelFetch(art, clamp(at + ivec2(0, 1), ivec2(0), last), 0);
    vec4 d = texelFetch(art, clamp(at + ivec2(1, 1), ivec2(0), last), 0);
    colour = mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
    colour.rgb = detailed(colour.rgb, p, scale);
}
"""


# A raster over the map's plane, `steps` points to a cell unit, read at plane point `p` blended
# from its four nearest points, as railroads.ui.pixel.relief.sample reads it.
RASTER = """vec4 blended(highp sampler2D raster, vec2 p, float steps) {
    ivec2 size = textureSize(raster, 0);
    vec2 at = clamp(p * steps - 0.5, vec2(0.0), vec2(size - 1));
    ivec2 corner = min(ivec2(at), size - 2);
    vec2 t = at - vec2(corner);
    vec4 a = texelFetch(raster, corner, 0) * (1.0 - t.x)
        + texelFetch(raster, corner + ivec2(1, 0), 0) * t.x;
    vec4 b = texelFetch(raster, corner + ivec2(0, 1), 0) * (1.0 - t.x)
        + texelFetch(raster, corner + ivec2(1, 1), 0) * t.x;
    return a * (1.0 - t.y) + b * t.y;
}

float table_hash(int a, int b, int seed) {
    return tbl(a * 13 + seed * 71, b * 7 + seed * 131);
}
"""


# Which art pixels woods cover, as Ground._wooded works it out: land where the
# woods' share of the cells round it, frayed by noise, is over half, but for the clearings round
# logging camps and the mountains past the treeline; then whether the art pixel lies on the map.
WOODS = """out vec4 colour;
uniform ivec2 art_origin;
uniform mat2 to_plane;
uniform vec2 projection_origin;
uniform ivec2 cells_size;
uniform highp usampler2D cells;
uniform highp sampler2D woods;
uniform highp sampler2D relief;
uniform highp sampler2D mills;
uniform int mill_count;
@NOISE@
@HEX@
@RASTER@
const vec2 AROUND[@AROUND_COUNT@] = vec2[@AROUND_COUNT@](@AROUND@);

ivec2 held(ivec2 cell) {
    return clamp(cell, ivec2(0), cells_size - 1);
}

void main() {
    ivec2 art = ivec2(floor(gl_FragCoord.xy)) + art_origin;
    vec2 p = to_plane * (vec2(art) + 0.5 + projection_origin);
    ivec2 cell = cell_at(p);
    bool inside = all(greaterThanEqual(cell, ivec2(0))) && all(lessThan(cell, cells_size));
    float share = 0.0;
    for (int i = 0; i < @AROUND_COUNT@; i++) {
        share += texelFetch(woods, held(cell_at(p + AROUND[i])), 0).r;
    }
    share /= @AROUND_FLOAT@;
    bool land = texelFetch(woods, held(cell), 0).g > 0.5;
    bool wooded = land && share >= 1.0;
    if (land && share > 0.0 && share < 1.0) {
        wooded = share + @EDGE_WANDERS@ > 0.5;
    }
    for (int i = 0; i < mill_count && wooded; i++) {
        vec4 mill = texelFetch(mills, ivec2(i, 0), 0);
        vec2 off = (vec2(art) + 0.5 - mill.xy) / vec2(mill.z, mill.z * @CLEARING_DEPTH@);
        float bays = (@N_BAYS@ - 0.5) * @CLEARING_WOBBLE@;
        float fray = table_hash(art.x, art.y, int(mill.w)) * @CLEARING_FRAY@;
        if (length(off) + bays + fray < 1.0) wooded = false;
    }
    vec4 raised = texelFetch(relief, art - art_origin, 0);
    if (wooded && raised.y > 0.0) {
        float up = raised.x * clamp(raised.y * 3.0, 0.0, 1.0);
        wooded = up < max(@TREELINE_AT@ + @TREELINE_WANDERS@, 1.0);
    }
    colour = vec4(wooded ? 1.0 : 0.0, 0.0, inside ? 1.0 : 0.0, 0.0);
}
"""


# Round the woods: whether they cover each art pixel, and how much of the three by three round it.
EDGES = """out vec4 colour;
uniform highp sampler2D wooded;

float woods(ivec2 at) {
    ivec2 size = textureSize(wooded, 0);
    if (any(lessThan(at, ivec2(0))) || any(greaterThanEqual(at, size))) return 0.0;
    return texelFetch(wooded, at, 0).r;
}

void main() {
    ivec2 at = ivec2(floor(gl_FragCoord.xy));
    float around = 0.0;
    for (int dy = -1; dy <= 1; dy++) {
        for (int dx = -1; dx <= 1; dx++) around += woods(at + ivec2(dx, dy));
    }
    colour = vec4(woods(at), around / 9.0, 0.0, 0.0);
}
"""


# The ground of groves (Ground._plant), which the chunk's texture lays finely (DRESS): their tables,
# and the ground of the grove at plane point `p`.
GROVES = """const vec3 GROVE_GROUND[@GROVE_COUNT@] = vec3[@GROVE_COUNT@](@GROVE_GROUND@);
const vec4 GROVE_SOIL[@GROVE_COUNT@] = vec4[@GROVE_COUNT@](@GROVE_SOIL@);
const float GROVE_PITCH[@GROVE_COUNT@] = float[@GROVE_COUNT@](@GROVE_PITCH@);
const float GROVE_REACH[@GROVE_COUNT@] = float[@GROVE_COUNT@](@GROVE_REACH@);
const vec2 ROW_WAYS[2] = vec2[2](@ROW_WAYS@);
const vec2 FARM_WAYS[@EDGES@] = vec2[@EDGES@](@FARM_WAYS@);


// The ground of a grove (Ground._plant), with how fully it covers the ground.
vec4 plant(vec2 p, ivec2 pixel, vec4 at, int grove, float fade) {
    vec2 off = p - at.zw;
    float fray = (@N_FRAY@ - 0.5) * @GROVE_FRAY@;
    float out_ = max(abs(off.x), max(abs(dot(off, @HEX_SIDE@)), abs(dot(off, @HEX_OTHER_SIDE@))));
    vec2 way = FARM_WAYS[(int(at.x) * 7 + int(at.y) * 13) % @EDGES@];
    float short_ = min(GROVE_REACH[grove] - out_, @HEADLAND_FROM@ - dot(off, way));
    float inside = clamp((short_ + fray) / @GROVE_SOFT@, 0.0, 1.0);
    vec3 colour = GROVE_GROUND[grove];
    float cover = inside * @GROVE_FLOOR@;
    if (GROVE_SOIL[grove].a > 0.0) {
        float v = dot(off, vec2(-ROW_WAYS[0].y, ROW_WAYS[0].x)) / GROVE_PITCH[grove];
        float from = abs(v - roundEven(v)) + fray / @GROVE_FRAY@ * 0.3;
        float strip = 1.0 - smoothstep(@STRIP_FROM@, @STRIP_TO@, from);
        colour = mix(colour, GROVE_SOIL[grove].rgb, strip);
        cover = mix(cover, inside * @GROVE_SOILED@, strip);
    }
    float grain = 1.0 + 0.12 * (table_hash(pixel.x, pixel.y, 23) - 0.5);
    return vec4(colour * grain, cover * fade);
}

"""


# Groves and the ground round buildings, as Ground.grove_floors and Ground.yards paint them, `k`
# pixels to an art pixel: the plots near the chunk in `plots`, a column each holding its cell (row,
# column), the cell's middle on the plane, which way it faces, how wide it spreads and its kind (its
# place in GROVES); the buildings in `yards`, where each stands in the picture, how far its yard
# reaches and which kind of yard it is.


# The dirt tracks, the setts, the streets with their kerbs and pavements and the asphalt of towns
# as railroads.ui.pixel.road_paint works them out: how far a plane point lies from a road in
# `roads` (a row of where each starts and ends, and a row of its surface and whether roads meet it
# at either end), and the colour and cover of the road there, `pixels` pixels to an art pixel; in
# metres on the plane, `m`.
ROADS = """vec4 road_from(vec2 p, int i) {
    vec4 road = texelFetch(roads, ivec2(i, 0), 0);
    vec2 a = road.xy, d = road.zw - road.xy;
    float length_ = length(d);
    vec2 off = p - a;
    float forth = dot(off, d) / dot(d, d);
    float apart = length(off - clamp(forth, 0.0, 1.0) * d);
    return vec4(apart, (off.x * d.y - off.y * d.x) / length_, forth * length_, length_);
}

float ink(float offset, float half_, float foot) {
    float wide = max(half_, @LINE_LEAST@ * foot);
    return clamp((wide - abs(offset)) / foot + 0.5, 0.0, 1.0);
}

float road_hash(vec2 m, float size, int seed) {
    return table_hash(int(floor(m.x / size)), int(floor(m.y / size)), seed);
}

vec4 track_at(vec2 p, vec2 m, float distance, float across) {
    float wide = abs(across * @ROAD_METRES@);
    float tone = 1.0 + (@N_TRACK_TONE@ - 0.5) * 0.3 + (road_hash(m, 0.3, 141) - 0.5) * 0.12;
    vec3 colour = @TRACK_EARTH@ * tone;
    colour = mix(colour, @TRACK_DRY@, clamp((@N_TRACK_DRY@ - 0.5) * 2.2, 0.0, 0.7));
    float from_rut = abs(wide - @RUT_FROM_MIDDLE@);
    float rut = from_rut / @RUT_WIDE@;
    colour = mix(colour, @TRACK_RUT@, 0.75 * exp(-rut * rut));
    float wet = @N_TRACK_WET@ * (@N_TRACK_POOLS@ > 0.55 ? 1.0 : 0.0);
    bool puddle = wet > 0.74 && from_rut < 0.5 + (wet - 0.74) * 5.0;
    if (wet > 0.69 && !puddle && from_rut < 0.75) colour *= 0.72;
    if (puddle) colour = @TRACK_PUDDLE@;
    float waver = (@N_WAVER@ - 0.5) * @ROAD_WAVER@ * 1.6;
    float fray = (@N_TRACK_FRAY@ - 0.5) * @TRACK_FRAY@
        + (road_hash(m, 0.5, 146) - 0.5) * @TRACK_FRAY@ / 2.0;
    float cover = clamp((@TRACK_HALF@ + waver + fray - distance) / (@ROAD_SOFT@ * 1.5), 0.0, 1.0);
    float middle = 1.0 - smoothstep(@GRASS_MIDDLE_0@, @GRASS_MIDDLE_1@, wide);
    cover *= 1.0 - 0.85 * middle * clamp(@N_TRACK_GRASS@ * 1.4 - 0.1, 0.0, 1.0);
    if (@N_TRACK_TUFTS@ > 0.6 && distance > @TRACK_HALF@ - 0.008) cover *= 0.25;
    return vec4(colour, cover);
}

vec3 kerbed(vec3 colour, float out_, float u, float v, vec2 feet) {
    float kerb = @KERB@;
    colour = mix(colour, @KERB_STONE@, ink(out_ - (kerb + @KERB_WIDE@ / 2.0), @KERB_WIDE@ / 2.0, feet.x));
    colour = mix(colour, @GUTTER@, ink(out_ - (kerb + @KERB_WIDE@ * 0.2), @KERB_WIDE@ * 0.2, feet.x));
    float paved = clamp((out_ - (kerb + @KERB_WIDE@)) / feet.x + 0.5, 0.0, 1.0);
    vec2 flag = vec2(u / @FLAG_0@, v / @FLAG_1@);
    vec3 flags = @PAVING@ * (0.9 + 0.16 * table_hash(int(floor(flag.x)), int(floor(flag.y)), 153));
    float joint = max(
        ink((flag.x - floor(flag.x + 0.5)) * @FLAG_0@, 0.04, feet.y),
        ink((flag.y - floor(flag.y + 0.5)) * @FLAG_1@, 0.04, feet.x)
    );
    flags = mix(flags, @PAVING_JOINT@, joint * 0.8);
    return mix(colour, flags, paved);
}

float paved_cover(vec2 p, float distance) {
    float waver = (@N_WAVER@ - 0.5) * @ROAD_WAVER@ * 0.3;
    return clamp((@PAVED_OUTER@ + waver - distance) / (@ROAD_SOFT@ * 0.6), 0.0, 1.0);
}

vec4 asphalt_at(vec2 p, vec2 m, vec4 near, vec2 feet, bool dashed) {
    float u = near.z * @ROAD_METRES@, v = near.y * @ROAD_METRES@;
    float out_ = near.x * @ROAD_METRES@;
    float tone = 1.0 + (road_hash(m, 0.25, 150) - 0.5) * 0.14 + (@N_ASPHALT@ - 0.5) * 0.16;
    if (table_hash(int(floor(u / @PATCH_0@)), int(floor(v / @PATCH_1@)), 152) > 0.86) tone *= 0.86;
    vec3 colour = @ASPHALT@ * tone;
    float lines = ink(out_ - (@KERB@ - @EDGE_LINE@), @LINE_HALF@, feet.x);
    if (dashed) lines = max(lines, ink(abs(v), @LINE_HALF@, feet.x));
    colour = kerbed(mix(colour, @ROAD_PAINT@, lines), out_, u, v, feet);
    return vec4(colour, paved_cover(p, near.x));
}

// The colour of setts of `base` stone `u` metres along and `v` across a road running `way`,
// `pixels` pixels to an art pixel.
vec3 laid_setts(vec3 base, float u, float v, vec2 way, vec2 feet, float pixels) {
    vec2 size = @SETT@;
    float course = floor(u / size.x);
    float place = v / size.y + 0.5 * mod(course, 2.0)
        + 0.3 * (table_hash(int(course), 0, 160) - 0.5);
    float stone = floor(place);
    vec2 d = vec2(u / size.x - course, place - stone) - 0.5;
    vec2 light = @SETT_LIGHT@;
    float facing = abs(d.y) >= abs(d.x) ? sign(d.y) * (way.y * light.x - way.x * light.y)
                                        : sign(d.x) * dot(way, light);
    float edge = max(abs(d.x), abs(d.y)) * 2.0;
    float tone = @SETT_TONE_0@ + @SETT_TONE_1@ * table_hash(int(stone), int(course), 161);
    tone *= 1.0 + clamp((edge - 0.45) / 0.35, 0.0, 1.0) * facing * 0.3 + (1.0 - edge) * 0.05;
    float warm = (table_hash(int(stone), int(course), 162) - 0.5) * 0.08;
    vec3 colour = base * tone * vec3(1.0 + warm, 1.0, 1.0 - warm);
    vec2 to_joint = (0.5 - abs(d)) * size;
    float joint = max(ink(to_joint.x, @SETT_JOINT@, feet.y), ink(to_joint.y, @SETT_JOINT@, feet.x));
    colour = mix(colour, base * @SETT_GAP@, joint);
    float shows = clamp((pixels - @SETT_SHOWS_0@) / (@SETT_SHOWS_1@ - @SETT_SHOWS_0@), 0.0, 1.0);
    return mix(base * @SETT_MEAN@, colour, shows);
}

vec4 setts_at(vec2 p, vec4 near, vec2 way, vec2 feet, float pixels) {
    float waver = (@N_WAVER@ - 0.5) * @ROAD_WAVER@;
    float u = near.z * @ROAD_METRES@, v = near.y * @ROAD_METRES@;
    float inside = (@ROAD_HALF@ + waver - near.x) * @ROAD_METRES@;
    vec3 colour = laid_setts(@ROAD_SETTS@, u, v, way, feet, pixels);
    float long_ = u / @KERB_LONG@;
    float stone = floor(long_);
    vec3 kerb = @ROAD_KERB_COLOUR@ * (0.88 + 0.24 * table_hash(int(stone), int(sign(v)), 163));
    float from_gap = (long_ - stone - roundEven(long_ - stone)) * @KERB_LONG@;
    float gap = max(ink(from_gap, 0.05, feet.y), ink(inside - @KERB_WIDE@, 0.07, feet.x));
    kerb = mix(kerb, @ROAD_KERB_COLOUR@ * 0.6, gap);
    colour = mix(colour, kerb, clamp((@KERB_WIDE@ - inside) / feet.x + 0.5, 0.0, 1.0));
    return vec4(colour, clamp(inside / feet.x + 0.5, 0.0, 1.0));
}

vec4 street_at(vec2 p, vec4 near, vec2 way, vec2 feet, float pixels) {
    float u = near.z * @ROAD_METRES@, v = near.y * @ROAD_METRES@;
    float out_ = near.x * @ROAD_METRES@;
    vec3 colour = laid_setts(@STREET_SETTS@, u, v, way, feet, pixels);
    colour *= 1.0 - 0.12 * smoothstep(@KERB@ - 1.6, @KERB@, out_);
    return vec4(kerbed(colour, out_, u, v, feet), paved_cover(p, near.x));
}

// `laid`, a paved road `outer` metres wide either side of its line running `way`, with the bridge
// it crosses a minor river on, `gap` metres off: its parapets, and its shadow on the water.
vec4 bridged(vec4 laid, float outer, vec4 near, float gap, vec2 way, vec2 feet) {
    float over = clamp((@BRIDGE_FROM@ - gap) / feet.y + 0.5, 0.0, 1.0);
    if (over <= 0.0) return laid;
    float out_ = near.x * @ROAD_METRES@, u = near.z * @ROAD_METRES@;
    float wall = ink(out_ - (outer - @PARAPET_WIDE@ / 2.0), @PARAPET_WIDE@ / 2.0, feet.x) * over;
    float block = floor(u / @PARAPET_BLOCK@);
    float in_block = u / @PARAPET_BLOCK@ - block;
    float tone = 0.9 + 0.2 * table_hash(int(block), int(sign(near.y)), 164);
    tone *= 1.0 - 0.4 * ink((in_block - roundEven(in_block)) * @PARAPET_BLOCK@, 0.07, feet.y);
    tone *= 1.0 - 0.45 * ink(out_ - outer, 0.12, feet.x);
    tone *= 1.0 - 0.45 * ink(out_ - (outer - @PARAPET_WIDE@), 0.12, feet.x);
    laid.rgb = mix(laid.rgb, @PARAPET@ * tone, wall);
    laid.a = max(laid.a, wall);
    vec2 light = @SETT_LIGHT@;
    float aside = sign(near.y) * (way.y * light.x - way.x * light.y);
    float shade = aside < 0.0 ? @BRIDGE_SHADE@ * over : 0.0;
    shade *= clamp(1.0 - (out_ - outer) / @BRIDGE_SHADOW@, 0.0, 1.0) * (1.0 - laid.a);
    float whole = laid.a + shade;
    return whole > 0.0 ? vec4(laid.rgb * laid.a / whole, whole) : vec4(0.0);
}

// The colour (0 to 255) of the road at plane point `p`, `near` it as road_from finds it, and how
// fully it covers what lies under it, `gap` metres from the nearest minor river, which a track
// fords and a paved road crosses on a bridge.
vec4 fine_road(vec2 p, vec4 near, int i, float pixels, float gap) {
    vec2 m = p * @ROAD_METRES@;
    vec4 about = texelFetch(roads, ivec2(i, 1), 0);
    if (int(about.x) == @DIRT@) {
        vec4 earth = track_at(p, m, near.x, near.y);
        return gap < @BRIDGE_FROM@ ? vec4(earth.rgb, 0.0) : earth;
    }
    vec4 road = texelFetch(roads, ivec2(i, 0), 0);
    vec2 u = normalize(road.zw - road.xy);
    vec2 n = vec2(-u.y, u.x);
    vec2 feet = vec2(
        abs(dot(n, to_plane[0])) + abs(dot(n, to_plane[1])),
        abs(dot(u, to_plane[0])) + abs(dot(u, to_plane[1]))
    ) / pixels * @ROAD_METRES@;
    if (int(about.x) == @SETTS@) {
        vec4 laid = setts_at(p, near, u, feet, pixels);
        return bridged(laid, @SETTS_OUTER@ * @ROAD_METRES@, near, gap, u, feet);
    }
    float outer = @PAVED_OUTER@ * @ROAD_METRES@;
    if (int(about.x) == @STREET@) {
        return bridged(street_at(p, near, u, feet, pixels), outer, near, gap, u, feet);
    }
    float metres = near.z * @ROAD_METRES@;
    float clear = @ASPHALT_HALF@ * @ROAD_METRES@ + 1.0;
    bool dashed = mod(metres, @DASH_EVERY@) < @DASH@
        && (about.y < 0.5 || metres > clear)
        && (about.z < 0.5 || metres < near.w * @ROAD_METRES@ - clear);
    return bridged(asphalt_at(p, m, near, feet, dashed), outer, near, gap, u, feet);
}
"""

FIELDS = """@STREAM@
@ROADS@
@GROVES@
const vec3 YARD_COLOURS[@YARD_COUNT@] = vec3[@YARD_COUNT@](@YARD_COLOURS@);

bool in_plot(vec2 p, vec4 at, vec4 shape) {
    if (clamp(cell_at(p), ivec2(0), cells_size - 1) != ivec2(int(at.y), int(at.x))) return false;
    vec2 off = p - at.zw;
    return shape.x * off.x + shape.y * off.y >= shape.z * length(off);
}

// How fully a plot covers the ground at `texel`, from 0 at its frayed edge to 1 PLOT_FEATHER
// art pixels in (Ground._feathered): how many rings of pixels round it lie in the plot too.
float feathered(ivec2 texel, vec4 at, vec4 shape, vec2 p) {
    int most = @PLOT_FEATHER@ * k;
    int depth = 0;
    for (int ring = 1; ring <= most; ring++) {
        bool whole = true;
        for (int dy = -ring; dy <= ring && whole; dy++) {
            for (int dx = -ring; dx <= ring; dx++) {
                if (max(abs(dx), abs(dy)) != ring) continue;
                vec2 there = vec2(chunk_origin) + (vec2(texel + ivec2(dx, dy)) + 0.5) / float(k);
                if (!in_plot(to_plane * (there + projection_origin), at, shape)) {
                    whole = false;
                    break;
                }
            }
        }
        if (!whole) break;
        depth = ring;
    }
    float fray = (@N_FRAY@ - 0.5) * @PLOT_FRAY@ * float(k);
    return clamp((float(depth) + 0.5 + fray) / float(most), 0.0, 1.0);
}

void lay(inout vec4 layer, vec3 colour, float cover) {
    layer.rgb = layer.rgb * (1.0 - cover) + colour * cover;
    layer.a = layer.a * (1.0 - cover) + cover;
}

// The plot at plane point `p` off the minor rivers, as its place in `plots`, or -1.
int plot_at(vec2 p) {
    if (on_stream(p)) return -1;
    for (int i = 0; i < plot_count; i++) {
        if (in_plot(p, texelFetch(plots, ivec2(i, 0), 0), texelFetch(plots, ivec2(i, 1), 0))) {
            return i;
        }
    }
    return -1;
}

// What DRESS needs to lay the field or grove at picture point `q`, if any: how its plains and
// slope light it, and its place in `plots` plus how fully it covers the ground.
vec4 grove_at(vec2 q, ivec2 texel, float lit) {
    vec2 p = to_plane * (q + projection_origin);
    int i = plot_at(p);
    if (i < 0) return vec4(0.0);
    vec4 at = texelFetch(plots, ivec2(i, 0), 0);
    vec4 shape = texelFetch(plots, ivec2(i, 1), 0);
    float fade = feathered(texel, at, shape, p);
    vec3 light_by = natural(p, blended(light, p, @RELIEF_STEPS@)) * lit;
    return vec4(light_by, float(i + 1) + min(fade, 0.999));
}

// The road DRESS lays at picture point `q` (Ground.fine_roads), if the nearest road to it reaches
// it, on land; or -1.
int fine_road_here(vec2 q) {
    if (road_count == 0) return -1;
    vec2 p = to_plane * (q + projection_origin);
    float distance = 1e9;
    int nearest = 0;
    for (int i = 0; i < road_count; i++) {
        float d = road_from(p, i).x;
        if (d < distance) {
            distance = d;
            nearest = i;
        }
    }
    int kind = int(texelFetch(roads, ivec2(nearest, 1), 0).x);
    float outer = kind == @DIRT@ ? @DIRT_OUTER@ : kind == @SETTS@ ? @SETTS_OUTER@ : @PAVED_OUTER@;
    if (distance > outer + @FINE_MARGIN@) return -1;
    ivec2 cell = clamp(cell_at(p), ivec2(0), cells_size - 1);
    if (texelFetch(woodland, cell, 0).g < 0.5) return -1;
    return nearest;
}

// Lays the ground round each building near the chunk over `texel` (Ground._yard), worked out
// from the chunk's corner as there.
void lay_yards(ivec2 texel, inout vec4 layer) {
    vec2 f = vec2(texel) + 0.5;
    for (int i = 0; i < yard_count; i++) {
        vec4 yard = texelFetch(yards, ivec2(i, 0), 0);
        vec2 c = (yard.xy - vec2(chunk_origin)) * float(k);
        float rx = yard.z * float(k), ry = rx * @CLEARING_DEPTH@;
        ivec2 low = ivec2(int(c.x - rx) - 1, int(c.y - ry) - 1);
        ivec2 high = ivec2(int(c.x + rx) + 2, int(c.y + ry) + 2);
        if (any(lessThan(texel, low)) || any(greaterThanEqual(texel, high))) continue;
        int seed = int(c.x * 7.0 + c.y * 13.0) & 1023;
        float d = length((f - c) / vec2(rx, ry));
        float fray = table_hash(texel.x / k, texel.y / k, seed) * 0.35;
        float cover = clamp((1.0 - d - fray * 0.6) * 4.0, 0.0, 1.0);
        vec3 colour = YARD_COLOURS[int(yard.w)];
        colour *= 0.9 + 0.2 * table_hash(texel.x, texel.y, 36);
        float tuft = table_hash(texel.x, texel.y, 44);
        if (tuft > 0.8) colour = @FELLED_LIGHT@;
        if (tuft < 0.15) colour = @FELLED_DARK@;
        vec2 q = vec2(chunk_origin) + f / float(k);
        float moss = clamp((@N_MOSS@ - 0.5) * 3.0, 0.0, 0.8);
        float litter = clamp((@N_LITTER@ - 0.6) * 3.0, 0.0, 0.75);
        float earth = clamp((@N_EARTH@ - 0.68) * 3.0, 0.0, 0.7);
        float fronds = clamp(@N_FRONDS@ * 2.5 - 0.6, 0.0, 1.0);
        float bracken = clamp((d - @FELLED_EDGE@) * 4.0, 0.0, 1.0) * fronds;
        colour += (@FELLED_MOSS@ - colour) * moss;
        colour += (@FELLED_LITTER@ - colour) * litter;
        colour += (@FELLED_EARTH@ - colour) * earth;
        vec3 tufts = @FELLED_BRACKEN@ * (0.75 + 0.5 * table_hash(texel.x, texel.y, 47));
        colour += (tufts - colour) * bracken;
        lay(layer, colour / 255.0, cover);
    }
}
"""


# What lies on the ground of a chunk, unraised, `k` pixels to an art pixel (one, FINE or FINEST):
# the floor of the woods (Ground.woods_floor) and the trodden
# ground round buildings, or in its second mode where fields, groves and roads lie, for DRESS to
# lay them finely. RGBA multiplied by alpha.
SURFACES = """out vec4 colour;
uniform ivec2 chunk_origin;
uniform int k;
uniform mat2 to_plane;
uniform vec2 projection_origin;
uniform ivec2 cells_size;
uniform ivec2 woods_origin;
uniform highp usampler2D cells;
uniform highp sampler2D light;
uniform highp sampler2D wooded;
uniform highp sampler2D edges;
uniform highp sampler2D plots;
uniform int plot_count;
uniform highp sampler2D yards;
uniform int yard_count;
uniform highp sampler2D roads;
uniform int road_count;
uniform highp sampler2D woodland;
uniform ivec2 relief_origin;
uniform vec4 slope;
uniform float metres_per_unit;
uniform highp sampler2D relief;
uniform int mode;
@NOISE@
@HEX@
@RASTER@
@SUN@
@NATURAL@
@FIELDS@
vec4 woods_at(ivec2 art) {
    ivec2 at = clamp(art - woods_origin, ivec2(0), textureSize(wooded, 0) - 1);
    return texelFetch(wooded, at, 0);
}

float share_at(ivec2 art) {
    ivec2 at = clamp(art - woods_origin, ivec2(0), textureSize(edges, 0) - 1);
    return texelFetch(edges, at, 0).g;
}

// How the slope of the ground at an art pixel lights the woods' floor lying on it, and how much of
// the floor lies there: none up where the mountains are bare.
vec2 floor_on(ivec2 art) {
    vec4 raised = texelFetch(relief, art - relief_origin, 0);
    if (raised.y <= 0.0 && raised.z <= 0.0) return vec2(1.0);
    float climbed = raised.x * clamp(raised.y * 3.0, 0.0, 1.0);
    return vec2(
        lit_by(sun(art).x, raised.y, raised.z), 1.0 - smoothstep(@FLOOR_CLIMBS@, climbed)
    );
}

// Lays the floor of the woods at picture point `q` in art pixel `art`.
void lay_floor(vec2 q, ivec2 art, inout vec4 layer) {
    vec2 at = q - 0.5;
    ivec2 c0 = ivec2(floor(at));
    vec2 t = at - vec2(c0);
    float share = mix(
        mix(share_at(c0), share_at(c0 + ivec2(1, 0)), t.x),
        mix(share_at(c0 + ivec2(0, 1)), share_at(c0 + ivec2(1, 1)), t.x),
        t.y
    );
    if (share <= 0.0) return;
    vec2 p = to_plane * (q + projection_origin);
    float fray = (@N_FLOOR_FRAY@ - 0.5) * @FLOOR_FRAY@;
    float cover = clamp((share - @FLOOR_FROM@ + fray) * @FLOOR_GAIN@, 0.0, 1.0) * @FLOOR_COVER@;
    vec2 centre = to_plane * (vec2(art) + 0.5 + projection_origin);
    uint biome = texelFetch(cells, clamp(cell_at(centre), ivec2(0), cells_size - 1), 0).r;
    vec3 ground = biome == @TAIGA@u ? @TAIGA_FLOOR@
        : biome == @JUNGLE@u ? @JUNGLE_FLOOR@ : @WOODS_FLOOR@;
    float litter = @N_LITTER_BROAD@ * 0.6 + @N_LITTER_FINE@ * 0.4;
    vec2 on = mix(
        mix(floor_on(c0), floor_on(c0 + ivec2(1, 0)), t.x),
        mix(floor_on(c0 + ivec2(0, 1)), floor_on(c0 + ivec2(1, 1)), t.x),
        t.y
    );
    lay(layer, ground * on.x * (1.0 + @LITTER@ * (litter - 0.5)) / 255.0, cover * on.y);
}

void main() {
    ivec2 texel = ivec2(floor(gl_FragCoord.xy));
    ivec2 art = chunk_origin + texel / k;
    vec2 q = vec2(chunk_origin) + (vec2(texel) + 0.5) / float(k);
    vec4 here = woods_at(art);
    if (here.b < 0.5) {
        colour = vec4(0.0);
        return;
    }
    if (mode == 1) {
        vec4 raised = texelFetch(relief, art - relief_origin, 0);
        float lit = lit_by(sun(art).x, raised.y, raised.z);
        colour = grove_at(q, texel, lit);
        int road = fine_road_here(q);
        if (road >= 0) colour = vec4(1.0, 1.0, 1.0, float(@ROAD_FROM@ + road) + 0.5);
        return;
    }
    vec4 layer = vec4(0.0);
    lay_floor(q, art, layer);
    lay_yards(texel, layer);
    colour = layer;
}
"""


# A chunk's texture: what lies on its ground (SURFACES) blown up to its `k` pixels to an art pixel,
# blended between their pixels where finer, raised as RAISE raises the ground and laid with the
# ground's texture, with the fields, groves and roads worked out at every pixel of it, blown up
# `times` each way; or with `paving` only the paved roads, to lay over ground the CPU drew.
DRESS = """out vec4 colour;
uniform ivec2 chunk_origin;
uniform int k;
uniform int drawn;
uniform int times;
uniform ivec2 relief_origin;
uniform float metres_per_pixel;
uniform highp sampler2D surface;
uniform highp sampler2D relief;
uniform ivec2 woods_origin;
uniform highp sampler2D edges;
uniform highp sampler2D groves;
uniform highp sampler2D plots;
uniform mat2 to_plane;
uniform vec2 projection_origin;
uniform highp sampler2D roads;
uniform int road_count;
uniform highp sampler2D sources;
uniform ivec2 cells_size;
uniform highp usampler2D cells;
uniform int paving;
@TEXTURE@
@NOISE@
@RASTER@
@HEX@
@STREAM@
@GROVES@
@ROADS@
// Which ground the art pixel `art` shows (SHOWN): how many rows further down the map it lies, and
// how far on towards the row after.
vec2 source_at(ivec2 art) {
    ivec2 last = textureSize(sources, 0) - 1;
    return texelFetch(sources, clamp(art - chunk_origin + 1, ivec2(0), last), 0).xy;
}

// How many rows further down the map the ground showing at art point `at` from the chunk's corner
// lies, blended between the middles of the art pixels round it where they show the same slope as
// its own, which shows ground `own` rows down, so what is laid finely climbs without steps.
float rows_down(vec2 at, float own) {
    vec2 c = at - 0.5;
    ivec2 c0 = ivec2(floor(c));
    vec2 t = c - vec2(c0);
    float total = 0.0;
    for (int n = 0; n < 4; n++) {
        ivec2 o = ivec2(n % 2, n / 2);
        vec2 from = source_at(chunk_origin + c0 + o);
        float there = from.x + from.y;
        if (abs(there - own) > 1.5) there = own;
        total += there * (o.x == 1 ? t.x : 1.0 - t.x) * (o.y == 1 ? t.y : 1.0 - t.y);
    }
    return total;
}

// The surface at art point `at`, from the chunk's corner, blended between the middles of its
// pixels where it is blown up, as the ground is.
vec4 surface_at(vec2 at) {
    ivec2 last = textureSize(surface, 0) - 1;
    vec2 q = clamp(at * float(drawn) - 0.5, vec2(0.0), vec2(last));
    ivec2 c0 = ivec2(floor(q));
    ivec2 c1 = min(c0 + 1, last);
    vec2 t = q - vec2(c0);
    vec4 a = mix(texelFetch(surface, c0, 0), texelFetch(surface, ivec2(c1.x, c0.y), 0), t.x);
    vec4 b = mix(texelFetch(surface, ivec2(c0.x, c1.y), 0), texelFetch(surface, c1, 0), t.x);
    return mix(a, b, t.y);
}

// The surface at art point `at` of ground `from` (source_at) further down the map.
vec4 surface_from(vec2 at, vec2 from) {
    vec4 shown = surface_at(at + vec2(0.0, from.x));
    if (from.y > 0.0) shown += (surface_at(at + vec2(0.0, from.x + 1.0)) - shown) * from.y;
    return shown;
}

// The surface showing at art point `at`, blended between what the art pixels round it show, as the
// raised ground is, so a slope in front ends without steps.
vec4 surface_shown(vec2 at) {
    vec2 c = at - 0.5;
    ivec2 c0 = ivec2(floor(c));
    vec2 t = c - vec2(c0);
    vec2 from[4];
    bool alike = true;
    for (int n = 0; n < 4; n++) {
        from[n] = source_at(chunk_origin + c0 + ivec2(n % 2, n / 2));
        alike = alike && from[n] == from[0];
    }
    if (alike) return surface_from(at, from[0]);
    return mix(
        mix(surface_from(at, from[0]), surface_from(at, from[1]), t.x),
        mix(surface_from(at, from[2]), surface_from(at, from[3]), t.x),
        t.y
    );
}

// Lays the dirt track (ROADS) at art point `at` from the chunk's corner, `g` in the groves'
// pixels, under `shown`, or gives the paved road there in `paved`, RGBA multiplied by alpha,
// worked out at this pixel: of the nearest of the roads found nearest the four of those pixels
// round it (SURFACES, `fine_road_here`).
vec4 under_road(vec2 at, vec2 g, vec4 shown, out vec4 paved) {
    paved = vec4(0.0);
    ivec2 last = textureSize(groves, 0) - 1;
    ivec2 c0 = ivec2(floor(clamp(g - 0.5, vec2(0.0), vec2(last))));
    vec2 p = to_plane * (at + vec2(chunk_origin) + projection_origin);
    vec4 best = vec4(1e9);
    int nearest = -1;
    for (int n = 0; n < 4; n++) {
        int id = int(floor(texelFetch(groves, min(c0 + ivec2(n % 2, n / 2), last), 0).a));
        if (id < @ROAD_FROM@) continue;
        vec4 near = road_from(p, id - @ROAD_FROM@);
        if (near.x < best.x) {
            best = near;
            nearest = id - @ROAD_FROM@;
        }
    }
    if (nearest < 0) return shown;
    ivec2 cell = clamp(cell_at(p), ivec2(0), cells_size - 1);
    float gap = stream_gap(p, cell, texelFetch(cells, cell, 0).b >> 2u) * @ROAD_METRES@;
    vec4 laid = fine_road(p, best, nearest, float(k * times), gap);
    vec4 premultiplied = vec4(laid.rgb / 255.0 * laid.a, laid.a);
    if (int(texelFetch(roads, ivec2(nearest, 1), 0).x) != @DIRT@) {
        paved = premultiplied;
        return shown;
    }
    return shown + premultiplied * (1.0 - shown.a);
}

// Lays the ground of the grove (GROVES) at art point `at` from the chunk's corner under `shown`,
// worked out at this pixel, lit and covering the ground as SURFACES found (`grove_at`). Roads as
// under_road says.
vec4 under_grove(vec2 at, vec4 shown, out vec4 paved) {
    paved = vec4(0.0);
    ivec2 last = textureSize(groves, 0) - 1;
    vec2 g = at * float(drawn);
    vec4 here = texelFetch(groves, clamp(ivec2(floor(g)), ivec2(0), last), 0);
    int id = int(floor(here.a));
    if (id >= @ROAD_FROM@) return under_road(at, g, shown, paved);
    if (id < 1) return shown;
    vec2 c = clamp(g - 0.5, vec2(0.0), vec2(last));
    ivec2 c0 = ivec2(floor(c));
    vec2 t = c - vec2(c0);
    float fades[4];
    for (int n = 0; n < 4; n++) {
        float a = texelFetch(groves, min(c0 + ivec2(n % 2, n / 2), last), 0).a;
        fades[n] = int(floor(a)) == id ? fract(a) : 0.0;
    }
    float fade = mix(mix(fades[0], fades[1], t.x), mix(fades[2], fades[3], t.x), t.y);
    vec4 plot = texelFetch(plots, ivec2(id - 1, 0), 0);
    int kind = int(texelFetch(plots, ivec2(id - 1, 1), 0).w);
    vec2 q = at + vec2(chunk_origin);
    vec2 p = to_plane * (q + projection_origin);
    ivec2 pixel = ivec2(floor(q * float(@FINE@)));
    vec4 laid = plant(p, pixel, plot, kind, fade);
    vec3 colour = clamp(laid.rgb * here.rgb, 0.0, 255.0) / 255.0;
    return shown + vec4(colour * laid.a, laid.a) * (1.0 - shown.a);
}

void main() {
    ivec2 pixel = ivec2(floor(gl_FragCoord.xy)) / times;
    ivec2 art = chunk_origin + pixel / k;
    vec2 source = source_at(art);
    int offset = int(source.x);
    vec2 at = gl_FragCoord.xy / float(k * times);
    vec2 laid_at = at + vec2(0.0, rows_down(at, source.x + source.y));
    vec4 paved;
    if (paving == 1) {
        under_grove(laid_at, vec4(0.0), paved);
        colour = paved;
        return;
    }
    vec4 shown = under_grove(laid_at, surface_shown(at), paved);
    if (k * times > 1 && shown.a > 0.0) {
        ivec2 under = clamp(art + ivec2(0, offset) - woods_origin, ivec2(0), textureSize(edges, 0) - 1);
        bool crops = texelFetch(edges, under, 0).r < 0.5;
        shown.rgb = textured(shown.rgb / shown.a, at + vec2(chunk_origin), float(k * times), crops)
            * shown.a;
    }
    colour = shown + paved * (1.0 - shown.a);
}
"""


def glsl_number(value: float) -> str:
    """A GLSL float literal for exactly the float32 the CPU works with."""
    text = repr(float(np.float32(value)))
    return text if "." in text or "e" in text else f"{text}.0"


def _vec3(rgb: object) -> str:
    r, g, b = (float(v) for v in np.asarray(rgb, dtype=np.float32))
    return f"vec3({glsl_number(r)}, {glsl_number(g)}, {glsl_number(b)})"


def _vec2(xy: object) -> str:
    x, y = (float(v) for v in xy)
    return f"vec2({glsl_number(x)}, {glsl_number(y)})"


def _noise(scale: float, seed: int, at: str = "p") -> str:
    """The call for railroads.ui.pixel.noise.noise at point `at`, `scale` and `seed`, with its
    numbers worked out in float32 as there."""
    inverse = np.float32(1 / scale)
    off_u, off_v = np.float32(seed * 37.1 + 500.0), np.float32(seed * 11.3 + 500.0)
    return f"noise({at}, {glsl_number(inverse)}, {glsl_number(off_u)}, {glsl_number(off_v)})"


def _bits(biomes: tuple[Biome, ...]) -> int:
    return sum(1 << int(biome) for biome in set(biomes))


def _shared_names() -> dict[str, str]:
    """The numbers of the snippets the ground and what lies on it share (SUN, NATURAL, STREAM)."""
    return {
        "STREAM_STEPS": ", ".join(
            f"vec2({glsl_number(x)}, {glsl_number(y)})" for x, y in streams.STEPS
        ),
        "STREAM_NONE": glsl_number(streams.NONE_NEAR),
        "MEANDER": glsl_number(streams.MEANDER),
        "STREAM_BANK_WIDTH": glsl_number(streams.BANK_WIDTH),
        "STREAM_HALF_WIDTH": glsl_number(streams.HALF_WIDTH),
        "STREAM_BANK": glsl_number(streams.STREAM_BANK),
        "STREAM_WATER": _vec3(streams.STREAM_WATER),
        "R_16_301": _noise(1.6, 301, "q"),
        "R_55_302": _noise(0.55, 302, "q"),
        "R_18_303": _noise(0.18, 303, "q"),
        "ROLL_STEP": glsl_number(cpu.ROLL_STEP),
        "N_25_306": _noise(cpu.ROLL_SPAN, 306),
        "N_3_305": _noise(cpu.PLAINS_SPAN, 305),
        "ROLL_LEAST": glsl_number(cpu.ROLL_LEAST),
        "ROLL_MOST": glsl_number(cpu.ROLL_MOST),
        "GREENER_PLAINS": _vec3(cpu.GREENER_PLAINS),
        "DRIER_PLAINS": _vec3(cpu.DRIER_PLAINS),
        "PLAINS_TINT": glsl_number(cpu.PLAINS_TINT),
        "LIGHT_X": glsl_number(LIGHT[0]),
        "LIGHT_Y": glsl_number(LIGHT[1]),
        "ROLL_LIGHT": glsl_number(cpu.ROLL_LIGHT),
        "ROLL_LOW": glsl_number(cpu.ROLL_RANGE[0]),
        "ROLL_HIGH": glsl_number(cpu.ROLL_RANGE[1]),
        "WET_GAIN": glsl_number(cpu.WET_GAIN),
        "FOOT_GAIN": glsl_number(cpu.FOOT_GAIN),
        "LUSH": glsl_number(cpu.LUSH),
        "FOOT_SHADE": glsl_number(cpu.FOOT_SHADE),
        "LUSH_TINT": _vec3(cpu.LUSH_TINT),
        "FOOT_TINT": _vec3(cpu.FOOT_TINT),
        "LIGHT_Z": glsl_number(relief.LIGHT[2]),
        "SLOPE_GAIN": glsl_number(relief.SLOPE_GAIN),
        "HILL_GAIN": glsl_number(relief.HILL_GAIN),
    }


def _downs() -> str:
    """The shader's twin of railroads.ui.pixel.relief._downs."""
    wandering = "\n".join(
        f"    w += {glsl_number(far)} * vec2({_noise(size, seed)} - 0.5,"
        f" {_noise(size, seed + 1)} - 0.5);"
        for size, far, seed in relief.DOWN_WANDERS
    )
    numbers = {
        "WANDERING": wandering,
        "GAP": glsl_number(relief.DOWN_GAP),
        "STRAY": glsl_number(relief.DOWN_STRAY),
        "LONG": ", ".join(glsl_number(v) for v in relief.DOWN_LONG),
        "RUNS": _noise(relief.DOWN_RUNS[0], 33),
        "LOWEST": glsl_number(relief.DOWN_RUNS[1]),
        "FULL": glsl_number(relief.DOWN_FULL),
        "BROAD": ", ".join(glsl_number(v) for v in relief.DOWN_BROAD),
        "HIGH": ", ".join(glsl_number(v) for v in relief.DOWN_HIGH),
        "SPURS": _noise(relief.DOWN_SPURS[0], 28, "w"),
        "SPUR": glsl_number(relief.DOWN_SPURS[1]),
    }
    return fill_names(DOWNS, numbers)


def _meadow_names() -> dict[str, str]:
    """The colours of the meadows (MEADOW, MEADOW_DETAIL), from 0 to 1."""
    colours = {
        "MEADOW_GRASS": palette.MEADOW_GRASS,
        "MEADOW_LUSH": palette.MEADOW_LUSH,
        "MEADOW_DRY": palette.MEADOW_DRY,
        "MEADOW_ALPINE": palette.MEADOW_ALPINE,
        "HILL_TOP": palette.HILL_TOP,
        "MEADOW_ROCK": palette.MEADOW_ROCK[0],
        "MEADOW_ROCK_WARM": palette.MEADOW_ROCK[1],
        "MEADOW_ROCK_COLD": palette.MEADOW_ROCK[2],
        "MEADOW_SNOW_SHADE": palette.MEADOW_SNOW[0],
        "MEADOW_SNOW": palette.MEADOW_SNOW[1],
        "MEADOW_SNOW_LIT": palette.MEADOW_SNOW[2],
        "SEED_HEADS": palette.SEED_HEADS,
        "DAISY": palette.MEADOW_FLOWERS[0],
        "BUTTERCUP": palette.MEADOW_FLOWERS[1],
        "POPPY": palette.MEADOW_FLOWERS[2],
        "CLOVER": palette.MEADOW_FLOWERS[3],
    }
    colours |= {
        "DESERT_SAND": palette.DESERT_SAND[0],
        "DESERT_SAND_LIGHT": palette.DESERT_SAND[1],
        "DESERT_GRAVEL": palette.DESERT_GRAVEL,
        "PEBBLE_WARM": palette.DESERT_PEBBLES[0],
        "PEBBLE_COLD": palette.DESERT_PEBBLES[1],
        "JUNGLE_GRASS": palette.JUNGLE_GRASS[0],
        "JUNGLE_DEEP": palette.JUNGLE_GRASS[1],
        "JUNGLE_EARTH": palette.JUNGLE_EARTH,
        "JUNGLE_BLADE": palette.JUNGLE_BLADE,
        "FERN": palette.JUNGLE_FERNS[0],
        "BROAD_LEAF": palette.JUNGLE_FERNS[1],
        "FERN_TIP": palette.JUNGLE_FERNS[2],
        "SAVANNA_GRASS": palette.SAVANNA_GRASS,
        "SAVANNA_DAMP": palette.SAVANNA_DAMP,
        "SAVANNA_DRY": palette.SAVANNA_DRY,
        "SAVANNA_EARTH": palette.SAVANNA_EARTH,
        "SAVANNA_TIPS": palette.SAVANNA_TIPS,
        "TERMITE_EARTH": palette.TERMITE_EARTH,
        "TUNDRA_MOSS": palette.TUNDRA_MOSS,
        "TUNDRA_HEATH": palette.TUNDRA_HEATH,
        "TUNDRA_LICHEN": palette.TUNDRA_LICHEN,
        "COTTON_GRASS": palette.COTTON_GRASS,
        "TAIGA_MOSS": palette.TAIGA_MOSS,
        "TAIGA_NEEDLES": palette.TAIGA_NEEDLES,
        "TAIGA_BERRY": palette.TAIGA_BERRY,
        "TAIGA_LICHEN": palette.TAIGA_LICHEN,
        "BADLANDS_EARTH": palette.BADLANDS_EARTH[0],
        "BADLANDS_PALE": palette.BADLANDS_EARTH[1],
        "BADLANDS_TIPS": palette.BADLANDS_TIPS,
        "BADLANDS_SAGE": palette.BADLANDS_SAGE,
        "BADLANDS_CLAY": palette.BADLANDS_CLAY,
        "BADLANDS_GRASS": palette.BADLANDS_GRASS,
    }
    factors = {
        "MEADOW_LIGHT": palette.MEADOW_LIGHT,
        "MEADOW_SHADE": palette.MEADOW_SHADE,
        "MEADOW_SNOW_SHADOW": palette.MEADOW_SNOW_SHADOW,
        "SAND_LIGHT": palette.SAND_LIGHT,
        "SAND_SHADE": palette.SAND_SHADE,
        "HILL_HOLLOW": palette.HILL_HOLLOW,
    }
    numbers = {
        "HILL_LIGHT": glsl_number(palette.HILL_LIGHT),
        "HILL_TURF": glsl_number(palette.HILL_TURF),
        "HILL_SUN": glsl_number(palette.HILL_SUN),
        "SHADES": str(len(palette.HILL_SHADE)),
        "HILL_SHADE": ", ".join(glsl_number(far) for far in palette.HILL_SHADE),
        "HILL_SHADE_SOFT": glsl_number(palette.HILL_SHADE_SOFT),
        "HILL_SHADE_DEEP": glsl_number(palette.HILL_SHADE_DEEP),
        "HILL_TOPS": ", ".join(glsl_number(at) for at in palette.HILL_TOPS),
        "DOWNS": _downs(),
    }
    return (
        {name: _vec3(np.asarray(rgb) / 255) for name, rgb in colours.items()}
        | {name: _vec3(factor) for name, factor in factors.items()}
        | numbers
    )


def fragment_source() -> str:
    """The fragment shader with the CPU ground's tables and numbers written in."""
    ramps = [_vec3(cpu.RAMPS[biome][shade]) for biome in Biome for shade in range(4)]
    names = (
        _shared_names()
        | {
            "RAMP_COUNT": str(len(ramps)),
            "RAMPS": ", ".join(ramps),
            "BAYER": ", ".join(glsl_number(v) for v in cpu.BAYER.ravel()),
            "SPECK_COUNT": str(len(cpu.DEPOSIT_SPECKS)),
            "SPECKS": ", ".join(_vec3(s) for s in cpu.DEPOSIT_SPECKS),
            "LAST_WATER": str(max(int(b) for b in cpu.WATER)),
            "STEPS": glsl_number(cpu.RELIEF_STEPS_PER_CELL),
            "HILL_LIFT": glsl_number(cpu.HILL_LIFT),
            "MEADOWS": str(_bits(cpu.MEADOWS)),
            "SAVANNA": str(int(Biome.SAVANNA)),
            "TUNDRAS": str(_bits(cpu.TUNDRAS)),
            "MOUNTAIN": str(int(Biome.MOUNTAIN)),
            "BURIED": glsl_number(BURIED),
            "BADLANDS": str(int(Biome.BADLANDS)),
            "TAIGA": str(int(Biome.TAIGA)),
            "JUNGLE": str(int(Biome.JUNGLE)),
            "DESERT": str(int(Biome.DESERT)),
            "V_1_401": _noise(0.1, 401, "q"),
            "V_045_402": _noise(0.045, 402, "q"),
            "DEPTH_FROM": glsl_number(cpu.DEPTH_FROM),
            "DEPTH_SPAN": glsl_number(cpu.DEPTH_SPAN),
            "SHALLOW": _vec3(cpu.SHALLOW),
            "OPEN_WATER": _vec3(cpu.OPEN_WATER),
            "DEEP_WATER": _vec3(cpu.DEEP_WATER),
            "WAVE_STEP": glsl_number(cpu.WAVE_STEP),
            "WAVE_LIGHT": glsl_number(cpu.WAVE_LIGHT),
            "WAVE_LOW": glsl_number(cpu.WAVE_RANGE[0]),
            "WAVE_HIGH": glsl_number(cpu.WAVE_RANGE[1]),
            "SPARKLE_FACING": glsl_number(cpu.SPARKLE_FACING),
            "SPARKLE_ABOVE": glsl_number(1 - cpu.SPARKLE_SHARE),
            "SPARKLE_MIX": glsl_number(cpu.SPARKLE_MIX),
            "SPARKLE": _vec3(cpu.SPARKLE),
            "SHORE_WATER": _vec3(cpu.SHORE_WATER),
            "SHORE_NEAR": glsl_number(cpu.SHORE_MIX[0]),
            "SHORE_FAR": glsl_number(cpu.SHORE_MIX[1]),
            "BANK_SHADE": _vec3(cpu.BANK_SHADE),
            "BEACH_NEAR": glsl_number(cpu.BEACH[0]),
            "BEACH_FAR": glsl_number(cpu.BEACH[1]),
            "SAND": _vec3(cpu.SAND),
            "GARRISON": str(int(Deposit.GARRISON)),
            "WOOL": str(int(Deposit.WOOL)),
            "SIGNS_ABOVE": glsl_number(1 - cpu.DEPOSIT_SIGNS),
            "SHEEP": _vec3(cpu.SHEEP),
            "SHEEP_DARK": _vec3(cpu.SHEEP_DARK),
            "ORE_ROCK": _vec3(cpu.ORE_ROCK),
            "N_24_41": _noise(2.4, 41),
            "N_75_42": _noise(0.75, 42),
            "N_22_43": _noise(0.22, 43),
            "W_7_211": _noise(0.7, 211, "q"),
            "W_7_212": _noise(0.7, 212, "q"),
            "W_2_213": _noise(0.2, 213, "q"),
            "W_2_214": _noise(0.2, 214, "q"),
            "WARP": glsl_number(cpu.WARP),
            "WARP_FINE": glsl_number(cpu.WARP_FINE),
            "WARP_BROAD": glsl_number(cpu.WARP_BROAD),
            "W_18_215": _noise(1.8, 215, "q"),
            "W_18_216": _noise(1.8, 216, "q"),
            "FOOTHILL": _vec3(relief.FOOTHILL),
            "F_3_13": _noise(0.3, 13),
            "TREELINE": glsl_number(relief.TREELINE),
            "TREELINE_SPREAD": glsl_number(relief.TREELINE_SPREAD),
            "F_7_8": _noise(0.7, 8),
            "ROCK_DARK": _vec3(relief.ROCK_DARK),
            "ROCK_LIT": _vec3(relief.ROCK_LIT),
            "F_05_7": _noise(0.05, 7),
            "SNOWLINE": glsl_number(relief.SNOWLINE),
            "SNOWLINE_SPREAD": glsl_number(relief.SNOWLINE_SPREAD),
            "F_6_9": _noise(0.6, 9),
            "RIBS": _noise(0.12, 14, "vec2(p.x * 3.0, p.y * 0.8)"),
            "SNOW_DARK": _vec3(relief.SNOW_DARK),
            "SNOW_LIT": _vec3(relief.SNOW_LIT),
            "SHADOW_TINT": _vec3(relief.SHADOW_TINT),
            "GRAVEL_DARK": _vec3(relief.GRAVEL_DARK),
            "GRAVEL_LIT": _vec3(relief.GRAVEL_LIT),
            "WALL_DARK": _vec3(relief.WALL_DARK),
            "WALL_LIT": _vec3(relief.WALL_LIT),
            "MORTAR": _vec3(relief.MORTAR),
            "COURSE": glsl_number(relief.COURSE),
            "STONE": glsl_number(relief.STONE),
            "EXAGGERATION": glsl_number(relief.EXAGGERATION),
            "TILT": glsl_number(TILT),
        }
        | _terrace_names()
        | _meadow_names()
        | _laid_names()
    )
    return fill_names(FRAGMENT, names)


def _terrace_names() -> dict[str, str]:
    """The numbers of the terraces buildings stand on in the mountains (TERRACE)."""
    return {
        "TERRACE_FLAT": glsl_number(relief.TERRACE_FLAT),
        "TERRACE_EDGE": glsl_number(relief.TERRACE_EDGE),
    }


def relief_source() -> str:
    """The shader working out the raised ground (RELIEF), with Elevation's numbers written in."""
    names = _terrace_names() | {
        "STEPS": glsl_number(relief.STEPS),
        "MOUNTAIN_GAIN": glsl_number(relief.MOUNTAIN_GAIN),
        "MOUNTAIN_FROM": glsl_number(relief.MOUNTAIN_FROM),
        "PEAK_GAIN": glsl_number(relief.PEAK_GAIN),
        "PEAK_FROM": glsl_number(relief.PEAK_FROM),
        "MOUNTAIN_FLOOR": glsl_number(relief.MOUNTAIN_FLOOR),
        "MOUNTAIN_RIDGES": glsl_number(relief.MOUNTAIN_RIDGES),
        "HILL_ROLL": glsl_number(relief.HILL_ROLL),
        "CLIFF": glsl_number(relief.CLIFF),
        "CRAG": glsl_number(relief.CRAG),
        "MOUTH_NEAR": glsl_number(relief.MOUTH_NEAR),
        "MOUTH_LEVEL": ", ".join(map(glsl_number, relief.MOUTH_LEVEL)),
        "CUT_RAISED": glsl_number(CUT_RAISED),
        "CUT_OVER": ", ".join(map(glsl_number, CUT_OVER)),
        "W_25_11": _noise(2.5, 11),
        "W_25_12": _noise(2.5, 12),
        "R_26_1": _noise(2.6, 1, "w"),
        "R_1_2": _noise(1.0, 2, "w"),
        "R_42_3": _noise(0.42, 3, "w"),
        "R_16_6": _noise(0.16, 6, "w"),
        "DOWNS": _downs(),
    }
    return fill_names(RELIEF, names)


def raise_source() -> str:
    """The shader raising the ground (RAISE), with Elevation's numbers written in."""
    names = {
        "EXAGGERATION": glsl_number(relief.EXAGGERATION),
        "TILT": glsl_number(TILT),
        "MOST_LIFT": glsl_number(relief.MOST_LIFT),
        "MOST_LIFT_ROWS": str(relief.MOST_LIFT),
    }
    return fill_names(RAISE, names)


def blow_up_source() -> str:
    """The shader blowing the ground up for the screen (BLOW_UP), raising it again there."""
    names = (
        {
            "EXAGGERATION": glsl_number(relief.EXAGGERATION),
            "TILT": glsl_number(TILT),
            "MOST_LIFT": glsl_number(relief.MOST_LIFT),
            "LIGHT_X": glsl_number(LIGHT[0]),
            "LIGHT_Y": glsl_number(LIGHT[1]),
            "LIGHT_Z": glsl_number(relief.LIGHT[2]),
            "TREELINE": glsl_number(relief.TREELINE),
            "TREELINE_SPREAD": glsl_number(relief.TREELINE_SPREAD),
            "SNOWLINE": glsl_number(relief.SNOWLINE),
            "SNOWLINE_SPREAD": glsl_number(relief.SNOWLINE_SPREAD),
            "SPECK_COUNT": str(len(cpu.DEPOSIT_SPECKS)),
            "VEINS": ", ".join(_vec3(np.asarray(s) / 255) for s in cpu.DEPOSIT_SPECKS),
            "ORE_ROCK": _vec3(np.asarray(cpu.ORE_ROCK) / 255),
        }
        | _meadow_names()
        | _laid_names()
    )
    return fill_names(BLOW_UP, names)


def _laid_names() -> dict[str, str]:
    """How FRAGMENT tells BLOW_UP what it laid: the kind of ground in its params' red, out of
    KINDS, and a deposit's sign SIGN_MARK under it."""
    return {
        "KINDS": str(KINDS),
        "SIGN_MARK": glsl_number(SIGN_MARK / 255),
        "SIGN_MARK_BYTES": glsl_number(SIGN_MARK),
    }


def shown_source() -> str:
    """The shader finding which ground each art pixel shows (SHOWN), as Elevation raises it."""
    names = {
        "EXAGGERATION": glsl_number(relief.EXAGGERATION),
        "TILT": glsl_number(TILT),
        "MOST_LIFT": glsl_number(relief.MOST_LIFT),
        "MOST_LIFT_ROWS": str(relief.MOST_LIFT),
    }
    return fill_names(SHOWN, names)


def tint_source() -> str:
    """The shader tinting cells (TINT), with Elevation's numbers written in."""
    names = {
        "WASH": glsl_number(TINT_WASH),
        "FAR_WASH": glsl_number(TINT_FAR_WASH),
        "FAR_CELL": glsl_number(TINT_FAR_CELLS[0]),
        "NEAR_CELL": glsl_number(TINT_FAR_CELLS[1]),
        "EDGED": glsl_number(TINT_EDGED),
        "GLOW": glsl_number(TINT_GLOW),
        "GLOW_REACH": glsl_number(TINT_GLOW_REACH),
        "LINE": glsl_number(TINT_LINE),
        "LINE_PALER": glsl_number(TINT_LINE_PALER),
        "LINE_PIXELS": glsl_number(TINT_LINE_PIXELS),
        "LEAST_LINE": glsl_number(TINT_LINE_WIDTHS[0]),
        "MOST_LINE": glsl_number(TINT_LINE_WIDTHS[1]),
        "EXAGGERATION": glsl_number(relief.EXAGGERATION),
        "TILT": glsl_number(TILT),
        "MOST_LIFT": glsl_number(relief.MOST_LIFT),
        "MOST_LIFT_ROWS": str(relief.MOST_LIFT),
    }
    return fill_names(TINT, names)


def _wandering(wanders: Sequence[tuple[float, float, int]]) -> str:
    """How far a line wanders at plane point `p`: noise round nought over each size, as far as it is
    told, by its seed."""
    return " + ".join(
        f"{glsl_number(far)} * ({_noise(size, seed)} - 0.5)" for size, far, seed in wanders
    )


def woods_source() -> str:
    """The shader finding where woods are (WOODS)."""
    names = {
        "AROUND_COUNT": str(len(cpu.AROUND)),
        "AROUND": ", ".join(f"vec2({glsl_number(x)}, {glsl_number(y)})" for x, y in cpu.AROUND),
        "AROUND_FLOAT": glsl_number(len(cpu.AROUND)),
        "EDGE_WANDERS": _wandering(cpu.EDGE_WANDERS),
        "TREELINE_AT": glsl_number(cpu.TREELINE_AT),
        "TREELINE_WANDERS": _wandering(cpu.TREELINE_WANDERS),
        "CLEARING_DEPTH": glsl_number(cpu.CLEARING_DEPTH),
        "CLEARING_FRAY": glsl_number(cpu.CLEARING_FRAY),
        "CLEARING_WOBBLE": glsl_number(cpu.CLEARING_WOBBLE),
        "N_BAYS": _noise(cpu.CLEARING_BAYS, 44, "(vec2(art) + 0.5)"),
    }
    return fill_names(WOODS, names)


def edges_source() -> str:
    """The shader finding how much of the ground round each art pixel woods cover (EDGES)."""
    return fill_names(EDGES, {})


def _fields_names() -> dict[str, str]:
    """The numbers and tables of groves and yards (FIELDS)."""
    groves = list(cpu.GROVES.values())
    yards = list(cpu.YARD_COLOURS)
    return {
        "GROVE_COUNT": str(len(groves)),
        "GROVE_GROUND": ", ".join(_vec3(grove.ground) for grove in groves),
        "GROVE_SOIL": ", ".join(
            "vec4(0.0)" if grove.soil is None else f"vec4({_vec3(grove.soil)}, 1.0)"
            for grove in groves
        ),
        "GROVE_PITCH": ", ".join(glsl_number(grove.pitch) for grove in groves),
        "GROVE_REACH": ", ".join(
            glsl_number(grove.reach / PIXEL_CELL_WIDTH + palette.GROVE_MARGIN) for grove in groves
        ),
        "GROVE_SOFT": glsl_number(palette.GROVE_SOFT),
        "GROVE_FRAY": glsl_number(palette.GROVE_FRAY),
        "GROVE_SOILED": glsl_number(palette.GROVE_SOIL),
        "STRIP_FROM": glsl_number(palette.STRIP / 2 - 0.12),
        "STRIP_TO": glsl_number(palette.STRIP / 2 + 0.12),
        "HEX_SIDE": _vec2((0.5, math.sqrt(3) / 2)),
        "HEX_OTHER_SIDE": _vec2((-0.5, math.sqrt(3) / 2)),
        "YARD_COUNT": str(len(yards)),
        "CLEARING_DEPTH": glsl_number(cpu.CLEARING_DEPTH),
        "YARD_COLOURS": ", ".join(_vec3(colour) for colour in cpu.YARD_COLOURS.values()),
        "FELLED_LIGHT": _vec3(cpu.FELLED_FLOCK[0]),
        "FELLED_DARK": _vec3(cpu.FELLED_FLOCK[1]),
        "FELLED_MOSS": _vec3(cpu.FELLED_MOSS),
        "FELLED_LITTER": _vec3(cpu.FELLED_LITTER),
        "FELLED_EARTH": _vec3(cpu.FELLED_EARTH),
        "FELLED_BRACKEN": _vec3(cpu.FELLED_BRACKEN),
        "FELLED_EDGE": glsl_number(cpu.FELLED_EDGE),
        "N_MOSS": _noise(cpu.FELLED_PATCH * 1.7, 42, "q"),
        "N_LITTER": _noise(cpu.FELLED_PATCH, 41, "q"),
        "N_EARTH": _noise(cpu.FELLED_PATCH * 1.3, 45, "q"),
        "N_FRONDS": _noise(cpu.FELLED_PATCH * 0.8, 46, "q"),
        "PLOT_FEATHER": str(cpu.PLOT_FEATHER),
        "PLOT_FRAY": glsl_number(cpu.PLOT_FRAY),
        "N_FRAY": _noise(cpu.PLOT_FRAY_SIZE, 74),
        "EDGES": str(CELL_SPACE),
        "ROW_WAYS": ", ".join(_vec2((math.cos(t), math.sin(t))) for t in palette.ROW_TURNS),
        "FARM_WAYS": ", ".join(
            _vec2((math.cos(farmstead_turn(edge)), math.sin(farmstead_turn(edge))))
            for edge in range(CELL_SPACE)
        ),
        "HEADLAND_FROM": glsl_number(
            building_spots.FARMSTEAD_OUT - building_spots.FARMSTEAD_HEADLAND
        ),
        "GROVE_FLOOR": glsl_number(cpu.GROVE_FLOOR),
        "ROAD_SETTS": _vec3(palette.ROAD_SETTS),
        "STREET_SETTS": _vec3(palette.STREET_SETTS),
        "ROAD_KERB_COLOUR": _vec3(palette.ROAD_KERB_COLOUR),
        "ROAD_HALF": glsl_number(palette.ROAD_HALF),
        "ROAD_SOFT": glsl_number(palette.ROAD_SOFT),
        "ROAD_WAVER": glsl_number(palette.ROAD_WAVER),
        "N_WAVER": _noise(palette.ROAD_WAVER_SIZE, 95),
    } | _road_names()


# Where SURFACES marks the road DRESS lays (fine_road_here): the road's place
# among those near the chunk, from this on, past the place of any field or grove.
ROAD_FROM = 1 << 16


def _road_names() -> dict[str, str]:
    """The numbers of railroads.ui.pixel.road_paint written into ROADS."""
    in_art = palette.ROAD_METRES / PIXEL_CELL_WIDTH
    return {
        "ROAD_METRES": glsl_number(palette.ROAD_METRES),
        "ROAD_FROM": str(ROAD_FROM),
        "DIRT": str(road_surfaces.DIRT),
        "SETTS": str(road_surfaces.SETTS),
        "STREET": str(road_surfaces.STREET),
        "KERB": glsl_number(road_paint.KERB),
        "DIRT_OUTER": glsl_number(road_paint.OUTER[road_surfaces.DIRT]),
        "SETTS_OUTER": glsl_number(road_paint.OUTER[road_surfaces.SETTS]),
        "PAVED_OUTER": glsl_number(road_paint.OUTER[road_surfaces.ASPHALT]),
        "FINE_MARGIN": glsl_number(road_paint.FINE_MARGIN),
        "TRACK_HALF": glsl_number(palette.TRACK_HALF),
        "TRACK_FRAY": glsl_number(palette.TRACK_FRAY),
        "TRACK_EARTH": _vec3(palette.TRACK_EARTH),
        "TRACK_DRY": _vec3(palette.TRACK_DRY),
        "TRACK_RUT": _vec3(palette.TRACK_RUT),
        "TRACK_PUDDLE": _vec3(palette.TRACK_PUDDLE),
        "RUT_FROM_MIDDLE": glsl_number(palette.RUT_FROM_MIDDLE),
        "RUT_WIDE": glsl_number(palette.RUT_WIDE),
        "GRASS_MIDDLE_0": glsl_number(palette.GRASS_MIDDLE[0]),
        "GRASS_MIDDLE_1": glsl_number(palette.GRASS_MIDDLE[1]),
        "N_TRACK_TONE": _noise(3.2, 140, "m"),
        "N_TRACK_DRY": _noise(2.2, 142, "m"),
        "N_TRACK_WET": _noise(3.4, 143, "m"),
        "N_TRACK_POOLS": _noise(14.0, 144, "m"),
        "N_TRACK_FRAY": _noise(0.9, 145, "m"),
        "N_TRACK_GRASS": _noise(1.4, 147, "m"),
        "N_TRACK_TUFTS": _noise(0.6, 148, "m"),
        "N_ASPHALT": _noise(4.0, 151, "m"),
        "ASPHALT": _vec3(palette.ASPHALT),
        "ASPHALT_HALF": glsl_number(palette.ASPHALT_HALF),
        "KERB_WIDE": glsl_number(palette.KERB_WIDE),
        "EDGE_LINE": glsl_number(palette.EDGE_LINE),
        "LINE_HALF": glsl_number(palette.LINE_HALF),
        "LINE_LEAST": glsl_number(palette.LINE_LEAST),
        "ROAD_PAINT": _vec3(palette.ROAD_PAINT),
        "KERB_STONE": _vec3(palette.KERB_STONE),
        "GUTTER": _vec3(palette.GUTTER),
        "PAVING": _vec3(palette.PAVING),
        "PAVING_JOINT": _vec3(palette.PAVING_JOINT),
        "FLAG_0": glsl_number(palette.FLAG[0]),
        "FLAG_1": glsl_number(palette.FLAG[1]),
        "PATCH_0": glsl_number(palette.PATCH[0]),
        "PATCH_1": glsl_number(palette.PATCH[1]),
        "SETT": f"vec2({', '.join(glsl_number(v) for v in palette.SETT)})",
        "SETT_LIGHT": f"vec2({', '.join(glsl_number(v) for v in palette.SETT_LIGHT)})",
        "SETT_TONE_0": glsl_number(palette.SETT_TONES[0]),
        "SETT_TONE_1": glsl_number(palette.SETT_TONES[1]),
        "SETT_JOINT": glsl_number(palette.SETT_JOINT / 2),
        "SETT_GAP": glsl_number(palette.SETT_GAP),
        "SETT_MEAN": glsl_number(palette.SETT_MEAN),
        "SETT_SHOWS_0": glsl_number(palette.SETT_SHOWS[0] * in_art),
        "SETT_SHOWS_1": glsl_number(palette.SETT_SHOWS[1] * in_art),
        "KERB_LONG": glsl_number(palette.KERB_LONG),
        "BRIDGE_FROM": glsl_number(streams.BANK_WIDTH * palette.ROAD_METRES),
        "PARAPET": _vec3(palette.PARAPET),
        "PARAPET_WIDE": glsl_number(palette.PARAPET_WIDE),
        "PARAPET_BLOCK": glsl_number(palette.PARAPET_BLOCK),
        "BRIDGE_SHADE": glsl_number(palette.BRIDGE_SHADE),
        "BRIDGE_SHADOW": glsl_number(palette.BRIDGE_SHADOW),
        "DASH": glsl_number(palette.DASH),
        "DASH_EVERY": glsl_number(palette.DASH_EVERY),
    }


def surfaces_source() -> str:
    """The shader painting what lies on the ground (SURFACES), with the numbers of
    Ground.woods_floor, Ground.fields and Ground.yards written in."""
    names = (
        _shared_names()
        | _fields_names()
        | {
            "RELIEF_STEPS": glsl_number(cpu.RELIEF_STEPS_PER_CELL),
            "SHADOW_TINT": _vec3(relief.SHADOW_TINT),
            "TAIGA": str(int(Biome.TAIGA)),
            "JUNGLE": str(int(Biome.JUNGLE)),
            "WOODS_FLOOR": _vec3(cpu.WOODS_FLOOR),
            "TAIGA_FLOOR": _vec3(cpu.TAIGA_FLOOR),
            "JUNGLE_FLOOR": _vec3(cpu.JUNGLE_FLOOR),
            "N_FLOOR_FRAY": _noise(cpu.FLOOR_FRAY_SIZE, 74),
            "FLOOR_FRAY": glsl_number(cpu.FLOOR_FRAY),
            "FLOOR_FROM": glsl_number(cpu.FLOOR_FROM),
            "FLOOR_GAIN": glsl_number(cpu.FLOOR_GAIN),
            "FLOOR_COVER": glsl_number(cpu.FLOOR_COVER),
            "FLOOR_CLIMBS": ", ".join(glsl_number(rise) for rise in cpu.FLOOR_CLIMBS),
            "LITTER": glsl_number(cpu.LITTER),
            "N_LITTER_BROAD": _noise(cpu.LITTER_SIZE, 73),
            "N_LITTER_FINE": _noise(cpu.LITTER_SIZE / 3, 75),
        }
    )
    return fill_names(SURFACES, names)


def dress_source() -> str:
    """The shader laying what lies on a chunk's ground (DRESS), with the numbers of fields, groves
    and roads written in."""
    names = _shared_names() | _fields_names() | {"FINE": str(FINE)}
    return fill_names(DRESS, names)


def _texture_names() -> dict[str, str]:
    """The numbers of railroads.ui.pixel.ground_texture written into TEXTURE."""

    def blade_layers(sizes: tuple[tuple[float, float, float, int], ...], crops: bool) -> str:
        return "\n".join(
            f"            more += {glsl_number(strength)}"
            f" * visible({glsl_number(height)}, pixels)"
            f" * (blades(p, {glsl_number(width)}, {glsl_number(height)}, {seed})"
            f" - {glsl_number(mean)});"
            for (width, height, strength, seed), mean in zip(
                sizes, texture.blade_means(crops), strict=True
            )
        )

    return {
        "PERIOD": glsl_number(texture.PERIOD),
        "CRUMBS": _vec3(texture.CRUMBS),
        "SWELLS": _vec3(texture.SWELLS),
        "STROKES": _vec3(texture.STROKES),
        "STROKE_MEAN": glsl_number(texture.stroke_mean()),
        "TUSSOCKS": _vec3(texture.TUSSOCKS),
        "TUSSOCK_LEAN": glsl_number(texture.TUSSOCK_LEAN),
        "GRASS_RELIEF": glsl_number(texture.GRASS_RELIEF),
        "GRASS_BLADE_LAYERS": blade_layers(texture.GRASS_BLADES, False),
        "CROP_BLADE_LAYERS": blade_layers(texture.CROP_BLADES, True),
        "BLADE_GAP": glsl_number(texture.BLADE_GAP),
        "FLOWER_GAP": glsl_number(texture.FLOWER_GAP),
        "FLOWER_SHARE": glsl_number(texture.FLOWER_SHARE),
        "FLOWER_SIZE": glsl_number(texture.FLOWER_SIZE),
        "FLOWER_DRIFTS": _vec3(texture.FLOWER_DRIFTS),
        "FLOWER_BEDS": glsl_number(texture.FLOWER_BEDS),
        "FLOWER_SPECK": glsl_number(texture.FLOWER_SPECK),
        "FLOWER_COUNT": str(len(texture.FLOWER_COLOURS)),
        "FLOWER_COLOURS": ", ".join(_vec3(c) for c in texture.FLOWER_COLOURS),
        "CLOVER": _vec3(texture.CLOVER),
        "CLOVER_FROM": glsl_number(texture.CLOVER_FROM),
        "CLOVER_TINT": _vec3(texture.CLOVER_TINT),
        "CLOVER_HUSH": glsl_number(texture.CLOVER_HUSH),
        "CLOVER_BLOOM": glsl_number(texture.CLOVER_BLOOM),
        "CLOVER_MEAN": glsl_number(texture.clover_mean()),
        "FLOWER_GREEN": glsl_number(texture.FLOWER_GREEN),
        "RIPE": glsl_number(texture.RIPE),
        "PEBBLE_GAP": glsl_number(texture.PEBBLE_GAP),
        "PEBBLE_SHARE": glsl_number(texture.PEBBLE_SHARE),
        "PEBBLE_MEAN": glsl_number(texture.pebble_mean()),
        "RIPPLE_BOX": f"vec2({', '.join(glsl_number(v) for v in texture.RIPPLE_BOX)})",
        "RIPPLE_SHARE": glsl_number(texture.RIPPLE_SHARE),
        "RIPPLE_CREST": glsl_number(texture.RIPPLE_CREST),
        "RIPPLE_MEAN": glsl_number(texture.ripple_mean()),
    }


def fill_names(source: str, names: dict[str, str]) -> str:
    source = source.replace("@NOISE@", NOISE).replace("@HEX@", HEX)
    source = source.replace("@RASTER@", RASTER).replace("@TEXTURE@", TEXTURE)
    source = source.replace("@SUN@", SUN).replace("@NATURAL@", NATURAL)
    source = source.replace("@FIELDS@", FIELDS).replace("@STREAM@", STREAM)
    source = source.replace("@GROVES@", GROVES)
    source = source.replace("@ROADS@", ROADS).replace("@TERRACE@", TERRACE)
    source = source.replace("@MEADOW@", MEADOW).replace("@MEADOW_DETAIL@", MEADOW_DETAIL)
    if TEXTURE in source:
        names = _texture_names() | names
    for name, value in (names | {"MASK": str(TABLE_SIZE - 1)}).items():
        source = source.replace(f"@{name}@", value)
    assert "@" not in source
    return source
