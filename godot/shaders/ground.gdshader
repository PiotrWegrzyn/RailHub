shader_type spatial;
render_mode diffuse_lambert_wrap, specular_disabled;

#include "res://shaders/ground_colour.gdshaderinc"

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	ALBEDO = ground_colour(world.xz);
	ROUGHNESS = 1.0;
}
