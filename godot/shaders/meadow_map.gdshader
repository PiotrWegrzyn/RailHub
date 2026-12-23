shader_type canvas_item;
render_mode unshaded, blend_disabled;

/// Where the meadow is lush, dry and in flower, drawn once for the whole map after the old game's rules: broad
/// patches of short, long and dry grass over low rolling ground, and drifts of one flower after another.
/// `which` 0 gives the ground's colour and, in alpha, how long the grass is; 1 gives how thick tufts, tall grass in seed
/// and flowers stand and which flowers: each tuft and clump has a number of its own, below which it is there.

#include "res://shaders/noise.gdshaderinc"

uniform int which = 0;
uniform vec2 lo;
uniform vec2 size;
/// Which of the map's big squares have short, trodden grass.
uniform sampler2D trodden : filter_nearest, repeat_disable, hint_default_black;
uniform vec2 grid_centre;
uniform vec2 half_extent = vec2(1.0);
uniform float big_size = 72.0;
uniform vec2 sun = vec2(-0.62, 0.34);

const float CELL = 73.0;
/// Before the light: on the screen they come out as the old game's grass, (122, 152, 74), (104, 141, 66) and (146, 156, 86).
const vec3 GRASS = vec3(115.0, 152.0, 67.0) / 255.0;
const vec3 LUSH = vec3(91.0, 134.0, 58.0) / 255.0;
const vec3 DRY = vec3(145.0, 159.0, 79.0) / 255.0;
const vec3 PALER = vec3(1.34, 1.26, 1.12);
const vec3 DARKER = vec3(0.46, 0.56, 0.60);

float n2(vec2 p, float wide, float seed) {
	return vnoise(p / wide + vec2(seed * 3.71 + 50.0, seed * 1.13 + 50.0));
}

float patches(vec2 p, float wide, float seed) {
	return 0.55 * n2(p, wide, seed) + 0.28 * n2(p, wide * 0.47, seed + 1.0) + 0.17 * n2(p, wide * 0.21, seed + 2.0);
}

vec3 tone(vec3 c, float k) {
	return k < 0.0 ? mix(c, c * DARKER, min(-k, 1.0)) : mix(c, min(c * PALER + 0.015, 1.0), min(k, 1.0));
}

float rolls(vec2 p) {
	vec2 w = p + 0.35 * vec2(n2(p, 1.3, 1.0) - 0.5, n2(p, 1.3, 2.0) - 0.5);
	float fold = 1.0 - abs(2.0 * n2(w, 0.95, 4.0) - 1.0);
	float folded = smoothstep(0.34, 0.66, n2(w, 1.7, 7.0));
	return 0.9 * n2(w, 2.1, 3.0) + 0.34 * folded * fold * fold + 0.17 * n2(w, 0.42, 5.0) + 0.06 * n2(w, 0.17, 6.0);
}

float feet(vec2 at) {
	vec2 v = at - grid_centre;
	vec2 q = vec2(v.x - v.y, v.x + v.y) * 0.70710678 + half_extent;
	float total = 0.0;
	for (int i = 0; i < 16; i++) {
		vec2 near = q + (vec2(float(i % 4), float(i / 4)) - 1.5) * 1.6;
		vec2 on = near / (2.0 * half_extent);
		total += on.x > 0.0 && on.y > 0.0 && on.x < 1.0 && on.y < 1.0 ? texture(trodden, on).r : 0.0;
	}
	return total / 16.0;
}

void fragment() {
	vec2 at = lo + UV * size;
	vec2 p = at / CELL;
	float worn = feet(at);
	float lush = smoothstep(0.42, 0.62, patches(p, 0.55, 11.0)) * (1.0 - 0.75 * worn);
	float dry = smoothstep(0.52, 0.72, patches(p, 0.45, 21.0)) * (1.0 - 0.5 * worn);
	if (which == 0) {
		float e = 0.07;
		vec2 rise = vec2(rolls(p + vec2(e, 0.0)) - rolls(p - vec2(e, 0.0)), rolls(p + vec2(0.0, e)) - rolls(p - vec2(0.0, e))) / (2.0 * e);
		float faces = dot(rise, sun);
		vec3 c = mix(mix(GRASS, LUSH, lush), DRY, 0.8 * dry);
		float spots = patches(p, 0.055, 101.0) - 0.5;
		COLOR = vec4(tone(c, clamp(0.36 * faces, -0.4, 0.4) + 0.45 * spots), lush * (1.0 - 0.6 * dry));
	} else {
		float wild = mix(1.0, 0.14, worn);
		float drift = smoothstep(0.5, 0.72, patches(p, 0.3, 61.0)) * wild;
		float tall = smoothstep(0.44, 0.62, 0.55 * patches(p, 0.17, 81.0) + 0.45 * n2(p, 0.045, 85.0)) * (0.5 + 0.5 * lush);
		float tufts = smoothstep(0.40, 0.66, 0.45 * patches(p, 0.12, 91.0) + 0.55 * n2(p, 0.036, 95.0) + 0.16 * (lush - 0.5));
		COLOR = vec4(clamp((0.08 + 0.92 * tufts) * wild, 0.0, 1.0), clamp((0.03 + tall) * wild, 0.0, 1.0), drift, n2(p, 0.8, 73.0));
	}
}
