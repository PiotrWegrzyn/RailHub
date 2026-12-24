shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, shadows_disabled;

/// The light round a new building that shows as a dot: a ring twice as wide as its hole, bright along that and fading away
/// from it. COLOR: the light's. INSTANCE_CUSTOM.x: 1 for the rarest of its cell.

/// How far the hole reaches, in metres, and whether every building has a ring of its own, or its cell one for the rarest.
uniform float hole = 100.0;
uniform bool apart = false;

/// How dense the light is beside its edge and how fast it fades, and how much deeper its colour is given than it shows, as
/// the air over the map (look.gd) pales what is bright, and on so thin a ring none would be left.
const float DENSE = 0.7;
const float FADES = 2.0;
const float DEEPER = 1.5;

varying vec2 off;

void vertex() {
	off = VERTEX.xy * 4.0;
	vec4 mid = VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0);
	mid.xy += off * hole * (apart ? 1.0 : INSTANCE_CUSTOM.x);
	POSITION = PROJECTION_MATRIX * mid;
}

void fragment() {
	float away = length(off) - 1.0;
	float line = clamp(1.6 - 5.0 * away, 0.0, 1.0);
	float light = DENSE * pow(clamp(1.0 - away, 0.0, 1.0), FADES);
	ALBEDO = pow(COLOR.rgb, vec3(DEEPER));
	ALPHA = COLOR.a * max(line, light) * clamp(away / fwidth(away) + 0.5, 0.0, 1.0);
}
