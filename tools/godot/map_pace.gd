extends SceneTree
## How long a frame of the map takes at each zoom while it is dragged across, in milliseconds. The variable
## before the command has macOS give the keyboard back at once to whatever the user is typing in:
##
##   __CFBundleIdentifier=org.godotengine.godot godot --path godot --disable-vsync --resolution 1600x900 --position 9000,9000 \
##       --script ../tools/godot/map_pace.gd -- --start=own-1903 --at=124,140 [--spans=9000,4000] [--density=2]
##
## On a Retina MacBook the whole screen is --resolution 3024x1890 --density=2.


func _initialize() -> void:
	var game: Node = (load("res://game/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	_go(game)


func _go(game: Node) -> void:
	await process_frame
	root.content_scale_factor = float(game.flags.get("density", "1"))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var port := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(port, true)
	await create_timer(1.0).timeout
	var map: Node = game.parts.map
	var view: Camera3D = map.view
	var middle: Vector3 = view.target
	var spans: PackedStringArray = game.flags.get("spans", "9000,4000,2000,1000,500,250,100,40").split(",")
	for span in spans:
		var metres := float(span)
		view.jump(middle, metres)
		await create_timer(2.0).timeout
		var times := PackedFloat32Array()
		var card := PackedFloat32Array()
		var processor := PackedFloat32Array()
		var before := Time.get_ticks_usec()
		for k in 100:
			view.jump(middle + Vector3(metres * 0.006 * k, 0, 0), metres)
			await process_frame
			var now := Time.get_ticks_usec()
			times.append((now - before) / 1000.0)
			before = now
			card.append(RenderingServer.viewport_get_measured_render_time_gpu(port))
			processor.append(RenderingServer.viewport_get_measured_render_time_cpu(port) + RenderingServer.get_frame_setup_time_cpu())
		for one in [times, card, processor]:
			one.sort()
		print("%6d m: median %5.1f  worst tenth %5.1f  worst %5.1f ms; card %5.1f, renderer %4.1f; %d drawn, %d k triangles" % [
			int(metres), times[50], times[90], times[99], card[50], processor[50], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000.0])
	quit()
