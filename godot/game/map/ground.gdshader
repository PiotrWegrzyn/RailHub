shader_type spatial;
render_mode specular_disabled;

/// The land of the map. Every corner of every cell knows how much of each land meets there; the noise
/// here makes their edges wander, so that no wood or shore follows the cells.
/// COLOR: how much wood, dry land, rock and water there is. UV: how much of the wild grass is missing, as in towns, and whether
/// the cell is not the player's.
/// UV2: how hot, less than nothing for how cold.

#include "res://game/map/meadow.gdshaderinc"
#include "res://game/map/lots.gdshaderinc"

/// How much of a wood the ground draws itself, from where its trees are too small to stand.
uniform float woods_flat = 0.0;
/// Towards the sun.
uniform vec3 sun = vec3(0.0, 1.0, 0.0);
/// What shows where there is no land.
uniform vec3 nothing : source_color = vec3(0.0);

/// A square of PATCH metres of short tufts, of tall ones and of flowers, as they are seen from where the camera is: how light
/// they are, how dry, the number of each and what they cover (../../meadow_far.gd).
uniform sampler2D meadow_tufts : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D meadow_stalks : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D meadow_blooms : filter_linear_mipmap_anisotropic, repeat_enable;
/// How much of them the ground draws itself, the rest standing as cards.
uniform float meadow_far = 1.0;

const float PATCH = 64.0;
const vec3 DAISY = vec3(0.922, 0.863, 0.631);
const vec3 BUTTERCUP = vec3(0.939, 0.640, 0.010);
const vec3 POPPY = vec3(0.730, 0.042, 0.019);
const vec3 CLOVER = vec3(0.423, 0.138, 0.617);
/// How much lighter than the mean of its petals a posy is drawn from afar, where only the lit ones count.
const float LIT = 1.35;

const vec3 CROWNS = vec3(0.040, 0.090, 0.018);
const vec3 STRAWY = vec3(0.330, 0.300, 0.110);
const vec3 SANDY = vec3(0.560, 0.430, 0.220);
const vec3 MOSSY = vec3(0.200, 0.215, 0.090);
const vec3 ROCK = vec3(0.235, 0.220, 0.200);
const vec3 SNOW = vec3(0.800, 0.830, 0.870);
const vec3 SHORE = vec3(0.420, 0.360, 0.170);
const vec3 WATER = vec3(0.042, 0.200, 0.250);
const vec3 DEEP_WATER = vec3(0.024, 0.120, 0.180);
/// The short turf on the tops of hills, and how much brighter and darker than on the plain it is on their two sides.
const vec3 BARE = vec3(0.305, 0.365, 0.105);
const float SIDES = 0.85;

varying vec3 world;
varying vec3 lies;
varying float sunny;

vec3 bloom_colour(float kind) {
	return kind < 0.42 ? DAISY : kind < 0.58 ? BUTTERCUP : kind < 0.68 ? POPPY : CLOVER;
}

/// Lays what grows on a patch over the ground, of whose colour `land` it is, where its own number is less than how much of
/// it grows there. `dot_size` is how many metres a pixel is wide.
void overgrow(vec4 tuft, float many, vec3 land, float dot_size, inout Turf here) {
	if (tuft.a < 0.002) {
		return;
	}
	float cover = tuft.a * smoothstep(0.0, 0.14, many - tuft.b / tuft.a) * meadow_far;
	// from further off their tips and their feet run together, so they are drawn apart
	float lit = 0.07 + 0.95 * tuft.r / tuft.a * MOST;
	lit = max(mix(lit, 1.45 * lit - 0.18, smoothstep(0.05, 0.20, dot_size)), 0.05);
	here.sun = mix(here.sun, lit, cover);
	here.sky = mix(here.sky, lit, cover);
	here.colour = mix(here.colour, mix(land * DEEP * blade_tint(vec2(lit)), STRAW, tuft.g / tuft.a), cover);
}

void grow_over(vec2 p, vec3 land, float kind, float open, float dot_size, inout Turf here) {
	vec3 grows = texture(meadow_grows, p / LIE).rgb * open;
	float c = cos(meadow_turn);
	float s = sin(meadow_turn);
	vec2 patch = vec2(p.x * c - p.y * s, p.x * s + p.y * c) / PATCH;
	overgrow(texture(meadow_tufts, patch, -0.4), grows.r, land, dot_size, here);
	overgrow(texture(meadow_stalks, patch, -0.4), grows.g, land, dot_size, here);
	vec4 bloom = texture(meadow_blooms, patch, -0.7);
	if (bloom.a > 0.002) {
		float own = bloom.g / bloom.a;
		// each posy still shows when it is a dot, but whole meadows do not turn the colour of their flowers from further off
		float afar = smoothstep(0.036, 0.09, dot_size);
		float cover = min(bloom.a * mix(1.5, mix(2.4, 1.1, smoothstep(0.28, 0.75, dot_size)), afar), 1.0);
		cover *= smoothstep(0.0, 0.14, grows.b - own) * meadow_far;
		here.colour = mix(here.colour, bloom_colour(kind + 0.1 * (own - 0.5)), cover);
		vec2 lit = bloom.r / bloom.a * 1.8 * mix(1.0, LIT, afar) * BLOOMING;
		here.sun = mix(here.sun, lit.x, cover);
		here.sky = mix(here.sky, lit.y, cover);
	}
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	lies = NORMAL;
}

