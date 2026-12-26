class_name Core
extends RefCounted
## The rules of the game (godot/core) for everything drawn: the map, the trains and the windows ask
## them by name and act through them, and keep no rules of their own. The names are in core/API.md.
##
## A cell is a Vector2i(column, row). Places on the map are Vector2s in cell units, x east and y south;
## the world is in metres, METRES to a unit, x east and z south.

const METRES := 73.0
const TABLES := "res://data/tables"
const STARTS := "res://data/starts"
## Where the land of the world and of the start maps lies, beside the project.
const WORLD := "res://../world"
const MAPS := "res://../src/railroads/maps"
const FIRST_START := STARTS + "/poland-1868.json"

static var _rail: RefCounted
static var _land: Dictionary
static var _fine := 1


## Opens a start or a save; returns what is wrong with it, or "".
static func open(path := FIRST_START) -> String:
	var rail: RefCounted = _loaded()
	var text := FileAccess.get_file_as_string(path)
	if text.is_empty():
		return "Can't read " + path
	_land = {}
	return rail.open(text)


## Starts making a new game: {map, seed, start_year, difficulty, cash, grid}, `map` the key of a start map or "world" for the
## random place of the seed, `grid` "hex" unless it is "square". The one that is open stays until it is made.
static func begin(settings: Dictionary) -> void:
	_loaded().begin(settings)


## Goes on making the new game for about so long: {over, share, says, year, wrong}. Once it is over it is the one open.
static func grow(milliseconds: float) -> Dictionary:
	var told: Dictionary = _core().grow(milliseconds)
	if told.over:
		_land = {}
	return told


## Has everything asked go to the map of the new game while it grows, or to the game that is open again.
static func watch(growing: bool) -> void:
	_core().watch(growing)
	_land = {}


static func save(path: String) -> String:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null or not file.store_string(_core().save()):
		return "Can't write " + path
	return ""


## The answer to a question, or null where the core has none by that name yet.
static func ask(name: String, args := {}) -> Variant:
	return _core().ask(name, args)


## Does something the player asked for: {"ok": bool, "message": String, ...}.
static func act(name: String, args := {}) -> Dictionary:
	return _core().act(name, args)


## Whether the core knows a question or an action by this name.
static func has(name: String) -> bool:
	return _core().has(name)


static func names() -> Array:
	return _core().names()


## Lets real seconds pass at the game's speed; the running game calls it every frame.
static func advance(seconds: float) -> void:
	_core().advance(seconds)


## Answers what other programs ask of this one, which macOS else waits for, and the press of the mouse with it
## (core/src/others.hpp); the windows call it every frame.
static func answer_others() -> void:
	_loaded().answer_others()


static func play_months(months: int) -> void:
	_core().play_months(months)


## The land as "land" gives it, asked for once and then only for what grows elsewhere now.
static func land() -> Dictionary:
	var version: int = ask("versions").land
	if _land.is_empty() or _land.version != version:
		var changed: Variant = null if _land.is_empty() else ask("land_since", {"version": _land.version})
		if changed == null:
			_land = ask("land")
			_fine = int(_land.get("fine", 1))
		else:
			for one: Dictionary in changed:
				_land.layers.vegetation[one.cell.y * int(_land.grid.cols) + one.cell.x] = one.vegetation
		_land.version = version
	return _land


## The middle of a cell in cell units.
static func centre(cell: Vector2i) -> Vector2:
	var all := land()
	var at: int = 2 * (cell.y * int(all.grid.cols) + cell.x)
	return Vector2(all.centres[at], all.centres[at + 1])


## The middle of a cell in the world, on the plain.
static func place(cell: Vector2i) -> Vector3:
	var at := centre(cell) * METRES
	return Vector3(at.x, 0.0, at.y)


## How many cells of the railway go into the side of a cell of the map. On squares track, and the square a station's
## trains stop in, lie on small squares, seven to a cell's side: there a cell of the railway is one of those, a
## Vector2i(column, row) among them. Else it is 1, and a cell of the railway is a cell of the map.
static func fine() -> int:
	if _land.is_empty():
		land()
	return _fine


## The middle of a cell of the railway in cell units, and in the world.
static func rail_centre(cell: Vector2i) -> Vector2:
	return centre(cell) if fine() == 1 else Vector2(cell) / _fine


static func rail_place(cell: Vector2i) -> Vector3:
	var at := rail_centre(cell) * METRES
	return Vector3(at.x, 0.0, at.y)


## The cell of the railway under a place in the world, or null off the map.
static func rail_under(at: Vector3) -> Variant:
	if fine() == 1:
		return cell_under(at)
	var cell := Vector2i(floori(at.x / METRES * _fine + 0.5), floori(at.z / METRES * _fine + 0.5))
	var most := Vector2i(int(_land.grid.cols), int(_land.grid.rows)) * _fine
	return cell if cell.x >= 0 and cell.y >= 0 and cell.x < most.x and cell.y < most.y else null


## The cell of the map a cell of the railway lies in.
static func home(cell: Vector2i) -> Vector2i:
	return cell if fine() == 1 else Vector2i(floori(float(cell.x) / _fine), floori(float(cell.y) / _fine))


## The cell under a place in the world, or null off the map.
static func cell_under(at: Vector3) -> Variant:
	return ask("cell_at", {"x": at.x / METRES, "y": at.z / METRES})


## Points from "land" ("corners", "track_points", "edge_normals") as Vector2s from a cell's middle.
static func points(of: String) -> PackedVector2Array:
	var flat: PackedFloat32Array = PackedFloat32Array(land()[of])
	var found := PackedVector2Array()
	for i in range(0, flat.size(), 2):
		found.append(Vector2(flat[i], flat[i + 1]))
	return found


static func _core() -> RefCounted:
	if _rail == null:
		var wrong := open()
		assert(wrong.is_empty(), wrong)
	return _rail


static func _loaded() -> RefCounted:
	if _rail == null:
		assert(ClassDB.class_exists("RailCore"), "Build the core first: make -C godot/core -j8")
		_rail = ClassDB.instantiate("RailCore")
		for file in DirAccess.get_files_at(TABLES):
			if file.get_extension() == "json":
				_rail.add_table(file.get_basename(), FileAccess.get_file_as_string(TABLES.path_join(file)))
		_rail.find_places(ProjectSettings.globalize_path(WORLD).simplify_path(), ProjectSettings.globalize_path(MAPS).simplify_path())
	return _rail
