"""The GLSL the ground shader is built from, and the sources of its programs with the numbers of
railroads.ui.pixel.ground written into them (fragment_source and the rest), so the graphics card
draws the ground as the CPU does."""

import math

import numpy as np

from railroads.sim.constructions import CELL_SPACE, BuildingKind
from railroads.sim.tilemap import Deposit
from railroads.ui import building_spots
from railroads.ui.biomes import Biome
from railroads.ui.building_spots import farmstead_turn, field_middle
from railroads.ui.iso_camera import TILT
from railroads.ui.pixel import ground as cpu
from railroads.ui.pixel import ground_palette as palette
from railroads.ui.pixel import ground_texture as texture
from railroads.ui.pixel import relief, road_paint, road_surfaces, streams
from railroads.ui.pixel.noise import TABLE_SIZE
from railroads.ui.pixel.relief import LIGHT
from railroads.ui.pixel.sheet import FINE

# The woods are worked out this many art pixels round a chunk, as far as anything in it looks for
# them: the crowns and shadows of trees standing there, and where crowns reach.
WOODS_MARGIN = 16


# How far from a chunk the trees whose shade, and the middles of the cells whose fields, can reach
# into it lie, in art pixels.
TREE_SHADE_REACH = 12


PLOT_REACH = 32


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


# Each screen pixel of the map tinted by the cell it shows (cells' colours in `tints`): the map
# point under it where the map is flat (`flat`), or in pixel art the ground raised up to it, as
# RAISE finds it.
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
    if (cell.x < 0 || cell.y < 0 || cell.x >= cells_size.x || cell.y >= cells_size.y) {
        colour = vec4(0.0);
        return;
    }
    colour = texelFetch(tints, cell, 0);
}
"""


# The raised ground of each art pixel from the rasters of railroads.ui.pixel.relief.Elevation, as
# Elevation._rise works it out: how many metres it rises above its valley, how mountainous and
# how hilly it is, and the valley floor's height.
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
    if (m > 0.0 || h > 0.0 || terrace.x > 0.0) {
        rise = clamp(m + h, 0.0, 1.0) * max(here.x - here.y, 0.0) * 0.5;
        if (m > 0.0) {
            rise += pow(m, 1.6) * (@MOUNTAIN_FLOOR@ + @MOUNTAIN_RIDGES@ * ridges(p));
        }
        float rolls = h * (1.0 - m) * @HILL_ROLL@;
        if (rolls != 0.0) {
            rise += rolls * (0.6 * @N_9_4@ + 0.4 * @N_35_5@);
        }
        rise = mix(rise, terrace.y, terrace.x);
        rise = rise * (1.0 - bed.y) + bed.z;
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
    float lit = clamp(1.0 + 1.3 * (s - @LIGHT_Z@), 0.55, 1.3);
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
@NOISE@
@HEX@
@TERRACE@
const vec3 RAMPS[@RAMP_COUNT@] = vec3[@RAMP_COUNT@](@RAMPS@);
const float BAYER[16] = float[16](@BAYER@);
const int TUFT_ROWS[6] = int[6](@TUFT_ROWS@);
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
vec2 wound(vec2 q) {
    float wx = q.x + @WARP@ * 2.0 * (@W_7_211@ - 0.5) + @WARP_FINE@ * 2.0 * (@W_2_213@ - 0.5);
    float wy = q.y + @WARP@ * 2.0 * (@W_7_212@ - 0.5) + @WARP_FINE@ * 2.0 * (@W_2_214@ - 0.5);
    wx += @WARP_BROAD@ * 2.0 * (@W_18_215@ - 0.5);
    wy += @WARP_BROAD@ * 2.0 * (@W_18_216@ - 0.5);
    return vec2(wx, wy);
}

vec3 ramp(float t, vec3 c0, vec3 c1, vec3 c2) {
    t = clamp(t, 0.0, 1.0);
    return t < 0.5 ? mix(c0, c1, t * 2.0) : mix(c1, c2, (t - 0.5) * 2.0);
}

vec3 grass(vec2 p, int ix, int iy, float lit, int kind_of_grass) {
    vec3 s0, s1, s2, t0, t1, t2, b0, b1, b2;
    if (kind_of_grass == 0) {
        @MEADOW_RAMPS@
    } else if (kind_of_grass == 1) {
        @SAVANNA_RAMPS@
    } else if (kind_of_grass == 2) {
        @TUNDRA_RAMPS@
    } else if (kind_of_grass == 3) {
        @DESERT_RAMPS@
    } else if (kind_of_grass == 4) {
        @TAIGA_RAMPS@
    } else {
        @JUNGLE_RAMPS@
    }
    float kind = @N_55_81@ + 0.25 * (@N_15_85@ - 0.5);
    float t = 0.5 + 0.36 * (@N_24_41@ - 0.5) + 0.14 * (@N_4_42@ - 0.5) + lit / 3.0;
    float rough = clamp((kind - 0.55) * 3.5, 0.0, 1.0);
    float dry = clamp((@N_45_82@ - 0.74) * 3.5, 0.0, 1.0) * (1.0 - rough);
    float pasture = 1.0 - rough - dry;
    vec3 rgb = ramp(t, s0, s1, s2) * pasture + ramp(t, t0, t1, t2) * rough
        + ramp(t, b0, b1, b2) * dry;
    bool even = fmod(iy, 2) == 0;
    float blade = (even && hash(ix, fdiv(iy, 2), 83) > 0.72) ? 1.0 : 0.0;
    float tip = (!even && hash(ix, fdiv(iy + 1, 2), 83) > 0.72) ? 1.0 : 0.0;
    rgb *= 1.0 - 0.14 * rough * blade + 0.1 * rough * tip;
    rgb += (hash(ix, iy, 84) - 0.5) * 8.0 + (@N_03_86@ - 0.5) * 10.0;
    return rgb;
}

bool water_at(ivec2 art) {
    return is_water(cell_info(cell_at(plane(art))).r);
}

bool land_at(ivec2 art) {
    return !water_at(art);
}

float dune_height(vec2 q) {
    vec2 s = vec2(q.x + 0.3 * @D_8_311@, q.y);
    float n = 1.0 - abs(2.0 * @D_45_312@ - 1.0);
    return n * n + 0.3 * @D_15_313@;
}

float dunes(vec2 p) {
    float e = @DUNE_STEP@;
    float here = dune_height(p);
    float gx = (dune_height(vec2(p.x + e, p.y)) - here) / e;
    float gy = (dune_height(vec2(p.x, p.y + e)) - here) / e;
    return -(gx * @LIGHT_X@ + gy * @LIGHT_Y@) * @DUNE_LIGHT@;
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
    bool water = is_water(biome);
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
    float value = 1.45 + 1.6 * (@N_24_41@ - 0.5) + 0.8 * (@N_75_42@ - 0.5);
    value += 0.45 * (@N_22_43@ - 0.5) + 0.45 * BAYER[fmod(iy, 4) * 4 + fmod(ix, 4)];
    value += lit + @HILL_LIFT@ * float(info.b & 1u);
    int shade = int(clamp(roundEven(value), 0.0, 3.0));
    vec3 rgb = RAMPS[int(biome) * 4 + shade];
    if (water) {
        rgb = water_colour(p, ix, iy, around.g);
    } else if (in_set(biome, @MEADOWS@u)) {
        rgb = grass(p, ix, iy, lit, 0);
    } else if (biome == @SAVANNA@u) {
        rgb = grass(p, ix, iy, lit, 1);
    } else if (biome == @TUNDRA@u) {
        rgb = grass(p, ix, iy, lit, 2);
    } else if (biome == @DESERT@u) {
        rgb = grass(p, ix, iy, lit + dunes(p), 3);
    } else if (biome == @TAIGA@u) {
        rgb = grass(p, ix, iy, lit, 4);
    } else if (biome == @JUNGLE@u) {
        rgb = grass(p, ix, iy, lit, 5);
    } else if (in_set(biome, @GRASSY@u)) {
        bool tuft = hash(fdiv(ix, 6), fdiv(iy, 6), 51) > @TUFT_ABOVE@
            && ((TUFT_ROWS[fmod(iy, 6)] >> fmod(ix, 6)) & 1) != 0;
        if (tuft) {
            rgb = RAMPS[int(biome) * 4 + max(shade - 1, 0)] * 0.92;
        }
    }
    if (!water) {
        rgb *= natural(p, around);
        float gap = stream_gap(p, cell, info.b >> 2u);
        if (gap < @STREAM_BANK_WIDTH@) rgb *= @STREAM_BANK@;
        if (gap < @STREAM_HALF_WIDTH@) {
            rgb = (water_colour(p, ix, iy, around.g) + @STREAM_WATER@) * 0.5;
        }
    }
    rgb = shore(rgb, art, water);
    uint deposit = info.g;
    if (!water && deposit > 0u && deposit != @GARRISON@u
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
    vec4 raised = texelFetch(relief, art - relief_origin, 0);
    if (raised.y > 0.0 || raised.z > 0.0) {
        rgb = raised_colour(rgb, raised, art, p, rocky);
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
@TEXTURE@
void main() {
    vec2 p = (gl_FragCoord.xy - origin) / scale;
    if (blend == 0) {
        colour = texelFetch(art, ivec2(floor(p)) - art_origin, 0);
        if (premultiply == 1) colour.rgb *= colour.a;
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


# Which art pixels woods cover, as Ground._wooded and Ground.canopy work it out: land where the
# woods' share of the cells round it, frayed by noise, is over half, but for the clearings round
# logging camps and bare mountainsides; then how deeply trees shade the grass there
# (Ground._tree_shade) and whether the art pixel lies on the map.
WOODS = """out vec4 colour;
uniform ivec2 art_origin;
uniform mat2 to_plane;
uniform vec2 projection_origin;
uniform ivec2 cells_size;
uniform highp usampler2D cells;
uniform highp sampler2D woods;
uniform highp sampler2D heights;
uniform highp sampler2D trees;
uniform int tree_count;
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
        float edge = @N_55_61@ * 0.55 + @N_16_62@ * 0.3;
        wooded = share + (edge - 0.42) * 0.9 > 0.5;
    }
    for (int i = 0; i < mill_count && wooded; i++) {
        vec4 mill = texelFetch(mills, ivec2(i, 0), 0);
        vec2 off = (vec2(art) + 0.5 - mill.xy) / vec2(mill.z, mill.z * @CLEARING_DEPTH@);
        float bays = (@N_BAYS@ - 0.5) * @CLEARING_WOBBLE@;
        float fray = table_hash(art.x, art.y, int(mill.w)) * @CLEARING_FRAY@;
        if (length(off) + bays + fray < 1.0) wooded = false;
    }
    if (wooded) {
        vec4 here = blended(heights, p, @STEPS@);
        float m = max(clamp(here.z * @MOUNTAIN_GAIN@ - @MOUNTAIN_FROM@, 0.0, 1.0),
                      clamp(here.w * @PEAK_GAIN@ - @PEAK_FROM@, 0.0, 1.0));
        wooded = m < @BARE_ABOVE@;
    }
    float shade = 0.0;
    uint biome = texelFetch(cells, held(cell), 0).r;
    if (inside && ((@GRASS@u >> biome) & 1u) != 0u) {
        for (int i = 0; i < tree_count; i++) {
            vec2 d = vec2(art) - floor(texelFetch(trees, ivec2(i, 0), 0).xy);
            if (d.x >= -6.0 && d.x <= 10.0 && d.y >= -4.0 && d.y <= 4.0) {
                vec2 e = (d - vec2(2.0, 1.0)) / vec2(@SHADE_X@, @SHADE_Y@);
                shade = max(shade, clamp(1.2 - e.x * e.x - e.y * e.y, 0.0, 1.0));
            }
        }
    }
    colour = vec4(wooded ? 1.0 : 0.0, @TREE_SHADE@ * shade, inside ? 1.0 : 0.0, 0.0);
}
"""


# Round the woods: which art pixels their crowns may reach over (`near`: up to OVERHANG art
# pixels round them and OVERHANG + 3 below, finer than an art pixel to a pixel, as _spread finds
# them; just the woods otherwise), and how much of the three by three round each the woods cover.
EDGES = """out vec4 colour;
uniform int fine;
uniform highp sampler2D wooded;

