shader_type spatial;
render_mode unshaded, cull_disabled;

/// How far the nearest thing no grass grows on lies, from two metres inside it to six away, as a grey.

varying float high;

void vertex() {
	high = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y;
}

void fragment() {
	ALBEDO = vec3(clamp((2.0 - high) / 8.0, 0.0, 1.0));
}
