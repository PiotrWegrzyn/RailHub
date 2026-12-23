shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, depth_draw_never, shadows_disabled;

/// The round red sign where wires stop, no entry for electric trains, as big on the screen at any zoom.

const vec3 RED = vec3(0.78, 0.17, 0.12);
const vec3 PALE = vec3(0.96, 0.92, 0.86);

uniform float density = 1.0;

varying float radius;

void vertex() {
	float dots = abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y / 2.0 / density;
	radius = clamp(4.0 + 73.0 * dots * 0.09, 5.5, 15.0);
	vec4 at = PROJECTION_MATRIX * VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0);
	at.xy += VERTEX.xy * (radius + 4.0) * density * 2.0 / VIEWPORT_SIZE * at.w;
	POSITION = at;
	UV = VERTEX.xy * (radius + 4.0);
}

float within(float far, float edge) {
	return 1.0 - smoothstep(edge - 0.5 / density, edge + 0.5 / density, far);
}

void fragment() {
	float far = length(UV);
	float shade = 0.35 * within(length(UV + vec2(0.0, radius * 0.18)), radius * 1.18);
	vec2 bar = abs(UV) - vec2(radius * 0.52, radius * 0.15);
	float rim = max(1.0 - within(far, radius * 0.84), within(max(bar.x, bar.y), 0.0));
	float whole = within(far, radius);
	ALPHA = whole + shade * (1.0 - whole);
	ALBEDO = pow(mix(RED, PALE, rim), vec3(2.2)) * whole / max(ALPHA, 0.001);
}
