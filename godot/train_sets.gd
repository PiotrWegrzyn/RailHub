extends "res://quality_panel.gd"
## Which trains run on the trial's line. The game has more engines than the line has room for, so they run in sets, by the
## years they were built in. The upper row of buttons picks a set and the lower ones a train of it, for the camera to go along
## with until the map is dragged. `--trains=N` starts with set N.

## The set the trial opens with, laid out in main.gd with all its cars.
const TODAY := 1
const RIDERS := "car_passengers_2"
const COAL := "car_coal_2"
const GOODS := "car_goods_2"
const NEAR := 0
const FAR := 1
const BRANCH := 2
## The years of each set and its trains: which line each runs on, its engine and what runs behind that. Cars there are only of
## the 1850s to the 1870s, so later engines run alone. An engine of several sections has them behind it by itself; the row of
## a unit names its cars, about as many as a platform holds, and `tail_` is its other cab, turned round already. `-` turns any
## other model round.
const SETS := [
	["1804–1838", [
		[NEAR, "rocket", "Rocket", RIDERS, RIDERS], [NEAR, "novelty", "Novelty", RIDERS],
		[NEAR, "catch_me", "Catch Me Who Can", RIDERS], [FAR, "locomotion", "Locomotion", COAL, COAL, COAL],
		[FAR, "puffing_billy", "Puffing Billy", COAL, COAL], [FAR, "salamanca", "Salamanca", COAL, COAL],
		[FAR, "penydarren", "Penydarren", COAL], [BRANCH, "lion", "Lion", GOODS, GOODS],
	]],
	["1830–1873", [
		[NEAR, "planet", "Planet"], [NEAR, "adler", "Adler"], [FAR, "coppernob", "Coppernob"], [BRANCH, "general", "The General"],
		[BRANCH, "general_jupiter", "Jupiter"], [FAR, "dx_goods", "DX Goods"], [NEAR, "met_a", "Metropolitan A"],
		[NEAR, "midland_158a", "Midland 158A"], [FAR, "consolidation", "Consolidation"], [NEAR, "stirling", "Stirling Single"],
		[FAR, "empire", "Empire"],
	]],
	["1882–1913", [
		[NEAR, "gcr_8b", "GCR 8B", "car_passengers_4", "car_dining_4", "car_passengers_4"], [NEAR, "gladstone", "Gladstone", "car_passengers_3", "car_passengers_3", "car_passengers_3", "car_mail_3"], [NEAR, "red_car", "Red Car"], [NEAR, "prussian_t3", "T 3", "car_milk_3", "car_clothes_3", "car_beer_3"],
		[FAR, "gwr_4300", "GWR 4300", "car_fish_4", "car_bananas_4", "car_bread_4", "car_cotton_4", "car_oil_4"], [FAR, "sierra3", "Sierra No. 3", "car_logs_3", "car_logs_3", "car_cattle_3", "car_barrels_3"], [FAR, "old_maud", "Old Maud", "car_coal_4", "car_coal_4", "car_coal_4", "car_iron_4", "car_iron_4"], [FAR, "lbscr_e2", "LB&SCR E2", "car_bricks_4", "car_gas_4", "car_salt_4"],
		[BRANCH, "railmotor", "Railmotor"],
	]],
	["1921–1945", [
		[NEAR, "a4", "Mallard", "car_passengers_4", "car_dining_4", "car_passengers_4"], [NEAR, "flying_scotsman", "Flying Scotsman", "car_mail_4", "car_passengers_4", "car_passengers_4"], [NEAR, "gg1", "GG1", "car_passengers_5", "car_dining_5", "car_passengers_5"], [NEAR, "ae36", "Ae 3/6", "car_mail_5", "car_passengers_5", "car_passengers_5"],
		[NEAR, "et167", "ET 167", "unit_et167_0", "unit_et167_0", "tail_et167"], [FAR, "big_boy", "Big Boy", "car_oranges_5", "car_grapes_5", "car_meat_5", "car_coal_5"],
		[FAR, "sncf_141r", "141 R", "car_wine_5", "car_wheat_5", "car_clothes_5"], [FAR, "ty2", "Ty2", "car_tanks_5", "car_coal_5", "car_machinery_5"], [FAR, "p5a", "P5a", "car_cars_5", "car_milk_5", "car_steel_5"], [FAR, "ge44", "GE 44-tonner", "car_chemicals_5", "car_cement_5"],
		[BRANCH, "pannier", "Pannier", "car_gold_4", "car_beer_4", "car_coal_4"], [BRANCH, "aec_railcar", "AEC railcar"],
	]],
	["1949–1964", [
		[NEAR, "shinkansen", "Shinkansen 0", "unit_shinkansen_0", "tail_shinkansen"], [NEAR, "e8", "E8", "car_mail_6", "car_passengers_6", "car_dining_6"],
		[NEAR, "budd_rdc", "Budd RDC"], [NEAR, "en57", "EN57", "unit_en57_0", "tail_en57"],
		[FAR, "gtel", "GTEL", "car_clothes_6", "car_tea_6", "car_cola_6", "car_electronics_6"], [FAR, "f7", "F7", "car_cattle_6", "car_apples_6", "car_planks_6", "car_fuel_6"], [FAR, "sd24", "SD24", "car_iron_6", "car_iron_6", "car_coal_6", "car_coal_6"],
		[FAR, "class08", "Class 08", "car_goods_5", "car_sand_5"], [BRANCH, "vt98", "VT 98"], [BRANCH, "sm42", "SM42", "car_bricks_6", "car_cement_6"],
	]],
	["1965–1982", [
		[NEAR, "tgv", "TGV", "unit_tgv_1", "unit_tgv_2", "tail_tgv"],
		[NEAR, "hst", "InterCity 125", "unit_hst_0", "unit_hst_0", "tail_hst"],
		[NEAR, "db103", "DB 103", "car_passengers_7", "car_dining_7", "car_passengers_7"], [NEAR, "eu07", "EU07", "car_mail_7", "car_passengers_7"], [NEAR, "e60", "E60", "car_passengers_6", "car_passengers_6"], [FAR, "centennial", "Centennial", "car_cars_6", "car_cars_6", "car_beer_6", "car_shoes_6"], [FAR, "et22", "ET22", "car_coal_7", "car_coal_7", "car_coal_7"],
		[FAR, "su46", "SU46", "car_logs_6", "car_fertiliser_6", "car_paper_6"], [FAR, "mp15", "MP15", "car_steel_6", "car_castings_6"], [FAR, "df7", "DF7", "car_rice_6", "car_rice_6", "car_porcelain_6"], [BRANCH, "kiha40", "KiHa 40"], [BRANCH, "de10", "DE10", "car_fish_6", "car_sake_6"],
	]],
	["1995–2020", [
		[NEAR, "n700", "N700", "unit_n700_0", "tail_n700"],
		[NEAR, "transrapid", "Transrapid", "unit_transrapid_0", "tail_transrapid"], [NEAR, "db101", "DB 101", "car_passengers_7", "car_dining_7"],
		[NEAR, "eu44", "EU44 Husarz", "car_passengers_7", "car_passengers_7"], [BRANCH, "flirt", "FLIRT", "unit_flirt_0", "unit_flirt_0", "tail_flirt"],
		[NEAR, "impuls", "Impuls", "unit_impuls_0", "unit_impuls_0", "tail_impuls"],
		[FAR, "shen24", "Shen 24", "car_coal_7", "car_coal_7"], [FAR, "iore", "IORE", "car_iron_7", "car_iron_7"], [FAR, "ac6000cw", "AC6000CW", "car_clothes_7", "car_bananas_7", "car_electronics_7"], [FAR, "sd70ace_t4", "SD70ACe-T4", "car_cars_7", "car_planes_7"],
		[FAR, "eurorunner", "Eurorunner", "car_steel_7", "car_paper_7"], [BRANCH, "lint", "LINT", "tail_lint"], [BRANCH, "dg6", "6Dg", "car_fuel_7", "car_gas_7"],
	]],
]
## How tall the picture is over a train that is gone along with: this part of how long its engine is, but at least so much.
const TALL := 0.8
const LEAST := 13.0
var scene: Node3D
var again: Callable
var sets := {}
var names := HFlowContainer.new()
var gone_with := ""


