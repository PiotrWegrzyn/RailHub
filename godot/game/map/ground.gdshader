shader_type spatial;
render_mode specular_disabled;

/// The land of the map. Every corner of every cell knows how much of each land meets there; the noise
/// here makes their edges wander, so that no wood or shore follows the cells.
/// COLOR: how much wood, dry land, rock and water there is. UV: how much of the wild grass is missing, as in parks, and whether
/// the cell is not the player's.
/// UV2: how hot, less than nothing for how cold, and how squarely the land beside the water there stands before the sun.
/// CUSTOM0: how bare the ground is and how much snow lies on it, both 0.5 for none, how mountainous and how hilly it is
/// (core/src/uplands.hpp).

#include "res://game/map/meadow.gdshaderinc"
#include "res://game/map/water.gdshaderinc"
#include "res://game/map/lots.gdshaderinc"

/// How much of a wood the ground draws itself, from where its trees are too small to stand.
uniform float woods_flat = 0.0;
/// Towards the sun.
uniform vec3 sun = vec3(0.0, 1.0, 0.0);
/// Towards the light hills and mountains are drawn in (land.gd), and the ways across and up the picture.
uniform vec3 low_light = vec3(0.0, 1.0, 0.0);
uniform vec3 across = vec3(1.0, 0.0, 0.0);
uniform vec3 upward = vec3(0.0, 1.0, 0.0);
/// A square of ROCKS metres of the picture: the blocks of bare rock, the relief of snow and how the edges of both fray
/// (rock_tile.gdshader).
uniform sampler2D rock_faces : filter_linear_mipmap_anisotropic, repeat_enable;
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
const float ROCKS = 146.0;
/// How much of the sun and of the sky rock and snow show, whose light is already in their colour.
const vec2 HARD = vec2(4.0, 1.0);
/// Bare rock, warmer and colder in patches, and snow in the shade, as it is and in the light; these and all below as they
/// show, as the Python game mixed them.
const vec3 ROCK[3] = vec3[3](vec3(0.588, 0.573, 0.533), vec3(0.651, 0.588, 0.494), vec3(0.510, 0.525, 0.525));
const vec3 SNOW[3] = vec3[3](vec3(0.455, 0.549, 0.714), vec3(0.769, 0.831, 0.910), vec3(0.992, 0.988, 0.973));
const vec3 GRAVEL = vec3(0.600, 0.549, 0.455);
/// The stony turf where the grass gives way to rock, and rock under a dusting of snow.
const vec3 STONY = vec3(0.510, 0.500, 0.390);
const vec3 DUSTED = vec3(0.740, 0.770, 0.820);
/// How wide the belts are in which rock comes up through the grass and snow thins out over rock, by how bare the ground is
/// and how much snow lies on it.
const float COMES_UP = 0.70;
const float THINS_OUT = 1.10;
/// What the light and the shade make of a colour.
const vec3 LIGHTER = vec3(1.34, 1.26, 1.12);
const vec3 DARKER = vec3(0.46, 0.56, 0.60);
/// The meadows on mountains, the short pale turf on the tops of hills and the lush grass in the hollows between them.
const vec3 ALPINE = vec3(0.463, 0.541, 0.290);
const vec3 HILL_TOP = vec3(0.675, 0.675, 0.384);
const vec3 HOLLOW = vec3(0.84, 0.94, 0.82);
/// As high as the highest hill stands, in metres.
const float HILL = 21.5;
/// The light takes slopes to be so much less steep than they stand.
const float LAID_BACK = 0.51;
/// How far from its edge the water is deepest, and how far the shade of a bank before the sun falls on it, in metres.
const float WIDE = 11.3;
const float SHADE = 3.9;

varying vec3 world;
varying vec3 lies;
varying vec4 raised;
varying float sunny;
varying vec3 crested;

vec3 seen_as(vec3 colour) {
	return pow(max(colour, vec3(0.0)), vec3(1.0 / 2.2));
}

vec3 meant(vec3 colour) {
	return pow(max(colour, vec3(0.0)), vec3(2.2));
}

/// The colour that shows as asked for once so much light has fallen on it and the picture is toned (look.gd), as measured.
vec3 shows(vec3 colour) {
	colour = clamp(colour, vec3(0.0), vec3(0.95));
	return min(vec3(0.0595, 0.0724, 0.0989) * pow(colour, vec3(0.964, 1.130, 1.404)) / pow(vec3(1.06, 1.04, 1.02) - colour, vec3(1.347, 1.183, 0.971)), vec3(1.0));
}

