shader_type canvas_item;

// A board of the windows' furniture: a rounded plate of wood or marble with a bronze rim lit from
// the upper left, let into what is round it, and the soft shadow it throws.

uniform sampler2D grain : source_color, repeat_enable, filter_linear_mipmap;
uniform vec2 size = vec2(100.0);
uniform vec4 radii = vec4(12.0);
uniform float spread = 24.0;
uniform float grain_size = 576.0;
uniform vec2 grain_from = vec2(0.0);
uniform vec4 tint : source_color = vec4(1.0);
uniform vec4 rim_light : source_color = vec4(0.91, 0.76, 0.58, 1.0);
uniform vec4 rim : source_color = vec4(0.66, 0.5, 0.34, 1.0);
uniform vec4 rim_dark : source_color = vec4(0.36, 0.25, 0.16, 1.0);
uniform float rim_width = 2.0;
uniform float edge = 0.0;
uniform float sunk = 0.0;
uniform float shadow = 0.5;
uniform vec2 shadow_shift = vec2(0.0, 5.0);
uniform vec4 left_tint : source_color = vec4(0.0);
uniform float left_width = 0.0;

varying vec2 at;

void vertex() {
	at = UV * (size + 2.0 * spread) - spread;
}

float outside(vec2 p, vec4 r) {
	vec2 half_size = size * 0.5;
	p -= half_size;
	r.xy = p.x > 0.0 ? r.yz : r.xw;
	r.x = p.y > 0.0 ? r.y : r.x;
	vec2 q = abs(p) - half_size + r.x;
	return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r.x;
}

void fragment() {
	float far = outside(at, radii);
	float soft = max(fwidth(far), 0.0001) * 0.75;
	vec2 slope = vec2(dFdx(far), dFdy(far));
	slope = length(slope) > 0.0 ? normalize(slope) : vec2(0.0, -1.0);

	vec4 body = vec4(texture(grain, (at + grain_from) / grain_size).rgb * tint.rgb, 1.0);
	if (at.x < left_width) {
		body.rgb = left_tint.rgb;
	}
	float inner = -far - rim_width - edge;
	float shade = exp(-max(inner, 0.0) / 5.0) * sunk;
	float above = clamp(-slope.y * 0.6 - slope.x * 0.35 + 0.35, 0.0, 1.0);
	body.rgb *= 1.0 - shade * mix(0.35, 1.0, above);

	float lit = dot(slope, normalize(vec2(-0.5, -0.85)));
	vec3 metal = lit > 0.0 ? mix(rim.rgb, rim_light.rgb, lit) : mix(rim.rgb, rim_dark.rgb, -lit * 0.8);
	float round_ = clamp((-far - edge) / max(rim_width, 0.001), 0.0, 1.0);
	metal *= 0.86 + 0.28 * sin(round_ * 3.14159);
	float is_rim = smoothstep(-soft, soft, inner);
	vec3 colour = mix(metal, body.rgb, rim_width > 0.0 ? is_rim : 1.0);
	float is_edge = smoothstep(-soft, soft, -far - edge);
	colour = mix(vec3(0.1, 0.065, 0.045), colour, edge > 0.0 ? is_edge : 1.0);

	float cover = smoothstep(soft, -soft, far);
	float cast = outside(at - shadow_shift, radii + 4.0);
	float dark = shadow * pow(clamp(1.0 - (cast + 6.0) / (spread * 0.9), 0.0, 1.0), 2.2);
	COLOR = vec4(mix(vec3(0.05, 0.03, 0.02), colour, cover), max(cover, dark)) * vec4(1.0, 1.0, 1.0, COLOR.a);
}
