shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;

/// The thin dark line round a train seen from afar: its own shape turned inside out and so many metres bigger.

uniform float wide = 1.0;

const vec3 DARK = vec3(0.0080, 0.0060, 0.0060);

void vertex() {
	VERTEX += NORMAL * wide;
}

void fragment() {
	ALBEDO = DARK;
}
