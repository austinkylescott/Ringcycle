extends Node

# Headless Monte Carlo of full monster lives on the real day clock.
#
#   godot --headless --path . res://scenes/sim/MonteCarloBaseline.tscn -- --lives=2000 --seed=1
#
# Optional: --out=res://path.csv (default below). Writes one CSV row per life
# and a Markdown summary next to it (same name, .md). Send stdout to a file or
# /dev/null: piping it through grep/tail in Git Bash slows the run ~20x.
#
# Each life is independent and reproducible from its seed alone: the runner
# calls seed(base + i), resets the world calendar and roster, rolls a fresh
# monster through GM, then plays CareerSimulator's policy until it dies.

const DEFAULT_OUT := "res://docs/experiments/data/calendar_baseline.csv"
const DAYS_PER_WEEK := 7
const DAYS_PER_MONTH := 28
const SHOW_DAYS := [6, 7]

const COLUMNS := [
	"seed", "lifespan_days", "lifespan_weeks",
	"death_year", "death_month", "death_week", "death_day",
	"pro_day", "pro_month", "pro_week",
	"legend_day", "legend_stage", "legend_month", "legend_week",
	"peak_day", "peak_sum", "peak_month", "peak_week",
	"tv_appearances", "ple_appearances", "retire_available_day",
	"species", "personality_start", "strategy",
]

var _sim: CareerSimulator


func _ready() -> void:
	var args := _parse_args()
	var lives := int(args.get("lives", "2000"))
	var base_seed := int(args.get("seed", "1"))
	var out_path: String = args.get("out", DEFAULT_OUT)
	# Not for speed (measured: no difference); a full run would leave a ~40 MB session log.
	SL._close_session()

	_sim = CareerSimulator.new()
	add_child(_sim)

	var rows: Array[Dictionary] = []
	var t0 := Time.get_ticks_usec()
	for i in range(lives):
		rows.append(_run_life(base_seed + i))
	var elapsed_s := (Time.get_ticks_usec() - t0) / 1_000_000.0

	_write_csv(out_path, rows)
	var summary := _summarize(rows, base_seed, elapsed_s)
	_write_text(out_path.get_basename() + ".md", summary)
	print(summary)
	print("[MonteCarlo] %d lives in %.1f s (%.2f ms/life) -> %s" % [
		lives, elapsed_s, elapsed_s * 1000.0 / max(lives, 1), ProjectSettings.globalize_path(out_path)
	])
	get_tree().quit()


func _parse_args() -> Dictionary:
	var out := {}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and "=" in a:
			var kv := a.substr(2).split("=", true, 1)
			out[kv[0]] = kv[1]
	return out


# ---------------------------------------------------------------------------
# One life
# ---------------------------------------------------------------------------

func _reset_world() -> void:
	GM.day = 1
	GM.week = 1
	GM.month = 1
	GM.year = 1
	GM.coaches.clear()
	GM.hall_of_fame.clear()
	GM.contracted_promotion_id = ""
	GM.contract_shows_attended = 0
	GM.player_relationships.clear()
	RM._npcs.clear()
	RM._promotions.clear()
	RM._anchors.clear()
	RM._npc_counter = 0
	RM._generate_world()


# Mirrors CareerSimulator.simulate_days(): strategy roll per monster.
func _roll_strategy() -> void:
	_sim._is_specialist = randf() < CareerSimulator.SPECIALIST_STRATEGY_CHANCE
	_sim._specialist_stat = ""
	_sim._neglect_stat = ""
	if _sim._is_specialist:
		var stats := StatDefs.CORE.duplicate()
		stats.shuffle()
		_sim._specialist_stat = stats[0]
		_sim._neglect_stat = stats[1]


