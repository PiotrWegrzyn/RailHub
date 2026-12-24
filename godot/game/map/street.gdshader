shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, specular_disabled, cull_disabled;

/// The roads along the sides of town cells and the ground between them, of the pavings the look trial's
/// districts lie on (shaders/cover.gdshader). A cell is drawn in wedges, one from its middle to each of its
/// sides; each knows what runs along its own side, along the two beside it, and away from its two corners.
/// UV: how far along its side from the middle of that, and how far in from it.
/// CUSTOM0: what runs along its side, the one before and the one after it, and the ground it is laid with.
/// CUSTOM1: how far in from the side before it and how far along that from their corner, then from the one after.
/// CUSTOM2: what leaves its first corner and its second, how long its side is by halves, and which way that runs.

#include "res://game/map/lots.gdshaderinc"

uniform sampler2DArray paving : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
/// The noise of the ground (look.gd), a bump to every unit in its second colour.
uniform sampler2D rough : filter_linear_mipmap, repeat_enable;
/// How much of the light the pictures' lightest point gives back.
uniform float light = 1.3;

const vec3 DRY = vec3(0.235, 0.232, 0.075);
const vec3 LANE = vec3(1.02, 1.0, 0.94);
const vec3 CARRIAGEWAY = vec3(0.76, 0.79, 0.77);
const vec3 SQUARE = vec3(1.02, 1.05, 0.98);
const vec3 LAWN = vec3(1.66, 1.72, 2.2);
const vec3 KERB = vec3(0.50, 0.475, 0.43);
const vec3 PAINT = vec3(0.62, 0.61, 0.56);
const float MOWN = 1.6;

const int TRACK = 1;
const int SETTS = 2;
const int STREET = 3;
const int ASPHALT = 4;
/// Added to these where a minor river runs under the road, or over a track.
const int OVER_WATER = 8;
const int MOWN_GROUND = 1;
const int PAVED_GROUND = 2;

/// In the picture of the pavings: how far each repeats and how ragged its edge is, in metres.
const int COURSES = 0;
const int SMALL_SETTS = 2;
const int FLAGS = 3;
const int GRASS = 5;
const int EARTH = 6;
const int TAR = 7;
const float REPEAT[8] = float[](8.4, 8.4, 8.4, 7.2, 6.0, 8.4, 8.4, 6.0);
const float RAGGED[8] = float[](0.5, 0.5, 0.35, 0.1, 0.12, 0.35, 0.0, 0.0);

/// From the middle of a road: how far a lane of earth goes and where its ruts lie, how far setts and
/// carriageways go, and how wide a pavement is and its kerb.
const float LANE_HALF = 1.95;
const float RUT = 0.78;
/// How far from the middle of a minor river a lane fords comes down to the water, and how far from there it is wet.
const float FORD = 4.8;
const float WET = 2.4;
const float CARRIAGE = 4.38;
const float WALK = 1.75;
const float STONE = 0.32;
/// How round the corners of blocks are.
const float ROUND = 3.6;
/// How far from a side with no road along it the ground of a town ends, as its shore lies there.
const float SHORE = 9.5;

varying vec2 spot;
varying flat ivec4 runs;
varying flat vec4 leaves;
varying vec4 beside;

void vertex() {
	spot = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	runs = ivec4(CUSTOM0 + 0.5);
	beside = CUSTOM1;
	leaves = CUSTOM2;
}

float bumps(vec2 p) {
	return texture(rough, p / 64.0).g;
}

float joined(float a, float b, float r) {
	float h = max(r - abs(a - b), 0.0) / r;
	return max(a, b) + h * h * r * 0.25;
}

/// How near the middle of the nearest road of the kinds from `low` to `high` a spot lies, less than nothing for how
/// far, corners between two of them rounded by `r`; minus a hundred for none. `off`: how far it lies from the road
/// along its side, from the ones beside that and from its two corners.
float nearness(vec4 off, float along, int low, int high, float r) {
	float found = -100.0;
	ivec3 here = runs.xyz & ivec3(OVER_WATER - 1);
	if (here.x >= low && here.x <= high) {
		found = -along;
	}
	if (here.y >= low && here.y <= high) {
		found = beside.y >= 0.0 ? joined(found, -off.x, r) : max(found, -off.x);
	}
	if (here.z >= low && here.z <= high) {
		found = beside.w >= 0.0 ? joined(found, -off.y, r) : max(found, -off.y);
	}
	if (int(leaves.x) >= low && int(leaves.x) <= high) {
		found = max(found, -off.z);
	}
	if (int(leaves.y) >= low && int(leaves.y) <= high) {
		found = max(found, -off.w);
	}
	return found;
}

