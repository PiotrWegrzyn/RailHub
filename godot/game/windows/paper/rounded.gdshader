shader_type canvas_item;
// A picture with its corners rounded off.

uniform vec2 box = vec2(100.0);
uniform float radius = 8.0;

void fragment() {
	vec2 past = abs(UV - 0.5) * box - 0.5 * box + radius;
	float off = length(max(past, 0.0)) - radius;
	COLOR.a *= clamp(0.5 - off / fwidth(off), 0.0, 1.0);
}
