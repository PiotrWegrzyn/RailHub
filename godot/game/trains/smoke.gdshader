shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled, fog_disabled;

/// A puff of an engine's smoke, turned to the viewer: dark as it leaves the chimney and paler as it thins out, as thick
/// as the old game's round ones but with a ragged edge. Its colour carries how old it is, a number of its own and how
/// thick it is.

#include "res://shaders/noise.gdshaderinc"

const vec3 FRESH = vec3(0.028, 0.025, 0.025);
const vec3 THIN = vec3(0.319, 0.319, 0.342);

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(
		INV_VIEW_MATRIX[0] * length(MODEL_MATRIX[0].xyz),
		INV_VIEW_MATRIX[1] * length(MODEL_MATRIX[1].xyz),
		INV_VIEW_MATRIX[2] * length(MODEL_MATRIX[2].xyz),
		MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float lumps = vnoise(p * 2.2 + COLOR.g * 40.0) * 0.6 + vnoise(p * 5.0 + COLOR.g * 90.0) * 0.4;
	float edge = 1.0 - smoothstep(0.55, 1.0, length(p) + (lumps - 0.5) * 0.45);
	float lit = 0.85 + 0.45 * dot(p, vec2(-0.6, -0.8)) + 0.35 * (lumps - 0.5);
	ALBEDO = mix(FRESH, THIN, COLOR.r) * lit;
	ALPHA = COLOR.a * edge;
}
