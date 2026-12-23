shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;

/// A tuft as the ground draws it from afar: how light it is, how dry, its own number and what it covers. Of a flower
/// only its petals, how light they are, in whichever colour blooms there.

uniform bool flowers = false;

varying flat float own;

void vertex() {
	own = COLOR.r;
}

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	if (flowers) {
		float most = max(t.r, max(t.g, t.b));
		float petal = smoothstep(-0.02, 0.10, max(t.r, t.b) - t.g * 0.90) * t.a;
		COLOR = vec4(pow(most, 2.2) / 0.87 / 1.8 * petal, own * petal, 0.0, petal);
	} else {
		// how much straw is in the blade here, not how dry it is: only that may be mixed with its neighbours
		COLOR = vec4((0.6 * t.r + 0.4 * t.g), clamp(t.b * 1.5 - 0.45, 0.0, 1.0) * t.a, own * t.a, t.a);
	}
}
