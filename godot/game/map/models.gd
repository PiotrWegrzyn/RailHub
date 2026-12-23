class_name Models
extends RefCounted
## The look trial's models by name, each as one mesh standing on its own origin.

static var _held := {}
static var _there := {}


static func has(name: String) -> bool:
	if not _there.has(name):
		_there[name] = ResourceLoader.exists("res://models/%s.glb" % name)
	return _there[name]


## The mesh of a model, or that of one of its parts, such as the small things only seen from close by
## ("fine"); null where there is none.
static func mesh(name: String, part := "") -> Mesh:
	if not _held.has(name):
		_held[name] = _read(name)
	return _held[name].get(part)


static func _read(name: String) -> Dictionary:
	if not has(name):
		return {}
	var scene: Node = (load("res://models/%s.glb" % name) as PackedScene).instantiate()
	var found := {}
	_gather(scene, Transform3D.IDENTITY, found)
	scene.free()
	return found


static func _gather(node: Node, parent: Transform3D, found: Dictionary) -> void:
	var here := parent
	if node is Node3D:
		here = parent * (node as Node3D).transform
	if node is MeshInstance3D and node.mesh != null:
		var part := "" if not found.has("") and node.name != "fine" else String(node.name)
		found[part] = _baked(node.mesh, here)
	for child in node.get_children():
		_gather(child, here, found)


static func _baked(mesh: Mesh, where: Transform3D) -> Mesh:
	if where.is_equal_approx(Transform3D.IDENTITY):
		return mesh
	var baked := ArrayMesh.new()
	for i in mesh.get_surface_count():
		var st := SurfaceTool.new()
		st.append_from(mesh, i, where)
		st.set_material(mesh.surface_get_material(i))
		st.commit(baked)
	return baked