func _run_life(life_seed: int) -> Dictionary:
	seed(life_seed)
	_reset_world()
	GM._start_new_wrestler()
	_sim._ts._stats_trained_this_week.clear()
	_roll_strategy()

	var w: Wrestler = GM.current_wrestler_node
	var row := {
		"seed": life_seed,
		"species": w.res.species.id if w.res.species != null else "",
		"personality_start": w.res.personality,
		"strategy": ("specialist_%s_neglect_%s" % [_sim._specialist_stat, _sim._neglect_stat])
			if _sim._is_specialist else "balanced",
		"pro_day": "", "pro_month": "", "pro_week": "",
		"legend_day": "", "legend_stage": "", "legend_month": "", "legend_week": "",
		"retire_available_day": "",
		"tv_appearances": 0, "ple_appearances": 0,
		"peak_sum": _core_sum(w), "peak_day": 0, "peak_month": 1, "peak_week": 1,
	}

	while true:
		# CareerSimulator's day_of_week counter starts at 1 alongside GM.day,
		# so GM.day before the advance is the same value it passes.
		var action := _sim._choose_action(w, GM.day)
		var stage_before := w.res.stage
		_sim._ts.apply_training(w, action)

		var death_date := [GM.year, GM.month, GM.week, GM.day]
		if GM.advance_day():
			var lived := w.res.days_lived
			row["lifespan_days"] = lived
			row["lifespan_weeks"] = lived / DAYS_PER_WEEK
			row["death_year"] = death_date[0]
			row["death_month"] = death_date[1]
			row["death_week"] = death_date[2]
			row["death_day"] = death_date[3]
			return row

		var day := w.res.days_lived
		if w.res.stage != stage_before:
			if w.res.stage == "Pro":
				row["pro_day"] = day
				row["pro_month"] = GM.month
				row["pro_week"] = GM.week
			else:
				row["legend_day"] = day
				row["legend_stage"] = w.res.stage
				row["legend_month"] = GM.month
				row["legend_week"] = GM.week

		if GM.retire_option_unlocked and row["retire_available_day"] is String:
			row["retire_available_day"] = day

		# CareerSimulator's fame stub: a show on calendar days 6-7.
		if GM.day in SHOW_DAYS:
			var promo := RM.get_promotion_for_rank(GM.get_player_rank())
			if promo != null and promo.is_ple_week(GM.week):
				row["ple_appearances"] += 1
			else:
				row["tv_appearances"] += 1
			if int(w.get_stat("fame")) < 100:
				w.add_to_stat("fame", 3)
				w.trigger_event("show_win" if randf() < 0.6 else "show_loss")

		var s := _core_sum(w)
		if s > row["peak_sum"]:
			row["peak_sum"] = s
			row["peak_day"] = day
			row["peak_month"] = GM.month
			row["peak_week"] = GM.week
	return row


func _core_sum(w: Wrestler) -> int:
	var s := 0
	for stat in StatDefs.CORE:
		s += int(w.get_stat(stat))
	return s


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

func _write_csv(path: String, rows: Array[Dictionary]) -> void:
	var lines := PackedStringArray([",".join(COLUMNS)])
	for r in rows:
		var cells := PackedStringArray()
		for c in COLUMNS:
			cells.append(str(r.get(c, "")))
		lines.append(",".join(cells))
	_write_text(path, "\n".join(lines) + "\n")


func _write_text(path: String, text: String) -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path.get_base_dir()))
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		push_error("MonteCarlo: cannot write %s" % path)
		return
	f.store_string(text)
	f.close()