/// How far in from the nearest side with no road along it a spot lies.
float from_shore(vec4 off, float along) {
	ivec3 here = runs.xyz & ivec3(OVER_WATER - 1);
	float found = here.x == 0 ? along : 100.0;
	found = min(found, here.y == 0 ? off.x : 100.0);
	return min(found, here.z == 0 ? off.y : 100.0);
}

void lay(inout vec4 all, vec3 colour, float cover) {
	all = vec4(colour * cover, cover) + all * (1.0 - cover);
}

void pave(inout vec4 all, int which, float deep, float pixel, vec3 tint) {
	if (deep < -0.6) {
		return;
	}
	vec4 seen = texture(paving, vec3(spot / REPEAT[which], float(which)));
	float cover = smoothstep(-0.6 * pixel, 0.6 * pixel, deep - (seen.a - 0.35) * RAGGED[which]);
	lay(all, seen.rgb * light * (0.9 + 0.2 * bumps(spot * 0.16 + float(which) * 7.0)) * tint, cover);
}

/// Setts in courses across the road that runs along the side.
void pave_across(inout vec4 all, float deep, float pixel, vec3 tint) {
	if (deep < -0.6) {
		return;
	}
	float c = cos(leaves.w);
	float s = sin(leaves.w);
	mat2 turned = mat2(vec2(c, -s), vec2(s, c)) / REPEAT[COURSES];
	vec4 seen = textureGrad(paving, vec3(turned * spot, float(COURSES)), turned * dFdx(spot), turned * dFdy(spot));
	float cover = smoothstep(-0.6 * pixel, 0.6 * pixel, deep - (seen.a - 0.35) * RAGGED[COURSES]);
	lay(all, seen.rgb * light * (0.9 + 0.2 * bumps(spot * 0.16)) * tint, cover);
}

/// A lane of trodden earth, two ruts in it and grass between them, down to the water it fords. `dry`: how far from the
/// middle of that a spot lies.
void tread(inout vec4 all, float from_middle, float dry, float pixel) {
	float wandering = from_middle + (bumps(spot * 0.13 + 41.0) - 0.5) * 0.5;
	float deep = min(1.0 - abs(wandering - 0.95), dry - FORD);
	float bare = deep + (bumps(spot * 0.45) - 0.5) * 0.7 + (bumps(spot * 1.7 + 5.0) - 0.5) * 0.45;
	if (bare < -0.7) {
		return;
	}
	vec3 ground = texture(paving, vec3(spot / REPEAT[EARTH], float(EARTH))).rgb * light * LANE;
	float blade = (bumps(spot * vec2(9.0, 13.0)) - 0.5) * 0.5 + (bumps(spot * vec2(27.0, 21.0)) - 0.5) * 0.3;
	blade *= 1.0 - smoothstep(0.04, 0.14, pixel);
	float cover = smoothstep(-0.10 - pixel, 0.10 + pixel, bare + blade);
	ground *= 0.84 + 0.32 * bumps(spot * 0.3 + 11.0);
	ground *= mix(0.86, 1.0, smoothstep(0.0, 0.5, bare));
	ground *= mix(0.62, 1.0, smoothstep(FORD, FORD + WET, dry));
	float in_rut = 0.24 - abs(wandering - RUT);
	ground *= 1.0 - 0.36 * smoothstep(-0.14, 0.16, in_rut + (bumps(spot * 0.8 + 3.0) - 0.5) * 0.24);
	float wet = 0.55 * in_rut + 1.5 * (bumps(spot * 0.31 + 31.0) - 0.885);
	float water = smoothstep(0.0, 0.05 + 0.5 * pixel, wet);
	ground = mix(ground, mix(vec3(0.13, 0.12, 0.10), vec3(0.19, 0.22, 0.23), smoothstep(0.0, 0.16, wet)), water);
	lay(all, DRY, 0.55 * smoothstep(-0.7, 0.1, bare));
	lay(all, ground, cover);
}

/// How much of a line so wide covers a spot so far from its middle.
float line(float aside, float half_wide, float pixel) {
	float wide = max(half_wide, 0.3 * pixel);
	return (1.0 - smoothstep(wide - 0.5 * pixel, wide + 0.5 * pixel, abs(aside))) * min(1.0, half_wide / wide);
}

/// A row of long stones along a kerb, from its street side on, but where another road comes in (`shut` 0).
void border(inout vec4 all, float from_street, float along, float pixel, float wide, float shut) {
	float cover = line(from_street - wide * 0.5, wide * 0.5, pixel) * shut;
	float stone = floor(along / 1.15);
	float joint = line((fract(along / 1.15) - 0.5) * 1.15, 0.03, pixel);
	vec3 seen = KERB * (0.86 + 0.24 * fract(sin(stone * 12.9898 + leaves.w * 78.233) * 43758.5453));
	lay(all, seen * (1.0 - 0.45 * joint), cover);
}

