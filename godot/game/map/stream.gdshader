shader_type spatial;
render_mode blend_mix, depth_draw_never, specular_disabled, cull_disabled;

/// A minor river: a narrow band of water between single beaches and the dry grass that closes over them.
/// UV: how far from its middle, in metres, and how far from there its water reaches. COLOR: whether the cell is the player's,
/// how squarely the land beside it stands before the sun at its edges, half for not at all, and how clearly it shows.

#include "res://game/map/meadow.gdshaderinc"
#include "res://game/map/water.gdshaderinc"
#include "res://game/map/lots.gdshaderinc"

/// Whether its banks alone are drawn, or its water alone.
uniform bool only_banks = false;
/// Towards the sun.
uniform vec3 sun = vec3(0.0, 1.0, 0.0);
/// How far from its middle the band ends (land.gd).
uniform float bank = 7.5;

/// How much narrower than along a river the sand is here, and how far the shade of a bank falls on the water, in metres.
const float NARROW = 0.55;
const float SHADE = 1.5;

varying vec3 world;
varying float sunny;
varying vec3 crested;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	float dot_size = length(vec2(dFdx(p.x), dFdy(p.x))) + length(vec2(dFdx(p.y), dFdy(p.y)));
	vec2 sunward = normalize(sun.xz);
	float wet = UV.y - abs(UV.x) - 1.6 * (bumps(p / 5.0) - 0.5) - 0.6 * (bumps(p / 1.4) - 0.5) - 0.22 * (bumps(p / 0.55 + 3.0) - 0.5);
	int of = whose(p, COLOR.r < 0.5);
	vec3 seen;
	crested = vec3(1.0);
	if (only_banks) {
		if (wet > 0.3) {
			discard;
		}
		Turf grass = grown(p, BANK, 0.7);
		float sandy = sand_shows(p, -wet, NARROW * beach(p), grass);
		seen = mix(grass.colour, sand_at(p, -wet, sunward, 0.36 * dot_size), sandy);
		sunny = mix(grass.sun, 1.25, sandy);
		AO = mix(grass.sky, 1.0, sandy);
		ALPHA = 1.0 - smoothstep(0.3, 1.0, (abs(UV.x) - UV.y - 1.0) / (bank - UV.y - 1.0) + 0.5 * (bumps(p / 1.1) - 0.5));
	} else {
		float edge = max(0.36 * dot_size, 0.05);
		float under = smoothstep(-0.5 * edge, 0.5 * edge, wet);
		if (under == 0.0) {
			discard;
		}
		float shade = (2.0 * COLOR.g - 1.0) * bank / max(abs(UV.x), 0.3 * bank);
		seen = water_at(p, wet, UV.y, shade, SHADE, sunward, 0.36 * dot_size, crested);
		sunny = WATERY.x;
		AO = WATERY.y;
		EMISSION = GIVEN * (of == OWNED ? 1.0 : 0.42);
		ALPHA = under;
	}
	ALBEDO = of == OWNED ? seen : unowned(seen);
	ALPHA *= of == BEYOND ? 0.0 : COLOR.a;
	AO_LIGHT_AFFECT = 0.0;
	// a sharp bend turns some of it upside down
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT) + 1.0, 0.0) * 0.25 * ATTENUATION * sunny * crested * LIGHT_COLOR / PI;
}
