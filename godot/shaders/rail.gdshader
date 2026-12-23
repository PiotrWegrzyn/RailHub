shader_type spatial;

/// A rail's own body, solid, for a look from close by: rusty web and foot, dusty where it lies lowest, the
/// head's sides worn. Its bright running surface is a ribbon over it. UV: metres along, metres up.

#include "res://shaders/noise.gdshaderinc"

varying float up;
varying float run;
varying vec3 world;

void vertex() {
	run = UV.x;
	up = UV.y;
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float patches = vnoise(vec2(run * 3.1, up * 30.0));
	float fine = vnoise(world.xz * 60.0);
	vec3 rust = mix(vec3(0.105, 0.052, 0.030), vec3(0.150, 0.080, 0.045), patches);
	rust *= 0.82 + 0.36 * fine;
	vec3 dust = vec3(0.165, 0.120, 0.080);
	vec3 c = mix(dust, rust, smoothstep(0.004, 0.040, up));
	vec3 worn = vec3(0.155, 0.125, 0.105);
	float head = smoothstep(0.112, 0.128, up);
	c = mix(c, worn, head * 0.75);
	ALBEDO = c;
	METALLIC = 0.25 * head;
	ROUGHNESS = mix(0.95, 0.55, head);
	SPECULAR = 0.35;
}
