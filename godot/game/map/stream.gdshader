shader_type spatial;
render_mode blend_mix, depth_draw_never, specular_disabled, cull_disabled;

/// A minor river: a narrow band of water between strips of sand running out into the grass.
/// UV: how far from its middle, in metres, and how far from there its water reaches.

#include "res://game/map/turf.gdshaderinc"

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
	ALBEDO = COLOR.rgb * mix(SHORE * (0.8 + 0.4 * bumps(p / 0.9)), WATER * (1.0 + 0.3 * ripple), under);
	ALPHA = COLOR.a * (1.0 - smoothstep(UV.y + 0.5, UV.y + 2.2, off));
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT) + 1.0, 0.0) * 0.25 * ATTENUATION * 1.5 * LIGHT_COLOR / PI;
}
