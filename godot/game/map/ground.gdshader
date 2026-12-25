shader_type spatial;
render_mode specular_disabled;

/// The land of the map. Every corner of every cell knows how much of each land meets there; the noise
/// here makes their edges wander, so that no wood or shore follows the cells.
/// COLOR: how much wood, dry land, rock and water there is. UV: how much of the wild grass is missing, as in parks, and whether
/// the cell is not the player's.
/// UV2: how hot, less than nothing for how cold, and how squarely the land beside the water there stands before the sun.

#include "res://game/map/meadow.gdshaderinc"
#include "res://game/map/water.gdshaderinc"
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
/// The short turf on the tops of hills, and how much brighter and darker than on the plain it is on their two sides.
const vec3 BARE = vec3(0.305, 0.365, 0.105);
const float SIDES = 0.85;
/// How far from its edge the water is deepest, and how far the shade of a bank before the sun falls on it, in metres.
const float WIDE = 11.3;
const float SHADE = 3.9;

varying vec3 world;
varying vec3 lies;
varying float sunny;
varying vec3 crested;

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

void grow_over(vec2 p, vec3 land, float kind, float open, float by_water, float dot_size, inout Turf here) {
	vec3 grows = max(texture(meadow_grows, p / LIE).rgb, vec3(by_water, 0.0, 0.0)) * open;
	vec2 patch = turned(p) / PATCH;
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
	float wet = COLOR.a > 0.3 ? how_wet(p, COLOR.a, wide, fine) : -ACROSS;
	float by_water = wet > -9.0 ? dried(p, -wet) : 0.0;
	vec3 meadow = mix(land, BANK * 1.1, 0.85 * by_water);
	land = mix(land, BANK, 0.85 * by_water);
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
		float open = open_meadow(p, COLOR, world.y, wide, fine) * (1.0 - trodden);
		if (open > 0.0) {
			grow_over(p, meadow, lie.a, open, by_water, length(vec2(dFdx(p.x), dFdy(p.x))) * 1.2, here);
		}
	}
	here.colour *= 1.0 + SIDES * hilly * (dot(normalize(lies), sun) - sun.y);

	if (rocky > 0.0) {
		vec3 rock = ROCK * (0.55 + 0.9 * clouds(p / 9.0) + 0.35 * close * (bumps(p / 0.8) - 0.5));
		rock = mix(rock, land, 0.55 * smoothstep(0.86, 0.97, lies.y) * (1.0 - smoothstep(18.0, 34.0, world.y)));
		rock = mix(rock, SNOW, smoothstep(42.0, 52.0, world.y + 26.0 * wide) * smoothstep(0.55, 0.75, lies.y));
		here = Turf(mix(here.colour, rock, rocky), mix(here.sun, 1.9, rocky), mix(here.sky, 1.0, rocky));
	}

	crested = vec3(1.0);
	EMISSION = vec3(0.0);
	if (wet > -9.0) {
		vec2 sunward = normalize(sun.xz);
		float edge = max(0.36 * dot_size, 0.05);
		float under = smoothstep(-0.5 * edge, 0.5 * edge, wet);
		if (under < 1.0) {
			float sandy = sand_shows(p, -wet, beach(p), here);
			if (sandy > 0.0) {
				here = Turf(mix(here.colour, sand_at(p, -wet, sunward, 0.36 * dot_size), sandy), mix(here.sun, 1.25, sandy), mix(here.sky, 1.0, sandy));
			}
		}
		if (under > 0.0) {
			vec3 water = water_at(p, wet, WIDE, UV2.y, SHADE, sunward, 0.36 * dot_size, crested);
			here = Turf(mix(here.colour, water, under), mix(here.sun, WATERY.x, under), mix(here.sky, WATERY.y, under));
			crested = mix(vec3(1.0), crested, under);
			EMISSION = GIVEN * under;
		}
	}

	vec3 seen = here.colour;
	int of = whose(p, UV.y > 0.5);
	if (of == UNOWNED) {
		seen = unowned(seen);
		EMISSION *= 0.42;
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
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT) + 1.0, 0.0) * 0.25 * ATTENUATION * sunny * crested * LIGHT_COLOR / PI;
}
