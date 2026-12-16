"""The GLSL drawing the track itself: its ballast, its sleepers and its rails, as a model of them in
metres (railroads.ui.pixel.track_ribbons) seen and lit as the stations are.

The CPU lays out only long strips along each track, whose corners say how far along it and across
it they lie (`painted.xy`: in sleepers, one to a sleeper, and in metres from its middle). What
stands on the ballast the shader works out itself, at every pixel: a thing standing over the bed
shows where the line of sight through the pixel meets it, which is the pixel's own place on the bed
moved down the screen by how high the thing stands, and the same with the way the sun's light falls
gives its shadow. How far along and across change from pixel to pixel (dFdx, dFdy) turns both into
places on the track, whichever way it runs, on bends and slopes too.

Nothing is cut sharply: every edge is drawn as the share of the pixel it covers (`within`,
`rungs`), so sleepers and rails far thinner than a pixel stay even lines instead of broken ones.
From afar, where sleepers would lie closer together than LEAST_RUNGS pixels shown and melt into
grey, two of them, or four, are drawn as one as much bigger (`rungs`), so track keeps its ladder at
every zoom whichever way it runs."""

from railroads.ui.iso_camera import TILT
from railroads.ui.pixel import track_ribbons as ribbons
from railroads.ui.pixel.ground_glsl import glsl_number
from railroads.ui.pixel.track_ends import (
    AMBIENT,
    AMBIENT_FILL,
    AMBIENT_UP,
    FILL,
    RISE,
    SHADE_TINT,
    SUN,
    SUN_TINT,
    SUNLIGHT,
)

