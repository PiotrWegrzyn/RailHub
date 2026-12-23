shader_type spatial;
render_mode specular_disabled;

/// The land of the map. Every corner of every cell knows how much of each land meets there; the noise
/// here makes their edges wander, so that no wood or shore follows the cells.
/// COLOR: how much wood, dry land, rock and water there is. UV: how trodden the ground of a town is, and
/// whether the land is not the player's yet. UV2: how hot, less than nothing for how cold.

#include "res://game/map/turf.gdshaderinc"

/// How much of a wood the ground draws itself, from where its trees are too small to stand.
uniform float woods_flat = 0.0;
/// Towards the sun.
uniform vec3 sun = vec3(0.0, 1.0, 0.0);

const vec3 LITTER = vec3(0.080, 0.105, 0.030);
const vec3 CROWNS = vec3(0.040, 0.090, 0.018);
const vec3 STRAWY = vec3(0.330, 0.300, 0.110);
const vec3 SANDY = vec3(0.560, 0.430, 0.220);
const vec3 MOSSY = vec3(0.200, 0.215, 0.090);
const vec3 ROCK = vec3(0.235, 0.220, 0.200);
const vec3 SNOW = vec3(0.800, 0.830, 0.870);
const vec3 EARTH = vec3(0.300, 0.250, 0.150);
const vec3 SHORE = vec3(0.420, 0.360, 0.170);
const vec3 WATER = vec3(0.042, 0.200, 0.250);
const vec3 DEEP = vec3(0.024, 0.120, 0.180);
/// The short turf on the tops of hills, and how much brighter and darker than on the plain it is on their two sides.
const vec3 BARE = vec3(0.305, 0.365, 0.105);
const float SIDES = 0.85;

varying vec3 world;
varying vec3 lies;
varying float sunny;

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
	float lush = lushness(p);

	vec3 land = meadow_colour(lush);
	float hot = max(UV2.x, 0.0);
	float cold = max(-UV2.x, 0.0);
	float dry = smoothstep(0.35, 0.65, COLOR.g + 0.55 * wide + 0.12 * fine);
	land = mix(land, mix(mix(STRAWY, SANDY, hot), MOSSY, cold), dry);
	float wood = smoothstep(0.42, 0.58, COLOR.r + 0.5 * wide + 0.10 * fine);
	land = mix(land, mix(LITTER * (0.8 + 0.8 * bumps(p / 2.3)), CROWNS * (0.55 + 1.1 * bumps(p / 7.0)), woods_flat), wood);
	float trodden = UV.x * smoothstep(-0.25, 0.25, wide + 0.4 * fine + 0.1);
	land = mix(land, EARTH * (0.85 + 0.3 * bumps(p / 1.7)), 0.55 * trodden);
	float rocky = smoothstep(0.40, 0.60, COLOR.b + 0.35 * wide + 0.10 * fine);
	float hilly = smoothstep(0.0, 2.0, world.y) * (1.0 - rocky);
	float bare = hilly * (1.0 - wood) * smoothstep(3.0, 11.0, world.y + 6.0 * wide);
	land = mix(land, BARE * (0.9 + 0.2 * bumps(p / 5.0)), 0.7 * bare);
	Turf here = grown(p, land, mix(lush, 0.1, max(max(max(dry, wood), trodden), bare)));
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
		vec3 water = mix(WATER, DEEP, smoothstep(0.02, 0.32, wet)) * (1.0 + 0.30 * close * ripple + 0.25 * wide);
		here = Turf(mix(here.colour, water, under), mix(here.sun, 1.6, under), mix(here.sky, 1.15, under));
	}

	vec3 seen = here.colour;
	if (UV.y > 0.5) {
		seen = mix(vec3(dot(seen, vec3(0.3, 0.6, 0.1))), seen, 0.55) * 0.42;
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
