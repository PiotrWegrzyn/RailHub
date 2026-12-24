extends "window_hand.gd"
## Plays the program with a made-up mouse and keys and takes pictures, from the main menu or, with --start, in
## a game at once:
##
##   godot --path godot --resolution 2560x1600 --script $PWD/tools/godot/window_play.gd -- --out=DIR --quality=high \
##       "--steps=press New game; label 1868; press Start; ready; key T; wait 1; shot trains"
##
## Steps: press WORDS (a button), label WORDS, twice WORDS (a double click on a label), tip WORDS (what has such a
## tip), over WORDS (rests the mouse on what has such a tip), type WORDS, key NAME, at X,Y, point COL,ROW, click, right,
## wheel N, pan X,Y, drag X,Y X,Y, view COL,ROW METRES, lot Q,R METRES (looks at a lot for sale and points at it), open
## WINDOW [name=value …], act NAME [name=value …], ask NAME, months N, wait SECONDS, ready (until the waiting screen is
## gone), windows (which are open), cost WINDOW (how long filling it takes), do EXPRESSION with game, map, windows and
## tools, shot NAME.

const WaitingScreen := preload("res://game/windows/waiting_screen.gd")

var _shell: Node
var _game: Node


func _initialize() -> void:
	read_flags()
	var scene: PackedScene = load("res://game/game.tscn" if flags.has("start") else "res://game/menu/menu.tscn")
	_shell = scene.instantiate()
	root.add_child(_shell)
	_play()


func _play() -> void:
	await rest(3.0 if flags.has("start") else 1.0)
	_look()
	for step: String in flags.steps.split(";"):
		var words := step.strip_edges().split(" ", false)
		if not words.is_empty():
			await _do(words)
			_look()
	quit()


## Finds the game and what holds the windows, which come and go with the main menu.
func _look() -> void:
	_game = _shell if flags.has("start") else _shell.game if is_instance_valid(_shell.game) else null
	stage = _game.parts.windows if _game != null else _shell._held if is_instance_valid(_shell._held) else null


func _do(words: PackedStringArray) -> void:
	var more := " ".join(words.slice(1))
	match words[0]:
		"press": await _press(said("Button", more), more)
		"label": await _press(said("Label", more), more)
		"twice": await _press(said("Label", more), more, true)
		"tip": await _press(tipped(more), more)
		"over":
			var piece := tipped(more)
			if piece == null:
				print("Nothing tells ", more)
			else:
				await go_to(piece)
				await rest(0.5)
		"type": await type(more)
		"key":
			key(OS.find_keycode_from_string(more))
			await rest(0.4)
		"at": await move(_place(words[1]))
		"point":
			await move(_game.parts.map.view.unproject_position(Core.place(Vector2i(_place(words[1])))))
			await rest(0.4)
		"click": await click()
		"right": await click(MOUSE_BUTTON_RIGHT)
		"wheel":
			for k in absi(int(more)):
				button(MOUSE_BUTTON_WHEEL_UP if int(more) > 0 else MOUSE_BUTTON_WHEEL_DOWN, true)
			await rest(0.3)
		"pan": await pan(_place(words[1]))
		"drag": await drag(_place(words[1]), _place(words[2]))
		"view":
			_game.parts.map.view.jump(Core.place(Vector2i(_place(words[1]))), float(words[2]))
			await rest(1.0)
		"lot": await _look_at_lot(Vector2i(_place(words[1])), float(words[2]))
		"open":
			stage.open(words[1], _given(words.slice(2)))
			await rest(0.4)
		"act": print("Did ", words[1], ": ", Core.act(words[1], _given(words.slice(2))))
		"ask": print("Asked ", more, ": ", Core.ask(more))
		"months": Core.play_months(int(more))
		"wait": await rest(float(more))
		"ready":
			while root.get_children().any(func(one: Node) -> bool: return one is WaitingScreen) or _shell.get("_waiting") != null:
				await process_frame
			await rest(1.5)
		"windows": print("Open: ", stage.WINDOWS.keys().filter(func(name_: String) -> bool: return stage.is_open(name_)))
		"cost": await _cost(words[1])
		"do": _run(more)
		"shot": await shoot(more)
		_: print("No such step: ", " ".join(words))


func _look_at_lot(lot: Vector2i, metres: float) -> void:
	for one: Dictionary in Core.ask("land_offers").lots:
		if Vector2i(one.lot[0], one.lot[1]) == lot:
			var middle := Vector3(one.middle[0], 0.0, one.middle[1]) * Core.METRES
			_game.parts.map.view.jump(middle, metres)
			await rest(1.0)
			await move(_game.parts.map.view.unproject_position(middle))
			await rest(0.4)
			return
	print("No such lot: ", lot)


func _press(piece: Control, words: String, twice := false) -> void:
	if piece == null:
		print("Nothing says ", words)
		return
	await go_to(piece)
	await click()
	if twice:
		await click(MOUSE_BUTTON_LEFT, true)


func _run(words: String) -> void:
	var code := Expression.new()
	if code.parse(words, ["game", "map", "windows", "tools"]) != OK:
		print("Can't read ", words, ": ", code.get_error_text())
		return
	var parts: Dictionary = {} if _game == null else _game.parts
	print(words, " = ", code.execute([_game, parts.get("map"), stage, parts.get("building")], self))


## How long a window takes to open and to be filled anew, and how many frames a second go by meanwhile.
func _cost(name_: String) -> void:
	stage.close_all()
	await rest(0.3)
	var began := Time.get_ticks_usec()
	var window: Node = stage.open(name_)
	var opened := (Time.get_ticks_usec() - began) / 1000.0
	await rest(0.6)
	began = Time.get_ticks_usec()
	for k in 10:
		window.refresh()
	var filled := (Time.get_ticks_usec() - began) / 10000.0
	var frames := Engine.get_frames_drawn()
	await rest(1.5)
	print("%s: opens in %.0f ms, filled in %.1f ms, %.0f frames a second" % [name_, opened, filled, (Engine.get_frames_drawn() - frames) / 1.5])


static func _given(words: PackedStringArray) -> Dictionary:
	var found := {}
	for word in words:
		var both := word.split("=", true, 1)
		found[both[0]] = Vector2i(_place(both[1])) if both[1].contains(",") else str_to_var(both[1]) if str_to_var(both[1]) != null else both[1].replace("_", " ")
	return found


static func _place(words: String) -> Vector2:
	var both := words.split(",")
	return Vector2(float(both[0]), float(both[1]))