TRACK = """
uniform float metre;
uniform float shown;

const vec3 SUN = @SUN@;
const vec3 FILL = @FILL@;

// How bright a face turned `normal` is: x across the picture, y towards the viewer and z up, as
// railroads.ui.pixel.art.lit_scene lights one.
vec3 lit(vec3 normal, float sunlit, float sky) {
    float shade = (@AMBIENT@ + @AMBIENT_UP@ * normal.z
        + @AMBIENT_FILL@ * max(dot(normal, FILL), 0.0)) * sky;
    float direct = @SUNLIGHT@ * max(dot(normal, SUN), 0.0) * sunlit * (0.55 + 0.45 * sky);
    return shade * @SHADE_TINT@ + direct * @SUN_TINT@;
}

// How much of a pixel `wide` across at `x` lies between `a` and `b`.
float within(float a, float b, float x, float wide) {
    return clamp((min(b, x + 0.5 * wide) - max(a, x - 0.5 * wide)) / wide, 0.0, 1.0);
}

// Loose stones as small as a pixel is up close, round, so as tall on the picture as they are wide:
// each its own shade, heaped a little so they catch the light from the left, over slow patches.
vec3 stones(vec2 art, vec3 colour) {
    float one = hash(ivec2(floor(art * 24.0)), 41u);
    float big = hash(ivec2(floor(art * 12.0 + 0.37)), 42u);
    vec2 heap = art * 11.0;
    float high = noise(heap, 43u);
    float relief = 0.58 * (noise(heap + vec2(0.55, 0.0), 43u) - high)
        - 0.32 * (noise(heap + vec2(0.0, 0.55), 43u) - high);
    float patches = 0.55 * noise(art * 0.45, 44u) + 0.45 * noise(art * vec2(2.1, 2.9), 45u);
    float shade = 1.0 + 0.17 * (one - 0.5) + 0.14 * (big - 0.5) + 0.55 * relief;
    shade *= 0.88 + 0.24 * patches;
    if (one > 0.955) shade *= 1.16;
    if (one < 0.06) shade *= 0.78;
    vec3 tone = mix(vec3(0.97, 1.0, 1.05), vec3(1.05, 0.99, 0.91), big);
    return colour * shade * tone;
}

// How far across the picture a line along the track `along` sleepers along, or `across` metres
// across, lies from the middle of the pixel at `spot`, x and y, where `step` tells how far along
// and across one pixel shown moves.
float line_at(float to, float from, float per) {
    return (to - from) / (abs(per) > 1e-9 ? per : 1e-9);
}

// How far to move a line that the picture shows `at` pixels across or down for it to lie in the
// middle of a pixel, or `even`ly between two.
// How much a colour of the ground is of something growing, from 0 to 1: grass, meadow, crops or
// jungle, green no less than red and well above blue; not sand, rock, snow or paving.
float growing(vec3 ground) {
    float lit = max(ground.g, 0.02);
    return smoothstep(-0.02, 0.06, (ground.g - ground.r) / lit)
        * clamp((ground.g - ground.b) / lit * 2.5 - 0.3, 0.0, 1.0);
}

float settle(float at, bool even) {
    return (even ? floor(at) + 0.5 : floor(at + 0.5)) - at;
}

// How much of a pixel `wide` across at `x` the gaps `thin` wide between things laid every `apart`
// take: their share of all where they lie closer than pixels do.
float seams(float x, float apart, float thin, float wide) {
    float from = abs(fract(x / apart + 0.5) - 0.5) * apart;
    float line = clamp((0.5 * (thin + wide) - from) / wide, 0.0, min(1.0, thin / wide));
    return mix(line, thin / apart, smoothstep(0.5, 1.1, wide / apart));
}

// What lies between the rails and beside them where a road crosses the track (PAVED): `along`
// metres along the track from the middle of the road, as `far` as it reaches, and `across` metres
// from the middle between the rails, whose tops lie `rail` metres either side of it, `wide` the
// metres a pixel takes each way; `made` of old sleepers laid along the rails, of slabs of concrete
// framed in steel, or of ribbed rubber (railroads.ui.pixel.crossings). The wheels' flanges run in
// a dark gap inside each rail.
vec3 paved(int made, float far, float along, float across, float rail, vec2 wide, vec2 art) {
    float side = abs(across);
    vec3 rgb;
    if (made == @PLANKS@) {
        float row = floor(across / 0.27);
        ivec2 key = ivec2(int(row), int(floor((along + 40.0) / 2.7 + 0.37 * row)));
        float tone = hash(key, 70u), grey = smoothstep(0.35, 1.0, hash(key, 72u));
        float grain = noise(vec2(along * 1.3 + row * 5.1, across * 17.0), 71u);
        rgb = mix(vec3(0.40, 0.31, 0.23), vec3(0.52, 0.49, 0.44), 0.75 * grey);
        rgb *= (0.80 + 0.36 * tone) * (0.84 + 0.30 * grain);
        float gap = seams(across, 0.27, 0.030, wide.y);
        gap = max(gap, seams(along + 40.0 + 0.37 * 2.7 * row, 2.7, 0.045, wide.x));
        rgb = mix(rgb, vec3(0.10, 0.08, 0.07), 0.85 * gap);
    } else if (made == @SLABS@) {
        int slab = int(floor(along / 1.18));
        float tone = hash(ivec2(slab, int(sign(across) * step(rail, side))), 73u);
        rgb = vec3(0.70, 0.685, 0.645) * (0.90 + 0.14 * tone);
        rgb *= 0.92 + 0.15 * noise(art * 11.0, 74u);
        rgb *= 0.90 + 0.16 * noise(art * vec2(1.7, 2.6), 75u);
        rgb = mix(rgb, vec3(0.30, 0.27, 0.25), 0.8 * seams(along, 1.18, 0.07, wide.x));
    } else {
        rgb = vec3(0.235, 0.235, 0.245) * (0.92 + 0.14 * noise(art * 9.0, 76u));
        rgb = mix(rgb, vec3(0.13), 0.55 * seams(across, 0.17, 0.05, wide.y));
        rgb = mix(rgb, vec3(0.08), 0.8 * seams(along, 0.9, 0.05, wide.x));
    }
    float worn = within(rail - 0.30, rail + 0.26, side, wide.y);
    rgb *= 1.0 - 0.14 * worn;
    float flange = within(rail - 0.125, rail + 0.055, side, wide.y);
    float ends = within(far - 0.09, far + 1.0, abs(along), wide.x);
    float rim = within(@PAVED_REACH@ - 0.05, 9.0, side, wide.y);
    rgb = mix(rgb, vec3(0.075, 0.068, 0.062), max(0.92 * flange, 0.6 * max(ends, rim)));
    return rgb;
}

vec4 track(int made, vec2 uv, bool flat_laid, vec2 art, float seed, vec2 spot, vec4 laid,
           float from_end, float told) {
    vec3 below = laid.rgb;
    vec2 right = dFdx(uv), down = dFdy(uv);
    vec2 pixel = max(sqrt(right * right + down * down), vec2(1e-5));
    // How far along and across a pixel shown moves across the picture and down it.
    vec2 across = right * shown, downward = down * shown;
    // Which way over the ground is further out from the track, as x across and y towards the
    // viewer.
    vec2 outward = vec2(right.y, down.y * @TILT@);
    outward *= inversesqrt(max(dot(outward, outward), 1e-12));
    vec2 onward = vec2(-outward.y, outward.x);
    onward *= sign(dot(onward, vec2(right.x, down.x * @TILT@)) + 1e-9);
    // How far along and across the track a step of a metre up moves what is seen, and a shadow.
    vec2 upward = down * @RISE@ * metre;
    vec2 shade = (right * @CAST_X@ + down * @CAST_Y@) * metre;
    float lean = upward.y, fall = shade.y;
    // What lies level with the tops of the rails is seen that much higher than the ballast.
    float level_across = uv.y;
    if (made == @PAVED@) uv.y -= lean * @RAIL_HIGH@;
    // Where track runs straight across the picture or up and down it, its rails and sleepers are
    // moved by less than a pixel to lie in the middles of pixels, so far off they show as sharp
    // lines rather than smeared over two: `level` and `upright` tell how straight it runs so.
    // Rails running across are moved so only where the whole piece is lifted alike (`flat_laid`):
    // on a hill they pass from one row of pixels to the next, where rounding would make them jump.
    float level = 1.0 - smoothstep(0.001, 0.004, abs(across.y) / max(abs(downward.y), 1e-9));
    float upright = 1.0 - smoothstep(0.001, 0.004, abs(downward.y) / max(abs(across.y), 1e-9));
    if (max(abs(across.y), abs(downward.y)) < 1e-6) level = upright = 0.0;
    // The track moved across by `moved` metres to put the middle between the tops of its rails in
    // the middle of a pixel, or between two, as many pixels apart as the rails are, rounded.
    float top_line = -lean * @RAIL_HIGH@;
    float gauge_px = @GAUGE@ / max(abs(level > 0.0 ? downward.y : across.y), 1e-9);
    // From afar two pixels apart at the least, or the two would show as one.
    float apart_px = max(gauge_px > 1.1 ? 2.0 : 1.0, floor(gauge_px + 0.5));
    bool even = mod(apart_px, 2.0) > 0.5;
    float moved = 0.0, settled = flat_laid ? level : 0.0;
    if (settled > 0.0) {
        float y = spot.y + line_at(top_line, uv.y, downward.y);
        moved += settled * settle(y, !even) * downward.y;
    }
    if (upright > 0.0) {
        float x = spot.x + line_at(top_line, uv.y, across.y);
        moved += upright * settle(x, !even) * across.y;
    }
    // The rails, that far apart in pixels where they are moved.
    float squeeze = mix(1.0, apart_px / gauge_px, max(settled, upright));
    float side = abs(uv.y - moved);

    if (made == @BED@) {
        vec3 rgb = stones(art, @BALLAST@);
        float worn = noise(art * vec2(1.3, 1.9), 46u);
        float oiled = 1.0 - smoothstep(0.35, 0.95, side);
        float rusty = 1.0 - smoothstep(0.05, 0.42, abs(side - 0.5 * @GAUGE@));
        rgb *= mix(vec3(1.0), @CRIB@, oiled * (0.55 + 0.6 * worn));
        rgb = mix(rgb, rgb * vec3(1.0, 0.88, 0.76), 0.45 * rusty);
        rgb *= lit(vec3(0.0, 0.0, 1.0), 1.0, 1.0);
        // Tufts of whatever grows round it seed in the shoulders, out beyond the sleepers.
        float green = growing(below);
        float tuft = smoothstep(0.66, 0.8, noise(art * vec2(7.0, 2.6), 60u));
        tuft *= green * smoothstep(1.45, 1.75, side);
        return vec4(mix(rgb, below * (0.8 + 0.25 * noise(art * 14.0, 61u)), 0.85 * tuft), 1.0);
    }
    if (made == @BANK@) {
        vec2 away = outward * sign(uv.y);
        vec3 slope = normalize(vec3(away * @HIGH@, @FOOT@ - @TOP@));
        // Where something grows on the ground under it, the greener that is, its blades creep up
        // over the foot of the ballast in tufts and the earth beside it is trodden bare, with
        // loose stones strewn in it; on paving, sand or snow the ballast ends in a ragged edge.
        float green = growing(below);
        float clump = noise(art * vec2(1.3, 2.2), 47u);
        float blades = noise(art * vec2(16.0, 4.5), 48u);
        float grit = hash(ivec2(floor(art * 12.0)), 41u);
        float ragged = side + mix(0.35, 0.70, green) * (clump - 0.5)
            + 0.55 * green * (blades - 0.5) + 0.12 * (grit - 0.5);
        vec3 rgb = stones(art, @BALLAST@ * vec3(0.98, 0.97, 0.95));
        float foot = smoothstep(@FOOT@ - 0.3, @FOOT@ + 0.05, side);
        rgb *= mix(lit(slope, 1.0, 1.0), lit(vec3(0.0, 0.0, 1.0), 1.0, 0.9), foot);
        float tuft = smoothstep(0.62, 0.78, noise(art * vec2(9.0, 3.2), 62u));
        tuft *= green * smoothstep(@FOOT@ - 0.75, @FOOT@ - 0.25, side);
        rgb = mix(rgb, below * (0.82 + 0.28 * blades), 0.85 * tuft);
        float solid = 1.0 - smoothstep(@FOOT@ - mix(0.12, 0.30, green), @FOOT@ + 0.02, ragged);
        float strewn = step(1.0 - 0.32 * exp(-max(ragged - @FOOT@ + 0.2, 0.0) * 3.5), grit);
        strewn *= step(0.5, mix(1.0, blades, green)) * mix(0.35, 1.0, green);
        solid = max(solid, 0.7 * strewn * (1.0 - smoothstep(@APRON@ - 0.7, @APRON@, side)));
        float earth = 0.45 * green * (1.0 - smoothstep(@FOOT@ - 0.3, @APRON@ - 0.3, ragged));
        earth *= smoothstep(0.25, 0.6, blades + 0.3 * clump);
        vec3 dirt = @DIRT@ * (0.86 + 0.28 * noise(art * 5.0, 49u))
            * lit(vec3(0.0, 0.0, 1.0), 1.0, 0.9);
        float alpha = solid + (1.0 - solid) * earth;
        return vec4(mix(dirt * earth, rgb, solid), alpha);
    }
    if (made == @ROADWAY@) {
        // The road itself, rising to the rails: its own surface in the light its slope has.
        vec3 up = vec3(0.0, 0.0, 1.0);
        float risen = @HIGH@ + @RAIL_HIGH@;
        vec3 slope = uv.y == 0.0 ? up : normalize(vec3(outward * sign(uv.y) * risen, @RAMP@));
        return vec4(below * lit(slope, 1.0, 1.0) / lit(up, 1.0, 1.0), laid.a);
    }
    if (made == @PAVED@) {
        // Told the same way round whichever way each of the two cells' track runs to the road.
        float turned = outward.y > 1e-3 || (outward.y > -1e-3 && outward.x > 0.0) ? 1.0 : -1.0;
        int of = int(floor(told / @MADE_OF@));
        vec2 wide = vec2(pixel.x * @APART@, pixel.y);
        vec3 rgb = paved(of, told - float(of) * @MADE_OF@, from_end * turned,
            (level_across - moved) * turned, 0.5 * @GAUGE@ * squeeze, wide, art);
        return vec4(rgb * lit(vec3(0.0, 0.0, 1.0), 1.0, 1.0), 1.0);
    }
    if (made == @SLEEPERS@) {
        // From afar sleepers closer together than LEAST_RUNGS pixels are drawn two or four as one,
        // which wider take the place of all of them.
        float apart = 1.0 / length(vec2(across.x, downward.x));
        float coarse = clamp(log2(@LEAST_RUNGS@ / apart) - 0.15, 0.0, 3.0);
        float upper = ceil(coarse);
        float finer = upper > 0.0 ? 1.0 - smoothstep(0.0, 0.3, coarse - upper + 1.0) : 0.0;
        vec4 found = vec4(0.0);
        for (int pass = 0; pass < 2; pass++) {
            float weight = pass == 0 ? 1.0 - finer : finer;
            if (weight <= 0.0) continue;
            float together = exp2(upper - float(pass));
            float half_wide = 0.5 * @SLEEPER_SHARE@ * together * (1.0 + @THICKER@ * log2(together));
            vec2 at = vec2(uv.x / together, uv.y - moved);
            float block = 0.0, top = 0.0, shadow = 0.0, near = 0.0;
            float own = 0.0, half_long = 0.0, jog = 0.0;
            for (int n = -1; n <= 1; n++) {
                float index = floor(at.x) + float(n);
                ivec2 key = ivec2(int(index), int(seed * 997.0));
                float middle = (index + 0.5) * together;
                middle += 0.035 * together * (hash(key, 56u) - 0.5) / max(together, 1.0);
                if (level > 0.0) {
                    float x = spot.x + line_at(middle, uv.x, across.x);
                    middle += level * settle(x, false) * across.x;
                }
                if (upright > 0.0) {
                    float y = spot.y + line_at(middle, uv.x, downward.x);
                    middle += upright * settle(y, false) * downward.x;
                }
                float reach = 0.5 * @SLEEPER_LONG@ + 0.10 * (hash(key, 51u) - 0.5);
                float shift = 0.12 * (hash(key, 52u) - 0.5);
                float lo = middle - half_wide, hi = middle + half_wide;
                float cover = 0.0;
                for (int k = 0; k < 3; k++) {
                    vec2 seen = vec2(uv.x, at.y) + upward * @SLEEPER_HIGH@ * 0.5 * float(k);
                    float c = within(lo, hi, seen.x, pixel.x)
                        * within(-reach, reach, seen.y + shift, pixel.y);
                    cover = max(cover, c);
                    if (k == 2) {
                        top += c;
                        if (c > 0.0) { own = index; half_long = reach; jog = shift; }
                    }
                }
                block += cover;
                for (int k = 1; k <= 2; k++) {
                    vec2 cast_from = vec2(uv.x, at.y) - shade * @SLEEPER_HIGH@ * 0.5 * float(k);
                    shadow = max(shadow, within(lo, hi, cast_from.x, pixel.x)
                        * within(-reach, reach, cast_from.y + shift, pixel.y));
                }
                near = max(near, within(lo - 0.06, hi + 0.06, uv.x, pixel.x + 0.15)
                    * within(-reach - 0.07, reach + 0.07, at.y + shift, pixel.y + 0.15));
            }
            block = min(block, 1.0);
            top = min(top, block);
            shadow = max(@SHADED@ * shadow, 0.2 * near);
            ivec2 key = ivec2(int(own), int(seed * 997.0));
            float tone = hash(key, 50u);
            vec2 on = vec2(uv.x, at.y) + upward * @SLEEPER_HIGH@;
            vec2 along_grain = vec2(own * 7.3 + fract(on.x / together) * 3.0, (on.y + jog) * 2.6);
            float grain = noise(along_grain, 53u);
            vec3 wood = @SLEEPER@ * (0.86 + 0.28 * tone) * (0.88 + 0.24 * grain);
            float grey = smoothstep(0.6, 1.0, hash(key, 54u));
            wood = mix(wood, vec3(0.42, 0.40, 0.37) * (0.85 + 0.3 * grain), 0.35 * grey);
            float chair = within(0.5 * @GAUGE@ * squeeze - 0.16, 0.5 * @GAUGE@ * squeeze + 0.16,
                abs(on.y), pixel.y);
            wood = mix(wood, vec3(0.25, 0.16, 0.11), 0.5 * chair);
            vec3 over = wood * lit(vec3(0.0, 0.0, 1.0), 1.0, 1.0);
            // The side of it facing the viewer: its end where that shows, else its long side.
            bool end = abs(on.y + jog) > half_long;
            vec2 turned = end ? outward * sign(on.y) : onward;
            if (turned.y < 0.0) turned = -turned;
            vec3 front = wood * 0.85 * lit(vec3(turned, 0.0), 1.0, 0.78);
            vec3 rgb = mix(front, over, block > 0.0 ? top / block : 1.0);
            found += weight * vec4(rgb * block, block + (1.0 - block) * shadow);
        }
        return found;
    }
    // Where the tops of the two rails lie, across the track.
    float rails[2];
    for (int n = 0; n < 2; n++) {
        rails[n] = moved + top_line + (float(n) - 0.5) * @GAUGE@ * squeeze;
    }
    if (made == @RAIL_SHADE@) {
        float shadow = 0.0;
        for (int n = 0; n < 2; n++) {
            float rail = rails[n] + lean * @RAIL_HIGH@;
            float high = @RAIL_HIGH@;
            float half_foot = 0.5 * @RAIL_FOOT@, half_head = 0.5 * @RAIL_HEAD@;
            float a = min(rail - half_foot, rail - half_head + fall * high);
            float b = max(rail + half_foot, rail + half_head + fall * high);
            shadow += within(a, b, uv.y, pixel.y);
        }
        return vec4(vec3(0.0), @SHADED@ * min(shadow, 1.0));
    }
    // The rails: the foot, the web and the side of the head of each where they face the viewer, and
    // the bright top of its head.
    vec2 facing = outward * (lean > 0.0 ? 1.0 : -1.0);
    vec3 steel = @RUST@ * lit(vec3(facing, 0.0), 1.0, 1.0);
    vec4 sum = vec4(0.0);
    for (int n = 0; n < 2; n++) {
        float rail = rails[n] + lean * @RAIL_HIGH@;
        float wide = 0.5 * @RAIL_FOOT@;
        float low = @SLEEPER_HIGH@, high = low + 0.03;
        float cover = within(rail - wide + min(-lean * low, -lean * high),
                             rail + wide + max(-lean * low, -lean * high), uv.y, pixel.y);
        vec3 rgb = @RUST@ * lit(vec3(0.0, 0.0, 1.0), 1.0, 0.75);
        sum = mix(sum, vec4(rgb, 1.0), cover);
        low = high, high = @RAIL_HIGH@ - 0.05, wide = 0.015;
        cover = within(rail - wide + min(-lean * low, -lean * high),
                       rail + wide + max(-lean * low, -lean * high), uv.y, pixel.y);
        sum = mix(sum, vec4(steel * 0.62, 1.0), cover);
        low = high, high = @RAIL_HIGH@, wide = 0.5 * @RAIL_HEAD@;
        cover = within(rail - wide + min(-lean * low, -lean * high),
                       rail + wide + max(-lean * low, -lean * high), uv.y, pixel.y);
        sum = mix(sum, vec4(steel * 1.1, 1.0), cover);
        // The top gives back the sky: kept a whole line however thin it is seen.
        float least = 0.5 * @LEAST_HEAD@ * pixel.y * shown;
        float middle = rails[n];
        float seen = max(wide, least);
        cover = within(middle - seen, middle + seen, uv.y, pixel.y);
        float bright = mix(@FAINTEST@, 1.0, clamp(wide / least, 0.0, 1.0));
        float sky = 0.93 + 0.12 * noise(vec2(uv.x * 0.19, seed * 50.0 + float(n)), 55u);
        sum = mix(sum, vec4(@SHINE@ * sky, 1.0), cover * bright);
    }
    return sum;
}
"""


