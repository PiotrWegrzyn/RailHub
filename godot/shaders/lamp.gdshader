shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled, fog_disabled, cull_disabled;

/// The lamp of a signal: its lit glass, or the glow round it, turned to the viewer. From further off the glow becomes a dot
/// of light, never smaller than a few pixels, so that it still tells red from green when the signal itself is too small to be
/// seen. Its colour carries how much of the red light shines and how much of the green.

uniform bool glow = false;
uniform float least = 7.0;

const vec3 RED = vec3(1.0, 0.0, 0.0);
const vec3 GREEN = vec3(0.0, 0.68, 0.16);
const vec3 WARM = vec3(1.0, 0.8, 0.6);
/// How wide the dot is beside the whole glow at its least.
const float DOT = 0.32;
/// How far behind the lamp the glow lies up close, so that arm, glasses and mast stand clean before it, and in metres how far
/// before everything it lies from further off and where the lamp shines away from the viewer.
const float BEHIND = 2.4;
const float BEFORE = 0.8;

varying float far;
varying float core;

void vertex() {
	far = 0.0;
	core = DOT;
	if (glow) {
		vec4 at = VIEW_MATRIX * MODEL_MATRIX[3];
		float depth = PROJECTION_MATRIX[3][3] == 0.0 ? -at.z : 1.0;
		float pixels = least * 2.0 * depth / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
		float wide = abs(VERTEX.y) * 2.0;
		float drawn = max(wide, pixels / 0.9);
		far = 1.0 - smoothstep(4.0, 11.0, wide / pixels);
		core = clamp(pixels / drawn, DOT, 0.9);
		float facing = smoothstep(-0.1, 0.1, -(VIEW_MATRIX * MODEL_MATRIX[0]).z);
		at.xyz += vec3((UV.x - 0.5) * drawn, (0.5 - UV.y) * drawn, mix(BEFORE, -BEHIND, facing * (1.0 - far)));
		MODELVIEW_MATRIX = mat4(1.0);
		VERTEX = at.xyz;
	}
}

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	vec3 light = RED * COLOR.r + GREEN * COLOR.g;
	float lit = max(COLOR.r, COLOR.g);
	if (glow) {
		float halo = pow(max(0.0, 1.0 - r), 2.4) * 0.7;
		float spot = far * (1.0 - smoothstep(core * 0.72, core, r));
		ALBEDO = light + WARM * lit * spot * exp(-r * r * 9.0 / (core * core)) * 0.3;
		ALPHA = lit * max(halo, spot);
	} else {
		if (r > 1.0) {
			discard;
		}
		ALBEDO = light * 0.55 + WARM * lit * exp(-r * r * 16.0) * 0.9;
		ALPHA = lit;
	}
}
