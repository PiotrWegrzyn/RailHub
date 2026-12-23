shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled, shadows_disabled;
stencil_mode write, compare_always, 1;

// Marks where a pond's water is deep enough to mirror what stands round it (mirrored.gdshader).

void fragment() {
	if (COLOR.r < 0.1) {
		discard;
	}
	ALBEDO = vec3(0.0);
	ALPHA = 0.0;
}
