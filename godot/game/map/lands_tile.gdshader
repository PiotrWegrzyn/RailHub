shader_type canvas_item;
render_mode unshaded, blend_disabled;

/// What the grounds of hot, cold and dry lands are drawn from (lands.gdshaderinc), as the Python game drew them
/// (ground_glsl.py), but once for squares that repeat without a seam.
/// `which` 0 gives four patterns of patches over 1024 metres of the plain, and 1 over as much of it the dunes as they are
/// seen: how they are lit, where gravel lies between them, how clear the ripples on them are and where their sand is pale.
/// The others are of 146 metres of the picture: 2 stones and 4 ferns, each how they are lit, the number of its own below which
/// one is there, the shade it throws and what it covers; 3 the ripples of sand, hummocks of moss, crusts of lichen and the
/// cracks of dried clay.

#include "res://game/map/tile_noise.gdshaderinc"

uniform int which = 0;

/// How many cells of the map, and how many of the Python game's art pixels, the two squares are wide.
const float CELLS = 1024.0 / 73.0;
const float WIDE = 64.0;

/// The same place on squares that lie aslant, so that what is made of both shows the squares of neither.
vec2 aslant(vec2 on) {
	return vec2(on.x + on.y, on.y - on.x);
}

float patches(vec2 on, float size, float seed) {
	return 0.55 * repeated(on, vec2(round(CELLS / size)), seed) + 0.28 * repeated(aslant(on), vec2(round(CELLS / size / 0.66)), seed + 1.0) + 0.17 * repeated(on, vec2(round(CELLS / size / 0.21)), seed + 2.0);
}

float bumps(vec2 on, vec2 size, float seed) {
	return repeated(on, max(round(vec2(WIDE) / size), vec2(1.0)), seed);
}

/// Dunes the wind heaped, so many across the square and down it: how the sand is lit, less than nothing on their steep sides
/// in the shade.
float dune(vec2 on, vec2 many, float seed, float most) {
	float size = 1.0 / length(many);
	float strays = 0.62 * (repeated(on, vec2(round(0.53 / size)), seed) - 0.5) + 0.2 * (repeated(on, vec2(round(1.67 / size)), seed + 1.0) - 0.5);
	float u = dot(on, many) + 0.86 * strays + 1.6 * repeated(on, vec2(round(0.29 / size)), seed + 2.0);
	float part = fract(u);
	// each is as high all the way across as at its crest
	vec2 crest_at = on - (part - 0.68) * many * size * size;
	float heaped = smoothstep(0.28, 0.62, repeated(crest_at, vec2(round(0.87 / size)), seed + 3.0));
	float high = most * heaped;
	// the steep side runs out to a point where a dune ends
	float crest = mix(0.96, 0.68 + 0.1 * (repeated(crest_at, vec2(round(1.43 / size)), seed + 4.0) - 0.5), smoothstep(0.0, 0.7, heaped));
	if (part < crest) {
		float t = part / crest;
		// the light goes over a crest rather than ending there
		return mix(high * 0.44 * t * t, 0.0, smoothstep(0.975, 1.0, t));
	}
	float t = (part - crest) / (1.0 - crest);
	return -high * (0.8 - 0.62 * smoothstep(0.35, 1.0, t)) * smoothstep(0.0, 0.05, t) * (1.0 - smoothstep(0.80, 1.0, t));
}

vec4 dunes(vec2 on) {
	float open = smoothstep(0.42, 0.60, repeated(on, vec2(5.0), 91.0) + 0.25 * (repeated(on, vec2(16.0), 92.0) - 0.5));
	float gravel = smoothstep(0.54, 0.68, patches(on, 0.7, 94.0)) * (1.0 - smoothstep(0.05, 0.35, open));
	float big = dune(on, vec2(12.0, 7.0), 101.0, open);
	float small = dune(on, vec2(30.0, 17.0), 111.0, 0.5 * (1.0 - 0.6 * open));
	float lit = big + small * (1.0 - gravel) * mix(1.0, 0.3, smoothstep(0.0, 0.2, -big));
	return vec4(0.5 + 0.5 * clamp(lit, -1.0, 1.0), gravel, (1.0 - gravel) * mix(1.0, 0.35, smoothstep(0.05, 0.2, -big)), patches(on, 1.1, 121.0));
}

