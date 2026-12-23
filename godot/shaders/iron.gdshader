shader_type spatial;

/// Plates, spikes, fishplates and their bolts: old iron, rusty, each piece a shade of its own.

#include "res://shaders/noise.gdshaderinc"

varying vec3 world;
varying float own;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	own = hash21(MODEL_MATRIX[3].xz * 7.0);
}

void fragment() {
	float spots = vnoise(world.xz * 70.0);
	vec3 c = mix(vec3(0.060, 0.036, 0.025), vec3(0.105, 0.060, 0.038), spots);
	ALBEDO = c * (0.75 + 0.5 * own);
	METALLIC = 0.15;
	ROUGHNESS = 0.8;
	SPECULAR = 0.35;
}
