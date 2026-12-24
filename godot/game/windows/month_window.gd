## One of the cards at the right edge opened (notes.gd): what came up and went near each station in a month,
## outlined on the map, or a piece of news with its story and what it changes.
extends "kit/window.gd"

const BuildingTile := preload("building_tile.gd")
const BESIDE := 290.0

var note: Dictionary = {}
var _outlined: Array = []


func _init() -> void:
	stands = Stands.FREE
	wanted = Vector2(380, 0)


func place(screen: Vector2, box: Vector2) -> Vector2:
	return Vector2(maxf(screen.x - BESIDE - box.x, 8.0), stage.under_bar())


func refresh() -> void:
	super()
	var cells: Array = note.told.stations.reduce(func(all: Array, one: Dictionary) -> Array: return all + one.cells, []) if note.kind == "month" else []
	if cells != _outlined:
		_outlined = cells
		stage.outline(cells, false)


func close() -> void:
	stage.outline([], false)
	super()
	stage.notes.refresh.call_deferred()


func head() -> Dictionary:
	if note.kind == "month":
		return {"title": "Near your stations", "icon": Icons.HOME, "subtitle": note.told.date}
	return {"title": note.told.title, "icon": Icons.NEWSPAPER, "subtitle": note.told.date}


func build(ui: Rows) -> void:
	if note.kind != "month":
		ui.text(note.told.story, "", {"wrap": true})
		if not note.told.changes.is_empty():
			ui.section("What it changes")
		for line in note.told.changes:
			var row := ui.row({"gap": 6})
			row.text("•", "bronze", {"stand": "top"})
			row.text(line, "", {"wrap": true})
		return
	ui.text("Outlined on the map. What changed within reach of:", "muted small")
	for number in note.told.stations.size():
		var station: Dictionary = note.told.stations[number]
		if number > 0:
			ui.line()
		var top := ui.row({"gap": 8})
		top.text(station.name, "bold", {"stand": "middle"})
		top.push()
		top.knob(Icons.CROSSHAIRS, stage.look_at.bind(station.station), {"tip": "Look at it on the map", "size": 26.0})
		var changes: Dictionary = station.changes
		var in_order: Array = changes.keys()
		var kinds := in_order.duplicate()
		kinds.sort_custom(func(a: String, b: String) -> bool: return changes[a] > changes[b] or changes[a] == changes[b] and in_order.find(a) < in_order.find(b))
		for kind in kinds:
			var count := int(changes[kind])
			var row := ui.row({"gap": 10})
			row.draw(BuildingTile, {"kind": kind, "box": Vector2(58, 45), "gone": count < 0})
			row.text("%+d" % count, "gain bold" if count > 0 else "loss bold", {"stand": "middle", "width": 26, "text": "right"})
			row.text(Words.capital(kind), "", {"stand": "middle"})