vec3 toned(vec3 colour, float light) {
	return light < 0.0 ? mix(colour, colour * DARKER, min(-light, 1.0)) : mix(colour, min(colour * LIGHTER + 0.015, vec3(1.0)), min(light, 1.0));
}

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
	raised = CUSTOM0;
}

/// Bare rock at a place, and gravel where it is levelled, as they are lit there: `light` as much as falls on the slope, `faces`
/// the picture of its blocks.
vec3 stony(vec2 p, float light, vec4 faces) {
	float k = 4.0 * (faces.r - 0.5) + 1.8 * (light - 0.46);
	k = 1.15 * (k < 0.0 ? k / (1.0 - 0.55 * k) : k / (1.0 + 0.35 * k));
	vec3 rock = mix(ROCK[0], ROCK[1], smoothstep(0.42, 0.58, clouds(p / 21.0)));
	rock = mix(rock, ROCK[2], 0.8 * smoothstep(0.48, 0.62, clouds(p / 15.0 + 3.0)));
	rock = toned(rock, clamp(k, -1.0, 1.0)) * (1.0 - faces.g);
	float level = 1.0 - smoothstep(-1.0, 8.0, world.y + 6.0 * (faces.a - 0.5) + 3.0 * (faces.r - 0.5));
	return level > 0.0 ? mix(rock, GRAVEL * (0.86 + 0.28 * bumps(p / 0.9)) * (0.9 + 0.2 * bumps(p / 4.0)), level) : rock;
}

/// How much of a place something covers that begins at `from`, at first only the blocks that stand out most, `high` from 0 to
/// 1, and all of them `over` further on. Where the blocks are too small to be told apart it covers it as much evenly.
float creeps(float from, float high, float over, float afar) {
	float soft = mix(0.40, 1.0, afar) * over;
	return smoothstep(-0.5 * soft, 0.5 * soft, from - (1.0 - mix(high, 0.5, afar)) * over + 0.5 * over);
}

/// One ground over another, as much light from both as they give.
Turf over(Turf under, Turf top, float cover) {
	vec3 weigh = vec3(0.3, 0.6, 0.1);
	float sun_ = mix(under.sun, top.sun, cover);
	vec3 colour = mix(under.colour * under.sun, top.colour * top.sun, cover) / sun_;
	float sky = mix(dot(under.colour, weigh) * under.sky, dot(top.colour, weigh) * top.sky, cover) / max(dot(colour, weigh), 1e-4);
	return Turf(colour, sun_, sky);
}

vec3 snowy(float light, vec4 faces) {
	float k = clamp((light + 0.5 * (faces.b - 0.5) + 0.12) / 0.95, 0.0, 1.0);
	return k < 0.55 ? mix(SNOW[0], SNOW[1], k / 0.55) : mix(SNOW[1], SNOW[2], (k - 0.55) / 0.45);
}

