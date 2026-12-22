shader_type spatial;
render_mode specular_disabled, cull_disabled;

#include "res://shaders/field.gdshaderinc"

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = texture(picture, UV).rgb * light * ripeness(world.xz);
	ROUGHNESS = 1.0;
}
