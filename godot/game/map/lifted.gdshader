shader_type canvas_item;

/// What lies under it with some of its shade taken off.

uniform sampler2D under : hint_screen_texture, repeat_disable, filter_nearest;
uniform float brighter = 1.4;

void fragment() {
	COLOR = vec4(textureLod(under, SCREEN_UV, 0.0).rgb * brighter, 1.0);
}
