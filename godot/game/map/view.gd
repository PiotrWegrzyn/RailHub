class_name GameView
extends Camera3D
## The camera over the map: parallel, turned 45 degrees and tilted to the isometric angle, as chosen in
## the look trial. Dragging pans, the wheel and a pinch zoom towards the pointer.

const YAW := PI / 4
const PITCH := deg_to_rad(35.264)
const BACK := 12000.0
const NEAREST := 20.0
const FURTHEST := 9000.0

## Metres of the picture from its bottom to its top.
var span := 900.0
## The place on the plain in the middle of the picture.
var target := Vector3.ZERO
var _span_now := span
var _target_now := target
var _dragging := false


func _ready() -> void:
	projection = PROJECTION_ORTHOGONAL
	near = 10.0
	far = 2.0 * BACK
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


func _stand() -> void:
	size = _span_now
	position = _target_now + basis.z * BACK
	var reach := _span_now / 2.0 / tan(PITCH) + 400.0
	near = maxf(1.0, BACK - reach)
	far = BACK + reach


func _process(delta: float) -> void:
	var k := 1.0 - exp(-delta * 14.0)
	if is_equal_approx(_span_now, span) and _target_now.is_equal_approx(target):
		return
	_span_now = lerpf(_span_now, span, k)
	_target_now = _target_now.lerp(target, k)
	_stand()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var notch := maxf(event.factor, 0.05) if event.factor > 0.0 else 1.0
		if event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			_zoom(pow(0.94, notch), event.position)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			_zoom(pow(1.0 / 0.94, notch), event.position)
		elif event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_MIDDLE]:
			_dragging = event.pressed
	elif event is InputEventMouseMotion and _dragging:
		target += under(event.position - event.relative) - under(event.position)
	elif event is InputEventMagnifyGesture:
		_zoom(1.0 / event.factor, event.position)
	elif event is InputEventPanGesture:
		target += under(event.position + event.delta * 3.0) - under(event.position)


func _zoom(by: float, at: Vector2) -> void:
	var wanted := clampf(span * by, NEAREST, FURTHEST)
	var held := under(at) - _target_now
	target += held * (1.0 - wanted / span) * (span / _span_now)
	span = wanted
