extends Node

# ---------------------------------------------------------------------------
# Tour payoff: what a tour is worth against the same days of training.
#
#   godot --headless --quiet --path . res://scenes/sim/TourPayoff.tscn -- --seeds=100 --out=<file.md>
#   ... -- --mode=back_to_back --seeds=40 --out=<file.md> [--injury_chance=0.03]
#
# For each game seed, plays the calendar-experiments daily policy (work the
# player's show unless fatigue is 70+, else CareerSimulator._choose_action)
# up to each SAMPLE_AGES age, saves the game, and branches. The train branch
# keeps playing the policy. Each tour branch books the tour (it starts
# tomorrow) under one tuning arm and plays the policy around it. Every branch
# runs the same window: today, the tour's days, then RECOVERY_DAYS. All
# branches start from the same saved state, RNG included.
#
# --mode=back_to_back plays BACK_TO_BACK_DAYS from each BACK_TO_BACK_AGES age
# under each of BACK_TO_BACK_PLANS, all from the same saved state.
# ---------------------------------------------------------------------------

const SAMPLE_AGES := {"Rookie": 150, "Pro": 700, "Legend": 1300}
const RECOVERY_DAYS := 7
const GAIN_SCALES := [0.5, 1.0, 1.5]
const FATIGUE_PER_DAY := [0, 3, 6]
const REST_FATIGUE := CareerSimulator.REST_FATIGUE_THRESHOLD

const BACK_TO_BACK_AGES := {"Rookie": 150, "Pro": 700}
const BACK_TO_BACK_DAYS := 120
# train: the daily policy only. chained: the next tour leaves the day after the
# last one ends. balanced: between tours the policy trains, rests and works
# shows for BALANCED_GAP days, then the next tour leaves.
# The rotate plans cycle through Tours.TABLE.
const BACK_TO_BACK_PLANS := ["train", "strong_style chained", "rotate chained", "rotate balanced"]
const BALANCED_GAP := 14

var _sim: CareerSimulator
var _acc := {}      # "stage|tour|arm" -> {metric: Array[float]}
var _skipped := 0


func _ready() -> void:
	var args := {}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and "=" in a:
			var kv := a.substr(2).split("=", true, 1)
			args[kv[0]] = kv[1]
	SL._close_session()
	_sim = CareerSimulator.new()
	add_child(_sim)
	var seeds := int(args.get("seeds", "100"))
	var first := int(args.get("seed", "1"))
	var back_to_back: bool = args.get("mode", "") == "back_to_back"
	Wrestler.injury_chance = float(args.get("injury_chance", str(Wrestler.DEFAULT_INJURY_CHANCE)))
	var t0 := Time.get_ticks_msec()
	for s in range(first, first + seeds):
		if back_to_back:
			_run_back_to_back(s)
		else:
			_run_seed(s)
	var secs := (Time.get_ticks_msec() - t0) / 1000.0
	if back_to_back:
		_write_back_to_back(args["out"], seeds, secs)
	else:
		_write(args["out"], seeds, secs)
	get_tree().quit()


func _run_back_to_back(game_seed: int) -> void:
	GM.new_game(game_seed)
	for stage in BACK_TO_BACK_AGES:
		while GM.current_wrestler_node.res.days_lived < BACK_TO_BACK_AGES[stage]:
			if _play_day():
				return
		var snap := GM.save_state()
		for plan in BACK_TO_BACK_PLANS:
			var r := _back_to_back_branch(snap, plan)
			if r.is_empty():
				_skipped += 1
				continue
			var a: Dictionary = _acc.get_or_add("%s|%s" % [stage, plan], {})
			for k in r:
				a.get_or_add(k, []).append(r[k])
		GM.load_state(snap)


