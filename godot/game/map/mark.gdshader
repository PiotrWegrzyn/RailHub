shader_type canvas_item;
render_mode unshaded, skip_vertex_transform;

/// A mark over the map: a wash over cells, or a line as wide on the screen at any zoom.
/// CUSTOM0: which way a line runs. UV: x is -1 to 1 across it, y how many points wide half of it is; both are
/// nothing for a wash.

/// How many pixels there are to each point of the screen.
uniform float density = 1.0;

void vertex() {
	vec2 way = mat2(MODEL_MATRIX[0].xy, MODEL_MATRIX[1].xy) * CUSTOM0.xy;
	VERTEX = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	if (UV.y > 0.0) {
		VERTEX += normalize(vec2(-way.y, way.x)) * UV.x * UV.y;
	}
}

void fragment() {
	if (UV.y > 0.0) {
		COLOR.a *= 1.0 - smoothstep(1.0 - 1.0 / (UV.y * density), 1.0, abs(UV.x));
	}
}
