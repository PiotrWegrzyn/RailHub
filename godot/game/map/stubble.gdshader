shader_type spatial;
render_mode depth_draw_never, specular_disabled, cull_disabled;

/// The ground of a field of any outline (wheat.gd), after the look trial's (shaders/patch.gdshader). Round it the grass dries and
/// wears thin, then stubble shows between it, spot by spot as the picture's alpha ranks them, until nothing else is left. From
/// afar, where the picture no longer tells spots apart, the whole of it fades.
/// UV: the spot, in the field's own frame. UV2: how far inside the field it lies and how far past where the wheat stands.

#include "res://shaders/field.gdshaderinc"

uniform float metres = 8.5;
uniform vec3 dry = vec3(0.235, 0.232, 0.075);

/// How far outside its edge a field begins to dry the meadow and how far inside that all is bare.
const float OUTSIDE = 2.0;
const float INSIDE = 3.0;
const float ROW = 0.25;

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 seen = texture(picture, UV / metres);
	float afar = textureQueryLod(picture, UV / metres).y;
	float bare = clamp((UV2.x + OUTSIDE) / (OUTSIDE + INSIDE), 0.0, 1.0);
	float row = floor(UV.y / ROW);
	float rows = hash21(vec2(row, 3.0)) - 0.5 + vnoise(vec2(UV.x * 0.7, row * 7.31)) - 0.5;
	rows *= 0.22 * (1.0 - smoothstep(1.5, 3.5, afar));
	float wander = (vnoise(world.xz * 0.21) - 0.5) * 0.42 + (vnoise(world.xz * 0.8 + 5.0) - 0.5) * 0.2;
	bare += 4.0 * bare * (1.0 - bare) * (wander + rows);
	float worn = 0.5 * smoothstep(0.0, 0.5, bare);
	float cover = smoothstep(0.28, 1.0, bare) * smoothstep(-0.3, 0.3, UV2.y);
	float blur = mix(0.5, 8.0, smoothstep(0.5, 4.5, afar));
	cover = clamp((seen.a - 1.0) / blur + cover * (1.0 + 1.0 / blur), 0.0, 1.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALPHA = cover + worn * (1.0 - cover);
	ALBEDO = mix(dry, seen.rgb * light * ripeness(world.xz), cover / max(ALPHA, 0.001));
	ROUGHNESS = 1.0;
}
