shader_type spatial;
render_mode specular_disabled;

/// A river after the old game's: shallow turquoise water with low waves in the sun, short crests lying across the picture with
/// a dark trough under each, paler towards its banks and dark blue in the shade of the one before the sun. A strip of sand
/// runs beside it, and over that dry grass goes on into the meadow.
/// UV: how far from the river's middle, less than nothing on one side, and how far along it, in metres. CUSTOM0: which way
/// across it is, and how wide the sand is there.

#include "res://shaders/noise.gdshaderinc"
#include "res://shaders/meadow.gdshaderinc"

uniform vec3 sun = vec3(-0.62, 0.80, 0.34);
/// How much shorter than it is the ground looks that runs away from the camera.
uniform float flat_down = 0.57735;
/// How far the water reaches from its middle.
uniform float wide = 11.3;
/// How much of the dry grass the band draws itself, from afar where it does not stand as cards.
uniform float painted = 0.0;

/// An art pixel of the old game, whose crests and swells are measured in them.
const float ART = 2.28;
const vec3 WATER = vec3(0.0420, 0.2230, 0.2720);
const vec3 DEEPER = vec3(0.0270, 0.1650, 0.2280);
const vec3 PALE = vec3(0.1500, 0.3550, 0.3650);
const vec3 SHADED = vec3(0.0150, 0.0980, 0.1900);
/// What even water in the shade gives back of the bright land round it.
const vec3 GIVEN = vec3(0.0110, 0.0020, 0.0);
/// Light and dark on the water are more of green and blue than of red.
const vec3 LIVELY = vec3(1.0, 1.75, 2.2);
/// How a crest lightens the water and its trough darkens it, from the sky's light alone and then from the sun's.
const vec3 CREST = vec3(0.05, 0.38, 0.42);
const vec3 SUNLIT = vec3(0.10, 0.72, 0.80);
const vec3 SAND = vec3(0.4100, 0.3700, 0.1080);
const vec3 WET_SAND = vec3(0.1900, 0.1620, 0.0620);
const vec3 DRY = vec3(0.2950, 0.3480, 0.0770);
const vec3 STONE = vec3(0.4000, 0.3700, 0.2900);
/// How much of the sun and of the sky water shows, brighter in the shade than ground is.
const vec2 WATERY = vec2(0.80, 1.30);

varying vec3 world;
varying vec3 bank;
varying vec3 out_way;
varying float lit;
varying float straight;
varying vec3 crested;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	bank = NORMAL;
	out_way = CUSTOM0.xyz;
}

/// How well something `size` metres big shows where a pixel is `dot_size` metres.
float shows(float size, float dot_size) {
	return smoothstep(0.9, 2.2, size / dot_size);
}

/// Four numbers by chance for a box.
vec4 chances(vec2 p) {
	vec4 q = fract(p.xyxy * vec4(0.1031, 0.1030, 0.0973, 0.1099));
	q += dot(q, q.wzxy + 33.33);
	return fract((q.xxyz + q.yzzw) * q.zywx);
}

/// How noise rises across and down.
vec2 slope(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	vec2 u = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	vec2 b = vec2(hash21(i + vec2(1.0, 0.0)), hash21(i + vec2(0.0, 1.0)));
	float c = a - b.x - b.y + hash21(i + vec2(1.0, 1.0));
	return 6.0 * f * (1.0 - f) * (b - a + c * u.yx);
}

/// How the low waves rise.
vec2 waves(vec2 p) {
	mat2 long_way = mat2(vec2(0.86, 0.51), vec2(-0.51, 0.86)) / 7.3;
	mat2 short_way = mat2(vec2(0.62, -0.78), vec2(0.78, 0.62)) / 3.3;
	return slope(long_way * p + 41.0) * long_way + 0.5 * slope(short_way * p + 17.0) * short_way;
}

