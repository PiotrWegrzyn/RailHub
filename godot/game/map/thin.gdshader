shader_type spatial;
render_mode blend_premul_alpha, depth_prepass_alpha, ambient_light_disabled, specular_disabled, cull_disabled, skip_vertex_transform;

/// The pictures of crowd.gdshader for what is too thin to be drawn as a model until one is very near: these stand among
/// models, so the shade of what does lies on them.

#include "res://game/map/crowd.gdshaderinc"

/// How much of the light is left in the shade.
const float SHADED = 0.42;

void vertex() {
	VERTEX = stood(MODEL_MATRIX, VIEW_MATRIX, VERTEX.xy, INSTANCE_CUSTOM, UV);
	NORMAL = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}

void fragment() {
	vec4 seen = texture(sheet, UV, -0.5);
	ALBEDO = seen.rgb / max(seen.a, 0.004) * bright;
	ALPHA = seen.a;
	PREMUL_ALPHA_FACTOR = seen.a;
	ROUGHNESS = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}

void light() {
	DIFFUSE_LIGHT = vec3(mix(SHADED, 1.0, ATTENUATION));
}
