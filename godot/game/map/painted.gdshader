shader_type spatial;
render_mode depth_draw_never, specular_disabled, cull_disabled;

/// A field drawn by the first game's painter (painted.gd), lying on the ground: its picture's own colours in the sun, darker in the
/// shade of what stands beside it.

uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
/// What the sun and the film make of a colour is undone, so that the picture comes out as it was painted.
uniform vec3 light = vec3(1.0);
uniform vec3 deep = vec3(1.0);

void fragment() {
	vec4 seen = texture(picture, UV, -0.35);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = pow(seen.rgb, deep) * light;
	ALPHA = seen.a;
	ROUGHNESS = 1.0;
}
