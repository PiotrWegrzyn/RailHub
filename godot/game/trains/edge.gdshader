shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;

/// The thin dark line round a train seen from afar: its own shape turned inside out and so many metres bigger. A box
/// grows out of its corners, which it carries, so that the line has no gaps at its edges.

uniform float wide = 1.0;
uniform bool cornered = false;

const vec3 DARK = vec3(0.0080, 0.0060, 0.0060);

void vertex() {
	VERTEX += (cornered ? CUSTOM0.xyz : NORMAL) * wide;
}

void fragment() {
	ALBEDO = DARK;
}
