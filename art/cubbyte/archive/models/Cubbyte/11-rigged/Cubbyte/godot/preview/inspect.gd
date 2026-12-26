extends Node3D
var model = preload("res://Cubbyte.glb").instantiate()
var camera = Camera3D.new()
var sun = DirectionalLight3D.new()
var yaw := 0.0
var pitch := 0.12
var players = []
var poses = "Rest Concept Illustration Left Right Up Down Raise Reach Flex Stride Crouch Guard Overhead".split(" ")
var expressions = "Open Blink Happy Closed Angry Hurt".split(" ")

func _ready():
 add_child(model)
 model.print_tree_pretty()
 var player = model.find_children("*","AnimationPlayer")[0]
 print(player.get_animation_list())
 for anim in player.get_animation_list():
  var clip = player.get_animation(anim)
  print(anim, " ", clip.length," ",clip.get_track_count()," ",clip.track_get_path(0))
 for rig in model.find_children("*","Skeleton3D"):
  print(rig.get_path(), " ",rig.get_bone_count(), " ", rig.get_concatenated_bone_names())
 for skin in model.find_children("*","MeshInstance3D"):
  for surface in skin.mesh.get_surface_count():
   var mat = skin.get_active_material(surface)
   print(skin.name," ",surface," ",mat.resource_name," ",mat.texture_filter," ",mat.albedo_texture.get_size())
   mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
  print(skin.name," triangles ",skin.mesh.get_faces().size()/3)
 var environment = Environment.new()
 environment.background_mode = Environment.BG_COLOR
 environment.background_color = Color("243048")
 environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
 environment.ambient_light_color = Color("cbd4ff")
 environment.ambient_light_energy = 0.48
 camera.environment = environment
 add_child(camera)
 camera.projection = Camera3D.PROJECTION_ORTHOGONAL
 camera.size = 2.95
 add_child(sun)
 sun.rotation_degrees = Vector3(-37,32,0)
 sun.light_energy = 1.1
 orbit()
 var panel = HBoxContainer.new()
 panel.position = Vector2(14,14)
 panel.add_theme_constant_override("separation",12)
 add_child(panel)
 for brother in ["Older","Younger"]:
  var controller = AnimationPlayer.new()
  model.add_child(controller)
  var library = AnimationLibrary.new()
  var sequence = player.get_animation(brother).duplicate()
  for track in range(sequence.get_track_count()-1,-1,-1):
   if str(sequence.track_get_path(track)).get_slice("/",1) != brother:
    sequence.remove_track(track)
  library.add_animation("poses",sequence)
  controller.add_animation_library("",library)
  players.append(controller)
  var label = Label.new()
  label.text = brother
  panel.add_child(label)
  var menu = OptionButton.new()
  panel.add_child(menu)
  for pose in poses: menu.add_item(pose)
  menu.add_item("Play sequence")
  menu.item_selected.connect(set_pose.bind(controller))
  menu.select(1)
  set_pose(1,controller)
  var faces = OptionButton.new()
  panel.add_child(faces)
  for face in expressions: faces.add_item(face)
  faces.item_selected.connect(func(i): set_face(brother,i))
 for param in ["Light angle","Energy"]:
  var label = Label.new()
  label.text = param
  panel.add_child(label)
  var slider = HSlider.new()
  slider.custom_minimum_size.x = 112
  panel.add_child(slider)
  if param == "Energy":
   slider.max_value = 3
   slider.step = 0.05
   slider.value = sun.light_energy
   slider.value_changed.connect(func(v): sun.light_energy = v)
  else:
   slider.min_value = -180
   slider.max_value = 180
   slider.value = 32
   slider.value_changed.connect(func(v): sun.rotation_degrees.y = v)
 var hint = Label.new()
 hint.text = "Drag to orbit     /     Scroll to zoom"
 hint.position = Vector2(16,50)
 panel.get_parent().add_child(hint)
 if "--verify" in OS.get_cmdline_user_args():
  await verify()
  get_tree().quit()

func set_pose(index,controller):
 controller.play("poses")
 if index == poses.size():
  controller.seek(0,true)
 else:
  controller.seek(index*0.5+1.0/24,true)
  controller.pause()

func set_face(brother,index):
 var texture = load("res://faces/%s-%s.png" % [brother,expressions[index]])
 var skin = model.find_children(brother+"Skin*","MeshInstance3D")[0]
 for surface in skin.mesh.get_surface_count():
  skin.get_active_material(surface).albedo_texture = texture
 return texture

func orbit():
 var center = Vector3(0,0.94,0)
 camera.position = center+Vector3(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch))*6
 camera.look_at(center)

func _unhandled_input(event):
 if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
  yaw -= event.relative.x*0.009
  pitch = clampf(pitch+event.relative.y*0.009,-1.55,1.55)
  orbit()
 if event is InputEventMouseButton and event.pressed:
  if event.button_index == MOUSE_BUTTON_WHEEL_UP: camera.size = maxf(0.6,camera.size-0.15)
  if event.button_index == MOUSE_BUTTON_WHEEL_DOWN: camera.size = minf(5,camera.size+0.15)

func shot(title):
 await RenderingServer.frame_post_draw
 await RenderingServer.frame_post_draw
 get_viewport().get_texture().get_image().save_png(ProjectSettings.globalize_path("res://../validation/%s.png" % title))

func verify():
 var rigs = model.find_children("*","Skeleton3D")
 for rig in rigs:
  assert(rig.get_bone_count()==18)
  for path in ["Root Pelvis Spine Chest Neck Head","Chest UpperArm.L Forearm.L Hand.L","Chest UpperArm.R Forearm.R Hand.R","Pelvis Thigh.L Shin.L Foot.L","Pelvis Thigh.R Shin.R Foot.R"]:
   var chain = path.split(" ")
   for i in range(1,chain.size()):
    assert(rig.get_bone_parent(rig.find_bone(chain[i]))==rig.find_bone(chain[i-1]))
 for angle in [32,-110]:
  sun.rotation_degrees.y = angle
  await shot("Godot%d" % angle)
 sun.rotation_degrees.y = 32
 for index in [8,11,12]:
  for player in players: set_pose(index,player)
  await shot("Godot-"+poses[index])
 for brother in ["Older","Younger"]:
  for i in expressions.size():
   assert(set_face(brother,i).get_size()==Vector2(128,128))
  set_face(brother,4)
 for player in players: set_pose(0,player)
 await shot("Godot-Angry")
 for brother in ["Older","Younger"]: set_face(brother,0)
 for i in 2:
  var other = rigs[1-i].get_bone_pose_rotation(5)
  var before = rigs[i].get_bone_pose_rotation(5)
  set_pose(poses.size(),players[i])
  players[i].advance(1.55)
  assert(not rigs[i].get_bone_pose_rotation(5).is_equal_approx(before))
  assert(rigs[1-i].get_bone_pose_rotation(5).is_equal_approx(other))
  set_pose(1,players[i])
 print("PASS: independent playback and hierarchies")
