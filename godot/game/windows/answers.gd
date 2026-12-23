## Where the windows ask about the game and tell it what the player does: the core (game/core.gd) where
## it knows the question, else a sample answer from samples/, exported from a real game of the Python
## version by tools/godot/window_samples.py.
extends RefCounted

const Saves := preload("saves.gd")
const SAMPLES := "res://game/windows/samples/"

## Which game's samples answer: "early" (June 1868) or "late" (May 1968).
static var game := "early"
## Whether to ask only the samples, as pictures of the windows do.
static var samples_only := false
## The questions last answered by a sample, for finding what the core still lacks.
static var from_samples: Dictionary = {}
static var _read: Dictionary = {}
## What was last counted of the whole map: question to [what it was counted of, answer].
static var _counted: Dictionary = {}


## Whether the core answers this question or does this.
static func knows(name: String) -> bool:
	return ClassDB.class_exists("RailCore") and Core.has(name) and not (samples_only and FileAccess.file_exists("%s%s/%s.json" % [SAMPLES, game, name]))


static func ask(question: String, args := {}) -> Variant:
	if question == "saves" and not samples_only:
		return Saves.told()
	if knows(question):
		return Core.ask(question, args)
	from_samples[question] = true
	return sample(question, args)


## Another game is on, of which nothing was counted yet.
static func begin() -> void:
	_counted.clear()


## An answer about the whole map, asked for again only once something is built or a month is over.
static func counted(question: String, args := {}) -> Variant:
	var now: Dictionary = ask("versions")
	var of := [args, now.built, now.railway, now.months]
	if not _counted.has(question) or _counted[question][0] != of:
		_counted[question] = [of, ask(question, args)]
	return _counted[question][1]


static func act(what: String, args := {}) -> Dictionary:
	match what:
		"save_game": return Saves.save_game(args.name)
		"export_save": return Saves.export_save(args.name, args.path)
		"export_milestones": return Saves.export_milestones(args.path)
		"import_save": return Saves.import_save(args.path)
	if knows(what):
		return Core.act(what, args)
	return {"ok": false, "message": "Not made yet: %s" % what}


static func sample(question: String, args := {}) -> Variant:
	var path := "%s%s/%s.json" % [SAMPLES, game, question]
	if not _read.has(path):
		_read[path] = _with_cells(JSON.parse_string(FileAccess.get_file_as_string(path))) if FileAccess.file_exists(path) else {}
	var answers: Dictionary = _read[path]
	var key := _key(args)
	if answers.has(key):
		return answers[key]
	if args.size() == 1 and answers.has("%s %s" % [args.keys()[0], key]):
		return answers["%s %s" % [args.keys()[0], key]]
	# A sample knows the answer to a question asked a little differently only by its first words.
	return answers.get(key.left(maxi(key.rfind(" "), 0)), answers.get("", null))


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