## `of` is main.gd and `run` what sets the trains of its picked set off.
func _init(of: Node3D, run: Callable) -> void:
	super(null)
	scene = of
	again = run


## Sends the trains of a set to `moving`, the first on each line leading there.
static func send(of: Node3D, which: int) -> void:
	for k: int in SETS[which][1].size():
		var one: Array = SETS[which][1][k]
		var train := ["eng_" + one[1], "tnd_" + one[1]]
		var part := 0
		while one.size() == 3 and of._model_mesh("unit_%s_%d" % [one[1], part]) != null:
			train.append("unit_%s_%d" % [one[1], part])
			part += 1
		of.moving.add(train + one.slice(3), one[0], float(k))


func _ready() -> void:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", _box(CREAM, 6, Vector2(16, 12)))
	panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT, Control.PRESET_MODE_MINSIZE, 24)
	add_child(panel)
	var rows := VBoxContainer.new()
	rows.add_theme_constant_override("separation", 10)
	panel.add_child(rows)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	rows.add_child(row)
	row.add_child(_written(Label.new(), "Trains", BOLD, INK))
	for k in SETS.size():
		sets[k] = _button(SETS[k][0], _pick.bind(k))
		row.add_child(sets[k])
	names.add_theme_constant_override("h_separation", 6)
	names.add_theme_constant_override("v_separation", 6)
	rows.add_child(names)
	_name()


