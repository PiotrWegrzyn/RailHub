shader_type spatial;
render_mode blend_premul_alpha, depth_prepass_alpha, specular_disabled, cull_disabled;

/// Trees on upright sheets, each a picture drawn ahead from where the map is seen, after the look trial's
/// (shaders/tree.gdshader), but many of them may stand in one mesh.
/// UV: the picture's place on its sheet, or on all of it where INSTANCE_CUSTOM says which part that is.
/// COLOR: its tint, half as bright as it is, and how far out of its crown its light is told from.

uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float light = 2.0;
uniform float fresh = 1.45;
/// Whether every tree says itself where on the sheet it is, or one mesh of many knows it.
uniform bool told = true;
uniform vec3 sun = vec3(-0.62, 0.80, 0.34);

varying float crown;
varying vec3 tint;

void vertex() {
	if (told) {
		UV = INSTANCE_CUSTOM.xy + UV * INSTANCE_CUSTOM.zw;
	}
	crown = COLOR.a * 16.0;
	tint = COLOR.rgb * 2.0;
}

void fragment() {
	// a little sharper than its size asks for, or a wood runs together into a cloud
	vec4 seen = texture(picture, UV, -0.6);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	LIGHT_VERTEX = VERTEX + (VIEW_MATRIX * vec4(normalize(sun) * crown, 0.0)).xyz;
	vec3 colour = min(seen.rgb / max(seen.a, 0.004), vec3(1.0));
	float grey = dot(colour, vec3(0.2126, 0.7152, 0.0722));
	ALBEDO = max(mix(vec3(grey), colour, fresh), vec3(0.0)) * light * tint;
	ALPHA = seen.a;
	PREMUL_ALPHA_FACTOR = seen.a;
	ROUGHNESS = 1.0;
}
