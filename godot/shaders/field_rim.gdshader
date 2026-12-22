shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, specular_disabled, cull_disabled;

// The rim of a field, or sheaves, on sheets standing before them. What a sheet shows lies behind it, and light and shade fall there.

#include "res://shaders/field.gdshaderinc"

// How far behind a sheet, across the ground, what it shows begins.
const float BEFORE = 0.25;
// How high what a sheet shows stands.
uniform float level = 1.2;

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 ahead = -INV_VIEW_MATRIX[2].xyz / INV_VIEW_MATRIX[2].y;
	vec3 behind = ahead * max(0.0, world.y - level);
	vec4 seen = texture(picture, UV);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	LIGHT_VERTEX = VERTEX + (VIEW_MATRIX * vec4(behind + BEFORE * vec3(ahead.x, 0.0, ahead.z), 0.0)).xyz;
	// The picture's colours are as faint as its cover, but the light, and the haze over it, fall on whole ones
	ALBEDO = min(seen.rgb / max(seen.a, 0.004), vec3(1.0)) * light * ripeness((world + behind).xz);
	ALPHA = seen.a;
	PREMUL_ALPHA_FACTOR = seen.a;
	ROUGHNESS = 1.0;
}
