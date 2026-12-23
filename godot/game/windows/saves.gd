## The player's saves, one file each in user://saves: the game as the core writes it, with a first line of
## its own saying what is in it, so that the saves are listed without reading them whole.
##
## Named saves are the player's. With every year that begins the game is kept as "autosave 1", the one
## before it moving down a place, and every five years as a milestone too, named after the game and the year
## with a dash no name the player types can hold.
extends RefCounted

const FOLDER := "user://saves"
const SUFFIX := ".save"
const FORMAT := 1
const AUTOSAVES := 2
const AUTOSAVE := "autosave"
const MILESTONE_YEARS := 5
const DASH := " – "
const LONGEST := 40

## Which game is in play, the same in every save of it, and what else to keep with it: where the map is
## looked at and the cards at its edge (windows.gd).
static var game := ""
static var kept := Callable()
static var _read: Dictionary = {}


static func begin_game() -> void:
	game = "%08x%08x" % [randi(), randi()]


static func path_of(name_: String) -> String:
	return FOLDER.path_join(name_ + SUFFIX)


## Every save, the newest first, with why one can't be loaded as its `problem`.
static func told() -> Dictionary:
	var found: Array = []
	for file in DirAccess.get_files_at(FOLDER) if DirAccess.dir_exists_absolute(FOLDER) else PackedStringArray():
		if file.ends_with(SUFFIX):
			found.append(about(file.trim_suffix(SUFFIX)))
	found.sort_custom(func(one: Dictionary, other: Dictionary) -> bool: return [one.moment, other.name] > [other.moment, one.name])
	var home := OS.get_environment("HOME")
	var folder := ProjectSettings.globalize_path(FOLDER)
	return {"folder": "~" + folder.trim_prefix(home) if home != "" and folder.begins_with(home) else folder, "game": game, "saves": found}


## What a save's first line says of it.
static func about(name_: String) -> Dictionary:
	var changed := FileAccess.get_modified_time(path_of(name_))
	if not _read.has(name_) or _read[name_].changed != changed:
		var found := _header(path_of(name_), name_)
		found.changed = changed
		_read[name_] = found
	return _read[name_]


static func _header(path: String, name_: String) -> Dictionary:
	var found := {"name": name_, "problem": "", "date": "", "title": "", "saved_at": "", "moment": "", "game": "",
		"autosave": name_.to_lower().begins_with(AUTOSAVE), "milestone": name_.contains(DASH)}
	var file := FileAccess.open(path, FileAccess.READ)
	var reading := JSON.new()
	if file == null or reading.parse(file.get_line().trim_suffix(",") + "}") != OK or not reading.data is Dictionary or not reading.data.get("save") is Dictionary:
		found.problem = "'%s' is not a RailHub save." % name_
		return found
	var said: Dictionary = reading.data.save
	if int(said.get("format", 0)) != FORMAT:
		found.problem = "'%s' was saved in format %d, and this version of the game reads only format %d, so it can't be loaded." % [name_, said.get("format", 0), FORMAT]
		return found
	found.moment = str(said.saved_at)
	found.saved_at = found.moment.left(16)
	for part in ["date", "title", "game"]:
		found[part] = str(said[part])
	found.kept = said.get("kept", {})
	return found


## Why the player can't save under this name, or "".
static func problem(name_: String) -> String:
	var plain := name_.strip_edges()
	if plain == "":
		return "Give the save a name."
	if plain.length() > LONGEST:
		return "Keep the name to %d letters." % LONGEST
	if _letters("^[\\w ,.'()-]+$").search(plain) == null or plain.begins_with("."):
		return "Use letters, digits, spaces and - _ ' . , ( ) only."
	if plain.to_lower().begins_with(AUTOSAVE):
		return "Names starting with 'autosave' are kept for autosaves."
	return ""


static func _letters(of: String) -> RegEx:
	return RegEx.create_from_string("(*UCP)" + of)


static func save_game(name_: String) -> Dictionary:
	var wrong := problem(name_)
	if wrong == "":
		wrong = _write(name_.strip_edges())
	return _done(wrong, "Saved as '%s'." % name_.strip_edges())


