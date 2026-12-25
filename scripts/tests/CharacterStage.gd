extends Node3D
## Shows any character GLB in the light and at the camera distance of a match, and saves the pictures a gate needs.
## godot --path . res://scenes/tests/CharacterStage.tscn -- PACKAGE/godot/FORM.glb PACKAGE/validation [seconds into the clip]
## The GLB is read from disk, so candidates behind a .gdignore work too.

const GAME_CAMERA := Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-35)), Vector3(0, 6, 8))  # as in CombatSandbox.tscn
const SIDES := {"Front": 0.0, "ThreeQuarter": 40.0, "Side": 90.0, "Back": 180.0}

@onready var camera: Camera3D = $Camera3D


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 2:
		stop("Name a GLB and a folder for the pictures")
		return
	var state := GLTFState.new()
	var document := GLTFDocument.new()
	if document.append_from_file(args[0], state) != OK:
		stop("Cannot read " + args[0])
		return
	if not DirAccess.dir_exists_absolute(args[1]):
		stop("No folder " + args[1])
		return
	var model: Node3D = document.generate_scene(state)
	add_child(model)
	var shaded := prepare(model)
	pose(model, float(args[2]) if args.size() > 2 else 0.0)
	await settle()
	var box := bounds(model)
	camera.transform = GAME_CAMERA
	await shot(args[1], "Game")
	# The same picture, enlarged around the character, so its small size can be judged
	var picture := get_viewport().get_texture().get_image()
	var middle := camera.unproject_position(box.get_center())
	var high := absf(camera.unproject_position(box.position).y - camera.unproject_position(box.position + Vector3.UP * box.size.y).y) * 1.6
	var crop := Rect2i(int(middle.x - high), int(middle.y - high / 2), int(high * 2), int(high)).intersection(Rect2i(Vector2i.ZERO, picture.get_size()))
	var close := picture.get_region(crop)
	close.resize(crop.size.x * 4, crop.size.y * 4, Image.INTERPOLATE_NEAREST)
	close.save_png(args[1].path_join("Stage-GameZoom.png"))
	for side: String in SIDES:
		look(box.get_center(), SIDES[side], maxf(box.size.y, Vector2(box.size.x, box.size.z).length()) * 1.15)
		await shot(args[1], side)
	for rig: Skeleton3D in model.find_children("*", "Skeleton3D", true, false):
		var bone := rig.find_bone("Head")
		if bone < 0:
			continue
		var head := rig.global_transform * rig.get_bone_global_pose(bone)
		var tall := box.size.y * 0.55
		var title := "Face" if model.find_children("*", "Skeleton3D", true, false).size() == 1 else "Face-" + rig.get_parent().name
		look(head.origin + Vector3.UP * tall * 0.3, 0, tall)
		await shot(args[1], title)
		look(head.origin + Vector3.UP * tall * 0.3, 40, tall)
		await shot(args[1], title + "-ThreeQuarter")
	print("STAGE OK, character is %d pixels high in the game view, baked shade %s" % [int(high / 1.6), "found" if shaded else "MISSING"])
	get_tree().quit()


func stop(why: String) -> void:
	printerr(why)
	get_tree().quit(1)


## Nearest filter, matte, and vertex colours on. True when any mesh carries baked shade.
func prepare(model: Node) -> bool:
	var shaded := false
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			var paint := mesh.get_active_material(i) as BaseMaterial3D
			paint.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
			paint.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
			paint.vertex_color_use_as_albedo = true
			shaded = shaded or (mesh.mesh as ArrayMesh).surface_get_format(i) & Mesh.ARRAY_FORMAT_COLOR != 0
	return shaded


func pose(model: Node, seconds: float) -> void:
	for player: AnimationPlayer in model.find_children("*", "AnimationPlayer", true, false):
		if player.get_animation_list().is_empty():
			continue
		player.play(player.get_animation_list()[0])
		player.seek(seconds, true)
		player.pause()


func bounds(model: Node) -> AABB:
	var box := AABB()
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var part := mesh.global_transform * mesh.get_aabb()
		box = part if box.size == Vector3.ZERO else box.merge(part)
	return box


func look(centre: Vector3, turn: float, size: float) -> void:
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = size
	var angle := deg_to_rad(turn)
	camera.position = centre + Vector3(sin(angle), 0.14, cos(angle)) * 8
	camera.look_at(centre)


func settle() -> void:
	for i in 3:
		await RenderingServer.frame_post_draw


func shot(folder: String, title: String) -> void:
	await settle()
	get_viewport().get_texture().get_image().save_png(folder.path_join("Stage-%s.png" % title))
