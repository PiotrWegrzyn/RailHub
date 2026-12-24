class_name GameView
extends Camera3D
## The camera over the map: parallel, turned 45 degrees and tilted to the isometric angle, as chosen in
## the look trial. Dragging pans, the wheel and a pinch zoom towards the pointer.

const YAW := PI / 4
const PITCH := deg_to_rad(35.264)
## How much deeper than the plain itself the picture reaches: up to the highest top, and a little below.
const HIGHEST := 150.0
const NEAREST := 20.0
## From how far the player may look at a map that is no bigger than that shows.
const FURTHEST := 9000.0
## How many pixels a second the arrow keys move the map.
const PACE := 900.0
const ARROWS := {KEY_LEFT: Vector2.LEFT, KEY_RIGHT: Vector2.RIGHT, KEY_UP: Vector2.UP, KEY_DOWN: Vector2.DOWN}

signal moved
## A button went down and up again in one place, without dragging the map.
signal clicked(at: Vector2, button: MouseButton)
## The wheel turned by whole notches while something else than the zoom listens to it (`wheel_held`).
signal wheeled(notches: int)

## How many pixels off its place the map comes to rest there.
const NEAR_ENOUGH := 0.2
## How many pixels the pointer may stray while a button is down for it to be a click.
const SLOP := 4.0

## Metres of the picture from its bottom to its top.
var span := 900.0
## The place on the plain in the middle of the picture.
var target := Vector3.ZERO
## Whether the wheel turns what the player holds rather than zooms.
var wheel_held := false
## Whether the arrow keys lead from one place found to the next rather than move the map.
var arrows_held := false
## The part of the plain the middle of the picture keeps within.
var bounds := Rect2()
## Where the pointer is in the window, or INF while it is elsewhere.
var pointer := Vector2.INF
var _wheel := 0.0
var _span_now := span
var _target_now := target
var _dragging := false
var _dragged_with := MOUSE_BUTTON_NONE
var _down := Vector2.INF
## How far from there the pointer has strayed since, at most.
var _strayed := 0.0


func _ready() -> void:
	projection = PROJECTION_ORTHOGONAL
	rotation = Vector3(-PITCH, YAW, 0.0)
	current = true
	jump(target, span)


## Goes to a place at once.
func jump(to: Vector3, metres: float) -> void:
	target = to
	span = metres
	_target_now = to
	_span_now = metres
	_stand()


## The place on the plain under a point of the window.
func under(pixel: Vector2) -> Vector3:
	var from := project_ray_origin(pixel)
	var way := project_ray_normal(pixel)
	return from - way * (from.y / way.y)


## From metres on the plain, x east and y south, to points of the window.
func onto_window() -> Transform2D:
	const FAR := 1000.0
	var here := unproject_position(_target_now)
	var x := (unproject_position(_target_now + Vector3(FAR, 0, 0)) - here) / FAR
	var y := (unproject_position(_target_now + Vector3(0, 0, FAR)) - here) / FAR
	return Transform2D(x, y, here - x * _target_now.x - y * _target_now.z)


## How many points of the window up a metre of height shows.
func rise() -> float:
	return dots() / density() * cos(PITCH)


## From how far the player may look: all of the map shows from there, and a little round it.
func furthest() -> float:
	var frame := get_viewport().get_visible_rect().size
	var across := bounds.size.x * cos(YAW) + bounds.size.y * sin(YAW)
	return maxf(FURTHEST, 1.1 * across * maxf(sin(PITCH), frame.y / frame.x))


func _stand() -> void:
	size = _span_now
	# as shallow as what is seen lets it be: the shadows are as fine as the picture is shallow
	var reach := _span_now / 2.0 / tan(PITCH)
	near = 1.0
	far = near + HIGHEST / sin(PITCH) + 2.0 * reach + 10.0
	position = _target_now + basis.z * (near + HIGHEST / sin(PITCH) + reach)
	moved.emit()


