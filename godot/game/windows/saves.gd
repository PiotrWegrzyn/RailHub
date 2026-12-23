## The player's saves, one file each in user://saves: the game as the core writes it, with a first line of
## its own saying what is in it, so that the saves are listed without reading them whole.
##
## Named saves are the player's. With every year that begins the game is kept as "autosave 1", the one
## before it moving down a place, and every five years as a milestone too, named after the game and the year
## with a dash no name the player types can hold.
extends RefCounted

const Words := preload("kit/words.gd")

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
	found.sort_custom(func(one: Dictionary, other: Dictionary) -> bool: return [one.moment, one.name] > [other.moment, other.name])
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
	found.moment = str(said.get("saved_at", ""))
	found.saved_at = found.moment.left(16)
	for part in ["date", "title", "game"]:
		found[part] = str(said.get(part, ""))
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
		var title := _plain(now.title)
		var milestone := _free("%s%s%d" % ["Game" if title == "" else title, DASH, now.year])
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
	var failed := "The game couldn't be saved: can't write %s." % ProjectSettings.globalize_path(path_of(name_))
	if Core.save(part) != "":
		return failed
	var whole := FileAccess.get_file_as_string(part)
	var now: Dictionary = Core.ask("game")
	var said := {"save": {"format": FORMAT, "title": now.title, "date": now.date, "game": game,
		"saved_at": Time.get_datetime_string_from_system(false, true), "kept": kept.call() if kept.is_valid() else {}}}
	var file := FileAccess.open(part, FileAccess.WRITE)
	if file == null or not file.store_line(JSON.stringify(said).trim_suffix("}") + ",") or not file.store_string(whole.substr(whole.find("{") + 1)):
		return failed
	file.close()
	_read.clear()
	return "" if DirAccess.rename_absolute(part, path_of(name_)) == OK else failed


static func export_save(name_: String, path: String) -> Dictionary:
	if not FileAccess.file_exists(path_of(name_)):
		return _done("'%s' couldn't be read." % name_, "")
	return _done("" if DirAccess.copy_absolute(path_of(name_), path) == OK else "Can't write %s." % path, "")


## Every milestone of the game in play that can be loaded, in one zip file.
static func export_milestones(path: String) -> Dictionary:
	var zip := ZIPPacker.new()
	if zip.open(path) != OK:
		return _done("Can't write %s." % path, "")
	var many := 0
	for save: Dictionary in told().saves:
		if save.milestone and save.problem == "" and save.game == game:
			zip.start_file(save.name + SUFFIX)
			zip.write_file(FileAccess.get_file_as_bytes(path_of(save.name)))
			zip.close_file()
			many += 1
	zip.close()
	return _done("", "Exported %s in one zip file." % Words.count(many, "milestone save"))


## Brings in a save file from elsewhere, under a name no save has yet: the file's own without what a save's
## can't hold.
static func import_save(path: String) -> Dictionary:
	var file := path.get_file().trim_suffix(SUFFIX)
	var found := _header(path, file)
	if found.problem != "":
		return _done(found.problem, "")
	var name_ := _plain(file).left(LONGEST).strip_edges()
	if name_ == "":
		name_ = "Imported save"
	elif problem(name_) != "":
		name_ = ("Imported %s" % name_).left(LONGEST).strip_edges()
	name_ = _free(name_, LONGEST)
	DirAccess.make_dir_recursive_absolute(FOLDER)
	if DirAccess.copy_absolute(path, path_of(name_)) != OK:
		return _done("The save couldn't be added: can't read %s." % path, "")
	return _done("", "Imported '%s'." % name_).merged({"name": name_})


## A name without what a save's can't hold.
static func _plain(words: String) -> String:
	var found := ""
	for each in _letters("[\\w ,.'()-]+").search_all(words):
		found += each.get_string()
	return " ".join(found.split(" ", false))


## The name, or with the first number after it that no save has, cut to leave room for that in `most`
## letters if so many are given.
static func _free(name_: String, most := 0) -> String:
	var found := name_
	var number := 2
	while FileAccess.file_exists(path_of(found)):
		var ending := " (%d)" % number
		found = (name_ if most == 0 else name_.left(most - ending.length()).strip_edges()) + ending
		number += 1
	return found


static func _done(wrong: String, right: String) -> Dictionary:
	return {"ok": wrong == "", "message": right if wrong == "" else wrong}