float woods(ivec2 at) {
    ivec2 size = textureSize(wooded, 0);
    if (any(lessThan(at, ivec2(0))) || any(greaterThanEqual(at, size))) return 0.0;
    return texelFetch(wooded, at, 0).r;
}

void main() {
    ivec2 at = ivec2(floor(gl_FragCoord.xy));
    float near = woods(at);
    if (fine == 1) {
        for (int ox = -@OVERHANG@; ox <= @OVERHANG@ && near < 0.5; ox++) {
            int side = abs(ox);
            for (int oy = side - @BELOW@; oy <= @OVERHANG@ - side; oy++) {
                if (woods(at + ivec2(ox, oy)) > 0.5) {
                    near = 1.0;
                    break;
                }
            }
        }
    }
    float around = 0.0;
    for (int dy = -1; dy <= 1; dy++) {
        for (int dx = -1; dx <= 1; dx++) around += woods(at + ivec2(dx, dy));
    }
    colour = vec4(near, around / 9.0, 0.0, 0.0);
}
"""


# Groves (Ground._plant), which the woods' pass leaves out and the chunk's texture lays
# finely (DRESS): their tables, and the grove at plane point `p`, art point `q`.
GROVES = """const vec3 GROVE_GROUND[@GROVE_COUNT@] = vec3[@GROVE_COUNT@](@GROVE_GROUND@);
const vec3 GROVE_TREE[@GROVE_COUNT@] = vec3[@GROVE_COUNT@](@GROVE_TREE@);
const vec3 GROVE_FRUIT[@FRUIT_COUNT@] = vec3[@FRUIT_COUNT@](@GROVE_FRUIT@);
const int GROVE_FRUIT_FROM[@GROVE_COUNT@] = int[@GROVE_COUNT@](@GROVE_FRUIT_FROM@);
const int GROVE_FRUITS[@GROVE_COUNT@] = int[@GROVE_COUNT@](@GROVE_FRUITS@);
const float GROVE_ROWS[@GROVE_COUNT@] = float[@GROVE_COUNT@](@GROVE_ROWS@);
const float GROVE_CROWN[@GROVE_COUNT@] = float[@GROVE_COUNT@](@GROVE_CROWN@);
const bool GROVE_HEDGE[@GROVE_COUNT@] = bool[@GROVE_COUNT@](@GROVE_HEDGE@);
const vec2 ROW_WAYS[2] = vec2[2](@ROW_WAYS@);
const vec2 FARM_WAYS[@EDGES@] = vec2[@EDGES@](@FARM_WAYS@);


// A grove of trees in rows (Ground._plant), with how fully it covers the ground.
vec4 plant(vec2 p, vec2 q, ivec2 pixel, vec4 at, int grove, float fade) {
    vec2 along = ROW_WAYS[0], across = vec2(-ROW_WAYS[0].y, ROW_WAYS[0].x);
    vec2 off = p - at.zw;
    vec2 uv = vec2(dot(off, along), dot(off, across)) * GROVE_ROWS[grove] + 0.5;
    vec2 cell = uv - roundEven(uv);
    if (GROVE_HEDGE[grove]) cell.x = 0.0;
    vec2 d = cell.x * along + cell.y * across;
    vec2 spot = (roundEven(uv) - 0.5) / GROVE_ROWS[grove];
    vec2 tree = spot.x * along + spot.y * across;
    vec2 way = FARM_WAYS[(int(at.x) * 7 + int(at.y) * 13) % @EDGES@];
    bool planted = dot(tree, way) <= @HEADLAND_FROM@ - GROVE_CROWN[grove] / GROVE_ROWS[grove];
    float crown = planted ? GROVE_CROWN[grove] : -1.0;
    float grain = 1.0 + 0.12 * (table_hash(pixel.x, pixel.y, 23) - 0.5);
    vec3 colour = GROVE_GROUND[grove] * grain;
    float cover = fade * @GROVE_FLOOR@;
    if (length(d - vec2(0.12, 0.1)) < crown) {
        colour = @SHADOW_COLOUR@;
        cover = fade * @GROVE_SHADOW@;
    }
    if (length(d) < crown) {
        float lit = clamp(0.82 + 0.3 * (-(d.x + d.y) / max(crown, 1e-6)), 0.62, 1.22);
        colour = clamp(GROVE_TREE[grove] * (lit * grain), 0.0, 255.0);
        cover = min(fade * 3.0, 1.0);
        if (GROVE_HEDGE[grove]) {
            float top = 1.0 - smoothstep(-0.35, 0.1, d.y / max(crown, 1e-6));
            vec3 flush = GROVE_FRUIT[GROVE_FRUIT_FROM[grove]];
            colour = mix(colour, flush * grain, top * (0.35 + 0.4 * @N_FLUSH@));
        } else if (table_hash(pixel.x, pixel.y, 21) > 0.82) {
            int pick = int(table_hash(pixel.x, pixel.y, 22) * float(GROVE_FRUITS[grove]));
            colour = GROVE_FRUIT[GROVE_FRUIT_FROM[grove] + pick];
        }
    }
    return vec4(colour, cover);
}

"""


# Fields, groves and the ground round buildings, as Ground.fields and Ground.yards paint them,
# `k` pixels to an art pixel: the plots near the chunk in `plots`, a column each holding its cell
# (row, column), the cell's middle on the plane, which way it faces, how wide it spreads and its
# kind (its place in FIELD_KINDS); the buildings in `yards`, where each stands in the picture,
# how far its yard reaches and which kind of yard it is.
# Crops sown in rows (Ground._sow), which DRESS works out at every pixel of a chunk so their rows
# stay sharp however far a close view blows the chunk up: their tables and `sow`.
SOWING = """const vec3 CROP_PLANT[@CROP_COUNT@] = vec3[@CROP_COUNT@](@CROP_PLANT@);
const vec3 CROP_SOIL[@CROP_COUNT@] = vec3[@CROP_COUNT@](@CROP_SOIL@);
const vec2 FIELD_MIDDLES[@EDGES@] = vec2[@EDGES@](@FIELD_MIDDLES@);
const vec3 CROP_CIRCLES[@CIRCLE_COUNT@] = vec3[@CIRCLE_COUNT@](@CROP_CIRCLES@);
const vec3 CROP_PATHS[@PATH_COUNT@] = vec3[@PATH_COUNT@](@CROP_PATHS@);

const int CROP_LOOK[@CROP_COUNT@] = int[@CROP_COUNT@](@CROP_LOOK@);
const float PI = 3.141592653589793;

// How far `p` lies from the segment from `a` to `b`, and how far along it the nearest point is.
float to_segment(vec2 p, vec2 a, vec2 b, out float t) {
    vec2 d = b - a;
    t = clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0);
    return length(p - a - t * d);
}

// Round masses of leaves along a row (ground._masses): `per` to a stripe's length, `size` across
// or more, around `centre` across the row, `seed` telling apart rows of them sharing a stripe:
// how fully they cover the point, how it is shaded, and the random number of the mass on it.
vec3 masses(float fu, float line, float w, float per, float round_, float ruffle, float size,
            float centre, int seed) {
    float lump = w * per;
    float cover = 0.0, shaded = 0.0, tone = 0.0;
    int row = int(line) * 3 + seed;
    for (int dc = -1; dc <= 1; dc++) {
        int cell = int(floor(lump)) + dc;
        float cx = float(cell) + 0.5 + 0.35 * (table_hash(cell, row, 88) - 0.5);
        float cy = centre + 0.12 * (table_hash(cell, row, 89) - 0.5);
        float r = size * (1.0 + 0.4 * table_hash(cell, row, 90));
        vec2 d = vec2((lump - cx) / per * round_, fu - cy);
        float c = 1.0 - smoothstep(r - 0.03, r + 0.03, length(d) + ruffle);
        if (c > cover) {
            shaded = clamp(0.5 + (d.x + d.y) / (2.0 * r), 0.0, 1.0);
            tone = table_hash(cell, row, 94);
            cover = c;
        }
    }
    return vec3(cover, shaded, tone);
}

