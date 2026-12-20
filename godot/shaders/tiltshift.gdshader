shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform float focus = 0.55;
uniform float band = 0.22;
uniform float strength = 2.2;

const vec2 TAPS[6] = vec2[](
	vec2(-0.840, -0.074), vec2(-0.203, 0.621), vec2(0.473, -0.480),
	vec2(0.896, 0.412), vec2(-0.322, -0.933), vec2(0.519, 0.767)
);

void fragment() {
	float d = max(abs(SCREEN_UV.y - focus) - band, 0.0) / (1.0 - band);
	float radius = d * strength;
	vec2 px = SCREEN_PIXEL_SIZE * radius * 6.0;
	vec4 c = textureLod(screen_tex, SCREEN_UV, 0.0);
	if (radius > 0.01) {
		c = vec4(0.0);
		for (int i = 0; i < 6; i++) {
			c += textureLod(screen_tex, SCREEN_UV + TAPS[i] * px, radius * 1.1);
		}
		c /= 6.0;
	}
	float vignette = smoothstep(1.25, 0.45, length((SCREEN_UV - 0.5) * vec2(1.2, 1.0)));
	c.rgb *= mix(0.88, 1.0, vignette);
	float grain = fract(sin(dot(FRAGCOORD.xy, vec2(12.9898, 78.233))) * 43758.5453);
	c.rgb += (grain - 0.5) * 0.012;
	COLOR = c;
}
