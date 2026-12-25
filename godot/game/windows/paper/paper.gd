## A part of the map printed on paper (paper.gdshader) with the railway's lines (ways.gd) on it. It is
## printed once and shown until the view, the land or the railway changes.
extends Control

const Frame := preload("frame.gd")
const Ways := preload("ways.gd")
const Told := preload("../data/told.gd")

const TRACK := Color8(92, 72, 56)
const SINGLE_WIDE := 1.7
const DOUBLE_WIDE := 2.6
const PLAIN_WIDE := 1.5
const TICKS_APART := 7.0
const TICK_REACH := 3.2
const TICK_WIDE := 1.3
## Where a schedule runs, from the bottom up: a light edge, the line and its bright middle.
const RUN := [[Color8(250, 244, 232, 224), 9.5], [Color("4E3324"), 6.2], [Color("D6B083"), 3.0]]
const LOCKED := 0x40
const LINKS := 0x3F

## How big the trees and all else on the land are.
var fine := 1.0
var rounding := 8.0

## What every cell holds, as the shader reads it: the biome, the relief, the links of its minor river with LOCKED
## while it is not bought, and how many people live there; of which land that is, and which versions of what grows on it
## and of what is built.
static var _cells: ImageTexture
static var _bytes: PackedByteArray = []
static var _of: Array = []
static var _grown := -1
static var _built := -1
var _press: SubViewport
var _sheet: ColorRect
var _ink: Lines
var _printed: Array = []


## Another game is on: its map may count as many changes as the one before had.
static func begin() -> void:
	_of = []
	Ways.begin()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	material = ShaderMaterial.new()
	material.shader = preload("rounded.gdshader")


func _ready() -> void:
	_press = SubViewport.new()
	_press.disable_3d = true
	_press.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_press)
	_sheet = ColorRect.new()
	_sheet.material = ShaderMaterial.new()
	_sheet.material.shader = preload("paper.gdshader")
	_press.add_child(_sheet)
	_ink = Lines.new()
	_press.add_child(_ink)


## Shows what the frame holds of the map, with these lines on it.
func show_view(frame: Frame, ways: Array) -> void:
	if not is_node_ready():
		return
	var density := get_viewport().get_final_transform().get_scale().x
	var pixels := Vector2i((frame.panel * density).round()).max(Vector2i.ONE)
	var land := _land()
	var ppc := frame.scale * density
	var origin := (frame.origin * ppc).round() / ppc
	var wanted := [pixels, origin, ppc, density, fine, land, ways.hash() if ways.size() < 2 else hash([ways.size(), ways[0], ways[-1], Ways.version()])]
	if wanted == _printed:
		return
	_printed = wanted
	_press.size = pixels
	_sheet.size = pixels
	var ink: ShaderMaterial = _sheet.material
	ink.set_shader_parameter("cells", land)
	ink.set_shader_parameter("cells_size", Vector2i(land.get_size()))
	ink.set_shader_parameter("origin", origin)
	ink.set_shader_parameter("ppc", ppc)
	ink.set_shader_parameter("density", density * fine)
	ink.set_shader_parameter("panel", Vector2(pixels))
	ink.set_shader_parameter("squares", Core.land().grid.kind == "square")
	_ink.ways = ways
	_ink.origin = origin
	_ink.ppc = ppc
	_ink.density = density
	_ink.size = pixels
	_ink.queue_redraw()
	_press.render_target_update_mode = SubViewport.UPDATE_ONCE
	material.set_shader_parameter("box", frame.panel)
	material.set_shader_parameter("radius", rounding)
	queue_redraw()


func _draw() -> void:
	if _press != null:
		draw_texture_rect(_press.get_texture(), Rect2(Vector2.ZERO, size), false)


