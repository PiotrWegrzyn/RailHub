shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, depth_draw_never, shadows_disabled;

/// The line along a track in the wires lens: glowing yellow under wires, thin and pale without them.
/// CUSTOM0: which way the vertex lies from the line's middle. UV: x across the line, y past its end where it
/// is rounded off, both in halves of the glow's width; UV2.x: 1 under wires.

const vec3 WIRED = vec3(1.0, 0.8, 0.2);
const vec3 PLAIN = vec3(0.72, 0.68, 0.61);
const vec3 BRIGHT = vec3(1.0, 0.96, 0.78);
const vec3 EDGE = vec3(0.3, 0.17, 0.03);
const vec3 GLOW = vec3(1.0, 0.68, 0.12);

uniform float density = 1.0;

varying flat float wide;
varying flat float reach;

void vertex() {
	float dot_size = 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y) * density;
	float cell = 73.0 / dot_size;
	wide = max(2.0, 1.2 + cell * 0.028);
	reach = wide * 3.75;
	if (UV2.x < 0.5) {
		wide = max(1.5, wide * 0.6);
		reach = wide / 2.0 + 1.0;
	}
	VERTEX += CUSTOM0.xyz * reach * dot_size;
}

vec4 over(vec4 under, vec3 colour, float alpha) {
	float all = alpha + under.a * (1.0 - alpha);
	return vec4(mix(under.rgb, colour, all > 0.0 ? alpha / all : 0.0), all);
}

float within(float far, float half_wide) {
	return 1.0 - smoothstep(half_wide - 0.5 / density, half_wide + 0.5 / density, far);
}

void fragment() {
	float far = length(UV) * reach;
	vec4 found = vec4(0.0);
	if (UV2.x > 0.5) {
		found = vec4(GLOW, 0.28 * (1.0 - smoothstep(wide * 0.9, reach, far)));
		found = over(found, EDGE, 0.75 * within(far, wide / 2.0 + 0.8));
		found = over(found, WIRED, within(far, wide / 2.0));
		if (wide >= 3.0) {
			found = over(found, BRIGHT, 0.9 * within(far, wide * 0.175));
		}
	} else {
		found = vec4(PLAIN, within(far, wide / 2.0));
	}
	ALBEDO = pow(found.rgb, vec3(2.2));
	ALPHA = found.a;
}
