shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, depth_draw_never, shadows_disabled;

/// A mark over the map: a wash over cells, or a line along their edge no thinner than it can be seen.
/// COLOR: its colour. NORMAL: which way a line's edge lies from its middle. UV: x is -1 to 1 across a line,
/// y how many points wide half of it is; both are nothing for a wash.

uniform float density = 1.0;

varying float half_wide;

void vertex() {
	float dot_size = 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	half_wide = UV.y * dot_size * density;
	VERTEX += NORMAL * half_wide * step(0.001, UV.y);
}

void fragment() {
	ALBEDO = COLOR.rgb;
	float soft = UV.y > 0.0 ? 1.0 - smoothstep(1.0 - 1.0 / (UV.y * density), 1.0, abs(UV.x)) : 1.0;
	ALPHA = COLOR.a * soft;
}
