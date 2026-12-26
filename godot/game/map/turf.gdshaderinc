/// The ground of the map as whatever lies on it sees it: a mat of grass blades in the colour of the land,
/// the light of the pictures it is made of already in it. It stands in for the look trial's meadow
/// (shaders/meadow.gdshaderinc), whose maps cover one small layout, wherever a shader asks for `turf`.

#include "res://shaders/noise.gdshaderinc"

/// Noise drawn ahead, repeating without a seam: soft clouds of many sizes, then plain bumps, both as big
/// as they are asked for. The ground covers the whole window, so it can't work its noise out each time.
uniform sampler2D rough : filter_linear_mipmap, repeat_enable;

const float CLOUDS = 8.0;
const float BUMPS = 64.0;

/// How lush and how dry the meadow is, how light and which flowers bloom there (meadow_tile.gdshader), a square of LIE metres.
uniform sampler2D meadow_lie : filter_linear_mipmap, repeat_enable;
uniform sampler2D meadow_nap : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float meadow_turn = 0.0;

const float LIE = 1024.0;
const float NAP = 16.0;
const float SUNNY = 0.6;
const float MOST = 2.6;
const vec3 GRASS = vec3(0.171, 0.314, 0.056);
const vec3 LUSH = vec3(0.105, 0.238, 0.042);
const vec3 DRY = vec3(0.283, 0.347, 0.078);
const vec3 LITTER = vec3(0.080, 0.105, 0.030);

/// How much of a wood the ground is under what asks for `turf`.
uniform float beneath = 0.0;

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

/// The same where a shader can't tell by itself how finely to read them.
float clouds_at(vec2 p) {
	return textureLod(rough, p / CLOUDS, 0.0).r;
}

float bumps_at(vec2 p) {
	return textureLod(rough, p / BUMPS, 0.0).g;
}

vec4 broadly(vec4 lie, vec2 p) {
	float broad = textureLod(rough, p / 95.0 / CLOUDS, 0.0).r - 0.47;
	lie.rg = clamp(lie.rg + vec2(0.9, -0.7) * broad, 0.0, 1.0);
	return lie;
}

/// How the meadow lies at a place, as `meadow_lie` has it, but greener here and drier there over whole countrysides, so that
/// nobody sees it repeat.
vec4 meadow_lies(vec2 p) {
	return broadly(textureLod(meadow_lie, p / LIE, 0.0), p);
}

vec3 meadow_colour(vec4 lie) {
	vec3 c = sqrt(mix(mix(GRASS, LUSH, lie.r), DRY, 0.8 * lie.g));
	float light = 2.0 * lie.b - 1.0;
	c = light < 0.0 ? mix(c, c * vec3(0.46, 0.56, 0.60), -light) : mix(c, c * vec3(1.34, 1.26, 1.12) + 0.015, light);
	return c * c;
}

/// How long the grass is there.
float lushness(vec4 lie) {
	return lie.r * (1.0 - 0.6 * lie.g);
}

#include "res://game/map/lands.gdshaderinc"

/// The colour of whatever land lies there, for light as grass takes it.
vec3 land_colour(vec4 lie, vec4 a, vec4 b, Lands here) {
	vec3 colour = here.meadow > 0.0 ? here.meadow * meadow_colour(lie) : vec3(0.0);
	if (here.meadow < 1.0) {
		colour += others_colour(a, b, 2.0 * lie.b - 1.0, here) + here.desert * mix(on_open(SAND_COLOUR), on_open(SAND_PALE), smoothstep(0.35, 0.65, b.r));
	}
	return colour;
}

/// How long the grass is that lies there as a mat: hardly any on moss, needles, earth and sand.
float matted(float lush, Lands here) {
	return lush * here.meadow + 0.45 * here.savanna + 0.7 * here.jungle + 0.1 * (here.tundra + here.taiga + here.steppe + here.desert);
}

/// The colour of land that is not the player's.
vec3 unowned(vec3 colour) {
	return mix(vec3(dot(colour, vec3(0.3, 0.6, 0.1))), colour, 0.55) * 0.42;
}

/// Where a place is as the camera stands.
vec2 turned(vec2 p) {
	float c = cos(meadow_turn);
	float s = sin(meadow_turn);
	return vec2(p.x * c - p.y * s, p.x * s + p.y * c);
}

/// Grass of a colour, short where it is not lush.
Turf grown(vec2 p, vec3 land, float lush) {
	vec4 nap = texture(meadow_nap, turned(p) / NAP);
	vec2 light = mix(nap.rg, nap.ba, smoothstep(0.15, 0.85, lush)) * MOST;
	return Turf(land * blade_tint(light), light.x, light.y);
}

/// Whether the floor of a wood lies there, where so much of the land around is one.
float woodiness(float share, float wide, float fine) {
	return smoothstep(0.42, 0.58, share + 0.5 * wide + 0.10 * fine);
}

vec3 litter(vec2 p, Lands here) {
	float cold = here.tundra + here.taiga;
	float hot = here.desert + here.savanna + here.jungle;
	vec3 own = cold + hot > 0.0 ? mix(mix(LITTER, on_open(TAIGA_FLOOR), cold), on_open(JUNGLE_FLOOR), hot) : LITTER;
	return own * (0.8 + 0.8 * bumps(p / 2.3));
}

/// How much of the ground the floor of a wood covers: moss and grass show through it in cold and hot lands.
float covers(Lands here) {
	return 1.0 - 0.32 * (here.tundra + here.taiga + here.desert + here.savanna + here.jungle);
}

Turf turf(vec2 p) {
	float wide = clouds(p / 47.0) - 0.47;
	float fine = bumps(p / 6.0) - 0.5;
	vec4 lie = meadow_lies(p);
	Lands here = lands_at(p, wide, fine);
	float lush = matted(lushness(lie), here);
	vec3 land = here.meadow < 1.0 ? land_colour(lie, textureLod(lands_lie, patches_at(p, 0), 0.0), textureLod(lands_lie, patches_at(p, 1), 0.0), here) : meadow_colour(lie);
	float wood = beneath > 0.0 ? woodiness(beneath, wide, fine) : 0.0;
	return grown(p, mix(land, litter(p, here), wood * covers(here)), mix(lush, 0.1, wood));
}
