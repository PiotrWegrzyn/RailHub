## The saves in play: a tab to save the game under a name, over an older save or as a new one, and a tab
## to load any save, autosaves and milestones included, and to carry save files in and out.
extends "kit/window.gd"

const SaveList := preload("save_list.gd")
const Saves := preload("saves.gd")

var tab := 0
var name_ := ""
var selected := ""
var message := ""
var failed := false


func _init() -> void:
	wanted = Vector2(600, 500)
	scrolls = false
	keeps = ["tab", "name_", "selected"]


func head() -> Dictionary:
	return {"title": "Save and load", "icon": Icons.SAVE}


func build(ui: Rows) -> void:
	ui.tabs(["Save", "Load"], tab, func(to: int) -> void: tab = to)
	var told: Dictionary = Answers.ask("saves")
	if tab == 0:
		_build_save(ui, told.saves)
	else:
		_build_load(ui, told)


func _build_save(ui: Rows, saves: Array) -> void:
	var mine := saves.filter(func(save: Dictionary) -> bool: return not save.get("autosave", false) and not save.get("milestone", false))
	SaveList.show(ui, mine, selected, func(to: String, _twice: bool) -> void:
		selected = to
		name_ = to)
	var problem := Saves.problem(name_)
	var there := problem == "" and FileAccess.file_exists(Saves.path_of(name_.strip_edges()))
	var row := ui.row()
	row.field(name_, func(to: String) -> void: name_ = to, {"hint": "Name of the save", "entered": func(_to: String) -> void: _save(), "stand": "fill"})
	row.button("%s  %s" % [Icons.SAVE, "Overwrite" if there else "Save"], _save, {"look": "Main", "off": problem != "", "width": 150.0})
	if problem != "" and name_ != "":
		ui.text(problem, "loss")
	elif message != "":
		_say(ui)
	else:
		ui.text("Pick a save to write over it, or type a new name.", "muted")


func _build_load(ui: Rows, told: Dictionary) -> void:
	var saves: Array = told.saves
	SaveList.show(ui, saves, selected, func(to: String, twice: bool) -> void:
		selected = to
		if twice:
			_load())
	ui.button("%s  Load" % Icons.FOLDER_OPEN, _load, {"look": "Main", "fill": true, "off": not SaveList.loadable(saves, selected)})
	SaveList.files(ui, saves, selected, _carried, told.get("game", ""))
	if message != "":
		_say(ui)
	else:
		ui.text("Loading leaves this game; save it first to keep it.", "muted")


func _say(ui: Rows) -> void:
	ui.text(message, "loss" if failed else "gain", {"cut": true, "tip": message})


## A save file was carried in or out: {ok, message, name}
func _carried(done: Dictionary) -> void:
	if done.message != "":
		message = done.message
		failed = not done.ok
	selected = done.get("name", selected)


func _save() -> void:
	if Saves.problem(name_) != "":
		return
	var done := Answers.act("save_game", {"name": name_})
	failed = not done.ok
	message = done.message
	if done.ok:
		stage.tell(message.trim_suffix("."))


## Stays open until the save stands in place of this game: one that can't be read is told of here.
func _load() -> void:
	if SaveList.loadable(Answers.ask("saves").saves, selected):
		stage.load_wanted.emit(selected)
