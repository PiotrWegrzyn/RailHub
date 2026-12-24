extends SceneTree
## Plays the map with a made-up pointer and takes pictures, off the screen:
##
##   godot --path godot --resolution 1600x900 --position 9000,9000 \
##       --script $PWD/tools/godot/map_play.gd -- \
##       --start=poland-1868 --at=62,58 --metres=500 --out=DIR \
##       "--steps=take track; point 60,58; click; point 66,55; shot plan; click; wait 0.5; shot laid"
##
## Steps: take TOOL [name=value …], act NAME [name=value …], point COL,ROW, click, right, wheel N, key NAME, view COL,ROW METRES,
## lens [NAME [GOOD]], outline COL,ROW …, select [COL,ROW], visit [COL,ROW], months N, wait SECONDS, ask NAME,
## shot NAME, time COL,ROW (how long showing what a click would do takes), lot N (points at the middle of the Nth lot for
## sale), buy N (buys it and puts the map up anew), drawn (waits until all that is in the picture stands).
## --density=2 plays as on a screen with twice as many pixels.

var _game: Node
var _at := Vector2.ZERO


func _initialize() -> void:
	_game = (load("res://game/game.tscn") as PackedScene).instantiate()
	root.add_child(_game)
	_play()


func _play() -> void:
	await process_frame
	root.content_scale_factor = float(_game.flags.get("density", "1"))
	await create_timer(2.5).timeout
	var tools: Node = _game.parts.building
	tools.told.connect(func(message: String, ok: bool) -> void: print("TOLD ", "ok  " if ok else "NO  ", message))
	for heard: String in ["station_glanced", "station_picked", "cell_picked", "land_picked"]:
		tools.connect(heard, func(what: Variant) -> void: print("PICKED ", heard, " ", what))
	for step: String in _game.flags.steps.split(";"):
		var words := step.strip_edges().split(" ", false)
		if words.is_empty():
			continue
		await _do(words, _game.parts.building)
	quit()


func _do(words: PackedStringArray, tools: Node) -> void:
	var map: Node = _game.parts.map
	match words[0]:
		"take":
			var with := {}
			for each in words.slice(2):
				var both := each.split("=", true, 1)
				with[both[0]] = _read(both[1])
			tools.take(words[1] if words.size() > 1 else "", with)
		"act":
			var given := {}
			for each in words.slice(2):
				var both := each.split("=", true, 1)
				given[both[0]] = _read(both[1])
			print("DID ", Core.act(words[1], given))
		"point":
			_at = map.view.unproject_position(Core.place(_cell(words[1])))
			var moved := InputEventMouseMotion.new()
			moved.position = _at
			root.push_input(moved, true)
			await create_timer(0.4).timeout
			print("NOTE ", tools._note._text.text)
		"click": await _press(MOUSE_BUTTON_LEFT)
		"right": await _press(MOUSE_BUTTON_RIGHT)
		"wheel":
			for k in absi(int(words[1])):
				await _press(MOUSE_BUTTON_WHEEL_UP if int(words[1]) > 0 else MOUSE_BUTTON_WHEEL_DOWN)
			await create_timer(0.3).timeout
		"lens": map.lens(words[1] if words.size() > 1 else "", words[2].replace("_", " ") if words.size() > 2 else "")
		"outline": map.outline(Array(words.slice(1)).map(_cell))
		"select", "visit": map.call(words[0], _cell(words[1]) if words.size() > 1 else null)
		"months":
			Core.play_months(int(words[1]))
			await process_frame
		"key":
			var key := InputEventKey.new()
			key.keycode = OS.find_keycode_from_string(words[1])
			key.pressed = true
			root.push_input(key)
			await create_timer(0.3).timeout
		"view":
			map.view.jump(Core.place(_cell(words[1])), float(words[2]))
			await create_timer(1.0).timeout
		"drawn":
			var since := Time.get_ticks_msec()
			await process_frame
			while not map.drawn() and Time.get_ticks_msec() - since < 20000:
				await process_frame
			print("DRAWN in %d ms" % (Time.get_ticks_msec() - since))
		"lot":
			var one: Dictionary = map.lots.all[int(words[1])]
			var place := Vector3(one.middle[0], 0.0, one.middle[1]) * Core.METRES
			map.view.jump(place, map.view.span)
			await process_frame
			_at = map.view.unproject_position(place)
			var over := InputEventMouseMotion.new()
			over.position = _at
			root.push_input(over, true)
			await create_timer(0.4).timeout
		"buy":
			var done := Core.act("buy_land", {"lot": Array(map.lots.all[int(words[1])].lot)})
			print("DID ", done)
			if done.ok:
				_game.start_again({"at": "%d,%d" % [done.middle_cell.x, done.middle_cell.y], "metres": str(map.view.span)})
				await process_frame
		"wait": await create_timer(float(words[1])).timeout
		"time":
			var took := PackedFloat32Array()
			for k in 40:
				tools._over = _cell(words[1]) + Vector2i(k % 8, k / 8)
				tools._reach_of = null
				var began := Time.get_ticks_usec()
				tools._preview()
				took.append((Time.get_ticks_usec() - began) / 1000.0)
			took.sort()
			print("TOOK median %.1f ms, longest %.1f ms" % [took[20], took[-1]])
		"ask": print("ASKED ", Core.ask(words[1]))
		"shot":
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s/%s.png" % [_game.flags.out, words[1]])


func _press(button: MouseButton) -> void:
	for down: bool in [true, false]:
		var press := InputEventMouseButton.new()
		press.button_index = button
		press.position = _at
		press.pressed = down
		press.factor = 1.0
		root.push_input(press, true)
	await create_timer(0.15).timeout


static func _cell(text: String) -> Vector2i:
	var both := text.split(",")
	return Vector2i(int(both[0]), int(both[1]))


static func _read(text: String) -> Variant:
	if text.contains(","):
		return _cell(text)
	if text.is_valid_int():
		return int(text)
	return {"true": true, "false": false}.get(text, text.replace("+", " "))