/// Crests across the picture, each light with a dark trough under it and thinning out to its ends, one to a box `box` wide and
/// high in most of them, and a few of them glint. `s`: where on the picture; `thick`: half of how thick a crest is; `seed`:
/// which of them.
float crests(vec2 s, vec2 box, float thick, float seed) {
	vec2 q = s / box;
	// no crest reaches further than half a box aside, or up out of its own
	vec2 c = floor(q - vec2(0.5, 1.0));
	float sum = 0.0;
	for (int k = 0; k < 4; k++) {
		vec2 g = c + vec2(float(k & 1), float(k >> 1));
		vec4 luck = chances(g + seed);
		vec2 at = (g + vec2(luck.y, 0.2 + 0.6 * luck.z)) * box;
		float u = (s.x - at.x) / (box.x * (0.13 + 0.30 * luck.w));
		if (luck.x > 0.7 || abs(u) >= 1.0) {
			continue;
		}
		float taper = 1.0 - u * u;
		float own = thick * (0.65 + 0.5 * luck.x) * (0.35 + 0.65 * taper);
		float bend = own * 1.6 * (fract(luck.y * 7.1 + luck.z * 3.7) - 0.5) * u;
		float v = (s.y - at.y + bend) / own;
		float bright = luck.x < 0.03 ? 1.0 + 1.6 * exp(-u * u * 14.0) : 0.75 + 0.7 * luck.x;
		sum += taper * (bright * exp(-v * v * (v < 0.0 ? 3.4 : 1.3)) - 0.62 * exp(-(v - 1.9) * (v - 1.9) * 0.9));
	}
	return sum;
}

/// Stones that lie on the sand, one to a square of 0.42 m in some of them: how much of a spot one covers, how much light it
/// takes there, and how much of the light its shade leaves the sand beside it.
vec3 pebbles(vec2 p, float dot_size, vec2 sunward) {
	const float APART = 0.42;
	vec2 c = floor(p / APART - 0.5);
	vec3 all = vec3(0.0, 1.0, 1.0);
	for (int k = 0; k < 4; k++) {
		vec2 g = c + vec2(float(k & 1), float(k >> 1));
		vec4 luck = chances(g + 301.0);
		if (luck.x > 0.22) {
			continue;
		}
		float r = 0.035 + 0.10 * pow(luck.w, 2.5);
		vec2 v = (p - (g + 0.3 + 0.4 * luck.yz) * APART) / r;
		v.x *= 0.75 + 0.5 * fract(luck.y * 7.1);
		float soft = clamp(0.7 * dot_size / r, 0.05, 0.6);
		float on = 1.0 - smoothstep(1.0 - soft, 1.0 + soft, length(v));
		if (on > all.x) {
			all.xy = vec2(on, (0.86 + 0.34 * dot(v, sunward)) * (0.8 + 0.5 * fract(luck.z * 7.1)));
		}
		all.z = min(all.z, 0.45 + 0.55 * smoothstep(0.75, 1.35, length(v + 0.45 * sunward)));
	}
	return all;
}

/// The water at a spot: `q` where that is as the camera stands, `wet` how far from its edge. `ridge`: how high it stands in a
/// crest there, or how low in a trough.
vec3 water_at(vec2 p, vec2 q, float wet, float dot_size, vec2 away, vec2 sunward, out float ridge) {
	vec2 s = vec2(q.x, q.y * flat_down);
	float light = clamp(1.0 + 0.72 * dot(waves(p), sunward), 0.77, 1.22);
	float fine = shows(0.333 * ART * 0.5, dot_size);
	if (fine > 0.0) {
		light *= 1.0 + 0.10 * fine * (vnoise(s / vec2(2.0, 0.333) / ART + 5.0) - 0.5);
	}
	ridge = 0.0;
	float big = shows(0.30, dot_size);
	if (big > 0.0) {
		// crests are never quite straight
		s.y += 0.11 * (vnoise(s * vec2(0.8, 1.6) + 3.0) - 0.5);
		ridge = big * crests(s, vec2(4.0, 0.5) * ART, 0.072 * ART, 81.0);
	}
	float small = shows(0.10, dot_size);
	if (small > 0.0) {
		light *= 1.0 + 0.13 * small * (vnoise(s / vec2(1.5, 0.17) + 71.0) - 0.5);
		s.y += 0.035 * (vnoise(s * vec2(3.1, 4.0) + 9.0) - 0.5);
		ridge += 0.45 * small * crests(s + 3.1, vec2(1.7, 0.19) * ART, 0.022 * ART, 181.0);
	}
	vec3 water = mix(WATER, DEEPER, 0.45 * smoothstep(2.0, wide, wet + 2.4 * (vnoise(p / 9.0) - 0.5)));
	// how far the shade of the bank and its grass reaches over the water
	float shade = max(dot(away, sunward), 0.0);
	float reach = 3.9 * shade + 0.001;
	if (wet < reach + 1.6) {
		shade *= 1.0 - smoothstep(0.35 * reach, reach, wet + 2.4 * (vnoise(p / 3.1 + 31.0) - 0.5) + 0.7 * (vnoise(p / 1.1 + 57.0) - 0.5));
	} else {
		shade = 0.0;
	}
	water = mix(water, PALE, 0.55 * (1.0 - smoothstep(0.2, 3.4, wet)) * (1.0 - 0.75 * shade));
	water = mix(water, SHADED, 0.85 * shade);
	water *= pow(vec3(light), LIVELY) * exp(CREST * ridge);
	// through the last of it the sand shows
	return mix(water, WET_SAND * 1.15, 0.6 * (1.0 - smoothstep(0.0, 0.5, wet)));
}

