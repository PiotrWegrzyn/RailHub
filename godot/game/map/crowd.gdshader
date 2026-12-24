shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_prepass_alpha, shadows_disabled, cull_disabled, skip_vertex_transform;

#include "res://game/map/crowd.gdshaderinc"

void vertex() {
	VERTEX = stood(MODEL_MATRIX, VIEW_MATRIX, VERTEX.xy, INSTANCE_CUSTOM, UV);
}

void fragment() {
	vec4 seen = texture(sheet, UV, -0.5);
	ALBEDO = seen.rgb / max(seen.a, 0.004) * bright;
	ALPHA = seen.a;
	PREMUL_ALPHA_FACTOR = seen.a;
}
