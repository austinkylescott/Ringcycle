extends Node3D
## Orbit, light, pose, face and prop controls for both bears. `-- --verify` checks the import and writes validation/Godot*.png.

const PROPS := {"Archer": "Bow", "Herbalist": "Flask"}  # each bear and the thing its hand can let go of
const POSES := ["Rest", "Concept", "Illustration", "Left", "Right", "Up", "Down", "Raise", "Reach", "Flex", "Stride", "Crouch", "Guard", "Overhead"]
const FACES := ["Base", "Blink", "Angry", "Hurt"]
const BODY := ["Root Pelvis Spine Chest Neck Head", "Chest UpperArm.L Forearm.L Hand.L", "Chest UpperArm.R Forearm.R Hand.R", "Pelvis Thigh.L Shin.L Foot.L", "Pelvis Thigh.R Shin.R Foot.R"]
const CHAINS := {"Archer": BODY + ["Hand.R Grip.R"], "Herbalist": BODY + ["Hand.L Grip.L", "Chest CapeTop CapeLow", "Chest CapeTop.L CapeLow.L", "Chest CapeTop.R CapeLow.R"]}
const BONES := {"Archer": 19, "Herbalist": 25}
const TRIANGLES := 2128
const STEP := 0.5  # seconds between key poses: 12 frames at 24 per second

var model: Node3D = preload("res://Bearchive.glb").instantiate()
var camera := Camera3D.new()
var sun := DirectionalLight3D.new()
var yaw := 0.0
var pitch := 0.1
var players := {}
var held := {}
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
	camera.size = 3.1
	add_child(camera)
	sun.light_energy = 0.28  # with the ambient light, a face turned to the sun shows about its painted colour
	sun.shadow_enabled = true
	sun.rotation_degrees = Vector3(-42, 25, 0)
	add_child(sun)
	orbit()
	for mesh: MeshInstance3D in meshes():
		(mesh.get_active_material(0) as BaseMaterial3D).texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	for body: String in PROPS:
		var prop := part(PROPS[body])
		held[body] = [prop.get_parent(), prop.transform]
	split_clips()
	add_controls()
	if "--verify" in OS.get_cmdline_user_args():
		await verify()
		get_tree().quit(1 if failures else 0)


func part(title: String) -> MeshInstance3D:
	for mesh: MeshInstance3D in meshes():
		if mesh.name == title:
			return mesh
	return null


func meshes() -> Array[Node]:
	return find_children("*", "MeshInstance3D", true, false)


## The import puts both clips in one player, and each holds tracks for both bears. Give each bear its own, so they can pose apart.
func split_clips() -> void:
	var source: AnimationPlayer = model.find_children("*", "AnimationPlayer")[0]
	for body: String in PROPS:
		var own: Animation = source.get_animation(body).duplicate()
		for track in range(own.get_track_count() - 1, -1, -1):
			if not ("/" + body + "/") in str(own.track_get_path(track)):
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
	for body: String in PROPS:
		panel.add_child(caption(body))
		panel.add_child(menu(POSES + ["Play all"], set_pose.bind(body), 1))
		panel.add_child(menu(FACES, set_face.bind(body), 0))
		var grip := CheckBox.new()
		grip.text = PROPS[body]
		grip.button_pressed = true
		grip.toggled.connect(set_grip.bind(body))
		panel.add_child(grip)
	panel.add_child(caption("Light"))
	panel.add_child(slider(-180, 180, sun.rotation_degrees.y, func(v: float) -> void: sun.rotation_degrees.y = v))
	panel.add_child(slider(0, 3, sun.light_energy, func(v: float) -> void: sun.light_energy = v))
	var hint := caption("Drag to orbit, scroll to zoom")
	hint.position = Vector2(16, 52)
	add_child(hint)


func caption(text: String) -> Label:
	var label := Label.new()
	label.text = text
	return label


func menu(titles: Array, chosen: Callable, first: int) -> OptionButton:
	var button := OptionButton.new()
	for title: String in titles:
		button.add_item(title)
	button.select(first)
	button.item_selected.connect(chosen)
	return button


func slider(low: float, high: float, value: float, changed: Callable) -> HSlider:
	var bar := HSlider.new()
	bar.custom_minimum_size.x = 90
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
	var paint: BaseMaterial3D = part(body + "Body").get_active_material(0)
	paint.albedo_texture = load("res://faces/%s%s.png" % [body, FACES[index]])


