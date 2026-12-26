class_name MapThings
extends Node3D
## What stands in each cell, put straight to the renderer: thousands of things without a node each.
## Everything of a cell goes at once when it is cleared.

const MapGrey := preload("res://game/map/grey.gd")
## How long models keep their full shape as they grow small: what the importer makes of them loses its edges soon.
const WHOLE := 12.0
## How the grass of the meadow keeps off something: off all of it, only where it is trodden bare, or off what stands up and a
## little before and behind that.
enum { LIES, TRODDEN, STANDS }

## How far it all shows through, for what is only planned: 0 for what stands.
var see_through := 0.0
## Whether it all shows in shades of grey.
var grey := false
## What shows of the models here from afar; without it they stand themselves at any zoom.
var pictures: MapPictures
## What the grass of the meadow keeps off in each cell, where that is and how: {cell: [[mesh, where, one of those]]}.
var grassless := {}
var _by_cell := {}
var _world: RID


func _enter_tree() -> void:
	_world = get_world_3d().scenario


func _exit_tree() -> void:
	for cell: Variant in _by_cell:
		_free(_by_cell[cell])
	_by_cell.clear()


func clear(cell: Variant) -> void:
	grassless.erase(cell)
	if pictures != null:
		pictures.clear(cell)
	if _by_cell.has(cell):
		_free(_by_cell[cell])
		_by_cell.erase(cell)


func clear_all() -> void:
	for cell: Variant in _by_cell.keys():
		clear(cell)


## Whether all that belongs in a part of the map, in metres, stands there.
func done(_part: Rect2) -> bool:
	return true


func cells() -> Array:
	return _by_cell.keys()


## Stands a mesh or a multimesh in a cell.
func put(cell: Variant, base: Resource, where: Transform3D, layer: int, shade := true, material: Material = null) -> RID:
	var one := RenderingServer.instance_create2(base.get_rid(), _world)
	RenderingServer.instance_set_transform(one, where)
	RenderingServer.instance_set_layer_mask(one, layer)
	RenderingServer.instance_geometry_set_lod_bias(one, WHOLE)
	if see_through > 0.0:
		RenderingServer.instance_geometry_set_transparency(one, see_through)
	if not shade or see_through > 0.0:
		RenderingServer.instance_geometry_set_cast_shadows_setting(one, RenderingServer.SHADOW_CASTING_SETTING_OFF)
	var worn := []
	if grey and material == null and base is Mesh:
		for k in base.get_surface_count():
			worn.append(MapGrey.of(base.surface_get_material(k), _over(null)))
			if worn[k] != null:
				RenderingServer.instance_set_surface_override_material(one, k, worn[k].get_rid())
	elif grey:
		material = MapGrey.of(material, _over(material))
	if material != null:
		RenderingServer.instance_geometry_set_material_override(one, material.get_rid())
	# the renderer keeps no hold of what it is given, so it is kept here as long as it stands
	_by_cell.get_or_add(cell, []).append([one, base, material, worn])
	return one


## Which of what is grey lies over which, where it is seen through all else.
func _over(_material: Material) -> int:
	return MapGrey.DEPTH


## Stands a model, and what shows of it only from close by.
func put_model(cell: Variant, body: Mesh, where: Transform3D, fine: Mesh = null) -> void:
	put(cell, body, where, MapLayers.MODELS if pictures != null else MapLayers.BODIES)
	if fine != null:
		put(cell, fine, where, MapLayers.FINE, false)
		keep_off(cell, fine, where, STANDS)
	if pictures != null:
		pictures.add(cell, body, where)
	keep_off(cell, body, where, STANDS)


func keep_off(cell: Variant, what: Mesh, where: Transform3D, how := LIES) -> void:
	grassless.get_or_add(cell, []).append([what, where, how])


## What the grass keeps off in a cell of the map.
func grassless_in(cell: Vector2i) -> Array:
	return grassless.get(cell, [])


## Has pictures of its models taken for when they are small.
func take_pictures() -> void:
	pictures = MapPictures.new()
	add_child(pictures)


func _free(all: Array) -> void:
	for one: Array in all:
		RenderingServer.free_rid(one[0])