void fragment() {
	vec2 p = world.xz;
	float dot_size = length(vec2(dFdx(p.x), dFdy(p.x))) + length(vec2(dFdx(p.y), dFdy(p.y)));
	float trodden = UV.x;
	int of = whose(p, UV.y > 0.5);
	float mountain = raised.z;
	float hilly = raised.w * (1.0 - mountain);
	// how much of the light the slope catches, and how far it is turned to it
	vec3 upright = normalize(vec3(lies.x * LAID_BACK, lies.y, lies.z * LAID_BACK));
	float light = clamp(dot(upright, low_light), 0.0, 1.0);
	float slant = dot(upright, vec3(low_light.x, 0.0, low_light.z)) / upright.y;

	Turf here = Turf(vec3(0.0), HARD.x, HARD.y);
	float rocks = 0.0;
	float white = 0.0;
	float bareness = -1.0;
	float snow = -1.0;
	vec4 faces = vec4(0.5);
	if (mountain > 0.0) {
		faces = texture(rock_faces, vec2(dot(world, across), -dot(world, upward)) / ROCKS, -0.4);
		bareness = 2.0 * raised.x - 1.0;
		snow = 2.0 * raised.y - 1.0;
		float afar = smoothstep(0.6, 3.0, dot_size);
		// blocks stand out of the grass by their lit faces and not their fissures, and snow lies on them the same
		float high = clamp(0.5 + 1.1 * (faces.r - 0.5) + 0.9 * (faces.a - 0.5) - 0.8 * faces.g, 0.0, 1.0);
		rocks = creeps(bareness - 0.12, high, COMES_UP, afar);
		white = creeps(snow - 0.19, high, THINS_OUT, afar);
	}
	float hard = max(rocks, white);
	float wet = -ACROSS;
	if (hard < 1.0) {
		float wide = clouds(p / 47.0) - 0.47;
		float fine = bumps(p / 6.0) - 0.5;
		vec4 lie = broadly(texture(meadow_lie, p / LIE), p);
		float lush = lushness(lie);

		vec3 land = meadow_colour(lie);
		wet = COLOR.a > 0.3 ? how_wet(p, COLOR.a, wide, fine) : -ACROSS;
		float by_water = wet > -9.0 ? dried(p, -wet) : 0.0;
		vec3 meadow = mix(land, BANK * 1.1, 0.85 * by_water);
		land = mix(land, BANK, 0.85 * by_water);
		float hot = max(UV2.x, 0.0);
		float cold = max(-UV2.x, 0.0);
		float dry = smoothstep(0.35, 0.65, COLOR.g + 0.55 * wide + 0.12 * fine);
		land = mix(land, mix(mix(STRAWY, SANDY, hot), MOSSY, cold), dry);
		// their floor runs out into the grass, as few trees stand at the edge of a wood
		float wood = smoothstep(0.30, 0.70, COLOR.r + 0.5 * wide + 0.10 * fine);
		land = mix(land, mix(litter(p), CROWNS * (0.55 + 1.1 * bumps(p / 7.0)), woods_flat), wood);
		float up = clamp(world.y / (HILL * max(hilly, 0.05)), 0.0, 1.0);
		float bare = hilly * smoothstep(0.50, 0.68, up);
		if (mountain + hilly > 0.0) {
			float open = 1.0 - wood;
			vec3 seen = mix(seen_as(land), ALPINE, 0.8 * mountain * open);
			seen = mix(seen, HILL_TOP, 0.34 * bare * open);
			seen *= mix(vec3(1.0), HOLLOW, hilly * open * (1.0 - smoothstep(0.30, 0.50, up)));
			land = meant(seen);
		}
		here = grown(p, land, mix(lush, 0.1, max(max(dry, wood), max(0.7 * bare, 0.75 * trodden))));
		if (meadow_far > 0.0) {
			float open = open_meadow(p, COLOR, world.y, wide, fine) * (1.0 - trodden);
			if (open > 0.0) {
				grow_over(p, meadow, lie.a, open, by_water, length(vec2(dFdx(p.x), dFdy(p.x))) * 1.2, here);
			}
		}
		if (mountain + hilly > 0.0) {
			float lit = mix(1.5 * smoothstep(0.0, 0.5, mountain) * (light - 0.54), 3.2 * slant, hilly);
			vec3 seen = toned(seen_as(here.colour), clamp(lit, -0.85, 0.75));
			here.colour = meant(mix(seen, STONY * (0.7 + 0.6 * light), 0.55 * mountain * smoothstep(-0.12 - COMES_UP, 0.12, bareness)));
		}
	}
	if (hard > 0.0) {
		// rock shows through snow that covers it but is still thin
		float deep = smoothstep(-0.2, 0.8, snow);
		vec3 stone = white * deep < 1.0 ? stony(p, light, faces) : vec3(0.0);
		// a dusting of snow pales the rock before it lies whole, and where it begins to it is thin
		vec3 thin = DUSTED * (0.72 + 0.52 * light) * (1.0 - 0.6 * faces.g);
		stone = mix(stone, thin, 0.45 * mountain * smoothstep(-1.0, 0.35, snow + 0.6 * (faces.a - 0.5)));
		vec3 snow_ = mix(mix(stone, thin, 0.55), snowy(light, faces), deep);
		stone = mix(stone, snow_, white);
		if (of == UNOWNED) {
			stone = mix(vec3(dot(stone, vec3(0.3, 0.6, 0.1))), stone, 0.55) * 0.64;
		}
		here = over(here, Turf(shows(stone), HARD.x, HARD.y), hard);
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
	if (of == UNOWNED) {
		seen = mix(unowned(seen), seen, hard);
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
	// how slopes are lit is already in their colour
	NORMAL = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT) + 1.0, 0.0) * 0.25 * ATTENUATION * sunny * crested * LIGHT_COLOR / PI;
}