## Take the prop out of the hand and leave it beside the bear, or put it back.
func set_grip(on: bool, body: String) -> void:
	var prop := part(PROPS[body])
	prop.reparent(held[body][0] if on else self, false)
	if on:
		prop.transform = held[body][1]
	else:
		var size := prop.mesh.get_aabb()
		prop.transform = Transform3D(Basis.IDENTITY, Vector3(-2.2 if body == "Archer" else 2.0, 0, 0)) * Transform3D(Basis.IDENTITY, -Vector3(size.get_center().x, size.position.y, size.get_center().z))


func orbit() -> void:
	var centre := Vector3(0, 1.05, 0)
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
	for body: String in PROPS:
		var rig: Skeleton3D = part(body + "Body").get_node(part(body + "Body").skeleton)
		rigs[body] = rig
		expect(rig.get_bone_count() == BONES[body], "%s: own skeleton with %d bones" % [body, rig.get_bone_count()])
		var linked := true
		for path: String in CHAINS[body]:
			var chain := path.replace(".", "_").split(" ")
			for i in range(1, chain.size()):
				var bone := find_bone(rig, chain[i])
				linked = linked and bone >= 0 and rig.get_bone_parent(bone) == find_bone(rig, chain[i - 1])
		expect(linked, body + ": bone hierarchy as in Blender")
		expect(held[body][0] is BoneAttachment3D and part(PROPS[body]).skin == null, "%s: %s hangs on its bone as its own object" % [body, PROPS[body]])
		expect(is_equal_approx(players[body].get_animation("poses").length, (POSES.size() - 1) * STEP), "%s: clip of %.2f seconds" % [body, players[body].get_animation("poses").length])
	expect(rigs.Archer != rigs.Herbalist and rigs.Archer.get_parent().get_parent() == rigs.Herbalist.get_parent().get_parent(), "two rigs beneath one root")
	var nearest := true
	var triangles := 0
	for mesh: MeshInstance3D in meshes():
		@warning_ignore("integer_division")
		triangles += mesh.mesh.get_faces().size() / 3
		for surface in mesh.mesh.get_surface_count():
			var paint: BaseMaterial3D = mesh.get_active_material(surface)
			nearest = nearest and paint.texture_filter == BaseMaterial3D.TEXTURE_FILTER_NEAREST and paint.albedo_texture.get_size() == Vector2(128, 128) and paint.shading_mode != BaseMaterial3D.SHADING_MODE_UNSHADED and not paint.emission_enabled
	expect(nearest, "128 x 128 atlases, nearest filter, lit, no emission")
	expect(triangles == TRIANGLES, "%d triangles in %d meshes" % [triangles, meshes().size()])
	for angle in [25, -120]:
		sun.rotation_degrees.y = angle
		await shot("Godot-light%d" % angle)
	sun.rotation_degrees.y = 25
	camera.size = 3.6
	for index in range(2, POSES.size()):
		for body: String in PROPS:
			set_pose(index, body)
		await shot("Godot-" + POSES[index])
	camera.size = 3.1
	for body: String in PROPS:
		set_pose(0, body)
		set_grip(false, body)
		expect(part(PROPS[body]).get_parent() == self, PROPS[body] + " leaves the hand")
	for index in FACES.size():
		for body: String in PROPS:
			set_face(index, body)
		await shot("Godot-face" + FACES[index])
	for body: String in PROPS:
		set_face(0, body)
		set_grip(true, body)
		expect(part(PROPS[body]).get_parent() == held[body][0] and part(PROPS[body]).transform.is_equal_approx(held[body][1]), PROPS[body] + " returns to the hand")
		set_pose(1, body)
	yaw = PI
	orbit()
	await shot("Godot-rear")
	for body: String in PROPS:
		await get_tree().process_frame  # let the other bear settle in its paused pose
		var other: String = "Herbalist" if body == "Archer" else "Archer"
		var head := find_bone(rigs[body], "Head")
		var before: Quaternion = rigs[body].get_bone_pose_rotation(head)
		var still: Quaternion = rigs[other].get_bone_pose_rotation(find_bone(rigs[other], "Head"))
		set_pose(POSES.size(), body)
		players[body].advance(1.5)
		expect(not rigs[body].get_bone_pose_rotation(head).is_equal_approx(before) and rigs[other].get_bone_pose_rotation(find_bone(rigs[other], "Head")).is_equal_approx(still), body + ": plays without moving the other")
		set_pose(1, body)
	print("VERIFY ", "FAILED" if failures else "PASSED")


func find_bone(rig: Skeleton3D, title: String) -> int:
	for i in rig.get_bone_count():
		if rig.get_bone_name(i).replace(".", "_") == title.replace(".", "_"):
			return i
	return -1