func _button(text: String, picked: Callable) -> Button:
	var button: Button = _written(Button.new(), text, FONT, INK)
	button.toggle_mode = true
	button.focus_mode = Control.FOCUS_NONE
	for state: String in ["normal", "hover", "pressed", "hover_pressed"]:
		button.add_theme_stylebox_override(state, _box(WALNUT if state.ends_with("pressed") else CREAM, 4, Vector2(14, 5)))
	for state: String in ["font_pressed_color", "font_hover_pressed_color"]:
		button.add_theme_color_override(state, BONE)
	button.add_theme_color_override("font_hover_color", BRONZE)
	button.pressed.connect(picked)
	return button


func _pick(which: int) -> void:
	scene.train_set = which
	gone_with = ""
	again.call()
	_name()


func _name() -> void:
	for k: int in sets:
		sets[k].set_pressed_no_signal(k == scene.train_set)
	for old in names.get_children():
		old.free()
	for one: Array in SETS[scene.train_set][1]:
		var button := _button(one[2], _go_with.bind("eng_" + one[1]))
		button.name = "eng_" + one[1]
		names.add_child(button)


func _go_with(engine: String) -> void:
	gone_with = engine
	var train: Object = _train()
	if train != null:
		var long := 0.0
		for v: Object in train.vehicles.slice(0, maxi(train.leading, 1)):
			long += v.length()
		scene.want_size = maxf(long * TALL, LEAST)


func _train() -> Object:
	for train: Object in scene.moving.trains:
		if train.name == gone_with:
			return train
	return null


func _process(_delta: float) -> void:
	if scene.dragging or Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down") != Vector2.ZERO:
		gone_with = ""
	for button: Button in names.get_children():
		button.set_pressed_no_signal(button.name == gone_with)
	var train: Object = _train()
	if train == null:
		return
	var engine: Object = train.vehicles[0]
	var last: Object = train.vehicles[maxi(train.leading, 1) - 1]
	var middle: Vector3 = (engine.node.position + last.node.position) / 2.0 + Vector3.UP * 2.0
	# Down to the ground along the view, which shows the same: how deep the camera sees is measured from there, and a train on
	# the bridge is far above it.
	var back: Vector3 = scene.view_back()
	scene.want_position = middle - back * middle.y / back.y + back * scene.CAM_BACK
