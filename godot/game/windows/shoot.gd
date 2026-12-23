## Takes pictures of the windows, off screen:
##
##     godot --path godot --position 4000,4000 res://game/windows/shoot.tscn -- --out=DIR
##         [--size=1280x800] [--scale=2] [--game=early] SHOT ...
##
## A SHOT is a name, then what to show: name,window=station,cell=12:30,point=400:300,press=Text,game=late.
## `live` asks the core instead of the samples, played on to a date with these words (live=1875)
## or to where the year's cards are picked (live=picks).
## Each `press` clicks the button whose words hold that text; `set.NAME=VALUE` sets a variable of the window
## and `call.NAME=VALUE` calls a function of it.
extends Node

const Stage := preload("stage.gd")
const Answers := preload("answers.gd")

var out := "/tmp"
var shots: Array = []
var stage: CanvasLayer
var _first := "early"
var _playing := ""


func _ready() -> void:
	var size := Vector2(1280, 800)
	var grown := 2.0
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.substr(6)
		elif arg.begins_with("--size="):
			var parts := arg.substr(7).split("x")
			size = Vector2(float(parts[0]), float(parts[1]))
		elif arg.begins_with("--scale="):
			grown = float(arg.substr(8))
		elif arg.begins_with("--game="):
			Answers.game = arg.substr(7)
		else:
			shots.append(arg)
	Answers.samples_only = true
	var window := get_window()
	window.size = Vector2i(size * grown)
	window.content_scale_factor = grown
	var back := TextureRect.new()
	back.texture = ImageTexture.create_from_image(Image.load_from_file(ProjectSettings.globalize_path("res://").path_join("../web/menu.webp")))
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	back.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	add_child(back)
	_first = Answers.game
	_play(_first)
	for shot in shots:
		await _shoot(shot)
	get_tree().quit()


## Answers with the samples of a game, on the land it was played on.
func _play(game: String) -> void:
	_playing = game
	Answers.game = game
	Core.open("res://data/starts/%s.json" % {"early": "poland-1868", "late": "poland-1968"}[game])


func _shoot(shot: String) -> void:
	var parts := shot.split(",")
	var told: Array = []
	for part in Array(parts).slice(1):
		var at: int = part.find("=")
		told.append([part.left(at) if at >= 0 else part, part.substr(at + 1) if at >= 0 else ""])
	if stage != null:
		stage.queue_free()
		await get_tree().process_frame
	if _playing != _first or not Answers.samples_only:
		_play(_first)
	Answers.samples_only = true
	stage = Stage.new()
	stage.still = true
	add_child(stage)
	var shown: Node = null
	for each in told:
		match each[0]:
			"game": _play(each[1])
			"bar": stage.furnish()
			"live":
				Answers.samples_only = false
				Core.act("pause", {"paused": false})
				for step in 1200:
					if each[1] == "" or each[1] == "picks" and Core.ask("boards").choosing != null or Core.ask("bar").date.contains(each[1]):
						break
					if each[1] == "picks":
						Core.advance(2.0)
					else:
						Core.play_months(1)
			"window":
				var args := {}
				for more in told:
					if more[0] in ["cell", "station"]:
						var c: PackedStringArray = more[1].split(":")
						args[more[0]] = Vector2i(int(c[0]), int(c[1]))
					elif more[0].begins_with("set."):
						args[more[0].substr(4)] = str_to_var(more[1].replace("_", " "))
				shown = stage.open(each[1], args)
			"scene":
				shown = load("res://game/" + each[1]).new()
				shown.set("stage", stage)
				for more in told:
					if more[0].begins_with("set."):
						shown.set(more[0].substr(4), str_to_var(more[1].replace("_", " ")))
				stage.root.add_child(shown)
				stage.root.move_child(shown, 2)
			"press":
				await _frames(3)
				var button := _button(stage.root, each[1].replace("_", " "))
				if button == null:
					printerr("no button with ", each[1])
				else:
					button.pressed.emit()
			"point":
				var p: PackedStringArray = each[1].split(":")
				stage.point(Vector2(float(p[0]), float(p[1])))
			"tree":
				await _frames(20)
				_tell(stage.root, each[1].replace("_", " "), 0)
			"note":
				stage.notes.add(each[1], Answers.sample("month_changes") if each[1] == "month" else Answers.sample("headlines")[0])
			"note_open":
				stage.notes._press(stage.notes.notes[int(each[1])])
			"wait":
				await _frames(int(each[1]))
			"type":
				await _frames(3)
				var fields: Array = stage.root.find_children("*", "LineEdit", true, false)
				fields[-1].text = each[1].replace("_", " ")
				fields[-1].text_changed.emit(fields[-1].text)
	for each in told:
		if each[0].begins_with("call."):
			await _frames(3)
			shown.callv(each[0].substr(5), [] if each[1] == "" else [str_to_var(each[1].replace("_", " "))])
		elif each[0] == "after":
			await _frames(int(each[1]))
		elif each[0] == "scroll":
			stage.refresh_soon()
			await _frames(6)
			var bars: Array = stage.root.find_children("*", "ScrollContainer", true, false).filter(func(bar: ScrollContainer) -> bool: return bar.is_visible_in_tree() and bar.get_v_scroll_bar().visible)
			bars[-1].scroll_vertical = int(each[1])
	for pass_ in 3:
		await _frames(3)
		if shown != null and is_instance_valid(shown) and shown.has_method("refresh"):
			shown.refresh()
	await _frames(24)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, parts[0]])
	print("SHOT ", parts[0])


func _frames(count: int) -> void:
	for frame in count:
		await get_tree().process_frame


func _button(from: Node, words: String) -> Button:
	if from is Button and from.is_visible_in_tree() and (from.text.contains(words) or str(from.get_meta("tip", "")).begins_with(words)):
		return from
	for number in range(from.get_child_count() - 1, -1, -1):
		var found := _button(from.get_child(number), words)
		if found != null:
			return found
	return null


## Prints the pieces under the first one of this kind, each with where it stands and how much room it wants.
func _tell(from: Node, kind: String, depth: int) -> void:
	if depth == 0 and not (from.get_class().contains(kind) or str(from.get("text")).begins_with(kind)):
		for child in from.get_children():
			_tell(child, kind, 0)
		return
	if from is Control and from.is_visible_in_tree():
		if depth == 0:
			var over := from
			for up in 5:
				over = over.get_parent()
				print("in ", over.get_class(), " ", over.size.round(), " wants ", over.get_combined_minimum_size().round())
		print("  ".repeat(depth), from.get_class(), " ", from.position.round(), " ", from.size.round(), " wants ", from.get_combined_minimum_size().round(), " ", from.get("text") if from.get("text") != null else "")
		for child in from.get_children():
			_tell(child, kind, depth + 1)
