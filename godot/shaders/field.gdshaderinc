#include "res://shaders/noise.gdshaderinc"

uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
// How much of the light the picture's lightest point gives back, deepened for the film as the script's FILM says.
uniform float light = 2.2;
// Some of the wheat is riper than the rest, so no two fields are alike.
vec3 ripeness(vec2 p) {
	float broad = fbm(p * 0.023) - 0.5;
	float near = fbm(p * 0.1 + 7.0) - 0.5;
	return (1.0 + 0.28 * broad + 0.2 * near) * vec3(1.0, 1.0 + 0.09 * broad, 1.0);
}
