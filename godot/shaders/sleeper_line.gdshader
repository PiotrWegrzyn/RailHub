shader_type spatial;
render_mode cull_disabled, depth_draw_never, specular_disabled;

/// A sleeper from afar: its top, the side of it that shows and its shadow as one bar on the plane of its top, with
/// edges that cover a part of a pixel. Where sleepers come closer on the screen than three pixels two are drawn
/// as one, and further still four, so that they never melt into stripes.
/// INSTANCE_CUSTOM: as in sleeper.gdshader but the last: which of four it is.

#include "res://shaders/bar.gdshaderinc"

uniform sampler2D wood : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 sun = vec3(0.0, 1.0, 0.0);
uniform float apart = 0.5625;

const float HIGH = 0.055;
const float LEAST = 2.9;

varying vec2 at;
varying vec2 px;
varying vec2 top;
varying vec4 body;
varying vec4 dark;
varying float shade;
varying float row;
varying float faint;
varying float run;

void vertex() {
	vec3 mid = MODEL_MATRIX[3].xyz;
	float long = length(MODEL_MATRIX[0].xyz);
	float wide = length(MODEL_MATRIX[2].xyz);
	vec2 u = MODEL_MATRIX[0].xz / long;
	vec2 v = -MODEL_MATRIX[2].xz / wide;
	vec4 clip = PROJECTION_MATRIX * VIEW_MATRIX * vec4(mid, 1.0);
	float metres = 2.0 * clip.w / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	vec3 eye = (PROJECTION_MATRIX[3][3] > 0.5) ? normalize(INV_VIEW_MATRIX[2].xyz) : normalize(CAMERA_POSITION_WORLD - mid);
	px = vec2(pixel_along(u, eye, metres), pixel_along(v, eye, metres));
	// two as one, then four: one of a pair fades while the other moves between them and takes over its width
	float merge = clamp(log2(LEAST * px.y / apart), 0.0, 2.0);
	float which = floor(INSTANCE_CUSTOM.w * 4.0 + 0.01);
	float first = clamp(merge, 0.0, 1.0);
	float second = clamp(merge - 1.0, 0.0, 1.0);
	faint = 1.0;
	float move = 0.0;
	if (mod(which, 2.0) > 0.5) {
		faint = 1.0 - first;
	} else {
		wide *= 1.0 + first;
		move = 0.5 * apart * first;
		if (which > 1.5) {
			faint = 1.0 - second;
		} else {
			wide *= 1.0 + second;
			move += apart * second;
		}
	}
	top = vec2(long, wide) * 0.5;
	vec2 lean = vec2(dot(eye.xz, u), dot(eye.xz, v)) / max(eye.y, 0.15) * HIGH;
	vec2 fall = lean - vec2(dot(sun.xz, u), dot(sun.xz, v)) / max(sun.y, 0.2) * HIGH;
	body = vec4(min(-top, lean - top), max(top, lean + top));
	dark = vec4(min(body.xy, fall - top), max(body.zw, fall + top));
	vec2 corner = sign(VERTEX.xz);
	at = mix(dark.xy - px * 1.5, dark.zw + px * 1.5, corner * 0.5 + 0.5);
	vec2 where = u * at.x + v * (at.y + move);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(mid + vec3(where.x, 0.0, where.y), 1.0)).xyz;
	NORMAL = vec3(0.0, 1.0, 0.0);
	// each has a shade of its own, but from afar the ladder they make has to read, so there they are alike and darker
	float afar = smoothstep(0.045, 0.11, px.y);
	shade = mix(INSTANCE_CUSTOM.z * 2.0, 0.80, 0.75 * afar);
	row = floor(INSTANCE_CUSTOM.x * 8.0 + 0.01);
	run = at.x / long + 0.5;
}

void fragment() {
	float board = cover(at.x, -top.x, top.x, px.x) * cover(at.y, -top.y, top.y, px.y);
	float side = cover(at.x, body.x, body.z, px.x) * cover(at.y, body.y, body.w, px.y);
	float shadow = cover(at.x, dark.x, dark.z, px.x) * cover(at.y, dark.y, dark.w, px.y) * 0.45;
	float below = side + (1.0 - side) * shadow;
	float whole = board + (1.0 - board) * below;
	vec3 grain = mix(textureLod(wood, vec2(run, (row + 0.5) / 8.0), 4.0).rgb, vec3(0.046, 0.030, 0.020), 0.6 * smoothstep(0.045, 0.11, px.y)) * vec3(0.84, 0.79, 0.73) * shade;
	vec3 c = grain * (board + (1.0 - board) * side * 0.45);
	ALBEDO = c / max(whole, 1e-3);
	ALPHA = whole * faint;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ROUGHNESS = 1.0;
}
