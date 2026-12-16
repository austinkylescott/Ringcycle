extends Node
class_name CalendarSystem

# ---------------------------------------------------------------------------
# CalendarSystem — player-side day advance.
# Calls GM.advance_day() exactly once per player action.
# GM.advance_day() handles lifespan, calendar, death, evolution, coaches.
# This class handles: TrainingSystem week boundary and special event signals.
# ---------------------------------------------------------------------------

signal special_event(day: int, week: int, month: int, year: int)

@export var training_system_path: NodePath

@onready var _training_sys: TrainingSystem = get_node_or_null(training_system_path)


func _ready() -> void:
	# Listen to GM's week_started signal to notify TrainingSystem
	GM.week_started.connect(_on_week_started)


func after_action_advance() -> void:
	# GM.advance_day() handles everything: lifespan, death, calendar, evolution
	var died := GM.advance_day()

	if died:
		# Wrestler died — GM already swapped in a new one. Nothing more to do.
		return

	# Fires when the player's calendar shows a TV or PLE today.
	var today := GM.absolute_day
	for e in GM.schedule.player_view(today, today, today):
		if e.layer in [ScheduledEntry.Layer.TV, ScheduledEntry.Layer.PLE]:
			emit_signal("special_event", GM.day, GM.week, GM.month, GM.year)
			return


func _on_week_started(wrestler: Wrestler) -> void:
	if _training_sys != null and wrestler != null:
		_training_sys.on_week_start(wrestler)
