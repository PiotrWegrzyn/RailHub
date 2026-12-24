shader_type spatial;
render_mode blend_premul_alpha, depth_prepass_alpha, cull_disabled, specular_disabled, world_vertex_coords;

/// A bush of the meadow after the look trial's (shaders/bush.gdshader), a card with its photograph on it, in the game's sun already. The shade it throws is
/// that of a sheet nobody sees, as the trees', and it takes the shade of whatever stands further towards the sun.
/// INSTANCE_CUSTOM: which bush of the sheet it is, how big, how light. COLOR: what tints it where the land is not the player's.

uniform sampler2D bushes : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 right = vec3(1.0, 0.0, 0.0);
uniform vec3 back = vec3(0.0, 0.0, 1.0);
uniform vec3 sun = vec3(-0.62, 0.80, 0.34);
/// How much taller than on the picture an upright thing is, looked down on at the camera's angle.
uniform float stretch = 1.2247;
/// And how much longer than on the picture the ground is that runs away from the camera.
uniform float deep = 1.7321;

const float CARD = 6.4;
const vec2 SHEET = vec2(5.0, 2.0);
const float ROOT = 0.25;
/// How much of the sun and of the sky a leaf shows beside open ground.
const vec2 LEAFY = vec2(1.15, 1.1);

varying flat vec3 light_own;

void vertex() {
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float size = CARD * INSTANCE_CUSTOM.g;
	vec2 q = UV;
	vec2 square = vec2(mod(INSTANCE_CUSTOM.r, SHEET.x), SHEET.y - 1.0 - floor(INSTANCE_CUSTOM.r / SHEET.x));
	UV = (square + clamp(q, 0.002, 0.998)) / SHEET;
	VERTEX = root + right * (q.x - 0.5) * size + back * ROOT * size * deep + vec3(0.0, (1.0 - q.y) * size * stretch, 0.0);
	NORMAL = vec3(0.0, 1.0, 0.0);
	light_own = COLOR.rgb * INSTANCE_CUSTOM.b;
}

void fragment() {
	// a little sharper than its size asks for, or the leaves run together into a cloud
	vec4 t = texture(bushes, UV, -0.7);
	ALBEDO = t.rgb * light_own;
	ALPHA = t.a;
	AO = LEAFY.y;
	AO_LIGHT_AFFECT = 0.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	LIGHT_VERTEX = VERTEX + (VIEW_MATRIX * vec4(sun, 0.0)).xyz * 8.0;
}

void light() {
	DIFFUSE_LIGHT += 0.437 * LEAFY.x * ATTENUATION * LIGHT_COLOR / PI;
}