void fragment() {
	vec2 p = world.xz;
	float dot_size = length(vec2(dFdx(p.x), dFdy(p.x))) + length(vec2(dFdx(p.y), dFdy(p.y)));
	float close = 1.0 - smoothstep(0.5, 3.0, dot_size);
	float wide = clouds(p / 47.0) - 0.47;
	float fine = bumps(p / 6.0) - 0.5;
	vec4 lie = broadly(texture(meadow_lie, p / LIE), p);
	float lush = lushness(lie);
	float trodden = UV.x;

	vec3 land = meadow_colour(lie);
	vec3 meadow = land;
	float hot = max(UV2.x, 0.0);
	float cold = max(-UV2.x, 0.0);
	float dry = smoothstep(0.35, 0.65, COLOR.g + 0.55 * wide + 0.12 * fine);
	land = mix(land, mix(mix(STRAWY, SANDY, hot), MOSSY, cold), dry);
	float wood = woodiness(COLOR.r, wide, fine);
	land = mix(land, mix(litter(p), CROWNS * (0.55 + 1.1 * bumps(p / 7.0)), woods_flat), wood);
	float rocky = smoothstep(0.40, 0.60, COLOR.b + 0.35 * wide + 0.10 * fine);
	float hilly = smoothstep(0.0, 2.0, world.y) * (1.0 - rocky);
	float bare = hilly * (1.0 - wood) * smoothstep(3.0, 11.0, world.y + 6.0 * wide);
	land = mix(land, BARE * (0.9 + 0.2 * bumps(p / 5.0)), 0.7 * bare);
	Turf here = grown(p, land, mix(lush, 0.1, max(max(dry, wood), max(bare, 0.75 * trodden))));
	if (meadow_far > 0.0) {
		float open = open_meadow(COLOR, world.y, wide, fine) * (1.0 - trodden);
		if (open > 0.0) {
			grow_over(p, meadow, lie.a, open, length(vec2(dFdx(p.x), dFdy(p.x))) * 1.2, here);
		}
	}
	here.colour *= 1.0 + SIDES * hilly * (dot(normalize(lies), sun) - sun.y);

	if (rocky > 0.0) {
		vec3 rock = ROCK * (0.55 + 0.9 * clouds(p / 9.0) + 0.35 * close * (bumps(p / 0.8) - 0.5));
		rock = mix(rock, land, 0.55 * smoothstep(0.86, 0.97, lies.y) * (1.0 - smoothstep(18.0, 34.0, world.y)));
		rock = mix(rock, SNOW, smoothstep(42.0, 52.0, world.y + 26.0 * wide) * smoothstep(0.55, 0.75, lies.y));
		here = Turf(mix(here.colour, rock, rocky), mix(here.sun, 1.9, rocky), mix(here.sky, 1.0, rocky));
	}

	float wet = COLOR.a + 0.14 * wide + 0.04 * fine - 0.585;
	float edge = max(fwidth(wet), 0.004);
	float under = smoothstep(-edge, edge, wet);
	float shore = smoothstep(-0.09, -0.03, wet) * (1.0 - under);
	here.colour = mix(here.colour, SHORE * (0.85 + 0.3 * bumps(p / 1.3)), shore);
	here.sun = mix(here.sun, 1.7, shore);
	here.sky = mix(here.sky, 1.0, shore);
	if (under > 0.0) {
		float ripple = bumps(p / vec2(3.1, 1.9)) + 0.5 * bumps(p / vec2(1.2, 0.8) + 7.0) - 0.75;
		vec3 water = mix(WATER, DEEP_WATER, smoothstep(0.02, 0.32, wet)) * (1.0 + 0.30 * close * ripple + 0.25 * wide);
		here = Turf(mix(here.colour, water, under), mix(here.sun, 1.6, under), mix(here.sky, 1.15, under));
	}

	vec3 seen = here.colour;
	int of = whose(p, UV.y > 0.5);
	if (of == UNOWNED) {
		seen = unowned(seen);
	} else if (of == BEYOND) {
		seen = vec3(0.0);
		EMISSION = nothing;
	}
	ALBEDO = seen;
	sunny = here.sun;
	AO = here.sky;
	AO_LIGHT_AFFECT = 0.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(lies), 0.0)).xyz);
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT) + 1.0, 0.0) * 0.25 * ATTENUATION * sunny * LIGHT_COLOR / PI;
}
