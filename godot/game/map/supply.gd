class_name MapSupply
extends Node2D
## The lines between the building the player looks at and the places it traded with last month: red from
## where its goods came, green to where they went, with what went along each lying on it.

const LINE: Shader = preload("res://game/map/supply_line.gdshader")
const Goods := preload("res://game/windows/kit/goods.gd")

const BRINGS := Color8(232, 74, 58)
const TAKES := Color8(16, 186, 116)
## How dense all the lines together are: where two cross they are no denser.
const DENSE := 0.7
## How far up a building its lines end, and how high over its ends the middle of a line rises: so much, and so
## much more for each cell it goes, in cells.
const ROOF := 0.7
const RISE_FROM := 0.05
const RISE_PER_CELL := 0.03
const PIECES := 24
## How many points wide a line is at most, and from afar: so much, and more for every point a cell is across.
const WIDEST := 3.0
const THINNEST := 1.0
const WIDER := 0.045
## From how many points across a cell the goods show, how big they are as a share of it, and in points at least
## and at most.
const GOODS_FROM := 64.0
const GOOD_SIZE := 0.19
const GOOD_LEAST := 15.0
const GOOD_MOST := 26.0

var view: GameView
var buildings: MapBuildings
## The cell whose lines show, or null.
var cell: Variant = null:
	set(to):
		cell = to
		_seen = {}
## The kind of building there whose lines alone show, or "" for those of all that stands there.
var kind := "":
	set(to):
		kind = to
		_seen = {}
var _seen := {}
var _all := CanvasGroup.new()
var _lines := MeshInstance2D.new()
var _glints := MeshInstance2D.new()
var _goods := Node2D.new()
var _lying: Array[Array] = []
var _paint := ShaderMaterial.new()
var _glint := ShaderMaterial.new()
var _seconds := 0.0


func _init() -> void:
	_paint.shader = LINE
	_glint.shader = LINE
	_lines.material = _paint
	_glints.material = _glint
	_all.self_modulate.a = DENSE
	_all.add_child(_lines)
	for one: Node2D in [_all, _glints, _goods]:
		add_child(one)
	_goods.draw.connect(_draw_goods)
	visible = false


func _process(delta: float) -> void:
	if cell == null:
		visible = false
		return
	var now: Dictionary = Core.ask("versions")
	var seen := {"built": now.built, "months": now.months}
	if seen != _seen:
		_seen = seen
		var told: Variant = Core.ask("supply_lines", {"cell": cell})
		show_lines([] if told == null else told.filter(func(one: Dictionary) -> bool: return kind == "" or (one.to if one.brings else one.from).kind == kind))
	if visible:
		var game: Dictionary = Core.ask("game")
		if not game.paused and not game.waiting:
			_seconds += delta
			_glint.set_shader_parameter("seconds", _seconds)


## Lays the lines "supply_lines" tells of.
func show_lines(told: Array) -> void:
	visible = not told.is_empty()
	_lying.clear()
	if not visible:
		return
	var drawn := Band.new()
	for one: Dictionary in told:
		var from := _end(one.from)
		var way := _end(one.to) - from
		var arch := (RISE_FROM + RISE_PER_CELL * Vector2(way.x, way.z).length() / Core.METRES) * Core.METRES
		drawn.lay(from, way, arch, BRINGS if one.brings else TAKES)
		var at: float = one.goods_at
		_lying.append([from + way * at + Vector3.UP * arch * 4.0 * at * (1.0 - at), one.goods])
	_lines.mesh = drawn.mesh()
	_glints.mesh = _lines.mesh
	_glint.set_shader_parameter("seconds", _seconds)
	look()


func _end(told: Dictionary) -> Vector3:
	return buildings.roof(told.cell, told.kind, Vector3(told.x, 0.0, told.y) * Core.METRES, ROOF)


## Follows the camera.
func look() -> void:
	if not visible:
		return
	var metre := view.dots() / view.density()
	var onto := view.onto_window()
	_lines.transform = onto
	_glints.transform = onto
	for paint: ShaderMaterial in [_paint, _glint]:
		paint.set_shader_parameter("density", view.density())
		paint.set_shader_parameter("metre", metre)
		paint.set_shader_parameter("rise", view.rise())
		paint.set_shader_parameter("wide", minf(WIDEST, THINNEST + WIDER * metre * Core.METRES))
	_goods.queue_redraw()


func _draw_goods() -> void:
	var across := view.dots() / view.density() * Core.METRES
	if across < GOODS_FROM:
		return
	var size := clampf(across * GOOD_SIZE, GOOD_LEAST, GOOD_MOST)
	for one: Array in _lying:
		var goods: Array = one[1]
		var at := view.unproject_position(one[0]) - Vector2(goods.size(), 1.0) * size / 2.0
		for k in goods.size():
			Goods.draw(_goods, goods[k], at + Vector2(k * size, 0.0), size)


class Band:
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var ways := PackedFloat32Array()
	var runs := PackedFloat32Array()
	var colours := PackedColorArray()
	var index := PackedInt32Array()

	func lay(from: Vector3, way: Vector3, arch: float, colour: Color) -> void:
		var spots := PackedVector3Array()
		var come := PackedFloat32Array([0.0])
		for k in PIECES + 1:
			var at := float(k) / PIECES
			spots.append(from + way * at + Vector3.UP * arch * 4.0 * at * (1.0 - at))
			if k > 0:
				come.append(come[k - 1] + spots[k].distance_to(spots[k - 1]))
		var ahead := float(hash([from, way]) % 1000) / 1000.0
		var first := verts.size()
		for k in PIECES + 1:
			var up := way.y + arch * 4.0 * (1.0 - 2.0 * k / PIECES)
			for side: float in [-1.0, 1.0]:
				verts.append(Vector3(spots[k].x, spots[k].z, 0.0))
				uvs.append(Vector2(spots[k].y, side))
				ways.append_array([way.x, way.z, up])
				runs.append_array([come[k], come[PIECES] - come[k], ahead])
				colours.append(colour)
			if k > 0:
				var at := first + 2 * k
				index.append_array([at - 2, at - 1, at, at - 1, at + 1, at])

	func mesh() -> ArrayMesh:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = verts
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_CUSTOM0] = ways
		arrays[Mesh.ARRAY_CUSTOM1] = runs
		arrays[Mesh.ARRAY_COLOR] = colours
		arrays[Mesh.ARRAY_INDEX] = index
		var made := ArrayMesh.new()
		var forms := Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT
		made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, forms)
		return made