## The part of the plain in the picture, as the square round it.
func seen() -> Rect2:
	var frame := get_viewport().get_visible_rect().size
	var found := Rect2()
	for k in 4:
		var at := under(Vector2(frame.x * (k & 1), frame.y * (k >> 1)))
		found = Rect2(at.x, at.z, 0, 0) if k == 0 else found.expand(Vector2(at.x, at.z))
	return found


## How many pixels there are to each point of the screen, by which the windows and the pointer go.
func density() -> float:
	return get_window().content_scale_factor


## How many pixels a metre is.
func dots() -> float:
	return get_viewport().get_visible_rect().size.y * density() / size


## How many of them are drawn, fewer where the picture is enlarged to the window (quality.gd): by this goes what of the
## map shows.
func drawn_dots() -> float:
	return dots() * get_viewport().scaling_3d_scale


func _process(delta: float) -> void:
	if not arrows_held and get_viewport().gui_get_focus_owner() == null and get_window().has_focus():
		var pushed := Vector2.ZERO
		for key: Key in ARROWS:
			if Input.is_key_pressed(key):
				pushed += ARROWS[key]
		if pushed != Vector2.ZERO:
			target += under(pushed * PACE * delta) - under(Vector2.ZERO)
	if bounds.has_area():
		target.x = clampf(target.x, bounds.position.x, bounds.end.x)
		target.z = clampf(target.z, bounds.position.y, bounds.end.y)
	var k := 1.0 - exp(-delta * 14.0)
	if _span_now == span and _target_now == target:
		return
	_span_now = lerpf(_span_now, span, k)
	_target_now = _target_now.lerp(target, k)
	if absf(_span_now - span) < 1e-4 * span and _target_now.distance_to(target) * dots() < NEAR_ENOUGH:
		_span_now = span
		_target_now = target
	_stand()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_MOUSE_EXIT:
		pointer = Vector2.INF


## A drag goes on wherever the pointer goes until the button is let go, over the windows too.
func _input(event: InputEvent) -> void:
	if event is InputEventMouse:
		pointer = event.position
		_strayed = maxf(_strayed, _down.distance_to(event.position))
	if not _dragging:
		return
	if event is InputEventMouseMotion and _strayed > SLOP:
		target += under(event.position - event.relative) - under(event.position)
		get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton and not event.pressed and event.button_index == _dragged_with:
		_dragging = false


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var notch := maxf(event.factor, 0.05) if event.factor > 0.0 else 1.0
		if wheel_held and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			_turn(notch if event.button_index == MOUSE_BUTTON_WHEEL_UP else -notch)
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			_zoom(pow(0.94, notch), event.position)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			_zoom(pow(1.0 / 0.94, notch), event.position)
		elif event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_MIDDLE, MOUSE_BUTTON_RIGHT]:
			if event.pressed:
				_down = event.position
				_strayed = 0.0
				if event.button_index != MOUSE_BUTTON_RIGHT:
					_dragging = true
					_dragged_with = event.button_index
			elif _strayed <= SLOP:
				clicked.emit(event.position, event.button_index)
	elif event is InputEventMagnifyGesture:
		_zoom(1.0 / event.factor, event.position)
	elif event is InputEventPanGesture and wheel_held:
		_turn(-event.delta.y)
	elif event is InputEventPanGesture:
		target += under(event.position + event.delta * 3.0) - under(event.position)


## Adds up what the wheel, or fingers on a trackpad, have turned, and tells of every whole notch.
func _turn(by: float) -> void:
	_wheel += by
	var whole := int(_wheel)
	_wheel -= whole
	if whole != 0:
		wheeled.emit(whole)


func _zoom(by: float, at: Vector2) -> void:
	var wanted := clampf(span * by, NEAREST, furthest())
	var held := under(at) - _target_now
	target += held * (1.0 - wanted / span) * (span / _span_now)
	span = wanted
