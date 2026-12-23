shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

/// Track from far off: a band never thinner than a few pixels, dark over a wider one of its light bed.
/// NORMAL: which way its edge lies from its middle, flat on the ground. UV: x is -1 to 1 across, y half its width.

uniform vec3 colour : source_color = vec3(0.13, 0.11, 0.10);
uniform float least = 0.8;
/// How many pixels it reaches past the track itself.
uniform float more = 0.0;

varying float across;
varying float half_wide;

void vertex() {
	float dot_size = 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	half_wide = max(UV.y, least * dot_size) + (more + 0.5) * dot_size;
	VERTEX += NORMAL * half_wide;
	across = UV.x * half_wide;
}

void fragment() {
	float off = abs(across);
	float px = fwidth(across);
	ALBEDO = colour;
	ALPHA = 1.0 - smoothstep(half_wide - px, half_wide, off);
}
