extends Node3D
## Orbit, light, pose and face controls for both bears. `-- --verify` checks the import and writes validation/Godot*.png.

const BODIES := ["Older", "Younger"]
const POSES := ["Rest", "Concept", "Illustration", "Left", "Right", "Up", "Down", "Raise", "Reach", "Flex", "Stride", "Crouch", "Guard", "Overhead"]
const FACES := ["Base", "Blink", "Angry", "Hurt"]
const STEP := 0.5  # seconds between key poses: 12 frames at 24 per second
const CHAINS := ["Root Pelvis Spine Chest Neck Head", "Pelvis Tail", "Chest UpperArm.L Forearm.L Hand.L Knuckles.L Fingers.L", "Chest UpperArm.R Forearm.R Hand.R Knuckles.R Fingers.R",
	"Pelvis Thigh.L Shin.L Foot.L", "Pelvis Thigh.R Shin.R Foot.R"]

var model: Node3D = preload("res://Bearrate.glb").instantiate()
var camera := Camera3D.new()
var sun := DirectionalLight3D.new()
var yaw := 0.0
var pitch := 0.1
var players := {}
var failures := 0


func _ready() -> void:
	add_child(model)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("26303e")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color.WHITE
	environment.ambient_light_energy = 0.34
	camera.environment = environment
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 2.5
	add_child(camera)
	sun.light_energy = 0.55
	sun.shadow_enabled = true
	sun.rotation_degrees = Vector3(-42, 25, 0)
	add_child(sun)
	orbit()
	for skin: MeshInstance3D in model.find_children("*", "MeshInstance3D"):
		for surface in skin.mesh.get_surface_count():
			(skin.get_active_material(surface) as BaseMaterial3D).texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	split_clip()
	add_controls()
	if "--verify" in OS.get_cmdline_user_args():
		await verify()
		get_tree().quit(1 if failures else 0)


## The import puts both clips in one player. Give each bear its own player, so they can pose apart.
func split_clip() -> void:
	var source: AnimationPlayer = model.find_children("*", "AnimationPlayer")[0]
	for body: String in BODIES:
		var own: Animation = source.get_animation(body).duplicate()
		for track in range(own.get_track_count() - 1, -1, -1):
			if not (body + "/") in str(own.track_get_path(track)):
				own.remove_track(track)
		var library := AnimationLibrary.new()
		library.add_animation("poses", own)
		var player := AnimationPlayer.new()
		source.get_parent().add_child(player)
		player.root_node = player.get_path_to(source.get_node(source.root_node))
		player.add_animation_library("", library)
		players[body] = player
		set_pose(1, body)


func add_controls() -> void:
	var panel := HBoxContainer.new()
	panel.position = Vector2(14, 14)
	panel.add_theme_constant_override("separation", 12)
	add_child(panel)
	for body: String in BODIES:
		panel.add_child(caption(body))
		var pose := OptionButton.new()
		for title: String in POSES + ["Play all"]:
			pose.add_item(title)
		pose.select(1)
		pose.item_selected.connect(set_pose.bind(body))
		panel.add_child(pose)
		var face := OptionButton.new()
		for title: String in FACES:
			face.add_item(title)
		face.item_selected.connect(set_face.bind(body))
		panel.add_child(face)
	panel.add_child(caption("Light angle"))
	panel.add_child(slider(-180, 180, sun.rotation_degrees.y, func(v: float) -> void: sun.rotation_degrees.y = v))
	panel.add_child(caption("Energy"))
	panel.add_child(slider(0, 3, sun.light_energy, func(v: float) -> void: sun.light_energy = v))
	var hint := caption("Drag to orbit, scroll to zoom")
	hint.position = Vector2(16, 52)
	add_child(hint)


func caption(text: String) -> Label:
	var label := Label.new()
	label.text = text
	return label


func slider(low: float, high: float, value: float, changed: Callable) -> HSlider:
	var bar := HSlider.new()
	bar.custom_minimum_size.x = 110
	bar.min_value = low
	bar.max_value = high
	bar.step = (high - low) / 100.0
	bar.value = value
	bar.value_changed.connect(changed)
	return bar


