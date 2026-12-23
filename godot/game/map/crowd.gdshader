shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_prepass_alpha, shadows_disabled, cull_disabled, skip_vertex_transform;

/// Pictures of small things with their shade (studio.gd), one instance each. A picture stands upright through the
/// foot of its thing, and what of it lies nearer to the viewer than that lies on the ground.
/// MODEL_MATRIX holds no turn: its first column is how far the picture reaches left, right and up, its second how
/// far down, in metres. INSTANCE_CUSTOM: where on the sheet it is.

uniform sampler2D sheet : source_color, filter_linear_mipmap, repeat_disable;
uniform float light = 2.0;
/// The way across the picture and the way over the ground to the viewer, and how much of a metre up and of one
/// towards the viewer shows.
uniform vec3 across;
uniform vec3 nearer;
uniform vec2 shows;

void vertex() {
	vec3 reach = MODEL_MATRIX[0].xyz;
	float down = MODEL_MATRIX[1].x;
	float x = mix(-reach.x, reach.y, VERTEX.x);
	float y = VERTEX.y > 0.0 ? VERTEX.y * reach.z : VERTEX.y * down;
	vec3 at = MODEL_MATRIX[3].xyz + across * x;
	at += y > 0.0 ? vec3(0.0, y / shows.x, 0.0) : nearer * (-y / shows.y);
	UV = INSTANCE_CUSTOM.xy + INSTANCE_CUSTOM.zw * vec2(VERTEX.x, (reach.z - y) / (reach.z + down));
	VERTEX = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
}

void fragment() {
	vec4 seen = texture(sheet, UV, -0.5);
	ALBEDO = seen.rgb / max(seen.a, 0.004) * light;
	ALPHA = seen.a;
	PREMUL_ALPHA_FACTOR = seen.a;
}
