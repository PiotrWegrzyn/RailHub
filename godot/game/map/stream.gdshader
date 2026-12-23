shader_type spatial;
render_mode blend_mix, depth_draw_never, specular_disabled, cull_disabled;

/// A minor river: a narrow band of water between strips of sand running out into the grass.
/// UV: how far from its middle, in metres, and how far from there its water reaches. COLOR: whether the cell is the player's,
/// and how clearly it shows.

#include "res://game/map/turf.gdshaderinc"
#include "res://game/map/lots.gdshaderinc"

/// Whether its banks alone are drawn, or its water alone.
uniform bool only_banks = false;

const vec3 WATER = vec3(0.050, 0.215, 0.255);
const vec3 SHORE = vec3(0.420, 0.360, 0.170);

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	float off = abs(UV.x) + 1.6 * (bumps(p / 5.0) - 0.5) + 0.8 * (bumps(p / 1.4) - 0.5);
	float edge = max(fwidth(UV.x), 0.05);
	float under = 1.0 - smoothstep(UV.y - edge, UV.y + edge, off);
	float ripple = bumps(p / vec2(2.1, 1.4)) - 0.5;
	int of = whose(p, COLOR.r < 0.5);
	vec3 seen = only_banks ? SHORE * (0.8 + 0.4 * bumps(p / 0.9)) : WATER * (1.0 + 0.3 * ripple);
	ALBEDO = seen * (of == OWNED ? 1.0 : 0.42);
	ALPHA = of == BEYOND ? 0.0 : COLOR.a * (only_banks ? 1.0 - smoothstep(UV.y + 0.5, UV.y + 2.2, off) : under);
	// a sharp bend turns some of it upside down
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT) + 1.0, 0.0) * 0.25 * ATTENUATION * 1.5 * LIGHT_COLOR / PI;
}
