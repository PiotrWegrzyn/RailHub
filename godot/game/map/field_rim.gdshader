shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, specular_disabled, cull_disabled;

/// The rim of a field, or sheaves, on sheets standing before them (wheat.gd), after the look trial's (shaders/field_rim.gdshader).
/// What a sheet shows lies behind it, and light and shade fall there.

#include "res://shaders/field.gdshaderinc"
#include "res://game/map/wheat.gdshaderinc"

/// How far behind a sheet, across the ground, what it shows begins.
const float BEFORE = 0.25;
/// How high what a sheet shows stands.
uniform float level = 1.2;
/// How much what is dark in the picture is lifted.
uniform float lifted = 0.0;

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	field_luck = luck_of_field(MODEL_MATRIX[3].xz);
}

void fragment() {
	vec3 ahead = -INV_VIEW_MATRIX[2].xyz / INV_VIEW_MATRIX[2].y;
	vec3 behind = ahead * max(0.0, world.y - level);
	vec4 seen = texture(picture, UV);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	LIGHT_VERTEX = VERTEX + (VIEW_MATRIX * vec4(behind + BEFORE * vec3(ahead.x, 0.0, ahead.z), 0.0)).xyz;
	// the picture's colours are as faint as its cover, but the light, and the haze over it, fall on whole ones
	vec3 stalks = min(seen.rgb / max(seen.a, 0.004), vec3(1.0));
	// light comes through standing wheat, so its foot is never black
	stalks += lifted * vec3(0.105, 0.066, 0.016) * (1.0 - smoothstep(0.02, 0.22, stalks.r));
	ALBEDO = stalks * light * grown_here((world + behind).xz);
	ALPHA = seen.a;
	PREMUL_ALPHA_FACTOR = seen.a;
	ROUGHNESS = 1.0;
}