void fragment() {
	float pixel = max(length(fwidth(spot)), 0.02);
	vec2 p = UV;
	vec4 all = vec4(0.0);

	float first = length(vec2(p.x + leaves.z, p.y));
	float second = length(vec2(p.x - leaves.z, p.y));
	vec4 off = vec4(beside.y >= 0.0 ? beside.x : first, beside.w >= 0.0 ? beside.z : second, first, second);
	float from_street = -nearness(off, p.y, STREET, ASPHALT, ROUND);
	float from_setts = -nearness(off, p.y, SETTS, SETTS, ROUND);
	float from_track = -nearness(off, p.y, TRACK, TRACK, 1.5);
	float inside = min(min(from_street - CARRIAGE - WALK, from_setts - CARRIAGE), from_track - LANE_HALF - 0.9);
	inside = min(inside, from_shore(off, p.y) - SHORE);
	// a street is open to the setts and the lanes that come into it, and setts are to lanes
	float no_lane = smoothstep(-pixel, pixel, from_track - LANE_HALF);
	float no_road = no_lane * smoothstep(-pixel, pixel, from_setts - CARRIAGE);

	if (runs.w == MOWN_GROUND) {
		float swath = abs(fract(spot.x / (2.0 * MOWN)) * 2.0 - 1.0) - 0.5;
		pave(all, GRASS, inside, pixel, LAWN * (1.0 + 0.09 * clamp(swath * 2.0 * MOWN / (0.12 + pixel), -1.0, 1.0)));
	} else if (runs.w == PAVED_GROUND) {
		pave(all, SMALL_SETTS, inside, pixel, SQUARE);
		float ring = length(vec2(p.x, leaves.z * sqrt(3.0) - p.y)) - 14.4;
		pave(all, FLAGS, 0.38 - abs(ring), pixel, vec3(1.0));
		pave(all, FLAGS, min(inside, 0.7 - inside), pixel, vec3(1.0));
	}
	if (from_street < CARRIAGE + WALK + 0.8) {
		pave(all, FLAGS, CARRIAGE + WALK - from_street, pixel, vec3(1.0));
	}
	if (from_track < 4.0) {
		tread(all, from_track, (runs.x & OVER_WATER) != 0 ? abs(p.x) : 100.0, pixel);
	}
	if (from_setts < CARRIAGE + 0.8) {
		pave_across(all, CARRIAGE - from_setts, pixel, vec3(1.0));
		border(all, from_setts - CARRIAGE + STONE, p.x, pixel, STONE, no_lane);
	}
	if (from_street < CARRIAGE + 0.8) {
		vec3 worn = vec3(1.0 - 0.3 * smoothstep(-0.35, 0.25, 0.3 - abs(from_street - CARRIAGE + 0.5) + 0.3 * (bumps(spot * 0.7) - 0.5)));
		ivec3 kinds = runs.xyz & ivec3(OVER_WATER - 1);
		bool tarred = max(max(kinds.x, max(kinds.y, kinds.z)), int(max(leaves.x, leaves.y))) == ASPHALT;
		if (tarred) {
			pave(all, TAR, CARRIAGE - from_street, pixel, worn * mix(1.0, 0.86, smoothstep(0.55, 0.75, bumps(spot * 0.21 + 9.0))));
			float dash = line(abs(mod(p.x, 6.0) - 3.0), 1.5, pixel) * step(abs(p.x), leaves.z - CARRIAGE - 1.5) * line(p.y, 0.07, pixel);
			all.rgb = mix(all.rgb, PAINT * all.a, kinds.x == ASPHALT ? dash * (0.6 + 0.4 * bumps(spot * 3.0)) : 0.0);
		} else {
			pave_across(all, CARRIAGE - from_street, pixel, worn * CARRIAGEWAY);
		}
		border(all, from_street - CARRIAGE, p.x, pixel, STONE, no_road);
		all.rgb *= 1.0 - 0.45 * line(from_street - CARRIAGE + 0.07, 0.09, pixel) * no_road;
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	int of = whose(spot, false);
	all *= of == BEYOND ? 0.0 : 1.0;
	ALBEDO = all.rgb / max(all.a, 0.004) * (of == OWNED ? 1.0 : 0.42);
	ALPHA = all.a;
	PREMUL_ALPHA_FACTOR = all.a;
	ROUGHNESS = 1.0;
}