// A crop in rows at plane point `p` and picture point `q`, `fu` across its row `line` and `w`
// stripes along it, at screen pixel `pixel` (ground.crop_look).
vec3 crop_look(vec2 p, vec2 q, float fu, float line, float w, ivec2 pixel, float grain, int crop) {
    vec3 plant = CROP_PLANT[crop], soil = CROP_SOIL[crop];
    int look = CROP_LOOK[crop];
    float ruffle = @N_RUFFLE@ * 0.06;
    float furrow = (1.0 - smoothstep(0.0, 0.2, fu)) + smoothstep(0.85, 1.0, fu);
    if (look == 0) {
        vec3 colour = soil * ((0.7 + 0.4 * cos((fu - 0.5) * PI)) * (1.0 + 0.1 * grain));
        vec3 m = masses(fu, line, w, @FIELD_CLUMPS@, @CLUMP_ROUND@, ruffle, 0.26, 0.45, 0);
        colour = mix(colour, plant * ((1.25 - 0.55 * m.y) * (1.0 + 0.16 * grain)), m.x);
        if (m.x > 0.6 && m.y < 0.6 && table_hash(pixel.x / 2, pixel.y / 2, 96) > 0.93) {
            colour = table_hash(pixel.x, pixel.y, 97) > 0.5 ? @FLOWER_WHITE@ : @FLOWER_LILAC@;
        }
        return colour;
    }
    if (look == 1) {
        vec3 colour = mix(soil * (1.0 + 0.12 * grain), @SOIL_DARK@, 0.55 * furrow);
        vec3 best = vec3(0.0);
        for (int k = 0; k < 3; k++) {
            vec3 m = masses(fu, line, w, 14.0, 2.0, 0.0, 0.13, 0.32 + 0.18 * float(k), k);
            if (m.x > best.x) best = m;
        }
        vec3 leaf = mix(plant, @SOY_YELLOW@, smoothstep(0.6, 0.95, best.z) * 0.85);
        leaf *= (1.25 - 0.55 * best.y) * (1.0 + 0.1 * grain);
        return mix(colour, leaf, best.x);
    }
    if (look == 2) {
        float sky = smoothstep(0.35, 0.85, @N_SKY@);
        vec3 colour = mix(soil, @PADDY_SKY@, sky * 0.75) * (1.0 + 0.04 * grain);
        vec2 g = q * @RICE_TUFTS@;
        float cover = 0.0, tip = 0.0, mirrored = 0.0;
        for (int dy = 0; dy <= 1; dy++) {
            int cy = int(floor(g.y)) + dy, cx = int(floor(g.x));
            float hx = table_hash(cx, cy, 92);
            vec2 l = g - vec2(float(cx) + 0.5 + (hx - 0.5) * 0.15, float(cy) + 0.75);
            for (int k = 0; k < 4; k++) {
                float t = (float(k) - 1.5) / 1.5;
                float tall = 0.55 + 0.25 * table_hash(cx * 4 + k, cy, 93);
                float along;
                float d = to_segment(l, vec2(0.04 * t, 0.0), vec2(0.16 * t, -tall), along);
                float c = 1.0 - smoothstep(0.05, 0.1, d);
                if (c > cover) {
                    tip = along;
                    cover = c;
                }
                float under;
                float dr = to_segment(l, vec2(0.04 * t, 0.0), vec2(0.12 * t, 0.3), under);
                mirrored = max(mirrored, 1.0 - smoothstep(0.04, 0.08, dr));
            }
        }
        colour = mix(colour, mix(colour, plant * 0.5, 0.5), mirrored * (1.0 - cover));
        vec3 leaf = mix(plant * 0.62, mix(plant, @RICE_TIP@, 0.2), tip) * (1.0 + 0.1 * grain);
        colour = mix(colour, leaf, cover);
        if (mod(line, 3.0) == 0.0 && fu < 0.06) colour = @PADDY_BUND@ * (1.0 + 0.15 * grain);
        return colour;
    }
    if (look == 3) {
        vec3 colour = mix(soil, @FLAX_STEM@, @N_STEMS@ * 0.6) * (1.0 + 0.1 * grain);
        float streak = table_hash(int(floor(q.x * 13.0)), int(floor(q.y * 5.6)), 99);
        colour *= 0.94 + 0.12 * streak;
        vec2 g = q * vec2(@FLAX_FLOWERS@, 2.0 * @FLAX_FLOWERS@);
        ivec2 c = ivec2(floor(g));
        float h = table_hash(c.x, c.y, 100);
        float j = table_hash(c.x, c.y, 101) * 0.4 - 0.2;
        float d = length(vec2(g.x - float(c.x) - 0.5 - j, (g.y - float(c.y) - 0.5) * 0.7));
        if (h > 0.4 && d < 0.3) {
            vec3 petal = h > 0.96 ? @FLOWER_WHITE@ : plant;
            colour = petal * (1.1 - 0.5 * clamp(d * 2.0, 0.0, 1.0));
        }
        return mix(colour, colour * 0.78, 1.0 - smoothstep(0.0, 0.06, fu));
    }
    if (look == 4) {
        vec3 colour = mix(soil * (1.0 + 0.12 * grain), @SOIL_DARK@, 0.5 * furrow);
        vec3 m = masses(fu, line, w, @FIELD_CLUMPS@, @CLUMP_ROUND@, ruffle, 0.3, 0.5, 0);
        colour = mix(colour, plant * ((1.2 - 0.5 * m.y) * (1.0 + 0.14 * grain)), m.x);
        vec2 g = q * vec2(@COTTON_BOLLS@, 2.0 * @COTTON_BOLLS@);
        ivec2 c = ivec2(floor(g));
        float h = table_hash(c.x, c.y, 101);
        float j = table_hash(c.x, c.y, 102) * 0.3 - 0.15;
        vec2 d = vec2(g.x - float(c.x) - 0.5 - j, (g.y - float(c.y) - 0.5) * 0.8);
        if (h > 0.5 && length(d) < 0.3 && m.x > 0.4) {
            colour = @COTTON_BOLL@ * (1.08 - 0.5 * clamp((d.x + d.y) / 0.6 + 0.5, 0.0, 1.0));
        }
        return colour;
    }
    vec3 colour = mix(soil, plant, (1.0 - smoothstep(0.2, 0.95, fu)) * 0.85);
    for (int side = 0; side < 2; side++) {
        float a = fu + line + (side == 0 ? 1.5 : -1.5) * w;
        float k = floor(a * 6.0);
        float off = table_hash(int(k), int(line), 102 + side);
        if (abs(fract(a * 6.0 + off) - 0.5) < 0.12) colour *= 1.1 + 0.15 * (off - 0.5);
    }
    colour *= 1.0 + 0.1 * grain;
    vec3 stalk = mod(floor(w * 40.0), 2.0) == 0.0 ? @CANE_STALK@ : soil * 0.7;
    return mix(colour, stalk, 1.0 - smoothstep(0.0, 0.12, fu));
}

// Tall rows of maize (railroads.ui.pixel.ground.maize).
vec3 maize(float fu, float line, float w, ivec2 pixel, bool facing) {
    float plants = w * @MAIZE_PLANTS@;
    float plant = floor(plants);
    float bulge = 2.0 * (plants - plant) - 1.0;
    float crown = 0.16 * (1.0 - bulge * bulge) + 0.08 * (table_hash(int(plant), int(line), 85) - 0.5);
    float fleck = table_hash(pixel.x, pixel.y, 84);
    vec3 leaf = @MAIZE_LEAF@, shade = @MAIZE_SHADE@, gold = @MAIZE_TOP@;
    vec3 colour;
    bool top, crease;
    float sun, top_end = 0.0;
    if (facing) {
        top_end = 0.5 + crown;
        top = fu < top_end;
        crease = fu > 0.9;
        float down = clamp((fu - top_end) / max(0.9 - top_end, 0.05), 0.0, 1.0);
        colour = leaf + (shade - leaf) * down;
        sun = 1.1 - 0.2 * clamp(fu / top_end, 0.0, 1.0);
    } else {
        top = fu >= 0.14 && fu < 0.64 + 0.5 * crown;
        crease = fu > 0.86;
        colour = fu < 0.14 ? (leaf + gold) / 2.0 : shade;
        sun = 1.12 - 0.24 * clamp((fu - 0.14) / 0.5, 0.0, 1.0);
    }
    bool side = !top && !crease;
    if (crease) colour = @MAIZE_CREASE@;
    if (top) {
        colour = gold * sun;
        if (fleck > 0.58) colour = @MAIZE_TASSEL@;
        if (fleck < 0.12) colour = (leaf + gold) / 2.0;
    }
    if (side && fleck > 0.84) colour = leaf * 1.35;
    if (facing && side && fu < top_end + 0.14 && table_hash(pixel.x, pixel.y, 87) > 0.5) {
        colour = (leaf + gold) * 0.55;
    }
    if (side && table_hash(pixel.x, pixel.y, 86) > 0.97) colour = @MAIZE_HUSK@;
    return colour;
}

// How flattened stalks lie at (`t`, `side`) from the middle they swirl round (ground._swirl).
float swirl(float t, float side) {
    float turn = t == 0.0 && side == 0.0 ? 0.0 : atan(side, t);
    return 0.5 + 0.5 * sin(turn * @SWIRL_SPOKES@ + length(vec2(t, side)) * @SWIRL_TWIST@);
}

// Which way the path through a farm's crop circles runs (ground.circles_path).
vec2 circles_path(int row, int col, vec2 middle) {
    vec2 across = vec2(-middle.y, middle.x) / length(middle);
    float turn = (table_hash(row, col, @EGG_PATH_SEED@) - 0.5) * 2.0 * @CIRCLES_TURN@;
    float c = cos(turn), s = sin(turn);
    return vec2(across.x * c - across.y * s, across.x * s + across.y * c);
}

// Whether crop circles flatten the wheat at `d` from a field's middle, and how its stalks lie
// there (ground.crop_circles).
vec2 crop_circles(vec2 d, vec2 path) {
    float along = dot(d, path);
    float side = d.y * path.x - d.x * path.y;
    for (int i = 0; i < @CIRCLE_COUNT@; i++) {
        vec3 circle = CROP_CIRCLES[i];
        float t = along - circle.x;
        float r = length(vec2(t, side));
        if (r >= circle.y && r < circle.z) return vec2(1.0, swirl(t, side));
    }
    for (int i = 0; i < @PATH_COUNT@; i++) {
        vec3 way = CROP_PATHS[i];
        if (abs(side) < way.z && along >= way.x && along <= way.y) {
            return vec2(1.0, 0.5 + 0.5 * sin(side * @COMBED@));
        }
    }
    return vec2(0.0);
}

// Wheat flattened into crop circles (ground._flatten_circles).
vec3 flatten_circles(vec3 sown, vec2 d, vec2 path) {
    vec2 pressed = crop_circles(d, path);
    if (pressed.x == 0.0) return sown;
    bool lit = crop_circles(d + @TOWARDS_LIGHT@ * @FLAT_SHADOW@, path).x > 0.0;
    return @FLAT_WHEAT@ * ((0.86 + 0.2 * pressed.y) * (lit ? 1.0 : 0.76));
}

