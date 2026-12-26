shader_type spatial;
render_mode blend_premul_alpha, depth_prepass_alpha, specular_disabled, cull_disabled;

/// What grows on farms, on upright strips and sheets: pictures of the previous game's plants (godot/blender/build_crops.py), which
/// come in with their colours multiplied by how much they cover.
/// COLOR: how light it is, half of it (MapCrops.LIGHTEST), how far up the strip, whether its ends are round as a bush is (1) or it is the first (0.2) or the other (0.4) of two
/// sorts that grow among each other, and how many of the stalks there stand.

#include "res://game/map/drifts.gdshaderinc"

uniform sampler2D picture : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float light = 0.62;
uniform float fresh = 1.2;
/// How far out of its crown, towards the sun, a tree's light is told from, so that it lies in no shade of its own.
uniform float crown = 0.0;
uniform vec3 sun = vec3(-0.62, 0.80, 0.34);
/// How many stalks a strip has from one end to where it begins again.
uniform float stalks = 600.0;
/// How much lighter or darker a crop stands here and there over a field.
uniform float patchy = 0.0;
/// The same of one bunch of stalks beside another.
uniform float flecked = 0.0;

varying vec2 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

vec3 linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

void fragment() {
	// a little sharper than its size asks for, or a field runs together into a haze
	vec4 seen = texture(picture, UV, -0.5);
	float stand = COLOR.a;
	if (COLOR.b > 0.1 && COLOR.b < 0.5) {
		stand *= COLOR.b < 0.3 ? first_sort(place) : 1.0 - first_sort(place);
	}
	if (stand < 0.995) {
		float round_off = sqrt(1.0 - (1.0 - stand) * (1.0 - stand)) + 0.3 * (vnoise(UV * vec2(260.0, 160.0)) - 0.5);
		seen *= COLOR.b > 0.5 ? smoothstep(-0.08, 0.08, round_off - abs(COLOR.g - 0.4) / 0.6) : step(hash21(vec2(floor(UV.x * stalks), 5.0)), stand);
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	LIGHT_VERTEX = VERTEX + (VIEW_MATRIX * vec4(normalize(sun) * crown, 0.0)).xyz;
	vec3 colour = linear(min(seen.rgb / max(seen.a, 0.004), vec3(1.0)));
	float grey = dot(colour, vec3(0.2126, 0.7152, 0.0722));
	float pixel = max(length(dFdx(place)), length(dFdy(place)));
	float here = max(1.0 + patchy * drift(place) + flecked * fleck(place, pixel), 0.2);
	ALBEDO = max(mix(vec3(grey), colour, fresh), vec3(0.0)) * COLOR.r * 2.0 * light * here;
	ALPHA = seen.a;
	PREMUL_ALPHA_FACTOR = seen.a;
	ROUGHNESS = 1.0;
}
