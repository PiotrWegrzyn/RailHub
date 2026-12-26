## A train at a glance, what a left click on it on the map opens: what it does now and where it is going, what it
## pulls and how full, and the schedule it runs with its stops, with the button opening all of it among the trains.
extends "kit/window.gd"

const Engines := preload("engines.gd")
const TrainsWindow := preload("trains_window.gd")

var train := ""
var told: Dictionary = {}


func _init() -> void:
	stands = Stands.SIDE
	wanted = Vector2(560, 0)
	most = 640.0


func refresh() -> void:
	var answer: Variant = Answers.ask("train", {"train": train})
	if answer == null:
		close()
		return
	told = answer
	super()


func head() -> Dictionary:
	return {"title": told.title, "icon": Icons.TRAIN, "subtitle": Engines.title(told.engine)}


func build(ui: Rows) -> void:
	var top := ui.row({"gap": 10})
	top.draw(Engines.Picture, {"engine": told.engine, "look": told.get("look", 0), "category": told.get("category", ""), "box": Vector2(92, 50)})
	var now := top.column({"gap": 2, "fill": true, "stand": "middle"})
	now.text(told.status, "bold", {"wrap": true})
	if told.onward != "":
		now.text("Next stop: %s" % told.onward, "muted", {"wrap": true})
	if told.warning != "":
		ui.text("%s  %s" % [Icons.EXCLAMATION_TRIANGLE, told.warning], "loss", {"wrap": true})
	TrainsWindow.pulling(ui, told)
	ui.section("Schedule")
	ui.text(told.schedule_title if told.schedule_title != "" else "none", "" if told.schedule_title != "" else "muted", {"cut": true, "tip": told.schedule_title})
	TrainsWindow.its_stops(ui, told)
	ui.space(4)
	ui.button("Open the train", func() -> void:
		stage.open("trains", {"tab": 0, "train": train, "maximized": true})
		close(), {"look": "Main", "fill": true, "tip": "All of it among your trains: what its ride earns, its route on the map, its schedule, upgrading and selling it"})
