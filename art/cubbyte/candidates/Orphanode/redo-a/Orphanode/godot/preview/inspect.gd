extends Node3D
## Orbit, light, pose, face and scythe controls. `-- --verify` checks the import and writes validation/Godot*.png.

const POSES := ["Rest", "Concept", "Illustration", "Left", "Right", "Up", "Down", "Raise", "Reach", "Flex", "Stride", "Crouch", "Guard", "Overhead"]
const FACES := ["Base", "Blink", "Angry", "Hurt"]
const STEP := 0.5  # seconds between key poses: 12 frames at 24 per second
const BONES := 27
const TRIANGLES := 1576
const CHAINS := ["Root Pelvis Spine Chest Neck Head", "Chest UpperArm.L Forearm.L Hand.L Fingers.L", "Chest UpperArm.R Forearm.R Hand.R Fingers.R", "Hand.R Grip.R",
	"Pelvis Thigh.L Shin.L Foot.L", "Pelvis Thigh.R Shin.R Foot.R", "Chest CapeTop CapeLow", "Chest CapeTop.L CapeLow.L", "Chest CapeTop.R CapeLow.R"]

var model: Node3D = preload("res://Orphanode.glb").instantiate()
var camera := Camera3D.new()
var sun := DirectionalLight3D.new()
var yaw := 0.0
var pitch := 0.1
var failures := 0
var clip := ""
var picker := OptionButton.new()
@onready var player: AnimationPlayer = model.find_children("*", "AnimationPlayer")[0]
@onready var rig: Skeleton3D = model.find_children("*", "Skeleton3D")[0]
@onready var scythe: MeshInstance3D = model.find_child("Scythe", true, false)
@onready var hand: Node3D = scythe.get_parent()
@onready var held: Transform3D = scythe.transform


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
	camera.size = 3.3
	add_child(camera)
	sun.light_energy = 0.28  # with the ambient light, a face turned to the sun shows about its painted colour
	sun.shadow_enabled = true
	sun.rotation_degrees = Vector3(-42, 25, 0)
	add_child(sun)
	orbit()
	for mesh: MeshInstance3D in meshes():
		for surface in mesh.mesh.get_surface_count():
			var paint: BaseMaterial3D = mesh.get_active_material(surface)
			paint.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
			paint.vertex_color_use_as_albedo = true  # the baked shade
	clip = player.get_animation_list()[0]
	add_controls()
	set_pose(1)
	if "--verify" in OS.get_cmdline_user_args():
		await verify()
		get_tree().quit(1 if failures else 0)


func meshes() -> Array[Node]:
	return model.find_children("*", "MeshInstance3D", true, false)


func add_controls() -> void:
	var panel := HBoxContainer.new()
	panel.position = Vector2(14, 14)
	panel.add_theme_constant_override("separation", 12)
	add_child(panel)
	for title: String in POSES + ["Play all"]:
		picker.add_item(title)
	picker.item_selected.connect(set_pose)
	panel.add_child(picker)
	var face := OptionButton.new()
	for title: String in FACES:
		face.add_item(title)
	face.item_selected.connect(set_face)
	panel.add_child(face)
	var grip := CheckBox.new()
	grip.text = "Scythe in hand"
	grip.button_pressed = true
	grip.toggled.connect(set_grip)
	panel.add_child(grip)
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


func set_pose(index: int) -> void:
	picker.select(index)
	player.play(clip)
	if index == POSES.size():
		player.seek(0, true)
	else:
		player.seek(index * STEP, true)
		player.pause()


func set_face(index: int) -> void:
	var texture: Texture2D = load("res://faces/%s.png" % FACES[index])
	for mesh: MeshInstance3D in meshes():
		for surface in mesh.mesh.get_surface_count():
			var paint: BaseMaterial3D = mesh.get_active_material(surface)
			if paint.resource_name == "Orphanode":
				paint.albedo_texture = texture


## Take the scythe out of the hand and stand it beside the character, or put it back.
func set_grip(on: bool) -> void:
	scythe.reparent(hand if on else self, false)
	scythe.transform = held if on else Transform3D(Basis(Vector3.UP, PI / 2), Vector3(-0.95, 0.96, 0))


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
	expect(rig.get_bone_count() == BONES, "one skeleton with %d bones" % rig.get_bone_count())
	var linked := true
	for path: String in CHAINS:
		var chain := path.split(" ")
		for i in range(1, chain.size()):
			linked = linked and rig.find_bone(chain[i]) >= 0 and rig.get_bone_parent(rig.find_bone(chain[i])) == rig.find_bone(chain[i - 1])
	expect(linked, "bone hierarchy as in Blender")
	var nearest := true
	var triangles := 0
	for mesh: MeshInstance3D in meshes():
		@warning_ignore("integer_division")
		triangles += mesh.mesh.get_faces().size() / 3
		for surface in mesh.mesh.get_surface_count():
			var paint: BaseMaterial3D = mesh.get_active_material(surface)
			nearest = nearest and paint.texture_filter == BaseMaterial3D.TEXTURE_FILTER_NEAREST and paint.albedo_texture.get_size() == Vector2(256, 256) and paint.shading_mode != BaseMaterial3D.SHADING_MODE_UNSHADED and not paint.emission_enabled
	var shaded := meshes().all(func(mesh: MeshInstance3D) -> bool: return (mesh.mesh as ArrayMesh).surface_get_format(0) & Mesh.ARRAY_FORMAT_COLOR != 0)
	expect(shaded, "baked shade on every mesh")
	expect(nearest, "256 x 256 atlases, nearest filter, lit, no emission")
	expect(triangles == TRIANGLES, "%d triangles in %d meshes" % [triangles, meshes().size()])
	expect(is_equal_approx(player.get_animation(clip).length, (POSES.size() - 1) * STEP), "one clip of %.2f seconds" % player.get_animation(clip).length)
	expect(hand is BoneAttachment3D and scythe.skin == null, "scythe hangs on the grip bone as its own object")
	for angle in [25, -120]:
		sun.rotation_degrees.y = angle
		await shot("Godot-light%d" % angle)
	sun.rotation_degrees.y = 25
	var energy := sun.light_energy
	sun.light_energy = 1.0
	await shot("Godot-sandboxEnergy")  # CombatSandbox.tscn leaves its light at 1.0
	sun.light_energy = energy
	for index in range(2, POSES.size()):
		set_pose(index)
		await shot("Godot-" + POSES[index])
	set_pose(0)
	set_grip(false)
	expect(scythe.get_parent() == self, "scythe leaves the hand")
	for index in FACES.size():
		set_face(index)
		await shot("Godot-face" + FACES[index])
	set_face(0)
	set_grip(true)
	expect(scythe.get_parent() == hand and scythe.transform.is_equal_approx(held), "scythe returns to the hand")
	set_pose(1)
	yaw = PI
	orbit()
	await shot("Godot-rear")
	var head := rig.find_bone("Head")
	set_pose(POSES.size())
	var before := rig.get_bone_pose_rotation(head)
	player.advance(1.5)
	expect(not rig.get_bone_pose_rotation(head).is_equal_approx(before), "clip plays")
	print("VERIFY ", "FAILED" if failures else "PASSED")
