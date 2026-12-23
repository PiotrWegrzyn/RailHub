shader_type spatial;
render_mode ambient_light_disabled, specular_disabled;

/// Ground that shows nothing but the shade lying on it, for pictures of what throws it.

/// How dark the shade is on grass beside what the sun lights, and what the sky still lights there.
uniform float dark = 0.70;
uniform vec3 sky = vec3(0.0, 0.043, 0.032);

void fragment() {
	ALBEDO = vec3(0.0);
	EMISSION = sky;
	ALPHA = 0.0;
}

void light() {
	ALPHA = max(ALPHA, dark * (1.0 - ATTENUATION));
}