# Plays BACK_TO_BACK_DAYS from snap under plan. Returns the change over the
# window, or {} if the wrestler died in it.
func _back_to_back_branch(snap: Dictionary, plan: String) -> Dictionary:
	GM.load_state(snap)
	var res := GM.current_wrestler_node.res
	var start := _state(res)
	var tours: Array = Tours.TABLE.keys() if plan.begins_with("rotate") else ["strong_style"]
	var booked := 0
	var last_tour_day := -BALANCED_GAP - 1
	var shows := 0
	var injuries_before := res.injuries_sustained
	for _i in BACK_TO_BACK_DAYS:
		var free := GM.tour_today() == null
		if not free:
			last_tour_day = GM.absolute_day
		var rested := not plan.ends_with("balanced") or GM.absolute_day - last_tour_day > BALANCED_GAP
		# no_overlap refuses the booking while a tour already holds tomorrow.
		if plan != "train" and free and rested and GM.book_tour(tours[booked % tours.size()])["blocked"].is_empty():
			booked += 1
		if free and SM.todays_show() != null and res.fatigue < REST_FATIGUE and res.injury_days_left == 0:
			shows += 1
		if _play_day():
			return {}
	var end := _state(res)
	for k in start:
		if k != "fatigue":
			end[k] -= start[k]
	end["shows"] = shows
	end["tours"] = booked
	end["injuries"] = res.injuries_sustained - injuries_before
	return end


func _write_back_to_back(path: String, seeds: int, secs: float) -> void:
	var md: Array[String] = []
	md.append("# Back-to-back tours against a balanced plan\n")
	md.append("Written by `scripts/sim/tour_payoff.gd --mode=back_to_back`: %d game seeds, %d samples skipped (death in the window), %.0f s.\n" % [seeds, _skipped, secs])
	md.append("Injury chance per roll at %d+ fatigue: %.3f.\n" % [Wrestler.INJURY_FATIGUE, Wrestler.injury_chance])
	md.append("Each row is the mean change over %d days from the same saved state. Fatigue is the value at the window's end. A balanced plan plays the daily policy for %d days between tours.\n" % [BACK_TO_BACK_DAYS, BALANCED_GAP])
	for stage in BACK_TO_BACK_AGES:
		md.append("## %s, age %d\n" % [stage, BACK_TO_BACK_AGES[stage]])
		md.append("| Plan | Core stats | x train | Fame | Fatigue at end | Shows | Tours | Injuries | Moves |")
		md.append("|---|---|---|---|---|---|---|---|---|")
		var train_core := _mean(_acc["%s|train" % stage]["core"])
		for plan in BACK_TO_BACK_PLANS:
			var a: Dictionary = _acc["%s|%s" % [stage, plan]]
			md.append("| %s | %+.1f | %.2f | %+.1f | %.0f | %.1f | %.1f | %.2f | %.2f |" % [
				plan, _mean(a["core"]), _mean(a["core"]) / maxf(1.0, train_core), _mean(a["fame"]),
				_mean(a["fatigue"]), _mean(a["shows"]), _mean(a["tours"]), _mean(a["injuries"]), _mean(a["moves"]),
			])
		md.append("")
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string("\n".join(md))
	f.close()


func _run_seed(game_seed: int) -> void:
	GM.new_game(game_seed)
	for stage in SAMPLE_AGES:
		while GM.current_wrestler_node.res.days_lived < SAMPLE_AGES[stage]:
			if _play_day():
				return
		var snap := GM.save_state()
		var train_by_len := {}
		for tour_id in Tours.TABLE:
			var days: int = Tours.TABLE[tour_id]["days"]
			if not train_by_len.has(days):
				train_by_len[days] = _branch(snap, "", days)
			var train: Dictionary = train_by_len[days]
			if train.is_empty():
				_skipped += 1
				continue
			_add(stage, tour_id, "train", train, train, tour_id)
			for g in GAIN_SCALES:
				for f in FATIGUE_PER_DAY:
					Tours.tuning = {"gain_scale": g, "fatigue_per_day": f}
					var r := _branch(snap, tour_id, days)
					if not r.is_empty():
						_add(stage, tour_id, "x%.1f gains, +%d fatigue/day" % [g, f], r, train, tour_id)
		Tours.tuning = Tours.DEFAULT_TUNING.duplicate()
		GM.load_state(snap)