/// Stones in boxes of their own, those that lie wherever any do on top.
vec4 stones(vec2 on) {
	vec2 many = vec2(92.0, 130.0);
	vec2 box = vec2(WIDE) / many;
	vec2 a = on * WIDE;
	vec2 c = floor(on * many);
	vec4 found = vec4(0.5, 1.0, 0.0, 0.0);
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = c + vec2(float(i), float(j));
			vec2 own = mod(g, many) + 400.0;
			float rank = hash21(own + 3.0);
			vec2 at = (g + vec2(hash21(own + 17.0), hash21(own + 29.0))) * box;
			float r = box.x * (0.2 + 0.28 * hash21(own + 41.0));
			vec2 d = (a - at) / vec2(r, r * 0.72);
			float turn = atan(d.y, d.x);
			float edge = 1.0 + 0.2 * sin(turn * 3.0 + 6.0 * hash21(own + 53.0)) + 0.12 * sin(turn * 5.0 + 9.0 * hash21(own + 67.0));
			float cover = 1.0 - smoothstep(0.88, 1.04, length(d) / edge);
			float shade = smoothstep(1.15, 0.6, length(d - vec2(0.55, 0.4)));
			if (cover > 0.0 && (found.a == 0.0 || rank < found.g)) {
				found = vec4(0.5 + 0.5 * (0.55 * (-d.x * 0.6 - d.y * 0.9) + 0.4 * (hash21(own + 79.0) - 0.4)), rank, max(shade, found.b), cover);
			} else if (found.a == 0.0 && shade > found.b) {
				found = vec4(0.5, rank, shade, 0.0);
			}
		}
	}
	return found;
}

float ripple(vec2 on, float many, float seed) {
	float size = 1.0 / many;
	float strays = 2.2 * (repeated(on, vec2(round(0.2 * many)), seed) - 0.5) + 0.8 * repeated(on, vec2(round(0.09 * many)), seed + 1.0);
	float part = fract(on.x * many + on.y * round(0.6 * many) + strays);
	return part < 0.66 ? part / 0.66 - 0.35 : (part - 0.66) / 0.34 * 1.2 - 1.0;
}

float hummocky(vec2 on, float size, float seed) {
	return bumps(on, vec2(size, size / 1.5), seed) + 0.5 * bumps(on, vec2(size, size / 1.5) * 0.45, seed + 1.0);
}

/// How near a place lies to the gap between two of the plates dried clay breaks into.
float cracks(vec2 on) {
	vec2 many = vec2(80.0, 120.0);
	vec2 q = on * many + 0.4 * (bumps(on, vec2(0.5), 141.0) - 0.5);
	vec2 c = floor(q);
	float nearest = 99.0;
	float next = 99.0;
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = c + vec2(float(i), float(j));
			vec2 own = mod(g, many) + 600.0;
			float far = length(g + vec2(hash21(own + 7.0), hash21(own + 91.0)) - q);
			next = far < nearest ? nearest : min(next, far);
			nearest = min(nearest, far);
		}
	}
	return 1.0 - smoothstep(0.02, 0.14, next - nearest);
}

/// Round cushions of lichen, some wide and some small: from 1 in the middle of one down to nothing at its rim.
float cushions(vec2 on) {
	vec2 many = vec2(150.0, 220.0);
	vec2 q = on * many;
	vec2 c = floor(q);
	float most = 0.0;
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = c + vec2(float(i), float(j));
			vec2 own = mod(g, many) + 1000.0;
			float r = mix(0.35, 1.0, hash21(own + 13.0));
			most = max(most, 1.0 - length(g + vec2(hash21(own + 7.0), hash21(own + 91.0)) - q) / r);
		}
	}
	return most;
}

