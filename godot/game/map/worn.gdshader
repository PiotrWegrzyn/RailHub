shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, specular_disabled, cull_disabled;

/// Ground worn bare in the grass of a garden, under what stands there and where people tread, fading out into it as
/// the lanes of a village do (street.gdshader). INSTANCE_CUSTOM: how far it reaches either way, in metres; the sheet
/// it is drawn on reaches a metre further.

uniform sampler2DArray paving : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rough : filter_linear_mipmap, repeat_enable;
uniform float light = 1.3;

const vec3 DRY = vec3(0.235, 0.232, 0.075);
const float EARTH = 6.0;
const float REPEAT = 8.4;

varying vec2 spot;
varying vec2 off;
varying flat vec2 reach;

float bumps(vec2 p) {
	return texture(rough, p / 64.0).g;
}

void vertex() {
	spot = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	reach = INSTANCE_CUSTOM.xy;
	off = VERTEX.xz * (reach + 1.0);
}

void fragment() {
	float pixel = max(length(fwidth(spot)), 0.02);
	float deep = (1.0 - length(off / reach)) * min(reach.x, reach.y);
	float bare = deep + (bumps(spot * 0.45) - 0.5) * 1.1 + (bumps(spot * 1.7 + 5.0) - 0.5) * 0.6;
	float blade = (bumps(spot * vec2(9.0, 13.0)) - 0.5) * 0.5 * (1.0 - smoothstep(0.04, 0.14, pixel));
	float cover = smoothstep(-0.10 - pixel, 0.10 + pixel, bare + blade);
	float dried = 0.55 * smoothstep(-0.7, 0.1, bare) * (1.0 - smoothstep(0.6, 1.0, length(off / (reach + 1.0))));
	vec3 ground = texture(paving, vec3(spot / REPEAT, EARTH)).rgb * light * (0.84 + 0.32 * bumps(spot * 0.3 + 11.0));
	ground *= mix(0.86, 1.0, smoothstep(0.0, 0.5, bare));
	vec3 seen = ground * cover + DRY * dried * (1.0 - cover);
	float all = cover + dried * (1.0 - cover);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = seen / max(all, 0.004);
	ALPHA = all;
	PREMUL_ALPHA_FACTOR = all;
	ROUGHNESS = 1.0;
}