// Maize pressed flat in a disc under a flying saucer (ground._press_maize).
vec3 press_maize(vec3 sown, vec2 d, float w) {
    float ahead = length(d + vec2(0.0, @MAIZE_HIGH@));
    bool inside = length(d) < @SAUCER_CIRCLE@, seen = ahead < @SAUCER_CIRCLE@;
    if (inside && seen) {
        bool lit = length(d + @TOWARDS_LIGHT@ * @MAIZE_HIGH@) < @SAUCER_CIRCLE@;
        return @FLAT_MAIZE@ * ((0.76 + 0.4 * swirl(d.x, d.y)) * (lit ? 1.0 : 0.7));
    }
    if (!inside && seen) {
        float up = clamp((ahead - (@SAUCER_CIRCLE@ - @MAIZE_HIGH@)) / @MAIZE_HIGH@, 0.0, 1.0);
        float stalks = 0.85 + 0.3 * mod(floor(w * @MAIZE_PLANTS@ * 2.0), 2.0);
        return @MAIZE_LEAF@ * ((0.5 + 0.55 * up) * stalks);
    }
    return sown;
}

// A field of crops in rows (Ground._sow): wheat on a farm (`crop` below 0), or another crop;
// one wheat or maize field in EASTER_EGG_ODDS holds its surprise in its open middle.
vec3 sow(vec2 p, vec2 q, ivec2 pixel, vec4 at, int crop) {
    int pick = int(at.x) * 7 + int(at.y) * 13;
    vec2 off = p - at.zw;
    vec2 along = ROW_WAYS[pick % 2];
    float u = dot(off, vec2(-along.y, along.x)) * @FIELD_STRIPES@;
    float w = dot(off, along) * @FIELD_STRIPES@;
    float grain = table_hash(pixel.x, pixel.y, 71) - 0.5;
    float line = floor(u);
    float fu = u - line;
    vec3 sown;
    if (crop < 0) {
        vec3 base = mod(line, 2.0) == 0.0 ? @WHEAT@ : @WHEAT_DARK@;
        sown = mix(base, @WHEAT_LIGHT@, 0.9 * (1.0 - smoothstep(0.0, 0.35, fu)));
        sown = mix(sown, @WHEAT_DARK@ * 0.8, smoothstep(0.75, 1.0, fu));
        float stalks = table_hash(int(floor(w * 40.0)), int(line), 73) - 0.5;
        sown *= 1.0 + 0.1 * stalks + 0.1 * grain;
        if (table_hash(pixel.x, pixel.y, 72) > 0.8 && fu > 0.25 && fu < 0.8) {
            sown = mix(sown, @WHEAT_EARS@, 0.6);
        }
    } else if (crop == @MAIZE@) {
        sown = maize(fu, line, w, pixel, true) * (1.0 + 0.12 * grain);
    } else {
        sown = crop_look(p, q, fu, line, w, pixel, grain, crop);
    }
    int row = int(at.x), col = int(at.y);
    if ((crop < 0 || crop == @MAIZE@) && table_hash(row, col, @EGG_SEED@) > @EGG_FROM@) {
        vec2 middle = FIELD_MIDDLES[pick % @EDGES@];
        vec2 d = off - middle;
        sown = crop < 0 ? flatten_circles(sown, d, circles_path(row, col, middle))
                        : press_maize(sown, d, w);
    }
    float grey = (sown.r + sown.g + sown.b) / 3.0;
    return grey + (sown - grey) * @FIELD_SATURATION@;
}
"""


# The dirt tracks, the kerbs and pavements of streets and the asphalt of towns as
# railroads.ui.pixel.road_paint works them out: how far a plane point lies from a road in `roads`
# (a row of where each starts and ends, and a row of its surface and whether roads meet it at
# either end), and the colour and cover of the track, kerb, pavement or asphalt there, `pixels`
# pixels to an art pixel; in metres on the plane, `m`.
ROADS = """vec4 road_from(vec2 p, int i) {
    vec4 road = texelFetch(roads, ivec2(i, 0), 0);
    vec2 a = road.xy, d = road.zw - road.xy;
    float length_ = length(d);
    float t = clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0);
    vec2 off = p - a;
    return vec4(length(off - t * d), (off.x * d.y - off.y * d.x) / length_, t * length_, length_);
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

vec4 street_at(vec2 p, vec4 near, vec2 feet) {
    float out_ = near.x * @ROAD_METRES@;
    vec3 colour = kerbed(@STREET_SETTS@, out_, near.z * @ROAD_METRES@, near.y * @ROAD_METRES@, feet);
    float from_kerb = clamp((out_ - @KERB@) / feet.x + 0.5, 0.0, 1.0);
    return vec4(colour, paved_cover(p, near.x) * from_kerb);
}

// The colour (0 to 255) of the track, a street's kerb and pavement or the asphalt at plane
// point `p`, `near` it as road_from finds it, and how fully it covers what lies under it.
vec4 fine_road(vec2 p, vec4 near, int i, float pixels) {
    vec2 m = p * @ROAD_METRES@;
    vec4 about = texelFetch(roads, ivec2(i, 1), 0);
    if (int(about.x) == @DIRT@) return track_at(p, m, near.x, near.y);
    vec4 road = texelFetch(roads, ivec2(i, 0), 0);
    vec2 u = normalize(road.zw - road.xy);
    vec2 n = vec2(-u.y, u.x);
    vec2 feet = vec2(
        abs(dot(n, to_plane[0])) + abs(dot(n, to_plane[1])),
        abs(dot(u, to_plane[0])) + abs(dot(u, to_plane[1]))
    ) / pixels * @ROAD_METRES@;
    if (int(about.x) == @STREET@) return street_at(p, near, feet);
    float metres = near.z * @ROAD_METRES@;
    float clear = @ASPHALT_HALF@ * @ROAD_METRES@ + 1.0;
    bool dashed = mod(metres, @DASH_EVERY@) < @DASH@
        && (about.y < 0.5 || metres > clear)
        && (about.z < 0.5 || metres < near.w * @ROAD_METRES@ - clear);
    return asphalt_at(p, m, near, feet, dashed);
}
"""

FIELDS = """@STREAM@
@ROADS@
@GROVES@
const vec3 YARD_COLOURS[@YARD_COUNT@] = vec3[@YARD_COUNT@](@YARD_COLOURS@);

bool in_plot(vec2 p, vec4 at, vec4 shape) {
    if (clamp(cell_at(p), ivec2(0), cells_size - 1) != ivec2(int(at.y), int(at.x))) return false;
    vec2 off = p - at.zw;
    if (int(shape.w) < @GROVES_FROM@
        && dot(off, FARM_WAYS[(int(at.x) * 7 + int(at.y) * 13) % @EDGES@]) > @HEADLAND_FROM@) {
        return false;
    }
    return shape.x * off.x + shape.y * off.y >= shape.z * length(off);
}

