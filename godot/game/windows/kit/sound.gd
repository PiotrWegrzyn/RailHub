## The clicks and bells of the windows and the map, played by name from game/windows/sounds.
extends Node

const KEPT := "user://sound.cfg"

static var volume := 0.35
static var muted := false
static var _node: Node
static var _heard: Dictionary = {}


## Sets how loud the game is and keeps it for the games to come.
static func set_loudness(to: float, mute: bool) -> void:
	volume = to
	muted = mute
	var kept := ConfigFile.new()
	kept.set_value("sound", "volume", volume)
	kept.set_value("sound", "muted", muted)
	kept.save(KEPT)


static func play(sound: String, loudness := 1.0) -> void:
	if muted or volume <= 0.0 or DisplayServer.get_name() == "headless":
		return
	if not _heard.has(sound):
		var path := "res://game/windows/sounds/%s.wav" % sound
		_heard[sound] = load(path) if ResourceLoader.exists(path) else null
	if _heard[sound] == null or not is_instance_valid(_node):
		return
	var player := AudioStreamPlayer.new()
	player.stream = _heard[sound]
	player.volume_db = linear_to_db(volume * loudness)
	player.finished.connect(player.queue_free)
	_node.add_child(player)
	player.play()


func _enter_tree() -> void:
	_node = self
	var kept := ConfigFile.new()
	if kept.load(KEPT) == OK:
		volume = kept.get_value("sound", "volume", volume)
		muted = kept.get_value("sound", "muted", muted)