# Plays one window from snap. Returns the end state, or {} if the wrestler
# died in it or the tour was refused.
func _branch(snap: Dictionary, tour_id: String, days: int) -> Dictionary:
	GM.load_state(snap)
	var res := GM.current_wrestler_node.res
	var start := _state(res)
	start["shows"] = 0
	if tour_id != "" and not GM.book_tour(tour_id)["blocked"].is_empty():
		return {}
	var shows := 0
	for _i in 1 + days + RECOVERY_DAYS:
		if SM.todays_show() != null and GM.tour_today() == null and res.fatigue < REST_FATIGUE:
			shows += 1
		if _play_day():
			return {}
	var end := _state(res)
	end["shows"] = shows
	for k in start:
		if k != "fatigue":
			end[k] -= start[k]
	return end


# One day of the daily policy. Returns true if the wrestler died.
func _play_day() -> bool:
	var w := GM.current_wrestler_node
	if GM.tour_today() == null:
		if SM.todays_show() != null and w.get_stat("fatigue") < REST_FATIGUE:
			SM.run_show()
		else:
			_sim._ts.apply_training(w, _sim._choose_action(w, GM.day))
	return GM.advance_day()


func _state(res: WrestlerResource) -> Dictionary:
	var out := {"fame": float(res.fame), "fatigue": float(res.fatigue), "moves": float(res.learned_moves.size())}
	var core := 0.0
	for s in StatDefs.CORE:
		out[s] = float(res.get(s))
		core += res.get(s)
	out["core"] = core
	return out


func _add(stage: String, tour_id: String, arm: String, r: Dictionary, train: Dictionary, focus_of: String) -> void:
	var a: Dictionary = _acc.get_or_add("%s|%s|%s" % [stage, tour_id, arm], {})
	var focus := 0.0
	for s in Tours.TABLE[focus_of]["daily"]:
		focus += r[s]
	for k in ["core", "fame", "fatigue", "moves", "shows"]:
		a.get_or_add(k, []).append(r[k])
	a.get_or_add("focus", []).append(focus)
	a.get_or_add("core_vs_train", []).append(r["core"] - train["core"])


func _write(path: String, seeds: int, secs: float) -> void:
	var md: Array[String] = []
	md.append("# Tour payoff against training\n")
	md.append("Written by `scripts/sim/tour_payoff.gd`: %d game seeds, %d samples skipped (death in the window), %.0f s.\n" % [seeds, _skipped, secs])
	md.append("Each row is the mean change over one window: the booking day, the tour's days, then %d recovery days. `train` plays the policy the whole window. Fatigue is the value at the window's end. Shows counts the player's shows worked.\n" % RECOVERY_DAYS)
	for stage in SAMPLE_AGES:
		for tour_id in Tours.TABLE:
			md.append("## %s, age %d: %s\n" % [stage, SAMPLE_AGES[stage], Tours.label(tour_id)])
			md.append("| Arm | Core stats | vs train | x train | Focus stats | Fame | Fatigue at end | Shows | Moves |")
			md.append("|---|---|---|---|---|---|---|---|---|")
			for key in _acc:
				if not key.begins_with("%s|%s|" % [stage, tour_id]):
					continue
				var a: Dictionary = _acc[key]
				var train_core := _mean(_acc["%s|%s|train" % [stage, tour_id]]["core"])
				md.append("| %s | %+.1f | %+.1f | %.1f | %+.1f | %+.1f | %.0f | %.1f | %.2f |" % [
					key.get_slice("|", 2), _mean(a["core"]), _mean(a["core_vs_train"]), _mean(a["core"]) / maxf(1.0, train_core), _mean(a["focus"]),
					_mean(a["fame"]), _mean(a["fatigue"]), _mean(a["shows"]), _mean(a["moves"]),
				])
			md.append("")
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string("\n".join(md))
	f.close()


static func _mean(v: Array) -> float:
	var s := 0.0
	for x in v:
		s += x
	return s / maxf(1.0, v.size())
