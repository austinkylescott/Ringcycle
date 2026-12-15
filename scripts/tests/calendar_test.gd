extends Node

# ---------------------------------------------------------------------------
# Calendar scheduler test — headless:
#   godot --headless --path . res://scenes/tests/CalendarTest.tscn
# Exits non-zero on any failure.
# ---------------------------------------------------------------------------

const TRACE_SEED := 20261215
const OTHER_SEED := 99

# Global random calls that bypass GM.rng. A leading "." means a method call on
# some object (rng.randf()), which is allowed.
const GLOBAL_RANDOM_PATTERN := "(?<![\\w.])(randf|randi|randi_range|randf_range|randfn|randomize|seed)\\(|\\.(shuffle|pick_random)\\("
const SEEDED_DIRS := ["res://scripts/core", "res://scripts/data"]

var _pass_count: int = 0
var _fail_count: int = 0

var _sim: CareerSimulator


func _ready() -> void:
	print("\n[Test] ==================== CALENDAR TEST START ====================")

	_sim = CareerSimulator.new()
	add_child(_sim)

	print("\n[Test] --- GameClock ---")
	_test_game_clock()

	print("\n[Test] --- Seeded RNG ---")
	_test_no_global_random()
	_test_same_seed_same_run()

	print("\n[Test] ==================== RESULTS: %d passed, %d failed ====================" % [
		_pass_count, _fail_count
	])
	get_tree().quit(1 if _fail_count > 0 else 0)


# ---------------------------------------------------------------------------
# GameClock
# ---------------------------------------------------------------------------

func _test_game_clock() -> void:
	# Walk the old day/week/month/year tick and compare every derived field.
	var d := 1
	var w := 1
	var m := 1
	var y := 1
	var mismatches := 0
	for abs_day in range(GameClock.DAYS_PER_YEAR * 3):
		var old_abs_week := ((y - 1) * 48) + ((m - 1) * 4) + w
		if GameClock.day_of_week(abs_day) != d or GameClock.week_of_month(abs_day) != w \
				or GameClock.month(abs_day) != m or GameClock.year(abs_day) != y \
				or GameClock.absolute_week(abs_day) != old_abs_week \
				or GameClock.day_for(y, m, w, d) != abs_day:
			mismatches += 1
		d += 1
		if d > 7:
			d = 1
			w += 1
			if w > 4:
				w = 1
				m += 1
				if m > 12:
					m = 1
					y += 1
	_assert(mismatches == 0, "GameClock matches the legacy calendar tick for 3 years (%d mismatches)" % mismatches)
	_assert(GameClock.label(0) == "Yr1 Mo1 Wk1 Day1", "day 0 is Yr1 Mo1 Wk1 Day1")
	_assert(GameClock.label(335) == "Yr1 Mo12 Wk4 Day7", "day 335 is the last day of year 1")


# ---------------------------------------------------------------------------
# Seeded RNG
# ---------------------------------------------------------------------------

func _test_no_global_random() -> void:
	var re := RegEx.create_from_string(GLOBAL_RANDOM_PATTERN)
	var hits: Array[String] = []
	for dir in SEEDED_DIRS:
		for path in _gd_files(dir):
			var lines := FileAccess.get_file_as_string(path).split("\n")
			for i in lines.size():
				var code := lines[i].get_slice("#", 0)
				if re.search(code) != null:
					hits.append("%s:%d" % [path, i + 1])
	_assert(hits.is_empty(), "no global random calls under scripts/core or scripts/data %s" % str(hits))


func _test_same_seed_same_run() -> void:
	var a := _run_trace(TRACE_SEED, 120)
	var b := _run_trace(TRACE_SEED, 120)
	var c := _run_trace(OTHER_SEED, 120)
	_assert(a == b, "same seed gives an identical 120-day trace")
	_assert(a != c, "a different seed gives a different trace")


# ---------------------------------------------------------------------------
# Scripted run — deterministic policy on GM.rng
# ---------------------------------------------------------------------------

func _run_trace(game_seed: int, days: int) -> Array[String]:
	GM.new_game(game_seed)
	var trace: Array[String] = [_world_line()]
	for _i in days:
		trace.append(_play_one_day())
	return trace


func _play_one_day() -> String:
	var w := GM.current_wrestler_node
	_sim._ts.apply_training(w, _sim._choose_action(w, GM.day))
	var died := GM.advance_day()
	if GM.day in [6, 7]:
		SM.run_show()
	return _trace_line(died)


func _trace_line(died: bool) -> String:
	var w := GM.current_wrestler_node
	var stats: Array[String] = []
	for key in StatDefs.CORE:
		stats.append(str(int(w.get_stat(key))))
	var champs: Array[String] = []
	for promo in RM.get_all_promotions():
		champs.append(promo.championships[0].champion_id)
	return "%d|%s|%d|%d|%d|%s|%s|%s" % [
		GM.absolute_day, w.get_stage(), int(w.get_stat("days_lived")),
		int(w.get_stat("lifespan_days")), int(w.get_stat("fame")),
		",".join(stats), "died" if died else "", ",".join(champs),
	]


func _world_line() -> String:
	var names: Array[String] = []
	for promo in RM.get_all_promotions():
		names.append(promo.display_name)
	for npc in RM.get_all_npcs():
		names.append(npc.display_name)
	return "|".join(names) + "|" + GM.current_wrestler_node.res.personality


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

func _gd_files(dir: String) -> Array[String]:
	var out: Array[String] = []
	for f in DirAccess.get_files_at(dir):
		if f.ends_with(".gd"):
			out.append(dir.path_join(f))
	for sub in DirAccess.get_directories_at(dir):
		out.append_array(_gd_files(dir.path_join(sub)))
	return out


func _assert(condition: bool, message: String) -> bool:
	if condition:
		print("[Test] PASS: %s" % message)
		_pass_count += 1
	else:
		push_error("[Test] FAIL: %s" % message)
		_fail_count += 1
	return condition
