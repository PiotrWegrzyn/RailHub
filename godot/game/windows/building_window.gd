## The buildings of one kind in a cell, what a left click on one of them opens: how satisfied they are, what they
## make, take and hold, how last month went for them, the player's shares of them and where what they made went.
extends "hex_details.gd"

var kind := ""


func shows(answer: Dictionary) -> bool:
	return answer.buildings.any(func(row: Dictionary) -> bool: return row.kind == kind)


func head() -> Dictionary:
	var count: int = _row().count
	var rarity := Buildings.rarity_told(kind)
	var what := rarity if count == 1 else "%d %ss" % [count, rarity.to_lower()]
	return {"title": Words.capital(kind), "icon": Icons.HOME, "subtitle": "%s at %d, %d" % [what, cell.y, cell.x],
		"buttons": [[Icons.CROSSHAIRS, "Look at it on the map", stage.look_at.bind(cell)]]}


func _row() -> Dictionary:
	return told.buildings.filter(func(each: Dictionary) -> bool: return each.kind == kind)[0]


func build(ui: Rows) -> void:
	var row := _row()
	_building(ui, row, false)
	var made: Array = row.makes if row.work == null else row.makes + [row.work.good]
	handed(ui, told.handed.filter(func(each: Dictionary) -> bool: return each.good in made))
	ui.space(4)
	ui.button("Open the cell", stage.open.bind("cell", {"cell": cell}), {"fill": true, "tip": "Its land, its points, all that stands in it and what may come up there; a right click on the map opens this too"})
