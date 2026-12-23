shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, specular_disabled, cull_disabled;

// Trees, bushes and hedges on upright sheets, each a picture drawn ahead by build_trees.py from where the scene is seen. A sheet
// stands through its tree's trunk, so what is in front of a tree hides it. The sheet's own place in the picture comes with it.

uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
// How much of the light the pictures' lightest point gives back.
uniform float light = 2.0;
// How much greener leaves are than the pictures, whose own shade has greyed them.
uniform float fresh = 1.45;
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
	vec3 colour = min(seen.rgb / max(seen.a, 0.004), vec3(1.0));
	float grey = dot(colour, vec3(0.2126, 0.7152, 0.0722));
	ALBEDO = max(mix(vec3(grey), colour, fresh), vec3(0.0)) * light * tint;
	ALPHA = seen.a;
	PREMUL_ALPHA_FACTOR = seen.a;
	ROUGHNESS = 1.0;
}
