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

Turf turf(vec2 p) {
	float lush = lushness(p);
	return grown(p, meadow_colour(lush), lush);
}
