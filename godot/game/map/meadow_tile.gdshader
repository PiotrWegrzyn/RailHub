shader_type canvas_item;
render_mode unshaded, blend_disabled;

/// Where a meadow is lush, dry and in flower, after the look trial's (shaders/meadow_map.gdshader), but drawn once for
/// a square of TILE metres that repeats without a seam, so that it covers a map of any size.
/// `which` 0 gives how lush and how dry it is, how light and which flowers bloom there; 1 gives how thick tufts, tall
/// grass in seed and flowers stand: each has a number of its own, below which it is there.

#include "res://shaders/noise.gdshaderinc"

uniform int which = 0;

const float TILE = 1024.0;
const float CELL = 73.0;
const vec2 SUN = vec2(-0.62, 0.34);

/// Noise with bumps about `wide` cells wide, as many of them as fit the square whole.
float n2(vec2 p, float wide, float seed) {
	float many = max(round(TILE / CELL / wide), 1.0);
	vec2 on = p * CELL / TILE * many;
	vec2 i = floor(on);
	vec2 f = fract(on);
	vec2 u = f * f * (3.0 - 2.0 * f);
	vec2 own = vec2(seed * 3.71 + 50.0, seed * 1.13 + 50.0);
	vec2 a = mod(i, many) + own;
	vec2 b = mod(i + 1.0, many) + own;
	return mix(mix(hash21(a), hash21(vec2(b.x, a.y)), u.x), mix(hash21(vec2(a.x, b.y)), hash21(b), u.x), u.y);
}

float patches(vec2 p, float wide, float seed) {
	return 0.55 * n2(p, wide, seed) + 0.28 * n2(p, wide * 0.47, seed + 1.0) + 0.17 * n2(p, wide * 0.21, seed + 2.0);
}

float rolls(vec2 p) {
	vec2 w = p + 0.35 * vec2(n2(p, 1.3, 1.0) - 0.5, n2(p, 1.3, 2.0) - 0.5);
	float fold = 1.0 - abs(2.0 * n2(w, 0.95, 4.0) - 1.0);
	float folded = smoothstep(0.34, 0.66, n2(w, 1.7, 7.0));
	return 0.9 * n2(w, 2.1, 3.0) + 0.34 * folded * fold * fold + 0.17 * n2(w, 0.42, 5.0) + 0.06 * n2(w, 0.17, 6.0);
}

void fragment() {
	vec2 p = UV * TILE / CELL;
	float lush = smoothstep(0.42, 0.62, patches(p, 0.55, 11.0));
	if (which == 0) {
		float dry = smoothstep(0.52, 0.72, patches(p, 0.45, 21.0));
		const float NEAR = 0.07;
		vec2 rise = vec2(rolls(p + vec2(NEAR, 0.0)) - rolls(p - vec2(NEAR, 0.0)), rolls(p + vec2(0.0, NEAR)) - rolls(p - vec2(0.0, NEAR))) / (2.0 * NEAR);
		float light = clamp(0.36 * dot(rise, SUN), -0.4, 0.4) + 0.45 * (patches(p, 0.055, 101.0) - 0.5);
		COLOR = vec4(lush, dry, 0.5 + 0.5 * light, n2(p, 0.8, 73.0));
	} else {
		float drift = smoothstep(0.5, 0.72, patches(p, 0.3, 61.0));
		float tall = smoothstep(0.44, 0.62, 0.55 * patches(p, 0.17, 81.0) + 0.45 * n2(p, 0.045, 85.0)) * (0.5 + 0.5 * lush);
		float tufts = smoothstep(0.40, 0.66, 0.45 * patches(p, 0.12, 91.0) + 0.55 * n2(p, 0.036, 95.0) + 0.16 * (lush - 0.5));
		COLOR = vec4(0.08 + 0.92 * tufts, min(0.03 + tall, 1.0), drift, 1.0);
	}
}
