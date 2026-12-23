shader_type spatial;
render_mode cull_disabled, depth_draw_never;

/// A rail as a ribbon on the plane of its top: the bright head, and from afar also the rusty body below it and its
/// shadow, each as wide as it looks from where the camera stands, their edges covering a part of a pixel. A head
/// narrower than a pixel is drawn a pixel wide and fainter, so it never breaks up or goes missing.
/// UV: metres along and which edge, -1 or 1. UV2: the head's half width and whether the rail is laid in lengths.

#include "res://shaders/bar.gdshaderinc"

uniform bool only_head = false;
uniform vec3 sun = vec3(0.0, 1.0, 0.0);
uniform float panel = 9.0;

const float LEAST = 0.95;
const float FAINTEST = 0.42;
const float FOOT = 0.0625;
const float HIGH = 0.15;
const float DEEP = 0.195;

varying float at;
varying float run;
varying float px;
varying vec2 body;
varying vec2 dark;
varying float half_head;
varying float jointed;

void vertex() {
	vec3 mid = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec2 across = normalize(NORMAL.xz);
	vec4 clip = PROJECTION_MATRIX * VIEW_MATRIX * vec4(mid, 1.0);
	float metres = 2.0 * clip.w / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	vec3 eye = (PROJECTION_MATRIX[3][3] > 0.5) ? normalize(INV_VIEW_MATRIX[2].xyz) : normalize(CAMERA_POSITION_WORLD - mid);
	px = pixel_along(across, eye, metres);
	half_head = UV2.x;
	float lean = dot(eye.xz, across) / max(eye.y, 0.15);
	float fall = -dot(sun.xz, across) / max(sun.y, 0.2);
	float narrow = clamp(half_head / 0.036, 0.35, 1.0);
	body = vec2(min(-half_head, lean * HIGH - FOOT * narrow), max(half_head, lean * HIGH + FOOT * narrow));
	float shadow = (fall + lean) * DEEP;
	dark = vec2(min(body.x, shadow - half_head), max(body.y, shadow + half_head));
	vec2 reach = only_head ? vec2(-half_head, half_head) : dark;
	at = UV.y < 0.0 ? reach.x - px * 1.5 : reach.y + px * 1.5;
	run = UV.x;
	jointed = UV2.y;
	VERTEX += vec3(across.x, 0.0, across.y) * at;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	float wide = 2.0 * half_head / px;
	float half_wide = half_head * max(1.0, LEAST / wide);
	// where the two rails of a track all but touch they grow fainter still, so that track stays a dark line
	float strength = max(min(1.0, wide / LEAST), FAINTEST * clamp(0.26 / px, 0.25, 1.0));
	float head = cover(at, -half_wide, half_wide, px) * strength;
	// the wheels keep a band bright in the middle, and the edges stay duller
	float sharp = 1.0 - smoothstep(0.008, 0.022, px);
	float edge = smoothstep(0.42, 0.80, abs(at + 0.004) / half_head) * sharp;
	vec3 steel = mix(vec3(0.60, 0.585, 0.56), vec3(0.200, 0.165, 0.140), edge);
	float gap = abs(mod(run + 0.5 * panel, panel) - 0.5 * panel);
	float long_px = length(vec2(dFdx(run), dFdy(run)));
	steel *= 1.0 - 0.8 * jointed * sharp * clamp((0.005 + 0.5 * long_px - gap) / long_px, 0.0, 1.0) * min(0.010 / long_px, 1.0);
	if (only_head) {
		ALBEDO = steel;
		ALPHA = head;
		ROUGHNESS = 0.42;
		METALLIC = 0.35;
		SPECULAR = 0.4;
	} else {
		float iron = cover(at, body.x, body.y, px);
		float shade = cover(at, dark.x, dark.y, px) * 0.42;
		float below = iron + (1.0 - iron) * shade;
		float whole = head + (1.0 - head) * below;
		vec3 rust = vec3(0.034, 0.021, 0.015);
		vec3 c = steel * head + (1.0 - head) * iron * rust;
		ALBEDO = c / max(whole, 1e-3);
		ALPHA = whole;
		float shine = head / max(whole, 1e-3);
		ROUGHNESS = mix(1.0, 0.42, shine);
		METALLIC = 0.35 * shine;
		SPECULAR = 0.4 * shine;
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}
