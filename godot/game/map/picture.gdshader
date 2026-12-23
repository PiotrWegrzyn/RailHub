shader_type spatial;
render_mode unshaded, depth_draw_always, shadows_disabled, cull_disabled;

/// A picture of a model with its shade, lit as it was taken, on a box and a piece of ground standing where the
/// model would: whichever of them a place is seen on, it is the same place of the picture.

uniform sampler2D sheet : source_color, filter_linear_mipmap, repeat_disable;
uniform float light = 2.0;

void fragment() {
	// a little sharper than its size asks for
	vec4 seen = texture(sheet, UV, -0.5);
	if (seen.a < 0.02) {
		discard;
	}
	ALBEDO = seen.rgb / seen.a * light;
	ALPHA = seen.a;
}
