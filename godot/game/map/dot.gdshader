shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, shadows_disabled;

/// A building from so far off that only where it stands and what it is can be told: a round dot, never
/// smaller than a few pixels. COLOR: its colour. INSTANCE_CUSTOM.x: how far it reaches, in metres.

uniform float least = 2.4;

varying vec2 off;
varying float edge;

void vertex() {
	float dot_size = 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	float reach = max(INSTANCE_CUSTOM.x, least * dot_size) + dot_size;
	off = VERTEX.xy * 2.0;
	edge = dot_size / reach;
	vec4 mid = VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0);
	mid.xy += off * reach;
	POSITION = PROJECTION_MATRIX * mid;
}

void fragment() {
	float far = length(off);
	ALPHA = 1.0 - smoothstep(1.0 - 2.0 * edge, 1.0, far);
	ALBEDO = COLOR.rgb * mix(1.0, 0.35, smoothstep(1.0 - 4.5 * edge, 1.0 - 2.5 * edge, far));
}
