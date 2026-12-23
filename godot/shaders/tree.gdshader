shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, specular_disabled, cull_disabled;

// Trees, bushes and hedges on upright sheets, each a picture drawn ahead by build_trees.py from where the scene is seen. A sheet
// stands through its tree's trunk, so what is in front of a tree hides it. The sheet's own place in the picture comes with it.

uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
// How much of the light the pictures' lightest point gives back.
uniform float light = 1.7;
uniform vec3 sun = vec3(-0.62, 0.80, 0.34);

varying float crown;
varying vec3 tint;

void vertex() {
	UV = INSTANCE_CUSTOM.xy + UV * INSTANCE_CUSTOM.zw;
	crown = COLOR.a * 16.0;
	tint = COLOR.rgb * 2.0;
}

void fragment() {
	vec4 seen = texture(picture, UV);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	// The picture holds the tree's own shade: only what others throw falls on it, so light is told from just outside its crown.
	LIGHT_VERTEX = VERTEX + (VIEW_MATRIX * vec4(normalize(sun) * crown, 0.0)).xyz;
	ALBEDO = min(seen.rgb / max(seen.a, 0.004), vec3(1.0)) * light * tint;
	ALPHA = seen.a;
	PREMUL_ALPHA_FACTOR = seen.a;
	ROUGHNESS = 1.0;
}
