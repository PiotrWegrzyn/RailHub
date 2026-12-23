extends SceneTree
## Measures how far the buffers or couplings of every engine, tender and section of a unit reach ahead of its model's
## origin and behind it, in metres, into godot/data/train_ends.json: trains are as long in the game as their models.
## Run it again once such a model is new or changed, and tools/godot/tables.py after it:
##   godot --headless --path godot --script "$PWD/tools/godot/train_ends.gd"

const OUT := "res://data/train_ends.json"
## What reaches further out higher up, such as a cab's roof over its tender, takes no room of its own.
const BUFFERS := 1.3
const KINDS := ["eng_", "tnd_", "unit_", "tail_"]


func _initialize() -> void:
	var lines := PackedStringArray()
	var files := DirAccess.get_files_at("res://models")
	files.sort()
	for file in files:
		var name := file.trim_suffix(".glb")
		if name == file or not KINDS.any(func(kind: String) -> bool: return name.begins_with(kind)):
			continue
		var mesh := TrainModels.mesh(name)
		var front := -INF
		var back := INF
		for surface in mesh.get_surface_count():
			for corner: Vector3 in mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
				if corner.y < BUFFERS:
					front = maxf(front, corner.x)
					back = minf(back, corner.x)
		lines.append('"%s":[%.3f,%.3f]' % [name, front, back])
	FileAccess.open(OUT, FileAccess.WRITE).store_string("{\n%s\n}\n" % ",\n".join(lines))
	print("%d models measured" % lines.size())
	quit()
