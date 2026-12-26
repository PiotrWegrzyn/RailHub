/// What tells one field of wheat from the next and one part of it from another: how ripe it is, where it grew lush in a hollow
/// and where wind and rain laid it.

varying flat vec2 field_luck;

vec2 luck_of_field(vec2 middle) {
	vec2 cell = floor(middle * 0.5);
	return vec2(hash21(cell), hash21(cell + 19.0));
}

vec3 grown_here(vec2 p) {
	float broad = fbm(p * 0.021 + 3.0) - 0.5;
	float near = fbm(p * 0.075 + 11.0) - 0.5;
	float lush = smoothstep(0.08, 0.34, broad + 0.6 * near + 0.16 * (field_luck.x - 0.5));
	vec3 tone = vec3(1.0, 1.0 + 0.10 * broad, 1.0) * (1.0 + 0.30 * broad + 0.24 * near);
	tone *= mix(vec3(1.05, 0.97, 0.90), vec3(0.93, 1.0, 1.04), field_luck.x) * (0.93 + 0.13 * field_luck.y);
	return tone * mix(vec3(1.0), vec3(0.76, 0.92, 0.92), 0.75 * lush);
}
