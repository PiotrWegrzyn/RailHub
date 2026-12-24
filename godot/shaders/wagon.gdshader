shader_type spatial;
render_mode cull_disabled;
// A goods wagon painted for its good (wagons.gd): a corner of a body many goods share tells the number of its paint and how
// light, worn and dusty it is there; what a wagon has of its own has its colours with it.

uniform sampler2D paints : filter_nearest, repeat_disable;  // a row for each wagon, two places for each paint: it and what is under it
uniform int row;
uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable, hint_default_white;

const vec3 DUST = vec3(104.0, 92.0, 76.0) / 255.0;
// Roughness and metalness of matte, paint, iron, metal, gloss, polish, glass and a picture, as in train_kit.py.
const vec2 FINISHES[8] = {
	vec2(0.95, 0.0), vec2(0.5, 0.0), vec2(0.5, 0.5), vec2(0.3, 0.8), vec2(0.35, 0.0), vec2(0.26, 0.95), vec2(0.08, 0.0), vec2(0.6, 0.0)
};

varying vec3 colour;
varying vec3 finish;

vec3 linear(vec3 c) {
	return mix(pow((c + vec3(0.055)) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

void vertex() {
	int told = int(COLOR.a * 255.0 + 0.5);
	vec3 seen = COLOR.rgb;
	if (told < 248) {
		vec4 paint = texelFetch(paints, ivec2(2 * told, row), 0);
		vec3 under = texelFetch(paints, ivec2(2 * told + 1, row), 0).rgb;
		seen = mix(paint.rgb, under, COLOR.g) * COLOR.r * 2.0;
		seen = mix(seen, DUST, COLOR.b / 2.0);
		told = int(paint.a * 255.0 + 0.5);
	}
	colour = linear(min(seen, vec3(1.0)));
	finish = vec3(FINISHES[255 - told], told == 248 ? 1.0 : 0.0);
}

void fragment() {
	ALBEDO = colour * mix(vec3(1.0), texture(picture, UV).rgb, step(0.5, finish.z));
	ROUGHNESS = finish.x;
	METALLIC = finish.y;
}
