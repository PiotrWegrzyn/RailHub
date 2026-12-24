class_name MapOwned
extends Node2D
## A gold dollar hanging over every building the player controls.

## From how many points across a cell dollars show, and how high they are and how far over a roof they hang, as a
## share of a cell.
const FROM := 24.0
const HIGH := 0.12
const GAP := 0.02
const ASKED_EVERY := 0.5

static var _dollar: Texture2D = _shrinkable(load("res://game/map/dollar.png"))
var view: GameView
var buildings: MapBuildings
## Over what each hangs, and whether its name stands there too.
var _hung: Array[Array] = []
var _since := ASKED_EVERY
var _built := -1


func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## With smaller ones of itself to be drawn small by: how the project imports pictures has none.
static func _shrinkable(picture: Texture2D) -> Texture2D:
	var image := picture.get_image()
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func _process(delta: float) -> void:
	_since += delta
	var built: int = Core.ask("versions").built
	if _since < ASKED_EVERY and built == _built:
		return
	_since = 0.0
	_built = built
	var hung: Array[Array] = []
	for one: Dictionary in Core.ask("shares").owned:
		if not one.controls:
			continue
		var tagged: bool = buildings.named.get(one.cell, []).any(func(tag: Array) -> bool: return tag[0] == one.kind)
		for roof: Array in buildings.roofs.get(one.cell, []):
			if roof[0] == one.kind:
				hung.append([roof[1] + Vector3.UP * roof[2], tagged])
	if hung != _hung:
		_hung = hung
		queue_redraw()


func _draw() -> void:
	var across := view.dots() / view.density() * Core.METRES
	if across < FROM:
		return
	var size := Vector2(_dollar.get_width() / float(_dollar.get_height()), 1.0) * across * HIGH
	var frame := get_viewport_rect().grow(size.y)
	var over_names := MapNames.KIND_TALL if across > MapNames.KINDS_FROM * Core.METRES else 0.0
	for one in _hung:
		var up := size.y + across * GAP + (over_names if one[1] else 0.0)
		var foot := view.unproject_position(one[0]) - Vector2(size.x / 2.0, up)
		if frame.has_point(foot):
			draw_texture_rect(_dollar, Rect2(foot, size), false)