func _summarize(rows: Array[Dictionary], base_seed: int, elapsed_s: float) -> String:
	var n := rows.size()
	var out := PackedStringArray()
	out.append("Lives: %d, seeds %d..%d, wall clock %.1f s (%.2f ms/life)\n" % [
		n, base_seed, base_seed + n - 1, elapsed_s, elapsed_s * 1000.0 / max(n, 1)])

	out.append("| Metric | n | p5 | p25 | p50 | p75 | p95 | mean |")
	out.append("|---|---|---|---|---|---|---|---|")
	for m in [
		["lifespan_days", "Lifespan (days)"],
		["lifespan_weeks", "Lifespan (weeks)"],
		["pro_day", "Rookie->Pro (day)"],
		["legend_day", "Pro->Legend (day)"],
		["peak_day", "Peak (day)"],
		["peak_sum", "Peak core-stat sum"],
		["retire_available_day", "Retire available (day)"],
		["tv_appearances", "TV appearances"],
		["ple_appearances", "PLE appearances"],
	]:
		out.append(_percentile_row(rows, m[0], m[1]))

	var never_pro := rows.filter(func(r): return r["pro_day"] is String).size()
	var pros := n - never_pro
	var never_legend := rows.filter(func(r): return r["legend_day"] is String).size()
	out.append("\nNever reach Pro: %d / %d (%.1f%%)" % [never_pro, n, 100.0 * never_pro / max(n, 1)])
	out.append("Never reach Legend: %d / %d (%.1f%%); of lives that reached Pro: %d / %d (%.1f%%)" % [
		never_legend, n, 100.0 * never_legend / max(n, 1),
		never_legend - never_pro, pros, 100.0 * (never_legend - never_pro) / max(pros, 1)])

	out.append("\n" + _count_table(rows, "legend_stage", "Legend reached"))
	out.append(_count_table(rows, "strategy", "Strategy"))
	out.append(_count_table(rows, "strategy", "Strategy of lives that never reach Legend",
		func(r): return r["legend_day"] is String))

	for ev in [["pro", "Rookie->Pro"], ["legend", "Pro->Legend"], ["peak", "Peak"], ["death", "Death"]]:
		out.append(_calendar_buckets(rows, ev[0], ev[1]))
	return "\n".join(out)


func _values(rows: Array[Dictionary], key: String) -> Array:
	var v := []
	for r in rows:
		if not (r[key] is String):
			v.append(float(r[key]))
	v.sort()
	return v


# Nearest-rank percentile on a sorted array.
func _pct(sorted: Array, p: float) -> float:
	var idx := clampi(int(ceil(p / 100.0 * sorted.size())) - 1, 0, sorted.size() - 1)
	return sorted[idx]


func _percentile_row(rows: Array[Dictionary], key: String, label: String) -> String:
	var v := _values(rows, key)
	if v.is_empty():
		return "| %s | 0 | | | | | | |" % label
	var total := 0.0
	for x in v:
		total += x
	return "| %s | %d | %d | %d | %d | %d | %d | %.1f |" % [
		label, v.size(), _pct(v, 5), _pct(v, 25), _pct(v, 50), _pct(v, 75), _pct(v, 95), total / v.size()]


func _count_table(rows: Array[Dictionary], key: String, label: String, keep := Callable()) -> String:
	var counts := {}
	for r in rows:
		if keep.is_valid() and not keep.call(r):
			continue
		var k := str(r[key]) if str(r[key]) != "" else "(none)"
		counts[k] = counts.get(k, 0) + 1
	var keys := counts.keys()
	keys.sort()
	var out := PackedStringArray(["| %s | lives |" % label, "|---|---|"])
	for k in keys:
		out.append("| %s | %d |" % [k, counts[k]])
	return "\n".join(out) + "\n"


func _calendar_buckets(rows: Array[Dictionary], prefix: String, label: String) -> String:
	var months := []
	months.resize(12)
	months.fill(0)
	var weeks := [0, 0, 0, 0]
	for r in rows:
		if r[prefix + "_month"] is String:
			continue
		months[int(r[prefix + "_month"]) - 1] += 1
		weeks[int(r[prefix + "_week"]) - 1] += 1
	var out := PackedStringArray()
	out.append("%s by month of year:\n" % label)
	out.append("| M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 | M9 | M10 | M11 | M12 |")
	out.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
	out.append("| " + " | ".join(months.map(func(x): return str(x))) + " |")
	out.append("\n%s by week of month:\n" % label)
	out.append("| W1 | W2 | W3 | W4 |")
	out.append("|---|---|---|---|")
	out.append("| " + " | ".join(weeks.map(func(x): return str(x))) + " |")
	return "\n".join(out) + "\n"
