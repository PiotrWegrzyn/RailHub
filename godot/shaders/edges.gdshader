shader_type canvas_item;
render_mode blend_premul_alpha, unshaded;
// The picture is a little darker towards its corners, with a faint grain over it. What lies under is not read, only covered by so much:
// reading it would mean copying the whole screen in every frame.

const float GRAIN = 0.012;

void fragment() {
	float middle = smoothstep(1.25, 0.45, length((SCREEN_UV - 0.5) * vec2(1.2, 1.0)));
	float grain = fract(sin(dot(FRAGCOORD.xy, vec2(12.9898, 78.233))) * 43758.5453);
	COLOR = vec4(vec3(grain * GRAIN), 0.12 * (1.0 - middle) + GRAIN);
}
