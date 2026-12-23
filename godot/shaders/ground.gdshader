shader_type spatial;
render_mode specular_disabled;

/// The meadow itself. The grass was photographed in the sun, so where the sun shines it only takes how much of it each
/// blade saw, and shades of trees and houses fall over it as over anything else.

#include "res://shaders/meadow.gdshaderinc"

uniform sampler2D heights : filter_linear, repeat_disable;
uniform float height_step = 2.5;

varying vec3 world;
varying float sunny;

float height_at(vec2 p) {
	vec2 many = vec2(textureSize(heights, 0));
	return textureLod(heights, ((p - meadow_lo) / height_step + 0.5) / many, 0.0).r;
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float e = height_step;
	vec2 slope = vec2(height_at(world.xz + vec2(e, 0.0)) - height_at(world.xz - vec2(e, 0.0)), height_at(world.xz + vec2(0.0, e)) - height_at(world.xz - vec2(0.0, e))) / (2.0 * e);
	VERTEX.y += height_at(world.xz);
	NORMAL = normalize(vec3(-slope.x, 1.0, -slope.y));
}

void fragment() {
	Turf here = turf(world.xz);
	ALBEDO = here.colour;
	sunny = here.sun;
	AO = here.sky;
	AO_LIGHT_AFFECT = 0.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT) + 1.0, 0.0) * 0.25 * ATTENUATION * sunny * LIGHT_COLOR / PI;
}