void fragment() {
	vec2 p = world.xz;
	vec2 q = p;
	if (meadow_turn != 0.0) {
		float c = cos(meadow_turn);
		float s = sin(meadow_turn);
		q = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
	}
	float dot_size = length(vec2(dFdx(q.x), dFdy(q.x)));
	float off = abs(UV.x);
	vec2 sunward = normalize(sun.xz);
	float shore = wide + 1.1 * (vnoise(p / 5.2) - 0.5) + 0.5 * (vnoise(p / 1.7 + 9.0) - 0.5) + 0.22 * (vnoise(p / 0.55 + 3.0) - 0.5);
	float wet = shore - off;
	float edge = max(dot_size, 0.05);
	float under = smoothstep(-0.5 * edge, 0.5 * edge, wet);

	vec3 water = vec3(0.0);
	crested = vec3(1.0);
	if (under > 0.0) {
		float ridge;
		water = water_at(p, q, wet, dot_size, out_way.xy * sign(UV.x), sunward, ridge);
		crested = mix(crested, exp(SUNLIT * ridge), smoothstep(0.0, 0.3, wet));
	}

	vec3 land = vec3(0.0);
	float bare = 1.0;
	vec2 shone = vec2(1.0);
	if (under < 1.0) {
		Turf grows = turf(p);
		vec3 ground = max(texture(meadow_colours, (p - meadow_lo) / meadow_size).rgb, vec3(0.01));
		float dry = 1.0 - smoothstep(4.2, 6.4, -wet + 1.6 * (vnoise(p / 2.3 + 13.0) - 0.5));
		vec3 grass = mix(grows.colour, grows.colour / ground * DRY, 0.85 * dry);
		shone = vec2(grows.sun, grows.sky);
		if (painted > 0.0) {
			overgrow(texture(meadow_tufts, q / PATCH, -0.4) * painted, dry, DRY * 1.1, dot_size, grass, shone);
		}
		// blades that catch the light lean out over the sand
		float blade = SUNNY * shone.x + (1.0 - SUNNY) * shone.y;
		bare = 1.0 - smoothstep(-0.18, 0.18, -wet - out_way.z + 0.55 * (blade - 1.0) + 1.1 * (vnoise(p / 1.5 + 7.0) - 0.5));
		vec3 sand = SAND;
		if (bare > 0.0) {
			float grain = vnoise(p * 9.0) - 0.5;
			float grit = (hash21(floor(p * 31.0)) - 0.5) * shows(0.04, dot_size);
			sand *= 1.0 + 0.16 * grain + 0.14 * grit + 0.22 * (vnoise(p / 1.9 + 21.0) - 0.5);
			sand = mix(sand, WET_SAND, 1.0 - smoothstep(0.10, 0.65, -wet + 0.25 * grain));
			float near = shows(0.13, dot_size);
			if (near > 0.0) {
				vec3 stone = pebbles(p, dot_size, sunward);
				sand = mix(sand, mix(sand * stone.z, STONE * stone.y, stone.x), near);
			}
		}
		land = mix(grass, sand, bare);
		shone = mix(shone, vec2(1.0), bare);
	}

	ALBEDO = mix(land, water, under);
	EMISSION = GIVEN * under;
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(bank, vec3(0.0, 1.0, 0.0), under), 0.0)).xyz);
	AO = mix(shone.y, WATERY.y, under);
	AO_LIGHT_AFFECT = 0.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	lit = mix(shone.x, WATERY.x, under);
	straight = bare * (1.0 - under);
}

void light() {
	// grass takes its light wrapped round as in the ground's own shader, water as level ground does, sand straight
	float falls = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += mix(max(falls + 1.0, 0.0) * 0.25, max(falls, 0.0) * 0.584, straight) * ATTENUATION * lit * crested * LIGHT_COLOR / PI;
}
