shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, depth_draw_never, shadows_disabled;

/// The whole picture a little darker, for a lens to stand out on.

uniform vec4 colour : source_color;

void vertex() {
	POSITION = vec4(VERTEX.xy, 0.5, 1.0);
}

void fragment() {
	ALBEDO = colour.rgb;
	ALPHA = colour.a;
}
