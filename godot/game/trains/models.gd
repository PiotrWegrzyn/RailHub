class_name TrainModels
extends RefCounted
## The look trial's models of trains and signals, by name: the body of each, and its small parts ("fine").

static var _held := {}


static func has(name: String) -> bool:
	return ResourceLoader.exists("res://models/%s.glb" % name)


static func mesh(name: String, part := "body") -> Mesh:
	if not _held.has(name):
		var scene: Node = (load("res://models/%s.glb" % name) as PackedScene).instantiate()
		var found := {}
		for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
			found["fine" if node.name == "fine" else "body"] = node.mesh
		scene.free()
		_held[name] = found
	return _held[name].get(part)
