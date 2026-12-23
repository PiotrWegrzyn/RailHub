shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, depth_test_disabled, specular_disabled, cull_disabled, shadows_disabled;
stencil_mode read, compare_equal, 1;

// What stands round a pond, upside down in it: dimmer and bluer than it is, and broken up by the ripples. It is seen only where the
// water is (pond.gdshader).

#include "res://shaders/noise.gdshaderinc"

uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
// Trees stand on upright sheets, each with its place in the picture; all else is solid.
uniform bool sheets = false;
uniform float light = 1.0;
uniform float water = 0.05;

varying vec2 spot;
varying flat vec4 place;

void vertex() {
	place = INSTANCE_CUSTOM;
	if (sheets) {
		UV = place.xy + UV * place.zw;
	}
	// Where on the water it is seen: a line of sight goes on from there as far as what is mirrored lies under it.
	vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 sight = (INV_VIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz;
	spot = (at + sight * (water - at.y) / sight.y).xz;
}

void fragment() {
	if (!sheets && !FRONT_FACING) {
		discard;
	}
	float ripple = vnoise(spot * vec2(2.2, 7.0)) + 0.5 * vnoise(spot * vec2(5.1, 15.0) + 9.0) - 0.75;
	vec2 at = UV;
	if (sheets) {
		float sway = vnoise(spot * vec2(0.4, 2.6) + 4.0) - 0.5;
		at.x = clamp(at.x + (0.04 * ripple + 0.09 * sway) * place.z, place.x, place.x + place.z);
	}
	vec4 seen = texture(picture, at);
	vec3 colour = seen.rgb;
	if (sheets) {
		colour = min(seen.rgb / max(seen.a, 0.004), vec3(1.0));
	} else {
		vec3 c = COLOR.rgb;
		colour *= mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
		seen.a = 1.0;
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = mix(colour * light, vec3(0.05, 0.08, 0.08), 0.25);
	ROUGHNESS = 1.0;
	ALPHA = seen.a * clamp(0.62 + 0.5 * ripple, 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = ALPHA;
}