func set_pose(index: int, body: String) -> void:
	var player: AnimationPlayer = players[body]
	player.play("poses")
	if index == POSES.size():
		player.seek(0, true)
	else:
		player.seek(index * STEP, true)
		player.pause()


func set_face(index: int, body: String) -> void:
	var texture: Texture2D = load("res://faces/%s%s.png" % [body, FACES[index]])
	var skin: MeshInstance3D = model.find_child(body + "Skin", true, false)
	for surface in skin.mesh.get_surface_count():
		(skin.get_active_material(surface) as BaseMaterial3D).albedo_texture = texture


func orbit() -> void:
	var centre := Vector3(0, 0.92, 0)
	camera.position = centre + Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * 6
	camera.look_at(centre)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		yaw -= event.relative.x * 0.009
		pitch = clampf(pitch + event.relative.y * 0.009, -1.55, 1.55)
		orbit()
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			camera.size = maxf(0.6, camera.size - 0.15)
		if event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			camera.size = minf(5, camera.size + 0.15)


func expect(ok: bool, what: String) -> void:
	print("pass " if ok else "FAIL ", what)
	if not ok:
		failures += 1


func shot(title: String) -> void:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(ProjectSettings.globalize_path("res://../validation/%s.png" % title))


func verify() -> void:
	var rigs := {}
	for body: String in BODIES:
		var skin: MeshInstance3D = model.find_child(body + "Skin", true, false)
		var rig: Skeleton3D = skin.get_parent()
		rigs[body] = rig
		expect(rig.get_bone_count() == 23, body + ": own skeleton with 23 bones")
		var linked := true
		for path: String in CHAINS:
			var chain := path.split(" ")
			for i in range(1, chain.size()):
				linked = linked and rig.find_bone(chain[i]) >= 0 and rig.get_bone_parent(rig.find_bone(chain[i])) == rig.find_bone(chain[i - 1])
		expect(linked, body + ": bone hierarchy as in Blender")
		var nearest := true
		for surface in skin.mesh.get_surface_count():
			var paint: BaseMaterial3D = skin.get_active_material(surface)
			nearest = nearest and paint.texture_filter == BaseMaterial3D.TEXTURE_FILTER_NEAREST and paint.albedo_texture.get_size() == Vector2(128, 128) and paint.shading_mode != BaseMaterial3D.SHADING_MODE_UNSHADED and not paint.emission_enabled
		expect(nearest, body + ": 128 x 128 atlas, nearest filter, lit, no emission")
		@warning_ignore("integer_division")
		var triangles := skin.mesh.get_faces().size() / 3
		expect(triangles >= 800 and triangles <= 2000, "%s: %d triangles" % [body, triangles])
	for angle in [25, -120]:
		sun.rotation_degrees.y = angle
		await shot("Godot-light%d" % angle)
	sun.rotation_degrees.y = 25
	for index in [2, 7, 11, 12]:
		for body: String in BODIES:
			set_pose(index, body)
		await shot("Godot-" + POSES[index])
	for body: String in BODIES:
		set_pose(0, body)
	for index in FACES.size():
		for body: String in BODIES:
			set_face(index, body)
		await shot("Godot-face" + FACES[index])
	yaw = PI
	orbit()
	await shot("Godot-rear")
	for body: String in BODIES:
		await get_tree().process_frame  # let the other bear settle in its paused pose
		var other: String = BODIES[1 - BODIES.find(body)]
		var head: int = rigs[body].find_bone("Head")
		var before: Quaternion = rigs[body].get_bone_pose_rotation(head)
		var still: Quaternion = rigs[other].get_bone_pose_rotation(head)
		set_pose(POSES.size(), body)
		players[body].advance(1.5)
		expect(not rigs[body].get_bone_pose_rotation(head).is_equal_approx(before) and rigs[other].get_bone_pose_rotation(head).is_equal_approx(still), body + ": plays without moving the other")
		set_pose(0, body)
	print("VERIFY ", "FAILED" if failures else "PASSED")
