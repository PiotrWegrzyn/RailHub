shader_type spatial;
render_mode unshaded, blend_mul, cull_disabled, depth_test_disabled, shadows_disabled, fog_disabled;

/// Where the earth of an orchard is trodden bare (cover.gdshader), seen from straight above: no tuft stands there.

uniform sampler2D soft : filter_linear_mipmap, repeat_disable;

void fragment() {
	float deep = (texture(soft, UV).r - 0.5) * 4.0;
	ALBEDO = vec3(1.0 - smoothstep(-0.9, -0.5, deep), 1.0, 1.0);
}
