extends Node

# ---------------------------------------------------------------------------
# Calendar scheduler test — headless:
#   godot --headless --path . res://scenes/tests/CalendarTest.tscn
# Exits non-zero on any failure.
# ---------------------------------------------------------------------------

var _pass_count: int = 0
var _fail_count: int = 0


func _ready() -> void:
	print("\n[Test] ==================== CALENDAR TEST START ====================")

	print("\n[Test] --- GameClock ---")
	_test_game_clock()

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
# Helpers
# ---------------------------------------------------------------------------

func _assert(condition: bool, message: String) -> bool:
	if condition:
		print("[Test] PASS: %s" % message)
		_pass_count += 1
	else:
		push_error("[Test] FAIL: %s" % message)
		_fail_count += 1
	return condition
