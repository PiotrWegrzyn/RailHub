shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled, shadows_disabled;

/// The light round a building, a bright edge along its shape and what fades away from it, on a sheet that lies over the
/// ground before the building and stands up from the middle of it: so it shows over all behind the building and on the
/// ground, and hides behind what stands before it. VERTEX: 0 or 1 across the sheet; 0 at its foot, 1 where it bends and 2
/// at its top. COLOR: the light's.

/// How far every spot of the picture is from the building, in metres, and on it half a pixel of the picture below 0; how
/// many metres such a pixel is; and what the picture covers, in metres from the building's own middle as the map is seen:
/// its left lower corner and its right upper one.
uniform sampler2D away : filter_linear, repeat_disable;
uniform float pixel;
uniform vec4 covers;
/// How far the light reaches and how wide its edge is, in metres.
uniform vec2 reach = vec2(10.0, 1.0);

/// How high over the ground the sheet lies, over kerbs, track and what little grows there.
const float UP = 0.9;
/// How much whiter than the light its edge is, and how dense the light is beside it and how fast it fades.
const float WHITER = 0.25;
const float DENSE = 0.7;
const float FADES = 2.0;

varying vec2 seen;

void vertex() {
	vec3 back = INV_VIEW_MATRIX[2].xyz;
	float steep = back.y;
	float level = INV_VIEW_MATRIX[1].y;
	float bend = UP * level;
	float up = VERTEX.y < 0.5 ? covers.y - reach.x : VERTEX.y < 1.5 ? bend : covers.w + reach.x;
	seen = vec2(mix(covers.x - reach.x, covers.z + reach.x, VERTEX.x), up);
	vec3 at = INV_VIEW_MATRIX[0].xyz * seen.x + vec3(0.0, max(seen.y, bend) / level, 0.0);
	VERTEX = at + normalize(vec3(back.x, 0.0, back.z)) * max(bend - seen.y, 0.0) / steep;
}

void fragment() {
	vec2 held = clamp(seen, covers.xy, covers.zw);
	vec2 at = (held - covers.xy) / (covers.zw - covers.xy);
	float gap = texture(away, vec2(at.x, 1.0 - at.y)).r + distance(seen, held);
	float line = 1.0 - smoothstep(0.3 * reach.y, 1.2 * reach.y, gap);
	float light = DENSE * pow(max(1.0 - gap / reach.x, 0.0), FADES);
	ALBEDO = mix(COLOR.rgb, vec3(1.0), WHITER * line);
	ALPHA = COLOR.a * max(line, light) * clamp(gap / min(fwidth(seen.x), pixel) + 0.5, 0.0, 1.0);
}
