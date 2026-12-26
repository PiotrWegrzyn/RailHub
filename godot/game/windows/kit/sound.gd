## The game's sounds, played by name from game/windows/sounds (tools/godot/window_sounds.py): the clicks of
## the windows, and what is heard on the map from where it stands on the screen.
extends Node

const KEPT := "user://sound.cfg"
## How loud each sound is, at least how many seconds apart it plays, and by how much its pitch may stray, so
## that a sound heard often is never quite the same.
const CUES := {
	"open": [0.45, 0.05, 0.03],
	"close": [0.3, 0.05, 0.03],
	"press": [0.3, 0.04, 0.05],
	"track": [0.55, 0.1, 0.04],
	"station": [0.45, 0.5, 0.0],
	"bulldoze": [0.6, 0.12, 0.06],
	"grow": [0.35, 0.6, 0.15],
	"whistle": [0.3, 1.5, 0.04],
	"clink": [0.3, 0.3, 0.05],
}
## A sound past so many playing at once is left out.
const MOST := 8
## From how many metres of map in the picture what stands on it is heard in full, and from how many at its
## quietest, which is so loud against that.
const NEAR := 170.0
const FAR := 8000.0
const QUIETEST := 0.25

static var volume := 0.35
static var muted := false
static var _node: Node
static var _heard: Dictionary = {}
static var _last: Dictionary = {}
## Silence, heard as long as the game is in front: a few seconds after the last sound the loudspeakers are let go of,
## and taking them again holds the game for up to 50 ms, at the very press that is to click.
static var _silence: AudioStreamPlayer


## Sets how loud the game is and keeps it for the games to come.
static func set_loudness(to: float, mute: bool) -> void:
	volume = to
	muted = mute
	var kept := ConfigFile.new()
	kept.set_value("sound", "volume", volume)
	kept.set_value("sound", "muted", muted)
	kept.save(KEPT)
	_keep_awake(true)


## How loud something on the map is with so many metres of it in the picture.
static func from_so_far(metres: float) -> float:
	return lerpf(1.0, QUIETEST, clampf(inverse_lerp(log(NEAR), log(FAR), log(metres)), 0.0, 1.0))


## Plays a sound of CUES. `at` is where on the screen the thing making it stands, heard from its side of it;
## with none it comes from the middle.
static func play(sound: String, loudness := 1.0, at: Variant = null) -> void:
	if muted or volume <= 0.0 or loudness <= 0.0 or DisplayServer.get_name() == "headless" or not is_instance_valid(_node):
		return
	var cue: Array = CUES[sound]
	var now := Time.get_ticks_msec() / 1000.0
	if now - _last.get(sound, -1.0) < cue[1] or _node.get_child_count() >= MOST:
		return
	var screen := _node.get_viewport().get_visible_rect()
	if at != null and not screen.has_point(at):
		return
	if not _heard.has(sound):
		_heard[sound] = load("res://game/windows/sounds/%s.wav" % sound)
	_last[sound] = now
	var player := AudioStreamPlayer2D.new()
	player.stream = _heard[sound]
	player.volume_db = linear_to_db(volume * loudness * cue[0])
	player.pitch_scale = 1.0 + cue[2] * randf_range(-1.0, 1.0)
	player.attenuation = 0.0
	player.max_distance = 1000000.0
	player.panning_strength = 0.7
	player.position = screen.get_center() if at == null else at
	player.finished.connect(player.queue_free)
	_node.add_child(player)
	player.play()


static func _keep_awake(in_front: bool) -> void:
	if not is_instance_valid(_silence) or DisplayServer.get_name() == "headless":
		return
	var wanted := in_front and not muted and volume > 0.0
	if wanted != _silence.playing:
		_silence.playing = wanted


static func _nothing() -> AudioStreamWAV:
	var nothing := AudioStreamWAV.new()
	nothing.format = AudioStreamWAV.FORMAT_16_BITS
	var samples := PackedByteArray()
	samples.resize(nothing.mix_rate * 2)
	nothing.data = samples
	nothing.loop_mode = AudioStreamWAV.LOOP_FORWARD
	nothing.loop_end = nothing.mix_rate
	return nothing


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_keep_awake(true)
	elif what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_keep_awake(false)


func _enter_tree() -> void:
	_node = self
	var kept := ConfigFile.new()
	if kept.load(KEPT) == OK:
		volume = kept.get_value("sound", "volume", volume)
		muted = kept.get_value("sound", "muted", muted)
	_silence = AudioStreamPlayer.new()
	_silence.stream = _nothing()
	add_child(_silence)
	_keep_awake(get_window().has_focus())
