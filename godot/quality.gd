class_name Quality
extends Node
## How finely the picture is drawn: high, medium or low, as the player picks, or as the game finds that the graphics card keeps up with. A level
## sets only how many lines of the picture are drawn before it is enlarged to the window, and whether corners are shaded. No model, ground or
## shader knows of it, so nothing new that is drawn has to think of it. A scene has it by adding this node after its environment.
##
## Left to itself it starts high and goes by how long the graphics card works on a frame: too long, and it goes down to a level that should fit, short
## enough that the next one up would surely fit too, and it goes up. A level that the player picked stays, however slow it is.

## Another level is drawn from now on, or another one was picked.
signal changed

const AUTO := "auto"
const LEVELS: Array[String] = ["low", "medium", "high"]
## What part of the window's lines is drawn at each level.
const LINES := {"low": 0.5, "medium": 2.0 / 3.0, "high": 1.0}
## Where the dark in corners and under eaves (SSAO) is left out. It saves a seventh there and is hardly missed. Coarser shadows and a cheaper
## smoothing would save as much again, but they fray the edges.
const UNSHADED: Array[String] = ["low"]
## How much softer the enlarged picture is than FSR makes it, or it would be harsher than one drawn in full.
const SOFTER := 0.4
## What the player picked is kept here from game to game.
const FILE := "user://quality.cfg"
## How much more than its pixels the next level costs, as it shows finer things too (measured: 1.16 on the meadow up close).
const RICHER := 1.25
## How many seconds in a row have to be too slow before it goes down. Before it goes up as many as `patience` have to be quick, and those double
## each time it has gone down, up to the longest, so that it does not go to and fro.
const SLOW := 2
const PATIENCE := 5
const LONGEST := 300

## How many frames a second it keeps to when left to itself.
var aim := 60.0
## What the player picked: a level or AUTO. Whoever adds this node may set it first, and then nothing is read from the file.
var picked := ""
var level := "high"
var patience := PATIENCE
var _shaded := false
var _took: Array[float] = []
var _second := 0.0
## Seconds that don't count: the first ones, while the scene comes up, and the one after every change.
var _settling := 3
var _slow := 0
var _quick := 0


func _ready() -> void:
	var air := get_viewport().find_world_3d().environment
	_shaded = air != null and air.ssao_enabled
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	get_viewport().size_changed.connect(_start_over)
	if picked == "":
		var file := ConfigFile.new()
		file.load(FILE)
		picked = file.get_value("picture", "level", AUTO)
	_start_over()


## The player picks a level, or AUTO.
func pick(name_: String) -> void:
	picked = name_
	var file := ConfigFile.new()
	file.set_value("picture", "level", name_)
	file.save(FILE)
	_start_over()


func _start_over() -> void:
	patience = PATIENCE
	_draw_at(picked if picked in LEVELS else "high")


func _process(delta: float) -> void:
	if picked != AUTO or not DisplayServer.window_can_draw():
		return
	var took := RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	# where the card can't tell, the whole frame has to do
	_took.append(took if took > 0.0 else delta * 1000.0)
	_second += delta
	if _second < 1.0:
		return
	_took.sort()
	var usual := _took[_took.size() / 2]
	_took.clear()
	_second = 0.0
	if _settling > 0:
		_settling -= 1
	else:
		_judge(usual)


## Goes down or up if a frame has taken too long, or short enough, for some seconds.
func _judge(took: float) -> void:
	var at := LEVELS.find(level)
	var longest := 1000.0 / aim
	_slow = _slow + 1 if took > longest else 0
	_quick = _quick + 1 if at + 1 < LEVELS.size() and took * RICHER * _pixels(at + 1) < longest else 0
	if _slow >= SLOW and at > 0:
		patience = mini(2 * patience, LONGEST)
		var to := at - 1
		while to > 0 and took * _pixels(to) > longest:
			to -= 1
		_draw_at(LEVELS[to])
	elif _quick >= patience:
		_draw_at(LEVELS[at + 1])


## How many times as many pixels another level draws as this one.
func _pixels(at: int) -> float:
	return pow(LINES[LEVELS[at]] / LINES[level], 2.0)


func _draw_at(name_: String) -> void:
	level = name_
	_settling = maxi(_settling, 1)
	_slow = 0
	_quick = 0
	var view := get_viewport()
	view.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if LINES[level] < 1.0 else Viewport.SCALING_3D_MODE_BILINEAR
	view.scaling_3d_scale = LINES[level]
	view.fsr_sharpness = SOFTER
	if _shaded:
		view.find_world_3d().environment.ssao_enabled = not level in UNSHADED
	changed.emit()
