/// The ground of the map as whatever lies on it sees it: a mat of grass blades in the colour of the land,
/// the light of the pictures it is made of already in it. It stands in for the look trial's meadow
/// (shaders/meadow.gdshaderinc), whose maps cover one small layout, wherever a shader asks for `turf`.

#include "res://shaders/noise.gdshaderinc"

/// Noise drawn ahead, repeating without a seam: soft clouds of many sizes, then plain bumps, both as big
/// as they are asked for. The ground covers the whole window, so it can't work its noise out each time.
uniform sampler2D rough : filter_linear_mipmap, repeat_enable;

const float CLOUDS = 8.0;
const float BUMPS = 64.0;

uniform sampler2D meadow_nap : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float meadow_turn = 0.0;

const float NAP = 16.0;
const float SUNNY = 0.6;
const float MOST = 2.6;
const vec3 GRASS = vec3(0.171, 0.314, 0.056);
const vec3 LUSH = vec3(0.105, 0.238, 0.042);
const vec3 DRY = vec3(0.283, 0.347, 0.078);
const vec3 LITTER = vec3(0.080, 0.105, 0.030);
const vec3 EARTH = vec3(0.300, 0.250, 0.150);

/// How much of a wood and of a town the ground is under what asks for `turf`.
uniform vec2 beneath = vec2(0.0);

struct Turf {
	vec3 colour;
	float sun;
	float sky;
};

/// Blades in the light are yellower than those in the shade.
vec3 blade_tint(vec2 light) {
	float l = SUNNY * light.x + (1.0 - SUNNY) * light.y;
	return mix(vec3(0.84, 0.97, 1.06), vec3(1.12, 1.02, 0.84), smoothstep(0.3, 1.7, l));
}

float clouds(vec2 p) {
	return texture(rough, p / CLOUDS).r;
}

float bumps(vec2 p) {
	return texture(rough, p / BUMPS).g;
}

/// How lush the grass grows, in soft patches.
float lushness(vec2 p) {
	return clamp(1.5 * clouds(p / 95.0) - 0.25 + 0.35 * (bumps(p / 11.0) - 0.5), 0.0, 1.0);
}

vec3 meadow_colour(float lush) {
	return lush > 0.5 ? mix(GRASS, LUSH, lush * 2.0 - 1.0) : mix(DRY, GRASS, lush * 2.0);
}

/// Grass of a colour, short where it is not lush.
Turf grown(vec2 p, vec3 land, float lush) {
	float c = cos(meadow_turn);
	float s = sin(meadow_turn);
	vec2 q = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
	vec4 nap = texture(meadow_nap, q / NAP);
	vec2 light = mix(nap.rg, nap.ba, smoothstep(0.15, 0.85, lush)) * MOST;
	return Turf(land * blade_tint(light), light.x, light.y);
}

/// Whether the floor of a wood lies there, where so much of the land around is one.
float woodiness(float share, float wide, float fine) {
	return smoothstep(0.42, 0.58, share + 0.5 * wide + 0.10 * fine);
}

/// The same of the trodden ground of a town.
float troddenness(float share, float wide, float fine) {
	return 0.55 * share * smoothstep(-0.25, 0.25, wide + 0.4 * fine + 0.1);
}

vec3 litter(vec2 p) {
	return LITTER * (0.8 + 0.8 * bumps(p / 2.3));
}

vec3 earth(vec2 p) {
	return EARTH * (0.85 + 0.3 * bumps(p / 1.7));
}

Turf turf(vec2 p) {
	float wide = clouds(p / 47.0) - 0.47;
	float fine = bumps(p / 6.0) - 0.5;
	float lush = lushness(p);
	float wood = beneath.x > 0.0 ? woodiness(beneath.x, wide, fine) : 0.0;
	float trodden = troddenness(beneath.y, wide, fine);
	vec3 land = mix(mix(meadow_colour(lush), litter(p), wood), earth(p), trodden);
	return grown(p, land, mix(lush, 0.1, max(wood, trodden)));
}