// How fully a plot covers the ground at `texel`, from 0 at its frayed edge to 1 FIELD_FEATHER
// art pixels in (Ground._feathered): how many rings of pixels round it lie in the plot too.
float feathered(ivec2 texel, vec4 at, vec4 shape, vec2 p) {
    int most = @FIELD_FEATHER@ * k;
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
    float fray = (@N_FRAY@ - 0.5) * @FIELD_FRAY@ * float(k);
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

// The colour of cobbles at pixel `pixel` (railroads.ui.pixel.ground.road_colour).
vec3 road_colour(ivec2 pixel) {
    float u = (float(pixel.x) + 0.5) / float(k);
    float v = (float(pixel.y) + 0.5) / float(k);
    float row = floor(v);
    float along = u + 0.5 * mod(row, 2.0);
    float cobble = floor(along);
    vec3 colour = @ROAD_SETTS@ * (0.88 + 0.16 * table_hash(int(cobble), int(row), 93));
    if (along - cobble < @ROAD_JOINT@ || v - row < @ROAD_JOINT@) colour *= 0.82;
    return colour * (0.95 + 0.08 * table_hash(pixel.x, pixel.y, 94));
}

// Lays the cobbled roads near the chunk at picture point `q`, off the minor rivers, on land, where
// the nearest road is surfaced with setts or is a street (Ground._lay_roads, road_cover).
void lay_roads(vec2 q, ivec2 texel, inout vec4 layer) {
    if (road_count == 0) return;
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
    if (kind != @SETTS@ && kind != @STREET@) return;
    float waver = kind == @STREET@ ? @ROAD_SOFT@ : (@N_WAVER@ - 0.5) * @ROAD_WAVER@;
    float cover = clamp((@ROAD_HALF@ + waver - distance) / @ROAD_SOFT@, 0.0, 1.0);
    bool kerb = kind == @SETTS@ && distance > @ROAD_HALF@ + waver - @ROAD_KERB@;
    if (cover <= 0.0 || on_stream(p)) return;
    ivec2 cell = clamp(cell_at(p), ivec2(0), cells_size - 1);
    if (texelFetch(woodland, cell, 0).g < 0.5) return;
    vec3 colour = kerb ? @ROAD_KERB_COLOUR@ : road_colour(chunk_origin * k + texel);
    if (kind == @STREET@) colour *= @STREET_SETTS@ / @ROAD_SETTS@;
    lay(layer, colour / 255.0, cover);
}

// The road whose track, kerb and pavement or asphalt DRESS lays at picture point `q`
// (Ground.fine_roads), if the nearest road to it is one and reaches it, off the minor rivers, on
// land; or -1.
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
    if (kind == @SETTS@) return -1;
    float outer = kind == @DIRT@ ? @DIRT_OUTER@ : @PAVED_OUTER@;
    if (distance > outer + @FINE_MARGIN@ || on_stream(p)) return -1;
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


# The woods over a chunk, unraised, as Ground.canopy paints them over the shade of trees, `k`
# pixels to an art pixel (one, FINE or FINEST): a roof of lit crowns, the dark side of the trees
# along its lower edge and their shadow on the ground beside them; finer than an art pixel to a
# pixel, crowns show their clumps of leaves and reach past the woods' edge, and the front row its
# trunks. RGBA multiplied by alpha.
CANOPY = """out vec4 colour;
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
const float TAU = 6.283185307179586;
const vec3 CROWN_LIGHT = @CROWN_LIGHT@;

struct Dome {
    float height;
    vec2 d;
    float radius;
    ivec2 square;
};

vec4 woods_at(ivec2 art) {
    ivec2 at = clamp(art - woods_origin, ivec2(0), textureSize(wooded, 0) - 1);
    return texelFetch(wooded, at, 0);
}

bool rooted(ivec2 art) {
    return woods_at(art).r > 0.5;
}

vec4 edges_at(ivec2 art) {
    ivec2 at = clamp(art - woods_origin, ivec2(0), textureSize(edges, 0) - 1);
    return texelFetch(edges, at, 0);
}

vec2 crown_spot(ivec2 g, float gap, int seed) {
    return vec2((float(g.x) + 0.15 + 0.7 * table_hash(g.x, g.y, seed)) * gap,
                (float(g.y) + 0.15 + 0.7 * table_hash(g.x, g.y, seed + 1)) * gap);
}

float crown_radius(ivec2 g, vec2 j) {
    float size = @CROWN_SIZE_0@ + @CROWN_SIZE_1@ * table_hash(g.x, g.y, 53);
    float age = @YOUNG@ + @AGE_SPAN@ * @N_STAND@;
    float thin = clamp((@N_THIN@ - 0.62) * 2.2, 0.0, @THINNED@);
    return table_hash(g.x, g.y, 54) < thin ? 0.01 : size * age;
}

float clump_radius(ivec2 g) {
    return @CLUMP_GAP@ * (@CLUMP_SIZE_0@ + @CLUMP_SIZE_1@ * table_hash(g.x, g.y, 155));
}

// The dome standing highest over picture point `q`, domes standing one to a square `gap` art
// pixels a side, as _tallest_dome finds it: crowns, or with `clumps` clumps of leaves.
Dome tallest(vec2 q, float gap, int seed, bool clumps) {
    ivec2 home = ivec2(floor(q / gap));
    Dome best = Dome(-1e30, vec2(0.0), 1.0, home);
    for (int ox = -1; ox <= 1; ox++) {
        for (int oy = -1; oy <= 1; oy++) {
            ivec2 g = home + ivec2(ox, oy);
            vec2 j = crown_spot(g, gap, seed);
            float r = clumps ? clump_radius(g) : crown_radius(g, j);
            vec2 d = q - j;
            float h = 1.0 - (d.x * d.x + d.y * d.y) / (r * r);
            if (h > best.height) best = Dome(h, d, r, g);
        }
    }
    return best;
}

// Whether `q` shows the trunk of a tree in the front row of the woods, below its crown, and its
// bark there (_trunks).
bool trunk(vec2 q, out vec3 bark) {
    ivec2 home = ivec2(floor(q / @CROWN_GAP@));
    bool on = false;
    bark = vec3(0.0);
    for (int ox = -1; ox <= 1; ox++) {
        for (int oy = -2; oy <= 0; oy++) {
            ivec2 g = home + ivec2(ox, oy);
            vec2 j = crown_spot(g, @CROWN_GAP@, 51);
            float r = crown_radius(g, j);
            ivec2 foot = ivec2(floor(j));
            int behind = foot.y + int(ceil(r * 0.7));
            if (!rooted(foot) || rooted(ivec2(foot.x, behind)) || r <= 0.5) continue;
            float grown = @TRUNK_LENGTH_0@ + @TRUNK_LENGTH_1@ * table_hash(g.x, g.y, 59);
            float off = q.x - j.x, reach = q.y - j.y;
            if (abs(off) < @TRUNK_HALF@ && reach > r * 0.55 && reach < r + grown) {
                float out_ = clamp((reach - r) / grown, 0.0, 1.0);
                bark = @TRUNK_BARK@ * ((off < 0.0 ? 1.15 : 0.8) * (0.55 + 0.45 * out_));
                on = true;
            }
        }
    }
    return on;
}

float slope_light(vec2 p) {
    return blended(light, p, @RELIEF_STEPS@).r;
}

float swell(vec2 p) {
    float here = @N_SWELL@;
    float gx = (@N_SWELL_X@ - here) / 0.05;
    float gy = (@N_SWELL_Y@ - here) / 0.05;
    return -(gx * CROWN_LIGHT.x + gy * CROWN_LIGHT.y) * @SWELL@;
}

// Paints the crown standing highest over picture point `q` in art pixel `art`, or the floor
// between crowns inside the woods, or below the woods a trunk; returns whether it painted.
bool crowns(vec2 q, ivec2 art, inout vec4 layer) {
    bool fine = k > 1;
    Dome crown = tallest(q, @CROWN_GAP@, 51, false);
    float height = crown.height, radius = crown.radius;
    vec2 d = crown.d;
    ivec2 g = crown.square;
    ivec2 foot = ivec2(floor(q - d));
    float lowest = fine ? -(@LUMPS@ / 2.0 + @CLUMP_EDGE@) : -@LUMPS@ / 2.0;
    bool inside;
    if (fine) {
        vec2 at = q - 0.5 - vec2(woods_origin);
        ivec2 c0 = ivec2(floor(at));
        vec2 t = at - vec2(c0);
        float a = edges_at(c0 + woods_origin).g * (1.0 - t.x)
            + edges_at(c0 + ivec2(1, 0) + woods_origin).g * t.x;
        float b = edges_at(c0 + ivec2(0, 1) + woods_origin).g * (1.0 - t.x)
            + edges_at(c0 + ivec2(1, 1) + woods_origin).g * t.x;
        inside = a * (1.0 - t.y) + b * t.y > @FLOOR_FROM@;
    } else {
        inside = rooted(art + ivec2(0, -1)) && rooted(art + ivec2(0, 1))
            && rooted(art + ivec2(-1, 0)) && rooted(art + ivec2(1, 0));
    }
    if (!inside && !(height > lowest && rooted(foot))) {
        if (!fine || rooted(art)) return false;
        bool below = false;
        for (int up = 1; up <= @TRUNK_BELOW@; up++) below = below || rooted(art - ivec2(0, up));
        vec3 bark;
        if (below && trunk(q, bark)) {
            layer = vec4(bark / 255.0, 1.0);
            return true;
        }
        return false;
    }
    vec2 p = to_plane * (q + projection_origin);
    vec2 centre = to_plane * (vec2(art) + 0.5 + projection_origin);
    uint biome = texelFetch(cells, clamp(cell_at(centre), ivec2(0), cells_size - 1), 0).r;
    height += @LUMPS@ * (@N_GRAIN@ - 0.5);
    float stands = clamp((@N_STANDS@ - 0.5) * 4.0 + 0.5, 0.0, 1.0);
    bool jungle = biome == @JUNGLE@u;
    float conifers = jungle ? 0.0 : biome == @TAIGA@u ? 0.9 : 0.05 + 0.85 * stands;
    bool conifer = table_hash(g.x, g.y, 63) < conifers;
    bool palm = jungle && table_hash(g.x, g.y, 69) < @PALMS_0@ + (@PALMS_1@ - @PALMS_0@) * stands;
    float tone = table_hash(g.x, g.y, 66) * @CROWN_TONES@;
    vec3 first = conifer ? @CONIFER_0@ : palm ? @PALM_0@ : jungle ? @JUNGLE_0@ : @LEAFY_0@;
    vec3 last = conifer ? @CONIFER_1@ : palm ? @PALM_1@ : jungle ? @JUNGLE_1@ : @LEAFY_1@;
    vec3 green = first + (last - first) * tone;
    green *= 0.9 + 0.2 * @N_CROWNS@;
    float region = @N_REGION@ * 2.0 - 1.0;
    green *= 1.0 + ((region < 0.0 ? @DARK_GREENS@ : @GOLDEN_GREENS@) - 1.0) * abs(region);
    float towards = (d.x * CROWN_LIGHT.x + d.y * CROWN_LIGHT.y) / radius * @CROWN_ROUND@;
    float up = sqrt(clamp(1.0 - (1.0 - height) * @CROWN_ROUND@ * @CROWN_ROUND@, 0.0, 1.0));
    float facing = towards + up * CROWN_LIGHT.z;
    bool solid = height > 0.0;
    bool hollow = false, branch = false;
    float depth = 1.0;
    if (fine) {
        float grain = table_hash(int(floor(q.x * 4.0)), int(floor(q.y * 4.0)), 59);
        bool leafy = !conifer && !palm && height > -@CLUMP_EDGE@ * 0.7;
        float h = max(height, 0.01);
        solid = false;
        facing = 0.0;
        if (leafy) {
            Dome clump = tallest(q, @CLUMP_GAP@, 151, true);
            float bump = sqrt(clamp(clump.height, 0.0, 1.0));
            float crown_up = sqrt(clamp(1.0 - (1.0 - h) * @CROWN_ROUND@ * @CROWN_ROUND@, 0.0, 1.0));
            float crown_facing = (d.x * CROWN_LIGHT.x + d.y * CROWN_LIGHT.y) / radius * @CROWN_ROUND@
                + crown_up * CROWN_LIGHT.z;
            float clump_facing = (clump.d.x * CROWN_LIGHT.x + clump.d.y * CROWN_LIGHT.y) / clump.radius
                + bump * CROWN_LIGHT.z;
            facing = (1.0 - @CLUMP_LIGHT@) * crown_facing + @CLUMP_LIGHT@ * clump_facing
                + 0.05 * (grain - 0.5);
            solid = h + @CLUMP_EDGE@ * (clamp(clump.height, -0.6, 1.0) - 0.3) > 0.0;
            depth = 0.82 + 0.18 * bump;
            hollow = solid && clump.height < (@HOLLOWS@ - h) * 0.9;
            if (hollow) {
                float twist = table_hash(g.x, g.y, 57);
                float turn = atan(d.y, d.x) / TAU;
                float ray = (roundEven(turn * @BRANCHES@ + twist) - twist) * (TAU / @BRANCHES@);
                branch = abs(d.x * sin(ray) - d.y * cos(ray)) < @BRANCH_WIDTH@;
            }
        }
        if (conifer) {
            float far = length(d) + 1e-6;
            float points = atan(d.y, d.x) / TAU * @CONIFER_POINTS@ + table_hash(g.x, g.y, 58);
            float notch = abs(points - roundEven(points)) * 2.0;
            float cone = far / (radius * @CONIFER_SLIM@ * (1.0 - 0.25 * notch));
            float tier = fract(cone * @CONIFER_TIERS@);
            facing = (d.x * CROWN_LIGHT.x + d.y * CROWN_LIGHT.y) / far * 0.75
                + 0.66 * CROWN_LIGHT.z + 0.3 * (0.4 - tier) + 0.16 * (grain - 0.5);
            solid = cone < 1.0;
            depth = 0.92 - 0.12 * tier;
            h = 1.0 - cone;
        }
        if (palm) {
            float far = length(d) + 1e-6;
            float spread = far / radius;
            float turn = atan(d.y, d.x) / TAU * @PALM_FRONDS@ + table_hash(g.x, g.y, 58);
            float aside = turn - roundEven(turn);
            float across = abs(aside) * far * (TAU / @PALM_FRONDS@);
            float wide = @PALM_FROND@ * radius * sin(0.5 * TAU * pow(clamp(spread, 0.0, 1.0), 0.7));
            float leaflets = abs(fract(far / @PALM_LEAFLETS@) * 2.0 - 1.0);
            facing = (d.x * CROWN_LIGHT.x + d.y * CROWN_LIGHT.y) / far * 0.5 * (0.6 - spread)
                + 0.66 * CROWN_LIGHT.z + 0.25 * (0.5 - abs(aside) * 2.0) + 0.12 * leaflets
                + 0.1 * (grain - 0.5);
            solid = spread < 1.0 && (across < wide * (0.8 + 0.2 * leaflets) || spread < 0.15);
            depth = 0.95 - 0.15 * spread;
            h = 1.0 - spread * 0.7;
        }
        height = h;
    }
    facing += swell(p) + @CROWN_SLOPES@ * slope_light(p);
    float s = clamp(facing, 0.0, 1.0);
    float lit = clamp(1.0 + 1.3 * (s - CROWN_LIGHT.z), 0.5, 1.35);
    float dark = clamp((0.45 - s) * 2.0, 0.0, 1.0);
    float deep = @CROWN_DEPTH@ + (1.0 - @CROWN_DEPTH@) * sqrt(clamp(height * 2.0, 0.0, 1.0));
    float rim = height < @CROWN_RIM_0@ ? @CROWN_RIM_1@ : 1.0;
    float shine = 1.0 + clamp(s - @CROWN_SHINE_0@, 0.0, 1.0) * @CROWN_SHINE_1@ * 5.0;
    float edge;
    if (fine) {
        rim = (height < @CROWN_RIM_0@ ? (1.0 + @CROWN_RIM_1@) / 2.0 : 1.0) * depth;
        bool front = !rooted(ivec2(foot.x, foot.y + int(ceil(radius * 0.7))));
        edge = front ? clamp(d.y / radius * 1.5 + 0.3, 0.0, 1.0) : 0.0;
    } else {
        bool side = rooted(art) && !(rooted(art + ivec2(0, 1)) && rooted(art + ivec2(0, 2)));
        edge = side ? 1.0 : 0.0;
    }
    float cool = max(dark, edge);
    float lighting = lit * (1.0 - dark * 0.35) * deep * rim * shine
        * (1.0 - (1.0 - @WOODS_SIDE@) * edge);
    if (jungle) lighting = pow(max(lighting, 0.0), @JUNGLE_RELIEF@);
    vec3 leaves = green * max(lighting, @CROWN_DARKEST@);
    leaves *= 1.0 - cool * 0.6 * (1.0 - @SHADOW_TINT@);
    if (hollow) leaves *= @HOLLOW_DARK@;
    if (branch) {
        leaves = @BRANCH@ * (0.8 + 0.3 * s) * (1.0 - 0.5 * (1.0 - @SHADOW_TINT@));
    }
    vec3 floor_ = jungle ? @JUNGLE_FLOOR@ : biome == @TAIGA@u ? @TAIGA_FLOOR@ : @WOODS_FLOOR@;
    if (!solid) leaves = floor_ * (0.8 + 0.4 * @N_UNDERGROWTH@);
    if (!(inside || solid)) return false;
    layer = vec4(leaves / 255.0, 1.0);
    return true;
}

// Lays the woods' shadow, SHADOW_REACH art pixels down and to the right of the crowns, as
// Ground._cast_shadow does.
void cast_shadow(vec2 q, inout vec4 layer) {
    vec2 from = q - @SHADOW_REACH@;
    Dome crown = tallest(from, @CROWN_GAP@, 51, false);
    float strength;
    if (k > 1) {
        bool standing = rooted(ivec2(floor(from - crown.d)));
        strength = standing ? clamp(crown.height * @SHADOW_SOFT@, 0.0, 1.0) : 0.0;
    } else {
        strength = crown.height > 0.0 ? 1.0 : 0.0;
    }
    if (strength <= 0.0) return;
    strength *= @EDGE_SHADOW@;
    layer.rgb = layer.rgb * (1.0 - strength) + @SHADOW_COLOUR@ / 255.0 * strength;
    layer.a = layer.a * (1.0 - strength) + strength;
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
    vec4 raised = texelFetch(relief, art - relief_origin, 0);
    float lit = lit_by(sun(art).x, raised.y, raised.z);
    if (mode == 1) {
        colour = grove_at(q, texel, lit);
        int road = fine_road_here(q);
        if (road >= 0) colour = vec4(1.0, 1.0, 1.0, float(@ROAD_FROM@ + road) + 0.5);
        return;
    }
    vec4 layer = vec4(0.0, 0.0, 0.0, here.g);
    lay_roads(q, texel, layer);
    lay_yards(texel, layer);
    bool painted = false;
    if (edges_at(art).r > 0.5) painted = crowns(q, art, layer);
    if (!painted && edges_at(art - @SHADOW_STEP@).r > 0.5) cast_shadow(q, layer);
    colour = layer;
}
"""


# A chunk's texture: the woods (CANOPY) blown up to the chunk's `k` pixels to an art pixel,
# blended between their pixels where finer, raised as RAISE raises the ground and laid with the
# ground's texture, with the chunk the CPU drew over them, every pixel blown up `times` each way.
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
@TEXTURE@
@NOISE@
@RASTER@
@GROVES@
@SOWING@
@ROADS@
float lift_at(ivec2 art) {
    float rise = texelFetch(relief, art - relief_origin, 0).x;
    return clamp(rise / metres_per_pixel * @EXAGGERATION@ * @TILT@, 0.0, @MOST_LIFT@);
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

// Lays the track or asphalt (ROADS) at art point `at` from the chunk's corner, `g` in the
// groves' pixels, under `shown`, and a street's kerb and pavement over its setts there, worked
// out at this pixel: of the nearest of the roads the woods' pass found nearest the four of those
// pixels round it (CANOPY, `fine_road_here`).
vec4 under_road(vec2 at, vec2 g, vec4 shown) {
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
    vec4 laid = fine_road(p, best, nearest, float(k * times));
    vec4 premultiplied = vec4(laid.rgb / 255.0 * laid.a, laid.a);
    if (int(texelFetch(roads, ivec2(nearest, 1), 0).x) == @STREET@) {
        return premultiplied + shown * (1.0 - laid.a);
    }
    return shown + premultiplied * (1.0 - shown.a);
}

// Lays the field (SOWING) or grove (GROVES) at art point `at` from the chunk's corner under
// `shown`, worked out at this pixel, lit and covering the ground as the woods' pass found
// (CANOPY, `grove_at`): a field's grain at the screen's own pixels, so its rows stay sharp.
vec4 under_grove(vec2 at, vec4 shown) {
    ivec2 last = textureSize(groves, 0) - 1;
    vec2 g = at * float(drawn);
    vec4 here = texelFetch(groves, clamp(ivec2(floor(g)), ivec2(0), last), 0);
    int id = int(floor(here.a));
    if (id >= @ROAD_FROM@) return under_road(at, g, shown);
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
    ivec2 screen = ivec2(floor(q * float(k * times)));
    vec4 laid = kind >= @GROVES_FROM@ ? plant(p, q, pixel, plot, kind - @GROVES_FROM@, fade)
                                      : vec4(sow(p, q, screen, plot, kind - 1), fade);
    vec3 colour = clamp(laid.rgb * here.rgb, 0.0, 255.0) / 255.0;
    return shown + vec4(colour * laid.a, laid.a) * (1.0 - shown.a);
}

void main() {
    ivec2 pixel = ivec2(floor(gl_FragCoord.xy)) / times;
    ivec2 art = chunk_origin + pixel / k;
    int offset = 0;
    for (int d = 1; d <= @MOST_LIFT_ROWS@; d++) {
        if (floor(lift_at(art + ivec2(0, d))) >= float(d)) offset = d;
    }
    float here = lift_at(art + ivec2(0, offset)) - float(offset);
    float drop = here - (lift_at(art + ivec2(0, offset + 1)) - float(offset) - 1.0);
    float share = drop > 0.0 ? clamp(here / drop, 0.0, 1.0) : 0.0;
    vec2 at = gl_FragCoord.xy / float(k * times);
    vec4 shown = surface_at(at + vec2(0.0, float(offset)));
    if (share > 0.0) {
        shown += (surface_at(at + vec2(0.0, float(offset + 1))) - shown) * share;
    }
    shown = under_grove(at + vec2(0.0, float(offset)), shown);
    if (k * times > 1 && shown.a > 0.0) {
        ivec2 under = clamp(art + ivec2(0, offset) - woods_origin, ivec2(0), textureSize(edges, 0) - 1);
        bool crops = texelFetch(edges, under, 0).r < 0.5;
        shown.rgb = textured(shown.rgb / shown.a, at + vec2(chunk_origin), float(k * times), crops)
            * shown.a;
    }
    colour = shown;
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


def _grass_ramps(name: str) -> str:
    short, tall, bare = cpu.GRASSES[name]
    lines = []
    for prefix, stops in (("s", short), ("t", tall), ("b", bare)):
        assert [at for at, _ in stops] == [0.0, 0.5, 1.0]
        lines += [f"{prefix}{i} = {_vec3(colour)};" for i, (_, colour) in enumerate(stops)]
    return " ".join(lines)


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
    }


def fragment_source() -> str:
    """The fragment shader with the CPU ground's tables and numbers written in."""
    ramps = [_vec3(cpu.RAMPS[biome][shade]) for biome in Biome for shade in range(4)]
    tuft_rows = [sum(1 << x for x in range(6) if cpu.TUFT[y, x]) for y in range(6)]
    names = (
        _shared_names()
        | {
            "RAMP_COUNT": str(len(ramps)),
            "RAMPS": ", ".join(ramps),
            "BAYER": ", ".join(glsl_number(v) for v in cpu.BAYER.ravel()),
            "TUFT_ROWS": ", ".join(str(row) for row in tuft_rows),
            "SPECK_COUNT": str(len(cpu.DEPOSIT_SPECKS)),
            "SPECKS": ", ".join(_vec3(s) for s in cpu.DEPOSIT_SPECKS),
            "LAST_WATER": str(max(int(b) for b in cpu.WATER)),
            "STEPS": glsl_number(cpu.RELIEF_STEPS_PER_CELL),
            "MEADOW_RAMPS": _grass_ramps("meadow"),
            "SAVANNA_RAMPS": _grass_ramps("savanna"),
            "HILL_LIFT": glsl_number(cpu.HILL_LIFT),
            "MEADOWS": str(_bits(cpu.MEADOWS)),
            "GRASSY": str(_bits(cpu.GRASSY)),
            "SAVANNA": str(int(Biome.SAVANNA)),
            "TUFT_ABOVE": glsl_number(1 - cpu.TUFT_SHARE),
            "TUNDRA_RAMPS": _grass_ramps("tundra"),
            "DESERT_RAMPS": _grass_ramps("desert"),
            "TAIGA_RAMPS": _grass_ramps("taiga"),
            "JUNGLE_RAMPS": _grass_ramps("jungle"),
            "TUNDRA": str(int(Biome.TUNDRA)),
            "TAIGA": str(int(Biome.TAIGA)),
            "JUNGLE": str(int(Biome.JUNGLE)),
            "DESERT": str(int(Biome.DESERT)),
            "D_8_311": _noise(0.8, 311, "q"),
            "D_45_312": _noise(0.45, 312, "s"),
            "D_15_313": _noise(0.15, 313, "q"),
            "DUNE_STEP": glsl_number(cpu.DUNE_STEP),
            "DUNE_LIGHT": glsl_number(cpu.DUNE_LIGHT),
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
            "N_55_81": _noise(0.55, 81),
            "N_15_85": _noise(0.15, 85),
            "N_4_42": _noise(0.4, 42),
            "N_45_82": _noise(0.45, 82),
            "N_03_86": _noise(0.03, 86),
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
        "W_25_11": _noise(2.5, 11),
        "W_25_12": _noise(2.5, 12),
        "R_26_1": _noise(2.6, 1, "w"),
        "R_1_2": _noise(1.0, 2, "w"),
        "R_42_3": _noise(0.42, 3, "w"),
        "R_16_6": _noise(0.16, 6, "w"),
        "N_9_4": _noise(0.9, 4),
        "N_35_5": _noise(0.35, 5),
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


def tint_source() -> str:
    """The shader tinting cells (TINT), with Elevation's numbers written in."""
    names = {
        "EXAGGERATION": glsl_number(relief.EXAGGERATION),
        "TILT": glsl_number(TILT),
        "MOST_LIFT": glsl_number(relief.MOST_LIFT),
        "MOST_LIFT_ROWS": str(relief.MOST_LIFT),
    }
    return fill_names(TINT, names)


def woods_source() -> str:
    """The shader finding where woods are and how deeply trees shade the grass (WOODS)."""
    names = {
        "AROUND_COUNT": str(len(cpu.AROUND)),
        "AROUND": ", ".join(f"vec2({glsl_number(x)}, {glsl_number(y)})" for x, y in cpu.AROUND),
        "AROUND_FLOAT": glsl_number(len(cpu.AROUND)),
        "N_55_61": _noise(0.55, 61),
        "N_16_62": _noise(0.16, 62),
        "STEPS": glsl_number(relief.STEPS),
        "MOUNTAIN_GAIN": glsl_number(relief.MOUNTAIN_GAIN),
        "MOUNTAIN_FROM": glsl_number(relief.MOUNTAIN_FROM),
        "PEAK_GAIN": glsl_number(relief.PEAK_GAIN),
        "PEAK_FROM": glsl_number(relief.PEAK_FROM),
        "BARE_ABOVE": glsl_number(cpu.BARE_ABOVE),
        "CLEARING_DEPTH": glsl_number(cpu.CLEARING_DEPTH),
        "CLEARING_FRAY": glsl_number(cpu.CLEARING_FRAY),
        "CLEARING_WOBBLE": glsl_number(cpu.CLEARING_WOBBLE),
        "N_BAYS": _noise(cpu.CLEARING_BAYS, 44, "(vec2(art) + 0.5)"),
        "GRASS": str(sum(1 << i for i, grass in enumerate(cpu.GRASS_BIOMES) if grass)),
        "SHADE_X": glsl_number(cpu.SHADE_REACH[0]),
        "SHADE_Y": glsl_number(cpu.SHADE_REACH[1]),
        "TREE_SHADE": glsl_number(cpu.TREE_SHADE),
    }
    return fill_names(WOODS, names)


def edges_source() -> str:
    """The shader finding where crowns reach round the woods (EDGES)."""
    return fill_names(EDGES, {"OVERHANG": str(cpu.OVERHANG), "BELOW": str(cpu.OVERHANG + 3)})


def _fields_names() -> dict[str, str]:
    """The numbers and tables of fields, groves and yards (FIELDS)."""
    groves = list(cpu.GROVES.values())
    fruit = [colour for grove in groves for colour in grove.fruit]
    yards = list(cpu.YARD_COLOURS)
    return {
        "CROP_COUNT": str(len(cpu.CROP_ROWS)),
        "CROP_PLANT": ", ".join(_vec3(plant) for plant, _ in cpu.CROP_ROWS.values()),
        "CROP_SOIL": ", ".join(
            _vec3(np.array(ground, np.float32) * 0.8 + cpu.SOIL * 0.2)
            for _, ground in cpu.CROP_ROWS.values()
        ),
        "GROVE_COUNT": str(len(groves)),
        "GROVE_GROUND": ", ".join(_vec3(grove.ground) for grove in groves),
        "GROVE_TREE": ", ".join(_vec3(grove.tree) for grove in groves),
        "FRUIT_COUNT": str(len(fruit)),
        "GROVE_FRUIT": ", ".join(_vec3(colour) for colour in fruit),
        "GROVE_FRUIT_FROM": ", ".join(
            str(sum(len(g.fruit) for g in groves[:i])) for i in range(len(groves))
        ),
        "GROVE_FRUITS": ", ".join(str(len(grove.fruit)) for grove in groves),
        "GROVE_ROWS": ", ".join(glsl_number(grove.rows) for grove in groves),
        "GROVE_CROWN": ", ".join(glsl_number(grove.crown) for grove in groves),
        "GROVES_FROM": str(1 + len(cpu.CROP_ROWS)),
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
        "FIELD_FEATHER": str(cpu.FIELD_FEATHER),
        "FIELD_FRAY": glsl_number(cpu.FIELD_FRAY),
        "N_FRAY": _noise(cpu.FIELD_FRAY_SIZE, 74),
        "FIELD_STRIPES": glsl_number(cpu.FIELD_STRIPES),
        "FIELD_SATURATION": glsl_number(cpu.FIELD_SATURATION),
        "WHEAT": _vec3(cpu.WHEAT),
        "WHEAT_DARK": _vec3(cpu.WHEAT_DARK),
        "WHEAT_LIGHT": _vec3(cpu.WHEAT_LIGHT),
        "WHEAT_EARS": _vec3(cpu.WHEAT_EARS),
        "MAIZE": str(list(cpu.CROP_ROWS).index(BuildingKind.MAIZE_FIELD)),
        "MAIZE_PLANTS": glsl_number(cpu.MAIZE_PLANTS),
        "MAIZE_TOP": _vec3(cpu.MAIZE_TOP),
        "MAIZE_TASSEL": _vec3(cpu.MAIZE_TASSEL),
        "MAIZE_LEAF": _vec3(cpu.MAIZE_LEAF),
        "MAIZE_SHADE": _vec3(cpu.MAIZE_SHADE),
        "MAIZE_CREASE": _vec3(cpu.MAIZE_CREASE),
        "MAIZE_HUSK": _vec3(cpu.MAIZE_HUSK),
        "EDGES": str(CELL_SPACE),
        "FIELD_MIDDLES": ", ".join(_vec2(field_middle(edge)) for edge in range(CELL_SPACE)),
        "ROW_WAYS": ", ".join(_vec2((math.cos(t), math.sin(t))) for t in palette.ROW_TURNS),
        "FARM_WAYS": ", ".join(
            _vec2((math.cos(farmstead_turn(edge)), math.sin(farmstead_turn(edge))))
            for edge in range(CELL_SPACE)
        ),
        "GROVE_HEDGE": ", ".join("true" if grove.hedge else "false" for grove in groves),
        "N_FLUSH": _noise(palette.HEDGE_FLUSH_SCALE, 106),
        "HEADLAND_FROM": glsl_number(
            building_spots.FARMSTEAD_OUT - building_spots.FARMSTEAD_HEADLAND
        ),
        "CROP_LOOK": ", ".join(
            str(palette.CROP_LOOKS.index(palette.CROP_LOOK[kind])) for kind in cpu.CROP_ROWS
        ),
        "FLOWER_WHITE": _vec3(palette.POTATO_FLOWERS[0]),
        "FLOWER_LILAC": _vec3(palette.POTATO_FLOWERS[1]),
        "SOY_YELLOW": _vec3(palette.SOY_YELLOW),
        "PADDY_SKY": _vec3(palette.PADDY_SKY),
        "PADDY_BUND": _vec3(palette.PADDY_BUND),
        "RICE_TIP": _vec3(palette.RICE_TIP),
        "FLAX_STEM": _vec3(palette.FLAX_STEM),
        "COTTON_BOLL": _vec3(palette.COTTON_BOLL),
        "CANE_STALK": _vec3(palette.CANE_STALK),
        "RICE_TUFTS": glsl_number(palette.RICE_TUFTS),
        "FLAX_FLOWERS": glsl_number(palette.FLAX_FLOWERS),
        "COTTON_BOLLS": glsl_number(palette.COTTON_BOLLS),
        "N_SKY": _noise(palette.PADDY_SKY_SCALE, 31),
        "N_STEMS": _noise(palette.FLAX_STEM_SCALE, 98),
        "FIELD_CLUMPS": glsl_number(cpu.FIELD_CLUMPS),
        "CLUMP_ROUND": glsl_number(cpu.CLUMP_ROUND),
        "N_RUFFLE": _noise(cpu.CLUMP_RUFFLE, 91),
        "EGG_SEED": str(building_spots.EASTER_EGG_SEED),
        "EGG_PATH_SEED": str(building_spots.EASTER_EGG_SEED + 1),
        "EGG_FROM": glsl_number(1 - 1 / building_spots.EASTER_EGG_ODDS),
        "CIRCLE_COUNT": str(len(cpu.CROP_CIRCLES)),
        "CROP_CIRCLES": ", ".join(
            f"vec3({', '.join(glsl_number(v) for v in circle)})" for circle in cpu.CROP_CIRCLES
        ),
        "PATH_COUNT": str(len(cpu.CROP_PATHS)),
        "CROP_PATHS": ", ".join(
            f"vec3({', '.join(glsl_number(v) for v in path)})" for path in cpu.CROP_PATHS
        ),
        "CIRCLES_TURN": glsl_number(cpu.CIRCLES_TURN),
        "SWIRL_SPOKES": glsl_number(cpu.SWIRL_SPOKES),
        "SWIRL_TWIST": glsl_number(cpu.SWIRL_TWIST),
        "COMBED": glsl_number(cpu.SWIRL_TWIST * 4),
        "TOWARDS_LIGHT": _vec2(cpu.TOWARDS_LIGHT),
        "FLAT_SHADOW": glsl_number(cpu.FLAT_SHADOW),
        "FLAT_WHEAT": _vec3(cpu.FLAT_WHEAT),
        "SAUCER_CIRCLE": glsl_number(cpu.SAUCER_CIRCLE),
        "MAIZE_HIGH": glsl_number(cpu.MAIZE_HIGH),
        "FLAT_MAIZE": _vec3(cpu.FLAT_MAIZE),
        "SOIL_DARK": _vec3(cpu.SOIL_DARK),
        "GROVE_FLOOR": glsl_number(cpu.GROVE_FLOOR),
        "GROVE_SHADOW": glsl_number(cpu.GROVE_SHADOW),
        "ROAD_SETTS": _vec3(cpu.ROAD_SETTS),
        "STREET_SETTS": _vec3(palette.STREET_SETTS),
        "ROAD_KERB_COLOUR": _vec3(cpu.ROAD_KERB_COLOUR),
        "ROAD_JOINT": glsl_number(cpu.ROAD_JOINT),
        "ROAD_HALF": glsl_number(cpu.ROAD_HALF),
        "ROAD_KERB": glsl_number(cpu.ROAD_KERB),
        "ROAD_SOFT": glsl_number(cpu.ROAD_SOFT),
        "ROAD_WAVER": glsl_number(cpu.ROAD_WAVER),
        "N_WAVER": _noise(cpu.ROAD_WAVER_SIZE, 95),
    } | _road_names()


# Where the woods' pass marks the track or asphalt DRESS lays (fine_road_here): the road's place
# among those near the chunk, from this on, past the place of any field or grove.
ROAD_FROM = 1 << 16


def _road_names() -> dict[str, str]:
    """The numbers of railroads.ui.pixel.road_paint written into ROADS."""
    return {
        "ROAD_METRES": glsl_number(palette.ROAD_METRES),
        "ROAD_FROM": str(ROAD_FROM),
        "DIRT": str(road_surfaces.DIRT),
        "SETTS": str(road_surfaces.SETTS),
        "STREET": str(road_surfaces.STREET),
        "KERB": glsl_number(road_paint.KERB),
        "DIRT_OUTER": glsl_number(road_paint.OUTER[road_surfaces.DIRT]),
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
        "DASH": glsl_number(palette.DASH),
        "DASH_EVERY": glsl_number(palette.DASH_EVERY),
    }


def canopy_source() -> str:
    """The shader painting the woods (CANOPY), with Ground.canopy's numbers written in."""
    light = cpu.CROWN_LIGHT
    names = (
        _shared_names()
        | _fields_names()
        | {
            "CROWN_LIGHT": f"vec3({glsl_number(light[0])}, {glsl_number(light[1])}, {glsl_number(light[2])})",
            "CROWN_GAP": glsl_number(cpu.CROWN_GAP),
            "CROWN_SIZE_0": glsl_number(cpu.CROWN_SIZE[0]),
            "CROWN_SIZE_1": glsl_number(cpu.CROWN_SIZE[1]),
            "YOUNG": glsl_number(cpu.YOUNG),
            "AGE_SPAN": glsl_number(cpu.OLD - cpu.YOUNG),
            "N_STAND": _noise(cpu.STAND_SPAN, 70, "j"),
            "N_THIN": _noise(cpu.THIN_SPAN, 71, "j"),
            "THINNED": glsl_number(cpu.THINNED),
            "CLUMP_GAP": glsl_number(cpu.CLUMP_GAP),
            "CLUMP_SIZE_0": glsl_number(cpu.CLUMP_SIZE[0]),
            "CLUMP_SIZE_1": glsl_number(cpu.CLUMP_SIZE[1]),
            "TRUNK_LENGTH_0": glsl_number(cpu.TRUNK_LENGTH[0]),
            "TRUNK_LENGTH_1": glsl_number(cpu.TRUNK_LENGTH[1]),
            "TRUNK_HALF": glsl_number(cpu.TRUNK_HALF),
            "TRUNK_BARK": _vec3(cpu.TRUNK_BARK),
            "TRUNK_BELOW": str(cpu.TRUNK_BELOW),
            "RELIEF_STEPS": glsl_number(cpu.RELIEF_STEPS_PER_CELL),
            "N_SWELL": _noise(cpu.CANOPY_SWELL_SIZE, 67),
            "N_SWELL_X": _noise(cpu.CANOPY_SWELL_SIZE, 67, "p + vec2(0.05, 0.0)"),
            "N_SWELL_Y": _noise(cpu.CANOPY_SWELL_SIZE, 67, "p + vec2(0.0, 0.05)"),
            "SWELL": glsl_number(cpu.CANOPY_SWELL * cpu.CANOPY_SWELL_SIZE),
            "LUMPS": glsl_number(cpu.LUMPS),
            "CLUMP_EDGE": glsl_number(cpu.CLUMP_EDGE),
            "FLOOR_FROM": glsl_number(cpu.FLOOR_FROM),
            "N_GRAIN": _noise(cpu.LEAF_GRAIN, 68),
            "TAIGA": str(int(Biome.TAIGA)),
            "JUNGLE": str(int(Biome.JUNGLE)),
            "N_STANDS": _noise(cpu.CONIFER_STANDS, 64),
            "CROWN_TONES": glsl_number(cpu.CROWN_TONES),
            "CONIFER_0": _vec3(cpu.CONIFER_CROWNS[0]),
            "CONIFER_1": _vec3(cpu.CONIFER_CROWNS[1]),
            "LEAFY_0": _vec3(cpu.LEAFY_CROWNS[0]),
            "LEAFY_1": _vec3(cpu.LEAFY_CROWNS[1]),
            "JUNGLE_0": _vec3(cpu.JUNGLE_CROWNS[0]),
            "JUNGLE_1": _vec3(cpu.JUNGLE_CROWNS[1]),
            "PALM_0": _vec3(cpu.PALM_CROWNS[0]),
            "PALM_1": _vec3(cpu.PALM_CROWNS[1]),
            "PALMS_0": glsl_number(cpu.PALMS[0]),
            "PALMS_1": glsl_number(cpu.PALMS[1]),
            "PALM_FRONDS": glsl_number(cpu.PALM_FRONDS),
            "PALM_FROND": glsl_number(cpu.PALM_FROND),
            "PALM_LEAFLETS": glsl_number(cpu.PALM_LEAFLETS),
            "N_CROWNS": _noise(0.9, 65),
            "N_REGION": _noise(cpu.REGION_SPAN, 72),
            "DARK_GREENS": _vec3(cpu.DARK_GREENS),
            "GOLDEN_GREENS": _vec3(cpu.GOLDEN_GREENS),
            "CROWN_ROUND": glsl_number(cpu.CROWN_ROUND),
            "CLUMP_LIGHT": glsl_number(cpu.CLUMP_LIGHT),
            "HOLLOWS": glsl_number(cpu.HOLLOWS),
            "BRANCHES": glsl_number(cpu.BRANCHES),
            "BRANCH_WIDTH": glsl_number(cpu.BRANCH_WIDTH),
            "CONIFER_POINTS": glsl_number(cpu.CONIFER_POINTS),
            "CONIFER_SLIM": glsl_number(cpu.CONIFER_SLIM),
            "CONIFER_TIERS": glsl_number(cpu.CONIFER_TIERS),
            "CROWN_SLOPES": glsl_number(cpu.CROWN_SLOPES),
            "CROWN_DEPTH": glsl_number(cpu.CROWN_DEPTH),
            "CROWN_RIM_0": glsl_number(cpu.CROWN_RIM[0]),
            "CROWN_RIM_1": glsl_number(cpu.CROWN_RIM[1]),
            "CROWN_SHINE_0": glsl_number(cpu.CROWN_SHINE[0]),
            "CROWN_SHINE_1": glsl_number(cpu.CROWN_SHINE[1]),
            "WOODS_SIDE": glsl_number(cpu.WOODS_SIDE),
            "CROWN_DARKEST": glsl_number(cpu.CROWN_DARKEST),
            "SHADOW_TINT": _vec3(relief.SHADOW_TINT),
            "HOLLOW_DARK": glsl_number(cpu.HOLLOW_DARK),
            "BRANCH": _vec3(cpu.BRANCH),
            "WOODS_FLOOR": _vec3(cpu.WOODS_FLOOR),
            "TAIGA_FLOOR": _vec3(cpu.TAIGA_FLOOR),
            "JUNGLE_FLOOR": _vec3(cpu.JUNGLE_FLOOR),
            "JUNGLE_RELIEF": glsl_number(cpu.JUNGLE_RELIEF),
            "N_UNDERGROWTH": _noise(cpu.LEAF_GRAIN * 1.5, 73),
            "SHADOW_REACH": f"vec2({glsl_number(cpu.SHADOW_REACH[0])}, {glsl_number(cpu.SHADOW_REACH[1])})",
            "SHADOW_STEP": f"ivec2({cpu.SHADOW_REACH[0]}, {cpu.SHADOW_REACH[1]})",
            "SHADOW_SOFT": glsl_number(cpu.SHADOW_SOFT),
            "EDGE_SHADOW": glsl_number(cpu.EDGE_SHADOW),
            "SHADOW_COLOUR": _vec3(cpu.SHADOW_COLOUR),
        }
    )
    return fill_names(CANOPY, names)


def dress_source() -> str:
    """The shader laying a chunk over its woods (DRESS), with Elevation's numbers and those of
    groves written in."""
    names = _fields_names() | {
        "FINE": str(FINE),
        "SHADOW_COLOUR": _vec3(cpu.SHADOW_COLOUR),
        "EXAGGERATION": glsl_number(relief.EXAGGERATION),
        "TILT": glsl_number(TILT),
        "MOST_LIFT": glsl_number(relief.MOST_LIFT),
        "MOST_LIFT_ROWS": str(relief.MOST_LIFT),
    }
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
    source = source.replace("@GROVES@", GROVES).replace("@SOWING@", SOWING)
    source = source.replace("@ROADS@", ROADS).replace("@TERRACE@", TERRACE)
    if TEXTURE in source:
        names = _texture_names() | names
    for name, value in (names | {"MASK": str(TABLE_SIZE - 1)}).items():
        source = source.replace(f"@{name}@", value)
    assert "@" not in source
    return source
