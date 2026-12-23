## The saves as a list to pick from, and the buttons carrying save files between this game and others.
extends RefCounted

const Rows := preload("kit/rows.gd")
const Icons := preload("kit/icons.gd")
const Words := preload("kit/words.gd")
const Palette := preload("kit/palette.gd")
const Answers := preload("answers.gd")
const MILESTONE_DASH := " – "
const MAX_NAME := 40


## The list; `picked` is called with a save's name and whether it was double-clicked.
static func show(ui: Rows, saves: Array, selected: String, picked: Callable, o := {}) -> void:
	var held := ui.card({"room": Vector2(4, 4), "down": true, "fill": true, "height": o.get("height", 0.0)})
	held.box.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var list := held.scroll()
	list.box.add_theme_constant_override("separation", 0)
	if saves.is_empty():
		list.text("No saves yet.", "muted")
	for number in saves.size():
		var save: Dictionary = saves[number]
		var broken: bool = save.problem != ""
		var row := list.entry(save.name == selected, picked.bind(save.name, false), {
			"twice": picked.bind(save.name, true), "tip": save.problem if broken else ""})
		var words := row.column({"gap": 2})
		var top := words.row()
		top.text(save.name, "muted" if broken else "", {"fill": true, "cut": true})
		top.text(save.saved_at, "muted")
		if broken:
			words.text("Can't be loaded  %s" % Icons.QUESTION_CIRCLE, "muted")
		else:
			words.text(Words.DOT.join([save.date, save.title].filter(func(part: String) -> bool: return part != "")), "muted", {"cut": true})
		if number < saves.size() - 1:
			list.line()


static func problem(name_: String) -> String:
	var plain := name_.strip_edges()
	if plain == "":
		return "Give the save a name."
	if plain.length() > MAX_NAME:
		return "Keep the name to %d letters." % MAX_NAME
	var allowed := RegEx.create_from_string("^[\\w ,.'()-]+$")
	if allowed.search(plain) == null or plain.begins_with("."):
		return "Use letters, digits, spaces and - _ ' . , ( ) only."
	if plain.to_lower().begins_with("autosave"):
		return "Names starting with 'autosave' are kept for autosaves."
	return ""


static func loadable(saves: Array, name_: String) -> bool:
	return saves.any(func(save: Dictionary) -> bool: return save.name == name_ and save.problem == "")


## Export file, Import file and, for the milestones of the `game` in play, Export all. `told` is called
## with what came of it and the name a save came in under, if one did.
static func files(ui: Rows, saves: Array, selected: String, told: Callable, game := "") -> void:
	var row := ui.row()
	row.button("%s  Export file" % Icons.DOWNLOAD, _ask_where.bind("%s.save" % selected, "RailHub saves", func(path: String) -> void:
		told.call(_done("export_save", {"name": selected, "path": path}), "")), {
		"fill": true, "off": selected == "", "tip": "Keep this save as a file, to load it in the game online or offline."})
	row.button("%s  Import file" % Icons.UPLOAD, _ask_which.bind(func(path: String) -> void:
		var done := Answers.act("import_save", {"path": path})
		told.call(done.get("message", ""), done.get("name", ""))), {
		"fill": true, "tip": "Add a save file exported from the game online or offline."})
	if game == "":
		return
	var milestones := saves.filter(func(save: Dictionary) -> bool: return save.get("milestone", false) and save.problem == "" and save.game == game)
	row.button("%s  Export all (%d)" % [Icons.ARCHIVE, milestones.size()], _ask_where.bind("milestones.zip", "Zip files", func(path: String) -> void:
		told.call(_done("export_milestones", {"path": path}), "")), {
		"fill": true, "off": milestones.is_empty(),
		"tip": "The game saves itself on 1 January every five years. Keep all those saves of this game as one zip file."})


static func _done(what: String, args: Dictionary) -> String:
	return Answers.act(what, args).get("message", "")


static func _ask_where(name_: String, kind: String, then: Callable) -> void:
	DisplayServer.file_dialog_show("Export save", "", name_, false, DisplayServer.FILE_DIALOG_MODE_SAVE_FILE,
		["*.%s;%s" % [name_.get_extension(), kind]], _chosen.bind(then))


static func _ask_which(then: Callable) -> void:
	DisplayServer.file_dialog_show("Import save", "", "", false, DisplayServer.FILE_DIALOG_MODE_OPEN_FILE, ["*.save;RailHub saves"], _chosen.bind(then))


static func _chosen(chosen: bool, paths: PackedStringArray, _kind: int, then: Callable) -> void:
	if chosen and not paths.is_empty():
		then.call(paths[0])
