## Where the windows ask about the game and tell it what the player does: the core (game/core.gd) where
## it knows the question, else a sample answer from samples/, exported from a real game of the Python
## version by tools/godot/window_samples.py.
extends RefCounted

const SAMPLES := "res://game/windows/samples/"

## Which game's samples answer: "early" (June 1868) or "late" (May 1968).
static var game := "early"
## Whether to ask only the samples, as pictures of the windows do.
static var samples_only := false
## The questions last answered by a sample, for finding what the core still lacks.
static var from_samples: Dictionary = {}
static var _read: Dictionary = {}
static var _core: Object
static var _looked := false


static func core() -> Object:
	if not _looked:
		_looked = true
		var tree := Engine.get_main_loop() as SceneTree
		_core = tree.root.get_node_or_null("Core")
	return null if samples_only else _core


static func ask(question: String, args := {}) -> Variant:
	var asked := core()
	if asked != null:
		var answer: Variant = asked.ask(question, args)
		if answer != null:
			return answer
	from_samples[question] = true
	return sample(question, args)


static func act(what: String, args := {}) -> Dictionary:
	var asked := core()
	if asked != null:
		var done: Variant = asked.act(what, args)
		if done is Dictionary:
			return done
	return {"ok": false, "message": "Not made yet: %s" % what}


static func sample(question: String, args := {}) -> Variant:
	var path := "%s%s/%s.json" % [SAMPLES, game, question]
	if not _read.has(path):
		_read[path] = _with_cells(JSON.parse_string(FileAccess.get_file_as_string(path))) if FileAccess.file_exists(path) else {}
	var answers: Dictionary = _read[path]
	var key := _key(args)
	if answers.has(key):
		return answers[key]
	return answers.get("", null)


static func _key(args: Dictionary) -> String:
	if args.is_empty():
		return ""
	var parts: Array[String] = []
	for name in args:
		var value: Variant = args[name]
		parts.append("%d,%d" % [value.x, value.y] if value is Vector2i else str(value))
	return " ".join(parts)


## Cells, written as [column, row] under the names ending in "cell" and "cells", as Vector2i.
static func _with_cells(told: Variant, name := "") -> Variant:
	if told is Dictionary:
		for key in told:
			told[key] = _with_cells(told[key], key)
	elif told is Array:
		if name.ends_with("cell") and told.size() == 2:
			return Vector2i(told[0], told[1])
		for number in told.size():
			told[number] = _with_cells(told[number], name.trim_suffix("s") if name.ends_with("cells") else "")
	return told
