## The map of a new game as its towns grow through history, seen behind the waiting screen: the middle of it, with
## nothing told over it. It stands still between two looks, as the core goes on growing it.
extends Node3D

const METRES := 1700.0

var flags := {"metres": str(METRES), "quiet": ""}
var parts := {}
var quality := Quality.new()


func _ready() -> void:
	var grid: Dictionary = Core.land().grid
	flags.at = "%d,%d" % [int(grid.cols) / 2, int(grid.rows) / 2]
	parts.map = (load("res://game/map/map.tscn") as PackedScene).instantiate()
	add_child(parts.map)
	add_child(quality)
	for told: CanvasItem in [parts.map.names, parts.map.lots] + parts.map.find_children("*", "MapCompass", true, false):
		told.hide()
