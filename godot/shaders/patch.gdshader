shader_type spatial;
render_mode depth_draw_never, specular_disabled, cull_disabled;

// Bare ground laid on the meadow: stubble or a farmyard. The picture's alpha is the share of the ground that lies lower than each
// spot. Where the ground thins out towards its edges the lowest go first, so that single stalks and clods are the last to be seen;
// from afar, where the picture no longer tells spots apart, the whole of it fades.

#include "res://shaders/field.gdshaderinc"

uniform float metres = 8.5;
// Whether how much ground there is lies in the vertices' alpha, or along the first of their places in a picture.
uniform bool in_alpha = false;

varying vec3 world;
varying vec2 spot;
varying float full;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	spot = VERTEX.xz / metres;
	full = in_alpha ? COLOR.a : UV.x;
}

void fragment() {
	vec4 seen = texture(picture, spot);
	float ragged = (vnoise(world.xz * 0.8) - 0.5) * 0.5 + (vnoise(world.xz * 2.7) - 0.5) * 0.35;
	float cover = full + ragged * 4.0 * full * (1.0 - full);
	float blur = 0.12 + 0.88 * smoothstep(0.5, 4.5, textureQueryLod(picture, spot).y);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = seen.rgb * light * ripeness(world.xz);
	ALPHA = clamp((seen.a - 1.0 + cover) / blur + 0.5, 0.0, 1.0) * smoothstep(0.0, 0.1, full);
	ALPHA = mix(ALPHA, 1.0, smoothstep(0.92, 1.0, full));
	ROUGHNESS = 1.0;
}