## Keeps the game as the newest autosave, and every five years as a milestone too, under a free name: one
## played again from an older save gets a number.
static func autosave() -> Dictionary:
	var now: Dictionary = Core.ask("game")
	var said := "Autosaved"
	var wrong := ""
	if int(now.year) % MILESTONE_YEARS == 0:
		var milestone := _free("%s%s%d" % [_plain(now.title), DASH, now.year])
		wrong = _write(milestone)
		said = "Saved '%s'" % milestone
	if wrong == "":
		wrong = _write(AUTOSAVE)
	if wrong != "":
		return _done("Autosave failed: %s" % wrong, "")
	for number in range(AUTOSAVES, 1, -1):
		var older := path_of("%s %d" % [AUTOSAVE, number - 1])
		if FileAccess.file_exists(older):
			DirAccess.rename_absolute(older, path_of("%s %d" % [AUTOSAVE, number]))
	DirAccess.rename_absolute(path_of(AUTOSAVE), path_of(AUTOSAVE + " 1"))
	_read.clear()
	return _done("", said)


## Writes the game beside its save first, so that one half written never takes a good one's place.
static func _write(name_: String) -> String:
	DirAccess.make_dir_recursive_absolute(FOLDER)
	var part := path_of(name_) + ".part"
	var wrong := Core.save(part)
	if wrong != "":
		return wrong
	var whole := FileAccess.get_file_as_string(part)
	var now: Dictionary = Core.ask("game")
	var said := {"save": {"format": FORMAT, "title": now.title, "date": now.date, "game": game,
		"saved_at": Time.get_datetime_string_from_system(false, true), "kept": kept.call() if kept.is_valid() else {}}}
	var file := FileAccess.open(part, FileAccess.WRITE)
	if file == null:
		return "Can't write %s" % part
	file.store_line(JSON.stringify(said).trim_suffix("}") + ",")
	file.store_string(whole.substr(whole.find("{") + 1))
	file.close()
	_read.erase(name_)
	return "" if DirAccess.rename_absolute(part, path_of(name_)) == OK else "Can't write %s" % path_of(name_)


static func export_save(name_: String, path: String) -> Dictionary:
	var wrong := DirAccess.copy_absolute(path_of(name_), path)
	return _done("" if wrong == OK else "Can't write %s" % path, "Kept as %s." % path.get_file())


## Every milestone of the game in play that can be loaded, in one zip file.
static func export_milestones(path: String) -> Dictionary:
	var zip := ZIPPacker.new()
	if zip.open(path) != OK:
		return _done("Can't write %s" % path, "")
	var many := 0
	for save: Dictionary in told().saves:
		if save.milestone and save.problem == "" and save.game == game:
			zip.start_file(save.name + SUFFIX)
			zip.write_file(FileAccess.get_file_as_bytes(path_of(save.name)))
			zip.close_file()
			many += 1
	zip.close()
	return _done("", "Kept %d saves in %s." % [many, path.get_file()])


## Brings in a save file from elsewhere, under a name no save has yet.
static func import_save(path: String) -> Dictionary:
	var name_ := _plain(path.get_file().trim_suffix(SUFFIX)).left(LONGEST).strip_edges()
	var found := _header(path, path.get_file())
	if found.problem != "":
		return _done(found.problem, "")
	if problem(name_) != "":
		name_ = "Imported %s" % name_ if name_ != "Game" else "Imported save"
	name_ = _free(name_.left(LONGEST - 5).strip_edges())
	DirAccess.make_dir_recursive_absolute(FOLDER)
	if DirAccess.copy_absolute(path, path_of(name_)) != OK:
		return _done("Can't read %s" % path, "")
	return _done("", "Imported as '%s'." % name_).merged({"name": name_})


## A name without what a save's can't hold.
static func _plain(words: String) -> String:
	var found := ""
	for each in _letters("[\\w ,.'()-]+").search_all(words):
		found += each.get_string()
	return "Game" if found.strip_edges() == "" else " ".join(found.split(" ", false))


static func _free(name_: String) -> String:
	var found := name_
	var number := 2
	while FileAccess.file_exists(path_of(found)):
		found = "%s (%d)" % [name_, number]
		number += 1
	return found


static func _done(wrong: String, right: String) -> Dictionary:
	return {"ok": wrong == "", "message": right if wrong == "" else wrong}