## The cells as a picture: painted whole for another land, and else only where forests came or went and something was
## built since.
static func _land() -> ImageTexture:
	var versions: Dictionary = Core.ask("versions")
	var land := Core.land()
	var of := [land.name, land.size]
	if _of == of and _grown == versions.land and _built == versions.built:
		return _cells
	var grown: Variant = Core.ask("land_since", {"version": _grown}) if _of == of else null
	var cells: Variant = Core.ask("built_since", {"version": _built}) if grown != null else null
	_of = of
	_grown = versions.land
	_built = versions.built
	var cols := int(land.grid.cols)
	if cells == null:
		_lay_out(land)
	else:
		for one: Dictionary in grown:
			_lay_cell(land, one.cell.y * cols + one.cell.x)
	if _settle(cells, cols) or cells == null or not grown.is_empty():
		@warning_ignore("integer_division")
		_cells = ImageTexture.create_from_image(Image.create_from_data(cols, _bytes.size() / 4 / cols, false, Image.FORMAT_RGBA8, _bytes))
	return _cells


static func _lay_out(land: Dictionary) -> void:
	var layers: Dictionary = land.layers
	var count: int = layers.terrain.size()
	_bytes = PackedByteArray()
	_bytes.resize(count * 4)
	for i in count:
		_lay_cell(land, i)
		_bytes[4 * i + 1] = layers.relief[i]
		_bytes[4 * i + 2] = (int(layers.stream[i]) & LINKS) | (LOCKED if land.locked != null and land.locked[i] else 0)


## What a cell's biome is on paper, by what grows there.
static func _lay_cell(land: Dictionary, i: int) -> void:
	var layers: Dictionary = land.layers
	var biomes: Array = Told.words().paper.biomes
	_bytes[4 * i] = int(biomes[layers.vegetation[i] + 3 * (layers.temperature[i] + 3 * (layers.relief[i] + 3 * layers.terrain[i]))])


## Counts who lives in the cells given, or everywhere for null; whether that changed anywhere.
static func _settle(cells: Variant, cols: int) -> bool:
	var people: Dictionary = Told.words().paper.people
	var living := {}
	if cells != null:
		for cell: Vector2i in cells:
			living[4 * (cell.y * cols + cell.x) + 3] = 0
	for built: Dictionary in Core.ask("built", {} if cells == null else {"cells": cells}):
		if built.what == "building" and people.has(built.kind):
			var at: int = 4 * (built.cell.y * cols + built.cell.x) + 3
			living[at] = mini(255, living.get(at, 0) + int(people[built.kind]))
	var changed := false
	for at: int in living:
		if _bytes[at] != living[at]:
			_bytes[at] = living[at]
			changed = true
	return changed


class Lines extends Control:
	var ways: Array = []
	var origin: Vector2
	var ppc := 1.0
	var density := 1.0

	func _draw() -> void:
		var ticks := PackedVector2Array()
		var runs: Array = []
		var room := Rect2(Vector2.ZERO, size).grow(12.0 * density)
		for way in ways:
			var line := PackedVector2Array()
			var bounds := Rect2((way.points[0] - origin) * ppc, Vector2.ZERO)
			for point in way.points:
				line.append((point - origin) * ppc)
				bounds = bounds.expand(line[-1])
			if line.size() < 2 or not bounds.grow(1.0).intersects(room):
				continue
			if way.kind == Ways.RUN:
				runs.append(line)
				continue
			var wide := PLAIN_WIDE if way.kind == Ways.PLAIN else DOUBLE_WIDE if way.kind == Ways.DOUBLE else SINGLE_WIDE
			draw_polyline(line, TRACK, wide * density, true)
			if way.kind != Ways.PLAIN:
				_tick(line, room, ticks)
		if not ticks.is_empty():
			draw_multiline(ticks, TRACK, TICK_WIDE * density, true)
		for layer in RUN:
			for line in runs:
				draw_polyline(line, layer[0], layer[1] * density, true)

	func _tick(line: PackedVector2Array, room: Rect2, ticks: PackedVector2Array) -> void:
		var apart := TICKS_APART * density
		var next := apart / 2.0
		for i in line.size() - 1:
			var step := line[i + 1] - line[i]
			var long := step.length()
			var way := step / maxf(long, 1e-6)
			var side := way.orthogonal() * TICK_REACH * density
			while next < long:
				var at := line[i] + way * next
				if room.has_point(at):
					ticks.append(at - side)
					ticks.append(at + side)
				next += apart
			next -= long