vec4 mats(vec2 on) {
	float sand = 0.2 * ripple(on, 43.0, 151.0) + 0.18 * ripple(on, 152.0, 155.0) + 0.4 * (bumps(on, vec2(0.07), 158.0) - 0.5);
	float size = 0.75;
	float e = 0.15 * size;
	float here = hummocky(on, size, 161.0);
	float moss = -((hummocky(on + vec2(e, 0.0) / WIDE, size, 161.0) - here) * 0.6 + (hummocky(on + vec2(0.0, e / 1.5) / WIDE, size, 161.0) - here) * 0.8) / e * size;
	float crust = 0.75 * cushions(on) + 0.25 * bumps(on, vec2(0.07, 0.05), 172.0);
	return vec4(0.5 + 0.5 * sand, 0.5 + 0.5 * clamp(moss, -1.0, 1.0), crust, cracks(on));
}

/// Rosettes of ferns and broad leaves, those that grow wherever any do on top.
vec4 ferns(vec2 on) {
	vec2 many = vec2(38.0, 61.0);
	vec2 box = vec2(WIDE) / many;
	vec2 a = on * WIDE;
	vec2 c = floor(on * many);
	vec4 found = vec4(0.5, 1.0, 0.0, 0.0);
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = c + vec2(float(i), float(j));
			vec2 own = mod(g, many) + 800.0;
			float rank = hash21(own + 3.0);
			vec2 root = (g + vec2(hash21(own + 17.0), hash21(own + 29.0))) * box;
			float r = box.x * (0.42 + 0.22 * hash21(own + 41.0));
			float shade = smoothstep(1.05, 0.4, length((a - root - vec2(0.3, 0.16) * r) / (vec2(1.0, 0.6) * r)));
			vec2 d = (a - root) / vec2(r, 0.66 * r);
			float m = length(d);
			bool broad = hash21(own + 53.0) < 0.4;
			float leaves = broad ? 6.0 : 9.0;
			float turn = (atan(d.y, d.x) / TAU + hash21(own + 67.0)) * leaves;
			float leaf = floor(turn);
			float off = (fract(turn) - 0.5) * 2.0;
			float of = hash21(own + vec2(leaf * 11.0, 5.0));
			float most = 0.72 + 0.28 * of;
			float wide = broad ? 0.95 * sqrt(max(sin(PI * min(m / most, 1.0)), 0.0)) : 0.8 * (1.0 - 0.75 * m / most);
			float cover = m > most ? 0.0 : 1.0 - smoothstep(wide - 0.16, wide + 0.02, abs(off));
			if (cover > 0.3 && (found.a == 0.0 || rank < found.g)) {
				float axis = ((leaf + 0.5) / leaves - hash21(own + 67.0)) * TAU;
				float lit = -0.42 * cos(axis) - 0.5 * sin(axis) + 0.25 * sign(off) * (sin(axis) * 0.5 - cos(axis) * 0.6) + 0.5 * (m - 0.45) + 0.3 * (of - 0.5);
				lit += (abs(off) < 0.12 ? 0.2 : 0.0) + (broad ? 0.0 : 0.25 * (fract(m * 9.0 + abs(off) * 1.5) - 0.5));
				found = vec4(0.5 + 0.5 * clamp(lit, -0.9, 1.0), rank, max(shade, found.b), cover);
			} else if (found.a == 0.0 && shade > found.b) {
				found = vec4(0.5, rank, shade, 0.0);
			}
		}
	}
	return found;
}

void fragment() {
	COLOR = which == 0 ? vec4(patches(UV, 0.55, 211.0), patches(UV, 0.45, 221.0), patches(UV, 0.35, 231.0), patches(UV, 0.27, 241.0))
		: which == 1 ? dunes(UV) : which == 2 ? stones(UV) : which == 3 ? mats(UV) : ferns(UV);
}
