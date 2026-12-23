## What runs behind the main menu: the map of a ready game with its trains, as in play.
extends Node3D

const Sound := preload("../windows/kit/sound.gd")
const START := Core.STARTS + "/poland-1968.json"

## Where the map is looked at (map/map.gd reads them of its parent).
var flags := {"at": "57,58", "metres": "520"}
var parts := {}
var quality := Quality.new()


func _ready() -> void:
	Core.open(START)
	Core.act("pause", {"paused": false})
	for part in ["map", "trains"]:
		parts[part] = (load("res://game/%s/%s.tscn" % [part, part]) as PackedScene).instantiate()
		add_child(parts[part])
	add_child(quality)
	Sound.on_map = false
	for compass: Control in parts.map.find_children("*", "MapCompass", true, false):
		compass.hide()


func _exit_tree() -> void:
	Sound.on_map = true


func _process(delta: float) -> void:
	Core.advance(delta)
	if Core.ask("game").waiting:
		Core.play_months(0)
