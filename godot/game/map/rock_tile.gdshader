shader_type canvas_item;
render_mode unshaded, blend_disabled;

/// What bare rock and snow look like up close, as the Python game drew them (MEADOW_DETAIL of ground_glsl.py): blocks of
/// four sizes with fissures between the biggest, but drawn once for a square of the picture that repeats without a seam.
/// Red is how the faces of the blocks are lit, green how dark the fissures are, blue the soft relief of the snow and alpha
/// how the edges of rock and snow fray.

#include "res://shaders/noise.gdshaderinc"

/// How wide the square is by the Python game's art pixels, of 2.28 metres each.
const float WIDE = 64.0;
/// How many blocks of each size fit across and down, how far a row of them leans over from the bottom to the top, whole
/// blocks as well, how deep their faces are cut, and how dark the fissures round them are.
const vec2 MANY[4] = vec2[4](vec2(10.0, 4.0), vec2(24.0, 11.0), vec2(53.0, 36.0), vec2(139.0, 93.0));
const float LEAN[4] = float[4](2.0, -4.0, 6.0, -11.0);
const float DEEP[4] = float[4](0.72, 0.74, 0.30, 0.22);
const float FISSURE[2] = float[2](0.40, 0.26);

float bumps(vec2 a, float size, float seed) {
	float many = max(round(WIDE / size), 1.0);
	vec2 on = a / WIDE * many;
	vec2 i = floor(on);
	vec2 f = fract(on);
	vec2 u = f * f * (3.0 - 2.0 * f);
	vec2 own = vec2(seed * 3.71 + 50.0, seed * 1.13 + 50.0);
	vec2 near = mod(i, many) + own;
	vec2 past = mod(i + 1.0, many) + own;
	return mix(mix(hash21(near), hash21(vec2(past.x, near.y)), u.x), mix(hash21(vec2(near.x, past.y)), hash21(past), u.x), u.y);
}

/// The block a place lies on: how it is lit, and how dark the fissure beside it is.
vec2 block(vec2 a, int size) {
	vec2 many = MANY[size];
	vec2 q = a / WIDE * many;
	q.x += LEAN[size] * a.y / WIDE;
	vec2 c = floor(q);
	float nearest = 99.0;
	float next = 99.0;
	vec2 id = c;
	vec2 from = vec2(0.0);
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = c + vec2(float(i), float(j));
			// a row of blocks past the bottom goes on at the top so many blocks further
			vec2 own = vec2(mod(g.x - LEAN[size] * floor(g.y / many.y), many.x), mod(g.y, many.y)) + float(size) * 311.0;
			vec2 o = g + vec2(hash21(own + 7.0), hash21(own + 91.0));
			float far = length(o - q);
			if (far < nearest) {
				next = nearest;
				nearest = far;
				id = own;
				from = q - o;
			} else if (far < next) {
				next = far;
			}
		}
	}
	vec2 tilt = vec2(hash21(id + 23.0), hash21(id + 41.0)) - 0.5;
	float lit = DEEP[size] * (-tilt.x * 1.5 - tilt.y * 0.8 - 0.45 * from.y - 0.35 * from.x);
	float dark = 0.0;
	if (size < 2) {
		dark = step(0.62, hash21(id + 67.0)) * FISSURE[size] * (1.0 - smoothstep(0.0, 0.3 * many.x / WIDE, next - nearest));
	}
	return vec2(lit, dark);
}

void fragment() {
	vec2 a = UV * WIDE;
	vec2 w = a + vec2(1.5 * (bumps(a, 2.9, 1.0) - 0.5), 1.2 * (bumps(a, 3.7, 2.0) - 0.5)) + 0.34 * vec2(bumps(a, 0.75, 3.0) - 0.5, bumps(a, 0.75, 4.0) - 0.5);
	float lit = 0.3 * (bumps(a, 0.13, 5.0) - 0.5);
	float dark = 0.0;
	for (int size = 0; size < 4; size++) {
		vec2 one = block(w, size);
		lit += one.x;
		dark = max(dark, one.y);
	}
	float relief = 0.16 * (bumps(a - vec2(0.5), 2.2, 6.0) - bumps(a + vec2(0.5), 2.2, 6.0)) + 0.10 * (bumps(a - vec2(0.14), 0.6, 7.0) - bumps(a + vec2(0.14), 0.6, 7.0));
	float edge = 0.50 * (bumps(a, 1.7, 8.0) - 0.5) + 0.35 * (bumps(a, 0.55, 9.0) - 0.5) + 0.20 * (bumps(a, 0.16, 10.0) - 0.5);
	COLOR = vec4(0.5 + 0.25 * lit, dark, 0.5 + 2.0 * relief, 0.5 + edge);
}