def _vector(*values: float) -> str:
    return f"vec{len(values)}({', '.join(glsl_number(float(value)) for value in values)})"


def _paint(colour: tuple[int, int, int]) -> str:
    return _vector(*(channel / 255 for channel in colour))


def track_names() -> dict[str, str]:
    """What the names in TRACK stand for."""
    shape = ribbons.SHAPE
    colours = ribbons.COLOURS
    numbers = {
        "AMBIENT": AMBIENT,
        "AMBIENT_UP": AMBIENT_UP,
        "AMBIENT_FILL": AMBIENT_FILL,
        "SUNLIGHT": SUNLIGHT,
        "TILT": TILT,
        "RISE": RISE,
        "CAST_X": -SUN[0] / SUN[2],
        "CAST_Y": -SUN[1] / SUN[2] * TILT,
        "SHADED": ribbons.SHADED,
        "GAUGE": shape.gauge,
        "SLEEPER_LONG": shape.sleeper_long,
        "SLEEPER_HIGH": shape.sleeper_high,
        "SLEEPER_SHARE": shape.sleeper_wide / ribbons.APART,
        "RAIL_HIGH": shape.sleeper_high + shape.rail_high,
        "RAIL_HEAD": shape.rail_head,
        "RAIL_FOOT": shape.rail_foot,
        "HIGH": shape.bank_high,
        "TOP": shape.bank_top,
        "FOOT": shape.bank_foot,
        "APRON": shape.apron,
        "APART": ribbons.APART,
        "PAVED_REACH": ribbons.PAVED_REACH,
        "RAMP": ribbons.RAMP,
        "MADE_OF": ribbons.MADE_OF,
        "LEAST_RUNGS": ribbons.LEAST_RUNGS,
        "THICKER": ribbons.THICKER,
        "LEAST_HEAD": ribbons.LEAST_HEAD,
        "FAINTEST": ribbons.FAINTEST_HEAD,
    }
    materials = {
        "BED": ribbons.BED,
        "BANK": ribbons.BANK,
        "SLEEPERS": ribbons.SLEEPERS,
        "RAIL_SHADE": ribbons.RAIL_SHADE,
        "RAILS": ribbons.RAILS,
        "ROADWAY": ribbons.ROADWAY,
        "PAVED": ribbons.PAVED,
        "PLANKS": ribbons.PLANKS,
        "SLABS": ribbons.SLABS,
    }
    return (
        {name: glsl_number(float(value)) for name, value in numbers.items()}
        | {name: str(value) for name, value in materials.items()}
        | {
            "SUN": _vector(*SUN),
            "FILL": _vector(*FILL),
            "SUN_TINT": _vector(*SUN_TINT),
            "SHADE_TINT": _vector(*SHADE_TINT),
            "BALLAST": _paint(colours.ballast),
            "CRIB": _vector(*colours.crib),
            "DIRT": _paint(colours.dirt),
            "SLEEPER": _paint(colours.sleeper),
            "RUST": _paint(colours.rust),
            "SHINE": _paint(colours.shine),
        }
    )


def track_source() -> str:
    """The GLSL of `track`, which gives a pixel of the track's own strips its colour,
    premultiplied by how solid it is."""
    source = TRACK
    for name, value in track_names().items():
        source = source.replace(f"@{name}@", value)
    assert "@" not in source, source[source.index("@") : source.index("@") + 40]
    return source
