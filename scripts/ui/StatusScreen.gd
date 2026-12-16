extends Control
class_name StatusScreen

# ---------------------------------------------------------------------------
# StatusScreen — what the player knows about their wrestler: name, stage,
# age, the fuzzy life band (the exact date only after a reveal) and the
# latest hints from the body, the coach and the press.
# ---------------------------------------------------------------------------

signal dismissed()

const RECENT_HINTS := 5
const CHANNEL_NAMES := {"body_tell": "Body", "coach_remark": "Coach", "press": "Press"}

@onready var name_label:   Label         = $Panel/VBox/NameLabel
@onready var stage_label:  Label         = $Panel/VBox/StageLabel
@onready var age_label:    Label         = $Panel/VBox/AgeLabel
@onready var life_label:   Label         = $Panel/VBox/LifeLabel
@onready var hint_list:    VBoxContainer = $Panel/VBox/ScrollContainer/HintList
@onready var empty_label:  Label         = $Panel/VBox/EmptyLabel
@onready var close_button: Button        = $Panel/VBox/CloseButton


func _ready() -> void:
	close_button.pressed.connect(_on_close_pressed)


func present() -> void:
	var w: Wrestler = GM.current_wrestler_node
	name_label.text  = w.get_display_name()
	stage_label.text = "Stage: %s" % w.get_stage()
	age_label.text   = "Age: %s" % _age_text(int(w.get_stat("days_lived")))
	life_label.text  = "Life: %s" % GM.life_readout()

	for child in hint_list.get_children():
		child.queue_free()
	var hints: Array = w.get_hints_seen().slice(-RECENT_HINTS)
	hints.reverse()
	empty_label.visible = hints.is_empty()
	for h in hints:
		var lbl := Label.new()
		lbl.text          = "%s: %s" % [CHANNEL_NAMES[h["channel"]], h["text"]]
		lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		hint_list.add_child(lbl)


static func _age_text(days: int) -> String:
	var years := days / GameClock.DAYS_PER_YEAR
	var months := (days % GameClock.DAYS_PER_YEAR) / GameClock.DAYS_PER_MONTH
	return "%d year%s, %d month%s" % [years, "" if years == 1 else "s", months, "" if months == 1 else "s"]


func _on_close_pressed() -> void:
	emit_signal("dismissed")
	queue_free()
