## Where the windows ask about the game and tell it what the player does: the core (game/core.gd), and for the
## saves saves.gd.
extends RefCounted

const Saves := preload("saves.gd")

## What was last counted of the whole map: question to [what it was counted of, answer].
static var _counted: Dictionary = {}


## Whether the core answers this question or does this: some wait for how the map is to grow.
static func knows(name: String) -> bool:
	return Core.has(name)


static func ask(question: String, args := {}) -> Variant:
	return Saves.told() if question == "saves" else Core.ask(question, args)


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
	return Core.act(what, args)
